"""Music cue builders B: color, Lineland, the Stranger, Spaceland, Pointland, the Council, the
prison, and the end (docs/sound.md § 4.4 to § 4.9).

The 29 cues that `score.OWNER` gives to this module, one module-level `build_<name>() -> Render`
each (`score.builders()` finds them by name; nothing else is registered):

- color (§ 4.4): `bed_color`, `bed_sedition`, `review`, `drain`, `bed_gray`, and the composed
  stings `st_color`, `st_hue`, `st_death`;
- Lineland (§ 4.5): `bed_line` (the engine's finished example), `chorus`, `courtship`, and the
  composed sting `st_dream`;
- the Stranger (§ 4.6): `bed_presence`, `st_higher`, and the composed sting `st_millennium`;
- Spaceland (§ 4.7): `bed_space`, `swirl`, `newworld`, `st_paradise`, `bed_rise`, `bed_rise2`,
  `fall`;
- Pointland (§ 4.8): `bed_point`;
- the end (§ 4.9): `bed_council`, `st_sentence`, `bed_prison`, `bed_cloud`, `st_lost`, `finale`.

The section cards and `part_two` are `cues_a`'s. Kind, length, level, depth, and hit come from
`flatland.music.CUES` (`score.spec`). The notes of § 4 are typed exactly as the plan gives them
and parsed with `notation.parse`, which checks every bar. Levels in § 4 are dB re the cue's main
voice (`_db`); where § 4 gives no level, attack, or room for a part, the value chosen is written
next to it. Builders return dry stems; `score.process` adds the rooms, compresses, normalizes,
limits, and checks (sound.md § 5.7, § 5.8, § 9).

Decisions where the plan is silent or ambiguous (also noted at the code):

- "N ms decay" of a noise drum (snare, ticks) is read as the time constant of `exp(−t/τ)`, as the
  effects table writes τ.
- `bed_sedition`'s bass "0 dB re drums" is read as 0 dB, the reference of the drums' −6, −12, and
  −18 dB; its melody, for which § 4.4 gives no level, is at 0 dB, the music box being the main
  voice of every bed (measured: bass 10 LU and drums 20 LU under the melody).
- The celesta counter of `bed_sedition` plays on eighth positions 2 and 5 counted from 1 (the
  first triad hit after each rest).
- `review`'s "drums doubled" (bars 21 to 28): a second thump on the second dotted quarter, a
  second snare on the last eighth, rim ticks on the third and sixth eighths.
- `review`'s cadence is harmonized D (bar 29), G (bar 30, plagal), D (bar 31).
- `drain` "processes the color cue": the source stems are heard in their own room (parlor, wet
  0.2, as `bed_sedition`) before the tape slows, so the room slows with the tape; the drone that
  enters at 20 s is `bed_gray`'s own drone at the loop position where `bed_gray` will start
  (the scene starts it 4 s before the end, `then="bed_gray"`), so the hand-over is coherent.
- The pure choir of `chorus` and `courtship` (§ 4.5: "No vibrato: exact harmony does not beat")
  is `_just_voice`: the engine's `choir` always adds ±4-cent drift and ±6-cent detune, which beat.
- `fall`'s Gaussian is tapered to exactly zero beyond ±5 octaves (where it is already −108 dB),
  so that no component crosses the Nyquist frequency and the loop is exactly periodic.
- Pads that § 4 leaves unfiltered get a static low-pass (bright cues 2.2 to 3.5 kHz, dark ones 1
  to 1.4 kHz): the engine's saws reach 9 kHz and would be buzzy.
- `bed_space`'s levels (§ 4.7: pads 0 dB, choir −6 dB, harp −8 dB, celesta −4 dB) are read as the
  levels of the layers: the voices of a chord share their layer's level (each at
  `−10 log10(N)` dB for N voices). Read per voice, the nine pad voices put the rising harp
  arpeggio 21 LU and the melody 14 LU under the pads (measured): the arpeggios of § 1.1 would be
  inaudible. `newworld` and `st_paradise` (no levels in § 4.7) follow the same balance.
- `drain`: what remains after the thirds, the drums, and the melody leave is brought up by a
  fader ride to a smooth descent, 6 dB from 4 to 14 s (the prototype measured 6 dB at 18 to 22 s);
  without it the slowed texture fell 15 dB and vanished under the narration.
- The prison line (`bed_prison`, the first note of `finale`) is the "mellow" pluck of § 5.2 with
  a 12 ms cosine onset and excitation seeds of low crest factor: with the first seeds tried the
  pipeline's limiter had to take 4.5 dB off the attacks of the film's most exposed solo line.
- The filters on this module's stems run with an STFT hop of 2048 samples (half the frame)
  instead of 1024: they breathe over 24 to 39 s or stand still, so the result cannot be told
  apart, at half the cost. The drain's closing low-pass keeps the hop of 1024.

Every random stream is seeded (`flatland.synth.rng(name, k)` or fixed integer seeds); repeated
identical notes reuse cached arrays (the engine caches plucks, music boxes, celestas, bells, and
choirs; `_pad` caches pads, which the engine does not). Passages that repeat exactly (the
rhythm section of `bed_sedition`, the two halves of `bed_space`) are rendered once and placed
again.
"""

from __future__ import annotations

import math
from functools import lru_cache, partial

import numpy as np

from flatland.synth import SR, Render, rng
from flatland.synth import dynamics as dyn
from flatland.synth.dsp import (GainFn, Track, adsr, attack, band_noise, breathing_lowpass, butterworth,
                                ensure_period, exact_period, fade, samples, stft_filter, sweep_lowpass, t_axis)
from flatland.synth.instruments import (bell, celesta, choir, cycle_phase, drone, formant_gains, glide,
                                        harmonic_sum, music_box, pad, pluck, preset, shepard)
from flatland.synth.notation import Event, hz, midi, parse, tied
from flatland.synth.notation import name as notation_name
from flatland.synth.reverb import ROOMS, reverb
from flatland.synth.score import spec, track

# ── shared helpers ──────────────────────────────────────────────────────────────────────────

HOP = 2048
"""The STFT hop of the filters on this module's stems (half the 4096 frame; see the docstring)."""


def _db(db: float) -> float:
    """A level in dB as a linear gain."""
    return 10.0 ** (db / 20.0)


def _filter(tr: Track, gain_fn: GainFn) -> Track:
    """`tr.filter(gain_fn)` with the module's hop; returns the track."""
    tr.filter(gain_fn, frame=4096, hop=HOP)
    return tr


MELLOW_ONSET = 0.012
"""The cosine onset of the prison's plucks, seconds: a soft fingertip (§ 4.9 gives none)."""
MELLOW_SEEDS = {"G3": 96, "A3": 87, "Bb3": 86, "C4": 92, "D4": 94, "E4": 92, "F4": 87}
"""The excitation seed of lowest crest factor per pitch among seeds 80 to 99, with the onset
(true peak minus the loudest momentary loudness of the note). Measured on `bed_prison` at
−20 LUFS before the limiter: +3.4 dBTP with seeds 80 to 82 and no onset, −0.7 dBTP with these
(the pipeline's limiter then takes 0.4 dB off a few onsets in one pass instead of 4.5 dB in
six)."""


def _mellow(m: int, dur: float, seed: int) -> np.ndarray:
    """The prison's plucked string, the "mellow" preset of § 5.2 (brightness 0.3, pluck position
    0.2, t60 3.5 s) with a `MELLOW_ONSET` cosine onset: a finger, not a plectrum. Peak 1."""
    x = np.array(pluck(hz(m), dur, t60=3.5, bright=0.3, pos=0.2, seed=seed))
    k = samples(MELLOW_ONSET)
    x[:k] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k)
    return x / np.max(np.abs(x))


def _events(text: str, meter: str | float | None) -> list[Event]:
    """The notes of a score string of § 4, every bar checked against the meter, ties resolved."""
    return tied(parse(text, meter))


def _lowpass(fc: float, order: int = 2) -> GainFn:
    """A static low-pass as a `Track.filter` response, `1/sqrt(1 + (f/fc)^(2·order))`."""

    def gain(t: np.ndarray, f: np.ndarray) -> np.ndarray:
        return butterworth(f / fc, order)

    return gain


def _ramp(t: np.ndarray, t0: float, t1: float) -> np.ndarray:
    """0 before `t0`, a cosine rise to 1 at `t1`, 1 after."""
    u = np.clip((np.asarray(t) - t0) / max(t1 - t0, 1e-9), 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * u)


def _shaped(x: np.ndarray, env: np.ndarray, at: float) -> np.ndarray:
    """A note placed at `at` seconds multiplied by an envelope given on the cue's time axis."""
    i = samples(at)
    seg = env[i : i + len(x)]
    if len(seg) < len(x):
        seg = np.concatenate([seg, np.full(len(x) - len(seg), env[-1] if len(env) else 0.0)])
    return x * seg


def _loop_sine(freq: float, period: float, n: int, phase: float = 0.0) -> np.ndarray:
    """A sine with a whole number of cycles in a loop of `period` seconds, exactly periodic
    (integer phase arithmetic), n samples long (n may exceed the period)."""
    L = samples(period)
    return np.sin(cycle_phase(max(1, round(freq * L / SR)), L, n) + phase)


def _loop_lfo(period: float, every: float, n: int, phase: float = 0.0) -> np.ndarray:
    """`sin(2π t/P + phase)` with P the divisor of the loop's period nearest to `every` seconds."""
    L = samples(period)
    return np.sin(cycle_phase(max(1, round(L / SR / every)), L, n) + phase)


def _loop_phase(freq: np.ndarray, L: int, phase0: float = 0.0) -> np.ndarray:
    """The phase in cycles (mod 1) of a frequency curve that is periodic in L samples, scaled so
    that one period advances a whole number of cycles (then every harmonic `sin(2π k φ)` loops),
    extended periodically to `len(freq)` samples."""
    advance = float(np.sum(freq[:L])) / SR
    scale = max(1, round(advance)) / advance
    cycles = (np.concatenate([[0.0], np.cumsum(freq[: L - 1] * scale)]) / SR + phase0) % 1.0
    return cycles[np.arange(len(freq)) % L]


def _short_loudness(x: np.ndarray, window: float = 3.0, hop: float = 0.25) -> tuple[np.ndarray, np.ndarray]:
    """K-weighted loudness of x in windows of `window` seconds every `hop` (LUFS, BS.1770 block
    loudness without gating) and the windows' center times."""
    p = np.sum(dyn.kweight(x) ** 2, axis=1)
    w, h = samples(window), samples(hop)
    cs = np.concatenate([[0.0], np.cumsum(p)])
    starts = np.arange(0, max(1, len(p) - w + 1), h)
    level = -0.691 + 10.0 * np.log10((cs[starts + w] - cs[starts]) / w + 1e-20)
    return level, (starts + w / 2.0) / SR


def _spread(j: int, count: int, width: float = 0.6) -> float:
    """The pan of the j-th of `count` chord notes from the bottom: alternating sides, widening
    upward, the bass near the center."""
    if count <= 1:
        return 0.0
    return (-1.0) ** (j + 1) * (0.12 + (width - 0.12) * j / (count - 1))


@lru_cache(maxsize=128)
def _pad(f0: float, dur: float, attack_s: float, release: float, seed: int) -> np.ndarray:
    """`instruments.pad` cached per process (the engine caches plucks and choirs, not pads); at
    most 128 notes (a long pad note is several megabytes)."""
    x = pad(f0, dur, attack=attack_s, release=release, seed=seed)
    x.flags.writeable = False
    return x


def _mbox(m: int, seed: int = 0) -> np.ndarray:
    """A music-box note of MIDI pitch m, left to ring its natural length (1.5 × its t60), so
    that the cache holds one array per pitch and seed."""
    f = hz(m)
    t60 = 2.8 * (587.33 / f) ** 0.3
    return music_box(f, 1.5 * t60 + 0.05, seed=seed)


def _cel(m: int, seed: int = 0) -> np.ndarray:
    """A celesta note of MIDI pitch m at its natural length (1.5 × its t60)."""
    f = hz(m)
    t60 = 2.2 * (587.33 / f) ** 0.3
    return celesta(f, 1.5 * t60 + 0.05, seed=seed)


@lru_cache(maxsize=8)
def _thump(variant: int) -> np.ndarray:
    """The drum's thump (the `bed_iso` recipe of § 4.3): a pluck at 55 Hz, brightness 0.05, t60
    0.18 s, plus a 2 ms noise click (at 0.25, a value § 4.3 leaves open). Peak 1."""
    x = np.array(pluck(55.0, 0.35, t60=0.18, bright=0.05, seed=900 + variant))
    k = samples(0.002)
    click = np.random.default_rng(910 + variant).standard_normal(k) * np.hanning(k)
    x[:k] += 0.25 * click / (np.max(np.abs(click)) + 1e-20)
    x /= np.max(np.abs(x))
    x.flags.writeable = False
    return x


@lru_cache(maxsize=32)
def _snare(variant: int, lo: float, hi: float, tau: float) -> np.ndarray:
    """A noise drum: band-limited noise `lo` to `hi` Hz under `exp(−t/τ)` ("N ms decay" read as
    the time constant), 1 ms attack, 3 ms end fade. Peak 1."""
    n = samples(min(8.0 * tau, 0.6))
    x = band_noise(n, lo, hi, rng=np.random.default_rng(920 + variant)) * np.exp(-t_axis(n) / tau)
    attack(x, 0.001)
    x = fade(x, 0.0, 0.003)
    x /= np.max(np.abs(x))
    x.flags.writeable = False
    return x


def _rim(variant: int) -> np.ndarray:
    """The rim tick: a muted pluck on E6, t60 0.05 s (brightness 0.2, the muted preset)."""
    return pluck(hz("E6"), 0.1, t60=0.05, bright=0.2, seed=930 + variant)


@lru_cache(maxsize=64)
def _just_voice(f0: float, hold: float, vowel: str, attack_s: float, release: float, voices: int,
                seed: int) -> np.ndarray:
    """A choir part without vibrato, drift, or detune, for exact harmony (§ 4.5): `voices` voices
    at exactly f0 with their own start phases, formants of the vowel (`formant_gains`), an
    ADSR with cosine segments (attack, decay 0.3 s to 0.95, release from `hold`). Peak 1.

    The engine's `choir` always adds a drift of ±4 cents and a static detune of ±6 cents per
    voice, so its chords beat; the Four in One must not.
    """
    n = samples(hold + release)
    g = np.random.default_rng(seed)
    gains = formant_gains(f0, vowel)
    phase = 2.0 * np.pi * f0 * t_axis(n)
    out = np.zeros(n)
    for _ in range(voices):
        out += harmonic_sum(phase + g.uniform(0.0, 2.0 * np.pi), gains, np.float32)
    out *= adsr(n, attack_s, 0.3, 0.95, release, hold)
    out /= np.max(np.abs(out)) + 1e-20
    out.flags.writeable = False
    return out


def _chirp(f_lo: float, f_hi: float, seconds: float, trill: float) -> np.ndarray:
    """A Linelander's chirp (§ 6.3): a sine gliding upward, `f_lo + (f_hi − f_lo)(t/T)^0.7`,
    under a trill (amplitude modulation at `trill` Hz) and a `sin^1.5` envelope."""
    t = t_axis(samples(seconds))
    f = f_lo + (f_hi - f_lo) * (t / seconds) ** 0.7
    phase = 2.0 * np.pi * np.cumsum(f) / SR
    trill_am = 0.5 + 0.5 * np.sin(2.0 * np.pi * trill * t - np.pi / 2.0)
    return np.sin(np.pi * t / seconds) ** 1.5 * trill_am * np.sin(phase)


# ── the finished example: the Lineland bed (§ 4.5) ──────────────────────────────────────────

LINE_CHANT = (
    # bars 1 to 8 and 9 to 16
    "A3:e A3:e A3:q | A3:h | A3:e A3:e A3:e A3:e | A3:h | A3:q A3:q | A3:h | A3:q Bb3:q | A3:h",
    "A3:e A3:e A3:q | A3:h | A3:e A3:e A3:e A3:e | A3:h | A3:q A3:q | A3:h | A3:q Bb3:q | A3:h",
    # bars 17 to 24: the single held note
    "r:h | r:h | r:h | r:h | A3:h~ | A3:h | r:h | r:h",
    # bars 25 to 32
    "A3:e A3:e A3:q | A3:h | A3:e A3:e A3:e A3:e | A3:h | A3:q A3:q | A3:h | A3:q G3:q | A3:h",
)
CHANT_VOWELS = ("a", "o", "u", "o")


def build_bed_line() -> Render:
    """Lineland: one chanted note over its own drone (2/4, ♩ = 72, 32 bars, 53.333 s).

    Drone D2 and A2, organ-like (§ 5.2), the A2's copy detuned upward so it beats at 0.4 Hz,
    brightness swelling twice a loop (26.667 s), 0 dB; the chant on A3, choir with vowels
    rotating a-o-u-o note by note, 3 voices, vibrato 6 cents, attack 0.05 s, release 0.25 s,
    −6 dB; room "line" (RT60 4.0 s, dark), wet 0.45.
    """
    name = "bed_line"
    period = spec(name).seconds
    bpm = 72.0
    spb = 60.0 / bpm
    swell = exact_period(period) / 2.0

    drones = track(name)
    drones.steady(lambda n: drone(hz("D2"), n / 48000, 0.0, swell, seed=11, loop=period), pan=-0.1, gain=1.0)
    drones.steady(lambda n: drone(hz("A2"), n / 48000, 0.4, swell, seed=12, loop=period), pan=0.1, gain=1.0)

    chant = track(name)
    note = 0
    for phrase, text in enumerate(LINE_CHANT):
        for k, ev in enumerate(tied(parse(text, "2/4"))):
            vowel = CHANT_VOWELS[note % len(CHANT_VOWELS)]
            x = choir(hz(ev.pitches[0]), ev.length * spb, vowel, voices=3, attack=0.05, release=0.25,
                      vib_cents=6.0, seed=1000 + 8 * (phrase == 3) + k % 8)
            chant.place(x, phrase * 8 * 2 * spb + ev.start * spb, pan=0.0, gain=10 ** (-6 / 20))
            note += 1
    return Render(name, {"drone": drones, "chant": chant}, room="line", wet=0.45, onset_at_zero=True,
                  notes="drone D2 + A2 (beat 0.4 Hz), chant on A3 a-o-u-o, room line 0.45")


# ── § 4.4 color: the dawn ───────────────────────────────────────────────────────────────────

COLOR_TRIADS = ("D4 F#4 A4", "E4 G#4 B4", "D4 F#4 B4", "C#4 E4 A4",
                "D4 F#4 A4", "E4 G#4 B4", "D4 G4 B4", "C#4 E4 A4")
"""The pad's close triads, 4 bars each (the `[E4 G#4 B4]` groups over a D bass: the Lydian II)."""
COLOR_BASS = ("D2", "D2", "B1", "A1", "D2", "D2", "G1", "A1")
"""The bass pluck on beat 1 of every bar, by group of 4 bars."""
COLOR_MELODY = ("A4:q D5:q E5:q | F#5:h E5:e D5:e | C#5:q A4:q B4:q | A4:h. | "
                "A4:q D5:q E5:q | F#5:h G#5:e A5:e | G#5:q E5:q C#5:q | D5:h.")
"""The theme in Lydian major on the music box: bars 1 to 8, and an octave higher in 17 to 24."""


def build_bed_color() -> Render:
    """Color discovered (D Lydian, 3/4, ♩ = 80, 32 bars, 72 s): three held voices for the first
    time, bright plucks, the theme in Lydian major (§ 4.4).

    Pad, close triads, 4 bars each (attack 2 s, release 2.5 s: values § 4.4 leaves open), a
    low-pass breathing 1.2 to 3.5 kHz with a 36 s period, −14 dB; bass pluck on beat 1 of every
    bar (brightness 0.7, t60 2.5 s), −8 dB; music box melody in bars 1 to 8 and an octave higher
    in 17 to 24, 0 dB, pan +0.25; in bars 9 to 16 and 25 to 32 a bright plucked arpeggio of the
    bar's triad in eighths, up and down (brightness 0.8, t60 0.6 s), −10 dB, pans ±0.4. Room
    parlor, wet 0.25.
    """
    name = "bed_color"
    period = spec(name).seconds
    spb = 60.0 / 80.0
    bar = 3 * spb
    group = 4 * bar

    pads = track(name)
    _filter(pads, breathing_lowpass(1200.0, 3500.0, ensure_period(period, 36.0)))
    for g, triad in enumerate(COLOR_TRIADS):
        for j, nm in enumerate(triad.split()):
            pads.place(_pad(hz(nm), group, 2.0, 2.5, 500 + midi(nm)), g * group, pan=(-0.3, 0.0, 0.3)[j],
                       gain=_db(-14))

    bass = track(name)
    for b in range(32):
        bass.place(pluck(hz(COLOR_BASS[b // 4]), 3.0, t60=2.5, bright=0.7, seed=600 + b % 2), b * bar, pan=-0.1,
                   gain=_db(-8))

    melody = track(name)
    human = rng(name, 1)
    for octave, first_bar in ((0, 0), (12, 16)):
        for i, ev in enumerate(_events(COLOR_MELODY, "3/4")):
            m = ev.pitches[0] + octave
            jitter = 0.0 if (i == 0 and first_bar == 0) else human.uniform(-0.006, 0.006)
            melody.place(_mbox(m, seed=m % 3), first_bar * bar + ev.start * spb + jitter, pan=0.25,
                         gain=human.uniform(0.9, 1.1))

    arp = track(name)
    pans = (-0.4, -0.15, 0.15, 0.4, 0.15, -0.15)
    for b in (*range(8, 16), *range(24, 32)):
        lo, mid, hi = (midi(nm) for nm in COLOR_TRIADS[b // 4].split())
        for k, m in enumerate((lo, mid, hi, lo + 12, hi, mid)):
            arp.place(pluck(hz(m), 0.9, t60=0.6, bright=0.8, seed=700 + k % 2), b * bar + k * spb / 2, pan=pans[k],
                      gain=_db(-10))

    return Render(name, {"pads": pads, "bass": bass, "melody": melody, "arp": arp}, room="parlor", wet=0.25,
                  onset_at_zero=True,
                  notes="Lydian triad pads (LP 1.2-3.5 kHz, 36 s), bass on beat 1, theme in Lydian on the music "
                        "box (bars 1-8, 17-24 up an octave), bright arpeggios (bars 9-16, 25-32), parlor 0.25")


# ── § 4.4 color: the Sedition (shared by bed_sedition, review, and drain) ───────────────────

SEDITION_CHORDS = tuple("D D C C G G A A D D C C G/B G/B A A".split())
"""One chord a bar, the 16-bar cycle of `bed_sedition`."""
SEDITION_BASS = {"D": ("D2", "A1"), "C": ("C2", "G1"), "G": ("G1", "D2"), "G/B": ("B1", "D2"), "A": ("A1", "E2")}
"""Root then fifth, in dotted quarters."""
SEDITION_TRIADS = {"D": ("D4", "F#4", "A4"), "C": ("C4", "E4", "G4"), "G": ("B3", "D4", "G4"),
                   "G/B": ("B3", "D4", "G4"), "A": ("C#4", "E4", "A4")}
"""The plucked triads, close voicing."""
SEDITION_THIRDS = {"D": "F#4", "C": "E4", "G": "B3", "G/B": "B3", "A": "C#4"}
"""The third of each triad: its own stem (`drain` takes the color out of the harmony)."""
MELODY_A = ("A4:e D5:e E5:e F#5:q E5:e | D5:q. A4:q. | G4:e C5:e D5:e E5:q D5:e | C5:q. G4:q. | "
            "B4:e D5:e E5:e F#5:e G5:e A5:e | B5:q A5:e G5:q F#5:e | E5:e C#5:e A4:e E5:q C#5:e | A4:q. r:q.")
MELODY_B = ("A5:e F#5:e D5:e A4:q D5:e | F#5:q. E5:q. | E5:e C5:e G4:e E5:q C5:e | D5:q. C5:q. | "
            "B4:e D5:e G5:e B5:q A5:e | G5:q. F#5:q. | E5:e A5:e G5:e E5:q C#5:e | D5:q. r:q.")
SED_BPM = 150.0
"""♩. = 100 is ♩ = 150: a 6/8 bar (3 quarter beats) lasts 1.2 s, an eighth 0.2 s."""
SED_BAR = 1.2
SED_EIGHTH = 0.2


def _sed_chords(first: int, count: int) -> list[str]:
    """The chords of `count` bars of `bed_sedition` from bar `first` (0-based, the 16-bar cycle)."""
    return [SEDITION_CHORDS[(first + k) % 16] for k in range(count)]


def _sed_bass(tr: Track, chords: list[str], at: float, *, gain: float = 1.0) -> None:
    """The bass: per bar the root, then the fifth on the second dotted quarter (plucks,
    brightness 0.5, t60 0.6 s; 0 dB re the drums)."""
    for k, ch in enumerate(chords):
        root, fifth = SEDITION_BASS[ch]
        t = at + k * SED_BAR
        tr.place(pluck(hz(root), 0.8, t60=0.6, bright=0.5, seed=800 + k % 2), t, pan=-0.05, gain=gain)
        tr.place(pluck(hz(fifth), 0.8, t60=0.6, bright=0.5, seed=802 + k % 2), t + 3 * SED_EIGHTH, pan=-0.05,
                 gain=gain)


def _sed_triads(outer: Track, thirds: Track, chords: list[str], at: float, *, gain: float = _db(-10.0)) -> None:
    """The triads: bright plucks (brightness 0.8, t60 0.4 s) in the rhythm `r:e T:e T:e r:e T:e T:e`,
    −10 dB; the thirds go to their own stem (pass the same track twice for full triads)."""
    for k, ch in enumerate(chords):
        notes, third = SEDITION_TRIADS[ch], SEDITION_THIRDS[ch]
        for p in (1, 2, 4, 5):
            t = at + k * SED_BAR + p * SED_EIGHTH
            for j, nm in enumerate(notes):
                x = pluck(hz(nm), 0.6, t60=0.4, bright=0.8, seed=810 + (p + j) % 3)
                (thirds if nm == third else outer).place(x, t, pan=(-0.3, 0.05, 0.3)[j], gain=gain)


def _sed_drums(tr: Track, bars: int, at: float, *, doubled: bool = False, until: float = math.inf) -> None:
    """The drums, per bar: a thump on beat 1, a snare (noise 1.5 to 6 kHz, τ 70 ms) on the second
    dotted quarter, a rim tick on the last eighth; −6, −12, −18 dB. `doubled` (review, bars 21 to
    28) adds a thump on the second dotted quarter, a snare on the last eighth, and a rim tick on
    the third eighth. Hits at or after `until` seconds are left out."""
    hits = [(0, "thump", -6.0), (3, "snare", -12.0), (5, "rim", -18.0)]
    if doubled:
        hits += [(3, "thump", -8.0), (5, "snare", -15.0), (2, "rim", -18.0)]
    for k in range(bars):
        for p, kind, db in hits:
            t = at + k * SED_BAR + p * SED_EIGHTH
            if t >= until:
                continue
            if kind == "thump":
                tr.place(_thump(k % 2), t, pan=0.0, gain=_db(db))
            elif kind == "snare":
                tr.place(_snare(k % 3, 1500.0, 6000.0, 0.07), t, pan=0.1, gain=_db(db))
            else:
                tr.place(_rim(k % 2), t, pan=0.25, gain=_db(db))


def _sed_melody(tr: Track, text: str, at: float, *, octave: int = 0, gain: float = 1.0, play=None,
                pan: float = 0.25, human: np.random.Generator | None = None) -> None:
    """A melody of § 4.4 in 6/8 (every note of a chord token), on the music box unless `play`
    names another instrument (`_cel`); onsets humanized by ±5 ms if `human` is given (the first
    note exact)."""
    play = play or _mbox
    for i, ev in enumerate(_events(text, "6/8")):
        jitter = 0.0 if human is None or i == 0 else human.uniform(-0.005, 0.005)
        for m in ev.pitches:
            m += octave
            tr.place(play(m, seed=m % 3), at + ev.start * 60.0 / SED_BPM + jitter, pan=pan, gain=gain)


def _sed_counter(tr: Track, chords: list[str], at: float, *, gain: float = _db(-12.0)) -> None:
    """The celesta counter: the chord's third in octave 5 on eighth positions 2 and 5 (counted
    from 1: the first triad hit after each rest), −12 dB."""
    for k, ch in enumerate(chords):
        m = midi(SEDITION_THIRDS[ch]) % 12 + 72
        for p in (1, 4):
            tr.place(_cel(m, seed=p), at + k * SED_BAR + p * SED_EIGHTH, pan=0.35, gain=gain)


def build_bed_sedition() -> Render:
    """The agitation (D Mixolydian, 6/8, ♩. = 100, 48 bars, 57.6 s): bright and rhythmic (§ 4.4).

    The 16-bar cycle `D D C C G G A A | D D C C G/B G/B A A` three times. Bass root and fifth
    (0 dB), plucked triads (−10 dB, the thirds on their own stem), drums (thump −6, snare −12,
    rim −18 dB). Melody A (bars 1 to 8) and B (9 to 16) on the music box (0 dB, the level § 4.4
    leaves open: the music box is the main voice in every bed); bars 17 to 32 a celesta counter
    on the thirds (−12 dB); bars 33 to 48 A and B an octave higher, doubled at the written octave
    by the celesta (−6 dB). Room parlor, wet 0.2.
    """
    name = "bed_sedition"
    bass, outer, thirds, drums, melody, cel = (track(name) for _ in range(6))
    chords = _sed_chords(0, 48)
    # the rhythm section repeats exactly every 16 bars: one cycle, with its tails, placed 3 times
    cycle = 16 * SED_BAR
    parts = [Track(cycle + 1.5, tail=0.5) for _ in range(4)]
    _sed_bass(parts[0], chords[:16], 0.0)
    _sed_triads(parts[1], parts[2], chords[:16], 0.0)
    _sed_drums(parts[3], 16, 0.0)
    for part, stem in zip(parts, (bass, outer, thirds, drums)):
        y = part.finish()
        for k in range(3):
            stem.place(y, k * cycle)
    human = rng(name, 1)
    _sed_melody(melody, MELODY_A, 0.0, human=human)
    _sed_melody(melody, MELODY_B, 8 * SED_BAR, human=human)
    _sed_counter(thirds, chords[16:32], 16 * SED_BAR)
    _sed_melody(melody, MELODY_A, 32 * SED_BAR, octave=12, human=human)
    _sed_melody(melody, MELODY_B, 40 * SED_BAR, octave=12, human=human)
    _sed_melody(cel, MELODY_A, 32 * SED_BAR, gain=_db(-6), play=_cel, pan=0.1)
    _sed_melody(cel, MELODY_B, 40 * SED_BAR, gain=_db(-6), play=_cel, pan=0.1)
    stems = {"bass": bass, "triads": outer, "thirds": thirds, "drums": drums, "melody": melody, "celesta": cel}
    return Render(name, stems, room="parlor", wet=0.2, onset_at_zero=True,
                  notes="D D C C G G A A | D D C C G/B G/B A A x3; bass, triads (thirds stem), drums; melody A, B; "
                        "celesta counter bars 17-32; A, B up an octave with celesta bars 33-48; parlor 0.2")


def build_review() -> Render:
    """The military review of § 8 (feature, 40 s; 6/8, ♩. = 100, a bar is 1.2 s).

    Bars 1 to 4: a crescendo of snare ticks in sixteenths (noise 2 to 7 kHz, τ 25 ms; −32 to
    −12 dB) over a pedal D2 pluck every bar. Bars 5 to 20: melody A then B on the music box
    doubled an octave higher by the celesta (−6 dB), full triads, bass, and drums. Bar 13, beat 1
    (the Isosceles face about): a music-box glissando D4 to D7 on the D major scale (22 notes in
    0.6 s) and a bright triad bloom `[D4 F#4 A4 D5]`. Bars 21 to 28: melody A an octave higher
    (the celesta at the written octave), drums doubled. Bars 29 to 32, the cadence
    `D5:q. A4:q. | D5:q. r:q. | [D4 F#4 A4 D5]:q. r:q. | r:q. r:q.` over D, G, D with the low
    bell D2 on the final chord (damped by 40 s). Room parlor, wet 0.2.
    """
    name = "review"
    drums, bass, triads, melody, cel, gliss, bloom, bells = (track(name) for _ in range(8))
    _filter(bloom, _lowpass(3500.0))
    human = rng(name, 1)

    # bars 1-4: the ticks swell over a pedal D2
    for k in range(48):
        drums.place(_snare(k % 4, 2000.0, 7000.0, 0.025), k * 0.1, pan=0.1, gain=_db(-32.0 + 20.0 * k / 47))
    for k in range(4):
        bass.place(pluck(hz("D2"), 1.6, t60=1.2, bright=0.5, seed=820), k * SED_BAR, pan=-0.05)

    # bars 5-20: melody A then B, celesta an octave higher, full triads, bass, drums
    t5 = 4 * SED_BAR
    chords = _sed_chords(0, 16)
    _sed_bass(bass, chords, t5)
    _sed_triads(triads, triads, chords, t5)
    _sed_drums(drums, 16, t5)
    _sed_melody(melody, MELODY_A, t5, human=human)
    _sed_melody(melody, MELODY_B, t5 + 8 * SED_BAR, human=human)
    _sed_melody(cel, MELODY_A, t5, octave=12, gain=_db(-6), play=_cel, pan=0.1)
    _sed_melody(cel, MELODY_B, t5 + 8 * SED_BAR, octave=12, gain=_db(-6), play=_cel, pan=0.1)

    # bar 13, beat 1: the color ripple
    t13 = 12 * SED_BAR
    scale = [midi("D4") + 12 * o + s for o in range(3) for s in (0, 2, 4, 5, 7, 9, 11)] + [midi("D7")]
    for k, m in enumerate(scale):
        gliss.place(_mbox(m, seed=k % 3), t13 + k * 0.6 / len(scale), pan=-0.4 + 0.8 * k / (len(scale) - 1),
                    gain=_db(-8))
    for j, nm in enumerate(("D4", "F#4", "A4", "D5")):
        bloom.place(_pad(hz(nm), 1.4, 0.3, 1.8, 830 + j), t13, pan=(-0.4, -0.15, 0.15, 0.4)[j], gain=_db(-12))
        gliss.place(pluck(hz(nm), 1.6, t60=1.2, bright=0.85, seed=840 + j), t13 + 0.01 * j,
                    pan=(-0.4, -0.15, 0.15, 0.4)[j], gain=_db(-10))

    # bars 21-28: melody A an octave higher, drums doubled
    t21 = 20 * SED_BAR
    chords = _sed_chords(0, 8)
    _sed_bass(bass, chords, t21)
    _sed_triads(triads, triads, chords, t21)
    _sed_drums(drums, 8, t21, doubled=True)
    _sed_melody(melody, MELODY_A, t21, octave=12, human=human)
    _sed_melody(cel, MELODY_A, t21, gain=_db(-6), play=_cel, pan=0.1)

    # bars 29-32: the cadence (the Circle lays down baton and crown)
    t29 = 28 * SED_BAR
    _sed_bass(bass, ["D", "G"], t29)
    _sed_triads(triads, triads, ["D", "G"], t29)
    _sed_drums(drums, 1, t29)
    drums.place(_thump(0), t29 + SED_BAR, gain=_db(-6))
    for k in range(6):  # a short roll into the last chord
        drums.place(_snare(k % 4, 2000.0, 7000.0, 0.025), t29 + SED_BAR + 0.6 + 0.1 * k, pan=0.1,
                    gain=_db(-24.0 + 2.4 * k))
    cadence = "D5:q. A4:q. | D5:q. r:q. | [D4 F#4 A4 D5]:q. r:q. | r:q. r:q."
    _sed_melody(melody, cadence, t29)
    _sed_melody(cel, cadence, t29, octave=12, gain=_db(-6), play=_cel, pan=0.1)
    t31 = 30 * SED_BAR
    drums.place(_thump(1), t31, gain=_db(-6))
    bass.place(pluck(hz("D2"), 3.9, t60=3.0, bright=0.5, seed=821), t31, pan=-0.05)
    for j, nm in enumerate(("D4", "F#4", "A4", "D5")):
        triads.place(pluck(hz(nm), 3.0, t60=2.0, bright=0.8, seed=850 + j), t31 + 0.008 * j,
                     pan=(-0.3, -0.1, 0.1, 0.3)[j], gain=_db(-10))
        bloom.place(_pad(hz(nm), 1.2, 0.05, 2.0, 860 + j), t31, pan=(-0.4, -0.15, 0.15, 0.4)[j], gain=_db(-14))
    toll = bell(hz("D2"), 3.95, seed=870) * (1.0 - _ramp(t_axis(samples(3.95)), 2.2, 3.95))  # damped by 40 s
    bells.place(toll, t31, gain=_db(-4))

    stems = {"drums": drums, "bass": bass, "triads": triads, "melody": melody, "celesta": cel, "gliss": gliss,
             "bloom": bloom, "bell": bells}
    return Render(name, stems, room="parlor", wet=0.2,
                  notes="ticks crescendo + pedal D2 (bars 1-4), melody A+B with celesta 8va (5-20), gliss D4-D7 + "
                        "bloom at bar 13, melody A 8va with doubled drums (21-28), cadence D G D + bell (29-32)")


def _tape(src: np.ndarray, n: int, t0: float, t1: float, end: float) -> np.ndarray:
    """A tape slowing down (§ 4.4, `drain`): n samples read from the stereo `src` at a speed of 1
    until `t0` seconds, falling linearly to `end` at `t1` and staying there; the read positions
    are the cumulative sum of the speed, interpolated linearly in the source (the pitch sinks
    with the speed: 0.8 is 3.9 semitones)."""
    t = t_axis(n)
    speed = np.clip(1.0 - (1.0 - end) * (t - t0) / (t1 - t0), end, 1.0)
    pos = np.concatenate([[0.0], np.cumsum(speed[:-1])])
    grid = np.arange(len(src), dtype=np.float64)
    return np.stack([np.interp(pos, grid, src[:, ch]) for ch in range(src.shape[1])], axis=1)


def build_drain() -> Render:
    """The color drains out (feature, 40 s), from `bed_sedition` bars 1 to 16 (§ 4.4).

    Three source stems: roots and fifths with the bass and the drums; thirds with the celesta
    counter; the music box (melody A, B). The progression goes on (bars 17 to 32) under what
    remains. Times in the file: 0 to 8 s the full texture; 6 to 12 s the thirds fade out
    (cosine) and the drums stop at 8.0; 8 to 14 s the melody fades out; 12 to 24 s a tape
    slow-down (speed 1.00 to 0.80, read positions the cumulative sum of the speed, linear
    interpolation in the source), the speed staying at 0.80 after; 10 to 24 s a low-pass closing
    from 9 kHz to 500 Hz (STFT, `1/sqrt(1 + (f/fc)^4)` as in the prototype); 20 to 26 s the drone
    of `bed_gray` (D2, A2) fades in, 33 to 38 s the A2 fades out, 36 to 40 s everything fades out.
    A fader ride (`_short_loudness`) brings what remains up to a smooth descent: `DRAIN_DIP`
    (6) dB from 4 to 14 s while the parts leave (the prototype measured 6 dB at 18 to 22 s), held
    while the filter closes, then 6 dB more by 30 s, under the drone. It only raises.

    The source is heard in its own room (parlor, wet 0.2) before the tape, so the room slows
    with it; the processed stem then goes to the hall (wet 0.2), the drone to the hall at
    `bed_gray`'s wet 0.35. The drone is `bed_gray`'s, read at the loop position where `bed_gray`
    starts when the scene's `then` starts it 4 s before the end: the hand-over is coherent.
    """
    name = "drain"
    n = samples(spec(name).seconds)
    t = t_axis(n)

    source = 32 * SED_BAR + 1.0
    low, thirds, melody = (Track(source, tail=2.0) for _ in range(3))
    chords = _sed_chords(0, 32)
    _sed_bass(low, chords, 0.0)
    _sed_triads(low, thirds, chords, 0.0)
    _sed_drums(low, 32, 0.0, until=8.0)
    _sed_counter(thirds, chords[:16], 0.0)
    human = rng(name, 1)
    _sed_melody(melody, MELODY_A, 0.0, human=human)
    _sed_melody(melody, MELODY_B, 8 * SED_BAR, human=human)

    def heard(tr: Track) -> np.ndarray:
        y = tr.finish()
        return y + reverb(y, "parlor", 0.2)

    a, b, c = heard(low), heard(thirds), heard(melody)
    ts = t_axis(len(a))[:, None]
    src = a + b * (1.0 - _ramp(ts, 6.0, 12.0)) + c * (1.0 - _ramp(ts, 8.0, 14.0))

    color = _tape(src, n, 12.0, 24.0, 0.8)
    color = stft_filter(color, sweep_lowpass((10.0, 24.0), (9000.0, 500.0), order=2))
    # make-up: a fader ride that brings what remains up to a smooth descent, DRAIN_DIP dB from 4 to
    # 14 s while the parts leave (the prototype measured 6 dB at 18 to 22 s), held while the filter
    # closes and the tape slows, then 6 dB more by 30 s under the drone
    level, centers = _short_loudness(color)
    opening = float(np.max(level[(centers > 3.5) & (centers < 4.5)]))

    def contour(tc: np.ndarray) -> np.ndarray:
        return opening - DRAIN_DIP * _ramp(tc, 4.0, 14.0) - 6.0 * _ramp(tc, 20.0, 30.0)

    need = np.where(centers < 4.0, 0.0, np.clip(contour(centers) - level, 0.0, 12.0))
    need = np.convolve(need, np.ones(8) / 8.0, mode="same")  # smoothed over 2 s
    color *= _db(np.interp(t, centers, need))[:, None]

    d2, a2 = _gray_drones()
    idx = (np.arange(n) - samples(GRAY_HANDOVER)) % len(d2)
    rise, out = _ramp(t, 20.0, 26.0), 1.0 - _ramp(t, 36.0, 40.0)
    drone_mix = d2[idx] * (rise * out)[:, None] + a2[idx] * (rise * (1.0 - _ramp(t, 33.0, 38.0)))[:, None]
    color *= out[:, None]

    return Render(name, {"color": color, "drone": DRAIN_DRONE * drone_mix},
                  sends={"color": ("hall", 0.2), "drone": ("hall", 0.35)},
                  notes="bed_sedition bars 1-16 (+17-32 under): thirds out 6-12 s, drums stop 8 s, melody out "
                        "8-14 s, tape 1.0->0.8 12-24 s, LP 9 kHz->500 Hz 10-24 s, bed_gray drone in 20-26 s, "
                        "A2 out 33-38 s, all out 36-40 s")


DRAIN_DIP = 6.0
"""dB the drain's contour descends from the opening (4 s) to 14 s, held to 20 s (§ 4.4: "level
6 dB lower" at 18 to 22 s, the prototype's measurement). Measured on the file: 5.3 dB at 18 to
22 s, where the drone and the hall already add."""
DRAIN_DRONE = 0.4
"""The drone's gain in `drain` re the processed color stem (peak-normalized drones): it carries
the last 14 s about 3 dB under the opening (measured), near the level at which `bed_gray` takes
over (its table level is −10 against the drain's −11)."""


# ── § 4.4 color: after color ────────────────────────────────────────────────────────────────

GRAY_PERIOD = 48.0
GRAY_SWELL = 24.0
"""The drone's brightness swell, twice a loop (§ 4.4 gives no period; `bed_line` swells twice)."""
GRAY_DRONES = (("D2", 0.0, 21, -0.1), ("A2", 0.25, 22, 0.1))
"""(note, beat Hz, seed, pan): the A2 copy beats at 0.25 Hz."""
GRAY_HANDOVER = 36.0
"""Where `bed_gray` starts under `drain` (its 40 s minus the scene's 4 s overlap)."""


def _gray_voice(nm: str, beat: float, seed: int, n: int) -> np.ndarray:
    """One drone of `bed_gray`, n samples, periodic in its 48 s loop."""
    return drone(hz(nm), n / SR, beat, GRAY_SWELL, seed=seed, loop=GRAY_PERIOD)


@lru_cache(maxsize=1)
def _gray_drones() -> tuple[np.ndarray, np.ndarray]:
    """`bed_gray`'s two drones, each one period, stereo, low-passed at 500 Hz (for `drain`)."""
    out = []
    for nm, beat, seed, pan in GRAY_DRONES:
        tr = Track(GRAY_PERIOD, loop=True)
        tr.steady(partial(_gray_voice, nm, beat, seed), pan=pan)
        _filter(tr, _lowpass(500.0))
        y = tr.finish()
        y.flags.writeable = False
        out.append(y)
    return out[0], out[1]


def build_bed_gray() -> Render:
    """After color (48 s, a D open fifth): the drone `[D2 A2]`, the A2 copy beating at 0.25 Hz,
    low-passed at 500 Hz (0 dB); a low pluck D2 every 8 s (t60 5 s, brightness 0.2, −10 dB).
    Room hall, wet 0.35 (§ 4.4)."""
    name = "bed_gray"
    drones = track(name)
    for nm, beat, seed, pan in GRAY_DRONES:
        drones.steady(partial(_gray_voice, nm, beat, seed), pan=pan)
    _filter(drones, _lowpass(500.0))
    plucks = track(name)
    for k in range(6):
        plucks.place(pluck(hz("D2"), 6.0, t60=5.0, bright=0.2, seed=40 + k % 2), 8.0 * k, pan=-0.05, gain=_db(-10))
    return Render(name, {"drone": drones, "pluck": plucks}, room="hall", wet=0.35, onset_at_zero=True,
                  notes="drone D2 + A2 (beat 0.25 Hz) LP 500 Hz, pluck D2 every 8 s, hall 0.35")


# ── § 4.4 color: the composed stings ────────────────────────────────────────────────────────


def build_st_color() -> Render:
    """Color discovered (6 s, hit 0.4 s): a bright Lydian bloom, composed (§ 3.3 gives only the
    moment), in the language of the color years: three held voices, bright plucks, the music box
    in octaves.

    A music-box run up the D Lydian scale, D5 to C#6 at 0.05 s a note (−14 to −7 dB), lands on the
    hit: D6 in octaves on the music box, a bright plucked `[D4 F#4 A4 D5]`, the bass D2, and a soft thump.
    The bloom: bright triad pads (low-pass 3.2 kHz) on D, then the Lydian II `[E4 G#4 B4]` over
    the D bass at 1.6 s, then D again at 3.0 s, while the top line rises D6, G#5, A5: the raised
    fourth resolving upward. Room parlor, wet 0.25.
    """
    name = "st_color"
    hit = spec(name).hit
    mbox, cel, plucks, bass, pads, drum = (track(name) for _ in range(6))
    _filter(pads, _lowpass(3200.0))
    run = ("D5", "E5", "F#5", "G#5", "A5", "B5", "C#6")
    for k, nm in enumerate(run):
        mbox.place(_mbox(midi(nm), seed=k % 3), hit - (len(run) - k) * 0.05, pan=0.1 + 0.03 * k,
                   gain=_db(-14.0 + 7.0 * k / (len(run) - 1)))
    mbox.place(_mbox(midi("D6"), seed=5), hit, pan=0.3)
    mbox.place(_mbox(midi("D5"), seed=6), hit + 0.003, pan=0.1, gain=_db(-5))
    cel.place(_cel(midi("D5"), seed=1), hit, pan=-0.2, gain=_db(-8))
    for j, nm in enumerate(("D4", "F#4", "A4", "D5")):
        plucks.place(pluck(hz(nm), 2.0, t60=1.4, bright=0.8, seed=40 + j), hit + 0.012 * j, pan=-0.35 + 0.25 * j,
                     gain=_db(-8))
    bass.place(pluck(hz("D2"), 5.0, t60=3.5, bright=0.7, seed=50), hit, pan=-0.1, gain=_db(-6))
    drum.place(_thump(1), hit, gain=_db(-12))
    bloom = ((hit, 1.2, 1.0, "D4 F#4 A4", None), (1.6, 1.4, 1.0, "E4 G#4 B4", "G#5"),
             (3.0, 0.6, 1.6, "D4 F#4 A4", "A5"))
    for t0, hold, release, triad, top in bloom:
        for j, nm in enumerate(triad.split()):
            pads.place(_pad(hz(nm), hold, 0.35, release, 60 + midi(nm)), t0, pan=(-0.3, 0.0, 0.3)[j], gain=_db(-12))
        if top:
            mbox.place(_mbox(midi(top), seed=7), t0, pan=0.25, gain=_db(-2))
            mbox.place(_mbox(midi(top) + 12, seed=8), t0 + 0.004, pan=0.35, gain=_db(-9))
            cel.place(_cel(midi(top), seed=2), t0 + 0.002, pan=-0.2, gain=_db(-10))
    stems = {"mbox": mbox, "celesta": cel, "plucks": plucks, "bass": bass, "pads": pads, "drum": drum}
    return Render(name, stems, room="parlor", wet=0.25,
                  notes="Lydian run D5-C#6 into the hit (D6 in octaves, bright D triad, bass, thump); pads D, "
                        "E/D (Lydian II), D; top line D6 G#5 A5; parlor 0.25")


def build_st_hue() -> Render:
    """The one touch of color left (3 s), composed: the color of harmony is the third, so a
    single celesta F#5 (with the music box an octave above, −10 dB) over a faint F#4 pad that
    swells and fades (−14 dB): for a moment the gray open fifth of `bed_gray` becomes a D major
    chord. Room hall, wet 0.35, the room of `bed_gray`."""
    name = "st_hue"
    cel, mbox, pads = track(name), track(name), track(name)
    _filter(pads, _lowpass(1500.0))
    cel.place(_cel(midi("F#5"), seed=3), 0.0, pan=0.15)
    mbox.place(_mbox(midi("F#6"), seed=4), 0.0, pan=0.3, gain=_db(-10))
    pads.place(_pad(hz("F#4"), 0.7, 0.35, 1.4, 77), 0.0, pan=0.0, gain=_db(-14))
    return Render(name, {"celesta": cel, "mbox": mbox, "pad": pads}, room="hall", wet=0.35,
                  notes="celesta F#5 + music box F#6 over a faint F#4 pad (the third), hall 0.35")


DEATH_CLUSTER = ("D3", "Eb3", "A3", "Bb3")
"""The prototype's cluster: the Council's dyads `[D3 A3]` and `[Eb3 Bb3]` at once (D Phrygian)."""


def build_st_death() -> Render:
    """"Come death" (7 s, hit 1.5 s), composed in the Council's language (bell, low choir, hall).

    The cluster `D3 Eb3 A3 Bb3` swells under the words, pads rising from −30 dB to 0 dB, linear
    in dB like a decay reversed, and a choir `o` (4 voices) whose attack ends on the hit; at the
    hit the low bell D2 strikes with a sub thump on D1 (36.7 Hz, decaying); the cluster holds
    1.7 s and releases over 2.6 s, the bell damped by 7 s. Pads low-passed at 1.1 kHz. Room hall,
    wet 0.35. It plays at −22 LUFS, the loudest sting.
    """
    name = "st_death"
    hit = spec(name).hit
    n = samples(spec(name).seconds)
    t = t_axis(n)
    pads, voices, bells = track(name), track(name), track(name)
    _filter(pads, _lowpass(1100.0))
    swell = np.where(t < hit, 10.0 ** ((-30.0 + 30.0 * t / hit) / 20.0), 1.0)
    pans = (-0.45, 0.45, -0.2, 0.2)
    for j, nm in enumerate(DEATH_CLUSTER):
        x = pad(hz(nm), 3.2, attack=0.02, release=2.6, seed=100 + j)
        pads.place(_shaped(x, swell, 0.0), 0.0, pan=pans[j], gain=_db(-6))
        voices.place(choir(hz(nm), 3.1, "o", voices=4, attack=1.4, release=2.6, vib_cents=8.0, seed=110 + j), 0.1,
                     pan=-pans[j], gain=_db(-9))
    toll = bell(hz("D2"), 5.45, seed=120) * (1.0 - _ramp(t_axis(samples(5.45)), 3.6, 5.45))
    bells.place(toll, hit)
    ts = t_axis(samples(2.5))
    sub = np.sin(2.0 * np.pi * hz("D1") * ts) * np.exp(-ts / 0.6)
    bells.place(attack(sub, 0.004), hit, gain=_db(-4))
    return Render(name, {"pads": pads, "choir": voices, "bell": bells}, room="hall", wet=0.35,
                  notes="cluster D3 Eb3 A3 Bb3 swelling -30 -> 0 dB into the hit (pads + choir o), bell D2 + sub D1 "
                        "at 1.5 s, release by 6 s, hall 0.35")


# ── § 4.5 Lineland ──────────────────────────────────────────────────────────────────────────

FOUR_IN_ONE = ((146.832, -0.6), (220.248, -0.2), (367.081, 0.2), (587.330, 0.6))
"""The Marriage Chorus in just intonation, (Hz, pan): bass D3; tenor A3 = 3/2 of D3; contralto
F#4 = 5/4 of D4; soprano D5 (§ 4.5)."""


def build_chorus() -> Render:
    """The Marriage Chorus (feature, 31 s; the hit at 12.5 s), § 4.5.

    Pulses 1 to 50 at `t = 0.25 (k − 1)` s and 52 to 101 at `16.5 + 0.25 (k − 52)` s: each a dry
    low thump (pluck at D2, brightness 0.1, t60 0.15 s) plus six tiny chirps within 60 ms at
    random pans (−12 dB; 25 to 45 ms, 2.6 to 3.6 kHz rising to 4.0 to 5.4 kHz, trills 35 to 60
    Hz); every tenth pulse +3 dB. Pulse 51 at 12.5 s: the Four in One, choir `a`, 4 voices a part
    in just intonation, attack 0.3 s, hold 3.2 s, release 0.5 s, no vibrato (`_just_voice`),
    −6 dB a part. Room line, wet 0.4 for the chord, 0.3 for the chirps, and 0.1 for the dry thumps.
    """
    name = "chorus"
    hit = spec(name).hit
    thumps, chirps, voices = track(name), track(name), track(name)
    r = rng(name, 1)
    pulses = [(k, 0.25 * (k - 1)) for k in range(1, 51)] + [(k, 16.5 + 0.25 * (k - 52)) for k in range(52, 102)]
    for k, t0 in pulses:
        g = _db(3.0) if k % 10 == 0 else 1.0
        thumps.place(pluck(hz("D2"), 0.3, t60=0.15, bright=0.1, seed=130 + k % 4), t0, gain=g)
        for _ in range(6):
            x = _chirp(r.uniform(2600.0, 3600.0), r.uniform(4000.0, 5400.0), r.uniform(0.025, 0.045),
                       r.uniform(35.0, 60.0))
            chirps.place(x, t0 + r.uniform(0.0, 0.06), pan=r.uniform(-1.0, 1.0), gain=g * _db(-12) * r.uniform(0.5, 1.0))
    for part, (f, pan) in enumerate(FOUR_IN_ONE):
        voices.place(_just_voice(f, 3.5, "a", 0.3, 0.5, 4, 140 + part), hit, pan=pan, gain=_db(-6))
    return Render(name, {"thumps": thumps, "chirps": chirps, "voices": voices},
                  sends={"thumps": ("line", 0.1), "chirps": ("line", 0.3), "voices": ("line", 0.4)},
                  notes="100 pulses at 240/min (thump D2 + 6 chirps, every 10th +3 dB), the Four in One at 12.5 s "
                        "(just D3 A3 F#4 D5, choir a, no vibrato), room line")


COURTSHIP_CENTS = ((38.0, -45.0, 22.0), (19.0, -22.5, 11.0), (9.5, -11.25, 5.5), (4.75, -5.6, 2.75),
                   (2.4, -2.8, 1.4), (1.2, -1.4, 0.7), (0.0, 0.0, 0.0))
"""Detuning of tenor, contralto and soprano from just, in cents, week by week (§ 4.5)."""
COURTSHIP_TIMES = (0.0, 3.0, 6.0, 9.0, 12.0, 15.0, 18.0)


def build_courtship() -> Render:
    """Discord yielding to harmony, week by week (feature, 25 s; the lock at 18.0 s), § 4.5.

    Seven bursts of the four just voices of the chorus: six of 1.6 s (attack 0.2 s, release
    0.4 s) at 0, 3, …, 15 s and the last at 18.0 s (attack 0.3 s, hold 4.5 s, release 1.5 s);
    tenor, contralto, and soprano detuned by `COURTSHIP_CENTS`, halved each week, exact at the
    lock; each burst 1 dB louder than the one before. No vibrato (`_just_voice`): the beating
    slows and stops. Room line, wet 0.4.
    """
    name = "courtship"
    voices = track(name)
    for week, (t0, cents) in enumerate(zip(COURTSHIP_TIMES, COURTSHIP_CENTS)):
        last = week == len(COURTSHIP_TIMES) - 1
        attack_s, hold, release = (0.3, 0.3 + 4.5, 1.5) if last else (0.2, 1.2, 0.4)
        g = _db(-6.0 + week - 6.0)  # one dB a week, the lock at -6 dB a part like the chorus
        for part, ((f, pan), c) in enumerate(zip(FOUR_IN_ONE, (0.0, *cents))):
            x = _just_voice(f * 2.0 ** (c / 1200.0), hold, "a", attack_s, release, 4, 140 + part)
            voices.place(x, t0, pan=pan, gain=g)
    return Render(name, {"voices": voices}, room="line", wet=0.4,
                  notes="seven bursts of the just chord, detuning (+38, -45, +22) cents halved weekly to 0 at "
                        "18.0 s, +1 dB a burst, no vibrato, room line 0.4")


def build_st_dream() -> Render:
    """Falling into the dream (12 s), composed from the prototype's `A4:q D5:q E5:q | F5:h.`.

    Flatland's head on the music box at ♩ = 60 (the theme slowed, sleepy), its F5 left ringing,
    over the Flatland dyad `[D3 A3]` on a dark pad (low-pass 1 kHz, −14 dB) that falls an
    octave (cosine glide, 4.5 to 8 s) into the register of Lineland's drone, where one chanted
    A3 appears (choir `a`, 3 voices, vibrato 6 cents, −10 dB from 7 s): the plane gone dark, one
    line drawn across it. The music box in the parlor (wet 0.3), the pad and the voice in the
    line room (wet 0.45). Everything is released by 10 s; the room rings to 12 s.
    """
    name = "st_dream"
    mbox, pads, voice = track(name), track(name), track(name)
    _filter(pads, _lowpass(1000.0))
    for i, ev in enumerate(_events("A4:q D5:q E5:q | F5:h.", "3/4")):
        mbox.place(_mbox(ev.pitches[0], seed=i % 3), ev.start * 1.0, pan=0.2)
    fall_bend = glide([(0.0, 1.0), (4.5, 1.0), (8.0, 0.5)])
    for j, nm in enumerate(("D3", "A3")):
        pads.place(pad(hz(nm), 8.0, attack=1.5, release=1.8, seed=150 + j, bend=fall_bend), 0.0,
                   pan=(-0.2, 0.2)[j], gain=_db(-14))
    voice.place(choir(hz("A3"), 1.9, "a", voices=3, attack=1.0, release=1.0, vib_cents=6.0, seed=160), 7.0,
                gain=_db(-10))
    return Render(name, {"mbox": mbox, "pads": pads, "voice": voice},
                  sends={"mbox": ("parlor", 0.3), "pads": ("line", 0.45), "voice": ("line", 0.45)},
                  notes="music box A4 D5 E5 | F5 at 60 bpm; dyad D3 A3 falling an octave 4.5-8 s; chanted A3 "
                        "from 7 s; parlor -> line")


# ── § 4.6 the Stranger ──────────────────────────────────────────────────────────────────────

GLASS = (("D6", 16.0, -0.5), ("E6", 64.0 / 3.0, 0.2), ("A6", 32.0, 0.6))
"""The glass cluster of `bed_presence`: (note, amplitude period in seconds, pan)."""
PRESENCE_NOTES = ("A4", "D5", "E5", "F5", "C5", "Bb4")
PRESENCE_TIMES = (6.0, 21.5, 37.0, 51.5)


def _glass_voice(f: float, every: float, phi: float, psi: float, period: float, n: int) -> np.ndarray:
    """A glass sine (quantized) with amplitude `0.5 + 0.5 sin(2π t/P + φ)`."""
    return _loop_sine(f, period, n, psi) * (0.5 + 0.5 * _loop_lfo(period, every, n, phi))


def _presence_low(period: float, phi: float, n: int) -> np.ndarray:
    """The low tone: D2 sine with A2 at −6 dB, amplitude between 0.6 and 1.0 over 32 s."""
    tone = _loop_sine(hz("D2"), period, n) + _db(-6) * _loop_sine(hz("A2"), period, n)
    return tone * (0.8 + 0.2 * _loop_lfo(period, 32.0, n, phi))


def build_bed_presence() -> Render:
    """Something from outside the plane is in the room (64 s, no meter), § 4.6.

    Glass cluster: sines at D6, E6, A6 (quantized to whole cycles a loop), each with amplitude
    `0.5 + 0.5 sin(2π t/P + φ)` for P = 16, 21.333, 32 s, pans −0.5, +0.2, +0.6, −24 dB re the
    low tone. Low tone: D2 sine with A2 at −6 dB, swelling between 0.6 and 1.0 over 32 s (0 dB).
    Music-box notes from the theme (A4 D5 E5 F5 C5 Bb4, a seeded choice) at 6.0, 21.5, 37.0,
    51.5 s, pans alternating ±0.7, wet 0.6, −12 dB. The Space motif at 44.0 s: celesta
    `D4:e A4:e E5:e A5:e` at ♩ = 84, wet 0.5, −10 dB. Room space; the glass at wet 0.4 and the
    low tone at 0.25 (values § 4.6 leaves open).
    """
    name = "bed_presence"
    period = spec(name).seconds
    r = rng(name, 1)
    glass = track(name)
    for nm, every, pan in GLASS:
        glass.steady(partial(_glass_voice, hz(nm), every, r.uniform(0, 2 * np.pi), r.uniform(0, 2 * np.pi), period),
                     pan=pan, gain=_db(-24))
    low = track(name)
    low.steady(partial(_presence_low, period, r.uniform(0, 2 * np.pi)))
    mbox = track(name)
    picks = rng(name, 2).choice(len(PRESENCE_NOTES), size=len(PRESENCE_TIMES), replace=False)
    for k, (t0, i) in enumerate(zip(PRESENCE_TIMES, picks)):
        m = midi(PRESENCE_NOTES[int(i)])
        mbox.place(_mbox(m, seed=k), t0, pan=(-0.7, 0.7)[k % 2], gain=_db(-12))
    motif = track(name)
    for k, ev in enumerate(_events("D4:e A4:e E5:e A5:e", None)):
        motif.place(_cel(ev.pitches[0], seed=k % 3), 44.0 + ev.start * 60.0 / 84.0, pan=-0.3 + 0.2 * k,
                    gain=_db(-10))
    stems = {"glass": glass, "low": low, "mbox": mbox, "motif": motif}
    sends = {"glass": ("space", 0.4), "low": ("space", 0.25), "mbox": ("space", 0.6), "motif": ("space", 0.5)}
    return Render(name, stems, room="space", wet=0.4, sends=sends,
                  notes="glass D6 E6 A6 (16, 21.3, 32 s), low D2 + A2 swelling over 32 s, music-box notes at "
                        "6, 21.5, 37, 51.5 s, Space motif at 44 s, room space")


def build_st_higher() -> Render:
    """The Space motif (5 s), § 4.6: a rising open arpeggio on harp and celesta at ♩ = 120,
    `D3:e A3:e E4:e F#4:e A4:e D5:e` (1.5 s), then the wide chord `[D2 A2 F#3 E4 A4 D5]` on pads
    (attack 0.6 s, hold 1.5 s, release 2 s). The F# is the first major third heard in Part I.

    The celesta doubles the arpeggio from E4 up (a celesta has no D3 or A3), −3 dB; pads −12 dB
    a note, low-passed at 2.2 kHz. Room space, wet 0.4. Played at −30 LUFS: a whisper.
    """
    name = "st_higher"
    harp, cel, pads = track(name), track(name), track(name)
    _filter(pads, _lowpass(2200.0))
    for k, ev in enumerate(_events("D3:e A3:e E4:e F#4:e A4:e D5:e", "3/4")):
        m = ev.pitches[0]
        t0 = ev.start * 60.0 / 120.0
        harp.place(preset("harp", hz(m), 3.5, seed=10 + k), t0, pan=-0.5 + 0.2 * k)
        if m >= midi("E4"):
            cel.place(_cel(m, seed=k % 3), t0 + 0.003, pan=-0.5 + 0.2 * k, gain=_db(-3))
    for j, nm in enumerate(("D2", "A2", "F#3", "E4", "A4", "D5")):
        pads.place(_pad(hz(nm), 1.5, 0.6, 2.0, 20 + j), 1.5, pan=_spread(j, 6), gain=_db(-12))
    return Render(name, {"harp": harp, "celesta": cel, "pads": pads}, room="space", wet=0.4,
                  notes="harp + celesta D3 A3 E4 F#4 A4 D5 at 120 bpm, wide chord D2 A2 F#3 E4 A4 D5 on pads, space 0.4")


def build_st_millennium() -> Render:
    """Midnight: the second Millennium begins (9 s), composed in the Stranger's language (a low
    tone from nowhere, a cold glass cluster, space).

    One strike of the low bell D2 at 0 (the hit), the low tone of `bed_presence` (D2 sine with
    A2 at −6 dB) swelling in under it (attack 2 s, released from 5.5 s, −8 dB), and the glass
    cluster D6 E6 A6 shimmering in from 0.8 s and gone by 8.5 s (−30 dB re the bell). Room
    space, wet 0.4.
    """
    name = "st_millennium"
    n = samples(spec(name).seconds)
    t = t_axis(n)
    bells, low, glass = track(name), track(name), track(name)
    bells.place(bell(hz("D2"), 9.0, seed=170), 0.0)
    env = _ramp(t, 0.0, 2.0) * (1.0 - _ramp(t, 5.5, 8.8))
    tone = np.sin(2.0 * np.pi * hz("D2") * t) + _db(-6) * np.sin(2.0 * np.pi * hz("A2") * t)
    low.place(tone * env, 0.0, gain=_db(-8))
    r = rng(name, 1)
    for nm, every, pan in GLASS:
        shimmer = 0.75 + 0.25 * np.sin(2.0 * np.pi * t / (every / 4.0) + r.uniform(0, 2 * np.pi))
        x = np.sin(2.0 * np.pi * hz(nm) * t + r.uniform(0, 2 * np.pi)) * shimmer
        glass.place(x * _ramp(t, 0.8, 3.3) * (1.0 - _ramp(t, 6.0, 8.5)), 0.0, pan=pan, gain=_db(-30))
    return Render(name, {"bell": bells, "low": low, "glass": glass}, room="space", wet=0.4,
                  notes="low bell D2 at 0, low tone D2 + A2 swelling, glass D6 E6 A6 shimmer, space 0.4")


# ── § 4.7 Spaceland ─────────────────────────────────────────────────────────────────────────

SPACE_CHORDS = (
    "D2 A2 E3 F#3 A3 D4 E4 F#4 A4",  # 1 D(add9)
    "C#2 A2 E3 B3 C#4 E4 A4",  # 2 A/C#
    "B1 F#2 D3 A3 B3 D4 F#4",  # 3 Bm7
    "G1 D2 B2 F#3 A3 B3 D4 F#4",  # 4 Gmaj7
    "F#1 D2 A2 D3 F#3 A3 D4 E4",  # 5 D/F#
    "E2 B2 D3 G3 B3 D4 E4 G4",  # 6 Em7
    "Bb1 G2 D3 E3 G3 Bb3 D4 E4",  # 7 Gm6/Bb: Flatland remembered
    "A1 E2 D3 G3 A3 D4 E4",  # 8 A7sus4, beats 1 to 4
)
SPACE_A7 = "A1 E2 C#3 G3 A3 C#4 E4 G4"
"""Bar 8, beats 5 and 6."""
SPACE_ARPEGGIOS = (
    "D3 E3 F#3 A3 D4 E4 F#4 A4 D5 E5 F#5 A5",
    "C#3 E3 A3 B3 C#4 E4 A4 B4 C#5 E5 A5 B5",
    "B2 D3 F#3 A3 B3 D4 F#4 A4 B4 D5 F#5 A5",
    "G2 A2 B2 D3 F#3 G3 A3 B3 D4 F#4 G4 A4",
    "F#3 A3 D4 E4 F#4 A4 D5 E5 F#5 A5 D6 E6",
    "E3 G3 B3 D4 E4 G4 B4 D5 E5 G5 B5 D6",
    "Bb2 D3 E3 G3 Bb3 D4 E4 G4 Bb4 D5 E5 G5",
    "A2 C#3 E3 G3 A3 C#4 E4 G4 A4 C#5 E5 G5",
)
"""The rising arpeggio of every bar, 12 eighths (bar 8 on A7, as § 4.7 gives it)."""
SPACE_MELODY = ("A4:h D5:h E5:h | F#5:w E5:q D5:q | C#5:h A4:h B4:h | A4:w+h | "
                "A4:h D5:h E5:h | F#5:w G5:q A5:q | G5:h E5:h D5:h | E5:w C#5:h")
"""The theme in D major and in augmentation (6/4)."""
NEWWORLD_CHOIR = ("D3", "A3", "D4", "F#4", "A4")
"""The choir of the first chord in `newworld` and `st_paradise`."""


def _space_bar(i: int) -> list[tuple[str, float, float]]:
    """The pad notes of bar i (0 to 7) of `bed_space` as (note, start beat, beats). Bar 8 holds
    the tones common to A7sus4 and A7 for the whole bar; the others change at beat 5."""
    if i < 7:
        return [(nm, 0.0, 6.0) for nm in SPACE_CHORDS[i].split()]
    sus, dom = SPACE_CHORDS[7].split(), SPACE_A7.split()
    return ([(nm, 0.0, 6.0) for nm in sus if nm in dom] + [(nm, 0.0, 4.0) for nm in sus if nm not in dom]
            + [(nm, 4.0, 2.0) for nm in dom if nm not in sus])


def _space_layers(i: int) -> tuple[int, int]:
    """Voices of bar i's chord on the pads and in the choir (the notes of octaves 3 and 4); bar 8
    counts its A7 voicing, the larger. A chord's voices share their layer's level."""
    chord = SPACE_CHORDS[i] if i < 7 else SPACE_A7
    notes = [midi(nm) for nm in chord.split()]
    return len(notes), sum(1 for m in notes if 48 <= m < 72)


def build_bed_space() -> Render:
    """The first full harmony (D major, 6/4, ♩ = 60, 16 bars, 96 s), § 4.7.

    One chord a bar (bars 9 to 16 repeat 1 to 8), every note on pads (attack 2 s, release 3 s,
    low-pass breathing 700 to 2600 Hz with a 24 s period), the notes of octaves 3 and 4 doubled
    by the choir (vowel `a`, 4 voices), the lowest note plucked on beat 1 by the harp. The rising
    arpeggio of every bar in 12 eighths on the harp (pluck brightness 0.7, t60 3.0 s) with the
    celesta doubling the top six. The theme in D major augmented on the celesta in bars 1 to 8,
    and in 9 to 16 with the choir doubling it an octave lower. Low bell D2 on bars 1 and 9. Room
    space, wet 0.4.

    Levels, read as layer levels (see the module docstring): pads 0 dB and choir −6 dB for the
    whole chord (each of N voices at `−10 log10(N)` dB more), harp −8 dB (the bass note and the
    arpeggio), celesta melody −4 dB, celesta doubling −10 dB and the sung melody −6 dB (values
    § 4.7 leaves open), bell −10 dB. Bars 1 to 8 and 9 to 16 are identical but for the sung
    melody: the half is rendered once and placed twice.
    """
    name = "bed_space"
    period = spec(name).seconds
    bar = 6.0  # ♩ = 60
    half = 8 * bar
    pads, voices, plucked, struck = (track(name) for _ in range(4))
    _filter(pads, breathing_lowpass(700.0, 2600.0, ensure_period(period, 24.0)))
    h_pads, h_voices, h_plucked, h_struck = (Track(half + 18.0, tail=0.5) for _ in range(4))
    for i in range(8):
        t0 = i * bar
        notes = _space_bar(i)
        ordered = sorted({midi(nm) for nm, _, _ in notes})
        n_pads, n_choir = _space_layers(i)
        for nm, start, beats in notes:
            m = midi(nm)
            pan = _spread(ordered.index(m), len(ordered))
            h_pads.place(_pad(hz(m), beats, 2.0, 3.0, 1000 + m), t0 + start, pan=pan, gain=1.0 / math.sqrt(n_pads))
            if 48 <= m < 72:
                h_voices.place(choir(hz(m), beats, "a", voices=4, attack=2.0, release=3.0, vib_cents=8.0,
                                     seed=1100 + m), t0 + start, pan=pan, gain=_db(-6) / math.sqrt(n_choir))
        lowest = SPACE_CHORDS[i].split()[0]
        h_plucked.place(preset("harp", hz(lowest), 5.0, seed=1200 + midi(lowest)), t0, pan=-0.15, gain=_db(-8))
        for k, nm in enumerate(SPACE_ARPEGGIOS[i].split()):
            m = midi(nm)
            h_plucked.place(pluck(hz(m), 3.6, t60=3.0, bright=0.7, seed=1300 + m % 4), t0 + 0.5 * k,
                            pan=-0.5 + k / 11.0, gain=_db(-8))
            if k >= 6:
                h_struck.place(_cel(m, seed=m % 3), t0 + 0.5 * k + 0.004, pan=-0.5 + k / 11.0, gain=_db(-10))
    melody = _events(SPACE_MELODY, "6/4")
    for ev in melody:
        h_struck.place(_cel(ev.pitches[0], seed=ev.pitches[0] % 3), ev.start, pan=0.2, gain=_db(-4))
    h_struck.place(bell(hz("D2"), 17.0, seed=1500), 0.0, gain=_db(-10))
    for h, stem in zip((h_pads, h_voices, h_plucked, h_struck), (pads, voices, plucked, struck)):
        y = h.finish()
        stem.place(y, 0.0)
        stem.place(y, half)
    for ev in melody:  # bars 9 to 16: the choir sings the theme an octave lower
        m = ev.pitches[0] - 12
        voices.place(choir(hz(m), ev.length, "a", voices=4, attack=0.5, release=1.5, vib_cents=10.0, seed=1400 + m),
                     half + ev.start, pan=0.1, gain=_db(-6))
    stems = {"pads": pads, "voices": voices, "plucked": plucked, "struck": struck}
    return Render(name, stems, room="space", wet=0.4, onset_at_zero=True,
                  notes="8 chords x2 on pads (LP 700-2600 Hz, 24 s) + choir a (octaves 3-4) + harp bass; 12-note "
                        "harp arpeggios with celesta; theme in D major augmented (celesta; choir 8vb in 9-16); bell; "
                        "layer levels")


SWIRL_BASES = ("D3", "A3", "E4", "A4", "D5", "E5")
SWIRL_K = (1, 2, 3, 1, 2, 3)
SWIRL_M = (5, 7, 4, 6, 9, 8)
SWIRL_DETUNE = (-5.0, 5.0)
"""Cents of the two voices of each choir voice (§ 4.7 says "2 voices each"; the detune is a
value it leaves open, the engine choir's range)."""


def _swirl_voice(i: int, phi: float, psi: float, phase_a: float, phase_b: float, period: float, n: int) -> np.ndarray:
    """One gliding choir voice of `swirl`, stereo: pitch `base + 2.5 sin(2π k t/20 + φ) +
    0.8 sin(2π m t/20 + ψ)` semitones, vowel `u`, no vibrato, two voices detuned ±5 cents, the pan
    `0.8 sin(2π t/10 + 2πi/6)` by the constant-power law; exactly periodic in the loop."""
    L = samples(period)
    base = hz(SWIRL_BASES[i])
    semis = 2.5 * np.sin(cycle_phase(SWIRL_K[i], L, n) + phi) + 0.8 * np.sin(cycle_phase(SWIRL_M[i], L, n) + psi)
    gains = formant_gains(base, "u")
    gains = gains / np.sqrt(np.sum(gains**2) / 2.0)
    mono = np.zeros(n)
    for cents, p0 in zip(SWIRL_DETUNE, (phase_a, phase_b)):
        f = base * np.exp2((semis + cents / 100.0) / 12.0)
        mono += harmonic_sum(2.0 * np.pi * _loop_phase(f, L, p0), gains, np.float32)
    pan = 0.8 * np.sin(cycle_phase(max(1, round(L / SR / 10.0)), L, n) + 2.0 * np.pi * i / 6.0)
    theta = (pan + 1.0) * np.pi / 4.0
    return np.stack([mono * np.cos(theta), mono * np.sin(theta)], axis=1)


def _swirl_whistle(period: float, phi: float, n: int) -> np.ndarray:
    """A whistle sine near 2.5 kHz gliding ±1 semitone with a 20 s period."""
    L = samples(period)
    f = 2500.0 * np.exp2(np.sin(cycle_phase(1, L, n) + phi) / 12.0)
    return np.sin(2.0 * np.pi * _loop_phase(f, L))


def build_swirl() -> Render:
    """"A dizzy, sickening sensation of sight that was not like seeing" (20 s loop), § 4.7.

    Six choir voices (vowel `u`, no vibrato, 2 voices each) gliding on periodic paths around
    D3, A3, E4, A4, D5, E5 (k = 1, 2, 3, 1, 2, 3; m = 5, 7, 4, 6, 9, 8), each panning
    `0.8 sin(2π t/10 + 2πi/6)`; a whistle near 2.5 kHz gliding ±1 semitone over 20 s (−28 dB).
    Room space with RT60 5.0 s, wet 0.6.
    """
    name = "swirl"
    period = spec(name).seconds
    r = rng(name, 1)
    voices = track(name)
    for i in range(len(SWIRL_BASES)):
        voices.steady(partial(_swirl_voice, i, *r.uniform(0, 2 * np.pi, 2), *r.uniform(0, 1, 2), period))
    whistle = track(name)
    whistle.steady(partial(_swirl_whistle, period, r.uniform(0, 2 * np.pi)), gain=_db(-28))
    room = ROOMS["space"].but(rt_low=5.5, rt_mid=5.0, rt_high=3.1)
    return Render(name, {"voices": voices, "whistle": whistle}, room=room, wet=0.6,
                  notes="six gliding choir voices u (D3 A3 E4 A4 D5 E5), circling pans, whistle ~2.5 kHz, "
                        "space RT60 5 s, wet 0.6")


def build_newworld() -> Render:
    """"I looked, and, behold, a new world!" (feature, 26 s; the hit at 0.5 s), § 4.7.

    At 0.5 s the low bell D2 and every voice of chord 1, D(add9), on pads (attack 2 s, the
    low-pass opening from 700 to 2600 Hz by 6 s: the bloom) and the choir `[D3 A3 D4 F#4 A4]`
    (attack 2.5 s); 0.5 to 3.5 s the rising arpeggio of bar 1 in eighths at ♩ = 120 on the harp
    with the celesta doubling the top six; at 4.0 s the celesta melody, bars 1 and 2 of
    `bed_space` at ♩ = 60. From 16 s everything holds and falls to −6 dB by 20 s; the chord is
    released by 25.5 s. Room space, wet 0.4. § 4.7 gives no levels here: those of `bed_space`
    (layer levels: pads 0 dB and choir −6 dB for the chord, harp −8, celesta doubling −10,
    melody −4), the bell at −4 dB for the hit.
    """
    name = "newworld"
    hit = spec(name).hit
    n = samples(spec(name).seconds)
    t = t_axis(n)
    falling = _db(-6.0 * _ramp(t, 16.0, 20.0))
    pads, voices, harp, cel, melody, bells = (track(name) for _ in range(6))
    _filter(pads, sweep_lowpass((hit, 6.0), (700.0, 2600.0)))
    chord = SPACE_CHORDS[0].split()
    for j, nm in enumerate(chord):
        pads.place(pad(hz(nm), 19.5, attack=2.0, release=5.5, seed=1000 + midi(nm)), hit, pan=_spread(j, len(chord)),
                   gain=1.0 / math.sqrt(len(chord)))
    for j, nm in enumerate(NEWWORLD_CHOIR):
        voices.place(choir(hz(nm), 19.5, "a", voices=4, attack=2.5, release=5.5, vib_cents=8.0, seed=1600 + j), hit,
                     pan=_spread(j, len(NEWWORLD_CHOIR)), gain=_db(-6) / math.sqrt(len(NEWWORLD_CHOIR)))
    bells.place(bell(hz("D2"), 17.0, seed=1500), hit, gain=_db(-4))
    for k, nm in enumerate(SPACE_ARPEGGIOS[0].split()):
        m = midi(nm)
        harp.place(pluck(hz(m), 3.6, t60=3.0, bright=0.7, seed=1300 + m % 4), hit + 0.25 * k, pan=-0.5 + k / 11.0,
                   gain=_db(-8))
        if k >= 6:
            cel.place(_cel(m, seed=m % 3), hit + 0.25 * k + 0.004, pan=-0.5 + k / 11.0, gain=_db(-10))
    for ev in _events("A4:h D5:h E5:h | F#5:w E5:q D5:q", "6/4"):
        melody.place(_cel(ev.pitches[0], seed=ev.pitches[0] % 3), 4.0 + ev.start, pan=0.2, gain=_db(-4))
    stems = {k: v.finish() * falling[:, None] for k, v in
             {"pads": pads, "choir": voices, "harp": harp, "celesta": cel, "melody": melody, "bell": bells}.items()}
    return Render(name, stems, room="space", wet=0.4,
                  notes="bell + D(add9) on pads and choir at 0.5 s, harp arpeggio 0.5-3.5 s, celesta melody from "
                        "4 s, hold, -6 dB by 20 s, released by 25.5 s, space 0.4")


def build_st_paradise() -> Render:
    """"The Paradise" (8 s; the hit at 3.0 s), § 4.7: chord 1, D(add9), on pads and the choir
    `[D3 A3 D4 F#4 A4]` (as in `newworld`; layer levels 0 and −6 dB) swelling over 3.0 s to the
    hit, held 2 s, released over 3 s; the pads' low-pass opens from 600 Hz to 2.6 kHz with the
    swell and closes with the release. Room space, wet 0.4. After its crest the chord eases by
    2 dB over the hold: the room keeps filling while it holds, and without the ease the loudest
    moment came at 5.0 s instead of the hit (measured)."""
    name = "st_paradise"
    hit = spec(name).hit
    t = t_axis(samples(spec(name).seconds))
    ease = _db(-2.0 * _ramp(t, hit, hit + 2.0))
    pads, voices = track(name), track(name)

    def bloom(tc: np.ndarray, f: np.ndarray) -> np.ndarray:
        shape = _ramp(tc, 0.0, hit) * (1.0 - _ramp(tc, hit + 2.0, hit + 5.0))
        return butterworth(f / (600.0 * (2600.0 / 600.0) ** shape), 2)

    _filter(pads, bloom)
    chord = SPACE_CHORDS[0].split()
    for j, nm in enumerate(chord):
        x = _shaped(_pad(hz(nm), hit + 2.0, hit, 3.0, 1000 + midi(nm)), ease, 0.0)
        pads.place(x, 0.0, pan=_spread(j, len(chord)), gain=1.0 / math.sqrt(len(chord)))
    for j, nm in enumerate(NEWWORLD_CHOIR):
        x = _shaped(choir(hz(nm), hit + 2.0, "a", voices=4, attack=hit, release=3.0, vib_cents=8.0, seed=1600 + j),
                    ease, 0.0)
        voices.place(x, 0.0, pan=_spread(j, len(NEWWORLD_CHOIR)), gain=_db(-6) / math.sqrt(len(NEWWORLD_CHOIR)))
    return Render(name, {"pads": pads, "choir": voices}, room="space", wet=0.4,
                  notes="D(add9) on pads + choir swelling 3 s to the hit, held 2 s, released 3 s, space 0.4")


RISE_CLASSES = ("D4", "E4", "F#4", "A4", "B4")
"""The D major pentatonic pitch classes of the Shepard arpeggio (the octave does not matter)."""


@lru_cache(maxsize=16)
def _shepard_strike(note: str, t60: float, seed: int) -> np.ndarray:
    """A Shepard strike (§ 4.7): octaves of the pitch class from 30 Hz to 9 kHz, Gaussian in
    log frequency at 440 Hz with σ = 1.1 octaves, each partial decaying with t60 × (440/f)^0.25;
    long enough for its lowest partial to fade."""
    x = shepard(hz(note), 1.5 * t60 * (440.0 / 30.0) ** 0.25 + 0.1, center=440.0, sigma=1.1, t60=t60, seed=seed)
    x.flags.writeable = False
    return x


def _shepard_drone(period: float, phases: tuple[float, ...], n: int) -> np.ndarray:
    """The static Shepard drone of `bed_rise`: octave-spaced sines on D (gain 0.10) and A (0.06),
    weights `exp(−½ log2(f/330)²)`, 30 Hz to 9 kHz, each quantized to the loop, amplitude
    breathing ±30 % over 10 s (one breath per pitch class)."""
    out = np.zeros(n)
    k = 0
    for c, (note, gain) in enumerate((("D4", 0.10), ("A4", 0.06))):
        f = hz(note)
        while f > 30.0:
            f /= 2.0
        f *= 2.0
        tone = np.zeros(n)
        while f < 9000.0:
            tone += math.exp(-0.5 * math.log2(f / 330.0) ** 2) * _loop_sine(f, period, n, phases[k % len(phases)])
            f *= 2.0
            k += 1
        out += gain * tone * (1.0 + 0.3 * _loop_lfo(period, 10.0, n, phases[-1 - c]))
    return out


def _rise(name: str, per_second: float) -> Render:
    """`bed_rise` and `bed_rise2`: the endless ascent (§ 4.7)."""
    period = spec(name).seconds
    arp, hum = track(name), track(name)
    step = 1.0 / per_second
    for k in range(round(period / step)):
        j = k % len(RISE_CLASSES)
        arp.place(_shepard_strike(RISE_CLASSES[j], 1.8, j), k * step, pan=-0.5 + 0.25 * j)
    phases = tuple(float(p) for p in rng(name, 1).uniform(0, 2 * np.pi, 16))
    hum.steady(partial(_shepard_drone, period, phases))
    return Render(name, {"arp": arp, "drone": hum}, room="space", wet=0.4, onset_at_zero=True,
                  notes=f"Shepard arpeggio D E F# A B at {per_second:g}/s (center 440 Hz, sigma 1.1 oct), "
                        f"Shepard drone D 0.10 + A 0.06 (center 330 Hz), space 0.4")


def build_bed_rise() -> Render:
    """Higher and higher, forever (40 s loop, ♩ = 60), § 4.7: an arpeggio of Shepard strikes on
    D major pentatonic in eighths (2 a second, 16 five-note cycles a loop), pans stepping −0.5
    to +0.5 across the five notes, over a static Shepard drone on D and A breathing ±30 % over
    10 s. Room space, wet 0.4."""
    return _rise("bed_rise", 2.0)


def build_bed_rise2() -> Render:
    """`bed_rise` at ♩ = 120: 4 strikes a second, 32 cycles a loop (§ 4.7)."""
    return _rise("bed_rise2", 4.0)


FALL_F0 = 293.665
"""The glissando's reference, D4: components at `D4 · 2^(k − t/5)`."""
FALL_EDGE = 5.0
"""Octaves from 330 Hz where the tapered Gaussian reaches zero."""


def _fall_weight(f: np.ndarray) -> np.ndarray:
    """`exp(−½ log2(f/330)²)` (σ = 1 octave), tapered by a cosine to exactly 0 between 4 and 5
    octaves from the center (the Gaussian is −69 dB at 4 octaves)."""
    x = np.abs(np.log2(np.maximum(f, 1e-9) / 330.0))
    taper = np.where(x <= FALL_EDGE - 1.0, 1.0, np.where(x >= FALL_EDGE, 0.0, 0.5 + 0.5 * np.cos(np.pi * (x - FALL_EDGE + 1.0))))
    return np.exp(-0.5 * x**2) * taper


def _fall_gliss(period: float, n: int) -> np.ndarray:
    """The descending Shepard-Risset glissando of `fall`: sines `f_k(t) = f0 · 2^(k − t/5)`,
    phases continued across the seam (`φ_k(0) = φ_{k−2}(0) − Δ_k`, Δ_k the phase a component
    gathers in 10 s), weighted by `_fall_weight`. Exactly periodic in 10 s: after a period
    component k stands where component k − 2 started, with its phase."""
    t = t_axis(n)
    # components that sound (weight > 0) at some time in [0, n/SR]
    top = math.log2(330.0 * 2.0**FALL_EDGE / FALL_F0) + n / SR / 5.0
    ks = range(math.floor(math.log2(330.0 * 2.0**-FALL_EDGE / FALL_F0)) - 2, math.ceil(top) + 1)
    scale = 5.0 / math.log(2.0)
    phase0: dict[int, float] = {}
    for k in ks:  # the recursion upward from inaudible components (seeded start phases)
        delta = 2.0 * math.pi * FALL_F0 * 2.0**k * scale * (1.0 - 2.0 ** (-period / 5.0))
        phase0[k] = phase0[k - 2] - delta if k - 2 in phase0 else 1.234 * (k % 2) + 0.5
    out = np.zeros(n)
    decay = 1.0 - np.exp2(-t / 5.0)
    for k in ks:
        f = FALL_F0 * 2.0**k * np.exp2(-t / 5.0)
        w = _fall_weight(f)
        if not np.any(w):
            continue
        out += w * np.sin(phase0[k] + 2.0 * np.pi * FALL_F0 * 2.0**k * scale * decay)
    return out


def build_fall() -> Render:
    """The endless descent, "Down! down! down!" (10 s loop), § 4.7.

    A descending Shepard-Risset glissando, octave-spaced sines falling one octave every 5 s,
    weighted by a Gaussian in log frequency at 330 Hz (σ = 1 octave), each component starting
    with the phase of the one it replaces at the seam (0 dB); and a descending arpeggio of
    Shepard strikes on `B A F# E D` at 8 a second (16 cycles a loop), panning right to left
    (t60 0.7 s and −8 dB: values § 4.7 leaves open; 1.8 s would smear at 8 notes a second).
    Room line, wet 0.5.
    """
    name = "fall"
    period = spec(name).seconds
    gliss, arp = track(name), track(name)
    gliss.steady(partial(_fall_gliss, period), gain=0.5)
    down = ("B4", "A4", "F#4", "E4", "D4")
    for k in range(round(period * 8.0)):
        j = k % 5
        arp.place(_shepard_strike(down[j], 0.7, 20 + j), k / 8.0, pan=0.5 - 0.25 * j, gain=_db(-8))
    return Render(name, {"gliss": gliss, "arp": arp}, room="line", wet=0.5, onset_at_zero=True,
                  notes="descending Shepard-Risset glissando (1 octave / 5 s, center 330 Hz), descending Shepard "
                        "arpeggio B A F# E D at 8/s right to left, room line 0.5")


# ── § 4.8 Pointland ─────────────────────────────────────────────────────────────────────────

POINT_CYCLES = 17620
"""D5 quantized so that the 30 s loop holds exactly 17,620 cycles: f = 587.3333 Hz."""


def _point_tone(period: float, n: int) -> np.ndarray:
    """The Point's tone: f, 2f at −34 dB, 3f at −40 dB, amplitude breathing ±6 % over 15 s."""
    L = samples(period)
    tone = sum(_db(db) * np.sin(cycle_phase(POINT_CYCLES * k, L, n)) for k, db in ((1, 0.0), (2, -34.0), (3, -40.0)))
    return tone * (1.0 + 0.06 * _loop_lfo(period, 15.0, n))


def build_bed_point() -> Render:
    """One held tone, the theme's last note (30 s loop), § 4.8: f = 17620/30 = 587.3333 Hz with
    2f at −34 dB and 3f at −40 dB, amplitude breathing ±6 % (±0.5 dB) over 15 s; no vibrato, no
    reverb, no stereo difference (the Point has no extent)."""
    name = "bed_point"
    tone = track(name)
    tone.steady(partial(_point_tone, spec(name).seconds))
    return Render(name, {"tone": tone}, room="none", wet=0.0,
                  notes="587.333 Hz (17,620 cycles a loop), 2f -34 dB, 3f -40 dB, breathing +-6 % / 15 s, dry, mono")


# ── § 4.9 the Council, the prison, and the end ──────────────────────────────────────────────

COUNCIL_BELLS = ((0.0, "D2", 0.0), (16.0, "A2", -6.0), (32.0, "D2", -2.0), (48.0, "A2", -8.0))
"""(time, prime, dB) of the low bell strikes."""
COUNCIL_DYADS = ("D3 A3", "Eb3 Bb3", "D3 A3", "C3 G3")
"""The choir's dyads, 16 s each."""


def _council_sub(period: float, phi: float, n: int) -> np.ndarray:
    """The sub: D1 sine (quantized) with D2 at −12 dB, breathing between 0.6 and 1.0 over 32 s."""
    tone = _loop_sine(hz("D1"), period, n) + _db(-12) * _loop_sine(hz("D2"), period, n)
    return tone * (0.8 + 0.2 * _loop_lfo(period, 32.0, n, phi))


def build_bed_council() -> Render:
    """The Hall of the States (D Phrygian, 64 s on a 4-second grid), § 4.9.

    Low bell strikes: 0 s prime D2 (0 dB), 16 s A2 (−6 dB), 32 s D2 (−2 dB), 48 s A2 (−8 dB).
    Choir `u`, 4 voices a note, dyads of 16 s (attack 3 s, release 4 s, vibrato 6 cents):
    `[D3 A3] [Eb3 Bb3] [D3 A3] [C3 G3]`, −8 dB. Sub: D1 sine with D2 at −12 dB, breathing over
    32 s (between 0.6 and 1.0), −14 dB. Room hall (RT60 3.0 s), wet 0.35.
    """
    name = "bed_council"
    period = spec(name).seconds
    bells, voices, sub = track(name), track(name), track(name)
    for t0, nm, db in COUNCIL_BELLS:
        bells.place(bell(hz(nm), 17.0, seed=50 + midi(nm)), t0, gain=_db(db))
    for k, dyad in enumerate(COUNCIL_DYADS):
        for j, nm in enumerate(dyad.split()):
            voices.place(choir(hz(nm), 16.0, "u", voices=4, attack=3.0, release=4.0, vib_cents=6.0, seed=60 + midi(nm)),
                         16.0 * k, pan=(-0.25, 0.25)[j], gain=_db(-8))
    sub.steady(partial(_council_sub, period, rng(name, 1).uniform(0, 2 * np.pi)), gain=_db(-14))
    return Render(name, {"bell": bells, "choir": voices, "sub": sub}, room="hall", wet=0.35, onset_at_zero=True,
                  notes="bells D2 A2 D2 A2 every 16 s, choir u dyads D-A Eb-Bb D-A C-G, sub D1 + D2, hall 0.35")


def build_st_sentence() -> Render:
    """Perpetual imprisonment (8 s), § 4.9: one strike of the low bell D2 and a sine D1 swelling
    (attack 1 s, decay 5 s, −6 dB: a level § 4.9 leaves open); room hall, darker (the high band's
    RT60 1.0 s), wet 0.35."""
    name = "st_sentence"
    n = samples(spec(name).seconds)
    t = t_axis(n)
    bells, sub = track(name), track(name)
    bells.place(bell(hz("D2"), spec(name).seconds, seed=70), 0.0)
    sub.place(np.sin(2.0 * np.pi * hz("D1") * t) * _ramp(t, 0.0, 1.0) * (1.0 - _ramp(t, 1.0, 6.0)), 0.0,
              gain=_db(-6))
    return Render(name, {"bell": bells, "sub": sub}, room=ROOMS["hall"].but(rt_high=1.0), wet=0.35,
                  notes="low bell D2 + sine D1 swelling 1 s, decaying 5 s; dark hall (high RT 1.0 s)")


PRISON_LINE = ("A3:q D4:q E4:q | F4:h. | r:h. | r:h. | E4:q D4:q C4:q | A3:h. | r:h. | r:h. | "
               "Bb3:q A3:q G3:q | A3:h. | r:h. | r:h. | D4:h E4:q | F4:h E4:q | D4:h. | r:h.")


def _prison_hum(period: float, n: int) -> np.ndarray:
    """The faint drone: sine D2 with D3 at −10 dB, held (quantized to the loop)."""
    return _loop_sine(hz("D2"), period, n) + _db(-10) * _loop_sine(hz("D3"), period, n)


def build_bed_prison() -> Render:
    """A sparse solo line in a cell (D minor, 3/4, ♩ = 48, 16 bars, 60 s), § 4.9: plucked string
    (brightness 0.3, t60 3.5 s, pluck position 0.2: `_mellow`, with a 12 ms onset and low-crest
    seeds), 0 dB, pan −0.1; a faint drone, sine D2 with D3 at −10 dB, held (−26 dB). Room cell
    (RT60 0.9 s, strong early reflections), wet 0.3."""
    name = "bed_prison"
    period = spec(name).seconds
    spb = 60.0 / 48.0
    line, hum = track(name), track(name)
    for ev in _events(PRISON_LINE, "3/4"):
        m = ev.pitches[0]
        line.place(_mellow(m, 5.0, MELLOW_SEEDS[notation_name(m)]), ev.start * spb, pan=-0.1)
    hum.steady(partial(_prison_hum, period), gain=_db(-26))
    return Render(name, {"line": line, "drone": hum}, room="cell", wet=0.3, onset_at_zero=True,
                  notes="plucked solo line (bright 0.3, t60 3.5 s, pos 0.2), faint D2 + D3 sine drone, cell 0.3")


CLOUD_DYADS = ("D3 A3", "Bb2 F3", "G2 D3", "A2 E3")
CLOUD_BASS = ("D2", "Bb1", "G1", "A1")
CLOUD_HEADS = ((3, "A4:q D5:q E5:q | F5:h r:q"), (15, "A4:q D5:q E5:q | r:h."))
"""(first bar, 0-based; notes): bars 4 and 5, and bars 16 and 17 (the head left unresolved)."""


def build_bed_cloud() -> Render:
    """Life under a cloud (D minor, 3/4, ♩ = 56, 24 bars, 77.143 s), § 4.9.

    Pad, open fifths, 6 bars each, dark (low-pass breathing 300 to 800 Hz, 38.6 s period; attack
    2.5 s, release 3 s), 0 dB; bass pluck on the first bar of each dyad (t60 5 s, brightness 0.3),
    −8 dB; the music box, distant (low-passed at 3 kHz, wet 0.6, −10 dB) in bars 4 and 5 and in
    bars 16 and 17. Room parlor, wet 0.35.
    """
    name = "bed_cloud"
    period = spec(name).seconds
    spb = 60.0 / 56.0
    bar = 3 * spb
    six = 6 * bar
    pads, bass, mbox = track(name), track(name), track(name)
    _filter(pads, breathing_lowpass(300.0, 800.0, ensure_period(period, 38.6)))
    _filter(mbox, _lowpass(3000.0))
    for k, dyad in enumerate(CLOUD_DYADS):
        for j, nm in enumerate(dyad.split()):
            pads.place(_pad(hz(nm), six, 2.5, 3.0, 90 + midi(nm)), k * six, pan=(-0.25, 0.25)[j])
        bass.place(pluck(hz(CLOUD_BASS[k]), 6.0, t60=5.0, bright=0.3, seed=95 + k), k * six, pan=-0.1, gain=_db(-8))
    human = rng(name, 1)
    for first, text in CLOUD_HEADS:
        for i, ev in enumerate(_events(text, "3/4")):
            mbox.place(_mbox(ev.pitches[0], seed=i % 3), first * bar + ev.start * spb + human.uniform(-0.006, 0.006),
                       pan=0.3, gain=_db(-10))
    return Render(name, {"pads": pads, "bass": bass, "mbox": mbox}, room="parlor", wet=0.35,
                  sends={"mbox": ("parlor", 0.6)}, onset_at_zero=True,
                  notes="dark open-fifth pads D-A Bb-F G-D A-E (LP 300-800 Hz), bass plucks, distant music-box "
                        "heads in bars 4-5 and 16-17, parlor 0.35")


def build_st_lost() -> Render:
    """The Cube he cannot see (4 s), § 4.9: celesta `D4:e A4:e E5:e r:e r:q` at ♩ = 84 (the Space
    motif without its last note) over a faint wide pad, the wide chord of `st_higher` without its
    third (`[D2 A2 E4 A4 D5]`, −16 dB, low-passed at 1.4 kHz) that fades before it resolves.
    Room space, wet 0.4."""
    name = "st_lost"
    cel, pads = track(name), track(name)
    _filter(pads, _lowpass(1400.0))
    for i, ev in enumerate(_events("D4:e A4:e E5:e r:e r:q", "3/4")):
        cel.place(_cel(ev.pitches[0], seed=i), ev.start * 60.0 / 84.0, pan=-0.3 + 0.3 * i)
    wide = ("D2", "A2", "E4", "A4", "D5")
    for j, nm in enumerate(wide):
        pads.place(_pad(hz(nm), 1.1, 0.9, 1.5, 180 + j), 0.0, pan=_spread(j, len(wide)), gain=_db(-16))
    return Render(name, {"celesta": cel, "pads": pads}, room="space", wet=0.4,
                  notes="celesta D4 A4 E5 (the motif without its A5) over a faint wide pad D2 A2 E4 A4 D5 that "
                        "fades by 2.6 s, space 0.4")


FINALE_START = ("D3", "A3", "D3", "A3", "A3", "A3")
FINALE_VOID = ("D2", "A2", "E3", "A3", "D4", "E4")
"""The six pad voices, from the dyad outward to the void chord (the titles' collapse reversed)."""


def build_finale() -> Render:
    """The last shot, the dimensions in reverse (feature, 45 s), § 4.9.

    1. 0 to 4 s: the last note of `bed_prison`, A3, rings (plucked string; room cell).
    2. 2 to 16 s: a pad dyad `[D3 A3]` fades in (3 s) and its six voices glide outward over 8 s
       (cosine, 5 to 13 s) into the void chord `[D2 A2 E3 A3 D4 E4]`, with choir `u` on the
       upper three (the D4 and E4 voices fading in as they leave A3); room space.
    3. 16 to 26 s: the chord collapses into the Lineland drone `[D2 A2]` (crossfade 16 to 20 s)
       and one chanted A3 (2 s from 18 s); room line.
    4. 26 to 36 s: the drone fades out (26 to 30 s) and the D5 tone of `bed_point` fades in
       (2 s, 28 to 30 s); dry.
    5. 36 to 45 s: the tone fades to silence (cosine, 9 s).
    """
    name = "finale"
    n = samples(spec(name).seconds)
    t = t_axis(n)
    pluck_tr, pads, voices, drones, chant, point = (track(name) for _ in range(6))
    pluck_tr.place(_mellow(midi("A3"), 6.0, MELLOW_SEEDS["A3"]), 0.0, pan=-0.1)

    _filter(pads, _lowpass(1200.0))
    for i, (a, b) in enumerate(zip(FINALE_START, FINALE_VOID)):
        bend = glide([(0.0, 1.0), (3.0, 1.0), (11.0, hz(b) / hz(a))])  # times from the pad's start at 2 s
        x = pad(hz(a), 14.0, attack=3.0, release=4.0, seed=190 + i, bend=bend)
        pads.place(x, 2.0, pan=(-0.45, 0.45, -0.25, 0.25, -0.1, 0.1)[i], gain=0.16)
    widen = _ramp(t, 5.0, 13.0)
    for i in (3, 4, 5):
        a, b = FINALE_START[i], FINALE_VOID[i]
        bend = glide([(0.0, 1.0), (3.0, 1.0), (11.0, hz(b) / hz(a))])
        x = choir(hz(a), 14.0, "u", voices=4, attack=3.0, release=4.0, vib_cents=8.0, seed=200 + i, bend=bend)
        if a != b:
            x = _shaped(x, widen, 2.0)
        voices.place(x, 2.0, pan=(0.0, -0.3, 0.3)[i - 3], gain=0.09)

    line_env = _ramp(t, 16.0, 20.0) * (1.0 - _ramp(t, 26.0, 30.0))
    for nm, beat, seed, pan in (("D2", 0.0, 11, -0.1), ("A2", 0.4, 12, 0.1)):
        x = drone(hz(nm), 14.0, beat, 26.667, seed=seed)
        drones.place(_shaped(x, line_env, 16.0), 16.0, pan=pan, gain=FINALE_DRONE)
    chant.place(choir(hz("A3"), 1.75, "a", voices=3, attack=0.05, release=0.25, vib_cents=6.0, seed=210), 18.0,
                gain=FINALE_DRONE * _db(-6))

    point_env = _ramp(t, 28.0, 30.0) * (1.0 - _ramp(t, 36.0, 45.0))
    f = POINT_CYCLES / 30.0
    tone = sum(_db(db) * np.sin(2.0 * np.pi * k * f * t) for k, db in ((1, 0.0), (2, -34.0), (3, -40.0)))
    tone = tone * (1.0 + 0.06 * np.sin(2.0 * np.pi * t / 15.0))
    point.place(tone * point_env, 0.0, gain=FINALE_POINT)

    stems = {"pluck": pluck_tr, "pads": pads, "choir": voices, "drone": drones, "chant": chant, "point": point}
    sends = {"pluck": ("cell", 0.3), "pads": ("space", 0.4), "choir": ("space", 0.4), "drone": ("line", 0.45),
             "chant": ("line", 0.45), "point": ("none", 0.0)}
    return Render(name, stems, sends=sends,
                  notes="A3 rings (cell); dyad D3 A3 widens to the void chord 5-13 s (space); Lineland drone + "
                        "chanted A3 16-30 s (line); D5 tone 28-45 s, dry, fading 36-45 s")


FINALE_DRONE = 0.3
"""The Lineland drone's gain in `finale` (each drone peak 1), set by ear-free measurement so the
line section sits at the loudness of the void chord before it."""
FINALE_POINT = 0.22
"""The Point's gain in `finale`, a little under the drone: the tone is pure and carries."""
