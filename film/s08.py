"""§ 8, Of the Ancient Practice of Painting (script/s08.md): one part, S08.

Gray first: the Square's street at its ordinary pace, the western quarter with its battles,
conspiracies, tumults, and factions, a stranger read by conjecture, and the gallery of six
pictures that a Flatlander sees as six lines, merged into one. Then the remotest ages: the old
district round Chromatistes's house, the first color of the film on "simpler colors", and the
painting in the book's order (his house, his slaves, his Father, his Sons and Grandsons, lastly
himself). Two strips compare reading a gray Pentagon with reading a painted one; a crowd of
Isosceles parts for him. "Like wildfire" the color crosses the town map by § 8's calendar, the
conservative Pentagons and the highest Nobility holding out, the Women and the Priests gray to
the end. Nature's barrier, the sophism from mouth to mouth, one side and no sides, the limit
polygon the Priests refuse; the festival in the Market Place, a theater audience as a band of
hues, the military review, and the Circle's pencil; the talkers of the period, and a match
dissolve to the gray present, where the rhythm remains.

Draft:  python tools/draft.py S08
Mix:    python tools/check_mix.py S08
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import manimgx as m

from flatland import cards, chroma
from flatland import diagram as dg
from flatland import figures as fg
from flatland import sight
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
J = st.JEWELS
A = st.ABBOTT
CHROMA5 = [J[c] for c in chroma.CHROMATISTES]  # vermilion, cobalt, emerald, gold, violet
# The gallery's diagrams: a fog dense enough that each bar shows its picture's gradient at these
# short distances (FOG_STANDARD gives flat plateaus). The portrait, whose bar becomes the one
# line of "a single line", is cast through a denser one, so that line is a peak with dim
# shoulders (0.26 at its ends to 0.68 at the front vertex) rather than a plateau.
GALLERY_FOG = sight.Fog(0.7, 1.2)
PORTRAIT_FOG = sight.Fog(0.35, 1.1)
# Speech rings in the wide shots (STREET and wider): the bible's 0.30 at 1.5 px vanishes there,
# and these rings are the shots' subject ("from mouth to mouth", the talkers, the rhythm).
WIDE_RINGS = {"opacity": 0.5, "px": 2.0}


# ── small helpers (scene code: docs/library.md § 19) ────────────────────────────────────────


def _fade_live(mob: m.Mobject, a0: float, a1: float, run_time: float = 0.6) -> m.Animation:
    """A live screen-layer member's opacity from a0 to a1 as a procedure (set each frame, never
    tweened), so the frame's breath, pans, and zooms carry it while it fades (docs/library.md § 5:
    a tween of a screen-layer member during a frame move leaves it behind)."""

    def step(x: m.Mobject, a: float) -> None:
        x.set_opacity(a0 + (a1 - a0) * a)

    return m.UpdateFromAlphaFunc(mob, step, run_time=run_time)


def _stroke_to(mobs: list[m.Mobject], opacity: float, run_time: float = 0.4) -> m.Animation:
    """Inanimate drawings (walls, trees, tables) dimmed or brightened by their strokes."""
    if not mobs:
        return m.Wait(run_time)
    return m.AnimationGroup(*(x.animate(run_time=run_time).set_stroke(opacity=opacity)
                              for x in mobs))


def _house_parts(h: world.House) -> list[m.Mobject]:
    """A house's roof, walls, and jambs (dim the parts, never the house: docs/library.md § 16)."""
    return [h[0], h[1], h[2]]


def _ring_points(n: int, center: np.ndarray, r0: float, r1: float, seed: int,
                 gap: float = 1.35) -> list[np.ndarray]:
    """n seeded points in the annulus r0..r1 about `center`, at least `gap` apart."""
    rng = np.random.default_rng(seed)
    out: list[np.ndarray] = []
    for _ in range(20000):
        if len(out) >= n:
            break
        a = rng.uniform(0, 2 * np.pi)
        r = np.sqrt(rng.uniform(r0 * r0, r1 * r1))
        q = center + r * np.array([np.cos(a), np.sin(a), 0.0])
        if all(np.linalg.norm(q - o) >= gap for o in out):
            out.append(q)
    return out


class Flower(world.Sketch):
    """A flat flower (script/s08.md LR9, scene code by docs/library.md § 19): a stem running
    North from `base` and petals fanned about its top like a closed bud, `STONE`, inanimate;
    `open(fraction)` turns every petal outward about its base by `fraction` of 40°."""

    def __init__(self, base: np.ndarray, *, height: float = 1.0, petals: int = 6,
                 petal: float = 0.25, opened: float = 0.0, px: float = 1.5) -> None:
        super().__init__()
        b = np.asarray(base, dtype=float)
        self.top = b + p(0.0, height)
        self.stem = world.Lines([[b, self.top]], px=px)
        self.petals = m.VGroup()
        self._sides: list[float] = []
        offsets = np.linspace(-1.0, 1.0, petals) if petals > 1 else np.zeros(1)
        for off in offsets:
            side = 1.0 if off > 0 else -1.0
            ang = NORTH + off * 20 * DEG + side * opened * 40 * DEG
            d = np.array([np.cos(ang), np.sin(ang), 0.0])
            n = np.array([-d[1], d[0], 0.0])
            ts = np.linspace(0.0, 1.0, 9)
            left = [self.top + d * petal * t + n * 0.045 * np.sin(np.pi * t) for t in ts]
            right = [self.top + d * petal * t - n * 0.045 * np.sin(np.pi * t) for t in ts[::-1]]
            leaf = world.Lines([left + right[1:]], px=px)
            leaf.joint_type = m.LineJointType.ROUND
            self.petals.add(leaf)
            self._sides.append(side)
        self.add(self.stem, self.petals)
        self.set_z_index(st.Z.INANIMATE)

    def open(self, fraction: float, *, run_time: float = 1.5) -> m.Animation:
        """The petals turn outward about the stem's top by `fraction` of 40°."""
        top = self.top.copy()
        return m.AnimationGroup(*(m.Rotate(leaf, side * fraction * 40 * DEG, about_point=top,
                                           run_time=run_time)
                                  for leaf, side in zip(self.petals, self._sides, strict=True)))


def cycled(n: int, *, R: float = 0.5, colors: list[m.ManimColor], center: np.ndarray,
           heading: float = NORTH) -> world.Sketch:
    """A regular n-gon whose sides cycle through `colors` clockwise from the vertex at
    `heading` (script/s08.md LR6, scene code by docs/library.md § 19): one leaf per color
    holding every k-th side as its own subpath, and one faint glow leaf per color, so 3,072
    sides cost no more leaves than six."""
    k = len(colors)
    c = np.asarray(center, dtype=float)
    angles = heading - 2 * np.pi * np.arange(n + 1) / n  # clockwise from the front vertex
    verts = [c + R * np.array([np.cos(a), np.sin(a), 0.0]) for a in angles]
    glows, edges = [], []
    for j, col in enumerate(colors):
        polys = [[verts[i], verts[i + 1]] for i in range(j, n, k)]
        edge = world.Lines(polys, px=3.0, color=col)
        glow = world.Lines(polys, px=12.0, color=col, opacity=0.10)
        edge.cap_style = m.CapStyleType.ROUND  # sub-pixel sides overlap: the ring stays bright
        glow.cap_style = m.CapStyleType.BUTT  # faint glows must not pile up where they overlap
        edges.append(edge)
        glows.append(glow)
    g = world.Sketch(*glows, *edges)
    g.set_z_index(st.Z.FIGURE)
    return g


def _street_people(*, seed: int, avoid: list[tuple[float, float, float, float]],
                   n_try: int = 700_000) -> tuple[np.ndarray, list[str]]:
    """The people of the town map as points in its streets (s08 LR4's populace), crowded in
    the old district round Chromatistes's house and thinning with the distance from it, so
    the TOWN frame shows a peopled quarter and the CITY frame a people spread thin. The
    library's `Populace(rect, n)` spreads its dots evenly; these points are given to
    `Populace.from_points` with classes drawn from `chroma.POPULACE_MIX`."""
    rng = np.random.default_rng(seed)
    town = world.Town
    x0, y0, x1, y1 = town.CITY
    x = rng.uniform(x0, x1, n_try)
    y = rng.uniform(y0, y1, n_try)
    half = town.STREET / 2 - 0.3
    sx = town.COLUMN * np.round((x - town.COLUMN / 2) / town.COLUMN) + town.COLUMN / 2
    cross = town.LOT * town.CROSS
    ok = (np.abs(x - sx) <= half) | (np.abs(y - cross * np.round(y / cross)) <= half)
    mk = town.PLACES["market"].center
    ok |= (np.abs(x - mk[0]) <= 29.5) & (np.abs(y - mk[1]) <= 19.5)
    for pl in town.PLACES.values():
        if pl.shape and pl.shape not in ("ranks", "hills", "remote"):
            r = float(pl.size) + (0.6 if pl.shape in ("house", "square_house") else 1.0)
            ok &= np.hypot(x - pl.center[0], y - pl.center[1]) > r
    for bx0, by0, bx1, by1 in avoid:
        ok &= ~((x > bx0) & (x < bx1) & (y > by0) & (y < by1))
    dist = np.hypot(x + 306.0, y - 152.0)
    keep = np.clip((45.0 / np.maximum(dist, 1.0)) ** 1.8, 0.012, 1.0)
    ok &= rng.random(n_try) < keep
    pts = np.column_stack([x[ok], y[ok]])
    cells = np.floor(pts / 0.65).astype(np.int64)
    _, first = np.unique(cells[:, 0] * 4_000_037 + cells[:, 1], return_index=True)
    pts = pts[np.sort(first)]
    names = list(chroma.POPULACE_MIX)
    w = np.array([chroma.POPULACE_MIX[k] for k in names], dtype=float)
    kinds = [names[i] for i in rng.choice(len(names), size=len(pts), p=w / w.sum())]
    return pts, kinds


def _lens_copy(fig: fg.Figure, *, painted: bool, zoom: float = 8.0) -> fg.Figure:
    """A copy of a TOWN-width figure for a magnifier of `zoom` (docs/library.md § 17,
    s08.014): restroked for a TOWN / zoom frame (edge, glow, and eye at STREET-like sizes) and
    its widths × zoom, so inside the lens it draws as a figure at STREET width, not with TOWN's
    hairline edges."""
    c = chroma.painted(fig) if painted else fig.copy()
    c.look = replace(c.look, scale=zoom)
    c.restroke(st.Shot(st.TOWN / zoom))
    return c


def _wide_rings(fig: fg.Figure, *, count: int = 2, color: m.ManimColor | None = None,
                reach: float = 1.1, shot: st.Shot | None = None) -> m.Animation:
    """Speech rings from a figure's eye for a wide shot: `Figure.speak`'s timing (0.25 s
    apart, 1.1 s each, read when they begin) at WIDE_RINGS' opacity and width; `shot` for
    rings that first show after a zoom of their own line."""
    return dg.rings(fig, count=count, r1=reach, color=color, shot=shot, **WIDE_RINGS)


def _path_poses(start: np.ndarray, heading: float, points: list[np.ndarray], *,
                speed: float = fg.WALK, step: float = 0.04) -> tuple[np.ndarray, np.ndarray]:
    """A figure's centroid while it walks through `points` (turning before each leg), sampled
    every `step` seconds, as the library plans a walk: each turn max(0.4 s, |d| / TURN), each
    leg under 2 u smoothed over D / speed, a longer one at `speed` with 0.3 s eased ends."""
    phases: list[tuple[float, object]] = []
    c, h = np.asarray(start, dtype=float).copy(), float(heading)
    for q in points:
        q = np.asarray(q, dtype=float)
        d = q - c
        dist = float(np.linalg.norm(d[:2]))
        if dist < 1e-6:
            continue
        h1 = float(np.arctan2(d[1], d[0]))
        dh = (h1 - h + np.pi) % (2 * np.pi) - np.pi
        if abs(dh) > 1e-4:
            phases.append((max(fg.MIN_TURN, abs(dh) / fg.TURN), lambda t, c0=c.copy(): c0))
            h = h1
        e = d / dist
        if dist < 2.0:
            T = dist / speed

            def s(t: float, dd: float = dist, TT: float = T) -> float:
                return dd * float(m.smooth(min(1.0, max(0.0, t / TT))))
        else:
            T, r = dist / speed + 0.3, 0.3
            v = dist / (T - r)

            def s(t: float, dd: float = dist, TT: float = T, rr: float = r,
                  vv: float = v) -> float:
                if t <= rr:
                    return vv * t * t / (2 * rr)
                if t >= TT - rr:
                    return dd - vv * (TT - t) ** 2 / (2 * rr)
                return vv * rr / 2 + vv * (t - rr)
        phases.append((T, lambda t, c0=c.copy(), ee=e, ss=s: c0 + ee * ss(t)))
        c = q
    total = sum(T for T, _ in phases)
    ts = np.arange(0.0, total + step, step)
    out = []
    for t in ts:
        acc = 0.0
        for T, fn in phases:
            if t <= acc + T:
                out.append(fn(t - acc))
                break
            acc += T
        else:
            out.append(c.copy())
    return ts, np.array(out)


def _outline_distance(c: np.ndarray, verts: np.ndarray) -> float:
    """Distance from a point to a closed outline through `verts` (2D)."""
    best = 1e9
    n = len(verts)
    for i in range(n):
        a, b = verts[i], verts[(i + 1) % n]
        ab = b - a
        t = float(np.clip(np.dot(c - a, ab) / max(float(np.dot(ab, ab)), 1e-12), 0.0, 1.0))
        best = min(best, float(np.linalg.norm(c - (a + t * ab))))
    return best


def _segments_cross(a: np.ndarray, b: np.ndarray, c: np.ndarray, d: np.ndarray) -> bool:
    """Whether the segments ab and cd cross (2D)."""
    def orient(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray) -> float:
        return float((p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0]))

    return ((orient(a, b, c) > 0) != (orient(a, b, d) > 0)
            and (orient(c, d, a) > 0) != (orient(c, d, b) > 0))


def _outlines_distance(a: np.ndarray, b: np.ndarray) -> float:
    """Least distance between two closed outlines (2D vertex arrays); 0 where they cross."""
    n, k = len(a), len(b)
    for i in range(n):
        for j in range(k):
            if _segments_cross(a[i], a[(i + 1) % n], b[j], b[(j + 1) % k]):
                return 0.0
    return min(min(_outline_distance(q, b) for q in a), min(_outline_distance(q, a) for q in b))


def _untangle(members: list[fg.Figure], *, room: float = 0.15) -> None:
    """Draw apart, in place, the members of a crowd packed too densely for `Crowd.random` to
    keep them clear (it then places them anyway: 30 Isosceles in s08 shot 11's 5.8 x 15 u
    crossed in two pairs). Each member in turn stays where it is if it clears those before it
    by `room`, else steps to the nearest place that does (rings of 0.2 u, 12 directions)."""
    done: list[np.ndarray] = []
    for f in members:
        v0 = f.vertices()[:, :2]
        if all(_outlines_distance(v0, w) >= room for w in done):
            done.append(v0)
            continue
        for r in (0.2, 0.4, 0.6, 0.8, 1.0):
            hit = None
            for a in np.linspace(0.0, 2 * np.pi, 12, endpoint=False):
                d = r * np.array([np.cos(a), np.sin(a)])
                if all(_outlines_distance(v0 + d, w) >= room for w in done):
                    hit = d
                    break
            if hit is not None:
                f.shift(np.array([hit[0], hit[1], 0.0]))
                break
        done.append(f.vertices()[:, :2])


def _parting(members: list[fg.Figure], ts: np.ndarray, cs: np.ndarray, lane_x: float, *,
             radius: float = 0.5, gap: float = 0.3, close: float = 2.2, glide: float = 0.8,
             room: float = 0.15) -> dict[int, tuple[float, float]]:
    """How a crowd parts before a figure walking the poses `cs` (at times `ts`). Taken from
    the lane x = `lane_x` outward, every member whose outline would come within `radius +
    gap` of the walker's centroid glides sideways, away from the lane, until it clears the
    walker's path, beginning `glide` seconds before the walker first comes within `close` of
    it; and every member that one already moved would land on (nearer than `room`) is pushed
    on, outward, just after it. Members that need not move stay. Returns {member index:
    (x shift, start time)}."""
    verts = [f.vertices()[:, :2].copy() for f in members]
    path = cs[:, :2][::2]

    def least(v: np.ndarray, dx: float) -> float:
        w = v + np.array([dx, 0.0])
        return min(_outline_distance(c, w) for c in path)

    order = sorted(range(len(members)),
                   key=lambda k: abs(float(members[k].centroid()[0]) - lane_x))
    placed: dict[int, tuple[float, float]] = {}
    for k in order:
        side = 1.0 if float(members[k].centroid()[0]) >= lane_x else -1.0
        intrudes = least(verts[k], 0.0) < radius + gap
        start: float | None = None
        if intrudes:
            near = next((t for t, c in zip(ts, cs[:, :2])
                         if _outline_distance(c, verts[k]) < close), 0.0)
            start = max(0.0, float(near) - glide)
        dx = 0.0
        for _ in range(200):
            if intrudes and least(verts[k], dx) < radius + gap:
                dx += 0.05 * side
                continue
            w = verts[k] + np.array([dx, 0.0])
            hit = next((j for j, (dxj, _) in placed.items()
                        if _outlines_distance(w, verts[j] + np.array([dxj, 0.0])) < room), None)
            if hit is None:
                break
            landing = placed[hit][1] + 0.1
            start = landing if start is None else min(start, landing)
            dx += 0.05 * side
        if abs(dx) > 1e-9:
            placed[k] = (dx, start if start is not None else 0.0)
    return placed


def _box(points: list[np.ndarray], margin: float) -> tuple[float, float, float, float]:
    xs = [float(q[0]) for q in points]
    ys = [float(q[1]) for q in points]
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


class S08(FlatScene):
    """§ 8 whole: the gray present, the remotest ages, the spread, the barrier, the festival,
    the review, and the present again (script/s08.md, shots 1 to 33)."""

    section = "s08"
    start_width = st.STREET
    start_center = (-549.0, 66.0)

    def construct(self) -> None:
        self.part_open()  # the § 8 card (monochrome) over card_color; s08.000 read
        self.set_street()  # shot 1
        self.set_quarter()  # shots 2 to 4
        self.set_gallery()  # shots 5 and 6
        self.set_district()  # shots 7 to 10
        self.set_lanes()  # shots 11 and 12
        self.set_map()  # shots 13 to 16
        self.set_barrier()  # shots 17 to 22
        self.set_market()  # shots 23 and 24
        self.set_theater()  # shots 25 and 26
        self.set_review()  # shots 27 to 31
        self.set_talkers()  # shots 32 and 33
        self.part_close()  # 1.0 s to black

    # ── shot 1: life goes on, gray (s08.001) ────────────────────────────────────────────
    def set_street(self) -> None:
        """Set A: the Square's street in the present, every figure gray at its own pace."""
        town = world.TOWN.build((-590, 40, -526, 100), detail="plan")
        square = fg.character("square", heading=NORTH).move_to(p(-549.8, 56.5))
        tradesman = fg.make("tradesman", heading=SOUTH).move_to(p(-548.2, 75.5))
        woman_n = fg.Woman(heading=NORTH).move_to(p(-550.7, 55.5))
        woman_s = fg.Woman(heading=SOUTH).move_to(p(-547.6, 79.0))
        soldier = fg.make("soldier", heading=NORTH).move_to(p(-548.9, 52.5))
        pentagon = fg.make("pentagon", heading=SOUTH).move_to(p(-549.3, 79.5))
        people = [square, tradesman, woman_n, woman_s, soldier, pentagon]
        # the ground, then 0.5 s to shot 1: the street fades in (bible § 9)
        self.beat(0.5, m.FadeIn(town, run_time=0.5), *(f.appear(run_time=0.5) for f in people))
        self.bed("bed_plane", gain=-2)  # sound.md S08: the dull, gray present
        walks = m.AnimationGroup(
            square.walk_to(p(-549.8, 60.4), speed=fg.STROLL),
            tradesman.walk_to(p(-548.2, 66.5)),
            woman_n.walk_to(p(-550.7, 61.8), sway="tick", speed=0.7),
            woman_s.walk_to(p(-547.6, 70.0), sway="tick"),
            soldier.walk_to(p(-548.9, 65.1), speed=fg.MARCH),
            pentagon.walk_to(p(-549.3, 70.5)),
            self.pan(p(-549, 64.0), run_time=9.0))
        self.line("s08.001", walks, square.eye_to(0.8, run_time=1.0),
                  cues=("If my Readers", "somewhat dull in Flatland"))

    # ── shots 2 to 4: history from above; a stranger; the Square's view (s08.002 to s08.004) ─
    def set_quarter(self) -> None:
        """Set B (the western quarter at TOWN), then C and the Square's street at ROOM."""
        self.clear_shot()
        self.shot(p(-500, 36), st.TOWN)
        town = world.TOWN.build((-580, -9, -420, 81), detail="plan")
        square = fg.character("square", heading=NORTH).move_to(p(-549.8, 60.6))
        stranger = fg.make("hexagon", heading=SOUTH).move_to(p(-549.8, 66.4))
        # battle: two lines abreast across the cross street y = 0, closing to 0.4 u apart
        east = [fg.make("soldier", heading=EAST, lite=True).move_to(p(-544.0, y))
                for y in np.arange(-3.5, 3.6, 1.0)]
        west = [fg.make("soldier", heading=WEST, lite=True).move_to(p(-536.0, y))
                for y in np.arange(-3.5, 3.6, 1.0)]
        # conspiracy: three in the house at (-504, 64), each 0.9 u from its center
        hc = p(-504.0, 64.0)
        plotters = []
        for kind, a in (("square", 90.0), ("pentagon", 210.0), ("tradesman", 330.0)):
            u = np.array([np.cos(a * DEG), np.sin(a * DEG), 0.0])
            plotters.append(fg.make(kind, heading=np.arctan2(-u[1], -u[0]), lite=True)
                            .move_to(hc + 0.9 * u))
        tumult = fg.Crowd.random(14, area=(-461.4, 52, -456.6, 64), seed=8)
        factions = fg.Crowd.random(12, area=(-443.4, 14, -438.6, 26), seed=9)
        north = fg.Crowd([f for f in factions.members if f.centroid()[1] >= 20.0])
        south = fg.Crowd([f for f in factions.members if f.centroid()[1] < 20.0])
        self.add(town, square, stranger, *east, *west, *plotters, tumult, north, south)

        closing = m.AnimationGroup(
            *(s.walk_to(s.centroid() + p(3.13, 0), speed=fg.MARCH) for s in east),
            *(s.walk_to(s.centroid() - p(3.13, 0), speed=fg.MARCH) for s in west))
        plotting = m.AnimationGroup(*(f.walk_to(hc + 0.4 * (f.centroid() - hc) / 0.9)
                                      for f in plotters))
        self.line("s08.002", closing, plotting, tumult.mill(4.0, reach=2.0, seed=8),
                  m.AnimationGroup(north.drift(np.array([0, 1.2, 0]), 3.0),
                                   south.drift(np.array([0, -1.2, 0]), 3.0)),
                  cues=("battles", "conspiracies", "tumults", "factions"))

        # shot 3: the TOWN frame closes x4 on the street; the stranger is guessed at, then read
        at = p(-549.8, 62.2)
        guesses = [fg.make(kind, R=0.85, heading=SOUTH).move_to(at).hypothetical()
                   for kind in ("pentagon", "hexagon", "polygon:7")]
        hexguess = guesses[1]
        flick = m.Succession(
            m.FadeIn(guesses[0], run_time=0.2), m.Wait(0.3), m.FadeOut(guesses[0], run_time=0.1),
            m.FadeIn(hexguess, run_time=0.2), m.Wait(0.3),
            hexguess.animate(run_time=0.1).dim(1.0),  # left at 0.4
            m.FadeIn(guesses[2], run_time=0.2), m.Wait(0.3), m.FadeOut(guesses[2], run_time=0.1))
        front = at + p(0, -0.5)
        left, right = at + p(-0.433, -0.25), at + p(0.433, -0.25)
        shot40 = st.Shot(40.0)
        arc = dg.angle_mark(front, right, left, radius=0.3, shot=shot40)
        reading = dg.readout("120°", p(0, 0), shot=shot40)
        # level with the corner the arc marks, clear of his glow (0.39 u at this width)
        reading.move_to(at + p(0.9 + reading.width / 2, -0.5))
        # (faded one by one: a styled member of a group faded in after a zoom of the same
        # line is brought in at the line's start by the zoom's follower, docs: library_issues)
        verify = m.AnimationGroup(
            m.Succession(hexguess.animate(run_time=0.3).dim(0.0),
                         hexguess.grow(0.5 / 0.85, run_time=0.5),
                         m.FadeOut(hexguess, run_time=0.4)),
            m.Succession(m.Wait(0.8), m.AnimationGroup(m.FadeIn(arc, run_time=0.6),
                                                       m.FadeIn(reading, run_time=0.6))))
        self.line("s08.003",
                  m.AnimationGroup(self.zoom(40.0, p(-549, 62.2), run_time=4.0),
                                   stranger.walk_to(at, speed=fg.WALK)),
                  flick, verify, square.eye_to(1.3),
                  m.AnimationGroup(m.FadeOut(arc, run_time=0.8), m.FadeOut(reading, run_time=0.8)),
                  cues=("nor would I deny", "continually inducing conjecture",
                        "immediate verification", "a zest", "can hardly comprehend"))

        # shot 4: closing to ROOM, the strip below: one gray line with soft gradations
        woman = fg.Woman(heading=EAST).move_to(p(-551.0, 64.9))
        strip = self.sight(square, fog=sight.FOG_STREET, label="the Square's view")
        turning = m.AnimationGroup(square.turn_by(np.pi / 3, speed=(np.pi / 3) / 5.6),
                                   stranger.walk_to(p(-548.6, 64.6), speed=fg.STROLL))
        self.line("s08.004",
                  m.AnimationGroup(self.zoom(st.ROOM, p(-549, 62.2), run_time=2.0),
                                   strip.show(), woman.swaying("tick"), woman.appear()),
                  turning, m.AnimationGroup(woman.turn_to(NORTH), square.eye_to(0.8)),
                  cues=("I speak now", "point of view", "very dull indeed"), pause=0)
        self.beat(1.2, self.unsight())

    # ── shots 5 and 6: the gallery, everything a line; it was not always thus ────────────
    def set_gallery(self) -> None:
        """Set D: six pictures in diagram space, each with the eye that sees it and the bar it
        sees; the bars merge into one line at the strip's place."""
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        cells = []  # (subject things, subject figures, eye, bar, rows)
        centers = [(-4.6, 2.05), (0.0, 2.05), (4.6, 2.05), (-4.6, -0.75), (0.0, -0.75),
                   (4.6, -0.75)]
        for k, (cx, cy) in enumerate(centers):
            things: list[m.Mobject] = []
            figs: list[fg.Figure] = []
            if k == 0:  # a prospect: a street seen from its south end, the houses 0.75 u apart
                # (at 0.55 u each roof ran into the floor of the house north of it)
                for side in (-0.55, 0.55):
                    for dy in (-0.2, 0.55, 1.3):
                        h = world.House(p(cx + side, cy + dy), R=0.32, men_door=0.13,
                                        women_door=0.04)
                        things.append(h)
            elif k == 1:  # a landscape: two trees and a hill
                things.append(world.tree(p(cx - 0.85, cy - 0.15), height=1.0, seed=1))
                things.append(world.tree(p(cx + 0.75, cy + 0.05), height=0.9, seed=2))
                xs = np.linspace(-1.3, 1.3, 27)
                hill = [p(cx + x, cy + 1.02 + 0.28 * np.exp(-((x + 0.35) / 0.55) ** 2)
                          + 0.16 * np.exp(-((x - 0.75) / 0.4) ** 2)) for x in xs]
                things.append(world.Lines([hill], px=1.5))
            elif k == 2:  # a historical piece: a rank of five before a Circle
                for i in range(5):
                    figs.append(fg.Isosceles(2.6, side=0.35, heading=NORTH, scale=0.5)
                                .move_to(p(cx - 0.8 + 0.4 * i, cy + 0.15)))
                figs.append(fg.Priest(R=0.18, heading=SOUTH, scale=0.5).move_to(p(cx, cy + 1.0)))
            elif k == 3:  # a portrait: one Pentagon facing the eye
                figs.append(fg.make("pentagon", heading=SOUTH).move_to(p(cx, cy + 0.55)))
            elif k == 4:  # flowers
                things.append(Flower(p(cx, cy - 0.15), opened=1.0))
            else:  # still life: a table, a box, and a tablet on its north side
                things.append(world.Lines([[p(cx - 1.2, cy + 0.15), p(cx + 1.2, cy + 0.15)]], px=2.0))
                things.append(world.Lines([[p(cx - 0.75, cy + 0.2), p(cx - 0.25, cy + 0.2),
                                            p(cx - 0.25, cy + 0.5), p(cx - 0.75, cy + 0.5),
                                            p(cx - 0.75, cy + 0.2)]], px=1.5))
                things.append(world.Lines([[p(cx + 0.15, cy + 0.3), p(cx + 0.75, cy + 0.3)]],
                                          px=2.0))
            eye_at = p(cx, cy - 1.05)
            eye = dg.eye_glyph(eye_at, facing=NORTH, size=0.3)
            rows = sight.cast(eye_at, NORTH, sight.gather([*things, *figs]),
                              fog=PORTRAIT_FOG if k == 3 else GALLERY_FOG)
            bar = dg.seen_bar(p(cx - 1.6, cy - 0.75), p(cx + 1.6, cy - 0.75), rows)
            bar[0].set_fill(opacity=0.3)
            bar[1].set_stroke(opacity=0.3)
            cells.append((things, figs, eye, bar, rows))

        def cell_in(c: tuple) -> m.Animation:
            things, figs, eye, bar, _ = c
            return m.AnimationGroup(*(m.FadeIn(x) for x in things), *(f.appear() for f in figs),
                                    m.FadeIn(eye), m.FadeIn(bar))

        def cell_named(c: tuple) -> m.Animation:
            things, figs, _, bar, _ = c
            dims: list[m.Mobject] = []
            for x in things:
                dims += _house_parts(x) if isinstance(x, world.House) else [x]
            return m.AnimationGroup(_stroke_to(dims, 0.25),
                                    *(f.animate(run_time=0.4).dim(1.0) for f in figs),
                                    bar[0].animate(run_time=0.4).set_fill(opacity=1.0),
                                    bar[1].animate(run_time=0.4).set_stroke(opacity=1.0))

        line_y, line_w, line_h = -3.29, 11.38, 8 * 8.0 / 1080
        keep = cells[3][3]
        merge = []
        for things, figs, eye, bar, _ in cells:
            move = bar.animate(run_time=1.6).stretch(line_w / 3.2, 0).stretch(line_h / 0.10, 1)
            if bar is keep:
                merge.append(move.move_to(p(0, line_y)))
            else:
                merge.append(move.move_to(p(0, line_y)).set_opacity(0.0))
            merge += [m.FadeOut(x, run_time=1.0) for x in things]
            merge += [m.FadeOut(f, run_time=1.0) for f in figs]
            merge.append(m.FadeOut(eye, run_time=1.0))
        curve = dg.brightness_curve(cells[3][4], line_w, 0.45).shift(p(0, line_y + 60 * 8.0 / 1080))
        self.line("s08.005",
                  m.LaggedStart(*(cell_in(c) for c in cells), lag_ratio=0.12, run_time=1.4),
                  *(cell_named(c) for c in cells),
                  m.AnimationGroup(*merge),
                  m.Create(curve, run_time=1.5),
                  cues=("How can it be otherwise", "prospect", "landscapes", "historical pieces",
                        "portraits", "flowers", "still life", "a single line",
                        "brightness and obscurity"))
        for things, figs, eye, bar, _ in cells:
            if bar is not keep:
                self.remove(bar)

        # shot 6: the words alone; the cut 1 s after the line takes the quotation away
        quote = cards.quotation("It was not always thus.").move_to(p(0, 1.0))
        self.line("s08.006", m.FadeIn(quote), cues=("It was not always thus.",), pause=0)
        self.beat(1.0, m.FadeOut(keep, curve, run_time=0.6))

    # ── shots 7 to 10: the remotest ages; Chromatistes paints (s08.007 to s08.010) ────────
    def set_district(self) -> None:
        """Set E (the district at TOWN, the outer houses fading back through time), then F, the
        old core round Chromatistes's house at STREET."""
        self.clear_shot()
        center = p(-306, 152)
        self.shot(center, st.TOWN)
        district = world.TOWN.build((-386, 107, -226, 197), detail="full")
        house = district.places["chromatistes_house"]
        # Shot 9's paint of the house, made before the district is first seen. Making it splits
        # the roof and the walls into side strokes, whose round caps fill the outer corners at W
        # and E, so made with s08.008b it changed those two corners on that line's first frame.
        # The side strokes are children of the roof and the walls, so every zoom restrokes them
        # with the house, and the tints read the house when they begin.
        paint_house = chroma.paint_building(house, CHROMA5)
        items = list(district.submobjects)
        district.remove(*items)  # each house its own: a FadeOut of a member would split the group
        self.add(*items)
        outer = [h for h in items if h is not house
                 and np.linalg.norm((h.center - center)[:2]) > 24.0]
        outer.sort(key=lambda h: -float(np.linalg.norm((h.center - center)[:2])))
        # The zoom begins with the fades and holds until "threw a transient charm", then moves
        # for 4.5 s. Begun on that cue, its restroke took over each house still fading and
        # stopped the fade, and the house vanished as its fade ended (docs/library.md § 6, the
        # takeover rule); begun first, it is taken over by each fade, which runs to its end.
        hold = (self.time_of("s08.007", "threw a transient charm")
                - self.time_of("s08.007", "half a dozen centuries or more"))
        span = hold + 4.5
        self.line("s08.007",
                  m.AnimationGroup(
                      self.zoom(96.0, center, run_time=span,
                                rate_func=lambda u: m.smooth(max(0.0, (span * u - hold) / 4.5))),
                      m.LaggedStart(*(m.FadeOut(h) for h in outer), lag_ratio=0.06,
                                    run_time=6.0)),
                  cues=("half a dozen centuries or more",))

        # shot 8: the household before the house; the first color of the film
        chromatistes = fg.make("pentagon", title="Chromatistes", heading=EAST).move_to(
            p(-312.6, 150.4))
        pigments = [world.prop("pigment", p(x, 152.1)) for x in (-314.2, -313.9, -313.6,
                                                                -313.3, -313.0)]
        slaves = [fg.make("servant", heading=NORTH).move_to(p(x, 144.2))
                  for x in (-314.6, -313.7, -312.8)]
        father = fg.make("square", heading=NORTH).move_to(p(-311.3, 144.2))
        sons = [fg.make("hexagon", heading=NORTH).move_to(p(x, 144.2)) for x in (-309.8, -308.5)]
        grandsons = [fg.make("polygon:7", R=0.40, heading=NORTH).move_to(p(-307.2, 144.1)),
                     fg.make("polygon:7", R=0.46, heading=NORTH).move_to(p(-306.2, 144.1))]
        household = [chromatistes, *slaves, father, *sons, *grandsons]
        # Painted for the shot the zoom lands on. Made at the district's 96 u (the TOWN level:
        # lite glow, no eyes), figures the zoom's play brings in have only their widths followed,
        # so the household stood eyeless with flat glows until a repaint (Chromatistes at his
        # turn's end, the others at the line's end) snapped each to its full look.
        for f in household:
            f.restroke(st.Shot(st.STREET))
        # Shot 9's paints, made now: making a gray figure's paint splits it into side strokes,
        # whose glows overlap at its corners, so made with s08.008b they brightened the corners
        # of the whole household on that line's first frame; made before the household comes
        # in, the split is never seen.
        paint_slaves = [chroma.paint(s) for s in slaves]
        paint_father = chroma.paint(father)
        paint_sons = [chroma.paint(s) for s in sons]
        paint_grandsons = [chroma.paint(g) for g in grandsons]
        paint_self = chroma.paint(chromatistes, CHROMA5, run_time=1.0)
        # The first painting: he faces the pigments (from his place, a heading of 120.5 deg)
        # and glides 1.2 u west without turning; his front vertex draws a vermilion stroke on
        # the ground along its own track, so the stroke trails behind that vertex and runs out
        # past his north-east corner, on the ground, not across his body.
        look = p(-313.6, 152.1)
        h_look = float(np.arctan2(look[1] - 150.4, look[0] + 312.6))
        tip = 0.5 * np.array([np.cos(h_look), np.sin(h_look), 0.0])
        glide = 1.2
        dab = world.Lines([[p(-312.6, 150.4) + tip, p(-312.6 - glide, 150.4) + tip]], px=2.0,
                          color=J["vermilion"])
        dab.set_z_index(st.Z.UNDER)
        # The pigment bars fade in with the zoom's start (added before the line, they appeared in
        # one frame of a still picture, 1.6 s before the household); brought in by the zoom's
        # play from its first frame, they are restroked with it as before.
        bars_in = [m.FadeIn(b, run_time=0.8) for b in pigments]
        # The household fades in from 1.5 s into the zoom, when the frame is 64 u wide; the zoom
        # passes 69.3 u, the border of the TOWN and STREET levels, 1.4 s in. The zoom's follower
        # of a figure the play brings in (scene.py, _ZoomFollow) changes widths only, from widths
        # restroked for the frame as the fade begins. Restroked at the TOWN level they came with
        # other glow and eye opacities, and on every frame where ManimGX's mix of the follower's
        # unchanged opacities rounded away from the figure's own, the follower's full opacity
        # replaced the fade's (the family twinkled in, with glow rings in single frames). Begun at
        # the STREET level, the follower keeps the figure's own opacities and the fade alone sets
        # them.
        self.line("s08.008a",
                  m.AnimationGroup(self.zoom(st.STREET, p(-308, 150), run_time=3.0), *bars_in,
                                   m.Succession(m.Wait(1.5), m.LaggedStart(
                                       *(f.appear() for f in household), lag_ratio=0.1))),
                  chromatistes.luster_to(1.15),
                  chromatistes.face(look),
                  m.LaggedStart(*(bar.animate(run_time=0.4).set_stroke(J[c])
                                  for bar, c in zip(pigments, chroma.CHROMATISTES, strict=True)),
                                lag_ratio=0.15, run_time=1.0),
                  # a glide under 2 u is planned "smooth": the stroke grows at the same rate
                  m.AnimationGroup(chromatistes.walk_to(p(-312.6 - glide, 150.4), speed=0.9,
                                                        turn=False),
                                   m.Create(dab, run_time=glide / 0.9, rate_func=m.smooth)),
                  # (the luster on "variously" alone: the cue "variously reported" ran through
                  # the word "reported—having", so the turn, begun on "having", took the luster
                  # over early in its rise, and the rest landed at the turn's end)
                  cues=("Some private individual", "variously",
                        "having casually discovered", "the simpler colors",
                        "a rudimentary method of painting"))
        t = self.word_time("simpler colors")
        self.sting("st_color", hit_at=t)  # sound.md S08: color discovered
        self.bed("bed_color", fade=2, at=t)  # the crossfade from bed_plane

        # shot 9: the painting, in the book's order. He paints from a spot between the house's
        # south-west corner and the row, 0.4 u clear of the corner (at the script's (-310.0,
        # 146.6) his glow lay on the wall).
        spot = p(-310.3, 146.3)
        self.line("s08.008b",
                  paint_house,
                  # (a 170 deg turn, 5.4 u, a 40 deg turn: 4.4 s, done 0.4 s before "himself";
                  # a paint begun during the walk would take the figure over and stop it)
                  m.AnimationGroup(chromatistes.walk_to(spot, speed=3.0, end_heading=SOUTH),
                                   m.LaggedStart(*paint_slaves, lag_ratio=0.15)),
                  paint_father,
                  m.LaggedStart(*paint_sons, lag_ratio=0.2),
                  m.LaggedStart(*paint_grandsons, lag_ratio=0.2),
                  paint_self,
                  cues=("first his house", "then his slaves", "his Father", "his Sons",
                        "Grandsons", "himself"), pause=0)
        self.beat(1.5, chromatistes.look_to(luster=1.15, eye=1.2))

        # shot 10: commended to all; neighbors glide in from the edges and stand off
        moves = [  # (figure, start, target), each entering already heading its way
            ("square", p(-316.3, 155.6), p(-316.5, 147.8)),
            ("tradesman", p(-315.6, 141.2), p(-317.0, 145.4)),
            ("woman_n", p(-303.0, 140.8), p(-303.0, 143.4)),
            ("hexagon", p(-292.4, 146.0), p(-299.6, 146.0)),
            ("woman_w", p(-292.4, 150.5), p(-298.8, 150.5)),
        ]
        neighbors: list[fg.Figure] = []
        entries = []
        family_c = p(-309.6, 145.0)
        for kind, a, b in moves:
            h = float(np.arctan2(b[1] - a[1], b[0] - a[0]))
            face = float(np.arctan2(family_c[1] - b[1], family_c[0] - b[0]))
            if kind.startswith("woman"):
                f = fg.Woman(heading=h).move_to(a)
                walk = f.walk_to(b, speed=fg.HURRY, sway=None, end_heading=face)
            else:
                f = fg.make(kind, heading=h).move_to(a)
                walk = f.walk_to(b, speed=fg.HURRY, end_heading=face)
            neighbors.append(f)
            sway = [f.swaying("tick")] if isinstance(f, fg.Woman) else []
            entries.append(m.AnimationGroup(*sway, f.appear(run_time=0.5),
                                            m.Succession(walk, f.eye_to(1.2, run_time=0.5))))
        self.line("s08.009",
                  m.AnimationGroup(self.zoom(34.0, p(-308, 149.6), run_time=2.4), *entries),
                  cues=("The convenience",))

        name = st.text("Chromatistes", 36, italic=True)
        name.move_to(spot + p(1.05 + name.width / 2, -0.25))
        backs = []
        for f in neighbors:
            d = f.centroid() - spot
            q = f.centroid() + 0.3 * d / np.linalg.norm(d)
            if isinstance(f, fg.Woman):
                backs.append(f.walk_to(q, speed=fg.STROLL, turn=False, sway=None))
            else:
                backs.append(f.walk_to(q, speed=fg.STROLL, turn=False))
        self.line("s08.010",
                  m.Succession(m.FadeIn(name, run_time=0.5), m.Wait(3.0),
                               m.FadeOut(name, run_time=0.5)),
                  chromatistes.turn_by(2 * np.pi),
                  m.AnimationGroup(*(n.face(chromatistes) for n in neighbors)),
                  m.AnimationGroup(*backs),
                  cues=("Wherever Chromatistes", "his variegated frame", "excited attention",
                        "attracted respect"))

    # ── shots 11 and 12: read at a glance; the crowd makes way (s08.011, s08.012) ─────────
    def set_lanes(self) -> None:
        """Set G (two lanes, two strips), widened north over a crowd of Isosceles (Set H)."""
        self.clear_shot()
        self.shot(p(0, 0.4), st.ROOM)
        divider = st.dashed(p(-7.2, 1.62), p(7.2, 1.62))
        divider.set_z_index(st.Z.UNDER)
        # The upper lane sits 1 u west of the lower, so that after feeling the gray Pentagon
        # the gray Square can step back to (-1.0, 3.0), 1.3 u clear of Chromatistes's way north
        # in s08.012: there his strip is again a gray peak (the Pentagon 1.8 u off, 27 % of his
        # view) that he has to reason about, not the saturated bar of a figure 0.3 u away.
        gray_square = fg.make("square", heading=WEST).move_to(p(0.4, 3.0))
        gray_pentagon = fg.make("pentagon", heading=EAST).move_to(p(-3.2, 3.0))
        soldier = fg.make("soldier", heading=WEST).move_to(p(1.4, 0.3))
        chromatistes = fg.character("chromatistes", heading=EAST).move_to(p(-2.2, 0.3))
        crowd = fg.Crowd.random(30, area=(-2.2, 5.0, 3.6, 20.0),
                                mix={"soldier": 0.7, "workman": 0.3}, seed=12)
        _untangle(crowd.members)  # two pairs of needles crossed as placed (library_issues)
        self.add(divider, gray_square, gray_pentagon, soldier, chromatistes, crowd)
        upper = self.sight(gray_square, world=[gray_pentagon], fog=sight.FOG_STREET,
                           label="a Square's view", row=1)
        lower = self.sight(soldier, world=[chromatistes], fog=sight.FOG_STREET,
                           label="a Soldier's view")
        guess = gray_pentagon.hypothetical()
        reasoning = m.AnimationGroup(
            gray_pentagon.turn_by(np.pi),
            m.Succession(m.FadeIn(guess, run_time=0.25), m.FadeOut(guess, run_time=0.25),
                         m.FadeIn(guess, run_time=0.25), m.FadeOut(guess, run_time=0.25)),
            m.Succession(gray_square.eye_to(0.7), gray_square.eye_to(1.0)))
        self.line("s08.011",
                  m.AnimationGroup(upper.show(), lower.show()),
                  m.Succession(gray_square.feel(gray_pentagon, sound=False),
                               gray_square.walk_to(p(-1.0, 3.0), turn=False, speed=fg.STROLL)),
                  chromatistes.turn_by(np.pi),
                  m.Succession(chromatistes.turn_by(-np.pi),
                               chromatistes.walk_to(p(-0.3, 0.3), turn=False),
                               chromatistes.turn_by(2 * np.pi / 5)),
                  reasoning,
                  cues=("No one now needed", "“feel” him", "no one mistook his front for his back",
                        "all his movements were readily ascertained",
                        "strain on their powers of calculation"), pause=0)
        self.beat(0.45, self.unsight())

        # shot 12: no cut (one sentence); the frame widens north over the crowd, and the crowd
        # parts before him along his whole lane: each Isosceles in his way glides sideways
        # just before he comes near (the script's three make_way circles left needles across
        # his body between them and at the lane's end)
        lane_x = 0.8
        path = [p(lane_x, 4.6), p(lane_x, 16.2)]
        ts, cs = _path_poses(chromatistes.centroid(), chromatistes.heading, path)
        moves = _parting(crowd.members, ts, cs, lane_x)
        parting = [m.Succession(m.Wait(start),
                                crowd.members[k].animate(run_time=0.8).shift(p(dx, 0)))
                   for k, (dx, start) in sorted(moves.items())]
        # the three of them nearest (lane_x, 6.0) close the lane again once he has passed
        near = sorted((k for k in moves if crowd.members[k].centroid()[1] < 7.5),
                      key=lambda k: float(np.linalg.norm(
                          (crowd.members[k].centroid() - p(lane_x, 6.0))[:2])))
        blockers = [crowd.members[k] for k in near[:3]]
        homes = [f.centroid() for f in blockers]
        t_walk = self.predict("s08.012", "no one jostled him")
        t_call = self.predict("s08.012", "we colorless Squares and Pentagons")
        closing_in = []
        for f, h in zip(blockers, homes, strict=True):
            top = float(f.vertices()[:, 1].max())
            clear = next((t for t, c in zip(ts, cs) if c[1] > top + 0.9), ts[-1])
            closing_in.append(m.Succession(m.Wait(max(0.0, t_walk + float(clear) - t_call)),
                                           f.walk_to(h, turn=False)))
        passing = m.AnimationGroup(
            m.FadeOut(divider, run_time=1.5),
            self.zoom(st.STREET, p(0, 9.0), run_time=3.0),
            chromatistes.walk(path),
            *parting)
        following = m.AnimationGroup(
            gray_square.walk_to(p(0.3, 4.2)), gray_pentagon.walk_to(p(-0.9, 4.3)), *closing_in)
        calling = m.Succession(_wide_rings(gray_square), m.Wait(0.4), _wide_rings(gray_square),
                               m.Wait(0.4), _wide_rings(gray_pentagon))
        aside = []
        for s, h in zip(blockers, homes, strict=True):
            side = 1.0 if h[0] >= lane_x else -1.0
            aside.append(s.walk_to(h + p(0.5 * side, 0), turn=False, speed=fg.STROLL))
        self.line("s08.012", passing, following, calling,
                  m.AnimationGroup(*aside) if aside else m.Wait(0.8),
                  cues=("no one jostled him", "we colorless Squares and Pentagons",
                        "proclaim our individuality", "ignorant Isosceles"))

    # ── shots 13 to 16: like wildfire, the town map (s08.013 to s08.017) ─────────────────
    def set_map(self) -> None:
        """Set I: the whole city as plan paths at TOWN (its blocks for CITY), the people as dots
        taking color as a front runs out from Chromatistes's house, with § 8's calendar."""
        self.clear_shot()
        origin = p(-306, 152)
        self.shot(origin, st.TOWN)
        plan = world.TOWN.build(world.Town.CITY, detail="plan", skip=("chromatistes_house",))
        blocks = world.TOWN.build(world.Town.CITY, detail="blocks")
        house = world.TOWN.building("chromatistes_house")
        # the stand-ins the magnifiers look at: H1 in the district, H2 among the nobles. Each
        # group fits inside its lens whole (a lens clips its copy at its rim): H1, a ring of
        # five 1.25 u round the Pentagon, under a zoom of 6.5 (1.85 u seen); H2, the
        # attendants 1.05 u either side of the Dodecagon, under 8 (1.48 u seen).
        h1c, h2c = p(-315, 162), p(-351, 120)
        zoom1, zoom2 = 6.5, 8.0
        h1_pent = fg.make("pentagon", heading=SOUTH, lite=True).move_to(h1c)
        ring5 = [1.25 * np.array([np.cos(a), np.sin(a), 0.0])
                 for a in NORTH + 2 * np.pi * np.arange(5) / 5]
        h1_rest = [fg.make(kind, heading=float(np.arctan2(-d[1], -d[0])), lite=True)
                   .move_to(h1c + d) for kind, d in zip(
                       ("square", "tradesman", "square", "square", "tradesman"), ring5,
                       strict=True)]
        h2 = [fg.make("polygon:12", heading=SOUTH, lite=True).move_to(h2c),
              fg.make("soldier", heading=NORTH, lite=True).move_to(h2c + p(-1.05, -0.25)),
              fg.make("soldier", heading=NORTH, lite=True).move_to(h2c + p(1.05, -0.25))]
        h1 = [h1_pent, *h1_rest]
        pts, kinds = _street_people(seed=8, avoid=[
            _box([f.centroid() for f in h1], 2.6), _box([f.centroid() for f in h2], 2.6)])
        populace = chroma.Populace.from_points(pts, None, kinds=kinds, px=3.0, opacity=0.8,
                                               seed=8)
        r = m.ValueTracker(0.0)
        populace.front(origin, r, delays={"pentagon": 18.0, "noble_high": 1e9})
        self.add(plan, house, populace, *h1, *h2, r)
        # the calendar: readouts in the screen layer's top left, 0.6 u from both edges, each a
        # live member brought up and down by procedures (the frame moves under them)
        # (each on a patch of the ground's own color, as the strip's backing is: the plan's
        # lines stop short of the words, so no line crosses them)
        calendar = []
        for txt in ("a week", "a month or two", "a year", "two generations"):
            rd = dg.readout(txt, p(0, 0), shot=cards.SCREEN)
            base = float(rd.submobjects[0].get_bottom()[1])
            rd.shift(p(-cards.SCREEN.width / 2 + 0.6 - float(rd.get_left()[0]), 3.10 - base))
            rd.set_z_index(st.Z.HUD)
            patch = m.Rectangle(width=rd.width + 0.5, height=0.62, stroke_width=0)
            patch.set_fill(st.GROUND, opacity=1.0).move_to(rd.get_center())
            patch.set_z_index(st.Z.STRIP_BACK)
            item = m.VGroup(patch, rd)
            item.set_opacity(0.0)
            calendar.append(item)
        self.add_to_screen(*calendar, live=True)
        lens = dg.magnifier(fg.Crowd([_lens_copy(h1_pent, painted=False, zoom=zoom1),
                                      *(_lens_copy(f, painted=True, zoom=zoom1)
                                        for f in h1_rest)]),
                            center=h1c, zoom=zoom1, radius=12.0, at=p(-262, 176))
        lens2 = dg.magnifier(fg.Crowd([_lens_copy(f, painted=True, zoom=zoom2) for f in h2]),
                             center=h2c, zoom=zoom2, radius=12.0, at=p(-258, 125))

        self.line("s08.013",
                  m.AnimationGroup(r.animate(run_time=1.5).set_value(6.0),
                                   chroma.paint_building(house, CHROMA5)),
                  cues=("spread like wildfire",))
        self.line("s08.014",
                  m.AnimationGroup(r.animate(run_time=4.0).set_value(26.0),
                                   _fade_live(calendar[0], 0.0, 1.0),
                                   m.Succession(m.Wait(1.5), m.AnimationGroup(
                                       *(chroma.paint(f) for f in h1_rest)))),
                  m.FadeIn(lens),
                  cues=("Before a week was over", "the more conservative Pentagons"))
        self.line("s08.015",
                  m.AnimationGroup(r.animate(run_time=3.0).set_value(70.0),
                                   _fade_live(calendar[0], 1.0, 0.0),
                                   _fade_live(calendar[1], 0.0, 1.0),
                                   m.Succession(m.Wait(2.0), m.AnimationGroup(
                                       *(chroma.paint(f) for f in h2))),
                                   m.Succession(m.Wait(2.7), chroma.paint(h1_pent))),
                  m.Succession(m.FadeOut(lens, run_time=0.5), m.FadeIn(lens2, run_time=0.5)),
                  cues=("A month or two", "the Dodecagons"))
        self.line("s08.016",
                  m.AnimationGroup(self.zoom(400.0, p(-200, 40), run_time=4.0),
                                   r.animate(run_time=4.0).set_value(520.0),
                                   m.FadeOut(lens2, run_time=0.8),
                                   _fade_live(calendar[1], 1.0, 0.0),
                                   _fade_live(calendar[2], 0.0, 1.0),
                                   m.Succession(m.Wait(1.6), m.AnimationGroup(
                                       m.FadeOut(plan, run_time=1.5),
                                       m.FadeIn(blocks, run_time=1.5)))),
                  populace.pulse("noble_high"),
                  cues=("A year had not elapsed", "the very highest of the Nobility"))
        self.line("s08.017",
                  m.AnimationGroup(self.zoom(st.CITY, p(-100, -50), run_time=4.0),
                                   r.animate(run_time=4.0).set_value(2000.0)),
                  m.AnimationGroup(populace.release("noble_high", run_time=1.5),
                                   _fade_live(calendar[2], 1.0, 0.0),
                                   _fade_live(calendar[3], 0.0, 1.0)),
                  populace.dim_except({"woman", "priest"}, 0.35, run_time=1.5),
                  cues=("surrounding regions", "within two generations",
                        "except the Women and the Priests"), pause=0)
        self.beat(1.2, _fade_live(calendar[3], 1.0, 0.0))

    # ── shots 17 to 22: Nature's barrier; the sophism; one side, no sides; the limit ──────
    def set_barrier(self) -> None:
        """Set J (the place where the color stops, diagram space), widened over the converted
        all round (Set K)."""
        self.clear_shot()
        self.shot(p(-0.2, 0.6), st.ROOM)
        o = p(-0.5, 0.4)
        woman = fg.Woman(heading=EAST).move_to(p(-1.5, 0.4))
        priest = fg.make("priest", heading=WEST).move_to(p(0.5, 0.4))
        kinds = ["tradesman", "square", "pentagon", "hexagon"]
        angles = [157.5, 112.5, 67.5, 22.5, 202.5, 247.5, 292.5, 337.5]
        ring: list[fg.Figure] = []
        for i, a in enumerate(angles):
            q = o + p(5.0 * np.cos(a * DEG), 3.2 * np.sin(a * DEG))
            h_in = float(np.arctan2(o[1] - q[1], o[0] - q[0]))
            ring.append(chroma.painted(fg.make(kinds[i % 4], heading=h_in)).move_to(q))
        # beyond the frame, the gray people the sophism will reach (a few Women and Priests)
        mix = ["tradesman", "square", "pentagon", "hexagon", "soldier", "workman", "tradesman",
               "square", "woman", "pentagon", "hexagon", "priest", "soldier", "square"]
        rng = np.random.default_rng(18)
        outer: list[fg.Figure] = []
        for k, q in enumerate(_ring_points(52, o, 8.4, 14.0, seed=18)):
            kind = mix[k % len(mix)]
            h = float(rng.uniform(-np.pi, np.pi))
            f = fg.Woman(heading=h, lite=True) if kind == "woman" else fg.make(kind, heading=h,
                                                                               lite=True)
            outer.append(f.move_to(q))
        barrier = dg.dashed_circle(o, 2.0)
        barrier.set_z_index(st.Z.UNDER)
        self.add(woman, priest, *ring, *outer)

        stops = [f.walk_to(o + 2.7 * (f.centroid() - o) / np.linalg.norm((f.centroid() - o)[:2]))
                 for f in ring]
        self.line("s08.018", m.Create(barrier, run_time=1.5), m.AnimationGroup(*stops),
                  cues=("Nature herself appeared to erect a barrier",
                        "plead against extending the innovation"))

        # shot 18: many sides, many colors; the slogan
        row_x = (-5.0, -2.2, 0.6, 3.4)
        row = ring[:4]
        sides = ring[4:]  # from the ring's lower left, lower left, lower right, lower right
        # The other four withdraw to the frame's sides, below the row (the script's (-6.4, 3.0)
        # put a Tradesman beside the row's Tradesman, as if a fifth of the row), each inside
        # this ROOM frame and either wholly inside or wholly outside s08.023's 12 u frame
        side_to = (p(-6.1, 1.2), p(-6.1, -2.75), p(6.1, -2.75), p(6.1, 1.2))
        moves = [f.walk_to(p(x, 3.3), speed=fg.HURRY, end_heading=SOUTH)
                 for f, x in zip(row, row_x, strict=True)]
        moves += [f.walk_to(q, speed=fg.HURRY) for f, q in zip(sides, side_to, strict=True)]
        counters, marks = [], []
        for kind, x, n in zip(kinds, row_x, (3, 4, 5, 6), strict=True):
            ghost = fg.make(kind, heading=SOUTH).move_to(p(x, 3.3))  # the pose it walks to
            marks.append(dg.equal_marks(ghost.vertices(), count=1))
            counters.append(dg.counter(n, p(x, 4.1), align="center"))
        self.line("s08.019", m.AnimationGroup(*moves),
                  m.LaggedStart(*(m.AnimationGroup(m.FadeIn(c), m.FadeIn(mk))
                                  for c, mk in zip(counters, marks, strict=True)), lag_ratio=0.2),
                  cues=("Many-sidedness", "a pretext for the Innovators"))
        slogan = cards.quotation("“Distinction of sides is intended by Nature to imply "
                                 "distinction of colors”", chars=40).move_to(p(-0.3, -2.35))
        self.line("s08.020a",
                  m.AnimationGroup(m.FadeIn(slogan),
                                   m.LaggedStart(*(f.speak() for f in row), lag_ratio=0.4)),
                  cues=("Distinction of sides",), speaker=None)

        # shot 19: from mouth to mouth; the frame widens, then whole streets turn color. The
        # spread paints each figure when its front (10 u/s from the row) reaches the figure's
        # center; each speaks then, in its first color, with rings that read at 28 u (the
        # spread's own speak=True rings, at 0.30 and 1.5 px, vanish at this width)
        origin = p(-0.8, 3.3)
        wide = st.Shot(28.0)
        passed_on = m.AnimationGroup(*(
            m.Succession(m.Wait(float(np.linalg.norm((f.centroid() - origin)[:2])) / 10.0),
                         _wide_rings(f, color=chroma.colors_for(f)[0], reach=1.2, shot=wide))
            for f in outer if f.kind not in ("woman", "priest")))
        self.line("s08.020b",
                  m.Succession(m.Wait(0.75), m.FadeOut(slogan, run_time=0.6)),
                  self.zoom(28.0, o, run_time=2.4),
                  m.LaggedStart(*(_wide_rings(f, color=f.side_colors()[0], reach=1.2, shot=wide)
                                  for f in row), lag_ratio=0.15),
                  m.AnimationGroup(chroma.spread(outer, origin=origin, speed=10.0), passed_on),
                  cues=("—such", "which in those days", "flew from mouth to mouth",
                        "converting whole towns"))

        # shot 20: one side, no sides
        self.line("s08.021",
                  m.AnimationGroup(self.zoom(7.0, p(-0.5, 0.45), run_time=3.0),
                                   m.FadeOut(barrier, run_time=1.5)),
                  cues=("But manifestly",))
        ends = woman.vertices()
        one = dg.equal_marks([ends[0], ends[-1]], count=1, closed=False)
        count = dg.counter(1, p(-1.5, 1.05), align="center")
        self.line("s08.022", m.AnimationGroup(m.FadeIn(one), m.FadeIn(count)),
                  count.count_to(0, run_time=0.3),
                  cues=("only one side", "sides"))

        # shot 21: the limit the Priests refuse. One polygon in the scene before the line (so
        # the zoom restrokes it); a procedure gives it each doubling's sides and colors, the
        # colors running together into one muddy hue as the sides grow finer than the eye.
        lc = p(2.1, 0.4)
        jewels = list(J.values())
        mud = np.mean([c.to_rgb() for c in jewels], axis=0)
        versions = []
        for k in range(10):
            f_mud = float(np.clip((k - 3) / 4.0, 0.0, 1.0))  # 48 sides distinct, 768 one hue
            cols = [m.ManimColor.from_rgb((1 - f_mud) * np.array(c.to_rgb()) + f_mud * mud)
                    for c in jewels]
            versions.append((cycled(6 * 2 ** k, R=0.52, colors=cols, center=lc), cols))
        limit = versions[0][0]
        leaves = list(limit.submobjects)  # six glows, then six edges
        for leaf in leaves:
            leaf.set_stroke(opacity=0.0)
        self.add(limit)

        def double(_: m.Mobject, a: float) -> None:
            k = min(9, int(a * 9 + 1e-6))
            src, cols = versions[k]
            for j, (dst, leaf) in enumerate(zip(leaves, src.submobjects, strict=True)):
                dst.set_points(leaf.points)
                dst.set_stroke(cols[j % 6], opacity=0.10 if j < 6 else 1.0)

        n = dg.counter(6, p(2.1, -0.45), align="center")
        shown = m.AnimationGroup(*(leaf.animate(run_time=0.8).set_stroke(opacity=0.10 if j < 6
                                                                          else 1.0)
                                   for j, leaf in enumerate(leaves)))
        doubling = m.AnimationGroup(
            m.UpdateFromAlphaFunc(limit, double, run_time=1.8, rate_func=m.linear),
            m.Succession(*(n.count_to(6 * 2 ** (k + 1), run_time=0.2) for k in range(9))))
        self.line("s08.023",
                  priest.luster_to(1.15),
                  m.AnimationGroup(shown, m.FadeIn(n),
                                   m.FadeOut(one, run_time=0.6), m.FadeOut(count, run_time=0.6)),
                  doubling,
                  # (x -6.8 to 5.2: the withdrawn figure at (-6.1, 1.2) wholly inside, those at
                  # x 6.1 and y -2.75 wholly outside; the row and its counters in the top)
                  self.zoom(12.0, p(-0.8, 1.25), run_time=2.0),
                  cues=("really and truly Circles", "mere high-class Polygons",
                        "an infinitely large number", "infinitesimally small sides"))
        rim = m.Circle(radius=0.52).rotate(np.pi).move_to(priest.centroid())
        rim.set_fill(opacity=0).set_stroke(st.EYE, width=st.shot().sw(5.0), opacity=1.0)
        rim.set_z_index(st.Z.OVER)
        self.line("s08.024",
                  priest.speak(),
                  m.ShowPassingFlash(rim, time_width=0.15, run_time=2.0),
                  m.FadeOut(limit, n),
                  cues=("boasting", "a perimeter of one line", "a Circumference"))
        self.line("s08.025",
                  m.AnimationGroup(woman.turn_to(SOUTH), priest.turn_to(SOUTH)),
                  cues=("could see no force",))

        # shot 22: no cut (one sentence); pure from paint, through the converted all round
        converted = fg.Crowd([*ring, *outer])
        self.line("s08.026",
                  m.AnimationGroup(self.zoom(28.0, p(-0.5, -1.0), run_time=3.0),
                                   converted.mill(8.5, reach=1.2, seed=21),
                                   *(m.FadeOut(x, run_time=1.0) for x in (*counters, *marks))),
                  m.AnimationGroup(woman.walk_to(p(-1.5, -4.0), sway="tick"),
                                   priest.walk_to(p(0.5, -2.6), speed=fg.STROLL)),
                  cues=("succumbed to the fascinations", "the Priests and the Women alone"))

    # ── shots 23 and 24: the glorious childhood of Art; living implied seeing ─────────────
    def set_market(self) -> None:
        """Set L: the Market Place at STREET, a festival in color round three children."""
        self.clear_shot()
        self.shot(p(-300, -40), st.STREET)
        town = world.TOWN.build((-340, -70, -260, -10), detail="plan")
        boy = chroma.painted(fg.make("hexagon", R=0.40, heading=SOUTH)).move_to(p(-303.0, -41.0))
        boy2 = chroma.painted(fg.make("pentagon", R=0.40, heading=SOUTH)).move_to(
            p(-301.6, -41.0))
        girl = fg.Woman(0.75, heading=NORTH).move_to(p(-302.3, -39.8))
        children = [boy, boy2, girl]
        paths = [[p(-303.0, -42.0), p(-304.0, -42.0), p(-304.0, -41.0), p(-303.0, -41.0)],
                 [p(-301.6, -42.0), p(-300.6, -42.0), p(-300.6, -41.0), p(-301.6, -41.0)],
                 [p(-302.3, -38.8), p(-301.3, -38.8), p(-301.3, -39.8), p(-302.3, -39.8)]]
        flower = Flower(p(-305.0, -40.75))
        pairs = [((-307.6, -42.3), (-306.4, -42.3), "square", "pentagon"),
                 ((-298.8, -42.4), (-297.6, -42.4), "hexagon", "tradesman"),
                 ((-308.4, -39.6), (-307.2, -39.6), "pentagon", "hexagon"),
                 ((-297.4, -39.6), (-296.2, -39.6), "tradesman", "square")]
        couples: list[fg.Figure] = []
        for a, b, ka, kb in pairs:
            couples.append(chroma.painted(fg.make(ka, heading=EAST)).move_to(p(*a)))
            couples.append(chroma.painted(fg.make(kb, heading=WEST)).move_to(p(*b)))
        keep_clear = m.Rectangle(width=15.0, height=8.6).move_to(p(-302.5, -39.0))
        festival = fg.Crowd.random(30, area=(-312, -48, -288, -32), seed=31,
                                   avoid=[keep_clear])
        crowd = fg.Crowd([f if f.kind in ("woman", "priest") else chroma.painted(f)
                          for f in festival.members])
        self.add(town, flower, crowd, *couples, *children)
        women = [f for f in crowd.members if isinstance(f, fg.Woman)]
        self.line("s08.027a",
                  m.AnimationGroup(*(w.swaying("tick", seed=k) for k, w in enumerate(women)),
                                   m.Succession(m.Wait(0.1), crowd.mill(9.9, reach=1.0, seed=31)),
                                   *(c.walk(path, speed=fg.STROLL)
                                     for c, path in zip(children, paths, strict=True))),
                  m.AnimationGroup(*(f.turn_by(2 * np.pi, speed=2 * np.pi / 8.0) for f in couples)),
                  self.zoom(st.ROOM, p(-302.6, -40.6), run_time=2.2),
                  cues=("Immoral, licentious", "call them by what names you will",
                        "the glorious childhood of Art"))
        self.line("s08.027b", m.AnimationGroup(girl.swaying("tick"), boy.grow(1.1, run_time=1.5)),
                  flower.open(0.35, run_time=1.5),
                  cues=("never ripened into manhood", "the blossom of youth"))

        # shot 24: the strip from the boy's eye, the festival as a band of moving hues
        quote = cards.quotation("To live was then in itself a delight, because living implied "
                                "seeing.", lines=["To live was then in itself a delight,",
                                                  "because living implied seeing."])
        quote.move_to(p(-302.6, -37.6))
        strip = self.sight(boy, fog=sight.FOG_STREET, label="the boy's view")
        # He faces east (his walk ended so) and turns slowly clockwise through 45 deg to the
        # south-east, the most colored view he has (the pentagon boy, the eastern couples, and
        # the crowd behind them); turned on to the south, the band thinned to a few hues.
        self.line("s08.028", m.AnimationGroup(strip.show(), m.FadeIn(quote)),
                  boy.turn_by(-np.pi / 4, speed=fg.TURN / 4),
                  cues=("To live was then", "living implied seeing"), pause=0)
        self.beat(0.45, self.unsight(), m.FadeOut(quote, run_time=0.45))

    # ── shots 25 and 26: a small party; a theater; a distracted actor (s08.029, s08.030) ──
    def set_theater(self) -> None:
        """Sets M and N: the Theater (−558, 124), its foyer, its audience, and its stage."""
        self.clear_shot()
        self.shot(p(-558, 117.4), st.ROOM)
        theater = world.building("theater", p(-558, 124), R=10)
        spots = [(-559.5, 116.2, "square"), (-558.4, 116.9, "pentagon"), (-557.2, 116.3, "square"),
                 (-556.2, 117.1, "tradesman"), (-560.3, 117.2, "woman")]
        mid = p(-558.3, 116.7)
        party: list[fg.Figure] = []
        for x, y, kind in spots:
            h = float(np.arctan2(mid[1] - y, mid[0] - x))
            if kind == "woman":
                party.append(fg.Woman(heading=h).move_to(p(x, y)))
            else:
                party.append(chroma.painted(fg.make(kind, heading=h)).move_to(p(x, y)))
        rng = np.random.default_rng(29)
        paintable = ["square", "pentagon", "hexagon", "tradesman"]
        women = set(rng.choice(np.arange(9, 45), size=11, replace=False).tolist())
        audience: list[fg.Figure] = []
        for k in range(45):
            row, col = divmod(k, 9)
            q = p(-558.0 + 1.15 * (col - 4), 121.5 + 1.4 * row)
            if row == 4 and col == 4:  # the front row, nearest the stage
                audience.append(fg.make("priest", heading=NORTH, lite=True).move_to(q))
            elif k in women:
                audience.append(fg.Woman(heading=NORTH, lite=True).move_to(q))
            else:
                kind = paintable[int(rng.integers(len(paintable)))]
                audience.append(chroma.painted(fg.make(kind, heading=NORTH, lite=True)).move_to(q))
        house = fg.Crowd(audience)
        actor = chroma.painted(fg.make("pentagon", heading=SOUTH)).move_to(p(-558, 130.0))
        self.add(theater, house, actor, *party)
        # The actor sees the house over the stage edge: that line is the plan's mark of the
        # stage, not a wall, and in the strip's world it hid the whole audience behind one
        # gray line (the band of hues never showed). The walls and jambs stay seen.
        strip = self.sight(actor, world=[*audience, *party, theater[0], theater[1]],
                           fog=sight.FOG_STREET, label="the actor's view")
        swayers = [f for f in (*party, *audience) if isinstance(f, fg.Woman)]
        # The frame rises over the audience to HOUSE width at (-558, 126.4) (the script's pan
        # to ROOM at (-558, 127.2) left the third row half under the strip's top edge and its
        # label): rows one to four stand above the strip-safe line (y 122.27), the fifth wholly
        # under the backing. The strip shows the house as a band of hues for 1.4 s before the
        # actor turns half away and his eye dims.
        self.line("s08.029",
                  m.AnimationGroup(*(w.swaying("tick", seed=k) for k, w in enumerate(swayers)),
                                   *(f.turn_by((np.pi / 2) * (1 if k % 2 else -1))
                                     for k, f in enumerate(party))),
                  m.AnimationGroup(self.zoom(st.HOUSE, p(-558, 126.4), run_time=3.5),
                                   house.mill(8.0, reach=0.25, seed=29)),
                  m.AnimationGroup(strip.show(), m.Succession(m.Wait(1.4), actor.turn_by(1.8),
                                                              actor.eye_to(0.55))),
                  cues=("Even at a small party", "the richly varied hues", "too distracting"))
        self.line("s08.030",
                  m.AnimationGroup(self.unsight(), self.zoom(36.0, p(-558, 124), run_time=4.0)),
                  cues=("but most ravishing of all",))

    # ── shots 27 to 31: the military review (s08.031 to s08.034b) ────────────────────────
    def set_review(self) -> None:
        """Set O: the review field F = (160, −470), south of the barracks; one sentence, moved
        by pans and zooms."""
        self.clear_shot()
        self.shot(p(160, -471.0), st.STREET)
        rank = [chroma.painted(fg.make("soldier", heading=NORTH, lite=True)).move_to(p(x, -468.0))
                for x in range(145, 176)]
        circle = fg.make("priest", heading=NORTH, title="the Circle").move_to(p(160, -473.0))
        baton = world.prop("baton", p(160.75, -473.0))
        crown = world.prop("crown", p(159.25, -473.0))
        militia = fg.Crowd([chroma.painted(fg.make("tradesman", heading=EAST, lite=True))
                            .move_to(p(x, y)) for x in (138.0, 139.0, 140.0, 141.0, 142.0)
                            for y in (-466.0, -465.0, -464.0)])
        artillery = [chroma.painted(fg.make("square", heading=NORTH, lite=True)).move_to(p(x, y))
                     for y in (-465.4, -463.8) for x in (178.2, 179.8, 181.4)]
        guns = [world.prop("gun", p(x, -467.2)) for x in (178.2, 179.8, 181.4)]
        past = world.TOWN.building("chromatistes_house")  # far off: painted for shot 32
        self.add(*rank, militia, *artillery, *guns, circle, baton, crown, past)
        count = dg.counter(0, p(0, 0), shot=cards.SCREEN)
        count.shift(p(-cards.SCREEN.width / 2 + 0.6 - float(count.get_left()[0]),
                      4.0 - 0.6 - float(count.get_top()[1])))
        count.set_opacity(0.0)
        self.add_to_screen(count)
        strip = self.sight(circle, fog=sight.FOG_STREET, label="the Circle's view")
        self.line("s08.031",
                  strip.show(),
                  m.AnimationGroup(_fade_live(count, 0.0, 1.0, 0.4),
                                   count.count_to(20000, run_time=2.5)),
                  m.LaggedStart(*(s.turn_by(np.pi) for s in rank), lag_ratio=0.03),
                  circle.eye_to(1.15),
                  cues=("The sight of a line of battle", "twenty thousand Isosceles",
                        "suddenly facing about", "the orange and purple"))

        # shot 28: the militia, then the artillery spinning by their vermilion guns. The pans
        # run at y -466.5 (the script's -469.5 put the militia and the battery in the top
        # third over an empty field): the line of battle just below the middle, the militia
        # and the battery above it. The line's extension east of the battery (shot 29) stands
        # before the pan east finds it: added now, with the frame at x 145 to 175, it is out of
        # view and out of the Circle's 120° field (added before s08.033, inside the frame the
        # pan leaves, it came in all at once).
        east = [chroma.painted(fg.make("soldier", heading=SOUTH, lite=True)).move_to(p(x, -468.0))
                for x in (176, *range(183, 191))]
        self.add(*east)
        self.line("s08.032",
                  m.AnimationGroup(self.unsight(), _fade_live(count, 1.0, 0.0, 0.5),
                                   self.pan(p(140, -466.5), run_time=3.3),
                                   militia.drift(np.array([fg.MARCH, 0, 0]), 2.0)),
                  self.pan(p(180, -466.5), run_time=6.0),
                  m.AnimationGroup(*(sq.turn_by(3 * np.pi, speed=np.pi) for sq in artillery)),
                  cues=("the militia of the Equilateral Triangles", "the mauve, ultramarine",
                        "rapidly rotating"))
        self.remove_from_screen(count)

        # shot 29: the frame widens over the whole review; the officers career across it. The
        # line's extension leaves a gap where the battery stands (the script's x 176 to 190 ran
        # the line through the guns at y -467.2); its western part, added now, lies outside the
        # frame at x 165 to 195. The officers from the east start at x 197, past its edge, and
        # walk in (from x 194 two of them appeared inside it).
        more = [chroma.painted(fg.make("soldier", heading=SOUTH, lite=True)).move_to(p(x, -468.0))
                for x in range(130, 145)]
        routes = [("pentagon", [(127, -453.5), (194, -453.5)]),
                  ("hexagon", [(197, -460.5), (127, -460.5)]),
                  ("pentagon", [(127, -457.0), (143, -457.0), (157, -464.0), (174, -464.0)]),
                  ("hexagon", [(127, -476.5), (194, -476.5)]),
                  ("hexagon", [(197, -470.6), (172, -470.6), (172, -486.0)]),
                  ("pentagon", [(150, -486.0), (150, -472.0), (127, -472.0)])]
        officers, dashes = [], []
        for kind, route in routes:
            a, b = p(*route[0]), p(*route[1])
            f = chroma.painted(fg.make(kind, heading=float(np.arctan2(b[1] - a[1], b[0] - a[0]))))
            officers.append(f.move_to(a))
            dashes.append(f.walk([p(*q) for q in route[1:]], speed=6.0))
        self.add(*more, *officers)
        self.line("s08.033",
                  m.AnimationGroup(self.zoom(60.0, p(160, -468), run_time=2.4), *dashes),
                  cues=("the dashing and flashing",))

        # shot 30: the frame closes x4 on the Circle; his strip, one blazing band
        strip = self.sight(circle, fog=sight.FOG_STREET, label="the Circle's view")
        self.line("s08.034a",
                  m.AnimationGroup(self.zoom(15.0, p(160, -470.9), run_time=3.0), strip.show()),
                  circle.luster_to(1.15),
                  circle.eye_to(1.4),
                  cues=("all these may well have been sufficient", "an illustrious Circle",
                        "overcome by the artistic beauty"))

        # shot 31: bâton and crown for the artist's pencil
        pencil = world.prop("pencil", p(160, -472.2))
        self.line("s08.034b",
                  baton.animate(run_time=1.0).shift(1.4 * m.RIGHT).rotate(np.pi / 3)
                  .set_stroke(opacity=0.35),
                  crown.animate(run_time=1.0).shift(1.4 * m.LEFT).rotate(-np.pi / 3)
                  .set_stroke(opacity=0.35),
                  circle.speak(),
                  m.FadeIn(pencil, run_time=0.6),
                  cues=("his marshal’s bâton", "his royal crown", "exclaiming",
                        "the artist’s pencil"), pause=0)
        # sound.md S08: the review placed by its cadence, the last four bars from "pencil"
        self.bed("review", at=self.word_time("pencil") - 33.6, then="bed_color")
        self.beat(2.5, chroma.paint_building(past, CHROMA5, run_time=1.0))
        self.past_house = past

    # ── shots 32 and 33: words with a richer tinge; these modern days (s08.035 to s08.037) ─
    def set_talkers(self) -> None:
        """Set P: a street of talkers east of Chromatistes's house, the past, then the present."""
        past = self.past_house
        self.clear_shot(past)
        self.shot(p(-297, 146), st.STREET)
        town = world.TOWN.build((-330, 118, -262, 174), detail="plan",
                                skip=("chromatistes_house",))
        kinds = [("square", "pentagon"), ("hexagon", "tradesman"), ("pentagon", "square"),
                 ("tradesman", "hexagon"), ("square", "hexagon"), ("pentagon", "tradesman")]
        talkers: list[fg.Figure] = []
        for i, (y, (ka, kb)) in enumerate(zip((139.0, 141.5, 144.0, 146.5, 149.0, 151.5), kinds,
                                              strict=True)):
            xa, xb = (-298.4, -297.0) if i % 2 == 0 else (-296.8, -295.4)
            talkers.append(chroma.painted(fg.make(ka, heading=EAST)).move_to(p(xa, y)))
            talkers.append(chroma.painted(fg.make(kb, heading=WEST)).move_to(p(xb, y)))
        self.add(town, *talkers)
        # each talker speaks in his first color, his partner answering in his own; the second
        # round in their second colors (rings at WIDE_RINGS: at the bible's 0.30 and 1.5 px a
        # tinted ring was all but invisible at STREET width, and the rings are the shot)
        self.line("s08.035",
                  m.LaggedStart(*(_wide_rings(f, color=f.side_colors()[0]) for f in talkers),
                                lag_ratio=0.1),
                  cues=("the very language and vocabulary",))
        self.line("s08.036",
                  m.AnimationGroup(self.zoom(36.0, p(-297, 145.5), run_time=6.0),
                                   m.LaggedStart(*(_wide_rings(f, color=f.side_colors()[1])
                                                   for f in talkers), lag_ratio=0.3)),
                  cues=("The commonest utterances",))

        # shot 33: a match dissolve to the present; the rhythm that remains
        grays = []
        for f in talkers:
            kind = {3: "tradesman", 4: "square", 5: "pentagon", 6: "hexagon"}[len(f.vertices())]
            grays.append(fg.make(kind, heading=f.heading).move_to(f.centroid()))
        present = world.TOWN.building("chromatistes_house")
        # the Square appears between the rows y 144.0 and 146.5, just west of the talkers'
        # column (at the script's x -297.0 he stood 0.25 u from a figure above and below)
        square = fg.character("square", heading=NORTH).move_to(p(-299.0, 145.25))
        voices = [grays[2], grays[7], grays[10]]
        self.bed_gain("music", -6, ramp=6)  # sound.md S08: color fades to rhythm
        self.line("s08.037",
                  m.AnimationGroup(*(m.FadeOut(f) for f in talkers), *(m.FadeIn(g) for g in grays),
                                   m.FadeOut(past), m.FadeIn(present), run_time=2.0),
                  m.Succession(square.appear(), _wide_rings(square)),
                  m.AnimationGroup(*(m.Succession(m.Wait(0.8 * k),
                                                  _wide_rings(voices[k % 3], count=1))
                                     for k in range(7))),
                  cues=("and to that era we are even now indebted", "our finest poetry",
                        "whatever rhythm still remains"), pause=0)
        # the pulse goes on through the pause on the same beat, 0.8 s apart
        lead = self.time_of("s08.037", "whatever") + 0.8 * 7 - float(self.time)
        self.beat(3.0, m.AnimationGroup(*(m.Succession(m.Wait(max(0.0, lead) + 0.8 * j),
                                                       _wide_rings(voices[(7 + j) % 3], count=1))
                                          for j in range(3))))
