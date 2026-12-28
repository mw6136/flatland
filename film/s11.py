"""§ 11, Concerning our Priests (script/s11.md).

One part, `S11` (s11.000 to s11.034), a `FlatScene`. Gray again after § 10's drain.

S11: the section card; the Square among the notes of Part I, the zoom out that stops short;
the closed catalog (six rooms, a door shut on each skipped subject, then a hundred houses
shutting theirs); the Constitution of Flatland and its populace; the motionless Circle at the
center of ten busy districts; the polygon bench (3 to 300 sides at a perimeter of three feet,
the lens on the rim, the pin-head, the courtesy counter to 10,000 beside the veiled true
count), with the forbidden touch in the street between; the even ladder against the Circles'
thinning line; the Neo-Therapeutic Gymnasium at a clinical distance; the Cemetery tracked in
silence; the Nobleman at the gate, one year, one more stone; the camera back from the
Cemetery to the gate (s11.032 to s11.034 are one sentence: no cut) for the glad procession and
the line of parents at the gate; black.

Local helpers stand in for what the library leaves to scene code (docs/library.md § 19): an
echo pulse for notes that brighten while the camera zooms, a figure's glint, readouts and
lenses that give way to each other cleanly, the rain's fade in and freeze, the small houses of
the catalog as one path, the ring of districts laid out with a replica of `Crowd.mill`'s
choices (lines and names kept clear of the milling), the pedigree scroll, the bracket under a
run of tombstones, the new stone's glint, a counter with its caption.

Draft:  python tools/draft.py S11
Mix:    python tools/check_mix.py S11
"""

from __future__ import annotations

import numpy as np
import manimgx as m

from flatland import cards, world
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland.scene import FlatScene
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
INCH = 1.0 / 11.0                     # one film unit is eleven inches (bible § 0)
PERIMETER = 36.0 * INCH               # three feet

BENCH_C = p(-0.25, 0.0)               # the polygon bench (diagram space), 6.0 wide
BENCH_W = 6.0
FIG_AT = p(-1.3, 0.1)                 # the figure on the bench
LENS_AT = p(1.45, 0.15)               # the lens on the bench
LADDER_C = p(-3.0, 0.0)               # shot 6, area A
DECREES_C = p(11.0, 0.0)              # area B
HOME_C = p(25.0, 0.4)                 # area C (the house apex 0.6 u under the top)
GYM = p(420.0, 140.0)                 # the Neo-Therapeutic Gymnasium (bible § 3.3)
CEMETERY = p(470.0, 140.0)
GATE_C = p(404.0, 140.0)              # shot 11 at width 60: the gate, the ground west of it


# ── small geometry ──────────────────────────────────────────────────────────────────────


def _u(a: float) -> np.ndarray:
    return np.array([np.cos(a), np.sin(a), 0.0])


def _unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    n = float(np.hypot(v[0], v[1]))
    return v / n if n > 1e-12 else v


def _angle(v: np.ndarray) -> float:
    return float(np.arctan2(v[1], v[0]))


def r_of(n: int) -> float:
    """The circumradius of a regular n-gon of perimeter three feet (script shot 5)."""
    return PERIMETER / (2 * n * np.sin(np.pi / n))


def interior(n: int) -> float:
    """A regular n-gon's interior angle, in degrees."""
    return 180.0 * (n - 2) / n


def _xy(v) -> np.ndarray:
    return np.asarray(v, dtype=float)[:2]


def seg_point(a, b, q) -> float:
    """The distance from point q to segment ab (plan coordinates)."""
    a, b, q = _xy(a), _xy(b), _xy(q)
    d = b - a
    n = float(d @ d)
    t = 0.0 if n < 1e-12 else min(1.0, max(0.0, float((q - a) @ d) / n))
    return float(np.linalg.norm(a + t * d - q))


def _crosses(a, b, c, d) -> bool:
    a, b, c, d = _xy(a), _xy(b), _xy(c), _xy(d)

    def side(p0, p1, q):
        return float((p1[0] - p0[0]) * (q[1] - p0[1]) - (p1[1] - p0[1]) * (q[0] - p0[0]))

    return (side(a, b, c) * side(a, b, d) < 0) and (side(c, d, a) * side(c, d, b) < 0)


def seg_seg(a, b, c, d) -> float:
    """The distance between segments ab and cd (0 where they cross)."""
    if _crosses(a, b, c, d):
        return 0.0
    return min(seg_point(a, b, c), seg_point(a, b, d), seg_point(c, d, a), seg_point(c, d, b))


def seg_rect(a, b, rect: tuple[float, float, float, float]) -> float:
    """The distance between segment ab and an axis-aligned rectangle (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = rect
    for q in (_xy(a), _xy(b)):
        if x0 <= q[0] <= x1 and y0 <= q[1] <= y1:
            return 0.0
    corners = [p(x0, y0), p(x1, y0), p(x1, y1), p(x0, y1)]
    return min(seg_seg(a, b, corners[i], corners[(i + 1) % 4]) for i in range(4))


def box(mob: m.Mobject, pad: float = 0.0) -> tuple[float, float, float, float]:
    """A mobject's bounding rectangle in the plan, grown by `pad`."""
    lo, hi = mob.get_corner(m.DL), mob.get_corner(m.UR)
    return (float(lo[0]) - pad, float(lo[1]) - pad, float(hi[0]) + pad, float(hi[1]) + pad)


def mill_paths(crowd: fg.Crowd, duration: float, reach: float, seed: int) -> list[tuple]:
    """Where `crowd.mill(duration, reach=reach, seed=seed)` takes each member, as (start,
    goal) pairs: the library's own choices (flatland/figures.py `Crowd.mill`), drawn from the
    same seeded generator in the same order, without playing anything."""
    rng = np.random.default_rng(seed)
    members = crowd.members
    here = [f.centroid() for f in members]
    radii = [f.radius() for f in members]
    goals = list(here)
    out = [(h, h) for h in here]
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
        turn = abs((_angle(leg) - f.heading + np.pi) % (2 * np.pi) - np.pi)
        budget = duration - delay - max(fg.MIN_TURN, turn / fg.TURN)
        if budget <= 0.2:
            continue
        if dist / fg.MILL > budget:
            goal = here[i] + leg / dist * budget * fg.MILL * 0.95
        out[i] = (here[i], goal)
        rng.integers(1 << 30)
    return out


def east_point(fig: fg.Figure) -> np.ndarray:
    """Where a ray due East from a figure's centroid leaves its outline (its rim, a vertex,
    or a side), for the lens's spot."""
    c = fig.centroid()
    if isinstance(fig, fg.Priest):
        r = float(np.linalg.norm((fig.front() - c)[:2]))
        return c + p(r, 0.0)
    V = np.asarray(fig.vertices(), float)
    best = None
    for a, b in zip(V, np.roll(V, -1, axis=0)):
        # c + t (1, 0) = a + s (b - a)
        d = b - a
        if abs(d[1]) < 1e-12:
            continue
        s = (c[1] - a[1]) / d[1]
        if -1e-9 <= s <= 1 + 1e-9:
            t = a[0] + s * d[0] - c[0]
            if t > 0 and (best is None or t < best):
                best = t
    return c + p(best if best is not None else fig.radius(), 0.0)


# ── animations the scripts ask for, made safe ───────────────────────────────────────────


def later(seconds: float, anim: m.Animation) -> m.Animation:
    """An animation begun `seconds` after its cue (after a zoom of the same line has ended,
    so it never takes a leaf over from the zoom's restroke)."""
    return m.Succession(m.Wait(max(float(seconds), 1e-3)), anim)


def echo(mob: m.Mobject, *, scale: float = 1.12, run_time: float = 0.9) -> m.Animation:
    """A note swells and brightens once: a bright copy comes in over it and fades out as it
    grows. A copy, so the note itself is never tweened while a zoom restrokes it (a tween
    begun during a zoom would take its strokes over); faded in first, so it is introduced on
    its own moment, not at the play's start. Figures in it light up undimmed (their glow
    raised); other strokes turn `EDGE`."""
    copy = mob.copy()
    figs = [copy] if isinstance(copy, fg.Figure) else [x for x in copy.submobjects
                                                       if isinstance(x, fg.Figure)]
    if figs:
        for f in figs:
            f._set_dim(0.0)
            f.set_luster(1.4)
    else:
        copy.set_stroke(st.EDGE, opacity=0.9)
    return m.Succession(m.FadeIn(copy, run_time=0.2 * run_time),
                        m.FadeOut(copy, scale=scale, run_time=0.8 * run_time))


def pulse_dots(lens: dg.Magnifier, *, factor: float = 1.3, color=st.EYE,
               run_time: float = 1.0) -> m.Animation:
    """The lens's vertex dots swell about their own centers and brighten, and settle: a
    tween of the whole lens (an `m.Indicate` of its dots alone would bring them into the
    scene at the line's start, before the lens they belong to fades in)."""

    def grown(lens_copy: m.Mobject) -> m.Mobject:
        dots = lens_copy[6]
        pts = np.asarray(dots.points, float)
        if len(pts) and len(pts) % 32 == 0:
            each = pts.reshape(-1, 32, 3)
            mid = each[:, 0::4].mean(axis=1, keepdims=True)
            dots.set_points((mid + (each - mid) * float(factor)).reshape(-1, 3))
        dots.set_fill(color)
        return lens_copy

    return m.Transform(lens, keys=(None, grown), rate_func=m.there_and_back, run_time=run_time)


def dim_seen(seen: m.Mobject, a: float) -> m.Mobject:
    """The § 6 note (the seen bar over the profile eye) at strength `a`: strokes and fills
    scaled, its invisible span circle left alone."""
    bar, eye = seen[0], seen[1]
    bar[0].set_fill(opacity=a)
    bar[1].set_stroke(opacity=a)
    eye[0].set_stroke(opacity=a)
    eye[1].set_stroke(opacity=a)
    eye[2].set_fill(opacity=a)
    return seen


def glint(fig: fg.Figure, *, luster: float = 1.6, eye: float = 1.3,
          run_time: float = 1.0) -> m.Animation:
    """A figure lights for a moment and settles (its glow and eye rise and return): the
    scripts' `m.Indicate(figure, color=st.EDGE)`, which shows nothing on an `EDGE` edge."""
    l0, e0 = float(fig.look.luster), float(fig.look.eye)
    return m.Succession(fig.look_to(luster=luster, eye=eye, run_time=0.45 * run_time),
                        fig.look_to(luster=l0, eye=e0, run_time=0.55 * run_time))


def _first(share: float):
    """A rate that runs its course in the first `share` of the time, then holds."""
    return lambda t: m.smooth(min(1.0, t / share))


def _last(share: float):
    """A rate that holds, then runs its course in the last `share` of the time."""
    return lambda t: m.smooth(max(0.0, (t - (1.0 - share)) / share))


def swap(old: m.Mobject, new: m.Mobject, *, run_time: float = 0.5,
         overlap: bool | None = None) -> m.Animation:
    """One readout giving way to another in its place (a `Transform` between typeset texts
    blends their glyphs). Texts of one width, where only figures change ("550 sides", "600
    sides"), crossfade, so the glyphs they share stay put; texts of different widths would
    lay two different words over each other mid-way ("165°" and "172° 48′"), so the old one
    goes out first and the new one comes up after it."""
    if overlap is None:
        w0, w1 = float(old.width), float(new.width)
        overlap = abs(w0 - w1) <= 0.04 * max(w0, w1)
    if overlap:
        return m.AnimationGroup(m.FadeOut(old, run_time=run_time),
                                m.FadeIn(new, run_time=run_time))
    return m.AnimationGroup(m.FadeOut(old, run_time=run_time, rate_func=_first(0.45)),
                            m.FadeIn(new, run_time=run_time, rate_func=_last(0.55)))


def lens_swap(old: dg.Magnifier, new: dg.Magnifier, *, run_time: float) -> m.Animation:
    """One lens giving way to the next in the same place: the new one comes up over the old,
    and the old goes out after it (no dip in the rim, which both draw). A
    `ReplacementTransform` between them would morph the magnified fill, whose outline differs
    from one side count to the next, through lumpy shapes."""
    return m.AnimationGroup(m.FadeIn(new, run_time=run_time, rate_func=_first(0.6)),
                            m.FadeOut(old, run_time=run_time, rate_func=_last(0.6)))


def flash(at: np.ndarray, *, radius: float = 0.05, length: float | None = None, lines: int = 6,
          px: float = 1.5, color=st.EDGE, run_time: float = 0.25,
          shot: st.Shot | None = None) -> m.Animation:
    """`m.Flash` with its rays `px` master pixels wide in the shot it is seen in."""
    s = shot or st.shot()
    return m.Flash(at, color=color, flash_radius=radius,
                   line_length=radius if length is None else length, num_lines=lines,
                   line_stroke_width=s.sw(px), run_time=run_time)


def reveal(mob: m.Mobject, run_time: float = 0.4) -> m.Animation:
    """Bring a mobject built at opacity 0 up to full fill, keyed when it begins (a counter in
    the screen layer that must not show before its cue; docs/library.md § 6)."""
    return m.Transform(mob, keys=(None, lambda c: c.set_fill(opacity=1.0)), run_time=run_time)


def rain_in(rain: world.Rain, *, run_time: float = 0.8) -> m.Animation:
    """The rain begins on its cue: its streaks grow in where they start (none pokes above
    the area's top, the northern zone stays dry) as it fades in; a procedure on a stand-in
    point, so the rain's own updater keeps it falling meanwhile."""
    state = {"on": False}

    def step(_: m.Mobject, a: float) -> None:
        if not state["on"]:
            state["on"] = True
            rain._seed_streaks(rain._area_now(), full=False)  # streaks grow in
            rain.start(sweep=False)
        rain.set_stroke(opacity=world.Rain.OPACITY * float(a))

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.smooth, remover=True)


def rain_freeze(rain: world.Rain, *, to: float = 0.35, run_time: float = 0.6) -> m.Animation:
    """The rain stops where it is (its streaks hang in the air, the explanation withheld) and
    sinks to `to` of its strength."""
    state = {"done": False}
    a0 = world.Rain.OPACITY

    def step(_: m.Mobject, a: float) -> None:
        if not state["done"]:
            state["done"] = True
            rain.clear_updaters()
        rain.set_stroke(opacity=a0 * (1.0 + (to - 1.0) * float(a)))

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.smooth, remover=True)


# ── things drawn for this section ───────────────────────────────────────────────────────


def small_houses(centers: list[np.ndarray], *, R: float = 1.3, door: float = 0.6,
                 women: float = 0.25, opacity: float = 0.3) -> tuple[world.Sketch, list]:
    """A hundred small pentagonal houses (bible § 3.1, drawn small) as two paths, the roofs
    and the walls (bible § 13.2, rule 2), every Men's door open; and the lines that shut
    each Men's door (one short path each, not added), west to east."""
    roofs, walls, doors = [], [], []
    for c in centers:
        n, w, sw, se, e = (c + R * _u(np.pi / 2 + k * 2 * np.pi / 5) for k in range(5))
        roofs.append([w, n, e])
        mid, d = (w + sw) / 2, _unit(sw - w)
        a, b = mid - d * door / 2, mid + d * door / 2
        walls.append([w, a])
        walls.append([b, sw, se])
        g, d2 = e + (se - e) / 3, _unit(se - e)
        walls.append([se, g + d2 * women / 2])
        walls.append([g - d2 * women / 2, e])
        doors.append((a, b))
    roof = world.Lines(roofs, role="roof", opacity=opacity)
    wall = world.Lines(walls, role="wall", opacity=opacity)
    group = world.Sketch(roof, wall)
    group.set_z_index(st.Z.INANIMATE)
    lines = []
    for a, b in sorted(doors, key=lambda ab: float(ab[0][0])):
        ln = world.Lines([[a, b]], role="partition")
        ln.set_z_index(st.Z.INANIMATE)
        lines.append(ln)
    return group, lines


def crop_rows(x0: float, x1: float, y0: float, rows: int = 6, dashes: int = 5,
              dash: float = 0.22, gap: float = 0.35, opacity: float = 1.0) -> list[world.Lines]:
    """A field of crop rows (s11.006): rows of short `STONE` dashes."""
    step = (x1 - x0 - dash) / (dashes - 1)
    out = []
    for j in range(rows):
        y = y0 + gap * j
        segs = [[p(x0 + step * i, y), p(x0 + step * i + dash, y)] for i in range(dashes)]
        out.append(world.Lines(segs, role="partition", opacity=opacity))
    return out


def scroll(at_bottom: np.ndarray, *, height: float, rows: int, width: float = 0.5) -> world.Sketch:
    """The pedigree scroll (s11.027): a tall thin `STONE` frame with short ruled rows, standing
    on its bottom edge."""
    x, y = float(at_bottom[0]), float(at_bottom[1])
    h = width / 2
    frame = world.Lines([[p(x - h, y), p(x + h, y), p(x + h, y + height), p(x - h, y + height),
                          p(x - h, y)]], role="partition")
    gap = height / (rows + 1)
    ruled = world.Lines([[p(x - 0.6 * h, y + gap * (k + 1)), p(x + 0.6 * h, y + gap * (k + 1))]
                         for k in range(rows)], role="partition", opacity=0.7)
    g = world.Sketch(frame, ruled)
    g.set_z_index(st.Z.INANIMATE)
    return g


def stairs(points: list[np.ndarray], *, dashed: bool = False) -> m.VMobject:
    """A staircase (s11.019): a `STONE` polyline of treads and risers, or its dashed
    continuation (the projected ladder, hypothetical)."""
    path = st.polyline(points, px=1.5, color=st.STONE)
    if dashed:
        return dg.dashed_copy(path)
    path.set_z_index(st.Z.UNDER)
    return path


def caption_after(mob: m.Mobject, text: str, *, gap: float, shot: st.Shot | None = None,
                  reserve: float = 0.0) -> m.Mobject:
    """An italic caption to the right of a counter or readout (its left edge `gap` beyond
    the mobject's right edge plus `reserve`), on its baseline."""
    t = st.text(text, 36, italic=True, color=st.STONE, shot=shot)
    t.next_to(mob, m.RIGHT, buff=gap + reserve)
    t.shift(p(0.0, float(mob.get_bottom()[1]) - float(t.get_bottom()[1])))
    return t


def screen_counter(value: int, label: str) -> tuple[dg.Counter, m.VGroup]:
    """A counter with its italic label after it ("27 days") in the screen layer's top left
    (room for three figures; the number keeps its right edge against the label)."""
    S = cards.SCREEN
    W, H = 8.0 * 16 / 9, 8.0
    lab = st.text(label, 36, italic=True, color=st.STONE, shot=S)
    num = dg.counter(value, p(0, 0), shot=S, align="right")
    wide = dg.counter(888, p(0, 0), shot=S)
    x_right = -W / 2 + 0.6 + wide.width
    num.shift(np.array([x_right - num.get_right()[0], 0.0, 0.0]))
    top = H / 2 - 0.6
    num.shift(np.array([0.0, top - num.get_top()[1], 0.0]))
    glyph = num._glyphs()[0]
    lab.shift(np.array([x_right + 0.16 - lab.get_left()[0],
                        glyph.get_bottom()[1] - lab.get_bottom()[1], 0.0]))
    return num, m.VGroup(num, lab)


MILL_S = 6.5                          # s11.011b: how long the districts mill
QUOTE_011B, QUOTE_011B_AT = "doing nothing themselves", p(0.0, -5.6)


def causes_layout(C: np.ndarray, *, verbose: bool = False) -> tuple:
    """Shot 4's ring of ten districts round the Circle at `C` (script/s11.md, shot 4), built
    for the STREET frame: the crowds, the Architecture house, the names, the fine lines, and
    for each district a seed and reach for `Crowd.mill` that keep every member off the lines,
    the names, the house, and the quotation while it mills.

    Each line ends 0.3 u short of its district's nearest figure (it runs *to* the district,
    never into a figure); the names sit 1.6 u beyond their districts, Commerce and
    Generalship west, Morality east, clear of the neighbors' figures.

    Returns:
        (districts, extras, labels, lines, mill seeds, mill reaches).
    """
    spec = [("Trade", 225, ("tradesman", "tradesman", "woman")),
            ("Commerce", 195, ("tradesman", "square", "workman")),
            ("Generalship", 165, ("soldier", "soldier", "soldier")),
            ("Architecture", 135, ("square", "workman", "workman")),
            ("Engineering", 105, ("workman", "workman", "square")),
            ("Education", 75, ("pentagon", "hexagon:0.35", "hexagon:0.35")),
            ("Statesmanship", 45, ("hexagon", "pentagon", "pentagon")),
            ("Legislature", 15, ("polygon:8", "polygon:10", "polygon:12")),
            ("Morality", -15, ("square", "pentagon", "woman")),
            ("Theology", -45, ("pentagon", "pentagon", "hexagon"))]
    offsets = [p(-0.78, 0.28), p(0.69, 0.40), p(0.03, -0.62)]
    rng = np.random.default_rng(1110)
    S = st.Shot(st.STREET)
    districts, extras, labels, lines, points = [], [], [], [], []
    for name, deg, kinds in spec:
        a = deg * DEG
        q = C + p(11.0 * np.cos(a), 5.8 * np.sin(a))
        points.append(q)
        members = []
        for j, kind in enumerate(kinds):
            if name == "Generalship":  # three soldiers in file
                at, h = q + p(-1.5 + 1.5 * j, 0.0), EAST  # room to mill
            elif name == "Architecture":  # a square and two workmen by a finished house
                at = q + (p(-0.45, -0.6), p(-1.55, 0.55), p(0.1, 0.62))[j]  # room to mill
                h = float(rng.uniform(-np.pi, np.pi)) if j == 0 else NORTH
            else:
                at, h = q + offsets[j], float(rng.uniform(-np.pi, np.pi))
            if kind.startswith("hexagon:"):
                f = fg.make("hexagon", R=float(kind.split(":")[1]), heading=h, lite=True)
            else:
                f = fg.make(kind, heading=h, lite=True)
            f.move_to(at)
            members.append(f)
        districts.append(fg.Crowd(members))
        extra = []
        if name == "Architecture":  # a small finished house among the builders
            extra.append(world.House(q + p(1.25, 0.25), R=0.6, men_door=0.3, women_door=0.12))
        extras.append(extra)
        lab = st.text(name, 32, smallcaps=True, color=st.STONE, shot=S)
        above = 0 < deg < 180
        dy = (1.6 + lab.height / 2) * (1 if above else -1)
        nudge = {"Generalship": -1.0, "Commerce": -1.0, "Morality": 0.5}.get(name, 0.0)
        lab.move_to(q + p(nudge, dy))
        lab.set_z_index(st.Z.OVER)
        labels.append(lab)
    # the lines: from the Circle's rim toward each district, ending 0.3 u short of its first
    # figure (or of the house)
    segs = []
    for k, q in enumerate(points):
        d = _unit(q - C)
        discs = [(f.centroid(), f.radius()) for f in districts[k].members]
        discs += [(x.center, 0.6) for x in extras[k]]
        t, t_end = 0.64, 0.64
        while t <= float(np.linalg.norm((q - C)[:2])):
            P = C + t * d
            if any(np.linalg.norm((P - c)[:2]) < r + 0.3 for c, r in discs):
                break
            t_end = t
            t += 0.02
        a, b = C + 0.64 * d, C + t_end * d
        segs.append((a, b))
        seg = dg.segment(a, b, px=1.0, shot=S)
        seg.set_stroke(opacity=0.4)
        lines.append(seg)
    # what the milling must keep clear of
    quote = cards.quotation(QUOTE_011B, shot=S).move_to(QUOTE_011B_AT)
    rects = [box(lab) for lab in labels] + [box(quote)]
    houses = [(x.center, 0.6) for ex in extras for x in ex]
    x0, x1 = float(C[0]) - st.STREET / 2 + 0.3, float(C[0]) + st.STREET / 2 - 0.3
    half_h = st.STREET * 9 / 32
    y0, y1 = float(C[1]) - half_h + 0.3, float(C[1]) + half_h - 0.3

    def gaps(f: fg.Figure, a: np.ndarray, b: np.ndarray) -> list[float]:
        """How far the path a-b keeps the figure's disk from each thing it must clear,
        less the margin it should keep (negative: too close)."""
        r = f.radius()
        return ([seg_seg(a, b, s0, s1) - r - 0.18 for s0, s1 in segs]
                + [seg_rect(a, b, rc) - r - 0.12 for rc in rects]
                + [seg_point(a, b, c) - r - rr - 0.12 for c, rr in houses]
                + [seg_point(a, b, C) - r - 0.82])

    rest = {id(f): gaps(f, f.centroid(), f.centroid()) for crowd in districts
            for f in crowd.members}

    def clear(f: fg.Figure, a: np.ndarray, b: np.ndarray) -> bool:
        # never closer than the margin, or than where it stands if it stands closer already
        # (the builders beside their house)
        r = f.radius()
        if any(g < min(0.0, g0 - 0.02) for g, g0 in zip(gaps(f, a, b), rest[id(f)])):
            return False
        return all(x0 + r <= float(q[0]) <= x1 - r and y0 + r <= float(q[1]) <= y1 - r
                   for q in (a, b))

    seeds, reaches = [], []
    for k, crowd in enumerate(districts):
        found = None
        for reach in (0.45, 0.38, 0.3):
            for s in range(200):
                paths = mill_paths(crowd, MILL_S, reach, 1000 * k + s)
                if all(clear(f, a, b) for f, (a, b) in zip(crowd.members, paths)):
                    found = (1000 * k + s, reach)
                    break
            if found:
                break
        if found is None:  # stand still rather than cross a line or a name
            found = (k, 0.0)
        if verbose:
            r0 = [round(min(rest[id(f)]), 2) for f in crowd.members]
            print(f"{spec[k][0]:14s} seed {found[0]:5d} reach {found[1]:.2f} rest gaps {r0}")
        seeds.append(found[0])
        reaches.append(found[1])
    return districts, extras, labels, lines, seeds, reaches


def new_stone(cemetery: world.Cemetery) -> m.Animation:
    """One more stone at the next place (s11.032), and once it stands a glint along it, so
    the eye finds it among six hundred at this width."""
    q = cemetery.next_slot()
    grow = cemetery.add_stone(run_time=0.8)
    if q is None:
        return grow
    half = world.Cemetery.STONE_LENGTH / 2
    shine = dg.segment(q - p(half, 0.0), q + p(half, 0.0), px=3.0, color=st.EDGE)
    shine.set_z_index(st.Z.UNDER)
    return m.Succession(grow, m.FadeIn(shine, run_time=0.3), m.FadeOut(shine, run_time=1.1))


def ring_infants(gym: world.Building) -> list[fg.Figure]:
    """The infants in five of the Gymnasium's ring cots (10°, 100°, 190°, 235°, 280°); the
    cots at 55°, 145°, and 325° stand empty."""
    return [fg.make("polygon:200", R=0.25, heading=NORTH, lite=True).move_to(gym.cot_centers[1 + k])
            for k in (0, 2, 4, 5, 6)]


def bracket(x0: float, x1: float, y: float, *, depth: float = 0.22) -> world.Lines:
    """A thin `STONE` bracket under a run of places (s11.029), opening upward."""
    b = world.Lines([[p(x0, y), p(x0, y - depth), p(x1, y - depth), p(x1, y)]],
                    role="partition", px=1.0)
    b.set_z_index(st.Z.UNDER)
    return b


class S11(FlatScene):
    """¶ 1 to ¶ 9 of § 11: the whole section in one part."""

    section = "s11"
    start_width = st.ROOM
    start_center = (0.0, 0.3)

    def construct(self) -> None:
        self.part_open()  # card_flat, the § 11 card, the title read
        self.shot_notes()
        self.shot_catalog()
        self.shot_pillars()
        self.shot_bench()
        self.shot_ladder()
        self.shot_gymnasium()
        self.shot_cemetery()
        self.shot_gate()                  # shots 9 to 11: the gate, one year, the procession
        self.part_close()  # the section's last part: to black

    # Shot 1 ─ the notes, and the zoom that stops short (s11.001, s11.002) ───────────────
    def shot_notes(self) -> None:
        square = fg.character("square", heading=NORTH).move_to(p(0.0, 0.0))
        house = world.House(p(-6.6, 2.4), R=2.2)
        house.set_stroke(opacity=0.6)
        kinds = ("woman", "soldier", "tradesman", "square", "pentagon", "hexagon", "priest")
        ladder = [fg.make(k, heading=NORTH, lite=True).move_to(p(-3.6 + 1.2 * i, 5.6))
                  for i, k in enumerate(kinds)]
        woman = fg.Woman(heading=EAST, lite=True).move_to(p(6.4, 2.6))
        feeler = fg.make("square", heading=EAST, lite=True).move_to(p(-6.9, -2.4))
        felt = fg.make("tradesman", heading=WEST, lite=True).move_to(p(-5.89, -2.4))
        # § 6: the seen bar of the p. 31 figure over the book's profile eye
        n_rows = 48
        x = np.linspace(-1.0, 1.0, n_rows)
        v = 0.15 + 0.75 * np.exp(-(x / 0.35) ** 2)
        e, g = np.array(m.ManimColor(st.EDGE).to_rgb()), np.array(m.ManimColor(st.GROUND).to_rgb())
        rows = np.column_stack([g * (1 - v[:, None]) + e * v[:, None], np.ones(n_rows)])
        bar = dg.seen_bar(p(5.75, -2.3), p(7.45, -2.3), rows, thickness=0.12)
        eye = dg.eye_glyph(p(6.6, -3.0), facing=NORTH, size=0.5)
        seen = m.VGroup(bar, eye)
        dim_seen(seen, 0.6)
        irregular = fg.Irregular.perturbed(5, seed=7, lite=True).move_to(p(-2.4, -4.9))
        gray = fg.make("pentagon", heading=NORTH, lite=True).move_to(p(2.6, -4.9))
        note_figures = [*ladder, woman, feeler, felt, irregular, gray]
        for f in note_figures:
            f._set_dim(0.5)

        # 0.5 s from the card to the first shot: the notes and the Square fade in over it
        self.beat(0.5, m.FadeIn(house, run_time=0.5), m.FadeIn(seen, run_time=0.5),
                  *(f.appear(run_time=0.5) for f in note_figures), square.appear(run_time=0.5))

        # each note brightens once as the widening frame takes it in (an echo: the notes
        # themselves are restroked by the zoom all the while)
        echoes = [echo(house), echo(m.VGroup(feeler, felt)), echo(seen),
                  echo(m.VGroup(*ladder)), echo(irregular), echo(gray)]
        t_eye = self.predict("s11.001", "my initiation into the mysteries of Space")
        eye_after = self.predict("s11.001") + 11.0 + 0.05 - t_eye  # after the zoom
        self.line("s11.001",
                  m.AnimationGroup(self.zoom(st.STREET, p(0, 0.3), run_time=11.0),
                                   woman.sway(10.5)),
                  m.LaggedStart(*echoes, lag_ratio=0.5),
                  later(eye_after, square.eye_to(1.3)),
                  cues=("It is high time", "brief and discursive notes",
                        "my initiation into the mysteries of Space"))
        self.sting("st_higher", at=self.word_time("mysteries of Space"))

        self.bed("bed_circles")
        self.line("s11.002",
                  m.AnimationGroup(self.zoom(42.0, p(0, 0.3), run_time=1.8, rate_func=m.rush_into),
                                   square.luster_to(1.2)),
                  m.AnimationGroup(*(f.look_to(dim=0.85, run_time=1.2) for f in note_figures),
                                   house.animate(run_time=1.2).set_stroke(opacity=0.3),
                                   seen.animate(lambda s: dim_seen(s, 0.3), run_time=1.2)),
                  cues=("That is my subject", "merely preface"), breathe=False)

    # Shot 2 ─ the closed catalog (s11.003 to s11.007b) ──────────────────────────────────
    def shot_catalog(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        rooms = [world.House(p(9.0 * k, 0.0), R=3.5) for k in range(6)]
        for r in rooms:
            r.open("men", run_time=0)  # the door's line made now (at 0): every zoom sees it
        centers = []
        for y in (-14.0, -10.0, -6.0, 6.0, 10.0, 14.0):
            for k in range(17):
                if (k, y) in ((8, 10.0), (13, -14.0)):
                    continue  # two lots left empty
                centers.append(p(-6.0 + 3.6 * k, y))
        town, door_lines = small_houses(centers)
        self.add(*rooms, town)

        # room 1: a Pentagon that glides without feet
        pentagon = fg.make("pentagon", heading=EAST).move_to(p(-1.6, -0.6))
        self.line("s11.003",
                  pentagon.appear(run_time=1.0),
                  pentagon.walk_to(p(1.4, -0.6), speed=1.2),
                  m.AnimationGroup(rooms[0].shut("men"), pentagon.look_to(dim=1.0, run_time=0.8)),
                  cues=("many matters", "propelling and stopping ourselves", "destitute of feet"))
        self.sting("latch", gain=-2, at=self.word_time("feet", edge="end"))

        # room 2: a structure that stands, whole, without foundations or the earth's pressure
        structure = st.polyline([p(8.1, -1.0), p(9.9, -1.0), p(9.9, 0.2), p(8.1, 0.2),
                                 p(8.1, -1.0)], px=2.0, color=st.STONE)
        structure.set_z_index(st.Z.INANIMATE)
        foundation = st.dashed(p(7.9, -1.25), p(10.1, -1.25))
        pressure = m.VGroup(dg.arrow(p(7.2, -0.4), p(7.95, -0.4), dashed=True),
                            dg.arrow(p(10.8, -0.4), p(10.05, -0.4), dashed=True))
        self.line("s11.004",
                  self.pan(p(9, 0), run_time=2.7),
                  m.FadeIn(structure),
                  m.FadeIn(foundation),
                  m.FadeIn(pressure),
                  m.AnimationGroup(m.FadeOut(foundation, pressure), rooms[1].shut("men"),
                                   structure.animate.set_stroke(opacity=0.35)),
                  cues=("the means by which", "structures of wood, stone, or brick",
                        "foundations as you can", "lateral pressure", "of the earth"))
        self.sting("latch", gain=-2, at=self.word_time("earth", edge="end"))

        # room 3: the zones, and rain from the interval over the southern zone only
        zones = m.VGroup(st.dashed(p(15.0, 0.9), p(21.0, 0.9)),
                         st.dashed(p(15.2, 0.1), p(20.8, 0.1)))
        rain = world.Rain(area=(15.9, -2.5, 20.1, 0.9), density=1.2, seed=11)
        rain.set_stroke(opacity=0.0)
        self.add(rain)
        self.line("s11.005",
                  self.pan(p(18, 0), run_time=2.7),
                  m.Create(zones),
                  rain_in(rain),
                  m.AnimationGroup(rooms[2].shut("men"), rain_freeze(rain),
                                   zones.animate.set_stroke(opacity=0.35)),
                  cues=("the manner in which", "the intervals between our various zones",
                        "do not intercept the moisture", "falling on the southern"))
        self.sting("latch", gain=-2, at=self.word_time("southern", edge="end"))

        # rooms 4 to 6: hills and mines; a tree and a field; a linear tablet
        hills = world.hills((25.0, -2.0, 29.0, 1.2), seed=11, mines=2)
        tree = world.tree(p(34.8, -1.9), height=2.6, branches=5, seed=5)
        tree.set_stroke(opacity=0.6)
        crops = crop_rows(36.4, 38.0, -1.8, opacity=0.6)
        tablet = world.tablet(p(45.0, -0.3), length=2.6, marks=14, seed=3)
        tablet.base.set_stroke(opacity=0.6)
        t_trees = self.predict("s11.006", "our trees and vegetables")
        t_zoom_end = self.predict("s11.006") + 3.6
        settle = max(0.05, t_zoom_end + 0.05 - t_trees)  # after the zoom: no leaf taken over
        self.line("s11.006",
                  m.AnimationGroup(self.zoom(st.STREET, p(36, 0), run_time=3.6),
                                   m.LaggedStart(m.FadeIn(hills), m.FadeIn(tree),
                                                 *(m.FadeIn(c) for c in crops),
                                                 m.FadeIn(tablet.base), lag_ratio=0.2)),
                  m.AnimationGroup(rooms[3].shut("men", run_time=0.5),
                                   later(settle, m.AnimationGroup(
                                       hills.animate(run_time=0.6).set_stroke(opacity=0.35),
                                       m.Indicate(tree, scale_factor=1.0, color=st.EDGE,
                                                  run_time=1.0))),
                                   m.Wait(settle + 1.0)),
                  m.LaggedStart(*(m.FadeOut(c) for c in crops), lag_ratio=0.3),
                  m.AnimationGroup(rooms[4].shut("men", run_time=0.5),
                                   tree.animate(run_time=0.6).set_stroke(opacity=0.35),
                                   tablet.base.animate(run_time=0.6).set_stroke(opacity=1.0),
                                   m.AnimationGroup(*(m.Create(b) for b in tablet.marks),
                                                    run_time=2.0)),
                  m.AnimationGroup(rooms[5].shut("men"),
                                   tablet.base.animate(run_time=0.8).set_stroke(opacity=0.35),
                                   *(b.animate(run_time=0.8).set_stroke(
                                       opacity=0.35 * float(b.get_stroke_opacity()))
                                     for b in tablet.marks)),
                  cues=("the nature of our hills and mines", "our trees and vegetables",
                        "our seasons and harvests", "our Alphabet", "linear tablets"))
        self.sting("latch", gain=-2, at=self.word_time("our trees") + 0.5)
        self.sting("latch", gain=-2, at=self.word_time("our Alphabet") + 0.5)
        self.sting("latch", gain=-2, at=self.word_time("tablets", edge="end"))

        # a hundred houses, every door open; then a ripple of doors shutting, west to east
        self.line("s11.007a",
                  m.AnimationGroup(self.zoom(60.0, p(22.5, 0), run_time=2.5),
                                   town.animate(run_time=2.5).set_stroke(opacity=0.7)),
                  m.LaggedStart(*(m.Create(d) for d in door_lines), lag_ratio=0.012,
                                run_time=1.05),
                  cues=("these and a hundred other details", "pass over"))

        # the Author moves on past the shut doors without turning to them
        square = fg.character("square", heading=EAST).move_to(p(-6.5, -3.7))
        self.line("s11.007b",
                  square.appear(),
                  square.walk_to(p(-0.7, -3.7)),
                  cues=("nor do I mention them now", "forgetfulness on the part of the Author"))

    # Shot 3 ─ pillars and mainstays (s11.008a to s11.009) ───────────────────────────────
    def shot_pillars(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0.4), st.ROOM)
        con = dg.constitution(width=9.0, pillars=5)        # the beam at (0, 1.9): S11, S12C
        chief = con.pillars[2]
        rng = np.random.default_rng(1108)
        kinds = ("soldier", "workman", "woman", "tradesman", "square", "pentagon", "woman",
                 "hexagon")
        people = []
        for k, kind in enumerate(kinds):
            h = NORTH + float(rng.uniform(-40, 40)) * DEG
            if kind == "square":
                f = fg.character("square", heading=h)
            else:
                f = fg.make(kind, heading=h, lite=True)
            people.append(f.move_to(p(-4.2 + 1.2 * k, -1.8)))
        women = [f for f in people if isinstance(f, fg.Woman)]
        pairs = {0: (0, 1), 1: (2, 3), 2: (3, 4), 3: (5, 6), 4: (6, 7)}
        control = m.VGroup()
        for i, (a, b) in pairs.items():
            top = con.pillars[i].centroid() + p(0.0, -0.52 - 0.04)
            for j in (a, b):
                seg = dg.segment(top, people[j].centroid() + p(0.0, 0.58), px=1.0)
                seg.set_stroke(opacity=0.35)
                control.add(seg)

        self.line("s11.008a",
                  m.Create(con.beam),
                  m.LaggedStart(*(c.appear() for c in con.pillars), lag_ratio=0.2),
                  m.FadeIn(con.label),
                  cues=("some few final remarks", "pillars and mainstays",
                        "the Constitution of Flatland"))
        self.line("s11.008b",
                  m.AnimationGroup(*(w.swaying("tick") for w in women),
                                   m.LaggedStart(*(f.appear() for f in people), lag_ratio=0.1),
                                   m.Create(control, lag_ratio=0.1)),
                  m.AnimationGroup(*(f.turn_to(NORTH) for f in people)),
                  m.AnimationGroup(*(f.eye_to(1.2) for f in people)),
                  cues=("the controllers of our conduct", "universal homage",
                        "almost of adoration"))
        self.line("s11.009",
                  m.AnimationGroup(self.zoom(st.CLOSE, p(0, 1.36), run_time=2.0),
                                   *(f.look_to(dim=0.5, run_time=1.2) for f in people),
                                   *(w.still() for w in women),
                                   con.beam.animate(run_time=1.2).set_stroke(opacity=0.3),
                                   m.FadeOut(control, run_time=1.0),
                                   m.FadeOut(con.label, run_time=1.0)),
                  cues=("our Circles or Priests",), pause=0)
        self.beat(1.5)  # the line's pause, held on him, breathing (its zoom stops the breath)
        self.shot_causes(con, chief, people)

    # Shot 4 ─ the Causes of everything (s11.010 to s11.011b), no cut ────────────────────
    def shot_causes(self, con: dg.Constitution, chief: fg.Figure, people: list) -> None:
        others = [f for f in con.pillars if f is not chief]
        self.line("s11.010",
                  m.AnimationGroup(self.zoom(st.ROOM, p(0, 1.36), run_time=6.0),
                                   m.FadeOut(con.beam, *others, *people, run_time=2.0)),
                  cues=("When I call them Priests",))

        C = p(0.0, 1.36)
        districts, extras, labels, lines, mill_seeds, mill_reach = causes_layout(C)

        def show(k: int) -> m.Animation:
            sway = [w.swaying("tick") for w in districts[k].members if isinstance(w, fg.Woman)]
            return m.AnimationGroup(*sway,
                                    m.LaggedStart(*(f.appear() for f in districts[k].members),
                                                  *(m.FadeIn(x) for x in extras[k]),
                                                  m.FadeIn(labels[k]), lag_ratio=0.15,
                                                  run_time=0.8),
                                    m.Create(lines[k], run_time=0.8))

        self.line("s11.011a",
                  self.zoom(st.STREET, C, run_time=3.0),
                  *(show(k) for k in range(10)),
                  cues=("Administrators of all Business", "Trade", "Commerce", "Generalship",
                        "Architecture", "Engineering", "Education", "Statesmanship",
                        "Legislature", "Morality", "Theology"))
        flashes = [m.ShowPassingFlash(seg.copy().set_stroke(st.EDGE, width=st.shot().sw(2.5),
                                                            opacity=0.85), time_width=0.35)
                   for seg in lines]
        self.line("s11.011b",
                  m.AnimationGroup(*(d.mill(MILL_S, reach=mill_reach[k], seed=mill_seeds[k])
                                     for k, d in enumerate(districts)),
                                   self.quote(QUOTE_011B, at=QUOTE_011B_AT)),
                  m.LaggedStart(*flashes, lag_ratio=0.05, run_time=1.6),
                  cues=("doing nothing themselves", "the Causes of everything"))

    # Shot 5 ─ no Circle is really a Circle (s11.012 to s11.018) ─────────────────────────
    def shot_bench(self) -> None:
        self.clear_shot()
        self.shot(BENCH_C, BENCH_W)
        sides_n = (3, 4, 5, 6, 8, 12, 24, 50, 100)

        def lens_for(fig: fg.Figure, zoom: float = 16.0, **kw) -> dg.Magnifier:
            return dg.magnifier(fig, east_point(fig), zoom=zoom, radius=0.95,
                                at=LENS_AT, vertices=True, **kw).fatten_dots(2.25)

        def angle_readout(n: int) -> m.Mobject:
            return dg.readout(dg.degrees(interior(n)), p(-1.3, -0.95))

        priest = fg.Priest(R=0.52, sides=300, heading=NORTH).move_to(FIG_AT)
        lens = lens_for(priest)
        body = max(lens.content.family_members_with_points(),
                   key=lambda x: float(np.asarray(x.stroke_rgbas, float)[:, 3].max())
                   if len(np.asarray(x.stroke_rgbas)) else 0.0)
        facet_flash = body.copy().set_stroke(st.EYE, width=st.shot().sw(3.0), opacity=1.0)
        facet_flash.set_z_index(st.Z.OVER + 0.9)
        self.line("s11.012",
                  priest.appear(),
                  m.FadeIn(lens, scale=0.8),
                  m.AnimationGroup(m.ShowPassingFlash(facet_flash, time_width=0.5, run_time=1.4),
                                   self.quote("no Circle is really a Circle",
                                              at=p(0.6, -1.38))),
                  pulse_dots(lens, factor=1.4),
                  cues=("every one called a Circle", "the better educated Classes",
                        "no Circle is really a Circle", "very small sides"))

        # a triangle of the same perimeter gains sides; the counter, the angle, and the lens
        counter = dg.counter(3, p(-1.3, 1.25), align="right")
        counter.shift(p(-1.0 - float(counter.get_right()[0]), 0.0))
        caption = caption_after(counter, "sides", gap=0.08)
        perimeter = dg.readout("perimeter 3 ft", p(-2.35, 1.3))
        perimeter.shift(p(0.0, float(counter.get_bottom()[1]) - float(perimeter.get_bottom()[1])))
        figs = [fg.Regular(n, R=r_of(n), heading=NORTH).move_to(FIG_AT) for n in sides_n]
        lenses = [lens_for(f) for f in figs]
        angles = [angle_readout(n) for n in sides_n]
        steps = [m.AnimationGroup(m.ReplacementTransform(priest, figs[0]),
                                  lens_swap(lens, lenses[0], run_time=0.55),
                                  m.FadeIn(counter), m.FadeIn(caption), m.FadeIn(perimeter),
                                  m.FadeIn(angles[0]), run_time=0.55)]
        for k in range(1, len(sides_n)):
            steps.append(m.AnimationGroup(m.ReplacementTransform(figs[k - 1], figs[k]),
                                          lens_swap(lenses[k - 1], lenses[k], run_time=0.55),
                                          counter.count_to(sides_n[k], run_time=0.55),
                                          swap(angles[k - 1], angles[k], run_time=0.55),
                                          run_time=0.55))
        priest300 = fg.Priest(R=0.52, sides=300, heading=NORTH).move_to(FIG_AT)
        lens300 = lens_for(priest300)
        angle300 = angle_readout(300)
        # the forbidden touch: a hypothetical Square glides corner first toward the west rim
        # and stops 0.06 u short of it
        rim = FIG_AT + 0.52 * _u(200 * DEG)
        d = _u(20 * DEG)
        stop = rim - (0.06 + 0.5) * d
        feeler = fg.make("square", heading=20 * DEG).move_to(stop - 0.3 * d).hypothetical()
        self.line("s11.013",
                  m.Succession(*steps),
                  m.AnimationGroup(m.ReplacementTransform(figs[-1], priest300),
                                   lens_swap(lenses[-1], lens300, run_time=0.8),
                                   counter.count_to(300, run_time=0.8),
                                   swap(angles[-1], angle300, run_time=0.8)),
                  feeler.appear(),
                  feeler.walk_to(stop, speed=0.5),
                  cues=("In proportion to the number of the sides", "three or four hundred",
                        "the most delicate touch", "feel any polygonal angles"))
        self.shot_street(priest300, lens300, counter, caption, perimeter)

    # s11.014, s11.015 ─ the forbidden touch, in the street ─────────────────────────────
    def shot_street(self, priest300, lens300, counter, caption, perimeter) -> None:
        self.clear_shot()
        self.shot(p(-549, 57), st.HOUSE)
        town = world.TOWN.build((-566, 44, -532, 70), detail="plan")
        priest = fg.make("priest", heading=NORTH).move_to(p(-549.0, 51.5))
        gent = fg.make("square", heading=SOUTH).move_to(p(-547.9, 62.6))
        hexagon = fg.make("hexagon", heading=SOUTH, lite=True).move_to(p(-550.6, 60.8))
        pentagon = fg.make("pentagon", heading=NORTH, lite=True).move_to(p(-547.4, 54.4))
        woman = fg.Woman(heading=NORTH, lite=True).move_to(p(-550.9, 54.6))
        tradesman = fg.make("tradesman", heading=EAST, lite=True).move_to(p(-550.6, 52.4))
        soldier_n = fg.make("soldier", heading=SOUTH, lite=True).move_to(p(-551.1, 62.4))
        soldier_s = fg.make("soldier", heading=NORTH, lite=True).move_to(p(-547.4, 51.6))
        bystanders = [hexagon, pentagon, woman, tradesman, soldier_n, soldier_s]
        self.add(town, priest, gent, *bystanders)
        # his recoil follows his approach in the same line: its run time is given, since a
        # motion's length is planned from where the figure stands when it is written
        recoil = gent.walk_to(p(-548.9, 60.8), speed=0.5, turn=False)
        recoil.run_time = 1.2
        self.line("s11.014",
                  m.AnimationGroup(priest.walk_to(p(-549.0, 59.0), speed=fg.STROLL),
                                   woman.swaying("tick")),
                  m.AnimationGroup(hexagon.walk_to(p(-550.6, 56.6)),
                                   pentagon.walk_to(p(-547.4, 60.6))),
                  gent.walk_to(p(-548.9, 60.2), speed=0.8, turn=False),
                  m.AnimationGroup(*(f.face(gent) for f in bystanders),
                                   later(1.2, m.AnimationGroup(gent.eye_to(0.55), recoil))),
                  cues=("Let me say rather", "unknown among the highest society",
                        "to feel a Circle", "a most audacious insult"))

        veiled = dg.magnifier(priest, east_point(priest), zoom=16, radius=1.5,
                              at=p(-545.0, 61.0), veil=1.0)
        blank = st.text("sides \u2014 \u2014 \u2014", 42, color=st.STONE)
        blank.move_to(p(-545.0, 58.4)).set_z_index(st.Z.OVER)
        self.line("s11.015",
                  m.AnimationGroup(gent.walk_to(p(-548.9, 63.9)),
                                   hexagon.walk_to(p(-549.4, 53.2)),
                                   pentagon.walk_to(p(-547.4, 63.8)),
                                   tradesman.walk_to(p(-550.6, 49.8)),
                                   soldier_n.walk_to(p(-551.1, 64.4)),
                                   soldier_s.walk_to(p(-547.4, 49.6))),
                  m.AnimationGroup(m.FadeIn(veiled, scale=0.8), m.FadeIn(blank)),
                  m.Indicate(blank, scale_factor=1.0, color=st.EDGE),
                  cues=("This habit of abstention from Feeling", "the veil of mystery",
                        "the exact nature of his Perimeter"))
        self.shot_courtesy(priest300, lens300, counter, caption, perimeter)

    # s11.016 to s11.018 ─ back to the bench: the side's length, the pin-head, courtesy ─────
    def shot_courtesy(self, priest300, lens300, counter, caption, perimeter) -> None:
        self.clear_shot()
        # 0.1 u higher than the first bench shot, so the courtesy ring of s11.018 clears the
        # frame's top edge as the frame breathes (the cut comes from the street: no match lost)
        self.shot(BENCH_C + p(0.0, 0.1), BENCH_W)
        self.add(priest300, lens300, counter, caption, perimeter)
        side = dg.readout("side 1/100 ft", p(-1.3, -0.95))
        side_in = dg.readout("side 1/100 ft = 0.12 in", p(-1.3, -0.95))
        # a tenth of an inch at the lens's ×16, beside the facet just north of the spot
        L = 0.1 * INCH * 16.0
        top_v = LENS_AT + 16.0 * (FIG_AT + 0.52 * _u(1.2 * DEG) - (FIG_AT + p(0.52, 0.0)))
        mid = (LENS_AT + top_v) / 2
        x = float(mid[0]) + 0.07
        bar_lines = [[p(x, float(mid[1]) - L / 2), p(x, float(mid[1]) + L / 2)],
                     [p(x - 0.02, float(mid[1]) - L / 2), p(x + 0.02, float(mid[1]) - L / 2)],
                     [p(x - 0.02, float(mid[1]) + L / 2), p(x + 0.02, float(mid[1]) + L / 2)]]
        tenth = m.VGroup(*(dg.segment(a, b, px=1.5, color=st.EDGE) for a, b in bar_lines))
        tenth.set_z_index(st.Z.OVER + 0.8)
        self.line("s11.016",
                  m.Indicate(perimeter, scale_factor=1.15, color=st.EDGE),
                  m.Indicate(counter, scale_factor=1.15, color=st.EDGE),
                  m.FadeIn(side),
                  m.AnimationGroup(m.Create(tenth), swap(side, side_in)),
                  cues=("Three feet being the average Perimeter",
                        "a Polygon of three hundred sides", "the hundredth part of a foot",
                        "the tenth part of an inch"))

        p600 = fg.Priest(R=0.52, sides=600, heading=NORTH).move_to(FIG_AT)
        lens600 = dg.magnifier(p600, east_point(p600), zoom=32, radius=0.95,
                               at=LENS_AT, vertices=True).fatten_dots(2.25)
        side06 = dg.readout("side 0.06 in", p(-1.3, -0.95))
        side05 = dg.readout("side 0.05 in", p(-1.3, -0.95))
        facet = 36.0 / 600 * INCH * 32.0
        pin = dg.dashed_circle(LENS_AT + p(0.11, facet / 2), 0.05 * INCH * 32.0 / 2)
        pin.set_z_index(st.Z.OVER + 0.8)
        pin_caption = st.text("a Spaceland pin-head", 36, italic=True, color=st.STONE)
        pin_caption.move_to(p(float(LENS_AT[0]), -0.98)).set_z_index(st.Z.OVER)
        self.line("s11.017",
                  m.Succession(m.AnimationGroup(counter.count_to(600, run_time=0.8),
                                                m.ReplacementTransform(lens300, lens600,
                                                                       run_time=0.8),
                                                m.FadeOut(tenth, run_time=0.5),
                                                swap(side_in, side06, run_time=0.8)),
                               m.AnimationGroup(counter.count_to(700, run_time=0.8),
                                                swap(side06, side05, run_time=0.8))),
                  m.FadeIn(pin, pin_caption),
                  cues=("six or seven hundred sides", "a Spaceland pin-head"))

        chief = fg.character("chief_circle", heading=NORTH).move_to(FIG_AT)
        blank = st.text("sides \u2014 \u2014 \u2014", 42, color=st.STONE)
        blank.move_to(p(-2.1, 1.25)).set_z_index(st.Z.OVER)
        courtesy = dg.courtesy(700, p(-0.4, 1.25), label="by courtesy", counter=True)
        self.line("s11.018",
                  m.AnimationGroup(m.ReplacementTransform(priest300, chief),
                                   lens600.veil_to(1.0),
                                   m.FadeOut(pin, pin_caption, side05, perimeter, run_time=0.5),
                                   m.FadeOut(counter, caption, run_time=0.5),
                                   later(0.55, m.FadeIn(blank, run_time=0.6))),
                  m.AnimationGroup(m.FadeIn(courtesy.ring), m.FadeIn(courtesy.label),
                                   m.FadeIn(courtesy.counter),
                                   m.ChangeDecimalToValue(courtesy.counter, 10000,
                                                          run_time=1.2)),
                  cues=("by courtesy", "ten thousand sides"))

    # Shot 6 ─ the ladder and the thinning line (s11.019 to s11.024) ─────────────────────
    def shot_ladder(self) -> None:
        self.clear_shot()
        self.shot(LADDER_C, st.ROOM)
        rung_at = [p(-8.4, -2.7), p(-7.3, -1.9), p(-6.2, -1.1), p(-5.1, -0.3)]
        rungs = [fg.make(k, R=0.32, heading=NORTH).move_to(q)
                 for k, q in zip(("tradesman", "square", "pentagon", "hexagon"), rung_at)]
        steps = stairs([p(-9.0, -3.1), p(-7.85, -3.1), p(-7.85, -2.3), p(-6.75, -2.3),
                        p(-6.75, -1.5), p(-5.65, -1.5), p(-5.65, -0.7), p(-4.55, -0.7)])
        plus = [dg.readout("+1", q) for q in (p(-7.42, -2.76), p(-6.32, -1.96),
                                                 p(-5.22, -1.16))]
        hyp = [fg.make(k, R=0.32, heading=NORTH).move_to(q).hypothetical()
               for k, q in (("polygon:7", p(-4.0, 0.5)), ("polygon:8", p(-2.9, 1.3)))]
        dashed = m.VGroup(stairs([p(-4.55, -0.7), p(-4.55, 0.1), p(-3.45, 0.1), p(-3.45, 0.9),
                                  p(-2.35, 0.9)], dashed=True),
                          stairs([p(-1.2, 2.5), p(0.15, 2.5)], dashed=True))
        dots = m.VGroup(*(m.Dot(q, radius=0.035, color=st.STONE)
                          for q in (p(-2.1, 1.9), p(-1.75, 2.15), p(-1.4, 2.4))))
        great = fg.make("polygon:500", R=0.42, heading=NORTH).move_to(p(-0.5, 3.0)).hypothetical()
        descendant = dg.counter(0, p(-9.2, 3.4))
        sides = dg.counter(3, p(-9.2, 2.8))
        sides.shift(p(float(descendant.get_left()[0]) - float(sides.get_left()[0]), 0.0))
        reserve = dg.counter(888, p(0, 0)).width
        cap_d = caption_after(descendant, "descendant", gap=0.15,
                              reserve=reserve - descendant.width)
        cap_s = caption_after(sides, "sides", gap=0.15, reserve=reserve - sides.width)
        cap_s.shift(p(float(cap_d.get_left()[0]) - float(cap_s.get_left()[0]), 0.0))
        counters = m.VGroup(descendant, cap_d, sides, cap_s)

        self.line("s11.019",
                  m.Create(steps, run_time=2.0),
                  m.LaggedStart(*(r.appear() for r in rungs), lag_ratio=0.5),
                  m.FadeIn(counters),
                  m.LaggedStart(*(m.FadeIn(t) for t in plus), lag_ratio=0.4),
                  cues=("The ascent of the posterity", "the lower Regular classes",
                        "the Law of Nature", "one in each generation"))
        self.line("s11.020",
                  m.LaggedStart(*(m.FadeIn(h) for h in hyp), m.FadeIn(dashed), m.FadeIn(dots),
                                lag_ratio=0.2),
                  m.AnimationGroup(m.Indicate(descendant, scale_factor=1.15, color=st.EDGE),
                                   m.Indicate(sides, scale_factor=1.15, color=st.EDGE)),
                  m.AnimationGroup(descendant.count_to(497, run_time=1.5),
                                   sides.count_to(500, run_time=1.5)),
                  glint(rungs[0]),
                  m.FadeIn(great),
                  cues=("If it were so", "pedigree and arithmetic",
                        "the four hundred and ninety-seventh descendant",
                        "an Equilateral Triangle", "five hundred sides"))
        self.line("s11.021",
                  m.FadeOut(*hyp, dashed, dots, great, counters),
                  cues=("not the case",))

        # area B: two decrees on one chart
        g = (np.exp(2.4) - 1.0)

        def grow(t: float) -> float:
            return (np.exp(2.4 * t) - 1.0) / g

        chart = dg.plot(lambda t: 5.2 * grow(t), x=(0.0, 1.0), y=(0.0, 5.5), origin=p(7.0, -2.6),
                        width=8.2, height=5.5, xlabel="generations", caption="development")
        chart.development = chart.curve
        chart.add_curve(lambda t: 5.0 - 4.6 * grow(t), color=st.STONE, caption="fertility",
                        name="fertility")
        self.line("s11.022a",
                  m.AnimationGroup(self.pan(DECREES_C, run_time=4.2), m.Create(chart.axes),
                                   m.FadeIn(chart.xlabel)),
                  m.AnimationGroup(m.Create(chart.development, run_time=3.0),
                                   m.FadeIn(chart.development.caption)),
                  cues=("prescribes two antagonistic decrees",
                        "development shall proceed at an accelerated pace"))
        self.line("s11.022b",
                  m.Create(chart.fertility, run_time=2.6),
                  m.FadeIn(chart.fertility.caption),
                  cues=("in the same proportion", "less fertile"))

        # area C: the home of a Polygon of five hundred sides
        house = world.House(p(25.0, 0.3), R=3.5)
        father = fg.make("polygon:500", heading=SOUTH).move_to(p(25.0, 0.8))
        father_read = dg.readout("500 sides", p(29.4, 0.8))
        children = [fg.make("polygon:500", R=0.32, heading=NORTH).move_to(p(x, -1.5)).hypothetical()
                    for x in (24.1, 25.0, 25.9)]
        self.line("s11.023",
                  self.pan(HOME_C, run_time=4.2),
                  m.AnimationGroup(m.Create(house, run_time=1.6), father.appear(),
                                   m.FadeIn(father_read)),
                  m.AnimationGroup(*(m.FadeIn(c) for c in children),
                                   later(1.0, m.FadeOut(children[0], children[2]))),
                  m.Indicate(children[1], scale_factor=1.0, color=st.EDGE),
                  cues=("Consequently", "four or five hundred sides", "it is rare to find a son",
                        "more than one is never seen"))
        son = fg.make("polygon:550", R=0.32, heading=NORTH).move_to(p(25.0, -1.5))
        son_read = dg.readout("550 sides", p(29.4, -1.5))
        son_600 = dg.readout("600 sides", p(29.4, -1.5))
        step = dg.arrow(p(29.4, 0.45), p(29.4, -1.15))
        hundred = dg.readout("+100", p(30.6, -0.35))
        self.line("s11.024",
                  m.ReplacementTransform(children[1], son),
                  m.FadeIn(son_read),
                  m.AnimationGroup(swap(son_read, son_600), m.GrowArrow(step), m.FadeIn(hundred)),
                  cues=("the son of a five-hundred-sided Polygon", "five hundred and fifty",
                        "six hundred sides"))

    # Shot 7 ─ the Neo-Therapeutic Gymnasium (s11.025 to s11.027) ────────────────────────
    def shot_gymnasium(self) -> None:
        self.clear_shot()
        self.shot(p(436, 140), 64.0)
        gym = world.building("gymnasium", GYM, R=12)
        cemetery = world.building("cemetery", CEMETERY, R=40)
        empty = (1, 3, 7)                           # the empty ring cots: 55°, 145°, 325°
        infants = ring_infants(gym)
        cot_c = gym.cot_centers[0]
        starts = [p(416.6, 141.7), p(416.2, 140.0), p(416.6, 138.3)]
        stations = [cot_c + p(0.0, 1.25), cot_c + p(-1.25, 0.0), cot_c + p(0.0, -1.25)]
        physicians = [fg.make("pentagon", heading=_angle(b - a)).move_to(a)
                      for a, b in zip(starts, stations)]
        self.add(gym, cemetery, *infants, *physicians)
        infant = fg.make("polygon:200", R=0.25, heading=NORTH).move_to(cot_c)
        self.line("s11.025",
                  m.AnimationGroup(*(ph.walk_to(q, end_heading=_angle(cot_c - q))
                                     for ph, q in zip(physicians, stations))),
                  infant.appear(),
                  cues=("Art also steps in", "the higher Evolution"))

        W = 22.4                                    # the lens frame, 0.4 u wider than HOUSE
        H = st.Shot(W)
        lens = dg.magnifier(infant.copy().restroke(H), east_point(infant), zoom=40,
                            radius=1.5, at=p(424.8, 142.4), vertices=True, shot=H).fatten_dots(1.8)
        sides = dg.readout("200 sides", p(424.8, 139.95), shot=H)  # clear of the lower tangent
        infant400 = fg.make("polygon:400", R=0.25, heading=NORTH).move_to(cot_c)
        infant400.restroke(H)
        lens400 = dg.magnifier(infant400.copy(), east_point(infant400), zoom=40, radius=1.5,
                               at=p(424.8, 142.4), vertices=True, shot=H).fatten_dots(1.8)
        blinks = [flash(q, radius=0.08, length=0.07, px=1.5, shot=H) for q in lens.midpoints()]
        # the frame lands 0.8 u north of the script's (421.5, 140.8), where the infants of the
        # 100° and 235° ring cots lay across its top and bottom edges, and 0.4 u wider than the
        # script's HOUSE. At HOUSE width the 100° cot at the end of s11.027's breath (0.24 u
        # down, 1.1 % in) and the empty 325° cot at the frame's rest each came within 0.04 u of
        # an edge and read as touching it. At 22.4 u each keeps 0.15 u, the breath never comes
        # closer than HOUSE, and the 235° and 280° cots stay out of the frame
        self.line("s11.026",
                  self.zoom(W, p(421.5, 141.6), run_time=2.4),
                  m.AnimationGroup(m.FadeIn(lens, scale=0.8), m.FadeIn(sides)),
                  m.LaggedStart(*blinks, lag_ratio=0.08),
                  m.AnimationGroup(m.ReplacementTransform(infant, infant400),
                                   m.ReplacementTransform(lens, lens400)),
                  m.Indicate(sides, scale_factor=1.15, color=st.EDGE),
                  cues=("Our physicians have discovered", "the small and tender sides",
                        "can be fractured", "his whole frame re-set", "two or three hundred sides"))

        base = p(416.4, 139.5)
        roll = scroll(base, height=3.0, rows=20)
        roll2 = scroll(base, height=6.0, rows=40)
        prog = st.text("progenitors", 36, italic=True, color=st.STONE)
        prog.move_to(p(416.4, 139.5 - 0.12 - prog.height / 2)).set_z_index(st.Z.OVER)
        count = dg.readout("200", p(416.4, float(prog.get_bottom()[1]) - 0.33))
        count400 = dg.readout("400", count.get_center())
        sides400 = dg.readout("400 sides", sides.get_center())
        self.line("s11.027",
                  m.AnimationGroup(m.FadeIn(roll), m.FadeIn(prog), m.FadeIn(count)),
                  m.LaggedStart(*(m.Indicate(gym.cots[1 + k], scale_factor=1.0, color=st.EDGE)
                                  for k in empty), lag_ratio=0.3),
                  swap(sides, sides400),
                  m.AnimationGroup(m.ReplacementTransform(roll, roll2), swap(count, count400)),
                  infant400.luster_to(1.1),
                  cues=("by no means always", "serious risk",
                        "overleaps two or three hundred generations", "doubles at a stroke",
                        "the nobility of his descent"))
        # silence: the bed fades under the 2.0 s pause (sound.md: stop before s11.028)
        self.bed_stop("music", fade=2.0, at=self.time_of("s11.027", "his descent", edge="end"))

    # Shot 8 ─ the Cemetery, in silence (s11.028, s11.029) ───────────────────────────────
    def shot_cemetery(self) -> None:
        self.clear_shot()
        start = p(457.0, 139.25)
        self.shot(start, st.HOUSE)
        cemetery = world.building("cemetery", CEMETERY, R=40)
        marker = m.VectorizedPoint(start)
        self.add(cemetery, marker)
        speed = 1.5
        t0 = float(self.time)
        t_end = self.predict("s11.029", "survives", edge="end") + 0.35 + 1.5
        self.follow(marker, lag=0.5, deadzone=0.0)
        # the run of ten places (nine stones and the gap) nearest the frame's middle when
        # "one out of ten" is said
        t_cue = self.predict("s11.029", "one out of ten")
        x_mid = float(start[0]) + speed * (t_cue - t0) - speed * 0.5
        in_row = [i for i, q in enumerate(cemetery.slots) if abs(float(q[1]) - 139.25) < 1e-6]
        gaps = [i for i in in_row if cemetery._gap(i) and i - 9 >= in_row[0]]
        g = min(gaps, key=lambda i: abs(float(cemetery.slots[i][0]) - 5.4 - (x_mid + 1.5)))
        xs = [float(cemetery.slots[i][0]) for i in range(g - 9, g + 1)]
        brk = bracket(xs[0] - 0.42, xs[-1] + 0.42, 139.25 - 0.18)
        tick = world.Lines([[p(xs[-1], 139.25 - 0.13), p(xs[-1], 139.25 + 0.13)]],
                           role="partition", color=st.EDGE, opacity=0.55)
        tick.set_z_index(st.Z.UNDER)
        self.line("s11.028", self.drift(marker, p(speed, 0.0), duration=t_end - t0 + 0.5),
                  breathe=False)
        self.line("s11.029", m.AnimationGroup(m.Create(brk), m.FadeIn(tick)),
                  cues=("one out of ten",), breathe=False)
        self.unfollow()

    # Shots 9 and 10 ─ the gate; one year (s11.030a to s11.032) ──────────────────────────
    def shot_gate(self) -> None:
        self.clear_shot()
        self.shot(p(400, 140), st.STREET)
        gym = world.building("gymnasium", GYM, R=12)
        cemetery = world.building("cemetery", CEMETERY, R=40)
        self.add(gym, cemetery, *ring_infants(gym))
        noble = fg.make("polygon:199", heading=EAST).move_to(p(400.0, 141.4))
        wife = fg.Woman(heading=NORTH).move_to(p(400.0, 140.2))
        infant = fg.make("polygon:200", R=0.25, heading=EAST).move_to(p(401.2, 140.4))
        noble_read = dg.readout("199 sides", p(400.0, 143.2))
        self.line("s11.030a",
                  m.AnimationGroup(wife.swaying("tick"), noble.appear(), wife.appear(),
                                   infant.appear()),
                  m.FadeIn(noble_read),
                  cues=("the parental ambition", "on the fringe of the Circular class"))

        days, days_group = screen_counter(0, "days")  # a newborn: from 0, "1 day" on the way
        self.add_to_screen(days_group)
        days_group.set_opacity(0.0)
        self.line("s11.030b",
                  m.AnimationGroup(glint(infant, luster=1.8, eye=1.4), reveal(days_group)),
                  m.AnimationGroup(m.FadeOut(noble_read),
                                   noble.walk_to(p(405.6, 141.4), speed=fg.HURRY),
                                   infant.walk_to(p(410.0, 140.4), speed=fg.HURRY),
                                   days.count_to(27, run_time=4.4, rate_func=m.linear,
                                                 words=days_group[1])),
                  noble.turn_to(WEST),
                  cues=("his first-born son", "the Circular Neo-Therapeutic Gymnasium",
                        "the age of a month"))

        year, year_group = screen_counter(0, "days")
        self.add_to_screen(year_group)
        year_group.set_opacity(0.0)
        self.line("s11.031",
                  m.AnimationGroup(self.zoom(60.0, p(415, 140), run_time=2.0),
                                   m.FadeOut(days_group, run_time=0.6),
                                   later(0.3, reveal(year_group))),
                  year.count_to(365, run_time=1.6, rate_func=m.linear),
                  cues=("One year", "success or failure"))
        self.line("s11.032",
                  m.AnimationGroup(self.pan(p(466, 140), run_time=4.0),
                                   m.FadeOut(year_group, run_time=0.8)),
                  new_stone(cemetery),
                  cues=("At the end of that time", "added one more to the tombstones"))
        self.shot_procession(noble, wife, infant)

    # Shot 11 ─ the glad procession, and the line at the gate (s11.033, s11.034) ─────────
    def shot_procession(self, noble0: fg.Figure, wife0: fg.Woman, infant0: fg.Figure) -> None:
        # No cut: s11.032 to s11.034 is one sentence of the book (bible § 8.2, ruling 7), so
        # the camera pans back from the Cemetery to the gate. While the frame is on the
        # Cemetery, a year on, the parents stand waiting at the gate and the procession forms
        # inside it (all out of the frame); the Gymnasium, its cots, and the Cemetery with its
        # new stone stay as they are.
        wife0.unsway()
        self.remove(noble0, wife0, infant0)
        noble = fg.make("polygon:199", heading=EAST).move_to(p(405.6, 142.8))
        wife = fg.Woman(heading=NORTH).move_to(p(405.6, 141.6))
        child = fg.Priest(R=0.25, sides=400, heading=WEST).move_to(p(411.4, 140.0))
        bearers = [fg.make("pentagon", heading=WEST).move_to(p(x, 140.0))
                   for x in (409.0, 410.2, 412.6, 413.8)]
        procession = [bearers[0], bearers[1], child, bearers[2], bearers[3]]
        for f in (noble, wife, *procession):
            f.restroke()
        self.add(noble, wife, *procession)
        # at the frame's width (60): the true count under the procession's head, clear of the
        # Gymnasium's wall (x 408.2); the courtesy device to its west, never over it
        true_count = dg.readout("400 sides", p(403.6, 138.0))
        courtesy = dg.courtesy("Circle", p(395.4, 138.0), label="by courtesy")
        courtesy.shift(p(float(true_count.get_left()[0]) - 0.7 - float(courtesy.get_right()[0]),
                         0.0))
        self.bed("bed_home", gain=-3, fade=2)
        self.line("s11.033",
                  m.AnimationGroup(self.pan(GATE_C, run_time=4.4), wife.swaying("tick")),
                  m.AnimationGroup(*(f.walk_to(f.centroid() + 4.8 * m.LEFT, speed=fg.STROLL)
                                     for f in procession)),
                  m.AnimationGroup(noble.look_to(eye=1.4, luster=1.2), wife.eye_to(1.4),
                                   noble.face(p(406.6, 140.0))),
                  m.FadeIn(true_count),
                  m.FadeIn(courtesy),
                  cues=("but on rare occasions", "a glad procession", "exultant parents",
                        "no longer a Polygon, but a Circle", "at least by courtesy"))

        rng = np.random.default_rng(1134)
        queue = []
        for k in range(12):
            xf = 404.35 - 1.75 * k
            father = fg.make(f"polygon:{int(rng.integers(10, 21))}", heading=EAST)
            father.move_to(p(xf, 138.2))
            son = fg.make("polygon:200", R=0.25, heading=EAST).move_to(p(xf + 0.85, 138.2))
            queue.append((father, son))
        family = [noble, wife, *procession]
        self.line("s11.034",
                  m.AnimationGroup(m.FadeOut(true_count, courtesy),
                                   *(f.walk_to(f.centroid() + p(-3.0, 1.8), speed=0.7)
                                     for f in family)),
                  m.LaggedStart(*(m.AnimationGroup(fa.appear(), so.appear())
                                  for fa, so in queue), lag_ratio=0.15, run_time=2.4),
                  self.zoom(110.0, p(436, 140), run_time=4.5),
                  cues=("so blessed a result", "multitudes of Polygonal parents",
                        "similar domestic sacrifices"), pause=0)
        self.bed_stop("music", fade=1.0, at=self.word_time("dissimilar issue"))
        self.beat(3.0)  # the line's 3.0 s pause on the wide frame, in silence, breathing
