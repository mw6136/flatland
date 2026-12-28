"""Effects at scene time: the effect table, `effect()`, and the parametric effects (docs/sound.md
§ 6, § 8.2).

    from flatland import sfx

    sfx.EFFECTS["door"]                       # Cue(kind="sting", level=-8.0, ..., folder="sfx")
    sfx.effect("door", gain=-6)               # an m.Sound at its table level
    sfx.tap(pitch=0.8)                        # cycles tap1 … tap4
    sfx.chirp(dot.get_x(), voice="woman")     # one Linelander, panned by position
    sfx.peacecry(6.0, approach=True)          # the Wife coming nearer
    sfx.section(lambda t: R * (1 - t / 2.5), 2.5, radius=R)   # the Sphere crossing the plane

Every function returns a stereo 48 kHz `m.Sound`, placed as the animation of a `say()` span, in
`self.play(...)`, or with `self.add_sound(...)`; a scene with `ScoreMixin` can also place file
effects with `self.sting(name)` and ambience loops with `self.bed(name)`.

The parametric effects are synthesized by `flatland.synth.effects` in well under 100 ms (a few
for a chirp) and leveled like the files: each is calibrated once per process against a reference
rendering normalized as § 2.2 normalizes files, then given its table level.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable
from functools import cache
from typing import TYPE_CHECKING

import numpy as np

from flatland.music import RATE, VARIANTS, Cue, path, samples

if TYPE_CHECKING:
    import manimgx as m


def _loop(seconds: float, level: float, depth: float) -> Cue:
    return Cue("loop", level, depth, 0.0, 3.0, "sfx", seconds)


def _shot(seconds: float, level: float) -> Cue:
    return Cue("sting", level, 0.0, 0.0, 0.0, "sfx", seconds)


EFFECTS: dict[str, Cue] = {
    # ambience loops (sound.md § 6.1): played with ScoreMixin.bed() on the layer "ambience"
    "rain": _loop(30.0, -14, 4),
    "rain_far": _loop(30.0, -16, 4),
    "murmur": _loop(40.0, -16, 5),
    "crowd": _loop(60.0, -12, 6),
    "chirps": _loop(20.0, -16, 4),
    "fog": _loop(30.0, -24, 0),
    "sand": _loop(10.0, -20, 0),
    "buzz": _loop(10.0, -22, 0),
    "peacecry": _loop(12.0, -14, 3),
    "unseen": _loop(12.0, -10, 0),
    "carnage": _loop(30.0, -10, 6),
    "warcry": _loop(20.0, -8, 0),
    # one-shots (sound.md § 6.2)
    **{f"tap{k}": _shot(0.35, -10) for k in (1, 2, 3, 4)},
    "feel": _shot(3.0, -14),
    "snap": _shot(0.5, -12),
    "shatter": _shot(1.8, -12),
    "clamor": _shot(8.0, -8),
    "applause": _shot(6.0, -10),
    "chirrup": _shot(0.5, -8),
    "bell": _shot(3.0, -6),
    "herald": _shot(3.0, -8),
    "glass_turn": _shot(1.2, -12),
    "presence": _shot(3.5, -12),
    "arrive": _shot(2.5, -12),
    "depart": _shot(2.5, -12),
    **{f"pulse{k}": _shot(1.2, -6) for k in (1, 2, 3)},
    "lift": _shot(3.0, -8),
    "fold_up": _shot(2.0, -14),
    "fold_down": _shot(2.0, -14),
    "whoosh": _shot(1.2, -14),
    "door": _shot(1.6, -8),
    "door_soft": _shot(2.0, -14),
    "lock": _shot(0.6, -12),
    "latch": _shot(0.3, -16),
    "crash": _shot(2.5, -4),
    "boom": _shot(3.0, -6),
    "thunder": _shot(7.0, -4),
    "glide": _shot(1.0, -16),
    "stamp": _shot(0.4, -12),
    "tick": _shot(0.15, -14),
    "scuffle": _shot(1.2, -10),
    **{f"ping{k}": _shot(2.0, -14) for k in (1, 2, 4, 6, 8, 16)},
    "page": _shot(0.8, -14),
    "pain": _shot(1.5, -10),
    "point_flare": _shot(2.5, -10),
}
"""Every effect of sound.md § 6 (55): 12 ambience loops and 43 one-shots."""

LEVELS: dict[str, float] = {"chirp": -16.0, "peacecry": -14.0, "section": -12.0}
"""Table levels of the parametric effects: a chirp as the `chirps` ambience, the hum as the
`peacecry` loop, the section as `arrive`/`depart`."""

LINE_HALF_WIDTH = 7.11
"""Half the frame's width in scene units: `sfx.chirp` pans by `x / 7.11`."""

_tap_cycle = itertools.count()


def _sound(x: np.ndarray) -> m.Sound:
    import manimgx as m

    return m.Sound(np.ascontiguousarray(x, dtype=np.float32), rate=RATE)


def effect(name: str, *, gain: float = 0.0, pan: float | None = None, speed: float | None = None) -> m.Sound:
    """An effect file as an `m.Sound` at its table level plus `gain`.

    Args:
        name: A name of `EFFECTS` ("tap" cycles through `tap1` … `tap4`). A loop returns one
            period (`.loop()` it, or play it with `ScoreMixin.bed`).
        gain: dB added to its level.
        pan: -1 to 1, ManimGX's balance law.
        speed: Tape speed: faster is higher and shorter (`speed(1.25)`).
    """
    import manimgx as m

    if name in VARIANTS:
        name = VARIANTS[name][next(_tap_cycle) % len(VARIANTS[name])]
    try:
        c = EFFECTS[name]
    except KeyError:
        raise KeyError(f"no effect named {name!r}") from None
    s = m.Sound(path(name)).gain(c.level + gain)
    if speed is not None and speed != 1.0:
        s = s.speed(speed)
    if pan:
        s = s.pan(pan)
    return s


def tap(pitch: float = 1.0, variant: int | None = None) -> m.Sound:
    """The tap of feeling: `tap1` … `tap4` in turn (or `variant`), at `pitch` (all modes scaled:
    tape speed, so a lower tap also rings longer)."""
    k = (variant - 1) % 4 if variant is not None else next(_tap_cycle) % 4
    return effect(f"tap{k + 1}", speed=pitch)


def glide(*, away: bool = False, approach: bool = False) -> m.Sound:
    """A Flatlander gliding by (they have no feet); `away=True` pans and low-passes it as it
    recedes, `approach=True` the reverse (`flatland.synth.effects.glide_motion`)."""
    if away and approach:
        raise ValueError("glide: away or approach, not both")
    from flatland.synth import effects

    x = np.asarray(samples("glide"), np.float64)
    if away or approach:
        x = effects.glide_motion(x, away=away)
    return _sound(x * 10.0 ** (EFFECTS["glide"].level / 20.0))


@cache
def _calibration(kind: str) -> float:
    """The linear gain that brings a parametric effect's reference rendering to −20 LUFS
    (largest momentary loudness for chirp and section, integrated for the hum)."""
    from flatland.synth import dynamics, effects
    from flatland.synth.dsp import stereo

    if kind == "chirp":
        ref = stereo(effects.chirp_samples("man", 0))
        level = dynamics.max_momentary(ref)
    elif kind == "section":
        h = np.linspace(1.0, 0.0, round(2.5 * RATE))
        ref = stereo(effects.section_samples(h, 1.0))
        level = dynamics.max_momentary(ref)
    elif kind == "peacecry":
        ref = stereo(effects.peacecry_samples(12.0, 233.083, 0.5))
        level = dynamics.lufs(ref)
    else:
        raise KeyError(kind)
    return 10.0 ** ((-20.0 - level) / 20.0)


def _leveled(kind: str, mono: np.ndarray, pan: float, gain: float) -> m.Sound:
    from flatland.synth.dsp import stereo

    g = _calibration(kind) * 10.0 ** ((LEVELS[kind] + gain) / 20.0)
    return _sound(stereo(np.asarray(mono, np.float64), float(np.clip(pan, -1.0, 1.0)), g))


def chirp(x: float, *, voice: str = "man", seed: int = 0) -> m.Sound:
    """One Linelander's chirp, panned by its position on the line, `pan = clip(x / 7.11, −1, 1)`.

    Args:
        x: The Linelander's x in scene units (the frame is 14.22 units wide).
        voice: "man" (2.6 to 4.2 kHz in 60 ms), "woman" (3.4 to 5.2 kHz in 40 ms), or "king"
            (the `chirrup` file).
        seed: Varies the trill.
    """
    pan = float(np.clip(x / LINE_HALF_WIDTH, -1.0, 1.0))
    if voice == "king":
        return effect("chirrup", pan=pan)
    if voice not in ("man", "woman"):
        raise ValueError(f"chirp voice is 'man', 'woman' or 'king', not {voice!r}")
    from flatland.synth import effects

    return _leveled("chirp", effects.chirp_samples(voice, seed), pan, 0.0)


def peacecry(duration: float, *, pitch: str = "Bb3", sway_hz: float = 0.5, pan: float = 0.0,
             approach: bool = False) -> m.Sound:
    """One Woman's Peace-cry hum (sound.md § 6.1) at any length and pitch.

    Args:
        duration: Seconds.
        pitch: A pitch name (default B♭3).
        sway_hz: The sway of her back: pitch ±8 cents and loudness ±12 % at this rate.
        pan: -1 to 1 (constant power).
        approach: The Wife coming nearer: 12 dB louder over its length and a low-pass opening
            from 600 Hz to 3 kHz.
    """
    from flatland.synth import effects
    from flatland.synth.notation import hz

    return _leveled("peacecry", effects.peacecry_samples(duration, hz(pitch), sway_hz, approach=approach), pan, 0.0)


def section(height: Callable[[np.ndarray], np.ndarray] | np.ndarray, duration: float, *, radius: float = 1.0,
            gain: float = 0.0) -> m.Sound:
    """The Sphere crossing the plane, following the animation (sound.md § 6.3).

    Args:
        height: The Sphere's height above the plane as a function of time (seconds from the
            sound's start; called with an array) or an array sampled at 100 Hz, in the units of
            `radius`. The section's radius is `sqrt(max(0, R² − h²))`.
        duration: Seconds.
        radius: The Sphere's radius R.
        gain: dB added to the level of `arrive`.
    """
    n = round(duration * RATE)
    t = np.arange(n) / RATE
    if callable(height):
        grid = np.arange(0.0, duration + 0.01, 0.01)
        try:
            hg = np.asarray(height(grid), dtype=np.float64)
            if hg.shape != grid.shape:
                raise ValueError
        except (TypeError, ValueError):
            hg = np.array([float(height(float(v))) for v in grid])
    else:
        hg = np.asarray(height, dtype=np.float64)
        grid = np.arange(len(hg)) * 0.01
    h = np.interp(t, grid, hg)
    from flatland.synth import effects

    mono = effects.section_samples(h, float(radius))
    edge = min(n // 2, round(0.01 * RATE))  # no click where the sound starts or stops
    if edge:
        ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(edge) / edge)
        mono = mono.copy()
        mono[:edge] *= ramp
        mono[n - edge :] *= ramp[::-1]
    return _leveled("section", mono, 0.0, gain)


def loudness_reference() -> dict[str, float]:
    """The calibration gains in dB (for tests and reports)."""
    return {k: 20.0 * math.log10(_calibration(k)) for k in LEVELS}
