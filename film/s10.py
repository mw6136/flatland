"""§ 10, Of the Suppression of the Chromatic Sedition (script/s10.md).

film/lines/s10.json names the parts:

    "parts": [{"scene": "S10A", "first": "s10.000", "last": "s10.022"},
              {"scene": "S10B", "first": "s10.023", "last": "s10.058"}]

S10A, the last colored years: the card; the western quarter in color, three years counted,
and the crowds flowing to the Market Place; a rank of painted Polygons broken by a wedge of
Isosceles while Squares and Pentagons stand neutral; a Circle's Wife pleading, the frame
drawing back over four noble houses as a tally reaches 23; five Priests at bay, and far off
one small spot; the impostor in the plundered shop, a 4° sliver painted in a Dodecagon's
twelve colors; the maiden's view in the Market Place, the withdrawal, an open door; an empty
frame; the news crossing the map; the Women turning away; the Assembly filling, Pantocyclus
hissed by 120,000, the applause, Chromatistes walking in among the Circles.

S10B, the speech and the massacre: the day-long speech as an hour counter while Pantocyclus
walks the perimeter round the Bill's diagrams and block after block turns away; the speech's
argument drawn (the Workman's hope, the generations falling, the bars of the classes);
Chromatistes encompassed; "Come death"; his colors going out and the transfixion; the
invisible charge in a Soldier's view; the sealed doors; fragments, a half-hour counter,
140,000; the purge across the map; the Court Martial; the balance restored; the drain; the
forbidden word; one cobalt edge in the University; color non-existent; a deathbed
whisper; the manufactory alone.

Draft:  python tools/draft.py S10A
Mix:    python tools/check_mix.py S10A
"""

from __future__ import annotations

import numpy as np
import manimgx as m

from flatland import cards, chroma
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_STREET
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
J = st.JEWELS
A = st.ABBOTT
SCREEN = cards.SCREEN
SCREEN_W, SCREEN_H = 14.222, 8.0
MARGIN = 0.6  # readouts sit 0.6 u from the screen's top left edges (script/s10.md)
FRAME = 1.0 / 30  # one frame: an instant swap at a cut (a one-frame play before the cut: its
#                   one frame shows the play's start, the old shot; the next play shows the swap)

# the Assembly Hall's ranks as the scenes stand figures in for the dots (script/s10.md)
RECT_CLOSE = (-28.5, -16.0, 28.5, 17.0)   # what a frame of 55 to 56 u at the center shows
BAND = (21.0, -7.5, 62.5, 7.5)            # the radial slice of the east side (s10.036 on)
EAST_EDGE = 23.25                         # the slice's figures begin here (the Women's band)
UNION = (-28.5, -16.0, 62.5, 17.0)        # both, for giving the dots back at a cut
AISLE = (-1.3, -22.0, 1.3, -17.6)         # Chromatistes's way in through the Circles


# ── small helpers (scene code) ──────────────────────────────────────────────────────────

def ul(mob: m.Mobject, dx: float = 0.0, dy: float = 0.0) -> m.Mobject:
    """Put a screen-layer mobject's upper left corner 0.6 u from the top left edges, moved
    right by dx and down by dy (screen units)."""
    target = np.array([-SCREEN_W / 2 + MARGIN + dx, SCREEN_H / 2 - MARGIN - dy, 0.0])
    mob.shift(target - mob.get_corner(m.UL))
    return mob


def top_center(mob: m.Mobject, dy: float = 0.0) -> m.Mobject:
    """Center a screen-layer mobject 0.6 u below the top edge (moved down by dy): the Hall's
    readouts, clear of the ranks of figures that fill a close frame's corners."""
    target = np.array([0.0, SCREEN_H / 2 - MARGIN - dy, 0.0])
    mob.shift(target - (mob.get_top() * np.array([0.0, 1.0, 0.0]) + mob.get_center()
                        * np.array([1.0, 0.0, 0.0])))
    return mob


def labeled_counter(value: int, label: str, *, dy: float = 0.0, center: bool = True,
                    plural: str | None = None) -> tuple[dg.Counter, m.VGroup]:
    """A counter with an italic label after it ("12 hours"), at the top center (two figures
    and the label centered) or the top left: the number keeps its right edge against the
    label as it grows (room for two figures). With `plural`, `label` is the singular ("1
    hour") and the plural is built on the same left edge and baseline at opacity 0, in the
    group as `.plural_label` (the singular is `.singular_label`), to be revealed when the
    count passes 1."""
    lab = st.text(label, 36, italic=True, shot=SCREEN)
    num = dg.counter(value, p(0, 0), shot=SCREEN, align="right")
    two = dg.counter(88, p(0, 0), shot=SCREEN)
    if center:
        x_right = -(two.width + 0.16 + lab.width) / 2 + two.width
    else:
        x_right = -SCREEN_W / 2 + MARGIN + two.width
    num.shift(np.array([x_right - num.get_right()[0], 0.0, 0.0]))
    glyph = num._glyphs()[0]
    top = SCREEN_H / 2 - MARGIN - dy
    num.shift(np.array([0.0, top - num.get_top()[1], 0.0]))
    lab.shift(np.array([x_right + 0.16 - lab.get_left()[0],
                        glyph.get_bottom()[1] - lab.get_bottom()[1], 0.0]))
    group = m.VGroup(num, lab)
    group.singular_label, group.plural_label = lab, None
    if plural is not None:
        many = st.text(plural, 36, italic=True, shot=SCREEN)
        many.shift(lab.get_corner(m.DL) - many.get_corner(m.DL))
        many.set_opacity(0.0)
        group.add(many)
        group.plural_label = many
    return num, group


def reveal(mob: m.Mobject, run_time: float = 0.3) -> m.Animation:
    """Bring a mobject built at opacity 0 up to full fill, keyed when it begins (a counter in
    the screen layer that must not show before its cue; docs/library.md § 6's keyed form)."""
    return m.Transform(mob, keys=(None, lambda c: c.set_fill(opacity=1.0)), run_time=run_time)


def place_apex(fig: fg.Figure, at: np.ndarray) -> fg.Figure:
    """Move a figure so that its front (an Isosceles' apex) is at `at`."""
    fig.shift(at - fig.front())
    return fig


def place(fig: fg.Figure, at: np.ndarray) -> fg.Figure:
    """Move a figure so that its centroid is at `at`."""
    fig.shift(at - fig.centroid())
    return fig


def painted(kind: str, **kw) -> fg.Figure:
    """A figure of a kind, painted in its class's colors (bible § 5)."""
    return chroma.painted(fg.make(kind, **kw))


def unit(v: np.ndarray) -> np.ndarray:
    n = float(np.hypot(v[0], v[1]))
    return np.array([v[0] / n, v[1] / n, 0.0])


def drift_toward(figs, point: np.ndarray, distance: float, run_time: float) -> m.Animation:
    """Every member glides `distance` toward `point`, straight, without turning (script
    LR3, `Crowd.drift_toward`, kept in scene code by docs/library.md § 19)."""
    anims = []
    for f in figs:
        c = f.centroid()
        anims.append(f.walk_to(c + unit(point - c) * distance, turn=False,
                               speed=distance / run_time))
    return m.AnimationGroup(*anims)


def stand_ins(pop: chroma.Populace, rect, *, spacing: float = 2.6, keep=None,
              center: np.ndarray | None = None) -> list[fg.Figure]:
    """Lite figures standing in for an Assembly's dots inside `rect` (script/s10.md: the
    same places hold the same people), about `spacing` apart, facing the center; painted
    but for the Circles and the Women. `keep(point)` filters the places."""
    c0 = np.zeros(3) if center is None else center
    kept: list[tuple[str, np.ndarray]] = []
    order = {"priest": 0, "woman": 1}
    places = sorted(pop.places(rect), key=lambda kq: (order.get(kq[0], 2),
                                                      float(np.hypot(*(kq[1] - c0)[:2]))))
    for kind, q in places:
        if keep is not None and not keep(q):
            continue
        r = float(np.hypot(*(q - c0)[:2]))
        if kind == "priest" and r < 18.6:  # clear of the Council Chamber's wall (R 18)
            continue
        if any(float(np.hypot(*(q - k)[:2])) < spacing for _, k in kept):
            continue
        kept.append((kind, q))
    figs = []
    for kind, q in kept:
        h = float(np.arctan2(c0[1] - q[1], c0[0] - q[0]))
        name = "police_low" if kind == "convict" else kind
        f = fg.make(name, lite=True, heading=h)
        if kind not in ("priest", "woman"):
            f = chroma.painted(f)
        figs.append(place(f, q))
    return figs


def perimeter_points(R: float = 4.5, n: int = 24) -> list[np.ndarray]:
    """The 24-gon of the speech's perimeter: vertex k at 15 k degrees (vertex 6 is North)."""
    return [p(R * np.cos(2 * np.pi * k / n), R * np.sin(2 * np.pi * k / n)) for k in range(n)]


def _circle_points(r: float, n: int = 16) -> np.ndarray:
    """A circle of radius r about the origin as n equal cubic arcs (a dash window over it
    gives equal dashes)."""
    h = 4.0 / 3.0 * np.tan(np.pi / (2 * n))
    pts = []
    for i in range(n):
        a0, a1 = 2 * np.pi * i / n, 2 * np.pi * (i + 1) / n
        p0, p3 = np.array([np.cos(a0), np.sin(a0), 0.0]), np.array([np.cos(a1), np.sin(a1), 0.0])
        t0 = np.array([-np.sin(a0), np.cos(a0), 0.0])
        t1 = np.array([-np.sin(a1), np.cos(a1), 0.0])
        pts += [p0, p0 + h * t0, p3 - h * t1, p3]
    return np.array(pts) * r


def sweep_ring(center: np.ndarray, r1: float, *, run_time: float, shot: st.Shot,
               r0: float = 0.5, opacity: float = 0.5, px: float = 2.0, color=None,
               hold: float = 0.6, dashed: bool = False) -> m.Animation:
    """One ring that grows from r0 to r1 at a steady pace, at `opacity` for the first `hold`
    of its life and then fading out: news crossing the map, a front sweeping a city.

    dg.rings eases its growth with rush_from and fades the ring as it grows, so on a map it
    is gone before it crosses the frame (s10.009b, s10.015, and s10.045 as drafted: a faint
    arc for about a second). One keyed tween (pure), introduced and removed; `dashed` draws
    STONE dashes of about 6 px on and 6 off at every radius, as dg.rings does.
    """
    col = (st.STONE if dashed else st.EDGE) if color is None else color
    keys = 24 if dashed else 11
    n = 16
    if dashed:
        n = min(4096, max(16, int(np.ceil(2 * np.pi * r1 / shot.u(3.0))) // 8 * 8))
    c = np.array([float(center[0]), float(center[1]), 0.0])

    def frame(i: int) -> m.VMobject:
        s = i / (keys - 1)
        r = r0 + (r1 - r0) * s
        a = opacity if s <= hold else opacity * max(0.0, 1.0 - (s - hold) / (1.0 - hold))
        ring = m.VMobject()
        ring.set_points(_circle_points(max(r, 1e-4), n) + c)
        ring.set_fill(opacity=0)
        ring.set_stroke(col, width=shot.sw(px), opacity=a)
        ring.set_z_index(st.Z.UNDER)
        if dashed:
            per = max(1, int(round(2 * np.pi * r / shot.u(12.0))))
            ring.paint = ring.paint.but(dash=(1.0 / per, 0.5, 0.0))
        return ring

    frames = [frame(i) for i in range(keys)]
    return m.Transform(frames[0], keys=(None, *frames[1:]), run_time=run_time,
                       rate_func=m.linear, introducer=True, remover=True)


# ── S10A ────────────────────────────────────────────────────────────────────────────────

class S10A(FlatScene):
    """The last colored years, to Chromatistes invited to the center of the Hall."""

    section = "s10"
    start_width = st.TOWN
    start_center = (-300.0, -40.0)

    def construct(self) -> None:
        self.part_open()                    # card_color, the § 10 card, the title read
        self.agitation()                    # ¶ 1
        self.army()                         # ¶ 2
        self.conjugal_fury()
        self.priests_at_bay()               # ¶ 3
        self.impostor()                     # ¶ 4
        self.maiden()
        self.empty_frame()
        self.news()                         # ¶ 5
        self.women_turn()
        self.assembly_convened()
        self.pantocyclus_hissed()           # ¶ 6
        self.part_close()

    # Shot 1. Three years of agitation (s10.001)
    def agitation(self) -> None:
        town = world.TOWN.build((-388, -94, -212, 14), detail="plan")
        populace = chroma.Populace((-380, -100, -220, 20), 2000, seed=10, painted=True)
        year = ul(dg.counter(0, p(0, 0), shot=SCREEN))
        self.add_to_screen(year)
        self.beat(0.5, m.FadeIn(town, run_time=0.5), m.FadeIn(populace, run_time=0.5),
                  m.FadeIn(year, run_time=0.5), breathe=False)
        self.bed("bed_sedition")
        self.line("s10.001",
                  populace.mill(9.0, reach=2.0),
                  m.Succession(*(year.count_to(k, run_time=1.0) for k in (1, 2, 3))),
                  populace.gather(p(-300, -40), fraction=0.3, run_time=2.5),
                  cues=("The agitation", "continued for three years",
                        "Anarchy were destined to triumph"), pause=0)
        self.beat(1.2, m.FadeOut(year))

    # Shot 2. An army of Polygons annihilated (s10.002)
    def army(self) -> None:
        self.clear_shot()
        self.shot(p(160, -469), st.STREET)
        sides = (7, 8, 8, 9, 9, 10, 10, 11, 12, 12)
        rank = [place(painted(f"polygon:{n}", heading=SOUTH), p(152.8 + 1.6 * k, -466.5))
                for k, n in enumerate(sides)]
        # the wedge: a V of 1.0 u spacing, arms 59° off the South, and a second V inside it
        theta, apex = 59 * DEG, p(160.0, -474.0)
        arm_l, arm_r = p(-np.sin(theta), -np.cos(theta)), p(np.sin(theta), -np.cos(theta))
        tips = [apex] + [apex + k * arm for k in range(1, 11) for arm in (arm_l, arm_r)]
        inner = apex + p(0, -1.4)
        tips += [inner] + [inner + k * arm for k in range(1, 5) for arm in (arm_l, arm_r)]
        wedge = fg.Crowd([place_apex(painted("soldier", heading=NORTH, lite=True), q)
                          for q in tips])
        neutrals = [place(painted(k, heading=EAST), q) for k, q in (
            ("square", p(146.6, -469.6)), ("pentagon", p(148.1, -468.3)),
            ("square", p(146.6, -467.0)), ("pentagon", p(148.1, -465.7)),
            ("square", p(146.6, -464.4)), ("pentagon", p(148.1, -463.1)))]
        self.add(*rank, wedge, *neutrals)
        middle_first = sorted(rank, key=lambda f: (abs(f.centroid()[0] - 160.0), f.centroid()[0]))
        self.bed("bed_iso")
        self.line("s10.002",
                  m.AnimationGroup(m.LaggedStart(*(f.luster_to(1.1) for f in rank),
                                                 lag_ratio=0.05),
                                   wedge.drift(np.array([0.0, fg.MARCH, 0.0]), 9.0)),
                  m.LaggedStart(*(f.shatter(at=f.get_center() + 0.45 * m.DOWN, seed=k,
                                            sound=False) for k, f in enumerate(middle_first)),
                                lag_ratio=0.25),
                  cues=("A whole army of Polygons", "utterly annihilated"))

    # Shots 3 and 4. A wife pleads with her lord; the frame empties; a tally (s10.003 to 006)
    def conjugal_fury(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0.7), 24.0)
        house = world.NobleHouse(p(0, 0))
        row = [world.House(p(x, 0), R=7.0) for x in (18.0, 36.0, 54.0)]
        circle = place(fg.make("priest", heading=EAST), house.room("study"))
        wife = place(fg.Woman(heading=WEST), house.room("women_passage"))
        infant = place(fg.make("priest", R=0.22, heading=NORTH), house.room("nursery"))
        tally = ul(dg.tally(0, p(0, 0), capacity=23, shot=SCREEN))
        self.add(house, *row, circle, wife, infant)
        self.add_to_screen(tally)
        self.bed_gain("music", -8, ramp=2)
        self.line("s10.003", circle.eye_to(1.2), cues=("the ablest Circles",))
        door = house.door("study") + 0.6 * m.DOWN
        self.line("s10.004",
                  m.Succession(wife.walk_to(door, speed=fg.HURRY, sway=None), wife.face(circle)),
                  m.Succession(wife.speak(), circle.turn_by(0.5), wife.speak(),
                               circle.turn_by(0.5), wife.speak()),
                  cues=("Infuriated by political animosity", "wearied their lords with prayers"))
        self.line("s10.005",
                  m.AnimationGroup(self.zoom(94.0, p(27, 0), run_time=4.0),
                                   *(f.vanish(run_time=1.2) for f in (circle, wife, infant))),
                  tally.count_to(9, run_time=5.0),
                  cues=("finding their entreaties fruitless", "fell on and slaughtered"))
        self.line("s10.006", tally.count_to(22, run_time=3.0), tally.count_to(23, run_time=0.5),
                  cues=("It is recorded", "twenty-three Circles"), pause=0)
        self.bed_gain("music", 0, ramp=2)     # the sheet's restraint ends with s10.006
        self.beat(1.2, m.FadeOut(tally))

    # Shots 5 and 6. The Priests at bay; a picturesque incident (s10.007 to s10.009b)
    def priests_at_bay(self) -> None:
        self.clear_shot()
        center = p(-540, 38)
        self.shot(center, st.STREET)
        town = world.TOWN.build((-580, -20, -440, 66), detail="plan", skip=("circle_house",))
        priests = [place(fg.make("priest", heading=a), center + 0.95 * p(np.cos(a), np.sin(a)))
                   for a in (NORTH + 2 * np.pi * k / 5 for k in range(5))]
        rng = np.random.default_rng(7)
        kinds = ["soldier", "workman", "tradesman", "soldier", "square", "workman", "pentagon",
                 "tradesman", "soldier", "workman"]
        spots: list[np.ndarray] = []
        while len(spots) < 30:
            r, a = rng.uniform(3.6, 6.4), rng.uniform(0, 2 * np.pi)
            q = center + r * p(np.cos(a), np.sin(a))
            if all(float(np.hypot(*(q - s)[:2])) > 1.25 for s in spots):
                spots.append(q)
        crowd = [place(painted(kinds[i % len(kinds)], lite=True,
                               heading=float(np.arctan2(*(center - q)[1::-1]))), q)
                 for i, q in enumerate(spots)]
        # the sliver before the Tradesman's shop door, far off (the shop is the lot (-486, 8))
        spot = p(-491.4, 7.125)
        sliver = place(fg.make("specimen:4", heading=EAST), spot)
        self.add(town, *priests, *crowd, sliver)
        self.line("s10.007", drift_toward(crowd, center, 1.5, 7.0),
                  m.AnimationGroup(*(c.eye_to(0.8) for c in priests)),
                  cues=("Great indeed was the peril.", "submission and extermination"))
        mark = dg.dashed_circle(spot, 2.0, shot=st.Shot(117.5))
        self.line("s10.009a", self.zoom(117.5, p(-510, 24), run_time=4.8), m.FadeIn(mark),
                  cues=("the course of events was completely changed", "picturesque incidents"))
        statesman = priests[4]
        c = statesman.centroid()
        eye = c + (0.52 - 0.06) * unit(spot - c)
        sight_line = dg.sight_line(eye, spot)
        # the small ring grows at a steady pace across the whole frame and over the Priests
        # (52 u off), still bright when it reaches them (dg.rings' ring had faded by then)
        self.line("s10.009b",
                  statesman.face(spot),
                  m.Create(sight_line),
                  m.AnimationGroup(m.FadeOut(sight_line),
                                   m.Indicate(mark, scale_factor=1.0, color=st.EDGE)),
                  sweep_ring(spot, 100.0, run_time=4.0, shot=st.Shot(117.5), opacity=0.45,
                             px=2.0, hold=0.6),
                  cues=("Statesmen", "often to anticipate", "sometimes perhaps to originate",
                        "absurdly disproportionate power"))

    # Shot 7. The impostor in the plundered shop (s10.010, s10.011)
    def impostor(self) -> None:
        self.clear_shot()
        self.shot(p(-486, 6.5), st.ROOM)
        shop = world.House(p(-486, 8), R=3.5)
        hues = [J["vermilion"], J["cobalt"], J["emerald"], J["gold"], J["violet"],
                J["crimson"], A["orange"], A["purple"], A["mauve"], A["ultramarine"],
                A["gamboge"], A["burnt_umber"]]
        shelf = [world.prop("pigment", p(-487.5 + 0.6 * (k % 6), 5.52 + 0.34 * (k // 6)),
                            heading=EAST, color=c) for k, c in enumerate(hues)]
        imp = place(fg.make("specimen:4", heading=EAST), p(-491.4, 7.125))
        self.add(shop, *shelf, imp)
        self.bed_stop("music", fade=2)        # silence from s10.010 to the end of s10.014
        inside = p(-487.2, 7.125)
        apex = inside + (imp.front() - imp.centroid())
        prot = dg.protractor(apex, radius=2.0)
        prot.rotate(2 * DEG, about_point=apex)  # its baseline on his south side: it reads 4°
        reading = dg.readout(dg.degrees(4.0, minutes=False), apex + p(0.0, 2.4))
        self.line("s10.010", imp.walk_to(inside),
                  m.AnimationGroup(m.FadeIn(prot), m.FadeIn(reading)),
                  cues=("an Isosceles of a low type", "four degrees"))
        # the protractor and the readout ride with his apex as he glides to the shelves
        last = {"at": imp.front().copy()}

        def ride(mob: m.Mobject, dt: float) -> None:
            q = imp.front()
            d = q - last["at"]
            mob.shift(d)
            reading.shift(d)
            last["at"] = q.copy()

        prot.add_updater(ride)
        brushed = shelf[7:10]
        # the imagined Tradesman stands beside him, just north of his middle, his brush
        # pointing down at him: the protractor (radius 2.0 over the apex) and its readout fade
        # first, on the same cue, for there is no room beside him inside them
        rest = p(-486.6, 6.35)                   # the impostor's centroid after the glide
        at_h = rest + p(0.25, 1.1)
        h_dir = float(np.arctan2(*(rest - at_h)[1::-1]))
        helper = place(fg.make("tradesman", heading=h_dir).hypothetical(), at_h)
        brush = dg.dashed_copy(world.prop("pencil", at_h + 0.66 * p(np.cos(h_dir),
                                                                      np.sin(h_dir)),
                                          heading=h_dir, size=0.4))
        self.line("s10.011",
                  m.AnimationGroup(imp.walk_to(rest, turn=False),
                                   m.Succession(m.Wait(0.4), m.AnimationGroup(
                                       *(pg.animate.shift(0.1 * m.DOWN).rotate(0.4)
                                         for pg in brushed)))),
                  chroma.paint(imp, colors=chroma.colors_for("polygon:12"), run_time=2.4),
                  m.Succession(m.FadeOut(prot, reading, run_time=0.4),
                               m.AnimationGroup(helper.appear(run_time=0.5),
                                                m.FadeIn(brush, run_time=0.5)),
                               m.Wait(0.8),
                               m.AnimationGroup(helper.vanish(run_time=0.5),
                                                m.FadeOut(brush, run_time=0.5))),
                  cues=("dabbling in the colors", "painted himself", "for the story varies"))
        prot.clear_updaters()

    # Shots 8, 9. The maiden in the Market Place; the deceptions; an open door (s10.012, 013)
    def maiden(self) -> None:
        self.clear_shot()
        self.shot(p(-300, -39.4), st.ROOM)
        west = [world.House(p(-342, -56)), world.House(p(-342, -24))]
        noble = world.House(p(-342, -40), R=6.5)   # a noble Polygon's house, across the street
        noble.shut("women", run_time=0)
        maiden = place(fg.character("maiden", heading=EAST), p(-300.6, -39.0))
        # he starts 1 u west of the script's (-293.2, -39.2), where a painted Tradesman of the
        # crowd (seed 12) stands at the frame's right edge and the sliver lay across him for a
        # second after the cut; here he stands 0.6 u clear, and his walk is 1 u shorter
        imp = place(fg.character("impostor", heading=WEST), p(-294.2, -39.2))
        mix = {"soldier": 2, "workman": 2, "tradesman": 3, "square": 2, "pentagon": 1,
               "hexagon": 1, "woman": 3}
        folk = fg.Crowd.random(26, area=(-327.0, -54.5, -287.0, -26.0), mix=mix, seed=12,
                               avoid=[m.Square(5.6).move_to(p(-299.0, -38.8))])
        folk = fg.Crowd([f if f.kind == "woman" else chroma.painted(f) for f in folk.members])
        women = [f for f in folk.members if f.kind == "woman"]
        self.add(*west, noble, folk, maiden, imp)
        strip = self.sight(maiden, world=[imp, *folk.members, *west, noble], fog=FOG_STREET,
                           label="the maiden's view")
        # the memory above them, 1.6 u west of the script's place: there the turning ghost
        # crossed the end of the maiden's sight cone (its top edge ends at (-298.9, -36.8))
        ghost_imp = place(fg.make("specimen:4", heading=EAST).hypothetical(), p(-303.1, -36.6))
        ghost_her = place(fg.Woman(heading=WEST).hypothetical(), p(-301.0, -36.6))
        memory = m.Succession(
            m.AnimationGroup(ghost_imp.appear(run_time=0.5), ghost_her.appear(run_time=0.5)),
            m.AnimationGroup(ghost_imp.walk_to(p(-302.4, -36.6), speed=0.8),
                             m.Succession(m.Wait(0.4), ghost_her.turn_by(np.pi, speed=np.pi))),
            m.AnimationGroup(ghost_imp.vanish(run_time=0.5), ghost_her.vanish(run_time=0.5)))
        self.line("s10.012",
                  m.AnimationGroup(maiden.swaying("tick"), *(w.swaying("tick") for w in women),
                                   imp.walk_to(p(-299.0, -39.0), end_heading=NORTH),
                                   strip.show(), folk.mill(11.0, reach=1.2, seed=12)),
                  imp.speak(),
                  memory,
                  cues=("Going into the Market Place", "accosted in a feigned voice",
                        "in former days"), pause=0)
        self.beat(0.45, self.unsight())
        # the crowd stands while the frame draws back: its swaying Women make the zoom restroke
        # it frame by frame, which the members' own milling tweens would undo (thin, then a pop)
        self.line("s10.013a",
                  m.AnimationGroup(self.zoom(55.5, p(-314, -40), run_time=7.0),
                                   m.Succession(maiden.walk_to(p(-304.6, -39.0)),
                                                maiden.vanish(run_time=0.6)),
                                   m.Succession(m.Wait(1.5), imp.walk_to(p(-303.0, -39.25)),
                                                imp.vanish(run_time=0.6))),
                  cues=("and by a series of deceptions",))
        self.line("s10.013b", folk.mill(11.5, reach=1.5, seed=14), noble.open("women"),
                  cues=("and, on the other,", "the relations of the bride"))

    # Shot 10. An empty frame (s10.014)
    def empty_frame(self) -> None:
        self.clear_shot()
        self.line("s10.014")                 # the lift alone, breathing; the 2.0 s pause holds it

    # Shot 11. The news from State to State (s10.015)
    def news(self) -> None:
        self.shot(p(-100, -50), st.CITY)
        blocks = world.TOWN.build(world.Town.CITY, detail="blocks")
        populace = chroma.Populace(world.Town.CITY, 4000, seed=15, painted=True)
        self.add(blocks, populace)
        self.bed("bed_circles", fade=4)
        # a steady ring, so the news is seen crossing the whole map (dg.rings' faded before
        # it had crossed a third of it)
        self.line("s10.015",
                  sweep_ring(p(-300, -40), 900.0, r0=2.0, run_time=6.0, shot=st.Shot(st.CITY),
                             opacity=0.6, px=2.5, color=st.STONE, hold=0.6),
                  populace.pulse("woman", run_time=1.5),
                  cues=("the news of this catastrophe spread", "violently agitated"))

    # Shot 12. The Women turn away (s10.016, s10.017)
    def women_turn(self) -> None:
        self.clear_shot()
        self.shot(p(-549, 30), st.STREET)
        town = world.TOWN.build((-570, 8, -528, 52), detail="plan")
        x_w = -550.3
        sister = place(fg.Woman(heading=EAST), p(x_w, 28.8))
        mother = place(fg.Woman(heading=EAST), p(x_w, 30.1))
        daughter = place(fg.Woman(0.75, heading=EAST), p(x_w + 0.12, 31.4))
        trio = [sister, mother, daughter]
        others = [place(fg.Woman(heading=EAST), p(x_w + (0.12 if k % 2 else 0.0), y))
                  for k, y in enumerate((22.4, 23.7, 25.0, 26.3, 27.5, 32.8, 34.1, 35.4, 36.7))]
        men = [place(painted(k, heading=WEST), p(-547.25, y)) for k, y in (
            ("tradesman", 23.6), ("square", 26.0), ("soldier", 28.4), ("pentagon", 31.2),
            ("workman", 33.8), ("hexagon", 36.4))]
        women = trio + others
        self.add(town, *men, *women)
        wave = sorted(others, key=lambda w: w.centroid()[1])
        first, last = wave[1:8], [wave[0], wave[8]]
        self.line("s10.016",
                  m.AnimationGroup(*(w.swaying("tick") for w in women)),
                  m.AnimationGroup(sister.walk_to(sister.centroid() + 0.3 * m.UP, turn=False),
                                   daughter.walk_to(daughter.centroid() + 0.3 * m.DOWN,
                                                    turn=False)),
                  m.AnimationGroup(*(w.turn_by(np.pi) for w in trio)),
                  cues=("Sympathy with the miserable victim", "their sisters, and their daughters",
                        "an entirely new aspect"))
        self.line("s10.017",
                  m.LaggedStart(*(w.turn_by(np.pi) for w in first), lag_ratio=0.15),
                  m.LaggedStart(*(w.turn_by(np.pi) for w in last), lag_ratio=0.3),
                  cues=("Not a few openly avowed", "a slight stimulus"))

    # Shot 13. The Assembly convened (s10.018)
    def assembly_convened(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), 220.0)
        hall = world.building("hall", p(0, 0), R=60)
        chamber = world.building("chamber", p(0, 0), R=18)
        assembly = chroma.Populace.assembly()
        assembly.waiting()
        pantocyclus = place(fg.character("pantocyclus", heading=SOUTH), p(0, 3.0))
        chromatistes = place(fg.character("chromatistes", heading=NORTH), p(0, -20.5))
        guards = [place(painted("police_low", heading=float(np.arctan2(-y, -x))), p(x, y))
                  for x, y in ((5.0, 4.0), (-5.0, 4.0), (-5.0, -4.0), (5.0, -4.0))]
        self.add(hall, chamber, assembly, pantocyclus, chromatistes, *guards)
        self.hall = (hall, chamber, assembly, pantocyclus, chromatistes, guards)
        self.line("s10.018",
                  assembly.fill(run_time=6.0),
                  assembly.fill("convict", run_time=1.5),
                  assembly.fill("woman", run_time=2.0),
                  cues=("convened an extraordinary Assembly", "the usual guard of Convicts",
                        "reactionary Women"), pause=0)
        self.beat(1.2, assembly.hide(AISLE))  # an aisle for Chromatistes through the Circles

    # Shot 14. Pantocyclus hissed; Concession; Chromatistes invited (s10.019 to s10.022)
    def pantocyclus_hissed(self) -> None:
        hall, chamber, assembly, pantocyclus, chromatistes, guards = self.hall
        figures = stand_ins(assembly, RECT_CLOSE, spacing=2.6)
        women = [f for f in figures if f.kind == "woman"]
        count = top_center(dg.counter(120000, p(0, 0), shot=SCREEN, align="center"))
        count.set_value(0)
        self.add_to_screen(count)
        count.set_opacity(0.0)               # it comes up on its cue, after the zoom
        crossfade = m.AnimationGroup(assembly.hide(RECT_CLOSE, run_time=0.9),
                                     *(w.swaying("tick") for w in women),
                                     *(f.appear(run_time=0.9) for f in figures))
        self.bed("bed_council", gain=-4.0, carry=True)  # -4: 15 LU under the speech, crowd and all
        self.bed("crowd", layer="ambience", depth=6, gain=-4.0, carry=True)  # 15 LU under speech
        self.line("s10.019",
                  m.AnimationGroup(self.zoom(55.0, p(0, 0), run_time=4.0),
                                   pantocyclus.luster_to(1.15),
                                   m.Succession(m.Wait(2.3), crossfade)),
                  assembly.mill(4.5, kind="soldier", reach=1.0),
                  m.Succession(reveal(count, run_time=0.3),
                               count.count_to(120000, run_time=2.0)),
                  cues=("Pantocyclus", "hissed and hooted", "a hundred and twenty thousand"))
        self.sting("clamor", at=self.word_time("hissed and hooted"), gain=-3.0)
        self.line("s10.020",
                  m.AnimationGroup(pantocyclus.speak(), assembly.freeze("soldier", run_time=1.0)),
                  m.FadeOut(count),
                  cues=("he secured silence", "a policy of Concession"))
        self.line("s10.021",
                  assembly.pulse("soldier", run_time=1.5),
                  chromatistes.walk_to(p(0, 0), speed=fg.HURRY, end_heading=NORTH),
                  cues=("converted to applause", "he invited Chromatistes"))
        self.sting("applause", at=self.word_time("uproar"), gain=-4.0)
        self.line("s10.022",
                  m.AnimationGroup(self.zoom(28.0, p(0, 1.0), run_time=5.0), pantocyclus.speak()),
                  cues=("Then followed a speech",))


# ── S10B ────────────────────────────────────────────────────────────────────────────────

def class_bars(O: np.ndarray) -> tuple[m.Mobject, m.Mobject, m.Mobject]:
    """The six classes as bars on a base line 3.4 below `O` (Circles, Gentlemen, Professional
    Classes, Tradesmen, Workmen, the Criminal Classes), filled at 0.35 in each class's first
    color; the crown over the Circles; the dashed stack of the five others (5.8 u) beside
    the Criminal bar (s10.030a, s10.030b)."""
    bars = dg.bars([0.3, 0.8, 1.1, 1.6, 2.0, 2.6], origin=O + p(-5.8, -3.4), width=7.2,
                   height=2.6)
    for b, c in zip(bars.bars, (st.EDGE, J["vermilion"], A["mauve"], A["red"], A["orange"],
                                A["purple"])):
        b.set_fill(c, opacity=0.35)
    crown = world.prop("crown", bars.bars[0].get_top() + 0.4 * m.UP)
    x0, x1, y = O[0] + 1.75, O[0] + 2.65, O[1] - 3.4
    rects = []
    for h in (0.3, 0.8, 1.1, 1.6, 2.0):
        rects.append([p(x0, y), p(x1, y), p(x1, y + h), p(x0, y + h), p(x0, y)])
        y += h
    stack = world.Lines(rects, role="diagram", dash=(6.0, 6.0))
    return bars, crown, stack


class S10B(FlatScene):
    """The speech, the massacre, the purge, the drain, and the secret of color."""

    section = "s10"
    start_width = 28.0
    start_center = (0.0, 1.0)

    def construct(self) -> None:
        self.bed("bed_council", gain=-4.0, carry=True)  # carried from S10A, at its gain
        self.bed("crowd", layer="ambience", depth=6, gain=-4.0, carry=True)  # 15 LU under speech
        self.build_hall()
        self.part_open()                               # 0.6 s from the bare ground
        self.perimeter_speech()                        # ¶ 7
        self.blocks_turn()
        self.to_workmen()                              # ¶ 8
        self.argument()
        self.assent()                                  # ¶ 9
        self.appeal()
        self.signal()                                  # ¶ 10
        self.charge()
        self.sealed()                                  # ¶ 11
        self.short_work()
        self.seven_score()
        self.purge()                                   # ¶ 12
        self.court_martial()
        self.visitations()
        self.balance()
        self.drain()                                   # ¶ 13
        self.university()
        self.non_existent()                            # ¶ 14
        self.deathbed()
        self.manufactory()
        self.part_close()                              # the section's last part: to black

    # ── the Hall ──
    def build_hall(self) -> None:
        self.hall = world.building("hall", p(0, 0), R=60)
        self.chamber = world.building("chamber", p(0, 0), R=18)
        self.assembly = chroma.Populace.assembly()
        self.pantocyclus = place(fg.character("pantocyclus", heading=SOUTH, luster=1.15),
                                 p(0, 3.0))
        self.chromatistes = place(fg.character("chromatistes", heading=NORTH), p(0, 0))
        self.guards = [place(painted("police_low", heading=float(np.arctan2(-y, -x))), p(x, y))
                       for x, y in ((5.0, 4.0), (-5.0, 4.0), (-5.0, -4.0), (5.0, -4.0))]
        self.add(self.hall, self.chamber, self.assembly, self.pantocyclus, self.chromatistes,
                 *self.guards)

    def hall_set(self) -> tuple[m.Mobject, ...]:
        return (self.hall, self.chamber, self.assembly, self.pantocyclus, self.chromatistes,
                *self.guards)

    # Shot 1. The perimeter of the whole subject (s10.023)
    def perimeter_speech(self) -> None:
        pts = perimeter_points()
        perimeter = world.Lines([[*pts, pts[0]]], role="diagram", dash=(6.0, 6.0))
        woman_d = dg.bill_diagram("woman", size=2.0, at=p(-2.4, -1.4), heading=EAST)
        priest_d = dg.bill_diagram("priest", size=0.9, at=p(2.4, -1.4), heading=NORTH)
        for d in (woman_d, priest_d):              # the Bill's two diagrams, in its colors
            d.front.set_stroke(st.BILL["red"])
            d.back.set_stroke(st.BILL["green"])
        # the hours at the top left (the script's corner): at 220 u the top center lies over
        # the Hall's north entrance and its ranks. "1 hour", then "hours" from 3 on.
        self.hours, self.hours_group = labeled_counter(1, "hour", center=False, plural="hours")
        self.add_to_screen(self.hours_group)
        self.beat(1.2, m.Create(perimeter), m.FadeIn(woman_d), m.FadeIn(priest_d),
                  m.FadeIn(self.hours_group), self.assembly.hide(AISLE), breathe=False)
        self.speech_set = (perimeter, woman_d, priest_d)
        flash = m.Polygon(*pts).set_stroke(st.EDGE, width=st.Shot(28.0).sw(2.0), opacity=0.6)
        flash.set_fill(opacity=0.0)
        pc = self.pantocyclus
        group = self.hours_group
        self.line("s10.023",
                  m.AnimationGroup(pc.speak(), pc.walk([p(0, 4.5)] + pts[7:10], speed=fg.STROLL)),
                  m.ShowPassingFlash(flash, time_width=0.3, run_time=2.0),
                  m.AnimationGroup(self.hours.count_to(3, run_time=1.0),
                                   m.Succession(m.Wait(0.3), m.AnimationGroup(
                                       m.FadeOut(group.singular_label, run_time=0.3),
                                       reveal(group.plural_label, run_time=0.3)))),
                  cues=("With a grave appearance of impartiality", "one last view of the perimeter",
                        "its defects as well as its advantages"))

    # Shot 2. Block after block (s10.024a to s10.025)
    def blocks_turn(self) -> None:
        a = self.assembly
        self.remove(*self.speech_set)          # too small to read at 220 u; back at 28 u
        self.shot(p(0, 0), 220.0)
        self.line("s10.024a", a.turn_away("tradesman"), a.turn_away("square"),
                  a.turn_away("pentagon"),
                  cues=("the Tradesmen", "the Professional Classes", "the Gentlemen"))
        self.line("s10.024b", a.mill(3.0, kind="soldier", reach=0.8),
                  a.freeze("soldier", run_time=1.0),
                  cues=("the rising murmurs of the Isosceles", "he was willing to accept the Bill"))
        self.line("s10.025", self.hours.count_to(9, run_time=1.0),
                  cues=("all, except the Isosceles, were moved",))

    # Shot 3. To the Workmen (s10.026)
    def to_workmen(self) -> None:
        self.shot(p(0, 1.0), 28.0)
        self.add(*(x.restroke() for x in self.speech_set))
        pts = perimeter_points()
        self.line("s10.026", self.pantocyclus.walk(pts[10:15], speed=fg.STROLL),
                  self.hours.count_to(12, run_time=1.0),
                  cues=("Turning now to the Workmen", "a full view of the consequences"))

    # Shot 4. The speech's argument, drawn far north of the Hall (s10.027 to s10.030b)
    def argument(self) -> None:
        self.clear_shot(*self.hall_set(), self.hours_group)
        O = p(0, 400)
        self.shot(O + p(0, 0.4), st.ROOM)
        y1, y2 = 1.0, -1.9                         # the rows' apexes (apex down: measured)
        wa = place_apex(painted("specimen:59", heading=SOUTH), O + p(-3.4, y1))
        eq = place_apex(painted("tradesman", heading=SOUTH), O + p(0.6, y1))
        irr = place(chroma.painted(fg.Irregular.perturbed(3, jitter=0.1, seed=29, heading=SOUTH)),
                    eq.centroid() + p(3.6, 0))
        prot = dg.protractor(O + p(-3.4, y1), radius=1.6)
        at_a = O + p(-3.4, y1 - 0.55)
        r_a = {a: dg.readout(dg.degrees(a), at_a) for a in (59.0, 30.0, 10.0, 2.6, 0.65)}

        def xfade(a: float, b: float) -> m.Animation:
            return m.AnimationGroup(m.FadeOut(r_a[a], run_time=0.3), m.FadeIn(r_a[b], run_time=0.3))

        r_eq = dg.readout("60°", O + p(0.6, y1 - 0.55))
        wb = place_apex(painted("specimen:59.5", heading=SOUTH), O + p(-3.4, y2))
        son = place_apex(fg.make("tradesman", heading=SOUTH).hypothetical(), O + p(0.6, y2))
        r_b = dg.readout(dg.degrees(59.5), O + p(-3.4, y2 - 0.55))
        r_son = dg.readout("60°", O + p(0.6, y2 - 0.55))
        # "Many of them": the Workman and his protractor at once (the frame was empty for the
        # first 3.5 s after the cut); "the class of the Regular Triangles": the Equilateral
        self.line("s10.027",
                  m.AnimationGroup(wa.appear(), m.FadeIn(prot), m.FadeIn(r_a[59.0])),
                  m.AnimationGroup(eq.appear(), m.FadeIn(r_eq)),
                  m.AnimationGroup(wb.appear(), m.FadeIn(son), m.FadeIn(r_b), m.FadeIn(r_son)),
                  cues=("Many of them", "the class of the Regular Triangles",
                        "others anticipated for their children"))
        self.line("s10.028", m.AnimationGroup(m.FadeOut(son, r_son), irr.appear()),
                  cues=("honorable ambition",))
        same = chroma.colors_for("workman")       # the Isosceles colors, worn by all three
        e0, i0 = eq.centroid(), irr.centroid()
        mid = (e0 + i0) / 2
        self.line("s10.029",
                  m.AnimationGroup(*(chroma.paint(f, colors=same) for f in (eq, wa, irr))),
                  m.AnimationGroup(
                      m.Succession(eq.walk_to(mid + p(0, 0.95), turn=False),
                                   eq.walk_to(i0, turn=False)),
                      m.Succession(irr.walk_to(mid + p(0, -0.95), turn=False),
                                   irr.walk_to(e0, turn=False))),
                  m.AnimationGroup(m.Succession(wa.angle_to(30.0, run_time=1.0),
                                                wa.angle_to(10.0, run_time=1.0)),
                                   m.Succession(m.Wait(0.6), xfade(59.0, 30.0), m.Wait(0.7),
                                                xfade(30.0, 10.0))),
                  m.AnimationGroup(wa.angle_to(2.6, run_time=1.0),
                                   m.Succession(m.Wait(0.6), xfade(10.0, 2.6))),
                  m.AnimationGroup(wa.angle_to(0.65, run_time=0.8),
                                   m.Succession(m.Wait(0.5), xfade(2.6, 0.65))),
                  cues=("all distinctions would cease",
                        "Regularity would be confused with Irregularity",
                        "development would give place to retrogression",
                        "the level of the Military", "the Convict Class"), pause=0)
        self.beat(0.45, m.FadeOut(wa, eq, irr, wb, prot, r_a[0.65], r_eq, r_b, run_time=0.45))
        bars, crown, stack = class_bars(O)
        self.line("s10.030a",
                  m.AnimationGroup(m.Create(bars.baseline), m.FadeIn(crown),
                                   m.LaggedStart(*(m.GrowFromEdge(b, m.DOWN) for b in bars.bars),
                                                 lag_ratio=0.15)),
                  crown.animate.move_to(bars.bars[5].get_top() + 0.4 * m.UP),
                  cues=("political power", "the Criminal Classes"))
        self.line("s10.030b", m.FadeIn(stack),
                  m.AnimationGroup(
                      bars.bars[5].animate(run_time=2.5).stretch_to_fit_height(6.2,
                                                                               about_edge=m.DOWN),
                      crown.animate(run_time=2.5).shift(3.6 * m.UP)),
                  cues=("more numerous than the Workmen", "out-number all the other Classes"),
                  pause=0)
        # the hours go in the paragraph's pause: at 110 u (s10.031) every place in the frame
        # lies over the Hall's ranks; they come back at the cut to 28 u (s10.032a)
        self.beat(1.2, m.FadeOut(self.hours_group))

    # Shot 5. A murmur of assent; the guards close (s10.031, s10.032a)
    def assent(self) -> None:
        self.clear_shot(*self.hall_set())
        self.shot(p(0, 0), 110.0)
        ch = self.chromatistes
        self.line("s10.031", self.assembly.pulse("workman", run_time=2.0), ch.walk_to(p(2.0, 0)),
                  cues=("A subdued murmur of assent", "attempted to step forward"))
        self.bed_gain("ambience", 4, ramp=1, at=self.word_time("murmur of assent"))
        self.bed_gain("ambience", 0, ramp=3)
        self.shot(p(1.0, 1.0), 28.0)
        # the hours again, from the cut on, at the top center: clear over the Council
        # Chamber's floor at 28 u and at 56 u, where the Circles fill the top corners
        self.hours, self.hours_group = labeled_counter(12, "hours")
        self.add_to_screen(self.hours_group)
        # the close frames to come: lite figures stand in for the dots (off screen now)
        self.set_a = stand_ins(self.assembly, RECT_CLOSE, spacing=2.6)
        for f in self.set_a:
            if f.kind not in ("priest", "woman"):
                f.dim(0.6)                        # the Regular rings turned from the Bill
        self.women_a = [f for f in self.set_a if f.kind == "woman"]
        self.add(*self.set_a)
        c = ch.centroid()
        walks = []
        for g in self.guards:
            g0 = g.centroid()
            d = unit(p(np.sign(g0[0]), np.sign(g0[1])))
            target = c + 1.3 * d
            dist = float(np.hypot(*(target - g0)[:2]))
            walks.append(g.walk_to(target, speed=max(fg.HURRY, dist / 2.9),
                                   end_heading=float(np.arctan2(-d[1], -d[0]))))
        self.line("s10.032a",
                  m.AnimationGroup(*walks, self.assembly.hide(RECT_CLOSE),
                                   *(w.swaying("tick") for w in self.women_a)),
                  ch.eye_to(0.8),
                  cues=("encompassed with guards", "forced to remain silent"))

    # Shot 6. The appeal to the Women; "Come death" (s10.032b to s10.034b)
    def appeal(self) -> None:
        pc = self.pantocyclus
        self.line("s10.032b", pc.speak(rings=3), self.zoom(56.0, p(0, 0.5), run_time=4.0),
                  cues=("a few impassioned words", "a final appeal to the Women"))
        self.line("s10.033",
                  m.LaggedStart(*(w.eye_to(1.3) for w in self.women_a), lag_ratio=0.02),
                  self.hours.count_to(22, run_time=1.0),
                  cues=("fraud, deception, hypocrisy", "speedy perdition"))
        self.line("s10.034a",
                  m.AnimationGroup(pc.luster_to(1.2), self.hours.count_to(23, run_time=0.5)),
                  cues=("he cried",))
        self.line("s10.034b", speaker=pc, pause=0)
        # the hit 0.6 s after "death": its rise stays 15 LU under the cry (sound.md § 7.5)
        t = self.word_time("death", edge="end") + 0.6
        self.sting("st_death", hit_at=t, gain=-2.0)
        self.bed_stop("music", fade=0.3, at=t)
        self.beat(2.5, m.FadeOut(self.hours_group),
                  *(g.face(self.chromatistes) for g in self.guards))

    # Shot 7. The signal: Chromatistes transfixed (s10.035)
    def signal(self) -> None:
        self.bed("carnage", layer="ambience2", gain=-6.0, fade=2)  # 15 LU under the speech
        self.line("s10.035", self.zoom(st.ROOM, p(1.0, 0.6), run_time=3.0),
                  m.Succession(chroma.unpaint(self.chromatistes, run_time=0.4),
                               self.guards[2].transfix(self.chromatistes, sound=False)),
                  cues=("the preconcerted signal", "transfixed the wretched Chromatistes"),
                  pause=0)
        # off screen: the slice of the east side takes figures in a band, dots outside it
        east = [f for f in self.set_a if f.centroid()[0] > EAST_EDGE]
        self.edge = [f for f in self.set_a if f.centroid()[0] >= BAND[0]
                     and f not in east and abs(f.centroid()[1]) <= BAND[3]]
        self.build_slice()
        a = self.assembly
        self.beat(0.45, m.FadeOut(*east, run_time=0.3),
                  m.Succession(a.show((EAST_EDGE, 7.5, 28.5, 17.0), run_time=0.15),
                               a.show((EAST_EDGE, -16.0, 28.5, -7.5), run_time=0.15),
                               a.hide(BAND, run_time=0.15)))
        self.add(*self.slice_figs)

    def build_slice(self) -> None:
        """The radial slice of the east side (script/s10.md, shot 8's table): the Women's
        eight lines y = ±1.5, ±3.0, ±4.5, ±6.0 run clear between the other ranks' rows."""
        lines_y = (1.5, -1.5, 3.0, -3.0, 4.5, -4.5, 6.0, -6.0)
        self.charge_women = [place(fg.Woman(heading=WEST), p(24.5, y)) for y in lines_y]
        rows_y = (0.0, 2.25, -2.25, 3.75, -3.75, 5.25, -5.25, 6.75, -6.75)
        classes = (("pentagon", 28.0), ("square", 32.5), ("tradesman", 37.5))
        self.regulars = []
        for i, y in enumerate(rows_y):
            for j in range(2):
                kind, x = classes[(i + j) % 3]
                f = place(painted(kind, lite=True, heading=WEST), p(x, y))
                f.dim(0.6)
                self.regulars.append(f)
        self.artisans = [place(painted("workman", lite=True, heading=WEST), p(42.0, y))
                         for y in (0.75, -0.75, 3.75, -3.75, 5.25, -5.25)]
        self.front = [place(painted("soldier", lite=True, heading=WEST), p(45.0, y))
                      for y in lines_y]
        self.behind = [place(painted("soldier", lite=True, heading=WEST), q) for q in (
            p(49.6, 0.8), p(50.6, -2.4), p(52.0, 3.6), p(51.2, -5.2), p(53.6, -0.6),
            p(53.0, 5.7))]
        self.convicts = [place(painted("police_low", lite=True, heading=WEST), q) for q in (
            p(57.6, 1.3), p(57.6, -1.3), p(59.0, 0.0), p(60.4, 1.3), p(60.4, -1.3),
            p(61.6, 0.0))]
        self.slice_figs = [*self.charge_women, *self.regulars, *self.artisans, *self.front,
                           *self.behind, *self.convicts]

    # Shot 8. The invisible charge (s10.036)
    def charge(self) -> None:
        soldier = self.front[2]                   # the front Soldier on the line y = 3.0
        strip = self.sight(soldier, world=[f for f in self.slice_figs if f is not soldier],
                           fog=FOG_STREET, label="a Soldier's view")
        aside = lambda f: f.turn_to(NORTH if f.centroid()[1] > 0 else SOUTH)  # noqa: E731
        # the strip shows the Women's approach, dim points in the fog, and the Artisans
        # opening their ranks before him; it goes on "also opened their ranks", 1.7 u before
        # the Women arrive: closer, the Women on the neighboring lines, seen side on, show
        # their bright fronts in his view (from about 190.4 s in the draft), which the book's
        # "invisibly" forbids
        self.line("s10.036",
                  m.AnimationGroup(self.zoom(40.0, p(42, 0), run_time=4.5),
                                   *(aside(f) for f in self.regulars)),
                  m.AnimationGroup(*(w.walk_to(w.centroid() + 19.0 * m.RIGHT, turn=False,
                                               sway=None, speed=1.3)
                                     for w in self.charge_women)),
                  strip.show(),
                  m.AnimationGroup(*(aside(f) for f in self.artisans)),
                  self.unsight(),
                  cues=("the Regular Classes opening their ranks", "made way for a band of Women",
                        "invisibly and unerringly",
                        "the Artisans, imitating the example of their betters",
                        "also opened their ranks"))

    # Shots 9, 10. The doors sealed; short work (s10.037, s10.038)
    def sealed(self) -> None:
        a = self.assembly
        self.play(a.show(UNION, run_time=FRAME))   # the dots again, from the cut on
        self.remove(*self.slice_figs, *self.set_a)
        self.shot(p(0, 0), 220.0)
        self.line("s10.037", a.seal_entrances(run_time=2.5), cues=("occupied every entrance",))
        self.minutes, self.minutes_group = labeled_counter(0, "minutes", center=False)
        self.add_to_screen(self.minutes_group)
        self.minutes_group.set_opacity(0.0)
        self.line("s10.038",
                  m.AnimationGroup(reveal(self.minutes_group, run_time=0.6),
                                   a.break_up("soldier", fraction=0.1, run_time=3.0)),
                  cues=("The battle, or rather carnage",))

    # Shots 10, 11. The Women's charges; "treachery"; a foe in every other (s10.039 to s10.043)
    def short_work(self) -> None:
        a = self.assembly
        alive = [f for f in self.slice_figs]
        self.play(a.hide(BAND, run_time=FRAME))    # the band's dots out, from the cut on
        self.shot(p(42, 0), 40.0)
        self.add(*(f.restroke() for f in (*self.edge, *alive)))
        charges = list(zip(self.charge_women[:7], self.front[:7]))
        short = self.charge_women[7]               # "almost every": one charge stops short
        self.line("s10.039",
                  m.AnimationGroup(
                      m.LaggedStart(*(m.Succession(
                          w.walk_to(w.centroid() + 0.45 * m.RIGHT, turn=False, sway=None,
                                    speed=fg.HURRY),
                          s.shatter(at=w.centroid() + 0.95 * m.RIGHT, seed=k, sound=False))
                          for k, (w, s) in enumerate(charges)), lag_ratio=0.15),
                      m.Succession(m.Wait(1.6), short.walk_to(short.centroid() + 0.12 * m.RIGHT,
                                                               turn=False, sway=None))),
                  m.AnimationGroup(*(w.walk_to(w.centroid() + 0.7 * m.LEFT, turn=False, sway=None)
                                     for w in self.charge_women)),
                  self.minutes.count_to(6, run_time=1.0, words=self.minutes_group.singular_label),
                  cues=("almost every Woman’s charge was fatal", "extracted their sting uninjured",
                        "ready for a second slaughter"))
        soldiers = [self.front[7], *self.behind]
        rabble = fg.Crowd(soldiers)
        self.line("s10.040", rabble.mill(5.0, reach=1.0, seed=40),
                  cues=("the rabble of the Isosceles",))
        rear = sorted(self.behind, key=lambda s: -s.centroid()[0])[:3]
        self.line("s10.041a",
                  rabble.mill(4.5, reach=1.6, seed=41),
                  m.AnimationGroup(*(s.walk_to(p(56.0, y), speed=fg.HURRY)
                                     for s, y in zip(rear, (1.3, -0.2, -1.4)))),
                  m.AnimationGroup(*(s.eye_to(0.6, run_time=0.3) for s in soldiers)),
                  cues=("Surprised, leader-less", "finding egress cut off",
                        "lost all presence of mind"))
        self.line("s10.041b", m.AnimationGroup(*(s.speak(rings=1) for s in soldiers)))
        # the din after the cry, full in the pause and ducked 12 dB under the lines it runs into
        self.bed("clamor", layer="effects", depth=12, at=self.word_time("treachery", edge="end"))

        def nearest(s: fg.Figure) -> fg.Figure:
            return min((o for o in soldiers if o is not s),
                       key=lambda o: float(np.hypot(*(o.centroid() - s.centroid())[:2])))

        self.line("s10.042", m.AnimationGroup(*(s.face(nearest(s)) for s in soldiers)),
                  cues=("This sealed their fate.",))

        def apart(xy: tuple[fg.Figure, fg.Figure]) -> float:
            return float(np.hypot(*(xy[0].centroid() - xy[1].centroid())[:2]))

        left, duels = list(soldiers), []
        while len(left) >= 2:                  # the nearest pairs fall on each other
            pair = min(((x, y) for i, x in enumerate(left) for y in left[i + 1:]), key=apart)
            if apart(pair) > 3.5:
                break
            duels.append(pair)
            left.remove(pair[0])
            left.remove(pair[1])
        self.line("s10.043",
                  m.LaggedStart(*(x.transfix(y, sound=False) for x, y in duels), lag_ratio=0.1),
                  cues=("Every Isosceles now saw",))
        self.victims = [y for _, y in duels]

    # Shot 12. Seven score thousand (s10.044)
    def seven_score(self) -> None:
        a = self.assembly
        present = [f for f in [*self.slice_figs, *self.edge] if f not in self.victims]
        self.play(a.show(BAND, run_time=FRAME))    # the band's dots back, from the cut on
        self.remove(*present)
        self.shot(p(0, 0), 220.0)
        dead = ul(dg.counter(0, p(0, 0), shot=SCREEN), dy=0.62)
        self.add_to_screen(dead)
        dead.set_opacity(0.0)
        self.line("s10.044",
                  m.AnimationGroup(self.minutes.count_to(30, run_time=3.0),
                                   a.break_up("soldier", fraction=1.0, run_time=3.0)),
                  m.Succession(reveal(dead, run_time=0.3), dead.count_to(140000, run_time=2.0)),
                  cues=("In half an hour", "seven score thousand"), pause=0)
        t = self.word_time("Order", edge="end")
        self.bed_stop("ambience", fade=3, at=t)
        self.bed_stop("ambience2", fade=3, at=t)
        self.sting("shatter", at=t)
        self.beat(2.0, m.FadeOut(self.minutes_group, dead))

    # Shot 13. The purge crosses the map (s10.045, s10.046)
    def purge(self) -> None:
        self.clear_shot()
        self.shot(p(-100, -50), st.CITY)
        self.blocks = world.TOWN.build(world.Town.CITY, detail="blocks")
        self.city = chroma.Populace(world.Town.CITY, 4000, seed=45, painted=True)
        self.add(self.blocks, self.city)
        self.bed("bed_council", gain=-4, fade=4)
        # the purge front: steady and dashed, 3 px, so it reads over the city's blocks
        # (dg.rings' 1.5 px dashed ring at 0.35 could not be seen at CITY)
        self.line("s10.045",
                  sweep_ring(p(0, 0), 1000.0, r0=60.0, run_time=2.5, shot=st.Shot(st.CITY),
                             opacity=0.9, px=3.0, hold=0.7, dashed=True),
                  cues=("push their victory to the uttermost",))
        self.line("s10.046", self.city.decimate("workman", every=10, run_time=2.0),
                  cues=("spared but decimated",))

    # Shot 14. Court Martial, without measurement (s10.047)
    def court_martial(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0.4), st.ROOM)
        militia = [place(painted("tradesman", heading=SOUTH), p(x, 2.2))
                   for x in (-2.4, -1.2, 0.0, 1.2, 2.4)]
        suspect = place(chroma.painted(fg.Irregular.perturbed(3, jitter=0.08, seed=47,
                                                               heading=NORTH)), p(0, 0.2))
        prot = dg.protractor(p(2.0, 0.2), radius=1.25)
        ruler = dg.ruler(p(1.0, -1.1), p(3.0, -1.1))
        self.add(suspect, prot, ruler)

        # the suspect and his two escorts leave together: the three walks, then the three
        # exits at once (the escorts vanished 0.5 s before him when each ran on alone)
        self.line("s10.047",
                  m.LaggedStart(*(f.appear() for f in militia), lag_ratio=0.1),
                  m.Succession(
                      m.AnimationGroup(suspect.walk_to(p(-4.0, 0.2)),
                                       m.Succession(m.Wait(2.8), militia[0].walk_to(p(-3.7, 1.45))),
                                       m.Succession(m.Wait(2.7), militia[1].walk_to(p(-2.6, 1.45)))),
                      m.AnimationGroup(suspect.vanish(), militia[0].vanish(), militia[1].vanish())),
                  m.FadeOut(prot, ruler),
                  cues=("The Militia of the Equilaterals", "destroyed by Court Martial",
                        "without the formality of exact measurement"))

    # Shot 15. A year of visitations; every town purged (s10.048 to s10.049b)
    def visitations(self) -> None:
        self.clear_shot()
        self.shot(p(-436, 124), st.TOWN)
        plan = world.TOWN.build((-528, -238, 228, 174), detail="plan")
        city = self.city
        self.add(plan, city.restroke())
        lots = world.TOWN.lots((-514, 82, -358, 166))
        visited = sorted(lots, key=lambda q: float(q[0]) + 0.35 * float(q[1]))
        rings = [dg.rings(q, count=1, r0=2.0, r1=4.6, run_time=1.4, opacity=0.6, px=2.0)
                 for q in visited]                 # each house inspected in turn
        year = ul(dg.readout("a year", p(0, 0), shot=SCREEN))
        self.add_to_screen(year)                   # it fades before the zoom (s10.049a)
        year.set_opacity(0.0)
        self.line("s10.048", m.LaggedStart(*rings, lag_ratio=0.03, run_time=5.0),
                  reveal(year, run_time=0.6),
                  cues=("inspected in a course of visitations", "upwards of a year"))
        self.line("s10.049a", m.FadeOut(year, run_time=0.8),
                  self.zoom(625.0, p(-100, -50), run_time=4.0),
                  city.sweep_out({"soldier", "workman"}, fraction=0.4, run_time=4.0),
                  cues=("and during that period", "every town, village, and hamlet",
                        "systematically purged"))
        blocks = self.blocks.restroke(st.Shot(625.0))
        self.line("s10.049b",
                  m.AnimationGroup(self.zoom(st.CITY, p(-100, -50), run_time=2.8),
                                   m.FadeOut(plan), m.FadeIn(blocks)),
                  city.gather(p(-520, 160), fraction=0.03, kind="soldier", run_time=3.0),
                  m.AnimationGroup(
                      m.Indicate(blocks.places["school"], scale_factor=1.0, color=st.EDGE),
                      m.Indicate(blocks.places["university"], scale_factor=1.0, color=st.EDGE)),
                  cues=("which had been brought about", "the Tribute of Criminals",
                        "the Schools and University"))

    # Shot 16. The balance restored (s10.050)
    def balance(self) -> None:
        self.clear_shot()
        O = p(0, 0)
        self.shot(O + p(0, 0.4), st.ROOM)
        bars, crown, stack = class_bars(O)
        bars.bars[5].stretch_to_fit_height(6.2, about_edge=m.DOWN)
        crown.move_to(bars.bars[5].get_top() + 0.4 * m.UP)
        quote = cards.quotation("Thus the balance of classes was again restored.",
                                lines=("Thus the balance of classes", "was again restored."))
        quote.move_to(p(-1.6, 3.55))
        self.add(bars, crown, stack)
        self.line("s10.050",
                  m.AnimationGroup(
                      bars.bars[5].animate(run_time=2.0).stretch_to_fit_height(1.8,
                                                                               about_edge=m.DOWN),
                      crown.animate(run_time=2.0).move_to(bars.bars[0].get_top() + 0.4 * m.UP),
                      m.Succession(m.Wait(0.8), m.FadeIn(quote, run_time=0.8))),
                  cues=("Thus the balance of classes",), pause=0)
        self.beat(1.2, m.FadeOut(quote))

    # Shots 17, 18. Color abolished: the drain; words of color forbidden (s10.051, s10.052)
    def drain(self) -> None:
        houses = [world.House(p(-342, -56)), world.House(p(-342, -40), R=6.5),
                  world.House(p(-342, -24))]
        for h in houses:
            h.restroke(st.Shot(55.5))
        self.add(*houses)                          # far off the balance's frame
        self.play(*(chroma.paint_building(h, run_time=FRAME) for h in houses))
        self.clear_shot(*houses)
        self.shot(p(-314, -40), 55.5)              # the Market Place as s10.013b framed it
        talker = place(painted("square", heading=EAST), p(-303.0, -41.0))
        partner = place(painted("tradesman", heading=WEST), p(-301.6, -41.0))
        circle = place(fg.make("priest", heading=SOUTH), p(-297.0, -38.0))
        police = place(painted("police_good", heading=NORTH), p(-299.0, -43.0))
        mix = {"soldier": 3, "workman": 3, "tradesman": 3, "square": 2, "pentagon": 2,
               "hexagon": 1, "woman": 4, "priest": 1}
        crowd = fg.Crowd.random(46, area=(-329.0, -54.5, -287.5, -25.5), mix=mix, seed=51,
                                avoid=[m.Rectangle(width=9.0, height=7.0).move_to(p(-300.0, -40.5))])
        crowd = fg.Crowd([f if f.kind in ("woman", "priest") else chroma.painted(f)
                          for f in crowd.members])
        women = [f for f in crowd.members if f.kind == "woman"]
        self.add(crowd, talker, partner, circle, police)
        self.bed("drain", fade=2, then="bed_gray")
        x0, y0, x1, y1 = self.view_rect()
        painted_things = [crowd, *houses, talker, partner, police]
        self.line("s10.051",
                  m.AnimationGroup(*(w.swaying("tick") for w in women)),
                  m.AnimationGroup(chroma.drain(painted_things, run_time=5.0, top=y1, bottom=y0),
                                   crowd.mill(5.0, reach=0.6, seed=51)),
                  cues=("Needless to say", "henceforth"))
        self.shot(p(-300, -40.5), st.STREET)
        self.line("s10.052",
                  dg.rings(talker, count=1, r1=0.3, run_time=0.4),
                  m.AnimationGroup(circle.speak(),
                                   police.walk_to(talker.centroid() + 0.95 * m.DOWN)),
                  m.AnimationGroup(talker.vanish(), police.vanish()),
                  cues=("the utterance of any word denoting Color", "except by the Circles",
                        "a severe penalty"))

    # Shot 19. The esoteric classes, and one touch of color (s10.053a to s10.054)
    def university(self) -> None:
        self.clear_shot()
        self.shot(p(260, 229.2), st.ROOM)
        uni = world.TOWN.building("university")
        hall_n = uni.hall("N")
        hall_n.shut(run_time=0)
        square = place(fg.character("square", heading=NORTH), p(260.0, 226.0))
        teacher = place(fg.make("priest", heading=EAST), p(258.2, 235.0))
        c = p(260.4, 235.0)
        corners = [c + p(1, 1), c + p(-1, 1), c + p(-1, -1), c + p(1, -1)]
        figure = world.Lines([[*corners, corners[0]], [corners[0], corners[2]],
                              [corners[1], corners[3]]], role="diagram")
        ne = corners[0]
        cobalt = dg.segment(ne, ne + p(np.sqrt(0.5), np.sqrt(0.5)), px=2.0, color=J["cobalt"])
        self.add(uni, square, teacher, figure)
        self.line("s10.053a", square.turn_by(np.pi), cues=("never been privileged to attend",))
        self.line("s10.053b", self.pan(p(260, 234.6), run_time=2.5),
                  m.Create(cobalt, run_time=1.5), teacher.eye_to(1.2),
                  cues=("it is understood", "the sparing use of Color",
                        "the deeper problems of mathematics"))
        self.sting("st_hue", at=self.word_time("sparing use of Color"))
        self.line("s10.054", self.pan(p(260, 229.2), run_time=1.6),
                  dg.rings(hall_n.door(), count=2, r1=0.6, opacity=0.15),
                  cues=("But of this", "speak from hearsay"))

    # Shot 20. Color non-existent (s10.055)
    def non_existent(self) -> None:
        self.clear_shot()
        center = p(-300, 395)                      # the city's north edge: open plain above it
        self.shot(center, st.TOWN)
        rect = (-388, 344, -212, 400)
        plan = world.TOWN.build(rect, detail="plan")
        folk = chroma.Populace(rect, 900, seed=55)   # gray
        quote = cards.quotation("Elsewhere in Flatland, Color is now non-existent.",
                                lines=("Elsewhere in Flatland,", "Color is now non-existent."),
                                shot=st.Shot(st.TOWN))
        quote.move_to(center + p(0, 26.0))
        self.add(plan, folk)
        self.line("s10.055",
                  m.AnimationGroup(m.FadeIn(quote, run_time=0.8),
                                   folk.animate(run_time=3.5).shift(np.array([2.1, 0.0, 0.0]))),
                  cues=("Elsewhere in Flatland",), pause=0)
        self.beat(1.0, m.Succession(m.Wait(0.4), m.FadeOut(quote, run_time=0.6)))

    # Shot 21. A deathbed whisper (s10.056)
    def deathbed(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0.4), st.ROOM)
        room = world.building("chamber", p(0, 0.4), R=3.4)
        chief = place(fg.character("chief_circle", heading=EAST, eye=0.7), p(-0.8, 0.4))
        heir = place(fg.make("priest", heading=WEST), p(0.9, 0.4))
        self.add(room, chief, heir)
        self.line("s10.056", chief.luster_to(0.85),
                  dg.rings(chief, count=1, r1=1.2, opacity=0.2),
                  m.AnimationGroup(heir.eye_to(1.2), chief.eye_to(0.2)),
                  cues=("the Chief Circle for the time being", "on his death-bed",
                        "none but his Successor"))

    # Shot 22. The manufactory (s10.057, s10.058)
    def manufactory(self) -> None:
        self.clear_shot()
        self.shot(p(520, -311.0), st.ROOM)
        mf = world.building("manufactory", p(520, -300), R=8)
        col1 = [place(fg.make("workman", heading=NORTH), p(520, y))
                for y in (-310.6, -311.8, -313.0, -314.2)]
        col2 = [place(fg.make("workman", heading=NORTH), p(520, y))
                for y in (-311.0, -312.2, -313.4, -314.6)]
        year = ul(dg.readout("a year", p(0, 0), shot=SCREEN))
        self.add(mf, *col1)
        self.add_to_screen(year)                   # it fades before the zoom (s10.058)
        year.set_opacity(0.0)

        def go_in(w: fg.Figure, delay: float, speed: float, y: float = -305.7) -> m.Animation:
            return m.Succession(m.Wait(delay), w.walk_to(p(520, y), speed=speed),
                                w.vanish(run_time=0.3))

        self.line("s10.057",
                  m.AnimationGroup(*(go_in(w, 0.2 * k, 1.2) for k, w in enumerate(col1))),
                  reveal(year, run_time=0.6),
                  m.LaggedStart(*(w.appear() for w in col2), lag_ratio=0.15),
                  cues=("One manufactory alone produces it", "annually consumed",
                        "fresh ones introduced"))
        # the fresh column walks through the door to just past the frame's top edge (-307.0)
        # and vanishes there, the last Workman 4.79 s into the line. The frame draws back 0.8 s
        # after "looks back" (4.10 s), once he is gone, and still lands 9.1 s into the line. A
        # zoom begun while he still walked restroked him, which stopped his walk at the top
        # edge (the takeover rule), and the widening frame found him in the door
        self.line("s10.058",
                  m.AnimationGroup(*(go_in(w, 0.1 * k, 2.2, y=-306.3) for k, w in enumerate(col2)),
                                   m.FadeOut(year, run_time=1.0)),
                  m.Succession(m.Wait(0.8), self.zoom(55.5, p(520, -302), run_time=4.2)),
                  cues=("So great is the terror", "looks back"))
