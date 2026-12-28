"""§ 9, Of the Universal Color Bill (script/s09.md): two parts, S09A and S09B.

film/lines/s09.json names the parts:

    "parts": [{"scene": "S09A", "first": "s09.000", "last": "s09.017"},
              {"scene": "S09B", "first": "s09.018", "last": "s09.041"}]

S09A: the card; the University of Wentbridge thinning while the intellectual Arts decay; a
lecture hall emptying round its Professor; the Infant School left by its pupils and the
Specimens' place bare under a calendar; the street beside the school packed with Isosceles;
the Market Place, where Soldiers and Artisans assert their equality and a Workman reads a
Pentagon at a glance in his colored strip; a rally at the University's west gate as the halls
shut; the class ladder flattened; paint demanded of all, the Priests and the Women not
excepted; the Bill before the Assembly of the States as two diagrams being painted; a Soldier
measured on a protractor; the Irregular Circle, spared in his childhood, alone with his Bill;
a street of Women, plainly, and the Bill's pair walking up it.

S09B: the p. 44 figure redrawn exactly (M, A, B, C, D; the eye at three radii; the tangents at
cos θ = 1/3; CD = √2 R), "your" view of a Woman and of a Priest in the Bill's colors, two lanes
and two strips, the Woman shading her ends until the two cannot be told apart; the street of
Women again; a Circle's house, its secrets and commands, the street outside it with the Bill's
pair; the Women of the household; the colorless home and the infant's training by gradient;
the Irregular at his diagrams; the chromatic taint in the nursery and the infant's inferences
breaking; the Irregular Circle alone.

Draft:  python tools/draft.py S09A
Mix:    python tools/check_mix.py S09A
"""

from __future__ import annotations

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
RED, GREEN = st.BILL["red"], st.BILL["green"]
SCREEN = cards.SCREEN
SCREEN_W, SCREEN_H = 14.222, 8.0
MARGIN = 0.6  # readouts sit 0.6 u from the screen's top left edges


# ── small helpers (scene code: docs/library.md § 19) ────────────────────────────────────────


def place(fig: m.Mobject, at: np.ndarray) -> m.Mobject:
    """Move a figure (or any mobject with a centroid) so that its centroid is at `at`."""
    c = fig.centroid() if hasattr(fig, "centroid") else fig.get_center()
    fig.shift(np.asarray(at, dtype=float) - c)
    return fig


def painted(kind: str, **kw) -> fg.Figure:
    """A figure of a kind painted in its class's colors (bible § 5)."""
    return chroma.painted(fg.make(kind, **kw))


def unit(v: np.ndarray) -> np.ndarray:
    n = float(np.hypot(v[0], v[1]))
    return np.array([v[0] / n, v[1] / n, 0.0]) if n > 1e-9 else np.zeros(3)


def ul(mob: m.Mobject, dx: float = 0.0, dy: float = 0.0) -> m.Mobject:
    """Put a screen-layer mobject's upper left corner 0.6 u from the top left edges."""
    target = np.array([-SCREEN_W / 2 + MARGIN + dx, SCREEN_H / 2 - MARGIN - dy, 0.0])
    mob.shift(target - mob.get_corner(m.UL))
    return mob


def fade_live(mob: m.Mobject, a0: float, a1: float, run_time: float = 0.6) -> m.Animation:
    """A live screen-layer member's opacity from a0 to a1 as a procedure (set each frame,
    never tweened), so the frame's breath, pans, and zooms carry it while it fades
    (docs/library.md § 5)."""

    def step(x: m.Mobject, a: float) -> None:
        x.set_opacity(a0 + (a1 - a0) * a)

    return m.UpdateFromAlphaFunc(mob, step, run_time=run_time)


def bottom_of(fig: fg.Figure) -> float:
    """How far a figure reaches below its centroid."""
    return float(fig.centroid()[1] - np.min(fig.vertices()[:, 1]))


def facing(f: fg.Figure, target: np.ndarray, *, jitter: float = 0.25, seed: int = 0
           ) -> fg.Figure:
    """A painted Isosceles like `f` (a Soldier or a Workman) in its place, turned toward
    `target` give or take `jitter` radians: a crowd facing what it presses toward."""
    kind = "soldier" if abs(float(getattr(f, "angle", 2.6)) - 2.6) < 0.5 else "workman"
    c = f.centroid()
    rng = np.random.default_rng(int(abs(c[0] * 1000 + c[1] * 37)) + seed)
    h = float(np.arctan2(target[1] - c[1], target[0] - c[0])) + rng.uniform(-jitter, jitter)
    return place(painted(kind, heading=h, lite=True), c)


def colored_speak(f: fg.Figure) -> m.Animation:
    """A painted figure speaks in its first color (s08's convention)."""
    cols = f.side_colors()
    return f.speak(color=cols[0]) if cols else f.speak()


# ── S09A ────────────────────────────────────────────────────────────────────────────────


class S09A(FlatScene):
    """The arts decaying, the Isosceles insolent, the classes leveled, the Bill brought in,
    its author, and the Women won over (script/s09.md, Part S09A, shots 1 to 17)."""

    section = "s09"
    start_width = 110.0
    start_center = (200.0, 210.0)

    def construct(self) -> None:
        self.part_open()  # card_color, the § 9 card (monochrome), s09.000 read
        self.arts_decaying()  # shot 1
        self.lecture_silent()  # shot 2
        self.school()  # shots 3 to 5
        self.market()  # shots 6 and 7
        self.rally()  # shot 8
        self.ladder()  # shots 9 to 11
        self.assembly()  # shot 12
        self.author()  # shots 13 and 14
        self.women()  # shots 15 to 17
        self.part_close()  # 0.6 s to the ground

    # ── shot 1: the Arts decaying (s09.001) ────────────────────────────────────────────
    def arts_decaying(self) -> None:
        uni = world.TOWN.building("university")
        kinds = ("square", "pentagon", "tradesman", "hexagon")
        count = [0]

        def student(at: tuple[float, float], heading: float, dist: float = 2.2):
            f = place(painted(kinds[count[0] % 4], heading=heading, lite=True), p(*at))
            count[0] += 1
            return f, p(*at) + dist * np.array([np.cos(heading), np.sin(heading), 0.0])

        # half of them leave: out through the west gate (two lanes), and away on the open
        # ground beyond it; the rest come in by the middle lane, or cross the court
        leave = [student((x, y), WEST) for y in (208.7, 211.3) for x in (222.6, 223.8, 225.0)]
        leave += [student(q, WEST) for q in ((219.0, 206.6), (216.0, 213.4), (213.0, 207.8),
                                             (210.0, 212.2), (207.0, 209.0), (204.0, 214.0))]
        stay = [student((x, 210.0), EAST) for x in (214.8, 216.8, 218.8, 220.8)]
        stay += [student((225.0, 212.6), NORTH), student((225.0, 214.8), NORTH),
                 student((225.0, 207.4), SOUTH), student((225.0, 205.2), SOUTH)]
        stay += [student(q, EAST) for q in ((245.5, 213.2), (247.5, 206.8), (249.5, 215.8),
                                            (251.5, 204.2))]
        students = [f for f, _ in leave + stay]
        # the ground, then 0.5 s to shot 1: the University fades in (bible § 9)
        self.beat(0.5, m.FadeIn(uni, run_time=0.5),
                  *(f.appear(run_time=0.5) for f in students))
        quote = cards.quotation("But meanwhile the intellectual Arts were fast decaying.",
                                lines=["But meanwhile the intellectual", "Arts were fast decaying."],
                                chars=40).move_to(p(184.0, 226.0))
        walks = m.AnimationGroup(*(f.walk_to(t) for f, t in leave + stay))
        self.bed("bed_color", gain=-2)  # sound.md S09A: the arts decaying
        self.line("s09.001",
                  m.AnimationGroup(m.FadeIn(quote), walks),
                  m.LaggedStart(*(f.vanish() for f, _ in leave), lag_ratio=0.08),
                  cues=("But meanwhile", "fast decaying"), pause=0)
        # the quotation fades out in the paragraph pause, before the cut
        self.beat(1.2, m.Succession(m.Wait(0.6), m.FadeOut(quote, run_time=0.6)))

    # ── shot 2: a lecture falls silent (s09.002) ────────────────────────────────────────
    def lecture_silent(self) -> None:
        self.clear_shot()
        self.shot(p(236.0, 210.0), st.ROOM)
        # built after the cut, so its walls take the ROOM widths (built before it and added
        # after, they kept shot 1's 110 u widths, 7.7 times too heavy: a cut restrokes only
        # what is already in the scene)
        uni = world.TOWN.building("university")
        hall = uni.hall("W")
        door = hall.door()  # on the hall's east side, toward the court
        professor = place(painted("hexagon", heading=EAST), p(230.2, 210.0))
        # three small diagrams on the floor before him (diagram scale, 1.2 u each)
        gx, gy = 232.35, 211.85
        tri = [p(gx - 0.5, gy - 0.29), p(gx + 0.5, gy - 0.29), p(gx, gy + 0.58)]
        geometry = m.VGroup(world.Lines([[*tri, tri[0]]], role="diagram"),
                            dg.angle_mark(tri[0], tri[1], tri[2], radius=0.24),
                            dg.readout("60°", p(gx - 0.95, gy - 0.25)))
        sx, sy = 232.35, 210.0
        thing = world.Lines([[p(sx, sy + 0.18), p(sx + 0.3, sy + 0.48), p(sx, sy + 0.78),
                              p(sx - 0.3, sy + 0.48), p(sx, sy + 0.18)]], role="diagram")
        eye_at = p(sx, sy - 0.55)
        rows = sight.cast(eye_at, NORTH, sight.gather([sight.Thing(thing)]), fov=1.2, n=60,
                          fog=sight.FOG_DENSE)
        statics = m.VGroup(thing, dg.seen_bar(p(sx - 0.55, sy - 0.12), p(sx + 0.55, sy - 0.12),
                                              rows, thickness=0.08),
                           dg.eye_glyph(eye_at, facing=NORTH, size=0.3))
        kx, ky = 232.35, 208.2
        pent = [p(kx + 0.3 * np.cos(NORTH + 2 * np.pi * i / 5),
                  ky + 0.3 * np.sin(NORTH + 2 * np.pi * i / 5)) for i in range(6)]
        arc = [p(kx + 0.52 * np.cos(a), ky + 0.52 * np.sin(a))
               for a in np.linspace(20 * DEG, 160 * DEG, 25)]
        tip_dir = unit(arc[-1] - arc[-2])
        side = np.array([-tip_dir[1], tip_dir[0], 0.0])
        tip = m.Polygon(arc[-1] + 0.1 * tip_dir, arc[-1] + 0.05 * side, arc[-1] - 0.05 * side)
        tip.set_fill(st.STONE, opacity=1.0).set_stroke(width=0)
        kinetics = m.VGroup(world.Lines([pent], role="diagram"),
                            dg.DashedPath([(np.array(arc), False)]), tip)
        kinds = ("square", "pentagon", "tradesman", "hexagon")
        students = []
        for i, x in enumerate((234.6, 235.9, 237.2)):
            for j, y in enumerate((208.05, 209.35, 210.65, 211.95)):
                students.append(place(painted(kinds[(i + j) % 4], heading=WEST, lite=True),
                                      p(x, y)))
        order = sorted(students, key=lambda f: float(np.linalg.norm((f.centroid() - door)[:2])))
        self.add(uni, professor, geometry, statics, kinetics, *students)
        # nearest first, 0.55 s apart, each out through the door to just past it (the door is
        # at the frame's right edge), where it vanishes: walking to the door itself, each
        # stopped there to vanish while the next came up behind it, almost touching. Every
        # path crosses the door within 0.25 u of its middle, so nobody grazes a jamb; the
        # last is gone with the line's last word.
        out = door + p(0.8, 0.0)
        leaving = m.AnimationGroup(*(
            m.Succession(*([m.Wait(0.55 * k)] if k else []), f.walk_to(out, speed=fg.HURRY),
                         f.vanish(run_time=0.4))
            for k, f in enumerate(order)))
        self.line("s09.002", leaving, m.FadeOut(geometry), m.FadeOut(statics),
                  m.FadeOut(kinetics), professor.eye_to(0.6),
                  cues=("no longer practiced", "Geometry", "Statics", "Kinetics",
                        "fell into disrepute and neglect"))

    # ── shots 3 to 5: the Infant School; the Specimens' place; the Isosceles (s09.003 to 004b)
    def school(self) -> None:
        self.clear_shot()
        town = world.TOWN.build((-545, 148, -505, 172), detail="plan")
        school = town.places["school"]
        door = school.door("men")  # the South side, (−520, 153.07)
        self.shot(p(-520.0, 158.0), st.ROOM)
        # six pupils at three feeling stations, in pairs facing each other
        pupils, ticks = [], []
        for k, xc in enumerate((-522.6, -520.0, -517.4)):
            y = 156.9 + (0.3 if k == 1 else 0.0)
            for side, h in ((-1.0, EAST), (1.0, WEST)):
                kind = "square" if (k + (side > 0)) % 2 == 0 else "pentagon"
                q = p(xc + 0.42 * side, y)
                pupils.append(place(painted(kind, R=0.30, heading=h), q))
                ticks.append(dg.segment(q + p(-0.15, -0.42), q + p(0.15, -0.42)))
        order = sorted(pupils, key=lambda f: float(np.linalg.norm((f.centroid() - door)[:2])))
        # the north wall: eight empty fetters and the dashed Specimens that are gone
        wall_y = 166.93
        xs = np.linspace(-523.85, -516.15, 8)
        angles = (0.5, 1, 1.5, 2, 3, 5, 7, 10)
        fetters, ghosts, ghosts2 = [], [], []
        for x, a in zip(xs, angles):
            spec = fg.make(f"specimen:{a}", heading=SOUTH)  # apex south, base on the wall
            top = float(np.max(spec.vertices()[:, 1]) - spec.centroid()[1])
            place(spec, p(x, wall_y - 0.12 - top))
            ghosts.append(dg.dashed_copy(spec, opacity=0.35))
            ghosts2.append(dg.dashed_copy(spec, opacity=0.35, shot=st.Shot(st.STREET)))
            fetters.append(dg.segment(p(x - 0.15, wall_y - 0.38), p(x + 0.15, wall_y - 0.38)))
        # the calendar in the screen layer's top left (bible § 14, § 5's calendar page)
        page1 = ul(dg.readout("one month", p(0, 0), shot=SCREEN))
        page2 = ul(dg.readout("two months", p(0, 0), shot=SCREEN))
        for pg in (page1, page2):
            pg.set_z_index(st.Z.HUD).set_opacity(0.0)
        # the street west of the school, x = −531: twelve Isosceles, and 28 more to come.
        # Forty do not fit the 4.8 u street as Crowd.random packs them (by enclosing circles:
        # it gave up and overlapped them, and the mill then turned them across each other),
        # so they stand in five files 1.0 u apart, rows 1.6 u apart, each file facing along
        # the street (north, south, north ...), jittered; the corner the Square steps into
        # is left free. Nobody crosses anybody, turning or not.
        square = place(painted("square", heading=NORTH), p(-531.2, 153.0))
        rng = np.random.default_rng(94)
        slots = []
        for i, x in enumerate((-533.0, -532.0, -531.0, -530.0, -529.0)):
            for y in (152.8, 154.4, 156.0, 157.6, 159.2, 160.8, 162.4, 164.0, 165.6, 167.2):
                if x < -530.5 and y < 156.5:  # the Square's way aside
                    continue
                slots.append((x, y, NORTH if i % 2 == 0 else SOUTH))
        slots.remove((-529.0, 167.2, NORTH))  # forty
        bully_slots = [(-530.0, 152.8, SOUTH), (-530.0, 154.4, SOUTH), (-530.0, 156.0, SOUTH)]
        others = [s for s in slots if s not in bully_slots]
        pick = rng.permutation(len(others))
        present_slots = bully_slots + [others[j] for j in pick[:9]]
        new_slots = [others[j] for j in pick[9:]]

        def iso_at(x: float, y: float, h: float) -> fg.Figure:
            kind = "soldier" if rng.random() < 0.6 else "workman"
            q = p(x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.12, 0.12))
            return place(painted(kind, heading=h + rng.uniform(-0.25, 0.25), lite=True), q)

        present = [iso_at(*s) for s in present_slots]
        newcomers = [iso_at(*s) for s in new_slots]
        bullies, millers = present[:3], present[3:]

        def jostle(f: fg.Figure, t0: float) -> m.Animation:
            """Restless in place: small turns there and back (no steps, so no crossing);
            begun after the zoom, which a motion begun during it would freeze."""
            a = float(rng.uniform(0.12, 0.2) * rng.choice((-1.0, 1.0)))
            return m.Succession(m.Wait(t0), f.turn_by(a), m.Wait(float(rng.uniform(0.5, 1.4))),
                                f.turn_by(-2.0 * a), m.Wait(float(rng.uniform(0.5, 1.4))),
                                f.turn_by(a))

        self.add(town, *ticks, *pupils, *fetters, *ghosts, square, *present)
        self.add_to_screen(page1, page2, live=True)

        # shot 3: the pupils leave their stations together; the stations stay
        self.line("s09.003",
                  m.LaggedStart(*(m.Succession(c.walk_to(door, speed=fg.HURRY),
                                               c.vanish(run_time=0.4)) for c in order),
                                lag_ratio=0.1),
                  cues=("The inferior Art of Feeling",))

        # shot 4: up to the north wall; the Specimens fade; the calendar's page turns
        self.line("s09.004a",
                  m.AnimationGroup(self.pan(p(-520.0, 164.0), run_time=3.0),
                                   fade_live(page1, 0.0, 1.0, 0.8)),
                  m.LaggedStart(*(m.FadeOut(g) for g in ghosts), lag_ratio=0.2),
                  m.AnimationGroup(fade_live(page1, 1.0, 0.0, 0.8),
                                   fade_live(page2, 0.0, 1.0, 0.8)),
                  cues=("Then the Isosceles classes",
                        "the Specimens were no longer used nor needed",
                        "refusing to pay the customary tribute"))

        # shot 5: no cut (one sentence); the frame draws back over the street beside the school
        bully_walks = [f.walk_to(f.centroid() + 0.4 * unit(square.centroid() - f.centroid()))
                       for f in bullies]
        self.line("s09.004b",
                  m.AnimationGroup(self.zoom(st.STREET, p(-525.0, 160.0), run_time=3.0),
                                   m.LaggedStart(*(f.appear() for f in newcomers),
                                                 lag_ratio=0.06),
                                   *(jostle(f, float(rng.uniform(3.1, 6.0))) for f in millers),
                                   fade_live(page2, 1.0, 0.0, 0.8)),
                  m.AnimationGroup(square.walk_to(p(-532.6, 155.0), speed=fg.STROLL),
                                   *bully_walks),
                  m.Succession(m.FadeIn(*ghosts2), m.Wait(2.0), m.FadeOut(*ghosts2)),
                  cues=("waxed daily more numerous", "more insolent",
                        "the twofold wholesome effect"))

    # ── shots 6 and 7: equality asserted; a Workman reads a Pentagon (s09.005, s09.006) ───
    def market(self) -> None:
        self.clear_shot()
        self.shot(p(-300.0, -37.8), st.STREET)
        workman = place(painted("workman", heading=NORTH), p(-300.6, -33.0))
        # The crowd stands 2 u behind the Workman, wholly below shot 7's ROOM frame (its
        # bottom at y −35.0 there), so none of it pokes out under the strip's backing, which
        # stops 45 px above the frame's bottom edge. The Dodecagon stands 0.5 u lower than
        # the script's −30.5 (it was 20 px from the frame's top) and 0.5 u west, inside the
        # Workman's field of view; the Pentagon starts inside it too (at −303.6 it stood
        # outside the 120° field, so the strip showed nothing of it until it moved).
        crowd0 = fg.Crowd.random(26, area=(-310, -45.9, -290, -35.9),
                                 mix={"soldier": 0.6, "workman": 0.4}, seed=95, avoid=(workman,))
        dodecagon = place(painted("polygon:12", heading=SOUTH), p(-297.0, -31.0))
        crowd = fg.Crowd([facing(f, dodecagon.centroid()) for f in crowd0.members])
        pentagon = place(painted("pentagon", heading=EAST), p(-302.9, -31.8))
        self.add(crowd, workman, dodecagon, pentagon)
        self.bed("bed_sedition", carry=True)  # sound.md S09A: crossfade 3 from bed_color
        members = crowd.members
        self.line("s09.005",
                  m.LaggedStart(*(colored_speak(f) for f in members[:8]), lag_ratio=0.2),
                  m.LaggedStart(*(colored_speak(f) for f in members), lag_ratio=0.05),
                  crowd.drift(np.array([0.0, 0.4, 0.0]), 2.0),
                  cues=("Year by year", "more vehemently to assert",
                        "the very highest class of Polygons"))

        # shot 7: no cut (one sentence); the frame closes on the crowd's front, the strip opens
        strip = self.sight(workman, world=[pentagon, dodecagon], fog=sight.FOG_STREET,
                           label="the Workman's view")
        quote = cards.quotation("by the simple process of Color Recognition", chars=40,
                                shot=st.Shot(st.ROOM)).move_to(p(-302.0, -28.9))
        # the zoom takes 4.0 s, not 2.5: nothing else moves until "Kinetical" (the Pentagon
        # stands still through "Statical"), and after a 2.5 s zoom the frame stood stock
        # still for 8.1 s (bible § 9: no frame still for more than about 8 s)
        self.line("s09.006",
                  m.AnimationGroup(self.zoom(st.ROOM, p(-301.0, -31.0), run_time=4.0),
                                   strip.show()),
                  m.Succession(pentagon.walk_to(p(-301.4, -31.8)),
                               pentagon.turn_by(2 * np.pi / 5)),
                  m.AnimationGroup(m.FadeIn(quote), workman.eye_to(1.2)),
                  cues=("now that they were raised", "Kinetical",
                        "the simple process of Color Recognition"), pause=0)
        self.beat(0.45, self.unsight(), m.FadeOut(quote, run_time=0.45))

    # ── shot 8: against the aristocratic Arts (s09.007a to s09.007c) ────────────────────
    def rally(self) -> None:
        self.clear_shot()
        # 92 u: the tightest frame that holds the rally (x ≥ 204.3), the East hall (to 292.8),
        # and the North hall (to y 242.8) with the breath's 1.5 % to spare. At the script's
        # 110 u the room labels (small caps 32, a fixed size on screen) filled the halls:
        # "Recognition" touched both walls of the West hall and "Mathematics" the North
        # hall's sides; at 92 u the halls are a fifth larger and both clear their walls.
        self.shot(p(248.55, 221.0), 92.0)
        uni = world.TOWN.building("university")
        rally0 = fg.Crowd.random(40, area=(205.0, 200.0, 215.0, 220.0),
                                 mix={"soldier": 0.6, "workman": 0.4}, seed=97)
        rally = fg.Crowd([chroma.painted(f) for f in rally0.members])
        # the room labels (small caps 32) inside the halls they name
        w_hall, n_hall, e_hall = uni.hall("W"), uni.hall("N"), uni.hall("E")
        label_w = st.text_lines(["Sight", "Recognition"], 32, smallcaps=True)
        label_w.move_to(w_hall.center + p(0.0, -0.75)).set_z_index(st.Z.OVER)
        label_n = n_hall.labeled().move_to(n_hall.center)  # its widest part: the label fits
        label_e = e_hall.labeled()
        self.add(uni, rally, label_w, label_n, label_e)
        self.line("s09.007a", rally.drift(np.array([2.0, 0.0, 0.0]), 3.0),
                  cues=("they began boldly to demand",))
        self.line("s09.007b",
                  m.LaggedStart(*(colored_speak(f) for f in rally.members), lag_ratio=0.02),
                  cues=("monopolizing",), speaker=None)
        self.line("s09.007c",
                  m.AnimationGroup(w_hall.shut(), label_w.animate(run_time=0.8).set_opacity(0.3)),
                  m.AnimationGroup(n_hall.shut(), label_n.animate(run_time=0.8).set_opacity(0.3)),
                  m.AnimationGroup(e_hall.shut(), label_e.animate(run_time=0.8).set_opacity(0.3)),
                  cues=("Sight Recognition", "Mathematics", "Feeling"))

    # ── shots 9 to 11: the ladder flattened; paint for all; no sides (s09.008a to 010b) ──
    def ladder(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.6), st.ROOM)
        steps, figs = [], []
        kinds = ("woman", "soldier", "workman", "tradesman", "square", "pentagon", "hexagon",
                 "polygon:12", "priest")
        for k, kind in enumerate(kinds):
            x, y = -5.8 + 1.45 * k, -2.0 + 0.65 * k
            steps.append(dg.segment(p(x - 0.65, y), p(x + 0.65, y)))
            if kind == "woman":
                f = fg.Woman(heading=SOUTH)
            elif kind == "priest":
                f = fg.make("priest", heading=SOUTH)
            else:
                f = painted(kind, heading=SOUTH)
            place(f, p(x, 0.0))
            place(f, p(x, y + bottom_of(f) + 0.06))
            figs.append(f)
        woman, priest = figs[0], figs[-1]
        painted7 = figs[1:8]
        soldier, workman, hexagon, dodecagon = figs[1], figs[2], figs[6], figs[7]
        self.add(*steps, *figs)
        self.line("s09.008a",
                  m.AnimationGroup(*(f.luster_to(1.15) for f in painted7)),
                  m.FadeOut(*steps[1:8]),
                  m.AnimationGroup(*(f.luster_to(1.0) for f in painted7)),
                  cues=("a second Nature", "aristocratic distinctions", "the Law should follow"))
        self.line("s09.008b",
                  m.AnimationGroup(*(f.walk_to(p(x, 0.6), turn=False, speed=0.7)
                                     for f, x in zip(painted7, np.linspace(-3.9, 3.9, 7)))),
                  cues=("absolutely equal",))

        # shot 10: the higher Orders waver; the leaders advance; all face the gray two
        def waver(f: fg.Figure) -> m.Animation:
            return m.Succession(f.turn_by(0.3), f.turn_by(-0.6), f.turn_by(0.3))

        self.line("s09.009",
                  m.AnimationGroup(waver(hexagon), waver(dodecagon)),
                  m.AnimationGroup(soldier.walk_to(soldier.centroid() + p(0, -0.8)),
                                   workman.walk_to(workman.centroid() + p(0, -0.8))),
                  m.AnimationGroup(*(f.face(priest if f.centroid()[0] > 0 else woman)
                                     for f in painted7)),
                  cues=("wavering and undecided", "the leaders of the Revolution advanced",
                        "the Priests and the Women not excepted"))

        # shot 11: no sides; front and hinder halves imagined
        zero_p = dg.counter(0, priest.centroid() + 0.85 * m.RIGHT, align="center")
        zero_w = dg.counter(0, woman.centroid() + 0.85 * m.LEFT, align="center")
        self.line("s09.010a", priest.speak(), m.AnimationGroup(m.FadeIn(zero_p), m.FadeIn(zero_w)),
                  cues=("it was objected", "had no sides"))
        halves_w = chroma.bill(woman, hypothetical=True)
        halves_p = chroma.bill(priest, hypothetical=True)
        self.line("s09.010b",
                  colored_speak(soldier),
                  m.AnimationGroup(m.Create(halves_w), m.Create(halves_p)),
                  m.AnimationGroup(woman.eye_to(1.4), priest.eye_to(1.4)),
                  m.AnimationGroup(woman.eye_to(1.0), priest.eye_to(1.0)),
                  cues=("they retorted", "the front half of every human being", "his eye and mouth",
                        "hinder half"))

    # ── shot 12: the Bill before the Assembly of the States (s09.011, s09.012) ──────────
    def assembly(self) -> None:
        self.clear_shot()
        # The Bill's text (official, 40) needs the frame of 40 u to lie inside the Council
        # Chamber's walls (at 55 u its first article crossed them), and a zoom of ×4 at most
        # reaches it from 160 u: the Hall of the States seen whole from side to side.
        self.shot(p(0.0, 0.0), st.TOWN)
        hall = world.building("hall", p(0, 0), R=60)
        chamber = world.building("chamber", p(0, 0), R=18)
        states = chroma.Populace.assembly(women=False, convicts=False)
        s40 = st.Shot(40.0)  # the shot the zoom reaches: the text is read there
        woman_d = dg.bill_diagram("woman", size=6.0, at=p(-7.0, 3.2), shot=s40)
        priest_d = dg.bill_diagram("priest", size=3.0, at=p(7.0, 3.2), shot=s40)
        letter_m = priest_d.letter
        priest_d.remove(letter_m)  # lettered with the Bill's text, after the zoom
        bill = cards.official(
            "The Universal Color Bill",
            ["In every Woman the half containing the eye and mouth should be colored red, "
             "and the other half green.",
             "The Priests were to be painted in the same way."], width=4.0, shot=s40)
        heading = bill.heading
        article_1, article_2 = bill.articles
        heading.move_to(p(0.0, 9.5))
        for art, x in ((article_1, -7.0), (article_2, 7.0)):
            art.shift(p(x - art.get_center()[0], -0.9 - art.get_top()[1]))
        self.add(hall, chamber, states, woman_d, priest_d)
        self.line("s09.011",
                  self.zoom(40.0, p(0, 0), run_time=4.0),
                  m.FadeIn(heading, article_1, letter_m),
                  woman_d.paint_front(run_time=1.0),
                  woman_d.paint_back(run_time=1.0),
                  cues=("a general and extraordinary Assembly", "a Bill proposing", "colored red",
                        "the other half green"))
        self.line("s09.012",
                  m.FadeIn(article_2),
                  priest_d.paint_front(run_time=1.2),
                  m.AnimationGroup(priest_d.paint_back(run_time=1.2), m.Create(priest_d.diameter)),
                  cues=("The Priests were to be painted", "the eye and mouth formed the middle point",
                        "hinder semicircle"), pause=0)
        self.beat(1.2, m.FadeOut(heading, article_1, article_2))

    # ── shots 13 and 14: not an Isosceles; an Irregular Circle, spared (s09.013, s09.014) ─
    def author(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.4), st.ROOM)
        soldier = place(fg.make("soldier", heading=EAST), p(-3.2, 0.5))
        soldier = place(chroma.painted(soldier), p(-3.2, 0.5))
        apex = soldier.front()
        protractor = dg.protractor(apex, radius=1.5)  # at 0.9 u its figures overlap
        readout = dg.readout(dg.degrees(2.6), apex + p(0.0, 1.95))
        woman_mini = dg.bill_diagram("woman", size=1.1, at=p(2.2, 1.2))
        priest_mini = dg.bill_diagram("priest", size=0.45, at=p(2.2, -0.4))
        priest_mini.remove(priest_mini.letter)
        drafts = m.VGroup(dg.dashed_copy(woman_mini), dg.dashed_copy(priest_mini))
        solid_w = dg.bill_diagram("woman", size=1.1, at=p(2.2, 1.2))
        solid_p = dg.bill_diagram("priest", size=0.45, at=p(2.2, -0.4))
        solid_p.remove(solid_p.letter)
        drafts_solid = m.VGroup(solid_w, solid_p)
        self.add(soldier, drafts)
        self.line("s09.013",
                  m.AnimationGroup(m.FadeIn(protractor), m.FadeIn(readout)),
                  soldier.face(p(2.2, 0.4)),
                  m.FadeOut(drafts),
                  cues=("not from any Isosceles", "angularity enough to appreciate",
                        "much less to devise"))

        # shot 14: the same bare plane; he appears in the Soldier's place, with his Bill
        author = place(fg.character("bill_author", heading=EAST), p(-0.4, 0.4))
        infant = place(fg.Irregular.wandering(24, R=0.25).hypothetical(), p(-0.4, 2.6))
        c, h = p(-0.4, 2.6), 0.45
        corners = [c + p(-h, -h), c + p(h, -h), c + p(h, h), c + p(-h, h)]
        frame_sides = [st.dashed(corners[i], corners[(i + 1) % 4]) for i in range(4)]
        frame_east = frame_sides[1]
        rest = (infant, frame_sides[0], frame_sides[2], frame_sides[3])
        self.line("s09.014",
                  m.AnimationGroup(m.FadeOut(soldier, protractor, readout), author.appear(),
                                   m.Create(drafts_solid)),
                  m.FadeIn(infant, *frame_sides),
                  m.Succession(m.FadeOut(frame_east), m.FadeOut(*rest)),
                  self.zoom(28.0, p(0.6, 0.4), run_time=5.0),
                  cues=("an Irregular Circle", "instead of being destroyed in his childhood",
                        "a foolish indulgence", "desolation on his country"), pause=0.6)

    # ── shots 15 to 17: the Women over to the Innovation (s09.015 to s09.017) ──────────
    def women(self) -> None:
        self.clear_shot()
        self.shot(p(-549.0, 30.0), st.STREET)
        town = world.TOWN.build((-570, 8, -528, 52), detail="plan")
        lengths = (1.0, 0.95, 1.05, 0.9, 1.0, 1.02, 0.97)
        # the west half: two lanes, one going north and one south (5 u each, at WALK)
        lane_a = [(-550.9, y, NORTH) for y in (21.6, 25.6, 29.6)]
        lane_b = [(-549.6, y, SOUTH) for y in (38.2, 36.0, 30.8, 27.6)]
        women = []
        for k, (x, y, h) in enumerate(lane_a + lane_b):
            women.append(place(fg.Woman(lengths[k], heading=h), p(x, y)))
        # the east half: painted men passing south
        men = [place(painted(kind, heading=SOUTH), p(-546.6, y)) for kind, y in (
            ("tradesman", 37.0), ("square", 35.2), ("soldier", 33.4), ("square", 31.6),
            ("hexagon", 29.8))]
        # the Bill's pair, below the frame, and a Soldier above it
        bill_woman = place(chroma.bill(fg.Woman(heading=NORTH)), p(-550.2, 20.2))
        bill_priest = place(chroma.bill(fg.make("priest", heading=NORTH)), p(-548.2, 20.2))
        soldier = place(painted("soldier", heading=SOUTH), p(-549.0, 39.4))
        self.add(town, *men, *women, bill_woman, bill_priest, soldier)
        # the rest of the paragraph's pause on the street: the Women sway (ruling 1)
        swayers = [*women, bill_woman]
        self.beat(0.6, *(w.swaying("tick", seed=k) for k, w in enumerate(swayers)))
        walks = [w.walk_to(w.centroid() + 5.0 * np.array([0.0, np.sin(w.heading), 0.0]))
                 for w in women]
        walks += [f.walk_to(f.centroid() + p(0.0, -5.0)) for f in men]
        self.line("s09.015",
                  m.AnimationGroup(*walks),
                  m.LaggedStart(*(w.turn_by(-0.35 if np.sin(w.heading) > 0 else 0.35)
                                  for w in women), lag_ratio=0.15),
                  cues=("On the one hand", "over to the side of the Chromatic Innovation"))

        # shot 16: the Bill's pair comes up the street; the Soldier steps aside for both
        self.line("s09.016",
                  m.AnimationGroup(bill_woman.walk_to(p(-550.2, 29.0), speed=fg.STROLL),
                                   bill_priest.walk_to(p(-548.2, 29.0), speed=fg.STROLL)),
                  soldier.walk_to(p(-546.9, 33.5)),
                  soldier.face(p(-549.2, 29.0)),
                  cues=("For by assigning", "the same two colors", "respect and deference"))

        # shot 17: the Women turn toward the pair; the frame widens on the whole street
        self.line("s09.017",
                  m.LaggedStart(*(w.face(bill_woman) for w in women), lag_ratio=0.1),
                  self.zoom(45.0, p(-549.0, 30.0), run_time=1.0),  # ends with the line
                  cues=("attract the Female Sex", "in a mass"))


# ── S09B ────────────────────────────────────────────────────────────────────────────────

# The p. 44 figure (script/s09.md, "The p. 44 figure, as built here"): diagram space at ROOM
# centered (−0.6, 0.6); the Priest of radius R at O, "your" eye E at three radii on the line of
# his dividing diameter AB; the tangents from E touch him at T1, T2 (cos θ = 1/3) and cross the
# bar's line through B at C and D, so that CD = √2 R.
R44 = 1.6
O44 = p(-3.0, 0.6)
A44, B44 = O44 + p(-R44, 0.0), O44 + p(R44, 0.0)
M44 = O44 + p(0.0, R44)
E44 = O44 + p(3 * R44, 0.0)
T1_44 = O44 + R44 * p(1 / 3, np.sqrt(8) / 3)
T2_44 = O44 + R44 * p(1 / 3, -np.sqrt(8) / 3)
C44 = B44 + p(0.0, R44 / np.sqrt(2))
D44 = B44 + p(0.0, -R44 / np.sqrt(2))
WOMAN44 = 3.08  # the Woman at the same scale k = 3.077


class Inference(world.Sketch):
    """A small chain of reasoning (script/s09.md LR5, scene code by docs/library.md § 19):
    `nodes` small `STONE` circles (radius 0.06 u) in a row, `spacing` apart, joined by dashed
    links. `break_links()` cracks each link at its middle and lets the halves drift 0.1 u apart
    and fade (a diagram coming apart: no flash, no sound). `parts` are the pieces, each its own
    top-level mobject when faded in (`m.FadeIn(*chain.parts)`), so that a half can go alone."""

    def __init__(self, at: np.ndarray, *, nodes: int = 3, spacing: float = 0.5) -> None:
        super().__init__()
        c = np.asarray(at, dtype=float)
        r = 0.06
        xs = (np.arange(nodes) - (nodes - 1) / 2) * spacing
        centers = [c + p(x, 0.0) for x in xs]
        ring = [[q + p(r * np.cos(a), r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 25)]
                for q in centers]
        self.nodes = world.Lines(ring, role="diagram")
        self.nodes.joint_type = m.LineJointType.ROUND
        self.halves: list[tuple[m.Mobject, np.ndarray]] = []
        for a, b in zip(centers[:-1], centers[1:]):
            a1, b1 = a + p(r + 0.02, 0.0), b - p(r + 0.02, 0.0)
            mid = (a1 + b1) / 2
            left = world.Lines([[a1, mid - p(0.015, 0.0)]], role="diagram", dash=(6.0, 6.0))
            right = world.Lines([[mid + p(0.015, 0.0), b1]], role="diagram", dash=(6.0, 6.0))
            self.halves += [(left, p(-0.05, -0.04)), (right, p(0.05, -0.04))]
        self.parts = [self.nodes, *(h for h, _ in self.halves)]
        self.add(*self.parts)
        self.set_z_index(st.Z.OVER)

    def break_links(self, *, run_time: float = 1.2) -> m.Animation:
        """Each link cracks at its middle; its halves drift 0.1 u apart and fade; the nodes
        dim."""
        return m.AnimationGroup(
            *(m.FadeOut(h, shift=d, run_time=run_time) for h, d in self.halves),
            self.nodes.animate(run_time=run_time).set_stroke(opacity=0.35))


def glide(f: fg.Figure, v: np.ndarray, *, run_time: float = 0.8) -> m.Animation:
    """A figure steps aside by `v` without turning, from wherever it is when the step begins
    (a keyed shift; the library's `make_way` reads positions and shifts when it is written,
    and a `walk_to` plans its run time then, from where the figure stood)."""
    return m.Transform(f, keys=(None, lambda x, d=np.asarray(v, dtype=float): x.shift(d)),
                       run_time=run_time)


class S09B(FlatScene):
    """The demonstration of p. 44, the Women's anticipation, the Circles' homes, the
    Irregular's design, and the infant's collapsing inferences (script/s09.md, Part S09B,
    shots 1 to 15)."""

    section = "s09"
    start_width = st.ROOM
    start_center = (-0.6, 0.6)

    def construct(self) -> None:
        self.bed("bed_sedition", carry=True)  # continues S09A's bed from 0 s
        self.part_open()  # 0.6 s from the bare ground into the demonstration's plane
        self.demonstration()  # shots 1 to 7
        self.anticipation()  # shot 8
        self.household()  # shots 9 to 11
        self.colorless_home()  # shot 12
        self.design()  # shot 13
        self.nursery()  # shot 14
        self.alone()  # shot 15
        self.part_close()  # the section's last part: 1.0 s to black

    # ── shots 1 to 7: the p. 44 figure, "your" view, two lanes (s09.018 to s09.027) ────
    def demonstration(self) -> None:
        eye_mark = dg.eye_glyph(E44, facing=WEST)
        self.beat(1.2, m.FadeIn(eye_mark))  # 1.8 s of picture precede s09.018 (ruling C.4)

        # shot 1: the reader's privileged view, a Woman and a Priest in the Bill's colors
        bill_woman = place(chroma.bill(fg.Woman(length=WOMAN44, heading=NORTH)), p(-4.4, 0.6))
        bill_priest = place(chroma.bill(fg.make("priest", R=R44, heading=NORTH)), p(-2.0, 0.6))
        self.line("s09.018",
                  m.AnimationGroup(bill_woman.appear(), bill_priest.appear()),
                  bill_priest.vanish(),
                  cues=("the identical appearance of Priests and Women", "a word or two"))

        # shot 2: a woman duly decorated, on the bar's line
        woman = place(fg.Woman(length=WOMAN44, heading=NORTH), B44)
        self.bed("bed_color")  # sound.md S09B: the demonstration needs a transparent bed
        self.line("s09.019",
                  m.AnimationGroup(m.FadeOut(bill_woman), woman.appear()),
                  chroma.paint_bill(woman, half="front"),
                  chroma.paint_bill(woman, half="back"),
                  cues=("Imagine a woman", "the front half", "the hinder half green"))

        # shot 3: look at her from one side; the strip opens below
        strip = self.sight(sight.Eye(E44, WEST), world=[woman], fog=sight.FOG_DENSE,
                           label="your view")
        top, foot = woman.front(), woman.back()
        line_top, line_foot = dg.sight_line(E44, top), dg.sight_line(E44, foot)
        self.line("s09.020",
                  m.AnimationGroup(strip.show(), m.Create(line_top), m.Create(line_foot)),
                  cues=("Look at her",))
        quote = cards.quotation("Obviously you will see a straight line, half red, half green.",
                                chars=40).move_to(p(-0.6, 3.6))
        self.line("s09.021", m.FadeIn(quote), cues=("Obviously",), pause=0)
        self.beat(1.2, m.FadeOut(quote))

        # shot 4: the Priest at O, his mouth at M; his halves painted; the diameter AB
        priest = place(fg.make("priest", R=R44, heading=NORTH), O44)
        letter_m = dg.letter("M", M44 + p(0.16, 0.30))
        letter_a = dg.letter("A", A44 + p(-0.30, 0.0))
        letter_b = dg.letter("B", B44 + p(0.27, 0.24))
        letter_c = dg.letter("C", C44 + p(0.0, 0.30))
        letter_d = dg.letter("D", D44 + p(0.0, -0.30))
        diameter = st.dashed(A44, B44)
        diameter.set_z_index(st.Z.OVER)
        # the strip now sees him, and her until her vanish() takes her out of the scene, so her
        # line fades into his as the plan cross-fades them, with no empty frame and no pop
        strip.see([woman, priest])
        self.line("s09.022",
                  m.AnimationGroup(woman.vanish(), m.FadeOut(line_top, line_foot),
                                   priest.appear()),
                  m.FadeIn(letter_m),
                  m.AnimationGroup(chroma.paint_bill(priest, half="front"),
                                   m.FadeIn(letter_a, letter_b)),
                  chroma.paint_bill(priest, half="back"),
                  m.Create(diameter),
                  cues=("Now imagine a Priest", "whose mouth is at M", "front semicircle (AMB)",
                        "hinder semicircle is green", "the diameter AB"))

        # shot 5: the eye in line with AB; the seen line CBD, red over green
        line_eb = dg.sight_line(E44, B44)
        line_t1, line_t2 = dg.sight_line(E44, T1_44), dg.sight_line(E44, T2_44)
        seen = chroma.bill(fg.make("priest", R=R44, heading=NORTH)).move_to(O44)
        rows = sight.cast(E44, WEST, sight.gather([seen]), fov=2 * np.arcsin(1 / 3), n=120,
                          fog=sight.FOG_DENSE)
        half = len(rows) // 2
        bar_lower = dg.seen_bar(D44, B44, rows[:half], thickness=0.16)  # row 0: your left
        bar_upper = dg.seen_bar(B44, C44, rows[half:], thickness=0.16)
        self.line("s09.023a", m.Create(line_eb), cues=("your eye in the same straight line",))
        self.line("s09.023b",
                  m.AnimationGroup(m.Create(line_t1), m.Create(line_t2), m.FadeIn(bar_lower),
                                   m.FadeIn(bar_upper), m.FadeIn(letter_c, letter_d)),
                  m.Indicate(bar_upper, scale_factor=1.0, color=RED),
                  m.Indicate(bar_lower, scale_factor=1.0, color=GREEN),
                  cues=("a straight line (CBD)", "one half (CB) will be red",
                        "the other (BD) green"))

        # shot 6: two lanes and two strips; the Priest shrinks into the lower lane
        divider = world.Lines([[p(-7.6, 2.3), p(6.4, 2.3)]], role="diagram", dash=(6.0, 6.0))
        eye_up, eye_low = p(0.2, 3.75), p(0.2, 0.95)
        glyphs = m.VGroup(dg.eye_glyph(eye_up, facing=WEST, size=0.3),
                          dg.eye_glyph(eye_low, facing=WEST, size=0.3))
        lady = place(chroma.bill(fg.Woman(length=WOMAN44 / 2, heading=NORTH)), p(-1.4, 3.75))
        figure_marks = [letter_m, letter_a, letter_b, letter_c, letter_d, line_eb, line_t1,
                        line_t2, diameter, bar_lower, bar_upper, eye_mark]
        upper = self.sight(sight.Eye(eye_up, WEST), world=[lady], fog=sight.FOG_DENSE,
                           label="your view of the Woman", row=1, cone=False)
        lower = self.sight(sight.Eye(eye_low, WEST), world=[priest], fog=sight.FOG_DENSE,
                           label="your view of the Priest", cone=False)
        # the Priest's center from O to (−2.2, 0.95) as he halves: grow 0.5 about 2c' − c
        about = 2 * p(-2.2, 0.95) - O44
        self.line("s09.024",
                  m.AnimationGroup(strip.hide(), self.pan(p(-0.6, 1.2), run_time=1.5),
                                   priest.grow(0.5, about=about, run_time=1.5), lady.appear(),
                                   m.FadeOut(*figure_marks), m.FadeIn(divider, glyphs)),
                  m.AnimationGroup(upper.show(), lower.show()),
                  cues=("The whole line (CD)", "a full-sized Woman"))
        self.line("s09.025",
                  m.AnimationGroup(lady.luster_to(1.15), priest.luster_to(1.15)),
                  m.AnimationGroup(lady.luster_to(1.0), priest.luster_to(1.0)),
                  cues=("the identity of the colors", "neglectful of other details"))

        # shot 7: the Woman shades her ends; the two strips can no longer be told apart
        self.line("s09.026", lady.shade_ends(0.7, run_time=2.0),
                  cues=("Women would speedily learn to shade off their extremities",))
        self.line("s09.027",
                  m.AnimationGroup(upper.hide_label(), lower.hide_label()),
                  self.blind(True),
                  cues=("my dear Reader", "confounding a Priest with a young Woman"), pause=0)
        # the paragraph pause: the strips go and the plan returns, then the cut (the rest of
        # the pause opens the next shot)
        self.beat(0.6, self.unsight(), self.blind(False, run_time=0.6))

    # ── shot 8: the Women's anticipation (s09.028, s09.029) ────────────────────────────
    def anticipation(self) -> None:
        self.clear_shot()
        self.shot(p(-549.0, 30.0), st.STREET)
        town = world.TOWN.build((-570, 8, -528, 56), detail="plan")
        lengths = (1.0, 0.95, 1.05, 0.9, 1.0, 1.02, 0.97, 0.93)
        lane_a = [(-550.9, y, NORTH) for y in (23.0, 27.0, 31.0, 35.0)]
        lane_b = [(-549.6, y, SOUTH) for y in (40.0, 36.4, 32.8, 29.2)]
        women = [place(fg.Woman(lengths[k], heading=h), p(x, y))
                 for k, (x, y, h) in enumerate(lane_a + lane_b)]
        men = [place(painted(kind, heading=NORTH), p(-546.6, y)) for kind, y in (
            ("tradesman", 21.6), ("square", 24.0), ("soldier", 26.4), ("pentagon", 29.6),
            ("hexagon", 32.4))]
        self.add(town, *men, *women)
        self.beat(0.6, *(w.swaying("tick", seed=k) for k, w in enumerate(women)))
        walks = [w.walk_to(w.centroid() + 5.0 * np.array([0.0, np.sin(w.heading), 0.0]))
                 for w in women]
        walks += [f.walk_to(f.centroid() + p(0.0, 5.0)) for f in men]
        self.line("s09.028",
                  m.AnimationGroup(self.pan(p(-549.0, 33.0), run_time=5.0), *walks),
                  cues=("How attractive this prospect",), pause=0)
        dreamers = [women[1], women[2], women[6]]  # three standing well inside the frame
        self.beat(0.45, *(w.still() for w in dreamers))  # at rest for the imagined halves
        imagined = [chroma.bill(w, hypothetical=True) for w in dreamers]
        self.line("s09.029",
                  m.LaggedStart(*(m.Create(x) for x in imagined), lag_ratio=0.3),
                  m.FadeOut(*imagined),
                  cues=("anticipated", "the confusion that would ensue"))

    # ── shots 9 to 11: a Circle's house; out of doors; the household (s09.030 to 033) ──
    def household(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.7), 24.0)
        house = world.NobleHouse(p(0, 0))
        circle = place(fg.make("priest", heading=EAST), house.room("study"))
        # 0.4 u east of the script's (−1.5, 3.0): there his front vertex came within 0.08 u
        # of the Circle's eye, and the two read as touching (nobody touches a Priest, bible
        # § 2.5); here 0.48 u of floor lies between them
        visitor = place(painted("pentagon", heading=WEST), p(-1.1, 3.0))
        wife = place(chroma.bill(fg.Woman(heading=WEST)), house.room("women_passage"))
        servant = place(fg.make("servant", heading=NORTH), house.room("kitchen"))
        # out of doors: the street past the west wall (x −13.5 to −8.5); the Bill's pair from
        # the south; twelve painted passers-by coming south
        bill_woman = place(chroma.bill(fg.Woman(heading=NORTH)), p(-11.6, -8.0))
        bill_priest = place(chroma.bill(fg.make("priest", heading=NORTH)), p(-10.4, -8.0))
        # twelve painted passers-by coming south in three files: by the west edge, down the
        # middle (between the pair's two lanes, the ones who must make way), and by the east.
        # The middle and east files start north of the house's frame (its top at y 7.45),
        # which they enter only when the frame pans to the street; starting at y 5 to 10
        # they stood still in its top left corner through all of s09.030. They walk 7.8 u at
        # 1.1 u/s (7.4 s, done before "endless mistakes"), and end low enough to stand whole
        # in the frames of s09.032b and s09.033; the west file, out of that frame, 6 u at WALK.
        rng = np.random.default_rng(31)
        kinds = ("square", "tradesman", "pentagon", "soldier", "hexagon", "workman")
        files = {"west": (-13.6, 0.15, (5.0, 6.6, 8.2, 9.8), 6.0, fg.WALK),
                 "middle": (-11.0, 0.15, (8.8, 10.4, 12.0, 13.6), 7.8, 1.1),
                 "east": (-7.4, 0.05, (8.8, 10.4, 12.0, 13.6), 7.8, 1.1)}
        lanes: dict[str, list[fg.Figure]] = {}
        walk_of: dict[int, tuple[float, float]] = {}
        k = 0
        for name, (x, jx, ys, dist, pace) in files.items():
            lanes[name] = []
            for y in ys:
                q = p(x + rng.uniform(-jx, jx), y + rng.uniform(-0.15, 0.15))
                f = place(painted(kinds[k % 6], heading=SOUTH, lite=True), q)
                lanes[name].append(f)
                walk_of[id(f)] = (dist, pace)
                k += 1
        passers = [*lanes["west"], *lanes["middle"], *lanes["east"]]
        self.add(house, circle, visitor, wife, servant, bill_woman, bill_priest, *passers)

        talk = m.AnimationGroup(
            bill_woman.swaying("tick"),  # in public (ruling 1), before her first walk
            m.Succession(circle.speak(), visitor.speak(), circle.speak()),
            m.Succession(m.Wait(1.0), dg.rings(p(-1.85, 3.0), count=2, r1=7.8, run_time=2.8,
                                               opacity=0.16)))  # from between the two men
        self.line("s09.030",
                  talk,
                  wife.eye_to(1.2),
                  m.Succession(wife.walk_to(p(3.6, -0.6), turn=False), colored_speak(wife)),
                  servant.walk_to(house.door("kitchen"), speed=fg.HURRY),
                  cues=("political and ecclesiastical secrets", "intended not for them",
                        "issue commands", "a priestly Circle"))

        # shot 10: no cut (one sentence); out of the house to the street past its west wall.
        # The passers meet the pair and hesitate; then those in the middle file make wide way
        # for the Woman (well clear of both lanes) and hardly any more for the Priest.
        mistakes = m.LaggedStart(*(m.Succession(f.turn_by(0.4), f.turn_by(-0.8), f.turn_by(0.4))
                                   for f in passers), lag_ratio=0.02)
        gain = m.AnimationGroup(*(glide(f, p(1.8, 0.0)) for f in lanes["middle"]))
        lost = m.AnimationGroup(*(glide(f, p(0.2, 0.0)) for f in lanes["middle"]))
        self.line("s09.031",
                  m.AnimationGroup(self.pan(p(-9.0, 0.7), run_time=3.0),
                                   bill_woman.walk_to(p(-11.6, 0.0), speed=fg.STROLL),
                                   bill_priest.walk_to(p(-10.4, 0.0), speed=fg.STROLL),
                                   *(f.walk_to(f.centroid() + p(0.0, -walk_of[id(f)][0]),
                                               speed=walk_of[id(f)][1]) for f in passers)),
                  mistakes, gain, lost,
                  cues=("the striking combination of red and green", "endless mistakes",
                        "the Women would gain", "whatever the Circles lost"))
        ahead = m.AnimationGroup(*(glide(f, p(-0.4, 0.0), run_time=1.0) for f in lanes["west"]))
        self.line("s09.032a",
                  m.AnimationGroup(bill_woman.walk_to(p(-11.6, 4.6), speed=fg.STROLL), ahead,
                                   self.pan(p(-10.0, 3.0), run_time=6.0)),
                  cues=("As for the scandal",))

        # shot 11: no cut (one sentence); between the lines, out of frame, the Wife back to her
        # gray self in the passage and the Daughter in her strip room, both facing the Circle
        self.remove(wife)
        wife = place(fg.Woman(heading=WEST), house.room("women_passage"))
        # in the middle of her room (the script's (5.0, −1.8), from LR7's first anchors, put
        # her back end against its inner partition), along it, facing its mouth
        daughter = place(fg.Woman(0.92, heading=72 * DEG), house.room("daughter_room"))
        self.add(wife, daughter)
        # the pan ends at (−0.6, 0.4), not (1.0, 0.4): there the frame's west edge (x −11)
        # cut the Bill's Priest (x −10.4) in half through s09.032b and s09.033; here the
        # street's pair and passers stand whole in the west quarter, the house to the east
        self.line("s09.032b", self.pan(p(-0.6, 0.4), run_time=6.0),
                  cues=("and as to the consequent subversion",))
        imagined = [chroma.bill(wife, hypothetical=True), chroma.bill(daughter, hypothetical=True)]
        self.line("s09.033",
                  m.AnimationGroup(m.Create(imagined[0]), m.Create(imagined[1]),
                                   wife.eye_to(1.2), daughter.eye_to(1.2)),
                  cues=("the Women were all in favor",), pause=0)
        self.beat(1.2, m.FadeOut(*imagined))

    def _home(self) -> tuple:
        """The Circle's house and its household in the nursery (shots 12 and 14): the Circle
        heading 0.5 rad, so that once painted his dividing diameter lies along the infant's
        line of sight (the p. 44 case); the Wife facing him; the infant facing North."""
        house = world.NobleHouse(p(0, 0))
        circle = place(fg.make("priest", heading=0.5), p(-3.6, -2.4))
        wife = place(fg.Woman(heading=float(np.arctan2(0.2, -2.0))), p(-1.6, -2.6))
        infant = place(fg.make("priest", R=0.22, heading=NORTH), p(-2.6, -4.2))
        return house, circle, wife, infant

    # ── shot 12: the colorless home and the infant's training (s09.034 to s09.037) ─────
    def colorless_home(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.7), 24.0)
        house, circle, wife, infant = self._home()
        kinds = ("square", "tradesman", "pentagon", "soldier", "hexagon", "workman")
        # The colors pass by outside, in two lanes 1.4 u apart: northward at x −9.4, southward
        # at x −10.8, whole in this frame with its breath (before, at x −9.2 to −12.0, two
        # were cut by its west edge and a Pentagon and a Hexagon passed within 0.1 u of each
        # other). The southward lane lies west of the nursery's ROOM frame; the northward
        # walkers go on north with the zoom of s09.035 and leave it (they stood cut at its
        # west edge through s09.035 and s09.036).
        street = []  # (figure, its walk's end)
        north = []  # the northward walkers, who walk on in s09.035
        spots = [(-9.4, -5.0, NORTH), (-10.8, 6.4, SOUTH), (-9.4, -1.6, NORTH),
                 (-10.8, 2.6, SOUTH), (-9.4, 2.1, NORTH), (-10.8, -1.2, SOUTH)]
        for k, (x, y, h) in enumerate(spots):
            f = place(painted(kinds[k % 6], heading=h, lite=True), p(x, y))
            street.append((f, p(x, y + 3.5 * np.sin(h))))
            if h == NORTH:
                north.append(f)
        # farther off, seen when the frame draws back: more of the town going about in color
        # (the two south of the house no longer walk to one point)
        far = []
        for k, (x, y, h) in enumerate([(14.5, -9.0, NORTH), (15.5, 2.0, SOUTH), (14.0, 9.5, SOUTH),
                                       (-2.0, -9.6, EAST), (6.0, -10.6, WEST), (-17.0, -6.0, EAST),
                                       (-19.0, 5.0, EAST), (17.0, -3.0, WEST), (-12.4, 11.0, SOUTH),
                                       (6.5, 10.6, WEST)]):
            f = place(painted(kinds[(k + 2) % 6], heading=h, lite=True), p(x, y))
            far.append((f, p(x, y) + 3.0 * np.array([np.cos(h), np.sin(h), 0.0])))
        self.add(house, circle, wife, infant, *(f for f, _ in street), *(f for f, _ in far))
        self.bed("bed_circles")  # sound.md S09B: the second object, the colorless homes
        self.line("s09.034",
                  m.AnimationGroup(*(f.walk_to(q) for f, q in street)),
                  cues=("the gradual demoralization",))
        # the strip with its curve needs the bottom 392 px (ruling 28): the nursery is framed
        # higher than the script's (−2.6, −2.7) so the infant stands above the backing
        nursery = p(-2.6, -3.7)
        self.line("s09.035",
                  m.AnimationGroup(self.zoom(st.ROOM, nursery, run_time=4.0),
                                   *(f.walk_to(f.centroid() + p(0.0, 4.0)) for f in north)),
                  circle.eye_to(1.2),
                  cues=("In the general intellectual decay", "pristine clearness"))
        strip = self.sight(infant, world=[circle, wife, house], fog=sight.FOG_STANDARD,
                           label="the infant's view", curve=True)
        self.line("s09.036",
                  strip.show(),
                  m.Succession(infant.turn_by(0.5), infant.turn_by(-1.0), infant.turn_by(0.5)),
                  infant.eye_to(1.2),
                  cues=("the total absence of Color", "the Sacred Art of Sight Recognition",
                        "admirable training"))
        self.line("s09.037",
                  self.unsight(),
                  m.AnimationGroup(self.zoom(44.0, p(-3.0, 0.5), run_time=4.0),
                                   *(f.walk_to(q) for f, q in far)),
                  cues=("Hence", "held their own"))

    # ── shot 13: the Irregular's design (s09.038a, s09.038b) ───────────────────────────
    def _room(self) -> fg.Figure:
        """The Irregular Circle in his bare room (S09A shot 14's), facing his diagrams."""
        author = place(fg.character("bill_author", heading=EAST), p(-3.4, 0.4))
        return author

    def design(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.4), st.ROOM)
        author = self._room()
        priest_d = dg.bill_diagram("priest", size=0.6, at=p(0.0, 1.6))
        mini_house = world.House(p(2.8, 0.2), R=1.2, men_door=0.48, women_door=0.14)
        mini_family = [place(fg.make("priest", R=0.18, heading=EAST, scale=0.36), p(2.35, 0.45)),
                       place(fg.Woman(0.35, heading=WEST, scale=0.35), p(3.2, 0.3)),
                       place(fg.make("priest", R=0.08, heading=NORTH, scale=0.25), p(2.8, -0.25))]
        self.add(priest_d, mini_house, *mini_family)
        self.line("s09.038a",
                  author.appear(),
                  m.AnimationGroup(priest_d.paint_front(), priest_d.paint_back()),
                  cues=("the artful Irregular", "the pollution of Color"))
        self.line("s09.038b",
                  author.face(p(2.8, 0.2)),
                  m.LaggedStart(*(chroma.paint_bill(f) for f in mini_family), lag_ratio=0.3),
                  cues=("their domestic opportunities", "pure and colorless homes"))
        self.design_set = (priest_d, mini_house, mini_family)

    # ── shot 14: the chromatic taint in the nursery (s09.039, s09.040) ─────────────────
    def nursery(self) -> None:
        self.clear_shot()
        nursery = p(-2.6, -3.7)  # framed for the curve strip, as in shot 12
        self.shot(nursery, st.ROOM)
        house, circle, wife, infant = self._home()
        circle.set_eye(1.2)
        infant.set_eye(1.2)
        self.add(house, circle, wife, infant)
        self.line("s09.039",
                  m.LaggedStart(chroma.paint_bill(circle), chroma.paint_bill(wife),
                                chroma.paint_bill(infant), lag_ratio=0.3),
                  m.AnimationGroup(circle.eye_to(0.85), infant.eye_to(0.85)),
                  cues=("the chromatic taint", "demoralize each other"))
        strip = self.sight(infant, world=[circle, wife, house], fog=sight.FOG_STANDARD,
                           label="the infant's view", curve=True)
        chain = Inference(p(-2.6, -3.3), nodes=3)
        self.line("s09.040",
                  m.AnimationGroup(strip.show(),
                                   m.Succession(infant.turn_by(0.5), infant.turn_by(-1.0),
                                                infant.turn_by(0.5))),
                  m.FadeIn(*chain.parts),
                  wife.shade_ends(0.7),
                  m.AnimationGroup(chain.break_links(), infant.eye_to(0.55)),
                  cues=("discerning between the Father and the Mother",
                        "the exercise of its understanding", "maternal impostures",
                        "shaking the child’s faith"), pause=0)
        self.beat(0.45, self.unsight())

    # ── shot 15: the luster wanes; he works alone (s09.041) ────────────────────────────
    def alone(self) -> None:
        priest_d, mini_house, mini_family = self.design_set
        self.clear_shot()
        self.shot(p(0.0, 0.4), st.ROOM)
        author = self._room()
        # his earlier diagrams, as he left them, lower down; before him now a third
        priest_d.remove(priest_d.letter)  # the zoom out would set it under the type floor
        priest_d.shift(p(0.0, -2.6))
        for x in (mini_house, *mini_family):
            x.shift(p(0.0, -1.6))
        five = [place(fg.make("priest", R=0.35, heading=SOUTH), p(x, 2.3))
                for x in np.linspace(-1.6, 2.4, 5)]
        self.add(author, priest_d, mini_house, *mini_family, *five)
        self.line("s09.041",
                  m.LaggedStart(*(c.look_to(eye=0.5, luster=0.8, run_time=0.8) for c in five),
                                lag_ratio=0.4),
                  self.zoom(28.0, p(-1.0, 0.6), run_time=6.0),
                  cues=("the intellectual luster of the Priestly Order would wane",
                        "the road would then lie open"), pause=0)
        # the section's 3.0 s closing pause, breathing (the script): a line with a camera move
        # leaves its own pause unbreathed, and the part ended on 6.6 s of a frozen frame
        self.beat(3.0)
