"""§ 1, Of the Nature of Flatland (script/s01.md): one part, `S01`, a `FlatScene`.

S01 (s01.000 to s01.030): the § 1 card over the bare ground the prologue ended on; the narrator,
alone at the crossing of the east street and the cross street (-549, 80), and the camera rising
twice over the town; the sheet of paper, every class appearing on its name and moving along the
two streets; a Pentagon's luminous edge close to; the pull-back on "my universe" that stops
short over the quarter's plan and its milling street folk. In the Market Place: a hypothetical
cube folding flat, the five classes told apart from above, and the narrator's sight lines that
leave him only a line of each. The penny on the table and the eye lowered to its edge (the face
squashing through an oval to a line, "actually a Flatland citizen"); the pasteboard shapes; the
Tradesman and the p. 12 figure recreated at scales 1, 1/7, and 1/30 and the fourth view, the
straight line. The sailor's distant coast, its bays and forelands, Spaceland's sun and shade, and
the island folding into a gray line on the water. The first sight strip of the film ("the
Square's view", `FOG_STREET`): a Tradesman approaching, turning, coming close, and leaving; five
visitors of five classes, each the same segment; the question deferred, and the narrator moving
off toward the first houses north of the market. Fade to black.

Draft:  python tools/draft.py S01
Mix:    python tools/check_mix.py S01
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import manimgx as m

from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_STREET
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
ROOM_SHOT = st.Shot(st.ROOM)
EYE_SIZE = 0.5                               # the book's eye in the diagrams, a little larger


# ── local helpers (scene code: docs/library.md § 19 leaves `dg.coastline` and
#    `dg.view_holder` of § 1 to the scene) ───────────────────────────────────────────────


def closed(points) -> np.ndarray:
    """The points of a closed polyline (the first repeated at the end)."""
    pts = [np.asarray(q, float) for q in points]
    return np.array(pts + pts[:1])


def outline(points, *, px: float, color=st.STONE, opacity: float = 1.0) -> m.VMobject:
    """A closed styled polyline (`st.polyline`, its width kept in master pixels)."""
    path = st.polyline(closed(points), px=px, color=color)
    if opacity < 1.0:
        path.set_stroke(opacity=opacity)
    return path


def regular_points(n: int, R: float, center, *, start: float) -> list[np.ndarray]:
    """The corners of a regular n-gon, the first at angle `start`."""
    c = np.asarray(center, float)
    return [c + R * np.array([np.cos(start + 2 * np.pi * k / n),
                              np.sin(start + 2 * np.pi * k / n), 0.0]) for k in range(n)]


def circle_points(center, r: float, n: int = 120, *, start: float = 0.0) -> list[np.ndarray]:
    return regular_points(n, r, center, start=start)


class Swap(m.Animation):
    """At once, as it begins: `new` takes the place of `old` in the scene (an introducer, so
    ManimGX brings `new` in only then). A transform's stand-in that has done its work gives
    way to the clean drawing it stood for."""

    def __init__(self, scene: FlatScene, old: m.Mobject, new: m.Mobject) -> None:
        self.flat_scene, self.old = scene, old
        super().__init__(new, run_time=1 / 30, introducer=True,
                         suspend_mobject_updating=False)

    def begin(self) -> None:
        super().begin()
        self.flat_scene.remove(self.old)


def inside_polygon(points: np.ndarray, poly: np.ndarray) -> np.ndarray:
    """Which 2D points lie inside a closed polygon (even-odd rule)."""
    a = poly[:, :2]
    b = np.roll(a, -1, axis=0)
    px, py = points[:, 0:1], points[:, 1:2]
    straddle = (a[None, :, 1] > py) != (b[None, :, 1] > py)
    with np.errstate(divide="ignore", invalid="ignore"):
        x = a[None, :, 0] + (py - a[None, :, 1]) * (b[None, :, 0] - a[None, :, 0]) / (
            b[None, :, 1] - a[None, :, 1])
    return (np.sum(straddle & (px < x), axis=1) % 2) == 1


def distance_to(points: np.ndarray, poly: np.ndarray, chunk: int = 2000) -> tuple[np.ndarray, np.ndarray]:
    """Each 2D point's distance to a polygon's vertices (densely sampled) and the nearest
    vertex's index."""
    d_out, i_out = [], []
    v = poly[:, :2]
    for k in range(0, len(points), chunk):
        q = points[k:k + chunk, :2]
        d2 = ((q[:, None, :] - v[None, :, :]) ** 2).sum(axis=2)
        i = np.argmin(d2, axis=1)
        d_out.append(np.sqrt(d2[np.arange(len(q)), i]))
        i_out.append(i)
    return np.concatenate(d_out), np.concatenate(i_out)


def runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """(start, stop) index pairs of the True runs of a boolean array."""
    out, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        elif not v and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(mask)))
    return out


@dataclass
class Coast:
    """`coastline`'s result: the closed outline (a styled path), the bays and forelands as
    open sub-arcs (`EDGE` copies for highlighting, not added), the polygon and extremities."""

    outline: m.VMobject
    poly: np.ndarray
    bays: list[m.VMobject] = field(default_factory=list)
    forelands: list[m.VMobject] = field(default_factory=list)
    foreland_tips: list[np.ndarray] = field(default_factory=list)
    west: np.ndarray = field(default_factory=lambda: np.zeros(3))
    east: np.ndarray = field(default_factory=lambda: np.zeros(3))
    center: np.ndarray = field(default_factory=lambda: np.zeros(3))


def coastline(width: float, depth: float, *, bays: int = 3, seed: int = 0, center=None,
              n: int = 900) -> Coast:
    """script/s01.md LR3 (scene code by docs/library.md § 19): a closed jagged coast in plan,
    `STONE` 1.5 px. An ellipse width × depth whose outline is pushed along its normal by a few
    slow terms (`bays` deep bays and as many forelands, alternating, in arc length) and many
    fast ones (the "angles in and out", periodic in arc length so the outline closes), then
    scaled to exactly width × depth about `center`. `.bays` and `.forelands` are open sub-arcs."""
    rng = np.random.default_rng(seed)
    c = p(0, 0) if center is None else np.asarray(center, float)
    a, b = width / 2, depth / 2
    t = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    ex, ey = a * np.cos(t), b * np.sin(t)
    nx, ny = b * np.cos(t), a * np.sin(t)
    nn = np.hypot(nx, ny)
    nx, ny = nx / nn, ny / nn
    seg = np.hypot(np.diff(np.append(ex, ex[0])), np.diff(np.append(ey, ey[0])))
    s = np.concatenate([[0.0], np.cumsum(seg)[:-1]])
    L = float(seg.sum())
    # a lumpy body: a few slow random terms round the coast
    d = np.zeros(n)
    for mm in (2, 3, 4, 5):
        d += (0.16 / np.sqrt(mm)) * np.sin(2 * np.pi * mm * s / L + rng.uniform(0, 2 * np.pi))
    # bays (dips) and forelands (bumps), alternating round the coast at irregular places,
    # none within 25 degrees of the two ends; those nearer the ends are shallower
    k = 2 * bays
    while True:
        t0 = rng.uniform(0, 2 * np.pi)
        ts = [(t0 + 2 * np.pi * i / k + rng.uniform(-0.3, 0.3)) % (2 * np.pi) for i in range(k)]
        if all(min(abs(np.sin(ti)), 1.0) > np.sin(25 * DEG) for ti in ts):
            break
    feats = []
    for i, ti in enumerate(ts):
        si = float(np.interp(ti, t, s))
        side = 0.6 + 0.4 * abs(np.sin(ti))
        if i % 2 == 0:
            feats.append(("bay", si, -side * rng.uniform(0.62, 0.8), rng.uniform(0.24, 0.3)))
        else:
            feats.append(("foreland", si, side * rng.uniform(0.42, 0.58), rng.uniform(0.17, 0.23)))
    for _, si, amp, sig in feats:
        ds = (s - si + L / 2) % L - L / 2
        d += amp * np.exp(-0.5 * (ds / sig) ** 2)
    # fast terms: the angles in and out, wavelengths from 0.2 to 1.6 u, small
    for mm in np.unique(np.round(np.geomspace(L / 1.6, L / 0.2, 16)).astype(int)):
        lam = L / mm
        amp = 0.008 * (lam / 0.2) ** 0.8
        d += amp * np.sin(2 * np.pi * s / lam + rng.uniform(0, 2 * np.pi))
    x, y = ex + d * nx, ey + d * ny
    x0, x1, y0, y1 = x.min(), x.max(), y.min(), y.max()
    x = (x - (x0 + x1) / 2) * (width / (x1 - x0)) + c[0]
    y = (y - (y0 + y1) / 2) * (depth / (y1 - y0)) + c[1]
    poly = np.column_stack([x, y, np.zeros(n)])
    coast = Coast(outline=st.polyline(closed(poly), px=1.5, color=st.STONE), poly=poly,
                  center=c.copy())
    for kind, si, amp, sig in feats:
        ds = (s - si + L / 2) % L - L / 2
        idx = np.nonzero(np.abs(ds) < 2.2 * sig)[0]
        order = idx[np.argsort(ds[idx])]
        arc = st.polyline(poly[order], px=3.0, color=st.EDGE)
        if kind == "bay":
            coast.bays.append(arc)
        else:
            coast.forelands.append(arc)
            coast.foreland_tips.append(poly[order[len(order) // 2]].copy())
    coast.west = poly[int(np.argmin(x))].copy()
    coast.east = poly[int(np.argmax(x))].copy()
    return coast


def hatch(coast: Coast, *, spacing: float = 0.11, band: float = 0.3, angle: float = 45 * DEG,
          step: float = 0.02, min_len: float = 0.07) -> m.VMobject:
    """The engraver's shade on a coast (a drawing of Spaceland, never of Flatland): short
    parallel strokes at `angle`, inside the island, in a band along its far (northern) shore
    and on the lee (east) side of each foreland; `STONE`, 1 px, at 0.5."""
    poly = coast.poly
    u = np.array([np.cos(angle), np.sin(angle)])
    nrm = np.array([-u[1], u[0]])
    proj_n = poly[:, :2] @ nrm
    proj_u = poly[:, :2] @ u
    cy = float(coast.center[1])
    tips = [np.asarray(q, float)[:2] for q in coast.foreland_tips]
    dense = poly[::3]
    strokes = []
    for cval in np.arange(proj_n.min() + spacing / 2, proj_n.max(), spacing):
        ss = np.arange(proj_u.min(), proj_u.max(), step)
        pts = cval * nrm[None, :] + ss[:, None] * u[None, :]
        inside = inside_polygon(pts, poly)
        if not inside.any():
            continue
        dist, near = distance_to(pts, dense)
        north = dense[near, 1] > cy + 0.15
        lee = np.zeros(len(pts), bool)
        for tip in tips:
            rel = pts - tip[None, :]
            lee |= (np.hypot(rel[:, 0], rel[:, 1]) < 0.6) & (rel[:, 0] > -0.05)
        keep = inside & (dist > 0.05) & (((dist < band) & north) | lee)
        for i0, i1 in runs(keep):
            if (i1 - i0) * step >= min_len:
                a3 = np.array([*pts[i0], 0.0])
                b3 = np.array([*pts[i1 - 1], 0.0])
                strokes.append([a3, b3])
    return world.Lines(strokes, role="diagram", px=1.0, color=st.STONE, opacity=0.5)


def water(coast: Coast, ys, *, x0: float = -7.4, x1: float = 7.4, margin: float = 0.12,
          opacity: float = 0.25) -> tuple[m.VGroup, m.VGroup]:
    """The sea as faint dashed `STONE` lines across the frame, one per y, broken where they
    meet the island (and `margin` round it); returns (the lines, the pieces under the island,
    which come up when the coast folds away)."""
    lines, fills = m.VGroup(), m.VGroup()
    dense = coast.poly
    for y in ys:
        xs = np.arange(x0, x1 + 1e-9, 0.01)
        pts = np.column_stack([xs, np.full_like(xs, y)])
        dist, _ = distance_to(pts, dense)
        hit = inside_polygon(pts, dense) | (dist < margin)
        out_runs = [(i0, i1) for i0, i1 in runs(~hit) if i1 - i0 > 3]
        in_runs = [(i0, i1) for i0, i1 in runs(hit) if i1 - i0 > 3]
        outs = [[p(xs[i0], y), p(xs[i1 - 1], y)] for i0, i1 in out_runs]
        lines.add(world.Lines(outs, role="diagram", px=1.5, color=st.STONE, opacity=opacity,
                              dash=(6.0, 6.0)))
        if in_runs:
            ins = [[p(xs[i0], y), p(xs[i1 - 1], y)] for i0, i1 in in_runs]
            fills.add(world.Lines(ins, role="diagram", px=1.5, color=st.STONE, opacity=opacity,
                                  dash=(6.0, 6.0)))
    return lines, fills


def sun_glyph(center, *, radius: float = 0.35) -> m.VGroup:
    """Spaceland's sun as a hypothetical glyph (bible § 1.4): a dashed `STONE` circle with
    eight short dashed rays."""
    c = np.asarray(center, float)
    disc = dg.dashed_circle(c, radius)
    rays = []
    for k in range(8):
        d = np.array([np.cos(k * np.pi / 4), np.sin(k * np.pi / 4), 0.0])
        rays.append((np.array([c + (radius + 0.1) * d, c + (radius + 0.3) * d]), False))
    return m.VGroup(disc, dg.DashedPath(rays))


def walk_from(f: fg.Figure, start, heading: float, target, *, speed: float = fg.WALK,
              turn: bool = True) -> m.Animation:
    """`f.walk_to(target, speed=, turn=)` for a figure that will stand at `start`, facing
    `heading`, when the walk begins: a second motion of one figure in one line. The library
    plans a motion's run time when the call is written, from where the figure stands then,
    and scales the motion it plans when it begins to that run time (figures `_synced`); so
    the run time is computed here from the pose the figure will have (library_issues)."""
    q = p(*target[:2]) if len(target) == 2 else np.asarray(target, float)
    s = np.asarray(start, float)
    d = q[:2] - s[:2]
    D = float(np.hypot(*d))
    T = 0.0
    if turn and D > 1e-6:
        dh = (np.arctan2(d[1], d[0]) - heading + np.pi) % (2 * np.pi) - np.pi
        if abs(dh) > 1e-9:
            T += max(fg.MIN_TURN, abs(dh) / fg.TURN)
    T += D / speed + (0.3 if D >= 2.0 else 0.0)
    if isinstance(f, fg.Woman):
        plan = lambda fig: fig._plan_walk([q], speed, turn, None, "tick", None, 0)  # noqa: E731
    else:
        plan = lambda fig: fig._plan_walk([q], speed, turn, None)  # noqa: E731
    return f._move(plan, run_time=max(T, 1e-3))


def glint(path: m.VMobject, *, px: float = 5.0, run_time: float = 1.0) -> m.Animation:
    """A drawn line brightens toward `EYE` and thickens, and settles (`m.Indicate` in `EDGE`
    shows nothing on an `EDGE` line)."""
    return path.animate(rate_func=m.there_and_back, run_time=run_time).set_stroke(
        st.EYE, width=st.shot().sw(px))


class PennyRig:
    """The penny diagram's moving parts, driven by one tracker (script/s01.md shots 4 to 6,
    LR4's view holder as scene code): the eye on its circle about the penny, facing it, its
    two sight lines to the penny's ends, and the view on the right squashed vertically by
    sin θ about its center (never below 0.002). One updater on a hidden point; it acts only
    when θ changes, so the plays that draw or replace those parts while θ stands are left
    alone."""

    def __init__(self, scene: FlatScene, theta: m.ValueTracker, center, radius: float,
                 ends, view_center) -> None:
        self.scene, self.theta = scene, theta
        self.c, self.r = np.asarray(center, float), float(radius)
        self.ends = [np.asarray(q, float) for q in ends]
        self.cy = float(np.asarray(view_center, float)[1])
        th = theta.get_value()
        at, front = self.eye_pose(th)
        self.eye = dg.eye_glyph(at, facing=th + np.pi, size=EYE_SIZE, shot=ROOM_SHOT)
        self.rays = m.VGroup(*(dg.DashedPath([(np.array([front, e]), False)], shot=ROOM_SHOT)
                               for e in self.ends))
        self.view: list[tuple[m.VMobject, np.ndarray]] = []
        self.last = th
        self.dot = m.VectorizedPoint(p(0, 0))
        self.dot.add_updater(lambda _mob: self.update())

    def eye_pose(self, th: float) -> tuple[np.ndarray, np.ndarray]:
        """The eye glyph's center (lifted a little as it nears the table, so it rests on the
        tabletop's line rather than across it) and its front, where the sight lines leave."""
        at = self.c + self.r * np.array([np.cos(th), np.sin(th), 0.0])
        at = at + 0.2 * EYE_SIZE * np.cos(th) * np.array([0.0, 1.0, 0.0])
        facing = th + np.pi
        front = at + 0.48 * EYE_SIZE * np.array([np.cos(facing), np.sin(facing), 0.0])
        return at, front

    def set_view(self, mob: m.Mobject | None) -> None:
        """The shape the view squashes from now on (its present, unsquashed points)."""
        self.view = [] if mob is None else [
            (leaf, np.array(leaf.points, float)) for leaf in mob.family_members_with_points()]

    def start(self) -> None:
        self.scene.add(self.dot)

    def stop(self) -> None:
        self.dot.clear_updaters()
        self.scene.remove(self.dot)

    def update(self) -> None:
        th = float(self.theta.get_value())
        if abs(th - self.last) < 1e-9:
            return
        self.last = th
        at, front = self.eye_pose(th)
        glyph = dg.eye_glyph(at, facing=th + np.pi, size=EYE_SIZE, shot=ROOM_SHOT)
        for a, b in zip(self.eye.family_members_with_points(), glyph.family_members_with_points()):
            a.set_points(b.points)
        for ray, e in zip(self.rays, self.ends):
            ray.set_points(dg.DashedPath([(np.array([front, e]), False)], shot=ROOM_SHOT).points)
        k = max(float(np.sin(th)), 0.002)
        for leaf, ref in self.view:
            pts = ref.copy()
            pts[:, 1] = self.cy + (ref[:, 1] - self.cy) * k
            leaf.set_points(pts)


# ── the street (shot 2): who walks where, leg by leg ─────────────────────────────────────
#
# Lanes of the crossing at (-549, 80) (bible § 3.3: the east street x = -549, 5 u wide between
# house columns at x = -558 and -540; the cross street y = 80, open from y 75.5 to 85.17): the
# Ladies keep the north side of the way (y 82.6 eastbound, 84.3 westbound), men the south (78.0
# eastbound, 76.4 westbound), north-south movers the street's lanes; nobody passes within a
# unit of the narrator at the crossing or of the Pentagon who stops 3.5 u west of him. Legs:
# L1 from "move freely about," (s01.005a), L2 from the start of s01.005b (ending before its
# first zoom: a zoom begun mid-walk would stop the walk), L3 with the Pentagon's flare
# (ending before the zoom back), L4 with the pull-back of s01.007 (begun on its cue).


@dataclass
class Walker:
    name: str
    kind: str
    start: tuple[float, float]
    heading: float
    legs: tuple  # four targets (x, y) or None (stand)
    speed: float = fg.WALK


STREET_CAST = (
    Walker("woman1", "woman", (-557.0, 82.6), EAST,
           ((-554.4, 82.6), (-551.6, 82.6), (-547.8, 82.6), (-544.2, 82.6))),
    Walker("woman2", "woman", (-550.6, 87.2), SOUTH,
           ((-550.6, 84.3), (-552.8, 84.3), (-556.6, 84.3), (-560.2, 84.3))),
    Walker("soldier", "soldier", (-541.0, 76.4), WEST,
           ((-544.8, 76.4), (-549.2, 76.4), (-554.6, 76.4), (-559.6, 76.4)), fg.MARCH),
    Walker("tradesman", "tradesman", (-561.0, 78.0), EAST,
           ((-558.2, 78.0), (-555.4, 78.0), (-551.4, 78.0), (-547.8, 78.0))),
    Walker("sq_a", "square", (-547.4, 72.6), NORTH,
           ((-547.4, 74.9), None, None, None)),
    Walker("sq_b", "square", (-538.0, 80.6), EAST,
           ((-535.4, 80.6), (-532.6, 80.6), (-528.6, 80.6), (-525.0, 80.6))),
    Walker("pentagon", "pentagon", (-552.5, 76.5), NORTH,
           ((-552.5, 79.6), None, None, None)),
    Walker("hexagon", "hexagon", (-546.9, 87.4), SOUTH,
           ((-546.9, 84.4), (-544.6, 84.4), (-540.6, 84.4), (-537.0, 84.4))),
    Walker("priest", "priest", (-563.0, 81.6), EAST,
           ((-561.5, 81.6), (-559.6, 81.6), (-557.2, 81.6), (-555.0, 81.6)), fg.STROLL),
    Walker("octagon", "polygon:8", (-535.5, 76.4), WEST,
           ((-538.1, 76.4), (-541.0, 76.4), (-545.0, 76.4), (-548.6, 76.4))),
)

CROSSING = p(-549.0, 80.0)
TOWN_RECT = (-610.0, 45.0, -488.0, 115.0)
STREET_VIEW = (-566.0, 70.5, -532.0, 89.5)   # the STREET frame at the crossing, with margins
FOLK_KINDS = ("woman", "tradesman", "soldier", "square", "woman", "pentagon", "workman",
              "tradesman", "woman", "hexagon", "square", "soldier", "polygon:7", "woman",
              "tradesman", "pentagon")


class S01(FlatScene):
    """§ 1, Of the Nature of Flatland: the law of the world and the film's two views."""

    section = "s01"
    start_width = st.CLOSE
    start_center = (-549.0, 80.0)

    def construct(self) -> None:
        # the town is built before the card: at CLOSE the crossing is open ground, so the card
        # lies over the bare ground the prologue ended on (bible § 9)
        self.town = world.TOWN.build(TOWN_RECT, detail="plan")
        self.add(self.town)
        self.part_open()                       # card_flat; the § 1 card while s01.000 is read
        self.narrator_and_town()               # ¶ 1
        self.sheet_of_paper()                  # ¶ 2
        self.only_lines()                      # ¶ 3
        self.penny()                           # ¶ 4, ¶ 5
        self.pasteboard()                      # ¶ 6
        self.coast()                           # ¶ 7
        self.first_strip()                     # ¶ 8
        self.deferred()                        # ¶ 9
        self.part_close()                      # to black in 1.0 s; bed_plane fades over 2.0 s

    # ── shot 1: the narrator, and the town around him (¶ 1) ──────────────────────────────
    def narrator_and_town(self) -> None:
        sq = fg.character("square", heading=NORTH).move_to(CROSSING)
        self.square = sq
        self.beat(0.5)                         # the empty ground (bible § 9, as § 2 to § 4)
        # he comes in on the empty ground just before "I CALL": in the line itself, its two
        # zooms would restroke him only through the first (library_issues), so he is in the
        # scene before the line's zooms are made
        self.beat(0.8, sq.appear(run_time=0.8))
        self.bed("bed_plane")                  # docs/sound.md § 3.3: from the first line
        self.line("s01.004",
                  self.zoom(st.ROOM, center=CROSSING, run_time=4.0),
                  self.zoom(st.STREET, center=CROSSING, run_time=2.3),
                  cues=("our world Flatland,", "who are privileged"), breathe=False)

    # ── shot 2: the sheet of paper (¶ 2) ─────────────────────────────────────────────────
    def _walk(self, f: fg.Figure, target, speed: float) -> m.Animation:
        q = p(*target)
        if isinstance(f, fg.Woman):
            return f.walk_to(q, speed=speed, sway="tick")
        return f.walk_to(q, speed=speed)

    def _legs(self, leg: int, *, second: bool = False) -> list[m.Animation]:
        """Every walker's leg `leg` (0 to 3). `second`: the leg follows another of the same
        line, so it is timed from where the earlier leg leaves the figure (`walk_from`)."""
        out = []
        for w in STREET_CAST:
            target = w.legs[leg]
            if target is None:
                continue
            f = self.folk[w.name]
            if not second:
                out.append(self._walk(f, target, w.speed))
                continue
            pose, heading = np.array(w.start, float), w.heading
            for prev in w.legs[:leg]:
                if prev is not None:
                    d = np.array(prev, float) - pose
                    if np.hypot(*d) > 1e-6:
                        heading = float(np.arctan2(d[1], d[0]))
                    pose = np.array(prev, float)
            out.append(walk_from(f, pose, heading, target, speed=w.speed))
        return out

    def sheet_of_paper(self) -> None:
        folk = {}
        for w in STREET_CAST:
            if w.kind == "woman":
                f = fg.Woman(heading=w.heading)
            else:
                f = fg.make(w.kind, heading=w.heading)
            folk[w.name] = f.move_to(p(*w.start))
        self.folk = folk
        w1, w2 = folk["woman1"], folk["woman2"]
        # ruling 1: a Woman in public sways; the sway starts with her fade, so her walks add
        # none of their own (docs/library.md § 7)
        self.line("s01.005a",
                  self.town.animate(run_time=1.5).set_stroke(opacity=0.45),
                  m.LaggedStart(m.AnimationGroup(w1.swaying("tick"), w1.appear()),
                                m.AnimationGroup(w2.swaying("tick"), w2.appear()),
                                lag_ratio=0.3),
                  m.LaggedStart(folk["soldier"].appear(), folk["tradesman"].appear(),
                                lag_ratio=0.3),
                  m.LaggedStart(folk["sq_a"].appear(), folk["sq_b"].appear(), lag_ratio=0.3),
                  folk["pentagon"].appear(),
                  folk["hexagon"].appear(),
                  m.LaggedStart(folk["priest"].appear(), folk["octagon"].appear(),
                                lag_ratio=0.3),
                  m.AnimationGroup(*self._legs(0)),
                  cues=("vast sheet of paper", "straight Lines,", "Triangles,", "Squares,",
                        "Pentagons,", "Hexagons,", "other figures,", "move freely about,"))
        pentagon = folk["pentagon"]
        near = p(-552.0, 79.6)
        self.line("s01.005b",
                  m.AnimationGroup(*self._legs(1)),
                  self.zoom(st.ROOM, center=near, run_time=2.5),
                  m.AnimationGroup(m.Succession(pentagon.luster_to(1.4, run_time=0.6),
                                                pentagon.luster_to(1.0, run_time=1.0)),
                                   *self._legs(2, second=True)),
                  self.zoom(st.STREET, center=CROSSING, run_time=1.9),
                  cues=("but without the power", "very much like", "luminous edges—and",
                        "my country and countrymen."), breathe=False)
        # the pull-back: background folk on the streets' center lines (LR2), lite, out of the
        # STREET frame, walking a short leg each with the zoom
        avoid = [np.array(t, float) for w in STREET_CAST for t in (w.start, *w.legs)
                 if t is not None]
        pts = world.TOWN.street_points(TOWN_RECT, 120, seed=2, spacing=6.0)
        bg = []
        x0, y0, x1, y1 = STREET_VIEW
        for q, h in pts:
            if x0 <= q[0] <= x1 and y0 <= q[1] <= y1:
                continue
            tgt = q + 2.5 * np.array([np.cos(h), np.sin(h), 0.0])
            if any(min(np.hypot(*(t[:2] - q[:2])), np.hypot(*(t[:2] - tgt[:2]))) < 3.0
                   for t in avoid):
                continue
            if any(np.hypot(*(o[0][:2] - tgt[:2])) < 3.5 or np.hypot(*(o[1][:2] - q[:2])) < 3.5
                   or np.hypot(*(o[1][:2] - tgt[:2])) < 3.5 for o in bg):
                continue
            if not (TOWN_RECT[0] + 1 < tgt[0] < TOWN_RECT[2] - 1
                    and TOWN_RECT[1] + 1 < tgt[1] < TOWN_RECT[3] - 1):
                continue
            bg.append((q, tgt, h))
            if len(bg) >= 30:
                break
        crowd = []
        for i, (q, tgt, h) in enumerate(bg):
            kind = FOLK_KINDS[i % len(FOLK_KINDS)]
            f = fg.make(kind, heading=h, lite=True).move_to(q)
            crowd.append((f, tgt))
        self.add(*(f for f, _ in crowd))
        walks = [f.walk_to(t, sway="tick") if isinstance(f, fg.Woman) else f.walk_to(t)
                 for f, t in crowd]
        self.line("s01.007",
                  m.AnimationGroup(self.zoom(110.0, center=CROSSING, run_time=4.5,
                                             rate_func=m.rush_into),
                                   *self._legs(3), *walks),
                  self.square.look_to(eye=1.3, luster=1.25, run_time=1.0),
                  cues=("“my universe”:", "higher views"), breathe=False)
        self.sting("st_higher", at=self.word_time("higher views"))

    # ── shot 3: nothing visible but straight Lines (¶ 3) ─────────────────────────────────
    def only_lines(self) -> None:
        self.clear_shot()
        self.shot(p(-300, -38.0), st.ROOM)
        tradesman = fg.make("tradesman", heading=EAST).move_to(p(-304.0, -36.4))
        square = fg.make("square", heading=WEST).move_to(p(-300.6, -35.6))
        pentagon = fg.make("pentagon", heading=NORTH).move_to(p(-296.4, -36.9))
        hexagon = fg.make("hexagon", heading=EAST).move_to(p(-307.8, -39.6))
        woman = fg.Woman(heading=WEST).move_to(p(-292.2, -39.4))
        me = fg.character("square", heading=NORTH).move_to(p(-300.0, -43.0))
        self.add(tradesman, square, pentagon, hexagon, woman, me)
        cube = dg.wire_cube(1.4, dashed=True, color=st.STONE, at=p(-300.0, -38.6))
        self.line("s01.008",
                  m.AnimationGroup(tradesman.walk_to(p(-302.8, -36.4), speed=fg.STROLL),
                                   square.walk_to(p(-301.8, -35.6), speed=fg.STROLL),
                                   pentagon.walk_to(p(-296.4, -35.9), speed=fg.STROLL),
                                   hexagon.walk_to(p(-302.8, -39.6)),
                                   woman.walk_to(p(-297.2, -39.4), sway="tick")),
                  m.AnimationGroup(m.Succession(m.FadeIn(cube, run_time=0.6), m.Wait(0.6),
                                                cube.fold(run_time=1.0),
                                                m.FadeOut(cube, run_time=0.5)),
                                   woman.swaying("tick")),
                  cues=("In such a country,", "anything of what you call"))

        def pulse(*figs: fg.Figure) -> m.Animation:
            return m.AnimationGroup(*(m.Succession(f.luster_to(1.4, run_time=0.3),
                                                   f.luster_to(1.0, run_time=0.6)) for f in figs))

        self.line("s01.009", pulse(tradesman), pulse(square), pulse(pentagon, hexagon, woman),
                  cues=("the Triangles", "Squares and", "other figures moving"))
        # a level ride: bed_plane's loop swells (about 15 dB over its quiet bars) under this
        # line, which left the music only 13.9 LU under the voice (check_mix asks 15); the bed
        # is held 4 dB down from just before the line to its end
        t_in = self.time_of("s01.009")
        t_out = self.time_of("s01.009", "them.", edge="end")
        self.bed_gain("music", -4.0, ramp=1.5, at=t_in - 1.5)
        self.bed_gain("music", 0.0, ramp=2.0, at=t_out)
        self.line("s01.010",
                  me.walk_to(p(-300.0, -41.0), end_heading=NORTH),
                  self.pan(p(-300.0, -38.6), run_time=2.0),
                  cues=("On the contrary,", "one figure from another."), breathe=False)
        five = (tradesman, square, pentagon, hexagon, woman)
        eye = me.eye_point()
        rays, seen = m.VGroup(), m.VGroup()
        for f in five:
            a, b, c = self._extremes(f, eye, WEST if f is woman else None)
            rays.add(dg.sight_line(eye, a), dg.sight_line(eye, b))
            seen.add(self._seen_segment(c, eye, a, b))
        # the fades take the rays and segments one by one: a fade of their group would make
        # ManimGX bring the whole group in, drawn, as the line begins (library_issues)
        self.line("s01.011",
                  m.LaggedStart(*(m.Create(r) for r in rays), lag_ratio=0.1, run_time=1.5),
                  m.AnimationGroup(*(f.look_to(dim=0.6, run_time=1.0) for f in five),
                                   *(m.Create(s, run_time=1.0) for s in seen)),
                  m.AnimationGroup(m.FadeOut(*rays, *seen),
                                   *(f.look_to(dim=0.0, run_time=1.0) for f in five)),
                  cues=("Nothing was visible,", "except straight Lines;",
                        "speedily demonstrate."))

    @staticmethod
    def _extremes(f: fg.Figure, eye: np.ndarray, heading: float | None = None
                  ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The two points of a figure that lie farthest apart as the eye sees them (its
        corners of least and greatest bearing), and its center. A swaying Woman (`heading`
        her course) is taken as she stands unswayed: her front point, which the sway keeps
        in place, and her back where it swings about, so the sight line to it splits the
        swing."""
        if isinstance(f, fg.Woman):
            front = f.front()
            h = f.heading if heading is None else heading
            back = front - f.length * np.array([np.cos(h), np.sin(h), 0.0])
            pts, c = np.array([back, front]), (front + back) / 2
        else:
            pts, c = np.asarray(f.vertices(), float), f.centroid()
        base = np.arctan2(c[1] - eye[1], c[0] - eye[0])
        ang = np.arctan2(pts[:, 1] - eye[1], pts[:, 0] - eye[0])
        rel = (ang - base + np.pi) % (2 * np.pi) - np.pi
        return pts[int(np.argmin(rel))], pts[int(np.argmax(rel))], c

    @staticmethod
    def _seen_segment(c: np.ndarray, eye: np.ndarray, a: np.ndarray, b: np.ndarray
                      ) -> m.VMobject:
        """What the eye gets of a figure centered at `c`: a bright segment across it,
        perpendicular to the line of sight to its center, between the two sight lines."""
        u = (c - eye) / np.linalg.norm(c - eye)

        def on_ray(q: np.ndarray) -> np.ndarray:
            d = q - eye
            return eye + d * (float(np.dot(c - eye, u)) / float(np.dot(d, u)))

        return dg.segment(on_ray(a), on_ray(b), px=3.0, color=st.EDGE)

    # ── shots 4 and 5: the penny (¶ 4, ¶ 5) ──────────────────────────────────────────────
    def penny(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        c = p(-3.8, -1.8)
        table = m.VGroup(dg.segment(p(-6.4, -1.8), p(-1.2, -1.8)),
                         dg.segment(p(-1.2, -1.8), p(-1.2, -2.3)))
        coin = dg.segment(p(-4.2, -1.8), p(-3.4, -1.8), px=3.0, color=st.EDGE)
        theta = m.ValueTracker(90 * DEG)
        V = p(3.4, 0.0)
        # the face's two circles stay separate mobjects (a FadeOut of a member of a group in
        # the scene splits the group, and a later transform of the group would bring it back);
        # they start at the near side, the bottom, as the pasteboard shapes of s01.016 do, so
        # each replacement maps corner to corner without a twist
        face_edge = outline(circle_points(V, 1.6, start=-np.pi / 2), px=3.0, color=st.EDGE)
        face_rim = outline(circle_points(V, 1.45, start=-np.pi / 2), px=1.5, color=st.STONE)
        rig = PennyRig(self, theta, c, 2.6, (p(-4.2, -1.8), p(-3.4, -1.8)), V)
        rig.set_view(m.VGroup(face_edge, face_rim))
        rig.start()
        self.rig, self.theta, self.table, self.coin, self.face = rig, theta, table, coin, face_edge
        self.line("s01.012",
                  m.FadeIn(coin),
                  m.Create(table),
                  m.AnimationGroup(m.FadeIn(rig.eye), m.Create(rig.rays)),
                  m.AnimationGroup(m.Create(face_edge, run_time=1.0),
                                   m.Create(face_rim, run_time=1.0)),
                  cues=("Place a penny", "one of your tables", "look down upon it.",
                        "a circle."))
        self.line("s01.014",
                  theta.animate(run_time=2.2).set_value(60 * DEG),
                  theta.animate(run_time=3.5).set_value(35 * DEG),
                  theta.animate(run_time=2.5).set_value(15 * DEG),
                  cues=("drawing back to the edge", "gradually lower your eye",
                        "more and more oval"))
        caption = st.text("actually a Flatland citizen", 36, italic=True,
                          color=st.STONE).move_to(p(-1.4, -2.75))
        self.line("s01.015a",
                  theta.animate(run_time=2.5).set_value(2 * DEG),
                  m.FadeIn(caption),
                  cues=("exactly on the edge", "actually a Flatland citizen)"))
        self.line("s01.015b",
                  m.AnimationGroup(theta.animate(run_time=1.5).set_value(0.0),
                                   m.FadeOut(caption)),
                  m.AnimationGroup(face_edge.animate.set_stroke(width=st.shot().sw(4.0)),
                                   m.FadeOut(face_rim)),
                  cues=("ceased to appear oval", "a straight line."))

    # ── shot 6: the Tradesman and the p. 12 figure (¶ 6) ─────────────────────────────────
    def pasteboard(self) -> None:
        rig, theta, face = self.rig, self.theta, self.face
        V = p(3.4, 0.0)
        h = 2.8 * np.sqrt(3) / 2
        tri = outline([V + p(0, -2 * h / 3), V + p(1.4, h / 3), V + p(-1.4, h / 3)],
                      px=3.0, color=st.EDGE)
        # six corners (two of them mid-side), so each replacement pairs corner with corner:
        # the triangle's three sides split evenly into six, the hexagon's six corners
        card = outline([V + p(0.0, -1.1), V + p(1.1, -1.1), V + p(1.1, 1.1), V + p(0.0, 1.1),
                        V + p(-1.1, 1.1), V + p(-1.1, -1.1)], px=3.0, color=st.EDGE)
        hexa = outline(regular_points(6, 1.4, V, start=-np.pi / 2), px=3.0, color=st.EDGE)
        self.line("s01.016",
                  theta.animate(run_time=2.0).set_value(90 * DEG),
                  m.Succession(m.ReplacementTransform(face, tri, run_time=0.8),
                               m.ReplacementTransform(tri, card, run_time=0.8),
                               m.ReplacementTransform(card, hexa, run_time=0.8)),
                  cues=("The same thing", "a Triangle,"))
        rig.set_view(hexa)
        self.line("s01.017",
                  theta.animate(run_time=3.5).set_value(0.0),
                  glint(hexa),
                  cues=("with your eye on the edge", "a straight line."))
        rig.stop()                             # the side view leaves: θ drives nothing more
        tradesman = fg.make("tradesman", R=1.25, heading=SOUTH).move_to(p(3.4, 0.3))
        tri2 = outline(tradesman.vertices(), px=3.0, color=st.EDGE)
        self.line("s01.018",
                  m.AnimationGroup(m.FadeOut(self.table, self.coin, rig.eye, rig.rays),
                                   m.ReplacementTransform(hexa, tri2, run_time=2.0)),
                  m.AnimationGroup(m.FadeOut(tri2, run_time=0.8),
                                   tradesman.appear(run_time=0.8)),
                  cues=("Take for example", "a Tradesman of the respectable class."))
        # the p. 12 figure, recreated at the left: three views of one width (2.4 u), their
        # ends on x = -4.2 and -1.8, STONE 1.5 px, labeled (1), (2), (3) in roman numerals
        hh = 2.4 * np.sqrt(3) / 2
        fig1 = outline([p(-3.0, 3.2 - hh), p(-1.8, 3.2), p(-4.2, 3.2)], px=1.5)
        fig2 = outline([p(-3.0, -0.08 - hh / 7), p(-1.8, -0.08), p(-4.2, -0.08)], px=1.5)
        fig3 = outline([p(-3.0, -1.58 - hh / 30), p(-1.8, -1.58), p(-4.2, -1.58)], px=1.5)
        # the fourth view: a copy of (3) flattens into `flat4`, the same three sides laid on
        # one line (corner for corner, so the copy does not fold up on its way), which then
        # gives way to the plain line it stands for (drawn twice over, it reads bolder)
        line4 = dg.segment(p(-4.2, -2.84), p(-1.8, -2.84))
        flat4 = outline([p(-3.0, -2.84), p(-1.8, -2.84), p(-4.2, -2.84)], px=1.5)
        labels = [st.text(s, 40, color=st.STONE).move_to(p(-1.35, y))
                  for s, y in (("(1)", 3.2), ("(2)", -0.08), ("(3)", -1.6))]

        def peel(source: m.Mobject, drawing: m.Mobject) -> m.Animation:
            # an introducer: a plain TransformFromCopy would have ManimGX bring the drawing in,
            # finished, when its line begins, long before its cue (library_issues)
            return m.TransformFromCopy(source, drawing, introducer=True)

        self.line("s01.019",
                  m.AnimationGroup(peel(tradesman[1], fig1), m.FadeIn(labels[0])),
                  cues=("Fig. 1",))
        self.line("s01.020",
                  m.AnimationGroup(peel(fig1, fig2), m.FadeIn(labels[1])),
                  m.AnimationGroup(peel(fig2, fig3), m.FadeIn(labels[2])),
                  cues=("close to the level,", "all but on the level"))
        self.line("s01.021",
                  m.Succession(peel(fig3, flat4), Swap(self, flat4, line4)),
                  line4.animate.set_stroke(st.EDGE, width=st.shot().sw(3.0)),
                  tradesman.eye_to(1.3),
                  cues=("quite on the level", "how we see him in Flatland)",
                        "a straight line."))

    # ── shot 7: the distant coast (¶ 7) ──────────────────────────────────────────────────
    def coast(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        isle = coastline(7.2, 2.4, bays=3, seed=12, center=p(0, 1.8))
        sea, under = water(isle, (3.0, 1.0, -0.2, -1.2, -2.0, -2.7, -3.3))
        eye = dg.eye_glyph(p(-4.0, -3.0), facing=NORTH, size=EYE_SIZE)
        self.line("s01.022",
                  m.FadeIn(sea, lag_ratio=0.15),
                  m.FadeIn(eye),
                  eye.animate(run_time=3.0).move_to(p(0, -3.0)),
                  m.Create(isle.outline, run_time=2.5),
                  cues=("When I was in Spaceland", "your sailors", "traverse your seas",
                        "some distant island or coast"))
        self.line("s01.023",
                  m.AnimationGroup(*(m.ShowPassingFlash(b, time_width=0.5, run_time=1.0)
                                     for b in isle.bays)),
                  m.AnimationGroup(*(m.ShowPassingFlash(f, time_width=0.5, run_time=1.0)
                                     for f in isle.forelands)),
                  m.ShowPassingFlash(isle.outline.copy().set_stroke(
                      st.EDGE, width=st.shot().sw(3.0)), time_width=0.3, run_time=2.0),
                  cues=("bays,", "forelands,", "angles in and out"))
        e0 = p(0, -3.0) + p(0, 0.48 * EYE_SIZE)  # the eye's front (it looks north)
        rays = m.VGroup(dg.sight_line(e0, isle.west), dg.sight_line(e0, isle.east))
        cy = float(isle.center[1])
        flat_w = p(isle.west[0], cy + (isle.west[1] - cy) * 0.002)
        flat_e = p(isle.east[0], cy + (isle.east[1] - cy) * 0.002)
        rays_flat = m.VGroup(dg.sight_line(e0, flat_w), dg.sight_line(e0, flat_e))
        sun = sun_glyph(p(-5.9, 2.0))
        shade = hatch(isle)
        self.line("s01.024",
                  m.Create(rays),
                  m.FadeIn(sun),
                  m.FadeIn(shade),
                  m.AnimationGroup(m.FadeOut(sun), m.FadeOut(shade),
                                   isle.outline.animate(run_time=2.5).stretch(
                                       0.002, dim=1, about_point=p(0, cy)),
                                   m.ReplacementTransform(rays, rays_flat, run_time=2.5),
                                   m.FadeIn(under, run_time=2.5)),
                  cues=("you see none of these", "your sun shines bright", "light and shade),",
                        "a gray unbroken line"))

    # ── shot 8: the first sight strip (¶ 8) ──────────────────────────────────────────────
    def first_strip(self) -> None:
        self.clear_shot()
        self.shot(p(-300, -38.5), st.ROOM)
        # the first houses north of the market, seen only when the camera rises at the end
        self.add(world.TOWN.build((-335.0, -30.0, -265.0, -2.0), detail="plan"))
        me = fg.character("square", heading=NORTH).move_to(p(-300.0, -40.5))
        friend = fg.make("tradesman", heading=SOUTH).move_to(p(-300.0, -33.6))
        eye = me.eye_point()
        bearings = (-40, -20, 0, 20, 40)
        kinds = ("tradesman", "square", "pentagon", "hexagon", "priest")
        visitors = []
        for b, kind in zip(bearings, kinds):
            q = eye + 4.0 * np.array([np.sin(b * DEG), np.cos(b * DEG), 0.0])
            toward = np.arctan2(eye[1] - q[1], eye[0] - q[0])
            visitors.append(fg.make(kind, heading=toward).move_to(q))
        self.me, self.friend, self.visitors = me, friend, visitors
        self.add(me, friend)
        strip = self.sight(me, world=[friend, *visitors], fog=FOG_STREET,
                           label="the Square's view")
        self.line("s01.025",
                  strip.show(),
                  friend.walk_to(p(-300.0, -37.0)),
                  cues=("just what we see", "triangular"))
        self.line("s01.026",
                  friend.turn_by(2 * np.pi / 3),
                  friend.turn_by(2 * np.pi / 3),
                  cues=("neither sun with us,", "none of the helps"))
        # he comes close without turning (his eye kept at its corner), then turns north and
        # goes briskly out at the top, a little faster than HURRY so the line is held back
        # under a second
        self.line("s01.027",
                  friend.walk_to(p(-300.0, -38.6), speed=fg.STROLL, turn=False),
                  walk_from(friend, p(-300.0, -38.6), SOUTH + 4 * np.pi / 3,
                            p(-300.0, -33.6), speed=2.4),
                  cues=("comes close to us", "if he leaves us"))
        slow = 30 * DEG                        # all five turn slowly: 2 s each
        self.line("s01.028",
                  visitors[0].appear(run_time=0.6),
                  visitors[1].appear(run_time=0.6),
                  visitors[2].appear(run_time=0.6),
                  visitors[3].appear(run_time=0.6),
                  visitors[4].appear(run_time=0.6),
                  m.LaggedStart(*(v.turn_by(np.pi / 3, speed=slow) for v in visitors),
                                lag_ratio=0.15),
                  cues=("a Triangle,", "Square,", "Pentagon,", "Hexagon,", "Circle,",
                        "what you will—a"))

    # ── shot 9: the question deferred (¶ 9) ──────────────────────────────────────────────
    def deferred(self) -> None:
        me, visitors = self.me, self.visitors
        # the friend, far off behind the Pentagon (who hides him in the strip), out of the
        # frame: he leaves the scene before the visitors walk away through his place
        self.remove(self.friend)
        eye = me.eye_point()
        away = []
        for v in visitors:
            d = v.centroid() - eye
            away.append(v.centroid() + 4.6 * d / np.linalg.norm(d))
        edge = 0.25                            # rad/s: he edges his eye round, slowly
        self.line("s01.029",
                  me.turn_by(25 * DEG, speed=edge),
                  me.turn_by(-50 * DEG, speed=edge),
                  m.AnimationGroup(self.unsight(),
                                   m.LaggedStart(*(v.walk_to(away[i])
                                                   for i, v in enumerate(visitors)),
                                                 lag_ratio=0.08)),
                  cues=("how under these disadvantageous circumstances",
                        "distinguish our friends", "but the answer"))
        # the five are out of the frame (above it); they go before the camera rises
        self.remove(*visitors)
        self.line("s01.030",
                  m.AnimationGroup(me.walk_to(p(-300.0, -34.5)),
                                   self.zoom(40.0, center=p(-300.0, -25.0), run_time=7.2)),
                  cues=("For the present",), breathe=False)
