"""Lineland (§ 13, § 14): one Line across a black frame, its Men short luminous segments with an
eye at each end, its Women lustrous points, all confined to the Line (bible § 6.1, § 11.9).

Geometry is in film units on the Line `y = LINE_Y`; North is screen-left, because the King hears
"left" and "right" as "Northward and Southward" (§ 14). Sizes in px are those of the 1920 × 1080
master at LINE width (6.4 u); `restroke` keeps them on screen for any shot.

Deviations from bible § 11.9, each for a reason given where it is made:

- `dance` defaults to 4 pulses a second with a 4 s freeze, the timing of the `chorus` cue in
  docs/sound.md (authoritative for sound, Appendix C ruling 1), not the contract's 3 Hz.
- The Linelanders beyond the fully drawn row are two cheap leaves, the Men and boys as one
  multi-subpath `VMobject` and the Women and girls as one `PMobject`, not a single `PMobject`:
  Men drawn as dots would change shape where the full row ends during a zoom out.
- Beyond LINE width (zooming out), Linelanders thin gently (`_zoom_factor`), so that the crowded
  Line does not become one thick bar; the contract fixes only the LINE-width sizes.
- A Woman's halo (bible § 6.1: 0.07 u at 0.15) is two discs, 0.07 u at 0.07 over 0.045 u at
  0.18, because one flat disc reads as a gray target rather than as light.

Library pass 2 (script/s13.md and script/s14.md, docs/library_requests.md #54 and § 2.4). As
built, where the merged requests left a choice:

- `Linelander.eyes` is a group of two dots (north, south), so `king.eyes[0]` can be indicated
  (s13.045): a segment has four drawn leaves, a point three.
- `Linelander.vanish` fades the Linelander out and leaves it where it is (a member of its
  world, invisible); a remover would split the world's group in the scene (ManimGX takes a
  removed member out of its group). `appear` fades it in, from nothing, whatever it showed.
- `luster_to` follows `Figure.luster_to`: the glow's opacities × (1 + 2 (k − 1)), so 1.25
  raises them by half. `dim(k)` keeps the fraction k of the brightness of edge, glow, and eyes
  (`dim(1.0)` restores), and works through `.animate` (`member.animate.dim(0.15)`). A
  Linelander's `.animate` also leaves `luster`, `brightness`, and `visible` as the look it shows
  at its end, so a `there_and_back` dim (s14.049) ends at full brightness, attributes included.
- `m.Indicate` on a Linelander, or on the cut of a plane figure, lights it (its edge toward
  `EYE`, its glow up, there and back): Indicate's own color change would not show on a body
  that is already `EDGE` (s13.036, s13.037, s14.003, s14.044, s14.077a).
- Voice dashes keep their speed: a cue that stretches a dash's run time is ignored (the dash
  runs its course and is gone), and each dash starts where its speaker is when it begins, not
  where he was when the call was written (ruling 25). Inside a group whose own run time is
  stretched, ManimGX scales every part, the dash included. A dash takes its sizes from the shot
  when it is made, or from `shot=` (s13.050a's voices, made before the zoom of their line).
- The motion and the Marriage Chorus are one dt updater on each Linelander, on each far crowd
  leaf, and on each rider, driven by one function of scene time (`LineWorld.offset`): so a
  tween on a moving member (`luster_to`, `dim`, `Indicate`, `vanish`) composes with the
  motion (ManimGX runs an object's own updaters beneath its tweens). The updaters remove
  themselves once the row is at rest for good, so later plays are computed in one batch again.
  A rider that turns while the row moves (s13.009's walk with turns) is driven through the
  copy its tween runs on, the ride turned back by the turn made so far: within 0.02 u while
  it turns, exact when the tween ends. `start_motion` and `add_rider` drive their objects from
  the moment they are called (still until their instant acts), so a tween that takes a member
  or rider before the instant in the same group (a zoom's restroke, a walk, `Create(bond_arc)`,
  as s13.009, s13.029, and s13.030 list them) still carries the ride; and when two tweens of one
  moving object overlap, the ride passes from the first to end to the other (ManimGX runs the
  updaters only on the copy of the first). `LineWorld.restroke_live` asks the scene's zooms to
  restroke the world each frame rather than by a tween (a matter of cost only).
- `stir` is a procedure that sets paint only (frame by frame): a tween of several keyframes
  begun with another tween of the same moving member froze it (ManimGX's compositor), and a
  procedure never touches the points.
- `twitter`, `war_cry`, and `strain` take `span=(x0, x1)`, the x range of the members that take
  part; by default the frame the scene shows when they begin (`twitter`: as each spark is born,
  so the sparks follow a zoom), and outside a scene the current shot's width around the King.
- `plate_p61` keeps its caption group (`eyes`, `v_arrows`, `caption`) out of the plate's own
  family, so `self.add(plate)` adds the figure without it, as s13.024 needs; the plates are set
  for the shots they show in (PLATE 12.8, NEAR 4.8) unless given `shot=`.
- `world.line` restrokes itself (its width only) when it is in a scene without its world.

Additions to the contract: `Linelander.title`, `extent`, `voice(speed=, fade=, shot=)`,
`speak(fade=, shot=)`, `centroid`, `radius`, `set_luster`, `set_visible`, `y=` and
`hypothetical=` at construction; `dash(fade=, hold=, shot=)`; `LineWorld.nearest` and `view`
(what `sight.LineSight` shows), `dance_length`, `dance_counter`, `draw_line` (§ 13's entry), the
`moves` of the last `to_and_fro` (for the chirps), `cutters` (the plane figures `cut_by`
registered, which `sight.LineSight` sees), `offset`, `moving`, `dancing`, `riders`; module
`chorus_pulse`, `chorus_offset`, and the `CHORUS_*` times.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Self

import numpy as np

import manimgx as m
from manimgx.animation import clock
from manimgx.animation.transform import Animate as _Animate
from manimgx.mobject import flow
from manimgx.mobjects.shapes import dash_pattern

if TYPE_CHECKING:
    from flatland.figures import Figure
    from flatland.style import Shot

__all__ = [
    "CHORUS_COUNT",
    "CHORUS_FREEZE",
    "CHORUS_LAST",
    "CHORUS_LENGTH",
    "CHORUS_PERIOD",
    "CHORUS_RESUME",
    "Callouts",
    "CensusTags",
    "GhostRanks",
    "Hatching",
    "KING_LENGTH",
    "LINE_HALF",
    "LINE_Y",
    "LineCompass",
    "LineWorld",
    "Linelander",
    "Plate61",
    "Plate70",
    "SPEED",
    "VOICE_SPEED",
    "chorus_offset",
    "chorus_pulse",
    "dash",
    "ghost_ranks",
    "hatching",
    "line_compass",
    "plate_p61",
    "plate_p70",
]

LINE_Y: float = -0.9
"""The Line's height in a LINE-width frame (6.4 × 3.6 u): below the middle, so the Square has
room in the Plane above it (bible § 6.1)."""
KING_LENGTH: float = 0.587
"""The King's length, 6·457 inches (§ 14), in units of eleven inches."""
LINE_HALF: float = 500.0
"""The Line runs from x = −500 to 500, so no zoom out finds its end (bible § 11.9)."""
SPEED: float = 0.8
"""All Linelanders move together at this speed, in u/s (bible § 2.7, § 13 "the same velocity")."""
VOICE_SPEED: float = 12.0
"""A voice's dash runs along the Line at this speed, in u/s (bible § 6.1)."""

CHORUS_PERIOD: float = 0.25
"""The Marriage Chorus: one pulsation every quarter second (docs/sound.md § 4.5, `chorus`)."""
CHORUS_FREEZE: float = 12.5
"""The 51st pulsation, the four-voice chord: everyone pauses in full career for 4.0 s."""
CHORUS_RESUME: float = 16.5
"""The 52nd pulsation, when the dance resumes."""
CHORUS_LAST: float = 28.75
"""The 101st and last pulsation."""
CHORUS_LENGTH: float = 29.0
"""The dance is over: the 101st pulsation's swing has ended."""
CHORUS_COUNT: int = 101

EXTENT: float = 6.4
"""Linelanders are drawn in full out to this distance from the King (frames up to twice LINE
width centered on him show only full Linelanders); beyond it they are the cheap far crowd."""
GAP: tuple[float, float] = (0.12, 0.26)
"""Neighbors' gaps in u: touching is death (§ 14)."""
SEED: int = 1313

# Per kind: stroke px at LINE width (0 for a point) and the default length in u (bible § 2.1).
_KINDS: dict[str, tuple[float, float]] = {
    "king": (11.0, KING_LENGTH),
    "man": (8.0, 0.42),
    "boy": (7.0, 0.20),
    "woman": (0.0, 0.0),
    "girl": (0.0, 0.0),
}
_LENGTHS: dict[str, tuple[float, float]] = {"man": (0.35, 0.50), "boy": (0.15, 0.25)}
# A point's core and halo radii in u at LINE width, and the halo's opacity (bible § 6.1).
_POINTS: dict[str, tuple[float, float, float]] = {
    "woman": (0.032, 0.07, 0.15),
    "girl": (0.024, 0.055, 0.15),
}
_HALO_STEPS: tuple[tuple[float, float], ...] = ((1.0, 0.07), (0.64, 0.18))
"""The halo as two discs, outermost first: radius as a share of the halo's, and opacity. One
flat disc at 0.15 reads as a gray target; these sum to 0.24 near the core and 0.07 at the rim,
so the point reads as light (the bible's 0.15 is their average over the halo)."""
# The segment glow: three bands at 4×, 2.4×, and 1.5× the stroke (bible § 6.1), carried by two
# leaves (Appendix C ruling 2): the body's background stroke is the inner band, one aura copy
# carries the two outer ones. Opacities solved so the bands' sums follow a Gaussian (peak 0.30,
# σ 0.8 stroke widths), as bible § 1.3 does, so the outermost step stays faint and reads as light.
_GLOW: tuple[tuple[float, float], ...] = ((4.0, 0.04), (2.4, 0.105), (1.5, 0.095))
_EYE_RATIO: float = 0.42
"""An eye dot's radius as a fraction of the stroke px: a tiny white point at each end."""
_LINE_PX: float = 1.2
_LINE_OPACITY: float = 0.55
_DASH: tuple[float, float, float, float] = (0.36, 5.0, 22.0, 0.24)
"""A voice's dash: length in u at LINE width (about one frame's travel at 12 u/s, so it reads as
one moving dash, not a strobe), a white core's px, its glow's px and opacity (wide enough to
show as it passes over Linelanders of the same color)."""
_DASHED_DASH: tuple[float, float, float] = (3.0, 6.0, 6.0)
"""A hypothetical voice (`dashed=True`): stroke px, dash px on and off (bible § 1.2, § 1.4)."""
_CUT_PX: tuple[float, float] = (8.0, 18.0)
"""The segment a plane figure cuts from the Line: stroke px and glow px (§ 14 "I see you still")."""
_FILLER: dict[str, float] = {"man": 0.38, "woman": 0.42, "boy": 0.07, "girl": 0.13}
"""The mix beyond the King's retinue: two girls born for every boy (§ 13)."""
_TITLES: dict[str, str] = {"king": "the King", "man": "a Man", "boy": "a boy",
                           "woman": "a Woman", "girl": "a girl"}
"""Default titles, for labels and the strip's "the King's view" (bible § 4.1)."""
_STOPS: int = 13
"""Gradient stops along a segment while it stirs (a brightness profile along it)."""
_SPARK: tuple[tuple[float, float], ...] = ((32.0, 0.13), (18.0, 0.26), (9.0, 1.0))
"""A twitter spark, outermost first: diameters in px and opacities of two `EDGE` halo discs
and an `EYE` core, all wider than a Man's stroke (8 px), so a spark reads over the member it
lights; two halo steps, because one flat disc reads as a gray target, not as light."""
_HYPO: tuple[float, float, float] = (0.55, 12.0, 7.0)
"""A hypothetical Linelander's bar: width as a share of the kind's px, dash px on and off. A
1.5 px dashed line would vanish into the Line itself, so the imagined bar keeps half its
body's weight, `STONE`, dashed, without glow or eyes (bible § 1.4)."""
_SETTLE: float = 0.25
"""Seconds over which a chorus stopped in mid-swing eases back to rest."""
_CORNER: float = 0.1
"""The motion's triangle wave turns round over this share of each half-swing's travel (a short
parabola), so the reversal reads as a bounce, not a jerk; elsewhere the speed is exact."""


def _st():
    """The style module, imported lazily (it is built beside this one)."""
    from flatland import style

    return style


def _shot(shot: Shot | None) -> Shot:
    return shot if shot is not None else _st().shot()


def _zoom_factor(shot: Shot) -> float:
    """How much px sizes thin when the frame is wider than LINE width: none at LINE width or
    closer, (LINE / width)^0.3 beyond, never under a quarter."""
    line = _st().LINE
    if shot.width <= line:
        return 1.0
    return float(np.clip((line / shot.width) ** 0.3, 0.25, 1.0))


def _px(shot: Shot, px: float) -> float:
    """A stroke width for `px` master pixels at this shot, with the zoom-out thinning."""
    return shot.sw(px * _zoom_factor(shot))


def _len(shot: Shot, px: float) -> float:
    """A length in units for `px` master pixels at this shot, with the zoom-out thinning."""
    return shot.u(px * _zoom_factor(shot))


def _circle_points(center: np.ndarray, radius: float) -> np.ndarray:
    """The control points of a circle path (a fixed count, so circles of any radius blend)."""
    return m.Circle(radius=max(radius, 1e-4), arc_center=np.asarray(center, dtype=float)).points


def _p(x: float, y: float = LINE_Y) -> np.ndarray:
    return np.array([x, y, 0.0], dtype=float)


def _v(point: Any) -> np.ndarray:
    a = np.asarray(point, dtype=float).reshape(-1)
    return a if len(a) == 3 else np.array([a[0], a[1], 0.0])


def _straight(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The four control points of a straight cubic from a to b."""
    a, b = _v(a), _v(b)
    return np.array([a, a + (b - a) / 3, a + 2 * (b - a) / 3, b])


def _polyline_points(polylines: Iterable[Sequence[np.ndarray]]) -> np.ndarray:
    """One path's control points holding each polyline as a subpath of straight cubics."""
    blocks = []
    for line in polylines:
        pts = [_v(q) for q in line]
        for a, b in zip(pts, pts[1:], strict=False):
            if np.linalg.norm(b - a) > 1e-9:
                blocks.append(_straight(a, b))
    if not blocks:
        return np.array([_p(-LINE_HALF)] * 4)
    return np.vstack(blocks)


def _dash_runs(corners: Sequence[np.ndarray], on: float, off: float, *, closed: bool
               ) -> list[list[np.ndarray]]:
    """Dashes along a polyline, `on` drawn and `off` blank (lengths in u): an open line starts
    and ends with a dash, a closed one has whole periods all round (both spread evenly to fit).
    Each dash is a polyline (it bends where it crosses a corner)."""
    pts = [_v(q) for q in corners]
    if closed and len(pts) > 2:
        pts = [*pts, pts[0]]
    seg = [(a, b, float(np.linalg.norm(b - a))) for a, b in zip(pts, pts[1:], strict=False)]
    total = sum(s for _, _, s in seg)
    if total <= 1e-9:
        return []
    period = max(on + off, 1e-6)
    if closed:
        n = max(3, int(round(total / period)))
        k = total / (n * period)
        starts = [i * period * k for i in range(n)]
    else:
        n = max(1, int(round((total + off) / period)))
        k = total / (n * on + (n - 1) * off) if n > 1 else total / max(on, 1e-9)
        starts = [i * period * k for i in range(n)]
    dash_len = on * k if (closed or n > 1) else total
    cum = np.cumsum([0.0] + [s for _, _, s in seg])

    def at(s: float) -> tuple[np.ndarray, int]:
        i = int(np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(seg) - 1))
        a, b, length = seg[i]
        t = 0.0 if length <= 1e-12 else (s - cum[i]) / length
        return a + (b - a) * min(max(t, 0.0), 1.0), i

    runs = []
    for s0 in starts:
        s1 = min(s0 + dash_len, total)
        p0, i0 = at(s0)
        p1, i1 = at(s1)
        run = [p0]
        for j in range(i0, i1):
            run.append(seg[j][1])
        run.append(p1)
        runs.append(run)
    return runs


def _baseline(mob: m.Mobject) -> float:
    """The baseline of a line of text: the median bottom of its glyphs."""
    glyphs = mob.family_members_with_points()
    if not glyphs:
        return float(mob.get_bottom()[1])
    return float(np.median([g.get_bottom()[1] for g in glyphs]))


def _frame_x(scene: Any) -> tuple[float, float] | None:
    """The x range of the frame a scene shows now (its `view_rect`, else its camera frame), or
    None outside a scene: the default span of `strain`, `twitter`, and `war_cry`."""
    if scene is None:
        return None
    rect = getattr(scene, "view_rect", None)
    if callable(rect):
        try:
            x0, _, x1, _ = rect()
            return float(min(x0, x1)), float(max(x0, x1))
        except Exception:  # noqa: BLE001 - a scene without a flat frame: its camera's
            pass
    frame = getattr(getattr(scene, "camera", None), "frame", None)
    if frame is None:
        return None
    try:
        c, w = np.asarray(frame.get_center(), dtype=float), float(frame.width)
    except Exception:  # noqa: BLE001
        return None
    return float(c[0] - w / 2), float(c[0] + w / 2)


def _rgba(color: Any, alpha: float) -> np.ndarray:
    c = m.ManimColor(color).to_rgb()
    return np.array([c[0], c[1], c[2], alpha], dtype=float)


def _ramp(x: float) -> float:
    """Constant speed with short eased ends (10 % each): a glide."""
    x = min(1.0, max(0.0, x))
    r = 0.1
    v = 1.0 / (1.0 - r)
    if x <= r:
        return v * x * x / (2 * r)
    if x >= 1 - r:
        q = 1 - x
        return 1 - v * q * q / (2 * r)
    return v * r / 2 + v * (x - r)


# ── the Marriage Chorus's clock (docs/sound.md § 4.5) ────────────────────────────────────


def chorus_pulse(t: float) -> int:
    """The pulsation of the Marriage Chorus at `t` seconds after its first, as the `chorus`
    cue counts them: 0 before the first; 1 to 50 a quarter second apart; 51 from 12.5 s, held
    through the 4.0 s freeze; 52 to 101 from 16.5 s, a quarter second apart; 101 after.

    Args:
        t: Seconds after pulse 1.

    Returns:
        The pulsation, 0 to 101.
    """
    t = float(t)
    if t < 0:
        return 0
    if t < CHORUS_FREEZE:
        return min(int(t / CHORUS_PERIOD + 1e-9) + 1, 50)
    if t < CHORUS_RESUME:
        return 51
    return min(52 + int((t - CHORUS_RESUME) / CHORUS_PERIOD + 1e-9), CHORUS_COUNT)


def chorus_offset(t: float) -> float:
    """Where the row stands in the Marriage Chorus at `t` seconds after its first pulsation,
    as a fraction of the dance's amplitude: one full sine swing per pulsation (out South and
    back through rest to North and home), at rest through the freeze (the 51st, 12.5 to
    16.5 s, "in full career") and from 29.0 s on, when the 101st swing ends.

    Args:
        t: Seconds after pulse 1.

    Returns:
        The offset, −1 to 1.
    """
    t = float(t)
    if t < 0 or t >= CHORUS_LENGTH or CHORUS_FREEZE <= t < CHORUS_RESUME:
        return 0.0
    phase = t / CHORUS_PERIOD if t < CHORUS_FREEZE else (t - CHORUS_RESUME) / CHORUS_PERIOD
    return float(math.sin(2 * math.pi * phase))


# ── the row's motion through scene time ──────────────────────────────────────────────────


def _wave(tau: float, amplitude: float, speed: float) -> float:
    """The to-and-fro as a triangle wave that starts at rest heading North (negative x): to
    −A, back through 0 to +A, and home, at `speed`, turning round over a short parabola."""
    if amplitude <= 0 or speed <= 0:
        return 0.0
    a2 = amplitude / (1.0 - _CORNER / 2)
    period = 4.0 * a2 / speed
    x = (tau / period) % 1.0
    if x < 0.25:
        u = 4.0 * x
    elif x < 0.75:
        u = 2.0 - 4.0 * x
    else:
        u = 4.0 * x - 4.0
    au = abs(u)
    if au > 1.0 - _CORNER:
        e = au - (1.0 - _CORNER)
        au = 1.0 - _CORNER + e - e * e / (2 * _CORNER)
    return -a2 * math.copysign(au, u)


def _wave_period(amplitude: float, speed: float) -> float:
    """The motion's period in seconds: about 4 · amplitude / speed (3.16 s by default)."""
    return 4.0 * amplitude / (1.0 - _CORNER / 2) / speed


def _phase_for(value: float, amplitude: float, speed: float) -> float:
    """A time into the wave at which it shows `value` while heading North (decreasing)."""
    period = _wave_period(amplitude, speed)
    lo, hi = (0.75 * period, period) if value >= 0 else (0.0, 0.25 * period)
    for _ in range(48):  # the decreasing branch: bisection
        mid = (lo + hi) / 2
        if _wave(mid, amplitude, speed) > value:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2 % period


def _speed_for(m0: float, amplitude: float, speed: float, first: str, elapsed: float) -> float:
    """The speed nearest `speed` at which a motion started at offset `m0` (heading `first`)
    passes the rest place heading North after exactly `elapsed` seconds."""
    amp = max(float(amplitude), 1e-6)
    if abs(m0) > amp or elapsed <= 0:
        return speed
    sign = -1.0 if first == "south" else 1.0
    period0 = _wave_period(amp, speed)
    frac = _phase_for(sign * m0, amp, speed) / period0  # where in the swing it starts
    target = 0.0 if sign > 0 else 0.5  # rest, heading North, comes at these points of a swing
    best: float | None = None
    for k in range(0, 1000):  # whole swings to go: the speed rises with each
        turns = k + target - frac
        if turns <= 1e-9:
            continue
        v = speed * period0 * turns / elapsed
        if best is None or abs(v - speed) < abs(best - speed):
            best = v
        if v > 2.0 * speed:
            break
    return speed if best is None else best


def _ride_copy(copy: m.Mobject, rider: m.Mobject, world: LineWorld, now: float, dt: float
               ) -> None:
    """Drive the copy of a rider that a tween runs the rider's updaters on. A turning tween
    (a walk with turns) turns that copy's points about the rider's start, so the ride is set,
    not added: the displacement gathered since the tween took the rider, turned back by the
    turn the tween has made so far (read from the rider's heading as last shown). When the copy
    belongs to a tween that does not turn (a zoom's restroke, composed with the walk), the ride
    is not turned back."""
    ride = world._ride
    state = copy.__dict__.get("_lineland_ride_state")
    if state is None:
        state = copy.__dict__["_lineland_ride_state"] = [now - dt, np.zeros(3)]
    a, b = world._riding(rider, state[0], now)
    acc = ride.offset(b) - ride.offset(a) if b > a else 0.0
    theta = 0.0
    h1, h0 = getattr(rider, "heading", None), getattr(copy, "heading", None)
    if isinstance(h1, (int, float)) and isinstance(h0, (int, float)):
        if _owner_turns(world, copy, rider) is not False:
            theta = math.atan2(math.sin(h1 - h0), math.cos(h1 - h0))
    want = np.array([acc * math.cos(theta), -acc * math.sin(theta), 0.0])
    step = want - state[1]
    if np.any(step):
        copy.shift(step)
    state[1] = want


def _owner_turns(world: LineWorld, copy: m.Mobject, rider: m.Mobject) -> bool | None:
    """Whether the tween whose copy this is turns the rider (its first and last keyframes
    differ in heading), from the play's compositor (ManimGX 0.1.1: `scene.compositor.leaves`,
    each leaf's tweens); None when that cannot be told."""
    ref = world._scene_ref
    scene = ref() if ref is not None else None
    leaves = getattr(getattr(scene, "compositor", None), "leaves", None)
    if not leaves:
        return None
    for leaf in rider.family_members_with_points():
        entry = leaves.get(id(leaf))
        if entry is None:
            continue
        for part in getattr(entry, "parts", ()):
            tween = getattr(part, "tween", None)
            if getattr(tween, "_model", None) is not copy:
                continue
            frames = getattr(tween, "frames", None) or ()
            if len(frames) < 2:
                return False
            a, b = getattr(frames[0], "heading", None), getattr(frames[-1], "heading", None)
            if not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
                return False
            return abs(math.atan2(math.sin(b - a), math.cos(b - a))) > 1e-6
        return None
    return None


@dataclass
class _Leg:
    """One stretch of to-and-fro, from `t0` until halted at `t1`."""

    t0: float
    tau0: float
    speed: float
    amplitude: float
    center: float
    sign: float
    t1: float = math.inf


class _Ride:
    """The row's displacement from its rest place as a function of scene time: the motion's
    legs (each a triangle wave from where the last left the row) and the Marriage Chorus."""

    def __init__(self) -> None:
        self.legs: list[_Leg] = []
        self.d_t0: float | None = None
        self.d_amp = 0.0
        self.d_stop = math.inf
        self.pending = 0  # `start_motion`/`add_rider` instants made and not yet acted

    def motion(self, t: float) -> float:
        leg = next((g for g in reversed(self.legs) if g.t0 <= t), None)
        if leg is None:
            return 0.0
        tt = min(t, leg.t1)
        return leg.center + leg.sign * _wave(tt - leg.t0 + leg.tau0, leg.amplitude, leg.speed)

    def chorus(self, t: float) -> float:
        if self.d_t0 is None:
            return 0.0
        if t < self.d_stop:
            return self.d_amp * chorus_offset(t - self.d_t0)
        held = self.d_amp * chorus_offset(self.d_stop - self.d_t0)
        return held * max(0.0, 1.0 - (t - self.d_stop) / _SETTLE)

    def offset(self, t: float) -> float:
        return self.motion(t) + self.chorus(t)

    def moving(self, t: float) -> bool:
        return bool(self.legs) and self.legs[-1].t0 <= t < self.legs[-1].t1

    def start(self, t: float, speed: float, amplitude: float, first: str) -> None:
        m0 = self.motion(t)
        self.halt(t)
        sign = -1.0 if first == "south" else 1.0
        amp = max(float(amplitude), 1e-6)
        if abs(m0) <= amp:
            center, tau0 = 0.0, _phase_for(sign * m0, amp, speed)
        else:  # restarted with a smaller swing: begin at its extreme
            center = m0 - math.copysign(amp, m0)
            tau0 = (0.75 if sign * m0 > 0 else 0.25) * _wave_period(amp, speed)
        self.legs.append(_Leg(t, tau0, float(speed), amp, center, sign))

    def halt(self, t: float) -> None:
        if self.legs and self.legs[-1].t1 == math.inf:
            self.legs[-1].t1 = max(t, self.legs[-1].t0)

    def static_from(self) -> float:
        """The time after which the displacement never changes again (inf while it does, or
        while an instant that will move it is waiting to act)."""
        if self.pending > 0:
            return math.inf
        end = -math.inf
        if self.legs:
            end = self.legs[-1].t1
        if self.d_t0 is not None:
            if self.d_stop < math.inf:
                end = max(end, self.d_stop + _SETTLE)
            else:
                end = max(end, self.d_t0 + CHORUS_LENGTH)
        return end


# ── animations that act once, and the voices' dashes ─────────────────────────────────────


def _opened(inst: m.Animation) -> float:
    """When an instant's window opened, in scene time. ManimGX begins a part whose window
    opens with its play at the play's first frame when nothing else in the play falls between
    frames; the play's start (`scene.clock` while it plays) is then the true time."""
    now = float(clock.now)
    scene = inst.__dict__.get("_scene")
    start = getattr(scene, "clock", None)
    if start is None:
        return now
    try:
        frame = 1.0 / float(scene._fps())
    except Exception:  # noqa: BLE001 - a scene without ManimGX's frame rate
        frame = 1.0 / 30.0
    start = float(start)
    return start if start <= now < start + frame - 1e-9 else now


class _Instant(m.Animation):
    """An animation that acts once, when its window opens, and then does nothing however
    long the window is stretched: it starts or ends an updater, so it can be a cue's
    animation (bible § 11.1, *updater*). It makes the play it is in run frame by frame."""

    def __init__(self, action: Callable[[_Instant], None], *, mobject: m.Mobject | None = None,
                 introducer: bool = False) -> None:
        self._action = action
        self.acted = False
        super().__init__(mobject, run_time=0.0, rate_func=m.linear, introducer=introducer)

    def begin(self) -> None:
        if not self.acted:
            self.acted = True
            self._action(self)

    def finish(self) -> None:
        if not self.acted:  # a play that never opened its window still acts once
            self.begin()

    def interpolate(self, alpha: float) -> None:
        pass

    def advance(self, t: Any) -> None:
        pass

    def clean_up_from_scene(self, scene: Any) -> None:
        pass


class _Dash(m.Transform):
    """A voice: a short bright dash that leaves `anchor()` (read when the animation begins)
    and runs `reach` along the Line at `speed`, fading unless told not to. A pure tween; a
    longer run time given by a cue is ignored, so the dash keeps its speed."""

    def __init__(self, anchor: Callable[[], np.ndarray], sign: float, *, reach: float | None,
                 speed: float, color: m.ManimColor | None, dashed: bool, fade: bool | None,
                 hold: bool, shot: Shot | None = None) -> None:
        st = _st()
        sh = _shot(shot)
        self._anchor = anchor
        self._sign = 1.0 if sign >= 0 else -1.0
        self._length = _DASH[0] * sh.width / st.LINE
        self._reach = 2.0 * sh.width if reach is None else max(float(reach), 0.0)
        self._fades = (reach is not None) if fade is None else bool(fade)
        a = _v(anchor())
        b = a + np.array([self._sign * self._length, 0.0, 0.0])
        line = m.Line(a, b, cap_style=m.CapStyleType.ROUND)
        if dashed:
            w, on, off = _DASHED_DASH
            line.set_stroke(color if color is not None else st.STONE, width=_px(sh, w),
                            opacity=1.0)
            line.set_stroke(width=0.0, opacity=0.0, background=True)
            n = max(2, int(math.ceil(self._length / max(sh.u(on + off), 1e-6))))
            line.paint = line.paint.but(dash=dash_pattern(n, on / (on + off), 0, False))
        else:
            _, w, g, g_alpha = _DASH
            line.set_stroke(st.EYE, width=_px(sh, w), opacity=1.0)
            line.set_stroke(color if color is not None else st.EDGE, width=_px(sh, g),
                            opacity=g_alpha, background=True)
        line.set_z_index(st.Z.OVER)
        self._natural: float | None = None
        natural = max(self._reach / max(float(speed), 1e-6), 1 / 30)
        super().__init__(line, keys=(None, self._end), run_time=natural, rate_func=m.linear,
                         introducer=True, remover=not hold)
        self._natural = natural

    @property
    def run_time(self) -> float:
        return self._run_time

    @run_time.setter
    def run_time(self, value: float) -> None:
        if value < 0:
            raise ValueError(f"The run_time of a dash cannot be negative, not {value}")
        if getattr(self, "_natural", None) is None:
            self._run_time = value
        # else: a dash keeps its speed (a cue's longer span is ignored)

    def begin(self) -> None:
        a = _v(self._anchor())
        self.mobject.put_start_and_end_on(a, a + np.array([self._sign * self._length, 0.0, 0.0]))
        super().begin()

    def _end(self, c: m.Mobject) -> m.Mobject:
        c.shift(np.array([self._sign * self._reach, 0.0, 0.0]))
        if self._fades:
            c.set_stroke(opacity=0.0)
            c.set_stroke(opacity=0.0, background=True)
        return c


def dash(x: float, direction: str = "both", *, reach: float | None = 6.0,
         speed: float = VOICE_SPEED, color: m.ManimColor | None = None, dashed: bool = False,
         y: float = LINE_Y, fade: bool | None = None, hold: bool = False,
         shot: Shot | None = None) -> m.Animation:
    """A voice dash from any point of the Line, as `Linelander.voice` draws them: the Square's
    voice once his vertex or cut is in the Line (`dash(-0.41, "both")`), disguised voices
    (`dashed=True`, § 14), the arrivals at the far-off wives. A pure tween; the dash joins the
    scene as it begins and leaves it at its end.

    Args:
        x: Where the dash leaves the Line.
        direction: "north" (screen-left), "south", or "both".
        reach: How far it runs, in u, fading as it goes; None runs it twice the shot's width
            without fading (a voice that must arrive).
        speed: Its speed in u/s; the run time is `reach / speed`.
        color: The glow's color (`EDGE`), or a dashed dash's stroke (`STONE`).
        dashed: A hypothetical voice: `STONE`, dashed 6 px on and 6 px off, no glow.
        y: The Line's height.
        fade: Whether it fades as it runs; None: unless `reach` is None.
        hold: Whether it stays where it stops (not removed), to be measured or faded later.
        shot: The shot whose sizes it takes (its px, its length, `reach=None`'s distance);
            None: the current one. Give the shot it plays in when it is built before a cut or a
            zoom that comes earlier in the same line (s13.050a).

    Returns:
        The animation (a group of two for "both").

    Raises:
        ValueError: For an unknown direction.
    """
    signs = _signs(direction)
    start = _p(float(x), float(y))
    dashes = [_Dash(lambda: start, s, reach=reach, speed=speed, color=color, dashed=dashed,
                    fade=fade, hold=hold, shot=shot) for s in signs]
    return dashes[0] if len(dashes) == 1 else m.AnimationGroup(*dashes)


def _signs(direction: str) -> list[float]:
    if direction == "north":
        return [-1.0]
    if direction == "south":
        return [1.0]
    if direction == "both":
        return [-1.0, 1.0]
    raise ValueError(f"direction must be 'north', 'south' or 'both', not {direction!r}")


class _LookTween(m.Transform):
    """A tween through keyframes that are functions of the object as it begins (paint only),
    which leaves the object's look attributes as its last keyframe's (`after`)."""

    def __init__(self, mob: m.Mobject, keys: Sequence[Any], *,
                 after: Callable[[m.Mobject], object] | None = None, **options: Any) -> None:
        self._after = after
        super().__init__(mob, keys=tuple(keys), **options)

    def finish(self) -> None:
        super().finish()
        if self._after is not None:
            self._after(self.mobject)


def _eased_end(anim: m.Animation) -> float:
    """Where an animation's rate function leaves it at its end (1 for most; 0 for
    `there_and_back`), as ManimGX eases each part's progress."""
    return float(anim.rate_func(0.0 if anim.reverse_rate_function else 1.0))


class _LookAnimate(_Animate):
    """`Linelander.animate`: ManimGX's `Animate`, whose finish also leaves the look attributes
    (luster, brightness, visibility) as the look it shows. ManimGX carries out the recorded
    calls on the object at the end (`dim(0.8)` sets the brightness to 0.8) and then shows the
    rate function's end, which for `there_and_back` (s14.049) is the look it began with; the
    attributes follow what is shown, so a later restroke does not dim it again."""

    def begin(self) -> None:
        mob = self.mobject
        self._look0 = (mob._luster, mob._dimk, mob._visible)  # type: ignore[attr-defined]
        super().begin()

    def finish(self) -> None:
        super().finish()
        look0 = self.__dict__.get("_look0")
        r = _eased_end(self)
        if look0 is None or abs(r - 1.0) < 1e-9:
            return
        mob = self.mobject
        look1 = (mob._luster, mob._dimk, mob._visible)  # type: ignore[attr-defined]
        lu, dk, vi = (a + (b - a) * r for a, b in zip(look0, look1, strict=True))
        mob._luster, mob._dimk, mob._visible = lu, max(0.0, dk), min(1.0, max(0.0, vi))  # type: ignore[attr-defined]


def _mix(a: Any, b: Any, t: float) -> np.ndarray:
    """Colors a and b mixed, t of the way from a to b, as RGB."""
    ca, cb = np.array(m.ManimColor(a).to_rgb()), np.array(m.ManimColor(b).to_rgb())
    return ca + (cb - ca) * float(t)


def _light_tint(color: Any) -> Any:
    """The color an `Indicate` lights a Linelander or a cut with: `EYE` for its own `EDGE`
    (or no color: the light is white), else the color given."""
    st = _st()
    if color is None:
        return st.EYE
    rgb = np.array(m.ManimColor(color).to_rgb())
    if np.allclose(rgb, m.ManimColor(st.EDGE).to_rgb(), atol=1e-3):
        return st.EYE
    return color


# ── a Linelander ─────────────────────────────────────────────────────────────────────────


def _dim_call(mob: Linelander, k: float = 0.5) -> Linelander:
    return mob._set_dim(k)


class _DimInt(int):
    """`Linelander.dim`: the int 3 that ManimGX reads as the points' dimension, and a method
    that dims the Linelander (the merged request's name meets ManimGX's attribute). `__func__`
    lets `.animate.dim(k)` record it as a method."""

    _owner: Linelander

    def __new__(cls, owner: Linelander) -> _DimInt:
        obj = int.__new__(cls, 3)
        obj._owner = owner
        return obj

    def __call__(self, k: float = 0.5) -> Linelander:
        return self._owner._set_dim(k)

    @property
    def __func__(self) -> Callable[..., Linelander]:
        return _dim_call

    def __deepcopy__(self, memo: dict[int, Any]) -> int:
        return 3

    def __reduce__(self) -> tuple[type, tuple[int]]:
        return (int, (3,))


class _DimSlot:
    """A data descriptor: reading gives a `_DimInt`, writing (ManimGX sets 3) is checked."""

    def __get__(self, obj: Linelander | None, owner: type) -> Any:
        if obj is None:
            return self
        return _DimInt(obj)

    def __set__(self, obj: Linelander, value: int) -> None:
        if int(value) != 3:
            raise ValueError("a Linelander's points are 3-vectors")


class Linelander(m.VGroup):
    """An inhabitant of Lineland (§ 13): a Man, boy, or the King is a short luminous segment on
    the Line with an eye at each end; a Woman or girl is a lustrous point.

    Family for a segment: [0] glow (an aura copy of the body carrying two bands), [1] body (the
    segment, its background stroke the inner glow band), [2] eyes (two dots, north then south).
    For a point: [0] glow (the halo, two discs), [1] core; `eyes` is a group holding the core.

    Args:
        kind: "man", "boy", "woman", "girl", or "king".
        x: The center's position along the Line.
        length: The segment's length in u; None takes the kind's default (the King 0.587, a Man
            0.42, a boy 0.20). Points have no length.
        y: The Line's height (`LINE_Y`; another for a Line drawn elsewhere, as in § 16).
        hypothetical: Draw it as bible § 1.4's imagined figure: a `STONE` dashed bar (a dashed
            ring for a point), no glow, no eyes (see `hypothetical()`).

    Attributes:
        title: How labels and the sight strip name it ("the King", "a Man", ...); settable.

    Raises:
        ValueError: For an unknown kind.
    """

    dim = _DimSlot()
    kind: str
    title: str

    def __init__(self, kind: str = "man", *, x: float = 0.0, length: float | None = None,
                 y: float = LINE_Y, hypothetical: bool = False) -> None:
        if kind not in _KINDS:
            raise ValueError(f"unknown Linelander kind {kind!r}; known: {', '.join(_KINDS)}")
        super().__init__()
        st = _st()
        self.kind = kind
        self.title = _TITLES[kind]
        self.px, default = _KINDS[kind]
        self.imagined = bool(hypothetical)
        self._luster = 1.0
        self._dimk = 1.0
        self._visible = 1.0
        y = float(y)
        if self.is_point:
            core_r, halo_r, _ = _POINTS[kind]
            ppu = 1920 / st.LINE  # master px per unit at LINE width
            self._core_px, self._halo_px = core_r * ppu, halo_r * ppu
            self.glow = m.VGroup(*(
                m.VMobject(stroke_width=0, fill_color=st.EDGE, fill_opacity=a)
                .set_points(_circle_points(_p(x, y), k * halo_r))
                for k, a in _HALO_STEPS))
            self.body = m.VMobject(stroke_width=0, fill_color=st.EYE, fill_opacity=1.0)
            self.body.set_points(_circle_points(_p(x, y), core_r))
            self.add(self.glow, self.body)
            self.eyes = m.VGroup(self.body)
        else:
            size = float(default if length is None else length)
            a, b = _p(x - size / 2, y), _p(x + size / 2, y)
            round_cap = m.CapStyleType.ROUND
            if self.imagined:
                self.body = m.VMobject(cap_style=m.CapStyleType.BUTT)
                self.body.set_points(_polyline_points([[a, b]]))
            else:
                self.body = m.Line(a, b, stroke_color=st.EDGE, cap_style=round_cap)
            self.glow = m.Line(a, b, stroke_color=st.EDGE, cap_style=round_cap)
            for leaf in (self.body, self.glow):
                leaf.set_sheen_direction(m.RIGHT)
            self.eyes = m.VGroup(*(
                m.VMobject(stroke_width=0, fill_color=st.EYE, fill_opacity=1.0)
                .set_points(_circle_points(end, 0.01)) for end in (a, b)))
            self.add(self.glow, self.body, self.eyes)
        self.set_z_index(st.Z.FIGURE)
        self.restroke()

    # ── geometry ────────────────────────────────────────────────────────────────────────
    @property
    def is_point(self) -> bool:
        """Whether this Linelander is a Woman or a girl, a point."""
        return self.kind in ("woman", "girl")

    def _end_points(self) -> tuple[np.ndarray, np.ndarray]:
        """The segment's two ends as drawn, north first (from the glow, whose path is one
        straight line whatever the body's dashes)."""
        a, b = self.glow.get_start(), self.glow.get_end()
        return (a, b) if a[0] <= b[0] else (b, a)

    @property
    def x(self) -> float:
        """The center's position along the Line."""
        if self.is_point:
            return float(self.body.points[:, 0].mean())
        a, b = self._end_points()
        return float((a[0] + b[0]) / 2)

    @property
    def y(self) -> float:
        """The height of the Line this Linelander lies on."""
        if self.is_point:
            return float(self.body.points[:, 1].mean())
        a, b = self._end_points()
        return float((a[1] + b[1]) / 2)

    @property
    def length(self) -> float:
        """The segment's length in u as drawn (0 for a point)."""
        if self.is_point:
            return 0.0
        a, b = self._end_points()
        return float(np.linalg.norm(b - a))

    def ends(self) -> tuple[np.ndarray, np.ndarray]:
        """The north (screen-left) and south ends; a point's two ends are its point.

        Returns:
            The two ends as 3-vectors, north first.
        """
        if self.is_point:
            c = _p(self.x, self.y)
            return c, c.copy()
        a, b = self._end_points()
        return a.copy(), b.copy()

    def extent(self) -> tuple[float, float]:
        """The x range this Linelander occupies, its core's width for a point."""
        if self.is_point:
            r = _POINTS[self.kind][0]
            return self.x - r, self.x + r
        a, b = self._end_points()
        return float(a[0]), float(b[0])

    def centroid(self) -> np.ndarray:
        """The center (for labels: the scene places a speaker label beside it), z included."""
        if self.is_point:
            return np.asarray(self.body.points, dtype=float).mean(axis=0)
        a, b = self._end_points()
        return (np.asarray(a, dtype=float) + np.asarray(b, dtype=float)) / 2

    def radius(self) -> float:
        """Half its length with the glow, or its halo's radius: how far a label keeps off."""
        if self.is_point:
            return _POINTS[self.kind][1]
        return self.length / 2

    # ── voices ──────────────────────────────────────────────────────────────────────────
    def voice(self, which: str = "bass", *, direction: str | None = None,
              reach: float | None = 6.0, speed: float = VOICE_SPEED, fade: bool | None = None,
              shot: Shot | None = None) -> m.Animation:
        """A voice: a short bright dash running along the Line from a mouth, fading as it goes
        (bible § 6.1). A Man's bass leaves his north end, his tenor his south end; by default
        each runs away from him (bass North, tenor South), `direction` sends it "north",
        "south", or "both" ways (§ 14's ranging: the bass's southward dash runs through his
        body, his length behind the tenor's). A Woman's voice leaves her point (both ways by
        default). Each dash starts where its mouth is when the animation begins (in a play of
        pure tweens, every part begins as the play does). A hypothetical Linelander's voice is
        dashed. A pure tween.

        Args:
            which: "bass", "tenor", or "both" (ignored for points).
            direction: None (away from the body), "north", "south", or "both".
            reach: How far each dash runs, in u; None: twice the shot's width, unfading (a
                voice that must arrive). The dash holds its line until it has run.
            speed: Its speed in u/s; the run time is `reach / speed`.
            fade: Whether the dashes fade as they run; None: unless `reach` is None
                (`reach=14.0, fade=False`: a voice that leaves FAR's frame and is done).
            shot: The shot whose sizes the dashes take; None: the current one (give the shot
                they play in when a zoom earlier in the same line changes it, s13.050a).

        Returns:
            The animation (a group when several dashes leave).

        Raises:
            ValueError: For an unknown `which` or `direction`.
        """
        if direction is not None:
            _signs(direction)  # validate
        if self.is_point:
            mouths: list[tuple[Callable[[], np.ndarray], list[float]]] = [
                (lambda: self.ends()[0], _signs(direction or "both"))]
        else:
            north = (lambda: self.ends()[0])
            south = (lambda: self.ends()[1])
            if which == "bass":
                ends = [(north, -1.0)]
            elif which == "tenor":
                ends = [(south, 1.0)]
            elif which == "both":
                ends = [(north, -1.0), (south, 1.0)]
            else:
                raise ValueError(f"which must be 'bass', 'tenor' or 'both', not {which!r}")
            mouths = [(f, [away] if direction is None else _signs(direction)) for f, away in ends]
        dashes = [_Dash(anchor, s, reach=reach, speed=speed, color=None, dashed=self.imagined,
                        fade=fade, hold=False, shot=shot)
                  for anchor, signs in mouths for s in signs]
        return dashes[0] if len(dashes) == 1 else m.AnimationGroup(*dashes)

    def speak(self, *, reach: float | None = 6.0, fade: bool | None = None,
              shot: Shot | None = None) -> m.Animation:
        """His two voices at once, as a Linelander speaks (script/s13.md LR 1): the bass North
        from his north end and the tenor South from his south end; a Woman's voice both ways
        from her point. `FlatMixin.line(..., speaker=king)` plays it at the line's start.

        Args:
            reach: How far the dashes run (1.2 for a ripple of many voices, s14.028); None for
                voices that must arrive.
            fade: As `voice`'s.
            shot: As `voice`'s.

        Returns:
            The animation, a pure tween.
        """
        return self.voice("both", reach=reach, fade=fade, shot=shot)

    # ── the look ────────────────────────────────────────────────────────────────────────
    @property
    def animate(self) -> Any:  # type: ignore[override]
        """ManimGX's `animate`, whose end also leaves `luster`, `brightness`, and `visible` as
        the look it shows (`m_.animate(rate_func=m.there_and_back).dim(0.8)` ends at full
        brightness, attributes included, s14.049)."""
        return _LookAnimate(self)

    @m.override_animation(m.Indicate)
    def _indicate(self, scale_factor: float = 1.2, color: Any = None, **options: Any
                  ) -> m.Animation:
        """`m.Indicate` on a Linelander lights it for a moment (s13.036, s13.037, s14.003,
        s14.044: "each member lighting as counted"): its edge whitens toward `EYE` (or toward
        `color`, if not its own `EDGE`) and its glow more than doubles, there and back;
        `scale_factor` lengthens it about its middle (1.0 keeps it). Indicate's own color
        change would not show on a body that is already `EDGE`. A pure tween; it composes
        with the row's motion and leaves the look as it was."""
        options.setdefault("rate_func", m.there_and_back)
        tint = _light_tint(color)
        k = float(scale_factor)

        def lit(c: m.Mobject) -> m.Mobject:
            c._paint_lit(tint)  # type: ignore[attr-defined]
            if abs(k - 1.0) > 1e-9:
                c.scale(k, about_point=c.centroid())  # type: ignore[attr-defined]
            return c

        return _LookTween(self, (None, lit), **options)

    def _paint_lit(self, tint: Any) -> Self:
        """The look at the height of an `Indicate`: the edge 65 % of the way to `tint`, the
        glow (or a point's halo) × 2.4 its opacity; the eyes and a point's core as they are."""
        if self.imagined:  # an imagined Linelander has no light: it shows its dashes brighter
            self.restroke()
            self.body.set_stroke(_mix(_st().STONE, tint, 0.6))
            return self
        self.restroke()
        st = _st()
        if self.is_point:
            for disc, (_, a) in zip(self.glow.submobjects, _HALO_STEPS, strict=True):
                disc.set_fill(_mix(st.EDGE, tint, 0.3), opacity=min(
                    1.0, 2.4 * a * self._gain() * self._dimk * self._visible))
            return self
        (_, o_a), (_, m_a), (_, i_a) = _GLOW
        g = 2.4 * self._gain() * self._dimk * self._visible
        self.body.set_stroke(_mix(st.EDGE, tint, 0.65))
        self.body.set_stroke(st.EDGE, opacity=min(1.0, i_a * g), background=True)
        self.glow.set_stroke(st.EDGE, opacity=min(1.0, m_a * g))
        self.glow.set_stroke(st.EDGE, opacity=min(1.0, o_a * g), background=True)
        return self

    def _gain(self) -> float:
        return max(0.0, 1.0 + 2.0 * (self._luster - 1.0))

    def set_luster(self, k: float = 1.0) -> Self:
        """Luster, as a figure's (bible § 2.7): the glow's opacities × (1 + 2 (k − 1)).

        Args:
            k: 1.0 normal; 1.25 raises the glow by half, 1.5 doubles it.

        Returns:
            Self.
        """
        self._luster = float(k)
        return self.restroke()

    def _set_dim(self, k: float = 0.5) -> Self:
        """Keep the fraction `k` of the normal brightness of edge, glow, and eyes (1.0 restores)."""
        self._dimk = max(0.0, float(k))
        return self.restroke()

    def set_visible(self, v: float = 1.0) -> Self:
        """Multiply every opacity by `v` (0 hidden, 1 shown): what `appear` and `vanish` tween.

        Returns:
            Self.
        """
        self._visible = min(1.0, max(0.0, float(v)))
        return self.restroke()

    @property
    def luster(self) -> float:
        """The luster `set_luster` and `luster_to` set (1.0 normal)."""
        return self._luster

    @property
    def brightness(self) -> float:
        """The fraction of normal brightness `dim` keeps (1.0 normal)."""
        return self._dimk

    @property
    def visible(self) -> float:
        """1.0 when shown, 0.0 after `vanish`."""
        return self._visible

    def luster_to(self, k: float, *, run_time: float = 0.5) -> m.Animation:
        """Animate the luster (the King's raptures, fury, and cheer; a Woman brightening at a
        voice). A pure tween; composes with the row's motion.

        Args:
            k: The luster to reach (see `set_luster`).
            run_time: Seconds.
        """
        return self.animate(lambda x: x.set_luster(k), run_time=run_time)

    def appear(self, run_time: float = 0.8) -> m.Animation:
        """Fade in from nothing (bible § 9: 0.8 s), whatever it showed before; it joins the
        scene if it is not there."""
        return _LookTween(self, (lambda c: c.set_visible(0.0), lambda c: c.set_visible(1.0)),
                          after=lambda mob: mob.set_visible(1.0), run_time=run_time,
                          introducer=True)

    def vanish(self, run_time: float = 0.8) -> m.Animation:
        """Fade out (a natural death, s13.031), staying where it is, invisible: it is still a
        member of its world (take it out of `world.members` if the strip must not see it)."""
        return self.animate(lambda x: x.set_visible(0.0), run_time=run_time)

    def stir(self, *, pulses: int = 3, run_time: float = 1.2) -> m.Animation:
        """Sound from outside the Line striking his side (script/s13.md VR 6): pulses of light
        inside the segment, each spreading from its middle to both ends; he does not move. A
        point's halo pulses instead. A *procedure* that sets paint only (frame by frame), so
        it never fights the row's motion or another tween of the same Linelander; it ends on
        his plain look.

        Args:
            pulses: How many pulses.
            run_time: Seconds for all of them.
        """
        pulses = max(1, int(pulses))

        def paint(mob: m.Mobject, alpha: float) -> None:
            if alpha >= 1.0 or alpha <= 0.0:
                mob.restroke()  # type: ignore[attr-defined]
                return
            mob._stir_paint((alpha * pulses) % 1.0 or 1.0)  # type: ignore[attr-defined]

        return m.UpdateFromAlphaFunc(self, paint, run_time=max(float(run_time), 1 / 30),
                                     rate_func=m.linear)

    def _stir_paint(self, phase: float) -> Self:
        """The look partway through one stir pulse (phase 0 to 1; 1 is the plain look)."""
        st = _st()
        env = 0.0 if phase >= 1.0 else (1.0 - phase) ** 0.6 * min(1.0, 4.0 * phase)
        if self.imagined:  # an imagined Linelander has no light to stir
            return self.restroke()
        if self.is_point:
            self.restroke()
            for disc, (_, a) in zip(self.glow.submobjects, _HALO_STEPS, strict=True):
                disc.set_fill(st.EDGE, opacity=min(1.0, a * self._gain() * self._dimk
                                                   * self._visible * (1.0 + 1.6 * env)))
            return self
        self.restroke()
        s = np.linspace(-1.0, 1.0, _STOPS)
        r = 1.05 * phase
        b = env * np.exp(-(((np.abs(s) - r) / 0.28) ** 2))
        k = self._dimk * self._visible
        g = self._gain() * k
        edge = np.array(m.ManimColor(st.EDGE).to_rgb())
        eye = np.array(m.ManimColor(st.EYE).to_rgb())
        white = np.minimum(1.0, 0.9 * b)[:, None]
        body = np.zeros((_STOPS, 4))
        body[:, :3] = edge * (1 - white) + eye * white
        body[:, 3] = 1.0 * k
        lift = 1.0 + 3.0 * b
        (o_w, o_a), (m_w, m_a), (i_w, i_a) = _GLOW

        def rows(alpha: float) -> np.ndarray:
            out = np.zeros((_STOPS, 4))
            out[:, :3] = edge
            out[:, 3] = np.minimum(1.0, alpha * g * lift)
            return out

        self.body.stroke_rgbas = body
        self.body.background_stroke_rgbas = rows(i_a)
        self.glow.stroke_rgbas = rows(m_a)
        self.glow.background_stroke_rgbas = rows(o_a)
        return self

    def hypothetical(self) -> Linelander:
        """A new Linelander of the same kind, size, and place drawn as an imagined one (bible
        § 1.4): a `STONE` dashed bar, half its body's weight, no glow, no eyes (a point: a
        small dashed ring). The original is untouched; it moves, fades, and speaks (in dashed
        voices) as any Linelander, and the sight strip does not see it.

        Returns:
            The new Linelander.
        """
        if self.is_point:
            ghost = Linelander(self.kind, x=self.x, y=self.y, hypothetical=True)
        else:
            ghost = Linelander(self.kind, x=self.x, length=self.length, y=self.y,
                               hypothetical=True)
        ghost.title = self.title
        return ghost

    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset stroke widths and dot sizes for a shot, so they keep their size on screen, and
        repaint the look (luster, dim, visibility).

        Args:
            shot: The shot; None is the current one (`style.shot()`).

        Returns:
            Self.
        """
        sh = _shot(shot)
        st = _st()
        k = self._dimk * self._visible
        gain = self._gain() * k
        if self.is_point:
            c = _p(self.x, self.y)
            if self.imagined:
                for disc in self.glow.submobjects:
                    disc.set_points(_circle_points(c, _len(sh, self._halo_px * 0.2)))
                    disc.set_fill(opacity=0.0)
                    disc.set_stroke(width=0.0, opacity=0.0)
                ring = _circle_points(c, _len(sh, self._halo_px * 0.75))
                self.body.set_points(ring)
                self.body.set_fill(opacity=0.0)
                self.body.set_stroke(st.STONE, width=_px(sh, 2.0), opacity=k)
                n = 6
                self.body.paint = self.body.paint.but(dash=dash_pattern(n, 0.5, 0, True))
                return self
            for disc, (kk, a) in zip(self.glow.submobjects, _HALO_STEPS, strict=True):
                disc.set_points(_circle_points(c, _len(sh, kk * self._halo_px)))
                disc.set_fill(st.EDGE, opacity=min(1.0, a * gain))
            self.body.set_points(_circle_points(c, _len(sh, self._core_px)))
            self.body.set_fill(st.EYE, opacity=k)
            return self
        w = self.px
        north, south = self._end_points()
        if self.imagined:
            share, on, off = _HYPO
            runs = _dash_runs([north, south], _len(sh, on), _len(sh, off), closed=False)
            self.body.set_points(_polyline_points(runs))
            self.body.set_stroke(st.STONE, width=_px(sh, share * w), opacity=k)
            self.body.set_stroke(width=0.0, opacity=0.0, background=True)
            self.glow.set_stroke(st.EDGE, width=0.0, opacity=0.0)
            self.glow.set_stroke(st.EDGE, width=0.0, opacity=0.0, background=True)
            for dot, end in zip(self.eyes.submobjects, (north, south), strict=True):
                dot.set_points(_circle_points(end, _len(sh, _EYE_RATIO * w)))
                dot.set_fill(st.EYE, opacity=0.0)
            return self
        (o_w, o_a), (m_w, m_a), (i_w, i_a) = _GLOW
        self.body.set_stroke(st.EDGE, width=_px(sh, w), opacity=k)
        self.body.set_stroke(st.EDGE, width=_px(sh, i_w * w), opacity=min(1.0, i_a * gain),
                             background=True)
        self.glow.set_stroke(st.EDGE, width=_px(sh, m_w * w), opacity=min(1.0, m_a * gain))
        self.glow.set_stroke(st.EDGE, width=_px(sh, o_w * w), opacity=min(1.0, o_a * gain),
                             background=True)
        for dot, end in zip(self.eyes.submobjects, (north, south), strict=True):
            dot.set_points(_circle_points(end, _len(sh, _EYE_RATIO * w)))
            dot.set_fill(st.EYE, opacity=k)
        return self


# ── the world ────────────────────────────────────────────────────────────────────────────


class _TheLine(m.Line):
    """The Line itself: styled on its own too, so that added alone (`self.add(world.line)`, the
    far wives of s14.012b and s14.013) a zoom or a cut keeps its 1.2 px; its look is kept."""

    def restroke(self, shot: Shot | None = None) -> Self:
        self.set_stroke(width=_shot(shot).sw(_LINE_PX))
        return self


class _CutSegment(m.Line):
    """The bright segment a plane figure cuts from the Line (an updating path, styled)."""

    @m.override_animation(m.Indicate)
    def _indicate(self, scale_factor: float = 1.0, color: Any = None, **options: Any
                  ) -> m.Animation:
        """`m.Indicate` on the cut (s14.077a, "his cut pulses once, the same length"): its
        core whitens toward `EYE` (or `color`) and its glow more than doubles, there and back,
        at the same length (`scale_factor` is not applied: the cut is the figure's). A tween
        over the cut's own updater, which keeps following the figure."""
        options.setdefault("rate_func", m.there_and_back)
        tint = _light_tint(color)

        def lit(c: m.Mobject) -> m.Mobject:
            if c.get_stroke_opacity() <= 0:  # no cut now: nothing to light
                return c
            st = _st()
            core, glow = getattr(c, "_widths", (c.stroke_width, c.stroke_width * 2))
            c.set_stroke(_mix(st.EDGE, tint, 0.7), width=core, opacity=1.0)
            c.set_stroke(st.EDGE, width=glow * 1.3, opacity=0.45, background=True)
            return c

        return m.Transform(self, keys=(None, lit), **options)

    def restroke(self, shot: Shot | None = None) -> Self:
        sh = _shot(shot)
        self._widths = (_px(sh, _CUT_PX[0]), _px(sh, _CUT_PX[1]))
        if self.get_stroke_opacity() > 0:
            st = _st()
            self.set_stroke(st.EDGE, width=self._widths[0])
            self.set_stroke(st.EDGE, width=self._widths[1], background=True)
        return self


class LineWorld(m.VGroup):
    """The world of Lineland: the Line and everyone on it (bible § 6.1, § 11.9).

    Family: [0] the Line, [1] the movers: the people (every full Linelander, `members`) and the
    far crowd (two leaves) beyond them. Motion animates the movers; the Line stays.

    Args:
        members: The Linelanders, in any order; None builds § 14's arrangement around the King:
            seven Men and a Woman to his north (the Men nearest him), eight Men and two Women
            to his south, then more Linelanders out to `EXTENT` from him, and the far crowd to
            the Line's ends. Given members without a King get one at `king_x`.
        king_x: The King's center when he is created here; None with given members makes a
            world without a King (`king` is None): s13.026's demonstration, the far views.

    Raises:
        ValueError: For the default arrangement without a King (`members=None, king_x=None`).
    """

    line: m.Line
    king: Linelander | None
    members: list[Linelander]
    restroke_live = True
    """Asks a zoom to restroke the world each frame, not by a tween: the world's updaters come
    and go, and a tween of the whole world while it moves runs over a copy of it each frame
    (about 28 ms a frame against 17 ms; both carry the motion exactly)."""
    shared = m.VGroup.shared | {"cutters", "riders", "counter", "moves", "_ride", "_drive",
                                "_driven", "_cuts", "_counter_fn", "_dance_counter",
                                "_rider_ids", "_rider_window", "_handed", "_scene_ref"}

    def __init__(self, members: Sequence[Linelander] | None = None, *,
                 king_x: float | None = 0.0) -> None:
        super().__init__()
        st = _st()
        rng = np.random.default_rng(SEED)
        if members is None and king_x is None:
            raise ValueError("the default arrangement is around the King: give king_x")
        self.line = _TheLine(_p(-LINE_HALF), _p(LINE_HALF), stroke_color=st.STONE)
        self.line.set_z_index(st.Z.INANIMATE)
        if members is None:
            self.king = Linelander("king", x=float(king_x))  # type: ignore[arg-type]
            people = [self.king, *_retinue(self.king, rng)]
            far = _far_crowd(people, rng)
        else:
            people = list(members)
            kings = [p for p in people if p.kind == "king"]
            if kings:
                self.king = kings[0]
            elif king_x is not None:
                self.king = Linelander("king", x=float(king_x))
                people.append(self.king)
            else:
                self.king = None
            far = None
        if self.king is not None:
            self.king_x = float(self.king.x)
        else:
            self.king_x = float(np.mean([p.x for p in people])) if people else 0.0
        self.members = sorted(people, key=lambda p: p.x)
        self.people = m.VGroup(*self.members)
        self.crowd_men = m.VMobject(stroke_color=st.EDGE, cap_style=m.CapStyleType.ROUND)
        self.crowd_women = m.PMobject()
        self._far_women = np.zeros((0, 3))
        self._far_men = 0
        if far is not None:
            segs, points = far
            self.crowd_men.set_points(_segment_points(segs))
            self._far_men = len(segs)
            self._far_women = points
            self.crowd_women.add_points(points, color=st.EDGE)
        else:
            self.crowd_men.set_points(_segment_points(np.zeros((0, 2))))
        for leaf in (self.crowd_men, self.crowd_women):
            leaf.set_z_index(st.Z.FIGURE)
        self.movers = m.VGroup(self.people, self.crowd_men, self.crowd_women)
        self.add(self.line, self.movers)
        self.counter: m.Mobject | None = None
        self.moves: list[tuple[float, float]] = []
        self.cutters: list[Figure] = []  # the figures `cut_by` registered: LineSight sees them
        self.riders: list[m.Mobject] = []
        self._cuts: dict[int, _CutSegment] = {}
        self._ride = _Ride()
        self._driven: dict[int, m.Mobject] = {}
        self._rider_ids: dict[str, m.Mobject] = {}
        # each rider's token -> [riding from, riding until] in scene time (from None: not yet)
        self._rider_window: dict[str, list[float | None]] = {}
        # the tweens' copies that took a ride over in this play, by the object's id (`_carried`)
        self._handed: dict[int, list[m.Mobject]] = {}
        self._scene_ref: Any = None  # a weak reference to the scene the motion runs in
        self._drive = self._make_drive()
        self._dance_counter: m.Mobject | None = None
        self._counter_fn: Callable[..., object] | None = None
        self.restroke()

    # ── structure ──────────────────────────────────────────────────────────────────────
    def neighbors(self, member: Linelander) -> tuple[list[Linelander], list[Linelander]]:
        """Who lies north and south of a member, nearest first.

        Args:
            member: One of `members`.

        Returns:
            The members to the north (screen-left) and to the south, each nearest first.

        Raises:
            ValueError: If `member` is not one of `members`.
        """
        if not any(member is p for p in self.members):
            raise ValueError("not a member of this LineWorld")
        x = member.x
        north = sorted((p for p in self.members if p is not member and p.x < x),
                       key=lambda p: x - p.x)
        south = sorted((p for p in self.members if p is not member and p.x > x),
                       key=lambda p: p.x - x)
        return north, south

    def nearest(self, member: Linelander) -> tuple[tuple[Linelander | None, float],
                                                   tuple[Linelander | None, float]]:
        """The nearest Linelander each way and the gap to it, end to end (for `LineSight`).

        Args:
            member: One of `members`.

        Returns:
            ((north neighbor or None, gap), (south neighbor or None, gap)); the gap is
            infinite where nobody is.
        """
        north, south = self.neighbors(member)
        lo, hi = member.extent()
        n = (north[0], lo - north[0].extent()[1]) if north else (None, float("inf"))
        s = (south[0], south[0].extent()[0] - hi) if south else (None, float("inf"))
        return n, s

    def view(self, member: Linelander) -> tuple[float, float]:
        """What a Linelander sees, north and south: one point each way, of brightness
        `tanh(exp((0.5 − d) / 2))` for the nearest thing at distance d (bible § 4.5). A Man,
        a Woman, and a child look identical.

        Args:
            member: One of `members`.

        Returns:
            The brightness (0 to 1) of the north and the south pip.
        """
        (_, dn), (_, ds) = self.nearest(member)

        def bright(d: float) -> float:
            return 0.0 if not np.isfinite(d) else float(np.tanh(np.exp((0.5 - d) / 2)))

        return bright(dn), bright(ds)

    def _center(self) -> float:
        return float(self.king.x) if self.king is not None else self.king_x

    def _span(self, span: tuple[float, float] | None) -> tuple[float, float]:
        if span is not None:
            lo, hi = float(span[0]), float(span[1])
            return (min(lo, hi), max(lo, hi))
        half = _st().shot().width * 0.55
        c = self._center()
        return (c - half, c + half)

    def _in_span(self, span: tuple[float, float] | None) -> list[Linelander]:
        lo, hi = self._span(span)
        return [p for p in self.members if hi >= p.x >= lo]

    # ── motion as a tween (one line) ───────────────────────────────────────────────────
    def to_and_fro(self, duration: float, *, amplitude: float = 0.6) -> m.Animation:
        """Everyone moves "to and fro in one and the same Straight Line" at one velocity
        (§ 13): the whole row slides north by `amplitude`, stops, slides back, stops, slides
        south, stops, slides back, and so on, at `SPEED`, ending where it began. The pauses
        (at least 0.45 s) fill `duration`. The slides' times are kept in `moves` (seconds from
        the animation's start), for the chirps, which sound only while the row moves. A pure
        tween, for a motion inside one line; `start_motion` runs through lines.

        Args:
            duration: The animation's length in seconds.
            amplitude: How far each slide goes, in u.

        Returns:
            The animation.
        """
        duration = max(float(duration), 0.2)
        travel = amplitude / SPEED * 1.15  # eased ends cost a little time
        pause = 0.45
        n = 2
        while (n + 2) * travel + (n + 1) * pause <= duration:
            n += 2
        if n * travel + (n - 1) * pause > duration:  # too short: compress the slides
            travel = max((duration - (n - 1) * pause) / n, 0.05)
            pause = (duration - n * travel) / max(n - 1, 1)
        else:
            pause = (duration - n * travel) / (n - 1)
        targets = [(-1.0, 0.0, 1.0, 0.0)[i % 4] for i in range(n)]
        keys: list[tuple[float, float, float, float]] = []  # start, end, from, to
        t, x = 0.0, 0.0
        for target in targets:
            keys.append((t, t + travel, x, target))
            t += travel + pause
            x = target
        self.moves = [(a, b) for a, b, _, _ in keys]

        def displacement(alpha: float) -> float:
            now = alpha * duration
            pos = 0.0
            for a, b, x0, x1 in keys:
                if now >= b:
                    pos = x1
                elif now > a:
                    pos = x0 + (x1 - x0) * m.smooth((now - a) / (b - a))
                    break
                else:
                    break
            return pos

        return self.movers.animate(rate_func=displacement, run_time=duration).shift(
            np.array([amplitude, 0.0, 0.0]))

    def dance(self, *, count: int = 101, rate: float = 4.0, freeze: float = 4.0,
              freeze_at: int = 51, amplitude: float = 0.25, counter: bool = True
              ) -> m.Animation:
        """The weekly Marriage Chorus (§ 13) as one play: everyone oscillates ±`amplitude` u at
        `rate` pulsations a second for a count of `count`; at the `freeze_at`-th pulsation all
        pause "in full career" for `freeze` seconds and sing, then dance on to the end. The
        defaults follow the `chorus` cue (docs/sound.md: pulses 1 to 50 a quarter second
        apart, the chord at 12.5 s held to 16.5 s, the 101st pulse at 28.75 s). The scripts
        run the Chorus under four lines with `start_dance`; this tween stays for a dance inside
        one play.

        With `counter`, the pulse count shows on `self.counter` (an `Integer`, made on first
        use above the King; move it or put it in the screen layer before playing), and the
        animation is a procedure (computed frame by frame); without, a pure tween.

        Args:
            count: The number of pulsations.
            rate: Pulsations a second.
            freeze: How long the pause lasts, in seconds.
            freeze_at: The pulsation at which everyone pauses; none if beyond `count`.
            amplitude: Half the oscillation's travel, in u.
            counter: Whether to count the pulsations on `self.counter`.

        Returns:
            The animation, lasting `dance_length(...)` seconds.
        """
        period = 1.0 / rate
        frozen = freeze_at <= count
        t_f = (freeze_at - 1) * period if frozen else count * period
        hold = freeze if frozen else 0.0
        total = self.dance_length(count=count, rate=rate, freeze=freeze, freeze_at=freeze_at)

        def phase(now: float) -> float | None:
            """The oscillation phase in periods at time `now`, None while frozen."""
            if now < t_f:
                return now / period
            if now < t_f + hold:
                return None
            return (now - t_f - hold) / period

        def displacement(alpha: float) -> float:
            if alpha >= 1.0:
                return 0.0
            ph = phase(alpha * total)
            return 0.0 if ph is None else float(np.sin(2 * np.pi * ph))

        def pulse(now: float) -> int:
            if now < t_f:
                return min(int(now / period) + 1, count)
            if frozen and now < t_f + hold:
                return freeze_at
            return min(freeze_at + 1 + int((now - t_f - hold) / period), count)

        sway = self.movers.animate(rate_func=displacement, run_time=total).shift(
            np.array([amplitude, 0.0, 0.0]))
        if not counter:
            return sway
        board = self.dance_counter()

        def count_to(mob: m.Mobject, alpha: float) -> None:
            mob.set_value(pulse(alpha * total))

        tally = m.UpdateFromAlphaFunc(board, count_to, rate_func=m.linear, run_time=total)
        return m.AnimationGroup(sway, tally)

    @staticmethod
    def dance_length(*, count: int = 101, rate: float = 4.0, freeze: float = 4.0,
                     freeze_at: int = 51) -> float:
        """How long `dance` lasts with these settings, in seconds (29.0 by default)."""
        period = 1.0 / rate
        if freeze_at <= count:  # the frozen pulsation starts no swing of its own
            return (freeze_at - 1) * period + freeze + (count - freeze_at) * period
        return count * period

    def dance_counter(self) -> m.Mobject:
        """The Marriage Chorus's pulse counter (bible § 7.2 readout: 42, roman, `EDGE`), made
        on first use above the King; the scene places it."""
        if self.counter is None:
            st = _st()
            at = np.array([self.king_x, 1.25, 0.0])
            try:
                from flatland import diagram

                board = diagram.counter(1, at)
            except (ImportError, AttributeError, SyntaxError):
                board = m.Integer(1, font_size=st.shot().fs(42), color=st.EDGE).move_to(at)
            board.set_z_index(st.Z.OVER)
            self.counter = board
        return self.counter

    # ── motion through lines (an updater on scene time) ────────────────────────────────
    def _make_drive(self) -> Callable[[m.Mobject, float], None]:
        ride, driven, riders = self._ride, self._driven, self._rider_ids

        @flow
        def drive(mob: m.Mobject, dt: float) -> None:
            now = float(clock.now)
            token = getattr(mob, "_lineland_rider", None)
            orig = riders.get(token) if token is not None else None
            if orig is not None and orig is not mob:
                _ride_copy(mob, orig, self, now, float(dt))
            else:
                a, b = now - float(dt), now
                if driven.get(id(mob)) is mob:  # the object itself, not a tween's copy
                    held, covered = self._carried(mob, a)
                    a = b if held else max(a, covered)
                if orig is mob:  # a rider rides only within its window
                    a, b = self._riding(mob, a, b)
                d = ride.offset(b) - ride.offset(a) if b > a else 0.0
                if d:
                    mob.shift(np.array([d, 0.0, 0.0]))
            if now >= ride.static_from() and driven.get(id(mob)) is mob:
                mob.remove_updater(drive)
                driven.pop(id(mob), None)

        return drive

    def _carried(self, mob: m.Mobject, since: float) -> tuple[bool, float]:
        """(whether a tween still under way carries `mob`'s ride on its copy, so that `mob`'s
        own drive must not move it as well; the scene time up to which a copy has carried it).
        The ride is handed on to such a copy first if need be.

        ManimGX runs an object's updaters on the copy its first tween made; a second tween
        begun while the first held it copies it suspended, so that copy stands still (the two
        are shown composed, the ride counted once). When the first ends before the second,
        `mob`'s own drive runs again (its updating resumed) while the second still shows
        its copy: that copy then takes the ride over from `since`, when the first let go, and
        `mob` itself keeps still until the second ends, then rides on from where it was."""
        ref = self._scene_ref
        scene = ref() if ref is not None else None
        comp = getattr(scene, "compositor", None)
        leaves = getattr(comp, "leaves", None)
        if not leaves:
            if self._handed:
                self._handed.pop(id(mob), None)
            return False, -math.inf
        first = mob.family_members_with_points()
        entry = leaves.get(id(first[0])) if first else None
        if entry is None:
            return False, -math.inf
        fn = self._drive
        handed = self._handed.get(id(mob), ())
        covered = max((float(t._since.get(fn, -math.inf)) for t in handed), default=-math.inf)
        finished = comp.finished
        twins: list[m.Mobject] = []
        for part in getattr(entry, "parts", ()):
            tween = part.tween
            model = getattr(tween, "_model", None)
            if model is None or id(tween) in finished:
                continue
            fam = tween.mobject.get_family()
            index = next((k for k, x in enumerate(fam) if x is mob), None)
            if index is None:
                continue
            twin = model.get_family()[index]
            if type(twin) is type(mob):  # (the copy's family as the object's)
                twins.append(twin)
        if not twins:
            return False, covered
        if all(t.updating_suspended for t in twins):
            twin = twins[0]
            twin.resume_updating()
            for x in twin.get_family():
                if any(u is fn for u in x.updaters):
                    x._since[fn] = since
            self._handed.setdefault(id(mob), []).append(twin)
        return True, covered

    def _riding(self, rider: m.Mobject, a: float, b: float) -> tuple[float, float]:
        """The part of the time span [a, b] in which `rider` rides (its window opens when its
        `start_motion` or `add_rider` acts and closes at `drop_rider`); an empty span (b ≤ a)
        if none."""
        token = getattr(rider, "_lineland_rider", None)
        window = self._rider_window.get(token) if token is not None else None
        if window is None:
            return a, b
        start, until = window
        if start is None:
            return b, b
        a = max(a, start)
        if until is not None:
            b = min(b, until)
        return a, b

    def _enlist(self, mob: m.Mobject) -> None:
        """Make `mob` a rider to be: driven at once (the drive moves it only once its window
        opens), so that a tween that takes it before its instant acts, in the same play, runs
        the ride on its copy (ManimGX suspends an object's own updaters under a tween)."""
        self._attach(mob, rider=True)
        token = mob._lineland_rider  # type: ignore[attr-defined]
        window = self._rider_window.get(token)
        riding = any(mob is q for q in self.riders)
        if window is None or not riding or window[1] is not None:
            self._rider_window[token] = [None, None]

    def _open_window(self, mob: m.Mobject, now: float) -> None:
        token = getattr(mob, "_lineland_rider", None)
        if token is None:
            self._attach(mob, rider=True)
            token = mob._lineland_rider  # type: ignore[attr-defined]
        window = self._rider_window.get(token)
        if window is None or window[0] is None or window[1] is not None:
            self._rider_window[token] = [now, None]
            if now < float(clock.now):
                self._rewind(mob, now)

    def _rewind(self, mob: m.Mobject, t: float) -> None:
        """Let `mob`'s drive, and its tweens' copies' not yet run, count from `t`, when its
        window opened: a tween begun before the window in the same instant brought it to now
        without the ride (an instant begun at its play's first frame opened at the play's
        start)."""
        fn = self._drive
        targets = [mob]
        ref = self._scene_ref
        scene = ref() if ref is not None else None
        comp = getattr(scene, "compositor", None)
        leaves = getattr(comp, "leaves", None) or {}
        first = mob.family_members_with_points()
        entry = leaves.get(id(first[0])) if first else None
        for part in getattr(entry, "parts", ()) if entry is not None else ():
            model = getattr(part.tween, "_model", None)
            if model is None or id(part.tween) in comp.finished:
                continue
            fam = part.tween.mobject.get_family()
            index = next((k for k, x in enumerate(fam) if x is mob), None)
            if index is not None:
                targets.append(model.get_family()[index])
        for target in targets:
            if "_lineland_ride_state" in target.__dict__:
                continue  # a copy already riding counts from its own start, clipped
            for x in target.get_family():
                if any(u is fn for u in x.updaters):
                    s = x._since.get(fn)
                    if s is not None and float(s) > t:
                        x._since[fn] = t

    def _remember_scene(self, inst: _Instant) -> None:
        scene = getattr(inst, "_scene", None)
        if scene is not None:
            import weakref

            try:
                self._scene_ref = weakref.ref(scene)
            except TypeError:
                self._scene_ref = None

    def _movers_list(self) -> list[m.Mobject]:
        return [*self.members, self.crowd_men, self.crowd_women]

    def _attach(self, mob: m.Mobject, *, rider: bool | None = None) -> None:
        fn = self._drive
        if not any(u is fn for u in mob.updaters):
            mob.add_updater(fn)
        self._driven[id(mob)] = mob
        if rider is None:
            rider = any(mob is r for r in self.riders)
        if rider:  # a rider: its copies under a tween are known by its token
            token = getattr(mob, "_lineland_rider", None)
            if token is None or self._rider_ids.get(token) is not mob:
                token = f"lineland-rider-{id(self)}-{id(mob)}"
                mob._lineland_rider = token  # type: ignore[attr-defined]
                self._rider_ids[token] = mob

    def _attach_all(self) -> None:
        for mob in [*self._movers_list(), *self.riders]:
            self._attach(mob)

    def _settle(self, mob: m.Mobject) -> None:
        """Bring a driven object to now (what the last frame left out) and stop driving it."""
        fn = self._drive
        if any(u is fn for u in mob.updaters):
            now = float(clock.now)
            since = getattr(mob, "_since", {}).get(fn)
            if since is not None and not mob.updating_suspended:
                a, b = float(since), now
                if getattr(mob, "_lineland_rider", None) is not None:
                    a, b = self._riding(mob, a, b)
                d = self._ride.offset(b) - self._ride.offset(a) if b > a else 0.0
                if d:
                    mob.shift(np.array([d, 0.0, 0.0]))
            mob.remove_updater(fn)
        self._driven.pop(id(mob), None)

    def _settle_all_if_static(self) -> None:
        if float(clock.now) >= self._ride.static_from():
            for mob in list(self._driven.values()):
                self._settle(mob)

    def offset(self, t: float | None = None) -> float:
        """The row's displacement from its rest place (u, South positive) at scene time `t`
        (None: now), from the motion and the Chorus as scheduled so far. The row passes its
        rest place heading North every `4 · amplitude / speed / 0.95` seconds after a start
        from rest (3.16 s at the defaults)."""
        return self._ride.offset(float(clock.now) if t is None else float(t))

    @property
    def moving(self) -> bool:
        """Whether the to-and-fro is running (between `start_motion` and `halt`)."""
        return self._ride.moving(float(clock.now))

    @property
    def dancing(self) -> bool:
        """Whether a Chorus is scheduled and not yet over."""
        r = self._ride
        return r.d_t0 is not None and float(clock.now) < r.static_from()

    def start_motion(self, *, speed: float = SPEED, amplitude: float = 0.6,
                     riders: Iterable[m.Mobject] = (), first: str = "north",
                     home_at: float | None = None) -> m.Animation:
        """The to-and-fro through lines and pauses (script/s13.md LR 7c), as an instant
        animation for a cue: when it begins, every member and the far crowd move together in a
        triangle wave of `amplitude` at `speed` (from where the row stands, heading `first`),
        and each rider by the same displacement, until `halt`. *Updater* (frame by frame while
        it runs); restarting while moving changes speed or amplitude without a jump. Everyone is
        driven from when the call is made (still until the instant acts), so the instant may
        come before or after a zoom or a rider's own tween in the same group; play the
        animation once made (until it acts, the world's updaters stay on).

        Args:
            speed: u/s (`SPEED`; 3.2 for § 13's time-lapse).
            amplitude: Half the swing, in u.
            riders: Mobjects that move with the row (the Square, s13.009; an arc, s13.030).
            first: "north" or "south", the first way the row goes.
            home_at: A scene time at which the row is to pass its rest place heading North
                (s13.011a: the King at x = 0 on "intercept her motion", from `self.predict`):
                the speed is changed as little as it takes, by a whole number of swings.

        Returns:
            The instant animation.

        Raises:
            ValueError: For an unknown `first`.
        """
        if first not in ("north", "south"):
            raise ValueError(f"first must be 'north' or 'south', not {first!r}")
        extra = list(riders)
        ride = self._ride
        # driven from now, still: a tween that takes a member or rider before this instant acts
        # (a zoom's restroke, a walk listed first in the same group) then carries the ride
        ride.pending += 1
        for r in extra:
            self._enlist(r)
        self._attach_all()

        def act(inst: _Instant) -> None:
            ride.pending = max(0, ride.pending - 1)
            self._remember_scene(inst)
            now = _opened(inst)
            for r in extra:
                if not any(r is q for q in self.riders):
                    self.riders.append(r)
                self._open_window(r, now)
            v = float(speed)
            if home_at is not None and float(home_at) > now:
                v = _speed_for(ride.motion(now), float(amplitude), v, first, float(home_at) - now)
            ride.start(now, v, float(amplitude), first)
            self._attach_all()

        return _Instant(act)

    def halt(self) -> m.Animation:
        """Stop the to-and-fro where it is, everyone at once ("they ceased from motion"): an
        instant animation for a cue. Riders stay riders (they move again with the row)."""

        def act(inst: _Instant) -> None:
            self._ride.halt(_opened(inst))
            self._settle_all_if_static()

        return _Instant(act)

    def add_rider(self, mob: m.Mobject) -> m.Animation:
        """An instant animation: from when it begins, `mob` moves with the row (s13.030's
        bond arc). It is driven from when the call is made, still until then, so it may come
        before or after a tween of `mob` in the same group (`Create(bond_arc)`)."""
        ride = self._ride
        ride.pending += 1
        self._enlist(mob)

        def act(inst: _Instant) -> None:
            ride.pending = max(0, ride.pending - 1)
            self._remember_scene(inst)
            if not any(mob is q for q in self.riders):
                self.riders.append(mob)
            self._open_window(mob, _opened(inst))
            if float(clock.now) < ride.static_from():
                self._attach(mob, rider=True)
            else:
                self._settle_all_if_static()

        return _Instant(act)

    def drop_rider(self, mob: m.Mobject) -> m.Animation:
        """An instant animation: from when it begins, `mob` no longer moves with the row (it
        stays where the row brought it; a tween of it under way stops riding too)."""

        def act(inst: _Instant) -> None:
            now = _opened(inst)
            token = getattr(mob, "_lineland_rider", None)
            window = self._rider_window.get(token) if token is not None else None
            if window is not None:  # closed now (empty if it never rode)
                if window[0] is None:
                    window[0] = now
                if window[1] is None:
                    window[1] = now
            self.riders[:] = [q for q in self.riders if q is not mob]
            self._settle(mob)
            self._settle_all_if_static()

        return _Instant(act)

    def open_gap(self, next_to: Linelander, side: str, width: float, *,
                 run_time: float = 2.0) -> m.Animation:
        """Everything beyond `next_to` on `side`, the far crowd included, glides away by
        `width` (s13.011a: the members north of the Square's vertex, who heard nothing, glide
        on 1.6 u). A pure tween; with `run_time=0` it applies at once, when called (to rebuild
        the conversation state), and returns an animation that does nothing.

        Args:
            next_to: The member the gap opens beside (the King).
            side: "north" or "south".
            width: How far they move, in u (1.6 at 0.8 u/s is the 2.0 s default).
            run_time: Seconds.

        Returns:
            The animation.

        Raises:
            ValueError: For an unknown side.
        """
        if side not in ("north", "south"):
            raise ValueError(f"side must be 'north' or 'south', not {side!r}")
        x0 = next_to.x
        sign = -1.0 if side == "north" else 1.0
        dx = sign * float(width)
        chosen = [p for p in self.members
                  if p is not next_to and (p.x < x0 if sign < 0 else p.x > x0)]

        def shift_side(c: m.Mobject) -> m.Mobject:
            pts = np.array(c.points, dtype=float)
            if len(pts):
                sel = pts[:, 0] < x0 if sign < 0 else pts[:, 0] > x0
                pts[sel, 0] += dx
                c.points = pts
            return c

        if run_time <= 0:
            for p in chosen:
                p.shift(np.array([dx, 0.0, 0.0]))
            shift_side(self.crowd_men)
            shift_side(self.crowd_women)
            return _Instant(lambda _: None)
        anims: list[m.Animation] = [
            p.animate(run_time=run_time, rate_func=_ramp).shift(np.array([dx, 0.0, 0.0]))
            for p in chosen]
        anims += [leaf.animate(run_time=run_time, rate_func=_ramp)(shift_side)
                  for leaf in (self.crowd_men, self.crowd_women)]
        return m.AnimationGroup(*anims)

    # ── the Marriage Chorus through lines ──────────────────────────────────────────────
    def start_dance(self, t0: float, *, amplitude: float = 0.25,
                    counter: m.Mobject | None = None) -> None:
        """The Marriage Chorus on the `chorus` cue's clock (script/s13.md LR 7e): from scene
        time `t0` (pulse 1; `self.predict("s13.056", "sends forth") − 12.5`), everyone shifts
        by `amplitude · chorus_offset(t − t0)`, through every line and pause, and `counter`
        shows `chorus_pulse(t − t0)`. *Updater*; called between plays (it plays nothing), it
        ends by itself after the 101st swing (29.0 s).

        Args:
            t0: The scene time of the first pulsation (may be in the future).
            amplitude: Half the swing, in u.
            counter: An `Integer` to count on (`dg.counter(0, ...)` in the screen layer), or
                None.
        """
        r = self._ride
        r.d_t0, r.d_amp, r.d_stop = float(t0), float(amplitude), math.inf
        self._attach_all()
        self._set_counter(counter, float(t0))

    def stop_dance(self) -> None:
        """End the Chorus now, between plays: a swing in progress eases to rest in 0.25 s; the
        counter keeps its number."""
        r = self._ride
        now = float(clock.now)
        if r.d_t0 is not None and r.d_stop == math.inf and now < r.d_t0 + CHORUS_LENGTH:
            r.d_stop = now
        self._set_counter(None, 0.0)
        self._settle_all_if_static()

    def _set_counter(self, counter: m.Mobject | None, t0: float) -> None:
        old, fn = self._dance_counter, self._counter_fn
        if old is not None and fn is not None:
            old.remove_updater(fn)
        self._dance_counter, self._counter_fn = None, None
        if counter is None:
            return
        state: dict[str, int | None] = {"v": None}

        def count(mob: m.Mobject) -> None:
            now = float(clock.now)
            v = chorus_pulse(now - t0)
            if v != state["v"]:
                state["v"] = v
                mob.set_value(v)  # type: ignore[attr-defined]
            if now >= t0 + CHORUS_LENGTH and self._dance_counter is mob:
                mob.remove_updater(count)

        counter.add_updater(count)
        self._dance_counter, self._counter_fn = counter, count

    def strain(self, *, run_time: float = 4.0, span: tuple[float, float] | None = None,
               reach: float = 2.4) -> m.Animation:
        """The 51st pulsation (s13.056): every member in `span` sends both voices at once, and
        the Line's stroke rises to `EDGE` at 0.9 with a faint glow, holds through the chord, and
        falls back (0.3 s up, 0.5 s down, as the chord's attack and release). A pure tween;
        the dashes start where the members are when it begins.

        Args:
            run_time: Seconds (the chord's 4.0).
            span: The x range of the members that sing; None: the frame the scene shows when
                it begins (outside a scene, the current shot's width about the King).
            reach: How far the dashes run, in u.

        Returns:
            The animation.
        """
        st = _st()
        sh = st.shot()
        glow_w = _px(sh, 7.0)
        run_time = max(float(run_time), 0.1)

        def bright(c: m.Mobject) -> m.Mobject:
            c.set_stroke(st.EDGE, opacity=0.9)
            c.set_stroke(st.EDGE, width=glow_w, opacity=0.14, background=True)
            return c

        rise = min(0.3, run_time / 4) / run_time
        fall = min(0.5, run_time / 4) / run_time

        def rate(t: float) -> float:
            if t <= rise:
                return m.smooth(t / rise) / 3
            if t >= 1 - fall:
                return 2 / 3 + m.smooth((t - (1 - fall)) / fall) / 3
            return 1 / 3 + (t - rise) / (1 - rise - fall) / 3

        line_glow = _LookTween(self.line, (None, bright, bright, None), run_time=run_time,
                               rate_func=rate)
        return m.AnimationGroup(line_glow, _Burst(self, span, reach))

    def twitter(self, duration: float, *, rate: float = 14.0, seed: int = 0,
                span: tuple[float, float] | None = None) -> m.Animation:
        """The whole Line twitters (s14.032, s14.033, s14.041): tiny sparks flash on random
        Linelanders in `span` (the far crowd too), `rate` a second, each 0.15 s, an `EYE` core
        in a two-step `EDGE` halo that keeps its size in units (so a zoom out turns them to
        dust). A *procedure* (frame by frame; it holds its line until it ends): give it the
        line's remaining speech as `duration`. Three leaves however many sparks.

        Args:
            duration: Seconds.
            rate: Sparks a second across the span (or the frame).
            seed: The random seed.
            span: The x range; None: the frame the scene shows, each spark on someone in
                frame as it is born, so the sparks follow a zoom (s14.033); outside a scene, the
                current shot's width about the King.

        Returns:
            The animation.
        """
        st = _st()
        sh = st.shot()
        rng = np.random.default_rng(seed)
        life = 0.15
        # two halo discs and a core, one hidden point each, so the scene takes them in (it
        # brings in what has points)
        hidden = np.array([[self._center(), LINE_Y, 0.0]])
        layers: list[tuple[m.PMobject, np.ndarray, float]] = []
        for (px, alpha), color in zip(_SPARK, (st.EDGE, st.EDGE, st.EYE), strict=True):
            pm = m.PMobject()
            pm.add_points(hidden, rgbas=np.array([[1.0, 1.0, 1.0, 0.0]]))
            pm.set_stroke(width=_len(sh, px) * 100)
            layers.append((pm, _rgba(color, 1.0), alpha))
        group = m.VGroup()
        group.add(*(pm for pm, _, _ in layers))
        group.set_z_index(st.Z.OVER)
        plan: dict[str, Any] = {}

        def prepare() -> None:
            """At the first frame: the sources (in `span`, or about the frame the scene shows,
            wide enough for a ×4 zoom out) and the sparks' times."""
            total = float(anim.run_time)
            fx = _frame_x(anim._scene) if span is None else None
            if fx is not None:
                w = fx[1] - fx[0]
                found = self._sources((fx[0] - 1.5 * w, fx[1] + 1.5 * w))
            else:
                found = self._sources(span)
            xs = np.array([sum(f()[:2]) / 2 for f in found]) if found else np.zeros(0)
            order = np.argsort(xs, kind="stable")
            plan["src"] = [found[i] for i in order]
            plan["xs"] = xs[order]
            plan["follow"] = fx is not None
            plan["o_ref"] = self.offset()
            plan["chosen"] = {}
            n = int(rng.poisson(max(rate, 0.0) * max(total - life, 0.0))) if found else 0
            plan["t"] = np.sort(rng.uniform(0.0, max(total - life, 1e-6), n))
            plan["who"] = rng.uniform(0.0, 1.0, n)
            plan["u"] = rng.uniform(0.1, 0.9, n)

        def source(k: int) -> Callable[[], tuple[float, float, float]] | None:
            """Spark k's Linelander, chosen as it is born: among those in frame then."""
            chosen = plan["chosen"]
            if k in chosen:
                return chosen[k]
            src, xs = plan["src"], plan["xs"]
            lo, hi = 0, len(src)
            if plan["follow"]:
                fx = _frame_x(anim._scene)
                if fx is not None:
                    xs = xs + (self.offset() - plan["o_ref"])
                    lo = int(np.searchsorted(xs, fx[0], side="left"))
                    hi = int(np.searchsorted(xs, fx[1], side="right"))
            pick = src[lo + min(int(plan["who"][k] * (hi - lo)), hi - lo - 1)] if hi > lo else None
            chosen[k] = pick
            return pick

        def update(mob: m.Mobject, alpha: float) -> None:
            if "t" not in plan:
                prepare()
            tau = alpha * float(anim.run_time)
            t = plan["t"]
            act = [int(k) for k in np.nonzero((t <= tau) & (tau < t + life))[0]
                   if source(int(k)) is not None]
            if len(act) == 0:
                for pm, _, _ in layers:
                    pm.points = hidden.copy()
                    pm.paint = pm.paint.but(fill=np.array([[1.0, 1.0, 1.0, 0.0]]))
                return
            pts = np.zeros((len(act), 3))
            for i, k in enumerate(act):
                lo, hi, y = source(k)()  # type: ignore[misc]
                pts[i] = (lo + (hi - lo) * plan["u"][k], y, 0.0)
            env = np.sin(np.pi * np.clip((tau - t[act]) / life, 0.0, 1.0)) ** 0.6
            for pm, rgba, alpha_max in layers:
                rows = np.tile(rgba, (len(act), 1))
                rows[:, 3] = alpha_max * env
                pm.points = pts.copy()
                pm.paint = pm.paint.but(fill=rows)

        anim = m.UpdateFromAlphaFunc(group, update, run_time=max(float(duration), 1 / 30),
                                     rate_func=m.linear, introducer=True, remover=True)
        return anim

    def war_cry(self, duration: float, *, start_rate: float = 6.0, end_rate: float = 40.0,
                seed: int = 0, span: tuple[float, float] | None = None, reach: float = 0.8,
                speed: float = VOICE_SPEED) -> m.Animation:
        """The war-cry (s14.099, s14.100): voice dashes spawned from random members in `span`
        at a rate rising from `start_rate` to `end_rate` a second over `duration`, each running
        `reach` from a mouth and fading. A *procedure* (frame by frame; it holds its line until
        it ends): give it the line's remaining speech. Two leaves however many dashes.

        Args:
            duration: Seconds over which the rate rises (and the war-cry lasts).
            start_rate: Dashes a second at the start.
            end_rate: Dashes a second at the end.
            seed: The random seed.
            span: The x range; None: the frame the scene shows when it begins (outside a
                scene, the current shot's width about the King).
            reach: How far each dash runs, in u.
            speed: The dashes' speed, u/s.

        Returns:
            The animation.
        """
        st = _st()
        sh = st.shot()
        rng = np.random.default_rng(seed)
        duration = max(float(duration), 1 / 30)
        life = max(reach / max(speed, 1e-6), 1 / 30)
        length = _DASH[0] * sh.width / st.LINE
        s0, s1 = max(start_rate, 0.0), max(end_rate, 0.0)
        total = (s0 + s1) / 2 * duration
        n = int(rng.poisson(total)) if self.members else 0
        q = np.sort(rng.uniform(0.0, 1.0, n)) * total
        a2 = (s1 - s0) / (2 * duration)
        if abs(a2) < 1e-12:
            spawn = q / max(s0, 1e-9)
        else:  # invert s0·t + a2·t² = q
            spawn = (-s0 + np.sqrt(s0 * s0 + 4 * a2 * q)) / (2 * a2)
        who = rng.uniform(0.0, 1.0, n)
        signs = rng.choice([-1.0, 1.0], n)
        chosen: dict[str, list[Linelander]] = {}

        def members_now() -> list[Linelander]:
            """Who cries: the members in `span`, or in the frame as the war-cry begins."""
            if "m" not in chosen:
                fx = _frame_x(anim._scene) if span is None else None
                pick = self._in_span(fx) if fx is not None else self._in_span(span)
                chosen["m"] = pick or list(self.members)
            return chosen["m"]
        young, old = m.VMobject(), m.VMobject()
        _, w, g, g_alpha = _DASH
        for leaf, k in ((young, 1.0), (old, 0.45)):
            leaf.set_stroke(st.EYE, width=_px(sh, w), opacity=k)
            leaf.set_stroke(st.EDGE, width=_px(sh, g), opacity=g_alpha * k, background=True)
            leaf.cap_style = m.CapStyleType.ROUND
            leaf.set_points(_polyline_points([]))
        group = m.VGroup()
        group.add(young, old)
        group.set_z_index(st.Z.OVER)

        def update(mob: m.Mobject, alpha: float) -> None:
            tau = alpha * float(anim.run_time)
            members = members_now()
            act = np.nonzero((spawn <= tau) & (tau < spawn + life))[0] if members else []
            lines: dict[int, list[list[np.ndarray]]] = {0: [], 1: []}
            for k in act:
                p = members[min(int(who[k] * len(members)), len(members) - 1)]
                north, south = p.ends()
                sgn = float(signs[k])
                start = north if (sgn < 0 or p.is_point) else south
                age = (tau - spawn[k]) / life
                x = start[0] + sgn * reach * age
                lines[0 if age < 0.5 else 1].append(
                    [_p(x, start[1]), _p(x + sgn * length, start[1])])
            for leaf, key, k in ((young, 0, 1.0), (old, 1, 0.45)):
                leaf.set_points(_polyline_points(lines[key]))
                on = 1.0 if lines[key] else 0.0
                leaf.set_stroke(opacity=k * on)
                leaf.set_stroke(opacity=g_alpha * k * on, background=True)

        anim = m.UpdateFromAlphaFunc(group, update, run_time=duration, rate_func=m.linear,
                                     introducer=True, remover=True)
        return anim

    def _sources(self, span: tuple[float, float] | None
                 ) -> list[Callable[[], tuple[float, float, float]]]:
        """Functions giving each Linelander's x range and height now: the full members in
        `span`, then the far crowd's Men and Women there."""
        lo, hi = self._span(span)
        out: list[Callable[[], tuple[float, float, float]]] = []
        for p in self.members:
            if hi >= p.x >= lo:
                out.append(lambda p=p: (*p.extent(), p.y))
        if self._far_men:
            pts = self.crowd_men.points
            for i in range(len(pts) // 4):
                xm = (pts[4 * i, 0] + pts[4 * i + 3, 0]) / 2
                if hi >= xm >= lo:
                    out.append(lambda i=i: (float(self.crowd_men.points[4 * i, 0]),
                                            float(self.crowd_men.points[4 * i + 3, 0]),
                                            float(self.crowd_men.points[4 * i, 1])))
        if len(self._far_women):
            pts = self.crowd_women.points
            for j in range(len(pts)):
                if hi >= pts[j, 0] >= lo:
                    out.append(lambda j=j: (float(self.crowd_women.points[j, 0]),
                                            float(self.crowd_women.points[j, 0]),
                                            float(self.crowd_women.points[j, 1])))
        return out

    # ── the census and the callouts ────────────────────────────────────────────────────
    def census_tags(self, members: Sequence[Linelander] | None = None) -> CensusTags:
        """The King's census, "local, corporal" (s14.031): over each member a `STONE` tick
        0.08 u above the Line at its center and an `EDGE` bar 0.05 u above that, as long as the
        member (a point: a dot). `outward(king)` gives them nearest first, for a wave.

        Args:
            members: The members tagged; None: every member but the King.

        Returns:
            The tags (static, styled).
        """
        chosen = list(members) if members is not None else [
            p for p in self.members if p is not self.king]
        return CensusTags(chosen)

    def callouts(self, around: Linelander, *, count: int = 20, run_time: float = 6.0
                 ) -> tuple[Callouts, m.Animation]:
        """The Square's enumeration from outside (s14.081): for the `count` nearest members on
        each side of `around`, order numbers (1, 2, 3, … each side; 30, `EDGE`, alternately
        0.25 u above and below the Line), `STONE` end ticks at each member's ends (its size),
        and a thin line across each gap (the interval). Typeset once, at construction.

        Args:
            around: The member counted from (the King).
            count: How many on each side.
            run_time: Seconds for the writing, outward at a steady pace.

        Returns:
            (the callouts, the animation that writes them).
        """
        north, south = self.neighbors(around)
        callouts = Callouts(around, north[:count], south[:count])
        return callouts, callouts.write(run_time=run_time)

    # ── the exit ───────────────────────────────────────────────────────────────────────
    def _make_cut(self, figure: Figure) -> _CutSegment:
        st = _st()
        sh = st.shot()
        y = self.line.get_start()[1]
        seg = _CutSegment(_p(0.0, y), _p(1e-3, y), stroke_color=st.EDGE,
                          cap_style=m.CapStyleType.ROUND)
        seg.set_z_index(st.Z.OVER)
        seg.restroke(sh)
        corners = _vertex_reader(figure)

        def follow(mob: _CutSegment) -> None:
            span = _crossing(corners(), y)
            if span is None or span[1] - span[0] < 1e-6:
                mob.set_stroke(opacity=0.0)
                mob.set_stroke(opacity=0.0, background=True)
                return
            mob.put_start_and_end_on(_p(span[0], y), _p(span[1], y))
            mob.set_stroke(st.EDGE, width=mob._widths[0], opacity=1.0)
            mob.set_stroke(st.EDGE, width=mob._widths[1], opacity=0.18, background=True)

        follow(seg)
        seg.add_updater(follow)
        self._cuts[id(figure)] = seg
        return seg

    def _register(self, figure: Figure) -> None:
        if not any(figure is f for f in self.cutters):
            self.cutters.append(figure)

    def cut_by(self, figure: Figure) -> m.VMobject:
        """The bright segment a plane figure cuts from the Line while it crosses it (§ 14's
        exit, "I see you still"): it keeps the length of the cut until the figure's last side
        leaves the Line, and is gone. An updater (the shot runs frame by frame); remove the
        segment, or clear its updaters, when the shot ends. Registers the figure in `cutters`
        (`sight.LineSight` sees its cut).

        Args:
            figure: A plane figure, read through its `vertices()` (bible § 11.3), or any path.

        Returns:
            The segment, an updating path, already placed for the figure as it is now.
        """
        seg = self._make_cut(figure)
        self._register(figure)
        return seg

    def cut_by_anim(self, figure: Figure) -> m.Animation:
        """`cut_by` as an instant animation for a cue (s14.075): when it begins, the figure is
        registered and its cut joins the scene, following it frame by frame (*updater*)."""
        seg = self._cuts.get(id(figure)) or self._make_cut(figure)
        return _Instant(lambda _: self._register(figure), mobject=seg, introducer=True)

    def cut_of(self, figure: Figure) -> m.VMobject:
        """The live cut of a figure (made by `cut_by` or `cut_by_anim`; made now if neither
        ran), for `Indicate` (s14.077a)."""
        seg = self._cuts.get(id(figure))
        return seg if seg is not None else self._make_cut(figure)

    # ── the entry ──────────────────────────────────────────────────────────────────────
    def draw_line(self, *, run_time: float = 2.0, half_width: float | None = None
                  ) -> m.Animation:
        """The Line draws itself from the King's x to both edges of the frame (§ 13's entry,
        bible § 6.1), then is whole: a pure tween whose last instant extends it offscreen to
        ±500.

        Args:
            run_time: Seconds to reach the frame's edges.
            half_width: Half the frame's width in u; None is the current shot's.

        Returns:
            The animation.
        """
        reach = (half_width if half_width is not None else _st().shot().width / 2) * 1.04
        full = LINE_HALF + abs(self.king_x)
        share = min(reach / full, 1.0)

        def grow(t: float) -> float:
            return 1.0 if t >= 1.0 else share * m.smooth(t)

        return m.GrowFromPoint(self.line, _p(self.king_x, self.line.get_start()[1]),
                               rate_func=grow, run_time=run_time)

    # ── style ──────────────────────────────────────────────────────────────────────────
    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset the Line's, every Linelander's, and the far crowd's widths for a shot.

        Args:
            shot: The shot; None is the current one.

        Returns:
            Self.
        """
        sh = _shot(shot)
        st = _st()
        self.line.set_stroke(st.STONE, width=sh.sw(_LINE_PX), opacity=_LINE_OPACITY)
        for p in self.members:
            p.restroke(sh)
        self.crowd_men.set_stroke(st.EDGE, width=_px(sh, _KINDS["man"][0]),
                                  opacity=1.0 if self._far_men else 0.0)
        if len(self._far_women):
            ppu = 1920 / st.LINE
            diameter = 2 * _len(sh, _POINTS["woman"][0] * ppu)
            self.crowd_women.set_stroke(st.EDGE, width=diameter * 100, opacity=1.0)
        return self


class _Burst(m.Transform):
    """Every member in a span sends both voices at once (one path of dashes): a pure tween
    whose dashes start where the members are when it begins."""

    def __init__(self, world: LineWorld, span: tuple[float, float] | None, reach: float,
                 speed: float = VOICE_SPEED) -> None:
        st = _st()
        sh = st.shot()
        self._world, self._span_x = world, span
        self._reach = float(reach)
        self._length = _DASH[0] * sh.width / st.LINE
        self._signs: list[float] = []
        mob = m.VMobject(cap_style=m.CapStyleType.ROUND)
        mob.set_points(self._layout())
        _, w, g, g_alpha = _DASH
        mob.set_stroke(st.EYE, width=_px(sh, w), opacity=1.0)
        mob.set_stroke(st.EDGE, width=_px(sh, g), opacity=g_alpha, background=True)
        mob.set_z_index(st.Z.OVER)
        super().__init__(mob, keys=(None, self._end), run_time=max(reach / speed, 1 / 30),
                         rate_func=m.linear, introducer=True, remover=True)

    def _layout(self) -> np.ndarray:
        runs, signs = [], []
        span = self._span_x
        if span is None:  # the frame the scene shows as it begins (about the King before)
            span = _frame_x(self.__dict__.get("_scene"))
        for p in self._world._in_span(span):
            north, south = p.ends()
            for start, sgn in ((north, -1.0), (south, 1.0)):
                runs.append([start, start + np.array([sgn * self._length, 0.0, 0.0])])
                signs.append(sgn)
        self._signs = signs
        return _polyline_points(runs)

    def begin(self) -> None:
        self.mobject.set_points(self._layout())
        super().begin()

    def _end(self, c: m.Mobject) -> m.Mobject:
        pts = np.array(c.points, dtype=float)
        for i, sgn in enumerate(self._signs):
            pts[4 * i:4 * i + 4, 0] += sgn * self._reach
        c.points = pts
        c.set_stroke(opacity=0.0)
        c.set_stroke(opacity=0.0, background=True)
        return c


# ── the census and the callouts (s14.031, s14.081) ───────────────────────────────────────


class _Tagged(m.VGroup):
    """A group that names the member it marks (`.member`, shared, not copied with it)."""

    shared = m.VGroup.shared | {"member", "side"}


class _Path(m.VMobject):
    """A styled path of straight subpaths: width in master px, reset for each shot."""

    px: float = 1.5

    def restroke(self, shot: Shot | None = None) -> Self:
        self.set_stroke(width=_shot(shot).sw(self.px))
        return self


def _path(polylines: Iterable[Sequence[np.ndarray]], *, px: float, color: Any,
          opacity: float = 1.0, cap: Any = None, shot: Shot | None = None) -> _Path:
    path = _Path()
    path.set_points(_polyline_points(polylines))
    path.px = float(px)
    path.set_fill(opacity=0.0)
    path.set_stroke(color, opacity=opacity)
    if cap is not None:
        path.cap_style = cap
    return path.restroke(shot)


class CensusTags(m.VGroup):
    """The census of s14.031: one tag per member, a `STONE` tick and an `EDGE` bar (a dot for
    a point), each tag a group with `.member`. Static, styled; `outward(king)` orders them.

    Attributes:
        tags: The tags, in the members' order along the Line.
    """

    shared = m.VGroup.shared | {"tags_members"}
    TICK: tuple[float, float] = (0.03, 0.08)
    """The tick's span above the Line, in u."""
    BAR: float = 0.13
    """The bar's height above the Line, in u (0.05 above the tick)."""

    def __init__(self, members: Sequence[Linelander]) -> None:
        super().__init__()
        st = _st()
        sh = st.shot()
        self.tags: list[m.VGroup] = []
        self.tags_members: list[Linelander] = []
        for p in sorted(members, key=lambda q: q.x):
            y = p.y
            # the tick starts clear of what is drawn (a Woman's core is wider than a stroke)
            low = self.TICK[0]
            if p.is_point:
                low = max(low, _len(sh, p._core_px) + sh.u(2.0))
            low = min(low, self.TICK[1] - sh.u(3.0))
            tick = _path([[_p(p.x, y + low), _p(p.x, y + self.TICK[1])]], px=1.5,
                         color=st.STONE, opacity=0.85, shot=sh)
            lo, hi = p.extent()
            if p.is_point or hi - lo < 1e-3:
                d = sh.u(1.5)
                lo, hi = p.x - d, p.x + d
            bar = _path([[_p(lo, y + self.BAR), _p(hi, y + self.BAR)]], px=3.0,
                        color=st.EDGE, opacity=0.8, cap=m.CapStyleType.ROUND, shot=sh)
            tag = _Tagged(tick, bar)
            tag.member = p  # type: ignore[attr-defined]
            self.tags.append(tag)
            self.tags_members.append(p)
            self.add(tag)
        self.set_z_index(st.Z.OVER)
        self._unseen = True

    def outward(self, from_member: Linelander) -> list[m.VGroup]:
        """The tags in order of distance from a member (nearest first): a wave outward."""
        x = from_member.x
        order = sorted(range(len(self.tags)), key=lambda i: abs(self.tags_members[i].x - x))
        return [self.tags[i] for i in order]

    def restroke(self, shot: Shot | None = None) -> Self:
        for tag in self.tags:
            for leaf in tag.submobjects:
                leaf.restroke(shot)  # type: ignore[attr-defined]
        return self


class Callouts(m.VGroup):
    """The enumeration of s14.081: per member, its order number (30, `EDGE`, alternately above
    and below the Line), `STONE` end ticks at its ends, and a thin line across the gap toward
    the member before it. Static, styled.

    Attributes:
        items: One group per member, nearest first (North and South interleaved by distance);
            each has `.member`, `.number`, `.ticks`, `.gap`, and `.side` ("north", "south").
    """

    shared = m.VGroup.shared | {"around", "items_members"}
    NUMBER: float = 0.25
    TICK: float = 0.09

    def __init__(self, around: Linelander, north: Sequence[Linelander],
                 south: Sequence[Linelander]) -> None:
        super().__init__()
        st = _st()
        sh = st.shot()
        self.around = around
        count = max(len(north), len(south), 1)
        rows = st.text_lines([str(k) for k in range(1, count + 1)], 30, color=st.EDGE, shot=sh)
        self.items: list[m.VGroup] = []
        self.items_members: list[Linelander] = []
        dist: list[float] = []
        lo0, hi0 = around.extent()
        for side, people, edge in (("north", north, lo0), ("south", south, hi0)):
            prev = edge
            for k, p in enumerate(people):
                lo, hi = p.extent()
                y = p.y
                number = rows[k].copy() if side == "south" else rows[k]
                above = k % 2 == 0
                cy = y + (self.NUMBER if above else -self.NUMBER)
                number.move_to(_p(p.x, cy))
                ticks = _path([[_p(lo, y - self.TICK), _p(lo, y + self.TICK)],
                               [_p(hi, y - self.TICK), _p(hi, y + self.TICK)]],
                              px=1.5, color=st.STONE, shot=sh)
                near = hi if side == "north" else lo
                gap = _path([[_p(prev, y - self.TICK), _p(near, y - self.TICK)]], px=1.0,
                            color=st.STONE, opacity=0.8, shot=sh)
                prev = lo if side == "north" else hi
                item = _Tagged(number, ticks, gap)
                item.member, item.number = p, number  # type: ignore[attr-defined]
                item.ticks, item.gap = ticks, gap  # type: ignore[attr-defined]
                item.side = side  # type: ignore[attr-defined]
                self.items.append(item)
                self.items_members.append(p)
                dist.append(abs(p.x - around.x))
        order = sorted(range(len(self.items)), key=lambda i: dist[i])
        self.items = [self.items[i] for i in order]
        self.items_members = [self.items_members[i] for i in order]
        self._dist = [dist[i] for i in order]
        for item in self.items:
            self.add(item)
        self.set_z_index(st.Z.OVER)
        self._unseen = True

    def write(self, *, run_time: float = 6.0, each: float = 0.5) -> m.Animation:
        """The animation writing the callouts outward from `around` at a steady pace: each
        member's number fades in and its ticks draw as the front reaches it."""
        if not self.items:
            return _Instant(lambda _: None)
        d = np.array(self._dist)
        span = max(float(d.max() - d.min()), 1e-6)
        lead = max(float(run_time) - each, 0.0)
        parts = []
        for item, di in zip(self.items, d, strict=True):
            delay = lead * (di - d.min()) / span
            number, ticks, gap = item.submobjects
            show = m.AnimationGroup(m.FadeIn(number), m.Create(ticks), m.Create(gap),
                                    run_time=each)
            parts.append(m.Succession(m.Wait(delay), show) if delay > 0 else show)
        return m.AnimationGroup(*parts)

    def in_span(self, x0: float, x1: float) -> m.VGroup:
        """The items whose member lies between x0 and x1 (s14.088: those in frame)."""
        lo, hi = min(x0, x1), max(x0, x1)
        return m.VGroup(*(it for it, p in zip(self.items, self.items_members, strict=True)
                          if hi >= p.x >= lo))

    def restroke(self, shot: Shot | None = None) -> Self:
        for item in self.items:
            item.ticks.restroke(shot)  # type: ignore[attr-defined]
            item.gap.restroke(shot)  # type: ignore[attr-defined]
        return self


# ── ghosts ───────────────────────────────────────────────────────────────────────────────

_GHOST_SIDES: dict[str, int] = {"triangle": 3, "tradesman": 3, "square": 4, "pentagon": 5,
                                "hexagon": 6}


def _ghost_outline(kind: str, w: float, h: float) -> list[np.ndarray]:
    """A ghost figure's corners about the origin, apex (or a vertex) North, fitting w × h."""
    if kind in ("soldier", "isosceles", "police", "workman"):
        angle = {"soldier": 2.6, "workman": 4.0}.get(kind, 10.0)
        height = 0.85 * h
        half = max(height * math.tan(math.radians(angle) / 2), 0.07 * height)
        return [_p(0.0, 0.5 * height, ), _p(-half, -0.5 * height), _p(half, -0.5 * height)]
    if kind.startswith("polygon:"):
        sides = int(kind.split(":", 1)[1])
    elif kind in _GHOST_SIDES:
        sides = _GHOST_SIDES[kind]
    else:
        raise ValueError(f"unknown ghost kind {kind!r}: soldier, isosceles, workman, triangle, "
                         "square, pentagon, hexagon or polygon:<n>")
    r = 0.45 * min(w, h)
    return [_p(r * math.cos(math.pi / 2 + 2 * math.pi * i / sides),
               r * math.sin(math.pi / 2 + 2 * math.pi * i / sides)) for i in range(sides)]


class _DashedOutlines(m.VMobject):
    """Closed outlines drawn in dashes as one path (bible § 1.4's hypothetical look): `STONE`,
    1.5 px, 6 px on and 6 px off at every shot (`restroke` lays the dashes out again)."""

    def setup_outlines(self, outlines: list[list[np.ndarray]], *, px: float = 1.5,
                       on: float = 6.0, off: float = 6.0, color: Any = None,
                       shot: Shot | None = None) -> Self:
        self._outlines = [[_v(q) for q in o] for o in outlines]
        self._dash = (float(px), float(on), float(off))
        st = _st()
        self.set_fill(opacity=0.0)
        self.set_stroke(color if color is not None else st.STONE, opacity=1.0)
        self.joint_type = m.LineJointType.ROUND
        return self.restroke(shot)

    def restroke(self, shot: Shot | None = None) -> Self:
        sh = _shot(shot)
        px, on, off = self._dash
        laid = self.__dict__.get("_laid")
        if laid is not None and self.has_points():  # keep a move made since the last layout
            moved = np.asarray(self.get_center(), dtype=float) - laid
            if np.any(np.abs(moved) > 1e-12):
                self._outlines = [[q + moved for q in o] for o in self._outlines]
        runs: list[list[np.ndarray]] = []
        for o in self._outlines:
            runs += _dash_runs(o, sh.u(on), sh.u(off), closed=True)
        self.set_points(_polyline_points(runs))
        self.set_stroke(width=sh.sw(px))
        self._laid = np.asarray(self.get_center(), dtype=float).copy()
        return self


class GhostRanks(m.VGroup):
    """Ranks of ghost figures (s14.099's army and artillery): one dashed `STONE` path per row,
    so a hundred figures cost a few leaves. Iterating gives the rows, back row (North) last.

    Attributes:
        rows: The rows, front (South) first.
    """

    def __init__(self, rows: list[_DashedOutlines]) -> None:
        super().__init__(*rows)
        self.rows = rows
        self._unseen = True

    def restroke(self, shot: Shot | None = None) -> Self:
        for r in self.rows:
            r.restroke(shot)
        return self


def ghost_ranks(kind: str, *, rows: int, cols: int, area: tuple[float, float, float, float],
                seed: int = 0) -> GhostRanks:
    """Many ghost figures of one kind in ranks (script/s14.md LR 6): "soldier" needles (2.6°,
    apex North; a base of at least 7 % of the height so the two sides part), "pentagon"
    guns, or "triangle", "square", "hexagon", "polygon:<n>", each fitting its cell of `area`
    with seeded jitter of ±0.05 u (at most a fifth of a cell), drawn `STONE` dashed 6 px on
    and 6 px off at 1.5 px, no glow (bible § 1.4). Static, styled.

    Args:
        kind: The figures' kind.
        rows: Rows, front (South) first.
        cols: Figures a row.
        area: (x0, y0, x1, y1) the ranks fill.
        seed: The jitter's seed.

    Returns:
        The ranks, one dashed path a row.

    Raises:
        ValueError: For an unknown kind or an empty grid.
    """
    if rows < 1 or cols < 1:
        raise ValueError("ghost_ranks needs at least one row and one column")
    x0, y0, x1, y1 = (float(v) for v in area)
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    cw, chh = (x1 - x0) / cols, (y1 - y0) / rows
    outline = _ghost_outline(kind, cw, chh)
    rng = np.random.default_rng(seed)
    jit = min(0.05, 0.2 * min(cw, chh))
    made: list[_DashedOutlines] = []
    for r in range(rows):
        shapes = []
        for c in range(cols):
            cx = x0 + (c + 0.5) * cw + rng.uniform(-jit, jit)
            cy = y0 + (r + 0.5) * chh + rng.uniform(-jit, jit)
            shapes.append([q + _p(cx, cy) for q in outline])
        row = _DashedOutlines().setup_outlines(shapes)
        row.set_z_index(_st().Z.FIGURE)
        made.append(row)
    return GhostRanks(made)


# ── the book's figures: p. 61 and p. 70 ──────────────────────────────────────────────────


def _head(tip: np.ndarray, direction: np.ndarray, size: float, spread: float = 0.42
          ) -> list[np.ndarray]:
    """An open arrowhead (the book's pen arrows): a V whose point is at `tip`."""
    d = _v(direction)
    d = d / max(float(np.linalg.norm(d)), 1e-9)
    left = np.array([-d[1], d[0], 0.0])
    back = _v(tip) - d * size
    w = size * math.tan(spread)
    return [back + left * w, _v(tip), back - left * w]


def _arc3(a: np.ndarray, b: np.ndarray, apex_y: float, n: int = 40) -> list[np.ndarray]:
    """A circular arc from a to b (at one height) rising to `apex_y` at its middle."""
    a, b = _v(a), _v(b)
    c_half = abs(b[0] - a[0]) / 2
    h = apex_y - a[1]
    r = (c_half * c_half + h * h) / (2 * h)
    cx, cy = (a[0] + b[0]) / 2, apex_y - r
    ta = math.atan2(a[1] - cy, a[0] - cx)
    tb = math.atan2(b[1] - cy, b[0] - cx)
    if ta < tb:
        ta, tb = tb, ta
    out = [_p(cx + r * math.cos(t), cy + r * math.sin(t))
           for t in np.linspace(ta, tb, n)]
    return out if a[0] <= b[0] else out[::-1]


def _on_arc(text: str, center: np.ndarray, radius: float, *, size: float, italic: bool = True,
            color: Any = None, shot: Shot | None = None, mid: float = math.pi / 2
            ) -> m.VGroup:
    """Lettering set glyph by glyph on a circle (its baseline on the circle), centered at the
    angle `mid`, reading clockwise over the top: built once."""
    st = _st()
    t = st.text(text, size, italic=italic, color=color if color is not None else st.STONE,
                shot=shot)
    base = _baseline(t)
    left, width = float(t.get_left()[0]), float(t.width)
    c = _v(center)
    glyphs = list(t.family_members_with_points())
    for g in glyphs:
        gx = float(g.get_center()[0])
        s = gx - (left + width / 2)
        ang = mid - s / radius
        target = c + radius * np.array([math.cos(ang), math.sin(ang), 0.0])
        g.shift(target - np.array([gx, base, 0.0]))
        g.rotate(ang - math.pi / 2, about_point=target)
    group = m.VGroup(*glyphs)
    return group


def _label(text: str, at: np.ndarray, *, size: float = 36, angle: float = 0.0,
           italic: bool = True, color: Any = None, shot: Shot | None = None,
           anchor: str = "center") -> m.VGroup:
    """A line of lettering rotated by `angle` (radians), its center (or its left or right end
    on the baseline, `anchor`) at `at`."""
    st = _st()
    t = st.text(text, size, italic=italic, color=color if color is not None else st.STONE,
                shot=shot)
    base = _baseline(t)
    if anchor == "left":
        pivot = np.array([float(t.get_left()[0]), base, 0.0])
    elif anchor == "right":
        pivot = np.array([float(t.get_right()[0]), base, 0.0])
    else:
        pivot = np.array([float(t.get_center()[0]), (float(t.get_top()[1]) + base) / 2, 0.0])
    t.shift(_v(at) - pivot)
    if angle:
        t.rotate(angle, about_point=_v(at))
    return m.VGroup(*t.family_members_with_points())


def _profile_eye(back: np.ndarray, facing: float, length: float, height: float, *,
                 shot: Shot | None = None) -> m.VGroup:
    """The p. 61 King's eye: an almond in profile, its point at `back`, opening toward
    `facing` (+1 South, −1 North), a pupil inside near the front, and lashes flaring outward
    from the upper lid. `STONE`, 1.5 px."""
    st = _st()
    s = 1.0 if facing >= 0 else -1.0
    b = _v(back)
    L, H = float(length), float(height)

    def q(x: float, y: float) -> np.ndarray:
        return b + np.array([s * x * L, y * H, 0.0])

    def bez(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray, n: int = 16
            ) -> list[np.ndarray]:
        ts = np.linspace(0.0, 1.0, n)
        return [((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2
                + t ** 3 * p3 for t in ts]

    upper = bez(q(0, 0), q(0.30, 0.55), q(0.62, 0.62), q(0.86, 0.50))
    lower = bez(q(0, 0), q(0.30, -0.42), q(0.62, -0.50), q(0.86, -0.40))
    cornea = bez(q(0.86, 0.50), q(1.02, 0.30), q(1.02, -0.22), q(0.86, -0.40))
    lashes = []
    for t, (dx, dy) in ((0.55, (0.10, 0.55)), (0.72, (0.20, 0.50)), (0.88, (0.30, 0.42))):
        i = int(round(t * (len(upper) - 1)))
        root = upper[i]
        lashes.append([root, root + np.array([s * dx * L, dy * H, 0.0])])
    outline = _path([upper, lower, cornea], px=1.5, color=st.STONE, shot=shot)
    outline.joint_type = m.LineJointType.ROUND
    lash = _path(lashes, px=1.5, color=st.STONE, shot=shot)
    pupil = m.VMobject(stroke_width=0, fill_color=st.STONE, fill_opacity=1.0)
    pupil.set_points(_circle_points(q(0.70, 0.02), 0.16 * H))
    return m.VGroup(outline, lash, pupil)


class Plate61(m.VGroup):
    """The p. 61 figure "My view of Lineland" (script/s13.md LR 10), at the King's scale in
    world coordinates on the Line: plate style (Linelanders `EDGE` strokes without glow, 4 px,
    the King 6 px; dots `EDGE` 0.03 u; everything else `STONE` 1.5 px; lettering italic 36,
    the title italic 46).

    Members (attributes): `line`, `dashes`, `dots`, `men_arcs`, `men_labels`, `women_labels`,
    `women_arrows`, `boy_labels`, `king_label`, `box`, `myself`, `my_eye`, `title`, and
    `labels` (the arcs, labels, and arrows of the figure, which s13.007 dims and fades). The
    caption group, `eyes`, `v_arrows`, and `caption` (four lines), is not in the plate's own
    family: `self.add(plate)` shows the figure without it (s13.024), and s13.025 draws it.
    """

    def restroke(self, shot: Shot | None = None) -> Self:
        for path in self._styled:
            path.restroke(shot)
        return self

    def full(self) -> m.VGroup:
        """The whole figure, caption group included (for a still)."""
        return m.VGroup(self, self.eyes, self.v_arrows, self.caption)


def plate_p61(*, king_x: float = 0.0, shot: Shot | None = None) -> Plate61:
    """The p. 61 figure, "My view of Lineland", at the King's scale (K = `KING_LENGTH`) on the
    live Line, the King's center at `king_x` (script/s13.md LR 10 gives every position).

    Args:
        king_x: The King's center.
        shot: The shot whose sizes the lettering takes; None: PLATE, 12.8 wide, where it shows.

    Returns:
        The plate (static, styled).
    """
    st = _st()
    sh = shot if shot is not None else st.Shot(12.8)
    K, Y = KING_LENGTH, LINE_Y

    def X(k: float) -> float:
        return king_x + k * K

    styled: list[Any] = []

    def path(lines: Iterable[Sequence[np.ndarray]], **kw: Any) -> _Path:
        p = _path(lines, shot=sh, **kw)
        styled.append(p)
        return p

    plate = Plate61()
    plate.line = path([[_p(X(-9.0)), _p(X(11.0))]], px=1.5, color=st.STONE)
    spans = [(-7.50, -7.00), (-6.70, -5.40), (-5.10, -4.40), (-4.10, -3.30), (-3.00, -2.40),
             (-2.10, -1.40), (-0.50, 0.50), (1.40, 2.00), (2.30, 3.00), (3.30, 3.85),
             (4.15, 4.90), (5.20, 5.85), (6.15, 6.85), (7.15, 8.15), (8.45, 9.10)]
    dashes = []
    for a, b in spans:
        dashes.append(path([[_p(X(a)), _p(X(b))]], px=6.0 if (a, b) == (-0.50, 0.50) else 4.0,
                           color=st.EDGE, cap=m.CapStyleType.ROUND))
    plate.dashes = m.VGroup(*dashes)
    dots = []
    for k in (-8.64, -8.36, -8.08, -7.80, 9.40, 9.62, 9.84, 10.06, 10.28, 10.50, 10.72):
        d = m.VMobject(stroke_width=0, fill_color=st.EDGE, fill_opacity=1.0)
        d.set_points(_circle_points(_p(X(k)), 0.03))
        dots.append(d)
    plate.dots = m.VGroup(*dots)
    # the Men's arcs, double-headed, apex 0.8 K over the Line, and "Men" near each end
    arcs, men = [], []
    head = 0.16 * K
    for x_a, x_b in ((X(-6.05), X(-1.75)), (X(1.70), X(7.65))):
        pts = _arc3(_p(x_a, Y + 0.14 * K), _p(x_b, Y + 0.14 * K), Y + 0.8 * K)
        heads = [_head(pts[0], pts[0] - pts[2], head), _head(pts[-1], pts[-1] - pts[-3], head)]
        arcs.append(path([pts, *heads], px=1.5, color=st.STONE))
        for f in (0.2, 0.8):
            i = int(round(f * (len(pts) - 1)))
            tangent = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            ang = math.atan2(tangent[1], tangent[0])
            normal = np.array([-math.sin(ang), math.cos(ang), 0.0])
            men.append(_label("Men", pts[i] + normal * 0.07, size=36, angle=ang, shot=sh,
                              anchor="center").shift(normal * 0.12))
    plate.men_arcs = m.VGroup(*arcs)
    plate.men_labels = m.VGroup(*men)
    # Women: labels with arrows pointing at the dots
    w_north = _label("Women", _p(X(-7.55), Y + 1.55 * K), size=36, angle=math.radians(14),
                     shot=sh)
    w_south = _label("Women", _p(X(10.25), Y + 1.55 * K), size=36, angle=math.radians(-14),
                     shot=sh)
    plate.women_labels = m.VGroup(w_north, w_south)
    tip_n = _p(X(-8.30), Y + 0.12 * K)
    tail_n = _p(X(-8.15), Y + 1.12 * K)
    tip_s = _p(X(10.15), Y + 0.12 * K)
    tail_s = _p(X(9.95), Y + 1.12 * K)
    plate.women_arrows = m.VGroup(
        path([[tail_n, tip_n], _head(tip_n, tip_n - tail_n, head)], px=1.5, color=st.STONE),
        path([[tail_s, tip_s], _head(tip_s, tip_s - tail_s, head)], px=1.5, color=st.STONE))
    # the boys
    boy_n = _label("A boy", _p(X(-7.25), Y + 0.62 * K), size=36, angle=math.radians(8), shot=sh)
    boy_s = _label("A boy", _p(X(8.35), Y + 0.95 * K), size=36, angle=math.radians(-30), shot=sh)
    tip_b = _p(X(8.70), Y + 0.12 * K)
    tail_b = _p(X(8.62), Y + 0.55 * K)
    boy_arrow = path([[tail_b, tip_b], _head(tip_b, tip_b - tail_b, head)], px=1.5,
                     color=st.STONE)
    plate.boy_labels = m.VGroup(boy_n, boy_s, boy_arrow)
    # the box, "My- / self", and "My eye"
    side = 2.35 * K
    bottom = Y + 2.8 * K
    left, right, top = king_x - side / 2, king_x + side / 2, bottom + side
    plate.box = path([[_p(left, bottom), _p(right, bottom), _p(right, top), _p(left, top),
                       _p(left, bottom)]], px=1.5, color=st.STONE)
    plate.box.joint_type = m.LineJointType.MITER
    words = st.text_lines(["My-", "self"], 36, italic=True, color=st.STONE, shot=sh)
    words.move_to(_p(king_x, bottom + side / 2))
    plate.myself = m.VGroup(*words.family_members_with_points())
    dot = m.VMobject(stroke_width=0, fill_color=st.EYE, fill_opacity=1.0)
    dot.set_points(_circle_points(_p(left, bottom), 0.035))
    eye_word = _label("My eye", _p(left - 0.16, bottom - 0.16), size=36,
                      angle=math.radians(12), shot=sh, anchor="right")
    plate.my_eye = m.VGroup(dot, eye_word)
    # "The KING", rising from just above his bar toward the box's lower-right corner
    start = _p(king_x + 0.12 * K, Y + 0.22 * K)
    corner = _p(right + 0.02, bottom - 0.08)
    ang = math.atan2(corner[1] - start[1], corner[0] - start[0])
    plate.king_label = _label("The KING", start + (corner - start) * 0.45, size=36, angle=ang,
                              shot=sh)
    # the title on an arch of radius 9 K, its apex 1.0 K above the box
    r = 9.0 * K
    apex = top + 1.0 * K
    plate.title = _on_arc("My view of Lineland", _p(king_x, apex - r), r, size=46, shot=sh)
    # the caption group: the King's eyes, the V, four lines
    eye_len, eye_h = 0.75 * K, 0.30 * K
    plate.eyes = m.VGroup(_profile_eye(_p(X(-0.5)), -1.0, eye_len, eye_h, shot=sh),
                          _profile_eye(_p(X(0.5)), 1.0, eye_len, eye_h, shot=sh))
    for e in plate.eyes:
        styled += [e[0], e[1]]
    v_point = _p(king_x, Y - 1.0 * K)
    v_arrows = []
    for sgn in (-1.0, 1.0):
        tip = _p(X(sgn * (0.5 + 0.42)), Y - 0.62 * eye_h)
        v_arrows.append(path([[v_point, tip], _head(tip, tip - v_point, 0.7 * head)], px=1.5,
                             color=st.STONE))
    plate.v_arrows = m.VGroup(*v_arrows)
    rows = st.text_lines(["The KING\u2019S eyes", "much larger than the reality",
                          "showing that HIS MAJESTY", "could see nothing but a point."], 36,
                         italic=True, color=st.STONE, shot=sh)
    rows.move_to(_p(king_x, 0.0))
    rows.shift(_p(0.0, v_point[1] - 0.14 - float(rows.get_top()[1])))
    for row in rows:
        row.rotate(math.radians(2.0), about_point=row.get_center())
    plate.caption = rows
    plate.labels = m.VGroup(plate.men_arcs, plate.men_labels, plate.women_labels,
                            plate.women_arrows, plate.boy_labels, plate.king_label)
    plate.add(plate.line, plate.dashes, plate.dots, plate.men_arcs, plate.men_labels,
              plate.women_labels, plate.women_arrows, plate.boy_labels, plate.king_label,
              plate.box, plate.myself, plate.my_eye, plate.title)
    plate._styled = styled
    plate.set_z_index(st.Z.OVER)
    plate.eyes.set_z_index(st.Z.OVER)
    plate.v_arrows.set_z_index(st.Z.OVER)
    plate.caption.set_z_index(st.Z.OVER)
    plate._unseen = True
    return plate


class Hatching(m.VGroup):
    """Lines inside a square parallel to the Line (the p. 70 figure's grammar), one leaf
    each. Static, styled."""

    def bottom_up(self) -> list[m.VMobject]:
        """The lines from the bottom up (s14.096's "a Line of Lines")."""
        return sorted(self.submobjects, key=lambda h: float(h.get_center()[1]))

    def restroke(self, shot: Shot | None = None) -> Self:
        for h in self.submobjects:
            h.restroke(shot)  # type: ignore[attr-defined]
        return self


def _corners_of(figure: Any) -> np.ndarray:
    return np.asarray(_vertex_reader(figure)(), dtype=float)


def hatching(square: Any, n: int = 16, *, seed: int = 0, shift: np.ndarray | None = None
             ) -> Hatching:
    """`n` evenly spaced `STONE` 1.5 px lines inside a figure (the Square), parallel to the
    Line, a few (seeded) overrunning its sides by up to 0.03 u, as the p. 70 figure draws his
    body (script/s14.md LR 11).

    Args:
        square: The figure, read through its `vertices()` as it is now.
        n: How many lines.
        seed: Which lines overrun, and by how much.
        shift: Moves the lines (`plate_p70` sets them at the figure's p. 70 moment).

    Returns:
        The lines; `bottom_up()` gives them in order for s14.096.
    """
    st = _st()
    corners = _corners_of(square)
    if shift is not None:
        corners = corners + _v(shift)
    y0, y1 = float(corners[:, 1].min()), float(corners[:, 1].max())
    rng = np.random.default_rng(seed)
    over = set(rng.choice(n, size=min(n, max(1, n // 4)), replace=False).tolist())
    lines = []
    for k in range(n):
        y = y0 + (k + 0.5) * (y1 - y0) / n
        span = _crossing(corners, y)
        if span is None:
            continue
        lo, hi = span
        if k in over:
            if rng.uniform() < 0.5:
                lo -= rng.uniform(0.01, 0.03)
            else:
                hi += rng.uniform(0.01, 0.03)
        lines.append(_path([[_p(lo, y), _p(hi, y)]], px=1.5, color=st.STONE))
    h = Hatching(*lines)
    h.set_z_index(st.Z.OVER)
    h._unseen = True
    return h


class Plate70(m.VGroup):
    """The p. 70 figure's overlay (script/s14.md LR 11): members `hatching`, `arch`,
    `lineland_label`, `king_label`. Static, styled."""

    def restroke(self, shot: Shot | None = None) -> Self:
        self.hatching.restroke(shot)
        self.lineland_label[-1].restroke(shot)
        return self


def plate_p70(square: Any, world: LineWorld, *, frame_left: float, x: float | None = None,
              shot: Shot | None = None) -> Plate70:
    """The p. 70 figure on the live frame at its moment, the Square's lower side on the Line
    (s14.078a): sixteen hatching lines inside him; "My body just before I disappeared" (italic
    36) on an arch from his left side at two thirds of his height, over his top (its apex half
    a side above it, or higher where the words need the room), and down to his right side;
    "Lineland" on the Line at `frame_left + 0.3`, the Line under it, with a short arrow
    pointing right along it; "The King" written diagonally above the King, descending toward
    him from the upper left.

    Args:
        square: The Square, as he is turned at the moment (heading 5π/4, sides along and
            across the Line); his outline is set with its lowest side on the Line.
        world: The world (the King's place).
        frame_left: The left edge of the frame it shows in (NEAR's −3.6).
        x: His center's x at the moment; None: where he is now.
        shot: The shot whose sizes the lettering takes; None: NEAR, 4.8 wide.

    Returns:
        The overlay.
    """
    st = _st()
    sh = shot if shot is not None else st.Shot(4.8)
    corners = _corners_of(square)
    c = corners.mean(axis=0)
    dx = 0.0 if x is None else float(x) - float(c[0])
    y_line = float(world.line.get_start()[1])
    dy = y_line - float(corners[:, 1].min())
    move = np.array([dx, dy, 0.0])
    hatch = hatching(square, 16, shift=move)
    for line in hatch:
        line.restroke(sh)
    pts = corners + move
    left, right = float(pts[:, 0].min()), float(pts[:, 0].max())
    bottom, top = float(pts[:, 1].min()), float(pts[:, 1].max())
    side = top - bottom
    y0 = bottom + 2 * side / 3
    words = st.text("My body just before I disappeared", 36, italic=True, color=st.STONE,
                    shot=sh)
    need = float(words.width) * 1.06
    h = (top + side / 2) - y0
    half = (right - left) / 2
    mid_x = (left + right) / 2

    def arc_len(cc: float) -> float:
        r = (cc * cc + h * h) / (2 * h)
        return 2 * r * math.atan2(cc, h - r)

    cc = half
    if arc_len(cc) < need:  # widen the arch (its feet outside his sides) until the words fit
        lo_c, hi_c = half, 20 * half + 2.0
        for _ in range(60):
            mid_c = (lo_c + hi_c) / 2
            if arc_len(mid_c) < need:
                lo_c = mid_c
            else:
                hi_c = mid_c
        cc = hi_c
    r = (cc * cc + h * h) / (2 * h)
    arch = _on_arc("My body just before I disappeared", _p(mid_x, y0 + h - r), r, size=36,
                   shot=sh)
    word = st.text("Lineland", 36, italic=True, color=st.STONE, shot=sh)
    word.shift(_p(frame_left + 0.3, y_line + sh.u(6)) - np.array(
        [float(word.get_left()[0]), _baseline(word), 0.0]))
    ah = sh.u(22)
    xa = float(word.get_right()[0]) + sh.u(14)
    ya = y_line + sh.u(6) + 0.5 * sh.u(20)
    tip = _p(xa + sh.u(70), ya)
    arrow = _path([[_p(xa, ya), tip], _head(tip, np.array([1.0, 0.0, 0.0]), ah * 0.5)],
                  px=1.5, color=st.STONE, shot=sh)
    lineland_label = m.VGroup(*word.family_members_with_points(), arrow)
    king = world.king
    kx = king.x if king is not None else world.king_x
    ang = math.radians(-32)
    anchor = _p(kx + 0.04, y_line + 0.13)  # its end over the King's middle, clear of the arch
    king_label = _label("The King", anchor, size=36, angle=ang, shot=sh, anchor="right")
    plate = Plate70(hatch, arch, lineland_label, king_label)
    plate.hatching, plate.arch = hatch, arch
    plate.lineland_label, plate.king_label = lineland_label, king_label
    plate.set_z_index(st.Z.OVER)
    plate._unseen = True
    return plate


# ── the Lineland compass ─────────────────────────────────────────────────────────────────


class LineCompass(m.VGroup):
    """Lineland's compass: a horizontal `STONE` line with *N* at its left end and *S* at its
    right, nothing else (bible § 6.1). Members `.line`, `.n`, `.s`."""

    def restroke(self, shot: Shot | None = None) -> Self:
        self.line.restroke(_st().Shot(8.0 * 16 / 9))
        return self


def line_compass(*, size: float = 1.0) -> LineCompass:
    """Bible § 6.1's Lineland compass for the screen layer (script/s14.md LR 9): a horizontal
    `STONE` line 0.8 u long (× `size`, screen units of the 8-unit frame) with italic *N* at its
    left end and *S* at its right (40, `STONE`), in the top right corner, 0.5 u from both
    edges. Add it with `self.add_to_screen(compass)`.

    Args:
        size: Scales the line (and the letters, never under 30).

    Returns:
        The compass, with `.n` and `.s` for `Indicate`.
    """
    st = _st()
    screen = st.Shot(8.0 * 16 / 9)
    s = float(size)
    half = 0.4 * s
    letter = max(30.0, 40.0 * s)
    line = _path([[_p(-half, 0.0), _p(half, 0.0)]], px=1.5, color=st.STONE, shot=screen)
    gap = 0.1 * max(s, 0.6)
    n = st.text("N", letter, italic=True, color=st.STONE, shot=screen)
    n.next_to(_p(-half, 0.0), m.LEFT, buff=gap)
    so = st.text("S", letter, italic=True, color=st.STONE, shot=screen)
    so.next_to(_p(half, 0.0), m.RIGHT, buff=gap)
    g = LineCompass(line, n, so)
    g.line, g.n, g.s = line, n, so
    g._unseen = True
    right = float(so.get_right()[0])
    top = max(float(n.get_top()[1]), float(so.get_top()[1]))
    g.shift(_p(8.0 * 16 / 9 / 2 - 0.5 - right, 4.0 - 0.5 - top))
    g.set_z_index(st.Z.HUD)
    return g


# ── the arrangement ──────────────────────────────────────────────────────────────────────


def _segment_points(segs: np.ndarray) -> np.ndarray:
    """One path holding a straight subpath per (x0, x1) row, on the Line."""
    if len(segs) == 0:
        return np.array([_p(-LINE_HALF), _p(-LINE_HALF), _p(-LINE_HALF), _p(-LINE_HALF)])
    x0, x1 = segs[:, 0], segs[:, 1]
    xs = np.stack([x0, x0 + (x1 - x0) / 3, x0 + 2 * (x1 - x0) / 3, x1], axis=1).reshape(-1)
    pts = np.zeros((len(xs), 3))
    pts[:, 0], pts[:, 1] = xs, LINE_Y
    return pts


def _retinue(king: Linelander, rng: np.random.Generator) -> list[Linelander]:
    """§ 14's arrangement: seven Men and a Woman north of the King, eight Men and two Women
    south (Men nearest him, as in § 13), then a mixed population out to `EXTENT`."""
    out: list[Linelander] = []
    for sign, near in ((-1.0, ["man"] * 7 + ["woman"]), (1.0, ["man"] * 8 + ["woman"] * 2)):
        edge = king.x + sign * king.length / 2
        placed = 0
        while placed < len(near) or abs(edge - king.x) <= EXTENT:
            kind = near[placed] if placed < len(near) else _draw_kind(rng)
            size = _draw_length(kind, rng)
            extent = 2 * _POINTS[kind][0] if kind in _POINTS else size
            center = edge + sign * (rng.uniform(*GAP) + extent / 2)
            out.append(Linelander(kind, x=center, length=None if kind in _POINTS else size))
            edge = center + sign * extent / 2
            placed += 1
    return out


def _draw_kind(rng: np.random.Generator) -> str:
    kinds, weights = zip(*_FILLER.items(), strict=True)
    return str(rng.choice(kinds, p=np.array(weights) / sum(weights)))


def _draw_length(kind: str, rng: np.random.Generator) -> float:
    if kind in _LENGTHS:
        return float(rng.uniform(*_LENGTHS[kind]))
    return 0.0


def _far_crowd(people: Sequence[Linelander], rng: np.random.Generator
               ) -> tuple[np.ndarray, np.ndarray]:
    """Linelanders from the full row's ends to the Line's ends: Men and boys as (x0, x1) rows,
    Women and girls as points."""
    lo = min(p.extent()[0] for p in people)
    hi = max(p.extent()[1] for p in people)
    segs: list[tuple[float, float]] = []
    points: list[float] = []
    for sign, edge in ((-1.0, lo), (1.0, hi)):
        while abs(edge) < LINE_HALF:
            kind = _draw_kind(rng)
            size = _draw_length(kind, rng)
            extent = 2 * _POINTS[kind][0] if kind in _POINTS else size
            gap = rng.uniform(*GAP)
            a = edge + sign * gap
            b = a + sign * extent
            if kind in _POINTS:
                points.append((a + b) / 2)
            else:
                segs.append((min(a, b), max(a, b)))
            edge = b
    pts = np.zeros((len(points), 3))
    pts[:, 0], pts[:, 1] = points, LINE_Y
    return np.array(segs, dtype=float).reshape(-1, 2), pts


def _vertex_reader(figure: object) -> Callable[[], np.ndarray]:
    """A function giving a plane figure's corners now: its `vertices()` (bible § 11.3) or, for
    a bare path, its anchors."""
    vertices = getattr(figure, "vertices", None)
    if callable(vertices):
        return lambda: np.asarray(vertices(), dtype=float)
    get_vertices = getattr(figure, "get_vertices", None)
    if callable(get_vertices):
        return lambda: np.asarray(get_vertices(), dtype=float)

    def anchors() -> np.ndarray:
        leaves = [x for x in figure.family_members_with_points()]  # type: ignore[attr-defined]
        return np.vstack([leaf.get_anchors() for leaf in leaves])

    return anchors


def _crossing(corners: np.ndarray, y: float) -> tuple[float, float] | None:
    """The x range where a closed polygon (corners in order) meets the line at height y."""
    v = np.asarray(corners, dtype=float)
    if len(v) < 2:
        return None
    a, b = v, np.roll(v, -1, axis=0)
    ya, yb = a[:, 1] - y, b[:, 1] - y
    xs: list[float] = []
    on = np.abs(ya) < 1e-9
    xs += list(a[on, 0])
    cross = (ya * yb < 0)
    if cross.any():
        t = ya[cross] / (ya[cross] - yb[cross])
        xs += list(a[cross, 0] + t * (b[cross, 0] - a[cross, 0]))
    if not xs:
        return None
    return float(min(xs)), float(max(xs))
