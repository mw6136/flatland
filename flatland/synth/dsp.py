"""Signal plumbing for the score: placement, envelopes, filters, noise, loops (docs/sound.md § 5).

Conventions: sample rate `SR` (48 kHz); mono signals are 1-D float64 arrays, stereo ones `(n, 2)`;
time in seconds. No per-sample Python loops: loops run over blocks, frames, or 1 to 10 ms hops.

Loops are periodic arrays of exactly `L` samples. Anything time-dependent that is applied to a
loop (filters, reverb, dynamics) runs *circularly*, so that the result is what endless playback
produces and the seam is not special.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np

from flatland.synth import SR

GainFn = Callable[[np.ndarray, np.ndarray], np.ndarray]
"""A time-varying magnitude response: `gain_fn(t, f)` with frame-center times `t` (seconds,
shape `(B, 1)`) and frequencies `f` (Hz, shape `(1, F)`), broadcasting to `(B, F)` gains."""


# ── basics ──────────────────────────────────────────────────────────────────────────────────


def t_axis(n: int, start: int = 0) -> np.ndarray:
    """Sample times in seconds: `(start + arange(n)) / SR`."""
    return (np.arange(n, dtype=np.float64) + start) / SR


def samples(seconds: float) -> int:
    """`round(seconds × SR)`: the sample count or index of a time."""
    return round(seconds * SR)


def fast_len(n: int) -> int:
    """The smallest 5-smooth integer (2^a 3^b 5^c) at or above n: a fast FFT size."""
    if n <= 16:
        return max(1, n)
    best = 1 << (n - 1).bit_length()
    f5 = 1
    while f5 < best:
        f35 = f5
        while f35 < best:
            q = f35
            while q < n:
                q *= 2
            best = min(best, q)
            f35 *= 3
        f5 *= 5
    return best


def pan_gains(pan: float) -> tuple[float, float]:
    """Constant-power pan law: `L = cos θ`, `R = sin θ`, `θ = (pan + 1)π/4`, pan in [-1, 1]."""
    theta = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * math.pi / 4.0
    return math.cos(theta), math.sin(theta)


def stereo(x: np.ndarray, pan: float = 0.0, gain: float = 1.0) -> np.ndarray:
    """A stereo copy of x: mono is panned with the constant-power law, stereo is scaled."""
    if x.ndim == 1:
        gl, gr = pan_gains(pan)
        return np.stack([x * (gain * gl), x * (gain * gr)], axis=1)
    return x * gain


def place(buf: np.ndarray, x: np.ndarray, at: float, pan: float = 0.0, gain: float = 1.0,
          *, loop: bool = False) -> None:
    """Add x into the stereo buffer at time `at` (in place).

    Args:
        buf: Stereo buffer `(n, 2)`.
        x: Mono (panned with the constant-power law) or stereo samples.
        at: Start time in seconds (rounded to the nearest sample).
        pan: -1 left to 1 right, for mono x.
        gain: Linear gain.
        loop: Wrap what runs past the end (and negative times) around to the start.
    """
    n = len(buf)
    i = samples(at)
    y = stereo(x, pan, gain)
    if loop:
        i %= n
        while len(y):
            k = min(len(y), n - i)
            buf[i : i + k] += y[:k]
            y, i = y[k:], 0
        return
    if i < 0:
        y, i = y[-i:], 0
    if i >= n:
        return
    k = min(len(y), n - i)
    buf[i : i + k] += y[:k]


# ── envelopes ───────────────────────────────────────────────────────────────────────────────


def rise(n: int) -> np.ndarray:
    """A cosine rise of n samples from 0 toward 1: `½ − ½ cos(π k/n)`."""
    return 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / max(n, 1))


def adsr(n: int, attack: float, decay: float, sustain: float, release: float, hold: float) -> np.ndarray:
    """An envelope of n samples with cosine segments (sound.md § 5.3).

    Rises over `attack`, decays to `sustain` over `decay`, holds until `hold` seconds, then falls
    to 0 over `release` (from whatever level it has reached). Computed segment by segment.
    """
    env = np.full(n, float(sustain))
    a = min(n, samples(attack))
    d_end = min(n, samples(attack + decay))
    h = min(n, samples(hold))
    if a > 0:
        env[:a] = 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / max(attack * SR, 1e-9))
    if d_end > a:
        k = np.arange(a, d_end) - attack * SR
        env[a:d_end] = 1.0 - (1.0 - sustain) * (0.5 - 0.5 * np.cos(np.pi * k / max(decay * SR, 1e-9)))
    if h < n:
        r = min(n - h, samples(release))
        if r > 0:
            k = np.arange(h, h + r) - hold * SR
            env[h : h + r] *= 0.5 + 0.5 * np.cos(np.pi * np.clip(k / max(release * SR, 1e-9), 0.0, 1.0))
        env[h + r :] = 0.0
    return env


def fade(x: np.ndarray, fade_in: float = 0.0, fade_out: float = 0.0) -> np.ndarray:
    """x with cosine fades of those lengths (seconds) at its ends (a new array)."""
    y = np.array(x, dtype=np.float64, copy=True)
    for seconds, head in ((fade_in, True), (fade_out, False)):
        k = min(len(y), samples(seconds))
        if k > 0:
            r = rise(k)
            r = r if y.ndim == 1 else r[:, None]
            if head:
                y[:k] *= r
            else:
                y[len(y) - k :] *= r[::-1]
    return y


def attack(x: np.ndarray, seconds: float) -> np.ndarray:
    """x with a linear ramp over its first `seconds` (in place, and returned): the 0.8 to 3 ms
    attack of struck and plucked sounds."""
    k = min(len(x), max(1, samples(seconds)))
    r = np.linspace(0.0, 1.0, k, endpoint=False)
    x[:k] *= r if x.ndim == 1 else r[:, None]
    return x


# ── static filters (one FFT) ────────────────────────────────────────────────────────────────


def lowpass(fc: float, order: int = 2) -> Callable[[np.ndarray], np.ndarray]:
    """A Butterworth-like magnitude response `1/sqrt(1 + (f/fc)^(2·order))` (6·order dB an octave)."""
    return lambda f: 1.0 / np.sqrt(1.0 + (np.asarray(f) / fc) ** (2 * order))


def highpass(fc: float, order: int = 2) -> Callable[[np.ndarray], np.ndarray]:
    """The magnitude response `1/sqrt(1 + (fc/f)^(2·order))`."""
    return lambda f: 1.0 / np.sqrt(1.0 + (fc / np.maximum(np.asarray(f), 1e-6)) ** (2 * order))


def bandpass(lo: float, hi: float, order: int = 2, slope: float = 0.0) -> Callable[[np.ndarray], np.ndarray]:
    """The noise band of sound.md § 5.2: `1/sqrt(1 + (lo/f)^4) · 1/sqrt(1 + (f/hi)^4)` for
    order 2, with an optional tilt `(f/1000)^(slope/6.02)` (slope in dB an octave)."""
    hp, lp = highpass(lo, order), lowpass(hi, order)

    def response(f: np.ndarray) -> np.ndarray:
        g = hp(f) * lp(f)
        if slope:
            g = g * (np.maximum(np.asarray(f), 1.0) / 1000.0) ** (slope / 6.02)
        return g

    return response


def gaussian_band(center: float, sigma: float) -> Callable[[np.ndarray], np.ndarray]:
    """A Gaussian magnitude response around `center` Hz with standard deviation `sigma` Hz."""
    return lambda f: np.exp(-0.5 * ((np.asarray(f) - center) / sigma) ** 2)


def fft_filter(x: np.ndarray, response: Callable[[np.ndarray], np.ndarray], *, circular: bool = False,
               pad: float = 0.5) -> np.ndarray:
    """x filtered by a magnitude (or complex) response with one big FFT (sound.md § 5.4).

    Args:
        x: Mono or stereo samples.
        response: `response(f)` for frequencies in Hz; real values filter with zero phase.
        circular: Treat x as one period of a loop (the FFT size is exactly len(x)).
        pad: Seconds of zero padding for a linear filter (the response's ringing goes there).

    Returns:
        The filtered signal, as long as x.
    """
    n = len(x)
    if n == 0:
        return np.array(x, dtype=np.float64)
    size = n if circular else fast_len(n + samples(pad))
    h = response(np.fft.rfftfreq(size, 1.0 / SR))
    spectrum = np.fft.rfft(x, size, axis=0)
    if x.ndim == 2:
        h = np.asarray(h)[:, None]
    return np.fft.irfft(spectrum * h, size, axis=0)[:n]


# ── time-varying filter (STFT) ──────────────────────────────────────────────────────────────


def breathing_lowpass(lo: float, hi: float, period: float, order: int = 2, phase: float = 0.0) -> GainFn:
    """The pads' breathing low-pass (sound.md § 5.2): `1/sqrt(1 + (f/fc)^(2·order))` with
    `fc(t) = lo · (hi/lo)^((1 − cos(2π t/P + phase))/2)`. For a loop, P must divide the period."""

    def gain(t: np.ndarray, f: np.ndarray) -> np.ndarray:
        fc = lo * (hi / lo) ** ((1.0 - np.cos(2.0 * np.pi * t / period + phase)) / 2.0)
        return butterworth(f / fc, order)

    return gain


def butterworth(ratio: np.ndarray, order: int) -> np.ndarray:
    """`1/sqrt(1 + ratio^(2·order))`, the power by repeated multiplication (fast)."""
    r2 = ratio * ratio
    p = r2
    for _ in range(order - 1):
        p = p * r2
    return 1.0 / np.sqrt(1.0 + p)


def sweep_lowpass(times: tuple[float, float], cutoffs: tuple[float, float], order: int = 2) -> GainFn:
    """A low-pass whose cutoff moves exponentially from `cutoffs[0]` to `cutoffs[1]` between
    `times[0]` and `times[1]` (seconds) and stays put outside them."""
    (t0, t1), (c0, c1) = times, cutoffs

    def gain(t: np.ndarray, f: np.ndarray) -> np.ndarray:
        a = np.clip((t - t0) / max(t1 - t0, 1e-9), 0.0, 1.0)
        fc = c0 * (c1 / c0) ** a
        return butterworth(f / fc, order)

    return gain


def stft_filter(x: np.ndarray, gain_fn: GainFn, *, circular: bool = False, frame: int = 4096,
                hop: int = 1024, t0: float = 0.0) -> np.ndarray:
    """x through a time-varying magnitude filter: STFT, square-root Hann analysis and synthesis,
    weighted overlap-add (sound.md § 5.2).

    Args:
        x: Mono or stereo samples.
        gain_fn: The response, evaluated once per frame at the frame's center time (see `GainFn`).
        circular: x is one period of a loop: frames run round the circle (frame starts at
            multiples of `hop` from the loop's start, the last ones wrapping), so the result is
            seamless and equals the steady state of endless playback.
        frame: Frame length in samples.
        hop: Hop in samples.
        t0: Time of x's first sample, added to the frame times.

    Returns:
        The filtered signal, as long as x.
    """
    mono = x.ndim == 1
    X = np.asarray(x, dtype=np.float64)
    if not mono and X.shape[1] == 2 and np.array_equal(X[:, 0], X[:, 1]):  # centered: filter once
        y = stft_filter(X[:, 0], gain_fn, circular=circular, frame=frame, hop=hop, t0=t0)
        return np.stack([y, y], axis=1)
    X = X[:, None] if mono else X
    n, channels = X.shape
    if n == 0:
        return np.array(x, dtype=np.float64)
    window = np.sqrt(np.hanning(frame + 1)[:-1])
    freqs = np.fft.rfftfreq(frame, 1.0 / SR)[None, :]
    if circular:
        count = -(-n // hop)
        ext = count * hop + frame
        src = X[np.arange(ext) % n]
        starts = np.arange(count) * hop
        centers = ((starts + frame / 2) % n) / SR + t0
    else:
        src = np.concatenate([np.zeros((frame, channels)), X, np.zeros((frame + hop, channels))])
        ext = len(src)
        count = (ext - frame) // hop + 1
        starts = np.arange(count) * hop
        centers = (starts + frame / 2 - frame) / SR + t0
    out = np.zeros((ext + frame, channels))
    norm = np.zeros(ext + frame)
    w2 = window**2
    view = np.lib.stride_tricks.sliding_window_view(src, frame, axis=0)  # (positions, C, frame)
    ratio = frame // hop
    batch = 128 * ratio  # a multiple of frame/hop: each batch starts on a frame of set 0
    for b0 in range(0, count, batch):
        idx = starts[b0 : b0 + batch]
        spec = np.fft.rfft(view[idx] * window, axis=2)
        g = gain_fn(centers[b0 : b0 + batch][:, None], freqs)
        g = np.broadcast_to(g, (len(idx), freqs.shape[1]))
        seg = np.fft.irfft(spec * g[:, None, :], frame, axis=2) * window  # (B, C, frame)
        seg = seg.transpose(0, 2, 1)  # (B, frame, C)
        for r in range(min(ratio, len(idx))):
            # frames r, r + ratio, … start a whole frame apart: they tile without overlapping
            part = seg[r::ratio]
            s = idx[r]
            k = len(part) * frame
            if frame % hop == 0:
                out[s : s + k] += part.reshape(k, channels)
                norm[s : s + k] += np.tile(w2, len(part))
            else:  # pragma: no cover (hops that do not divide the frame)
                for j, piece in enumerate(part):
                    p = idx[r + j * ratio]
                    out[p : p + frame] += piece
                    norm[p : p + frame] += w2
    out, norm = out[:ext], norm[:ext]
    if circular:
        out = wrap_loop(out, n)
        norm = wrap_loop(norm, n)
    else:
        out, norm = out[frame : frame + n], norm[frame : frame + n]
    y = out / np.maximum(norm, 1e-12)[:, None]
    return y[:, 0] if mono else y


# ── noise ───────────────────────────────────────────────────────────────────────────────────


def white(n: int, rng: np.random.Generator, channels: int = 1) -> np.ndarray:
    """White Gaussian noise (`rng.standard_normal`), mono or `(n, channels)`."""
    return rng.standard_normal(n) if channels == 1 else rng.standard_normal((n, channels))


def band_noise(n: int, lo: float, hi: float, *, rng: np.random.Generator, slope: float = 0.0,
               order: int = 2, channels: int = 1, circular: bool = False) -> np.ndarray:
    """Band-limited noise with unit RMS (sound.md § 5.2): white noise through `bandpass`.

    With `circular=True` the noise is filtered round the circle, so it is periodic in n samples:
    a seamless noise loop without a crossfade.
    """
    y = fft_filter(white(n, rng, channels), bandpass(lo, hi, order, slope), circular=circular)
    return y / (np.sqrt(np.mean(y**2)) + 1e-20)


# ── loops ───────────────────────────────────────────────────────────────────────────────────


def wrap_loop(buf: np.ndarray, period: int) -> np.ndarray:
    """Fold everything after sample `period` back onto the start, repeatedly (sound.md § 5.8
    step 3): the tails of notes near the end ring on into the start, as in endless playback."""
    out = np.array(buf[:period], dtype=np.float64, copy=True)
    if len(out) < period:
        out = np.concatenate([out, np.zeros((period - len(out),) + buf.shape[1:])])
    rest = buf[period:]
    while len(rest):
        seg = rest[:period]
        out[: len(seg)] += seg
        rest = rest[period:]
    return out


def circular(fn: Callable[[np.ndarray], np.ndarray], x: np.ndarray, context: float) -> np.ndarray:
    """Apply fn to a loop padded with its own end before and its start after, keep the middle.

    For processes with a finite memory shorter than `context` seconds the result equals the
    steady state of endless playback, so the seam is continuous.
    """
    c = min(len(x), samples(context))
    if c == 0:
        return fn(x)
    padded = np.concatenate([x[-c:], x, x[:c]])
    return fn(padded)[c : c + len(x)]


def loop_crossfade(x: np.ndarray, period: int, xf: float = 2.0) -> np.ndarray:
    """A noise loop of `period` samples from a render `period + xf` seconds long (sound.md § 5.8
    step 9): the last `xf` seconds are crossfaded into the first with equal-power curves
    (`sin`, `cos`), which keeps the level of uncorrelated noise constant across the seam."""
    m = samples(xf)
    if len(x) < period + m:
        raise ValueError(f"loop_crossfade needs {period + m} samples, got {len(x)}")
    y = np.array(x[:period], dtype=np.float64, copy=True)
    phi = 0.5 * np.pi * np.arange(m) / m
    up, down = np.sin(phi), np.cos(phi)
    if x.ndim == 2:
        up, down = up[:, None], down[:, None]
    y[:m] = x[:m] * up + x[period : period + m] * down
    return y


def exact_period(period: float) -> float:
    """A loop's period as its file holds it: `round(period × SR)/SR` seconds (87.2727… s of
    `bed_home` are 4,189,091 samples, 87.272729 s)."""
    return samples(period) / SR


def quantize(freq: float, period: float) -> float:
    """A frequency rounded to whole cycles in a loop of `period` seconds (sound.md § 5.8 step 4):
    `round(f · T)/T` with T the sample-exact period, at least one cycle."""
    T = exact_period(period)
    return max(1, round(freq * T)) / T


def ensure_period(period_seconds: float, divisor_seconds: float) -> float:
    """The modulation period nearest to `divisor_seconds` that divides the (sample-exact) loop."""
    T = exact_period(period_seconds)
    return T / max(1, round(T / divisor_seconds))


# ── a stem being built ──────────────────────────────────────────────────────────────────────


class Track:
    """A stem of a cue: events placed in time, steady generators, and filters, finished once.

    For a loop, events (notes with their decays) go into a buffer longer than the period and
    are folded (`wrap_loop`); steady generators (drones, held pads, LFOs: anything continuous)
    are rendered over exactly one period and must be periodic in it; filters run circularly.
    `finish()` also measures what sound.md § 9 asks of the "linear" render: the fold compared
    with an independent sum of the periods of an unfolded render, and every steady generator
    rendered a second past the period compared with its own start.

    Args:
        seconds: The loop's period, or the one-shot's length.
        loop: Whether the stem is a loop.
        tail: Seconds of room after the end for decays (the buffer grows if needed for loops;
            a one-shot drops what falls past its length plus `tail`).
    """

    def __init__(self, seconds: float, *, loop: bool = False, tail: float = 8.0) -> None:
        self.seconds = float(seconds)
        self.loop = loop
        self.n = samples(seconds)
        self._buf = np.zeros((self.n + samples(tail), 2))
        self._steady: list[tuple[Callable[[int], np.ndarray], float, float]] = []
        self._filters: list[tuple[GainFn, int, int]] = []
        self.fold_error = 0.0
        self.periodicity_error = 0.0
        self.events = 0

    def place(self, x: np.ndarray, at: float, *, pan: float = 0.0, gain: float = 1.0) -> None:
        """Add a sound (mono, panned; or stereo) starting at `at` seconds.

        In a loop, an onset at or after the period (or before 0) wraps round.
        """
        i = samples(at)
        if self.loop:
            i %= self.n
        y = stereo(np.asarray(x, dtype=np.float64), pan, gain)
        if i < 0:
            y, i = y[-i:], 0
        end = i + len(y)
        if end > len(self._buf):
            if self.loop:
                self._buf = np.concatenate([self._buf, np.zeros((end - len(self._buf), 2))])
            else:
                y = y[: max(0, len(self._buf) - i)]
                end = i + len(y)
        self._buf[i:end] += y
        self.events += 1

    def steady(self, fn: Callable[[int], np.ndarray], *, pan: float = 0.0, gain: float = 1.0) -> None:
        """Add a continuous generator: `fn(n)` returns n samples (mono or stereo) of a sound
        that, in a loop, is periodic in the period (quantize its frequencies with `quantize`)."""
        self._steady.append((fn, pan, gain))

    def filter(self, gain_fn: GainFn, *, frame: int = 4096, hop: int = 1024) -> None:
        """Run the finished stem through a time-varying filter (`stft_filter`), circularly for
        a loop; filters apply in the order given."""
        self._filters.append((gain_fn, frame, hop))

    def finish(self) -> np.ndarray:
        """The stem: `(n, 2)` float64, folded and periodic for a loop."""
        n = self.n
        if self.loop:
            y = wrap_loop(self._buf, n)
            periods = -(-len(self._buf) // n)
            padded = np.zeros((periods * n, 2))
            padded[: len(self._buf)] = self._buf
            linear_middle = padded.reshape(periods, n, 2).sum(axis=0)
            self.fold_error = float(np.max(np.abs(y - linear_middle))) if n else 0.0
            w = min(n, SR)
            for fn, pan, gain in self._steady:
                s = stereo(np.asarray(fn(n + w), dtype=np.float64), pan, gain)
                y += s[:n]
                err = float(np.max(np.abs(s[n : n + w] - s[:w]))) if w else 0.0
                self.periodicity_error = max(self.periodicity_error, err)
        else:
            y = np.array(self._buf[:n], copy=True)
            for fn, pan, gain in self._steady:
                y += stereo(np.asarray(fn(n), dtype=np.float64), pan, gain)[:n]
        for gain_fn, frame, hop in self._filters:
            y = stft_filter(y, gain_fn, circular=self.loop, frame=frame, hop=hop)
        return y
