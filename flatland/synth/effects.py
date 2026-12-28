"""Effect builders: every effect of docs/sound.md § 6, and the parametric effects of § 6.3.

CONTRACT FOR THE AUTHOR OF THIS FILE
====================================

What to write
    One builder per effect of § 6.1 and § 6.2 (55 names, the keys of `flatland.sfx.EFFECTS`):
    a module-level function `build_<name>() -> Render`, or an entry of the dict `BUILDERS`
    (name to a zero-argument callable) for families such as `tap1` … `tap4`, `pulse1` … `pulse3`,
    `ping1` … `ping16`. `flatland.synth.score.builders()` collects both; nothing else needs
    registering, and no other file needs editing. A name must be in `EFFECTS` (ask the engine's
    owner to change the table; the table is theirs).

What a builder returns
    `Render(name, stems, room="street", wet=0.2, ...)` from `flatland.synth`, with dry stereo
    stems. Make each stem with `score.track(name)` (a `Track` of the table's length; a loop's is
    exactly one period) and `Track.place(mono, at, pan=, gain=)` for events, `Track.steady(fn)`
    for continuous sounds (periodic in the loop: `dsp.quantize` every frequency), or give a
    finished array. Effects use the room "street" at wet 0.2 unless § 6 says otherwise (pass
    `room=`/`wet=`, or per-stem `sends`). Leave `compress` alone (effects are not compressed).
    Do not normalize, limit, or fade the end yourself: `score.process` normalizes to −20 LUFS
    (integrated for loops and one-shots of 3 s or more, largest momentary loudness for shorter
    ones), limits to −1 dBTP, and fades a one-shot's last samples; the playback `level` comes from
    the table.

Noise ambiences
    Loops not made of events (rain bed, murmur, crowd, fog …): render the noise `L + 2 s` long
    and `dsp.loop_crossfade(x, period(name), 2.0)` it (§ 5.8 step 9), or filter white noise
    circularly (`dsp.band_noise(..., circular=True)` is periodic by construction). Event-based
    loops (droplets, chirps, grains) place their events in a loop `Track`: what rings past the
    end is folded onto the start.

Determinism and speed
    Seed everything with `flatland.synth.rng(name, k)` (the recipes that name seeds, such as the
    taps' 1 to 4, may use `np.random.default_rng(seed)`); never the global generators. No
    per-sample Python loops: vectorize, or loop over events and 1 to 10 ms hops. The whole score
    must render in 10 minutes in one process (§ 5.10); `tools/render_score.py <name>` prints each
    cue's time.

The parametric effects (§ 6.3)
    `flatland.sfx` calls these four functions at scene time; keep their signatures (they return
    raw float64 audio; `sfx` levels it by calibrating a reference rendering once per process):

    - `chirp_samples(voice, seed) -> mono`: one Linelander's chirp ("man", "woman").
    - `peacecry_samples(duration, f0, sway_hz, *, approach=False, loop=None) -> mono`: the hum.
    - `section_samples(height, radius) -> mono`: the Sphere's section, `height` per sample.
    - `glide_motion(x, *, away) -> stereo`: the `glide` file receding (away) or approaching.

    The `chirps`, `peacecry`, `arrive`, `depart`, `chirrup`, and `glide` files are built from
    them, so that files and scene-time sounds match.

Checks
    `python tools/render_score.py tap1 tap2 ...` renders, writes `sfx/<name>.flac`, updates
    `sfx/manifest.json`, and runs the acceptance checks of § 9 (format, length, loudness, true
    peak, sanity, seams of loops, determinism). A builder is done when they pass.

HOW THIS FILE IS BUILT
======================

Shared pieces come first (struck modes, noise bursts, envelopes, moving band-pass filters,
grains, the chirp field, the crowd of pseudo-voices, loudness balancing, and the seam of
stochastic loops), then the ambience loops of § 6.1, the one-shots of § 6.2 in table order, and
the parametric effects of § 6.3.

Interpretations and deviations from the § 6 recipes (each is also noted at its builder):

- Relative levels between the parts of one effect ("cries at −10 dB", "the crowd loop under
  them") are set as loudness differences (BS.1770, LU) between the parts, because amplitudes of
  noise, tones, and transients are not comparable. Parts are placed by `_balance`.
- Noise beds of loops are filtered circularly (periodic by construction) instead of being
  crossfaded (§ 5.8 step 9 allows either); events go into loop `Track`s and fold.
- Sparse, stochastic loops (`murmur`, `chirps`, `carnage`, `warcry`) start where the loop's
  level is typical: the whole period is rotated (a loop has no privileged start) so that the
  50 ms on either side of the seam match (§ 9 "Seams").
- `murmur`, `crowd`, and the cries and roar inside `carnage`, `warcry`, and `clamor` synthesize
  their pseudo-voices at 8 kHz with harmonics up to 3.6 kHz (every voice is low-passed at
  2.5 kHz or lower, and the highest formant is 3010 Hz, so nothing audible is lost) from one
  single-cycle wavetable per voice and vowel (the formant gains computed once per voice and
  vowel, as § 5.10 asks for the crowd effects), and are upsampled by FFT with the low-pass
  applied on the way. The intonation is a linear chirp within each syllable. The vowel formants
  use the prototype's half-width of 70 Hz, `1/(1 + ((k f0 − F)/70)^2)`.
- `tick`: the two modes at 1.2 and 2.9 kHz with τ 6 ms have a peak-to-loudness ratio of
  21 dB, more than the 19 dB that −20 LUFS under a −1 dBTP ceiling allows (the file stalled at
  −20.9); the upper mode is given amplitude 1.5 and a phase of 0.90 rad, and the attack is 3 ms
  (§ 5.3's longest for struck sounds), which brings the ratio to 19.1 dB and the file to −20.1.
  Frequencies and τ are the recipe's.
- `arrive` grows over 2.1 s and fades over its last 0.4 s; `depart` swells in over 0.4 s and
  shrinks over the remaining 2.1 s: a section that ends at full size would otherwise stop dead
  at the end of the file.
- `thunder`: the rumble's 25 Hz edge is 4th order (24 dB an octave) instead of the noise band's
  2nd order; with the −3 dB tilt the 2nd-order edge left 39 dB under the total below 20 Hz, and
  § 9 asks for 40 (now 43).
- "Louder syllables" (`crowd`, and the roar of `warcry`) is read as vocal effort: brighter
  harmonics (`k^−0.35`, `k^−0.25` against the murmur's `k^−0.5`) and accented syllables (gains
  0.6 to 1, 0.75 to 1), since a file's overall level is set by normalization.
- Rooms that § 6 names without a wet take § 5.5's typical wet: `clamor` hall 0.35, `door`
  cell 0.3.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache, partial

import numpy as np

from flatland.synth import SR, Render, rng
from flatland.synth.dsp import (
    GainFn,
    attack,
    band_noise,
    bandpass,
    butterworth,
    fft_filter,
    highpass,
    lowpass,
    pan_gains,
    quantize,
    samples,
    stereo,
    stft_filter,
    t_axis,
    wrap_loop,
)
from flatland.synth.score import spec, track

# ── the finished example: the tap of feeling (§ 6.2) ────────────────────────────────────────

TAP_MODES = ((1850.0, 0.020, 1.0), (2930.0, 0.012, 0.6), (4170.0, 0.008, 0.35), (210.0, 0.030, 0.8))
"""(Hz, τ seconds, amplitude) of the tap's decaying modes: three corner modes and a soft thump."""


def tap_samples(variant: int, pitch: float = 1.0, seconds: float = 0.35) -> np.ndarray:
    """The tap of feeling (mono, raw): decaying modes `a · exp(−t/τ) · sin(2π f t)`, each mode
    ±2 % in frequency per variant (seeds 1 to 4), all scaled by `pitch`; a 0.8 ms attack."""
    gen = np.random.default_rng(variant)
    t = t_axis(samples(seconds))
    x = np.zeros_like(t)
    for f, tau, a in TAP_MODES:
        x += a * np.exp(-t / tau) * np.sin(2.0 * np.pi * f * pitch * (1.0 + gen.uniform(-0.02, 0.02)) * t)
    return attack(x, 0.0008)


def _build_tap(k: int) -> Render:
    name = f"tap{k}"
    tr = track(name)
    tr.place(tap_samples(k), 0.0, pan=0.0)
    return Render(name, {"tap": tr}, room="street", wet=0.2, notes="modes 1850/2930/4170/210 Hz, seed %d" % k)


# ── shared pieces ───────────────────────────────────────────────────────────────────────────

Mode = tuple[float, float, float]
"""A struck mode: (frequency Hz, decay time constant τ seconds, amplitude)."""


def modes_samples(modes: tuple[Mode, ...] | list[Mode], seconds: float, *, pitch: float = 1.0,
                  attack_s: float = 0.0008, phases: tuple[float, ...] | None = None) -> np.ndarray:
    """Struck modes (mono, raw): `Σ a · exp(−t/τ) · sin(2π f · pitch · t + φ)`, each computed only
    while above −100 dB (12 τ), with a linear attack ramp.

    Args:
        modes: (Hz, τ seconds, amplitude) of each mode.
        seconds: Length of the result.
        pitch: Factor on every frequency.
        attack_s: Linear attack ramp in seconds (struck sounds: 0.8 to 3 ms, sound.md § 5.3).
        phases: Start phase of each mode in radians (default 0: a struck mode starts at rest).

    Returns:
        The mono samples.
    """
    n = samples(seconds)
    x = np.zeros(n)
    for i, (f, tau, a) in enumerate(modes):
        if f * pitch >= 0.45 * SR:
            continue
        m = min(n, samples(12.0 * tau) + 1)
        t = t_axis(m)
        phi = 0.0 if phases is None else phases[i]
        x[:m] += a * np.exp(-t / tau) * np.sin(2.0 * np.pi * f * pitch * t + phi)
    return attack(x, attack_s)


def burst_samples(seconds: float, lo: float, hi: float, tau: float, gen: np.random.Generator, *,
                  attack_s: float = 0.0005, slope: float = 0.0, order: int = 2) -> np.ndarray:
    """A burst of band noise decaying as `exp(−t/τ)` (mono, raw, the noise of unit RMS before the
    envelope), computed over 10 τ; a linear attack ramp."""
    n = samples(seconds)
    m = min(n, samples(10.0 * tau) + samples(0.005))
    x = np.zeros(n)
    x[:m] = band_noise(m, lo, min(hi, 0.45 * SR), rng=gen, slope=slope, order=order) * np.exp(-t_axis(m) / tau)
    return attack(x, attack_s)


def shape(n: int, points: list[tuple[float, float]] | tuple[tuple[float, float], ...]) -> np.ndarray:
    """An envelope of n samples through `(seconds, level)` points with cosine segments, constant
    before the first point and after the last (sound.md § 5.3)."""
    t = t_axis(n)
    out = np.full(n, float(points[0][1]))
    for (t0, v0), (t1, v1) in zip(points[:-1], points[1:]):
        a, b = np.searchsorted(t, [t0, t1])
        if b > a:
            u = (t[a:b] - t0) / max(t1 - t0, 1e-12)
            out[a:b] = v0 + (v1 - v0) * (0.5 - 0.5 * np.cos(np.pi * u))
        out[b:] = v1
    return out


def glide_curve(start: float, end: float, t0: float, t1: float) -> Callable[[np.ndarray], np.ndarray]:
    """A frequency that moves exponentially from `start` to `end` Hz between t0 and t1 seconds
    (constant outside), as a function of time in seconds."""
    def fc(t: np.ndarray) -> np.ndarray:
        u = np.clip((np.asarray(t, dtype=np.float64) - t0) / max(t1 - t0, 1e-12), 0.0, 1.0)
        return start * (end / start) ** u
    return fc


def moving_band(center: Callable[[np.ndarray], np.ndarray], sigma: float, lo: float | None = None,
                hi: float | None = None) -> GainFn:
    """A time-varying band-pass for `dsp.stft_filter`: a Gaussian in log frequency around
    `center(t)` Hz with `sigma` octaves, optionally inside the static band `lo` to `hi`."""
    static = bandpass(lo, hi) if lo is not None and hi is not None else None

    def gain(t: np.ndarray, f: np.ndarray) -> np.ndarray:
        g = np.exp(-0.5 * (np.log2(np.maximum(f, 1.0) / center(t)) / sigma) ** 2)
        return g * static(f) if static is not None else g

    return gain


def _tile(x: np.ndarray, m: int) -> np.ndarray:
    """One period x repeated to m samples (for `Track.steady`)."""
    return x[np.arange(m) % len(x)]


def _cycles(count: int, n: int) -> np.ndarray:
    """`2π · ((count · i) mod n) / n` for i < n: a sinusoid's phase with a whole number of cycles
    in n samples, exact by integer arithmetic."""
    i = np.arange(n, dtype=np.int64)
    return (2.0 * np.pi / n) * ((count * i) % n)


def _loudness(x: np.ndarray, loop: bool = False) -> float:
    """Integrated loudness for loops and parts of 3 s or more, the largest momentary loudness for
    shorter ones (sound.md § 2.2), of mono (centered) or stereo samples."""
    from flatland.synth import dynamics

    X = stereo(np.asarray(x, dtype=np.float64))
    if loop or len(X) >= samples(3.0):
        return dynamics.lufs(X, loop=loop)
    return dynamics.max_momentary(X)


def _balance(parts: dict[str, tuple[np.ndarray, float]], *, loop: bool = False) -> dict[str, np.ndarray]:
    """Parts of one effect scaled to loudness offsets in LU (`{"hiss": (x, 0.0), "crowd": (y, -6.0)}`):
    each part's loudness is measured alone and set to −20 LUFS plus its offset (the pipeline
    normalizes the sum later). Returns stereo stems (a mono part is centered)."""
    out = {}
    for key, (x, lu) in parts.items():
        X = stereo(np.asarray(x, dtype=np.float64))
        level = _loudness(X, loop)
        if not math.isfinite(level):
            raise ValueError(f"part {key!r} is silent")
        out[key] = X * 10.0 ** ((-20.0 + lu - level) / 20.0)
    return out


def seam_cut(y: np.ndarray, *, window: float = 0.05, grid: float = 0.005) -> int:
    """Where a stochastic loop should start: the sample whose 50 ms before (the loop's end) and
    after (its start) have the closest RMS, among cuts whose level is within 3 dB of the median
    and whose sample step is no larger than the median step (sound.md § 9 "Seams").

    Args:
        y: One period, `(n, 2)` (or mono).
        window: Seconds on each side of the cut.
        grid: Spacing of the candidate cuts in seconds.

    Returns:
        The sample index c; `np.roll(y, -c, axis=0)` starts the loop there.
    """
    Y = y if y.ndim == 2 else y[:, None]
    n = len(Y)
    w = samples(window)
    p = np.sum(Y**2, axis=1)
    cs = np.concatenate([[0.0], np.cumsum(np.concatenate([p, p[:w]]))])
    cuts = np.arange(0, n, max(1, samples(grid)))
    after = (cs[cuts + w] - cs[cuts]) / w
    b = (cuts - w) % n
    before = (cs[b + w] - cs[b]) / w
    lv_a, lv_b = 10.0 * np.log10(after + 1e-30), 10.0 * np.log10(before + 1e-30)
    median = float(np.median(lv_a))
    step = np.max(np.abs(Y[cuts] - Y[cuts - 1]), axis=1)
    typical_step = float(np.median(np.max(np.abs(np.diff(Y, axis=0)), axis=1)))
    score = np.abs(lv_a - lv_b)
    score += 10.0 * (np.abs(0.5 * (lv_a + lv_b) - median) > 3.0)
    score += 10.0 * (step > typical_step)
    return int(cuts[int(np.argmin(score))])


def _rotated(stems: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Loop stems rotated together so that the loop starts at `seam_cut` of their sum."""
    c = seam_cut(sum(stems.values()))
    return {k: np.roll(v, -c, axis=0) for k, v in stems.items()}


def _place_grains(n: int, onsets: np.ndarray, grains: np.ndarray, gains_l: np.ndarray, gains_r: np.ndarray, *,
                  loop: bool) -> np.ndarray:
    """Short grains `(count, m)` added at sample onsets into a stereo buffer of n samples, with
    per-grain channel gains (wrapping round a loop; cut at the end of a one-shot)."""
    count, m = grains.shape
    idx = onsets[:, None] + np.arange(m)[None, :]
    if loop:
        idx %= n
        keep = np.ones(idx.shape, dtype=bool)
    else:
        keep = idx < n
    out = np.zeros((n, 2))
    for ch, g in ((0, gains_l), (1, gains_r)):
        out[:, ch] = np.bincount(idx[keep], weights=(grains * g[:, None])[keep], minlength=n)[:n]
    return out


def sand_samples(seconds: float, gen: np.random.Generator, *, rate: float = 800.0, loop: bool = False) -> np.ndarray:
    """Sand running (stereo, raw): Poisson grains at `rate` a second, each 1 ms of Hann-windowed
    noise band-passed 3 to 8 kHz, amplitudes uniform 0.1 to 1, pans ±0.1 (sound.md § 6.1)."""
    n = samples(seconds)
    count = gen.poisson(rate * seconds)
    m = samples(0.001)
    onsets = gen.integers(0, n, count)
    amps = gen.uniform(0.1, 1.0, count)
    theta = (gen.uniform(-0.1, 0.1, count) + 1.0) * np.pi / 4.0
    grains = gen.standard_normal((count, m)) * np.hanning(m + 2)[1:-1]
    y = _place_grains(n, onsets, grains, amps * np.cos(theta), amps * np.sin(theta), loop=loop)
    return fft_filter(y, bandpass(3000.0, 8000.0), circular=loop)


# ── chirps (§ 6.1 `chirps`, § 6.3) ──────────────────────────────────────────────────────────

CHIRP_VOICES = {"man": (2600.0, 4200.0, 0.060), "woman": (3400.0, 5200.0, 0.040)}
"""(start Hz, end Hz, seconds) of a Linelander's chirp by voice (§ 6.3)."""


def chirp_wave(f_lo: float, f_hi: float, seconds: float, trill: float) -> np.ndarray:
    """A chirp: a sine gliding upward, `f_lo + (f_hi − f_lo)(t/T)^0.7`, under a trill (amplitude
    modulation at `trill` Hz) and a `sin^1.5` envelope."""
    t = t_axis(samples(seconds))
    f = f_lo + (f_hi - f_lo) * (t / seconds) ** 0.7
    phase = 2.0 * np.pi * np.cumsum(f) / SR
    trill_am = 0.5 + 0.5 * np.sin(2.0 * np.pi * trill * t - np.pi / 2.0)
    return np.sin(np.pi * t / seconds) ** 1.5 * trill_am * np.sin(phase)


def chirp_samples(voice: str = "man", seed: int = 0) -> np.ndarray:
    """One Linelander's chirp (mono, raw); the seed picks the trill in 35 to 60 Hz."""
    f_lo, f_hi, seconds = CHIRP_VOICES[voice]
    trill = np.random.default_rng(seed).uniform(35.0, 60.0)
    return chirp_wave(f_lo, f_hi, seconds, trill)


def chirp_field(tr, seconds: float, rate: float, starts: tuple[float, float], ends: tuple[float, float],
                gen: np.random.Generator, *, lengths: tuple[float, float] = (0.03, 0.08),
                trills: tuple[float, float] = (35.0, 60.0), amps: tuple[float, float] = (0.2, 1.0)) -> int:
    """Place a Poisson field of chirps (`chirp_wave`) in a `Track`: `rate` a second over
    `seconds`, start and end frequencies, lengths, trills, and amplitudes uniform in their ranges,
    pans uniform over ±1 (the line spans the frame). Returns the number of chirps."""
    count = int(gen.poisson(rate * seconds))
    for _ in range(count):
        x = chirp_wave(gen.uniform(*starts), gen.uniform(*ends), gen.uniform(*lengths), gen.uniform(*trills))
        tr.place(x, gen.uniform(0.0, seconds), pan=gen.uniform(-1.0, 1.0), gain=gen.uniform(*amps))
    return count


# ── the crowd of pseudo-voices (§ 6.1 `murmur`) ─────────────────────────────────────────────

VOWEL_FORMANTS = ((730.0, 1090.0, 2440.0), (570.0, 840.0, 2410.0), (300.0, 870.0, 2240.0),
                  (530.0, 1840.0, 2480.0), (270.0, 2290.0, 3010.0), (660.0, 1720.0, 2410.0))
"""The six vowels of the murmur (F1, F2, F3 in Hz); formant gains 1, 0.5, 0.15."""
FORMANT_GAINS = (1.0, 0.5, 0.15)
FORMANT_HALF_WIDTH = 70.0
"""Hz: the formant peaks are `1/(1 + ((k f0 − F)/70)^2)`, as in the prototype."""
VOICE_RATE = SR // 6
"""The pseudo-voices are synthesized at 8 kHz and upsampled (all are low-passed at ≤ 2.5 kHz)."""
VOICE_TOP = 3600.0
"""Harmonics of a pseudo-voice stop here (Hz): under the 4 kHz Nyquist frequency of `VOICE_RATE`,
and above every formant (F3 ≤ 3010 Hz)."""
_TABLE = 4096


@dataclass(frozen=True)
class Voices:
    """A crowd of pseudo-voices: the murmur recipe of sound.md § 6.1 and its variants.

    Attributes:
        count: Number of voices.
        f0: Range of the voices' fundamentals in Hz.
        syllable: Range of syllable lengths in seconds (Hann envelopes).
        gap: Range of the gaps between syllables in seconds.
        pause_chance: Chance that a gap is a pause instead.
        pause: Range of pause lengths in seconds.
        intonation: Pitch swing in cents.
        rate: Range of the intonation's rate in Hz (quantized to a loop's period).
        tilt: Harmonics are weighted `k^−tilt` (vocal effort: smaller is louder, brighter).
        accent: Range of the per-syllable gain.
        pan: Pans are uniform over ±pan.
        distance: Range of the per-voice distance gains.
        cutoff: The low-pass (12 dB an octave) in Hz: overheard, never intelligible.
    """

    count: int = 14
    f0: tuple[float, float] = (95.0, 220.0)
    syllable: tuple[float, float] = (0.12, 0.25)
    gap: tuple[float, float] = (0.02, 0.08)
    pause_chance: float = 0.12
    pause: tuple[float, float] = (0.4, 1.2)
    intonation: float = 25.0
    rate: tuple[float, float] = (0.15, 0.4)
    tilt: float = 0.5
    accent: tuple[float, float] = (1.0, 1.0)
    pan: float = 0.9
    distance: tuple[float, float] = (0.3, 1.0)
    cutoff: float = 2500.0


MURMUR = Voices()
"""`murmur`: fourteen voices, f0 95 to 220 Hz, low-passed at 2.5 kHz."""
CROWD = Voices(count=60, f0=(110.0, 260.0), tilt=0.35, accent=(0.6, 1.0), cutoff=2000.0)
"""`crowd`: sixty voices with louder (brighter, accented) syllables, f0 110 to 260 Hz, 2 kHz."""
CRIES = Voices(f0=(300.0, 500.0), syllable=(0.06, 0.14), gap=(0.01, 0.04), pause_chance=0.08, cutoff=1200.0)
"""The muffled cries of `carnage`: f0 300 to 500 Hz, fast syllables, low-passed at 1.2 kHz."""
ROAR = Voices(count=60, f0=(150.0, 300.0), tilt=0.25, accent=(0.75, 1.0), cutoff=2000.0)
"""The roar of `warcry`: the crowd recipe with f0 150 to 300 Hz and loud syllables."""


@lru_cache(maxsize=1)
def _sine_basis(kmax: int = 48) -> np.ndarray:
    """`sin(2π k m / 4096)` for harmonics k = 1 … kmax and m = 0 … 4096 (the first sample
    repeated at the end for interpolation)."""
    m = np.arange(_TABLE + 1, dtype=np.float64)
    k = np.arange(1, kmax + 1, dtype=np.float64)[:, None]
    basis = np.sin(2.0 * np.pi * k * m / _TABLE)
    basis.flags.writeable = False
    return basis


def vowel_tables(f0: float, tilt: float) -> np.ndarray:
    """One cycle of a pseudo-voice on f0 for each of the six vowels, `(6, 4097)`: harmonics up to
    3.6 kHz weighted `k^−tilt · Σ_j g_j/(1 + ((k f0 − F_j)/70)^2)`."""
    basis = _sine_basis()
    K = max(1, min(len(basis), int(VOICE_TOP / f0)))
    k = np.arange(1, K + 1, dtype=np.float64)
    fk = k * f0
    gains = np.array([sum(g / (1.0 + ((fk - F) / FORMANT_HALF_WIDTH) ** 2) for F, g in zip(vowel, FORMANT_GAINS))
                      for vowel in VOWEL_FORMANTS]) * k**-tilt
    return gains @ basis[:K]


def voices_samples(v: Voices, seconds: float, gen: np.random.Generator, *, loop: bool = False) -> np.ndarray:
    """A crowd of pseudo-voices (stereo, raw) after the murmur recipe of sound.md § 6.1.

    Each voice has a fundamental, an intonation (`intonation` cents at a rate in `rate`, periodic
    in a loop), a pan, and a distance gain; it speaks syllables (Hann envelopes) of random vowels
    separated by gaps and, by chance, pauses. A syllable reads the voice's wavetable for its vowel
    from a random phase (the formant gains are computed once per voice and vowel), its frequency
    following the intonation as a linear chirp from the syllable's start (the intonation moves at
    0.4 Hz at most: the error is under 0.05 cycle at the end of a 0.25 s syllable). The syllables
    of a voice are the rows of one float32 matrix, added in place by one `bincount`. Voices are
    synthesized at 8 kHz, summed, folded (loop), and upsampled by FFT, the low-pass applied on the
    way, so the result is periodic in a loop.

    Args:
        v: The crowd's parameters.
        seconds: The loop's period, or the length (a one-shot's syllables all end inside it).
        gen: The random stream.
        loop: Fold what runs past the end onto the start (the period's sample count must be a
            multiple of 6).

    Returns:
        `(samples(seconds), 2)` float64.
    """
    from flatland.synth.dsp import fast_len

    n = samples(seconds)
    up = SR // VOICE_RATE
    if loop and n % up:
        raise ValueError(f"a voice loop needs a multiple of {up} samples, not {n}")
    n_low = -(-n // up)
    M = round(v.syllable[1] * VOICE_RATE) + 1  # samples of the longest syllable: the matrix's width
    size = n_low + M + 1 if loop else fast_len(n_low + M + 1)  # room for the last syllables
    buf = np.zeros((size, 2))
    cap = int(seconds / (v.syllable[0] + v.gap[0])) + 2  # more syllables than can fit
    limit = seconds if loop else seconds - v.syllable[1]
    j = np.arange(M)
    jf = j.astype(np.float32)[None, :]
    dt = (j / VOICE_RATE).astype(np.float32)[None, :]
    dt2 = dt * dt
    swing = v.intonation / 1200.0
    for _ in range(v.count):
        f0 = gen.uniform(*v.f0)
        rate = gen.uniform(*v.rate)
        if loop:
            rate = quantize(rate, seconds)
        phi = gen.uniform(0.0, 2.0 * np.pi)
        gl, gr = pan_gains(gen.uniform(-v.pan, v.pan))
        dist = gen.uniform(*v.distance)
        table = vowel_tables(f0, v.tilt).astype(np.float32).ravel()
        lengths = gen.uniform(*v.syllable, cap)
        gaps = np.where(gen.random(cap) < v.pause_chance, gen.uniform(*v.pause, cap), gen.uniform(*v.gap, cap))
        vowels = gen.integers(len(VOWEL_FORMANTS), size=cap)
        accents = gen.uniform(*v.accent, cap)
        starts = gen.uniform(size=cap)
        pos = gen.uniform(0.0, 1.0) + np.concatenate([[0.0], np.cumsum(lengths + gaps)[:-1]])
        count = int(np.searchsorted(pos, limit))  # positions increase: the syllables that start in time
        if count == 0:
            continue
        i0 = np.round(pos[:count] * VOICE_RATE).astype(np.int64)
        m = np.maximum(2, np.round(lengths[:count] * VOICE_RATE).astype(np.int64))
        omega = 2.0 * np.pi * rate
        arg = omega * i0 / VOICE_RATE + phi
        fa = f0 * np.exp2(swing * np.sin(arg))  # f0 · 2^(cents/1200) at the syllable's start
        fb = 0.5 * fa * swing * math.log(2.0) * omega * np.cos(arg)  # half its slope, Hz a second
        cyc = (starts[:count, None].astype(np.float32) + fa[:, None].astype(np.float32) * dt
               + fb[:, None].astype(np.float32) * dt2)
        p = (cyc - np.floor(cyc)) * np.float32(_TABLE)
        pf = np.floor(p)
        frac = p - pf
        base = pf.astype(np.int32) + (vowels[:count, None] * (_TABLE + 1)).astype(np.int32)
        lo = table[base]
        syl = lo + (table[base + 1] - lo) * frac
        hann = np.float32(0.5) - np.float32(0.5) * np.cos((2.0 * np.pi / (m - 1)).astype(np.float32)[:, None] * jf)
        syl *= hann * (jf < m[:, None]) * accents[:count, None].astype(np.float32)  # np.hanning(m), then silence
        mono = np.bincount((i0[:, None] + j[None, :]).ravel(), weights=syl.ravel(), minlength=size)[:size]
        buf[:, 0] += (dist * gl) * mono
        buf[:, 1] += (dist * gr) * mono
    low = wrap_loop(buf, n_low) if loop else buf
    size = len(low)
    spectrum = np.fft.rfft(low, axis=0)
    spectrum *= lowpass(v.cutoff, 2)(np.fft.rfftfreq(size, 1.0 / VOICE_RATE))[:, None]
    if size % 2 == 0:
        spectrum[-1] *= 0.5  # the old Nyquist bin, split between its two images
    full = np.zeros((size * up // 2 + 1, 2), dtype=np.complex128)
    full[: len(spectrum)] = spectrum
    y = np.fft.irfft(full, size * up, axis=0) * up
    return y[:n]


# ── the snap (§ 6.2), also a grain of `shatter`, `carnage`, and `crash` ─────────────────────

SNAP_MODES = ((3100.0, 0.040, 0.55), (4700.0, 0.060, 0.40), (6200.0, 0.080, 0.30), (120.0, 0.030, 0.50))
"""(Hz, τ, amplitude) of the snap: three glassy modes and a thud."""


def snap_samples(pitch: float = 1.0, seed: int = 0, seconds: float = 0.5) -> np.ndarray:
    """A line snapping like glass (mono, raw): a 3 ms crack of noise 2 to 10 kHz (peak 1), modes
    at 3.1, 4.7, and 6.2 kHz (τ 40, 60, 80 ms), and a thud at 120 Hz (30 ms), all scaled by
    `pitch` (sound.md § 6.2)."""
    gen = np.random.default_rng(seed)
    x = modes_samples(SNAP_MODES, seconds, pitch=pitch, attack_s=0.0003)
    m = samples(0.003)
    noise = band_noise(samples(0.02), 2000.0 * pitch, min(10000.0 * pitch, 0.45 * SR), rng=gen)[:m]
    u = np.arange(m) / m
    crack = noise * np.minimum(1.0, u / 0.1) * (1.0 - u) ** 2
    x[:m] += crack / (np.max(np.abs(crack)) + 1e-20)
    return x


# ── the door (§ 6.2), also `door_soft` ──────────────────────────────────────────────────────

DOOR_MODES = ((90.0, 0.18, 1.0), (141.0, 0.12, 0.6), (228.0, 0.07, 0.4), (410.0, 0.04, 0.2))
"""(Hz, τ, amplitude) of the door's wooden thunk."""
LATCH_MODES = ((2140.0, 0.050, 1.0), (3310.0, 0.050, 0.6))
"""(Hz, τ, amplitude) of the door's latch."""


def door_samples(seconds: float, gen: np.random.Generator) -> np.ndarray:
    """A heavy door (mono, raw): the wooden thunk (modes 90, 141, 228, 410 Hz; τ 180, 120, 70,
    40 ms), a 15 ms noise burst 80 Hz to 2 kHz at 0.6, and the latch 90 ms later (2140 and
    3310 Hz, τ 50 ms) at 0.25 (the prototype's balance)."""
    x = modes_samples(DOOR_MODES, seconds, attack_s=0.001)
    burst = burst_samples(seconds, 80.0, 2000.0, 0.015, gen, attack_s=0.001)
    x += 0.6 * burst / (np.max(np.abs(burst)) + 1e-20)
    d = samples(0.09)
    x[d:] += 0.25 * modes_samples(LATCH_MODES, seconds, attack_s=0.0005)[: len(x) - d]
    return x


# ══ ambience loops (§ 6.1) ══════════════════════════════════════════════════════════════════


def droplet(freq: float, tau: float, cutoff: float | None = None) -> np.ndarray:
    """A raindrop (mono, raw): a sine whose frequency starts 30 % high and settles,
    `f(1 + 0.3 exp(−t/τ))`, decaying with τ; with `cutoff`, weighted by a 12 dB-an-octave
    low-pass at its instantaneous frequency (the drop is narrow-band, so that is the low-pass)."""
    t = t_axis(samples(8.0 * tau))
    decay = np.exp(-t / tau)
    phase = 2.0 * np.pi * freq * (t + 0.3 * tau * (1.0 - decay))
    x = decay * np.sin(phase)
    if cutoff is not None:
        x *= butterworth(freq * (1.0 + 0.3 * decay) / cutoff, 2)
    return attack(x, 0.0008)


def _rain(name: str, density: float, drop_gain: float, cutoff: float | None) -> Render:
    seconds = spec(name).seconds
    n = samples(seconds)
    bed = 0.35 * band_noise(n, 300.0, 7000.0, rng=rng(name, 1), slope=-3.0, channels=2, circular=True)
    if cutoff is not None:
        bed = fft_filter(bed, lowpass(cutoff, 2), circular=True)
    drops = track(name)
    gen = rng(name, 2)
    count = int(gen.poisson(density * seconds))
    for _ in range(count):
        x = droplet(gen.uniform(1800.0, 5200.0), gen.uniform(0.004, 0.012), cutoff)
        drops.place(x, gen.uniform(0.0, seconds), pan=gen.uniform(-0.8, 0.8), gain=drop_gain * gen.uniform(0.2, 1.0))
    bed_track = track(name)
    bed_track.steady(lambda m: _tile(bed, m))
    return Render(name, {"bed": bed_track, "drops": drops}, room="street", wet=0.2,
                  notes=f"noise 300 Hz-7 kHz -3 dB/oct (0.35), {count} drops"
                        + (f", low-passed at {cutoff:g} Hz" if cutoff else ""))


def build_rain() -> Render:
    """`rain` (30 s loop): a bed of noise 300 Hz to 7 kHz tilted −3 dB an octave, independent per
    channel, at RMS 0.35, and Poisson droplets at 60 a second (1.8 to 5.2 kHz settling from 30 %
    high, τ 4 to 12 ms, amplitudes 0.2 to 1, pans ±0.8); street 0.2. The bed is filtered
    circularly instead of crossfaded, the droplets fold."""
    return _rain("rain", 60.0, 1.0, None)


def build_rain_far() -> Render:
    """`rain_far` (30 s loop): the rain low-passed at 2.5 kHz, droplets 25 a second and 6 dB
    quieter."""
    return _rain("rain_far", 25.0, 0.5, 2500.0)


def build_murmur() -> Render:
    """`murmur` (40 s loop): fourteen pseudo-voices (`MURMUR`), parlor 0.2."""
    name = "murmur"
    seconds = spec(name).seconds
    y = voices_samples(MURMUR, seconds, rng(name, 1), loop=True)
    return Render(name, _rotated({"voices": y}), room="parlor", wet=0.2,
                  notes="14 voices, f0 95-220 Hz, 6 vowels, low-pass 2.5 kHz, parlor 0.2")


def build_crowd() -> Render:
    """`crowd` (60 s loop): the murmur recipe with sixty voices, louder syllables (harmonics
    `k^−0.35`, accents 0.6 to 1), f0 110 to 260 Hz, low-passed at 2 kHz; hall 0.4."""
    name = "crowd"
    seconds = spec(name).seconds
    y = voices_samples(CROWD, seconds, rng(name, 1), loop=True)
    return Render(name, _rotated({"voices": y}), room="hall", wet=0.4,
                  notes="60 voices, f0 110-260 Hz, low-pass 2 kHz, hall 0.4")


def build_chirps() -> Render:
    """`chirps` (20 s loop): 14 chirps a second (`chirp_wave`), start 2.4 to 3.6 kHz, end 3.8 to
    5.6 kHz, 30 to 80 ms, trills 35 to 60 Hz, amplitudes 0.2 to 1, pans ±1; line 0.2."""
    name = "chirps"
    seconds = spec(name).seconds
    tr = track(name)
    count = chirp_field(tr, seconds, 14.0, (2400.0, 3600.0), (3800.0, 5600.0), rng(name, 1))
    return Render(name, _rotated({"chirps": tr.finish()}), room="line", wet=0.2, notes=f"{count} chirps, line 0.2")


def build_fog() -> Render:
    """`fog` (30 s loop): noise 150 to 1200 Hz tilted −3 dB an octave, independent per channel,
    amplitude modulated ±25 % with a 10 s period; street 0.2."""
    name = "fog"
    n = samples(spec(name).seconds)
    bed = band_noise(n, 150.0, 1200.0, rng=rng(name, 1), slope=-3.0, channels=2, circular=True)
    am = 1.0 + 0.25 * np.sin(_cycles(round(spec(name).seconds / 10.0), n) + rng(name, 2).uniform(0, 2 * np.pi))
    y = bed * am[:, None]
    tr = track(name)
    tr.steady(lambda m: _tile(y, m))
    return Render(name, {"air": tr}, room="street", wet=0.2, notes="noise 150-1200 Hz, AM 25 % / 10 s")


def build_sand() -> Render:
    """`sand` (10 s loop): Poisson grains at 800 a second, each 1 ms of noise band-passed 3 to
    8 kHz, random amplitudes, pans ±0.1 (`sand_samples`); street 0.2."""
    name = "sand"
    y = sand_samples(spec(name).seconds, rng(name, 1), loop=True)
    tr = track(name)
    tr.steady(lambda m: _tile(y, m))
    return Render(name, {"sand": tr}, room="street", wet=0.2, notes="800 grains/s, 3-8 kHz")


def build_buzz() -> Render:
    """`buzz` (10 s loop): 29 harmonics (`k^−0.8`) on 170 Hz, pitch jittering ±3 % at 0.7 Hz and
    ±1.5 % at 3.1 Hz, amplitude ±30 % at 0.2 Hz (0.23 Hz quantized to the period), low-passed at
    1.8 kHz (4th order); dry. The phase advances a whole number of cycles per period."""
    from flatland.synth.instruments import harmonic_sum

    name = "buzz"
    seconds = spec(name).seconds
    n = samples(seconds)
    gen = rng(name, 1)
    t = t_axis(n)
    jitter = (0.03 * np.sin(2.0 * np.pi * quantize(0.7, seconds) * t + gen.uniform(0, 2 * np.pi))
              + 0.015 * np.sin(2.0 * np.pi * quantize(3.1, seconds) * t + gen.uniform(0, 2 * np.pi)))
    freq = quantize(170.0, seconds) * (1.0 + jitter)
    advance = float(np.sum(freq)) / SR
    freq *= round(advance) / advance
    phase = 2.0 * np.pi * np.concatenate([[0.0], np.cumsum(freq[:-1])]) / SR
    x = harmonic_sum(phase, np.arange(1, 30, dtype=np.float64) ** -0.8, np.float64)
    x *= 1.0 + 0.3 * np.sin(2.0 * np.pi * quantize(0.23, seconds) * t + gen.uniform(0, 2 * np.pi))
    x = fft_filter(x, lowpass(1800.0, 4), circular=True)
    tr = track(name)
    tr.steady(lambda m: _tile(x, m))
    return Render(name, {"buzz": tr}, room="none", wet=0.0, notes="29 harmonics on 170 Hz, jitter, LP 1.8 kHz, dry")


def build_peacecry() -> Render:
    """`peacecry` (12 s loop): one Woman's hum, `peacecry_samples(12, 233.083, 0.5, loop=12)`
    (B♭3 quantized to 2797 cycles a loop); centered (scenes pan it); street 0.2."""
    name = "peacecry"
    seconds = spec(name).seconds
    x = peacecry_samples(seconds, 233.083, 0.5, loop=seconds)
    tr = track(name)
    tr.steady(lambda m: _tile(x, m))
    return Render(name, {"hum": tr}, room="street", wet=0.2, notes="hum on 2797/12 Hz, sway 0.5 Hz")


def build_unseen() -> Render:
    """`unseen` (12 s loop): A1 (55 Hz) with 110 Hz at 0.45 and 165 Hz at 0.12, amplitude ±15 %
    at 0.25 Hz, centered; whole cycles a loop by integer phase; street 0.2."""
    name = "unseen"
    seconds = spec(name).seconds
    n = samples(seconds)
    c = round(55.0 * seconds)
    x = np.sin(_cycles(c, n)) + 0.45 * np.sin(_cycles(2 * c, n) + 1.0) + 0.12 * np.sin(_cycles(3 * c, n) + 2.0)
    x *= 1.0 + 0.15 * np.sin(_cycles(round(0.25 * seconds), n))
    tr = track(name)
    tr.steady(lambda m: _tile(x, m))
    return Render(name, {"tone": tr}, room="street", wet=0.2, notes="55 + 110 (0.45) + 165 Hz (0.12), AM 15 %")


def build_carnage() -> Render:
    """`carnage` (30 s loop): a rumble (noise 30 to 200 Hz swelling and ebbing with a 10 s period),
    `snap` grains at 4 a second (pitches ±15 %, pans ±0.8, amplitudes 0.2 to 1), and muffled cries
    (`CRIES`); balanced as rumble 0 LU, snaps −3 LU, cries −10 LU; hall 0.45."""
    name = "carnage"
    seconds = spec(name).seconds
    n = samples(seconds)
    rumble = band_noise(n, 30.0, 200.0, rng=rng(name, 1), channels=2, circular=True)
    swell = 0.3 + 0.7 * (0.5 - 0.5 * np.cos(_cycles(round(seconds / 10.0), n)))
    rumble *= swell[:, None]
    snaps = track(name)
    gen = rng(name, 2)
    count = int(gen.poisson(4.0 * seconds))
    for k in range(count):
        snaps.place(snap_samples(gen.uniform(0.85, 1.15), seed=k), gen.uniform(0.0, seconds),
                    pan=gen.uniform(-0.8, 0.8), gain=gen.uniform(0.2, 1.0))
    cries = voices_samples(CRIES, seconds, rng(name, 3), loop=True)
    parts = _balance({"rumble": (rumble, 0.0), "snaps": (snaps.finish(), -3.0), "cries": (cries, -10.0)}, loop=True)
    return Render(name, _rotated(parts), room="hall", wet=0.45,
                  notes=f"rumble 30-200 Hz, {count} snaps, cries 300-500 Hz at -10 LU, hall 0.45")


def build_warcry() -> Render:
    """`warcry` (20 s loop): the chirps recipe at 200 chirps a second an octave lower (start 1.2 to
    1.8 kHz, end 1.9 to 2.8 kHz) merged at equal loudness with a roar (`ROAR`); line 0.3."""
    name = "warcry"
    seconds = spec(name).seconds
    tr = track(name)
    count = chirp_field(tr, seconds, 200.0, (1200.0, 1800.0), (1900.0, 2800.0), rng(name, 1))
    roar = voices_samples(ROAR, seconds, rng(name, 2), loop=True)
    parts = _balance({"chirps": (tr.finish(), 0.0), "roar": (roar, 0.0)}, loop=True)
    return Render(name, _rotated(parts), room="line", wet=0.3, notes=f"{count} chirps 1.2-2.8 kHz + roar, line 0.3")


# ══ one-shots (§ 6.2) ═══════════════════════════════════════════════════════════════════════


def build_feel() -> Render:
    """`feel` (3 s): smooth contact gliding round a perimeter, noise 1.2 to 4 kHz with a ripple at
    8 Hz (±30 %), fade in 0.3 s, out 0.6 s."""
    name = "feel"
    n = samples(spec(name).seconds)
    t = t_axis(n)
    x = band_noise(n, 1200.0, 4000.0, rng=rng(name, 1)) * (1.0 + 0.3 * np.sin(2.0 * np.pi * 8.0 * t))
    x *= shape(n, [(0.0, 0.0), (0.3, 1.0), (2.4, 1.0), (3.0, 0.0)])
    tr = track(name)
    tr.place(x, 0.0)
    return Render(name, {"feel": tr}, room="street", wet=0.2, notes="noise 1.2-4 kHz, ripple 8 Hz")


def build_snap() -> Render:
    """`snap` (0.5 s): `snap_samples()`, a 3 ms crack, three glassy modes, and a thud."""
    name = "snap"
    tr = track(name)
    tr.place(snap_samples(1.0, seed=int(rng(name).integers(1 << 30))), 0.005)
    return Render(name, {"snap": tr}, room="street", wet=0.2, notes="crack 2-10 kHz, modes 3.1/4.7/6.2 kHz, 120 Hz")


def build_shatter() -> Render:
    """`shatter` (1.8 s): twenty `snap` grains in 0.6 s, thinning out (onsets crowd the start and
    amplitudes fall from 1 to 0.35), pitches ±15 %, pans ±0.7."""
    name = "shatter"
    gen = rng(name, 1)
    onsets = 0.6 * np.sort(gen.uniform(0.0, 1.0, 20)) ** 1.8
    onsets[0] = 0.0
    tr = track(name)
    for k, at in enumerate(onsets):
        amp = (1.0 - 0.65 * at / 0.6) * gen.uniform(0.6, 1.0)
        tr.place(snap_samples(gen.uniform(0.85, 1.15), seed=100 + k, seconds=0.6), 0.005 + at,
                 pan=gen.uniform(-0.7, 0.7), gain=amp)
    return Render(name, {"glass": tr}, room="street", wet=0.2, notes="20 snaps in 0.6 s, thinning")


def build_clamor() -> Render:
    """`clamor` (8 s): 40 hisses (noise 2 to 9 kHz, bursts of 0.3 to 1.2 s) and 30 hoots (breathy
    tones gliding 400 to 250 Hz in 0.3 to 0.6 s) over an 8 s crowd (`CROWD`), balanced as hiss
    0 LU, hoots −3 LU, crowd −6 LU; all under the envelope (in by 1 s, full from 2 to 6 s, out by
    8 s), onsets drawn from it; hall 0.35."""
    from flatland.synth.instruments import formant_gains, harmonic_sum

    name = "clamor"
    seconds = spec(name).seconds
    n = samples(seconds)
    env = shape(n, [(0.0, 0.0), (1.0, 0.85), (2.0, 1.0), (6.0, 1.0), (8.0, 0.0)])
    gen = rng(name, 1)

    def onset(length: float) -> float:  # onsets where the envelope is high
        while True:
            at = gen.uniform(0.0, seconds - 0.2)
            if gen.uniform() < env[min(n - 1, samples(at + 0.5 * length))]:
                return at

    hiss = track(name)
    for _ in range(40):
        length = gen.uniform(0.3, 1.2)
        m = samples(length)
        x = band_noise(m, 2000.0, 9000.0, rng=gen) * shape(
            m, [(0.0, 0.0), (gen.uniform(0.04, 0.12), 1.0), (length - gen.uniform(0.15, 0.3), 0.8), (length, 0.0)])
        at = onset(length)
        hiss.place(x * env[min(n - 1, samples(at))], at, pan=gen.uniform(-0.9, 0.9), gain=gen.uniform(0.3, 1.0))
    hoots = track(name)
    gains = formant_gains(320.0, "u")
    for _ in range(30):
        length = gen.uniform(0.3, 0.6)
        m = samples(length)
        t = t_axis(m)
        f = 400.0 * (250.0 / 400.0) ** (t / length)
        tone = harmonic_sum(2.0 * np.pi * np.cumsum(f) / SR + gen.uniform(0, 2 * np.pi), gains / gains.max())
        breath = band_noise(m, 300.0, 2500.0, rng=gen)
        x = (tone / (np.max(np.abs(tone)) + 1e-20) + 0.25 * breath) * shape(
            m, [(0.0, 0.0), (0.04, 1.0), (0.6 * length, 0.8), (length, 0.0)])
        at = onset(length)
        hoots.place(x * env[min(n - 1, samples(at))], at, pan=gen.uniform(-0.9, 0.9), gain=gen.uniform(0.4, 1.0))
    crowd = voices_samples(CROWD, seconds, rng(name, 2)) * env[:, None]
    parts = _balance({"hiss": (hiss.finish(), 0.0), "hoots": (hoots.finish(), -3.0), "crowd": (crowd, -6.0)})
    return Render(name, parts, room="hall", wet=0.35, notes="40 hisses, 30 hoots 400-250 Hz, crowd at -6 LU, hall")


def build_applause() -> Render:
    """`applause` (6 s): Poisson clicks at 300 a second (bursts of 2 to 5 ms, noise 0.8 to 6 kHz,
    random gains, pans ±0.9), thinning and softening with the envelope (up over 0.8 s, sustained
    3 s, decaying 2 s); hall 0.35."""
    name = "applause"
    seconds = spec(name).seconds
    n = samples(seconds)
    env = shape(n, [(0.0, 0.0), (0.8, 1.0), (3.8, 1.0), (5.8, 0.0)])
    gen = rng(name, 1)
    count = int(gen.poisson(300.0 * seconds))
    onsets = gen.integers(0, n, count)
    keep = gen.uniform(size=count) < env[onsets]  # the clapping thins out with the envelope
    onsets = onsets[keep]
    count = len(onsets)
    m = samples(0.005)
    lengths = gen.uniform(0.002, 0.005, count)
    t = t_axis(m)[None, :]
    burst = np.exp(-t / (lengths[:, None] / 4.6)) * (t < lengths[:, None]) * np.minimum(1.0, t / 0.0002)
    grains = gen.standard_normal((count, m)) * burst
    amps = gen.uniform(0.15, 1.0, count) ** 1.5 * np.sqrt(env[onsets])
    theta = (gen.uniform(-0.9, 0.9, count) + 1.0) * np.pi / 4.0
    y = _place_grains(n, onsets, grains, amps * np.cos(theta), amps * np.sin(theta), loop=False)
    y = fft_filter(y, bandpass(800.0, 6000.0))
    return Render(name, {"claps": y}, room="hall", wet=0.35, notes=f"{count} clicks 0.8-6 kHz, hall 0.35")


def build_chirrup() -> Render:
    """`chirrup` (0.5 s): the King of Lineland's two voices at once (`chirp_wave`): a bass chirp
    380 to 520 Hz in 0.22 s with a 28 Hz trill (L 1.0, R 0.35) and a tenor chirp 760 to 1040 Hz
    in 0.20 s with a 31 Hz trill, 12 ms later (L 0.35, R 1.0)."""
    name = "chirrup"
    bass = chirp_wave(380.0, 520.0, 0.22, 28.0)
    tenor = chirp_wave(760.0, 1040.0, 0.20, 31.0)
    tr = track(name)
    tr.place(np.stack([bass, 0.35 * bass], axis=1), 0.01)
    tr.place(np.stack([0.35 * tenor, tenor], axis=1), 0.022)
    return Render(name, {"king": tr}, room="street", wet=0.2, notes="bass 380-520 Hz + tenor 760-1040 Hz")


def build_bell() -> Render:
    """`bell` (3 s): the breakfast-bell, `handbell` on E6 (1318.5 Hz), four strikes 0.35 s apart."""
    from flatland.synth.instruments import handbell

    name = "bell"
    tr = track(name)
    tr.place(handbell(1318.51, [0.0, 0.35, 0.70, 1.05], dur=3.0, seed=int(rng(name).integers(1 << 30))), 0.0)
    return Render(name, {"bell": tr}, room="street", wet=0.2, notes="handbell E6, 4 strikes")


def build_herald() -> Render:
    """`herald` (3 s): the town crier's bell, `handbell` on A5 (880 Hz), three strikes 0.5 s apart,
    the pitch swinging ±10 cents."""
    from flatland.synth.instruments import handbell

    name = "herald"
    tr = track(name)
    tr.place(handbell(880.0, [0.0, 0.5, 1.0], dur=3.0, swing_cents=10.0, seed=int(rng(name).integers(1 << 30))), 0.0)
    return Render(name, {"bell": tr}, room="street", wet=0.2, notes="handbell A5, 3 strikes, swing 10 cents")


def build_glass_turn() -> Render:
    """`glass_turn` (1.2 s): a wooden knock (modes 320 and 530 Hz, τ 40 ms) and a 0.6 s burst of
    `sand` from 0.08 s, the sand 6 LU under the knock."""
    name = "glass_turn"
    seconds = spec(name).seconds
    n = samples(seconds)
    knock = modes_samples(((320.0, 0.04, 1.0), (530.0, 0.04, 0.6)), seconds, attack_s=0.001)
    sand = sand_samples(seconds, rng(name, 1), loop=False)
    sand *= shape(n, [(0.08, 0.0), (0.14, 1.0), (0.48, 1.0), (0.68, 0.0)])[:, None]
    parts = _balance({"knock": (knock, 0.0), "sand": (sand, -6.0)})
    return Render(name, parts, room="street", wet=0.2, notes="knock 320/530 Hz + 0.6 s of sand")


def build_presence() -> Render:
    """`presence` (3.5 s): a chilling breath, noise 2.5 to 8 kHz rising over 0.8 s and falling
    over 2.7 s, a 55 Hz sine swelling at −12 dB, and a faint 2.6 kHz sine at −24 dB (RMS re the
    noise at its peak)."""
    name = "presence"
    n = samples(spec(name).seconds)
    t = t_axis(n)
    breath = shape(n, [(0.0, 0.0), (0.8, 1.0), (3.5, 0.0)])
    swell = shape(n, [(0.0, 0.0), (1.4, 1.0), (3.5, 0.0)])
    x = band_noise(n, 2500.0, 8000.0, rng=rng(name, 1)) * breath
    x += math.sqrt(2.0) * 10 ** (-12 / 20) * np.sin(2.0 * np.pi * 55.0 * t) * swell
    x += math.sqrt(2.0) * 10 ** (-24 / 20) * np.sin(2.0 * np.pi * 2600.0 * t + 1.0) * breath
    tr = track(name)
    tr.place(x, 0.0)
    return Render(name, {"breath": tr}, room="street", wet=0.2, notes="noise 2.5-8 kHz, 55 Hz -12 dB, 2.6 kHz -24 dB")


ARRIVE_GROW = 2.1
"""Seconds the section of `arrive` grows (and `depart` shrinks); the rest is a release."""


def _section_file(name: str, arriving: bool) -> Render:
    seconds = spec(name).seconds
    n = samples(seconds)
    t = t_axis(n)
    if arriving:  # the height goes from the radius to 0, then the full section releases
        h = np.clip(1.0 - t / ARRIVE_GROW, 0.0, 1.0)
        env = shape(n, [(ARRIVE_GROW, 1.0), (seconds, 0.0)])
    else:  # the full section swells in, then shrinks to a point
        h = np.clip((t - (seconds - ARRIVE_GROW)) / ARRIVE_GROW, 0.0, 1.0)
        env = shape(n, [(0.0, 0.0), (seconds - ARRIVE_GROW, 1.0)])
    x = section_samples(h, 1.0) * env
    tr = track(name)
    tr.place(x, 0.0)
    return Render(name, {"section": tr}, room="street", wet=0.2,
                  notes=f"section_samples, {'growing' if arriving else 'shrinking'} over {ARRIVE_GROW:g} s")


def build_arrive() -> Render:
    """`arrive` (2.5 s): the Sphere's section appearing and growing, `section_samples` with the
    height going from the radius to 0 over 2.1 s, then a 0.4 s release at full size."""
    return _section_file("arrive", True)


def build_depart() -> Render:
    """`depart` (2.5 s): the reverse, a 0.4 s swell at full size, then the section shrinking to a
    point over 2.1 s."""
    return _section_file("depart", False)


PULSE_NOTES = {1: 293.6648, 2: 440.0, 3: 587.3295}
"""D4, A4 and D5: `pulse1`, `pulse2`, `pulse3`."""


def _build_pulse(k: int) -> Render:
    """`pulse1` … `pulse3` (1.2 s): a sub thump (50 Hz, τ 0.1 s, about −26 dB at 0.3 s) and a
    shimmering swell on D4, A4, or D5: a choir `u` (4 voices) and sines on the note and its octave
    under a 7 Hz tremolo."""
    from flatland.synth.instruments import choir

    name = f"pulse{k}"
    seconds = spec(name).seconds
    n = samples(seconds)
    t = t_axis(n)
    f0 = PULSE_NOTES[k]
    thump = np.sin(2.0 * np.pi * 50.0 * t) * np.exp(-t / 0.1)
    attack(thump, 0.002)
    swell_env = shape(n, [(0.0, 0.0), (0.28, 1.0), (seconds, 0.0)])
    voice = np.zeros(n)
    c = choir(f0, 0.3, "u", voices=4, attack=0.25, release=0.85, vib_cents=8.0, seed=10 + k)
    voice[: min(n, len(c))] += c[:n]
    shimmer = (0.5 * np.sin(2.0 * np.pi * f0 * t) + 0.25 * np.sin(2.0 * np.pi * 2.0 * f0 * t + 0.7)) \
        * (1.0 + 0.35 * np.sin(2.0 * np.pi * 7.0 * t)) * swell_env
    tr = track(name)
    tr.place(thump, 0.0)
    tr.place(0.6 * voice + 0.5 * shimmer, 0.0)
    return Render(name, {"pulse": tr}, room="street", wet=0.2, notes=f"thump 50 Hz + choir u and sines on {f0:.2f} Hz")


def shepard_glissando(seconds: float, pitch_class: float, octaves: float, *, center: float = 500.0,
                      sigma: float = 1.0) -> np.ndarray:
    """A Shepard glissando (mono, raw): octave partials of `pitch_class` all gliding up `octaves`
    over `seconds` (exponentially), weighted `exp(−½ (log2(f/center)/sigma)^2)`, partials from
    25 Hz to 9 kHz."""
    n = samples(seconds)
    rise = octaves * t_axis(n) / seconds
    base = pitch_class
    while base > 25.0:
        base /= 2.0
    x = np.zeros(n)
    for j in range(12):
        f = base * np.exp2(j + rise)
        if float(f[-1]) < 25.0 or float(f[0]) > 9000.0:
            continue
        w = np.exp(-0.5 * (np.log2(f / center) / sigma) ** 2) * (f > 25.0) * (f < 9000.0)
        x += w * np.sin(2.0 * np.pi * np.cumsum(f) / SR + 0.37 * j)
    return x


def build_lift() -> Render:
    """`lift` (3 s): out of the plane. Noise whose band-pass center glides from 300 Hz to 6 kHz
    (a Gaussian band of 0.5 octave, STFT) under a Shepard glissando on D rising an octave, the
    noise 3 LU under it; swelling to 1.9 s, then fading."""
    name = "lift"
    seconds = spec(name).seconds
    n = samples(seconds)
    env = shape(n, [(0.0, 0.0), (1.9, 1.0), (seconds, 0.0)])
    noise = stft_filter(rng(name, 1).standard_normal(n), moving_band(glide_curve(300.0, 6000.0, 0.0, seconds), 0.5),
                        frame=2048, hop=512) * env
    tone = shepard_glissando(seconds, 293.6648, 1.0) * env
    parts = _balance({"shepard": (tone, 0.0), "air": (noise, -3.0)})
    return Render(name, parts, room="street", wet=0.2, notes="Shepard gliss on D + noise band 300 Hz-6 kHz")


def _fold(name: str, up: bool) -> Render:
    """Three sines a fifth apart (D4, A4, E5 up; D5, A5, E6 down) gliding an octave over 0.15 to
    1.7 s (cosine in log pitch) with a soft whoosh 10 LU under them, its band following."""
    seconds = spec(name).seconds
    n = samples(seconds)
    env = shape(n, [(0.0, 0.0), (0.25, 1.0), (1.4, 0.9), (seconds, 0.0)])
    move = shape(n, [(0.15, 0.0), (1.7, 1.0)])
    octave = move if up else 1.0 - move
    base = 293.6648 * np.exp2(octave)
    x = np.zeros(n)
    for ratio, amp in ((1.0, 1.0), (1.5, 0.7), (2.25, 0.5)):
        x += amp * np.sin(2.0 * np.pi * np.cumsum(base * ratio) / SR + ratio)
    x *= env
    a, b = (800.0, 1600.0) if up else (1600.0, 800.0)
    whoosh = stft_filter(rng(name, 1).standard_normal(n),
                         moving_band(glide_curve(a, b, 0.15, 1.7), 0.7, 400.0, 4000.0), frame=2048, hop=512) * env
    parts = _balance({"sines": (x, 0.0), "whoosh": (whoosh, -10.0)})
    return Render(name, parts, room="street", wet=0.2, notes=f"3 sines a fifth apart gliding an octave {'up' if up else 'down'}")


def build_fold_up() -> Render:
    """`fold_up` (2 s): a dimension gained, three sines a fifth apart gliding an octave up."""
    return _fold("fold_up", True)


def build_fold_down() -> Render:
    """`fold_down` (2 s): a dimension lost, three sines a fifth apart gliding an octave down."""
    return _fold("fold_down", False)


def build_whoosh() -> Render:
    """`whoosh` (1.2 s): a soft air sweep, noise 400 Hz to 4 kHz whose band center moves from
    500 to 2500 Hz (Gaussian, 0.6 octave), envelope `sin²`."""
    name = "whoosh"
    seconds = spec(name).seconds
    n = samples(seconds)
    x = stft_filter(rng(name, 1).standard_normal(n), moving_band(glide_curve(500.0, 2500.0, 0.0, seconds), 0.6, 400.0, 4000.0),
                    frame=2048, hop=512)
    x *= np.sin(np.pi * t_axis(n) / seconds) ** 2
    tr = track(name)
    tr.place(x, 0.0)
    return Render(name, {"air": tr}, room="street", wet=0.2, notes="noise 400 Hz-4 kHz, center 500-2500 Hz, sin^2")


def build_door() -> Render:
    """`door` (1.6 s): `door_samples`, a wooden thunk, a noise burst, and the latch; cell 0.3."""
    name = "door"
    tr = track(name)
    tr.place(door_samples(spec(name).seconds, rng(name, 1)), 0.0)
    return Render(name, {"door": tr}, room="cell", wet=0.3, notes="thunk 90/141/228/410 Hz, burst, latch; cell 0.3")


def build_door_soft() -> Render:
    """`door_soft` (2 s): the door low-passed at 1 kHz (12 dB an octave) in the hall at wet 0.5:
    a door far away."""
    name = "door_soft"
    x = fft_filter(door_samples(spec(name).seconds, rng(name, 1)), lowpass(1000.0, 2))
    tr = track(name)
    tr.place(x, 0.0)
    return Render(name, {"door": tr}, room="hall", wet=0.5, notes="door low-passed at 1 kHz, hall 0.5")


def build_lock() -> Render:
    """`lock` (0.6 s): a key, two metallic clicks (modes 2.8 and 3.6 kHz, τ 15 ms) 0.18 s apart
    and a low clunk (160 Hz, τ 25 ms) with the second."""
    name = "lock"
    click = modes_samples(((2800.0, 0.015, 1.0), (3600.0, 0.015, 0.7)), 0.25, attack_s=0.0005)
    clunk = modes_samples(((160.0, 0.025, 0.8),), 0.25, attack_s=0.001)
    tr = track(name)
    tr.place(click, 0.02)
    tr.place(click + clunk, 0.20)
    return Render(name, {"key": tr}, room="street", wet=0.2, notes="clicks 2.8/3.6 kHz 0.18 s apart, clunk 160 Hz")


def build_latch() -> Render:
    """`latch` (0.3 s): one light click, the door's latch modes (2140 and 3310 Hz) with τ 25 and
    20 ms and a 1.5 ms tick of noise 2 to 8 kHz."""
    name = "latch"
    x = modes_samples(((2140.0, 0.025, 1.0), (3310.0, 0.020, 0.6)), 0.25, attack_s=0.0005)
    x += 0.3 * burst_samples(0.25, 2000.0, 8000.0, 0.0006, rng(name, 1), attack_s=0.0002)
    tr = track(name)
    tr.place(x, 0.01)
    return Render(name, {"latch": tr}, room="street", wet=0.2, notes="latch 2140/3310 Hz + noise tick")


def build_crash() -> Render:
    """`crash` (2.5 s): the crash outside, noise 100 Hz to 8 kHz decaying with τ 0.25 s (RMS 0.5),
    a low boom (50 Hz falling to 40 Hz, τ 0.8 s, amplitude 1), and ten debris snaps over 1 s
    (pitches 0.7 to 1.3, amplitudes 0.15 to 0.5, pans ±0.8)."""
    name = "crash"
    seconds = spec(name).seconds
    n = samples(seconds)
    t = t_axis(n)
    gen = rng(name, 1)
    noise = 0.5 * burst_samples(seconds, 100.0, 8000.0, 0.25, gen, attack_s=0.003)
    f = 40.0 + 10.0 * np.exp(-t / 0.35)
    boom = np.exp(-t / 0.8) * np.sin(2.0 * np.pi * np.cumsum(f) / SR)
    attack(boom, 0.005)
    tr = track(name)
    tr.place(noise + boom, 0.0)
    for k, at in enumerate(np.sort(gen.uniform(0.05, 1.05, 10))):
        tr.place(snap_samples(gen.uniform(0.7, 1.3), seed=200 + k), at, pan=gen.uniform(-0.8, 0.8),
                 gain=gen.uniform(0.15, 0.5))
    return Render(name, {"crash": tr}, room="street", wet=0.2, notes="noise 100 Hz-8 kHz, boom 50-40 Hz, 10 debris snaps")


def build_boom() -> Render:
    """`boom` (3 s): the crash inside, sines at 35 and 70 Hz (τ 0.5 s; amplitudes 1 and 0.7) and
    dull noise 60 to 400 Hz (RMS 0.35, τ 0.35 s); an 8 ms attack."""
    name = "boom"
    seconds = spec(name).seconds
    t = t_axis(samples(seconds))
    x = np.exp(-t / 0.5) * (np.sin(2.0 * np.pi * 35.0 * t) + 0.7 * np.sin(2.0 * np.pi * 70.0 * t + 0.5))
    x += 0.35 * burst_samples(seconds, 60.0, 400.0, 0.35, rng(name, 1), attack_s=0.008)
    attack(x, 0.008)
    tr = track(name)
    tr.place(x, 0.0)
    return Render(name, {"boom": tr}, room="street", wet=0.2, notes="35 + 70 Hz, noise 60-400 Hz")


def build_thunder() -> Render:
    """`thunder` (7 s): a crack (noise 400 Hz to 6 kHz, τ 80 ms, peak 0.5) and a rolling rumble
    (noise 25 to 400 Hz, −3 dB an octave, peak 1) under `exp(−t/1.8) (0.6 + 0.4 |sin(2π 0.9 t + φ)|)`
    with a 50 ms onset (the prototype's balance). The rumble's 25 Hz edge is 4th order (24 dB an
    octave): with the noise band's usual 2nd-order edge the tilted rumble put 39 dB under the total
    below 20 Hz, and § 9 asks for 40."""
    name = "thunder"
    seconds = spec(name).seconds
    n = samples(seconds)
    t = t_axis(n)
    gen = rng(name, 1)
    crack = burst_samples(seconds, 400.0, 6000.0, 0.08, gen, attack_s=0.002)
    edge, top = highpass(25.0, 4), lowpass(400.0, 2)
    roll = fft_filter(gen.standard_normal(n), lambda f: edge(f) * top(f) * (np.maximum(f, 1.0) / 1000.0) ** (-3.0 / 6.02))
    env = np.exp(-t / 1.8) * (0.6 + 0.4 * np.abs(np.sin(2.0 * np.pi * 0.9 * t + gen.uniform(0, np.pi))))
    env *= np.clip(t / 0.05, 0.0, 1.0)
    x = 0.5 * crack / np.max(np.abs(crack)) + roll / np.max(np.abs(roll)) * env
    tr = track(name)
    tr.place(x, 0.0)
    return Render(name, {"thunder": tr}, room="street", wet=0.2, notes="crack 400 Hz-6 kHz + rumble 25-400 Hz")


def glide_samples(seconds: float, gen: np.random.Generator) -> np.ndarray:
    """A Flatlander gliding (mono, raw): a soft brush of noise 300 Hz to 2.5 kHz under a `sin²`
    swell, its grain moving by ±15 % at a slow random rate."""
    n = samples(seconds)
    x = band_noise(n, 300.0, 2500.0, rng=gen)
    wobble = fft_filter(gen.standard_normal(n), lowpass(12.0, 2))
    wobble /= np.max(np.abs(wobble)) + 1e-20
    return x * (1.0 + 0.15 * wobble) * np.sin(np.pi * t_axis(n) / seconds) ** 2


def build_glide() -> Render:
    """`glide` (1 s): a soft brush of noise 300 Hz to 2.5 kHz, swelling and fading
    (`glide_samples`); `sfx.glide` moves it with `glide_motion`."""
    name = "glide"
    tr = track(name)
    tr.place(glide_samples(spec(name).seconds, rng(name, 1)), 0.0)
    return Render(name, {"brush": tr}, room="street", wet=0.2, notes="noise 300 Hz-2.5 kHz, sin^2")


def build_stamp() -> Render:
    """`stamp` (0.4 s): an official seal, a thump (160 and 260 Hz, τ 25 ms) and a paper slap (noise
    1 to 6 kHz over 8 ms, peak 0.9: 6 dB under the thump, K-weighted, over its first 10 ms)."""
    name = "stamp"
    seconds = spec(name).seconds
    x = modes_samples(((160.0, 0.025, 1.0), (260.0, 0.025, 0.7)), seconds, attack_s=0.001)
    m = samples(0.008)
    slap = band_noise(samples(0.03), 1000.0, 6000.0, rng=rng(name, 1))[:m] * shape(m, [(0.0, 0.0), (0.0008, 1.0), (0.008, 0.0)])
    x[:m] += 0.9 * slap / (np.max(np.abs(slap)) + 1e-20)
    tr = track(name)
    tr.place(x, 0.005)
    return Render(name, {"stamp": tr}, room="street", wet=0.2, notes="thump 160/260 Hz + paper slap 1-6 kHz")


TICK_MODES = ((1200.0, 0.006, 1.0), (2900.0, 0.006, 1.5))
TICK_PHASES = (0.0, 0.90)
"""The wooden tick: modes 1.2 and 2.9 kHz with τ 6 ms. The upper mode's amplitude (1.5) and phase
(0.90 rad) and a 3 ms attack bring the peak-to-loudness ratio from 21.2 to 19.1 dB, so that the
file reaches −20.1 LUFS (maximum momentary) under the −1 dBTP ceiling; with equal phases, unit
amplitudes and a 0.8 ms attack it stalls at −20.9 (measured), outside § 9's ±0.5."""


def build_tick() -> Render:
    """`tick` (0.15 s): a wooden tick, modes 1.2 and 2.9 kHz with τ 6 ms (`TICK_MODES`), a 3 ms
    attack (the longest § 5.3 gives struck sounds)."""
    name = "tick"
    x = modes_samples(TICK_MODES, 0.12, attack_s=0.003, phases=TICK_PHASES)
    tr = track(name)
    tr.place(x, 0.003)
    return Render(name, {"tick": tr}, room="street", wet=0.2, notes="modes 1.2/2.9 kHz, tau 6 ms")


def build_scuffle() -> Render:
    """`scuffle` (1.2 s): six policemen closing in, eight quick taps (`tap_samples`, pitches 0.8 to
    1.25, growing from 0.6 to 1 in amplitude, pans ±0.6) and two glides (`glide_samples`, 0.45 s,
    6 dB under the taps, panned left and right)."""
    name = "scuffle"
    gen = rng(name, 1)
    gaps = gen.uniform(0.6, 1.4, 8)
    onsets = 0.02 + 0.9 * (np.cumsum(gaps) - gaps[0]) / np.sum(gaps)
    tr = track(name)
    for k, at in enumerate(onsets):
        tr.place(tap_samples(1 + k % 4, pitch=gen.uniform(0.8, 1.25)), at, pan=gen.uniform(-0.6, 0.6),
                 gain=0.6 + 0.4 * k / 7)
    for at, pan in ((0.05, -0.5), (0.5, 0.5)):
        tr.place(glide_samples(0.45, gen), at, pan=pan, gain=10 ** (-6 / 20))
    return Render(name, {"scuffle": tr}, room="street", wet=0.2, notes="8 taps + 2 glides")


PING_NOTES = {1: 587.3295, 2: 880.0, 4: 1174.659, 6: 1479.978, 8: 1760.0, 16: 2349.318}
"""D5, A5, D6, F#6, A6, D7 for the counts 1, 2, 4, 6, 8, 16."""


def _build_ping(k: int) -> Render:
    """`ping1` … `ping16` (2 s): a celesta strike for the count (`PING_NOTES`); space 0.3."""
    from flatland.synth.instruments import celesta

    name = f"ping{k}"
    tr = track(name)
    tr.place(celesta(PING_NOTES[k], spec(name).seconds, seed=k), 0.0)
    return Render(name, {"celesta": tr}, room="space", wet=0.3, notes=f"celesta {PING_NOTES[k]:.2f} Hz, space 0.3")


def build_page() -> Render:
    """`page` (0.8 s): a page turning, noise 1 to 8 kHz under a 25 Hz flutter and a swelling
    envelope (up to 0.55 s, then down by 0.78 s)."""
    name = "page"
    seconds = spec(name).seconds
    n = samples(seconds)
    t = t_axis(n)
    gen = rng(name, 1)
    flutter = 0.3 + 0.7 * (0.5 + 0.5 * np.sin(2.0 * np.pi * 25.0 * t + gen.uniform(0, 2 * np.pi))) ** 2
    x = band_noise(n, 1000.0, 8000.0, rng=gen) * flutter * shape(n, [(0.0, 0.0), (0.55, 1.0), (0.78, 0.0)])
    tr = track(name)
    tr.place(x, 0.0)
    return Render(name, {"page": tr}, room="street", wet=0.2, notes="noise 1-8 kHz, flutter 25 Hz")


def build_pain() -> Render:
    """`pain` (1.5 s): a sine gliding from 3 kHz to 1.2 kHz in 0.3 s with an 80 Hz flutter, a noise
    burst (1 to 8 kHz, τ 40 ms, RMS 0.3), and a dull ache (110 Hz, 220 Hz at 0.25; amplitude 0.7)
    rising from 0.2 s and fading over 1 s."""
    name = "pain"
    seconds = spec(name).seconds
    n = samples(seconds)
    t = t_axis(n)
    f = np.where(t < 0.3, 3000.0 * (1200.0 / 3000.0) ** (t / 0.3), 1200.0)
    shoot = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2.0 * np.pi * 80.0 * t))
    shoot *= shape(n, [(0.0, 0.0), (0.005, 1.0), (0.22, 1.0), (0.4, 0.0)])
    burst = 0.3 * burst_samples(seconds, 1000.0, 8000.0, 0.04, rng(name, 1), attack_s=0.001)
    ache = 0.7 * (np.sin(2.0 * np.pi * 110.0 * t) + 0.25 * np.sin(2.0 * np.pi * 220.0 * t + 0.4))
    ache *= shape(n, [(0.2, 0.0), (0.35, 1.0), (1.35, 0.0)])
    tr = track(name)
    tr.place(shoot + burst + ache, 0.0)
    return Render(name, {"pain": tr}, room="street", wet=0.2, notes="3-1.2 kHz glide, flutter 80 Hz, ache 110 Hz")


def build_point_flare() -> Render:
    """`point_flare` (2.5 s): partials 2 to 5 of 587.333 Hz (amplitudes 2/k) swelling in 0.8 s and
    fading in 1.7 s, with a soft shimmer (noise 6 to 10 kHz, 30 dB under the partials' RMS); dry."""
    name = "point_flare"
    seconds = spec(name).seconds
    n = samples(seconds)
    t = t_axis(n)
    f0 = 17620.0 / 30.0  # the Pointland tone, D5 quantized to bed_point's 30 s loop
    env = shape(n, [(0.0, 0.0), (0.8, 1.0), (seconds, 0.0)])
    x = sum((2.0 / k) * np.sin(2.0 * np.pi * k * f0 * t + 0.5 * k) for k in (2, 3, 4, 5))
    rms = float(np.sqrt(np.mean(x**2)))
    x = (x + rms * 10 ** (-30 / 20) * band_noise(n, 6000.0, 10000.0, rng=rng(name, 1))) * env
    tr = track(name)
    tr.place(x, 0.0)
    return Render(name, {"flare": tr}, room="none", wet=0.0, notes="partials 2-5 of 587.333 Hz, shimmer 6-10 kHz, dry")


BUILDERS = {
    **{f"tap{k}": partial(_build_tap, k) for k in (1, 2, 3, 4)},
    **{f"pulse{k}": partial(_build_pulse, k) for k in PULSE_NOTES},
    **{f"ping{k}": partial(_build_ping, k) for k in PING_NOTES},
}
"""Families: `tap1` … `tap4`, `pulse1` … `pulse3`, `ping1`, `ping2`, `ping4`, `ping6`, `ping8`, `ping16`."""


# ══ the parametric effects (§ 6.3), used by flatland.sfx at scene time ══════════════════════


def peacecry_samples(duration: float, f0: float = 233.083, sway_hz: float = 0.5, *, approach: bool = False,
                     loop: float | None = None, seed: int = 0) -> np.ndarray:
    """One Woman's hum (§ 6.1), mono and raw.

    Vibrato 6 cents at 5.0 Hz ramping in over 1 s; the sway: pitch ±8 cents and loudness ±12 %
    at `sway_hz`; harmonics 1 to 19 with amplitude `k^−0.6 · (1/(1 + ((k f0 − 260)/90)^2)
    + 0.12/(1 + ((k f0 − 2300)/300)^2))` times the nasal notch `1 − 0.85/(1 + ((k f0 − 1000)/250)^2)`;
    breath noise 200 Hz to 3 kHz at 0.004. `approach` adds a 12 dB rise and a low-pass opening
    from 600 Hz to 3 kHz over the length. With `loop` (seconds), f0 and the modulations are
    quantized so the hum is periodic (the vibrato is then at full depth from the start; give
    `duration` equal to `loop` for exactly one period).
    """
    from flatland.synth.dsp import exact_period
    from flatland.synth.instruments import harmonic_sum

    n = samples(duration)
    t = t_axis(n)
    gen = np.random.default_rng(seed)
    vib_rate, sway = 5.0, sway_hz
    if loop is not None:
        f0, vib_rate, sway = quantize(f0, loop), quantize(vib_rate, loop), quantize(sway_hz, loop)
    ramp = 1.0 if loop is not None else np.clip(t / 1.0, 0.0, 1.0)
    swing = np.sin(2.0 * np.pi * sway * t)
    cents = 6.0 * ramp * np.sin(2.0 * np.pi * vib_rate * t) + 8.0 * swing
    freq = f0 * 2.0 ** (cents / 1200.0)
    if loop is not None:  # a whole number of cycles per period, so every harmonic loops
        L = samples(exact_period(loop))
        adv = float(np.sum(freq[:L])) / SR
        freq = freq * (max(1, round(adv)) / adv)
    phase = 2.0 * np.pi * np.concatenate([[0.0], np.cumsum(freq[:-1])]) / SR + gen.uniform(0, 2 * np.pi)
    k = np.arange(1, 20, dtype=np.float64)
    fk = k * f0
    gains = k**-0.6 * (1.0 / (1.0 + ((fk - 260.0) / 90.0) ** 2) + 0.12 / (1.0 + ((fk - 2300.0) / 300.0) ** 2))
    gains *= 1.0 - 0.85 / (1.0 + ((fk - 1000.0) / 250.0) ** 2)
    x = harmonic_sum(phase, gains / np.max(gains), np.float64 if loop is not None else np.float32)
    x *= 0.88 + 0.12 * swing
    x += 0.004 * band_noise(n, 200.0, 3000.0, rng=gen, circular=loop is not None) * np.max(np.abs(x))
    if approach:
        x *= 10.0 ** (12.0 * t / max(duration, 1e-9) / 20.0)
        lo, hi = 600.0, 3000.0

        def opening(tc: np.ndarray, f: np.ndarray) -> np.ndarray:
            fc = lo * (hi / lo) ** np.clip(tc / max(duration, 1e-9), 0.0, 1.0)
            return 1.0 / np.sqrt(1.0 + (f / fc) ** 4)

        x = stft_filter(x, opening, frame=2048, hop=512)
    return x


def section_samples(height: np.ndarray, radius: float = 1.0, seed: int = 5) -> np.ndarray:
    """The Sphere's section (mono, raw): with `r = sqrt(max(0, R² − h²))/R`, three partials
    (1, 2.01, 3.03 times a frequency gliding from 520 Hz at r = 0 to 1040 Hz at r = 1; amplitudes
    1, 0.3, 0.12) weighted `r^1.5`, plus a shimmer of noise 3 to 9 kHz at `0.05 r`."""
    h = np.asarray(height, dtype=np.float64)
    r = np.sqrt(np.clip(radius**2 - h**2, 0.0, None)) / radius
    phase = 2.0 * np.pi * np.cumsum(520.0 + 520.0 * r) / SR
    tone = (np.sin(phase) + 0.3 * np.sin(2.01 * phase) + 0.12 * np.sin(3.03 * phase)) * r**1.5
    shimmer = band_noise(len(h), 3000.0, 9000.0, rng=np.random.default_rng(seed)) * 0.05 * r
    return tone + shimmer


def glide_motion(x: np.ndarray, *, away: bool = True) -> np.ndarray:
    """The `glide` file moving: receding (`away`) it pans from the center to +0.6, falls 8 dB,
    and loses its highs (a low-pass closing from 6 kHz to 900 Hz); approaching, the reverse."""
    X = np.stack([x, x], axis=1) if x.ndim == 1 else np.asarray(x, dtype=np.float64)
    n = len(X)
    a = np.linspace(0.0, 1.0, n) if away else np.linspace(1.0, 0.0, n)
    pan = 0.6 * a
    gain = 10.0 ** (-8.0 * a / 20.0)
    out = X * gain[:, None]
    out[:, 0] *= np.minimum(1.0, 1.0 - pan)
    out[:, 1] *= np.minimum(1.0, 1.0 + pan)
    seconds = n / SR

    def closing(tc: np.ndarray, f: np.ndarray) -> np.ndarray:
        u = np.clip(tc / max(seconds, 1e-9), 0.0, 1.0)
        u = u if away else 1.0 - u
        fc = 6000.0 * (900.0 / 6000.0) ** u
        return 1.0 / np.sqrt(1.0 + (f / fc) ** 4)

    return stft_filter(out, closing, frame=1024, hop=256)
