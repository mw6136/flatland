"""Loudness, true peak, the bus compressor, the true-peak limiter, and normalization
(docs/sound.md § 5.6, § 5.7).

- Loudness per ITU-R BS.1770-4: K-weighting (the two biquads at 48 kHz, evaluated on the FFT grid),
  mean square over 400 ms blocks every 100 ms (prefix sums), block loudness
  `−0.691 + 10 log10(Σ_channels z)`, absolute gate −70 LUFS, relative gate 10 LU under the
  absolute-gated mean. Measured against ffmpeg's `ebur128` in the prototypes: −16.03 vs −16.0.
- True peak: 4× oversampling by FFT zero padding in segments of 32,768 samples with 64 samples of
  overlap; the largest magnitude, in dBTP.
- Every function takes `loop=True` / `circular=True` for a loop: the K-filter, the detectors, and
  the gain smoothing then see the loop's own end before its start.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from flatland.synth import SR
from flatland.synth.dsp import circular as run_circular
from flatland.synth.dsp import fast_len, samples

_SHELF = ((1.53512485958697, -2.69169618940638, 1.19839281085285), (1.0, -1.69065929318241, 0.73248077421585))
_HIGHPASS = ((1.0, -2.0, 1.0), (1.0, -1.99004745483398, 0.99007225036621))
BLOCK, HOP, SHORT = 0.4, 0.1, 3.0


def k_response(f: np.ndarray) -> np.ndarray:
    """The complex response of the BS.1770 K-weighting (shelf, then high-pass) at f Hz."""
    z = np.exp(-2j * np.pi * np.asarray(f, dtype=np.float64) / SR)
    z2 = z * z

    def biquad(coeffs: tuple[tuple[float, ...], tuple[float, ...]]) -> np.ndarray:
        b, a = coeffs
        return (b[0] + b[1] * z + b[2] * z2) / (a[0] + a[1] * z + a[2] * z2)

    return biquad(_SHELF) * biquad(_HIGHPASS)


@lru_cache(maxsize=6)
def _k_on_grid(size: int) -> np.ndarray:
    h = k_response(np.fft.rfftfreq(size, 1.0 / SR))[:, None]
    h.flags.writeable = False
    return h


def kweight(x: np.ndarray, *, circular: bool = False) -> np.ndarray:
    """x K-weighted, `(n, channels)` float64; circular for a loop (0.5 s of context: the
    filter's memory is about 0.1 s)."""
    X = np.asarray(x, dtype=np.float64)
    X = X[:, None] if X.ndim == 1 else X
    n = len(X)
    c = min(n, samples(0.5)) if circular else 0
    if c:
        X = np.concatenate([X[-c:], X, X[:c]])
    size = fast_len(len(X) + (0 if circular else samples(0.5)))
    y = np.fft.irfft(np.fft.rfft(X, size, axis=0) * _k_on_grid(size), size, axis=0)
    return y[c : c + n]


def meter(x: np.ndarray, *, loop: bool = False) -> tuple[float, float]:
    """`(integrated LUFS, largest momentary LUFS)` from one K-weighting (see `lufs` and
    `max_momentary` for the conventions)."""
    X = np.asarray(x)
    n = len(X)
    if not loop:
        X = np.concatenate([X, np.zeros((samples(BLOCK),) + X.shape[1:], X.dtype)])
    z = _block_power(_prepared(X, loop), BLOCK, HOP)
    inside = len(z) if loop else max(0, (n - samples(BLOCK)) // samples(HOP) + 1)
    return _gated(z[:inside]), (float(np.max(_loudness(z))) if len(z) else -math.inf)


def _block_power(y: np.ndarray, block: float, hop: float) -> np.ndarray:
    """Mean square per block, summed over channels: blocks of `block` s every `hop` s
    (prefix sums in float64)."""
    blk, step = samples(block), samples(hop)
    if len(y) < blk:
        return np.zeros(0)
    cs = np.concatenate([np.zeros((1, y.shape[1])), np.cumsum(np.square(y, dtype=np.float64), axis=0)])
    starts = np.arange(0, len(y) - blk + 1, step)
    return np.sum((cs[starts + blk] - cs[starts]) / blk, axis=1)


def _gated(z: np.ndarray) -> float:
    """BS.1770-4 gating of block powers: absolute −70 LUFS, relative −10 LU."""
    if not len(z):
        return -math.inf
    lk = _loudness(z)
    gated = lk > -70.0
    if not gated.any():
        return -math.inf
    relative = float(_loudness(np.mean(z[gated]))) - 10.0
    gated &= lk > relative
    return float(_loudness(np.mean(z[gated])))


def _loudness(z: np.ndarray) -> np.ndarray:
    return -0.691 + 10.0 * np.log10(np.maximum(z, 1e-30))


def _prepared(x: np.ndarray, loop: bool) -> np.ndarray:
    y = kweight(x, circular=loop)
    return np.concatenate([y, y]) if loop else y


def lufs(x: np.ndarray, *, loop: bool = False) -> float:
    """Integrated loudness (BS.1770-4) in LUFS; a loop is measured over two periods, so the
    gating sees the seam. −inf for silence or a signal shorter than one 400 ms block."""
    return _gated(_block_power(_prepared(x, loop), BLOCK, HOP))


def momentary(x: np.ndarray, *, loop: bool = False) -> np.ndarray:
    """Momentary loudness (400 ms blocks every 100 ms), LUFS per block."""
    return _loudness(_block_power(_prepared(x, loop), BLOCK, HOP))


def short_term(x: np.ndarray, *, loop: bool = False) -> np.ndarray:
    """Short-term loudness (3 s blocks every 100 ms), LUFS per block."""
    return _loudness(_block_power(_prepared(x, loop), SHORT, HOP))


def max_momentary(x: np.ndarray, *, loop: bool = False) -> float:
    """The largest momentary loudness. A one-shot is followed by 400 ms of silence for the
    measurement, so a sound shorter than a block (a 0.15 s tick) is measured as heard."""
    X = np.asarray(x, dtype=np.float64)
    if not loop:
        X = np.concatenate([X, np.zeros((samples(BLOCK),) + X.shape[1:])])
    m = momentary(X, loop=loop)
    return float(np.max(m)) if len(m) else -math.inf


OVERSHOOT = 10.0 ** (6.0 / 20.0)
"""How far above its samples a segment's true peak is assumed able to go (6 dB: the 4×
interpolated overshoot of music is under 1 dB, and under 3 dB for any band-limited burst)."""


def peaks_4x(x: np.ndarray, *, circular: bool = False, floor: float = 0.0, segment: int = 1 << 15,
             overlap: int = 64) -> np.ndarray:
    """The true peak of every sample: the largest magnitude of its 4 oversampled points over
    all channels (FFT zero padding in power-of-two segments).

    Args:
        x: Mono or stereo samples.
        circular: x is a loop.
        floor: Segments whose samples all stay under `floor / OVERSHOOT` cannot reach `floor`:
            they get their sample magnitudes instead of being oversampled (0 oversamples all).
        segment: FFT size of a segment.
        overlap: Samples of context on each side of a segment.
    """
    X = np.asarray(x, dtype=np.float64)
    X = X[:, None] if X.ndim == 1 else X
    n, channels = X.shape
    if circular and n:
        c = min(n, overlap)
        ext = np.concatenate([X[-c:], X, X[:c]])
        return peaks_4x(ext, floor=floor, segment=segment, overlap=overlap)[c : c + n]
    step = segment - 2 * overlap  # each power-of-two segment yields `step` samples
    out = np.max(np.abs(X), axis=1)
    seg = np.zeros((segment, channels))
    up_spec = np.zeros((2 * segment + 1, channels), dtype=np.complex128)
    half = segment // 2
    skip = floor / OVERSHOOT
    for s in range(0, n, step):
        e = min(step, n - s)
        if floor > 0 and float(np.max(out[s : s + e])) < skip:
            continue
        a, b = s - overlap, min(n, s + step + overlap)
        seg[:] = 0.0
        seg[max(0, -a) : max(0, -a) + b - max(0, a)] = X[max(0, a) : b]
        up_spec[: half + 1] = np.fft.rfft(seg, axis=0)
        up_spec[half] *= 0.5  # split the Nyquist bin between its two images
        up = np.fft.irfft(up_spec, 4 * segment, axis=0)
        block = np.abs(up[4 * overlap : 4 * (overlap + e)]).reshape(e, 4, channels)
        out[s : s + e] = block.max(axis=(1, 2)) * 4.0
    return out


def true_peak(x: np.ndarray, *, loop: bool = False) -> float:
    """The true peak in dBTP (4× oversampled; only segments within 6 dB of the loudest sample
    can hold it, so only they are oversampled)."""
    if len(x) == 0:
        return -math.inf
    top = float(np.max(np.abs(x)))
    if top == 0.0:
        return -math.inf
    return float(20.0 * np.log10(np.max(peaks_4x(x, circular=loop, floor=top)) + 1e-30))


def compress(x: np.ndarray, *, threshold: float = -26.0, ratio: float = 1.5, knee: float = 6.0,
             attack: float = 0.03, release: float = 0.3, window: float = 0.05,
             circular: bool = False) -> np.ndarray:
    """The gentle bus compressor of the music cues (sound.md § 5.7).

    An RMS detector over `window` seconds on a 10 ms grid, a soft-knee static curve, one-pole
    attack and release smoothing on the grid, the gain interpolated to samples. Circular for a
    loop (6 s of context, twenty release times, so the gain at the seam is the steady state).

    Args:
        x: Stereo or mono samples.
        threshold: dBFS of the detector (mean square of all channels).
        ratio: Compression ratio above the knee.
        knee: Soft knee width in dB.
        attack: Attack time constant in seconds.
        release: Release time constant in seconds.
        window: RMS window in seconds.
        circular: x is a loop.
    """
    if circular:
        return run_circular(lambda z: compress(z, threshold=threshold, ratio=ratio, knee=knee, attack=attack,
                                               release=release, window=window), x, 20 * release)
    X = np.asarray(x, dtype=np.float64)
    two = X.ndim == 2
    X2 = X if two else X[:, None]
    n = len(X2)
    hop = SR // 100
    count = -(-n // hop)
    padded = np.zeros((count * hop, X2.shape[1]))
    padded[:n] = X2
    ms = np.mean(padded.reshape(count, hop, -1) ** 2, axis=(1, 2))
    k = max(1, round(window * SR / hop))
    ms = np.convolve(ms, np.ones(k) / k, mode="same")
    over = 10.0 * np.log10(ms + 1e-20) - threshold
    slope = 1.0 - 1.0 / ratio
    gr = np.where(over <= -knee / 2, 0.0,
                  np.where(over >= knee / 2, over * slope, slope * (over + knee / 2) ** 2 / (2 * knee)))
    ca, cr = math.exp(-0.01 / attack), math.exp(-0.01 / release)
    smooth = np.empty(count)
    g = 0.0
    for i, v in enumerate(gr.tolist()):
        c = ca if v > g else cr
        g = c * g + (1.0 - c) * v
        smooth[i] = g
    gain = 10.0 ** (-smooth / 20.0)
    per_sample = np.interp(np.arange(n), np.arange(count) * hop + hop / 2, gain)
    return X * (per_sample[:, None] if two else per_sample)


def _sliding_min(a: np.ndarray, w: int) -> np.ndarray:
    """`out[i] = min(a[i : i + w])` (fewer at the end), by doubling."""
    out = a.copy()
    span = 1
    while span < w:
        step = min(span, w - span)
        out[: len(out) - step] = np.minimum(out[: len(out) - step], out[step:])
        span += step
    return out


def limit(x: np.ndarray, *, ceiling: float = -1.0, lookahead: float = 0.005, release: float = 0.08,
          circular: bool = False, peaks: np.ndarray | None = None, _depth: int = 0) -> np.ndarray:
    """The offline true-peak limiter (sound.md § 5.7).

    `need = min(1, ceiling/peak)` per sample from the 4× oversampled signal; `g1` the minimum of
    `need` over the next `lookahead`; `g2` the mean of `g1` over the last `lookahead`, so
    `g2 ≤ need` everywhere and nothing overshoots; a one-pole release on a 1 ms grid, never
    above `g2`. Circular for a loop (2 s of context). Returns x unchanged if nothing exceeds.
    `peaks` may pass x's `peaks_4x` if already known.
    """
    c = 10.0 ** (ceiling / 20.0)
    pk = peaks_4x(x, circular=circular, floor=c) if peaks is None else peaks
    if not len(pk) or float(np.max(pk)) <= c:
        return np.asarray(x, dtype=np.float64)
    if circular:
        return run_circular(lambda z: limit(z, ceiling=ceiling, lookahead=lookahead, release=release),
                            x, 25 * release)
    X = np.asarray(x, dtype=np.float64)
    n = len(X)
    need = np.minimum(1.0, c / np.maximum(pk.astype(np.float64), 1e-12))
    w = max(1, samples(lookahead))
    g1 = _sliding_min(need, w)
    cs = np.concatenate([[0.0], np.cumsum(np.concatenate([np.full(w - 1, 1.0), g1]))])
    g2 = np.minimum(((cs[w:] - cs[:-w]) / w)[:n], need)
    hop = SR // 1000
    gh = np.minimum.reduceat(g2, np.arange(0, n, hop))
    cr = math.exp(-0.001 / release)
    curve = np.empty(len(gh))
    prev = 1.0
    for i, v in enumerate(gh.tolist()):
        prev = v if v < prev else cr * prev + (1.0 - cr) * v
        curve[i] = prev
    g = np.minimum(g2, np.interp(np.arange(n), np.arange(len(gh)) * hop + hop / 2, curve))
    y = X * (g[:, None] if X.ndim == 2 else g)
    # a gain that moves within the interpolation kernel can leave a small overshoot: pass again
    again = peaks_4x(y, floor=c)
    if float(np.max(again)) > c and _depth < 3:
        return limit(y, ceiling=ceiling, lookahead=lookahead, release=release, peaks=again, _depth=_depth + 1)
    return y


def loudness(x: np.ndarray, mode: str, *, loop: bool = False) -> float:
    """The loudness a file is normalized by: "integrated" (LUFS) or "momentary" (the largest
    momentary loudness)."""
    if mode == "integrated":
        return lufs(x, loop=loop)
    if mode == "momentary":
        return max_momentary(x, loop=loop)
    raise ValueError(f"unknown loudness mode {mode!r}")


def mode_for(kind: str, seconds: float) -> str:
    """sound.md § 2.2: loops and one-shots of 3 s or more by integrated loudness, shorter
    one-shots by their largest momentary loudness."""
    return "integrated" if kind == "loop" or seconds >= 3.0 else "momentary"


def normalize(x: np.ndarray, target: float = -20.0, *, mode: str = "integrated",
              loop: bool = False) -> tuple[np.ndarray, float]:
    """x scaled to `target` loudness; returns `(y, gain_db)`.

    Raises:
        ValueError: If x is silent.
    """
    measured = loudness(x, mode, loop=loop)
    if not math.isfinite(measured):
        raise ValueError("cannot normalize silence")
    gain_db = target - measured
    return np.asarray(x, dtype=np.float64) * 10.0 ** (gain_db / 20.0), gain_db
