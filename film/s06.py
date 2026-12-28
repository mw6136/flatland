"""§ 6, Of Recognition by Sight (script/s06.md).

film/lines/s06.json names the parts:

    "parts": [{"scene": "S06A", "first": "s06.000", "last": "s06.027c"},
              {"scene": "S06B", "first": "s06.028", "last": "s06.057"}]

S06A, ¶ 1 to ¶ 11 (the strip's showcase): the card; a street of identical lines; feeling below
and seeing above; the zones where Fog lies; the travelers in the fog with "the Nurse of arts and
Parent of sciences"; a dry country against a foggy one, three feet against two feet eleven
inches, the shape read back from the gradient, and the volume of generalities; the Merchant and
the Physician approaching; the p. 31 figures with their letters, eye-glances, and seen bars, a
sharp peak against a broad hump; practice in the street, a blind test, the Father and the Sons;
the Father side-on, mistakable for a Woman; the p. 32 figure, a hexagonal Grandson full front.

S06B, ¶ 12 to ¶ 20: the ball-room of rotating Polygons and the lesson frozen on it; Wentbridge's
Static and Kinetic professors; the crowd again, a Tradesman's, a Serf's, and your view, the strip
alone; the young graduate jostling his betters ("one ought to be a Polygon oneself."); two
apprentices; from the cradle, the Seminary, and the University's rule; the Tradesman's son; two
childhoods and the race; the Examination and the failures turned away by both; closed doors; a
dim tumult before the Statesmen ("true mercy would dictate their entire suppression"), the
proposed enactment, and one Irregular in silence.

Draft:  python tools/draft.py S06A
Mix:    python tools/check_mix.py S06A
"""

from __future__ import annotations

import math

import numpy as np
import manimgx as m

from flatland import cards
from flatland import cast
from flatland import diagram as dg
from flatland import figures as fg
from flatland import scene as _scene
from flatland import sight
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180


# ── small geometry ──────────────────────────────────────────────────────────────────────


def _v(q) -> np.ndarray:
    q = np.asarray(q, dtype=float)
    return np.array([q[0], q[1], q[2] if len(q) > 2 else 0.0])


def _u(angle: float) -> np.ndarray:
    return np.array([math.cos(angle), math.sin(angle), 0.0])


def _ang(d) -> float:
    d = _v(d)
    return float(math.atan2(d[1], d[0]))


def _wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def _hit(p1, p2, q, d) -> np.ndarray:
    """Where the line through p1 and p2 meets the line through q along the direction d."""
    p1, p2, q, d = _v(p1), _v(p2), _v(q), _v(d)
    r = p2 - p1
    a = np.array([[r[0], -d[0]], [r[1], -d[1]]])
    t, _ = np.linalg.solve(a, (q - p1)[:2])
    return p1 + t * r


class _posed:
    """Stand a figure at a pose for a moment (a context manager), to make a motion that will
    begin from there: a step of a `Succession` after another motion of the same figure, or a
    feel of a figure that will have walked up (a figure motion's run time and a feel's timing
    are planned when the call is written; they are planned again when they begin)."""

    def __init__(self, f: fg.Figure, at, heading: float | None = None) -> None:
        self.f, self.at, self.heading = f, _v(at), heading

    def __enter__(self) -> fg.Figure:
        f = self.f
        self.c0, self.h0 = f.centroid(), f.heading
        self.h1 = self.h0 if self.heading is None else self.heading
        f.rotate(self.h1 - self.h0, about_point=self.c0)
        f.shift(self.at - self.c0)
        return f

    def __exit__(self, *exc) -> None:
        self.f.shift(self.c0 - self.at)
        self.f.rotate(self.h0 - self.h1, about_point=self.c0)


def _bar_rows(eye, a, b, fig, fog: sight.Fog, n: int = 240) -> np.ndarray:
    """What an eye sees of a figure across the angle between the directions to `a` and `b`:
    the rows of a seen bar (row 0 the viewer's left, as `sight.cast` gives them)."""
    eye = _v(eye)
    da, db = _ang(_v(a) - eye), _ang(_v(b) - eye)
    diff = _wrap(db - da)
    return sight.cast(eye, da + diff / 2, sight.gather([fig]), fov=abs(diff), n=n, fog=fog)


# ── layout: keep texts clear of lines (manimgx inspect's own test) ──────────────────────


def _outlines(mobs) -> list[np.ndarray]:
    """The polylines of every visible stroked path among `mobs` (texts left out)."""
    from manimgx.cli import diagnostics as diag

    out = []
    for mob in mobs:
        if mob is None:
            continue
        for leaf in mob.family_members_with_points():
            if isinstance(leaf, m.Typst) or not isinstance(leaf, m.VMobject):
                continue
            try:
                fill = float(np.max(np.atleast_1d(leaf.get_fill_opacity())))
                stroke = float(np.max(np.atleast_1d(leaf.get_stroke_opacity())))
                width = float(np.max(np.atleast_1d(leaf.get_stroke_width())))
            except (AttributeError, ValueError):
                continue
            if stroke * width <= 0.02 and fill <= 0.2:
                continue
            o = diag.outline(leaf)
            if o is not None:
                out.append(o)
    return out


def _box(mob: m.Mobject) -> tuple[float, float, float, float]:
    pts = np.concatenate([x.points for x in mob.family_members_with_points()])[:, :2]
    (x0, y0), (x1, y1) = pts.min(axis=0), pts.max(axis=0)
    return float(x0), float(y0), float(x1), float(y1)


def _nudge(text: m.Mobject, avoid, *, reach: float = 0.7, step: float = 0.03,
           grow: float = 0.045, keep_out=(), pad: float = 0.0) -> m.Mobject:
    """Move a text to the nearest place within `reach` whose box (grown by `grow`) no line of
    `avoid` crosses and that comes no nearer than `pad` to a box of `keep_out`; leave it if
    none is found."""
    from manimgx.cli import diagnostics as diag

    lines = _outlines(avoid)
    boxes = [(b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad) for b in map(_box, keep_out)]
    x0, y0, x1, y1 = _box(text)
    best = None
    r_steps = int(reach / step)
    cands = sorted(((i * step, j * step) for i in range(-r_steps, r_steps + 1)
                    for j in range(-r_steps, r_steps + 1)), key=lambda q: q[0] ** 2 + q[1] ** 2)
    for dx, dy in cands:
        if dx * dx + dy * dy > reach * reach:
            break
        b = (x0 + dx - grow, y0 + dy - grow, x1 + dx + grow, y1 + dy + grow)
        if any(diag.crosses(o, b) for o in lines):
            continue
        if any(b[0] < k[2] and k[0] < b[2] and b[1] < k[3] and k[1] < b[3] for k in boxes):
            continue
        best = (dx, dy)
        break
    if best is not None and (best[0] or best[1]):
        text.shift(np.array([best[0], best[1], 0.0]))
    return text


def _indicate(letters: m.Mobject) -> m.Animation:
    """Each letter of a group brightens on its own (a group scaled whole would push its
    letters apart)."""
    return m.AnimationGroup(*(m.Indicate(t, color=st.EDGE) for t in letters))


# ── the ball-room's whirl (docs/library.md § 19: Crowd.whirl is scene code) ─────────────


def _whirl_motion(f: fg.Figure, v: np.ndarray, turn: float, T: float) -> m.Animation:
    """One member's whirl: it turns about its own moving center through `turn` radians
    (constant speed, eased ends) while it advances along `v` and comes back."""

    def plan(fig: fg.Figure):
        ch = fig._start()
        c0, h0 = ch.c.copy(), ch.h

        def pose(t: float):
            s = 0.5 - 0.5 * math.cos(2 * math.pi * min(1.0, max(0.0, t / T)))
            return c0 + v * s, h0 + turn * fg._ramped(t / T)

        ch._add(T, pose)
        ch.c, ch.h = c0.copy(), h0 + turn
        return ch

    return f._move(plan)


def whirl(members, duration: float, *, spin=(0.4, 1.2), reach: float = 1.0, seed: int = 0,
          area=None, others=(), gap: float = 0.15) -> m.Animation:
    """The ball-room (§ 6: "rotating, advancing or retreating ... moving in different
    directions"; script/s06.md LR6): each member turns about its own center at its own rate
    (rad/s drawn from `spin`, either sign) while it advances along a seeded straight leg of up
    to `reach` and retreats again, staying at least `gap` clear of the others, of `others`
    (figures or (point, radius) pairs), and inside `area`. One tween a member; it ends where it
    began, so successive whirls keep the room's arrangement.
    """
    rng = np.random.default_rng(seed)
    members = list(members)
    pos = [f.centroid() for f in members]
    rad = [f.radius() for f in members]
    obst = []
    for o in others:
        if isinstance(o, fg.Figure):
            obst.append((o.centroid(), o.radius()))
        else:
            obst.append((_v(o[0]), float(o[1])))
    moves: list[np.ndarray] = []
    anims = []

    def clear(i: int, vi: np.ndarray) -> bool:
        if area is not None:
            q = pos[i] + vi
            x0, y0, x1, y1 = area
            for qq in (pos[i], q):
                if not (x0 + rad[i] <= qq[0] <= x1 - rad[i] and y0 + rad[i] <= qq[1] <= y1 - rad[i]):
                    return False
        for j in range(len(members)):
            if j == i:
                continue
            vj = moves[j] if j < len(moves) else np.zeros(3)
            w = pos[i] - pos[j]
            u = vi - vj
            uu = float(u[:2] @ u[:2])
            b = 0.0 if uu < 1e-12 else min(1.0, max(0.0, -float(w[:2] @ u[:2]) / uu))
            if np.linalg.norm((w + u * b)[:2]) < rad[i] + rad[j] + gap:
                return False
        for c, r in obst:
            w = pos[i] - c
            uu = float(vi[:2] @ vi[:2])
            b = 0.0 if uu < 1e-12 else min(1.0, max(0.0, -float(w[:2] @ vi[:2]) / uu))
            if np.linalg.norm((w + vi * b)[:2]) < rad[i] + r + gap:
                return False
        return True

    for i, f in enumerate(members):
        chosen = np.zeros(3)
        for attempt in range(60):
            amp = reach * rng.uniform(0.35, 1.0) * (1.0 if attempt < 30 else 0.5)
            vi = amp * _u(rng.uniform(-np.pi, np.pi))
            if clear(i, vi):
                chosen = vi
                break
        moves.append(chosen)
        rate = rng.uniform(*spin) * (1.0 if rng.random() < 0.5 else -1.0)
        f.__dict__["_whirl_sign"] = 1.0 if rate > 0 else -1.0  # its last turning (s06.031b's arrows)
        anims.append(_whirl_motion(f, chosen, rate * duration, duration))
    return m.AnimationGroup(*anims) if anims else m.Wait(duration)


def room_wash(center, inradius: float, sides: int, *, opacity: float = 0.08, soft: float = 0.6,
             inset: float = 0.12, seed: int = 6) -> world.FogWash:
    """A fog wash that fills a regular room (a side facing South, as `world.building` lays
    them) and fades out just inside its walls: `world.FogWash` is always a rectangle, and
    inside the twelve-sided Seminary room (s06.047b) it read as a box. The wash's noise is
    kept; its alpha is multiplied by a soft mask of the polygon, `soft` u wide, ending
    `inset` u inside the walls. Not for drifting or `roll_in` (the mask is not carried)."""
    c = _v(center)
    R = inradius / math.cos(math.pi / sides)
    fog = world.FogWash((c[0] - R, c[1] - R, c[0] + R, c[1] + R), opacity=opacity, seed=seed)
    rgba = np.array(fog._rgba, copy=True)
    h, w = rgba.shape[:2]
    x0, y0, x1, y1 = fog._area
    xs = x0 + (np.arange(w) + 0.5) * (x1 - x0) / w
    ys = y1 - (np.arange(h) + 0.5) * (y1 - y0) / h
    X, Y = np.meshgrid(xs - c[0], ys - c[1])
    depth = np.full((h, w), np.inf)
    for k in range(sides):
        a = -np.pi / 2 + 2 * np.pi * k / sides  # each side's outward normal
        depth = np.minimum(depth, inradius - (X * math.cos(a) + Y * math.sin(a)))
    t = np.clip((depth - inset) / soft, 0.0, 1.0)
    mask = t * t * (3 - 2 * t)
    rgba[..., 3] = np.round(rgba[..., 3] * mask).astype(np.uint8)
    rgba.flags.writeable = False
    fog.paint = fog.paint.but(texture=rgba)
    fog._rgba = rgba
    return fog


def _child(kind: str, heading: float) -> fg.Figure:
    """A poor child (§ 6, ¶ 16 and ¶ 17): a small Triangle or Square (R 0.35), or a little
    Working Man (an Isosceles of 4° with sides 0.7), lite."""
    if kind == "workman":
        return fg.make("workman", side=0.7, heading=heading, lite=True)
    return fg.make(kind, R=0.35, heading=heading, lite=True)


def part_from(members, around, radius: float, area, *, others=(), run_time: float = 1.2,
              gap: float = 0.12) -> m.Animation:
    """The betters glide straight away from `around` until they stand `radius` clear of it
    (each by its own radius), as far as `area` (x0, y0, x1, y1, for the centers) allows and
    no nearer than `gap` to `others` (the figures that stay) or to one another: a ring of
    empty floor (s06.036c)."""
    c = _v(around)
    x0, y0, x1, y1 = area
    finals = {id(f): f.centroid() for f in members}
    stay = [(o.centroid(), o.radius()) for o in others if all(o is not f for f in members)]
    anims = []
    for f in members:
        q = f.centroid()
        d = q - c
        n = float(np.linalg.norm(d[:2]))
        e = d / n if n > 1e-6 else _u(f.heading)
        need = radius + f.radius() - n
        if need <= 0.02:
            continue
        lim = need
        for k, lo, hi in ((0, x0, x1), (1, y0, y1)):
            if e[k] > 1e-9:
                lim = min(lim, (hi - q[k]) / e[k])
            elif e[k] < -1e-9:
                lim = min(lim, (lo - q[k]) / e[k])
        r = f.radius()
        while lim > 0.02:
            q1 = q + e * lim
            if (all(np.linalg.norm((q1 - c2)[:2]) >= r + r2 + gap for c2, r2 in stay)
                    and all(np.linalg.norm((q1 - finals[id(g)])[:2]) >= r + g.radius() + gap
                            for g in members if g is not f)):
                break
            lim -= 0.04
        if lim > 0.02:
            finals[id(f)] = q + e * lim
            anims.append(f.animate(run_time=run_time).shift(e * lim))
    return m.AnimationGroup(*anims) if anims else m.Wait(run_time)


def turn_arrow(center, radius: float, a0: float, sweep: float) -> m.VGroup:
    """A short curved arrow round a figure showing which way it turns (s06.031b: three arcs
    with a tick): a `STONE` arc from angle `a0` through `sweep` radians, a small open head."""
    n = 18
    pts = [_v(center) + radius * _u(a0 + sweep * k / n) for k in range(n + 1)]
    arc = st.polyline(pts, px=1.5)
    end = pts[-1]
    tangent = _u(a0 + sweep + (np.pi / 2 if sweep > 0 else -np.pi / 2))
    side = np.array([-tangent[1], tangent[0], 0.0])
    size = 0.12
    head = st.polyline([end - tangent * size + side * size * 0.6, end,
                        end - tangent * size - side * size * 0.6], px=1.5)
    return m.VGroup(arc, head)


def passing(f: fg.Figure, a, b, look, speed: float, *, delay: float = 0.0) -> m.Animation:
    """A passer glides from `a` to `b` at a constant `speed` and, as it passes `look`, turns
    its front to it and back (s06.039: each turning his front to the boy as he passes): one
    tween, so passers can follow one another closely."""
    a, b, look = _v(a), _v(b), _v(look)
    D = float(np.linalg.norm((b - a)[:2]))
    T = D / speed
    e = (b - a) / D
    h_walk = _ang(e)
    t_mid = float(np.clip(np.dot(look - a, e) / speed, 0.6, T - 0.6))
    turn = _wrap(_ang(look - (a + e * t_mid * speed)) - h_walk)
    width = 1.1

    def plan(fig: fg.Figure):
        ch = fig._start()
        if delay > 0:
            ch.hold(delay)

        def pose(t: float):
            x = (t - t_mid) / width
            bump = math.exp(-x * x * 2.2)
            return a + e * speed * t, h_walk + turn * bump

        ch._add(T, pose)
        ch.c, ch.h = b.copy(), h_walk
        return ch

    f.move_to(a)
    f.rotate(h_walk - f.heading, about_point=f.centroid())
    return f._move(plan)


# ── the part's common helpers ───────────────────────────────────────────────────────────


class _S06(FlatScene):
    """The section's two parts share their timing helpers."""

    section = "s06"

    def _speech(self, lid: str):
        ln = self.book[lid]
        return self.speech(ln.text, cast.voice(ln.speaker))

    def _left(self, lid: str, phrase: str | None = None, margin: float = 0.08) -> float:
        """Seconds from a phrase of a line (None: its start) to the end of its speech, less a
        margin: what an animation begun there may last without holding the line."""
        sp = self._speech(lid)
        total = _scene._held(sp)
        start = 0.0 if phrase is None else _scene._phrase_time(sp.words, phrase, "start", lid)
        return max(0.4, total - start - margin)

    def _fit(self, make, budget: float, speed: float, top: float = fg.HURRY):
        """An animation `make(speed)` at `speed`, or faster (up to `top`) if it would outlast
        `budget` seconds."""
        anim = make(speed)
        s = speed
        while float(anim.run_time) > budget and s < top - 1e-9:
            s = min(top, s * 1.06)
            anim = make(s)
        return anim

    def plan_blind(self, on: bool, *, run_time: float = 1.2) -> m.Animation:
        """`FlatMixin.blind` (script/s06.md LR5) as a world rectangle of the bare ground, 1.3
        times the frame, at z 19: over the plan, under the strip's backing. The library's blind
        is a static member of the screen layer, and its fill tween, played in a breathing line,
        left it behind the frame and moved the ground's lift with it: after s06.022 a band of
        bare background 18 px tall (at 1080p) stayed at the frame's top until the next cut
        (library_issues). A world rectangle is not in the frame's family, and the breath never
        reaches its edges."""
        rect = getattr(self, "_world_blind", None)
        if rect is None or rect not in self.mobjects:
            rect = m.Rectangle(width=1.3 * self._frame_width(), height=1.3 * self._frame_height(),
                               stroke_width=0)
            rect.set_fill(getattr(self, "background", st.GROUND), opacity=0.0)
            rect.move_to(self._frame_center()).set_z_index(19)
            self.add(rect)
            self._world_blind = rect
        alpha = 1.0 if on else 0.0
        return m.Transform(rect, keys=(None, lambda r: r.set_fill(opacity=alpha)), run_time=run_time)


# ── S06A ────────────────────────────────────────────────────────────────────────────────


class S06A(_S06):
    """¶ 1 to ¶ 11: the strip's showcase, from the street of identical lines to the hexagonal
    Grandson full front (script/s06.md, Part S06A)."""

    start_width = st.STREET
    start_center = (-567.0, 58.0)

    def construct(self) -> None:
        # ── Shot A1: the card (s06.000) ────────────────────────────────────────────────
        self.part_open()  # card_flat, the § 6 card, the title read

        # ── Shot A2: a street of identical lines (¶ 1) ─────────────────────────────────
        town = world.TOWN.build((-600, 30, -534, 100), detail="plan")
        square = fg.character("square", heading=NORTH).move_to(p(-567.0, 54.6))
        pentagon = fg.make("pentagon", heading=SOUTH, lite=True).move_to(p(-565.2, 66.0))
        tradesman = fg.make("tradesman", heading=SOUTH, lite=True).move_to(p(-568.8, 66.0))
        hexagon = fg.make("hexagon", heading=SOUTH, lite=True).move_to(p(-565.4, 69.0))
        workman = fg.make("workman", heading=SOUTH, lite=True).move_to(p(-568.6, 69.0))
        gentleman = fg.make("square", heading=SOUTH, lite=True).move_to(p(-567.0, 66.6))
        passersby = [pentagon, tradesman, hexagon, workman, gentleman]
        self.beat(0.5, m.FadeIn(town, run_time=0.5), square.appear(run_time=0.5),
                  *(f.appear(run_time=0.5) for f in passersby))
        strip = self.sight(square, fog=sight.FOG_STREET, label="the Square's view")

        # docs/sound.md § 3.3: from s06.001, carried to S06B; ducked 12 dB under the voice (the
        # default 9 left it 12.8 LU under it in s06.016, check_mix asks 15)
        self.bed("bed_plane", carry=True, depth=12)
        self.line("s06.001",
                  m.AnimationGroup(strip.show(), pentagon.walk_to(p(-565.2, 63.2)),
                                   tradesman.walk_to(p(-568.8, 63.2))),
                  cues=("I am about to appear",), pause=0)
        self.beat(1.0, pentagon.walk_to(p(-565.2, 62.2)), tradesman.walk_to(p(-568.8, 62.2)))
        b1 = self._left("s06.002", "all figures in Flatland")
        b2 = self._left("s06.002", "it was added or implied")
        # out by the bottom edge: at y 49 the Pentagon's back side stayed in the breathing frame
        self.line("s06.002",
                  m.AnimationGroup(
                      self._fit(lambda s: pentagon.walk_to(p(-565.2, 48.3), speed=s), b1, fg.WALK),
                      self._fit(lambda s: tradesman.walk_to(p(-568.8, 48.3), speed=s), b1, fg.WALK)),
                  m.AnimationGroup(
                      self._fit(lambda s: hexagon.walk_to(p(-565.4, 60.4), speed=s), b2, fg.WALK),
                      self._fit(lambda s: workman.walk_to(p(-568.6, 60.4), speed=s), b2, fg.WALK)),
                  cues=("all figures in Flatland", "it was added or implied"))
        # the zoom begins with the walks: a zoom begun while a figure moves stops the motion
        # (ManimGX's takeover rule through the zoom's restroke; library_issues). The Hexagon and
        # the workman end below the ROOM frame's bottom edge (52.3), not on it.
        b3 = self._left("s06.003", "yet now")
        self.line("s06.003",
                  m.AnimationGroup(
                      self._fit(lambda s: gentleman.walk_to(p(-567.0, 59.0), speed=s), b3, fg.WALK),
                      self._fit(lambda s: hexagon.walk_to(p(-565.4, 51.3), speed=s), b3, fg.WALK),
                      self._fit(lambda s: workman.walk_to(p(-568.6, 51.3), speed=s), b3, fg.WALK),
                      self.zoom(st.ROOM, p(-567.0, 56.3), run_time=3.0)),
                  square.eye_to(1.3),
                  cues=("yet now", "the sense of sight"), pause=0)
        self.beat(1.2, self.unsight())

        # ── Shot A3: feeling below, seeing above (¶ 2) ─────────────────────────────────
        self.clear_shot()
        self.shot(p(-567.0, 80.0), st.ROOM)
        town = world.TOWN.build((-590, 60, -544, 100), detail="plan")
        square = fg.character("square", heading=EAST).move_to(p(-573.0, 79.6))
        workman = fg.make("workman", heading=EAST).move_to(p(-570.4, 78.4))
        tradesman = fg.make("tradesman", heading=WEST).move_to(p(-566.0, 78.4))
        soldier_1 = fg.make("soldier", heading=EAST).move_to(p(-562.8, 78.0))
        soldier_2 = fg.make("soldier", heading=WEST).move_to(p(-561.2, 78.0))
        pentagon = fg.make("pentagon", heading=EAST).move_to(p(-572.4, 81.2))
        hexagon = fg.make("hexagon", heading=WEST).move_to(p(-561.6, 82.6))
        self.add(town, square, workman, tradesman, soldier_1, soldier_2, pentagon, hexagon)
        self.line("s06.004", workman.feel(tradesman, sound=False),
                  soldier_1.feel(soldier_2, sound=False),
                  cues=("Recognition by Feeling", "this qualification"))
        cones = m.VGroup(sight.SightCone(pentagon), sight.SightCone(hexagon))
        b = self._left("s06.005", "the higher classes")
        self.line("s06.005",
                  m.AnimationGroup(
                      self._fit(lambda s: pentagon.walk_to(p(-566.4, 81.2), speed=s), b, fg.WALK),
                      self._fit(lambda s: hexagon.walk_to(p(-567.6, 82.6), speed=s), b, fg.WALK),
                      m.FadeIn(cones),
                      self.zoom(st.STREET, p(-567.0, 80.0), run_time=2.4)),
                  cues=("the higher classes",), pause=0)
        self.beat(1.2, m.FadeOut(cones, run_time=0.8))

        # ── Shot A4: the Nurse of arts, where the Fog lies (¶ 3: s06.006) ──────────────
        self.clear_shot()
        self.shot(p(0.0, 0.4), st.ROOM)
        band = st.polyline([p(-6.2, -1.4), p(6.2, -1.4), p(6.2, 3.4), p(-6.2, 3.4), p(-6.2, -1.4)],
                           px=1.5)
        torrid_line = st.dashed(p(-6.2, -0.3), p(6.2, -0.3))
        torrid_label = st.text("Torrid Zones", 32, smallcaps=True).move_to(p(0.0, -0.85))
        torrid_outline = st.polyline([p(-6.2, -1.4), p(6.2, -1.4), p(6.2, -0.3), p(-6.2, -0.3),
                                      p(-6.2, -1.4)], px=1.5)
        # unseen but for its flash on "the torrid zones": an `m.Indicate` of a path that no
        # animation brings in had ManimGX add it whole at the play's start, so it stood from the
        # cut, before the band, and its solid top edge filled the torrid line's dashes
        torrid_outline.set_stroke(opacity=0.0)
        fog = world.FogWash((-6.2, -0.3, 6.2, 3.4), opacity=0.12)
        xs = [(k - 5.5) * 0.42 for k in range(12)]
        months = m.VGroup(*(st.polyline([p(x - 0.15, -2.55), p(x + 0.15, -2.55), p(x + 0.15, -2.25),
                                         p(x - 0.15, -2.25), p(x - 0.15, -2.55)], px=1.5)
                            for x in xs))
        foggy = [0, 1, 2, 3, 4, 8, 9, 10, 11]  # every month but the three of summer
        fog_months = [m.Square(side_length=0.30, stroke_width=0, fill_color=st.EDGE,
                               fill_opacity=0.15).move_to(p(xs[k], -2.4)) for k in foggy]
        self.bed("fog", layer="ambience", carry=True)  # docs/sound.md: from s06.006, carried
        self.add(torrid_outline)
        self.line("s06.006",
                  m.AnimationGroup(m.Create(band), m.Create(torrid_line)),
                  fog.roll_in(run_time=3.0),
                  m.Succession(m.Create(months, run_time=1.0),
                               m.LaggedStart(*(m.FadeIn(mo) for mo in fog_months), lag_ratio=0.15)),
                  m.AnimationGroup(m.FadeIn(torrid_label),
                                   torrid_outline.animate(rate_func=m.there_and_back, run_time=1.0)
                                   .set_stroke(st.EDGE, opacity=1.0)),
                  cues=("That this power exists", "the result of Fog", "the greater part of the year",
                        "the torrid zones"))

        # ── Shot A5: a blessing scarcely inferior to air (¶ 3: s06.007, s06.008) ───────
        # framed 0.6 u north of the script's center: the quotation's band (y 526.9 to 527.9)
        # came within 15 px of the frame's top edge, and the breath could carry it to the edge
        self.clear_shot()
        self.shot(p(-700.0, 520.6), st.STREET)
        trees = m.VGroup(*(world.tree(p(x, y), height=h, seed=k) for k, (x, y, h) in enumerate(
            [(-712, 514, 3.0), (-708, 523, 2.4), (-703, 512, 3.5), (-696, 518, 3.0),
             (-690, 512, 4.0), (-686, 521, 3.0), (-714, 524, 2.2), (-693, 524, 2.4)])))
        square = fg.character("square", heading=EAST).move_to(p(-713.0, 520.5))
        t_trades = fg.make("tradesman", heading=WEST).move_to(p(-685.5, 517.0))
        t_pent = fg.make("pentagon", heading=NORTH).move_to(p(-699.5, 511.9))
        t_work = fg.make("workman", heading=WEST).move_to(p(-685.5, 519.5))
        travels = [(square, [p(-708.5, 520.5), p(-705.0, 518.5)]),
                   (t_trades, [p(-693.5, 517.0)]),
                   (t_pent, [p(-699.5, 520.5)]),
                   (t_work, [p(-692.5, 519.5)])]
        fog = world.FogWash((-716.5, 510.5, -683.5, 530.0), opacity=0.10)  # past the frame
        self.add(trees, fog, square, t_trades, t_pent, t_work)
        b = self._left("s06.007")
        walks = [self._fit(lambda s, t=t, path=path: t.walk(path, speed=s), b, fg.STROLL, fg.WALK)
                 for t, path in travels]
        self.line("s06.007",
                  m.AnimationGroup(self.quote("the Nurse of arts and Parent of sciences",
                                              at=p(-700.0, 527.4), width=10.6),
                                   fog.drift(15.0), *walks),
                  cues=("That which is with you in Spaceland",))
        self.line("s06.008",
                  m.AnimationGroup(self.zoom(st.ROOM, square.centroid(), run_time=2.5),
                                   fog.drift(self._left("s06.008"))),
                  cues=("But let me explain",))

        # ── Shot A6: dry, then foggy; one inch; the inference; a volume (¶ 4, ¶ 5) ─────
        self.clear_shot()
        self.shot(p(0.0, 0.6), st.ROOM)
        Y = 1.0  # the line of sight
        square = fg.character("square", heading=EAST).move_to(p(-4.6, Y))
        eye = square.eye_point()
        stranger = fg.make("hexagon", heading=WEST).move_to(p(-0.518, Y))
        corner = stranger.front()
        upper = stranger.vertices()[-1]  # the corner after the front, clockwise: upper front side
        point_36 = corner + 0.178 * (upper - corner) / np.linalg.norm(upper - corner)
        ruler = dg.ruler(p(-4.2, Y - 0.70), p(-0.86, Y - 0.70), inches=True)
        line_36 = dg.sight_line(eye, point_36)
        line_35 = dg.sight_line(eye, corner)
        dot_36 = m.Dot(point_36, radius=0.035, color=st.EDGE)
        dot_35 = m.Dot(corner, radius=0.035, color=st.EDGE)
        MY = 2.4  # the brightness meter's scale

        def mx(v: float) -> float:
            return 2.0 + 4.0 * (v - 0.20) / 0.06

        meter_scale = m.VGroup(dg.segment(p(2.0, MY), p(6.0, MY)),
                               *(dg.segment(p(mx(0.20 + 0.01 * k), MY - 0.07),
                                            p(mx(0.20 + 0.01 * k), MY + 0.07)) for k in range(7)))
        meter_labels = m.VGroup(dg.readout("0.20", p(1.48, MY)), dg.readout("0.26", p(6.52, MY)))
        v36 = float(sight.brightness(np.linalg.norm(point_36 - eye), 1.0, sight.FOG_DENSE))
        v35 = float(sight.brightness(np.linalg.norm(corner - eye), 1.0, sight.FOG_DENSE))
        needle_36 = m.VGroup(dg.segment(p(mx(v36), MY - 0.25), p(mx(v36), MY + 0.25), px=3,
                                        color=st.EDGE),
                             dg.readout("3 ft", p(mx(v36), MY + 0.50)))
        needle_35 = m.VGroup(dg.segment(p(mx(v35), MY - 0.25), p(mx(v35), MY + 0.25), px=3,
                                        color=st.EDGE),
                             dg.readout("2 ft 11 in", p(mx(v35), MY - 0.50)))
        wash = world.FogWash((-7.7, -3.9, 7.7, 5.1), opacity=0.10)  # past the frame: no edge shows
        self.add(square, stranger)
        strip = self.sight(square, world=[stranger], fog=sight.FOG_CLEAR, label="the Square's view",
                           cone=True, curve=True)
        self.line("s06.009", strip.show(), stranger.turn_by(np.pi / 3, speed=np.pi / 15),
                  cues=("all lines would appear", "unhappy countries"))
        self.line("s06.010",
                  m.AnimationGroup(wash.roll_in(run_time=2.5),
                                   strip.fog_to(sight.FOG_DENSE, run_time=2.5)),
                  m.AnimationGroup(m.Create(line_36), m.FadeIn(dot_36), m.Create(meter_scale),
                                   m.FadeIn(meter_labels), m.FadeIn(needle_36)),
                  m.AnimationGroup(m.Create(line_35), m.FadeIn(dot_35), m.Create(ruler),
                                   m.FadeIn(needle_35)),
                  cues=("a rich supply of Fog", "say of three feet", "two feet eleven inches"))
        # the outline inferred: where the stranger will stand once he has turned back 30°
        inferred = fg.make("hexagon", heading=stranger.heading - np.pi / 6).move_to(
            stranger.centroid()).hypothetical()
        self.line("s06.011", stranger.turn_by(-np.pi / 6, speed=np.pi / 12),
                  m.Create(inferred, run_time=3.0),
                  cues=("comparative dimness and clearness", "infer with great exactness"),
                  pause=0)
        self.beat(1.2)
        # the apparatus slides into a closed volume at the frame's right edge and fades
        texts = [ruler[1], ruler[2], meter_labels, needle_36[1], needle_35[1]]
        lines = [ruler[0], line_36, line_35, dot_36, dot_35, meter_scale, needle_36[0], needle_35[0],
                 inferred]
        volume = world.tablet(p(6.3, 0.35), length=0.8, marks=6, bundle=5)
        slide = [mob.animate(run_time=1.0).move_to(p(6.3, 0.35 + 0.02 * k)).scale(0.12)
                 for k, mob in enumerate(lines)]
        b = self._left("s06.012")
        # one FadeOut per mobject: a FadeOut of a new group holding the volume made ManimGX add
        # the volume at the play's start, so it stood at the frame's edge from the line's first
        # frame, before its cue
        self.line("s06.012",
                  self._fit(lambda s: stranger.walk_to(p(-0.5, 5.6), speed=s), b, fg.WALK),
                  m.Succession(m.AnimationGroup(*(m.FadeOut(t, run_time=0.4) for t in texts), *slide,
                                                m.Succession(m.Wait(0.6), m.FadeIn(volume, run_time=0.4))),
                               m.Wait(0.8),  # the closed volume holds a moment
                               m.AnimationGroup(*(m.FadeOut(x, run_time=0.6) for x in (volume, *lines)))),
                  cues=("An instance", "a volume of generalities"), pause=0)
        self.beat(1.2, self.unsight(), m.FadeOut(wash, run_time=1.0))

        # ── Shot A7: two individuals approaching (¶ 6) ─────────────────────────────────
        self.clear_shot()
        self.shot(p(-567.0, 4.0), st.STREET)
        town = world.TOWN.build((-600, -20, -534, 30), detail="plan")
        square = fg.character("square", heading=NORTH).move_to(p(-567.0, -0.5))
        merchant = fg.character("merchant", heading=SOUTH).move_to(p(-568.0, 11.5))
        physician = fg.character("physician", heading=SOUTH).move_to(p(-566.0, 12.5))
        self.add(town, square, merchant, physician)
        strip = self.sight(square, fog=sight.FOG_STREET, label="the Square's view")
        b = self._left("s06.013", "two individuals approaching")
        self.line("s06.013",
                  m.AnimationGroup(strip.show(),
                                   self._fit(lambda s: merchant.walk_to(p(-568.0, 7.0), speed=s),
                                             b, fg.WALK),
                                   self._fit(lambda s: physician.walk_to(p(-566.0, 8.0), speed=s),
                                             b, fg.WALK)),
                  cues=("two individuals approaching",))
        b = self._left("s06.014", "a Merchant and a Physician")
        self.line("s06.014",
                  m.AnimationGroup(
                      self._fit(lambda s: merchant.walk_to(p(-568.0, 2.5), speed=s), b, fg.WALK),
                      self._fit(lambda s: physician.walk_to(p(-566.0, 2.5), speed=s), b, fg.WALK),
                      self.zoom(st.ROOM, p(-567.0, 1.2), run_time=2.4)),
                  cues=("a Merchant and a Physician",), pause=0)
        self.beat(1.2, self.unsight())

        # ── Shot A8: the p. 31 figures (¶ 7 to ¶ 9) ────────────────────────────────────
        # framed 0.45 u west of the diagrams' middle: at x 0 the breath carried "Eye-glance" to
        # within 5 px of the frame's left edge (figure (2)'s eye keeps 0.7 u on the right)
        self.clear_shot()
        self.shot(p(-0.45, -0.25), st.ROOM)
        f1 = self._figure_1()
        f2 = self._figure_2()
        A, C, B = f1["A"], f1["C"], f1["B"]
        A2, C2, B2 = f2["A"], f2["C"], f2["B"]
        self.line("s06.015a",
                  f1["merchant"].appear(),
                  m.Succession(m.FadeIn(f1["eye"].shift(0.6 * m.UP), run_time=1.0),
                               f1["eye"].animate(run_time=1.0).shift(0.6 * m.DOWN)),
                  m.AnimationGroup(m.Create(f1["glance"]), m.FadeIn(f1["glance_label"]),
                                   m.Create(f1["axis"]),
                                   m.Flash(A, color=st.EDGE, flash_radius=0.3),
                                   m.FadeIn(f1["letter_A"])),
                  cues=("It will be obvious", "bring my eye", "an angle (A)"))
        self.line("s06.015b",
                  m.AnimationGroup(m.Create(f1["arc_C"]), m.Create(f1["arc_B"])),
                  m.AnimationGroup(m.FadeIn(f1["letters_CB"]), m.Create(f1["sight_C"]),
                                   m.Create(f1["sight_B"])),
                  m.Create(f1["equal"]),
                  cues=("evenly between his two sides", "CA and AB", "the same size"))
        strip = self.sight(sight.Eye(f1["eye_pt"], WEST), world=[f1["merchant"]], fog=f1["fog"],
                           label="the Square's view", cone=False, curve=True)
        self.line("s06.016", strip.show(), cues=("what shall I see?",))
        self.line("s06.017",
                  m.AnimationGroup(m.FadeIn(f1["bar"]), m.FadeIn(f1["letters_DE"])),
                  m.AnimationGroup(m.Flash(A, color=st.EDGE, flash_radius=0.25),
                                   strip.flash(color=st.EDGE, flash_radius=0.2)),
                  cues=("a straight line DAE", "the middle point (A)"))
        fog_1 = world.FogWash(f1["wash"], opacity=0.08)  # the whole frame
        self.line("s06.018",
                  fog_1.roll_in(run_time=2.5),
                  m.AnimationGroup(
                      m.ShowPassingFlash(dg.segment(A, C, px=3, color=st.EDGE), time_width=0.4),
                      m.ShowPassingFlash(dg.segment(A, B, px=3, color=st.EDGE), time_width=0.4)),
                  _indicate(f1["letters_DE"]),
                  cues=("shade away rapidly into dimness", "recede rapidly into the fog",
                        "very dim indeed"), pause=0)
        self.beat(1.2, m.FadeOut(f1["letter_A"], run_time=0.6))
        trace = strip.freeze_curve(opacity=0.45)
        self.line("s06.019a",
                  m.AnimationGroup(f2["physician"].appear(), m.FadeIn(f2["eye"]),
                                   m.Create(f2["glance"]), m.FadeIn(f2["glance_label"]),
                                   m.Create(f2["axis"]), m.FadeIn(f2["number"])),
                  m.AnimationGroup(m.FadeIn(trace),
                                   strip.switch_to(sight.Eye(f2["eye_pt"], f2["facing"]),
                                                   world=[f2["physician"]], fog=f2["fog"]),
                                   m.FadeIn(f2["bar"]), m.FadeIn(f2["letters_DE"])),
                  m.AnimationGroup(m.FadeIn(f2["letter_A"]),
                                   m.Flash(A2, color=st.EDGE, flash_radius=0.3)),
                  cues=("(2) the Physician", "a line (D′A′E)", "a bright center (A′)"))
        # the fog of s06.018 lies over the whole frame: the Physician stands in the same fog
        self.line("s06.019b",
                  m.AnimationGroup(
                      m.ShowPassingFlash(dg.segment(A2, C2, px=3, color=st.EDGE), time_width=0.4,
                                         run_time=1.6),
                      m.ShowPassingFlash(dg.segment(A2, B2, px=3, color=st.EDGE), time_width=0.4,
                                         run_time=1.6)),
                  m.AnimationGroup(m.FadeIn(f2["letters_CB"]), m.Create(f2["sight_C"]),
                                   m.Create(f2["sight_B"])),
                  cues=("less rapidly into dimness", "(A′C′, A′B′)"))
        self.line("s06.020",
                  _indicate(f2["letters_DE"]),
                  _indicate(f1["letters_DE"]),
                  cues=("D′ and E′", "the extremities of the Merchant"), pause=0)
        self.beat(1.2, self.unsight())

        # ── Shot A9: practice in the street; a blind test; my Father and my Sons (¶ 10) ─
        self.clear_shot()
        self.shot(p(-567.0, 0.0), st.ROOM)
        town = world.TOWN.build((-600, -20, -534, 30), detail="plan")
        square = fg.character("square", heading=NORTH).move_to(p(-567.0, -0.3))
        merchant = fg.character("merchant", heading=NORTH).move_to(p(-569.6, 2.4))
        physician = fg.character("physician", heading=NORTH).move_to(p(-567.0, 2.4))
        soldier = fg.make("soldier", heading=EAST).move_to(p(-564.4, 2.4))
        stranger = fg.make("pentagon", heading=SOUTH).move_to(p(-567.0, 6.6))
        hexagon = fg.make("hexagon", heading=EAST, lite=True).move_to(p(-571.4, 3.2))
        tradesman = fg.make("tradesman", heading=EAST, lite=True).move_to(p(-571.8, 1.6))
        octagon = fg.make("polygon:8", lite=True).move_to(p(-564.0, 1.8))
        grandson = fg.character("grandson", heading=EAST).move_to(p(-575.0, -0.1))
        grandson2 = fg.character("grandson2", heading=EAST).move_to(p(-575.9, -0.1))
        father = fg.character("father", heading=SOUTH).move_to(p(-568.0, 2.5))
        sons = [fg.character(f"son_{k}", heading=SOUTH).move_to(p(-566.0 + 1.2 * (k - 1), 2.5))
                for k in range(1, 5)]
        self.add(town, square, merchant, physician, soldier, stranger, grandson, grandson2)
        strip = self.sight(square, world=[town, merchant, physician, soldier, stranger, hexagon,
                                          tradesman, octagon, grandson, grandson2, father, *sons],
                           fog=sight.FOG_DENSE, label="the Square's view", curve=True)
        self.line("s06.021",
                  m.AnimationGroup(strip.show(), merchant.face(square)),
                  physician.face(square),
                  soldier.face(square),
                  cues=("these two instances", "the well-educated classes",
                        "the middle and lowest orders"))
        b1 = self._left("s06.022", "this general conception")
        b2 = self._left("s06.022", "the possibility of it")
        self.line("s06.022",
                  m.AnimationGroup(
                      self.plan_blind(True, run_time=1.2),
                      self._fit(lambda s: merchant.walk_to(p(-574.6, 2.4), speed=s), b1, fg.WALK),
                      self._fit(lambda s: physician.walk_to(p(-563.0, 6.4), speed=s), b1, fg.WALK),
                      self._fit(lambda s: soldier.walk_to(p(-559.4, 2.4), speed=s), b1, fg.WALK)),
                  self._fit(lambda s: stranger.walk_to(p(-567.0, 2.6), speed=s, end_heading=SOUTH),
                            b2, fg.STROLL, fg.WALK),
                  self.plan_blind(False, run_time=1.0),
                  cues=("this general conception", "the possibility of it", "shall have attained"))
        b = self._left("s06.023", "further details") - 0.4
        self.line("s06.023",
                  m.AnimationGroup(
                      self._fit(lambda s: stranger.walk_to(p(-565.8, 3.2), speed=s), b + 0.4, fg.WALK),
                      m.Succession(hexagon.appear(run_time=0.4), self._fit(
                          lambda s: hexagon.walk_to(p(-569.0, 3.2), speed=s), b, fg.WALK)),
                      m.Succession(tradesman.appear(run_time=0.4), self._fit(
                          lambda s: tradesman.walk_to(p(-569.4, 1.6), speed=s), b, fg.WALK)),
                      m.Succession(octagon.appear(run_time=0.4), octagon.turn_by(np.pi / 4))),
                  cues=("further details",))
        b = self._left("s06.024", "the young and inexperienced")
        self.line("s06.024",
                  m.AnimationGroup(
                      self._fit(lambda s: grandson.walk_to(p(-569.2, -0.1), speed=s,
                                                           end_heading=NORTH), b, fg.WALK),
                      self._fit(lambda s: grandson2.walk_to(p(-570.5, -0.1), speed=s,
                                                            end_heading=NORTH), b, fg.WALK),
                      self._fit(lambda s: stranger.walk_to(p(-558.6, 3.4), speed=s), b, fg.WALK),
                      self._fit(lambda s: hexagon.walk_to(p(-569.0, 7.0), speed=s), b, fg.WALK),
                      self._fit(lambda s: tradesman.walk_to(p(-575.0, 1.6), speed=s), b, fg.WALK),
                      self._fit(lambda s: octagon.walk_to(p(-558.6, 1.8), speed=s), b, fg.WALK)),
                  m.LaggedStart(father.appear(), *(s.appear() for s in sons), lag_ratio=0.2),
                  cues=("the young and inexperienced", "my Father and my Sons"))
        b1 = self._left("s06.025", "in actual life")
        b2 = self._left("s06.025", "most of the problems")
        self.line("s06.025",
                  m.AnimationGroup(grandson.eye_to(1.4), grandson2.eye_to(1.3)),
                  m.AnimationGroup(*(self._fit(lambda s, son=son: son.walk_to(
                      son.centroid() + p(7.5, 0.0), speed=s), b1, fg.MARCH) for son in sons)),
                  # at the script's y 3.3 his top corner touched the frame's top edge
                  self._fit(lambda s: father.walk_to(p(-565.1, 2.9), speed=s,
                                                     end_heading=210 * DEG), b2, fg.MARCH),
                  m.AnimationGroup(grandson.eye_to(1.2), grandson2.eye_to(1.0)),
                  cues=("an easy affair", "in actual life", "most of the problems",
                        "far more subtle and complex"))

        # ── Shot A10: the Father side-on (¶ 11: s06.026a, s06.026b) ────────────────────
        b = self._left("s06.026a", "approaches me")
        self.line("s06.026a",
                  self._fit(lambda s: father.walk_to(p(-567.0, 2.2), turn=False, speed=s), b,
                            fg.WALK),
                  cues=("approaches me",))
        side_mid = p(-567.0, 2.2) + 0.25 * _u(210 * DEG + np.pi / 3)  # the side facing south
        out_leg = square.walk([p(-566.0, -0.2), p(-565.1, 1.1)], speed=fg.HURRY)
        with _posed(square, p(-565.1, 1.1), _ang(p(0.9, 1.3))):
            look = square.turn_to(150 * DEG)
        with _posed(square, p(-565.1, 1.1), 150 * DEG):
            back_leg = square.walk([p(-566.0, -0.2), p(-567.0, -0.3)], speed=fg.HURRY)
        with _posed(square, p(-567.0, -0.3), _ang(p(-1.0, -0.1))):
            home = square.turn_to(NORTH)
        woman_ghost = fg.Woman(length=0.866, heading=WEST).move_to(side_mid).hypothetical()
        self.line("s06.026b",
                  m.Succession(father.turn_by(np.pi / 3), father.turn_by(-np.pi / 3)),
                  m.Succession(out_leg, look, back_leg, home),
                  m.Create(woman_ghost),
                  cues=("asked him to rotate", "edged my eye round him", "a Straight Line"),
                  pause=0)
        self.beat(0.45, m.FadeOut(woman_ghost, run_time=0.45))

        # ── Shot A11: the p. 32 figure, a Grandson full front (¶ 11: s06.027a to c) ────
        self.clear_shot()
        self.shot(p(0.4, -0.35), st.ROOM)
        f3 = self._figure_3()
        self.line("s06.027a",
                  m.AnimationGroup(f3["grandson"].appear(), m.FadeIn(f3["eye"])),
                  m.FadeIn(f3["letters_AB"]),
                  cues=("hexagonal Grandsons", "his sides (AB) full front"))
        strip = self.sight(sight.Eye(f3["eye_pt"], WEST), world=[f3["grandson"]], fog=f3["fog"],
                           label="the Square's view", cone=False, curve=True)
        self.line("s06.027b",
                  m.AnimationGroup(m.Create(f3["sight_top"]), m.Create(f3["sight_bottom"]),
                                   m.FadeIn(f3["bar"]), m.FadeIn(f3["letters_CD"]), strip.show()),
                  _indicate(f3["letters_AB"]),
                  cues=("the accompanying diagram", "one whole line (AB)"))
        A3, B3, C3, D3 = f3["A"], f3["B"], f3["C"], f3["D"]
        self.line("s06.027c",
                  m.AnimationGroup(
                      m.ShowPassingFlash(dg.segment(C3, A3, px=3, color=st.EDGE), time_width=0.6),
                      m.ShowPassingFlash(dg.segment(D3, B3, px=3, color=st.EDGE), time_width=0.6)),
                  _indicate(f3["letters_CD"]),
                  cues=("two smaller lines (CA and BD)", "the extremities C and D"), pause=0)
        overlays = m.VGroup(f3["bar"], f3["letters_AB"], f3["letters_CD"], f3["sight_top"],
                            f3["sight_bottom"], f3["eye"])
        self.beat(2.0, m.FadeOut(overlays, run_time=0.5),
                  f3["grandson"].turn_by(np.pi / 6, speed=np.pi / 9))
        self.part_close()  # to the ground; bed_plane and fog are carried into S06B

    # ── the book's figures (diagram space) ─────────────────────────────────────────────

    def _figure_1(self) -> dict:
        """p. 31, figure (1): the Merchant, K 2.0, his vertex A pointing East at an eye in
        profile 1.3 triangle-widths beyond the bar DAE (script/s06.md shot A8, the figure moved
        0.5 u East so that "Eye-glance" stands clear of it, outside the side CB). Its fog is
        denser than K × FOG_DENSE so that the extremities show at about half the center's
        brightness, as bible § 4.2 has it for an Equilateral."""
        fx = 0.5
        merchant = fg.character("merchant", R=1.0, heading=EAST).move_to(p(-4.8 + fx, 1.0))
        A, C, B = merchant.vertices()
        eye_pt = A + p(1.95, 0.0)
        eye = dg.eye_glyph(eye_pt + p(0.15, 0.0), facing=WEST, size=0.35)
        D = _hit(C, eye_pt, A, m.UP)
        E = _hit(B, eye_pt, A, m.UP)
        fog = sight.Fog(length=1.7, near=float(np.linalg.norm(A - eye_pt)))
        rows = _bar_rows(eye_pt, C, B, merchant, fog)
        bar = dg.seen_bar(E, D, rows, thickness=0.12)
        glance = dg.glance(A, WEST, 1.05, label="")
        axis = dg.sight_line(A, eye_pt, arrow="barbed")
        sight_C = dg.sight_line(C, eye_pt)
        sight_B = dg.sight_line(B, eye_pt)
        axis_pt = A + p(-1.0, 0.0)
        arc_C = dg.angle_mark(A, C, axis_pt, radius=0.45)
        arc_B = dg.angle_mark(A, axis_pt, B, radius=0.45)
        equal = m.VGroup(dg.equal_marks([C, A]), dg.equal_marks([A, B]))
        lines = [merchant, bar, glance, axis, sight_C, sight_B, arc_C, arc_B, equal, eye]
        label = st.text("Eye-glance", 36, italic=True)
        label.move_to(p(C[0] - 0.2 - label.width / 2, A[1]))
        _nudge(label, lines)
        letter_A = _nudge(dg.letter("A", A + p(-1.15, -0.22)), lines, keep_out=[label])
        letters_CB = dg.letters(merchant.vertices(), ["", "C", "B"])
        for t in letters_CB:
            _nudge(t, lines, keep_out=[label, letter_A])
        letters_DE = dg.letters([D, E], ["D", "E"])
        for t in letters_DE:
            _nudge(t, lines, keep_out=[label, letter_A, *letters_CB])
        return dict(merchant=merchant, A=A, C=C, B=B, D=D, E=E, eye_pt=eye_pt, eye=eye, fog=fog,
                    bar=bar, glance=glance, glance_label=label, axis=axis, sight_C=sight_C,
                    sight_B=sight_B, arc_C=arc_C, arc_B=arc_B, equal=equal, letter_A=letter_A,
                    letters_CB=letters_CB, letters_DE=letters_DE,
                    wash=(-7.7, -4.6, 7.7, 4.2))

    def _figure_2(self) -> dict:
        """p. 31, figure (2): the Physician, K 3.24, standing on his base, A′ pointing up and
        to the right at the eye along his bisector (script/s06.md shot A8); his extremities
        show at about three quarters of his center's brightness (bible § 4.2)."""
        facing = 198 * DEG
        physician = fg.character("physician", R=1.62, heading=18 * DEG).move_to(p(2.4, 0.8))
        vs = physician.vertices()
        A, C, B = vs[0], vs[1], vs[4]
        eye_pt = A + 1.7 * _u(18 * DEG)
        eye = dg.eye_glyph(eye_pt + 0.15 * _u(18 * DEG), facing=facing, size=0.35)
        along = _u(108 * DEG)  # the bar, at right angles to the line of sight
        D = _hit(C, eye_pt, A, along)
        E = _hit(B, eye_pt, A, along)
        fog = sight.Fog(length=3.0, near=float(np.linalg.norm(A - eye_pt)))
        rows = _bar_rows(eye_pt, C, B, physician, fog)
        bar = dg.seen_bar(E, D, rows, thickness=0.12)
        glance = dg.glance(A, facing, 1.3, label="")
        axis = dg.sight_line(A, eye_pt, arrow="open")
        sight_C = dg.sight_line(C, eye_pt)
        sight_B = dg.sight_line(B, eye_pt)
        lines = [physician, bar, glance, axis, sight_C, sight_B, eye]
        label = _nudge(st.text("Eye-glance", 36, italic=True).move_to(p(2.40, 1.55)), lines)
        number = _nudge(dg.letter("(2)", p(3.15, 3.02)), lines)
        letter_A = _nudge(dg.letter("A′", A + 0.72 * _u(225 * DEG)), lines,
                          keep_out=[label, number])
        letters_CB = dg.letters(vs, ["", "C′", "", "", "B′"])
        for t in letters_CB:
            _nudge(t, lines, keep_out=[label, number, letter_A])
        letters_DE = dg.letters([D, E], ["D′", "E′"])
        for t in letters_DE:
            _nudge(t, lines, keep_out=[label, number, letter_A, *letters_CB])
        return dict(physician=physician, A=A, C=C, B=B, D=D, E=E, eye_pt=eye_pt, eye=eye,
                    facing=facing, fog=fog, bar=bar, glance=glance, glance_label=label,
                    axis=axis, sight_C=sight_C, sight_B=sight_B, number=number,
                    letter_A=letter_A, letters_CB=letters_CB, letters_DE=letters_DE)

    def _figure_3(self) -> dict:
        """p. 32: the younger Grandson at K 4.0 (R 1.6), his side AB full front to an eye in
        profile about two and a half hexagon-widths away (script/s06.md shot A11)."""
        grandson = fg.character("grandson", R=1.6, heading=NORTH).move_to(p(-3.2, 0.8))
        vs = grandson.vertices()  # top, upper left, lower left, bottom, lower right, upper right
        top, bottom, B, A = vs[0], vs[3], vs[4], vs[5]
        eye_pt = p(5.116, 0.9)
        eye = dg.eye_glyph(eye_pt + p(0.15, 0.0), facing=WEST, size=0.35)
        C = _hit(top, eye_pt, A, m.UP)
        D = _hit(bottom, eye_pt, A, m.UP)
        fog = sight.Fog(length=1.2 * 4.0 / 2, near=float(A[0] - eye_pt[0]) * -1.0)
        rows = _bar_rows(eye_pt, top, bottom, grandson, fog)
        bar = dg.seen_bar(D, C, rows, thickness=0.12)
        sight_top = dg.sight_line(top, eye_pt, arrow="filled")
        sight_bottom = dg.sight_line(bottom, eye_pt, arrow="filled")
        lines = [grandson, bar, sight_top, sight_bottom, eye]
        letter_A = _nudge(dg.letter("A", A + p(-0.30, -0.20)), lines)
        letter_B = _nudge(dg.letter("B", B + p(-0.30, 0.20)), lines, keep_out=[letter_A])
        letters_CD = dg.letters([C, D], ["C", "D"])
        for t in letters_CD:
            _nudge(t, lines, keep_out=[letter_A, letter_B])
        return dict(grandson=grandson, A=A, B=B, C=C, D=D, eye_pt=eye_pt, eye=eye, fog=fog,
                    bar=bar, sight_top=sight_top, sight_bottom=sight_bottom,
                    letters_AB=m.VGroup(letter_A, letter_B), letters_CD=letters_CD)


# ── S06B ────────────────────────────────────────────────────────────────────────────────

# The ball-room: the noble's house and where its twelve Polygons stand (their homes: each
# whirl comes back to them). The west of the room is kept clear for the Square's entry, the
# visitors at the door, and the young graduate's way in (script/s06.md shots B1, B3).
HOUSE_C = (-504.0, 96.0)
ROOM_C = (-504.0, 96.3)
CROWD_AREA = (-508.6, 93.95, -499.4, 98.55)  # centers ± radius stay in here
CROWD = [("hexagon", -507.9, 97.85), ("polygon:8", -506.5, 97.85), ("polygon:10", -505.1, 97.85),
         ("polygon:8", -503.0, 97.85), ("hexagon", -501.6, 97.85), ("polygon:16", -500.2, 97.85),
         ("polygon:12", -504.09, 97.01), ("hexagon", -502.9, 96.6), ("polygon:10", -501.4, 96.5),
         ("polygon:8", -500.1, 95.9), ("polygon:12", -501.5, 95.1), ("polygon:20", -500.3, 94.55)]
DODECAGON = 6  # the better the graduate jostles
ANNOTATED = {2: 144, 3: 135, 6: 150, 7: 120}  # crowd index: its corner's angle (s06.031b)
TURNING = (0, 8, 11)  # the three whose turning the arrows show


class S06B(_S06):
    """¶ 12 to ¶ 20: the ball-room and the lesson frozen on it; Wentbridge; the crowd and the
    strip alone; the graduate among his betters; two apprentices; the cradle, the Seminary, and
    the University's rule; the Tradesman's son; the race; the failures; closed doors; the
    tumult, "true mercy", the enactment, and one Irregular in silence (script/s06.md, Part
    S06B)."""

    start_width = st.HOUSE
    start_center = (-507.0, 95.0)

    def line_then(self, lid: str, *animations: m.Animation, cues=(), after=(), **kw) -> None:
        """Speak a line, then play `after` in its pause: the line file's pause is kept from the
        end of its words, even where an animation of the line runs a little past them."""
        t0 = float(self.time)
        self.line(lid, *animations, cues=cues, pause=0, **kw)
        held = _scene._held(self._speech(lid))
        over = max(0.0, float(self.time) - t0 - held)
        rest = max(0.0, float(self.book[lid].pause) - over)
        self.beat(rest, *after)

    def construct(self) -> None:
        self.bed("bed_plane", carry=True, depth=12)     # carried from S06A, ducked as there
        self.bed("fog", layer="ambience", carry=True)   # carried from S06A, barely audible air

        # ── Shot B1: into the ball-room (¶ 12) ─────────────────────────────────────────
        house = world.House(p(*HOUSE_C), R=6.5)
        neighbors = m.VGroup(*(world.House(q) for q in world.TOWN.lots((-540, 70, -468, 122))
                               if np.linalg.norm(q[:2] - np.array(HOUSE_C)) > 9.0))
        crowd = self._crowd()
        square = fg.character("square", heading=NORTH).move_to(p(-513.0, 91.4))
        self.add(neighbors, house, *crowd, square)
        self.part_open()                                 # 0.6 s from the bare ground
        self.beat(1.2, square.walk_to(p(-513.0, 92.6), speed=1.0))
        b = self._left("s06.028", "But I must not give way")
        self.line("s06.028",
                  self._fit(lambda s: square.walk_to(house.outside("men", distance=0.8), speed=s,
                                                     end_heading=18 * DEG), b, fg.WALK),
                  cues=("But I must not give way",))
        b = self._left("s06.029", "the problems of life")
        self.line("s06.029",
                  m.AnimationGroup(
                      self._fit(lambda s: square.walk_to(p(-507.2, 95.2), speed=s, end_heading=EAST),
                                b, fg.WALK),
                      self.zoom(st.ROOM, p(*ROOM_C), run_time=2.5)),
                  cues=("the problems of life",))
        strip = self.sight(square, world=[house, neighbors, *crowd], fog=sight.FOG_STREET,
                           label="the Square's view")
        self.bed("murmur", layer="ambience2", depth=5)  # docs/sound.md: s06.030 to s06.038
        self.bed_gain("music", -3, ramp=2)
        b = self._left("s06.030", "Polygons of high rank")
        self.line("s06.030",
                  m.Succession(square.turn_by(40 * DEG), square.walk_to(p(-506.4, 96.0), turn=False)),
                  whirl(crowd, min(7.0, b), spin=(0.4, 1.2), reach=1.0, seed=6, area=CROWD_AREA,
                        others=[(p(-506.4, 96.0), 0.5), (p(-507.2, 95.2), 0.5)]),
                  strip.show(),
                  cues=("themselves in motion", "Polygons of high rank", "a ball-room"))
        b = self._left("s06.031a", "must be of a nature")
        self.line("s06.031a",
                  whirl(crowd, min(5.0, b), spin=(0.6, 1.4), reach=0.8, seed=7, area=CROWD_AREA,
                        others=[square]),
                  square.eye_to(0.7),
                  cues=("must be of a nature", "the angularity"))
        # the whirl stops dead; the room is annotated like a lecture diagram. The readouts are
        # set for ROOM (42) and fade as the frame draws back to HOUSE, where they would read at
        # 27 (under bible § 7.2's floor of 30); the lines, arcs, and arrows stay, as the board
        # at Wentbridge copies them. One FadeOut each: a FadeOut of a new group would bring the
        # readouts in at the play's start.
        notes, arrows, board = self._annotations(square, crowd, house)
        self.line_then("s06.031b",
                       m.LaggedStart(*notes, lag_ratio=0.25),
                       m.LaggedStart(*(m.Create(r) for r in arrows), lag_ratio=0.3),
                       m.AnimationGroup(self.zoom(st.HOUSE, p(-504.0, 96.4), run_time=2.5),
                                        *(m.FadeOut(r, run_time=0.5) for r in self._readouts)),
                       cues=("the Learned Professors of Geometry", "both Static and Kinetic",
                             "regularly taught"))

        # ── Shot B2: Wentbridge, the few scions (¶ 13: s06.032) ────────────────────────
        self.clear_shot()
        uni = world.TOWN.building("university")
        hall = uni.halls["E"]
        h = hall.center
        self.shot(h, st.ROOM)

        def H(x: float, y: float) -> np.ndarray:
            return h + p(x, y)

        frame = st.polyline([H(-2.5, 1.7), H(2.5, 1.7), H(2.5, 3.5), H(-2.5, 3.5), H(-2.5, 1.7)], px=1.5)
        board.move_to(H(0.0, 2.6))
        static_prof = fg.make("polygon:12", heading=SOUTH).move_to(H(-3.4, 2.4))
        kinetic_prof = fg.make("polygon:20", heading=SOUTH).move_to(H(3.4, 2.4))
        static_models = [fg.make(k, R=0.3).move_to(H(-3.4 + dx, 1.25)) for k, dx in
                         (("tradesman", -0.8), ("square", 0.0), ("pentagon", 0.8))]
        kinetic_models = [fg.make(k, R=0.3).move_to(H(3.4 + dx, 1.25)) for k, dx in
                          (("tradesman", -0.8), ("square", 0.0), ("pentagon", 0.8))]
        seats_x = [-4.5 + k for k in range(10)]
        rows_y = [-0.6, -1.5, -2.4, -3.3]
        taken = {(-3.5, -0.6), (-1.5, -0.6), (0.5, -0.6), (2.5, -0.6), (-2.5, -2.4), (-0.5, -2.4),
                 (1.5, -2.4)}
        scions = []
        kinds = ["hexagon", "polygon:8", "hexagon", "polygon:8", "hexagon", "polygon:8", "hexagon"]
        for (x, y), kind in zip(sorted(taken, key=lambda q: (-q[1], q[0])), kinds):
            scions.append(fg.make(kind, heading=NORTH).move_to(H(x, y)))
        # a seat mark lies on its seat, so a scion sits on his: the 33 empty ones fade in. (Set
        # 0.62 u south of each seat they ran through the next row's scions, under their eyes,
        # and the fourth row lay on the frame's bottom edge.)
        seat = lambda x, y: st.polyline([H(x - 0.15, y), H(x + 0.15, y)], px=1.5)
        empty_seats = m.VGroup(*(seat(x, y) for y in rows_y for x in seats_x if (x, y) not in taken))
        self.add(hall, frame, board, static_prof, kinetic_prof, *static_models, *kinetic_models,
                 *scions)
        self.line("s06.032",
                  m.FadeIn(empty_seats, lag_ratio=0.02),
                  m.AnimationGroup(*(mdl.turn_by(np.pi / 3) for mdl in kinetic_models)),
                  m.AnimationGroup(*(s.turn_by(12 * DEG) for s in scions)),
                  cues=("only a few of the scions", "the time and money", "this noble and valuable Art"))

        # ── Shot B3: in the midst of the crowd; a Tradesman, a Serf, and you (¶ 13, ¶ 14) ─
        self.clear_shot()
        self.shot(p(*ROOM_C), st.ROOM)
        house = world.House(p(*HOUSE_C), R=6.5)
        neighbors = m.VGroup(*(world.House(q) for q in world.TOWN.lots((-540, 70, -468, 122))
                               if np.linalg.norm(q[:2] - np.array(HOUSE_C)) > 9.0))
        crowd = self._crowd(seed=3)
        square = fg.character("square", heading=110 * DEG).move_to(p(-503.6, 95.0))
        tradesman = fg.make("tradesman", heading=EAST).move_to(p(-508.0, 94.9))
        serf = fg.make("workman", heading=EAST).move_to(p(-508.2, 96.0))
        reader_at = p(-505.6, 96.0)
        reader_eye = dg.eye_glyph(reader_at, facing=NORTH, size=0.3)
        graduate = fg.make("pentagon", heading=EAST).set_eye(1.2).move_to(p(-509.0, 94.4))
        g1 = p(-505.0, 96.6)                               # where he runs into the Dodecagon
        dz = crowd[DODECAGON]
        e = (dz.centroid() - g1) / np.linalg.norm(dz.centroid() - g1)
        dz.move_to(g1 + 1.0 * e)
        self.add(neighbors, house, *crowd, square)
        strip = self.sight(square, world=[house, neighbors, *crowd, square, tradesman, serf, graduate],
                           fog=sight.FOG_STREET, label="the Square's view")
        others = [square, (reader_at, 0.25)]
        b1 = self._left("s06.033", "a Mathematician of no mean standing")
        b2 = self._left("s06.033", "in the midst of a crowd of rotating Polygons")
        gap = b1 - b2 - 0.15
        self.line("s06.033",
                  m.AnimationGroup(strip.show(), square.luster_to(1.15),
                                   whirl(crowd, gap, spin=(0.4, 1.0), reach=0.7, seed=17,
                                         area=CROWD_AREA, others=others)),
                  whirl(crowd, min(7.0, b2), spin=(0.5, 1.3), reach=0.7, seed=8, area=CROWD_AREA,
                        others=others),
                  m.Succession(square.eye_to(0.7, run_time=0.4), square.turn_by(40 * DEG),
                               square.turn_by(-70 * DEG)),
                  cues=("a Mathematician of no mean standing",
                        "in the midst of a crowd of rotating Polygons", "is occasionally"))
        visitors = [tradesman, (tradesman.centroid(), 0.5), (serf.centroid(), 0.7)]
        b = self._left("s06.034", "a common Tradesman")
        self.line_then("s06.034",
                       m.AnimationGroup(whirl(crowd, min(9.0, b), seed=9, reach=0.8, area=CROWD_AREA,
                                              others=others + visitors[1:]),
                                        tradesman.appear(), serf.appear(),
                                        strip.switch_to(tradesman, label="a Tradesman's view")),
                       strip.switch_to(serf, label="a Serf's view"),
                       m.AnimationGroup(m.FadeIn(reader_eye),
                                        strip.switch_to(sight.Eye(reader_at, NORTH), label="your view")),
                       cues=("a common Tradesman", "or Serf", "to you, my Reader"))
        b = self._left("s06.035", "In such a crowd")
        self.line_then("s06.035",
                       whirl(crowd, min(12.0, b), spin=(0.6, 1.5), reach=1.0, seed=10, area=CROWD_AREA,
                             others=others + visitors[1:]),
                       self.plan_blind(True, run_time=1.5),
                       cues=("In such a crowd", "nothing but a Line"),
                       after=[whirl(crowd, 2.45, spin=(0.6, 1.5), reach=0.8, seed=11, area=CROWD_AREA,
                                    others=others + visitors[1:])])
        betters = [c for i, c in enumerate(crowd) if i != DODECAGON]
        lane = [(p(-507.4, 95.0), 0.55), (p(-506.0, 95.6), 0.55), (p(-505.5, 96.1), 0.55),
                (g1, 0.55)]
        b = self._left("s06.036a", "your third year")
        self.line("s06.036a",
                  m.AnimationGroup(
                      whirl(betters, min(8.0, b), seed=13, reach=0.8, area=CROWD_AREA,
                            others=[square, dz, *visitors[1:], (p(-509.0, 94.4), 0.5), *lane]),
                      self.plan_blind(False, run_time=1.0), m.FadeOut(reader_eye), tradesman.vanish(),
                      serf.vanish(),
                      m.Succession(graduate.appear(run_time=0.4), graduate.walk_to(p(-507.4, 95.0)))),
                  strip.switch_to(graduate, label="the Pentagon's view"),
                  cues=("your third year", "perfect in the theory"))
        walk_in = graduate.walk([p(-506.0, 95.6), g1], speed=fg.STROLL)
        t_jostle = (_scene._phrase_time(self._speech("s06.036b").words, "jostling against", "start",
                                        "s06.036b")
                    - _scene._phrase_time(self._speech("s06.036b").words, "you would still find",
                                          "start", "s06.036b"))
        delay = max(0.0, t_jostle - float(walk_in.run_time) - 0.05)
        contact = g1 + 0.47 * e
        b = self._left("s06.036b", "you would still find")
        self.line("s06.036b",
                  m.AnimationGroup(whirl(betters, min(9.0, b), seed=14, reach=0.7, area=CROWD_AREA,
                                         others=[square, dz, *lane]),
                                   m.Succession(m.Wait(delay), walk_in)),
                  m.AnimationGroup(m.Flash(contact, color=st.EDGE, flash_radius=0.15),
                                   m.Succession(dz.animate(run_time=0.15).shift(0.12 * e),
                                                dz.animate(run_time=0.4).shift(-0.12 * e))),
                  cues=("you would still find", "jostling against your betters"))
        g_end = g1 - 0.5 * e
        near = sorted(crowd, key=lambda c: np.linalg.norm(c.centroid() - g_end))[:4]
        # each better's cone is a narrow wedge that reaches just past the graduate: four looks
        # trained on him (at the bible's 120° and 2.5 u the four spread over the room, crossed
        # it with their dashed edges, and piled up into one bright patch)
        cones = m.VGroup(*(sight.SightCone(c, fov=36 * DEG,
                                           length=float(np.linalg.norm((c.centroid() - g_end)[:2])) + 0.3)
                           for c in near))
        self.line("s06.036c",
                  m.AnimationGroup(
                      whirl([c for c in crowd if c is not dz], 4.0, seed=15, reach=0.6, area=CROWD_AREA,
                            others=[square, dz, (g1, 0.6), (g_end, 0.6)]),
                      m.Succession(graduate.walk_to(g1 - 0.45 * e, turn=False, speed=fg.STROLL),
                                   graduate.walk_to(g1 - 0.2 * e, turn=False, speed=fg.STROLL),
                                   graduate.walk_to(g_end, turn=False))),
                  m.AnimationGroup(*(c.face(g_end) for c in near), m.FadeIn(cones)),
                  m.AnimationGroup(part_from(near, g_end, 1.75, (-508.1, 94.45, -499.9, 98.05),
                                             others=[*crowd, square]),
                                   graduate.eye_to(0.7)),
                  cues=("against etiquette to ask", "know all about your movements",
                        "nothing about theirs"))
        self.line("s06.037",
                  m.AnimationGroup(self.quote("one ought to be a Polygon oneself.", at=p(-504.0, 99.3),
                                              width=7.0),
                                   m.FadeOut(cones),
                                   whirl(crowd, min(7.0, self._left("s06.037", "In a word")),
                                         reach=0.5, seed=12, area=CROWD_AREA,
                                         others=[square, graduate])),
                  cues=("In a word",))
        b = self._left("s06.038", "Such at least") + 0.6
        self.line_then("s06.038",
                       self._fit(lambda s: square.walk_to(house.outside("men", distance=1.0), speed=s),
                                 b, fg.HURRY),
                       cues=("Such at least",),
                       after=[self.unsight()])
        t_end = self.time_of("s06.038", "experience.", edge="end")
        self.bed_stop("ambience2", fade=3.0, at=t_end)   # the murmur ends
        self.bed_stop("ambience", fade=3.0, at=t_end)    # the fog ambience ends here
        self.bed_gain("music", 0, ramp=3.0, at=t_end)

        self._apprentices()
        self._cradle()
        self._tradesman_son()
        self._race()
        self._examination()
        self._closed_doors()
        self._tumult()
        self.part_close()  # the section's last part: to black

    # ── the ball-room's figures and the lesson ─────────────────────────────────────────

    def _crowd(self, seed: int = 0) -> list[fg.Figure]:
        rng = np.random.default_rng(60 + seed)
        return [fg.make(kind, heading=float(rng.uniform(-np.pi, np.pi)), lite=True).move_to(p(x, y))
                for kind, x, y in CROWD]

    def _annotations(self, square: fg.Figure, crowd, house) -> tuple[list, list, m.VGroup]:
        """s06.031b's annotations over the frozen room: sight lines from the Square's eye to four
        Polygons' nearest corners, each corner's angle marked and read, and curved arrows on
        three Polygons; and the same drawing in chalk for Wentbridge's board (lines only)."""
        eye = square.eye_point()
        lines_all = [house, *crowd, square]
        parts = []
        for i, a in ANNOTATED.items():
            f = crowd[i]
            vs = f.vertices()
            k = int(np.argmin(np.linalg.norm(vs - eye, axis=1)))
            corner, prev, nxt = vs[k], vs[k - 1], vs[(k + 1) % len(vs)]
            sl = dg.sight_line(eye, corner)
            arc = dg.angle_mark(corner, prev, nxt, radius=0.16)
            parts.append((f, corner, sl, arc, a))
        arrows = []
        for i in TURNING:
            f = crowd[i]
            sign = float(f.__dict__.get("_whirl_sign", 1.0))
            arrows.append(turn_arrow(f.centroid(), f.radius() + 0.18, f.heading + 0.4, 1.9 * sign))
        # solid stand-ins for the dashed sight lines: a dash re-cut by the zoom must not find a
        # readout set in a gap between two dashes
        solid = [st.polyline([eye, q[1]], px=1.5) for q in parts]
        solid += [st.polyline([eye, eye + 2.5 * _u(square.heading + a)], px=1.5)
                  for a in (sight.FOV / 2, -sight.FOV / 2)]  # the sight cone's dashed edges
        drawn = lines_all + solid + [q[3] for q in parts] + arrows
        notes, readouts = [], []
        for f, corner, sl, arc, a in parts:
            c = f.centroid()
            if c[1] > 97.5:
                # a Polygon of the room's top row: its readout stands right above it, in the
                # free band under the roof (beside its corner, among the sight lines, it was
                # read as a neighbor's)
                r = dg.readout(dg.degrees(a, minutes=False), c)
                r.move_to(c + p(0.0, f.radius() + 0.12 + 0.5 * float(r.height)))
                _nudge(r, drawn, reach=0.3, grow=0.07, keep_out=readouts, pad=0.22)
            else:
                out = corner - c
                out = out / np.linalg.norm(out)
                r = dg.readout(dg.degrees(a, minutes=False), corner + 0.5 * out)
                _nudge(r, drawn, reach=1.2, grow=0.07, keep_out=readouts, pad=0.22)
            readouts.append(r)
            notes.append(m.AnimationGroup(m.Create(sl), m.Create(arc), m.FadeIn(r)))
        self._readouts = readouts
        # the board's copy: the figures' outlines and the annotation lines, scaled to 0.3
        c0 = np.array([-504.0, 96.3, 0.0])

        def chalk(points, closed=True):
            pts = [c0 + 0.3 * (np.asarray(q) - c0) for q in points]
            if closed:
                pts = pts + [pts[0]]
            return st.polyline(pts, px=1.5)

        board = m.VGroup(*(chalk(f.vertices()) for f in [*crowd, square]),
                         *(chalk([eye, q[1]], closed=False) for q in parts))
        return notes, arrows, board

    # ── Shot B4: two apprentices (¶ 15: s06.039 to s06.041) ───────────────────────────

    def _apprentices(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 0.6), st.ROOM)
        rule = st.polyline([p(0.0, -2.4), p(0.0, 3.8)], px=1.5)
        boy_left = fg.make("hexagon", R=0.40, heading=NORTH).move_to(p(-4.0, -0.8))
        boy_right = fg.make("pentagon", R=0.40, heading=NORTH).move_to(p(4.0, -0.8))
        self.add(rule, boy_left, boy_right)
        kinds = ["tradesman", "square", "pentagon", "hexagon", "tradesman", "pentagon", "square"]
        rng = np.random.default_rng(39)

        def reading(kind: str, noise: float, seed: int) -> np.ndarray:
            model = fg.make(kind, heading=SOUTH).move_to(p(0.0, 2.2))
            rows = sight.cast(p(0.0, 0.0), NORTH, sight.gather([model]), fog=sight.FOG_STANDARD,
                              n=120)
            v = sight.luma(rows)
            r = np.random.default_rng(seed)
            wiggle = np.convolve(r.normal(0, 1, 140), np.ones(9) / 9, mode="same")[10:130]
            return np.clip(v + noise * wiggle * 2.2, 0.0, 1.0)

        def curve(kind: str, noise: float, seed: int, x: float) -> m.VMobject:
            c = dg.brightness_curve(reading(kind, noise, seed), 4.4, 1.0)
            return c.shift(p(x, 2.55))

        left = [curve("tradesman", 0.25, 1, -3.6)]
        right = [curve("tradesman", 0.25, 2, 3.6)]
        self.add(left[0], right[0])

        def replace(states: list, new: m.VMobject) -> m.Animation:
            old = states[-1]
            states.append(new)
            return m.ReplacementTransform(old, new, run_time=1.0)

        def left_pass(kind: str, delay: float) -> m.Animation:
            f = fg.make(kind, lite=True)
            self.add(f)
            return m.Succession(passing(f, p(-7.7, 1.4), p(-0.6, 1.4), boy_left.eye_point(), 1.5,
                                        delay=delay), f.vanish(run_time=0.4))

        def right_cycle(kind: str, delay: float,
                        start: tuple[float, float] = (0.6, 1.2)) -> tuple[m.Animation, m.Animation]:
            f = fg.make(kind, heading=EAST, lite=True).move_to(p(*start))
            stop = p(4.0, 0.75)
            come = f.walk_to(stop, speed=1.6, end_heading=SOUTH)
            with _posed(f, stop, SOUTH):
                feel = boy_right.feel(f, corner=0, sound=False)
                leave = f.walk_to(p(7.8, 0.75), speed=1.6)
            with _posed(boy_right, p(4.0, -0.45)):
                back = boy_right.walk_to(p(4.0, -0.8), turn=False)
            t_feel = float(come.run_time)
            passer = m.Succession(m.Wait(delay), f.appear(run_time=0.3), come,
                                  m.Wait(float(feel.run_time) + 0.1), leave)
            boy = m.Succession(m.Wait(delay + 0.3 + t_feel), feel, back)
            return passer, boy

        # s06.039: passers go by on the left, the curve growing cleaner; the boy on the right
        # feels each passer; a passer offers the left boy a corner and he draws back
        r1, b1 = right_cycle("square", 0.0)
        self.line("s06.039",
                  m.AnimationGroup(left_pass(kinds[0], 0.0), left_pass(kinds[1], 2.2), r1, b1,
                                   replace(left, curve("square", 0.17, 3, -3.6)),
                                   replace(right, curve("square", 0.25, 4, 3.6))),
                  m.AnimationGroup(left_pass(kinds[2], 0.0),
                                   replace(left, curve("pentagon", 0.09, 5, -3.6))),
                  self._offer(boy_left),
                  cues=("It is astonishing", "the habitual practice of it", "the avoidance of the custom"))
        # the right-hand Pentagon fades in 0.5 s into s06.040, 1.6 u east of where the left-hand
        # Pentagon of s06.039 faded at the rule (at 0.0 s, 0.6 u east, he appeared 0.8 s after it,
        # just across the rule); his shorter walk brings him to the boy as before
        r2, b2 = right_cycle("pentagon", 0.5, start=(1.6, 1.0))
        # the right-hand Hexagon fades in 1.3 s after the left-hand one has faded at the rule,
        # 1.6 u east of it (at 5.2 s he appeared just across it as that one faded, one stranger
        # stepping through the wall, and at 6.2 s, 0.6 u east and 0.8 s later, he could still be
        # taken for that one). His shorter walk brings him to the boy when he came before (10.3 s),
        # so his reading still changes at 8.0 s at the same point of his approach, and he leaves
        # by 16.22 s, inside the line's 16.25 s
        r3, b3 = right_cycle("hexagon", 6.8, start=(1.6, 1.0))
        offerer = self._offerer
        self.line("s06.040",
                  m.AnimationGroup(left_pass(kinds[3], 0.4), left_pass(kinds[4], 2.6),
                                   left_pass(kinds[5], 4.8), left_pass(kinds[6], 7.0), r2, b2, r3, b3,
                                   m.Succession(offerer.walk_to(p(-0.9, -0.6), speed=1.2),
                                                offerer.vanish(run_time=0.5)),
                                   m.Succession(m.Wait(0.5), boy_left.walk_to(p(-4.0, -0.8),
                                                                              turn=False)),
                                   m.Succession(m.Wait(1.2), replace(left, curve("hexagon", 0.0, 6, -3.6))),
                                   m.Succession(m.Wait(8.0), replace(right, curve("hexagon", 0.25, 7, 3.6)))),
                  cues=("Just as, with you",))
        self.line_then("s06.041",
                       m.AnimationGroup(boy_left.grow(1.25), boy_right.grow(1.25)),
                       cues=("will ever learn",))

    def _offer(self, boy: fg.Figure) -> m.Animation:
        """A passer comes down and offers the seeing boy a corner to feel; he draws back."""
        offerer = fg.make("square", heading=WEST, lite=True).move_to(p(-1.3, 0.4))
        self._offerer = offerer
        come = offerer.walk_to(boy.centroid() + p(0.85, 0.45), speed=1.4)
        return m.Succession(offerer.appear(run_time=0.3), come,
                            boy.walk_to(p(-4.0, -1.3), turn=False, speed=1.2))

    # ── Shot B5: from the cradle; the University's rule (¶ 16: s06.042 to s06.044) ────

    def _cradle(self) -> None:
        self.clear_shot()
        self.shot(p(-530.0, 229.0), st.STREET)
        school = world.building("school", p(-538.0, 230.0), R=6)
        seminary = world.House(p(-523.5, 228.0), R=5.0)
        label_school = st.text("Public Elementary School", 32, smallcaps=True).move_to(p(-538.0, 223.0))
        label_sem = st.text("Seminary", 32, smallcaps=True).move_to(p(-523.5, 222.4))
        children = []
        pairs = []
        kinds = ["tradesman", "square", "workman", "tradesman", "square", "workman"]
        spots = [(-541.2, 232.6), (-538.0, 233.2), (-534.8, 232.6), (-541.4, 228.4),
                 (-538.0, 227.6), (-534.6, 228.4)]
        for k, ((x, y), kind) in enumerate(zip(spots, kinds)):
            a = _child(kind, EAST).move_to(p(x - 0.6, y))
            b2 = _child(kinds[(k + 1) % 6], WEST).move_to(p(x + 0.6, y))
            children += [a, b2]
            pairs.append((a, b2))
        nobles = [fg.make("hexagon", R=0.40, heading=NORTH).move_to(p(x, y)) for x, y in
                  ((-525.0, 229.6), (-522.6, 230.6), (-521.6, 227.6))]
        father = fg.make("hexagon", heading=NORTH).move_to(p(-531.8, 222.8))
        infant = fg.make("hexagon", R=0.2, heading=NORTH).move_to(p(-529.6, 223.4))
        child = fg.make("tradesman", R=0.35, heading=SOUTH).move_to(p(-532.4, 225.4))
        # the University's west gate, schematic, 30 u east: a wall with a gap; two students
        wall = st.polyline([p(-491.0, 224.0), p(-491.0, 228.8)], px=2.0)
        wall2 = st.polyline([p(-491.0, 231.2), p(-491.0, 233.2)], px=2.0)
        gate_line = st.polyline([p(-491.0, 228.8), p(-491.0, 231.2)], px=1.5)
        student = fg.make("hexagon", heading=-45 * DEG).move_to(p(-489.6, 230.6))
        other = fg.make("polygon:8", heading=135 * DEG).move_to(p(-488.4, 229.4))
        trees = m.VGroup(world.tree(p(-497.0, 230.4), height=2.0, seed=4),
                         world.tree(p(-499.0, 226.8), height=2.0, seed=5))
        rule = cards.official("University of Wentbridge",
                              ["to “feel” is regarded as a most serious fault, involving Rustication "
                               "for the first offense, and Expulsion for the second."], width=12.0,
                              numbered=False, shot=st.Shot(st.STREET))
        rule.move_to(p(-494.0, 236.0))
        self.add(school, seminary, label_school, label_sem, *children, *nobles, father, infant, child,
                 wall, wall2, student, other, trees)
        self.line("s06.042",
                  infant.walk_to(p(-530.6, 224.1), speed=fg.STROLL),
                  father.walk_to(p(-531.5, 224.75), speed=fg.HURRY),
                  cues=("is discouraged", "absolutely forbidden"))
        grow = infant.grow(2.0, run_time=1.5)
        outside = seminary.outside("men", distance=1.0)
        to_door = infant.walk_to(outside)
        with _posed(infant, outside, _ang(outside - p(-530.6, 224.1))):
            enter = infant.walk_to(seminary.door("men") + 0.8 * _u(18 * DEG))
        self.line("s06.043",
                  m.Succession(grow, to_door),
                  m.LaggedStart(*(a.feel(b2, sound=False) for a, b2 in pairs), lag_ratio=0.2),
                  m.Succession(enter, seminary.shut("men")),
                  cues=("From the cradle", "the Public Elementary schools", "higher Seminaries"))
        self.line_then("s06.044",
                       self.pan(p(-494.0, 230.0), run_time=5.0),
                       m.AnimationGroup(student.feel(other, sound=False), m.FadeIn(rule)),
                       student.walk([p(-491.0, 230.0), p(-493.0, 230.0)], speed=fg.HURRY),
                       m.Succession(m.Wait(0.6), m.Create(gate_line, run_time=0.4)),
                       cues=("and at our illustrious University", "a most serious fault",
                             "Rustication for the first offense", "for the second"))

    # ── Shot B6: the Tradesman's son (¶ 17: s06.045, s06.046) ─────────────────────────

    def _tradesman_son(self) -> None:
        self.clear_shot()
        self.shot(p(-600.0, 199.3), st.ROOM)
        house = world.House(p(-600.0, 200.0), R=3.0)
        father = fg.make("tradesman").move_to(p(-600.9, 199.8))
        son = fg.make("tradesman", R=0.35, heading=WEST).move_to(p(-599.3, 199.6))
        life = m.VGroup(st.polyline([p(-605.0, 195.9), p(-595.0, 195.9)], px=1.5),
                        *(st.polyline([p(-605.0 + 1.25 * k, 195.78), p(-605.0 + 1.25 * k, 196.02)],
                                      px=1.5) for k in range(1, 8)))
        bracket = dg.dashed_copy(st.polyline([p(-605.0, 196.15), p(-605.0, 196.35),
                                              p(-601.667, 196.35), p(-601.667, 196.15)], px=1.5))
        self.add(house, father, son)
        # two half turns by a given angle, toward the east wall by the south and back the same
        # way: a `turn_to(WEST)` written while the son still faced west was timed as no turn
        # and snapped him back in one frame (a motion's run time is fixed when it is written)
        self.line("s06.045",
                  m.Succession(son.turn_by(np.pi), son.turn_by(-np.pi)),
                  cues=("the art of Sight Recognition",))
        b = self._left("s06.046", "cannot afford")
        self.line("s06.046",
                  m.AnimationGroup(m.Create(life),
                                   self._fit(lambda s: father.walk_to(house.outside("men", distance=1.2),
                                                                      speed=s), b, fg.WALK),
                                   m.Succession(m.Wait(0.8), self._fit(
                                       lambda s: son.walk_to(house.door("men"), speed=s), b - 0.8,
                                       fg.WALK))),
                  m.Succession(m.Create(bracket, run_time=0.8), m.FadeOut(bracket, run_time=0.8)),
                  cues=("cannot afford", "a third of his life"))

    # ── Shot B7: two childhoods, and the race (¶ 17: s06.047a to s06.048b) ────────────

    def _race(self) -> None:
        self.clear_shot()
        self.shot(p(-7.0, 0.5), st.STREET)
        yard = st.polyline([p(-13.5, -0.8), p(-13.5, 5.2), p(-2.5, 5.2), p(-2.5, -0.8)], px=2.0)
        room = world.building("chamber", p(8.0, 2.2), R=4.0)
        # the youths' training is fog: a wash filling the twelve-sided room, fading at its walls
        room_fog = room_wash(p(8.0, 2.2), 4.0 * math.cos(math.pi / 12), 12, opacity=0.09)
        poor, pairs = [], []
        for k, y in enumerate((3.8, 2.2, 0.6)):
            x = -10.6 + 2.6 * k
            a = fg.make("tradesman", R=0.35, heading=EAST, lite=True).move_to(p(x - 0.6, y))
            b = _child("workman", WEST).move_to(p(x + 0.6, y))
            poor += [a, b]
            pairs.append((a, b))
        youths = [fg.make(k, R=0.35, heading=NORTH).move_to(p(8.0, y)) for k, y in
                  (("hexagon", -0.4), ("polygon:8", 0.8), ("hexagon", 2.0), ("polygon:8", 3.2))]
        self.add(yard, room, room_fog, *poor, *youths)
        self.line("s06.047a",
                  m.LaggedStart(*(a.feel(b, sound=False) for a, b in pairs), lag_ratio=0.15),
                  cues=("allowed to “feel”",))
        b = self._left("s06.047b", "a precocity and an early vivacity")
        darts = self._dart(poor, min(7.5, b), (-12.9, 0.2, -3.1, 4.6), seed=4)
        self.line("s06.047b",
                  darts,
                  m.AnimationGroup(self.pan(p(7.0, 0.5), run_time=4.9), *(y.eye_to(0.6) for y in youths)),
                  cues=("a precocity and an early vivacity", "listless behavior"))
        # the children stand wherever their darting left them; they line up south, grown
        line_up = [p(-12.4 + 1.8 * k, -0.3) for k in range(6)]
        poor_by_x = sorted(poor, key=lambda c: c.centroid()[0])
        b = self._left("s06.048a", "put their theory into practice")
        self.line("s06.048a",
                  m.AnimationGroup(*(y.grow(1.43, run_time=3.0) for y in youths),
                                   *(c.grow(1.43, run_time=3.0) for c in poor)),
                  m.AnimationGroup(m.FadeOut(room_fog), self.zoom(42.0, p(0.0, -4.0), run_time=2.5),
                                   *(self._fit(lambda s, c=c, q=q: c.walk_to(q, speed=s, end_heading=SOUTH),
                                               b, fg.HURRY, 2.4) for c, q in zip(poor_by_x, line_up))),
                  m.AnimationGroup(*(y.look_to(eye=1.4, luster=1.15, run_time=0.5) for y in youths)),
                  cues=("completed their University course", "put their theory into practice",
                        "a new birth"))
        b = self._left("s06.048b", "every art, science, and social pursuit")
        self.line_then("s06.048b",
                       m.AnimationGroup(*(c.walk_to(c.centroid() + p(0.0, -6.8)) for c in poor),
                                        *(y.walk_to(y.centroid() + p(0.0, -9.6), speed=fg.HURRY)
                                          for y in youths)),
                       self.pan(p(0.0, -8.0), run_time=4.5),
                       cues=("every art, science, and social pursuit", "rapidly overtake"))

    def _dart(self, kids, total: float, box, *, seed: int) -> m.Animation:
        """The poor children dart about the yard: each two quick legs to free spots inside the
        box (x0, y0, x1, y1), keeping clear of the others' spots."""
        rng = np.random.default_rng(seed)
        x0, y0, x1, y1 = box
        taken = [k.centroid() for k in kids]
        anims = []
        for i, k in enumerate(kids):
            path = []
            here = k.centroid()
            for leg in range(2):
                for _ in range(60):
                    q = p(rng.uniform(x0, x1), rng.uniform(y0, y1))
                    if np.linalg.norm(q - here) < 1.0:
                        continue
                    if all(np.linalg.norm(q - t) > 1.05 for j, t in enumerate(taken) if j != i):
                        break
                path.append(q)
                here = q
            taken[i] = path[-1]
            anims.append(self._fit(lambda s, k=k, path=path: k.walk(path, speed=s), total, 1.6, 2.4))
        return m.AnimationGroup(*anims)

    # ── Shot B8: the Examination, and those between (¶ 18: s06.049 to s06.052) ────────

    def _examination(self) -> None:
        self.clear_shot()
        self.shot(p(-2.0, 0.0), st.STREET)
        examiners = [fg.Priest(heading=WEST).move_to(p(4.0, 1.4)), fg.Priest(heading=WEST).move_to(p(4.0, -1.4))]
        kinds = ["hexagon", "polygon:8", "hexagon", "pentagon", "polygon:8", "hexagon", "hexagon", "polygon:8"]
        file_ = [fg.make(k, heading=EAST).move_to(p(2.4 - 1.2 * j, 0.0)) for j, k in enumerate(kinds)]
        w = p(-9.0, 0.0)
        graduates = [fg.make(k, heading=SOUTH).move_to(w + p(dx, dy)) for k, dx, dy in
                     (("hexagon", -1.4, 3.0), ("polygon:8", 0.0, 3.2), ("pentagon", 1.4, 3.0))]
        tradesmen = [fg.make("tradesman", heading=NORTH).move_to(w + p(dx, dy)) for dx, dy in
                     ((-1.4, -3.0), (0.0, -3.2), (1.4, -3.0))]
        self.add(*examiners, *file_, *graduates, *tradesmen)
        failure_1, failure_2 = file_[6], file_[7]
        passing_ = file_[:6]
        # docs/sound.md: → bed_irreg at s06.049 (crossfade 3 s), ducked as bed_plane is (12 dB)
        self.bed("bed_irreg", depth=12)
        b = self._left("s06.049", "fail to pass")
        with _posed(failure_1, failure_1.centroid() + p(0.6, 0.0)), \
                _posed(failure_2, failure_2.centroid() + p(0.6, 0.0)):
            fail_1 = self._fit(lambda s: failure_1.walk_to(w + p(0.6, 0.0), speed=s), b, fg.HURRY, 2.4)
            fail_2 = self._fit(lambda s: failure_2.walk_to(w + p(-0.6, 0.0), speed=s), b, fg.HURRY, 2.4)
        self.line("s06.049",
                  m.AnimationGroup(*(c.walk_to(c.centroid() + p(0.6, 0.0), speed=1.2) for c in file_)),
                  m.AnimationGroup(fail_1, fail_2),
                  m.LaggedStart(*(m.Succession(c.walk_to(c.centroid() + p(3.0, 0.0), speed=fg.HURRY),
                                               c.luster_to(1.15, run_time=0.4)) for c in passing_),
                                lag_ratio=0.05),
                  cues=("Only a few", "fail to pass", "Leaving Examination"))
        self.line("s06.050",
                  m.AnimationGroup(self.pan(w, run_time=3.0),
                                   failure_1.animate(run_time=1.2).dim(0.4),
                                   failure_2.animate(run_time=1.2).dim(0.4)),
                  cues=("The condition",))
        self.line("s06.051",
                  m.AnimationGroup(*(g.turn_to(NORTH) for g in graduates)),
                  m.AnimationGroup(*(t.turn_to(SOUTH) for t in tradesmen)),
                  cues=("Rejected from the higher class", "also despised by the lower"))
        cones = m.VGroup(*(sight.SightCone(g) for g in graduates))
        t1, t2 = tradesmen[0], tradesmen[1]
        self.line_then("s06.052",
                       m.AnimationGroup(*(g.turn_to(WEST) for g in graduates), m.FadeIn(cones)),
                       m.Succession(t1.feel(t2, sound=False),
                                    m.AnimationGroup(t1.walk_to(w + p(-2.6, -3.8), speed=fg.HURRY),
                                                     t2.walk_to(w + p(0.0, -4.7), speed=fg.HURRY))),
                       cues=("the Polygonal Bachelors and Masters of Arts", "native precocity"))

    # ── Shot B9: closed doors (¶ 18: s06.053, s06.054) ────────────────────────────────

    def _closed_doors(self) -> None:
        # s06.053 frames the three Men's doors of the street's east side (their middles at
        # y 135.1, 143.1, and 151.1); s06.054 follows the failure to the Women's door of the
        # house at (-594, 152), which at this framing lay on the frame's top edge
        self.clear_shot()
        self.shot(p(-584.0, 143.5), 34.0)
        town = world.TOWN.build((-612, 128, -556, 172), detail="full")

        def at(x: float, y: float):
            return next(hh for hh in town.submobjects if isinstance(hh, world.House)
                        and np.allclose(hh.center[:2], (x, y)))

        h136, h144, h152, hw152 = at(-576, 136), at(-576, 144), at(-576, 152), at(-594, 152)
        woman = fg.Woman(heading=EAST).move_to(p(-592.3, 152.4))
        failure = fg.make("hexagon", heading=NORTH).move_to(p(-585.0, 144.5))
        failure.dim(0.4)
        self.add(town, woman, failure)
        self.line("s06.053",
                  m.AnimationGroup(failure.walk_to(p(-585.0, 147.5)),
                                   m.LaggedStart(h136.shut("men"), h144.shut("men"), lag_ratio=0.5)),
                  h152.shut("men"),
                  cues=("The professions", "the public services"))
        child = fg.Irregular.perturbed(6, R=0.3, seed=7).move_to(p(-586.6, 150.2)).hypothetical()
        b = self._left("s06.054", "not actually debarred")
        # the frame's one move begins with his walk (a zoom begun while he moved would stop him)
        self.line_then("s06.054",
                       m.AnimationGroup(
                           self._fit(lambda s: failure.walk_to(p(-587.6, 151.6), speed=s,
                                                               end_heading=WEST), b, fg.WALK),
                           self.zoom(st.STREET, p(-587.5, 149.8), run_time=3.0)),
                       m.Succession(woman.turn_to(WEST), hw152.shut("women")),
                       m.Succession(m.FadeIn(child, run_time=0.7), m.FadeOut(child, run_time=0.7)),
                       cues=("not actually debarred", "the greatest difficulty", "positively Irregular"))

    # ── Shots B10, B11: a dim tumult before the bench; true mercy; one Irregular ──────

    def _tumult(self) -> None:
        self.clear_shot()
        self.shot(p(0.0, 1.5), st.HOUSE)
        kinds = ["polygon:10", "polygon:12", "polygon:16", "polygon:12", "polygon:20", "polygon:12",
                 "polygon:16", "polygon:12", "polygon:10"]
        statesmen = []
        for j, k in enumerate(kinds):
            x = -6.0 + 1.5 * j
            statesmen.append(fg.make(k, heading=NORTH).move_to(p(x, -2.4 + 0.02 * x * x)))
        rng = np.random.default_rng(55)
        members, placed = [], []
        mix = ["tradesman"] * 5 + ["workman"] * 5 + ["square"] * 2
        for kind in mix:
            for _ in range(400):
                q = p(rng.uniform(-9.3, -3.0), rng.uniform(3.7, 6.1))
                if all(np.linalg.norm(q - r) > 1.1 for r in placed) and np.linalg.norm(q - p(-2.0, 5.0)) > 1.3:
                    break
            placed.append(q)
            f = fg.make(kind, heading=EAST, lite=True).move_to(q)
            f.dim(0.6)
            members.append(f)
        tumult = fg.Crowd(members)
        leader = fg.make("hexagon", heading=EAST).set_luster(1.3).move_to(p(-2.0, 5.0))
        self.add(*statesmen, tumult, leader)
        b = self._left("s06.055", "It is from these specimens")
        run = min(9.4, b)
        self.line_then("s06.055",
                       m.AnimationGroup(tumult.drift(np.array([fg.HURRY, 0.0, 0.0]), run),
                                        self._fit(lambda s: leader.walk_to(p(16.8, 5.0), speed=s), b,
                                                  fg.HURRY, 2.2)),
                       m.LaggedStart(*(s.face(p(4.0, 5.0)) for s in statesmen[:5]), lag_ratio=0.2),
                       cues=("It is from these specimens", "the great Tumults and Seditions of past ages"),
                       after=[tumult.drift(np.array([fg.HURRY, 0.0, 0.0]), 1.5)])
        # silence: the bed fades in the pause, so the proposal and the last line play cold
        self.bed_stop("music", fade=1.5, at=self.time_of("s06.055", "leaders;", edge="end"))
        # two Statesmen turn inward toward the bench's middle, then a third, then a fourth: four
        # of nine, from the middle outward, conferring. (The middle one would not visibly turn;
        # toward the script's (0, -0.4) the left ones, still turned after the tumult, hardly
        # moved.)
        inward = p(0.0, -1.9)
        self.line("s06.056a",
                  self.quote("true mercy would dictate their entire suppression", at=p(0.0, 4.4)),
                  m.LaggedStart(m.AnimationGroup(statesmen[3].face(inward), statesmen[5].face(inward)),
                                statesmen[2].face(inward), statesmen[6].face(inward), lag_ratio=0.6),
                  cues=("and so great is the mischief", "an increasing minority"))
        proposal = cards.official("A Proposed Enactment",
                                  ["all who fail to pass the Final Examination of the University should "
                                   "be either imprisoned for life, or extinguished by a painless death."],
                                  numbered=False)
        proposal.move_to(p(0.0, 0.9))
        self.line("s06.056b",
                  m.AnimationGroup(*(s.vanish() for s in statesmen)),
                  m.Succession(m.Wait(0.4), m.FadeIn(proposal, run_time=1.5)),
                  cues=("by enacting", "all who fail to pass"))
        irregular = fg.Irregular.perturbed(5, seed=12, heading=EAST).move_to(p(-11.8, -3.0))
        self.add(irregular)
        self.line("s06.057",
                  irregular.walk_to(p(-1.0, -3.0), speed=1.8, end_heading=EAST),
                  m.FadeOut(proposal, run_time=1.2),
                  cues=("the subject of Irregularities", "a separate section"))
