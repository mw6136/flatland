"""The film's scene base classes: the book spoken line by line, the camera, the screen layer,
the sight strip, and the score (bible § 8, § 9, § 11.11, § 12; docs/sound.md § 8.3).

    class S04A(FlatScene):
        section = "s04"
        start_width = st.ROOM

        def construct(self) -> None:
            self.part_open()                       # the § 4 card while its title is read
            self.bed("bed_women", carry=True)      # ScoreMixin (docs/sound.md is authoritative)
            self.line("s04.001", soldier.appear(), cues=("Triangles",))
            ...
            self.part_close()

`FlatMixin` speaks a part's lines in order and whole (`line`, `lines_until`), each through its
speaker's Kokoro voice with its cues, the breathing drift, its speaker label, and the footnote
dagger, then waits its pause; opens and closes parts (`part_open`, `part_close`); moves the camera
(`shot`, `pan`, `zoom`, `frame_on`, `follow`); keeps the screen layer; shows the sight strip; and
inherits `ScoreMixin` (`bed`, `bed_gain`, `bed_stop`, `silence`, `sting`, `word_time`), whose
beds are rendered with the hold-envelope ducking when the scene ends.

The screen layer. In 2D it is a group that is a child of `camera.frame`, so it rides every pan,
zoom, breath, and follow and stays put on screen (*measured*); the ground's lift lives in it. Its
members must stay inside the frame's rectangle: the view is the frame's bounding box, so a member
outside it would widen the view (`add_to_screen` refuses one). A remover of a member (`FadeOut`,
`Uncreate`) takes it out of the layer, as `remove_from_screen` does (`FlatMixin.remove`; ManimGX's
own `remove` would split the frame's family and stop the frame's updaters). In 3D it is pinned
(`add_fixed_in_frame_mobjects`), laid out around the origin for the frame as it is.

The live screen layer (`screen_live`). A frame tween (every breath, pan, and zoom) recomposes each
member of the frame's family, frame by frame, from its state at the play's start, which undoes
whatever an updater drew there (*measured*: the sight strip went blank in every breathing line).
So members that change by themselves (the strip, `LineSight`, a counter) live in a second group
outside the frame's family (pinned in 3D) and are carried with the frame by `_live_follow`, a
procedure with the frame tween's rate and blend; `follow` and `shot` move it too.
`add_to_screen(live=None)` picks the group (a class's `screen_live`, or a `DecimalNumber`).

What runs fast. A line is one play. It is computed in one batch (a pure tween) when nothing in
the scene has an updater and no leaf is driven by two tweens; the breath drives the frame (and so
the whole screen layer), so a line that also tweens a member of the screen layer (a screen label,
the dagger) runs frame by frame, as does a zoom that restrokes a figure another tween of the same
line moves. Lines with labels beside a figure, quotations, and world text stay pure.

*Measured* (1920 × 1080, 30 fps, x264 ultrafast; 10 s over twelve figures and two houses; the
render's time after its fixed setup of about 6 s; the machine shared, so ±30 %): a held frame,
nothing; breathing alone, 6 s (every frame is drawn once the camera moves); breathing while all
twelve figures turn, or with a label beside one, 9 to 10 s (pure); the dagger, 8 s (frame by
frame, few leaves); a zoom that restrokes everything, 11 s (pure); the same zoom while the figures
turn, 18 s (frame by frame); following a walking figure, 9 s; a section card, 7 s; a
`TiltScene` breathing flat, as its 2D twin (9 s; its frames are the 2D frames to the pixel); a
tilt to 58° and back, 12.5 s.

Deviations from the contract (bible § 11.11), each with its reason:

- Sound is docs/sound.md's (Appendix C, ruling 1): `music`, `music_stop`, and `sfx` are thin shims
  over `ScoreMixin.bed`, `bed_stop`, and `sting` (no `Clip` is returned: the score is rendered at
  `tear_down`); `part_close` leaves the beds to `ScoreMixin`, which fades them over the last 2.0 s
  or carries them (sound.md § 7.3), instead of stopping clips over 0.6 s.
- `part_open(card=None)` plays the section card's phrase itself (`card_flat`, `card_color`,
  `card_line`, `card_stranger`, `card_space`, `card_point`, `card_late` by section, sound.md
  § 2.3), unless the scene placed a card phrase at that moment already (several scripts call
  `self.sting("card_flat")` first); `card=""` plays none. The section card is placed in the world
  over the frame (not in the screen layer), so it breathes with the title line like everything
  else: a long title is read for up to 11 s, and no frame may stay still more than about 8 s.
  The 0.5 s to the first shot is the scene's own `beat`. A later part fades its world in from the
  bare ground through a veil (a copy of the ground over the world) in 0.6 s, whatever the scene
  added before `part_open`.
- `part_close(*, to="auto")`: "auto" is the contract's (black in 1.0 s after a section's last
  part, else the ground in 0.6 s); "black", "ground", and "none" force one (script/s00_front.md
  LR1). It hides an attached strip in the same fade.
- In 3D, `zoom` and `shot` scale the frame, as in 2D, and scale the pinned screen layer with it
  (so it stays put), instead of animating the zoom tracker: a figure's `restroke` knows only a
  shot's width, so under the zoom tracker a restroked figure's strokes would be off by the zoom
  factor, and without a restroke a large zoom keeps the starting level's glow (S17 zooms ×40
  before it tilts). Unstyled strokes scale with the frame, as in 2D. The zoom tracker stays at 1
  unless a scene animates it.
- `TiltScene`'s ground is a child of the frame lying in the plane at z = 0 (a mesh under coplanar
  paths, which always draw over it), so it follows every pan, zoom, and breath as the 2D layer
  does; it cannot fade (a translucent mesh is not drawn on this GPU), so a `GROUND` path laid
  over it, also a child of the frame, fades in as the camera tilts (`tilt`) and out as it comes
  back (`flatten`).
- The breath is an eased move over the line and its pause together (two tweens of one curve),
  alternating between an offset of 1.0 to 1.5 % of the frame's width with a zoom in of 1.0 to
  1.5 % and the base pose; no breath moves faster than 0.4 % of the width a second, so short
  beats barely move. Lines given a camera move, and lines while `follow` runs, do not breathe.
- `play` is overridden: after a play with a camera move it takes the frame's pose as the base
  (and sets `style.shot`), and it adds animations carried from the line before (a quotation's
  fade-out that did not fit its pause).
- `sight(fog=None)` means `sight.FOG_STANDARD` (the module is imported lazily).
- Additions: `line(label_at=)`, `predict`, `quote`, `blind`, `background_to`, `veil`,
  `view_rect`, `pan(rate_func=)`, `zoom(rate_func=, log=)`, `add_to_screen(live=)`;
  `TiltScene.cover`; `PrologueScene.become_ground`; `SpaceScene` class attributes `sheet_size`,
  `sheet_town`, `sheet_detail`; `FlatlandScene`, an alias of `FlatScene` (docs/sound.md § 8.4).
- Integration (December 26): importing this module imports `flatland.world`, which installs the
  vectorized `subpath_ranges`; the ground goes in through `add_to_screen`; `add` gives a
  `world.Rain(area=None)` the camera frame; `clear_shot` stops the rain it removes (kept rain
  keeps falling); a zoom restrokes updater-driven styled mobjects each frame; `TiltScene.setup`
  installs `space.guard` (Appendix C ruling 6); `SpaceScene` sizes its sheet to the shot (2.5 ×
  `start_width` by 0.7 of that: the shadow map fits whatever casts); `LineScene` builds
  `self.world` in `setup`; a speaker label shows at least 1.2 s (into the pause); the dagger
  moves left of whatever holds the top right corner (the compass).

Library pass 2 (December 26; docs/library.md § 2 to § 6 are the authors' account):

- Ruling 23b, reverberant voices. A spoken line holds the scene only until its last word's end
  plus `HOLD` (0.35 s), or until its animations end if later; the rest of its clip (a voice's
  synthetic room, 1.6 to 3.3 s) plays on under the pause and the next line. `_speak` plays
  `speech.trim(0, hold)` as the line's speech (its captions, its ducking, `record_line`, and
  `word_time` all read this head) and adds the tail as a plain `Sound` of
  `speech.trim(hold).samples` with `add_sound(..., time_offset=hold)` as the play starts, so the
  tail makes no caption and ducks nothing. A clip whose tail would be shorter than `HOLD` is
  played whole (`hold_time`, `split_speech`). `predict` and `time_of` count the heads, and
  `tear_down` waits for a tail still ringing, so a part never cuts one short. Every line is
  spoken by `_speak` (`line`, `lines_until`, `part_open`'s title); `say` splits its speech too.
- `PrologueScene.become_ground` gives the scene its lift, so `part_close(to="ground")` ends on that
  ground (pass 1 faded the prologue to its black background there); after `SpaceScene.land` the
  bare ground, the blind, and speaker labels are a `FlatScene`'s.
- The live screen layer follows the frame itself: each step of a frame move scales and shifts it
  to the frame's actual pose (`_sync_live`), so two frame moves in one play compose for it as
  for the static layer.
- `part_open` and `part_close` put their ground veil above every screen-layer member already
  there (not at the strip's z 19 alone), so members added before `part_open` fade in with the
  world, and fade out with it; the veil is the ground as it is (`Ground.fade_to`'s flat color:
  S20B opens from the Vacuum's black, not from the lit ground).
- Additions: `time_of`, `drift`, `stop_drift`, `cut_now`, `quote(lines=, shot=)` (40 characters a
  line), `sight(row=)` with every row hidden by `unsight()`, `TiltScene.cut_to`,
  `TiltScene.flat_preview` (`FLATLAND_FLAT=1`, for `tools/flat_check.py`), `SpaceScene.land`,
  `SpaceScene.bloom_to`, `SpaceScene.sheet_center`, and `sheet_overlay`. `cover` lies at z 19:
  every screen-layer member above the strip's backing (labels, the dagger, the strip, a plate
  given z 20 or more) draws over it whenever it was added (pinned members are drawn by z-index,
  then in add order).

Library pass 2, verification (December 26; fixes, each with a test in tests/test_scene.py):

- A cut written as a statement (`cut_to`, `cover(run_time=0)`) lands as the next line, beat, or
  play begins, and the line's breath, label, and dagger are made after it: before, the breath
  was made for the frame before the cut and dragged the camera off it (0.8 u in a 4.8 u frame).
  Camera moves (`zoom`, `pan`, the breath) start from the frame as it is when they begin, not
  when they are made, so a zoom built for a line after a statement cut lands on its own center
  and width (before, made relative to the frame before the cut, it landed 220 u off and never
  reached its width); `zoom(center=None)` keeps the center the move begins at, `pan` the width.
- `remove` and `add` keep the screen layer whole: a remover of a member (`m.FadeOut(compass)`,
  s14; `m.FadeOut(side)`, s17; `m.FadeOut(point)`, s22) took the camera frame out of the scene
  in 2D and the pinned layer out of it in 3D (a cover added later was never drawn: S17's cut to
  black failed); now the member leaves its group, at any depth, and adding a member again
  changes nothing.
- In 3D a first part whose camera is already tilted or covered (S18A opens in black at phi 89°)
  pins its section card over the cover (it lay in the world, hidden); a later part of a lifted
  `TiltScene` (S22B) fades from a `GROUND` path, as a translucent image over the 3D world drew
  as if opaque (its 0.6 s opening was a cut).
- `cover(color=None)` keeps the cover's color (a black or `GROUND` cover uncovers in its own
  color); `clear_shot` keeps the cover, so a cut made in black stays unseen (S19C clears the
  stage and lands under it); `remove_from_screen(self.ground)` takes a `TiltScene`'s ground and
  the path that covers it while tilted out of the frame (S22B's sheet in the void), and the part
  veils then use the background.
"""

from __future__ import annotations

import math
import os
import sys
from collections.abc import Callable, Iterable, Sequence
from fractions import Fraction
from typing import TYPE_CHECKING, Any, ClassVar

import manimgx as m
import numpy as np

from flatland import cast
from flatland import lines as _lines
from flatland import style as st
from flatland import world as _world  # importing it vectorizes ManimGX's subpath_ranges
from flatland.music import ScoreMixin, _tokens
from flatland.style import Shot, Z

if TYPE_CHECKING:  # pragma: no cover
    from flatland.figures import Figure
    from flatland.lines import Line, Section
    from flatland.sight import Fog, SightStrip

__all__ = [
    "BREATH",
    "CARD_CUES",
    "HOLD",
    "QUOTE_CHARS",
    "FlatMixin",
    "FlatScene",
    "FlatlandScene",
    "LineScene",
    "PointScene",
    "PrologueScene",
    "SpaceScene",
    "TiltScene",
    "card_cue",
    "hold_time",
    "split_speech",
]

m.config.frame_rate = 30
m.config.simulation_rate = 30

SCREEN_W, SCREEN_H = 8.0 * 16 / 9, 8.0
"""The screen layer's frame, in screen units."""
PX = SCREEN_H / 1080.0
"""Screen units per master pixel."""
DEG = math.pi / 180

CARD_CUES: dict[int, str] = {
    **dict.fromkeys((1, 2, 3, 4, 5, 6, 7, 11, 12), "card_flat"),
    **dict.fromkeys((8, 9, 10), "card_color"),
    **dict.fromkeys((13, 14), "card_line"),
    **dict.fromkeys((15, 16, 17), "card_stranger"),
    **dict.fromkeys((18, 19), "card_space"),
    20: "card_point",
    **dict.fromkeys((21, 22), "card_late"),
}
"""The section card's phrase by section number (docs/sound.md § 2.3)."""

BREATH = {"offset": (0.010, 0.015), "zoom": (0.010, 0.015), "speed": 0.004}
"""The breathing drift (bible § 8.2): an offset and a zoom in, each a fraction of the frame's
width drawn from these ranges, at most `speed` of the width a second."""

FADE = 0.3
"""Speaker labels and the dagger fade in and out over this many seconds (bible § 7.7)."""
LABEL_MIN = 1.2
"""A speaker label shows at least this long: a short line ("Two.") keeps it into its pause."""
HOLD = 0.35
"""A spoken line holds the scene until its last word's end plus this many seconds; the rest of
its clip (a reverb tail) plays on under what follows (docs/rulings.md 23b)."""
QUOTE_CHARS = 40
"""An on-screen quotation's longest line, in characters (bible § 7.7)."""
RATE = 48_000
"""ManimGX's sample rate (`manimgx.audio.sound.RATE`)."""


def hold_time(duration: float, last_word_end: float | None) -> float:
    """How long a clip holds the scene (docs/rulings.md 23b): its last word's end plus `HOLD`,
    if the rest of the clip (a reverb tail) is at least `HOLD` long; else the whole clip.

    Args:
        duration: The clip's length, in seconds.
        last_word_end: When its last word ends, in seconds from its start; None if it has no
            words (it is then kept whole).

    Returns:
        Seconds.
    """
    if last_word_end is None:
        return float(duration)
    hold = float(last_word_end) + HOLD
    return hold if float(duration) - hold >= HOLD - 1e-9 else float(duration)


def split_speech(speech: Any) -> tuple[Any, m.Sound | None, Fraction | None]:
    """A line's speech split as docs/rulings.md 23b asks: its head, `speech.trim(0, hold)`,
    which the line plays (and its captions, ducking, and `word_time` read), and its tail, a plain
    `Sound` of `speech.trim(hold).samples` (48 kHz) to add at the head's end, which makes no
    caption and ducks nothing. The hold falls on a sample (`hold` is a whole number of 1/48000
    s), so head and tail meet exactly in the mix.

    A clip whose tail would be shorter than `HOLD`, one without words, or one already edited
    (trimmed, sped, looped, faded) comes back whole, with no tail.

    Args:
        speech: A `manimgx.Speech` (a voice's, as `Scene.speech` gives it).

    Returns:
        (head, tail, hold): the speech to play, the tail `Sound` (marked `voice_tail = True`)
        or None, and the hold in seconds as a `Fraction` (None without a tail).
    """
    from manimgx.audio.sound import _Edit

    edit = getattr(speech, "_edit", None)
    if edit is not None and edit != _Edit():
        return speech, None, None
    words = list(getattr(speech, "words", ()) or ())
    duration = float(speech.duration)
    hold = hold_time(duration, float(words[-1].end) if words else None)
    if hold >= duration:
        return speech, None, None
    n = int(round(hold * RATE))
    head = speech.trim(0.0, n / RATE)
    tail = m.Sound(np.ascontiguousarray(speech.trim(n / RATE).samples), rate=RATE)
    tail.voice_tail = True  # type: ignore[attr-defined]  # a voice's room: tools may count it as voice
    return head, tail, Fraction(n, RATE)


def _held(speech: Any) -> float:
    """The seconds a speech holds the scene: its head's length (`split_speech`)."""
    words = list(getattr(speech, "words", ()) or ())
    duration = float(speech.duration)
    edit = getattr(speech, "_edit", None)
    from manimgx.audio.sound import _Edit

    if edit is not None and edit != _Edit():
        return duration
    hold = hold_time(duration, float(words[-1].end) if words else None)
    return duration if hold >= duration else round(hold * RATE) / RATE


def _phrase_time(words: Sequence[Any], phrase: str | None, edge: str, what: str) -> float:
    """When a phrase is said in a speech's words, in seconds from its start (`None`: its first
    word); `edge` "start" or "end"."""
    if edge not in ("start", "end"):
        raise ValueError(f"edge is 'start' or 'end', not {edge!r}")
    words = list(words)
    if not words:
        return 0.0
    if phrase is None:
        return float(words[0].start if edge == "start" else words[0].end)
    pieces = [(tok, w.start, w.end) for w in words for tok in _tokens(w.text)]
    want = _tokens(phrase)
    toks = [q[0] for q in pieces]
    for i in range(len(toks) - len(want) + 1):
        if want and toks[i:i + len(want)] == want:
            return float(pieces[i][1] if edge == "start" else pieces[i + len(want) - 1][2])
    raise ValueError(f"{phrase!r} is not in {what}")


def _one_frame() -> float:
    """One frame of the render's rate, in seconds."""
    return 1.0 / float(max(1, int(m.config.frame_rate)))


def card_cue(section: str) -> str | None:
    """The card phrase of a section ("s04" → "card_flat"), or None for an unnumbered one."""
    import re

    found = re.match(r"^[a-z]+(\d+)$", section or "")
    return CARD_CUES.get(int(found.group(1))) if found else None


def _point(v: Any, z: float = 0.0) -> np.ndarray:
    a = np.asarray(v, dtype=float).reshape(-1)
    return np.array([a[0], a[1], a[2] if len(a) > 2 else z])


def _keyed_rate(a: float) -> Callable[[float], float]:
    """The rate function of a three-interval keyed tween (in, hold, out): the first and last
    `a` of the time ease through their intervals, the middle runs straight."""
    a = min(max(a, 1e-4), 0.5)

    def rate(t: float) -> float:
        if t <= a:
            return m.smooth(t / a) / 3.0
        if t >= 1.0 - a:
            return 2.0 / 3.0 + m.smooth((t - (1.0 - a)) / a) / 3.0
        return 1.0 / 3.0 + (t - a) / max(1e-9, 1.0 - 2.0 * a) / 3.0

    return rate


def _split_rate(f: float) -> tuple[Callable[[float], float], Callable[[float], float], float]:
    """One `smooth` curve over a line and its pause, as two rate functions: the first covers
    the share `f` of the time, the second the rest. Returns them and the progress at the split."""
    f = min(max(f, 1e-6), 1.0)
    mid = float(m.smooth(f))

    def first(t: float) -> float:
        return float(m.smooth(t * f)) / mid if mid > 0 else t

    def second(t: float) -> float:
        if mid >= 1.0:
            return t
        return (float(m.smooth(f + t * (1.0 - f))) - mid) / (1.0 - mid)

    return first, second, mid


def _log_rate(base: Callable[[float], float], start: dict[str, float],
              w1: float) -> Callable[[float], float]:
    """A rate function under which a straight blend of widths from the start width `w0` to
    `w1` moves the width as a geometric series (an even ×2 per step of `base`'s progress).
    `w0` is read from `start["w0"]` when the rate is used (the frame's tween sets it as the
    move begins); before that, or between equal widths, the rate is `base`'s."""

    def rate(t: float) -> float:
        w0 = float(start.get("w0", 0.0))
        if abs(w1 - w0) < 1e-12 or w0 <= 0 or w1 <= 0:
            return float(base(t))
        return (w0 * (w1 / w0) ** float(base(t)) - w0) / (w1 - w0)

    return rate


def _live_family(mob: m.Mobject) -> bool:
    """Whether a screen-layer mobject must be live (`add_to_screen(live=None)`): it, or any
    member of its family, sets `screen_live` or is a `DecimalNumber`."""
    return any(bool(getattr(x, "screen_live", False)) or isinstance(x, m.DecimalNumber)
               for x in mob.get_family())


def _timed(animations: Sequence[Any]) -> Iterable[tuple[Any, Fraction, Fraction]]:
    """Every animation of a play with its window in the play's time (start, duration), exact
    (ManimGX lays windows out in fractions: a part made to begin with another begins at the
    same instant), in the order the scene visits them: parts of a group laid out by its lag
    (a `Succession` one after another), stretched as the group's run time stretches them. A
    group whose rate function warps its time is not entered."""
    from manimgx.animation import clock

    for anim in animations:
        try:
            span = anim._duration
        except AttributeError:
            span = clock.rational(float(getattr(anim, "run_time", 0.0) or 0.0))
        yield from _timed_one(anim, Fraction(0), Fraction(span))


def _timed_one(anim: Any, start: Fraction, span: Fraction
               ) -> Iterable[tuple[Any, Fraction, Fraction]]:
    yield anim, start, span
    parts = getattr(anim, "animations", None)
    if not parts or getattr(anim, "rate_func", m.linear) is not m.linear:
        return
    try:
        _, placed = anim._laid_out()
    except (AttributeError, TypeError, ValueError):
        return
    for part, window in zip(parts, placed, strict=False):
        a, b = Fraction(window[3]), Fraction(window[4])
        yield from _timed_one(part, start + a * span, (b - a) * span)


def _styled_in(mob: m.Mobject) -> list[m.Mobject]:
    """The styled mobjects (those with `restroke`) in a mobject's family, outermost first."""
    out: list[m.Mobject] = []
    stack = [mob]
    while stack:
        x = stack.pop()
        if callable(getattr(x, "restroke", None)):
            out.append(x)
            continue
        stack.extend(reversed(x.submobjects))
    return out


def _widths_for(copy: m.Mobject, shot: Shot) -> m.Mobject:
    """A copy restroked for `shot` keeping its points, dashes, colors, and opacities as they
    were: a key that changes stroke widths only (a fade or a draw of the same mobject keeps
    its own; a dashed path is cut again for the new shot when the play ends)."""
    saved = []
    for leaf in copy.family_members_with_points():
        try:
            saved.append((leaf, leaf.points.copy(), leaf.paint.dash, np.array(leaf.stroke_rgbas),
                          np.array(leaf.background_stroke_rgbas), np.array(leaf.fill_rgbas)))
        except (AttributeError, TypeError, ValueError):
            continue
    copy.restroke(shot)
    for leaf, pts, dash, stroke, back, fill in saved:
        try:
            if leaf.points.shape != pts.shape or not np.array_equal(leaf.points, pts):
                leaf.set_points(pts)
            if leaf.paint.dash != dash:
                leaf.paint = leaf.paint.but(dash=dash)
            leaf.stroke_rgbas = stroke
            leaf.background_stroke_rgbas = back
            leaf.fill_rgbas = fill
        except (AttributeError, TypeError, ValueError):
            continue
    return copy


class _ZoomFollow(m.Transform):
    """A zoom's restroke of a styled mobject the zoom's play brings in (`FlatMixin.
    _zoom_followers`): widths only, from the frame's width as its introducer begins to the
    zoom's at its end, in step with the zoom's progress. When it ends, a figure's look
    records the zoom's shot (`look.shot_width`), so a tween of the figure that settles later
    repaints it at the new width."""

    _flat_zoom_follow = True

    @classmethod
    def make(cls, scene: Any, mob: m.Mobject, w1: float, rf: Callable[[float], float],
             zs: Fraction, zd: Fraction, ta: Fraction) -> m.Animation:
        end = zs + zd
        if ta >= end:  # it comes in after the zoom: at the new width from the start
            tween = cls(scene, mob, w1, lambda u: 1.0, Fraction(1, 30))
        else:
            span = end - ta
            zs_, zd_, ta_, span_ = float(zs), float(zd), float(ta), float(span)

            def rate(u: float) -> float:  # read as it plays (a log zoom's rate reads its start)
                pa = 0.0 if ta_ <= zs_ else float(rf((ta_ - zs_) / zd_))
                t = ta_ + float(u) * span_
                p = 0.0 if t <= zs_ else float(rf(min(1.0, (t - zs_) / zd_)))
                return 1.0 if pa >= 1.0 - 1e-12 else (p - pa) / (1.0 - pa)

            tween = cls(scene, mob, w1, rate, span)
        # the same instant as its introducer, exactly: begun after it there, it shares the leaves
        return m.Succession(m.Wait(ta), tween) if ta > 0 else tween

    def __init__(self, scene: Any, mob: m.Mobject, w1: float, rate: Callable[[float], float],
                 run_time: Fraction) -> None:
        self.flat_scene, self.w1 = scene, float(w1)
        super().__init__(mob, keys=(lambda c: _widths_for(c, Shot(scene._frame_width())),
                                    lambda c: _widths_for(c, Shot(self.w1))),
                         run_time=max(run_time, Fraction(1, 1000)), rate_func=rate)

    def finish(self) -> None:
        super().finish()
        look = getattr(self.mobject, "look", None)
        if look is not None and hasattr(look, "shot_width"):
            try:
                from dataclasses import replace

                self.mobject.look = replace(look, shot_width=self.w1)
            except (TypeError, ValueError, AttributeError):
                pass


def _walk(anim: Any) -> Iterable[Any]:
    """An animation and every animation under it."""
    stack = [anim]
    while stack:
        a = stack.pop()
        yield a
        stack.extend(getattr(a, "animations", ()) or ())


class _Screen(m.VGroup):
    """The screen layer (bible § 11.11): a plain group, so its members can be added and taken
    out as the scene runs."""


class _Breath:
    """The breathing drift's state: the offset from the base pose (in frame widths), the zoom
    (a fraction), and whether the next breath goes out or home."""

    def __init__(self, seed: int) -> None:
        self.rng = np.random.default_rng(seed)
        self.reset()

    def reset(self) -> None:
        self.offset = np.zeros(2)
        self.zoom = 0.0
        self.out = True
        self.pending: tuple | None = None  # the pause's half of the last breath

    def step(self, seconds: float) -> tuple[np.ndarray, float]:
        """The next offset and zoom after a breath of `seconds`."""
        if self.out:
            angle = float(self.rng.uniform(0.0, 2 * math.pi))
            amp = float(self.rng.uniform(*BREATH["offset"]))
            target = amp * np.array([math.cos(angle), math.sin(angle)])
            zoom = -float(self.rng.uniform(*BREATH["zoom"]))
        else:
            target, zoom = np.zeros(2), 0.0
        reach = BREATH["speed"] * max(0.0, seconds)
        move = target - self.offset
        dist = float(np.linalg.norm(move))
        if dist > reach > 0:
            move *= reach / dist
        elif reach <= 0:
            move *= 0.0
        dz = float(np.clip(zoom - self.zoom, -reach, reach))
        self.offset = self.offset + move
        self.zoom = self.zoom + dz
        self.out = not self.out
        return self.offset.copy(), self.zoom


class FlatMixin(ScoreMixin):
    """The film's scene behavior, for a `Scene` or `ThreeDScene` (bible § 11.11).

    Class attributes set by a part's scene: `section` (the line file's stem), `part` (None for
    the class name), `background`, `lift` (Δ of the ground's lift; 0 for none), `start_width`,
    `start_center`, and `voice` (the scene's default voice, the narrator).

    Attributes:
        ground: The ground with its lift (`world.Ground`); in 2D in the screen layer, in a
            `TiltScene` a child of the frame lying in the plane.
        screen: The screen layer: a child of the camera's frame in 2D, pinned in 3D.
    """

    section: ClassVar[str] = ""
    part: ClassVar[str | None] = None
    background: ClassVar[Any] = st.GROUND
    lift: ClassVar[float] = 8.0
    start_width: ClassVar[float] = st.STREET
    start_center: ClassVar[tuple[float, float]] = (0.0, 0.0)
    voice = cast.NARRATOR

    ground: Any
    screen: m.VGroup

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        # the film's rates (bible § 13.3); the CLI's --fps (a 15 fps draft) is kept, ManimGX's
        # default of 60 is not
        if m.config.frame_rate == 60:
            m.config.frame_rate = 30
        m.config.simulation_rate = 30
        super().__init__(*args, **kwargs)

    # ── setup ───────────────────────────────────────────────────────────────────────────
    @property
    def _3d(self) -> bool:
        return bool(getattr(self, "three_d", False))

    def _orient(self) -> None:
        """A 3D scene's camera before anything is added (overridden by `TiltScene`)."""

    @classmethod
    def _lift_value(cls) -> float:
        """The ground's lift Δ: the class attribute `lift`, which `TiltScene`'s method `lift`
        shadows there (a `TiltScene` subclass's `lift = 3.0` is kept as `_ground_lift`)."""
        for klass in cls.__mro__:
            if "_ground_lift" in klass.__dict__:
                return float(klass.__dict__["_ground_lift"])
            value = klass.__dict__.get("lift")
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
        return 8.0

    def setup(self) -> None:
        """Prepare the scene (bible § 11.11): the background, the camera frame in the scene, the
        screen layer and the ground, the frame at `start_width` and `start_center`, the current
        shot, one silent stereo sample (so the part's track is stereo), and the part's lines
        with the cursor on the first."""
        super().setup()
        from flatland import world

        self._orient()
        cam = self.camera
        cam.background_color = m.ManimColor(self.background)
        frame = cam.frame
        self.add(frame)
        self.screen = _Screen()
        self.screen_live = _Screen()
        self._ground_cover: m.Mobject | None = None
        self._blind: m.Mobject | None = None
        self.ground = world.Ground(lift=self._lift_value())
        if self._3d:
            self.add_fixed_in_frame_mobjects(self.screen, self.screen_live)
            if self._lift_value() > 0:
                frame.add(self.ground)
                cover = m.Rectangle(width=SCREEN_W, height=SCREEN_H, stroke_width=0)
                cover.set_fill(m.ManimColor(self.background), opacity=0.0)
                cover.set_z_index(Z.GROUND + 1)
                frame.add(cover)
                self._ground_cover = cover
        else:
            frame.add(self.screen)
            self.add(self.screen_live)  # not the frame's child: frame tweens never touch it
            self.add_to_screen(self.ground)  # laid out on the 8-unit screen frame
        k = float(self.start_width) / self._frame_width()
        frame.scale(k, about_point=m.ORIGIN, scale_stroke=True)
        frame.shift(_point(self.start_center))
        st.set_shot(float(self.start_width))
        self.add_sound(m.Sound(np.zeros((1, 2), np.float32), rate=48_000))
        self._load_lines()
        self._breath = _Breath(sum(map(ord, type(self).__name__)) + 1884)
        self._base: tuple[np.ndarray, float] = (self._frame_center(), self._frame_width())
        self._live_pose: tuple[np.ndarray, float] = (self._frame_center(), self._frame_width())
        self._strips: dict[int, Any] = {}  # the latest strip of each row (sight(row=))
        self._old_strips: list[Any] = []  # replaced strips still showing, until they hide
        self._following: Callable[..., None] | None = None
        self._carry: list[m.Animation] = []
        self._quotes: list[m.Mobject] = []
        self._pending: list[tuple[m.Animation, Callable[[], None]]] = []  # cuts not played yet
        self._drifts: dict[int, tuple[m.Mobject, Callable[..., None]]] = {}
        self._spoken: dict[str, tuple[float, Any]] = {}  # line id: (start, the head it played)
        self._tail_end = 0.0  # when the last reverb tail stops ringing (ruling 23b)
        self._closed = False

    @property
    def _strip(self) -> Any:
        """The strip of row 0 (the attribute the first pass kept), or None."""
        return self.__dict__.get("_strips", {}).get(0)

    @_strip.setter
    def _strip(self, value: Any) -> None:
        strips = self.__dict__.setdefault("_strips", {})
        if value is None:
            strips.pop(0, None)
        else:
            strips[0] = value

    def add(self, *mobjects: Any) -> Any:
        """`Scene.add`; a `world.Rain` made with `area=None` and no `frame` is given the
        camera's frame (and seeded there), so it fills the view as the camera moves. A member
        of the screen layer (or of the camera frame's family) stays where it is: adding it
        again would split the group that holds it (`Scene.add` takes a held member out of
        its group's place), and with it the frame's family or the pinned layer."""
        for mob in mobjects:
            if isinstance(mob, _world.Rain) and mob.area is None and mob.frame is None:
                mob.frame = self.camera.frame
                area = mob._area_now()
                mob._seed_streaks(area, full=True)
                mob._draw(area)
        held = self._held_parents() if mobjects else {}
        rest = [mob for mob in mobjects if id(mob) not in held]
        if not rest:
            return self
        return super().add(*rest)  # type: ignore[misc]

    def remove(self, *mobjects: Any) -> Any:
        """`Scene.remove`, except that a member of the screen layer (or of the camera frame's
        family: the 2D screen layer, a `TiltScene`'s ground) is taken out of the group that
        holds it, at any depth. So a remover (`m.FadeOut`, `m.Uncreate`, `m.ShrinkToCenter`)
        of a screen-layer member is safe: `Scene.remove` would split the group, taking the
        camera frame out of the scene in 2D (its updaters stop: `follow`) and the pinned layer
        out of it in 3D (members added later were not drawn)."""
        held = self._held_parents() if mobjects else {}
        rest = []
        for mob in mobjects:
            parent = held.get(id(mob))
            if parent is not None:
                parent.remove(mob)
            else:
                rest.append(mob)
        if not rest:
            return self
        return super().remove(*rest)  # type: ignore[misc]

    def _held_parents(self) -> dict[int, m.Mobject]:
        """The parent of every mobject held below the camera frame, the screen layer, and the
        live screen layer (not those three themselves), by id."""
        roots = [self.__dict__.get(name) for name in ("screen", "screen_live")]
        frame = getattr(getattr(self, "camera", None), "frame", None)
        parents: dict[int, m.Mobject] = {}
        stack = [r for r in (frame, *roots) if r is not None]
        while stack:
            mob = stack.pop()
            for child in mob.submobjects:
                if id(child) not in parents:
                    parents[id(child)] = mob
                    stack.append(child)
        for root in roots:  # the layers themselves are added and removed as they are
            if root is not None:
                parents.pop(id(root), None)
        return parents

    def view_rect(self) -> tuple[float, float, float, float]:
        """The frame's present rectangle in world units, (x0, y0, x1, y1): for areas that
        follow the shot (`Crowd.random(area=)`, `chroma.drain(top=, bottom=)`)."""
        c, w, h = self._frame_center(), self._frame_width(), self._frame_height()
        return (float(c[0] - w / 2), float(c[1] - h / 2), float(c[0] + w / 2), float(c[1] + h / 2))

    def _load_lines(self) -> None:
        self._part_lines: list[Line] = []
        self._cursor = 0
        if not self.section:
            return
        book = _lines.load(self.section)
        if book.parts:
            name = self._part_name()
            try:
                self._part_lines = book.part(name)
            except KeyError:
                parts = ", ".join(p.scene for p in book.parts)
                raise ValueError(f"{name} is not a part of {self.section} (its parts: {parts}); "
                                 "name the class as the line file does, or set `part`") from None
        else:
            self._part_lines = list(book.lines.values())

    # ── the book ────────────────────────────────────────────────────────────────────────
    @property
    def book(self) -> Section:
        """The section's line file (`flatland.lines.load(section)`)."""
        return _lines.load(self.section)

    @property
    def part_lines(self) -> list[Line]:
        """The part's lines, in order."""
        return list(self._part_lines)

    def _next(self) -> Line | None:
        return self._part_lines[self._cursor] if self._cursor < len(self._part_lines) else None

    def _take(self, line_id: str, *, title: bool = False) -> Line:
        """The part's next line, which must be `line_id` (the book is spoken in order and whole,
        brief § 1); a title line only for `part_open`."""
        nxt = self._next()
        if nxt is None:
            raise ValueError(f"{line_id}: every line of {self._part_name()} has been spoken")
        if line_id != nxt.id:
            ids = [ln.id for ln in self._part_lines]
            if line_id in ids:
                raise ValueError(f"{line_id} is not the next line of {self._part_name()}: {nxt.id} "
                                 "is (the book is spoken in order and whole)")
            raise ValueError(f"{line_id} is not a line of {self._part_name()} "
                             f"({ids[0]} to {ids[-1]})" if ids else f"{line_id}: the part has no lines")
        if nxt.kind == "title" and not title:
            raise ValueError(f"{line_id} is a title line: part_open speaks it, with its card")
        return nxt

    def line(self, line_id: str, *animations: m.Animation, cues: Sequence[str] = (),
             pause: float | None = None, breathe: bool = True, speaker: Any = None,
             label_at: Any = None) -> m.Speech:
        """Speak one line of the part, with its animations, then wait its pause.

        The line must be the part's next unspoken one. With `cues`, each animation starts on its
        phrase (`lines.cue`) and lasts at least as long as its words; without, every animation
        spans the whole line. The play also carries the breathing drift (bible § 8.2) unless
        `breathe` is False, a camera move is among the animations, or `follow` runs; the speaker
        label if the line has one (beside `speaker`, else in the screen layer's lower left, with
        0.3 s fades); the dagger if the line is a footnote; and `speaker.speak()` if `speaker`
        is given and the line is not the narrator's. The pause breathes on.

        A line holds the scene only until its last word's end plus 0.35 s, or until its
        animations end if later (docs/rulings.md 23b): a reverberant voice's tail (the Sphere,
        his unseen voice, the Point, Pantocyclus, the herald, the crowd) plays on under the
        pause and the next line, without a caption and without ducking the music.

        Args:
            line_id: The line's id ("s04.012").
            *animations: One per cue, in order, or any number without cues.
            cues: Phrases of the line, in order, that the animations start on.
            pause: Seconds after the line; None for the line file's.
            breathe: Whether the camera breathes.
            speaker: The figure who speaks (its label goes beside it, it gives off speech
                rings), or None.
            label_at: Where the label goes: None or "beside" (beside the speaker if in view,
                else the screen layer's lower left), "screen_ll", "screen_lr", or a world point.

        Returns:
            The speech.

        Raises:
            ValueError: If the line is not the next one, is a title line, or the cues and the
                animations do not pair up.
        """
        ln = self._take(line_id)
        return self._speak(ln, animations, cues, pause, breathe, speaker, label_at)

    def _speak(self, ln: Line, animations: Sequence[m.Animation], cues: Sequence[str],
               pause: float | None, breathe: bool, speaker: Any, label_at: Any) -> m.Speech:
        from manimgx.audio import spans, times

        if cues and len(cues) != len(animations):
            raise ValueError(f"{ln.id}: {len(cues)} cues for {len(animations)} animations: give "
                             "one animation per cue")
        # a cut written as a statement before the line (`cut_to`, `cover(run_time=0)`) lands
        # now, so the breath, the label, and the dagger are made for the frame the line shows
        self._apply_pending(animations)
        script = _lines.cue(ln.text, *cues) if cues else ln.text
        text, found = spans(script)
        if found and len(found) != len(animations):
            raise ValueError(f"{ln.id}: {len(found)} cued spans for {len(animations)} animations")
        # ruling 23b: the head holds the scene; a reverb tail rings on under what follows
        speech, tail, hold = split_speech(self.speech(text, cast.voice(ln.speaker)))
        duration = float(speech.duration)
        parts: list[Any] = [speech]
        end = duration
        waiting_move = False
        for anim, span in zip(animations, found or [None] * len(animations), strict=True):
            start, stop = (0.0, duration) if span is None else times(speech, span)
            anim.run_time = max(float(anim.run_time), stop - start)
            parts.append(m.Succession(m.Wait(start), anim) if start > 0 else anim)
            end = max(end, start + float(anim.run_time))
            waiting_move = waiting_move or (start > 0 and self._moves_camera(anim))
        if waiting_move:
            parts.append(self._frame_by_frame(end))
        wait = float(ln.pause if pause is None else pause)
        if ln.label and end < LABEL_MIN and wait > 0:  # the label stays into the pause
            extra = min(LABEL_MIN - end, wait)
            end, wait = end + extra, wait - extra
        moving = any(self._moves_camera(a) for a in animations)
        if breathe and not moving and self._following is None:
            first = self._breath_line(end, wait)
            if first is not None:
                parts.extend(first)
        else:
            self._breath.pending = None
        shown: list[tuple[m.Mobject, bool]] = []
        if ln.label:
            mob, on_screen = self._label(ln, speaker, label_at)
            parts.append(self._shown_for(mob, end))
            shown.append((mob, on_screen))
            if end > float(speech.duration) + 1e-9:
                parts.append(m.Wait(end))  # the play lasts as long as the label shows
        if ln.kind == "footnote":
            mob = self._dagger()
            parts.append(self._shown_for(mob, end))
            shown.append((mob, True))
        if speaker is not None and ln.speaker != "narrator" and callable(getattr(speaker, "speak", None)):
            parts.append(speaker.speak())
        quotes, self._quotes = self._quotes, []
        t0 = float(self.time)
        if tail is not None and hold is not None:  # placed now, from the play's start
            self.add_sound(tail, time_offset=hold)
            self._tail_end = max(float(self.__dict__.get("_tail_end", 0.0)),
                                 t0 + float(hold) + float(tail.duration))
        self.play(m.AnimationGroup(*parts))
        self.record_line(t0, speech)
        self.__dict__.setdefault("_spoken", {})[ln.id] = (t0, speech)
        for mob, on_screen in shown:
            if on_screen:
                self.remove_from_screen(mob)
            else:
                self.remove(mob)
        self._cursor += 1
        self._pause(wait, quotes)
        return speech

    def say(self, script: str, *animations: m.Animation, voice: Any = None) -> m.Speech:
        """`Scene.say` (bracketed spans, one animation each), with docs/rulings.md 23b: the
        speech's head holds the scene and its reverb tail rings on as a plain sound; recorded
        as `ScoreMixin.say` records it. For text outside the line files; the book is spoken by
        `line`.

        Args:
            script: What to say, with a bracketed span per animation (or none).
            *animations: The animations, one per span.
            voice: Who says it; None for the scene's voice (the narrator).

        Returns:
            The head of the speech (its words, its duration as it holds the scene).
        """
        from manimgx.audio import spans, times

        text, found = spans(script)
        if found and len(found) != len(animations):
            raise ValueError(f"{len(found)} bracketed spans for {len(animations)} animations: give "
                             "one animation per span")
        speech, tail, hold = split_speech(self.speech(text, voice))
        parts: list[Any] = [speech]
        waiting_move = False
        for anim, span in zip(animations, found or [None] * len(animations), strict=True):
            start, stop = (0.0, float(speech.duration)) if span is None else times(speech, span)
            anim.run_time = max(float(anim.run_time), stop - start)
            parts.append(m.Succession(m.Wait(start), anim) if start > 0 else anim)
            waiting_move = waiting_move or (start > 0 and self._moves_camera(anim))
        if waiting_move:
            parts.append(self._frame_by_frame(float(speech.duration)))
        t0 = float(self.time)
        if tail is not None and hold is not None:
            self.add_sound(tail, time_offset=hold)
            self._tail_end = max(float(self.__dict__.get("_tail_end", 0.0)),
                                 t0 + float(hold) + float(tail.duration))
        self.play(m.AnimationGroup(*parts))
        self.record_line(t0, speech)
        return speech

    def _pause(self, seconds: float, quotes: Sequence[m.Mobject] = ()) -> None:
        """The line's pause: the rest of the breath, and the fade-outs of the line's quotations
        1 s after its end (carried into the next play if they do not fit)."""
        parts: list[m.Animation] = []
        later: list[m.Animation] = []
        for q in quotes:
            fade = m.FadeOut(q, run_time=0.6)
            if seconds >= 1.6:
                parts.append(m.Succession(m.Wait(1.0), fade))
            else:
                delay = max(0.0, 1.0 - seconds)
                later.append(m.Succession(m.Wait(delay), fade) if delay > 0 else fade)
        if seconds > 0:
            second = self._breath_pause(seconds)
            if second is not None:
                parts.extend(second)
            self.play(m.AnimationGroup(m.Wait(seconds), *parts))
        else:
            self._breath.pending = None
        self._carry.extend(later)  # into the next play, once this pause is over

    def lines_until(self, last_id: str, *, breathe: bool = True) -> None:
        """Speak every remaining line of the part up to and including `last_id`, with breathing
        only, for passages whose one visual idea is already playing.

        Args:
            last_id: The last line to speak.
            breathe: Whether the camera breathes.
        """
        ids = [ln.id for ln in self._part_lines[self._cursor:]]
        if last_id not in ids:
            raise ValueError(f"{last_id} is not among the part's unspoken lines")
        while True:
            nxt = self._next()
            assert nxt is not None
            self.line(nxt.id, breathe=breathe)
            if nxt.id == last_id:
                return

    def beat(self, seconds: float, *animations: m.Animation, breathe: bool = True) -> None:
        """Play animations without narration (or only breathe) for `seconds`, or as long as the
        longest animation.

        Args:
            seconds: The beat's length.
            *animations: What plays.
            breathe: Whether the camera breathes (not if an animation moves it).
        """
        anims = list(animations)
        length = max([float(seconds)] + [float(a.run_time) for a in anims])
        if length <= 0:
            return
        self._apply_pending(anims)  # a cut written before the beat lands now: the breath follows it
        parts: list[m.Animation] = [m.Wait(float(seconds))] if seconds > 0 else []
        parts += anims
        moving = any(self._moves_camera(a) for a in anims)
        if breathe and not moving and self._following is None:
            first = self._breath_line(length, 0.0)
            if first is not None:
                parts.extend(first)
        self.play(m.AnimationGroup(*parts))

    def predict(self, line_id: str, phrase: str | None = None, *, edge: str = "start") -> float:
        """The scene time at which a phrase of an upcoming line will be spoken, if the lines
        from the cursor on are spoken back to back with their file pauses (script/s12b, s13,
        s14 LR13). The speeches come from the voice cache (or are spoken now); each line
        counts for the time it holds the scene, its last word's end plus 0.35 s for a voice
        that rings on (docs/rulings.md 23b). A line whose animations outlast its words, or a
        `pause=` given in the scene, moves everything after it: predict after such a line, or
        add the difference.

        Args:
            line_id: An unspoken line of the part.
            phrase: Words of that line; None for its first word.
            edge: "start" (the first word's start) or "end" (the last word's end).

        Returns:
            Scene seconds.

        Raises:
            ValueError: If the line is not an unspoken line of the part, or the phrase is not
                in it.
        """
        ids = [ln.id for ln in self._part_lines]
        if line_id not in ids or ids.index(line_id) < self._cursor:
            raise ValueError(f"{line_id} is not an unspoken line of {self._part_name()}")
        t = float(self.time)
        j = ids.index(line_id)
        for ln in self._part_lines[self._cursor:j]:
            t += _held(self.speech(ln.text, cast.voice(ln.speaker))) + float(ln.pause)
        ln = self._part_lines[j]
        sp = self.speech(ln.text, cast.voice(ln.speaker))
        return t + _phrase_time(sp.words, phrase, edge, f"{ln.id} (predict)")

    def time_of(self, line_id: str, phrase: str | None = None, *, edge: str = "start") -> float:
        """The scene time of a phrase of a line of the part: as it was spoken, for a line
        already spoken, or as `predict` expects it, for a later one (script/s13.md and
        s15.md: an animation started ahead of a word, a glass that runs until a later line's
        "fallen", a dance timed to a feature's hit).

        Args:
            line_id: A line of the part.
            phrase: Words of that line; None for its first word.
            edge: "start" (the first word's start) or "end" (the last word's end).

        Returns:
            Scene seconds.

        Raises:
            ValueError: If the line is not in the part, or the phrase is not in it.

        Example:
            `seconds = self.time_of("s15.051", "fallen", edge="end") - self.time`
        """
        spoken = self.__dict__.get("_spoken", {})
        if line_id in spoken:
            t0, speech = spoken[line_id]
            return float(t0) + _phrase_time(speech.words, phrase, edge, line_id)
        return self.predict(line_id, phrase, edge=edge)

    # ── structure ───────────────────────────────────────────────────────────────────────
    def _card_placed(self, cue: str) -> bool:
        state = self.__dict__.get("_score")
        if state is None:
            return False
        now = float(self.time)
        return any(e.op == "sting" and e.name.startswith("card_") and abs(e.time - now) < 0.05
                   for e in state.events)

    def _is_first_part(self) -> bool:
        if not self._part_lines:
            return True
        first_of_book = next(iter(self.book.lines))
        return self._part_lines[0].id == first_of_book

    def _is_last_part(self) -> bool:
        if not self._part_lines:
            return True
        return self._part_lines[-1].id == list(self.book.lines)[-1]

    def part_open(self, card: str | None = None) -> None:
        """Open the part (bible § 7.3, § 9). A section's first part: the card phrase, then the
        section card fading in (its rules drawing outward), the title line read under it with
        its pause, and the card fading out to the bare ground. In 3D, with the camera already
        tilted or a cover already up (S18A opens in black at phi 89°), the card is pinned over
        them (it holds still while the title is read); else it lies in the world over the
        frame, as in 2D. A later part: 0.6 s from the bare ground into the world, the
        screen-layer members already added fading in with it (the veil lies above them; in 3D
        it is a path of the ground's color, since a translucent image over the 3D world draws as
        if opaque). A part without a title line (the front matter, the Part II title) opens
        itself; a scene with `section = ""` speaks nothing. A cut written as a statement before
        it lands first.

        Args:
            card: The card phrase; None for the section's (sound.md § 2.3: `card_flat` § 1 to
                § 7, § 11, § 12; `card_color` § 8 to § 10; `card_line` § 13, § 14;
                `card_stranger` § 15 to § 17; `card_space` § 18, § 19; `card_point` § 20;
                `card_late` § 21, § 22), unless one was stung at this moment already; "" for
                none.
        """
        if not self.section or not self._part_lines:
            return
        self._apply_pending()  # a cut written before the first frame: the card goes over it
        first = self._part_lines[0]
        if self._is_first_part():
            if first.kind != "title" or self._cursor != 0:
                return
            from flatland import cards

            cue = card_cue(self.section) if card is None else card
            if cue and not self._card_placed(cue):
                self.sting(cue)
            c = cards.section_card(self.section)
            # in 3D, a camera already tilted (S18A opens at phi 89°) or a cover already up
            # (S18A opens in black) would hide a card lying in the world: it is pinned over them
            pinned = self._3d and (abs(float(self.camera.get_phi())) > 1e-3 or self._covered())
            if pinned:
                self.add_to_screen(c)  # z 30, over the cover (19)
            else:
                self._place_in_world(c)
                self.add(c)  # at full opacity: show() fades it up from nothing from its first frame
            self.play(c.show(0.6))
            self._speak(self._take(first.id, title=True), (), (), None, True, None, None)
            self.play(c.hide(0.6))
            if pinned:
                self.remove_from_screen(c)
            else:
                self.remove(c)
            return
        veil = self._ground_veil(opacity=1.0)
        self.play(veil.animate(run_time=0.6).set_opacity(0.0))
        self.remove_from_screen(veil)

    def part_close(self, *, to: str = "auto") -> None:
        """Close the part: every line must have been spoken; every attached strip hides; the
        picture fades to black in 1.0 s after a section's last part, else to the bare ground in
        0.6 s (the screen layer's members under it too). The score's beds fade over the
        scene's last 2.0 s or are carried (ScoreMixin, docs/sound.md § 7.3). A reverb tail
        still ringing then rings out over the closed picture (`tear_down` waits for it).

        Args:
            to: "auto", or "black", "ground" (the prologue's last shot: `PrologueScene`), or
                "none" to force one.

        Raises:
            ValueError: Naming the part's lines not spoken.
        """
        rest = self._part_lines[self._cursor:]
        if rest:
            ids = ", ".join(ln.id for ln in rest[:12]) + (" ..." if len(rest) > 12 else "")
            raise ValueError(f"{self._part_name()} closes with {len(rest)} lines not spoken: {ids}")
        mode = to
        if mode == "auto":
            mode = "black" if self._is_last_part() else "ground"
        if mode not in ("black", "ground", "none"):
            raise ValueError(f"to is 'auto', 'black', 'ground' or 'none', not {to!r}")
        anims: list[m.Animation] = []
        run = 1.0 if mode == "black" else 0.6
        for strip in self._take_strips(None):
            anims.append(strip.hide(run_time=min(run, 0.6)))
        if mode == "black":
            veil = self.veil(st.POINT_VOID, 0.0, z=Z.CARD + 10)
            anims.append(veil.animate(run_time=run).set_fill(opacity=1.0))
        elif mode == "ground":
            veil = self._ground_veil(opacity=0.0)
            anims.append(veil.animate(run_time=run).set_opacity(1.0))
        if anims:
            self.play(m.AnimationGroup(*anims))
        self.unfollow()
        self._closed = True

    # ── the camera ──────────────────────────────────────────────────────────────────────
    def _frame_points(self) -> np.ndarray:
        return np.asarray(self.camera.frame.points)

    def _frame_center(self) -> np.ndarray:
        pts = self._frame_points()
        return (pts.min(axis=0) + pts.max(axis=0)) / 2

    def _frame_width(self) -> float:
        pts = self._frame_points()
        return float(pts[:, 0].max() - pts[:, 0].min())

    def _frame_height(self) -> float:
        pts = self._frame_points()
        return float(pts[:, 1].max() - pts[:, 1].min())

    def _rebase(self) -> None:
        self._base = (self._frame_center(), self._frame_width())
        self._breath.reset()

    def _tag(self, anim: m.Animation, kind: str) -> m.Animation:
        anim._flat_move = kind  # type: ignore[attr-defined]
        return anim

    def _moves_camera(self, anim: Any) -> bool:
        cam = self.camera
        movers = {id(cam.frame), *(id(t) for t in cam.get_value_trackers())} if hasattr(
            cam, "get_value_trackers") else {id(cam.frame)}
        stack = [anim]
        while stack:
            node = stack.pop()
            if getattr(node, "_flat_breath", False):
                continue  # the library's own breath moves the frame but is not a camera move
            if getattr(node, "_flat_move", None):
                return True
            if id(getattr(node, "mobject", None)) in movers:
                return True
            stack.extend(getattr(node, "animations", ()) or ())
        return False

    def play(self, *animations: Any, **options: Any) -> None:
        """`Scene.play`, adding what the line before carried over, and taking the frame's pose
        as the base (and `style.shot`) after a camera move. A cut made but not given to this
        play (`cut_to`, `cover(run_time=0)` written as a statement) is made first, at once.

        A zoom restrokes what was in the scene when it was made; a styled mobject that an
        animation of the same play brings in (`other.appear()` on a zoom's line, s12.034) is
        restroked with the zoom from the moment it comes in (`_zoom_followers`). When a play
        that changed the frame's width ends, every styled mobject is restroked for the new
        shot (`restroke_all`), so a path whose restroke a later tween took over (a dissolve,
        a fade, a recolor, or a motion begun during the zoom: ManimGX lets a tween begun later
        take a leaf over) rests at the right width."""
        carried, self._carry = getattr(self, "_carry", []), []
        self._apply_pending(animations)
        moved = any(self._moves_camera(a) for a in animations)
        w_before = self._frame_width()
        followers = self._zoom_followers(animations) if moved and not options else []
        super().play(*animations, *carried, *followers, **options)  # type: ignore[misc]
        if moved and hasattr(self, "_breath"):
            self._rebase()
            st.set_shot(self._frame_width())
            if (abs(self._frame_width() / max(w_before, 1e-12) - 1.0) > 1e-9
                    and not any(getattr(x, "_flat_restroke", True) is False
                                for a in animations for x in _walk(a))):
                self._restroke_after_zoom()

    def _zoom_followers(self, animations: Sequence[Any]) -> list[m.Animation]:
        """Restroke tweens for the styled mobjects the play brings in (an introducer's,
        `appear`, `FadeIn`, `Create`) while a zoom of the same play restrokes the scene: each
        begins with the animation that brings its mobject in (begun together, the two share
        it, as a zoom's restroke and a figure's own tween do) and follows the zoom's width to
        its end, changing stroke widths only. Placed after every other part of the play, so
        the scene brings the mobject in with its introducer, not before."""
        timed = list(_timed(animations))
        zooms = [(a, t0, d) for a, t0, d in timed if getattr(a, "_flat_zoom", None) is not None]
        if not zooms:
            return []
        zoom, zs, zd = zooms[0]
        w1, rf = zoom._flat_zoom
        present = {id(x) for mob in self.mobjects for x in mob.get_family()}
        seen: set[int] = set()
        out: list[m.Animation] = []
        for a, ta, _ in timed:
            if not getattr(a, "introducer", False) or getattr(a, "_flat_zoom_follow", False):
                continue
            mob = getattr(a, "mobject", None)
            if mob is None:
                continue
            for styled in _styled_in(mob):
                if id(styled) in present or id(styled) in seen:
                    continue
                if any(x.updaters for x in styled.get_family()):
                    continue  # an updater owns it: `restroke_all` sets it when the play ends
                seen.add(id(styled))
                out.append(_ZoomFollow.make(self, styled, w1, rf, zs, zd, ta))
        return out

    def _bring(self, anim: m.Animation) -> None:
        """ManimGX's `Scene._bring` (what a play's animations act on that the scene lacks
        joins as the play begins; what an introducer brings in joins as it begins), with the
        introducer's promise covering its mobject's whole family and every promise made before
        anything is brought in (integration pass, December 26).

        ManimGX 0.1.1 promises only the introducer's own mobject, and only to the animations
        listed after it: a member of a group a `FadeIn` brings in, acted on by another
        animation of the play (a zoom's restroke of each styled member, `_zoom_followers`;
        `m.Indicate(box.dots[k])` beside `m.FadeIn(box)`; a door's `open` beside the house's
        `FadeIn`), joined the scene by itself at the play's start, at full opacity, before
        its group came in (s04, s07, s08, s12). A mobject the play only acts on, which no
        introducer brings in, still joins at the play's start, as before."""
        from manimgx.animation.timeline import AnimationGroup, _held, _lacks
        from manimgx.animation.transform import Transform

        promised: set[int] = set()

        def promise(a: m.Animation) -> None:
            if isinstance(a, AnimationGroup):
                for part in a.animations:
                    promise(part)
            elif a.is_introducer():
                for mob in _held(a.mobject):
                    promised.update(id(x) for x in mob.get_family())
            elif (isinstance(a, Transform) and a.replace_mobject_with_target_in_scene
                  and a.target_mobject is not None):
                promised.add(id(a.target_mobject))

        promise(anim)
        members = self.get_mobject_family_members()

        def visit(a: m.Animation) -> None:
            if isinstance(a, AnimationGroup):
                for part in a.animations:
                    visit(part)
            elif not a.is_introducer():
                for mob in _held(a.mobject):
                    if id(mob) not in promised and _lacks(mob, members):
                        self.add(mob)
                        members.extend(mob.get_family())

        visit(anim)

    def _apply_pending(self, animations: Sequence[Any] = ()) -> None:
        """Make the cuts that were made (`cut_to`, `cover(run_time=0)`) and are not among
        `animations`: written as statements, they take effect at once; played, they take
        effect as they begin."""
        pending = self.__dict__.get("_pending")
        if not pending:
            return
        self._pending = []
        inside = {id(x) for a in animations for x in _walk(a)}
        for anim, apply in pending:
            if id(anim) not in inside:
                apply()

    def _restroke_tweens(self, shot: Shot, run_time: float, rate_func: Callable[[float], float],
                         start: dict[str, float] | None = None) -> list[m.Animation]:
        """One restroke per styled mobject: a tween, or, for a mobject whose family has
        updaters (rain, the tesseract, the swept Cube) or that asks for it (`restroke_live`:
        `lineland.LineWorld`, whose updaters come and go), a restroke each frame for the
        frame's width then: its updater owns its points, so a tween's snapshot of them is no
        use. The frame's width at the start is read when the move begins (`start["w0"]`,
        which the frame's tween sets as it begins), or else on its first frame."""
        w1 = float(shot.width)
        begun = {} if start is None else start
        out: list[m.Animation] = []
        for mob in self._styled():
            if getattr(mob, "restroke_live", False) or any(x.updaters for x in mob.get_family()):
                def each(x: m.Mobject, a: float, w1: float = w1) -> None:
                    w0 = begun.setdefault("w0", self._frame_width())
                    x.restroke(Shot(w0 + (w1 - w0) * float(a)))

                out.append(m.UpdateFromAlphaFunc(mob, each, run_time=run_time, rate_func=rate_func))
            else:
                out.append(mob.animate(lambda x, s=shot: x.restroke(s), run_time=run_time,
                                       rate_func=rate_func))
        return out

    def _frame_move(self, center: np.ndarray | None, width: float | None, run_time: float,
                    rate_func: Callable[[float], float], *, restroke: bool,
                    log: bool = False) -> list[m.Animation]:
        """Tweens that take the frame to `center` and `width` (None for either: as it is) (and
        the pinned screen layer with it, in 3D), restroking styled mobjects for the new width;
        with `log`, the width moves geometrically.

        The move starts from the frame as it is when the tweens begin, not when they are made:
        a cut made in between (a `cut_to` or `cover(run_time=0)` written as a statement lands
        as the next play begins, and a `cut_to` on an earlier cue of the same line) is moved
        from, so a zoom or pan built for a line after a cut still lands on its own center and
        width.
        """
        c1 = None if center is None else np.asarray(center, dtype=float).copy()
        frame = self.camera.frame
        begun: dict[str, float] = {}
        if width is None:  # a pan: the width as the move begins
            w1 = None
            changing = False
        else:
            w1 = float(width)
            # a cut not made yet may change the width the move starts from
            changing = (abs(w1 / self._frame_width() - 1.0) > 1e-12
                        or bool(self.__dict__.get("_pending")))
            if log:
                rate_func = _log_rate(rate_func, begun, w1)

        def move(fr: m.Mobject) -> m.Mobject:
            pts = np.asarray(fr.points)
            c0 = (pts.min(axis=0) + pts.max(axis=0)) / 2
            w0 = float(pts[:, 0].max() - pts[:, 0].min())
            begun["w0"] = w0
            to = c0 if c1 is None else c1
            fr.shift(to - c0)
            if w1 is not None and w0 > 0 and abs(w1 / w0 - 1.0) > 1e-15:
                fr.scale(w1 / w0, about_point=to, scale_stroke=True)
            return fr

        self._move_rate = rate_func  # the frame's own rate (`zoom` hands it to `_zoom_followers`)
        anims: list[m.Animation] = [frame.animate(move, run_time=run_time, rate_func=rate_func)]
        if w1 is not None and self._3d and changing and self.screen.family_members_with_points():
            def grow(layer: m.Mobject) -> m.Mobject:
                w0 = self._frame_width()  # the frame as the move begins (it has not moved yet)
                if w0 > 0 and abs(w1 / w0 - 1.0) > 1e-15:
                    layer.scale(w1 / w0, about_point=m.ORIGIN, scale_stroke=True)
                return layer

            anims.append(self.screen.animate(grow, run_time=run_time, rate_func=rate_func))
        if restroke and changing:
            anims += self._restroke_tweens(Shot(w1), run_time, rate_func, begun)
        if self.screen_live.submobjects:
            anims.append(self._live_follow(run_time))
        return anims

    def _live_follow(self, run_time: float) -> m.Animation:
        """A procedure that carries the live screen layer with a frame move, step by step: it
        follows the frame's actual pose (`_sync_live`), after the frame's tweens have moved it,
        so several frame moves in one play compose for it as they do for the static layer. Its
        members are never tweened (their own updaters set their paint and points)."""

        def step(_: m.Mobject, a: float) -> None:
            self._sync_live()

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                     rate_func=m.linear, remover=True)

    @staticmethod
    def _frame_by_frame(run_time: float) -> m.Animation:
        """A procedure that does nothing but have its play computed frame by frame.

        ManimGX computes a play of pure tweens at once, beginning every part at the play's
        start; while a pan or zoom waits there behind its cue, the static screen layer (the
        ground's lift, a compass, a readout) is laid out where the move will end, and the frame
        shows bare background until the move begins (in the final render: s04.017 for 15
        frames, s10.053b for 3, s11.022a for 0.9 s). A procedure is not a tween, so its play is
        computed frame by frame and each part begins in its own window, as s07's anchoring pan
        did by hand. `line` and `say` add it to a play whose camera move waits for a cue.
        """
        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), lambda mob, a: None,
                                     run_time=max(float(run_time), 1e-3), rate_func=m.linear,
                                     remover=True)

    def _sync_live(self) -> None:
        """Bring the live screen layer to the frame as it is: scaled by the frame's change of
        width (about the layer's old center in 2D, about the origin in 3D, where it is pinned)
        and, in 2D, moved with the frame's center."""
        c_f, w_f = self._frame_center(), self._frame_width()
        pose = self.__dict__.get("_live_pose")
        live = self.__dict__.get("screen_live")
        if pose is not None and live is not None and live.submobjects:
            c, w = pose
            k = w_f / w if w > 0 else 1.0
            if self._3d:
                if abs(k - 1.0) > 1e-15:
                    live.scale(k, about_point=m.ORIGIN, scale_stroke=True)
            else:
                if abs(k - 1.0) > 1e-15:
                    live.scale(k, about_point=np.array([c[0], c[1], 0.0]), scale_stroke=True)
                d = c_f - c
                if abs(d[0]) > 1e-15 or abs(d[1]) > 1e-15:
                    live.shift(np.array([d[0], d[1], 0.0]))
        self._live_pose = (np.array(c_f, float), float(w_f))

    def shot(self, center: np.ndarray, width: float) -> None:
        """Cut: move and scale the frame at once (the screen layer with it), set the current
        shot, and restroke every styled mobject in the scene (bible § 8.1).

        Args:
            center: The frame's new center.
            width: The frame's new width, in units.
        """
        self._apply_pending()  # a cut written before it lands first, in the order written
        frame = self.camera.frame
        c0, w0 = self._frame_center(), self._frame_width()
        c1 = _point(center, float(c0[2]) if self._3d else 0.0)
        k = float(width) / w0
        frame.scale(k, about_point=c0, scale_stroke=True)
        frame.shift(c1 - c0)
        if self._3d:
            self.screen.scale(k, about_point=m.ORIGIN, scale_stroke=True)
        self._sync_live()
        st.set_shot(float(width))
        self.restroke_all()
        self._rebase()

    def pan(self, center: np.ndarray, *, run_time: float | None = None,
            rate_func: Callable[[float], float] | None = None) -> m.Animation:
        """The frame's move to `center` (bible § 8.2): at most a quarter of the frame's width a
        second, `smooth`; by default `max(1.5, distance / (0.2 × width))` seconds.

        Args:
            center: The new center.
            run_time: Seconds; None for the default.
            rate_func: The easing; None for `smooth`.

        Returns:
            The tween (a camera move: the line does not breathe). It moves the frame from
            where it is when it begins (after a cut made in between), keeping its width then.
        """
        c0, w = self._frame_center(), self._frame_width()
        c1 = _point(center, float(c0[2]))
        dist = float(np.linalg.norm((c1 - c0)[:2]))
        rt = max(1.5, dist / (0.2 * w)) if run_time is None else float(run_time)
        if dist > 1.5 * w:
            print(f"camera: a pan of {dist / w:.1f} frame widths; bible § 8.2 cuts instead "
                  "(shot)", file=sys.stderr)
        elif rt > 0 and dist / rt > 0.25 * w + 1e-9:
            print(f"camera: a pan at {dist / rt / w:.2f} frame widths a second; bible § 8.2 "
                  "allows 0.25", file=sys.stderr)
        anims = self._frame_move(c1, None, rt, rate_func or m.smooth, restroke=False)
        return self._tag(m.AnimationGroup(*anims), "pan")

    def zoom(self, width: float, center: np.ndarray | None = None, *, run_time: float | None = None,
             restroke: bool = True, rate_func: Callable[[float], float] | None = None,
             log: bool = False) -> m.Animation:
        """The frame's zoom to `width` (and move to `center`, one camera move), restroking every
        styled mobject in the same play so strokes keep their width on screen (bible § 8.1);
        the shot is set when it ends. At most ×2 in 1.2 s by default; between widths more
        than ×4 apart, bible § 8.2 cuts instead.

        Args:
            width: The new frame width, in units.
            center: The new center; None keeps it.
            run_time: Seconds; None for `max(1.2, 1.2 × log2(ratio))`.
            restroke: Whether styled mobjects are restroked.
            rate_func: The easing; None for `smooth`.
            log: Interpolate the width geometrically (an even ×2 per step of time).

        Returns:
            The tweens, one group (a camera move: the line does not breathe). They move the
            frame from where it is when they begin (after a cut made in between).
        """
        c0, w0 = self._frame_center(), self._frame_width()
        c1 = None if center is None else _point(center, float(c0[2]))
        ratio = max(width / w0, w0 / width)
        rt = max(1.2, 1.2 * math.log2(ratio)) if run_time is None else float(run_time)
        if ratio > 4.0 + 1e-9:
            print(f"camera: a zoom of ×{ratio:.1f}; bible § 8.2 cuts between levels more than ×4 "
                  "apart", file=sys.stderr)
        rf = rate_func or m.smooth
        anims = self._frame_move(c1, float(width), rt, rf, restroke=restroke, log=log)
        group = self._tag(m.AnimationGroup(*anims), "zoom")
        group._flat_restroke = bool(restroke)  # type: ignore[attr-defined]
        if restroke:  # its frame tween's own rate (a log zoom's reads the width it began at)
            group._flat_zoom = (float(width), self.__dict__.get("_move_rate", rf))  # type: ignore[attr-defined]
        return group

    def frame_on(self, *mobjects: m.Mobject, margin: float = 1.0,
                 run_time: float | None = None) -> m.Animation:
        """A zoom that fits mobjects, as `camera.auto_zoom` does (16:9 kept, `margin` added to
        the dimension they fill), through `zoom`.

        Args:
            *mobjects: What to fit.
            margin: Units added to the width (or height) they fill.
            run_time: Seconds; None for the zoom's default.
        """
        if not mobjects:
            raise ValueError("frame_on needs at least one mobject")
        lo = np.min([mob.get_corner(m.DL) for mob in mobjects], axis=0)
        hi = np.max([mob.get_corner(m.UR) for mob in mobjects], axis=0)
        w, h = float(hi[0] - lo[0]), float(hi[1] - lo[1])
        aspect = SCREEN_W / SCREEN_H
        width = (w + margin) if w / aspect >= h else (h + margin) * aspect
        center = (lo + hi) / 2
        return self.zoom(max(width, 1e-3), center, run_time=run_time)

    def follow(self, target: m.Mobject, *, lag: float = 0.5, deadzone: float = 0.3) -> None:
        """Follow a mobject (bible § 8.2): once it leaves the middle `deadzone` of the frame,
        the frame's center eases toward keeping it at the dead zone's edge with a `lag` time
        constant. An updater on the frame: the shot's plays run frame by frame (bible § 13).

        Args:
            target: What to follow (a figure's centroid, or a mobject's center).
            lag: The time constant, in seconds.
            deadzone: The middle share of the frame's width and height where it may move freely.
        """
        self.unfollow()
        frame = self.camera.frame
        half = float(deadzone) / 2
        where = target.centroid if callable(getattr(target, "centroid", None)) else target.get_center

        def chase(fr: m.Mobject, dt: float) -> None:
            pts = np.asarray(fr.points)
            lo, hi = pts.min(axis=0), pts.max(axis=0)
            c = (lo + hi) / 2
            size = hi - lo
            off = np.asarray(where(), float) - c
            excess = np.zeros(3)
            for i in (0, 1):
                room = half * size[i]
                if abs(off[i]) > room:
                    excess[i] = off[i] - math.copysign(room, off[i])
            if np.any(excess):
                move = excess * (1.0 - math.exp(-max(0.0, dt) / max(1e-3, lag)))
                fr.shift(move)
                self._sync_live()

        frame.add_updater(chase)
        if hasattr(frame, "_stamp"):
            from manimgx.animation import clock

            frame._stamp(clock.now, recursive=False)
        self._following = chase

    def unfollow(self) -> None:
        """Stop following; the frame's pose becomes the base."""
        if getattr(self, "_following", None) is not None:
            self.camera.frame.remove_updater(self._following)
            self._following = None
            self._rebase()

    # ── the breath ──────────────────────────────────────────────────────────────────────
    def _breath_line(self, line: float, pause: float) -> list[m.Animation] | None:
        """The breath's tweens over a line of `line` seconds (and the pause's half, kept for
        `_breath_pause`)."""
        total = line + max(0.0, pause)
        if total < 0.05 or line <= 0:
            self._breath.pending = None
            return None
        base_c, base_w = self._base
        c_now, w_now = self._frame_center(), self._frame_width()
        exp_c = base_c.copy()
        exp_c[:2] += self._breath.offset * base_w
        exp_w = base_w * (1.0 + self._breath.zoom)
        if (np.linalg.norm((c_now - exp_c)[:2]) > 1e-3 * base_w or abs(w_now / exp_w - 1.0) > 1e-3
                or abs(c_now[2] - exp_c[2]) > 1e-6):
            self._rebase()  # the frame was moved behind the library's back: breathe from there
            base_c, base_w = self._base
        offset, zoom = self._breath.step(total)
        c1 = base_c.copy()
        c1[:2] += offset * base_w
        w1 = base_w * (1.0 + zoom)
        first, second, mid = _split_rate(line / total)
        c_mid = c_now + (c1 - c_now) * mid
        w_mid = w_now + (w1 - w_now) * mid
        anims = self._frame_move(c_mid, w_mid, line, first, restroke=False)
        for a in anims:
            a._flat_breath = True  # type: ignore[attr-defined]
        self._breath.pending = (c1, w1, second) if pause > 0 else None
        return anims

    def _breath_pause(self, seconds: float) -> list[m.Animation] | None:
        pending, self._breath.pending = self._breath.pending, None
        if pending is None:
            return None
        c1, w1, second = pending
        anims = self._frame_move(c1, w1, seconds, second, restroke=False)
        for a in anims:
            a._flat_breath = True  # type: ignore[attr-defined]
        return anims

    # ── the screen layer ────────────────────────────────────────────────────────────────
    def _screen_k(self) -> float:
        return self._frame_height() / SCREEN_H

    def add_to_screen(self, *mobjects: m.Mobject, live: bool | None = None) -> None:
        """Put mobjects laid out in screen units (an 8-unit frame centered on the origin) into
        the screen layer, placed for the frame as it is now.

        A member that changes by itself while lines play (its own updater, as the sight strip
        and `LineSight` have, or a procedure, as a counter set each frame) must be *live*: it
        is kept out of the frame's family, because the frame's tweens (every breath, pan, and
        zoom) compose the members of that family from their state at the play's start and
        would undo its changes; `_live_follow` carries it with the frame instead. A mobject
        is live by default when it, or any member of its family, sets `screen_live = True`
        (the strip, `LineSight`, a `diagram.Tally`, a counting `Courtesy`, a `ChordChart`) or
        is a `DecimalNumber` (a `diagram.Counter`): a group holding a counter and its caption
        (s22.039's `m.VGroup(weeks, weeks_caption, years)`) goes to the live layer whole.

        Args:
            *mobjects: Mobjects laid out in screen units.
            live: Force the live layer (True) or the static one (False); None decides as above.

        Raises:
            ValueError: In 2D, for a mobject outside the frame (it would widen the view).
        """
        frame_c = self._frame_center()
        k = self._screen_k()
        for mob in mobjects:
            is_live = bool(live) if live is not None else _live_family(mob)
            if is_live and "_live_pose" in self.__dict__:
                self._sync_live()  # the layer at the frame as it is, where the member goes
            if mob in self.mobjects:
                self.remove(mob)
            if not self._3d and mob.family_members_with_points():
                lo, hi = mob.get_corner(m.DL), mob.get_corner(m.UR)
                tol = 0.02
                if (lo[0] < -SCREEN_W / 2 - tol or hi[0] > SCREEN_W / 2 + tol
                        or lo[1] < -SCREEN_H / 2 - tol or hi[1] > SCREEN_H / 2 + tol):
                    raise ValueError("add_to_screen: a member of the screen layer must lie inside "
                                     f"the frame (x within ±{SCREEN_W / 2:.3f}, y within ±4; it "
                                     f"spans x {lo[0]:.2f} to {hi[0]:.2f}, y {lo[1]:.2f} to "
                                     f"{hi[1]:.2f}): the view is the frame's bounding box")
            mob.scale(k, about_point=m.ORIGIN, scale_stroke=True)
            if not self._3d:
                mob.shift(np.array([frame_c[0], frame_c[1], 0.0]))
            (self.screen_live if is_live else self.screen).add(mob)
            if hasattr(mob, "_stamp") and any(x.updaters for x in mob.get_family()):
                from manimgx.animation import clock

                mob._stamp(clock.now)

    def remove_from_screen(self, *mobjects: m.Mobject) -> None:
        """Take mobjects out of the screen layer (a group's own removal: the frame's family is
        not split).

        `remove_from_screen(self.ground)` takes the bare ground's lift away, in 2D and in a
        `TiltScene` alike (where the ground lies in the frame, with the path that covers it
        while the camera tilts): the background shows instead, whatever the camera does
        (script/s22.md LR15, S22B from s22.047a: the sheet is all the ground there is, and the
        void around it is the background).
        """
        for mob in mobjects:
            if mob in self.screen.submobjects:
                self.screen.remove(mob)
            if mob in self.screen_live.submobjects:
                self.screen_live.remove(mob)
            if mob is self.__dict__.get("ground"):
                frame = self.camera.frame
                cover = self.__dict__.get("_ground_cover")
                for x in (mob, cover):
                    if x is not None and x in frame.submobjects:
                        frame.remove(x)
                self._ground_cover = None
                self._ground_gone = True

    def _place_in_world(self, mob: m.Mobject) -> m.Mobject:
        """Place a mobject laid out in screen units in the world, over the frame as it is."""
        c = self._frame_center()
        mob.scale(self._screen_k(), about_point=m.ORIGIN, scale_stroke=True)
        mob.shift(c)
        return mob

    def veil(self, color: Any, opacity: float = 0.0, *, z: int = Z.CARD + 10) -> m.Mobject:
        """A rectangle over the whole frame in the screen layer (pinned in 3D), a path, so it may
        be translucent in 3D too; tween its fill to fade the picture to `color`.

        Args:
            color: Its color.
            opacity: Its fill opacity now.
            z: Its z-index (over the cards by default).

        Returns:
            The rectangle, already in the screen layer.
        """
        rect = m.Rectangle(width=SCREEN_W, height=SCREEN_H, stroke_width=0)
        rect.set_fill(m.ManimColor(color), opacity=float(opacity))
        rect.set_z_index(z)
        self.add_to_screen(rect)
        return rect

    def _veil_z(self) -> int:
        """The z of a veil over the world and over every screen-layer member already there (at
        least 19, under a strip attached later)."""
        z = Z.STRIP_BACK - 1
        for mob in [*self.screen.submobjects, *self.screen_live.submobjects]:
            if mob is self.ground:
                continue
            leaves = mob.family_members_with_points()
            if leaves:
                z = max(z, max(int(math.ceil(float(x.z_index))) for x in leaves) + 1)
        return z

    def _covered(self) -> bool:
        """Whether `TiltScene.cover` hides the world now (its rectangle is up, at any opacity
        over 0.5)."""
        rect = self.__dict__.get("_cover_rect")
        return (rect is not None and rect in self.screen.submobjects
                and float(rect.fill_opacity) > 0.5)

    def _ground_veil(self, opacity: float) -> m.Mobject:
        """A copy of the bare ground (with its lift, and its flat color if `Ground.fade_to` gave
        it one: S20B opens in the Vacuum) over the world and over the screen-layer members
        already there (`_veil_z`: z 19 when there are none). With the ground taken away
        (`remove_from_screen(self.ground)`) the bare ground is the background as it is."""
        lift = float(self.__dict__.get("_lift_now", 0.0)) or self._lift_value()
        z = self._veil_z()
        flat = getattr(self.ground, "flat", None)
        if flat is not None:  # the ground faded to a flat color: the bare ground is that color
            return self.veil(flat, opacity, z=z)
        if self.__dict__.get("_ground_gone"):
            return self.veil(self.camera.background_color, opacity, z=z)
        if lift > 0 and self._3d and not self.__dict__.get("_became_ground"):
            # a translucent image over the 3D world draws as if opaque (*measured*: S22B's
            # 0.6 s from the bare ground was a cut at its end): a path of the ground's color
            # fades instead (the lift, 3 to 8 levels of 255 at the center, fades in with the
            # world). The prologue's ground (`become_ground`) is the same image under its veil.
            return self.veil(st.GROUND, opacity, z=z)
        if lift > 0:
            from flatland import world

            g = world.Ground(lift=lift)
            g.set_z_index(z)
            g.set_opacity(float(opacity))
            self.add_to_screen(g)
            return g
        bg = st.GROUND if "_lift_now" in self.__dict__ else self.background
        return self.veil(bg, opacity, z=z)

    def blind(self, on: bool = True, *, run_time: float = 1.2) -> m.Animation:
        """A `GROUND` rectangle over the world, under the strip (z 19), fading in to hide the
        plan view while the strip stays, or out (script/s06.md LR5). A tween.

        Args:
            on: True to hide the plan, False to show it again.
            run_time: Seconds.
        """
        if self._blind is None or self._blind not in self.screen.submobjects:
            bare = st.GROUND if "_lift_now" in self.__dict__ else self.background
            self._blind = self.veil(bare, 0.0, z=Z.STRIP_BACK - 1)
        return self._blind.animate(run_time=run_time).set_fill(opacity=1.0 if on else 0.0)

    def background_to(self, color: Any, *, run_time: float = 1.0) -> m.Animation:
        """The scene's background color, animated (script/s22.md LR15), from the color it has
        when the animation begins; in 2D and in 3D alike (the camera reads it every frame). A
        procedure: its play runs frame by frame. What covers the background (the ground's
        lift, a sheet) hides the change until it goes.

        Args:
            color: The new background color.
            run_time: Seconds.

        Returns:
            The animation.
        """
        cam = self.camera
        c1 = m.ManimColor(color)
        state: dict[str, Any] = {}

        def paint(_: m.Mobject, alpha: float) -> None:
            if "c0" not in state:
                state["c0"] = m.ManimColor(cam.background_color)
            cam.background_color = m.interpolate_color(state["c0"], c1, float(alpha))

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), paint, run_time=run_time, remover=True)

    # ── labels, the dagger, quotations ──────────────────────────────────────────────────
    def _shown_for(self, mob: m.Mobject, duration: float) -> m.Animation:
        """One keyed tween showing `mob` (now hidden) for `duration` seconds with 0.3 s fades."""
        alpha = float(np.max([float(x.fill_opacity) for x in mob.family_members_with_points()]
                             or [1.0]))
        mob.set_fill(opacity=0.0)

        def hide(x: m.Mobject) -> m.Mobject:
            return x.set_fill(opacity=0.0)

        def show(x: m.Mobject) -> m.Mobject:
            return x.set_fill(opacity=alpha)

        d = max(float(duration), 1e-3)
        return m.Transform(mob, keys=(hide, show, show, hide), run_time=d,
                           rate_func=_keyed_rate(FADE / d))

    def _find_square(self) -> Any:
        stack = list(self.mobjects)
        while stack:
            mob = stack.pop()
            if getattr(mob, "title", None) == "the Square":
                return mob
            stack.extend(mob.submobjects)
        return None

    def _in_view(self, target: Any, margin: float = 0.05) -> bool:
        c = self._center_of(target)
        f, w, h = self._frame_center(), self._frame_width(), self._frame_height()
        return abs(c[0] - f[0]) <= (0.5 - margin) * w and abs(c[1] - f[1]) <= (0.5 - margin) * h

    @staticmethod
    def _center_of(target: Any) -> np.ndarray:
        if callable(getattr(target, "centroid", None)):
            return np.asarray(target.centroid(), float)
        return np.asarray(target.get_center(), float)

    @staticmethod
    def _radius_of(target: Any) -> float:
        if callable(getattr(target, "radius", None)):
            try:
                return float(target.radius())
            except TypeError:
                pass
        return max(float(target.width), float(target.height)) / 2

    def _label(self, ln: Line, speaker: Any, label_at: Any) -> tuple[m.Mobject, bool]:
        """The speaker label, placed (and added) hidden; True if it is in the screen layer."""
        from flatland import cards

        where = "beside" if label_at is None else label_at
        target = speaker
        if target is None and ln.label.strip() == "I.":
            target = self._find_square()
        landed = "_lift_now" in self.__dict__  # SpaceScene.land: a FlatScene's shot again
        flat = not self._3d or (abs(self.camera.get_phi()) < 1e-3
                                and (landed or not isinstance(self, SpaceScene)))
        if not isinstance(where, str):  # a world point
            lab = cards.speaker_label(ln.label, shot=st.shot())
            lab.move_to(_point(where))
            self.add(lab)
            return lab, False
        if where == "beside" and target is not None and flat and self._in_view(target):
            shot = st.shot()
            lab = cards.speaker_label(ln.label, shot=shot)
            c = self._center_of(target)
            d = self._radius_of(target) + shot.u(10.5) + 0.4
            u = d / math.sqrt(2)
            fc, fw, fh = self._frame_center(), self._frame_width(), self._frame_height()
            margin = 0.03 * fw
            right = c[0] + u + float(lab.width) <= fc[0] + fw / 2 - margin
            up = c[1] + u + float(lab.height) <= fc[1] + fh / 2 - margin
            corner = (m.DL if right else m.DR) if up else (m.UL if right else m.UR)
            anchor = np.array([c[0] + (u if right else -u), c[1] + (u if up else -u), c[2]])
            lab.move_to(anchor, aligned_edge=corner)
            lab.set_z_index(Z.OVER)
            self.add(lab)
            return lab, False
        lab = cards.speaker_label(ln.label, shot=cards.SCREEN)
        lab.set_z_index(Z.HUD)
        inset = 0.5
        y = -SCREEN_H / 2 + 200 * PX  # baseline just above the strip zone (the bottom 180 px)
        if where == "screen_lr":
            lab.shift([SCREEN_W / 2 - inset - lab.get_right()[0], 0.0, 0.0])
        else:
            lab.shift([-SCREEN_W / 2 + inset - lab.get_left()[0], 0.0, 0.0])
        lab.shift([0.0, y - float(lab.get_bottom()[1]), 0.0])
        self.add_to_screen(lab)
        return lab, True

    def _dagger(self) -> m.Mobject:
        """The footnote dagger in the screen layer's top right corner (bible § 7.7), moved left
        of whatever already holds that corner (the compass, bible § 3.4, wants it too)."""
        from flatland import cards

        dag = cards.dagger()
        dag.shift([SCREEN_W / 2 - 0.5 - dag.get_right()[0], SCREEN_H / 2 - 0.5 - dag.get_top()[1], 0.0])
        k, c = self._screen_k(), self._frame_center()
        others = []
        for mob in [*self.screen.submobjects, *self.screen_live.submobjects]:
            if mob is self.ground or not mob.family_members_with_points():
                continue
            lo, hi = mob.get_corner(m.DL), mob.get_corner(m.UR)
            if not self._3d:  # back to screen units
                lo = (lo - np.array([c[0], c[1], 0.0])) / k
                hi = (hi - np.array([c[0], c[1], 0.0])) / k
            else:
                lo, hi = lo / k, hi / k
            if hi[0] - lo[0] > 0.8 * SCREEN_W:
                continue  # a veil or a blind over the whole frame
            others.append((lo, hi))
        gap = 0.3
        for _ in range(8):
            a, b = dag.get_corner(m.DL), dag.get_corner(m.UR)
            hit = [(lo, hi) for lo, hi in others
                   if lo[0] < b[0] + gap and hi[0] > a[0] - gap and lo[1] < b[1] + gap and hi[1] > a[1] - gap]
            if not hit:
                break
            left = min(float(lo[0]) for lo, _ in hit)
            dag.shift([left - gap - float(b[0]), 0.0, 0.0])
        self.add_to_screen(dag)
        return dag

    def quote(self, text: str, *, at: np.ndarray | None = None, size: float = 52,
              width: float = 9.0, lines: Sequence[str] | None = None,
              shot: Shot | None = None) -> m.Animation:
        """An on-screen quotation with the current line (bible § 7.7; script/s21.md LR23): the
        fade-in, to give as a cue's animation; its fade-out comes by itself 1 s after the line
        ends, without lengthening the line. At most two lines of 40 characters (bible § 7.7).

        Args:
            text: The words, as the line file has them.
            at: Its center in the world; None for the upper middle of the frame as it is now
                (give `at` when the line zooms before the quotation shows, or after a `cut_to`
                written as a statement, which lands only as the line begins).
            size: Its size.
            width: Its measure, in units of an 8-unit frame.
            lines: The lines, if the break is chosen by hand.
            shot: The shot to size it for: the one it is read in, when the line zooms before it
                shows (script/s21.md LR24); None for the current one.

        Returns:
            The fade-in (0.8 s).

        Raises:
            ValueError: If it needs more than two lines of 40 characters at `width`.
        """
        from flatland import cards

        q = cards.quotation(text, size=size, width=width, lines=lines,
                            shot=st.shot() if shot is None else shot, chars=QUOTE_CHARS)
        if at is None:
            c = self._frame_center()
            q.move_to(np.array([c[0], c[1] + 0.27 * self._frame_height(), 0.0]))
        else:
            q.move_to(_point(at))
        self._quotes.append(q)
        return m.FadeIn(q, run_time=0.8)

    # ── sight ───────────────────────────────────────────────────────────────────────────
    def _world_mobjects(self) -> list[m.Mobject]:
        skip = {id(self.camera.frame), id(self.screen), id(self.screen_live)}
        lights = tuple(getattr(m, n) for n in ("SunLight", "AmbientLight", "PointLight", "SpotLight",
                                               "EnvironmentLight") if hasattr(m, n))
        return [mob for mob in self.mobjects if id(mob) not in skip and not isinstance(mob, lights)]

    def sight(self, viewer: Any, *, world: Iterable[object] | None = None, fog: Fog | None = None,
              label: str | None = None, cone: bool = True, curve: bool = False,
              row: int = 0, n: int | None = None) -> SightStrip:
        """Build the sight strip for `viewer` over `world` (default: every figure and inanimate
        object in the scene but the viewer), attach it (hidden), and return it; play its
        `show()` in a line, and `unsight()` when the text turns away from sight.

        Two strips may show at once (script/s08.md LR1, s09): `row=1` stacks the second above
        the usual one (every part raised 144 px; keep the plan's action above the bottom
        330 px while it shows), each with its own viewer, world, fog, and label. A new strip in
        a row replaces a hidden one at once; one still showing there stays until it hides (its
        own `hide()`, or `unsight()`), so the two can cross.

        Args:
            viewer: Whatever can look (a Figure, `sight.Eye`).
            world: What it may see; None for the scene's world.
            fog: The fog; None for `sight.FOG_STANDARD`.
            label: The strip's label; None names the viewer.
            cone: Whether the plan shows the field of view.
            curve: Whether the brightness is also drawn as a curve.
            row: 0 for the usual strip, 1 for the one above it (`SightStrip(row=)`).
            n: The strip's rays; None for `sight.RAYS` (480). Two strips over a crowded
                street that miss the 10 ms budget take `n=240` each (#52).

        Returns:
            The strip, attached and hidden.
        """
        from flatland import sight as sg

        row = int(row)
        old = self._strips.pop(row, None)
        if old is not None:
            if self._attached(old) and float(getattr(old, "_fade", 0.0)) > 1e-9:
                self._old_strips.append(old)  # still showing: it goes when it hides
            else:
                old.detach()
        extra: dict[str, Any] = {"row": row} if row else {}
        if n is not None:
            extra["n"] = int(n)
        try:
            strip = sg.SightStrip(viewer, self._world_mobjects() if world is None else world,
                                  fog=sg.FOG_STANDARD if fog is None else fog, label=label,
                                  cone=cone, curve=curve, **extra)
        except TypeError as error:
            if row and "row" in str(error):
                raise TypeError("sight(row=1) needs flatland.sight.SightStrip(..., row=) "
                                "(docs/library_requests.md #52, built with the sight strip)"
                                ) from error
            raise
        strip.attach(self)
        self._strips[row] = strip
        return strip

    def _attached(self, strip: Any) -> bool:
        return strip in self.screen_live.submobjects or strip in self.screen.submobjects

    def _take_strips(self, row: int | None) -> list[Any]:
        """The scene's attached strips (of one row, or all), out of its bookkeeping."""
        if row is None:
            found = [*self._strips.values(), *self._old_strips]
            self._strips, self._old_strips = {}, []
        else:
            found = [s for s in (self._strips.pop(int(row), None),) if s is not None]
        return [s for s in found if self._attached(s)]

    def unsight(self, row: int | None = None) -> m.Animation:
        """Every attached strip's `hide()` (each detaches at its end), or one row's; a short
        wait if none is attached.

        Args:
            row: None for every row (and a replaced strip still showing), or one row.

        Returns:
            The animation.
        """
        strips = self._take_strips(row)
        if not strips:
            return m.Wait(0.6)
        return strips[0].hide() if len(strips) == 1 else m.AnimationGroup(*(s.hide() for s in strips))

    # ── motion through lines, cuts on a word ────────────────────────────────────────────
    def drift(self, mob: m.Mobject, velocity: np.ndarray, *, duration: float) -> m.Animation:
        """Move `mob` at a constant `velocity` for `duration` seconds of scene time, through
        lines and pauses (script/s14.md LR14: the Square rising out of Lineland over three
        lines). An instant animation that, when it begins (give it as a cue's animation, or
        play it), attaches a dt updater to `mob`; the updater moves it by exactly
        `velocity × duration` and then removes itself. An *updater*: the plays it spans run
        frame by frame. Never tween `mob` while it drifts (a tween recomposes it from its
        start and undoes the drift); `stop_drift(mob)` ends it early, `clear_shot` too.

        Args:
            mob: What drifts.
            velocity: Units a second (a 3-vector, or x and y).
            duration: Seconds of scene time.

        Returns:
            The animation (one frame long, or as long as its cue).

        Example:
            `self.line("s14.076", self.drift(square, 0.354 / (t_out - t_go) * m.UP,
            duration=t_out - t_go), cues=("move my body out of Lineland.",))`
        """
        from manimgx.animation import clock

        v = _point(velocity)
        total = float(duration)
        state: dict[str, Any] = {"started": False, "left": total}

        def step(x: m.Mobject, dt: float) -> None:
            d = min(max(0.0, float(dt)), state["left"])
            if d > 0:
                x.shift(v * d)
                state["left"] -= d
            if state["left"] <= 1e-12:
                x.remove_updater(step)
                if self._drifts.get(id(x), (None, None))[1] is step:
                    self._drifts.pop(id(x), None)

        def start(_: m.Mobject, a: float) -> None:
            if state["started"]:
                return
            state["started"] = True
            self.stop_drift(mob)
            if total <= 0:
                return
            mob.add_updater(step)
            if hasattr(mob, "_stamp"):
                mob._stamp(clock.now, recursive=False)
            self._drifts[id(mob)] = (mob, step)

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), start, run_time=_one_frame(),
                                     rate_func=m.linear, remover=True)

    def stop_drift(self, mob: m.Mobject) -> None:
        """End `mob`'s drift where it is (a statement: at once)."""
        entry = self._drifts.pop(id(mob), None)
        if entry is not None:
            entry[0].remove_updater(entry[1])

    def cut_now(self, *fade_out: m.Mobject, fade_in: Sequence[m.Mobject] = ()) -> m.Animation:
        """A hard cut on a word (script/s14.md LR16; ruling 7: "breakfast-bell" in s14.100): the
        `fade_out` mobjects vanish and the `fade_in` ones appear on the first frame after the
        animation begins, however long its cue stretches it (`style.HARD`), and every sight
        strip attached to the scene (`SightStrip`, `LineSight`) is detached at that frame,
        whether given or not. Pass strips themselves, not inside a group. Pure tweens but for
        the detaching, a procedure of one step.

        Args:
            *fade_out: What goes (each faded out with `HARD` and removed at the window's end).
            fade_in: What comes (each faded in with `HARD`).

        Returns:
            The animation.
        """
        anims: list[m.Animation] = []
        strips: list[Any] = []
        for mob in fade_out:
            if callable(getattr(mob, "detach", None)) and getattr(mob, "screen_live", False):
                strips.append(mob)
            else:
                anims.append(m.FadeOut(mob, rate_func=st.HARD))
        anims += [m.FadeIn(mob, rate_func=st.HARD) for mob in fade_in]
        done = {"yes": False}

        def cut(_: m.Mobject, a: float) -> None:
            if done["yes"] or a <= 0:
                return
            done["yes"] = True
            attached = [x for x in self.screen_live.submobjects
                        if callable(getattr(x, "detach", None)) and getattr(x, "screen_live", False)]
            for strip in [*strips, *attached]:
                if self._attached(strip):
                    strip.detach()
            self._strips, self._old_strips = {}, []

        anims.append(m.UpdateFromAlphaFunc(m.VectorizedPoint(), cut, run_time=_one_frame(),
                                           rate_func=m.linear, remover=True))
        return m.AnimationGroup(*anims)

    # ── sound (docs/sound.md: ScoreMixin) ───────────────────────────────────────────────
    def music(self, cue: str, *, gain: float = 0.0, fade_in: float | None = None) -> str:
        """A shim over `ScoreMixin.bed` (docs/sound.md is authoritative for sound): plays the
        cue on its layer, ducked with the hold envelope. Returns the layer's name."""
        from flatland import music as mu

        c = mu.lookup(cue)
        layer = "music" if c.folder == "music" else "ambience"
        self.bed(cue, gain=gain, fade=fade_in, layer=layer)
        return layer

    def music_stop(self, clip: str = "music", *, fade: float = 2.0) -> None:
        """A shim over `ScoreMixin.bed_stop`: fades the layer `clip` (a name `music` returned)."""
        self.bed_stop(clip if isinstance(clip, str) else "music", fade=fade)

    def sfx(self, name: str, *, gain: float = 0.0, pan: float | None = None, **params: Any) -> None:
        """A shim over `ScoreMixin.sting`: an effect at its level, not ducked."""
        if params:
            print(f"sfx({name!r}): parameters {sorted(params)} are not used; parametric effects "
                  "are flatland.sfx functions", file=sys.stderr)
        self.sting(name, gain=gain, pan=pan)

    # ── housekeeping ────────────────────────────────────────────────────────────────────
    def _styled(self) -> list[m.Mobject]:
        """The styled mobjects of the world (those with `restroke`), the screen layer apart."""
        skip = {id(self.camera.frame), id(self.screen), id(self.screen_live)}
        out: list[m.Mobject] = []
        stack = list(reversed(self.mobjects))
        while stack:
            mob = stack.pop()
            if id(mob) in skip:
                continue
            if callable(getattr(mob, "restroke", None)):
                out.append(mob)
                continue
            stack.extend(reversed(mob.submobjects))
        return out

    def clear_shot(self, *keep: m.Mobject) -> None:
        """Clear the stage at a cut: detach the strip and its cone, stop following, stop the
        rain, clear every updater, and remove everything but the camera frame (with the screen
        layer and the ground), the lights and sheet of a 3D scene, and `keep`. The screen layer
        keeps only the ground, `TiltScene.cover` (a cut made in black stays unseen: S19C clears
        the stage and lands under it), and members of `keep`.

        A kept Woman who sways (`Woman.swaying`) is stood straight first (`unsway`), so the
        sway's updater going does not leave her turned mid-swing; call `swaying(...)` again
        after the cut for her to sway on.

        Args:
            *keep: Mobjects to keep (their updaters are cleared too, except a kept
                `world.Rain`'s, which goes on falling, and those of a mobject whose updater
                is its drawing, `drawn_by_updater = True`: `space.hypercube`, `swept_cube`,
                `sphere_through`'s group, which go on as they were).
        """
        for strip in self._take_strips(None):
            strip.detach()
        self._drifts.clear()  # their updaters go with every other below
        self.unfollow()
        keepset = {id(x) for x in keep}
        kept = {id(y) for x in keep for y in x.get_family()}
        for x in keep:  # a swaying Woman kept across the cut stands as she stood
            for y in x.get_family():
                unsway = getattr(y, "unsway", None)
                if callable(unsway):
                    unsway()
        raining = [y for mob in self.mobjects for y in mob.get_family() if isinstance(y, _world.Rain)]
        for rain in raining:
            if id(rain) not in kept:
                rain.stop()
        always = {id(self.camera.frame), id(self.screen), id(self.screen_live), id(self.ground)}
        for name in ("sheet",):
            obj = self.__dict__.get(name)
            if obj is not None:
                always.add(id(obj))
        lights = tuple(getattr(m, n) for n in ("SunLight", "AmbientLight", "PointLight", "SpotLight",
                                               "EnvironmentLight") if hasattr(m, n))
        doomed = [mob for mob in self.mobjects
                  if id(mob) not in keepset and id(mob) not in always and not isinstance(mob, lights)]
        if doomed:
            self.remove(*doomed)
        cover = self.__dict__.get("_cover_rect")  # a cut made under the cover stays unseen (S19C)
        for mob in list(self.screen.submobjects):
            if id(mob) not in keepset and mob is not self.ground and mob is not cover:
                self.screen.remove(mob)
        for mob in list(self.screen_live.submobjects):
            if id(mob) not in keepset:
                self.screen_live.remove(mob)
        self._blind = None
        still = {id(r) for r in raining if id(r) in kept}  # kept rain keeps falling
        for x in keep:  # a figure drawn by its updater (a hypercube) keeps drawing itself
            for y in x.get_family():
                if getattr(y, "drawn_by_updater", False):
                    still.update(id(z) for z in y.get_family())
        for mob in self.mobjects:
            if mob is self.camera.frame:
                continue
            if isinstance(mob, lights):
                continue
            if not still:
                mob.clear_updaters()
                continue
            for y in mob.get_family():
                if id(y) not in still:
                    y.clear_updaters(recursive=False)
        for mob in self.screen.get_family():
            mob.clear_updaters()
        for mob in self.screen_live.get_family():
            mob.clear_updaters()
        if self._3d and hasattr(self, "stop_ambient_camera_rotation"):
            for about in ("theta", "phi", "gamma"):
                tracker = self._tracker(about) if hasattr(self, "_tracker") else None
                if tracker is not None and tracker.updaters:
                    tracker.clear_updaters()
        self.updaters.clear()
        self._quotes = []
        self._carry = []

    def restroke_all(self, shot: Shot | None = None) -> None:
        """Restroke every styled mobject in the world for `shot` (the current one if None)."""
        s = st.shot() if shot is None else shot
        for mob in self._styled():
            mob.restroke(s)

    def _restroke_after_zoom(self) -> None:
        """`restroke_all` for the shot a zoom's play ended at, keeping the points and dashes
        of the paths a dissolve is breaking (`dg.dissolve` flags them): their dashes have
        drifted, and a dashed path's restroke would cut them again from where they drifted."""
        s = st.shot()
        for mob in self._styled():
            held = [(leaf, leaf.points.copy(), leaf.paint.dash)
                    for leaf in mob.family_members_with_points()
                    if leaf.__dict__.get("_flat_dissolved", False)]
            mob.restroke(s)
            for leaf, pts, dash in held:
                if leaf.points.shape != pts.shape or not np.array_equal(leaf.points, pts):
                    leaf.set_points(pts)
                if leaf.paint.dash != dash:
                    leaf.paint = leaf.paint.but(dash=dash)

    def tear_down(self) -> None:
        """Warn about lines left unspoken without `part_close`, hold the last frame while a
        reverb tail still rings (docs/rulings.md 23b: a part never cuts one short), then render
        the score."""
        if self.section and not getattr(self, "_closed", True):
            rest = self._part_lines[self._cursor:]
            if rest:
                print(f"{self._part_name()}: {len(rest)} lines not spoken (first {rest[0].id}); "
                      "part_close() would refuse", file=sys.stderr)
        ringing = float(self.__dict__.get("_tail_end", 0.0)) - float(self.time)
        if ringing > 1e-6:
            self.wait(ringing)
        super().tear_down()


class FlatScene(FlatMixin, m.Scene):
    """A 2D part: Flatland seen from above, flat and unlit (bible § 3)."""


FlatlandScene = FlatScene
"""The name docs/sound.md § 8.4 uses."""


class TiltScene(FlatMixin, m.ThreeDScene):
    """A part that ever tilts: a `ThreeDScene` from its first frame, starting from directly
    above (phi 0, theta −90°, focal distance 60, zoom 1), so it is identical to a 2D shot until
    it tilts (bible § 8.3).

    In 3D, "width w at C" means the visible frame width w: `zoom(w, C)`, `shot(C, w)`, and
    `cut_to(frame_center=C, width=w)` scale the frame, as in 2D, and the zoom tracker stays at
    1 (ruling 26).

    A flat preview (`flat_preview = True` on the class, or `FLATLAND_FLAT=1` in the
    environment) builds the scene as a 2D scene: `tilt`, `flatten`, and `lift` become waits of
    their run times (camera moves still, so their lines do not breathe), `cut_to` keeps only its
    center and width, and `manimgx inspect` checks the layout of the flat stretches, which it
    skips in 3D (script/s17.md LR5, s22.md LR22; `tools/flat_check.py` runs it).

    Attributes:
        flat_preview: Build the scene in 2D (see above).
    """

    flat_preview: ClassVar[bool] = False

    def __init_subclass__(cls, **kwargs: Any) -> None:
        # the contract names both the class attribute `lift` (the ground's Δ) and the method
        # `TiltScene.lift`: a subclass's `lift = 3.0` is kept as `_ground_lift`, so the method
        # stays callable
        super().__init_subclass__(**kwargs)
        value = cls.__dict__.get("lift")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            cls._ground_lift = float(value)
            delattr(cls, "lift")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        if self.flat_wanted():
            self.three_d = False  # read by Scene.__init__ for its camera, and by inspect
        super().__init__(*args, **kwargs)

    @classmethod
    def flat_wanted(cls) -> bool:
        """Whether this class builds flat: `flat_preview`, or `FLATLAND_FLAT` set to anything
        but "" or "0"."""
        env = os.environ.get("FLATLAND_FLAT", "").strip()
        return bool(cls.flat_preview) or env not in ("", "0")

    @property
    def is_flat_preview(self) -> bool:
        """True while the scene is built as its flat preview."""
        return not bool(getattr(self, "three_d", True))

    def _orient(self) -> None:
        self.set_camera_orientation(phi=0.0, theta=-90 * DEG, gamma=0.0, focal_distance=60.0, zoom=1.0)

    def setup(self) -> None:
        """The base setup, then `space.guard` (Appendix C ruling 6): every play is checked for
        translucent meshes, and a fade of a mesh is refused; `tear_down` checks once more."""
        super().setup()
        from flatland import space

        self._unguard = space.guard(self)

    def _cover_to(self, opacity: float, run_time: float) -> list[m.Animation]:
        cover = self._ground_cover
        if cover is None:
            return []
        return [cover.animate(run_time=run_time).set_fill(opacity=float(opacity))]

    def tilt(self, phi: float = 58 * DEG, *, theta: float = -90 * DEG, focal: float = 18.0,
             run_time: float = 3.5) -> m.Animation:
        """The camera's tilt (tracker tweens, usable inside `line`); the ground's lift fades as
        it tilts (and comes back at phi 0). In the flat preview, a wait of `run_time`.

        Args:
            phi: The angle from straight down, in radians.
            theta: The angle around the vertical, in radians (−90° keeps North up).
            focal: The focal distance: weak perspective at 60, strong at 18.
            run_time: Seconds.

        Returns:
            The tweens, one group (a camera move: the line does not breathe).
        """
        if self.is_flat_preview:
            return self._tag(m.Wait(float(run_time)), "tilt")
        cam = self.camera
        anims = [cam.phi_tracker.animate(run_time=run_time).set_value(float(phi)),
                 cam.theta_tracker.animate(run_time=run_time).set_value(float(theta)),
                 cam.focal_distance_tracker.animate(run_time=run_time).set_value(float(focal))]
        anims += self._cover_to(1.0 if phi > 1e-3 else 0.0, run_time)
        return self._tag(m.AnimationGroup(*anims), "tilt")

    def flatten(self, *, run_time: float = 2.5) -> m.Animation:
        """Back to straight down (phi 0, theta −90°, focal 60); the ground's lift returns."""
        return self.tilt(0.0, theta=-90 * DEG, focal=60.0, run_time=run_time)

    def lift(self, mobject: m.Mobject, height: float, *, run_time: float = 4.0) -> m.Animation:
        """Raise a mobject and the frame's center together by `height` (combine with `tilt` to
        rise and tilt at once). The ground stays in the plane. In the flat preview, a wait.

        Args:
            mobject: What rises (the Square, the Sphere and the Square).
            height: Units along +z.
            run_time: Seconds.

        Returns:
            The tweens, one group (a camera move).
        """
        if self.is_flat_preview:
            return self._tag(m.Wait(float(run_time)), "lift")
        up = np.array([0.0, 0.0, float(height)])
        anims = [mobject.animate(run_time=run_time).shift(up),
                 self.camera.frame.animate(run_time=run_time).shift(up)]
        if self.ground in self.camera.frame.submobjects:  # it stays in the plane
            anims.append(self.ground.animate(run_time=run_time).shift(-up))
            if self._ground_cover is not None:
                anims.append(self._ground_cover.animate(run_time=run_time).shift(-up))
        return self._tag(m.AnimationGroup(*anims), "lift")

    def cover(self, color: Any = None, opacity: float = 1.0, *,
              run_time: float = 0.6) -> m.Animation:
        """A pinned full-frame rectangle (a path, so it may be translucent) tweened to
        `opacity`; 0 uncovers (script/s19.md LR13): the only way to fade a 3D frame.

        It lies at z 19, under the strip's backing: it hides the whole world, and every
        screen-layer member at z 20 or more (labels, the dagger, the strip, the compass, a plate
        given such a z) draws over it, whenever added; pinned members are drawn by z-index, then
        in add order (script/s17.md LR6). `run_time=0` is a cut: given to a play it lands as the
        play begins; written as a statement, at once (at the next play, before it). There is one
        cover: a flash over a black cover (s19.112a) is a second rectangle, `self.veil(st.EDGE,
        0.0, z=20)`, tweened by its fill.

        Args:
            color: Its color; None keeps the cover's color (`SPACE_VOID` for a new cover), so
                `cover(opacity=0)` uncovers a black or `GROUND` cover in its own color.
            opacity: The opacity to reach.
            run_time: Seconds.

        Returns:
            The tween.
        """
        rect = getattr(self, "_cover_rect", None)
        if rect is None or rect not in self.screen.submobjects:
            rect = self.veil(st.SPACE_VOID if color is None else color, 0.0, z=Z.STRIP_BACK - 1)
            self._cover_rect = rect
        fill = None if color is None else m.ManimColor(color)
        anim = m.AnimationGroup(rect.animate(run_time=float(run_time)).set_fill(fill, opacity=float(opacity)))
        if float(run_time) <= 0:
            self._pending.append((anim, lambda: rect.set_fill(fill, opacity=float(opacity))))
        return anim

    def cut_to(self, *, phi: float | None = None, theta: float | None = None,
               focal: float | None = None, frame_center: np.ndarray | None = None,
               width: float | None = None) -> m.Animation:
        """An instant camera change (script/s19.md LR14): the trackers jump, the frame moves to
        `frame_center` (a 3D point may lift it) and takes the visible width `width` (ruling 26:
        the frame scales, as `zoom` does; the zoom tracker stays at 1), and styled mobjects are
        restroked for it. Usable before the first frame or between lines (written as a
        statement, it takes effect as the next line, beat, or play begins, before it, or as
        `part_open`, `shot`, or `land` begins; that line's breath, label, and dagger are made for
        the frame after the cut, and a zoom or pan built for it moves from there) and on a cue
        ("Down! down! down!": given to a line, it lands on the first frame after its cue
        begins; several cues, several cuts in turn). Give it to the line it belongs to: one kept
        for a later line lands at the next one anyway. A camera move: the line does not
        breathe. Inside a line whose label shows in the screen layer, a change of width leaves
        that label at its old size in 3D: cut between lines there. In the flat preview, only the
        center and width apply.

        Args:
            phi: The new phi, in radians; None keeps it.
            theta: The new theta; None keeps it.
            focal: The new focal distance; None keeps it.
            frame_center: The new frame center (x, y, or x, y, z); None keeps it.
            width: The new visible frame width, in units; None keeps it.

        Returns:
            A one-frame animation (a procedure, with step tweens for the restroke).
        """
        done = {"yes": False}

        def apply() -> None:
            if done["yes"]:
                return
            done["yes"] = True
            self._apply_cut(phi, theta, focal, frame_center, width)

        def step(_: m.Mobject, a: float) -> None:
            if a > 0:
                apply()

        parts: list[m.Animation] = [m.UpdateFromAlphaFunc(
            m.VectorizedPoint(), step, run_time=_one_frame(), rate_func=m.linear, remover=True)]
        if width is not None and (abs(float(width) / self._frame_width() - 1.0) > 1e-12
                                  or self._pending):  # a cut not made yet may change the width
            parts += self._restroke_tweens(Shot(float(width)), _one_frame(), st.HARD)
        anim = self._tag(m.AnimationGroup(*parts), "cut")
        self._pending.append((anim, apply))
        return anim

    def _apply_cut(self, phi: float | None, theta: float | None, focal: float | None,
                   frame_center: np.ndarray | None, width: float | None) -> None:
        """Make `cut_to`'s change now."""
        cam = self.camera
        for value, tracker in ((phi, cam.phi_tracker), (theta, cam.theta_tracker),
                               (focal, cam.focal_distance_tracker)):
            if value is not None:
                tracker.set_value(float(value))
        if phi is not None and self._ground_cover is not None:
            self._ground_cover.set_fill(opacity=1.0 if float(phi) > 1e-3 else 0.0)
        frame = cam.frame
        c0, w0 = self._frame_center(), self._frame_width()
        c1 = c0.copy() if frame_center is None else _point(frame_center, float(c0[2]))
        if not self._3d:
            c1[2] = 0.0
        w1 = w0 if width is None else float(width)
        k = w1 / w0
        frame.scale(k, about_point=c0, scale_stroke=True)
        frame.shift(c1 - c0)
        if self._3d and abs(k - 1.0) > 1e-12:
            self.screen.scale(k, about_point=m.ORIGIN, scale_stroke=True)
        self._sync_live()
        if abs(k - 1.0) > 1e-12:
            st.set_shot(w1)
            self.restroke_all()
        self._rebase()

    def tear_down(self) -> None:
        """Refuse translucent meshes (Appendix C, ruling 6), then the base class's tear_down."""
        from flatland import space

        space.check_opaque(self)
        super().tear_down()


class SpaceScene(TiltScene):
    """Spaceland (bible § 6.2): background `SPACE_VOID`, no lift, the lighting rig, and a sheet
    around `sheet_center` (default `start_center`) with its cover on (play
    `self.sheet.reveal()` as the camera tilts).

    The sheet is sized to the shot unless `sheet_size` says otherwise: 2.5 × `start_width`
    wide and 0.7 of that high (*measured*: the key's shadow map fits everything that casts, so
    a 60 u sheet gives soft, acned shadows in close-ups). For a close-up of the Sphere crossing
    the plane use 16 to 20 u, or `self.rig.shadows(False)`; turn the key's shadows off too in
    shots with the tesseract or a hypercube, or with a Flatlander above the sheet (every stroke
    casts, and thin or glowing strokes cast blotchy shadows). `sheet_town` and `sheet_detail`
    ("auto": block outlines on a sheet over 400 u wide, else "plan") draw the town on it, and
    `sheet_overlay`, a rectangle of the town drawn again at "plan" over a "blocks" sheet (the
    Square's quarter in a city-wide sheet, script/s18.md).

    In a `SpaceScene` a labeled line with `speaker=None` (or a speaker that is a mesh, as the
    pearl) shows its label in the screen layer's lower left, above the strip zone (bible
    § 7.7); no figure is needed beside it.

    Attributes:
        rig: The lights (`space.Rig`).
        sheet: Flatland seen from Space (`space.Sheet`).
        overlay: The "plan" drawing over the sheet's town (`sheet_overlay`), or None.
    """

    background = st.SPACE_VOID
    lift = 0.0
    sheet_size: ClassVar[tuple[float, float] | None] = None
    sheet_center: ClassVar[tuple[float, float] | None] = None
    sheet_town: ClassVar[tuple[float, float, float, float] | None] = None
    sheet_detail: ClassVar[str] = "auto"
    sheet_overlay: ClassVar[tuple[float, float, float, float] | None] = None

    rig: Any
    sheet: Any
    overlay: Any

    def setup(self) -> None:
        """The base setup, then the rig and the covered sheet (with its overlay)."""
        super().setup()
        from flatland import space

        self.rig = space.rig(self)
        if self.sheet_size is None:  # sized to the shot: the shadow map fits whatever casts
            w = 2.5 * float(self.start_width)
            h = 0.7 * w
        else:
            w, h = self.sheet_size
        center = _point(self.start_center if self.sheet_center is None else self.sheet_center)
        self.sheet = space.Sheet(width=float(w), height=float(h), center=center,
                                 town=self.sheet_town, detail=self.sheet_detail)
        self.overlay = None
        if self.sheet_overlay is not None:
            self.overlay = self._overlay(self.sheet_overlay, float(w), float(h), center)
            if self.overlay is not None:
                self.sheet.drawing.add(self.overlay)
        self.add(self.sheet)

    @staticmethod
    def _overlay(rect: tuple[float, float, float, float], w: float, h: float,
                 center: np.ndarray) -> m.Mobject | None:
        """The town inside `rect` at "plan", clipped to the sheet as the sheet clips its town."""
        x0, y0, x1, y1 = rect
        inset = 4.0
        clip = (max(min(x0, x1), center[0] - w / 2 + inset), max(min(y0, y1), center[1] - h / 2 + inset),
                min(max(x0, x1), center[0] + w / 2 - inset), min(max(y0, y1), center[1] + h / 2 - inset))
        if not (clip[0] < clip[2] and clip[1] < clip[3]):
            return None
        return _world.TOWN.build(clip, detail="plan")

    def look_down(self, center: np.ndarray, height: float, *, run_time: float = 3.0) -> m.Animation:
        """Come round to look straight down at `center` with a view `height` units tall (phi 0,
        theta −90°, focal 60), as a 2D shot of that size would.

        Args:
            center: The point looked at.
            height: The view's height, in units.
            run_time: Seconds.
        """
        width = float(height) * SCREEN_W / SCREEN_H
        return self._tag(m.AnimationGroup(self.flatten(run_time=run_time),
                                          self.zoom(width, center, run_time=run_time)), "look_down")

    def orbit(self, rate: float = 0.03) -> None:
        """Turn the camera slowly about the vertical (an updater on theta, radians a second)."""
        self.begin_ambient_camera_rotation(rate=float(rate), about="theta")

    def stop_orbit(self) -> None:
        """Stop the orbit where it is."""
        self.stop_ambient_camera_rotation(about="theta")

    def bloom_to(self, value: float, *, run_time: float = 1.0) -> m.Animation:
        """The camera's bloom (the lens's glow around lit light, bible § 6.2's 0.05) tweened to
        `value`, from what it is when the animation begins (script/s19.md LR10: the light of
        the Thoughtland passage, 0.12, and back). A procedure: its play runs frame by frame.

        Args:
            value: The bloom to reach, 0 to 1.
            run_time: Seconds.

        Returns:
            The animation.
        """
        cam = self.camera
        state: dict[str, float] = {}

        def glow(_: m.Mobject, alpha: float) -> None:
            if "b0" not in state:
                state["b0"] = float(cam.bloom)
            cam.bloom = state["b0"] + (float(value) - state["b0"]) * float(alpha)

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), glow, run_time=run_time, remover=True)

    def land(self, center: np.ndarray, width: float, *, lift: float = 8.0) -> None:
        """Come out of Spaceland at once (bible § 6.2, "Coming out"; script/s19.md LR15): the
        camera straight down (phi 0, theta −90°, focal 60, zoom 1, no orbit), the frame at
        `center` with the visible width `width` in the plane (z 0), the sheet taken away, a
        standard ground with its `lift` laid in the plane under the drawing as a `TiltScene`'s
        is (a child of the frame: it follows every pan, zoom, and breath), the background
        `GROUND`, no bloom, the current shot set, and every styled mobject restroked. The frames
        that follow are a `FlatScene`'s shot at that center and width, to the pixel (S20A opens
        on the same study). A statement, done between lines (in black, under a cover).

        Args:
            center: The shot's center (x, y).
            width: The shot's width, in units (a shot name of bible § 0).
            lift: The ground's Δ (8; 3 in § 21 and § 22).
        """
        from flatland import world

        self._apply_pending()  # a cut written before it (a cover, a cut_to) lands first
        cam = self.camera
        for tracker in (cam.phi_tracker, cam.theta_tracker, cam.gamma_tracker,
                        cam.focal_distance_tracker, cam.zoom_tracker):
            tracker.clear_updaters()
        self.set_camera_orientation(phi=0.0, theta=-90 * DEG, gamma=0.0, focal_distance=60.0,
                                    zoom=1.0)
        frame = cam.frame
        c0, w0 = self._frame_center(), self._frame_width()
        c1 = _point(center, 0.0)
        c1[2] = 0.0
        k = float(width) / w0
        frame.scale(k, about_point=c0, scale_stroke=True)
        frame.shift(c1 - c0)
        if self._3d and abs(k - 1.0) > 1e-12:
            self.screen.scale(k, about_point=m.ORIGIN, scale_stroke=True)
        self._sync_live()
        sheet = self.__dict__.get("sheet")
        if sheet is not None and sheet in self.mobjects:
            self.remove(sheet)
        old = self.ground
        for holder in (frame, self.screen):
            if old in holder.submobjects:
                holder.remove(old)
        ground = world.Ground(lift=float(lift))
        if float(lift) > 0:
            if self._3d:
                ground.scale(self._frame_height() / SCREEN_H, about_point=m.ORIGIN)
                ground.shift(c1)
                frame.add(ground)
            else:
                self.add_to_screen(ground)
        self.ground = ground
        self._ground_gone = False
        self._lift_now = float(lift)
        cam.background_color = m.ManimColor(st.GROUND)
        cam.bloom = 0.0
        st.set_shot(float(width))
        self.restroke_all()
        self._rebase()


class LineScene(FlatScene):
    """Lineland (bible § 6.1): `LINE_VOID`, no lift, LINE width. `world` is § 14's arrangement
    (`lineland.LineWorld()`), built in `setup` after the LINE shot is set, and not added: add
    it, or draw its line in (`draw_line`). Once added, `shot`, `zoom`, and `restroke_all` reach
    it (and a `pointland.Monarch`), since both have `restroke`."""

    background = st.LINE_VOID
    lift = 0.0
    start_width = st.LINE

    def setup(self) -> None:
        """The base setup (which sets the LINE shot), then `self.world`, built for that shot
        (not added: add it, or draw its Line in with `world.draw_line()`)."""
        super().setup()
        from flatland import lineland

        self.world = lineland.LineWorld()

    @property
    def world(self) -> Any:
        """The Lineland world (built when first asked for)."""
        w = self.__dict__.get("_line_world")
        if w is None:
            from flatland import lineland

            w = self.__dict__["_line_world"] = lineland.LineWorld()
        return w

    @world.setter
    def world(self, value: Any) -> None:
        self.__dict__["_line_world"] = value


class PointScene(FlatScene):
    """Pointland (bible § 6.3): `POINT_VOID`, no lift, POINT width."""

    background = st.POINT_VOID
    lift = 0.0
    start_width = st.POINT


class PrologueScene(TiltScene):
    """The front matter (bible § 7.5): 3D and unlit, `POINT_VOID`, no lift, no lights."""

    background = st.POINT_VOID
    lift = 0.0

    def become_ground(self, *, run_time: float = 2.0) -> m.Animation:
        """The standard ground (`world.Ground(lift=8)`) fading in over the whole frame, pinned,
        so the prologue's last frame is a 2D scene's empty ground (script/s00_front.md LR1).
        After it, `part_close(to="ground")` ends on that ground with no visible fade (its veil
        is the same ground), not on the prologue's black.

        Args:
            run_time: Seconds.

        Returns:
            The fade-in.
        """
        from flatland import world

        g = world.Ground(lift=8.0)
        g.set_opacity(0.0)
        self.add_to_screen(g)
        self._lift_now = 8.0  # the scene's ground now has the standard lift
        self._became_ground = True  # part_close's ground veil is this image again
        return g.animate(run_time=run_time).set_opacity(1.0)
