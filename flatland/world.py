"""The world of Flatland: the ground, houses, buildings, the town, trees, rain, fog, the compass,
the half-hour glass, tablets, and props (bible § 1.5, § 3, § 11.4).

Everything here is inanimate, so it is drawn in `STONE`, thinner than people, and without glow
(§ 2: "the lines of inanimate objects ... being dimmer than the lines of Men and Women").
Every drawing is *styled*: `restroke(shot)` sets its stroke widths for a shot from the table
of bible § 1.2, so a cut or a zoom keeps lines the same width on screen.

Coordinates are world units (one unit is eleven inches), North up. The town has one map in
one coordinate system, its origin at the center of the General Assembly Hall (bible § 3.3).

Deviations from the contract (bible § 11.4), each with its reason:

- `House` family [3] (shut doors and lock dots) starts empty: `shut(which)` adds a door's line
  the first time (at opacity 0, then fades it in), so a house with fifteen doors does not draw
  fifteen invisible lines every frame. A label, if any, is [4].
- `SquareHouse` adds [4] partitions and [5] the cupboard; its jambs [2] include the interior
  doors' (the p. 87 figure draws "short cross-strokes like door-jambs" on most partitions).
  Ruling 9: the Women's passage's walls open where the strip rooms' mouths meet them (gaps the
  mouths' widths, each closed at its inner side by the strip room's partition, carried 0.14 u
  to the passage wall), so a plan never shows a Woman walled in; the door widths stand.
- `Town.build` takes `skip=` (place names to leave out). In "plan" the jambs are subpaths of
  the walls path, at the walls' width; the Women's doors' jambs are a third leaf,
  `.women_doors` (script/s04.md #20), so a plan is three leaves for any number of houses.
- `Rain` takes `frame=` (the camera frame whose area it fills when `area` is None): a mobject
  cannot find the scene's camera by itself. `start(sweep=True)` lets the rain sweep down from
  the top of its area (§ 2's onset); `stop(drain=True)` lets the streaks fall out; `begin()`
  and `end()` do either on a cue (script/s02.md LR4).
- `building()` also knows "house", "noble_house", "ranks" (the Assembly's zones), "hills", and
  "remote" (the antiquarian's farm), which the map of § 3.3 names but the shape list does not.
  Every polygonal building is a `Building` with named doors (`door`, `shut`, `open`, `lock`).
- Trees are stroked from their own table (bible § 1.2: 2.0 and 1.5 px at STREET), since
  `style.Level` has no tree widths; hills are 1.5 px at every width, so their caverns still show
  at CITY width, where partitions are not drawn (script/s18.md LR3).
- `SquareHouse.labels` keeps "0.75 u below the anchor" for the large rooms only: size 32 small
  caps is the floor (bible § 7.2) and does not fit the narrow rooms, so those are named outside
  the walls, as the p. 87 figure names them, and the Sons and Grandsons get one label each.
- The lift follows bible § 1.5's formula, GROUND + 8 · (1.00, 0.92, 0.78) at the center, which
  is (21, 19, 17), `style.LIFT` (the first palette table said (21, 19, 15)).
- `Ground.tint` cross-fades an overlay image (a pure tween): the lift's center moves toward
  GROUND + 8 % of the way to the color; `untint` fades the overlays out. `fade_to` and `restore`
  cross-fade to a flat color and back the same way (script/s20.md LR1).
- `world.tablet`'s marks are seen by the strip through the tablet's own `seen()` (the base line
  where no mark lies, each mark at its luminance), which is what wrapping each mark in a
  `sight.Thing` would give, without a second list to keep in step.
- `House.center` and `Building.center` are properties (the contract's `Hall.center`, and
  script/s02.md's `world.House(h.center, R=3.5)`); they shadow `Mobject.center()`.
- `Town`'s methods are class methods (one map): `world.Town.street_points(...)`, as
  docs/library_requests.md #63 writes it, is `world.TOWN.street_points(...)`.
- `FogWash` covers its area and no more (it reached 20 u east of it, which spilled fog over the
  diagrams of script/s06.md); `drift` widens it as it needs, from the noise's continuation.

Speed-ups (same results):

- Importing this module points ManimGX 0.1.1's `subpath_ranges` at a vectorized copy (see
  `_subpath_ranges`): rain's per-frame shapes and a city plan's first upload were spending
  30 ms a frame and seconds in its per-subpath `np.allclose`.
- Rain re-enters each streak at the top of the stretch of column it left (the area's top, or
  the lower edge of a house's dry patch), so the density stays even and the dry patch is the
  few units the bible asks; new streaks grow in from where they enter, so nothing pops.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Any, ClassVar

import manimgx as m
import numpy as np
from manimgx.mobject import flow

if TYPE_CHECKING:  # pragma: no cover
    from flatland.figures import Figure
    from flatland.sight import Sightable
    from flatland.style import Level, Shot

__all__ = [
    "Lines",
    "Sketch",
    "Ground",
    "House",
    "PlanHouse",
    "SquareHouse",
    "NobleHouse",
    "Cupboard",
    "Apartment",
    "apartment",
    "family_house",
    "Building",
    "Hall",
    "University",
    "Cemetery",
    "Hills",
    "hills",
    "Place",
    "Town",
    "TOWN",
    "building",
    "tree",
    "Tree",
    "Rain",
    "compass",
    "FogWash",
    "south_field",
    "HourGlass",
    "Tablet",
    "tablet",
    "Prop",
    "prop",
]


def _style():
    """The style module, imported when first needed (it is built alongside this one)."""
    from flatland import style

    return style


# ── a speed-up of ManimGX 0.1.1 for paths of many subpaths ──────────────────────────────


def _subpath_ranges(points: np.ndarray, atol: float, dims: int = 3) -> list[tuple[int, int, bool]]:
    """`manimgx.drawing.geometry.subpath_ranges` with its closure test vectorized.

    ManimGX 0.1.1 tests each subpath's closure with its own `np.allclose`, about 0.1 ms each,
    every time a path's shape changes: 30 ms a frame for rain of 290 streaks (*measured*,
    40 % of a street shot), seconds for a city plan's first upload. This computes the same
    breaks and the same closures (allclose's rule, |a − b| ≤ atol + 1e-5 |b|) for all
    subpaths at once; on 300 random paths its results are identical (tests/test_world.py).
    """
    n = len(points) - len(points) % 4
    if n < 4:
        return []
    pts = np.asarray(points)
    ends, starts = pts[3:n - 1:4, :dims], pts[4:n:4, :dims]
    breaks = ~np.all(np.abs(ends - starts) <= atol + 1e-5 * np.abs(starts), axis=1)
    splits = np.concatenate([[0], (np.flatnonzero(breaks) + 1) * 4, [n]])
    a, b = splits[:-1], splits[1:]
    keep = (b - a) >= 4
    a, b = a[keep], b[keep]
    pa, pb = pts[a, :dims], pts[b - 1, :dims]
    closed = np.all(np.abs(pa - pb) <= atol + 1e-5 * np.abs(pb), axis=1)
    return [(int(x), int(y), bool(c)) for x, y, c in zip(a.tolist(), b.tolist(), closed.tolist())]


def _install_subpath_ranges() -> None:
    """Point ManimGX's modules at `_subpath_ranges` (once; same results, faster)."""
    import importlib

    from manimgx.drawing import geometry

    if getattr(geometry.subpath_ranges, "_flatland", False):
        return
    _subpath_ranges._flatland = True  # type: ignore[attr-defined]
    _subpath_ranges._original = geometry.subpath_ranges  # type: ignore[attr-defined]
    for name in ("manimgx.drawing.geometry", "manimgx.rendering.feed", "manimgx.mobject",
                 "manimgx.cli.diagnostics"):
        try:
            mod = importlib.import_module(name)
        except Exception:  # noqa: BLE001 (a module this build lacks)
            continue
        if getattr(mod, "subpath_ranges", None) is not None:
            mod.subpath_ranges = _subpath_ranges


_install_subpath_ranges()


def _p(x: float, y: float) -> np.ndarray:
    return np.array([float(x), float(y), 0.0])


def _v3(point: Any) -> np.ndarray:
    a = np.asarray(point, dtype=float).reshape(-1)
    return np.array([a[0], a[1], a[2] if len(a) > 2 else 0.0])


def _unit(angle: float) -> np.ndarray:
    return np.array([np.cos(angle), np.sin(angle), 0.0])


def _smooth(t: float) -> float:
    t = min(max(float(t), 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def _keyed(times: Sequence[float]) -> Callable[[float], float]:
    """A rate function for a keyed `Transform` of k + 1 keys: the j-th step between keys runs
    over the stretch `times[j]` to `times[j + 1]` of the run (fractions from 0 to 1), eased.
    ManimGX spaces a Transform's keys evenly in its eased progress, so this places each step
    in time; a step of zero length is taken at once."""
    ts = [float(t) for t in times]
    k = len(ts) - 1

    def rate(t: float) -> float:
        t = min(max(float(t), 0.0), 1.0)
        for j in range(k):
            a, b = ts[j], ts[j + 1]
            if t <= b or j == k - 1:
                u = (1.0 if t >= b else 0.0) if b - a <= 1e-9 else (t - a) / (b - a)
                return (j + _smooth(u)) / k
        return 1.0

    return rate


# ── compass directions ──────────────────────────────────────────────────────────────────

_COMPASS: dict[str, float] = {"n": 90.0, "ne": 45.0, "e": 0.0, "se": -45.0, "s": -90.0,
                              "sw": -135.0, "w": 180.0, "nw": 135.0}
_LONG: dict[str, str] = {"north": "n", "northeast": "ne", "east": "e", "southeast": "se",
                         "south": "s", "southwest": "sw", "west": "w", "northwest": "nw"}
_LONG_OF: dict[str, str] = {v: k for k, v in _LONG.items()}


def _norm(name: object) -> str:
    return str(name).lower().replace("_", "").replace("-", "").replace(" ", "")


def _side_key(name: object) -> str | None:
    """"N", "north", "North-East", "north_east" ... as a short compass key ("n", "ne"), or
    None if the name is not a compass direction."""
    k = _norm(name)
    k = _LONG.get(k, k)
    return k if k in _COMPASS else None


def _direction(side: str | float) -> float:
    """A direction in radians from a compass name or an angle."""
    if isinstance(side, (int, float, np.floating, np.integer)) and not isinstance(side, bool):
        return float(side)
    k = _side_key(side)
    if k is None:
        raise ValueError(f"no compass direction {side!r}: N, NE, E, SE, S, SW, W, NW, "
                         "their long names, or an angle in radians")
    return float(np.deg2rad(_COMPASS[k]))


def _compass_of(angle: float) -> str:
    """The nearest of the eight compass keys to a direction."""
    names = ["e", "ne", "n", "nw", "w", "sw", "s", "se"]
    deg = float(np.rad2deg(angle)) % 360.0
    return names[int(np.round(deg / 45.0)) % 8]


# ── styled lines ────────────────────────────────────────────────────────────────────────

_TREES = {  # trunk, branches (px), bible § 1.2
    "city": (0.8, 0.0),
    "town": (1.2, 0.8),
    "street": (2.0, 1.5),
    "house": (2.0, 1.5),
    "room": (2.0, 1.5),
    "close": (2.4, 1.8),
    "detail": (2.4, 1.8),
}
_FIXED = {"diagram": 1.5, "rain": 1.2, "rule": 1.5}


def role_px(role: str, level: Level) -> float:
    """The width in master pixels of a kind of line at a scale level (bible § 1.2).

    Args:
        role: "wall", "roof", "partition" (also jambs and furniture), "trunk", "branch",
            "diagram", "rain", "rule", or "edge" (people's edge width: a tablet's marks).
        level: The scale level (`style.Shot.level`).
    """
    if role in _FIXED:
        return _FIXED[role]
    if role in ("trunk", "branch"):
        row = _TREES.get(str(level.name).lower(), _TREES["street"])
        return row[0] if role == "trunk" else row[1]
    value = getattr(level, role, None)
    return float(value) if value else 0.0


def _point_at(pts: np.ndarray, cum: np.ndarray, t: float) -> tuple[np.ndarray, int]:
    i = int(np.clip(np.searchsorted(cum, t, side="right") - 1, 0, len(pts) - 2))
    seg = cum[i + 1] - cum[i]
    f = 0.0 if seg <= 1e-12 else (t - cum[i]) / seg
    return pts[i] + f * (pts[i + 1] - pts[i]), i


def _dash_polylines(polys: Iterable[Sequence[np.ndarray]], on: float,
                    off: float) -> list[list[np.ndarray]]:
    """Dashes along polylines: `on` drawn, `off` blank, each polyline starting with a dash
    (a dash may turn a corner)."""
    out: list[list[np.ndarray]] = []
    period = max(on + off, 1e-9)
    for poly in polys:
        pts = np.asarray([_v3(q) for q in poly], float)
        if len(pts) < 2:
            continue
        cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        total = float(cum[-1])
        t = 0.0
        while t < total - 1e-9:
            t1 = min(t + on, total)
            a, i0 = _point_at(pts, cum, t)
            b, i1 = _point_at(pts, cum, t1)
            mid = [pts[j] for j in range(i0 + 1, i1 + 1) if t < cum[j] < t1]
            out.append([a, *mid, b])
            t += period
    return out


class Lines(m.VMobject):
    """Straight polylines in one path, stroked by their role (bible § 1.2).

    Each polyline is a subpath; a polyline that starts where the last one ended continues it,
    so corners are mitered. Gaps between polylines stay open (door gaps), which is why the
    path is never filled.

    Args:
        polylines: Sequences of points (2- or 3-vectors).
        role: How it is stroked: "wall", "roof", "partition", "trunk", "branch", "diagram",
            "rain", "rule", "edge" (see `role_px`).
        color: The stroke color; None is `STONE`.
        opacity: The stroke opacity.
        px: A fixed width in master pixels, instead of the role's.
        shot: The shot to stroke for; None is the current shot.
        dash: (on, off) in master pixels to draw the polylines dashed (bible § 1.2: 6 on, 6
            off); `restroke` lays the dashes out again for each shot, so they stay that long
            on screen.
    """

    def __init__(self, polylines: Iterable[Sequence[Any]], *, role: str = "wall",
                 color: m.ManimColor | None = None, opacity: float = 1.0,
                 px: float | None = None, shot: Shot | None = None,
                 dash: tuple[float, float] | None = None) -> None:
        super().__init__()
        st = _style()
        self.role = role
        self.px = px
        self.dash = None if dash is None else (float(dash[0]), float(dash[1]))
        polys = [[_v3(q) for q in poly] for poly in polylines]
        self._polys: list[list[np.ndarray]] = []
        self._p0 = np.zeros(3)
        if self.dash is not None:
            self._polys = [poly for poly in polys if len(poly) > 1]
            if self._polys:
                self._p0 = self._polys[0][0].copy()
        else:
            pts = _segments_to_points(polys)
            if len(pts):
                self.set_points(pts)
        self.set_fill(opacity=0)
        self.set_stroke(st.STONE if color is None else color, width=0, opacity=opacity)
        self.joint_type = m.LineJointType.MITER
        self.restroke(shot)

    def restroke(self, shot: Shot | None = None) -> Lines:
        """Set the stroke width for a shot (None: the current shot); a dashed path lays its
        dashes out again for that shot."""
        st = _style()
        shot = shot or st.shot()
        px = self.px if self.px is not None else role_px(self.role, shot.level)
        self.set_stroke(width=shot.sw(px) if px > 0 else 0.0)
        if self.dash is not None and self._polys:
            off = (np.asarray(self.points[0], float) - self._p0) if self.has_points() else 0.0
            dashes = _dash_polylines([[q + off for q in poly] for poly in self._polys],
                                     shot.u(self.dash[0]), shot.u(self.dash[1]))
            self.set_points(_segments_to_points(dashes))
        return self


def _segments_to_points(polylines: Iterable[Sequence[Any]]) -> np.ndarray:
    """Cubic control points for straight polylines (four per segment)."""
    out = []
    thirds = np.array([0.0, 1 / 3, 2 / 3, 1.0])[:, None]
    for poly in polylines:
        pts = [_v3(q) for q in poly]
        for a, b in zip(pts[:-1], pts[1:]):
            out.append(a + thirds * (b - a))
    return np.concatenate(out) if out else np.zeros((0, 3))


class Sketch(m.VGroup):
    """A group of styled parts: `restroke` restrokes every member that can be restroked."""

    def restroke(self, shot: Shot | None = None) -> Sketch:
        """Set every part's stroke widths for a shot (None: the current shot)."""
        st = _style()
        shot = shot or st.shot()
        for mob in self.submobjects:
            if hasattr(mob, "restroke"):
                mob.restroke(shot)
            elif isinstance(mob, m.Group) and not isinstance(mob, m.VMobject):
                Sketch.restroke(mob, shot)  # a plain group of styled parts
        return self


def _sight_of(paths: Iterable[m.VMobject], luminance: float | None = None) -> Sightable:
    from flatland import sight

    lum = sight.INANIMATE if luminance is None else luminance
    return sight.Sightable.concat(
        sight.Sightable.of_lines(sight.chords(p), lum) for p in paths
        if p.has_points() and float(p.stroke_width) > 0)


def _sight_of_colored(paths: Iterable[m.VMobject], luminance: float | None = None) -> Sightable:
    """As `_sight_of`, but each stroke leaf of each path's family in its own stroke color: a
    painted house's sides (`chroma.paint_building` adds them as children of the roof and the
    walls, whose own strokes it hides) are seen in their colors, and in `STONE` after the
    drain (s08 LR5). An unpainted roof or wall is seen as before, in its `STONE`."""
    from flatland import sight

    lum = sight.INANIMATE if luminance is None else luminance
    items = []
    for p in paths:
        for leaf in p.family_members_with_points():
            if float(leaf.stroke_width) <= 0:
                continue
            painted_parent = leaf is p and any(x.has_points() for x in p.get_family()[1:])
            if (leaf is not p or painted_parent) and not sight._visible_stroke(leaf):
                continue  # a hidden stroke: a painted path's own, or a side faded out
            items.append(sight.Sightable.of_lines(sight.chords(leaf), lum,
                                                  sight._stroke_rgb(leaf)))
    return sight.Sightable.concat(items)


# ── the ground ──────────────────────────────────────────────────────────────────────────


def _lift_pixels(lift: float, seed: int, peak: np.ndarray | None = None) -> np.ndarray:
    """The ground's 960 × 540 pixels (bible § 1.5): GROUND plus a Gaussian lift, dithered.

    Args:
        lift: Δ, in 0 to 255 levels at the center (8 normally, 3 in § 21 and § 22).
        seed: The dither's seed.
        peak: The lift's color at full strength as a 0 to 255 offset from GROUND; None is
            Δ · (1.00, 0.92, 0.78).
    """
    st = _style()
    w, h = 960, 540
    ground = np.array(m.ManimColor(st.GROUND).to_rgb()) * 255.0
    x = (np.arange(w) + 0.5) / w - 0.5
    y = ((np.arange(h) + 0.5) / h - 0.5) * (h / w)
    r2 = x[None, :] ** 2 + y[:, None] ** 2
    g = np.exp(-r2 / (2 * 0.42**2))
    off = lift * np.array([1.00, 0.92, 0.78]) if peak is None else np.asarray(peak, float)
    img = ground[None, None, :] + g[:, :, None] * off[None, None, :]
    rng = np.random.default_rng(seed)
    img = img + rng.uniform(-0.5, 0.5, size=(h, w, 1))
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


class Ground(m.Group):
    """The plane's ground with its faint radial lift (bible § 1.5), for the screen layer.

    One 960 × 540 image the size of the frame, laid out on the 8-unit screen frame (14.222
    × 8 units, centered on the origin) at z = −100. With `lift=0` (Lineland, Pointland) it
    draws nothing, so the scene's background shows.

    Args:
        lift: Δ, the lift at the center in levels of 255 (8; 3 in § 21 and § 22).
        seed: The dither's seed (1884).

    Attributes:
        flat: The flat color `fade_to` has set (None while the lift shows).
    """

    _unseen = True

    def __init__(self, *, lift: float = 8.0, seed: int = 1884) -> None:
        super().__init__()
        st = _style()
        self.lift = float(lift)
        self.seed = int(seed)
        self._width = 8.0 * 16 / 9
        self.base: m.ImageMobject | None = None
        self.overlays: list[m.ImageMobject] = []
        self.flats: list[m.ImageMobject] = []
        self.flat: m.ManimColor | None = None
        if self.lift > 0:
            self.base = self._image(_lift_pixels(self.lift, self.seed))
            self.add(self.base)
        self.set_z_index(st.Z.GROUND)

    def _image(self, pixels: np.ndarray) -> m.ImageMobject:
        st = _style()
        img = m.ImageMobject(pixels, scale_to_resolution=1080)
        if self.submobjects:  # match the ground as it is now (the screen layer may have scaled it)
            ref = self.submobjects[0]
            img.scale(float(ref.width) / float(img.width))
            img.move_to(ref.get_center())
        else:
            img.scale(self._width / float(img.width))
        img.set_z_index(st.Z.GROUND)
        return img

    def fit(self, width: float) -> Ground:
        """Size the ground to span a frame `width` units wide (16:9), about its center."""
        k = float(width) / self._width
        if self.submobjects:
            self.scale(k)
        self._width = float(width)
        return self

    def _peak(self, color: m.ManimColor, amount: float) -> np.ndarray:
        st = _style()
        ground = np.array(m.ManimColor(st.GROUND).to_rgb()) * 255.0
        target = np.array(m.ManimColor(color).to_rgb()) * 255.0
        normal = self.lift * np.array([1.00, 0.92, 0.78])
        lit = 0.08 * (target - ground)
        a = float(np.clip(amount, 0.0, 1.0))
        return normal * (1 - a) + lit * a

    def _drop_spent(self, images: list[m.ImageMobject]) -> None:
        for old in list(images):  # overlays a fade has emptied
            if float(old.get_fill_opacity()) == 0.0:
                self.remove(old)
                images.remove(old)

    def tint(self, color: m.ManimColor, amount: float = 1.0, *,
             run_time: float = 1.0) -> m.Animation:
        """Shift the lift's color toward `color` (a pure tween of an overlay's opacity).

        `tint(PEARL)` is the unseen Sphere's cue (§ 15 to § 17); `tint(EDGE, 0.5)` the light
        "from the world of Three Dimensions" around the Square (§ 2). At `amount` 1 the
        lift's center becomes GROUND + 8 % of the way to `color`.
        """
        self._drop_spent(self.overlays)
        img = self._image(_lift_pixels(self.lift, self.seed, self._peak(color, amount)))
        img.set_opacity(0.0)
        self.add(img)
        if self.flats:  # under any flat color of `fade_to`, which stays on top
            self.remove(*self.flats)
            self.add(*self.flats)
        self.overlays.append(img)
        return img.animate(run_time=run_time).set_opacity(1.0)

    def untint(self, *, run_time: float = 1.0) -> m.Animation:
        """Return the lift to its own color."""
        if not self.overlays:
            return m.Wait(run_time)
        return m.AnimationGroup(*(o.animate(run_time=run_time).set_opacity(0.0)
                                  for o in self.overlays))

    def fade_to(self, color: m.ManimColor | None = None, *,
                run_time: float = 2.0) -> m.Animation:
        """Cross-fade the lift to a flat color (script/s20.md LR1): a pure tween of a flat
        overlay's opacity, over the lift and any tint; the screen layer and its z-order stay as
        they are. `run_time=0` applies it at once (S20B starts in the Vacuum this way).

        Args:
            color: The flat color; None is `POINT_VOID`, Pointland's black.
            run_time: Seconds.
        """
        st = _style()
        c = m.ManimColor(st.POINT_VOID if color is None else color)
        rgb = np.round(np.array(c.to_rgb()) * 255.0).astype(np.uint8)
        self._drop_spent(self.flats)
        img = self._image(np.tile(rgb, (9, 16, 1)))
        self.add(img)
        self.flats.append(img)
        self.flat = c
        if run_time <= 0:
            img.set_opacity(1.0)
            return m.Wait(0)
        img.set_opacity(0.0)
        return img.animate(run_time=run_time).set_opacity(1.0)

    def restore(self, *, run_time: float = 1.0) -> m.Animation:
        """Cross-fade back from `fade_to`'s flat color to the lift (and its tint, if any)."""
        self.flat = None
        if not self.flats:
            return m.Wait(max(run_time, 0.0))
        if run_time <= 0:
            for f in self.flats:
                f.set_opacity(0.0)
            return m.Wait(0)
        return m.AnimationGroup(*(f.animate(run_time=run_time).set_opacity(0.0)
                                  for f in self.flats))


# ── doors ───────────────────────────────────────────────────────────────────────────────


class _Doors:
    """Doors that shut, open, lock, and unlock (bible § 3.1: "A shut door is a 1.5 px line across
    the gap"; a locked door adds a lock dot inside its jamb, as the cupboard's, bible § 3.2).

    The owner provides the hooks `_door_names`, `_door_ends`, `_door_outward`, and
    `_door_group`. Each call returns its animation and records the door's state at once, so
    calls written one after another for one play (a `Succession`) build on each other.
    `run_time=0` applies the change at once and returns an instant animation, so a set can be
    built with doors shut or locked.
    """

    _door_default: ClassVar[str | int] = 0
    LOCK_OFFSET: ClassVar[tuple[float, float]] = (0.05, 0.035)
    """How far the lock dot sits from the door's second end: along the door, and inward."""
    LOCK_RADIUS: ClassVar[float] = 0.022

    # hooks
    def _door_names(self) -> list[str]:  # pragma: no cover
        raise NotImplementedError

    def _door_ends(self, name: str) -> tuple[np.ndarray, np.ndarray]:  # pragma: no cover
        raise NotImplementedError

    def _door_outward(self, name: str) -> np.ndarray:  # pragma: no cover
        raise NotImplementedError

    def _door_group(self) -> Sketch:  # pragma: no cover
        raise NotImplementedError

    def _door_aliases(self) -> dict[str, str]:
        return {}

    def _door_init(self) -> None:
        self._shut_lines: dict[str, Lines] = {}
        self._locks: dict[str, m.Dot] = {}
        self._door_state: dict[str, list[bool]] = {}

    def _resolve(self, which: str | int | None = None) -> str:
        names = self._door_names()
        if which is None:
            which = self._door_default
        if isinstance(which, (int, np.integer)) and not isinstance(which, bool):
            i = int(which)
            if -len(names) <= i < len(names):
                return names[i]
            raise KeyError(f"no door {which!r}: {len(names)} doors ({', '.join(names)})")
        key = str(which)
        if key in names:
            return key
        aliases = self._door_aliases()
        for k in (_norm(key), _side_key(key)):
            if k is not None and k in aliases:
                return aliases[k]
        raise KeyError(f"no door {which!r}; doors: {', '.join(names) or 'none'}")

    def _state_of(self, name: str) -> list[bool]:
        return self._door_state.setdefault(name, [False, False])

    def doorway(self, which: str | int | None = None) -> tuple[np.ndarray, np.ndarray]:
        """The two ends of a door's gap."""
        return self._door_ends(self._resolve(which))

    def door(self, which: str | int | None = None) -> np.ndarray:
        """The middle of a door's gap."""
        a, b = self.doorway(which)
        return (a + b) / 2

    def outside(self, which: str | int | None = None, *, distance: float = 0.8) -> np.ndarray:
        """A point `distance` units outside a door, on the line through its middle."""
        name = self._resolve(which)
        return self.door(name) + distance * self._door_outward(name)

    def inside(self, which: str | int | None = None, *, distance: float = 0.8) -> np.ndarray:
        """A point `distance` units inside a door (in its room), on the line through its
        middle."""
        name = self._resolve(which)
        return self.door(name) - distance * self._door_outward(name)

    def _z(self) -> int:
        st = _style()
        return int(getattr(self, "z_index", st.Z.INANIMATE))

    def _shut_line(self, which: str) -> Lines:
        line = self._shut_lines.get(which)
        if line is None:
            a, b = self._door_ends(which)
            line = Lines([[a, b]], role="partition", opacity=0.0)
            line.set_z_index(self._z())
            self._door_group().add(line)
            self._shut_lines[which] = line
        return line

    def _lock_dot(self, which: str) -> m.Dot:
        dot = self._locks.get(which)
        if dot is None:
            st = _style()
            a, b = self._door_ends(which)
            along = (a - b) / max(float(np.linalg.norm(a - b)), 1e-9)
            at = b + self.LOCK_OFFSET[0] * along - self.LOCK_OFFSET[1] * self._door_outward(which)
            dot = m.Dot(at, radius=self.LOCK_RADIUS, color=st.STONE)
            dot.set_fill(opacity=0.0)
            dot.set_z_index(self._z())
            self._door_group().add(dot)
            self._locks[which] = dot
        return dot

    def _every(self, method: Callable[..., m.Animation], run_time: float) -> m.Animation:
        anims = [method(name, run_time=run_time) for name in self._door_names()]
        return m.AnimationGroup(*anims) if anims else m.Wait(max(run_time, 0.0))

    def shut(self, which: str | int | None = None, *, run_time: float = 0.3) -> m.Animation:
        """Shut a door: a 1.5 px line fades in across its gap. `which="all"` shuts every door.

        Args:
            which: The door's name (or index); None for the default door.
            run_time: Seconds; 0 shuts it at once.
        """
        if which == "all":
            return self._every(self.shut, run_time)
        name = self._resolve(which)
        line = self._shut_line(name)
        self._state_of(name)[0] = True
        if run_time <= 0:
            line.set_stroke(opacity=1.0)
            return m.Wait(0)
        return line.animate(run_time=run_time).set_stroke(opacity=1.0)

    def open(self, which: str | int | None = None, *, run_time: float = 0.3) -> m.Animation:
        """Open a door: the line across its gap fades out (and its lock dot, if locked).
        `which="all"` opens every door."""
        if which == "all":
            return self._every(self.open, run_time)
        name = self._resolve(which)
        state = self._state_of(name)
        line = self._shut_line(name)
        dot = self._locks.get(name) if state[1] else None
        state[0] = state[1] = False
        if run_time <= 0:
            line.set_stroke(opacity=0.0)
            if dot is not None:
                dot.set_fill(opacity=0.0)
            return m.Wait(0)
        anims = [line.animate(run_time=run_time).set_stroke(opacity=0.0)]
        if dot is not None:
            anims.append(dot.animate(run_time=run_time).set_fill(opacity=0.0))
        return anims[0] if len(anims) == 1 else m.AnimationGroup(*anims)

    def lock(self, which: str | int | None = None, *, run_time: float = 0.3) -> m.Animation:
        """Shut a door if it is open, then set a lock dot inside its jamb (script/s21.md LR3).

        Args:
            which: The door's name (or index); None for the default door.
            run_time: Seconds for the shutting; the dot takes 0.2 s more. 0 locks at once.
        """
        name = self._resolve(which)
        state = self._state_of(name)
        line, dot = self._shut_line(name), self._lock_dot(name)
        parts: list[m.Animation] = []
        if run_time <= 0:
            line.set_stroke(opacity=1.0)
            dot.set_fill(opacity=1.0)
            state[0] = state[1] = True
            return m.Wait(0)
        if not state[0]:
            parts.append(line.animate(run_time=run_time).set_stroke(opacity=1.0))
        if not state[1]:
            parts.append(dot.animate(run_time=0.2).set_fill(opacity=1.0))
        state[0] = state[1] = True
        if not parts:
            return m.Wait(run_time)
        return parts[0] if len(parts) == 1 else m.Succession(*parts)

    def unlock(self, which: str | int | None = None, *, run_time: float = 0.3) -> m.Animation:
        """Take the lock dot away (the door stays shut until `open`)."""
        name = self._resolve(which)
        state = self._state_of(name)
        dot = self._lock_dot(name)
        state[1] = False
        if run_time <= 0:
            dot.set_fill(opacity=0.0)
            return m.Wait(0)
        return dot.animate(run_time=run_time).set_fill(opacity=0.0)

    def is_shut(self, which: str | int | None = None) -> bool:
        """Whether a door's line is showing (as drawn now)."""
        line = self._shut_lines.get(self._resolve(which))
        return line is not None and float(line.stroke_opacity) > 0.5

    def is_locked(self, which: str | int | None = None) -> bool:
        """Whether a door's lock dot is showing (as drawn now)."""
        dot = self._locks.get(self._resolve(which))
        return dot is not None and float(dot.get_fill_opacity()) > 0.5


# ── houses ──────────────────────────────────────────────────────────────────────────────

_PENTAGON = np.pi / 2 + np.arange(5) * 2 * np.pi / 5  # N, W, SW, SE, E


def _pentagon(R: float) -> np.ndarray:
    return np.column_stack([R * np.cos(_PENTAGON), R * np.sin(_PENTAGON), np.zeros(5)])


def _house_vertices(n: int, R: float) -> np.ndarray:
    """A house's corners: N, W, SW, SE, E (pentagon); NW, SW, SE, NE (square on a side);
    N, SW, SE (triangle, vertex North)."""
    if n == 5:
        return _pentagon(R)
    if n == 4:
        a = R / np.sqrt(2.0)
        return np.array([_p(-a, a), _p(-a, -a), _p(a, -a), _p(a, a)])
    return np.array([_p(0, R), R * _unit(np.deg2rad(210)), R * _unit(np.deg2rad(330))])


def _gap(a: np.ndarray, b: np.ndarray, t: float, width: float) -> tuple[np.ndarray, np.ndarray]:
    """A door's two ends on the wall a–b, centered at fraction t, at most 0.85 of the wall (so
    a building drawn small keeps a stub of wall and a jamb at each side of its door)."""
    L = float(np.linalg.norm(b - a))
    w = min(float(width), 0.85 * L)
    return a + (t - w / 2 / L) * (b - a), a + (t + w / 2 / L) * (b - a)


def _house_outline(n: int, R: float, men_w: float, women_w: float) -> tuple[list, list, dict, dict]:
    """A house's roof and wall polylines (local), its doors and the walls they are in."""
    v = _house_vertices(n, R)
    if n == 5:
        N, W, SW, SE, E = v
        men, wom = _gap(W, SW, 0.5, men_w), _gap(E, SE, 1 / 3, women_w)
        roof = [[W, N, E]]
        walls = [[W, men[0]], [men[1], SW, SE, wom[1]], [wom[0], E]]
        return roof, walls, {"men": men, "women": wom}, {"men": (W, SW), "women": (E, SE)}
    if n == 4:
        NW, SW, SE, NE = v
        men, wom = _gap(NW, SW, 0.5, men_w), _gap(NE, SE, 1 / 3, women_w)
        roof = [[NW, NE]]
        walls = [[NW, men[0]], [men[1], SW, SE, wom[1]], [wom[0], NE]]
        return roof, walls, {"men": men, "women": wom}, {"men": (NW, SW), "women": (NE, SE)}
    N, SW, SE = v
    men, wom = _gap(N, SW, 0.5, men_w), _gap(N, SE, 1 / 3, women_w)
    roof = [[men[0], N, wom[0]], [men[1], SW], [wom[1], SE]]
    walls = [[SW, SE]]
    return roof, walls, {"men": men, "women": wom}, {"men": (N, SW), "women": (N, SE)}


def _jamb(a: np.ndarray, b: np.ndarray, at: np.ndarray, length: float = 0.12) -> list:
    """A door jamb: a tick `length` long across the wall a–b, centered on it at `at`."""
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0], 0.0])
    return [at - n * length / 2, at + n * length / 2]


def _outward(a: np.ndarray, b: np.ndarray, center: np.ndarray) -> np.ndarray:
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0], 0.0])
    return n if np.dot(n, (a + b) / 2 - center) > 0 else -n


class House(_Doors, Sketch):
    """The standard house of § 2 (bible § 3.1): a regular pentagon, one vertex due North,
    never turned. The roof is the two northern sides, drawn heavier; the Men's door is a gap
    of 1.40 u in the middle of the West wall, the Women's a gap of 0.40 u a third of the way
    down the East wall from E; each gap has jambs. No windows, no fill.

    `sides=4` is the antiquarian's square house standing on a side (§ 2; the roof its North
    side, the doors in its West and East walls), `sides=3` a triangle, vertex North (forbidden
    since the eleventh century; the doors in its two sloping sides, which are its roof), and
    `dashed=True` a hypothetical house (bible § 1.4): every line `STONE` dashed 6 px on, 6 off
    at 1.5 px, no jambs, not seen by the strip (script/s02.md LR1).

    Family: [0] roof, [1] walls, [2] jambs, [3] shut doors (lines and lock dots added as
    doors are shut or locked), and [4] the label if there is one.

    Args:
        center: The polygon's center.
        R: Its circumradius: 3.0 a cottage, 3.5 an ordinary house, 6.0 a gentleman's, 6.5 to
            8 a noble's.
        sides: 5 (the pentagon), 4, or 3.
        dashed: Draw it hypothetical.
        side: The side's length instead of `R` (the antiquarian's square house: 4 u).
        men_door: The Men's door's width (at most 0.85 of its wall).
        women_door: The Women's door's width.
        label: A name set in small caps at the center ("" for none).
    """

    sight_static = True
    _door_default = "men"

    def __init__(self, center: np.ndarray, *, R: float = 3.5, sides: int = 5,
                 dashed: bool = False, side: float | None = None, men_door: float = 1.4,
                 women_door: float = 0.4, label: str = "") -> None:
        super().__init__()
        st = _style()
        n = int(sides)
        if n not in (3, 4, 5):
            raise ValueError(f"a house has 5, 4 or 3 sides, not {sides}")
        if side is not None:
            R = float(side) / (2 * np.sin(np.pi / n))
        self.R = float(R)
        self.sides = n
        self.dashed = bool(dashed)
        self._center0 = _v3(center)
        roof_l, walls_l, doors, walls_of = _house_outline(n, self.R, men_door, women_door)
        self._local_doors: dict[str, tuple[np.ndarray, np.ndarray]] = dict(doors)
        self._local_walls: dict[str, tuple[np.ndarray, np.ndarray]] = dict(walls_of)
        c = self._center0
        dash = (6.0, 6.0) if self.dashed else None
        px = 1.5 if self.dashed else None
        roof = Lines([[q + c for q in poly] for poly in roof_l], role="roof", px=px, dash=dash)
        walls = Lines([[q + c for q in poly] for poly in walls_l], role="wall", px=px, dash=dash)
        jambs = Lines([] if self.dashed else self._jamb_lines(), role="partition")
        self.add(roof, walls, jambs, Sketch())
        self._roof_p0 = np.asarray(roof.points[0], float).copy()
        self._door_init()
        if label:
            text = st.text(label, 32, smallcaps=True, color=st.STONE)
            text.move_to(c)
            self.add(text)
        if self.dashed:
            self._unseen = True
        self.set_z_index(st.Z.INANIMATE)

    # geometry, kept right if the house is moved (it is never turned or scaled)
    @property
    def center_point(self) -> np.ndarray:
        """The polygon's center, wherever the house has been moved."""
        return self._center0 + (np.asarray(self[0].points[0], float) - self._roof_p0)

    @property
    def center(self) -> np.ndarray:  # script/s02.md s02.024: world.House(h.center, R=3.5)
        """The polygon's center (as `center_point`). A property, as `Hall.center` is: it
        shadows `Mobject.center()`, the method that moves a mobject to the origin (use
        `move_to(m.ORIGIN)` for that)."""
        return self.center_point

    def _jamb_lines(self) -> list:
        """The jambs of the outer doors."""
        out = []
        c = self._center0
        for name, (wa, wb) in self._local_walls.items():
            a, b = self._local_doors[name]
            out += [_jamb(wa + c, wb + c, a + c), _jamb(wa + c, wb + c, b + c)]
        return out

    def vertices(self) -> np.ndarray:
        """The polygon's corners (the pentagon's N, W, SW, SE, E), shape (k, 3)."""
        return _house_vertices(self.sides, self.R) + self.center_point

    # the door hooks
    def _door_names(self) -> list[str]:
        return list(self._local_doors)

    def _door_ends(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        a, b = self._local_doors[name]
        c = self.center_point
        return a + c, b + c

    def _door_outward(self, name: str) -> np.ndarray:
        return self._normal(name)

    def _door_group(self) -> Sketch:
        return self[3]

    def _door_aliases(self) -> dict[str, str]:
        # the anchors' names for the outer doors (`room("men_door")` is the Men's door's middle)
        return {"mendoor": "men", "womendoor": "women"}

    def _normal(self, which: str) -> np.ndarray:
        a, b = self._local_doors[which]
        return _outward(a, b, np.zeros(3))

    def seen(self) -> Sightable:
        """What a Flatlander sees of the house: roof, walls, and shut doors, at luminance
        0.45 in `STONE` (bible § 4.2). The doors' gaps are open to sight; a hypothetical
        house is not seen. A painted house's sides are seen in their colors
        (`chroma.paint_building`)."""
        from flatland import sight

        if self.dashed:
            return sight.Sightable.empty()
        doors = [ln for ln in self._shut_lines.values() if float(ln.stroke_opacity) > 0.5]
        return sight.Sightable.concat([_sight_of_colored([self[0], self[1]]), _sight_of(doors)])


# The Women's passage of bible § 3.2 and the strip rooms' mouths, in house units (R 6.0).
_PASSAGE_N = ((5.07, -0.09), (3.84, 0.31))
_PASSAGE_S = ((4.88, -0.70), (3.64, -0.29))
_WIFE_MOUTH = ((4.69, 0.18), (5.12, 0.04))         # inner end (the partition's) first
_DAUGHTER_MOUTH = ((4.41, -0.69), (4.72, -0.79))


def _open_passage(wall: tuple, mouth: tuple) -> tuple[list, tuple[float, float]]:
    """Ruling 9: a passage wall with a gap where a strip room's mouth meets it, the mouth's
    width (its projection on the wall, clipped to the wall). Returns the wall's pieces and the
    foot on the wall of the mouth's inner end, where that room's partition is carried to."""
    a, b = np.asarray(wall[0], float), np.asarray(wall[1], float)
    L = float(np.linalg.norm(b - a))
    d = (b - a) / L
    s = sorted(float(np.dot(np.asarray(q, float) - a, d)) for q in mouth)
    s0, s1 = max(0.0, s[0]), min(L, s[1])
    pieces = []
    if s0 > 1e-6:
        pieces.append([tuple(a), tuple(np.round(a + s0 * d, 3))])
    if s1 < L - 1e-6:
        pieces.append([tuple(np.round(a + s1 * d, 3)), tuple(b)])
    inner = np.asarray(mouth[0], float)
    foot = a + float(np.dot(inner - a, d)) * d
    return pieces, (round(float(foot[0]), 3), round(float(foot[1]), 3))


def _plan_tables() -> tuple[list, tuple, tuple]:
    north, wife_foot = _open_passage(_PASSAGE_N, _WIFE_MOUTH)
    south, daughter_foot = _open_passage(_PASSAGE_S, _DAUGHTER_MOUTH)
    return north + south, wife_foot, daughter_foot


_PASSAGE_WALLS, _WIFE_FOOT, _DAUGHTER_FOOT = _plan_tables()


class PlanHouse(House):
    """A house with rooms (bible § 3.2's partitions, doors, and anchors), its plan drawn at
    `R` from tables in house units for `R_REF`. `PlanHouse` itself is the Square's plan
    without the cupboard, at any size (the neighbor Hexagon's house of § 17, `family_house`);
    `SquareHouse` and `NobleHouse` are its two plans as the film uses them.

    Family: [0] roof, [1] walls, [2] jambs, [3] shut doors, [4] partitions.

    Args:
        center: The house's center.
        R: Its circumradius; None is `R_REF`. The plan scales with it; the outer doors keep
            their widths (bible § 3.1).
        men_door: The Men's door's width.
        women_door: The Women's door's width.
    """

    R_REF: ClassVar[float] = 6.0
    """The circumradius the tables are drawn for."""

    WALLS: ClassVar[dict[str, list[list[tuple[float, float]]]]] = {
        "spine": [[(0.00, 6.00), (0.00, 2.00)]],
        "sons_inner": [[(0.00, 3.90), (-0.32, 3.67)], [(-0.97, 3.20), (-1.61, 2.73)],
                       [(-2.26, 2.26), (-2.90, 1.79)], [(-3.54, 1.32), (-4.19, 0.86)],
                       [(-4.83, 0.39), (-5.15, 0.15)]],
        "sons_cross": [[(-1.29, 2.96), (-2.29, 4.34)], [(-2.58, 2.03), (-3.58, 3.40)],
                       [(-3.87, 1.09), (-4.86, 2.47)]],
        "study_south": [[(0.00, 2.00), (0.75, 2.00)], [(1.65, 2.00), (3.20, 2.00)],
                        [(4.05, 2.00), (5.51, 2.00)]],
        "study_bedroom": [[(2.30, 2.00), (2.30, 2.55)], [(2.30, 3.35), (2.30, 4.33)]],
        "wife": [[(5.62, 1.59), (5.19, 1.72), (4.69, 0.18), _WIFE_FOOT],
                 [(5.12, 0.04), (5.00, 0.08)]],
        "passage": _PASSAGE_WALLS,
        "daughter": [[(4.72, -0.79), (4.83, -0.83)],
                     [_DAUGHTER_FOOT, (4.41, -0.69), (3.93, -2.17), (4.35, -2.30)]],
        "kitchen": [[(3.93, -2.17), (2.74, -1.78), (2.57, -2.30)],
                    [(2.35, -2.96), (2.26, -3.26), (3.88, -3.78)]],
        "cellar": [[(1.40, -3.70), (1.95, -3.70)], [(2.75, -3.70), (3.90, -3.70)],
                   [(1.40, -3.70), (1.40, -4.85)]],
        "grandsons": [[(-4.05, -3.25), (-3.55, -3.25)], [(-2.75, -3.25), (-1.95, -3.25)],
                      [(-1.15, -3.25), (-0.55, -3.25), (-0.55, -4.85)],
                      [(-2.30, -3.25), (-2.30, -4.85)]],
    }
    """The partitions of bible § 3.2, in house units, with ruling 9's openings in the Women's
    passage: its north wall stops at (4.65, 0.05), where the Wife's partition now ends, and its
    south wall has a gap from (4.76, −0.66) to (4.45, −0.56), where the Daughter's partition
    now ends (each partition carried 0.14 u from its mouth to the passage wall)."""

    DOORS: ClassVar[dict[str, tuple[tuple[float, float], tuple[float, float]]]] = {
        "son_1": ((-0.32, 3.67), (-0.97, 3.20)),
        "son_2": ((-1.61, 2.73), (-2.26, 2.26)),
        "son_3": ((-2.90, 1.79), (-3.54, 1.32)),
        "son_4": ((-4.19, 0.86), (-4.83, 0.39)),
        "study": ((0.75, 2.00), (1.65, 2.00)),
        "bedroom": ((3.20, 2.00), (4.05, 2.00)),
        "study_bedroom": ((2.30, 2.55), (2.30, 3.35)),
        "wife": ((4.69, 0.18), (5.12, 0.04)),
        "daughter": ((4.72, -0.79), (4.41, -0.69)),
        "kitchen": ((2.57, -2.30), (2.35, -2.96)),
        "cellar_trap": ((1.95, -3.70), (2.75, -3.70)),
        "grandson_1": ((-3.55, -3.25), (-2.75, -3.25)),
        "grandson_2": ((-1.95, -3.25), (-1.15, -3.25)),
    }
    """The interior doors of bible § 3.2 (the gaps' ends, in house units)."""

    _JAMBED: ClassVar[tuple[str, ...]] = (
        "son_1", "son_2", "son_3", "son_4", "study", "bedroom", "study_bedroom", "kitchen",
        "cellar_trap", "grandson_1", "grandson_2")
    _DOOR_ROOM: ClassVar[dict[str, str]] = {
        "son_1": "son_1", "son_2": "son_2", "son_3": "son_3", "son_4": "son_4",
        "study": "study", "bedroom": "bedroom", "study_bedroom": "study",
        "wife": "wife_apartment", "daughter": "daughter_room", "kitchen": "kitchen",
        "cellar_trap": "cellar", "grandson_1": "grandson_1", "grandson_2": "grandson_2"}
    """The room each interior door belongs to: its inside, where a lock dot goes."""

    ROOMS: ClassVar[dict[str, np.ndarray]] = {
        "hall": _p(-0.60, -0.40),
        "study": _p(1.05, 3.25),
        "bedroom": _p(3.35, 2.75),
        "cupboard": _p(0.32, 4.35),
        "son_1": _p(-1.14, 4.12),
        "son_2": _p(-2.43, 3.18),
        "son_3": _p(-3.72, 2.25),
        "son_4": _p(-5.01, 1.31),
        "wife_apartment": _p(5.15, 0.88),
        "women_passage": _p(4.31, -0.17),
        "daughter_room": _p(4.38, -1.50),
        "kitchen": _p(3.26, -2.62),
        "scullery": _p(2.68, -3.10),
        "cellar": _p(2.45, -4.30),
        "grandson_1": _p(-3.25, -4.05),
        "grandson_2": _p(-1.42, -4.05),
        "men_door": _p(-4.62, -1.50),
        "women_door": _p(4.98, -0.38),
    }
    """Where people stand (bible § 3.2), in house units."""

    LABELS: ClassVar[dict[str, tuple[str, tuple[float, float] | None, float]]] = {
        # name: (text, place in house units or None for 0.75 u below the anchor, angle in
        # degrees). Size 32 small caps is the floor (bible § 7.2), so narrow rooms are named
        # outside the walls, as the book's figure names them ("outside the wall ... are
        # written", p. 87); the Sons and the Grandsons get one label each, as printed; the
        # bedroom (2.3 u wide under the roof) is named above the roof.
        "hall": ("The Hall", None, 0.0),
        "study": ("Study", (1.15, 2.52), 0.0),
        "bedroom": ("Bedroom", (4.45, 4.75), 0.0),
        "cupboard": ("Cabinet", (1.55, 4.55), 0.0),
        "son_1": ("Son", None, 0.0),
        "son_2": ("Son", None, 0.0),
        "son_3": ("Son", None, 0.0),
        "son_4": ("Son", None, 0.0),
        "sons": ("Sons", (-4.00, 4.25), 0.0),
        "grandson_1": ("Grandson", None, 0.0),
        "grandson_2": ("Grandson", None, 0.0),
        "grandsons": ("Grandsons", (-2.20, -2.78), 0.0),
        "wife_apartment": ("Wife\u2019s Apartment", (8.00, 1.00), 0.0),
        "women_passage": ("Passage", None, 0.0),
        "daughter_room": ("Daughter", (6.30, -1.55), 0.0),
        "kitchen": ("Kitchen", (5.65, -2.95), 0.0),
        "scullery": ("Scullery", None, 0.0),
        "cellar": ("Cellar", (2.55, -4.30), 0.0),
        "men_door": ("Men\u2019s Door", (-6.55, -1.50), 0.0),
        "women_door": ("Women\u2019s Door", (7.10, -0.30), 0.0),
    }
    """Each label (small caps, bible § 7.2): its text, its place and its angle."""

    DEFAULT_LABELS: ClassVar[tuple[str, ...]] = (
        "hall", "study", "bedroom", "sons", "grandsons", "wife_apartment", "daughter_room",
        "kitchen", "cellar", "men_door", "women_door")
    """The labels `labels()` sets when no rooms are named."""

    _APARTMENT: ClassVar[tuple[tuple[float, float], tuple[float, float]]] = (
        (5.405, 1.655), (4.905, 0.110))
    """The Wife's apartment's axis: its closed end's middle, then its mouth's (house units)."""

    def __init__(self, center: np.ndarray, *, R: float | None = None, men_door: float = 1.4,
                 women_door: float = 0.4) -> None:
        R = self.R_REF if R is None else float(R)
        super().__init__(center, R=R, men_door=men_door, women_door=women_door)
        st = _style()
        k = self.R / self.R_REF
        self.scale_factor = k
        c = self._center0
        self._local_doors.update({name: (_v3(a) * k, _v3(b) * k)
                                  for name, (a, b) in self.DOORS.items()})
        polys = [[_v3(q) * k + c for q in poly] for group in self.WALLS.values() for poly in group]
        partitions = Lines(polys, role="partition")
        jambs = self._jamb_lines()
        for name in self._JAMBED:
            a, b = self._local_doors[name]
            a, b = a + c, b + c
            jambs += [_jamb(a, b, a), _jamb(a, b, b)]
        self[2].become(Lines(jambs, role="partition"))
        self.add(partitions)
        self.set_z_index(st.Z.INANIMATE)

    def _door_aliases(self) -> dict[str, str]:
        """A room's name for its one door ("wife_apartment" is "wife", "daughter_room"
        "daughter", "cellar" "cellar_trap", a NobleHouse's "women_passage" "passage"), and
        the anchors' "men_door" and "women_door" for the outer doors."""
        rooms: dict[str, list[str]] = {}
        for door, room in self._DOOR_ROOM.items():
            rooms.setdefault(room, []).append(door)
        out = {_norm(room): doors[0] for room, doors in rooms.items() if len(doors) == 1}
        out.update(super()._door_aliases())
        return out

    def _normal(self, which: str) -> np.ndarray:
        a, b = self._local_doors[which]
        if which in ("men", "women"):
            return _outward(a, b, np.zeros(3))
        room = self.ROOMS[self._DOOR_ROOM[which]] * self.scale_factor
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0], 0.0])
        return n if np.dot(n, (a + b) / 2 - room) > 0 else -n

    def outside(self, which: str | int | None = None, *, distance: float = 0.8) -> np.ndarray:
        """A point `distance` units outside a door: for an interior door, on the side away
        from its room (the Hall's side, or the bedroom's for "study_bedroom")."""
        return super().outside(which, distance=distance)

    def room(self, name: str) -> np.ndarray:
        """The world point of an anchor (`ROOMS`)."""
        try:
            return self.ROOMS[name] * self.scale_factor + self.center_point
        except KeyError:
            raise KeyError(f"no room {name!r}; rooms: {', '.join(self.ROOMS)}") from None

    def apartment_heading(self) -> float:
        """The heading along the Wife's apartment toward its open end (about −108°): a Woman
        standing there facing out."""
        closed, mouth = (np.array(q, float) for q in self._APARTMENT)
        v = mouth - closed
        return float(np.arctan2(v[1], v[0]))

    def labels(self, *rooms: str) -> m.VGroup:
        """Room labels in small caps (bible § 7.2: size 32, `STONE`): 0.75 u below each
        anchor for the large rooms; outside the walls for the narrow ones, as the book writes
        them; "sons" and "grandsons" name each row of rooms once. With no names, the labels
        of `DEFAULT_LABELS`."""
        st = _style()
        names = rooms or self.DEFAULT_LABELS
        out = m.VGroup()
        c = self.center_point
        for name in names:
            try:
                text, place, angle = self.LABELS[name]
            except KeyError:
                raise KeyError(f"no label {name!r}; labels: {', '.join(self.LABELS)}") from None
            t = st.text(text, 32, smallcaps=True, color=st.STONE)
            if angle:
                t.rotate(np.deg2rad(angle), about_point=t.get_center())
            at = (self.room(name) + _p(0, -0.75) if place is None
                  else c + _p(*place) * self.scale_factor)
            t.move_to(at)
            out.add(t)
        out.set_z_index(st.Z.OVER)
        return out

    def seen(self) -> Sightable:
        """What a Flatlander sees of the house: roof, walls, partitions, and any shut doors,
        at luminance 0.45 in `STONE` (a painted roof or wall in its sides' colors); the
        doorways are open to sight."""
        from flatland import sight

        parts = [self[4]]
        parts += [ln for ln in self._shut_lines.values() if float(ln.stroke_opacity) > 0.5]
        return sight.Sightable.concat([_sight_of_colored([self[0], self[1]]), _sight_of(parts)])


class SquareHouse(PlanHouse):
    """The Square's "new house" (§ 15), on the book's own plan (p. 87; bible § 3.2): R 6.0,
    North up, its rooms where the figure puts them. Outer walls 2.0 px, roof 3.5 px,
    partitions 1.5 px; the doors are the gaps between partitions; every door of the § 3.2
    table shuts, opens, locks, and unlocks (`shut("son_1")`, `lock("study")`).

    Family: [0] roof, [1] walls, [2] jambs, [3] shut doors, [4] partitions, [5] cupboard.

    Args:
        center: The house's center; None puts it at the town's place "square_house",
            (−558, 38).
    """

    def __init__(self, center: np.ndarray | None = None) -> None:
        if center is None:
            center = TOWN.place("square_house")
        super().__init__(center, R=6.0, men_door=1.4, women_door=0.4)
        st = _style()
        c = self._center0
        self.cupboard = Cupboard(c + _p(0.48, 4.95))
        self.add(self.cupboard)
        self.set_z_index(st.Z.INANIMATE)

    def seen(self) -> Sightable:
        """What a Flatlander sees of the house: roof, walls, partitions, the cupboard, and any
        shut doors, at luminance 0.45 in `STONE` (a painted roof or wall in its sides'
        colors); the doorways are open to sight."""
        from flatland import sight

        parts = [self[4], self.cupboard.frame_lines, self.cupboard.door]
        parts += [ln for ln in self._shut_lines.values() if float(ln.stroke_opacity) > 0.5]
        return sight.Sightable.concat([_sight_of_colored([self[0], self[1]]), _sight_of(parts)])

    MOMENTS: ClassVar[tuple[str, ...]] = ("s15", "s16", "s18", "s20", "s21")
    """The moments `household` knows."""

    def household(self, moment: str = "s18") -> dict[str, Figure]:
        """The occupants at a moment of the story, placed in their rooms (bible § 3.2).

        - "s15": the lesson in the Hall (§ 15): the Square and his four Sons in a row,
          the younger Grandson facing them; the elder Grandson in his room, the Wife in the
          study, the Daughter in her room, the servants in the kitchen, the Page in the
          scullery.
        - "s16": the night of the visit (§ 15, § 16): the Square and his Wife in the study
          (the "sitting-room"), the Sons and Grandsons in their rooms, three servants at
          supper in the kitchen, the Page in the scullery, the Daughter in her room.
        - "s18": the p. 87 figure: the Sons asleep, the Grandsons in their rooms, the
          servants in the kitchen, the Daughter in her room, the Wife roving in the Hall,
          the Page at the study cabinet, two policemen outside to the south; the Square is
          away in Space.
        - "s20": the night of § 19's end and § 20: as "s18", with the Page back in the
          scullery corner; the Square and the Wife are left to the scene.
        - "s21": the morning of § 21 and § 22: the Sons and Grandsons in their rooms (the
          younger in `grandson_2`), the Daughter in hers, the Wife in her apartment, her front
          point toward its open end, the three servants in the kitchen, the Page in the
          scullery corner; no policemen; the Square is left to the scene.

        Returns:
            Figures by character id: "square" (s15, s16), "wife" (not s20), "daughter",
            "son_1" to "son_4", "grandson" (the younger), "grandson2", "scullion", "footman",
            "butler", "page", and in "s18" and "s20" "policeman_1" and "policeman_2".
        """
        from flatland import figures as fg

        if moment not in self.MOMENTS:
            raise ValueError(f"no household for {moment!r}: {', '.join(self.MOMENTS)}")
        deg = np.pi / 180
        H = self.center_point  # house units to world

        def at(fig: Figure, point: np.ndarray) -> Figure:
            return fig.move_to(point)

        out: dict[str, Figure] = {}
        toward_hall = -54 * deg  # the Sons' rooms open to the south-east
        if moment == "s15":
            row = [_p(-3.0, 0.5), _p(-1.75, 0.5), _p(-0.5, 0.5), _p(0.75, 0.5), _p(2.0, 0.5)]
            out["square"] = at(fg.character("square", heading=-90 * deg), H + row[0])
            for k in range(4):
                out[f"son_{k + 1}"] = at(fg.character(f"son_{k + 1}", heading=-90 * deg),
                                         H + row[k + 1])
            out["grandson"] = at(fg.character("grandson", heading=90 * deg), H + _p(-0.5, -1.6))
            out["grandson2"] = at(fg.character("grandson2", heading=90 * deg),
                                  self.room("grandson_1"))
            out["wife"] = at(fg.character("wife", heading=155 * deg), H + _p(1.65, 2.75))
        else:
            for k in range(4):
                out[f"son_{k + 1}"] = at(fg.character(f"son_{k + 1}", heading=toward_hall),
                                         self.room(f"son_{k + 1}"))
            out["grandson2"] = at(fg.character("grandson2", heading=90 * deg),
                                  self.room("grandson_1"))
            out["grandson"] = at(fg.character("grandson", heading=90 * deg),
                                 self.room("grandson_2"))
            if moment == "s16":
                out["square"] = at(fg.character("square", heading=-45 * deg), H + _p(0.8, 3.45))
                out["wife"] = at(fg.character("wife", heading=155 * deg), H + _p(1.65, 2.75))
            elif moment == "s18":
                out["wife"] = at(fg.character("wife", heading=10 * deg), self.room("hall"))
            elif moment == "s21":  # in her apartment, her front point toward its open end
                out["wife"] = at(fg.character("wife", heading=self.apartment_heading()),
                                 self.room("wife_apartment"))
        out["daughter"] = at(fg.character("daughter", heading=72 * deg), self.room("daughter_room"))
        # the servants one above another, points toward the Hall (p. 87), clear of the walls
        for name, y in (("scullion", -2.30), ("footman", -2.66), ("butler", -3.02)):
            out[name] = at(fg.make("servant", heading=162 * deg), H + _p(3.45, y))
        if moment == "s18":  # prying into the study cabinet, point to the upper left
            out["page"] = at(fg.make("page", heading=120 * deg), H + _p(0.62, 4.15))
        else:  # in the scullery, the kitchen's south-west corner, along its South wall
            out["page"] = at(fg.make("page", heading=162 * deg), H + _p(2.90, -3.30))
        if moment in ("s18", "s20"):
            out["policeman_1"] = at(fg.make("police_low", heading=-8 * deg), H + _p(-2.6, -5.6))
            out["policeman_2"] = at(fg.make("police_low", heading=188 * deg), H + _p(2.6, -5.6))
        return out


class NobleHouse(PlanHouse):
    """A Circle's house (§ 9, § 10; script/s09.md LR7): the standard pentagon (bible § 3.1),
    R 7.0, with a study in the north-west under the roof (its east wall the spine), the Hall,
    a nursery in the south-west, a kitchen in the south-east, and, off a Women's passage that
    runs due West from the Women's door, the Wife's apartment and the Daughter's room, strip
    rooms 0.45 u deep along the East wall, too narrow to turn in (bible § 2.3). The interior
    doors (1.2 u, the kitchen's 1.0 u) pass a Circle of R 0.52. At another R the plan scales.

    Family: [0] roof, [1] walls, [2] jambs, [3] shut doors, [4] partitions.

    Args:
        center: The house's center.
        R: Its circumradius.
    """

    R_REF: ClassVar[float] = 7.0
    WALLS: ClassVar[dict[str, list[list[tuple[float, float]]]]] = {
        "study": [[(-6.474, 1.60), (-2.60, 1.60)], [(-1.40, 1.60), (0.00, 1.60)]],
        "spine": [[(0.00, 1.60), (0.00, 7.00)]],
        "nursery": [[(0.00, -1.60), (-1.00, -1.60)],
                    [(-2.20, -1.60), (-4.20, -1.60), (-5.044, -2.80)]],
        "nursery_kitchen": [[(0.00, -1.60), (0.00, -5.663)]],
        "kitchen": [[(0.00, -2.60), (2.10, -2.60)], [(3.10, -2.60), (5.109, -2.60)]],
        "passage": [[(3.40, -0.10), (5.449, -0.10)], [(3.40, -0.80), (5.221, -0.80)]],
        "wife": [[(5.449, -0.10), (6.099, 1.90), (6.572, 1.90)]],
        "daughter": [[(5.221, -0.80), (4.636, -2.60)]],
    }
    """The partitions, in house units for R 7.0: the study's south wall at y 1.6 and the
    spine; the nursery's north wall at y −1.6, chamfered below the Men's door to the West wall,
    and its east wall x 0 (the kitchen's west wall); the kitchen's north wall at y −2.6 (which
    closes the Daughter's room); the passage from y −0.8 to −0.1, open at x 3.4 onto the Hall;
    the strip rooms' inner partitions 0.45 u inside the East wall."""

    DOORS: ClassVar[dict[str, tuple[tuple[float, float], tuple[float, float]]]] = {
        "study": ((-2.60, 1.60), (-1.40, 1.60)),
        "nursery": ((-2.20, -1.60), (-1.00, -1.60)),
        "kitchen": ((2.10, -2.60), (3.10, -2.60)),
        "passage": ((3.40, -0.10), (3.40, -0.80)),
        "wife": ((5.449, -0.10), (5.922, -0.10)),
        "daughter": ((5.221, -0.80), (5.694, -0.80)),
    }
    """The interior doors (the gaps' ends, in house units): "passage" is the passage's mouth
    on the Hall; "wife" and "daughter" the strip rooms' mouths on the passage."""

    _JAMBED: ClassVar[tuple[str, ...]] = ("study", "nursery", "kitchen")
    _DOOR_ROOM: ClassVar[dict[str, str]] = {
        "study": "study", "nursery": "nursery", "kitchen": "kitchen",
        "passage": "women_passage", "wife": "wife_apartment", "daughter": "daughter_room"}
    ROOMS: ClassVar[dict[str, np.ndarray]] = {
        "hall": _p(0.0, -0.5),
        "study": _p(-2.6, 3.0),
        "nursery": _p(-2.6, -3.6),
        "kitchen": _p(2.6, -3.6),
        "women_passage": _p(4.3, -0.4),
        "wife_apartment": _p(6.01, 0.90),
        "daughter_room": _p(5.17, -1.70),
        "men_door": _p(-5.386, -1.75),
        "women_door": _p(5.809, -0.446),
    }
    """Anchors in house units: script/s09.md LR7's, but the strip rooms' are their rooms'
    middles (LR7's (5.3, 1.0) lies outside the Wife's apartment)."""
    LABELS: ClassVar[dict[str, tuple[str, tuple[float, float] | None, float]]] = {
        "hall": ("The Hall", None, 0.0),
        "study": ("Study", (-4.2, 2.05), 0.0),
        "nursery": ("Nursery", (-2.1, -4.95), 0.0),
        "kitchen": ("Kitchen", (2.5, -4.95), 0.0),
        "women_passage": ("Passage", (2.2, -0.45), 0.0),
        "wife_apartment": ("Wife\u2019s Apartment", (9.4, 1.0), 0.0),
        "daughter_room": ("Daughter", (8.2, -1.7), 0.0),
        "men_door": ("Men\u2019s Door", (-8.4, -1.75), 0.0),
        "women_door": ("Women\u2019s Door", (8.8, -0.4), 0.0),
    }
    DEFAULT_LABELS: ClassVar[tuple[str, ...]] = (
        "hall", "study", "nursery", "kitchen", "wife_apartment", "daughter_room", "men_door",
        "women_door")
    _APARTMENT: ClassVar[tuple[tuple[float, float], tuple[float, float]]] = (
        (6.336, 1.90), (5.686, -0.10))

    def __init__(self, center: np.ndarray, *, R: float = 7.0) -> None:
        super().__init__(center, R=R)


def family_house(center: np.ndarray, *, R: float = 4.5, family: str = "hexagon",
                 seed: int = 0, lite: bool = True) -> tuple[PlanHouse, dict[str, Figure]]:
    """A house on bible § 3.2's plan, scaled to `R`, with a family in its rooms (script/s17.md
    LR2: the neighbor Hexagon's "family in their several apartments", s17.031).

    The father stands in the study facing the Hall; the Wife in her apartment and the Daughter
    in her room, each facing its open end; two sons of one side more (the Law of Nature, § 3;
    R 0.40 and 0.46) in two of the first three Sons' rooms, chosen by `seed`, facing the Hall
    (the fourth, cut by the roof's corner, is too small for them at R 4.5).

    Args:
        center: The house's center.
        R: Its circumradius (4.5 for the neighbor's).
        family: The father's kind: "hexagon" (the neighbor himself, `fg.character("neighbor")`),
            "triangle", "square", "pentagon", or "polygon:n".
        seed: Picks the sons' rooms.
        lite: Lite glow for every member (bible § 13.2).

    Returns:
        The house, and figures by name: "neighbor" (for "hexagon"; otherwise "father"),
        "wife", "son_1", "son_2", "daughter".
    """
    from flatland import figures as fg

    kinds = {"triangle": 3, "equilateral": 3, "square": 4, "pentagon": 5, "hexagon": 6}
    name, _, arg = family.partition(":")
    n = int(arg) if name == "polygon" and arg else kinds.get(name)
    if n is None or n < 3:
        raise ValueError(f"no family {family!r}: triangle, square, pentagon, hexagon, polygon:n")
    house = PlanHouse(center, R=R)
    deg = np.pi / 180
    head = "neighbor" if n == 6 and name == "hexagon" else "father"
    father = (fg.character("neighbor", heading=-90 * deg, lite=lite) if head == "neighbor"
              else fg.Regular(n, heading=-90 * deg, lite=lite, title="the father"))
    out: dict[str, Figure] = {head: father.move_to(house.room("study"))}
    out["wife"] = fg.character("wife", heading=house.apartment_heading(), lite=lite).move_to(
        house.room("wife_apartment"))
    rng = np.random.default_rng(seed)  # the fourth Son's room, cut by the roof, is too small
    rooms = sorted(int(r) for r in rng.choice(3, size=2, replace=False))
    for k, (room, r) in enumerate(zip(rooms, (0.40, 0.46))):
        son = fg.Regular(n + 1, R=r, heading=-54 * deg, lite=lite, title="a son")
        out[f"son_{k + 1}"] = son.move_to(house.room(f"son_{room + 1}"))
    out["daughter"] = fg.character("daughter", heading=72 * deg, lite=lite).move_to(
        house.room("daughter_room"))
    return house, out


class Cupboard(Sketch):
    """The study's locked cupboard (§ 17; § 18's "study cabinet"; bible § 3.2): a closed
    0.9 × 0.5 u box with a door (its south side, hinged at the west end) and a lock dot (at
    its east end); inside, two open-topped boxes of coins and two tablets. It has no top, so
    from above everything in it shows. The tablets and boxes are separate mobjects that may
    leave the cupboard (`take`).

    Family: [0] frame (west, north, and east sides), [1] door, [2] lock, [3] boxes,
    [4] tablets.

    Args:
        at: The box's center (the Square's house puts it at H(0.48, 4.95)).
    """

    sight_static = True
    WIDTH, DEPTH = 0.9, 0.5

    def __init__(self, at: np.ndarray) -> None:
        super().__init__()
        st = _style()
        c = _v3(at)
        w, h = self.WIDTH / 2, self.DEPTH / 2
        sw_, nw, ne, se = c + _p(-w, -h), c + _p(-w, h), c + _p(w, h), c + _p(w, -h)
        self.frame_lines = Lines([[sw_, nw, ne, se]], role="partition")
        self.door = Lines([[sw_, se]], role="partition")
        self.hinge = sw_
        self.lock = m.Dot(se + _p(-0.05, 0.035), radius=0.022, color=st.STONE)
        rng = np.random.default_rng(17)
        boxes = Sketch()
        for bx in (-0.25, 0.07):
            b0 = c + _p(bx, 0.06)
            box = Sketch(Lines([[b0 + _p(-0.14, -0.11), b0 + _p(-0.14, 0.11), b0 + _p(0.14, 0.11),
                                 b0 + _p(0.14, -0.11), b0 + _p(-0.14, -0.11)]], role="partition"))
            for _ in range(5):
                q = b0 + _p(rng.uniform(-0.09, 0.09), rng.uniform(-0.06, 0.06))
                box.add(m.Dot(q, radius=0.02, color=st.STONE))
            boxes.add(box)
        self.boxes = boxes
        self.tablets = Sketch(*(Lines([[c + _p(x, -0.13), c + _p(x, 0.13)]], role="wall")
                                for x in (0.28, 0.36)))
        self._open = False
        self._angle = np.pi / 2
        self.add(self.frame_lines, self.door, self.lock, self.boxes, self.tablets)
        self.set_z_index(st.Z.INANIMATE)

    def _center(self) -> np.ndarray:
        pts = self.frame_lines.points
        return (pts.max(axis=0) + pts.min(axis=0)) / 2

    def open(self, *, angle: float = np.pi / 2, run_time: float = 0.8) -> m.Animation:
        """Swing the door open, outward into the study, by `angle` (from § 17 on the empty
        half-hour glass below the cupboard limits it to 60°: `angle=60 * DEG`). `run_time=0`
        opens it at once."""
        if self._open:
            return m.Wait(max(run_time, 0.0))
        self._open = True
        self._angle = float(angle)
        hinge = np.asarray(self.door.points[0], float)
        if run_time <= 0:
            self.door.rotate(-self._angle, about_point=hinge)
            return m.Wait(0)
        return m.Rotate(self.door, -self._angle, about_point=hinge, run_time=run_time)

    def close(self, *, run_time: float = 0.8) -> m.Animation:
        """Swing the door shut (by the angle it was opened)."""
        if not self._open:
            return m.Wait(max(run_time, 0.0))
        self._open = False
        hinge = np.asarray(self.door.points[0], float)
        if run_time <= 0:
            self.door.rotate(self._angle, about_point=hinge)
            return m.Wait(0)
        return m.Rotate(self.door, self._angle, about_point=hinge, run_time=run_time)

    def take(self, item: m.Mobject) -> m.Mobject:
        """Take a tablet or a box out of the cupboard (out of its groups, so a `FadeOut`,
        a move, or a fall leaves the house whole); the scene must `add` it to keep it drawn.

        Returns:
            The item.
        """
        for group in (self.tablets, self.boxes):
            if item in group.submobjects:
                group.remove(item)
                return item
        raise ValueError("not in the cupboard: a member of .tablets or .boxes")

    def free_spot(self, radius: float, *, near: np.ndarray | m.Mobject | None = None
                  ) -> np.ndarray | None:
        """The center of a free disk of `radius` inside the box, clear of its sides, the
        boxes, the tablets, and the lock (script/s17.md LR9: where a section can rise into
        it): the roomiest such place, or with `near` the one nearest that point or mobject
        (s17.016: "the free spot nearest that tablet", `near=cupboard.tablets[1]`); None if
        there is none. With the contents as built about 0.10 u fits, south of the boxes."""
        c = self._center()
        w, h = self.WIDTH / 2, self.DEPTH / 2
        xs = np.linspace(c[0] - w, c[0] + w, 91)
        ys = np.linspace(c[1] - h, c[1] + h, 51)
        X, Y = np.meshgrid(xs, ys)
        P = np.stack([X.ravel(), Y.ravel()], axis=1)
        clear = np.minimum.reduce([P[:, 0] - (c[0] - w), (c[0] + w) - P[:, 0],
                                   P[:, 1] - (c[1] - h), (c[1] + h) - P[:, 1]])
        for box in self.boxes:
            pts = np.asarray(box[0].points, float)[:, :2]
            lo, hi = pts.min(axis=0), pts.max(axis=0)
            dx = np.maximum(np.maximum(lo[0] - P[:, 0], P[:, 0] - hi[0]), 0.0)
            dy = np.maximum(np.maximum(lo[1] - P[:, 1], P[:, 1] - hi[1]), 0.0)
            clear = np.minimum(clear, np.hypot(dx, dy))  # 0 inside a box
        for tab in self.tablets:
            a = np.asarray(tab.points[0], float)[:2]
            b = np.asarray(tab.points[-1], float)[:2]
            ab = b - a
            t = np.clip(((P - a) @ ab) / max(float(ab @ ab), 1e-12), 0.0, 1.0)
            clear = np.minimum(clear, np.linalg.norm(P - (a + t[:, None] * ab), axis=1))
        lock = np.asarray(self.lock.get_center(), float)[:2]
        clear = np.minimum(clear, np.linalg.norm(P - lock, axis=1) - 0.022)
        fits = clear >= float(radius)
        if not fits.any():
            return None
        if near is not None:
            target = _v3(near.get_center() if isinstance(near, m.Mobject) else near)[:2]
            score = np.where(fits, -np.linalg.norm(P - target, axis=1), -np.inf)
        else:
            score = np.where(fits, clear - 1e-3 * np.linalg.norm(P - c[:2], axis=1), -np.inf)
        best = P[int(np.argmax(score))]
        return _p(best[0], best[1])

    def seen(self) -> Sightable:
        """The cupboard's sides and door as inanimate lines."""
        return _sight_of([self.frame_lines, self.door])


class Apartment(Sketch):
    """A Women's apartment for any house (bible § 2.3, § 3.2; script/s04.md #1, script/s12.md
    LR15): two partitions `depth` apart and `length` long running from the mouth in the
    direction `heading`, closed at the inner end, open at the mouth; 1.5 px, `STONE`, seen by
    the strip as inanimate lines. At 0.45 u deep a Woman (1.0 u) cannot turn in it.

    Family: [0] the partitions (one path).

    Args:
        mouth: The middle of its open end.
        heading: The direction from the mouth into the room, in radians.
        length: How far it runs.
        depth: Its width across (the bible's "deep": 0.45 u, about 5 in).
    """

    sight_static = True

    def __init__(self, mouth: np.ndarray, heading: float = 0.0, *, length: float = 1.3,
                 depth: float = 0.45) -> None:
        super().__init__()
        st = _style()
        self.heading, self.length, self.depth = float(heading), float(length), float(depth)
        q = _v3(mouth)
        u, n = _unit(self.heading), _unit(self.heading + np.pi / 2)
        self._mouth0 = q.copy()
        poly = [q + n * self.depth / 2, q + n * self.depth / 2 + u * self.length,
                q - n * self.depth / 2 + u * self.length, q - n * self.depth / 2]
        walls = Lines([poly], role="partition")
        self.add(walls)
        self._p0 = np.asarray(walls.points[0], float).copy()
        self.set_z_index(st.Z.INANIMATE)

    @property
    def mouth(self) -> np.ndarray:
        """The middle of the open end, wherever the apartment has been moved."""
        return self._mouth0 + (np.asarray(self[0].points[0], float) - self._p0)

    @property
    def anchor(self) -> np.ndarray:
        """Where a Woman stands in it: its middle (she faces out along `heading` + π)."""
        return self.mouth + _unit(self.heading) * self.length / 2

    def doorway(self) -> tuple[np.ndarray, np.ndarray]:
        """The two ends of its open mouth."""
        n = _unit(self.heading + np.pi / 2) * self.depth / 2
        return self.mouth + n, self.mouth - n


def apartment(mouth: np.ndarray, heading: float = 0.0, *, length: float = 1.3,
              depth: float = 0.45) -> Apartment:
    """A Women's apartment, open at `mouth`, running from it toward `heading` (see
    `Apartment`). `apartment(p(0, -1.0), NORTH)` opens at its south end; s12's rooms closed at
    the west and open at the east are `apartment(p(-3.4, y), WEST, length=2.4)`."""
    return Apartment(mouth, heading, length=length, depth=depth)


# ── buildings ───────────────────────────────────────────────────────────────────────────


def _ngon(n: int, R: float, start: float) -> np.ndarray:
    a = start + np.arange(n) * 2 * np.pi / n
    return np.column_stack([R * np.cos(a), R * np.sin(a), np.zeros(n)])


def _flat_bottom(n: int) -> float:
    """The start angle that gives a regular n-gon a flat South side (and a vertex or a flat
    side due North)."""
    return np.pi / 2 if n % 2 else np.pi / 2 + np.pi / n


def _nearest_side(verts: np.ndarray, direction: float) -> int:
    """The side of a polygon centered on the origin whose outward normal is nearest a
    direction."""
    mids = (verts + np.roll(verts, -1, axis=0)) / 2
    ang = np.arctan2(mids[:, 1], mids[:, 0])
    diff = np.abs((ang - direction + np.pi) % (2 * np.pi) - np.pi)
    return int(np.argmin(diff))


def _cut(verts: np.ndarray, center: np.ndarray, cuts: Sequence[tuple[int, float, float, str]],
         closed: bool = True) -> tuple[list, list, dict[str, tuple[np.ndarray, np.ndarray]]]:
    """A polygon's walls with door gaps: `cuts` are (side, t, width, name), t the gap's middle
    along the side from 0 to 1, the width at most 0.85 of the side. Returns the wall
    polylines, the jambs, and each gap's two ends by name."""
    k = len(verts)
    by_side: dict[int, list[tuple[float, float, str]]] = {}
    for side, t, width, name in cuts:
        by_side.setdefault(int(side), []).append((float(t), float(width), name))
    sides = range(k) if closed else range(k - 1)
    polys: list[list[np.ndarray]] = []
    jambs: list = []
    gaps: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    current: list[np.ndarray] = [verts[0] + center]
    for i in sides:
        a, b = verts[i] + center, verts[(i + 1) % k] + center
        for t, width, name in sorted(by_side.get(i, ())):
            g0, g1 = _gap(a, b, t, width)
            current.append(g0)
            polys.append(current)
            jambs += [_jamb(a, b, g0), _jamb(a, b, g1)]
            gaps[name] = (g0, g1)
            current = [g1]
        current.append(b)
    polys.append(current)
    if closed and len(polys) > 1 and np.allclose(polys[-1][-1], polys[0][0]):
        polys[0] = polys[-1] + polys[0][1:]  # one wall round the corner where we began
        polys.pop()
    return [p for p in polys if len(p) > 1], jambs, gaps


def _walls_with_doors(verts: np.ndarray, doors: dict[int, Sequence[tuple[float, float]]],
                      center: np.ndarray, closed: bool = True) -> tuple[list, list]:
    """A polygon's walls with gaps: `doors` maps a side's index to (t, width) pairs."""
    cuts = [(side, t, w, f"{side}:{j}") for side, pairs in doors.items()
            for j, (t, w) in enumerate(pairs)]
    polys, jambs, _ = _cut(verts, center, cuts, closed)
    return polys, jambs


@dataclass
class _DoorSpec:
    name: str
    a: np.ndarray
    b: np.ndarray
    outward: np.ndarray
    aliases: tuple[str, ...] = ()
    shut: bool = False


class Building(_Doors, Sketch):
    """A building of the town map (bible § 3.3): walls in `STONE` with its doors as gaps with
    jambs, its parts, and door handling as `House` has it (script/s18.md LR4): `door(name)`,
    `doorway(name)`, `outside`, `inside`, `shut`, `open`, `lock`, `unlock`, and `doorways`.

    A door is named by its side's compass key ("s", "n", "ne"; also "S", "south",
    "north-east") or its role ("men", "gate", "inner", "exam", "barracks", "magazine"), or by
    its index (0 is the main door).

    Family: [0] walls, [1] jambs, [2] shut doors (lines and lock dots, added as doors are
    shut), then the parts (`.stage`, `.cots`, `.closed_cells`, the cells and halls, ...).

    Attributes:
        shape: The kind of building.
        R: Its size.
    """

    sight_static = True
    _door_default = 0

    def __init__(self, center: np.ndarray, *, shape: str = "", R: float = 1.0,
                 walls: Lines | None = None, jambs: Lines | None = None,
                 doors: Sequence[_DoorSpec] = (), parts: Sequence[m.Mobject] = (),
                 z: int | None = None) -> None:
        super().__init__()
        st = _style()
        self.shape = shape
        self.R = float(R)
        self._origin0 = _v3(center)
        walls = walls if walls is not None else Lines([], role="wall")
        jambs = jambs if jambs is not None else Lines([], role="partition")
        self.add(walls, jambs, Sketch())
        for part in parts:
            self.add(part)
        self._p0 = np.asarray(walls.points[0], float).copy() if walls.has_points() else None
        self._door_order: list[str] = []
        self._door_local: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self._door_out: dict[str, np.ndarray] = {}
        self._alias: dict[str, str] = {}
        self._door_init()
        self.set_z_index(st.Z.INANIMATE if z is None else z)
        for spec in doors:
            self._register(spec)

    def _register(self, spec: _DoorSpec) -> None:
        name = spec.name
        self._door_order.append(name)
        self._door_local[name] = (_v3(spec.a) - self._origin0, _v3(spec.b) - self._origin0)
        self._door_out[name] = _v3(spec.outward)
        for alias in (name, *spec.aliases):
            self._alias.setdefault(_norm(alias), name)
            key = _side_key(alias)
            if key is not None:
                self._alias.setdefault(key, name)
                self._alias.setdefault(_LONG_OF[key], name)
        if spec.shut:
            self.shut(name, run_time=0)

    def _origin(self) -> np.ndarray:
        if self._p0 is None or not self[0].has_points():
            return self._origin0.copy()
        return self._origin0 + (np.asarray(self[0].points[0], float) - self._p0)

    @property
    def center(self) -> np.ndarray:  # the contract's `.center` (it shadows Mobject.center())
        """The building's center, wherever it has been moved (a hall's middle, the court's,
        the field's). A property: it shadows `Mobject.center()`, the method that moves a
        mobject to the origin (use `move_to(m.ORIGIN)` for that)."""
        return self._origin()

    # the door hooks
    def _door_names(self) -> list[str]:
        return list(self._door_order)

    def _door_ends(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        a, b = self._door_local[name]
        o = self._origin()
        return a + o, b + o

    def _door_outward(self, name: str) -> np.ndarray:
        return self._door_out[name]

    def _door_group(self) -> Sketch:
        return self[2]

    def _door_aliases(self) -> dict[str, str]:
        return self._alias

    @property
    def doorways(self) -> list[tuple[np.ndarray, np.ndarray]]:
        """Each door's two ends, in door order."""
        return [self._door_ends(name) for name in self._door_order]

    @property
    def gate(self) -> tuple[np.ndarray, np.ndarray]:
        """The gate's two ends (the hospital's and the gymnasium's door; else door 0)."""
        return self.doorway("gate" if "gate" in self._alias else 0)

    def shut_gate(self, *, run_time: float = 0.5) -> m.Animation:
        """Shut the gate (script/s03.md LR5)."""
        return self.shut("gate" if "gate" in self._alias else 0, run_time=run_time)

    def open_gate(self, *, run_time: float = 0.5) -> m.Animation:
        """Open the gate."""
        return self.open("gate" if "gate" in self._alias else 0, run_time=run_time)


class Hall(Building):
    """A lecture hall of the University of Wentbridge (§ 5, § 6, § 9, § 10; script/s09.md
    LR1): a hexagon with one door, on the side toward the court's center ("inner"; the West
    hall's on its east side, the North hall's on its south side).

    Attributes:
        key: "N", "E", "S", or "W".
        label: Its room label's text (`labeled()` sets it).
    """

    _door_default = "inner"
    LABELS: ClassVar[dict[str, str]] = {"W": "Sight Recognition", "N": "Mathematics",
                                        "E": "Feeling", "S": "Lecture Hall"}
    """The halls' names as script/s09.md shot 8 labels them (the South hall unnamed there)."""

    def __init__(self, center: np.ndarray, *, key: str, R: float, toward: float,
                 width: float = 1.6) -> None:
        c = _v3(center)
        start = np.pi / 2 + np.pi / 6 if key in ("N", "S") else np.pi / 2  # a side faces the court
        verts = _ngon(6, R, start)
        polys, jambs, gaps = _cut(verts, c, [(_nearest_side(verts, toward), 0.5, width, "inner")])
        a, b = gaps["inner"]
        super().__init__(c, shape="lecture_hall", R=R, walls=Lines(polys, role="wall"),
                         jambs=Lines(jambs, role="partition"),
                         doors=[_DoorSpec("inner", a, b, _outward(a, b, c), ("court",))])
        self.key = key
        self.label = self.LABELS.get(key, "Lecture Hall")

    def shut(self, which: str | int | None = "all", *, run_time: float = 0.3) -> m.Animation:
        """Shut its door ("all": every door it has, which is one)."""
        return super().shut(which, run_time=run_time)

    def open(self, which: str | int | None = "all", *, run_time: float = 0.3) -> m.Animation:
        """Open its door."""
        return super().open(which, run_time=run_time)

    def labeled(self, text: str | None = None) -> m.Mobject:
        """Its room label (small caps 32, `STONE`, bible § 7.2), 0.75 u below its center; not
        added to the building."""
        st = _style()
        t = st.text(self.label if text is None else text, 32, smallcaps=True, color=st.STONE)
        t.move_to(self.center + _p(0, -0.75))
        t.set_z_index(st.Z.OVER)
        return t


class University(Building):
    """The University of Wentbridge (§ 5, § 6, § 9, § 10; bible § 3.3): an octagonal court
    with gates "S" and "W", the Examination hall (door "exam"), and four lecture `Hall`s.

    Attributes:
        halls: The lecture halls by key, "N", "E", "S", "W".
    """

    halls: dict[str, Hall]

    def hall(self, key: str) -> Hall:
        """A lecture hall by key ("N", "E", "S", "W"; "north" ... also do): the same object as
        `halls[key]` (script/s09.md LR1)."""
        k = _side_key(key)
        if k is None or k.upper() not in self.halls:
            raise KeyError(f"no hall {key!r}: N, E, S, W")
        return self.halls[k.upper()]


class Cemetery(Building):
    """The Neo-Therapeutic Cemetery (§ 11; script/s11.md LR11): a field `R` × 0.75 `R` (40 × 30
    for R 40) in a faint border, its tombstones 0.6 u `STONE` lines 1.2 u apart in rows 1.5 u
    apart, laid out row by row from the north, west to east, with every `gap_every`-th place
    left empty ("Scarcely one out of ten survives"); the last row is part filled, and
    `add_stone()` draws one more stone at the next place.

    Family: [0] border, [1] (no jambs), [2] (no doors), [3] stones (one path), [4] the stones
    `add_stone` added.

    Args:
        center: The field's center.
        R: The field's width.
        gap_every: Every n-th place is empty; 0 for none.
        fill: How much of the last row is filled.
    """

    ROW, STEP, STONE_LENGTH = 1.5, 1.2, 0.6

    def __init__(self, center: np.ndarray, *, R: float = 40.0, gap_every: int = 10,
                 fill: float = 0.6) -> None:
        st = _style()
        c = _v3(center)
        w, h = float(R), 0.75 * float(R)
        x0, y0, x1, y1 = c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2
        n_rows = max(1, int(np.floor((h - 1.5) / self.ROW + 1e-9)) + 1)
        per = max(1, int(np.floor((w - 0.8) / self.STEP + 1e-9)) + 1)
        margin = (w - (per - 1) * self.STEP) / 2
        ys = [y1 - 0.75 - self.ROW * j for j in range(n_rows)]
        xs = [x0 + margin + self.STEP * i for i in range(per)]
        slots = [_p(x, y) for y in ys for x in xs]
        every = int(gap_every)
        filled = (n_rows - 1) * per + int(round(float(np.clip(fill, 0.0, 1.0)) * per))
        half = self.STONE_LENGTH / 2
        stones = Lines([[q - _p(half, 0), q + _p(half, 0)] for i, q in enumerate(slots[:filled])
                        if not (every > 0 and (i + 1) % every == 0)], role="partition")
        border = Lines([[_p(x0, y0), _p(x0, y1), _p(x1, y1), _p(x1, y0), _p(x0, y0)]],
                       role="partition", opacity=0.5)
        added = Sketch()
        super().__init__(c, shape="cemetery", R=R, walls=border, parts=[stones, added],
                         z=st.Z.MAP)
        self.slots, self.gap_every, self.per_row, self._filled = slots, every, per, filled
        self.stones, self.added = stones, added

    def _gap(self, i: int) -> bool:
        return self.gap_every > 0 and (i + 1) % self.gap_every == 0

    def next_slot(self) -> np.ndarray | None:
        """The center of the place the next stone goes in (gaps skipped); None if full."""
        i = self._filled
        while i < len(self.slots) and self._gap(i):
            i += 1
        return self.slots[i].copy() if i < len(self.slots) else None

    def add_stone(self, *, run_time: float = 0.8) -> m.Animation:
        """Draw one more stone at the next place, growing west to east (a pure tween)."""
        st = _style()
        i = self._filled
        while i < len(self.slots) and self._gap(i):
            i += 1
        if i >= len(self.slots):
            return m.Wait(run_time)
        self._filled = i + 1
        q = self.slots[i]
        a, b = q - _p(self.STONE_LENGTH / 2, 0), q + _p(self.STONE_LENGTH / 2, 0)
        stone = Lines([[a, a + _p(1e-4, 0)]], role="partition", opacity=0.0)
        stone.set_z_index(st.Z.MAP)
        self.added.add(stone)
        return m.Transform(stone, keys=(None, *_growing(stone, a, b, 1.0)), run_time=run_time)


def _growing(leaf: m.VMobject, a: np.ndarray, b: np.ndarray, opacity: float,
             steps: int = 6) -> list[m.VMobject]:
    """Keys that grow a one-segment path from `a` to `b`, its opacity full from the first."""
    keys = []
    for j in range(1, steps + 1):
        key = m.VMobject()
        key.set_points(_segments_to_points([[a, a + (b - a) * j / steps]]))
        key.set_fill(opacity=0)
        key.set_stroke(leaf.stroke_color, width=float(leaf.stroke_width), opacity=opacity)
        keys.append(key)
    return keys


_DOOR_WIDTHS = {"chamber": 2.0, "school": 1.6, "hospital": 2.4, "gymnasium": 1.6,
                "asylum": 2.0, "manufactory": 1.4, "theater": 1.4, "palace": 2.4,
                "prison": 3.0, "cell": 1.1, "hall": 6.0, "university": 4.0}
_SIDES = {"chamber": 12, "school": 6, "hospital": 7, "gymnasium": 16, "asylum": 6,
          "manufactory": 8, "theater": 10, "palace": 12, "prison": 3, "cell": 5, "hall": 24,
          "university": 8}
_ROLES = {"school": ("men",), "hospital": ("gate",), "gymnasium": ("gate",)}


def _default_doors(shape: str, R: float) -> list[str]:
    if shape == "hall":
        return ["n", "e", "s", "w"]
    if shape == "university":
        return ["s", "w"]
    if shape == "chamber":
        return ["s", "n"] if R >= 10.0 else ["s"]
    if shape == "gymnasium":
        return ["w"]
    if shape == "cell":
        return []
    return ["s"]


def _civic(shape: str, c: np.ndarray, R: float, door_side: str | float | None,
           interior: bool, kw: dict[str, Any]) -> Building:
    """A polygonal building with named doors and its parts."""
    width = float(kw.pop("door_width", _DOOR_WIDTHS[shape]))
    sides_kw = kw.pop("doors", None)
    door_alias = kw.pop("door", None)  # script/s22.md LR16 writes `door="NE"` for the cell
    door_cells = tuple(float(x) for x in kw.pop("door_cells", ()))
    if kw:
        raise TypeError(f"building({shape!r}) takes no {', '.join(kw)}")
    if door_side is None:
        door_side = door_alias
    if sides_kw is not None:
        sides: list[str | float] = list(sides_kw)
    else:
        sides = list(_default_doors(shape, R))
        if door_side is not None:
            main = _direction(door_side)
            rest = [s for s in sides[1:] if abs(_direction(s) - main) > 1e-6]
            sides = [door_side, *rest]
    n = _SIDES[shape]
    verts = _ngon(n, R, _flat_bottom(n))
    cuts, specs = [], []
    used: set[str] = set()
    for k, side in enumerate(sides):
        direction = _direction(side)
        name = _compass_of(direction)
        if name in used:
            name = f"{name}{k}"
        used.add(name)
        cuts.append((_nearest_side(verts, direction), 0.5, width, name))
        aliases = (_ROLES.get(shape, ()) if k == 0 else ())
        specs.append((name, aliases))
    polys, jambs, gaps = _cut(verts, c, cuts)
    doors = [_DoorSpec(name, *gaps[name], _outward(*gaps[name], c), aliases, shape == "cell")
             for name, aliases in specs]
    parts: list[m.Mobject] = []
    named: dict[str, Any] = {}
    if interior:
        if shape == "theater":  # the stage edge (script/s08.md shot 25): 10 u, 4.8 u north
            stage = Lines([[c + _p(-0.5 * R, 0.48 * R), c + _p(0.5 * R, 0.48 * R)]],
                          role="partition")
            parts.append(stage)
            named["stage"] = stage
        elif shape == "gymnasium":  # nine cots: one at the center, eight on a ring of 7, set
            # 10° off the axes: the way in from the west gate (the center's y) stays clear for
            # script/s11.md shot 11's file (x 409 to 413.8 on y 140; 0.35 u to spare) and no cot
            # lies under s11.026's magnifier (r 1.5 at (424.8, 142.4); 0.33 u to spare)
            ring = [np.deg2rad(10.0) + k * np.pi / 4 for k in range(8)]
            centers = [c.copy()] + [c + (7.0 * R / 12.0) * _unit(a) for a in ring]
            cots = Sketch()
            for k, q in enumerate(centers):
                ang = 0.0 if k == 0 else ring[k - 1]  # ring cots point at the center
                u, nrm = 0.5 * _unit(ang), 0.3 * _unit(ang + np.pi / 2)
                cots.add(Lines([[q - u - nrm, q + u - nrm, q + u + nrm, q - u + nrm, q - u - nrm]],
                               role="partition"))
            parts.append(cots)
            named["cots"], named["cot_centers"] = cots, centers
        elif shape == "prison":  # closed pentagonal cells R 1.8 along the South wall
            y = verts[1, 1] + 0.5 + 1.8 * np.cos(np.pi / 5)
            v5 = _pentagon(1.8)

            def fits(x: float) -> bool:  # the cell inside the walls, 0.1 u to spare (a prison
                # drawn small, as script/s12.md's R 2.4 icon, has room for none)
                q = v5 + _p(x, y)
                for a, b in zip(verts, np.roll(verts, -1, axis=0)):  # counterclockwise sides
                    d, r = b - a, q - a
                    if (d[0] * r[:, 1] - d[1] * r[:, 0]).min() < 0.1 * float(np.linalg.norm(d)):
                        return False
                return True

            xs = [x for x in np.arange(-24.0, 24.1, 4.0) if abs(x) > 2.5 and fits(x)]
            closed = [[*(v5 + c + _p(x, y)), v5[0] + c + _p(x, y)]
                      for x in xs if not any(abs(x - d) < 1e-6 for d in door_cells)]
            cells_path = Lines(closed, role="partition")
            parts.append(cells_path)
            named["closed_cells"] = cells_path
            cells = {}
            for x in door_cells:
                cell = building("cell", c + _p(x, y), R=1.8, door="NE", door_width=1.1)
                parts.append(cell)
                cells[x] = cell
            named["cells"] = cells
        elif shape == "palace":  # the central hall, R 9 at R 16
            v12 = _ngon(12, 9.0 * R / 16.0, _flat_bottom(12))
            hp, hj, hg = _cut(v12, c, [(_nearest_side(v12, -np.pi / 2), 0.5, 1.6, "inner")])
            polys, jambs = polys + hp, jambs + hj
            doors.append(_DoorSpec("inner", *hg["inner"], _outward(*hg["inner"], c), ("hall",)))
        elif shape == "university":  # four lecture halls and the Examination hall
            v12 = _ngon(12, 10.0 * R / 40.0, _flat_bottom(12))
            ep, ej, eg = _cut(v12, c, [(_nearest_side(v12, -np.pi / 2), 0.5, 1.6, "exam")])
            polys, jambs = polys + ep, jambs + ej
            doors.append(_DoorSpec("exam", *eg["exam"], _outward(*eg["exam"], c),
                                   ("examination",)))
            halls = {}
            for key, ang in (("N", np.pi / 2), ("E", 0.0), ("S", -np.pi / 2), ("W", np.pi)):
                hall = Hall(c + 0.625 * R * _unit(ang), key=key, R=9.0 * R / 40.0,
                            toward=ang + np.pi)
                parts.append(hall)
                halls[key] = hall
            named["halls"] = halls
    elif shape == "prison":
        named["cells"] = {}
    elif shape == "university":
        named["halls"] = {}
    cls = University if shape == "university" else Building
    g = cls(c, shape=shape, R=R, walls=Lines(polys, role="wall"),
            jambs=Lines(jambs, role="partition"), doors=doors, parts=parts)
    for key, value in named.items():
        setattr(g, key, value)
    return g


def building(shape: str, center: np.ndarray, *, R: float, door_side: str | float | None = None,
             interior: bool = True, **shape_kw: Any) -> Building | House | m.VGroup:
    """A building of the town map (bible § 3.3), in `STONE`, its doors gaps with jambs, as a
    `Building` with named doors (`door`, `shut`, `open`, `lock`, `doorways`) and its parts.

    Shapes, their doors (names, widths), and parts:

    - "hall": 24-gon, entrances "N", "E", "S", "W" (6.0 u), `door("N")` to `door("W")`.
    - "chamber": 12-gon, a door "S" (2.0 u); the Council Chamber (R ≥ 10) also "N".
    - "prison": an equilateral triangle, vertex North, door "S" (3.0 u); `.closed_cells`, the
      closed pentagonal cells R 1.8 along its South wall (x ±4 to ±24 from the center, those
      that fit inside: all ten at R 36, none at a diagram's R 2.4);
      `door_cells=(4.0, 8.0)` builds those cells as "cell"s with doors, `.cells[4.0]`.
    - "cell": a closed pentagon; `door="NE"` (or `door_side`) and `door_width=1.1` give it a
      door, which starts shut (script/s22.md LR16).
    - "university": an octagonal court with gates "S" and "W" (4.0 u), the Examination hall
      (12-gon, door "exam"), and four `Hall`s, `.halls["N"]` ... `["W"]` (also `hall("N")`),
      hexagons R 9 at 0.625 R, each with one door toward the court.
    - "theater": decagon, door "S" (1.4 u), `.stage` (the stage edge on the North side: 10 u
      long, 4.8 u north of the center, script/s08.md shot 25).
    - "palace": dodecagon, door "S" (2.4 u), and the central 12-gon hall R 9, door "inner".
    - "school": hexagon, door "S" (1.6 u, also "men"); "hospital": heptagon, door "S" (2.4 u,
      also "gate"; `door_side="W"` puts it in the West side, script/s03.md LR5);
      "gymnasium": 16-gon, a West gate (1.6 u, "W", "gate"), and `.cots` (nine 1.0 × 0.6 u
      cots, one at the center and eight on a ring of 7 u, 10° off the axes) with `.cot_centers`;
      "asylum": hexagon, door "S" (2.0 u); "manufactory": octagon, door "S" (1.4 u).
    - "barracks": two equilateral triangles, doors "barracks" and "magazine" (2.0 u).
    - "cemetery": a `Cemetery` (`gap_every=`, `add_stone()`, `next_slot()`).
    - "square_house" (`SquareHouse`), "house" (a `House`; `sides=`, `dashed=` pass through),
      "noble_house" (`NobleHouse`), "ranks" (the Assembly's zones, faint dashed circles),
      "hills" (`hills`: outlines and `.caverns`, R the half-width), and "remote" (the
      antiquarian's square house with trees and fields).

    Args:
        shape: The kind of building.
        center: Its center.
        R: Its size, the circumradius for polygons.
        door_side: Where the main door goes, a compass name ("W", "north-west") or an angle:
            the middle of the side facing nearest that way (default: the South side).
        interior: False draws the outline and doors only (no stage, cots, cells, halls, or
            inner hall): an icon at diagram scale (script/s12.md LR11).
        **shape_kw: `door_width` (every door of the shape), `doors` (a list of sides, for
            several doors), `door` (the cell's door side), `door_cells` (the prison's), and
            the keywords of "house", "cemetery", and "hills".
    """
    c = _v3(center)
    R = float(R)
    if shape == "square_house":
        return SquareHouse(c) if interior else House(c, R=6.0)
    if shape == "house":
        return House(c, R=R, **shape_kw)
    if shape == "noble_house":
        return NobleHouse(c, R=R)
    if shape == "cemetery":
        return Cemetery(c, R=R, **shape_kw)
    if shape == "hills":
        shape_kw.setdefault("seed", 11)
        shape_kw.setdefault("count", 7)
        shape_kw.setdefault("mines", 21)
        return hills((c[0] - R, c[1] - 0.5 * R, c[0] + R, c[1] + 0.5 * R), **shape_kw)
    if shape == "ranks":
        return _ranks(c, R)
    if shape == "remote":
        return _remote(c)
    if shape == "barracks":
        return _barracks(c, R, shape_kw)
    if shape in _SIDES:
        return _civic(shape, c, R, door_side, interior, dict(shape_kw))
    raise ValueError(f"unknown building shape {shape!r}")


def _barracks(c: np.ndarray, R: float, kw: dict[str, Any]) -> Building:
    width = float(kw.pop("door_width", 2.0))
    if kw:
        raise TypeError(f"building('barracks') takes no {', '.join(kw)}")
    polys, jambs, doors = [], [], []
    for name, dx in (("barracks", -1.3 * R), ("magazine", 1.3 * R)):
        v = _ngon(3, R, np.pi / 2)
        q = c + _p(dx, 0)
        p_, j_, g_ = _cut(v, q, [(_nearest_side(v, -np.pi / 2), 0.5, width, name)])
        polys += p_
        jambs += j_
        doors.append(_DoorSpec(name, *g_[name], _outward(*g_[name], q)))
    return Building(c, shape="barracks", R=R, walls=Lines(polys, role="wall"),
                    jambs=Lines(jambs, role="partition"), doors=doors)


def _ranks(c: np.ndarray, R: float) -> Sketch:
    st = _style()
    g = Sketch()
    for r in (24.0, 30.0, 35.0, 40.0, R):
        circle = m.DashedVMobject(m.Circle(radius=r, num_components=25).move_to(c),
                                  num_dashes=int(r * 2), dashed_ratio=0.45)
        circle.set_stroke(st.STONE, width=st.shot().sw(1.0), opacity=0.35)
        circle._unseen = True
        g.add(circle)
    g._unseen = True
    g.set_z_index(st.Z.MAP)
    return g


class Hills(Sketch):
    """Hills (§ 11, § 18; bible § 3.3): wavy closed `STONE` outlines, and inside them mine
    shafts (branching dead-end tunnels) and caverns (closed rounded hollows), 1.5 px at every
    width (so they show from CITY height), z `MAP`.

    Family: [0] outlines (one path), [1] caverns: one path per hill holding its caverns and
    shafts (so `m.Create(hills.caverns)` draws them all, and they can also be drawn hill by
    hill).
    """

    sight_static = True


def hills(rect: tuple[float, float, float, float], *, seed: int = 0, mines: int = 3,
          count: int | None = None) -> Hills:
    """Hills filling a rectangle, seeded (script/s11.md LR10, script/s18.md LR3).

    Args:
        rect: (x_min, y_min, x_max, y_max).
        seed: The seed.
        mines: How many hollows inside them, caverns and shafts by turns.
        count: How many hills; None picks about 1.6 per height of width.
    """
    st = _style()
    x0, y0, x1, y1 = (float(a) for a in rect)
    w, h = x1 - x0, y1 - y0
    rng = np.random.default_rng(seed)
    n = int(count) if count else max(1, min(9, int(round(1.6 * w / h))))
    rows = max(1, int(round(np.sqrt(n * h / w))))  # broader than tall, as hills are
    cols = int(np.ceil(n / rows))
    cw, ch = w / cols, h / rows
    rings, holes = [], [[] for _ in range(n)]
    shapes = []
    t = np.linspace(0, 2 * np.pi, 97)
    for k in range(n):
        r, q = divmod(k, cols)
        in_row = min(cols, n - r * cols)
        cx = x0 + (q + 0.5) * w / in_row + rng.uniform(-0.1, 0.1) * cw
        cy = y1 - (r + 0.5) * ch + rng.uniform(-0.08, 0.08) * ch
        a = min(0.5 * cw * rng.uniform(1.1, 1.35), 0.8 * min(cx - x0, x1 - cx))
        b = min(0.5 * ch * rng.uniform(0.6, 0.78), 0.8 * min(cy - y0, y1 - cy))
        ph = rng.uniform(0, 6, 3)
        wav = (1 + 0.12 * np.sin(3 * t + ph[0]) + 0.07 * np.sin(7 * t + ph[1])
               + 0.04 * np.sin(13 * t + ph[2]))
        rings.append([_p(cx + a * q * np.cos(s), cy + b * q * np.sin(s)) for s, q in zip(t, wav)])
        shapes.append((cx, cy, a, b))
    order = list(rng.permutation(n)) if n > 1 else [0]
    for j in range(max(0, int(mines))):
        k = int(order[j % n])
        cx, cy, a, b = shapes[k]
        if j % 2 == 0:  # a cavern: a closed rounded hollow
            q = _p(cx + rng.uniform(-0.4, 0.4) * a, cy + rng.uniform(-0.3, 0.2) * b)
            rc = rng.uniform(0.10, 0.16) * min(a, b)
            s = np.linspace(0, 2 * np.pi, 25)
            holes[k].append([q + _p(rc * 1.6 * np.cos(v), rc * (1 + 0.2 * np.sin(2 * v)) * np.sin(v))
                             for v in s])
        else:  # a mine shaft from near the top, with dead-end tunnels off it
            x = cx + rng.uniform(-0.35, 0.35) * a
            top, depth = cy + 0.5 * b, rng.uniform(0.45, 0.6) * b
            holes[k].append([_p(x, top), _p(x, top - depth)])
            side = 1.0 if rng.random() < 0.5 else -1.0
            yb = top - 0.6 * depth
            holes[k].append([_p(x, yb), _p(x + side * rng.uniform(0.2, 0.3) * a, yb)])
            holes[k].append([_p(x, top - depth), _p(x - side * rng.uniform(0.1, 0.18) * a,
                                                    top - depth)])
    outlines = Lines(rings, role="wall", px=1.5)
    caverns = Sketch(*(Lines(hs, role="partition", px=1.5) for hs in holes if hs))
    g = Hills(outlines, caverns)
    g.outlines, g.caverns = outlines, caverns
    g.set_z_index(st.Z.MAP)
    return g


def _remote(c: np.ndarray, seed: int = 23) -> Sketch:
    """A remote district (§ 2): an antiquarian's square house (sides of 4 u), trees, fields."""
    st = _style()
    s = 2.0
    v = np.array([_p(-s, s), _p(-s, -s), _p(s, -s), _p(s, s)])
    # a square house, roof on the North side, a Men's door West, a Women's door East
    polys, jambs = _walls_with_doors(v, {0: [(0.5, 1.4)], 2: [(0.33, 0.4)]}, c, closed=False)
    roof = Lines([[v[3] + c, v[0] + c]], role="roof")
    rng = np.random.default_rng(seed)
    trees = [tree(c + _p(x, y), height=rng.uniform(2.5, 4.5), seed=int(rng.integers(1 << 30)))
             for x, y in ((-9, 1), (-7.5, -4), (8, 2), (10, -3), (6.5, 6), (-11, 6))]
    fields = []
    for fx, fy, w, h in ((-22, -4, 10, 7), (14, -10, 12, 8), (-6, -14, 9, 6)):
        corner = c + _p(fx, fy)
        fields.append([corner, corner + _p(w, 0), corner + _p(w, h), corner + _p(0, h), corner])
        for k in range(1, 6):
            fields.append([corner + _p(k * w / 6, 0.4), corner + _p(k * w / 6, h - 0.4)])
    g = Sketch(roof, Lines(polys, role="wall"), Lines(jambs, role="partition"),
               Lines(fields, role="partition", opacity=0.6), *trees)
    g.sight_static = True
    g.set_z_index(st.Z.INANIMATE)
    return g


# ── the town ────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True, eq=False)
class Place:
    """A place on the town map (bible § 3.3).

    Attributes:
        name: Its key in `Town.PLACES`.
        center: Its center in world units.
        shape: Its building's shape (see `building`), or "" for a region with no building.
        size: Its size: circumradius, the field's width (cemetery, market), or a region's
            half-width.
        sections: The book's sections where it appears ("s18").
    """

    name: str
    center: np.ndarray
    shape: str
    size: float
    sections: tuple[str, ...]


def _place(name: str, x: float, y: float, shape: str, size: float, *sections: str) -> Place:
    return Place(name, _p(x, y), shape, float(size), tuple(sections))


class Town:
    """The Square's native city, the western quarter of the Metropolis, on one map
    (bible § 3.3). Houses stand in north-south columns at x = 18k with streets 5 u wide at
    x = 18k + 9; ordinary houses (R 3.5) stand at y = 8j, every tenth lot an east-west cross
    street (centered on y = 80j); special places replace the lots they cover. The city runs
    from x −800 to 600 and y −500 to 400.

    There is one map, so its methods are class methods: `world.TOWN.build(...)` and
    `world.Town.build(...)` (as docs/library_requests.md #63 writes `Town.street_points`) are
    the same call.
    """

    COLUMN, LOT, STREET, CROSS = 18.0, 8.0, 5.0, 10
    HOUSE_R = 3.5
    CITY = (-800.0, -500.0, 600.0, 400.0)
    RANKS: ClassVar[dict[str, tuple[float, float]]] = {
        "circles": (0.0, 24.0), "gentlemen": (24.0, 30.0), "professional": (30.0, 35.0),
        "tradesmen": (35.0, 40.0), "isosceles": (40.0, 56.0)}
    """The Assembly's concentric zones by class (§ 10): inner and outer radius."""

    PLACES: ClassVar[dict[str, Place]] = {p.name: p for p in (
        _place("hall", 0, 0, "hall", 60, "s10", "s18", "s22"),
        _place("chamber", 0, 0, "chamber", 18, "s18", "s22"),
        _place("ranks", 0, 0, "ranks", 56, "s10"),
        _place("prison", 210, -230, "prison", 36, "s12", "s19", "s22"),
        _place("university", 260, 210, "university", 40, "s05", "s06", "s09", "s10"),
        _place("square_house", -558, 38, "square_house", 6.0, "s15", "s16", "s17", "s18",
               "s19", "s20", "s21"),
        _place("neighbor_house", -558, 50.5, "house", 4.5, "s17"),
        _place("circle_house", -540, 38, "house", 5.0, "s17"),
        _place("chromatistes_house", -306, 152, "house", 6.0, "s08"),
        _place("theater", -558, 124, "theater", 10, "s08", "s17"),
        _place("palace", -470, -120, "palace", 16, "s21", "s22"),
        _place("market", -300, -40, "", 60, "s10"),
        _place("school", -520, 160, "school", 8, "s05", "s09"),
        _place("isosceles_hospital", 380, -60, "hospital", 14, "s03", "s12"),
        _place("regular_hospital", 380, 40, "hospital", 14, "s03", "s12"),
        _place("gymnasium", 420, 140, "gymnasium", 12, "s11"),
        _place("cemetery", 470, 140, "cemetery", 40, "s11"),
        _place("asylum", -700, -220, "asylum", 14, "s02", "s18"),
        _place("barracks", 160, -420, "barracks", 20, "s02"),
        _place("manufactory", 520, -300, "manufactory", 8, "s10"),
        _place("city", -100, -50, "", 700, ),
        _place("hills", -100, 1050, "hills", 700, "s11", "s18"),
        _place("plain", -1600, -1200, "", 200, "s02"),
        _place("south", 0, -3000, "", 1000, "s04"),
        _place("remote", -2200, -1500, "remote", 30, "s02"),
    )}
    """Every place of bible § 3.3, by name (and Chromatistes's house of § 8, script/s08.md
    LR3: a gentleman's house, R 6, whose lots at x −306, y 144 to 160 are left out)."""

    _FOOTPRINT_MARGIN = 0.3
    _REGIONS = ("city", "hills", "plain", "south", "remote", "ranks", "chamber")

    @classmethod
    def place(cls, name: str) -> np.ndarray:
        """A place's center."""
        try:
            return cls.PLACES[name].center.copy()
        except KeyError:
            raise KeyError(f"no place {name!r}; places: {', '.join(cls.PLACES)}") from None

    @staticmethod
    def _covered(points: np.ndarray, margin: float, *, buildings_only: bool = False) -> np.ndarray:
        """Which points (x, y rows) lie in a special place's footprint grown by `margin`."""
        hit = np.zeros(len(points), bool)
        for p in Town.PLACES.values():
            c = p.center[:2]
            if p.name in Town._REGIONS or (buildings_only and not p.shape):
                continue
            if p.name == "market":
                hw, hh = 30.0 + margin, 20.0 + margin
                hit |= (np.abs(points[:, 0] - c[0]) < hw) & (np.abs(points[:, 1] - c[1]) < hh)
            elif p.name == "cemetery":
                hw, hh = p.size / 2 + margin, p.size * 0.375 + margin
                hit |= (np.abs(points[:, 0] - c[0]) < hw) & (np.abs(points[:, 1] - c[1]) < hh)
            elif p.shape == "barracks":
                for dx in (-1.3 * p.size, 1.3 * p.size):
                    hit |= np.hypot(points[:, 0] - c[0] - dx, points[:, 1] - c[1]) <= p.size + margin
            else:
                hit |= np.hypot(points[:, 0] - c[0], points[:, 1] - c[1]) <= p.size + margin
        return hit

    # lots
    @staticmethod
    @cache
    def _all_lots() -> np.ndarray:
        x0, y0, x1, y1 = Town.CITY
        ks = np.arange(np.ceil(x0 / Town.COLUMN), np.floor(x1 / Town.COLUMN) + 1)
        js = np.arange(np.ceil(y0 / Town.LOT), np.floor(y1 / Town.LOT) + 1)
        js = js[(js % Town.CROSS) != 0]
        X, Y = np.meshgrid(ks * Town.COLUMN, js * Town.LOT, indexing="ij")
        lots = np.column_stack([X.ravel(), Y.ravel()])
        keep = ~Town._covered(lots, Town.HOUSE_R + Town._FOOTPRINT_MARGIN)
        return lots[keep]

    @classmethod
    def lots(cls, rect: tuple[float, float, float, float]) -> list[np.ndarray]:
        """The centers of ordinary houses (R 3.5) that reach into a rectangle
        (x_min, y_min, x_max, y_max), deterministic from the grid."""
        x0, y0, x1, y1 = rect
        lots = cls._all_lots()
        R = cls.HOUSE_R
        inside = ((lots[:, 0] + R >= x0) & (lots[:, 0] - R <= x1)
                  & (lots[:, 1] + R >= y0) & (lots[:, 1] - R <= y1))
        return [np.array([x, y, 0.0]) for x, y in lots[inside]]

    @classmethod
    def street_points(cls, rect: tuple[float, float, float, float], n: int, *, seed: int = 0,
                      spacing: float = 1.0) -> list[tuple[np.ndarray, float]]:
        """Points on the streets' center lines inside a rectangle, each with its street's
        heading (script/s01.md LR2): the north-south streets at x = 18k + 9 and the east-west
        cross streets at y = 80j, at least `spacing` apart, clear of every special place's
        building, inside the city; so background figures stand and walk in streets, never
        through a house.

        Args:
            rect: (x_min, y_min, x_max, y_max).
            n: How many; fewer come back if the streets in `rect` hold fewer.
            seed: The seed (positions and which way along its street each one faces).
            spacing: The least distance between two points.

        Returns:
            (point, heading) pairs: NORTH or SOUTH on a north-south street, EAST or WEST on a
            cross street.
        """
        cx0, cy0, cx1, cy1 = cls.CITY
        x0, y0 = max(float(rect[0]), cx0), max(float(rect[1]), cy0)
        x1, y1 = min(float(rect[2]), cx1), min(float(rect[3]), cy1)
        if x1 <= x0 or y1 <= y0 or n <= 0:
            return []
        lines = []  # (vertical, fixed coordinate, lo, hi)
        k0 = int(np.ceil((x0 - cls.COLUMN / 2) / cls.COLUMN))
        k1 = int(np.floor((x1 - cls.COLUMN / 2) / cls.COLUMN))
        for k in range(k0, k1 + 1):
            lines.append((True, k * cls.COLUMN + cls.COLUMN / 2, y0, y1))
        step = cls.LOT * cls.CROSS
        for j in range(int(np.ceil(y0 / step)), int(np.floor(y1 / step)) + 1):
            lines.append((False, j * step, x0, x1))
        if not lines:
            return []
        lengths = np.array([hi - lo for _, _, lo, hi in lines])
        weights = lengths / lengths.sum()
        rng = np.random.default_rng(seed)
        chosen: list[np.ndarray] = []
        out: list[tuple[np.ndarray, float]] = []
        for _ in range(200 * int(n)):
            if len(out) >= n:
                break
            vertical, fixed, lo, hi = lines[int(rng.choice(len(lines), p=weights))]
            s = rng.uniform(lo, hi)
            q = np.array([fixed, s]) if vertical else np.array([s, fixed])
            if cls._covered(q[None, :], 1.0, buildings_only=True)[0]:
                continue
            if chosen and float(np.min(np.linalg.norm(np.array(chosen) - q, axis=1))) < spacing:
                continue
            flip = rng.random() < 0.5
            heading = (np.pi / 2 if not flip else -np.pi / 2) if vertical else (0.0 if not flip else np.pi)
            chosen.append(q)
            out.append((_p(q[0], q[1]), float(heading)))
        return out

    @classmethod
    def _places_in(cls, rect: tuple[float, float, float, float],
                   skip: Sequence[str]) -> list[Place]:
        x0, y0, x1, y1 = rect
        out = []
        for p in cls.PLACES.values():
            if not p.shape or p.name in skip:
                continue
            reach = p.size * (1.0 if p.shape not in ("barracks",) else 2.3)
            cx, cy = p.center[:2]
            if cx + reach >= x0 and cx - reach <= x1 and cy + reach >= y0 and cy - reach <= y1:
                out.append(p)
        return out

    @classmethod
    def building(cls, name: str) -> m.VGroup:
        """The building of a named place."""
        p = cls.PLACES[name]
        if not p.shape:
            raise ValueError(f"place {name!r} has no building")
        return building(p.shape, p.center, R=p.size)

    @classmethod
    def build(cls, rect: tuple[float, float, float, float], *, detail: str = "full",
              skip: Sequence[str] = ()) -> m.VGroup:
        """The town inside a rectangle (x_min, y_min, x_max, y_max).

        Args:
            rect: The rectangle, in world units.
            detail: "full", every house a `House` and every building its own group;
                "plan", every house (the Square's, his neighbors', and the ordinary ones) in
                three combined paths, all roofs, all walls with their door gaps and the Men's
                doors' jambs, and the Women's doors' jambs (`.women_doors`), three leaves for
                any number of houses, and the other buildings as groups;
                "blocks", block outlines for CITY width.
            skip: Place names to leave out (a place drawn on its own, not twice).

        Returns:
            The group; `.places` holds the named places' buildings in it by name (in "plan"
            only those that are not houses), and in "plan" `.women_doors` the Women's doors.
        """
        st = _style()
        if detail == "full":
            g = Sketch(*(House(c) for c in cls.lots(rect)))
            g.places = {}
            for p in cls._places_in(rect, skip):
                b = building(p.shape, p.center, R=p.size)
                g.add(b)
                g.places[p.name] = b
            g.sight_static = True
            return g
        if detail == "plan":
            houses = [(c, cls.HOUSE_R) for c in cls.lots(rect)]
            others = []
            for p in cls._places_in(rect, skip):
                if p.shape in ("house", "square_house"):
                    houses.append((p.center, p.size))
                else:
                    others.append(p)
            roof_path, wall_path = Lines([], role="roof"), Lines([], role="wall")
            women_path = Lines([], role="wall")
            if houses:
                rp, wp, jp = _houses_points(np.array([h[0] for h in houses]),
                                            np.array([h[1] for h in houses]))
                roof_path.set_points(rp)
                wall_path.set_points(wp)
                women_path.set_points(jp)
            g = Sketch(roof_path, wall_path, women_path)
            g.women_doors = women_path
            g.places = {}
            for p in others:
                b = building(p.shape, p.center, R=p.size)
                g.add(b)
                g.places[p.name] = b
            g.sight_static = True
            g.set_z_index(st.Z.INANIMATE)
            return g
        if detail == "blocks":
            return cls._blocks(rect, skip)
        raise ValueError(f"unknown detail {detail!r}: full, plan or blocks")

    @classmethod
    def _blocks(cls, rect: tuple[float, float, float, float], skip: Sequence[str]) -> Sketch:
        st = _style()
        lots = cls.lots(rect)
        R = cls.HOUSE_R
        hw = R * np.sin(2 * np.pi / 5)
        cols: dict[float, list[float]] = {}
        for c in lots:
            cols.setdefault(float(c[0]), []).append(float(c[1]))
        rects = []
        for x, ys in cols.items():
            ys = sorted(ys)
            run = [ys[0]]
            for y in ys[1:] + [None]:
                if y is not None and abs(y - run[-1] - cls.LOT) < 1e-6:
                    run.append(y)
                    continue
                bottom, top = run[0] - R * np.cos(np.pi / 5), run[-1] + R
                rects.append([_p(x - hw, bottom), _p(x - hw, top), _p(x + hw, top),
                              _p(x + hw, bottom), _p(x - hw, bottom)])
                if y is not None:
                    run = [y]
        g = Sketch(Lines(rects, role="wall"))
        g.places = {}
        for p in cls._places_in(rect, skip):
            if p.shape in ("house", "square_house"):
                v = _pentagon(p.size) + p.center
                g.add(Lines([[*v, v[0]]], role="wall"))
            elif p.shape not in ("ranks", "cemetery", "hills", "remote"):
                b = building(p.shape, p.center, R=p.size)
                g.add(b)
                g.places[p.name] = b
        g.sight_static = True
        g.set_z_index(st.Z.INANIMATE)
        return g


def _houses_points(centers: np.ndarray, radii: np.ndarray
                   ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cubic control points of many houses' roofs, walls (with the Men's doors' jambs), and
    Women's doors' jambs, all at once: the combined paths of a "plan"."""
    c = np.asarray(centers, float).reshape(-1, 3)
    R = np.asarray(radii, float).reshape(-1, 1, 1)
    v = _pentagon(1.0)[None] * R + c[:, None, :]                   # (N, 5, 3): N W SW SE E
    N_, W, SW, SE, E = (v[:, i] for i in range(5))
    lw = np.linalg.norm(SW - W, axis=1)[:, None]
    le = np.linalg.norm(SE - E, axis=1)[:, None]
    ma, mb = W + (0.5 - 0.7 / lw) * (SW - W), W + (0.5 + 0.7 / lw) * (SW - W)
    wa, wb = E + (1 / 3 - 0.2 / le) * (SE - E), E + (1 / 3 + 0.2 / le) * (SE - E)

    def jamb(a: np.ndarray, b: np.ndarray, at: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        d = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
        n = np.stack([-d[:, 1], d[:, 0], np.zeros(len(d))], axis=1)
        return at - n * 0.06, at + n * 0.06

    thirds = np.array([0.0, 1 / 3, 2 / 3, 1.0])[None, None, :, None]

    def cubics(pairs: list[tuple[np.ndarray, np.ndarray]]) -> np.ndarray:
        a = np.stack([q[0] for q in pairs], axis=1)                 # (N, k, 3)
        b = np.stack([q[1] for q in pairs], axis=1)
        return (a[:, :, None, :] + thirds * (b - a)[:, :, None, :]).reshape(-1, 3)

    roofs = cubics([(W, N_), (N_, E)])
    walls = cubics([(W, ma), (mb, SW), (SW, SE), (SE, wb), (wa, E), jamb(W, SW, ma),
                    jamb(W, SW, mb)])
    women = cubics([jamb(E, SE, wa), jamb(E, SE, wb)])
    return roofs, walls, women


def _house_lines(center: np.ndarray, R: float) -> tuple[list, list]:
    """A house's roof and walls (with jambs) as polylines, for combined plans."""
    c = _v3(center)
    N, W, SW, SE, E = _pentagon(R) + c
    lw, le = np.linalg.norm(SW - W), np.linalg.norm(SE - E)
    ma, mb = W + (0.5 - 0.7 / lw) * (SW - W), W + (0.5 + 0.7 / lw) * (SW - W)
    wa, wb = E + (1 / 3 - 0.2 / le) * (SE - E), E + (1 / 3 + 0.2 / le) * (SE - E)
    roofs = [[W, N, E]]
    walls = [[W, ma], [mb, SW, SE, wb], [wa, E],
             _jamb(W, SW, ma), _jamb(W, SW, mb), _jamb(E, SE, wa), _jamb(E, SE, wb)]
    return roofs, walls


TOWN: Town = Town()
"""The one town map of the film."""


# ── trees ───────────────────────────────────────────────────────────────────────────────


class Tree(Sketch):
    """A tree of the open country (§ 2; bible § 3.4): a trunk running due North-South,
    branches angled 35° off it toward the North on both sides, shortening toward the top, a
    herringbone that is itself a compass. `STONE`, no glow.

    Family: [0] trunk, [1] branches.
    """

    sight_static = True


def tree(base: np.ndarray, *, height: float = 3.0, branches: int = 6, seed: int = 0) -> m.VGroup:
    """A tree whose trunk runs North from `base` (bible § 3.4).

    Args:
        base: The South end of the trunk.
        height: The trunk's length, 2 to 5 u.
        branches: Pairs of branches.
        seed: Varies the branches' lengths and places a little.
    """
    st = _style()
    rng = np.random.default_rng(seed)
    b = _v3(base)
    top = b + _p(0, height)
    k = max(1, int(branches))
    ang = np.deg2rad(35.0)
    lines = []
    for i in range(k):
        f = 0.18 + 0.72 * (i / max(1, k - 1))
        y = height * (f + rng.uniform(-0.03, 0.03))
        length = height * (0.42 - 0.30 * i / max(1, k - 1)) * rng.uniform(0.9, 1.1)
        root = b + _p(0, y)
        for side in (-1, 1):
            lines.append([root, root + length * np.array([side * np.sin(ang), np.cos(ang), 0])])
    t = Tree(Lines([[b, top]], role="trunk"), Lines(lines, role="branch"))
    t.set_z_index(st.Z.INANIMATE)
    return t


# ── rain ────────────────────────────────────────────────────────────────────────────────


class Rain(m.VMobject):
    """Rain from the North (§ 2; bible § 3.4): streaks 0.5 u long falling due South at 9 u/s
    in `STONE` at 0.45, 1.2 px, about one streak per 2 u² of view, all in one path. A streak
    that reaches a blocker's roof ends there, and new streaks do not start inside a house or
    in the few units just South of it, so the ground there stays dry.

    `start()` adds the updater (a flow); `stop()` removes it; `begin()` and `end()` do either
    as a cue's animation.

    Args:
        area: The rectangle it falls in, (x_min, y_min, x_max, y_max); None fills the camera
            frame's present area each frame (give `frame`, or add it to a `FlatScene`, which
            gives it the camera's frame).
        density: Streaks per square unit.
        speed: Fall speed, units per second.
        length: Streak length, units.
        blockers: Houses (anything with `vertices()`) whose roofs stop it.
        seed: The streaks' seed.
        frame: The camera frame, for `area=None`.
    """

    sight_static = True
    DRY = 3.0
    OPACITY = 0.45
    shared = m.VMobject.shared | {"frame", "_blockers"}

    def __init__(self, *, area: tuple[float, float, float, float] | None = None,
                 density: float = 0.5, speed: float = 9.0, length: float = 0.5,
                 blockers: Sequence[Any] = (), seed: int = 0,
                 frame: m.Mobject | None = None) -> None:
        super().__init__()
        st = _style()
        self.area = area
        self.density = float(density)
        self.speed = float(speed)
        self.length = float(length)
        self.frame = frame
        self.rng = np.random.default_rng(seed)
        self._blockers = [np.asarray(b.vertices(), float)[:, :2] for b in blockers]
        self._front: float | None = None
        self._draining = False
        self._alloc: tuple[float, float] = (0.0, 0.0)
        self.set_fill(opacity=0)
        self.set_stroke(st.STONE, width=st.shot().sw(1.2), opacity=self.OPACITY)
        self.set_z_index(st.Z.RAIN)
        self._seed_streaks(self._area_now(), full=True)
        self._draw(self._area_now())

    def seen(self) -> Sightable:
        """Nothing: rain is not seen as lines in the strip."""
        from flatland import sight

        return sight.Sightable.empty()

    def restroke(self, shot: Shot | None = None) -> Rain:
        """Set the streaks' width for a shot (1.2 px)."""
        st = _style()
        shot = shot or st.shot()
        self.set_stroke(width=shot.sw(1.2))
        return self

    # geometry
    def _area_now(self) -> tuple[float, float, float, float]:
        if self.area is not None:
            return tuple(float(a) for a in self.area)  # type: ignore[return-value]
        st = _style()
        if self.frame is not None:
            c = np.asarray(self.frame.get_center(), float)
            w, h = float(self.frame.width), float(self.frame.height)
        else:
            shot = st.shot()
            w, h = shot.width, shot.height
            c = (np.mean([b.mean(axis=0) for b in self._blockers], axis=0)
                 if self._blockers else np.zeros(2))
        margin = self.length + 0.5
        return (c[0] - w / 2 - margin, c[1] - h / 2 - margin,
                c[0] + w / 2 + margin, c[1] + h / 2 + margin)

    def _roof_below(self, x: np.ndarray, y_top: np.ndarray) -> np.ndarray:
        """For streaks at x starting at y_top, the height of the first roof below (or −inf)."""
        floor = np.full(len(x), -np.inf)
        for poly in self._blockers:
            xmin, xmax = poly[:, 0].min(), poly[:, 0].max()
            inside = (x > xmin) & (x < xmax)
            if not inside.any():
                continue
            top = np.full(len(x), -np.inf)
            k = len(poly)
            for i in range(k):
                a, b = poly[i], poly[(i + 1) % k]
                if abs(b[0] - a[0]) < 1e-12:
                    continue
                t = (x - a[0]) / (b[0] - a[0])
                ok = (t >= 0) & (t <= 1)
                top = np.where(ok, np.maximum(top, a[1] + t * (b[1] - a[1])), top)
            cand = inside & (top <= y_top + 1e-9)
            floor = np.where(cand, np.maximum(floor, top), floor)
        return floor

    def _blocked(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """Inside a house or in its dry patch just South of it."""
        bad = np.zeros(len(x), bool)
        for poly in self._blockers:
            xmin, xmax = poly[:, 0].min(), poly[:, 0].max()
            ymin, ymax = poly[:, 1].min(), poly[:, 1].max()
            bad |= (x > xmin) & (x < xmax) & (y > ymin - self.DRY) & (y < ymax)
        return bad

    def _spawn(self, k: int, area: tuple[float, float, float, float],
               north_of: float | None = None) -> tuple[np.ndarray, np.ndarray]:
        """New streaks, uniform over the area (North of a sweeping front, and then also in
        the band above the area that feeds it), never in a house or its dry patch."""
        x0, y0, x1, y1 = area
        lo = y0 if north_of is None else max(y0, north_of)
        hi = y1 if north_of is None else y1 + (y1 - y0)
        xs = self.rng.uniform(x0, x1, k)
        ys = self.rng.uniform(lo, hi, k)
        for _ in range(6):
            bad = self._blocked(xs, ys)
            if not bad.any():
                break
            n = int(bad.sum())
            xs[bad] = self.rng.uniform(x0, x1, n)
            ys[bad] = self.rng.uniform(lo, hi, n)
        return xs, ys

    def _entries(self, x: np.ndarray, below: np.ndarray,
                 area: tuple[float, float, float, float]) -> np.ndarray:
        """Where streaks at x come back in after leaving at height `below`: the lowest entry
        above `below` of the column they are in, namely the top of the area or the lower edge
        of the dry patch under a house over x (never inside a house or a dry patch, and,
        while the rain sweeps in, never South of its front). Re-entering where it left keeps
        each stretch of a column as full as the rest, so the rain stays even."""
        x0, y0, x1, y1 = area
        cands = [np.full(len(x), y1)]
        for poly in self._blockers:
            xmin, xmax = poly[:, 0].min(), poly[:, 0].max()
            e = np.full(len(x), poly[:, 1].min() - self.DRY)
            cands.append(np.where((x > xmin) & (x < xmax), e, np.inf))
        C = np.stack(cands, axis=1)                                  # (k, 1 + blockers)
        ok = C > below[:, None] + 1e-9
        if self._front is not None:
            ok &= C >= self._front
        ok[:, 1:] &= ~self._blocked(np.repeat(x, C.shape[1] - 1),
                                    C[:, 1:].ravel()).reshape(len(x), -1)
        C = np.where(ok, C, np.inf)
        entry = C.min(axis=1)
        return np.where(np.isfinite(entry), entry, y1)

    def _seed_streaks(self, area: tuple[float, float, float, float], *, full: bool) -> None:
        x0, y0, x1, y1 = area
        n = max(1, int(round(self.density * (x1 - x0) * (y1 - y0))))
        self._alloc = (x1 - x0, y1 - y0)
        xs, ys = self._spawn(n, area)
        self.x = xs
        self.head = ys
        self.top = ys + self.length if full else ys.copy()
        self.floor = self._roof_below(xs, self.top)

    def _draw(self, area: tuple[float, float, float, float]) -> None:
        lo = np.maximum(self.head, self.floor)
        hi = np.minimum(self.head + self.length, self.top)
        show = hi > lo + 1e-6
        x0, y0, x1, y1 = area
        show &= (self.x >= x0) & (self.x <= x1)
        k = int(show.sum())
        if k == 0:
            self.clear_points()
            return
        thirds = np.array([0.0, 1 / 3, 2 / 3, 1.0])
        xs = np.repeat(self.x[show], 4)
        ys = (lo[show][:, None] + thirds[None, :] * (hi[show] - lo[show])[:, None]).ravel()
        self.set_points(np.column_stack([xs, ys, np.zeros(len(xs))]))

    def clear_points(self) -> None:
        """Hide every streak (the path keeps no points)."""
        self.set_points(np.zeros((0, 3)))

    def _advance(self, dt: float) -> None:
        area = self._area_now()
        x0, y0, x1, y1 = area
        w, h = x1 - x0, y1 - y0
        if w > 1.2 * self._alloc[0] or h > 1.2 * self._alloc[1]:
            self._seed_streaks(area, full=True)
        self.head = self.head - self.speed * dt
        if self._front is not None:
            self._front -= self.speed * dt
            if self._front <= y0 - self.length:
                self._front = None
        # streaks left behind by a pan, absorbed by a roof, or fallen out come back in
        upper = y1 + self.length + (h if self._front is not None else 0.0)
        done = (self.head + self.length < self.floor) | (self.head + self.length < y0)
        done |= (self.head > upper) | (self.x < x0) | (self.x > x1)
        if done.any():
            k = int(done.sum())
            if self._draining:
                self.head[done] = -np.inf
                self.top[done] = -np.inf
                self.x[done] = 0.5 * (x0 + x1)
            else:
                lost = done & ((self.x < x0) | (self.x > x1) | (self.head > upper))
                died = np.where(self.head + self.length < self.floor, self.floor, y0)
                xs = self.x[done] + self.rng.uniform(-1.0, 1.0, k)  # a little mixing
                xs = x0 + np.mod(xs - x0, w)
                xs[lost[done]] = self.rng.uniform(x0, x1, int(lost.sum()))
                below = np.where(lost[done], -np.inf, died[done])
                ys = self._entries(xs, below, area)
                self.x[done] = xs
                self.head[done] = ys
                self.top[done] = ys  # a new streak grows in from where it comes in
                self.floor[done] = self._roof_below(xs, ys)
        self._draw(area)
        if self._draining and not np.isfinite(self.head).any():
            self.clear_updaters()
            self.clear_points()

    def start(self, *, sweep: bool = False) -> Rain:
        """Let it rain: add the falling updater (a flow).

        Args:
            sweep: Begin with the rain sweeping down from the top of its area at the fall
                speed (§ 2: rain arrives "at stated intervals").
        """
        area = self._area_now()
        self._draining = False
        if sweep:  # the streaks start in a band one area tall above the area, and fall in
            x0, y0, x1, y1 = area
            self._front = y1
            xs, ys = self._spawn(len(self.x), (x0, y1, x1, y1 + (y1 - y0)))
            self.x, self.head, self.top = xs, ys, ys + self.length
            self.floor = self._roof_below(xs, self.top)
        self.clear_updaters()

        @flow
        def fall(mob: m.Mobject, dt: float) -> None:
            self._advance(dt)

        self.add_updater(fall)
        self._draw(area)
        return self

    def stop(self, *, drain: bool = False) -> Rain:
        """Stop the rain.

        Args:
            drain: Let the streaks in the air fall out of view first (the updater removes
                itself when the last is gone); otherwise they vanish at once.
        """
        if drain and self.updaters:
            self._draining = True
            return self
        self.clear_updaters()
        self.clear_points()
        return self

    def begin(self, *, sweep: bool = True, run_time: float = 0.1) -> m.Animation:
        """The rain begins on a cue (script/s02.md LR4): a short animation that starts it
        (`start(sweep=sweep)`) as it begins. Until then the rain shows nothing (its streaks
        are hidden now), so a rain added before its cue does not hang still in the air. An
        *updater*: it starts the rain's updater, so the play runs frame by frame from there.

        Args:
            sweep: The rain sweeps down from the top of its area (§ 2's onset).
            run_time: The animation's length; the rain goes on after it.
        """
        self.set_stroke(opacity=0.0)
        begun: list[bool] = []

        def act(mob: m.Mobject, alpha: float) -> None:
            if not begun:
                begun.append(True)
                self.set_stroke(opacity=self.OPACITY)
                self.start(sweep=sweep)

        return m.UpdateFromAlphaFunc(self, act, run_time=run_time)

    def end(self, *, drain: bool = True, run_time: float = 0.1) -> m.Animation:
        """The rain ends on a cue: a short animation that stops it (`stop(drain=drain)`) as it
        begins; with `drain` the last streaks fall out of view."""
        ended: list[bool] = []

        def act(mob: m.Mobject, alpha: float) -> None:
            if not ended:
                ended.append(True)
                self.stop(drain=drain)

        return m.UpdateFromAlphaFunc(self, act, run_time=run_time)


# ── the compass, fog, the South ─────────────────────────────────────────────────────────


def compass(*, size: float = 1.0) -> m.VGroup:
    """The book's compass (p. 87; bible § 3.4), for the screen layer: a vertical `STONE`
    line with *N* above and *S* below, crossed a third of the way down by a short bar with
    *W* and *E*, italic letters. It is laid out in screen units (the 8-unit frame) in the top
    right corner, 0.5 u from both edges.

    Args:
        size: The vertical line's length, in screen units.
    """
    st = _style()
    shot = st.Shot(8.0 * 16 / 9)
    s = float(size)
    letter = max(30.0, 40.0 * s)
    top, bottom = _p(0, s / 2), _p(0, -s / 2)
    bar_y = s / 2 - s / 3
    lines = Lines([[top, bottom], [_p(-s / 4, bar_y), _p(s / 4, bar_y)]], role="diagram",
                  shot=shot)
    gap = 0.08 * max(s, 0.6)
    n = st.text("N", letter, italic=True, color=st.STONE, shot=shot)
    n.next_to(top, m.UP, buff=gap)
    so = st.text("S", letter, italic=True, color=st.STONE, shot=shot)
    so.next_to(bottom, m.DOWN, buff=gap)
    w = st.text("W", letter, italic=True, color=st.STONE, shot=shot)
    w.next_to(_p(-s / 4, bar_y), m.LEFT, buff=gap)
    e = st.text("E", letter, italic=True, color=st.STONE, shot=shot)
    e.next_to(_p(s / 4, bar_y), m.RIGHT, buff=gap)
    g = Sketch(lines, n, so, w, e)
    g._unseen = True
    right = max(float(e.get_right()[0]), 0.0)
    g.shift(_p(8.0 * 16 / 9 / 2 - 0.5 - right, 4.0 - 0.5 - float(n.get_top()[1])))
    g.set_z_index(st.Z.HUD)
    return g


def _periodic_noise(h: int, w: int, rng: np.random.Generator, scale_px: float) -> np.ndarray:
    """Smooth noise that tiles: white noise low-passed in Fourier space, from 0 to 1."""
    white = rng.standard_normal((h, w))
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    filt = np.exp(-((fx**2 + fy**2) * (np.pi * scale_px) ** 2))
    f = np.real(np.fft.ifft2(np.fft.fft2(white) * filt))
    f -= f.min()
    return f / max(f.max(), 1e-12)


class FogWash(m.ImageMobject):
    """Fog in the plan view (§ 6; bible § 3.4): a tiling noise image tinted `FOG`, at an
    average opacity of 0.06 to 0.12, drifting West at 0.15 u/s. Only for when the text turns
    to fog (§ 6, § 9; § 16 has none indoors).

    The image covers `area` and no more, so a diagram's wash ends at its area's edges
    (s06.006's band, s06.018's triangle, s06.019b's pentagon, s06.047's seminary room). A
    `drift` widens it eastward, when it is written, by just what that drift needs, from the
    noise's own continuation (the noise tiles), so a drifting wash never uncovers its area;
    while it drifts, what has moved west of the area shows there (a drifting wash should
    cover the frame, as s06.007's does).

    Args:
        area: The rectangle to cover, (x_min, y_min, x_max, y_max).
        opacity: The average opacity.
        seed: The noise's seed.
        margin: How far the image reaches east of `area` from the start (`MARGIN`, 0, when
            None); `drift` widens it as it needs either way.
    """

    _unseen = True
    MARGIN = 0.0
    BANDS = 8

    def __init__(self, area: tuple[float, float, float, float], *, opacity: float = 0.08,
                 seed: int = 6, margin: float | None = None) -> None:
        st = _style()
        x0, y0, x1, y1 = (float(a) for a in area)
        self.margin = self.MARGIN if margin is None else max(0.0, float(margin))
        x1e = x1 + self.margin
        w_u, h_u = x1e - x0, y1 - y0
        ppu = min(8.0, 1400.0 / w_u, 800.0 / h_u)
        w, h = max(16, int(w_u * ppu)), max(16, int(h_u * ppu))
        rng = np.random.default_rng(seed)
        n = 0.65 * _periodic_noise(h, w, rng, 5.0 * ppu) + 0.35 * _periodic_noise(h, w, rng, 1.8 * ppu)
        n = (n - n.min()) / max(np.ptp(n), 1e-12)
        a = 0.25 + 0.75 * n ** 1.3
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        rgba[..., :3] = (np.array(m.ManimColor(st.FOG).to_rgb()) * 255).astype(np.uint8)
        rgba[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
        super().__init__(rgba, scale_to_resolution=1080)
        self.stretch(w_u / self.width, 0)
        self.stretch(h_u / self.height, 1)
        self.move_to(_p((x0 + x1e) / 2, (y0 + y1) / 2))
        self.mean_alpha = float(a.mean())
        self._tile = rgba  # tiles across its width: a wider image repeats it seamlessly
        self._rgba = rgba  # the pixels shown
        self._upc = w_u / w  # units per pixel column
        self._cols = (0, w)  # the columns shown, numbered along the tiling; 0 at x_min
        self._drifted = 0.0  # how far the drifts written so far carry it in x
        self._area = (x0, y0, x1, y1)
        self._opacity = float(opacity) / self.mean_alpha
        self.set_opacity(self._opacity)
        self.set_z_index(st.Z.FOG)

    def _reach(self, lo: float, hi: float) -> None:
        """Widen the image at once so that it spans x from `lo` to `hi`, measured from where
        its column 0 lies now (it is never narrowed)."""
        c0, c1 = self._cols
        n0 = min(c0, int(np.floor(lo / self._upc + 1e-9)))
        n1 = max(c1, int(np.ceil(hi / self._upc - 1e-9)))
        if (n0, n1) == (c0, c1):
            return
        x_col0 = float(self.get_left()[0]) - c0 * self._upc
        y_mid = float(self.get_center()[1])
        pixels = np.ascontiguousarray(self._tile[:, np.arange(n0, n1) % self._tile.shape[1]])
        pixels.flags.writeable = False
        self.paint = self.paint.but(texture=pixels)
        self.stretch((n1 - n0) / (c1 - c0), 0)
        self.move_to(_p(x_col0 + 0.5 * (n0 + n1) * self._upc, y_mid))
        self._cols, self._rgba = (n0, n1), pixels

    def drift(self, duration: float, *, velocity: np.ndarray | None = None) -> m.Animation:
        """Drift for `duration` seconds (default West at 0.15 u/s): a pure tween. The image is
        widened now, if it must be, so its area stays covered to the drift's end."""
        v = _p(-0.15, 0.0) if velocity is None else _v3(velocity)
        x0, _, x1, _ = self._area
        d0 = self._drifted
        d1 = d0 + float(v[0]) * float(duration)
        # the area, measured from the image's column 0, runs from -d to (x1 - x0) - d
        self._reach(min(-d0, -d1), max(x1 - x0 - d0, x1 - x0 - d1))
        self._drifted = d1
        return self.animate(run_time=duration, rate_func=m.linear).shift(v * duration)

    def roll_in(self, *, run_time: float = 3.0) -> m.Animation:
        """The wash arrives from its area's edges inward (script/s06.md LR4; bible § 14's "Fog
        rolls in from the frame's edges"): a front moves from the nearest edge to the
        deepest point and the fog grows in behind it. Pure tweens: eight bands of the image by
        distance from the edge (soft, so no seam shows) fade in one after another and hand
        over to the wash itself at the end. The wash is hidden now, so add it before or let
        the play bring it; do not drift it in the same play.

        Args:
            run_time: Seconds.
        """
        st = _style()
        x0, y0, x1, y1 = self._area
        h = self._rgba.shape[0]
        c0, c1 = self._cols
        xs = (np.arange(c0, c1) + 0.5) * self._upc  # from column 0, where x_min was at first
        ys = y1 - (np.arange(h) + 0.5) * (y1 - y0) / h
        drifted = self._drifted  # the area runs from -drifted to (x1 - x0) - drifted there
        dx = np.minimum(xs + drifted, (x1 - x0 - drifted) - xs)[None, :]
        dy = np.minimum(ys - y0, y1 - ys)[:, None]
        d = np.clip(np.minimum(dx, dy), 0.0, None)
        d = d / max(float(d.max()), 1e-9)
        k_n = self.BANDS
        T = max(float(run_time), 1e-3)
        hand = min(0.3, 0.15 * T)
        t_in = T - hand
        target = self._opacity
        self.set_opacity(0.0)
        anims: list[m.Animation] = []
        for k in range(k_n):
            weight = np.clip(1.0 - np.abs(d * (k_n - 1) - k), 0.0, 1.0)
            if not (weight > 0).any():
                continue
            rgba = self._rgba.copy()
            rgba[..., 3] = np.round(self._rgba[..., 3] * weight).astype(np.uint8)
            band = m.ImageMobject(rgba, scale_to_resolution=1080)
            band.stretch(float(self.width) / float(band.width), 0)
            band.stretch(float(self.height) / float(band.height), 1)
            band.move_to(self.get_center())
            band.set_opacity(0.0)
            band.set_z_index(st.Z.FOG)
            s0 = 0.7 * t_in * k / (k_n - 1)
            s1 = s0 + 0.3 * t_in
            times = [0.0, s0 / T, s1 / T, t_in / T, 1.0]
            anims.append(m.Transform(
                band, keys=(_with_opacity(0.0), _with_opacity(0.0), _with_opacity(target),
                            _with_opacity(target), _with_opacity(0.0)),
                run_time=T, rate_func=_keyed(times), remover=True))
        anims.append(m.Transform(
            self, keys=(_with_opacity(0.0), _with_opacity(0.0), _with_opacity(target)),
            run_time=T, rate_func=_keyed([0.0, t_in / T, 1.0])))
        return m.AnimationGroup(*anims)


def _with_opacity(value: float) -> Callable[[m.Mobject], m.Mobject]:
    def key(mob: m.Mobject) -> m.Mobject:
        return mob.set_opacity(value)

    return key


def south_field(area: tuple[float, float, float, float], *, spacing: float = 2.0,
                gain: float = 1.0) -> m.VGroup:
    """A faint field of `STONE` arrows pointing South (§ 2's slight attraction), one path
    per row, rows from North to South (so `FadeIn(field, lag_ratio=...)` sweeps South).

    Args:
        area: The rectangle to fill, (x_min, y_min, x_max, y_max).
        spacing: The distance between arrows, in units.
        gain: How much longer the arrows are at the bottom of `area` than at its top,
            lengthening evenly between ("where the force of gravitation is greater", § 4;
            script/s04.md #21).
    """
    st = _style()
    x0, y0, x1, y1 = (float(a) for a in area)
    s = float(spacing)
    shaft0, head = 0.45 * s, 0.12 * s
    rows = Sketch()
    ys = np.arange(y1 - s / 2, y0, -s)
    for j, y in enumerate(ys):
        off = s / 2 if j % 2 else 0.0
        f = 1.0 + (float(gain) - 1.0) * (y1 - y) / max(y1 - y0, 1e-9)
        shaft = shaft0 * f
        arrows = []
        for x in np.arange(x0 + s / 2 + off, x1, s):
            tip = _p(x, y - shaft / 2)
            arrows.append([_p(x, y + shaft / 2), tip])
            arrows.append([tip + head * np.array([-np.sin(0.5), np.cos(0.5), 0]), tip,
                           tip + head * np.array([np.sin(0.5), np.cos(0.5), 0])])
        if arrows:
            rows.add(Lines(arrows, role="partition", opacity=0.35))
    rows._unseen = True
    rows.set_z_index(st.Z.UNDER)
    return rows


# ── the half-hour glass ─────────────────────────────────────────────────────────────────


class HourGlass(Sketch):
    """The half-hour glass of § 15, in plan: two triangular bulbs meeting at a neck along
    the North-South line. Sand settles South, so it falls from the North bulb to the South
    one; `turn()` turns the glass "Northward" (a half turn) and the sand settles again.

    Family: [0] glass, [1] North sand, [2] South sand, [3] stream (only while running).

    Args:
        at: The glass's center.
        size: Its length North to South, in units.
        top: The share of the sand in the North (upper) bulb at the start: 1 full (§ 15
            about a third, § 16 onward 0; script/s15.md #5).
    """

    sight_static = True

    def __init__(self, at: np.ndarray, *, size: float = 0.8, top: float = 1.0) -> None:
        super().__init__()
        st = _style()
        self.size = float(size)
        self.h = self.size / 2
        self.w = 0.62 * self.size
        self.g = 0.03 * self.size  # neck half-length
        self.e = 0.018 * self.size  # neck half-width
        c = _v3(at)
        h, w, g, e = self.h, self.w, self.g, self.e
        glass = Lines([[c + _p(-e, g), c + _p(-w / 2, h), c + _p(w / 2, h), c + _p(e, g),
                        c + _p(e, -g), c + _p(w / 2, -h), c + _p(-w / 2, -h), c + _p(-e, -g),
                        c + _p(-e, g)]], role="partition")
        glass.joint_type = m.LineJointType.ROUND
        self.amount_north = float(np.clip(top, 0.0, 1.0))
        north = self._sand(c, "north", self.amount_north)
        south = self._sand(c, "south", 1.0 - self.amount_north)
        stream = Lines([[c + _p(0, -g), c + _p(0, -h + 0.05 * h)]], role="partition", opacity=0.0)
        self.add(glass, north, south, stream)
        self.north_sand, self.south_sand, self.stream = north, south, stream
        self._flowing: Callable[..., None] | None = None
        self.set_z_index(st.Z.INANIMATE)

    def _sand_points(self, c: np.ndarray, bulb: str, amount: float) -> list[np.ndarray]:
        h, w, g, e = self.h, self.w, self.g, self.e
        inset = 0.02 * self.size
        a = float(np.clip(amount, 0.0, 1.0))
        hw = lambda y: (w / 2 - inset) * (abs(y) - g) / (h - g) + e  # noqa: E731
        # vertex orders chosen so that a half turn carries each bulb's order onto the
        # other's: the settling after `turn` then never crosses its corners
        if bulb == "north":  # settled against the neck, its surface on the North side
            s = (h - g) * np.sqrt(a)
            y = g + s
            return [c + _p(hw(y), y), c + _p(-hw(y), y), c + _p(-e, g), c + _p(e, g)]
        q = (h - g) * (1 - np.sqrt(max(0.0, 1 - a)))  # piled from the South end up
        y = -h + inset + q * (h - g - inset) / (h - g)
        return [c + _p(-hw(-h + inset), -h + inset), c + _p(hw(-h + inset), -h + inset),
                c + _p(hw(y), y), c + _p(-hw(y), y)]

    def _sand(self, c: np.ndarray, bulb: str, amount: float) -> m.VMobject:
        st = _style()
        pts = self._sand_points(c, bulb, amount)
        mob = m.VMobject()
        mob.set_points_as_corners([*pts, pts[0]])
        mob.set_fill(st.STONE, opacity=0.55).set_stroke(width=0, opacity=0)
        return mob

    def _center(self) -> np.ndarray:
        pts = self[0].points
        return (pts.max(axis=0) + pts.min(axis=0)) / 2

    def neck(self) -> np.ndarray:
        """The neck, where the sand falls through (the glass's center)."""
        return self._center()

    def _set_sand(self, c: np.ndarray, amount: float) -> None:
        self.amount_north = float(amount)
        n = self._sand_points(c, "north", amount)
        s = self._sand_points(c, "south", 1.0 - amount)
        self.north_sand.set_points_as_corners([*n, n[0]])
        self.south_sand.set_points_as_corners([*s, s[0]])

    def _aim_stream(self, c: np.ndarray) -> None:
        h, g = self.h, self.g
        self.stream.set_points(_segments_to_points([[c + _p(0, -g), c + _p(0, -h + 0.05 * h)]]))

    def run(self, duration: float, *, fraction: float = 1.0) -> m.Animation:
        """Let sand fall South for `duration` seconds: `fraction` of what is in the North bulb
        runs out, at a steady rate (a pure tween)."""
        c = self._center()
        a0 = self.amount_north
        a1 = a0 * (1 - float(np.clip(fraction, 0.0, 1.0)))
        self.amount_north = a1

        def north_rate(t: float) -> float:
            s0, s1 = np.sqrt(a0), np.sqrt(a1)
            if abs(s1 - s0) < 1e-12:
                return t
            return float((np.sqrt(a0 - (a0 - a1) * t) - s0) / (s1 - s0))

        def south_rate(t: float) -> float:
            b0, b1 = 1 - a0, 1 - a1
            q0, q1 = 1 - np.sqrt(1 - b0), 1 - np.sqrt(1 - b1)
            if abs(q1 - q0) < 1e-12:
                return t
            b = b0 + (b1 - b0) * t
            return float((1 - np.sqrt(max(0.0, 1 - b)) - q0) / (q1 - q0))

        def stream_rate(t: float) -> float:
            return float(np.clip(min(t, 1 - t) / 0.08, 0.0, 1.0))

        north_t = self._sand(c, "north", a1)
        south_t = self._sand(c, "south", 1 - a1)
        self._aim_stream(c)
        return m.AnimationGroup(
            m.Transform(self.north_sand, north_t, rate_func=north_rate, run_time=duration),
            m.Transform(self.south_sand, south_t, rate_func=south_rate, run_time=duration),
            self.stream.animate(rate_func=stream_rate, run_time=duration).set_stroke(opacity=0.8),
        )

    def flow(self, seconds: float, *, fraction: float | None = None) -> HourGlass:
        """Let the sand run for `seconds` of scene time, across lines and pauses: a cheap
        *updater* (a flow) that empties the North bulb at a steady rate and removes itself
        when done (script/s15.md #5: from s15.025 to "fallen" in s15.051, about 260 s).
        Started and stopped between lines, like `Rain.start`.

        Args:
            seconds: How long the sand takes to run out.
            fraction: The share of what is left in the North bulb that runs; None, all.

        Returns:
            The glass.
        """
        self.stop()
        c = self._center()
        a0 = self.amount_north
        a1 = a0 * (1.0 - (1.0 if fraction is None else float(np.clip(fraction, 0.0, 1.0))))
        self._aim_stream(c)
        self.stream.set_stroke(opacity=0.8 if a0 > a1 else 0.0)
        elapsed = [0.0]
        total = float(seconds)

        @flow
        def running(mob: m.Mobject, dt: float) -> None:
            elapsed[0] += dt
            s = 1.0 if total <= 0 else min(1.0, elapsed[0] / total)
            self._set_sand(c, a0 + (a1 - a0) * s)
            if s >= 1.0:
                self.stream.set_stroke(opacity=0.0)
                mob.remove_updater(running)
                self._flowing = None

        self._flowing = running
        self.add_updater(running)
        return self

    def stop(self) -> HourGlass:
        """Stop a `flow` where it has got to (the sand stays as it is)."""
        if self._flowing is not None:
            if self._flowing in list(self.updaters):
                self.remove_updater(self._flowing)
            self._flowing = None
            self.stream.set_stroke(opacity=0.0)
        return self

    def turn(self, *, run_time: float = 1.2) -> m.Animation:
        """Turn the glass "Northward" (§ 15): a half turn in the plane, then the sand settles
        South in its new bulbs."""
        c = self._center()
        a_north_after = 1 - self.amount_north  # what was South is now North
        self.amount_north = a_north_after
        old_north, old_south = self.north_sand, self.south_sand
        self.north_sand, self.south_sand = old_south, old_north
        settle_n = self._sand(c, "north", a_north_after)
        settle_s = self._sand(c, "south", 1 - a_north_after)
        return m.Succession(
            m.Rotate(self, np.pi, about_point=c, run_time=run_time),
            m.AnimationGroup(
                m.Transform(self.north_sand, settle_n, run_time=0.35),
                m.Transform(self.south_sand, settle_s, run_time=0.35),
            ),
        )


# ── tablets: Flatland's writing, a Line ─────────────────────────────────────────────────


def _mark_spec(mark: Sequence[float]) -> tuple[float, float, float]:
    s, e, lum = (float(v) for v in mark)
    if s > e:
        s, e = e, s
    return (float(np.clip(s, 0.0, 1.0)), float(np.clip(e, 0.0, 1.0)),
            float(np.clip(lum, 0.0, 1.0)))


class Tablet(Sketch):
    """A tablet, which in Flatland is a Line (§ 11, § 21, § 22: "no tablets but Lines ... only
    distinguishable by difference of size and brightness"): a `STONE` base line (2 px at
    ROOM), its writing `EDGE` segments on it at the people's edge width.

    Made with a list of marks, each mark is its own leaf with opacity 0.25 + 0.75 ×
    luminance, written, rewritten, pulsed, and erased by index; made with a count, the marks are
    seeded ticks, one leaf per brightness band (cheap, for long registers); with `bundle`, a
    closed book. The strip sees the base line where no mark lies and each mark at its
    luminance (bible § 4.5, "a viewer's tablets").

    Family: [0] base, [1] marks, and [2] the cover of a bundle.

    Attributes:
        length: The base line's length.
        marks: The marks' group (`m.Write(tablet.marks)` writes them left to right).
        base: The base line (the bases' path for a bundle).
    """

    sight_static = False
    BANDS: ClassVar[tuple[float, ...]] = (0.4, 0.6, 0.8, 1.0)
    """The brightness bands of counted ticks (their opacities)."""
    DOT: ClassVar[float] = 0.02
    """The length of a mark whose start is its end."""
    SPACING: ClassVar[float] = 0.07
    """The distance between a bundle's tablets."""

    def __init__(self, center: np.ndarray, *, length: float = 1.2, angle: float = 0.0,
                 marks: int | Sequence[Sequence[float]] = 9, seed: int = 0,
                 bundle: int = 0) -> None:
        super().__init__()
        st = _style()
        self.length = float(length)
        self.angle = float(angle)
        self.bundle = int(bundle)
        c = _v3(center)
        u, nrm = _unit(self.angle), _unit(self.angle + np.pi / 2)
        half = u * self.length / 2
        self._leaves: list[Lines] = []
        self._spec: list[tuple[float, float, float]] = []
        self._dead: list[Lines] = []
        counted = isinstance(marks, (int, np.integer)) and not isinstance(marks, bool)
        if self.bundle > 0:
            n = self.bundle
            offs = [(k - (n - 1) / 2) * self.SPACING for k in range(n)]
            bases = [[c + o * nrm - half, c + o * nrm + half] for o in offs]
            self.base = Lines(bases, role="wall")
            per_band: dict[float, list] = {}
            for k, o in enumerate(offs):
                spans = (self._ticks(int(marks), seed + k) if counted else
                         [(s, e, self._band(0.25 + 0.75 * lum))
                          for s, e, lum in (_mark_spec(mk) for mk in marks)])
                for s, e, band in spans:
                    a = c + o * nrm - half
                    per_band.setdefault(band, []).append([a + 2 * half * s, a + 2 * half * e])
            self.marks = Sketch(*(self._band_leaf(segs, band)
                                  for band, segs in sorted(per_band.items())))
            ext = (n - 1) / 2 * self.SPACING + 0.04
            ue = half + u * 0.04
            self.cover = Lines([[c - ue - ext * nrm, c + ue - ext * nrm, c + ue + ext * nrm,
                                 c - ue + ext * nrm, c - ue - ext * nrm]], role="wall")
            self._kind = "bundle"
            self.add(self.base, self.marks, self.cover)
        else:
            self.base = Lines([[c - half, c + half]], role="wall")
            if counted:
                per_band = {}
                for s, e, band in self._ticks(int(marks), seed):
                    per_band.setdefault(band, []).append([c - half + 2 * half * s,
                                                          c - half + 2 * half * e])
                self.marks = Sketch(*(self._band_leaf(per_band[b], b) for b in sorted(per_band)))
                self._kind = "ticks"
            else:
                self.marks = Sketch()
                self._kind = "marks"
                for mk in marks:
                    s, e, lum = _mark_spec(mk)
                    leaf = self._leaf(s, e, lum)
                    self._leaves.append(leaf)
                    self._spec.append((s, e, lum))
                    self.marks.add(leaf)
            self.add(self.base, self.marks)
        self.set_z_index(st.Z.INANIMATE)
        self._note_widths()

    # construction
    def _band(self, opacity: float) -> float:
        return min(self.BANDS, key=lambda b: abs(b - opacity))

    @staticmethod
    def _band_leaf(segments: list, opacity: float) -> Lines:
        st = _style()
        leaf = Lines(segments, role="edge", color=st.EDGE, opacity=opacity)
        leaf._lum = (opacity - 0.25) / 0.75  # type: ignore[attr-defined]
        return leaf

    def _ticks(self, n: int, seed: int) -> list[tuple[float, float, float]]:
        """`n` seeded ticks along the line: lengths 0.03 to 0.12 u, opacities 0.4 to 1.0 (in
        bands), one to each of n equal slots of the line's middle nine tenths."""
        if n <= 0:
            return []
        rng = np.random.default_rng(seed)
        margin, out = 0.05, []
        slot = (1.0 - 2 * margin) / n
        for i in range(n):
            longest = min(0.12 / self.length, 0.8 * slot)
            shortest = min(0.03 / self.length, 0.5 * longest)
            ln = rng.uniform(shortest, longest)
            s = margin + i * slot + rng.uniform(0.0, slot - ln)
            out.append((s, s + ln, self._band(rng.uniform(0.4, 1.0))))
        return out

    def _ends(self) -> tuple[np.ndarray, np.ndarray]:
        pts = np.asarray(self.base.points, float)
        return pts[0].copy(), pts[3].copy()

    def _segment(self, s: float, e: float) -> tuple[np.ndarray, np.ndarray]:
        a, b = self._ends()
        if e - s < 1e-9:  # a dot
            u = (b - a) / max(float(np.linalg.norm(b - a)), 1e-9)
            mid = a + (b - a) * s
            return mid - u * self.DOT / 2, mid + u * self.DOT / 2
        return a + (b - a) * s, a + (b - a) * e

    def _leaf(self, s: float, e: float, lum: float, *, hidden: bool = False) -> Lines:
        st = _style()
        p0, p1 = self._segment(s, e)
        if hidden:
            p1 = p0 + (p1 - p0) / max(float(np.linalg.norm(p1 - p0)), 1e-9) * 1e-4
        leaf = Lines([[p0, p1]], role="edge", color=st.EDGE,
                     opacity=0.0 if hidden else 0.25 + 0.75 * lum)
        leaf.set_z_index(int(getattr(self, "z_index", st.Z.INANIMATE)))
        leaf._w0 = float(leaf.stroke_width)  # type: ignore[attr-defined]
        leaf._lum = float(lum)  # type: ignore[attr-defined]
        return leaf

    def _target(self, leaf: Lines, s: float, e: float, lum: float) -> m.VMobject:
        p0, p1 = self._segment(s, e)
        key = m.VMobject()
        key.set_points(_segments_to_points([[p0, p1]]))
        key.set_fill(opacity=0)
        key.set_stroke(leaf.stroke_color, width=getattr(leaf, "_w0", float(leaf.stroke_width)),
                       opacity=0.25 + 0.75 * lum)
        return key

    def _note_widths(self) -> None:
        for leaf in self.marks.submobjects:
            leaf._w0 = float(leaf.stroke_width)  # type: ignore[attr-defined]

    def restroke(self, shot: Shot | None = None) -> Tablet:
        """Set the widths for a shot (the base at the wall's width, the marks at the
        people's edge width)."""
        Sketch.restroke(self, shot)
        self._note_widths()
        return self

    def _writable(self) -> None:
        if self._kind == "ticks" and not self._leaves:
            raise ValueError("this tablet was made with a count of seeded ticks; build it with "
                             "a list of marks (marks=() for an empty one) to write on it")
        if self._kind == "bundle":
            raise ValueError("a bundle is a closed book: its tablets are not written on")

    def _prune(self) -> None:
        for leaf in list(self._dead):
            if float(leaf.stroke_opacity) <= 1e-6:
                self.marks.remove(leaf)
                self._dead.remove(leaf)

    # animations
    def write(self, i: int, mark: Sequence[float], *, run_time: float = 0.6) -> m.Animation:
        """Write mark `i`, (start, end, luminance) in fractions of the length: it grows from
        its start (a pure tween). `i` is the next index to add a mark, or an existing one to
        replace it (it moves and brightens to the new mark).

        Args:
            i: The mark's index.
            mark: (start, end, luminance); start = end is a dot (a segment of 0.02 u).
            run_time: Seconds.
        """
        self._writable()
        self._prune()
        s, e, lum = _mark_spec(mark)
        if i == len(self._leaves):
            leaf = self._leaf(s, e, lum, hidden=True)
            self._leaves.append(leaf)
            self._spec.append((s, e, lum))
            self.marks.add(leaf)
            p0, p1 = self._segment(s, e)
            return m.Transform(leaf, keys=(None, *_growing(leaf, p0, p1, 0.25 + 0.75 * lum)),
                               run_time=run_time)
        if not 0 <= i < len(self._leaves):
            raise IndexError(f"mark {i}: the tablet has {len(self._leaves)} marks (write the next "
                             "one, or replace one)")
        leaf = self._leaves[i]
        self._spec[i] = (s, e, lum)
        leaf._lum = lum  # type: ignore[attr-defined]
        return m.Transform(leaf, self._target(leaf, s, e, lum), run_time=run_time)

    def rewrite(self, i: int, *marks: Sequence[float], run_time: float = 0.8) -> m.Animation:
        """Replace mark `i` by one or more marks: the mark moves to the first, and the others
        slide out of it as they brighten (a transform; later indices shift by the count
        added).

        Args:
            i: The mark's index.
            *marks: The new marks, (start, end, luminance) each.
            run_time: Seconds.
        """
        self._writable()
        self._prune()
        if not marks:
            raise ValueError("rewrite needs at least one mark")
        if not 0 <= i < len(self._leaves):
            raise IndexError(f"mark {i}: the tablet has {len(self._leaves)} marks")
        specs = [_mark_spec(mk) for mk in marks]
        old = self._spec[i]
        leaf = self._leaves[i]
        leaf._lum = specs[0][2]  # type: ignore[attr-defined]
        anims = [m.Transform(leaf, self._target(leaf, *specs[0]), run_time=run_time)]
        new = [leaf]
        for spec in specs[1:]:
            extra = self._leaf(old[0], old[1], spec[2])
            extra.set_stroke(opacity=0.0)
            self.marks.insert(self.marks.submobjects.index(new[-1]) + 1, extra)
            anims.append(m.Transform(extra, self._target(extra, *spec), run_time=run_time))
            new.append(extra)
        self._leaves[i:i + 1] = new
        self._spec[i:i + 1] = specs
        return anims[0] if len(anims) == 1 else m.AnimationGroup(*anims)

    def erase(self, *, run_time: float = 0.6) -> m.Animation:
        """Every mark fades out; the tablet is then empty (write from index 0 again)."""
        if self._kind == "bundle":
            raise ValueError("a bundle is a closed book: its tablets are not erased")
        leaves = list(self._leaves) if self._kind == "marks" else list(self.marks.submobjects)
        anims = [leaf.animate(run_time=run_time).set_stroke(opacity=0.0) for leaf in leaves]
        self._dead += leaves
        self._kind = "marks"
        self._leaves, self._spec = [], []
        return m.AnimationGroup(*anims) if anims else m.Wait(run_time)

    def pulse(self, i: int, *, gain: float = 1.6, run_time: float = 0.5) -> m.Animation:
        """Mark `i` brightens by `gain` and settles (script/s22.md LR2): its width and opacity
        swell and return, and the strip sees it `gain` times as bright at the peak. It settles
        on the mark as written, so a pulse that takes over a write still in progress (ManimGX:
        the later animation on a mobject takes it over) leaves the mark whole."""
        self._writable()
        if not 0 <= i < len(self._leaves):
            raise IndexError(f"mark {i}: the tablet has {len(self._leaves)} marks")
        leaf = self._leaves[i]
        s, e, lum = self._spec[i]
        rest = self._target(leaf, s, e, lum)
        peak = rest.copy().set_stroke(width=float(rest.stroke_width) * gain,
                                      opacity=min(1.0, (0.25 + 0.75 * lum) * gain))
        return m.Transform(leaf, keys=(None, peak, rest), run_time=run_time,
                           rate_func=_keyed([0.0, 0.5, 1.0]))

    # sight
    def seen(self) -> Sightable:
        """The tablet as a viewer sees it: each mark a segment at its luminance (in `EDGE`,
        fading toward the base's look as it fades out, brighter while it pulses) and the base
        line where no mark lies (0.45, `STONE`); a bundle shows its cover."""
        from flatland import sight

        if self._kind == "bundle":
            return _sight_of([self.cover])
        a, b = (q[:2] for q in self._ends())
        ab = b - a
        L2 = float(ab @ ab)
        if L2 < 1e-12:
            return sight.Sightable.empty()
        edge = np.array(m.ManimColor(_style().EDGE).to_rgb())
        stone = np.array(m.ManimColor(_style().STONE).to_rgb())
        parts, covered = [], []
        for leaf in self.marks.submobjects:
            lum = float(getattr(leaf, "_lum", 1.0))
            op = float(leaf.stroke_opacity)
            if op < 0.02 or not leaf.has_points():
                continue
            k = min(1.0, op / (0.25 + 0.75 * lum))
            gain = max(1.0, float(leaf.stroke_width) / max(getattr(leaf, "_w0", 1.0), 1e-9))
            value = (lum * k + sight.INANIMATE * (1 - k)) * gain
            segs = sight.chords(leaf)
            parts.append(sight.Sightable.of_lines(segs, value, edge * k + stone * (1 - k)))
            for p0, p1 in segs:
                t = sorted(((p0 - a) @ ab / L2, (p1 - a) @ ab / L2))
                covered.append((max(0.0, t[0]), min(1.0, t[1])))
        pieces, t = [], 0.0
        for t0, t1 in sorted(covered):
            if t0 > t + 1e-9:
                pieces.append([a + ab * t, a + ab * t0])
            t = max(t, t1)
        if t < 1.0 - 1e-9:
            pieces.append([a + ab * t, b])
        if pieces:
            parts.append(sight.Sightable.of_lines(np.array(pieces), sight.INANIMATE, stone))
        return sight.Sightable.concat(parts)


def tablet(center: np.ndarray, *, length: float = 1.2, angle: float = 0.0,
           marks: int | Sequence[Sequence[float]] = 9, seed: int = 0, bundle: int = 0) -> Tablet:
    """A tablet, a Line (§ 11, § 21, § 22; script/s11.md LR9, script/s21.md LR2): a `STONE`
    base line of `length` at `angle`, seen by the strip as inanimate (0.45).

    Args:
        center: Its middle.
        length: Its length.
        angle: Its direction, in radians (π/2: north-south).
        marks: A count lays that many seeded ticks (0.03 to 0.12 u, opacity 0.4 to 1.0, one
            path per brightness band); a list of (start, end, luminance) in fractions of the
            length lays `EDGE` segments of opacity 0.25 + 0.75 × luminance, each its own leaf
            for `write`, `rewrite`, `pulse`; `()` an empty tablet to write on.
        seed: The ticks' seed.
        bundle: n > 0 makes n tablets inside a closed rectangle: a closed book.
    """
    return Tablet(center, length=length, angle=angle, marks=marks, seed=seed, bundle=bundle)


# ── props ───────────────────────────────────────────────────────────────────────────────

_PROP_SIZE = {"baton": 0.6, "crown": 0.5, "pencil": 0.6, "gun": 1.2, "pigment": 0.4}


class Prop(Sketch):
    """An inanimate prop (script/s08.md LR10): no glow, z `INANIMATE`, styled (the wall's
    width, 2 px at ROOM; a pigment the partition's, 1.5 px), seen by the strip at 0.45 in its
    color.

    Family: [0] body, and [1] the pencil's tip.

    Attributes:
        kind: "baton", "crown", "pencil", "gun", or "pigment".
    """

    sight_static = True

    def seen(self) -> Sightable:
        """Its strokes at luminance 0.45, in their colors."""
        from flatland import sight

        body = self[0]
        if not body.has_points() or float(body.stroke_width) <= 0:
            return sight.Sightable.empty()
        rgb = np.asarray(body.stroke_rgbas, float)[0, :3]
        return sight.Sightable.of_lines(sight.chords(body), sight.INANIMATE, rgb)


def prop(kind: str, at: np.ndarray, *, heading: float = np.pi / 2, size: float | None = None,
         color: m.ManimColor | None = None) -> Prop:
    """An inanimate prop at `at`, its length along `heading` (script/s08.md LR10).

    - "baton": a 0.6 u segment with round caps.
    - "crown": a closed zigzag of five points, 0.5 u wide, its points toward `heading`.
    - "pencil": a slender 0.6 u wedge pointing along `heading`, its point a dot of
      `ABBOTT["vermilion"]` of radius 0.04 u.
    - "gun": a 1.2 × 0.16 u bar, stroked `ABBOTT["vermilion"]` unless given a color.
    - "pigment": a 0.4 × 0.12 u bar at 1.5 px (s08 shot 8; s10's shop: colored with
      `color=`). The others are stroked at the wall's width (2 px at ROOM).

    Args:
        kind: The kind.
        at: Its center.
        heading: Its direction, in radians.
        size: Its length (the crown's width); None for the kind's own.
        color: Its stroke color; None for `STONE` (the gun's vermilion).
    """
    st = _style()
    if kind not in _PROP_SIZE:
        raise ValueError(f"no prop {kind!r}: {', '.join(_PROP_SIZE)}")
    k = (float(size) / _PROP_SIZE[kind]) if size else 1.0
    c = _v3(at)
    u, n = _unit(heading), _unit(heading + np.pi / 2)

    def q(a: float, b: float) -> np.ndarray:  # local: a along the heading, b to its left
        return c + k * (a * u + b * n)

    default = st.ABBOTT["vermilion"] if kind == "gun" else st.STONE
    col = default if color is None else color
    parts: list[m.Mobject] = []
    if kind == "baton":
        body = Lines([[q(-0.3, 0), q(0.3, 0)]], role="wall", color=col)
        body.cap_style = m.CapStyleType.ROUND
    elif kind == "crown":
        pts = [(-0.25, 0.0), (0.25, 0.0), (0.25, 0.22)]
        for i in range(4):
            x = 0.25 - 0.125 * (i + 0.5)
            pts += [(x, 0.10), (x - 0.0625, 0.22)]
        pts += [(-0.25, 0.0)]
        body = Lines([[q(y - 0.11, -x) for x, y in pts]], role="wall", color=col)
    elif kind == "pencil":
        body = Lines([[q(-0.3, 0.04), q(0.3, 0.0), q(-0.3, -0.04), q(-0.3, 0.04)]],
                     role="wall", color=col)
        tip = m.Dot(q(0.3, 0.0), radius=0.04 * k, color=st.ABBOTT["vermilion"])
        tip.set_stroke(width=0, opacity=0)
        parts.append(tip)
    elif kind == "gun":
        body = Lines([[q(-0.6, -0.08), q(0.6, -0.08), q(0.6, 0.08), q(-0.6, 0.08),
                       q(-0.6, -0.08)]], role="wall", color=col)
    else:  # pigment: 1.5 px (script/s08.md shot 8's "bars 0.4 u long, STONE 1.5 px")
        body = Lines([[q(-0.2, -0.06), q(0.2, -0.06), q(0.2, 0.06), q(-0.2, 0.06),
                       q(-0.2, -0.06)]], role="partition", color=col)
    g = Prop(body, *parts)
    g.kind = kind
    g.set_z_index(st.Z.INANIMATE)
    return g
