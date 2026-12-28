"""§ 22, How I then tried to diffuse the Theory of Three Dimensions by other means, and of the
result (script/s22.md; docs/library.md § 17 for what the build changes).

    "parts": [{"scene": "S22A", "first": "s22.000", "last": "s22.025"},
              {"scene": "S22B", "first": "s22.026", "last": "s22.053"}]

S22A (a `FlatScene`, lift 3): the card over `card_late`; the Square keeps his secret from his
household and resolves to write; the treatise, whose Cube can only be enumerated on a Line (the
strip shows the page as segments of one line); Thoughtland in the book's side-view grammar; life
under a cloud (the tailpiece's dashed clouds drift in), the street and its comparisons, the
clients neglected; the Cube he cannot see with his eye closed, then sees a little askew; the
Grandson and the Circles he cannot convince; dangerous phrases at a Polygonal gathering; the
Speculative Society in the Prefect's palace, the pompous paper and the Square's account as a
montage of flat thumbnails, the disguise thrown off, the hall gone still.

S22B (a `TiltScene`, lift 3, flat until s22.053): the arrest; the Council, the guard changed from
55° to 2° and 3°, the register; the two questions; the sentence; the prison, seven years of
weekly visits counted, the re-enacted sections, the Analogy; the Flatland Prometheus in side
view; the memoirs; doubt; and the last shot: the wall, the tablets, and the town breaking into
dashed outlines, the camera rising from the plane into the void, the sheet edge-on into a line,
the line into a point, the p. 108 tailpiece among dissolving clouds, black.

Draft:  python tools/draft.py S22A
Flat:   python tools/flat_check.py S22B
Mix:    python tools/check_mix.py S22A
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import manimgx as m

from flatland import cards
from flatland import diagram as dg
from flatland import figures as fg
from flatland import pointland as pl
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene, TiltScene
from flatland.sight import FOG_STANDARD, FOG_STREET
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
FRAME = 1 / 30


def H(x: float, y: float) -> np.ndarray:
    """House units: the Square's house center (−558, 38) plus (x, y)."""
    return p(-558.0 + x, 38.0 + y)


# ── small helpers (scene code, docs/library.md § 19) ─────────────────────────────────────


def once(fn: Callable[[], object]) -> m.Animation:
    """An instant animation: `fn()` runs once, on the animation's first frame (a procedure of
    one frame on a dummy point, so it takes no mobject over)."""
    done = {"yes": False}

    def step(_: m.Mobject, a: float) -> None:
        if a > 0 and not done["yes"]:
            done["yes"] = True
            fn()

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=FRAME, rate_func=m.linear,
                                 remover=True)


def joining(anim: m.Animation) -> m.Animation:
    """The parts of an animation group made introducers: each part's mobject joins the scene
    as that part begins. A tween of a mobject not yet in the scene otherwise brings it in at
    the start of its play (ManimGX's `Scene._bring`), so a crowd milling on a late cue showed
    at full strength from its line's first frame until its fade-in began."""
    for part in getattr(anim, "animations", None) or [anim]:
        part.introducer = True
    return anim


def planned_at(poses: Sequence[tuple[fg.Figure, np.ndarray, float]],
               make: Callable[[], m.Animation]) -> m.Animation:
    """Make an animation as if each figure stood at its (center, heading): a motion's run time
    is planned when it is made, from where its figure is then (`figures._Motion`; it is only
    re-planned in place when it begins), so the second of two motions of one figure chained in
    a line, or a turn toward a figure that walks first, is made from the pose the earlier
    motion leaves. The figures are put back as they were."""
    saved = []
    for fig, center, heading in poses:
        c0, h0 = fig.centroid(), fig.heading
        fig.rotate(heading - h0, about_point=c0)
        fig.shift(np.asarray(center, float) - c0)
        saved.append((fig, c0, h0, np.asarray(center, float), heading))
    try:
        return make()
    finally:
        for fig, c0, h0, center, heading in reversed(saved):
            fig.shift(c0 - center)
            fig.rotate(h0 - heading, about_point=c0)


def heading_of(a: np.ndarray, b: np.ndarray) -> float:
    """The heading from point `a` to point `b`."""
    d = np.asarray(b, float) - np.asarray(a, float)
    return float(np.arctan2(d[1], d[0]))


class Lit:
    """The opacity of a live screen-layer member, set by procedures, never by tweens.

    A tween of a member of the screen layer that begins after its play's start holds the member
    where it stood in the world while the frame breathes or zooms, and leaves it off its place
    for good (*measured*, the probes of this section: a fade begun 0.5 s into a zoom of ×1.55 left
    a label at its world size; in a breath, 0.06 to 0.12 screen units off). A procedure that
    sets only paint, on a member of the live layer (which the scene carries with the frame),
    keeps it in place: the library's own strip does the same.
    """

    def __init__(self, mob: m.Mobject) -> None:
        self.mob = mob
        self.leaves = mob.family_members_with_points()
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

    def to(self, level: float, run_time: float = 1.0) -> m.Animation:
        state: dict[str, float] = {}

        def step(_: m.Mobject, a: float) -> None:
            if "l0" not in state:
                state["l0"] = self.level
            self.set(state["l0"] + (level - state["l0"]) * a)

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                     rate_func=m.smooth, remover=True)


def cube_marks() -> list[tuple[float, float, float]]:
    """The treatise's enumeration of the supposed Figure on one Line (s22.006): six groups of
    four short segments (the six Squares' sides, luminances 1.0, 0.6, 1.0, 0.6) and eight dots
    (the terminal Points), 32 marks end to end, in fractions of the tablet's length."""
    marks = []
    x = 0.03
    seg, inner, between = 0.016, 0.007, 0.020
    for _ in range(6):
        for k in range(4):
            marks.append((x, x + seg, 1.0 if k % 2 == 0 else 0.6))
            x += seg + (inner if k < 3 else 0.0)
        x += between
    for k in range(8):
        t = 0.68 + 0.29 * k / 7
        marks.append((t, t, 1.0))
    return marks


CUBE_MARKS = cube_marks()


def oblique_faces(oc: m.VGroup, at: np.ndarray, *, opacity: float = 0.10) -> list[m.Polygon]:
    """The six faces of an `oblique_cube` (its `.corners`, relative to its center) moved to
    `at`, as fill-only polygons (s22.005b's flashing faces)."""
    c = {k: q + np.asarray(at, float) for k, q in oc.corners.items()}
    quads = (("fl", "fr", "fur", "ful"), ("bl", "br", "bur", "bul"), ("ful", "fur", "bur", "bul"),
             ("fl", "fr", "br", "bl"), ("fl", "ful", "bul", "bl"), ("fr", "fur", "bur", "br"))
    faces = []
    for quad in quads:
        poly = m.Polygon(*(c[k] for k in quad))
        poly.set_stroke(width=0, opacity=0.0)
        poly.set_fill(st.EDGE, opacity=opacity)
        poly.set_z_index(st.Z.UNDER)
        faces.append(poly)
    return faces


def flash_faces(faces: Sequence[m.Mobject], each: float = 0.25) -> m.Animation:
    """Each face shows in turn for `each` seconds."""
    return m.Succession(*(m.Succession(m.FadeIn(f, run_time=each * 0.3), m.Wait(each * 0.4),
                                       m.FadeOut(f, run_time=each * 0.3)) for f in faces))


def clouds_for_screen(specs: Sequence[tuple[float, float, int]], top: float = 3.85,
                      squash: float = 0.7) -> list[dg.Cloud]:
    """The tailpiece's dashed clouds for the screen layer (s22.009, s22.051): `dg.cloud` at each
    (center x, width, seed) in screen units, squashed to `squash` of their height so the three
    lie in the frame's top band (as built, a cloud of width 6 stands 2 to 3 units tall: at
    y 3.3 it would cross the frame's top), their tops at `top`, `STONE` at 0.30."""
    out = []
    for x, w, seed in specs:
        c = dg.cloud(p(0.0, 0.0), width=w, seed=seed, shot=cards.SCREEN)
        c.stretch(squash, 1)
        c.shift(p(x - float(c.get_center()[0]), top - float(c.get_top()[1])))
        c.set_stroke(opacity=0.30)
        out.append(c)
    return out


def add_live(scene: FlatScene | TiltScene, mob: m.Mobject) -> m.Mobject:
    """Add a screen-unit mobject to the live screen layer; one that reaches past the frame's
    side is added inside it and moved back out after (a live member is not of the frame's
    family, so it may lie partly outside: `add_to_screen` checks only as it adds)."""
    half = 8.0 * 16 / 9 / 2 - 0.03
    lo, hi = float(mob.get_left()[0]), float(mob.get_right()[0])
    dx = 0.0
    if hi > half:
        dx = hi - half
    elif lo < -half:
        dx = lo + half
    mob.shift(p(-dx, 0.0))
    k = scene._frame_height() / 8.0
    scene.add_to_screen(mob, live=True)
    if dx:
        mob.shift(p(dx * k, 0.0))
    return mob


def put_live(scene: FlatScene | TiltScene, mobs: Sequence[m.Mobject]) -> list[Lit]:
    """Add screen-unit mobjects to the live screen layer (`add_live`), hidden: a `Lit` each."""
    lits = []
    for mob in mobs:
        lit = Lit(mob)
        add_live(scene, mob)
        lits.append(lit.set(0.0))
    return lits


def screen_to_world(scene: FlatScene | TiltScene, mob: m.Mobject) -> m.Mobject:
    """Place a mobject laid out in screen units in the world over the frame as it is now
    (scaled with its strokes): the place `add_to_screen` would give it, but in the world,
    where tweens on later cues keep it right (S22B's overlays in the still cell)."""
    k = scene._frame_height() / 8.0
    c = scene._frame_center()
    mob.scale(k, about_point=m.ORIGIN, scale_stroke=True)
    mob.shift(p(float(c[0]), float(c[1])))
    return mob


def swap(a: m.Mobject, b: m.Mobject, run_time: float = 0.6) -> m.Animation:
    """`b` fades in at `a`'s slot as `a` fades out (s22.023b)."""
    b.move_to(a.get_center())
    return m.AnimationGroup(m.FadeOut(a, run_time=run_time), m.FadeIn(b, scale=0.8, run_time=run_time))


def toy_square(center: np.ndarray, side: float = 0.30) -> st.StyledPath:
    """§ 21's moveable Square: an inanimate square of side 0.30, `STONE` 2 px, axis-aligned."""
    h = side / 2
    c = np.asarray(center, float)
    return st.polyline([c + p(-h, -h), c + p(h, -h), c + p(h, h), c + p(-h, h), c + p(-h, -h)],
                       px=2.0, color=st.STONE)


# ── S22A ─────────────────────────────────────────────────────────────────────────────────

F_HOUSE = p(-558.0, 38.2)
F_ROOM = p(-556.6, 41.8)
Q = H(1.78, 3.00)                    # the Square at his treatise (heading WEST)
M_CORNER = p(-551.6, 43.4)           # the memory corner, between the neighbor's house and the roof
TOWN_RECT = (-600.0, 12.0, -516.0, 64.0)
PALACE = p(-470.0, -120.0)


def palace_society() -> tuple[m.Mobject, list[fg.Figure], fg.Figure, list[world.Tablet]]:
    """The Prefect's palace and the Local Speculative Society (s22.021 to s22.026): the
    dodecagon R 16 with its central hall; ten members seated on a ring of radius 6.2 (Circles
    at bearings 0° and 180°, Pentagons, Hexagons, and Octagons between), facing the center;
    the lecturer, a Hexagon, at the north; his paper, six tablets end to end along the hall's
    north side. `members[2]` and `members[7]` are the two whose lusters sag (s22.022)."""
    palace = world.building("palace", PALACE, R=16)
    kinds = {0: "priest", 180: "priest", 30: "pentagon", 60: "hexagon", 120: "polygon:8",
             150: "pentagon", 210: "hexagon", 240: "polygon:8", 300: "pentagon", 330: "hexagon"}
    members = []
    for bearing in (0, 180, 30, 60, 120, 150, 210, 240, 300, 330):
        a = bearing * DEG
        f = fg.make(kinds[bearing], heading=a + np.pi, lite=True)
        f.move_to(PALACE + 6.2 * p(np.cos(a), np.sin(a)))
        f.set_luster(1.15)
        members.append(f)
    lecturer = fg.make("hexagon", heading=SOUTH, lite=True).move_to(p(-470.0, -113.6))
    paper = [world.tablet(p(-472.5 + k, -112.6), length=1.0, angle=0.0, marks=8, seed=40 + k)
             for k in range(6)]
    return palace, members, lecturer, paper


class S22A(FlatScene):
    """¶ 1 to ¶ 5 (s22.000 to s22.025): secret, treatise, cloud, the Cube unseen, utterances,
    the Speculative Society."""

    section = "s22"
    lift = 3.0
    start_width = st.HOUSE
    start_center = (-558.0, 38.2)

    def construct(self) -> None:
        self.part_open()  # the § 22 card while s22.000 is read over card_late

        # ── the house, the household, the Square at his treatise ──────────────────────
        town = world.TOWN.build(TOWN_RECT, detail="plan", skip=("square_house",))
        house = world.SquareHouse()
        house.shut("men", run_time=0)
        house.shut("women", run_time=0)
        household = house.household("s21")
        for f in household.values():
            f.dim(0.5)
        square = fg.character("square", heading=WEST).move_to(Q)
        toy = toy_square(H(0.45, 2.30))
        self.beat(0.5, m.FadeIn(town), m.FadeIn(house),
                  *(f.appear(run_time=0.5) for f in household.values()),
                  square.appear(run_time=0.5), m.FadeIn(toy))

        # ── Shot 1. Not to his household; to writing (¶ 1) ─────────────────────────────
        self.bed("bed_cloud")
        self.line("s22.001",
                  m.AnimationGroup(house.shut("study"), house.shut("study_bedroom")),
                  m.LaggedStart(*(m.Succession(f.luster_to(1.2, run_time=0.4),
                                               f.luster_to(1.0, run_time=0.6))
                                  for f in household.values()), lag_ratio=0.12),
                  square.eye_to(1.2),
                  cues=("communicate my secret", "others of my household", "despair of success"))

        ghost_toy = dg.dashed_copy(toy).shift(p(0.40, 0.0))
        crowd = fg.Crowd([*fg.Crowd.random(5, area=(-568.7, 30.5, -565.3, 46.5), seed=22),
                          *fg.Crowd.random(5, area=(-550.7, 30.5, -547.3, 46.5), seed=23)])
        mill = joining(crowd.mill(4.0, reach=0.5, seed=22))
        self.line("s22.002",
                  m.Succession(m.FadeIn(ghost_toy, run_time=0.3),
                               ghost_toy.animate(run_time=0.4).shift(p(0, 0.25)),
                               ghost_toy.animate(run_time=0.4).shift(p(0, -0.25)),
                               ghost_toy.animate(run_time=0.4).shift(p(0, 0.25)),
                               m.FadeOut(ghost_toy, run_time=0.5)),
                  m.AnimationGroup(self.zoom(st.STREET, p(-558.0, 38.5), run_time=2.0),
                                   mill, m.FadeIn(*crowd.members)),
                  cues=("the catch-phrase", "setting before the public"))

        page = world.tablet(H(1.15, 3.00), length=0.8, angle=np.pi / 2, marks=())
        self.line("s22.003",
                  m.AnimationGroup(self.zoom(st.ROOM, F_ROOM, run_time=2.0),
                                   m.FadeOut(*crowd.members, run_time=1.5)),
                  m.FadeIn(page),
                  cues=("and for this purpose", "resort to writing"))

        # ── Shot 2. The treatise (¶ 2) ────────────────────────────────────────────────
        pile = [world.tablet(H(x, 3.00), length=0.8, angle=np.pi / 2, marks=14, seed=k)
                for k, x in enumerate((1.00, 0.85, 0.70, 0.55, 0.40, 0.25))]
        hall_spots = {"A": H(-1.6, 1.0), "B": H(0.4, 0.5), "C": H(2.6, 1.1), "D": H(-0.4, 1.4)}
        movers = [household["son_2"], household["wife"], household["grandson2"]]
        homes = [f.centroid() for f in movers]
        plan = (("A", "C", "B"), ("B", None, "A"), ("D", "B", None), ("C", None, "D"),
                ("A", "C", "B"), (None, None, None))

        def jump(step: tuple[str | None, ...]) -> m.Animation:
            def go() -> None:
                for f, home, key in zip(movers, homes, step):
                    f.move_to(home if key is None else hall_spots[key])
            return once(go)

        hall_timelapse = m.Succession(*(a for step in plan for a in (m.Wait(0.8), jump(step))))
        self.line("s22.004",
                  m.AnimationGroup(m.LaggedStart(*(m.FadeIn(t) for t in pile), lag_ratio=0.9,
                                                 run_time=5.4), hall_timelapse),
                  cues=("several months in privacy",))

        self.shot(F_HOUSE, st.HOUSE)  # the cut, in the pause before the line
        # 0.35 u lower than the script's line at y 42.5: there the eye's top stood level with
        # the roof's apex, 0.4 u under the frame's top, and the breath took it to 3 px of it
        # (the plane still lies 1.8 u above the roof below it)
        view_line = dg.side_view(width=5.0, eye=False).shift(p(-565.5, 42.15))
        thought_eye = dg.eye_glyph(p(-565.5, 43.50), facing=SOUTH, size=0.3)
        sight_lines = [dg.sight_line(p(-565.5, 43.31), p(x, 42.15))
                       for x in (-567.5, -566.5, -565.5, -564.5, -563.5)]
        self.line("s22.005a",
                  m.FadeIn(view_line),
                  m.FadeIn(thought_eye),
                  m.LaggedStart(*(m.Create(s) for s in sight_lines), lag_ratio=0.2),
                  m.LaggedStart(*(m.Succession(f.luster_to(1.25, run_time=0.3),
                                               f.luster_to(1.0, run_time=0.5))
                                  for f in household.values()), lag_ratio=0.15),
                  cues=("evading the Law", "a Thoughtland", "look down upon Flatland",
                        "the insides of all things"), pause=0.0)
        self.beat(0.45, m.FadeOut(view_line, thought_eye, *sight_lines, run_time=0.45))

        oc = dg.oblique_cube(side=1.6, cards=0)
        cube_at = p(-549.6, 42.3)
        cube = dg.dashed_copy(oc).move_to(cube_at)
        faces = oblique_faces(oc, cube.get_center())
        corners = [m.Dot(q + cube.get_center(), radius=0.04, color=st.EYE).set_z_index(st.Z.OVER)
                   for q in oc.corners.values()]
        six = dg.counter(0, p(-552.6, 43.2))
        eight = dg.counter(0, p(-552.6, 42.4))
        self.line("s22.005b",
                  m.Create(cube, run_time=1.5),
                  m.AnimationGroup(m.FadeIn(six, run_time=0.3), flash_faces(faces),
                                   six.count_to(6, run_time=1.5)),
                  m.AnimationGroup(m.FadeIn(eight, run_time=0.3),
                                   m.LaggedStart(*(m.FadeIn(d, run_time=0.3) for d in corners),
                                                 lag_ratio=0.5, run_time=1.5),
                                   eight.count_to(8, run_time=1.5)),
                  cues=("supposed to exist", "six Squares", "eight terminal Points"))

        # The zoom's play cuts a dashed path again for the new shot only when it ends: the Cube,
        # shrunk while the zoom cut its dashes for ROOM at its old size, showed dashes 0.56 of
        # their length until then, and they grew to 12 px in one frame. Its copy cut for ROOM at
        # its new size (for a shot 1 / 0.56 as wide at its old size) comes in with the move as
        # the Cube leaves (an introducer, which the zoom restrokes in width only), so the play's
        # end has nothing left to change.
        cube_m = dg.dashed_copy(oc, shot=st.Shot(st.ROOM / 0.56)).move_to(cube.get_center())
        cube_m.set_stroke(opacity=0.0)
        # held as `dg.dissolve` holds its paths, so the play's end keeps the dashes it is cut
        # with: a dashed path cut again from its own pieces moves them by up to a pixel
        cube_m._flat_dissolved = True
        arrive = joining(cube_m.animate(run_time=1.5).scale(0.56).move_to(M_CORNER)
                         .set_stroke(opacity=1.0))
        # the marks are made for the ROOM shot they are written in (made for HOUSE, they were
        # drawn 1.55 times too thick until the play's end restroked them)
        shot_was = st.shot().width
        st.set_shot(st.ROOM)
        writing = m.Succession(*(page.write(i, mk, run_time=0.25)
                                 for i, mk in enumerate(CUBE_MARKS[:8])))
        st.set_shot(shot_was)
        self.line("s22.006",
                  m.AnimationGroup(self.zoom(st.ROOM, F_ROOM, run_time=1.5),
                                   cube.animate(run_time=1.5).scale(0.56).move_to(M_CORNER)
                                   .set_stroke(opacity=0.0),
                                   arrive,
                                   m.FadeOut(six, eight, *corners, run_time=0.8)),
                  writing,
                  m.Indicate(cube_m, scale_factor=1.0, color=st.EDGE),
                  cues=("in writing this book", "the impossibility of drawing",
                        "necessary for my purpose"))
        self.remove(cube)

        strip = self.sight(square, world=[house, page, *pile, toy, *household.values()],
                           fog=FOG_STANDARD, label="the Square's view")
        self.line("s22.007",
                  m.AnimationGroup(strip.show(),
                                   m.Succession(*(page.write(i, mk, run_time=0.15)
                                                  for i, mk in enumerate(CUBE_MARKS[8:], start=8)))),
                  m.LaggedStart(*(page.pulse(i) for i in range(32)), lag_ratio=0.08),
                  cues=("no tablets but Lines", "difference of size and brightness"))

        self.line("s22.008",
                  m.FadeOut(cube_m, run_time=1.5),
                  self.quote("“Through Flatland to Thoughtland”", at=p(-557.0, 44.9)),
                  self.unsight(),
                  cues=("when I had finished my treatise", "Through Flatland to Thoughtland",
                        "understand my meaning"))

        # ── Shot 3. Under a cloud (¶ 3) ───────────────────────────────────────────────
        clouds = clouds_for_screen(((-4.2, 5.0, 23), (0.6, 4.0, 9), (4.6, 6.0, 37)))
        cloud_lits = put_live(self, clouds)
        k_house = st.HOUSE * 9 / 16 / 8
        drift_v = 0.08  # screen units a second (see the deviations)

        def drifts(k: float) -> list[m.Animation]:
            return [self.drift(c, p(drift_v * k, 0.0), duration=60.0) for c in clouds]

        self.line("s22.009",
                  self.zoom(st.HOUSE, F_HOUSE, run_time=2.0),
                  m.LaggedStart(*(lit.to(1.0, run_time=1.0) for lit in cloud_lits), lag_ratio=0.3),
                  *drifts(k_house), pause=0.0)

        # the street west of the house: the cut falls in s22.009's pause, which the street
        # holds while the Woman's sway begins (it must start before her walk)
        kept = (house, town, page, toy, *pile, *household.values(), *clouds)
        self.clear_shot(*kept)
        self.shot(p(-567.0, 40.0), st.STREET)
        k_street = st.STREET * 9 / 16 / 8
        walker = fg.character("square", heading=NORTH).move_to(p(-567.8, 33.5))
        tradesman = fg.make("tradesman", heading=NORTH, lite=True).move_to(p(-568.8, 39.5))
        pentagon = fg.make("pentagon", heading=SOUTH, lite=True).move_to(p(-566.2, 49.0))
        woman = fg.make("woman", heading=SOUTH, lite=True).move_to(p(-565.2, 46.0))
        self.add(walker, tradesman, pentagon, woman)
        self.beat(float(self.book["s22.009"].pause), woman.swaying("tick"), *drifts(k_street))
        strip = self.sight(walker, fog=FOG_STREET, label="the Square's view")
        self.line("s22.010",
                  m.AnimationGroup(walker.walk_to(p(-567.8, 40.0), speed=fg.STROLL),
                                   tradesman.walk_to(p(-568.8, 44.0), speed=fg.STROLL),
                                   pentagon.walk_to(p(-566.2, 41.5)),
                                   woman.walk_to(p(-565.2, 39.0)),
                                   *drifts(k_street)),
                  strip.show(),
                  m.LaggedStart(*(m.Succession(f.luster_to(1.3, run_time=0.3),
                                               f.luster_to(1.0, run_time=0.5))
                                  for f in (tradesman, pentagon, woman)), lag_ratio=0.3),
                  m.Succession(m.AnimationGroup(m.Succession(walker.eye_to(1.35, run_time=0.3),
                                                             walker.eye_to(1.0, run_time=0.8)),
                                                walker.speak(rings=1),
                                                planned_at([(pentagon, p(-566.2, 41.5), SOUTH),
                                                            (walker, p(-567.8, 40.0), NORTH)],
                                                           lambda: pentagon.face(walker))),
                               self.unsight()),
                  cues=("All pleasures palled upon me", "all sights tantalized",
                        "what it really was if seen in Three", "making my comparisons aloud"))

        # back to the house: the clients wait, and go
        self.clear_shot(*kept)
        self.shot(F_HOUSE, st.HOUSE)
        square = fg.character("square", heading=WEST).move_to(Q)
        door_out = house.outside("men", distance=1.2)
        client_a = fg.make("tradesman", heading=EAST + 0.3, lite=True).move_to(door_out)
        client_b = fg.make("pentagon", heading=EAST - 0.3, lite=True).move_to(door_out + p(0, 1.4))
        self.add(square, client_a, client_b)
        memory = m.VGroup(dg.dashed_copy(dg.oblique_cube(side=0.55, cards=0)).move_to(M_CORNER + p(-0.45, 0)),
                          dg.dashed_circle(M_CORNER + p(0.55, 0.0), 0.33))
        # `dissolve` takes only the paths that show when it is called (a stroke at opacity 0 is
        # passed over, and the dissolve is then an empty wait): call it while they show, cut for
        # the ROOM shot they are seen at, then hide them until the zoom's cue
        memory.set_stroke(opacity=0.6)
        forget = dg.dissolve(memory, run_time=1.6, seed=5, shot=st.Shot(st.ROOM))
        memory.set_stroke(opacity=0.0)
        self.add(memory)
        k_room = st.ROOM * 9 / 16 / 8
        # The clients turn, wait, and leave as the camera closes in: their walks begin with
        # the zoom, because a zoom begun while a figure walks takes it over (its restroke is a
        # tween of every styled mobject) and stops it where it is. The Pentagon, who turns
        # the long way round, goes first, so the two never meet; he slips out by the ROOM
        # frame's left edge a second after the zoom ends (the Tradesman never enters it).
        leave_b = planned_at([(client_b, door_out + p(0, 1.4), EAST - 0.8)],
                             lambda: client_b.walk_to(p(-567.0, 44.5)))
        leave_a = planned_at([(client_a, door_out, EAST + 0.8)],
                             lambda: client_a.walk_to(p(-567.0, 43.0)))
        self.line("s22.011",
                  m.AnimationGroup(m.Succession(client_a.turn_by(0.5), client_b.turn_by(-0.5)),
                                   *drifts(k_house)),
                  m.AnimationGroup(self.zoom(st.ROOM, F_ROOM, run_time=2.0),
                                   *drifts(k_room), memory.animate(run_time=1.0).set_stroke(opacity=0.6),
                                   leave_b, m.Succession(m.Wait(1.1), leave_a)),
                  m.Succession(memory.animate(run_time=0.6).set_stroke(opacity=0.4), m.Wait(0.5),
                               memory.animate(run_time=0.6).set_stroke(opacity=0.25), m.Wait(0.5),
                               forget),
                  cues=("I neglected my clients", "the contemplation of the mysteries",
                        "found daily more difficult to reproduce"), pause=0.0)
        self.beat(1.2, m.FadeOut(*clouds, run_time=1.2))
        self.remove(client_a, client_b)

        # ── Shot 4. The Cube he cannot see (¶ 4) ──────────────────────────────────────
        close = st.Shot(st.CLOSE)
        mind_dark = m.Polygon(*square.vertices())
        mind_dark.scale(0.96, about_point=square.centroid())
        mind_dark.set_stroke(width=0, opacity=0.0).set_fill(st.POINT_VOID, opacity=0.85)
        mind_dark.set_z_index(st.Z.HERO + 1)
        mind_cube = dg.oblique_cube(side=0.32, cards=0, color=st.EDGE, shot=close)
        mind_cube.move_to(square.centroid()).set_z_index(st.Z.OVER)
        self.line("s22.012",
                  self.zoom(st.CLOSE, square.get_center(), run_time=2.0),
                  m.AnimationGroup(square.eye_to(0.0, run_time=0.6), m.FadeIn(mind_dark, run_time=0.6)),
                  dg.recall(mind_cube, succeed=False, run_time=2.2),
                  cues=("about eleven months", "tried to see a Cube", "with my eye closed"))
        self.sting("st_lost", at=self.word_time("but failed"))

        true_cube = dg.oblique_cube(side=0.32, color=st.STONE, shot=close)
        # where the mind's Cube was placed (after the failed recall its box stands a little off)
        true_cube.move_to(square.centroid()).set_stroke(opacity=0.3).set_z_index(st.Z.OVER)
        self.line("s22.013",
                  dg.recall(mind_cube, succeed=True, error=0.03, run_time=2.0),
                  m.Succession(m.FadeIn(true_cube, run_time=0.2), m.FadeOut(true_cube, run_time=0.3),
                               m.FadeIn(true_cube, run_time=0.2), m.FadeOut(true_cube, run_time=0.4)),
                  cues=("though I succeeded afterwards", "exactly realized the original"))

        self.line("s22.014",
                  m.AnimationGroup(square.eye_to(0.6, run_time=0.8), m.FadeOut(mind_dark, run_time=0.8),
                                   m.FadeOut(mind_cube)),
                  square.turn_to(NORTH),
                  planned_at([(square, Q, NORTH)], lambda: square.turn_to(WEST)),
                  cues=("more melancholy than before", "take some step", "yet what, I knew not"))

        # the script's 6.0 s ease-out ran 0.5 s past the line's words; 5.2 s ends with them
        self.line("s22.015",
                  m.AnimationGroup(self.zoom(6.0, square.get_center(), run_time=5.2),
                                   square.look_to(luster=1.25, gain=1.3, run_time=1.0)),
                  cues=("sacrifice my life for the Cause",))

        # diagram space: the Grandson imagined, and the Circles
        D = p(2000.0, 2000.0)
        self.clear_shot()
        self.shot(D, st.ROOM)
        dashed_grandson = fg.character("grandson", heading=EAST).move_to(D + p(-3.2, 0.0)).hypothetical()
        ring_c = D + p(3.0, 0.0)
        circles = []
        for k in range(12):
            a = NORTH + k * 30 * DEG
            c = (fg.character("president", heading=a + np.pi) if k == 0 else
                 fg.character("counselors", heading=a + np.pi)).move_to(ring_c + 2.4 * p(np.cos(a), np.sin(a)))
            c.dim(0.5)
            circles.append(c)
        self.line("s22.016",
                  m.AnimationGroup(m.FadeIn(dashed_grandson),
                                   dg.rings(dashed_grandson.eye_point(), count=3, r1=0.7,
                                            run_time=1.6, dashed=True)),
                  m.LaggedStart(*(c.appear(run_time=0.5) for c in circles), lag_ratio=0.08),
                  cues=("convince my Grandson", "the highest and most developed Circles in the land"))

        # ── Shot 5. Dangerous utterances (¶ 5) ────────────────────────────────────────
        self.clear_shot()
        self.shot(p(-540.0, 37.6), st.ROOM)
        circle_house = world.House(p(-540.0, 38.0), R=5.0)
        gather_c = p(-540.0, 37.6)

        def toward(q: np.ndarray, c: np.ndarray = gather_c) -> float:
            d = c - q
            return float(np.arctan2(d[1], d[0]))

        host = fg.make("priest", heading=SOUTH, lite=True).move_to(p(-540.0, 39.4))
        hexagon_a = fg.make("hexagon", heading=toward(p(-541.7, 38.6)), lite=True).move_to(p(-541.7, 38.6))
        hexagon_b = fg.make("hexagon", heading=toward(p(-541.5, 36.7)), lite=True).move_to(p(-541.5, 36.7))
        octagon = fg.make("polygon:8", heading=toward(p(-538.3, 38.6)), lite=True).move_to(p(-538.3, 38.6))
        decagon = fg.make("polygon:10", heading=toward(p(-538.5, 36.7)), lite=True).move_to(p(-538.5, 36.7))
        square = fg.character("square", heading=NORTH).move_to(p(-540.0, 35.9))
        society = fg.Crowd([host, hexagon_a, hexagon_b, octagon, decagon])
        self.add(circle_house, society, square)
        self.line("s22.017",
                  m.AnimationGroup(square.luster_to(1.2), society.mill(5.0, reach=0.15, seed=17)),
                  square.speak(),
                  cues=("my spirit was too strong for me", "dangerous utterances"))

        self.line("s22.018",
                  m.AnimationGroup(hexagon_b.turn_by(0.35), decagon.turn_by(-0.35)),
                  square.speak(),
                  society.make_way(square.get_center(), radius=1.7, run_time=1.5),
                  cues=("heterodox if not treasonable", "half-seditious utterances",
                        "the highest Polygonal and Circular society"))

        self.line("s22.019a", octagon.speak(), cues=("the question arose",))

        self.line("s22.019b",
                  square.speak(),
                  host.face(square),
                  m.LaggedStart(hexagon_a.face(square), octagon.face(square), lag_ratio=0.4),
                  cues=("I would quote the saying", "an ancient Circle",
                        "considered by the majority to be mad"))

        self.line("s22.020",
                  m.AnimationGroup(dg.rings(square, count=1, r1=1.2, run_time=1.2), hexagon_b.face(square)),
                  m.AnimationGroup(dg.rings(square, count=1, r1=1.8, run_time=1.4), decagon.face(square)),
                  m.AnimationGroup(dg.rings(square, count=2, r1=2.6, run_time=1.6, opacity=0.35),
                                   host.eye_to(0.55)),
                  cues=("the eye that discerns the interiors of things", "the all-seeing land",
                        "the forbidden terms"))

        # the Local Speculative Society, in the Prefect's palace
        self.clear_shot()
        self.shot(PALACE, 60.0)
        palace, members, lecturer, paper = palace_society()
        square = fg.character("square", heading=NORTH).move_to(p(-470.0, -126.2))
        square.set_luster(1.15)
        self.add(palace)
        self.bed("murmur", layer="ambience", gain=-2)
        self.bed_gain("music", -3, ramp=2)
        self.line("s22.021",
                  m.LaggedStart(*(f.appear(run_time=0.5) for f in [*members, lecturer, square]),
                                lag_ratio=0.06),
                  self.zoom(32.0, PALACE, run_time=2.0),
                  cues=("our Local Speculative Society", "the palace of the Prefect himself"))

        self.line("s22.022",
                  m.Succession(*[a for _ in range(5) for a in (lecturer.speak(), m.Wait(0.9))]),
                  m.LaggedStart(*(m.FadeIn(t) for t in paper), lag_ratio=0.6, run_time=4.0),
                  m.AnimationGroup(members[2].luster_to(1.0, run_time=2.0),
                                   members[7].luster_to(1.0, run_time=2.0)),
                  lecturer.eye_to(1.3),
                  cues=("some extremely silly person", "an elaborate paper",
                        "limited the number of Dimensions to Two", "the Supreme alone"))

        room = st.Shot(st.ROOM)
        here = PALACE
        slots = [here + p(0.0, 2.6), here + p(2.4, 1.3), here + p(2.4, -1.1), here + p(-2.4, 1.3),
                 here + p(-2.4, -1.1)]
        v_sphere = dg.world_thumb("sphere", size=1.4, frame=False, shot=room).move_to(slots[0])
        v_hall = dg.world_thumb("hall", size=1.4, frame=False, person="hypothetical", shot=room).move_to(slots[1])
        v_cube = dg.world_thumb("cube", size=1.4, frame=False, shot=room).move_to(slots[2])
        v_house = dg.world_thumb("house", size=1.4, frame=False, person="hypothetical", shot=room).move_to(slots[3])
        self.line("s22.023a",
                  m.AnimationGroup(square.walk_to(here, end_heading=NORTH),
                                   self.zoom(st.ROOM, p(-470.0, -119.6), run_time=2.0)),
                  m.FadeIn(v_sphere, scale=0.8),
                  m.FadeIn(v_hall, scale=0.8),
                  m.FadeIn(v_cube, scale=0.8),
                  m.FadeIn(v_house, scale=0.8),
                  cues=("I so far forgot myself", "into Space", "the Assembly Hall in our Metropolis",
                        "Space again", "my return home"))

        v_line = dg.world_thumb("lineland", size=1.4, frame=False, shot=room)
        v_point = dg.world_thumb("pointland", size=1.4, frame=False, shot=room)
        v_tess = dg.world_thumb("tesseract", size=1.4, frame=False, shot=room).move_to(slots[4])
        self.line("s22.023b",
                  m.Succession(swap(v_sphere, v_line), swap(v_cube, v_point),
                               m.FadeIn(v_tess, scale=0.8, run_time=0.6)),
                  cues=("everything that I had seen and heard",))

        self.line("s22.024",
                  v_tess.tesseract.turning(run_time=7.0, turns=0.25),
                  m.AnimationGroup(m.Indicate(v_hall.person, scale_factor=1.3, color=st.EDGE),
                                   m.Indicate(v_house.person, scale_factor=1.3, color=st.EDGE)),
                  cues=("At first, indeed", "a fictitious person"))

        # the disguise thrown off: the persons, out of their thumbnails, become gold squares
        persons = []
        for v in (v_hall, v_house):
            per = v.person
            v.content.remove(per)
            self.add(per)
            persons.append(per)
        gold_a = dg.world_thumb("hall", size=1.4, frame=False, shot=room).person.move_to(persons[0])
        gold_b = dg.world_thumb("house", size=1.4, frame=False, shot=room).person.move_to(persons[1])
        on_screen = [v_line, v_hall, v_point, v_house, v_tess]
        self.line("s22.025",
                  m.AnimationGroup(m.ReplacementTransform(persons[0], gold_a),
                                   m.ReplacementTransform(persons[1], gold_b)),
                  m.AnimationGroup(square.eye_to(1.4),
                                   m.Succession(square.speak(), square.speak(), square.speak())),
                  m.AnimationGroup(m.FadeOut(*on_screen, gold_a, gold_b, run_time=1.5),
                                   *(f.eye_to(0.55, run_time=1.5) for f in [*members, lecturer])),
                  cues=("throw off all disguise", "a fervent peroration",
                        "believers in the Third Dimension"),
                  pause=1.4)
        t_end = self.word_time("believers in the Third Dimension", edge="end")
        self.bed_stop("ambience", fade=2.0, at=t_end)
        self.bed_stop("music", fade=2.0, at=t_end)
        # S22B is a TiltScene: its 0.6 s from the bare ground starts from a flat GROUND path
        # (a translucent image over the 3D world draws as if opaque), so the lift (3 levels at
        # the center) fades out here, in the last 0.6 s of the line's 2.0 s pause, and the part
        # closes to that same flat ground: the join has no step (integration pass)
        self.beat(0.6, self.ground.fade_to(st.GROUND, run_time=0.6))
        self.part_close()


# ── S22B ─────────────────────────────────────────────────────────────────────────────────

CH = p(0.0, 0.0)                     # the Council Chamber's center, where the Sphere's section stood
F_CHAMBER = p(0.0, -1.5)
W_CHAMBER = 44.0
PLACES = [p(-1.6, -4.5), p(1.6, -4.5), p(-1.6, -6.0), p(1.6, -6.0), p(-1.6, -7.5), p(1.6, -7.5)]
NEEDLE_DEG = (2.0, 3.0, 3.0, 2.0, 2.0, 3.0)  # front-left 2°, front-right 3°, alternating
PRISON = p(210.0, -230.0)
F_CELL = p(214.0, -245.54)
W_CELL = 7.0
SQ_CELL = p(213.25, -246.29)         # the Square in his cell, heading EAST
BR_PLACE = p(214.80, -246.29)        # the brother visiting, heading WEST
DOOR_OUT = p(215.33, -244.21)        # outside the cell's door
DOOR_IN = p(214.50, -245.35)         # just inside it
# The brother's way between the door and his place, round the tablet's top end: the script's
# straight leg from DOOR_IN to his place swept his west corner 0.1 u across the tablet. In by
# the door's axis to 0.55 u inside (so his turn there stays inside the wall), then to a point
# due north of his place, then straight south to it (his west corner 0.15 u off the tablet).
BR_STEP1 = p(214.533, -245.310)
BR_STEP2 = p(214.80, -245.75)
BR_FAR = p(217.6, -242.9)            # the corridor beyond the frame's top right
BR_TURN = p(215.9, -242.9)           # above the frame, over the door
BR_EXIT = p(216.2, -242.94)
D2 = p(2000.0, 2000.0)               # diagram space: the Flatland Prometheus
SHEET_C = p(214.0, -246.0)
ART1 = ("Whether I could indicate the direction which I meant when I used the words "
        "“Upward, not Northward”?")
ART2 = ("Whether I could by any diagrams or descriptions (other than the enumeration of "
        "imaginary sides and angles) indicate the Figure I was pleased to call a Cube?")


def set_heading(fig: fg.Figure, heading: float) -> fg.Figure:
    """Turn a figure at once (between shots) to a heading, about its centroid."""
    fig.rotate(heading - fig.heading, about_point=fig.centroid())
    return fig


def apex_marks(place: np.ndarray, degrees: float, *, radius: float, label_at: np.ndarray,
               shot: st.Shot) -> tuple[m.Mobject, m.Mobject]:
    """The arc at the apex of an Isosceles standing apex NORTH at `place` (sides 1.0), and its
    readout beside him, outside the figure (s22.029, s22.030)."""
    h = float(np.cos(degrees / 2 * DEG))
    half = float(np.sin(degrees / 2 * DEG))
    apex = place + p(0.0, 2 * h / 3)
    left, right = place + p(-half, -h / 3), place + p(half, -h / 3)
    arc = dg.angle_mark(apex, left, right, radius=radius, shot=shot)
    readout = dg.readout(dg.degrees(degrees), label_at, shot=shot)
    return arc, readout


def scaled_alpha(mob: m.Mobject, k: float) -> m.Mobject:
    """Every leaf's stroke and fill opacity times `k` (a drawing, never a figure)."""
    for x in mob.family_members_with_points():
        srows = np.asarray(x.stroke_rgbas, float)
        frows = np.asarray(x.fill_rgbas, float)
        if len(srows):
            x.set_stroke(opacity=float(srows[:, 3].max()) * k)
        if len(frows) and float(frows[:, 3].max()) > 0:
            x.set_fill(opacity=float(frows[:, 3].max()) * k)
    return mob


def grow_in(mob: m.Mobject, *, fade: float = 1.5, total: float = 3.5,
            grow: float = 1.08) -> m.Animation:
    """A riddle coming nearer (s22.050b): `mob` fades in over `fade` seconds while it grows by
    `grow` over `total`, one keyed tween that brings it into the scene as it begins."""
    c = mob.get_center()
    u = fade / total

    def faded(x: m.Mobject) -> m.Mobject:
        x.scale(1 / grow, about_point=c)
        x.set_opacity(0.0)
        return x

    def mid(x: m.Mobject) -> m.Mobject:
        x.scale((1 + (grow - 1) * u) / grow, about_point=c)
        return x

    def rate(t: float) -> float:
        return 0.5 * t / u if t < u else 0.5 + 0.5 * (t - u) / (1 - u)

    return m.Transform(mob, keys=(faded, mid, None), run_time=total, rate_func=rate,
                       introducer=True)


def respaced(block: m.Mobject) -> m.Mobject:
    """`cards.official` with its articles 1.5 lines apart, as it means them to be: it sets each
    article by the median bottom of all its glyphs, which for an article of several rows is a
    middle row's, so the next article began half a line into the last row of the one before
    (s22.035's article 2 ran into article 1's second line)."""
    def baseline(row: m.Mobject) -> float:
        return float(np.median([g.get_bottom()[1] for g in row.family_members_with_points()]))

    arts = list(block.articles)
    rows0 = arts[0].submobjects[-1].submobjects
    pitch = baseline(rows0[0]) - baseline(rows0[1]) if len(rows0) > 1 else 0.5625
    for prev, art in zip(arts, arts[1:]):
        last = baseline(prev.submobjects[-1].submobjects[-1])
        first = baseline(art.submobjects[-1].submobjects[0])
        art.shift(p(0.0, (last - 1.5 * pitch) - first))
    return block


class Flame(m.VGroup):
    """Prometheus's fire in side view (script/s22.md LR19, scene code by docs/library.md § 19):
    a small flame outline in `EDGE`, a teardrop with an inner tongue, no fill. Its motion and
    flicker are procedures (it is posed each frame from its drawing), so they compose."""

    def __init__(self, at: np.ndarray, *, size: float = 0.3) -> None:
        super().__init__()
        s = float(size)
        outer = [(0.0, 0.55), (0.13, 0.27), (0.26, -0.06), (0.21, -0.32), (0.0, -0.45),
                 (-0.21, -0.32), (-0.26, -0.06), (-0.13, 0.27), (0.0, 0.55)]
        inner = [(0.0, 0.18), (0.08, -0.06), (0.06, -0.22), (0.0, -0.29), (-0.06, -0.22),
                 (-0.08, -0.06), (0.0, 0.18)]
        for pts in (outer, inner):
            path = st.StyledPath()
            path.set_points_smoothly([p(x * s, y * s) for x, y in pts])
            path.px = 1.5
            path.set_fill(opacity=0).set_stroke(st.EDGE, opacity=1.0)
            path.restroke()
            self.add(path)
        self._base = [leaf.points.copy() for leaf in self.submobjects]
        self.at = np.asarray(at, float).copy()
        self._pose(self.at, 1.0, 1.0)
        self.set_z_index(st.Z.OVER)

    def restroke(self, shot: st.Shot | None = None) -> Flame:
        for leaf in self.submobjects:
            leaf.restroke(shot)
        return self

    def _pose(self, c: np.ndarray, k: float, alpha: float) -> None:
        for leaf, base in zip(self.submobjects, self._base):
            leaf.set_points(base * k + c)
            leaf.set_stroke(opacity=alpha)
        self.at = np.asarray(c, float).copy()

    def descend(self, to: np.ndarray, *, run_time: float = 2.0) -> m.Animation:
        """It comes down to `to`, wobbling in scale and brightness as it goes."""
        target = np.asarray(to, float)
        state: dict[str, np.ndarray] = {}

        def step(_: m.Mobject, a: float) -> None:
            if "c0" not in state:
                state["c0"] = self.at.copy()
            t = a * run_time
            c = state["c0"] + (target - state["c0"]) * m.smooth(a)
            self._pose(c, 1.0 + 0.08 * np.sin(2 * np.pi * 1.3 * t),
                       0.85 + 0.15 * np.cos(2 * np.pi * 1.7 * t))

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                     rate_func=m.linear, remover=True)

    def flicker(self, duration: float) -> m.Animation:
        """A few slow wobbles of scale and brightness in place, ending as it began."""
        state: dict[str, np.ndarray] = {}

        def step(_: m.Mobject, a: float) -> None:
            if "c0" not in state:
                state["c0"] = self.at.copy()
            t = a * duration
            env = float(np.sin(np.pi * a))
            self._pose(state["c0"], 1.0 + 0.08 * env * np.sin(2 * np.pi * 1.5 * t),
                       1.0 - 0.25 * env * (0.5 + 0.5 * np.sin(2 * np.pi * 2.0 * t)))

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=duration,
                                     rate_func=m.linear, remover=True)


def say_line(scene: FlatScene | TiltScene, line_id: str, *animations: m.Animation,
             cues: Sequence[str] = (), breathe: bool = True,
             pause: float | None = None) -> m.Speech:
    """A line whose animations may run past its words: they run on into its pause, which is
    shortened by as much (the line file's pause is the time after the words; `line` waits it
    after the play, so an overrun would hold the narration back by its whole length)."""
    wait = float(scene.book[line_id].pause if pause is None else pause)
    t0 = float(scene.time)
    speech = scene.line(line_id, *animations, cues=cues, pause=0.0, breathe=breathe)
    over = float(scene.time) - (t0 + float(speech.duration))
    rest = max(0.0, wait - max(0.0, over))
    if rest > 1e-3:
        scene.beat(rest, breathe=breathe)
    return speech


class S22B(TiltScene):
    """¶ 6 to ¶ 15 (s22.026 to s22.053): the arrest; the Council and the guard changed; the
    two questions; the sentence; seven years in the cell; the Flatland Prometheus; the
    memoirs; doubt; the end of Flatland."""

    section = "s22"
    lift = 3.0
    start_width = st.ROOM
    start_center = (-470.0, -119.6)

    def say(self, line_id: str, *animations: m.Animation, cues: Sequence[str] = (),
            breathe: bool = True, pause: float | None = None) -> m.Speech:
        return say_line(self, line_id, *animations, cues=cues, breathe=breathe, pause=pause)

    def construct(self) -> None:
        # ── the palace hall as S22A left it: the members frozen after the peroration ──
        palace, members, lecturer, paper = palace_society()
        for f in members:
            f.set_eye(0.55)
        members[2].set_luster(1.0)
        members[7].set_luster(1.0)
        lecturer.set_eye(0.55)
        square = fg.character("square", heading=NORTH).move_to(PALACE)
        square.set_luster(1.15)
        square.set_eye(1.4)
        self.add(palace, *paper, *members, lecturer, square)
        self.part_open()
        self.beat(1.2)

        # ── Shot 6. Arrested (¶ 6) ─────────────────────────────────────────────────────
        guard_a = fg.make("police_good", heading=NORTH).move_to(p(-471.1, -124.7))
        guard_b = fg.make("police_good", heading=NORTH).move_to(p(-468.9, -124.7))
        self.add(guard_a, guard_b)
        out_y = -124.6
        # Out at HURRY, not the script's MARCH: at a march the three left the frame 2 s past
        # the line's words and the next line began as they went, leaving no beat on the empty
        # hall; at a hurry (as the guards came in) the hall stands empty for about a second.
        self.say("s22.026",
                 m.AnimationGroup(*(m.Succession(g.walk_to(p(x, -120.9), speed=fg.HURRY),
                                                 planned_at([(g, p(x, -120.9), NORTH)],
                                                            lambda g=g, x=x: g.walk_to(p(x, out_y), speed=fg.HURRY)))
                                    for g, x in ((guard_a, -471.1), (guard_b, -468.9)))),
                 square.walk_to(p(-470.0, out_y), speed=fg.HURRY),
                 cues=("Need I say", "at once arrested"))
        self.sting("door", at=self.word_time("arrested"))

        # ── Shot 7. The Council and the guard (¶ 7) ────────────────────────────────────
        self.clear_shot()
        self.shot(F_CHAMBER, W_CHAMBER)
        chamber = world.building("chamber", CH, R=18)
        president = fg.character("president", heading=SOUTH).move_to(p(0.0, 10.0))
        counselors = []
        for k in range(1, 12):
            a = (90 - 30 * k) * DEG
            counselors.append(fg.character("counselors", heading=a + np.pi)
                               .move_to(10.0 * p(np.cos(a), np.sin(a))))
        junior = [counselors[4], counselors[6]]  # bearings −60° and −120°
        guard = [fg.make("police_good", heading=NORTH).move_to(q) for q in PLACES]
        square = fg.character("square", heading=135 * DEG).move_to(p(2.7, -2.7))
        ghost_sphere = fg.character("sphere").move_to(CH).hypothetical()
        self.add(chamber, president, *counselors, *guard, square)
        self.bed("bed_council", fade=3)
        self.say("s22.027",
                 square.walk_to(CH, end_heading=NORTH),
                 m.Succession(m.FadeIn(ghost_sphere, run_time=0.4),
                              m.Indicate(ghost_sphere, scale_factor=1.1, color=st.EDGE),
                              m.FadeOut(ghost_sphere, run_time=1.0)),
                 m.Succession(square.speak(), m.Wait(0.6), square.speak(), m.Wait(0.6)),
                 cues=("Next morning", "where but a very few months ago the Sphere had stood",
                       "to begin and to continue my narration"))

        self.say("s22.028", self.zoom(st.ROOM, p(0.0, 7.4), run_time=2.0), cues=("But from the first",))

        s44 = st.Shot(W_CHAMBER)
        arc55, ro55 = apex_marks(PLACES[1], 55.0, radius=0.35, label_at=p(3.6, -3.95), shot=s44)
        needles = []
        for i, deg in enumerate(NEEDLE_DEG):
            side = 1.0 if PLACES[i][0] > 0 else -1.0
            needles.append(fg.Isosceles(deg, heading=NORTH).move_to(p(2.0 * side, -14.6)))
        self.add(*needles)

        def out_lane(s: float) -> m.Animation:
            # Each 55° walks one straight leg from his place through the gap, on to y −15.2
            # (x ±3.88, ±4.48, ±6.13, outward of the needles' lane from x ±2.0). Walked to the
            # gap and on to p(±4.4, −14.6), each stopped there 0.4 s to turn while the man behind
            # him kept the march, and the two overlapped (33.1 to 35.2 s in the final render).
            # Stopped at y −14.6, the outer man's base corner stood 10 px under the frame's edge
            # and his glow showed on its last rows until the cut; at y −15.2 it stands 36 px under.
            idx = (1, 3, 5) if s > 0 else (0, 2, 4)
            gap = p(2.6 * s, -9.2)
            walks = []
            for i in idx:
                away = gap + (gap - PLACES[i]) * ((-15.2 - gap[1]) / (gap[1] - PLACES[i][1]))
                walks.append(guard[i].walk_to(away, speed=fg.MARCH))
            return m.AnimationGroup(*walks)

        def in_lane(s: float) -> m.Animation:
            # Each needle walks one straight leg from below the frame to its place, through its
            # column's gap in the ring at x ±1.7 to ±1.8 (inward of the outgoing men's ±2.6), and
            # turns north there within the same motion, planned from the heading it arrives with.
            # Walked to p(±2.6, −9.2) and on to their places, each halted 0.4 s at that corner to
            # turn while the needle behind it kept the march, and the two ran together (38.3 to
            # 40.4 s in both final renders). They set off 0.8 s later than then, so they settle
            # when they did; the front needle passes the outgoing front man 0.74 u clear, not 0.10.
            idx = (1, 3, 5) if s > 0 else (0, 2, 4)
            parts = []
            for j, i in enumerate(idx):
                lane = needles[i].walk_to(PLACES[i], speed=fg.MARCH, end_heading=NORTH)
                parts.append(m.Succession(m.Wait(1.0 * j), lane) if j else lane)
            return m.AnimationGroup(*parts)

        relief = m.AnimationGroup(*(m.AnimationGroup(out_lane(s), m.Succession(m.Wait(5.0), in_lane(s)))
                                    for s in (1.0, -1.0)))
        t_guard = self.predict("s22.029", "a guard of the better sort of Policemen")
        t_inferior = self.predict("s22.029", "an inferior class of 2° or 3°")
        settle = t_guard + 2.0 + float(relief.run_time)
        arc2, ro2 = apex_marks(PLACES[0], 2.0, radius=0.35, label_at=p(-2.6, -3.9), shot=s44)
        arc3, ro3 = apex_marks(PLACES[1], 3.0, radius=0.35, label_at=p(2.6, -3.9), shot=s44)
        # the marks begin as the needles settle: with the needles' turns to north (0.4 s), marks
        # begun 0.1 s later would end past the line's pause and hold the next line back
        self.say("s22.029",
                 m.AnimationGroup(self.zoom(W_CHAMBER, F_CHAMBER, run_time=2.0), president.speak()),
                 m.AnimationGroup(m.Succession(m.AnimationGroup(m.Create(arc55, run_time=0.5),
                                                                m.FadeIn(ro55, run_time=0.5)),
                                               m.Wait(1.0), m.FadeOut(arc55, ro55, run_time=0.5)),
                                  m.Succession(m.Wait(2.0), relief)),
                 m.Succession(m.Wait(max(0.0, settle - t_inferior)),
                              m.AnimationGroup(m.Create(arc2, run_time=0.6), m.FadeIn(ro2, run_time=0.6),
                                               m.Create(arc3, run_time=0.6), m.FadeIn(ro3, run_time=0.6))),
                 cues=("for the President", "a guard of the better sort of Policemen",
                       "an inferior class of 2° or 3°"))
        self.remove(*guard)

        # the camera on the needles' vertices
        self.remove(arc2, ro2, arc3, ro3)
        self.shot(p(0.0, -4.2), st.CLOSE)
        sc = st.Shot(st.CLOSE)
        arc2c, ro2c = apex_marks(PLACES[0], 2.0, radius=0.25, label_at=p(-1.78, -3.80), shot=sc)
        arc3c, ro3c = apex_marks(PLACES[1], 3.0, radius=0.25, label_at=p(1.78, -3.80), shot=sc)
        self.add(arc2c, ro2c, arc3c, ro3c)
        self.say("s22.030", self.pan(p(0.35, -4.1), run_time=3.0))

        self.say("s22.031",
                 m.Succession(*(m.Succession(dg.rings(p(0.0, 0.35), count=1, r0=0.2, r1=6.0,
                                                      run_time=2.0, opacity=0.22), m.Wait(0.6))
                                for _ in range(3))),
                 cues=("my story was to be kept secret",))

        reg = cards.register("The guard in attendance",
                             [("the better sort of Policemen", "55°"), ("an inferior class", "2° or 3°")],
                             shot=cards.SCREEN)
        # on the empty floor between the Square and the guard (at 7.4 screen units it is too wide
        # for the upper left, where it would cover him)
        reg.move_to(p(0.0, 0.95))
        reg_lit, row_lit = Lit(reg), Lit(reg.rows[0])
        add_live(self, reg)
        reg_lit.set(0.0)
        # The register waits 1.2 s into the zoom: it is laid out for the ROOM frame, and at the
        # zoom's start the CLOSE-sized needles still stand where its rows go (its "2° or 3°"
        # lay across the 3° needle); by then their apexes are below it.
        self.say("s22.032",
                 m.AnimationGroup(self.zoom(st.ROOM, p(0.0, -3.0), run_time=2.0),
                                  m.FadeOut(arc2c, ro2c, arc3c, ro3c, run_time=0.6),
                                  m.Succession(m.Wait(1.2), reg_lit.to(1.0, run_time=1.0))),
                 row_lit.to(0.4, run_time=1.2),
                 cues=("this being the case", "the cheaper for the more expensive victims"))

        # ── Shot 8. Two questions (¶ 8 to ¶ 11) ────────────────────────────────────────
        self.remove_from_screen(reg)  # it goes with the cut
        self.shot(F_CHAMBER, W_CHAMBER)
        self.say("s22.033",
                 m.AnimationGroup(*(c.look_to(luster=1.15, eye=1.2) for c in junior)),
                 president.speak(),
                 cues=("some of the junior Circles had been moved", "asked me two questions"))

        # The block, its articles 1.5 lines apart, is 3.5 u tall: the frame stands higher than
        # the script's (0, 0.6) so that it spans y 1.24 to 4.76, its heading 0.4 u under the
        # frame's top, and the trial tablet lies 0.4 u under its last row and 0.35 u above the
        # Square's north corner (the Square still clears the strip's zone by 1 u)
        self.shot(p(0.0, 1.15), st.ROOM)
        questions = respaced(cards.official("Two questions", [ART1, ART2], width=12.0,
                                            shot=st.Shot(st.ROOM))).move_to(p(0.0, 3.0))
        strip = self.sight(needles[1], world=[square, president, *counselors, chamber],
                           fog=FOG_STREET, label="a guard's view", cone=False)
        self.say("s22.034",
                 m.AnimationGroup(m.FadeIn(questions.heading), m.FadeIn(questions.articles[0]), strip.show()),
                 m.Succession(square.eye_to(1.3, run_time=0.3), square.turn_by(np.pi / 4),
                              square.turn_by(-np.pi / 2), square.turn_by(np.pi / 4),
                              square.eye_to(0.8, run_time=0.5)),
                 cues=("1. Whether I could indicate the direction", "Upward, not Northward"))

        trial_tablet = world.tablet(p(-0.15, 0.85), length=0.8, angle=0.0, marks=CUBE_MARKS)
        self.say("s22.035",
                 m.FadeIn(questions.articles[1]),
                 m.FadeIn(trial_tablet),
                 m.AnimationGroup(trial_tablet.animate(run_time=1.2).set_stroke(opacity=0.3), self.unsight()),
                 cues=("2. Whether I could by any diagrams or descriptions",
                       "the enumeration of imaginary sides and angles", "call a Cube"))
        self.bed_stop("music", fade=2.0, at=self.word_time("call a Cube", edge="end"))

        self.say("s22.036",
                 m.AnimationGroup(m.FadeOut(questions.heading, *questions.articles, trial_tablet,
                                            run_time=1.2), square.speak()),
                 square.look_to(luster=1.15, eye=1.2),
                 cues=("I declared", "commit myself to the Truth"))

        # ── Shot 9. The sentence (¶ 12) ────────────────────────────────────────────────
        self.shot(p(0.0, 7.4), st.ROOM)
        self.say("s22.037", president.speak(), president.eye_to(1.0),
                 cues=("The President replied", "I could not do better"))

        self.shot(F_CHAMBER, W_CHAMBER)
        c0 = square.get_center()
        # each file's places 0.85 u apart, not the script's 0.6: a needle's apex stands 0.67 u
        # ahead of its centroid, so each one arriving apex north crossed the needle already lying
        # across the file above it (a "T"); its apex now stops about 0.17 u short of it
        offsets = (p(-1.05, 0.85), p(1.05, 0.85), p(-1.05, 0.0), p(1.05, 0.0), p(-1.05, -0.85),
                   p(1.05, -0.85))
        self.say("s22.038",
                 m.LaggedStart(*(n.walk_to(c0 + off, end_heading=(WEST if off[0] < 0 else EAST),
                                           speed=fg.MARCH) for n, off in zip(needles, offsets)),
                               lag_ratio=0.15),
                 cues=("perpetual imprisonment",))
        self.sting("st_sentence", at=self.word_time("perpetual imprisonment"))
        self.sting("door", at=self.word_time("to pass", edge="end"))

        # the State Prison's row of cells
        self.clear_shot()
        self.shot(p(214.0, -243.84), st.STREET)
        prison = world.building("prison", PRISON, R=36, door_cells=(4.0, 8.0))
        cell = prison.cells[4.0]
        prison.remove(cell)  # it breaks first (s22.053), so it stands apart from the prison
        # The brother's cell stands apart from the prison as well: a closed cell takes its place
        # at the cut back from the side view (before s22.047a), for the last shot.
        brother_cell = prison.cells[8.0]
        prison.remove(brother_cell)
        town_plan = world.TOWN.build((84.0, -319.0, 344.0, -173.0), detail="plan", skip=("prison",))
        memo_tablets = [world.tablet(p(213.6, y), length=0.7, angle=0.0, marks=10, seed=60 + k)
                        for k, y in enumerate((-244.84, -245.04, -245.24))]
        # 0.08 u lower than the script's y −246.24 (its middle now level with the two Squares):
        # the Square, come in at DOOR_IN, had his south corner 0.07 u from its top end
        cell_tablet = world.tablet(p(214.15, -246.32), length=0.9, angle=np.pi / 2,
                                   marks=[(0.49, 0.51, 1.0)])
        brother = fg.character("brother", heading=WEST).move_to(p(217.8, -246.24))
        brother.set_luster(1.15)
        jailer = fg.make("police_low", heading=WEST).move_to(p(221.8, -242.44))
        needle_b = fg.Isosceles(3.0, heading=EAST).move_to(p(209.0, -242.74))
        square = fg.character("square", heading=EAST).move_to(p(207.5, -242.74))
        needle_a = fg.Isosceles(2.0, heading=EAST).move_to(p(206.0, -242.74))
        self.add(town_plan, prison, cell, brother_cell, *memo_tablets, cell_tablet, brother, jailer,
                 needle_a, square, needle_b)
        self.say("s22.039",
                 m.AnimationGroup(needle_b.walk_to(p(217.2, -242.74), speed=fg.MARCH),
                                  square.walk([p(214.4, -242.74), DOOR_OUT], speed=fg.MARCH),
                                  needle_a.walk_to(p(212.4, -242.74), speed=fg.MARCH),
                                  self.zoom(st.ROOM, p(216.2, -245.44), run_time=3.0)),
                 brother.eye_to(1.2),
                 m.Succession(cell.open(),
                              planned_at([(square, DOOR_OUT, heading_of(p(214.4, -242.74), DOOR_OUT))],
                                         lambda: square.walk_to(DOOR_IN)),
                              cell.shut()),
                 cues=("no discomfort that was not necessary to preclude escape",
                       "occasionally permitted to see my brother", "who had preceded me to my prison"),
                 pause=0.0)
        self.beat(2.0, needle_a.walk_to(p(215.2, -242.74), speed=fg.MARCH),
                  needle_b.walk_to(p(219.0, -242.74), speed=fg.MARCH))

        # ── Shot 10. Seven years (¶ 13) ────────────────────────────────────────────────
        self.remove(needle_a, needle_b)
        self.shot(F_CELL, W_CELL)
        square.move_to(SQ_CELL)
        set_heading(square, EAST)
        brother.move_to(BR_FAR)
        set_heading(brother, WEST)
        brother.set_luster(1.0)
        brother.set_eye(1.0)
        jailer.move_to(p(209.8, -243.79))
        set_heading(jailer, EAST)
        # The counter of weeks, its caption, and the year tally come with the cut, not in
        # s22.039's pause as the script has it: at that ROOM framing the corridor runs along
        # the frame's top, and the counter in the upper right lay over the jailer's needle.
        # Live (the counter counts), its paint set by a procedure (the breath cannot move it).
        weeks = dg.counter(0, p(5.3, 3.2), shot=cards.SCREEN, align="right")
        weeks_caption = st.text("weeks", 36, italic=True, shot=cards.SCREEN)
        weeks_caption.next_to(weeks, m.RIGHT, buff=0.14).align_to(weeks, m.DOWN)
        years = dg.tally(0, p(5.75, 2.62), capacity=7, shot=cards.SCREEN)
        weeks_group = m.VGroup(weeks, weeks_caption, years)
        weeks_lit = Lit(weeks_group)
        add_live(self, weeks_group)
        weeks_lit.set(0.0)
        # depth 12 (the cue's table gives 8): with the +3 swell of s22.048 still up and the
        # music box's loud bars there, the bed sat only 11.7 LU under "Alas, it is not always
        # so" (sound.md § 7.5 asks 15 in every line); it still rises to its level in the pauses
        self.bed("bed_prison", fade=4, depth=12.0)
        self.say("s22.040",
                 m.AnimationGroup(m.Succession(weeks_lit.to(1.0, run_time=0.6),
                                               weeks.count_to(52, run_time=8.4, rate_func=m.linear,
                                                                              words=weeks_caption)),
                                  m.Succession(m.Wait(9.0), years.reveal(0)),
                                  brother.walk([BR_TURN, DOOR_OUT])),
                 m.Succession(cell.open(),
                              planned_at([(brother, DOOR_OUT, heading_of(BR_TURN, DOOR_OUT))],
                                         lambda: brother.walk([BR_STEP1, BR_STEP2, BR_PLACE])),
                              planned_at([(brother, BR_PLACE, SOUTH)],
                                         lambda: brother.turn_to(WEST)),
                              cell.shut()),
                 jailer.walk_to(p(213.4, -243.79), speed=fg.MARCH),
                 cues=("Seven years have elapsed", "the occasional visits of my brother",
                       "debarred from all companionship"))

        brother_marks = dg.equal_marks(brother.vertices(), count=1)
        self.say("s22.041",
                 m.Create(brother_marks),
                 brother.luster_to(1.1),
                 m.AnimationGroup(m.FadeOut(brother_marks), square.eye_to(0.85)),
                 cues=("one of the best of Squares", "cheerful", "the bitterest pain"))

        # what the brother saw, remembered: a small Council ring and the Sphere's sections
        k_cell = W_CELL * 9 / 16 / 8
        ring_c_screen = p(-5.2, 2.55)
        ring_parts = m.VGroup()
        for j in range(12):
            a = NORTH + j * 30 * DEG
            dot = m.Circle(radius=0.07).move_to(ring_c_screen + 0.7 * p(np.cos(a), np.sin(a)))
            dot.set_stroke(st.STONE, width=cards.SCREEN.sw(1.5), opacity=1.0).set_fill(opacity=0)
            ring_parts.add(dot)
        clerk = m.Square(side_length=0.12).move_to(ring_c_screen + p(0.0, 0.42))
        clerk.set_stroke(st.STONE, width=cards.SCREEN.sw(1.5), opacity=1.0).set_fill(opacity=0)
        ring_parts.add(clerk)
        memory_ring = screen_to_world(self, ring_parts)
        # the ring's center as placed: `screen_to_world` places it for the frame as it is now,
        # breath and all (up to 0.1 u and 1.5 % off F_CELL), and the Sphere's sections must
        # grow from its middle
        ring_c = np.mean([d.get_center() for d in memory_ring[:12]], axis=0)
        sec_r = 0.36 * self._frame_height() / 8.0
        self.say("s22.042",
                 m.FadeIn(memory_ring),
                 m.Succession(*(dg.rings(ring_c, count=1, r0=0.01 * k_cell, r1=sec_r, run_time=1.6,
                                         dashed=True, returning=True, opacity=0.7) for _ in range(2))),
                 m.FadeOut(memory_ring, run_time=1.5),
                 cues=("He was present", "the Sphere’s changing sections", "the explanation of the phenomena"))

        strip = self.sight(brother, world=[square, cell, cell_tablet, *memo_tablets], fog=FOG_STANDARD,
                           label="the brother's view")
        weeks_52_200 = 9.0
        self.say("s22.043a",
                 m.AnimationGroup(weeks.count_to(200, run_time=weeks_52_200, rate_func=m.linear),
                                  m.Succession(m.Wait(weeks_52_200 * 52 / 148), years.reveal(1),
                                               m.Wait(weeks_52_200 * 52 / 148 - 0.3), years.reveal(2))),
                 m.AnimationGroup(strip.show(),
                                  m.Succession(cell_tablet.rewrite(0, (0.25, 0.75, 1.0), run_time=1.0),
                                               cell_tablet.rewrite(0, (0.49, 0.51, 1.0), run_time=1.0)),
                                  dg.rings(ring_c, count=1, r0=0.01 * k_cell, r1=sec_r, run_time=2.0,
                                           dashed=True, returning=True, opacity=0.7)),
                 self.unsight(),
                 cues=("scarcely a week has passed during seven whole years",
                       "a repetition of the part I played", "in that manifestation"))

        def state(door: str | None = None, there: bool | None = None,
                  jail_x: float | None = None) -> m.Animation:
            def go() -> None:
                if door == "open":
                    cell.open(run_time=0)
                elif door == "shut":
                    cell.shut(run_time=0)
                if there is True:
                    brother.move_to(BR_PLACE)
                    set_heading(brother, WEST)
                elif there is False:
                    brother.move_to(BR_FAR)
                if jail_x is not None:
                    jailer.move_to(p(jail_x, -243.79))
            return once(go)

        seg, dot = (0.25, 0.75, 1.0), (0.49, 0.51, 1.0)
        visits_fast = m.Succession(
            m.Wait(0.7), cell_tablet.rewrite(0, seg, run_time=0.1),
            m.Wait(0.6), cell_tablet.rewrite(0, dot, run_time=0.1),
            m.Wait(0.5), state("open", False, 211.3),
            m.Wait(0.45), state("shut"),
            m.Wait(0.4), state("open", True, 214.2),
            m.Wait(0.35), state("shut"),
            m.Wait(0.3), cell_tablet.rewrite(0, seg, run_time=0.08),
            m.Wait(0.3), cell_tablet.rewrite(0, dot, run_time=0.08),
            m.Wait(0.3), state("open", False, 212.2),
            m.Wait(0.25), state("shut"),
            m.Wait(0.25), state("open", True),
            m.Wait(0.2), state("shut", None, 213.4))
        analogy = []
        for text, y in (("2 · 4 · 8", -244.84), ("2 · 4 · 6", -245.14)):
            row = dg.readout(text, p(211.75, y))
            row.set_fill(opacity=0.7)
            g = list(row.submobjects)
            analogy.append([m.VGroup(g[0]), m.VGroup(*g[1:3]), m.VGroup(*g[3:5])] if len(g) >= 5 else [row])
        analogy_a, analogy_b = analogy
        self.say("s22.043b",
                 m.AnimationGroup(visits_fast,
                                  weeks.count_to(300, run_time=5.0, rate_func=m.linear),
                                  m.Succession(m.Wait(0.4), years.reveal(3), m.Wait(2.3), years.reveal(4)),
                                  m.LaggedStart(*(m.FadeIn(r) for r in analogy_a), lag_ratio=0.5)),
                 m.AnimationGroup(m.LaggedStart(*(m.FadeIn(r) for r in analogy_b), lag_ratio=0.4),
                                  weeks.count_to(364, run_time=2.5, rate_func=m.linear),
                                  m.Succession(m.Wait(0.45), years.reveal(5), m.Wait(1.75), years.reveal(6))),
                 cues=("ample descriptions of all the phenomena in Spaceland", "derivable from Analogy"))

        # the counter, caption, and tally go by a procedure on their paint (a fade, a tween of
        # live members, would hold them in the world while the frame breathes); a new `Lit`,
        # because the counter's digits are new glyphs since it counted
        weeks_out = Lit(weeks_group)
        self.say("s22.044",
                 m.AnimationGroup(brother.eye_to(0.55, run_time=1.0),
                                  m.FadeOut(*analogy_a, *analogy_b), weeks_out.to(0.0, run_time=1.0),
                                  m.Succession(m.Wait(1.0), brother.turn_to(NORTH))),
                 m.Succession(brother.speak(rings=1),
                              m.AnimationGroup(cell.open(),
                                               planned_at([(brother, BR_PLACE, NORTH)],
                                                          lambda: brother.walk([BR_STEP2, BR_STEP1, DOOR_OUT, BR_EXIT]))),
                              cell.shut()),
                 cues=("has not yet grasped the nature of the Third Dimension", "frankly avows his disbelief"))
        self.remove(brother)
        self.remove_from_screen(weeks_group)

        # ── Shot 11. The Flatland Prometheus (¶ 14) ────────────────────────────────────
        zero = dg.readout("0", p(216.4, -244.44))
        converts_caption = st.text("converts", 36, italic=True)
        converts_caption.next_to(zero, m.DOWN, buff=0.06)
        self.say("s22.045",
                 m.FadeIn(zero, converts_caption),
                 square.luster_to(0.95),
                 cues=("absolutely destitute of converts", "made to me for nothing"), pause=0.0)
        self.beat(0.45, m.FadeOut(zero, converts_caption, run_time=0.45))

        self.shot(D2, st.ROOM)
        sv = dg.side_view(width=12.0, eye=False).shift(D2 + p(0.0, -0.8))
        rock_pts = ((-6.0, -0.8), (-5.72, -0.18), (-5.48, -0.33), (-5.22, 0.52), (-5.0, 0.36),
                    (-4.8, 1.55), (-4.66, 1.28), (-4.52, 1.95), (-4.55, 1.2), (-4.62, 0.45),
                    (-4.42, -0.08), (-4.28, -0.8))
        rock = st.polyline([D2 + p(x, y) for x, y in rock_pts], px=1.5, color=st.STONE)
        titan = m.Circle(radius=0.35).move_to(D2 + p(-4.15, 1.0))
        titan.set_stroke(st.EDGE, width=st.shot().sw(2.0), opacity=1.0).set_fill(opacity=0)
        bonds = m.VGroup(st.polyline([D2 + p(-4.40, 1.25), D2 + p(-4.56, 1.42)], px=1.5, color=st.STONE),
                         st.polyline([D2 + p(-4.42, 0.78), D2 + p(-4.60, 0.62)], px=1.5, color=st.STONE))
        flame = Flame(D2 + p(-3.8, 1.1), size=0.3)
        lit_line = st.polyline([D2 + p(-4.1, -0.8), D2 + p(-2.7, -0.8)], px=3.0, color=st.EDGE)
        lit_glow = st.polyline([D2 + p(-4.1, -0.8), D2 + p(-2.7, -0.8)], px=11.0, color=st.EDGE)
        lit_glow.set_stroke(opacity=0.12)
        mortals_lit = m.VGroup(lit_glow, lit_line)
        sq_line = st.polyline([D2 + p(2.145, -0.8), D2 + p(2.855, -0.8)], px=3.0, color=st.EDGE)
        sq_glow1 = st.polyline([D2 + p(2.145, -0.8), D2 + p(2.855, -0.8)], px=21.0, color=st.GOLD)
        sq_glow1.set_stroke(opacity=0.07)
        sq_glow2 = st.polyline([D2 + p(2.145, -0.8), D2 + p(2.855, -0.8)], px=9.0, color=st.GOLD)
        sq_glow2.set_stroke(opacity=0.16)
        edge_on_square = m.VGroup(sq_glow1, sq_glow2, sq_line)
        cell_ticks = m.VGroup(st.polyline([D2 + p(1.75, -0.8), D2 + p(1.75, -0.42)], px=2.0, color=st.STONE),
                              st.polyline([D2 + p(3.25, -0.8), D2 + p(3.25, -0.42)], px=2.0, color=st.STONE))
        countrymen = m.VGroup(*(st.polyline([D2 + p(a, -0.8), D2 + p(b, -0.8)], px=3.0, color=st.EDGE)
                                .set_stroke(opacity=0.35) for a, b in ((3.85, 4.35), (4.6, 4.95), (5.2, 5.7))))
        empty_path = st.dashed(D2 + p(2.5, 3.2), D2 + p(2.5, -0.15), px=1.5, color=st.STONE)
        self.say("s22.046",
                 m.AnimationGroup(m.FadeIn(sv), m.Create(rock), m.FadeIn(titan), m.Create(bonds), m.FadeIn(flame)),
                 m.AnimationGroup(m.Succession(flame.descend(D2 + p(-3.8, -0.665), run_time=2.0),
                                               m.FadeIn(mortals_lit, run_time=0.6)),
                                  m.Succession(m.Wait(2.0), flame.flicker(0.6))),
                 m.AnimationGroup(m.FadeIn(edge_on_square), m.Create(cell_ticks), m.FadeIn(countrymen)),
                 m.Succession(m.Create(empty_path, run_time=1.0), m.FadeOut(empty_path, run_time=0.6)),
                 cues=("Prometheus up in Spaceland was bound", "bringing down fire for mortals",
                       "poor Flatland Prometheus", "bringing down nothing to my countrymen"))

        # back to the cell: from here the sheet is all the ground there is
        self.remove(sv, rock, titan, bonds, flame, mortals_lit, edge_on_square, cell_ticks, countrymen)
        # The brother's cell breaks with the town in the last shot, as the script has it, its
        # dashes cut for the 330 u frame. A closed cell with its door's jambs takes its place here,
        # while the side view is up (the cell frame shows only its west corner). Cut for that
        # frame, a closed pentagon falls into whole periods anchored on its corners, four pieces a
        # side, as the other cells do; the open outline of the cell with a door lost its corners
        # (its west corner turned into a chamfer on s22.053's first frame). Broken at the cell
        # frame's 7 u with the Square's cell instead, it drifted at most 36 px of that frame and
        # stood whole beside his cell through the rise and the tilt, while every other cell broke.
        brother_last = world.building("cell", brother_cell.center, R=1.8)
        brother_last.add(brother_cell[1].copy())
        self.remove(brother_cell)
        self.add(brother_last)
        self.shot(F_CELL, W_CELL)
        self.remove_from_screen(self.ground)
        sheet = m.Rectangle(width=260.0, height=146.0, stroke_width=0)
        sheet.set_fill(st.GROUND, opacity=1.0).move_to(p(214.0, -246.0, -0.02)).set_z_index(-50)
        self.add(sheet)
        jailer.move_to(p(209.4, -243.79))  # gone along the corridor, out of the frame
        memoirs = [t.copy() for t in memo_tablets]
        self.add(*memoirs)
        self.say("s22.047a",
                 m.AnimationGroup(*(t.animate(run_time=0.8).set_stroke(opacity=1.0) for t in memoirs)),
                 m.LaggedStart(*(t.animate(run_time=4.5, rate_func=m.ease_in_sine).scale(3.0)
                                 .set_stroke(opacity=0.0) for t in memoirs), lag_ratio=0.15),
                 cues=("these memoirs", "I know not how"))
        self.remove(*memoirs)

        self.say("s22.047b", square.look_to(luster=1.25, eye=1.25, gain=1.35, run_time=1.2),
                 cues=("a race of rebels",))

        # ── Shot 12. Doubt, and the end of Flatland (¶ 15) ─────────────────────────────
        self.bed_gain("music", 3, ramp=4)
        self.say("s22.048", square.eye_to(1.35))
        # "from s22.049": the fall begins as s22.048's words end, in the pause before it
        self.bed_gain("music", -3, ramp=4, at=self.word_time("brighter moments", edge="end"))
        self.say("s22.049", square.look_to(eye=0.7, luster=0.9, gain=1.0, run_time=1.2))

        cubes = []
        for err, seed in ((0.03, 1), (0.05, 2)):
            c = dg.oblique_cube(side=0.9, cards=0, error=err, seed=seed, color=st.EDGE, shot=cards.SCREEN)
            c.move_to(p(-5.2, 2.4)).set_stroke(opacity=0.7)
            cubes.append(screen_to_world(self, c))
        cube_a, cube_b = cubes
        swap_ab = [m.Succession(m.FadeOut(cube_a, run_time=0.15), m.FadeIn(cube_b, run_time=0.15), m.Wait(0.35),
                                m.FadeOut(cube_b, run_time=0.15), m.FadeIn(cube_a, run_time=0.15), m.Wait(0.35))
                   for _ in range(2)]
        self.say("s22.050a", m.Succession(m.FadeIn(cube_a, run_time=0.3), *swap_ab), cues=("the exact shape",))

        q2 = cards.quotation("“Upward, not Northward”", shot=cards.SCREEN).move_to(p(0.0, 3.35))
        q2 = screen_to_world(self, q2)
        self.say("s22.050b", m.FadeOut(cube_a), grow_in(q2, fade=1.5, total=3.5, grow=1.08),
                 cues=("my nightly visions", "Upward, not Northward"))

        clouds = clouds_for_screen(((-5.0, 4.0, 23), (5.2, 3.6, 9))) + clouds_for_screen(((6.0, 2.4, 37),), top=1.95)
        cloud_lits = put_live(self, clouds)
        flit_cube = dg.dashed_copy(dg.oblique_cube(side=0.30, cards=0)).move_to(p(212.95, -245.65))
        flit_circle = dg.dashed_circle(p(213.6, -245.62), 0.15)
        self.say("s22.051",
                 m.AnimationGroup(m.LaggedStart(*(lit.to(1.0, run_time=1.0) for lit in cloud_lits), lag_ratio=0.3),
                                  m.FadeOut(q2, run_time=0.8)),
                 m.AnimationGroup(m.Succession(m.FadeIn(flit_cube, run_time=0.4),
                                               flit_cube.animate(run_time=3.6).move_to(p(211.4, -243.94))
                                               .scale(0.4).set_stroke(opacity=0.0)),
                                  m.Succession(m.FadeIn(flit_circle, run_time=0.4),
                                               flit_circle.animate(run_time=3.6).move_to(p(216.7, -244.04))
                                               .scale(0.4).set_stroke(opacity=0.0))),
                 cues=("the martyrdom which I endure", "Cubes and Spheres flit away"))
        self.remove(flit_cube, flit_circle)

        lands = []
        for kind, x in (("cube", -2.2), ("lineland", 0.0), ("pointland", 2.2)):
            v = dg.world_thumb(kind, size=1.4, frame=False, shot=cards.SCREEN).move_to(p(x, 3.3))
            lands.append(screen_to_world(self, scaled_alpha(v, 0.35)))
        v_three, v_one, v_none = lands
        self.say("s22.052", m.FadeIn(v_three), m.LaggedStart(m.FadeIn(v_one), m.FadeIn(v_none), lag_ratio=0.5),
                 cues=("the Land of Three Dimensions", "the Land of One or None"))

        # the last shot: the wall, the tablets, and Flatland break; the camera rises; edge-on.
        # The feature's table dip (depth 6 at level -4) leaves it only about 11 LU under the
        # narration of s22.053; sound.md § 7.5 asks 15 everywhere, so it dips 12 dB while the
        # line speaks and comes up to its full level as the words end (the tilt, the drone).
        self.bed("finale", fade=4, depth=12.0)
        t0 = float(self.time)
        t_tab = self.predict("s22.053", "these very tablets")
        t_all = self.predict("s22.053", "all the substantial realities of Flatland itself")
        wide = st.Shot(330.0)
        x0, y0, x1, y1 = 214.0 - 130.0, -246.0 - 73.0, 214.0 + 130.0, -246.0 + 73.0
        # The rim is its four sides, each a path of its own, run on past its corners by half its
        # width so that its corners stand square at the 330 u frame it is drawn in. ManimGX
        # miters every corner in 3D, and cuts one straight across while its point would lie more
        # than five widths out: drawn as one closed path, the rim seen at a grazing angle (the
        # camera 1 px above the plane) grew a point about 7 px long at each end of the remnant
        # in one frame (344.50 s), as its corners' angle on screen passed that limit.
        corners = [p(x0, y0), p(x1, y0), p(x1, y1), p(x0, y1)]
        run_on = wide.u(0.75)
        rim_points = []
        for a, b in zip(corners, corners[1:] + corners[:1]):
            u = (b - a) / np.linalg.norm(b - a)
            a, b = a - u * run_on, b + u * run_on
            rim_points += [a + (b - a) * k / 3 for k in range(4)]
        sheet_rim = st.polyline(corners[:2], px=1.5, color=st.STONE, shot=wide)
        sheet_rim.set_points(np.array(rim_points))
        sheet_rim.set_stroke(opacity=0.6)
        flatland = m.VGroup(town_plan, prison, brother_last, jailer)

        # The camera's center stands 1 px (of 1080) above the plane at the ends of the rise and
        # of the last zoom, and so at every width between (a zoom moves center and width
        # together). Edge-on, ManimGX at times leaves out of a frame all that lies above the
        # screen's middle row, where the line lay: in the final render it lost its upper row for
        # one frame (f10229, a frame width near 900 u; a 1080p probe of the part showed it
        # again there). One pixel lower, it keeps its two rows, and nothing of it is left out.
        def above(width: float) -> np.ndarray:
            return SHEET_C + np.array([0.0, 0.0, width * 9 / 16 / 1080])

        rise = [dg.dissolve(m.VGroup(cell_tablet, *memo_tablets), run_time=2.0, hold=0.35),
                self.zoom(330.0, above(330.0), run_time=8.0, log=True),
                self.background_to(st.POINT_VOID, run_time=2.0),
                dg.dissolve(flatland, origin=SHEET_C, speed=22.0, hold=0.35, delay=t_all - t_tab, shot=wide)]
        if not self.is_flat_preview:
            rise.append(self.camera.focal_distance_tracker.animate(run_time=8.0).set_value(5000.0))
        self.line("s22.053",
                  m.AnimationGroup(dg.dissolve(cell, run_time=2.5, hold=0.35),
                                   m.FadeOut(v_three, v_one, v_none, run_time=1.0)),
                  m.AnimationGroup(*rise),
                  m.Create(sheet_rim, run_time=2.5),
                  self.tilt(phi=90 * DEG, theta=-90 * DEG, focal=5000.0, run_time=9.0),
                  cues=("this hard wall", "these very tablets", "the offspring of a diseased imagination",
                        "the baseless fabric of a dream"),
                  breathe=False)

        # the last beats: the line becomes a point; the point; the tailpiece; black
        self.beat(9.6, self.zoom(84480.0, above(84480.0), run_time=9.6, log=True), breathe=False)
        point = pl.Monarch(p(0.0, -8.0 / 1080))  # on the line's last pixels, 1 px under the middle
        point.restroke(cards.SCREEN)
        self.add_to_screen(point)
        self.beat(1.6, m.FadeIn(point, run_time=0.6), breathe=False)
        self.clear_shot(point, *clouds)
        end = cards.the_end()
        self.add_to_screen(end)
        self.beat(2.0, m.FadeIn(end, run_time=2.0), m.FadeOut(point, run_time=1.5), breathe=False)
        hold = max(2.0, t0 + 43.5 - float(self.time))
        self.beat(hold, end.dissolve_clouds(run_time=hold),
                  *(dg.dissolve(c, run_time=min(3.0, hold)) for c in clouds), breathe=False)
        self.beat(1.5, m.FadeOut(end, run_time=1.5), breathe=False)
        self.part_close()
