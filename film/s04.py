"""§ 4, Concerning the Women (script/s04.md), two parts, both `FlatScene`s.

S04A (s04.000 to s04.037): the section card; the wedge and the needle; the Square who cannot
find a Woman; the needle on the table and a Woman's three aspects in the strip; collisions, each
worse than the last, cut before contact; the States, harsher toward the South; the Female Code
(the Eastern door and its footnote, the Peace-cry, Law 3 over an empty frame); more laws and the
wisest Circles' chart; a confined Woman, a southern village emptied against a counter, the chart
settling on three laws; the schematic crack; Fashion: the swaying Market Place and three sway
studies, each husband safe behind his wife.

S04B (s04.038 to s04.067b): a mother and her daughter, and the register of brains whose row for
Women is empty; a household that vanishes while a half-hour glass runs; rooms too narrow to turn
in; the lower Military Classes (a drill, a column, a cottage with an unbuilt apartment, a split
frame, dots that wink out, a chart of "redundant population"); a Circular household whose front
points follow the Master; two households side by side; three confined Women; an Isosceles who
rises by generations beside a Woman who never changes; the town, every Eastern door glinting.

Draft:  python tools/draft.py S04A
Mix:    python tools/check_mix.py S04A
"""

from __future__ import annotations

from collections import deque

import numpy as np
import manimgx as m

from flatland import cards, chroma
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_CLEAR, FOG_STANDARD, FOG_STREET, Eye, SightCone, Thing
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180


# ── local helpers (scene code by docs/library.md § 19; script/s04.md LR4 and LR6) ─────────


def flash(at: np.ndarray, *, color=st.EDGE, radius: float = 0.35, length: float | None = None,
          lines: int = 12, px: float = 2.0, shot: st.Shot | None = None,
          run_time: float = 1.0) -> m.Animation:
    """`m.Flash` with its rays at `px` pixels for the shot it is seen in (ManimGX's default
    width is in scene units, four times too heavy at CLOSE)."""
    s = shot or st.shot()
    return m.Flash(at, color=color, flash_radius=radius,
                   line_length=0.4 * radius if length is None else length, num_lines=lines,
                   line_stroke_width=s.sw(px), run_time=run_time)


def readout_at(text: str, *, right: float | None = None, center: np.ndarray | None = None,
               y: float = 0.0, shot: st.Shot | None = None) -> m.Mobject:
    """A readout (bible § 7.2: roman 42, `EDGE`) with its right edge at x = `right` on the
    height `y`, or centered at `center`."""
    ro = dg.readout(text, p(0, 0), shot=shot)
    if center is not None:
        ro.move_to(center)
    else:
        ro.shift(np.array([right - ro.get_right()[0], y - ro.get_center()[1], 0.0]))
    return ro


def rect_path(x0: float, y0: float, x1: float, y1: float, *, px: float = 1.5,
              color=st.STONE) -> m.VMobject:
    """A closed rectangle as one styled inanimate path."""
    path = st.polyline([p(x0, y0), p(x1, y0), p(x1, y1), p(x0, y1), p(x0, y0)], px=px,
                       color=color)
    path.set_z_index(st.Z.INANIMATE)
    return path


def dashed_room(mouth: np.ndarray, heading: float, *, length: float = 1.3,
                depth: float = 0.45) -> m.VGroup:
    """A Women's apartment drawn as an imagined, unbuilt plan (bible § 1.4): its two walls and
    its closed end as `STONE` dashed lines (s04.049b's "prescribed construction")."""
    u = np.array([np.cos(heading), np.sin(heading), 0.0])
    n = np.array([-u[1], u[0], 0.0])
    a, b = mouth + 0.5 * depth * n, mouth - 0.5 * depth * n
    a2, b2 = a + length * u, b + length * u
    return m.VGroup(st.dashed(a, a2), st.dashed(b, b2), st.dashed(a2, b2))


def crack(woman: fg.Woman, *, start: float = 0.0, end: float = 0.7, run_time: float = 1.2,
          at: np.ndarray | None = None) -> m.Animation:
    """`figures.crack` (script/s04.md LR4, scene code): a hairline break in `GROUND` running
    along a standing Woman's line from fraction `start` (0 her back end) to `end`, a small
    `EDGE` spark at its moving tip; no fragments, nothing removed. Made for where she stands
    when it is written, or for her centroid at `at` (a line's animations are all made before
    it is spoken, while she may still stand elsewhere)."""
    s = st.shot()
    b, f = woman.back(), woman.front()
    if at is not None:
        c = np.asarray(at, float)
        b, f = b - woman.centroid() + c, f - woman.centroid() + c
    a, z = b + start * (f - b), b + end * (f - b)
    u = (z - a) / max(float(np.linalg.norm(z - a)), 1e-9)
    side = np.array([-u[1], u[0], 0.0]) * s.u(0.6)
    steps = 14
    path = [a + (z - a) * k / steps + (side * (1 if k % 2 else -1) if 0 < k < steps else 0)
            for k in range(steps + 1)]

    def upto(alpha: float) -> list[np.ndarray]:
        x = max(alpha, 1e-4) * steps
        k = int(min(np.floor(x), steps - 1))
        return [*path[:k + 1], path[k] + (path[k + 1] - path[k]) * (x - k)]

    gap = m.VMobject()
    gap.set_points_as_corners(upto(0.0))
    gap.set_stroke(st.GROUND, width=s.sw(1.2), opacity=0.0)
    gap.set_z_index(st.Z.FIGURE + 1)
    tip = m.Dot(a, radius=s.u(3.0)).set_fill(st.EDGE, opacity=0.0).set_stroke(width=0)
    tip.set_z_index(st.Z.FIGURE + 2)
    group = m.VGroup(gap, tip)

    def step(g: m.VGroup, alpha: float) -> None:
        pts = upto(alpha)
        q = pts[-1]
        g[0].set_points_as_corners(pts)
        g[0].set_stroke(opacity=1.0 if alpha > 0 else 0.0)
        g[1].move_to(q)
        g[1].set_fill(opacity=0.0 if alpha <= 0 else (1.0 if alpha < 0.85 else (1 - alpha) / 0.15))

    return m.UpdateFromAlphaFunc(group, step, run_time=run_time, rate_func=m.linear)


class SwayTrace(m.VGroup):
    """`diagram.sway_trace` (script/s04.md LR6, scene code): a live trace of a Woman's back-sway
    over the last `seconds`, scrolling left; `STONE` 1.5 px, the newest point a small `EDGE`
    dot; one path, re-pointed each frame by its own updater. It shows and brightens through
    its own state (`show`, `indicate`), never through a tween of its points, so it never stops
    running."""

    def __init__(self, woman: fg.Woman, *, at: np.ndarray, width: float = 3.6,
                 height: float = 0.5, seconds: float = 6.0, full: float = 12 * DEG) -> None:
        super().__init__()
        self.woman, self.center_at = woman, np.asarray(at, float)
        self.w, self.h, self.seconds, self.full = float(width), float(height), float(seconds), full
        self.shown, self.glow = 0.0, 0.0
        self.t = 0.0
        self.samples: deque[tuple[float, float]] = deque()
        steps = int(self.seconds * 30)
        for k in range(steps + 1):
            self.samples.append((-self.seconds + k * self.seconds / steps, 0.0))
        s = st.shot()
        self.px = s.sw(1.5)
        self.trace = m.VMobject().set_stroke(st.STONE, width=self.px, opacity=0.0)
        self.dot = m.Dot(radius=s.u(5.0)).set_fill(st.EDGE, opacity=0.0).set_stroke(width=0)
        self.add(self.trace, self.dot)
        self.set_z_index(st.Z.OVER)
        self._draw()

        def tick(mob: SwayTrace, dt: float) -> None:
            mob.t += float(dt)
            mob.samples.append((mob.t, mob.woman._sway_offset()))
            while mob.samples and mob.samples[0][0] < mob.t - mob.seconds:
                mob.samples.popleft()
            mob._draw()

        self.add_updater(tick)

    def _draw(self) -> None:
        x0 = self.center_at[0] - self.w / 2
        t0 = self.t - self.seconds
        pts = [p(x0 + (t - t0) / self.seconds * self.w,
                 self.center_at[1] + float(np.clip(a / self.full, -1, 1)) * self.h / 2)
               for t, a in self.samples]
        if len(pts) < 2:
            pts = [pts[0], pts[0] + p(1e-4, 0)]
        self.trace.set_points_as_corners(pts)
        color = m.interpolate_color(m.ManimColor(st.STONE), m.ManimColor(st.EDGE), self.glow)
        self.trace.set_stroke(color, width=self.px * (1 + 0.8 * self.glow),
                              opacity=self.shown * (0.9 + 0.1 * self.glow))
        self.dot.move_to(pts[-1])
        self.dot.set_fill(opacity=self.shown)

    def show(self, run_time: float = 0.8) -> m.Animation:
        """Fade the trace in (a procedure on its state)."""

        def step(_: m.Mobject, a: float) -> None:
            self.shown = float(a)

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time, remover=True)

    def indicate(self, run_time: float = 1.0) -> m.Animation:
        """Brighten toward `EDGE` and back (the script's `m.Indicate` on the trace)."""

        def step(_: m.Mobject, a: float) -> None:
            self.glow = float(np.sin(np.pi * a))

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time, remover=True)


def ruler(a: np.ndarray, b: np.ndarray, *, end_label: str | None = None,
          shot: st.Shot | None = None) -> m.VGroup:
    """`dg.ruler` (which, since the integration pass, sets its figures and unit off from the
    bar by their extent along the ruler's normal, so an upright ruler reads), with
    `end_label`: a figure at the far end (a span shorter than the figures' spacing shows only
    "0")."""
    s = shot or st.shot()
    r = dg.ruler(a, b, shot=s)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / float(np.linalg.norm(b - a))
    n = np.array([-d[1], d[0], 0.0])

    def extent(t: m.Mobject) -> float:
        return abs(n[0]) * float(t.width) / 2 + abs(n[1]) * float(t.height) / 2

    if end_label is not None:
        t = st.text(end_label, 32, color=st.STONE, shot=s)
        t.move_to(b + n * (s.u(8) + s.u(8) + extent(t)))
        r[1].add(t)
    return r


def scatter(rng: np.random.Generator, n: int, rect: tuple[float, float, float, float], *,
            gap: float, avoid: list[tuple[float, float, float, float]] = (),
            tries: int = 4000) -> list[np.ndarray]:
    """`n` seeded points in `rect`, at least `gap` apart and outside the `avoid` rectangles."""
    x0, y0, x1, y1 = rect
    out: list[np.ndarray] = []
    for _ in range(tries):
        if len(out) >= n:
            break
        q = p(rng.uniform(x0, x1), rng.uniform(y0, y1))
        if any(a <= q[0] <= c and b <= q[1] <= d for a, b, c, d in avoid):
            continue
        if any(np.linalg.norm(q - o) < gap for o in out):
            continue
        out.append(q)
    return out


def dots(points: list[np.ndarray], *, opacity: float = 0.7, seed: int = 0) -> chroma.Populace:
    """A distant crowd as point clouds (bible § 13.2, rule 5): `EDGE` dots 2.5 px across."""
    return chroma.Populace.from_points(np.array(points), None, px=2.5, opacity=opacity, seed=seed)


def south_field(area: tuple[float, float, float, float], *, spacing: float, gain: float,
                avoid: list[tuple[float, float, float, float]] = ()) -> world.Sketch:
    """`world.south_field` (the same arrows, rows, and look) without the arrows that would
    cross one of the `avoid` rectangles: on ¶ 5's map the field must not run through the
    stacks of law bars, which it would hide."""
    x0, y0, x1, y1 = (float(a) for a in area)
    s = float(spacing)
    shaft0, head = 0.45 * s, 0.12 * s
    rows = world.Sketch()
    for j, y in enumerate(np.arange(y1 - s / 2, y0, -s)):
        off = s / 2 if j % 2 else 0.0
        shaft = shaft0 * (1.0 + (float(gain) - 1.0) * (y1 - y) / max(y1 - y0, 1e-9))
        arrows = []
        for x in np.arange(x0 + s / 2 + off, x1, s):
            top, low = y + shaft / 2, y - shaft / 2 - head
            if any(a <= x <= c and low <= d and b <= top for a, b, c, d in avoid):
                continue
            tip = p(x, y - shaft / 2)
            arrows.append([p(x, y + shaft / 2), tip])
            arrows.append([tip + head * np.array([-np.sin(0.5), np.cos(0.5), 0]), tip,
                           tip + head * np.array([np.sin(0.5), np.cos(0.5), 0])])
        if arrows:
            rows.add(world.Lines(arrows, role="partition", opacity=0.35))
    rows._unseen = True
    rows.set_z_index(st.Z.UNDER)
    return rows


# ── S04A ─────────────────────────────────────────────────────────────────────────────────


class S04A(FlatScene):
    """¶ 1 to ¶ 12 (s04.000 to s04.037)."""

    section = "s04"
    start_width = st.ROOM
    start_center = (0.0, 0.0)

    def construct(self) -> None:
        self.part_open()                                   # the § 4 card over card_flat
        self.beat(0.5)                                     # 0.5 s of bare ground (bible § 9)
        self.bed("bed_women", carry=True)                  # sound.md § 3.3, carried to S04B
        self.wedge_and_needle()
        self.cannot_find_her()
        self.needle_on_the_table()
        self.collisions()
        self.the_states()
        self.eastern_door()
        self.peace_cry()
        self.law_three()
        self.more_laws()
        self.exasperation()
        self.the_crack()
        self.fashion()
        self.part_close()

    # ¶ 1 (s04.001 to s04.003): the wedge and the needle
    def wedge_and_needle(self) -> None:
        soldier = fg.make("soldier", heading=EAST).move_to(p(-8.6, 0.9))
        woman = fg.Woman(heading=NORTH).move_to(p(2.6, 0.9))
        self.soldier, self.woman = soldier, woman
        self.add(soldier)
        angle = readout_at(dg.degrees(2.6), center=p(-2.6, 0.25))
        self.angle = angle
        self.line("s04.001",
                  m.Succession(soldier.walk_to(p(-2.6, 0.9), speed=fg.MARCH, turn=False),
                               m.FadeIn(angle, run_time=0.8)),
                  woman.appear(),
                  cues=("Triangles of the Soldier class", "our Women"))
        close = st.Shot(st.CLOSE)
        self.line("s04.002",
                  soldier.luster_to(1.3),
                  self.zoom(st.CLOSE, woman.get_center(), run_time=2.0),
                  m.AnimationGroup(
                      flash(woman.front(), radius=0.10, length=0.06, lines=8, px=1.5, shot=close),
                      flash(woman.back(), radius=0.10, length=0.06, lines=8, px=1.5, shot=close)),
                  cues=("a Soldier is a wedge", "a Woman is a needle", "two extremities"))
        sight = dg.sight_line(soldier.eye_point(), p(2.1, 0.9))
        back_off = 1.8
        sight_back = dg.sight_line(soldier.eye_point() + back_off * m.LEFT, p(2.1, 0.9))
        self.sightline = sight_back
        self.line("s04.003",
                  self.zoom(st.ROOM, p(0, 0.9), run_time=2.0),
                  m.AnimationGroup(woman.turn_to(EAST), soldier.luster_to(1.0), m.Create(sight)),
                  m.AnimationGroup(
                      soldier.walk_to(p(-2.6 - back_off, 0.9), speed=1.0, turn=False),
                      angle.animate(run_time=back_off / 1.0, rate_func=m.smooth).shift(
                          back_off * m.LEFT),
                      m.ReplacementTransform(sight, sight_back, run_time=back_off / 1.0)),
                  cues=("Add to this", "practically invisible", "by no means to be trifled with"))

    # ¶ 2 (s04.004 to s04.006): the Square cannot find her
    def cannot_find_her(self) -> None:
        soldier, woman, sight, angle = self.soldier, self.woman, self.sightline, self.angle
        square = fg.character("square", heading=NORTH).move_to(p(2.6, -5.0))
        self.add(square)
        self.line("s04.004",
                  m.AnimationGroup(soldier.vanish(run_time=0.6), m.FadeOut(sight, run_time=0.6),
                                   m.FadeOut(angle, run_time=0.6)),
                  square.walk_to(p(2.6, -1.5)),
                  woman.turn_to(NORTH),
                  cues=("But here", "younger Readers", "make herself invisible"))
        self.line("s04.005", m.Succession(square.turn_by(0.35), square.turn_by(-0.70),
                                          square.turn_by(0.35)))
        self.line("s04.006",
                  m.Succession(square.walk_to(p(4.1, 0.9), speed=fg.HURRY, end_heading=WEST),
                               square.eye_to(1.2)),
                  cues=("a few words",))

    # ¶ 3 (s04.007 to s04.011): the needle on the table, then a Woman's three aspects
    def needle_on_the_table(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        table = rect_path(-5.0, -1.4, 5.0, 3.0)
        needle = dg.segment(p(-0.9, 1.2), p(0.9, 1.2), px=3, color=st.EDGE)
        eye = dg.eye_glyph(p(0, -1.4), facing=NORTH)
        self.line("s04.007", m.FadeIn(needle), m.Create(table), cues=("needle", "table"))
        strip = self.sight(Eye(p(0, -1.4), NORTH), world=[Thing(needle)], fog=FOG_CLEAR,
                           label="your view, at the level of the table", cone=False)
        self.line("s04.008",
                  m.FadeIn(eye),
                  strip.show(),
                  m.Rotate(needle, np.pi / 2 - np.radians(2), about_point=p(0, 1.2)),
                  cues=("your eye", "side-ways", "end-ways"))
        lady = fg.Woman(heading=EAST).move_to(p(0, 1.2))
        square = fg.character("square", heading=NORTH).move_to(p(0, -1.8))
        wall = dg.segment(p(1.6, 0.7), p(2.6, 1.5), px=2.0)
        wall.set_z_index(st.Z.INANIMATE)
        self.line("s04.009",
                  m.AnimationGroup(m.FadeOut(needle), m.FadeOut(table), m.FadeOut(eye),
                                   lady.appear(), square.appear(), m.FadeIn(wall)),
                  cues=("one of our Women",))
        strip.look_from(square, label="the Square's view").see([lady, wall]).set_fog(FOG_STANDARD)
        sides = m.VGroup(dg.sight_line(square.eye_point(), lady.back()),
                         dg.sight_line(square.eye_point(), lady.front()))
        self.line("s04.010a", m.Create(sides), cues=("straight line",))
        self.line("s04.010b",
                  m.AnimationGroup(lady.turn_to(SOUTH), m.FadeOut(sides)),
                  lady.eye_to(1.4),
                  cues=("the end containing her eye", "highly lustrous point"))
        # the eye comes down after the turn: a look tween begun with the turn would leave her
        # stroke gradient at the old heading, bright at the back (library_issues)
        self.line("s04.011",
                  m.Succession(lady.turn_to(NORTH), lady.eye_to(1.0, run_time=0.4)),
                  m.Indicate(wall, color=st.EDGE, scale_factor=1.0),
                  m.AnimationGroup(self.zoom(st.CLOSE, p(0, 0.75), run_time=2.0), self.unsight()),
                  cues=("the back is presented", "almost as dim as an inanimate object",
                        "hinder extremity"))

    # ¶ 4 (s04.012 to s04.015): collisions, each worse than the last
    def collisions(self) -> None:
        self.clear_shot()
        self.shot(p(-549, 74), st.ROOM)
        self.add(world.TOWN.build((-590, 50, -508, 110), detail="plan"))
        # he starts just below the frame (its bottom edge is y 70), so the street is not
        # empty for half the line, and glides up into it on the first words
        square = fg.character("square", heading=NORTH).move_to(p(-548.0, 69.1))
        self.add(square)
        self.line("s04.012", square.walk_to(p(-548.0, 72.0), speed=fg.STROLL),
                  cues=("dangers",))
        # each passer comes in at the top edge and leaves at the bottom, west of the Square;
        # clearances between outlines: 0.35, 0.20, 0.10 (after his sidestep), 0.04. They wait
        # 0.6 u above the frame (top edge y 78), where the breath cannot show a needle's point
        west = -548.5                                       # the Square's west vertex
        start, end = 79.2, 69.0
        tradesman = fg.make("tradesman", heading=SOUTH).move_to(p(west - 0.35 - 0.433, start))
        workman = fg.make("workman", heading=SOUTH).move_to(p(west - 0.20 - 0.035, start))
        officer = fg.Isosceles(3.3, heading=SOUTH, title="an Officer").move_to(
            p(west + 0.25 - 0.10 - 0.029, start))
        private = fg.make("soldier", heading=SOUTH).move_to(
            p(west + 0.25 - 0.04 - 0.023, start))
        self.add(tradesman, workman, officer, private)

        def passing(fig: fg.Figure, speed: float, text: str | None, t_pass: float) -> m.Animation:
            x = fig.centroid()[0]
            walk = fig.walk_to(p(x, end), speed=speed)
            if text is None:
                return walk
            ro = readout_at(text, right=x - 0.6, y=72.0)
            return m.AnimationGroup(walk, m.Succession(
                m.Wait(t_pass - 0.25), m.FadeIn(ro, run_time=0.4), m.Wait(1.5),
                m.FadeOut(ro, run_time=0.4)))

        self.line("s04.013",
                  passing(tradesman, fg.HURRY, dg.degrees(60), 3.88),
                  passing(workman, fg.HURRY, dg.degrees(4), 3.92),
                  m.AnimationGroup(passing(officer, 2.5, None, 0.0),       # ends with the line
                                   m.Succession(m.Wait(1.8),
                                                square.walk_to(p(-547.75, 72.0), turn=False,
                                                               speed=fg.STROLL))),
                  cues=("respectable Triangle", "Working Man", "Officer of the military class"))
        woman = fg.Woman(heading=NORTH).move_to(p(-547.75, 74.6))
        self.line("s04.014",
                  passing(private, fg.MARCH, dg.degrees(2.6), 5.53),
                  woman.appear(),
                  cues=("Private Soldier", "run against a Woman"))
        self.remove(tradesman, workman, officer, private)   # gone south, out of every view
        strip = self.sight(square, fog=FOG_STREET)
        self.line("s04.015",
                  strip.show(),
                  square.walk_to(p(-547.75, 73.2), speed=0.3),
                  cues=("invisible", "even for the most cautious"),
                  pause=0)
        self.beat(1.2, self.unsight())                      # the cut comes before any contact

    # ¶ 5 (s04.016 to s04.018): the States, harsher toward the South
    def the_states(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        # the compass comes in with the map by an opacity tween (a screen-layer member is never
        # faded in or out): added at full strength, a FadeIn on the first cue showed it, hid
        # it, and faded it in again
        compass = world.compass()
        compass.set_opacity(0.0)
        self.add_to_screen(compass)
        self.compass = compass
        x0, x1 = -6.6, 4.6                                   # the map; the compass to its right
        top, bottom = 2.2, -3.8
        bands = m.VGroup(st.dashed(p(x0, 1.3), p(x1, 1.3)), st.dashed(p(x0, -1.3), p(x1, -1.3)))
        borders = m.VGroup(*[st.dashed(p(x, y0), p(x, y1)) for x, y0, y1 in (
            (-2.1, 1.3, top), (2.6, 1.3, top), (-3.0, -1.3, 1.3), (0.4, -1.3, 1.3),
            (3.4, -1.3, 1.3), (-1.2, bottom, -1.3), (2.0, bottom, -1.3))])
        stacks = [(-4.35, 1.55, "n"), (0.25, 1.55, "n"), (3.6, 1.55, "n"),
                  (-4.8, -1.0, "m"), (-1.3, -1.0, "m"), (1.9, -1.0, "m"), (4.0, -1.0, "m"),
                  (-3.9, -3.4, "s"), (0.4, -3.4, "s"), (3.3, -3.4, "s")]
        grow = {"n": 2, "m": 4, "s": 7}

        def bar(x: float, y: float) -> m.VMobject:
            return dg.segment(p(x - 0.25, y), p(x + 0.25, y), px=3.0)

        first_bars, added_bars, boxes = [], [], []
        for x, y, band in stacks:
            first_bars += [bar(x, y), bar(x, y + 0.12)]
            boxes.append((x - 0.6, y - 0.3, x + 0.6, y + 0.12 * grow[band] + 0.2))
        for x, y, band in stacks:
            added_bars += [bar(x, y + 0.12 * k) for k in range(2, grow[band])]
        rng = np.random.default_rng(1884)
        people = (scatter(rng, 8, (x0 + 0.2, 1.45, x1 - 0.2, top - 0.1), gap=0.6, avoid=boxes)
                  + scatter(rng, 16, (x0 + 0.2, -1.15, x1 - 0.2, 1.15), gap=0.6, avoid=boxes)
                  + scatter(rng, 16, (x0 + 0.2, bottom + 0.15, x1 - 0.2, -1.45), gap=0.6,
                            avoid=boxes))
        dots_ = [m.Dot(q, radius=0.05).set_fill(st.EDGE, opacity=0.85).set_stroke(width=0)
                 for q in people]
        south = [d for d in dots_ if d.get_center()[1] < -1.3]
        people_group = m.VGroup(*dots_)
        stacks_box = [(x - 0.36, y - 0.08, x + 0.36, y + 0.12 * (grow[band] - 1) + 0.08)
                      for x, y, band in stacks]
        field = south_field((x0, bottom, x1, top), spacing=0.9, gain=2.5, avoid=stacks_box)
        jolts = [(d, p(*(rng.uniform(0.06, 0.12) * np.array(
            [np.cos(a), np.sin(a)])))) for d, a in zip(south, rng.uniform(0, 2 * np.pi, len(south)))]
        lines_ = m.VGroup(*bands, *borders)
        self.line("s04.016",
                  m.AnimationGroup(m.LaggedStart(*[m.FadeIn(b) for b in first_bars], lag_ratio=0.1),
                                   m.FadeIn(people_group),
                                   compass.animate(run_time=1.0).set_opacity(1.0)),
                  m.Create(lines_, lag_ratio=0.2),
                  cues=("enactments", "different States"))
        self.line("s04.017",
                  self.pan(p(0, -0.8), run_time=2.5),
                  m.FadeIn(field, lag_ratio=0.02),
                  m.LaggedStart(*[d.animate(rate_func=m.there_and_back, run_time=0.35).shift(j)
                                  for d, j in jolts], lag_ratio=0.15),
                  m.LaggedStart(*[m.FadeIn(b, run_time=0.5) for b in added_bars], lag_ratio=0.08),
                  cues=("Southern and less temperate climates", "force of gravitation is greater",
                        "involuntary motions", "much more stringent"))
        on_map = [lines_, *first_bars, *added_bars, people_group, field]   # as the scene has them
        heading = st.text("The Female Code", 32, smallcaps=True).move_to(p(0, 2.75))
        rule = dg.segment(p(-2.4, 2.45), p(2.4, 2.45))
        self.line("s04.018",
                  m.AnimationGroup(*[x.animate.set_opacity(0.25) for x in on_map], m.FadeIn(heading),
                                   m.Create(rule)),
                  cues=("the Code",))

    # ¶ 6 (s04.019 to s04.020): Law 1, the Eastern door; the footnote
    def eastern_door(self) -> None:
        compass = self.compass
        self.clear_shot(compass)                            # the compass stays in its corner
        self.shot(p(-575, 62.2), st.HOUSE)
        house = world.House(p(-576, 64))
        wife = fg.Woman(heading=WEST).move_to(house.outside("women", distance=2.2))
        husband = fg.make("square", heading=EAST).move_to(house.outside("men", distance=1.0))
        law1 = cards.official("The Female Code", ["Every house shall have one entrance in the "
                                                  "Eastern side, for the use of Females only."],
                              width=10.0).move_to(p(-575, 59.0))
        self.add(house, wife, husband)
        door = house.door("women")
        self.line("s04.019",
                  m.FadeIn(law1),
                  flash(door, radius=0.35),
                  wife.walk([door + 0.3 * m.LEFT, door + p(-1.5, 0.8)], sway="tick"),
                  husband.walk_to(house.door("men") + 0.6 * m.RIGHT, speed=1.3),
                  cues=("Every house", "the Eastern side", "becoming and respectful manner",
                        "Western door"),
                  pause=0)
        self.beat(0.45, compass.animate(run_time=0.4).set_opacity(0))
        self.remove_from_screen(compass)                    # the dagger takes the corner
        w2 = fg.Woman(heading=SOUTH).move_to(p(-567.6, 69.2))
        w3 = fg.Woman(heading=NORTH).move_to(p(-567.6, 55.4))
        self.add(w2, w3)
        quick = 1.12
        self.line("s04.020",
                  m.AnimationGroup(
                      m.FadeOut(law1),
                      w2.walk([p(-567.6, 63.8), door + 0.3 * m.LEFT, door + p(-1.5, -0.6)],
                              speed=quick, sway="tick"),
                      w3.walk([p(-567.6, 63.0), house.outside("women", distance=0.8)],
                              speed=quick, sway="tick")),
                  flash(door, radius=0.35),
                  cues=("separate entrance", "approach in a becoming and respectful manner"))

    # ¶ 7 (s04.021): Law 2, the Peace-cry
    def peace_cry(self) -> None:
        self.clear_shot()
        self.shot(p(-801, 66), st.ROOM)
        self.add(world.TOWN.build((-830, 50, -770, 84), detail="plan"))
        walker = fg.Woman(heading=NORTH).move_to(p(-800.0, 63.4))
        law2 = cards.official("The Female Code", ["No Female shall walk in any public place "
                                                  "without continually keeping up her Peace-cry, "
                                                  "under penalty of death."],
                              first=2, width=4.6).move_to(p(-805.2, 67.0))
        self.add(walker)
        self.bed("peacecry", layer="ambience", pan=0.3)
        self.line("s04.021",
                  m.AnimationGroup(m.FadeIn(law2),
                                   walker.walk_to(p(-800.0, 69.0), speed=0.8, sway="tick")),
                  walker.peace_cry(2.5, rings=True, hum=False),
                  cues=("No Female shall walk", "Peace-cry"),
                  pause=0)
        self.bed_stop("ambience", fade=3, at=self.time + 6.0)
        self.beat(2.0, walker.walk_to(p(-800.0, 70.8), speed=0.9, sway="tick"),
                  walker.peace_cry(2.0, rings=True, hum=False), m.FadeOut(law2))

    # ¶ 8 (s04.022): Law 3, over an empty frame
    def law_three(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        law3 = cards.official("The Female Code", ["Any Female, duly certified to be suffering "
                                                  "from St. Vitus\u2019s Dance, fits, chronic cold "
                                                  "accompanied by violent sneezing, or any disease "
                                                  "necessitating involuntary motions, shall be "
                                                  "instantly destroyed."], first=3, width=9.65)
        law3.move_to(p(0, 0))                               # 9.65: "St. Vitus’s" on one line
        self.line("s04.022", m.FadeIn(law3, run_time=1.5), cues=("Any Female",), pause=1.4)
        self.beat(0.6, m.FadeOut(law3, run_time=0.6))      # the pause's last 0.6 s

    # ¶ 9 (s04.023 to s04.025b): more laws, and the Circles' sum
    def more_laws(self) -> None:
        # s04.023 and s04.024 are one sentence, so they share one place (ruling 7): the road
        # of the remote district. A Woman stands on it; a Tradesman comes up behind her and sees
        # her only when she sways; then travelers with their escorts, cottages, a festival.
        self.clear_shot()
        self.shot(p(-2180, -1478), st.HOUSE)
        road = m.VGroup(st.polyline([p(-2192, -1479), p(-2168, -1479)], px=2.0),
                        st.polyline([p(-2192, -1482), p(-2168, -1482)], px=2.0))
        road.set_z_index(st.Z.INANIMATE)
        trees = m.VGroup(world.tree(p(-2188.5, -1477.6), height=3.4, seed=1),
                         world.tree(p(-2186.6, -1477.2), height=2.6, seed=2),
                         world.tree(p(-2185.0, -1486.6), height=4.0, seed=3),
                         world.tree(p(-2178.0, -1486.2), height=3.0, seed=4),
                         world.tree(p(-2171.5, -1486.9), height=3.6, seed=1))
        c1 = world.House(p(-2182, -1475.0), R=3.0)
        c2 = world.House(p(-2174, -1475.0), R=3.0)
        # the shut Women's doors as lines of their own, faded in with the cottages and out at
        # the festival: a house's own door line, opened in the line that fades the house in,
        # was brought into the scene when that line began, before its house
        doors = []
        for c in (c1, c2):
            door = st.polyline(list(c.doorway("women")), px=1.5)
            door.set_z_index(st.Z.INANIMATE)
            doors.append(door)

        def indoors(house: world.House) -> fg.Woman:
            at = house.inside("women", distance=0.6)
            d = house.door("women") - at
            return fg.Woman(heading=float(np.arctan2(d[1], d[0]))).move_to(at)

        wa, wb = indoors(c1), indoors(c2)
        priest = fg.make("priest").move_to(p(-2176, -1480.5))
        lane = -1479.8                                       # the north half of the way
        woman = fg.Woman(heading=EAST).move_to(p(-2178.0, lane))
        tradesman = fg.make("tradesman", heading=EAST).move_to(p(-2192.6, lane))
        self.add(road, trees, woman, tradesman)
        strip = self.sight(tradesman, fog=FOG_STREET, label="the Tradesman's view")
        # his view shows as he comes into the frame, not while he is still outside it
        self.line("s04.023",
                  m.AnimationGroup(m.Succession(m.Wait(1.3), strip.show()),
                                   tradesman.walk_to(p(-2180.2, lane))),
                  woman.swaying("tick"),
                  tradesman.eye_to(1.2),
                  cues=("additional Law", "moving their backs", "those behind them"),
                  pause=0)
        self.beat(0.45, self.unsight())                     # she sways on (ruling 1)
        pairs = [(fg.Woman(heading=EAST), fg.Regular(5, R=0.40, heading=EAST, title="a son"), 1.4),
                 (fg.Woman(heading=EAST), fg.make("servant", heading=EAST), 1.6),
                 (fg.Woman(heading=EAST), fg.make("square", heading=EAST), 1.5)]
        stops = (-2182.4, -2185.3, -2188.2)                 # the husband clear of the left edge
        moves = []
        for (w, escort, gap), stop in zip(pairs, stops):
            w.move_to(p(-2192.2, lane))
            escort.move_to(p(-2192.2 - gap, lane))
            self.add(w, escort)
            moves.append(m.AnimationGroup(w.walk_to(p(stop, lane), sway="tick"),
                                          escort.walk_to(p(stop - gap, lane))))
        self.line("s04.024",
                  moves[0], moves[1], moves[2],
                  m.AnimationGroup(m.FadeIn(c1), m.FadeIn(c2), *[m.FadeIn(d) for d in doors],
                                   wa.appear(), wb.appear(), priest.appear()),
                  m.AnimationGroup(*[m.FadeOut(d, run_time=0.3) for d in doors],
                                   wa.walk_to(c1.outside("women", distance=0.8), sway="tick"),
                                   wb.walk_to(c2.outside("women", distance=0.8), sway="tick"),
                                   *[w.swaying("tick", seed=31 + k)
                                     for k, (w, _, _) in enumerate(pairs)]),
                  cues=("when traveling", "or servants", "or by her husband",
                        "confine Women altogether", "religious festivals"))

        # the wisest Circles' chart: past three laws the losses outrun the gains
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        priest = fg.make("priest").move_to(p(-5.4, 0.2))
        chart, parts = self.circles_chart()
        gains_cap, losses_cap = chart.curve.caption, parts["losses"].caption
        self.line("s04.025a",
                  priest.appear(),
                  m.AnimationGroup(m.Create(chart.axes),
                                   m.LaggedStart(*[m.FadeIn(t) for t in chart.ticks], lag_ratio=0.15),
                                   m.FadeIn(chart.labels[0]),
                                   m.Succession(m.Create(chart.curve, run_time=2.5),
                                                m.FadeIn(gains_cap, run_time=0.5))),
                  m.Create(parts["low"], run_time=2.5),
                  cues=("wisest of our Circles", "multiplication of restrictions",
                        "debilitation and diminution of the race"))
        marker = st.dashed(chart.point(3, 0), chart.point(3, 2.1))
        self.line("s04.025b",
                  m.Succession(m.Create(parts["high"], run_time=2.5),
                               m.FadeIn(losses_cap, run_time=0.5)),
                  m.AnimationGroup(m.Create(marker),
                                   m.Indicate(parts["high"], color=st.EDGE, scale_factor=1.0)),
                  cues=("increase of domestic murders", "loses more than it gains"))

    @staticmethod
    def circles_chart() -> tuple[dg.Plot, dict[str, m.VMobject]]:
        """¶ 9's chart (and ¶ 10's): gains rising and leveling, losses rising slowly and then
        steeply, one scale, crossing at x = 3 (both 0.46)."""

        def gains(x: float) -> float:
            return 0.5 * (1 - np.exp(-x / 1.2))

        def losses(x: float) -> float:
            return 0.05 * x + 0.049 * x ** 1.68

        chart = dg.plot(gains, x=(0, 8), y=(0, 2.1), origin=p(-3.6, -2.2), width=9.0, height=4.4,
                        x_ticks=range(1, 9), xlabel="restrictions", caption="gains")
        loss = chart.curve_of(losses, caption="losses")
        return chart, {"losses": loss, "low": chart.curve_between(0, 4, curve=loss),
                       "high": chart.curve_between(4, 8, curve=loss)}

    # ¶ 10 (s04.026 to s04.028): exasperation; a village in the South; three laws suffice
    def exasperation(self) -> None:
        # s04.026 and s04.027 are one sentence, so they share one place (ruling 7): a house of
        # a village far in the less temperate South, then the camera draws back (×3.9) over
        # the village, which empties against a counter (×3.8: under ×4 with the breath)
        self.clear_shot()
        H0 = p(-609, -3394)
        self.shot(H0, st.HOUSE)
        house = world.House(H0, R=3.5)
        cottages = m.VGroup(*[world.House(p(-636 + 9 * c, -3394 - 10 * r), R=3.0)
                              for r in range(2) for c in range(6) if (r, c) != (0, 3)])
        room = world.apartment(H0 + p(2.2, -1.2), NORTH, length=1.3, depth=0.45)
        wife = fg.Woman(heading=SOUTH).move_to(room.anchor)
        husband = fg.make("pentagon", heading=EAST).move_to(H0 + p(-1.1, 0.3))
        son_a = fg.Regular(6, R=0.40, heading=EAST, title="a son").move_to(H0 + p(-1.9, -0.9))
        son_b = fg.Regular(6, R=0.40, heading=NORTH, title="a son").move_to(H0 + p(-0.5, -1.2))
        self.add(cottages, house, room, wife, husband, son_a, son_b)
        self.line("s04.026",
                  self.zoom(st.ROOM, room.anchor, run_time=1.8),
                  m.Indicate(room, color=st.EDGE, scale_factor=1.0),
                  self.pan(H0 + p(-1.0, -0.4), run_time=1.9),
                  cues=("confinement at home", "vent their spleen", "upon their husbands"))

        wide = st.Shot(54.0)
        rng = np.random.default_rng(1427)
        x0, y0 = float(H0[0]), float(H0[1])
        pts = scatter(rng, 100, (-640.0, -3409.0, -586.0, -3389.0), gap=1.0,
                      avoid=[(x0 - 3.6, y0 - 3.0, x0 + 3.6, y0 + 3.6)])
        men_pts, women_pts = pts[:60], pts[60:]
        men_groups = [dots(men_pts[k::6], opacity=0.7, seed=k) for k in range(6)]
        women = dots(women_pts, opacity=0.45, seed=9)
        counter = dg.counter(0, p(-606.0, -3387.0), align="right", shot=wide)
        caption = st.text("minutes", 36, italic=True, shot=wide)
        # on the figures' baseline (a "1" sits on it), not on the counter's lower strut,
        # which hangs below for commas
        base = float(dg.counter(1, p(-606.0, -3387.0), align="right", shot=wide)[0].get_bottom()[1])
        caption.shift(np.array([-604.6 - caption.get_left()[0],
                                base - caption.get_bottom()[1], 0.0]))
        self.line("s04.027",
                  m.AnimationGroup(self.zoom(wide.width, p(-613, -3399), run_time=1.8),
                                   *[m.FadeIn(g) for g in men_groups], m.FadeIn(women)),
                  m.AnimationGroup(*[g.animate.set_opacity(1.0) for g in men_groups],
                                   m.FadeIn(counter), m.FadeIn(caption)),
                  m.AnimationGroup(counter.count_to(120, run_time=3.6, words=caption),
                                   m.LaggedStart(m.AnimationGroup(husband.vanish(), son_a.vanish(),
                                                                  son_b.vanish()),
                                                 *[m.FadeOut(g, run_time=1.0) for g in men_groups],
                                                 lag_ratio=0.45)),
                  cues=("less temperate climates", "whole male population", "one or two hours"))

        # the chart again, settling on three laws
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        priest = fg.make("priest").move_to(p(-5.4, 0.2))
        chart, parts = self.circles_chart()
        gains_low = chart.curve_between(0, 3)
        gains_high = chart.curve_between(3, 8)
        loss_low = chart.curve_between(0, 3, curve=parts["losses"])
        loss_high = chart.curve_between(3, 8, curve=parts["losses"])
        marker = st.dashed(chart.point(3, 0), chart.point(3, 2.1))
        self.add(priest, chart.axes, chart.ticks, chart.labels, parts["losses"].caption,
                 gains_low, gains_high, loss_low, loss_high, marker)
        heading = st.text("The Female Code", 32, smallcaps=True).move_to(p(0.9, 3.0))
        dim = [*list(chart.ticks)[3:], chart.curve.caption, parts["losses"].caption]
        self.line("s04.028",
                  m.AnimationGroup(*[t.animate.set_color(st.EDGE) for t in list(chart.ticks)[:3]],
                                   *[x.animate.set_opacity(0.3) for x in dim],
                                   *[c.animate.set_stroke(opacity=0.3) for c in (gains_high,
                                                                                loss_high)]),
                  m.Indicate(marker, color=st.EDGE, scale_factor=1.0),
                  m.FadeIn(heading),
                  cues=("Three Laws", "better regulated States", "Female Code"))

    # ¶ 11 (s04.029 to s04.030): the Women's own danger, a schematic crack
    def the_crack(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.CLOSE)
        woman = fg.Woman(heading=EAST).move_to(p(0.9, 0))
        victim = fg.make("square", heading=EAST).hypothetical().move_to(p(-0.62, 0))
        self.line("s04.029", woman.appear(), m.Create(victim),
                  cues=("principal safeguard", "interests of the Women themselves"))
        disengage = woman.walk_to(p(0.9, 0), speed=2.0, turn=False, sway=None)
        disengage.run_time = 0.62 / 2.0                       # from 0.28, where she will stand
        self.line("s04.030",
                  m.Succession(woman.walk_to(p(0.28, 0), speed=1.2, turn=False, sway=None),
                               flash(p(-0.22, 0), color=st.STONE, radius=0.08, length=0.05,
                                     lines=8, px=1.5, run_time=0.6)),
                  m.Succession(disengage, m.Wait(1.0)),
                  m.AnimationGroup(woman.walk_to(p(0.28, 0), speed=1.2, turn=False, sway=None),
                                   m.Wiggle(victim, scale_value=1.0, rotation_angle=0.03 * m.TAU,
                                            n_wiggles=4, run_time=2.0)),
                  crack(woman, at=p(0.28, 0)),
                  cues=("retrograde movement", "at once disengage",
                        "struggling body of their victim", "liable to be shattered"))

    # ¶ 12 (s04.031 to s04.037): Fashion: the back-motion, three sway studies
    def fashion(self) -> None:
        self.clear_shot()
        self.shot(p(-300, -40), st.STREET)
        self.add(world.TOWN.build((-345, -70, -255, -10), detail="plan"))
        lady = fg.Woman(heading=NORTH).move_to(p(-304.0, -44.0))
        standing = [lady,
                    fg.Woman(heading=EAST, lite=True).move_to(p(-310.5, -45.6)),
                    fg.Woman(heading=WEST, lite=True).move_to(p(-296.0, -42.6)),
                    fg.Woman(heading=NORTH, lite=True).move_to(p(-290.2, -46.4))]
        strollers = [fg.Woman(heading=EAST, lite=True).move_to(p(-312.0, -42.2)),
                     fg.Woman(heading=WEST, lite=True).move_to(p(-293.0, -44.6))]
        gents = [fg.make("square", heading=EAST, lite=True).move_to(p(-307.5, -47.2)),
                 fg.make("pentagon", heading=WEST, lite=True).move_to(p(-286.0, -41.6))]
        self.add(*standing, *strollers, *gents)
        self.line("s04.031",
                  m.AnimationGroup(
                      m.LaggedStart(*[w.swaying("tick", seed=k) for k, w in enumerate(standing)],
                                    lag_ratio=0.2),
                      strollers[0].walk_to(p(-309.0, -42.2), sway="tick"),
                      strollers[1].walk_to(p(-296.0, -44.6), sway="tick", seed=3),
                      gents[0].walk_to(p(-304.6, -47.2)),
                      gents[1].walk_to(p(-289.0, -41.6))),
                  cues=("The power of Fashion",))
        f, h = lady.front(), lady.heading
        back = [f - lady.length * np.array([np.cos(h + s * 8 * DEG), np.sin(h + s * 8 * DEG), 0.0])
                for s in (1, -1)]
        # just beyond her back end, so her swinging back does not cover it
        arc = dg.angle_mark(f, back[0], back[1], radius=1.15, shot=st.Shot(st.ROOM))
        police = fg.make("police_low", heading=EAST, lite=True).move_to(p(-305.1, -45.5))
        self.line("s04.032",
                  m.AnimationGroup(self.zoom(st.ROOM, lady.get_center(), run_time=1.8),
                                   *[w.swaying("tick", seed=7 + k) for k, w in enumerate(strollers)],
                                   police.appear()),
                  m.AnimationGroup(m.Create(arc), police.walk_to(p(-302.9, -45.5))),
                  cues=("stand in any public place", "swaying her back"))
        more = [fg.Woman(heading=EAST, lite=True).move_to(p(-315.9, -43.4)),
                fg.Woman(heading=EAST, lite=True).move_to(p(-315.9, -47.4)),
                fg.Woman(heading=WEST, lite=True).move_to(p(-284.1, -42.0)),
                fg.Woman(heading=WEST, lite=True).move_to(p(-284.1, -47.0))]
        goals = [p(-312.9, -43.4), p(-312.9, -47.4), p(-287.1, -42.0), p(-287.1, -47.0)]
        self.add(*more)
        self.line("s04.033",
                  m.AnimationGroup(self.zoom(st.STREET, p(-300, -40), run_time=1.8),
                                   m.FadeOut(arc, run_time=0.6)),
                  m.AnimationGroup(*[w.walk_to(q, sway="tick", seed=11 + k)
                                     for k, (w, q) in enumerate(zip(more, goals))]),
                  cues=("universal among ladies", "as far back as the memory of Figures can reach"))
        heading = st.text("An additional Law", 32, smallcaps=True)
        body = st.text_lines(["forbidding Females, under penalty of death, from walking or",
                              "standing in any public place without moving their backs",
                              "constantly from right to left"], 40, color=st.EDGE)
        law = m.VGroup(heading, body).arrange(m.DOWN, buff=0.45).move_to(p(-300, -35.3))
        self.line("s04.034",
                  m.AnimationGroup(m.FadeIn(law),
                                   *[w.swaying("tick", seed=21 + k) for k, w in enumerate(more)]),
                  m.FadeOut(law, run_time=1.5),
                  cues=("legislation", "a natural instinct"))

        # three studies: Circular, Equilateral, Isosceles; each husband behind his wife
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        rules = m.VGroup(dg.segment(p(-2.37, -3.6), p(-2.37, 3.6)),
                         dg.segment(p(2.37, -3.6), p(2.37, 3.6)))
        self.add(rules)
        cols = []
        for cx, name, husband in ((-4.74, "Circular", fg.make("priest")),
                                  (0.0, "Equilateral", fg.make("tradesman", heading=NORTH)),
                                  (4.74, "Isosceles", fg.Isosceles(12.0, heading=NORTH,
                                                                    title="an Isosceles"))):
            lady_ = fg.Woman(heading=NORTH).move_to(p(cx, 0.4))
            husband.move_to(p(cx, -1.6))
            # the undulation breathes up to 13° (10° and 30 % more), beyond the 12° full scale
            # that cut its crests and troughs flat, so the Circular trace is scaled to 13.5°
            full = (13.5 if name == "Circular" else 12.0) * DEG
            trace = SwayTrace(lady_, at=p(cx, 2.6), width=3.6, height=0.5, seconds=6.0, full=full)
            label = st.text(name, 32, smallcaps=True).move_to(p(cx, -3.1))
            self.add(trace)
            cols.append((lady_, husband, trace, label))
        (lc, hc, tc, nc), (le, he, te, ne), (li, hi, ti, ni) = cols
        # the Circular lady comes in as her undulation is first named, not 5.4 s into the line
        # (it would leave the two rules alone on the screen until "ladies of Circular rank")
        self.line("s04.035",
                  m.AnimationGroup(lc.swaying("undulation"), lc.appear(), hc.appear(), tc.show(),
                                   m.FadeIn(nc)),
                  m.AnimationGroup(le.swaying("tick"), le.appear(), he.appear(), te.show(),
                                   m.FadeIn(ne)),
                  te.indicate(),
                  cues=("rhythmical", "wife of a common Equilateral", "ticking of a pendulum"))
        t = self.word_time("ticking")
        for k, q in enumerate((-0.3, 0.3, -0.3, 0.3)):
            self.sting("tick", at=t + 0.6 * k, pan=q)
        self.line("s04.036",
                  m.AnimationGroup(li.swaying("copy", seed=5), li.appear(), hi.appear(), ti.show(),
                                   m.FadeIn(ni)),
                  cues=("wife of the progressive and aspiring Isosceles",))
        cones = [SightCone(h) for h in (hc, he, hi)]
        self.line("s04.037",
                  m.LaggedStart(tc.indicate(), te.indicate(), ti.indicate(), lag_ratio=0.3),
                  m.LaggedStart(*[m.FadeIn(c) for c in cones], lag_ratio=0.2),
                  cues=("as prevalent as time itself", "immunity at least from invisible attacks"))



# ── S04B ─────────────────────────────────────────────────────────────────────────────────


def facing(at: np.ndarray, target: np.ndarray) -> float:
    """The heading from `at` toward `target`."""
    d = np.asarray(target, float) - np.asarray(at, float)
    return float(np.arctan2(d[1], d[0]))


class S04B(FlatScene):
    """¶ 13 to ¶ 18 (s04.038 to s04.067b)."""

    section = "s04"
    start_width = st.ROOM
    start_center = (0.0, 0.0)

    def construct(self) -> None:
        self.bed("bed_women", carry=True)                  # continues S04A's bed from 0 s
        mother = fg.Woman(heading=EAST).move_to(p(-1.9, 0.7))
        girl = fg.make("girl", heading=EAST).move_to(p(-1.9, -0.7))
        self.part_open()                                   # 0.6 s from the bare ground
        self.beat(1.2, mother.appear(), girl.appear(),
                  mother.walk_to(p(-1.2, 0.7), speed=fg.STROLL, sway=None),
                  girl.walk_to(p(-1.2, -0.7), speed=fg.STROLL, sway=None))
        self.mother_and_daughter(mother, girl)
        self.too_narrow()
        self.military_classes()
        self.circular_household()
        self.two_households()
        self.once_a_woman()
        self.part_close()                                  # the section's end: to black

    # ¶ 13 (s04.038 to s04.043): a mother and her daughter; the register; the household gone
    def mother_and_daughter(self, mother: fg.Woman, girl: fg.Woman) -> None:
        self.line("s04.038", m.AnimationGroup(mother.face(girl), girl.face(mother)),
                  cues=("destitute of affection",))
        self.line("s04.039",
                  mother.walk_to(p(0.3, 0.7), speed=fg.STROLL, sway=None),
                  girl.walk_to(p(0.3, -0.7), speed=fg.STROLL, sway=None),
                  self.pan(p(1.2, 0), run_time=5.0))
        rule = ruler(p(-0.2, 1.35), p(0.8, 1.35))
        self.line("s04.040", m.FadeIn(rule), cues=("unfortunate conformation",))
        register = cards.register("Register of Brains", [
            ("Equilateral", dg.degrees(60)), ("Soldier", dg.degrees(2.6)),
            ("the most degraded", dg.degrees(0.65)), ("Woman", "\u2014")]).move_to(p(5.0, 0.4))
        rows = list(register.rows)
        dash = rows[3][1]
        rows[3].remove(dash)
        # the register sets each value by its bottom on the baseline, which lays a dash on the
        # baseline like a rule; drawn instead at an em dash's height, as the font sets it
        ref = st.text("n\u2014", 40)
        n_glyph, dash_glyph = ref.family_members_with_points()[:2]
        lift = float(dash_glyph.get_center()[1]) - float(n_glyph.get_bottom()[1])
        rise = (float(dash.get_bottom()[1]) + lift - float(dash.get_center()[1])) * m.UP
        rows[3].add(dg.segment(dash.get_left() + rise, dash.get_right() + rise, px=2.0,
                               color=st.EDGE))
        self.line("s04.041",
                  m.AnimationGroup(m.FadeIn(register.title), m.FadeIn(register.rule),
                                   m.FadeIn(rows[3]), m.FadeOut(rule)),
                  m.LaggedStart(*[m.FadeIn(r) for r in rows[:3]], lag_ratio=0.3),
                  m.Indicate(rows[3], color=st.EDGE, scale_factor=1.0),
                  cues=("no pretensions to an angle", "the very lowest of the Isosceles",
                        "wholly devoid of brain-power"))
        self.line("s04.042",
                  m.LaggedStart(*[m.FadeOut(r) for r in rows], m.FadeOut(register.title),
                                m.FadeOut(register.rule), lag_ratio=0.25),
                  cues=("recognize no distinctions",))

        self.clear_shot()
        self.shot(p(0, 0), st.HOUSE)
        house = world.House(p(0, 0), R=3.5)
        woman = fg.Woman(heading=NORTH).move_to(p(1.2, 0))
        husband = fg.make("pentagon", heading=EAST).move_to(p(-1.3, 0.5))
        son_a = fg.Regular(6, R=0.40, heading=EAST, title="a son").move_to(p(-1.9, -0.9))
        son_b = fg.Regular(6, R=0.40, heading=NORTH, title="a son").move_to(p(-0.7, -1.2))
        glass = world.HourGlass(p(5.0, 2.4), top=0.0)
        self.add(house, glass, woman, husband, son_a, son_b)
        self.line("s04.043",
                  m.LaggedStart(husband.vanish(), son_a.vanish(), son_b.vanish(), lag_ratio=0.3),
                  m.Succession(glass.turn(), glass.run(3.0)),
                  m.Succession(woman.turn_to(WEST, speed=np.pi / 4),
                               woman.walk_to(p(0.6, 0), speed=fg.STROLL, turn=False, sway=None)),
                  cues=("exterminated her whole household", "half an hour afterwards",
                        "what has become of her husband"))

    # ¶ 14 (s04.044 to s04.046b): rooms too narrow to turn in
    def too_narrow(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.CLOSE)
        woman = fg.Woman(heading=EAST).move_to(p(0, 0))
        gentleman = fg.make("square", heading=3 * np.pi / 4).move_to(p(0.85, -0.75))
        reach = dg.dashed_circle(p(0, 0), 0.5)
        self.add(woman, gentleman)
        self.line("s04.044", m.AnimationGroup(woman.turn_by(2 * np.pi, speed=np.pi / 3),
                                              m.Create(reach, run_time=6.0)))

        self.clear_shot()
        self.shot(p(0, -0.6), st.ROOM)
        room = world.apartment(p(0, -1.0), NORTH, length=1.3, depth=0.45)
        passage = m.VGroup(st.polyline([p(-3.0, -1.0), p(-0.225, -1.0)], px=1.5),
                           st.polyline([p(0.225, -1.0), p(3.0, -1.0)], px=1.5),
                           st.polyline([p(-3.0, -2.2), p(3.0, -2.2)], px=1.5))
        passage.set_z_index(st.Z.INANIMATE)
        woman = fg.Woman(heading=SOUTH).move_to(room.anchor)
        husband = fg.make("square", heading=WEST).move_to(p(1.6, -1.6))
        circle = dg.dashed_circle(room.anchor, 0.5)
        # 5 inches, just outside the room's closed end (y 0.3), its unit clear of that wall
        depth = ruler(p(-2.5 / 11, 0.88), p(2.5 / 11, 0.88), end_label="5")
        length = ruler(p(1.05, -0.85), p(1.05, 0.15))
        self.line("s04.045",
                  m.AnimationGroup(m.Create(room), m.Create(passage), woman.appear(),
                                   husband.appear()),
                  m.AnimationGroup(m.Create(circle), m.FadeIn(depth), m.FadeIn(length)),
                  husband.speak(),
                  cues=("their apartments", "denying them that power", "say and do what you like"))
        self.line("s04.046a",
                  m.Succession(woman.turn_by(25 * DEG), woman.turn_by(-25 * DEG)),
                  husband.walk_to(p(1.2, -1.6), speed=fg.STROLL, turn=False),
                  cues=("wholly impotent for mischief", "threatening you with death"))
        self.line("s04.046b", husband.speak(rings=3), husband.turn_to(EAST, speed=np.pi),
                  cues=("the promises", "pacify their fury"))

    # ¶ 15 (s04.047 to s04.052): the lower Military Classes
    def military_classes(self) -> None:
        self.clear_shot()
        self.shot(p(160, -420), st.TOWN)
        self.add(world.TOWN.build((80, -480, 240, -360), detail="plan"))
        drill = dots([p(122.0 + 1.2 * i, -443.4 + 0.6 * j) for i in range(20) for j in range(10)],
                     opacity=0.75, seed=47)
        self.add(drill)
        self.line("s04.047",
                  drill.animate(run_time=3.0, rate_func=m.linear).shift(p(0, 6)),
                  cues=("lower strata of the Military Classes",))

        # the column marches out of the barracks' door (x 133 to 135) and down the street
        # (x 132.5 to 137.5) on the door's middle line, x = 134
        self.clear_shot()
        self.shot(p(135, -438), st.STREET)
        self.add(world.TOWN.build((100, -470, 186, -400), detail="plan"))
        column = fg.Crowd([fg.make("soldier", heading=SOUTH, lite=True).move_to(
            p(134, -429.0 + 1.5 * k)) for k in range(8)])
        self.add(column)
        self.line("s04.048", column.drift(p(0, -fg.MARCH), 6.0))
        leader = column.members[0]
        apex = leader.front()
        angle = dg.readout(dg.degrees(2.6), p(0, 0))
        angle.shift(np.array([apex[0] + 0.5 - angle.get_left()[0], apex[1] - angle.get_center()[1],
                              0.0]))
        self.line("s04.049a",
                  m.FadeIn(angle),
                  m.AnimationGroup(self.zoom(st.ROOM, leader.get_center(), run_time=1.8),
                                   angle.animate(run_time=1.8, rate_func=m.smooth).scale(
                                       st.ROOM / st.STREET, about_point=apex)),
                  cues=("offensive weapons", "acute angles"))

        # s04.049a and s04.049b are one sentence (ruling 7): no cut. The camera moves on from
        # the leader to a soldier's house of the street, its prescribed apartment unbuilt (dashed
        # inside its east wall); in the eastern street a wife walks north, her husband behind her
        home = p(144, -448)
        prescribed = dashed_room(home + p(1.9, -0.6), NORTH)
        wife = fg.Woman(heading=NORTH).move_to(p(152.6, -447.0))
        soldier = fg.make("soldier", heading=NORTH).move_to(p(152.6, -449.2))
        self.add(wife, soldier)
        # the camera leaves the leader on the line's first words and has the house in view by
        # "prescribed construction", so the unbuilt apartment is seen drawn (begun on that cue
        # with the pan, it was drawn while still out of the frame)
        self.line("s04.049b",
                  m.AnimationGroup(self.pan(p(147.6, -447.4), run_time=4.9),   # 0.24 w/s
                                   wife.swaying("tick"), m.FadeOut(angle)),
                  m.Create(prescribed, run_time=1.4),
                  m.AnimationGroup(soldier.speak(rings=3),
                                   wife.walk_to(p(152.6, -445.2), speed=fg.STROLL)),
                  soldier.turn_to(SOUTH),
                  cues=("these reckless creatures", "prescribed construction",
                        "ill-advised expressions out of doors", "refuse immediately to retract"))

        # a split frame: the soldier says nothing; the Circle promises lavishly
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        self.add(dg.segment(p(0, -3.6), p(0, 3.6)))
        soldier = fg.make("soldier", heading=EAST).move_to(p(-4.4, 0))
        wife = fg.Woman(heading=WEST).move_to(p(-2.6, 0))
        priest = fg.make("priest", heading=EAST).move_to(p(2.8, 0))
        consort = fg.Woman(heading=WEST, title="his consort").move_to(p(4.3, 0))
        self.line("s04.050",
                  m.AnimationGroup(soldier.appear(), wife.appear()),
                  m.AnimationGroup(priest.appear(), consort.appear(),
                                   m.Succession(priest.speak(), priest.speak(), priest.speak())),
                  consort.luster_to(0.9),
                  cues=("blunt and stolid regard for literal truth", "lavish promises",
                        "pacify his consort"))

        # s04.051 and s04.052 are one sentence (ruling 7): one frame. The Isosceles of the
        # quarter as dots where the chart will stand; one dot in six winks out; then the
        # Circles' chart takes their place: "redundant population", held flat along it
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        rng = np.random.default_rng(51)
        pts = [p(-3.3 + 8.4 * (i + 0.5) / 30 + rng.uniform(-0.09, 0.09),
                 -1.9 + 3.8 * (j + 0.5) / 10 + rng.uniform(-0.12, 0.12))
               for i in range(30) for j in range(10)]
        order = rng.permutation(len(pts))
        lost_n = len(pts) // 6
        kept = dots([pts[i] for i in order[lost_n:]], opacity=0.7, seed=1)
        lost = [dots([pts[i] for i in order[k:lost_n:5]], opacity=0.7, seed=2 + k)
                for k in range(5)]
        self.add(kept, *lost)
        self.line("s04.051",
                  m.LaggedStart(*[m.FadeOut(g, run_time=1.0) for g in lost], lag_ratio=0.25),
                  cues=("The result is massacre",))

        priest = fg.make("priest").move_to(p(-5.4, 0))
        top, x0 = 1.0, 5.5

        def population(x: float) -> float:
            return top if x >= x0 else 0.25 + (top - 0.25) * (1 - (1 - x / x0) ** 2)

        def bumped(x: float) -> float:
            return population(x) + 0.16 * np.exp(-((x - 7.6) / 0.45) ** 2)

        chart = dg.plot(population, x=(0, 10), y=(0, 1.4), origin=p(-3.6, -2.2), width=9.0,
                        height=4.2)
        curve = chart.curve
        bump, flat = chart.curve_of(bumped), chart.curve_of(population)
        threshold = st.dashed(chart.point(0, top), chart.point(10, top))
        caption = st.text("redundant population", 36, italic=True)
        caption.move_to(chart.point(2.6, top) + p(0, 0.33))
        self.line("s04.052",
                  m.AnimationGroup(priest.appear(), m.Create(chart.axes),
                                   m.FadeOut(kept, run_time=1.5)),
                  m.AnimationGroup(m.Create(threshold), m.FadeIn(caption),
                                   m.Create(curve, run_time=1.8)),
                  m.Succession(m.Transform(curve, bump, run_time=0.8),
                               m.Transform(curve, flat, run_time=0.8)),
                  cues=("many of our Circles", "redundant population",
                        "nipping Revolution in the bud"))

    # ¶ 16 (s04.053 to s04.058): the best families: safe, and joyless
    def circular_household(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.HOUSE)
        house = world.House(p(0, -1.2), R=5.0)
        rooms = m.VGroup(world.apartment(p(3.2, -1.6), NORTH, length=1.3, depth=0.45),
                         world.apartment(p(2.6, -4.4), NORTH, length=1.3, depth=0.45))
        priest = fg.make("priest", heading=EAST, title="the Master").move_to(p(-1.2, -1.6))
        P = priest.centroid()
        wife = fg.Woman(heading=facing(p(1.4, -0.6), P), title="his wife").move_to(p(1.4, -0.6))
        d1 = fg.Woman(0.92, heading=facing(p(1.0, -2.6), P), title="a daughter").move_to(
            p(1.0, -2.6))
        d2 = fg.make("girl", heading=facing(p(0.2, 0.8), P)).move_to(p(0.2, 0.8))
        self.line("s04.053",
                  m.AnimationGroup(m.Create(house), m.Create(rooms),
                                   m.LaggedStart(priest.appear(), wife.appear(), d1.appear(),
                                                 d2.appear(), lag_ratio=0.25)),
                  cues=("most approximately circular families",))
        quote = self.quote("There is peace, in so far as the absence of slaughter may be called "
                           "by that name", at=p(0, 5.0), width=9.5)
        spots = {wife: p(2.4, -0.4), d1: p(2.4, -2.0), d2: p(0.2, 1.4)}
        self.line("s04.054",
                  quote,
                  m.AnimationGroup(*[w.walk_to(q, turn=False, speed=fg.STROLL, sway=None,
                                               end_heading=facing(q, P))
                                     for w, q in spots.items()]),
                  cues=("There is peace", "little harmony of tastes or pursuits"))
        rest = p(0.0, -2.0)
        self.line("s04.055",
                  m.AnimationGroup(priest.walk_to(p(0.9, -2.5), speed=fg.STROLL, turn=False),
                                   *[w.keep_facing(priest) for w in (wife, d1, d2)]),
                  priest.walk_to(rest, speed=fg.STROLL, turn=False, end_heading=40 * DEG),
                  cues=("Circular or Polygonal household", "a kind of instinct"))
        friend = fg.make("hexagon", heading=EAST, title="a friend").move_to(
            house.outside("men", distance=0.6))
        self.line("s04.056",
                  m.AnimationGroup(friend.appear(),
                                   friend.walk_to(house.door("men") + 0.9 * m.RIGHT, speed=1.5),
                                   d1.keep_facing(friend), d2.keep_facing(friend)),
                  cues=("his male friends",))
        # the imagined copy is made in her pose and turns its back on him (half a turn about
        # her middle): made already reversed it lay exactly on her line and could not be seen.
        # Its small eye (`eye=True`) then marks her back end as the front it turned to
        ghost = fg.Woman(heading=wife.heading).move_to(wife.centroid()).hypothetical(eye=True)
        self.line("s04.057",
                  m.Succession(m.FadeIn(ghost, run_time=0.4),
                               ghost.turn_by(np.pi, speed=np.pi / 1.6)),
                  dg.flicker(ghost, None, rate=3.0, run_time=1.5),
                  m.FadeOut(ghost),
                  cues=("turn her back upon her husband", "a kind of portent", "loss of status"))
        self.line("s04.058",
                  m.FadeIn(SightCone(priest, length=3.4)),
                  wife.speaking(interval=0.8),
                  cues=("advantage of safety", "not without its disadvantages"))

    # ¶ 17 (s04.059 to s04.063b): two households, side by side
    def two_households(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.HOUSE)
        self.add(dg.segment(p(0, -6.0), p(0, 6.0)))
        cottage = world.House(p(-5.5, -0.8), R=3.0)
        husband_l = fg.make("tradesman", heading=EAST).move_to(p(-6.4, -1.2))
        wife_l = fg.Woman(heading=WEST, title="his wife").move_to(p(-4.9, -0.6))
        house_r = world.House(p(5.5, -0.8), R=3.5)
        master = fg.make("hexagon", heading=EAST, title="the Master").move_to(p(4.6, -1.0))
        M = master.centroid()
        spots = (p(6.5, -0.3), p(6.3, -1.9), p(6.6, 0.7))
        women_r = [fg.Woman(1.0, heading=facing(spots[0], M), title="his wife").move_to(spots[0]),
                   fg.Woman(0.92, heading=facing(spots[1], M), title="a daughter").move_to(spots[1]),
                   fg.make("girl", heading=facing(spots[2], M)).move_to(spots[2])]
        self.bed("peacecry", layer="ambience", gain=-2, pan=-0.2)
        self.line("s04.059",
                  m.AnimationGroup(m.Create(cottage), husband_l.appear(), wife_l.appear()),
                  wife_l.turn_to(EAST),
                  wife_l.walk_to(p(-4.3, -1.2), speed=fg.STROLL, turn=False, sway=None),
                  cues=("Working Man or respectable Tradesman", "turn her back upon her husband",
                        "household avocations"))
        strip = self.sight(husband_l, world=[wife_l, cottage], fog=FOG_STANDARD,
                           label="the Tradesman's view")
        self.line("s04.060a", strip.show(), wife_l.peace_cry(1.5, rings=True, hum=False),
                  cues=("neither seen nor heard", "continuous Peace-cry"))
        self.line("s04.060b",
                  m.AnimationGroup(self.unsight(), m.Create(house_r), master.appear(),
                                   *[w.appear() for w in women_r]),
                  cues=("homes of the upper classes",))
        strip = self.sight(master, world=[*women_r, house_r], fog=FOG_STANDARD,
                           label="the Master's view")
        self.line("s04.061",
                  m.AnimationGroup(strip.show(), *[w.keep_facing(master) for w in women_r]),
                  m.AnimationGroup(*[w.speaking(interval=0.8) for w in women_r]),
                  cues=("ever directed towards the Master", "stream of feminine discourse"))
        self.bed_stop("ambience", fade=4)
        self.line("s04.062",
                  m.AnimationGroup(self.unsight(), master.turn_to(WEST)),
                  master.walk_to(p(3.8, -1.2), speed=fg.STROLL, turn=False),
                  cues=("tact and skill", "stopping a Woman"))
        self.line("s04.063a", self.zoom(st.ROOM, women_r[0].get_center(), run_time=4.0))
        self.line("s04.063b", self.zoom(st.HOUSE, p(0, 0), run_time=3.0),
                  cues=("not a few cynics",))

    # ¶ 18 (s04.064 to s04.067b): "truly deplorable"; "Once a Woman, always a Woman"; the town
    def once_a_woman(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.HOUSE)
        built, women = [], []
        for cx in (-7.0, 0.0, 7.0):
            house = world.House(p(cx, -2.4), R=3.5)
            room = world.apartment(p(cx + 1.9, -3.0), NORTH, length=1.3, depth=0.45)
            built += [house, room]
            women.append(fg.Woman(heading=SOUTH).move_to(room.anchor))
        self.bed_gain("music", -4, ramp=6)
        self.line("s04.064",
                  m.AnimationGroup(self.quote("truly deplorable, and so indeed it is",
                                              at=p(0, 3.8)),
                                   m.LaggedStart(*[m.Create(x) for x in built],
                                                 *[w.appear() for w in women], lag_ratio=0.15)),
                  cues=("To my readers in Spaceland",))

        # an Isosceles who rises by generations beside a Woman who never changes
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        iso = fg.make("degraded", heading=NORTH).move_to(p(-3.0, 0.2))
        angle = dg.angle_counter(p(-3.0, -1.2), value=0.65)  # its ° set off (library)
        gen = dg.counter(1, p(-3.0, -1.85), align="center")
        gen_cap = st.text("generation", 36, italic=True).move_to(p(-3.0, -2.3))
        woman = fg.Woman(heading=NORTH).move_to(p(3.0, 0.2))
        self.add(iso, angle, gen, gen_cap, woman)
        steps = m.Succession(*[m.AnimationGroup(iso.angle_to(a, run_time=0.7),
                                                angle.count_to(a, run_time=0.7),
                                                gen.count_to(k, run_time=0.7))
                               for a, k in ((1.15, 2), (1.65, 3), (2.15, 4))])
        self.line("s04.065",
                  steps,
                  m.AnimationGroup(iso.angle_to(30.0, run_time=4.0),
                                   angle.count_to(30.0, run_time=4.0),
                                   gen.count_to(59, run_time=4.0)),
                  self.zoom(10.5, p(0.75, 0.05), run_time=2.0),   # counters clear of the edges
                  cues=("improvement of his angle",
                        "ultimate elevation of the whole of his degraded caste",
                        "no Woman can entertain such hopes"))
        apex = iso.front()
        at = apex - p(0, 1 / np.sqrt(3))                      # the centroid once he is at 60°
        tri = fg.make("tradesman", heading=NORTH).move_to(at)
        sq = fg.make("square", heading=NORTH).move_to(at)
        pent = fg.make("pentagon", heading=NORTH).move_to(at)
        once = self.quote("\u201cOnce a Woman, always a Woman\u201d", at=p(1.5, 2.3))
        self.line("s04.066",
                  once,
                  m.Succession(
                      m.AnimationGroup(iso.angle_to(60.0, run_time=1.6),
                                       angle.count_to(60.0, run_time=1.6),
                                       gen.count_to(119, run_time=1.6)),
                      m.AnimationGroup(m.ReplacementTransform(iso, tri, run_time=0.8),
                                       gen.count_to(120, run_time=0.8)),
                      m.AnimationGroup(m.ReplacementTransform(tri, sq, run_time=0.8),
                                       angle.count_to(90.0, run_time=0.8),
                                       gen.count_to(121, run_time=0.8)),
                      m.AnimationGroup(m.ReplacementTransform(sq, pent, run_time=0.8),
                                       angle.count_to(108.0, run_time=0.8),
                                       gen.count_to(122, run_time=0.8))),
                  cues=("Once a Woman", "Laws of Evolution"))
        # the town: s04.067a and s04.067b are one sentence (ruling 7), so one shot: society in
        # its streets, then the camera draws back (×4) over the town, and every Eastern door
        # glints once: the Code built into every house (41 to 160: under ×4 with the breath)
        self.clear_shot()
        C = p(-520, 60)
        self.shot(C, 41.0)
        town = world.TOWN.build((-600, 0, -440, 120), detail="plan")
        kinds = ["woman", "tradesman", "square", "woman", "soldier", "pentagon", "woman",
                 "workman", "tradesman", "woman", "square", "girl", "soldier", "woman",
                 "pentagon", "tradesman", "woman", "hexagon", "square", "woman", "workman",
                 "tradesman", "woman", "pentagon"]
        spots = world.TOWN.street_points((-538, 50, -502, 70), len(kinds), seed=4, spacing=1.6)
        folk = [fg.make(k, heading=h, lite=True).move_to(q) for (q, h), k in zip(spots, kinds)]
        ladies = [f for f in folk if isinstance(f, fg.Woman)]
        people = dots([q for q, _ in world.TOWN.street_points((-598, 17, -442, 103), 60, seed=67)
                       if not (-540 < q[0] < -500 and 48 < q[1] < 72)], opacity=0.7, seed=67)
        self.add(town)
        self.line("s04.067a",
                  m.AnimationGroup(*[w.swaying("tick", seed=40 + k) for k, w in enumerate(ladies)],
                                   m.LaggedStart(*[f.appear() for f in folk], lag_ratio=0.05)),
                  fg.Crowd(folk).mill(2.0, reach=0.6, seed=4),
                  cues=("wise Prearrangement", "no forethought to anticipate"))
        self.line("s04.067b",
                  m.AnimationGroup(self.zoom(st.TOWN, C, run_time=2.4, log=True),
                                   m.FadeIn(people), people.mill(8.0, reach=1.5, seed=67)),
                  town.women_doors.animate(rate_func=m.there_and_back, run_time=2.0).set_stroke(
                      st.EDGE, width=st.Shot(st.TOWN).sw(8.0)),
                  cues=("the miseries", "the basis of the constitution of Flatland"))
