"""What a Flatlander sees: the sight strip (bible § 4, § 11.5).

A viewer's eye casts `RAYS` rays across a 120° field of view; each ray takes the nearest
segment of the world it crosses, that segment's luminance at the crossing (bible § 4.2)
dimmed by the fog (§ 6), and the strip shows the result as one line whose brightness varies
along its length. The strip lives in the screen layer; the plan view above it and the strip
are computed from the same geometry, so they always agree.

The ray cast (`cast`) is pure numpy. `SightStrip` runs it from a per-frame updater, but only
when something it sees, the viewer, or the fog has changed since the last frame.

Measured on this machine (1920 × 1080 scenes; the CPU shared with other renders): the cast
takes 1.1 to 3.4 ms for a street (140 to 170 segments, 480 rays); the strip's whole frame
6.8 ms with 26 figures all moving, 1.1 ms when nothing moves (bible § 4.4: at most 10 ms).
Two strips at once (`row=1`) each keep their 480 rays and their own updater: over a street of
30 milling figures, each seeing them all, they take 8 to 13 ms a frame together under load (3 to
7 ms each: the cast 1.2 ms, the figures' poses and `seen()` 1.2 ms, the walk of the scene's
family for what is in it 0.06 ms); in § 8 and § 9 each sees one figure. `fog_to` casts twice a
frame while it plays.

How it stays fast, with the same result as the contract's method:

- Each segment is tested only against the rays inside the angle it subtends (eight times
  faster than every ray against every segment, measured, identical rows), after dropping
  segments outside the field of view or beyond the fog's reach.
- A figure is asked for `seen()` only when its geometry or look changed since the last frame
  (ManimGX replaces a mobject's geometry object whenever it moves, and a figure's `look`
  whenever its luster, eye, or glow changes), and not at all when its enclosing circle is out
  of view.

Library pass 2 (December 26), in the merged form of docs/library_requests.md:

- `SightStrip.switch_to` (#25), a cueable change of viewer, world, fog, and label;
  `SightStrip.fog_to` (#50), a fog that changes visibly (each row blends the two fogs' views);
  `SightStrip.freeze_curve` and `SightStrip.reference` (#51), static curves (`CurveTrace`) at
  the live curve's place; `SightStrip(row=1)` (#52), a second strip 144 px above the first;
  `SightStrip.hide_label`, `show_label`; `curve_point`, `line_point`, `lit_range`, where on the
  strip a scene can point.
- `LineSight` (#53) sees plane figures and things where they touch, cut, or lie on the Line,
  flashes a pip when the nearest thing that way changes, and exposes `.pips` (north, south).
- `still_strip` and `StillStrip`: the strip's look with no updater, with `swim()`.
- Heights the scenes can read (ruling 28): `BACKING_PX` (130), `CURVE_BACKING_PX` (347),
  `SAFE_PX` (180), `CURVE_SAFE_PX` (392), `ROW_PX` (144), `ROW_SAFE_PX` (330).
- Verification (December 26): `SightStrip.indicate` and `SightStrip.flash`, the scripts'
  "Indicate on the strip's curve / segment" and flashes on the live curve, which move nothing;
  every strip, still strip, and `LineSight` fixes its place by an invisible mark, so the strip
  puts back a part a scene's tween left behind while the frame moved, the pips keep their
  places under scripted tweens, and each can be attached again after `hide()`; `LineSight` sees
  the plane figures and Linelanders in its scene, as the scripts expect of it.

Deviations from the contract (bible § 11.5), each for a reason given where it is made:

- `Sightable.points` has a default (no lustrous points), so most `seen()` methods can omit it.
- A lustrous point that is the end of a segment (a Woman's ends) is seen from beyond that end
  and from the side, fading out within about 30° behind the side: "where not hidden" read so
  that a Woman's eye is hidden by her own body when she turns her back (§ 4).
- `SightStrip(curve=True)` makes its backing taller (`CURVE_BACKING_PX`, ruling 28), so the
  brightness curve stands on ground and no plan-view line runs through it; the curve's baseline
  is 60 px above the strip's outer glow band (not its center line), so it clears the label, and
  it is 130 px tall, so § 6's sharp peak and broad hump can be told apart.
- The strip sees only what is in the scene: a figure that has vanished (`vanish` and `FadeOut`
  take it out of the scene) or that has not been added yet is not seen, though it is in the
  strip's world. Inanimate lines (gathered once) are always seen.
- A figure fading in or out (`appear`, `vanish`, a `FadeIn`, or `FadeOut`) is seen at the opacity
  the plan shows it at, over what lies behind it (`Sightable.alpha`, `_layer`), and a Section in
  a pass at the visibility the pass draws (`Figure.seen`), where § 4.2's table has no opacity
  term, so that the strip fades with the plan rather than showing the figure whole from the
  fade's first frame (the final review, s01.028, s09.022, s16.080, s17.022).
- Every change of the strip's or `LineSight`'s visibility (`show`, `hide`, `switch_to`,
  `hide_label`, `show_label`) is a procedure that sets opacities only. A tween writes its
  leaves' points from its keyframes, so in the live screen layer, which the scene carries with
  the frame by a procedure, a tweened part stayed behind (*measured*: after a zoom played with
  `show()`, the label ended 68 px left of and 102 px below its line). The strip runs frame by
  frame anyway, so this costs nothing.
- `SightStrip(row=1)`'s backing reaches down to the first strip's backing (144 px tall instead
  of 130), so no plan-view line runs between two stacked strips.
- `StillStrip` is used as the strip is (`attach`, `show`, `hide`, built hidden) and its `swim` is
  a procedure that sets the line's paint, not the pure tween script/s18.md LR1 asks for: a tween
  writes its leaves' points too, so in a `FlatScene` the breathing frame and a `swim` begun
  inside a beat left the line 1.7 px off its label for good (*measured*). In 3D (s18) a
  `SpaceScene` runs frame by frame anyway.
- `LineSight` sees more than the world's members, since `lineland.LineWorld` knows only its
  Linelanders: once attached, every plane figure in the scene (the Square's vertex and cut,
  s13.011a, s14.005) and every real Linelander in the scene on the world's Line (s13.026's
  visitors, s13.027's trio); an optional `also` (things lying on the Line: a `Thing` or a plain
  path); the figures the world's `cut_by` registered (`LineWorld.cutters`); and any member that
  has a `seen()`.
- A strip part tweened by a scene while the frame moves is put back at the strip's next frame
  (a tween writes its leaves' points from keyframes taken when it began, and the live screen
  layer is carried by a procedure: *measured*, `m.Indicate(strip.bands)` in a pan left the line
  77 px from its label for good). The place is read from an invisible mark in each group's
  family, which nothing tweens; `LineSight`'s pips are kept at their places the same way.
- `SightStrip.attach` works in a plain `m.Scene` too (the strip then rides `camera.frame`
  directly), so the library can be tested without `flatland.scene`. With a `FlatMixin` it
  calls `scene.add_to_screen(strip)`, the strip being laid out in screen units (the 8-unit
  frame centered on the origin); if the scene adds it unplaced, it places itself.
- The strip, the cone, the traces, and `LineSight` name their outside references in `shared`,
  because ManimGX deep-copies a mobject's family for a tween's model (and the camera frame's
  family when a camera move begins), and a copied reference to the scene fails (the engine's
  `Player` cannot be copied). Their updaters are closures, which a copy shares, so their state
  stays on the original.
"""

from __future__ import annotations

import functools
import math
import time
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import manimgx as m
import numpy as np
from manimgx.animation import clock as _clock

if TYPE_CHECKING:  # pragma: no cover
    from flatland.style import Shot

__all__ = [
    "Fog",
    "FOG_CLEAR",
    "FOG_STREET",
    "FOG_STANDARD",
    "FOG_DENSE",
    "FOV",
    "RAYS",
    "BACKING_PX",
    "CURVE_BACKING_PX",
    "CURVE_PX",
    "SAFE_PX",
    "CURVE_SAFE_PX",
    "ROW_PX",
    "ROW_SAFE_PX",
    "Sightable",
    "Eye",
    "Thing",
    "brightness",
    "luma",
    "chords",
    "gather",
    "cast",
    "SightStrip",
    "SightCone",
    "CurveTrace",
    "LineSight",
    "StillStrip",
    "still_strip",
]


def _style():
    """The style module, imported when first needed (it is built alongside this one)."""
    from flatland import style

    return style


# ── fog and the field of view ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Fog:
    """How far sight carries (bible § 4.2).

    Attributes:
        length: λ, the distance in units over which brightness falls by e; None for no fog,
            where every line shows equally bright.
        near: d₀, the distance at which a line of luminance 1 shows at tanh(1) = 0.76.
    """

    length: float | None = 3.0
    near: float = 1.5


FOG_CLEAR = Fog(None, 0.0)
"""No fog: dry countries (§ 6), indoors in a dry season (§ 16), the needle on the table (§ 4)."""
FOG_STREET = Fog(4.0, 2.0)
"""Street scenes and crowds."""
FOG_STANDARD = Fog(3.0, 1.5)
"""The default."""
FOG_DENSE = Fog(1.2, 1.5)
"""§ 6's demonstrations: an Equilateral's line ends at about half its center's brightness."""

FOV: float = 2 * np.pi / 3
"""The field of view, 120°, centered on the viewer's heading."""
RAYS: int = 480
"""Rays per view, one gradient stop of the strip each."""

STONE_RGB = np.array([0x8A, 0x84, 0x79]) / 255.0
"""Inanimate lines' color (`style.STONE`), for paths that carry no color of their own."""
INANIMATE = 0.45
"""Luminance of inanimate lines: walls, roofs, trees, furniture (bible § 4.2)."""

_BUMP_SIGMA = 2.0 / 2.3548  # a lustrous point is a Gaussian two rays wide at half height
_CULL_PEAK = 2.0  # the brightest luminance a figure shows (a Woman's front point at luster 1.5)
_SKIP_NAMES = frozenset({"Typst", "Text", "Tex", "MathTex", "MathTypst", "Paragraph",
                         "DecimalNumber", "Integer", "Variable", "ImageMobject", "PMobject",
                         "ValueTracker", "Code"})


def brightness(distance: np.ndarray, luminance: np.ndarray, fog: Fog) -> np.ndarray:
    """The brightness shown for lines of a luminance at a distance (bible § 4.2).

    With fog, `v = tanh(L · exp((d₀ − d) / λ))`: a line of luminance 1 at d₀ shows at 0.76,
    nearer lines saturate softly, and farther ones fade by e every λ units. Without fog,
    `v = 0.85 · L` at every distance.

    Args:
        distance: Distances from the eye, in units.
        luminance: Luminances of what is seen (1 for people's edges, 0.45 for walls).
        fog: The fog.

    Returns:
        Brightness from 0 to 1, broadcast over the arguments.
    """
    d = np.asarray(distance, dtype=float)
    lum = np.asarray(luminance, dtype=float)
    if fog.length is None:
        return np.clip(0.85 * lum, 0.0, 1.0) * np.ones_like(d)
    with np.errstate(over="ignore", invalid="ignore"):
        v = np.tanh(lum * np.exp((fog.near - d) / fog.length))
    return np.nan_to_num(v, nan=0.0)


def _reach(fog: Fog, peak: float = 1.5) -> float:
    """The distance beyond which nothing of luminance up to `peak` shows a visible level
    (half a level in 255): what the strip need not look at."""
    if fog.length is None:
        return np.inf
    return fog.near + fog.length * np.log(peak * 510.0)


def luma(rows: np.ndarray) -> np.ndarray:
    """Brightness from 0 to 1 of RGBA rows made by `cast`, as the eye reads it on the ground.

    The rows' luminance is measured between the ground's and the people's edge color, so a
    figure's edge at brightness v reads v, and a wall (dimmer gray) reads less.

    Args:
        rows: (n, 4) RGBA rows from 0 to 1, or (n,) brightness values (returned as they are).

    Returns:
        (n,) brightness values from 0 to 1.
    """
    rows = np.asarray(rows, dtype=float)
    if rows.ndim == 1:
        return np.clip(rows, 0.0, 1.0)
    st = _style()
    w = np.array([0.2126, 0.7152, 0.0722])
    g = np.array(m.ManimColor(st.GROUND).to_rgb()) @ w
    e = np.array(m.ManimColor(st.EDGE).to_rgb()) @ w
    return np.clip((rows[:, :3] @ w - g) / (e - g), 0.0, 1.0)


# ── what can be seen ────────────────────────────────────────────────────────────────────


@dataclass(frozen=True, eq=False)
class Sightable:
    """What a viewer can see of something: its segments and lustrous points (bible § 4.2).

    Attributes:
        segments: (M, 2, 2) end points of straight segments, in world units.
        luminance: (M, 2) luminance at each end; it is interpolated along the segment.
        rgb: (M, 3) colors from 0 to 1 (`EDGE` for people, `STONE` for walls, a side's own
            color in § 8 to § 10).
        points: (P, 6) lustrous points as x, y, luminance, r, g, b: a Woman's front and back
            ends (bible § 2.3), shown as bumps where not hidden. A point that is the end of
            one of the segments is seen only from beyond that end (and from the side), so a
            Woman's eye is hidden behind her when she turns her back.
        alpha: (M,) each segment's opacity from 0 to 1, or None where every segment is
            opaque. A figure fading in or out (`appear`, `vanish`, a `FadeIn`, or `FadeOut`) is
            seen at the opacity the plan shows it at, over what lies behind it (`_trace`).
        point_alpha: (P,) the lustrous points' opacities, or None where all are 1.
        group: (M,) which translucent segments make one figure (the same id, 0 or more), so
            that it hides its own farther sides as an opaque figure does; -1 for none, and
            None for no ids. `concat` keeps the ids of different Sightables apart.
    """

    segments: np.ndarray
    luminance: np.ndarray
    rgb: np.ndarray
    points: np.ndarray = field(default_factory=lambda: np.zeros((0, 6)))
    alpha: np.ndarray | None = None
    point_alpha: np.ndarray | None = None
    group: np.ndarray | None = None

    @staticmethod
    def empty() -> Sightable:
        """Nothing to see."""
        return Sightable(np.zeros((0, 2, 2)), np.zeros((0, 2)), np.zeros((0, 3)), np.zeros((0, 6)))

    @staticmethod
    def concat(items: Iterable[Sightable]) -> Sightable:
        """One Sightable holding everything in `items`."""
        items = [s for s in items if s is not None]
        if not items:
            return Sightable.empty()
        segments = [np.asarray(s.segments, float).reshape(-1, 2, 2) for s in items]
        points = [np.asarray(s.points, float).reshape(-1, 6) for s in items]
        counts = [len(x) for x in segments]
        return Sightable(
            np.concatenate(segments),
            np.concatenate([np.asarray(s.luminance, float).reshape(-1, 2) for s in items]),
            np.concatenate([np.asarray(s.rgb, float).reshape(-1, 3) for s in items]),
            np.concatenate(points),
            _joined([s.alpha for s in items], counts),
            _joined([s.point_alpha for s in items], [len(x) for x in points]),
            _joined_groups([s.group for s in items], counts),
        )

    @staticmethod
    def of_lines(segments: np.ndarray, luminance: float = INANIMATE,
                 rgb: Sequence[float] | np.ndarray = STONE_RGB) -> Sightable:
        """Segments of one luminance and one color (walls, a plain path).

        Args:
            segments: (M, 2, 2) or (M, 2, 3) end points.
            luminance: The luminance at both ends of every segment.
            rgb: The color, three floats from 0 to 1.
        """
        seg = np.asarray(segments, dtype=float)
        seg = seg[..., :2].reshape(-1, 2, 2)
        k = len(seg)
        return Sightable(seg, np.full((k, 2), float(luminance)),
                         np.tile(np.asarray(rgb, float)[:3], (k, 1)), np.zeros((0, 6)))

    def same_as(self, other: Sightable | None) -> bool:
        """Whether two Sightables hold exactly the same numbers (used to skip a frame)."""
        if other is None:
            return False
        return (np.array_equal(self.segments, other.segments)
                and np.array_equal(self.luminance, other.luminance)
                and np.array_equal(self.rgb, other.rgb)
                and np.array_equal(self.points, other.points)
                and _same_or_none(self.alpha, other.alpha)
                and _same_or_none(self.point_alpha, other.point_alpha)
                and _same_or_none(self.group, other.group))


def _joined(alphas: list[np.ndarray | None], counts: list[int]) -> np.ndarray | None:
    """Opacities of Sightables joined in order (1 for those without), or None if none has
    any."""
    if all(a is None for a in alphas):
        return None
    return np.concatenate([np.ones(k) if a is None else np.asarray(a, float).reshape(-1)
                           for a, k in zip(alphas, counts, strict=True)])


def _joined_groups(groups: list[np.ndarray | None], counts: list[int]) -> np.ndarray | None:
    """Group ids of Sightables joined in order, each Sightable's moved past the ids before it
    (-1 for those without), or None if none has any."""
    if all(g is None for g in groups):
        return None
    out, base = [], 0
    for g, k in zip(groups, counts, strict=True):
        if g is None:
            out.append(np.full(k, -1, dtype=np.int64))
            continue
        g = np.asarray(g, dtype=np.int64).reshape(-1)
        out.append(np.where(g >= 0, g + base, -1))
        if len(g):
            base += max(0, int(g.max()) + 1)
    return np.concatenate(out)


def _same_or_none(a: np.ndarray | None, b: np.ndarray | None) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return np.array_equal(a, b)


def chords(vm: m.VMobject, *, bend: float = 1e-3, pieces: int = 4) -> np.ndarray:
    """A path's own curves as straight segments, shape (M, 2, 2).

    Straight curves (every polygon, house, and tree) give one segment each, exact; a curve that
    bends (an arc) gives `pieces` chords. Door gaps stay open, because each curve is taken
    alone.

    Args:
        vm: The path (its own points only, not its submobjects').
        bend: How far, in units, a control point may stand off the chord for the curve to
            count as straight.
        pieces: Chords per bending curve.
    """
    pts = np.asarray(vm.points, dtype=float)
    if len(pts) < 4:
        return np.zeros((0, 2, 2))
    c = pts[: len(pts) // 4 * 4].reshape(-1, 4, 3)[:, :, :2]
    a, h1, h2, b = c[:, 0], c[:, 1], c[:, 2], c[:, 3]
    ab = b - a
    lab = np.linalg.norm(ab, axis=1)
    keep = lab > 1e-9
    with np.errstate(invalid="ignore", divide="ignore"):
        n = np.stack([-ab[:, 1], ab[:, 0]], axis=1) / np.where(keep, lab, 1.0)[:, None]
    off = np.maximum(np.abs(((h1 - a) * n).sum(1)), np.abs(((h2 - a) * n).sum(1)))
    straight = (off <= bend) | ~keep
    out = [np.stack([a[straight & keep], b[straight & keep]], axis=1)]
    bent = ~straight
    if bent.any():
        t = np.linspace(0.0, 1.0, pieces + 1)[:, None, None]
        cb = c[bent]
        p = ((1 - t) ** 3 * cb[None, :, 0] + 3 * (1 - t) ** 2 * t * cb[None, :, 1]
             + 3 * (1 - t) * t**2 * cb[None, :, 2] + t**3 * cb[None, :, 3])   # (k+1, B, 2)
        out.append(np.stack([p[:-1], p[1:]], axis=2).reshape(-1, 2, 2))
    return np.concatenate(out) if out else np.zeros((0, 2, 2))


def _stroke_rgb(vm: m.VMobject) -> np.ndarray:
    rows = np.asarray(vm.stroke_rgbas, dtype=float)
    return rows[0, :3] if len(rows) else STONE_RGB


def _visible_stroke(vm: m.Mobject) -> bool:
    try:
        rows = np.asarray(vm.stroke_rgbas, dtype=float)
        return float(vm.stroke_width) > 0 and len(rows) > 0 and float(rows[:, 3].max()) > 0.05
    except Exception:  # noqa: BLE001 (not a path)
        return False


class Eye:
    """A bare viewer, for diagrams: an eye point and a heading, with nothing to see of itself.

    Args:
        at: The eye point.
        heading: The direction it looks, in radians from East, counterclockwise.
    """

    def __init__(self, at: np.ndarray, heading: float) -> None:
        self.at = np.array([*np.asarray(at, float)[:2], 0.0])
        self._heading = float(heading)
        self.title = ""

    def eye_point(self) -> np.ndarray:
        """The eye point."""
        return self.at.copy()

    @property
    def heading(self) -> float:
        """The direction it looks, in radians."""
        return self._heading

    @heading.setter
    def heading(self, value: float) -> None:
        self._heading = float(value)

    def move_to(self, at: np.ndarray) -> Eye:
        """Put the eye elsewhere (the strip sees from there at its next frame)."""
        self.at = np.array([*np.asarray(at, float)[:2], 0.0])
        return self

    def turn_to(self, heading: float) -> Eye:
        """Look elsewhere (the strip follows at its next frame)."""
        self._heading = float(heading)
        return self


class Thing:
    """A plain path made visible to the strip, such as § 4's needle on the table, or a figure
    the strip would not otherwise see (a hypothetical figure, bible § 1.4).

    It is looked at every frame, so the path may move (turn the needle end-ways and the
    strip shows a point). A figure (anything with `vertices()`) is seen by its outline, closed
    for a polygon and open for a Woman, whole even when it is drawn dashed; any other path by
    its own curves and its submobjects'. Like a figure, it is seen only while its path is in
    the scene.

    Args:
        vm: The path or figure.
        luminance: Its luminance, 1 as bright as people's edges.
        color: The color seen; None takes `EDGE` for a figure (it is seen as a person) and the
            path's stroke color for anything else.
    """

    def __init__(self, vm: m.VMobject, *, luminance: float = 1.0,
                 color: m.ManimColor | None = None) -> None:
        self.vm = vm
        self.luminance = float(luminance)
        self.color = color

    def seen(self) -> Sightable:
        """The outline or the path's segments at its luminance and color."""
        vertices = getattr(self.vm, "vertices", None)
        if callable(vertices):
            try:
                v = np.asarray(vertices(), dtype=float)
            except Exception:  # noqa: BLE001 (a figure mid-construction)
                v = np.zeros((0, 3))
            if v.ndim == 2 and len(v) >= 2:
                v = v[:, :2]
                if bool(getattr(self.vm, "_closed", True)) and len(v) >= 3:
                    seg = np.stack([v, np.roll(v, -1, axis=0)], axis=1)
                else:
                    seg = np.stack([v[:-1], v[1:]], axis=1)
                color = self.color if self.color is not None else _style().EDGE
                return Sightable.of_lines(seg, self.luminance,
                                          np.array(m.ManimColor(color).to_rgb()))
        parts = []
        for leaf in self.vm.family_members_with_points():
            if not _visible_stroke(leaf):
                continue
            rgb = (np.array(m.ManimColor(self.color).to_rgb()) if self.color is not None
                   else _stroke_rgb(leaf))
            parts.append(Sightable.of_lines(chords(leaf), self.luminance, rgb))
        return Sightable.concat(parts)


def _skipped(obj: object) -> bool:
    if getattr(obj, "_unseen", False):
        return True
    if isinstance(obj, (SightStrip, SightCone, LineSight, CurveTrace, StillStrip)):
        return True
    return any(c.__name__ in _SKIP_NAMES for c in type(obj).__mro__)


def _walk(world: Iterable[object] | object, exclude: object | None,
          out_seen: list, out_paths: list) -> bool:
    """Sort a world into objects that say what they look like (`seen()`) and plain paths.

    Returns:
        Whether `exclude` (the viewer) was found in the world.
    """
    found = False
    stack: list[object] = list(world) if not isinstance(world, m.Mobject) else [world]
    stack.reverse()
    while stack:
        obj = stack.pop()
        if obj is None:
            continue
        if exclude is not None and obj is exclude:
            found = True
            continue
        if _skipped(obj):
            continue
        if callable(getattr(obj, "seen", None)):
            out_seen.append(obj)
            continue
        if isinstance(obj, m.Mobject):
            if obj.has_points() and isinstance(obj, m.VMobject) and _visible_stroke(obj):
                out_paths.append(obj)
            subs = list(obj.submobjects)
            subs.reverse()
            stack.extend(subs)
        elif isinstance(obj, Iterable) and not isinstance(obj, (str, bytes)):
            subs = list(obj)
            subs.reverse()
            stack.extend(subs)
    return found


def _static(obj: object) -> bool:
    return bool(getattr(obj, "sight_static", False))


def _pose_key(obj: object) -> tuple | None:
    """A cheap fingerprint of a figure's pose and look, compared by identity, or None for
    objects without one (they are looked at every frame).

    ManimGX gives a mobject a new geometry object whenever it moves, turns, or changes shape
    (`Mobject.shift` and the rest replace `_geometry`), and a figure gets a new `look` whenever
    its luster, eye, glow, or visibility changes, so a figure whose pivot ring and body hold the
    same geometry objects as at the last frame, with the same look, has not changed what it
    shows.
    """
    if not hasattr(obj, "look") or not isinstance(obj, m.Mobject) or len(obj.submobjects) < 4:
        return None
    try:
        body = obj.submobjects[1]
        leaf = body if body.has_points() else next(iter(body.family_members_with_points()), body)
        auras = obj.submobjects[0].submobjects
        aura = auras[0] if auras else leaf
        # the paints too: a look tween (`luster_to`) changes them frame by frame and replaces
        # `look` only at its end, so a `seen()` that reads the shown luster is asked again;
        # the pivot ring's, which a fade (`appear`, `vanish`) scales frame by frame (`seen()`
        # reads the opacity the figure shows); a painted figure's every side, which a paint,
        # a Bill, or a drain recolors in turn (`seen()` reads the colors the sides show)
        sides: tuple = ()
        if getattr(obj, "_pieces", None) is not None and hasattr(obj, "_piece_leaves"):
            sides = tuple(getattr(x, "paint", None) for x in obj._piece_leaves())
        ring = obj.submobjects[3]
        return (ring.__dict__.get("_geometry"), leaf.__dict__.get("_geometry"),
                obj.look, getattr(obj, "_pieces", None), len(obj.submobjects),
                getattr(leaf, "paint", None), getattr(aura, "paint", None),
                getattr(ring, "paint", None), *sides)
    except Exception:  # noqa: BLE001 (a figure mid-construction)
        return None


def _same_key(a: tuple | None, b: tuple | None) -> bool:
    return (a is not None and b is not None and len(a) == len(b)
            and all(x is y or (isinstance(x, int) and x == y) for x, y in zip(a, b))
            and a[0] is not None)


def _present_ids(scene: Any) -> set[int] | None:
    """The ids of every mobject in a scene, families included; None without a scene (then
    everything counts as present)."""
    mobs = getattr(scene, "mobjects", None) if scene is not None else None
    if mobs is None:
        return None
    ids: set[int] = set()
    stack = list(mobs)
    while stack:
        mob = stack.pop()
        i = id(mob)
        if i in ids:
            continue
        ids.add(i)
        stack.extend(mob.submobjects)
    return ids


def _is_present(obj: object, present: set[int] | None) -> bool:
    """Whether something seen is in the scene (a `Thing` by its path; anything that is not a
    mobject always)."""
    if present is None:
        return True
    mob = obj.vm if isinstance(obj, Thing) else obj
    return not isinstance(mob, m.Mobject) or id(mob) in present


def _vanished(obj: object) -> bool:
    """Whether a Linelander has vanished in place (`Linelander.vanish`, s13.031: it stays in
    its world and the scene, invisible, its `visible` 0): `LineSight` does not see it."""
    v = getattr(obj, "visible", None)
    return isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) <= 0.0


def gather(world: Iterable[object], *, exclude: object | None = None) -> Sightable:
    """Everything a viewer can see in `world`, as one Sightable.

    Anything with a `seen()` method (a Figure, a House, a Thing) says what it looks like;
    any other path (town plans, buildings, trees, furniture) is an inanimate line of
    luminance 0.45 in `STONE`. Groups are searched recursively; text, images, and the strip's
    own parts are skipped. Whether things are in a scene does not matter here.

    Args:
        world: Mobjects, groups, and Things.
        exclude: An object not to see, normally the viewer itself.
    """
    seen: list[object] = []
    paths: list[m.VMobject] = []
    _walk(world, exclude, seen, paths)
    parts = [obj.seen() for obj in seen]
    parts += [Sightable.of_lines(chords(p)) for p in paths]
    return Sightable.concat(parts)


# ── the ray cast ────────────────────────────────────────────────────────────────────────


def _trace(eye: np.ndarray, heading: float, world: Sightable, fov: float, n: int,
           fog: Fog) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Brightness (n,), color (n, 3), and distance (n,) of what each ray sees, row 0 the
    viewer's left.

    Each segment is tested only against the rays inside the angle it subtends (measured
    about eight times faster than testing every ray against every segment, with the same
    result), after dropping segments outside the field of view or beyond the fog's reach.
    A segment less than opaque (`Sightable.alpha`, a figure fading in or out) lets what lies
    behind it show through, as the plan does (`_layer`); one wholly transparent hides
    nothing. The distance is the nearest opaque crossing's.
    """
    ex, ey = float(eye[0]), float(eye[1])
    half = fov / 2
    step = fov / (n - 1) if n > 1 else fov
    seg = world.segments
    lum = world.luminance
    rgb = world.rgb
    alpha, group = world.alpha, world.group
    if alpha is not None and len(seg):
        alpha = np.asarray(alpha, dtype=float).reshape(-1)
        group = (np.full(len(alpha), -1, dtype=np.int64) if group is None
                 else np.asarray(group, dtype=np.int64).reshape(-1))
        shown = alpha > 0.0
        if not shown.all():
            seg, lum, rgb = seg[shown], lum[shown], rgb[shown]
            alpha, group = alpha[shown], group[shown]
        if not (alpha < 1.0).any():
            alpha = None
    v = np.zeros(n)
    color = np.zeros((n, 3))
    dist = np.full(n, np.inf)
    if len(seg):
        p0x = seg[:, 0, 0] - ex
        p0y = seg[:, 0, 1] - ey
        p1x = seg[:, 1, 0] - ex
        p1y = seg[:, 1, 1] - ey
        # cull: segments outside the wedge (both ends beyond one of its edges) or out of reach
        lx, ly = np.cos(heading + half), np.sin(heading + half)
        rx, ry = np.cos(heading - half), np.sin(heading - half)
        out_left = ((lx * p0y - ly * p0x) > 0) & ((lx * p1y - ly * p1x) > 0)
        out_right = ((rx * p0y - ry * p0x) < 0) & ((rx * p1y - ry * p1x) < 0)
        keep = ~(out_left | out_right)
        reach = _reach(fog, float(max(1.0, lum.max(initial=1.0))))
        if np.isfinite(reach):
            e_x, e_y = p1x - p0x, p1y - p0y
            ee = e_x * e_x + e_y * e_y
            with np.errstate(invalid="ignore", divide="ignore"):
                t = np.clip(-(p0x * e_x + p0y * e_y) / np.where(ee > 0, ee, 1.0), 0.0, 1.0)
            cx, cy = p0x + t * e_x, p0y + t * e_y
            keep &= (cx * cx + cy * cy) < reach * reach
        idx = np.nonzero(keep)[0]
        if len(idx):
            p0x, p0y, p1x, p1y = p0x[idx], p0y[idx], p1x[idx], p1y[idx]
            a0 = (np.arctan2(p0y, p0x) - heading + np.pi) % (2 * np.pi) - np.pi
            a1 = (np.arctan2(p1y, p1x) - heading + np.pi) % (2 * np.pi) - np.pi
            lo, hi = np.minimum(a0, a1), np.maximum(a0, a1)
            behind = (hi - lo) > np.pi  # it passes behind the eye: test it against every ray
            i0 = np.where(behind, 0, np.ceil((half - hi) / step - 1e-9))
            i1 = np.where(behind, n - 1, np.floor((half - lo) / step + 1e-9))
            i0 = np.clip(i0, 0, n).astype(np.int64)
            i1 = np.clip(i1, -1, n - 1).astype(np.int64)
            cnt = np.maximum(i1 - i0 + 1, 0)
            total = int(cnt.sum())
            if total:
                which = np.repeat(np.arange(len(idx)), cnt)
                first = np.repeat(np.cumsum(cnt) - cnt, cnt)
                ray = np.repeat(i0, cnt) + (np.arange(total) - first)
                ang = heading + half - ray * step
                dx, dy = np.cos(ang), np.sin(ang)
                px, py = p0x[which], p0y[which]
                qx, qy = p1x[which] - px, p1y[which] - py
                with np.errstate(divide="ignore", invalid="ignore"):
                    inv = 1.0 / (dx * qy - dy * qx)
                    t = (px * qy - py * qx) * inv
                    u = (px * dy - py * dx) * inv
                ok = (u >= -1e-9) & (u <= 1.0 + 1e-9) & (t > 1e-9)
                t = np.where(ok, t, np.inf)
                clear = None if alpha is None else alpha[idx[which]] < 1.0
                solid, t_solid = (ok, t) if clear is None else (ok & ~clear,
                                                                np.where(clear, np.inf, t))
                np.minimum.at(dist, ray, t_solid)
                win = solid & (t_solid == dist[ray])
                kk = np.zeros(n, dtype=np.int64)
                uk = np.zeros(n)
                kk[ray[win]] = idx[which[win]]
                uk[ray[win]] = np.clip(u[win], 0.0, 1.0)
                hit = np.isfinite(dist)
                L = lum[kk, 0] * (1 - uk) + lum[kk, 1] * uk
                v = np.where(hit, brightness(np.where(hit, dist, 0.0), L, fog), 0.0)
                color = np.where(hit[:, None], rgb[kk], 0.0)
                if clear is not None:
                    front = ok & clear & (t < dist[ray])  # translucent, before the opaque
                    if front.any():
                        v, color = _layer(v, color, ray[front], t[front],
                                          np.clip(u[front], 0.0, 1.0), idx[which[front]],
                                          lum, rgb, alpha, group, fog)
    pts = world.points
    if len(pts):
        p_alpha = world.point_alpha
        if p_alpha is not None:
            p_alpha = np.asarray(p_alpha, dtype=float).reshape(-1)
        v, color = _bumps(ex, ey, heading, fov, n, fog, pts, seg, dist, v, color, p_alpha)
    return v, color, dist


def _layer(v: np.ndarray, color: np.ndarray, ray: np.ndarray, t: np.ndarray, u: np.ndarray,
           j: np.ndarray, lum: np.ndarray, rgb: np.ndarray, alpha: np.ndarray,
           group: np.ndarray, fog: Fog) -> tuple[np.ndarray, np.ndarray]:
    """Lay translucent crossings over what their rays see behind them (`v`, `color`).

    A translucent figure hides its own farther sides, as an opaque one does: on each ray
    only its nearest crossing counts (`group`). That crossing, of opacity a and brightness
    v_i, shows over what lies behind it as the figure in the plan shows over the lines behind
    it: the row `GROUND · (1 − v_i) + color_i · v_i` at a, what is behind at 1 − a. Several
    figures on one ray are laid nearest last, so the ray shows Σ w_i v_i + T v, where w_i is
    a_i times what the nearer ones let through and T what all of them let through; its
    color is the brightness-weighted mean of theirs and the one behind (`_rows` composes it
    again). Only the rays that cross something translucent change.
    """
    order = np.lexsort((t, ray))  # by ray, then nearest first
    ray, t, u, j = ray[order], t[order], u[order], j[order]
    g = group[j]
    if (g >= 0).any():  # a figure's nearest crossing on each ray, in the same order
        key = np.where(g >= 0, ray * (int(g.max()) + 1) + g, -1 - np.arange(len(g)))
        first = np.sort(np.unique(key, return_index=True)[1])
        ray, t, u, j = ray[first], t[first], u[first], j[first]
    a = alpha[j]
    L = lum[j, 0] * (1 - u) + lum[j, 1] * u
    vi = brightness(t, L, fog)
    keep = np.log1p(-a)  # each lets 1 − a through (a < 1, so finite)
    before = np.cumsum(keep) - keep  # through all the crossings before it, any ray
    head = np.ones(len(ray), dtype=bool)
    head[1:] = ray[1:] != ray[:-1]
    start = np.maximum.accumulate(np.where(head, np.arange(len(ray)), 0))
    w = a * np.exp(before - before[start])  # through the nearer ones on its own ray only
    n = len(v)
    through = np.zeros(n)
    np.add.at(through, ray, keep)
    rows = np.unique(ray)
    base = np.exp(through[rows]) * v[rows]
    wv = w * vi
    total = base + np.bincount(ray, weights=wv, minlength=n)[rows]
    mixed = base[:, None] * color[rows]
    for c in range(3):
        mixed[:, c] += np.bincount(ray, weights=wv * rgb[j, c], minlength=n)[rows]
    v = v.copy()
    color = color.copy()
    v[rows] = total
    color[rows] = np.where(total[:, None] > 1e-12,
                           mixed / np.maximum(total, 1e-12)[:, None], 0.0)
    return v, color


def _bumps(ex: float, ey: float, heading: float, fov: float, n: int, fog: Fog,
           pts: np.ndarray, seg: np.ndarray, dist: np.ndarray, v: np.ndarray,
           color: np.ndarray, point_alpha: np.ndarray | None = None
           ) -> tuple[np.ndarray, np.ndarray]:
    """Add lustrous points (a Woman's ends) where they are not hidden.

    A point is hidden where a nearer opaque line crosses its ray; a point that is the end of
    a segment is seen from beyond that end and from the side, fading out within about 30°
    behind the side (so a Woman's eye is hidden behind her). Each shows as a Gaussian two
    rays wide at half height, at the brightness of its luminance and distance, times its
    opacity (`point_alpha`, a Woman fading in or out).
    """
    half = fov / 2
    step = fov / (n - 1) if n > 1 else fov
    p = pts[:, :2]
    rel = p - np.array([ex, ey])
    d = np.hypot(rel[:, 0], rel[:, 1])
    ang = (np.arctan2(rel[:, 1], rel[:, 0]) - heading + np.pi) % (2 * np.pi) - np.pi
    keep = (d > 1e-9) & (np.abs(ang) <= half + 3 * step)
    if not keep.any():
        return v, color
    p, rel, d, ang, pts = p[keep], rel[keep], d[keep], ang[keep], pts[keep]
    if point_alpha is not None:
        point_alpha = point_alpha[keep]
    fi = (half - ang) / step
    i0 = np.clip(np.round(fi).astype(int), 0, n - 1)
    shown = ~(dist[i0] < d - 1e-6 * np.maximum(1.0, d) - 1e-6)   # no nearer line on its ray
    vis = np.ones(len(p))
    if len(seg):  # the end of a segment is seen only from beyond that end, or the side
        d0 = np.hypot(*(seg[None, :, 0, :] - p[:, None, :]).transpose(2, 0, 1))   # (P, M)
        d1 = np.hypot(*(seg[None, :, 1, :] - p[:, None, :]).transpose(2, 0, 1))
        near = np.minimum(d0, d1)
        j = near.argmin(axis=1)
        rows_p = np.arange(len(p))
        at_end = near[rows_p, j] < 1e-6
        other = np.where((d0[rows_p, j] <= d1[rows_p, j])[:, None], seg[j, 1], seg[j, 0])
        out = p - other
        lo = np.hypot(out[:, 0], out[:, 1])
        with np.errstate(invalid="ignore", divide="ignore"):
            cosv = ((-rel / d[:, None]) * (out / np.where(lo > 1e-9, lo, 1.0)[:, None])).sum(1)
        vis = np.where(at_end & (lo > 1e-9), np.clip(1.0 + 2.0 * cosv, 0.0, 1.0), 1.0)
    peak = brightness(d, pts[:, 2], fog) * vis
    if point_alpha is not None:
        peak = peak * np.clip(point_alpha, 0.0, 1.0)
    live = shown & (peak > 0)
    if not live.any():
        return v, color
    fi, peak, prgb = fi[live], peak[live], pts[live, 3:6]
    rows = np.floor(fi)[:, None].astype(np.int64) + np.arange(-3, 5)[None, :]   # (P, 8)
    prof = peak[:, None] * np.exp(-0.5 * ((rows - fi[:, None]) / _BUMP_SIGMA) ** 2)
    inside = (rows >= 0) & (rows < n)
    owner = np.broadcast_to(np.arange(len(fi))[:, None], rows.shape)[inside]
    rows, prof = rows[inside], prof[inside]
    bump = np.zeros(n)
    np.maximum.at(bump, rows, prof)
    wins = (prof == bump[rows]) & (prof > v[rows])
    color = color.copy()
    color[rows[wins]] = prgb[owner[wins]]
    return np.maximum(v, bump), color


def _rows(v: np.ndarray, color: np.ndarray) -> np.ndarray:
    st = _style()
    ground = np.array(m.ManimColor(st.GROUND).to_rgb())
    rows = np.ones((len(v), 4))
    rows[:, :3] = ground * (1 - v[:, None]) + color * v[:, None]
    return rows


def cast(eye: np.ndarray, heading: float, world: Sightable, *, fov: float = FOV, n: int = RAYS,
         fog: Fog = FOG_STANDARD) -> np.ndarray:
    """What a viewer sees: one RGBA row per ray, row 0 the viewer's left (bible § 4.2).

    Each ray from `eye` takes the nearest crossing with any segment of `world`, interpolates
    the segment's luminance at the crossing, and shows `brightness` of it in the segment's
    color over the ground (`GROUND · (1 − v) + color · v`); then the lustrous points add
    their bumps where nothing nearer hides them. Segments outside the field of view or
    beyond the fog's reach are dropped before the cast.

    Args:
        eye: The eye point.
        heading: The direction of the middle ray, in radians.
        world: What can be seen (`gather`).
        fov: The field of view, in radians.
        n: The number of rays.
        fog: The fog.

    Returns:
        (n, 4) RGBA rows from 0 to 1, alpha 1.
    """
    v, color, _ = _trace(np.asarray(eye, float), float(heading), world, fov, n, fog)
    return _rows(v, color)


# ── the screen layer ────────────────────────────────────────────────────────────────────

PX = 8.0 / 1080.0
"""Screen units per master pixel: the screen layer is laid out on an 8-unit-tall frame."""
LINE_Y = -4.0 + 96 * PX
"""The seen line's center, 96 px above the bottom edge (bible § 4.1)."""
LINE_W = 1536 * PX
CURVE_PX = 130
"""The brightness curve's height for brightness 1, px (its baseline is 60 px above the
strip's outer glow band)."""
BACKING_PX = 130
"""The plain strip's backing height, px (bible § 4.1): 45 to 175 px above the frame's bottom."""
CURVE_BACKING_PX = BACKING_PX + 60 + 17 + CURVE_PX + 10
"""The curve strip's backing height, px (ruling 28): 347, from 45 to 392 px above the
frame's bottom, so the curve stands on ground."""
SAFE_PX = 180
"""The strip-safe zone (bible § 4.1): keep plan-view action above the frame's bottom 180 px
while a plain strip shows."""
CURVE_SAFE_PX = 45 + CURVE_BACKING_PX
"""The strip-safe zone with the curve (bible § 4.5): the bottom 392 px."""
ROW_PX = 144
"""How far `row=1` raises every part of a strip, px (script/s08.md LR1): its line's center
240 px above the bottom edge."""
ROW_SAFE_PX = 330
"""The strip-safe zone with two plain strips stacked: the bottom 330 px."""
_FLOOR_PX = 45  # the backing's bottom edge above the frame's bottom
_DASH_PX = (6.0, 6.0)  # dashed curves: 6 px on, 6 px off (bible § 1.2)


def _screen_shot() -> Shot:
    st = _style()
    return st.Shot(8.0 * 16 / 9)


def _label_mob(text: str) -> m.VMobject:
    """The strip's label: italic, size 36, `STONE`, on the screen layer's scale."""
    st = _style()
    return st.text(text, 36, italic=True, color=st.STONE, shot=_screen_shot())


def _baseline(mob: m.VMobject) -> float:
    """The baseline of a line of text: the median bottom of its glyphs (descenders and
    apostrophes are the exceptions, so the median sits on the baseline)."""
    glyphs = [g for g in mob.family_members_with_points()]
    if not glyphs:
        return float(mob.get_bottom()[1])
    return float(np.median([g.get_bottom()[1] for g in glyphs]))


def _possessive(title: str) -> str:
    title = title.strip()
    if not title:
        return ""
    return f"{title}\u2019s view" if not title.endswith("s") else f"{title}\u2019 view"


def _frame_of(scene: Any) -> m.Mobject | None:
    cam = getattr(scene, "camera", None)
    return getattr(cam, "frame", None)


def _place_on_screen(scene: Any, mob: m.Mobject) -> None:
    """Put a mobject laid out in screen units into the scene's screen layer.

    With `flatland.scene` the scene's own `add_to_screen` does it. A plain scene gets the
    mobject as a child of `camera.frame`, transformed to the frame's present place and size
    (bible § 11.11, *measured*: children of the frame stay put through pans and zooms).
    """
    frame = _frame_of(scene)
    three_d = bool(getattr(getattr(scene, "camera", None), "three_d", False))
    ref = mob.family_members_with_points()[0]
    before = np.array(ref.points[0])
    if hasattr(scene, "add_to_screen"):
        scene.add_to_screen(mob)
        if frame is None or three_d:
            return
        k = float(frame.height) / 8.0
        c = np.array(frame.get_center())
        after = np.array(ref.points[0])
        expected = c + k * before
        if np.allclose(after, expected, atol=1e-6) or np.allclose(expected, before, atol=1e-6):
            return
        if np.allclose(after, before, atol=1e-6):  # the scene added it as it was: place it
            mob.scale(k, scale_stroke=True, about_point=m.ORIGIN).shift(c)
        return
    if frame is None:
        scene.add(mob)
        return
    k = float(frame.height) / 8.0
    mob.scale(k, scale_stroke=True, about_point=m.ORIGIN).shift(np.array(frame.get_center()))
    frame.add(mob)
    if frame not in scene.mobjects:
        scene.add(frame)


def _take_off_screen(scene: Any, mob: m.Mobject) -> None:
    if scene is None:
        return
    if hasattr(scene, "remove_from_screen"):
        scene.remove_from_screen(mob)
        return
    frame = _frame_of(scene)
    if frame is not None and mob in frame.submobjects:
        frame.remove(mob)
    elif mob in getattr(scene, "mobjects", ()):
        scene.remove(mob)


def _in_scene(scene: Any, mob: m.Mobject) -> bool:
    """Whether a mobject is one of the scene's top-level mobjects."""
    return scene is not None and any(x is mob for x in getattr(scene, "mobjects", ()))


def _anchor(a: Sequence[float], b: Sequence[float]) -> m.VMobject:
    """An invisible straight path from `a` to `b` (screen units) that fixes where a screen-layer
    group is. No scene scripts it, so the group's scale and offset are read from it, whatever a
    scene's tweens did to the visible parts (`m.Indicate(strip.label)`, `pips.animate`)."""
    mob = m.VMobject()
    mob.set_points(_polyline_cubics(np.array([a, b], dtype=float)))
    mob.set_stroke(width=0.0, opacity=0.0).set_fill(opacity=0.0)
    return mob


def _placement_from(anchor: m.VMobject, a: np.ndarray, b: np.ndarray) -> tuple[float, np.ndarray]:
    """The uniform scale and the offset that carry the layout points `a`, `b` (an anchor's ends
    in screen units) to where the anchor is now."""
    pts = anchor.points
    p0, p1 = np.asarray(pts[0], dtype=float), np.asarray(pts[-1], dtype=float)
    k = float(np.linalg.norm(p1 - p0) / np.linalg.norm(b - a))
    return k, (p0 + p1) / 2 - k * (a + b) / 2


def _box(mob: m.Mobject) -> tuple[np.ndarray, np.ndarray] | None:
    """A mobject's bounding box, (lower left, upper right), or None without points."""
    if not mob.family_members_with_points():
        return None
    return np.array(mob.get_corner(m.DL), dtype=float), np.array(mob.get_corner(m.UR), dtype=float)


def _put_back(mob: m.Mobject, box: tuple[np.ndarray, np.ndarray] | None, k: float,
              off: np.ndarray) -> bool:
    """Put a part of a screen-layer group back where its layout box says for the placement
    (k, off), if something left it elsewhere: a tween writes its leaves' points from keyframes
    taken when it began, so in the live screen layer, which the scene carries with the frame by a
    procedure, a part tweened during a camera move (every breath) stays behind (*measured*:
    `m.Indicate(strip.bands)` in a pan left the line 77 px from its label). Returns whether it
    moved."""
    if box is None:
        return False
    now = _box(mob)
    if now is None:
        return False
    lo0, hi0 = k * box[0] + off, k * box[1] + off
    lo, hi = now
    tol = 1e-6 * max(k, 1e-6)
    if np.abs(lo - lo0).max() <= tol and np.abs(hi - hi0).max() <= tol:
        return False
    size, want = float(np.linalg.norm(hi - lo)), float(np.linalg.norm(hi0 - lo0))
    if size > 1e-12 and want > 1e-12 and abs(want / size - 1.0) > 1e-9:
        mob.scale(want / size, about_point=lo, scale_stroke=True)
    mob.shift(lo0 - lo)
    return True


def _polyline_cubics(pts: np.ndarray) -> np.ndarray:
    """Control points of a polyline through `pts` (straight cubics, one per side)."""
    a, b = pts[:-1], pts[1:]
    thirds = np.array([0.0, 1 / 3, 2 / 3, 1.0])[None, :, None]
    return (a[:, None, :] + thirds * (b - a)[:, None, :]).reshape(-1, 3)


def _dashed_cubics(pts: np.ndarray, on: float, off: float) -> np.ndarray:
    """Control points of a polyline through `pts` cut into dashes `on` long, `off` apart (in
    the points' units), one subpath per dash."""
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(s[-1])
    out: list[np.ndarray] = []
    start = 0.0
    while start < total - 1e-12:
        end = min(start + on, total)
        inner = np.nonzero((s > start) & (s < end))[0]
        ends = []
        for t in (start, end):
            i = int(np.clip(np.searchsorted(s, t, side="right") - 1, 0, len(seg) - 1))
            f = 0.0 if seg[i] <= 0 else (t - s[i]) / seg[i]
            ends.append(pts[i] + f * (pts[i + 1] - pts[i]))
        dash = np.vstack([ends[0], pts[inner], ends[1]])
        if len(dash) >= 2 and np.linalg.norm(dash[-1] - dash[0]) > 1e-12:
            out.append(_polyline_cubics(dash))
        start += on + off
    return np.vstack(out) if out else np.zeros((0, 3))


class _Procedure(m.Animation):
    """A procedure that sets a strip's state each frame (bible § 11.1: its play runs frame by
    frame, as every play does while a strip is attached). It acts on a stand-in point that it
    takes out of the scene when it ends."""

    def __init__(self, run_time: float) -> None:
        super().__init__(m.VectorizedPoint(), run_time=max(0.0, float(run_time)),
                         rate_func=m.linear)

    def clean_up_from_scene(self, scene: Any) -> None:
        super().clean_up_from_scene(scene)
        if _in_scene(scene, self.mobject):
            scene.remove(self.mobject)


class _StripFade(_Procedure):
    """A strip's fade in or out: bands, curve, backing, ticks, label, and cone (and, fading
    out, its traces in the scene); it detaches the strip at its end if asked."""

    def __init__(self, owner: SightStrip, target: float, *, detach: bool = False,
                 run_time: float = 0.6) -> None:
        super().__init__(run_time)
        self.owner = owner
        self.target = float(target)
        self.detach_at_end = bool(detach)
        self.start = owner._fade
        self.traces: list[tuple[CurveTrace, float]] = []

    def begin(self) -> None:
        super().begin()
        self.start = self.owner._fade
        if self.target < self.start:
            self.traces = [(t, t.opacity_now()) for t in self.owner._present_traces()]

    def interpolate_mobject(self, alpha: float) -> None:
        o = self.owner
        o._fade = self.start + (self.target - self.start) * m.smooth(float(alpha))
        o._apply_opacity()
        if self.traces and self.start > 0:
            k = o._fade / self.start
            for trace, a0 in self.traces:
                trace.set_stroke(opacity=a0 * k)

    def clean_up_from_scene(self, scene: Any) -> None:
        super().clean_up_from_scene(scene)
        if self.detach_at_end:
            self.owner.detach()


class _Switch(_Procedure):
    """`SightStrip.switch_to`: the bands, curve, label, and cone dim over the first half; at the
    midpoint the viewer, world, fog, and label change; over the second half they return."""

    def __init__(self, owner: SightStrip, viewer: Any, *, label: str | None,
                 world: Iterable[object] | None, fog: Fog | None, run_time: float) -> None:
        super().__init__(run_time)
        self.owner, self.viewer = owner, viewer
        self.label, self.world, self.fog = label, world, fog
        self.applied = False

    def begin(self) -> None:
        super().begin()
        self.applied = False

    def interpolate_mobject(self, alpha: float) -> None:
        a = float(alpha)
        o = self.owner
        if a < 0.5 and not self.applied:
            o._dip = 1.0 - m.smooth(a / 0.5)
        else:
            if not self.applied:
                self.applied = True
                o._dip = 0.0
                o.look_from(self.viewer, label=self.label)
                if self.world is not None:
                    o.see(self.world)
                if self.fog is not None:
                    o.set_fog(self.fog)
            o._dip = m.smooth(min(1.0, max(0.0, (a - 0.5) / 0.5)))
        o._apply_opacity()


class _FogTween(_Procedure):
    """`SightStrip.fog_to`: each row blends the view under the old fog and under the new one,
    the new one's share eased from 0 to 1; the new fog is set at the end."""

    def __init__(self, owner: SightStrip, fog: Fog, run_time: float) -> None:
        super().__init__(run_time)
        self.owner, self.new = owner, fog
        self.old = owner.fog

    def begin(self) -> None:
        super().begin()
        self.old = self.owner.fog

    def interpolate_mobject(self, alpha: float) -> None:
        if self.old == self.new:
            return
        self.owner._fog_mix = (self.old, self.new, float(m.smooth(float(alpha))))

    def finish(self) -> None:
        super().finish()
        self.owner.set_fog(self.new)


class _LabelFade(_Procedure):
    """`SightStrip.hide_label` and `show_label`: the label alone fades."""

    def __init__(self, owner: SightStrip, target: float, run_time: float) -> None:
        super().__init__(run_time)
        self.owner, self.target = owner, float(target)
        self.start = owner._label_k

    def begin(self) -> None:
        super().begin()
        self.start = self.owner._label_k

    def interpolate_mobject(self, alpha: float) -> None:
        o = self.owner
        o._label_k = self.start + (self.target - self.start) * m.smooth(float(alpha))
        o._apply_opacity()


class _Pulse(_Procedure):
    """`SightStrip.indicate`: a part brightens toward a color and back (`there_and_back`),
    its points untouched: the curve (color, and twice as wide at the peak), what the line
    shows (toward the color where it is lit, the glow bands wider), or the label's color."""

    def __init__(self, owner: SightStrip, part: str, color: Any, run_time: float) -> None:
        super().__init__(run_time)
        self.owner, self.part = owner, part
        self.rgb = np.array(m.ManimColor(color).to_rgb(), dtype=float)

    def interpolate_mobject(self, alpha: float) -> None:
        s = float(m.there_and_back(float(alpha)))
        o = self.owner
        if self.part == "label":
            if o.label_text:
                o.label.set_fill(m.ManimColor(STONE_RGB * (1 - s) + self.rgb * s))
            return
        o._pulse[self.part] = (s, self.rgb)

    def finish(self) -> None:
        super().finish()
        o = self.owner
        if self.part == "label":
            if o.label_text:
                o.label.set_fill(m.ManimColor(STONE_RGB))
        else:
            o._pulse.pop(self.part, None)


class _StripFlash(_Procedure):
    """`SightStrip.flash`: `m.Flash`'s burst (lines shooting outward as passing flashes) at a
    point of the live curve or line, drawn as a passing member of the strip and placed each
    frame from the strip's mark, so it stays on its point while the frame breathes or moves
    (an `m.Flash` at `curve_point()` keeps the world point it was built at)."""

    def __init__(self, owner: SightStrip, index: int | str | None, part: str, color: Any,
                 flash_radius: float, line_length: float, num_lines: int, run_time: float) -> None:
        super().__init__(run_time)
        self.owner, self.index, self.part = owner, index, part
        self.color = m.ManimColor(color)
        self.radius, self.length = float(flash_radius), float(line_length)
        self.angles = np.arange(int(num_lines)) * (2 * np.pi / max(1, int(num_lines)))
        self.burst: m.VGroup | None = None
        self.where = 0
        self.scale = (0.0, 0.0, 0.0)

    def begin(self) -> None:
        super().begin()
        o = self.owner
        k, _ = o._placement()
        k = max(k, 1e-9)
        # sizes as m.Flash gives them at the shot it begins in, then kept on screen with the strip
        self.scale = (self.radius / k, self.length / k, _screen_shot().sw(4.0))
        if self.index is None:
            where = int(np.argmax(o.values))
        elif isinstance(self.index, str):
            lit = o.lit_range()
            if self.index not in ("first", "last"):
                raise ValueError(f"SightStrip.flash: index 'first' or 'last', not {self.index!r}")
            where = int(np.argmax(o.values)) if lit is None else lit[0 if self.index == "first" else 1]
        else:
            where = int(self.index)
        self.where = int(np.clip(where, 0, o.n - 1))
        self.burst = m.VGroup(*(m.VMobject() for _ in self.angles))
        for ln in self.burst:
            ln.set_points(_polyline_cubics(np.zeros((2, 3))))
            ln.set_fill(opacity=0.0).set_stroke(self.color, width=0.0, opacity=0.0)
        self.burst.set_z_index(_style().Z.HUD)
        o.add(self.burst)

    def interpolate_mobject(self, alpha: float) -> None:
        if self.burst is None:
            return
        o = self.owner
        a = float(m.smooth(float(alpha)))
        lo, hi = min(1.0, max(0.0, 2 * a - 1)), min(1.0, max(0.0, 2 * a))
        k, off = o._placement()
        if self.part == "curve" and o.curve is not None:
            c = k * o._curve_vertices(o.values)[self.where] + off
        else:
            x = -LINE_W / 2 + LINE_W * self.where / max(1, o.n - 1)
            c = k * np.array([x, o._line_y, 0.0]) + off
        r0, ln, w = self.scale
        level = o._fade * o._dip  # a hidden or dipping strip flashes as faintly as it shows
        show = hi - lo > 1e-6 and alpha < 1.0 and level > 0
        for line, t in zip(self.burst, self.angles):
            d = np.array([np.cos(t), np.sin(t), 0.0])
            a_pt = c + k * (r0 + lo * ln) * d
            b_pt = c + k * (r0 + hi * ln) * d
            line.set_points(_polyline_cubics(np.array([a_pt, b_pt])))
            line.set_stroke(width=w * k if show else 0.0, opacity=level if show else 0.0)

    def clean_up_from_scene(self, scene: Any) -> None:
        super().clean_up_from_scene(scene)
        if self.burst is not None and self.burst in self.owner.submobjects:
            self.owner.remove(self.burst)
        self.burst = None


def _strip_updater(strip: SightStrip):
    """The strip's per-frame updater: a closure, so a copy of the bands (a tween's model) runs
    it on itself with the strip's state."""

    def update(bands: m.VGroup) -> None:
        strip._tick(bands)

    return update


class SightStrip(m.VGroup):
    """The sight strip (bible § 4): what one viewer sees, as one line along the bottom.

    Family: [0] backing, [1] bands (glow 34 px, glow 18 px, the 8 px line, and the brightness
    curve if any: one group, the one with the updater), [2] center ticks, [3] end ticks,
    [4] label, [5] an invisible mark along the line that fixes the strip's place. It is laid
    out in screen units (an 8-unit frame centered on the origin) and lives in the screen layer,
    so it stays put through pans, zooms, and breathing.

    Build it, `attach` it (it is then hidden), play `show()` in a line, and `hide()` when the
    text turns away from sight. While attached, a per-frame updater gathers the world, casts,
    and assigns one gradient stop per ray to the three bands, unless nothing it sees, nor the
    viewer, nor the fog has changed since the last frame. It sees only what is in the scene.
    `rows` holds the last RGBA rows and `values` their brightness. The updater also puts back,
    by the mark, any part a scene's tween left behind while the frame moved (`m.Indicate` on a
    part: use `indicate()`, which moves nothing).

    Heights (ruling 28): the plain strip's backing is `BACKING_PX` (130 px, from 45 to 175 px
    above the frame's bottom); with `curve=True` it is `CURVE_BACKING_PX` (347 px, up to
    `CURVE_SAFE_PX`, 392 px). `row=1` raises every part by `ROW_PX` (144 px), its backing
    reaching down to the first row's (the strip-safe zone `ROW_SAFE_PX`, 330 px).

    Args:
        viewer: Whatever can look (a Figure, an `Eye`): `eye_point()` and `heading`.
        world: What it may see: figures, houses, town plans, Things, groups of them.
        fog: The fog (bible § 4.2).
        fov: The field of view, in radians.
        n: The number of rays.
        label: The label ("the Square's view"); None names the viewer by its `title`; "" for
            none.
        cone: Whether a `SightCone` marks the view on the plan while the strip shows.
        curve: Whether the strip's brightness is also drawn as a curve above it (§ 6).
        row: 0 for the strip in its usual place, 1 for a second strip stacked above it.

    Attributes:
        top_px: The backing's top edge above the frame's bottom, px (keep plan-view action
            above it).
    """

    # ManimGX copies a mobject's family for a tween's model, and the camera frame's family
    # when a camera move begins; these refer to things outside the strip, so a copy shares them
    screen_live = True  # its updater sets its paint: the scene's live screen layer (scene.add_to_screen)
    shared = m.VGroup.shared | {"viewer", "scene", "_dynamic", "_static", "cone",
                                "_seen_cache", "_last", "rows", "values", "timing",
                                "_traces", "_updater"}

    def __init__(self, viewer: Any, world: Iterable[object], *, fog: Fog = FOG_STANDARD,
                 fov: float = FOV, n: int = RAYS, label: str | None = None, cone: bool = True,
                 curve: bool = False, row: int = 0) -> None:
        super().__init__()
        st = _style()
        shot = _screen_shot()
        row = int(row)
        if row < 0:
            raise ValueError(f"a strip's row is 0 or more, not {row}")
        self.viewer = viewer
        self.fog = fog
        self.fov = float(fov)
        self.n = int(n)
        self.row = row
        self.rows = _rows(np.zeros(self.n), np.zeros((self.n, 3)))
        self.values = np.zeros(self.n)
        self.scene: Any = None
        self.has_curve = bool(curve)
        self._fade = 0.0
        self._dip = 1.0
        self._label_k = 1.0
        self._fog_mix: tuple[Fog, Fog, float] | None = None
        self._last: tuple | None = None
        self._dynamic: list[object] = []
        self._static = Sightable.empty()
        self._seen_cache: dict[int, tuple] = {}
        self._viewer_in_world = False
        self._traces: list[CurveTrace] = []
        self._placed = False
        self._shown = {"backing": 0.9, "center": 1.0, "ends": 0.5, "label": 1.0}
        self.timing = {"frames": 0, "casts": 0, "seconds": 0.0}
        self._line_y = LINE_Y + row * ROW_PX * PX
        self._curve_base = self._line_y + (17 + 60) * PX

        top = _FLOOR_PX + (CURVE_BACKING_PX if curve else BACKING_PX) + row * ROW_PX
        bottom = _FLOOR_PX if row == 0 else _FLOOR_PX + BACKING_PX + (row - 1) * ROW_PX
        self.top_px = float(top)
        self.backing = m.Rectangle(width=1600 * PX, height=(top - bottom) * PX, stroke_width=0)
        self.backing.set_fill(st.GROUND, opacity=0.9)
        self.backing.move_to([0.0, -4.0 + (top + bottom) / 2 * PX, 0.0])
        self.backing.set_z_index(st.Z.STRIP_BACK)

        bands = []
        for h in (34, 18, 8):
            r = m.Rectangle(width=LINE_W, height=h * PX, stroke_width=0, fill_opacity=1.0)
            r.set_sheen_direction(m.RIGHT)
            r.move_to([0.0, self._line_y, 0.0])
            bands.append(r)
        self.bands = m.VGroup(*bands)
        self._alphas = (0.10, 0.32, 1.0)
        self.curve: m.VMobject | None = None
        self._curve_w0 = 0.0
        if curve:
            from flatland import diagram

            self.curve = diagram.brightness_curve(self.values, LINE_W, CURVE_PX * PX)
            self.curve.restroke(shot)
            self.curve.shift([0.0, self._curve_base, 0.0])
            self.curve.set_stroke(opacity=0.0)
            self._curve_w0 = float(self.curve.stroke_width)
            self.bands.add(self.curve)
        self.bands.set_z_index(st.Z.STRIP)

        w = shot.sw(1.5)
        y = self._line_y
        ticks = m.VMobject()
        ticks.set_points_as_corners([[0, y + 23 * PX, 0], [0, y + 33 * PX, 0]])
        ticks.start_new_path(np.array([0, y - 23 * PX, 0]))
        ticks.add_line_to(np.array([0, y - 33 * PX, 0]))
        ticks.set_stroke(st.STONE, width=w, opacity=1.0).set_fill(opacity=0)
        self.center_ticks = ticks
        ends = m.VMobject()
        x = LINE_W / 2
        ends.set_points_as_corners([[-x, y - 4 * PX, 0], [-x, y + 4 * PX, 0]])
        ends.start_new_path(np.array([x, y - 4 * PX, 0]))
        ends.add_line_to(np.array([x, y + 4 * PX, 0]))
        ends.set_stroke(st.STONE, width=w, opacity=0.5).set_fill(opacity=0)
        self.end_ticks = ends
        for t in (ticks, ends):
            t.set_z_index(st.Z.HUD)

        self.label_text = label if label is not None else _possessive(getattr(viewer, "title", ""))
        self.label = self._make_label(self.label_text)
        self._ends = (np.array([-LINE_W / 2, self._line_y, 0.0]),
                      np.array([LINE_W / 2, self._line_y, 0.0]))
        self._mark = _anchor(*self._ends)  # the strip's place: nothing tweens it
        self.add(self.backing, self.bands, self.center_ticks, self.end_ticks, self.label, self._mark)
        # each part's box in screen units: the per-frame updater puts back a part a scene's tween
        # left behind in the live layer (`_put_back`)
        self._boxes = {name: _box(getattr(self, name))
                       for name in ("backing", "center_ticks", "end_ticks", "label")}
        self._band_boxes = [_box(b) for b in self.bands.submobjects[:3]]
        self._pulse: dict[str, tuple[float, np.ndarray]] = {}
        self._curve_look: tuple | None = None
        self.cone = SightCone(viewer, fov=self.fov) if cone else None
        self._updater = _strip_updater(self)
        self.see(world)

    # -- construction helpers
    def _make_label(self, text: str) -> m.VMobject:
        st = _style()
        if not text:
            mob = m.VMobject()
            mob.set_points_as_corners([[-LINE_W / 2, self._line_y + 40 * PX, 0]] * 2)
            mob.set_stroke(opacity=0, width=0).set_fill(opacity=0)
        else:
            mob = _label_mob(text)
            base = _baseline(mob)
            mob.shift([-LINE_W / 2 - mob.get_left()[0], self._line_y + (17 + 18) * PX - base, 0.0])
        mob.set_z_index(st.Z.HUD)
        return mob

    def _placement(self) -> tuple[float, np.ndarray]:
        """The strip's present scale and offset from its screen layout (it only ever scales
        uniformly and moves, with the frame), read from its invisible mark, which nothing
        tweens (the visible parts may be tweened by a scene: `m.Indicate(strip.curve)`)."""
        return _placement_from(self._mark, *self._ends)

    def _heal(self, bands: m.VGroup, k: float, off: np.ndarray) -> None:
        """Put back any part a scene's tween left behind in the live layer (`_put_back`): the
        bands given (the strip's own, or a tween's model of them) and the backing, ticks, and
        label."""
        for band, box in zip(bands.submobjects[:3], self._band_boxes):
            _put_back(band, box, k, off)
        for name, box in self._boxes.items():
            if name == "label" and not self.label_text:
                continue
            _put_back(getattr(self, name), box, k, off)

    def _to_layout(self) -> None:
        """Undo a previous placement, back to screen units (before attaching again)."""
        k, off = self._placement()
        if abs(k - 1.0) < 1e-12 and np.allclose(off, 0.0, atol=1e-12):
            return
        self.shift(-off)
        self.scale(1.0 / k, scale_stroke=True, about_point=m.ORIGIN)

    # -- the world
    def see(self, world: Iterable[object]) -> SightStrip:
        """Look at another world (figures are looked at every frame, the rest once)."""
        seen: list[object] = []
        paths: list[m.VMobject] = []
        self._viewer_in_world = _walk(world, self.viewer, seen, paths)
        self._dynamic = [o for o in seen if not _static(o)]
        self._seen_cache = {}
        static = [o.seen() for o in seen if _static(o)]
        static += [Sightable.of_lines(chords(p)) for p in paths]
        self._static = Sightable.concat(static)
        self._last = None
        return self

    def _label_for(self, viewer: Any, label: str | None) -> str:
        if label is not None:
            return label
        title = getattr(viewer, "title", "") or ""
        return _possessive(title) if title.strip() else self.label_text

    def look_from(self, viewer: Any, *, label: str | None = None) -> SightStrip:
        """See from another viewer at once.

        The viewer leaves what is seen; the previous viewer joins it if it was part of the
        world. The label names the new viewer by its `title`, or is `label`; a viewer with no
        title (an `Eye`) keeps the present label unless `label` is given ("" for none).

        Args:
            viewer: Whatever can look.
            label: The new label; None as above.
        """
        old = self.viewer
        if viewer is not old:
            self.viewer = viewer
            new_in = any(o is viewer for o in self._dynamic)
            if new_in:
                self._dynamic = [o for o in self._dynamic if o is not viewer]
            if (self._viewer_in_world and old is not None and callable(getattr(old, "seen", None))
                    and not any(o is old for o in self._dynamic)):
                self._dynamic.append(old)
            self._viewer_in_world = new_in
            if self.cone is not None:
                self.cone.viewer = viewer
        text = self._label_for(viewer, label)
        if text != self.label_text:
            self.label_text = text
            new = self._make_label(text)
            self._boxes["label"] = _box(new)
            k, off = self._placement()
            new.scale(k, scale_stroke=True, about_point=m.ORIGIN).shift(off)
            new.set_fill(opacity=self._label_opacity() if text else 0.0)
            self.label.become(new)
        self._last = None
        return self

    def set_fog(self, fog: Fog) -> SightStrip:
        """See through another fog from the next frame (at once; `fog_to` changes it visibly)."""
        self.fog = fog
        self._fog_mix = None
        self._last = None
        return self

    def set_backing(self, color: m.ManimColor, *, opacity: float = 0.9) -> SightStrip:
        """Give the backing the color of the ground it stands on, so it reads as ground and not
        as a box: `POINT_VOID` in § 20's Vacuum (bible § 4.1 assumes `GROUND`).

        Args:
            color: The ground's color.
            opacity: Its opacity while the strip shows.
        """
        self._shown["backing"] = float(opacity)
        self.backing.set_fill(m.ManimColor(color), opacity=float(opacity) * self._fade)
        return self

    def switch_to(self, viewer: Any, *, label: str | None = None,
                  world: Iterable[object] | None = None, fog: Fog | None = None,
                  run_time: float = 0.4) -> m.Animation:
        """A cueable change of viewer (script/s06.md LR9): the bands, curve, label, and cone
        dim over the first half; at the midpoint `look_from`, `see` (if `world`), and `set_fog`
        (if `fog`) apply; over the second half they return. A procedure (the strip runs frame
        by frame anyway); a hidden strip changes and stays hidden.

        Args:
            viewer: The new viewer.
            label: The new label; None names the viewer by its title, and keeps the present
                label for a viewer without one (an `Eye`); "" for none.
            world: A new world to see; None keeps the present one.
            fog: A new fog; None keeps the present one.
            run_time: Seconds, half down and half up.

        Returns:
            The animation.
        """
        return _Switch(self, viewer, label=label, world=world, fog=fog, run_time=run_time)

    def fog_to(self, fog: Fog, *, run_time: float = 1.5) -> m.Animation:
        """The fog changes visibly (script/s06.md LR3, script/s16.md 16): each ray shows
        `(1 − s) · v_old + s · v_new`, s eased from 0 to 1, where v_old and v_new are its
        brightness under the two fogs; at the end `set_fog(fog)`. Reaches `FOG_CLEAR` smoothly.
        A procedure (*updater* in the contract's sense): the strip casts twice a frame while it
        plays.

        Args:
            fog: The new fog.
            run_time: Seconds.

        Returns:
            The animation.
        """
        return _FogTween(self, fog, run_time)

    def hide_label(self, *, run_time: float = 0.6) -> m.Animation:
        """The label alone fades out; the strip goes on (script/s09.md LR6). A procedure.

        Args:
            run_time: Seconds.
        """
        return _LabelFade(self, 0.0, run_time)

    def show_label(self, *, run_time: float = 0.6) -> m.Animation:
        """The label fades back in (after `hide_label`). A procedure.

        Args:
            run_time: Seconds.
        """
        return _LabelFade(self, 1.0, run_time)

    def indicate(self, part: str = "curve", *, color: m.ManimColor | None = None,
                 run_time: float = 1.0) -> m.Animation:
        """Point at a part of the strip (script/s15.md s15.042, script/s16.md s16.004: "Indicate
        on the strip's curve", "on the strip's segment"): it brightens toward `color` and back,
        nothing moving. A procedure; use it instead of `m.Indicate` on a strip part, which
        scales the part (the line by 1.2 would overrun the strip's ends) and recolors every
        stop of the line, lit or not.

        Args:
            part: "curve" (the brightness curve: its color, twice as wide at the peak;
                needs `curve=True`), "line" (what the seen line shows: toward `color` where it
                is lit, the glow bands two and a half times as strong), or "label".
            color: The color at the peak; None for `EDGE`.
            run_time: Seconds.

        Returns:
            The animation.

        Raises:
            ValueError: For another part, or "curve" without the curve.
        """
        if part not in ("curve", "line", "label"):
            raise ValueError(f"SightStrip.indicate: part is 'curve', 'line' or 'label', not {part!r}")
        if part == "curve":
            self._need_curve("indicate")
        return _Pulse(self, part, _style().EDGE if color is None else color, run_time)

    def flash(self, index: int | str | None = None, *, part: str = "curve",
              color: m.ManimColor | None = None, flash_radius: float = 0.1,
              line_length: float = 0.2, num_lines: int = 12,
              run_time: float = 1.0) -> m.Animation:
        """`m.Flash` at a point of the live curve or line, riding with the strip: s06.017's
        flash on the curve's peak (`strip.flash(color=st.EDGE, flash_radius=0.2)`), s15.037's
        two flashes at the curve's ends (`strip.flash("first", ...)`, `strip.flash("last",
        ...)`). The point is taken when the flash begins and the burst follows the strip, so the
        breath does not carry it off its point, as it does an `m.Flash(strip.curve_point())`
        built before the line (*measured*: 4 px by the middle of a 9 s line at ROOM, more for a
        later cue or a camera move). It looks as `m.Flash` does. A procedure.

        Args:
            index: The ray: an int (0 the viewer's left), None for the brightest, "first" or
                "last" for the ends of what is lit (`lit_range`).
            part: "curve" (needs `curve=True`) or "line" (the seen line).
            color: The lines' color; None for `EDGE`.
            flash_radius: As `m.Flash`'s, in units at the shot it begins in.
            line_length: As `m.Flash`'s.
            num_lines: As `m.Flash`'s.
            run_time: Seconds.

        Returns:
            The animation.
        """
        if part not in ("curve", "line"):
            raise ValueError(f"SightStrip.flash: part is 'curve' or 'line', not {part!r}")
        if part == "curve":
            self._need_curve("flash")
        if isinstance(index, str) and index not in ("first", "last"):
            raise ValueError(f"SightStrip.flash: index 'first' or 'last', not {index!r}")
        return _StripFlash(self, index, part, _style().EDGE if color is None else color,
                           flash_radius, line_length, num_lines, run_time)

    # -- static curves
    def _need_curve(self, name: str) -> None:
        if self.curve is None:
            raise ValueError(f"SightStrip.{name} needs a strip built with curve=True")

    def _curve_vertices(self, values: np.ndarray) -> np.ndarray:
        """The brightness curve's corners in screen units: x across the line, y on its
        baseline plus 130 px for brightness 1."""
        v = luma(np.asarray(values, dtype=float))
        n = len(v)
        x = np.linspace(-LINE_W / 2, LINE_W / 2, max(n, 2))
        y = self._curve_base + CURVE_PX * PX * (v if n > 1 else np.repeat(v, 2))
        return np.column_stack([x, y, np.zeros_like(x)])

    def freeze_curve(self, *, opacity: float = 0.45) -> CurveTrace:
        """A static copy of the strip's present brightness curve, `STONE` at `opacity`, at the
        live curve's place, under it (script/s06.md LR2: the Merchant's peak kept under the
        Physician's hump). It follows the strip through pans, zooms, and breathing by its own
        small updater; it is a world mobject, so `m.FadeIn(trace)` brings it in and
        `m.FadeOut(trace)` takes it out (never part of the screen layer). It fades with the
        strip's `hide()` and leaves when the strip detaches. Needs `curve=True`.

        Args:
            opacity: Its stroke opacity.

        Returns:
            The trace (not yet in the scene).
        """
        self._need_curve("freeze_curve")
        self.compute()
        pts = _polyline_cubics(self._curve_vertices(self.values))
        trace = CurveTrace(self, pts, opacity=opacity, z=_style().Z.STRIP_BACK + 0.5)
        self._traces.append(trace)
        return trace

    def reference(self, things: Iterable[object] | object, *, viewer: Any = None,
                  dashed: bool = True) -> CurveTrace:
        """A static brightness curve of what a viewer would see of `things` that are not in
        the scene (script/s15.md 4: a Woman of the same length seen sideways), at the live
        curve's place and scale, `STONE` at 0.7, dashed 6 px on and 6 px off, over the live
        curve. Only `things` are seen, through the strip's fog and field of view. Like
        `freeze_curve`'s trace, it follows the strip and is faded in and out with
        `m.FadeIn` and `m.FadeOut`. Needs `curve=True`.

        Args:
            things: Figures, paths, or Things (one, or several).
            viewer: Who looks; None for the strip's viewer, as it is now.
            dashed: Dashed (the default) or solid.

        Returns:
            The curve (not yet in the scene).
        """
        self._need_curve("reference")
        who = self.viewer if viewer is None else viewer
        single = (isinstance(things, (m.Mobject, Thing)) or callable(getattr(things, "seen", None))
                  or not isinstance(things, Iterable))
        world = gather([things] if single else list(things), exclude=who)
        v, _, _ = _trace(np.asarray(who.eye_point(), float), float(who.heading), world,
                         self.fov, self.n, self.fog)
        corners = self._curve_vertices(v)
        pts = (_dashed_cubics(corners, _DASH_PX[0] * PX, _DASH_PX[1] * PX) if dashed
               else _polyline_cubics(corners))
        trace = CurveTrace(self, pts, opacity=0.7, z=_style().Z.STRIP + 0.5)
        self._traces.append(trace)
        return trace

    def curve_point(self, index: int | None = None) -> np.ndarray:
        """Where the live curve is now at ray `index` (row 0 the viewer's left), in world
        coordinates; None for its highest point (script/s06.md, s06.017's flash on the peak).
        Needs `curve=True`."""
        self._need_curve("curve_point")
        i = int(np.argmax(self.values)) if index is None else int(index)
        i = int(np.clip(i, 0, self.n - 1))
        k, off = self._placement()
        return k * self._curve_vertices(self.values)[i] + off

    def line_point(self, index: int | None = None) -> np.ndarray:
        """Where the seen line is now at ray `index`, in world coordinates; None for its
        brightest ray."""
        i = int(np.argmax(self.values)) if index is None else int(index)
        i = int(np.clip(i, 0, self.n - 1))
        x = -LINE_W / 2 + LINE_W * i / max(1, self.n - 1)
        k, off = self._placement()
        return k * np.array([x, self._line_y, 0.0]) + off

    def lit_range(self, floor: float = 0.02) -> tuple[int, int] | None:
        """The first and last rays brighter than `floor`, or None if none is (the ends of what
        is seen, script/s15.md s15.037)."""
        idx = np.nonzero(np.asarray(self.values) > floor)[0]
        return (int(idx[0]), int(idx[-1])) if len(idx) else None

    def _present_traces(self) -> list[CurveTrace]:
        return [t for t in self._traces if _in_scene(self.scene, t)]

    # -- the per-frame work
    def _out_of_view(self, o: object, eye: np.ndarray, heading: float, reach: float) -> bool:
        """Whether a figure's enclosing circle lies wholly outside the field of view or beyond
        the fog's reach (then it is not asked what it looks like)."""
        centroid = getattr(o, "centroid", None)
        radius = getattr(o, "radius", None)
        if not (callable(centroid) and callable(radius)):
            return False
        try:
            c = np.asarray(centroid(), float)
            r = float(radius()) + 1e-6
        except Exception:  # noqa: BLE001
            return False
        dx, dy = c[0] - eye[0], c[1] - eye[1]
        if dx * dx + dy * dy > (reach + r) ** 2:
            return True
        half = self.fov / 2
        lx, ly = np.cos(heading + half), np.sin(heading + half)
        rx, ry = np.cos(heading - half), np.sin(heading - half)
        return (lx * dy - ly * dx) > r or (rx * dy - ry * dx) < -r  # beyond an edge of the wedge

    def _cull_reach(self) -> float:
        fogs = [self.fog] if self._fog_mix is None else list(self._fog_mix[:2])
        return max(_reach(f, _CULL_PEAK) for f in fogs)

    def _seen_dynamic(self, present: set[int] | None = None) -> Sightable:
        """What the moving things in the scene look like now; a figure that has not moved or
        changed its look since the last frame is not asked again, nor one out of view."""
        parts = []
        cache = self._seen_cache
        eye = np.asarray(self.viewer.eye_point(), float)
        heading = float(self.viewer.heading)
        reach = self._cull_reach()
        for o in self._dynamic:
            if not _is_present(o, present):
                continue
            if self.fov < np.pi and self._out_of_view(o, eye, heading, reach):
                continue
            key = _pose_key(o)
            if key is None:
                parts.append(o.seen())
                continue
            hit = cache.get(id(o))
            if hit is not None and hit[1] is o and _same_key(hit[0], key):
                parts.append(hit[2])
                continue
            s = o.seen()
            cache[id(o)] = (key, o, s)
            parts.append(s)
        return Sightable.concat(parts)

    def _cast_world(self, world: Sightable, eye: np.ndarray, heading: float) -> None:
        mix = self._fog_mix
        if mix is None:
            v, color, _ = _trace(eye, heading, world, self.fov, self.n, self.fog)
        else:
            old, new, s = mix
            v0, c0, _ = _trace(eye, heading, world, self.fov, self.n, old)
            v1, c1, _ = _trace(eye, heading, world, self.fov, self.n, new)
            v = (1.0 - s) * v0 + s * v1
            color = np.where((s * v1 >= (1.0 - s) * v0)[:, None], c1, c0)
        self.values = v
        self.rows = _rows(v, color)

    def compute(self) -> np.ndarray:
        """Cast now and return the rows (without touching the bands)."""
        dyn = self._seen_dynamic(_present_ids(self.scene) if self._dynamic else None)
        eye = np.asarray(self.viewer.eye_point(), float)
        self._cast_world(Sightable.concat([self._static, dyn]), eye, float(self.viewer.heading))
        return self.rows

    def _tick(self, bands: m.VGroup) -> None:
        t0 = time.perf_counter()
        self.timing["frames"] += 1
        k, off = self._placement()
        self._heal(bands, k, off)
        dyn = self._seen_dynamic(_present_ids(self.scene) if self._dynamic else None)
        eye = np.asarray(self.viewer.eye_point(), float)
        heading = float(self.viewer.heading)
        mix = self._fog_mix
        level = self._fade * self._dip
        glow = self._pulse.get("line")
        key = (tuple(np.round(eye[:2], 12)), round(heading, 12), self.fog,
               None if mix is None else (mix[0], mix[1], round(mix[2], 6)), round(level, 6),
               None if glow is None else round(glow[0], 6))
        last = self._last
        changed = last is None or last[0] != key or not dyn.same_as(last[1])
        if changed:
            same_world = last is not None and dyn.same_as(last[1]) and last[0][:4] == key[:4]
            if not same_world:
                self._cast_world(Sightable.concat([self._static, dyn]), eye, heading)
                self.timing["casts"] += 1
            self._paint_bands(bands, level, glow)
            self._last = (key, dyn)
        if self.curve is not None and len(bands) > 3:
            curve = bands[3]
            curve.set_points(k * _polyline_cubics(self._curve_vertices(self.values)) + off)
            curve.set_stroke(opacity=level)
            pulse = self._pulse.get("curve")
            look = None if pulse is None else (round(pulse[0], 6), tuple(pulse[1]))
            if look != self._curve_look:
                s, color = (0.0, STONE_RGB) if pulse is None else pulse
                rgb = STONE_RGB * (1 - s) + np.asarray(color, float)[:3] * s
                curve.set_stroke(m.ManimColor(rgb), width=self._curve_w0 * k * (1 + s),
                                 opacity=level)
                self._curve_look = look
        self.timing["seconds"] += time.perf_counter() - t0

    def _paint_bands(self, bands: m.VGroup, level: float,
                     glow: tuple[float, np.ndarray] | None) -> None:
        """The rows into the three bands' gradient stops at the strip's level; while
        `indicate("line")` plays, what is seen brightens toward its color and glows wider."""
        for i, (mob, a) in enumerate(zip(bands, self._alphas)):
            rows = self.rows.copy()
            alpha = a * level
            if glow is not None:
                s, color = glow
                w = (0.5 * s * np.clip(self.values, 0.0, 1.0))[:, None]
                rows[:, :3] = rows[:, :3] * (1 - w) + np.asarray(color, float)[None, :3] * w
                if i < 2:
                    alpha = min(1.0, a * (1 + 1.5 * s)) * level
            rows[:, 3] = alpha
            mob.fill_rgbas = rows

    # -- visibility
    def _label_opacity(self) -> float:
        return self._shown["label"] * self._fade * self._dip * self._label_k

    def _apply_opacity(self) -> None:
        """Set the backing, ticks, label, and cone for the present fade, dip, and label level
        (the bands and curve follow in the updater)."""
        f = self._fade
        self.backing.set_fill(opacity=self._shown["backing"] * f)
        self.center_ticks.set_stroke(opacity=self._shown["center"] * f)
        self.end_ticks.set_stroke(opacity=self._shown["ends"] * f)
        if self.label_text:
            self.label.set_fill(opacity=self._label_opacity())
        if self.cone is not None:
            self.cone.set_shown(f * self._dip)

    def _set_hidden(self) -> None:
        self._fade = 0.0
        self._apply_opacity()

    # -- in and out of the scene
    def attach(self, scene: Any) -> SightStrip:
        """Put the strip (hidden) into the scene's screen layer and start its updater; the
        cone, if any, goes on the plan."""
        if self._placed:
            self._to_layout()
        self.scene = scene
        self._dip = 1.0
        self._pulse = {}
        self._curve_look = ("attached",)  # the curve's color and width set at the first frame
        self._set_hidden()
        _place_on_screen(scene, self)
        self._placed = True
        self._last = None
        if not any(u is self._updater for u in self.bands.updaters):
            self.bands.add_updater(self._updater, call_updater=True)
        if self.cone is not None:
            self.cone.restroke()
            self.cone.start()
            scene.add(self.cone)
        return self

    def detach(self) -> SightStrip:
        """Stop the updater and take the strip, its cone, and its traces out of the scene."""
        self.bands.remove_updater(self._updater)
        if self.cone is not None:
            self.cone.clear_updaters()
            if _in_scene(self.scene, self.cone):
                self.scene.remove(self.cone)
        for trace in self._traces:
            trace.clear_updaters()
            if _in_scene(self.scene, trace):
                self.scene.remove(trace)
        self._traces = []
        _take_off_screen(self.scene, self)
        return self

    def show(self, run_time: float = 0.6) -> m.Animation:
        """Fade the strip (and its cone) in. A procedure (the strip runs frame by frame)."""
        return _StripFade(self, 1.0, run_time=run_time)

    def hide(self, run_time: float = 0.6) -> m.Animation:
        """Fade the strip, its cone, and its traces out; it detaches itself at the end. A
        procedure."""
        return _StripFade(self, 0.0, detach=True, run_time=run_time)


def _follow_strip(strip: SightStrip, layout: np.ndarray):
    """A trace's updater: the trace's screen layout placed where the strip is now."""
    w0 = strip._curve_w0

    def follow(mob: m.VMobject) -> None:
        k, off = strip._placement()
        mob.set_points(k * layout + off)
        mob.set_stroke(width=w0 * k)

    return follow


class CurveTrace(m.VMobject):
    """A static brightness curve at a curve strip's live curve's place: what
    `SightStrip.freeze_curve` and `SightStrip.reference` return.

    It is a world mobject that follows the strip through pans, zooms, and breathing by its own
    small updater (one `set_points` a frame), so `m.FadeIn` and `m.FadeOut` bring it in and take
    it out without touching the screen layer. The strip fades it in `hide()` and removes it
    when it detaches. 2D scenes only (in 3D the strip is pinned and the trace is not).

    Args:
        strip: The curve strip it belongs to.
        layout: Its control points in the strip's screen layout.
        opacity: Its stroke opacity.
        z: Its z-index (20.5 under the live curve, 21.5 over it).
    """

    _unseen = True
    shared = m.VMobject.shared | {"strip"}

    def __init__(self, strip: SightStrip, layout: np.ndarray, *, opacity: float, z: float) -> None:
        super().__init__()
        st = _style()
        self.strip = strip
        self.layout = np.asarray(layout, dtype=float)
        self.opacity = float(opacity)
        k, off = strip._placement()
        self.set_points(k * self.layout + off)
        self.set_fill(opacity=0.0)
        self.set_stroke(st.STONE, width=strip._curve_w0 * k, opacity=self.opacity)
        self.joint_type = m.LineJointType.ROUND
        self.set_z_index(z)
        self.add_updater(_follow_strip(strip, self.layout))

    def opacity_now(self) -> float:
        """Its stroke opacity as drawn now."""
        rows = np.asarray(self.stroke_rgbas, dtype=float)
        return float(rows[:, 3].max()) if len(rows) else 0.0


class SightCone(m.VGroup):
    """The viewer's field of view on the plan (bible § 4.3): two `STONE` dashed lines at
    ±60° from the heading, 2.5 u long from the eye, at 0.4 opacity, over a faint `EDGE`
    wedge. It follows the viewer by its own small updater and is not part of the figure.

    Family: [0] wedge, [1] left edge, [2] right edge.

    Args:
        viewer: Whatever can look: `eye_point()` and `heading`.
        fov: The field of view, in radians.
        length: The length of the edges, in units.
    """

    _unseen = True
    shared = m.VGroup.shared | {"viewer"}

    def __init__(self, viewer: Any, *, fov: float = FOV, length: float = 2.5) -> None:
        super().__init__()
        self.viewer = viewer
        self.fov = float(fov)
        self.length = float(length)
        self._shown = 1.0
        self._build(None)
        self.add_updater(self._follow)

    def _parts(self, eye: np.ndarray, heading: float, shot: Shot) -> list[m.VMobject]:
        st = _style()
        half = self.fov / 2
        arc = heading + np.linspace(half, -half, 25)
        rim = np.column_stack([eye[0] + self.length * np.cos(arc),
                               eye[1] + self.length * np.sin(arc), np.zeros(25)])
        wedge = m.VMobject()
        wedge.set_points_as_corners([eye, *rim, eye])
        wedge.set_fill(st.EDGE, opacity=0.03 * self._shown).set_stroke(width=0, opacity=0)
        lines = []
        for end in (rim[0], rim[-1]):
            ln = m.DashedLine(eye, end, dash_length=shot.u(6.0), dashed_ratio=0.5)
            ln.set_stroke(st.STONE, width=shot.sw(1.5), opacity=0.4 * self._shown)
            lines.append(ln)
        return [wedge, *lines]

    def _build(self, shot: Shot | None) -> None:
        st = _style()
        shot = shot or st.shot()
        eye = np.asarray(self.viewer.eye_point(), float)
        parts = self._parts(eye, float(self.viewer.heading), shot)
        if len(self.submobjects) == 3:
            for old, new in zip(self.submobjects, parts):
                old.become(new)
        else:
            self.add(*parts)
        self.set_z_index(st.Z.UNDER)

    def restroke(self, shot: Shot | None = None) -> SightCone:
        """Redraw the cone's dashes and widths for a shot (bible § 1.2: 1.5 px, 6 on 6 off)."""
        self._build(shot)
        return self

    def start(self) -> SightCone:
        """Follow the viewer again (after `clear_updaters`)."""
        if not self.updaters:
            self.add_updater(self._follow)
        return self

    @staticmethod
    def _pose(cone: m.Mobject) -> tuple[np.ndarray, float]:
        pts = cone[0].points  # the wedge: the eye, then 25 rim points (corners every 4 points)
        eye = pts[0]
        mid = pts[4 * 13]
        return eye, float(np.arctan2(mid[1] - eye[1], mid[0] - eye[0]))

    def _follow(self, cone: m.Mobject) -> None:
        eye = np.asarray(self.viewer.eye_point(), float)
        heading = float(self.viewer.heading)
        at, was = self._pose(cone)
        turn = (heading - was + np.pi) % (2 * np.pi) - np.pi
        move = eye - at
        if abs(turn) > 1e-9:
            cone.rotate(turn, about_point=at)
        if np.abs(move).max() > 1e-9:
            cone.shift(move)

    def set_shown(self, k: float) -> SightCone:
        """Set the cone's visibility from 0 (hidden) to 1 (its normal faint look)."""
        self._shown = float(k)
        self[0].set_fill(opacity=0.03 * k)
        self[1].set_stroke(opacity=0.4 * k)
        self[2].set_stroke(opacity=0.4 * k)
        return self

    def fade_to(self, k: float, *, run_time: float = 0.6) -> m.Animation:
        """An animation of the cone's visibility to `k`."""
        self._shown = float(k)
        return m.AnimationGroup(
            self[0].animate(run_time=run_time).set_fill(opacity=0.03 * k),
            self[1].animate(run_time=run_time).set_stroke(opacity=0.4 * k),
            self[2].animate(run_time=run_time).set_stroke(opacity=0.4 * k),
        )


# ── Lineland's view ─────────────────────────────────────────────────────────────────────

FLASH_SECONDS = 0.3
"""How long a `LineSight` pip's ring flashes (script/s13.md LR 8)."""
FLASH_MIN_D = 1e-4
"""A change of the nearest thing flashes unless the new one stands exactly where the old one
did (its near end within this, u): things swapped at one place look the same (s13.026). The
Square's vertex 0.12 u off, against a neighbor at 0.1216 u, flashes."""
_ON_LINE = 1e-4  # how near the Line (u) a corner or a side counts as on it
_UNSET = object()


class _Pip(m.VGroup):
    """One of `LineSight`'s pips: [0] glow (40 px square at a quarter of the pip's opacity),
    [1] core (24 px), [2] ring (a 2 px square outline that flashes when the nearest thing that
    way changes: it leaves the glow's edge and grows from 40 to 80 px as it fades, in 0.3 s). `set_opacity(k)` keeps the glow at a quarter of the core, so
    `pip.animate.set_opacity(0.2)` dims it and `set_opacity(1.0)` restores its normal look."""

    def __init__(self, center: np.ndarray) -> None:
        super().__init__()
        st = _style()
        shot = _screen_shot()
        glow = m.Square(40 * PX).set_stroke(width=0).set_fill(st.EDGE, opacity=0)
        core = m.Square(24 * PX).set_stroke(width=0).set_fill(st.EDGE, opacity=0)
        ring = m.Square(40 * PX).set_fill(opacity=0)
        ring.set_stroke(st.EDGE, width=shot.sw(2.0), opacity=0)
        for sq in (glow, core, ring):
            sq.move_to(center)
        self.add(glow, core, ring)

    def set_opacity(self, opacity: float, family: bool = True) -> _Pip:
        k = max(0.0, float(opacity))
        self.submobjects[0].set_fill(opacity=min(1.0, 0.25 * k))
        self.submobjects[1].set_fill(opacity=min(1.0, k))
        if k <= 0.0:
            self.submobjects[2].set_stroke(opacity=0.0)
        return self


class _Pips(m.VGroup):
    """`LineSight.pips`: the north and the south pip; `set_opacity` sets both as each pip's
    own does."""

    def set_opacity(self, opacity: float, family: bool = True) -> _Pips:
        for pip in self.submobjects:
            pip.set_opacity(opacity)
        return self


def _pip_updater(owner: LineSight, i: int):
    """A pip's per-frame updater: a closure, so a tween's model of the pip runs it with the
    `LineSight`'s state."""

    def update(pip: m.VGroup) -> None:
        owner._update_pip(pip, i)

    return update


class _LineFade(_Procedure):
    """`LineSight.show` and `hide`: the pips (from their present opacity), the pip labels, and
    the label fade; it detaches the view at its end if asked."""

    def __init__(self, owner: LineSight, target: float, *, detach: bool = False,
                 run_time: float = 0.6) -> None:
        super().__init__(run_time)
        self.owner, self.target, self.detach_at_end = owner, float(target), bool(detach)
        self.start = owner._fade
        self.pip0 = [0.0, 0.0]

    def begin(self) -> None:
        super().begin()
        self.start = self.owner._fade
        self.pip0 = [float(np.asarray(p[1].fill_rgbas, float).reshape(-1, 4)[0, 3])
                     for p in self.owner.pips]

    def interpolate_mobject(self, alpha: float) -> None:
        s = m.smooth(float(alpha))
        o = self.owner
        o._fade = self.start + (self.target - self.start) * s
        for t in o.names:
            t.set_fill(opacity=o._fade)
        if o.label_text:
            o.label.set_fill(opacity=o._fade)
        for pip, a0 in zip(o.pips, self.pip0):
            pip.set_opacity(a0 + (self.target - a0) * s)

    def clean_up_from_scene(self, scene: Any) -> None:
        super().clean_up_from_scene(scene)
        if self.detach_at_end:
            self.owner.detach()


class LineSight(m.VGroup):
    """What a Linelander sees (bible § 4.5): only a point at each of its two eyes.

    Two square pips, 24 × 24 px, 220 px apart at the strip's place, labeled *North* (left,
    screen-left being Lineland's North) and *South*. Each shows the nearest thing that way at
    brightness `tanh(exp((0.5 − d) / 2))`, so a Man, a Woman, a child, and a thing look the same.
    It sees Linelanders, and plane figures and things where they touch, cut, or lie on the Line
    (the Square's corner in § 13, his cut in § 14), but only what is in the scene. When the
    nearest thing one way changes, that pip's ring flashes for 0.3 s (brightness alone hardly
    changes: a neighbor at 0.18 u and the Square's vertex at 0.12 u both show at 0.83), unless
    the new one stands exactly where the old one did (s13.026's visitors).

    What it sees: the world's members; once attached, every plane figure in the scene (a
    `figures.Figure`: the Square, wherever he touches or cuts the Line; a hypothetical figure
    shows nothing) and every Linelander in the scene on the world's Line that is not imagined
    (s13.026's visitors, s13.027's trio), so `LineSight(king, world, label=...)` sees what the
    scripts say without naming it; `also` (things, `sight.Thing`s or plain paths lying on the
    Line, which nothing else can tell from the Line's own drawing); and the figures the world's
    `cut_by` registered.

    Family: [0] `pips`, the north and the south pip (each glow, core, ring; each has the
    updater), [1] pip labels, [2] the viewer label, [3] an invisible mark that fixes the view's
    place. Script a pip with ordinary animations:
    `m.Indicate(sight.pips[1], color=st.EDGE, scale_factor=1.3)`,
    `sight.pips[0].animate(run_time=0.4).set_opacity(0.2)` and back with `set_opacity(1.0)`,
    `sight.pips.animate.set_opacity(0.0)`; never `FadeOut` a pip (a remover splits the view).
    The pips' updaters keep each pip at its place by the mark, so such a tween played while
    the frame moves (every breath) leaves no pip behind. `hide()` detaches it; `attach` it again
    for the next "strip on" (it is laid out again for the frame as it is then).

    Args:
        viewer: The Linelander who looks (`extent()`, `ends()`, or `x` and `length`).
        world: The `LineWorld` (its `members`), or any Linelanders and things.
        label: The label; None names the viewer ("the King's view" from its `title`, or
            "the Linelander's view"); "" for none.
        also: Things that may touch, cut, or lie on the Line, seen like a Linelander where one
            does: anything with `seen()` (a `Thing`, a figure) or a plain path (taken as
            `Thing(path)`, so the path itself can be faded in and out).
    """

    screen_live = True  # its updaters set its paint: the scene's live screen layer
    shared = m.VGroup.shared | {"viewer", "world", "scene", "also", "_last", "values",
                                "_near", "_near_d", "_flash_t0", "_pip_key", "_updaters"}

    def __init__(self, viewer: Any, world: Any, *, label: str | None = None,
                 also: Iterable[object] = ()) -> None:
        super().__init__()
        st = _style()
        shot = _screen_shot()
        self.viewer = viewer
        self.world = world
        self.also = [Thing(o) if (isinstance(o, m.VMobject) and not callable(getattr(o, "seen", None))
                                  and not callable(getattr(o, "extent", None))) else o
                     for o in also]
        self.scene: Any = None
        self._placed = False
        self._fade = 0.0
        self._last: tuple | None = None
        self.values = np.zeros(2)
        self._near: list[object] = [_UNSET, _UNSET]
        self._near_d = [np.inf, np.inf]
        self._flash_t0: list[float | None] = [None, None]
        self._pip_key: list[tuple | None] = [None, None]
        self._ground = np.array(m.ManimColor(st.GROUND).to_rgb())
        self._edge = np.array(m.ManimColor(st.EDGE).to_rgb())
        self.pips = _Pips(*(_Pip(np.array([x, LINE_Y, 0.0])) for x in (-110 * PX, 110 * PX)))
        self.pips.set_z_index(st.Z.STRIP)
        names = m.VGroup()
        for x, word in ((-110 * PX, "North"), (110 * PX, "South")):
            t = st.text(word, 36, italic=True, color=st.STONE, shot=shot)
            t.move_to([x, LINE_Y - (12 + 10) * PX - t.height / 2, 0.0])
            names.add(t)
        self.names = names.set_z_index(st.Z.HUD)
        title = getattr(viewer, "title", "") or "the Linelander"
        self.label_text = label if label is not None else _possessive(title)
        if self.label_text:
            lab = _label_mob(self.label_text)
            lab.shift([-lab.get_center()[0], LINE_Y + (20 + 18) * PX - _baseline(lab), 0.0])
        else:
            lab = m.VMobject()
        self.label = lab.set_z_index(st.Z.HUD)
        self._ends = (np.array([-110 * PX, LINE_Y, 0.0]), np.array([110 * PX, LINE_Y, 0.0]))
        self._mark = _anchor(*self._ends)  # the view's place (the pips' centers): nothing tweens it
        self.add(self.pips, self.names, self.label, self._mark)
        self._updaters = (_pip_updater(self, 0), _pip_updater(self, 1))

    # -- where it is
    def _placement(self) -> tuple[float, np.ndarray]:
        """The view's present scale and offset from its screen layout, read from its mark."""
        return _placement_from(self._mark, *self._ends)

    def _to_layout(self) -> None:
        """Undo a previous placement, back to screen units (before attaching again)."""
        k, off = self._placement()
        if abs(k - 1.0) < 1e-12 and np.allclose(off, 0.0, atol=1e-12):
            return
        self.shift(-off)
        self.scale(1.0 / k, scale_stroke=True, about_point=m.ORIGIN)

    def _keep_in_place(self, pip: m.VGroup, i: int) -> None:
        """Put a pip (the view's own, or a tween's model of it) back at its place by the mark,
        at its size, if a scene's tween left it elsewhere while the frame moved."""
        k, off = self._placement()
        want = k * self._ends[i] + off
        core = pip[1]
        c = np.asarray(core.get_center(), dtype=float)
        w, w0 = float(core.width), 24 * PX * k
        tol = 1e-6 * max(k, 1e-6)
        if abs(w - w0) > tol and w > 1e-12:
            pip.scale(w0 / w, about_point=c, scale_stroke=True)
        if np.abs(c - want).max() > tol:
            pip.shift(want - c)

    # -- what is on the Line
    def _members(self) -> list[Any]:
        mem = getattr(self.world, "members", None)
        if mem is None:
            mem = list(self.world)
        king = getattr(self.world, "king", None)
        out = list(mem)
        if king is not None and all(k is not king for k in out):
            out.append(king)
        return out

    def _line_y(self) -> float:
        line = getattr(self.world, "line", None)
        if line is not None and callable(getattr(line, "get_start", None)):
            return float(line.get_start()[1])
        try:
            from flatland import lineland

            return float(getattr(lineland, "LINE_Y", -0.9))
        except ImportError:
            return -0.9

    def _cut_span(self, thing: Any) -> tuple[float, float] | None:
        """The x range where a plane figure or thing touches, cuts, or lies on the Line."""
        y = self._line_y()
        s = thing.seen()
        xs: list[float] = []
        seg = np.asarray(s.segments, float).reshape(-1, 2, 2)
        if len(seg):
            ya, yb = seg[:, 0, 1] - y, seg[:, 1, 1] - y
            on_a, on_b = np.abs(ya) <= _ON_LINE, np.abs(yb) <= _ON_LINE
            xs += list(seg[on_a, 0, 0]) + list(seg[on_b, 1, 0])
            cross = (ya * yb < 0) & ~on_a & ~on_b
            if cross.any():
                t = ya[cross] / (ya[cross] - yb[cross])
                xs += list(seg[cross, 0, 0] + t * (seg[cross, 1, 0] - seg[cross, 0, 0]))
        pts = np.asarray(s.points, float).reshape(-1, 6)
        if len(pts):
            xs += list(pts[np.abs(pts[:, 1] - y) <= _ON_LINE, 0])
        return (float(min(xs)), float(max(xs))) if xs else None

    def _span(self, obj: Any) -> tuple[float, float] | None:
        extent = getattr(obj, "extent", None)
        if callable(extent):  # a Linelander: its x range (a Woman's lustrous core)
            lo, hi = extent()
            return (float(lo), float(hi))
        if callable(getattr(obj, "seen", None)):  # a plane figure or a thing
            return self._cut_span(obj)
        ends = getattr(obj, "ends", None)
        if callable(ends):
            a, b = ends()
            xa, xb = float(np.asarray(a)[0]), float(np.asarray(b)[0])
            return (min(xa, xb), max(xa, xb))
        if hasattr(obj, "x") and hasattr(obj, "length"):
            x, h = float(obj.x), float(obj.length) / 2
            return (x - h, x + h)
        return None

    def _scan(self) -> tuple[set[int] | None, list[Any]]:
        """The ids of everything in the scene (families included), and the plane figures and
        Linelanders in it, in the scene's order; (None, []) without a scene."""
        mobs = getattr(self.scene, "mobjects", None) if self.scene is not None else None
        if mobs is None:
            return None, []
        from flatland.figures import Figure

        ids: set[int] = set()
        found: list[Any] = []
        stack = list(reversed(mobs))
        while stack:
            mob = stack.pop()
            i = id(mob)
            if i in ids:
                continue
            ids.add(i)
            if isinstance(mob, Figure) or (callable(getattr(mob, "extent", None))
                                           and hasattr(mob, "imagined")):
                found.append(mob)
            stack.extend(reversed(mob.submobjects))
        return ids, found

    def _things(self, present: set[int] | None,
                found: Sequence[Any] = ()) -> list[tuple[Any, tuple[float, float]]]:
        """What may be seen, with its x range on the Line: the world's members, `also`, the
        world's `cutters`, then the plane figures and Linelanders `found` in the scene."""
        out: list[tuple[Any, tuple[float, float]]] = []
        for o in self._members():
            if o is self.viewer or not _is_present(o, present) or _vanished(o):
                continue
            s = self._span(o)
            if s is not None:
                out.append((o, s))
        others = list(self.also)
        for fig in getattr(self.world, "cutters", ()) or ():  # LineWorld.cut_by's figures
            if not any(fig is f for f in others):
                others.append(fig)
        known = {id(o) for o, _ in out}
        for fig in others:
            if (fig is self.viewer or id(fig) in known or not _is_present(fig, present)
                    or _vanished(fig)):
                continue
            known.add(id(fig))
            s = self._span(fig)
            if s is not None:
                out.append((fig, s))
        if found:
            y = self._line_y()
            for obj in found:
                if obj is self.viewer or id(obj) in known or _vanished(obj):
                    continue
                if callable(getattr(obj, "extent", None)):  # a Linelander: on this Line, real
                    if bool(getattr(obj, "imagined", False)):
                        continue
                    try:
                        if abs(float(obj.y) - y) > 1e-3:
                            continue
                    except (AttributeError, TypeError, ValueError):
                        continue
                elif bool(getattr(getattr(obj, "look", None), "hypothetical", False)):
                    continue  # an imagined figure (s14's ghosts) shows nothing: not asked
                s = self._span(obj)
                if s is not None:
                    out.append((obj, s))
        return out

    def nearest(self) -> tuple[tuple[Any, float], tuple[Any, float]]:
        """The nearest thing North and South of the viewer and the gap to it, end to end:
        ((thing or None, d), (thing or None, d)), d infinite where nothing is."""
        me = self._span(self.viewer)
        north: tuple[Any, float] = (None, np.inf)
        south: tuple[Any, float] = (None, np.inf)
        if me is None:
            return north, south
        present, found = self._scan()
        for obj, s in self._things(present, found):
            if s[1] <= me[0] + 1e-9:
                d = me[0] - s[1]
                if d < north[1]:
                    north = (obj, d)
            elif s[0] >= me[1] - 1e-9:
                d = s[0] - me[1]
                if d < south[1]:
                    south = (obj, d)
        return north, south

    def distances(self) -> tuple[float, float]:
        """The distances to the nearest thing North and South of the viewer (inf if none)."""
        (_, dn), (_, ds) = self.nearest()
        return (dn, ds)

    # -- the per-frame work
    def _update_pip(self, pip: m.VGroup, i: int, now: float | None = None) -> None:
        t = float(_clock.now) if now is None else float(now)
        self._keep_in_place(pip, i)
        obj, d = self.nearest()[i]  # asked afresh each time: a cache by scene time went stale
        # at a play's end, which shares its instant with the play's last frame
        prev = self._near[i]
        if prev is _UNSET:
            self._near[i], self._near_d[i] = obj, d
        elif obj is not prev:
            d0 = self._near_d[i]
            if (obj is None or prev is None or not (np.isfinite(d) and np.isfinite(d0))
                    or abs(d - d0) >= FLASH_MIN_D):
                self._flash_t0[i] = t
            self._near[i], self._near_d[i] = obj, d
        else:
            self._near_d[i] = d
        v = 0.0 if not np.isfinite(d) else float(np.tanh(np.exp((0.5 - d) / 2.0)))
        self.values[i] = v
        u = None
        t0 = self._flash_t0[i]
        if t0 is not None:
            u = max(0.0, (t - t0) / FLASH_SECONDS)
            if u >= 1.0:
                self._flash_t0[i] = None
                u = None
        core = pip[1]
        alpha = float(np.asarray(core.fill_rgbas, float).reshape(-1, 4)[0, 3])
        key = (round(v, 6), None if u is None else round(u, 4), round(alpha, 4))
        if key == self._pip_key[i]:
            return
        self._pip_key[i] = key
        rgb = self._ground * (1 - v) + self._edge * v
        for leaf in (pip[0], core):
            rows = np.array(leaf.fill_rgbas, dtype=float).reshape(-1, 4)
            rows[:, :3] = rgb
            leaf.fill_rgbas = rows
        ring = pip[2]
        if u is None:
            ring.set_stroke(opacity=0.0)
            return
        c = core.get_center()
        k = float(core.width) / (24 * PX)
        h = 0.5 * (40 + 40 * (1 - (1 - u) ** 2)) * PX * k  # from the glow's edge, 40 to 80 px
        ring.set_points_as_corners([c + [h, h, 0], c + [-h, h, 0], c + [-h, -h, 0],
                                    c + [h, -h, 0], c + [h, h, 0]])
        ring.set_stroke(opacity=0.9 * (1 - u) ** 2 * min(1.0, alpha))

    def _tick(self, pips: m.VGroup | None = None, now: float | None = None) -> None:
        """Update both pips now (the updaters do it every frame)."""
        group = self.pips if pips is None else pips
        for i, pip in enumerate(group.submobjects[:2]):
            self._update_pip(pip, i, now)

    # -- in and out of the scene
    def attach(self, scene: Any) -> LineSight:
        """Put the pips (hidden) into the screen layer and start their updaters; again after
        `hide()` for the next "strip on", laid out for the frame as it is then."""
        if self._placed:
            self._to_layout()
        self.scene = scene
        self._fade = 0.0
        for t in self.names:
            t.set_fill(opacity=0)
        if self.label_text:
            self.label.set_fill(opacity=0)
        self.pips.set_opacity(0.0)
        _place_on_screen(scene, self)
        self._placed = True
        for i, pip in enumerate(self.pips):
            self._keep_in_place(pip, i)
        self._near = [_UNSET, _UNSET]
        self._flash_t0 = [None, None]
        self._pip_key = [None, None]
        for pip, up in zip(self.pips, self._updaters):
            if not any(u is up for u in pip.updaters):
                pip.add_updater(up, call_updater=True)
        return self

    def detach(self) -> LineSight:
        """Stop the updaters and take the pips out of the scene."""
        for pip, up in zip(self.pips, self._updaters):
            pip.remove_updater(up)
        _take_off_screen(self.scene, self)
        return self

    def show(self, run_time: float = 0.6) -> m.Animation:
        """Fade the pips and labels in. A procedure."""
        return _LineFade(self, 1.0, run_time=run_time)

    def hide(self, run_time: float = 0.6) -> m.Animation:
        """Fade the pips out; they detach themselves at the end. A procedure."""
        return _LineFade(self, 0.0, detach=True, run_time=run_time)


# ── the strip as a still picture ────────────────────────────────────────────────────────

_SWIM_MARGIN_PX = 64.0  # the view a still strip keeps beyond each end, for `swim`


@functools.lru_cache(maxsize=2)
def _street_view(seed: int = 1884) -> tuple[np.ndarray, int, int]:
    """A seeded street view computed once by `cast` (people of three to eight sides, three
    Women, house fronts; `FOG_STREET`), with `_SWIM_MARGIN_PX` of view beyond each end:
    (rows, margin in rays, visible rays)."""
    st = _style()
    rng = np.random.default_rng(seed)
    edge = np.array(m.ManimColor(st.EDGE).to_rgb())
    spacing = 1536.0 / (RAYS - 1)
    margin = int(math.ceil(_SWIM_MARGIN_PX / spacing))
    n = RAYS + 2 * margin
    fov = FOV * (n - 1) / (RAYS - 1)
    half = fov / 2
    parts: list[Sightable] = []
    for _ in range(16):
        sides = int(rng.choice([3, 3, 4, 4, 5, 6, 8]))
        d = rng.uniform(1.5, 10.0)
        a = np.pi / 2 + rng.uniform(-0.95, 0.95) * half
        c = d * np.array([np.cos(a), np.sin(a)])
        ang = rng.uniform(0.0, 2 * np.pi) + 2 * np.pi * np.arange(sides) / sides
        v = c + 0.5 * np.column_stack([np.cos(ang), np.sin(ang)])
        parts.append(Sightable.of_lines(np.stack([v, np.roll(v, -1, axis=0)], axis=1), 1.0, edge))
    for _ in range(3):
        d = rng.uniform(2.0, 8.0)
        a = np.pi / 2 + rng.uniform(-0.9, 0.9) * half
        c = d * np.array([np.cos(a), np.sin(a)])
        h = rng.uniform(0.0, 2 * np.pi)
        u = 0.5 * np.array([np.cos(h), np.sin(h)])
        back, front = c - u, c + u
        parts.append(Sightable(np.array([[back, front]]), np.array([[0.35, 1.0]]),
                               edge.reshape(1, 3),
                               np.array([[*front, 1.3, *edge], [*back, 0.35, *edge]])))
    for _ in range(4):
        y = rng.uniform(9.0, 14.0)
        x0 = rng.uniform(-14.0, 6.0)
        length = rng.uniform(4.0, 8.0)
        wall = np.array([[[x0, y], [x0 + length, y + rng.uniform(-2.0, 2.0)]]])
        parts.append(Sightable.of_lines(wall, INANIMATE, STONE_RGB))
    rows = cast(np.zeros(3), np.pi / 2, Sightable.concat(parts), fov=fov, n=n, fog=FOG_STREET)
    return rows, margin, RAYS


def _extended(rows: np.ndarray | None) -> tuple[np.ndarray, int, int]:
    """A still strip's view with its margins: the street view for None; given rows (RGBA, or
    brightness values in `EDGE`) padded with ground beyond each end."""
    if rows is None:
        return _street_view()
    st = _style()
    r = np.asarray(rows, dtype=float)
    if r.ndim == 1:
        r = _rows(np.clip(r, 0.0, 1.0), np.tile(np.array(m.ManimColor(st.EDGE).to_rgb()),
                                                 (len(r), 1)))
    n = len(r)
    if n < 2:
        raise ValueError("a still strip needs two rows or more")
    margin = int(math.ceil(_SWIM_MARGIN_PX / (1536.0 / (n - 1))))
    ground = np.array([*m.ManimColor(st.GROUND).to_rgb(), 1.0])
    body = np.column_stack([r[:, :3], np.ones(n)])
    pad = np.tile(ground, (margin, 1))
    return np.vstack([pad, body, pad]), margin, n


class _StillFade(_Procedure):
    """`StillStrip.show` and `hide`: every part's opacity from where it is to its look (or to 0);
    it detaches the still strip at the end if asked."""

    def __init__(self, owner: StillStrip, target: float, *, detach: bool = False,
                 run_time: float = 0.6) -> None:
        super().__init__(run_time)
        self.owner, self.target, self.detach_at_end = owner, float(target), bool(detach)
        self.start = owner._fade

    def begin(self) -> None:
        super().begin()
        self.start = self.owner._fade

    def interpolate_mobject(self, alpha: float) -> None:
        o = self.owner
        o._fade = self.start + (self.target - self.start) * m.smooth(float(alpha))
        o._apply()

    def clean_up_from_scene(self, scene: Any) -> None:
        super().clean_up_from_scene(scene)
        if self.detach_at_end:
            self.owner.detach()


class _StillSwim(_Procedure):
    """`StillStrip.swim`: the line's gradient slid to and fro, the paint only (the line's
    points stay, so the scene may carry it with the frame); the number of swings is fitted to
    the run time when it begins (a line may lengthen it), so it ends where it began."""

    def __init__(self, owner: StillStrip, amplitude_px: float, period: float,
                 run_time: float) -> None:
        super().__init__(run_time)
        self.owner = owner
        self.amplitude = float(amplitude_px)
        self.period = max(1e-3, float(period))
        self.swings = 1

    def begin(self) -> None:
        super().begin()
        self.swings = max(1, int(round(float(self.run_time) / self.period)))

    def interpolate_mobject(self, alpha: float) -> None:
        a = float(alpha)
        self.owner._paint(self.amplitude * math.sin(2 * math.pi * self.swings * a))


class StillStrip(m.VGroup):
    """The sight strip's look as a still picture with no updater (script/s18.md LR1): for 3D
    scenes and transitions. Laid out in screen units, as `SightStrip`, and used the same way:
    `attach(scene)` puts it in the screen layer hidden (pinned in 3D), `show()` fades it in,
    `swim()` slides its gradient, `hide()` fades it out and takes it away.

    Family: [0] backing (`GROUND` at 0.9 with `backing=True`, else transparent: over a cover or
    a void a backing would read as a box), [1] `line` (glow 34 px, glow 18 px, the 8 px line),
    [2] `ticks` (center ticks, end ticks), [3] `label`, [4] an invisible mark that fixes its
    place. Built hidden. Its changes are procedures that set paint only, so in 2D the scene
    carries it with the frame (it is a live member of the screen layer) and nothing it plays
    fights the frame's moves. The label and ticks stay where they are when a scene moves
    `line` (s18.002's rise): `hide()` them with the rest when the shot is done.

    Args:
        rows: (n, 4) RGBA rows (`cast`, or a strip's `rows`) or (n,) brightness values; None
            for a seeded street view computed once by `cast`.
        label: The label ("the Square's view"); None or "" for none.
        backing: Whether the backing shows.
    """

    screen_live = True  # its procedures set its paint: the scene's live screen layer
    shared = m.VGroup.shared | {"scene"}
    _ALPHAS = (0.10, 0.32, 1.0)

    def __init__(self, rows: np.ndarray | None = None, *, label: str | None = None,
                 backing: bool = False) -> None:
        super().__init__()
        st = _style()
        shot = _screen_shot()
        self.scene: Any = None
        self._ext, self._margin, self._n = _extended(rows)
        self._backing_k = 0.9 if backing else 0.0
        self._fade = 0.0
        self._rgb = self._shifted(0.0)[:, :3]
        self.backing = m.Rectangle(width=1600 * PX, height=BACKING_PX * PX, stroke_width=0)
        self.backing.set_fill(st.GROUND, opacity=0.0)
        self.backing.move_to([0.0, -4.0 + 110 * PX, 0.0])
        self.backing.set_z_index(st.Z.STRIP_BACK)
        bands = []
        for h in (34, 18, 8):
            r = m.Rectangle(width=LINE_W, height=h * PX, stroke_width=0, fill_opacity=1.0)
            r.set_sheen_direction(m.RIGHT)
            r.move_to([0.0, LINE_Y, 0.0])
            bands.append(r)
        self.line = m.VGroup(*bands).set_z_index(st.Z.STRIP)
        w = shot.sw(1.5)
        center = m.VMobject()
        center.set_points_as_corners([[0, LINE_Y + 23 * PX, 0], [0, LINE_Y + 33 * PX, 0]])
        center.start_new_path(np.array([0, LINE_Y - 23 * PX, 0]))
        center.add_line_to(np.array([0, LINE_Y - 33 * PX, 0]))
        center.set_stroke(st.STONE, width=w, opacity=0.0).set_fill(opacity=0)
        ends = m.VMobject()
        x = LINE_W / 2
        ends.set_points_as_corners([[-x, LINE_Y - 4 * PX, 0], [-x, LINE_Y + 4 * PX, 0]])
        ends.start_new_path(np.array([x, LINE_Y - 4 * PX, 0]))
        ends.add_line_to(np.array([x, LINE_Y + 4 * PX, 0]))
        ends.set_stroke(st.STONE, width=w, opacity=0.0).set_fill(opacity=0)
        self.ticks = m.VGroup(center, ends).set_z_index(st.Z.HUD)
        self.label_text = label or ""
        if self.label_text:
            lab = _label_mob(self.label_text)
            lab.shift([-LINE_W / 2 - lab.get_left()[0],
                       LINE_Y + (17 + 18) * PX - _baseline(lab), 0.0])
        else:
            lab = m.VMobject()
            lab.set_points_as_corners([[-LINE_W / 2, LINE_Y + 40 * PX, 0]] * 2)
            lab.set_stroke(opacity=0, width=0).set_fill(opacity=0)
        self.label = lab.set_z_index(st.Z.HUD)
        self._ends = (np.array([-LINE_W / 2, LINE_Y, 0.0]), np.array([LINE_W / 2, LINE_Y, 0.0]))
        self._mark = _anchor(*self._ends)  # its place: the line may be scripted to rise, not this
        self._placed = False
        self.add(self.backing, self.line, self.ticks, self.label, self._mark)
        self._apply()

    def _shifted(self, shift_px: float) -> np.ndarray:
        """The visible rows with the view slid `shift_px` to the right (linear between rays)."""
        n, ext = self._n, self._ext
        pos = self._margin + np.arange(n) - shift_px / (1536.0 / (n - 1))
        i0 = np.clip(np.floor(pos).astype(int), 0, len(ext) - 2)
        f = np.clip(pos - i0, 0.0, 1.0)[:, None]
        return ext[i0] * (1 - f) + ext[i0 + 1] * f

    def _bands(self) -> None:
        for band, a in zip(self.line, self._ALPHAS):
            rows = np.ones((self._n, 4))
            rows[:, :3] = self._rgb
            rows[:, 3] = a * self._fade
            band.fill_rgbas = rows

    def _paint(self, shift_px: float) -> None:
        """Show the view slid `shift_px` to the right."""
        self._rgb = self._shifted(shift_px)[:, :3]
        self._bands()

    def _apply(self) -> None:
        """Every part's opacity for the present fade."""
        f = self._fade
        self.backing.set_fill(opacity=self._backing_k * f)
        self._bands()
        self.ticks[0].set_stroke(opacity=1.0 * f)
        self.ticks[1].set_stroke(opacity=0.5 * f)
        if self.label_text:
            self.label.set_fill(opacity=1.0 * f)

    def attach(self, scene: Any) -> StillStrip:
        """Put the still strip (hidden) into the scene's screen layer; again after `hide()`,
        laid out for the frame as it is then."""
        if self._placed:
            k, off = _placement_from(self._mark, *self._ends)
            if abs(k - 1.0) > 1e-12 or not np.allclose(off, 0.0, atol=1e-12):
                self.shift(-off)
                self.scale(1.0 / k, scale_stroke=True, about_point=m.ORIGIN)
        self.scene = scene
        self._fade = 0.0
        self._apply()
        _place_on_screen(scene, self)
        self._placed = True
        return self

    def detach(self) -> StillStrip:
        """Take it out of the screen layer."""
        _take_off_screen(self.scene, self)
        return self

    def swim(self, amplitude_px: float = 40.0, *, period: float = 1.5,
             run_time: float | None = None) -> m.Animation:
        """The gradient slides to and fro along the line, the line's ends staying put: "a
        dizzy, sickening sensation of sight" (s18.002). A procedure that sets the line's paint.

        Args:
            amplitude_px: How far it slides each way, px (at most 64).
            period: Seconds per swing, to and fro; the swings are fitted to the run time.
            run_time: Seconds; None for two swings.

        Returns:
            The animation.

        Raises:
            ValueError: For an amplitude over 64 px (the view the still strip keeps).
        """
        if abs(amplitude_px) > _SWIM_MARGIN_PX:
            raise ValueError(f"a still strip swims at most {_SWIM_MARGIN_PX:g} px, "
                             f"not {amplitude_px}")
        total = 2.0 * float(period) if run_time is None else float(run_time)
        return _StillSwim(self, amplitude_px, period, total)

    def show(self, run_time: float = 0.6) -> m.Animation:
        """Fade every part in to the strip's look. A procedure."""
        return _StillFade(self, 1.0, run_time=run_time)

    def hide(self, run_time: float = 0.6) -> m.Animation:
        """Fade every part out; it detaches itself at the end if it was attached. A procedure."""
        return _StillFade(self, 0.0, detach=self.scene is not None, run_time=run_time)


def still_strip(rows: np.ndarray | None = None, *, label: str | None = None,
                backing: bool = False) -> StillStrip:
    """The sight strip's look with no updater (script/s18.md LR1): a `StillStrip`, built
    hidden; `attach(self)` it, then play `show()`.

    Args:
        rows: (n, 4) RGBA rows or (n,) brightness values; None for a seeded street view.
        label: The label; None or "" for none.
        backing: Whether its `GROUND` backing shows (not over a cover or a void).

    Returns:
        The still strip, laid out in screen units, not yet in the scene.
    """
    return StillStrip(rows, label=label, backing=backing)
