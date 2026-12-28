"""§ 2, Of the climate and houses in Flatland (script/s02.md): one part, `S02`, a `FlatScene`.

S02 (s02.000 to s02.026): the section card; the book's compass draws itself large and goes to
its corner while a dashed sun and stars come and go (there is no sky); loose things creep South
over a field of arrows and a Woman journeys North; rain sweeps down from the North and the
roofs of the town's west edge stop it; herringbone trees in the open country, and a traveler
going North past them; the desolate plain, the Square standing still while an hours counter
runs, until the rain comes and shows him North; three walkers on a street, the robust one
drawing ahead; a Square and two Ladies shuffling over the North side of the cross street; the
windowless house, the camera passing through its wall with no change of light while two days
and two nights run on a counter; the forbidden question before the Asylum, its tax, and its
prohibition; the Square alone among mocking countrymen while, for the audience only, the
ground's lift brightens round him; the p. 15 figure with its letters, its doubled roof, and its
two doors; why there are no square or triangular houses: 90°, 60°, and 108°, the dim lines of a
house beside the bright lines of people, an absent-minded traveler running onto a corner, the
state buildings; the old district's square houses taxed and turned to pentagons, the pentagon
spreading through the country; an antiquarian before the last square house.

Screen-layer members (the compass, the counters) are changed only by procedures that set their
paint, or by tweens in lines whose frame does not move: a tween of a member of the screen layer
while the frame breathes leaves it off its place (measured in this section's probe: an Indicate
of the compass in a breathing beat left it 0.16 to 0.19 screen units off; a FadeIn of a live
counter 0.06).

Draft:  python tools/draft.py S02
Mix:    python tools/check_mix.py S02
"""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
import manimgx as m
from manimgx.animation import clock

from flatland import cards, sfx
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
PI = np.pi
DEG = np.pi / 180
ONE_FRAME = 1.0 / 30.0


# ── local helpers (scene code) ──────────────────────────────────────────────────────────


def u(angle: float) -> np.ndarray:
    """The unit vector at an angle (radians)."""
    return np.array([np.cos(angle), np.sin(angle), 0.0])


def unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v


def along(a: np.ndarray, b: np.ndarray, t: float) -> np.ndarray:
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * float(t)


def flash(at: np.ndarray, *, radius: float = 0.22, length: float | None = None,
          px: float = 1.5, color: Any = st.STONE, lines: int = 12,
          shot: st.Shot | None = None, run_time: float = 1.0) -> m.Animation:
    """`m.Flash` with its rays `px` master pixels wide in the shot it is seen in (ManimGX's
    default width is in scene units)."""
    s = shot or st.shot()
    return m.Flash(np.asarray(at, float), color=color, flash_radius=radius,
                   line_length=0.55 * radius if length is None else length, num_lines=lines,
                   line_stroke_width=s.sw(px), run_time=run_time)


def instant(act: Any, *, run_time: float = ONE_FRAME) -> m.Animation:
    """A procedure that calls `act()` once, when it begins (it lasts `run_time`)."""
    done: list[bool] = []

    def step(_: m.Mobject, a: float) -> None:
        if not done:
            done.append(True)
            act()

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.linear, remover=True)


def _leaves(*mobs: m.Mobject) -> list[m.VMobject]:
    out: list[m.VMobject] = []
    for mob in mobs:
        out += [x for x in mob.family_members_with_points() if isinstance(x, m.VMobject)]
    return out


def _alphas(mob: m.Mobject) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    return [(np.array(leaf.stroke_rgbas, float)[:, 3].copy(),
             np.array(leaf.background_stroke_rgbas, float)[:, 3].copy(),
             np.array(leaf.fill_rgbas, float)[:, 3].copy()) for leaf in _leaves(mob)]


def _set_alphas(mob: m.Mobject, alphas: Sequence[tuple[np.ndarray, np.ndarray, np.ndarray]],
                k: float) -> m.Mobject:
    for leaf, saved in zip(_leaves(mob), alphas):
        for name, a in zip(("stroke_rgbas", "background_stroke_rgbas", "fill_rgbas"), saved):
            rows = np.array(getattr(leaf, name), float)
            if len(rows) and len(a):
                rows[:, 3] = np.resize(a, len(rows)) * k
                setattr(leaf, name, rows)
    return mob


class Hidden:
    """A world mobject added to the scene now, unseen, and brought up or down later by tweens
    of its own opacities (a keyed Transform): nothing introduces it, so no play brings it in
    before its cue. (ManimGX's `Scene._bring` adds, as a play begins, what a non-introducer of
    the play acts on unless an introducer earlier in the play promised it: a zoom's restroke
    follower for a member of a group that a later cue fades in, or a FadeOut of a new Group
    holding mobjects faded in later, showed them from the line's first frame.)"""

    def __init__(self, scene: m.Scene, mob: m.Mobject) -> None:
        self.mob = mob
        self.saved = _alphas(mob)
        _set_alphas(mob, self.saved, 0.0)
        scene.add(mob)

    def to(self, k: float, run_time: float = 0.8) -> m.Animation:
        return m.Transform(self.mob, keys=(None, lambda c: _set_alphas(c, self.saved, k)),
                           run_time=run_time)


def planned(fig: fg.Figure, center: np.ndarray, heading: float, make: Any) -> m.Animation:
    """A figure's motion made as if from the pose it will have when the motion begins.

    A motion's run time is planned when it is made, from where the figure stands then, and it
    plays the path planned when it begins in that time: a walk chained after another motion
    (in a Succession, or on a later cue of the same line) would run at the wrong speed. The
    figure is set at the pose for the call and put back (no frame is drawn meanwhile)."""
    c0, h0 = fig.centroid(), float(fig.heading)
    c1 = np.asarray(center, float)
    d = float(heading) - h0
    fig.rotate(d, about_point=c0)
    fig.shift(c1 - c0)
    try:
        anim = make()
    finally:
        fig.shift(c0 - c1)
        fig.rotate(-d, about_point=c0)
    return anim


def lift_hex(x: float, y: float, *, lift: float = 8.0) -> str:
    """The ground's color at a point of the screen (screen units, origin at its center):
    bible § 1.5's lift, GROUND + Δ·exp(−r²/2σ²)·(1, 0.92, 0.78), σ 0.42 frame widths."""
    w = 8.0 * 16 / 9
    r2 = (x * x + y * y) / (w * w)
    d = lift * np.exp(-r2 / (2 * 0.42 ** 2))
    rgb = np.array([13.0, 12.0, 11.0]) + d * np.array([1.0, 0.92, 0.78])
    return "#" + "".join(f"{int(round(v)):02x}" for v in np.clip(rgb, 0, 255))


class Lit:
    """The opacity of screen-layer members, set by procedures that touch only their paint
    (so the frame's breaths and zooms, which carry the live layer, never fight them)."""

    def __init__(self, *mobs: m.Mobject) -> None:
        self.leaves = _leaves(*mobs)
        self.full = []
        for x in self.leaves:
            s = np.asarray(x.stroke_rgbas, float)
            f = np.asarray(x.fill_rgbas, float)
            self.full.append((float(s[:, 3].max()) if len(s) else 0.0,
                              float(f[:, 3].max()) if len(f) else 0.0))
        self.level = 1.0

    def set(self, level: float) -> Lit:
        for x, (s, f) in zip(self.leaves, self.full):
            if s > 0:
                x.set_stroke(opacity=s * level)
            if f > 0:
                x.set_fill(opacity=f * level)
        self.level = float(level)
        return self

    def to(self, level: float, run_time: float = 0.6) -> m.Animation:
        state: dict[str, float] = {}

        def step(_: m.Mobject, a: float) -> None:
            if "l0" not in state:
                state["l0"] = self.level
            self.set(state["l0"] + (level - state["l0"]) * a)

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                     rate_func=m.smooth, remover=True)


def fade_now(*mobs: m.Mobject, run_time: float = 0.6) -> m.Animation:
    """A procedure fading screen-layer members out from their opacities as they are when it
    begins (a counter's glyphs are new after it counts)."""
    state: dict[str, Lit] = {}

    def step(_: m.Mobject, a: float) -> None:
        if "lit" not in state:
            state["lit"] = Lit(*mobs)
        state["lit"].set(1.0 - a)

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.smooth, remover=True)


def glint(*mobs: m.Mobject, color: Any = st.EDGE, run_time: float = 1.0) -> m.Animation:
    """A procedure that turns members' paint toward `color` and back (there and back), never
    touching their points: an Indicate without the scale, for the live screen layer."""
    target = np.array(m.ManimColor(color).to_rgb(), float)
    state: dict[str, Any] = {}

    def step(_: m.Mobject, a: float) -> None:
        if "rows" not in state:
            leaves = _leaves(*mobs)
            state["rows"] = [(x, np.array(x.stroke_rgbas, float), np.array(x.fill_rgbas, float))
                             for x in leaves]
        k = float(m.there_and_back(a))
        for x, s, f in state["rows"]:
            if len(s):
                rows = s.copy()
                rows[:, :3] = s[:, :3] + (target - s[:, :3]) * k
                x.stroke_rgbas = rows
            if len(f):
                rows = f.copy()
                rows[:, :3] = f[:, :3] + (target - f[:, :3]) * k
                x.fill_rgbas = rows

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.linear, remover=True)


class Creep:
    """Idle loose things drifting South (§ 2, bible § 2.7: 0.03 u/s, one dt updater on their
    group, through lines and pauses until the cut), and their glint on a cue, made by the same
    updater: a tween of a drifting group would recompose it from where it was and undo the
    drift (FlatMixin.drift's rule)."""

    def __init__(self, mob: m.Mobject, velocity: np.ndarray) -> None:
        self.mob = mob
        self.v = np.asarray(velocity, float)
        self.t = 0.0
        self.glints: list[tuple[float, float]] = []
        self.leaves = _leaves(mob)
        self.base = [(np.array(x.stroke_rgbas, float), np.array(x.fill_rgbas, float))
                     for x in self.leaves]
        self.edge = np.array(m.ManimColor(st.EDGE).to_rgb(), float)
        self.k = 0.0

    def _step(self, mob: m.Mobject, dt: float) -> None:
        d = max(0.0, float(dt))
        self.t += d
        if d > 0:
            mob.shift(self.v * d)
        k = 0.0
        for t0, T in self.glints:
            a = (self.t - t0) / T
            if 0.0 <= a <= 1.0:
                k = max(k, float(m.there_and_back(a)))
        if abs(k - self.k) > 1e-6:
            self._paint(k)

    def _paint(self, k: float) -> None:
        for x, (s, f) in zip(self.leaves, self.base):
            if len(s):
                rows = s.copy()
                rows[:, :3] = s[:, :3] + (self.edge - s[:, :3]) * k
                x.stroke_rgbas = rows
            if len(f):
                rows = f.copy()
                rows[:, :3] = f[:, :3] + (self.edge - f[:, :3]) * k
                x.fill_rgbas = rows
        self.k = k

    def start(self) -> m.Animation:
        """An instant animation: the drift begins when it does."""

        def act() -> None:
            self.mob.add_updater(self._step)
            if hasattr(self.mob, "_stamp"):
                self.mob._stamp(clock.now, recursive=False)

        return instant(act)

    def glint(self, run_time: float = 1.5) -> m.Animation:
        """The loose things glint (`EDGE`, there and back) from the moment it begins."""
        return instant(lambda: self.glints.append((self.t, run_time)), run_time=run_time)


def sun_glyph(at: np.ndarray, *, radius: float = 0.45, rays: int = 8,
              opacity: float = 0.7) -> m.VGroup:
    """What is not there (script/s02.md LR3, scene code by docs/library.md § 19): a dashed
    `STONE` circle with short dashed rays, a hypothetical sun (bible § 1.4)."""
    c = np.asarray(at, float)
    disc = dg.dashed_circle(c, radius)
    spokes = [st.dashed(c + (radius + 0.12) * u(a), c + (radius + 0.40) * u(a))
              for a in np.arange(rays) * 2 * PI / rays + PI / rays]
    g = m.VGroup(disc, *spokes)
    g.set_stroke(opacity=opacity)
    g.set_z_index(st.Z.OVER)
    return g


def star_glyph(at: np.ndarray, *, radius: float = 0.15, opacity: float = 0.7) -> m.VMobject:
    """A small dashed five-pointed star, hypothetical (bible § 1.4)."""
    c = np.asarray(at, float)
    pts = [c + (radius if k % 2 == 0 else 0.42 * radius) * u(PI / 2 + k * PI / 5)
           for k in range(10)]
    path = m.VMobject()
    path.set_points_as_corners([*pts, pts[0]])
    path.set_stroke(st.STONE, width=1.0)
    star = dg.dashed_copy(path)
    star.set_stroke(opacity=opacity)
    star.set_z_index(st.Z.OVER)
    return star


def arrow_field(area: tuple[float, float, float, float], *, spacing: float = 2.0,
                skip: tuple[float, float, float, float] | None = None,
                opacity: float = 0.35) -> m.VGroup:
    """`world.south_field`'s faint field of `STONE` arrows pointing South, one path per row,
    rows North to South, with no arrow whose shaft reaches into `skip` (the compass's corner,
    so no arrow runs through its letters)."""
    x0, y0, x1, y1 = (float(a) for a in area)
    s = float(spacing)
    shaft, head = 0.45 * s, 0.12 * s
    rows = world.Sketch()
    for j, y in enumerate(np.arange(y1 - s / 2, y0, -s)):
        off = s / 2 if j % 2 else 0.0
        arrows = []
        for x in np.arange(x0 + s / 2 + off, x1, s):
            if skip is not None and skip[0] - 0.3 <= x <= skip[2] + 0.3 and \
                    skip[1] - shaft <= y <= skip[3] + shaft:
                continue
            tip = p(x, y - shaft / 2)
            arrows.append([p(x, y + shaft / 2), tip])
            arrows.append([tip + head * np.array([-np.sin(0.5), np.cos(0.5), 0]), tip,
                           tip + head * np.array([np.sin(0.5), np.cos(0.5), 0])])
        if arrows:
            rows.add(world.Lines(arrows, role="partition", opacity=opacity))
    rows._unseen = True
    rows.set_z_index(st.Z.UNDER)
    return rows


def scatter(n: int, rect: tuple[float, float, float, float], *, gap: float,
            avoid: Sequence[tuple[float, float, float, float]] = (), seed: int = 0
            ) -> list[np.ndarray]:
    """n seeded points in a rectangle, at least `gap` apart and outside every `avoid` box."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = rect
    out: list[np.ndarray] = []
    for _ in range(40000):
        if len(out) >= n:
            break
        q = p(rng.uniform(x0, x1), rng.uniform(y0, y1))
        if any(a[0] <= q[0] <= a[2] and a[1] <= q[1] <= a[3] for a in avoid):
            continue
        if any(np.linalg.norm(q - o) < gap for o in out):
            continue
        out.append(q)
    return out


class _Lot:
    """An ordinary house's footprint, for `world.Rain`'s blockers over a town drawn as a
    plan (combined paths have no `vertices()`)."""

    def __init__(self, center: np.ndarray, R: float = 3.5) -> None:
        c = np.asarray(center, float)
        self._v = np.array([c + R * u(a) for a in (np.pi / 2 + k * 2 * np.pi / 5 for k in range(5))])

    def vertices(self) -> np.ndarray:
        return self._v


def side_walls(house: world.House) -> m.VGroup:
    """A copy of a house's two side walls (West and East, North to South, broken at their
    doors) in `EDGE`, for light running down them."""
    N, W, SW, SE, E = house.vertices()
    m0, m1 = house.doorway("men")
    w0, w1 = house.doorway("women")
    west = world.Lines([[W, m0], [m1, SW]], role="wall")
    east = world.Lines([[E, w0], [w1, SE]], role="wall")
    g = m.VGroup(west, east)
    g.set_stroke(st.EDGE, width=st.shot().sw(3.0), opacity=1.0)
    g.set_z_index(st.Z.OVER)
    return g


def outline_round(house: world.House) -> m.VMobject:
    """A house's outline the way round from the Men's door, broken only at its two doors."""
    N, W, SW, SE, E = house.vertices()
    m0, m1 = house.doorway("men")
    w0, w1 = house.doorway("women")
    path = world.Lines([[m0, W, N, E, w0], [w1, SE, SW, m1]], role="wall")
    path.set_stroke(st.EDGE, width=st.shot().sw(3.0), opacity=1.0)
    path.set_z_index(st.Z.OVER)
    return path


def triangle(center: np.ndarray, side: float, *, px: float = 2.0) -> m.VMobject:
    """A solid `STONE` equilateral triangle, vertex North (a state building, § 2)."""
    c = np.asarray(center, float)
    R = side / np.sqrt(3.0)
    v = [c + R * u(PI / 2), c + R * u(PI / 2 + 2 * PI / 3), c + R * u(PI / 2 + 4 * PI / 3)]
    t = st.polyline([*v, v[0]], px=px, color=st.STONE)
    t.set_z_index(st.Z.INANIMATE)
    return t


def counter_with(value: int, right: np.ndarray, caption: str
                 ) -> tuple[dg.Counter, m.Mobject, m.VGroup]:
    """A counter in screen units, right-aligned at `right` (its right edge stays put as it
    grows, so the number never runs into its caption), with an italic `STONE` caption to its
    right, their bottoms on one baseline."""
    num = dg.counter(value, right, shot=cards.SCREEN, align="right")
    num.shift(np.asarray(right, float) - num.get_right())
    cap = st.text(caption, 36, italic=True, color=st.STONE, shot=cards.SCREEN)
    cap.next_to(num, m.RIGHT, buff=0.18, aligned_edge=m.DOWN)
    return num, cap, m.VGroup(num, cap)


def backdrops(scene: FlatScene, letters: Sequence[m.Mobject]) -> m.VGroup:
    """Behind each of the compass's letters, a rectangle in the ground's own color there (fill
    0.9, no edge) in the live screen layer, under the letters: rain passing behind a letter is
    hidden there, as the strip's backing hides plan lines behind its label (bible § 4.1), and
    the rectangle reads as ground. For the shots where it rains."""
    c, k = scene._frame_center(), scene._frame_height() / 8.0
    group = m.VGroup()
    for x in letters:
        lo = (x.get_corner(m.DL) - c) / k
        hi = (x.get_corner(m.UR) - c) / k
        mid = (lo + hi) / 2
        rect = m.Rectangle(width=float(hi[0] - lo[0]) + 0.12, height=float(hi[1] - lo[1]) + 0.12)
        rect.set_fill(lift_hex(float(mid[0]), float(mid[1])), opacity=0.9).set_stroke(width=0)
        rect.move_to(p(float(mid[0]), float(mid[1])))
        group.add(rect)
    group.set_z_index(st.Z.HUD - 0.5)
    scene.add_to_screen(group, live=True)
    return group


class Plate15:
    """The book's p. 15 figure, recreated from the transcript (script/s02.md shot 8): a regular
    pentagon of circumradius 2.6 turned 13° clockwise from apex-up, its corners O 77°, F 5°,
    B −67°, A −139°, R 149°; `STONE` 1.5 px. The outline is in pieces clockwise from O, so the
    two door gaps can open; the roof's heavier, partly doubled strokes; jambs and dotted gaps;
    the script labels, set level (an underline under a sloped label would run through the
    label's box, which the layout check reads as a line through the text)."""

    ANGLES = {"O": 77.0, "F": 5.0, "B": -67.0, "A": -139.0, "R": 149.0}

    def __init__(self, R: float = 2.6) -> None:
        v = {k: R * u(a * DEG) for k, a in self.ANGLES.items()}
        O, F, B, A, Rr = v["O"], v["F"], v["B"], v["A"], v["R"]
        self.O, self.F, self.B, self.A, self.R = O, F, B, A, Rr
        self.corners = [O, F, B, A, Rr]
        # the Women's door in FB: an eighth of the wall, its middle a third of the way up from B
        w_lo, w_hi = along(B, F, 1 / 3 - 1 / 16), along(B, F, 1 / 3 + 1 / 16)
        # the Men's door in RA: solid a quarter of the wall down from R and a fifth up from A
        m_hi, m_lo = along(Rr, A, 0.25), along(Rr, A, 0.80)
        self.w_mid, self.m_mid = along(w_lo, w_hi, 0.5), along(m_hi, m_lo, 0.5)
        pieces = [(O, F), (F, w_hi), (w_hi, w_lo), (w_lo, B), (B, A), (A, m_lo), (m_lo, m_hi),
                  (m_hi, Rr), (Rr, O)]
        self.pieces = [dg.segment(a, b) for a, b in pieces]
        self.lengths = [float(np.linalg.norm(b - a)) for a, b in pieces]
        self.women_gap, self.men_gap = self.pieces[2], self.pieces[6]

        def inward(a: np.ndarray, b: np.ndarray) -> np.ndarray:
            d = unit(b - a)
            n = np.array([-d[1], d[0], 0.0])
            return n if np.dot(n, -(a + b) / 2) > 0 else -n

        n_ro, n_of = inward(Rr, O), inward(O, F)
        dbl = 0.035
        self.roof_RO = m.VGroup(dg.segment(Rr, O, px=3.5),
                                dg.segment(Rr + dbl * n_ro, along(Rr, O, 0.45) + dbl * n_ro))
        self.roof_OF = m.VGroup(dg.segment(O, F, px=3.5),
                                dg.segment(O + dbl * n_of, F + dbl * n_of))

        def jambs(a: np.ndarray, b: np.ndarray, ends: Sequence[np.ndarray]) -> m.VGroup:
            d = unit(b - a)
            n = np.array([-d[1], d[0], 0.0])
            return m.VGroup(*(dg.segment(q - 0.06 * n, q + 0.06 * n) for q in ends))

        self.women_jambs = jambs(B, F, (w_lo, w_hi))
        self.men_jambs = jambs(Rr, A, (m_hi, m_lo))
        self.women_dots = st.dashed(w_hi, w_lo, on=2, off=4)
        self.men_dots = st.dashed(m_hi, m_lo, on=2, off=4)
        for x in (self.women_dots, self.men_dots):
            x.set_z_index(st.Z.OVER)
        # the script labels (bible § 7.7: italic lowercase, 36, STONE), level
        wl = st.text("Women's door", 36, italic=True, color=st.STONE)
        wl.shift(self.w_mid + p(-0.45, 0.28) - wl.get_corner(m.DR))
        ml = st.text("Men's door", 36, italic=True, color=st.STONE)
        ml.shift(self.m_mid + p(0.36, 0.12) - ml.get_corner(m.DL))
        gap = 0.075
        wu = st.polyline([wl.get_corner(m.DL) + p(0, -gap), wl.get_corner(m.DR) + p(0, -gap),
                          self.w_mid], px=1.5, color=st.STONE)
        mu = st.polyline([self.m_mid, ml.get_corner(m.DL) + p(0, -gap),
                          ml.get_corner(m.DR) + p(0, -gap)], px=1.5, color=st.STONE)
        for x in (wl, ml, wu, mu):
            x.set_z_index(st.Z.OVER)
        self.women_label, self.women_under = wl, wu
        self.men_label, self.men_under = ml, mu
        self.letters = dg.letters(self.corners, ["O", "F", "B", "A", "R"])

    def geometry(self) -> list[m.Mobject]:
        """Everything that scales with the figure (not its text), as it stands after s02.019b."""
        keep = [x for x in self.pieces if x is not self.women_gap and x is not self.men_gap]
        return [*keep, self.roof_RO, self.roof_OF, self.women_jambs, self.men_jambs,
                self.women_dots, self.men_dots]


# ── S02 ─────────────────────────────────────────────────────────────────────────────────


class S02(FlatScene):
    """¶ 1 to ¶ 7: the compass; the South and the rain; the desolate plain; the North side of the
    way; no windows; the forbidden question; mocked; the p. 15 house; no square or triangular
    houses; the pentagon prevails; the antiquarian."""

    section = "s02"
    start_width = st.ROOM
    start_center = (-832.0, 92.0)

    def construct(self) -> None:
        # the open country's west edge and the town's: built before the card, off the frame
        self.trees = self.build_trees()
        self.town_edge = world.TOWN.build((-805, 70, -760, 120), detail="full")
        self.add(*self.trees, self.town_edge)
        self.part_open()           # card_flat; the § 2 card while s02.000 is read
        self.beat(0.5)             # the empty open country
        self.four_points()
        self.no_sky()
        self.desolate_plain()
        self.north_side()
        self.no_windows()
        self.forbidden_question()
        self.mocked()
        self.plate_15()
        self.no_squares()
        self.pentagon_prevails()
        self.antiquarian()
        self.part_close()          # to black in 1.0 s; bed_home fades over the last 2 s

    # ── small tools ─────────────────────────────────────────────────────────────────────
    def offset(self, line_id: str, phrase: str, edge: str = "start") -> float:
        """Seconds into an upcoming line at which a phrase is spoken."""
        return self.predict(line_id, phrase, edge=edge) - self.predict(line_id)

    def screen_pose(self) -> tuple[np.ndarray, float]:
        """The frame's center and its scale over the 8-unit screen frame, now."""
        return self._frame_center(), self._frame_height() / 8.0

    # ── setup pieces ────────────────────────────────────────────────────────────────────
    def build_trees(self) -> list[m.VGroup]:
        """Six herringbone trees, trunks at x −846 to −840.8 (bible § 3.4): their branches stay
        a unit clear of the opening ROOM frame (x > −839.1), and they stand at the west edge of
        the STREET frame from s02.002 on."""
        spec = ((-846.0, 93.4, 3.0, 1), (-844.8, 86.4, 3.2, 2), (-843.5, 96.2, 2.8, 3),
                (-842.5, 89.6, 3.8, 4), (-841.5, 84.8, 2.6, 5), (-840.8, 93.0, 2.6, 6))
        return [world.tree(p(x, y), height=h, seed=s) for x, y, h, s in spec]

    # ── shot 1: the four points (¶ 1: s02.001) ──────────────────────────────────────────
    def four_points(self) -> None:
        comp = world.compass(size=3.0)          # laid out in screen units, top right
        comp.shift(-comp[0].get_center())       # its long line centered on the screen
        c, k = self.screen_pose()
        comp.scale(k, about_point=m.ORIGIN, scale_stroke=True)
        comp.shift(c)                           # in the world, over the frame, for this line
        # docs/sound.md § 3.3; ducked 12 dB under the voice, as § 6 ducks it (the default 9
        # left the bed 14.4 LU under the voice in s02.003a; check_mix asks 15)
        self.bed("bed_plane", depth=12)
        self.line("s02.001",
                  m.Create(comp[0], run_time=1.2),
                  m.FadeIn(comp[1]), m.FadeIn(comp[2]), m.FadeIn(comp[4]), m.FadeIn(comp[3]),
                  cues=("four points of the compass", "North,", "South,", "East,", "and West."))
        # into the live screen layer, where it rides the frame (no visible change)
        self.remove(*comp.submobjects)
        c, k = self.screen_pose()
        comp.shift(-c)
        comp.scale(1.0 / k, about_point=m.ORIGIN, scale_stroke=True)
        self.add_to_screen(comp, live=True)
        self.comp = comp
        self.comp_lit = Lit(comp)
        self.letters_lit = Lit(*comp.submobjects[1:])

    # ── shot 2: a compass without a sky (¶ 2: s02.002 to s02.008) ───────────────────────
    def no_sky(self) -> None:
        comp = self.comp
        # where the compass goes: the corner of a compass of size 1 (congruent to this one at 1/3)
        ref = world.compass(size=1.0)
        c, k = self.screen_pose()
        corner = c + k * ref.get_center()
        sun = sun_glyph(p(-834.6, 94.6))
        stars = m.VGroup(star_glyph(p(-837.8, 95.0)), star_glyph(p(-830.4, 95.3)),
                         star_glyph(p(-828.8, 94.3), radius=0.12))
        # twelve loose things over the plain (seven twigs, five dots), clear of the paths, the
        # trees, and the compass's corner
        avoid = [(-829.0, 85.5, -827.0, 96.5), (-839.6, 86.0, -837.2, 94.0),
                 (-847.0, 83.0, -839.6, 101.0), (-823.0, 94.5, -814.0, 101.0)]
        spots = scatter(12, (-842.0, 86.0, -817.5, 99.0), gap=2.4, avoid=avoid, seed=21)
        rng = np.random.default_rng(22)
        loose = m.VGroup()
        for i, q in enumerate(spots):
            if i < 7:
                a = rng.uniform(0, PI)
                twig = st.polyline([q - 0.15 * u(a), q + 0.15 * u(a)], px=1.5, color=st.STONE)
                twig.set_z_index(st.Z.INANIMATE)
                loose.add(twig)
            else:
                dot = m.Circle(radius=0.05).set_fill(st.STONE, opacity=1.0).set_stroke(width=0)
                dot.move_to(q).set_z_index(st.Z.INANIMATE)
                loose.add(dot)
        # in the scene unseen, raised and lowered by tweens of their opacity (see `Hidden`)
        sun_h, stars_h, loose_h = Hidden(self, sun), Hidden(self, stars), Hidden(self, loose)
        self.line("s02.002",
                  m.AnimationGroup(comp.animate(run_time=1.2).scale(1 / 3).move_to(corner),
                                   sun_h.to(1.0, run_time=1.0)),
                  m.Succession(stars_h.to(1.0, run_time=0.5), m.Wait(0.4),
                               m.AnimationGroup(sun_h.to(0.0, run_time=0.9),
                                                stars_h.to(0.0, run_time=0.9))),
                  loose_h.to(1.0, run_time=1.5),
                  self.zoom(st.STREET, center=p(-830, 92), run_time=2.5),
                  cues=("There being no sun", "nor other heavenly bodies,",
                        "the North in the usual way;", "but we have a method of our own."),
                  breathe=False)
        self.remove(sun, stars)

        # ¶ 2: the attraction to the South; the loose things creep
        field = arrow_field((-845, 84, -815, 101), spacing=2.0,
                            skip=(-822.5, 94.8, -814.0, 101.5))
        creep = Creep(loose, 0.03 * m.DOWN)
        self.line("s02.003a",
                  m.AnimationGroup(m.FadeIn(field, lag_ratio=0.08, run_time=2.0), creep.start()),
                  cues=("a constant attraction to the South;",))

        # half a unit off the script's x = -828, which is a column of the field's arrows: there
        # her line ran through every arrow of the column as she passed it
        woman = fg.Woman(heading=NORTH).move_to(p(-828.5, 87.0))
        self.line("s02.003b",
                  creep.glint(run_time=1.6),
                  m.Succession(m.AnimationGroup(woman.swaying("tick"), woman.appear(run_time=0.6)),
                               woman.walk_to(p(-828.5, 95.0), speed=0.7 * fg.WALK)),
                  m.AnimationGroup(m.Indicate(comp, scale_factor=1.15, color=st.EDGE,
                                              run_time=1.4),
                                   field.animate(rate_func=m.there_and_back, run_time=1.6)
                                   .set_stroke(opacity=0.6)),
                  cues=("this is very slight—so", "even a Woman in reasonable health",
                        "serve as a compass"),
                  breathe=False)         # a tween of the compass: no frame tween under it

        # the rain from the North; the compass's letters get their ground-colored backdrops
        houses = [h for h in self.town_edge.submobjects if isinstance(h, world.House)]
        # one fixed area over every frame of s02.005 to s02.008, the two pans and the breaths
        # included: a rain that follows the frame (area=None) brings the streaks a pan leaves
        # behind back in only at the top, so the side the pan uncovers stood dry for seconds
        # (the houses' column in s02.006, the trees in s02.007)
        rain = world.Rain(area=(-850.0, 81.5, -774.0, 102.5), blockers=houses)
        self.backs = backdrops(self, comp.submobjects[1:])
        self.bed("rain", layer="ambience", fade=4, depth=6)   # 6 dB down under speech (§ 7.1)
        self.line("s02.005",
                  rain.begin(sweep=True),
                  glint(comp[1], run_time=1.2),
                  cues=("Moreover the rain", "always from the North,"))

        # the houses' side-walls and roofs, east at the town's edge (the frame stops 2 u short
        # of the script's −790 so that the compass's letters stand in the street, not on a roof)
        shown = [h for h in houses if abs(h.center[0] + 792) < 10 and abs(h.center[1] - 92) < 10]
        self.line("s02.006",
                  self.pan(p(-792, 92), run_time=6.0),
                  m.LaggedStart(*(m.ShowPassingFlash(side_walls(h), time_width=0.4, run_time=1.4)
                                  for h in shown), lag_ratio=0.25),
                  m.LaggedStart(*(m.Indicate(h[0], scale_factor=1.0, color=st.EDGE, run_time=1.2)
                                  for h in shown), lag_ratio=0.25),
                  cues=("in the towns", "side-walls running", "the roofs may keep off the rain"))

        # back west to the trees; a traveler beside them
        traveler = fg.make("pentagon", heading=NORTH).move_to(p(-838.4, 87.0))
        trees_east_first = sorted(self.trees, key=lambda t: -float(t.get_center()[0]))
        self.line("s02.007",
                  self.pan(p(-832, 92), run_time=6.0),
                  m.AnimationGroup(
                      m.LaggedStart(*(m.Indicate(t, scale_factor=1.0, color=st.EDGE, run_time=1.0)
                                      for t in trees_east_first), lag_ratio=0.15),
                      traveler.appear()),
                  cues=("In the country,", "serve as some sort of guide."))
        self.line("s02.008",
                  traveler.walk_to(p(-838.4, 93.0)),
                  rain.end(drain=True),
                  cues=("Altogether,", "our bearings."))
        self.bed_stop("ambience", fade=4)

    # ── shot 3: the desolate plain (¶ 3: s02.009a, s02.009b) ────────────────────────────
    def desolate_plain(self) -> None:
        comp = self.comp
        self.clear_shot(comp, self.backs)
        self.shot(p(-1600, -1200), st.STREET)
        square = fg.character("square", heading=WEST).move_to(p(-1595, -1200))
        self.add(square)
        self.square = square
        self.line("s02.009a",
                  m.Succession(square.walk_to(p(-1600, -1200)), square.turn_by(-35 * DEG)),
                  self.letters_lit.to(0.15, run_time=1.2),
                  cues=("walking sometimes", "no houses nor trees"))
        self.bed_gain("music", -8, ramp=2, at=self.word_time("desolate plain"))

        hours, cap, group = counter_with(0, p(-5.3, -2.3), "hours")
        self.add_to_screen(group, live=True)
        lit = Lit(group)
        lit.set(0.0)
        rain = world.Rain(area=None, frame=self.camera.frame)
        here = p(-1600, -1200)
        self.line("s02.009b",
                  m.Succession(lit.to(1.0, run_time=0.5),
                               hours.count_to(5, run_time=2.2, rate_func=m.linear, words=cap)),
                  m.AnimationGroup(rain.begin(sweep=True), fade_now(group, run_time=0.6),
                                   m.Succession(m.Wait(0.5), square.turn_to(NORTH))),
                  planned(square, here, NORTH, lambda: square.walk_to(p(-1600, -1198.5))),
                  cues=("remain stationary for hours together,", "the rain came",
                        "continuing my journey."))
        self.bed("rain_far", layer="ambience", fade=3, at=self.word_time("rain"))

    # ── shot 4: the North side of the way (¶ 3: s02.010a, s02.010b, s02.011) ────────────
    def north_side(self) -> None:
        comp = self.comp
        self.clear_shot(comp, self.backs)
        # the street x = −711 left of center: the compass's corner falls on open ground
        # between the house columns (x −698.7 to −687.3), not on a roof
        self.shot(p(-705.5, 94), st.STREET)
        self.letters_lit.set(1.0)
        rect = (-745, 66, -664, 112)
        self.add(world.TOWN.build(rect, detail="plan"))
        field = arrow_field((-721, 85.5, -696, 102.5), spacing=2.5, opacity=0.2)
        self.add(field)
        # a fixed area over both frames of the shot and the pan between them (see s02.005)
        rain = world.Rain(area=(-722.0, 72.5, -686.0, 103.5), density=0.25,
                          blockers=[_Lot(c) for c in world.TOWN.lots(rect)])
        self.add(rain)
        rain.start()
        aged = fg.make("pentagon", heading=NORTH).move_to(p(-713, 87.0)).set_eye(0.8)
        woman = fg.Woman(heading=NORTH).move_to(p(-711, 87.0))
        robust = fg.make("square", heading=NORTH).move_to(p(-709, 87.0))
        # the cross street y = 80, out of the first frame
        square = fg.character("square", heading=WEST).move_to(p(-694.0, 80.0))
        lady = fg.Woman(heading=EAST).move_to(p(-706.0, 81.2))
        self.add(aged, woman, robust, square, lady)
        self.line("s02.010a",
                  m.AnimationGroup(
                      aged.walk_to(p(-713, 93.3), speed=0.7 * fg.WALK),
                      m.Succession(woman.swaying("tick"),
                                   woman.walk_to(p(-711, 93.3), speed=0.7 * fg.WALK)),
                      robust.walk_to(p(-709, 96.0))),
                  cues=("On the weak and aged,",))

        lid = "s02.010b"
        t_go = self.offset(lid, "a point of breeding,")
        t_aside = self.offset(lid, "always to give her")
        walk1 = 2.5 + 0.3                               # 2.5 u, the trapezoid's ramp
        self.line(lid,
                  m.AnimationGroup(
                      self.pan(p(-702, 82), run_time=2.7),
                      m.Succession(lady.swaying("tick"), lady.walk_to(p(-700.5, 81.2))),
                      m.Succession(square.walk_to(p(-696.5, 80.0)),
                                   m.Wait(max(0.0, t_aside - t_go - walk1)),
                                   planned(square, p(-696.5, 80.0), WEST,
                                           lambda: square.walk_to(p(-697.8, 78.6),
                                                                  end_heading=WEST)))),
                  cues=("a point of breeding,",))
        rain.stop(drain=True)
        self.bed_stop("ambience", fade=3)
        self.bed_gain("music", 0, ramp=4)

        lid = "s02.011"
        t0 = self.offset(lid, "by no means")
        t_rude = self.offset(lid, "rude health")
        lady2 = fg.Woman(heading=EAST).move_to(p(-705.5, 80.0))
        back = 2.94                                     # the step back to the middle, with turns
        lady2_in = 0.6 + 3.0 + 0.3                      # appear, then 3 u
        pc = (comp[1].get_center() + comp[2].get_center()) / 2
        self.line(lid,
                  m.AnimationGroup(
                      lady.walk_to(p(-690.5, 81.2)),
                      m.Succession(m.AnimationGroup(lady2.swaying("tick"),
                                                    lady2.appear(run_time=0.6)),
                                   lady2.walk_to(p(-702.5, 80.0)),
                                   m.Wait(max(0.0, t_rude - t0 - lady2_in)),
                                   planned(lady2, p(-702.5, 80.0), EAST,
                                           lambda: lady2.walk_to(p(-697.6, 81.2)))),
                      m.Succession(m.Wait(2.0),
                                   square.walk_to(p(-699.0, 80.0), end_heading=WEST),
                                   m.Wait(max(0.0, t_rude - t0 - 2.0 - back)),
                                   planned(square, p(-699.0, 80.0), WEST,
                                           lambda: square.walk_to(p(-699.0, 81.1),
                                                                  speed=fg.HURRY, turn=False)),
                                   m.Wait(0.3),
                                   planned(square, p(-699.0, 81.1), WEST,
                                           lambda: square.walk_to(p(-699.0, 78.9),
                                                                  speed=fg.HURRY, turn=False)))),
                  # the N–S needle wavers about the compass's middle (at the script's 0.05 rad
                  # the letters moved 1.6 px at 960 × 540: no one could see it)
                  m.AnimationGroup(*(m.Wiggle(comp[i], scale_value=1.0, rotation_angle=0.14,
                                              n_wiggles=4, rotate_about_point=pc, run_time=1.5)
                                     for i in (1, 2))),
                  cues=("by no means", "your North from your South."),
                  breathe=False)         # a tween of the compass: no frame tween under it

    # ── shot 5: windows there are none (¶ 4: s02.012) ───────────────────────────────────
    def no_windows(self) -> None:
        comp = self.comp
        self.clear_shot(comp)
        # from the street west of the house, the whole house in view (the script's center
        # (−713, 96) put the house's middle on the frame's right edge, half of it and half of
        # the light running round its wall out of the picture); the zoom to (−702, 96) still
        # passes through the West wall (x −705.3)
        self.shot(p(-708, 96), st.HOUSE)
        house = world.House(p(-702, 96))
        householder = fg.make("pentagon", heading=EAST).move_to(p(-703.0, 95.4))
        self.add(house, householder)
        clock_, cap, group = counter_with(0, p(-5.3, -2.6), "hours")
        self.add_to_screen(group, live=True)
        lit = Lit(group)
        lit.set(0.0)
        self.line("s02.012",
                  m.AnimationGroup(m.ShowPassingFlash(outline_round(house), time_width=0.25,
                                                      run_time=2.0),
                                   self.comp_lit.to(0.0, run_time=0.8)),
                  self.zoom(st.ROOM, center=p(-702, 96), run_time=4.0),
                  m.Succession(lit.to(1.0, run_time=0.5),
                               clock_.count_to(48, run_time=3.5, rate_func=m.linear, words=cap)),
                  fade_now(group, run_time=0.6),
                  cues=("Windows there are none", "alike in our homes and out of them,",
                        "by day and by night,", "whence we know not."),
                  breathe=False)

    # ── shot 6: the forbidden question (¶ 4: s02.013, s02.014) ──────────────────────────
    def forbidden_question(self) -> None:
        comp = self.comp
        self.clear_shot(comp)
        self.shot(p(-704, -233), st.STREET)
        asylum = world.building("asylum", p(-700, -220), R=14)
        slots = [p(x, y) for y in (-226.6, -228.6, -230.6)
                 for x in (-706.5, -705.0, -703.5, -696.5, -695.0, -693.5)]
        first = [0, 2, 4, 6, 11, 13]              # six already pondering
        kinds = ["square", "pentagon", "tradesman", "hexagon", "pentagon", "square",
                 "tradesman", "polygon:7", "pentagon", "hexagon", "square", "tradesman",
                 "pentagon", "polygon:8", "tradesman", "square", "pentagon", "hexagon"]
        rng = np.random.default_rng(13)
        inmates = [fg.make(kinds[i], heading=float(rng.uniform(-PI, PI)), lite=True).move_to(q)
                   for i, q in enumerate(slots)]
        self.add(asylum, *(inmates[i] for i in first))
        more = [inmates[i] for i in (1, 3, 5, 7, 8, 10, 15, 17)]
        learned = [fg.make(kind, heading=NORTH).move_to(q) for kind, q in
                   (("hexagon", p(-700, -234.4)), ("polygon:8", p(-700, -235.7)),
                    ("polygon:10", p(-700, -237.0)))]
        question = cards.quotation("What is the origin of light")
        x_q = min(-711.0, -704.6 - question.width / 2)
        question.move_to(p(x_q, -237.9))
        # each turns to the question first: their walks in are planned from that heading
        facing = [float(np.arctan2(*(question.get_center() - f.centroid())[1::-1]))
                  for f in learned]
        self.line("s02.013",
                  m.LaggedStart(*(f.appear() for f in learned), lag_ratio=0.3),
                  m.AnimationGroup(m.FadeIn(question),
                                   m.LaggedStart(*(f.face(question) for f in learned),
                                                 lag_ratio=0.2)),
                  m.AnimationGroup(*(planned(f, f.centroid(), facing[i],
                                             lambda f=f: f.walk_to(f.centroid() + 5.5 * m.UP))
                                     for i, f in enumerate(learned))),
                  m.LaggedStart(*(f.appear() for f in more), lag_ratio=0.1),
                  cues=("with our learned men,", "What is the origin of light;",
                        "repeatedly attempted,", "crowd our lunatic asylums"))

        box_c = p(-711.0, -239.6)
        box = st.polyline([box_c + p(-0.6, 0.4), box_c + p(-0.6, -0.4), box_c + p(0.6, -0.4),
                           box_c + p(0.6, 0.4)], px=1.5, color=st.STONE)
        box.set_z_index(st.Z.INANIMATE)
        inquirers = [fg.make("pentagon", heading=EAST).move_to(p(-713.2, -239.6)),
                     fg.make("polygon:7", heading=WEST).move_to(p(-708.8, -239.6))]
        coins = [m.Circle(radius=0.12).set_fill(st.EDGE, opacity=1.0).set_stroke(width=0)
                 .move_to(box_c + p(dx, -0.16)).set_z_index(st.Z.OVER) for dx in (-0.25, 0.25)]
        y_rule = float(question.get_center()[1])
        rule = dg.segment(p(question.get_left()[0] - 0.25, y_rule),
                          p(question.get_right()[0] + 0.25, y_rule))
        self.line("s02.014",
                  m.FadeIn(box),
                  m.LaggedStart(*(m.Succession(q.appear(run_time=0.6),
                                               m.FadeIn(coins[i], shift=0.6 * m.DOWN,
                                                        run_time=0.6))
                                  for i, q in enumerate(inquirers)), lag_ratio=0.5),
                  m.Create(rule),
                  m.AnimationGroup(question.animate.set_opacity(0.3),
                                   *(f.turn_by(PI) for f in inquirers)),
                  cues=("Hence,", "a heavy tax,", "the Legislature,", "absolutely prohibited them."))

    # ── shot 7: the sole possessor (¶ 4: s02.015 to s02.017) ────────────────────────────
    def mocked(self) -> None:
        comp = self.comp
        self.clear_shot(comp)
        self.shot(p(-549, 160), st.STREET)
        self.add(world.TOWN.build((-570, 146, -527, 174), detail="plan"))
        square = fg.character("square", heading=NORTH).move_to(p(-549, 160))
        self.add(square)
        spec = ((100, 2.8, "tradesman"), (148, 3.6, "woman"), (192, 2.7, "pentagon"),
                (237, 3.5, "square"), (283, 2.9, "woman"), (325, 3.7, "hexagon"),
                (12, 2.6, "workman"), (57, 3.4, "tradesman"))
        countrymen = []
        for a, r, kind in spec:
            q = p(-549, 160) + r * u(a * DEG)
            countrymen.append(fg.make(kind, heading=a * DEG + PI, lite=True).move_to(q))

        def arrive(c: fg.Figure) -> m.Animation:
            if isinstance(c, fg.Woman):   # a Woman in public sways (ruling 1)
                return m.AnimationGroup(c.swaying("tick"), c.appear())
            return c.appear()

        self.line("s02.015",
                  m.AnimationGroup(square.luster_to(1.15),
                                   m.LaggedStart(*(arrive(c) for c in countrymen),
                                                 lag_ratio=0.12)),
                  m.Succession(square.turn_by(40 * DEG), square.turn_by(-80 * DEG),
                               square.turn_by(40 * DEG)),
                  m.LaggedStart(*(c.speak() for c in countrymen[:5]), lag_ratio=0.08),
                  cues=("I alone in Flatland—know", "a single one of my countrymen;",
                        "and I am mocked at—"))
        self.line("s02.016",
                  square.eye_to(1.3),
                  self.ground.tint(st.EDGE, 0.5, run_time=2.0),
                  m.AnimationGroup(*(c.speak() for c in countrymen[3:]),
                                   self.ground.untint(run_time=1.8)),
                  cues=("the sole possessor", "Light from the world", "the maddest of the mad!"),
                  breathe=False)         # the ground's tint is a screen-layer tween
        self.sting("st_higher", at=self.word_time("Three"))
        self.line("s02.017",
                  m.LaggedStart(*(m.Succession(c.turn_by(PI), c.vanish()) for c in countrymen),
                                lag_ratio=0.06),
                  m.AnimationGroup(square.look_to(luster=1.0, eye=1.0), square.turn_to(EAST)),
                  cues=("But a truce", "let me return to our houses."))

    # ── shot 8: the p. 15 figure (¶ 5: s02.018, s02.019a, s02.019b) ─────────────────────
    def plate_15(self) -> None:
        comp = self.comp
        self.clear_shot(comp)
        self.shot(p(0, 0), st.ROOM)
        plate = Plate15()
        self.plate = plate
        total = sum(plate.lengths)
        draw = m.Succession(*(m.Create(x, run_time=2.5 * L / total, rate_func=m.linear)
                              for x, L in zip(plate.pieces, plate.lengths)))
        self.bed("bed_home", depth=12)             # the crossfade from bed_plane, ducked as it
        self.line("s02.018",
                  self.comp_lit.to(1.0, run_time=0.8),     # North up, as on the page
                  draw,
                  m.FadeIn(plate.letters, lag_ratio=0.2),
                  cues=("The most common form", "five-sided or pentagonal,",
                        "the annexed figure."))
        roof_flash = st.polyline([plate.R, plate.O, plate.F], px=3.0, color=st.EDGE)
        roof_flash.set_z_index(st.Z.OVER)
        self.line("s02.019a",
                  m.AnimationGroup(m.Create(plate.roof_RO), m.Create(plate.roof_OF)),
                  m.ShowPassingFlash(roof_flash, time_width=0.3, run_time=1.2),
                  cues=("RO, OF,", "have no doors;"))
        floor_flash = st.polyline([plate.A, plate.B], px=3.0, color=st.EDGE)
        floor_flash.set_z_index(st.Z.OVER)
        self.line("s02.019b",
                  m.AnimationGroup(m.FadeOut(plate.women_gap, run_time=0.6),
                                   m.FadeIn(plate.women_jambs), m.Create(plate.women_dots),
                                   m.Write(plate.women_label), m.Create(plate.women_under)),
                  m.AnimationGroup(m.FadeOut(plate.men_gap, run_time=0.6),
                                   m.FadeIn(plate.men_jambs), m.Create(plate.men_dots),
                                   m.Write(plate.men_label), m.Create(plate.men_under)),
                  m.ShowPassingFlash(floor_flash, time_width=0.3, run_time=1.2),
                  cues=("on the East is a small door for the Women;",
                        "on the West a much larger one for the Men;",
                        "the South side or floor is usually doorless."))

    # ── shot 9: why not squares and triangles (¶ 6: s02.020 to s02.022) ─────────────────
    def no_squares(self) -> None:
        plate = self.plate
        # one group for the figure's lines (between plays: nothing changes on screen)
        geom = m.VGroup(*plate.geometry())
        self.remove(*plate.geometry())
        self.add(geom)
        k, to = 0.65, p(-4.6, 0.6)
        new = [to + k * v for v in plate.corners]           # O, F, B, A, R
        targets = dg.letters(new, ["O", "F", "B", "A", "R"])
        sq_house = world.House(p(0.0, 0.5), sides=4, side=2.2, dashed=True)
        tri_house = world.House(p(4.4, 0.4), sides=3, side=2.6, dashed=True)
        self.line("s02.020",
                  m.AnimationGroup(
                      geom.animate(run_time=1.6).scale(k, about_point=m.ORIGIN).shift(to),
                      *(plate.letters[i].animate(run_time=1.6).move_to(targets[i].get_center())
                        for i in range(5)),
                      m.FadeOut(plate.women_label, plate.women_under, plate.men_label,
                                plate.men_under, run_time=0.8)),
                  m.AnimationGroup(m.Create(sq_house, run_time=1.6),
                                   m.Create(tri_house, run_time=1.6)),
                  cues=("Square and triangular houses", "not allowed,"))

        NW, SW, SE, NE = sq_house.vertices()
        TN, TSW, TSE = tri_house.vertices()
        O2, F2, B2, A2, R2 = new
        mark_sq = dg.angle_mark(NE, NW, SE, radius=0.4, label="90°")
        mark_tri = dg.angle_mark(TN, TSW, TSE, radius=0.4, label="60°")
        mark_O = dg.angle_mark(O2, R2, F2, radius=0.4, label="108°")
        self.line("s02.021a",
                  m.FadeIn(mark_sq), m.FadeIn(mark_tri), m.FadeIn(mark_O),
                  cues=("The angles of a Square", "equilateral Triangle)", "those of a Pentagon,"))

        solid = world.House(p(0.0, 0.5), sides=4, side=2.2)
        man = fg.make("pentagon", heading=NORTH).move_to(p(-1.6, -1.6))
        lady = fg.Woman(heading=EAST).move_to(p(1.5, -1.7))
        self.line("s02.021b",
                  m.AnimationGroup(m.FadeOut(sq_house, run_time=0.9),
                                   m.FadeIn(solid, run_time=0.9)),
                  m.AnimationGroup(man.appear(), lady.appear()),
                  cues=("the lines of inanimate objects", "Men and Women,"))

        corner = NE.copy()                                  # (1.1, 1.6)
        # 1.0 u up the line of his glide from the corner (the script's p(2.3, 2.8) is 1.2 u:
        # the contact came 0.4 s after "them:" and the recoil held the line 0.6 s)
        traveler = fg.make("square", heading=-3 * PI / 4).move_to(p(2.15, 2.65))
        sharp = [NW, SW, SE, NE, TN, TSW, TSE]
        stop = corner - 0.5 * u(-3 * PI / 4)                # his front corner on the house's
        self.line("s02.021c",
                  m.LaggedStart(*(flash(v, radius=0.22, length=0.12) for v in sharp),
                                lag_ratio=0.15),
                  traveler.appear(),
                  m.Succession(traveler.walk_to(stop, speed=fg.STROLL),
                               m.AnimationGroup(
                                   dg.rings(corner, count=1, r0=0.02, r1=0.15, run_time=0.4),
                                   traveler.animate(run_time=0.3, rate_func=m.rush_from)
                                   .shift(0.45 * unit(p(1, 1))),
                                   sfx.tap(pitch=0.8))),
                  cues=("the points of a square or triangular house", "absent-minded traveler",
                        "suddenly running against them:"))

        forts = [triangle(p(2.5, -3.146), 1.4), triangle(p(4.2, -3.261), 1.0),
                 triangle(p(5.8, -3.204), 1.2)]
        state = triangle(p(5.95, 0.0), 1.8)
        walker = fg.make("tradesman", heading=EAST).move_to(p(3.4, -1.75))
        self.line("s02.022",
                  m.FadeOut(tri_house, mark_tri),
                  m.LaggedStart(*(m.Create(b) for b in forts), lag_ratio=0.35),
                  m.AnimationGroup(m.Create(state), walker.appear()),
                  walker.walk([p(5.0, -1.95), p(6.25, -1.4)]),   # ending clear of the edge
                  cues=("triangular houses were universally forbidden by Law,",
                        "fortifications, powder-magazines, barracks,", "other state buildings,",
                        "which it is not desirable"))

    # ── shot 10: the pentagon prevails (¶ 7: s02.023 to s02.025) ────────────────────────
    def pentagon_prevails(self) -> None:
        self.clear_shot()                              # the compass's stretch is over
        self.shot(p(-650, 300), st.TOWN)
        district = world.TOWN.build((-730, 255, -570, 345), detail="full")
        houses = [h for h in district.submobjects if isinstance(h, world.House)]
        # nine square houses scattered among them, one on each of nine lots; one of them on the
        # row just south of the cross street y = 320, where its 108° can be read above it
        # chosen by hand, scattered and at least 30 u apart, on lots well inside the frame (the
        # house, its coin 3.5 u to the north-east, and the breath's 3.6 u at TOWN width), so
        # every square house and its coin is seen (seeded picks over the whole district put
        # three on the frame's edges and two coins outside it)
        lots = ((-648, 312), (-702, 336), (-612, 328), (-720, 288), (-666, 272), (-594, 296),
                (-702, 264), (-630, 280), (-594, 264))
        chosen = [next(h for h in houses if np.allclose(h.center[:2], q)) for q in lots]
        for h in chosen:
            district.remove(h)
        squares = [world.House(h.center, sides=4, side=4.0) for h in chosen]
        marked = squares[0]
        # the city round the district and the country west of its edge, for the pull-back
        plan = [world.TOWN.build(r, detail="plan") for r in
                ((-1000, 145, -724, 415), (-572, 145, -520, 415), (-723, 145, -573, 252),
                 (-723, 348, -573, 415))]
        farm_at = scatter(24, (-990, 152, -812, 408), gap=24.0, seed=25)
        rng = np.random.default_rng(26)
        square_idx = set(int(i) for i in rng.choice(len(farm_at), 7, replace=False))
        farms = [world.House(q, sides=4, side=4.0) if i in square_idx else world.House(q)
                 for i, q in enumerate(farm_at)]
        square_farms = sorted((f for i, f in enumerate(farms) if i in square_idx),
                              key=lambda f: -float(f.center[0]))
        self.add(*plan, *farms, district, *squares)
        coins = [m.Circle(radius=0.7).set_fill(st.EDGE, opacity=1.0).set_stroke(width=0)
                 .move_to(h.center + p(2.8, 2.8)).set_z_index(st.Z.OVER) for h in squares]
        self.line("s02.023",
                  m.LaggedStart(*(h.animate(rate_func=m.there_and_back, run_time=1.4)
                                  .set_stroke(st.EDGE, width=st.shot().sw(3.5))
                                  for h in squares), lag_ratio=0.1),
                  m.LaggedStart(*(m.FadeIn(c, shift=0.8 * m.DOWN) for c in coins),
                                lag_ratio=0.06),
                  cues=("square houses were still everywhere permitted,", "a special tax."))

        # the population, on the cross street y = 320 at the right (no house under its text)
        pop, cap, group = counter_with(6200, p(4.6, 1.82), "population")
        self.add_to_screen(group, live=True)
        lit = Lit(group)
        lit.set(0.0)
        pentagons = [world.House(h.center, R=3.5) for h in squares]
        apex = marked.center + p(0, 3.5)
        sq_w, sq_e = marked.center + 3.5 * u(PI / 2 + 2 * PI / 5), marked.center + 3.5 * u(PI / 2 - 2 * PI / 5)
        arc = dg.angle_mark(apex, sq_w, sq_e, radius=1.6)
        reading = dg.readout("108°", apex + p(0, 4.6))
        mark = m.VGroup(arc, reading)
        self.line("s02.024",
                  m.FadeOut(*coins),
                  m.Succession(lit.to(1.0, run_time=0.5),
                               m.ChangeDecimalToValue(pop, 10400, run_time=2.5)),
                  m.AnimationGroup(
                      m.LaggedStart(*(m.ReplacementTransform(h, g, run_time=1.2)
                                      for h, g in zip(squares, pentagons)), lag_ratio=0.12),
                      m.Succession(m.Wait(1.4), m.FadeIn(mark, run_time=0.8))),
                  cues=("about three centuries afterwards,", "a population above ten thousand,",
                        "the angle of a Pentagon"))

        lid = "s02.025"
        # stroked for the width the zoom ends at, where they come in: built for TOWN, the new
        # pentagons drew a third as wide as the farms round them until the play ended
        wide = st.Shot(480.0)
        pent_farms = [world.House(f.center, R=3.5).restroke(wide) for f in square_farms]
        self.line(lid,
                  m.AnimationGroup(fade_now(group, run_time=0.8), m.FadeOut(mark, run_time=0.8)),
                  self.zoom(wide.width, center=p(-760, 280), run_time=3.6),
                  m.LaggedStart(*(m.ReplacementTransform(f, g, run_time=1.0)
                                  for f, g in zip(square_farms, pent_farms)), lag_ratio=0.1),
                  cues=("The good sense of the community", "now, even in the country,",
                        "superseded every other."),
                  breathe=False)

    # ── shot 11: the antiquarian (¶ 7: s02.026) ─────────────────────────────────────────
    def antiquarian(self) -> None:
        self.clear_shot()
        self.shot(p(-2200, -1500), st.STREET)
        remote = world.TOWN.building("remote")
        remote[3].set_stroke(opacity=0.3)          # the faint field lines
        # its square house as world.House(sides=4) draws it, the house of shots 9 and 10:
        # the remote district's own ([0] roof, [1] walls, [2] jambs) has its Women's door a
        # third of the way up the East wall from SE, not down from NE (bible § 3.1)
        remote.remove(*remote.submobjects[:3])
        square_house = world.House(p(-2200, -1500), sides=4, side=4.0)
        square_house.set_z_index(st.Z.INANIMATE)
        # two long fields near the house, in view at the zoom's width (the district's own
        # fields lie beyond it), `STONE` at 0.3 with their furrows
        fields = []
        for x0, y0, w, h in ((-2209.0, -1506.0, 18.0, 1.6), (-2207.6, -1496.7, 6.6, 1.8)):
            c = p(x0, y0)
            fields.append([c, c + p(w, 0), c + p(w, h), c + p(0, h), c])
            n = max(2, int(w / 1.5))
            for k in range(1, n):
                fields.append([c + p(k * w / n, 0.3), c + p(k * w / n, h - 0.3)])
        near_fields = world.Lines(fields, role="partition", opacity=0.3)
        near_fields.set_z_index(st.Z.INANIMATE)
        # 3.2 u east of where he stops (the script's 3.7 u walk held the line 0.6 s)
        finder = fg.make("hexagon", heading=WEST).move_to(p(-2194.0, -1497.6))
        self.add(remote, square_house, near_fields, finder)
        corner = p(-2198.0, -1498.0)               # the square house's north-east corner
        self.line("s02.026",
                  self.zoom(20.0, center=p(-2200, -1500), run_time=3.5),
                  m.Succession(finder.walk_to(p(-2197.2, -1497.6)), finder.eye_to(1.3)),
                  flash(corner, radius=0.25, length=0.14, shot=st.Shot(20.0)),
                  cues=("very remote and backward agricultural district", "an antiquarian",
                        "discover a square house."),
                  breathe=False, pause=0.0)
        self.beat(3.0)                             # the line's 3.0 s pause, breathing
