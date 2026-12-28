"""§ 20, How the Sphere encouraged me in a Vision.

Two parts (script/s20.md; docs/rulings.md 13), both `FlatScene`s, cut at the paragraph boundary
s20.022 / s20.023a:

- S20A (s20.000 to s20.022): the night at home. The Square fills the study doorway and tells
  his Wife an invented tale, played as an imagined Square sliding south through the cellar's
  trap door under a faint field of southward arrows; the Wife insists he is ill; in his chamber
  he twice fails to sweep a Cube out of a square and holds to the words "Upward, and yet not
  Northward", which repeat like a charm as his eye closes; the frame empties into the
  Vacuum's black. The dream: the Square and the Sphere glide toward a speck (the Square's
  strip shows one pip that never grows), stop, and twenty of his diagonals measure the
  distance; the ladder of worlds above the Point; the Point alone, zooming in changing
  nothing; the Sphere's lesson; a slow push toward the speck.
- S20B (s20.023a to s20.049b): the Point's tinkling hymn; "He means himself"; "It fills all
  Space" floods the frame; the Square asks to startle it, raises his voice, and harangues it,
  his words drawn round the Point until "Hush, hush" freezes the drawing; the Point beams
  brighter, the Square's own rings coming back into it; the two leave the God of Pointland;
  floating back, the Sphere sweeps a tesseract and a five-cube out of a cube; the dream fades
  to the house, faint, the Square asleep in his chamber (where § 21 opens).

Draft:  python tools/draft.py S20A   (and S20B)
Mix:    python tools/check_mix.py S20A
"""

from __future__ import annotations

import numpy as np
import manimgx as m

from flatland import cards, cast
from flatland import diagram as dg
from flatland import figures as fg
from flatland import pointland
from flatland import space as sp
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_CLEAR
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180


def H(x: float, y: float) -> np.ndarray:
    """A point in the Square's house units (bible § 3.2; the house's center is (-558, 38))."""
    return p(-558.0 + x, 38.0 + y)


# ── standard frames (script/s20.md) ─────────────────────────────────────────────────────
F_ROOM = p(-557.2, 39.8)            # ROOM: the study, its door, and the Hall
F_HOUSE = p(-558.0, 38.3)           # HOUSE: the whole house with the cellar
F_BED = H(3.8, 3.6)                 # width 8: the chamber lower left, the memory corner right
BED_WIDTH = 8.0

# ── the home (house units) ──────────────────────────────────────────────────────────────
STUDY = H(1.05, 3.25)               # the study anchor, where § 19 left the Square
DOORWAY = H(1.20, 2.25)             # the Square blocking the study door (0.90 u gap)
WIFE_HALL = H(1.20, 0.65)           # where § 19 left the Wife, a step short of the door
WIFE_DOOR = H(1.20, 0.95)           # her front point 0.3 u from his south vertex
WIFE_NEAR = H(1.20, 1.10)           # 0.15 u nearer (s20.005)
WIFE_OUT = H(1.60, -2.70)           # down the Hall, below the frame (never into the passage)
TRAP = H(2.35, -3.80)               # the imagined Square in the trap doorway, side first
CELLAR = H(2.35, -4.30)             # ... slid south into the cellar
STUDY_EAST = H(1.70, 2.95)          # 0.1 u short of the study_bedroom door
GLASS_AT = H(0.21, 3.60)            # the empty half-hour glass (§ 15 to § 20)
FALLEN_AT = H(1.80, 3.60)           # the tablet on the floor (§ 17, `TF`)
SOUTH_AREA = (-564.0, 32.0, -552.0, 45.0)
MEM = H(6.20, 3.40)                 # the memory corner, beyond the roof's east end
MEM_END = H(6.20, 4.20)             # ... the imagined square slid 0.8 u North
QUOTE_AT = H(3.80, 5.35)            # the empty band of ground above the roof
ECHO_STEP = (0.38, 0.34)            # the charm's echoes, one under the other (u at F_BED)

# ── the dream ───────────────────────────────────────────────────────────────────────────
M = p(3015.0, 0.0)                  # the Point, far from the town
SQ_START, SP_START = p(2978.0, 0.0), p(2978.0, 1.6)
SQ_LEG1, SP_LEG1 = p(2984.0, 0.0), p(2984.0, 1.6)
SQ_LEG2, SP_LEG2 = p(2991.0, 0.0), p(2991.0, 1.6)
SQ_STOP, SP_STOP = p(2994.9, 0.0), p(2994.9, 1.6)   # his front vertex at p(2995.4, 0)
DIAG_A, DIAG_B = p(2995.4, 0.0), p(3015.4, 0.0)       # twenty diagonals of 1.0 u
THUMBS = ((2, p(3015.0, 4.8)), (1, p(3015.0, 2.4)), (3, p(3015.0, 7.2)))   # in cue order
F_STREET = p(3005.0, 1.0)           # STREET: the pair at the left, the speck at the right

# S20B
F_TALK = p(2995.5, 0.9)             # ROOM: the two visitors
SP_BACK = SP_STOP + p(-0.74, 0.31)  # the Sphere draws back 0.8 u west-north-west (s20.032c)
SQ_FWD = SQ_STOP + p(3.0, 0.0)      # the Square advances along his diagonals (s20.033)
LINE_N, LINE_S = M + p(0.0, 6.0), M + p(0.0, -6.0)   # the harangue's Line, through the Point
SQ_AWAY = SQ_FWD + p(-12.0, 0.0)    # the leaving, out of the frame's left edge
SP_AWAY = SP_BACK + p(-12.0, 0.0)
FLOAT_SQ, FLOAT_SP = p(2985.0, 0.0), p(2985.0, 1.6)  # floating back (s20.047)
NEARER = 0.25                       # the Sphere's approach to his Pupil (s20.048)
FIGURE_AT = p(2982.5, 3.85)         # the Extra-Solids, above the pair: the turning five-cube's
                                    # top 0.4 u inside the frame, its foot 0.3 u or more above
                                    # the Sphere's rim (drafted)
F_HARANGUE = p(3007.7, 1.0)         # the harangue's frame: the Sphere (drawn back) inside the
HARANGUE_WIDTH = 32.0               # left edge, the drawing round the Point inside the right,
                                    # each 1.9 u in (at STREET width 0.9 u, and the lines breathe)
HARANGUE_SIDE = 2.4                 # the square standing on the Line, and the cube's face


# ── levels (docs/sound.md § 3.3; check_mix: music at least 15 LU under every line) ──────
POINT_GAIN = -5.0                   # bed_point, in S20A and carried in S20B
BUZZ_GAIN = -5.0                    # the buzz ambience, likewise
FLARE_GAIN = -8.0                   # point_flare: at its level it swells inside s20.028a's words


# ── helpers ─────────────────────────────────────────────────────────────────────────────
def glide(fig: fg.Figure, target: np.ndarray, run_time: float, *,
          profile: str = "trapezoid") -> m.Animation:
    """A rigid glide of `fig` to `target` in exactly `run_time` seconds, without turning:
    "trapezoid" (constant speed with 0.3 s eased ends) or "smooth" (easing to rest). One
    tween planned from the figure as it stands when it begins (`Figure.walk_to` takes a speed,
    not a run time, and so cannot span a line exactly)."""
    q = np.asarray(target, dtype=float)
    return fig._move(lambda f: f._start().move_to(q, run_time=float(run_time), profile=profile))


def head(anim: m.Animation, total: float) -> m.Animation:
    """`anim` at the start of a span of `total` seconds and nothing after it: given to a line
    without cues, a short animation keeps its own length instead of being stretched over the
    whole line."""
    rest = max(0.0, float(total) - float(anim.run_time))
    return m.Succession(anim, m.Wait(rest)) if rest > 1e-3 else anim


def faint(mob: m.Mobject, k: float) -> m.Mobject:
    """Scale the stroke and fill opacity of every drawn leaf of `mob` by `k` (a faint house:
    its lines at `k`, its open doors still open, its hidden parts still hidden)."""
    for leaf in mob.family_members_with_points():
        if not isinstance(leaf, m.VMobject):
            continue
        so = float(leaf.stroke_opacity)
        if so > 0:
            leaf.set_stroke(opacity=so * k)
        fo = float(leaf.fill_opacity)
        if fo > 0:
            leaf.set_fill(opacity=fo * k)
    return mob


def shrink_field(field: m.VGroup, area: tuple[float, float, float, float], spacing: float,
                 k: float, run_time: float) -> m.Animation:
    """`world.south_field`'s arrows shrinking to `k` of their length, each about its own middle
    (s20.004's "so slight"): one tween of the field's rows, whose arrows lie on the field's
    grid (columns `spacing` apart, every other row offset by half a column)."""
    x0, y0, x1, y1 = (float(a) for a in area)
    s = float(spacing)
    ys = np.arange(y1 - s / 2, y0, -s)

    def fn(copy: m.VGroup) -> m.VGroup:
        for j, row in enumerate(copy.submobjects):
            pts = np.array(row.points, dtype=float)
            if not len(pts):
                continue
            first = x0 + s / 2 + (s / 2 if j % 2 else 0.0)
            cx = first + np.round((pts[:, 0] - first) / s) * s
            c = np.column_stack([cx, np.full(len(pts), ys[j]), np.zeros(len(pts))])
            row.set_points(c + k * (pts - c))
        return copy

    return field.animate(fn, run_time=run_time)


def spread_ring(center: np.ndarray, r0: float, r1: float, run_time: float,
                opacity: float) -> m.Animation:
    """One faint `EDGE` ring that spreads from `center` at an even pace and fades over its last
    40 % (s20.019: "his own World, his own Universe", out past the frame's edges). `dg.rings`
    eases out (`rush_from`) and fades all the way, so in s20.019's 2-unit frame its ring left
    the frame in about half a second at under a tenth of its opacity. A procedure on one
    circle, introduced and removed."""
    c = np.asarray(center, dtype=float)
    ring = m.Circle(radius=1.0, arc_center=c)
    ring.set_fill(opacity=0.0)
    ring.set_stroke(st.EDGE, width=st.shot().sw(1.5), opacity=0.0)
    ring.set_z_index(st.Z.OVER)
    unit = np.array(ring.points, dtype=float) - c

    def step(mob: m.Mobject, a: float) -> None:
        mob.set_points(c + unit * (r0 + (r1 - r0) * float(a)))
        mob.set_stroke(opacity=float(opacity) * min(1.0, (1.0 - float(a)) / 0.4))

    return m.UpdateFromAlphaFunc(ring, step, run_time=run_time, rate_func=m.linear, remover=True)


def dashed_seg(a: np.ndarray, b: np.ndarray, *, opacity: float = 1.0) -> dg.DashedPath:
    """An imagined straight line (bible § 1.4: `STONE`, dashed 6 px on 6 off, 1.5 px), drawn
    from `a` to `b` by `m.Create`."""
    return dg.DashedPath([(np.array([np.asarray(a, float), np.asarray(b, float)]), False)],
                         opacity=opacity)


def diamonds(a: np.ndarray, b: np.ndarray, count: int = 20) -> list[m.VMobject]:
    """The diagonals' diamonds one by one (`pointland.Diagonals` draws them as one path), as
    styled `STONE` outlines to brighten in turn over the row (s20.031)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    along = (b - a) / count
    half = along / 2
    side = np.array([-half[1], half[0], 0.0])
    out = []
    for i in range(count):
        p0 = a + i * along
        pts = [p0, p0 + half + side, p0 + along, p0 + half - side, p0]
        poly = st.polyline(pts, px=2.0, color=st.STONE)
        poly.set_z_index(st.Z.UNDER + 1)
        out.append(poly)
    return out


class _Timing:
    """Line timings read before a line is spoken (for run times that span words)."""

    def rel(self, line_id: str, phrase: str | None = None, edge: str = "start") -> float:
        """When a phrase of the next line is said, in seconds from the line's start."""
        return float(self.predict(line_id, phrase, edge=edge)) - float(self.time)  # type: ignore[attr-defined]

    def words_end(self, line_id: str) -> float:
        """When the next line's last word ends, in seconds from its start."""
        ln = self.book.lines[line_id]  # type: ignore[attr-defined]
        speech = self.speech(ln.text, cast.voice(ln.speaker))  # type: ignore[attr-defined]
        return float(speech.words[-1].end)


def void_background(scene: FlatScene, on: bool = True) -> None:
    """The camera's background in the Vacuum: `POINT_VOID` while the ground is faded to it
    (`on`), the scene's own background again before the lift returns. A library workaround:
    in a play computed in one batch, a camera move that begins on a later cue draws the
    static screen layer's ground at the move's end pose until the move begins (S20B: before
    s20.024's zoom the black covered only the middle half of the frame, and the `GROUND`
    background showed round it; before s20.035's camera move, a strip at the left and the
    bottom). Over a black background the displaced black ground cannot be seen. Set only
    while the frame is black, between plays."""
    scene.camera.background_color = m.ManimColor(st.POINT_VOID if on else scene.background)


def build_home(house: world.SquareHouse) -> tuple[dict[str, fg.Figure], m.Mobject, m.Mobject]:
    """The study and household as § 17 and § 19 leave them this same night (continuity pass):
    the cupboard open at 60°, one tablet in it and the other on the floor at `TF`, the empty
    glass below the cupboard; the household of "s20", each dimmed and asleep (eye 0.5)."""
    household = house.household("s20")
    for f in household.values():
        f.dim(0.5)
        f.set_eye(0.5)
    cup = house.cupboard
    cup.open(angle=60 * DEG, run_time=0)
    fallen = cup.take(cup.tablets[1])
    fallen.move_to(FALLEN_AT)
    glass = world.HourGlass(GLASS_AT, size=0.6, top=0.0)
    return household, fallen, glass


# ═════════════════════════════════════════════════════════════════════════════════════
class S20A(_Timing, FlatScene):
    """The home at night, the charm, the Vacuum, the approach, the ladder of worlds, and the
    Point alone (s20.000 to s20.022)."""

    section = "s20"
    start_width = st.ROOM
    start_center = (-557.2, 39.8)

    def construct(self) -> None:
        house = world.SquareHouse()
        household, fallen, glass = build_home(house)
        square = fg.character("square", heading=SOUTH).move_to(STUDY)
        wife = fg.character("wife", heading=NORTH).move_to(WIFE_HALL)
        self.house, self.household, self.square, self.wife = house, household, square, wife
        self.fallen, self.glass = fallen, glass

        self.part_open()            # the § 20 card, its title read over card_point
        self.beat(0.5, m.FadeIn(house, run_time=0.5),
                  *(f.appear(run_time=0.5) for f in household.values()),
                  square.appear(run_time=0.5), wife.appear(run_time=0.5),
                  m.FadeIn(fallen, run_time=0.5), m.FadeIn(glass, run_time=0.5))
        self.shot1()
        self.shot2()
        self.shot3()
        self.shot4()
        self.shot5()
        self.part_close()           # to the Vacuum's black; bed_point and buzz carried

    # ── Shot 1. Concealment at the study door (¶ 1) ─────────────────────────────────────
    def shot1(self) -> None:
        square, wife = self.square, self.wife
        self.bed("bed_home", gain=-3.0)
        self.line("s20.001",
                  wife.walk_to(WIFE_DOOR, speed=0.2, sway="tick"),
                  square.walk_to(DOORWAY, end_heading=SOUTH),
                  cues=("less than a minute for reflection",
                        "conceal my experiences from my Wife"))
        # she holds perfectly still, attentive (bible § 10: shown plainly, with dignity)
        self.line("s20.002",
                  self.zoom(st.CLOSE, H(1.20, 1.35), run_time=2.5),
                  wife.eye_to(1.2),
                  cues=("any danger from her divulging my secret",
                        "must needs be unintelligible"))

        # a cut (CLOSE to HOUSE is more than ×4): the whole house with its cellar
        self.shot(F_HOUSE, st.HOUSE)
        ghost = fg.character("square", heading=-np.pi / 4).move_to(TRAP).hypothetical(eye=True)
        self.ghost = ghost
        self.line("s20.003",
                  square.speak(),
                  ghost.appear(run_time=0.8),
                  ghost.walk_to(CELLAR, turn=False),
                  m.AnimationGroup(ghost.turn_by(np.pi / 4), ghost.eye_to(0.2)),
                  cues=("So I endeavored to reassure her", "some story, invented for the occasion",
                        "fallen through the trap-door of the cellar", "had there lain stunned"))

    # ── Shot 2. The slight attraction; to the chamber; the charm (¶ 2) ──────────────────
    def shot2(self) -> None:
        square, wife, house = self.square, self.wife, self.house
        field = world.south_field(SOUTH_AREA, spacing=2.0)
        field.set_stroke(opacity=0.25)
        self.line("s20.004",
                  m.FadeIn(field, lag_ratio=0.1, run_time=1.4),
                  shrink_field(field, SOUTH_AREA, 2.0, 1 / 3, 0.8),
                  m.AnimationGroup(self.ghost.vanish(run_time=0.8), m.FadeOut(field, run_time=0.8)),
                  cues=("The Southward attraction", "so slight", "well-nigh incredible"))

        flicker = m.Succession(square.look_to(eye=1.2, luster=1.3, run_time=0.25),
                               square.luster_to(1.0, run_time=0.25),
                               square.luster_to(1.3, run_time=0.25),
                               square.luster_to(1.0, run_time=0.25),
                               square.luster_to(1.3, run_time=0.25),
                               square.luster_to(1.0, run_time=0.25))
        self.line("s20.005",
                  self.zoom(st.ROOM, F_ROOM, run_time=2.0),
                  flicker,
                  m.AnimationGroup(wife.walk_to(WIFE_NEAR, speed=0.19, sway=None), wife.speak()),
                  cues=("but my Wife", "unusually excited", "insisted that I was ill"))

        # he goes back into the study (no adult passes an interior door on screen); she goes
        # down the Hall and out of the frame (never shown in the Women's passage, ruling 9)
        self.line("s20.006",
                  m.AnimationGroup(square.walk_to(STUDY_EAST, end_heading=EAST),
                                   wife.walk_to(WIFE_OUT, speed=1.6, sway="tick"),
                                   self.pan(p(-555.6, 40.4), run_time=2.5)),
                  cues=("retiring to my chamber",))

        # a cut, a change of place: his chamber, the bedroom (bible § 3.2), as if just come in
        self.clear_shot(house, *self.household.values(), square, self.fallen, self.glass)
        square.move_to(house.room("bedroom"))
        self.shot(F_BED, BED_WIDTH)
        attempt = fg.make("square", heading=np.pi / 4).move_to(MEM).hypothetical()
        start_outline = dg.dashed_copy(fg.make("square", heading=np.pi / 4).move_to(MEM))
        up = MEM_END - MEM
        top = [v for v in attempt.vertices() if v[1] > MEM[1]]        # its two upper corners
        trails = [dashed_seg(v, v + up) for v in top]
        slide = m.AnimationGroup(m.FadeIn(start_outline, run_time=0.1),
                                 attempt.walk_to(MEM_END, turn=False, speed=0.8 / 1.5),
                                 *(m.Create(t, run_time=1.5, rate_func=m.smooth) for t in trails))
        self.line("s20.007",
                  square.turn_to(NORTH),
                  square.eye_to(0.7, run_time=1.5),
                  attempt.appear(run_time=0.8),
                  slide,
                  cues=("When I was at last by myself", "a drowsy sensation fell on me",
                        "reproduce the Third Dimension", "the motion of a Square"))

        # the second attempt fails faster, fainter, its trail fading as it goes
        second = dg.dashed_copy(fg.make("square", heading=np.pi / 4).move_to(MEM), opacity=0.5)
        trails2 = [dashed_seg(v, v + up, opacity=0.3) for v in top]
        again = m.Succession(
            m.AnimationGroup(attempt.vanish(run_time=0.8), m.FadeOut(start_outline, run_time=0.8),
                             *(m.FadeOut(t, run_time=0.8) for t in trails)),
            m.FadeIn(second, run_time=0.2),
            m.AnimationGroup(second.animate(run_time=1.2).shift(up),
                             *(m.Create(t, run_time=1.2, rate_func=m.smooth) for t in trails2)))
        self.line("s20.008", again, cues=("not so clear",))

        q1 = cards.quotation("\u201cUpward, and yet not Northward\u201d", size=52, shot=st.shot())
        q1.move_to(QUOTE_AT)
        self.line("s20.009",
                  m.AnimationGroup(m.FadeIn(q1, run_time=0.8), m.FadeOut(second, run_time=0.8),
                                   *(m.FadeOut(t, run_time=0.8) for t in trails2)),
                  m.Succession(square.eye_to(0.95, run_time=0.5), square.eye_to(0.7, run_time=0.5)),
                  cues=("but I remembered", "firmly grasped"))

        # the charm: the words repeat, fainter and fainter, as his eye closes
        charm = cards.quotation("\u201cUpward yet not Northward\u201d", size=52, shot=st.shot())
        charm.move_to(QUOTE_AT)
        echo1 = charm.copy().scale(0.9)
        echo1.move_to(QUOTE_AT + p(0.0, -ECHO_STEP[0]))
        echo1.set_fill(opacity=0.6)
        echo2 = charm.copy().scale(0.8)
        echo2.move_to(QUOTE_AT + p(0.0, -ECHO_STEP[0] - ECHO_STEP[1]))
        echo2.set_fill(opacity=0.35)
        fade_down = m.AnimationGroup(m.FadeOut(charm, run_time=1.36),
                                     m.Succession(m.Wait(0.82), m.FadeOut(echo1, run_time=1.36)),
                                     m.Succession(m.Wait(1.64), m.FadeOut(echo2, run_time=1.36)))
        echoes = m.Succession(
            m.AnimationGroup(m.FadeIn(echo1, run_time=0.6),
                             m.Succession(m.Wait(0.4), m.FadeIn(echo2, run_time=0.6))),
            m.Wait(0.3), fade_down)
        self.bed_stop("music", fade=4)
        self.line("s20.010",
                  m.Succession(m.FadeOut(q1, run_time=0.5), m.FadeIn(charm, run_time=0.6)),
                  echoes,
                  m.AnimationGroup(square.eye_to(0.15, run_time=2.0),
                                   self.zoom(10.0, H(3.6, 3.3), run_time=2.0)),
                  cues=("So mechanically repeating", "like a charm", "a sound refreshing sleep"),
                  pause=0.0)
        # its 2.5 s pause as a beat: the frame empties into the Vacuum's black (silence)
        self.beat(2.5,
                  m.FadeOut(house, run_time=2.0),
                  *(f.vanish(run_time=2.0) for f in self.household.values()),
                  m.FadeOut(self.fallen, run_time=2.0), m.FadeOut(self.glass, run_time=2.0),
                  self.ground.fade_to(st.POINT_VOID, run_time=2.0),
                  m.Succession(m.Wait(1.7), square.vanish(run_time=0.8)))
        void_background(self)               # the frame is black now: the Vacuum's background

    # ── Shot 3. The Vacuum; the approach; twenty diagonals (¶ 3) ────────────────────────
    def shot3(self) -> None:
        self.clear_shot()
        self.shot(p(2981.0, 0.8), st.ROOM)
        square = fg.character("square", heading=EAST).move_to(SQ_START)
        sphere = fg.character("sphere", heading=EAST).move_to(SP_START)
        sphere.set_luster(0.7)
        sphere.set_glow("pearl", 0.8)          # dim and cool before his hue warms
        self.square, self.sphere = square, sphere
        self.line("s20.011", square.appear(run_time=1.5), cues=("I had a dream",))
        self.line("s20.012",
                  sphere.appear(run_time=1.2),
                  sphere.look_to(luster=1.4, gain=1.3, run_time=2.0),
                  sphere.eye_to(1.2),
                  cues=("by the side of the Sphere", "lustrous hue betokened", "perfect placability"))

        monarch = pointland.Monarch(at=M)
        self.monarch = monarch
        strip = self.sight(square, world=[monarch], fog=FOG_CLEAR, label="the Square\u2019s view",
                           cone=True)
        strip.set_backing(st.POINT_VOID)
        # the glide spans its line, so the flight runs on through the next lines' words
        t1 = self.words_end("s20.013") - self.rel("s20.013", "moving together")
        self.line("s20.013",
                  m.AnimationGroup(glide(square, SQ_LEG1, t1), glide(sphere, SP_LEG1, t1),
                                   self.pan(p(2987.0, 0.8), run_time=t1)),
                  m.AnimationGroup(m.FadeIn(monarch, run_time=0.8), strip.show()),
                  sphere.eye_to(1.3),
                  cues=("moving together", "a bright but infinitesimally small Point",
                        "directed my attention"))
        # the zoom as long as the glide: the pair stay well inside the widening frame
        t2 = self.words_end("s20.014a") - self.rel("s20.014a", "As we approached")
        self.line("s20.014a",
                  m.AnimationGroup(glide(square, SQ_LEG2, t2), glide(sphere, SP_LEG2, t2),
                                   self.zoom(st.STREET, p(3003.0, 1.5), run_time=t2)),
                  cues=("As we approached",))
        diag = pointland.diagonals(DIAG_A, DIAG_B, count=20)
        self.diag = diag
        t3 = self.rel("s20.014b", "we checked our flight")
        self.line("s20.014b",
                  m.AnimationGroup(glide(square, SQ_STOP, t3, profile="smooth"),
                                   glide(sphere, SP_STOP, t3, profile="smooth")),
                  self.unsight(),
                  m.Create(diag, lag_ratio=0.08, run_time=1.8),
                  cues=("so slight indeed", "we checked our flight", "twenty human diagonals"),
                  pause=0.0)
        # ruling 5: the hum starts quietly as they check their flight and grows there (a slow
        # fade-in); both beds 5 dB under their levels, here and in S20B, so they stay 15 LU
        # under the Sphere's and the Point's reverberant voices (check_mix)
        t_hum = self.word_time("checked our flight")
        self.bed("buzz", layer="ambience", gain=BUZZ_GAIN, fade=5.0, at=t_hum, carry=True)
        self.bed("bed_point", gain=POINT_GAIN, fade=3.0, carry=True)
        # the 2.0 s pause: the hum alone; the halo breathes once
        self.beat(2.0, monarch.pulse(gain=1.15, run_time=1.2))

    # ── Shot 4. The ladder of worlds; downward to Pointland (¶ 4) ──────────────────────
    def shot4(self) -> None:
        sphere = self.sphere
        self.line("s20.015a", speaker=sphere)
        self.line("s20.015b")
        thumbs = []
        for dim, at in THUMBS:
            t = dg.world_thumb(dim, size=2.0).move_to(at)
            thumbs.append(t)
        self.line("s20.015c",
                  *(m.FadeIn(t, shift=0.3 * m.DOWN, run_time=0.8) for t in thumbs),
                  cues=("in Flatland thou hast lived", "of Lineland thou hast received a vision",
                        "the heights of Spaceland"),
                  speaker=sphere)
        top_down = [thumbs[2], thumbs[0], thumbs[1]]         # Spaceland, Flatland, Lineland
        self.line("s20.016",
                  m.LaggedStart(*(m.Indicate(t, color=st.EDGE, scale_factor=1.0)
                                  for t in top_down), lag_ratio=0.4),
                  self.zoom(st.ROOM, p(3013.0, 1.0), run_time=3.0),
                  m.AnimationGroup(*(m.FadeOut(t, run_time=1.2) for t in thumbs)),
                  cues=("complete the range of thy experience",
                        "downward to the lowest depth of existence", "the realm of Pointland"),
                  speaker=sphere, pause=0.6)
        # a cut in the pause to POINT width on the speck: the Point alone, the black void
        self.remove(self.diag)
        self.shot(M, st.POINT)
        self.beat(0.6)

    # ── Shot 5. The Point alone (¶ 5) ───────────────────────────────────────────────────
    def shot5(self) -> None:
        sphere, monarch, square = self.sphere, self.monarch, self.square
        self.line("s20.017",
                  monarch.pulse(gain=1.15, run_time=1.2),
                  self.zoom(2.0, M, run_time=2.0),
                  cues=("Behold yon miserable creature", "the non-dimensional Gulf"),
                  speaker=sphere)

        def grow_back(v: np.ndarray) -> m.Animation:
            seg = dashed_seg(M, M + v)
            return m.Succession(m.Create(seg, run_time=0.4), m.Uncreate(seg, run_time=0.4))

        reach = 0.45
        self.line("s20.019",
                  spread_ring(M, 0.05, 1.4, 2.0, 0.15),
                  grow_back(p(reach, 0.0)),
                  grow_back(p(0.0, reach)),
                  grow_back(p(reach, reach) / np.sqrt(2)),
                  cues=("his own World, his own Universe", "Length", "Breadth", "Height"),
                  speaker=sphere)

        two_at = M + p(0.4, 0.0)
        two = dg.dashed_circle(two_at, 0.03)
        crowd = [dg.dashed_circle(two_at + 0.16 * p(np.cos(a), np.sin(a)), 0.03)
                 for a in np.linspace(0.3, 0.3 + 2 * np.pi, 5, endpoint=False)]
        self.line("s20.020",
                  m.Succession(m.FadeIn(two, run_time=0.3), m.FadeOut(two, run_time=0.7)),
                  m.LaggedStart(*(m.Succession(m.FadeIn(c, run_time=0.4), m.FadeOut(c, run_time=0.6))
                                  for c in crowd), lag_ratio=0.1),
                  m.AnimationGroup(self.zoom(st.POINT, M, run_time=2.0),
                                   monarch.pulse(gain=0.6, run_time=1.5)),
                  cues=("the number Two", "a thought of Plurality", "being really Nothing"),
                  speaker=sphere, pause=0.2)
        # a cut in the pause to STREET: the pair at the left, the diagonals, the speck
        self.shot(F_STREET, st.STREET)
        self.add(self.diag.restroke())
        self.beat(0.25)

        self.line("s20.021",
                  m.AnimationGroup(
                      self.quote("\u201cto aspire is better than to be blindly and impotently "
                                 "happy\u201d",
                                 lines=["\u201cto aspire is better than to be",
                                        "blindly and impotently happy\u201d"]),
                      monarch.beam(1.3)),
                  square.look_to(eye=1.3, luster=1.2),
                  cues=("Yet mark his perfect self-contentment", "to aspire is better"),
                  speaker=sphere)
        # over the line and on into the part's 2.0 s pause: a slow push toward the speck
        push = 2.5
        held = self.words_end("s20.022") + 0.35
        self.line("s20.022", self.zoom(st.ROOM, p(3011.0, 0.0), run_time=push), speaker=sphere,
                  pause=max(0.0, 2.0 - max(0.0, push - held)))


# ═════════════════════════════════════════════════════════════════════════════════════
class S20B(_Timing, FlatScene):
    """The Point's hymn, the harangue, the leaving, and the Extra-Solids; the faint house
    (s20.023a to s20.049b)."""

    section = "s20"
    start_width = st.POINT
    start_center = (3015.0, 0.0)

    def construct(self) -> None:
        self.ground.fade_to(st.POINT_VOID, run_time=0)      # the part opens in the Vacuum
        void_background(self)                               # (see void_background)
        self.bed("bed_point", gain=POINT_GAIN, carry=True)   # carried from S20A, as there
        self.bed("buzz", layer="ambience", gain=BUZZ_GAIN, carry=True)
        monarch = pointland.Monarch(at=M)
        monarch.gain = 1.3                                  # as S20A leaves it (s20.021)
        for halo, a in zip(monarch.halos, monarch._halo_alpha, strict=True):
            halo.set_fill(opacity=min(a * 1.3, 1.0))
        square = fg.character("square", heading=EAST).move_to(SQ_STOP)
        square.set_eye(1.3)
        square.set_luster(1.2)
        sphere = fg.character("sphere", heading=EAST).move_to(SP_STOP)
        sphere.set_glow("pearl", 1.3)
        sphere.set_luster(1.4)
        sphere.set_eye(1.3)
        diag = pointland.diagonals(DIAG_A, DIAG_B, count=20)  # shown in the wider shots only
        self.monarch, self.square, self.sphere, self.diag = monarch, square, sphere, diag
        self.add(monarch, square, sphere)
        self.part_open()                                    # 0.6 s from the black ground
        self.beat(1.2, monarch.pulse(gain=1.15, run_time=1.2))   # the speck alone, breathing
        self.shot6()
        self.shot7()
        self.shot8()
        self.shot9()
        self.shot10()
        self.shot11()
        self.shot12()
        self.shot13()
        self.shot14()
        self.part_close()                                   # the section's last part: black

    # ── Shot 6. The tinkling (¶ 6) ─────────────────────────────────────────────────────
    def shot6(self) -> None:
        monarch = self.monarch
        phrase = "a tiny, low, monotonous, but distinct tinkling"
        span = self.rel("s20.023a", "tinkling", edge="end") - self.rel("s20.023a", phrase)
        self.line("s20.023a", monarch.tinkle(max(2.0, span)), cues=(phrase,))
        self.line("s20.023b", speaker=monarch)
        self.line("s20.024", self.zoom(2.0, M, run_time=2.0), cues=("none else beside It",),
                  speaker=monarch)

    # ── Shot 7. "He means himself" (¶ 7) ───────────────────────────────────────────────
    def shot7(self) -> None:
        square, sphere = self.square, self.sphere
        self.shot(F_TALK, st.ROOM)
        self.add(self.diag.restroke())
        self.line("s20.025", square.speak(), cues=("does the puny creature mean",))
        # he turns to the Square as he answers, so that at "But hush!" both face the Point
        self.line("s20.026a", sphere.turn_to(SOUTH), speaker=sphere)
        self.line("s20.026b")
        self.line("s20.026c",
                  self.pan(p(2995.5, 1.6), run_time=3.0),
                  sphere.eye_to(1.2),
                  cues=("have you not noticed", "speak of themselves in the Third Person"),
                  speaker=sphere)
        self.line("s20.027", m.AnimationGroup(sphere.luster_to(0.9), sphere.turn_to(EAST)),
                  speaker=sphere)

    # ── Shot 8. "It fills all Space" (¶ 8) ─────────────────────────────────────────────
    def shot8(self) -> None:
        monarch = self.monarch
        self.remove(self.diag)
        self.shot(M, st.POINT)
        self.line("s20.028a", monarch.fill_space(), cues=("It fills all Space",), speaker=monarch)
        t = self.word_time("It fills all Space")
        self.sting("point_flare", at=t, gain=FLARE_GAIN)
        self.bed_gain("music", 4.0, ramp=1.0, at=t)        # +4 over the bed's own gain
        self.line("s20.028b")
        self.line("s20.028c", speaker=monarch)
        self.bed_gain("music", 0.0, ramp=3.0)

        words = ("Thinker", "Utterer", "Hearer", "Thought", "Word", "Audition")
        t0 = self.rel("s20.029", words[0])
        span = self.rel("s20.029", words[-1], edge="end") - t0
        parts: list[m.Animation] = []
        clock = 0.0
        for w in words:
            at = self.rel("s20.029", w) - t0
            if at > clock + 1e-3:
                parts.append(m.Wait(at - clock))
                clock = at
            parts.append(monarch.pulse(count=1, run_time=0.6, gain=1.3))
            clock += 0.6
        if span > clock + 1e-3:
            parts.append(m.Wait(span - clock))
        self.line("s20.029",
                  monarch.ring_back(),
                  monarch.ring_back(),
                  m.Succession(*parts),
                  monarch.beam(1.6),
                  cues=("What It thinks, that It utters", "that It hears",
                        "Thinker, Utterer, Hearer, Thought, Word, Audition", "the All in All"),
                  speaker=monarch)
        self.line("s20.030", self.zoom(5.0, M, run_time=3.0), monarch.beam(1.3), speaker=monarch)

    # ── Shot 9. "Try you" (¶ 9) ─────────────────────────────────────────────────────────
    def shot9(self) -> None:
        square, sphere = self.square, self.sphere
        self.shot(F_STREET, st.STREET)
        self.add(self.diag.restroke())
        lit = diamonds(DIAG_A, DIAG_B)
        wave = m.AnimationGroup(*(m.Succession(m.Wait(0.075 * i),
                                               m.FadeIn(d, run_time=0.3), m.FadeOut(d, run_time=0.3))
                                  for i, d in enumerate(lit)))
        self.line("s20.031",
                  square.speak(),
                  wave,
                  square.eye_to(1.3),
                  cues=("Can you not startle", "the narrow limitations of Pointland",
                        "lead it up to something higher"))
        self.line("s20.032a", speaker=sphere)
        self.line("s20.032b")
        to_square = SQ_STOP - SP_BACK
        self.line("s20.032c",
                  sphere.walk_to(SP_BACK, turn=False, speed=1.6,
                                 end_heading=float(np.arctan2(to_square[1], to_square[0]))),
                  speaker=sphere)

    # ── Shot 10. The Square advances (¶ 10) ────────────────────────────────────────────
    def shot10(self) -> None:
        square = self.square
        self.line("s20.033",
                  m.AnimationGroup(square.walk_to(SQ_FWD, turn=False, speed=3.0 / 2.7),
                                   square.look_to(luster=1.3, eye=1.4, run_time=0.8),
                                   self.pan(p(3007.0, 1.0), run_time=3.0)),
                  cues=("raising my voice to the uttermost",))

    # ── Shot 11. The harangue, drawn and frozen (¶ 11) ─────────────────────────────────
    def shot11(self) -> None:
        square = self.square
        self.line("s20.034", square.speak(rings=3, reach=2.5), cues=("Silence, silence",))
        line = dashed_seg(LINE_N, LINE_S)
        x, y = float(M[0]), float(M[1])
        # the square standing on the Line: drawn from its west side, the one lying on the Line
        s = HARANGUE_SIDE
        wide = st.Shot(HARANGUE_WIDTH)      # they come in after the move to the drawing has ended
        box = dg.DashedPath([(np.array([p(x, y - s / 2), p(x, y + s / 2), p(x + s, y + s / 2),
                                        p(x + s, y - s / 2), p(x, y - s / 2)]), False)], shot=wide)
        cube = dg.wire_cube(s, dashed=True, color=st.STONE, at=p(x + 1.5 * s + 0.6, y - 0.2),
                            shot=wide)
        self.drawing = [line, box, cube]
        end = self.words_end("s20.035")
        t_box = max(0.5, end - self.rel("s20.035", "a mere shadow"))
        t_cube = max(0.4, end - self.rel("s20.035", "as compared with"))
        # the move to the drawing widens the frame a little (32 u), so the drawn-back Sphere
        # and the cube keep 1.9 u from the edges while the next lines breathe
        self.line("s20.035",
                  square.speak(),
                  m.AnimationGroup(m.Create(line, run_time=1.0),
                                   self.zoom(HARANGUE_WIDTH, F_HARANGUE, run_time=2.0)),
                  m.Create(box, run_time=t_box, rate_func=lambda t: 0.7 * t),
                  m.Create(cube, run_time=t_cube, rate_func=lambda t: 0.4 * t),
                  cues=("you are the Nothing", "a mere speck in a Line", "a mere shadow",
                        "as compared with"))
        held = self.words_end("s20.036a") + 0.35
        freeze = m.AnimationGroup(*(d.animate(run_time=0.4).set_stroke(opacity=0.3)
                                    for d in self.drawing),
                                  square.luster_to(1.0, run_time=0.4))
        self.line("s20.036a", head(freeze, held), speaker=self.sphere)
        self.line("s20.036b")
        self.line("s20.036c",
                  m.AnimationGroup(*(m.FadeOut(d, run_time=1.0) for d in self.drawing),
                                   self.zoom(st.ROOM, p(3013.0, 0.0), run_time=2.5)),
                  cues=("mark the effect",), speaker=self.sphere)

    # ── Shot 12. The Point beams brighter (¶ 12) ───────────────────────────────────────
    def shot12(self) -> None:
        monarch = self.monarch
        # ROOM to POINT is ×3.6: 2.2 s keeps bible § 8.2's ×2 in 1.2 s at most
        self.line("s20.037",
                  m.AnimationGroup(monarch.beam(1.6), m.FadeOut(self.diag, run_time=1.0)),
                  self.zoom(st.POINT, M, run_time=2.2),
                  cues=("beamed more brightly than ever", "took up his strain again"))
        self.sting("point_flare", at=self.word_time("beamed more brightly"), gain=FLARE_GAIN)
        self.line("s20.038", speaker=monarch)
        self.line("s20.039", self.zoom(3.6, M, run_time=2.6), speaker=monarch)
        west = [p(float(M[0]) - 1.8, float(M[1]) + y) for y in (0.45, 0.0, -0.45)]
        self.line("s20.040",
                  monarch.absorb(west, run_time=2.5, lag=0.5),
                  monarch.beam(1.8),
                  cues=("Its own Thought coming to Itself", "to enhance Its happiness"),
                  speaker=monarch)
        held = self.words_end("s20.041") + 0.35
        self.line("s20.041", monarch.pulse(count=2, run_time=held), speaker=monarch)
        self.line("s20.042", monarch.ring_back(), cues=("the All in One",), speaker=monarch)
        self.line("s20.043", m.AnimationGroup(monarch.beam(1.3), self.zoom(st.POINT, M, run_time=2.0)),
                  speaker=monarch)

    # ── Shot 13. Leaving the God of Pointland (¶ 13) ───────────────────────────────────
    def shot13(self) -> None:
        square, sphere, monarch = self.square, self.sphere, self.monarch
        self.shot(F_STREET, st.STREET)
        self.add(self.diag.restroke())
        self.line("s20.044a", speaker=sphere)
        self.line("s20.044b")
        self.line("s20.044c", square.look_to(luster=1.0, eye=0.8), speaker=sphere)
        self.line("s20.045",
                  monarch.beam(1.5),
                  sphere.turn_to(WEST),
                  cues=("he accepts them as his own", "an instance of creative Power"),
                  speaker=sphere)
        # he turns, and the two glide away west together, out of the frame's left edge, the
        # glide over before the zoom begins (a zoom begun during a walk would take it over)
        turn = 2.0                                          # a half turn at 90° a second
        leave = m.AnimationGroup(square.walk_to(SQ_AWAY, speed=fg.HURRY),
                                 m.Succession(m.Wait(turn),
                                              sphere.walk_to(SP_AWAY, speed=fg.HURRY, turn=False)),
                                 m.FadeOut(self.diag, run_time=2.0))
        self.line("s20.046",
                  leave,
                  self.zoom(50.0, M, run_time=3.0),
                  cues=("Let us leave this God of Pointland", "his self-satisfaction"),
                  speaker=sphere)
        t = self.word_time("self-satisfaction", edge="end")
        self.bed_stop("music", fade=4.0, at=t)
        self.bed_stop("ambience", fade=3.0, at=t)

    # ── Shot 14. Floating back; Extra-Solids (¶ 14) ────────────────────────────────────
    def shot14(self) -> None:
        square, sphere = self.square, self.sphere
        self.clear_shot(square, sphere)
        square.move_to(FLOAT_SQ)
        sphere.move_to(FLOAT_SP)
        self.shot(p(2985.0, 2.4), st.ROOM)
        self.bed("bed_rise", fade=4.0)
        self.line("s20.047",
                  m.AnimationGroup(glide(square, FLOAT_SQ + p(-3.0, 0.0), 6.0),
                                   glide(sphere, FLOAT_SP + p(-3.0, 0.0), 6.0),
                                   self.pan(p(2982.0, 2.4), run_time=6.0)),
                  sphere.speak(rings=1),
                  square.look_to(eye=1.3, luster=1.2),
                  cues=("floated gently back to Flatland", "the mild voice of my Companion",
                        "to teach others to aspire"))
        # nearer the Square, yet clear of him: 0.26 u between his rim and the Square's vertex
        # (the script's 0.5 u would bring them into contact, and touch is feeling in Flatland)
        self.line("s20.048",
                  sphere.look_to(luster=0.8, gain=0.8, run_time=1.0),
                  sphere.look_to(luster=1.4, gain=1.3, run_time=1.5),
                  sphere.walk_to(FLOAT_SP + p(-3.0, -NEARER), turn=False, speed=NEARER / 1.2),
                  cues=("He had been angered at first", "fresh insight",
                        "acknowledge his error to a Pupil"))

        cube, _ = sp.hypercube(3, size=1.2, center=FIGURE_AT, flat=True)
        four, _ = sp.hypercube(4, size=1.2, center=FIGURE_AT, sweep=0.0, flat=True)
        five, turn5 = sp.hypercube(5, size=1.2, center=FIGURE_AT, sweep=0.0, flat=True,
                                   anchor="start")
        one = 1.0 / 15.0                                    # one frame of the draft; HARD swaps

        def swap(old: m.Mobject, new: m.Mobject) -> m.Animation:
            return m.AnimationGroup(m.FadeOut(old, rate_func=st.HARD, run_time=one),
                                    m.FadeIn(new, rate_func=st.HARD, run_time=one))

        self.line("s20.049a",
                  m.Create(cube, run_time=1.0),
                  m.Succession(swap(cube, four), four.sweep.animate(run_time=2.5).set_value(1.0)),
                  m.Succession(swap(four, five), five.sweep.animate(run_time=2.5).set_value(1.0)),
                  cues=("mysteries yet higher", "Extra-Solids by the motion of Solids",
                        "Double Extra-Solids by the motion of Extra-Solids"))
        self.line("s20.049b",
                  turn5.animate(run_time=3.0).set_value(np.pi / 3),
                  m.Wait(1.0),
                  cues=("strictly according to Analogy", "patent even to the Female Sex"),
                  pause=0.0)

        # its 3.0 s pause as a beat: the dream fades; the house returns, faint
        self.beat(1.2, m.FadeOut(five, run_time=1.2), square.vanish(run_time=1.2),
                  sphere.vanish(run_time=1.2))
        self.clear_shot()
        void_background(self, on=False)                     # in the black, before the lift returns
        self.shot(F_HOUSE, st.HOUSE)
        house = world.SquareHouse()
        household, fallen, glass = build_home(house)
        faint(house, 0.4)
        faint(fallen, 0.4)
        faint(glass, 0.4)
        wife = fg.character("wife", heading=house.apartment_heading()).move_to(
            house.room("wife_apartment"))
        wife.set_luster(1.2)                                # still and lustrous
        sleeper = fg.character("square", heading=NORTH).move_to(house.room("bedroom"))
        sleeper.set_eye(0.0)                                # asleep, as § 21 opens
        self.beat(1.8,
                  self.ground.restore(run_time=1.2),
                  m.FadeIn(house, run_time=1.2), m.FadeIn(fallen, run_time=1.2),
                  m.FadeIn(glass, run_time=1.2),
                  *(f.appear(run_time=1.2) for f in household.values()),
                  wife.appear(run_time=1.2), sleeper.appear(run_time=1.2))
