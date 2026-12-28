"""§ 21, How I tried to teach the theory of Three Dimensions to my Grandson, and with what success.

One part, `S21` (script/s21.md), a `FlatScene` with the darker lift of § 21 and § 22 (lift 3),
flat throughout. It opens on S20B's last frame (the whole house, the Square asleep in his
bedroom, the Wife in her apartment) and stays in and around the house:

- Shot 1 (s21.001 to s21.004): he wakes; the imagined gospel spreads over the town (TOWN) and
  across a cross street (STREET); back in the house he turns toward his Wife's apartment.
- Shot 2 (s21.005 to s21.008): voices in the street, the herald's rings, and the Resolution of
  the Council as official text while the camera pushes in on him.
- Shot 3 (s21.009 to s21.014): he reflects; the remembered Sphere and the failing sweep at the
  memory corner M; the Wife comes in, they talk, and he does not begin with her.
- Shot 4 (s21.015 to s21.019b): the four Sons, the small Hexagon chosen, 3³; the imagined beat of
  the Sons leading him to the Prefect.
- Shot 5 (s21.020a to s21.024b): the Wife put off and sent back to her duties; the Grandson sent
  for; the fading Spaceland images; the boy comes in.
- Shot 6 (s21.025 to s21.029): the locked lesson, the boy's tablet in the strip beside an inset of
  a Point sweeping a Line and a Line a Square.
- Shot 7 (s21.030a to s21.039): the herald again; the boy freezes, weeps, recants, and laughs.
- Shot 8 (s21.040 to s21.044): the movable Square shaken in the plane, the camera flat and still;
  the boy unlocks the door and runs; the Square alone.

Draft:  python tools/draft.py S21
Mix:    python tools/check_mix.py S21
"""

from __future__ import annotations

import numpy as np
import manimgx as m

from flatland import cards
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_STANDARD, Thing
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180


def H(x: float, y: float) -> np.ndarray:
    """A point in the Square's house units (bible § 3.2; the house's center is (-558, 38))."""
    return p(-558.0 + x, 38.0 + y)


# Standard frames (script/s21.md, Conventions)
F_HOUSE = p(-558.0, 38.2)          # at HOUSE width: the whole house
F_ROOM = p(-556.6, 41.8)           # at ROOM width: the study, the bedroom, the memory corner
F_STUDY = H(0.70, 3.20)            # at CLOSE width: the study (the strip's label clear of its walls)
M = p(-551.6, 43.4)                # the memory corner, north-east of the roof

# Stage positions (script/s21.md, stage table)
S6 = H(1.70, 3.00)                 # the Square in the study
G6 = H(0.60, 3.05)                 # the Grandson at the lesson
W3 = H(0.55, 3.40)                 # the Wife in the study, facing the Square
W3_HEADING = -0.335
WIFE_HALL = H(0.95, 0.60)          # where she waits, unseen, from s21.009
TOY_AT = H(1.42, 3.74)             # the movable Square, "lying at hand"
DOOR_IN = H(1.45, 2.53)            # the Square at the inside of the study door (s21.025)
HERALD = p(-567.0, 39.0)           # a point of the west street, never shown
TO_DOOR = np.array([-0.924, -0.383, 0.0])   # from H(-1.0, 0.0) toward the Men's door


def path_walk(fig: fg.Figure, points, *, speed: float = fg.WALK, end_heading: float | None = None,
              sway: str | None = None) -> m.Animation:
    """A walk through several points, turning at each, with an optional end heading, as one
    tween planned from the figure as it stands now (`Figure.walk` has no `end_heading`, and a
    `Succession` of `walk_to`s plans each later leg's run time from where the figure stood when
    it was written, not from where the leg before it ends)."""
    pts = [np.asarray(q, float) for q in points]
    return fig._move(lambda f: f._plan_walk(pts, speed, True, end_heading, sway))


ROOM_SHOT = st.Shot(st.ROOM)
GLOW = ((21.0, 0.05), (11.0, 0.085), (5.0, 0.08), (3.0, 1.0))   # bible § 1.3: bands, then the edge


def glow_line(a: np.ndarray, b: np.ndarray) -> m.VGroup:
    """A luminous line (`EDGE`, the people's edge over three glow bands, bible § 1.3) drawn as
    plain paths stroked for ROOM, the only width the inset is seen at. Plain on purpose: the
    library's luminous line (`dg.sweep`'s wake) sets its opacities back to full whenever it is
    restroked, so a fade or a dissolve of it comes undone at the next zoom."""
    group = m.VGroup()
    for px, opacity in GLOW:
        line = m.Line(np.asarray(a, float), np.asarray(b, float))
        line.set_stroke(st.EDGE, width=ROOM_SHOT.sw(px), opacity=opacity)
        line.cap_style = m.CapStyleType.ROUND
        group.add(line)
    group.set_z_index(st.Z.OVER)
    return group


def dashed_rect(x0: float, y0: float, x1: float, y1: float, **kw) -> dg.DashedPath:
    """A dashed rectangle (bible § 1.4's imagined line: `STONE`, 6 px on, 6 off)."""
    pts = np.array([[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0], [x0, y0, 0]], float)
    path = dg.DashedPath([(pts, True)], **kw)
    path.set_z_index(st.Z.OVER)
    return path


class S21(FlatScene):
    """The whole of § 21: the gospel imagined, the herald, the choice of a disciple, the locked
    lesson, the boy's recantation, and the movable Square."""

    section = "s21"
    lift = 3.0
    start_width = st.HOUSE
    start_center = (-558.0, 38.2)

    def construct(self) -> None:
        self._build()
        self.part_open()                    # the § 21 card, its title read over card_late
        self.beat(0.5, m.FadeIn(self.house, run_time=0.5),
                  *(f.appear(run_time=0.5) for f in self.household.values()),
                  self.square.appear(run_time=0.5), m.FadeIn(self.toy, run_time=0.5))
        self._shot1()
        self._shot2()
        self._shot3()
        self._shot4()
        self._shot5()
        self._shot6()
        self._shot7()
        self._shot8()
        self.part_close()                   # the section's last part: to black in 1.0 s

    # ── the set ──────────────────────────────────────────────────────────────────────────
    def _build(self) -> None:
        house = world.SquareHouse()
        house.shut("men", run_time=0)       # every door open but the two outer doors
        house.shut("women", run_time=0)
        household = house.household("s21")
        for f in household.values():
            f.dim(0.5)                      # dim and still in their rooms
        grandson = household["grandson"]
        grandson.set_luster(1.0)            # a background figure until he is chosen (s21.016)
        square = fg.character("square", heading=NORTH).move_to(house.room("bedroom"))
        square.set_eye(0.0)                 # asleep, as S20B leaves him
        c, s = TOY_AT, 0.15
        toy = st.polyline([c + p(-s, -s), c + p(s, -s), c + p(s, s), c + p(-s, s), c + p(-s, -s)],
                          px=2.0, color=st.STONE)
        toy.set_z_index(st.Z.INANIMATE)
        self.house, self.household, self.square, self.toy = house, household, square, toy
        self.grandson, self.wife = grandson, household["wife"]
        self.sons = [household[f"son_{k}"] for k in (1, 2, 3, 4)]

    def _keep(self) -> tuple:
        return (self.house, self.square, self.toy, *self.household.values())

    # ── Shot 1. Awake, the gospel imagined (¶ 1) ───────────────────────────────────────
    def _shot1(self) -> None:
        square, house = self.square, self.house
        # fades in over 3 s; 2 dB under its level, so its louder bars stay 15 LU under the voice
        self.bed("bed_home", gain=-2.0)
        self.line("s21.001",
                  m.AnimationGroup(self.zoom(16.0, H(2.4, 2.8), run_time=4.5),
                                   square.look_to(eye=1.4, luster=1.15, run_time=0.8)),
                  square.turn_to(WEST),
                  cues=("I awoke rejoicing", "the glorious career before me"))

        # s21.002: a cut to the town (×7), the house kept, the quarter round it added
        quarter = world.TOWN.build((-640, -7, -476, 83), detail="plan", skip=("square_house",))
        self.add(quarter)
        self.shot(p(-558.0, 38.0), st.TOWN)
        here = square.eye_point()
        # 2.2 s: begun on the line's ninth word, it ends with the line (2.4 s held it 0.2 s)
        self.line("s21.002",
                  dg.rings(here, count=1, r0=1.0, r1=70.0, run_time=2.2, dashed=True, opacity=0.5),
                  cues=("evangelize the whole of Flatland",), pause=0.0)

        # s21.003: the east-west cross street at y = 80, its pause played in the new shot so
        # that the Women already sway (ruling 1) when their walk begins
        self.clear_shot(*self._keep())
        self.shot(p(-558.0, 80.0), st.STREET)
        street = world.TOWN.build((-576, 70, -540, 90), detail="plan")
        women = [fg.make("woman", heading=WEST).move_to(p(x, 81.2)) for x in (-552.0, -555.0, -558.0)]
        soldiers = [fg.make("soldier", heading=EAST).move_to(p(x, 78.8)) for x in (-566.0, -568.0, -570.0)]
        self.add(street, *women, *soldiers)
        self.beat(0.45, *(w.swaying("tick", seed=k) for k, w in enumerate(women)))
        women_walks = [w.walk_to(w.get_center() + p(-2.4, 0), sway="tick", speed=fg.STROLL,
                                 turn=False) for w in women]   # they face West already
        soldier_walks = [s.walk_to(s.get_center() + p(5.6, 0), speed=fg.MARCH) for s in soldiers]
        self.line("s21.003",
                  m.LaggedStart(*women_walks, lag_ratio=0.08),   # 0.34 s apart: done by the line's end
                  m.AnimationGroup(*soldier_walks),
                  dg.rings(here, count=1, r0=30.0, r1=60.0, run_time=3.0, dashed=True, opacity=0.45),
                  cues=("Women", "Soldiers", "the Gospel of Three Dimensions"))

        # s21.004: back to the house; he has gone to his study, unseen (every change of room
        # an adult makes is a cut)
        self.clear_shot(*self._keep())
        square.move_to(S6)
        square.rotate(NORTH - square.heading, about_point=square.centroid())
        self.shot(H(2.6, 2.2), st.ROOM)
        wife = self.wife
        # on "with my Wife": his 122° turn (1.35 s) then ends with the line ("my Wife" held it)
        self.line("s21.004",
                  m.AnimationGroup(square.face(house.room("wife_apartment")),
                                   m.Succession(wife.eye_to(1.3, run_time=0.5),
                                                wife.eye_to(1.0, run_time=0.6))),
                  cues=("with my Wife",))

    # ── Shot 2. The herald (¶ 2) ───────────────────────────────────────────────────────
    def _shot2(self) -> None:
        square = self.square
        self.bed("murmur", layer="ambience", gain=-2)
        voices = [dg.rings(p(-567.0, y), count=1, r0=0.2, r1=8.0, run_time=2.2, opacity=0.18)
                  for y in (33.0, 35.5, 38.0, 40.5, 43.0, 45.5)]
        # H(0.8, 2.6), not the script's H(1.8, 2.6): the study right of center and the west wall
        # near the left edge, as the script describes the shot, and all four Sons in frame for
        # s21.006 (at H(1.8, 2.6) the fourth Son and the west corner fall off the left edge)
        self.line("s21.005",
                  self.pan(H(0.8, 2.6), run_time=1.5),
                  square.luster_to(1.25),
                  m.LaggedStart(*voices, lag_ratio=0.12),
                  square.face(p(-567.0, 41.0)),
                  cues=("Just as I had decided", "the plan of my operations",
                        "many voices in the street", "commanding silence"))

        self.line("s21.006",   # 3.2 s of rings from "a louder voice": they end with the line
                  dg.rings(HERALD, count=3, r0=0.3, r1=16.0, run_time=2.3, gap=0.45, opacity=0.30),
                  m.AnimationGroup(square.eye_to(1.2),
                                   *(s.face(p(-567.0, 39.0)) for s in self.sons)),
                  cues=("a louder voice", "a herald\u2019s proclamation"))
        # the crier's bell rings out on "proclamation", at the line's end and into its pause (on
        # "a louder voice" its 3 s would lie under most of the line's words: check_mix)
        self.sting("herald", at=self.word_time("proclamation"))
        self.bed_stop("music", fade=1.5, at=self.word_time("a louder voice"))

        # the Resolution, built for the frame the push ends in (9.6 u), where it is read
        law = cards.official(
            "The Resolution of the Council",
            ["enjoining the arrest, imprisonment, or execution of any one who should pervert the "
             "minds of the people by delusions, and by professing to have received revelations "
             "from another World."],
            width=7.4, numbered=False, shot=st.Shot(9.6))
        law.move_to(p(-551.3, 43.6))
        self.law = law
        self.line("s21.008",
                  m.AnimationGroup(self.zoom(9.6, p(-553.2, 42.5), run_time=6.0),
                                   dg.rings(HERALD, count=4, r0=0.3, r1=16.0, run_time=10.0,
                                            gap=2.5, opacity=0.16)),
                  m.FadeIn(law, run_time=1.0),
                  square.look_to(eye=1.0, luster=1.0, run_time=1.2),
                  cues=("Listening attentively", "the Resolution of the Council",
                        "arrest, imprisonment, or execution"))
        self.bed_stop("ambience", fade=2.0)

    # ── Shot 3. Revelation set aside; the clue fading; the Wife (¶ 3) ───────────────────
    def _shot3(self) -> None:
        square, house, wife = self.square, self.house, self.wife
        # unseen: the Wife goes from her apartment to the Hall (both below this frame)
        wife.move_to(WIFE_HALL)
        wife.rotate(NORTH - wife.heading, about_point=wife.centroid())
        self.bed("bed_home", fade=3, gain=-2.0)
        self.line("s21.009", m.FadeOut(self.law, run_time=1.4))

        self.line("s21.010",
                  dg.rings(HERALD, count=1, r1=16.0, run_time=2.4, opacity=0.08),
                  square.turn_to(NORTH),
                  cues=("This danger", "not to be trifled with"))

        ghost = fg.Section(h=0.0).hypothetical().move_to(M)          # the remembered Sphere
        cup = house.cupboard
        # the zoom makes this a camera move, so the line does not breathe (bible § 8.2), and the
        # picture stood still for 8.5 s after his turn (brief § 8). A breath-sized drift east and
        # back (0.1 u, 0.7 % of the width) on "so simple and so conclusive", long after the zoom
        # has ended, keeps it alive and ends where it began, so the line ends as before.
        self.line("s21.011",
                  self.zoom(st.ROOM, F_ROOM, run_time=2.0),
                  m.Succession(m.FadeIn(ghost, run_time=0.5), m.Wait(0.6),
                               m.FadeOut(ghost, run_time=0.9)),
                  m.AnimationGroup(square.face(cup.get_center()),
                                   m.Indicate(cup.tablets, scale_factor=1.0, color=st.EDGE)),
                  self.pan(F_ROOM + p(0.1, 0.0), run_time=5.5, rate_func=m.there_and_back),
                  cues=("It would be better", "my Revelation", "the path of Demonstration",
                        "so simple and so conclusive"))

        self.line("s21.012",
                  square.turn_to(NORTH),
                  square.eye_to(1.3),
                  cues=("Upward, not Northward", "the clue to the whole proof"))

        # the § 20 sweep that failed: a square that only slides North over itself
        q0 = M + p(-0.6, -0.6)
        x0, y0, x1 = q0[0] - 0.25, q0[1] - 0.25, q0[0] + 0.25
        sweep_square = dashed_rect(x0, y0, x1, y0 + 0.5)
        trail = dashed_rect(x0, y0, x1, y0 + 0.5)

        def stretch(mob: m.Mobject, alpha: float) -> None:
            mob.become(dashed_rect(x0, y0, x1, y0 + 0.5 + 0.8 * alpha))

        recall = m.Succession(
            m.AnimationGroup(m.FadeIn(sweep_square, run_time=0.4), m.FadeIn(trail, run_time=0.4)),
            m.AnimationGroup(sweep_square.animate(run_time=2.0, rate_func=m.smooth).shift(p(0, 0.8)),
                             m.UpdateFromAlphaFunc(trail, stretch, run_time=2.0, rate_func=m.smooth)))
        q1 = self.quote("as patent as Arithmetic", at=p(-557.0, 44.9))
        # the trail "looks clean" for a moment: EDGE at 0.9 (the script's 0.6 of EDGE on this
        # ground is as bright as the STONE it starts from, so nothing showed)
        self.line("s21.013",
                  recall,
                  m.AnimationGroup(trail.animate(run_time=0.8).set_stroke(st.EDGE, opacity=0.9), q1),
                  m.AnimationGroup(dg.dissolve(m.VGroup(sweep_square, trail), run_time=1.8,
                                               seed=13, shot=st.Shot(st.ROOM)),
                                   square.eye_to(0.9)),
                  cues=("before I fell asleep", "as patent as Arithmetic", "quite so obvious now"))
        self.remove(sweep_square, trail)            # broken up: nothing of them is left to see

        # the Wife comes in by the study door; he turns to her as she enters
        enter = m.Succession(wife.look_to(dim=0.0, run_time=0.5),
                             path_walk(wife, [H(0.95, 2.70), W3], end_heading=W3_HEADING,
                                       sway="tick"))
        self.line("s21.014",
                  m.AnimationGroup(enter, m.Succession(m.Wait(2.4), square.face(W3))),
                  m.LaggedStart(wife.speak(), square.speak(), wife.speak(), lag_ratio=0.75),
                  square.turn_by(0.45),
                  cues=("my Wife entered the room", "commonplace conversation",
                        "not to begin with her"))

    # ── Shot 4. Choosing a disciple (¶ 4) ─────────────────────────────────────────────
    def _shot4(self) -> None:
        square, house, grandson, sons = self.square, self.house, self.grandson, self.sons
        r4 = dg.readout("4", H(1.95, 3.85))
        r5 = dg.readout("5", H(-2.5, 4.6))
        self.line("s21.015",
                  m.AnimationGroup(self.pan(H(-2.2, 2.9), run_time=2.0), m.FadeIn(r4), m.FadeIn(r5)),
                  m.LaggedStart(*(s.look_to(dim=0.0) for s in sons), lag_ratio=0.25),
                  m.LaggedStart(*(s.look_to(dim=0.5) for s in sons), lag_ratio=0.25),
                  cues=("My Pentagonal Sons", "men of character and standing",
                        "unfit for my purpose"))

        door = house.door("grandson_2")
        r6 = dg.readout("6", door + p(0, 0.55))
        self.line("s21.016",
                  m.AnimationGroup(self.pan(H(-2.0, -3.3), run_time=2.0),
                                   grandson.look_to(dim=0.0), m.FadeIn(r6)),
                  grandson.luster_to(1.1, run_time=1.0),
                  cues=("a young and docile Hexagon", "a most suitable pupil"))

        close = st.Shot(st.CLOSE)
        r33 = dg.readout("3\u00b3", door + p(0, 0.6), shot=close)
        ghost_small = dg.dashed_circle(door + p(0.75, 0.5), 0.25, shot=close)
        self.line("s21.017",
                  m.AnimationGroup(self.zoom(st.CLOSE, grandson.get_center() + p(0.0, 0.42),
                                             run_time=2.0),
                                   *(m.FadeOut(r, run_time=1.0) for r in (r4, r5, r6))),
                  m.FadeIn(r33),
                  m.Succession(m.FadeIn(ghost_small, run_time=0.4),
                               m.Indicate(ghost_small, scale_factor=1.15, color=st.EDGE, run_time=0.8),
                               m.FadeOut(ghost_small, run_time=0.6)),
                  cues=("my little precocious Grandson", "the meaning of 3\u00b3",
                        "the approval of the Sphere"))

        self.line("s21.018",
                  grandson.turn_by(np.pi / 3),
                  m.AnimationGroup(dg.rings(HERALD, count=1, r1=16.0, run_time=1.7, opacity=0.07),
                                   m.FadeOut(r33)),
                  cues=("a mere boy", "the Proclamation of the Council"))

        # the imagined beat: dashed Sons close round a dashed Square and lead him to the door
        hub = H(-1.0, 0.0)
        ghost_square = square.hypothetical(eye=True).move_to(hub)     # their facing matters
        ghost_sons = []
        for s, bearing in zip(sons, (45, 135, 225, 315)):
            g = s.hypothetical(eye=True)
            g.move_to(hub + 1.15 * np.array([np.cos(bearing * DEG), np.sin(bearing * DEG), 0.0]))
            ghost_sons.append(g)
        dashed = [ghost_square, *ghost_sons]
        men_door = house.door("men")
        self.line("s21.019a",
                  self.zoom(18.6, H(-2.6, -0.6), run_time=2.4),
                  m.LaggedStart(*(d.appear(run_time=1.0) for d in dashed), lag_ratio=0.2),
                  m.AnimationGroup(*(d.face(men_door) for d in dashed)),
                  m.AnimationGroup(*(d.animate(run_time=1.6).shift(1.4 * TO_DOOR) for d in dashed)),
                  cues=("whereas I could not feel sure", "my Sons", "reverence for the Circles",
                        "hand me over to the Prefect"))

        self.line("s21.019b",
                  m.AnimationGroup(*(m.FadeOut(d, shift=1.1 * TO_DOOR, run_time=2.5) for d in dashed)),
                  cues=("seriously maintaining the seditious heresy",))

    # ── Shot 5. Putting off the Wife; sending for the Grandson (¶ 5) ─────────────────────
    def _shot5(self) -> None:
        square, house, wife, grandson = self.square, self.house, self.wife, self.grandson
        # the cut back to the study: he is turned back to her
        square.rotate(-0.45, about_point=square.centroid())
        self.shot(F_ROOM, st.ROOM)
        ghost_m = fg.Section(h=0.591).hypothetical().move_to(M)     # the apparition, remembered
        self.line("s21.020a",
                  wife.speak(),
                  ghost_m.pass_to(0.0, run_time=1.6),
                  cues=("the curiosity of my Wife", "that mysterious interview"))

        # the Men's door lies below the ROOM frame: its flash waits until the widening frame
        # takes it in (begun with the zoom, it burst half outside the frame's corner)
        self.line("s21.020b",
                  m.AnimationGroup(self.zoom(st.HOUSE, F_HOUSE, run_time=1.5),
                                   m.Succession(m.Wait(0.75),
                                                m.Flash(house.door("men"), color=st.EDGE,
                                                        flash_radius=0.6, run_time=0.8),
                                                m.Flash(house.door("women"), color=st.EDGE,
                                                        flash_radius=0.3, run_time=0.8))),
                  m.Indicate(ghost_m, scale_factor=1.1, color=st.EDGE),
                  cues=("the means by which he had entered", "our house"))

        self.line("s21.021",
                  self.zoom(st.ROOM, F_ROOM, run_time=1.5),
                  m.Succession(square.speak(), m.Wait(1.0), square.speak(), m.Wait(1.0),
                               square.speak()),
                  m.FadeOut(ghost_m, run_time=2.0),
                  cues=("Without entering into the details", "the elaborate account I gave her",
                        "not quite so consistent with truth"))

        leave = m.Succession(path_walk(wife, [H(0.95, 2.70), H(0.95, 1.20), H(2.2, -0.8)],
                                       sway="tick"),
                             wife.look_to(dim=0.5))
        self.line("s21.022",
                  leave,
                  square.eye_to(1.0),
                  cues=("persuading her to return quietly to her household duties",
                        "the World of Three Dimensions"))

        # he calls from where he stands; the call passes through the walls; the boy hears
        call = m.AnimationGroup(
            dg.rings(square, count=2, r0=0.1, r1=8.5, run_time=1.2, gap=0.2, opacity=0.30),
            m.Succession(m.Wait(0.6), m.AnimationGroup(grandson.eye_to(1.3),
                                                       square.turn_to(NORTH))))
        self.line("s21.023",
                  self.zoom(st.HOUSE, F_HOUSE, run_time=1.5),
                  call,
                  cues=("This done", "sent for my Grandson"))

        room = st.Shot(st.ROOM)
        cube = dg.dashed_copy(dg.oblique_cube(side=0.9, cards=0), opacity=0.5, shot=room)
        cube.move_to(M + p(-0.5, 0.0))
        circle = dg.dashed_circle(M + p(0.75, -0.1), 0.45, shot=room)
        circle.set_stroke(opacity=0.5)
        memory = m.VGroup(cube, circle)
        door = house.door("grandson_2")
        way_in = grandson.walk([door + p(0, -0.45), door + p(0, 0.5), H(0.9, 1.0), H(1.20, 1.45)],
                               speed=fg.WALK)
        # centered at y 44.85, not 45.0: its top 0.34 u under the frame's top (0.19 u at 45.0),
        # its descenders 0.24 u above the roof's apex
        q2 = self.quote("like the image of a half-grasped, tantalizing dream", at=p(-557.0, 44.85),
                        lines=["like the image of a half-grasped,", "tantalizing dream"], shot=room)
        self.line("s21.024a",
                  m.AnimationGroup(self.zoom(st.ROOM, F_ROOM, run_time=1.5), way_in,
                                   m.FadeIn(memory, run_time=0.8)),
                  dg.dissolve(memory, run_time=4.0, seed=21, shot=room),
                  q2,
                  cues=("for, to confess the truth", "slipping away from me", "like the image"))
        self.remove(memory)

        self.line("s21.024b",
                  path_walk(grandson, [H(1.15, 2.42), H(0.60, 2.45), G6], end_heading=NORTH),
                  cues=("and I longed",))

    # ── Shot 6. The locked lesson (¶ 6) ───────────────────────────────────────────────
    def _shot6(self) -> None:
        square, house, grandson = self.square, self.house, self.grandson
        # the inside of the door at H(1.45, 2.53), not H(1.35, 2.45): there his half turn in
        # s21.026 swept a corner 0.05 u through the shut door; here it clears it by 0.03 u, his
        # front corner stops 0.09 u from the door's middle, and he passes the seated boy 0.10 u
        # clear (0.07 u in the turn before)
        self.line("s21.025",
                  m.AnimationGroup(grandson.eye_to(1.3), square.walk_to(DOOR_IN)),
                  house.lock("study"),
                  cues=("my Grandson entered the room", "secured the door"))
        self.sting("lock", at=self.word_time("secured the door"))

        cup = house.cupboard
        tablet = world.tablet(H(0.70, 3.85), length=1.0, angle=0.0, marks=())
        tablet2 = world.tablet(H(2.025, 4.05), length=0.45, angle=0.0, marks=())
        self.tablet, self.tablet2 = tablet, tablet2
        toy_seen = Thing(self.toy, luminance=0.45, color=st.STONE)
        self.toy_seen = toy_seen
        strip = self.sight(grandson, fog=FOG_STANDARD, label="the Grandson's view",
                           world=[house, *self.household.values(), square, tablet, tablet2,
                                  toy_seen])
        sit = m.Succession(square.walk_to(S6, end_heading=NORTH),
                           m.AnimationGroup(square.luster_to(1.15), grandson.luster_to(1.15)))
        take = m.Succession(cup.open(angle=45 * DEG),     # clear of the boy's tablet, and seen
                            m.AnimationGroup(m.FadeOut(*(cup.take(t) for t in list(cup.tablets))),
                                             m.FadeIn(tablet), m.FadeIn(tablet2)),
                            cup.close())
        q3 = self.quote("or, as you would call them, Lines", at=p(-557.0, 44.95))
        self.line("s21.026",
                  sit,
                  take,
                  m.AnimationGroup(q3, strip.show()),
                  cues=("sitting down by his side", "taking our mathematical tablets",
                        "or, as you would call them, Lines"))

        # the inset for the audience: a Point sweeps a Line, the Line a Square (the sweep
        # grammar of `dg.sweep`, built here from plain paths: see `glow_line`)
        A = M + p(-0.5, -0.5)
        B = A + p(1.0, 0.0)
        east, up = B - A, p(0.0, 1.0)
        inset_point = m.Dot(A, radius=0.04, color=st.EDGE)
        inset_point.set_z_index(st.Z.OVER + 0.5)
        bottom = glow_line(A, B)
        point_sweep = m.AnimationGroup(
            inset_point.animate(run_time=2.0, rate_func=m.smooth).shift(east),
            m.Create(bottom, lag_ratio=0.0, run_time=2.0, rate_func=m.smooth))
        top = glow_line(A, B)
        left, right = glow_line(A, A + up), glow_line(B, B + up)
        flat = up * 1e-3
        region = m.Polygon(A, B, B + flat, A + flat)
        region.set_stroke(width=0, opacity=0).set_fill(st.EDGE, opacity=0.10)
        region.set_z_index(st.Z.UNDER)
        full = m.Polygon(A, B, B + up, A + up)
        full.set_stroke(width=0, opacity=0).set_fill(st.EDGE, opacity=0.10)
        full.set_z_index(st.Z.UNDER)
        # the Point has made its Line: it fades as the Line moves on (left at the square's
        # corner it read as a figure's eye, and it stayed behind when the square tried to rise)
        line_sweep = m.AnimationGroup(
            m.Transform(top, top.copy().shift(up), introducer=True, run_time=2.5,
                        rate_func=m.smooth),
            m.Create(left, lag_ratio=0.0, run_time=2.5, rate_func=m.smooth),
            m.Create(right, lag_ratio=0.0, run_time=2.5, rate_func=m.smooth),
            m.Transform(region, full, introducer=True, run_time=2.5, rate_func=m.smooth),
            m.FadeOut(inset_point, run_time=0.6))
        # what the scene holds of the inset (each animated by itself, never as a new group,
        # which the scene would take its members into)
        self.square_parts = [bottom, left, right, top, region]
        self.inset_parts = list(self.square_parts)
        self.line("s21.027",
                  m.AnimationGroup(tablet.write(0, (0.48, 0.52, 1.0), run_time=0.45),
                                   m.FadeIn(inset_point, run_time=0.4)),
                  m.AnimationGroup(tablet.rewrite(0, (0.25, 0.75, 0.9)), point_sweep),
                  m.AnimationGroup(tablet.rewrite(0, (0.05, 0.27, 1.0), (0.28, 0.50, 0.6),
                                                  (0.51, 0.73, 1.0), (0.74, 0.96, 0.6)),
                                   line_sweep),
                  cues=("a Point", "by motion in One Dimension produces a Line",
                        "a straight Line in Two Dimensions produces a Square"))

        empty_frame = dg.dashed_copy(m.Square(1.0).move_to(M + p(0.35, 0.35)))
        r33i = dg.readout("3\u00b3", M + p(1.2, 0.35))
        self.empty_frame, self.r33i = empty_frame, r33i
        laugh = m.AnimationGroup(square.speak(),
                                 m.Succession(square.luster_to(1.35, run_time=0.25),
                                              square.luster_to(1.15, run_time=0.4)))
        lift = p(0, 0.35)
        self.line("s21.028",
                  laugh,
                  square.turn_by(np.pi / 6),
                  m.Succession(
                      m.AnimationGroup(*(x.animate(run_time=0.8).shift(lift)
                                         for x in self.square_parts)),
                      m.AnimationGroup(*(x.animate(run_time=0.6).shift(-lift)
                                         for x in self.square_parts))),
                  m.AnimationGroup(m.FadeIn(empty_frame), m.FadeIn(r33i)),
                  cues=("forcing a laugh", "you scamp", "Upward, not Northward", "extra Square"))

        self.line("s21.029",
                  m.AnimationGroup(square.speak(), grandson.eye_to(1.3)),
                  self.unsight(),
                  cues=("Say that again", "young rascal"))

    # ── Shot 7. "O yes! O yes!" (¶ 7) ────────────────────────────────────────────────
    def _shot7(self) -> None:
        grandson = self.grandson
        self.line("s21.030a",
                  m.AnimationGroup(dg.rings(HERALD, count=2, r1=16.0, run_time=2.0, gap=0.5,
                                            opacity=0.25),
                                   grandson.eye_to(1.0, run_time=0.4)),
                  cues=("At this moment",))

        self.line("s21.030b",
                  m.AnimationGroup(dg.rings(HERALD, count=3, r0=0.3, r1=16.0, run_time=1.2,
                                            gap=0.25, opacity=0.34),
                                   *(x.animate(run_time=0.6).fade(0.7) for x in self.inset_parts)))
        # the bell under the last "yes!" and through the pause: the shout's quiet middle must
        # stay clear of it (check_mix measures the words' 400 ms blocks)
        self.sting("herald", at=self.word_time("O yes O yes", edge="end") - 0.2)
        self.bed_stop("music", fade=0.5, at=self.word_time("O yes"))   # no music from here on

        head = st.text("The Resolution of the Council", 32, smallcaps=True, color=st.STONE)
        head.move_to(p(-557.0, 44.9))
        self.line("s21.031",
                  m.AnimationGroup(m.FadeIn(head, run_time=0.8),
                                   dg.rings(HERALD, count=2, r1=16.0, run_time=2.4, gap=0.5,
                                            opacity=0.18)))

        self.line("s21.032",
                  m.AnimationGroup(self.zoom(st.CLOSE, G6 + p(0.45, 0.0), run_time=2.5),
                                   m.FadeOut(head)),
                  grandson.eye_to(1.4, run_time=0.4),
                  grandson.turn_to(EAST),
                  grandson.eye_to(1.0, run_time=0.8),
                  cues=("Young though he was", "unusually",
                        "reverence for the authority of the Circles", "an acuteness"))

        self.line("s21.033a",
                  dg.rings(HERALD, count=1, r1=16.0, run_time=2.4, opacity=0.08),
                  grandson.weep(drops=2, run_time=1.1),
                  cues=("the last words of the Proclamation had died away", "bursting into tears"))
        self.line("s21.033b", grandson.eye_to(1.1), speaker=grandson)
        self.line("s21.033c")
        self.line("s21.033d",
                  m.Succession(grandson.turn_by(0.14, speed=2.0), grandson.turn_by(-0.28, speed=2.0),
                               grandson.turn_by(0.14, speed=2.0)),
                  cues=("that was only my fun",), speaker=grandson)

        self.line("s21.034",
                  self.zoom(st.ROOM, F_ROOM, run_time=2.0),
                  m.FadeOut(self.r33i, self.empty_frame, run_time=1.0),
                  m.AnimationGroup(dg.dissolve(m.Group(*self.inset_parts), run_time=2.0, seed=22,
                                               shot=st.Shot(st.ROOM)),
                                   grandson.weep(drops=1)),
                  cues=("and we did not know anything", "the Third Dimension",
                        "Upward, not Northward"),
                  speaker=grandson)
        self.remove(*self.inset_parts)              # broken up: nothing of the lesson is left

        self.line("s21.035",
                  grandson.turn_to(NORTH),
                  grandson.turn_to(EAST),
                  cues=("How could a thing move Upward", "Upward, and not Northward!"),
                  speaker=grandson)
        self.line("s21.037", grandson.look_to(luster=1.15, eye=1.2), speaker=grandson)
        # three quick rings from his eye (speech rings in look, 0.2 s apart, each 0.9 s: a
        # speak(rings=3) lasts 1.6 s and held the 1.3 s line)
        self.line("s21.039",
                  m.AnimationGroup(dg.rings(grandson, count=3, run_time=0.9, gap=0.2),
                                   m.Succession(grandson.eye_to(1.4, run_time=0.2),
                                                grandson.eye_to(1.1, run_time=0.2),
                                                grandson.eye_to(1.4, run_time=0.2),
                                                grandson.eye_to(1.2, run_time=0.3))))

    # ── Shot 8. The movable Square (¶ 8) ─────────────────────────────────────────────
    def _shot8(self) -> None:
        square, house, grandson, toy = self.square, self.house, self.grandson, self.toy
        self.shot(F_STUDY, st.CLOSE)        # the camera holds flat and still to s21.042's end
        strip = self.sight(grandson, fog=FOG_STANDARD, label="the Grandson's view",
                           world=[house, *self.household.values(), square, self.tablet,
                                  self.tablet2, self.toy_seen])
        # where his front corner meets the toy's south edge, 0.01 u short of it
        toy_c = toy.get_center()
        d = toy_c - S6
        u = d / np.linalg.norm(d)
        front = S6 + 0.5 * u
        k = ((toy_c[1] - 0.15 - 0.01) - front[1]) / u[1]
        contact = S6 + k * u
        temper = m.Succession(square.look_to(gain=1.5, run_time=0.3), m.Wait(0.7),
                              square.look_to(gain=1.0, run_time=0.6))
        self.line("s21.040",
                  m.AnimationGroup(square.speak(), square.look_to(eye=1.3, luster=1.3)),
                  temper,
                  m.AnimationGroup(square.face(toy_c), strip.show()),
                  square.walk_to(contact, speed=0.5, turn=False),
                  cues=("Not at all silly", "losing my temper", "I take this Square",
                        "I grasped"),
                  breathe=False)

        def both(make) -> m.Animation:
            """The same motion of the Square and the toy he holds, side by side (the two are
            animated each by itself: a new group would take them into it)."""
            return m.AnimationGroup(make(square), make(toy))

        def swing(angle: float, run_time: float) -> m.Animation:
            return both(lambda x: m.Rotate(x, angle, about_point=contact, run_time=run_time))

        def shake(n: int, run_time: float) -> m.Animation:
            return both(lambda x: m.Wiggle(x, scale_value=1.0, rotation_angle=0.17, n_wiggles=n,
                                           run_time=run_time, rotate_about_point=contact))

        up = p(0, 0.25)
        self.line("s21.041",
                  both(lambda x: x.animate(run_time=0.5).shift(up)),
                  m.Succession(both(lambda x: x.animate(run_time=0.5).shift(-up)),
                               m.Wiggle(toy, scale_value=1.0, rotation_angle=0.05, n_wiggles=4,
                                        run_time=0.6)),
                  m.Succession(swing(0.26, 0.35), swing(-0.52, 0.6), swing(0.26, 0.35)),
                  m.Rotate(toy, np.pi / 4, run_time=0.7),
                  m.Rotate(toy, -np.pi / 4, run_time=0.5),
                  cues=("I move it", "yes, I move it", "I move it somewhere", "exactly",
                        "but somehow"),
                  pause=0.0, breathe=False)
        self.beat(1.0, shake(3, 1.0), breathe=False)   # the line's 1.0 s pause: a silent shake

        laughing = m.AnimationGroup(m.Succession(grandson.speak(rings=3), grandson.speak(rings=3)),
                                    grandson.eye_to(1.4))
        leaving = m.AnimationGroup(grandson.speak(),
                                   grandson.walk([H(0.60, 2.50), H(1.15, 2.42)], speed=fg.WALK),
                                   self.unsight())
        self.line("s21.042",
                  square.eye_to(0.9),
                  shake(6, 2.4),
                  laughing,
                  leaving,
                  cues=("an inane conclusion", "shaking the Square about",
                        "burst out laughing louder than ever",
                        "declared that I was not teaching him"),
                  breathe=False)
        t = self.word_time("shaking the Square about")
        for k, pan in enumerate((-0.2, 0.2, -0.2)):
            self.sting("glide", at=t + 0.6 * k, gain=2, pan=pan)

        self.line("s21.043",
                  m.AnimationGroup(m.Succession(house.unlock("study"), house.open("study")),
                                   grandson.walk([H(1.15, 1.30), H(1.15, -1.2)], speed=fg.HURRY)),
                  cues=("he unlocked the door",))
        self.sting("lock", at=self.word_time("unlocked"))
        self.sting("door_soft", at=self.word_time("ran out"))
        self.remove(grandson)

        self.line("s21.044",
                  m.AnimationGroup(self.zoom(st.ROOM, p(-556.9, 41.6), run_time=5.0),
                                   square.luster_to(1.0, run_time=2.0)),
                  cues=("Thus ended",))
