"""Color in Flatland (§ 8 to § 10): painting side by side, the spread, the Bill, painted
buildings, the people of the town map as dots, and the drain.

Bible § 5 and § 11.8; docs/library_requests.md #8 (`Populace`), #66 (`colors_for` past six
sides), #67 (`paint_building`, the drain over painted things), and § 2.4 (`unpaint`, `paint` with
more colors than sides, `paint_bill`, `bill(hypothetical=True)`, `spread(speak=True)`).

A painted figure keeps its family layout ([0] glow, [1] body, [2] eye, [3] pivot), but its body
becomes the faint fill plus one stroke per side, each side with its own glow in its own color;
the eye stays white and the fill stays `EDGE` at 0.05. Sides are listed clockwise from the
front vertex (the eye's vertex; an Isosceles' apex), so colors given "clockwise from his eye"
go on in that order.

Deviations from bible § 11.8 and the merged requests, with their reasons:

- `paint` repaints the figure in place instead of replacing it by a new one: the call splits
  the body into side strokes still in `EDGE` (no visible change), and the animation colors
  them clockwise. So the scene keeps its handle on the figure (and the figure keeps its place
  in a crowd); the returned animation's `figure` attribute is that figure. A figure painted
  already is retinted from the colors it shows. `paint_bill` and `unpaint` work in place too.
- What a figure reports of its colors (`_pieces`: its look when a zoom restrokes it or a look
  tween repaints it, what the sight strip sees, the colors its fragments take when it
  shatters) changes when the color animation begins (all its sides then), not when the
  animation is made (verification pass): recorded when the line is built, a paint showed in
  the strip from the line's start (s09.022), and a zoom earlier in the same line took the
  colors there early (s10.035's unpaint, s08.020b's spread). A house's recorded colors
  (`_chroma_colors`) likewise. Calls made later in the same line read what the animations
  made so far will have done (a plan kept per figure), so animations are still made in the
  order they play.
- All the tweens of one paint, unpaint, `paint_bill`, `paint_building`, or drain begin
  together (each holds until its side's turn): a motion begun with them composes with every
  side, and one begun later takes the whole figure over and stops its colors without tearing
  it apart (staggered tweens tore a figure walking while painted). When the last ends, the
  figure is repainted from its look if no other tween of the play drives it, or as soon as
  none does: a chroma tween begun during a zoom holds its sides' width while both run
  (ManimGX's rule) and the strokes end the play at the zoom's widths.
- When there are more colors than sides, sides are cut into equal strokes, in proportion to
  their length and at least one per side, the colors running in order clockwise from the
  front vertex. An Isosceles keeps his somber black base and his two long sides take the
  colors, half each: the impostor of § 10 (`IMPOSTOR`, a Dodecagon's twelve colors) wears six
  strokes down each long side, so he reads as a Dodecagon in the strip and a sliver above.
- `drain` takes optional `top` and `bottom` (the frame's y range; by default the things' own
  range), because the library does not know where the camera is: pass
  `self.view_rect()`'s y range for a front across the whole frame. The recorded colors become
  `EDGE` (`STONE` for buildings) as the drain begins; the grays are read from each side then.
- Every color change is one tween per leaf, so painting, spreading, and draining stay
  batch-computed plays (tested). ManimGX lets a tween that starts later on a leaf take it
  over: a motion of a figure that starts during its drain (or paint) stops the colors where
  they are, and the figure takes its recorded colors at once when the motion ends, so start
  such a motion with the drain, or in the next play (s10.051's `crowd.mill` on "its
  possession prohibited" moves to "henceforth").
- `Populace` is a `Group` of one `PMobject` per class (a "tribe"), not one `PMobject`: the
  animations of different classes in one line (s10.024a's three `turn_away`s, s08.017's
  `release` and `dim_except`) then drive different leaves and stay pure tweens, where on one
  leaf each would take the last one over. It is still a handful of leaves for any number of
  dots (bible § 13.2, rule 5), and a `PMobject` for everything that looks at its leaves (the
  strip skips it).
- A populace's animations read the dots as they are when they begin; what the populace knows
  of them (which are alive, hidden, dimmed, where they settle) is updated when an animation is
  made, so make them in the order they play. Their dot size follows a zoom (verification
  pass): begun with a zoom, in either order in the group, a populace animation leaves the
  dots' size to it (the two tweens compose); begun while a zoom runs, it takes the class over
  and brings the dots to the zoom's size within 1.2 s, without the jump it made before in its
  last keyframe (and it no longer kept the zoom's final size while the zoom still ran, which
  shrank the dots to a third). A zoom that begins while a populace animation runs takes the
  class over and stops it: begin the zoom first, with it, or after it. A one-step animation
  (`release`, `freeze`, `turn_away`, `hide`, `show`, `dim_except`, `seal_entrances`) is laid
  out as six keyframes along its easing. `mill` slows to rest over its last 0.6 s.
- `Populace.front` is the one updater; `release` during a front is a tween of a tracker the
  front reads. Additions the scripts' calls need: `waiting` (the streams outside the Hall's
  entrances before `fill`), `places` (where lite figures stand in for hidden dots), `count`,
  `tribe`, `set_painted`, `unfront`, and `Populace.assembly` (the Hall's ranks of s09 and s10,
  bible § 3.3).
- `paint_building` adds the painted sides as children of the house's roof and walls paths
  (hiding those paths' own strokes), so restroke, copies, and doors keep working. The strip
  sees them in their colors once `world.House.seen` reads each leaf's stroke color
  (requested of `world`); until then it sees the walls in `STONE`.
- `bill(..., hypothetical=True)` dashes the imagined halves at the figure's own edge width
  (bible § 1.4's 1.5 px would vanish under the 3 px gray edge they lie on).
"""

from __future__ import annotations

import math
import zlib
from collections.abc import Callable, Iterable, Sequence
from functools import partial
from typing import Any, Self

import manimgx as m
import numpy as np

from flatland import style as st
from flatland import figures as _figures
from flatland.figures import Figure, Isosceles, Priest, Section, Woman, _angle, _u
from flatland.style import ABBOTT, BILL, EDGE, JEWELS, STONE, Shot, Z

CHROMATISTES: tuple[str, ...] = ("vermilion", "cobalt", "emerald", "gold", "violet")
"""Chromatistes's five colors, clockwise from his eye, in § 8 and again in § 10."""

_JEWEL_ORDER = ("vermilion", "cobalt", "emerald", "gold", "violet", "crimson")
_JEWEL_CYCLE = tuple(JEWELS[k] for k in _JEWEL_ORDER)
_ISOSCELES = (ABBOTT["orange"], ABBOTT["somber_black"], ABBOTT["purple"])
_MILITIA = (ABBOTT["red"], ABBOTT["white"], ABBOTT["blue"])
_ARTILLERY = (ABBOTT["mauve"], ABBOTT["ultramarine"], ABBOTT["gamboge"], ABBOTT["burnt_umber"])
_EDGE_RGB = np.array(EDGE.to_rgb(), dtype=float)
_STONE_RGB = np.array(STONE.to_rgb(), dtype=float)


def _cycled(n: int) -> list[m.ManimColor]:
    """The six jewels cycled over n sides, orange where the cycle would put one color on two
    adjacent sides (the last side meets the first when n = 7, 13, 19, ...)."""
    out = [_JEWEL_CYCLE[i % 6] for i in range(n)]
    if n > 6 and n % 6 == 1:
        out[-1] = ABBOTT["orange"]
    return out


def _by_sides(n: int) -> list[m.ManimColor]:
    if n == 3:
        return list(_MILITIA)
    if n == 4:
        return list(_ARTILLERY)
    if n == 5:
        return [JEWELS[k] for k in CHROMATISTES]
    return _cycled(n)


IMPOSTOR: tuple[m.ManimColor, ...] = tuple(_cycled(12))
"""The 4° impostor's paint (§ 10): the twelve colors a Dodecagon wears, the six jewels twice.
Painted on an Isosceles they run in six strokes down each long side, clockwise from his
apex, and his base stays somber black (`paint`), so `paint(fg.make("specimen:4"), IMPOSTOR)`
makes `fg.character("impostor")`."""

# kinds as `figures.make` names them, and the populace's own
_ISOSCELES_KINDS = frozenset({"soldier", "workman", "degraded", "police_low", "police_good",
                              "police_cheap", "servant", "page", "specimen", "convict",
                              "isosceles"})
_SIDES_BY_KIND = {"tradesman": 3, "equilateral": 3, "square": 4, "pentagon": 5, "hexagon": 6,
                  "noble_high": 24}
_SIDELESS = frozenset({"woman", "girl", "priest", "chief_circle", "circle", "section"})
_ISO_ANGLE = {"soldier": 2.6, "workman": 4.0, "degraded": 0.65, "police_low": 3.0,
              "police_good": 55.0, "police_cheap": 2.5, "servant": 8.0, "page": 6.0,
              "convict": 3.0, "isosceles": 2.6}


def _scheme(kind: str) -> list[m.ManimColor] | None:
    """§ 8's colors for a kind (as `figures.make` names it, or "convict", "noble_high"), or
    None for a kind that is never painted (Women, Priests, plain dots, unknown kinds)."""
    name, _, arg = str(kind).partition(":")
    if name in _ISOSCELES_KINDS:
        return list(_ISOSCELES)
    if name in _SIDES_BY_KIND:
        return _by_sides(_SIDES_BY_KIND[name])
    if name in ("polygon", "irregular"):
        try:
            n = int(arg or 8)
        except ValueError:
            return None
        return _by_sides(n) if n >= 3 else None
    return None


def colors_for(figure: Figure | str) -> list[m.ManimColor]:
    """§ 8's colors for a figure's class, clockwise from the eye.

    The Isosceles a somber black base between orange and purple sides; the Equilateral
    militia red, white, and blue; the Square artillery mauve, ultramarine, gamboge, and burnt
    umber; Pentagons Chromatistes's five jewels; Hexagons all six; more sides cycle the six
    jewels (vermilion, cobalt, emerald, gold, violet, crimson), with orange where the cycle
    would put one color on two adjacent sides (a Heptagon: the six and orange; a Dodecagon:
    the six twice).

    Args:
        figure: A figure with sides, or a kind as `figures.make` names it ("polygon:12").

    Returns:
        One color per side.

    Raises:
        ValueError: For Women and Priests, who have "no sides" (§ 8); see `bill`.
    """
    if isinstance(figure, str):
        name = figure.partition(":")[0]
        if name in _SIDELESS:
            raise ValueError(f"a {name} has no sides to paint (§ 8); use bill() for the "
                             "Universal Color Bill")
        cols = _scheme(figure)
        if cols is None:
            raise ValueError(f"no colors for the kind {figure!r}")
        return cols
    if isinstance(figure, (Woman, Priest, Section)):
        raise ValueError(f"{figure.title or figure.kind} has no sides to paint (§ 8); "
                         "use bill() for the Universal Color Bill")
    if isinstance(figure, Isosceles):
        return list(_ISOSCELES)
    return _by_sides(len(figure.vertices()))


# ── restructuring a figure into side strokes ────────────────────────────────────────────


def _counts(lengths: Sequence[float], total: int) -> list[int]:
    """Stripes per side: in proportion to length, at least one each, summing to `total`."""
    k = len(lengths)
    if total <= k:
        return [1] * k
    L = float(sum(lengths))
    quota = [total * x / L for x in lengths]
    counts = [max(1, int(np.floor(q))) for q in quota]
    while sum(counts) < total:
        i = int(np.argmax([q - c for q, c in zip(quota, counts, strict=True)]))
        counts[i] += 1
    while sum(counts) > total:
        i = int(np.argmin([q - c if c > 1 else np.inf for q, c in zip(quota, counts,
                                                                     strict=True)]))
        counts[i] -= 1
    return counts


def _segment(a: np.ndarray, b: np.ndarray) -> m.VMobject:
    seg = m.VMobject()
    seg.set_points_as_corners([np.asarray(a, dtype=float), np.asarray(b, dtype=float)])
    seg.set_fill(opacity=0)
    seg.cap_style = m.CapStyleType.ROUND
    seg.joint_type = m.LineJointType.ROUND
    return seg


def _restructure(fig: Figure, leaves: list[m.VMobject], fill: m.VMobject | None,
                 colors: Sequence[m.ManimColor]) -> Figure:
    """Give a figure a painted body: `fill` (closed figures) and one stroke leaf per color,
    each with its aura copies; then repaint it from its look."""
    n_aura = fig._aura_count(fig.look.lite)
    auras: list[m.VMobject] = []
    for leaf in leaves:
        for _ in range(n_aura):
            auras.append(leaf.copy())
    body = m.VGroup(*([fill] if fill is not None else []), *leaves)
    eye, pivot = fig[2], fig[3]
    fig.remove(*list(fig.submobjects))
    fig.add(m.VGroup(*auras), body, eye, pivot)
    fig._pieces = [m.ManimColor(c) for c in colors]
    fig.__dict__.pop("_chroma_plan", None)
    fig.set_z_index(fig.z_index)
    fig._apply_look()
    return fig


def _plan(fig: Figure) -> list[m.ManimColor] | None:
    """The colors a figure will show once the chroma animations made for it so far have played
    (what the next one made starts from: animations are made in the order they play); None
    for an unpainted figure. What it shows now is `_pieces`, which each color tween records
    as it begins."""
    if fig._pieces is None:
        return None
    plan = fig.__dict__.get("_chroma_plan")
    if plan is not None and len(plan) == len(fig._pieces):
        return list(plan)
    return list(fig._pieces)


def _keep_glow(fig: Figure, glow: m.ManimColor) -> None:
    """After splitting an unpainted figure whose glow is not `EDGE` (the gold Square, the
    pearl Sphere), keep its glow's color until the paint reaches each side."""
    if np.abs(np.array(m.ManimColor(glow).to_rgb()) - _EDGE_RGB).max() < 0.02:
        return
    rgb = np.array(m.ManimColor(glow).to_rgb(), dtype=float)
    for leaf, auras in zip(fig._piece_leaves(), fig._piece_auras(), strict=True):
        for x, attrs in ((leaf, ("background_stroke_rgbas",)),
                         *((a, ("stroke_rgbas", "background_stroke_rgbas")) for a in auras)):
            for attr in attrs:
                rows = np.array(getattr(x, attr), dtype=float)
                if len(rows):
                    rows[:, :3] = rgb
                    setattr(x, attr, rows)


def _isosceles_rule(fig: Figure, n_colors: int) -> bool:
    return isinstance(fig, Isosceles) and len(fig.vertices()) == 3 and n_colors > 3


def _side_colors(fig: Figure, colors: Sequence[m.ManimColor]) -> list[m.ManimColor]:
    """The color of each stroke a figure gets for `colors`, clockwise from the front vertex."""
    cols = [m.ManimColor(c) for c in colors]
    if not cols:
        raise ValueError("no colors to paint with")
    if _isosceles_rule(fig, len(cols)):
        right = (len(cols) + 1) // 2
        return cols[:right] + [ABBOTT["somber_black"]] + cols[right:]
    n = max(len(cols), len(fig.vertices()))
    return [cols[i % len(cols)] for i in range(n)]


def _paint_sides(fig: Figure, colors: Sequence[m.ManimColor],
                 show_by_side: Sequence[m.ManimColor] | None = None) -> Figure:
    """Split a polygonal figure's outline into side strokes, clockwise from the front vertex
    (stripes when there are more colors than sides), showing their final colors, or
    `show_by_side` (one color per side, clockwise from the front vertex) for now."""
    v = fig.vertices()
    k = len(v)
    cw = [(v[(-i) % k], v[(-i - 1) % k]) for i in range(k)]  # v0→v(k-1), ..., v1→v0
    final = _side_colors(fig, colors)
    if _isosceles_rule(fig, len(colors)):
        right = (len(colors) + 1) // 2
        counts = [right, 1, len(colors) - right]  # down one long side, the base, up the other
    else:
        counts = _counts([float(np.linalg.norm(b - a)) for a, b in cw], len(final))
    leaves: list[m.VMobject] = []
    side_of: list[int] = []
    for s, ((a, b), c) in enumerate(zip(cw, counts, strict=True)):
        for j in range(c):
            leaves.append(_segment(a + (b - a) * j / c, a + (b - a) * (j + 1) / c))
            side_of.append(s)
    fill = m.Polygon(*v)
    fill.set_stroke(width=0, opacity=0)
    fill.joint_type = m.LineJointType.ROUND
    shown = final if show_by_side is None else [show_by_side[s] for s in side_of]
    return _restructure(fig, leaves, fill, shown)


def _shown_by_side(fig: Figure) -> list[m.ManimColor] | None:
    """The color each side of a figure shows now, clockwise from the front vertex: `EDGE`
    for an unpainted figure, its strokes' colors when painted one stroke per side; None when
    that cannot be told (stripes)."""
    k = len(fig.vertices())
    if fig._pieces is None:
        return [EDGE] * k
    leaves = fig._piece_leaves()
    if fig._painted_kind != "sides" or len(leaves) != k:
        return None
    return [m.ManimColor(tuple(float(x) for x in np.asarray(leaf.stroke_rgbas)[0, :3]))
            for leaf in leaves]


def _paint_woman(fig: Woman, back_color: m.ManimColor, front_color: m.ManimColor) -> Woman:
    back, front = fig.back(), fig.front()
    mid = (back + front) / 2
    halves = []
    pivot = fig[3]
    for a, b in ((back, mid), (mid, front)):
        line = m.Line(a, b)
        line.set_fill(opacity=0)
        line.cap_style = m.CapStyleType.ROUND
        line.gradient_frame = pivot
        line.set_sheen_direction(_u(fig.heading))
        halves.append(line)
    _restructure(fig, halves, None, [back_color, front_color])
    for leaf in fig[0]:  # the aura copies frame their gradients on the pivot too
        leaf.gradient_frame = pivot
    return fig._apply_look()


def _paint_circle(fig: Figure, front_color: m.ManimColor, back_color: m.ManimColor) -> Figure:
    c = fig.centroid()
    r = float(np.linalg.norm(fig.front() - c))
    h = fig.heading
    fill = m.Circle(radius=r).rotate(h, about_point=np.zeros(3)).shift(c)
    fill.set_stroke(width=0, opacity=0)
    arcs = []
    for start in (h - np.pi / 2, h + np.pi / 2):
        arc = m.Arc(radius=r, start_angle=start, angle=np.pi, arc_center=c)
        arc.set_fill(opacity=0)
        arc.cap_style = m.CapStyleType.ROUND
        arc.joint_type = m.LineJointType.ROUND
        arcs.append(arc)
    return _restructure(fig, arcs, fill, [front_color, back_color])


def _repaint(fig: Figure, colors: Sequence[m.ManimColor]) -> list[m.ManimColor]:
    """Paint a figure's sides in place (its look shows the colors at once); the colors."""
    final = _side_colors(fig, colors)
    if (fig._pieces is not None and fig._painted_kind == "sides"
            and len(fig._piece_leaves()) == len(final)):
        fig._pieces = list(final)
        fig.__dict__.pop("_chroma_plan", None)
        fig._apply_look()
        return final
    _paint_sides(fig, colors)
    fig._painted_kind = "sides"
    return final


def _no_sides(figure: Figure) -> bool:
    return isinstance(figure, (Woman, Priest, Section))


def painted(figure: Figure, colors: Sequence[m.ManimColor] | None = None) -> Figure:
    """A new figure like `figure` but painted side by side (§ 8): one stroke per side, each
    with its glow in its own color; same centroid, heading, and eye.

    Args:
        figure: The figure (not changed).
        colors: Colors clockwise from the eye; `colors_for(figure)` if None. More colors than
            sides cut the sides into strokes (an Isosceles keeps his somber base).

    Returns:
        The painted copy.
    """
    if _no_sides(figure):
        raise ValueError("Women and Priests are never painted side by side (§ 8); use bill()")
    cols = list(colors) if colors is not None else colors_for(figure)
    fig = figure.copy()
    _repaint(fig, cols)
    return fig


def _tint(leaf: m.VMobject, color: m.ManimColor) -> m.VMobject:
    """Recolor a stroke leaf and its background stroke, keeping every opacity."""
    rgb = np.array(m.ManimColor(color).to_rgb(), dtype=float)
    rows = np.array(leaf.stroke_rgbas, dtype=float)
    rows[:, :3] = rgb
    leaf.stroke_rgbas = rows
    back = np.array(leaf.background_stroke_rgbas, dtype=float)
    back[:, :3] = rgb
    leaf.background_stroke_rgbas = back
    return leaf


def _settle_rows(leaf: m.VMobject, stage: int, settle: np.ndarray) -> m.VMobject:
    """A painted stroke leaf's stroke and glow rows as its colors go out, read from the leaf
    as the tween begins: each row toward the gray of its own lightness (stage 1) or the
    settling color (stage 2), keeping every opacity; rows already at the settling color
    stay."""
    for attr in ("stroke_rgbas", "background_stroke_rgbas"):
        rows = np.array(getattr(leaf, attr), dtype=float)
        if not len(rows):
            continue
        if stage == 1:
            moving = np.abs(rows[:, :3] - settle).max(axis=1) >= 0.02
            if not moving.any():
                continue
            rows[moving, :3] = _gray_rows(rows[moving, :3])
        else:
            rows[:, :3] = settle
        setattr(leaf, attr, rows)
    return leaf


def _stagger(n: int, run_time: float) -> tuple[float, float]:
    """Each piece's seconds and the step between pieces: side by side over `run_time`."""
    each = run_time if n <= 1 else run_time * 0.4
    step = 0.0 if n <= 1 else (run_time - each) / (n - 1)
    return each, step


def _window(start: float, end: float, base: Callable[[float], float] = m.smooth
            ) -> Callable[[float], float]:
    """A rate function that holds at 0 until `start`, runs `base` until `end`, and holds at 1
    there (fractions of the whole run)."""
    span = end - start

    def rate(t: float) -> float:
        if t >= end:
            return 1.0
        if t <= start or span <= 0:
            return 0.0
        return float(base((t - start) / span))

    return rate


class _Tint(m.Transform):
    """One leaf's color tween, through keyframes read from the leaf when it begins. When it
    begins it records the color it brings (`record`) on its figure or building, so what
    the figure reports (its `_pieces`: its look when restroked, what the sight strip sees)
    changes when the color starts to change, not when the animation is made. When it ends
    it repaints its figure (`settle`) from the figure's look, unless another tween of the
    play still drives the figure: a tween begun after another (a zoom's restroke, a motion)
    takes the leaves over and holds them as they were (ManimGX's rule), so the strokes
    would otherwise keep a width the look no longer says."""

    def __init__(self, leaf: m.Mobject, keys: Sequence[Any], *,
                 record: Callable[[], None] | None = None, settle: Figure | None = None,
                 **options: Any) -> None:
        self._record, self._settle = record, settle
        super().__init__(leaf, keys=keys, **options)

    def begin(self) -> None:
        if self._record is not None:
            self._record()
        super().begin()

    def finish(self) -> None:
        super().finish()
        if self._settle is not None:
            _settle_figure(self._settle, self)


def _driven(fig: Figure, scene: m.Scene | None, tween: m.Animation | None) -> bool:
    """Whether a tween of the play other than `tween`, not yet finished, drives a leaf of
    `fig` (ManimGX's compositor records which tweens drive which leaf)."""
    comp = None if scene is None else getattr(scene, "compositor", None)
    if comp is None:
        return False
    try:
        leaves, finished = comp.leaves, comp.finished
        for leaf in fig.family_members_with_points():
            entry = leaves.get(id(leaf))
            if entry is not None and any(part.tween is not tween
                                         and id(part.tween) not in finished
                                         for part in entry.parts):
                return True
    except AttributeError:  # another ManimGX: never wait
        return False
    return False


def _settle_figure(fig: Figure, tween: m.Animation) -> None:
    """Repaint a figure from its look (and its recorded colors) when `tween` ends; if
    another tween of the play still drives it (a zoom's restroke that runs on), as soon as
    nothing does (a one-off updater, at the latest at the play's end)."""
    scene = getattr(tween, "_scene", None)
    if not _driven(fig, scene, tween):
        fig._apply_look()
        return
    if fig.__dict__.get("_chroma_settling"):
        return
    done = [False]

    def settle(mob: m.Mobject) -> None:
        if done[0] or _driven(fig, scene, None):
            return
        done[0] = True
        fig._chroma_settling = False  # type: ignore[attr-defined]
        try:
            fig.remove_updater(settle)
        except ValueError:
            pass
        fig._apply_look()

    fig._chroma_settling = True  # type: ignore[attr-defined]
    fig.add_updater(settle)


def _piece_recorder(fig: Figure, leaf: m.VMobject, i: int, color: m.ManimColor
                    ) -> Callable[[], None]:
    """Record `color` as the figure's i-th piece, if that piece is still `leaf`."""
    color = m.ManimColor(color)

    def record() -> None:
        pieces = fig._pieces
        if pieces is None or i >= len(pieces):
            return
        leaves = fig._piece_leaves()
        if i >= len(leaves) or leaves[i] is not leaf:
            return  # the figure was split again since: this stroke is not its i-th
        fig._pieces = [*pieces[:i], color, *pieces[i + 1:]]

    return record


def _tints(fig: Figure, indices: Sequence[int], keys_of: Callable[[int], Sequence[Any]],
           record_of: Callable[[int], m.ManimColor], run_time: float,
           base: Callable[[float], float]) -> m.Animation:
    """The given pieces (stroke, inner glow, and auras) through their keyframes one after
    another, side by side over `run_time`. Every tween spans the whole run (its rate holds
    until its turn), so all begin together: a motion begun with them composes with every
    side, and one begun later takes the whole figure over (its colors stop, it stays whole)."""
    leaves, auras = fig._piece_leaves(), fig._piece_auras()
    each, step = _stagger(len(indices), run_time)
    total = float(run_time)
    parts: list[m.Animation] = []
    for j, i in enumerate(indices):
        if total > 0:
            rate = _window(j * step / total, (j * step + each) / total, base)
        else:
            rate = base
        keys = keys_of(i)
        parts.append(_Tint(leaves[i], keys, record=_piece_recorder(fig, leaves[i], i,
                                                                    record_of(i)),
                           settle=fig, run_time=run_time, rate_func=rate))
        parts += [_Tint(x, keys, settle=fig, run_time=run_time, rate_func=rate)
                  for x in auras[i]]
    return m.AnimationGroup(*parts) if parts else m.Wait(run_time)


def _tint_pieces(fig: Figure, indices: Sequence[int], colors: Sequence[m.ManimColor],
                 run_time: float) -> m.Animation:
    """Tint the given pieces (stroke, inner glow, and auras) one after another."""
    color_of = dict(zip(indices, (m.ManimColor(c) for c in colors), strict=True))
    return _tints(fig, list(indices), lambda i: (None, partial(_tint, color=color_of[i])),
                  lambda i: color_of[i], run_time, m.smooth)


def paint(figure: Figure, colors: Sequence[m.ManimColor] | None = None, *,
          run_time: float = 1.2) -> m.Animation:
    """Paint a figure side by side, clockwise from the eye, in `run_time` seconds (§ 8).

    An unpainted figure is split into side strokes at once, still showing `EDGE` (nothing
    changes on screen), and the animation colors them one after another; a painted figure
    is retinted from the colors it shows. The figure is repainted in place, so the scene
    keeps its handle (`animation.figure`; `animation.colors` are its side colors). With more
    colors than sides the sides are cut into equal strokes (`IMPOSTOR`: an Isosceles keeps
    his somber black base, the colors run down his two long sides, six each for twelve).

    What the figure reports (its look when a zoom restrokes it, what the sight strip sees)
    takes the new colors when the animation begins.

    Args:
        figure: The figure (never a Woman or a Priest: see `paint_bill`).
        colors: Colors clockwise from the eye; `colors_for(figure)` if None.
        run_time: Seconds (bible § 5: 1.2).

    Returns:
        One tween per leaf, all beginning together.
    """
    if _no_sides(figure):
        raise ValueError("Women and Priests are never painted side by side (§ 8); use "
                         "paint_bill() for the Universal Color Bill")
    cols = [m.ManimColor(c) for c in (colors if colors is not None else colors_for(figure))]
    final = _side_colors(figure, cols)
    if not (figure._pieces is not None and figure._painted_kind == "sides"
            and len(figure._piece_leaves()) == len(final)):
        shown = _shown_by_side(figure)
        k = len(figure.vertices())
        glow = figure._glow_color() if figure._pieces is None else None
        _paint_sides(figure, cols, shown if shown is not None else [EDGE] * k)
        figure._painted_kind = "sides"
        if glow is not None:
            _keep_glow(figure, glow)
    figure._chroma_plan = list(final)
    out = _tint_pieces(figure, range(len(final)), final, run_time)
    out.figure = figure  # type: ignore[attr-defined]
    out.colors = list(final)  # type: ignore[attr-defined]
    return out


def unpaint(figure: Figure, *, run_time: float = 0.4) -> m.Animation:
    """A painted figure's colors go out, side by side clockwise from the eye, each through
    the gray of its own lightness to `EDGE`, as `drain` does for one figure; the eye stays
    white (§ 10: Chromatistes's colors going out before he is transfixed, s10 LR4).

    The grays are read from the sides as the animation begins, and what the figure reports
    takes `EDGE` then (a zoom earlier in the same line keeps his colors; the fragments of a
    transfix that follows are gray).

    Args:
        figure: The figure; an unpainted one is left as it is.
        run_time: Seconds for all its sides.

    Returns:
        One tween per leaf (a `Wait` for an unpainted figure).
    """
    plan = _plan(figure)
    if plan is None:
        return m.Wait(run_time)
    todo = [i for i, c in enumerate(plan) if not _near_edge(c)]
    figure._chroma_plan = [EDGE] * len(plan)
    if not todo:
        out: m.Animation = m.Wait(run_time)
    else:
        keys = (None, partial(_settle_rows, stage=1, settle=_EDGE_RGB),
                partial(_settle_rows, stage=2, settle=_EDGE_RGB))
        out = _tints(figure, todo, lambda i: keys, lambda i: EDGE, run_time, m.linear)
    out.figure = figure  # type: ignore[attr-defined]
    return out


def _speak(fig: Figure, color: m.ManimColor) -> m.Animation:
    """The figure's speech rings in a color (`Figure.speak(color=)`, s08 LR7), or plain."""
    try:
        return fig.speak(color=color)  # type: ignore[call-arg]
    except TypeError:  # a `Figure.speak` without colors
        return fig.speak()


def spread(figures: Sequence[Figure], origin: np.ndarray, *, speed: float = 6.0,
           speak: bool = False) -> m.Animation:
    """Color spreading "like wildfire" (§ 8): a front grows from `origin` at `speed` u/s and
    paints each figure as it reaches it. Women and Priests are left gray.

    Args:
        figures: The figures (a crowd's members, say).
        origin: Where the front starts.
        speed: Units per second (6 in a street; slower on the town map).
        speak: Each figure sends its speech rings, in its first color, as it is painted
            ("from mouth to mouth", s08.020b).

    Returns:
        The spread.
    """
    o = np.asarray(origin, dtype=float)
    o = np.array([o[0], o[1], 0.0])
    parts: list[m.Animation] = []
    for f in figures:
        if _no_sides(f):
            continue
        delay = float(np.linalg.norm((f.centroid() - o)[:2])) / speed
        anim = paint(f)
        if speak:
            anim = m.AnimationGroup(anim, _speak(f, anim.colors[0]))  # type: ignore[attr-defined]
        parts.append(anim if delay <= 0 else m.Succession(m.Wait(delay), anim))
    return m.AnimationGroup(*parts) if parts else m.Wait(0.1)


# ── the Universal Color Bill (§ 9) ──────────────────────────────────────────────────────


def _dash_points(curve: Callable[[float], np.ndarray], length: float, shot: Shot,
                 on: float = 6.0, off: float = 6.0) -> np.ndarray:
    """Cubic control points of dashes along a curve of `length` (u in 0..1 to a point): one
    straight subpath per dash, `on` pixels drawn and `off` blank, centered in each period."""
    period = shot.u(on + off)
    n = max(1, int(round(length / period)))
    dash = length / n * on / (on + off)
    thirds = np.array([0.0, 1 / 3, 2 / 3, 1.0])[:, None]
    out = []
    for j in range(n):
        s0 = (j + 0.5) * length / n - dash / 2
        a, b = curve(s0 / length), curve((s0 + dash) / length)
        out.append(a + thirds * (b - a))
    return np.concatenate(out)


class BillHalves(m.VGroup):
    """The Bill imagined over a gray Woman or Priest (§ 9, s09 LR3): her front half (his front
    semicircle, centered on his eye and mouth) dashed in red, the hinder in green, at 0.6
    opacity, no glow, unseen by the strip. What is imagined, not worn; `m.Create` draws it.

    Attributes:
        front_half: The red half, one path of dashes.
        back_half: The green half.
    """

    _unseen = True

    def __init__(self, figure: Figure, *, opacity: float = 0.6, shot: Shot | None = None
                 ) -> None:
        super().__init__()
        s = st.shot() if shot is None else shot
        self._edge_key = getattr(figure, "_edge_key", "edge")
        if isinstance(figure, Woman):
            back, front = figure.back(), figure.front()
            mid = (back + front) / 2
            half = float(np.linalg.norm(front - back)) / 2
            pf = _dash_points(lambda u: mid + (front - mid) * u, half, s)
            pb = _dash_points(lambda u: back + (mid - back) * u, half, s)
        elif isinstance(figure, Priest):
            c = figure.centroid()
            r = float(np.linalg.norm(figure.front() - c))
            h = figure.heading

            def arc(a0: float) -> Callable[[float], np.ndarray]:
                return lambda u: c + r * _u(a0 + np.pi * u)

            pf = _dash_points(arc(h - np.pi / 2), np.pi * r, s)
            pb = _dash_points(arc(h + np.pi / 2), np.pi * r, s)
        else:
            raise ValueError("the Bill paints Women and Priests (§ 9)")
        paths = []
        for pts, color in ((pf, BILL["red"]), (pb, BILL["green"])):
            path = m.VMobject()
            path.set_points(pts)
            path.set_fill(opacity=0)
            path.set_stroke(color, width=0, opacity=opacity)
            path.set_stroke(width=0, opacity=0, background=True)
            path.cap_style = m.CapStyleType.BUTT
            path._unseen = True
            paths.append(path)
        self.front_half, self.back_half = paths
        self.add(*paths)
        self.restroke(s)
        self.set_z_index(int(getattr(figure, "z_index", Z.FIGURE)) + 1)

    def restroke(self, shot: Shot | None = None) -> Self:
        """Set the dashes' width to the figure's edge width for a shot (bible § 1.2)."""
        s = st.shot() if shot is None else shot
        w = s.sw(float(getattr(s.level, self._edge_key, s.level.edge)))
        for path in (self.front_half, self.back_half):
            path.set_stroke(width=w)
        return self


def bill(figure: Figure, *, hypothetical: bool = False) -> Figure | BillHalves:
    """The Universal Color Bill (§ 9): a Woman red on her front half and green behind, a
    Priest red on the semicircle centered on his eye and green on the other.

    Args:
        figure: A Woman or a Priest (not changed).
        hypothetical: Return instead the two halves as dashed lines in the Bill's colors at 0.6
            opacity, laid over the gray figure where it stands (no glow, unseen by the strip):
            the Bill imagined (`BillHalves`, s09.010b, s09.029, s09.033).

    Returns:
        The painted copy, or the imagined halves.
    """
    if not isinstance(figure, (Woman, Priest)):
        raise ValueError("the Bill paints Women and Priests (§ 9)")
    if hypothetical:
        return BillHalves(figure)
    fig = figure.copy()
    if isinstance(fig, Woman):
        _paint_woman(fig, BILL["green"], BILL["red"])
    else:
        if getattr(fig, "_faceted", False):
            fig._facet(False)
        _paint_circle(fig, BILL["red"], BILL["green"])
    fig._painted_kind = "bill"
    return fig


def paint_bill(figure: Figure, *, half: str | None = None, run_time: float = 1.0
               ) -> m.Animation:
    """Paint a Woman or a Priest in place as the Bill would (§ 9): the front half (the
    semicircle centered on his eye and mouth) red with `half="front"`, the hinder green with
    `half="back"`, both, front first, with None (s09 LR3).

    The figure is split into its two halves at once, still gray (nothing changes on
    screen), the first time; the animation colors the halves asked for. What the figure
    reports (what the sight strip sees) takes their colors when the animation begins.

    Args:
        figure: A Woman or a Priest.
        half: "front", "back", or None for both.
        run_time: Seconds.

    Returns:
        One tween per leaf (`animation.figure` is the figure).
    """
    if half not in (None, "front", "back"):
        raise ValueError(f"half is 'front', 'back' or None, not {half!r}")
    if not isinstance(figure, (Woman, Priest)):
        raise ValueError("the Bill paints Women and Priests (§ 9)")
    woman = isinstance(figure, Woman)
    if figure._painted_kind != "bill" or figure._pieces is None:
        if woman:
            _paint_woman(figure, EDGE, EDGE)
        else:
            if getattr(figure, "_faceted", False):
                figure._facet(False)
            _paint_circle(figure, EDGE, EDGE)
        figure._painted_kind = "bill"
    front_i, back_i = (1, 0) if woman else (0, 1)
    todo = []
    if half in (None, "front"):
        todo.append((front_i, BILL["red"]))
    if half in (None, "back"):
        todo.append((back_i, BILL["green"]))
    plan = _plan(figure) or [EDGE, EDGE]
    for i, color in todo:
        plan[i] = color
    figure._chroma_plan = plan
    out = _tint_pieces(figure, [i for i, _ in todo], [c for _, c in todo], run_time)
    out.figure = figure  # type: ignore[attr-defined]
    return out


# ── painted buildings (§ 8, § 10) ───────────────────────────────────────────────────────


def _building_sides(house: m.Mobject) -> list[m.VMobject]:
    """A house's painted side strokes, made the first time: one leaf per side of its
    pentagon, clockwise from the North vertex, each holding that side's pieces of roof or wall
    (door gaps kept), added as children of the roof and walls paths, whose own strokes hide."""
    sides = getattr(house, "_chroma_sides", None)
    if sides is not None:
        return sides
    if not callable(getattr(house, "vertices", None)) or len(house.submobjects) < 2:
        raise TypeError("paint_building paints a world.House (or SquareHouse): a pentagon "
                        "with vertices() and its roof and walls as family [0] and [1]")
    v = np.asarray(house.vertices(), dtype=float)
    k = len(v)
    cw = [(v[(-i) % k], v[(-i - 1) % k]) for i in range(k)]  # N→E, E→SE, SE→SW, SW→W, W→N
    groups: dict[int, list[tuple[np.ndarray, np.ndarray]]] = {i: [] for i in range(k)}
    owners: dict[int, m.VMobject] = {}
    parts = [house[0], house[1]]
    for part in parts:
        pts = np.asarray(part.points, dtype=float)
        n4 = len(pts) // 4 * 4
        for seg in pts[:n4].reshape(-1, 4, 3):
            a, b = seg[0], seg[3]
            mid = (a + b) / 2
            best, best_d = -1, np.inf
            for i, (p, q) in enumerate(cw):
                d = q - p
                t = float(np.dot(mid - p, d) / np.dot(d, d))
                if not -1e-6 <= t <= 1 + 1e-6:
                    continue
                dist = float(np.linalg.norm(mid - (p + t * d)))
                if dist < best_d:
                    best, best_d = i, dist
            if best < 0 or best_d > 1e-3 * max(1.0, float(np.linalg.norm(cw[0][1] - cw[0][0]))):
                continue  # not on the outline (a jamb drawn in the walls path)
            groups[best].append((a, b))
            owners.setdefault(best, part)
    thirds = np.array([0.0, 1 / 3, 2 / 3, 1.0])[:, None]
    leaves: list[m.VMobject] = []
    for i in range(k):
        segs = groups[i]
        if not segs:
            continue
        owner = owners[i]
        leaf = m.VMobject()
        leaf.set_points(np.concatenate([a + thirds * (b - a) for a, b in segs]))
        rows = np.asarray(owner.stroke_rgbas, dtype=float)
        leaf.set_fill(opacity=0)
        leaf.set_stroke(m.ManimColor(tuple(float(x) for x in rows[0, :3])),
                        width=float(owner.stroke_width), opacity=float(rows[0, 3]))
        leaf.set_stroke(width=0, opacity=0, background=True)
        leaf.cap_style = m.CapStyleType.ROUND
        leaf.joint_type = m.LineJointType.MITER
        leaf.set_z_index(owner.z_index)
        owner.add(leaf)
        leaves.append(leaf)
    for part in parts:
        part.set_stroke(opacity=0.0, family=False)
    house._chroma_sides = leaves  # type: ignore[attr-defined]
    house._chroma_colors = [STONE] * len(leaves)  # type: ignore[attr-defined]
    return leaves


def paint_building(house: m.Mobject, colors: Sequence[m.ManimColor] | None = None, *,
                   run_time: float = 1.2) -> m.Animation:
    """Paint a house's sides, one color each, clockwise from its North vertex (§ 8:
    Chromatistes "began by decorating his house"; s08 LR5).

    Each side becomes its own stroke at the house's wall (or roof) width, without glow
    (houses are inanimate), its door gaps kept; the sides take their colors one after
    another in `run_time`. `drain` settles them on `STONE`.

    Args:
        house: A `world.House` (or `SquareHouse`).
        colors: Colors for N→E, E→SE, SE→SW, SW→W, W→N; Chromatistes's five if None; fewer
            are cycled.
        run_time: Seconds (bible § 5: 1.2).

    Returns:
        One tween per side, all beginning together (`animation.building` is the house).
    """
    cols = [m.ManimColor(c) for c in (colors if colors is not None
                                      else [JEWELS[k] for k in CHROMATISTES])]
    sides = _building_sides(house)
    if len(cols) > len(sides):
        raise ValueError(f"{len(cols)} colors for {len(sides)} sides")
    final = [cols[i % len(cols)] for i in range(len(sides))]
    house._chroma_plan = list(final)  # type: ignore[attr-defined]
    each, step = _stagger(len(sides), run_time)
    total = float(run_time)
    parts: list[m.Animation] = []
    for j, (leaf, c) in enumerate(zip(sides, final, strict=True)):
        rate = _window(j * step / total, (j * step + each) / total) if total > 0 else m.smooth
        parts.append(_Tint(leaf, (None, partial(_tint, color=c)),
                           record=_side_recorder(house, j, c), run_time=run_time,
                           rate_func=rate))
    out = m.AnimationGroup(*parts) if parts else m.Wait(run_time)
    out.building = house  # type: ignore[attr-defined]
    return out


def _side_recorder(house: m.Mobject, i: int, color: m.ManimColor) -> Callable[[], None]:
    """Record `color` as a painted house's i-th side (what `drain` starts from)."""
    color = m.ManimColor(color)

    def record() -> None:
        cols = list(house._chroma_colors)  # type: ignore[attr-defined]
        if i < len(cols):
            cols[i] = color
            house._chroma_colors = cols  # type: ignore[attr-defined]

    return record


def _building_plan(house: m.Mobject) -> list[m.ManimColor]:
    """A painted house's side colors once the chroma animations made for it have played."""
    shown = list(house._chroma_colors)  # type: ignore[attr-defined]
    plan = house.__dict__.get("_chroma_plan")
    return list(plan) if plan is not None and len(plan) == len(shown) else shown


# ── color science for the drain ─────────────────────────────────────────────────────────


def _srgb_to_linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _linear_to_srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


_LMS = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                 [0.2119034982, 0.6806995451, 0.1073969566],
                 [0.0883024619, 0.2817188376, 0.6299787005]])
_LAB = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                 [1.9779984951, -2.4285922050, 0.4505937099],
                 [0.0259040371, 0.7827717662, -0.8086757660]])


def _oklab(rgb: np.ndarray) -> np.ndarray:
    """OKLab (L, a, b) of sRGB rows (..., 3) from 0 to 1."""
    lin = _srgb_to_linear(np.asarray(rgb, dtype=float))
    return np.cbrt(lin @ _LMS.T) @ _LAB.T


def oklab_lightness(color: m.ManimColor) -> float:
    """A color's OKLab lightness L, from 0 to 1."""
    return float(_oklab(np.array(m.ManimColor(color).to_rgb(), dtype=float))[0])


def _gray_rows(rgb: np.ndarray) -> np.ndarray:
    """The gray of the same OKLab lightness for each row (a, b = 0: linear r = g = b = L³)."""
    L = _oklab(rgb)[..., 0]
    v = _linear_to_srgb(L ** 3)
    return np.repeat(v[..., None], 3, axis=-1)


def gray_like(color: m.ManimColor) -> m.ManimColor:
    """The gray of the same OKLab lightness (a, b = 0: linear r = g = b = L³)."""
    v = float(_gray_rows(np.array(m.ManimColor(color).to_rgb(), dtype=float))[0])
    return m.ManimColor((v, v, v))


def _chroma(rgb: np.ndarray) -> np.ndarray:
    """OKLab chroma (√(a² + b²)) of sRGB rows: about 0.01 to 0.03 for `EDGE`, `STONE`, and the
    grays, over 0.1 for the jewels."""
    lab = _oklab(rgb)
    return np.hypot(lab[..., 1], lab[..., 2])


def _near_edge(color: m.ManimColor) -> bool:
    return bool(np.abs(np.array(m.ManimColor(color).to_rgb()) - _EDGE_RGB).max() < 0.02)


_CHROMATIC = 0.04


# ── the drain (§ 10) ────────────────────────────────────────────────────────────────────


def _drain_rows(leaf: m.VMobject, stage: int, settle: np.ndarray) -> m.VMobject:
    """A plain path's chromatic stroke, glow, and fill rows toward their gray (stage 1) or the
    settling color (stage 2), keeping their opacities; achromatic rows stay."""
    for attr in ("stroke_rgbas", "background_stroke_rgbas", "fill_rgbas"):
        rows = np.array(getattr(leaf, attr), dtype=float)
        if not len(rows):
            continue
        hot = _chroma(rows[:, :3]) > _CHROMATIC
        if not hot.any():
            continue
        rows[hot, :3] = _gray_rows(rows[hot, :3]) if stage == 1 else settle
        setattr(leaf, attr, rows)
    return leaf


def _hot(leaf: m.Mobject) -> bool:
    for attr in ("stroke_rgbas", "fill_rgbas"):
        try:
            rows = np.asarray(getattr(leaf, attr), dtype=float)
        except Exception:  # noqa: BLE001 (not a path)
            return False
        if len(rows) and bool((_chroma(rows[:, :3]) > _CHROMATIC).any()):
            return True
    return False


def _collect(thing: object, figs: list, pops: list, blds: list, plain: list,
             seen: set[int]) -> None:
    """Sort the things given to `drain` into figures, populaces, painted buildings, and plain
    colored paths (props, pigments), recursing through groups."""
    if thing is None or id(thing) in seen:
        return
    seen.add(id(thing))
    if isinstance(thing, Figure):
        figs.append(thing)
        return
    if isinstance(thing, Populace):
        pops.append(thing)
        return
    if getattr(thing, "_chroma_sides", None) is not None:
        blds.append(thing)
        return
    if isinstance(thing, m.Mobject):
        if isinstance(thing, m.VMobject) and thing.has_points() and _hot(thing):
            plain.append(thing)
        for sub in thing.submobjects:
            _collect(sub, figs, pops, blds, plain, seen)
    elif isinstance(thing, Iterable) and not isinstance(thing, (str, bytes)):
        for sub in thing:
            _collect(sub, figs, pops, blds, plain, seen)


def drain(things: Iterable[object] | object, *, run_time: float = 5.0,
          top: float | None = None, bottom: float | None = None, each: float = 1.2
          ) -> m.Animation:
    """The drain (§ 10): color runs out toward the South, a front sweeping from `top` to
    `bottom` in `run_time` seconds; as it passes each painted thing, its color goes through
    the gray of its own lightness (OKLab) and settles: figures' sides and populaces' dots on
    `EDGE`, painted buildings and props (inanimate) on `STONE` (s10 LR5).

    The grays are read from the sides as the drain begins (so a figure painted earlier in
    the same line drains from the colors it then shows). Every tween spans the whole run,
    so all begin with the drain: a motion begun with it composes with it, and one begun
    later takes the figures over and stops their colors (s10.051's `crowd.mill`). What a
    figure or house reports turns `EDGE` (`STONE`) as the drain begins.

    Args:
        things: Figures, crowds, populaces, painted houses, props, or groups of them; unpainted
            ones are left as they are.
        run_time: Seconds for the whole sweep (bible § 5: 5); 0 drains at once.
        top: The y where the front starts (the frame's top); default the things' top.
        bottom: The y where it ends; default the things' bottom.
        each: Seconds one side (one dot) takes from its color to its gray.

    Returns:
        One tween per leaf.
    """
    figs: list[Figure] = []
    pops: list[Populace] = []
    blds: list[m.Mobject] = []
    plain: list[m.VMobject] = []
    _collect(things if not isinstance(things, m.Mobject) else [things], figs, pops, blds,
             plain, set())
    to_edge = (None, partial(_settle_rows, stage=1, settle=_EDGE_RGB),
               partial(_settle_rows, stage=2, settle=_EDGE_RGB))
    to_stone = (None, partial(_settle_rows, stage=1, settle=_STONE_RGB),
                partial(_settle_rows, stage=2, settle=_STONE_RGB))
    plain_keys = (None, partial(_drain_rows, stage=1, settle=_STONE_RGB),
                  partial(_drain_rows, stage=2, settle=_STONE_RGB))
    items: list[tuple[float, list[m.VMobject], Sequence[Any], Callable[[], None] | None,
                      Figure | None]] = []
    for f in figs:
        plan = _plan(f)
        if plan is None:
            continue
        for i, (leaf, auras, color) in enumerate(zip(f._piece_leaves(), f._piece_auras(), plan,
                                                     strict=True)):
            if _near_edge(color):
                continue
            items.append((float(leaf.points[:, 1].mean()), [leaf, *auras], to_edge,
                          _piece_recorder(f, leaf, i, EDGE), f))
        f._chroma_plan = [EDGE] * len(plan)
    for house in blds:
        for i, (leaf, color) in enumerate(zip(house._chroma_sides, _building_plan(house),
                                              strict=True)):
            if np.abs(np.array(m.ManimColor(color).to_rgb()) - _STONE_RGB).max() < 0.02:
                continue
            items.append((float(leaf.points[:, 1].mean()), [leaf], to_stone,
                          _side_recorder(house, i, STONE), None))
        house._chroma_plan = [STONE] * len(house._chroma_sides)
    for leaf in plain:
        items.append((float(leaf.points[:, 1].mean()), [leaf], plain_keys, None, None))
    ys = [y for y, *_ in items]
    for pop in pops:
        for t in pop._tribes.values():
            if len(t.points):
                ys += [float(t.points[:, 1].max()), float(t.points[:, 1].min())]
    if not ys:
        return m.Wait(run_time)
    run_time = max(0.0, float(run_time))
    y_top = max(ys) if top is None else float(top)
    y_bot = min(ys) if bottom is None else float(bottom)
    each = max(0.0, min(float(each), run_time))
    sweep = run_time - each
    parts: list[m.Animation] = []
    for y, leaves, keys, record, fig in items:
        frac = 0.0 if y_top == y_bot else float(np.clip((y_top - y) / (y_top - y_bot), 0, 1))
        if run_time > 0:
            start = frac * sweep / run_time
            rate = _window(start, start + each / run_time, m.linear)
        else:
            rate = m.linear
        for j, leaf in enumerate(leaves):
            parts.append(_Tint(leaf, keys, record=record if j == 0 else None,
                               settle=fig, run_time=run_time,
                               rate_func=rate))
    for pop in pops:
        parts += pop._drain_parts(y_top, y_bot, run_time, each)
    return m.AnimationGroup(*parts) if parts else m.Wait(run_time)


def stripe_heading(figure: Figure) -> float:
    """The heading of a painted figure (its eye vertex direction), for diagrams."""
    return _angle(figure.front() - figure.centroid())


# ── the people of the town map as dots (§ 8, § 10; s08 LR4, s10 LR2) ────────────────────

POPULACE_MIX: dict[str, float] = {**getattr(_figures, "DEFAULT_MIX", {
    "woman": 0.40, "soldier": 0.15, "workman": 0.15, "tradesman": 0.12, "square": 0.07,
    "pentagon": 0.05, "hexagon": 0.04, "priest": 0.02}), "noble_high": 0.005}
"""A populace's default classes: a street's mix (bible § 11.3), with the highest Nobility,
polygons of twenty sides and more (`"noble_high"`), at 0.005."""

ASSEMBLY_ZONES: tuple[tuple[str, float, float], ...] = (
    ("priest", 18.0, 23.0), ("woman", 23.5, 25.5), ("pentagon", 26.0, 30.0),
    ("square", 30.0, 35.0), ("tradesman", 35.0, 40.0), ("workman", 40.0, 44.0),
    ("soldier", 44.0, 56.0))
"""The General Assembly's ranks by class (bible § 3.3, split as s10 builds them): kind, inner
and outer radius from the Hall's center. The guard of Convicts stands in the four entrances,
R 56 to 62."""

_FADE = 0.3  # seconds a dot takes to go out


def _smoothstep(x: np.ndarray | float) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _taus(run_time: float, rate: float = 10.0) -> np.ndarray:
    """The keyframes' times after the start, as fractions of `run_time` (about `rate` a
    second, at least two)."""
    k = max(2, int(math.ceil(run_time * rate)))
    return np.arange(1, k + 1) / k


def _point3(q: Any) -> np.ndarray:
    a = np.asarray(q, dtype=float).reshape(-1)
    return np.array([a[0], a[1], a[2] if len(a) > 2 else 0.0])


def _as_points(points: Any) -> np.ndarray:
    pts = np.asarray(points, dtype=float)
    if pts.ndim == 1:
        pts = pts.reshape(1, -1)
    if pts.shape[1] == 2:
        pts = np.column_stack([pts, np.zeros(len(pts))])
    return pts[:, :3].copy()


def _box_of(item: Any) -> tuple[float, float, float, float] | None:
    if isinstance(item, m.Mobject):
        box = item.boundary_box()
        if box is None:
            return None
        return float(box[0][0]), float(box[0][1]), float(box[1][0]), float(box[1][1])
    a = np.asarray(item, dtype=float).reshape(-1)
    return float(a[0]), float(a[1]), float(a[2]), float(a[3])


def _street_points(rect: Sequence[float], n: int, *, seed: int, avoid: Sequence[Any] = (),
                   margin: float = 2.0, spacing: float = 0.6) -> np.ndarray:
    """Up to `n` points in the streets of `world.TOWN` inside `rect`: the north-south streets
    (5 u wide at x = 18k + 9), the east-west cross streets (at y = 80j), and the Market Place's
    open ground, clear of the special places' buildings and of `avoid`'s boxes by `margin`, at
    least `spacing` apart."""
    from flatland import world

    town = world.Town
    x0, y0, x1, y1 = (float(v) for v in rect)
    cx0, cy0, cx1, cy1 = town.CITY
    x0, y0, x1, y1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    if x1 <= x0 or y1 <= y0 or n <= 0:
        return np.zeros((0, 3))
    half = town.STREET / 2 - 0.3
    places = [(p.center[:2].astype(float), float(p.size) + (0.0 if p.shape in (
        "house", "square_house") else 1.0)) for p in town.PLACES.values()
        if p.shape and p.shape not in ("ranks", "hills", "remote")]
    market = town.PLACES.get("market")
    boxes = [b for b in (_box_of(a) for a in avoid) if b is not None]
    rng = np.random.default_rng(seed)
    accepted: list[tuple[float, float]] = []
    grid: dict[tuple[int, int], list[tuple[float, float]]] = {}
    for _ in range(80):
        if len(accepted) >= n:
            break
        before = len(accepted)
        k = max(4 * n, 2000)
        x = rng.uniform(x0, x1, k)
        y = rng.uniform(y0, y1, k)
        sx = town.COLUMN * np.round((x - town.COLUMN / 2) / town.COLUMN) + town.COLUMN / 2
        cross = town.LOT * town.CROSS
        ok = (np.abs(x - sx) <= half) | (np.abs(y - cross * np.round(y / cross)) <= half)
        if market is not None:
            mx, my = market.center[:2]
            ok |= (np.abs(x - mx) <= market.size / 2 - 0.5) & (np.abs(y - my) <= market.size / 3
                                                              - 0.5)
        for c, r in places:
            ok &= np.hypot(x - c[0], y - c[1]) > r
        for bx0, by0, bx1, by1 in boxes:
            ok &= ~((x > bx0 - margin) & (x < bx1 + margin) & (y > by0 - margin)
                    & (y < by1 + margin))
        for xi, yi in zip(x[ok].tolist(), y[ok].tolist(), strict=True):
            gx, gy = int(math.floor(xi / spacing)), int(math.floor(yi / spacing))
            near = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for qx, qy in grid.get((gx + dx, gy + dy), ()):
                        if (qx - xi) ** 2 + (qy - yi) ** 2 < spacing * spacing:
                            near = True
                            break
                    if near:
                        break
                if near:
                    break
            if near:
                continue
            grid.setdefault((gx, gy), []).append((xi, yi))
            accepted.append((xi, yi))
            if len(accepted) >= n:
                break
        if len(accepted) == before:  # the streets here hold no more
            break
    out = np.zeros((len(accepted), 3))
    if accepted:
        out[:, :2] = np.array(accepted)
    return out


def _vogel(center: np.ndarray, count: int, spacing: float) -> np.ndarray:
    """`count` points packed evenly in a disk about `center`, `spacing` apart (Vogel's
    sunflower)."""
    j = np.arange(count)
    r = spacing * 0.56 * np.sqrt(j + 0.5)
    a = j * np.pi * (3 - np.sqrt(5))
    out = np.zeros((count, 3))
    out[:, 0] = center[0] + r * np.cos(a)
    out[:, 1] = center[1] + r * np.sin(a)
    return out


def _legs(start: np.ndarray, end: np.ndarray, s: np.ndarray, *, via: np.ndarray | None = None
          ) -> np.ndarray:
    """Points `s` (0 to 1) of the way along two straight legs from `start` to `end`: through
    `via`, or north-south first and then east-west ("straight legs joined by turns")."""
    corner = np.column_stack([start[:, 0], end[:, 1], np.zeros(len(start))]) if via is None \
        else via
    l1 = np.linalg.norm(corner - start, axis=1)
    l2 = np.linalg.norm(end - corner, axis=1)
    total = np.maximum(l1 + l2, 1e-9)
    d = s * total
    f1 = np.clip(d / np.maximum(l1, 1e-9), 0.0, 1.0)[:, None]
    f2 = np.clip((d - l1) / np.maximum(l2, 1e-9), 0.0, 1.0)[:, None]
    first = start + (corner - start) * f1
    second = corner + (end - corner) * f2
    return np.where((d <= l1)[:, None], first, second)


def _paint_rgb(kind: str, k: int, rng: np.random.Generator) -> np.ndarray:
    """Each dot's painted color: one of its class's sides' colors, chosen in proportion to the
    side's length (an Isosceles shows orange or purple; his base is a sliver)."""
    scheme = _scheme(kind)
    if scheme is None:
        return np.tile(_EDGE_RGB, (k, 1))
    rows = np.array([c.to_rgb() for c in scheme], dtype=float)
    name, _, arg = kind.partition(":")
    if name in _ISOSCELES_KINDS:
        angle = float(arg) if arg else _ISO_ANGLE.get(name, 2.6)
        w = np.array([1.0, 2 * math.sin(math.radians(angle) / 2), 1.0])
    else:
        w = np.ones(len(rows))
    return rows[rng.choice(len(rows), size=k, p=w / w.sum())]


def _stable(*parts: Any) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode()) & 0x7FFFFFFF


class _Tribe(m.PMobject):
    """One class of a populace: a point cloud of its dots, with what the populace knows of
    them. The arrays are rebound, never changed in place, so the copies ManimGX makes for its
    keyframes share them.

    Attributes:
        kind: The class ("soldier", "woman", "noble_high", "convict", "dot", ...).
        home: (k, 3) where each dot settles (`freeze`).
        paint_rgb: (k, 3) each dot's painted color (gray where the class is never painted).
        paints: Whether the class is painted at all (Women and Priests never are).
        base: (k,) each dot's opacity as built.
        dimming: (k,) its dimming (`dim_except`, `turn_away`); not `dim`, which ManimGX
            keeps for the points' dimension.
        alive: (k,) whether it is still there (`break_up`, `decimate`, `sweep_out`).
        hidden: (k,) whether `hide` took it out.
        gain: The dots' size against the populace's `px` (`seal_entrances` thickens).
    """

    shared = m.PMobject.shared | frozenset({"kind", "home", "paint_rgb", "paints", "base",
                                            "dimming", "alive", "hidden", "box", "px", "gain"})

    def target_alpha(self) -> np.ndarray:
        """Each dot's opacity as the populace knows it: built × dimmed × alive × shown."""
        return self.base * self.dimming * self.alive * ~self.hidden

    def size(self) -> float:
        """The stroke width that draws the dots `px` × `gain` pixels across at the latest
        restroke's width."""
        return Shot(self.box["width"]).sw(self.px * self.gain)


def _set_fill(mob: m.PMobject, rgba: np.ndarray) -> None:
    mob.paint = mob.paint.but(fill=np.asarray(rgba, dtype=float))


_RAMP = 1.2  # s: a populace animation begun during a zoom brings its dots to the zoom's size


def _same(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def _dot_width(tribe: _Tribe, mob: _Tribe, tau: float, run_time: float, blend: float,
               sized: bool) -> float | None:
    """The dots' stroke width at a keyframe `tau` of the way through a populace animation
    (`blend` of the way from its start to its end state), or None to leave it alone (the
    keyframe keeps the width as the animation began).

    A zoom restrokes the populace with a tween (or, while a front's updater runs, each
    frame): its target is `box["width"]` from the moment the zoom is made. Begun with the
    zoom, a populace animation leaves the width to it (ManimGX composes the two tweens);
    begun while a zoom runs, it takes the class over from the zoom and brings the dots to
    the zoom's size within `_RAMP` seconds; with a front's updater, the keyframes are read
    again every frame and follow the restroke's width."""
    cur = float(mob.paint.stroke_width)
    target = mob.size()
    if sized:  # the class grows to its new gain (seal_entrances)
        return cur + (target - cur) * blend
    if _same(cur, target):
        return None
    if tribe.updaters:
        return target
    start = Shot(float(mob.box.get("from", mob.box["width"]))).sw(mob.px * mob.gain)
    if _same(cur, start):  # the zoom has not moved these dots yet: it drives their size
        return None
    if run_time <= 0:
        return target
    x = min(1.0, tau * run_time / min(run_time, _RAMP))
    return cur + (target - cur) * float(_smoothstep(x))


_STEPS = 6  # keyframes of a one-step populace animation (its easing, and a zoom's size)


def _keyframes(tribe: _Tribe, frames: Sequence[Callable], run_time: float,
               rate_func: Callable[[float], float] = m.linear, *, sized: bool = False
               ) -> m.Animation:
    """One tween of a class's dots through keyframes, evenly spaced in time: each frame a
    function (points, rgba) → (points, rgba, size factor) of the dots as the animation begins
    (None keeps a part). One frame with an easing is laid out as `_STEPS` keyframes along
    the easing. Their stroke width follows a zoom (`_dot_width`); `sized` brings it to the
    class's size for its gain."""
    keys: list[Any] = [None]
    if len(frames) == 1 and rate_func is not m.linear:
        n = _STEPS
        plan = [(frames[0], (j + 1) / n, float(rate_func((j + 1) / n))) for j in range(n)]
        rate: Callable[[float], float] = m.linear
    else:
        n = len(frames)
        plan = [(fn, (j + 1) / n, None) for j, fn in enumerate(frames)]
        rate = rate_func
    for fn, tau, blend in plan:
        def key(mob: _Tribe, fn: Callable = fn, tau: float = tau, blend: float | None = blend
                ) -> _Tribe:
            pos0 = np.array(mob.points, dtype=float)
            rgba0 = np.array(mob.paint.fill, dtype=float)
            pos, rgba, size = fn(pos0, rgba0)
            if blend is not None:  # a point of the eased way from the start to the end
                if pos is not None:
                    pos = pos0 + (np.asarray(pos, dtype=float) - pos0) * blend
                if rgba is not None:
                    rgba = rgba0 + (np.asarray(rgba, dtype=float) - rgba0) * blend
            if pos is not None:
                mob.points = pos
            changes: dict[str, Any] = {}
            if rgba is not None:
                changes["fill"] = rgba
            width = _dot_width(tribe, mob, tau, run_time, tau if blend is None else blend,
                               sized)
            if size is not None:
                base = float(mob.paint.stroke_width) if width is None else width
                width = base * float(size)
            if width is not None:
                changes["stroke_width"] = width
            if changes:
                mob.paint = mob.paint.but(**changes)
            return mob

        keys.append(key)
    return m.Transform(tribe, keys=keys, run_time=run_time, rate_func=rate)


def _group(parts: list[m.Animation], run_time: float) -> m.Animation:
    return m.AnimationGroup(*parts) if parts else m.Wait(run_time)


def _alpha_frame(pos: np.ndarray, rgba: np.ndarray, *, idx: np.ndarray, alpha: np.ndarray
                 ) -> tuple[None, np.ndarray, None]:
    out = rgba.copy()
    out[idx, 3] = alpha
    return None, out, None


def _out_frame(pos: np.ndarray, rgba: np.ndarray, *, idx: np.ndarray, times: np.ndarray,
               now: float) -> tuple[None, np.ndarray, None]:
    out = rgba.copy()
    out[idx, 3] = rgba[idx, 3] * (1.0 - np.clip((now - times) / _FADE, 0.0, 1.0))
    return None, out, None


class Populace(m.Group):
    """The people of the town map as dots (§ 8, § 10; bible § 13.2 rule 5): one point cloud
    per class, each dot tagged with its class, gray (`EDGE` at 0.7) or painted in one of its
    class's colors, about `px` pixels across at every width (`restroke`).

    Built in the streets of `world.TOWN` inside `rect` (never in a house or a special place's
    building, at least 0.6 u apart), or from given points (`from_points`, `assembly`). Every
    animation is a pure tween of the classes it touches, except `front`, the one updater.

    Args:
        rect: (x0, y0, x1, y1) on the town map; None for an empty populace.
        n: How many dots (fewer if the streets inside `rect` cannot hold them).
        mix: Class to weight; default `POPULACE_MIX`.
        seed: The seed of the placing, the classes, and every animation's choices.
        px: The dots' size in master pixels.
        avoid: Mobjects (their boxes) or (x0, y0, x1, y1) rectangles to keep clear.
        margin: How far dots keep from `avoid` (2 u: where lite figures stand in, s08).
        opacity: The dots' opacity.
        painted: Start every class in its colors (Women and Priests stay gray).
    """

    shared = m.Group.shared | frozenset({"_box", "_front", "_releases"})

    def __init__(self, rect: Sequence[float] | None = None, n: int = 0, *,
                 mix: dict[str, float] | None = None, seed: int = 0, px: float = 2.5,
                 avoid: Sequence[Any] = (), margin: float = 2.0, opacity: float = 0.7,
                 painted: bool = False) -> None:
        super().__init__()
        self.px = float(px)
        self.seed = int(seed)
        self._box: dict[str, float] = {"width": st.shot().width}
        self._front: tuple | None = None
        self._releases: dict[str, m.ValueTracker] = {}
        self._tribes: dict[str, _Tribe] = {}
        self._debris: list[m.VMobject] = []
        if rect is not None and n > 0:
            pts = _street_points(rect, n, seed=seed, avoid=avoid, margin=margin)
            weights = POPULACE_MIX if mix is None else mix
            kinds = list(weights)
            w = np.array([weights[k] for k in kinds], dtype=float)
            rng = np.random.default_rng(_stable(seed, "kinds"))
            pick = rng.choice(len(kinds), size=len(pts), p=w / w.sum())
            self._build(pts, [kinds[i] for i in pick], "painted" if painted else None,
                        opacity)

    # ── construction ────────────────────────────────────────────────────────────────────
    @classmethod
    def from_points(cls, points: Any, colors: Any = None, *,
                    kinds: str | Sequence[str] | None = None, px: float = 2.5,
                    opacity: float = 0.7, seed: int = 0) -> Populace:
        """A populace of given points (the Assembly's ranks, a distant crowd).

        Args:
            points: (n, 2) or (n, 3) positions.
            colors: None for gray (`EDGE`); "painted" for each dot in its class's colors
                (Women, Priests, and plain dots gray); one color for all; or n colors (colors,
                or rows of r, g, b, and optionally opacity, from 0 to 1).
            kinds: Each dot's class (as `figures.make` names it, or "convict", "noble_high"),
                one class for all, or None ("dot", never painted).
            px: The dots' size in master pixels.
            opacity: Their opacity (unless the color rows carry it).
            seed: The seed of the painted colors' choice and of the animations.

        Returns:
            The populace.
        """
        pop = cls(None, 0, px=px, seed=seed, opacity=opacity)
        pts = _as_points(points)
        if kinds is None:
            names = ["dot"] * len(pts)
        elif isinstance(kinds, str):
            names = [kinds] * len(pts)
        else:
            names = [str(k) for k in kinds]
            if len(names) != len(pts):
                raise ValueError(f"{len(names)} kinds for {len(pts)} points")
        pop._build(pts, names, colors, opacity)
        return pop

    @classmethod
    def assembly(cls, *, spacing: float = 1.2, women: bool = True, convicts: bool = True,
                 center: Sequence[float] = (0.0, 0.0), painted: bool = True, seed: int = 0,
                 px: float = 2.5, opacity: float = 0.7) -> Populace:
        """The States in the General Assembly Hall by class (bible § 3.3; s09 shot 12, s10):
        `ASSEMBLY_ZONES` as jittered rings of dots `spacing` apart, every rank painted but
        the Circles and the Women, and the guard of Convicts in the four entrances (blocks
        6 u wide from R 56 to 62).

        Args:
            spacing: Between dots, in units.
            women: The band of reactionary Women (s10); without it the Circles run to R 24
                and the Gentlemen from 24 (s09).
            convicts: The guard in the entrances (s10).
            center: The Hall's center.
            painted: Paint the ranks (they are, in § 9 and § 10).
            seed: The seed of the jitter and the colors.
            px: The dots' size in master pixels.
            opacity: Their opacity.

        Returns:
            The populace (kinds "priest", "woman", "pentagon", "square", "tradesman",
            "workman", "soldier", "convict").
        """
        c = _point3(center)
        zones = list(ASSEMBLY_ZONES)
        if not women:
            zones = [("priest", 18.0, 24.0), ("pentagon", 24.0, 30.0)] + [
                z for z in zones if z[0] not in ("priest", "woman", "pentagon")]
        rng = np.random.default_rng(_stable(seed, "assembly"))
        pts: list[np.ndarray] = []
        kinds: list[str] = []
        for kind, r0, r1 in zones:
            r = r0 + spacing / 2
            while r <= r1 - spacing / 2 + 1e-9:
                count = max(1, int(2 * np.pi * r / spacing))
                a = rng.uniform(0, 2 * np.pi) + 2 * np.pi * (
                    np.arange(count) + rng.uniform(-0.2, 0.2, count)) / count
                rr = r + rng.uniform(-0.15, 0.15, count) * spacing
                pts.append(np.column_stack([c[0] + rr * np.cos(a), c[1] + rr * np.sin(a),
                                            np.zeros(count)]))
                kinds += [kind] * count
                r += spacing
        if convicts:
            step = spacing * 0.75
            across = np.arange(-3.0 + step / 2, 3.0 - step / 2 + 1e-9, step)
            radial = np.arange(56.0 + step / 2, 62.0 - step / 2 + 1e-9, step)
            for ang in (np.pi / 2, 0.0, -np.pi / 2, np.pi):
                u, v = _u(ang), _u(ang + np.pi / 2)
                block = np.array([c + rad * u + w * v for rad in radial for w in across])
                pts.append(block)
                kinds += ["convict"] * len(block)
        return cls.from_points(np.concatenate(pts), "painted" if painted else None,
                               kinds=kinds, px=px, opacity=opacity, seed=seed)

    def _build(self, points: np.ndarray, kinds: Sequence[str], colors: Any,
               opacity: float) -> None:
        pts = _as_points(points)
        n = len(pts)
        rgba = np.zeros((n, 4))
        rgba[:, :3] = _EDGE_RGB
        rgba[:, 3] = float(opacity)
        paint_rgb = np.tile(_EDGE_RGB, (n, 1))
        order = list(dict.fromkeys(kinds))
        idx_of = {k: np.array([i for i, x in enumerate(kinds) if x == k], dtype=int)
                  for k in order}
        for k in order:
            rng = np.random.default_rng(_stable(self.seed, "paint", k))
            paint_rgb[idx_of[k]] = _paint_rgb(k, len(idx_of[k]), rng)
        if isinstance(colors, str) and colors == "painted":
            rgba[:, :3] = paint_rgb
        elif colors is None:
            pass
        elif isinstance(colors, (str, m.ManimColor)):
            rgba[:, :3] = m.ManimColor(colors).to_rgb()
        else:
            cols = list(colors)
            if len(cols) != n:
                raise ValueError(f"{len(cols)} colors for {n} points")
            if cols and all(isinstance(c, (str, m.ManimColor)) for c in cols):
                rgba[:, :3] = np.array([m.ManimColor(c).to_rgb() for c in cols], dtype=float)
            else:
                rows = np.asarray(cols, dtype=float).reshape(n, -1)
                if rows.shape[1] not in (3, 4):
                    raise ValueError("color rows are r, g, b or r, g, b, opacity")
                rgba[:, :3] = rows[:, :3]
                if rows.shape[1] == 4:
                    rgba[:, 3] = rows[:, 3]
        for k in order:
            idx = idx_of[k]
            t = _Tribe(stroke_width=Shot(self._box["width"]).sw(self.px))
            t.add_points(pts[idx], rgbas=rgba[idx])
            t.kind = k
            t.home = pts[idx].copy()
            t.paint_rgb = paint_rgb[idx].copy()
            t.paints = _scheme(k) is not None
            t.base = rgba[idx, 3].copy()
            t.dimming = np.ones(len(idx))
            t.alive = np.ones(len(idx), dtype=bool)
            t.hidden = np.zeros(len(idx), dtype=bool)
            t.box = self._box
            t.px = self.px
            t.gain = 1.0
            t.set_z_index(Z.FIGURE)
            self.add(t)
            self._tribes[k] = t

    # ── reading it ──────────────────────────────────────────────────────────────────────
    @property
    def kinds(self) -> list[str]:
        """The classes present, in the order they were built."""
        return list(self._tribes)

    def tribe(self, kind: str) -> _Tribe:
        """The point cloud of one class."""
        try:
            return self._tribes[kind]
        except KeyError:
            raise KeyError(f"no class {kind!r} in this populace; it has "
                           f"{', '.join(self._tribes) or 'none'}") from None

    def count(self, kind: str | None = None) -> int:
        """How many dots are alive (of one class, or all)."""
        return int(sum(int(t.alive.sum()) for t in self._pick(kind, strict=False)))

    def places(self, rect: Sequence[float] | None = None, *, kind: str | None = None
               ) -> list[tuple[str, np.ndarray]]:
        """(class, position) of every living dot inside `rect` (x0, y0, x1, y1): where lite
        figures of their classes stand in when the dots there are hidden (s10)."""
        out = []
        for t in self._pick(kind, strict=False):
            pos = np.asarray(t.points, dtype=float)
            ok = t.alive.copy()
            if rect is not None:
                x0, y0, x1, y1 = rect
                ok &= ((pos[:, 0] >= x0) & (pos[:, 0] <= x1) & (pos[:, 1] >= y0)
                       & (pos[:, 1] <= y1))
            out += [(t.kind, pos[i].copy()) for i in np.flatnonzero(ok)]
        return out

    def center_point(self) -> np.ndarray:
        """The center of the dots' settling places (their box's)."""
        homes = [t.home for t in self._tribes.values() if len(t.home)]
        if not homes:
            return np.zeros(3)
        h = np.concatenate(homes)
        return (h.min(axis=0) + h.max(axis=0)) / 2

    def _entrances(self) -> list[np.ndarray]:
        """North, east, south, and west of the center at the outermost dot's distance."""
        c = self.center_point()
        homes = [t.home for t in self._tribes.values() if len(t.home)]
        R = float(np.linalg.norm(np.concatenate(homes) - c, axis=1).max()) if homes else 1.0
        return [c + R * _u(a) for a in (np.pi / 2, 0.0, -np.pi / 2, np.pi)]

    def _pick(self, kind: str | Iterable[str] | None, *, strict: bool = True) -> list[_Tribe]:
        if kind is None:
            return list(self._tribes.values())
        if isinstance(kind, str):
            if kind in self._tribes:
                return [self._tribes[kind]]
            if strict:
                self.tribe(kind)  # raises with the classes it has
            return []
        found = [self._tribes[k] for k in kind if k in self._tribes]
        if strict and not found:
            raise KeyError(f"none of {sorted(kind)} in this populace; it has "
                           f"{', '.join(self._tribes) or 'none'}")
        return found

    def _rng(self, *parts: Any) -> np.random.Generator:
        return np.random.default_rng(_stable(self.seed, *parts))

    # ── styling ─────────────────────────────────────────────────────────────────────────
    def restroke(self, shot: Shot | None = None) -> Self:
        """Size the dots `px` pixels across (and the fragments 1.5 px wide) for a shot.

        A zoom calls it on a copy when it is made: the width it asks for (shared by the
        populace, its copies, and keyframes) is what later populace animations bring their
        dots to, and the width before it is how they tell that the zoom has not begun."""
        s = st.shot() if shot is None else shot
        if not _same(float(s.width), float(self._box["width"])):
            self._box["from"] = float(self._box["width"])
            self._box["width"] = float(s.width)
        for t in self._tribes.values():
            t.paint = t.paint.but(stroke_width=t.size())
        for d in self._debris:
            d.set_stroke(width=s.sw(1.5))
        return self

    def set_painted(self, painted: bool = True, kinds: str | Iterable[str] | None = None
                    ) -> Self:
        """Paint the classes (or gray them) at once, not animated: a populace "in color" from
        a shot's start (s10 shot 1)."""
        for t in self._pick(kinds, strict=False):
            rgba = np.array(t.paint.fill, dtype=float)
            rgba[:, :3] = t.paint_rgb if painted else _EDGE_RGB
            _set_fill(t, rgba)
        return self

    # ── color ───────────────────────────────────────────────────────────────────────────
    def front(self, origin: np.ndarray, radius: m.ValueTracker, *,
              delays: dict[str, float] | None = None, ramp: float = 2.0) -> Self:
        """The color front (*updater*, s08 shots 13 to 16): a dot takes its class's painted
        color when `radius` passes its distance from `origin` plus its class's delay (in
        units: `{"pentagon": 18.0, "noble_high": 1e9}` holds the Pentagons back and the
        highest Nobility for good, until `release`); Women and Priests never change.

        Args:
            origin: Where the front starts.
            radius: A tracker the scene animates (`r.animate(run_time=4.0).set_value(26.0)`).
            delays: Extra distance by class.
            ramp: Units over which a dot turns from gray to its color.

        Returns:
            Itself (the updater is on each class's cloud; `unfront` or `clear_shot` ends it).
        """
        self.unfront()
        o = _point3(origin)[:2]
        delays = dict(delays or {})
        self._releases = {k: m.ValueTracker(0.0) for k in self._tribes}
        self._front = (o, radius, delays, float(ramp))
        for t in self._tribes.values():
            if not t.paints:
                continue
            t.add_updater(_front_updater(o, radius, float(delays.get(t.kind, 0.0)),
                                         max(1e-6, float(ramp)), self._releases[t.kind]))
        return self

    def unfront(self) -> Self:
        """End the color front (the dots keep their colors)."""
        for t in self._tribes.values():
            for upd in list(t.updaters):
                if getattr(upd, "_flatland_front", False):
                    t.remove_updater(upd)
        self._front = None
        return self

    def _front_running(self, t: _Tribe) -> bool:
        return any(getattr(u, "_flatland_front", False) for u in t.updaters)

    def release(self, kind: str, *, run_time: float = 1.5) -> m.Animation:
        """A held class takes its colors now (s08.017: the highest Nobility "within two
        generations"); during a front, a tween of the tracker the front reads.

        Args:
            kind: The class.
            run_time: Seconds.

        Returns:
            The tween.
        """
        t = self.tribe(kind)
        if not t.paints:
            return m.Wait(run_time)
        if self._front_running(t) and kind in self._releases:
            return self._releases[kind].animate(run_time=run_time).set_value(1.0)

        def frame(pos: np.ndarray, rgba: np.ndarray, paint: np.ndarray = t.paint_rgb
                  ) -> tuple[None, np.ndarray, None]:
            out = rgba.copy()
            out[:, :3] = paint
            return None, out, None

        return _keyframes(t, [frame], run_time, m.smooth)

    def pulse(self, kind: str | Iterable[str], *, run_time: float = 0.8, gain: float = 1.6,
              count: int | None = None) -> m.Animation:
        """A class flickers bright (applause, assent, agitation; the highest Nobility
        brightening once, s08.016).

        Args:
            kind: The class or classes.
            run_time: Seconds.
            gain: The opacity's peak factor (capped at 1).
            count: How many flickers; None for one per 0.6 s (one under a second). One pulse
                is all the class at once and swells the dots by half; more flicker dot by dot.

        Returns:
            One tween per class.
        """
        n_pulse = max(1, round(run_time / 0.6)) if count is None else max(1, int(count))
        taus = _taus(run_time, 15)
        parts = []
        for t in self._pick(kind):
            rng = self._rng("pulse", t.kind, run_time)
            spread_ = 0.0 if n_pulse == 1 else 0.35
            phase = rng.uniform(0.0, spread_, len(t.home))
            frames = []
            for i, tau in enumerate(taus):
                last = i == len(taus) - 1
                local = np.clip((tau - phase) / max(1e-6, 1.0 - spread_), 0.0, 1.0)
                bump = np.zeros_like(local) if last else np.sin(np.pi * n_pulse * local) ** 2
                size = None if n_pulse > 1 else 1.0 + 0.5 * float(np.sin(np.pi * tau) ** 2)

                def frame(pos: np.ndarray, rgba: np.ndarray, bump: np.ndarray = bump,
                          size: float | None = size) -> tuple[None, np.ndarray, float | None]:
                    out = rgba.copy()
                    out[:, 3] = np.minimum(1.0, rgba[:, 3] * (1.0 + (gain - 1.0) * bump))
                    return None, out, size

                frames.append(frame)
            parts.append(_keyframes(t, frames, run_time))
        return _group(parts, run_time)

    def dim_except(self, kinds: str | Iterable[str], amount: float = 0.35, *,
                   run_time: float = 1.5) -> m.Animation:
        """Every class but `kinds` dims to `amount` (s08.017: what stays bright is the gray
        Women and Priests).

        Args:
            kinds: The classes that stay.
            amount: The others' opacity factor.
            run_time: Seconds.

        Returns:
            One tween per class dimmed.
        """
        keep = {kinds} if isinstance(kinds, str) else set(kinds)
        parts = []
        for t in self._tribes.values():
            if t.kind in keep:
                continue
            t.dimming = t.dimming * float(amount)
            parts.append(_keyframes(t, [partial(_alpha_frame, idx=np.arange(len(t.home)),
                                                alpha=t.target_alpha())], run_time, m.smooth))
        return _group(parts, run_time)

    def drain(self, *, run_time: float = 5.0, top: float | None = None,
              bottom: float | None = None, each: float = 1.2) -> m.Animation:
        """§ 10's drain over the dots, top to bottom (as `chroma.drain`, which also takes a
        populace among other things for one front)."""
        return drain([self], run_time=run_time, top=top, bottom=bottom, each=each)

    def _drain_parts(self, y_top: float, y_bot: float, run_time: float, each: float
                     ) -> list[m.Animation]:
        self.unfront()  # a front left running would paint the drained dots again
        sweep = run_time - each
        parts = []
        for t in self._tribes.values():
            if not len(t.points):
                continue
            frames = []
            for tau in _taus(run_time, 12):
                def frame(pos: np.ndarray, rgba: np.ndarray, now: float = tau * run_time
                          ) -> tuple[None, np.ndarray, None]:
                    span = (y_top - y_bot) or 1.0
                    frac = np.clip((y_top - pos[:, 1]) / span, 0.0, 1.0) if y_top != y_bot \
                        else np.zeros(len(pos))
                    late = now - frac * sweep
                    u = (np.clip(late / each, 0.0, 1.0) if each > 0
                         else (late >= 0).astype(float))[:, None]
                    rgb0 = rgba[:, :3]
                    gray = _gray_rows(rgb0)
                    rgb = np.where(u < 0.5, rgb0 + (gray - rgb0) * (2 * u),
                                   gray + (_EDGE_RGB - gray) * (2 * u - 1))
                    stay = np.abs(rgb0 - _EDGE_RGB).max(axis=1) < 0.02
                    rgb[stay] = rgb0[stay]
                    out = rgba.copy()
                    out[:, :3] = rgb
                    return None, out, None

                frames.append(frame)
            parts.append(_keyframes(t, frames, run_time))
        return parts

    # ── motion (s10 LR2) ────────────────────────────────────────────────────────────────
    def mill(self, duration: float, *, kind: str | Iterable[str] | None = None,
             reach: float = 1.0, seed: int = 0) -> m.Animation:
        """Dots jitter about their places, each on its own smooth wandering path within
        `reach` (s10.001, s10.019): they start from rest and slow to rest over the last
        0.6 s, ending where the path has brought them (`freeze` settles them).

        Args:
            duration: Seconds.
            kind: A class, classes, or None for all.
            reach: Units.
            seed: The seed.

        Returns:
            One tween per class.
        """
        taus = _taus(duration, 10)
        ease = min(0.6, max(0.0, float(duration)) / 3.0)

        def along(time: float) -> float:  # time along the path, slowing to a stop at the end
            if ease <= 0 or time <= duration - ease:
                return time
            u = (time - (duration - ease)) / ease
            return duration - ease + ease * (u - u * u / 2.0)

        parts = []
        for t in self._pick(kind):
            k = len(t.home)
            rng = self._rng("mill", t.kind, seed)
            f = rng.uniform(0.25, 0.6, size=(2, k, 2))
            ph = rng.uniform(0.0, 2 * np.pi, size=(2, k, 2))
            amp = reach / (4.0 * math.sqrt(2.0))  # each axis within reach / √2
            frames = []
            for tau in taus:
                time = tau * duration
                env = float(_smoothstep(time / 0.6))
                w = along(time)
                s = amp * (np.sin(2 * np.pi * f[0] * w + ph[0]) - np.sin(ph[0])
                           + np.sin(2 * np.pi * f[1] * w + ph[1]) - np.sin(ph[1]))
                off = np.zeros((k, 3))
                off[:, :2] = env * s

                def frame(pos: np.ndarray, rgba: np.ndarray, off: np.ndarray = off
                          ) -> tuple[np.ndarray, None, None]:
                    return pos + off, None, None

                frames.append(frame)
            parts.append(_keyframes(t, frames, duration))
        return _group(parts, duration)

    def freeze(self, kind: str | Iterable[str] | None = None, *, run_time: float = 1.0
               ) -> m.Animation:
        """Dots settle back in their places (s10.020: "the boiling ring stills")."""
        parts = []
        for t in self._pick(kind):
            def frame(pos: np.ndarray, rgba: np.ndarray, home: np.ndarray = t.home
                      ) -> tuple[np.ndarray, None, None]:
                return home.copy(), None, None

            parts.append(_keyframes(t, [frame], run_time, m.smooth))
        return _group(parts, run_time)

    def gather(self, at: np.ndarray, *, fraction: float, kind: str | Iterable[str] | None = None,
               run_time: float = 2.5, seed: int = 0, spacing: float = 0.6) -> m.Animation:
        """A share of the dots (of one class if `kind` is given) flows toward a point along
        straight legs, north-south then east-west, and packs round it (s10.001: color fills
        the Market Place; s10.049b: the tribute into the Infant School).

        Args:
            at: The point.
            fraction: The share of the living, shown dots.
            kind: A class, classes, or None for all.
            run_time: Seconds.
            seed: The seed of the choice.
            spacing: Between the dots where they gather.

        Returns:
            One tween per class that moves.
        """
        target = _point3(at)
        tribes = self._pick(kind)
        flat = [(ti, int(j)) for ti, t in enumerate(tribes)
                for j in np.flatnonzero(t.alive & ~t.hidden)]
        count = int(round(float(fraction) * len(flat)))
        if count <= 0:
            return m.Wait(run_time)
        rng = self._rng("gather", seed, fraction)
        chosen = [flat[q] for q in rng.choice(len(flat), size=count, replace=False)]
        pos = np.array([np.asarray(tribes[ti].points[j], float) for ti, j in chosen])
        spots = _vogel(target, count, spacing)
        a_dot = np.arctan2(pos[:, 1] - target[1], pos[:, 0] - target[0])
        a_spot = np.arctan2(spots[:, 1] - target[1], spots[:, 0] - target[0])
        assign = np.empty(count, dtype=int)
        assign[np.argsort(a_dot)] = np.argsort(a_spot)
        delays = rng.uniform(0.0, 0.3, count)
        parts = []
        taus = _taus(run_time, 10)
        for ti, t in enumerate(tribes):
            sel = [q for q in range(count) if chosen[q][0] == ti]
            if not sel:
                continue
            idx = np.array([chosen[q][1] for q in sel], dtype=int)
            goal = spots[assign[sel]]
            d = delays[sel]
            frames = []
            for tau in taus:
                s = _smoothstep((tau - d) / (1.0 - d))

                def frame(pos: np.ndarray, rgba: np.ndarray, idx: np.ndarray = idx,
                          goal: np.ndarray = goal, s: np.ndarray = s
                          ) -> tuple[np.ndarray, None, None]:
                    out = pos.copy()
                    out[idx] = _legs(pos[idx], goal, s)
                    return out, None, None

                frames.append(frame)
            parts.append(_keyframes(t, frames, run_time))
        return _group(parts, run_time)

    def turn_away(self, kind: str | Iterable[str], *, recoil: float = 0.5, dim: float = 0.6,
                  run_time: float = 1.2, center: np.ndarray | None = None) -> m.Animation:
        """A class's ring draws back `recoil` from the center and dims to `dim`: it turns from
        the Bill (s10.024a). The dots settle there.

        Args:
            kind: The class or classes.
            recoil: Units outward.
            dim: The opacity factor.
            run_time: Seconds.
            center: Where they draw back from; the populace's center if None.

        Returns:
            One tween per class.
        """
        c = self.center_point() if center is None else _point3(center)
        parts = []
        for t in self._pick(kind):
            out_dir = t.home - c
            out_dir[:, 2] = 0.0
            norm = np.maximum(np.linalg.norm(out_dir, axis=1, keepdims=True), 1e-9)
            shift = recoil * out_dir / norm
            t.home = t.home + shift
            t.dimming = t.dimming * float(dim)
            alpha = t.target_alpha()

            def frame(pos: np.ndarray, rgba: np.ndarray, shift: np.ndarray = shift,
                      alpha: np.ndarray = alpha) -> tuple[np.ndarray, np.ndarray, None]:
                out = rgba.copy()
                out[:, 3] = alpha
                return pos + shift, out, None

            parts.append(_keyframes(t, [frame], run_time, m.smooth))
        return _group(parts, run_time)

    def _nearest_entrance(self, q: np.ndarray, ents: Sequence[np.ndarray]) -> np.ndarray:
        c = self.center_point()
        ang = np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0])
        e_ang = np.array([math.atan2(e[1] - c[1], e[0] - c[0]) for e in ents])
        diff = np.abs((ang[:, None] - e_ang[None, :] + np.pi) % (2 * np.pi) - np.pi)
        return np.argmin(diff, axis=1)

    def waiting(self, kind: str | Iterable[str] | None = None, *,
                entrances: Sequence[np.ndarray] | None = None,
                last: Sequence[str] = ("convict", "woman"), width: float = 5.0,
                spacing: float = 0.6) -> Self:
        """Put dots in the streets outside their nearest entrances, at once (not animated):
        the streams that wait before `fill` (s10.018). Each stream runs outward from its
        entrance, `width` wide; the classes in `last` queue at its back, in that order.

        Args:
            kind: A class, classes, or None for all.
            entrances: The entrances; the populace's north, east, south, and west at its
                outermost dot's distance if None (the Hall's four doors for `assembly`).
            last: Classes that come in by their own `fill` calls, queued last.
            width: The stream's width, in units.
            spacing: Between dots in the stream.

        Returns:
            Itself.
        """
        ents = [_point3(e) for e in (self._entrances() if entrances is None else entrances)]
        c = self.center_point()
        tribes = self._pick(kind)
        rank = {k: i + 1 for i, k in enumerate(last)}
        for e_i, e in enumerate(ents):
            members = []
            for t in tribes:
                which = self._nearest_entrance(t.home, ents)
                for j in np.flatnonzero(which == e_i):
                    seat_r = float(np.linalg.norm(t.home[j] - c))
                    members.append((rank.get(t.kind, 0), seat_r, t, int(j)))
            members.sort(key=lambda x: (x[0], x[1]))
            u = e - c
            u = u / max(1e-9, float(np.linalg.norm(u)))
            v = np.array([-u[1], u[0], 0.0])
            cols = max(1, int(width / spacing) + 1)
            moves: dict[int, list[tuple[int, np.ndarray]]] = {}
            for slot, (_, _, t, j) in enumerate(members):
                row, col = divmod(slot, cols)
                q = e + u * (1.0 + row * spacing) + v * ((col - (cols - 1) / 2) * spacing)
                moves.setdefault(id(t), []).append((j, q))
            for t in tribes:
                if id(t) not in moves:
                    continue
                pos = np.array(t.points, dtype=float)
                for j, q in moves[id(t)]:
                    pos[j] = q
                t.points = pos
        return self

    def fill(self, kind: str | Iterable[str] | None = None, *,
             but: Sequence[str] = ("convict", "woman"), run_time: float = 6.0,
             entrances: Sequence[np.ndarray] | None = None) -> m.Animation:
        """The Hall's ranks fill: dots stream in by their nearest entrance to their places,
        in the order they queue (s10.018).

        Args:
            kind: A class or classes; None for every class but those in `but` (the guard and
                the Women come in by their own calls).
            but: Classes `kind=None` leaves out.
            run_time: Seconds.
            entrances: As for `waiting`.

        Returns:
            One tween per class.
        """
        ents = [_point3(e) for e in (self._entrances() if entrances is None else entrances)]
        if kind is None:
            tribes = [t for t in self._tribes.values() if t.kind not in set(but)]
        else:
            tribes = self._pick(kind)
        taus = _taus(run_time, 10)
        parts = []
        for t in tribes:
            which = self._nearest_entrance(t.home, ents)
            door = np.array([ents[w] for w in which])
            pos_now = np.asarray(t.points, dtype=float)
            dist = np.linalg.norm(pos_now - door, axis=1)
            delay = np.zeros(len(t.home))
            for e_i in range(len(ents)):
                mine = np.flatnonzero(which == e_i)
                if len(mine) > 1:
                    order = np.argsort(np.argsort(dist[mine]))
                    delay[mine] = 0.55 * order / (len(mine) - 1)
            frames = []
            for tau in taus:
                s = _smoothstep((tau - delay) / (1.0 - delay))

                def frame(pos: np.ndarray, rgba: np.ndarray, s: np.ndarray = s,
                          door: np.ndarray = door, home: np.ndarray = t.home
                          ) -> tuple[np.ndarray, None, None]:
                    seated = np.linalg.norm(pos - home, axis=1) < 1e-6
                    out = _legs(pos, home, s, via=door)
                    out[seated] = home[seated]
                    return out, None, None

                frames.append(frame)
            parts.append(_keyframes(t, frames, run_time))
        return _group(parts, run_time)

    def seal_entrances(self, *, kind: str = "convict", run_time: float = 2.5,
                       entrances: Sequence[np.ndarray] | None = None, width: float = 6.0,
                       depth: float = 6.0) -> m.Animation:
        """The guard's blocks thicken into phalanxes that fill the doorways (s10.037): each
        entrance's dots of `kind` close into a dense block `width` across and `depth` deep
        just inside it, and swell.

        Args:
            kind: The guard's class.
            run_time: Seconds.
            entrances: As for `waiting`.
            width: The doorway's width (the Hall's doors are 6 u).
            depth: The block's depth, inward from the entrance.

        Returns:
            The tween.
        """
        t = self.tribe(kind)
        ents = [_point3(e) for e in (self._entrances() if entrances is None else entrances)]
        c = self.center_point()
        which = self._nearest_entrance(t.home, ents)
        goal = t.home.copy()
        for e_i, e in enumerate(ents):
            mine = np.flatnonzero(which == e_i)
            if not len(mine):
                continue
            u = e - c
            u = u / max(1e-9, float(np.linalg.norm(u)))
            v = np.array([-u[1], u[0], 0.0])
            cols = max(1, int(round(math.sqrt(len(mine) * width / depth))))
            rows = int(math.ceil(len(mine) / cols))
            across = (np.arange(cols) - (cols - 1) / 2) * (width / cols)
            radial = -(np.arange(rows) + 0.5) * (depth / rows)
            slots = np.array([e + r * u + a * v for r in radial for a in across])[:len(mine)]
            rel = t.home[mine] - e
            order = np.lexsort((rel @ v, np.round(rel @ u, 1)))
            slot_order = np.lexsort((((slots - e) @ v), np.round((slots - e) @ u, 1)))
            goal[mine[order]] = slots[slot_order]
        t.home = goal
        t.gain = 1.35

        def frame(pos: np.ndarray, rgba: np.ndarray, goal: np.ndarray = goal
                  ) -> tuple[np.ndarray, None, None]:
            return goal.copy(), None, None

        return _keyframes(t, [frame], run_time, m.smooth, sized=True)

    # ── going out (s10 LR2) ─────────────────────────────────────────────────────────────
    def _choose(self, t: _Tribe, fraction: float, seed: Any) -> np.ndarray:
        live = np.flatnonzero(t.alive & ~t.hidden)
        n = int(round(float(fraction) * len(live)))
        if fraction > 0 and len(live) and n == 0:
            n = 1
        if n >= len(live):
            return live
        rng = self._rng("choose", t.kind, seed, fraction)
        return np.sort(rng.choice(live, size=n, replace=False))

    def _go_out(self, t: _Tribe, idx: np.ndarray, times: np.ndarray, run_time: float
                ) -> m.Animation:
        alive = t.alive.copy()
        alive[idx] = False
        t.alive = alive
        frames = [partial(_out_frame, idx=idx, times=times, now=tau * run_time)
                  for tau in _taus(run_time, 10)]
        return _keyframes(t, frames, run_time)

    def break_up(self, kind: str, *, fraction: float = 1.0, run_time: float = 3.0,
                 seed: int = 0) -> m.Animation:
        """A share of a class's dots go out one by one and leave `STONE` fragments, two short
        lines at random angles each, at 0.35, which stay (s10.038, s10.044).

        Args:
            kind: The class.
            fraction: The share of its living, shown dots.
            run_time: Seconds.
            seed: The seed.

        Returns:
            The dots' tween and the fragments' (one new path, a child of the populace).
        """
        t = self.tribe(kind)
        idx = self._choose(t, fraction, ("break", seed))
        if not len(idx):
            return m.Wait(run_time)
        rng = self._rng("break", kind, seed, len(idx))
        times = rng.uniform(0.0, max(0.0, run_time - _FADE), len(idx))
        pos = np.asarray(t.points, dtype=float)[idx]
        frags = 2
        ang = rng.uniform(0.0, np.pi, (len(idx), frags))
        off = rng.normal(0.0, 0.12, (len(idx), frags, 2))
        center = np.repeat(pos[:, None, :], frags, axis=1)
        center[:, :, :2] += off
        half = 0.175 * np.stack([np.cos(ang), np.sin(ang), np.zeros_like(ang)], axis=-1)
        full_a, full_b = center - half, center + half
        tiny = 1e-4 * np.stack([np.cos(ang), np.sin(ang), np.zeros_like(ang)], axis=-1)
        rest_a = np.repeat(pos[:, None, :], frags, axis=1)
        rest_b = rest_a + tiny
        thirds = np.array([0.0, 1 / 3, 2 / 3, 1.0])[None, None, :, None]

        def points_at(g: np.ndarray) -> np.ndarray:
            g = g[:, None, None, None]
            a = rest_a[:, :, None, :] + (full_a - rest_a)[:, :, None, :] * g
            b = rest_b[:, :, None, :] + (full_b - rest_b)[:, :, None, :] * g
            return (a + thirds * (b - a)).reshape(-1, 3)

        debris = m.VMobject()
        debris.set_points(points_at(np.zeros(len(idx))))
        debris.set_fill(opacity=0)
        debris.set_stroke(STONE, width=Shot(self._box["width"]).sw(1.5), opacity=0.35)
        debris.set_stroke(width=0, opacity=0, background=True)
        debris.cap_style = m.CapStyleType.BUTT
        debris.joint_type = m.LineJointType.MITER
        debris._unseen = True
        debris.set_z_index(Z.UNDER)
        self.add(debris)
        self._debris.append(debris)
        keys: list[Any] = [None]
        for tau in _taus(run_time, 10):
            g = np.clip((tau * run_time - times - 0.05) / 0.25, 0.0, 1.0)

            def key(mob: m.VMobject, g: np.ndarray = g) -> m.VMobject:
                mob.set_points(points_at(g))
                return mob

            keys.append(key)
        grow = m.Transform(debris, keys=keys, run_time=run_time, rate_func=m.linear)
        return m.AnimationGroup(self._go_out(t, idx, times, run_time), grow)

    def decimate(self, kind: str, *, every: int = 10, run_time: float = 2.0) -> m.Animation:
        """Every `every`-th dot of a class goes out, in a regular pattern (s10.046: "spared
        but decimated"): the class's living dots in rows of 4 u, west to east, and every
        tenth of them, in that order.

        Args:
            kind: The class.
            every: One in how many.
            run_time: Seconds.

        Returns:
            The tween.
        """
        t = self.tribe(kind)
        live = np.flatnonzero(t.alive & ~t.hidden)
        if not len(live):
            return m.Wait(run_time)
        pos = np.asarray(t.points, dtype=float)[live]
        order = live[np.lexsort((pos[:, 0], np.floor(pos[:, 1] / 4.0)))]
        idx = order[max(0, int(every) - 1)::max(1, int(every))]
        if not len(idx):
            return m.Wait(run_time)
        times = np.linspace(0.0, max(0.0, run_time - _FADE), len(idx))
        return self._go_out(t, idx, times, run_time)

    def sweep_out(self, kinds: str | Iterable[str], *, fraction: float = 0.4,
                  run_time: float = 4.0, direction: float = 0.0, seed: int = 0) -> m.Animation:
        """A front crosses the dots and removes a share of those classes as it passes
        (s10.049a: "systematically purged").

        Args:
            kinds: The class or classes.
            fraction: The share of each class's living, shown dots.
            run_time: Seconds.
            direction: The front's heading in radians (0: west to east).
            seed: The seed.

        Returns:
            One tween per class.
        """
        d = _u(direction)
        chosen = [(t, self._choose(t, fraction, ("sweep", seed))) for t in self._pick(kinds)]
        chosen = [(t, idx) for t, idx in chosen if len(idx)]
        if not chosen:
            return m.Wait(run_time)
        proj = [np.asarray(t.points, dtype=float)[idx] @ d for t, idx in chosen]
        lo = min(float(p.min()) for p in proj)
        hi = max(float(p.max()) for p in proj)
        span = (hi - lo) or 1.0
        parts = [self._go_out(t, idx, (p - lo) / span * max(0.0, run_time - _FADE), run_time)
                 for (t, idx), p in zip(chosen, proj, strict=True)]
        return _group(parts, run_time)

    def hide(self, rect: Sequence[float], *, run_time: float = 0.5) -> m.Animation:
        """Dots inside a rectangle (x0, y0, x1, y1) leave, where lite figures will stand in
        for them at close range (s10.019, s10.036); `show` gives them back.

        Returns:
            One tween per class with dots there.
        """
        x0, y0, x1, y1 = (float(v) for v in rect)
        parts = []
        for t in self._tribes.values():
            pos = np.asarray(t.points, dtype=float)
            inside = np.flatnonzero((pos[:, 0] >= x0) & (pos[:, 0] <= x1) & (pos[:, 1] >= y0)
                                    & (pos[:, 1] <= y1) & ~t.hidden)
            if not len(inside):
                continue
            hidden = t.hidden.copy()
            hidden[inside] = True
            t.hidden = hidden
            parts.append(_keyframes(t, [partial(_alpha_frame, idx=inside,
                                                alpha=np.zeros(len(inside)))], run_time,
                                    m.smooth))
        return _group(parts, run_time)

    def show(self, rect: Sequence[float], *, run_time: float = 0.5) -> m.Animation:
        """The dots `hide` took out of a rectangle return (the living ones, as dim as they
        were)."""
        x0, y0, x1, y1 = (float(v) for v in rect)
        parts = []
        for t in self._tribes.values():
            pos = np.asarray(t.points, dtype=float)
            back = np.flatnonzero((pos[:, 0] >= x0) & (pos[:, 0] <= x1) & (pos[:, 1] >= y0)
                                  & (pos[:, 1] <= y1) & t.hidden)
            if not len(back):
                continue
            hidden = t.hidden.copy()
            hidden[back] = False
            t.hidden = hidden
            parts.append(_keyframes(t, [partial(_alpha_frame, idx=back,
                                                alpha=t.target_alpha()[back])], run_time,
                                    m.smooth))
        return _group(parts, run_time)


def _front_updater(origin: np.ndarray, radius: m.ValueTracker, delay: float, ramp: float,
                   release: m.ValueTracker) -> Callable[[m.Mobject], None]:
    """The color front for one class's cloud: each dot's color between gray and its painted
    color by how far the front has passed it (or by the class's release)."""

    def front(mob: m.Mobject) -> None:
        pos = np.asarray(mob.points, dtype=float)
        d = np.hypot(pos[:, 0] - origin[0], pos[:, 1] - origin[1]) + delay
        f = np.clip((float(radius.get_value()) - d) / ramp, 0.0, 1.0)
        f = np.maximum(f, float(release.get_value()))
        rgba = np.array(mob.paint.fill, dtype=float)
        rgba[:, :3] = _EDGE_RGB + (mob.paint_rgb - _EDGE_RGB) * f[:, None]
        _set_fill(mob, rgba)

    front._flatland_front = True  # type: ignore[attr-defined]
    return front


__all__ = [
    "ASSEMBLY_ZONES",
    "CHROMATISTES",
    "IMPOSTOR",
    "POPULACE_MIX",
    "BillHalves",
    "Populace",
    "bill",
    "colors_for",
    "drain",
    "gray_like",
    "oklab_lightness",
    "paint",
    "paint_bill",
    "paint_building",
    "painted",
    "spread",
    "unpaint",
]
