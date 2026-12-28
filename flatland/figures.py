"""The Flatlanders: every class of figure, its luminous edge, its eye, and how it moves.

Bible § 2 (the figures) and § 11.3 (the contract). A figure is a `VGroup` whose family is

    [0] glow:  aura copies of the body (fill 0), drawn first
    [1] body:  the outline with its faint fill (a VGroup of side strokes once painted, § 8)
    [2] eye:   one dot whose fill is the core and whose strokes are the halos
    [3] pivot: an invisible ring of points on the centroid, so that the bounding-box center
               that move_to, get_center, Rotate, and .animate.rotate use is the centroid

How the look is built, measured on this machine (Appendix C, ruling 2):

- The glow's five bands and the edge take three leaves, not six: a VMobject draws its
  background stroke, its fill, then its stroke, so the body's background stroke carries the
  innermost band and each of two aura copies carries two bands (background stroke outer,
  stroke inner). Against six stacked copies at STREET, ROOM, and CLOSE the frames differ by at
  most one level in 255 (lossless frames, `review/lib_glow_ab.png`), so the cheaper one stays.
- The eye is one dot: its fill is the core and its stroke the halo (a Woman's second halo is
  the background stroke). It matches the two-dot eye to within antialiasing.
- The pivot is a plain `Mobject` holding points, which ManimGX never draws, instead of an
  invisible circle, which it draws (a record and a draw call per frame).
  So a figure draws four leaves (bible: nine), a lite one three (bible: six), a Woman five
  (bible: eight).

How it moves:

- Every motion is one tween per figure, so plays stay batch-computed (ManimGX computes a play
  frame by frame as soon as two tweens drive one leaf, as a turn followed by a walk in a
  `Succession` does). A motion is a function of time giving the centroid and heading; it is
  planned from the figure as it is when the animation begins and carried by a custom
  `Path` (`_Track`), exact at every frame. Women carry a gradient whose axis ManimGX mixes in
  a straight line between keyframes (a turn of 180° in one tween collapses it), so their
  motions are keyframes instead, only where straight lines between them would show (within
  half a master pixel, turning at most 20° per keyframe; `_key_times`), placed in time by the
  rate function: a hold or a glide takes two, a turn one every 10° to 20°, a sway a few per
  swing.
- Hence some contract entries marked *procedure* are pure tweens here: `feel_round` and
  `Woman.walk_to(sway=...)`. Only `Woman.peace_cry` is a procedure (its rings leave her front
  point wherever she then is).

Other deviations from bible § 11.3:

- `Figure.dim` is a callable int: ManimGX keeps the point dimension (3) in `Mobject.dim`, so
  `fig.dim(0.5)` dims the figure while ManimGX still reads `fig.dim == 3`.
- An Isosceles' eye shrinks with his base (core 0.4 of the base, from 0.015 to 0.035 u): the
  eye of bible § 1.3 (0.07 u across) is wider than a soldier's base (0.045 u) and would stick
  out of the needle at CLOSE. From 8° up (servants, the better police, the Grandfather) it
  is unchanged.
- A Woman's gradient frame is her pivot ring (radius half her length plus her eye and a
  margin) rather than a separate invisible circle of half her length, which ManimGX would
  draw; her gradient stops are placed for that radius, so the ramp still runs exactly from
  her back to her front at every heading (tested). A lite Woman has two glow bands
  (`style.WOMAN_GLOW_LITE`, 14 px at 0.06 and 6 px at 0.14, after `GLOW_LITE`).
- Two motions of one figure in one play compose by adding their displacements (ManimGX's
  compositor); chain them in separate plays, or give `walk` a path (one tween).
- `Figure` adds `centroid()`, `radius()`, and, on a Woman, `back()`; `Isosceles.angle_to`
  opens or closes a brain over generations (§ 3 to § 5) as one tween; `Crowd.restroke`
  restrokes its members (a crowd is styled); `Irregular.wandering` builds the Irregular Circle
  of § 9 (its radius wanders by ±6 % in the second and third
  harmonics, since a first harmonic only moves a circle's center); `Crowd.mill` sways its
  Women (`sway="tick"`, as ladies in the street do, bible § 2.7).
- A Section fades over the last 0.03 u of height before |h| = R, so the point it shrinks to
  does not vanish in a single frame.
- Sound follows `docs/sound.md` (Appendix C, ruling 1): the cue sheet places taps, snaps, and the
  Peace-cry hum with `ScoreMixin`, so `feel`, `feel_round`, `shatter`, and `peace_cry` carry a
  sound only when asked (`sound=True`, `hum=True`; skipped with a warning until the effect
  files exist).
- `Crowd.random` keeps 0.4 u between the figures' enclosing circles, not their centers.

Library pass 2 (December 26; docs/library.md § 7 is the scene authors' account):

- Reading when it begins (ruling 25). ManimGX begins every part of a batch-computed play at
  its start, so a tween that reads a figure it does not drive (speech rings from an eye, a turn
  toward a figure, a tear) keeps that figure among its keys until it begins (`_watching`):
  ManimGX then computes the play frame by frame, beginning the part at its own moment, exactly
  when that figure is moved earlier in the same play, and keeps the batch otherwise.
- The pivot ring's first point lies on the heading, and turns carry ring and body together, so
  a Woman's running sway (`Woman.swaying`, a per-frame updater turning her body about her
  front point but not her ring) is the angle between them, read from the geometry every tween,
  copy, and model of her carries: no state goes stale when ManimGX runs her updater on a copy
  during a walk, and her walks are planned from her pose without the sway (`_base_pose`).
- Behaviors that run across lines (`swaying`, `keep_facing`, `speaking`, and their ends) are
  instant animations (`_Instant`): not tweens, so the play they are in runs frame by frame and
  each begins at its cue; the updaters they start make every later play frame by frame too.
- A hypothetical figure's outline is cut into pieces of about 0.08 u (`_even_outline`), since
  ManimGX lays a dash pattern along a path's parameter, one unit per curve: so an Isosceles'
  base is not crowded with dashes and a reshaped side keeps even dashes. `vertices()` reads its
  corners through `_corner_ix`.
- `reshape`, `angle_to`, and `flex` carry every leaf (sides, stripes, glow copies, dashes) from
  the old corners to the new by side and fraction (`_remap`), then put the eye in its place and
  rebuild the pivot ring on the new centroid (`_move_corners`).
- `Look.scale` draws a figure small (s00's byline square): edge, glow, eye, and eye inset scale.
- An Isosceles' glow copies keep the edge's miter joints, as approved (ruling 30), though bible
  § 1.3 names round joints for glow layers: between about 12° and 45° (below that ManimGX bevels)
  the outer bands draw a faint spike 2 to 3 band widths past the apex, seen through `angle_to`
  sweeps. Round copies would remove it but change the approved soldier and servant visibly.
- Figures stay in their own plane: a leg of any motion keeps the figure's z, so a figure lying
  above the sheet in Space walks at its height and rises or sinks only by a shift.

Library pass 2, verification (December 26):

- ManimGX's takeover rule (a tween begun later on a figure stops the one moving it) is kept
  from breaking scripts. A look change (`eye_to`, `luster_to`, `look_to`, `shade_ends`, the eye
  a speech brightens) begun while another tween moves the figure waits and lands when that
  motion ends (`_LookTween`), so it never stops a walk. A figure's tween that met another
  (shared the figure, took it over, or was taken over) repaints the figure from its look when
  the last of them ends (`_settle`): a walk begun during a zoom's restroke or a look change no
  longer rests with the stale strokes, glow, or eye it carried. Shape tweens taken over keep
  their attributes (`angle`, `side`, `R`, `kind`) true to the shape they were left with.
- `feel`, `feel_round`, and `transfix` read both figures when they begin (watching the other
  figure, as `face` does); their contact, or blow, keeps the moment the call timed
  (`_Motion(sync=...)`, `_synced`), the approach waiting or hurrying to meet it, so the ring,
  the marker, the tap, and the victim's shatter stay in step after a walk earlier in the line.
  `feel(corner=None)` fixes the corner (nearest the feeler's front) when the call is written.
- `shatter` makes its fragments as they appear, from the figure as it then is (one tween of
  keyframes, `_Shards`); its `at` may be a function read then (`transfix` passes the entry
  point its charge planned).
- `Section.height()` follows the pass as drawn (its progress, recorded by its rate function),
  also inside a group a line stretches to its words; `pass_to` at a speed times itself from
  the height the pass written before it ends at, so passes in a `Succession` keep the speed.
- A sway's clock starts when her updater first runs (`_Sway`): `swaying` begun with her
  `appear()` or a walk ramps in after it rather than jumping in at full swing.
"""

from __future__ import annotations

import math
import warnings
import weakref
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from functools import partial
from typing import Any, Protocol, Self

import manimgx as m
import numpy as np
from manimgx.animation import clock
from manimgx.drawing.geometry import Path
from manimgx.mobjects.shapes import dash_pattern

from flatland import style as st
from flatland.style import EDGE, EYE, GLOW_COLORS, STONE, Shot, Z

WALK, STROLL, HURRY, MARCH, MILL = 1.0, 0.6, 2.0, 1.4, 0.4  # u/s (bible § 2.7)
TURN, MIN_TURN = np.pi / 2, 0.4  # rad/s, s
GLIDE = 0.5  # u/s, the last half unit before contact (§ 5)
INSTANT = 1 / 30  # s: the run time of the instant animations that start or end behaviors
HYPOTHETICAL_PX = 1.5  # a hypothetical figure's dashed edge (bible § 1.2, § 1.4)
DASH_ON, DASH_OFF = 6.0, 6.0  # px
_PIECE = 0.08  # u: a hypothetical outline's pieces, so its dashes stay even on unequal sides
_ORIGIN = np.zeros(3)
_ZERO33 = np.zeros((3, 3))
_EDGE_RGB = np.array(EDGE.to_rgb(), dtype=float)
_NO_POINTS = np.zeros((0, 6))
_NO_POINTS.flags.writeable = False
_STOPS = 32  # gradient stops along a Woman


class Viewer(Protocol):
    """Whatever can look: a `Figure`, `sight.Eye`."""

    def eye_point(self) -> np.ndarray: ...

    @property
    def heading(self) -> float: ...


# ── small geometry ──────────────────────────────────────────────────────────────────────


def _u(angle: float) -> np.ndarray:
    return np.array([math.cos(angle), math.sin(angle), 0.0])


def _angle(v: np.ndarray) -> float:
    return math.atan2(float(v[1]), float(v[0]))


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return np.asarray(v, dtype=float) / n if n > 1e-12 else np.zeros(3)


def _wrap(a: float) -> float:
    """An angle in (-π, π]."""
    return -((-a + math.pi) % (2 * math.pi) - math.pi)


def _point(target: np.ndarray | m.Mobject) -> np.ndarray:
    if isinstance(target, Figure):
        return target.centroid()
    if isinstance(target, m.Mobject):
        return np.asarray(target.get_center(), dtype=float)
    q = np.asarray(target, dtype=float)
    return np.array([q[0], q[1], q[2] if len(q) > 2 else 0.0])


def _area_centroid(v: np.ndarray) -> np.ndarray:
    """The area centroid of a polygon (k, 3); the mean of its points if degenerate."""
    x, y = v[:, 0], v[:, 1]
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    cross = x * yn - xn * y
    area = cross.sum() / 2
    if abs(area) < 1e-12:
        return v.mean(axis=0)
    cx = ((x + xn) * cross).sum() / (6 * area)
    cy = ((y + yn) * cross).sum() / (6 * area)
    return np.array([cx, cy, 0.0])


def _rot2(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _smooth(t: float) -> float:
    return float(m.smooth(min(1.0, max(0.0, t))))


# ── the pivot ───────────────────────────────────────────────────────────────────────────


class PivotRing(m.Mobject):
    """An invisible ring of points on a figure's centroid.

    ManimGX draws only paths, point clouds, and meshes, so this plain mobject is never drawn;
    its points still count in the bounding box, whose center is then the centroid at every
    heading (the points are centrally symmetric).

    Its first point lies on the figure's heading when it is built, and turns, walks, and growth
    carry ring and body together, so the angle between them stays 0. Only a Woman's sway
    (`Woman.swaying`) turns her body and not the ring: the angle between them is then the
    sway at that moment, read from the geometry itself (`Figure._sway_offset`), which every
    tween, copy, and model of the figure carries along.

    Args:
        center: The centroid.
        radius: The ring's radius (it encloses the figure at every turn).
        count: How many points (even).
        phase: The angle of the first point (the figure's heading).
    """

    def __init__(self, center: np.ndarray, radius: float, count: int = 16,
                 phase: float = 0.0) -> None:
        super().__init__()
        a = phase + np.arange(count) * 2 * np.pi / count
        pts = np.column_stack([radius * np.cos(a), radius * np.sin(a), np.zeros(count)])
        self.set_points(pts + np.asarray(center, dtype=float))


# ── the look as data ────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Look:
    """What a figure's paint is computed from (replaced, never changed in place).

    Attributes:
        glow: The glow variant: "people", "gold", "pearl", or "iso".
        glow_color: A glow color in place of the variant's, or None.
        gain: Multiplies the glow's opacities (`set_glow`).
        luster: Posture and feeling (`set_luster`): the glow's opacities × (1 + 2(k − 1)).
        eye: The eye's brightness (`set_eye`).
        dim: How far the figure is dimmed (`dim`).
        visible: Multiplies every opacity (a Section out of the plane is 0).
        lite: Use the lite glow whatever the shot.
        shot_width: The frame width the strokes are set for.
        scale: Multiplies the edge, the glow, and the eye (a figure drawn small, s00).
        firm: Multiplies the edge's width (an outline setting, `flex(decay=True)`).
        shade: How far a Woman's two ends are shaded off (`Woman.shade_ends`, § 9).
        hypothetical: Drawn as bible § 1.4's hypothetical figure (`Figure.hypothetical`).
        hyp_eye: A hypothetical figure shows its eye as a small `STONE` dot.
    """

    glow: str = "people"
    glow_color: m.ManimColor | None = None
    gain: float = 1.0
    luster: float = 1.0
    eye: float = 1.0
    dim: float = 0.0
    visible: float = 1.0
    lite: bool = False
    shot_width: float = st.ROOM
    scale: float = 1.0
    firm: float = 1.0
    shade: float = 0.0
    hypothetical: bool = False
    hyp_eye: bool = False


def _dim_call(fig: Figure, amount: float = 0.5) -> Figure:
    return fig._set_dim(amount)


class _Dim(int):
    """`Figure.dim`: the int 3 that ManimGX reads as the points' dimension, and a method that
    dims the figure (the contract's name meets ManimGX's attribute). `__func__` lets
    `.animate.dim(k)` record it as a method (s13.018's `square.animate(run_time=1.0).dim(0.3)`),
    as `lineland.Linelander.dim` does."""

    _figure: Figure

    def __new__(cls, figure: Figure) -> _Dim:
        obj = int.__new__(cls, 3)
        obj._figure = figure
        return obj

    def __call__(self, amount: float = 0.5) -> Figure:
        return self._figure._set_dim(amount)

    @property
    def __func__(self) -> Callable[..., Figure]:
        return _dim_call

    def __deepcopy__(self, memo: dict[int, Any]) -> int:
        return 3

    def __reduce__(self) -> tuple[type, tuple[int]]:
        return (int, (3,))


class _DimSlot:
    """A data descriptor: reading gives a `_Dim`, writing (ManimGX sets 3) is checked."""

    def __get__(self, obj: Figure | None, owner: type) -> Any:
        if obj is None:
            return self
        return _Dim(obj)

    def __set__(self, obj: Figure, value: int) -> None:
        if int(value) != 3:
            raise ValueError("a figure's points are 3-vectors")


# ── motion as one tween ─────────────────────────────────────────────────────────────────


@dataclass(frozen=True, eq=False)
class _Track(Path):
    """A rigid motion as a ManimGX path: each point goes to R(θ(α))·p + k(α).

    `fn(alpha)` gives (θ, k). ManimGX evaluates a path through its coefficients, in the batch
    mixer and frame by frame alike, so the motion is exact at every frame.
    """

    fn: Callable[[float], tuple[float, np.ndarray]] | None = None
    memo: dict[float, tuple[np.ndarray, np.ndarray, np.ndarray]] = field(
        default_factory=dict, repr=False
    )

    def coefficients(self, alpha: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        key = round(float(alpha), 12)
        got = self.memo.get(key)
        if got is None:
            assert self.fn is not None
            theta, k = self.fn(float(alpha))
            got = (_rot2(theta), _ZERO33, np.asarray(k, dtype=float))
            if len(self.memo) < 8192:
                self.memo[key] = got
        return got


class _Choreo:
    """A figure's motion planned as phases: each gives (centroid, heading) at a local time."""

    def __init__(self, c: np.ndarray, h: float) -> None:
        self.c0, self.h0 = np.array(c, dtype=float), float(h)
        self.c, self.h = self.c0.copy(), self.h0
        self.phases: list[tuple[float, float, Callable[[float], tuple[np.ndarray, float]]]] = []
        self.duration = 0.0
        self.marks: dict[str, float] = {}

    def _add(self, T: float, pose: Callable[[float], tuple[np.ndarray, float]]) -> None:
        if T > 0:
            self.phases.append((self.duration, T, pose))
            self.duration += T

    def mark(self, name: str) -> None:
        self.marks[name] = self.duration

    def hold(self, T: float) -> _Choreo:
        c, h = self.c.copy(), self.h
        self._add(T, lambda t: (c, h))
        return self

    def turn_to(self, h1: float, speed: float = TURN, run_time: float | None = None) -> _Choreo:
        d = _wrap(h1 - self.h)
        if abs(d) < 1e-4:
            return self
        T = run_time if run_time is not None else max(MIN_TURN, abs(d) / speed)
        c, h0 = self.c.copy(), self.h
        self._add(T, lambda t: (c, h0 + d * _smooth(t / T)))
        self.h = h0 + d
        return self

    def move_to(
        self,
        c1: np.ndarray,
        speed: float = WALK,
        *,
        profile: str = "auto",
        run_time: float | None = None,
        sway: Callable[[float], float] | None = None,
        half: float = 0.0,
    ) -> _Choreo:
        """A straight leg at `speed`: smooth under 2 u, linear with 0.3 s ease ends otherwise
        (bible § 11.3); "linear" glides at constant speed. With `sway` (radians as a function
        of the leg's own time) the front point keeps its course and the back swings. A leg
        stays in the figure's own plane (a figure lying above the sheet in Space keeps its
        height; it rises or sinks only by a shift along z)."""
        c0 = self.c.copy()
        c1 = np.array(c1, dtype=float)
        c1[2] = c0[2]
        D = float(np.linalg.norm(c1[:2] - c0[:2]))
        if D < 1e-6:
            return self
        if profile == "auto":
            profile = "smooth" if D < 2.0 else "trapezoid"
        ramp = 0.3
        if run_time is not None:
            T = run_time
        elif profile == "trapezoid":
            T = D / speed + ramp
        else:
            T = D / speed
        if profile == "trapezoid":
            r = min(ramp, T / 2)
            v = D / (T - r)

            def s(t: float) -> float:
                if t <= r:
                    return v * t * t / (2 * r)
                if t >= T - r:
                    q = T - t
                    return D - v * q * q / (2 * r)
                return v * r / 2 + v * (t - r)
        elif profile == "linear":

            def s(t: float) -> float:
                return D * min(1.0, max(0.0, t / T))
        else:

            def s(t: float) -> float:
                return D * _smooth(t / T)

        e = (c1 - c0) / D
        h = self.h
        if sway is None:
            self._add(T, lambda t: (c0 + e * s(t), h))
        else:
            front0 = c0 + half * _u(h)

            def pose(t: float) -> tuple[np.ndarray, float]:
                hh = h + sway(t)
                return front0 + e * s(t) - half * _u(hh), hh

            self._add(T, pose)
        self.c = c1
        return self

    def sway_hold(self, T: float, sway: Callable[[float], float], half: float) -> _Choreo:
        """Stand and sway: the front point stays, the back swings about it."""
        h = self.h
        front = self.c + half * _u(h)
        self._add(T, lambda t: (front - half * _u(h + sway(t)), h + sway(t)))
        return self

    def orbit(self, center: np.ndarray, sweep: float, T: float) -> _Choreo:
        """Turn rigidly about `center` through `sweep` (feeling round a Circle, § 16)."""
        center = np.array(center, dtype=float)
        rel = self.c - center
        h0 = self.h

        def pose(t: float) -> tuple[np.ndarray, float]:
            a = sweep * _ramped(t / T)
            return center + _rot2(a) @ rel, h0 + a

        self._add(T, pose)
        self.c = center + _rot2(sweep) @ rel
        self.h = h0 + sweep
        return self

    def pose(self, t: float) -> tuple[np.ndarray, float]:
        for start, T, f in self.phases:
            if t <= start + T:
                return f(max(0.0, t - start))
        if self.phases:
            start, T, f = self.phases[-1]
            return f(T)
        return self.c0, self.h0


def _ramped(x: float) -> float:
    """Constant speed with short eased ends (10 % each)."""
    x = min(1.0, max(0.0, x))
    r = 0.1
    v = 1.0 / (1.0 - r)
    if x <= r:
        return v * x * x / (2 * r)
    if x >= 1 - r:
        q = 1 - x
        return 1 - v * q * q / (2 * r)
    return v * r / 2 + v * (x - r)


class _Motion(m.Transform):
    """One tween that carries a figure through a planned motion (see the module doc).

    `plan(figure)` returns a `_Choreo`; it is called when the animation is made (for its run
    time) and again when it begins, from the figure as it is then, so motions chain.
    `watch` names other mobjects the plan reads (a figure faced): until the tween begins they
    stand among its keys, so ManimGX computes the play frame by frame, and begins the tween
    at its own moment, whenever one of them is moved earlier in the same play (`_watching`).
    `sync` names marks whose times, as the plan made when the call was written has them, the
    plan made when it begins keeps (`_synced`): the parts timed by them stay in step.
    """

    def __init__(
        self,
        figure: Figure,
        plan: Callable[[Figure], _Choreo],
        *,
        keyed: bool = False,
        watch: Sequence[m.Mobject] = (),
        sync: Sequence[str] = (),
        **options: Any,
    ) -> None:
        self._plan, self._keyed, self._fn = plan, keyed, None
        choreo = plan(figure)
        self.marks = dict(choreo.marks)
        self._span, self._sync = float(choreo.duration), tuple(sync)
        options.setdefault("run_time", max(choreo.duration, 1e-3))
        options.setdefault("rate_func", m.linear)
        super().__init__(figure, path_func=Path(), keys=(None, *_watching(watch), self._final),
                         **options)

    @property
    def motion(self) -> None:  # composes through its path, not as a straight move
        return None

    def begin(self) -> None:
        self.took_over = _moving(self.mobject, self._scene)  # it will stop another (`_settle`)
        choreo = self._plan(self.mobject)
        c0, h0, D = choreo.c0, choreo.h0, max(choreo.duration, 1e-9)
        when = _synced(self._span, self.marks, choreo, self._sync)

        def fn(alpha: float) -> tuple[float, np.ndarray]:
            c, h = choreo.pose(when(alpha))
            d = h - h0
            return d, np.asarray(c, dtype=float) - _rot2(d) @ c0

        self._fn = fn
        if self._keyed:
            reach = max(0.05, float(np.linalg.norm(self.mobject.front() - c0)))
            tol = max(0.0015, st.shot().u(0.5))  # half a master pixel
            # a turn between keys cuts the chord: reach·(1 − cos(turn / 2)) within tol
            turn = min(math.radians(20.0), 2 * math.acos(max(-1.0, 1.0 - tol / reach)))
            span = max(D, self._span) if self._sync else D
            taus = _key_times(fn, span, reach, c0, tol=tol, max_turn=turn)
            self.keys = (None, *(partial(self._at, t) for t in taus[1:]))
            self.path_func = Path()
            self.rate_func = _through(taus)
        else:
            self.keys = (None, self._final)
            self.path_func = _Track(fn=fn)
        super().begin()

    def finish(self) -> None:
        super().finish()
        _settle(self.mobject, self)

    def _final(self, copy: m.Mobject) -> m.Mobject:
        if self._fn is None:  # tried once when made: the plan's end
            choreo = self._plan(self.mobject)
            c, h = choreo.pose(choreo.duration)
            d = h - choreo.h0
            return _place(copy, d, np.asarray(c) - _rot2(d) @ choreo.c0)
        return self._at(1.0, copy)

    def _at(self, alpha: float, copy: m.Mobject) -> m.Mobject:
        # the motion turns the copy ManimGX runs the figure's updaters on about the motion's
        # start, so a move an updater adds meanwhile turns with it (`lineland` turns a rider's
        # ride back for this, `_ride_copy`)
        assert self._fn is not None
        d, k = self._fn(alpha)
        return _place(copy, d, k)


def _key_times(fn: Callable[[float], tuple[float, np.ndarray]], duration: float,
               reach: float, c0: np.ndarray, tol: float = 0.004,
               max_turn: float = math.radians(10.0)) -> np.ndarray:
    """Where a keyed motion needs keyframes, as fractions of its run (0 and 1 included).

    The motion is sampled at 30 Hz and the fewest samples are kept such that straight lines
    between them stay within `tol` units of every sample (the heading's error counted at the
    figure's reach; the caller passes half a master pixel of the current shot) and no
    interval turns by more than `max_turn`: so a hold or a straight glide needs two keys, a
    turn one every 10°, a sway a few per swing.
    """
    n = max(2, math.ceil(duration * 30))
    taus = np.linspace(0.0, 1.0, n + 1)
    poses = [fn(float(t)) for t in taus]
    ang = np.array([a for a, _ in poses])
    # where the centroid is: R(a)·c0 + k
    pos = np.array([(_rot2(a) @ c0 + np.asarray(k, dtype=float))[:2] for a, k in poses])
    keep = [0]
    i = 0
    while i < n:
        j = i + 1
        while j < n:
            cand = j + 1
            if abs(ang[cand] - ang[i]) > max_turn:
                break
            mid = np.arange(i + 1, cand)
            w = (taus[mid] - taus[i]) / (taus[cand] - taus[i])
            da = ang[i] + w * (ang[cand] - ang[i]) - ang[mid]
            dp = pos[i] + w[:, None] * (pos[cand] - pos[i]) - pos[mid]
            if np.max(np.hypot(dp[:, 0], dp[:, 1]) + reach * np.abs(da)) > tol:
                break
            j = cand
        keep.append(j)
        i = j
    return taus[keep]


def _through(taus: np.ndarray) -> Callable[[float], float]:
    """A rate function that reaches keyframe k of len(taus) - 1 at time taus[k] (linear in
    between): keyframes are evenly spaced in progress, so this places them in time."""
    progress = np.linspace(0.0, 1.0, len(taus))

    def rate(t: float) -> float:
        return float(np.interp(t, taus, progress))

    return rate


def _place(mob: m.Mobject, angle: float, k: np.ndarray) -> m.Mobject:
    """p → R(angle)·p + k, applied to a mobject."""
    if abs(angle) > 1e-12:
        mob.rotate(angle, about_point=_ORIGIN)
    if np.any(np.abs(k) > 1e-12):
        mob.shift(k)
    return mob


def _watching(watch: Sequence[m.Mobject]) -> tuple[m.Mobject, ...]:
    """The mobjects a tween reads when it begins, to stand among its keys until then.

    ManimGX computes a play in one batch only if nothing a part reads when it begins can
    change before its window opens, and it checks that against the parts' keys (a tween
    whose key another tween moves earlier makes the play go frame by frame, each part then
    beginning at its own moment). A tween that reads a figure it does not drive (rings from
    an eye, a turn toward someone) shows that figure among its keys until it begins, and
    replaces them with its real keys then: so it reads the figure when it begins, as the
    director's ruling 25 asks, at no cost when nothing moves the figure first.
    """
    return tuple(w for w in watch if isinstance(w, m.Mobject))


def _compositor(scene: m.Scene | None) -> Any:
    """The play's compositor (ManimGX's record of which tweens drive which leaf), or None."""
    return None if scene is None else getattr(scene, "compositor", None)


def _moving(fig: m.Mobject, scene: m.Scene | None) -> bool:
    """Whether another tween of the play running is moving `fig` now: a tween that began
    since it would take the figure over and stop it (ManimGX's rule), so a look change that
    begins then waits instead (`_LookTween`)."""
    comp = _compositor(scene)
    if comp is None:
        return False
    try:
        leaves, finished = comp.leaves, comp.finished
        for leaf in fig.family_members_with_points():
            entry = leaves.get(id(leaf))
            if entry is None or entry.found(leaf):
                continue
            if any(id(part.tween) not in finished for part in entry.parts):
                return True
    except AttributeError:  # another ManimGX: never wait
        return False
    return False


def _settle(fig: Figure, tween: m.Animation) -> None:
    """Repaint a figure from its look as `tween` ends, if the tween met another one on the
    figure (they shared it, or one took it over from the other, ManimGX's rule) and no
    tween of the play still drives it or has a change pending on it: a tween that took the
    figure over carries the paint the other had left (a zoom's restroke, a look change), so
    the figure would rest with strokes, glow, or eye its look no longer says. A tween that
    ran alone leaves the figure as it found it, paint and all, and is left be."""
    met = (bool(getattr(tween, "shared", ())) or getattr(tween, "took_over", False)
           or getattr(tween, "waited", False) or fig.__dict__.get("_stale", False))
    if not met:
        return
    scene = getattr(tween, "_scene", None)
    comp = _compositor(scene)
    if comp is not None:
        try:
            leaves, finished = comp.leaves, comp.finished
            ids = {id(leaf) for leaf in fig.family_members_with_points()}
            busy = any(entry is not None and any(part.tween is not tween
                                                 and id(part.tween) not in finished
                                                 for part in entry.parts)
                       for entry in (leaves.get(i) for i in ids))
            # a tween another took the figure over from, still running: its change lands as
            # it ends (a look change settles then, a zoom's restroke repaints then)
            stack = [getattr(scene, "_animation", None)]
            while stack and not busy:
                a = stack.pop()
                if a is None:
                    continue
                stack.extend(getattr(a, "animations", ()))
                busy = (a is not tween and isinstance(a, m.Transform) and id(a) not in finished
                        and not ids.isdisjoint(getattr(a, "shared", ())))
            if busy:  # the last of them to end repaints it
                fig.__dict__["_stale"] = True
                return
        except AttributeError:
            pass
    fig._apply_look()


def _synced(span: float, marks: dict[str, float], choreo: _Choreo, names: Sequence[str]
            ) -> Callable[[float], float]:
    """A motion's clock, alpha → the plan's own time, keeping the named marks where the plan
    made when the call was written had them (`span` seconds long, `marks` in it): the parts
    timed by those marks (a contact ring, a tap, a victim's shatter) then meet the motion
    planned when it begins. Between marks a shorter stretch waits first and then goes at its
    own pace; a longer one is hurried. Without names, the plan is scaled to the run."""
    D = choreo.duration
    if not names or span <= 1e-9:
        return lambda alpha: alpha * D
    anchors = [(0.0, 0.0)]
    for name in names:
        if name in marks and name in choreo.marks:
            a, b = float(marks[name]), float(choreo.marks[name])
            if a >= anchors[-1][0] and b >= anchors[-1][1]:
                anchors.append((a, b))
    anchors.append((max(span, anchors[-1][0]), max(D, anchors[-1][1])))
    for (a0, b0), (a1, b1) in zip(anchors, anchors[1:], strict=False):
        if a1 - a0 < 1e-9 < b1 - b0:  # nothing to hold a stretch in: scale instead
            return lambda alpha: alpha * D

    def clock(alpha: float) -> float:
        tau = min(max(float(alpha), 0.0), 1.0) * span
        for (a0, b0), (a1, b1) in zip(anchors, anchors[1:], strict=False):
            if tau <= a1 + 1e-12:
                la, lb = a1 - a0, b1 - b0
                if la <= 1e-12:
                    return b1
                if lb <= la:  # wait, then at the plan's own pace
                    return b0 + max(0.0, (tau - a0) - (la - lb))
                return b0 + (tau - a0) * lb / la
        return D

    return clock


class _Ring(m.Transform):
    """A ring that grows from r0 to r1 and fades from `alpha` to 0 (introduced, removed).

    Its center is read when it begins: `source()` gives it (a point, or a figure's eye point
    then). `watch` are the mobjects `source` reads (see `_watching`).
    """

    def __init__(self, source: Callable[[], np.ndarray], r0: float, r1: float, alpha: float,
                 color: m.ManimColor, run_time: float, *, px: float = 1.5,
                 rate: Callable[[float], float] = m.rush_from, z: int = Z.UNDER,
                 watch: Sequence[m.Mobject] = ()) -> None:
        self.source, self.r0, self.r1 = source, float(r0), float(r1)
        ring = m.Circle(radius=self.r0)
        ring.set_fill(opacity=0).set_stroke(color, width=st.shot().sw(px), opacity=alpha)
        ring.set_z_index(z)
        keys = _watching(watch) or (ring.copy(),)
        super().__init__(ring, keys=(None, *keys), run_time=run_time, rate_func=rate,
                         introducer=True, remover=True)

    def begin(self) -> None:
        at = np.asarray(self.source(), dtype=float)
        ring = self.mobject
        pts = ring.points
        ring.shift(at - (pts[0] + pts[len(pts) // 2]) / 2)  # a circle's opposite points
        end = ring.copy().scale(self.r1 / self.r0, about_point=at)
        end.set_stroke(opacity=0.0)
        self.keys = (None, end)
        super().begin()


class _LookTween(m.Transform):
    """A change of a figure's look (`eye_to`, `luster_to`, `look_to`, `shade_ends`, the eye
    a speech brightens) as one tween, its changes merged into the figure's look when it ends.

    Begun while another tween of the play is moving the figure, it would take the figure
    over and stop the motion (ManimGX's rule): it waits instead, and the change lands when
    the motion ends (`_settle`). With `raise_eye` it only brightens the eye to its value,
    never dims it, and does nothing to an eye already that bright when it begins.
    """

    def __init__(self, fig: Figure, changes: dict[str, float], run_time: float, *,
                 raise_eye: bool = False) -> None:
        self.fig, self.changes, self.raise_eye = fig, dict(changes), raise_eye
        self.waited = False  # it began while the figure moved: the change lands later
        self.idle = False  # nothing to change
        self._probe1: np.ndarray | None = None
        super().__init__(fig, path_func=Path(), keys=(None, self._final), run_time=run_time)

    def _target(self, look: Look) -> dict[str, float]:
        if self.raise_eye:
            return {"eye": max(look.eye, self.changes["eye"])}
        return self.changes

    def _final(self, copy: Figure) -> Figure:
        out = copy._set_look(**self._target(copy.look))
        self._probe1 = _paint_probe(out)
        return out

    def begin(self) -> None:
        fig = self.fig
        self.idle = self.raise_eye and fig.look.eye >= self.changes["eye"]
        self.waited = not self.idle and _moving(fig, self._scene)
        if self.idle or self.waited:  # drive nothing: a figure's motion goes on
            self._mobject = m.Mobject()
            self.keys = (None,)
        look0, probe0 = fig.look, _paint_probe(fig)
        super().begin()
        target = self._target(look0)
        if (not self.idle and not self.waited and self._probe1 is not None
                and probe0 is not None and ("luster" in target or "shade" in target)):
            # what the strip reads while the paint goes from one look to the other (`_shown`);
            # ids, not objects, so a copy made meanwhile neither copies the tween nor uses it
            fig.__dict__["_look_span"] = (look0, replace(look0, **target), probe0,
                                          self._probe1, id(self), id(fig))

    def finish(self) -> None:
        fig = self.fig
        if not self.idle:
            fig.look = replace(fig.look, **self._target(fig.look))
        span = fig.__dict__.get("_look_span")
        if span is not None and span[4] == id(self):
            del fig.__dict__["_look_span"]
        super().finish()
        if not self.idle:
            _settle(fig, self)


def _unfade_ring(fig: Figure) -> None:
    """Put the pivot ring's stroke opacity back to 1 (the ring is never drawn), since a repaint
    from the look (`_apply_look`) shows the figure at full strength, whatever a fade taken over by
    another tween had left of it, and `Figure._shown_opacity` reads the fade from the ring."""
    try:
        ring = fig.submobjects[3]
        rows = np.asarray(ring.stroke_rgbas, dtype=float)
    except (AttributeError, IndexError, TypeError, ValueError):
        return
    if len(rows) and bool((rows[:, 3] != 1.0).any()):
        rows = rows.copy()
        rows[:, 3] = 1.0
        ring.stroke_rgbas = rows


def _paint_probe(fig: Figure) -> np.ndarray | None:
    """The opacities a figure's paint shows now along its first side stroke and its first
    glow band (a Woman's stops included): what a look tween changes frame by frame, from
    which `Figure._shown` reads how far the tween has come. None if it cannot be read."""
    try:
        leaf = fig._piece_leaves()[0]
        parts = [np.asarray(leaf.stroke_rgbas, dtype=float)[:, 3]]
        auras = fig.submobjects[0].submobjects
        if auras:
            parts.append(np.asarray(auras[0].stroke_rgbas, dtype=float)[:, 3])
        return np.concatenate(parts)
    except (AttributeError, IndexError, TypeError, ValueError):
        return None


class _Appear(m.FadeIn):
    """`Figure.appear`: a fade in that repaints the figure from its look when it ends if a
    tween begun meanwhile took the figure over and has ended (`_settle`)."""

    def finish(self) -> None:
        super().finish()
        if isinstance(self.mobject, Figure):
            _settle(self.mobject, self)


class _RimMarker(m.Transform):
    """`feel_round`'s contact point: a dot that travels the rim with the touch, from where
    the touch is as the feeler's motion planned it when it began (`rim`: C, r, a0)."""

    def __init__(self, rim: dict[str, Any], sweep: float, run_time: float) -> None:
        self.rim, self.sweep = rim, float(sweep)
        dot = m.Dot(radius=0.022).set_fill(EYE, opacity=0.9)
        dot.set_stroke(EDGE, width=200 * 0.04, opacity=0.25).set_z_index(Z.OVER)
        super().__init__(dot, path_func=Path(), keys=(None, dot.copy()), run_time=run_time,
                         rate_func=m.linear, introducer=True, remover=True)

    def begin(self) -> None:
        C, r, a0, sweep = self.rim["C"], self.rim["r"], self.rim["a0"], self.sweep
        dot = self.mobject
        pts = dot.points
        dot.shift(C + r * _u(a0) - (pts[0] + pts[len(pts) // 2]) / 2)

        def orbit_fn(alpha: float) -> tuple[float, np.ndarray]:
            a = sweep * _ramped(alpha)
            return a, C - _rot2(a) @ C

        self.keys = (None, _place(dot.copy(), sweep, C - _rot2(sweep) @ C))
        self.path_func = _Track(fn=orbit_fn)
        super().begin()


def _ring(at: np.ndarray, r0: float, r1: float, alpha: float, color: m.ManimColor,
          run_time: float, px: float = 1.5, rate: Callable[[float], float] = m.rush_from,
          z: int = Z.UNDER) -> m.Transform:
    """A ring at a fixed point that grows from r0 to r1 and fades from `alpha` to 0."""
    q = np.asarray(at, dtype=float).copy()
    return _Ring(lambda: q, r0, r1, alpha, color, run_time, px=px, rate=rate, z=z)


class _EyeSource:
    """Where a figure's rings start: its eye point when the first ring begins, shared by the
    rings that follow it (bible § 2.7: all from the eye as the speech starts)."""

    def __init__(self, figure: Figure) -> None:
        self.figure = figure
        self.at: np.ndarray | None = None

    def first(self) -> np.ndarray:
        self.at = self.figure.eye_point()
        return self.at

    def later(self) -> np.ndarray:
        return self.at if self.at is not None else self.first()


class _Instant(m.Animation):
    """An animation that acts once, when it begins (it starts or ends a behavior, an
    updater): not a tween, so a play holding it is computed frame by frame and it begins at
    its own moment, as a cue animation of `line()` must.

    Args:
        act: What it does, called with the scene (or None) when it begins.
        mobject: A mobject it brings into the scene as it begins, or None.
    """

    def __init__(self, act: Callable[[m.Scene | None], None],
                 mobject: m.Mobject | None = None) -> None:
        self.act = act
        super().__init__(mobject, run_time=INSTANT, rate_func=m.linear,
                         introducer=mobject is not None, suspend_mobject_updating=False)

    def begin(self) -> None:
        super().begin()
        self.act(self._scene)


def _sound(make: Callable[[], m.Sound]) -> m.Sound | None:
    """A sound from flatland.sfx, or None (with a warning) if it cannot be made yet: the
    module is missing, or its effect files are not rendered (tools/render_score.py)."""
    try:
        return make()
    except (ImportError, AttributeError, FileNotFoundError) as err:
        warnings.warn(f"no sound: {err}", stacklevel=3)
        return None


# ── sway patterns (bible § 2.7) ─────────────────────────────────────────────────────────

SWAYS = {"tick": (1.0, 8.0), "undulation": (0.6, 10.0), "copy": (1.0, 7.0)}
"""Sway styles: (frequency in Hz, amplitude in degrees)."""


def sway_curve(style: str, duration: float, amplitude: float | None = None,
               seed: int = 0) -> Callable[[float], float]:
    """A Woman's back-sway in radians as a function of time, 0 at both ends (§ 4).

    `tick`: linear swings with a sharp turn at each end, 1 Hz, ±8°. `undulation`: a 0.6 Hz
    sine at ±10° whose amplitude breathes ±30 % at 0.15 Hz. `copy`: `tick` at ±7° with 10 %
    timing jitter. The frequency is nudged so a whole number of half swings fits.

    Args:
        style: "tick", "undulation", or "copy".
        duration: Seconds.
        amplitude: Degrees, in place of the style's.
        seed: The jitter's seed (`copy`).

    Returns:
        A function of seconds from 0 to `duration`.
    """
    if style not in SWAYS:
        raise ValueError(f"sway style must be one of {', '.join(SWAYS)}, not {style!r}")
    freq, amp_deg = SWAYS[style]
    amp = math.radians(amp_deg if amplitude is None else amplitude)
    if duration <= 0:
        return lambda t: 0.0
    halves = max(1, round(2 * duration * freq))
    f = halves / (2 * duration)
    if style == "undulation":
        return lambda t: amp * (1 + 0.3 * math.sin(2 * math.pi * 0.15 * t)) * math.sin(
            2 * math.pi * f * t)
    if style == "copy":
        rng = np.random.default_rng(seed)
        phase = float(rng.uniform(0, 2 * math.pi))
        k = 0.1 / (2 * math.pi * 0.37)

        def warp(t: float) -> float:
            return t + k * (math.sin(2 * math.pi * 0.37 * t + phase) - math.sin(phase))

        span = warp(duration)
        f = halves / (2 * span)
        return lambda t: amp * (2 / math.pi) * math.asin(math.sin(2 * math.pi * f * warp(t)))
    return lambda t: amp * (2 / math.pi) * math.asin(math.sin(2 * math.pi * f * t))


def _sway_wave(style: str, amplitude: float | None = None,
               seed: int = 0) -> Callable[[float], float]:
    """A Woman's back-sway in radians as a function of time from its start, with no end: the
    styles of `sway_curve` at their own frequencies (`Woman.swaying` runs it as long as she
    stands in public)."""
    if style not in SWAYS:
        raise ValueError(f"sway style must be one of {', '.join(SWAYS)}, not {style!r}")
    freq, amp_deg = SWAYS[style]
    amp = math.radians(amp_deg if amplitude is None else amplitude)
    if style == "undulation":
        return lambda t: amp * (1 + 0.3 * math.sin(2 * math.pi * 0.15 * t)) * math.sin(
            2 * math.pi * freq * t)
    if style == "copy":
        phase = float(np.random.default_rng(seed).uniform(0, 2 * math.pi))
        k = 0.1 / (2 * math.pi * 0.37)
        return lambda t: amp * (2 / math.pi) * math.asin(math.sin(2 * math.pi * freq * (
            t + k * (math.sin(2 * math.pi * 0.37 * t + phase) - math.sin(phase)))))
    return lambda t: amp * (2 / math.pi) * math.asin(math.sin(2 * math.pi * freq * t))


@dataclass
class _Sway:
    """A running sway's clock, shared by the figure and the copies ManimGX runs it on: the
    angle is a function of scene time alone, so a copy and the figure agree. It starts (and
    stops) when her updater first runs after the call: a tween begun with `swaying` (her
    `appear`, s04.035) holds her updater back until it ends, and the sway then ramps in
    rather than jumping in at full swing."""

    wave: Callable[[float], float]
    t0: float | None
    ramp: float
    stop: float | None = None
    ramp_out: float = 0.4
    carry: float = 0.0  # the angle she had when this sway took over from another
    stopping: bool = False  # `still` was called; `stop` is set when the updater next runs

    def angle(self, t: float) -> float:
        if self.t0 is None:
            self.t0 = t
        if self.stopping and self.stop is None:
            self.stop = t
        env = 1.0 if self.ramp <= 0 else _smooth((t - self.t0) / self.ramp)
        a = env * self.wave(t - self.t0) + (1.0 - env) * self.carry
        if self.stop is not None:
            a *= 0.0 if self.ramp_out <= 0 else 1.0 - _smooth((t - self.stop) / self.ramp_out)
        return a

    def done(self, t: float) -> bool:
        return self.stop is not None and t >= self.stop + self.ramp_out - 1e-9


def _behavior(fig: m.Mobject, name: str) -> Callable[..., Any] | None:
    """The updater of a running behavior ("sway", "facing") on a mobject, or None."""
    for u in fig.updaters:
        if getattr(u, "_flatland", None) == name:
            return u
    return None


def _scaled_eye(spec: tuple[float, float, float, float, float],
                scale: float) -> tuple[float, float, float, float, float]:
    """An eye's (core, halo, halo opacity, second halo, its opacity) with its radii scaled."""
    core, halo, a, halo2, a2 = spec
    return (core * scale, halo * scale, a, halo2 * scale, a2)


def _even_outline(corners: np.ndarray, closed: bool, piece: float
                  ) -> tuple[np.ndarray, np.ndarray]:
    """A polygon (or open polyline) as straight cubic pieces of nearly equal length.

    ManimGX lays a dash pattern along a path's parameter, one unit per curve, so dashes are
    even only where the curves are: each side is cut into round(length / piece) pieces.

    Returns:
        The path's points (4 per piece) and the index of each corner among the pieces.
    """
    k = len(corners)
    ends = range(k) if closed else range(k - 1)
    anchors: list[np.ndarray] = []
    ix: list[int] = []
    for i in ends:
        a, b = corners[i], corners[(i + 1) % k]
        n = max(1, round(float(np.linalg.norm(b - a)) / piece))
        ix.append(len(anchors))
        for j in range(n):
            anchors.append(a + (b - a) * j / n)
    if not closed:
        ix.append(len(anchors))
    anchors.append(corners[0] if closed else corners[-1])
    a = np.array(anchors[:-1])
    b = np.array(anchors[1:])
    pts = np.empty((4 * len(a), 3))
    pts[0::4], pts[1::4], pts[2::4], pts[3::4] = a, a + (b - a) / 3, a + 2 * (b - a) / 3, b
    return pts, np.array(ix, dtype=int)


def _remap(points: np.ndarray, old: np.ndarray, new: np.ndarray, closed: bool = True
           ) -> np.ndarray:
    """Carry points lying on a polygon's sides to the same places on another polygon's sides
    (each point keeps its side and its fraction along it): how a reshaped figure's every leaf
    (its sides, stripes, glow copies, and dashed pieces) follows its corners."""
    k = len(old)
    sides = range(k) if closed else range(k - 1)
    a = np.array([old[i] for i in sides])
    b = np.array([old[(i + 1) % k] for i in sides])
    na = np.array([new[i] for i in sides])
    nb = np.array([new[(i + 1) % k] for i in sides])
    ab = b - a
    L2 = np.maximum((ab[:, :2] ** 2).sum(axis=1), 1e-18)
    rel = points[:, None, :2] - a[None, :, :2]
    t = np.clip((rel * ab[None, :, :2]).sum(axis=2) / L2[None, :], 0.0, 1.0)
    near = a[None, :, :2] + t[..., None] * ab[None, :, :2]
    d = ((points[:, None, :2] - near) ** 2).sum(axis=2)
    side = np.argmin(d, axis=1)
    f = t[np.arange(len(points)), side][:, None]
    out = na[side] + f * (nb[side] - na[side])
    out[:, 2] = points[:, 2] + (out[:, 2] - (a[side, 2] + f[:, 0] * ab[side, 2]))
    return out


# ── the figure ──────────────────────────────────────────────────────────────────────────


class Figure(m.VGroup):
    """A Flatlander. Family: [0] glow (copies of the body), [1] body, [2] eye (one dot: core
    and halo), [3] pivot ring: an invisible ring on the centroid enclosing the figure, so the
    bounding-box center that move_to, get_center, Rotate, and .animate.rotate use is the
    centroid.

    Never call `set_opacity` on a figure; use `appear`, `vanish`, `dim`, or `fade`.

    Args:
        body: The outline, a path (closed for polygons and circles, a line for a Woman).
        eye_at: Where the eye sits; None for no eye.
        heading: Radians, from the centroid to the front.
        glow: The glow variant: "people", "gold", "pearl", or "iso".
        lite: Two glow bands instead of five (background figures in shots with updaters).
        title: "the Square": labels and the sight strip's label.
        z: The z-index (bible § 1.6).
        scale: Multiplies the edge, the glow, the eye, and its inset: a figure drawn small
            (the byline square of s00 at R 0.22 takes `scale=0.44`). 1 for every Flatlander.

    Attributes:
        title: The figure's name for labels.
        kind: "regular", "isosceles", "woman", "priest", "irregular", or "section".
    """

    kind: str = "regular"
    dim = _DimSlot()
    _edge_key = "edge"
    _joint = m.LineJointType.ROUND
    _closed = True
    _gradient = False
    _eye_spec: tuple[float, float, float, float, float] = (0.035, 0.07, 0.14, 0.0, 0.0)
    _pivot_count = 16
    _corner_ix: np.ndarray | None = None  # a hypothetical outline's corners among its anchors

    def __init__(
        self,
        body: m.VMobject,
        eye_at: np.ndarray | None,
        *,
        heading: float,
        glow: str = "people",
        lite: bool = False,
        title: str = "",
        z: int = Z.FIGURE,
        scale: float = 1.0,
    ) -> None:
        super().__init__()
        self.title = title
        self._pieces: list[m.ManimColor] | None = None
        self._painted_kind = ""
        if "_eye_spec" not in self.__dict__:
            self._eye_spec = _scaled_eye(type(self)._eye_spec, scale)
        body.set_fill(EDGE, opacity=0.05 if self._closed else 0.0)
        body.joint_type = self._joint
        if not self._closed:
            body.cap_style = m.CapStyleType.ROUND
        n_aura = self._aura_count(lite)
        auras = [body.copy().set_fill(opacity=0) for _ in range(n_aura)]
        eye = self._build_eye(eye_at) if eye_at is not None else None
        center = self._centroid_of(body)
        radius = self._reach(body, center, eye_at)
        pivot = PivotRing(center, radius / math.cos(math.pi / self._pivot_count),
                          self._pivot_count, phase=heading)
        if self._gradient:
            self._ring_radius = radius / math.cos(math.pi / self._pivot_count)
            for leaf in (body, *auras):
                leaf.gradient_frame = pivot
                leaf.set_sheen_direction(_u(heading))
        self.add(m.VGroup(*auras), body, m.VGroup(eye) if eye is not None else m.VGroup(),
                 pivot)
        kind = glow if glow in st.GLOW_GAINS else "people"
        color = None if glow in st.GLOW_GAINS else m.ManimColor(glow)
        self.look = Look(glow=kind, glow_color=color, lite=lite, shot_width=st.shot().width,
                         scale=float(scale))
        self.restroke(st.shot())
        self.set_z_index(z)

    # ── construction hooks ──────────────────────────────────────────────────────────────
    def _aura_count(self, lite: bool) -> int:
        return 1 if lite else 2

    @staticmethod
    def _centroid_of(body: m.VMobject) -> np.ndarray:
        pts = body.points
        anchors = pts[0::4]
        if len(anchors) >= 3:
            return _area_centroid(anchors)
        return pts.mean(axis=0)

    def _reach(self, body: m.VMobject, center: np.ndarray, eye_at: np.ndarray | None) -> float:
        r = float(np.max(np.linalg.norm(body.points - center, axis=1)))
        if eye_at is not None:
            r = max(r, float(np.linalg.norm(np.asarray(eye_at) - center)) + self._eye_spec[0])
        return r + 0.02

    def _build_eye(self, at: np.ndarray) -> m.VMobject:
        core = self._eye_spec[0]
        eye = m.Dot(np.asarray(at, dtype=float), radius=core)
        eye.set_fill(EYE, opacity=1.0).set_stroke(EYE, width=0, opacity=0)
        eye.set_stroke(EYE, width=0, opacity=0, background=True)
        return eye

    # ── pieces: one outline, or one stroke per side once painted ────────────────────────
    def _outline(self) -> m.VMobject:
        """The path that defines the figure's shape (the fill path once painted)."""
        body = self.submobjects[1]
        if self._pieces is None:
            return body
        return body.submobjects[0]

    def _fill_leaf(self) -> m.VMobject | None:
        if not self._closed:
            return None
        body = self.submobjects[1]
        return body if self._pieces is None else body.submobjects[0]

    def _piece_leaves(self) -> list[m.VMobject]:
        body = self.submobjects[1]
        if self._pieces is None:
            return [body]
        return body.submobjects[1:] if self._closed else list(body.submobjects)

    def _piece_auras(self) -> list[list[m.VMobject]]:
        auras = self.submobjects[0].submobjects
        k = len(auras) // max(1, len(self._piece_leaves()))
        return [auras[i * k:(i + 1) * k] for i in range(len(self._piece_leaves()))]

    def _eye_leaf(self) -> m.VMobject | None:
        group = self.submobjects[2].submobjects
        return group[0] if group else None

    # ── geometry ────────────────────────────────────────────────────────────────────────
    def centroid(self) -> np.ndarray:
        """The figure's centroid (its pivot), as a 3-vector."""
        pts = self.submobjects[3].points
        return (pts[0] + pts[len(pts) // 2]) / 2  # the ring is centrally symmetric

    @property
    def heading(self) -> float:
        """Radians, from the centroid to the front."""
        return _angle(self.front() - self.centroid())

    def front(self) -> np.ndarray:
        """The front vertex: the eye vertex, a Woman's front end, an Isosceles' apex."""
        return self._outline().points[0].copy()

    def eye_point(self) -> np.ndarray:
        """Where the eye is (a Woman's front point)."""
        eye = self._eye_leaf()
        if eye is None:
            return self.front()
        pts = eye.points
        return (pts[0] + pts[len(pts) // 2]) / 2  # a dot's opposite points

    def vertices(self) -> np.ndarray:
        """The corners, (k, 3), counterclockwise from the front vertex."""
        anchors = self._outline().points[0::4]
        if self._corner_ix is not None:
            anchors = anchors[self._corner_ix]
        return anchors.copy()

    def radius(self) -> float:
        """The radius of the circle on the centroid that encloses the figure."""
        return float(np.linalg.norm(self.submobjects[3].points[0] - self.centroid())) * math.cos(
            math.pi / self._pivot_count)

    def _ring_phase(self) -> float:
        """The angle of the pivot ring's first point about the centroid."""
        pts = self.submobjects[3].points
        return _angle(pts[0] - (pts[0] + pts[len(pts) // 2]) / 2)

    def _sway_offset(self) -> float:
        """How far the body is turned from the pivot ring: a Woman's sway at this moment
        (0 for every figure that does not sway; see `PivotRing`)."""
        return _wrap(self.heading - self._ring_phase())

    def _swaying(self) -> bool:
        return _behavior(self, "sway") is not None

    def _base_pose(self) -> tuple[np.ndarray, float]:
        """The centroid and heading without the sway a running `Woman.swaying` adds (the
        sway turns her about her front point): where her motions are planned from."""
        c, h = self.centroid(), self.heading
        if not self._swaying():
            return c, h
        off = self._sway_offset()
        f = self.front()
        return f + _rot2(-off) @ (c - f), h - off

    def _sides(self) -> list[tuple[np.ndarray, np.ndarray]]:
        v = self.vertices()
        return [(v[i], v[(i + 1) % len(v)]) for i in range(len(v))]

    # ── what a viewer sees (bible § 4.2) ────────────────────────────────────────────────
    def seen(self) -> Any:
        """What a viewer sees of the figure, as a `sight.Sightable` (nothing for a
        hypothetical figure, which is imagined: wrap it in `sight.Thing` to show it). A figure
        fading in or out is seen at the opacity it shows (`_shown_opacity`), over what lies
        behind it, so the strip fades with the plan (bible § 4, § 9)."""
        from flatland import sight

        segments, luminance, rgb, points = self._seen_arrays()
        a = self._shown_opacity()
        if a >= 1.0 or not (len(segments) or len(points)):
            return sight.Sightable(segments=segments, luminance=luminance, rgb=rgb, points=points)
        return sight.Sightable(segments=segments, luminance=luminance, rgb=rgb, points=points,
                               alpha=np.full(len(segments), a),
                               point_alpha=np.full(len(points), a),
                               group=np.zeros(len(segments), dtype=np.int64))

    def _seen_visible(self) -> float:
        """The look's visibility as the plan draws it now, from 0 to 1 (for a Section during a
        pass, at the height the pass has drawn him at)."""
        return min(1.0, max(0.0, float(self.look.visible)))

    def _shown_opacity(self) -> float:
        """How much of its full opacity the figure shows now, from 0 to 1, namely its visibility
        (`_seen_visible`) times what a fade has left of it. A fade (`appear`, `vanish`, a
        `FadeIn` or `FadeOut` of the figure or of a group holding it, `shatter`'s exit)
        scales every opacity of the figure, its pivot ring's too; the ring is never drawn and
        no look paints it (`_apply_look` only puts it back to 1, as it repaints the rest at
        full strength), so its stroke opacity is how far the fade has come, whatever the look
        does meanwhile (a dim, a luster, a shade)."""
        try:
            rows = self.submobjects[3].paint.stroke  # its stroke_rgbas, read cheaply
            fade = float(rows[0, 3]) if len(rows) == 1 else float(np.max(rows[:, 3]))
        except (AttributeError, IndexError, TypeError, ValueError):
            fade = 1.0
        return min(1.0, max(0.0, fade)) * self._seen_visible()

    def _shown(self) -> tuple[float, float]:
        """(luster, shade) as the figure shows them now. A look tween (`luster_to`, `look_to`,
        `shade_ends`) replaces `look` only when it ends; while it plays, how far its paint has
        come between the two looks is read from the paint itself (`_paint_probe`), so what
        the strip sees brightens or shades off with the plan, frame by frame."""
        lk = self.look
        span = self.__dict__.get("_look_span")
        if span is None or span[5] != id(self):  # none, or a copy's of its original's
            return lk.luster, lk.shade
        look0, look1, p0, p1, _, _ = span
        p = _paint_probe(self)
        if p is None or p.shape != p0.shape or p1.shape != p0.shape:
            return lk.luster, lk.shade
        d = p1 - p0
        dd = float(d @ d)
        if dd < 1e-12:  # the paint does not tell (no glow at this shot): the look as it is
            return lk.luster, lk.shade
        s = min(1.0, max(0.0, float((p - p0) @ d) / dd))
        return (look0.luster + s * (look1.luster - look0.luster),
                look0.shade + s * (look1.shade - look0.shade))

    def _seen_arrays(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """(segments (M, 2, 2), luminance (M, 2), rgb (M, 3), points (P, 6)) of § 4.2."""
        k = self._shown()[0]
        if self.look.hypothetical or self._seen_visible() <= 0:
            return np.zeros((0, 2, 2)), np.zeros((0, 2)), np.zeros((0, 3)), np.zeros((0, 6))
        if self._pieces is None:
            v = self._corners()
            n = len(v)
            seg = np.empty((n, 2, 2))
            seg[:, 0] = v
            seg[:-1, 1] = v[1:]
            seg[-1, 1] = v[0]
            rgb = np.empty((n, 3))
            rgb[:] = _EDGE_RGB
        else:  # each cubic of each side stroke is a chord: a side, or an arc's piece
            leaves = self._piece_leaves()
            pts = [leaf.points for leaf in leaves]
            n = sum(len(q) // 4 for q in pts)
            seg = np.empty((n, 2, 2))
            rgb = np.empty((n, 3))
            i = 0
            for q, color in zip(pts, self._piece_rgb(), strict=True):
                j = i + len(q) // 4
                seg[i:j, 0] = q[0::4, :2]
                seg[i:j, 1] = q[3::4, :2]
                rgb[i:j] = color
                i = j
        lum = np.empty((n, 2))
        lum.fill(k)
        return seg, lum, rgb, _NO_POINTS

    def _corners(self) -> np.ndarray:
        """The corners in the plane, (k, 2), counterclockwise from the front (a view)."""
        if self._corner_ix is not None:
            return self._outline().points[0::4, :2][self._corner_ix]
        return self._outline().points[0::4, :2]

    def _piece_rgb(self) -> np.ndarray:
        """The painted sides' colors as rows of floats, as each side's stroke shows them now
        (its last stop: a Woman's stops differ only in opacity), so what the strip sees
        follows a paint, an unpaint, a Bill, or a drain frame by frame (chroma records
        `_pieces` when its animation begins, before the paint has come)."""
        leaves = self._piece_leaves()
        if self._pieces is None or not leaves:
            return np.zeros((0, 3))
        try:
            rows = [np.asarray(leaf.stroke_rgbas, dtype=float)[-1, :3] for leaf in leaves]
            return np.array(rows, dtype=float).reshape(-1, 3)
        except (AttributeError, IndexError, ValueError):
            rows = [m.ManimColor(c).to_rgb() for c in self._pieces]
            return np.array(rows, dtype=float).reshape(-1, 3)

    # ── the look ────────────────────────────────────────────────────────────────────────
    def _bands(self, s: Shot) -> list[tuple[float, float]]:
        return st.glow_layers(self.look.glow, lite=self.look.lite, shot=s)

    def _glow_color(self) -> m.ManimColor:
        return self.look.glow_color or GLOW_COLORS[self.look.glow]

    def _apply_look(self) -> Self:
        self.__dict__.pop("_stale", None)  # its paint is its look's again (`_settle`)
        _unfade_ring(self)  # at full strength again, as the strip reads it (`_shown_opacity`)
        lk = self.look
        if lk.hypothetical:
            return self._apply_hypothetical()
        s = Shot(lk.shot_width)
        level = s.level
        vis = max(0.0, min(1.0, lk.visible))
        edge_w = s.sw(getattr(level, self._edge_key)) * lk.scale * lk.firm
        edge_a = max(0.0, 1.0 - 0.6 * lk.dim) * vis
        gain = lk.gain * max(0.0, 1.0 + 2.0 * (lk.luster - 1.0)) * max(0.0, 1.0 - lk.dim) * vis
        bands = [(w * lk.scale, min(1.0, a * gain)) for w, a in self._bands(s)]
        fill = self._fill_leaf()
        leaves = self._piece_leaves()
        if fill is not None and all(fill is not leaf for leaf in leaves):
            fill.set_fill(EDGE, opacity=0.05 * vis, family=False)
            fill.set_stroke(width=0, opacity=0, family=False)
            fill.set_stroke(width=0, opacity=0, background=True, family=False)
        elif fill is not None:
            fill.set_fill(EDGE, opacity=0.05 * vis, family=False)
        glow_c = self._glow_color()
        colors = [EDGE] if self._pieces is None else list(self._pieces)
        glows = [glow_c] if self._pieces is None else list(self._pieces)
        for leaf, auras, color, gcolor in zip(leaves, self._piece_auras(), colors, glows,
                                             strict=True):
            self._paint_piece(leaf, auras, color, gcolor, edge_w, edge_a, bands)
        self._paint_eye(level.eyes)
        return self

    def _paint_piece(self, leaf: m.VMobject, auras: list[m.VMobject], color: m.ManimColor,
                     gcolor: m.ManimColor, edge_w: float, edge_a: float,
                     bands: list[tuple[float, float]]) -> None:
        inner, pairs = st.glow_bands(bands, len(auras))
        leaf.set_stroke(color, width=edge_w, opacity=edge_a, family=False)
        leaf.set_stroke(gcolor, width=inner[0], opacity=inner[1], background=True, family=False)
        for aura, (back, front) in zip(auras, pairs, strict=True):
            aura.set_stroke(gcolor, width=front[0], opacity=front[1], family=False)
            aura.set_stroke(gcolor, width=back[0], opacity=back[1], background=True,
                            family=False)

    def _apply_hypothetical(self) -> Self:
        """Bible § 1.4: the outline alone, `STONE`, dashed 6 px on 6 px off at 1.5 px, no fill,
        no glow; the eye hidden, or a small `STONE` dot (`hypothetical(eye=True)`)."""
        lk = self.look
        s = Shot(lk.shot_width)
        vis = max(0.0, min(1.0, lk.visible))
        a = max(0.0, 1.0 - 0.6 * lk.dim) * vis
        body = self.submobjects[1]
        width = s.sw(HYPOTHETICAL_PX) * lk.scale
        if self._gradient:  # a Woman keeps her ramp, so her facing reads
            t = self._stop_t()
            body.stroke_rgbas = _rows(STONE, (0.15 + 0.85 * t ** 1.6) * a)
            body.set_stroke(width=width, family=False)
        else:
            body.set_stroke(STONE, width=width, opacity=a, family=False)
        body.set_stroke(width=0, opacity=0, background=True, family=False)
        body.set_fill(opacity=0, family=False)
        pts = body.points
        length = float(np.linalg.norm(pts[3::4] - pts[0::4], axis=1).sum())
        period = s.u(DASH_ON + DASH_OFF) * lk.scale
        closed = self._closed
        n = max(2, round(length / max(period, 1e-9)))
        body.paint = body.paint.but(dash=dash_pattern(n, DASH_ON / (DASH_ON + DASH_OFF), 0.0,
                                                      closed))
        for aura in self.submobjects[0].submobjects:
            aura.set_stroke(width=0, opacity=0, family=False)
            aura.set_stroke(width=0, opacity=0, background=True, family=False)
        eye = self._eye_leaf()
        if eye is not None:
            shown = lk.hyp_eye and s.level.eyes
            eye.set_fill(STONE, opacity=(min(1.0, max(0.0, lk.eye)) * a) if shown else 0.0,
                         family=False)
            eye.set_stroke(width=0, opacity=0, family=False)
            eye.set_stroke(width=0, opacity=0, background=True, family=False)
        return self

    def _eye_gain(self) -> float:
        """A factor on the eye's opacities (a Woman's shaded ends dim her front point)."""
        return 1.0

    def _paint_eye(self, shown: bool) -> None:
        eye = self._eye_leaf()
        if eye is None:
            return
        core, halo, halo_a, halo2, halo2_a = self._eye_spec
        lk = self.look
        b = max(0.0, lk.eye)
        k = (1.0 if shown else 0.0) * max(0.0, 1.0 - 0.6 * lk.dim) * max(0.0, min(1.0, lk.visible))
        k *= self._eye_gain()
        grow = 1.0 + 0.6 * max(0.0, b - 1.0)
        eye.set_fill(EYE, opacity=min(1.0, b) * k, family=False)
        eye.set_stroke(EYE, width=200 * (halo * grow - core), opacity=min(1.0, halo_a * b) * k,
                       family=False)
        if halo2 > 0:
            eye.set_stroke(EYE, width=200 * (halo2 * grow - core),
                           opacity=min(1.0, halo2_a * b) * k, background=True, family=False)
        else:
            eye.set_stroke(EYE, width=0, opacity=0, background=True, family=False)

    def _set_look(self, **changes: Any) -> Self:
        self.look = replace(self.look, **changes)
        return self._apply_look()

    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset stroke widths, glow, and eyes for a shot (bible § 1.2, § 1.3).

        Args:
            shot: The shot; the current one if None.

        Returns:
            Itself.
        """
        s = st.shot() if shot is None else shot
        return self._set_look(shot_width=s.width)

    def set_glow(self, kind_or_color: str | m.ManimColor, gain: float = 1.0) -> Self:
        """Set the glow variant ("people", "gold", "pearl", "iso") or a glow color.

        Args:
            kind_or_color: A variant name, or a color (keeping the figure's own gains).
            gain: Multiplies the glow's opacities.

        Returns:
            Itself.
        """
        if isinstance(kind_or_color, str) and kind_or_color in st.GLOW_GAINS:
            return self._set_look(glow=kind_or_color, glow_color=None, gain=gain)
        return self._set_look(glow_color=m.ManimColor(kind_or_color), gain=gain)

    def set_luster(self, k: float = 1.0) -> Self:
        """Posture and feeling as luster (§ 15): 1.15 raises the glow's opacities by 30 %."""
        return self._set_look(luster=float(k))

    def set_eye(self, brightness: float = 1.0) -> Self:
        """The eye's brightness: 1.0 normal, 0.55 incredulity (§ 16), up to 1.4 for joy."""
        return self._set_look(eye=float(brightness))

    def _set_dim(self, amount: float = 0.5) -> Self:
        """Dim a background figure: at 0.5, edge opacity 0.7 and glow × 0.5 (bible § 1.4)."""
        return self._set_look(dim=float(amount))

    # ── animations ──────────────────────────────────────────────────────────────────────
    def _move(self, plan: Callable[[Figure], _Choreo], **options: Any) -> _Motion:
        return _Motion(self, plan, keyed=self._gradient, **options)

    def _start(self) -> _Choreo:
        c, h = self._base_pose()
        return _Choreo(c, h)

    def appear(self, run_time: float = 0.8) -> m.Animation:
        """Fade the figure in (bible § 9: 0.8 s). A walk begun before the fade ends takes the
        figure over (ManimGX's rule); the figure then comes to full strength as the last of
        them ends, rather than staying half faded."""
        return _Appear(self, run_time=run_time)

    def vanish(self, run_time: float = 0.8) -> m.Animation:
        """Fade the figure out and take it from the scene (remove it from its group first)."""
        return m.FadeOut(self, run_time=run_time)

    def turn_to(self, heading: float, *, speed: float = TURN) -> m.Animation:
        """Turn about the centroid, the shorter way, in max(0.4 s, |Δ| / speed)."""
        return self._move(lambda f: f._start().turn_to(heading, speed))

    def turn_by(self, angle: float, *, speed: float = TURN) -> m.Animation:
        """Turn by an angle (radians, counterclockwise) about the centroid, the way given."""

        def plan(f: Figure) -> _Choreo:
            ch = f._start()
            T = max(MIN_TURN, abs(angle) / speed)
            c, h0 = ch.c.copy(), ch.h
            ch._add(T, lambda t: (c, h0 + angle * _smooth(t / T)))
            ch.h = h0 + angle
            return ch

        return self._move(plan)

    def face(self, target: np.ndarray | m.Mobject, *, speed: float = TURN) -> m.Animation:
        """Turn to face a point, or a figure's centroid (a mobject's center) where it is when
        the turn begins (ruling 25): a face toward a figure that moves earlier in the same
        line turns to where it has gone. The run time is planned from where the target is
        when the call is written; a target that moved far by then is reached in that time.

        Args:
            target: A point, a figure, or another mobject.
            speed: Radians per second (bible § 2.7: at most 90° a second, never under 0.4 s).

        Returns:
            One tween.
        """

        def plan(f: Figure) -> _Choreo:
            ch = f._start()
            d = _point(target) - ch.c
            if float(np.hypot(d[0], d[1])) > 1e-9:
                ch.turn_to(_angle(d), speed)
            return ch

        if isinstance(target, m.Mobject) and target is not self:
            # a figure that moves first may need a turn the call does not see yet
            run_time = max(MIN_TURN, plan(self).duration)
            return self._move(plan, watch=(target,), run_time=run_time)
        return self._move(plan)

    def walk_to(
        self,
        target: np.ndarray | m.Mobject,
        *,
        speed: float = WALK,
        turn: bool = True,
        end_heading: float | None = None,
    ) -> m.Animation:
        """Turn to the direction of travel (if `turn`), glide straight to `target` at `speed`,
        then turn to `end_heading` (bible § 2.7: turn first, then walk).

        Args:
            target: Where the centroid ends: a point or a mobject.
            speed: Units per second.
            turn: Face the direction of travel first.
            end_heading: A heading to turn to at the end.

        Returns:
            One tween.
        """
        q = _point(target)
        return self._move(lambda f: f._plan_walk([q], speed, turn, end_heading))

    def walk(self, path: Sequence[np.ndarray], *, speed: float = WALK) -> m.Animation:
        """Walk through points in turn, turning at each (straight legs joined by turns)."""
        pts = [_point(q) for q in path]
        return self._move(lambda f: f._plan_walk(pts, speed, True, None))

    def _plan_walk(self, points: Sequence[np.ndarray], speed: float, turn: bool,
                   end_heading: float | None, sway: str | None = None,
                   amplitude: float | None = None, seed: int = 0) -> _Choreo:
        ch = self._start()
        for q in points:
            d = q - ch.c
            if np.linalg.norm(d[:2]) < 1e-6:
                continue
            if turn:
                ch.turn_to(_angle(d))
            self._leg(ch, q, speed, sway, amplitude, seed)
        if end_heading is not None:
            ch.turn_to(end_heading)
        return ch

    def _leg(self, ch: _Choreo, q: np.ndarray, speed: float, sway: str | None,
             amplitude: float | None, seed: int) -> None:
        ch.move_to(q, speed)

    def feel(self, other: Figure, *, corner: int | None = None, hold: float = 0.6,
             sound: bool = False) -> m.Animation:
        """Feel another figure: glide to contact, corner on corner, hold, withdraw (§ 5).

        The feeler turns to the corner, walks to half a unit short of contact, glides the last
        half unit at 0.5 u/s, holds `hold` seconds, and withdraws in 0.4 s; a contact ring
        (radius 0.02 to 0.15 u in 0.4 s) marks the touch. The felt one stands still. Both
        are read when the feeling begins: a feeler that walked up earlier in the same line
        (s05.021) waits where it stands and glides in, so the touch, the ring, and the tap
        come when the call, written before the walk, timed them.

        Args:
            other: The figure felt.
            corner: Which of its vertices; None for the one nearest the feeler's front when
                the call is written (so a second feeling in a `Succession`, s05.045, goes to
                the corner it faced, not to one nearer where the first one left it).
            hold: Seconds of contact.
            sound: Add the `tap` effect at the touch (the cue sheet places it otherwise).

        Returns:
            The feeling, as tweens.
        """
        touch: dict[str, np.ndarray] = {}
        verts0 = other.vertices()
        which = (corner if corner is not None
                 else int(np.argmin(np.linalg.norm(verts0 - self.front(), axis=1))))

        def target(f: Figure) -> np.ndarray:
            verts = other.vertices()  # where that corner is when the feeling begins
            return verts[which % len(verts)]

        def plan(f: Figure) -> _Choreo:
            ch = f._start()
            P = target(f)
            touch["at"] = P
            r_f = float(np.linalg.norm(f.front() - f.centroid()))
            e = P - ch.c
            e = e / max(1e-9, np.linalg.norm(e))
            contact = P - r_f * e
            glide_from = contact - GLIDE * e
            ch.turn_to(_angle(e))
            if np.dot(glide_from - ch.c, e) > 0.02:
                ch.move_to(glide_from, WALK)
            ch.move_to(contact, GLIDE, profile="linear")
            ch.mark("contact")
            ch.hold(hold)
            ch.move_to(contact - 0.3 * e, run_time=0.4)
            return ch

        motion = self._move(plan, watch=(other,), sync=("contact",))
        t = motion.marks.get("contact", 0.0)
        # the ring where the touch is, as the motion planned it when it began
        ring = _Ring(lambda: touch["at"], 0.02, 0.15, 0.6, EDGE, 0.4)
        parts: list[m.Animation] = [motion, m.Succession(m.Wait(t), ring)]
        if sound:
            tap = _sound(lambda: __import__("flatland.sfx", fromlist=["tap"]).tap())
            if tap is not None:
                parts.append(m.Succession(m.Wait(t), tap))
        return m.AnimationGroup(*parts)

    def feel_round(self, circle: Figure, *, run_time: float = 3.0, fraction: float = 1.0,
                   ccw: bool = True, sound: bool = False) -> m.Animation:
        """Feel a Circle round his rim (§ 16): the feeler comes to his eye, turns to his
        center, glides to contact, and turns rigidly about his center, so its front point
        slides along the rim (a Woman's line stays pointed at his center); after a whole
        circuit, back at his eye, it withdraws 0.3 u. A feeler already touching the rim
        (its front within 0.06 u of it, facing his center) starts where it touches.

        A whole circuit needs a clear ring round him from his rim out to the feeler's depth
        behind its front point (a Square 1.0 u, a Woman her length), plus 0.5 u at his eye
        for the approach and the withdrawal: R + 1.0 u round the Sphere's section for the
        Square (1.59 u), more than the study gives (s16 clears the room for it).

        Feeler and Circle are read when the feeling begins (a feeler that glided to the rim
        earlier in the same line, s15.045b, starts where it touches); the contact keeps the
        moment the call timed, and the marker travels from where the touch is.

        Args:
            circle: A Priest or the Sphere's section.
            run_time: Seconds for the journey round the rim.
            fraction: How much of the circuit (0.03: the Wife's interrupted introduction,
                s15.045b); below 1 the feeler stays in contact where it stops.
            ccw: Counterclockwise (eastward from a north eye), else clockwise.
            sound: Add the `feel` effect over the journey (the cue sheet places it otherwise).

        Returns:
            The feeling, as tweens (one for the feeler, one for the contact point).
        """
        sweep = 2 * math.pi * float(fraction) * (1.0 if ccw else -1.0)
        rim: dict[str, Any] = {}

        def touching(f: Figure, C: np.ndarray, r: float) -> float | None:
            """The angle at which f already touches the rim, facing in, or None."""
            front = f.front()
            gap = float(np.linalg.norm((front - C)[:2])) - r
            inward = _angle(C - front)
            if abs(gap) < 0.06 and abs(_wrap(inward - f._base_pose()[1])) < math.radians(35):
                return _angle(front - C)
            return None

        def plan(f: Figure) -> _Choreo:
            C = circle.centroid()
            r = float(np.linalg.norm((circle.front() - C)[:2]))
            phi_eye = circle.heading
            ch = f._start()
            r_f = float(np.linalg.norm(f.front() - f.centroid()))
            a0 = touching(f, C, r)
            if a0 is not None:
                contact = C + (r + r_f) * _u(a0)
                contact[2] = ch.c[2]
                ch.turn_to(a0 + math.pi)
                if np.linalg.norm((contact - ch.c)[:2]) > 1e-6:
                    ch.move_to(contact, GLIDE, profile="linear")
            else:
                a0 = phi_eye
                contact = C + (r + r_f) * _u(a0)
                contact[2] = ch.c[2]
                start = contact + GLIDE * _u(a0)
                if np.linalg.norm(start[:2] - ch.c[:2]) > 0.05:
                    ch.turn_to(_angle(start - ch.c))
                    ch.move_to(start, WALK)
                ch.turn_to(a0 + math.pi)
                ch.move_to(contact, GLIDE, profile="linear")
            ch.mark("contact")
            ch.orbit(C, sweep, run_time)
            ch.mark("round")
            if fraction >= 1.0 - 1e-9:
                out = _u(a0 + sweep)
                ch.move_to(C + (r + r_f + 0.3) * out + (ch.c[2] - C[2]) * np.array([0, 0, 1.0]),
                           run_time=0.4)
            rim.update(C=C, r=r, a0=a0)
            return ch

        motion = self._move(plan, watch=(circle,), sync=("contact", "round"))
        t0 = motion.marks.get("contact", 0.0)
        travel = _RimMarker(rim, sweep, run_time)
        parts: list[m.Animation] = [motion, m.Succession(m.Wait(t0), travel) if t0 > 0
                                    else travel]
        if sound:
            snd = _sound(lambda: __import__("flatland.sfx", fromlist=["effect"]).effect("feel"))
            if snd is not None:
                parts.append(m.Succession(m.Wait(t0), snd) if t0 > 0 else snd)
        return m.AnimationGroup(*parts)

    def speak(self, rings: int = 2, *, reach: float = 0.9,
              color: m.ManimColor | str | None = None) -> m.Animation:
        """Rings from the eye as the figure speaks in dialogue (bible § 2.7): radius 0.1 to
        `reach` in 1.1 s, at 0.30 fading out, 0.25 s apart, all from the eye point where it is
        when the speech begins (ruling 25: a figure that walks or turns earlier in the same
        line speaks from where it has come to). A dim eye (below 1.0 when the call is
        written and when the speech begins) comes to full brightness in 0.3 s; if another
        tween is moving the figure then, the eye comes up when that motion ends (it never
        stops the motion).

        Args:
            rings: How many rings (bible: 2; a scolding 3, a mutter 1).
            reach: The rings' last radius in units (0.9; a raised voice 1.8).
            color: The rings' color (`EDGE`; a painted figure in its colors, s08:
                `f.speak(color=f.side_colors()[0])`).

        Returns:
            The rings (each introduced and removed), as tweens.
        """
        col = EDGE if color is None else m.ManimColor(color)
        source = _EyeSource(self)
        parts: list[m.Animation] = []
        for k in range(max(0, int(rings))):
            if k == 0:
                ring = _Ring(source.first, 0.1, reach, 0.30, col, 1.1, watch=(self,))
            else:
                ring = _Ring(source.later, 0.1, reach, 0.30, col, 1.1)
            parts.append(ring if k == 0 else m.Succession(m.Wait(0.25 * k), ring))
        if self.look.eye < 1.0 and not self.look.hypothetical:
            parts.append(_LookTween(self, {"eye": 1.0}, 0.3, raise_eye=True))
        return m.AnimationGroup(*parts) if parts else m.Wait(1.1)

    def side_colors(self) -> list[m.ManimColor]:
        """A painted figure's colors, clockwise from the eye (§ 8: a side or stripe each; a
        Bill-painted Woman front half first); [] for an unpainted figure (s08 LR7)."""
        if self._pieces is None:
            return []
        cols = [m.ManimColor(c) for c in self._pieces]
        if isinstance(self, Woman):
            cols.reverse()  # her halves are kept back first
        return cols

    def eye_to(self, brightness: float, *, run_time: float = 0.5) -> m.Animation:
        """Animate the eye's brightness (0.55 incredulity, 1.0 normal, up to 1.4 joy). One
        tween; begun while another tween moves the figure, it lands when that motion ends."""
        return _LookTween(self, {"eye": float(brightness)}, run_time)

    def luster_to(self, k: float, *, run_time: float = 0.5) -> m.Animation:
        """Animate luster (sitting or standing, § 15; 1.15 raises the glow by 30 %). One
        tween; begun while another tween moves the figure, it lands when that motion ends."""
        return _LookTween(self, {"luster": float(k)}, run_time)

    def look_to(self, *, eye: float | None = None, luster: float | None = None,
                gain: float | None = None, dim: float | None = None,
                run_time: float = 0.5) -> m.Animation:
        """Several look changes in one tween (s21 LR26): two look tweens of one figure begun
        together keep only the last changer of each paint field while they play (the look
        they leave is right). None keeps a value. Begin a look change with the figure's
        motion or after it: begun while another tween moves the figure, it would take the
        figure over and stop it (ManimGX's rule), so it waits and lands, at once, when that
        motion ends.

        Args:
            eye: The eye's brightness (`set_eye`).
            luster: Luster (`set_luster`).
            gain: The glow's gain (`set_glow`'s).
            dim: How far the figure is dimmed (`dim`; 0 undims).
            run_time: Seconds.

        Returns:
            One tween.
        """
        changes = {k: float(v) for k, v in (("eye", eye), ("luster", luster), ("gain", gain),
                                            ("dim", dim)) if v is not None}
        if not changes:
            return m.Wait(run_time)
        return _LookTween(self, changes, run_time)

    # ── the imagined figure (bible § 1.4; ruling 17) ────────────────────────────────────
    def hypothetical(self, *, eye: bool = False) -> Self:
        """A new figure like this one, drawn as bible § 1.4's hypothetical figure: the same
        class, kind, corners, pivot ring, and heading at the same place; the outline `STONE`,
        dashed 6 px on 6 px off at 1.5 px, no glow, no fill; the eye hidden, or with
        `eye=True` a small `STONE` dot at the eye point (an imagined figure whose facing
        matters). This figure is not changed. It walks, turns, grows, reshapes, and shatters
        (silently, in dashes) like any figure; `m.Create` draws it; `restroke` keeps its
        dashes in pixels. The strip does not see it (`seen()` is empty) unless it is wrapped
        in `sight.Thing(fig)`. Every imagined, feared, or counterfactual figure is one
        (ruling 17).

        Args:
            eye: Show the eye as a small `STONE` dot.

        Returns:
            The hypothetical figure.
        """
        new = self.copy()
        new.clear_updaters()
        new.__dict__.pop("_chatter", None)
        new._to_hypothetical(eye)
        return new

    def _hypothetical_outline(self) -> tuple[np.ndarray, np.ndarray | None]:
        """The points of a hypothetical body and its corners' indices (None: not a polygon).
        A polygon's sides are cut into even pieces (`_even_outline`)."""
        corners = self.vertices()
        pts, ix = _even_outline(corners, True, _PIECE * self.look.scale)
        return pts, ix

    def _to_hypothetical(self, eye: bool) -> None:
        z = self.z_index
        pts, ix = self._hypothetical_outline()
        body = m.VMobject()
        body.set_points(pts)
        body.set_fill(opacity=0)
        body.joint_type = m.LineJointType.ROUND
        body.cap_style = m.CapStyleType.ROUND
        eyes, pivot = self.submobjects[2], self.submobjects[3]
        if self._gradient:
            body.gradient_frame = pivot
            body.set_sheen_direction(_u(self.heading))
        self.remove(*list(self.submobjects))
        self.add(m.VGroup(), body, eyes, pivot)
        self._pieces = None
        self._painted_kind = ""
        self._corner_ix = ix
        self._unseen = True  # the strip passes it by; `sight.Thing(fig)` shows it
        self.look = replace(self.look, hypothetical=True, hyp_eye=bool(eye))
        self.set_z_index(z)
        self._apply_look()

    # ── the shape changing (children growing up, bodies going wrong, § 6, § 7, § 12) ────
    def _eye_spot(self, corners: np.ndarray | None = None) -> np.ndarray:
        """Where the eye belongs on the outline with these corners (the figure's own if
        None): 0.10 u inside the front vertex along its bisector (bible § 2.2)."""
        v = self.vertices() if corners is None else corners
        c = _area_centroid(v)
        b = _unit(v[-1] - v[0]) + _unit(v[1] - v[0])
        if np.linalg.norm(b[:2]) < 1e-9 or np.dot(b, c - v[0]) < 0:
            b = c - v[0]
        return v[0] + 0.10 * self.look.scale * _unit(b)

    def _set_eye_at(self, at: np.ndarray, core: float | None = None) -> None:
        """Move the eye dot (and resize its core) without touching anything else."""
        eye = self._eye_leaf()
        if eye is None:
            return
        pts = eye.points
        c = (pts[0] + pts[len(pts) // 2]) / 2
        if core is not None:
            r = float(np.linalg.norm(pts[0] - c))
            if r > 1e-12 and abs(core - r) > 1e-12:
                eye.scale(core / r, about_point=c)
        eye.shift(np.asarray(at, dtype=float) - c)

    def _set_ring(self, center: np.ndarray, heading: float) -> None:
        """Rebuild the pivot ring on a new centroid, enclosing the figure as it is now."""
        body_pts = np.vstack([leaf.points for leaf in self._piece_leaves()])
        r = float(np.max(np.linalg.norm((body_pts - center)[:, :2], axis=1)))
        eye = self._eye_leaf()
        if eye is not None:
            r = max(r, float(np.linalg.norm((self.eye_point() - center)[:2])) + self._eye_spec[0])
        r += 0.02
        count = self._pivot_count
        ring = PivotRing(center, r / math.cos(math.pi / count), count, phase=heading)
        self.submobjects[3].set_points(ring.points)
        if self._gradient:
            self._ring_radius = r / math.cos(math.pi / count)

    def _move_corners(self, new: np.ndarray) -> Self:
        """Carry every leaf from the present corners to `new` (same count and order), then
        the eye to its place and the pivot ring to the new centroid (no look change)."""
        old = self.vertices()
        leaves = [*self._piece_leaves(), *self.submobjects[0].submobjects]
        fill = self._fill_leaf()
        if fill is not None and all(fill is not x for x in leaves):
            leaves.append(fill)
        for leaf in leaves:
            if leaf.has_points():
                leaf.set_points(_remap(leaf.points, old, new, self._closed))
        self._set_eye_at(self._eye_spot(new))
        c = _area_centroid(new)
        self._set_ring(c, _angle(new[0] - c))
        return self

    def grow(self, factor: float, *, about: np.ndarray | None = None,
             run_time: float = 1.0) -> m.Animation:
        """Grow (or shrink) the figure's geometry by `factor` about its centroid or `about`,
        keeping its stroke and glow widths, its eye's size, and the eye's inset from its
        front (bible § 2.2): children growing up (§ 6, § 7). One tween; its size attributes
        (`R`, `side`, `length`) follow when it ends. Never in one play with a walk of the
        same figure (two tweens of one figure add up).

        Args:
            factor: The scale factor (2.0 doubles every length).
            about: The fixed point; the centroid if None (`about=` a Woman's back end grows
                her forward, s07.005).
            run_time: Seconds.

        Returns:
            One tween.
        """
        return _Grow(self, float(factor), None if about is None else _point(about), run_time)

    def _grown(self, k: float) -> None:
        """The size attributes after growing by k (each class keeps its own)."""
        for name in ("R", "side", "length"):
            if isinstance(self.__dict__.get(name), float):
                setattr(self, name, self.__dict__[name] * k)
        if self._gradient:
            self._ring_radius *= k

    def _shape_eye_spec(self) -> tuple[float, float, float, float, float]:
        """The eye's radii for the figure's present shape (an Isosceles' follow its base)."""
        return self._eye_spec

    def _fit_eye(self) -> None:
        """Size the eye for the shape and put it in its place (`_eye_spot`)."""
        spec = self._shape_eye_spec()
        self._eye_spec = spec
        self._set_eye_at(self._eye_spot(), spec[0])

    def reshape(self, vertices: Sequence[np.ndarray], *, run_time: float = 0.8) -> m.Animation:
        """Move the corners to new places (s07 LR4, s12 LR8): body, glow, fill, a painted
        figure's stripes, and a hypothetical figure's dashes follow, the eye keeps its inset
        at the front vertex, and the pivot ring moves to the new centroid; the front stays
        the front. Afterwards the figure counts as an Irregular (`kind == "irregular"`)
        unless the new corners are regular again. One tween, read from the figure when it
        begins, so several reshapes may follow one another in a line.

        Args:
            vertices: The new corners, as many as `vertices()` gives and in its order
                (counterclockwise from the front vertex; given clockwise, they are turned
                round, the first kept first).
            run_time: Seconds.

        Returns:
            One tween.

        Raises:
            ValueError: For a Woman, a Circle, or the Sphere (no corners), or a wrong count.
        """
        if isinstance(self, (Woman, Priest, Section)):
            raise ValueError(f"{self.title or self.kind} has no corners to reshape")
        new = np.array([_point(q) for q in vertices], dtype=float)
        if len(new) != len(self.vertices()):
            raise ValueError(f"reshape needs {len(self.vertices())} corners, not {len(new)}")
        x, y = new[:, 0], new[:, 1]
        if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0:
            new = np.vstack([new[:1], new[:0:-1]])
        return _Reshape(self, new, run_time)

    def flex(self, duration: float, *, amplitude: float = 0.04, hz: float = 0.6,
             decay: bool = False, seed: int = 0) -> m.Animation:
        """Each corner sways about its place on a slow seeded sine and comes back (s07 LR5):
        an unformed outline, alive. With `decay=True` the swaying dies away and the edge
        firms by 20 % for good ("the frame is just beginning to set", § 7). One tween of
        keyframes (12 a second).

        Args:
            duration: Seconds.
            amplitude: The sway's size in units.
            hz: Its frequency.
            decay: Die away and firm the edge.
            seed: The phases' and directions' seed.

        Returns:
            One tween.

        Raises:
            ValueError: For a Woman, a Circle, or the Sphere (no corners).
        """
        if isinstance(self, (Woman, Priest, Section)):
            raise ValueError(f"{self.title or self.kind} has no corners to flex")
        return _Flex(self, float(duration), float(amplitude), float(hz), bool(decay), int(seed))

    def wobble(self, amount: float = 0.06, *, run_time: float = 1.0,
               seed: int = 0) -> m.Animation:
        """One cycle of `flex` at `amplitude=amount` (s19 LR12, "the perturbed angularity of
        the Seer"): the corners waver once and settle. The name s19 asked for."""
        return _Flex(self, float(run_time), float(amount), 1.0 / max(float(run_time), 1e-3),
                     False, int(seed), firm=False)

    def weep(self, *, drops: int = 1, run_time: float = 1.5) -> m.Animation:
        """Tears (bible § 2.8): a bright `EYE` drop forms at the eye, brightens, slides
        0.12 u toward the back, and fades; drops 0.35 s apart, each read from the eye when it
        begins. The Grandfather's tear (§ 5), the Grandson's (§ 21).

        Args:
            drops: How many drops.
            run_time: Seconds for each drop.

        Returns:
            The drops (each introduced and removed), as tweens.
        """
        parts: list[m.Animation] = []
        for k in range(max(1, int(drops))):
            drop = _Drop(self, run_time, radius=0.025 * self.look.scale,
                         slide=0.12 * self.look.scale)
            parts.append(drop if k == 0 else m.Succession(m.Wait(0.35 * k), drop))
        return m.AnimationGroup(*parts)

    def inside(self, *, color: m.ManimColor | str = EDGE, opacity: float = 0.12,
               follow: bool = True) -> m.VMobject:
        """A fill-only copy of the body (no stroke, no glow), for overlays where the text
        points at an inside (s16): fade it in and out; the figure itself never takes
        `set_opacity`. With `follow` it keeps to the figure as it moves (a per-frame
        updater: the plays it is in are computed frame by frame); a Woman has no inside.

        Args:
            color: The fill's color.
            opacity: The fill's opacity.
            follow: Keep to the figure as it moves.

        Returns:
            The overlay (not added to the scene).
        """
        src = self._outline()
        vm = m.VMobject()
        vm.set_points(src.points.copy() if self._closed else np.zeros((0, 3)))
        vm.set_fill(m.ManimColor(color), opacity=float(opacity))
        vm.set_stroke(width=0, opacity=0)
        vm.set_stroke(width=0, opacity=0, background=True)
        vm.set_z_index(self.z_index)
        if follow and self._closed:
            fig = self

            def keep(mob: m.VMobject) -> None:
                out = fig._outline()
                geo = out.__dict__.get("_geometry")
                if mob.__dict__.get("_src_geometry") is not geo:
                    mob.set_points(out.points)
                    mob.__dict__["_src_geometry"] = geo

            vm.add_updater(keep)
        return vm

    # ── behaviors that run across lines (s04, s05: updaters) ────────────────────────────
    def keep_facing(self, target: Figure | np.ndarray, *, speed: float = TURN) -> m.Animation:
        """Turn toward `target` and keep turning to it as it moves, at most `speed`, easing
        in its last 17° (s04 LR7): an instant animation that starts a dt updater, so the
        facing runs on through later lines and their pauses until `stop_facing()`. A second
        call replaces the first. The plays it runs through are computed frame by frame.

        Args:
            target: A figure (its centroid, wherever it goes) or a point.
            speed: Radians per second at most (bible § 2.7: 90°).

        Returns:
            An instant animation (give it to a cue, a line, or a beat).
        """
        fig = self

        def start(scene: m.Scene | None) -> None:
            old = _behavior(fig, "facing")
            if old is not None:
                fig.remove_updater(old)

            def face(mob: Figure, dt: float) -> None:
                c, h = mob._base_pose()
                d = _point(target) - c
                if float(np.hypot(d[0], d[1])) < 1e-6 or dt <= 0:
                    return
                err = _wrap(_angle(d) - h)
                rate = speed * min(1.0, abs(err) / 0.3)
                step = math.copysign(min(abs(err), rate * dt), err)
                if abs(step) > 1e-7:
                    mob.rotate(step, about_point=c)

            face._flatland = "facing"  # type: ignore[attr-defined]
            fig.add_updater(face)

        return _Instant(start)

    def stop_facing(self) -> m.Animation:
        """End `keep_facing` (an instant animation): the figure stays as it is turned."""
        fig = self

        def stop(scene: m.Scene | None) -> None:
            old = _behavior(fig, "facing")
            if old is not None:
                fig.remove_updater(old)

        return _Instant(stop)

    def speaking(self, *, interval: float = 0.8) -> m.Animation:
        """Speech rings (bible § 2.7) every `interval` seconds from the eye, wherever it goes,
        with no sound, until `quiet()` (s04 LR8: "the stream of feminine discourse"). An
        instant animation that brings in the rings (two circles, reused) with their updater,
        so the stream runs on through later lines; the plays it runs through are computed
        frame by frame. A second call replaces the first.

        Args:
            interval: Seconds between rings.

        Returns:
            An instant animation.
        """
        old = self.__dict__.get("_chatter")
        chatter = _Chatter(self, float(interval))
        fig = self

        def start(scene: m.Scene | None) -> None:
            prev = old() if old is not None else None
            if prev is not None and prev is not chatter:
                prev.stop()
            fig.__dict__["_chatter"] = weakref.ref(chatter)
            chatter.start()

        return _Instant(start, chatter)

    def quiet(self) -> m.Animation:
        """End `speaking` (an instant animation): no new rings; those in the air fade out."""
        fig = self

        def stop(scene: m.Scene | None) -> None:
            ref = fig.__dict__.get("_chatter")
            chatter = ref() if ref is not None else None
            if chatter is not None:
                chatter.stop()

        return _Instant(stop)

    # ── violence (bible § 2.7, § 10) ────────────────────────────────────────────────────
    def _fragment_paths(self, at: np.ndarray) -> list[tuple[m.VMobject, m.ManimColor]]:
        """The pieces the figure breaks into: one per side, two for sides over 0.4 u, the
        side at the contact point split there with a small gap."""
        gap = 0.03
        pieces: list[tuple[np.ndarray, np.ndarray, m.ManimColor]] = []
        if self._pieces is None:
            pieces = [(a, b, EDGE) for a, b in self._sides()]
        else:
            for leaf, color in zip(self._piece_leaves(), self._pieces, strict=True):
                pts = leaf.points
                anchors = np.vstack([pts[0::4], pts[-1:]])
                for a, b in zip(anchors[:-1], anchors[1:], strict=True):
                    pieces.append((a, b, m.ManimColor(color)))
        dists = [_seg_dist(at, a, b) for a, b, _ in pieces]
        hit = int(np.argmin(dists))
        out: list[tuple[m.VMobject, m.ManimColor]] = []
        for i, (a, b, color) in enumerate(pieces):
            length = float(np.linalg.norm(b - a))
            if length < 1e-6:
                continue
            e = (b - a) / length
            s = float(np.clip(np.dot(at - a, e), 0.0, length)) if i == hit else -1.0
            if i == hit and gap < s < length - gap:  # the crack opens at the contact
                cuts = [(a, a + (s - gap) * e), (a + (s + gap) * e, b)]
            else:
                if i == hit:  # contact at an end of the side: the gap opens there
                    a = a + gap * e if s <= gap else a
                    b = b - gap * e if s >= length - gap else b
                if length > 0.4:
                    mid = (a + b) / 2
                    cuts = [(a, mid), (mid, b)]
                else:
                    cuts = [(a, b)]
            for p0, p1 in cuts:
                if np.linalg.norm(p1 - p0) > 1e-3:
                    seg = m.VMobject()
                    seg.set_points_as_corners([p0, p1])
                    out.append((seg, color))
        return out

    def shatter(self, *, at: np.ndarray | Callable[[], np.ndarray] | None = None, seed: int = 0,
                sound: bool = False) -> m.Animation:
        """Break the figure (bible § 2.7): the eye goes out (0.2 s); a gap cracks open at `at`
        with a short bright flash (0.15 s); the sides separate into fragments that drift 0.3
        to 0.6 u outward, spin up to ±40°, and fade over 1.0 s. The figure leaves the scene
        (take it out of any group you hold it in first). Never red: only lines. The fragments
        are made from the figure as it is when they appear (its place, its colors: a figure
        unpainted or moved earlier in the same play breaks as it then is).

        Args:
            at: The point of contact (or a function giving it when the crack opens); the
                front if None.
            seed: The fragments' seed.
            sound: Add the `snap` effect at the crack (the cue sheet places it otherwise).

        Returns:
            The shattering, as tweens (1.2 s).
        """
        spot: list[np.ndarray] = []

        def where() -> np.ndarray:  # the contact, read once, when the crack opens
            if not spot:
                if at is None:
                    spot.append(self.front())
                elif callable(at):
                    spot.append(np.asarray(at(), dtype=float))
                else:
                    spot.append(_point(at))
            return spot[0]

        flash_anim = m.Succession(m.Wait(0.2), _Flash(where, self.look.hypothetical))
        shards = m.Succession(m.Wait(0.2), _Shards(self, where, seed))

        def eye_out(copy: Figure) -> Figure:
            eye = copy._eye_leaf()
            if eye is not None:
                eye.set_fill(opacity=0.0, family=False)
                eye.set_stroke(opacity=0.0, family=False)
                eye.set_stroke(opacity=0.0, background=True, family=False)
            return copy

        def gone(copy: Figure) -> Figure:
            return copy.fade(1.0)

        def two_step(t: float) -> float:
            return 0.5 * t / 0.8 if t <= 0.8 else 0.5 + 0.5 * (t - 0.8) / 0.2

        remove = m.Transform(self, keys=(None, eye_out, gone), run_time=0.25, rate_func=two_step,
                             remover=True)
        parts: list[m.Animation] = [remove, flash_anim, shards]
        if sound:
            snap = _sound(lambda: __import__("flatland.sfx", fromlist=["effect"]).effect("snap"))
            if snap is not None:
                parts.append(m.Succession(m.Wait(0.2), snap))
        return m.AnimationGroup(*parts)

    def transfix(self, victim: Figure, *, sound: bool = False) -> m.Animation:
        """Run the apex into another figure (§ 5, § 10): turn to his center, charge at 2 u/s
        until the apex is 0.1 u inside his outline, and he shatters at that point. Both are
        read when the charge begins; the blow lands when the call timed it.

        Args:
            victim: The figure transfixed.
            sound: Add the `snap` effect as he breaks (the cue sheet places it otherwise).

        Returns:
            The charge and the shattering, as tweens.
        """
        hit: dict[str, np.ndarray] = {}

        def entry(f: Figure) -> tuple[np.ndarray, np.ndarray, float]:
            target_c = victim.centroid()
            outline = victim.vertices() if victim.kind not in ("priest", "section") else None
            r_v = float(np.linalg.norm((victim.front() - target_c)[:2]))
            c = f.centroid()
            e = target_c - c
            e = e / max(1e-9, float(np.linalg.norm(e)))
            r_f = float(np.linalg.norm(f.front() - c))
            apex = c + r_f * e
            if outline is None:
                P = target_c - r_v * e
            else:
                P = _ray_hit(apex, e, outline)
                if P is None:
                    P = target_c - r_v * e
            return P, e, r_f

        def plan(f: Figure) -> _Choreo:
            ch = f._start()
            P, e, r_f = entry(f)
            hit["at"] = P
            ch.turn_to(_angle(e))
            ch.mark("charge")
            ch.move_to(P + 0.1 * e - r_f * e, HURRY, profile="linear")
            ch.mark("hit")
            return ch

        motion = self._move(plan, watch=(victim,), sync=("hit",))
        t = motion.marks.get("hit", motion.run_time)
        return m.AnimationGroup(motion, m.Succession(
            m.Wait(t), victim.shatter(at=lambda: hit["at"], sound=sound)))


def _seg_dist(q: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    ab = b - a
    t = float(np.clip(np.dot(q - a, ab) / max(1e-12, float(np.dot(ab, ab))), 0.0, 1.0))
    return float(np.linalg.norm(q - (a + t * ab)))


def _ray_hit(o: np.ndarray, e: np.ndarray, verts: np.ndarray) -> np.ndarray | None:
    """The nearest crossing of the ray o + t·e (t > 0) with a closed polygon's sides."""
    best: float | None = None
    k = len(verts)
    for i in range(k):
        a, b = verts[i], verts[(i + 1) % k]
        d = b - a
        den = e[0] * d[1] - e[1] * d[0]
        if abs(den) < 1e-12:
            continue
        w = a - o
        t = (w[0] * d[1] - w[1] * d[0]) / den
        s = (w[0] * e[1] - w[1] * e[0]) / den
        if t > -1e-9 and -1e-9 <= s <= 1 + 1e-9 and (best is None or t < best):
            best = t
    return None if best is None else o + best * e


def _is_regular(v: np.ndarray, tol: float = 1e-3) -> bool:
    """Whether corners make a regular polygon (equal sides, equal radii)."""
    c = _area_centroid(v)
    radii = np.linalg.norm((v - c)[:, :2], axis=1)
    sides = np.linalg.norm((np.roll(v, -1, axis=0) - v)[:, :2], axis=1)
    return bool(np.ptp(radii) <= tol * radii.max() and np.ptp(sides) <= tol * sides.max())


class _Flash(m.Transform):
    """The bright flash where a figure cracks (`shatter`), at the contact read when it begins."""

    def __init__(self, where: Callable[[], np.ndarray], imagined: bool) -> None:
        self.where = where
        dot = m.Dot(radius=0.02).set_fill(STONE if imagined else EYE,
                                          opacity=0.5 if imagined else 0.95)
        dot.set_stroke(width=0)
        dot.set_z_index(Z.OVER)
        super().__init__(dot, keys=(None, dot.copy()), run_time=0.15, rate_func=m.linear,
                         introducer=True, remover=True)

    def begin(self) -> None:
        at = self.where()
        dot = self.mobject
        pts = dot.points
        dot.shift(at - (pts[0] + pts[len(pts) // 2]) / 2)
        self.keys = (None, dot.copy().scale(6.0, about_point=at).set_fill(opacity=0.0))
        super().begin()


class _Shards(m.Transform):
    """A broken figure's fragments (`shatter`), made from the figure as it is when they begin
    (its sides split at the contact, its colors or `EDGE`, dashed `STONE` if imagined): each
    drifts 0.3 to 0.6 u outward, spins up to ±40°, and fades over 1.0 s. One tween of
    keyframes (15), which straight lines between them follow to a hair."""

    KEYS = 15

    def __init__(self, fig: Figure, where: Callable[[], np.ndarray], seed: int) -> None:
        self.fig, self.where, self.seed = fig, where, int(seed)
        self.moves: list[tuple[np.ndarray, np.ndarray, float, float, float, float]] = []
        # a stand-in leaf until the fragments are made: ManimGX brings into the scene only a
        # mobject with something to draw, and it does so just before the part begins
        stand_in = m.VMobject()
        stand_in.set_points_as_corners([_ORIGIN, _ORIGIN + 1e-6 * m.RIGHT])
        stand_in.set_fill(opacity=0).set_stroke(width=0, opacity=0)
        group = m.VGroup(stand_in)
        super().__init__(group, path_func=Path(), keys=(None, group.copy()), run_time=1.0,
                         rate_func=m.linear, introducer=True, remover=True)

    def begin(self) -> None:
        fig = self.fig
        at = self.where()
        rng = np.random.default_rng(self.seed)
        center = fig.centroid()
        s = st.shot()
        imagined = fig.look.hypothetical
        edge_w = s.sw(HYPOTHETICAL_PX if imagined else getattr(s.level, fig._edge_key))
        edge_w *= fig.look.scale
        band = [] if imagined else fig._bands(s)
        glow = band[len(band) // 2] if band else (0.0, 0.0)
        glow_a = min(1.0, 1.5 * glow[1])
        glow_c = fig._glow_color()
        period = s.u(DASH_ON + DASH_OFF) * fig.look.scale
        segs: list[m.VMobject] = []
        self.moves = []
        for k, (seg, color) in enumerate(fig._fragment_paths(at)):
            if imagined:  # an imagined figure breaks into dashed pieces, without a glow
                color = STONE
                n = max(1, round(float(np.linalg.norm(seg.points[-1] - seg.points[0])) / period))
                seg.paint = seg.paint.but(dash=dash_pattern(n, DASH_ON / (DASH_ON + DASH_OFF),
                                                            0.0, False))
            gcolor = color if fig._pieces is not None else glow_c
            seg.set_fill(opacity=0).set_stroke(color, width=edge_w, opacity=1.0)
            seg.set_stroke(gcolor, width=glow[0], opacity=glow_a, background=True)
            seg.cap_style = m.CapStyleType.ROUND
            seg.set_z_index(fig.z_index)
            mid = seg.points.mean(axis=0)
            d = mid - center
            n = float(np.linalg.norm(d[:2]))
            d = _u(fig.heading + math.pi / 2 * (1 if k % 2 else -1)) if n < 1e-3 else d / n
            dist = float(rng.uniform(0.3, 0.6))
            spin = math.radians(float(rng.uniform(-40, 40)))
            segs.append(seg)
            self.moves.append((mid, d, dist, spin, 1.0, glow_a))
        group = self.mobject
        group.remove(*list(group.submobjects))
        group.add(*segs)
        self.keys = (None, *(partial(self._at, i / self.KEYS) for i in range(1, self.KEYS + 1)))
        super().begin()

    def _at(self, frac: float, copy: m.VGroup) -> m.VGroup:
        e = 1.0 - (1.0 - frac) ** 2
        for seg, (mid, d, dist, spin, a_edge, a_glow) in zip(copy.submobjects, self.moves,
                                                             strict=True):
            a = spin * e
            _place(seg, a, mid + d * dist * e - _rot2(a) @ mid)
            seg.set_stroke(opacity=a_edge * (1.0 - frac), family=False)
            seg.set_stroke(opacity=a_glow * (1.0 - frac), background=True, family=False)
        return copy


class _Grow(m.Transform):
    """A figure's geometry scaled about a point, its strokes, glow, and eye kept (`grow`)."""

    def __init__(self, fig: Figure, k: float, about: np.ndarray | None, run_time: float) -> None:
        self.k, self.about = k, about
        super().__init__(fig, path_func=Path(), keys=(None, self._final), run_time=run_time)

    def _final(self, copy: Figure) -> Figure:
        k = self.k
        c = copy.centroid() if self.about is None else self.about
        eye = copy._eye_leaf()
        before = copy.eye_point()
        for sub in (copy.submobjects[0], copy.submobjects[1], copy.submobjects[3]):
            sub.scale(k, about_point=c)
        if eye is not None:  # the eye keeps its size; it rides the outline
            eye.shift(c + k * (before - c) - before)
        copy._grown(k)
        copy._fit_eye()
        copy._set_ring(copy.centroid(), copy.heading)  # enclosing the eye, which kept its size
        copy._apply_look()
        return copy

    def begin(self) -> None:
        self.took_over = _moving(self.mobject, self._scene)
        self.span0 = _span(self.mobject)
        super().begin()

    def finish(self) -> None:
        super().finish()
        fig = self.mobject
        # the growth it made (all of it, unless a tween begun later took the figure over)
        span0 = getattr(self, "span0", 0.0)
        k = _span(fig) / span0 if span0 > 1e-12 else self.k
        fig._grown(self.k if abs(k - self.k) <= 1e-9 * max(1.0, abs(self.k)) else k)
        if fig._gradient:
            ring = fig.submobjects[3].points
            fig._ring_radius = float(np.linalg.norm(ring[0] - fig.centroid()))
        fig._eye_spec = fig._shape_eye_spec()
        _settle(fig, self)


def _span(fig: Figure) -> float:
    """A length that scales with the figure: its first side (a Woman's length)."""
    v = fig.vertices()
    return float(np.linalg.norm((v[1] - v[0])[:2])) if len(v) >= 2 else 0.0


class _Reshape(m.Transform):
    """A figure's corners carried to new places (`reshape`), read when it begins."""

    def __init__(self, fig: Figure, new: np.ndarray, run_time: float) -> None:
        self.new = new
        self.kind_after = "regular" if _is_regular(new) else "irregular"
        super().__init__(fig, path_func=Path(), keys=(None, self._final), run_time=run_time)

    def _final(self, copy: Figure) -> Figure:
        new = self.new.copy()
        new[:, 2] = copy.vertices()[:, 2].mean()  # a figure lies in its plane
        _set_kind(copy, self.kind_after)
        copy._move_corners(new)
        copy._apply_look()
        return copy

    def begin(self) -> None:
        self.took_over = _moving(self.mobject, self._scene)
        super().begin()

    def finish(self) -> None:
        super().finish()
        fig = self.mobject
        # the corners it reached (all the way, unless a tween begun later took it over)
        done = bool(np.allclose(fig.vertices()[:, :2], self.new[:, :2], atol=1e-9))
        regular = self.kind_after == "regular" if done else _is_regular(fig.vertices())
        _set_kind(fig, "regular" if regular else "irregular")
        _settle(fig, self)


def _set_kind(fig: Figure, kind: str) -> None:
    if kind == type(fig).kind:
        fig.__dict__.pop("kind", None)
    else:
        fig.kind = kind


class _Flex(m.Transform):
    """Corners swaying about their places on seeded sines (`flex`, `wobble`), as keyframes
    (12 a second), read from the figure when it begins; the corners come back exactly."""

    RATE = 12

    def __init__(self, fig: Figure, duration: float, amplitude: float, hz: float, decay: bool,
                 seed: int, *, firm: bool = True) -> None:
        self.T, self.A, self.hz, self.decay, self.seed = duration, amplitude, hz, decay, seed
        self.firm = decay and firm
        self.wobble = not firm
        self.look_end: Look | None = None
        super().__init__(fig, path_func=Path(), keys=(None, self._last), run_time=duration,
                         rate_func=m.linear)

    def _envelope(self, t: float) -> float:
        T = max(self.T, 1e-6)
        if self.wobble:
            return math.sin(math.pi * min(1.0, max(0.0, t / T)))
        r = min(0.4, T / 3)
        env = _smooth(t / r) if r > 0 else 1.0
        if self.decay:
            return env * (1.0 - min(1.0, t / T)) ** 2
        return env * _smooth((T - t) / r) if r > 0 else env

    def begin(self) -> None:
        fig = self.mobject
        self.took_over = _moving(fig, self._scene)
        self.base = fig.vertices()
        k = len(self.base)
        rng = np.random.default_rng(self.seed)
        self.phases = rng.uniform(0, 2 * math.pi, k)
        ang = rng.uniform(0, 2 * math.pi, k)
        self.dirs = np.column_stack([np.cos(ang), np.sin(ang), np.zeros(k)])
        self.look0 = fig.look
        n = max(2, math.ceil(self.T * self.RATE))
        self.keys = (None, *(partial(self._at, i / n) for i in range(1, n + 1)))
        super().begin()

    def _corners(self, t: float) -> np.ndarray:
        s = self.A * self._envelope(t) * np.sin(2 * math.pi * self.hz * t + self.phases)
        return self.base + s[:, None] * self.dirs

    def _at(self, frac: float, copy: Figure) -> Figure:
        new = self.base.copy() if frac >= 1.0 else self._corners(frac * self.T)
        copy._move_corners(new)
        if self.firm:
            copy.look = replace(self.look0, firm=self.look0.firm * (1.0 + 0.2 * frac))
            copy._apply_look()
            self.look_end = copy.look
        elif copy.look.hypothetical:
            copy._apply_look()
        return copy

    def _last(self, copy: Figure) -> Figure:  # the plan's end, tried when made
        return copy

    def finish(self) -> None:
        super().finish()
        fig = self.mobject
        if self.firm:
            fig.look = replace(fig.look, firm=self.look0.firm * 1.2)
        _settle(fig, self)


class _Drop(m.Transform):
    """One tear (`weep`): an `EYE` drop forms at the eye's back edge, brightens, slides toward
    the back, and fades; read from the figure when it begins."""

    def __init__(self, fig: Figure, run_time: float, *, radius: float, slide: float) -> None:
        self.fig, self.radius, self.slide = fig, radius, slide
        dot = m.Dot(radius=radius)
        dot.set_fill(EYE, opacity=0.0).set_stroke(EYE, width=0, opacity=0.0)
        dot.set_z_index(Z.OVER)
        super().__init__(dot, keys=(None, *_watching((fig,))), run_time=run_time,
                         rate_func=m.linear, introducer=True, remover=True)

    def begin(self) -> None:
        fig = self.fig
        back = _u(fig.heading + math.pi)
        at = fig.eye_point() + fig._eye_spec[0] * back
        dot = self.mobject
        pts = dot.points
        c = (pts[0] + pts[len(pts) // 2]) / 2
        dot.shift(at - c)
        dot.scale(0.3, about_point=at)
        formed = dot.copy().scale(1 / 0.3, about_point=at)
        formed.set_fill(EYE, opacity=0.95).set_stroke(EYE, width=200 * 0.6 * self.radius,
                                                      opacity=0.22)
        slid = formed.copy().shift(0.65 * self.slide * back).set_fill(opacity=0.85)
        gone = formed.copy().shift(self.slide * back).set_fill(opacity=0.0)
        gone.set_stroke(opacity=0.0)
        self.keys = (None, formed, slid, gone)
        super().begin()


_UNIT_CIRCLE = m.Circle(radius=1.0).points.copy()


def _chatter_tick(mob: _Chatter) -> None:
    mob._update(float(clock.now))


class _Chatter(m.VGroup):
    """`Figure.speaking`'s rings: a few circles reused, sent from the figure's eye every
    `interval` seconds of scene time (radius 0.1 to 0.9 u in 1.1 s, `EDGE` at 0.30 fading
    out, bible § 2.7) by a per-frame updater on this group, each from the eye where it is
    when the ring is sent."""

    LIFE, R0, R1, ALPHA = 1.1, 0.1, 0.9, 0.30

    def __init__(self, fig: Figure, interval: float) -> None:
        self.fig = fig
        self.interval = max(0.1, float(interval))
        n = math.ceil(self.LIFE / self.interval) + 1
        rings = []
        for _ in range(n):
            ring = m.Circle(radius=self.R0)
            ring.set_fill(opacity=0).set_stroke(EDGE, width=st.shot().sw(1.5), opacity=0.0)
            ring.move_to(fig.eye_point())
            rings.append(ring)
        super().__init__(*rings)
        self.set_z_index(Z.UNDER)
        self.t0: float | None = None
        self.t_stop: float | None = None
        self.sent: dict[int, np.ndarray] = {}

    def start(self) -> None:
        self.t0, self.t_stop, self.sent = float(clock.now), None, {}
        if _chatter_tick not in self.updaters:
            self.add_updater(_chatter_tick)

    def stop(self) -> None:
        if self.t0 is not None and self.t_stop is None:
            self.t_stop = float(clock.now)

    def _update(self, t: float) -> None:
        if self.t0 is None:
            return
        n = len(self.submobjects)
        last = math.floor((t - self.t0) / self.interval + 1e-9)
        if self.t_stop is not None:
            last = min(last, math.floor((self.t_stop - self.t0) / self.interval + 1e-9))
        live = 0
        for slot, ring in enumerate(self.submobjects):
            ks = [k for k in range(max(0, last - n), last + 1) if k % n == slot]
            k = ks[-1] if ks else None
            age = None if k is None else t - (self.t0 + k * self.interval)
            if k is None or age is None or age < 0 or age >= self.LIFE:
                ring.set_stroke(opacity=0.0, family=False)
                continue
            if k not in self.sent:
                self.sent[k] = self.fig.eye_point()
            s = age / self.LIFE
            r = self.R0 + (self.R1 - self.R0) * (1 - (1 - s) ** 2)
            ring.set_points(_UNIT_CIRCLE * r + self.sent[k])
            ring.set_stroke(opacity=self.ALPHA * (1 - s), family=False)
            live += 1
        for k in [k for k in self.sent if k < last - n]:
            del self.sent[k]
        if self.t_stop is not None and live == 0 and t > self.t_stop:
            self.remove_updater(_chatter_tick)


# ── the classes (bible § 2.1) ───────────────────────────────────────────────────────────


class Regular(Figure):
    """A regular polygon: Equilateral, Square, Pentagon, Hexagon, and the Polygons (§ 3).

    Args:
        n: Sides (3 or more).
        R: Circumradius (0.50 for every grown man; Grandsons 0.40 and 0.46).
        heading: Radians; vertex 0 lies at the heading.
        **kw: `glow`, `lite`, `title`, `z` as for `Figure`.
    """

    kind = "regular"

    def __init__(self, n: int, *, R: float = 0.5, heading: float = np.pi / 2,
                 **kw: Any) -> None:
        if n < 3:
            raise ValueError(f"a regular figure needs 3 or more sides, not {n}")
        self.n, self.R = int(n), float(R)
        body = m.RegularPolygon(int(n), radius=R, start_angle=heading)
        eye = (R - 0.10 * float(kw.get("scale", 1.0))) * _u(heading)
        kw.setdefault("title", _CLASS_TITLES.get(int(n), f"a Polygon of {n} sides"))
        super().__init__(body, eye, heading=heading, **kw)


class Isosceles(Figure):
    """An Isosceles triangle drawn from its vertex angle, its "brain" (§ 5): sides `side`,
    apex at the heading, centroid at the origin, eye 0.05 u inside the base on the axis.

    Args:
        angle: The vertex angle in degrees (soldiers 2.6, the Grandfather 59.5).
        side: The two equal sides, in units.
        heading: Radians, toward the apex.
        **kw: `glow`, `lite`, `title`, `z` as for `Figure`.

    Attributes:
        angle: The vertex angle in degrees.
        side: The equal sides' length.
    """

    kind = "isosceles"
    _edge_key = "iso"
    _joint = m.LineJointType.MITER

    def __init__(self, angle: float = 2.6, *, side: float = 1.0, heading: float = 0.0,
                 **kw: Any) -> None:
        self.angle, self.side = float(angle), float(side)
        scale = float(kw.get("scale", 1.0))
        half = math.radians(angle) / 2
        height = side * math.cos(half)
        b = side * math.sin(half)
        u, n = _u(heading), _u(heading + math.pi / 2)
        apex = (2 / 3) * height * u
        base_c = -(1 / 3) * height * u
        body = m.Polygon(apex, base_c + b * n, base_c - b * n)
        eye = base_c + 0.05 * scale * u
        self._eye_spec = _iso_eye(b, scale)
        self._was_equilateral = self.angle >= 60.0 - 1e-9
        if self._was_equilateral:  # an Equilateral by shape: the people's edge and glow
            self._edge_key = "edge"
            kw.setdefault("glow", "people")
        kw.setdefault("glow", "iso")
        kw.setdefault("title", "an Isosceles")
        super().__init__(body, eye, heading=heading, **kw)

    @property
    def base(self) -> float:
        """The base: 2 · side · sin(angle / 2)."""
        return 2 * self.side * math.sin(math.radians(self.angle) / 2)

    def _eye_spot(self, corners: np.ndarray | None = None) -> np.ndarray:
        """0.05 u inside the base on the axis (bible § 2.2); once reshaped, as an Irregular."""
        if self.kind != "isosceles":
            return super()._eye_spot(corners)
        v = self.vertices() if corners is None else corners
        mid = (v[1] + v[2]) / 2
        return mid + 0.05 * self.look.scale * _unit(v[0] - mid)

    def _shape_eye_spec(self) -> tuple[float, float, float, float, float]:
        if self.kind != "isosceles":
            return self._eye_spec
        v = self.vertices()
        return _iso_eye(float(np.linalg.norm((v[1] - v[2])[:2])) / 2, self.look.scale)

    def _triangle(self, angle: float, side: float, pivot: str) -> np.ndarray:
        """The corners (apex, then the base clockwise of it) of the triangle of this angle and
        side, its axis where this one's is, keeping the apex, the centroid, or the base's
        middle in place."""
        v = self.vertices()
        mid = (v[1] + v[2]) / 2
        u = _unit(v[0] - mid)
        if not np.any(u):
            u = _u(self.heading)
        n = np.array([-u[1], u[0], 0.0])
        half = math.radians(angle) / 2
        height, b = side * math.cos(half), side * math.sin(half)
        if pivot == "apex":
            apex = v[0]
        elif pivot == "centroid":
            apex = _area_centroid(v) + (2 / 3) * height * u
        elif pivot == "base":
            apex = mid + height * u
        else:
            raise ValueError(f'pivot must be "apex", "centroid" or "base", not {pivot!r}')
        base_c = apex - height * u
        return np.array([apex, base_c + b * n, base_c - b * n])

    def angle_to(self, angle: float, *, side: float | None = None, pivot: str = "apex",
                 run_time: float = 1.0) -> m.Animation:
        """Open or close the vertex angle, the "brain" (§ 3 to § 5), and change the equal
        sides if `side` is given, as one tween read from the figure when it begins: the apex
        stays (or the centroid, or the base's middle), the base widens, and body, glow, fill,
        eye (riding the base, its size following it), and pivot ring follow; `angle` and
        `side` update when it ends. At 60° the figure is an Equilateral by shape and takes
        the people's edge and glow (bible § 1.2, § 1.3).

        Args:
            angle: The new vertex angle in degrees.
            side: The new equal sides in units; None keeps them.
            pivot: What stays in place: "apex", "centroid", or "base".
            run_time: Seconds.

        Returns:
            One tween.
        """
        if pivot not in ("apex", "centroid", "base"):
            raise ValueError(f'pivot must be "apex", "centroid" or "base", not {pivot!r}')
        return _AngleChange(self, float(angle), None if side is None else float(side), pivot,
                            run_time)


def _iso_eye(half_base: float, scale: float = 1.0) -> tuple[float, float, float, float, float]:
    """An Isosceles' eye: the eye of bible § 1.3 (core 0.035 u) is wider than a soldier's
    base (0.045 u), so it shrinks with the base and stays inside it (0.4 of the base, from
    0.015 to 0.035 u)."""
    core = min(0.035 * scale, max(0.015 * scale, 0.8 * half_base))
    return (core, 2.0 * core, 0.14, 0.0, 0.0)


class _AngleChange(m.Transform):
    """An Isosceles' vertex angle (and sides) changing: its corners move, every leaf follows
    (`Isosceles.angle_to`), read from the figure when it begins."""

    def __init__(self, fig: Isosceles, angle: float, side: float | None, pivot: str,
                 run_time: float) -> None:
        self.angle_end, self.side_end, self.pivot = angle, side, pivot
        self.look_end: Look | None = None
        super().__init__(fig, path_func=Path(), keys=(None, self._target), run_time=run_time)

    def _target(self, copy: Isosceles) -> Isosceles:
        side = _iso_shape(copy)[1] if self.side_end is None else self.side_end
        corners = copy._triangle(self.angle_end, side, self.pivot)
        copy.angle, copy.side = self.angle_end, side
        copy._move_corners(corners)
        copy._fit_eye()
        _equilateral_look(copy)
        copy._apply_look()
        self.look_end = copy.look
        return copy

    def begin(self) -> None:
        self.took_over = _moving(self.mobject, self._scene)
        super().begin()

    def finish(self) -> None:
        super().finish()
        fig = self.mobject
        # the angle and sides it reached (all the way, unless a tween begun later took the
        # figure over: then those it was left with)
        angle, side = _iso_shape(fig)
        want = fig.side if self.side_end is None else self.side_end
        done = abs(angle - self.angle_end) < 1e-6 and abs(side - want) < 1e-9
        fig.angle, fig.side = (self.angle_end, want) if done else (angle, side)
        fig._eye_spec = fig._shape_eye_spec()
        _equilateral_look(fig, paint=False)
        _settle(fig, self)


def _iso_shape(fig: Isosceles) -> tuple[float, float]:
    """An Isosceles' vertex angle (degrees) and equal sides as its corners give them now (its
    attributes, where they agree to 1e-9)."""
    v = fig.vertices()
    a, b = v[1] - v[0], v[2] - v[0]
    la, lb = float(np.linalg.norm(a[:2])), float(np.linalg.norm(b[:2]))
    side = (la + lb) / 2
    cos = float(np.dot(a[:2], b[:2])) / max(la * lb, 1e-18)
    angle = math.degrees(math.acos(min(1.0, max(-1.0, cos))))
    if abs(side - fig.side) < 1e-9:
        side = fig.side
    if abs(angle - fig.angle) < 1e-7:
        angle = fig.angle
    return angle, side


def _equilateral_look(fig: Isosceles, *, paint: bool = True) -> None:
    """At 60° an Isosceles is an Equilateral by shape: the people's edge and glow, round
    joints; below it, the Isosceles' again (only a glow it had by class is changed)."""
    eq = fig.angle >= 60.0 - 1e-9
    if eq:
        fig._edge_key = "edge"
        if fig.look.glow == "iso":
            fig.look = replace(fig.look, glow="people")
    else:
        fig.__dict__.pop("_edge_key", None)
        if fig.look.glow == "people" and fig.__dict__.get("_was_equilateral"):
            fig.look = replace(fig.look, glow="iso")
    fig.__dict__["_was_equilateral"] = eq
    joint = m.LineJointType.ROUND if eq else m.LineJointType.MITER
    for leaf in (*fig._piece_leaves(), *fig.submobjects[0].submobjects):
        leaf.joint_type = joint
    if paint:
        fig._apply_look()


class Woman(Figure):
    """A Woman: a straight line pointed at both ends, bright and lustrous at the front, fading
    behind (bible § 2.3). The line carries a stroke gradient whose frame is the pivot ring, so
    the ramp runs end to end at every heading (the 2D guide's gradient frame); her glow is
    three bands that gather at the front (t²), and her eye is the front point itself.

    Args:
        length: Units (1.00 grown, a girl 0.75, a tall Woman up to 1.09, newborn 0.09).
        heading: Radians, toward her front.
        **kw: `glow`, `lite`, `title`, `z` as for `Figure`.

    Attributes:
        length: Her length.
    """

    kind = "woman"
    _edge_key = "woman"
    _closed = False
    _gradient = True
    _eye_spec = (0.022, 0.04, 0.30, 0.075, 0.12)
    _pivot_count = 64

    def __init__(self, length: float = 1.0, *, heading: float = 0.0, **kw: Any) -> None:
        self.length = float(length)
        u = _u(heading)
        body = m.Line(-length / 2 * u, length / 2 * u)
        kw.setdefault("title", "a Woman")
        super().__init__(body, length / 2 * u, heading=heading, **kw)

    def _aura_count(self, lite: bool) -> int:
        return 2 if lite else 3

    def front(self) -> np.ndarray:
        if self._pieces is None:
            return self.submobjects[1].points[-1].copy()
        return self.submobjects[1].submobjects[-1].points[-1].copy()

    def back(self) -> np.ndarray:
        """Her back end."""
        body = self.submobjects[1]
        return (body if self._pieces is None else body.submobjects[0]).points[0].copy()

    def vertices(self) -> np.ndarray:
        return np.array([self.front(), self.back()])

    def _sides(self) -> list[tuple[np.ndarray, np.ndarray]]:
        return [(self.back(), self.front())]

    def _eye_spot(self, corners: np.ndarray | None = None) -> np.ndarray:
        return self.front() if corners is None else np.asarray(corners[0], dtype=float)

    def _hypothetical_outline(self) -> tuple[np.ndarray, np.ndarray | None]:
        return m.Line(self.back(), self.front()).points.copy(), None

    SHADE_FROM = 0.3
    """Where her shaded ends begin, as a fraction of her half-length from her middle (§ 9)."""

    def _shade(self, t: np.ndarray | float, amount: float | None = None) -> np.ndarray:
        """The shading of her ends at t (0 back, 1 front): 1 within 0.3 of her half-length of
        her middle, falling smoothly to 1 − shade at both ends (`shade_ends`); `amount` in
        place of her look's (what she shows during the tween, `_shown`)."""
        amount = self.look.shade if amount is None else float(amount)
        s = np.abs(2.0 * np.asarray(t, dtype=float) - 1.0)
        x = np.clip((s - self.SHADE_FROM) / (1.0 - self.SHADE_FROM), 0.0, 1.0)
        return 1.0 - amount * x * x * (3.0 - 2.0 * x)

    def _eye_gain(self) -> float:
        return float(self._shade(1.0)) if self.look.shade > 0 else 1.0

    def _seen_arrays(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Bible § 4.2: her body 0.35 at the back to 1.00 at the front, her front point a bump
        of 1.30, and her back point one of 0.35, all times her luster (s12 LR13) and her shaded
        ends (`shade_ends`, cut into eight segments, since the strip interpolates linearly).
        During a look tween both are what she shows (`_shown`), so the strip follows it."""
        k, amount = self._shown()
        if self.look.hypothetical or self._seen_visible() <= 0:
            return np.zeros((0, 2, 2)), np.zeros((0, 2)), np.zeros((0, 3)), np.zeros((0, 6))
        back, front = self.back()[:2], self.front()[:2]
        shaded = amount > 0
        pts = np.empty((2, 6))
        pts[0, :2], pts[0, 2] = front, 1.30 * k * (float(self._shade(1.0, amount))
                                                   if shaded else 1.0)
        pts[1, :2], pts[1, 2] = back, 0.35 * k * (float(self._shade(0.0, amount))
                                                  if shaded else 1.0)
        colors = None if self._pieces is None else self._piece_rgb()
        rgb_ends = (_EDGE_RGB, _EDGE_RGB) if colors is None else (colors[-1], colors[0])
        pts[0, 3:], pts[1, 3:] = rgb_ends
        if shaded:
            n = 8
            t = np.linspace(0.0, 1.0, n + 1)
            ends = back + t[:, None] * (front - back)
            seg = np.empty((n, 2, 2))
            seg[:, 0], seg[:, 1] = ends[:-1], ends[1:]
            lum_t = (0.35 + 0.65 * t) * k * self._shade(t, amount)
            lum = np.column_stack([lum_t[:-1], lum_t[1:]])
            if self._pieces is None:
                rgb = np.tile(_EDGE_RGB, (n, 1))
            else:  # painted halves, back first
                rgb = np.array([colors[0] if (j + 0.5) / n < 0.5 else colors[-1]
                                for j in range(n)])
            return seg, lum, rgb, pts
        if self._pieces is None:
            seg = np.empty((1, 2, 2))
            seg[0, 0], seg[0, 1] = back, front
            lum = np.array([[0.35 * k, 1.0 * k]])
            rgb = _EDGE_RGB.reshape(1, 3).copy()
        else:  # painted halves, back first
            mid = (back + front) / 2
            seg = np.empty((2, 2, 2))
            seg[0, 0], seg[0, 1], seg[1, 0], seg[1, 1] = back, mid, mid, front
            lum = np.array([[0.35 * k, 0.675 * k], [0.675 * k, 1.0 * k]])
            rgb = colors.copy()
        return seg, lum, rgb, pts

    def _bands(self, s: Shot) -> list[tuple[float, float]]:
        level = s.level
        if level.glow_scale <= 0:
            return []
        wg, og = st.GLOW_GAINS.get(self.look.glow, (1.0, 1.0))
        base = st.WOMAN_GLOW_LITE if (self.look.lite or level.lite) else st.WOMAN_GLOW
        return [(s.sw(px * wg * level.glow_scale), min(1.0, a * og)) for px, a in base]

    def _stop_t(self) -> np.ndarray:
        """Each gradient stop's place along her, 0 at the back to 1 at the front."""
        rho = self._ring_radius
        s = np.linspace(-rho, rho, _STOPS)
        return np.clip((s + self.length / 2) / self.length, 0.0, 1.0)

    def _paint_piece(self, leaf: m.VMobject, auras: list[m.VMobject], color: m.ManimColor,
                     gcolor: m.ManimColor, edge_w: float, edge_a: float,
                     bands: list[tuple[float, float]]) -> None:
        t = self._stop_t()
        shade = self._shade(t) if self.look.shade > 0 else 1.0
        body = (0.15 + 0.85 * t ** 1.6) * edge_a * shade
        leaf.stroke_rgbas = _rows(color, body)
        leaf.set_stroke(width=edge_w, family=False)
        leaf.set_stroke(width=0, opacity=0, background=True, family=False)
        for k, aura in enumerate(auras):
            w, a = bands[k] if k < len(bands) else (0.0, 0.0)
            aura.stroke_rgbas = _rows(gcolor, a * t ** 2 * shade)
            aura.set_stroke(width=w, family=False)
            aura.set_stroke(width=0, opacity=0, background=True, family=False)

    def shade_ends(self, amount: float, *, run_time: float = 1.5) -> m.Animation:
        """The Women's imitation of the Circles (§ 9, "shade off their extremities"): both
        ends of her line dim to 1 − `amount` from 0.3 of her half-length out, in the plan
        (her line, glow, and front point) and in what the strip sees (`seen()`), so seen
        broadside she shades off like a Circle (s09 LR4). It lasts until `shade_ends(0.0)`.

        Args:
            amount: How far the ends dim (0.7 in § 9; 0 restores her).
            run_time: Seconds.

        Returns:
            One tween.
        """
        return _LookTween(self, {"shade": float(amount)}, run_time)

    def sway(self, duration: float, *, style: str = "tick",
             amplitude: float | None = None) -> m.Animation:
        """Sway the back about the front point (§ 4): `tick` (1 Hz, ±8°, linear swings),
        `undulation` (0.6 Hz sine, ±10°, breathing ±30 %), `copy` (`tick` at ±7°, jittered).
        A Woman already `swaying` holds still for `duration` instead (her updater sways).

        Args:
            duration: Seconds.
            style: "tick", "undulation", or "copy".
            amplitude: Degrees, in place of the style's.

        Returns:
            One tween that returns her to where she began.
        """
        curve = sway_curve(style, duration, amplitude)
        half = self.length / 2

        def plan(f: Figure) -> _Choreo:
            if f._swaying():
                return f._start().hold(duration)
            return f._start().sway_hold(duration, curve, half)

        return self._move(plan)

    def swaying(self, style: str = "tick", amplitude: float | None = None, *,
                ramp: float = 0.4, seed: int = 0) -> m.Animation:
        """Start the § 4 back-sway and leave it running (s04 LR5, ruling 1: a Woman in
        public sways in every section): an instant animation that starts a per-frame
        updater swaying her back about her front point, its amplitude ramping in over
        `ramp`, through later lines and their pauses until `still()`. She walks, turns, and
        feels as usual meanwhile (her walks then add no sway of their own; plan them from
        where she stands). The plays it runs through are computed frame by frame. A second
        call changes the style, carrying on from her present angle.

        Args:
            style: "tick" (the street), "undulation" (ladies of Circular rank), or "copy"
                (the aspiring Isosceles' wife).
            amplitude: Degrees, in place of the style's.
            ramp: Seconds over which the sway comes in.
            seed: The jitter's seed (`copy`).

        Returns:
            An instant animation (give it to a cue, a line, or a beat).
        """
        wave = _sway_wave(style, amplitude, seed)  # checks the style now
        fig = self

        def start(scene: m.Scene | None) -> None:
            old = _behavior(fig, "sway")
            # from her present angle: another sway's, or one a cleared shot left her in
            carry = fig._sway_offset()
            if old is not None:
                fig.remove_updater(old)
            state = _Sway(wave, None, float(ramp), carry=carry)

            def sway(mob: Woman) -> None:
                now = float(clock.now)
                d = state.angle(now) - mob._sway_offset()
                if abs(d) > 1e-12:
                    mob._sway_by(d)
                if state.done(now):
                    mob.remove_updater(sway)

            sway._flatland = "sway"  # type: ignore[attr-defined]
            sway._state = state  # type: ignore[attr-defined]
            fig.add_updater(sway)

        return _Instant(start)

    def still(self, *, ramp: float = 0.4) -> m.Animation:
        """End `swaying` (an instant animation): the sway ramps out over `ramp` seconds and
        she ends exactly as she stood, then the updater goes."""
        fig = self

        def stop(scene: m.Scene | None) -> None:
            u = _behavior(fig, "sway")
            if u is not None:
                u._state.stopping = True  # type: ignore[attr-defined]
                u._state.ramp_out = float(ramp)  # type: ignore[attr-defined]

        return _Instant(stop)

    def unsway(self) -> Self:
        """Stand her as she stood, at once: a running sway (`swaying`) ends and her back
        returns to her line's unswayed place, her front point kept. For a cut (the scene's
        `clear_shot`, which clears updaters, would otherwise leave her turned mid-swing, up to
        8°); a play uses `still()`.

        Returns:
            Herself.
        """
        u = _behavior(self, "sway")
        if u is not None:
            self.remove_updater(u)
        off = self._sway_offset()
        if abs(off) > 1e-12:
            self._sway_by(-off)
        return self

    def _sway_by(self, d: float) -> None:
        """Turn her body (not her pivot ring) by d about her front point: her sway."""
        f = self.front()
        c0 = self.centroid()
        for sub in self.submobjects[:3]:
            sub.rotate(d, about_point=f)
        self.submobjects[3].shift(f + _rot2(d) @ (c0 - f) - c0)

    def walk_to(self, target: np.ndarray | m.Mobject, *, speed: float = WALK,
                sway: str | None = "tick", **kw: Any) -> m.Animation:
        """Walk as `Figure.walk_to`; with `sway`, her back swings about her front point as she
        goes, the front keeping its course (one tween, not the contract's procedure).

        Args:
            target: Where her centroid ends.
            speed: Units per second.
            sway: A sway style, or None.
            **kw: `turn`, `end_heading`, `amplitude`, `seed`.

        Returns:
            One tween.
        """
        q = _point(target)
        turn = kw.pop("turn", True)
        end_heading = kw.pop("end_heading", None)
        amplitude = kw.pop("amplitude", None)
        seed = kw.pop("seed", 0)
        if kw:
            raise TypeError(f"unknown keywords: {', '.join(kw)}")
        return self._move(lambda f: f._plan_walk([q], speed, turn, end_heading, sway,
                                                 amplitude, seed))

    def walk(self, path: Sequence[np.ndarray], *, speed: float = WALK,
             sway: str | None = "tick") -> m.Animation:
        """Walk through points in turn, swaying on each leg (see `walk_to`)."""
        pts = [_point(q) for q in path]
        return self._move(lambda f: f._plan_walk(pts, speed, True, None, sway))

    def _leg(self, ch: _Choreo, q: np.ndarray, speed: float, sway: str | None,
             amplitude: float | None, seed: int) -> None:
        if sway is None or self._swaying():  # a running `swaying` sways her already
            ch.move_to(q, speed)
            return
        D = float(np.linalg.norm((q - ch.c)[:2]))
        T = D / speed if D < 2.0 else D / speed + 0.3
        ch.move_to(q, speed, run_time=T, sway=sway_curve(sway, T, amplitude, seed),
                   half=self.length / 2)

    def peace_cry(self, duration: float, *, rings: bool = True, hum: bool = False,
                  pan: float = 0.0) -> m.Animation:
        """The Peace-cry (§ 4): faint rings from her front point, one every 0.8 s, radius 0.06
        to 0.7 u in 1.4 s, `STONE` at 0.25 fading out. A procedure (the rings leave her front
        point wherever she is as each is sent). The hum is the cue sheet's ambience bed
        (docs/sound.md); `hum=True` adds `sfx.peacecry` here instead.

        Args:
            duration: Seconds.
            rings: Show the rings.
            hum: Add the hum.
            pan: The hum's pan, -1 to 1.

        Returns:
            The Peace-cry.
        """
        parts: list[m.Animation] = []
        if rings:
            parts.append(_PeaceCry(self, duration))
        else:
            parts.append(m.Wait(duration))
        if hum:
            snd = _sound(lambda: __import__("flatland.sfx", fromlist=["peacecry"]).peacecry(
                duration, pan=pan))
            if snd is not None:
                parts.append(snd)
        return m.AnimationGroup(*parts) if len(parts) > 1 else parts[0]


_RING24 = np.column_stack([np.cos(np.arange(24) * 2 * np.pi / 24),
                           np.sin(np.arange(24) * 2 * np.pi / 24)])


def _circle_corners(fig: Figure) -> np.ndarray:
    """24 points on a circle's rim in the plane, counterclockwise from its front."""
    c = fig.centroid()
    d = fig.front() - c
    rot = np.array([[d[0], -d[1]], [d[1], d[0]]])  # a turn to the front, times the radius
    return _RING24 @ rot.T + c[:2]


def _circle_vertices(fig: Figure) -> np.ndarray:
    out = np.zeros((24, 3))
    out[:, :2] = _circle_corners(fig)
    out[:, 2] = fig.centroid()[2]
    return out


def _rows(color: m.ManimColor, alphas: np.ndarray) -> np.ndarray:
    rgb = np.array(m.ManimColor(color).to_rgb(), dtype=float)
    rows = np.empty((len(alphas), 4))
    rows[:, :3] = rgb
    rows[:, 3] = np.clip(alphas, 0.0, 1.0)
    return rows


class _PeaceCry(m.Animation):
    """The Peace-cry's rings, frame by frame: each leaves the Woman's front point as it is
    when the ring is sent. Two rings are reused, since one lives 1.4 s and they leave every
    0.8 s."""

    PERIOD, LIFE, R0, R1, ALPHA = 0.8, 1.4, 0.06, 0.7, 0.25

    def __init__(self, woman: Woman, duration: float) -> None:
        self.woman = woman
        self.count = max(1, int(math.floor(duration / self.PERIOD)) + 1)
        width = st.shot().sw(1.5)
        rings = []
        for _ in range(2):
            ring = m.Circle(radius=self.R0).set_fill(opacity=0)
            ring.set_stroke(STONE, width=width, opacity=0.0).set_z_index(Z.UNDER)
            rings.append(ring)
        self._state = [(np.zeros(3), self.R0) for _ in rings]
        self._sent: dict[int, np.ndarray] = {}
        super().__init__(m.VGroup(*rings), run_time=duration, rate_func=m.linear,
                         introducer=True, remover=True)

    def begin(self) -> None:
        super().begin()
        self._sent = {}

    def interpolate_mobject(self, alpha: float) -> None:
        t = alpha * self.run_time
        for i, ring in enumerate(self.mobject.submobjects):
            ks = [k for k in range(i, self.count, 2) if k * self.PERIOD <= t]
            shown = False
            if ks:
                k = ks[-1]
                age = t - k * self.PERIOD
                if age < self.LIFE:
                    if k not in self._sent:
                        self._sent[k] = self.woman.front()
                    s = age / self.LIFE
                    r = self.R0 + (self.R1 - self.R0) * (1 - (1 - s) ** 2)
                    self._place(i, ring, self._sent[k], r)
                    ring.set_stroke(opacity=self.ALPHA * (1 - s), family=False)
                    shown = True
            if not shown:
                ring.set_stroke(opacity=0.0, family=False)

    def _place(self, i: int, ring: m.Mobject, center: np.ndarray, r: float) -> None:
        c0, r0 = self._state[i]
        if not np.allclose(c0, ring.points.mean(axis=0), atol=1e-6):
            c0 = ring.points.mean(axis=0)
            r0 = float(np.linalg.norm(ring.points[0] - c0))
        ring.scale(r / max(r0, 1e-9), about_point=c0)
        ring.shift(center - c0)
        self._state[i] = (np.asarray(center, dtype=float).copy(), r)


class Priest(Figure):
    """A Priest, a Circle (§ 11): a true circle at every scale up to CLOSE; at DETAIL his
    outline becomes the regular polygon of his side count, so the facets resolve.

    Args:
        R: Radius (0.52: a perimeter of three feet).
        sides: His side count, never shown otherwise (300 to 700; 10,000 "by courtesy").
        heading: Radians, toward his eye.
        **kw: `glow`, `lite`, `title`, `z` as for `Figure`.

    Attributes:
        sides: His side count.
    """

    kind = "priest"

    def __init__(self, *, R: float = 0.52, sides: int = 600, heading: float = np.pi / 2,
                 **kw: Any) -> None:
        self.R, self.sides = float(R), int(sides)
        self._faceted = False
        body = m.Circle(radius=R).rotate(heading, about_point=_ORIGIN)
        kw.setdefault("title", "a Circle")
        inset = 0.06 * float(kw.get("scale", 1.0))
        super().__init__(body, (R - inset) * _u(heading), heading=heading, **kw)

    def vertices(self) -> np.ndarray:
        """24 points on the rim, counterclockwise from the eye (bible § 4.2: 24 chords)."""
        return _circle_vertices(self)

    def _corners(self) -> np.ndarray:
        return _circle_corners(self)

    def _eye_spot(self, corners: np.ndarray | None = None) -> np.ndarray:
        """On the rim at the front, inset 0.06 u (bible § 2.2)."""
        c = self.centroid()
        r = float(np.linalg.norm((self.front() - c)[:2]))
        return c + (r - 0.06 * self.look.scale) * _u(self.heading)

    def _hypothetical_outline(self) -> tuple[np.ndarray, np.ndarray | None]:
        return self._outline().points.copy(), None  # a circle's arcs are already even

    def facets(self) -> m.VMobject:
        """A regular polygon of min(sides, 2000) sides in his place and style."""
        poly = m.RegularPolygon(min(self.sides, 2000), radius=self.R, start_angle=self.heading)
        poly.move_to(self.centroid())
        poly.match_style(self[1])
        poly.joint_type = m.LineJointType.ROUND
        return poly

    def restroke(self, shot: Shot | None = None) -> Self:
        s = st.shot() if shot is None else shot
        want = s.level.name == "detail"
        if want != getattr(self, "_faceted", False) and len(self) == 4:
            self._facet(want)
        return super().restroke(s)

    def _facet(self, on: bool) -> None:
        c, h = self.centroid(), self.heading
        r = float(np.linalg.norm(self.front() - c))
        if on:
            shape = m.RegularPolygon(min(self.sides, 2000), radius=r, start_angle=h)
        else:
            shape = m.Circle(radius=r).rotate(h, about_point=_ORIGIN)
        pts = shape.points + c
        for leaf in (*self._piece_leaves(), *self[0]):
            if self._pieces is None:
                leaf.set_points(pts)
        self._faceted = on


class Irregular(Figure):
    """An Irregular: same edge and glow, unequal sides the only mark (bible § 2.6).

    Args:
        vertices: The corners in order (either winding).
        front: Which vertex is the front (the eye sits 0.10 u inside it along its bisector).
        **kw: `heading` (turns the figure so its front points there), `glow`, `lite`,
            `title`, `z` as for `Figure`.
    """

    kind = "irregular"

    def __init__(self, vertices: Sequence[np.ndarray], *, front: int = 0, **kw: Any) -> None:
        v = np.array([_point(q) for q in vertices], dtype=float)
        k = len(v)
        if k < 3:
            raise ValueError("an Irregular needs three or more vertices")
        front %= k
        x, y = v[:, 0], v[:, 1]
        if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0:
            v = v[::-1]
            front = k - 1 - front
        v = np.roll(v, -front, axis=0)
        c = _area_centroid(v)
        heading = _angle(v[0] - c)
        want = kw.pop("heading", None)
        if want is not None:
            v = c + (v - c) @ _rot2(want - heading).T
            heading = want
        b = (v[-1] - v[0]) / np.linalg.norm(v[-1] - v[0]) + (v[1] - v[0]) / np.linalg.norm(
            v[1] - v[0])
        if np.linalg.norm(b) < 1e-9 or np.dot(b, c - v[0]) < 0:
            b = c - v[0]
        eye = v[0] + 0.10 * float(kw.get("scale", 1.0)) * b / np.linalg.norm(b)
        kw.setdefault("title", "an Irregular")
        super().__init__(m.Polygon(*v), eye, heading=heading, **kw)

    @classmethod
    def perturbed(cls, n: int, *, R: float = 0.5, jitter: float = 0.12,
                  angle_jitter: float = 8.0, seed: int = 0, **kw: Any) -> Irregular:
        """The regular n-gon with each vertex radius moved by ±8 % to ±15 % and each angle by
        ±5° to ±10° (scaled by `jitter` / 0.12 and `angle_jitter` / 8), with at least one
        side 25 % longer than another (bible § 2.6), centered on the origin.

        Args:
            n: Sides.
            R: The regular figure's circumradius.
            jitter: Typical radius change, as a fraction.
            angle_jitter: Typical angle change, in degrees.
            seed: The seed.
            **kw: As for `Irregular` (`heading` turns it; default π/2).

        Returns:
            The figure.
        """
        rng = np.random.default_rng(seed)
        heading = kw.pop("heading", np.pi / 2)
        lo, hi = 0.08 * jitter / 0.12, 0.15 * jitter / 0.12
        alo, ahi = 5.0 * angle_jitter / 8.0, 10.0 * angle_jitter / 8.0
        for _ in range(200):
            radii = R * (1 + rng.choice([-1, 1], n) * rng.uniform(lo, hi, n))
            turns = np.radians(rng.choice([-1, 1], n) * rng.uniform(alo, ahi, n))
            turns[0] = 0.0
            a = heading + 2 * np.pi * np.arange(n) / n + turns
            v = np.column_stack([radii * np.cos(a), radii * np.sin(a), np.zeros(n)])
            sides = np.linalg.norm(np.roll(v, -1, axis=0) - v, axis=1)
            if sides.max() >= 1.25 * sides.min() or jitter < 0.05:
                break
        fig = cls(list(v), front=0, **kw)
        return fig.move_to(_ORIGIN)

    @classmethod
    def wandering(cls, n: int = 24, *, R: float = 0.52, amount: float = 0.06, seed: int = 9,
                  **kw: Any) -> Irregular:
        """A polygon whose radius wanders smoothly by ±`amount` (the Irregular Circle who
        wrote the Bill, § 9: a lopsided 24-gon)."""
        rng = np.random.default_rng(seed)
        heading = kw.pop("heading", np.pi / 2)
        p2, p3 = rng.uniform(0, 2 * np.pi, 2)
        a = 2 * np.pi * np.arange(n) / n
        # the second and third harmonics: a first harmonic only moves a circle's center
        wobble = 0.6 * np.sin(2 * a + p2) + 0.4 * np.sin(3 * a + p3)
        r = R * (1 + amount * wobble / np.abs(wobble).max())
        ang = heading + a
        v = np.column_stack([r * np.cos(ang), r * np.sin(ang), np.zeros(n)])
        kw.setdefault("title", "the Irregular Circle")
        return cls(list(v), front=0, **kw).move_to(_ORIGIN)


class Section(Figure):
    """The Sphere where he cuts the plane: a circle of radius sqrt(R² − h²), glow "pearl".

    The radius changes by scaling the outline and glow (stroke widths stay), the eye riding
    the rim; at |h| ≥ R he is not in the plane and the figure is transparent (fading over the
    last 0.03 u of height).

    Args:
        R: The Sphere's radius (0.591: thirteen inches across).
        h: Height of his center above the plane.
        heading: Radians, toward his eye.
        **kw: `glow`, `lite`, `title`, `z` as for `Figure`.

    Attributes:
        h: The present height.
    """

    kind = "section"
    FADE = 0.03

    def __init__(self, *, R: float = 0.591, h: float = 0.0, heading: float = np.pi / 2,
                 **kw: Any) -> None:
        self.R = float(R)
        r = max(0.002, self.radius_at(h, R))
        body = m.Circle(radius=r).rotate(heading, about_point=_ORIGIN)
        kw.setdefault("glow", "pearl")
        kw.setdefault("title", "the Stranger")
        super().__init__(body, r * (1 - 0.06 / R) * _u(heading), heading=heading, **kw)
        self.h = 0.0
        self.at(h)

    def _reach(self, body: m.VMobject, center: np.ndarray, eye_at: np.ndarray | None) -> float:
        return self.R + 0.02

    def vertices(self) -> np.ndarray:
        """24 points on the rim, counterclockwise from the eye."""
        return _circle_vertices(self)

    def _corners(self) -> np.ndarray:
        return _circle_corners(self)

    def _eye_spot(self, corners: np.ndarray | None = None) -> np.ndarray:
        c = self.centroid()
        r = float(np.linalg.norm((self.front() - c)[:2]))
        return c + r * (1 - 0.06 / self.R) * _u(self.heading)

    def _hypothetical_outline(self) -> tuple[np.ndarray, np.ndarray | None]:
        return self._outline().points.copy(), None  # a circle's arcs are already even

    def _set_ring(self, center: np.ndarray, heading: float) -> None:
        ring = PivotRing(center, (self.R + 0.02) / math.cos(math.pi / self._pivot_count),
                         self._pivot_count, phase=heading)
        self.submobjects[3].set_points(ring.points)

    def _grown(self, k: float) -> None:
        super()._grown(k)
        self.h *= k  # radius k·sqrt(R² − h²) is the section of a Sphere k times as large

    def height(self) -> float:
        """His center's signed height above the plane now (h > 0 above), also while a
        `pass_to` plays: an updater (a side view, `dg.sphere_side.follow`) reads it at every
        frame (s15 #3, s17 LR1; the radius alone cannot give the sign). It follows the pass
        as drawn, also inside a group that a line stretches to its words."""
        run = self.__dict__.get("_passing")
        if run is not None:
            h0, h1, progress = run
            return h0 + (h1 - h0) * progress
        return self.h

    @staticmethod
    def radius_at(h: float, R: float = 0.591) -> float:
        """The section's radius at height h: sqrt(max(0, R² − h²))."""
        return math.sqrt(max(0.0, R * R - h * h))

    def _visible_at(self, h: float) -> float:
        return float(np.clip((self.R - abs(h)) / self.FADE, 0.0, 1.0))

    def _seen_visible(self) -> float:
        """While a pass plays, his visibility at the height it has drawn him at (`height`),
        because `look.visible` changes only when the pass ends. So a pass that comes in from out
        of the plane (s16.080, s17.022) is seen to grow and fade in with the plan, and one that
        goes out to fade with it, rather than staying unseen to its end or seen to its end."""
        if self.__dict__.get("_passing") is not None:
            return self._visible_at(self.height())
        return super()._seen_visible()

    def at(self, h: float) -> Self:
        """Set the height at once: the radius follows, the eye rides the rim."""
        c = self.centroid()
        r_new = max(0.002, self.radius_at(h, self.R))
        r_cur = float(np.linalg.norm(self.front() - c))
        k = r_new / max(r_cur, 1e-9)
        for leaf in (*self._piece_leaves(), *self[0]):
            leaf.scale(k, about_point=c)
        fill = self._fill_leaf()
        if fill is not None and fill not in self._piece_leaves():
            fill.scale(k, about_point=c)
        eye = self._eye_leaf()
        if eye is not None:
            u = (self.front() - c) / r_new
            eye.shift(c + r_new * (1 - 0.06 / self.R) * u - eye.points.mean(axis=0))
        self.h = float(h)
        self._h_plan = float(h)
        return self._set_look(visible=self._visible_at(h))

    def pass_to(self, h: float, *, speed: float = 0.4, run_time: float | None = None
                ) -> m.Animation:
        """Rise or sink to height h at `speed` (u/s), the radius following sqrt(R² − h(t)²).

        One tween with a keyframe every 1/30 s (a pass through h = 0 needs no `Succession`);
        the radius never goes below 0.002 and the figure is transparent at |h| ≥ R. It
        starts from his height when it begins; its run time at `speed` is measured from
        the height the pass written before it ends at, so passes in a `Succession` (s15.038,
        s16.002) each keep the speed.

        Args:
            h: The height to reach.
            speed: Units per second (bible § 2.7: 0.4 unless the text hurries him).
            run_time: Seconds, in place of the speed's.

        Returns:
            One tween.
        """
        start = float(self.__dict__.get("_h_plan", self.h))
        T = run_time if run_time is not None else max(0.1, abs(h - start) / speed)
        self._h_plan = float(h)
        return _SectionPass(self, float(h), T)


class _SectionPass(m.Transform):
    """A Section's change of height as keyframes, read from its height when it begins."""

    def __init__(self, section: Section, h: float, run_time: float) -> None:
        self.h_end = h
        super().__init__(section, path_func=Path(), keys=(None, partial(_section_at, h)),
                         run_time=run_time, rate_func=m.linear)

    def begin(self) -> None:
        self.took_over = _moving(self.mobject, self._scene)
        h0 = self.mobject.h
        n = max(2, math.ceil(self.run_time * 30))
        hs = [h0 + (self.h_end - h0) * i / n for i in range(1, n + 1)]
        self.keys = (None, *(partial(_section_at, hh) for hh in hs))
        # what `Section.height()` reads while the pass plays: its progress through the keys
        # as drawn, recorded by its rate function (an updater makes the scene compute every
        # frame, and the pass then begins at its own moment, its window as a group laid it)
        state = [h0, self.h_end, 0.0]
        rate = getattr(self.rate_func, "_inner", self.rate_func)

        def drawn(alpha: float) -> float:
            value = float(rate(alpha))
            state[2] = value
            return value

        drawn._inner = rate  # type: ignore[attr-defined]
        self.rate_func = drawn
        self.mobject.__dict__["_passing"] = state
        super().begin()

    def finish(self) -> None:
        super().finish()
        sec = self.mobject
        sec.__dict__.pop("_passing", None)
        sec.h = self.h_end
        sec.look = replace(sec.look, visible=sec._visible_at(self.h_end))
        _settle(sec, self)


def _section_at(h: float, copy: Section) -> Section:
    return copy.at(h)


# ── crowds ──────────────────────────────────────────────────────────────────────────────

DEFAULT_MIX = {
    "woman": 0.40,
    "soldier": 0.15,
    "workman": 0.15,
    "tradesman": 0.12,
    "square": 0.07,
    "pentagon": 0.05,
    "hexagon": 0.04,
    "priest": 0.02,
}
"""A street's mix by § 3's ranks (bible § 11.3)."""


class Crowd(m.VGroup):
    """Many figures moved together by tweens (bible § 13.2: never one updater per member).

    Args:
        members: The figures.
    """

    def __init__(self, members: Sequence[Figure]) -> None:
        super().__init__(*members)

    @property
    def members(self) -> list[Figure]:
        """The figures, in order."""
        return [f for f in self.submobjects if isinstance(f, Figure)]

    def restroke(self, shot: Shot | None = None) -> Crowd:
        """Reset every member's strokes for a shot (a crowd is styled, bible § 11.1)."""
        for f in self.members:
            f.restroke(shot)
        return self

    @classmethod
    def random(
        cls,
        n: int,
        *,
        area: tuple[float, float, float, float],
        mix: dict[str, float] | None = None,
        seed: int = 0,
        lite: bool = True,
        avoid: Sequence[m.Mobject] = (),
    ) -> Crowd:
        """A crowd of `n` figures in `area` (x0, y0, x1, y1), kinds drawn from `mix`, random
        headings, 0.4 u clear of each other's enclosing circles and of `avoid`'s boxes.

        Args:
            n: How many.
            area: The rectangle (x0, y0, x1, y1).
            mix: Kind (as for `make`) to weight; default `DEFAULT_MIX`.
            seed: The seed.
            lite: Lite glow (background figures).
            avoid: Mobjects whose bounding boxes stay clear.

        Returns:
            The crowd.
        """
        rng = np.random.default_rng(seed)
        mix = DEFAULT_MIX if mix is None else mix
        kinds = list(mix)
        w = np.array([mix[k] for k in kinds], dtype=float)
        w = w / w.sum()
        x0, y0, x1, y1 = area
        boxes = []
        for mob in avoid:
            box = mob.boundary_box()
            if box is not None:
                boxes.append(box)
        placed: list[tuple[np.ndarray, float]] = []
        members: list[Figure] = []
        gap = 0.4
        for i in range(n):
            kind = kinds[int(rng.choice(len(kinds), p=w))]
            fig = make(kind, heading=float(rng.uniform(-np.pi, np.pi)), lite=lite)
            r = fig.radius()
            for attempt in range(400):
                g = gap if attempt < 300 else gap * 0.25
                q = np.array([rng.uniform(x0 + r, x1 - r), rng.uniform(y0 + r, y1 - r), 0.0])
                if any(np.linalg.norm(q - c) < r + rc + g for c, rc in placed):
                    continue
                if any(b[0][0] - r - g < q[0] < b[1][0] + r + g
                       and b[0][1] - r - g < q[1] < b[1][1] + r + g for b in boxes):
                    continue
                break
            fig.move_to(q)
            placed.append((q, r))
            members.append(fig)
        return cls(members)

    def mill(self, duration: float, *, reach: float = 1.5, seed: int = 0,
             sway: str | None = "tick") -> m.Animation:
        """Mill about: each member waits a moment, turns, and walks at 0.4 u/s to a free point
        within `reach`, then stands; pure tweens, one per member. Women sway as they go.

        Args:
            duration: Seconds.
            reach: How far a member may go.
            seed: The seed.
            sway: The Women's sway style, or None.

        Returns:
            The milling.
        """
        rng = np.random.default_rng(seed)
        members = self.members
        here = [f.centroid() for f in members]
        radii = [f.radius() for f in members]
        goals = list(here)
        anims: list[m.Animation] = []
        for i, f in enumerate(members):
            delay = float(rng.uniform(0.0, 0.25 * duration))
            goal = here[i]
            for _ in range(30):
                a = rng.uniform(-np.pi, np.pi)
                d = rng.uniform(0.3 * reach, reach)
                q = here[i] + d * _u(a)
                ok = all(np.linalg.norm(q - goals[j]) >= radii[i] + radii[j] + 0.2
                         and np.linalg.norm(q - here[j]) >= radii[i] + radii[j] + 0.1
                         for j in range(len(members)) if j != i)
                if ok:
                    goal = q
                    break
            goals[i] = goal
            leg = goal - here[i]
            dist = float(np.linalg.norm(leg[:2]))
            if dist < 1e-6:
                continue
            turn_t = max(MIN_TURN, abs(_wrap(_angle(leg) - f.heading)) / TURN)
            budget = duration - delay - turn_t
            if budget <= 0.2:
                continue
            if dist / MILL > budget:
                goal = here[i] + leg / dist * budget * MILL * 0.95
            anims.append(_mill_motion(f, delay, goal, duration, sway, int(rng.integers(1 << 30))))
        return m.AnimationGroup(*anims) if anims else m.Wait(duration)

    @classmethod
    def dots(cls, n: int, area: tuple[float, float, float, float], *, opacity: float = 0.5,
             seed: int = 0, px: float = 2.5) -> Any:
        """A distant crowd (bible § 13.2, rule 5): `chroma.Populace`'s unpainted form, one
        `PMobject` of `n` `EDGE` dots about `px` pixels across at every width, seeded, at
        least 0.6 u apart where the area allows (closer when `n` does not fit), each tagged
        with a class of `DEFAULT_MIX` so the Populace's own animations can sort them. It
        moves by tweens of the whole (`dots.animate.shift(...)`).

        Args:
            n: How many dots.
            area: The rectangle (x0, y0, x1, y1).
            opacity: The dots' opacity.
            seed: The seed.
            px: The dots' size in master pixels.

        Returns:
            The `chroma.Populace`.
        """
        from flatland import chroma

        rng = np.random.default_rng(seed)
        points = _spread_points(int(n), area, rng)
        kinds_all = list(DEFAULT_MIX)
        w = np.array([DEFAULT_MIX[k] for k in kinds_all], dtype=float)
        kinds = [kinds_all[i] for i in rng.choice(len(kinds_all), size=len(points), p=w / w.sum())]
        return chroma.Populace.from_points(points, None, kinds=kinds, px=float(px),
                                           opacity=float(opacity), seed=int(seed))

    def drift(self, velocity: np.ndarray, duration: float) -> m.Animation:
        """Everyone slides together at `velocity` (u/s) for `duration` seconds."""
        v = np.asarray(velocity, dtype=float)
        v = np.array([v[0], v[1], v[2] if len(v) > 2 else 0.0])
        return self.animate(run_time=duration, rate_func=m.linear).shift(v * duration)

    def make_way(self, around: np.ndarray, radius: float, *, run_time: float = 1.2
                 ) -> m.Animation:
        """Members within `radius` of `around` glide straight out of the circle (§ 8: a crowd
        parts for Chromatistes)."""
        c = _point(around)
        anims: list[m.Animation] = []
        for f in self.members:
            q = f.centroid()
            d = q - c
            n = float(np.linalg.norm(d[:2]))
            need = radius + f.radius() + 0.1
            if n >= need:
                continue
            e = d / n if n > 1e-6 else _u(f.heading)
            anims.append(f.animate(run_time=run_time).shift(e * (need - n)))
        return m.AnimationGroup(*anims) if anims else m.Wait(run_time)


def _spread_points(n: int, area: tuple[float, float, float, float],
                   rng: np.random.Generator, gap: float = 0.6) -> np.ndarray:
    """n seeded points in a rectangle, one in each of n cells of a grid drawn at random and
    jittered within its cell, so neighbors stay at least `gap` apart (0.4 of a cell) where
    the area allows, and closer, evenly, where n does not fit."""
    x0, y0, x1, y1 = area
    w, h = max(x1 - x0, 1e-6), max(y1 - y0, 1e-6)
    if n <= 0:
        return np.zeros((0, 3))
    cell = gap / 0.4
    cols, rows = math.floor(w / cell), math.floor(h / cell)
    if cols * rows < n:
        cell = math.sqrt(w * h / n)
        cols, rows = max(1, math.floor(w / cell)), max(1, math.floor(h / cell))
        while cols * rows < n:
            cell *= 0.98
            cols, rows = max(1, math.floor(w / cell)), max(1, math.floor(h / cell))
    cw, ch = w / cols, h / rows
    chosen = rng.choice(cols * rows, size=n, replace=False)
    i, j = chosen % cols, chosen // cols
    jx = rng.uniform(-0.3, 0.3, n) * cw
    jy = rng.uniform(-0.3, 0.3, n) * ch
    return np.column_stack([x0 + (i + 0.5) * cw + jx, y0 + (j + 0.5) * ch + jy, np.zeros(n)])


def _mill_motion(f: Figure, delay: float, goal: np.ndarray, duration: float,
                 sway: str | None, seed: int) -> m.Animation:
    def plan(fig: Figure) -> _Choreo:
        ch = fig._start()
        ch.hold(delay)
        d = goal - ch.c
        ch.turn_to(_angle(d))
        if isinstance(fig, Woman) and sway is not None and not fig._swaying():
            D = float(np.linalg.norm(d[:2]))
            T = D / MILL
            ch.move_to(goal, MILL, profile="smooth", run_time=T,
                       sway=sway_curve(sway, T, None, seed), half=fig.length / 2)
        else:
            ch.move_to(goal, MILL, profile="smooth")
        if ch.duration < duration:
            ch.hold(duration - ch.duration)
        return ch

    return f._move(plan)


# ── who is who (bible § 2.8) and kinds (bible § 11.3) ───────────────────────────────────

_CLASS_TITLES = {3: "an Equilateral", 4: "a Square", 5: "a Pentagon", 6: "a Hexagon"}


def make(kind: str, **kw: Any) -> Figure:
    """A figure of a kind: `woman`, `girl`, `soldier`, `workman` (4°), `degraded` (0.65°),
    `specimen:<degrees>`, `police_low`, `police_good`, `police_cheap`, `servant`, `page`,
    `tradesman`, `square`, `pentagon`, `hexagon`, `polygon:<n>`, `priest`, `chief_circle`,
    `irregular:<n>`.

    Args:
        kind: The kind.
        **kw: Passed to the class (`heading`, `lite`, `title`, `z`, `seed` for irregulars;
            `side` overrides the Isosceles kinds' own side, as for a small Working Man).

    Returns:
        The figure, centered on the origin.
    """
    name, _, arg = kind.partition(":")
    if name == "woman":
        return Woman(1.0, **kw)
    if name == "girl":
        kw.setdefault("title", "a girl")
        return Woman(0.75, **kw)
    iso = {"soldier": (2.6, 1.0, "a Soldier"), "workman": (4.0, 1.0, "a Working Man"),
           "degraded": (0.65, 1.0, "an Isosceles"), "police_low": (3.0, 1.0, "a policeman"),
           "police_good": (55.0, 1.0, "a policeman"), "police_cheap": (2.5, 1.0, "a policeman"),
           "servant": (8.0, 1.0, "a servant"), "page": (6.0, 0.70, "the Page")}
    if name in iso:
        angle, side, title = iso[name]
        kw.setdefault("title", title)
        side = kw.pop("side", side)  # a smaller one (s06's `make("workman", side=0.7)`)
        return Isosceles(angle, side=side, **kw)
    if name == "specimen":
        kw.setdefault("title", "a Specimen")
        return Isosceles(float(arg or 2.6), **kw)
    regular = {"tradesman": 3, "square": 4, "pentagon": 5, "hexagon": 6}
    if name in regular:
        return Regular(regular[name], **kw)
    if name == "polygon":
        return Regular(int(arg or 8), **kw)
    if name == "priest":
        return Priest(**kw)
    if name == "chief_circle":
        kw.setdefault("title", "the Chief Circle")
        return Priest(sides=10000, **kw)
    if name == "irregular":
        seed = kw.pop("seed", 0)
        return Irregular.perturbed(int(arg or 4), seed=seed, **kw)
    raise ValueError(f"no kind of figure called {kind!r}")


def _painted_chromatistes(**kw: Any) -> Figure:
    from flatland import chroma

    kw.setdefault("title", "Chromatistes")
    return chroma.painted(Regular(5, **kw))


def _impostor(**kw: Any) -> Figure:
    from flatland import chroma

    kw.setdefault("title", "the impostor")
    return chroma.painted(Isosceles(4.0, **kw), chroma.IMPOSTOR)


def _from(module: str, name: str, *args: Any) -> Callable[..., Any]:
    def build(**kw: Any) -> Any:
        mod = __import__(f"flatland.{module}", fromlist=[name])
        return getattr(mod, name)(*args, **kw)

    return build


def _never(**kw: Any) -> Figure:
    raise ValueError("the herald is never shown; he is a voice only (bible § 2.8)")


def _with(build: Callable[..., Figure], **fixed: Any) -> Callable[..., Figure]:
    def make_one(**kw: Any) -> Figure:
        luster = kw.pop("luster", fixed.get("luster"))
        eye = kw.pop("eye", fixed.get("eye"))
        args = {k: v for k, v in fixed.items() if k not in ("luster", "eye")} | kw
        fig = build(**args)
        if luster is not None:
            fig.set_luster(luster)
        if eye is not None:
            fig.set_eye(eye)
        return fig

    return make_one


CHARACTERS: dict[str, Callable[..., Any]] = {
    "square": _with(Regular, n=4, R=0.5, glow="gold", z=Z.HERO, title="the Square"),
    "wife": _with(Woman, length=1.0, title="the Wife"),
    "daughter": _with(Woman, length=0.92, title="the Daughter"),
    **{f"son_{i}": _with(Regular, n=5, R=0.5, title="a Son") for i in range(1, 5)},
    "grandson": _with(Regular, n=6, R=0.40, luster=1.1, eye=1.2, title="the Grandson"),
    "grandson2": _with(Regular, n=6, R=0.46, title="the elder Grandson"),
    "father": _with(Regular, n=3, title="the Father"),
    "grandfather": _with(Isosceles, angle=59.5, title="the Grandfather"),
    "ancestor": _with(Isosceles, angle=59.5, title="the Ancestor"),
    "great_man": _with(Regular, n=10, title="the Polygon"),
    "brother": _with(Regular, n=4, R=0.5, title="the Square's brother"),
    "sphere": _with(Section, title="the Sphere"),
    "king": _from("lineland", "Linelander", "king"),
    "point": _from("pointland", "Monarch"),
    "pantocyclus": _with(Priest, sides=10000, title="Pantocyclus"),
    "president": _with(Priest, sides=4000, title="the President"),
    "chief_circle": _with(Priest, sides=10000, title="the Chief Circle"),
    "chromatistes": _painted_chromatistes,
    "bill_author": lambda **kw: Irregular.wandering(24, **kw),
    "impostor": _impostor,
    "maiden": _with(Woman, length=1.0, title="the maiden"),
    "merchant": _with(Regular, n=3, title="the Merchant"),
    "physician": _with(Regular, n=5, title="the Physician"),
    "servants": _with(Isosceles, angle=8.0, title="a servant"),
    "page": _with(Isosceles, angle=6.0, side=0.70, title="the Page"),
    "police_low": _with(Isosceles, angle=3.0, title="a policeman"),
    "police_good": _with(Isosceles, angle=55.0, title="a policeman"),
    "police_cheap": _with(Isosceles, angle=2.5, title="a policeman"),
    "neighbor": _with(Regular, n=6, title="the neighbor"),
    "counselors": _with(Priest, sides=600, title="a Counselor"),
    "herald": _never,
}
CHARACTERS["counsellors"] = CHARACTERS["counselors"]  # the old id, kept (ruling 24)
"""The recurring characters of bible § 2.8, by id (`king` and `point` come from their own
modules; `servants` and `counselors` make one member each; `counsellors` is the old id of
`counselors`, kept as an alias, ruling 24)."""

CHARACTER_ALIASES: dict[str, str] = {"counsellors": "counselors"}
"""Old ids that still work, and the id each stands for."""


def character(cid: str, **overrides: Any) -> Any:
    """A recurring character by id (bible § 2.8), e.g. `character("square", heading=NORTH)`.

    Args:
        cid: The id.
        **overrides: Keywords for its class (`heading`, `title`, `lite`, `z`, ...).

    Returns:
        The figure.
    """
    try:
        build = CHARACTERS[cid]
    except KeyError:
        raise KeyError(f"no character {cid!r}; known: {', '.join(CHARACTERS)}") from None
    return build(**overrides)
