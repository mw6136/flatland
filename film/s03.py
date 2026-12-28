"""§ 3, Concerning the Inhabitants of Flatland (script/s03.md), two parts, both `FlatScene`s.

S03A (s03.000 to s03.019b; the footnote, s03.020a to s03.020f, is read at its anchor, after
s03.018): the section card; a Spaceland ruler under a Hexagon fixes eleven inches, and a Woman
lies on the same span; the class ladder from a Woman to a Priest, the Soldier's base narrowing
from half an inch to an eighth with its readouts, the Square stepping out of line in his gold;
the Law of Nature as a family tree of morphs beside an Isosceles father and son who do not
change; the slow rise of the Isosceles under a protractor; sixty Isosceles births and one
Equilateral; the footnote's certificates and three generations; the newborn's line of
antecedents, drawn downward and read upward.

S03B (s03.021 to s03.039): the birth of a True Equilateral in a workmen's cottage, rejoicing
rings over the quarter; the Sanitary and Social Board, its instruments, and a "Regular"
certificate; the child led away by his adoptive father and a door shut; the useful barrier in
the town; the Law of Compensation, two gauges coupled to an angle; the Constitution laid on its
Circles; the press, the State Hospital, the two led away; how every rebellion ends, in points
turned inward, and the tallies of 120 and 235 in silence.

Draft:  python tools/draft.py S03A
Mix:    python tools/check_mix.py S03A
"""

from __future__ import annotations

import numpy as np
import manimgx as m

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
DEG = np.pi / 180


# ── local helpers (scene code) ──────────────────────────────────────────────────────────


def deg(value: float) -> str:
    """An angle in degrees and minutes with the minutes always shown, as script/s03.md writes
    its readouts ("4° 0′", "2° 36′"; `dg.degrees` drops the minutes of whole degrees)."""
    total = int(round(abs(float(value)) * 60))
    d, mm = divmod(total, 60)
    return f"{d}\u00b0 {mm}\u2032"


def flash(at: np.ndarray, *, radius: float = 0.35, length: float | None = None,
          px: float = 2.0, color=st.EDGE, lines: int = 12, shot: st.Shot | None = None,
          run_time: float = 1.0) -> m.Animation:
    """`m.Flash` with its rays `px` master pixels wide in the shot it is seen in (ManimGX's
    default width is in scene units, too heavy in a close shot)."""
    s = shot or st.shot()
    return m.Flash(at, color=color, flash_radius=radius,
                   line_length=0.4 * radius if length is None else length, num_lines=lines,
                   line_stroke_width=s.sw(px), run_time=run_time)


def glint(fig: fg.Figure, *, luster: float = 1.7, run_time: float = 1.2) -> m.Animation:
    """A figure lights for a moment and settles: its glow and eye rise and return. (The
    scripts' `m.Indicate(figure, color=st.EDGE)` shows nothing on a figure, whose edge is
    already `EDGE`; the library lights only a Linelander that way.)"""
    l0, e0 = float(fig.look.luster), float(fig.look.eye)
    return m.Succession(fig.look_to(luster=luster, eye=1.3, run_time=0.45 * run_time),
                        fig.look_to(luster=l0, eye=e0, run_time=0.55 * run_time))


def _corners(verts: np.ndarray, n: int) -> np.ndarray:
    """A figure's corners (counterclockwise from its front) as n corners: when n is larger,
    the corners at the back are doubled, so a square's foot splits into a pentagon's two."""
    k = len(verts)
    reps = [1] * k
    for i in range(n - k):
        reps[(k // 2 + i) % k] += 1
    return np.array([v for v, r in zip(verts, reps) for _ in range(r)])


def _outline_of(fig: fg.Figure, n: int) -> m.VMobject:
    """A plain closed path along a figure's corners (n of them), stroked as its edge."""
    s = st.shot()
    px = s.level.iso if isinstance(fig, fg.Isosceles) else s.level.edge
    path = m.Polygon(*_corners(fig.vertices(), n))
    path.set_fill(opacity=0).set_stroke(st.EDGE, width=s.sw(px), opacity=1.0)
    path.joint_type = m.LineJointType.ROUND
    path.set_z_index(st.Z.FIGURE)
    return path


def morph(a: fg.Figure, b: fg.Figure, conn: m.VMobject, *, t_conn: float = 1.0,
          t_move: float = 1.2, t_in: float = 0.6) -> m.Animation:
    """script/s03.md's `morph`: the connector draws itself; a copy of `a`'s outline rises along
    it and becomes `b`'s outline (gaining a side where `b` has one more); `b` then takes his
    glow and eye. The moving outline is one plain path brought in by a `FadeIn` at its own
    moment and moved by its points: a `ReplacementTransform` of a copy not yet in the scene
    brings the copy in as the play begins (ManimGX's `Scene._bring` defers only what an
    introducer brings in and a replacement's target), so the next generation's outline would
    stand in its place from the start of the line."""
    n = max(len(a.vertices()), len(b.vertices()))
    src = _outline_of(a, n)
    end = _outline_of(b, n).points
    return m.Succession(m.Create(conn, run_time=t_conn),
                        m.FadeIn(src, run_time=1 / 30),
                        src.animate(run_time=t_move).set_points(end),
                        b.appear(run_time=t_in),
                        m.FadeOut(src, run_time=1 / 30))


# `manimgx inspect` takes a line within 0.03 scene units of a glyph's box as running through it
# (its TOUCH margin is in scene units: 4 px at ROOM, 12 px at CLOSE, 22 px at width 2.6). The
# library's ruler and protractor set their figures 6 to 10 px from their own ticks, so in the
# narrow shots of § 3 the figures are moved clear (library_issues in the part's report).
CLEAR = 0.036


def clear_ruler(ruler: m.VGroup, *, shot: st.Shot | None = None) -> m.VGroup:
    """`dg.ruler` with its figures raised and its caption lowered `CLEAR` units clear of its
    line and ticks (they are set 8 and 10 px off)."""
    s = shot or st.shot()
    ruler[1].shift(m.UP * max(0.0, CLEAR - s.u(8)))
    ruler[2].shift(m.DOWN * max(0.0, CLEAR - s.u(10)))
    return ruler


def protractor_down(vertex: np.ndarray, radius: float, *, numerals: bool = True,
                    shot: st.Shot | None = None) -> m.VGroup:
    """The library's protractor turned to open downward from `vertex` (script/s03.md shot 4:
    over an Isosceles whose apex is up), its numerals turned upright again and moved `CLEAR`
    units clear of the ticks and the straight edge; `numerals=False` drops them (a needle
    longer than the radius runs through them)."""
    s = shot or st.shot()
    v = np.asarray(vertex, float)
    prot = dg.protractor(v, radius=radius, shot=s)
    prot.rotate(np.pi, about_point=v)
    nums = list(prot[1])
    if not numerals:
        prot.remove(prot[1])
        return prot
    for i, numeral in enumerate(nums):
        numeral.rotate(np.pi)
        d = numeral.get_center() - v
        d = d / max(float(np.linalg.norm(d)), 1e-9)
        numeral.shift(-d * max(0.0, CLEAR + 0.015 - s.u(6)))  # inward, off the ticks
        if i in (0, len(nums) - 1):                           # 0 and 180, off the straight edge
            numeral.shift(m.DOWN * max(0.0, CLEAR - s.u(8)))
    return prot


def _extreme(fig: fg.Figure, up: bool) -> np.ndarray:
    """The middle of a figure's highest (or lowest) corners: a vertex, or a level side's
    middle (an Isosceles' base, a Pentagon's floor)."""
    v = fig.vertices()
    y = float(np.max(v[:, 1]) if up else np.min(v[:, 1]))
    return v[np.abs(v[:, 1] - y) < 1e-3].mean(axis=0)


def link(a: fg.Figure, b: fg.Figure, *, gap: float = 0.1, dashed: bool = False) -> m.VMobject:
    """A family-tree connector drawn from `a` toward `b`: from just beyond `a`'s top (or
    bottom, when `b` lies below) to just short of `b`'s bottom (or top); `STONE`, 1.5 px,
    dashed for a generation that is not yet."""
    up = float(b.centroid()[1]) > float(a.centroid()[1])
    qa, qb = _extreme(a, up), _extreme(b, not up)
    u = (qb - qa) / max(float(np.linalg.norm(qb - qa)), 1e-9)
    s, e = qa + gap * u, qb - gap * u
    if dashed:
        return st.dashed(s, e)
    return dg.segment(s, e)


def spread_points(n: int, rect: tuple[float, float, float, float], *, gap: float,
                  avoid: tuple[tuple[np.ndarray, float], ...] = (), seed: int = 0
                  ) -> list[np.ndarray]:
    """n seeded points in a rectangle, at least `gap` apart and clear of the (point, radius)
    pairs in `avoid` (dart throwing)."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = rect
    out: list[np.ndarray] = []
    for _ in range(20000):
        if len(out) >= n:
            break
        q = p(rng.uniform(x0, x1), rng.uniform(y0, y1))
        if any(np.linalg.norm(q - o) < gap for o in out):
            continue
        if any(np.linalg.norm(q - c) < r for c, r in avoid):
            continue
        out.append(q)
    return out


# A motion's run time is planned when the call is written, from where the figure stands then;
# a second motion of the same figure later in one line is re-planned when it begins but kept
# to that run time (a walk planned from the wrong place crawls, or, planned to where it already
# stands, jumps). These give such a motion the run time of its true start.


def _wrap(a: float) -> float:
    return (a + np.pi) % (2 * np.pi) - np.pi


def turn_time(h0: float, h1: float) -> float:
    """The seconds a figure's turn from h0 to h1 takes (bible § 2.7: 90° a second, ≥ 0.4 s)."""
    d = abs(_wrap(h1 - h0))
    return 0.0 if d < 1e-4 else max(fg.MIN_TURN, d / fg.TURN)


def walk_time(start: np.ndarray, heading: float, target: np.ndarray, *, speed: float = fg.WALK,
              end_heading: float | None = None, turn: bool = True) -> tuple[float, float]:
    """The seconds `walk_to` takes from `start` facing `heading`, and the heading it ends in."""
    d = np.asarray(target, float) - np.asarray(start, float)
    D = float(np.hypot(d[0], d[1]))
    t, h = 0.0, float(heading)
    if D > 1e-6:
        if turn:
            h1 = float(np.arctan2(d[1], d[0]))
            t += turn_time(h, h1)
            h = h1
        t += D / speed + (0.3 if D >= 2.0 else 0.0)
    if end_heading is not None:
        t += turn_time(h, end_heading)
        h = float(end_heading)
    return t, h


def walk_from(fig: fg.Figure, start: np.ndarray, heading: float, target: np.ndarray, *,
              speed: float = fg.WALK, end_heading: float | None = None,
              **kw) -> m.Animation:
    """`fig.walk_to(target)` timed from `start` and `heading`, where an earlier cue of the same
    line leaves the figure."""
    anim = fig.walk_to(target, speed=speed, end_heading=end_heading, **kw)
    t, _ = walk_time(start, heading, target, speed=speed, end_heading=end_heading,
                     turn=kw.get("turn", True))
    anim.run_time = max(t, 1e-3)
    return anim


# ── S03A ────────────────────────────────────────────────────────────────────────────────


class S03A(FlatScene):
    """¶ 1 to ¶ 9 and the footnote: the ruler, the ladder, the Law of Nature, the slow rise of
    the Isosceles, a genuine birth, the certificates, the antecedents."""

    section = "s03"
    start_width = 2.6          # between CLOSE and DETAIL: the ruler's inches labeled every two
    start_center = (0.0, 0.0)

    def construct(self) -> None:
        self.part_open()           # card_flat; the § 3 card while s03.000 is read
        self.beat(0.5)             # the empty ground
        self.eleven_inches()
        self.ladder()
        self.law_of_nature()
        self.slow_rise()
        rare = self.genuine_birth()
        self.footnote(rare)
        self.antecedents()
        self.part_close()          # to the ground in 0.6 s; bed_plane/bed_iso fade over 2 s

    # ── shot 1: eleven inches (¶ 1, ¶ 2) ────────────────────────────────────────────────
    def eleven_inches(self) -> None:
        hexagon = fg.make("hexagon", heading=EAST).move_to(p(0.0, 0.15))
        x0, y_ruler = -0.5, -0.45
        ruler = clear_ruler(dg.ruler(p(x0, y_ruler), p(x0 + 12 / 11, y_ruler)))
        labels = ruler[1]
        # the drops stop just above the ruler's figures (a drop through "0" would cross it)
        top = float(labels.get_top()[1]) + CLEAR
        v = hexagon.vertices()
        west, east = v[3], v[0]
        drop_w = st.dashed(west, p(x0, top))
        drop_e = st.dashed(east, p(x0 + 1.0, top))
        self.bed("bed_plane")
        self.line("s03.001",
                  hexagon.appear(),
                  m.AnimationGroup(m.FadeIn(ruler, shift=0.15 * m.UP), m.Create(drop_w),
                                   m.Create(drop_e)),
                  cues=("The greatest length or breadth", "about eleven of your inches."))

        x12 = x0 + 12 / 11
        limit = st.dashed(p(x12, top), p(x12, 0.62))      # the maximum, which he does not reach
        self.line("s03.002",
                  m.Indicate(labels[-1], color=st.EDGE),   # the ruler's "12"
                  m.Create(limit),
                  cues=("Twelve inches", "a maximum."))

        woman = fg.Woman(heading=EAST).move_to(p(0.0, 0.15))  # her lustrous front at 11
        drop_w2 = st.dashed(woman.back(), p(x0, top))
        drop_e2 = st.dashed(woman.front(), p(x0 + 1.0, top))
        self.line("s03.003",
                  m.AnimationGroup(hexagon.vanish(), m.FadeOut(drop_w, drop_e, limit),
                                   woman.appear()),
                  m.AnimationGroup(m.Create(drop_w2), m.Create(drop_e2)),
                  cues=("Our Women", "Straight Lines."))

    # ── shot 2: the class ladder (¶ 3 to ¶ 6) ───────────────────────────────────────────
    def ladder(self) -> None:
        self.clear_shot()
        self.shot(p(-5.4, -1.8), st.ROOM)
        rank = [p(-7.2 + 1.8 * k, -2.4 + 0.6 * k) for k in range(9)]
        woman = fg.Woman(heading=NORTH).move_to(rank[0])
        self.add(woman)

        # s03.004: the Soldier, his two long sides, his half-inch base, his 2° 36′
        close = st.Shot(st.CLOSE)
        soldier = fg.make("soldier", heading=NORTH).move_to(rank[1])
        apex, bl, br = soldier.vertices()
        tick = st.Shot(9.6)  # ticks that read both at ROOM and after the zoom to CLOSE
        long_marks = m.VGroup(dg.equal_marks([apex, bl], shot=tick),
                              dg.equal_marks([apex, br], shot=tick))
        base_c = (bl + br) / 2
        base_ro = dg.readout("½ in", base_c + p(0.3, -0.12), shot=close)
        apex_mark = dg.angle_mark(apex, bl, br, radius=0.25, shot=close)
        apex_ro = dg.readout(deg(2.6), apex + p(0.32, 0.05), shot=close)
        self.line("s03.004",
                  soldier.appear(),
                  m.FadeIn(long_marks),
                  m.AnimationGroup(self.zoom(st.CLOSE, p(-5.4, -1.63), run_time=2.5),
                                   m.FadeIn(base_ro)),
                  m.FadeIn(apex_mark, apex_ro),
                  cues=("Our Soldiers", "each about eleven inches long,",
                        "(often not exceeding half an inch)", "a very sharp and formidable angle."),
                  breathe=False)

        # s03.005: the most degraded type, an eighth of an inch, 0° 39′; the frame widens
        ro_8th = dg.readout("⅛ in", base_c + p(0.3, -0.12), shot=close)
        ro_039 = dg.readout(deg(0.65), apex + p(0.32, 0.05), shot=close)
        self.line("s03.005",
                  m.Succession(m.AnimationGroup(soldier.angle_to(0.65, run_time=1.0),
                                                m.FadeOut(base_ro, apex_mark, apex_ro,
                                                          run_time=0.6)),
                               m.FadeIn(ro_8th, ro_039, run_time=0.6)),
                  m.AnimationGroup(self.zoom(st.ROOM, p(-6.3, -2.1), run_time=2.5),
                                   m.FadeOut(long_marks, ro_8th, ro_039, run_time=1.2)),
                  cues=("the most degraded type",
                        "hardly be distinguished from Straight Lines or Women;"),
                  breathe=False)

        # s03.006: the common soldier again, named Isosceles
        iso_marks = m.VGroup(dg.equal_marks([apex, bl]), dg.equal_marks([apex, br]))
        cap = st.text("Isosceles", 36, italic=True, color=st.STONE).move_to(p(-5.4, -2.75))
        self.line("s03.006",
                  m.AnimationGroup(soldier.angle_to(2.6, run_time=1.0), m.FadeIn(iso_marks),
                                   m.FadeIn(cap)),
                  m.FadeOut(iso_marks, cap),
                  cues=("being called Isosceles;", "the following pages."))

        # s03.007: the Middle Class. bed_plane's loud bars (60 to 68 s into its loop) fall on
        # this short line: the bed dips 6 dB under it (check_mix: 13.2 LU under the voice,
        # against 15), from the last words of s03.006 to the pause after it
        self.bed_gain("music", -6.0, ramp=1.5, at=self.time - 3.0)
        equilateral = fg.make("tradesman", heading=NORTH).move_to(rank[2])
        eq_marks = dg.equal_marks(equilateral.vertices())
        self.line("s03.007",
                  m.AnimationGroup(self.pan(p(-3.6, -1.2), run_time=2.0), equilateral.appear()),
                  m.FadeIn(eq_marks),
                  cues=("Our Middle Class", "Equal-sided Triangles."),
                  breathe=False)
        self.bed_gain("music", 0.0, ramp=2.0, at=self.time - 1.0)

        # s03.008: the Square appears, and as "to which class I myself belong" is said he steps
        # forward out of the line in his gold (one chain, so no later cue stops his fade-in)
        square = fg.character("square", heading=NORTH).move_to(rank[3])
        pentagon = fg.make("pentagon", heading=NORTH).move_to(rank[4])
        step = m.Succession(square.appear(run_time=0.6), m.Wait(0.55),
                            m.AnimationGroup(square.walk_to(p(-1.8, -0.1), speed=fg.STROLL),
                                             square.luster_to(1.25, run_time=0.8)))
        self.line("s03.008",
                  m.AnimationGroup(self.pan(p(-0.9, -0.3), run_time=2.0), step,
                                   m.FadeOut(eq_marks, run_time=1.0)),
                  pentagon.appear(),
                  cues=("are Squares", "Pentagons."),
                  breathe=False)

        # s03.009: the Nobility
        hexagon = fg.make("hexagon", heading=NORTH).move_to(rank[5])
        heptagon = fg.make("polygon:7", heading=NORTH).move_to(rank[6])
        octagon = fg.make("polygon:8", heading=NORTH).move_to(rank[6])
        dodecagon = fg.make("polygon:12", heading=NORTH).move_to(rank[7])
        self.line("s03.009",
                  m.AnimationGroup(self.pan(p(2.7, 0.9), run_time=2.5), square.luster_to(1.0)),
                  hexagon.appear(),
                  m.Succession(heptagon.appear(run_time=0.5),
                               m.ReplacementTransform(heptagon, octagon, run_time=1.2)),
                  dodecagon.appear(),
                  cues=("Next above these come the Nobility,", "Hexagons,",
                        "rising in the number of their sides", "Polygonal, or many-sided."),
                  breathe=False)

        # s03.010: sides past counting, a circle; the whole ladder. The Priest is made with his
        # luster of 1.2, so his glow rises as he and the 96-gon cross-fade. A `luster_to` on
        # "the Circular or Priestly order;" never showed on its words, because the zoom's
        # restroke of the Priest runs from his `appear` to the zoom's end and a look change
        # begun meanwhile waits; it landed in one frame as the camera stopped
        polys = [fg.make(f"polygon:{n}", heading=NORTH).move_to(rank[8]) for n in (24, 48, 96)]
        priest = fg.make("priest", heading=NORTH).move_to(rank[8]).set_luster(1.2)
        count_at = rank[8] + p(1.0, 0.0)
        counts = [dg.readout(str(n), count_at) for n in (24, 48, 96)]
        gaining = m.Succession(
            m.AnimationGroup(polys[0].appear(run_time=0.5), m.FadeIn(counts[0], run_time=0.5)),
            m.AnimationGroup(m.ReplacementTransform(polys[0], polys[1], run_time=0.9),
                             m.Succession(m.FadeOut(counts[0], run_time=0.45),
                                          m.FadeIn(counts[1], run_time=0.45))),
            m.AnimationGroup(m.ReplacementTransform(polys[1], polys[2], run_time=0.9),
                             m.Succession(m.FadeOut(counts[1], run_time=0.45),
                                          m.FadeIn(counts[2], run_time=0.45))))
        # the 96-gon and the circle cross-fade, so one ring and one eye show throughout (the
        # circle laid over the 96-gon at full strength doubled the slightly larger ring and
        # showed two eyes, and the 96-gon's cut then dimmed the ring in one frame). Brought in
        # by his own `appear`, the Priest is restroked with the zoom of the same line (a
        # replacement's target would not be: it was not in the scene when the zoom was made)
        becoming = m.AnimationGroup(priest.appear(run_time=1.2), polys[2].vanish(run_time=1.2))
        self.line("s03.010",
                  m.AnimationGroup(self.pan(p(6.3, 2.1), run_time=2.0), gaining),
                  m.AnimationGroup(becoming, m.FadeOut(counts[2], run_time=0.6)),
                  self.zoom(st.HOUSE, p(0.0, 0.2), run_time=2.4),
                  cues=("the number of the sides becomes so numerous,",
                        "cannot be distinguished from a circle,", "the highest class of all."),
                  breathe=False)

    # ── shot 3: the Law of Nature (¶ 7, ¶ 8) ────────────────────────────────────────────
    def law_of_nature(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.0), st.ROOM)
        x = -3.0
        father = fg.make("square", heading=NORTH).move_to(p(x, -3.0))
        son = fg.make("pentagon", heading=NORTH).move_to(p(x, -0.4))
        grandson = fg.make("hexagon", heading=NORTH).move_to(p(x, 2.2))
        conn1, conn2 = link(father, son), link(son, grandson)
        counts = [dg.readout(str(n), p(x + 0.95, f.centroid()[1]))
                  for n, f in ((4, father), (5, son), (6, grandson))]
        self.line("s03.011",
                  father.appear(),
                  morph(father, son, conn1),
                  morph(son, grandson, conn2),
                  m.FadeIn(*counts),
                  cues=("It is a Law of Nature",
                        "a male child shall have one more side than his father,",
                        "each generation shall rise", "development and nobility."))

        hot = st.shot().sw(3.0)
        next_gen = fg.make("polygon:7", heading=NORTH).move_to(p(x, 4.0)).hypothetical()
        conn3 = link(grandson, next_gen, dashed=True)
        self.line("s03.012",
                  m.ShowPassingFlash(conn1.copy().set_stroke(st.EDGE, width=hot), time_width=0.5),
                  m.ShowPassingFlash(conn2.copy().set_stroke(st.EDGE, width=hot), time_width=0.5),
                  m.AnimationGroup(m.Create(conn3), m.FadeIn(next_gen)),
                  cues=("the son of a Square is a Pentagon;", "the son of a Pentagon, a Hexagon;",
                        "and so on."))

        # s03.013: the tree steps aside; a Tradesman's two sons, one a Square and one still a
        # Triangle; a Soldier father whose sides are not all equal
        tree = m.Group(father, son, grandson, conn1, conn2, conn3, next_gen, *counts)
        t_father = fg.make("tradesman", heading=NORTH).move_to(p(-0.6, -2.6))
        t_son_sq = fg.make("square", heading=NORTH).move_to(p(-1.5, 0.0))
        t_son_tri = fg.make("tradesman", heading=NORTH).move_to(p(0.3, 0.0))
        conn_a, conn_b = link(t_father, t_son_sq), link(t_father, t_son_tri)
        s_father = fg.make("soldier", heading=NORTH).move_to(p(3.6, -2.6))
        sa, sbl, sbr = s_father.vertices()
        not_all = m.VGroup(dg.equal_marks([sa, sbl]), dg.equal_marks([sa, sbr]),
                           dg.equal_marks([sbl, sbr], count=2))
        self.bed("bed_iso")
        self.line("s03.013",
                  m.AnimationGroup(tree.animate(run_time=1.5).scale(0.8).move_to(p(-5.0, 0.2)),
                                   m.Succession(t_father.appear(),
                                                m.AnimationGroup(morph(t_father, t_son_sq, conn_a),
                                                                 morph(t_father, t_son_tri, conn_b)))),
                  s_father.appear(),
                  m.FadeIn(not_all),
                  cues=("But this rule applies not always to the Tradesmen,",
                        "still less often to the Soldiers,",
                        "since they have not all their sides equal."))

        # s03.014: the son of an Isosceles remains Isosceles still
        s_son = fg.make("soldier", heading=NORTH).move_to(p(3.6, 0.0))
        conn_s = link(s_father, s_son)
        s2a, s2bl, s2br = s_son.vertices()
        son_marks = m.VGroup(dg.equal_marks([s2a, s2bl]), dg.equal_marks([s2a, s2br]))
        self.line("s03.014",
                  morph(s_father, s_son, conn_s),
                  m.FadeIn(son_marks),
                  m.AnimationGroup(glint(s_father), glint(s_son)),
                  cues=("the Law of Nature does not hold;", "(i.e. a Triangle with two sides equal)",
                        "remains Isosceles still."))

    # ── shot 4: the slow rise of the Isosceles (¶ 8) ────────────────────────────────────
    def slow_rise(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.1), st.CLOSE)
        iso = fg.Isosceles(2.6, side=1.0, heading=NORTH)
        self.add(iso)
        apex = iso.vertices()[0]
        prot = protractor_down(apex, 1.25)   # wide enough that no numeral meets the needle
        ro_at = apex + p(-0.62, 0.26)
        apex_ro = dg.readout(deg(2.6), ro_at)
        goal = fg.make("tradesman", R=1 / np.sqrt(3), heading=NORTH)
        goal.shift(apex - goal.vertices()[0])
        goal = goal.hypothetical()           # the 60° he may never reach, its apex on his
        self.line("s03.015",
                  m.AnimationGroup(m.FadeIn(prot), m.FadeIn(apex_ro)),
                  m.Create(goal),
                  cues=("all hope is not shut out,", "his posterity may ultimately rise"))

        campaigns = dg.tally(6, p(1.55, 0.92))
        labors = dg.tally(6, p(1.55, 0.52))
        ro_4 = dg.readout(deg(4.0), ro_at)
        self.line("s03.016",
                  m.LaggedStart(*(m.FadeIn(mk) for mk in campaigns), lag_ratio=0.5),
                  m.LaggedStart(*(m.FadeIn(mk) for mk in labors), lag_ratio=0.5),
                  m.Succession(m.AnimationGroup(m.FadeOut(apex_ro, run_time=0.5),
                                                iso.angle_to(4.0, side=0.97, run_time=1.5)),
                               m.FadeIn(ro_4, run_time=0.6)),
                  cues=("a long series of military successes,", "diligent and skillful labors,",
                        "a slight increase of their third side or base,"))

        # s03.017: intermarriages under a presiding Priest; generation by generation the
        # child's angle opens toward the dashed Equilateral
        room = st.Shot(st.ROOM)
        meet = p(0.0, 0.6)
        priest = fg.make("priest").move_to(p(-4.6, 2.4))
        d = meet - priest.centroid()
        priest = fg.make("priest", heading=float(np.arctan2(d[1], d[0]))).move_to(p(-4.6, 2.4))
        daughter = fg.Woman(heading=WEST).move_to(p(3.0, 0.6))
        child = fg.Isosceles(10.0, heading=NORTH).move_to(p(0.0, -1.3))
        c_apex = child.vertices()[0]
        goal_copy = fg.make("tradesman", R=1 / np.sqrt(3), heading=NORTH)
        goal_copy.shift(c_apex - goal_copy.vertices()[0])
        goal_copy = goal_copy.hypothetical()
        goal_copy.dim(0.5)
        ro_10 = dg.readout(deg(10.0), p(1.3, -1.05), shot=room)
        ro_35 = dg.readout(deg(35.0), p(1.3, -1.05), shot=room)
        self.line("s03.017",
                  m.AnimationGroup(self.zoom(st.ROOM, p(0.0, 0.0), run_time=2.5),
                                   priest.appear(), daughter.appear(),
                                   m.FadeOut(*campaigns, *labors, prot, ro_4, goal)),
                  m.AnimationGroup(iso.walk_to(p(-0.9, 0.6), end_heading=EAST),
                                   daughter.walk_to(p(0.9, 0.6), sway="tick")),
                  m.AnimationGroup(child.appear(), m.FadeIn(goal_copy), m.FadeIn(ro_10)),
                  m.Succession(m.FadeOut(ro_10, run_time=0.4),
                               child.angle_to(20.0, run_time=0.8),
                               child.angle_to(35.0, run_time=0.8),
                               m.AnimationGroup(m.FadeIn(ro_35, run_time=0.5),
                                                goal_copy.look_to(dim=0.0, run_time=0.5))),
                  cues=("Intermarriages (arranged by the Priests)", "the sons and daughters",
                        "result in an offspring", "the type of the Equal-sided Triangle."),
                  breathe=False)

    # ── shot 5: a genuine birth (¶ 9) ───────────────────────────────────────────────────
    def genuine_birth(self) -> fg.Figure:
        self.clear_shot()
        self.shot(p(0.0, 0.0), st.STREET)
        rare_at = p(2.2, 0.8)
        pts = spread_points(60, (-13.4, -7.2, 13.4, 7.2), gap=1.6, avoid=((rare_at, 2.0),),
                            seed=303)
        rng = np.random.default_rng(304)
        births = [fg.Isosceles(2.6, side=0.35, heading=float(rng.uniform(-np.pi, np.pi)),
                               lite=True).move_to(q) for q in pts]
        order = rng.permutation(len(births))
        rare = fg.make("tradesman", R=0.2, heading=NORTH).move_to(rare_at)
        self.line("s03.018",
                  m.LaggedStart(*(births[i].appear(run_time=0.5) for i in order),
                                lag_ratio=0.05),
                  m.AnimationGroup(rare.appear(), flash(rare_at, radius=0.4, length=0.35)),
                  cues=("the vast number of Isosceles births—is",
                        "a genuine and certifiable Equal-sided Triangle"))
        self._births = births
        return rare

    # ── shot 6: the footnote, read at its anchor ────────────────────────────────────────
    def footnote(self, rare: fg.Figure) -> None:
        births = self._births
        # "A note:": the births fade, the frame closes in, the newborn grows to a man
        self.line("s03.020a",
                  m.AnimationGroup(*(b.vanish() for b in births)),
                  self.zoom(st.ROOM, p(0.0, 0.5), run_time=2.0),
                  rare.grow(2.5, run_time=2.0))

        cert = cards.certificate().move_to(p(3.5, 1.3))   # a blank document beside him
        self.line("s03.020b", m.FadeIn(cert), cues=("“What need of a certificate?”",))

        self.line("s03.020c")

        sq_son = fg.make("square", heading=NORTH).move_to(p(2.2, 2.6))
        conn_up = link(rare, sq_son)
        self.line("s03.020d",
                  morph(rare, sq_son, conn_up, t_conn=0.5, t_move=1.0, t_in=0.5),
                  m.Succession(m.Wait(1.1), m.FadeIn(dg.equal_marks(sq_son.vertices()),
                                                     run_time=0.8)),
                  m.FadeIn(dg.equal_marks(rare.vertices())),
                  cues=("a Square Son", "a certificate from Nature herself,",
                        "the Equal-sidedness of the Father?”"))

        lady_at, unc_at = p(0.9, -0.6), p(-0.6, 0.6)
        toward = unc_at - lady_at
        lady = fg.Woman(heading=float(np.arctan2(toward[1], toward[0]))).move_to(lady_at)
        uncertified = fg.make("tradesman", heading=NORTH).move_to(unc_at)
        self.line("s03.020e",
                  m.AnimationGroup(lady.appear(), uncertified.appear()),
                  lady.face(rare),          # from him to the certified Father
                  cues=("no Lady of any position", "an uncertified Triangle."))

        irr = fg.Irregular.perturbed(3, jitter=0.06, angle_jitter=4, seed=31).move_to(p(-3.2, -1.7))
        sq_child = fg.make("square", heading=NORTH).move_to(p(-3.2, 0.4))
        g1 = fg.Irregular.perturbed(4, jitter=0.12, seed=32).move_to(p(-4.1, 2.4))
        g2 = fg.Irregular.perturbed(3, jitter=0.12, seed=33).move_to(p(-2.3, 2.4))
        c1, c2, c3 = link(irr, sq_child), link(sq_child, g1), link(sq_child, g2)
        pent_ghost = fg.make("pentagon", heading=NORTH).move_to(g1.centroid()).hypothetical()
        self.line("s03.020f",
                  m.AnimationGroup(lady.vanish(), uncertified.vanish(), sq_child.appear()),
                  m.AnimationGroup(irr.appear(), m.Create(c1)),
                  m.AnimationGroup(m.Create(c2), m.Create(c3), g1.appear(), g2.appear()),
                  m.Succession(m.FadeIn(pent_ghost), m.FadeOut(pent_ghost)),
                  glint(g2),
                  cues=("Square offspring", "a slightly Irregular Triangle:", "visited on the third;",
                        "fails to attain the Pentagonal rank,", "relapses to the Triangular."))

    # ── shot 6b: its antecedents (¶ 9) ──────────────────────────────────────────────────
    def antecedents(self) -> None:
        self.clear_shot()
        self.shot(p(2.2, -1.6), st.ROOM)
        x = 2.2
        infant = fg.make("tradesman", R=0.2, heading=NORTH).move_to(p(x, 0.8))
        self.add(infant)
        angles = (52.0, 44.0, 36.0, 28.0, 20.0, 12.0, 6.0, 2.6)
        anc = [fg.Isosceles(a, side=0.6, heading=NORTH).move_to(p(x, 0.8 - 1.15 * (g + 1)))
               for g, a in enumerate(angles)]
        conns = [link(infant, anc[0], gap=0.08)] + [link(anc[g], anc[g + 1], gap=0.08)
                                                    for g in range(7)]
        ros = [dg.readout(deg(a), p(x + 1.08, f.centroid()[1])) for a, f in zip(angles, anc)]
        self.line("s03.019b",
                  m.LaggedStart(*(m.AnimationGroup(m.Create(conns[g]),
                                                   anc[g].appear(run_time=0.5), m.FadeIn(ros[g]))
                                  for g in range(8)), lag_ratio=0.35),
                  self.pan(p(x, -5.6), run_time=3.0),
                  m.LaggedStart(*(m.Indicate(r, scale_factor=1.2, color=st.EYE)
                                  for r in reversed(ros)), lag_ratio=0.25),
                  self.pan(p(x, -0.5), run_time=3.5),   # the frame's foot between two readouts
                  cues=("Such a birth requires, as its antecedents,",
                        "carefully arranged intermarriages,", "frugality and self-control",
                        "continuous development"),
                  breathe=False)


# ── S03B ────────────────────────────────────────────────────────────────────────────────


class Gauge(m.VGroup):
    """`dg.gauge` (script/s03.md LR3; scene code by docs/library.md § 19): a vertical `STONE`
    scale (1.5 px) with five ticks on its left, a small filled `EDGE` pointer on its right, and
    its caption in italic 36 `STONE` beneath. `point_to(v)` moves the pointer to `v` in [0, 1]
    (a pure tween of the pointer alone). Its segments are styled, so zooms restroke them."""

    def __init__(self, at: np.ndarray, *, height: float = 5.0, label: str = "",
                 value: float = 0.0) -> None:
        super().__init__()
        x, y = float(at[0]), float(at[1])
        self.lo, self.hi = p(x, y - height / 2), p(x, y + height / 2)
        scale = dg.segment(self.lo, self.hi)
        ticks = m.VGroup(*(dg.segment(p(x - 0.16, y - height / 2 + k * height / 4),
                                      p(x, y - height / 2 + k * height / 4))
                           for k in range(5)))
        self.pointer = m.Polygon(p(0.0, 0.0), p(0.26, 0.13), p(0.26, -0.13))
        self.pointer.set_fill(st.EDGE, opacity=1.0).set_stroke(width=0, opacity=0.0)
        self.pointer.set_z_index(st.Z.OVER)
        caption = st.text(label, 36, italic=True, color=st.STONE)
        caption.move_to(self.lo + p(0.0, -0.4))
        self.add(scale, ticks, self.pointer, caption)
        self.pointer.move_to(self._at(value))

    def _at(self, value: float) -> np.ndarray:
        # the pointer's box center: its tip 0.06 u right of the scale
        return self.lo + float(value) * (self.hi - self.lo) + p(0.06 + 0.13, 0.0)

    def point_to(self, value: float, *, run_time: float = 1.0) -> m.Animation:
        """The pointer to `value` (0 at the foot, 1 at the head)."""
        return self.pointer.animate(run_time=run_time).move_to(self._at(value))


def unit(v: np.ndarray) -> np.ndarray:
    """v made one unit long."""
    return v / max(float(np.linalg.norm(v)), 1e-9)


class S03B(FlatScene):
    """¶ 10 to ¶ 14: the birth in the workmen's cottage and the Board; the child led away; the
    useful barrier; the Law of Compensation; the Constitution; the press, the hospital, the
    two led away; how every rebellion ends."""

    section = "s03"
    start_width = st.STREET
    start_center = (-612.0, -324.0)

    def construct(self) -> None:
        # the workmen's district: the parents' cottage, an ordinary lot drawn over the plan's
        # own outline of it, and the adoptive father's house across the cross street
        self.town = world.TOWN.build((-690, -350, -510, -250), detail="plan")
        self.cottage = world.House(p(-612.0, -328.0))
        self.adopter_house = world.House(p(-594.0, -312.0))
        newborn = self.birth()
        self.board(newborn)
        self.taken_away()
        self.barrier()
        self.compensation()
        self.constitution()
        self.press_and_hospital()
        self.how_it_ends()
        self.part_close()          # the section's last part: to black in 1.0 s

    # ── shot 7: the birth (¶ 10: s03.021) ───────────────────────────────────────────────
    def birth(self) -> fg.Figure:
        home = p(-612.0, -328.0)
        father = fg.make("workman", heading=EAST).move_to(p(-613.3, -328.4))
        mother = fg.Woman(heading=WEST).move_to(p(-610.7, -328.3))
        spots = world.TOWN.street_points((-626.0, -332.0, -598.0, -316.0), 10, seed=31,
                                         spacing=2.5)
        rng = np.random.default_rng(32)
        kinds = rng.choice(["workman", "soldier", "workman", "tradesman"], size=len(spots))
        neighbors = [fg.make(str(k), heading=h, lite=True).move_to(q)
                     for (q, h), k in zip(spots, kinds)]
        neighbors.sort(key=lambda f: float(np.linalg.norm(f.centroid() - home)))
        self.add(self.town, self.cottage, self.adopter_house, father, mother, *neighbors)
        self.part_open()           # 0.6 s from the bare ground into the cottage street
        self.beat(1.0)             # the parents either side of an empty place

        nb_at = p(-612.0, -328.6)
        newborn = fg.make("tradesman", R=0.15, heading=NORTH).move_to(nb_at)
        # the news goes out over the quarter: rings stroked for the middle of the zoom
        news = dg.rings(home, count=3, r0=0.3, r1=45.0, run_time=2.0, gap=0.8, opacity=0.25,
                        px=2.5, shot=st.Shot(55.0))

        def draw_back(parent: fg.Figure, corner: np.ndarray, h0: float) -> m.Animation:
            # a glide backward into the corner, facing on, then a turn to the child: walked
            # head first they would stand facing the south wall, turned from him, when the
            # frame widens again at the end of s03.022
            d = newborn.centroid() - corner
            h1 = float(np.arctan2(d[1], d[0]))
            glide = (parent.walk_to(corner, turn=False, sway=None)
                     if isinstance(parent, fg.Woman) else parent.walk_to(corner, turn=False))
            look = parent.face(newborn.centroid())
            look.run_time = max(turn_time(h0, h1), fg.MIN_TURN)
            return m.Succession(glide, look)

        self.bed("bed_home")
        self.line("s03.021",
                  m.AnimationGroup(newborn.appear(), flash(nb_at, radius=0.3, length=0.25)),
                  m.LaggedStart(*(n.speak() for n in neighbors), lag_ratio=0.12),
                  # the parents draw back into the room's southern corners while the frame
                  # is wide, so the close shot of the examination does not show them
                  m.AnimationGroup(self.zoom(100.0, p(-612.0, -326.0), run_time=3.5), news,
                                   draw_back(father, p(-613.4, -330.1), EAST),
                                   draw_back(mother, p(-610.6, -330.1), WEST)),
                  cues=("a True Equilateral Triangle", "the subject of rejoicing", "in our country"),
                  breathe=False)
        return newborn

    # ── shot 8: the Board (¶ 10: s03.022) ───────────────────────────────────────────────
    def board(self, newborn: fg.Figure) -> None:
        self.shot(p(-611.6, -328.0), st.CLOSE)   # the same place; room east for the seal
        nb = newborn.centroid()
        door = self.cottage.door("men")
        out = unit(self.cottage.outside("men") - door)
        facing_in = float(np.arctan2(-out[1], -out[0]))
        # three members waiting in file outside the Men's door come in to stand round him on
        # his northern side (1.25 u, bearings 30°, 90°, 150°: their walks keep 1.2 u apart).
        # The first two turn at y −327.25, where a member's top corner stays 0.1 u inside the
        # frame's top edge (y −326.65 at CLOSE); turning at y −326.4, the Hexagon walked out
        # of the picture and back. The Hexagon turns at x −612.4, so his walk to his place
        # passes 0.17 u clear of the top "60°" readout, which fades in as he goes by (turning
        # at x −612.9, he came within 0.08 u of it)
        members = [fg.make(k, heading=facing_in).move_to(door + d * out)
                   for k, d in (("hexagon", 0.9), ("polygon:8", 2.1), ("polygon:10", 3.3))]
        places = [nb + 1.25 * p(np.cos(a), np.sin(a)) for a in (np.pi / 6, np.pi / 2, 5 * np.pi / 6)]
        vias = ([p(-612.4, -327.25)], [p(-613.0, -327.25)], [])
        self.add(*members)

        def come_in(b: fg.Figure, via: list[np.ndarray], q: np.ndarray) -> m.Animation:
            walk = b.walk([door, *via, q], speed=1.4)
            last = q - (via[-1] if via else door)
            face = b.face(nb)        # timed for the turn it makes at his place, not at the door
            face.run_time = max(turn_time(float(np.arctan2(last[1], last[0])),
                                          float(np.arctan2(*(nb - q)[1::-1]))), fg.MIN_TURN)
            return m.Succession(walk, face)

        entering = m.AnimationGroup(*(
            m.Succession(m.Wait(1.4 * i), come_in(b, via, q))
            for i, (b, via, q) in enumerate(zip(members, vias, places))))
        # the Board's instruments: an angle mark at each corner, its "60°" set outside it
        v = newborn.vertices()
        instruments = []
        for i in range(3):
            u = unit(v[i] - nb)
            instruments.append(m.VGroup(dg.angle_mark(v[i], v[(i + 1) % 3], v[(i + 2) % 3],
                                                      radius=0.05),
                                        dg.readout("60°", v[i] + 0.24 * u)))
        cert = cards.certificate("Regular", width=0.8).move_to(p(-609.85, -328.4))
        # the class he is admitted to: six grown Equilaterals round the cottage, facing him
        six = []
        for k in range(6):
            q = p(-612.0, -328.0) + 4.2 * p(np.cos(k * np.pi / 3), np.sin(k * np.pi / 3))
            d = nb - q
            six.append(fg.make("tradesman", heading=float(np.arctan2(d[1], d[0]))).move_to(q))
        self.line("s03.022",
                  entering,
                  m.LaggedStart(*(m.FadeIn(g) for g in instruments), lag_ratio=0.3),
                  m.AnimationGroup(m.FadeIn(cert), sfx.effect("stamp")),
                  # the examination's marks and seal go as the frame widens (seen from the
                  # wider frame their figures would shrink to 12 px)
                  m.AnimationGroup(self.zoom(16.5, p(-612.0, -328.0), run_time=3.0),
                                   m.FadeOut(*instruments, cert, run_time=1.2),
                                   m.LaggedStart(*(e.appear() for e in six), lag_ratio=0.12)),
                  cues=("a strict examination", "the infant,", "Regular,",
                        "admitted into the class of Equilaterals."),
                  breathe=False)

    # ── shot 9: taken from his parents (¶ 10: s03.023a to s03.023c) ─────────────────────
    def taken_away(self) -> None:
        house = self.adopter_house
        self.clear_shot(self.town, self.cottage, house)
        self.shot(p(-603.0, -317.8), st.STREET)
        father = fg.make("workman", heading=EAST).move_to(p(-608.5, -320.6))
        mother = fg.Woman(heading=EAST).move_to(p(-606.0, -319.5))   # the northern half
        infant = fg.make("tradesman", R=0.15, heading=EAST).move_to(p(-607.2, -320.2))
        adopter = fg.make("tradesman", heading=WEST).move_to(p(-603.5, -320.4))
        self.add(father, mother, infant, adopter)
        self.follow(adopter, lag=0.5, deadzone=0.3)
        self.line("s03.023a",
                  m.AnimationGroup(mother.swaying("tick"),          # a Woman in public sways
                                   adopter.walk_to(p(-605.6, -320.4)),
                                   father.eye_to(0.75, run_time=1.5),
                                   mother.eye_to(0.75, run_time=1.5)),
                  m.AnimationGroup(walk_from(adopter, p(-605.6, -320.4), WEST, p(-604.2, -319.2)),
                                   m.Succession(m.Wait(1.0),
                                                infant.walk_to(p(-605.0, -319.9), speed=1.3))),
                  cues=("immediately taken from his proud yet sorrowing parents",
                        "adopted by some childless Equilateral,"))

        boundary = st.dashed(p(-605.5, -318.6), p(-600.5, -318.6))
        self.line("s03.023b",
                  adopter.speak(),                                   # the oath
                  m.AnimationGroup(adopter.walk_to(p(-603.0, -315.0)),
                                   infant.walk_to(p(-603.3, -316.0))),
                  m.Create(boundary),
                  cues=("bound by oath", "enter his former home", "look upon his relations again,"))

        a_walk = adopter.walk([house.outside("men"), house.door("men"), p(-594.8, -312.4)],
                              speed=1.3)
        i_walk = infant.walk([house.outside("men"), house.door("men"), p(-596.0, -312.8)],
                             speed=1.3)
        t_walks = max(float(a_walk.run_time), 0.8 + float(i_walk.run_time))
        # the relapse feared: a ghost of the child between his parents narrows to their level
        echo = fg.make("tradesman", R=0.15, heading=EAST).move_to(p(-607.2, -320.2)).hypothetical()
        ec = echo.centroid()
        needle = [ec + p(0.15, 0.0), ec + p(-0.075, 0.0237), ec + p(-0.075, -0.0237)]   # 12°
        self.line("s03.023c",
                  m.Succession(m.AnimationGroup(a_walk, m.Succession(m.Wait(0.8), i_walk)),
                               house.shut("men")),
                  m.Succession(m.FadeIn(echo), echo.reshape(needle, run_time=1.0),
                               m.FadeOut(echo)),
                  cues=("for fear lest", "by force of unconscious imitation,"),
                  pause=0)
        self.sting("door_soft", at=self.time_of("s03.023c", "for fear lest") + t_walks)
        self.unfollow()
        self.beat(1.2)             # the paragraph's pause, on the shut door

    # ── shot 10: a useful barrier (¶ 11: s03.024, s03.025) ──────────────────────────────
    def barrier(self) -> None:
        self.clear_shot(self.town)
        self.shot(p(-600.0, -300.0), st.TOWN)
        rng = np.random.default_rng(25)
        spots = world.TOWN.street_points((-678.0, -344.0, -522.0, -325.5), 39, seed=24,
                                         spacing=2.5)
        south = [fg.make(str(rng.choice(["workman", "soldier"])), heading=h, lite=True).move_to(q)
                 for q, h in spots]
        line_pts = [p(-624.0 + 12.0 * k, -320.0) for k in range(5)]
        # each 3.4 to 4.2 u south of its place, but not in a row: set 3.5 u straight south,
        # the five stood in a parade line 12 u apart from the cut, and the one among them who
        # "emerges" did not read as one figure of the crowd
        starts = [p(-1.4, -3.6), p(1.1, -3.2), p(-1.0, -3.9), p(1.3, -4.0), p(-1.2, -3.3)]
        one = fg.Isosceles(4.0, side=1.0, heading=NORTH).move_to(line_pts[2] + starts[2])
        others = [fg.make("tradesman", heading=NORTH).move_to(q + starts[k])
                  for k, q in enumerate(line_pts) if k != 2]
        promoted = [*others[:2], one, *others[2:]]
        north_spots = world.TOWN.street_points((-678.0, -288.0, -522.0, -258.0), 15, seed=26,
                                               spacing=3.0)
        north_kinds = list(rng.permutation(["pentagon", "hexagon"] * 6 + ["priest"] * 3))
        north = [fg.make(str(k), heading=h, lite=True).move_to(q)
                 for (q, h), k in zip(north_spots, north_kinds)]
        north_h0 = [h for _, h in north_spots]
        near = [f for f in south if np.linalg.norm(f.centroid() - one.centroid()) < 32.0]
        near.sort(key=lambda f: float(np.linalg.norm(f.centroid() - one.centroid())))
        self.add(*south, one, *others, *north)
        self.line("s03.024",
                  one.angle_to(60.0, side=0.866, pivot="centroid", run_time=2.0),   # he widens
                  m.LaggedStart(*(f.face(one) for f in near), lag_ratio=0.03),
                  # the gleam: the script's radius 1.5 is 18 px at TOWN width; 3 u reads
                  m.AnimationGroup(one.luster_to(1.4),
                                   flash(one.centroid(), radius=3.0, length=2.0)),
                  m.LaggedStart(*(f.face(one) for f in north), lag_ratio=0.05),
                  cues=("The occasional emergence of an Isosceles",
                        "welcomed not only by the poor serfs themselves,",
                        "a gleam of light and hope", "but also by the Aristocracy at large;"))

        self.line("s03.025",
                  m.LaggedStart(*(e.walk_to(q, end_heading=SOUTH) for e, q in zip(promoted, line_pts)),
                                lag_ratio=0.1),
                  m.LaggedStart(*(f.turn_to(h) for f, h in zip(north, north_h0)), lag_ratio=0.05),
                  # the mass in the south drifts north and comes to rest against the five
                  m.AnimationGroup(*(f.animate(run_time=4.0, rate_func=m.smooth).shift(3.6 * m.UP)
                                     for f in south)),
                  cues=("these rare phenomena,", "vulgarize their own privileges,",
                        "a most useful barrier against revolution from below."))

    # ── shot 11: the Law of Compensation (¶ 12: s03.026 to s03.030) ─────────────────────
    def compensation(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.0), st.ROOM)
        # a counterfactual: the rabble and its leaders are imagined; the Circles are real
        rng = np.random.default_rng(26)
        mass = [fg.make("soldier", heading=NORTH)
                .move_to(p(-4.4 + 0.8 * i + rng.uniform(-0.12, 0.12), y + rng.uniform(-0.08, 0.08)))
                .hypothetical()
                for y in (-3.0, -1.85) for i in range(12)]
        leaders = [fg.make("workman", heading=NORTH).move_to(p(x, -0.55)).hypothetical()
                   for x in (-2.4, 0.0, 2.4)]
        circles = [fg.make("priest", heading=SOUTH).move_to(p(x, 3.0))
                   for x in (-3.6, -1.2, 1.2, 3.6)]
        self.line("s03.026",
                  m.AnimationGroup(m.LaggedStart(*(m.FadeIn(g) for g in [*mass, *leaders]),
                                                 lag_ratio=0.02),
                                   *(c.appear() for c in circles)),
                  # the leaders kindle, still dashed (the whole figure is tweened: a tween of a
                  # member alone would bring it into the scene as the play begins). Full
                  # EDGE: at the script's 0.6 a 1.5 px dash is as bright as STONE, and the
                  # kindling did not show. (The hidden eye's stroke has no width: it stays
                  # unseen.)
                  m.LaggedStart(*(ld.animate.set_stroke(st.EDGE, opacity=1.0) for ld in leaders),
                                lag_ratio=0.3),
                  m.AnimationGroup(*(g.animate(run_time=2.5).shift(2.0 * m.UP)
                                     for g in [*mass, *leaders])),
                  m.FadeOut(*mass, *leaders, run_time=1.5),         # it never reaches them
                  cues=("Had the acute-angled rabble been all,", "they might have found leaders",
                        "their superior numbers and strength",
                        "too much even for the wisdom of the Circles."))

        # two gauges coupled to the angle: intelligence t, penetration 1 − t, 2.6° + 57.4° t
        self.clear_shot()
        self.shot(p(0.0, 0.0), st.ROOM)
        # at the script's x ±5.0 the captions ended 0.2 u inside the frame's edges after
        # s03.030's push in to width 12; at ±4.6 they keep half a unit
        gi = Gauge(p(-4.6, 0.5), label="intelligence", value=0.0)
        gp = Gauge(p(4.6, 0.5), label="penetration", value=1.0)
        iso = fg.Isosceles(2.6, side=3.6, heading=NORTH).move_to(p(0.0, -0.4))
        apex = iso.vertices()[0]
        prot = protractor_down(apex, 0.9, numerals=False)
        ro_at = apex + p(1.15, 0.42)
        ro = dg.readout(deg(2.6), ro_at)
        self.add(gi, gp, iso, prot, ro)
        c30 = np.cos(np.pi / 6)
        v60 = [apex, apex + 3.6 * p(-0.5, -c30), apex + 3.6 * p(0.5, -c30)]
        marks60 = dg.equal_marks(v60)
        ro60 = dg.readout("60°", ro_at)
        self.line("s03.027",
                  m.AnimationGroup(m.FadeOut(ro), gi.point_to(0.5, run_time=3.0),
                                   gp.point_to(0.5, run_time=3.0), iso.angle_to(31.3, run_time=3.0)),
                  m.AnimationGroup(gi.point_to(1.0, run_time=3.0), gp.point_to(0.0, run_time=3.0),
                                   iso.angle_to(60.0, run_time=3.0)),
                  m.AnimationGroup(m.FadeIn(ro60), m.FadeIn(marks60)),
                  cues=("in proportion as the working-classes increase in intelligence,",
                        "their acute angle (which makes them physically terrible)",
                        "the harmless angle of the Equilateral Triangle."))

        ro_1 = dg.readout(deg(1.0), ro_at)
        self.line("s03.028",
                  m.Succession(m.AnimationGroup(m.FadeOut(ro60, marks60),
                                                gi.point_to(0.02, run_time=2.5),
                                                gp.point_to(0.98, run_time=2.5),
                                                iso.angle_to(1.0, run_time=2.5)),
                               m.FadeIn(ro_1)),
                  cues=("the most brutal and formidable",))  # the sneer gets no picture

        ro_43 = dg.readout(deg(42.8), ro_at)
        self.line("s03.029",
                  m.AnimationGroup(m.FadeOut(ro_1), gi.point_to(0.7, run_time=2.5),
                                   iso.angle_to(42.8, run_time=2.5)),
                  m.AnimationGroup(gp.point_to(0.3, run_time=2.0), m.FadeIn(ro_43)),
                  cues=("as they wax in the mental ability",
                        "so do they wane in the power of penetration itself."))

        self.bed("bed_circles")
        self.line("s03.030", self.zoom(12.0, p(0.0, 0.2), run_time=3.0),   # holds on what he praises
                  cues=("How admirable",), breathe=False)

    # ── shot 12: the Constitution (¶ 13: s03.031, s03.032) ──────────────────────────────
    def constitution(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.2), st.ROOM)
        con = dg.constitution(width=9.0, center=p(0.0, 2.9))
        polys = [fg.make(f"polygon:{n}", heading=NORTH).move_to(p(x, 0.9))
                 for n, x in ((6, -1.8), (8, 0.0), (10, 1.8))]
        mids = [fg.make(k, heading=NORTH).move_to(p(x, -0.4))
                for k, x in (("square", -2.7), ("pentagon", -0.9), ("square", 0.9),
                             ("pentagon", 2.7))]
        trades = [fg.make("tradesman", heading=NORTH).move_to(p(x, -1.6))
                  for x in (-3.6, -1.8, 0.0, 1.8, 3.6)]
        rng = np.random.default_rng(31)
        homes = [-5.6 + 1.4 * i for i in range(9)]
        bottom = [fg.make(str(rng.choice(["soldier", "workman"])),
                          heading=float(NORTH + rng.uniform(-0.7, 0.7))).move_to(p(x, -2.9))
                  for x in homes]
        self.line("s03.031",
                  m.LaggedStart(*(f.appear(run_time=0.5) for f in [*bottom, *trades, *mids, *polys]),
                                lag_ratio=0.05),
                  m.LaggedStart(*(m.Succession(c.appear(), c.luster_to(1.2)) for c in con.pillars),
                                lag_ratio=0.15),
                  m.AnimationGroup(m.Create(con.beam), m.Write(con.label)),
                  cues=("the natural fitness", "the divine origin",
                        "the aristocratic constitution of the States in Flatland!"))

        # the five of the bottom row nearest (2.8, −2.9) draw together; the easternmost widens
        # into an Equilateral and rises to the end of the Tradesmen's row; the others go home.
        # They glide in sideways, facing the Circles: needles a unit long turned to walk would
        # lie across one another in a knot 0.6 u apart
        knot = bottom[4:]
        knot_at = [p(x, -2.9) for x in (1.6, 2.2, 2.8, 3.4, 4.0)]
        raised = knot[4]
        # they straighten first (tilted needles 0.6 u apart would touch tips), then glide in
        # together, all in one run time, so the five close up evenly
        turns = [f.turn_to(NORTH) for f in knot]
        glides = [f.walk_to(q, speed=1.0, turn=False) for f, q in zip(knot, knot_at)]
        for g in glides:
            g.run_time = 1.6
        gather = m.Succession(m.AnimationGroup(*turns), m.AnimationGroup(*glides))
        # he widens into a true Equilateral (script/s03.md's ReplacementTransform): an
        # Isosceles opened to 60° by `angle_to` keeps its eye at the base, and would stand
        # among the Tradesmen with his eye at the back while theirs sit at the front vertex
        equal = fg.make("tradesman", heading=NORTH)
        equal.shift(knot_at[4] - equal.centroid())
        widen = m.ReplacementTransform(raised, equal, run_time=0.8)
        # timed from where the gathering leaves them (facing north at their places in the knot)
        rise = walk_from(equal, knot_at[4], NORTH, p(5.4, -1.6), speed=1.4, end_heading=NORTH)
        # the others go home once he has risen clear (the one from x 4.2 passes his place),
        # all in the same 1.6 s so they spread out evenly
        back = [walk_from(f, knot_at[i], NORTH, p(homes[4 + i], -2.9), speed=1.0, turn=False)
                for i, f in enumerate(knot[:4])]
        for b in back:
            b.run_time = 1.6
        home = m.Succession(m.Wait(1.4), m.AnimationGroup(*back))
        self.line("s03.032",
                  m.Succession(gather, widen, m.AnimationGroup(rise, home)),
                  m.LaggedStart(*(f.turn_to(NORTH) for f in bottom[:4]), lag_ratio=0.06),
                  cues=("stifle sedition in its very cradle,",
                        "the irrepressible and boundless hopefulness"))

    # ── shot 12, continued: the press and the hospital (¶ 13: s03.033 to s03.036) ───────
    def press_and_hospital(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.0), st.ROOM)
        top = m.VGroup(dg.segment(p(-1.5, 0.9), p(1.5, 0.9), px=2.0),
                       dg.segment(p(-1.5, 0.9), p(-1.5, 0.72), px=2.0),
                       dg.segment(p(1.5, 0.9), p(1.5, 0.72), px=2.0))
        foot = m.VGroup(dg.segment(p(-1.5, -0.9), p(1.5, -0.9), px=2.0),
                        dg.segment(p(-1.5, -0.9), p(-1.5, -0.72), px=2.0),
                        dg.segment(p(1.5, -0.9), p(1.5, -0.72), px=2.0))
        d = p(0.0, 0.0) - p(-2.4, 1.9)
        physician = fg.make("pentagon", heading=float(np.arctan2(d[1], d[0]))).move_to(p(-2.4, 1.9))
        # the script's x 4.0 to 6.4 put the Hexagon's east corner at 6.9, which the breathing
        # ROOM frame (its edge 7.1 less up to 0.3) can cut: the row stands 0.5 u further west
        privileged = [fg.make(k, heading=WEST).move_to(p(x, 1.6))
                      for k, x in (("square", 3.5), ("pentagon", 4.7), ("hexagon", 5.9))]
        rebel = fg.Irregular.perturbed(3, jitter=0.15, angle_jitter=9, seed=11,
                                       heading=EAST).move_to(p(-6.6, 0.0))
        self.add(rebel)            # a rebel leader waits at the west edge
        self.line("s03.033",
                  m.Create(m.VGroup(top, foot)),
                  m.AnimationGroup(physician.appear(),
                                   m.LaggedStart(*(f.appear() for f in privileged), lag_ratio=0.2)),
                  cues=("Art also comes to the aid", "Law and Order."))

        reach = float(np.max(np.abs((rebel.vertices() - rebel.centroid())[:, 1])))
        squeeze = 0.9 - (reach + 0.03)            # the bars close on him and stop at his corners
        regular = [p(0.5, 0.0), p(-0.25, 0.433), p(-0.25, -0.433)]
        sixties = [dg.readout("60°", q) for q in (p(0.95, 0.0), p(-0.45, 0.8), p(-0.45, -0.8))]
        self.line("s03.034",
                  m.Succession(rebel.walk_to(p(0.0, 0.0)),
                               m.AnimationGroup(top.animate.shift(squeeze * m.DOWN),
                                                foot.animate.shift(squeeze * m.UP))),
                  m.AnimationGroup(rebel.reshape(regular, run_time=1.0), m.FadeIn(*sixties)),
                  m.AnimationGroup(m.FadeOut(*sixties, run_time=0.4),
                                   top.animate.shift(squeeze * m.UP),
                                   foot.animate.shift(squeeze * m.DOWN),
                                   walk_from(rebel, p(0.0, 0.0), EAST, p(3.5, 0.4), speed=1.3)),
                  cues=("artificial compression or expansion", "perfectly Regular,",
                        "admit them at once into the privileged classes;"))

        hosp = world.building("hospital", p(6.5, -4.4), R=3.2, door_side="W")   # gate on y −4.4
        queue = [fg.Isosceles(a, heading=EAST).move_to(p(x, -4.4))
                 for a, x in ((40.0, 2.6), (26.0, 1.4), (14.0, 0.2), (6.0, -1.0))]
        irr1 = fg.Irregular.perturbed(3, jitter=0.10, seed=41, heading=SOUTH).move_to(p(-1.4, -6.3))
        irr2 = fg.Irregular.perturbed(4, jitter=0.10, seed=42, heading=SOUTH).move_to(p(0.6, -6.5))
        lure = fg.make("pentagon", heading=NORTH).move_to(p(2.7, -2.2)).hypothetical()
        self.line("s03.035",
                  m.AnimationGroup(self.zoom(st.HOUSE, p(2.0, -1.6), run_time=3.0), m.FadeIn(hosp),
                                   m.LaggedStart(*(q.appear() for q in [*queue, irr1, irr2]),
                                                 lag_ratio=0.1)),
                  m.FadeIn(lure),                                # the prospect, over the gate
                  m.Succession(m.AnimationGroup(*(q.walk_to(q.centroid() + 5.6 * m.RIGHT)
                                                  for q in queue)),
                               hosp.shut_gate()),
                  m.FadeOut(lure),
                  cues=("a much larger number,",
                        "allured by the prospect of being ultimately ennobled,",
                        "are induced to enter the State Hospitals,", "honorable confinement for life;"),
                  breathe=False)

        cop1 = fg.make("police_low", heading=SOUTH).move_to(p(-0.75, -6.3))
        cop2 = fg.make("police_low", heading=SOUTH).move_to(p(1.25, -6.5))
        self.line("s03.036",
                  m.AnimationGroup(cop1.appear(), cop2.appear()),
                  m.LaggedStart(*(f.walk_to(p(f.centroid()[0], -8.6), speed=fg.MARCH)
                                  for f in (irr1, cop1, irr2, cop2)), lag_ratio=0.1),
                  cues=("one or two alone", "are led to execution."))   # off screen: the frame empties

    # ── shot 13: how every rebellion ends (¶ 14: s03.037 to s03.039) ────────────────────
    def how_it_ends(self) -> None:
        self.clear_shot()
        self.shot(p(-300.0, -40.0), st.STREET)    # the Market Place, open ground
        rng = np.random.default_rng(38)
        pts = spread_points(30, (-305.5, -45.0, -294.5, -37.6), gap=1.15, seed=37)
        rabble = [fg.make(str(rng.choice(["soldier", "workman"])),
                          heading=float(rng.uniform(-np.pi, np.pi)), lite=True).move_to(q)
                  for q in pts]
        # the Chief Circle 0.5 u below the script's y −32.8, whose glow then came within 15 px
        # of the frame's top edge as the frame breathed; the squad halts 0.5 u lower with him
        chief = fg.character("chief_circle", heading=SOUTH).move_to(p(-300.0, -33.3))
        left = fg.make("priest", heading=EAST).move_to(p(-313.0, -40.0))
        right = fg.make("priest", heading=WEST).move_to(p(-287.0, -40.0))
        lead = p(-300.0, -30.1)                   # the paid squad, a wedge beyond the north edge
        wedge = ((0.0, 0.0), (-1.3, 0.6), (1.3, 0.6), (-2.6, 1.2), (2.6, 1.2), (0.0, 1.2))
        squad = [fg.make("police_low", heading=SOUTH).move_to(lead + p(dx, dy)) for dx, dy in wedge]
        self.add(*rabble, *squad)
        squad_to = [c.centroid() + p(0.0, -6.0) for c in squad]
        apexes = [q + p(0.0, -0.667) for q in squad_to]
        met = sorted(rabble, key=lambda f: min(float(np.linalg.norm(f.centroid() - a))
                                               for a in apexes))[:4]
        alive = [f for f in rabble if f not in met]
        cc = chief.centroid()
        pay = m.VGroup(*(st.dashed(cc + 0.7 * unit(q - cc), q - 0.7 * unit(q - cc))
                         .set_stroke(opacity=0.45) for q in squad_to))
        self.line("s03.037",
                  fg.Crowd(alive).mill(4.0, reach=1.0, seed=7),     # planless, going nowhere
                  m.Succession(m.AnimationGroup(*(c.walk_to(q, speed=fg.MARCH, turn=False)
                                                  for c, q in zip(squad, squad_to))),
                               m.LaggedStart(*(f.vanish() for f in met), lag_ratio=0.25)),
                  m.AnimationGroup(chief.appear(), m.Create(pay)),
                  cues=("planless and leaderless,", "transfixed without resistance",
                        "whom the Chief Circle keeps in pay"))

        # suspicions between neighbors; the Circular party at the edges; points turned inward
        where = {id(f): f.centroid() for f in alive}
        used: set[int] = set()
        pairs = []
        for f in sorted(alive, key=lambda g: float(where[id(g)][0])):
            if id(f) in used:
                continue
            rest = [g for g in alive if g is not f and id(g) not in used]
            if not rest:
                break
            g = min(rest, key=lambda h: float(np.linalg.norm(where[id(h)] - where[id(f)])))
            used.update((id(f), id(g)))
            pairs.append((f, g))
        pairs = pairs[:9]
        suspicions = [st.dashed(where[id(a)], where[id(b)]).set_stroke(opacity=0.6) for a, b in pairs]
        mids = [(where[id(a)] + where[id(b)]) / 2 for a, b in pairs]
        party = []
        for priest in (left, right):
            pc = priest.centroid()
            for q in sorted(mids, key=lambda q: float(np.linalg.norm(q - pc)))[:2]:
                party.append(st.dashed(pc + 0.7 * unit(q - pc), q).set_stroke(opacity=0.45))
        partner = [min((g for g in alive if g is not f),
                       key=lambda g: float(np.linalg.norm(where[id(g)] - where[id(f)])))
                   for f in alive]
        # the squad withdraws once the Chief Circle has mostly gone: its back rank, 0.75 u
        # below his rim, would otherwise pass through him as he fades
        self.line("s03.038",
                  m.AnimationGroup(*(m.Succession(m.Wait(0.6),
                                                  c.walk_to(p(c.centroid()[0], -27.0),
                                                            speed=fg.MARCH, turn=False))
                                     for c in squad),
                                   chief.vanish(), m.FadeOut(pay),
                                   m.LaggedStart(*(m.Succession(m.Create(s), m.Blink(s, blinks=2))
                                                   for s in suspicions), lag_ratio=0.1)),
                  m.AnimationGroup(left.appear(), right.appear(),
                                   *(m.Create(x) for x in party)),
                  m.LaggedStart(*(f.face(g) for f, g in zip(alive, partner)), lag_ratio=0.02),
                  m.AnimationGroup(m.LaggedStart(*(f.shatter(seed=k) for k, f in enumerate(alive)),
                                                 lag_ratio=0.03),
                                   m.FadeOut(*suspicions, *party, run_time=1.5)),
                  cues=("jealousies and suspicions skillfully fomented", "the Circular party,",
                        "stirred to mutual warfare,", "perish by one another’s angles."))
        self.sting("snap", gain=-4, at=self.word_time("one another’s angles."))

        c1 = dg.counter(0, p(-303.5, -37.4), align="center")
        c2 = dg.counter(0, p(-296.5, -37.4), align="center")
        cap1 = st.text("rebellions", 36, italic=True, color=st.STONE).move_to(p(-303.5, -38.55))
        cap2 = st.text("minor outbreaks", 36, italic=True, color=st.STONE).move_to(p(-296.5, -38.55))
        self.bed_stop("music", fade=2)            # "they have all ended thus" lands on nothing
        self.line("s03.039",
                  m.AnimationGroup(m.FadeIn(c1, cap1), c1.count_to(120, run_time=2.5,
                                                                  rate_func=m.linear)),
                  m.AnimationGroup(m.FadeIn(c2, cap2), c2.count_to(235, run_time=2.5,
                                                                  rate_func=m.linear)),
                  cues=("one hundred and twenty rebellions", "two hundred and thirty-five;"))
