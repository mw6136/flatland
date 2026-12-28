"""§ 12, Of the Doctrine of our Priests (script/s12.md).

Two parts: `S12A` (s12.000 to s12.023) and `S12C` (s12.024 to s12.057); `S12B` is the Part II
title page (film/s12b.py, docs/rulings.md 14).

S12A: the section card; "Attend to your Configuration" running down the cross street; the
heresies struck away from a measured Isosceles; Pantocyclus; his sorting machine (the hospitals,
the State Prison, the Executioner's angle, cut away); a dent in a crowd, a side shrunk, stretched,
and contracted; praise and blame refused, then sliding onto right-angle marks and unequal ticks in
a court; the Magistrate's two phrases mirrored; the sweetmeat defense in the Square's study; Judges
in court and at home; honor running down the generations. The bed is carried into S12C.

S12C: the Constitution frame and the weak point; posterity and a bride's ancestry; measurement
and the invisible Irregularity under the State's lens; the pedigree archive; suitors' lenses
shrinking with rank until the Circle turns to a brighter Woman (the strip, once); barren
marriages; the Chief Circle's seat empty and the frame sagging; the decree and the tablets taken;
two languages; the boy of three crossing a threshold; a weaker grasp; a secret slipping; the
appeal holding on silent women, in silence; black. The end of Part I.

Local helpers stand in for what the library leaves to scene code (docs/library.md § 19):
`Thermometer` and the praise and blame tokens (script LR7, LR14), the wave of the maxim, an
uneven Isosceles, right-angle marks.

Departures from the script follow bible § 8.2 and ruling 7, which allow no cut inside a
sentence. s12.004 runs on into s12.005, so the frame draws back from Pantocyclus over the same
plane to the sorting machine instead of cutting; s12.008 runs on into s12.009, so the street
dissolves into the three panels in the pause between them, the dented Square leaving before the
center Pentagon comes up in its place. The collision's readouts crossfade where the script
transforms them (as S11's do), the Isosceles of s12.004 fades before Pantocyclus comes up, the
court's walls stand at x ±6.6 rather than ±6.8, so the breath keeps them clear of the frame's
edges, and the study's frame is centered on the house, as S16 frames it.

Draft:  python tools/draft.py S12A    (and S12C)
Mix:    python tools/check_mix.py S12A
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import numpy as np
import manimgx as m

from flatland import cards, world
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland.scene import FlatScene
from flatland.sight import FOG_STANDARD
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
CARDINALS = (EAST, NORTH, WEST, SOUTH)


# ── small geometry ──────────────────────────────────────────────────────────────────────


def _wrap(a: float) -> float:
    return float((a + np.pi) % (2 * np.pi) - np.pi)


def _u(a: float) -> np.ndarray:
    return np.array([np.cos(a), np.sin(a), 0.0])


def _unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    n = float(np.linalg.norm(v[:2]))
    return v / n if n > 1e-12 else v


def nearest(heading: float, choices: tuple[float, ...] = CARDINALS) -> float:
    """The direction among `choices` nearest a heading."""
    return min(choices, key=lambda c: abs(_wrap(heading - c)))


def offset(scene: FlatScene, line_id: str, phrase: str | None = None, edge: str = "start") -> float:
    """Seconds from now to a phrase of the part's next line (when it is spoken next)."""
    return scene.predict(line_id, phrase, edge=edge) - float(scene.time)


def held(anim: m.Animation, seconds: float) -> m.Animation:
    """An animation that lasts at least `seconds` without being stretched (a cue stretches
    a shorter animation to its words; a Wait beside it keeps its own timing)."""
    return m.AnimationGroup(anim, m.Wait(max(float(seconds), 1e-3)))


@contextmanager
def built_for(width: float) -> Iterator[st.Shot]:
    """Build mobjects for a frame width that a zoom has not reached yet. Text sizes, stroke
    widths, and dash lengths read `style.shot()` when they are made, and the scene sets it
    only when the zoom's play ends; the shot is set back afterwards, as s13's stir does."""
    before = st.shot().width
    st.set_shot(width)
    try:
        yield st.shot()
    finally:
        st.set_shot(before)


def readout_out(fig: fg.Figure, text: str, *, dist: float = 0.42, index: int = 0,
                shot: st.Shot | None = None) -> m.Mobject:
    """A readout outside a figure's corner, along the line from its centroid."""
    v = fig.vertices()[index]
    return dg.readout(text, v + dist * _unit(v - fig.centroid()), shot=shot)


def right_marks(fig: fg.Figure, *, size: float = 0.12, color=None) -> world.Lines:
    """Right-angle marks at every corner of a figure (small squares in the corners)."""
    V = fig.vertices()
    k = len(V)
    polys = []
    for i in range(k):
        v, a, b = V[i], V[i - 1], V[(i + 1) % k]
        u1, u2 = _unit(a - v), _unit(b - v)
        polys.append([v + size * u1, v + size * (u1 + u2), v + size * u2])
    lines = world.Lines(polys, role="diagram", color=st.EDGE if color is None else color)
    lines.set_z_index(st.Z.OVER)
    return lines


def unequal_marks(V: np.ndarray, *, shot: st.Shot | None = None) -> m.VGroup:
    """One tick on one long side of a triangle, two on the other (apex first)."""
    return m.VGroup(dg.equal_marks([V[0], V[1]], count=1, shot=shot),
                    dg.equal_marks([V[0], V[2]], count=2, shot=shot))


class UnevenIsosceles(fg.Isosceles):
    """An Isosceles drawn with round joints. Its second side shortened (`uneven_isosceles`)
    leaves a base corner of 25° to 31°, where the Isosceles' miter joints drew a glow spike
    a third of a unit past the corner; round joints draw none, and at 3° the apex reads the
    same (ManimGX bevels an Isosceles' apex under about 11.5° anyway)."""

    _joint = m.LineJointType.ROUND


def uneven_isosceles(angle: float, long_a: float, long_b: float, *, heading: float,
                     at: np.ndarray, lite: bool = False) -> fg.Isosceles:
    """An Isosceles of `angle` degrees whose two long sides are `long_a` and `long_b`: drawn
    as an Isosceles (its edge, glow, and eye at the base), its second side shortened."""
    iso = UnevenIsosceles(angle, side=long_a, heading=heading, lite=lite)
    V = iso.vertices()
    new = V.copy()
    new[2] = V[0] + (V[2] - V[0]) * (long_b / long_a)
    iso._move_corners(new)  # an Isosceles still (kind), so its eye stays at its base
    iso.move_to(at)
    return iso


def side_moved(V: np.ndarray, i: int, factor: float) -> np.ndarray:
    """Corners with side i (from corner i to corner i + 1) scaled by `factor` about its
    middle."""
    W = np.array(V, dtype=float)
    a, b = W[i], W[(i + 1) % len(W)]
    mid = (a + b) / 2
    W[i] = mid + (a - mid) * factor
    W[(i + 1) % len(W)] = mid + (b - mid) * factor
    return W


def marks_for(V: np.ndarray, counts: list[int], *, shot: st.Shot | None = None) -> m.VGroup:
    """Equal-side marks with a count per side (side i from corner i to corner i + 1)."""
    k = len(V)
    return m.VGroup(*(dg.equal_marks([V[i], V[(i + 1) % k]], count=c, shot=shot)
                      for i, c in enumerate(counts)))


def arc_through(a: np.ndarray, top: np.ndarray, b: np.ndarray, n: int = 40) -> np.ndarray:
    """Points of the circular arc from a through top to b (top on the perpendicular bisector
    of a and b)."""
    a, top, b = (np.asarray(q, dtype=float) for q in (a, top, b))
    mid = (a + b) / 2
    half = float(np.linalg.norm(b - a)) / 2
    s = float(np.linalg.norm(top - mid))
    r = (half * half + s * s) / (2 * s)
    c = top + (mid - top) / s * r
    t0 = np.arctan2(a[1] - c[1], a[0] - c[0])
    t1 = np.arctan2(b[1] - c[1], b[0] - c[0])
    tm = np.arctan2(top[1] - c[1], top[0] - c[0])
    sweep = _wrap(t1 - t0)
    if np.sign(_wrap(tm - t0)) != np.sign(sweep) or abs(_wrap(tm - t0)) > abs(sweep):
        sweep = sweep - np.sign(sweep) * 2 * np.pi
    ts = t0 + sweep * np.linspace(0.0, 1.0, n)
    return np.column_stack([c[0] + r * np.cos(ts), c[1] + r * np.sin(ts), np.zeros(n)])


def circle_path(center: np.ndarray, r: float, *, px: float = 1.5, color=None,
                opacity: float = 1.0) -> st.StyledPath:
    """A styled circle outline (a lens ring)."""
    path = st.StyledPath()
    path.set_points(m.Circle(radius=r).points + np.asarray(center, dtype=float))
    path.px = px
    path.set_fill(opacity=0)
    path.set_stroke(st.STONE if color is None else color, opacity=opacity)
    path.restroke()
    path.set_z_index(st.Z.OVER)
    return path


def wave_ring(center: np.ndarray, r0: float, r1: float, run_time: float, *,
              opacity: float = 0.25, px: float = 1.5) -> m.Animation:
    """A faint EDGE ring growing at an even speed from r0 to r1 while it fades (the maxim
    running down the street); introduced and removed."""
    c = np.asarray(center, dtype=float)
    base = np.array(m.Circle(radius=1.0).points)
    ring = m.VMobject()
    ring.set_points(c + base * r0)
    ring.set_fill(opacity=0)
    ring.set_stroke(st.EDGE, width=st.shot().sw(px), opacity=opacity)
    ring.set_z_index(st.Z.UNDER)

    def step(mob: m.VMobject, a: float) -> None:
        mob.set_points(c + base * (r0 + (r1 - r0) * a))
        mob.set_stroke(opacity=opacity * (1.0 - a))

    return m.UpdateFromAlphaFunc(ring, step, run_time=run_time, rate_func=m.linear,
                                 introducer=True, remover=True)


def halting(t: float) -> float:
    """A drawing that goes haltingly: three pushes with pauses between them."""
    steps = ((0.0, 0.22, 0.0, 0.35), (0.34, 0.6, 0.35, 0.62), (0.74, 1.0, 0.62, 1.0))
    for t0, t1, y0, y1 in steps:
        if t < t0:
            return y0
        if t <= t1:
            return y0 + (y1 - y0) * m.smooth((t - t0) / (t1 - t0))
    return 1.0


# ── props the library leaves to scene code (docs/library.md § 19) ───────────────────────


class Thermometer(world.Sketch):
    """A drawn thermometer (script LR7): a `STONE` tube with a round bulb at its south end and
    five small ticks, an `EDGE` column from the bulb to `value` of the height. `to(value)`
    moves the column (one tween)."""

    def __init__(self, at: np.ndarray, *, height: float = 1.6, value: float = 0.6) -> None:
        super().__init__()
        c = np.asarray(at, dtype=float)
        h = float(height)
        rb, tw = 0.065 * h, 0.024 * h
        self.bulb_c = c + p(0.0, -h / 2 + rb)
        y_join = float(self.bulb_c[1]) + np.sqrt(rb * rb - tw * tw)
        y_top = float(c[1]) + h / 2 - tw
        a0 = np.arcsin(tw / rb)
        bulb = [self.bulb_c + rb * _u(np.pi / 2 + a0 + t * (2 * np.pi - 2 * a0))
                for t in np.linspace(0.0, 1.0, 40)]
        cap = [p(c[0], y_top) + tw * _u(t) for t in np.linspace(0.0, np.pi, 12)]
        outline = [p(c[0] - tw, y_top), *bulb, p(c[0] + tw, y_top), *cap]
        tube = st.polyline(outline, px=1.5, color=st.STONE)
        self.y0, self.y1 = y_join, y_top
        ticks = m.VGroup(*(st.polyline([p(c[0] + tw, y), p(c[0] + tw + 0.06 * h, y)], px=1.5,
                                       color=st.STONE)
                           for y in np.linspace(y_join + 0.18 * (y_top - y_join), y_top, 5)))
        dot = m.Circle(radius=0.62 * rb).move_to(self.bulb_c)
        dot.set_fill(st.EDGE, opacity=0.85).set_stroke(width=0, opacity=0)
        self.value = float(value)
        self.column = st.polyline([self.bulb_c, self._top(self.value)], px=2.5, color=st.EDGE)
        self.add(tube, ticks, dot, self.column)
        self.set_z_index(st.Z.OVER)

    def _top(self, value: float) -> np.ndarray:
        return p(self.bulb_c[0], self.y0 + float(value) * (self.y1 - self.y0))

    def to(self, value: float, *, run_time: float = 1.0) -> m.Animation:
        """The column rises or falls to `value` of the height (a tween of the whole
        thermometer, so a FadeIn of it earlier in the same play still brings it in)."""
        self.value = float(value)
        ends = [self.bulb_c.copy(), self._top(value)]

        def put(t: Thermometer) -> Thermometer:
            t.submobjects[3].set_points_as_corners(ends)
            return t

        return self.animate(put, run_time=run_time)


class PraiseToken(world.Sketch):
    """Praise as a thing that can be sent (script LR14): an `EDGE` ring (1.5 px) with the
    people's glow at half strength."""

    def __init__(self, at: np.ndarray, *, radius: float = 0.22) -> None:
        super().__init__()
        body = m.VMobject()
        body.set_points(m.Circle(radius=radius).points + np.asarray(at, dtype=float))
        body.set_fill(opacity=0)
        body.joint_type = m.LineJointType.ROUND
        auras = world.Sketch(*(body.copy() for _ in range(2)))
        self.add(auras, body)
        self.restroke()
        self.set_z_index(st.Z.OVER)

    def restroke(self, shot: st.Shot | None = None) -> PraiseToken:
        s = st.shot() if shot is None else shot
        auras, body = self.submobjects
        bands = [(w, 0.5 * a) for w, a in st.glow_layers("people", shot=s)]
        if bands:
            inner, pairs = st.glow_bands(bands, 2)
        else:
            inner, pairs = (0.0, 0.0), [((0.0, 0.0), (0.0, 0.0))] * 2
        body.set_stroke(st.EDGE, width=s.sw(1.5), opacity=1.0, family=False)
        body.set_stroke(st.EDGE, width=inner[0], opacity=inner[1], background=True, family=False)
        for aura, (back, front) in zip(auras.submobjects, pairs):
            aura.set_stroke(st.EDGE, width=front[0], opacity=front[1], family=False)
            aura.set_stroke(st.EDGE, width=back[0], opacity=back[1], background=True, family=False)
        return self


def blame_token(at: np.ndarray, *, radius: float = 0.22) -> m.VGroup:
    """Blame as a thing that can be sent (script LR14): a soft `STONE` disc, 0.35 at its
    middle, feathered by three concentric fills, no glow."""
    discs = m.VGroup()
    for k in (1.0, 0.72, 0.45):
        d = m.Circle(radius=radius * k).move_to(np.asarray(at, dtype=float))
        d.set_fill(st.STONE, opacity=0.12).set_stroke(width=0, opacity=0)
        discs.add(d)
    discs.set_z_index(st.Z.OVER)
    return discs


def sweets_box(at: np.ndarray, *, seed: int = 12) -> m.VGroup:
    """The choicest sweetmeats: an open-topped `STONE` box 0.35 × 0.22 u (its north side
    open, the script's "open-topped") with seven bright dots."""
    c = np.asarray(at, dtype=float)
    w, h = 0.175, 0.11
    box = world.Lines([[c + p(-w, h), c + p(-w, -h), c + p(w, -h), c + p(w, h)]],
                      role="partition")
    rng = np.random.default_rng(seed)
    dots = m.VGroup()
    spots: list[np.ndarray] = []
    while len(spots) < 7:
        q = c + p(rng.uniform(-0.13, 0.13), rng.uniform(-0.07, 0.07))
        if all(np.linalg.norm(q - s) > 0.06 for s in spots):
            spots.append(q)
    for q in spots:
        dots.add(m.Dot(q, radius=0.025, color=st.EDGE).set_opacity(0.8))
    g = world.Sketch(box, dots)
    g.box, g.dots = box, dots
    g.set_z_index(st.Z.OVER)
    return g


def pulse_dots(box: m.VGroup, *, gain: float = 1.3, run_time: float = 0.8) -> m.Animation:
    """The sweetmeats glint: each dot swells about its own center toward `EYE` and back (a
    tween of the whole box, so a FadeIn of the box earlier in the same play still brings it
    in)."""

    def swell(g: m.VGroup) -> m.VGroup:
        for d in g.submobjects[1].submobjects:
            d.scale(gain, about_point=d.get_center())
            d.set_fill(st.EYE, opacity=1.0)
        return g

    return box.animate(swell, rate_func=m.there_and_back, run_time=run_time)


def ring_of_places(centers: list[np.ndarray], r: float = 0.32) -> list[m.Mobject]:
    """Dashed child places (the hypothetical style, bible § 1.4)."""
    return [dg.dashed_circle(c, r) for c in centers]


# ── S12A ────────────────────────────────────────────────────────────────────────────────

STREET_Y = 80.0
SQUARE_AT = p(-556.0, 78.6)
CIRCLE_AT = p(-570.5, 80.0)


def _street_people(seed: int = 1212) -> list[tuple[str, np.ndarray, float]]:
    """The 26 figures of the cross street: (kind, center, heading), 18 inside the first frame
    and 8 just beyond its east edge; Women on the north half of the way."""
    rng = np.random.default_rng(seed)
    inside = (["woman"] * 4 + ["soldier"] * 4 + ["workman"] * 3 + ["tradesman"] * 3
              + ["square"] * 2 + ["pentagon"] + ["hexagon"])
    beyond = ["woman"] * 2 + ["soldier", "workman", "tradesman", "tradesman", "square", "pentagon"]
    placed: list[tuple[np.ndarray, float]] = [(SQUARE_AT, 0.55), (CIRCLE_AT, 0.6)]
    out = []
    for group, (x0, x1) in ((inside, (-568.0, -543.2)), (beyond, (-541.4, -538.2))):
        for kind in group:
            r = 0.7 if kind in ("soldier", "workman") else 0.55
            for _ in range(2000):
                if kind == "woman":
                    q = p(rng.uniform(x0, x1), rng.uniform(80.7, 83.5))
                else:
                    q = p(rng.uniform(x0, x1), rng.uniform(76.3, 84.4))
                if all(np.linalg.norm(q - c) > r + rc + 0.25 for c, rc in placed):
                    break
            placed.append((q, r))
            base = float(rng.choice([EAST, WEST])) if kind == "woman" else float(rng.choice(CARDINALS))
            off = float(rng.choice([-1.0, 1.0]) * rng.uniform(12.0, 30.0)) * DEG
            out.append((kind, q, base + off))
    return out


class S12A(FlatScene):
    """¶ 1 to ¶ 6: the maxim in the street; the heresies; Pantocyclus and his sorting machine;
    bodies going wrong; praise and blame; the court; the sweetmeat defense; Judges at home;
    the reversed Commandment."""

    section = "s12"
    start_width = st.STREET
    start_center = (-557.0, 80.0)

    def construct(self) -> None:
        self.part_open()  # card_flat, the § 12 card, the title read
        self.shot_maxim()
        panto = self.shot_heresies()
        self.shot_machine(panto)
        street, focus = self.shot_collision()
        self.shot_panels(street, focus)
        self.shot_praise()
        self.shot_court()
        self.shot_study()
        self.shot_judges()
        self.shot_generations()
        self.part_close()  # to the ground; the bed is carried into S12C

    # Shot 1 ─ the maxim (s12.001a to s12.002) ──────────────────────────────────────────
    def shot_maxim(self) -> None:
        town = world.TOWN.build((-600, 64, -516, 96), detail="plan")
        people = []
        for kind, q, h in _street_people():
            people.append(fg.make(kind, heading=h, lite=True).move_to(q))
        women = [f for f in people if isinstance(f, fg.Woman)]
        square = fg.character("square", heading=NORTH + 20 * DEG).move_to(SQUARE_AT)
        circle = fg.make("priest", heading=EAST).move_to(CIRCLE_AT)
        crowd = fg.Crowd([*people, square])
        everyone = crowd.members
        # 0.5 s from the card to the street: the town and the crowd fade in over the ground
        self.beat(0.5, m.FadeIn(town, run_time=0.5), *(w.swaying("tick") for w in women),
                  *(f.appear(run_time=0.5) for f in [*everyone, circle]))

        self.bed("bed_circles")
        self.line("s12.001a", crowd.mill(5.2, reach=0.4, seed=12), circle.luster_to(1.2),
                  cues=("As to the doctrine of the Circles", "a single maxim"))

        # the wave runs east from the Circle at 14 u/s (script: 10; faster, so the line holds
        # less than a second past its words); each figure squares itself as it passes
        c0 = circle.centroid()
        turns = []
        for f in everyone:
            choices = (EAST, WEST) if isinstance(f, fg.Woman) else CARDINALS
            d = float(np.linalg.norm((f.centroid() - c0)[:2]))
            turns.append(m.Succession(m.Wait(d / 14.0),
                                      m.AnimationGroup(f.turn_to(nearest(f.heading, choices)),
                                                       f.eye_to(1.15))))
        self.line("s12.001b", m.AnimationGroup(wave_ring(c0, 0.6, 33.0, 2.35), *turns),
                  cues=("Attend to your Configuration",), speaker=circle)

        # all turn to the Circle, nearest first; the eyes lower once each has turned
        by_distance = sorted(everyone, key=lambda f: float(np.linalg.norm((f.centroid() - c0)[:2])))
        faces = [f.face(circle) for f in by_distance]
        lag = 0.03
        starts, t = [], 0.0
        for a in faces:
            starts.append(t)
            t += float(a.run_time) * lag
        ends = [s + float(a.run_time) for s, a in zip(starts, faces)]
        t2 = offset(self, "s12.002", "the Configuration of the Circles")
        t3 = offset(self, "s12.002", "all other objects are subordinated")
        t3_end = offset(self, "s12.002", "all other objects are subordinated", "end")
        lowers = [m.Succession(m.Wait(max(0.0, t2 + e + 0.05 - t3)), f.eye_to(0.9))
                  for f, e in zip(by_distance, ends)]
        self.line("s12.002", self.zoom(40.0, p(-557.0, 80.0), run_time=3.0),
                  m.LaggedStart(*faces, lag_ratio=lag),
                  held(m.AnimationGroup(*lowers, circle.luster_to(1.3)), t3_end - t3),
                  cues=("individual and collective Configuration",
                        "the Configuration of the Circles", "all other objects are subordinated"))

    # Shot 2 ─ the heresies suppressed (s12.003) ───────────────────────────────────────────
    def shot_heresies(self) -> fg.Figure:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        iso = fg.Isosceles(10.0, heading=NORTH).move_to(p(0, -0.6))
        V = iso.vertices()
        apex = V[0]
        # the readout up and right of the apex, between the north arrow's head (0.24 u above
        # the apex) and the north-east arrow, 0.2 u clear of each
        angle_group = m.VGroup(dg.angle_mark(apex, V[1], V[2], radius=0.5),
                               dg.readout("10°", apex + p(0.52, 0.46)))
        c = iso.centroid()
        arrows, captions = [], []
        for word, deg in zip(("will", "effort", "training", "encouragement", "praise"),
                             (180, 135, 90, 45, 0)):
            u = _u(deg * DEG)
            tail = c + 3.2 * u
            arrows.append(dg.arrow(tail, c + 0.9 * u, dashed=True))
            t = st.text(word, 36, italic=True, color=st.STONE)
            reach = 0.5 * (abs(u[0]) * t.width + abs(u[1]) * t.height)
            t.move_to(tail + u * (0.18 + reach))
            captions.append(t)

        def show(k: int) -> m.Animation:
            return m.AnimationGroup(m.GrowArrow(arrows[k]), m.FadeIn(captions[k]))

        self.line("s12.003",
                  m.AnimationGroup(iso.appear(), m.FadeIn(angle_group)),
                  show(0), show(1), show(2), show(3), show(4),
                  m.AnimationGroup(m.FadeOut(*arrows, *captions),
                                   m.Indicate(angle_group, scale_factor=1.0, color=st.EDGE)),
                  cues=("It is the merit of the Circles", "will", "effort", "training",
                        "encouragement", "praise", "anything else but Configuration"))

        # Shot 3 ─ Pantocyclus (s12.004), no cut
        panto = fg.character("pantocyclus").move_to(p(0, 0.6))
        rng = np.random.default_rng(1210)
        frags, drifts = [], []
        center = p(0, 0.6)
        for _ in range(40):
            a = rng.uniform(0, 2 * np.pi)
            k = rng.uniform(0.0, 1.0)
            q = center + p((2.5 + 0.9 * k) * np.cos(a), (2.0 + 0.7 * k) * np.sin(a))
            L = rng.uniform(0.2, 0.5)
            b = rng.uniform(0, np.pi)
            frag = dg.segment(q - 0.5 * L * _u(b), q + 0.5 * L * _u(b))
            frags.append(frag)
            drifts.append(0.35 * _unit(q - center))
        fragments = m.VGroup(*frags)
        # the Isosceles and his "10°" go before Pantocyclus comes up where he stood (faded
        # together, as the script has them, the readout lay across Pantocyclus's east rim and
        # the apex touched his south rim for about a second)
        self.line("s12.004",
                  m.Succession(m.FadeOut(iso, angle_group, run_time=0.5), panto.appear()),
                  m.Succession(m.FadeIn(fragments, run_time=0.8),
                               m.AnimationGroup(*(m.FadeOut(f, shift=d, run_time=1.6)
                                                  for f, d in zip(frags, drifts)))),
                  self.quote("Configuration makes the man", at=p(0, -2.4)),
                  cues=("It was Pantocyclus", "the queller of the Color Revolt",
                        "Configuration makes the man"))
        return panto

    # Shot 4 ─ the sorting machine (s12.005 to s12.007) ────────────────────────────────────
    def shot_machine(self, panto: fg.Figure) -> None:
        # No cut here, though the script has one, because s12.004 to s12.007 are one sentence
        # of the book (bible § 8.2, ruling 7). On s12.005's first words Pantocyclus fades and
        # the frame draws back over the same plane (ROOM to STREET on the same center, ×2.1 in
        # 1.5 s), while the machine draws itself around where he stood, once he has gone (its
        # east route runs under him). The quotation's own fade-out, 1 s after s12.004, plays
        # meanwhile.
        draw_back = self.zoom(st.STREET, p(0, 0), run_time=1.5)
        # the machine, its labels, and the Isosceles are built for the STREET frame the zoom
        # ends on (text sizes, strokes, dashes); the zoom restrokes them as they come in
        with built_for(st.STREET):
            gauge = p(-4.0, 0.0)
            entry = st.dashed(p(-14.0, 0), p(-5.2, 0))
            calipers = []
            for a, b in ((p(-4.8, 0.9), p(-3.2, 0.9)), (p(-3.2, -0.9), p(-4.8, -0.9))):
                ruler = dg.ruler(a, b)
                calipers.append(ruler.submobjects[0])  # the jaw and its ticks only
            gauge_marks = m.VGroup(*calipers)

            # the Isosceles Hospital, north, entered by its south-west side, left by its north-east
            hc = p(-1.0, 5.2)
            iso_hosp = world.building("hospital", hc, R=2.4, interior=False,
                                      doors=[218.57 * DEG, 64.29 * DEG], door_width=1.3)
            sw_door, ne_door = iso_hosp.door(0), iso_hosp.door(1)
            route_n = st.dashed(p(-4.0, 0.9), sw_door)
            exit_n = st.dashed(ne_door, hc + 4.6 * _u(64.29 * DEG))  # on past the frame's top
            label_iso = st.text("Isosceles Hospital", 32, smallcaps=True, color=st.STONE)
            label_iso.move_to(p(-3.7 - label_iso.width / 2, 5.9))

            # the Regular Hospitals, in a row on the way east (doors west and east, A also
            # north-east)
            ca, cb = p(2.4, -0.381), p(7.6, -0.381)
            reg_a = world.building("hospital", ca, R=1.9, interior=False,
                                   doors=[167.14 * DEG, 12.86 * DEG, 64.29 * DEG], door_width=1.3)
            reg_b = world.building("hospital", cb, R=1.9, interior=False,
                                   doors=[167.14 * DEG, 12.86 * DEG], door_width=1.3)
            route_e = m.VGroup(st.dashed(p(-3.2, 0), reg_a.door(0)),
                               st.dashed(reg_a.door(1), reg_b.door(0)))
            exits_e = m.VGroup(st.dashed(reg_b.door(1), p(14.6, 0.0)),
                               st.dashed(reg_a.door(2), ca + 4.6 * _u(64.29 * DEG)))
            label_reg = st.text("Regular Hospitals", 32, smallcaps=True, color=st.STONE)
            label_reg.move_to(p(5.0, -3.1))

            # the State Prison (its door in the west side) and the State Executioner's angle
            prison = world.building("prison", p(0.4, -5.0), R=2.4, door_side="W", door_width=1.3)
            route_se = st.dashed(p(-4.0, -0.9), prison.door(0))
            route_s = st.dashed(p(-4.0, -0.9), p(-4.0, -4.0))
            vx = p(-4.0, -6.6)
            angle = world.Lines([[vx + 2.4 * _u(NORTH + 6 * DEG), vx,
                                  vx + 2.4 * _u(NORTH - 6 * DEG)]], role="wall")
            label_prison = st.text("State Prison", 32, smallcaps=True, color=st.STONE)
            label_prison.move_to(p(0.4, -7.0))
            label_exec = st.text("State Executioner", 32, smallcaps=True, color=st.STONE)
            label_exec.move_to(p(-5.2 - label_exec.width / 2, -5.5))
            machine = m.VGroup(entry, gauge_marks, route_n, exit_n, iso_hosp, route_e, exits_e,
                               reg_a, reg_b, route_se, route_s, prison, angle)
            labels = (label_iso, label_reg, label_prison, label_exec)

            # s12.005: an Isosceles with two uneven sides enters and stops in the gauge
            uneven = uneven_isosceles(3.0, 1.00, 0.90, heading=EAST, at=p(-12.0, 0))
            V = uneven.vertices() + (gauge - uneven.centroid())
            marks = unequal_marks(V)
            t_wrong = offset(self, "s12.005", "you will assuredly go wrong")
            t_arrive = offset(self, "s12.005", "you are born an Isosceles with two uneven sides")
            walk_in = uneven.walk_to(gauge, speed=fg.HURRY)
            wait_marks = max(0.9, t_arrive + float(walk_in.run_time) + 0.2 - t_wrong)
            # the walk out of the gauge is planned (its run time) from the gauge, where it begins
            start = uneven.centroid()
            uneven.move_to(gauge)
            walk_out = uneven.walk([p(-4.0, 0.9), sw_door, hc], speed=fg.HURRY)
            uneven.move_to(start)
        # the labels come up once the quotation has gone (its fade-out ends 1.15 s into the
        # line's play), so the two texts are never seen together
        self.line("s12.005",
                  m.AnimationGroup(draw_back, panto.vanish(run_time=0.5),
                                   m.Succession(m.Wait(0.5),
                                                m.Create(machine, lag_ratio=0.05, run_time=1.5)),
                                   m.Succession(m.Wait(1.1), m.AnimationGroup(
                                       *(m.FadeIn(t, run_time=1.2) for t in labels)))),
                  m.AnimationGroup(uneven.appear(), walk_in),
                  m.Succession(m.Wait(wait_marks), m.FadeIn(marks)),
                  m.AnimationGroup(m.FadeOut(marks, run_time=0.4), walk_out),
                  m.Indicate(label_iso, scale_factor=1.0, color=st.EDGE),
                  cues=("that if, for example", "you are born an Isosceles with two uneven sides",
                        "you will assuredly go wrong", "unless you have them made even",
                        "the Isosceles Hospital"))

        # s12.006: made even, he leaves by the far side and walks out of the picture (stopped
        # at 2.76 u, he stood on the frame's top edge for the rest of the shot); three
        # Irregulars go east to be cured
        fixed = fg.Isosceles(3.0, heading=64.29 * DEG).move_to(hc)
        out_n = hc + 4.9 * _u(64.29 * DEG)
        irregulars = [fg.Irregular.perturbed(n, seed=s, heading=EAST).move_to(p(x, 0))
                      for n, s, x in ((3, 21, -3.0), (4, 22, -4.3), (6, 23, -5.6))]
        spots = [p(7.6, 0), p(2.95, 0), p(1.75, 0)]           # B; A deep; A near
        exits = [(cb + 2.35 * _u(12.86 * DEG), EAST),
                 (ca + 2.35 * _u(12.86 * DEG), EAST),
                 (ca + 2.40 * _u(64.29 * DEG), 64.29 * DEG)]
        cured = [fg.Regular(n, heading=h).move_to(q) for n, (q, h) in zip((3, 4, 6), exits)]
        self.line("s12.006",
                  m.Succession(m.ReplacementTransform(uneven, fixed),
                               fixed.walk_to(out_n, speed=fg.HURRY)),
                  m.LaggedStart(*(f.appear() for f in irregulars), lag_ratio=0.3),
                  m.AnimationGroup(m.Indicate(gauge_marks, scale_factor=1.0, color=st.EDGE),
                                   *(f.walk_to(q, speed=fg.HURRY) for f, q in zip(irregulars, spots))),
                  m.Indicate(label_reg, scale_factor=1.0, color=st.EDGE),
                  m.Succession(m.Wait(0.8),
                               m.AnimationGroup(*(m.ReplacementTransform(f, g)
                                                  for f, g in zip(irregulars, cured)))),
                  cues=("similarly", "a Triangle, or Square, or even a Polygon",
                        "born with any Irregularity", "the Regular Hospitals",
                        "your disease cured"))
        self.remove(fixed)  # out of the picture since the middle of the line

        # s12.007: the uncured go to the State Prison and toward the angle; cut before contact
        uncured = [fg.Irregular.perturbed(5, seed=24, heading=SOUTH).move_to(gauge),
                   fg.Irregular.perturbed(4, seed=25, heading=EAST).move_to(p(-5.4, 0))]
        door = prison.door(0)
        inside = door + 0.85 * _unit(prison.center - door)
        self.line("s12.007",
                  m.AnimationGroup(*(f.appear() for f in uncured)),
                  m.Succession(uncured[0].walk([p(-4.0, -0.9), door, inside], speed=fg.HURRY),
                               prison.shut(0, run_time=0.3)),
                  uncured[1].walk([gauge, p(-4.0, -2.3)], speed=fg.HURRY),
                  cues=("otherwise", "the State Prison", "by the angle of the State Executioner"))

    # Shot 5 ─ a collision in a crowd (s12.008) ─────────────────────────────────────────────
    def shot_collision(self) -> tuple[list[m.Mobject], list[m.Mobject]]:
        self.clear_shot()
        self.shot(p(-549, 60), st.ROOM)
        town = world.TOWN.build((-566, 50, -532, 70), detail="plan")
        square = fg.make("square", heading=NORTH).move_to(p(-549.0, 59.6))
        tradesman = fg.make("tradesman", heading=SOUTH).move_to(p(-549.2, 61.9))
        keep_clear = [m.Rectangle(width=3.2, height=2.7).move_to(p(-549.05, 59.65)),
                      m.Rectangle(width=1.4, height=2.4).move_to(p(-549.15, 61.6))]
        crowd = fg.Crowd.random(14, area=(-553.2, 56.4, -544.8, 63.6), seed=31, avoid=keep_clear)
        self.add(town, square, tradesman, crowd)
        women = [f for f in crowd.members if isinstance(f, fg.Woman)]
        if women:  # Women in the street sway (ruling 1); begun before the milling walks
            self.play(*(w.swaying("tick") for w in women), run_time=1 / 30)

        V = square.vertices()                  # N, W, S, E (counterclockwise from the front)
        arcs = m.VGroup(*(dg.angle_mark(V[i], V[i - 1], V[(i + 1) % 4], radius=0.16)
                          for i in range(4)))
        spots = (p(-0.62, 0.12), p(-0.42, 0), p(0, -0.42), p(0.42, 0))  # N to the left: his way

        def corner_nums(W: np.ndarray, texts: tuple[str, ...]) -> m.VGroup:
            return m.VGroup(*(dg.readout(t, W[i] + spots[i]) for i, t in enumerate(texts)))

        nums = corner_nums(V, ("90°",) * 4)
        dented = V.copy()
        dented[0] = V[0] + p(0, -0.05)
        arcs2 = m.VGroup(*(dg.angle_mark(dented[i], dented[i - 1], dented[(i + 1) % 4], radius=0.16)
                           for i in range(4)))
        nums2 = corner_nums(dented, ("96°", "87°", "90°", "87°"))
        corner_marks = m.VGroup(arcs, nums)
        # the arcs bend with the dent; the readouts that change crossfade in place, and the
        # south "90°", which does not, stays as it is (the script's Transform of the whole
        # group blended the glyphs, so that "90°" melted through a half-formed "9?°" and read
        # "37°" for four frames; S11's readouts crossfade for the same reason)
        was = [nums[i] for i in (0, 1, 3)]
        now = [nums2[i] for i in (0, 1, 3)]
        contact = p(-549.0, 60.1 + 0.5)        # his front vertex onto the Square's north corner
        t_cause = offset(self, "s12.008", "caused perhaps")
        t_hit = offset(self, "s12.008", "some collision in a crowd")
        approach = tradesman.walk_to(contact)
        wait = max(0.0, t_hit - t_cause - float(approach.run_time))
        home, heading = tradesman.centroid(), tradesman.heading
        tradesman.move_to(contact)  # the backing off is planned from where it begins
        back = tradesman.walk_to(home, turn=False)
        tradesman.move_to(home)
        self.line("s12.008",
                  crowd.mill(9.0, reach=0.5, seed=31),
                  m.FadeIn(corner_marks),
                  m.Succession(m.Wait(wait), approach),
                  m.Succession(m.AnimationGroup(square.reshape(dented, run_time=0.3),
                                                m.ReplacementTransform(arcs, arcs2, run_time=0.3),
                                                m.FadeOut(*was, run_time=0.3),
                                                m.FadeIn(*now, run_time=0.3)),
                               back),
                  cues=("All faults or defects", "some deviation from perfect Regularity",
                        "caused perhaps", "some collision in a crowd"),
                  pause=0)  # its pause is the dissolve into shot 6 (shot_panels)
        # the street, and apart from it the focus that stands where the center panel will be
        return [town, crowd], [square, tradesman, arcs2, nums[2], *now]

    # Shot 6 ─ exercise and temperature (s12.009) ──────────────────────────────────────────
    def shot_panels(self, street: list[m.Mobject], focus: list[m.Mobject]) -> None:
        # No cut here, though the script has one, because s12.008 and s12.009 are one
        # sentence of the book (bible § 8.2, ruling 7). The street dissolves into the three
        # panels in s12.008's pause (the line file's 0.45 s) within the same frame, the panels
        # laid out about shot 5's center on the ground the town and the crowd leave as they
        # fade.
        o = p(-549.0, 60.0)
        rules = m.VGroup(*(dg.segment(o + p(x, -3.4), o + p(x, 3.4)).set_stroke(opacity=0.5)
                           for x in (-2.4, 2.4)))
        left = fg.make("pentagon", heading=NORTH).move_to(o + p(-4.7, 0.2))
        center = fg.make("pentagon", heading=NORTH).move_to(o + p(0, 0.2))
        right = fg.make("pentagon", heading=NORTH).move_to(o + p(4.2, 0.2))
        thermo = Thermometer(o + p(5.9, 0.2), height=1.8, value=0.7)
        marks_l, marks_c, marks_r = (marks_for(f.vertices(), [2] * 5) for f in (left, center, right))
        gap = next(float(ln.pause) for ln in self.part_lines if ln.id == "s12.008")
        # The center Pentagon stands on the dented Square's place. The focus (the Square, the
        # Tradesman, the angle marks, and the readouts) therefore fades in the pause's first
        # half and the center Pentagon with its marks comes up in the second, so the two never
        # show together and no readout crosses its outline (crossfaded over the whole pause,
        # the Pentagon rose across the Square with "96°" over its side). The rest of the street
        # and of the panels still crossfades over the whole pause.
        half = 0.5 * gap
        self.beat(gap, m.FadeOut(*street, run_time=gap), m.FadeOut(*focus, run_time=half),
                  m.FadeIn(rules, thermo, marks_l, marks_r, run_time=gap),
                  *(f.appear(run_time=gap) for f in (left, right)),
                  m.Succession(m.Wait(half), m.AnimationGroup(center.appear(run_time=half),
                                                              m.FadeIn(marks_c, run_time=half))),
                  breathe=False)
        self.clear_shot(rules, left, center, right, thermo, marks_l, marks_c, marks_r)
        # the idle Pentagon's west side (corners 1 to 2) shrinks by 8 %
        shrunk = side_moved(left.vertices(), 1, 0.92)
        left_marks2 = marks_for(shrunk, [2, 1, 2, 2, 2])
        # the busy one walks a brisk circuit and one side (the south, corners 2 to 3) stretches
        circuit = [o + q for q in (p(0, 0.8), p(0.8, 0.8), p(0.8, -0.4), p(0, -0.4), p(0, 0.2))]
        stretched = side_moved(center.vertices(), 2, 1.08)
        center_marks2 = marks_for(stretched, [2, 2, 1, 2, 2])
        # the right one's east side (corners 3 to 4, facing the thermometer) contracts in the cold
        contracted = side_moved(right.vertices(), 3, 0.92)
        right_marks2 = marks_for(contracted, [2, 2, 2, 1, 2])
        a, b = contracted[3], contracted[4]
        self.line("s12.009",
                  m.AnimationGroup(left.reshape(shrunk, run_time=0.8),
                                   m.ReplacementTransform(marks_l, left_marks2, run_time=0.8)),
                  m.Succession(m.FadeOut(marks_c, run_time=0.3),
                               center.walk(circuit, speed=fg.HURRY),
                               center.reshape(stretched, run_time=0.6),
                               m.FadeIn(center_marks2, run_time=0.4)),
                  thermo.to(0.15, run_time=1.0),
                  m.AnimationGroup(right.reshape(contracted, run_time=0.6),
                                   m.ReplacementTransform(marks_r, right_marks2, run_time=0.6)),
                  m.ShowPassingFlash(dg.segment(a, b, px=3.0, color=st.EYE), time_width=0.6,
                                     run_time=1.0),
                  cues=("neglect to take exercise", "taking too much of it",
                        "a sudden change of temperature", "shrinkage or expansion",
                        "too susceptible part of the frame"))

    # Shot 7 ─ neither praise nor blame (s12.010) ──────────────────────────────────────────
    def shot_praise(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        panto = fg.character("pantocyclus").move_to(p(0, 1.6))
        square = fg.make("square", heading=NORTH).move_to(p(-3.2, -1.0))
        iso = uneven_isosceles(3.0, 1.00, 0.90, heading=NORTH, at=p(3.2, -1.0))
        praise = PraiseToken(p(-3.2, 0.2))
        blame = blame_token(p(3.2, 0.2))
        self.line("s12.010",
                  m.AnimationGroup(panto.appear(), square.appear(), iso.appear()),
                  m.AnimationGroup(m.FadeIn(praise), m.FadeIn(blame)),
                  m.AnimationGroup(m.FadeOut(praise, scale=0.4), m.FadeOut(blame, scale=0.4)),
                  cues=("that illustrious Philosopher", "neither good conduct nor bad conduct",
                        "for either praise or blame"))

    # Shot 8 ─ the court (s12.011 to s12.014b) ─────────────────────────────────────────────
    def shot_court(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0.2), st.ROOM)
        # the walls at x ±6.6, as shot_judges' are; at the script's ±6.8 they stood 0.31 u
        # (42 px at 1080p) inside the frame's edges, and the breath (up to 1.5 % of the width
        # off center and 1.5 % in) brought the west wall within 5 px of the left edge. The
        # phrases of s12.014 still cross no wall.
        walls = world.Lines([[p(-0.6, -3.0), p(-6.6, -3.0), p(-6.6, 3.6), p(6.6, 3.6), p(6.6, -3.0),
                              p(0.6, -3.0)]], role="wall")
        bench = world.Lines([arc_through(p(-1.6, 2.2), p(0, 3.45), p(1.6, 2.2))], role="partition")
        judge = fg.make("priest", heading=SOUTH).move_to(p(0, 2.75))
        advocate = fg.make("square", heading=NORTH).move_to(p(-2.4, -0.8))
        client = fg.make("tradesman", heading=NORTH).move_to(p(-3.8, -1.0))
        accused = uneven_isosceles(3.0, 1.00, 0.92, heading=NORTH, at=p(2.8, -0.8))
        self.add(walls, bench, judge, advocate, client, accused)

        praise = PraiseToken(p(-2.4, 1.5))
        rights = right_marks(advocate)
        self.line("s12.011",
                  m.Succession(m.FadeIn(praise, run_time=0.5),
                               praise.animate(run_time=2.0).move_to(advocate.eye_point() + p(0.2, 0.3))),
                  advocate.speak(rings=1),
                  m.Succession(praise.animate(run_time=0.6).move_to(advocate.centroid()),
                               m.AnimationGroup(m.FadeOut(praise), m.FadeIn(rights))),
                  cues=("why should you praise", "faithfully defends the interests of his client",
                        "the exact precision of his Rectangles"))

        blame = blame_token(p(2.8, 1.5))
        unequal = unequal_marks(accused.vertices())
        self.line("s12.012",
                  m.Succession(m.FadeIn(blame, run_time=0.5),
                               blame.animate(run_time=1.6).move_to(accused.centroid() + p(0, 0.7))),
                  accused.eye_to(0.7),
                  m.AnimationGroup(m.FadeOut(blame), m.FadeIn(unequal)),
                  cues=("why blame", "a lying, thievish Isosceles",
                        "the incurable inequality of his sides"))

        self.line("s12.013",
                  m.AnimationGroup(m.FadeOut(rights, unequal), judge.luster_to(1.15)),
                  accused.walk_to(p(0.0, 0.2), speed=1.2, end_heading=NORTH),
                  cues=("Theoretically", "this doctrine is unquestionable"))

        left_phrase = st.text("cannot help stealing", 40, color=st.EDGE)
        left_phrase.move_to(p(-0.9 - left_phrase.width / 2, 1.0))
        self.line("s12.014a", accused.speak(rings=1), m.FadeIn(left_phrase),
                  cues=("a rascal pleads", "cannot help stealing"))

        right_phrase = st.text_lines(["cannot help sentencing him", "to be consumed"], 40,
                                     align="left", color=st.EDGE)
        right_phrase.move_to(p(0.9 + right_phrase.width / 2, 1.0))
        right_phrase.shift(p(0, left_phrase.get_center()[1] - right_phrase[0].get_center()[1]))
        self.line("s12.014b", judge.speak(rings=1), m.FadeIn(right_phrase),
                  m.AnimationGroup(accused.vanish(), m.FadeOut(left_phrase, right_phrase)),
                  cues=("you, the Magistrate", "cannot help sentencing him to be consumed",
                        "there’s an end of the matter"))

    # Shot 9 ─ the sweetmeat defense, in the Square's study (s12.015 to s12.017) ───────────
    def shot_study(self) -> None:
        self.clear_shot()
        # the whole house centered, apex and floor in frame, as S16's HOUSE_VIEW frames it (at
        # y 38, as the script has it, the apex stood 0.16 u under the frame's top edge and
        # left the frame whenever the breath drifted north, by up to 0.42 u at this width)
        self.shot(p(-558, 38.5), st.HOUSE)
        house = world.SquareHouse()
        self.add(house)
        household = house.household("s16")
        people: list[fg.Figure] = []
        for key, f in household.items():
            if key in ("square", "wife", "grandson"):
                continue
            if key in ("scullion", "footman", "butler"):
                g = fg.make("servant", heading=f.heading, lite=True)
            elif key == "page":
                g = fg.make("page", heading=f.heading, lite=True)
            else:
                g = fg.character(key, heading=f.heading, lite=True)
            people.append(g.move_to(f.centroid()).dim(0.5))
        wife = fg.character("wife", heading=house.apartment_heading(), lite=True)
        people.append(wife.move_to(house.room("wife_apartment")).dim(0.5))
        square = fg.character("square", heading=SOUTH).move_to(house.room("study"))
        grandson = household["grandson"]
        thermo = Thermometer(p(-555.95, 41.6), height=0.8, value=0.7)
        sweets = sweets_box(p(-557.65, 40.35))

        self.line("s12.015",
                  m.LaggedStart(*(f.appear() for f in [*people, square, grandson]), lag_ratio=0.05),
                  grandson.walk([house.door("grandson_2"), house.room("hall"), house.door("study"),
                                 p(-556.25, 40.45)], speed=fg.HURRY),
                  cues=("little domestic difficulties", "the penalty of consumption"))

        self.bed("bed_home")
        t_zoom = offset(self, "s12.016a", "one of my own Hexagonal Grandsons")
        t_plead = offset(self, "s12.016a", "pleads as an excuse for his disobedience")
        late = max(0.0, t_zoom + 2.4 + 0.05 - t_plead)  # the turn waits for the zoom's end
        claim = dg.dashed_circle(p(-556.25, 40.45), 0.55, shot=st.Shot(7.0))
        # the boy came in facing the study's north-east wall; he turns to his grandfather with
        # the zoom (a motion begun on the zoom's cue), so he pleads to him
        self.line("s12.016a",
                  m.AnimationGroup(self.zoom(7.0, p(-557.0, 41.3), run_time=2.4),
                                   grandson.face(square)),
                  m.AnimationGroup(m.Succession(m.Wait(late), grandson.speak(rings=1)),
                                   m.Succession(m.Wait(late), square.face(grandson))),
                  m.Succession(m.FadeIn(thermo, run_time=0.5), thermo.to(0.25, run_time=1.0)),
                  m.Succession(m.FadeIn(claim, run_time=0.4),
                               claim.animate(run_time=0.6).scale(0.9),
                               claim.animate(run_time=0.6).scale(1 / 0.9),
                               m.FadeOut(claim, run_time=0.4)),
                  cues=("one of my own Hexagonal Grandsons",
                        "pleads as an excuse for his disobedience",
                        "a sudden change of the temperature", "too much for his Perimeter"))

        V = grandson.vertices()
        hex_marks = m.VGroup(*(dg.angle_mark(V[i], V[i - 1], V[(i + 1) % 6], radius=0.09)
                               for i in range(6)))
        # the corner marks turn with the boy when he faces the sweetmeats (his own turn's
        # angle, time, and easing), so they stay on his corners until they go in s12.016c
        c = grandson.centroid()
        d_turn = _wrap(float(np.arctan2(*(sweets.box.get_center() - c)[1::-1])) - grandson.heading)
        t_turn = max(0.4, abs(d_turn) / fg.TURN)
        self.line("s12.016b",
                  m.FadeIn(hex_marks),
                  m.AnimationGroup(m.Succession(m.FadeIn(sweets, run_time=0.6), pulse_dots(sweets)),
                                   grandson.face(sweets.box),
                                   m.Rotate(hex_marks, d_turn, about_point=c, run_time=t_turn,
                                            rate_func=m.smooth)),
                  cues=("not on him but on his Configuration", "the choicest sweetmeats"))

        self.line("s12.016c",
                  square.turn_by(-40 * DEG), square.turn_by(80 * DEG),
                  m.AnimationGroup(square.turn_by(-40 * DEG), square.eye_to(0.8),
                                   m.FadeOut(hex_marks)),
                  cues=("logically to reject", "practically to accept", "his conclusions"))

        door = house.door("study")
        self.line("s12.017",
                  m.Succession(square.speak(), square.speak()),
                  grandson.eye_to(0.7),
                  m.AnimationGroup(square.eye_to(1.0),
                                   grandson.walk([door + p(0, 0.35), door + p(0, -0.8)],
                                                 speed=fg.HURRY),
                                   m.FadeOut(thermo)),
                  cues=("a good sound scolding", "strengthening influence",
                        "no grounds for thinking so"))

    # Shot 10 ─ Judges in court and at home (s12.018, s12.019) ─────────────────────────────
    def shot_judges(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        split = dg.segment(p(0, -3.8), p(0, 3.8))
        # both rooms' north walls at y 3.6, 0.35 u above the bench's crown (at 3.45 the arc
        # nearly touched the wall)
        court = m.VGroup(world.Lines([arc_through(p(-5.0, 2.0), p(-3.6, 3.25), p(-2.2, 2.0))],
                                     role="partition"),
                         world.Lines([[p(-0.7, 3.6), p(-6.6, 3.6), p(-6.6, -2.6)]], role="wall"))
        judge = fg.make("priest", heading=SOUTH).move_to(p(-3.6, 2.55))
        regular = fg.make("square", heading=NORTH).move_to(p(-4.8, -0.6))
        irregular = fg.Irregular.perturbed(5, seed=51, heading=NORTH).move_to(p(-2.4, -0.6))
        home = world.Lines([[p(0.7, 3.6), p(6.6, 3.6), p(6.6, -2.6), p(4.6, -2.6)]], role="wall")
        home_circle = fg.make("priest", heading=SOUTH).move_to(p(3.4, 1.6))
        child = fg.make("priest", R=0.30, heading=NORTH).move_to(p(3.4, -0.8))
        wife = fg.Woman(heading=WEST).move_to(p(5.4, 1.6))
        praise = PraiseToken(p(-4.1, 1.5))
        blame = blame_token(p(-3.1, 1.5))
        self.line("s12.018",
                  m.AnimationGroup(m.Create(split), m.FadeIn(court), judge.appear(),
                                   regular.appear(), irregular.appear()),
                  judge.luster_to(1.15),
                  m.AnimationGroup(
                      m.Succession(m.FadeIn(praise, run_time=0.4),
                                   praise.animate(run_time=1.2).move_to(regular.eye_point()),
                                   m.FadeOut(praise, run_time=0.4)),
                      m.Succession(m.FadeIn(blame, run_time=0.4),
                                   blame.animate(run_time=1.2).move_to(irregular.centroid() + p(0, 0.6)),
                                   m.FadeOut(blame, run_time=0.4)),
                      m.Succession(m.Wait(1.6), m.AnimationGroup(regular.eye_to(1.3),
                                                                 irregular.eye_to(0.6)))),
                  cues=("I am not alone", "sitting as Judges in Law courts", "use praise and blame"))

        right = st.text("right", 36, italic=True, color=st.EDGE).move_to(p(2.5, -1.7))
        wrong = st.text("wrong", 36, italic=True, color=st.EDGE).move_to(p(4.3, -1.7))
        c = child.centroid()
        a_right = float(np.arctan2(*(right.get_center() - c)[1::-1]))
        a_wrong = float(np.arctan2(*(wrong.get_center() - c)[1::-1]))
        d1 = _wrap(a_right - NORTH)
        d2 = _wrap(a_wrong - a_right)
        d3 = _wrap(NORTH - a_wrong)
        self.line("s12.019",
                  m.AnimationGroup(m.FadeIn(home), home_circle.appear(), child.appear(),
                                   wife.appear()),
                  m.AnimationGroup(m.Succession(home_circle.speak(), home_circle.speak(),
                                                home_circle.speak()),
                                   child.eye_to(0.7)),
                  m.FadeIn(right), m.FadeIn(wrong),
                  m.AnimationGroup(m.Indicate(right, scale_factor=1.1, color=st.EDGE),
                                   m.Indicate(wrong, scale_factor=1.1, color=st.EDGE)),
                  m.Succession(child.turn_by(d1), child.turn_by(d2),
                               m.AnimationGroup(child.turn_by(d3), m.FadeOut(right, wrong))),
                  cues=("in their homes", "when scolding their children", "right", "wrong",
                        "real existences", "a human Figure is really capable of choosing between them"))

    # Shot 11 ─ the reversed Commandment (s12.020 to s12.023) ──────────────────────────────
    def shot_generations(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        y = -0.8
        father = fg.character("father", heading=NORTH).move_to(p(-4.5, y))
        square = fg.character("square", heading=NORTH).move_to(p(-1.5, y))
        son = fg.character("son_1", heading=NORTH).move_to(p(1.5, y))
        grandson = fg.character("grandson", heading=NORTH).move_to(p(4.5, y))
        gens = [father, square, son, grandson]
        circle = fg.make("priest").move_to(p(0, 2.6))

        def east_of(f: fg.Figure) -> float:
            return float(max(v[0] for v in f.vertices()))

        def west_of(f: fg.Figure) -> float:
            return float(min(v[0] for v in f.vertices()))

        spaceland = m.VGroup(*(dg.arrow(p(west_of(c) - 0.12, y), p(east_of(a) + 0.12, y), dashed=True)
                               for a, c in zip(gens[:-1], gens[1:])))
        homage = []
        for f in gens:
            top = f.centroid() + p(0, max(v[1] for v in f.vertices()) - f.centroid()[1] + 0.1)
            d = _unit(circle.centroid() - top)
            end = circle.centroid() - d * (0.52 + 0.14)
            homage.append(dg.arrow(top, end, color=st.EDGE))
        f_to_s = dg.arrow(p(-4.5, 0.0), p(1.5, 0.0), color=st.EDGE).set_opacity(0.55)
        s_to_g = dg.arrow(p(-1.5, 0.35), p(4.5, 0.35), color=st.EDGE).set_opacity(0.55)
        son_to_g = dg.arrow(p(east_of(son) + 0.12, y), p(west_of(grandson) - 0.12, y),
                            color=st.EDGE).set_opacity(0.55)
        honor = [f_to_s, s_to_g, son_to_g]

        self.bed("bed_circles", carry=True)
        # the four generations come in one by one from the line's first words (cued on "the
        # leading idea in every mind", 4.4 s in, the cut opened on bare ground until then)
        self.line("s12.020",
                  m.LaggedStart(*(g.appear(run_time=1.2) for g in gens), lag_ratio=0.6),
                  circle.appear(),
                  m.Create(spaceland, lag_ratio=0.3),
                  cues=("Consistently carrying out their policy", "the Circles reverse",
                        "parents and children"))

        self.line("s12.021",
                  m.Indicate(spaceland, scale_factor=1.0, color=st.EDGE),
                  m.FadeOut(spaceland),
                  m.LaggedStart(*(m.GrowArrow(a) for a in homage), lag_ratio=0.15),
                  m.AnimationGroup(m.GrowArrow(f_to_s), m.GrowArrow(s_to_g)),
                  m.GrowArrow(son_to_g),
                  cues=("children are taught to honor their parents", "with us",
                        "the chief object of universal homage", "honor his Grandson",
                        "or, if not, his Son"))

        sweets = sweets_box(p(east_of(grandson) + 0.3 + 0.175, y))
        self.line("s12.022",
                  m.Succession(m.FadeIn(sweets, run_time=0.5),
                               sweets.animate(run_time=1.2).shift(p(1.2, 0)).set_opacity(0)),
                  m.AnimationGroup(grandson.eye_to(1.2),
                                   *(a.animate.set_opacity(1.0) for a in honor)),
                  cues=("indulgence", "a reverent regard for their highest interests"))

        # three more families below, each with its honor running east and short homage north
        rows, row_honor = [], []
        for yy, kinds in ((-3.6, ("square", "pentagon", "hexagon", "polygon:7")),
                          (-6.0, ("pentagon", "hexagon", "polygon:7", "polygon:8")),
                          (-8.4, ("tradesman", "square", "pentagon", "hexagon"))):
            figs = [fg.make(k, heading=NORTH).move_to(p(x, yy))
                    for k, x in zip(kinds, (-4.5, -1.5, 1.5, 4.5))]
            arrows = [dg.arrow(p(-4.5, yy + 0.8), p(1.5, yy + 0.8), color=st.EDGE),
                      dg.arrow(p(-1.5, yy + 1.15), p(4.5, yy + 1.15), color=st.EDGE),
                      dg.arrow(p(east_of(figs[2]) + 0.12, yy), p(west_of(figs[3]) - 0.12, yy),
                               color=st.EDGE)]
            shorts = []
            for f in figs:
                top = f.centroid() + p(0, max(v[1] for v in f.vertices()) - f.centroid()[1] + 0.1)
                d = _unit(circle.centroid() - top)
                shorts.append(dg.arrow(top, top + 0.8 * d, color=st.EDGE))
            rows.append((figs, [*arrows, *shorts]))
            row_honor += arrows
        all_honor = [*honor, *row_honor]
        street = st.Shot(24.0)  # the flashes play after the line's zoom
        flashes = [m.ShowPassingFlash(dg.segment(a.get_start(), a.get_end(), px=3.0, color=st.EYE,
                                                 shot=street),
                                      time_width=0.4, run_time=1.0) for a in all_honor]
        # each figure and arrow of the new rows is brought in by its own animation: with one
        # FadeIn of their group, the zoom's restroke of each member made ManimGX add the
        # members at the line's start, so the second row showed for 6 s before its cue
        rows_in = m.LaggedStart(*(m.AnimationGroup(*(f.appear(run_time=1.2) for f in figs),
                                                   *(m.FadeIn(a, run_time=1.2) for a in arrows))
                                  for figs, arrows in rows), lag_ratio=0.3)
        self.line("s12.023",
                  m.AnimationGroup(father.animate.dim(0.5), son.animate.dim(0.5),
                                   square.eye_to(0.85), grandson.luster_to(1.15)),
                  m.AnimationGroup(self.zoom(24.0, p(0, -2.9), run_time=3.0), rows_in),
                  m.LaggedStart(*flashes, lag_ratio=0.02),
                  cues=("subordinate their own interests", "the welfare of the whole State",
                        "immediate descendants"))


# ── S12C ────────────────────────────────────────────────────────────────────────────────


def dashed_figure(fig: fg.Figure, opacity: float = 1.0) -> m.Mobject:
    """A figure's outline dashed in `STONE` at an opacity (a faint ancestor in a pedigree)."""
    return dg.dashed_copy(fig, opacity=opacity)


def pedigree(x: float, ys: tuple[float, ...], radii: tuple[float, ...],
             opacities: tuple[float, ...], irregular: int | None, *, seed: int) -> list[m.Mobject]:
    """A trail of dashed ancestors down a column at x, the one at `irregular` Irregular."""
    out = []
    for k, (y, r, a) in enumerate(zip(ys, radii, opacities)):
        if k == irregular:
            fig = fg.Irregular.perturbed(5, R=r, seed=seed + k).move_to(p(x, y))
        else:
            fig = fg.make("pentagon", R=r, heading=NORTH).move_to(p(x, y))
        out.append(dashed_figure(fig, a))
    return out


def scroll(at: np.ndarray, *, width: float = 0.5, height: float = 2.6, rows: int = 11) -> m.VGroup:
    """An ancestry scroll (the § 11 scroll): a tall thin `STONE` frame with ruled rows."""
    c = np.asarray(at, dtype=float)
    w, h = width / 2, height / 2
    frame = world.Lines([[c + p(-w, -h), c + p(-w, h), c + p(w, h), c + p(w, -h), c + p(-w, -h)]],
                        role="diagram")
    ys = np.linspace(-h + 0.18, h - 0.18, rows)
    rules = world.Lines([[c + p(-w + 0.08, y), c + p(w - 0.08, y)] for y in ys], role="diagram",
                        opacity=0.7)
    g = world.Sketch(frame, rules)
    g.set_z_index(st.Z.OVER)
    return g


class S12C(FlatScene):
    """¶ 7 to ¶ 16: the weak point; posterity and pedigree; measurement and the State's lens;
    the archive; care falling as rank rises; barren marriages; the seat empty; the decree;
    two languages; the boy of three; a weaker grasp; the secret; the appeal, in silence."""

    section = "s12"
    start_width = st.ROOM
    start_center = (0.0, 0.6)

    def construct(self) -> None:
        self.bed("bed_circles", carry=True)  # continues S12A's bed from 0 s
        self.shot_weak_point()
        self.shot_posterity()
        self.shot_measurement()
        self.shot_archive()
        self.shot_suitors()
        self.shot_barren()
        self.shot_seat()
        self.shot_decree()
        self.shot_languages()
        self.shot_threshold()
        self.shot_grasp()
        self.shot_secret()
        self.shot_appeal()
        self.part_close()  # the end of Part I: to black

    # Shot 1 ─ the weak point (s12.024) ─────────────────────────────────────────────────
    def shot_weak_point(self) -> None:
        con = dg.constitution(width=9.0, pillars=5)
        square = fg.character("square", heading=NORTH).move_to(p(-5.6, -2.4))
        self.add(con, square)
        self.part_open()  # 0.6 s from the bare ground into the frame and the Square
        self.beat(1.2)
        wives = [fg.Woman(heading=NORTH).move_to(p(f.centroid()[0], 0.0)) for f in con.pillars]
        self.bed("bed_women")
        self.line("s12.024",
                  m.Indicate(con.beam, scale_factor=1.0, color=st.EDGE),
                  m.AnimationGroup(square.eye_to(0.8),
                                   square.walk_to(p(-5.6, -2.7), speed=0.5, turn=False)),
                  m.Wiggle(con.beam, scale_value=1.0, rotation_angle=0.004 * m.TAU, n_wiggles=3,
                           run_time=1.5),
                  m.LaggedStart(*(w.appear() for w in wives), lag_ratio=0.2),
                  cues=("The weak point in the system of the Circles", "if a humble Square may venture",
                        "any element of weakness", "their relations with Women"))

    # Shot 2 ─ posterity by regular degrees (s12.025a, s12.025b) ────────────────────────
    def shot_posterity(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        suitor = fg.make("square", heading=np.pi / 4).move_to(p(-4.8, -2.2))
        spots = [p(-3.5, -1.2), p(-2.2, -0.2), p(-0.9, 0.8), p(0.4, 1.8)]
        posterity = [fg.make(k, heading=NORTH).move_to(q).hypothetical()
                     for k, q in zip(("pentagon", "hexagon", "polygon:7", "polygon:8"), spots)]
        rung = fg.Irregular.perturbed(5, seed=60, heading=NORTH).move_to(spots[0]).hypothetical()
        steps = [p(-5.45, -2.8), p(-4.15, -2.8)]
        for q in spots:
            steps += [p(q[0] - 0.65, q[1] - 0.6), p(q[0] + 0.65, q[1] - 0.6)]
        stairs = world.Lines([steps], role="diagram", dash=(6.0, 6.0))
        bride = fg.Woman(heading=WEST).move_to(p(-3.4, -2.6))
        ancestry = []
        for k, (q, r, a) in enumerate(zip(((-2.2, -3.0), (-1.1, -3.2), (0.0, -3.35), (1.0, -3.45),
                                           (1.9, -3.55)),
                                          (0.42, 0.38, 0.34, 0.30, 0.26),
                                          (0.8, 0.66, 0.52, 0.38, 0.25))):
            if k == 2:
                fig = fg.Irregular.perturbed(4, R=r, seed=61).move_to(p(*q))
            else:
                fig = fg.make(("pentagon", "square", "", "square", "tradesman")[k], R=r,
                              heading=NORTH).move_to(p(*q))
            ancestry.append(dashed_figure(fig, a))

        self.line("s12.025a",
                  suitor.appear(),
                  m.Succession(m.FadeIn(rung, run_time=0.6), m.FadeOut(rung, scale=0.6, run_time=0.9)),
                  cues=("the utmost importance", "Irregular births should be discouraged"))
        self.line("s12.025b",
                  m.AnimationGroup(bride.appear(),
                                   m.LaggedStart(*(m.FadeIn(a) for a in ancestry), lag_ratio=0.2),
                                   m.Succession(m.Wait(1.2),
                                                m.Indicate(ancestry[2], scale_factor=1.2,
                                                           color=st.EDGE))),
                  m.AnimationGroup(m.Create(stairs, run_time=1.5),
                                   m.LaggedStart(*(m.FadeIn(r) for r in posterity), lag_ratio=0.3)),
                  m.AnimationGroup(*(m.Indicate(r, scale_factor=1.0, color=st.EDGE) for r in posterity)),
                  cues=("no Woman who has any Irregularities in her ancestry",
                        "his posterity should rise by regular degrees", "in the social scale"))

    # Shot 3 ─ measurement and the invisible Irregularity (s12.026, s12.027); the archive ─
    def shot_measurement(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        tradesman = fg.make("tradesman", heading=NORTH).move_to(p(-3.4, 0.4))
        V = tradesman.vertices()
        arcs = m.VGroup(*(dg.angle_mark(V[i], V[i - 1], V[(i + 1) % 3], radius=0.16) for i in range(3)))
        nums = m.VGroup(*(readout_out(tradesman, "60°", index=i, dist=0.5) for i in range(3)))
        base = sorted(V[1:], key=lambda q: q[0])
        ruler = dg.ruler(base[1] + p(0, -0.12), base[0] + p(0, -0.12))
        male_ruler = ruler.submobjects[0]  # the rule and its ticks, pointing away from him
        self.line("s12.026",
                  tradesman.appear(),
                  m.AnimationGroup(m.FadeIn(arcs), m.FadeIn(nums), m.Create(male_ruler)),
                  cues=("the Irregularity of a Male", "a matter of measurement"))

        woman = fg.Woman(heading=NORTH).move_to(p(3.4, 0.2))
        back, front = p(3.4, -0.3), p(3.4, 0.7)
        w_ruler = dg.ruler(back + p(-0.12, 0), front + p(-0.12, 0)).submobjects[0]  # rule, ticks
        prot = dg.protractor(p(3.4, 0.2), radius=0.5)
        prot = world.Sketch(prot.submobjects[0])  # the scale's ticks (figures do not fit at 0.5)
        prot.rotate(-np.pi / 2, about_point=p(3.4, 0.2))  # its straight edge along her
        straight = dg.readout("180°", p(4.35, 0.75))
        trail = pedigree(3.4, (-1.0, -1.7, -2.3, -2.85, -3.35), (0.34, 0.30, 0.27, 0.24, 0.22),
                         (0.12,) * 5, 2, seed=62)
        trail_group = m.VGroup(*trail)
        lenses = []
        for k in (0, 2, 4):
            c = trail[k].get_center()
            # the lens up and right of its ancestor: at c + (1.55, 0.12) the last one's rim
            # touched the frame's bottom edge
            lens = dg.magnifier(trail_group, c, zoom=1.6, radius=0.7, at=c + p(1.55, 0.35))
            lens.content.set_stroke(opacity=0.9)
            lenses.append(lens)
        offspring = fg.Irregular.perturbed(4, R=0.25, seed=63).move_to(p(3.4, 1.45)).hypothetical()
        self.line("s12.027",
                  m.AnimationGroup(woman.appear(), m.FadeIn(trail_group)),
                  m.AnimationGroup(m.Create(w_ruler), m.FadeIn(prot), m.FadeIn(straight)),
                  m.Succession(m.FadeIn(lenses[0], run_time=0.8), m.Wait(0.4),
                               m.ReplacementTransform(lenses[0], lenses[1]),
                               m.Wait(1.6),  # at the third ancestor the Irregular shows
                               m.ReplacementTransform(lenses[1], lenses[2])),
                  m.Succession(m.FadeIn(offspring, run_time=0.5), m.FadeOut(offspring, run_time=0.7)),
                  cues=("all Women are straight", "visibly Regular so to speak",
                        "their invisible Irregularity", "possible offspring"))

    def shot_archive(self) -> None:
        """s12.028: the pedigree archive (a cut between lines)."""
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        registers = [world.tablet(p(-0.5, 3.2 - 0.5 * k), length=12.0, marks=40, seed=k)
                     for k in range(10)]
        clerk = fg.make("square", heading=EAST).move_to(p(-5.8, -3.3))
        wall = world.Lines([[p(5.0, -3.8), p(5.0, -3.05)], [p(5.0, -2.15), p(5.0, -1.7)]], role="wall")
        door_line = dg.segment(p(5.0, -3.05), p(5.0, -2.15), px=1.5)
        bride_a = fg.Woman(heading=EAST).move_to(p(3.8, -2.2))
        bride_b = fg.Woman(heading=EAST).move_to(p(3.8, -3.1))
        cert = cards.certificate(width=0.4).move_to(p(3.15, -1.75))
        # the registers draw themselves from the line's first words (cued on "carefully-kept
        # pedigrees", 1.4 s in, the cut opened on bare ground until then)
        self.line("s12.028",
                  m.AnimationGroup(m.LaggedStart(*(m.Create(r) for r in registers), lag_ratio=0.08,
                                                 run_time=2.0),
                                   m.Create(wall), clerk.appear()),
                  clerk.walk_to(p(2.2, -3.3), speed=fg.HURRY),  # 0.5 u short of the brides
                  m.AnimationGroup(bride_a.appear(), bride_b.appear(), m.FadeIn(cert)),
                  m.AnimationGroup(bride_a.walk_to(p(6.0, -2.6), speed=1.3, sway="tick"),
                                   m.FadeOut(cert),
                                   m.Succession(m.Wait(2.0), m.Create(door_line, run_time=0.4))),
                  cues=("This is effected by", "supervised by the State",
                        "without a certified pedigree", "no Woman is allowed to marry"))

    # Shot 4 ─ care falls as rank rises (s12.029 to s12.035) ────────────────────────────
    def shot_suitors(self) -> None:
        self.clear_shot()
        self.shot(p(9.0, 0.3), st.ROOM)
        ys = (-0.8, -1.5, -2.1, -2.65, -3.15)
        radii = (0.36, 0.32, 0.28, 0.25, 0.22)
        fades = (0.7, 0.55, 0.42, 0.3, 0.2)
        cols = {}
        for x, kind, irr, ring_r, seed in ((-9.0, "iso", 4, 0.9, 70), (-3.0, "square", None, 0.6, 75),
                                           (3.0, "polygon:12", None, 0.38, 80),
                                           (9.0, "priest", 2, 0.22, 85)):
            if kind == "iso":
                suitor = fg.Isosceles(59.5, heading=SOUTH).move_to(p(x, 1.6))
            else:
                suitor = fg.make(kind, heading=SOUTH).move_to(p(x, 1.6))
            bride = fg.Woman(heading=NORTH).move_to(p(x, 0.3))
            trail = pedigree(x, ys, radii, fades, irr, seed=seed)
            gap = 0.62 if kind != "priest" else 0.68
            lens = circle_path(p(x + gap + ring_r, 1.6), ring_r)
            cols[kind] = (suitor, bride, trail, lens)
        circle, bride_c, trail_c, lens_circle = cols["priest"]
        anc_scroll = scroll(p(10.6, 1.95), height=2.2, rows=9)
        future = fg.make("priest", heading=SOUTH).move_to(p(9.0, 3.4)).hypothetical()
        future_arrow = dg.arrow(p(9.0, 2.2), p(9.0, 2.82), dashed=True)
        other = fg.Woman(heading=float(np.arctan2(1.1, 1.2))).move_to(p(7.8, 0.5))

        self.line("s12.029",
                  circle.appear(),
                  m.FadeIn(anc_scroll),
                  m.AnimationGroup(m.FadeIn(future), m.GrowArrow(future_arrow)),
                  m.AnimationGroup(bride_c.appear(),
                                   m.LaggedStart(*(m.FadeIn(a) for a in trail_c), lag_ratio=0.15)),
                  cues=("it might have been supposed that a Circle", "proud of his ancestry",
                        "a posterity which might possibly issue hereafter in a Chief Circle",
                        "no blot on her escutcheon"))
        self.line("s12.030", m.FadeOut(future, future_arrow), cues=("not so",))

        others = []
        for kind in ("iso", "square", "polygon:12"):
            suitor, bride, trail, _ = cols[kind]
            others += [suitor, bride, *trail]
        lens_rings = [cols[k][3] for k in ("iso", "square", "polygon:12", "priest")]
        self.line("s12.031",
                  m.AnimationGroup(self.zoom(24.0, p(0, 0.3), run_time=3.0),
                                   m.FadeIn(m.VGroup(*others), lag_ratio=0.05)),
                  m.LaggedStart(*(m.Create(r) for r in lens_rings), lag_ratio=0.3),
                  cues=("The care in choosing a Regular wife", "appears to diminish"))

        iso, _, trail_iso, lens_iso = cols["iso"]
        hoped = fg.make("tradesman", heading=SOUTH).move_to(p(-9.0, 3.0)).hypothetical()
        self.line("s12.032",
                  m.Indicate(iso, scale_factor=1.15, color=st.EDGE),
                  m.FadeIn(hoped),
                  m.Succession(lens_iso.animate(run_time=1.2).move_to(trail_iso[4].get_center()),
                               m.Indicate(trail_iso[4], scale_factor=1.2, color=st.EDGE, run_time=0.5),
                               iso.turn_by(np.pi)),
                  cues=("an aspiring Isosceles", "an Equilateral Son",
                        "a single Irregularity among her Ancestors"))

        sq, _, trail_sq, lens_sq = cols["square"]
        dodeca, _, trail_12, lens_12 = cols["polygon:12"]
        mark_y = -2.4
        marker = m.VGroup(dg.segment(p(-3.42, mark_y), p(-2.58, mark_y)),
                          dg.readout("500", p(-1.5, mark_y)))
        self.line("s12.033",
                  m.Indicate(sq, scale_factor=1.15, color=st.EDGE),
                  m.AnimationGroup(m.FadeIn(marker), lens_sq.animate(run_time=1.5).move_to(p(-3.0, mark_y))),
                  m.Indicate(dodeca, scale_factor=1.15, color=st.EDGE),
                  m.Succession(lens_12.animate(run_time=0.8).move_to(trail_12[0].get_center()),
                               lens_12.animate(run_time=0.6).move_to(dodeca.centroid() + p(0.7, 0))),
                  cues=("a Square or Pentagon", "the five-hundredth generation",
                        "a Hexagon or Dodecahedron", "even more careless"))

        strip = self.sight(circle, world=[bride_c, other], fog=FOG_STANDARD, label="the Circle's view")
        # a 10.4 u frame (y −2.58 to 3.28), not the script's 9 u (y −1.93 to 3.13): the
        # Irregular Great-Grandfather (the third ancestor, y −2.1) is in the picture when he is
        # lit; once the strip shows he passes behind its backing, as the script allows. The
        # Dodecagon's lens ring would stand on the wider frame's west edge: it goes too.
        self.line("s12.034",
                  m.AnimationGroup(self.zoom(10.4, p(9.0, 0.35), run_time=2.4),
                                   m.FadeOut(lens_circle, lens_12), other.appear(),
                                   circle.face(other)),
                  m.Indicate(trail_c[2], scale_factor=1.25, color=st.EDGE),
                  m.AnimationGroup(strip.show(), bride_c.luster_to(1.25),
                                   m.Succession(m.Wait(0.8), circle.face(bride_c))),
                  bride_c.speak(rings=2),
                  cues=("but a Circle", "an Irregular Great-Grandfather",
                        "some slight superiority of luster", "the charms of a low voice"))
        self.line("s12.035", m.AnimationGroup(circle.eye_to(1.25), bride_c.eye_to(1.2)),
                  cues=("an excellent thing in Woman",))

    # Shot 5 ─ barren marriages (s12.036 to s12.038) ─────────────────────────────────────
    def shot_barren(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        circle = fg.make("priest", sides=600, heading=SOUTH).move_to(p(-3.2, 1.8))
        wife = fg.Woman(heading=NORTH).move_to(p(-3.2, 0.6))
        father_n = dg.readout("600 sides", p(-5.6, 1.8))
        xs = (-4.4, -3.2, -2.0)
        # the tree's trunk starts 0.25 u below the wife's back end (y 0.1): begun at 0.06 it
        # ran on from her line as one stroke, and she read as part of the diagram
        tree = world.Lines([[p(-3.2, -0.15), p(-3.2, -0.55)], [p(-4.4, -0.55), p(-2.0, -0.55)],
                            *([p(x, -0.55), p(x, -1.05)] for x in xs)], role="diagram")
        places = ring_of_places([p(x, -1.4) for x in xs], 0.33)
        lopsided = fg.Irregular.perturbed(24, R=0.3, jitter=0.07, angle_jitter=6.0,
                                          seed=41).move_to(p(-3.2, -1.4))
        small = fg.make("polygon:592", R=0.3).move_to(p(-2.0, -1.4))
        small_n = dg.readout("592 sides", p(-2.0, -2.4))
        circle2 = fg.make("priest", heading=SOUTH).move_to(p(3.2, 1.8))
        wife2 = fg.Woman(heading=NORTH).move_to(p(3.2, 0.6))
        tree2 = world.Lines([[p(3.2, -0.15), p(3.2, -0.55)], [p(2.6, -0.55), p(3.8, -0.55)],
                             [p(2.6, -0.55), p(2.6, -1.05)], [p(3.8, -0.55), p(3.8, -1.05)]],
                            role="diagram")
        places2 = ring_of_places([p(2.6, -1.4), p(3.8, -1.4)], 0.33)
        second = [circle2, wife2]
        second_lines = [tree2, *places2]
        self.line("s12.036",
                  m.AnimationGroup(circle.appear(), wife.appear(), m.FadeIn(father_n), m.Create(tree)),
                  m.Succession(m.AnimationGroup(*(m.FadeIn(q) for q in places)),
                               m.FadeOut(places[0])),
                  lopsided.appear(),
                  m.AnimationGroup(small.appear(), m.FadeIn(small_n)),
                  m.AnimationGroup(*(f.appear() for f in second),
                                   *(m.FadeIn(x) for x in second_lines)),
                  cues=("Such ill-judged marriages", "barren", "positive Irregularity",
                        "diminution of sides", "sufficiently deterrent"))

        rim = small.centroid() + p(0.3, 0)
        # zoom 60 (the script's 30 put the facets 13 px apart at 1080p, 6.5 px once halved: a
        # bead line), with s11.026's fattened dots: 26 px facets, 13 px halved, as countable
        # as § 11's operation
        lens = dg.magnifier(small, rim, zoom=60, radius=0.9, at=p(-0.4, -1.2),
                            vertices=True).fatten_dots(1.8)
        doubled_fig = fg.make("polygon:1184", R=0.3).move_to(small.centroid())
        doubled = dg.magnifier(doubled_fig, rim, zoom=60, radius=0.9, at=p(-0.4, -1.2),
                               vertices=True).fatten_dots(1.8)
        mids = lens.midpoints()
        small_n2 = dg.readout("1,184 sides", p(-2.0, -2.4))
        self.line("s12.037",
                  m.Indicate(small_n, scale_factor=1.15, color=st.EDGE),
                  m.FadeIn(lens),
                  m.AnimationGroup(
                      m.LaggedStart(*(m.Flash(q, color=st.EDGE, flash_radius=0.05, num_lines=6,
                                              line_length=0.05, run_time=0.25) for q in mids),
                                    lag_ratio=0.08),
                      m.Succession(m.Wait(0.8), m.ReplacementTransform(lens, doubled)),
                      m.ReplacementTransform(small_n, small_n2)),
                  cues=("The loss of a few sides", "not easily noticed",
                        "a successful operation in the Neo-Therapeutic Gymnasium"))

        def fertility(t: float) -> float:
            return 1.0 - (np.exp(2.4 * t) - 1) / (np.exp(2.4) - 1)

        plot = dg.plot(fertility, x=(0.0, 1.0), y=(0.0, 1.05), origin=p(1.0, -2.6), width=4.5,
                       height=3.3, color=st.STONE, xlabel="generations", caption="fertility")
        self.line("s12.038",
                  m.AnimationGroup(*(f.vanish() for f in second), m.FadeOut(*second_lines, doubled),
                                   m.Create(plot.axes), m.Create(plot.curve, run_time=2.0),
                                   m.FadeIn(plot.labels)),
                  m.AnimationGroup(circle.turn_by(np.pi / 2), m.FadeOut(places[1], places[2])),
                  cues=("acquiesce in infecundity", "the superior development"))

    # Shot 6 ─ the Chief Circle's seat empty (s12.039) ──────────────────────────────────
    def shot_seat(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0.6), st.ROOM)
        con = dg.constitution(width=9.0, pillars=5)
        self.add(con)
        self.line("s12.039",
                  con.lose(0),
                  m.AnimationGroup(con.lose(4, run_time=0.8),
                                   m.Succession(m.Wait(0.4), con.lose(1, run_time=0.8))),
                  con.lose(2, run_time=1.2),
                  con.sag(depth=0.9, run_time=2.5),
                  cues=("the gradual diminution of the Circular class", "may soon become more rapid",
                        "no longer able to produce a Chief Circle",
                        "the Constitution of Flatland must fall"))

    # Shot 7 ─ the decree (s12.040 to s12.043); shot 8 ─ the Male Sex (s12.044) ────────
    def shot_decree(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        rows = (1.8, 0.2, -1.4)
        apartments = [world.apartment(p(-3.4, y), WEST, length=2.4) for y in rows]
        women = [fg.Woman(heading=EAST).move_to(a.anchor) for a in apartments]
        tablets = [world.tablet(p(-2.4, y), length=1.6, marks=10, seed=k) for k, y in enumerate(rows)]
        chief = fg.character("chief_circle").move_to(p(3.4, 2.6))
        decree = cards.official("Decree of the Chief Circle",
                                ["since women are deficient in Reason but abundant in Emotion, they "
                                 "ought no longer to be treated as rational, nor receive any mental "
                                 "education."], width=6.0, numbered=False).move_to(p(3.2, -0.5))
        years_n = dg.counter(300, p(-6.0, 3.45), align="right")
        caption = st.text("years ago", 36, italic=True, color=st.STONE)
        caption.next_to(years_n, m.RIGHT, buff=0.22)
        years_n.set_value(0)
        # the singular for the count down of s12.042, which passes "1 year ago" (dg.agree):
        # on the plural's left edge and baseline, hidden until the counter shows 1 (not given
        # to s12.041's count, whose fade-in a pair would hold at the opacity it began with)
        caption_one = st.text("year ago", 36, italic=True, color=st.STONE)
        caption_one.shift(caption.get_corner(m.DL) - caption_one.get_corner(m.DL))
        caption_one.set_fill(opacity=0.0)
        self.add(caption_one)
        # the men's room, east of the frame since the cut (shot 8)
        men_walls = world.Lines([[p(8.0, 2.2), p(12.4, 2.2), p(12.4, -1.4), p(8.0, -1.4)]], role="wall")
        men = [fg.character("square", heading=WEST).move_to(p(9.0, 0.8)),
               fg.make("pentagon", heading=WEST).move_to(p(10.4, -0.4)),
               fg.make("hexagon", heading=WEST).move_to(p(11.4, 1.0))]
        self.add(men_walls, *men)

        self.line("s12.040",
                  m.AnimationGroup(*(m.Create(a) for a in apartments),
                                   m.LaggedStart(*(w.appear() for w in women), lag_ratio=0.2),
                                   *(m.FadeIn(t) for t in tablets)),
                  m.LaggedStart(*(m.Indicate(t, scale_factor=1.0, color=st.EDGE) for t in tablets),
                                lag_ratio=0.2),
                  cues=("One other word of warning", "our relations with Women"))
        self.line("s12.041",
                  m.AnimationGroup(m.FadeIn(years_n), m.FadeIn(caption),
                                   years_n.count_to(300, run_time=1.8)),
                  chief.appear(),
                  m.FadeIn(decree, lag_ratio=0.02, run_time=1.5),
                  m.Indicate(decree, scale_factor=1.04, color=st.EDGE),
                  cues=("About three hundred years ago", "decreed by the Chief Circle",
                        "since women are deficient in Reason", "nor receive any mental education"))

        husband = fg.make("square", heading=WEST).move_to(p(-1.6, 0.2))
        h_marks = right_marks(husband)
        count = dg.readout("4", p(-1.6, 0.98))
        self.line("s12.042",
                  m.LaggedStart(*(m.FadeOut(t, shift=p(0.6, 0)) for t in tablets), lag_ratio=0.25),
                  m.Succession(m.AnimationGroup(husband.appear(), m.FadeIn(h_marks), m.FadeIn(count)),
                               m.Wait(0.8), m.FadeOut(count)),
                  years_n.count_to(0, run_time=2.0, words=(caption_one, caption)),
                  cues=("no longer taught to read", "count the angles of their husband",
                        "during each generation"))
        self.line("s12.043",
                  m.AnimationGroup(decree.animate.set_opacity(0.6), m.FadeOut(years_n, caption, caption_one, h_marks),
                                   husband.vanish()),
                  cues=("still prevails",))
        self.line("s12.044",
                  m.AnimationGroup(self.zoom(20.0, p(3.0, 0), run_time=4.0),
                                   m.FadeOut(decree), chief.vanish()),
                  m.AnimationGroup(*(f.luster_to(1.15) for f in men)),
                  cues=("this policy", "the Male Sex"))

    # Shot 9 ─ two languages (s12.045 to s12.050); shot 10 ─ the door (s12.051) ─────────
    def shot_languages(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        split = m.VGroup(dg.segment(p(0, -3.8), p(0, 0.2)), dg.segment(p(0, 1.4), p(0, 3.8)))
        wife = fg.character("wife", heading=EAST).move_to(p(-4.0, 0.8))
        square = fg.character("square", heading=WEST).move_to(p(-1.6, 0.8))
        pentagon = fg.make("pentagon", heading=WEST).move_to(p(3.8, 1.4))
        hexagon = fg.make("hexagon", heading=WEST).move_to(p(4.0, 0.1))
        boy = fg.make("hexagon", R=0.30, heading=NORTH).move_to(p(5.6, 0.7))
        volume = world.tablet(p(6.0, -2.6), length=0.8, marks=6, bundle=5)
        words = ("love", "duty", "right", "wrong", "pity", "hope")
        ys = [-0.9 - 0.45 * k for k in range(6)]

        def word_at(text: str, x: float, y: float, color=None, opacity: float = 1.0) -> m.Mobject:
            """A word left-aligned at x with its x-height centered on y, so the words of a
            row share a baseline whatever their ascenders and descenders. It is set between
            two x's in one `st.text_lines` call, whose baselines are exactly one leading apart
            (a word centered by its own ink box, as first written, put "wrong" 5 px high and
            "pity" 5 px low)."""
            rows = st.text_lines(["x", text, "x"], 36, align="left", italic=True,
                                 color=st.EDGE if color is None else color, opacity=opacity)
            above, word, below = rows
            rows.remove(word)
            mid = (float(above.get_center()[1]) + float(below.get_center()[1])) / 2
            return word.shift(p(x - float(word.get_left()[0]), y - mid))

        left = [word_at(w, -3.8, y) for w, y in zip(words, ys)]
        right_at = [word_at(w, 0.5, y).get_center() for w, y in zip(words, ys)]

        # the split frame comes in on the line's first words (cued on "as things now are",
        # 2.2 s in, the cut opened on bare ground until then)
        self.line("s12.045",
                  m.AnimationGroup(m.Create(split), wife.appear(), square.appear(), pentagon.appear(),
                                   hexagon.appear(), boy.appear()),
                  m.Indicate(split, scale_factor=1.0, color=st.EDGE),
                  m.Succession(square.turn_by(np.pi / 2), square.turn_by(-np.pi / 2)),
                  cues=("For the consequence is that", "bi-lingual", "bi-mental existence"))
        self.line("s12.046",
                  square.speak(),
                  *(m.FadeIn(w, shift=p(0, 0.1)) for w in left),
                  cues=("With the Women", "love", "duty", "right", "wrong", "pity", "hope"))
        # the column is copied across the rule: each copy comes in on its word and slides over
        # (m.TransformFromCopy made ManimGX show the right column from the line's start)
        right = [w.copy() for w in left]
        copy_across = m.LaggedStart(*(m.Succession(m.FadeIn(r, run_time=0.05),
                                                   r.animate(run_time=1.1).move_to(q))
                                      for r, q in zip(right, right_at)), lag_ratio=0.1)
        self.line("s12.047",
                  square.walk_to(p(1.6, 0.8), speed=fg.HURRY, end_heading=EAST),
                  m.FadeIn(volume),
                  copy_across,
                  cues=("among ourselves", "in our books", "an entirely different vocabulary"))

        benefits = word_at("the anticipation of benefits", 0.5, ys[0], color=st.STONE)
        necessity = word_at("necessity", 0.5, ys[1], color=st.STONE)
        fitness = word_at("fitness", necessity.get_right()[0] + 0.35, ys[1], color=st.STONE)
        # each bar on its row's x-height middle, where its word's ink box was centered
        bars = [st.dashed(p(w.get_left()[0], y), p(w.get_right()[0], y))
                for w, y in zip(right[2:], ys[2:])]
        # each word crossfades into its equivalent in place (m.FadeTransform made ManimGX show
        # "the anticipation of benefits" and "necessity" over "love" and "duty" from the line's
        # start)
        self.line("s12.048",
                  m.AnimationGroup(m.FadeOut(right[0]), m.FadeIn(benefits)),
                  m.AnimationGroup(m.FadeOut(right[1]), m.FadeIn(necessity)),
                  m.FadeIn(fitness),
                  m.AnimationGroup(*(m.FadeOut(w) for w in right[2:]), *(m.FadeIn(b) for b in bars)),
                  cues=("then becomes", "necessity", "fitness", "correspondingly transmuted"))

        cross = square.walk_to(p(-1.6, 0.8), speed=fg.HURRY, end_heading=WEST)
        t_cross = offset(self, "s12.049", "among Women")
        t_def = offset(self, "s12.049", "the utmost deference")
        wait = max(1.0, t_cross + float(cross.run_time) + 0.05 - t_def)
        start = square.centroid()
        square.move_to(p(-1.6, 0.8))  # the step back is planned from where it begins
        step = square.walk_to(p(-1.3, 0.8), speed=0.4, turn=False)
        square.move_to(start)
        ghost = fg.character("chief_circle").move_to(p(-2.8, 3.0)).hypothetical()
        self.line("s12.049",
                  cross,
                  m.Succession(m.Wait(wait), m.AnimationGroup(square.eye_to(0.85), step)),
                  wife.eye_to(1.2),
                  m.FadeIn(ghost),
                  cues=("among Women", "the utmost deference", "they fully believe",
                        "the Chief Circle Himself"))

        mindless = word_at("mindless organisms", 0.5, -3.65, color=st.STONE, opacity=0.8)
        self.line("s12.050",
                  m.AnimationGroup(wife.turn_to(WEST),
                                   square.walk_to(p(1.6, 0.8), speed=fg.HURRY, end_heading=EAST)),
                  m.AnimationGroup(pentagon.speak(), hexagon.speak()),
                  boy.turn_to(WEST),
                  m.FadeIn(mindless),
                  cues=("behind their backs", "spoken of", "by all except the very young",
                        "mindless organisms"))

        door_line = dg.segment(p(0, 0.2), p(0, 1.4), px=2.0)
        wall = st.shot().sw(2.0)
        self.line("s12.051",
                  m.AnimationGroup(m.FadeOut(*left, benefits, necessity, fitness, *bars, mindless,
                                             volume, ghost),
                                   *(seg.animate.set_stroke(width=wall) for seg in split)),
                  m.Create(door_line),
                  cues=("Our Theology also", "our Theology elsewhere"))

    # Shot 11 ─ the boy of three (s12.052a to s12.053) ──────────────────────────────────
    def _schoolhouse(self) -> tuple[world.House, m.VGroup, list[m.Mobject]]:
        house = world.House(p(0, 0.6), R=3.5)
        roof_x = 0.2
        top = 4.1 - roof_x * (4.1 - 1.68) / 3.33  # where the partition meets the roof's east slope
        partition = world.Lines([[p(roof_x, -2.23), p(roof_x, -0.95)], [p(roof_x, -0.25), p(roof_x, top)]],
                                role="partition")
        wall_dir = _unit(p(-2.06, -2.23) - p(-3.33, 1.68))
        tablets = []
        for y in (-1.2, -1.8):
            t = (y - 1.68) / wall_dir[1]
            q = p(-3.33, 1.68) + t * wall_dir + 0.38 * p(-wall_dir[1], wall_dir[0])  # inside
            tablets.append(world.tablet(q, length=0.5, angle=float(np.arctan2(wall_dir[1], wall_dir[0])),
                                        marks=5, seed=int(10 * -y)))
        return house, partition, tablets

    def shot_threshold(self) -> None:
        self.clear_shot()
        # the frame centered on the house (y −2.23 to 4.1): centered at y 0.2, as the script
        # has it, the roof's apex stood on the frame's top edge and crossed it as it breathed
        self.shot(p(0, 0.8), st.ROOM)
        house, partition, school_tablets = self._schoolhouse()
        mother = fg.Woman(heading=WEST).move_to(p(1.7, -0.6))
        boy = fg.make("hexagon", R=0.22, heading=EAST).move_to(p(0.75, -0.6))
        teacher = fg.make("pentagon", heading=EAST).move_to(p(-2.3, 1.5))
        love = st.text("love", 36, italic=True, color=st.EDGE).move_to(p(1.3, 1.1))
        necessity = st.text("necessity", 36, italic=True, color=st.STONE).move_to(p(-1.0, 1.1))
        # the house comes in on the line's first words (cued on "this double training", 1.9 s
        # in, the cut opened on bare ground until then)
        self.line("s12.052a",
                  m.AnimationGroup(m.Create(house), m.Create(partition), mother.appear(), boy.appear(),
                                   teacher.appear(), *(m.FadeIn(t) for t in school_tablets)),
                  m.AnimationGroup(m.FadeIn(love), m.FadeIn(necessity)),
                  m.AnimationGroup(love.animate.shift(p(0, -0.9)),
                                   necessity.animate.shift(p(0, -0.9)).set_color(st.EDGE)),
                  cues=("Now my humble fear", "in language as well as in thought",
                        "too heavy a burden upon the young"))
        age = dg.readout("3 years", p(1.2, -1.5))
        self.line("s12.052b",
                  m.FadeIn(age),
                  m.AnimationGroup(boy.walk_to(p(0.2, -0.6), speed=fg.STROLL), m.FadeOut(age)),
                  love.animate.set_opacity(0.3),
                  cues=("at the age of three years old", "taken from the maternal care",
                        "unlearn the old language"))
        nurse = fg.Woman(heading=WEST).move_to(p(1.7, -1.4))
        self.line("s12.053",
                  m.AnimationGroup(boy.turn_to(EAST), love.animate.set_opacity(1.0),
                                   necessity.animate.set_opacity(0.3)),
                  nurse.appear(),
                  m.AnimationGroup(boy.turn_to(WEST), love.animate.set_opacity(0.3),
                                   necessity.animate.set_opacity(1.0),
                                   m.Succession(m.Wait(2.05), boy.walk_to(p(-0.6, -0.6), speed=fg.STROLL))),
                  cues=("except for the purpose of repeating it", "their Mothers and Nurses",
                        "the vocabulary and idiom of science"))

    # Shot 12 ─ a weaker grasp (s12.054) ─────────────────────────────────────────────────
    def shot_grasp(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        R = 3.0 / np.sqrt(3)

        def corners(c: np.ndarray) -> list[np.ndarray]:
            return [c + R * _u(a) for a in (NORTH, NORTH + 2 * np.pi / 3, NORTH + 4 * np.pi / 3)]

        L = corners(p(-3.4, 0.2))
        ancestral = m.VGroup(world.Lines([[L[0], L[1], L[2], L[0]]], role="diagram"),
                             dg.equal_marks(L, count=1),
                             dg.letters(L, ["A", "B", "C"]))
        Rr = corners(p(3.4, 0.2))
        short = Rr[2] + (Rr[0] - Rr[2]) * (1 - 0.25 / 3.0)
        present = m.VGroup(world.Lines([[Rr[0], Rr[1], Rr[2]]], role="diagram"),
                           st.dashed(Rr[2], short),
                           dg.equal_marks([Rr[0], Rr[1], Rr[2]], count=1, closed=False),
                           dg.letters(Rr, ["A", "B", "C"]))
        caption = st.text("three hundred years ago", 36, italic=True, color=st.STONE).move_to(p(-3.4, -1.9))
        t0 = offset(self, "s12.054", "the more robust intellect of our ancestors")
        t1 = offset(self, "s12.054", "the more robust intellect of our ancestors", "end")
        # the weak figure draws itself haltingly from the line's first words to "truth" (cued
        # on "a weakness in the grasp of mathematical truth", 2.1 s in, the cut opened on bare
        # ground until then)
        self.line("s12.054",
                  m.Create(present, run_time=5.3, rate_func=halting),
                  held(m.Create(ancestral, run_time=1.5), t1 - t0),
                  m.FadeIn(caption),
                  cues=("Already methinks I discern",
                        "the more robust intellect of our ancestors", "three hundred years ago"))

    # Shot 13 ─ a single volume; a secret slips (s12.055, s12.056) ─────────────────────
    def shot_secret(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0.8), st.ROOM)  # framed as shot 11, the roof clear of the top edge
        house, partition, school_tablets = self._schoolhouse()
        boy = fg.make("hexagon", R=0.22, heading=WEST).move_to(p(-0.9, -0.6))
        mother = fg.Woman(heading=WEST).move_to(p(1.7, -0.6))
        nurse = fg.Woman(heading=WEST).move_to(p(1.7, -1.4))
        daughter = fg.Woman(length=0.92, heading=SOUTH).move_to(p(1.5, 1.5))
        self.add(house, partition, *school_tablets, boy, mother, nurse, daughter)
        volume = world.tablet(p(2.2, 0.5), length=0.6, marks=5, bundle=4)
        self.line("s12.055",
                  m.AnimationGroup(m.FadeIn(volume), mother.face(volume)),
                  m.AnimationGroup(mother.speak(rings=2), nurse.face(mother), daughter.face(mother)),
                  m.Indicate(volume, scale_factor=1.0, color=st.EDGE),
                  cues=("a Woman should ever surreptitiously learn to read", "convey to her Sex",
                        "a single popular volume"))
        slip = st.text("necessity", 36, italic=True, color=st.STONE).move_to(p(1.05, 0.05))
        self.line("s12.056",
                  boy.walk_to(p(0.2, -0.6), speed=fg.STROLL),
                  boy.speak(rings=1),
                  m.Succession(m.FadeIn(slip, run_time=0.6), m.Wait(1.0), m.FadeOut(slip, run_time=0.6)),
                  cues=("some infant Male", "might reveal to a Mother", "the secrets of the logical dialect"))
        # docs/sound.md § 3.3: silence (bed stop, fade 2) before s12.057; the pause covers it
        self.bed_stop("music", fade=2.0, at=self.time_of("s12.056", "logical dialect.", edge="end"))

    # Shot 14 ─ the appeal (s12.057) ─────────────────────────────────────────────────────
    def shot_appeal(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0.4), st.STREET)
        square = fg.character("square", heading=NORTH).move_to(p(-1.0, 0.6))
        circles = [fg.make("priest", heading=SOUTH).move_to(p(x, 6.4)).dim(0.5) for x in (-4.0, 0.0, 4.0)]
        rooms = [world.apartment(p(x + 1.2, -5.0), WEST, length=2.4) for x in (-10, -5, 0, 5, 10)]
        women = [fg.Woman(heading=EAST).move_to(r.anchor) for r in rooms]
        self.add(square, *circles, *rooms, *women)
        self.line("s12.057", self.zoom(st.ROOM, p(0, -4.0), run_time=9.0),
                  cues=("On the simple ground",))
