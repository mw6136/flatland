"""§ 7, Of Irregular Figures (script/s07.md).

Two parts, cut at the paragraph boundary s07.022b / s07.023 (film/lines/s07.json):

    S07A  s07.000 to s07.022b  ¶ 1 to ¶ 5: the line-up and its equal-side marks; sizes and the
          perimeters unrolled into bars under one bracket, *about 3 ft* (ruling 10); if sides
          were unequal (a hypothetical twin, the strip turned unreadable); the lunch in the strip
          and then from above, a parallelogram jammed in the Men's door; the surveys; the crowd
          and the panic, flashes and broken lines.
    S07B  s07.023 to s07.046b  ¶ 6 to ¶ 8: the Law; the reformers' plea as one life (birth,
          youth, inspection, the Government Office); the rebuttal in brisk scenes (the beam, the
          man with a triangular front, the doors, the ticket-collector, the militia, the shop);
          the Via Media (half a degree, forty-five minutes, the surgeons, the Medical Board);
          the last sentence over a still frame, then black.

Draft:  python tools/draft.py S07A          (frames per line, storyboards, layout report)
Mix:    python tools/check_mix.py S07A
"""

from __future__ import annotations

import numpy as np
import manimgx as m

from flatland import cards
from flatland import diagram as dg
from flatland import figures as fg
from flatland import sight
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_STANDARD, FOG_STREET, Thing
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180


# ── small helpers (scene code: docs/library.md § 19) ───────────────────────────────────────


def _unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, float)
    return v / max(float(np.linalg.norm(v)), 1e-12)


def _u(angle: float) -> np.ndarray:
    return np.array([np.cos(angle), np.sin(angle), 0.0])


def _wrap(a: float) -> float:
    return (a + np.pi) % (2 * np.pi) - np.pi


def _angle_at(v: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    """The angle at `v` between the directions to `a` and `b`, in degrees."""
    x, y = _unit(a - v), _unit(b - v)
    return float(np.degrees(np.arccos(np.clip(np.dot(x, y), -1.0, 1.0))))


def _seg_dist(q: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    ab = b - a
    t = float(np.clip(np.dot(q - a, ab) / max(float(np.dot(ab, ab)), 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(q - (a + t * ab)))


def _rounded_angles(verts: np.ndarray) -> list[int]:
    """The polygon's angles in whole degrees, rounded so that they add up to (n − 2) 180°, as a
    polygon's do (largest remainders): rounded one by one, the inspection's quadrilateral read
    82°, 80°, 101°, and 98°, 361° in all."""
    V = np.asarray(verts, float)
    n = len(V)
    raw = [_angle_at(V[i], V[i - 1], V[(i + 1) % n]) for i in range(n)]
    out = [int(np.floor(a)) for a in raw]
    short = (n - 2) * 180 - sum(out)
    for i in sorted(range(n), key=lambda j: raw[j] - out[j], reverse=True)[:max(short, 0)]:
        out[i] += 1
    return out


def _corner_readouts(verts: np.ndarray, *, shot: st.Shot | None = None, margin: float = 0.08,
                     start: float = 0.5, arc: float = 0.22) -> list[m.Mobject]:
    """A readout of the true angle at each corner of a polygon, inside it along the corner's
    bisector, at the smallest inset (from `start`) that keeps the text `margin` clear of
    every side and of the corner's arc of radius `arc` (dg.angle_mark puts its label at a
    fixed inset, which crowds acute corners and crosses the arc)."""
    V = np.asarray(verts, float)
    n = len(V)
    degs = _rounded_angles(V)
    out = []
    for i in range(n):
        v, a, b = V[i], V[i - 1], V[(i + 1) % n]
        text = dg.degrees(degs[i])
        r = dg.readout(text, v, shot=shot)
        hw, hh = r.width / 2, r.height / 2
        bis = _unit(_unit(a - v) + _unit(b - v))
        inset = start
        for inset in np.arange(start, 1.2, 0.01):
            c = v + inset * bis
            corners = [c + np.array([sx * hw, sy * hh, 0.0]) for sx in (-1, 1) for sy in (-1, 1)]
            near = float(np.hypot(max(abs(v[0] - c[0]) - hw, 0.0), max(abs(v[1] - c[1]) - hh, 0.0)))
            if (min(_seg_dist(q, V[j], V[(j + 1) % n]) for q in corners for j in range(n)) >= margin
                    and near >= arc + 0.06):
                break
        r.move_to(v + inset * bis)
        out.append(r)
    return out


def _corner_arcs(verts: np.ndarray, *, radius: float, shot: st.Shot | None = None) -> list[m.Mobject]:
    """`dg.angle_mark` arcs (no label) at each corner of a polygon."""
    V = np.asarray(verts, float)
    n = len(V)
    return [dg.angle_mark(V[i], V[i - 1], V[(i + 1) % n], radius=radius, shot=shot)
            for i in range(n)]


def _path(points: list[np.ndarray]) -> m.VMobject:
    """A plain path through points (for `MoveAlongPath`)."""
    vm = m.VMobject()
    vm.set_points_as_corners([np.asarray(q, float) for q in points])
    vm.set_stroke(width=0, opacity=0)
    vm.set_fill(opacity=0)
    return vm


def _round_trip(dot: m.Mobject, corners: list[np.ndarray], start: int, run_time: float,
                flash: float = 0.1, fade_in: bool = False) -> m.Animation:
    """A contact dot running once round a polygon from one corner, flashing at each corner it
    reaches (bible § 2.7's feeling, made tedious). With `fade_in` the dot joins the scene as
    it starts (an animation's mobject that nothing introduces joins at its play's start)."""
    n = len(corners)
    loop = [np.asarray(corners[(start + k) % n], float) for k in range(n + 1)]
    lengths = [float(np.linalg.norm(loop[k + 1] - loop[k])) for k in range(n)]
    total = sum(lengths)
    parts: list[m.Animation] = []
    if fade_in:
        dot.move_to(loop[0])
        parts.append(m.FadeIn(dot, run_time=0.2))
    parts.append(m.MoveAlongPath(dot, _path(loop), run_time=run_time, rate_func=m.linear))
    t = 0.0
    for k in range(n):
        t += lengths[k] / total * run_time
        parts.append(m.Succession(m.Wait(max(t - 0.05, 1e-3)),
                                  m.Flash(loop[k + 1], color=st.EDGE, flash_radius=flash,
                                          line_length=0.12, run_time=0.5)))
    return m.AnimationGroup(*parts)


def _dashes(poly: np.ndarray, period: float, count: int, duty: float = 0.5,
            samples: int = 4) -> list[np.ndarray]:
    """`count` equal dashes along an open polyline (a dash at each end), each sampled at
    `samples` points, so every state of a tween has the same structure (its keys)."""
    seg = np.linalg.norm(np.diff(poly, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(cum[-1])
    k = int(count)
    on, off = period * duty, period * (1 - duty)
    s = total / (k * on + (k - 1) * off)
    out = []
    for j in range(k):
        a = j * (on + off) * s
        ts = np.linspace(a, a + on * s, samples)
        out.append(np.column_stack([np.interp(ts, cum, poly[:, d]) for d in range(3)]))
    return out


def _dash_mob(dashes: list[np.ndarray], *, width: float, color=st.STONE) -> m.VMobject:
    vm = m.VMobject()
    for d in dashes:
        vm.start_new_path(d[0])
        vm.add_points_as_corners(list(d[1:]))
    vm.set_fill(opacity=0)
    vm.set_stroke(color, width=width, opacity=1.0)
    vm.set_z_index(st.Z.OVER)
    return vm


def _chain(verts: np.ndarray, start: np.ndarray, alpha: float, direction: float = 0.0,
           pieces: int = 3) -> np.ndarray:
    """A closed outline opened at its first corner and straightened by `alpha` (0: the
    outline, 1: a straight bar from `start` along `direction`), each side keeping its length:
    the turns between the sides relax to nothing while the chain swings to the bar."""
    V = np.vstack([verts, verts[:1]])
    sides = np.diff(V, axis=0)
    L = np.linalg.norm(sides, axis=1)
    phi = np.arctan2(sides[:, 1], sides[:, 0])
    turns = np.array([_wrap(phi[i] - phi[i - 1]) for i in range(1, len(phi))])
    cum = np.concatenate([[0.0], np.cumsum(turns)])
    theta0 = phi[0] + alpha * _wrap(direction - phi[0])
    dirs = theta0 + (1.0 - alpha) * cum
    p0 = (1.0 - alpha) * V[0] + alpha * np.asarray(start, float)
    pts = [p0]
    for d, l in zip(dirs, L):
        for j in range(1, pieces + 1):
            pts.append(pts[-1] + (l / pieces) * _u(d))
    return np.array(pts)


def _unroll(verts: np.ndarray, start: np.ndarray, *, shot: st.Shot, run_time: float = 2.0,
            keys: int = 14) -> tuple[m.Animation, m.VGroup]:
    """`dg.unroll` as scene code (script/s07.md LR3, docs/library.md § 17): a dashed `STONE`
    copy of a perimeter opens at the front corner and straightens onto a bar from `start`
    eastward, keeping its length; then the plain bar with end ticks takes its place. Returns
    the animation and the bar (left in the scene)."""
    width = shot.sw(1.5)
    period = shot.u(12.0)
    total = float(np.sum(np.linalg.norm(np.diff(np.vstack([verts, verts[:1]]), axis=0), axis=1)))
    count = max(1, int(round((total + period / 2) / period)))
    states = [_dash_mob(_dashes(_chain(verts, start, a), period, count), width=width)
              for a in np.linspace(0.0, 1.0, keys)]
    cord = states[0].copy()
    a, b = np.asarray(start, float), np.asarray(start, float) + np.array([total, 0.0, 0.0])
    tick = shot.u(10.0)
    # a styled group (world.Sketch), not a VGroup: in a zoom's play the scene adds a restroke
    # follower for each styled mobject an introducer brings in, and for a plain group those are
    # its parts, which then joined the scene at the play's start (the bars showed during the
    # zoom of s07.006, before their cords unrolled); a Sketch is followed whole, as FadeIn
    # brings it in
    bar = world.Sketch(dg.segment(a, b, shot=shot),
                       dg.segment(a + np.array([0, -tick, 0]), a + np.array([0, tick, 0]), shot=shot),
                       dg.segment(b + np.array([0, -tick, 0]), b + np.array([0, tick, 0]), shot=shot))
    anim = m.Succession(
        m.FadeIn(cord, run_time=0.25),                     # it joins the scene as it starts
        m.Transform(cord, keys=(None, *states[1:]), run_time=run_time, rate_func=m.smooth),
        m.AnimationGroup(m.FadeOut(cord, run_time=0.3), m.FadeIn(bar, run_time=0.3)))
    return anim, bar


def _planned(fig: fg.Figure, center: np.ndarray, heading: float, make) -> m.Animation:
    """A motion of `fig` made as if it stood at `center` facing `heading`: a motion's run time
    is planned when it is written, from where the figure then stands, while it moves from
    where the figure is when it begins; so a second motion in a `Succession` is written from
    the pose the first will leave it in (otherwise it is stretched or squeezed)."""
    c0, h0 = fig.centroid(), fig.heading
    fig.rotate(heading - h0, about_point=c0)
    fig.shift(np.asarray(center, float) - c0)
    try:
        anim = make()
    finally:
        fig.shift(c0 - np.asarray(center, float))
        fig.rotate(h0 - heading, about_point=c0)
    return anim


def _jerk(fig: fg.Figure, d: np.ndarray, run_time: float = 0.3) -> m.Animation:
    return fig.animate(run_time=run_time).shift(d)


def _scatter(n: int, area: tuple[float, float, float, float], keep_out: tuple[float, float, float, float],
             radii: list[float], seed: int, gap: float = 0.5) -> list[np.ndarray]:
    """Seeded places in `area` outside the rectangle `keep_out`, clear of each other."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = area
    kx0, ky0, kx1, ky1 = keep_out
    placed: list[tuple[np.ndarray, float]] = []
    for i in range(n):
        r = radii[i]
        q = None
        for _ in range(4000):
            c = np.array([rng.uniform(x0 + r, x1 - r), rng.uniform(y0 + r, y1 - r), 0.0])
            if kx0 - r - gap < c[0] < kx1 + r + gap and ky0 - r - gap < c[1] < ky1 + r + gap:
                continue
            if any(np.linalg.norm(c - o) < r + ro + gap for o, ro in placed):
                continue
            q = c
            break
        if q is None:
            raise ValueError(f"no room for member {i} of the crowd")
        placed.append((q, r))
    return [q for q, _ in placed]


def _anchor(scene: FlatScene) -> m.Animation:
    """A no-op frame move (a 0.2 s pan to where the frame is) for a line's first words, when the
    line's camera move comes on a later cue: in a play where figure tweens run before a later
    pan or zoom begins, ManimGX lays the static screen layer (the ground's lift) out at the
    move's end from the play's start, and the frame shows bare background (measured in this
    file's drafts: s07.019, s07.040, s07.042); a frame tween begun with the play keeps it in
    place."""
    x0, y0, x1, y1 = scene.view_rect()
    return scene.pan(p((x0 + x1) / 2, (y0 + y1) / 2), run_time=0.2)


def _to_outline(eye: np.ndarray, fig: fg.Figure, gap: float = 0.08) -> np.ndarray:
    """Where a line of sight from `eye` toward a figure's centroid should stop: `gap` short of
    the first side it meets (a sight line to the centroid ran on inside the figure)."""
    eye = np.asarray(eye, float)
    c, V = fig.centroid(), fig.vertices()
    d = _unit(c - eye)
    hit = float(np.linalg.norm(c - eye))
    for i in range(len(V)):
        a, b = V[i], V[(i + 1) % len(V)]
        e = b - a
        den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-12:
            continue
        w = a - eye
        t = (w[0] * e[1] - w[1] * e[0]) / den
        u = (w[0] * d[1] - w[1] * d[0]) / den
        if t > 0 and -1e-9 <= u <= 1 + 1e-9:
            hit = min(hit, t)
    return eye + max(hit - gap, 0.0) * d


def _tracking(build, *, px: float = 1.5) -> m.VMobject:
    """A `STONE` diagram line through `build()`'s points, rebuilt every frame (an updater): an
    instrument that keeps to a figure while it is reshaped. Made unseen; `_fade` shows it."""
    line = st.polyline(build(), px=px, color=st.STONE)
    line.set_z_index(st.Z.OVER)
    line.set_stroke(opacity=0.0)
    line.add_updater(lambda mob: mob.set_points_as_corners([np.asarray(q, float) for q in build()]))
    return line


def _fade(mobs: list[m.VMobject], a0: float, a1: float, *, run_time: float = 0.4) -> m.Animation:
    """The stroke opacity of `mobs` from `a0` to `a1`, nothing else touched (their points
    belong to their updaters, which a fade's keyframes would override)."""
    def step(_: m.Mobject, a: float) -> None:
        for x in mobs:
            x.set_stroke(opacity=a0 + (a1 - a0) * a)

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time, remover=True)


def _wall_segments(house: m.Mobject) -> list[tuple[np.ndarray, np.ndarray]]:
    """A house's drawn straight segments (walls, roof, jambs), from its paths' points."""
    out = []
    for leaf in house.family_members_with_points():
        pts = leaf.points
        for i in range(0, len(pts) - 3, 4):
            if np.linalg.norm(pts[i + 3] - pts[i]) > 1e-6:
                out.append((pts[i], pts[i + 3]))
    return out


def _first_contact(fig: fg.Figure, start: np.ndarray, direction: np.ndarray,
                   walls: list[tuple[np.ndarray, np.ndarray]], *, reach: float = 3.0,
                   step: float = 0.002) -> float:
    """How far a figure's centroid can glide from `start` along `direction` (its pose
    otherwise kept) before its outline first meets one of `walls`."""
    def crosses(a, b, c, d) -> bool:
        def side(p_, q, r):
            return (q[0] - p_[0]) * (r[1] - p_[1]) - (q[1] - p_[1]) * (r[0] - p_[0])
        return side(a, b, c) * side(a, b, d) <= 0 and side(c, d, a) * side(c, d, b) <= 0

    V0 = fig.vertices() - fig.centroid()
    d = _unit(direction)
    for s in np.arange(0.0, reach, step):
        V = V0 + np.asarray(start, float) + s * d
        n = len(V)
        if any(crosses(V[i], V[(i + 1) % n], c, e) for i in range(n) for c, e in walls):
            return max(float(s) - step, 0.0)
    return reach


# ── S07A ──────────────────────────────────────────────────────────────────────────────────


class S07A(FlatScene):
    """¶ 1 to ¶ 5: equal sides; size and age; if sides were unequal; the lunch; the panic."""

    section = "s07"
    start_width = st.ROOM
    start_center = (0.0, 0.4)

    def construct(self) -> None:
        self.part_open()                                   # the § 7 card over card_flat
        self.beat(0.5)                                     # the bare parade ground breathing
        self.shot_line_up()
        self.shot_unequal()
        self.shot_lunch()
        self.shot_panic()
        self.part_close()                                  # to the ground; the bed is carried

    def plan_blind(self, on: bool, *, run_time: float = 1.2) -> m.Animation:
        """`FlatMixin.blind` (script/s07.md LR2) as a world rectangle of the bare ground, 1.3
        times the frame, at z 19, over the plan and under the strip's backing (film/s06.py
        `_S06.plan_blind`). The library's blind is a static member of the screen layer, and its
        fill tween, played in the breathing s07.016, was left behind by the frame and moved the
        ground's lift with it. In the final render a band at the frame's bottom, up to 16 px
        tall at 1080p, showed the plan through the blind, the strip shrank by 1.4 %, and after
        the blind lifted the frame's top and right edges stayed bare until s07.017's end. A
        world rectangle is not in the frame's family, and the breath never reaches its edges."""
        rect = getattr(self, "_world_blind", None)
        if rect is None or rect not in self.mobjects:
            rect = m.Rectangle(width=1.3 * self._frame_width(), height=1.3 * self._frame_height(),
                               stroke_width=0)
            rect.set_fill(getattr(self, "background", st.GROUND), opacity=0.0)
            rect.move_to(self._frame_center()).set_z_index(19)
            self.add(rect)
            self._world_blind = rect
        alpha = 1.0 if on else 0.0
        return m.Transform(rect, keys=(None, lambda r: r.set_fill(opacity=alpha)), run_time=run_time)

    # ── shot 2 and shot 3: the line-up; sizes ─────────────────────────────────────────────
    def shot_line_up(self) -> None:
        xs = [-5.55 + 1.85 * k for k in range(7)]
        woman = fg.Woman(heading=NORTH).move_to(p(xs[0], 0.4))
        artisan = fg.Isosceles(30.0, heading=NORTH, title="an Artisan").move_to(p(xs[1], 0.4))
        tradesman = fg.make("tradesman", heading=NORTH).move_to(p(xs[2], 0.4))
        square = fg.character("square", heading=NORTH).move_to(p(xs[3], 0.4))
        pentagon = fg.make("pentagon", heading=NORTH).move_to(p(xs[4], 0.4))
        hexagon = fg.make("hexagon", heading=NORTH).move_to(p(xs[5], 0.4))
        decagon = fg.make("polygon:10", heading=NORTH).move_to(p(xs[6], 0.4))
        row = [woman, artisan, tradesman, square, pentagon, hexagon, decagon]
        foundation = dg.segment(p(-6.4, -0.55), p(6.4, -0.55))
        # a line, but not a straight one: two dashed halves with a 25° kink beside the Woman
        half = 0.5
        kink = p(-4.62 + half * np.sin(12.5 * DEG) / 2, 0.4)
        low = kink + half * np.array([-np.sin(12.5 * DEG), -np.cos(12.5 * DEG), 0.0])
        high = kink + half * np.array([-np.sin(12.5 * DEG), np.cos(12.5 * DEG), 0.0])
        bent = m.VGroup(st.dashed(low, kink), st.dashed(kink, high))

        self.bed("bed_irreg", carry=True)                  # cue sheet: from s07.001, carried
        self.line("s07.001",
                  m.LaggedStart(*(f.appear() for f in row), lag_ratio=0.35),
                  m.Create(foundation),
                  m.LaggedStart(*(m.Succession(f.luster_to(1.2, run_time=0.4),
                                               f.luster_to(1.0, run_time=0.4)) for f in row),
                                lag_ratio=0.2),
                  cues=("Throughout the previous pages", "a distinct and fundamental proposition",
                        "a Regular Figure"))

        apex, base_l, base_r = artisan.vertices()
        artisan_marks = m.VGroup(dg.equal_marks([base_l, apex]), dg.equal_marks([apex, base_r]))
        self.line("s07.002",
                  m.Create(bent),
                  m.AnimationGroup(m.FadeOut(bent), woman.luster_to(1.2)),
                  m.Create(artisan_marks),
                  cues=("not only be a line", "but a straight line", "two of his sides equal"))

        trade_marks = dg.equal_marks(tradesman.vertices(), count=1)
        square_marks = dg.equal_marks(square.vertices(), count=1)
        poly_marks = [dg.equal_marks(f.vertices(), count=1) for f in (pentagon, hexagon, decagon)]
        self.line("s07.003",
                  m.Create(trade_marks),
                  m.Succession(square.luster_to(1.3), square.luster_to(1.0)),
                  m.Create(square_marks),
                  m.LaggedStart(*(m.Create(mk) for mk in poly_marks), lag_ratio=0.3),
                  cues=("three sides equal", "Lawyers", "four sides equal",
                        "all the sides must be equal"))

        # ¶ 2: size goes with age
        marks = [artisan_marks, trade_marks, square_marks, *poly_marks]
        self.line("s07.004",
                  m.AnimationGroup(*(m.FadeOut(mk) for mk in marks),
                                   self.zoom(st.CLOSE, p(-4.45, -1.65), run_time=2.1)),
                  cues=("the age of the individual",))

        close = st.Shot(st.CLOSE)
        ruler = dg.ruler(p(-5.0, -2.0), p(-3.909, -2.0), inches=True, shot=close)
        ticks, figures, unit = list(ruler.submobjects)     # its figures go as the frame widens
        ruler.remove(ticks, figures, unit)
        figures.shift(close.u(6.0) * m.UP)                 # clear of the ticks (dg.ruler sets 8 px)
        unit.shift(close.u(6.0) * m.DOWN)
        newborn = fg.Woman(length=1.0 / 11.0, heading=EAST, title="a newborn girl")
        newborn.move_to(p(-5.0 + 0.5 / 11.0, -1.7))
        self.line("s07.005",
                  m.AnimationGroup(m.Create(ticks), m.FadeIn(figures), m.FadeIn(unit),
                                   newborn.appear()),
                  newborn.grow(12.0, about=p(-5.0, -1.7), run_time=2.0),
                  cues=("about an inch long", "a tall adult Woman"))

        room = st.Shot(st.ROOM)                            # the shot the bars are read in
        priest = fg.Priest(heading=NORTH).move_to(p(7.4, 0.4))
        males = [tradesman, square, hexagon, decagon]
        outlines = [f.vertices() for f in males]
        c, front = priest.centroid(), priest.front()
        a0 = float(np.arctan2(*(front - c)[1::-1]))
        outlines.append(np.array([c + 0.52 * _u(a0 + 2 * np.pi * k / 96) for k in range(96)]))
        rolls = [_unroll(v, p(-1.64, y), shot=room, run_time=1.6)
                 for v, y in zip(outlines, (-1.6, -1.9, -2.2, -2.5, -2.8))]
        bars = [b for _, b in rolls]
        ends = [float(b[0].get_right()[0]) for b in bars]
        lo, hi, yb, hook = min(ends), max(ends), -3.05, 0.1
        bracket = st.polyline([p(lo, yb + hook), p(lo, yb), p(hi, yb), p(hi, yb + hook)], px=1.5,
                              color=st.STONE, shot=room)
        about = st.text("about 3 ft", 36, italic=True, color=st.STONE, shot=room)
        about.move_to(p((lo + hi) / 2, yb - 0.12 - about.height / 2))
        self.line("s07.006",
                  m.AnimationGroup(self.zoom(st.ROOM, p(1.0, -0.8), run_time=2.5), priest.appear(),
                                   m.FadeOut(figures), m.FadeOut(unit)),
                  m.LaggedStart(*(a for a, _ in rolls), lag_ratio=0.2),
                  m.AnimationGroup(m.Create(bracket), m.FadeIn(about)),
                  cues=("the Males of every class", "when added together",
                        "three feet or a little more"))

        self.line("s07.007",
                  m.AnimationGroup(*(m.FadeOut(b) for b in bars), m.FadeOut(bracket),
                                   m.FadeOut(about), m.FadeOut(ticks), newborn.vanish(),
                                   priest.vanish()),
                  cues=("not under consideration",))

        # three Squares of three ages, the same right angle at each west corner
        ages = [fg.make("square", R=r, heading=NORTH).move_to(p(x, -2.2))
                for r, x in ((0.25, -1.2), (0.375, 0.4), (0.5, 2.2))]
        age_marks = []
        for s in ages:
            nv, wv, sv, _ = s.vertices()
            arc = dg.angle_mark(wv, nv, sv, radius=0.18)
            label = dg.readout("90°", wv + 0.5 * _unit(p(-1.0, -0.62)))
            # a styled group: a zoom of this line follows a plain group's arc by itself, and
            # the arcs then showed before their squares (see `_unroll`)
            age_marks.append(world.Sketch(arc, label))
        room_rect = m.Rectangle(width=14.8, height=8.6).move_to(p(1.0, -0.8))
        crowd = fg.Crowd.random(36, area=(-14.0, -7.5, 15.5, 7.5),
                                mix={"tradesman": 0.3, "workman": 0.3, "square": 0.15,
                                     "pentagon": 0.12, "hexagon": 0.08, "priest": 0.05},
                                seed=7, lite=True, avoid=[room_rect])   # it covers row and ages
        self.add(crowd)                                    # outside the frame until it widens
        self.line("s07.008",
                  _anchor(self),
                  m.LaggedStart(*(m.AnimationGroup(s.appear(), m.Create(mk))
                                  for s, mk in zip(ages, age_marks)), lag_ratio=0.4),
                  m.AnimationGroup(self.zoom(st.STREET, p(0.6, 0.0), run_time=3.0),
                                   *(m.FadeOut(mk, run_time=1.2) for mk in age_marks)),
                  crowd.mill(4.0, reach=1.2, seed=7),
                  cues=("I am speaking", "the equality of sides", "the whole of the social life in Flatland",
                        "Nature wills all Figures"))
        self.clear_shot()                                  # cut in the pause

    # ── shot 4: if sides were unequal ─────────────────────────────────────────────────────
    def shot_unequal(self) -> None:
        self.shot(p(0, 0.6), st.ROOM)
        big = fg.character("square", R=1.0, heading=NORTH).move_to(p(-3.4, 0.9))
        twin = fg.make("square", R=1.0, heading=NORTH).hypothetical().move_to(p(2.8, 0.9))
        feeler = fg.make("tradesman", R=1.0, heading=WEST).move_to(p(-0.3, 0.9))
        sq_arcs, sq_reads = _corner_arcs(big.vertices(), radius=0.22), _corner_readouts(big.vertices())
        tw_arcs, tw_reads = _corner_arcs(twin.vertices(), radius=0.22), _corner_readouts(twin.vertices())
        self.add(big, *sq_arcs, *sq_reads, twin, *tw_arcs, *tw_reads, feeler)

        # ¶ 3: the twin's sides drift unequal; its readouts give the true angles (73°, 98°, 97°, 92°)
        bent = np.array([p(2.55, 2.12), p(1.75, 0.76), p(2.89, -0.14), p(3.80, 0.75)])
        new_arcs, new_reads = _corner_arcs(bent, radius=0.22), _corner_readouts(bent)
        self.line("s07.009",
                  m.AnimationGroup(twin.reshape(bent, run_time=2.0),
                                   *(m.ReplacementTransform(a, b, run_time=2.0)
                                     for a, b in zip(tw_arcs, new_arcs))),
                  m.AnimationGroup(*(m.ReplacementTransform(a, b) for a, b in zip(tw_reads, new_reads))),
                  cues=("If our sides were unequal", "our angles would be unequal"))

        dot = m.Dot(radius=0.04, color=st.EDGE).set_z_index(st.Z.OVER + 1)   # the contact point
        brighten = m.AnimationGroup(*(m.Indicate(a, color=st.EYE, scale_factor=1.0) for a in sq_arcs),
                                    *(m.Indicate(r, color=st.EYE, scale_factor=1.15) for r in sq_reads))
        self.line("s07.010",
                  m.Succession(feeler.feel(big, corner=3, hold=0.4, sound=False), brighten),
                  m.Succession(_planned(feeler, p(-1.1, 0.9), WEST,
                                        lambda: feeler.walk_to(p(0.6, 0.9), speed=fg.HURRY)),
                               _round_trip(dot, list(bent), 1, 2.0, fade_in=True)),
                  cues=("a single angle", "it would be necessary"))

        # 0.7 u in from the script's place: at (6.4, 3.7) the caption ended 0.26 u from the
        # frame's right edge
        years = dg.counter(20, p(4.7, 3.7), align="right")
        caption = st.text("years", 36, italic=True, color=st.STONE).move_to(p(5.7, 3.7))
        # the loop of bed_irreg comes round to its loud opening phrase under this short line:
        # a 3 dB dip keeps the music 15 LU under the voice (tools/check_mix.py)
        self.bed_gain("music", -3, ramp=0.4, at=self.time - 0.45)
        self.line("s07.011",
                  m.AnimationGroup(_round_trip(dot, list(bent), 1, 2.6),
                                   m.FadeIn(years), m.FadeIn(caption),
                                   m.ChangeDecimalToValue(years, 70, run_time=3.0)),
                  cues=("too short",))
        self.bed_gain("music", 0, ramp=1.5)

        # 0.3 u below the script's places: at (−3.2, 3.7) the second's top corner came within
        # 0.1 u of the frame's top edge
        ghosts = [fg.Irregular.perturbed(n, R=0.7, jitter=0.18, seed=s).hypothetical().move_to(p(*at))
                  for n, at, s in ((5, (-4.8, 3.0), 1), (4, (-3.2, 3.4), 2), (6, (-1.8, 2.9), 3))]
        # the side of the third irregular that faces the feeler, and its outward normal
        g3v = ghosts[2].vertices()
        gc = ghosts[2].centroid()
        best = None
        for i in range(len(g3v)):
            a, b = g3v[i], g3v[(i + 1) % len(g3v)]
            mid = (a + b) / 2
            n_out = _unit(np.array([b[1] - a[1], a[0] - b[0], 0.0]))
            if np.dot(n_out, mid - gc) < 0:
                n_out = -n_out
            score = np.dot(n_out, _unit(p(0.6, 0.9) - mid))   # where the feeler stands
            if best is None or score > best[0]:
                best = (score, mid, n_out)
        _, side_mid, n_side = best
        facing = float(np.arctan2(-n_side[1], -n_side[0]))
        fog = sight.Fog(length=3.0 * 2, near=1.5 * 2)      # the standard fog scaled to K = 2
        strip = self.sight(big, world=[feeler, Thing(twin), *(Thing(g) for g in ghosts)], fog=fog,
                           label="the Square's view", cone=True, curve=True)
        g1, g2 = ghosts[0], ghosts[1]
        touch = (g1.vertices()[np.argmax(g1.vertices()[:, 0])] + 0.35 * m.RIGHT
                 + g2.vertices()[np.argmin(g2.vertices()[:, 0])] + 0.35 * m.LEFT) / 2
        self.line("s07.012",
                  m.LaggedStart(*(m.Create(g) for g in ghosts), lag_ratio=0.3),
                  strip.show(),
                  m.Succession(feeler.walk_to(side_mid + 1.0 * n_side, speed=fg.STROLL,
                                              end_heading=facing),
                               m.Flash(side_mid, color=st.EDGE, flash_radius=0.15),
                               _planned(feeler, side_mid + 1.0 * n_side, facing,
                                        lambda: feeler.walk_to(side_mid + 2.0 * n_side, turn=False))),
                  m.Succession(m.AnimationGroup(g1.animate.shift(0.35 * m.RIGHT),
                                                g2.animate.shift(0.35 * m.LEFT)),
                               m.Flash(touch, color=st.EDGE, flash_radius=0.2)),
                  cues=("The whole science and art", "Sight Recognition would at once perish",
                        "Feeling, so far as it is an art", "perilous or impossible"))

        # the ground round about full of hypothetical irregulars, placed outside the ROOM frame
        rng = np.random.default_rng(13)
        sizes = sorted((float(rng.uniform(0.7, 1.0)) for _ in range(24)), reverse=True)
        places = _scatter(24, (-14.5, -1.0, 14.5, 8.0), (-7.25, -3.55, 7.25, 4.75), sizes, seed=13,
                          gap=0.35)
        crowd = [fg.Irregular.perturbed(int(rng.integers(3, 7)), R=r, jitter=0.18,
                                        heading=float(rng.uniform(-np.pi, np.pi)),
                                        seed=100 + i).hypothetical().move_to(q)
                 for i, (r, q) in enumerate(zip(sizes, places))]
        turns = [float(rng.choice([-1, 1]) * rng.uniform(0.6, 2.2)) for _ in crowd]
        self.add(*crowd)
        strip.see([feeler, Thing(twin), *(Thing(g) for g in (*ghosts, *crowd))])
        marks = [*sq_arcs, *sq_reads, *new_arcs, *new_reads, years, caption]
        self.line("s07.013",
                  m.AnimationGroup(self.zoom(st.STREET, p(0, 0.6), run_time=3.0),
                                   *(m.FadeOut(x, run_time=1.2) for x in marks)),
                  m.AnimationGroup(*(g.turn_by(a) for g, a in zip(crowd, turns))),
                  fg.Crowd(crowd).mill(4.0, reach=2.0, seed=13),
                  cues=("an end to all confidence", "no one would be safe", "in a word"),
                  pause=0)
        gone = [big, twin, feeler, dot, *ghosts, *crowd]
        self.beat(1.2, self.unsight(), *(m.FadeOut(x, run_time=0.8) for x in gone))
        self.clear_shot()                                  # cut

    # ── shot 5: the lunch invitation ──────────────────────────────────────────────────────
    def shot_lunch(self) -> None:
        self.shot(p(-582, 50), st.STREET)
        cottage = world.House(p(-576, 48), R=3.0, men_door=1.0)   # ruling 11: a 1.0 u Men's door
        houses = [world.House(q, R=3.5) for q in world.TOWN.lots((-612, 20, -552, 80))
                  if np.linalg.norm(q[:2] - np.array([-576.0, 48.0])) > 1.0]
        host = fg.character("square", heading=WEST).move_to(p(-577.0, 47.6))
        guest_1 = fg.make("tradesman", heading=SOUTH).move_to(p(-585.0, 60.0))
        guest_2 = fg.make("tradesman", heading=SOUTH).move_to(p(-584.6, 62.0))
        guest_3 = fg.Irregular([p(0.5, 0.0), p(-0.25, 0.433), p(-0.683, 0.683), p(-0.683, -0.183),
                                p(-0.25, -0.433)], front=0, heading=SOUTH, title="a Tradesman")
        guest_3.move_to(p(-585.0, 66.5))
        guests = [guest_1, guest_2, guest_3]
        self.add(*houses, cottage, host, *guests)

        door = cottage.door("men")
        end_n, end_s = cottage.doorway("men")              # the north end first
        inward = _unit(door - cottage.outside("men", distance=1.0))   # heading 18°
        across = _unit(end_n - end_s)
        outside = cottage.outside("men", distance=1.2)
        inside_1 = door + 2.4 * inward + 0.5 * across
        inside_2 = door + 1.6 * inward - 0.45 * across    # clear of the third guest's front
        in_heading = float(np.arctan2(inward[1], inward[0]))
        # the third guest's lane: 0.04 u north of the door's middle line. On the middle line his
        # front's south corner (0.498 u from his axis) grazed the south jamb, and nothing caught
        # the north one; on this lane his triangle passes and his skewed back meets the north
        # jamb, as the script has it
        lane = 0.04 * across
        outside_3 = outside + lane

        self.line("s07.014",
                  host.walk([door, p(-580.6, 49.4) - 0.05 * _u(125 * DEG), p(-580.6, 49.4)], speed=1.3),
                  cues=("Am I going too fast",))
        self.line("s07.015",
                  _anchor(self),
                  m.AnimationGroup(guest_1.walk_to(p(-585.0, 54.0)), guest_2.walk_to(p(-584.6, 55.6)),
                                   guest_3.walk_to(p(-585.0, 59.5))),
                  self.zoom(st.ROOM, p(-581.5, 47.4), run_time=2.0),
                  cues=("Surely", "a single instance from common life", "Equality of Angles"))

        strip = self.sight(host, fog=FOG_STREET, label="the Square's view", curve=True)
        self.line("s07.016",
                  m.AnimationGroup(self.plan_blind(True, run_time=1.2), strip.show(),
                                   guest_1.walk_to(p(-584.4, 49.4), speed=1.15),
                                   guest_2.walk_to(p(-585.4, 50.8), speed=1.15),
                                   guest_3.walk_to(p(-585.0, 53.4))),
                  m.LaggedStart(guest_1.face(host), guest_2.face(host), lag_ratio=0.6),
                  guest_3.face(host),
                  m.AnimationGroup(*(g.turn_to(in_heading) for g in guests)),
                  cues=("two or three Tradesmen in the street", "a glance at their angles",
                        "rapidly bedimmed sides", "step into your house to lunch"))

        # the known area of an adult Triangle, in the doorway: his base just fills the gap
        footprint = fg.make("tradesman", heading=in_heading).hypothetical()
        footprint.move_to(door + 0.25 * inward)
        gaps = [door + 0.4665 * across, door - 0.4665 * across]
        ticks = m.VGroup(*(dg.segment(q - 0.07 * inward, q + 0.07 * inward) for q in gaps))
        self.line("s07.017",
                  m.AnimationGroup(self.plan_blind(False, run_time=1.0), host.face(door),
                                   guest_1.walk([outside, door, inside_1], speed=fg.HURRY),
                                   m.Succession(m.Wait(0.6),
                                                guest_2.walk([outside, door, inside_2], speed=fg.HURRY))),
                  m.Succession(m.AnimationGroup(m.Create(footprint, run_time=0.6),
                                                m.Create(ticks, run_time=0.6)),
                               m.Wait(1.4),
                               m.AnimationGroup(m.FadeOut(footprint, run_time=0.5),
                                                m.FadeOut(ticks, run_time=0.5))),
                  cues=("perfect confidence", "the area occupied by an adult Triangle"))

        # where he will stand, facing the door: his long diagonal and its measure
        pose = guest_3.copy()
        pose.rotate(in_heading - guest_3.heading, about_point=guest_3.centroid())
        pose.shift(outside_3 - pose.centroid())
        pv = pose.vertices()
        d_a, d_b = pv[4], pv[2]                            # the parallelogram's long diagonal
        normal = _unit(np.array([-(d_b - d_a)[1], (d_b - d_a)[0], 0.0]))
        tk = 0.06
        diagonal = m.VGroup(dg.segment(d_a, d_b),
                            dg.segment(d_a - tk * normal, d_a + tk * normal),
                            dg.segment(d_b - tk * normal, d_b + tk * normal))
        measure = dg.readout("13 in", p(-579.9, 48.05))   # above his back, clear of the cone
        self.line("s07.018a",
                  guest_3.walk([p(-585.0, 49.4), outside_3 - 0.05 * inward, outside_3], speed=fg.HURRY),
                  m.AnimationGroup(m.Create(diagonal), m.FadeIn(measure)),
                  cues=("your Tradesman drags", "in diagonal"))

        # he presses in along the normal until his skewed back catches the north jamb: the
        # glide stops where his outline first meets the cottage's lines (his centroid then
        # about 0.18 u inside the doorway, his triangle through it)
        depth = _first_contact(pose, outside_3, inward, _wall_segments(cottage))
        stuck = outside_3 + depth * inward
        back, fwd = -0.08 * inward, 0.08 * inward
        press = guest_3.walk_to(stuck, turn=False, speed=1.2)
        self.line("s07.018b",
                  m.AnimationGroup(m.FadeOut(diagonal, run_time=0.4), m.FadeOut(measure, run_time=0.4),
                                   m.Succession(press,
                                                m.AnimationGroup(
                                                    m.Flash(end_n, color=st.EDGE, flash_radius=0.15),
                                                    m.Succession(m.Wait(0.15), _jerk(guest_3, back),
                                                                 _jerk(guest_3, fwd)))),
                                   guest_1.face(guest_3), guest_2.face(guest_3)),
                  cues=("sticking fast",), pause=0)
        # cue sheet: `door` on "sticking fast in your house door": its wooden thunk on the jam
        self.sting("door", at=self.word_time("sticking fast") + float(press.run_time), gain=-6)
        self.beat(1.2, m.Succession(_jerk(guest_3, back), _jerk(guest_3, fwd)))

        # ¶ 5: seen from above, the jam is plain at a glance
        self.line("s07.019",
                  _anchor(self),
                  m.AnimationGroup(m.Succession(_jerk(guest_3, back), _jerk(guest_3, fwd)),
                                   self.unsight()),
                  self.zoom(st.STREET, p(-581.5, 50.0), run_time=2.4),
                  cues=("But I am insulting", "accumulating details", "a Residence in Spaceland"))

        gv = guest_3.vertices()
        front = gv[0]
        corner = dg.angle_mark(front, gv[1], gv[-1], radius=0.2)
        # just north of his front vertex, inside the cottage, clear of its wall and of the two
        # guests (in the street, west of him, it labeled his back, not the angle)
        sixty = dg.readout("60°", front + 0.85 * across + 0.1 * inward)
        sides = [(gv[(i + 1) % len(gv)], gv[i]) for i in range(len(gv))]   # ticks outward
        rulers = [dg.ruler(a, b)[0] for a, b in sides]
        probe = m.Dot(radius=0.08, color=st.EDGE).set_z_index(st.Z.OVER + 1).move_to(front)
        queue = [fg.Irregular.perturbed(n, jitter=0.15, seed=80 + i, heading=SOUTH).hypothetical()
                 .move_to(p(-585.0, 52.4 + 1.6 * i)) for i, n in enumerate((5, 4, 6, 3))]
        self.line("s07.020",
                  m.AnimationGroup(m.Create(corner), m.FadeIn(sixty)),
                  m.AnimationGroup(m.FadeIn(probe, run_time=0.2),
                                   m.MoveAlongPath(probe, _path([*gv, gv[0]]), run_time=3.0,
                                                   rate_func=m.linear),
                                   m.LaggedStart(*(m.Create(r) for r in rulers), lag_ratio=0.25)),
                  m.LaggedStart(*(m.Create(q) for q in queue), lag_ratio=0.3),
                  cues=("the measurements of a single angle", "surveying the perimeter",
                        "of one’s acquaintances"))
        self.clear_shot()                                  # cut on the line break

    # ── shot 6: the crowd; the panic ──────────────────────────────────────────────────────
    def shot_panic(self) -> None:
        self.shot(p(-545, 80), st.STREET)
        town = world.TOWN.build((-575, 60, -515, 100), detail="plan")
        mix = {"tradesman": 0.3, "workman": 0.3, "square": 0.15, "pentagon": 0.15, "hexagon": 0.1}
        crowd_n = fg.Crowd.random(15, area=(-558.0, 80.9, -532.0, 82.6), mix=mix, seed=21, lite=True)
        crowd_s = fg.Crowd.random(15, area=(-558.0, 77.4, -532.0, 79.1), mix=mix, seed=22, lite=True)
        square = fg.character("square", heading=EAST).move_to(p(-557.0, 80.0))
        cone = sight.SightCone(square)
        self.add(town, *crowd_n.members, *crowd_s.members, square, cone)

        self.line("s07.021",
                  m.AnimationGroup(crowd_n.mill(7.0, reach=0.6, seed=21),
                                   crowd_s.mill(7.0, reach=0.6, seed=22),
                                   square.walk([p(-555.4, 80.35), p(-553.6, 79.7), p(-551.8, 80.2)],
                                               speed=1.4)),
                  m.Succession(square.eye_to(1.3, run_time=0.4), square.eye_to(1.0, run_time=0.6)),
                  cues=("avoiding a collision in a crowd", "a well-educated Square"))

        members = [*crowd_n.members, *crowd_s.members]
        ghosts = [fg.Irregular.perturbed(3 if f.kind == "isosceles" else len(f.vertices()),
                                         jitter=0.18, seed=90 + i, heading=f.heading)
                  .move_to(f.centroid()).hypothetical() for i, f in enumerate(members)]
        mob = fg.Crowd(ghosts)
        self.line("s07.022a",
                  m.LaggedStart(*(m.AnimationGroup(m.FadeIn(g), f.vanish(run_time=1.0))
                                  for f, g in zip(members, ghosts)), lag_ratio=0.03),
                  m.AnimationGroup(mob.mill(3.0, reach=1.6, seed=23),
                                   m.Succession(square.turn_by(0.4), square.turn_by(-0.8),
                                                square.turn_by(0.4))),
                  cues=("the Regularity of a single figure", "all would be chaos and confusion"))

        # the panic: the dashed crowd bursts outward from one point
        centre, radius = p(-545.0, 80.0), 4.0
        after = []
        for g in ghosts:
            q = g.centroid()
            d = q - centre
            n = float(np.linalg.norm(d[:2]))
            need = radius + g.radius() + 0.1
            after.append(q if n >= need else centre + _unit(d) * need)
        pairs = sorted(((float(np.linalg.norm(after[i] - after[j]) - ghosts[i].radius() - ghosts[j].radius()), i, j)
                        for i in range(len(ghosts)) for j in range(i + 1, len(ghosts))))
        hits = [(after[i] + after[j]) / 2 for _, i, j in pairs[:4]]
        moved = sorted(range(len(ghosts)), key=lambda i: float(np.linalg.norm(ghosts[i].centroid() - centre)))
        victims = [ghosts[moved[0]], ghosts[moved[1]]]
        for v in victims:
            mob.remove(v)
        women = [fg.Woman(heading=30 * DEG).move_to(p(-547.6, 81.3)).hypothetical(),
                 fg.Woman(heading=200 * DEG).move_to(p(-542.4, 78.7)).hypothetical()]
        soldier = fg.make("soldier", heading=-60 * DEG).move_to(p(-544.2, 82.2)).hypothetical()
        self.line("s07.022b",
                  m.AnimationGroup(fg.Crowd([*mob.members, *victims]).make_way(around=centre, radius=radius,
                                                                               run_time=1.2),
                                   *(m.Succession(m.Wait(0.9), m.Flash(c, color=st.EDGE, flash_radius=0.15))
                                     for c in hits)),
                  m.LaggedStart(*(m.Create(x) for x in (*women, soldier)), lag_ratio=0.3),
                  m.LaggedStart(victims[0].shatter(seed=1, sound=False),
                                victims[1].shatter(seed=2, sound=False), lag_ratio=0.5),
                  cues=("the slightest panic", "any Women or Soldiers present",
                        "considerable loss of life"),
                  pause=0)
        t = self.word_time("considerable loss")            # the cue sheet's two snaps
        self.sting("snap", gain=-6, at=t + 0.2)
        self.sting("snap", gain=-6, at=t + 0.8)
        gone = [town, cone, square, *mob.members, *women, soldier]
        self.beat(2.0, *(m.FadeOut(x, run_time=0.8) for x in gone))


# ── S07B ──────────────────────────────────────────────────────────────────────────────────


def _toward(fig: fg.Figure, target: np.ndarray) -> float:
    """The heading from a figure's centroid toward a point."""
    d = np.asarray(target, float) - fig.centroid()
    return float(np.arctan2(d[1], d[0]))


def _seal(at: np.ndarray) -> m.VGroup:
    """The seal of approval: a `STONE` circle of radius 0.3 with a small regular hexagon in it."""
    ring = [at + 0.3 * _u(2 * np.pi * k / 48) for k in range(49)]
    hexa = [at + 0.15 * _u(np.pi / 2 + 2 * np.pi * k / 6) for k in range(7)]
    return m.VGroup(st.polyline(ring, px=1.5), st.polyline(hexa, px=1.5)).set_z_index(st.Z.UNDER)


def _outside_readouts(verts: np.ndarray, *, clear: float = 0.2,
                      shot: st.Shot | None = None) -> list[m.Mobject]:
    """A readout of the true angle at each corner of a small polygon, outside it along the
    corner's bisector, its nearest point `clear` from the corner (a polygon too small to hold
    its readouts inside, as the inspection's)."""
    V = np.asarray(verts, float)
    n = len(V)
    degs = _rounded_angles(V)
    out = []
    for i in range(n):
        v, a, b = V[i], V[i - 1], V[(i + 1) % n]
        r = dg.readout(dg.degrees(degs[i]), v, shot=shot)
        hw, hh = r.width / 2, r.height / 2
        away = -_unit(_unit(a - v) + _unit(b - v))
        d = 0.1
        while True:
            c = v + d * away
            near = float(np.hypot(max(abs(v[0] - c[0]) - hw, 0.0), max(abs(v[1] - c[1]) - hh, 0.0)))
            if near >= clear:
                break
            d += 0.01
        r.move_to(v + d * away)
        out.append(r)
    return out


def _arc_band(center: np.ndarray, radius: float, a0: float, a1: float, *, px: float,
              color=st.STONE) -> m.VMobject:
    """A thick arc (degrees a0 to a1) round `center`: the protractor's band of the margin."""
    pts = [center + radius * _u(np.radians(a)) for a in np.linspace(a0, a1, 24)]
    band = st.polyline(pts, px=px, color=color)
    band.set_z_index(st.Z.OVER)
    return band


class _Office:
    """The Government Office of shot 7 (a state building, so a triangle, bible § 3.3), drawn
    from the contract (script/s07.md: two `st.polyline` walls and `dg.segment` jambs, desks,
    and the shut door), with its clerks, its policeman, and two trees; `dx` shifts it east (the
    copy of s07.040). The clerk's desk is set back from the door so his way out passes north
    of it and his way back comes in from the east, facing his desk."""

    def __init__(self, dx: float = 0.0) -> None:
        c = p(-56.5 + dx, 0.6)
        n, sw, se = c + p(0.0, 4.0), c + p(-4.0 * np.cos(np.pi / 6), -2.0), c + p(4.0 * np.cos(np.pi / 6), -2.0)
        self.door = (n + sw) / 2
        along = _unit(sw - n)
        self.normal = np.array([-np.cos(np.pi / 6), 0.5, 0.0])        # outward, toward 150°
        up, low = self.door - 0.7 * along, self.door + 0.7 * along
        self.walls = st.polyline([up, n, se, sw, low], px=2.0, color=st.STONE)
        jam = 0.06 * self.normal
        self.jambs = m.VGroup(dg.segment(up - jam, up + jam), dg.segment(low - jam, low + jam))
        self.door_line = dg.segment(up, low)
        places = [c + p(-0.75, -0.05), c + p(1.1, -0.05), c + p(-1.1, -1.3), c + p(1.1, -1.3)]
        self.desk_place = places[0]
        self.desks = m.VGroup(*(dg.segment(q + p(-0.65, -0.3), q + p(-0.65, 0.3)) for q in places))
        self.clerk = fg.Irregular.perturbed(4, R=0.5, jitter=0.15, seed=31, heading=WEST,
                                            title="the clerk").move_to(places[0])
        self.others = [fg.Irregular.perturbed(4, R=0.5, jitter=0.15, seed=32 + k, heading=WEST,
                                              lite=True, title="a clerk").move_to(q)
                       for k, q in enumerate(places[1:])]
        self.police = fg.make("police_low", heading=SOUTH).move_to(c + p(-3.2, 2.8))
        self.trees = [world.tree(c + p(-5.1, 1.6), height=2.4, seed=1),
                      world.tree(c + p(-6.1, -0.8), height=2.4, seed=2)]
        heading_out = np.radians(155.0)
        self.through = self.door - 1.0 * _u(heading_out)               # inside, on his way out
        self.out = self.door + 0.8 * self.normal + p(-0.8, 0.3)        # among the trees
        self.back = places[0] + p(0.4, 0.0)                            # east of his desk place
        self.police_home = self.police.centroid()
        self.police_by = self.out + 0.85 * _u(np.radians(65.0))        # at the clerk's elbow

    def parts(self) -> list[m.Mobject]:
        return [self.walls, self.jambs, self.door_line, self.desks, *self.trees, self.clerk,
                *self.others, self.police]


class S07B(FlatScene):
    """¶ 6 to ¶ 8: the Law and the reformers' plea; the rebuttal; the Via Media."""

    section = "s07"
    start_width = st.ROOM
    start_center = (0.0, 0.4)

    def construct(self) -> None:
        self.bed("bed_irreg", carry=True)                  # carried from S07A, from 0 s
        self.shot_plea()
        self.shot_rebuttal()
        self.shot_via_media()
        self.part_close()                                  # the section's last part: black

    # ── shot 7: the Law, and the reformers' plea, one life ───────────────────────────────
    def shot_plea(self) -> None:
        row = [fg.make("tradesman", heading=NORTH).move_to(p(-3.0, 0.7)),
               fg.make("square", heading=NORTH).move_to(p(-1.5, 0.7)),
               fg.make("pentagon", heading=NORTH).move_to(p(0.0, 0.7))]
        seals = [_seal(p(x, -0.2)) for x in (-3.0, -1.5, 0.0)]
        police_1 = fg.make("police_low", heading=SOUTH).move_to(p(1.9, 2.6))
        police_2 = fg.make("police_low", heading=SOUTH).move_to(p(3.3, 2.6))
        irregular = fg.Irregular.perturbed(4, jitter=0.15, angle_jitter=10, seed=3).move_to(p(2.6, 1.0))
        reformers = [fg.make("pentagon", heading=WEST, title="a reformer").move_to(p(8.0, 1.6)),
                     fg.make("hexagon", heading=WEST, title="a reformer").move_to(p(8.6, 0.6)),
                     fg.make("pentagon", heading=WEST, title="a reformer").move_to(p(8.0, -0.4))]
        speaker = reformers[1]

        # vignette 1, x = -14: his birth
        home = world.House(p(-14.0, 0.4), R=4.2)          # the whole house in the frame
        father = fg.make("square", heading=EAST).move_to(p(-15.2, 1.2))
        mother = fg.Woman(heading=WEST).move_to(p(-12.6, 1.4))     # indoors: no sway
        infant = fg.Irregular.perturbed(4, R=0.2, jitter=0.15, seed=31, title="an infant").move_to(p(-14.0, 0.3))
        brother = fg.make("square", R=0.3, heading=NORTH).move_to(p(-15.4, -0.8))
        sister = fg.make("girl", heading=EAST).move_to(p(-12.5, -0.7))
        servant = fg.make("servant", heading=np.radians(18)).move_to(home.inside("men", distance=0.9))
        # vignette 2, x = -28: society
        youth = fg.Irregular.perturbed(4, R=0.35, jitter=0.15, seed=31, title="a youth").move_to(p(-28.8, 0.4))
        shop_2 = world.House(p(-24.6, 0.6), R=3.0)
        kinds = ("tradesman", "square", "pentagon", "workman", "tradesman")
        angles = (60, 115, 170, 225, 280)
        passersby = [fg.make(k, heading=np.radians(a + 90), lite=True)
                     .move_to(p(-28.8 + 1.6 * np.cos(np.radians(a)), 0.4 + 1.6 * np.sin(np.radians(a))))
                     for k, a in zip(kinds, angles)]
        youth_end = shop_2.outside("men", distance=1.0)
        youth_heading = float(np.arctan2(*(youth_end - youth.centroid())[1::-1]))
        police_v2 = fg.make("police_low", heading=youth_heading).move_to(youth_end - 2.0 * _u(youth_heading))
        # vignette 3, x = -42: the inspection
        man = fg.Irregular.perturbed(4, R=0.5, jitter=0.15, seed=31, title="an Irregular").move_to(p(-42.0, 0.6))
        police_v3 = fg.make("police_low").move_to(p(-43.6, -1.2))   # behind him, below the readouts
        police_v3.rotate(_toward(police_v3, man.centroid()) - police_v3.heading, about_point=police_v3.centroid())
        watch_v3 = dg.sight_line(police_v3.eye_point(), _to_outline(police_v3.eye_point(), man))
        inspectors = [fg.make("pentagon").move_to(q) for q in (p(-43.4, 1.9), p(-40.6, 1.9))]
        for f in inspectors:
            f.rotate(_toward(f, man.centroid()) - f.heading, about_point=f.centroid())
        # vignette 4, x = -56.5: the Government Office
        office = _Office()

        world_parts = [*row, *reformers, home, father, mother, infant, brother, sister, servant,
                       youth, shop_2, *passersby, man, police_v3, watch_v3, *inspectors,
                       *office.parts()]
        self.add(*world_parts)
        self.part_open()                                   # 0.6 s from the bare ground
        self.beat(1.2, *(f.walk_to(f.get_center() + p(0.0, 0.3), speed=fg.STROLL) for f in row))

        # ¶ 6: the Law
        self.line("s07.023",
                  m.LaggedStart(*(m.FadeIn(s, scale=1.4) for s in seals), lag_ratio=0.4),
                  m.AnimationGroup(police_1.appear(), police_2.appear()),
                  cues=("stamping the seal of its approval", "nor has the Law been backward"))

        # his most slanted side (farthest from a regular square's 45° and 135°) runs on across
        # the frame: the one oblique line, "moral obliquity"
        iv = irregular.vertices()
        best = max(range(4), key=lambda i: min(abs(((np.degrees(np.arctan2(*(iv[(i + 1) % 4] - iv[i])[1::-1]))
                                                      - t + 90) % 180) - 90) for t in (45, 135)))
        a, b = iv[best], iv[(best + 1) % 4]
        low, high = (a, b) if a[1] < b[1] else (b, a)
        d = _unit(low - high)                              # down his slant
        flash = dg.segment(a, b, px=3.0, color=st.EDGE)
        # it runs on from the side's lower end down across the frame (drawn both ways from the
        # side's middle, it ran up through the left policeman)
        oblique = st.dashed(low + 0.06 * d, low + 9.0 * d, px=1.5, color=st.STONE)
        oblique.set_stroke(opacity=0.5)
        self.line("s07.024",
                  irregular.appear(),
                  m.AnimationGroup(m.ShowPassingFlash(flash, time_width=0.5), m.Create(oblique)),
                  m.AnimationGroup(police_1.walk_to(p(1.9, 1.0)), police_2.walk_to(p(3.3, 1.0)),
                                   m.FadeOut(oblique)),
                  cues=("“Irregularity of Figure”", "moral obliquity", "treated accordingly"))

        places = [p(5.0, 1.6), p(5.6, 0.6), p(5.0, -0.4)]
        self.line("s07.025",
                  m.AnimationGroup(*(r.walk_to(q, end_heading=WEST) for r, q in zip(reformers, places))),
                  speaker.walk_to(p(4.5, 0.6), end_heading=WEST),
                  cues=("some promulgators of paradoxes", "no necessary connection"))

        # the plea, almost unaccompanied: one life laid out westward, visited by pans
        self.bed_gain("music", -6, ramp=3)                 # cue sheet: from s07.026
        self.line("s07.026a", speaker=speaker)
        self.line("s07.026b")
        self.line("s07.026c",
                  self.pan(p(-14.0, 0.8), run_time=4.0),
                  m.AnimationGroup(father.turn_by(np.pi), mother.turn_to(EAST)),
                  m.AnimationGroup(brother.walk_to(p(-16.2, -1.4)),
                                   sister.walk_to(p(-11.8, -1.3), sway=None)),
                  # by him without stopping, 0.45 u clear of him (along y −0.2 to 0.1 he
                  # brushed the infant's lower corner)
                  servant.walk([p(-15.6, -0.45), p(-12.8, -0.3)], speed=fg.WALK),
                  m.AnimationGroup(self.pan(p(-28.0, 0.4), run_time=4.0),
                                   fg.Crowd(passersby).make_way(around=youth.centroid(), radius=1.8,
                                                                run_time=2.0)),
                  m.Succession(youth.walk_to(youth_end, speed=fg.STROLL), shop_2.shut("men")),
                  cues=("“is from his birth", "his own parents", "derided by his brothers and sisters",
                        "neglected by the domestics", "scorned and suspected by society",
                        "excluded from all posts"),
                  speaker=speaker)

        watch_v2 = dg.sight_line(police_v2.eye_point(), _to_outline(police_v2.eye_point(), youth))
        mv = man.vertices()
        rulers = [dg.ruler(mv[(i + 1) % 4], mv[i])[0] for i in range(4)]       # ticks outward
        arcs = _corner_arcs(mv, radius=0.15)
        reads = _outside_readouts(mv)
        self.line("s07.027",
                  m.AnimationGroup(police_v2.appear(), m.Create(watch_v2), _anchor(self)),
                  self.pan(p(-42.0, 0.4), run_time=4.0),
                  m.LaggedStart(*(m.Create(r, run_time=0.7) for r in rulers),
                                *(m.Create(a, run_time=0.7) for a in arcs),
                                *(m.FadeIn(r, run_time=0.7) for r in reads), lag_ratio=0.06),
                  cues=("His every movement", "jealously watched", "for inspection"))

        # destroyed (a path that runs out) or immured (a path to the Office); his worst corner
        # on a protractor, the needle just inside the fixed margin
        top = mv[np.argmax(mv[:, 1])]
        path_north = st.dashed(top + p(0.0, 0.63), top + p(0.0, 2.8))     # above his readout
        # the west path forks from his west side, beyond its readout, at his height (along
        # y −0.25 it began under him and crossed the policeman's line of sight); it ends at
        # the Office's east wall, x −54.19 at this height
        west = mv[np.argmin(mv[:, 0])]
        y_w = float(west[1])
        stub = st.dashed(p(-43.55, y_w), p(-44.6, y_w))
        path_west = st.dashed(p(-44.6, y_w), p(-54.1, y_w))
        worst = int(np.argmax([abs(_angle_at(mv[i], mv[i - 1], mv[(i + 1) % 4]) - 90) for i in range(4)]))
        angle = _angle_at(mv[worst], mv[worst - 1], mv[(worst + 1) % 4])
        margin = abs(angle - 90) + 1.2
        centre = p(float(mv[worst][0]), -2.2)
        protractor = dg.protractor(centre, radius=1.2)     # at 0.8 its figures collide
        band = _arc_band(centre, 1.28, 90 - margin, 90 + margin, px=5.0)
        needle = dg.segment(centre + 1.08 * _u(np.radians(angle)), centre + 1.4 * _u(np.radians(angle)),
                            px=2.0, color=st.EDGE)
        self.line("s07.028",
                  _anchor(self),
                  m.AnimationGroup(m.Succession(m.Create(path_north), m.FadeOut(path_north)), m.Create(stub)),
                  m.AnimationGroup(m.FadeIn(protractor), m.Create(band), m.Create(needle)),
                  m.AnimationGroup(self.pan(p(-56.5, 1.0), run_time=4.1), m.Create(path_west)),
                  cues=("then he is", "either destroyed", "the fixed margin of deviation", "or else immured"))

        clerk = office.clerk
        bride = fg.Woman(heading=WEST).move_to(clerk.get_center() + p(0.0, 0.9)).hypothetical()
        q = office.desk_place + p(-0.65, 0.0)
        coins = [m.Dot(q + p(0.0, y), radius=0.03, color=st.EDGE).set_z_index(st.Z.OVER)
                 for y in (-0.22, -0.12, 0.2)]
        days = dg.counter(1, p(-54.6, 3.4), align="right")
        caption = st.text("days", 36, italic=True, color=st.STONE).move_to(p(-53.7, 3.4))
        drudge = [clerk.turn_by(np.radians(a)) for a in (8, -16, 8, 8, -16, 8)]
        # the inspection goes while the frame is away: the zoom of s07.030 takes in x −67 to
        # −37, and showed the man of the inspection beside the clerk he became (one life, twice),
        # his figures under the type floor
        texts = [*reads, protractor, band, needle, watch_v3, *rulers, *arcs, stub]
        self.line("s07.029",
                  m.AnimationGroup(m.Succession(m.Create(bride), m.FadeOut(bride)), m.Succession(*drudge),
                                   *(m.FadeOut(x) for x in texts),
                                   *(f.vanish() for f in (man, police_v3, *inspectors))),
                  m.LaggedStart(*(m.FadeIn(c) for c in coins), lag_ratio=0.3),
                  m.AnimationGroup(m.FadeIn(days), m.FadeIn(caption),
                                   m.ChangeDecimalToValue(days, 365, run_time=3.0)),
                  m.AnimationGroup(office.door_line.animate.set_stroke(opacity=0.0),
                                   clerk.walk([office.through, office.out], speed=fg.HURRY),
                                   office.police.walk_to(office.police_by, speed=fg.HURRY,
                                                         end_heading=np.radians(155.0))),
                  cues=("prevented from marriage", "a miserable stipend", "live and board at the office",
                        "and to take even his vacation"))

        # back to his desk, the door shut behind him; the frame draws back as the plea lands
        # (a zoom begun during his walk would stop it: the two begin together)
        self.line("s07.030",
                  m.AnimationGroup(m.Succession(clerk.walk([office.through, office.back, office.desk_place],
                                                           speed=fg.HURRY),
                                                office.door_line.animate(run_time=0.3).set_stroke(opacity=1.0)),
                                   office.police.walk_to(office.police_home, speed=fg.HURRY, end_heading=SOUTH),
                                   # on the office and its trees (x −63.2 to −53.0): the script's
                                   # (−52.0, 0.8) framed the inspection too, which is gone now
                                   self.zoom(st.STREET, p(-58.0, 1.0), run_time=6.0),
                                   m.FadeOut(days, run_time=1.5), m.FadeOut(caption, run_time=1.5),
                                   m.FadeOut(path_west, run_time=1.5)),   # the office alone
                  cues=("what wonder",), pause=0)
        self.beat(2.0, clerk.eye_to(0.55, run_time=1.6))
        self.clear_shot()                                  # cut

    # ── shot 8: the rebuttal ──────────────────────────────────────────────────────────────
    def shot_rebuttal(self) -> None:
        self.shot(p(0, 0.6), st.ROOM)
        reformers = [fg.make(k, heading=EAST, title="a reformer").move_to(q)
                     for k, q in (("pentagon", p(-4.4, 1.6)), ("hexagon", p(-5.0, 0.6)),
                                  ("pentagon", p(-4.4, -0.4)))]
        square = fg.character("square", heading=WEST).move_to(p(-0.8, 0.6))
        statesmen = [fg.make(k, heading=EAST, title="a Statesman").move_to(q)
                     for k, q in (("polygon:12", p(3.2, 1.8)), ("polygon:16", p(4.2, 0.6)),
                                  ("polygon:20", p(3.2, -0.6)))]
        self.add(*reformers, square)
        self.bed_gain("music", 0, ramp=2)                  # cue sheet: at s07.031
        self.line("s07.031a",
                  square.turn_to(EAST),
                  m.LaggedStart(*(s.appear() for s in statesmen), lag_ratio=0.3),
                  cues=("does not convince me", "the wisest of our Statesmen"))

        ancestors = []
        for k, q in enumerate((p(5.5, -0.5), p(5.7, 0.6), p(5.9, 1.7), p(6.1, 2.8), p(6.3, 3.9))):
            f = fg.make("polygon:12", heading=EAST, lite=True, title="an ancestor").move_to(q)
            f.dim(0.3 + 0.12 * k)
            ancestors.append(f)
        axiom = cards.official("An Axiom of Policy",
                               ["the toleration of Irregularity is incompatible with the safety of "
                                "the State."], width=9.0, numbered=False).move_to(p(-0.6, 3.4))
        # the loop's loud phrase falls under this line too: with the bed carried from S07A
        # (loop position 51.3 s at the join) it measured exactly 15.0 LU under the voice
        self.bed_gain("music", -3, ramp=0.4, at=self.time - 0.45)
        self.line("s07.031b",
                  m.LaggedStart(*(a.appear() for a in ancestors), lag_ratio=0.25),
                  m.FadeIn(axiom),
                  cues=("our ancestors", "an axiom of policy"))
        self.bed_gain("music", 0, ramp=1.5)

        # the Greater Number: a beam tipping toward the many
        self.clear_shot()
        self.shot(p(0, 0.6), st.ROOM)
        beam = dg.segment(p(-4.0, 0.0), p(4.0, 0.0), px=3.0)
        fulcrum = st.polyline([p(0, 0), p(-0.35, -0.6), p(0.35, -0.6), p(0, 0)], px=1.5)
        one = fg.Irregular.perturbed(4, R=0.5, jitter=0.15, seed=31, title="an Irregular").move_to(p(-3.4, 0.55))
        many = fg.Crowd.dots(1200, area=(1.4, 0.15, 4.0, 2.4), opacity=0.6)
        tip = -np.radians(9)
        self.line("s07.032",
                  m.AnimationGroup(m.Create(beam), m.FadeIn(fulcrum), one.appear()),
                  m.Succession(m.FadeIn(many, run_time=1.2),
                               m.AnimationGroup(beam.animate(run_time=2.0).rotate(tip, about_point=m.ORIGIN),
                                                one.animate(run_time=2.0).rotate(tip, about_point=m.ORIGIN),
                                                many.animate(run_time=2.0).rotate(tip, about_point=m.ORIGIN))),
                  cues=("the life of an Irregular is hard", "the interests of the Greater Number"))

        # a man with a triangular front and a polygonal back, and his posterity
        self.clear_shot()
        self.shot(p(0, 0.6), st.ROOM)
        outline = [p(0.5, 0.0), p(0.05, 0.36), p(-0.2, 0.47), p(-0.5, 0.26), p(-0.5, -0.26),
                   p(-0.2, -0.47), p(0.05, -0.36)]
        man = fg.Irregular(outline, front=0, heading=EAST, title="a man").move_to(p(-3.4, 0.6))
        posterity = [fg.Irregular.perturbed(6, jitter=j, angle_jitter=8 + 6 * k, seed=40 + k)
                     .move_to(p(-1.0 + 2.2 * k, 0.6)).hypothetical()
                     for k, j in enumerate((0.15, 0.22, 0.30))]
        self.line("s07.033",
                  m.Succession(man.appear(), man.turn_by(np.pi, speed=np.pi / 3)),
                  m.LaggedStart(*(m.Create(d) for d in posterity), lag_ratio=0.4),
                  m.AnimationGroup(*(m.FadeOut(d) for d in posterity)),
                  cues=("a triangular front and a polygonal back", "a still more Irregular posterity",
                        "the arts of life"))

        # houses, doors, and churches widened for him
        self.clear_shot()
        self.shot(p(0, 0), st.STREET)
        houses = [world.House(p(-11.0, 1.0), R=3.5), world.House(p(-3.0, 1.0), R=3.5)]
        church = world.building("chamber", p(7.0, 1.0), R=5.0)
        walker = fg.Irregular(outline, front=0, heading=EAST, title="a man").move_to(p(-13.0, -5.0))
        widened = []
        for b, half in ((houses[0], 1.2), (houses[1], 1.2), (church, 1.7)):
            e0, e1 = b.doorway(0 if b is church else "men")
            mid, along = (e0 + e1) / 2, _unit(e1 - e0)
            across = np.array([-along[1], along[0], 0.0])
            for s in (-1, 1):
                q = mid + s * half * along
                widened.append(st.dashed(q - 0.4 * across, q + 0.4 * across))
        self.add(*houses, church, walker)
        self.line("s07.034",
                  walker.walk_to(p(-7.3, -5.0)),
                  m.LaggedStart(*(m.Create(w) for w in widened), lag_ratio=0.3),
                  walker.turn_to(NORTH),
                  cues=("Are the houses", "and doors and churches", "such monsters"))

        # the ticket-collector's tape
        self.clear_shot()
        theater = world.building("theater", p(0, 6.5), R=10)
        self.shot(p(0, -3.6), st.STREET)
        collector = fg.make("servant", heading=WEST, title="a ticket-collector").move_to(p(1.4, -3.9))
        cycle = ("tradesman", "square", "pentagon")
        queue = [fg.make(cycle[k % 3], heading=NORTH, lite=k > 0).move_to(p(0.0, -4.6 - 1.3 * k))
                 for k in range(6)]
        tail = [fg.make(cycle[k % 3], heading=NORTH, lite=True).move_to(p(0.0, -11.1 - 1.3 * j))
                for j, k in enumerate((6, 7))]
        first = queue[0].vertices()
        tape = [dg.ruler(first[(i + 1) % 3], first[i])[0] for i in range(3)]
        self.add(theater, collector, *queue)
        self.line("s07.035",
                  m.Succession(m.LaggedStart(*(m.Create(t) for t in tape), lag_ratio=0.3),
                               m.AnimationGroup(*(m.FadeOut(t) for t in tape))),
                  m.AnimationGroup(queue[0].walk_to(theater.inside("s", distance=1.0)),
                                   *(f.walk_to(f.get_center() + p(0, 1.3)) for f in queue[1:])),
                  m.LaggedStart(*(t.appear() for t in tail), lag_ratio=0.3),
                  cues=("measure every man’s perimeter", "enter a theater", "a lecture room"))

        # the militia
        self.clear_shot()
        self.shot(p(0, 0.4), st.ROOM)
        rank = [fg.make("tradesman", heading=NORTH).move_to(p(x, -0.2)) for x in (-4.5, -3.0, -1.5, 1.5, 3.0, 4.5)]
        odd = fg.Irregular.perturbed(3, R=0.55, jitter=0.15, seed=51, title="an Irregular").move_to(p(0, -0.2))
        self.add(*rank, odd)
        # bed_irreg's loud phrase (every 50 s of its loop) falls under s07.036 and s07.037: a 3 dB
        # dip keeps the music 15 LU under the voice (tools/check_mix.py)
        self.bed_gain("music", -3, ramp=0.4, at=self.time - 0.45)
        self.line("s07.036",
                  odd.walk_to(p(0, -1.6), turn=False),
                  cues=("exempted from the militia",))
        # the contacts between him and his neighbors, where he stands again in the rank (read
        # where he stood out of it, 1.4 u back, they flashed below the rank)
        ov = odd.vertices() + (p(0, -0.2) - odd.centroid())
        left = (ov[np.argmin(ov[:, 0])] + rank[2].vertices()[2]) / 2
        right = (ov[np.argmax(ov[:, 0])] + rank[3].vertices()[1]) / 2
        nudges = {2: (p(-0.4, 0.12), 10), 3: (p(0.4, -0.1), -10), 1: (p(-0.3, -0.1), -8),
                  4: (p(0.3, 0.12), 8), 0: (p(-0.2, 0.08), 6), 5: (p(0.2, -0.08), -6)}
        ripple = [rank[i].walk_to(rank[i].get_center() + nudges[i][0], turn=False, speed=fg.HURRY,
                                  end_heading=rank[i].heading + np.radians(nudges[i][1]))
                  for i in (2, 3, 1, 4, 0, 5)]
        self.line("s07.037",
                  odd.walk_to(p(0, -0.2), turn=False),
                  m.AnimationGroup(m.Flash(left, color=st.EDGE, flash_radius=0.15),
                                   m.Flash(right, color=st.EDGE, flash_radius=0.15),
                                   m.LaggedStart(*ripple, lag_ratio=0.15)),
                  cues=("And if not", "carrying desolation into the ranks"))
        self.bed_gain("music", 0, ramp=1.5)

        # the shop, entered polygonal front foremost
        self.clear_shot()
        self.shot(p(-1.0, -0.6), st.ROOM)
        # R 3.1, not 3.5: the frame is set low for the curve strip, and at 3.5 the roof's apex
        # was cut by its top edge. The counter stands east of the line from the shopkeeper's eye
        # to the man: with the script's counter, x −0.9 to 1.6, between them, the counter and
        # the goods on it hid the man from the strip, whose curve stayed a flat plateau
        shop = world.House(p(0, 0), R=3.1)
        counter = dg.segment(p(-0.2, 0.9), p(2.0, 0.9))
        keeper = fg.make("tradesman", title="the Tradesman").move_to(p(0.2, 1.75))
        keeper.rotate(_toward(keeper, shop.door("men")) - keeper.heading, about_point=keeper.centroid())
        goods = [m.Square(side_length=0.18).set_stroke(st.STONE, width=st.shot().sw(1.5))
                 .set_fill(opacity=0).move_to(p(0.15 + 0.3 * k, 1.05)) for k in range(6)]
        rogue = fg.Irregular(outline, front=0, heading=EAST, title="a man").move_to(p(-5.0, -0.45))
        self.add(shop, counter, keeper, *goods, rogue)
        at_counter = p(-1.0, 0.55)                         # straight ahead of the shopkeeper
        back_to = _toward(keeper, at_counter)              # his back toward the shopkeeper there
        self.line("s07.038",
                  rogue.turn_to(back_to),
                  cues=("fraudulent impostures",))
        strip = self.sight(keeper, fog=FOG_STANDARD, label="the Tradesman's view", curve=True)
        stand = shop.outside("men", distance=0.7)
        through = shop.inside("men", distance=0.7)         # in along the door's normal
        legs = [stand, through, at_counter]
        walk_in = [rogue.walk_to(stand, turn=False, speed=1.2)]
        for a, b in zip(legs[:-1], legs[1:]):
            walk_in.append(_planned(rogue, a, back_to, lambda b=b: rogue.walk_to(b, turn=False, speed=1.2)))
        self.line("s07.039",
                  m.AnimationGroup(strip.show(), m.Succession(*walk_in)),
                  m.AnimationGroup(keeper.luster_to(1.15),
                                   m.LaggedStart(*(g.animate.move_to(p(-0.05 + 0.28 * k, 0.72))
                                                   for k, g in enumerate(goods)), lag_ratio=0.25)),
                  # his vertex to the shopkeeper for a moment, and his back again
                  m.Succession(rogue.turn_by(np.pi, speed=np.pi), rogue.turn_by(-np.pi, speed=np.pi)),
                  cues=("enter a shop", "order goods to any extent", "a confiding tradesman"),
                  pause=0)
        self.beat(0.45, self.unsight())

        # the Statesmen turn their backs; the frame moves on to the clerk at his desk
        self.clear_shot()
        self.shot(p(0, 0.6), st.ROOM)
        reformers = [fg.make(k, heading=EAST, title="a reformer").move_to(q)
                     for k, q in (("pentagon", p(-4.0, 1.6)), ("hexagon", p(-4.8, 0.6)),
                                  ("pentagon", p(-4.0, -0.4)))]
        statesmen = [fg.make(k, heading=WEST, title="a Statesman").move_to(q)
                     for k, q in (("polygon:12", p(3.2, 1.8)), ("polygon:16", p(4.2, 0.6)),
                                  ("polygon:20", p(3.2, -0.6)))]
        square = fg.character("square", heading=NORTH).move_to(p(0.0, -1.6))
        office = _Office(dx=71.0)
        self.add(*reformers, *statesmen, square, *office.parts())
        # the reformers plead from the line's first words: their rings, cued later in this line,
        # showed early, small and still, from about 0.5 s in (drafts of S07B)
        self.line("s07.040",
                  m.AnimationGroup(_anchor(self), *(r.speak() for r in reformers)),
                  m.AnimationGroup(*(s.turn_to(EAST) for s in statesmen), square.turn_to(SOUTH)),
                  self.pan(p(14.0, 1.0), run_time=4.0),
                  cues=("Let the advocates", "the Irregular Penal Laws", "I for my part"))
        clerk = office.clerk
        slow = np.radians(4)
        self.line("s07.041",
                  m.Succession(clerk.turn_by(np.radians(6), speed=slow), clerk.turn_by(np.radians(-12), speed=slow),
                               clerk.turn_by(np.radians(6), speed=slow)))
        self.clear_shot()                                  # cut in the pause

    # ── shot 9: the Via Media ─────────────────────────────────────────────────────────────
    def shot_via_media(self) -> None:
        self.shot(p(0, 0), st.CLOSE)
        # an infant Square whose west corner is 90° 30′: to the eye a regular Square
        d = 0.2 / np.tan(np.radians(90.5 / 2))
        infant = fg.Irregular([p(-1.0, 0.2), p(-1.0 - d, 0.0), p(-1.0, -0.2), p(-0.8, 0.0)], front=0,
                              title="an infant")
        corner = infant.vertices()[1]
        lens = dg.magnifier(infant, corner, zoom=8.0, radius=0.7, at=p(0.9, 0.2))
        up = _unit(infant.vertices()[0] - corner)
        true_arm = np.array([up[1], -up[0], 0.0])          # the arm a right angle would have
        arm = st.dashed(p(0.9, 0.2) + 0.08 * true_arm, p(0.9, 0.2) + 0.66 * true_arm)
        arm.set_z_index(st.Z.OVER + 2)
        reading = dg.readout(dg.degrees(90.5), p(0.0, 3.2), shot=cards.SCREEN)
        reading.set_fill(opacity=0.0)
        self.add_to_screen(reading, live=True)             # it stays while the frame moves on
        self.line("s07.042",
                  _anchor(self),
                  m.AnimationGroup(infant.appear(), m.FadeIn(lens)),
                  m.AnimationGroup(reading.animate(run_time=0.8).set_fill(opacity=1.0), m.Create(arm)),
                  self.pan(p(4.2, 0.0), run_time=4.0),
                  cues=("Not that I", "the extreme measures", "half a degree", "from the correct angularity"))

        # men of genius, forty-five minutes out
        self.clear_shot()
        self.shot(p(0, 0.4), st.ROOM)
        genius = fg.make("polygon:12", R=0.2, heading=NORTH, title="a man of genius").move_to(p(-3.0, 0.0))
        r45 = dg.readout(dg.degrees(150.75), p(-3.0, -0.8))
        self.line("s07.043a",
                  m.AnimationGroup(genius.appear(), m.FadeIn(r45)),
                  m.Indicate(r45, color=st.EYE, scale_factor=1.1),
                  cues=("men of real genius", "forty-five minutes"))
        r150 = dg.readout(dg.degrees(150.0), p(-3.0, -0.8))
        arc = [fg.make(k, heading=0.0, title="a Statesman") for k in
               ("polygon:12", "polygon:16", "polygon:20", "polygon:16", "polygon:12")]
        hub = p(-3.0, 1.2)
        for f, a in zip(arc, (30, 60, 90, 120, 150)):
            f.move_to(hub + 2.2 * _u(np.radians(a)))
            f.rotate(_toward(f, hub) - f.heading, about_point=f.centroid())
        self.line("s07.043b",
                  m.AnimationGroup(genius.grow(2.5, run_time=1.8), m.ReplacementTransform(r45, r150)),
                  m.AnimationGroup(m.LaggedStart(*(s.appear() for s in arc), lag_ratio=0.2),
                                   genius.walk_to(hub), r150.animate(run_time=1.2).shift(hub - p(-3.0, 0.0))),
                  cues=("their precious lives", "an irreparable injury to the State"))

        # the surgeons: clean geometry, no hands
        self.clear_shot()
        self.shot(p(0, 0.6), st.ROOM)
        irr = fg.Irregular.perturbed(6, R=0.9, jitter=0.15, angle_jitter=10, seed=61,
                                     title="an Irregular").move_to(p(0, 0.6))
        v0 = irr.vertices()
        c = irr.centroid()
        regular = np.array([c + 0.9 * _u(irr.heading + 2 * np.pi * k / 6) for k in range(6)])
        sides = [float(np.linalg.norm(v0[(i + 1) % 6] - v0[i])) for i in range(6)]
        lng, sht = int(np.argmax(sides)), int(np.argmin(sides))
        v1 = v0.copy()                                     # compressions: the longest side shorter
        m1 = (v0[lng] + v0[(lng + 1) % 6]) / 2
        v1[lng] = m1 + 0.82 * (v0[lng] - m1)
        v1[(lng + 1) % 6] = m1 + 0.82 * (v0[(lng + 1) % 6] - m1)
        v2 = v1.copy()                                     # extensions: the shortest side longer
        m2 = (v1[sht] + v1[(sht + 1) % 6]) / 2
        v2[sht] = m2 + 1.25 * (v1[sht] - m2)
        v2[(sht + 1) % 6] = m2 + 1.25 * (v1[(sht + 1) % 6] - m2)
        worst = int(np.argmax(np.linalg.norm(v2 - regular, axis=1)))
        v3 = v2.copy()                                     # trepannings: a corner eased into place
        v3[worst] = v2[worst] + 0.7 * (regular[worst] - v2[worst])
        v4 = v3 + 0.6 * (regular - v3)                     # colligations: the angles even out

        # The instruments keep to his corners while he is reshaped under them (drawn once,
        # they stayed where they were drawn: the ring floated off its corner, the ties' ends
        # left theirs): each is rebuilt every frame from his corners as they are then
        def clamp(sgn: int):
            def build() -> list[np.ndarray]:
                V, c_ = irr.vertices(), irr.centroid()
                a_, b_ = V[lng], V[(lng + 1) % 6]
                mid, al = (a_ + b_) / 2, _unit(b_ - a_)
                nrm = np.array([-al[1], al[0], 0.0])
                if np.dot(nrm, c_ - mid) < 0:
                    nrm = -nrm
                q_ = mid + sgn * 0.18 * nrm
                return [q_ - 0.3 * al, q_ + 0.3 * al]
            return build

        def hook(j: int):
            def build() -> list[np.ndarray]:
                V = irr.vertices()
                q_, mid = V[j], (V[sht] + V[(sht + 1) % 6]) / 2
                ang = float(np.arctan2(*(q_ - mid)[1::-1]))
                return [q_ + 0.12 * _u(t) for t in np.linspace(ang - 1.2, ang + 1.2, 12)]
            return build

        def ring_at() -> list[np.ndarray]:
            q_ = irr.vertices()[worst]
            return [q_ + 0.12 * _u(t) for t in np.linspace(0, 2 * np.pi, 33)]

        def tie(i: int, j: int):
            return lambda: [irr.vertices()[i], irr.vertices()[j]]

        clamps = [_tracking(clamp(s)) for s in (-1, 1)]
        hooks = [_tracking(hook(j)) for j in (sht, (sht + 1) % 6)]
        ring = [_tracking(ring_at)]
        ties = [_tracking(tie(0, 3)), _tracking(tie(1, 4))]
        tools = [*clamps, *hooks, *ring, *ties]
        cure_marks = dg.equal_marks(regular, count=1)
        self.add(irr, *tools)                              # unseen until their cues
        self.line("s07.044",
                  m.AnimationGroup(_fade(clamps, 0.0, 1.0), irr.reshape(v1, run_time=1.2)),
                  m.AnimationGroup(_fade(hooks, 0.0, 1.0), irr.reshape(v2, run_time=1.2)),
                  m.AnimationGroup(_fade(ring, 0.0, 1.0), irr.reshape(v3, run_time=1.0)),
                  m.AnimationGroup(_fade(ties, 0.0, 1.0), irr.reshape(v4, run_time=1.2)),
                  m.AnimationGroup(irr.reshape(regular, run_time=1.0), _fade(tools, 1.0, 0.0, run_time=0.8),
                                   m.Create(cure_marks)),
                  cues=("compressions", "extensions", "trepannings", "colligations", "wholly cured"))
        for x in tools:
            x.clear_updaters()
        self.remove(*tools)

        regulars = [fg.make(k, heading=NORTH).move_to(q)
                    for k, q in (("square", p(-4.4, 1.9)), ("pentagon", p(1.2, 1.9)), ("tradesman", p(4.2, 1.9)))]
        irregulars = [fg.Irregular.perturbed(n, jitter=0.15, seed=s, title="an Irregular").move_to(q)
                      for n, s, q in ((4, 72, p(-3.6, -1.4)), (5, 73, p(0.0, -1.4)), (3, 74, p(3.6, -1.4)))]
        line = dg.segment(p(-7.4, 0.3), p(7.4, 0.3), px=3.0)
        dashes = st.dashed(p(-7.4, 0.3), p(7.4, 0.3), px=3.0)
        self.bed_gain("music", -3, ramp=0.4, at=self.time - 0.45)   # the loop's loud phrase again
        # he is up among the regulars before the line is drawn between them (drawn with his
        # walk, the line ran through him), and stands facing north as they do. The line breaks
        # as the dashes, laid exactly on it, come in under it and it fades off them, so that its
        # gaps open in the old Transform's window (a Transform of the solid path into the dashed
        # one held it solid and switched it to dashes in one frame at its end)
        self.line("s07.045",
                  m.AnimationGroup(m.FadeOut(cure_marks),
                                   m.Succession(irr.grow(0.5 / 0.9, run_time=0.6),
                                                irr.walk_to(p(-1.6, 1.9), speed=fg.HURRY, end_heading=NORTH)),
                                   *(f.appear() for f in regulars), *(f.appear() for f in irregulars),
                                   m.Succession(m.Wait(1.5), m.Create(line, run_time=1.0))),
                  m.Succession(m.Wait(0.4),
                               m.AnimationGroup(m.FadeIn(dashes, run_time=0.2),
                                                m.FadeOut(line, run_time=1.0)),
                               m.FadeOut(dashes)),
                  cues=("a Via Media", "no fixed or absolute line of demarcation"))

        # the Medical Board, and the frame beginning to set
        baby = fg.Irregular.perturbed(5, R=0.3, jitter=0.15, seed=71, title="an infant").move_to(p(0, 0.0))
        board = [fg.make("pentagon", title="a Physician").move_to(q)
                 for q in (p(-1.4, -1.1), p(0.0, -1.7), p(1.4, -1.1))]
        for f in board:
            f.rotate(_toward(f, baby.centroid()) - f.heading, about_point=f.centroid())
        report = cards.official("Report of the Medical Board", ["recovery is improbable"],
                                numbered=False).move_to(p(0, 7.4))
        self.bed_stop("music", fade=2.0)                   # cue sheet: silence before s07.046
        self.line("s07.046a",
                  m.AnimationGroup(_anchor(self),
                                   *(m.FadeOut(f, run_time=0.8) for f in (irr, *regulars, *irregulars)),
                                   m.Succession(baby.appear(run_time=0.6), baby.flex(1.4, amplitude=0.04)),
                                   # once the irregulars have faded: the middle Physician's place
                                   # is the middle irregular's, and the two crossed in the fade
                                   *(m.Succession(m.Wait(0.6), f.appear()) for f in board)),
                  baby.flex(2.5, decay=True),
                  self.pan(p(0, 6.1), run_time=4.0),
                  m.FadeIn(report),
                  cues=("but at the period", "just beginning to set", "and when the Medical Board",
                        "recovery is improbable"))

        # the last sentence over a still frame; then a hard cut to black, and silence
        self.line("s07.046b", pause=0, breathe=False)
        self.veil(st.POINT_VOID, 1.0, z=st.Z.CARD)         # the cut to black, at once
        self.remove(report)                                # nothing left under the black
        self.beat(3.0, breathe=False)
