"""Music cue builders A: the Flatland theme and its variations, titles, Part cards, section
cards, and credits (docs/sound.md § 4.2, § 4.3, § 4.10, § 4.11).

The 18 cues `score.OWNER` gives to this module, one module-level `build_<name>() -> Render`
each (`score.builders()` finds them by name; nothing else is registered):

- the variations of § 4.3, seamless loops: `bed_plane`, `bed_home`, `bed_women`, `bed_iso`,
  `bed_circles`, `bed_irreg`;
- § 4.10: `titles` (the theme heard whole), `st_title`, `part_one`, `part_two`, `credits`;
- the seven section cards of § 4.11: `card_flat`, `card_color`, `card_line`, `card_stranger`,
  and `card_space`, `card_point`, `card_late` (described in § 4.7 to § 4.9).

Kind, period or length, level, and hit come from `flatland.music.CUES` (`score.spec(name)`). A
builder returns dry stems and their room; `score.process` adds the reverb (circularly for
loops), band-limits, compresses, normalizes to −20 LUFS, and limits (§ 5.7, § 5.8), and
`tools/render_score.py` writes `music/<name>.flac` and runs the checks of § 9. Levels in § 4
are dB re the cue's main voice (`db(x)` is the gain); every instrument note peaks at 1.

Shared material
    `theme` places any bars of the Flatland theme as arranged in § 4.2 (melody, bass, dyad
    plucks, pad); `line` places any score string on the music box or the celesta with the
    theme's humanization; `held` caches repeated pad notes; `curve` draws gain envelopes;
    `point_tone`, `low_tone`, `glass`, `thump`, `noise_hit`, and `shimmer` are the recurring
    sounds (Pointland, the Stranger's presence, the drums, the title's sparkle).

Choices where § 4 is silent (also noted where they are made)
    - Pads always pass a low-pass on their bus (§ 5.2 "a slow filter"): `bed_home` 450 to
      1200 Hz breathing, `bed_irreg` 350 to 900 Hz (the cues `bed_plane` and the theme state
      theirs); pad notes in the beds re-attack per chord, as in the theme.
    - Unstated pluck settings: `bed_home` bass t60 3.0 s, brightness 0.3; `bed_irreg` bass
      t60 2.0 s, brightness 0.3. "N ms decay" of a noise drum is the time constant of its
      exponential (`bed_iso`'s brush, the credits' snare).
    - A chord "at 0 dB" of N pad voices puts each voice at −10·log10(N) dB (`bed_space`
      material in `credits` and `card_space`), so the celesta melody at −4 dB stays audible;
      dyads keep the per-note level of the theme.
    - `part_one`: from 10 s the A2 of `[A2 E3]` glides up to A3 (cosine, 1.5 s) while the E3
      fades, so the phrase ends on the single A3 that the cue sheet holds in the section pause.
    - `credits`: section 5 is the second strain played twice (2 × 17.14 s), because § 4.10 gives
      it the window 2:15 to 2:50, and the second pass ends in D major. Section 1 ends on the
      theme's final D (bass and held fifth, as in `titles`), which bridges the 1.7 s before
      Spaceland; the Lineland drone starts 1.6 s before 1:48, under Color's last bar (A major,
      which it resolves), where there was a second of silence.
    - Spaceland in `credits` and `card_space` is rebuilt here from the tables of § 4.7 (the
      bar-8 A7sus4 and A7 share their common tones); `bed_space` itself is `cues_b`'s.
    - Levels § 4 does not give (`st_title`, `part_one`, `part_two`, the cards' extra voices,
      the credits' sections) were set by measuring each part's loudness; see the constants.
    - Peaks: the true-peak limiter costs 15 to 25 s of CPU on a 60 s bed when it acts, so the
      cues keep their peak-to-loudness ratio under its threshold (18.9 dB): the muted music
      box of `bed_iso` has a 10 ms attack and its ostinato a 3 ms one, the march and thump sit
      3 and 5 ms after the downbeat, and `card_late`'s plucks have a 4 ms attack.

Deviations, with reasons
    - Speed (the score's budget is 10 minutes in one process, § 5.10): the beds' held hum and
      pad are rendered over a sub-period that divides the loop (24 s of `bed_women`'s 72 s,
      25 s of `bed_irreg`'s 100 s) and tiled, which is exactly periodic; the pad buses of the
      long loops are centered (one STFT channel) and filtered with a 2048-sample hop (the
      breathing period is 20 to 50 s); pad notes are cached (`held`); harp and celesta notes
      of the Spaceland material take one seed a pitch, so repeats come from the engine's cache;
      `titles`' void and choir stems are 30 s long (the pipeline pads one-shot stems with
      zeros), which leaves the file bit-identical.
    - Memory (`credits`, 180 s): each section is rendered on its own short tracks and given
      its room here (`room_tail`: `dry + wet × (x ⊛ IR)` with the engine's own impulse response,
      the same arithmetic as `score.process`), then summed into one stem with room "none".
      Five full-length per-room stems would hold about 0.7 GB before the pipeline's FFTs.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from flatland.synth import SR, Render, rng
from flatland.synth.dsp import (
    Track,
    band_noise,
    breathing_lowpass,
    ensure_period,
    fast_len,
    samples,
    sweep_lowpass,
    t_axis,
)
from flatland.synth.instruments import (
    bell,
    celesta,
    choir,
    choir_steady,
    drone,
    glide,
    music_box,
    pad,
    pad_steady,
    pluck,
)
from flatland.synth.notation import hz, midi, parse, tied, total_beats
from flatland.synth.reverb import reverb, synth_ir
from flatland.synth.score import spec, track

# ── shared helpers ──────────────────────────────────────────────────────────────────────────


def db(level: float) -> float:
    """A level in dB as a linear gain, `10^(dB/20)`."""
    return 10.0 ** (level / 20.0)


def spread(voices: int) -> float:
    """The per-voice level, in dB, of a chord of `voices` voices heard at 0 dB: −10·log10(N)."""
    return -10.0 * float(np.log10(max(1, voices)))


@lru_cache(maxsize=64)
def held(f0: float, dur: float, attack: float = 1.2, release: float = 2.0, seed: int = 0) -> np.ndarray:
    """A pad note (`instruments.pad`), cached per process.

    The engine caches plucked and struck notes but not pads, and a bed repeats the same dyad
    notes many times; the same arguments return the same read-only array. Builders clear the
    cache when they finish (`held.cache_clear()`), so it never holds more than one cue's notes.

    Args:
        f0: Frequency in Hz.
        dur: Hold time in seconds (the release starts there).
        attack: Attack in seconds.
        release: Release in seconds.
        seed: Seed of the oscillators' start phases.

    Returns:
        The note, `dur + release` seconds, peak 1.
    """
    return pad(f0, dur, attack=attack, release=release, seed=seed)


def curve(t: np.ndarray, points: Sequence[tuple[float, float]]) -> np.ndarray:
    """A gain envelope through `(time, gain)` points with cosine segments, constant outside.

    Args:
        t: Sample times in seconds, ascending.
        points: `(time, gain)` pairs with ascending times.

    Returns:
        The gains at `t`.
    """
    ts = [float(p[0]) for p in points]
    gs = [float(p[1]) for p in points]
    t = np.asarray(t, dtype=np.float64)
    out = np.full(len(t), gs[0])
    for k in range(len(ts) - 1):
        a, b = np.searchsorted(t, [ts[k], ts[k + 1]])
        if b > a:
            u = (t[a:b] - ts[k]) / max(ts[k + 1] - ts[k], 1e-12)
            out[a:b] = gs[k] + (gs[k + 1] - gs[k]) * (0.5 - 0.5 * np.cos(np.pi * u))
        out[b:] = gs[k + 1]
    return out


def soft(x: np.ndarray, seconds: float) -> np.ndarray:
    """A copy of a note with a linear attack over its first `seconds`: a softer pluck, whose
    first period no longer carries the note's highest peak (this keeps a cue's peak-to-loudness
    ratio under the limiter's threshold, see `build_bed_iso`)."""
    y = np.array(x, dtype=np.float64)
    k = min(len(y), samples(seconds))
    y[:k] *= np.linspace(0.0, 1.0, k, endpoint=False)
    return y


def tile(x: np.ndarray) -> Callable[[int], np.ndarray]:
    """A steady generator for `Track.steady` from one sub-period of a loop: x repeated to n
    samples. Exactly periodic in the loop when len(x) divides its period."""
    return lambda n: np.resize(x, n)


STRUCK: dict[str, Callable[..., np.ndarray]] = {"music_box": music_box, "celesta": celesta}
"""The struck instruments `line` plays: `fn(f0, dur, t60=None, seed=0)`."""


def line(tr: Track, text: str, at: float, bpm: float, *, name: str, k: int, meter: str | float | None = "3/4",
         voice: str = "music_box", pan: float = 0.25, gain: float = 0.0, human: float = 0.006,
         velocity: float = 0.1, transpose: int = 0, ring: float = 2.5, t60: float | None = None, seed: int = 0,
         cents: Callable[[int], float] | None = None, attack: float = 0.0) -> float:
    """Place a passage typed in the notation of § 4.1 on the music box or the celesta.

    Onsets at `at + beat × 60/bpm`, humanized as in the theme: the first note exact, the others
    moved by a seeded ±`human` seconds, every note's gain scaled by a seeded 1 ± `velocity`.

    Args:
        tr: The track to write into.
        text: The passage (bars are checked against `meter`).
        at: Time of the passage's first beat, seconds.
        bpm: Tempo in quarter notes a minute.
        name: The cue's name, for its random streams.
        k: The random stream (`rng(name, k)`); the same k repeats the same humanization.
        meter: The meter the bars must sum to ("3/4", "7/8", ...), None for a free passage.
        voice: "music_box" or "celesta".
        pan: Pan of every note.
        gain: Level in dB.
        human: Largest onset shift in seconds.
        velocity: Largest relative gain change.
        transpose: Semitones added to every pitch.
        ring: Seconds each note's array runs past its written length (it decays by itself).
        t60: The instrument's decay (None: its default, scaled with pitch).
        seed: Base of the notes' seeds (three variants a pitch, cached by the engine).
        cents: Detuning in cents of the i-th note, or None.
        attack: A softer attack in seconds (`soft`), 0 for the instrument's own.

    Returns:
        The time where the passage ends (its rests included).
    """
    play = STRUCK[voice]
    spb = 60.0 / bpm
    r = rng(name, k)
    g = db(gain)
    for i, ev in enumerate(tied(parse(text, meter))):
        jitter = 0.0 if i == 0 else float(r.uniform(-human, human))
        vel = float(r.uniform(1.0 - velocity, 1.0 + velocity))
        for p in ev.pitches:
            f = hz(p + transpose) * (2.0 ** (cents(i) / 1200.0) if cents is not None else 1.0)
            note = play(f, ev.length * spb + ring, t60=t60, seed=seed + 3 * p + i % 3)
            if attack > 0.0:
                note = soft(note, attack)
            tr.place(note, max(0.0, at + ev.start * spb + jitter), pan=pan, gain=g * vel)
    return at + total_beats(text) * spb


def room_tail(x: np.ndarray, room_name: str, wet: float) -> np.ndarray:
    """`x + wet × (x ⊛ IR)` with the room's whole tail: x is extended by the impulse response's
    length first. The same arithmetic as `score.process` for one stem, used where a long cue
    is assembled from sections (see the module docstring)."""
    if room_name == "none" or wet == 0.0:
        return x
    y = np.concatenate([x, np.zeros((len(synth_ir(room_name)), 2))])
    return y + reverb(y, room_name, wet)


# ── the Flatland theme (§ 4.2) ──────────────────────────────────────────────────────────────

THEME_BPM = 84.0
THEME_MELODY = (
    "A4:q D5:q E5:q | F5:h E5:e D5:e | C5:q A4:q Bb4:q | A4:h. | "
    "A4:q D5:q E5:q | F5:h G5:e A5:e | G5:q E5:q C#5:q | D5:h. | "
    "C5:q F5:q A5:q | G5:h F5:e E5:e | F5:q D5:q Bb4:q | C5:h. | "
    "A4:q D5:q E5:q | F5:q E5:q D5:q | E5:h C#5:q | D5:h."
)
THEME_HARMONY = (
    ("D2", "F3 A3"), ("Bb1", "D3 F3"), ("A1", "C3 F3"), ("A1", "C#3 E3"),
    ("D2", "F3 A3"), ("Bb1", "D3 F3"), ("A1", "C#3 G3"), ("D2", "F3 A3"),
    ("F2", "A3 C4"), ("E2", "G3 C4"), ("Bb1", "F3 Bb3"), ("C2", "E3 Bb3"),
    ("D2", "F3 A3"), ("Bb1", "G3 D4"), ("A1", "C#3 G3"), ("D2", "F3 A3"),
)
"""One chord a bar: the bass on beat 1, the dyad on beats 2 and 3 (and held by the pad)."""

THEME_LEVELS = {"melody": 0.0, "bass": -6.0, "dyads": -13.0, "pad": -24.0}
"""dB re the music box (§ 4.2, "relative levels before normalization")."""

THEME_VOICES = ("melody", "bass", "dyads", "pad")
"""The parts of the arrangement, as `theme(voices=...)` names them."""


@dataclass
class ThemeParts:
    """The four stems the theme writes into. Make them with `theme_parts`.

    Two fields may hold the same `Track` (the parts then share a stem), and a part that
    `theme(voices=...)` leaves out may be None.
    """

    melody: Track | None
    bass: Track | None
    dyads: Track | None
    pad: Track | None

    def stems(self) -> dict[str, Track]:
        """The parts as a stem dictionary (fields left as None are omitted)."""
        out = {"melody": self.melody, "bass": self.bass, "dyads": self.dyads, "pad": self.pad}
        return {k: v for k, v in out.items() if v is not None}


def theme_parts(name: str, *, tail: float = 8.0, seconds: float | None = None) -> ThemeParts:
    """Four tracks sized for the cue `name` (or `seconds` long, one-shots), the pad with the
    theme's breathing low-pass (400 to 1100 Hz, a 20 s period)."""
    if seconds is None:
        parts = ThemeParts(*(track(name, tail=tail) for _ in range(4)))
    else:
        parts = ThemeParts(*(Track(seconds, tail=tail) for _ in range(4)))
    parts.pad.filter(breathing_lowpass(400.0, 1100.0, 20.0))
    return parts


def theme(parts: ThemeParts, at: float, *, name: str = "theme", bars: Iterable[int] = range(16),
          bpm: float = THEME_BPM, final_major: bool = False, gain: float = 0.0,
          voices: Collection[str] = THEME_VOICES, pan: float = 0.25) -> float:
    """Place bars of the Flatland theme, as arranged in § 4.2, starting at `at` seconds.

    Melody on the music box (pan +0.25, onsets humanized by a seeded ±6 ms, the first note of
    the passage exact); bass pluck on beat 1 (t60 3.5 s, brightness 0.35, −6 dB); dyad plucks
    on beats 2 and 3 (t60 1.4 s, brightness 0.45, pluck position 0.22, pans −0.35 and −0.15, 6 ms
    late, −13 dB); a pad on the bar's dyad held through the bar (attack 0.8 s, release 1.5 s,
    −24 dB). Levels in `THEME_LEVELS`, all moved by `gain` dB.

    Args:
        parts: Where to write (see `theme_parts`).
        at: Time of the first bar placed, seconds.
        name: The cue's name, for its random streams.
        bars: Which bars (0 to 15), consecutive; they are placed one after another from `at`.
        bpm: Tempo (♩), 84 in the theme.
        final_major: The last bar in D major (`F#3 A3` over D2), as in `credits`.
        gain: dB added to every part.
        voices: The parts to place, of "melody", "bass", "dyads", "pad" (the beds' theme heads
            and the Part cards take the melody alone).
        pan: Pan of the melody.

    Returns:
        The time where the passage ends.
    """
    bars = list(bars)
    spb = 60.0 / bpm
    first = bars[0]
    g = {k: 10.0 ** ((v + gain) / 20.0) for k, v in THEME_LEVELS.items()}
    if "melody" in voices:
        human = rng(name, 101)
        events = [e for e in parse(THEME_MELODY, "3/4") if int(e.start // 3) in bars]
        for i, ev in enumerate(events):
            bar = int(ev.start // 3)
            f = hz(ev.pitches[0])
            t = at + (ev.start - 3 * first) * spb
            jitter = 0.0 if i == 0 else human.uniform(-0.006, 0.006)
            velocity = human.uniform(0.9, 1.1)
            note = music_box(f, ev.length * spb + 2.5, seed=ev.pitches[0] * 3 + bar % 3)
            parts.melody.place(note, max(0.0, t + jitter), pan=pan, gain=g["melody"] * velocity)
    for k, bar in enumerate(bars):
        bass, dyad = THEME_HARMONY[bar]
        if final_major and k == len(bars) - 1:
            bass, dyad = "D2", "F#3 A3"
        t0 = at + 3 * k * spb
        if "bass" in voices:
            parts.bass.place(pluck(hz(bass), 3.5, t60=3.5, bright=0.35, seed=200 + midi(bass) % 5),
                             t0, pan=-0.1, gain=g["bass"])
        if "dyads" in voices:
            for beat in (1, 2):
                for j, nm in enumerate(dyad.split()):
                    x = pluck(hz(nm), 1.6, t60=1.4, bright=0.45, pos=0.22, seed=300 + 2 * j + beat)
                    parts.dyads.place(x, t0 + beat * spb + 0.006, pan=-0.35 + 0.2 * j, gain=g["dyads"])
        if "pad" in voices:
            for nm in dyad.split():
                parts.pad.place(held(hz(nm), 3 * spb, 0.8, 1.5, 400 + midi(nm)), t0, pan=0.0, gain=g["pad"])
    return at + 3 * len(bars) * spb


# ── recurring sounds ────────────────────────────────────────────────────────────────────────

POINT_HZ = 17620.0 / 30.0
"""The Pointland tone, D5 quantized to whole cycles in `bed_point`'s 30 s (587.333 Hz, § 4.8)."""


def point_tone(dur: float, *, breathe: float = 0.06) -> np.ndarray:
    """The Pointland tone (§ 4.8): f = 587.333 Hz, 2f at −34 dB, 3f at −40 dB, amplitude
    breathing ±6 % with a 15 s period, no stereo difference. Mono, starts at phase 0, peak 1."""
    t = t_axis(samples(dur))
    w = 2.0 * np.pi * POINT_HZ * t
    x = np.sin(w) + db(-34.0) * np.sin(2.0 * w) + db(-40.0) * np.sin(3.0 * w)
    x *= 1.0 + breathe * np.sin(2.0 * np.pi * t / 15.0)
    return x / np.max(np.abs(x))


def low_tone(dur: float) -> np.ndarray:
    """The low tone of `bed_presence` (§ 4.6): a D2 sine with A2 at −6 dB. Mono, peak 1."""
    t = t_axis(samples(dur))
    x = np.sin(2.0 * np.pi * hz("D2") * t) + db(-6.0) * np.sin(2.0 * np.pi * hz("A2") * t)
    return x / np.max(np.abs(x))


GLASS = (("D6", -0.5, 16.0), ("E6", 0.2, 21.333), ("A6", 0.6, 32.0))
"""The glass cluster of `bed_presence` (§ 4.6): note, pan and amplitude period (seconds)."""


def glass(name: str, k: int, dur: float, *, rate: float = 1.0) -> np.ndarray:
    """The glass cluster (§ 4.6): sines at D6, E6, A6, each with amplitude
    `0.5 + 0.5 sin(2π t·rate/P + φ)` (seeded φ), panned −0.5, +0.2, +0.6. Stereo, peak 1.

    Args:
        name: The cue's name, for the phases.
        k: The random stream.
        dur: Length in seconds.
        rate: Speed of the amplitude modulation (8 makes the bed's slow periods shimmer
            within a short card).
    """
    t = t_axis(samples(dur))
    r = rng(name, k)
    out = np.zeros((len(t), 2))
    for nm, pan, period in GLASS:
        amp = 0.5 + 0.5 * np.sin(2.0 * np.pi * t * rate / period + r.uniform(0.0, 2.0 * np.pi))
        x = amp * np.sin(2.0 * np.pi * hz(nm) * t + r.uniform(0.0, 2.0 * np.pi))
        theta = (pan + 1.0) * np.pi / 4.0
        out[:, 0] += np.cos(theta) * x
        out[:, 1] += np.sin(theta) * x
    return out / np.max(np.abs(out))


def thump(name: str, k: int) -> np.ndarray:
    """The drum thump of `bed_iso` (§ 4.3): a pluck at 55 Hz (brightness 0.05, t60 0.18 s)
    plus a 2 ms click of Hann-windowed noise. Mono, peak 1."""
    x = np.array(pluck(55.0, 0.45, t60=0.18, bright=0.05, seed=950))
    nc = samples(0.002)
    click = rng(name, k).standard_normal(nc) * np.hanning(nc)
    x[:nc] += 0.5 * click / np.max(np.abs(click))
    return x / np.max(np.abs(x))


def noise_hit(name: str, k: int, lo: float, hi: float, decay: float, *, length: float = 0.5) -> np.ndarray:
    """A noise drum (brush, snare, tick): band noise lo to hi Hz with an exponential decay of
    time constant `decay` seconds and a 1 ms attack. Mono, peak 1."""
    n = samples(length)
    t = t_axis(n)
    x = band_noise(n, lo, hi, rng=rng(name, k)) * np.exp(-t / decay)
    x *= np.clip(t / 0.001, 0.0, 1.0)
    x[-samples(0.01):] *= np.linspace(1.0, 0.0, samples(0.01))
    return x / np.max(np.abs(x))


SHIMMER_HZ = (7100.0, 8900.0, 11200.0)
"""The resonances of `st_title`'s shimmer (§ 4.10)."""


def shimmer(name: str, k: int, dur: float, *, t60: float = 3.0, burst: float = 0.06) -> np.ndarray:
    """Noise 6 to 12 kHz through three resonances (7.1, 8.9, 11.2 kHz) ringing with `t60`
    (§ 4.10): a short noise burst per channel convolved with the resonators' impulse response.
    Stereo, peak 1."""
    n = samples(dur)
    t = t_axis(n)
    ir = sum(np.sin(2.0 * np.pi * f * t) for f in SHIMMER_HZ) * np.exp(-6.9078 * t / t60)
    nb = samples(burst)
    size = fast_len(n + nb)
    spectrum = np.fft.rfft(ir, size)
    r = rng(name, k)
    channels = []
    for _ in range(2):
        x = band_noise(nb, 6000.0, 12000.0, rng=r) * np.exp(-t[:nb] / (burst / 4.0))
        channels.append(np.fft.irfft(np.fft.rfft(x, size) * spectrum, size)[:n])
    y = np.stack(channels, axis=1)
    return y / np.max(np.abs(y))


# ── the title sequence (§ 4.10), the finished example ───────────────────────────────────────

VOID_CHORD = ("D2", "A2", "E3", "A3", "D4", "E4")
VOID_TARGET = ("D3", "A3", "D3", "A3", "A3", "A3")
"""The void chord (no third) and where each voice glides in the collapse."""


def build_titles() -> Render:
    """The title sequence (70 s; the theme enters at the hit, 22.0 s).

    1. 0 to 14 s, the void: the chord `[D2 A2 E3 A3 D4 E4]` (neither minor nor major) on pads
       fading in over 6 s through a low-pass opening from 400 to 1200 Hz, choir `u` on
       `A3 D4 E4`; room "space".
    2. 14 to 22 s, the collapse: the voices glide (cosine, 8 s) to the dyad `[D3 A3]`; the
       choir thins to A3.
    3. 22.0 s: the Flatland theme, 16 bars at ♩ = 84 (34.29 s), over the held dyad, which
       follows the theme's dyads from bar 1; room "parlor".
    4. 56.3 s: the final D (bass pluck D2, music box D5, the held open fifth); tail to 70 s.
    """
    name = "titles"
    hold, release = 23.0, 2.5

    # the void and its voices end at 25.5 s: 30 s stems (the pipeline pads one-shot stems with
    # zeros) halve the stereo STFT's work and give the same file, bit for bit
    void = Track(30.0, tail=0.0)
    void.filter(sweep_lowpass((0.0, 14.0), (400.0, 1200.0)))
    for i, (start, end) in enumerate(zip(VOID_CHORD, VOID_TARGET)):
        bend = glide([(0.0, 1.0), (14.0, 1.0), (22.0, hz(end) / hz(start))])
        x = pad(hz(start), hold, attack=6.0, release=release, seed=40 + i, bend=bend)
        void.place(x, 0.0, pan=(-0.45, 0.45, -0.25, 0.25, -0.1, 0.1)[i], gain=0.16)

    voices = Track(30.0, tail=0.0)
    t = np.arange(round((hold + release) * 48000)) / 48000
    thin = np.clip((t - 14.0) / 8.0, 0.0, 1.0)
    thin = 0.5 + 0.5 * np.cos(np.pi * thin)  # 1 until 14 s, 0 from 22 s
    for i, nm in enumerate(("A3", "D4", "E4")):
        bend = glide([(0.0, 1.0), (14.0, 1.0), (22.0, hz("A3") / hz(nm))])
        x = choir(hz(nm), hold, "u", voices=4, attack=6.0, release=release, vib_cents=8.0, seed=60 + i, bend=bend)
        if nm != "A3":
            x = x * thin[: len(x)]
        voices.place(x, 0.0, pan=(0.0, -0.3, 0.3)[i], gain=0.09)

    parts = theme_parts(name)
    end = theme(parts, 22.0, name=name)
    spb = 60.0 / THEME_BPM
    parts.bass.place(pluck(hz("D2"), 8.0, t60=5.0, bright=0.3, seed=777), end, pan=-0.1, gain=10 ** (-6 / 20))
    parts.melody.place(music_box(hz("D5"), 8.0, seed=778), end + 0.004, pan=0.25, gain=10 ** (-3 / 20))
    for j, nm in enumerate(("D3", "A3")):
        parts.pad.place(pad(hz(nm), 4 * spb, attack=1.0, release=7.0, seed=790 + j), end, gain=10 ** (-20 / 20))
    held.cache_clear()

    stems = {"void": void, "voices": voices, **parts.stems()}
    sends = {"void": ("space", 0.4), "voices": ("space", 0.4)}
    return Render(name, stems, room="parlor", wet=0.22, sends=sends,
                  notes="void chord 0-14 s, collapse 14-22 s, theme 22.0-56.3 s, final D, tail to 70 s")


# ── § 4.3 the variations: bed_plane ─────────────────────────────────────────────────────────

PLANE_BPM = 72.0
PLANE_DYADS = (("D3", "A3"), ("Bb2", "F3"), ("F3", "C4"), ("A2", "E3"))
PLANE_ROOTS = ("D2", "Bb1", "F2", "A1")
PLANE_CELESTA = ("D5", "F5", "G5", "A5", "C6", "D6")
PLANE_HEADS = (8, 24)
"""First bars (0-based) of the theme head: bars 9 to 12 and 25 to 28."""


def build_bed_plane() -> Render:
    """The default bed of monochrome Flatland (D minor, 3/4, ♩ = 72, 32 bars, 80.000 s).

    Pad dyads of 4 bars `[D3 A3] [Bb2 F3] [F3 C4] [A2 E3]`, twice (attack 2.5 s, release 3 s,
    breathing low-pass 350 to 900 Hz, 40 s, −18 dB); a bass pluck every 2 bars on the dyad's
    root a register lower (t60 4 s, brightness 0.3, −8 dB); the theme head on the music box in
    bars 9 to 12 and 25 to 28 (0 dB, pan +0.3); a sparse celesta outside the head's bars, one of
    `D5 F5 G5 A5 C6 D6` every 5 to 9 beats (t60 2.2 s, pans within ±0.6, −10 dB); room parlor,
    wet 0.25.
    """
    name = "bed_plane"
    period = spec(name).seconds
    spb = 60.0 / PLANE_BPM
    bar = 3.0 * spb
    pads = track(name)
    pads.filter(breathing_lowpass(350.0, 900.0, ensure_period(period, 40.0)), hop=2048)
    notes = track(name)
    for g in range(8):
        t0 = 4 * bar * g
        for nm in PLANE_DYADS[g % 4]:
            pads.place(held(hz(nm), 4 * bar, 2.5, 3.0, 500 + midi(nm)), t0, gain=db(-18.0))
        root = PLANE_ROOTS[g % 4]
        for h in range(2):
            notes.place(pluck(hz(root), 4.5, t60=4.0, bright=0.3, seed=520 + h), t0 + 2 * bar * h,
                        pan=-0.1, gain=db(-8.0))
    head = ThemeParts(notes, None, None, None)
    for b0 in PLANE_HEADS:
        theme(head, b0 * bar, name=name, bars=range(4), bpm=PLANE_BPM, voices=("melody",), pan=0.3)
    # the celesta: every 5 to 9 beats, at least 5 across the seam, never in the head's bars
    r = rng(name, 7)
    blocked = [(3 * b0, 3 * (b0 + 4)) for b0 in PLANE_HEADS]
    first = int(r.integers(0, 5))
    beat = first
    while beat < 96 + first - 5:
        if not any(lo <= beat < hi for lo, hi in blocked):
            nm = PLANE_CELESTA[int(r.integers(len(PLANE_CELESTA)))]
            notes.place(celesta(hz(nm), 3.5, t60=2.2, seed=540 + midi(nm) % 4), beat * spb,
                        pan=float(r.uniform(-0.6, 0.6)), gain=db(-10.0))
        beat += int(r.integers(5, 10))
    held.cache_clear()
    return Render(name, {"pad": pads, "notes": notes}, room="parlor", wet=0.25, onset_at_zero=True,
                  notes="pad fifths 4 bars each, bass every 2 bars, theme head bars 9-12 and 25-28, sparse celesta")


# ── bed_home ────────────────────────────────────────────────────────────────────────────────

HOME_BPM = 66.0
HOME_TUNE = (
    "C5:q F5:q G5:q | A5:h G5:e F5:e | E5:q C5:q D5:q | C5:h. | "
    "C5:q F5:q G5:q | A5:h Bb5:e C6:e | Bb5:q G5:q E5:q | F5:h. | "
    "A4:q D5:q F5:q | F5:h E5:e D5:e | D5:q Bb4:q C5:q | C5:h. | "
    "C5:q F5:q G5:q | A5:q G5:q F5:q | G5:h E5:q | F5:h."
)
HOME_HARMONY = (
    ("F2", "F3 A3"), ("A2", "F3 C4"), ("C2", "E3 G3"), ("C2", "E3 Bb3"),
    ("F2", "F3 A3"), ("Bb1", "D3 F3"), ("C2", "E3 Bb3"), ("F2", "F3 A3"),
    ("D2", "F3 A3"), ("Bb1", "D3 F3"), ("G2", "F3 Bb3"), ("C2", "E3 G3"),
    ("F2", "F3 A3"), ("Bb1", "D3 F3"), ("C2", "E3 Bb3"), ("F2", "F3 A3"),
)
"""One chord a bar: the bass and the dyad (bars 17 to 32 repeat bars 1 to 16)."""
HOME_HEAD = "C5:q F5:q G5:q | A5:h G5:e F5:e"


def build_bed_home() -> Render:
    """The Square's house (F major, 3/4, ♩ = 66, 32 bars, 87.273 s).

    The home tune on the celesta in bars 1 to 16 (0 dB, pan +0.2); bars 17 to 32 keep the
    accompaniment, with the head echoed on the music box at bar 25 (−6 dB). A soft bass pluck
    on beat 1 (−8 dB), plucks on beats 2 and 3 alternating the dyad's lower and upper note
    (brightness 0.35, t60 1.2 s, −14 dB), the dyad held as a warm pad (−16 dB; attack 0.8 s,
    release 1.5 s, low-pass breathing 450 to 1200 Hz over a quarter of the loop); room parlor,
    wet 0.25.
    """
    name = "bed_home"
    period = spec(name).seconds
    spb = 60.0 / HOME_BPM
    bar = 3.0 * spb
    pads = track(name)
    pads.filter(breathing_lowpass(450.0, 1200.0, ensure_period(period, 21.8)), hop=2048)
    notes = track(name)
    line(notes, HOME_TUNE, 0.0, HOME_BPM, name=name, k=1, voice="celesta", pan=0.2)
    line(notes, HOME_HEAD, 24 * bar, HOME_BPM, name=name, k=2, pan=0.25, gain=-6.0)
    for b in range(32):
        root, dyad = HOME_HARMONY[b % 16]
        lo, hi = dyad.split()
        t0 = b * bar
        notes.place(pluck(hz(root), 3.5, t60=3.0, bright=0.3, seed=620 + b % 2), t0, pan=-0.1, gain=db(-8.0))
        notes.place(pluck(hz(lo), 1.5, t60=1.2, bright=0.35, seed=630), t0 + spb, pan=-0.35, gain=db(-14.0))
        notes.place(pluck(hz(hi), 1.5, t60=1.2, bright=0.35, seed=631), t0 + 2 * spb, pan=-0.15, gain=db(-14.0))
        for nm in (lo, hi):
            pads.place(held(hz(nm), bar, 0.8, 1.5, 640 + midi(nm)), t0, gain=db(-16.0))
    held.cache_clear()
    return Render(name, {"pad": pads, "notes": notes}, room="parlor", wet=0.25, onset_at_zero=True,
                  notes="home tune on celesta bars 1-16, echo of the head on music box at bar 25")


# ── bed_women ───────────────────────────────────────────────────────────────────────────────

WOMEN_LINE = (
    "A4:q Bb4:q A4:q | C5:h Bb4:q | A4:h. | r:h. | A4:q Bb4:q C5:q | Bb4:h A4:q | A4:h. | r:h. | "
    "A4:q G#4:q A4:q | Bb4:h A4:q | A4:h. | r:h. | Bb4:q A4:q G#4:q | A4:h r:q | A4:h. | r:h. | "
    "r:h. | r:h. | A4:h. | Bb4:h. | A4:h. | r:h. | r:h. | r:h."
)


def build_bed_women() -> Render:
    """Confinement (D minor, 3/4, ♩ = 60, 24 bars, 72.000 s).

    A celesta line held inside a minor third (0 dB, pan 0); a pendulum of muted plucks every
    dotted quarter, tick A4 (pan −0.35) and tock E4 (pan +0.35), t60 0.09 s, brightness 0.25,
    −12 dB; the Peace-cry hum, choir `m` on `[D3 A3]` held through the loop (4 voices, vibrato
    6 cents, −14 dB); a bass pluck D2 on bars 1, 5, 9, 13, 17, 21 (t60 4 s, brightness 0.25,
    −10 dB); room parlor, wet 0.22.

    The hum is rendered over a third of the loop (24 s) and tiled (exactly periodic).
    """
    name = "bed_women"
    period = spec(name).seconds
    spb = 1.0
    bar = 3.0 * spb
    notes = track(name)
    line(notes, WOMEN_LINE, 0.0, 60.0, name=name, k=1, voice="celesta", pan=0.0)
    for b in range(24):
        notes.place(pluck(hz("A4"), 0.35, t60=0.09, bright=0.25, seed=701), b * bar, pan=-0.35, gain=db(-12.0))
        notes.place(pluck(hz("E4"), 0.35, t60=0.09, bright=0.25, seed=702), b * bar + 1.5 * spb, pan=0.35,
                    gain=db(-12.0))
    for b in (0, 4, 8, 12, 16, 20):
        notes.place(pluck(hz("D2"), 4.5, t60=4.0, bright=0.25, seed=703), b * bar, pan=-0.1, gain=db(-10.0))
    hum = track(name)
    total = samples(period)
    if total % 3:
        raise ValueError(f"{name}: the hum's sub-period must divide the loop ({total} samples)")
    sub = (total // 3) / SR
    for nm, pan, s in (("D3", -0.15, 711), ("A3", 0.15, 712)):
        x = choir_steady(hz(nm), sub, sub, "m", voices=4, vib_cents=6.0, seed=s)
        hum.steady(tile(x), pan=pan, gain=db(-14.0))
    return Render(name, {"notes": notes, "hum": hum}, room="parlor", wet=0.22, onset_at_zero=True,
                  notes="celesta in a minor third, pendulum in hemiola, hum m on D3 A3, bass D2 every 4 bars")


# ── bed_iso ─────────────────────────────────────────────────────────────────────────────────

ISO_BPM = 96.0
ISO_OSTINATO = "D2:e D2:e r:q A1:q | D2:e D2:e F2:q G#2:q | A2:q r:q A1:q | D2:q r:h"
ISO_TURN = "D2:e D2:e r:q A1:q | D2:e D2:e F2:q G#2:q | A2:e A2:e G#2:e A2:e Bb2:q | A2:h."
ISO_MARCH = (
    "A4:q A4:e A4:e D5:q | C#5:h A4:q | Bb4:q A4:q G#4:q | A4:h. | "
    "D5:q D5:e D5:e F5:q | E5:h C#5:q | D5:q Bb4:q G#4:q | A4:h."
)


def build_bed_iso() -> Render:
    """The Isosceles, soldiers and workmen (D minor with G♯, 3/4, ♩ = 96, 32 bars, 60.000 s).

    The ostinato on plucks (brightness 0.6, t60 0.25 s, 0 dB) seven times in bars 1 to 28 and
    its turn in bars 29 to 32; the march on a muted music box (t60 0.6 s, a 10 ms attack, −4 dB,
    pan +0.3) in bars 9 to 16 and 25 to 32; a thump on beat 1 of every bar (−6 dB) and a brush on beat 3
    (noise 1 to 5 kHz, 60 ms decay, −16 dB); room parlor, wet 0.18.
    """
    name = "bed_iso"
    spb = 60.0 / ISO_BPM
    bar = 3.0 * spb
    notes = track(name)
    struck = {p: soft(pluck(hz(p), 0.5, t60=0.25, bright=0.6, seed=800 + p % 3), 0.003)
              for p in {ev.pitches[0] for text in (ISO_OSTINATO, ISO_TURN) for ev in parse(text, "3/4")}}
    for start, text in [(4 * k, ISO_OSTINATO) for k in range(7)] + [(28, ISO_TURN)]:
        for ev in parse(text, "3/4"):
            notes.place(struck[ev.pitches[0]], start * bar + ev.start * spb, pan=-0.05)
    # coincident transients lift the peak-to-loudness ratio past the limiter's threshold (19.7 dB
    # measured; the limiter acts above 18.9 dB and then costs 15 to 25 s of CPU here): the muted
    # music box gets a 10 ms attack (its 17.55x and 6.27x partials die within 30 to 100 ms, so
    # the attack held the peak), the ostinato a 3 ms one, and the march enters 3 ms and the
    # thump strikes 5 ms after the downbeat; 18.4 dB measured
    for b0 in (8, 24):
        line(notes, ISO_MARCH, b0 * bar + 0.003, ISO_BPM, name=name, k=2, pan=0.3, gain=-4.0, t60=0.6, ring=0.6,
             human=0.004, attack=0.010)
    kick = thump(name, 3)
    brushes = [noise_hit(name, 10 + v, 1000.0, 5000.0, 0.06) for v in range(4)]
    for b in range(32):
        notes.place(kick, b * bar + 0.005, gain=db(-6.0))
        notes.place(brushes[b % 4], b * bar + 2 * spb, pan=0.15, gain=db(-16.0))
    return Render(name, {"notes": notes}, room="parlor", wet=0.18, onset_at_zero=True,
                  notes="ostinato with the G# wedge, muted music-box march bars 9-16 and 25-32, thump and brush")


# ── bed_circles ─────────────────────────────────────────────────────────────────────────────

CIRCLES_BPM = 54.0
CIRCLE_DYADS = (("D3", "A3"), ("C3", "G3"), ("Bb2", "F3"), ("A2", "E3"), ("D3", "A3"), ("G2", "D3"))
CIRCLE_FIGURES = (
    (1, "C5:e E5:e G5:e B5:e G5:e E5:e"),
    (3, "A4:e C5:e E5:e G5:e E5:e C5:e"),
    (5, "G4:e B4:e D5:e F5:e D5:e B4:e"),
)
"""The circle figure, one bar repeated over each 4-bar dyad it names (bars 5-8, 13-16, 21-24)."""


def build_bed_circles() -> Render:
    """The Priests (D Dorian, 3/4, ♩ = 54, 24 bars, 80.000 s).

    A chorale of open fifths on choir `u` (4 voices a note, 4 bars each, attack 2 s, release
    3 s, overlapping, 0 dB); the circle figure on the celesta in bars 5 to 8, 13 to 16, and 21 to
    24 (−8 dB, pan sweeping −0.4 to +0.4 over each bar); the low bell D2 on bars 1 and 13
    (−6 dB); room hall, wet 0.35.
    """
    name = "bed_circles"
    spb = 60.0 / CIRCLES_BPM
    bar = 3.0 * spb
    notes = track(name)
    for g, dyad in enumerate(CIRCLE_DYADS):
        for j, nm in enumerate(dyad):
            x = choir(hz(nm), 4 * bar, "u", voices=4, attack=2.0, release=3.0, vib_cents=8.0, seed=900 + midi(nm))
            notes.place(x, 4 * bar * g, pan=(-0.2, 0.2)[j])
    r = rng(name, 2)
    for g, text in CIRCLE_FIGURES:
        figure = parse(text, "3/4")
        for rep in range(4):
            t_bar = (4 * g + rep) * bar
            for ev in figure:
                p = ev.pitches[0]
                at = t_bar + ev.start * spb + float(r.uniform(-0.005, 0.005))
                notes.place(celesta(hz(p), 3.0, seed=910 + p % 3), at, pan=-0.4 + 0.8 * ev.start / 2.5,
                            gain=db(-8.0) * float(r.uniform(0.92, 1.08)))
    for b in (0, 12):
        notes.place(bell(hz("D2"), 14.0, seed=920), b * bar, gain=db(-6.0))
    return Render(name, {"notes": notes}, room="hall", wet=0.35, onset_at_zero=True,
                  notes="choir u chorale of fifths, celesta circle figure, low bell D2 on bars 1 and 13")


# ── bed_irreg ───────────────────────────────────────────────────────────────────────────────

IRREG_BPM = 84.0
"""♪ = 168, so ♩ = 84; a 7/8 bar is 3.5 quarter beats (2.5 s)."""
IRREG_BASS = "D2:q A1:q D2:q."
IRREG_TUNE = "A4:e D5:q E5:e F5:q. | E5:e Eb5:e D5:e C5:q A4:q | Bb4:q A4:e G4:q A4:q | A4:h r:q."
IRREG_CELESTA = ("D5", "Eb5", "F5", "A5")


def build_bed_irreg() -> Render:
    """The Irregulars (D Phrygian, 7/8 as 2+2+3, ♪ = 168, 40 bars, 100.000 s).

    The pad `[D3 A3]` held through the loop with the A3 22 cents flat (−16 dB; low-pass
    breathing 350 to 900 Hz over half the loop); the bass `D2:q A1:q D2:q.` every bar, each
    pluck detuned by a seeded ±12 cents (−6 dB); the theme limping on the music box in bars 1
    to 4 and 21 to 24, each note detuned by ±18 cents (0 dB); a sparse celesta, one of
    `D5 Eb5 F5 A5` every 2 to 4 bars (±18 cents, −12 dB); room parlor, wet 0.25.

    The pad is rendered over a quarter of the loop (25 s) and tiled; the bass's detunings
    repeat every 8 bars, and the music box's second phrase repeats the first's (a box's tines
    stay out of tune the same way), so the engine's note cache serves the repeats.
    """
    name = "bed_irreg"
    period = spec(name).seconds
    spb = 60.0 / IRREG_BPM
    bar = 3.5 * spb
    pads = track(name)
    pads.filter(breathing_lowpass(350.0, 900.0, ensure_period(period, 50.0)), hop=2048)
    total = samples(period)
    if total % 4:
        raise ValueError(f"{name}: the pad's sub-period must divide the loop ({total} samples)")
    sub = (total // 4) / SR
    for nm, cents, s in (("D3", 0.0, 1000), ("A3", -22.0, 1001)):
        x = pad_steady(hz(nm) * 2.0 ** (cents / 1200.0), sub, sub, seed=s)
        pads.steady(tile(x), gain=db(-16.0))
    notes = track(name)
    bass = parse(IRREG_BASS, "7/8")
    detune = rng(name, 3).uniform(-12.0, 12.0, size=(8, len(bass)))
    for b in range(40):
        for i, ev in enumerate(bass):
            f = hz(ev.pitches[0]) * 2.0 ** (detune[b % 8, i] / 1200.0)
            notes.place(pluck(f, 2.5, t60=2.0, bright=0.3, seed=1010 + i), b * bar + ev.start * spb, pan=-0.1,
                        gain=db(-6.0))
    tune_cents = rng(name, 4).uniform(-18.0, 18.0, size=len(parse(IRREG_TUNE, "7/8")))
    for b0 in (0, 20):
        line(notes, IRREG_TUNE, b0 * bar, IRREG_BPM, name=name, k=5, meter="7/8", pan=0.25, human=0.008,
             cents=lambda i: float(tune_cents[i]))
    r = rng(name, 6)
    b = 4 + int(r.integers(0, 2))
    while b < 40:
        if not 20 <= b < 24:  # not under the music box
            nm = IRREG_CELESTA[int(r.integers(len(IRREG_CELESTA)))]
            f = hz(nm) * 2.0 ** (float(r.uniform(-18.0, 18.0)) / 1200.0)
            group = (0.0, 1.0, 2.0)[int(r.integers(3))]  # the start of one of the 2+2+3 groups
            notes.place(celesta(f, 3.0, seed=1020), b * bar + group * spb, pan=float(r.uniform(-0.5, 0.5)),
                        gain=db(-12.0))
        b += int(r.integers(2, 5))
    return Render(name, {"pad": pads, "notes": notes}, room="parlor", wet=0.25, onset_at_zero=True,
                  notes="beating pad fifth, detuned bass and music box in 7/8 (2+2+3), sparse celesta")


# ── § 4.10 st_title ─────────────────────────────────────────────────────────────────────────

TITLE_GLISSANDO = "D4:s E4:s F4:s G4:s A4:s Bb4:s C5:s D5:s E5:s F5:s G5:s A5:s Bb5:s C6:s D6:s"
TITLE_LEVELS = {"glissando": -10.0, "bell": 0.0, "shimmer": -10.0, "bloom": -8.0}
"""dB re the bell (§ 4.10 gives no levels; set so the hit is the loudest moment)."""


def build_st_title() -> Render:
    """The FLATLAND title (6 s, the hit at 0.75 s).

    A music-box glissando on D natural minor, D4 to D6 at 0.05 s a note (0.75 s), sweeping
    from left to right; at the hit the low bell D2, a shimmer (noise 6 to 12 kHz through
    resonances at 7.1, 8.9, and 11.2 kHz, t60 3 s), and a `[D3 A3]` pad bloom (attack 1 s, hold
    3 s, release 2 s, its low-pass opening from 400 to 1600 Hz with the attack); room space,
    wet 0.3.
    """
    name = "st_title"
    c = spec(name)
    length, hit = c.seconds, c.hit
    lv = {k: db(v) for k, v in TITLE_LEVELS.items()}
    gliss = track(name)
    events = parse(TITLE_GLISSANDO)
    for i, ev in enumerate(events):
        t = ev.start * 0.2  # a sixteenth (a quarter beat) every 0.05 s
        gliss.place(music_box(hz(ev.pitches[0]), length - t, seed=1100 + i), t,
                    pan=-0.4 + 0.8 * i / (len(events) - 1), gain=lv["glissando"])
    strike = track(name)
    strike.place(bell(hz("D2"), length - hit, seed=1120), hit, gain=lv["bell"])
    strike.place(shimmer(name, 1, length - hit), hit, gain=lv["shimmer"])
    bloom = track(name)
    bloom.filter(sweep_lowpass((hit, hit + 1.0), (400.0, 1600.0)))
    for j, nm in enumerate(("D3", "A3")):
        bloom.place(pad(hz(nm), 3.0, attack=1.0, release=2.0, seed=1130 + j), hit, pan=(-0.2, 0.2)[j],
                    gain=lv["bloom"])
    return Render(name, {"glissando": gliss, "strike": strike, "bloom": bloom}, room="space", wet=0.3,
                  notes="music-box glissando D4-D6 in 0.75 s, bell D2 and shimmer at 0.75 s, D3 A3 bloom")


# ── part_one ────────────────────────────────────────────────────────────────────────────────

PART_ONE_BPM = 72.0
PART_ONE_PAD = -14.0
"""dB re the music box (no level in § 4.10; the pad carries the end alone)."""
PART_ONE_LINE = 6.0
"""dB the collapsing note rises by as it glides up to A3: the single A3 must carry the section
pause after the card (§ 3.3, S00), where the breathing low-pass thins it."""


def build_part_one() -> Render:
    """The Part I card (14 s).

    The theme head on the music box at ♩ = 72 (10 s) over pad dyads `[D3 A3]` (bars 1 and 2),
    `[F3 C4]` (bar 3), `[A2 E3]` (bar 4); from 10 s the E3 fades while the A2 glides up to A3,
    so the dyad collapses into the single A3 (the plane seen edge-on as a line), rising 6 dB as
    it goes, held, then released by 13.5 s. Pads through the theme's breathing low-pass; room parlor, wet 0.22.
    """
    name = "part_one"
    spb = 60.0 / PART_ONE_BPM
    bar = 3.0 * spb
    melody = track(name)
    theme(ThemeParts(melody, None, None, None), 0.0, name=name, bars=range(4), bpm=PART_ONE_BPM,
          voices=("melody",))
    pads = track(name)
    pads.filter(breathing_lowpass(400.0, 1100.0, 20.0))
    g = db(PART_ONE_PAD)
    for j, nm in enumerate(("D3", "A3")):
        pads.place(pad(hz(nm), 2 * bar, attack=1.0, release=1.5, seed=1200 + j), 0.0, pan=(-0.15, 0.15)[j], gain=g)
    for j, nm in enumerate(("F3", "C4")):
        pads.place(pad(hz(nm), bar, attack=0.8, release=1.5, seed=1202 + j), 2 * bar, pan=(-0.15, 0.15)[j], gain=g)
    pads.place(pad(hz("E3"), bar, attack=0.8, release=1.5, seed=1205), 3 * bar, pan=0.15, gain=g)
    up = glide([(0.0, 1.0), (bar, 1.0), (bar + 1.5, 2.0)])  # 10.0 to 11.5 s: A2 to A3
    a = pad(hz("A2"), bar + 2.0, attack=0.8, release=1.5, seed=1204, bend=up)
    a = a * curve(t_axis(len(a)), [(bar, 1.0), (bar + 1.5, db(PART_ONE_LINE))])
    pads.place(a, 3 * bar, pan=0.0, gain=g)
    return Render(name, {"melody": melody, "pad": pads}, room="parlor", wet=0.22,
                  notes="theme head at 72 over D3A3 F3C4 A2E3; the dyad collapses to A3 from 10 s")


# ── part_two ────────────────────────────────────────────────────────────────────────────────

PART_TWO_LEVELS = {"head": 0.0, "point": -11.0, "drone": -10.0, "chant": -8.0, "pluck": -10.0, "box": -6.0,
                   "low": -9.0, "glass": -32.0}
"""dB re the music box (no levels in § 4.10; the four worlds balanced against the head)."""


def build_part_two() -> Render:
    """The Part II card, the act break (18 s).

    1. 0 to 6 s: the theme head on the music box at ♩ = 84, ending unresolved on the D5 eighth.
    2. 6 to 7.5 s: a point, the Pointland tone (dry).
    3. 8 to 10 s: a line, the `[D2 A2]` drone swelling and one chanted A3 (room line).
    4. 10 to 12 s: a plane, the plucked dyad `[D3 A3]` and a music-box D5 (room parlor).
    5. 12 to 18 s: a dark fourth frame, the low tone of `bed_presence` swelling with a faint
       glass cluster, unresolved, fading out (room space).
    """
    name = "part_two"
    lv = {k: db(v) for k, v in PART_TWO_LEVELS.items()}
    head = track(name)
    theme(ThemeParts(head, None, None, None), 0.0, name=name, bars=range(2), voices=("melody",),
          gain=PART_TWO_LEVELS["head"])
    point = track(name)
    n = samples(1.5)
    point.place(point_tone(1.5) * curve(t_axis(n), [(0.0, 0.0), (0.12, 1.0), (1.0, 1.0), (1.5, 0.0)]), 6.0,
                gain=lv["point"])
    flat_line = track(name)
    n = samples(2.6)
    swell = curve(t_axis(n), [(0.0, 0.0), (0.9, 1.0), (1.5, 1.0), (2.6, 0.0)])
    d = 0.5 * (drone(hz("D2"), 2.6, 0.0, 26.667, seed=1310) + drone(hz("A2"), 2.6, 0.4, 26.667, seed=1311))
    flat_line.place(d * swell, 8.0, gain=lv["drone"])
    flat_line.place(choir(hz("A3"), 1.1, "a", voices=3, attack=0.05, release=0.25, vib_cents=6.0, seed=1312),
                    8.35, gain=lv["chant"])
    plane = track(name)
    for j, nm in enumerate(("D3", "A3")):
        plane.place(pluck(hz(nm), 2.5, t60=1.6, bright=0.45, pos=0.22, seed=1320 + j), 10.0, pan=(-0.3, -0.1)[j],
                    gain=lv["pluck"])
    plane.place(music_box(hz("D5"), 3.0, seed=1322), 10.0, pan=0.25, gain=lv["box"])
    fourth = track(name)
    n = samples(6.0)
    t = t_axis(n)
    fourth.place(low_tone(6.0) * curve(t, [(0.0, 0.0), (2.0, 1.0), (3.0, 1.0), (5.8, 0.0)]), 12.0, gain=lv["low"])
    sparkle = curve(t, [(0.0, 0.0), (1.5, 0.0), (2.5, 1.0), (3.5, 1.0), (5.5, 0.0)])
    fourth.place(glass(name, 3, 6.0, rate=8.0) * sparkle[:, None], 12.0, gain=lv["glass"])
    stems = {"head": head, "point": point, "line": flat_line, "plane": plane, "fourth": fourth}
    sends = {"point": ("none", 0.0), "line": ("line", 0.45), "fourth": ("space", 0.4)}
    return Render(name, stems, room="parlor", wet=0.22, sends=sends,
                  notes="head 0-6 s, point 6-7.5, line 8-10, plane 10-12, dark fourth 12-18")


# ── credits ─────────────────────────────────────────────────────────────────────────────────

SPACE_CHORDS = (
    "D2 A2 E3 F#3 A3 D4 E4 F#4 A4",
    "C#2 A2 E3 B3 C#4 E4 A4",
    "B1 F#2 D3 A3 B3 D4 F#4",
    "G1 D2 B2 F#3 A3 B3 D4 F#4",
    "F#1 D2 A2 D3 F#3 A3 D4 E4",
    "E2 B2 D3 G3 B3 D4 E4 G4",
    "Bb1 G2 D3 E3 G3 Bb3 D4 E4",
    "A1 E2 D3 G3 A3 D4 E4",
)
"""`bed_space`'s chords, one per 6/4 bar (§ 4.7); bar 8 is A7sus4 for beats 1 to 4."""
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
SPACE_MELODY = (
    "A4:h D5:h E5:h | F#5:w E5:q D5:q | C#5:h A4:h B4:h | A4:w+h | "
    "A4:h D5:h E5:h | F#5:w G5:q A5:q | G5:h E5:h D5:h | E5:w C#5:h"
)
"""The theme in D major and augmentation, `bed_space` bars 1 to 8 (celesta)."""
SPACE_LEVELS = {"pads": 0.0, "choir": -6.0, "harp": -8.0, "celesta": -4.0, "double": -10.0, "bell": -10.0}
"""§ 4.7's levels; pads and choir are chord buses (each voice at `spread(N)` dB more)."""

SEDITION_PROGRESSION = ("D", "D", "C", "C", "G", "G", "A", "A")
SEDITION_BASS = {"D": ("D2", "A1"), "C": ("C2", "G1"), "G": ("G1", "D2"), "A": ("A1", "E2")}
SEDITION_TRIADS = {"D": "D4 F#4 A4", "C": "C4 E4 G4", "G": "B3 D4 G4", "A": "C#4 E4 A4"}
SEDITION_A = (
    "A4:e D5:e E5:e F#5:q E5:e | D5:q. A4:q. | G4:e C5:e D5:e E5:q D5:e | C5:q. G4:q. | "
    "B4:e D5:e E5:e F#5:e G5:e A5:e | B5:q A5:e G5:q F#5:e | E5:e C#5:e A4:e E5:q C#5:e | A4:q. r:q."
)
"""`bed_sedition`'s melody A (§ 4.4), 6/8 written in quarter beats at ♩ = 150."""

LINE_CHANT = "A3:e A3:e A3:q | A3:h | A3:e A3:e A3:e A3:e | A3:h | A3:q A3:q | A3:h | A3:q Bb3:q | A3:h"
"""`bed_line`'s chant, bars 1 to 8 (= 9 to 16), § 4.5."""
CHANT_VOWELS = "aouo"

CREDITS_AT = {"theme": 0.0, "space": 36.0, "color": 88.0, "line": 108.0, "strain": 135.0, "point": 170.0}
"""Where each section of the suite starts, seconds (§ 4.10)."""
CREDITS_GAIN = {"theme": 0.0, "space": -1.7, "color": -4.4, "line": -6.2, "strain": 0.0, "point": -8.0}
"""Section levels in dB, set from each section's measured integrated loudness (with its room) so
that, re the theme: Spaceland +0.8 LU (the grandest), Color +0.3, Lineland −0.7, the strain 0; the
Pointland tone enters at the strain's level and fades."""
XFADE = 2.0
"""The suite's crossfades, seconds."""
LINE_LEAD = 1.6
"""Seconds the Lineland drone starts before its chant (1:48): it fades in under Color's last bar,
an A major chord that the D drone resolves, instead of after a second of silence."""


def _sung(notes: Iterable[str]) -> list[str]:
    """The notes of octaves 3 and 4, which the choir doubles in `bed_space` (§ 4.7)."""
    return [nm for nm in notes if 48 <= midi(nm) < 72]


def _space_chord(pads: Track, voices: Track, notes: Iterable[str], at: float, hold: float, *, attack: float = 2.0,
                 release: float = 3.0, choir_attack: float | None = None,
                 counts: tuple[int, int] | None = None) -> None:
    """One `bed_space` chord: every note on pads, the notes of octaves 3 and 4 doubled by the
    choir (vowel a, 2 voices), the buses at the levels of `SPACE_LEVELS`.

    Args:
        pads: The pad track (its breathing low-pass is the caller's).
        voices: The choir track.
        notes: The pitch names.
        at: Onset, seconds.
        hold: Hold time, seconds (the release starts there).
        attack: Pad attack, seconds.
        release: Release of pads and choir, seconds.
        choir_attack: Choir attack (default: the pads').
        counts: Voices of the whole chord on pads and in the choir, for the per-voice levels,
            when these notes are part of a chord placed in pieces (bar 8's A7sus4 to A7).
    """
    notes = list(notes)
    n_pad, n_choir = counts or (len(notes), len(_sung(notes)))
    g_pad = db(SPACE_LEVELS["pads"] + spread(n_pad))
    g_choir = db(SPACE_LEVELS["choir"] + spread(n_choir))
    for nm in notes:
        m = midi(nm)
        pads.place(held(hz(nm), hold, attack, release, 1600 + m), at, pan=0.0, gain=g_pad)
        if 48 <= m < 72:
            x = choir(hz(nm), hold, "a", voices=2, attack=choir_attack or attack, release=release, vib_cents=6.0,
                      seed=1700 + m)
            voices.place(x, at, pan=-0.4 + 0.8 * (m - 48) / 23.0, gain=g_choir)


def _space_arpeggio(notes: Track, text: str, at: float, step: float) -> None:
    """A rising 12-note arpeggio on the harp (pluck, brightness 0.7, t60 3.0 s), the celesta
    doubling its top six; pans from left to right as it rises.

    One seed a pitch, so a pitch heard in several bars is synthesized once (the engine's
    Karplus-Strong loop runs once a period: a 2.5 s E6 costs about 0.1 s), and the notes stop at
    2.5 s, when they are 50 dB down, under the pads.
    """
    names = text.split()
    for k, nm in enumerate(names):
        f = hz(nm)
        pan = -0.5 + k / (len(names) - 1)
        notes.place(pluck(f, 2.5, t60=3.0, bright=0.7, pos=0.18, seed=1800 + midi(nm)), at + k * step, pan=pan,
                    gain=db(SPACE_LEVELS["harp"]))
        if k >= len(names) - 6:
            notes.place(celesta(f, 3.0, seed=1810 + midi(nm)), at + k * step, pan=pan, gain=db(SPACE_LEVELS["double"]))


def _credits_theme(name: str) -> np.ndarray:
    """Section 1, 0:00 to 0:38: the Flatland theme of § 4.2 and its final D (bass and held
    fifth), fading out from 36 s."""
    length = CREDITS_AT["space"] + XFADE
    a, p = Track(length, tail=1.0), Track(length, tail=1.0)
    p.filter(breathing_lowpass(400.0, 1100.0, 20.0), hop=2048)
    end = theme(ThemeParts(a, a, a, p), 0.0, name=name)
    # the final D, as in `titles`: the bass and the held open fifth (centered, so the pad track
    # stays one STFT channel), which swells into the gap before Spaceland and is taken over by
    # its first chord (D add9, the same fifth inside it) in the crossfade
    a.place(pluck(hz("D2"), 4.0, t60=3.5, bright=0.3, seed=1840), end, pan=-0.1, gain=db(-6.0))
    for j, nm in enumerate(("D3", "A3")):
        p.place(held(hz(nm), length - end, 1.0, 2.0, 1841 + j), end, gain=db(-12.0))
    x = a.finish() + p.finish()
    x *= curve(t_axis(len(x)), [(length - XFADE, 1.0), (length, 0.0)])[:, None]
    return room_tail(x, "parlor", 0.22)


def _credits_space(name: str) -> np.ndarray:
    """Section 2, 0:36 to 1:28: `bed_space` bars 1 to 8 with the melody (48 s), then a 4 s
    bloom of chord 1 with the low bell; fades out over the next section's first 2 s."""
    bar = 6.0  # a 6/4 bar at ♩ = 60
    length = 8 * bar + 4.0 + XFADE
    pads, voices, notes = Track(length, tail=4.0), Track(length, tail=4.0), Track(length, tail=4.0)
    pads.filter(breathing_lowpass(700.0, 2600.0, 24.0), hop=2048)
    for b, chord in enumerate(SPACE_CHORDS):
        t0 = b * bar
        names = chord.split()
        if b < 7:
            _space_chord(pads, voices, names, t0, bar)
        else:  # A7sus4 for beats 1 to 4, A7 for 5 and 6; the common tones held through
            a7 = SPACE_A7.split()
            counts = (len(a7), len(_sung(a7)))
            common = [nm for nm in names if nm in a7]
            _space_chord(pads, voices, common, t0, bar, counts=counts)
            _space_chord(pads, voices, [nm for nm in names if nm not in a7], t0, 4.0, counts=counts)
            _space_chord(pads, voices, [nm for nm in a7 if nm not in names], t0 + 4.0, 2.0, counts=counts)
        notes.place(pluck(hz(names[0]), 3.5, t60=3.0, bright=0.7, pos=0.18, seed=1800 + midi(names[0])), t0,
                    pan=-0.2, gain=db(SPACE_LEVELS["harp"]))
        _space_arpeggio(notes, SPACE_ARPEGGIOS[b], t0, 0.5)
    notes.place(bell(hz("D2"), 12.0, seed=1830), 0.0, gain=db(SPACE_LEVELS["bell"]))
    line(notes, SPACE_MELODY, 0.0, 60.0, name=name, k=20, meter="6/4", voice="celesta", pan=0.2,
         gain=SPACE_LEVELS["celesta"])
    # the bloom: chord 1 and the bell again, the very notes of bar 1 (cached), swelling for 4 s
    # before the crossfade into Color
    bloom = 8 * bar
    _space_chord(pads, voices, SPACE_CHORDS[0].split(), bloom, bar)
    notes.place(bell(hz("D2"), 12.0, seed=1830), bloom, gain=db(SPACE_LEVELS["bell"]))
    x = pads.finish() + voices.finish() + notes.finish()
    x *= curve(t_axis(len(x)), [(length - XFADE, 1.0), (length, 0.0)])[:, None]
    return room_tail(x, "space", 0.4)


def _credits_color(name: str) -> np.ndarray:
    """Section 3, 1:28 to 1:48: melody A of `bed_sedition` twice with its bass, triads, and drums
    (19.2 s); the second time on the music box an octave higher, doubled by the celesta."""
    spb = 60.0 / 150.0
    bar = 3.0 * spb  # 1.2 s
    length = 16 * bar + 0.8 + XFADE
    notes = Track(length, tail=1.0)
    kick = thump(name, 30)
    snares = [noise_hit(name, 31 + v, 1500.0, 6000.0, 0.07) for v in range(3)]
    rim = pluck(hz("E6"), 0.2, t60=0.05, bright=0.2, seed=1850)
    for rep in range(2):
        t_rep = rep * 8 * bar
        for b, chord in enumerate(SEDITION_PROGRESSION):
            t0 = t_rep + b * bar
            root, fifth = SEDITION_BASS[chord]
            notes.place(pluck(hz(root), 1.0, t60=0.6, bright=0.5, seed=1860), t0, pan=-0.1, gain=db(-6.0))
            notes.place(pluck(hz(fifth), 1.0, t60=0.6, bright=0.5, seed=1861), t0 + 1.5 * spb, pan=-0.1, gain=db(-6.0))
            for pos in (0.5, 1.0, 2.0, 2.5):  # r:e T:e T:e r:e T:e T:e
                for j, nm in enumerate(SEDITION_TRIADS[chord].split()):
                    notes.place(pluck(hz(nm), 0.8, t60=0.4, bright=0.8, seed=1870 + j), t0 + pos * spb,
                                pan=(-0.3, 0.0, 0.3)[j], gain=db(-10.0))
            notes.place(kick, t0, gain=db(-6.0))
            notes.place(snares[b % 3], t0 + 1.5 * spb, pan=0.1, gain=db(-12.0))
            notes.place(rim, t0 + 2.5 * spb, pan=0.3, gain=db(-18.0))
        line(notes, SEDITION_A, t_rep, 150.0, name=name, k=40 + rep, meter="6/8", pan=0.25, transpose=12 * rep)
        if rep:
            line(notes, SEDITION_A, t_rep, 150.0, name=name, k=42, meter="6/8", voice="celesta", pan=-0.2, gain=-6.0)
    x = notes.finish()
    x *= curve(t_axis(len(x)), [(length - XFADE, 1.0), (length, 0.0)])[:, None]
    return room_tail(x, "parlor", 0.2)


def _credits_line(name: str) -> np.ndarray:
    """Section 4, 1:48 to 2:15: the Lineland drone and chant, `bed_line` bars 1 to 16; the drone
    starts `LINE_LEAD` seconds before the chant, fading in over 2 s."""
    spb = 60.0 / 72.0
    length = LINE_LEAD + 32 * spb + 0.33 + XFADE
    n = samples(length)
    env = curve(t_axis(n), [(0.0, 0.0), (XFADE, 1.0), (length - XFADE, 1.0), (length, 0.0)])
    tr = Track(length, tail=1.0)
    tr.place(drone(hz("D2"), length, 0.0, 26.667, seed=1900) * env, 0.0, pan=-0.1)
    tr.place(drone(hz("A2"), length, 0.4, 26.667, seed=1901) * env, 0.0, pan=0.1)
    count = 0
    for phrase in range(2):
        for k, ev in enumerate(tied(parse(LINE_CHANT, "2/4"))):
            x = choir(hz(ev.pitches[0]), ev.length * spb, CHANT_VOWELS[count % 4], voices=3, attack=0.05,
                      release=0.25, vib_cents=6.0, seed=1910 + k % 8)
            tr.place(x, LINE_LEAD + (16 * phrase + ev.start) * spb, gain=db(-6.0))
            count += 1
    return room_tail(tr.finish(), "line", 0.45)


def _credits_strain(name: str) -> np.ndarray:
    """Section 5, 2:15 to 2:50: the theme's second strain (bars 9 to 16) twice on the music box
    with the plucks, the last bar of the second pass in D major."""
    length = 2 * 8 * 3 * 60.0 / THEME_BPM + 1.7 + XFADE
    a = Track(length, tail=1.0)
    parts = ThemeParts(a, a, a, None)
    voices = ("melody", "bass", "dyads")
    t = theme(parts, 0.0, name=name, bars=range(8, 16), voices=voices)
    theme(parts, t, name=name, bars=range(8, 16), voices=voices, final_major=True)
    x = a.finish()
    x *= curve(t_axis(len(x)), [(length - XFADE, 1.0), (length, 0.0)])[:, None]
    return room_tail(x, "parlor", 0.22)


def _credits_point(start: float, peak: float, end: float) -> np.ndarray:
    """Section 6, 2:50 to 3:00: the final D5 passes into the Pointland tone, which fades over
    10 s; dry. The tone enters under the last bar's D5 (`start`), full by `peak`."""
    length = end - start
    t = t_axis(samples(length))
    fade = CREDITS_AT["point"] - start
    x = point_tone(length) * curve(t, [(0.0, 0.0), (peak - start, 1.0), (fade, 1.0), (length, 0.0)])
    return np.stack([x, x], axis=1) * np.sqrt(0.5)


def build_credits() -> Render:
    """The end credits (180 s), a suite of the worlds with 2-second crossfades (§ 4.10).

    1. 0:00 to 0:38, the Flatland theme on the music box with the plucked waltz (parlor).
    2. 0:36 to 1:28, Spaceland: bars 1 to 8 of `bed_space` with its melody, then a 4 s bloom
       (space).
    3. 1:28 to 1:48, Color: melody A of `bed_sedition` twice, bright (parlor).
    4. 1:48 to 2:15, Lineland: the drone and the chant of `bed_line` bars 1 to 16 (line).
    5. 2:15 to 2:50, the theme's second strain twice with the plucks, the last bar in D major.
    6. 2:50 to 3:00, the final D5 passes into the Pointland tone and fades over 10 s (dry).

    Each section is rendered on its own short tracks with its room (`room_tail`), faded out
    over the next one's first 2 s, scaled by `CREDITS_GAIN`, and added into one stem.
    """
    name = "credits"
    total = spec(name).seconds
    out = np.zeros((samples(total), 2))
    strain_last_bar = CREDITS_AT["strain"] + (8 + 7) * 3 * 60.0 / THEME_BPM
    sections: dict[str, tuple[float, Callable[[], np.ndarray]]] = {
        "theme": (CREDITS_AT["theme"], lambda: _credits_theme(name)),
        "space": (CREDITS_AT["space"], lambda: _credits_space(name)),
        "color": (CREDITS_AT["color"], lambda: _credits_color(name)),
        "line": (CREDITS_AT["line"] - LINE_LEAD, lambda: _credits_line(name)),
        "strain": (CREDITS_AT["strain"], lambda: _credits_strain(name)),
        "point": (strain_last_bar, lambda: _credits_point(strain_last_bar, strain_last_bar + 3 * 60.0 / THEME_BPM,
                                                          total)),
    }
    for key, (at, make) in sections.items():  # one section in memory at a time
        x = make()
        i = samples(at)
        k = min(len(x), len(out) - i)
        out[i : i + k] += db(CREDITS_GAIN[key]) * x[:k]
        del x
        held.cache_clear()
    return Render(name, {"suite": out}, room="none",
                  notes="theme 0-38 s, Spaceland 36-90, Color 88-110, Lineland 108-137, strain x2 135-172, "
                        "point tone 167-180")


# ── § 4.11 section cards ────────────────────────────────────────────────────────────────────

CARD_BPM = 84.0
CARD_FLAT = "A4:q D5:q E5:q | F5:h E5:e D5:e | D5:h."
CARD_COLOR = "A4:q D5:q E5:q | F#5:h E5:e D5:e | D5:h."
CARD_CHANT = "A3:e A3:e A3:q | A3:h"
CARD_STRANGER = "A4:q D5:q E5:q | F5:h E5:e D5:e | D4:e A4:e E5:e A5:e r:q"
CARD_LATE = "A3:q D4:q E4:q | F4:h. | D4:h."


def build_card_flat() -> Render:
    """The card of monochrome Flatland (9 s): `A4:q D5:q E5:q | F5:h E5:e D5:e | D5:h.` at
    ♩ = 84 on the music box; a pluck D2 on beat 1 of bar 1; dyad plucks `F3 A3` on beats 2 and
    3 of bars 1 and 2 (the theme's settings); the pad `[D3 A3]` in over 1.5 s, out from 7 s
    (−17 dB, the theme's breathing low-pass); room parlor, wet 0.22.
    """
    name = "card_flat"
    spb = 60.0 / CARD_BPM
    notes, pads = track(name), track(name)
    pads.filter(breathing_lowpass(400.0, 1100.0, 20.0))
    line(notes, CARD_FLAT, 0.0, CARD_BPM, name=name, k=1, pan=0.25)
    notes.place(pluck(hz("D2"), 3.5, t60=3.5, bright=0.35, seed=201), 0.0, pan=-0.1, gain=db(-6.0))
    for b in range(2):
        for beat in (1, 2):
            for j, nm in enumerate(("F3", "A3")):
                x = pluck(hz(nm), 1.6, t60=1.4, bright=0.45, pos=0.22, seed=300 + 2 * j + beat)
                notes.place(x, (3 * b + beat) * spb + 0.006, pan=-0.35 + 0.2 * j, gain=db(-13.0))
    for j, nm in enumerate(("D3", "A3")):
        pads.place(pad(hz(nm), 7.0, attack=1.5, release=1.5, seed=2000 + j), 0.0, pan=(-0.15, 0.15)[j], gain=db(-17.0))
    return Render(name, {"notes": notes, "pad": pads}, room="parlor", wet=0.22,
                  notes="theme head resolving to D5, D2 and F3 A3 plucks, D3 A3 pad")


def build_card_color() -> Render:
    """The card of the Color years (9 s): `A4:q D5:q E5:q | F#5:h E5:e D5:e | D5:h.` at ♩ = 84
    on the music box with the celesta an octave below (−3 dB); bright plucks `D4 F#4 A4 F#4`
    in eighths on beats 2 and 3 of bars 1 and 2 (brightness 0.8, t60 0.6 s, −10 dB); the bright
    triad pad `[D4 F#4 A4]` (−16 dB, low-pass opening from 1.2 to 3.5 kHz); room parlor, wet 0.25.
    """
    name = "card_color"
    spb = 60.0 / CARD_BPM
    notes, pads = track(name), track(name)
    pads.filter(breathing_lowpass(1200.0, 3500.0, 18.0))
    line(notes, CARD_COLOR, 0.0, CARD_BPM, name=name, k=1, pan=0.25)
    line(notes, CARD_COLOR, 0.0, CARD_BPM, name=name, k=2, voice="celesta", transpose=-12, pan=-0.15, gain=-3.0)
    for b in range(2):
        for i, nm in enumerate(("D4", "F#4", "A4", "F#4")):
            notes.place(pluck(hz(nm), 1.0, t60=0.6, bright=0.8, seed=2100 + i % 2), (3 * b + 1 + 0.5 * i) * spb,
                        pan=(-0.4, 0.4)[i % 2], gain=db(-10.0))
    for j, nm in enumerate(("D4", "F#4", "A4")):
        pads.place(pad(hz(nm), 7.0, attack=1.0, release=1.5, seed=2110 + j), 0.0, pan=(-0.2, 0.0, 0.2)[j],
                   gain=db(-16.0))
    return Render(name, {"notes": notes, "pad": pads}, room="parlor", wet=0.25,
                  notes="the head with F# on music box and celesta, bright broken D major, triad pad")


def build_card_line() -> Render:
    """The card of Lineland (8 s): the drone `[D2 A2]` from 0 to 6.5 s (in over 1.5 s, out
    from 4.8 s; the A2 beating at 0.4 Hz) and the chant `A3:e A3:e A3:q | A3:h` at ♩ = 72 from
    1.0 s (choir, vowels a-o-u-o, 3 voices, −6 dB); room line, wet 0.45.
    """
    name = "card_line"
    spb = 60.0 / 72.0
    tr = track(name)
    n = samples(6.5)
    env = curve(t_axis(n), [(0.0, 0.0), (1.5, 1.0), (4.8, 1.0), (6.5, 0.0)])
    tr.place(drone(hz("D2"), 6.5, 0.0, 26.667, seed=2200) * env, 0.0, pan=-0.1)
    tr.place(drone(hz("A2"), 6.5, 0.4, 26.667, seed=2201) * env, 0.0, pan=0.1)
    for i, ev in enumerate(tied(parse(CARD_CHANT, "2/4"))):
        x = choir(hz(ev.pitches[0]), ev.length * spb, CHANT_VOWELS[i % 4], voices=3, attack=0.05, release=0.25,
                  vib_cents=6.0, seed=2210 + i)
        tr.place(x, 1.0 + ev.start * spb, gain=db(-6.0))
    return Render(name, {"line": tr}, room="line", wet=0.45, notes="drone D2 A2 and the chant on A3")


CARD_STRANGER_LEVELS = {"celesta": -2.0, "low": -10.0, "glass": -28.0}
"""dB re the music box (the glass 18 dB under the low tone, which is −24 dB in `bed_presence`
re a tone that sounds alone; here the low tone is itself 10 dB under the melody)."""


def build_card_stranger() -> Render:
    """The card of the Stranger (9.5 s): `A4:q D5:q E5:q | F5:h E5:e D5:e` on the music box
    and the rising fourths `D4:e A4:e E5:e A5:e` on the celesta at ♩ = 84; then the glass
    cluster (3 s) and the low tone, unresolved, fading by the end; room space, wet 0.4.
    """
    name = "card_stranger"
    spb = 60.0 / CARD_BPM
    lv = {k: db(v) for k, v in CARD_STRANGER_LEVELS.items()}
    tr = track(name)
    head, motif = CARD_STRANGER.rsplit("|", 1)
    line(tr, head, 0.0, CARD_BPM, name=name, k=1, pan=0.25)
    line(tr, motif, 6 * spb, CARD_BPM, name=name, k=2, voice="celesta", pan=-0.1, gain=CARD_STRANGER_LEVELS["celesta"])
    start = 8 * spb  # after the four eighths: 5.71 s
    dur = spec(name).seconds - start
    t = t_axis(samples(dur))
    tr.place(low_tone(dur) * curve(t, [(0.0, 0.0), (1.5, 1.0), (2.3, 1.0), (dur - 0.1, 0.0)]), start, gain=lv["low"])
    sparkle = curve(t, [(0.0, 0.0), (0.4, 1.0), (1.8, 1.0), (3.0, 0.0)])
    tr.place(glass(name, 3, dur, rate=8.0) * sparkle[:, None], start, gain=lv["glass"])
    return Render(name, {"all": tr}, room="space", wet=0.4,
                  notes="head on music box, rising fourths on celesta, glass cluster 3 s, low tone unresolved")


CARD_SPACE_LEVELS = SPACE_LEVELS
"""`card_space` uses `bed_space`'s levels (§ 4.7)."""


def build_card_space() -> Render:
    """The card of Spaceland (9 s): chord 1, D(add9), blooming on pads (attack 1 s, low-pass
    opening from 600 to 2600 Hz over 3 s) and choir; the low bell D2 at 0; the bar-1 arpeggio
    at ♩ = 120 (3 s) on the harp, the celesta doubling its top six; held, released by 8.5 s;
    room space, wet 0.4.
    """
    name = "card_space"
    pads, voices, notes = track(name), track(name), track(name)
    pads.filter(sweep_lowpass((0.0, 3.0), (600.0, 2600.0)))
    _space_chord(pads, voices, SPACE_CHORDS[0].split(), 0.0, 6.0, attack=1.0, release=2.5, choir_attack=1.5)
    notes.place(bell(hz("D2"), 9.0, seed=2300), 0.0, gain=db(SPACE_LEVELS["bell"]))
    notes.place(pluck(hz("D2"), 4.0, t60=3.0, bright=0.7, pos=0.18, seed=1820), 0.0, pan=-0.2,
                gain=db(SPACE_LEVELS["harp"]))
    _space_arpeggio(notes, SPACE_ARPEGGIOS[0], 0.0, 0.25)
    held.cache_clear()
    return Render(name, {"pads": pads, "voices": voices, "notes": notes}, room="space", wet=0.4,
                  notes="D add9 bloom on pads and choir, low bell D2, rising arpeggio at 120")


CARD_POINT_TONE = -9.0
"""dB re the music box (§ 4.8 gives no level)."""


def build_card_point() -> Render:
    """The card of Pointland (8 s): the Pointland tone fading in over 1 s, held 4 s, out over
    2 s; one music-box D5 at 0.5 s; dry and centered (the Point has no extent).
    """
    name = "card_point"
    tr = track(name)
    t = t_axis(samples(7.0))
    tr.place(point_tone(7.0) * curve(t, [(0.0, 0.0), (1.0, 1.0), (5.0, 1.0), (7.0, 0.0)]), 0.0,
             gain=db(CARD_POINT_TONE))
    tr.place(music_box(hz("D5"), 6.0, seed=2400), 0.5)
    return Render(name, {"point": tr}, room="none", notes="the D5 tone 0-7 s, music-box D5 at 0.5 s, dry")


CARD_LATE_DRONE = -24.0
"""dB re the plucked string (`bed_prison`'s drone is −26 dB; a little more for a short card)."""


def build_card_late() -> Render:
    """The card of the last sections (10 s): the plucked string of `bed_prison` (brightness
    0.3, t60 3.5 s, pluck position 0.2, pan −0.1) plays `A3:q D4:q E4:q | F4:h. | D4:h.` at
    ♩ = 72 over a faint D2 sine (with D3 at −10 dB); room cell, wet 0.3. The plucks get a 4 ms
    attack (a fingertip rather than a nail), which keeps the true-peak limiter idle.
    """
    name = "card_late"
    spb = 60.0 / 72.0
    length = spec(name).seconds
    tr = track(name)
    r = rng(name, 1)
    for i, ev in enumerate(parse(CARD_LATE, "3/4")):
        at = ev.start * spb + (0.0 if i == 0 else float(r.uniform(-0.006, 0.006)))
        x = soft(pluck(hz(ev.pitches[0]), length - at, t60=3.5, bright=0.3, pos=0.2, seed=2500 + i), 0.004)
        tr.place(x, at, pan=-0.1, gain=float(r.uniform(0.92, 1.08)))
    t = t_axis(samples(length))
    hum = np.sin(2.0 * np.pi * hz("D2") * t) + db(-10.0) * np.sin(2.0 * np.pi * hz("D3") * t)
    hum *= curve(t, [(0.0, 0.0), (1.0, 1.0), (8.0, 1.0), (9.7, 0.0)]) / np.max(np.abs(hum))
    tr.place(hum, 0.0, gain=db(CARD_LATE_DRONE))
    return Render(name, {"cell": tr}, room="cell", wet=0.3, notes="lonely plucked line over a faint D2 sine")
