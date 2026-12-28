"""Diagrams in the manner of the book's figures (bible § 7.7, § 11.7; docs/library_requests.md).

Everything is `STONE` at 1.5 px unless told otherwise; letters are italic capitals of size 40
set 0.28 u outside each corner along its bisector; script labels ("Eye-glance", "My eye") are
italic lowercase of size 36; readouts are roman figures of size 42 in `EDGE`. Sizes and
offsets are given for the ROOM shot and scale with the shot, so a diagram looks the same on
screen at any width. Every drawing is styled (`restroke`). Every helper that sets text or
strokes takes `shot=` (library request 49): text that first shows after a zoom inside its own
line is built for the shot it is read in (`shot=st.Shot(9.6)`).

Besides the contract's functions, `figure_p15` and `figure_p31` recreate the book's house plan
(p. 15, § 2) and its eye-glance figures (p. 31, § 6) from these parts, with their letters.

Library pass 2 (December 26) adds, in the merged form of docs/library_requests.md: `rings` (6),
`arrow` (13), `plot` and `bars` (14), `counter(commas=, shot=)` as a `Counter` (15),
`equal_marks(closed=)` (26), `constitution` (27), `sweep` (28), `sphere_side` (29),
`world_thumb` (30), `arc_label` (31), `wire_cube`, `oblique_sweep`, `recall`, and
`oblique_cube(error=)` (32), `shot=` everywhere (49), `angle_counter` (55), `flicker` (56),
`magnifier(vertices=, veil=)` (57), `dashed_copy`, `dissolve`, and `cloud` (58), `bill_diagram`
(59), `waveform` and `ChordChart` (60), and the singles `sight_line(arrow=)`,
`side_view(fluid=)` with `ripple()`, `courtesy`.

How ManimGX is used here (measured on 0.1.1):

- Dashes are a periodic window over a path's parameter (`paint.dash`), one unit per cubic
  curve, so they are even only where the curves are. `DashedPath` cuts every subpath into
  straight pieces of equal length, four to a 6 + 6 px period, a whole number of periods each
  (an open subpath also ends with a dash: two empty curves then fill its last gap), so one
  leaf carries any number of dashed subpaths and the dashes stay 6 px on screen
  (`restroke` cuts them again for a new shot).
- A pure play derives every part's keyframes when the play begins. A tween that reads a figure
  it does not drive (rings from its eye) stands the figure among its keys until it begins,
  as `figures.Figure.speak` does: ManimGX then computes the play frame by frame only when
  that figure moves earlier in the same play, and the tween reads it at its own start.

Deviations from the contract (bible § 11.7), with their reasons:

- `letters` scales its `offset` with the shot (0.28 u at ROOM), like the letters themselves.
- `brightness_curve` also takes brightness values (n,) instead of RGBA rows, since the strip
  has them; RGBA rows are read with `sight.luma`.
- `projected_tesseract` returns a `Tesseract2D` (a VGroup) whose `set_angle(a)` and
  `turning(...)` turn it, because a flat projection cannot be turned by a plane rotation.
- `segment(color=None)` means `STONE` (the style module is imported lazily, so it cannot be
  a default value); `glance` takes `label_at` (where along the arrow its label sits), so a
  label can start clear of the seen bar.
- `figure_p15` sets its two script labels level, underlined from their doors (the engraving
  slopes them; sloped labels over sloped underlines always meet `manimgx inspect`'s boxes),
  and needs R ≥ 2.6 for them at the floor size 36. `figure_p31` needs a scale of about 2.2
  (the Triangle) or 1.3 (the Pentagon) to hold "Eye-glance" inside the figure, and its bar's
  brightness is cast from d₀ of `FOG_DENSE`, where the vertex shows "very bright" (0.76).
- `counter` returns a `Counter`, an `m.Integer` whose digits are New Computer Modern glyphs
  set at their true advances (the same figures as a `readout`), with invisible struts so it
  neither jumps up when a comma appears nor sideways when its first digit changes; it adds
  `align=` (the edge that stays put, "left" by default as in ManimGX) and `count_to()`, whose
  `words=` keeps a caption in grammatical number as it counts ("1 week", "2 weeks"; `agree`
  sets it before a count).
- `tally` returns a `Tally` whose members are its marks, `tally[i]` the i-th (the scripts
  reveal them one by one), and shows its count only with a `label`; it is live in the screen
  layer, and `reveal` is a procedure on a mark's opacity alone (marks revealed while a line
  plays, by `reveal` or `ChordChart.follow`, would wait for the line's end in the static
  layer).
- A `Counter` keeps its glyphs' opacity when it shows a new number, so a fade begun with a
  count (`m.FadeIn(counter)` with `m.ChangeDecimalToValue`) fades it while it counts.
- `projected_tesseract` turns where it stands (a local frame), however it was moved.
- `side_view` returns a `SideView` (`.line`, `.eye`, `.label`, `.fluid`), the line drawn
  through 121 points so it can `ripple()`.
- `oblique_cube` draws its twelve edges as separate segments (so `recall` can move each) and
  takes `color=` and `px=`; `magnifier` returns a `Magnifier` and appends [5] the veil's band
  and [6] the vertex dots to its family.

Deviations from the merged requests (docs/library_requests.md), with their reasons:

- `rings` draws at `Z.UNDER`, as `Figure.speak`'s rings (which it generalizes) do, not at
  bible § 1.6's 5: under figures, so a ring never crosses a speaker's edge.
- `wire_cube(offset=None)` means (0.6, 0.44) × `side` (the request's default at side 1), so
  the default keeps its proportion at every size; `at=` places the front square.
- `constitution(...).sag` rests the beam on the pillars still standing and lets it droop by
  the square of the distance from the nearest (the farthest point by `depth`); the request's
  arc through the middle holds when none stands. An arc would cut through the last pillar.
- `dissolve` works in place (its paths are cut into dashable pieces when it is called, and a
  path is split into bands where it stands), so a dissolving thing keeps its place in a group,
  the screen layer, or a pinned 3D layer; its keyframes are made when it begins, from the
  paths as they stand then (moved, faded, or redrawn earlier in the same line); it adds
  `delay=` and `shot=` (a dissolve during a zoom must begin with it, or it takes its paths
  over from the zoom's restroke).
- `sweep` adds `dashed=` (a supposed sweep's `STONE` dashed trails, s14.095).
- `ChordChart` draws detunings 3 times larger and its sum over six windows, so the beating
  shows; `add(cycles, dashed=True)` keeps `VGroup.add` for mobjects (`add_voice` is the same).
- `ObliqueSweep` names its interior points `.dots` (`points` is ManimGX's point array) and its
  `center=` is the base's center.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any

import manimgx as m
import numpy as np

from flatland.world import Lines, Sketch

if TYPE_CHECKING:  # pragma: no cover
    from flatland.style import Shot

__all__ = [
    # letters, lines, readouts
    "letter",
    "letters",
    "segment",
    "sight_line",
    "arrow",
    "Arrow",
    "eye_glyph",
    "glance",
    "seen_bar",
    "angle_mark",
    "degrees",
    "readout",
    "counter",
    "Counter",
    "agree",
    "angle_counter",
    "AngleCounter",
    "courtesy",
    "Courtesy",
    "tally",
    "Tally",
    "ruler",
    "equal_marks",
    # dashes
    "DashedPath",
    "dashed_copy",
    "dashed_circle",
    # the strip's companions
    "brightness_curve",
    "side_view",
    "SideView",
    "sphere_side",
    "SphereSide",
    "magnifier",
    "Magnifier",
    # animations
    "rings",
    "flicker",
    "sweep",
    "dissolve",
    # charts
    "plot",
    "Plot",
    "bars",
    "Bars",
    "waveform",
    "ChordChart",
    # exhibits
    "constitution",
    "Constitution",
    "bill_diagram",
    "BillDiagram",
    "world_thumb",
    "cloud",
    "arc_label",
    # solids
    "oblique_cube",
    "flat_cube",
    "wire_cube",
    "WireCube",
    "oblique_sweep",
    "ObliqueSweep",
    "recall",
    "projected_tesseract",
    "Tesseract2D",
    "protractor",
    # the book's figures
    "figure_p15",
    "figure_p31",
]


def _style():
    """The style module, imported when first needed (it is built alongside this one)."""
    from flatland import style

    return style


def _figures():
    """The figures module, imported when first needed."""
    from flatland import figures

    return figures


def _v3(point: Any) -> np.ndarray:
    a = np.asarray(point, dtype=float).reshape(-1)
    return np.array([a[0], a[1], a[2] if len(a) > 2 else 0.0])


def _p(x: float, y: float) -> np.ndarray:
    return np.array([float(x), float(y), 0.0])


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v * 0.0


def _shot(shot: Shot | None = None) -> Shot:
    """The shot given, or the current one."""
    return shot if shot is not None else _style().shot()


def _k(shot: Shot | None = None) -> float:
    """Lengths given for the ROOM shot, scaled to the shot (its height over 8)."""
    return _shot(shot).height / 8.0


def _over(mob: m.Mobject) -> m.Mobject:
    mob.set_z_index(_style().Z.OVER)
    return mob


def _under(mob: m.Mobject) -> m.Mobject:
    mob.set_z_index(_style().Z.UNDER)
    return mob


def _is_figure(mob: Any) -> bool:
    return callable(getattr(mob, "centroid", None)) and callable(getattr(mob, "eye_point", None))


def _rot2(angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _bezier(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray,
            n: int = 16) -> list[np.ndarray]:
    t = np.linspace(0, 1, n + 1)[:, None]
    pts = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t**2 * p2 + t**3 * p3
    return list(pts)


def _arc(center: np.ndarray, r: float, a0: float, a1: float, n: int = 32) -> list[np.ndarray]:
    a = np.linspace(a0, a1, n + 1)
    return [center + _p(r * np.cos(t), r * np.sin(t)) for t in a]


def _ellipse(center: np.ndarray, a: float, b: float, t0: float, t1: float,
             n: int = 48) -> np.ndarray:
    t = np.linspace(t0, t1, n + 1)
    c = _v3(center)
    return np.column_stack([c[0] + a * np.cos(t), c[1] + b * np.sin(t), np.full_like(t, c[2])])


def _straight(anchors: np.ndarray) -> np.ndarray:
    """Cubic control points of a polyline through `anchors` (four per segment)."""
    a = np.asarray(anchors, float)
    if len(a) < 2:
        return np.zeros((0, 3))
    p0, p1 = a[:-1], a[1:]
    th = np.array([0.0, 1 / 3, 2 / 3, 1.0])[None, :, None]
    return (p0[:, None, :] + th * (p1 - p0)[:, None, :]).reshape(-1, 3)


def _smooth(anchors: np.ndarray) -> np.ndarray:
    """Cubic control points of a smooth curve through `anchors` (Catmull-Rom)."""
    P = np.asarray(anchors, float)
    n = len(P)
    if n < 3:
        return _straight(P)
    prev = np.vstack([P[:1], P[:-2]])
    nxt = np.vstack([P[2:], P[-1:]])
    p1, p2 = P[:-1], P[1:]
    c1 = p1 + (p2 - prev) / 6.0
    c2 = p2 - (nxt - p1) / 6.0
    return np.stack([p1, c1, c2, p2], axis=1).reshape(-1, 3)


def _length(poly: np.ndarray) -> float:
    return float(np.linalg.norm(np.diff(np.asarray(poly, float), axis=0), axis=1).sum())


def _resample(poly: np.ndarray, n: int) -> np.ndarray:
    """n + 1 points at equal arc length along a polyline (its ends included)."""
    P = np.asarray(poly, float)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    t = np.linspace(0.0, s[-1], int(n) + 1)
    return np.column_stack([np.interp(t, s, P[:, i]) for i in range(3)])


def _subpaths(points: np.ndarray, samples: int = 8, eps: float = 1e-9
              ) -> list[tuple[np.ndarray, bool]]:
    """A path's subpaths as dense polylines, each with whether it is closed; empty curves are
    dropped, straight curves give their ends only."""
    pts = np.asarray(points, float)
    n = len(pts) // 4
    if n == 0:
        return []
    cub = pts[: n * 4].reshape(n, 4, 3)
    empty = np.all(np.abs(cub - cub[:, :1]) < eps, axis=(1, 2))
    cub = cub[~empty]
    if not len(cub):
        return []
    breaks = np.linalg.norm(cub[1:, 0] - cub[:-1, 3], axis=1) > 1e-7
    starts = np.concatenate([[0], np.flatnonzero(breaks) + 1, [len(cub)]])
    t = np.linspace(0.0, 1.0, samples + 1)[1:, None]
    out = []
    for a, b in zip(starts[:-1], starts[1:]):
        chunk = [cub[a, 0]]
        for c in cub[a:b]:
            chord = c[3] - c[0]
            straight = (np.allclose(c[1], c[0] + chord / 3, atol=1e-7)
                        and np.allclose(c[2], c[0] + 2 * chord / 3, atol=1e-7))
            if straight:
                chunk.append(c[3])
            else:
                q = ((1 - t) ** 3 * c[0] + 3 * (1 - t) ** 2 * t * c[1]
                     + 3 * (1 - t) * t ** 2 * c[2] + t ** 3 * c[3])
                chunk.extend(q)
        poly = np.array(chunk)
        if len(poly) >= 2 and _length(poly) > eps:
            closed = bool(np.linalg.norm(poly[0] - poly[-1]) < 1e-6 and len(poly) > 2)
            out.append((poly, closed))
    return out


def _leaf_alpha(leaf: m.VMobject) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return (np.array(leaf.stroke_rgbas, float)[:, 3].copy(),
            np.array(leaf.background_stroke_rgbas, float)[:, 3].copy(),
            np.array(leaf.fill_rgbas, float)[:, 3].copy())


def _set_leaf_alpha(leaf: m.VMobject, alphas: tuple[np.ndarray, np.ndarray, np.ndarray],
                    k: float) -> None:
    for name, a in zip(("stroke_rgbas", "background_stroke_rgbas", "fill_rgbas"), alphas):
        rows = np.array(getattr(leaf, name), float)
        if len(rows) and len(a):
            rows[:, 3] = np.resize(a, len(rows)) * k
            setattr(leaf, name, rows)


def _times_alpha(mob: m.Mobject, k: float) -> m.Mobject:
    """Multiply every opacity of a mobject's leaves (stroke, background stroke, fill) by k."""
    for leaf in mob.family_members_with_points():
        if isinstance(leaf, m.VMobject):
            _set_leaf_alpha(leaf, _leaf_alpha(leaf), k)
    return mob


def _hidden(mob: m.Mobject) -> m.Mobject:
    """A copy with every opacity 0 (a keyframe)."""
    return _times_alpha(mob.copy(), 0.0)


_UNIT = 1e-3  # the frame's unit points lie this close to its origin


def _add_frame(group: m.Mobject, origin: np.ndarray) -> None:
    """Carry a local frame with a drawing: three invisible points (the origin and points a
    thousandth of a unit east and north of it), moved, scaled, and turned with it, so geometry
    rebuilt later (a state change, a sweep) lands where the drawing now is."""
    o = _v3(origin)
    pts = [m.VectorizedPoint(o), m.VectorizedPoint(o + _p(_UNIT, 0.0)),
           m.VectorizedPoint(o + _p(0.0, _UNIT))]
    group._frame_pts = pts
    group.add(*pts)


def _to_scene(group: m.Mobject, local: np.ndarray) -> np.ndarray:
    """Points given in a drawing's local frame (built at its origin), where they are now."""
    o, ex, ey = (np.asarray(q.points[0], float) for q in group._frame_pts)
    L = np.asarray(local, float)
    return (o + L[..., :1] * (ex - o) / _UNIT + L[..., 1:2] * (ey - o) / _UNIT)


def _frame_scale(group: m.Mobject) -> float:
    o, ex = (np.asarray(q.points[0], float) for q in group._frame_pts[:2])
    return float(np.linalg.norm(ex - o)) / _UNIT


# ── styled paths ────────────────────────────────────────────────────────────────────────


class _Path(m.VMobject):
    """A styled path of any cubic points, its width given in master pixels (`restroke`)."""

    def __init__(self, points: np.ndarray, *, px: float = 1.5, color: Any = None,
                 opacity: float = 1.0, fill: Any = None, fill_opacity: float = 0.0,
                 shot: Shot | None = None) -> None:
        super().__init__()
        st = _style()
        self.px = float(px)
        pts = np.asarray(points, float)
        if len(pts):
            self.set_points(pts)
        self.set_fill(st.STONE if fill is None else fill, opacity=fill_opacity)
        self.set_stroke(st.STONE if color is None else color, width=0, opacity=opacity)
        self.joint_type = m.LineJointType.ROUND
        self.restroke(shot)

    def restroke(self, shot: Shot | None = None) -> _Path:
        """Reset the stroke width for a shot (None: the current shot)."""
        self.set_stroke(width=_shot(shot).sw(self.px) if self.px > 0 else 0.0)
        return self


def _dash_layout(polys: Sequence[tuple[np.ndarray, bool]], shot: Shot, on: float, off: float,
                 end_dash: bool = True) -> np.ndarray:
    """The points of dashed subpaths: each cut into straight pieces of equal length, four to a
    period of `on + off` px, a whole number of periods (an open subpath, with `end_dash`,
    whole periods and one dash, then two empty curves to fill the period)."""
    P = shot.u(on + off)
    duty = on / (on + off)
    head = int(math.ceil(4 * duty - 1e-9))  # pieces the last dash spans
    out = []
    for poly, closed in polys:
        L = _length(poly)
        if L < 1e-9:
            continue
        if closed:
            n = 4 * max(1, int(round(L / P)))
        elif end_dash:
            n = 4 * max(0, int(round((L - duty * P) / P))) + head
        else:
            n = 4 * max(1, int(round(L / P)))
        anchors = _resample(poly, n)
        out.append(_straight(anchors))
        if not closed and end_dash and head < 4:
            out.append(np.repeat(anchors[-1:], 4 * (4 - head), axis=0))
    return np.concatenate(out) if out else np.zeros((0, 3))


class DashedPath(m.VMobject):
    """A styled dashed path of any shape, one leaf for any number of subpaths: `on` px drawn
    and `off` px blank (bible § 1.2: 6 and 6), at `px` (1.5), in `STONE` unless told.

    Every subpath is cut into straight pieces of equal length, four to a period, so the dash
    window ManimGX lays over the path's parameter gives even dashes; a closed subpath holds a
    whole number of periods, an open one starts and ends with a dash. `restroke(shot)` cuts
    the pieces again so the dashes stay `on` px in the new shot.

    Args:
        polys: The subpaths, (points (n, 3), closed) pairs.
        px: Stroke width in master pixels.
        color: Stroke color (`STONE`).
        opacity: Stroke opacity.
        on: Dash length in px.
        off: Gap length in px.
        end_dash: Open subpaths end with a dash.
        shot: The shot to cut for; the current one if None.
    """

    def __init__(self, polys: Sequence[tuple[np.ndarray, bool]], *, px: float = 1.5,
                 color: Any = None, opacity: float = 1.0, on: float = 6.0, off: float = 6.0,
                 end_dash: bool = True, shot: Shot | None = None) -> None:
        super().__init__()
        st = _style()
        self.px, self.on, self.off, self.end_dash = float(px), float(on), float(off), end_dash
        self.set_fill(opacity=0)
        self.set_stroke(st.STONE if color is None else color, width=0, opacity=opacity)
        self.joint_type = m.LineJointType.ROUND
        self._cut([(np.asarray(q, float), bool(c)) for q, c in polys], _shot(shot))

    def _cut(self, polys: Sequence[tuple[np.ndarray, bool]], shot: Shot) -> None:
        pts = _dash_layout(polys, shot, self.on, self.off, self.end_dash)
        if not len(pts):
            return
        self.set_points(pts)
        n = len(pts) // 4
        self.paint = self.paint.but(dash=(4.0 / n, self.on / (self.on + self.off), 0.0))
        self.set_stroke(width=shot.sw(self.px))

    def restroke(self, shot: Shot | None = None) -> DashedPath:
        """Cut the dashes again and reset the width for a shot (None: the current one)."""
        if self.has_points():
            self._cut(_subpaths(self.points, samples=2), _shot(shot))
        return self


def _outline_leaves(mob: m.Mobject) -> list[m.VMobject]:
    """The stroked paths of a mobject; a figure gives its outline (body) only."""
    if _is_figure(mob):
        body = mob.submobjects[1]
        leaves = [x for x in body.family_members_with_points() if isinstance(x, m.VMobject)]
        return leaves[:1]
    out = []
    for leaf in mob.family_members_with_points():
        if not isinstance(leaf, m.VMobject):
            continue
        rows = np.array(leaf.stroke_rgbas, float)
        if float(leaf.stroke_width) > 0 and len(rows) and float(rows[:, 3].max()) > 0:
            out.append(leaf)
    return out


def dashed_copy(vm: m.Mobject, *, on: float = 6.0, off: float = 6.0, color: Any = None,
                px: float = 1.5, opacity: float = 1.0, shot: Shot | None = None) -> DashedPath:
    """The same drawing dashed (library request 58): every stroked path of `vm` (a figure: its
    outline only, as bible § 1.4's hypothetical figure) as one `DashedPath`, `STONE` at 1.5 px,
    `on` px drawn, and `off` blank. `vm` is not changed; the copy is styled.

    Args:
        vm: Any mobject: a cube drawing, a figure, a house, a circle.
        on: Dash length in px.
        off: Gap length in px.
        color: The dashes' color (`STONE`).
        px: Stroke width in px.
        opacity: Stroke opacity.
        shot: The shot to cut for; the current one if None.

    Returns:
        The dashed copy (one leaf), at the over-diagrams' z.
    """
    polys = [sp for leaf in _outline_leaves(vm) for sp in _subpaths(leaf.points)]
    return _over(DashedPath(polys, px=px, color=color, opacity=opacity, on=on, off=off,
                            shot=shot))


def dashed_circle(center: np.ndarray, radius: float, *, px: float = 1.5, color: Any = None,
                  on: float = 6.0, off: float = 6.0, shot: Shot | None = None) -> DashedPath:
    """A styled dashed circle (6 px on, 6 off; s04 #19's reach of a Woman)."""
    pts = np.vstack([_arc(_v3(center), float(radius), 0.0, 2 * np.pi, 128)])
    return _over(DashedPath([(pts, True)], px=px, color=color, on=on, off=off, shot=shot))


# ── luminous lines (people's edge and glow) ─────────────────────────────────────────────


class _Luminous(Sketch):
    """A luminous line, drawn as people are (bible § 1.3): [0] two aura copies carrying the
    glow bands, [1] the edge (its background stroke the innermost band). `restroke` sets the
    widths and bands for the shot's level (none at CITY)."""

    def __init__(self, points: np.ndarray, *, color: Any = None, glow: str = "people",
                 px: float | None = None, gain: float = 1.0, shot: Shot | None = None) -> None:
        super().__init__()
        st = _style()
        self.edge_color = m.ManimColor(st.EDGE if color is None else color)
        self.glow_kind, self.px, self.gain = glow, px, float(gain)
        body = m.VMobject()
        body.set_points(np.asarray(points, float))
        body.set_fill(opacity=0)
        body.joint_type = m.LineJointType.ROUND
        body.cap_style = m.CapStyleType.ROUND
        auras = [body.copy() for _ in range(2)]
        self.add(Sketch(*auras), body)
        self.restroke(shot)

    @property
    def edge(self) -> m.VMobject:
        return self.submobjects[1]

    def restroke(self, shot: Shot | None = None) -> _Luminous:
        st = _style()
        s = _shot(shot)
        px = self.px if self.px is not None else s.level.edge
        bands = [(w, min(1.0, a * self.gain)) for w, a in st.glow_layers(self.glow_kind, shot=s)]
        inner, pairs = st.glow_bands(bands, 2)
        body = self.submobjects[1]
        body.set_stroke(self.edge_color, width=s.sw(px), opacity=1.0, family=False)
        body.set_stroke(self.edge_color, width=inner[0], opacity=inner[1], background=True,
                        family=False)
        for aura, (back, front) in zip(self.submobjects[0].submobjects, pairs):
            aura.set_stroke(self.edge_color, width=front[0], opacity=front[1], family=False)
            aura.set_stroke(self.edge_color, width=back[0], opacity=back[1], background=True,
                            family=False)
        return self


# ── letters and lines ───────────────────────────────────────────────────────────────────


def letter(s: str, at: np.ndarray, *, size: float = 40, shot: Shot | None = None) -> m.Typst:
    """A diagram letter (bible § 7.7): italic, `STONE`, centered on `at`.

    Args:
        s: The letter(s), such as "A" or "C′".
        at: Where its center goes.
        size: The Typst size on an 8-unit frame (40 for letters).
        shot: The shot to size for; the current one if None.
    """
    st = _style()
    t = st.text(s, size, italic=True, color=st.STONE, shot=shot)
    t.move_to(_v3(at))
    return _over(t)


def letters(vertices: Sequence[np.ndarray], names: Sequence[str], *, offset: float = 0.28,
            center: np.ndarray | None = None, shot: Shot | None = None) -> m.VGroup:
    """Letters at the corners of a figure, `offset` outside each corner along its bisector,
    as in the book's figures (O, R, F, B, A on p. 15; C, B, D, E on p. 31).

    Args:
        vertices: The corners, in order round the figure (two points: a segment's ends).
        names: One letter per corner; "" leaves a corner unlettered.
        offset: The distance from the corner to the letter's center, at ROOM width (it
            scales with the shot, as the letters do).
        center: If given, each letter is set outward from this point instead of along the
            corner's bisector (for points that are not corners, such as a bar's ends).
        shot: The shot to size for; the current one if None.
    """
    V = [_v3(v) for v in vertices]
    k = len(V)
    off = float(offset) * _k(shot)
    centroid = np.mean(V, axis=0) if V else np.zeros(3)
    out = m.VGroup()
    for i, (v, name) in enumerate(zip(V, names)):
        if not name:
            continue
        if center is not None:
            d = v - _v3(center)
        elif k >= 3:
            d = -(_unit(V[i - 1] - v) + _unit(V[(i + 1) % k] - v))
            if np.linalg.norm(d) < 1e-6:
                d = v - centroid
        elif k == 2:
            d = v - V[1 - i]
        else:
            d = np.array([0.0, 1.0, 0.0])
        out.add(letter(name, v + _unit(d) * off, shot=shot))
    return out


def segment(a: np.ndarray, b: np.ndarray, *, px: float = 1.5,
            color: m.ManimColor | None = None, shot: Shot | None = None) -> m.VMobject:
    """A straight diagram line from `a` to `b` (styled; `STONE` at 1.5 px by default)."""
    st = _style()
    line = st.polyline([_v3(a), _v3(b)], px=px, color=st.STONE if color is None else color,
                       shot=shot)
    return _over(line)


def _book_head(tip: np.ndarray, direction: np.ndarray, kind: str, size: float,
               color: Any, shot: Shot | None) -> m.VMobject:
    """The book's arrowheads: "open" (a V of two strokes), "filled" (a solid triangle),
    "barbed" (a solid dart whose back is notched, its barbs swept back)."""
    d = _unit(direction)
    n = np.array([-d[1], d[0], 0.0])
    w = 0.42 * size
    back = tip - d * size
    if kind == "open":
        return Lines([[back + n * w, tip, back - n * w]], role="diagram", color=color, shot=shot)
    if kind == "filled":
        corners = [tip, back + n * w, back - n * w, tip]
    elif kind == "barbed":
        corners = [tip, back - d * 0.15 * size + n * w, tip - d * 0.62 * size,
                   back - d * 0.15 * size - n * w, tip]
    else:
        raise ValueError(f'an arrowhead is "barbed", "open" or "filled", not {kind!r}')
    head = _Path(_straight(np.array(corners)), px=0.0, color=color, fill=color,
                 fill_opacity=1.0, shot=shot)
    head.joint_type = m.LineJointType.MITER
    return head


def sight_line(a: np.ndarray, b: np.ndarray, *, arrow: str | None = None,
               shot: Shot | None = None) -> m.VMobject:
    """A line of sight: `STONE`, 1.5 px, dashed 6 px on and 6 px off (bible § 1.2), from `a`
    to `b`.

    Args:
        a: Where it starts.
        b: Where it ends (the eye, for the book's arrowed lines of sight).
        arrow: The book's arrowhead at `b`, 0.14 u long at ROOM: "barbed" (p. 31, figure
            (1)), "open" (p. 31, figure (2)), or "filled" (p. 32); None for none.
        shot: The shot to stroke for; the current one if None.

    Returns:
        The dashed line (a `StyledDashed`); with an arrow, a group of [0] the line and
        [1] the head.
    """
    st = _style()
    line = st.dashed(_v3(a), _v3(b), px=1.5, color=st.STONE, shot=shot)
    if arrow is None:
        return _over(line)
    head = _book_head(_v3(b), _v3(b) - _v3(a), arrow, 0.14 * _k(shot), st.STONE, shot)
    g = Sketch(line, head)
    g.line, g.head = line, head
    return _over(g)


class Arrow(Sketch):
    """A styled straight arrow: [0] the shaft, [1] the filled tip. `get_start`, `get_end`
    give its ends (for `m.GrowArrow`)."""

    @property
    def shaft(self) -> m.VMobject:
        return self.submobjects[0]

    @property
    def tip(self) -> m.VMobject:
        return self.submobjects[1]

    def get_start(self) -> np.ndarray:
        return np.array(self.shaft.points[0], float)

    def get_end(self) -> np.ndarray:
        return np.array(self.tip.points[0], float)


def arrow(a: np.ndarray, b: np.ndarray, *, px: float = 1.5, color: Any = None,
          dashed: bool = False, tip: float = 0.14, shot: Shot | None = None) -> Arrow:
    """A styled straight arrow from `a` to `b` with a filled triangular tip (library request
    13): the pressures of § 11, the +100 step, the routes of § 12, the King's directions.

    Args:
        a: The tail.
        b: The point of the tip.
        px: The shaft's width in px.
        color: `STONE` by default.
        dashed: A dashed shaft, 6 px on and 6 off (bible § 1.2): a direction imagined.
        tip: The tip's length in units at ROOM width (it scales with the shot).
        shot: The shot to stroke for; the current one if None.

    Returns:
        An `Arrow` (`.shaft`, `.tip`), at the over-diagrams' z.
    """
    st = _style()
    col = st.STONE if color is None else color
    A, B = _v3(a), _v3(b)
    L = float(np.linalg.norm(B - A))
    size = min(float(tip) * _k(shot), 0.6 * L) if L > 0 else 0.0
    d = _unit(B - A)
    end = B - d * size * 0.6
    if dashed:
        shaft = st.dashed(A, end, px=px, color=col, shot=shot)
    else:
        shaft = st.polyline([A, end], px=px, color=col, shot=shot)
    n = np.array([-d[1], d[0], 0.0])
    w = size * math.tan(0.40)
    head = _Path(_straight(np.array([B, B - d * size + n * w, B - d * size - n * w, B])),
                 px=0.0, color=col, fill=col, fill_opacity=1.0, shot=shot)
    head.joint_type = m.LineJointType.MITER
    return _over(Arrow(shaft, head))


def eye_glyph(at: np.ndarray, *, facing: float, size: float = 0.35,
              shot: Shot | None = None) -> m.VGroup:
    """The book's profile eye (pp. 31, 32, 44, 61, 79): an almond with a pointed back corner,
    its front closed by the bulge of the eyeball, a pupil near the front, and lashes on the
    upper lid. Its lashes stay on top whichever way it looks.

    Args:
        at: The eye's center.
        facing: The direction it looks, in radians from East.
        size: Its length, back corner to front, in units.
        shot: The shot to stroke for; the current one if None.
    """
    st = _style()
    s = float(size)
    back = _p(-0.5, 0.0)
    top, bottom = _p(0.22, 0.24), _p(0.22, -0.19)
    upper = _bezier(back, _p(-0.25, 0.14), _p(0.0, 0.26), top)
    lower = _bezier(back, _p(-0.25, -0.12), _p(0.0, -0.21), bottom)
    cornea = _bezier(top, _p(0.42, 0.17), _p(0.42, -0.13), bottom)
    lashes = []
    for t, ang in ((0.62, 1.15), (0.78, 0.95), (0.94, 0.75)):
        i = int(round(t * (len(upper) - 1)))
        root = upper[i]
        lashes.append([root, root + 0.13 * _p(np.cos(ang), np.sin(ang))])
    flip = np.cos(facing) < 0
    turn = facing - np.pi if flip else facing
    rot = _rot2(turn)
    c = _v3(at)

    def place(q: np.ndarray) -> np.ndarray:
        q = q * s
        if flip:
            q = q * np.array([-1.0, 1.0, 1.0])
        return c + rot @ q

    outline = Lines([[place(q) for q in upper], [place(q) for q in lower],
                     [place(q) for q in cornea]], role="diagram", shot=shot)
    outline.joint_type = m.LineJointType.ROUND
    lash = Lines([[place(q) for q in ln] for ln in lashes], role="diagram", shot=shot)
    pupil = m.Dot(place(_p(0.27, 0.03)), radius=0.07 * s, color=st.STONE)
    return _over(Sketch(outline, lash, pupil))


def _arrowhead(tip: np.ndarray, direction: np.ndarray, *, size: float = 0.14,
               spread: float = 0.45) -> list:
    d = _unit(direction)
    left = np.array([-d[1], d[0], 0.0])
    back = tip - d * size
    return [[back + left * size * np.tan(spread), tip, back - left * size * np.tan(spread)]]


def glance(at: np.ndarray, direction: float, length: float, *,
           label: str = "Eye-glance", label_at: float = 0.5,
           shot: Shot | None = None) -> m.VGroup:
    """The book's "Eye-glance" arrow (p. 31): a dashed arrow from `at` in `direction`, with
    its script label above it, along the arrow (kept upright).

    Args:
        at: Where the arrow starts (the vertex the glance bisects).
        direction: Its direction, in radians.
        length: Its length, in units.
        label: The script label (italic, size 36); "" for none.
        label_at: Where along the arrow the label's middle sits, 0 at `at` and 1 at the head.
        shot: The shot to size for; the current one if None.
    """
    st = _style()
    k = _k(shot)
    a = _v3(at)
    d = _p(np.cos(direction), np.sin(direction))
    b = a + d * float(length)
    line = st.dashed(a, b, px=1.5, color=st.STONE, shot=shot)
    head = Lines(_arrowhead(b, d, size=0.14 * k), role="diagram", shot=shot)
    g = Sketch(line, head)
    if label:
        t = st.text(label, 36, italic=True, color=st.STONE, shot=shot)
        h = t.height
        ang = (direction + np.pi / 2) % np.pi - np.pi / 2  # upright
        t.rotate(ang, about_point=t.get_center())
        n = _p(-np.sin(ang), np.cos(ang))
        t.move_to(a + (b - a) * float(label_at) + n * (0.07 * k + h / 2))
        g.add(t)
    return _over(g)


def seen_bar(a: np.ndarray, b: np.ndarray, rows: np.ndarray, *,
             thickness: float = 0.10, shot: Shot | None = None) -> m.VGroup:
    """The bar DAE of § 6 (p. 31): the line the observer sees, drawn as a thin rectangle from
    `a` to `b` (at right angles to the line of sight) filled with the rows' gradient, so it is
    brightest where the vertex touches it.

    Args:
        a: The bar's end that row 0 (the viewer's left) belongs to.
        b: Its other end.
        rows: (n, 4) RGBA rows (`sight.cast`), from `a` to `b`.
        thickness: Its width across, in units.
        shot: The shot to stroke its outline for; the current one if None.
    """
    a, b = _v3(a), _v3(b)
    L = float(np.linalg.norm(b - a))
    rows = np.array(rows, dtype=float)
    rows[:, 3] = 1.0
    fill = m.Rectangle(width=L, height=float(thickness), stroke_width=0, fill_opacity=1.0)
    fill.set_sheen_direction(m.RIGHT)
    fill.fill_rgbas = rows
    span = m.Circle(radius=L / 2, stroke_width=0).set_fill(opacity=0)
    fill.gradient_frame = span
    h = float(thickness) / 2
    outline = Lines([[_p(-L / 2, -h), _p(L / 2, -h), _p(L / 2, h), _p(-L / 2, h), _p(-L / 2, -h)]],
                    role="diagram", shot=shot)
    g = Sketch(fill, outline, span)
    ang = float(np.arctan2(b[1] - a[1], b[0] - a[0]))
    g.rotate(ang, about_point=m.ORIGIN)
    g.shift((a + b) / 2)
    return _over(g)


def angle_mark(vertex: np.ndarray, a: np.ndarray, b: np.ndarray, *, radius: float = 0.3,
               label: str | None = None, shot: Shot | None = None) -> m.VGroup:
    """An arc marking the angle at `vertex` between the directions to `a` and `b` (the smaller
    way round), with an optional readout outside it along the bisector.

    Args:
        vertex: The angle's vertex.
        a: A point on one arm.
        b: A point on the other.
        radius: The arc's radius, in units.
        label: A readout such as "108°" (roman, size 42, `EDGE`); None for none.
        shot: The shot to stroke and size for (the arc's width, the label, and its gap); the
            current one if None.
    """
    v = _v3(vertex)
    t0 = float(np.arctan2(*(_v3(a) - v)[1::-1]))
    t1 = float(np.arctan2(*(_v3(b) - v)[1::-1]))
    sweep_ = (t1 - t0 + np.pi) % (2 * np.pi) - np.pi
    arc = Lines([_arc(v, radius, t0, t0 + sweep_, 24)], role="diagram", shot=shot)
    arc.joint_type = m.LineJointType.ROUND
    g = Sketch(arc)
    if label:
        mid = t0 + sweep_ / 2
        t = readout(label, v, shot=shot)
        r = radius + 0.12 * _k(shot) + 0.5 * max(t.width, t.height)
        t.move_to(v + r * _p(np.cos(mid), np.sin(mid)))
        g.add(t)
    return _over(g)


def degrees(value: float, *, minutes: bool = True) -> str:
    """An angle as the film writes it: 59.5 → "59° 30′" (whole degrees drop the minutes);
    with `minutes=False`, decimal degrees: 2.6 → "2.6°"."""
    v = float(value)
    if not minutes:
        txt = f"{v:.2f}".rstrip("0").rstrip(".")
        return f"{txt}\u00b0"
    sign = "-" if v < 0 else ""
    total = int(round(abs(v) * 60))
    d, mnt = divmod(total, 60)
    return f"{sign}{d}\u00b0" if mnt == 0 else f"{sign}{d}\u00b0 {mnt}\u2032"


def readout(text: str, at: np.ndarray, *, size: float = 42,
            shot: Shot | None = None) -> m.Typst:
    """A readout or measurement ("59° 30′", "120"): roman, lining figures, `EDGE`, size 42.

    Args:
        text: What it reads.
        at: Its center.
        size: The Typst size on an 8-unit frame.
        shot: The shot to size for (the one it is read in); the current one if None.
    """
    st = _style()
    t = st.text(text, size, color=st.EDGE, shot=shot)
    t.move_to(_v3(at))
    return _over(t)


# ── counters ────────────────────────────────────────────────────────────────────────────

_METRICS: dict[tuple[float, float, bool], dict[str, Any]] = {}


def _digit_metrics(size: float, italic: bool, shot: Shot) -> dict[str, Any]:
    """The figures of New Computer Modern at a size: each glyph (0 to 9, the comma, the minus)
    with its ink center relative to its advance cell and the baseline row, and its advance;
    typeset once per size, face, and shot."""
    st = _style()
    key = (round(float(shot.height), 9), float(size), bool(italic))
    got = _METRICS.get(key)
    if got is not None:
        return got

    def glyphs(s: str) -> list[m.VMobject]:
        return list(st.text(s, size, italic=italic, color=st.EDGE, shot=shot).submobjects)

    zeros = glyphs("0000")
    adv = float(zeros[1].get_center()[0] - zeros[0].get_center()[0])
    row = glyphs("0123456789")
    c0 = row[0].get_center()
    origin = c0[0] - adv / 2
    glyph, dx, dy, advance = {}, {}, {}, {}
    for i, g in enumerate(row):
        ch = str(i)
        c = g.get_center()
        glyph[ch], dx[ch], dy[ch], advance[ch] = g, float(c[0] - (origin + i * adv)), float(
            c[1] - c0[1]), adv
    for ch, probe in ((",", "0,0"), ("-", "0\u22120")):
        z0, mark, z1 = glyphs(probe)[:3]
        a0, a1 = z0.get_center(), z1.get_center()
        cell = a0[0] - adv / 2 + adv
        cm = mark.get_center()
        glyph[ch], dx[ch], dy[ch] = mark, float(cm[0] - cell), float(cm[1] - a0[1])
        advance[ch] = float(a1[0] - a0[0] - adv)
    tops = [dy[c] + glyph[c].height / 2 for c in glyph]
    bottoms = [dy[c] - glyph[c].height / 2 for c in glyph]
    got = {"glyph": glyph, "dx": dx, "dy": dy, "adv": advance, "top": max(tops),
           "bottom": min(bottoms), "cell": adv}
    _METRICS[key] = got
    return got


class _CountTo(m.ChangingDecimal):
    """Count a number from its value when the animation begins to `target`."""

    def __init__(self, number: m.DecimalNumber, target: float, **options: Any) -> None:
        self._target = float(target)
        super().__init__(number, lambda a: a, **options)

    def begin(self) -> None:
        start = float(self.mobject.number)
        target = self._target
        self.number_update_func = lambda a: start + (target - start) * a
        super().begin()


def _fill_alpha(mob: m.Mobject) -> float:
    """The highest fill opacity among a mobject's leaves (0 when it has none)."""
    best = 0.0
    for leaf in mob.get_family():
        rows = np.asarray(getattr(leaf, "fill_rgbas", ()), float)
        if rows.ndim == 2 and len(rows):
            best = max(best, float(rows[:, 3].max()))
    return best


def _singular(counter: m.Integer) -> bool:
    """Whether the number a counter shows takes a singular noun (1 or −1)."""
    return abs(int(counter.get_value())) == 1


def agree(counter: m.Integer, words: m.Mobject | tuple[m.Mobject, m.Mobject]) -> None:
    """Put a counter's caption in the grammatical number of what it shows now (an instant):
    "1 week", "0 weeks", "2 weeks".

    Args:
        counter: The counter.
        words: Its plural caption, whose last glyph (the "s") is hidden while the counter
            shows 1 or −1 and shown at the opacity of the caption's first glyph otherwise;
            or a pair `(one, many)` of captions laid on one place ("Woman", "Women"), of
            which the one that agrees is shown at the opacity of whichever showed and the
            other is hidden.
    """
    if isinstance(words, tuple):
        one, many = words
        level = max(_fill_alpha(one), _fill_alpha(many))
        one.set_fill(opacity=level if _singular(counter) else 0.0)
        many.set_fill(opacity=0.0 if _singular(counter) else level)
        return
    glyphs = [g for g in words.get_family() if len(getattr(g, "points", ())) > 0]
    if len(glyphs) < 2:
        raise ValueError("a plural caption needs at least two glyphs (a word and its 's')")
    glyphs[-1].set_fill(opacity=0.0 if _singular(counter) else _fill_alpha(glyphs[0]))


class _Agree(m.Animation):
    """While a counter counts, keep one caption in the grammatical number of what the counter
    shows (a procedure that sets paint only; `Counter.count_to(..., words=)`). `share` holds
    the level of a pair's captions, read when the count begins, so that a caption hidden in
    this frame does not lower the other's."""

    def __init__(self, caption: m.Mobject, counter: m.Integer,
                 words: m.Mobject | tuple[m.Mobject, m.Mobject], share: dict[str, float],
                 **options: Any) -> None:
        self._counter, self._words, self._share = counter, words, share
        super().__init__(caption, **options)

    def begin(self) -> None:
        if isinstance(self._words, tuple) and "level" not in self._share:
            self._share["level"] = max(_fill_alpha(w) for w in self._words)
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:  # noqa: ARG002
        words = self._words
        if not isinstance(words, tuple):
            agree(self._counter, words)
            return
        level = self._share.get("level", 1.0)
        shows = _singular(self._counter) == (self.mobject is words[0])
        self.mobject.set_fill(opacity=level if shows else 0.0)


class Counter(m.Integer):
    """A counter (bible § 7.2: roman, lining figures, 42, `EDGE`): an `m.Integer` whose
    characters are New Computer Modern glyphs at their true advances, so its figures are
    those of a `readout`. Invisible struts span its cells from the comma's descent to the
    figures' tops, so the number does not jump when a comma appears or its first digit
    changes; `align` names the edge that stays put as it grows.

    Count it with `m.ChangeDecimalToValue(counter, n)` (it reads the start when the call is
    written) or `counter.count_to(n)` (when it begins: steps in a `Succession` count on);
    never with `.animate.set_value` (ManimGX 0.1.1 blends the digits' shapes). Both are
    procedures (the play runs frame by frame). Never typeset per frame: each glyph is set
    once per size.
    """

    screen_live = True

    def __init__(self, value: float = 0, *, size: float = 42.0, commas: bool = True,
                 color: Any = None, italic: bool = False, align: str = "left",
                 shot: Shot | None = None) -> None:
        st = _style()
        s = _shot(shot)
        edges = {"left": m.LEFT, "right": m.RIGHT, "center": m.ORIGIN}
        if align not in edges:
            raise ValueError(f'align is "left", "right" or "center", not {align!r}')
        self.size, self._italic, self.align = float(size), bool(italic), align
        self._metrics = _digit_metrics(self.size, self._italic, s)
        self._mkey = (round(float(s.height), 9), self.size, self._italic)
        super().__init__(int(round(float(value))), group_with_commas=commas,
                         font_size=s.fs(size), color=st.EDGE if color is None else color,
                         edge_to_fix=edges[align])

    def _row_key(self, shown: str) -> tuple[object, ...]:
        return (*super()._row_key(shown), self._mkey)

    def _glyphs(self) -> list[m.VMobject]:
        """The figures and commas (not the struts)."""
        return [g for g in self.submobjects if isinstance(g, m.VMobject) and len(g.points) > 4]

    def set_value(self, number: float) -> Counter:
        """Show another number, its glyphs as opaque as the ones they replace: ManimGX
        repaints a new row at the number's own opacity, which would undo a fade running
        while the counter counts (`m.FadeIn(counter)` with `m.ChangeDecimalToValue`)."""
        old = [np.asarray(g.fill_rgbas, float) for g in self._glyphs()]
        alphas = [float(r[:, 3].max()) for r in old if len(r)]
        super().set_value(number)
        if alphas:
            alpha = max(alphas)
            new = self._glyphs()
            now = [float(np.asarray(g.fill_rgbas, float)[:, 3].max()) for g in new
                   if len(np.asarray(g.fill_rgbas))]
            if now and abs(max(now) - alpha) > 1e-9:
                for g in new:
                    rows = np.array(g.fill_rgbas, float)
                    if len(rows):
                        rows[:, 3] = alpha
                        g.fill_rgbas = rows
                shown = self._shown
                if shown is not None:  # as it is left, so the same string is left alone
                    self._shown = (shown[0], tuple((x, x._geometry, x.paint)
                                                   for x in self.get_family()))
        return self

    def _lay_out(self, num_string: str) -> None:
        met = self._metrics
        parts: list[m.Mobject] = []
        x = 0.0
        for ch in num_string:
            if ch not in met["glyph"]:
                x += met["cell"] * 0.5
                continue
            g = met["glyph"][ch].copy()
            g.move_to(np.array([x + met["dx"][ch], met["dy"][ch], 0.0]))
            parts.append(g)
            x += met["adv"][ch]
        parts.append(m.VectorizedPoint(np.array([0.0, met["bottom"], 0.0])))
        parts.append(m.VectorizedPoint(np.array([x, met["top"], 0.0])))
        self.submobjects = []
        self.add(*parts)
        self.move_to(m.ORIGIN)
        self.initial_height = self.height

    def count_to(self, value: float, *, run_time: float = 1.0,
                 rate_func: Callable[[float], float] = m.smooth,
                 words: m.Mobject | tuple[m.Mobject, m.Mobject] | None = None) -> m.Animation:
        """Count to `value` from wherever the counter stands when the animation begins (a
        procedure).

        With `words`, the counter's caption keeps the grammatical number of what it shows as
        it counts, so a count from 0 never reads "1 weeks": the plural caption, whose last
        glyph (the "s") hides while the counter shows 1, or a pair `(one, many)` of captions
        on one place, of which the agreeing one shows (see `agree`, which sets them before a
        count). A pair keeps the opacity the shown caption had when the count began."""
        count = _CountTo(self, value, run_time=run_time, rate_func=rate_func)
        if words is None:
            return count
        share: dict[str, float] = {}
        captions = words if isinstance(words, tuple) else (words,)
        return m.AnimationGroup(count, *(_Agree(c, self, words, share, run_time=run_time,
                                                rate_func=m.linear) for c in captions))


def counter(value: int, at: np.ndarray, *, size: float = 42, commas: bool = True,
            shot: Shot | None = None, align: str = "left", italic: bool = False,
            color: Any = None) -> Counter:
    """A counter in the readouts' size and color (library request 15): thousands separated
    by commas ("10,000", "120,000") unless `commas=False` (the year "1999").

    Args:
        value: The starting value.
        at: Its center.
        size: The Typst size on an 8-unit frame.
        commas: Group the thousands.
        shot: The shot to size for; the current one if None.
        align: The edge that stays put as the number grows: "left" (ManimGX's), "right", or
            "center".
        italic: Italic figures (the courtesy device).
        color: `EDGE` by default.

    Returns:
        A `Counter` (an `m.Integer`): count it with `m.ChangeDecimalToValue` or `count_to`.
        In the screen layer it is live by itself.
    """
    num = Counter(value, size=size, commas=commas, color=color, italic=italic, align=align,
                  shot=shot)
    num.move_to(_v3(at))
    return _over(num)


class _Count(m.Animation):
    """A procedure counting a value from where it is when the animation begins."""

    def __init__(self, mob: m.Mobject, get: Callable[[], float], put: Callable[[float], Any],
                 target: float, **options: Any) -> None:
        self._get, self._put, self._target = get, put, float(target)
        self._start = 0.0
        super().__init__(mob, **options)

    def begin(self) -> None:
        self._start = float(self._get())
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        a = self.rate_func(alpha)
        self._put(self._start + (self._target - self._start) * a)


SIGN_GAP_PX = 5.4  # `AngleCounter`: the °, minutes, and ′ this far right of their typeset place


class AngleCounter(Sketch):
    """Degrees and minutes as two `Counter`s round static ° and ′ glyphs, never typeset anew
    (library request 55): "0° 39′". `set_degrees(x)` shows x (to the nearest minute); the
    degrees grow to the left of the °, the ′ follows the minutes.

    Family: [0] the degrees, [1] °, [2] the minutes, [3] ′. Live in the screen layer.
    """

    screen_live = True

    def __init__(self, at: np.ndarray, *, value: float = 0.5, size: float = 42,
                 shot: Shot | None = None) -> None:
        super().__init__()
        st = _style()
        s = _shot(shot)
        ref = st.text("0\u00b0 0\u2032", size, color=st.EDGE, shot=s).submobjects
        met = _digit_metrics(float(size), False, s)
        adv, dx0 = met["cell"], met["dx"]["0"]
        zero_y = float(ref[0].get_center()[1])
        cell_deg = float(ref[0].get_center()[0]) - dx0
        cell_min = float(ref[2].get_center()[0]) - dx0
        self._prime_dx = float(ref[3].get_center()[0]) - (cell_min + adv)
        lift = (met["top"] + met["bottom"]) / 2
        deg = Counter(0, size=size, commas=False, align="right", shot=s)
        deg.move_to(np.array([cell_deg + adv - deg.width / 2, zero_y + lift, 0.0]))
        mins = Counter(0, size=size, commas=False, align="left", shot=s)
        mins.move_to(np.array([cell_min + mins.width / 2, zero_y + lift, 0.0]))
        sign, prime = ref[1].copy(), ref[3].copy()
        self._sign_w0 = float(sign.width)
        self.add(deg, sign, mins, prime)
        self.degrees_counter, self.sign, self.minutes_counter, self.prime = deg, sign, mins, prime
        self.value = 0.0
        self.set_degrees(value)
        self.shift(_v3(at) - self.get_center())
        # the °, the minutes, and the ′ set 5.4 px further right (0.04 u at ROOM): as typeset,
        # the degree sign's box meets the degrees' counter, and `manimgx inspect` reports a
        # glyph through the text at every width (s04.065, s05.047 each moved them so; the
        # integration pass moved it here)
        for part in (sign, mins, prime):
            part.shift(s.u(SIGN_GAP_PX) * m.RIGHT)
        self.set_degrees(value)
        _over(self)

    def set_degrees(self, value: float) -> AngleCounter:
        """Show an angle in degrees, to the nearest minute (instant)."""
        self.value = float(value)
        total = int(round(abs(self.value) * 60))
        d, mnt = divmod(total, 60)
        self.degrees_counter.set_value(d)
        self.minutes_counter.set_value(mnt)
        right = float(self.minutes_counter.get_right()[0])
        k = float(self.sign.width) / self._sign_w0 if self._sign_w0 > 0 else 1.0
        c = self.prime.get_center()
        self.prime.move_to(np.array([right + self._prime_dx * k, c[1], c[2]]))
        return self

    def get_degrees(self) -> float:
        """The angle shown, in degrees."""
        return self.value

    def count_to(self, value: float, *, run_time: float = 1.0,
                 rate_func: Callable[[float], float] = m.smooth) -> m.Animation:
        """Run the angle to `value` from where it stands when the animation begins (a
        procedure; the minutes roll)."""
        return _Count(self, self.get_degrees, self.set_degrees, value, run_time=run_time,
                      rate_func=rate_func)


def angle_counter(at: np.ndarray, *, value: float = 0.5, size: float = 42,
                  shot: Shot | None = None) -> AngleCounter:
    """An angle readout that climbs without retypesetting (library request 55): degrees and
    minutes as two `Counter`s round static ° and ′ (s04.065, s05.047).

    Args:
        at: Its center.
        value: The angle in degrees (0.65 shows "0° 39′").
        size: The Typst size on an 8-unit frame.
        shot: The shot to size for; the current one if None.

    Returns:
        An `AngleCounter` with `set_degrees(x)` (instant) and `count_to(x, run_time=)`.
    """
    return AngleCounter(at, value=value, size=size, shot=shot)


class Courtesy(Sketch):
    """The courtesy device: [0] the dashed ring, [1] the value (text or `.counter`), [2] the
    label."""

    screen_live = False


def courtesy(value: str | int, at: np.ndarray, *, label: str = "by courtesy",
             counter: bool = False, fit: str | int | None = None,
             shot: Shot | None = None) -> Courtesy:
    """The film's one device for courtesy titles (s11 LR3): the value in italic 42 `EDGE`
    inside a dashed `STONE` ellipse (6 on, 6 off, 1.5 px) 24 px clear of it on screen, the
    label in italic 36 `STONE` beneath. Scenes always set it beside the true count (a roman
    `readout`) or a blank field "— — —", never over it.

    Args:
        value: The courtesy value: a number (shown with a thousands comma) or a title.
        at: The value's center.
        label: The label beneath ("by courtesy").
        counter: The value is an italic `Counter` (`.counter`), counting with
            `m.ChangeDecimalToValue(courtesy.counter, 10000)`; it stays centered in the ring.
        fit: The widest value the ring must hold; None for the value itself, or 10,000 for a
            counter (the Chief Circle's sides, § 11).
        shot: The shot to size for; the current one if None.

    Returns:
        A `Courtesy` (`.ring`, `.value`, `.counter`, `.label`); live in the screen layer when
        it counts.
    """
    st = _style()
    s = _shot(shot)
    k = _k(s)
    c = _v3(at)

    def shown(v: str | int) -> str:
        return f"{v:,}" if isinstance(v, (int, np.integer)) else str(v)

    if counter:
        num = Counter(int(value), size=42, commas=True, italic=True, align="center", shot=s)
        num.move_to(c)
        val: m.Mobject = num
        widest = fit if fit is not None else max(int(value), 10000)
    else:
        val = st.text(shown(value), 42, italic=True, color=st.EDGE, shot=s)
        val.move_to(c)
        widest = fit if fit is not None else value
    probe = st.text(shown(widest), 42, italic=True, color=st.EDGE, shot=s)
    w, h = float(probe.width), float(probe.height)
    pad = s.u(24)
    a, b = math.sqrt(2) * (w / 2 + pad), math.sqrt(2) * (h / 2 + pad)
    ring = DashedPath([(_ellipse(c, a, b, 0.0, 2 * np.pi, 160), True)], px=1.5, shot=s)
    lab = st.text(label, 36, italic=True, color=st.STONE, shot=s)
    lab.move_to(c + _p(0.0, -b - 0.10 * k - lab.height / 2))
    g = Courtesy(ring, val, lab)
    g.ring, g.value, g.label = ring, val, lab
    g.counter = num if counter else None
    if counter:
        g.screen_live = True
    return _over(g)


class Tally(Sketch):
    """A tally: its marks are its members, `tally[i]` the i-th (the fifth of each gate the
    slash), then the readout if it has one (`.readout`). `reveal(i)` and `count_to(k)` show
    marks built hidden (`capacity`).

    Live in the screen layer (`screen_live`): its marks are revealed while lines play, by
    `reveal`, `count_to`, or `ChordChart.follow`, which a frame tween of the static layer
    would undo until the line ends."""

    screen_live = True
    marks: list[m.VMobject]
    readout: m.Mobject | None
    count: int

    def reveal(self, i: int, *, run_time: float = 0.3) -> m.Animation:
        """Mark i comes in: a procedure on its stroke opacity alone, so the screen layer can
        carry it while it comes in."""
        mark = self.marks[i]
        self.count = max(self.count, i + 1)

        def alpha() -> float:
            rows = np.asarray(mark.stroke_rgbas, float)
            return float(rows[:, 3].max()) if len(rows) else 0.0

        return _Count(mark, alpha, lambda v: mark.set_stroke(opacity=v), 1.0,
                      run_time=run_time, rate_func=m.smooth)

    def count_to(self, k: int, *, run_time: float = 1.0) -> m.Animation:
        """Marks from the count shown up to k come in at even intervals (procedures)."""
        first, k = self.count, min(int(k), len(self.marks))
        if k <= first:
            return m.Wait(run_time)
        step = run_time / (k - first)
        anims = [m.Succession(m.Wait(step * j), self.reveal(i, run_time=min(0.3, step)))
                 if j else self.reveal(i, run_time=min(0.3, step))
                 for j, i in enumerate(range(first, k))]
        return m.AnimationGroup(*anims)


def tally(n: int, at: np.ndarray, *, label: str = "", capacity: int | None = None,
          shot: Shot | None = None) -> Tally:
    """A tally (§ 3's rebellions, § 10's twenty-three Circles, § 13's weeks): gates of five,
    ten to a row, `STONE` 2 px, each mark its own path; with a `label`, the count and label as
    a readout below ("23 rebellions").

    Args:
        n: The marks shown.
        at: The center of the marks.
        label: Words after the count; "" for no readout.
        capacity: Marks laid out in all (the rest hidden, for `reveal` and `count_to`); None
            for n.
        shot: The shot to size for; the current one if None.

    Returns:
        A `Tally`: `tally[i]` is mark i (fade marks in one by one with `m.FadeIn(tally[i])`
        when the tally is not in the scene, or build it with `capacity` and `reveal`).
    """
    k = _k(shot)
    total = max(int(n), int(capacity or 0))
    hgt, step, gate, row = 0.30 * k, 0.075 * k, 0.48 * k, 0.48 * k
    strokes = []
    for i in range(total):
        g, j = divmod(i, 5)
        r, c = divmod(g, 10)
        x0, y0 = c * gate, -r * row
        if j < 4:
            strokes.append([_p(x0 + j * step, y0 - hgt / 2), _p(x0 + j * step, y0 + hgt / 2)])
        else:
            strokes.append([_p(x0 - 0.04 * k, y0 - hgt * 0.38),
                            _p(x0 + 3 * step + 0.04 * k, y0 + hgt * 0.38)])
    groups = int(math.ceil(total / 5))
    rows_n = int(math.ceil(groups / 10)) if groups else 0
    width = (min(groups, 10) - 1) * gate + 3 * step if groups else 0.0
    height = (rows_n - 1) * row if rows_n else 0.0
    off = _v3(at) - _p(width / 2, -height / 2)
    marks = []
    for i, s_ in enumerate(strokes):
        mk = Lines([[q + off for q in s_]], role="diagram", px=2.0, shot=shot)
        if i >= n:
            mk.set_stroke(opacity=0.0)
        marks.append(mk)
    t = Tally(*marks)
    t.marks, t.readout, t.count = marks, None, int(n)
    if label:
        txt = readout(f"{int(n):,} {label}".strip(), _v3(at), shot=shot)
        bottom = min(mk.get_bottom()[1] for mk in marks) if marks else _v3(at)[1]
        txt.move_to(_p(_v3(at)[0], bottom - 0.18 * k - txt.height / 2))
        t.add(txt)
        t.readout = txt
    return _over(t)


def ruler(a: np.ndarray, b: np.ndarray, *, inches: bool = True,
          shot: Shot | None = None) -> m.VGroup:
    """A Spaceland ruler from `a` to `b` (§ 3: eleven inches to a unit; § 14: the King's
    6·457 inches), ticks on its left side, figures at a spacing that reads at the shot.

    Args:
        a: The zero end.
        b: The other end.
        inches: Marked in inches (11 to a unit); otherwise in tenths of a unit.
        shot: The shot to size for; the current one if None.
    """
    st = _style()
    shot = _shot(shot)
    a, b = _v3(a), _v3(b)
    L = float(np.linalg.norm(b - a))
    d = _unit(b - a)
    n = np.array([-d[1], d[0], 0.0])
    per = 11.0 if inches else 10.0  # marks per unit
    total = L * per
    mark_px = (1.0 / per) / shot.upx  # px between unit marks
    minor = next(s for s in (1, 2, 5, 10, 20, 50, 100, 1000) if s * mark_px >= 6)
    major = next(s for s in (1, 2, 5, 10, 20, 50, 100, 1000, 10000)
                 if s * mark_px >= 80 and s % minor == 0)
    def extent(t: m.Mobject) -> float:  # half the text's size along the normal
        return abs(n[0]) * float(t.width) / 2 + abs(n[1]) * float(t.height) / 2

    lines = [[a, b]]
    labels = m.VGroup()
    for i in range(0, int(np.floor(total + 1e-9)) + 1, minor):
        q = a + d * (i / per)
        big = i % major == 0
        h = shot.u(16 if big else 8)
        lines.append([q, q + n * h])
        if big:
            txt = str(i) if inches else f"{i / 10:g}"
            t = st.text(txt, 32, color=st.STONE, shot=shot)
            # set off by its extent along the normal, not its height: on an upright ruler a
            # two-digit figure otherwise sits over its tick (s04, s12)
            t.move_to(q + n * (h + shot.u(8) + extent(t)))
            labels.add(t)
    g = Sketch(Lines(lines, role="diagram", shot=shot), labels)
    unit = st.text("inches" if inches else "units", 36, italic=True, color=st.STONE, shot=shot)
    unit.move_to((a + b) / 2 - n * (shot.u(10) + extent(unit)))
    g.add(unit)
    return _under(g)


def equal_marks(vertices: Sequence[np.ndarray], *, count: int = 1, closed: bool = True,
                shot: Shot | None = None) -> m.VGroup:
    """Equal-side marks (§ 7): `count` short ticks across the middle of every side.

    Args:
        vertices: The figure's corners in order (two points: one segment).
        count: Ticks per side (one mark, two, three ...).
        closed: Mark the side from the last corner back to the first; False marks only the
            sides between consecutive corners given (two sides of a triangle, s05.035).
        shot: The shot to size for; the current one if None.
    """
    k = _k(shot)
    V = [_v3(v) for v in vertices]
    if len(V) == 2 or not closed:
        sides = list(zip(V[:-1], V[1:]))
    else:
        sides = list(zip(V, V[1:] + V[:1]))
    ticks = []
    for p, q in sides:
        d = _unit(q - p)
        n = np.array([-d[1], d[0], 0.0])
        mid = (p + q) / 2
        for j in range(count):
            off = (j - (count - 1) / 2) * 0.055 * k
            c = mid + d * off
            ticks.append([c - n * 0.07 * k, c + n * 0.07 * k])
    return _over(Sketch(Lines(ticks, role="diagram", shot=shot)))


# ── the strip's companions ──────────────────────────────────────────────────────────────


def _curve_points(rows: np.ndarray, width: float, height: float) -> np.ndarray:
    """Control points of the brightness polyline, baseline at y = 0, x from −w/2 to w/2."""
    from flatland import sight

    v = sight.luma(np.asarray(rows, dtype=float))
    n = len(v)
    x = np.linspace(-width / 2, width / 2, max(n, 2))
    y = height * (v if n > 1 else np.repeat(v, 2))
    pts = np.column_stack([x, y, np.zeros_like(x)])
    a, b = pts[:-1], pts[1:]
    thirds = np.array([0.0, 1 / 3, 2 / 3, 1.0])[None, :, None]
    return (a[:, None, :] + thirds * (b - a)[:, None, :]).reshape(-1, 3)


def brightness_curve(rows: np.ndarray, width: float, height: float, *,
                     shot: Shot | None = None) -> m.VMobject:
    """The brightness of a view (0 to 1) as a `STONE` curve `width` × `height`, its baseline
    at y = 0 and its middle at x = 0 (§ 6: a sharp peak for a Triangle, a broad hump for a
    Pentagon).

    Args:
        rows: (n, 4) RGBA rows from `sight.cast`, or (n,) brightness values.
        width: Its width, in units.
        height: The height of brightness 1, in units.
        shot: The shot to stroke for; the current one if None.
    """
    curve = Lines([], role="diagram", shot=shot)
    curve.set_points(_curve_points(rows, float(width), float(height)))
    curve.joint_type = m.LineJointType.ROUND
    return _over(curve)


class SideView(Sketch):
    """The plane edge-on (§ 16, p. 79): `.line`, `.eye`, `.label`, `.fluid` (None when
    absent); `ripple()` undulates the line."""

    line: m.VMobject
    eye: m.Mobject | None
    label: m.Mobject | None
    fluid: m.VMobject | None

    def ripple(self, run_time: float = 2.0, *, amplitude: float | None = None,
               cycles: float = 3.0) -> m.Animation:
        """A slow traveling undulation of the line ("the vast level surface of what I may
        call a fluid", s16.057): a wave of `cycles` crests over the line, traveling one
        wavelength, swelling, and settling flat again. A pure tween (keyed).

        Args:
            run_time: Seconds.
            amplitude: The crest's height in units; None for 7 px on screen.
            cycles: Crests along the line.
        """
        line = self.line
        pts = np.array(line.points, float)
        anchors = np.vstack([pts[0::4], pts[-1:]])
        x0, x1 = float(anchors[:, 0].min()), float(anchors[:, 0].max())
        y0 = float(anchors[:, 1].mean())
        amp = _style().shot().u(7.0) if amplitude is None else float(amplitude)
        lam = (x1 - x0) / max(0.5, float(cycles))
        keys_n = max(8, int(round(run_time * 12)) + 1)
        keys: list[Any] = [None]
        for i in range(1, keys_n):
            t = i / (keys_n - 1)
            env = math.sin(math.pi * t) ** 2
            q = anchors.copy()
            q[:, 1] = y0 + amp * env * np.sin(2 * np.pi * ((q[:, 0] - x0) / lam - t))
            if i == keys_n - 1:
                q[:, 1] = y0
            frame = line.copy()
            frame.set_points(_straight(q))
            keys.append(frame)
        return m.Transform(line, keys=tuple(keys), run_time=run_time, rate_func=m.linear)


def side_view(width: float = 12.0, *, label: str | None = None, eye: bool = True,
              fluid: bool = False, shot: Shot | None = None) -> SideView:
    """The plane edge-on (§ 16, p. 79): a horizontal line with an eye at its right end looking
    along it, for the book's side views (the Sphere rising through Flatland).

    Args:
        width: The line's length, in units.
        label: A script label at the line's left end ("Flatland"); None for none.
        eye: Whether the eye is drawn.
        fluid: Faint `STONE` hatching below the line, "the vast level surface of what I may
            call a fluid" (s16.056), as `.fluid`.
        shot: The shot to size for; the current one if None.

    Returns:
        A `SideView`: family [0] the line, then the eye, the label, and the fluid where drawn.
    """
    st = _style()
    k = _k(shot)
    w = float(width)
    xs = np.linspace(-w / 2, w / 2, 121)
    line = Lines([[_p(x, 0.0) for x in xs]], role="diagram", shot=shot)
    line.joint_type = m.LineJointType.ROUND
    g = SideView(line)
    g.line, g.eye, g.label, g.fluid = line, None, None, None
    if eye:
        e = eye_glyph(_p(w / 2 + 0.24 * k, 0.0), facing=np.pi, size=0.35 * k, shot=shot)
        g.add(e)
        g.eye = e
    if label:
        t = st.text(label, 36, italic=True, color=st.STONE, shot=shot)
        t.move_to(_p(-w / 2 + t.width / 2, 0.12 * k + t.height / 2))
        g.add(t)
        g.label = t
    if fluid:
        hatch = []
        dx, ln = 0.16 * k, 0.12 * k
        for r, y in enumerate((-0.10 * k, -0.24 * k, -0.38 * k)):
            x = -w / 2 + (0.5 + 0.5 * (r % 2)) * dx
            while x + ln < w / 2:
                hatch.append([_p(x, y), _p(x + ln * 0.8, y - ln * 0.6)])
                x += dx
        fl = Lines(hatch, role="diagram", opacity=0.35, shot=shot)
        g.add(fl)
        g.fluid = fl
    return _over(g)


class SphereSide(Sketch):
    """The book's p. 79 grammar for a Sphere seen side-on: `.outline` (a `STONE` circle),
    `.section` (where the plane's edge-on line cuts it, a flat ellipse along the line, its
    far half dashed and its near half solid), `.slices` (flat ellipses stacked from the
    bottom point to the top point). `follow()` keeps the section on the line while the
    outline moves (an updater); `rise(dy)` moves the Sphere; `at_height(h)` places it.

    Family: [0] outline, [1] section ([0] far half dashed, [1] near half), [2] slices.
    """

    def _geom(self) -> tuple[np.ndarray, float]:
        o = self.outline
        lo, hi = o.points.min(axis=0), o.points.max(axis=0)
        return (lo + hi) / 2, float(hi[0] - lo[0]) / 2

    @property
    def altitude(self) -> float:
        """The center's height above the plane line (h > 0 above); 0 without a plane."""
        c, _ = self._geom()
        return float(c[1] - self.plane_y) if self.plane_y is not None else 0.0

    def _place_section(self, sec: m.VMobject | None = None) -> None:
        sec = self.section if sec is None else sec
        far, near = sec.submobjects
        c, R = self._geom()
        if self.plane_y is None:
            return
        h = self.plane_y - c[1]
        w2 = R * R - h * h
        if w2 <= (0.004 * R) ** 2:
            far.set_stroke(opacity=0.0)
            near.set_stroke(opacity=0.0)
            return
        w = math.sqrt(w2)
        center = _p(c[0], self.plane_y)
        far._cut([(_ellipse(center, w, self.ratio * w, 0.0, np.pi, 48), False)], _style().shot())
        near.set_points(_smooth(_ellipse(center, w, self.ratio * w, np.pi, 2 * np.pi, 24)))
        far.set_stroke(opacity=self._alpha)
        near.set_stroke(opacity=self._alpha)

    def follow(self, plane_y: float | None = None) -> SphereSide:
        """Keep the section on the plane's line while the outline moves (an updater on the
        section: the shot runs frame by frame). Move the Sphere with `rise`, or animate
        `.outline` itself, never the whole group (its updater would be suspended)."""
        if plane_y is not None:
            self.plane_y = float(plane_y)
        self.unfollow()
        self.section.add_updater(lambda sec: self._place_section(sec))
        self._place_section()
        return self

    def unfollow(self) -> SphereSide:
        """Stop following."""
        self.section.clear_updaters()
        return self

    def at_height(self, h: float) -> SphereSide:
        """Place the Sphere's center `h` above the plane's line, at once."""
        c, _ = self._geom()
        dy = (self.plane_y if self.plane_y is not None else c[1]) + float(h) - c[1]
        self.outline.shift(_p(0.0, dy))
        self.slices.shift(_p(0.0, dy))
        self._place_section()
        return self

    def rise(self, dy: float, *, run_time: float = 1.0,
             rate_func: Callable[[float], float] = m.smooth) -> m.Animation:
        """Move the Sphere up by `dy` (down if negative): the outline and slices tween; the
        section is rebuilt on the line each frame when following, else tweened to its new
        width (the inset Sphere of s16.068 rising 0.15 u and back with `m.there_and_back`)."""
        v = _p(0.0, float(dy))
        if self.section.updaters:
            return m.AnimationGroup(
                self.outline.animate(run_time=run_time, rate_func=rate_func).shift(v),
                self.slices.animate(run_time=run_time, rate_func=rate_func).shift(v))

        def moved(s: SphereSide) -> SphereSide:
            s.outline.shift(v)
            s.slices.shift(v)
            s._place_section()
            return s

        return self.animate(moved, run_time=run_time, rate_func=rate_func)


def sphere_side(center: np.ndarray, R: float, *, plane_y: float | None = None,
                slices: int = 0, section_color: Any = None, ratio: float = 0.2,
                shot: Shot | None = None) -> SphereSide:
    """The book's p. 79 grammar (library request 29): a circle outline (`STONE` 1.5 px) and,
    where the plane's horizontal line at `plane_y` cuts it, the section as a flat ellipse
    lying along the line (width the chord, height `ratio` of it), its far (upper) half dashed
    and its near half solid, in `section_color`; `slices=n` stacks n flat `STONE` ellipses from
    the bottom point to the top point (the widest at the middle), far halves dashed.

    Args:
        center: The Sphere's center in the side view.
        R: Its radius there.
        plane_y: The plane's line; None for no section.
        slices: Ellipses in the stack ("many Circles in one", s15.047c; s16.059).
        section_color: `PEARL` by default (the book's plate of s16.076: pass `STONE`).
        ratio: The ellipses' height over width (0.2; p. 79's third section is thinner).
        shot: The shot to size for; the current one if None.

    Returns:
        A `SphereSide` (`.outline`, `.section`, `.slices`; `follow`, `unfollow`, `rise`,
        `at_height`, `.altitude`).
    """
    st = _style()
    c, r = _v3(center), float(R)
    col = st.PEARL if section_color is None else section_color
    outline = _Path(_smooth(np.vstack(_arc(c, r, 0.0, 2 * np.pi, 64))), px=1.5, shot=shot)
    far = DashedPath([(_ellipse(c, r, ratio * r, 0.0, np.pi, 48), False)], color=col, shot=shot)
    near = _Path(_smooth(_ellipse(c, r, ratio * r, np.pi, 2 * np.pi, 24)), color=col, shot=shot)
    section = Sketch(far, near)
    stack = Sketch()
    for i in range(int(slices)):
        y = c[1] - r + 2 * r * (i + 1) / (int(slices) + 1)
        w = math.sqrt(max(0.0, r * r - (y - c[1]) ** 2))
        cc = _p(c[0], y)
        stack.add(Sketch(DashedPath([(_ellipse(cc, w, ratio * w, 0.0, np.pi, 48), False)],
                                    shot=shot),
                         _Path(_smooth(_ellipse(cc, w, ratio * w, np.pi, 2 * np.pi, 24)),
                               shot=shot)))
    g = SphereSide(outline, section, stack)
    g.outline, g.section, g.slices = outline, section, stack
    g.plane_y = None if plane_y is None else float(plane_y)
    g.ratio = float(ratio)
    g._alpha = 1.0
    if g.plane_y is None:
        far.set_stroke(opacity=0.0)
        near.set_stroke(opacity=0.0)
    else:
        g._place_section()
    _over(g)
    section.set_z_index(st.Z.OVER + 0.01)  # over the slice it lies on (s15.047c, s16.059)
    return g


def _clip_polyline(pts: np.ndarray, c: np.ndarray, r: float) -> list[list[np.ndarray]]:
    """The parts of a polyline inside the circle (c, r)."""
    pieces: list[list[np.ndarray]] = []
    cur: list[np.ndarray] = []
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        f = a - c
        A = float(d @ d)
        if A < 1e-18:
            continue
        B = 2 * float(f @ d)
        C = float(f @ f) - r * r
        disc = B * B - 4 * A * C
        if disc <= 0:
            if cur:
                pieces.append(cur)
                cur = []
            continue
        s = np.sqrt(disc)
        t0, t1 = max(0.0, (-B - s) / (2 * A)), min(1.0, (-B + s) / (2 * A))
        if t0 >= t1:
            if cur:
                pieces.append(cur)
                cur = []
            continue
        p0, p1 = a + t0 * d, a + t1 * d
        if cur and np.allclose(cur[-1], p0, atol=1e-9):
            cur.append(p1)
        else:
            if cur:
                pieces.append(cur)
            cur = [p0, p1]
        if t1 < 1.0:
            pieces.append(cur)
            cur = []
    if cur:
        pieces.append(cur)
    return pieces


def _leaf_polylines(leaf: m.VMobject, samples: int = 6) -> list[np.ndarray]:
    """A path's subpaths as polylines (curves sampled)."""
    pts = np.asarray(leaf.points, float)
    if len(pts) < 4:
        return []
    cubics = pts[: len(pts) // 4 * 4].reshape(-1, 4, 3)
    t = np.linspace(0, 1, samples + 1)[:, None]
    polys: list[np.ndarray] = []
    cur: list[np.ndarray] = []
    for c in cubics:
        straight = np.allclose(c[1], c[0] + (c[3] - c[0]) / 3, atol=1e-7) and \
            np.allclose(c[2], c[0] + 2 * (c[3] - c[0]) / 3, atol=1e-7)
        seg = ([c[0], c[3]] if straight else list(
            (1 - t) ** 3 * c[0] + 3 * (1 - t) ** 2 * t * c[1] + 3 * (1 - t) * t**2 * c[2] + t**3 * c[3]))
        if cur and np.allclose(cur[-1], seg[0], atol=1e-9):
            cur.extend(seg[1:])
        else:
            if len(cur) > 1:
                polys.append(np.array(cur))
            cur = list(seg)
    if len(cur) > 1:
        polys.append(np.array(cur))
    return polys


class _Dots(m.VMobject):
    """Small filled circles in one path (the lens's vertex dots, eight arcs each):
    `m.Indicate` grows and recolors each dot about its own center, as a pulse of the points
    themselves (scaling the path whole would spread them off their corners, s11.012)."""

    @m.override_animation(m.Indicate)
    def _indicate(self, scale_factor: float = 1.2, color: Any = None,
                  **kwargs: Any) -> m.Animation:
        kwargs.setdefault("rate_func", m.there_and_back)

        def grown(mob: m.Mobject) -> m.Mobject:
            pts = np.asarray(mob.points, float)
            if len(pts) and len(pts) % 32 == 0:
                each = pts.reshape(-1, 32, 3)
                mid = each[:, 0::4].mean(axis=1, keepdims=True)
                mob.set_points((mid + (each - mid) * float(scale_factor)).reshape(-1, 3))
            if color is not None:
                mob.set_fill(color)
            return mob

        return m.Transform(self, keys=(None, grown), **kwargs)


class Magnifier(Sketch):
    """A lens (§ 11): family [0] the lens's ground, [1] `.content` (the magnified copy), [2]
    the lens, [3] the spot, [4] the tangent lines, [5] `.veil` (the haze band), [6]
    `.vertices` (`EYE` dots at the polygon's vertices inside the lens)."""

    content: m.VGroup
    vertices: m.VMobject
    veil: m.VMobject
    level: float

    def set_veil(self, v: float) -> Magnifier:
        """Lay the veil of mystery at `v` (0 to 1, at once): the facets and dots fade to
        1 − v and the luminous band rises to 0.10 · v (at 1 nothing can be counted)."""
        v = min(1.0, max(0.0, float(v)))
        for leaf in self.content.family_members_with_points():
            base = getattr(leaf, "_base_alpha", None)
            if base is not None:
                _set_leaf_alpha(leaf, base, 1.0 - v)
        for leaf in (self.vertices,):
            base = getattr(leaf, "_base_alpha", None)
            if base is not None and leaf.has_points():
                _set_leaf_alpha(leaf, base, 1.0 - v)
        if self.veil.has_points():
            self.veil.set_stroke(opacity=0.10 * v)
        self.level = v
        return self

    def veil_to(self, v: float, *, run_time: float = 1.0) -> m.Animation:
        """The veil rising (or lifting) to `v` (a pure tween)."""
        return self.animate(lambda mag: mag.set_veil(v), run_time=run_time)

    def fatten_dots(self, factor: float = 2.0) -> Magnifier:
        """The vertex dots (`vertices=True`) made `factor` times wider about their own
        centers, those that would then cross the lens's rim left out (instant; returns the
        lens). The 2 px dots do not read on the magnified edge and its glow, so a many-sided
        Priest's facets look like a smooth arc without them: § 11's operation (factor 2.25)
        and s12.037 (1.8) wrote this helper each (integration pass)."""
        dots = self.vertices
        pts = np.asarray(dots.points, float)
        if not len(pts) or len(pts) % 32:
            return self
        each = pts.reshape(-1, 32, 3)
        mid = each[:, 0::4].mean(axis=1, keepdims=True)
        big = mid + (each - mid) * float(factor)
        c = np.asarray(self[0].get_center(), float)
        R = 0.985 * float(self[0].width) / 2
        r = float(np.linalg.norm((each[0, 0] - mid[0, 0])[:2])) * float(factor)
        keep = np.linalg.norm((mid[:, 0, :2] - c[:2]), axis=1) < R - r
        if keep.any():
            dots.set_points(big[keep].reshape(-1, 3))
        return self

    def midpoints(self) -> list[np.ndarray]:
        """The magnified facets' midpoints inside the lens (s11.026: a new vertex at each)."""
        return [np.array(q) for q in getattr(self, "_midpoints", [])]


def magnifier(target: m.Mobject, center: np.ndarray, *, zoom: float = 8.0,
              radius: float = 1.2, at: np.ndarray, vertices: bool = False, veil: float = 0.0,
              shot: Shot | None = None) -> Magnifier:
    """A lens (§ 11's close look at a Circle's sides): a circle at `at` holding a copy of
    `target` around `center`, scaled by `zoom` and clipped to the lens, joined to the spot it
    magnifies by two tangent lines. A Priest swaps to his `facets()` inside the lens, so the
    sides resolve. Strokes keep their widths, so the magnified edge stays crisp.

    Args:
        target: What to magnify (a Figure, a path, a group).
        center: The point magnified.
        zoom: The magnification.
        radius: The lens's radius, in units.
        at: The lens's center.
        vertices: Mark each polygon vertex inside the lens with a tiny `EYE` dot (2 px), so
            a 300-gon's facets read at zoom 16 (library request 57).
        veil: The veil of mystery, 0 to 1 (`set_veil`, `veil_to`).
        shot: The shot to stroke for; the current one if None.

    Returns:
        A `Magnifier` (`.content`, `.vertices`, `.veil`; `veil_to`, `set_veil`,
        `midpoints`).
    """
    st = _style()
    s = _shot(shot)
    c0, c1 = _v3(center), _v3(at)
    R = float(radius)
    zoom = float(zoom)
    swap = callable(getattr(target, "facets", None))
    content = m.VGroup()
    leaves = list(target.family_members_with_points())
    facets = None
    if swap:  # the Priest's body and glow become polygons of his side count
        facets = target.facets()
        leaves = []
        for leaf in target.family_members_with_points():
            if isinstance(leaf, m.Circle) and not isinstance(leaf, m.Dot):
                f = facets.copy()
                f.match_style(leaf)
                leaves.append(f)
            else:
                leaves.append(leaf)
    clip = R * 0.985
    band_src: list[np.ndarray] = []
    for leaf in leaves:
        if not isinstance(leaf, m.VMobject):
            continue
        sw = float(leaf.stroke_width)
        rows = np.asarray(leaf.stroke_rgbas, float)
        bw = float(leaf.background_stroke_width or 0.0)
        brows = np.asarray(leaf.background_stroke_rgbas, float)
        visible_stroke = (sw > 0 and len(rows) and float(rows[:, 3].max()) > 0) or (
            bw > 0 and len(brows) and float(brows[:, 3].max()) > 0)
        filled = float(np.asarray(leaf.fill_rgbas, float)[:, 3].max()) > 0 if len(
            np.asarray(leaf.fill_rgbas)) else False
        if filled:
            moved = leaf.copy().clear_updaters()
            moved.scale(zoom, about_point=c0).shift(c1 - c0)
            disk = m.Circle(radius=clip).move_to(c1)
            try:
                region = m.Intersection(moved, disk)
                region.match_style(moved)
                region.set_stroke(width=0, opacity=0)
                if region.has_points():
                    content.add(region)
            except Exception:  # noqa: BLE001 (a degenerate shape)
                pass
        if visible_stroke:
            pieces = []
            for poly in _leaf_polylines(leaf):
                q = c1 + (poly - c0) * zoom
                pieces += _clip_polyline(q, c1, clip - max(sw, bw) / 200.0)
            if pieces:
                path = m.VMobject()
                for piece in pieces:
                    path.start_new_path(piece[0])
                    path.add_points_as_corners(piece[1:])
                path.set_fill(opacity=0)
                path.set_stroke(width=sw)
                path.stroke_rgbas = rows
                if bw > 0:
                    path.set_stroke(width=bw, background=True)
                    path.background_stroke_rgbas = brows
                path.joint_type = m.LineJointType.ROUND
                content.add(path)
                if sw > 0 and len(rows) and float(rows[:, 3].max()) > 0.5:
                    band_src = [np.array(pc) for pc in pieces]
    for leaf in content.family_members_with_points():
        leaf._base_alpha = _leaf_alpha(leaf)
    ground = m.Circle(radius=R).move_to(c1).set_stroke(width=0, opacity=0)
    ground.set_fill(st.GROUND, opacity=1.0)
    lens = Lines([_arc(c1, R, 0, 2 * np.pi, 64)], role="diagram", shot=s)
    r0 = R / zoom
    spot = Lines([_arc(c0, r0, 0, 2 * np.pi, 32)], role="diagram", shot=s)
    dvec = c1 - c0
    dist = float(np.linalg.norm(dvec))
    tangents = []
    if dist > R + r0:
        base = np.arctan2(dvec[1], dvec[0])
        phi = np.arccos((r0 - R) / dist)  # the normal to an outer tangent, from c0's side
        for sgn in (1, -1):
            ang = base + sgn * phi
            u = _p(np.cos(ang), np.sin(ang))
            tangents.append([c0 + u * r0, c1 + u * R])
    tl = Lines(tangents, role="diagram", shot=s)
    # the veil's band: a wide EDGE stroke along the magnified edge, clipped inside the lens
    band = m.VMobject()
    band_w = s.u(40)
    if band_src:
        for pc in band_src:
            for piece in _clip_polyline(np.array(pc), c1, max(0.0, R - band_w / 2)):
                band.start_new_path(piece[0])
                band.add_points_as_corners(piece[1:])
    band.set_fill(opacity=0)
    band.set_stroke(st.EDGE, width=s.sw(40), opacity=0.0)
    band.joint_type = m.LineJointType.ROUND
    band.cap_style = m.CapStyleType.ROUND
    # the vertex dots
    dots = _Dots()
    mids: list[np.ndarray] = []
    corners = None
    if facets is not None:
        corners = np.asarray(facets.points[0::4], float)
    elif _is_figure(target):
        corners = np.asarray(target.vertices(), float)
    else:
        lv = [x for x in target.family_members_with_points() if isinstance(x, m.VMobject)]
        if lv:
            corners = np.asarray(lv[0].points[0::4], float)
    if corners is not None and len(corners) >= 2:
        mag = c1 + (corners - c0) * zoom
        dr = s.u(2.0)
        closed = np.vstack([mag, mag[:1]])
        for a, b in zip(closed[:-1], closed[1:]):
            mid = (a + b) / 2
            if np.linalg.norm(mid - c1) < clip - dr:
                mids.append(mid)
        if vertices:
            rings_pts = [_circle_curve(dr, 8) + q for q in mag
                         if np.linalg.norm(q - c1) < clip - dr]
            if rings_pts:
                dots.set_points(np.concatenate(rings_pts))
    dots.set_fill(st.EYE, opacity=1.0 if dots.has_points() else 0.0)
    dots.set_stroke(width=0, opacity=0)
    if dots.has_points():
        dots._base_alpha = _leaf_alpha(dots)
    g = Magnifier(ground, content, lens, spot, tl, band, dots)
    g.content, g.vertices, g.veil, g.level = content, dots, band, 0.0
    g._midpoints = mids
    ground.set_z_index(st.Z.OVER)
    content.set_z_index(st.Z.OVER + 0.5)
    band.set_z_index(st.Z.OVER + 0.6)
    dots.set_z_index(st.Z.OVER + 0.7)
    for mob in (lens, spot, tl):
        mob.set_z_index(st.Z.OVER + 1)
    if veil:
        g.set_veil(veil)
    return g


# ── rings, flickers, sweeps, dissolves ──────────────────────────────────────────────────


def _circle_curve(r: float, n: int = 16) -> np.ndarray:
    """A circle of radius r about the origin as n equal cubic arcs (exact quarter-ish arcs),
    so a dash window over it gives equal dashes."""
    h = 4.0 / 3.0 * math.tan(math.pi / (2 * n))
    out = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0 = _p(math.cos(a0), math.sin(a0))
        p3 = _p(math.cos(a1), math.sin(a1))
        t0 = _p(-math.sin(a0), math.cos(a0))
        t1 = _p(-math.sin(a1), math.cos(a1))
        out += [p0, p0 + h * t0, p3 - h * t1, p3]
    return np.array(out) * r


class _RingTween(m.Transform):
    """A ring that grows from r0 to r1 (and back, when returning) while it fades: its center
    is read when it begins (`source()`); `watch` stands among its keys until then, so ManimGX
    computes the play frame by frame only when that figure moves earlier in the play (the
    method of `figures.Figure.speak`)."""

    def __init__(self, source: Callable[[], np.ndarray], profile: list[tuple[float, float]],
                 *, color: Any, alpha: float, px: float, dashed: bool, z: float,
                 run_time: float, rate: Callable[[float], float], shot: Shot,
                 watch: Sequence[m.Mobject] = ()) -> None:
        self.source, self.profile = source, profile
        self.alpha, self.dashed, self.shot = float(alpha), bool(dashed), shot
        r_max = max(r for r, _ in profile)
        self._n = 16
        if dashed:
            self._n = max(16, int(math.ceil(2 * math.pi * r_max / shot.u(3.0))) // 8 * 8)
            self._n = min(self._n, 4096)
        r_first = max(profile[0][0], 1e-4)
        ring = m.VMobject()
        ring.set_points(_circle_curve(r_first, self._n))
        ring.set_fill(opacity=0)
        ring.set_stroke(color, width=shot.sw(px), opacity=alpha * profile[0][1])
        ring.set_z_index(z)
        if dashed:
            ring.paint = ring.paint.but(dash=self._dash(r_first))
        watched = tuple(w for w in watch if isinstance(w, m.Mobject))
        keys = watched or (ring.copy(),)
        super().__init__(ring, keys=(None, *keys), run_time=run_time, rate_func=rate,
                         introducer=True, remover=True)

    def _dash(self, r: float) -> tuple[float, float, float]:
        circ = 2 * math.pi * max(r, 1e-6)
        n = max(1, int(round(circ / self.shot.u(12.0))))
        return (1.0 / n, 0.5, 0.0)

    def begin(self) -> None:
        at = _v3(self.source())
        ring = self.mobject
        frames = []
        for r, a in self.profile:
            f = ring.copy()
            f.set_points(_circle_curve(max(r, 1e-4), self._n) + at)
            f.set_stroke(opacity=self.alpha * a)
            if self.dashed:
                f.paint = f.paint.but(dash=self._dash(r))
            frames.append(f)
        ring.set_points(frames[0].points)
        ring.set_stroke(opacity=self.alpha * self.profile[0][1])
        if self.dashed:
            ring.paint = ring.paint.but(dash=self._dash(self.profile[0][0]))
        self.keys = (None, *frames[1:])
        super().begin()


def rings(at: np.ndarray | m.Mobject, *, count: int = 2, r0: float = 0.1, r1: float = 0.9,
          run_time: float = 1.1, gap: float = 0.25, color: Any = None, opacity: float = 0.30,
          px: float = 1.5, dashed: bool = False, returning: bool = False,
          z: float | None = None, shot: Shot | None = None) -> m.Animation:
    """Speech rings with no figure behind them (library request 6): the herald, voices in the
    street, remembered laughter, news spreading over a map. Each circle starts `gap` s after
    the last, grows from `r0` to `r1` while fading from `opacity` to 0 (`rush_from`, as
    `Figure.speak`'s), introduced and removed by the animation: pure tweens.

    Args:
        at: The center: a point, or a figure (its eye point when each ring begins; the play
            then runs frame by frame only if the figure moves earlier in it).
        count: Rings.
        r0: The first radius, in units.
        r1: The last radius (90 at CITY for news; dashes stay 6 px as a dashed ring grows).
        run_time: Seconds each ring lives.
        gap: Seconds between rings.
        color: `EDGE`, or `STONE` when dashed.
        opacity: The rings' starting opacity.
        px: Stroke width in px.
        dashed: `STONE` dashes, 6 px on and 6 off: imagined sound or thought, a purge's front.
        returning: Each ring grows out and closes back in, fading only as it returns ("what
            It utters, that It hears", § 20).
        z: Their z-index; `Z.UNDER` (as `Figure.speak`'s: under figures, over houses).
        shot: The shot to stroke for; the current one if None.

    Returns:
        The rings, one animation of `run_time + gap · (count − 1)` s.
    """
    st = _style()
    s = _shot(shot)
    col = (st.STONE if dashed else st.EDGE) if color is None else color
    zz = st.Z.UNDER if z is None else z
    r0, r1 = float(r0), float(r1)
    if returning:
        n = 9
        profile = []
        for i in range(n):
            t = i / (n - 1)
            r = r0 + (r1 - r0) * math.sin(math.pi * t)
            a = 1.0 if t < 0.75 else max(0.0, 1.0 - (t - 0.75) / 0.25)
            profile.append((r, a))
        rate: Callable[[float], float] = m.linear
    elif dashed:
        ratio = max(r1, r0) / max(min(r1, r0), 1e-6)
        n = int(min(24, max(2, math.ceil(4 * math.log2(max(ratio, 1.0))) + 2)))
        profile = [(r0 + (r1 - r0) * i / (n - 1), 1.0 - i / (n - 1)) for i in range(n)]
        rate = m.rush_from
    else:
        profile = [(r0, 1.0), (r1, 0.0)]
        rate = m.rush_from
    if _is_figure(at):
        fig = at
        held: dict[str, np.ndarray] = {}

        def first() -> np.ndarray:
            held["at"] = _v3(fig.eye_point())
            return held["at"]

        def later() -> np.ndarray:
            return held["at"] if "at" in held else first()

        sources = [first] + [later] * max(0, int(count) - 1)
        watch: tuple[m.Mobject, ...] = (fig,)
    else:
        q = _v3(at)
        sources = [lambda: q] * max(0, int(count))
        watch = ()
    parts: list[m.Animation] = []
    for i, src in enumerate(sources):
        ring = _RingTween(src, profile, color=col, alpha=opacity, px=px, dashed=dashed, z=zz,
                          run_time=run_time, rate=rate, shot=s, watch=watch if i == 0 else ())
        parts.append(ring if i == 0 else m.Succession(m.Wait(gap * i), ring))
    if not parts:
        return m.Wait(run_time)
    return parts[0] if len(parts) == 1 else m.AnimationGroup(*parts)


def flicker(a: m.Mobject, b: m.Mobject | None = None, *, rate: float = 4.0,
            run_time: float = 2.0) -> m.Animation:
    """Two outlines or readouts alternating (library request 56): `a` and `b` swap every
    1/`rate` s (or `a` against nothing), ending as they began, `a` shown; pure tweens.

    Args:
        a: Shown first and last (stays in the scene; never fades by halves).
        b: Shown in turn with it, introduced and removed by the animation (its own look is
            kept), or None.
        rate: Swaps a second.
        run_time: Seconds.

    Returns:
        The flicker.
    """
    n = 2 * max(1, int(round(rate * run_time / 2)))

    def q(t: float) -> float:
        return 0.0 if t >= 1.0 else float(int(t * n) % 2)

    def q_b(t: float) -> float:
        return 1.0 if t >= 1.0 else q(t)

    parts: list[m.Animation] = [m.Transform(a, keys=(None, _hidden(a)), run_time=run_time,
                                            rate_func=q)]
    if b is not None:
        parts.append(m.Transform(b, keys=(_hidden(b), b.copy()), run_time=run_time,
                                 rate_func=q_b, introducer=True, remover=True))
    return m.AnimationGroup(*parts)


def _sample_points(mob: m.Mobject, wakes: int) -> tuple[list[np.ndarray], np.ndarray | None,
                                                        bool]:
    """Points along a dot, segment, or polygon for `sweep`'s wakes, its outline (None for a
    dot), and whether it is closed."""
    if _is_figure(mob):
        poly = np.asarray(mob.vertices(), float)
        closed = len(poly) > 2
    else:
        leaves = [x for x in mob.family_members_with_points() if isinstance(x, m.VMobject)]
        subs = _subpaths(leaves[0].points) if leaves else []
        if not subs:
            return [_v3(mob.get_center())], None, False
        poly, closed = subs[0]
        if closed:
            poly = poly[:-1]
    small = max(float(mob.width), float(mob.height)) < 0.2 * _k()
    leaves = [x for x in mob.family_members_with_points() if isinstance(x, m.VMobject)]
    dot_like = isinstance(mob, m.Dot) or (not _is_figure(mob) and leaves
                                         and all(isinstance(x, m.Dot) for x in leaves))
    if dot_like or (closed and small) or _length(poly) < 1e-3:
        return [_v3(mob.get_center())], None, False
    ring = np.vstack([poly, poly[:1]]) if closed else poly
    if wakes <= 1:
        pts = [_resample(ring, 2)[1]] if not closed else [poly[0]]
    elif closed:
        pts = list(_resample(ring, wakes)[:-1])
    else:
        pts = list(_resample(ring, wakes - 1))
    return pts, np.asarray(poly, float), closed


def _hull(points: np.ndarray) -> np.ndarray:
    """The convex hull of points in the plane, counterclockwise (Andrew's monotone chain)."""
    P = sorted(map(tuple, np.round(points[:, :2], 12)))
    if len(P) < 3:
        return np.array([[x, y, 0.0] for x, y in P])

    def cross(o: tuple, a: tuple, b: tuple) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple] = []
    for q in P:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    upper: list[tuple] = []
    for q in reversed(P):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return np.array([[x, y, 0.0] for x, y in lower[:-1] + upper[:-1]])


def sweep(mob: m.Mobject, shift: np.ndarray, *, wakes: int = 7, luminous: bool = True,
          fill: float = 0.05, run_time: float = 2.0,
          rate_func: Callable[[float], float] = m.smooth, dashed: bool = False,
          shot: Shot | None = None) -> tuple[m.Animation, m.VGroup]:
    """A dot, segment, or polygon moved by `shift` while `wakes` points of it leave straight
    trails and the swept region fills faintly (library request 28): a Point makes a Line, a
    Line a Square (§ 15, § 16; § 14's completion). The trails start where `mob` stands when
    this is called.

    Args:
        mob: What moves (a dot, a segment, a polygon or figure); it is shifted.
        shift: The move.
        wakes: Trails, evenly spaced along it (1: its middle, or a dot's center; 2: its ends).
        luminous: Trails drawn as people are (`EDGE`, the glow); otherwise `STONE` 1.5 px.
        fill: The swept region's fill opacity (`EDGE` when luminous, else `STONE`); 0 for
            none.
        run_time: Seconds.
        rate_func: The easing (`smooth`).
        dashed: `STONE` trails dashed 6 px on, 6 off, drawn as they grow (a supposed sweep:
            s14.095's dashed square); it overrides `luminous`.
        shot: The shot to stroke for; the current one if None.

    Returns:
        (the animation, a pure tween; the swept group: `.wakes` (each trail its own part, so
        they can pulse in turn), `.fill`), both introduced by the animation and left in place.
    """
    st = _style()
    s = _shot(shot)
    v = _v3(shift)
    luminous = bool(luminous) and not dashed
    pts, poly, closed = _sample_points(mob, max(1, int(wakes)))
    wake_group = Sketch()
    anims: list[m.Animation] = [mob.animate(run_time=run_time, rate_func=rate_func).shift(v)]
    for q in pts:
        start = _straight(np.array([q, q + v * 1e-4]))
        end = _straight(np.array([q, q + v]))
        if dashed:  # drawn along its length as it grows, so the dashes stand still
            w = DashedPath([(np.array([q, q + v]), False)], shot=s)
            wake_group.add(w)
            anims.append(m.Create(w, run_time=run_time, rate_func=rate_func))
            continue
        if luminous:
            w = _Luminous(start, shot=s)
            target = w.copy()
            for leaf in target.family_members_with_points():
                leaf.set_points(end)
        else:
            w = Lines([[q, q + v * 1e-4]], role="diagram", shot=s)
            target = w.copy()
            target.set_points(end)
        wake_group.add(w)
        anims.append(m.Transform(w, target, run_time=run_time, rate_func=rate_func,
                                 introducer=True))
    region = m.VMobject()
    if poly is not None and fill > 0:
        moved = poly + v
        hull = _hull(np.vstack([poly, moved]))
        # each hull vertex comes from the moving copy (front) or stays (back)
        front = np.array([min(np.linalg.norm(moved - h, axis=1)) < min(
            np.linalg.norm(poly - h, axis=1)) for h in hull])
        start_v = np.where(front[:, None], hull - v, hull)
        ring_s = np.vstack([start_v, start_v[:1]])
        ring_e = np.vstack([hull, hull[:1]])
        region.set_points(_straight(ring_s))
        region.set_fill(st.EDGE if luminous else st.STONE, opacity=float(fill))
        region.set_stroke(width=0, opacity=0)
        target = region.copy()
        target.set_points(_straight(ring_e))
        anims.append(m.Transform(region, target, run_time=run_time, rate_func=rate_func,
                                 introducer=True))
    region.set_z_index(st.Z.UNDER)
    wake_group.set_z_index(st.Z.OVER)
    group = Sketch(region, wake_group)
    group.fill, group.wakes = region, wake_group
    return m.AnimationGroup(*anims), group


def _periods(poly: np.ndarray, closed: bool, P: float) -> tuple[np.ndarray, int]:
    """A subpath cut into whole periods of four equal pieces: (anchors, periods)."""
    L = _length(poly)
    k = max(1, int(round(L / P)))
    return _resample(poly, 4 * k), k


def _parents(root: m.Mobject) -> dict[int, m.Mobject]:
    """Each member of a family, by id, mapped to the member holding it."""
    out: dict[int, m.Mobject] = {}
    stack = [root]
    while stack:
        mob = stack.pop()
        for sub in mob.submobjects:
            out[id(sub)] = mob
            stack.append(sub)
    return out


def _cut_periods(points: np.ndarray, P: float) -> list[np.ndarray]:
    """A path's subpaths cut into whole periods of four equal straight pieces: one array of
    five anchors per period."""
    periods = []
    for poly, closed in _subpaths(points):
        anchors, k = _periods(poly, closed, P)
        for j in range(k):
            a = anchors[4 * j: 4 * j + 5]
            if len(a) == 5:
                periods.append(a)
    return periods


def _set_periods(path: m.VMobject, periods: Sequence[np.ndarray], duty: float) -> np.ndarray:
    """Lay periods into a path, which looks the same (`duty` 1: solid; 0.5: dashed 6 on 6
    off), and return its points."""
    base = np.concatenate([_straight(a) for a in periods])
    path.set_points(base)
    path.paint = path.paint.but(dash=(4.0 / (len(base) // 4), duty, 0.0))
    return base


def _frame_shot(anim: m.Animation) -> Shot:
    """The shot of the frame as it is now in the scene an animation plays in (mid-zoom too);
    the current shot outside a scene."""
    st = _style()
    sc = getattr(anim, "_scene", None)
    width = None
    measure = getattr(sc, "_frame_width", None)
    if callable(measure):
        try:
            width = float(measure())
        except Exception:  # noqa: BLE001 (a scene without a frame yet)
            width = None
    if width is None:
        frame = getattr(getattr(sc, "camera", None), "frame", None)
        width = float(frame.width) if frame is not None else None
    return st.Shot(width) if width and width > 0 else st.shot()


class _DissolveTween(m.Transform):
    """A part of a dissolve: its keyframes are made when it begins, from the part as it
    stands then (`_Dissolve.keys_for`), so moves, fades, and redrawings earlier in the same
    line are where it breaks from."""

    def __init__(self, plan: _Dissolve, index: int, mob: m.Mobject, *, run_time: float,
                 introducer: bool = False, remover: bool = False) -> None:
        self.plan, self.index = plan, int(index)
        super().__init__(mob, keys=(None, None), run_time=run_time, rate_func=m.linear,
                         introducer=introducer, remover=remover)

    def begin(self) -> None:
        self.keys = (None, *self.plan.keys_for(self))
        super().begin()


class _Dissolve:
    """A dissolve's parts and timing, made when `dissolve` is called; its keyframes, made
    when its first part begins (all begin together), from every part as it stands then."""

    def __init__(self, vm: m.Mobject, *, shot: Shot | None, run: float, hold: float,
                 delay: float, origin: np.ndarray | None, speed: float | None, seed: int,
                 t_last: float, total: float, keys_n: int) -> None:
        self.vm, self.shot, self.run, self.hold = vm, shot, float(run), float(hold)
        self.delay, self.origin, self.speed, self.seed = float(delay), origin, speed, int(seed)
        self.t_last, self.total, self.keys_n = float(t_last), float(total), int(keys_n)
        # (kind, mobject, info): "copy" (a figure's dashed outline), "path" (a stroked path
        # cut into periods), "fill" (a filled shape drifting whole)
        self.items: list[tuple[str, m.Mobject, dict[str, Any]]] = []
        self._keys: dict[int, list[m.Mobject]] = {}
        self._begun: set[int] = set()

    def keys_for(self, tween: _DissolveTween) -> list[m.Mobject]:
        if not self._keys or id(tween) in self._begun:  # the first part of a run begins
            self._begun = set()
            self._keys = self._make(tween)
        self._begun.add(id(tween))
        return self._keys[tween.index]

    def _make(self, tween: _DissolveTween) -> dict[int, list[m.Mobject]]:
        s = self.shot if self.shot is not None else _frame_shot(tween)
        P, cap, run, hold = s.u(12.0), s.u(36.0), self.run, self.hold
        rng = np.random.default_rng(self.seed)
        org = self.origin
        v_front = float(self.speed) if (org is not None and self.speed) else None
        # every part's periods as it stands now: cut again only if it changed its points
        # (an updater redrew it) or the width the dashes are seen at differs
        cut: list[list[np.ndarray] | None] = []
        for kind, mob, info in self.items:
            if kind == "fill":
                cut.append(None)
                continue
            if kind == "copy":
                pts = np.concatenate([leaf.points for leaf in _outline_leaves(info["figure"])
                                      if leaf.has_points()] or [np.zeros((0, 3))])
                periods = _cut_periods(pts, P)
                if periods:
                    _set_periods(mob, periods, 0.5)
            else:
                pts = np.asarray(mob.points, float)
                same = len(pts) == info["n"] and abs(P / info["P"] - 1.0) < 0.1
                if same and len(pts) % 16 == 0 and len(pts):
                    cub = pts.reshape(-1, 4, 4, 3)
                    periods = [np.vstack([c[:, 0], c[-1:, 3]]) for c in cub]
                else:
                    periods = _cut_periods(pts, P)
                    if periods:
                        base = _set_periods(mob, periods, info["duty"])
                        info["n"], info["P"] = len(base), P
            cut.append(periods)
        pts_all = [x.points for x in self.vm.family_members_with_points() if x.has_points()]
        pts_all += [mob.points for kind, mob, _ in self.items
                    if kind == "copy" and mob.has_points()]
        if pts_all:
            stack_ = np.vstack(pts_all)
            center = (stack_.min(axis=0) + stack_.max(axis=0)) / 2
        else:
            center = np.zeros(3)

        def t_break(q: np.ndarray) -> float:
            if v_front is None or org is None:
                return self.delay
            return min(self.t_last, self.delay + float(np.linalg.norm((q - org)[:2])) / v_front)

        def drift_of(q: np.ndarray) -> np.ndarray:
            d = q - center
            dist = float(np.linalg.norm(d[:2]))
            u = _unit(d) if dist > 1e-9 else _unit(_p(*rng.normal(size=2)))
            mag = min(cap, rng.uniform(0.05, 0.3) * min(dist if dist > 1e-9 else cap, cap / 0.3))
            return u * mag + _p(-u[1], u[0]) * rng.uniform(-0.25, 0.25) * mag

        def ease(x: np.ndarray) -> np.ndarray:
            x = np.clip(x, 0.0, 1.0)
            return 1.0 - (1.0 - x) ** 2

        times = np.linspace(0.0, self.total, self.keys_n)
        out: dict[int, list[m.Mobject]] = {}
        for i, ((kind, mob, info), periods) in enumerate(zip(self.items, cut)):
            if kind == "fill":
                c = mob.get_center()
                d = drift_of(c)
                tbl = t_break(c)
                k0 = mob.copy()
                keys = []
                for t in times[1:]:
                    prog = float(ease(np.array([(t - tbl) / run]))[0])
                    f = k0.copy().shift(d * prog)
                    _times_alpha(f, 1.0 - (1.0 - hold) * prog)
                    keys.append(f)
                out[i] = keys
                continue
            if not periods:
                out[i] = [mob.copy()]
                continue
            base = np.asarray(mob.points, float)
            tb = np.array([t_break(a[2]) for a in periods])
            drifts = np.array([drift_of(a[2]) for a in periods])
            rows = np.asarray(mob.stroke_rgbas, float)
            alpha = float(rows[:, 3].max()) if len(rows) else 1.0
            n_curves = len(base) // 4
            duty0 = 0.5 if (kind == "copy" or info["duty"] < 1.0) else 1.0
            disp = np.repeat(drifts, 16, axis=0)
            t_first, t_mid = float(tb.min()), float(np.median(tb))
            keys = []
            for t in times[1:]:
                prog = ease((t - tb) / run)
                frame = mob.copy()
                frame.set_points(base + disp * np.repeat(prog, 16)[:, None])
                gate = float(np.clip((t - t_first) / (0.2 * run), 0.0, 1.0))
                duty = duty0 - (duty0 - 0.5) * gate
                frame.paint = frame.paint.but(dash=(4.0 / n_curves, duty, 0.0))
                fade = 1.0 - (1.0 - hold) * float(ease(np.array([(t - t_mid) / run]))[0])
                frame.set_stroke(opacity=alpha * fade)
                keys.append(frame)
            out[i] = keys
        return out


def dissolve(vm: m.Mobject, *, run_time: float = 2.5, origin: np.ndarray | None = None,
             speed: float | None = None, hold: float = 0.0, seed: int = 0, pieces: int = 300,
             delay: float = 0.0, shot: Shot | None = None) -> m.Animation:
    """A drawing breaking into dashes that drift apart and fade, in the manner of the p. 108
    tailpiece's dissolving clouds (library request 58): each stroked path goes dashed (6 px
    on, 6 off), then every dash drifts outward from the drawing's center (0.05 to 0.3 of its
    distance from it, at most 36 px) and fades to `hold` of its own opacity; filled shapes
    (letters, dots) drift and fade whole; a figure fades out and is taken from the scene while
    a dashed copy of its outline breaks up in its place.

    It breaks the drawing as it stands when it begins: the dashes, their drift, and their
    opacity are made then, so a path moved, faded, or redrawn earlier in the same line breaks
    from where it is (s21.013, s22.011). The paths dissolve in place: when this is called,
    `vm`'s paths are cut into dashable pieces that look the same, and its members stay where
    they are (in a group, the screen layer, pinned in 3D). With `origin` and `speed`, a front
    grows from `origin` and each dash breaks when it arrives; a path held in a group is then
    split there into at most `pieces` paths by distance from `origin` (a town at
    `detail="plan"`: so the front reads and the shot keeps its leaf budget, bible § 13.2).

    A dissolve that plays during a zoom must begin with the zoom (on the same cue: tweens
    begun together compose, so the zoom keeps restroking the dashes); hold its breaking back
    with `delay`, and cut its dashes for the shot they are seen at with `shot=`.

    Args:
        vm: What dissolves: a path, a group, a building, a figure, a town plan, a cloud.
        run_time: Seconds each dash takes to break and fade.
        origin: Where the front starts; None: everything breaks at once.
        speed: The front's speed in u/s (with `origin`).
        hold: The opacity left, as a fraction of each part's own (0: invisible).
        seed: The drift's seed.
        pieces: At most this many paths with a front.
        delay: Seconds before anything breaks (the dashed copy standing, unchanged).
        shot: The shot whose 6 px the dashes are cut for; None: the frame's width when the
            dissolve begins.

    Returns:
        The dissolve, pure tweens all beginning together, lasting `delay` + the front's
        travel + `run_time`.
    """
    s = _shot(shot)
    P = s.u(12.0)
    run = max(1e-3, float(run_time))
    org = None if origin is None else _v3(origin)
    v_front = float(speed) if (org is not None and speed) else None
    figures = [x for x in vm.get_family() if _is_figure(x)]
    in_fig = {id(y) for f in figures for y in f.get_family()}
    leaves = [x for x in vm.family_members_with_points()
              if isinstance(x, m.VMobject) and id(x) not in in_fig]
    stroked, filled = [], []
    for leaf in leaves:
        rows = np.array(leaf.stroke_rgbas, float)
        if float(leaf.stroke_width) > 0 and len(rows) and float(rows[:, 3].max()) > 0:
            stroked.append(leaf)
        else:
            frows = np.array(leaf.fill_rgbas, float)
            if len(frows) and float(frows[:, 3].max()) > 0:
                filled.append(leaf)

    def t_break(q: np.ndarray) -> float:
        if v_front is None or org is None:
            return float(delay)
        return float(delay) + float(np.linalg.norm((q - org)[:2])) / v_front

    # the parts, cut now so they look the same: (path, periods, new, dashed, figure)
    work: list[tuple[m.VMobject, list[np.ndarray], bool, bool, m.Mobject | None]] = []
    for f in figures:
        copy = dashed_copy(f, shot=s)
        periods = _cut_periods(copy.points, P) if copy.has_points() else []
        if periods:
            work.append((copy, periods, True, True, f))
    for leaf in stroked:
        periods = _cut_periods(leaf.points, P)
        if periods:
            work.append((leaf, periods, False, leaf.paint.dash is not None, None))
    centers = [a[2] for _, periods, _, _, _ in work for a in periods]
    t_last = max([t_break(q) for q in centers], default=float(delay))
    total = t_last + run
    keys_n = 6 if v_front is None else int(min(64, max(6, math.ceil(total / 0.2) + 1)))
    plan = _Dissolve(vm, shot=shot, run=run, hold=hold, delay=float(delay), origin=org,
                     speed=speed, seed=seed, t_last=t_last, total=total, keys_n=keys_n)
    bands_per = 1
    if v_front is not None and work:
        bands_per = max(1, int(pieces) // max(1, len(work)))
    parents = _parents(vm)
    anims: list[m.Animation] = []
    for path, periods, new, was_dashed, fig in work:
        duty0 = 0.5 if was_dashed else 1.0
        holder = parents.get(id(path))
        split = bands_per > 1 and not new and holder is not None and len(periods) > 1
        if split:
            tb = np.array([t_break(a[2]) for a in periods])
            n_b = min(bands_per, len(periods))
            edges = np.quantile(tb, np.linspace(0.0, 1.0, n_b + 1))
            band = np.clip(np.searchsorted(edges, tb, side="right") - 1, 0, n_b - 1)
            groups = [np.flatnonzero(band == b) for b in range(n_b)]
            groups = [g for g in groups if len(g)]
        else:
            groups = [np.arange(len(periods))]
        parts = []
        for sel in groups:
            part = path if not split else path.copy()
            base = _set_periods(part, [periods[i] for i in sel], duty0)
            info: dict[str, Any] = {"n": len(base), "P": P, "duty": duty0}
            if new:
                info["figure"] = fig
            part._flat_dissolved = True  # its dashes drift: a restroke keeps them (scene.py)
            plan.items.append(("copy" if new else "path", part, info))
            parts.append(part)
            anims.append(_DissolveTween(plan, len(plan.items) - 1, part, run_time=total,
                                        introducer=new, remover=new and hold <= 0))
        if split:
            i = holder.submobjects.index(path)
            holder.remove(path)
            holder.insert(i, Sketch(*parts))
    for leaf in filled:
        leaf._flat_dissolved = True
        plan.items.append(("fill", leaf, {}))
        anims.append(_DissolveTween(plan, len(plan.items) - 1, leaf, run_time=total))
    for f in figures:
        anims.append(m.FadeOut(f, run_time=min(0.6, total)))
    return m.AnimationGroup(*anims) if anims else m.Wait(total)


# ── charts ──────────────────────────────────────────────────────────────────────────────


class Plot(Sketch):
    """A clean period chart: `.axes` (lines and their small ticks), `.ticks` (numbered x
    ticks, each a mark and its numeral), `.curve` (the first curve), `.curves`, `.labels`
    (every caption). Curves have `.caption` (their caption or None) and, when drawn from a
    function, `.f`."""

    def _local(self, xs: Any, ys: Any) -> np.ndarray:
        """Data points in the chart's own frame (its axes' origin at 0)."""
        (x0, x1), (y0, y1) = self.x_range, self.y_range
        xs, ys = np.atleast_1d(np.asarray(xs, float)), np.atleast_1d(np.asarray(ys, float))
        return np.column_stack([(xs - x0) / (x1 - x0) * self.axis_width,
                                (ys - y0) / (y1 - y0) * self.axis_height, np.zeros(len(xs))])

    def point(self, x: float, y: float) -> np.ndarray:
        """The scene point of a data point, where the chart now stands."""
        return _to_scene(self, self._local(x, y))[0]

    def X(self, x: float) -> float:
        """The scene x of a data x (on the x axis)."""
        return float(self.point(x, self.y_range[0])[0])

    def Y(self, y: float) -> float:
        """The scene y of a data y (on the y axis)."""
        return float(self.point(self.x_range[0], y)[1])

    def _curve(self, xs: np.ndarray, ys: np.ndarray, color: Any, px: float) -> _Path:
        pts = _to_scene(self, self._local(xs, ys))
        c = _Path(_smooth(pts), px=px, color=color, shot=self._shot)
        c.cap_style = m.CapStyleType.ROUND
        c.set_z_index(_style().Z.OVER)
        return c

    def curve_of(self, f_or_xs: Any, ys: Sequence[float] | None = None, *, color: Any = None,
                 px: float | None = None, caption: str | None = None) -> m.VMobject:
        """A curve on these axes, not added: from a function (64 samples over the x range) or
        through given points (a target for a `Transform` of another curve)."""
        st = _style()
        col = st.EDGE if color is None else color
        w = self.px if px is None else float(px)
        if ys is None and callable(f_or_xs):
            xs = np.linspace(self.x_range[0], self.x_range[1], 64)
            yv = np.array([float(f_or_xs(x)) for x in xs])
            c = self._curve(xs, yv, col, w)
            c.f = f_or_xs
        else:
            xs = np.asarray(f_or_xs, float)
            yv = np.asarray(ys, float)
            c = self._curve(xs, yv, col, w)
            c.f = None
        c.data = (np.array(xs, float), np.array(yv, float))
        c.color_, c.px_ = col, w
        c.caption = None
        if caption:
            t = st.text(caption, 36, italic=True, color=st.STONE, shot=self._shot)
            t.scale(_frame_scale(self))
            end = c.points[-1]
            t.move_to(end + _p(0.15 * _k(self._shot) * _frame_scale(self) + t.width / 2, 0.0))
            c.caption = _over(t)
        return c

    def add_curve(self, f_or_xs: Any, ys: Sequence[float] | None = None, *, color: Any = None,
                  px: float | None = None, caption: str | None = None,
                  name: str | None = None) -> m.VMobject:
        """A curve on the same axes and scale, added to the plot (its caption to `.labels`);
        `name` also sets `plot.<name>` (`plot.fertility`)."""
        c = self.curve_of(f_or_xs, ys, color=color, px=px, caption=caption)
        self.curves.add(c)
        if c.caption is not None:
            self.labels.add(c.caption)
        if name:
            setattr(self, name, c)
        return c

    def curve_between(self, x0: float, x1: float, *, curve: m.VMobject | None = None
                      ) -> m.VMobject:
        """A piece of a curve between data x0 and x1, to draw separately (s04: the losses in
        two strokes); not added."""
        c = self.curve if curve is None else curve
        lo, hi = min(x0, x1), max(x0, x1)
        if getattr(c, "f", None) is not None:
            n = max(4, int(round(64 * (hi - lo) / (self.x_range[1] - self.x_range[0]))))
            xs = np.linspace(lo, hi, n)
            ys = np.array([float(c.f(x)) for x in xs])
        else:
            dx, dy = c.data
            inside = (dx > lo) & (dx < hi)
            xs = np.concatenate([[lo], dx[inside], [hi]])
            ys = np.interp(xs, dx, dy)
        piece = self._curve(xs, ys, c.color_, c.px_)
        piece.f, piece.data, piece.color_, piece.px_, piece.caption = (
            getattr(c, "f", None), (xs, ys), c.color_, c.px_, None)
        return piece


def plot(f_or_xs: Any, ys: Sequence[float] | None = None, *, x: tuple[float, float],
         y: tuple[float, float], origin: np.ndarray | None = None, width: float = 6.0,
         height: float = 3.0, px: float = 2.5, color: Any = None, axes: bool = True,
         x_ticks: Sequence[float] = (), xlabel: str | None = None, caption: str | None = None,
         shot: Shot | None = None) -> Plot:
    """A clean period chart (library request 14; bible § 10, "measure everything"): `STONE`
    axes with three small ticks each (or `x_ticks` with numerals at 36), the curve in `EDGE`
    through 64 samples of a function or through given points, captions italic 36 `STONE`.
    The ranges are explicit, so two curves share one scale (`add_curve`).

    Args:
        f_or_xs: A function of x, or the x values of points.
        ys: The y values, with x values.
        x: The x range (x0, x1) the axis spans.
        y: The y range.
        origin: Where (x0, y0) lies; None centers the chart on the origin.
        width: The x axis's length, in units.
        height: The y axis's length.
        px: The curve's width in px.
        color: The curve's color (`EDGE`).
        axes: Draw the axes.
        x_ticks: x values ticked with numerals (in place of the x axis's small ticks).
        xlabel: The x axis's caption, centered under it.
        caption: The curve's caption, at its right end.
        shot: The shot to size for; the current one if None.

    Returns:
        A `Plot`: [0] `.axes`, [1] `.ticks`, [2] `.curves` (`.curve` the first), [3]
        `.labels`; `add_curve`, `curve_of`, `curve_between`, `point`.
    """
    st = _style()
    s = _shot(shot)
    k = _k(s)
    g = Plot()
    g._shot = s
    g.x_range, g.y_range = (float(x[0]), float(x[1])), (float(y[0]), float(y[1]))
    g.axis_width, g.axis_height, g.px = float(width), float(height), float(px)
    o = _v3(origin) if origin is not None else _p(-width / 2, -height / 2)
    g.origin = o
    tick = 0.08 * k
    lines = []
    if axes:
        lines += [[o, o + _p(width, 0.0)], [o, o + _p(0.0, height)]]
        for f in (1 / 3, 2 / 3, 1.0):
            lines.append([o + _p(-tick, height * f), o + _p(0.0, height * f)])
            if not len(x_ticks):
                lines.append([o + _p(width * f, -tick), o + _p(width * f, 0.0)])
    axes_g = Sketch(Lines(lines, role="diagram", shot=s)) if lines else Sketch()
    ticks = Sketch()
    low = o[1]
    _add_frame(g, o)
    for xv in x_ticks:
        X = o[0] + (float(xv) - g.x_range[0]) / (g.x_range[1] - g.x_range[0]) * g.axis_width
        mark = Lines([[_p(X, o[1] - tick), _p(X, o[1])]], role="diagram", shot=s)
        txt = f"{xv:g}" if isinstance(xv, float) else str(xv)
        num = st.text(txt, 36, color=st.STONE, shot=s)
        num.move_to(_p(X, o[1] - tick - 0.08 * k - num.height / 2))
        low = min(low, float(num.get_bottom()[1]))
        ticks.add(Sketch(mark, num))
    labels = Sketch()
    if xlabel:
        t = st.text(xlabel, 36, italic=True, color=st.STONE, shot=s)
        t.move_to(_p(o[0] + width / 2, min(low, o[1] - tick) - 0.10 * k - t.height / 2))
        labels.add(t)
    g.xlabel = labels[0] if xlabel else None
    curves = Sketch()
    g.add(axes_g, ticks, curves, labels)
    g.submobjects = [*g.submobjects[3:], *g.submobjects[:3]]  # the frame's points last
    g.axes, g.ticks, g.curves, g.labels = axes_g, ticks, curves, labels
    first = g.add_curve(f_or_xs, ys, color=color, caption=caption)
    g.curve = first
    for part in (axes_g, ticks, labels):
        part.set_z_index(st.Z.OVER)
    return g


class Bars(Sketch):
    """A histogram: `.bars` (filled rectangles on the baseline, each growable with
    `m.GrowFromEdge(b, m.DOWN)`), `.baseline`, `.slots` (the label place under each bar)."""


def bars(values: Sequence[float], *, origin: np.ndarray, width: float, height: float,
         gap: float = 0.25, color: Any = None, shot: Shot | None = None) -> Bars:
    """The histogram of § 5 (library request 14): `STONE` bars of equal width on a baseline,
    heights in proportion (the largest `height`), no numbers on the bars.

    Args:
        values: The bars' values.
        origin: The baseline's left end.
        width: The baseline's length; the bars share it.
        height: The tallest bar's height.
        gap: The gap between bars, as a fraction of a bar's slot.
        color: `STONE` by default.
        shot: The shot to stroke for; the current one if None.

    Returns:
        A `Bars` (`.bars`, `.baseline`, `.slots`).
    """
    st = _style()
    s = _shot(shot)
    k = _k(s)
    col = st.STONE if color is None else color
    o = _v3(origin)
    vals = np.asarray(values, float)
    top = float(vals.max()) if len(vals) and float(vals.max()) > 0 else 1.0
    slot = float(width) / max(1, len(vals))
    bw = slot * (1.0 - float(gap))
    group = Sketch()
    slots = []
    for i, v in enumerate(vals):
        cx = o[0] + slot * (i + 0.5)
        h = max(1e-3, float(height) * float(v) / top)
        rect = _Path(_straight(np.array([_p(cx - bw / 2, o[1]), _p(cx + bw / 2, o[1]),
                                         _p(cx + bw / 2, o[1] + h), _p(cx - bw / 2, o[1] + h),
                                         _p(cx - bw / 2, o[1])])),
                     px=1.5, color=col, fill=col, fill_opacity=0.55, shot=s)
        rect.joint_type = m.LineJointType.MITER
        group.add(rect)
        slots.append(_p(cx, o[1] - 0.32 * k))
    base = Lines([[o, o + _p(width, 0.0)]], role="diagram", shot=s)
    g = Bars(base, group)
    g.bars, g.baseline, g.slots = group, base, slots
    return _over(g)


def _wave_points(cycles: float, width: float, height: float, samples_per: int = 16,
                 n: int | None = None) -> np.ndarray:
    n = max(16, int(math.ceil(cycles * samples_per))) if n is None else int(n)
    xs = np.linspace(-width / 2, width / 2, n + 1)
    ys = height / 2 * np.sin(2 * np.pi * cycles * (xs + width / 2) / width)
    return np.column_stack([xs, ys, np.zeros_like(xs)])


def waveform(cycles: float, *, width: float = 0.5, height: float = 0.12, cents: float = 0.0,
             dashed: bool = False, color: Any = None, shot: Shot | None = None) -> m.VMobject:
    """One voice as a `STONE` sine (library request 60): `cycles` periods over `width`,
    `height` peak to peak, centered on the origin; `cents` detunes it (2^(cents/1200) more
    cycles); `dashed` for a voice that is missing or supposed.

    Returns:
        A styled path (dashed: a `DashedPath`).
    """
    pts = _wave_points(float(cycles) * 2 ** (float(cents) / 1200.0), float(width), float(height))
    if dashed:
        return _over(DashedPath([(pts, False)], color=color, shot=shot))
    return _over(_Path(_smooth(pts), px=1.5, color=color, shot=shot))


class _Peel(m.Transform):
    """A copy of `source`, made when the animation is written, that takes the source's look
    and place as they are when it begins and travels into `target` as it is then. The source
    and target stand among its keys until it begins, so ManimGX computes the play frame by
    frame when an earlier part of it changes them (as `_RingTween` watches a figure)."""

    def __init__(self, source: m.Mobject, target: m.Mobject, **options: Any) -> None:
        self.source, self.target_source = source, target
        super().__init__(source.copy(), keys=(None, source, target), **options)

    def begin(self) -> None:
        def into(c: m.Mobject) -> m.Mobject:
            c.become(self.target_source)
            return c

        self.mobject.become(self.source)
        self.keys = (None, into)
        super().begin()


class ChordChart(Sketch):
    """The Four in One (library request 60, § 13): four `STONE` waveforms one above another
    with their names, and their sum below.

    Members: `.waves` (top to bottom), `.names` (italic 36 `STONE`, set once), `.sum_wave`,
    `.extras` (supposed voices and dropped ghosts). The cycles are the chorus's just ratios
    1 : 3/2 : 5/2 : 4 (D3, A3, F♯4, D5, sound.md § 4.5) over two Bass periods; detunings are
    drawn `exaggerate` times larger, and the sum spans `sum_periods` such windows, so a few
    cents show as an envelope that swells and pinches along it. Methods return animations:
    `light`, `combine`, `drop`, `add` (with a number), `restore`, `show_state`; `follow` is
    an updater. The chart may be moved or scaled: curves are rebuilt where it stands.

    Args:
        cycles: Each wave's cycles (Soprano, Contralto, Tenor, Bass).
        names: Their names.
        width: The waves' width, in units.
        gap: The distance between waves.
        sum_height: The sum's height.
        wave_height: Each wave's height.
        exaggerate: How much larger detunings are drawn.
        sum_periods: How many windows the sum spans.
        shot: The shot to size for; the current one if None.
    """

    screen_live = True
    ORDER = ("Tenor", "Contralto", "Soprano")  # show_state's cents, as sound.md lists them

    def __init__(self, cycles: Sequence[float] = (8, 5, 3, 2),
                 names: Sequence[str] = ("Soprano", "Contralto", "Tenor", "Bass"), *,
                 width: float = 4.0, gap: float = 0.32, sum_height: float = 0.5,
                 wave_height: float = 0.16, exaggerate: float = 3.0, sum_periods: int = 6,
                 shot: Shot | None = None) -> None:
        super().__init__()
        st = _style()
        s = _shot(shot)
        self._shot = s
        self.cycles = [float(c) for c in cycles]
        self.names_list = [str(n) for n in names]
        self.wave_width, self.gap, self.sum_height = float(width), float(gap), float(sum_height)
        self.wave_height, self.exaggerate = float(wave_height), float(exaggerate)
        self.sum_periods = int(sum_periods)
        self.cents = {n: 0.0 for n in self.names_list}
        self._dropped: set[str] = set()
        self._extra: list[float] = []
        waves, names_g = Sketch(), Sketch()
        k = _k(s)
        for i, (c, n) in enumerate(zip(self.cycles, self.names_list)):
            y = -i * self.gap
            w = _Path(_smooth(_wave_points(c, self.wave_width, self.wave_height,
                                           n=int(math.ceil(c * 20))) + _p(0, y)),
                      px=1.5, shot=s)
            waves.add(w)
            t = st.text(n, 36, italic=True, color=st.STONE, shot=s)
            t.move_to(_p(-self.wave_width / 2 - 0.15 * k - t.width / 2, y))
            names_g.add(t)
        self.sum_y = -(len(self.cycles) - 1) * self.gap - self.gap - self.sum_height / 2
        extras = Sketch()
        self.add(waves, names_g)
        _add_frame(self, _p(0.0, 0.0))
        sum_wave = _Path(self._sum_points(), px=1.5, shot=s)
        self.add(sum_wave, extras)
        self.waves, self.names, self.sum_wave, self.extras = waves, names_g, sum_wave, extras
        _over(self)

    def wave(self, name: str) -> m.VMobject:
        """The wave of a voice, by name."""
        return self.waves[self.names_list.index(name)]

    def _freq(self, name: str) -> float:
        c = self.cycles[self.names_list.index(name)]
        return c * 2 ** (self.cents[name] * self.exaggerate / 1200.0)

    def _wave_at(self, name: str) -> np.ndarray:
        i = self.names_list.index(name)
        n = int(math.ceil(self.cycles[i] * 20))
        local = _smooth(_wave_points(self._freq(name), self.wave_width, self.wave_height, n=n)
                        + _p(0, -i * self.gap))
        return _to_scene(self, local)

    def _sum_points(self) -> np.ndarray:
        voices = [self._freq(n) for n in self.names_list if n not in self._dropped]
        voices += self._extra
        span = self.sum_periods
        n = int(max(64, 14 * span * max(self.cycles + [1.0])))
        xs = np.linspace(0.0, 1.0, n + 1)
        ys = np.zeros_like(xs)
        for f in voices:
            ys += np.sin(2 * np.pi * f * span * xs)
        ys = ys / max(1.0, float(len(voices))) * self.sum_height / 2
        pts = np.column_stack([(xs - 0.5) * self.wave_width, ys + self.sum_y, np.zeros_like(xs)])
        return _to_scene(self, _smooth(pts))

    def light(self, *names: str, run_time: float = 0.6) -> m.Animation:
        """The named waves turn `EDGE` (a voice sounding)."""
        st = _style()
        return m.AnimationGroup(*(self.wave(n).animate(run_time=run_time).set_stroke(st.EDGE)
                                  for n in names))

    def combine(self, run_time: float = 1.2) -> m.Animation:
        """The sum drawn out of copies of the four waves: they gather into it as it comes up
        (it starts hidden whatever it showed). The copies take the waves' look when it
        begins (lit by an earlier `light` in the same line)."""
        moves = [_Peel(w, self.sum_wave, run_time=run_time, introducer=True, remover=True)
                 for w in self.waves]
        show = m.Transform(self.sum_wave, keys=(lambda c: _times_alpha(c, 0.0), None),
                           run_time=run_time, rate_func=m.rush_into)
        return m.AnimationGroup(*moves, show)

    def drop(self, name: str, run_time: float = 0.8) -> m.Animation:
        """A voice supposed away (s13.052): its wave turns dashed and fades; the sum is
        redrawn without it, dashed and lopsided."""
        w = self.wave(name)
        ghost = DashedPath(_subpaths(w.points, samples=4), shot=self._shot)
        ghost.set_z_index(_style().Z.OVER)
        self._dropped.add(name)
        new_sum = DashedPath(_subpaths(self._sum_points(), samples=4), opacity=0.8,
                             shot=self._shot)
        new_sum.set_z_index(_style().Z.OVER)
        ghost.set_stroke(opacity=0.0)
        new_sum.set_stroke(opacity=0.0)
        self.extras.add(ghost, new_sum)
        return m.AnimationGroup(
            w.animate(run_time=run_time * 0.4).set_stroke(opacity=0.0),
            m.Succession(ghost.animate(run_time=run_time * 0.3).set_stroke(opacity=1.0),
                         ghost.animate(run_time=run_time * 0.7).set_stroke(opacity=0.0)),
            self.sum_wave.animate(run_time=run_time).set_stroke(opacity=0.0),
            new_sum.animate(run_time=run_time).set_stroke(opacity=0.8))

    def add(self, *mobjects: Any, **kw: Any) -> Any:
        """`VGroup.add` for mobjects; `add(cycles, dashed=True)` adds a supposed fifth voice
        (s13.052 "or three?": a dashed wave under the four; the sum goes ragged) and returns
        its animation (`add_voice`)."""
        if mobjects and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                            for x in mobjects):
            return self.add_voice(float(mobjects[0]), **kw)
        return super().add(*mobjects)

    def add_voice(self, cycles: float, *, dashed: bool = True, run_time: float = 0.8
                  ) -> m.Animation:
        """A supposed voice: a dashed wave of `cycles` appears under the four and the sum
        goes ragged, drawn dashed (a supposition, as `drop` draws it)."""
        y = -len(self.cycles) * self.gap + self.gap * 0.5
        local = _wave_points(cycles, self.wave_width, self.wave_height) + _p(0, y)
        pts = _to_scene(self, local)
        wave = (DashedPath([(pts, False)], shot=self._shot) if dashed
                else _Path(_smooth(pts), shot=self._shot))
        wave.set_z_index(_style().Z.OVER)
        wave.set_stroke(opacity=0.0)
        self._extra.append(float(cycles) * 1.03)
        ragged = DashedPath(_subpaths(self._sum_points(), samples=4), shot=self._shot)
        ragged.set_z_index(_style().Z.OVER)
        ragged.set_stroke(opacity=0.0)
        earlier = [x for x in self.extras if float(np.array(x.stroke_rgbas)[:, 3].max()) > 0]
        self.extras.add(wave, ragged)
        return m.AnimationGroup(wave.animate(run_time=run_time).set_stroke(opacity=1.0),
                                self.sum_wave.animate(run_time=run_time).set_stroke(opacity=0.0),
                                ragged.animate(run_time=run_time).set_stroke(opacity=0.8),
                                *(x.animate(run_time=run_time).set_stroke(opacity=0.0)
                                  for x in earlier))

    def restore(self, run_time: float = 0.4) -> m.Animation:
        """The supposed voices vanish; the four and their steady sum return."""
        self._dropped.clear()
        self._extra.clear()
        anims: list[m.Animation] = []
        for w, n in zip(self.waves, self.names_list):
            target = w.copy()
            target.set_points(self._wave_at(n))
            target.set_stroke(opacity=1.0)
            anims.append(m.Transform(w, target, run_time=run_time))
        new_sum = self.sum_wave.copy()
        new_sum.set_points(self._sum_points())
        new_sum.set_stroke(opacity=1.0)
        anims.append(m.Transform(self.sum_wave, new_sum, run_time=run_time))
        for x in list(self.extras):
            anims.append(x.animate(run_time=run_time).set_stroke(opacity=0.0))
        return m.AnimationGroup(*anims)

    def set_state(self, cents: Sequence[float]) -> ChordChart:
        """Detunings of Tenor, Contralto, and Soprano in cents (at once)."""
        for n, c in zip(self.ORDER, cents):
            if n in self.cents:
                self.cents[n] = float(c)
        for w, n in zip(self.waves, self.names_list):
            w.set_points(self._wave_at(n))
        self.sum_wave.set_points(self._sum_points())
        return self

    def show_state(self, cents: Sequence[float], *, run_time: float = 0.6) -> m.Animation:
        """The waves and the sum to the detunings of Tenor, Contralto, and Soprano in cents
        (s13.070: a tween of the waves and the sum)."""
        return self.animate(lambda c: c.set_state(cents), run_time=run_time)

    def follow(self, t_lock: float, *, tally: Tally | None = None, first_mark: int = 0,
               pulse: Sequence[m.Mobject] = (), start: Sequence[float] = (38.0, -45.0, 22.0),
               bursts: int = 6, spacing: float = 3.0, ease: float = 0.4) -> ChordChart:
        """Step through the `courtship` cue's states (an updater on scene time): `start`
        halved at each burst at `t_lock − 18 + 3k` (k = 0 … 5), (0, 0, 0) exactly at
        `t_lock`, each step eased over `ease` s; at each burst the next mark of `tally`
        (from `first_mark`) comes up and the mobjects in `pulse` swell their strokes for
        half a second. Rebuilds the curves only while a step eases. `unfollow()` ends it."""
        from manimgx.animation import clock

        times = [t_lock - spacing * bursts + spacing * k for k in range(bursts)] + [t_lock]
        states = [tuple(c / 2 ** (k + 1) for c in start) for k in range(bursts)] + [(0, 0, 0)]
        state0 = tuple(float(c) for c in start)
        done: dict[str, Any] = {"step": -1, "drawn": None}
        pulses = [(x, float(x.stroke_width)) for x in pulse if hasattr(x, "stroke_width")]

        def at(t: float) -> tuple[float, ...]:
            prev = state0
            for tk, sk in zip(times, states):
                if t < tk:
                    return prev
                if t < tk + ease:
                    f = m.smooth((t - tk) / ease)
                    return tuple(a + (b - a) * f for a, b in zip(prev, sk))
                prev = sk
            return prev

        burst_times = times[:bursts]  # a mark and a pulse at each burst, not at the lock

        def step(mob: m.Mobject, dt: float) -> None:
            t = float(clock.now)
            k = sum(1 for tk in burst_times if t >= tk)
            for j in range(done["step"] + 1, k):
                if tally is not None and first_mark + j < len(tally.marks):
                    tally.marks[first_mark + j].set_stroke(opacity=1.0)
                    tally.count = max(tally.count, first_mark + j + 1)
            done["step"] = max(done["step"], k - 1)
            for x, w0 in pulses:
                bump = max((math.sin(math.pi * (t - tk) / 0.5) for tk in burst_times
                            if 0.0 <= t - tk <= 0.5), default=0.0)
                x.set_stroke(width=w0 * (1.0 + 0.6 * bump))
            state = at(t)
            if state != done["drawn"]:  # only at a change of state (each step, eased)
                self.set_state(state)
                done["drawn"] = state

        self.unfollow()
        self.add_updater(step)
        return self

    def unfollow(self) -> ChordChart:
        """Stop following."""
        self.clear_updaters()
        return self


# ── exhibits ────────────────────────────────────────────────────────────────────────────


class _Beam(Sketch):
    """The Constitution's beam: two halves from its middle out, so `m.Create` draws it
    outward from the center."""

    @m.override_animation(m.Create)
    def _create(self, **kwargs: Any) -> m.Animation:
        kwargs.setdefault("lag_ratio", 0.0)
        return m.Create(self, use_override=False, **kwargs)

    def bend(self, dy: Callable[[np.ndarray], np.ndarray]) -> _Beam:
        """Bend both halves so each point lies dy(x) below the straight beam, x and dy in
        the beam's own units from its middle (at once, wherever the beam stands)."""
        for half, local in zip(self.submobjects[:2], self._local):
            q = local.copy()
            q[:, 1] = -dy(q[:, 0])
            half.set_points(_to_scene(self, q))
        return self

    def local_x(self, point: np.ndarray) -> float:
        """A scene point's place along the beam, in its own units from its middle."""
        o, ex = (np.asarray(q.points[0], float) for q in self._frame_pts[:2])
        u = (ex - o) / _UNIT
        return float(np.dot(_v3(point) - o, u) / max(1e-12, float(np.dot(u, u))))


class Constitution(Sketch):
    """The Constitution of Flatland (library request 27): `.beam` (3.5 px `STONE`, the roof
    width, drawn outward from its middle by `m.Create`), `.label` (small caps 32), `.pillars`
    (a list: Priests tangent under the beam, the Chief Circle in the middle; indices stay
    fixed), `.seats` (the dashed empty seats left by `lose`). `lose(i)` and `sag()` are pure
    tweens.

    Family: [0] beam, [1] label, [2] the pillars standing, [3] seats.
    """

    def lose(self, i: int, *, run_time: float = 1.2) -> m.Animation:
        """Pillar i fades out and leaves a dashed `STONE` outline of its place, an empty seat.
        The pillar is taken out of the frame's group when this is called (ManimGX splits
        groups whose members leave the scene)."""
        fig = self.pillars[i]
        if fig in self._lost:
            return m.Wait(run_time)
        self._lost.add(fig)
        if fig in self.submobjects[2].submobjects:
            self.submobjects[2].remove(fig)
        c = fig.centroid()
        seat = dashed_circle(c, self.R, shot=self._shot)
        seat.set_stroke(opacity=0.0)
        self.seats.add(seat)
        return m.AnimationGroup(fig.vanish(run_time=run_time),
                                seat.animate(run_time=run_time).set_stroke(opacity=1.0))

    def standing(self) -> list[m.Mobject]:
        """The pillars not lost."""
        return [f for f in self.pillars if f not in self._lost]

    def sag(self, depth: float = 0.8, *, run_time: float = 2.5) -> m.Animation:
        """The frame sagging (§ 12, s12.039): the pillars still standing hold the beam where
        they stand, and every other point of it drops by the square of its distance from the
        nearest of them, the farthest by `depth` (with none standing, a shallow arc through
        its middle lowered by `depth`, the ends kept); the label drops and tilts with the
        beam under it."""
        xs_sup = [self.beam.local_x(f.centroid()) for f in self.standing()]
        x_mid, half = 0.0, self.beam_width / 2
        grid = np.linspace(x_mid - half, x_mid + half, 401)

        if xs_sup:
            def dist(x: np.ndarray) -> np.ndarray:
                return np.min(np.abs(np.asarray(x)[..., None] - np.array(xs_sup)), axis=-1)

            D = max(1e-6, float(dist(grid).max()))

            def dy(x: np.ndarray) -> np.ndarray:
                return float(depth) * (dist(x) / D) ** 2
        else:
            def dy(x: np.ndarray) -> np.ndarray:
                u = (np.asarray(x) - x_mid) / half
                return float(depth) * (1.0 - u ** 2)

        lx = self.beam.local_x(self.label.get_center())
        k = _frame_scale(self.beam)
        drop = float(dy(np.array([lx]))[0]) * k
        e = 1e-3
        slope = -(float(dy(np.array([lx + e]))[0]) - float(dy(np.array([lx - e]))[0])) / (2 * e)
        ang = math.atan(slope)

        def tilted(lab: m.Mobject) -> m.Mobject:
            lab.rotate(ang, about_point=lab.get_center())
            lab.shift(_p(0.0, -drop))
            return lab

        return m.AnimationGroup(self.beam.animate(lambda b: b.bend(dy), run_time=run_time),
                                self.label.animate(tilted, run_time=run_time))


def constitution(*, width: float = 9.0, pillars: int = 5,
                 label: str = "The Constitution of Flatland", center: np.ndarray | None = None,
                 R: float = 0.52, shot: Shot | None = None) -> Constitution:
    """The frame of the State (library request 27; § 3, § 11, § 12): a beam resting on Priests.

    Args:
        width: The beam's length.
        pillars: The Priests under it (the middle one the Chief Circle when odd).
        label: The label, small caps 32, centered 0.55 u above the beam.
        center: The beam's middle; None for (0, 1.9), where S11 and S12C build it.
        R: The pillars' radius.
        shot: The shot to size for; the current one if None.

    Returns:
        A `Constitution` (`.beam`, `.label`, `.pillars`, `.seats`; `lose`, `sag`).
    """
    st = _style()
    fg = _figures()
    s = _shot(shot)
    k = _k(s)
    mid = _p(0.0, 1.9) if center is None else _v3(center)
    W = float(width)
    xs = np.linspace(0.0, W / 2, 17)
    halves = [Lines([[mid + _p(sgn * x, 0.0) for x in xs]], role="roof", shot=s)
              for sgn in (-1.0, 1.0)]
    for h in halves:
        h.joint_type = m.LineJointType.ROUND
    beam = _Beam(*halves)
    beam._local = [np.asarray(h.points, float) - mid for h in halves]
    _add_frame(beam, mid)
    beam.set_z_index(st.Z.OVER)
    lab = st.text(label, 32, smallcaps=True, color=st.STONE, shot=s)
    lab.move_to(mid + _p(0.0, 0.55 * k))
    lab.set_z_index(st.Z.OVER)
    n = int(pillars)
    span = 0.8 * W
    figs = []
    for i in range(n):
        x = mid[0] + (-span / 2 + span * i / (n - 1) if n > 1 else 0.0)
        middle = n % 2 == 1 and i == n // 2
        f = fg.character("chief_circle") if middle else fg.Priest(R=float(R))
        f.move_to(_p(x, mid[1] - float(R) - 0.02))
        figs.append(f)
    standing = Sketch(*figs)
    seats = Sketch()
    g = Constitution(beam, lab, standing, seats)
    g.beam, g.label, g.pillars, g.seats = beam, lab, figs, seats
    g.R, g.beam_width, g._mid, g._shot, g._lost = float(R), W, mid, s, set()
    return g


class BillDiagram(Sketch):
    """The Universal Color Bill as an exhibit (library request 59): `.front` and `.back`
    (the two halves, `STONE`), `.mark` (M, the eye and mouth), `.diameter` (a Priest's dashed
    dividing diameter, not added: `m.Create(priest_d.diameter)` draws it)."""

    def paint_front(self, *, run_time: float = 1.0) -> m.Animation:
        """The front half (or semicircle, M at its middle) turns `BILL` red."""
        return self.front.animate(run_time=run_time).set_stroke(_style().BILL["red"])

    def paint_back(self, *, run_time: float = 1.0) -> m.Animation:
        """The hinder half turns `BILL` green."""
        return self.back.animate(run_time=run_time).set_stroke(_style().BILL["green"])


def bill_diagram(kind: str, *, size: float, at: np.ndarray, heading: float = np.pi / 2,
                 shot: Shot | None = None) -> BillDiagram:
    """The Bill drawn as an exhibit in `STONE` (s09 LR2): a Woman's line (`size` long, its
    front point marked by a small `EDGE` dot) or a Priest's circle (radius `size`, M at the
    heading marked by a dot and its letter, the dividing diameter at right angles); the
    strokes keep the diagram's width, no glow.

    Args:
        kind: "woman" or "priest".
        size: The line's length, or the circle's radius.
        at: Its center.
        heading: Toward the front point, or M.
        shot: The shot to size for; the current one if None.
    """
    st = _style()
    s = _shot(shot)
    k = _k(s)
    c = _v3(at)
    u = _p(math.cos(heading), math.sin(heading))
    n = _p(-u[1], u[0])
    dot_r = 0.035 * k
    if kind == "woman":
        L = float(size)
        front = Lines([[c, c + u * L / 2]], role="diagram", shot=s)
        back = Lines([[c - u * L / 2, c]], role="diagram", shot=s)
        mark = m.Dot(c + u * L / 2, radius=dot_r, color=st.EDGE)
        g = BillDiagram(back, front, mark)
        g.diameter = None
    elif kind == "priest":
        R = float(size)
        front = Lines([_arc(c, R, heading - np.pi / 2, heading + np.pi / 2, 48)], role="diagram",
                      shot=s)
        back = Lines([_arc(c, R, heading + np.pi / 2, heading + 3 * np.pi / 2, 48)],
                     role="diagram", shot=s)
        for half in (front, back):
            half.joint_type = m.LineJointType.ROUND
        mark = m.Dot(c + u * R, radius=dot_r, color=st.EDGE)
        letter_m = letter("M", c + u * (R + 0.30 * k), shot=s)
        g = BillDiagram(back, front, mark, letter_m)
        g.diameter = _over(st.dashed(c - n * R, c + n * R, px=1.5, color=st.STONE, shot=s))
        g.letter = letter_m
    else:
        raise ValueError(f'a Bill diagram is of a "woman" or a "priest", not {kind!r}')
    g.front, g.back, g.mark = front, back, mark
    return _over(g)


def _person(at: np.ndarray, side: float, hypothetical: bool, shot: Shot) -> m.VMobject:
    """The Square in a thumbnail: a small gold square with a faint glow and an eye dot, or a
    dashed `STONE` square (the fictitious person)."""
    st = _style()
    c = _v3(at)
    h = side / 2
    sq = np.array([c + _p(h, h), c + _p(-h, h), c + _p(-h, -h), c + _p(h, -h), c + _p(h, h)])
    if hypothetical:
        return _over(DashedPath([(sq, True)], shot=shot))
    edge = _Path(_straight(sq), px=2.0, color=st.GOLD, shot=shot)
    edge.set_stroke(st.GOLD, width=shot.sw(7.0), opacity=0.16, background=True)
    edge.joint_type = m.LineJointType.ROUND
    eye = m.Dot(c + _p(h * 0.55, h * 0.55), radius=shot.u(1.6), color=st.EYE)
    g = Sketch(edge, eye)
    return _over(g)


def world_thumb(kind: int | str, *, size: float = 2.0, frame: bool = True,
                person: str = "square", shot: Shot | None = None) -> m.VGroup:
    """A small emblem of a world (library request 30), fitting a `size` × 0.75 `size` box
    centered on the origin: by dimension 0 a lustrous point, 1 a line with segments and a
    dot, 2 a pentagon house and two small figures, 3 an oblique cube, 4 a projected tesseract
    in `SPACE["tesseract"]`, 5 and up an empty frame (§ 19's frieze, § 20's column); by name
    "pointland", "lineland", "sphere" (the p. 79 side view), "hall", "cube", "house",
    "tesseract" (in `EDGE`; turn `.tesseract` with its `turning()`), monochrome (§ 22's
    montage). Lines `EDGE` for what lives, `STONE` for planes, frames, and buildings.

    Args:
        kind: A dimension 0 to 9, or a name.
        size: The box's width, in units.
        frame: A dashed `STONE` frame round the box.
        person: Where the Square appears ("hall", "house"): "square", a small gold Square, or
            "hypothetical", a dashed one (`.person`).
        shot: The shot to stroke for; the current one if None.

    Returns:
        A group: `.frame`, `.content`, `.person` (None where he does not appear),
        `.tesseract` for the tesseracts.
    """
    st = _style()
    s = _shot(shot)
    S = float(size)
    H = 0.75 * S
    if isinstance(kind, np.integer) and not isinstance(kind, bool):
        kind = int(kind)  # a dimension from np.arange
    names = {0: "pointland", 1: "lineland", 3: "cube", 4: "tesseract4"}
    kd = names.get(kind, kind) if isinstance(kind, int) else str(kind)
    if isinstance(kind, int) and kind == 2:
        kd = "flatland"
    if isinstance(kind, int) and kind >= 5:
        kd = "empty"
    content = Sketch()
    who = None
    tess = None
    if kd == "pointland":
        dot = m.Dot(_p(0, 0), radius=0.022 * S, color=st.EYE)
        dot.set_stroke(st.EYE, width=s.sw(10.0), opacity=0.18)
        rings_ = Lines([_arc(_p(0, 0), 0.11 * S, 0, 2 * np.pi, 48),
                        _arc(_p(0, 0), 0.21 * S, 0, 2 * np.pi, 64)], role="diagram",
                       color=st.EDGE, opacity=0.35, shot=s)
        content.add(rings_, dot)
    elif kd == "lineland":
        y = 0.0
        line = Lines([[_p(-0.42 * S, y), _p(0.42 * S, y)]], role="diagram", shot=s)
        segs = [(-0.30, 0.12), (-0.05, 0.16), (0.22, 0.10)]
        men = Lines([[_p(x * S, y), _p((x + w) * S, y)] for x, w in segs], role="diagram",
                    px=3.0, color=st.EDGE, shot=s)
        woman = m.Dot(_p(0.10 * S, y), radius=s.u(2.6), color=st.EDGE)
        content.add(line, men, woman)
    elif kd == "flatland":
        ang = np.pi / 2 + np.arange(6) * 2 * np.pi / 5
        R = 0.22 * S
        house = Lines([[_p(-0.18 * S + R * math.cos(a), 0.02 * S + R * math.sin(a)) for a in ang]],
                      role="diagram", shot=s)
        tri_c = _p(0.20 * S, 0.05 * S)
        tri = [tri_c + _p(0.05 * S * math.cos(a), 0.05 * S * math.sin(a))
               for a in (0.3, 0.3 + 2 * np.pi / 3, 0.3 + 4 * np.pi / 3, 0.3)]
        fig1 = Lines([tri], role="diagram", px=2.0, color=st.EDGE, shot=s)
        fig2 = Lines([[_p(0.26 * S, -0.16 * S), _p(0.33 * S, -0.10 * S)]], role="diagram",
                     px=2.0, color=st.EDGE, shot=s)
        content.add(house, fig1, fig2)
    elif kd == "house":
        ang = np.pi / 2 + np.arange(6) * 2 * np.pi / 5
        R = 0.33 * S
        pts = [_p(R * math.cos(a), R * math.sin(a) - 0.02 * S) for a in ang]
        walls = Lines([pts], role="diagram", shot=s)
        parts = Lines([[_p(-0.02 * S, 0.24 * S), _p(-0.02 * S, -0.02 * S), _p(-0.24 * S, -0.02 * S)],
                       [_p(-0.02 * S, -0.02 * S), _p(-0.02 * S, -0.22 * S)]], role="diagram",
                      opacity=0.6, shot=s)
        who = _person(_p(-0.13 * S, 0.08 * S), 0.07 * S, person == "hypothetical", s)
        content.add(walls, parts, who)
    elif kd == "hall":
        R = 0.33 * S
        hall = Lines([_arc(_p(0, 0), R, np.pi / 2, np.pi / 2 + 2 * np.pi, 24)], role="diagram",
                     shot=s)
        ring_c = [_arc(_p(0.2 * S * math.cos(a), 0.2 * S * math.sin(a)), 0.025 * S, 0, 2 * np.pi, 12)
                  for a in np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 8]
        council = Lines(ring_c, role="diagram", color=st.EDGE, shot=s)
        chief = Lines([_arc(_p(-0.05 * S, 0), 0.04 * S, 0, 2 * np.pi, 16)], role="diagram",
                      color=st.EDGE, shot=s)
        who = _person(_p(0.06 * S, 0.0), 0.06 * S, person == "hypothetical", s)
        content.add(hall, council, chief, who)
    elif kd == "sphere":
        plane = Lines([[_p(-0.40 * S, -0.16 * S), _p(0.40 * S, -0.16 * S)]], role="diagram",
                      shot=s)
        circ = _Path(_smooth(np.vstack(_arc(_p(0.0, 0.07 * S), 0.16 * S, 0, 2 * np.pi, 48))),
                     px=1.5, color=st.EDGE, shot=s)
        content.add(plane, circ)
    elif kd == "cube":
        cube = oblique_cube(0.34 * S, cards=0, color=st.EDGE, px=1.5, shot=s)
        cube.move_to(_p(0, 0))
        content.add(cube)
    elif kd in ("tesseract", "tesseract4"):
        tess = projected_tesseract(0.36 * S, angle=0.35)
        tess.set_stroke(st.SPACE["tesseract"] if kd == "tesseract4" else st.EDGE,
                        width=s.sw(1.5), opacity=1.0)
        content.add(tess)
    elif kd == "empty":
        pass
    else:
        raise ValueError(f"no world thumbnail of kind {kind!r}")
    fr = None
    g = Sketch()
    if frame:
        box = np.array([_p(-S / 2, -H / 2), _p(S / 2, -H / 2), _p(S / 2, H / 2),
                        _p(-S / 2, H / 2), _p(-S / 2, -H / 2)])
        fr = DashedPath([(box, True)], shot=s)
        g.add(fr)
    g.add(content)
    g.frame, g.content, g.person, g.tesseract = fr, content, who, tess
    return _over(g)


class Cloud(Sketch):
    """A heaped cloud outline (`.arcs`, each a path of dashes)."""


def cloud(at: np.ndarray, *, width: float = 4.0, seed: int = 0, color: Any = None,
          opacity: float = 1.0, shot: Shot | None = None) -> Cloud:
    """A heaped cloud in the manner of the p. 108 tailpiece (s22 LR17): three to five arcs of
    thin wavy `STONE` line (1.5 px), whole in their middle and breaking into ever shorter
    dashes and dots toward their ends, as if dissolving.

    Args:
        at: Its center (the middle of its base).
        width: Its width; screen units by default (the screen layer).
        seed: The shape's seed.
        color: `STONE` by default.
        opacity: Its opacity (scenes set 0.3).
        shot: The shot to size its strokes for; None is the screen layer's (`Shot(ROOM)`).

    Returns:
        A `Cloud` (`.arcs`).
    """
    st = _style()
    s = shot if shot is not None else st.Shot(st.ROOM)
    rng = np.random.default_rng(seed)
    c = _v3(at)
    W = float(width)

    def heap(width_: float, bumps: int) -> np.ndarray:
        """The upper outline of a heap: overlapping circles' upper envelope over its base."""
        step = width_ / bumps
        cx = -width_ / 2 + step * (np.arange(bumps) + 0.5) + rng.uniform(-0.12, 0.12, bumps) * step
        r = step * rng.uniform(0.62, 0.86, bumps)
        r[bumps // 2] *= 1.25
        cy = -0.35 * r + 0.06 * width_ * rng.uniform(-1, 1, bumps)
        xs = np.linspace(-width_ / 2 * 0.98, width_ / 2 * 0.98, 160)
        tops = np.full_like(xs, -np.inf)
        for x0, rr, y0 in zip(cx, r, cy):
            inside = np.abs(xs - x0) < rr
            tops[inside] = np.maximum(tops[inside], y0 + np.sqrt(rr ** 2 - (xs[inside] - x0) ** 2))
        keep = np.isfinite(tops) & (tops > 0)
        xs, ys = xs[keep], tops[keep]
        if not len(ys):
            return np.zeros((0, 3))
        ys = ys * min(1.0, 0.24 * width_ / max(1e-9, float(ys.max())))
        ys = ys + 0.008 * width_ * np.sin(np.linspace(0, 7 * np.pi, len(xs)) + rng.random() * 6)
        return np.column_stack([xs, ys, np.zeros_like(xs)])

    arcs = []
    n_arcs = int(rng.integers(2, 4))
    layout = [(1.0, 0.0, 0.10), (0.68, -0.20, -0.10), (0.52, 0.24, -0.24)]
    for j in range(n_arcs):
        frac, dx, dy = layout[j]
        w_j = W * frac * rng.uniform(0.92, 1.08)
        h = heap(w_j, int(rng.integers(2, 5)))
        if len(h):
            arcs.append(h + _p((dx + rng.uniform(-0.04, 0.04)) * W, dy * W))
    paths = []
    for poly in arcs:
        poly = poly + c
        L = _length(poly)
        if L <= 0:
            continue
        seg = np.linalg.norm(np.diff(poly, axis=0), axis=1)
        sc = np.concatenate([[0.0], np.cumsum(seg)])

        def at_(d: float) -> np.ndarray:
            return np.array([np.interp(d, sc, poly[:, i]) for i in range(3)])

        solid = rng.uniform(0.45, 0.6)
        lo, hi = (1 - solid) / 2 * L, (1 + solid) / 2 * L
        unit = L / 55.0
        pieces = []
        d = 0.0
        while d < lo:
            f = d / max(lo, 1e-9)
            ln = unit * (0.12 + 0.88 * f) * rng.uniform(0.7, 1.3)
            gp = unit * (0.9 - 0.6 * f) * rng.uniform(0.7, 1.3)
            pieces.append((d, min(lo, d + ln)))
            d += ln + gp
        pieces.append((lo, hi))
        d = hi + unit * 0.3
        while d < L:
            f = 1 - (d - hi) / max(L - hi, 1e-9)
            ln = unit * (0.12 + 0.88 * f) * rng.uniform(0.7, 1.3)
            gp = unit * (0.9 - 0.6 * f) * rng.uniform(0.7, 1.3)
            pieces.append((d, min(L, d + ln)))
            d += ln + gp
        polys = []
        for a, b in pieces:
            n = max(2, int(math.ceil((b - a) / (L / 160))) + 1)
            q = [at_(a + (b - a) * t) for t in np.linspace(0.0, 1.0, n)]
            if np.linalg.norm(q[-1] - q[0]) < 1e-4:
                q[-1] = q[0] + _p(1e-3, 0.0)
            polys.append(q)
        line = Lines(polys, role="diagram", color=st.STONE if color is None else color,
                     opacity=opacity, shot=s)
        line.cap_style = m.CapStyleType.ROUND
        line.joint_type = m.LineJointType.ROUND
        paths.append(line)
    g = Cloud(*paths)
    g.arcs = paths
    return _over(g)


def arc_label(text: str, center: np.ndarray, radius: float, *, start: float, end: float,
              size: float = 36, italic: bool = True, color: Any = None,
              shot: Shot | None = None) -> m.VGroup:
    """Lettering set glyph by glyph along an arc (library request 31), built once: the p. 79
    labels, "My view of Lineland" (p. 61), "My body just before I disappeared" (p. 70).

    The text's baseline lies on the circle of `radius` about `center`, from angle `start` to
    `end` (radians), its glyphs spread to fill the arc in proportion to their places in the
    set line. Running clockwise (start > end, over the top) the letters stand outward;
    counterclockwise (under a circle) they stand inward, so either reads left to right.

    Args:
        text: The words.
        center: The arc's center.
        radius: The baseline's radius.
        start: Where the text begins, in radians.
        end: Where it ends.
        size: The Typst size on an 8-unit frame (36, the floor for lowercase).
        italic: Italic (the book's script labels).
        color: `STONE` by default.
        shot: The shot to size for; the current one if None.

    Returns:
        A group of the glyphs, in reading order.
    """
    st = _style()
    col = st.STONE if color is None else color
    t = st.text("H" + text, size, italic=italic, color=col, shot=shot)
    glyphs = list(t.submobjects)
    base_y = float(glyphs[0].get_bottom()[1])
    gl = glyphs[1:]
    out = m.VGroup()
    if not gl:
        return out
    x_l = float(gl[0].get_left()[0])
    x_r = float(gl[-1].get_right()[0])
    span = max(1e-9, x_r - x_l)
    cw = end < start
    c = _v3(center)
    for g in gl:
        gc = g.get_center()
        f = (float(gc[0]) - x_l) / span
        th = start + (end - start) * f
        radial = _p(math.cos(th), math.sin(th))
        up = radial if cw else -radial
        rot = th - np.pi / 2 if cw else th + np.pi / 2
        g2 = g.copy()
        g2.rotate(rot, about_point=g2.get_center())
        g2.move_to(c + radial * float(radius) + up * (float(gc[1]) - base_y))
        out.add(g2)
    return _over(out)


# ── solids as the book draws them ───────────────────────────────────────────────────────

_CUBE_EDGES = (("fl", "fr"), ("fr", "fur"), ("fur", "ful"), ("ful", "fl"),  # front face
               ("ful", "bul"), ("bul", "bur"), ("bur", "fur"),                # top face
               ("fl", "bl"), ("bl", "bul"),                                   # left face
               ("bur", "br"), ("br", "bl"), ("br", "fr"))                     # hidden: dashed


def oblique_cube(side: float = 2.0, *, cards: int = 14, error: float = 0.0, seed: int = 0,
                 color: Any = None, px: float | None = None,
                 shot: Shot | None = None) -> m.VGroup:
    """§ 19's figure (1): a Cube built of stacked square cards in oblique projection. The
    front face (lower right) is square; the depth edges run back up and to the left at 30°,
    six tenths as long; the card edges show as close lines on the three visible faces; the
    three hidden edges are dashed.

    Family: [0] visible edges (nine segments in one path), [1] hidden edges (three dashed),
    [2] card lines. Attributes `.corners` (the eight corners by name: f/b front or back,
    l/r, u for upper) and `.edges` (the twelve (a, b) name pairs, visible first).

    Args:
        side: The front face's side, in units.
        cards: The cards stacked (the lines between them show); 0 for a plain cube.
        error: A remembered Cube's error (s22 LR18): one corner, chosen by `seed`, moved by
            this many units, so its three edges meet a little askew.
        seed: Which corner, and which way.
        color: `STONE` by default (a remembered Cube in `EDGE`).
        px: The edges' width; None for the walls' (2 px at ROOM).
        shot: The shot to stroke for; the current one if None.
    """
    st = _style()
    s = float(side)
    col = st.STONE if color is None else color
    dep = 0.6 * s * _p(-np.cos(np.pi / 6), np.sin(np.pi / 6))
    fl, fr, fur, ful = _p(0, 0), _p(s, 0), _p(s, s), _p(0, s)
    corners = {"fl": fl, "fr": fr, "fur": fur, "ful": ful,
               "bl": fl + dep, "br": fr + dep, "bur": fur + dep, "bul": ful + dep}
    center = (fl + fur + dep) / 2
    corners = {k_: q - center for k_, q in corners.items()}
    if error:
        rng = np.random.default_rng(seed)
        shown = [c_ for c_ in corners if c_ != "br"]  # br's three edges are all hidden
        name = shown[int(rng.integers(0, len(shown)))]
        ang = float(rng.uniform(0, 2 * np.pi))
        corners[name] = corners[name] + float(error) * _p(math.cos(ang), math.sin(ang))
    vis = [[corners[a], corners[b]] for a, b in _CUBE_EDGES[:9]]
    if px is None:
        visible = Lines(vis, role="wall", color=col, shot=shot)
    else:
        visible = Lines(vis, role="diagram", px=px, color=col, shot=shot)
    visible.cap_style = m.CapStyleType.ROUND
    hidden = Sketch(*(st.dashed(corners[a], corners[b], px=1.5, color=col, shot=shot)
                      for a, b in _CUBE_EDGES[9:]))
    P = lambda q: q - center  # noqa: E731
    lines = []
    for i in range(1, cards):
        y = s * i / cards
        lines.append([P(_p(0, y)), P(_p(s, y))])                    # front face
        lines.append([P(_p(0, y)), P(_p(0, y) + dep)])              # left face
    if cards:
        for i in range(1, 6):
            f = i / 6
            lines.append([P(ful + dep * f), P(fur + dep * f)])      # the top face's hatching
    g = Sketch(visible, hidden, Lines(lines, role="diagram", opacity=0.75, color=col, shot=shot))
    g.corners, g.edges = corners, list(_CUBE_EDGES)
    return _over(g)


def flat_cube(side: float = 2.0, *, seed: int = 0, shot: Shot | None = None) -> m.VGroup:
    """§ 19's figure (2): the same Cube as the Square sees it, a flat, irregular-looking six-
    sided outline with no inner edges, its inside a confused scribble laid open to view.

    Family: [0] outline, [1] scribble.

    Args:
        side: The cube's side (the outline is figure (1)'s silhouette).
        seed: The scribble's seed.
        shot: The shot to stroke for; the current one if None.
    """
    s = float(side)
    dep = 0.6 * s * _p(-np.cos(np.pi / 6), np.sin(np.pi / 6))
    fl, fr, fur, ful = _p(0, 0), _p(s, 0), _p(s, s), _p(0, s)
    hexagon = [fl, fr, fur, fur + dep, ful + dep, fl + dep, fl]
    center = (fl + fur + dep) / 2
    hexagon = [q - center for q in hexagon]
    outline = Lines([hexagon], role="wall", px=3.0, shot=shot)
    rng = np.random.default_rng(seed)
    poly = np.array(hexagon)[:, :2]

    def inside(x: float, y: float) -> bool:
        k = len(poly) - 1
        c = False
        for i in range(k):
            (x1, y1), (x2, y2) = poly[i], poly[i + 1]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        return c

    strokes = []
    xmin, ymin = poly.min(axis=0)
    xmax, ymax = poly.max(axis=0)
    for _ in range(70):  # dense strokes slanting steeply up to the right
        x, y = rng.uniform(xmin, xmax), rng.uniform(ymin, ymax)
        ang = np.deg2rad(rng.uniform(62, 78))
        ln = rng.uniform(0.15, 0.45) * s
        a, b = _p(x, y), _p(x + ln * np.cos(ang), y + ln * np.sin(ang))
        if inside(*a[:2]) and inside(*b[:2]):
            strokes.append([a, b])
    yb = ymin + 0.33 * (ymax - ymin)
    loop = []
    for t in np.linspace(0, 1, 120):  # a band of loops and zigzags through the lower middle
        x = xmin + 0.15 * (xmax - xmin) + 0.7 * (xmax - xmin) * t
        y = yb + 0.06 * s * np.sin(2 * np.pi * 9 * t) + 0.03 * s * np.cos(2 * np.pi * 23 * t)
        x += 0.05 * s * np.cos(2 * np.pi * 9 * t)
        if inside(x, y):
            loop.append(_p(x, y))
    if len(loop) > 1:
        strokes.append(loop)
    g = Sketch(outline, Lines(strokes, role="diagram", px=1.0, opacity=0.65, shot=shot))
    return _over(g)


def _edge_points(cube: m.VGroup) -> np.ndarray:
    """The twelve edges of an `oblique_cube` as they stand, (12, 2, 3)."""
    vis = np.asarray(cube[0].points, float).reshape(-1, 4, 3)
    ends = [np.array([c[0], c[3]]) for c in vis[:9]]
    for d in cube[1].submobjects:
        q = np.asarray(d.points, float)
        ends.append(np.array([q[0], q[-1]]))
    return np.array(ends)


def recall(cube: m.VGroup, *, succeed: bool = True, error: float = 0.0, seed: int = 0,
           run_time: float = 2.0) -> m.Animation:
    """A remembered Cube (s22 LR18): its twelve edges start scattered (offsets up to a third of
    the side, turned up to 30°) and drift toward their places. With `succeed=False` they stop
    at 70 % of the way, gaps at every corner, and fade; with `succeed=True` they close, and
    `error` moves one corner (chosen by `seed`) so its three edges meet a little askew, the
    card lines coming up last. Pure tweens; the cube is changed in place, and recalled again
    from its true shape (recall it where it stands).

    Args:
        cube: An `oblique_cube`.
        succeed: Whether the edges close.
        error: The askew corner's displacement in units (with `succeed`).
        seed: The scatter's and the corner's seed.
        run_time: Seconds.
    """
    rng = np.random.default_rng(seed)
    true = getattr(cube, "_true_edges", None)
    ref_leaf = cube[2] if cube[2].has_points() else None
    ref = ref_leaf.get_center() if ref_leaf is not None else np.zeros(3)
    if true is None:
        true = _edge_points(cube)
        cube._true_edges, cube._true_ref = true.copy(), ref.copy()
    else:
        true = true + (ref - cube._true_ref)
    final = true.copy()
    side = float(np.linalg.norm(true[0][1] - true[0][0]))
    if succeed and error:
        pts = final[:9].reshape(-1, 3)  # a corner of the visible edges: its skew shows
        uniq = []
        for q in pts:
            if not any(np.allclose(q, u, atol=1e-6) for u in uniq):
                uniq.append(q.copy())
        pick = uniq[int(rng.integers(0, len(uniq)))].copy()
        ang = float(rng.uniform(0, 2 * np.pi))
        delta = float(error) * _p(math.cos(ang), math.sin(ang))
        for e in range(len(final)):
            for j in range(2):
                if np.allclose(final[e][j], pick, atol=1e-6):
                    final[e][j] = final[e][j] + delta
    offs = [_p(*(rng.normal(size=2))) for _ in range(12)]
    offs = [_unit(o) * rng.uniform(0.3, 1.0) * side / 3 for o in offs]
    turns = rng.uniform(-np.pi / 6, np.pi / 6, 12)

    def edges_at(sfrac: float) -> np.ndarray:
        out = np.empty_like(final)
        for e in range(12):
            a, b = final[e]
            mid = (a + b) / 2
            R = _rot2(turns[e] * (1 - sfrac))
            out[e, 0] = mid + R @ (a - mid) + offs[e] * (1 - sfrac)
            out[e, 1] = mid + R @ (b - mid) + offs[e] * (1 - sfrac)
        return out

    if succeed:
        plan = [(0.0, 0.0, 0.0), (0.55, 1.0, 0.0), (1.0, 1.0, 1.0)]
    else:
        plan = [(0.0, 0.0, 0.0), (0.35, 1.0, 0.0), (0.7, 1.0, 0.0), (0.7, 0.0, 0.0)]
    vis_leaf, dashed, cards_leaf = cube[0], list(cube[1].submobjects), cube[2]
    a_vis = _leaf_alpha(vis_leaf)
    a_cards = _leaf_alpha(cards_leaf) if cards_leaf.has_points() else None
    base_cards = getattr(cube, "_cards_alpha", None)
    if a_cards is not None and base_cards is None:
        cube._cards_alpha = a_cards
        base_cards = a_cards
    vis_a0 = getattr(cube, "_vis_alpha", None)
    if vis_a0 is None:
        cube._vis_alpha = a_vis
        vis_a0 = a_vis
    keys_vis, keys_d = [], [[] for _ in dashed]
    keys_c = []
    for sfrac, alpha, cards_a in plan:
        E = edges_at(sfrac)
        fv = vis_leaf.copy()
        fv.set_points(_straight_segments(E[:9]))
        _set_leaf_alpha(fv, vis_a0, alpha)
        keys_vis.append(fv)
        for i, d in enumerate(dashed):
            fd = d.copy()
            fd.put_start_and_end_on(E[9 + i][0], E[9 + i][1]) if hasattr(
                fd, "put_start_and_end_on") else fd.set_points(_straight(E[9 + i]))
            _times_alpha(fd, 0.0)
            _times_alpha(fd, 1.0)
            for name in ("stroke_rgbas",):
                rows = np.array(getattr(fd, name), float)
                rows[:, 3] = alpha
                setattr(fd, name, rows)
            keys_d[i].append(fd)
        if base_cards is not None:
            fc = cards_leaf.copy()
            _set_leaf_alpha(fc, base_cards, cards_a)
            keys_c.append(fc)
    # introducers: a cube not yet in the scene joins it when the recall begins (scattered and
    # unseen), not at the start of the line its cue is in
    anims = [m.Transform(vis_leaf, keys=tuple(keys_vis), run_time=run_time, rate_func=m.smooth,
                         introducer=True)]
    for d, ks in zip(dashed, keys_d):
        anims.append(m.Transform(d, keys=tuple(ks), run_time=run_time, rate_func=m.smooth,
                                 introducer=True))
    if keys_c:
        anims.append(m.Transform(cards_leaf, keys=tuple(keys_c), run_time=run_time,
                                 rate_func=m.smooth, introducer=True))
    return m.AnimationGroup(*anims)


def _straight_segments(E: np.ndarray) -> np.ndarray:
    """Separate straight segments (each its own subpath) as cubic points."""
    return np.concatenate([_straight(np.array([a, b])) for a, b in E])


class _Then(m.Transform):
    """A keyed transform that, as it finishes, makes the same change on the mobject itself
    (as `.animate` replays its calls), so the mobject's own state agrees with its look."""

    def __init__(self, mob: m.Mobject, then: Callable[[m.Mobject], Any],
                 **options: Any) -> None:
        self._then = then
        super().__init__(mob, **options)

    def finish(self) -> None:
        self._then(self.mobject)
        super().finish()


def _dash_segment(path: DashedPath, a: np.ndarray, b: np.ndarray, pieces: int,
                  shot: Shot) -> None:
    """A dashed straight segment of a fixed number of equal pieces, its dashes `path.on` px
    on and `path.off` off from `a` and ending with a dash at `b` (the period stretched a
    little to fit), so states of different lengths keep their dashes in pixels and tween
    between one another piece for piece."""
    L = float(np.linalg.norm(_v3(b) - _v3(a)))
    P = shot.u(path.on + path.off)
    duty = path.on / (path.on + path.off)
    k = max(0, int(round(L / P - duty)))
    period = 1.0 / (k + duty) if L > 1e-12 else 1.0  # in the path's parameter
    path.set_points(_straight(np.linspace(_v3(a), _v3(b), int(pieces) + 1)))
    path.paint = path.paint.but(dash=(period, duty, 0.0))
    path.set_stroke(width=shot.sw(path.px))


class WireCube(Sketch):
    """A wireframe cube in oblique projection: `.front`, `.back` (squares), `.edges` (the four
    joining edges); `fold()` lays it flat into its front square, `grow()` raises it back."""

    def _set_open(self, frac: float) -> WireCube:
        """The back square at `frac` of the offset from the front (1 open, 0 folded) and the
        edges between, at once, wherever it stands; dashed edges keep 6 px dashes."""
        h = self.side / 2
        corners = [_p(-h, -h), _p(h, -h), _p(h, h), _p(-h, h)]
        want = self.offset * float(frac)
        back = np.array(corners + corners[:1]) + want
        S = lambda pts: _to_scene(self, np.array(pts))  # noqa: E731
        shot = getattr(self, "_shot", None) or _style().shot()
        if isinstance(self.back, DashedPath):
            self.back._cut([(S(back), True)], shot)
        else:
            self.back.set_points(_straight(S(back)))
        for e, q in zip(self.edges.submobjects, corners):
            seg = S([q, q + want + _p(1e-6, 0.0)])
            if isinstance(e, DashedPath):
                _dash_segment(e, seg[0], seg[1], self._pieces, shot)
            else:
                e.set_points(_straight(seg))
        self.open_frac = float(frac)
        self.folded = float(frac) <= 1e-9
        return self

    def set_folded(self, folded: bool = True) -> WireCube:
        """Fold it flat (the back on the front, the edges shrunk into the front's corners) or
        open it, at once (wherever it stands)."""
        return self._set_open(0.0 if folded else 1.0)

    def restroke(self, shot: Shot | None = None) -> WireCube:
        """Reset the stroke widths (and the dashes) for a shot (None: the current one)."""
        self._shot = _shot(shot)
        super().restroke(self._shot)
        if isinstance(self.back, DashedPath):
            self._set_open(float(getattr(self, "open_frac", 1.0)))
        return self

    def _open_to(self, frac: float, run_time: float) -> m.Animation:
        if not isinstance(self.back, DashedPath):
            return self.animate(lambda w: w._set_open(frac), run_time=run_time)
        n = 12  # dashed: keyed states, each edge's dashes laid out for its length

        def state(i: int) -> Callable[[m.Mobject], m.Mobject]:
            def at(w: m.Mobject) -> m.Mobject:
                f0 = float(getattr(w, "open_frac", 0.0 if w.folded else 1.0))
                return w._set_open(f0 + (frac - f0) * i / n)
            return at

        return _Then(self, lambda w: w._set_open(frac),
                     keys=(None, *(state(i) for i in range(1, n + 1))), run_time=run_time,
                     rate_func=m.smooth)

    def fold(self, *, run_time: float = 1.0) -> m.Animation:
        """The back square slides onto the front while the edges shrink into its corners (a
        pure tween; keyed when dashed, so the dashes stay 6 px)."""
        return self._open_to(0.0, run_time)

    def grow(self, *, run_time: float = 1.4) -> m.Animation:
        """The back square slides out to the offset while the edges grow from the corners
        (build it folded first: `set_folded()`)."""
        return self._open_to(1.0, run_time)


def wire_cube(side: float = 1.0, *, offset: tuple[float, float] | None = None,
              dashed: bool = False, color: Any = None, px: float = 1.5,
              at: np.ndarray | None = None, shot: Shot | None = None) -> WireCube:
    """A plain wireframe cube in oblique projection (library request 32; the dedication's
    cube, § 1's hypothetical one): its front square centered at `at`, its back square moved
    by `offset`, four joining edges.

    Args:
        side: The front square's side.
        offset: Where the back square lies from the front, in units; None for (0.6, 0.44) ×
            `side` (the contract's (0.6, 0.44) at side 1).
        dashed: Drawn dashed (6 on, 6 off): a hypothetical solid.
        color: `EDGE` by default.
        px: Stroke width in px.
        at: The front square's center (the origin by default).
        shot: The shot to stroke for; the current one if None.

    Returns:
        A `WireCube` (`.front`, `.back`, `.edges`; `fold`, `grow`, `set_folded`).
    """
    st = _style()
    s = _shot(shot)
    col = st.EDGE if color is None else color
    sd = float(side)
    off = _p(*(offset if offset is not None else (0.6 * sd, 0.44 * sd)))
    c = _p(0, 0) if at is None else _v3(at)
    h = sd / 2
    sq = np.array([c + _p(-h, -h), c + _p(h, -h), c + _p(h, h), c + _p(-h, h), c + _p(-h, -h)])
    if dashed:
        front = DashedPath([(sq, True)], color=col, px=px, shot=s)
        back = DashedPath([(sq + off, True)], color=col, px=px, shot=s)
        edges = Sketch(*(DashedPath([(np.array([q, q + off]), False)], color=col, px=px, shot=s)
                         for q in sq[:4]))
    else:
        front = Lines([sq], role="diagram", px=px, color=col, shot=s)
        back = Lines([sq + off], role="diagram", px=px, color=col, shot=s)
        edges = Sketch(*(Lines([[q, q + off]], role="diagram", px=px, color=col, shot=s)
                         for q in sq[:4]))
    g = WireCube(edges, back, front)
    _add_frame(g, c)
    g.front, g.back, g.edges, g.offset, g.side, g.folded = front, back, edges, off, sd, False
    g.open_frac, g._shot = 1.0, s
    g._pieces = max(4, 4 * int(round(float(np.linalg.norm(off)) / s.u(12.0))))
    if dashed:
        g._set_open(1.0)  # the edges laid out as every fold and grow lays them
    return _over(g)


class ObliqueSweep(Sketch):
    """A square swept upward into a Cube in the book's oblique manner (library request 32,
    s16.104): `.base` (the parallelogram the Square lies in, in his gold: [0] its front and
    right sides, [1] its back and left sides, which give way to the dashed hidden edges as
    the Cube rises), `.top` (the moving square), `.trails` (the three visible corners'
    trails, then the interior points'), `.rings` (hollow marks at the interior points'
    starts), `.dots` (the interior points), `.hidden` (the three dashed hidden edges).
    `sweep(to)` tweens the height (a fraction of the side); `vertices()`, `faces()`,
    `edges()` are built for the height of the last sweep asked for. It may be moved or
    scaled: every state is rebuilt where it stands.
    """

    def _corners_local(self, h: float) -> dict[str, np.ndarray]:
        s, d = self.side, self.depth_vec
        fl = -_p(s / 2, 0) - d / 2
        base = {"fl": fl, "fr": fl + _p(s, 0), "br": fl + _p(s, 0) + d, "bl": fl + d}
        up = _p(0, s * h)
        return {**base, **{k_ + "u": q + up for k_, q in base.items()}}

    def _corners(self, h: float) -> dict[str, np.ndarray]:
        loc = self._corners_local(h)
        return {k_: _to_scene(self, q[None, :])[0] for k_, q in loc.items()}

    def _grid_local(self) -> list[np.ndarray]:
        nx, ny = self.grid_n
        c = self._corners_local(0.0)
        return [c["fl"] + (c["fr"] - c["fl"]) * i / (nx + 1) + (c["bl"] - c["fl"]) * j / (ny + 1)
                for i in range(1, nx + 1) for j in range(1, ny + 1)]

    def set_h(self, h: float) -> ObliqueSweep:
        """The height, as a fraction of the side (at once)."""
        self.h = float(h)
        cl = self._corners_local(self.h)
        S = lambda pts: _to_scene(self, np.array(pts))  # noqa: E731
        top = S([cl["flu"], cl["fru"], cl["bru"], cl["blu"], cl["flu"]])
        for leaf in self.top.family_members_with_points():
            leaf.set_points(_straight(top))
        up = _p(0, self.side * self.h)
        starts = [cl["fl"], cl["fr"], cl["br"]] + self._grid_local()
        for tr, q in zip(self.trails.submobjects, starts):
            seg = S([q, q + up + _p(0, 1e-6)])
            for leaf in tr.family_members_with_points():
                leaf.set_points(_straight(seg))
        for dot, q in zip(self.dots.submobjects, self._grid_local()):
            dot.move_to(S([q + up])[0])
        hid = [(cl["bl"], cl["br"]), (cl["fl"], cl["bl"]), (cl["bl"], cl["blu"] + _p(0, 1e-6))]
        shown = min(1.0, 4.0 * self.h)
        for dl, (a, b) in zip(self.hidden.submobjects, hid):
            dl._cut([(S([a, b]), False)], _style().shot())
            dl.set_stroke(opacity=shown)
        for leaf in self.base[1].family_members_with_points():
            base_a = getattr(leaf, "_base_alpha", None)
            if base_a is not None:
                _set_leaf_alpha(leaf, base_a, 1.0 - shown)
        return self

    def sweep(self, to: float, *, run_time: float = 1.5) -> m.Animation:
        """Sweep to height `to` (a fraction of the side): a pure tween."""
        self._planned = float(to)
        return self.animate(lambda o: o.set_h(to), run_time=run_time)

    def vertices(self, h: float | None = None) -> m.VGroup:
        """Eight `EDGE` dots at the corners (not added; fade them in)."""
        st = _style()
        c = self._corners(self._planned if h is None else h)
        g = m.VGroup(*(m.Dot(q, radius=st.shot().u(3.0), color=st.EDGE) for q in c.values()))
        return _over(g)

    def faces(self, h: float | None = None) -> m.VGroup:
        """The six faces as polygons, fill 0 (not added)."""
        c = self._corners(self._planned if h is None else h)
        quads = [("fl", "fr", "fru", "flu"), ("bl", "br", "bru", "blu"), ("fl", "bl", "blu", "flu"),
                 ("fr", "br", "bru", "fru"), ("fl", "fr", "br", "bl"), ("flu", "fru", "bru", "blu")]
        return _over(m.VGroup(*(Lines([[c[a], c[b], c[cc], c[d], c[a]]], role="diagram")
                                for a, b, cc, d in quads)))

    def edges(self, h: float | None = None) -> m.VGroup:
        """The twelve edges as segments (not added)."""
        c = self._corners(self._planned if h is None else h)
        pairs = [("fl", "fr"), ("fr", "br"), ("br", "bl"), ("bl", "fl"), ("flu", "fru"),
                 ("fru", "bru"), ("bru", "blu"), ("blu", "flu"), ("fl", "flu"), ("fr", "fru"),
                 ("br", "bru"), ("bl", "blu")]
        return _over(m.VGroup(*(Lines([[c[a], c[b]]], role="diagram") for a, b in pairs)))

    def from_plan(self, square: m.Mobject, *, run_time: float = 1.6) -> m.Animation:
        """The plan square (axis-aligned, side `side`, centered where this sweep's base is)
        morphs into the base, its interior points following the same affine map; a figure's
        eye fades (a solid's face has none). The square is changed, not replaced: give it
        the base's place in the scene afterwards, or fade it as the base shows."""
        c0 = _v3(square.get_center())
        s = self.side * _frame_scale(self)
        M = np.eye(3)
        M[0, 1] = self.depth_vec[0] / self.side
        M[1, 1] = self.depth_vec[1] / self.side
        center = _to_scene(self, np.zeros((1, 3)))[0]

        def mapped(sq: m.Mobject) -> m.Mobject:
            for leaf in sq.family_members_with_points():
                q = np.asarray(leaf.points, float)
                leaf.set_points(center + (q - c0) @ M.T)
            if _is_figure(sq):
                _times_alpha(sq.submobjects[2], 0.0)
            return sq

        nx, ny = self.grid_n
        plan = [c0 + _p(-s / 2 + s * i / (nx + 1), -s / 2 + s * j / (ny + 1))
                for i in range(1, nx + 1) for j in range(1, ny + 1)]
        moves = [square.animate(mapped, run_time=run_time)]
        for dot, q0, q1 in zip(self.dots.submobjects, plan,
                               _to_scene(self, np.array(self._grid_local()))):
            target = dot.copy().move_to(q1 + _p(0, self.side * self.h * _frame_scale(self)))
            dot.move_to(q0)
            moves.append(m.Transform(dot, target, run_time=run_time))
        return m.AnimationGroup(*moves)


def oblique_sweep(side: float = 2.0, *, center: np.ndarray | None = None,
                  recede: float = np.pi / 4, depth: float = 0.5,
                  points: tuple[int, int] = (3, 3), base_color: Any = None,
                  shot: Shot | None = None) -> ObliqueSweep:
    """A square swept "upward" (screen up) into a Cube, as the book draws solids (library
    request 32; § 16's plate): the base a parallelogram whose depth edges recede at `recede`
    (45°), `depth` of the side; the square climbs from it, its corners and a grid of interior
    points leaving thin luminous trails, each interior point leaving a hollow ring where it
    began: no point passes through another's place.

    Args:
        side: The square's side.
        center: The base's center (the origin by default).
        recede: The depth edges' angle.
        depth: Their length, as a fraction of the side.
        points: The interior grid (3 × 3).
        base_color: The base and top's color (`GOLD`, the Square's).
        shot: The shot to stroke for; the current one if None.

    Returns:
        An `ObliqueSweep` at height 0 (`sweep(to)`, `from_plan(square)`, `vertices()`,
        `faces()`, `edges()`).
    """
    st = _style()
    s_ = _shot(shot)
    g = ObliqueSweep()
    origin = _p(0, 0) if center is None else _v3(center)
    g.side = float(side)
    g.depth_vec = float(depth) * float(side) * _p(math.cos(recede), math.sin(recede))
    g.grid_n, g.h, g._planned = (int(points[0]), int(points[1])), 0.0, 0.0
    col = st.GOLD if base_color is None else base_color
    c = {k_: q + origin for k_, q in g._corners_local(0.0).items()}
    grid = [q + origin for q in g._grid_local()]
    front = _Luminous(_straight(np.array([c["fl"], c["fr"], c["br"]])), color=col, glow="gold",
                      shot=s_)
    back = _Luminous(_straight(np.array([c["br"], c["bl"], c["fl"]])), color=col, glow="gold",
                     shot=s_)
    for leaf in back.family_members_with_points():
        leaf._base_alpha = _leaf_alpha(leaf)
    base = Sketch(front, back)
    ring = np.array([c["fl"], c["fr"], c["br"], c["bl"], c["fl"]])
    top = _Luminous(_straight(ring), color=col, glow="gold", shot=s_)
    trails = Sketch()
    for q in [c["fl"], c["fr"], c["br"]]:
        trails.add(_Luminous(_straight(np.array([q, q + _p(0, 1e-6)])), shot=s_))
    for q in grid:
        trails.add(_Luminous(_straight(np.array([q, q + _p(0, 1e-6)])), px=1.5, gain=0.6,
                             shot=s_))
    rings_ = Sketch(*(Lines([_arc(q, s_.u(5.0), 0, 2 * np.pi, 16)], role="diagram",
                            color=st.EDGE, shot=s_) for q in grid))
    dots = Sketch(*(m.Dot(q, radius=s_.u(2.5), color=st.EDGE) for q in grid))
    hidden = Sketch(*(DashedPath([(np.array([a, b + _p(0, 1e-6)]), False)], shot=s_)
                      for a, b in ((c["bl"], c["br"]), (c["fl"], c["bl"]), (c["bl"], c["bl"]))))
    g.add(base, hidden, trails, rings_, top, dots)
    _add_frame(g, origin)
    g.base, g.hidden, g.trails, g.rings, g.top, g.dots = base, hidden, trails, rings_, top, dots
    g.set_h(0.0)
    return _over(g)


class Tesseract2D(Sketch):
    """A tesseract turning in the x-w and y-z planes, projected flat (the dedication, § 20).

    `set_angle(a)` turns it; `turning(run_time, turns)` is a procedure that turns it, where it
    stands: it carries a local frame (three invisible points), so it turns in place however
    it was moved or scaled (by itself, in a group such as a `world_thumb`, or by a tween).
    Family: [0] its 32 edges in one path, then the frame's points.
    """

    _unseen = True

    def __init__(self, size: float = 1.5, angle: float = 0.0, eye_w: float = 3.0,
                 view: float = 0.42) -> None:
        super().__init__()
        self.size = float(size)
        self.eye_w = float(eye_w)
        self.view = float(view)
        self.angle = float(angle)
        v = np.array([[(i >> k) & 1 for k in range(4)] for i in range(16)], float) * 2 - 1
        self._verts4 = v
        self._edges = [(i, j) for i in range(16) for j in range(i + 1, 16)
                       if bin(i ^ j).count("1") == 1]
        self.add(Lines([], role="diagram"))
        _add_frame(self, np.zeros(3))
        self.set_angle(self.angle)

    @property
    def center_point(self) -> np.ndarray:
        """Its turning center, where it now stands."""
        return np.asarray(self._frame_pts[0].points[0], float).copy()

    def points_at(self, angle: float) -> np.ndarray:
        """The projected vertices (16, 3) at a turning angle, where it now stands."""
        a = float(angle)
        x, y, z, w = self._verts4.T
        x, w = x * np.cos(a) - w * np.sin(a), x * np.sin(a) + w * np.cos(a)
        y, z = y * np.cos(a) - z * np.sin(a), y * np.sin(a) + z * np.cos(a)
        f = self.eye_w / (self.eye_w - w)                 # 4D to 3D, perspective from w
        x3, y3, z3 = x * f, y * f, z * f
        t = self.view                                     # 3D to the plane, a fixed oblique view
        px = x3 + z3 * np.cos(np.pi / 6) * t
        py = y3 + z3 * np.sin(np.pi / 6) * t
        k = self.size / 2 / 1.6
        return _to_scene(self, np.column_stack([px * k, py * k, np.zeros(16)]))

    def set_angle(self, angle: float) -> Tesseract2D:
        """Turn it to `angle` (radians), in place."""
        self.angle = float(angle)
        P = self.points_at(self.angle)
        from flatland.world import _segments_to_points

        self[0].set_points(_segments_to_points([[P[i], P[j]] for i, j in self._edges]))
        return self

    def turning(self, run_time: float = 6.0, turns: float = 0.5) -> m.Animation:
        """A procedure that turns it through `turns` full turns."""
        a0 = self.angle

        def step(mob: m.Mobject, alpha: float) -> None:
            self.set_angle(a0 + 2 * np.pi * turns * alpha)

        return m.UpdateFromAlphaFunc(self, step, run_time=run_time, rate_func=m.linear)


def projected_tesseract(size: float = 1.5, *, angle: float = 0.0) -> m.VGroup:
    """A tesseract as a flat projection, for 2D scenes (the dedication, § 20): its 32 edges in
    `STONE` (recolor with `set_stroke`), centered on the origin, turned by `angle` in the x-w
    and y-z planes. Turn it with `set_angle` or `turning()`.

    Args:
        size: About its width, in units.
        angle: The turning angle, in radians.
    """
    return _over(Tesseract2D(size, angle))


def protractor(vertex: np.ndarray, *, radius: float = 1.0,
               shot: Shot | None = None) -> m.VGroup:
    """A protractor at `vertex` (§ 2's 60°, 90°, and 108°; § 3, § 5): a half circle over its
    diameter, ticks every 5° and 10°, figures every 30°.

    Args:
        vertex: The center of its straight edge.
        radius: Its radius, in units.
        shot: The shot to size for; the current one if None.
    """
    st = _style()
    shot = _shot(shot)
    v = _v3(vertex)
    R = float(radius)
    lines = [_arc(v, R, 0, np.pi, 72), [v + _p(-R, 0), v + _p(R, 0)]]
    nums = m.VGroup()
    for deg in range(0, 181, 5):
        a = np.deg2rad(deg)
        u = _p(np.cos(a), np.sin(a))
        h = shot.u(14 if deg % 10 == 0 else 7)
        lines.append([v + u * R, v + u * (R - h)])
        if deg % 30 == 0:  # inside the ticks; 0 and 180 lifted off the straight edge
            t = st.text(str(deg), 30, color=st.STONE, shot=shot)
            r = R - shot.u(14) - shot.u(6) - 0.5 * float(np.hypot(t.width, t.height))
            lift = np.deg2rad(min(max(deg, 0), 180))
            if deg in (0, 180):
                lift = np.arcsin(min(0.95, (0.5 * t.height + shot.u(8)) / r))
                lift = lift if deg == 0 else np.pi - lift
            t.move_to(v + r * _p(np.cos(lift), np.sin(lift)))
            nums.add(t)
    g = Sketch(Lines(lines, role="diagram", shot=shot), nums)
    return _under(g)


# ── the book's figures ──────────────────────────────────────────────────────────────────


def figure_p15(*, R: float = 2.6, center: np.ndarray | None = None) -> m.VGroup:
    """The house of § 2 as the book draws it on p. 15: a pentagon with the roof RO, OF drawn
    heavier, the Men's door over the middle of the West wall RA, the Women's door a third of
    the way up the East wall FB from B, each a dotted opening between two jambs, the floor AB
    doorless; letters O, F, B, A, R at the corners and the script labels "Men’s door" and
    "Women’s door", each underlined from its door. Upright (a vertex due North), since houses
    are never turned (bible § 3.1); the book's engraving leans 13°. The labels need R ≥ 2.6.

    Attributes of the result: `roof`, `walls`, `jambs`, `openings` (the dotted gaps),
    `letters`, `labels`.

    Args:
        R: The pentagon's circumradius, in units.
        center: Its center (the origin by default).
    """
    st = _style()
    k = _k()
    c = np.zeros(3) if center is None else _v3(center)
    ang = np.pi / 2 + np.arange(5) * 2 * np.pi / 5
    O, Rv, A, B, F = (c + _p(R * np.cos(a), R * np.sin(a)) for a in ang)  # N, W, SW, SE, E
    men0, men1 = Rv + 0.25 * (A - Rv), Rv + 0.80 * (A - Rv)
    wc = 2 / 3
    wom0, wom1 = F + (wc - 1 / 16) * (B - F), F + (wc + 1 / 16) * (B - F)
    roof = Lines([[Rv, O, F]], role="roof")
    walls = Lines([[Rv, men0], [men1, A, B, wom1], [wom0, F]], role="wall")
    jambs = Lines([_jamb(Rv, A, men0, 0.16 * k), _jamb(Rv, A, men1, 0.16 * k),
                   _jamb(F, B, wom0, 0.16 * k), _jamb(F, B, wom1, 0.16 * k)], role="partition")
    openings = Sketch(*(m.DashedLine(a, b, dash_length=0.04 * k, dashed_ratio=0.35)
                        .set_stroke(st.STONE, width=st.shot().sw(1.5)) for a, b in
                        ((men0, men1), (wom0, wom1))))
    names = letters([O, Rv, A, B, F], ["O", "R", "A", "B", "F"])
    # the book's script labels, each underlined from its door (p. 15): "Men's door" from
    # just inside the West opening, "Women's door" below it, its underline reaching the East
    # opening. Set level (the engraving slopes them), so no underline runs into its label.
    gap, pad = 0.06 * k, 0.12 * k

    def on_line(text: str, anchor: np.ndarray, ends_at_anchor: bool):
        t = st.text(text, 36, italic=True, color=st.STONE)
        w = t.width
        start = anchor - _p(w + 2 * pad, 0) if ends_at_anchor else anchor
        t.move_to(start + _p(pad + w / 2, gap + t.height / 2))
        return t, [start, start + _p(w + 2 * pad, 0)]

    wom_mid = (wom0 + wom1) / 2
    a_m = Rv + 0.35 * (A - Rv) + _p(0.12 * k, 0.0)  # in the opening's upper part
    a_w = wom_mid + _p(-0.12 * k, 0.0)
    lab_m, und_m = on_line("Men\u2019s door", a_m, False)
    lab_w, und_w = on_line("Women\u2019s door", a_w, True)
    unders = Lines([und_m, und_w], role="diagram")
    labels = Sketch(lab_m, lab_w, unders)
    g = Sketch(roof, walls, jambs, openings, names, labels)
    g.roof, g.walls, g.jambs, g.openings, g.letters, g.labels = (roof, walls, jambs, openings,
                                                                 names, labels)
    g.set_z_index(st.Z.OVER)
    return g


def _jamb(a: np.ndarray, b: np.ndarray, at: np.ndarray, length: float) -> list:
    d = _unit(b - a)
    n = np.array([-d[1], d[0], 0.0])
    return [at - n * length / 2, at + n * length / 2]


def figure_p31(case: int = 1, *, scale: float = 1.0, center: np.ndarray | None = None,
               distance: float = 1.5, eye_gap: float | None = None) -> m.VGroup:
    """§ 6's eye-glance figures (p. 31): (1) the Merchant, an equilateral Triangle seen
    corner-on, and (2) the Physician, a Pentagon. The observer's eye bisects the vertex A, the
    dashed lines of sight from the corners beside it fix the ends D and E of the bar DAE he
    sees, and the bar is filled with what he would see through dense fog (`sight.cast`, with
    `FOG_DENSE`, his eye `distance` units from the real figure): bright at A, shading away fast
    for the Triangle, slowly for the Pentagon.

    Letters follow the figures: C, B, D, E for (1) (A unlettered, as printed); C′, D′, A′, E′,
    B′ for (2). Attributes of the result: `figure` (the polygon), `eye`, `lines` (sight lines
    and arrowheads), `glance`, `bar`, `letters`, `rows`.

    Args:
        case: 1 (the Merchant) or 2 (the Physician).
        scale: The Triangle's circumradius in units (the Pentagon's sides are 1.1 times the
            Triangle's, as printed).
        center: Where the middle of the figure's bounding box goes (the origin by default).
        distance: The eye's distance from A in the real scene, in units, for the bar's
            brightness (d₀ of `FOG_DENSE` by default, where A shows at 0.76).
        eye_gap: The eye's distance from A in figure widths; None for the book's (1.3 for
            the Triangle, 1.22 for the Pentagon).

    The script label "Eye-glance" (size 36, the floor for lowercase) needs room inside the
    figure: a `scale` of about 2.2 for the Triangle, 1.3 for the Pentagon.
    """
    from flatland import sight

    st = _style()
    k = _k()
    R = float(scale)
    if case == 1:
        Rf, n, a_ang = R, 3, 0.0                       # A points East
        heading_in = np.pi                             # the glance runs West into the figure
    elif case == 2:
        Rf = 1.1 * R * np.sqrt(3) / (2 * np.sin(np.pi / 5))
        n, a_ang = 5, np.deg2rad(18.0)                 # A′ is the right-hand corner
        heading_in = a_ang + np.pi
    else:
        raise ValueError("case is 1 (the Merchant) or 2 (the Physician)")
    start = a_ang if case == 1 else np.pi / 2           # case 2 stands on its base, C′ on top
    V = [_p(Rf * np.cos(start + 2 * np.pi * i / n), Rf * np.sin(start + 2 * np.pi * i / n))
         for i in range(n)]
    ia = int(np.argmin([abs(((np.arctan2(v[1], v[0]) - a_ang + np.pi) % (2 * np.pi)) - np.pi)
                        for v in V]))
    A = V[ia]
    Cn, Bn = V[(ia + 1) % n], V[(ia - 1) % n]          # the corners beside A: C above, B below
    out_dir = _p(np.cos(a_ang), np.sin(a_ang))
    width = 1.5 * R
    fig_width = width if case == 1 else 2 * Rf * np.sin(2 * np.pi / 5)
    gap = (1.3 if case == 1 else 1.22) if eye_gap is None else float(eye_gap)
    eye_pt = A + out_dir * (gap * fig_width)
    perp = _p(-out_dir[1], out_dir[0])

    def cross_bar(q: np.ndarray) -> np.ndarray:  # where eye–q meets the bar's line through A
        d = q - eye_pt
        t = float(((A - eye_pt) @ out_dir) / (d @ out_dir))
        return eye_pt + d * t

    D, E = cross_bar(Cn), cross_bar(Bn)
    # the bar's brightness: the real figure (R 0.5) seen from `distance` with dense fog
    unit_poly = [v / Rf * 0.5 for v in V]
    eye_real = unit_poly[ia] + out_dir * float(distance)
    segs = np.array([[unit_poly[i][:2], unit_poly[(i + 1) % n][:2]] for i in range(n)])
    world = sight.Sightable.of_lines(segs, 1.0, np.array(m.ManimColor(st.EDGE).to_rgb()))
    half = float(np.arctan2(abs((unit_poly[(ia + 1) % n] - eye_real) @ perp),
                            -((unit_poly[(ia + 1) % n] - eye_real) @ out_dir)))
    rows = sight.cast(eye_real, heading_in, world, fov=2 * half, n=160, fog=sight.FOG_DENSE)
    target = np.zeros(3) if center is None else _v3(center)
    S = lambda q: q  # noqa: E731  (built in place, then centered on `target`)
    poly = Lines([[S(v) for v in V] + [S(V[0])]], role="wall", px=2.5)
    bar_t = 0.09 * k
    bar = seen_bar(S(E) + out_dir * bar_t / 2, S(D) + out_dir * bar_t / 2, rows,
                   thickness=bar_t)
    lines = Sketch(sight_line(S(Cn), S(eye_pt)), sight_line(S(Bn), S(eye_pt)),
                   sight_line(S(A), S(eye_pt) - out_dir * 0.2 * k),
                   Lines(_arrowhead(S(eye_pt) - out_dir * 0.2 * k, out_dir, size=0.13 * k),
                         role="diagram"))
    eye = eye_glyph(S(eye_pt) + out_dir * 0.05 * k, facing=a_ang + np.pi, size=0.36 * k)
    probe = st.text("Eye-glance", 36, italic=True, color=st.STONE)
    half_angle = np.pi / 6 if case == 1 else 0.3 * np.pi  # half the angle at A
    top = 0.07 * k + probe.height + 0.08 * k  # the label's top above the glance, with a margin
    clear = max(0.38 * k, top / np.tan(half_angle))  # where the figure is tall enough for it
    length = max(0.85 * Rf if case == 1 else 0.8 * Rf, clear + probe.width + 0.2 * k)
    if case == 1:
        gl = glance(S(A), heading_in, length, label_at=(clear + probe.width / 2) / length)
    else:  # the glance falls to the left; its label is set level just above it, inside
        d_in = _p(np.cos(heading_in), np.sin(heading_in))
        side = _unit(Cn - A)
        n_in = _p(-side[1], side[0])
        if np.dot(n_in, np.mean(V, axis=0) - A) < 0:
            n_in = -n_in
        rise = 0.08 * k + probe.height  # its top-right corner must stay inside side AC
        clear = max(clear, (0.06 * k - rise * n_in[1]) / float(np.dot(d_in, n_in)))
        length = max(length, clear + probe.width + 0.2 * k)
        gl = glance(S(A), heading_in, length, label="")
        right = S(A) + d_in * clear
        probe.move_to(right + _p(-probe.width / 2, 0.08 * k + probe.height / 2))
        gl.add(_over(probe))
    if case == 1:
        names = letters([S(Cn), S(Bn)], ["C", "B"], center=S(np.mean(V, axis=0)))
        names.add(*letters([S(D), S(E)], ["D", "E"], center=S(A)))
    else:  # as printed: D′ above the bar, A′ between the side A′B′ and the bar, E′ below
        names = letters([S(Cn), S(Bn)], ["C\u2032", "B\u2032"], center=S(np.mean(V, axis=0)))
        names.add(letter("D\u2032", S(D) + _p(-0.05 * k, 0.32 * k)))
        names.add(letter("E\u2032", S(E) + _p(0.14 * k, -0.34 * k)))
        names.add(letter("A\u2032", S(A) + _p(0.0, -1.05 * k)))
    g = Sketch(poly, lines, gl, bar, eye, names)
    g.shift(target - g.get_center())
    g.figure, g.eye, g.lines, g.glance, g.bar, g.letters, g.rows = (poly, eye, lines, gl, bar,
                                                                    names, rows)
    g.set_z_index(st.Z.OVER)
    return g
