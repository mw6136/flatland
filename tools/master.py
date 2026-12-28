"""The film's master (docs/sound.md § 7.4): a fixed gain to -16 LUFS and a true-peak limiter.

    python tools/master.py build/Flatland.premaster.wav build/Flatland.master.wav
        [--target -16.0] [--ceiling -1.5] [--chunk 60] [--context 1]

The join step (tools/join_film.py) calls `master()` on the film's 32-bit float pre-master, the
parts' soundtracks concatenated sample-exactly. The master:

1. measures the integrated loudness I of the whole pre-master (ITU-R BS.1770-4, streamed in
   chunks, so a 3¾-hour film needs little memory);
2. sets the gain G = target - I (expected about +3.7 dB) and applies G and the true-peak limiter
   of docs/sound.md § 5.7 with a ceiling of -1.5 dBTP, in chunks of 60 s with 1 s of context on
   either side, writing a 24-bit WAV (RF64 past 4 GB);
3. measures the result as it is written; if I is outside target ± 0.3 LU it corrects G once and
   repeats step 2.

No compressor (sound.md § 7.4). The AAC encode that follows (in join_film.py) may overshoot by a
fraction of a dB; the margin from -1.5 to -1.0 dBTP absorbs it.

The meter here is also the one `tools/check_mix.py` uses: K-weighting by the two BS.1770 biquads
at 48 kHz (sound.md § 5.6), applied as their impulse response (4,096 taps; the rest of the
response holds 6e-19 of its energy) by FFT convolution, which streams across chunks; mean squares
over 400 ms blocks every 100 ms; the absolute gate at -70 LUFS and the relative gate 10 LU under
the absolute-gated mean; momentary (400 ms) and short-term (3 s) loudness from the same 100 ms
sub-blocks; loudness range per EBU Tech 3342. It agrees with ffmpeg's `ebur128` (tests/test_tools.py).

Deviations from the letter of sound.md, with their reasons:

- True peak is measured with a 4x polyphase interpolator (a Kaiser-windowed sinc, beta 8, 32 taps
  per phase), not by FFT zero padding in 32,768-sample segments with 64 samples of overlap
  (§ 5.6). Measured here: the segmented FFT reads a steady 1 kHz sine 0.02 dB high and white
  noise 0.5 dB high, because the wrap-around of each segment rings into its core; the FIR reads
  sines within 0.003 dB up to 10 kHz (0.11 dB low at 20 kHz) and has no segment edges. Where the
  samples are so low that the interpolator cannot reach the level asked for (the sum of the
  absolute taps, 2.39, bounds the gain of any phase), the envelope is left at the sample peak:
  exact for the limiter, which only needs the true peak where it may pass the ceiling, and
  several times faster.
- The integrated loudness is measured with this meter, streamed, rather than with ffmpeg's
  `ebur128`, which prints it with one decimal. `ebur128()` below runs ffmpeg's meter for the final
  check of the film (sound.md § 7.5).
"""

from __future__ import annotations

import argparse
import math
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, field
from functools import cache
from pathlib import Path

import numpy as np

RATE = 48_000
TARGET = -16.0  # LUFS integrated, the finished film (sound.md § 7.4)
TOLERANCE = 0.3  # LU: outside target ± this, the gain is corrected once
CEILING = -1.5  # dBTP, the limiter's ceiling
CHUNK = 60.0  # seconds processed at a time
CONTEXT = 1.0  # seconds of context read on either side of a chunk
LOOKAHEAD = 0.005  # s: the limiter's sliding minimum and its mean (sound.md § 5.7)
RELEASE = 0.080  # s: the limiter's one-pole release, on a 1 ms grid
REPORT_RANGE = 1.0  # dB under the ceiling down to which the master reports exact true peaks
TP_MERGE = 2048  # samples: hot runs closer than this are interpolated as one

# ITU-R BS.1770-4 K-weighting at 48 kHz (sound.md § 5.6)
_SHELF_B = (1.53512485958697, -2.69169618940638, 1.19839281085285)
_SHELF_A = (1.0, -1.69065929318241, 0.73248077421585)
_HIGHPASS_B = (1.0, -2.0, 1.0)
_HIGHPASS_A = (1.0, -1.99004745483398, 0.99007225036621)
K_TAPS = 4_096
K_BLOCK = 1 << 16  # FFT size of the K-weighting's overlap-save blocks (measured: twice as fast
#                    as 2^20 blocks here, cache-friendly; the results agree to 6e-15)

TP_PER_PHASE = 32  # true peak: taps per phase of the 4x interpolator, and its Kaiser beta
TP_BETA = 8.0
TP_BLOCK = 1 << 20  # samples per block of the full true-peak envelope

SUB_BLOCK = RATE // 10  # 100 ms: the meter's hop; momentary = 4 sub-blocks, short-term = 30
FLOOR = 1e-20  # power floor: -200 LUFS stands for silence


def ffmpeg() -> str:
    """The ffmpeg executable: $FFMPEG, or the one bundled with imageio-ffmpeg."""
    path = os.environ.get("FFMPEG")
    if path:
        return path
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _channels_first(x: np.ndarray) -> np.ndarray:
    """(n,) or (n, channels) as a contiguous float64 (channels, n) array."""
    x = np.asarray(x, np.float64)
    if x.ndim == 1:
        x = x[:, None]
    return np.ascontiguousarray(x.T)


def _db(x: float | np.ndarray) -> float | np.ndarray:
    return 20.0 * np.log10(np.maximum(x, 1e-10))


# ── K-weighting ───────────────────────────────────────────────────────────────────────────


def _biquad(b: tuple[float, ...], a: tuple[float, ...], x: list[float]) -> list[float]:
    """A direct-form biquad over a short list (used once, for the impulse response)."""
    y: list[float] = []
    x1 = x2 = y1 = y2 = 0.0
    for v in x:
        out = b[0] * v + b[1] * x1 + b[2] * x2 - a[1] * y1 - a[2] * y2
        x2, x1, y2, y1 = x1, v, y1, out
        y.append(out)
    return y


@cache
def k_impulse(taps: int = K_TAPS) -> np.ndarray:
    """The impulse response of the BS.1770 K-weighting at 48 kHz.

    Args:
        taps: Its length. At 4,096 taps the response left out holds 6e-19 of its energy (the
            high-pass's poles have a radius of 0.995).

    Returns:
        A float64 array.
    """
    impulse = [1.0] + [0.0] * (taps - 1)
    return np.array(_biquad(_HIGHPASS_B, _HIGHPASS_A, _biquad(_SHELF_B, _SHELF_A, impulse)))


@cache
def _k_spectrum(size: int) -> np.ndarray:
    return np.fft.rfft(k_impulse(), size)


class KFilter:
    """K-weighting that streams: feed consecutive chunks; the output is what the recursive
    filter, started at rest before the first chunk, gives. Overlap-save FFT convolution with the
    filter's impulse response; the last `K_TAPS - 1` input samples are kept between calls."""

    def __init__(self) -> None:
        self.history: np.ndarray | None = None

    def __call__(self, x: np.ndarray) -> np.ndarray:
        """K-weight the next chunk.

        Args:
            x: Samples, shape (n, channels) or (n,), float.

        Returns:
            The weighted samples, float64, shape (channels, n).
        """
        xt = _channels_first(x)
        channels, n = xt.shape
        taps = K_TAPS
        if self.history is None or self.history.shape[0] != channels:
            self.history = np.zeros((channels, taps - 1))
        y = np.concatenate([self.history, xt], axis=1)
        self.history = y[:, y.shape[1] - (taps - 1):]
        out = np.empty((channels, n))
        hop = K_BLOCK - (taps - 1)
        for s in range(0, n, hop):
            k = min(hop, n - s)
            seg = y[:, s : s + k + taps - 1]
            size = K_BLOCK if k == hop else 1 << (seg.shape[1] - 1).bit_length()
            z = np.fft.irfft(np.fft.rfft(seg, size, axis=1) * _k_spectrum(size), size, axis=1)
            out[:, s : s + k] = z[:, taps - 1 : taps - 1 + k]
        return out


def k_weight(x: np.ndarray) -> np.ndarray:
    """K-weight a whole signal.

    Args:
        x: Samples, shape (n, channels) or (n,), float.

    Returns:
        The weighted samples, float64, shape (n, channels).
    """
    return KFilter()(x).T


# ── loudness ──────────────────────────────────────────────────────────────────────────────


def _lufs(power: np.ndarray | float) -> np.ndarray | float:
    return -0.691 + 10.0 * np.log10(np.maximum(power, FLOOR))


def windows(powers: np.ndarray, size: int) -> np.ndarray:
    """Mean powers of `size` consecutive 100 ms sub-blocks, one window per sub-block hop.

    Args:
        powers: Sub-block powers (`Meter.sub_blocks()`).
        size: 4 for momentary loudness (400 ms), 30 for short-term (3 s).

    Returns:
        Window powers; window j covers sub-blocks j to j + size - 1.
    """
    if len(powers) < size:
        return np.zeros(0)
    c = np.concatenate([[0.0], np.cumsum(powers)])
    return (c[size:] - c[:-size]) / size


def gated_loudness(powers: np.ndarray) -> float:
    """Integrated loudness of 400 ms block powers, with BS.1770's two gates.

    Args:
        powers: Mean powers of the 400 ms blocks (every 100 ms).

    Returns:
        LUFS; -200 if no block passes the absolute gate.
    """
    if not len(powers):
        return -200.0
    loud = _lufs(powers)
    keep = loud > -70.0
    if not keep.any():
        return -200.0
    relative = _lufs(powers[keep].mean()) - 10.0
    keep &= loud > relative
    return float(_lufs(powers[keep].mean()))


def loudness_range(powers: np.ndarray) -> float:
    """Loudness range per EBU Tech 3342: short-term values (3 s windows of 100 ms sub-block
    powers), gated at -70 LUFS and 20 LU under their mean, from the 10th to the 95th percentile.

    Args:
        powers: Sub-block powers.

    Returns:
        LU; 0 if nothing passes the gates.
    """
    p = windows(powers, 30)
    loud = _lufs(p)
    keep = loud > -70.0
    if not keep.any():
        return 0.0
    relative = _lufs(p[keep].mean()) - 20.0
    values = loud[keep & (loud > relative)]
    if not len(values):
        return 0.0
    return float(np.percentile(values, 95) - np.percentile(values, 10))


@dataclass
class Loudness:
    """What the meter reports for a signal. Loudness in LUFS, range in LU, peaks in dBTP and
    dBFS; -200 stands for silence. `true_peak` is None when it was not measured; a true peak
    below `true_peak_floor` (dBTP) is only known to lie below it."""

    integrated: float
    range: float
    max_momentary: float
    max_short_term: float
    true_peak: float | None
    sample_peak: float
    seconds: float
    true_peak_floor: float = -200.0

    def line(self) -> str:
        """One line for a report."""
        if self.true_peak is None:
            tp = "true peak n/a"
        elif self.true_peak < self.true_peak_floor:
            tp = f"true peak < {self.true_peak_floor:.1f} dBTP"
        else:
            tp = f"true peak {self.true_peak:.2f} dBTP"
        return (f"I {self.integrated:.2f} LUFS, LRA {self.range:.1f} LU, max M "
                f"{self.max_momentary:.1f}, max S {self.max_short_term:.1f} LUFS, {tp}"
                f" (sample peak {self.sample_peak:.2f} dBFS), {self.seconds:.1f} s")


class Meter:
    """A streaming BS.1770-4 loudness meter at 48 kHz.

    Feed consecutive chunks with `feed`; read `integrated()`, `momentary()`, `short_term()`,
    `loudness_range()` at any time. Mono input is metered as dual mono (the same signal on two
    channels), as ManimGX puts a mono voice on both channels of the film (sound.md § 5.6).
    """

    def __init__(self) -> None:
        self.filter = KFilter()
        self.powers: list[np.ndarray] = []
        self._rest = np.zeros(0)
        self.samples = 0
        self.peak = 0.0

    def feed(self, x: np.ndarray) -> None:
        """Meter the next chunk.

        Args:
            x: Samples, shape (n, channels) or (n,), float, at 48 kHz.
        """
        x = np.asarray(x)
        if x.ndim == 1:
            x = x[:, None]
        if not len(x):
            return
        if x.shape[1] == 1:
            x = np.repeat(x, 2, axis=1)
        self.samples += len(x)
        self.peak = max(self.peak, float(np.max(np.abs(x))))
        z = self.filter(x)
        sq = np.concatenate([self._rest, np.einsum("ij,ij->j", z, z)])
        k = len(sq) // SUB_BLOCK
        if k:
            self.powers.append(sq[: k * SUB_BLOCK].reshape(k, SUB_BLOCK).mean(axis=1))
        self._rest = sq[k * SUB_BLOCK :]

    def sub_blocks(self) -> np.ndarray:
        """Power (sum over channels of the mean square of the K-weighted signal) of each complete
        100 ms sub-block so far."""
        return np.concatenate(self.powers) if self.powers else np.zeros(0)

    def momentary(self) -> np.ndarray:
        """Momentary loudness (400 ms windows every 100 ms), LUFS."""
        return _lufs(windows(self.sub_blocks(), 4))

    def short_term(self) -> np.ndarray:
        """Short-term loudness (3 s windows every 100 ms), LUFS."""
        return _lufs(windows(self.sub_blocks(), 30))

    def integrated(self) -> float:
        """Integrated loudness, gated (absolute -70 LUFS, relative -10 LU), LUFS."""
        return gated_loudness(windows(self.sub_blocks(), 4))

    def result(self, true_peak: float | None = None, floor: float = -200.0) -> Loudness:
        """Everything measured so far.

        Args:
            true_peak: The true peak in dBTP, if measured elsewhere.
            floor: The level under which that true peak is only a bound.
        """
        m, s = self.momentary(), self.short_term()
        return Loudness(
            integrated=self.integrated(),
            range=loudness_range(self.sub_blocks()),
            max_momentary=float(m.max()) if len(m) else -200.0,
            max_short_term=float(s.max()) if len(s) else -200.0,
            true_peak=true_peak,
            sample_peak=float(_db(self.peak)),
            seconds=self.samples / RATE,
            true_peak_floor=floor,
        )


def measure(x: np.ndarray, *, true_peak: bool = True, floor: float = -20.0) -> Loudness:
    """Meter a whole signal.

    Args:
        x: Samples, shape (n, channels) or (n,), float, at 48 kHz. Mono counts as dual mono.
        true_peak: Also measure the true peak.
        floor: dBTP down to which the true peak is exact (lower true peaks are reported as the
            sample peak, an underestimate; the report says so).

    Returns:
        Its `Loudness`.
    """
    meter = Meter()
    step = 1 << 22
    for i in range(0, len(x), step):
        meter.feed(x[i : i + step])
    tp = peak_db(x, floor) if true_peak else None
    return meter.result(tp, floor if true_peak else -200.0)


# ── true peak ─────────────────────────────────────────────────────────────────────────────


@cache
def tp_kernels() -> tuple[tuple[np.ndarray, ...], int, float]:
    """The 4x interpolator's phases 1 to 3 (phase 0 is the samples themselves).

    Returns:
        The three kernels (taps h[4 j + p] for j = j0, j0 + 1, ...), j0, and the largest sum
        of absolute taps of a phase (the most a phase can amplify).
    """
    m = np.arange(-2 * TP_PER_PHASE, 2 * TP_PER_PHASE + 1)
    h = np.sinc(m / 4) * np.kaiser(len(m), TP_BETA)
    kernels = tuple(h[(m - p) % 4 == 0].copy() for p in (1, 2, 3))
    j0 = int((m[(m - 1) % 4 == 0][0] - 1) // 4)
    return kernels, j0, max(float(np.abs(k).sum()) for k in kernels)


def _phase_peaks(xt: np.ndarray) -> np.ndarray:
    """For each sample, the largest magnitude of interpolation phases 1 to 3 over the
    channels (zeros outside the given samples)."""
    kernels, j0, _ = tp_kernels()
    out = np.zeros(xt.shape[1])
    for k in kernels:
        for channel in xt:
            y = np.convolve(channel, k)[-j0 : -j0 + len(channel)]
            np.maximum(out, np.abs(y), out=out)
    return out


def tp_envelope(x: np.ndarray, above: float = 0.0) -> np.ndarray:
    """The true-peak envelope: for each sample, the largest magnitude of the 4x oversampled
    signal over its four sub-samples and over the channels.

    Args:
        x: Samples, shape (n, channels) or (n,), float.
        above: Exact only where the true peak may reach this linear level: elsewhere the
            envelope is the sample peak, and the true peak is certainly below `above` (a phase
            amplifies at most by the sum of its absolute taps). 0 computes it everywhere.

    Returns:
        A float64 array of length n.
    """
    xt = _channels_first(x)
    n = xt.shape[1]
    env = np.abs(xt).max(axis=0) if len(xt) else np.zeros(n)
    if not n:
        return env
    _, j0, gain = tp_kernels()
    reach = -j0 + 1  # samples on either side that one output depends on
    if above <= 0:
        for s in range(0, n, TP_BLOCK):
            a, b = max(0, s - 2 * reach), min(n, s + TP_BLOCK + 2 * reach)
            peaks = _phase_peaks(xt[:, a:b])
            keep = slice(s - a, s - a + min(TP_BLOCK, n - s))
            np.maximum(env[s : s + TP_BLOCK], peaks[keep], out=env[s : s + TP_BLOCK])
        return env
    hot = np.flatnonzero(env > above / gain)
    if not len(hot):
        return env
    pad = 3 * reach
    breaks = np.flatnonzero(np.diff(hot) > max(4 * pad, TP_MERGE))
    for a, b in zip(np.concatenate([[hot[0]], hot[breaks + 1]]),
                    np.concatenate([hot[breaks], [hot[-1]]]), strict=True):
        a0, b0 = max(0, a - pad), min(n, b + pad + 1)
        peaks = _phase_peaks(xt[:, a0:b0])
        lo, hi = a - reach - a0 if a - reach > a0 else 0, min(b0, b + reach + 1) - a0
        np.maximum(env[a0 + lo : a0 + hi], peaks[lo:hi], out=env[a0 + lo : a0 + hi])
    return env


def peak_db(x: np.ndarray, floor: float = -200.0) -> float:
    """The true peak of a signal in dBTP (4x oversampled), exact down to `floor` dBTP (below
    it, the sample peak)."""
    if not len(x):
        return -200.0
    return float(_db(np.max(tp_envelope(x, 0.0 if floor <= -200 else 10 ** (floor / 20)))))


# ── the limiter ───────────────────────────────────────────────────────────────────────────


def sliding_min_ahead(x: np.ndarray, width: int) -> np.ndarray:
    """out[n] = min(x[n : n + width]), the window cut short at the end; by doubling.

    Args:
        x: A 1-D array.
        width: The window, in samples (at least 1).

    Returns:
        A new float64 array.
    """
    out = np.array(x, np.float64)
    span = 1
    while span * 2 <= width:
        out = np.minimum(out, np.concatenate([out[span:], np.full(min(span, len(out)), np.inf)]))
        span *= 2
    rest = width - span
    if rest > 0:
        out = np.minimum(out, np.concatenate([out[rest:], np.full(min(rest, len(out)), np.inf)]))
    return out


def mean_behind(x: np.ndarray, width: int) -> np.ndarray:
    """out[n] = mean(x[n - width + 1 : n + 1]), the window cut short at the start."""
    c = np.concatenate([[0.0], np.cumsum(x, dtype=np.float64)])
    n = np.arange(1, len(x) + 1)
    lo = np.maximum(0, n - width)
    return (c[n] - c[lo]) / (n - lo)


def limiter_gain(x: np.ndarray | None, ceiling: float = CEILING, *,
                 lookahead: float = LOOKAHEAD, release: float = RELEASE,
                 envelope: np.ndarray | None = None) -> np.ndarray:
    """The true-peak limiter's gain for each sample (sound.md § 5.7).

    `need = min(1, ceiling / true peak)` per sample; `g1` is the minimum of `need` over the next
    5 ms; `g2` the mean of `g1` over the last 5 ms, so `g2 <= need` everywhere and nothing
    overshoots; then a one-pole release of 80 ms on a 1 ms grid that never rises above `g2`.
    Offline, the whole signal is known, so no signal delay is needed. The release starts at rest
    (no reduction) at the first sample; `master()` gives every chunk a second of context before
    it, after which the start no longer matters (e^-12.5).

    Args:
        x: Samples, shape (n, channels), float, at 48 kHz (unused if `envelope` is given).
        ceiling: The ceiling, dBTP.
        lookahead: The sliding minimum's and the mean's window, seconds.
        release: The release's time constant, seconds.
        envelope: The signal's true-peak envelope, exact wherever it may reach the ceiling
            (`tp_envelope(x, above=10 ** (ceiling / 20))`), if already computed.

    Returns:
        The gain per sample, float64, at most 1.
    """
    limit_ = 10 ** (ceiling / 20)
    peak = tp_envelope(x, above=limit_) if envelope is None else envelope
    need = np.minimum(1.0, limit_ / np.maximum(peak, 1e-12))
    if not len(need) or need.min() >= 1.0:  # nothing to limit
        return np.ones(len(need))
    width = max(1, round(lookahead * RATE))
    g2 = mean_behind(sliding_min_ahead(need, width), width)
    hop = RATE // 1000
    blocks = -(-len(g2) // hop)
    padded = np.concatenate([g2, np.full(blocks * hop - len(g2), g2[-1])])
    grid = padded.reshape(blocks, hop).min(axis=1)
    a = math.exp(-1e-3 / release)
    smooth = np.empty(blocks)
    state = 1.0
    for k, target in enumerate(grid.tolist()):
        state = min(target, a * state + (1.0 - a) * target)
        smooth[k] = state
    gain = np.interp(np.arange(len(g2)), np.arange(blocks) * hop, smooth)
    return np.minimum(gain, g2)


def limit(x: np.ndarray, ceiling: float = CEILING) -> np.ndarray:
    """Limit a whole signal to `ceiling` dBTP.

    Args:
        x: Samples, shape (n, channels) or (n,), float.
        ceiling: dBTP.

    Returns:
        The limited samples, float64, the same shape.
    """
    x = np.asarray(x, np.float64)
    two = x if x.ndim == 2 else x[:, None]
    out = two * limiter_gain(two, ceiling)[:, None]
    return out if x.ndim == 2 else out[:, 0]


# ── files ─────────────────────────────────────────────────────────────────────────────────


def wav_format(frames: int, channels: int, bytes_per_sample: int) -> str:
    """'WAV', or 'RF64' when the data would pass a RIFF file's 4 GB limit."""
    return "RF64" if frames * channels * bytes_per_sample > 4_000_000_000 else "WAV"


def chunks(path: Path, seconds: float = CHUNK, context: float = CONTEXT
           ) -> Iterator[tuple[int, int, int, np.ndarray]]:
    """Read a sound file in chunks with context.

    Args:
        path: A WAV, RF64, or FLAC file at 48 kHz.
        seconds: The chunks' core length.
        context: Context read on either side of a core, seconds.

    Yields:
        (start, stop, skip, samples): the chunk's core [start, stop) in samples, how many
        context samples precede the core in `samples`, and the samples read (core plus context
        on either side, float64, shape (m, channels)).
    """
    import soundfile as sf

    with sf.SoundFile(str(path)) as f:
        if f.samplerate != RATE:
            raise ValueError(f"{path}: {f.samplerate} Hz; the film is {RATE} Hz")
        n, step, pad = f.frames, round(seconds * RATE), round(context * RATE)
        for start in range(0, n, step):
            stop = min(n, start + step)
            a, b = max(0, start - pad), min(n, stop + pad)
            f.seek(a)
            data = f.read(b - a, dtype="float64", always_2d=True)
            yield start, stop, start - a, data


def measure_file(path: Path | str, *, seconds: float = CHUNK) -> Loudness:
    """Meter a sound file's loudness, streamed in chunks (no true peak: see `master()`).

    Args:
        path: Any file soundfile reads (WAV, RF64, FLAC), at 48 kHz.
        seconds: Chunk length.

    Returns:
        Its `Loudness`.
    """
    meter = Meter()
    for _, _, skip, data in chunks(Path(path), seconds, 0.0):
        meter.feed(data[skip:])
    return meter.result()


@dataclass
class MasterReport:
    """What `master()` did. Loudness in LUFS, gains in dB, peaks in dBTP."""

    source: str
    output: str
    seconds: float
    before: Loudness
    gain: float
    after: Loudness
    passes: int
    limited_share: float  # share of samples the limiter turned down by more than 0.01 dB
    max_reduction: float  # dB
    elapsed: float
    notes: list[str] = field(default_factory=list)

    def text(self) -> str:
        """A short report."""
        return "\n".join([
            f"master {self.output}",
            f"  pre-master  {self.before.line()}",
            f"  gain        {self.gain:+.2f} dB ({self.passes} pass{'es' if self.passes > 1 else ''})",
            f"  master      {self.after.line()}",
            f"  limiter     {100 * self.limited_share:.3f} % of samples, at most "
            f"{self.max_reduction:.2f} dB",
            f"  time        {self.elapsed:.1f} s for {self.seconds / 60:.1f} min of sound",
            *[f"  note        {n}" for n in self.notes],
        ])

    def as_dict(self) -> dict:
        """The report as plain data (for JSON)."""
        return asdict(self)


def _process(source: Path, output: Path, gain_db: float, ceiling: float, seconds: float,
             context: float, log: Callable[[str], None]) -> tuple[Loudness, float, float, float]:
    """One pass: gain, limiter, 24-bit output; meters the output as it is written.

    Returns:
        The output's loudness (true peak exact down to `REPORT_RANGE` dB under the ceiling),
        the input's true peak after the gain (dBTP, as exact), the share of limited samples, and
        the largest reduction (dB).
    """
    import soundfile as sf

    info = sf.info(str(source))
    gain = 10 ** (gain_db / 20)
    floor = ceiling - REPORT_RANGE
    above = 10 ** (floor / 20)
    meter = Meter()
    peak_in = peak_out = 0.0
    limited, deepest = 0, 1.0
    fmt = wav_format(info.frames, info.channels, 3)
    tmp = output.with_name(output.stem + ".part" + output.suffix)
    started = time.perf_counter()
    _, j0, _ = tp_kernels()
    edge = 2 * (-j0 + 1)  # context the output's true peak needs at the core's ends
    with sf.SoundFile(str(tmp), "w", RATE, info.channels, subtype="PCM_24", format=fmt) as out:
        for start, stop, skip, data in chunks(source, seconds, context):
            data *= gain
            env = tp_envelope(data, above=above)
            g = limiter_gain(None, ceiling, envelope=env)
            core = slice(skip, skip + (stop - start))
            y = data[core] * g[core, None]
            # the output's true peak, with the samples around the core as context
            a, b = max(0, skip - edge), min(len(data), skip + (stop - start) + edge)
            env_out = tp_envelope(data[a:b] * g[a:b, None], above=above)
            peak_out = max(peak_out, float(env_out[skip - a : skip - a + (stop - start)].max()))
            peak_in = max(peak_in, float(env[core].max()))
            limited += int(np.count_nonzero(g[core] < 10 ** (-0.01 / 20)))
            deepest = min(deepest, float(g[core].min()))
            meter.feed(y)
            out.write(y)
            if (start // round(seconds * RATE)) % 30 == 29:
                log(f"  ... {stop / RATE / 60:.0f} of {info.frames / RATE / 60:.0f} min"
                    f" ({time.perf_counter() - started:.0f} s)")
    os.replace(tmp, output)
    return (meter.result(float(_db(peak_out)), floor), float(_db(peak_in)),
            limited / max(1, info.frames), float(-_db(deepest)))


def master(source: Path | str, output: Path | str, *, target: float = TARGET,
           ceiling: float = CEILING, tolerance: float = TOLERANCE, seconds: float = CHUNK,
           context: float = CONTEXT, log: Callable[[str], None] = print) -> MasterReport:
    """Master the film's pre-master (sound.md § 7.4).

    Args:
        source: The 32-bit float pre-master (WAV or RF64, 48 kHz, stereo).
        output: The 24-bit master to write (WAV, or RF64 past 4 GB).
        target: Integrated loudness to reach, LUFS.
        ceiling: The limiter's ceiling, dBTP.
        tolerance: If the master measures outside target ± this, correct the gain once.
        seconds: Chunk length.
        context: Context on either side of a chunk, seconds.
        log: Where progress goes.

    Returns:
        A `MasterReport`.
    """
    source, output = Path(source), Path(output)
    t0 = time.perf_counter()
    log(f"master: measuring {source.name}")
    before = measure_file(source, seconds=seconds)
    if before.integrated <= -70.0:
        raise ValueError(f"{source}: silent (integrated loudness {before.integrated:.1f} LUFS)")
    gain_db = target - before.integrated
    notes: list[str] = []
    passes = 0
    while True:
        passes += 1
        log(f"master: pass {passes}, gain {gain_db:+.2f} dB, limiter at {ceiling:.1f} dBTP")
        after, peak_in, share, deepest = _process(source, output, gain_db, ceiling, seconds,
                                                  context, log)
        error = after.integrated - target
        if abs(error) <= tolerance or passes == 2:
            if abs(error) > tolerance:
                notes.append(f"still {error:+.2f} LU from the target after the correction")
            break
        notes.append(f"pass 1 measured {after.integrated:.2f} LUFS; gain corrected by {-error:+.2f} dB")
        gain_db -= error
    before.true_peak = peak_in - gain_db  # measured in the pass, after the gain
    before.true_peak_floor = ceiling - REPORT_RANGE - gain_db
    return MasterReport(str(source), str(output), before.seconds, before, gain_db, after, passes,
                        share, deepest, time.perf_counter() - t0, notes)


# ── ffmpeg's meter ────────────────────────────────────────────────────────────────────────


@dataclass
class Ebur128:
    """What ffmpeg's `ebur128` filter reports (one decimal), plus the time of its last block."""

    integrated: float
    range: float
    true_peak: float
    max_momentary: float
    max_short_term: float
    seconds: float

    def line(self) -> str:
        """One line for a report."""
        return (f"I {self.integrated:.1f} LUFS, LRA {self.range:.1f} LU, true peak "
                f"{self.true_peak:.1f} dBTP, max M {self.max_momentary:.1f}, max S "
                f"{self.max_short_term:.1f} LUFS, {self.seconds:.2f} s")


def ebur128(path: Path | str, *, stream: str = "a:0") -> Ebur128:
    """Run ffmpeg's EBU R128 meter (with true peak) over a file's sound (sound.md § 7.5).

    Args:
        path: A sound or video file.
        stream: The stream to meter, as ffmpeg's `-map 0:<stream>`.

    Returns:
        An `Ebur128`.
    """
    run = subprocess.run(
        [ffmpeg(), "-hide_banner", "-nostats", "-v", "verbose", "-i", str(path),
         "-map", f"0:{stream}", "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = run.stderr
    if run.returncode:
        raise RuntimeError(f"ffmpeg ebur128 failed on {path}:\n{log[-2000:]}")
    summary = log[log.rfind("Summary:"):]

    def value(name: str) -> float:
        found = re.search(rf"{name}:\s*(-?[\d.]+|-?inf)", summary)
        return float(found.group(1)) if found else float("nan")

    moments = [float(v) for v in re.findall(r"\bM:\s*(-?[\d.]+)", log)]
    shorts = [float(v) for v in re.findall(r"\bS:\s*(-?[\d.]+)", log)]
    times = re.findall(r"\bt:\s*([\d.]+)", log)
    return Ebur128(
        integrated=value("I"),
        range=value("LRA"),
        true_peak=value("Peak"),
        max_momentary=max(moments) if moments else float("nan"),
        max_short_term=max(shorts) if shorts else float("nan"),
        seconds=float(times[-1]) if times else float("nan"),
    )


def main(argv: list[str]) -> int:
    """The command line: master a pre-master file."""
    parser = argparse.ArgumentParser(description="Master the film's float pre-master "
                                     "(docs/sound.md § 7.4).")
    parser.add_argument("source", type=Path, help="the 32-bit float pre-master WAV")
    parser.add_argument("output", type=Path, help="the 24-bit master WAV to write")
    parser.add_argument("--target", type=float, default=TARGET, help="LUFS (default -16)")
    parser.add_argument("--ceiling", type=float, default=CEILING, help="dBTP (default -1.5)")
    parser.add_argument("--chunk", type=float, default=CHUNK, help="seconds (default 60)")
    parser.add_argument("--context", type=float, default=CONTEXT, help="seconds (default 1)")
    args = parser.parse_args(argv)
    report = master(args.source, args.output, target=args.target, ceiling=args.ceiling,
                    seconds=args.chunk, context=args.context)
    print(report.text())
    tp = report.after.true_peak
    ok = abs(report.after.integrated - args.target) <= TOLERANCE and tp is not None and (
        tp <= args.ceiling + 0.05)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
