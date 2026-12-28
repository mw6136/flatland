"""The instruments of the score, as algorithms (docs/sound.md § 5.2).

Every instrument returns a mono float64 array normalized to a peak of 1; levels are set when
the notes are placed (`dsp.place`, `Track.place`). Notes are cached per process: a call with the
same arguments returns the same read-only array (a plucked dyad note repeats hundreds of times in
a bed), so builders that want the speed pick seeds from a few variants per pitch.

Struck and plucked notes last `dur` seconds and decay by their own physics; held voices (pad,
choir) hold for `dur` seconds and then release, so they last `dur + release`. The `*_steady`
variants are continuous generators for loops: every frequency and modulation is made periodic in
the loop's period (sound.md § 5.8 step 4).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from functools import lru_cache

import numpy as np

from flatland.synth import SR
from flatland.synth.dsp import adsr, attack, fft_filter, gaussian_band, quantize, samples, t_axis

NYQUIST_LIMIT = 0.45 * SR
"""Partials above this are dropped (sound.md § 5.2)."""

Bend = Callable[[np.ndarray], np.ndarray]
"""A pitch bend: times in seconds from the note's start to frequency ratios."""


def _finish(x: np.ndarray, fade_out: float = 0.003) -> np.ndarray:
    """Peak-normalize, end with a short fade (no click if the note is cut), make read-only."""
    k = min(len(x), samples(fade_out))
    if k:
        x[len(x) - k :] *= np.cos(0.5 * np.pi * np.arange(1, k + 1) / k)
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    if peak > 0:
        x /= peak
    x.flags.writeable = False
    return x


def _decaying(n: int, freq: float, t60: float, amp: float, phase: float, out: np.ndarray) -> None:
    """Add `amp · exp(−6.9078 t/t60) · sin(2π f t + phase)` into out, only while above −90 dB."""
    if freq >= NYQUIST_LIMIT or freq <= 0 or amp == 0:
        return
    m = min(n, samples(1.5 * t60) + 1)
    t = t_axis(m)
    out[:m] += amp * np.exp(-6.9078 * t / t60) * np.sin(2.0 * np.pi * freq * t + phase)


def additive(f0: float, dur: float, ratios, amps, t60s, *, attack_s: float = 0.002,
             detune_cents: float = 0.0, seed: int = 0) -> np.ndarray:
    """A sum of exponentially decaying sinusoids (struck bars, tines, bells), peak 1.

    Args:
        f0: Fundamental in Hz.
        dur: Length in seconds.
        ratios: Partial frequency ratios to f0.
        amps: Partial amplitudes.
        t60s: Partial 60 dB decay times in seconds.
        attack_s: Linear attack ramp in seconds.
        detune_cents: Detuning of every partial.
        seed: Seed of the random start phases.
    """
    n = samples(dur)
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    mult = 2.0 ** (detune_cents / 1200.0)
    for r, a, T in zip(ratios, amps, t60s):
        _decaying(n, f0 * r * mult, T, a, rng.uniform(0, 2 * np.pi), out)
    attack(out, attack_s)
    return _finish(out)


# ── plucked string ──────────────────────────────────────────────────────────────────────────


def ks_coefficients(f0: float, t60: float, bright: float) -> tuple[int, np.ndarray, float]:
    """The Karplus-Strong loop of sound.md § 5.2: delay N, the 6 taps c = damp ⊛ lag, gain g.

    `damp = [a, 1 − 2a, a]` with `a = 0.25 (1 − bright) + 0.02`; `lag` is the 4-tap Lagrange
    fractional delay of D samples; `N = floor(P − 2)`, `D = P − N − 1`, so the loop delay is
    exactly `P = SR/f0`; `g = 10^(−3/(t60 f0)) / |C(e^{jω0})|`.
    """
    a = 0.25 * (1.0 - bright) + 0.02
    damp = np.array([a, 1.0 - 2.0 * a, a])
    period = SR / f0
    N = int(math.floor(period - 2.0))
    if N < 1:
        raise ValueError(f"pluck: {f0:.1f} Hz is too high for the string model")
    D = period - N - 1.0
    lag = np.array([np.prod([(D - j) / (k - j) for j in range(4) if j != k]) for k in range(4)])
    c = np.convolve(damp, lag)
    w0 = 2.0 * np.pi * f0 / SR
    response = abs(np.sum(c * np.exp(-1j * w0 * np.arange(len(c)))))
    g = 10.0 ** (-3.0 / (t60 * f0)) / response
    return N, c, g


@lru_cache(maxsize=2048)
def _pluck(f0: float, n: int, t60: float, bright: float, pos: float, seed: int) -> np.ndarray:
    N, c, g = ks_coefficients(f0, t60, bright)
    rng = np.random.default_rng(seed)
    exc = rng.uniform(-1.0, 1.0, N)
    shift = max(1, round(pos * N))
    exc = exc - np.concatenate([np.zeros(shift), exc[:-shift]])
    fc = 1500.0 + 6000.0 * bright
    exc = fft_filter(exc, lambda f: 1.0 / np.sqrt(1.0 + (f / fc) ** 2), pad=0.0)
    exc -= exc.mean()
    taps = len(c)
    off = N + taps
    y = np.zeros(off + n + N)
    y[off : off + min(N, n)] = exc[: min(N, n)]
    crev = c[::-1].copy()
    view = np.lib.stride_tricks.sliding_window_view
    for s in range(off + N, off + n, N):  # each block of N samples depends only on earlier ones
        e = min(s + N, off + n)
        y[s:e] += g * (view(y[s - N - taps + 1 : e - N], taps) @ crev)
    out = y[off : off + n].copy()
    attack(out, 0.0008)
    return _finish(out)


def pluck(f0: float, dur: float, t60: float = 2.5, bright: float = 0.5, pos: float = 0.18,
          seed: int = 0) -> np.ndarray:
    """A plucked string, Karplus-Strong with an exact fractional delay (sound.md § 5.2).

    Args:
        f0: Frequency in Hz (exactly in tune: 0.00 cents measured from A1 to D6).
        dur: Length in seconds.
        t60: Seconds for the fundamental to fall 60 dB; higher partials fall faster.
        bright: 0 (dull) to 1 (bright): the loop's damping and the excitation's low-pass.
        pos: Plucking point as a fraction of the string (a comb on the excitation).
        seed: Seed of the excitation noise.
    """
    return _pluck(float(f0), samples(dur), float(t60), float(bright), float(pos), int(seed))


PLUCK_PRESETS: dict[str, dict[str, float]] = {
    "harp": {"bright": 0.55, "pos": 0.18},
    "bass": {"bright": 0.3, "t60": 4.0},
    "muted": {"bright": 0.2, "t60": 0.15},
    "bright": {"bright": 0.8, "t60": 0.5},
    "mellow": {"bright": 0.3, "pos": 0.2, "t60": 3.5},
}
"""Presets of sound.md § 5.2; the harp's t60 is `3.0 · (220/f0)^0.35`."""


def preset(name: str, f0: float, dur: float, *, seed: int = 0, **overrides: float) -> np.ndarray:
    """A plucked note from a preset ("harp", "bass", "muted", "bright", "mellow"), with overrides."""
    kw = dict(PLUCK_PRESETS[name])
    if name == "harp":
        kw.setdefault("t60", 3.0 * (220.0 / f0) ** 0.35)
    kw.update(overrides)
    return pluck(f0, dur, seed=seed, **kw)


# ── struck: music box, celesta, bells ───────────────────────────────────────────────────────


@lru_cache(maxsize=2048)
def _music_box(f0: float, n: int, t60: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    for r, a, k in zip((1.0, 6.267, 17.55), (1.0, 0.35, 0.12), (1.0, 0.16, 0.05)):
        _decaying(n, f0 * r, t60 * k, a, rng.uniform(0, 2 * np.pi), out)
    _decaying(n, f0 * 2.0 ** (3.0 / 1200.0), 0.9 * t60, 0.5, rng.uniform(0, 2 * np.pi), out)
    nc = min(n, samples(0.0015))
    click = rng.standard_normal(nc) * np.hanning(nc)
    out[:nc] += 0.15 * np.diff(click, prepend=0.0)
    attack(out, 0.0008)
    return _finish(out)


def music_box(f0: float, dur: float, t60: float | None = None, seed: int = 0) -> np.ndarray:
    """A music-box tine: partials 1, 6.267, 17.55 (amplitudes 1, 0.35, 0.12; t60 × 1, 0.16,
    0.05), a second tine 3 cents sharp at 0.5 (t60 × 0.9), and a 1.5 ms click (sound.md § 5.2).

    Args:
        f0: Frequency in Hz.
        dur: Length in seconds.
        t60: Decay of the fundamental; default 2.8 s at D5, scaled by `(587.33/f0)^0.3`.
        seed: Seed of the phases and the click.
    """
    t60 = 2.8 * (587.33 / f0) ** 0.3 if t60 is None else t60
    return _music_box(float(f0), samples(dur), float(t60), int(seed))


@lru_cache(maxsize=2048)
def _celesta(f0: float, n: int, t60: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    for r, a, k in zip((1.0, 2.0, 3.0, 4.0, 5.404), (1.0, 0.15, 0.05, 0.08, 0.10), (1.0, 0.5, 0.33, 0.25, 0.08)):
        _decaying(n, f0 * r, t60 * k, a, rng.uniform(0, 2 * np.pi), out)
    attack(out, 0.003)
    return _finish(out)


def celesta(f0: float, dur: float, t60: float | None = None, seed: int = 0) -> np.ndarray:
    """A celesta bar: ratios 1, 2, 3, 4, 5.404 (amplitudes 1, 0.15, 0.05, 0.08, 0.10; t60
    × 1, 0.5, 0.33, 0.25, 0.08), 3 ms attack; t60 2.2 s at D5, scaled by `(587.33/f0)^0.3`."""
    t60 = 2.2 * (587.33 / f0) ** 0.3 if t60 is None else t60
    return _celesta(float(f0), samples(dur), float(t60), int(seed))


@lru_cache(maxsize=256)
def _bell(f0: float, n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    scale = (73.42 / f0) ** 0.5
    ratios = (0.5, 1.0, 1.189, 1.5, 2.0, 2.514, 3.011, 4.166)
    amps = (0.55, 0.45, 0.50, 0.25, 0.40, 0.18, 0.15, 0.10)
    t60s = (11.0, 7.0, 6.0, 3.5, 4.0, 2.2, 1.8, 1.2)
    for r, a, T in zip(ratios, amps, t60s):
        for split in (-0.12, 0.12):  # each partial doubled at ±0.12 Hz: the warble
            _decaying(n, f0 * r + split, T * scale, a, rng.uniform(0, 2 * np.pi), out)
    ns = min(n, samples(0.006))
    strike = fft_filter(rng.standard_normal(ns) * np.hanning(ns), gaussian_band(2500.0, 900.0), pad=0.01)
    out[:ns] += 0.4 * strike / (np.max(np.abs(strike)) + 1e-20)  # 0.4 in the partials' units
    attack(out, 0.001)
    return _finish(out)


def bell(f0: float, dur: float, seed: int = 0) -> np.ndarray:
    """The low church bell (sound.md § 5.2); f0 is the strike note, the "prime".

    Partials 0.5 (hum), 1 (prime), 1.189 (minor-third tierce), 1.5, 2, 2.514, 3.011, 4.166 with
    amplitudes 0.55 … 0.10 and t60 11 … 1.2 s at a D2 prime (scaled by `(73.42/f0)^0.5`), each
    doubled at ±0.12 Hz; a 6 ms strike of noise around 2.5 kHz at 0.4.
    """
    return _bell(float(f0), samples(dur), int(seed))


def handbell(f0: float, strikes, dur: float | None = None, *, swing_cents: float = 0.0,
             seed: int = 0) -> np.ndarray:
    """A handbell struck at the given times (seconds): ratios 1, 2.01, 2.76, 4.07, 5.40,
    amplitudes 1, 0.5, 0.45, 0.25, 0.2, t60 1.6, 1.0, 0.8, 0.5, 0.35 s (sound.md § 5.2).

    Args:
        f0: Frequency in Hz.
        strikes: Strike times in seconds.
        dur: Total length (default: the last strike plus 2.5 s).
        swing_cents: Pitch offset alternating +, −, + … from strike to strike (a bell in motion).
        seed: Seed of the phases.
    """
    strikes = list(strikes)
    dur = (max(strikes) + 2.5) if dur is None else dur
    n = samples(dur)
    out = np.zeros(n)
    for i, s in enumerate(strikes):
        cents = swing_cents * (1 if i % 2 == 0 else -1) if swing_cents else 0.0
        note = additive(f0, dur - s, (1.0, 2.01, 2.76, 4.07, 5.40), (1.0, 0.5, 0.45, 0.25, 0.2),
                        (1.6, 1.0, 0.8, 0.5, 0.35), attack_s=0.001, detune_cents=cents, seed=seed + i)
        i0 = samples(s)
        out[i0 : i0 + len(note)] += note[: n - i0]
    return _finish(out)


# ── pad: detuned band-limited saws ──────────────────────────────────────────────────────────

TABLE = 4096


@lru_cache(maxsize=512)
def saw_table(f0: float) -> np.ndarray:
    """One cycle of a band-limited sawtooth for f0: `Σ sin(kφ)/k` for `k f0 < min(9 kHz, 0.45 SR)`;
    `TABLE + 1` samples (the first repeated at the end, for interpolation)."""
    k = np.arange(1, max(2, int(min(9000.0, NYQUIST_LIMIT) / f0)) + 1)
    phase = 2.0 * np.pi * np.arange(TABLE) / TABLE
    table = (np.sin(np.outer(phase, k)) / k).sum(axis=1)
    table = np.append(table, table[0]).astype(np.float32)  # float32: the lookup is memory-bound
    table.flags.writeable = False
    return table


def osc(table: np.ndarray, freq: float | np.ndarray, n: int, phase0: float = 0.0, *,
        cycles: np.ndarray | None = None) -> np.ndarray:
    """Read a single-cycle table (from `saw_table`) at `freq` Hz, scalar or per sample, with
    linear interpolation; `phase0` is the start phase in cycles.

    `cycles` may give the accumulated phase in cycles (`cumsum(freq)/SR`) to share it between
    oscillators that differ by a constant ratio: then `freq` is that ratio.
    """
    size = len(table) - 1
    if cycles is not None:
        pos = cycles[:n] * float(freq)
    elif np.ndim(freq) == 0:
        pos = np.arange(n) * (float(freq) / SR)
    else:
        f = np.asarray(freq, dtype=np.float64)[:n]
        pos = np.concatenate([[0.0], np.cumsum(f[:-1])]) / SR
    pos = (pos + phase0) % 1.0  # the phase in float64, the lookup in float32
    pos *= size
    i = pos.astype(np.int32)
    frac = (pos - i).astype(np.float32)
    lo = table[i]
    return (lo + (table[i + 1] - lo) * frac).astype(np.float64)


def pad(f0: float, dur: float, attack: float = 1.2, release: float = 2.0, detune=(-8.0, 0.0, 6.0),
        seed: int = 0, *, bend: Bend | None = None, decay: float = 0.5, sustain: float = 0.9) -> np.ndarray:
    """A pad note: three band-limited saws detuned by `detune` cents, seeded phases, cosine
    attack, decay to 0.9, cosine release (sound.md § 5.2). Lasts `dur + release` seconds.

    The breathing low-pass of the spec acts on the summed pad bus: `Track.filter(breathing_lowpass(...))`.

    Args:
        f0: Frequency in Hz.
        dur: Hold time in seconds (the release starts there).
        attack: Attack in seconds.
        release: Release in seconds.
        detune: Oscillator detunings in cents.
        seed: Seed of the start phases.
        bend: Optional pitch bend (frequency ratio as a function of time), e.g. `glide(...)`.
        decay: Decay time to the sustain level.
        sustain: Sustain level.
    """
    if bend is None:  # cached like the struck notes: a chord's notes repeat through a bed
        return _pad(float(f0), float(dur), float(attack), float(release), tuple(float(c) for c in detune),
                    int(seed), float(decay), float(sustain))
    n = samples(dur + release)
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    ratio = bend(t_axis(n))
    table = saw_table(float(f0 * min(1.0, float(np.min(ratio)))))
    cycles = np.concatenate([[0.0], np.cumsum(f0 * ratio[:-1])]) / SR  # one accumulator for all
    for cents in detune:
        x += osc(table, 2.0 ** (cents / 1200.0), n, rng.uniform(), cycles=cycles)
    x *= adsr(n, attack, decay, sustain, release, dur)
    return _finish(x, fade_out=0.0)


@lru_cache(maxsize=128)
def _pad(f0: float, dur: float, attack: float, release: float, detune: tuple[float, ...], seed: int,
         decay: float, sustain: float) -> np.ndarray:
    """`pad` without a bend, cached (the same samples as computing it again)."""
    n = samples(dur + release)
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    table = saw_table(float(f0))
    for cents in detune:
        x += osc(table, f0 * 2.0 ** (cents / 1200.0), n, rng.uniform())
    x *= adsr(n, attack, decay, sustain, release, dur)
    return _finish(x, fade_out=0.0)


def clear_caches() -> None:
    """Forget every cached note (plucks, tines, bars, bells, pads, choir notes, saw tables).

    `score.render` calls it before each cue, so a worker that renders many cues does not keep
    hundreds of megabytes of notes from cues it has finished. Results are unchanged.
    """
    for cached in (_pluck, _music_box, _celesta, _bell, saw_table, _pad, _choir):
        cached.cache_clear()


def pad_steady(f0: float, dur: float, period: float, detune=(-8.0, 0.0, 6.0), seed: int = 0) -> np.ndarray:
    """A held pad tone for a loop (no envelope): every oscillator quantized to whole cycles in
    `period` seconds, so the tone is periodic. Peak 1."""
    n = samples(dur)
    L = samples(period)
    table = saw_table(float(f0))
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    i = np.arange(n, dtype=np.int64)
    for cents in detune:
        m = max(1, round(f0 * 2.0 ** (cents / 1200.0) * L / SR))  # whole cycles per period
        x += osc(table, 1.0, n, rng.uniform(), cycles=((m * i) % L) / L)
    return _finish(x, fade_out=0.0)


def glide(points) -> Bend:
    """A pitch bend through `(time, ratio)` points with cosine segments; constant outside.

    `glide([(0, 1.0), (14, 1.0), (22, 2.0)])` holds, then rises an octave between 14 and 22 s.
    """
    ts = [float(p[0]) for p in points]
    rs = [float(np.log2(p[1])) for p in points]

    def bend(t: np.ndarray) -> np.ndarray:
        t = np.asarray(t, dtype=np.float64)
        out = np.full(len(t), rs[0])
        for k in range(len(ts) - 1):  # segment by segment, sorted times
            a, b = np.searchsorted(t, [ts[k], ts[k + 1]])
            if b > a:
                u = (t[a:b] - ts[k]) / max(ts[k + 1] - ts[k], 1e-12)
                out[a:b] = rs[k] + (rs[k + 1] - rs[k]) * (0.5 - 0.5 * np.cos(np.pi * u))
            out[b:] = rs[k + 1]
        return np.exp2(out)

    return bend


# ── voices: choir, drone ────────────────────────────────────────────────────────────────────

VOWELS: dict[str, tuple[tuple[float, float, float], ...]] = {
    "u": ((300.0, 60.0, 1.0), (870.0, 90.0, 0.35), (2240.0, 120.0, 0.08)),
    "o": ((570.0, 70.0, 1.0), (840.0, 80.0, 0.45), (2410.0, 120.0, 0.10)),
    "a": ((730.0, 80.0, 1.0), (1090.0, 90.0, 0.50), (2440.0, 120.0, 0.20)),
    "m": ((280.0, 50.0, 1.0), (1200.0, 150.0, 0.04), (2300.0, 200.0, 0.02)),
}
"""Formants (F Hz, bandwidth Hz, gain) of the choir's vowels; "m" is the closed-mouth hum."""


def formant_gains(f0: float, vowel: str, top: float = 4000.0) -> np.ndarray:
    """Harmonic amplitudes `k^−0.7 · Σ_j g_j / (1 + ((k f0 − F_j)/(B_j/2))^2)` for `k f0 ≤ top`."""
    k = np.arange(1, max(1, int(top / f0)) + 1, dtype=np.float64)
    fk = k * f0
    g = sum(a / (1.0 + ((fk - F) / (B / 2.0)) ** 2) for F, B, a in VOWELS[vowel])
    return g * k**-0.7


def harmonic_sum(phase: np.ndarray, gains: np.ndarray, dtype: type = np.float64) -> np.ndarray:
    """`Σ_k gains[k−1] · sin(k · phase)` by the Chebyshev recurrence (no sin per harmonic).

    The sine and cosine of the phase are taken in float64; the recurrence runs in `dtype`
    (float32 is enough for a note: the error grows as k × 6e-8).
    """
    s = np.sin(phase).astype(dtype, copy=False)
    c2 = (2.0 * np.cos(phase)).astype(dtype, copy=False)
    s_prev = np.zeros_like(s)
    out = s * dtype(gains[0])
    nxt = np.empty_like(s)
    tmp = np.empty_like(s)
    for g in gains[1:]:
        np.multiply(c2, s, out=nxt)
        nxt -= s_prev
        s_prev, s, nxt = s, nxt, s_prev  # rotate the three buffers
        if g > 1e-4:
            np.multiply(s, dtype(g), out=tmp)
            out += tmp
    return out.astype(np.float64, copy=False)


def _voice_freq(f0: float, n: int, rng: np.random.Generator, vib_cents: float, *, period: float | None,
                ramp: float = 0.8) -> np.ndarray:
    """A choir voice's frequency per sample: vibrato 5.0 to 5.8 Hz rising over `ramp` s, drift
    ±4 cents at 0.1 to 0.25 Hz, a static detune within ±6 cents (sound.md § 5.2). The curve is
    computed on a 1 ms grid and interpolated (it moves at 6 Hz at most); a loop's exactly."""
    rate = rng.uniform(5.0, 5.8)
    drift_rate = rng.uniform(0.1, 0.25)
    vib_phase, drift_phase, detune = rng.uniform(0, 2 * np.pi), rng.uniform(0, 2 * np.pi), rng.uniform(-6.0, 6.0)
    if period is not None:
        rate, drift_rate = quantize(rate, period), quantize(drift_rate, period)
        t = t_axis(n)
    else:
        t = np.arange(0, n + 48, 48) / SR
    depth = vib_cents if period is not None else vib_cents * np.clip(t / ramp, 0.0, 1.0)
    cents = (depth * np.sin(2.0 * np.pi * rate * t + vib_phase)
             + 4.0 * np.sin(2.0 * np.pi * drift_rate * t + drift_phase) + detune)
    freq = f0 * np.exp2(cents / 1200.0)
    if period is None:
        freq = np.interp(np.arange(n), np.arange(len(freq)) * 48, freq)
    return freq


def _periodic_phase(freq: np.ndarray, period: float, phase0: float) -> np.ndarray:
    """The phase of a periodic frequency curve, scaled so a period advances a whole number of
    cycles: then `sin(k · phase)` is periodic for every harmonic k."""
    L = samples(period)
    advance = float(np.sum(freq[:L])) / SR
    cycles = max(1, round(advance))
    freq = freq * (cycles / advance)
    return 2.0 * np.pi * (np.concatenate([[0.0], np.cumsum(freq[:-1])]) / SR) + phase0


def choir(f0: float, dur: float, vowel: str = "u", voices: int = 4, attack: float = 0.6, release: float = 1.2,
          vib_cents: float = 10.0, seed: int = 0, *, bend: Bend | None = None, exact: bool = False) -> np.ndarray:
    """A choir note: `voices` additive voices with vibrato, drift, and detune, formants of the
    vowel (sound.md § 5.2), an ADSR with cosine segments. Lasts `dur + release` seconds.

    Args:
        f0: Frequency in Hz.
        dur: Hold time in seconds.
        vowel: "u", "o", "a", or "m" (hum).
        voices: Voices in unison.
        attack: Attack in seconds.
        release: Release in seconds.
        vib_cents: Vibrato depth, reached over 0.8 s.
        seed: Seed of the voices' random parameters.
        bend: Optional pitch bend (frequency ratio as a function of time).
        exact: No vibrato, drift, or detune: every voice sounds exactly `f0` (times the bend),
            for chords in exact harmony (the Marriage Chorus); the voices' phases are seeded.
    """
    return _choir(float(f0), samples(dur + release), vowel, int(voices), float(attack), float(release),
                  float(dur), float(vib_cents), int(seed), bend, bool(exact))


@lru_cache(maxsize=512)
def _choir(f0: float, n: int, vowel: str, voices: int, attack_s: float, release: float, hold: float,
           vib_cents: float, seed: int, bend: Bend | None, exact: bool = False) -> np.ndarray:
    rng = np.random.default_rng(seed)
    gains = formant_gains(f0, vowel)
    ratio = bend(t_axis(n)) if bend is not None else 1.0
    out = np.zeros(n)
    for _ in range(voices):
        if exact:
            freq = np.full(n, f0) * ratio
        else:
            freq = _voice_freq(f0, n, rng, vib_cents, period=None) * ratio
        phase = 2.0 * np.pi * np.concatenate([[0.0], np.cumsum(freq[:-1])]) / SR + rng.uniform(0, 2 * np.pi)
        out += harmonic_sum(phase, gains, np.float32)
    out *= adsr(n, attack_s, 0.3, 0.95, release, hold)
    return _finish(out, fade_out=0.0)


def choir_steady(f0: float, dur: float, period: float, vowel: str = "u", voices: int = 4,
                 vib_cents: float = 6.0, seed: int = 0) -> np.ndarray:
    """A held choir tone for a loop (no envelope), periodic in `period` seconds: vibrato and
    drift rates quantized to whole cycles, each voice's total phase advance a whole number of
    cycles per period. Peak 1."""
    n = samples(dur)
    rng = np.random.default_rng(seed)
    gains = formant_gains(f0, vowel)
    out = np.zeros(n)
    for _ in range(voices):
        freq = _voice_freq(f0, max(n, samples(period)), rng, vib_cents, period=period)
        phase = _periodic_phase(freq, period, rng.uniform(0, 2 * np.pi))[:n]
        out += harmonic_sum(phase, gains)
    return _finish(out, fade_out=0.0)


def drone(f0: float, dur: float, beat_hz: float = 0.0, period: float = 20.0, seed: int = 0, *,
          loop: float | None = None, top: float = 3000.0) -> np.ndarray:
    """An organ-like drone (sound.md § 5.2): harmonics `k = 1 … floor(3 kHz/f0)` with amplitude
    `k^−1.2 · 0.9^(k−1) · b(t)^(k−1)`, `b(t) = 0.6 + 0.4 sin(2π t/period)`, and for every
    harmonic a second partial at `k f0 + beat_hz` with 0.6 of its amplitude, so the tone beats
    at `beat_hz` (none if 0). Harmonics by rotation recurrence, brightness by running products.

    Args:
        f0: Frequency in Hz.
        dur: Length in seconds (no envelope).
        beat_hz: The beating rate.
        period: The brightness swell's period in seconds.
        seed: Seed of the start phases.
        loop: A loop's period in seconds: f0 and `beat_hz` are quantized to whole cycles and
            `period` to a divisor of it, so the drone is periodic.
        top: The highest harmonic frequency.
    """
    n = samples(dur)
    rng = np.random.default_rng(seed)
    phi, psi = rng.uniform(0, 2 * np.pi), rng.uniform(0, 2 * np.pi)
    if loop is not None:  # whole cycles per period, phases by integer arithmetic: exactly periodic
        L = samples(loop)
        T = L / SR
        theta = cycle_phase(max(1, round(f0 * T)), L, n) + phi
        f0 = max(1, round(f0 * T)) / T
        swell = cycle_phase(max(1, round(T / period)), L, n)
        beta = cycle_phase(max(1, round(beat_hz * T)), L, n) + psi if beat_hz else None
    else:
        t = t_axis(n)
        theta = 2.0 * np.pi * f0 * t + phi
        swell = 2.0 * np.pi * t / period
        beta = 2.0 * np.pi * beat_hz * t + psi if beat_hz else None
    # Σ_k a_k b^(k−1) e^{ikθ} = e^{iθ} · Σ_k a_k w^(k−1) with w = b e^{iθ}: Horner's rule
    rot = np.exp(1j * theta)
    w = (0.6 + 0.4 * np.sin(swell)) * rot
    amps = [k**-1.2 * 0.9 ** (k - 1) for k in range(1, max(1, int(top / f0)) + 1)]
    acc = np.full(n, amps[-1], dtype=np.complex128)
    for a in reversed(amps[:-1]):
        acc *= w
        acc += a
    acc *= rot
    out = acc.imag.copy() if beta is None else (1.0 + 0.6 * np.cos(beta)) * acc.imag + 0.6 * np.sin(beta) * acc.real
    return _finish(out, fade_out=0.0)


def cycle_phase(cycles: int, period: int, n: int) -> np.ndarray:
    """`2π · ((cycles · i) mod period) / period` for samples i < n: the phase of a sinusoid with a
    whole number of cycles per loop of `period` samples, exactly periodic (integer arithmetic)."""
    i = np.arange(n, dtype=np.int64)
    return (2.0 * np.pi / period) * ((cycles * i) % period)


# ── Shepard notes and sines ─────────────────────────────────────────────────────────────────


def shepard(pitch_class_hz: float, dur: float, center: float = 440.0, sigma: float = 1.1, t60: float = 1.8,
            *, sustain: bool = False, seed: int = 0) -> np.ndarray:
    """A Shepard note (sound.md § 5.2): partials at the octaves of the pitch class from 30 Hz to
    9 kHz, weights `exp(−½ (log2(f/center)/sigma)^2)`; decaying strikes (t60 × (440/f)^0.25) or
    sustained sines. Peak 1."""
    n = samples(dur)
    f = float(pitch_class_hz)
    while f > 30.0:
        f /= 2.0
    while f < 30.0:
        f *= 2.0
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    t = t_axis(n)
    while f < 9000.0:
        w = math.exp(-0.5 * (math.log2(f / center) / sigma) ** 2)
        if w > 1e-3:
            if sustain:
                out += w * np.sin(2.0 * np.pi * f * t + rng.uniform(0, 2 * np.pi))
            else:
                _decaying(n, f, t60 * (440.0 / f) ** 0.25, w, rng.uniform(0, 2 * np.pi), out)
        f *= 2.0
    attack(out, 0.002)
    return _finish(out, fade_out=0.0 if sustain else 0.003)


def sine(freq: float, dur: float, phase: float = 0.0) -> np.ndarray:
    """A pure sine of amplitude 1 (quantize the frequency first for a loop)."""
    return np.sin(2.0 * np.pi * freq * t_axis(samples(dur)) + phase)
