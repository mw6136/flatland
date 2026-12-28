"""§ 13, How I had a Vision of Lineland (script/s13.md).

film/lines/s13.json names the parts:

    "parts": [{"scene": "S13A", "first": "s13.000", "last": "s13.035c"},
              {"scene": "S13B", "first": "s13.036", "last": "s13.075"}]

S13A: the § 13 card over the ground; the Square's study and bedroom at night, the year drawn as a
line, and the unsolved problem on the floor; the dream entry (one line draws itself); the p. 61
figure "My view of Lineland" coming alive; chirping and silence; the interception and the King's
view; "I am no Woman"; the King's universe, his ignorance, the curtains of non-existence; the
plate again with its caption; a Man's view of a Man, a Woman, a child, and a thing; the narrow
path and the time-lapse of neighbors; the delicate question; "My wives and children".

S13B: none but Men; marriage by sound; two mouths, two eyes against the Square's one voice; the
Four in One as a chord chart; the Marriage Chorus (dance, counter, the 51st pulsation, the chord)
and twenty thousand leagues as a distance schematic; twins; the King's fury; the long courtship
on a chart that follows the music to the lock; three more births; black.

Conventions (script/s13.md): a shot is `w @ x`, center `(x, fy(w))`, with the Line 270 px below
the screen's center; the King at x = 0; the Square's vertex in the Line at x = −0.41 (CONV).
Screen-layer things that change while lines play are live members changed by procedures that
set paint only (`_level_to`), so the frame's moves never leave them behind. (A still stretch
is stored as one long frame, drawn as it is: extract frames with tools/draft.py, which
resamples; `ffmpeg -ss` inside a held frame returns the next frame, which once looked like a
ManimGX bug and had both parts run an invisible keep-alive flicker, removed in the integration
pass.)

Draft:  python tools/draft.py S13A        (frames per line, storyboards, layout report)
Mix:    python tools/check_mix.py S13A
Final:  python tools/render_film.py --only s13
"""

from __future__ import annotations

import math

import numpy as np
import manimgx as m

from flatland import cards
from flatland import diagram as dg
from flatland import figures as fg
from flatland import lineland as ll
from flatland import sfx
from flatland import style as st
from flatland import world as fw
from flatland.scene import LineScene
from flatland.sight import LineSight
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
LINE_Y = ll.LINE_Y
K = ll.KING_LENGTH
SCREEN = cards.SCREEN
PXS = 8.0 / 1080.0                       # screen units per master pixel
HOUSE_C = np.array([-558.0, 38.0, 0.0])  # the Square's house (bible § 3.2)


def H(x: float, y: float) -> np.ndarray:
    """A point of the Square's house, in house units from its center."""
    return HOUSE_C + p(x, y)


def fy(w: float) -> float:
    """The camera center's y for a frame width w: the Line 270 px below the screen's center."""
    return LINE_Y + 0.25 * (9.0 * w / 16.0)


def at(x: float, w: float) -> np.ndarray:
    """The center of the shot `w @ x`."""
    return p(x, fy(w))


# named shots (script/s13.md, Conventions); WIDE is centered at x = −0.3 rather than −0.6, so
# that N8 (x −6.22) and S10 (x 5.65) both stay about 0.45 u inside the frame through breathing
WIDE_X = -0.3
PLATE = at(0.59, 12.8)
WIDE = at(WIDE_X, 12.8)
LINE_K = at(-0.3, 6.4)
KING_CLOSE = at(-0.15, 3.2)
KING_DETAIL = at(0.0, 1.6)
PLATE_LOW = p(0.59, -0.15)
VERTEX_X = -0.41
CONV_SQ = p(VERTEX_X, -0.4)               # the Square's center in the conversation state
HOVER = p(0.0, 1.094)                     # the p. 61 pose
HOVER_HEADING = 5 * np.pi / 4


# ── small helpers ─────────────────────────────────────────────────────────────────────────


def flash(point: np.ndarray, radius: float, *, shot: st.Shot | None = None,
          **kw: object) -> m.Animation:
    """`m.Flash` in `EDGE` with rays the same on screen at every width (script, Conventions)."""
    s = st.shot() if shot is None else shot
    return m.Flash(point, color=st.EDGE, flash_radius=radius, line_length=s.u(14),
                   line_stroke_width=s.sw(1.5), **kw)


def _circle_pts(center: np.ndarray, r: float, n: int = 96, a0: float = 0.0,
                a1: float = 2 * np.pi) -> list[np.ndarray]:
    return [center + r * p(math.cos(t), math.sin(t)) for t in np.linspace(a0, a1, n)]


def _arc_pts(a: np.ndarray, b: np.ndarray, rise: float, n: int = 48) -> list[np.ndarray]:
    """A circular arc from a to b (at one height) rising `rise` above them at its middle."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    half = abs(b[0] - a[0]) / 2
    r = (half * half + rise * rise) / (2 * rise)
    cx, cy = (a[0] + b[0]) / 2, a[1] + rise - r
    ta = math.atan2(a[1] - cy, a[0] - cx)
    tb = math.atan2(b[1] - cy, b[0] - cx)
    return [p(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(ta, tb, n)]


def _head(tip: np.ndarray, direction: np.ndarray, size: float) -> list[np.ndarray]:
    """An open arrowhead (the book's pen arrows), its point at `tip`."""
    d = np.asarray(direction, float)
    d = d / max(float(np.linalg.norm(d)), 1e-9)
    left = np.array([-d[1], d[0], 0.0])
    back = np.asarray(tip, float) - d * size
    w = size * math.tan(0.42)
    return [back + left * w, np.asarray(tip, float), back - left * w]


def arc_arrow(a: np.ndarray, b: np.ndarray, rise: float, *, both: bool = True,
              dashed: bool = False, shot: st.Shot | None = None) -> m.VMobject:
    """The p. 61 figure's arc grammar: an arc from a to b with open heads (both ends, or at b),
    `STONE` 1.5 px, solid or dashed (6 on, 6 off)."""
    s = st.shot() if shot is None else shot
    pts = _arc_pts(a, b, rise)
    size = s.u(15)
    heads = [_head(pts[-1], pts[-1] - pts[-3], size)]
    if both:
        heads.insert(0, _head(pts[0], pts[0] - pts[2], size))
    if dashed:
        polys = [(np.array(pts), False)] + [(np.array(h), False) for h in heads]
        path = dg.DashedPath(polys, shot=s)
    else:
        path = m.VGroup(st.polyline(pts, px=1.5, color=st.STONE, shot=s),
                        *(st.polyline(h, px=1.5, color=st.STONE, shot=s) for h in heads))
    path.set_z_index(st.Z.OVER)
    return path


def dashed_poly(points: list[np.ndarray], *, closed: bool = False,
                shot: st.Shot | None = None) -> dg.DashedPath:
    """A dashed `STONE` polyline (bible § 1.4's hypothetical style)."""
    path = dg.DashedPath([(np.array(points, float), closed)], shot=shot)
    path.set_z_index(st.Z.OVER)
    return path


# ── paint-only procedures for the screen layer ───────────────────────────────────────────

_ATTRS = ("fill_rgbas", "stroke_rgbas", "background_stroke_rgbas")


def _remember(mob: m.Mobject) -> None:
    """Record each leaf's design opacities once (the level 1 that `_set_level` scales)."""
    for leaf in mob.family_members_with_points():
        if "_s13_design" in leaf.__dict__:
            continue
        design = []
        for attr in _ATTRS:
            rows = np.array(getattr(leaf, attr, np.zeros((0, 4))), float).reshape(-1, 4)
            design.append(rows[:, 3].copy())
        leaf._s13_design = tuple(design)


def _set_level(mob: m.Mobject, k: float) -> m.Mobject:
    """Every leaf's opacities at `k` times its design (paint only, nothing moves)."""
    _remember(mob)
    for leaf in mob.family_members_with_points():
        design = leaf.__dict__.get("_s13_design")
        if design is None:
            continue
        for attr, base in zip(_ATTRS, design):
            rows = np.array(getattr(leaf, attr, np.zeros((0, 4))), float).reshape(-1, 4)
            if not len(rows) or not len(base):
                continue
            if len(base) == len(rows):
                rows[:, 3] = np.minimum(1.0, base * k)
            else:
                rows[:, 3] = min(1.0, float(base.max()) * k)
            setattr(leaf, attr, rows)
    mob._s13_level = float(k)
    return mob


def _level_to(mob: m.Mobject, k: float, *, run_time: float = 0.8,
              rate_func=m.smooth) -> m.Animation:
    """A procedure taking a mobject's level (its leaves' design opacities × level) from where
    it is when it begins to `k`: for live screen-layer members, which a tween would pin."""
    _remember(mob)
    state: dict[str, float] = {}

    def step(_: m.Mobject, a: float) -> None:
        if "k0" not in state:
            state["k0"] = float(getattr(mob, "_s13_level", 1.0))
        _set_level(mob, state["k0"] + (k - state["k0"]) * rate_func(a))

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.linear, remover=True)


def _grow(path: m.VMobject, *, run_time: float = 1.0) -> m.Animation:
    """Draw a path from its start (a procedure, for a path that is already in its place)."""
    full = path.copy()
    path.pointwise_become_partial(full, 0.0, 0.0)

    def step(mob: m.Mobject, a: float) -> None:
        mob.pointwise_become_partial(full, 0.0, max(1e-4, m.smooth(a)))

    return m.UpdateFromAlphaFunc(path, step, run_time=run_time, rate_func=m.linear)


def _counter_fade(counter: m.Mobject, to: float, *, run_time: float = 0.4) -> m.Animation:
    """A counter's glyphs fading (a procedure on fill opacity: its rows are replaced as it
    counts, each new row keeping the opacity of the one it replaces)."""
    state: dict[str, float] = {}

    def step(_: m.Mobject, a: float) -> None:
        if "a0" not in state:
            rows = [np.array(g.fill_rgbas, float) for g in counter.family_members_with_points()]
            state["a0"] = max([float(r[:, 3].max()) for r in rows if len(r)] or [0.0])
        counter.set_fill(opacity=state["a0"] + (to - state["a0"]) * m.smooth(a))

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.linear, remover=True)


class Lustrous(m.VGroup):
    """A lustrous point for the screen layer (a Woman or girl in the distance schematic): an
    `EYE` core with a thin stroke of its own color (so a follower's pulse swells it) over two
    `EDGE` halo discs. Its level dims or brightens it (`_set_level`)."""

    def __init__(self, at_: np.ndarray, *, core: float = 0.034, halo: float = 0.12) -> None:
        super().__init__()
        halos = [m.Circle(radius=halo * f).set_fill(st.EDGE, opacity=a).set_stroke(width=0)
                 for f, a in ((1.0, 0.07), (0.62, 0.18))]
        dot = m.Circle(radius=core).set_fill(st.EYE, opacity=1.0)
        dot.set_stroke(st.EYE, width=0.9, opacity=1.0)
        self.add(*halos, dot)
        self.core = dot
        self.move_to(at_)
        self.set_z_index(st.Z.OVER)


def _tick_mark(center: np.ndarray, length: float, *, px: float = 4.0,
               glow: bool = True) -> m.VMobject:
    """A short bright segment for the screen layer (a Man or a boy in the schematic)."""
    seg = m.Line(center - p(length / 2, 0), center + p(length / 2, 0),
                 cap_style=m.CapStyleType.ROUND)
    seg.set_stroke(st.EDGE, width=px * PXS * 100, opacity=1.0)
    if glow:
        seg.set_stroke(st.EDGE, width=3.4 * px * PXS * 100, opacity=0.22, background=True)
    seg.set_z_index(st.Z.OVER)
    return seg


# ── the parts ─────────────────────────────────────────────────────────────────────────────


class _S13Parts:
    """What both parts of § 13 share: on-screen quotations, the conversation state, and a stir
    that restrokes for the frame it plays in."""

    def _stir(self, lander: ll.Linelander, *, pulses: int = 3,
              run_time: float = 1.2) -> m.Animation:
        """`Linelander.stir`, its strokes set for the frame's width as it plays.

        The library's stir restrokes the Linelander each frame for `style.shot()`, which the
        scene sets only when a play that zoomed ends: a stir cued after a zoom in the same line
        painted the King with the old shot's widths (×4 too thick in s13.020a, ×2 in s13.009)
        until the line ended. Here the shot is the frame's width at each frame."""
        pulses = max(1, int(pulses))

        def paint(mob: m.Mobject, alpha: float) -> None:
            x0, _, x1, _ = self.view_rect()  # type: ignore[attr-defined]
            before = st.shot().width
            st.set_shot(x1 - x0)
            try:
                if alpha >= 1.0 or alpha <= 0.0:
                    mob.restroke()  # type: ignore[attr-defined]
                else:
                    mob._stir_paint((alpha * pulses) % 1.0 or 1.0)  # type: ignore[attr-defined]
            finally:
                st.set_shot(before)

        return m.UpdateFromAlphaFunc(lander, paint, run_time=max(float(run_time), 1 / 30),
                                     rate_func=m.linear)

    def _screen_quote(self, text: str) -> tuple[m.Mobject, m.Animation]:
        """A key quotation in the screen layer's top band (its top 80 px below the screen's top
        edge), live and hidden; returns it and its fade-in. It fades out by itself 1 s after
        the line it is given to (the scene's own quotation fade)."""
        q = cards.quotation(text, size=52, width=9.0, shot=SCREEN, chars=40)
        q.shift(p(0.0, (4.0 - 80 * PXS) - float(q.get_top()[1])))
        _set_level(q, 0.0)
        self.add_to_screen(q, live=True)
        self._quotes.append(q)
        return q, _level_to(q, 1.0, run_time=0.8)

    def _conv_world(self, *, square_up: float = 0.0, luster: float = 0.9
                    ) -> tuple[ll.LineWorld, fg.Figure]:
        """A fresh world in the conversation state (the north gap open) and the Square at CONV
        (raised `square_up`), added; the scene's `world` from now on."""
        world = ll.LineWorld(None, king_x=0.0)
        world.open_gap(world.king, "north", 1.6, run_time=0)
        world.restroke()
        square = fg.character("square", heading=SOUTH).move_to(CONV_SQ + square_up * m.UP)
        square.set_luster(luster)
        self.world = world
        self.add(world, square)
        return world, square


# ── S13A ──────────────────────────────────────────────────────────────────────────────────


class S13A(_S13Parts, LineScene):
    """¶ 0 to ¶ 10: the card; the night before; the dream; the p. 61 figure alive; the
    interception and "I am no Woman"; the King's universe; Men and Women, a Point, no passing,
    neighbors; "My wives and children"."""

    section = "s13"
    start_width = st.ROOM
    start_center = (-555.8, 41.0)

    def construct(self) -> None:
        world = self.world
        king = world.king

        # ¶ 0  The card over the ground; then the study and bedroom fade in (as S12B left them).
        # (the rectangle lies under the ground's lift; at the lift's own z, added after the
        # frame that carries the screen layer, it covered the lift, and the house sat on flat
        # ground where S12B left it lifted)
        ground_rect = m.Rectangle(width=1.3 * st.ROOM, height=1.3 * st.ROOM * 9 / 16,
                                  stroke_width=0)
        ground_rect.set_fill(st.GROUND, opacity=1.0).set_z_index(st.Z.GROUND - 1)
        ground_rect.move_to(p(*self.start_center))
        lift = fw.Ground(lift=8.0)
        self.add(ground_rect)
        self.add_to_screen(lift)
        house = fw.SquareHouse()
        for name in ("study", "bedroom", "study_bedroom"):
            house.shut(name, run_time=0)
        square = fg.character("square", heading=NORTH).move_to(house.room("bedroom"))
        square.set_luster(0.85).set_eye(0.15)
        tablets = m.VGroup(fw.tablet(H(0.55, 2.20), length=0.8, angle=0.0, seed=13),
                           fw.tablet(H(0.55, 2.35), length=0.8, angle=0.0, seed=14))
        self.part_open()
        self.beat(0.5, m.FadeIn(house), m.FadeIn(tablets), square.appear(0.5))

        # ¶ 3  The last day but one: the year drawn as a line in the top band (static camera,
        # so the dot stops exactly on its tick).
        # (in the band's right part, clear of the roof's apex after the push of s13.004)
        y_year = 3.2
        year = dg.readout("1999", p(0.0, y_year), size=42, shot=SCREEN)
        gap = 0.25
        total = float(year.width) + gap + 6.0
        x0 = 6.6 - total
        year.move_to(p(x0 + float(year.width) / 2, y_year))
        a = p(x0 + float(year.width) + gap, y_year)
        b = a + p(6.0, 0.0)
        year_line = st.polyline([a, b], px=1.5, color=st.STONE, shot=SCREEN)
        t1, t2 = b - p(0.12, 0.0), b
        ticks = m.VGroup(*(st.polyline([q + p(0, -0.09), q + p(0, 0.09)], px=1.5,
                                       color=st.STONE, shot=SCREEN) for q in (t1, t2)))
        day_dot = m.Circle(radius=0.045).set_fill(st.EDGE, opacity=1.0).set_stroke(width=0)
        day_dot.move_to(a)
        year.set_fill(opacity=0.0)
        ticks.set_stroke(opacity=0.0)
        day_dot.set_fill(opacity=0.0)
        self.add_to_screen(year, year_line, ticks, day_dot, live=False)
        self.bed("bed_home", gain=-3)
        self.line("s13.003",
                  m.AnimationGroup(year.animate(run_time=0.8).set_fill(opacity=1.0),
                                   _grow(year_line, run_time=1.0),
                                   day_dot.animate(run_time=0.5).set_fill(opacity=1.0),
                                   m.Succession(m.Wait(0.8),
                                                ticks.animate(run_time=0.4).set_stroke(opacity=1.0))),
                  day_dot.animate(run_time=2.5, rate_func=m.smooth).move_to(ticks[0].get_center()),
                  m.Indicate(ticks[0], color=st.EDGE, scale_factor=1.6),
                  cues=("IT was the last day but one", "1999th year", "the Long Vacation"),
                  breathe=False)

        # the evening's construction on the floor beside the tablets (diagram style; centered
        # 0.15 u west of the script's H(1.40, 3.40), so the letter B clears the jamb of the
        # study's door to the bedroom)
        cx_abcd = 1.25
        A, B = H(cx_abcd - 0.6, 2.80), H(cx_abcd + 0.6, 2.80)
        C, D = H(cx_abcd + 0.6, 4.00), H(cx_abcd - 0.6, 4.00)
        sq_abcd = st.polyline([A, B, C, D, A], px=1.5, color=st.STONE)
        letters = dg.letters([A, B, C, D], ["A", "B", "C", "D"], shot=st.Shot(10.0))
        diagonal = st.polyline([A, C], px=1.5, color=st.STONE)
        circle = st.polyline(_circle_pts(H(cx_abcd, 3.40), 0.85, 120), px=1.5, color=st.STONE)
        open_arc = st.polyline(_circle_pts(A, 1.2, 40, 0.0, 50 * DEG), px=1.5, color=st.STONE)
        construction = m.VGroup(sq_abcd, letters, diagonal, circle, open_arc)
        construction.set_z_index(st.Z.OVER)
        draw = m.LaggedStart(m.Create(sq_abcd), m.FadeIn(letters), m.Create(diagonal),
                             m.Create(circle), m.Create(open_arc), lag_ratio=0.15, run_time=2.0)
        self.line("s13.004",
                  m.AnimationGroup(draw, self.zoom(10.0, H(2.10, 3.10), run_time=4.4)),
                  square.luster_to(0.80, run_time=1.2),
                  m.Succession(m.Indicate(open_arc, color=st.EDGE, scale_factor=1.0, run_time=1.0),
                               m.Indicate(open_arc, color=st.EDGE, scale_factor=1.0, run_time=1.0)),
                  cues=("favorite recreation of Geometry", "retired to rest", "an unsolved problem"))

        # the room goes dark as he sleeps; in the black one line draws itself (st_dream starts
        # as "dream." ends, so its music box falls into the dream entry, not under the words)
        self.bed_stop("music", fade=3)
        self.line("s13.005",
                  m.AnimationGroup(m.FadeOut(construction, run_time=1.5),
                                   m.FadeOut(tablets, run_time=1.5)),
                  m.AnimationGroup(m.FadeOut(house), square.vanish(), m.FadeOut(ground_rect),
                                   m.FadeOut(lift), m.FadeOut(year), m.FadeOut(year_line),
                                   m.FadeOut(ticks), m.FadeOut(day_dot), run_time=1.0),
                  cues=("In the night", "dream."), pause=0)
        # (4 dB down: its tail lies under the words of s13.006, which must stay 15 LU over it)
        self.sting("st_dream", at=self.word_time("dream.", edge="end"), gain=-4.0)
        self.clear_shot()
        self.shot(PLATE, 12.8)
        x_lo, _, x_hi, _ = self.view_rect()
        c = p(0.59, LINE_Y)
        halves = [m.Line(c, p(edge, LINE_Y)).set_stroke(st.STONE, width=st.shot().sw(1.2),
                                                         opacity=0.55)
                  for edge in (x_lo - 0.3, x_hi + 0.3)]
        for h in halves:
            h.set_z_index(st.Z.INANIMATE)
        self.beat(2.5, *(m.GrowFromPoint(h, c, run_time=2.0) for h in halves))
        self.remove(*halves)
        self.add(world.line.restroke())

        # ¶ 4  "My view of Lineland": the book's figure at the King's scale, on the live Line.
        self.bed("bed_line", fade=4, carry=True)
        plate = ll.plate_p61(king_x=0.0)
        halo_pulse = m.LaggedStart(*(flash(d.get_center(), 0.08) for d in plate.dots),
                                   lag_ratio=0.05)
        self.line("s13.006",
                  m.AnimationGroup(m.Create(plate.box), m.Write(plate.myself),
                                   m.FadeIn(plate.my_eye), m.Write(plate.title), run_time=1.5),
                  m.Create(plate.dashes, lag_ratio=0.03, run_time=1.4),
                  m.AnimationGroup(m.Create(plate.men_arcs), m.Write(plate.men_labels),
                                   m.Write(plate.king_label), run_time=1.4),
                  m.AnimationGroup(m.FadeIn(plate.dots, lag_ratio=0.05),
                                   m.Write(plate.women_labels), m.Create(plate.women_arrows),
                                   m.Write(plate.boy_labels), halo_pulse, run_time=1.0),
                  cues=("I saw before me", "small Straight Lines",
                        "(which I naturally assumed to be Women)", "lustrous Points—"))

        # the figure comes alive: the live Linelanders take the dashes' and dots' places, the
        # box shrinks to the Square, the lettering dims, and the row slides to and fro
        x_lo, _, x_hi, _ = self.view_rect()
        world.restroke()
        live_in = [x for x in world.members
                   if x.extent()[1] >= x_lo - 0.5 and x.extent()[0] <= x_hi + 0.5]
        for x in live_in:
            x.set_visible(0.0)
        far_men, far_women = world.crowd_men, world.crowd_women
        far_men.set_stroke(opacity=0.0)
        women_rows = np.array(far_women.fill_rgbas, float)
        far_women.fill_rgbas = np.column_stack([women_rows[:, :3], np.zeros(len(women_rows))])

        def far_in(_: m.Mobject, a: float) -> None:
            far_men.set_stroke(opacity=m.smooth(a))
            rows = np.array(far_women.fill_rgbas, float)
            rows[:, 3] = women_rows[:, 3] * m.smooth(a)
            far_women.fill_rgbas = rows

        self.remove(world.line)
        self.add(world)
        square = fg.character("square", heading=HOVER_HEADING).move_to(HOVER)
        box_mid = p(0.0, LINE_Y + 2.8 * K)
        k_box = (np.sqrt(2) * 0.5) / (2.35 * K)
        eye_dot = plate.my_eye[0]
        # the plate's eye rides onto his own eye (the same 0.035 u core), 0.10 u inside the
        # corner it marks on the box (bible § 2.2); sent to the corner, it stood beside his eye
        eye_to = square.eye_point()
        dim_lettering = m.AnimationGroup(
            plate.labels.animate(lambda x: _set_level(x, 0.35)),
            plate.title.animate(lambda x: _set_level(x, 0.35)),
            plate.my_eye[1].animate(lambda x: _set_level(x, 0.35)))
        for mob in (plate.labels, plate.title, plate.my_eye[1]):
            _remember(mob)
        self.line("s13.007",
                  m.Succession(
                      m.AnimationGroup(m.FadeOut(plate.dashes), m.FadeOut(plate.dots),
                                       *(x.appear(1.2) for x in live_in),
                                       m.UpdateFromAlphaFunc(m.VectorizedPoint(), far_in,
                                                             run_time=1.2, remover=True),
                                       plate.box.animate.scale(k_box, about_point=box_mid),
                                       eye_dot.animate.move_to(eye_to),
                                       m.FadeOut(plate.myself, run_time=0.6),
                                       square.appear(1.2), dim_lettering, run_time=1.2),
                      world.start_motion(speed=0.8, amplitude=0.6)),
                  m.AnimationGroup(m.FadeOut(plate.labels), m.FadeOut(plate.title),
                                   m.FadeOut(plate.box), m.FadeOut(plate.my_eye), run_time=1.0),
                  cues=("all moving to and fro", "with the same velocity."))
        t_move = max(self.word_time("all moving to and fro") + 1.2,
                     self.word_time("all moving to and fro", edge="end"))
        self.bed("chirps", fade=0.3, at=t_move)

        # ¶ 5  Chirping as long as they move; then all stop, and nothing sounds. (The pan stops
        # the line's breathing; the silent 1.8 s pause breathes, as the script asks.)
        self.line("s13.008",
                  self.pan(p(-5.4, fy(12.8)), run_time=6.0),
                  world.halt(),
                  cues=("A noise of confused, multitudinous chirping", "they ceased from motion"),
                  pause=0)
        self.bed_stop("ambience", fade=0.3, at=self.word_time("they ceased from motion"))
        self.beat(1.8)

        # ¶ 6  The interception: he rides down to the longest segment, speaks, is not answered.
        t_int = self.predict("s13.011a", "intercept her motion")
        d0 = world.offset()
        self.line("s13.009",
                  m.AnimationGroup(self.zoom(6.4, LINE_K, run_time=3.0),
                                   world.start_motion(speed=0.8, amplitude=0.6, riders=[square],
                                                      home_at=t_int),
                                   square.walk_to(p(VERTEX_X + d0, -0.4 + 0.25),
                                                  end_heading=SOUTH, turn=True)),
                  m.AnimationGroup(square.speak(), self._stir(king)),
                  cues=("Approaching one of the largest", "I accosted her"))
        self.bed("chirps", fade=0.3, at=self.word_time("Approaching one of the largest"))
        self.line("s13.010",
                  m.AnimationGroup(square.speak(), king.stir()),
                  m.AnimationGroup(square.speak(), king.stir()),
                  cues=("A second", "third appeal"))
        sight = LineSight(king, world, label="the King\u2019s view").attach(self)
        self.line("s13.011a",
                  square.eye_to(1.3, run_time=0.5),
                  square.animate(run_time=1.2).shift(0.25 * m.DOWN),
                  m.AnimationGroup(world.halt(), world.drop_rider(square),
                                   world.open_gap(king, "north", 1.6, run_time=2.0),
                                   sight.show(),
                                   m.Succession(m.Wait(0.7),
                                                m.Indicate(sight.pips[0], color=st.EDGE,
                                                           scale_factor=1.3))),
                  cues=("Losing patience",
                        "I brought my mouth into a position full in front of her mouth",
                        "intercept her motion"))
        self.bed_stop("ambience", fade=0.3, at=self.word_time("intercept her motion"))

        # his question inside Lineland: his rings, and his voice running both ways along the Line
        close = st.Shot(3.2)
        x_l, x_r = KING_CLOSE[0] - 1.7, KING_CLOSE[0] + 1.7
        line_flash = m.Line(p(x_l, LINE_Y), p(x_r, LINE_Y)).set_stroke(
            st.EDGE, width=close.sw(2.5), opacity=0.9)
        line_flash.set_z_index(st.Z.OVER)
        self.line("s13.011b",
                  m.AnimationGroup(square.speak(), ll.dash(VERTEX_X, "both"),
                                   self.zoom(3.2, KING_CLOSE, run_time=1.5)),
                  m.ShowPassingFlash(line_flash, time_width=0.3, run_time=1.5),
                  cues=("\u201cWoman,", "monotonous motion to and fro"))

        # ¶ 7  "I am no Woman"
        self.line("s13.012a", flash(p(VERTEX_X, LINE_Y), 0.09),
                  cues=("\u201cI am no Woman,\u201d",), speaker=king)
        self.line("s13.012b", m.Succession(king.luster_to(1.25, run_time=0.6),
                                           king.luster_to(1.0, run_time=0.8)))
        self.line("s13.012c", king.luster_to(1.3, run_time=0.8),
                  cues=("Monarch of the world.",), speaker=king)
        k_shot = st.Shot(6.4)
        lk_lo, lk_hi = LINE_K[0] - 3.3, LINE_K[0] + 3.3
        realm = [m.Line(p(0.0, LINE_Y), p(edge, LINE_Y)).set_stroke(
            st.EDGE, width=k_shot.sw(2.5), opacity=0.9) for edge in (lk_lo, lk_hi)]
        for r_ in realm:
            r_.set_z_index(st.Z.OVER)
        self.line("s13.013",
                  self.zoom(6.4, LINE_K, run_time=1.5),
                  m.AnimationGroup(*(m.ShowPassingFlash(r_, time_width=0.4) for r_ in realm),
                                   run_time=1.6),
                  cues=("whence intrudest thou", "my realm of Lineland?\u201d"),
                  speaker=king, pause=0)
        self.beat(0.45, sight.hide(run_time=0.4))
        # (the pan starts on "I besought the King" and ends with the line: begun on the last
        # four words, it left the frame still for 8.7 s, past bible § 8.2's 8 s)
        self.line("s13.014",
                  m.AnimationGroup(square.speak(), ll.dash(VERTEX_X, "both"),
                                   square.look_to(eye=1.0, luster=0.9)),
                  self.pan(p(1.4, fy(6.4)), run_time=3.8),
                  cues=("I begged pardon",
                        "I besought the King to give me some account of his dominions."))
        self.line("s13.015",
                  m.AnimationGroup(king.speak(), self.pan(LINE_K, run_time=2.5)),
                  cues=("the greatest possible difficulty",))
        self.line("s13.016",
                  king.speak(),
                  m.Succession(king.luster_to(1.4, run_time=0.3),
                               king.luster_to(1.0, run_time=0.6)),
                  cues=("constantly assuming", "simulating ignorance in jest."))
        self.line("s13.017",
                  m.LaggedStart(*(m.AnimationGroup(square.speak(), ll.dash(VERTEX_X, "both"))
                                  for _ in range(3)), lag_ratio=0.35),
                  self.zoom(12.8, WIDE, run_time=1.2),
                  cues=("persevering questions", "the following facts:"))

        # ¶ 8  The King's universe: his Line, his only directions, the region he cannot conceive.
        wide = st.Shot(12.8)
        self.line("s13.018",
                  world.line.animate(run_time=1.5).set_stroke(st.EDGE, width=wide.sw(2.4),
                                                              opacity=0.85),
                  square.animate(run_time=1.0).dim(1.0),
                  cues=("the Straight Line which he called his Kingdom", "the whole of Space."))
        n_end, s_end = king.ends()
        king_glyphs = m.VGroup(   # below the Line, clear of the Square's corner above it
            dg.eye_glyph(p(n_end[0] - 0.22, LINE_Y - 0.17), facing=WEST, size=0.4, shot=wide),
            dg.eye_glyph(p(s_end[0] + 0.22, LINE_Y - 0.17), facing=EAST, size=0.4, shot=wide))
        up_arrow = dg.arrow(p(0.2, LINE_Y + 0.06), p(0.2, 0.75), dashed=True, shot=wide)
        self.line("s13.019",
                  m.FadeIn(king_glyphs),
                  m.Succession(m.Create(up_arrow, run_time=0.7),
                               m.FadeOut(up_arrow, run_time=0.6)),
                  cues=("to move or to see", "anything out of it."))

        # a recollection: a dashed copy of him above the King; rings cross the King's body
        ghost = square.hypothetical(eye=True)
        ghost.dim(0.0)
        ghost.move_to(p(0.0, -0.15))
        # its dashes are cut for KING_CLOSE before the zoom, because the zoom's play brings it
        # in and so changes only its widths; cut for WIDE, the dashes grew ×4 and snapped back
        # to 6 px when the line's play ended
        ghost.restroke(close)
        self.line("s13.020a",
                  m.AnimationGroup(square.vanish(0.5), ghost.appear(0.8),
                                   self.zoom(3.2, KING_CLOSE, run_time=2.4),
                                   world.line.animate.set_stroke(st.STONE, opacity=0.55),
                                   m.FadeOut(king_glyphs)),
                  m.AnimationGroup(dg.rings(ghost, dashed=True, r1=0.6, shot=close),
                                   self._stir(king)),
                  cues=("Though he had heard my voice", "so contrary to his experience"))
        sight.attach(self)
        self.line("s13.020b", sight.show(), speaker=king)
        self.line("s13.020c")
        self.line("s13.020d",
                  m.AnimationGroup(dg.rings(ghost, dashed=True, r1=0.6),
                                   king.stir(pulses=3, run_time=1.6)),
                  cues=("a voice",), speaker=king)
        side_tick = dg.arrow(p(0.15, -0.60), p(0.15, LINE_Y + 0.025), shot=close)
        self.line("s13.021",
                  ghost.animate.dim(1.0),
                  m.AnimationGroup(dg.rings(ghost, dashed=True, count=3, r1=0.6),
                                   m.Create(side_tick)),
                  m.AnimationGroup(king.stir(), m.FadeOut(side_tick)),
                  cues=("he had neither seen me",
                        "confused sounds beating against what I called his side",
                        "his inside or stomach;"))
        square.dim(0.0)
        square.move_to(CONV_SQ)
        # the road from the region he came from: from the frame's top edge down to his top
        # corner (drawn on to his vertex, it ran down his diagonal and across his eye)
        top_corner = CONV_SQ[1] + 0.5
        region_path = st.dashed(p(VERTEX_X, KING_CLOSE[1] + 0.9 + 0.05),
                                p(VERTEX_X, top_corner + 0.04), shot=close)
        region_path.set_z_index(st.Z.OVER)
        self.line("s13.022",
                  m.Succession(ghost.animate(run_time=1.0).move_to(CONV_SQ),
                               m.AnimationGroup(m.FadeOut(ghost), square.appear(0.4))),
                  m.Succession(m.Create(region_path, run_time=0.9),
                               m.FadeOut(region_path, run_time=0.9)),
                  cues=("even now", "the region from which I had come."), pause=0)
        self.beat(0.45, sight.hide(run_time=0.3))

        # not even a blank: two curtains close on the Line until only his universe shows
        fw_, fh_ = 3.2, 3.2 * 9 / 16
        top = m.Rectangle(width=1.2 * fw_, height=fh_, stroke_width=0)
        top.set_fill(st.POINT_VOID, opacity=1.0).set_z_index(st.Z.FOG)
        bottom = top.copy()
        top.move_to(p(KING_CLOSE[0], KING_CLOSE[1] + fh_ / 2 + fh_ / 2 + 0.02))
        bottom.move_to(p(KING_CLOSE[0], KING_CLOSE[1] - fh_ / 2 - fh_ / 2 - 0.02))
        top_dy = (LINE_Y + 0.05 + fh_ / 2) - float(top.get_center()[1])
        bottom_dy = (LINE_Y - 0.05 - fh_ / 2) - float(bottom.get_center()[1])
        self.add(top, bottom)
        self.line("s13.023",
                  m.AnimationGroup(top.animate(run_time=2.0).shift(top_dy * m.UP),
                                   bottom.animate(run_time=2.0).shift(bottom_dy * m.UP)),
                  world.line.animate(rate_func=m.there_and_back, run_time=1.2).set_stroke(opacity=0.9),
                  cues=("Outside his World, or Line, all was a blank to him",
                        "all was non-existent."))

        # ¶ 9  The figure again, complete: this time the narrator says what its labels say.
        self.clear_shot()
        self.shot(PLATE_LOW, 12.8)
        plate = ll.plate_p61(king_x=0.0)
        self.add(plate)
        self.line("s13.024",
                  m.AnimationGroup(*(m.Indicate(lab, color=st.EDGE, scale_factor=1.1)
                                     for lab in plate.men_labels)),
                  m.AnimationGroup(*(m.Indicate(lab, color=st.EDGE, scale_factor=1.1)
                                     for lab in plate.women_labels)),
                  m.Indicate(plate.line, color=st.EDGE, scale_factor=1.0),
                  cues=("the small Lines were Men", "the Points Women", "that single Straight Line"))
        self.line("s13.025",
                  m.AnimationGroup(m.Create(plate.eyes, run_time=1.0),
                                   m.Create(plate.v_arrows, run_time=1.0),
                                   m.Write(plate.caption, run_time=2.4)),
                  m.Indicate(plate.caption[3], color=st.EDGE, scale_factor=1.0),
                  cues=("limited to a Point;", "anything but a Point."))

        # a Man's view: a Man, a Woman, a boy, and a thing in turn at one place; one point each time
        self.clear_shot()
        self.shot(p(0.0, 0.0), 6.4)
        viewer = ll.Linelander("man", x=-0.9, length=0.45)
        demo = ll.LineWorld([viewer], king_x=None)
        self.add(demo)
        near = viewer.extent()[1] + 0.40
        r_core = ll.Linelander("woman").extent()[1]
        v_man = ll.Linelander("man", x=near + 0.21, length=0.42)
        v_woman = ll.Linelander("woman", x=near + r_core)
        v_boy = ll.Linelander("boy", x=near + 0.10, length=0.20)
        v_thing = m.Line(p(near, LINE_Y), p(near + 0.3, LINE_Y))
        v_thing.set_stroke(st.STONE, width=st.shot().sw(2.0), opacity=0.6)
        v_thing.set_z_index(st.Z.FIGURE)
        view = LineSight(viewer, demo, label="a Man\u2019s view", also=[v_thing]).attach(self)
        q1, q1_in = self._screen_quote(
            "Man, woman, child, thing\u2014each was a Point to the eye of a Linelander.")
        self.line("s13.026",
                  m.AnimationGroup(q1_in, view.show(), m.FadeIn(v_man, run_time=0.3)),
                  m.AnimationGroup(m.FadeOut(v_man, run_time=0.25), m.FadeIn(v_woman, run_time=0.25)),
                  m.AnimationGroup(m.FadeOut(v_woman, run_time=0.25), m.FadeIn(v_boy, run_time=0.25)),
                  m.AnimationGroup(m.FadeOut(v_boy, run_time=0.25), m.FadeIn(v_thing, run_time=0.25)),
                  m.Indicate(view.pips[1], color=st.EDGE, scale_factor=1.3),
                  cues=("Man,", "woman,", "child,", "thing\u2014each", "a Point to the eye"))

        # only voices differ: a Man, a Woman, and a boy in a row, each voice a small waveform
        demo_shot = st.Shot(6.4)
        trio_man = ll.Linelander("man", x=near + 0.21, length=0.42)
        trio_woman = ll.Linelander("woman", x=trio_man.extent()[1] + 0.26 + r_core)
        trio_boy = ll.Linelander("boy", x=trio_woman.extent()[1] + 0.26 + 0.10, length=0.20)
        trio = m.VGroup(trio_man, trio_woman, trio_boy)
        wy = LINE_Y + 0.22

        def wave(cycles: float, x: float) -> m.VMobject:
            w = dg.waveform(cycles, width=0.22, height=0.10, shot=demo_shot)
            return w.move_to(p(x, wy))

        tm_n, tm_s = trio_man.ends()
        wave_bass = wave(2, tm_n[0])
        wave_tenor = wave(3, tm_s[0])
        wave_soprano = wave(5, trio_woman.x)
        wave_boy = wave(4, trio_boy.x)
        self.line("s13.027",
                  m.AnimationGroup(m.FadeOut(v_thing), m.FadeIn(trio), trio_man.speak(),
                                   m.FadeIn(wave_bass), m.FadeIn(wave_tenor)),
                  m.AnimationGroup(trio_woman.speak(), m.FadeIn(wave_soprano)),
                  m.AnimationGroup(trio_boy.speak(), m.FadeIn(wave_boy)),
                  cues=("the sound of the voice", "sex", "or age"))

        # the narrow path: no one moves aside, no one passes
        self.clear_shot()
        world, square = self._conv_world()
        king = world.king
        north, south = world.neighbors(king)
        s2, s3 = south[1], south[2]
        gap23 = s3.extent()[0] - s2.extent()[1]
        mid23 = (s2.extent()[1] + s3.extent()[0]) / 2
        self.shot(at(mid23, 1.6), 1.6)
        fine = st.Shot(1.6)
        press = max(0.0, gap23 - 0.12)
        # (from S2's middle where the first cue has pressed him, as the pass arc allows for)
        aside_arrow = dg.arrow(p(s2.x + press, LINE_Y + 0.035), p(s2.x + press, LINE_Y + 0.30),
                               dashed=True, shot=fine)
        pass_arc = arc_arrow(p(s2.extent()[1] + press + 0.02, LINE_Y + 0.03),
                             p(s3.extent()[1] + 0.07, LINE_Y + 0.03), 0.24, both=False,
                             dashed=True, shot=fine)
        self.line("s13.028",
                  s2.animate(run_time=1.0).shift(press * m.RIGHT),
                  m.Succession(m.Create(aside_arrow, run_time=0.8),
                               m.FadeOut(aside_arrow, run_time=0.6)),
                  m.Succession(m.Create(pass_arc, run_time=1.0), m.Uncreate(pass_arc, run_time=0.8)),
                  cues=("occupied the whole of the narrow path",
                        "no one could move to the right or left",
                        "no Linelander could ever pass another."), pause=0)
        self.beat(0.45, s2.animate(run_time=0.45).shift(-press * m.RIGHT),
                  square.animate(run_time=0.45).shift(0.3 * m.UP))

        # "Once neighbors, always neighbors": a time-lapse, years on a tally
        tally = dg.tally(0, p(5.55, 3.05), capacity=12, shot=SCREEN)
        self.add_to_screen(tally)
        q2, q2_in = self._screen_quote("Once neighbors, always neighbors.")
        # (0.25 u south of the gap's middle, so the Square's raised corner stays out of frame)
        self.line("s13.029",
                  m.AnimationGroup(q2_in, self.zoom(3.2, at(mid23 + 0.25, 3.2), run_time=1.2),
                                   world.start_motion(speed=3.2, amplitude=0.6),
                                   m.LaggedStart(*(tally.reveal(i) for i in range(0, 4)),
                                                 lag_ratio=0.5, run_time=1.8)),
                  cues=("Once neighbors",))
        self.bed("chirps", fade=0.3, at=self.word_time("Once neighbors"))
        t_bond = self.predict("s13.030", "like marriage with us.")
        shift_then = world.offset(t_bond) - world.offset()  # where the row will be at the cue
        bond_arc = arc_arrow(p(s2.x + shift_then, LINE_Y + 0.04),
                             p(s3.x + shift_then, LINE_Y + 0.04), 0.20, shot=st.Shot(3.2))
        self.line("s13.030",
                  m.AnimationGroup(m.Create(bond_arc, run_time=1.0), world.add_rider(bond_arc),
                                   m.LaggedStart(*(tally.reveal(i) for i in range(4, 8)),
                                                 lag_ratio=0.5, run_time=1.6)),
                  cues=("like marriage with us.",))
        self.line("s13.031",
                  m.Succession(m.AnimationGroup(
                      m.LaggedStart(*(tally.reveal(i) for i in range(8, 12)), lag_ratio=0.5,
                                    run_time=1.2),
                      s3.vanish(1.2), m.FadeOut(bond_arc, run_time=1.2)), world.halt()),
                  cues=("till death did them part.",))
        self.bed_stop("ambience", fade=0.3, at=self.word_time("part.", edge="end"))

        # ¶ 10  The dreary life and the cheerful King; the delicate question.
        self.clear_shot()
        world, square = self._conv_world(square_up=0.3)
        king = world.king
        self.shot(LINE_K, 6.4)
        self.line("s13.032",
                  m.AnimationGroup(square.animate.shift(0.3 * m.DOWN), square.eye_to(0.7)),
                  m.Succession(king.luster_to(1.3, run_time=0.4), king.luster_to(1.05, run_time=0.4),
                               king.luster_to(1.3, run_time=0.4), king.luster_to(1.1, run_time=0.6)),
                  cues=("inexpressibly dreary;", "the vivacity and cheerfulness of the King."))
        self.line("s13.033",
                  m.Succession(*(square.animate(rate_func=m.there_and_back, run_time=1.2)
                                 .shift(0.15 * m.UP) for _ in range(2))),
                  cues=("I hesitated for some time",))
        self.line("s13.034",
                  m.AnimationGroup(square.speak(), ll.dash(VERTEX_X, "both"), square.eye_to(1.0)),
                  cues=("I plunged into it",))
        self.line("s13.035a", self.zoom(12.8, WIDE, run_time=1.2),
                  cues=("\u201cMy wives and children,\u201d",), speaker=king)
        self.line("s13.035b")
        self.line("s13.035c", king.luster_to(1.25, run_time=0.8),
                  cues=("well and happy.\u201d",), speaker=king)
        self.part_close()


# ── S13B: the distance schematic and other drawings ──────────────────────────────────────


def _burst(target: m.Mobject, scale_ref, *, r0: float = 0.05, r1: float = 0.45,
           run_time: float = 0.8) -> m.Animation:
    """A ring bursting from a screen-layer mobject's center as it is each frame (the flash of
    the far-off Lovers): `scale_ref()` gives the world units of one screen unit now."""
    unit = m.Circle(radius=1.0).points.copy()
    ring = m.VMobject()
    ring.set_points(unit * r0 + target.get_center())
    ring.set_fill(opacity=0.0).set_stroke(st.EDGE, width=1.0, opacity=0.0)
    ring.set_z_index(st.Z.OVER + 1)

    def step(mob: m.Mobject, a: float) -> None:
        k = scale_ref()
        r = (r0 + (r1 - r0) * m.rush_from(a)) * k
        mob.set_points(unit * r + target.get_center())
        mob.set_stroke(st.EDGE, width=2.0 * PXS * 100 * k, opacity=0.9 * (1.0 - a) ** 1.5)

    return m.UpdateFromAlphaFunc(ring, step, run_time=run_time, rate_func=m.linear,
                                 introducer=True, remover=True)


def _flare(target: m.Mobject, scale_ref) -> m.Animation:
    """A Lover flaring: a ring bursts from it while it brightens and settles."""
    return m.AnimationGroup(_burst(target, scale_ref),
                            m.Succession(_level_to(target, 1.8, run_time=0.25),
                                         _level_to(target, 1.0, run_time=0.55)))


def _paint_pulse(mob: m.VMobject, color=st.EDGE, *, run_time: float = 1.0) -> m.Animation:
    """A stroke turning `color` and back (a procedure on paint only, so a follower that
    rebuilds the curve's points goes on)."""
    target = np.array(m.ManimColor(color).to_rgb())
    state: dict[str, np.ndarray] = {}

    def step(_: m.Mobject, a: float) -> None:
        if "rows" not in state:
            state["rows"] = np.array(mob.stroke_rgbas, float).copy()
        t = m.there_and_back(a)
        rows = state["rows"].copy()
        rows[:, :3] = rows[:, :3] * (1 - t) + target * t
        mob.stroke_rgbas = rows

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.linear, remover=True)


def _live_draw(mob: m.Mobject, anchor: m.Mobject, scale_ref, *,
               run_time: float = 1.2) -> m.Animation:
    """Draw a hidden live screen-layer drawing from its start, kept where the layer is each
    frame (relative to `anchor`, scaled by `scale_ref()`): a procedure."""
    c0, k0 = anchor.get_center(), scale_ref()
    parts = [(leaf, (np.array(leaf.points, float) - c0) / k0, leaf.copy())
             for leaf in mob.family_members_with_points()]
    state: dict[str, bool] = {}

    def step(_: m.Mobject, a: float) -> None:
        if not state:
            state["on"] = True
            _set_level(mob, 1.0)
        k, c = scale_ref(), anchor.get_center()
        for leaf, rel, tmp in parts:
            tmp.set_points(c + rel * k)
            leaf.pointwise_become_partial(tmp, 0.0, max(1e-4, m.smooth(a)))

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.linear, remover=True)


class Schematic:
    """The distance schematic (s13.058, ¶ 18), laid out in screen units for the live screen
    layer: the Line as 400 faint `EDGE` dots, the Lover (the Wooer) a bright tick at the center,
    the two Loved Ones lustrous points 6.4 screen units left and right, a scale bar "twenty
    thousand leagues" under the right half, two voice dashes, and the three offspring beside
    the Loved Ones, all hidden until shown. It is laid on the screen where the world's Line is
    (270 px below the center), so the dissolve from the world keeps the Line in its place."""

    Y = -2.0
    SPAN = 6.4
    ROOM = 0.42   # how far the dots beyond a Loved One slide outward for the offspring

    def __init__(self) -> None:
        y = self.Y
        xs = np.linspace(-7.08, 7.08, 400)
        keep = (np.abs(xs) > 0.15) & (np.abs(np.abs(xs) - self.SPAN) > 0.09)
        xs = xs[keep]
        pts = np.column_stack([xs, np.full(len(xs), y), np.zeros(len(xs))])
        self.dots = m.PMobject(stroke_width=3.2 * PXS * 100).add_points(pts, color=st.EDGE,
                                                                         alpha=0.35)
        self.dots.set_z_index(st.Z.OVER - 1)
        self.lover = _tick_mark(p(0.0, y), 0.22, px=5.0)
        self.left = Lustrous(p(-self.SPAN, y))
        self.right = Lustrous(p(self.SPAN, y))
        bar_y = y - 0.42
        self.bar = m.VGroup(
            st.polyline([p(0.0, bar_y), p(self.SPAN, bar_y)], px=1.5, color=st.STONE, shot=SCREEN),
            st.polyline([p(0.0, bar_y - 0.07), p(0.0, bar_y + 0.07)], px=1.5, color=st.STONE,
                        shot=SCREEN),
            st.polyline([p(self.SPAN, bar_y - 0.07), p(self.SPAN, bar_y + 0.07)], px=1.5,
                        color=st.STONE, shot=SCREEN))
        self.label = st.text("twenty thousand leagues", 36, italic=True, color=st.STONE,
                             shot=SCREEN)
        self.label.move_to(p(self.SPAN / 2, bar_y - 0.14 - float(self.label.height) / 2))
        self.dash_n = _tick_mark(p(0.0, y), 0.18, px=5.0)
        self.dash_s = _tick_mark(p(0.0, y), 0.18, px=5.0)
        self.boy = _tick_mark(p(-self.SPAN - 0.17, y), 0.09, px=4.0)
        self.girl_l = Lustrous(p(-self.SPAN - 0.33, y), core=0.026, halo=0.09)
        self.girl_r = Lustrous(p(self.SPAN + 0.17, y), core=0.026, halo=0.09)
        self.base = [self.dots, self.bar, self.label, self.lover, self.left, self.right]
        self.offspring = [self.boy, self.girl_l, self.girl_r]
        self.group = m.Group(*self.base, self.dash_n, self.dash_s, *self.offspring)
        for mob in [*self.base, self.dash_n, self.dash_s, *self.offspring]:
            _set_level(mob, 0.0)
        xs_all = np.array(self.dots.points)[:, 0]
        self.beyond = (np.where(xs_all < -self.SPAN - 0.09)[0],
                       np.where(xs_all > self.SPAN + 0.09)[0])
        self.slid = 0.0

    def k(self) -> float:
        """World units per screen unit, as the schematic lies now."""
        return float(np.linalg.norm(self.right.get_center() - self.left.get_center())) / (
            2 * self.SPAN)

    def fade(self, level: float, *, run_time: float = 1.0) -> m.Animation:
        """The schematic (without dashes and offspring) to a level."""
        return m.AnimationGroup(*(_level_to(x, level, run_time=run_time) for x in self.base))

    def slide(self, to: float, *, run_time: float = 1.2) -> m.Animation:
        """The dots beyond the Loved Ones slide outward to `to` screen units (a procedure)."""
        state: dict[str, float] = {}

        def step(_: m.Mobject, a: float) -> None:
            if "s0" not in state:
                state["s0"] = state["prev"] = self.slid
            cur = state["s0"] + (to - state["s0"]) * m.smooth(a)
            d, state["prev"] = (cur - state["prev"]) * self.k(), cur
            pts = np.array(self.dots.points, float)
            left, right = self.beyond
            pts[left, 0] -= d
            pts[right, 0] += d
            self.dots.points = pts
            self.slid = cur

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                     rate_func=m.linear, remover=True)

    def reset(self) -> None:
        """At once: the offspring hidden again and the dots back in their places."""
        for mob in self.offspring:
            _set_level(mob, 0.0)
        if self.slid:
            pts = np.array(self.dots.points, float)
            left, right = self.beyond
            d = self.slid * self.k()
            pts[left, 0] += d
            pts[right, 0] -= d
            self.dots.points = pts
            self.slid = 0.0

    def run_dashes(self, *, run_time: float = 1.5) -> m.Animation:
        """Two voice dashes run from the Lover to both Loved Ones, each dot flickering as a dash
        passes; they vanish into the Loved Ones (a procedure)."""
        state: dict[str, np.ndarray] = {}

        def step(_: m.Mobject, a: float) -> None:
            if "base" not in state:
                state["base"] = np.array(self.dots.fill_rgbas, float)[:, 3].copy()
            c0, cl, cr = (x.get_center() for x in (self.lover, self.left, self.right))
            pn, ps = c0 + (cl - c0) * a, c0 + (cr - c0) * a
            half = float(np.linalg.norm(cr - c0)) * 0.09 / self.SPAN
            for dash, q in ((self.dash_n, pn), (self.dash_s, ps)):
                dash.put_start_and_end_on(q - p(half, 0.0), q + p(half, 0.0))
                _set_level(dash, 0.0 if a >= 1.0 else min(1.0, (1.0 - a) / 0.06))
            xs = np.array(self.dots.points, float)[:, 0]
            rows = np.array(self.dots.fill_rgbas, float)
            if a >= 1.0:
                rows[:, 3] = state["base"]
            else:
                w = 3.0 * half
                bump = np.exp(-((xs - pn[0]) / w) ** 2) + np.exp(-((xs - ps[0]) / w) ** 2)
                rows[:, 3] = np.minimum(1.0, state["base"] + 0.65 * np.minimum(bump, 1.0))
            self.dots.fill_rgbas = rows

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                     rate_func=m.linear, remover=True)


def _twins(shot: st.Shot) -> tuple[m.VGroup, m.VGroup, tuple[m.Mobject, m.Mobject, m.Mobject]]:
    """The Square's inference of s13.060 (in the empty upper frame at LINE_K): two points for
    the wives, a short tick and two points for the three children, a bracket joining the tick
    and one point to the left wife and the other point to the right one. Dashed (supposed) and
    solid (confirmed: "yes"); returns both and the solid girls and boy."""
    wl, wr = p(-0.92, 1.45), p(0.30, 1.45)
    boy_a, boy_b = p(-1.20, 0.98), p(-1.04, 0.98)
    gl, gr = p(-0.72, 0.98), p(0.30, 0.98)
    brackets = [[p(-0.92, 1.39), p(-0.92, 1.22)], [p(-1.12, 1.22), p(-0.72, 1.22)],
                [p(-1.12, 1.22), p(-1.12, 1.04)], [p(-0.72, 1.22), p(-0.72, 1.04)],
                [p(0.30, 1.39), p(0.30, 1.04)]]
    r = 0.045
    dashed = m.VGroup(dg.dashed_circle(wl, r, shot=shot), dg.dashed_circle(wr, r, shot=shot),
                      dashed_poly([boy_a, boy_b], shot=shot),
                      dg.dashed_circle(gl, r, shot=shot), dg.dashed_circle(gr, r, shot=shot),
                      *(dashed_poly(b_, shot=shot) for b_ in brackets))

    def dot(c: np.ndarray) -> m.Mobject:
        d = m.Circle(radius=0.035).set_fill(st.STONE, opacity=1.0).set_stroke(width=0)
        return d.move_to(c)

    boy = st.polyline([boy_a, boy_b], px=3.0, color=st.STONE, shot=shot)
    girl_l, girl_r = dot(gl), dot(gr)
    solid = m.VGroup(dot(wl), dot(wr), boy, girl_l, girl_r,
                     *(st.polyline(b_, px=1.5, color=st.STONE, shot=shot) for b_ in brackets))
    for g in (dashed, solid):
        g.set_z_index(st.Z.OVER)
    return dashed, solid, (girl_l, girl_r, boy)


def _combine(chart: dg.ChordChart, *, run_time: float = 1.2) -> m.Animation:
    """`ChordChart.combine` for a chart whose parts were drawn in one by one (its sum added
    hidden): copies of the four lit waves gather into the sum as it comes up."""
    hidden = chart.sum_wave.copy()
    peels = [m.Transform(w.copy().set_stroke(st.EDGE), hidden.copy(), run_time=run_time,
                         introducer=True, remover=True) for w in chart.waves]
    show = chart.sum_wave.animate(run_time=run_time, rate_func=m.rush_into).set_stroke(opacity=1.0)
    return m.AnimationGroup(*peels, show)


class _Voices:
    """A speaker for `line` whose two voices take the given `Linelander.voice` options (its
    speed and reach). `line` plays the `speak()` of the object it is given at the line's start,
    and § 13's lines have no label to place beside him."""

    def __init__(self, lander: ll.Linelander, **options: object) -> None:
        self.lander, self.options = lander, options

    def speak(self) -> m.Animation:
        return self.lander.voice("both", **self.options)  # type: ignore[arg-type]


# ── S13B ──────────────────────────────────────────────────────────────────────────────────


class S13B(_S13Parts, LineScene):
    """¶ 11 to ¶ 18: none but Men; marriage by sound; two mouths and two eyes against one
    voice; the Four in One; the Marriage Chorus and twenty thousand leagues; twins; the King's
    fury; the long courtship and three more births."""

    section = "s13"
    start_width = 12.8
    start_center = (WIDE_X, fy(12.8))

    def construct(self) -> None:
        self.bed("bed_line", carry=True)
        world = self.world
        king = world.king
        world.open_gap(king, "north", 1.6, run_time=0)
        world.restroke()
        king.set_luster(1.25)
        square = fg.character("square", heading=SOUTH).move_to(CONV_SQ)
        square.set_luster(0.9)
        self.add(world, square)
        self.part_open()
        self.beat(0.6)
        wide = st.Shot(12.8)
        close = st.Shot(3.2)
        detail = st.Shot(1.6)
        north, south = world.neighbors(king)
        men_n, men_s = north[:7], south[:8]
        n8, s9, s10 = north[7], south[8], south[9]
        n_end, s_end = king.ends()

        # ¶ 11  None but Men near him: light runs out through the Men and stops at the Women.
        women_ticks = m.VGroup(*(dg.segment(p(w.x, LINE_Y + 0.12), p(w.x, LINE_Y + 0.34),
                                            shot=wide) for w in (n8, s9, s10)))

        def lights(men: list) -> m.Animation:
            return m.LaggedStart(*(m.Indicate(x, color=st.EDGE, scale_factor=1.0, run_time=0.7)
                                   for x in men), lag_ratio=0.15)

        self.line("s13.036",
                  square.eye_to(0.55, run_time=0.5),
                  m.AnimationGroup(lights(men_n), lights(men_s),
                                   m.Succession(m.Wait(1.3), m.LaggedStart(
                                       *(m.Create(t, run_time=0.4) for t in women_ticks),
                                       lag_ratio=0.3))),
                  cues=("Staggered at this answer", "there were none but Men\u2014"))
        sight = LineSight(king, world, label="the King\u2019s view").attach(self)
        count = dg.counter(0, p(3.48, -0.61), size=42, shot=SCREEN, align="center")
        count.set_fill(opacity=0.0)
        self.add_to_screen(count)
        round_arc = arc_arrow(p(s_end[0] + 0.05, LINE_Y + 0.04), p(s9.x - 0.07, LINE_Y + 0.04),
                              0.55, both=False, dashed=True, shot=wide)
        self.line("s13.037",
                  m.AnimationGroup(square.speak(), ll.dash(VERTEX_X, "both"), square.eye_to(1.0)),
                  m.AnimationGroup(_counter_fade(count, 1.0, run_time=0.3),
                                   count.count_to(8, run_time=2.4, rate_func=m.linear),
                                   m.LaggedStart(*(m.Indicate(x, color=st.EDGE, scale_factor=1.0)
                                                   for x in men_s), lag_ratio=0.3, run_time=2.4)),
                  sight.show(),
                  m.Succession(m.Create(round_arc, run_time=0.8), m.Uncreate(round_arc, run_time=0.6)),
                  cues=("\u201cPardon me,", "at least half a dozen intervening individuals",
                        "neither see through", "nor pass by?"))
        bracket = dashed_poly([p(s_end[0] + 0.04, LINE_Y - 0.10), p(s_end[0] + 0.04, LINE_Y - 0.20),
                               p(s9.x, LINE_Y - 0.20), p(s9.x, LINE_Y - 0.10)], shot=wide)
        self.line("s13.038", m.Create(bracket, run_time=1.0),
                  cues=("proximity is not necessary",), pause=0)
        self.beat(1.2, sight.hide(run_time=0.6), m.FadeOut(bracket, run_time=0.6),
                  _counter_fade(count, 0.0, run_time=0.6), m.FadeOut(women_ticks, run_time=0.6))
        self.remove_from_screen(count)

        # ¶ 12  Marriage by sound: the Universe empties in supposition, then the voices pass.
        self.line("s13.039a", king.luster_to(1.4, run_time=0.3),
                  cues=("so absurd a question?\u201d",), speaker=king)
        self.line("s13.039b")
        others = [x for x in world.members if x is not king]
        from_edges = sorted(others, key=lambda x: -abs(x.x - king.x))
        self.line("s13.040",
                  m.LaggedStart(*(x.animate.dim(0.15) for x in from_edges), lag_ratio=0.03,
                                run_time=1.6),
                  cues=("the Universe would soon be depopulated.",), speaker=king)
        wives = (n8, s9, s10)
        self.line("s13.041",
                  m.AnimationGroup(*(x.animate.dim(1.0) for x in others), run_time=0.6),
                  m.AnimationGroup(king.voice("bass", reach=None), king.voice("tenor", reach=None),
                                   m.Succession(m.Wait(0.42),
                                                m.AnimationGroup(*(w.luster_to(1.3, run_time=0.4)
                                                                   for w in wives)),
                                                m.Wait(1.4),
                                                m.AnimationGroup(*(w.luster_to(1.0, run_time=1.0)
                                                                   for w in wives)))),
                  cues=("No, no;", "the union of hearts;"), speaker=king)
        self.line("s13.042", flash(p(VERTEX_X, LINE_Y), 0.2),
                  cues=("ignorant of this.",), speaker=king)
        self.line("s13.043", self.zoom(3.2, KING_CLOSE, run_time=2.4),
                  cues=("I will instruct you",), speaker=king)
        self.line("s13.044",
                  m.AnimationGroup(king.voice("bass"), king.voice("tenor")),
                  flash(p(VERTEX_X, LINE_Y), 0.12),
                  cues=("the faculty of sound", "the sense of hearing."), speaker=king)

        # ¶ 13  Two mouths, two eyes, two voices; the Square's one. (The waveforms lie under the
        # Line: above it, the Square's corner takes the place over the King's north end.)
        wave_y = LINE_Y - 0.12
        sq_wave_x = -0.66
        # At KING_DETAIL the voices run at the speed on screen that 12 u/s has at LINE width,
        # as far in the same 0.5 s. At 12 u/s a dash crossed the frame's half in one or two
        # frames and read as a flicker, not as a voice running from his end.
        slow = {"speed": ll.VOICE_SPEED * detail.width / st.LINE,
                "reach": 6.0 * detail.width / st.LINE}
        wave_bass_k = dg.waveform(2, width=0.32, height=0.09, shot=detail).move_to(p(n_end[0], wave_y))
        wave_tenor_k = dg.waveform(3, width=0.32, height=0.09, shot=detail).move_to(p(s_end[0], wave_y))
        # line() stretches a cue's group to its phrase, every part with it. "a bass at one" lasts
        # 1.70 s, which would slow a 1.0 s group's 0.5 s bass to 0.85 s (1.76 u/s). The bass
        # wave's fade runs 2.0 s, so the group is not stretched, and the bass runs at 3 u/s like
        # the tenor, whose 1.01 s phrase stretches its group by only 1 %
        self.line("s13.045",
                  m.AnimationGroup(self.zoom(1.6, KING_DETAIL, run_time=1.2),
                                   flash(n_end, 0.08, shot=detail), flash(s_end, 0.08, shot=detail)),
                  m.AnimationGroup(m.Indicate(king.eyes[0], color=st.EYE, scale_factor=1.8),
                                   m.Indicate(king.eyes[1], color=st.EYE, scale_factor=1.8)),
                  m.AnimationGroup(m.FadeIn(wave_bass_k, run_time=2.0),
                                   king.voice("bass", shot=detail, **slow)),
                  m.AnimationGroup(m.FadeIn(wave_tenor_k), king.voice("tenor", shot=detail, **slow)),
                  cues=("two mouths or voices", "two eyes", "a bass at one", "a tenor at the other"),
                  speaker=king)
        missing_tenor = dg.waveform(3, width=0.24, height=0.09, dashed=True, shot=detail)
        missing_tenor.move_to(p(sq_wave_x, wave_y))
        self.line("s13.046",
                  m.AnimationGroup(self.pan(p(-0.3, fy(1.6)), run_time=1.2), m.Create(missing_tenor)),
                  cues=("unable to distinguish your tenor",),
                  speaker=_Voices(king, shot=detail, **slow))
        wave_square = dg.waveform(2, width=0.24, height=0.09, shot=detail).move_to(p(sq_wave_x, wave_y))
        self.line("s13.047",
                  m.AnimationGroup(square.speak(), ll.dash(VERTEX_X, "both", shot=detail, **slow),
                                   m.FadeOut(missing_tenor), m.FadeIn(wave_square)),
                  self.zoom(3.2, KING_CLOSE, run_time=1.2),
                  cues=("but one voice", "had two."))
        self.line("s13.048a", king.luster_to(1.3, run_time=0.5),
                  cues=("\u201cThat confirms my impression,\u201d",), speaker=king)
        self.line("s13.048b")
        self.line("s13.048c",
                  wave_square.animate(run_time=0.8).shift(0.10 * m.DOWN + 0.20 * m.LEFT),
                  square.eye_to(0.55, run_time=0.6),
                  m.AnimationGroup(m.FadeOut(wave_square), m.FadeOut(wave_bass_k),
                                   m.FadeOut(wave_tenor_k), square.eye_to(1.0), run_time=0.8),
                  cues=("not a Man", "a feminine Monstrosity with a bass voice", "But to continue."),
                  speaker=king)

        # ¶ 14  Two wives; the Four in One as a chord chart in the empty upper frame.
        self.line("s13.050a",
                  self.zoom(12.8, WIDE, run_time=2.4),
                  m.AnimationGroup(king.voice("bass", reach=7.5, fade=False, shot=wide),
                                   king.voice("tenor", reach=7.5, fade=False, shot=wide)),
                  cues=("\u201cNature herself", "two wives\u2014\u2014\u201d"), speaker=king)
        self.line("s13.050b", m.AnimationGroup(square.speak(), ll.dash(VERTEX_X, "both")),
                  cues=("\u201cWhy two?\u201d",))
        self.line("s13.050c", king.luster_to(1.35, run_time=0.4),
                  cues=("affected simplicity",), speaker=king)
        self.line("s13.050d")
        chart = dg.ChordChart(shot=wide)
        chart.shift(p(WIDE_X - float(chart.waves.get_center()[0]),
                      3.65 - float(chart.waves[0].get_center()[1])))
        chart.sum_wave.set_stroke(opacity=0.0)
        self.add(chart.sum_wave)
        self.line("s13.051",
                  m.AnimationGroup(m.Create(chart.waves, lag_ratio=0.15, run_time=1.4),
                                   m.Write(chart.names, run_time=1.4)),
                  m.AnimationGroup(chart.light("Bass", "Tenor"), king.voice("bass"), king.voice("tenor")),
                  m.Succession(chart.light("Soprano", "Contralto", run_time=0.6),
                               _combine(chart, run_time=1.2)),
                  cues=("the Four in One", "the Bass and Tenor of the Man",
                        "the Soprano and Contralto of the two Women?\u201d"), speaker=king)
        drop = chart.drop("Contralto")
        lopsided = chart.extras[-1]
        add_three = chart.add(6, dashed=True)
        # the supposed fifth wave centered between the Bass wave and the ragged sum (half a gap
        # under the Bass, its crests met the Bass wave's troughs); its fade reads its place
        # when it begins
        fifth, ragged = chart.extras[-2], chart.extras[-1]
        mid = (float(chart.wave("Bass").get_bottom()[1]) + float(ragged.get_top()[1])) / 2
        fifth.shift((mid - float(fifth.get_center()[1])) * m.UP)
        self.line("s13.052",
                  m.AnimationGroup(square.speak(), ll.dash(VERTEX_X, "both")),
                  drop,
                  m.AnimationGroup(add_three, lopsided.animate(run_time=0.5).set_stroke(opacity=0.0)),
                  cues=("\u201cBut supposing,\u201d", "one wife", "three?\u201d"))
        self.line("s13.053a", chart.restore(run_time=0.4),
                  cues=("\u201cIt is impossible,\u201d",), speaker=king)
        self.line("s13.053b")
        sum_readout = dg.readout("2 + 1 = 5", p(WIDE_X + 3.7, 3.05), size=42, shot=wide)
        x_lo, x_hi = WIDE_X - 6.6, WIDE_X + 6.6
        line_flash = m.Line(p(x_lo, LINE_Y), p(x_hi, LINE_Y)).set_stroke(
            st.EDGE, width=wide.sw(2.5), opacity=0.9)
        line_flash.set_z_index(st.Z.OVER)
        self.line("s13.053c",
                  m.Succession(m.FadeIn(sum_readout, run_time=0.4),
                               sum_readout.animate(run_time=0.6).set_fill(st.STONE, opacity=0.4),
                               m.FadeOut(sum_readout, run_time=0.4)),
                  m.ShowPassingFlash(line_flash, time_width=0.35, run_time=1.6),
                  cues=("two and one should make five", "see a Straight Line.\u201d"), speaker=king)
        chart_parts = [chart.waves, chart.names, chart.sum_wave, *chart.extras]
        self.line("s13.054",
                  square.speak(rings=1),
                  m.AnimationGroup(*(m.FadeOut(x) for x in chart_parts), king.speak(),
                                   square.animate(run_time=0.8).shift(0.3 * m.UP)),
                  cues=("I would have interrupted him;", "he proceeded as follows:"))

        # ¶ 15  The Marriage Chorus on the music's clock: 50 pulses, the 51st held while the four
        # voices sound, 50 more; twenty thousand leagues as a schematic.
        t_hit = self.predict("s13.056", "sends forth")
        self.bed("chorus", hit_at=t_hit, fade=2, then="bed_line")
        pulse = dg.counter(0, p(0.0, 4.0 - 110 * PXS), size=42, shot=SCREEN, align="center")
        pulse.set_fill(opacity=0.0)
        self.add_to_screen(pulse)
        world.start_dance(t_hit - ll.CHORUS_FREEZE, amplitude=0.25, counter=pulse)
        self.line("s13.055",
                  king.luster_to(1.2, run_time=0.6),
                  _counter_fade(pulse, 1.0, run_time=0.4),
                  cues=("a Law of Nature compels us", "which continues"), speaker=king)
        self.line("s13.056", world.strain(run_time=4.0), cues=("sends forth",), speaker=king)
        triples = [(north[4], n8, south[10]), (south[1], north[8], s9), (south[5], north[9], s10)]
        self.line("s13.057",
                  m.AnimationGroup(*(m.Succession(f.luster_to(1.45, run_time=0.4),
                                                  f.luster_to(1.1, run_time=0.8))
                                     for tr in triples for f in tr)),
                  cues=("all our marriages are made.",), speaker=king)
        s5 = south[4]
        s5_x = s5.x - world.offset()
        sch = Schematic()
        self.add_to_screen(sch.group, live=True)
        k_ref = sch.k
        self.line("s13.058",
                  m.AnimationGroup(s5.luster_to(1.4),   # (a pan that also brings the width to 12.8,
                                   self.zoom(12.8, p(s5_x, fy(12.8)), run_time=1.5)),  # so x4 next)
                  m.AnimationGroup(s5.voice("bass", reach=None), s5.voice("tenor", reach=None),
                                   self.zoom(51.2, p(s5_x, fy(51.2)), run_time=2.4)),
                  m.AnimationGroup(m.FadeOut(world, run_time=1.0), square.vanish(1.0),
                                   sch.fade(1.0, run_time=1.0), _counter_fade(pulse, 0.0, run_time=0.5)),
                  sch.run_dashes(run_time=1.5),
                  m.AnimationGroup(_flare(sch.lover, k_ref), _flare(sch.left, k_ref),
                                   _flare(sch.right, k_ref)),
                  cues=("So exquisite is the adaptation", "though twenty thousand leagues away,",
                        "recognize at once", "penetrating the paltry obstacles of distance,",
                        "Love unites the three."), speaker=king)
        world.stop_dance()
        self.line("s13.059",
                  m.AnimationGroup(m.LaggedStart(_level_to(sch.boy, 0.6, run_time=0.8),
                                                 _level_to(sch.girl_l, 0.6, run_time=0.8),
                                                 lag_ratio=0.4),
                                   _level_to(sch.girl_r, 0.6, run_time=0.8),
                                   sch.slide(Schematic.ROOM, run_time=1.2), run_time=1.2),
                  m.AnimationGroup(*(_level_to(x, 1.0, run_time=0.5) for x in sch.offspring)),
                  cues=("a threefold Male and Female offspring", "takes its place in Lineland,"),
                  pause=0)
        self.beat(0.3, *(_level_to(x, 0.0, run_time=0.25)
                         for x in [*sch.base, *sch.offspring]))

        # ¶ 16  "Must one wife then always have twins?"
        self.clear_shot(sch.group)
        world, square = self._conv_world(square_up=0.3)
        king = world.king
        north, south = world.neighbors(king)
        n8, s9 = north[7], south[8]
        self.shot(LINE_K, 6.4)
        twins_d, twins_s, (girl_l_s, girl_r_s, boy_s) = _twins(st.Shot(6.4))
        self.line("s13.060",
                  m.AnimationGroup(square.animate(run_time=0.3).shift(0.3 * m.DOWN), square.speak(),
                                   ll.dash(VERTEX_X, "both")),
                  m.Create(twins_d, lag_ratio=0.1, run_time=1.2),
                  cues=("\u201cWhat!", "always have twins?\u201d"))

        # ¶ 17  "Bass-voiced Monstrosity!": fury; the inference confirmed.
        self.line("s13.062a",
                  sfx.effect("chirrup", gain=2.0),
                  king.luster_to(1.5, run_time=0.3),
                  m.AnimationGroup(m.FadeOut(twins_d, run_time=0.6), m.FadeIn(twins_s, run_time=0.6)),
                  cues=("\u201cBass-voiced", "Monstrosity!", "yes,\u201d"), speaker=king)
        self.line("s13.062b")
        self.line("s13.063",
                  m.AnimationGroup(m.Indicate(girl_l_s, color=st.EDGE, scale_factor=1.4),
                                   m.Indicate(girl_r_s, color=st.EDGE, scale_factor=1.4)),
                  m.Indicate(boy_s, color=st.EDGE, scale_factor=1.4),
                  cues=("two girls", "every boy?"), speaker=king)
        self.line("s13.064",
                  m.AnimationGroup(m.FadeOut(twins_s), king.luster_to(1.5, run_time=0.4)),
                  cues=("the very Alphabet of Nature?\u201d",), speaker=king)
        self.line("s13.065",
                  king.luster_to(1.5, run_time=0.2),
                  m.AnimationGroup(king.luster_to(1.0, run_time=4.0),
                                   m.Succession(m.Wait(0.8), square.eye_to(1.25, run_time=0.4),
                                                square.eye_to(1.0, run_time=0.6), m.Wait(0.6),
                                                square.eye_to(1.25, run_time=0.4),
                                                square.eye_to(1.0, run_time=0.6))),
                  m.AnimationGroup(square.speak(), ll.dash(VERTEX_X, "both")),
                  cues=("He ceased, speechless for fury;", "some time elapsed",
                        "resume his narrative."), pause=0)
        self.beat(2.0, self.zoom(12.8, WIDE, run_time=1.6),
                  square.animate(run_time=1.6).shift(0.3 * m.UP))

        # ¶ 18  The long courtship: a tally of weeks; the chart follows the music to the lock.
        t_lock = self.predict("s13.074", "exact harmony")
        self.bed("courtship", hit_at=t_lock, fade=3)
        # The locked chord holds 4.8 s and is gone 6.3 s after the hit, so with the hit on
        # "exact harmony" it ends with s13.074 and the section's last line and pause had no
        # music; the cue sheet has it hold and fade through the section pause. Lineland's
        # drone comes back under the chord's release, on a layer of its own so the chord is not
        # cut, from bar 17 of bed_line (four bars of drone alone, then the long A3 under
        # "births."), and fades with the part.
        self.bed("bed_line", layer="music2", fade=3.0, at=t_lock + 4.5, offset=16 * 2 * 60 / 72)
        tally = dg.tally(0, p(5.4, 3.25), capacity=24, shot=SCREEN)
        self.add_to_screen(tally)
        bachelors = [north[3], south[2], south[6]]
        self.line("s13.066",
                  m.LaggedStart(*(m.Succession(b.luster_to(1.35, run_time=0.4),
                                               b.luster_to(1.0, run_time=0.8)) for b in bachelors),
                                lag_ratio=0.3),
                  cues=("every bachelor among us",), speaker=king)
        self.line("s13.067",
                  m.LaggedStart(*(tally.reveal(i) for i in range(0, 5)), lag_ratio=0.3, run_time=1.6),
                  cues=("the process is by most of us",), speaker=king)
        s2 = south[1]
        embrace = m.VGroup(arc_arrow(p(s2.x, LINE_Y + 0.05), p(n8.x, LINE_Y + 0.05), 2.2, shot=wide),
                           arc_arrow(p(s2.x, LINE_Y + 0.05), p(s9.x, LINE_Y + 0.05), 0.9, shot=wide))
        self.line("s13.068",
                  m.AnimationGroup(flash(s2.get_center(), 0.25), flash(n8.get_center(), 0.25),
                                   flash(s9.get_center(), 0.25)),
                  m.Succession(m.Create(embrace, run_time=1.0), m.FadeOut(embrace, run_time=0.8)),
                  cues=("at once to recognize", "a reciprocal and perfectly harmonious embrace."),
                  speaker=king)
        sch.reset()
        court = dg.ChordChart(shot=SCREEN)
        court.shift(p(-float(court.waves.get_center()[0]), 3.35 - float(court.waves[0].get_center()[1])))
        court.set_state((38, -45, 22))
        _set_level(court, 0.0)
        self.add_to_screen(court)
        self.line("s13.069",
                  m.AnimationGroup(m.FadeOut(world, run_time=1.0), square.vanish(1.0),
                                   sch.fade(1.0, run_time=1.0), _level_to(court, 1.0, run_time=1.2),
                                   m.LaggedStart(*(tally.reveal(i) for i in range(5, 10)),
                                                 lag_ratio=0.3, run_time=1.6)),
                  cues=("the courtship is of long duration.",), speaker=king)
        self.line("s13.070",
                  m.AnimationGroup(court.show_state((0, 0, 22)), _level_to(sch.left, 1.0, run_time=0.6),
                                   _level_to(sch.right, 0.5, run_time=0.6)),
                  m.AnimationGroup(court.show_state((0, -45, 22)), _level_to(sch.left, 0.5, run_time=0.6)),
                  court.show_state((0, -30, 30)),
                  cues=("accord with one of the future wives", "not, at first, with either;",
                        "may not quite harmonize."))
        self.line("s13.071",
                  m.AnimationGroup(tally.reveal(10), court.show_state((38, -45, 22))),
                  cues=("every weekly Chorus",))
        court.follow(t_lock, tally=tally, first_mark=11,
                     pulse=[sch.lover, sch.left.core, sch.right.core])
        self.line("s13.072",
                  _paint_pulse(court.wave("Contralto")),
                  _paint_pulse(court.wave("Bass")),
                  cues=("the less perfect", "the more perfect."))
        self.line("s13.073")
        y = Schematic.Y + 0.06
        duplicate = m.VGroup(arc_arrow(p(0.0, y), p(-Schematic.SPAN, y), 0.6, shot=SCREEN),
                             arc_arrow(p(0.0, y), p(Schematic.SPAN, y), 0.6, shot=SCREEN))
        _set_level(duplicate, 0.0)
        self.add_to_screen(duplicate, live=True)
        self.line("s13.074",
                  m.AnimationGroup(*(_level_to(x, 1.0, run_time=0.6)
                                     for x in (sch.lover, sch.left, sch.right))),
                  m.AnimationGroup(_flare(sch.lover, k_ref), _flare(sch.left, k_ref),
                                   _flare(sch.right, k_ref)),
                  _live_draw(duplicate, sch.lover, k_ref, run_time=1.2),
                  cues=("the three far-off Lovers", "exact harmony,", "a duplicate embrace;"))
        court.unfollow()
        q3, q3_in = self._screen_quote(
            "and Nature rejoices over one more marriage and over three more births.")
        self.line("s13.075",
                  m.AnimationGroup(m.FadeOut(court), m.FadeOut(tally), q3_in),
                  m.AnimationGroup(m.LaggedStart(*(_level_to(x, 1.0, run_time=0.6)
                                                   for x in sch.offspring), lag_ratio=0.3),
                                   sch.slide(Schematic.ROOM, run_time=1.2), run_time=1.2),
                  cues=("and Nature rejoices", "three more births.\u201d"))
        self.part_close()
