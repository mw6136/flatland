"""§ 5, Of our methods of recognizing one another (script/s05.md), two parts, both `FlatScene`s.

S05A (s05.000 to s05.034): the section card; the reader's gifts drawn as flat line diagrams that
flatten into the plane; a street of every class seen as segments in the strip, then the strip
alone behind a blind; three marks for the three methods; voices as rings with a voiceprint per
class, converging higher up, and an Isosceles feigning a Hexagon's voice and a Circle's; two
strangers who cannot tell each other's class; the triptych of the three introduction formulas;
one felt corner and its readout for each class, a Soldier's brainless vertex, the inference of a
whole figure from one angle, the nobility's corners in the lenses of Wentbridge; the Felt who
must stand still, and the sneeze, cut before contact; the measured reason (eye to vertex); a row
of nobles from which the Octagon vanishes.

S05B (s05.035 to s05.063): the family staircase and the Board's seven votes, the Grandfather's
tear, the Ancestor's accident (abstract), the cell, the dimming relations, the register, and the
climb back to 60°; the critic's split frame (two lines inclined above, one line in the strip);
touch as a protractor, two angles told apart by touch; the Law of Nature, one Isosceles opening
half a degree a generation into the Regulars; the Alphabet of angles and its histogram; the
Specimens fettered in the Infant School with the pupils filing past; the cheap system and the
expensive one, side by side, a calendar page turning; the statesman's histogram; the School
Boards' votes and the verdict over empty fetters, in silence; the three marks again, the third
fading into the fog that § 6 begins with.

Draft:  python tools/draft.py S05A
Mix:    python tools/check_mix.py S05A

Scene code by docs/library.md § 19 (script/s05.md's library requests 3, 11, 16, 17):
`introduce` (reciprocal feeling), `voiceprint`, `fetter`, `Calendar`.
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
from flatland.sight import FOG_STANDARD, FOG_STREET, SightCone, Thing
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
# bed_plane's loop has passages about 10 dB above its median (near 24 s and 62 s of its 80 s);
# at the cue's level and depth those passages sit under 15 LU below a line (check_mix): here it
# plays 2 dB lower and ducks 11 dB under speech (the cue sheet's 9)
PLANE = {"gain": -2.0, "depth": 11.0}


# ── small geometry ──────────────────────────────────────────────────────────────────────


def unit(v: np.ndarray) -> np.ndarray:
    """`v` scaled to length 1 (in the plane)."""
    v = np.asarray(v, float)
    n = float(np.hypot(v[0], v[1]))
    return v / n if n > 1e-12 else v


def polar(r: float, a: float) -> np.ndarray:
    """The point at distance `r` in direction `a` (radians) from the origin."""
    return p(r * np.cos(a), r * np.sin(a))


def circle_pts(c: np.ndarray, r: float, n: int = 48, a0: float = 0.0) -> list[np.ndarray]:
    """A closed polygon of `n` sides approximating a circle (a styled path draws it)."""
    return [c + polar(r, a0 + 2 * np.pi * k / n) for k in range(n + 1)]


def regular_pts(c: np.ndarray, r: float, n: int, heading: float = NORTH) -> list[np.ndarray]:
    """A closed regular n-gon, vertex 0 at `heading`."""
    return [c + polar(r, heading + 2 * np.pi * k / n) for k in range(n + 1)]


def lines(polylines, *, px: float = 1.5, color=st.STONE, z: float = st.Z.OVER,
          shot: st.Shot | None = None) -> world.Lines:
    """Styled polylines in one path (`STONE` 1.5 px, a diagram's lines), restroked at cuts."""
    path = world.Lines(polylines, role="diagram", px=px, color=color, shot=shot)
    path.set_z_index(z)
    return path


def dashed_path(points: list[np.ndarray], *, closed: bool = False, px: float = 1.5,
                color=st.STONE, shot: st.Shot | None = None) -> dg.DashedPath:
    """A dashed polyline (6 px on, 6 off, one leaf)."""
    path = dg.DashedPath([(np.array(points, float), closed)], px=px, color=color, shot=shot)
    path.set_z_index(st.Z.OVER)
    return path


def flash(at: np.ndarray, *, color=st.STONE, radius: float = 0.15, length: float | None = None,
          lines_n: int = 12, px: float = 1.5, shot: st.Shot | None = None,
          run_time: float = 1.0) -> m.Animation:
    """`m.Flash` with its rays `px` pixels wide for the shot it is seen in (ManimGX's width is
    in scene units, far too heavy at CLOSE): the small contact rings of § 5."""
    s = shot or st.shot()
    return m.Flash(at, color=color, flash_radius=radius,
                   line_length=0.4 * radius if length is None else length, num_lines=lines_n,
                   line_stroke_width=s.sw(px), run_time=run_time)


def held(anim: m.Animation, seconds: float) -> m.Animation:
    """`anim` at its own length inside a cue of `seconds`: a cue stretches a group to its words,
    and a group stretched keeps each part's own time only when a part fills the words."""
    return m.AnimationGroup(anim, m.Wait(max(float(seconds), float(anim.run_time))))


def readout_at(text: str, at: np.ndarray, *, shot: st.Shot | None = None) -> m.Mobject:
    """A readout (roman 42, `EDGE`) centered at `at`."""
    return dg.readout(text, at, shot=shot)


def resized(old: m.Mobject, text: str, at: np.ndarray, width: float, *,
            run_time: float = 2.0) -> tuple[m.Animation, m.Mobject]:
    """A readout already on screen kept at its size on screen through a zoom to `width`: it
    becomes the same readout set for the new shot (at `at`) over the zoom's run time. A zoom
    and this replacement share `smooth` and both scale linearly, so the size on screen holds
    exactly (a readout set for one shot and seen in another reads 1.5 to 3 times too large or
    too small). Returns the animation (give it to the zoom's cue) and the new readout."""
    new = readout_at(text, at, shot=st.Shot(float(width)))
    return m.ReplacementTransform(old, new, run_time=run_time), new


def joining(mob: m.Mobject, anim: m.Animation, *, fade: float = 0.2) -> m.Animation:
    """`anim` on a mobject not yet in the scene, the mobject brought in by a short fade as
    `anim` begins. ManimGX brings a play's mobjects into the scene when the play begins,
    except those an animation introduces (`FadeIn`, `Create`): `dg.flicker`'s first readout
    and a tween of a group's member would otherwise show from the line's first word."""
    return m.Succession(m.FadeIn(mob, run_time=fade), anim)


def caption(text: str, left: np.ndarray, *, shot: st.Shot | None = None) -> m.Mobject:
    """A diagram caption (italic 36, `STONE`) with its left edge at `left`, centered on its y."""
    t = st.text(text, 36, italic=True, color=st.STONE, shot=shot)
    t.shift(np.asarray(left, float) - np.array([t.get_left()[0], t.get_center()[1], 0.0]))
    t.set_z_index(st.Z.OVER)
    return t


class Outline(m.VGroup):
    """A group of stroked lines whose opacity is its strokes' (and the fill of the dots flagged
    `_solid`): `set_opacity`, and so `.animate.set_opacity`, never fills a closed outline."""

    def set_opacity(self, opacity: float, family: bool = True) -> Outline:  # noqa: ARG002
        for leaf in self.family_members_with_points():
            if leaf.__dict__.get("_solid", False):
                leaf.set_fill(opacity=opacity)
            else:
                leaf.set_stroke(opacity=opacity)
        return self


def planned_from(fig: fg.Figure, at: np.ndarray, heading: float | None, make):
    """`make()` built with `fig` standing at `at` (turned to `heading`, if given), then `fig` put
    back as it was. A `feel` times its approach when it is written (its contact keeps that
    moment), so a feeling that follows a glide or another feeling in the same line is written
    from the pose it will begin from."""
    c0, h0 = fig.centroid(), float(fig.heading)
    turn = 0.0 if heading is None else float(heading) - h0
    fig.rotate(turn, about_point=c0)
    fig.shift(np.asarray(at, float) - c0)
    try:
        return make()
    finally:
        fig.shift(c0 - np.asarray(at, float))
        fig.rotate(-turn, about_point=c0)


# ── scene code (docs/library.md § 19): introduce, voiceprint, fetter, calendar ────────────


def introduce(a: fg.Figure, b: fg.Figure, *, hold: float = 0.6, sound: bool = False,
              speed: float = fg.GLIDE, back: float = 0.3) -> m.Animation:
    """`figures.introduce` (script/s05.md LR3, scene code): reciprocal feeling. Both strangers,
    standing front to front, glide halfway at `speed` until corner meets corner; one contact
    ring (radius 0.02 to 0.15 u, 0.4 s) and one tap if `sound`; contact held `hold` s; both
    withdraw `back` u in 0.4 s. Planned for where the two stand when it is written."""
    fa, fb = a.front(), b.front()
    meet = (fa + fb) / 2
    da, db = meet - fa, meet - fb
    dist = float(np.hypot(da[0], da[1]))
    T = max(0.25, dist / speed)
    ua, ub = unit(da), unit(db)
    ta, tb = a.centroid() + da, b.centroid() + db
    out = 0.4

    def leg(f: fg.Figure, there: np.ndarray, u: np.ndarray) -> m.Animation:
        return m.Succession(f.walk_to(there, speed=dist / T if dist > 1e-6 else speed, turn=False),
                            m.Wait(hold),
                            f.walk_to(there - back * u, speed=back / out, turn=False))

    parts: list[m.Animation] = [
        leg(a, ta, ua), leg(b, tb, ub),
        m.Succession(m.Wait(T), dg.rings(meet, count=1, r0=0.02, r1=0.15, run_time=0.4,
                                         opacity=0.6, color=st.EDGE)),
    ]
    if sound:
        parts.append(m.Succession(m.Wait(T), sfx.tap()))
    return m.AnimationGroup(*parts)


VOICE_SAMPLES = 97


def _voice_curve(sides: int, blend: float | None = None) -> np.ndarray:
    """A class's voice as 97 samples in −1..1: plainly different for 3, 4, and 5 sides, then
    converging on the Circle's (sides 0), the limit, from 6 sides up ("voices are assimilated")."""
    x = np.linspace(0.0, 1.0, VOICE_SAMPLES)
    env = np.sin(np.pi * x) ** 0.7
    circle = np.sin(2 * np.pi * 4.5 * x)
    own = {
        3: np.sin(2 * np.pi * 3 * x) + 0.65 * np.sin(2 * np.pi * 9 * x + 0.4),
        4: np.sin(2 * np.pi * 2 * x + 0.3) + 0.55 * np.sign(np.sin(2 * np.pi * 6 * x)) * 0.8,
        5: np.sin(2 * np.pi * 6.5 * x + 0.8) + 0.45 * np.sin(2 * np.pi * 1.5 * x),
    }
    if sides == 0:
        y = circle
    elif sides in own:
        y = own[sides]
    else:
        rng = np.random.default_rng(500 + sides)
        k1, k2 = rng.choice([2.0, 3.0, 5.5, 7.0, 8.5], size=2, replace=False)
        sig = np.sin(2 * np.pi * k1 * x + rng.uniform(0, 6.28)) + 0.6 * np.sin(
            2 * np.pi * k2 * x + rng.uniform(0, 6.28))
        w = 0.6 * 0.72 ** (sides - 6) if blend is None else float(blend)
        y = (1 - w) * circle + w * sig / max(1e-9, float(np.abs(sig).max()))
    y = y * env
    return y / max(1e-9, float(np.abs(y).max()))


class VoicePrint(Outline):
    """`diagram.voiceprint` (script/s05.md LR11, scene code): `.badge`, the class's small regular
    outline (r 0.15; a circle for sides 0) at the print's left, and `.wave`, its voice as a
    `STONE` waveform with the same number of points for every class (so `m.Transform` morphs one
    into another)."""

    def __init__(self, sides: int, at: np.ndarray, *, width: float = 1.2, height: float = 0.35,
                 blend: float | None = None, shot: st.Shot | None = None) -> None:
        c = np.asarray(at, float)
        left = c[0] - width / 2
        r = 0.15 * width / 1.2
        badge_c = p(left + r, c[1])
        if sides == 0:
            badge = lines([circle_pts(badge_c, r, 40)], shot=shot)
        else:
            badge = lines([regular_pts(badge_c, r, sides)], shot=shot)
        x0, x1 = left + 2.8 * r, c[0] + width / 2
        ys = _voice_curve(sides, blend) * height / 2
        xs = np.linspace(x0, x1, VOICE_SAMPLES)
        wave = lines([[p(x, c[1] + y) for x, y in zip(xs, ys)]], shot=shot)
        super().__init__(badge, wave)
        self.badge, self.wave, self.sides = badge, wave, sides


def voiceprint(sides: int, at: np.ndarray, *, width: float = 1.2, height: float = 0.35,
               blend: float | None = None, shot: st.Shot | None = None) -> VoicePrint:
    """A class's voiceprint glyph at `at` (script/s05.md LR11); `blend` overrides how much of the
    class's own voice it keeps against the Circle's (the impostor's feigned Polygon)."""
    return VoicePrint(sides, at, width=width, height=height, blend=blend, shot=shot)


def fetter(fig: fg.Figure, *, bars: int = 3, length: float = 0.25, px: float = 2.0) -> world.Lines:
    """`diagram.fetter` (script/s05.md LR16, scene code): short `STONE` bars across a Specimen's
    sides at fixed fractions of its length, independent of the figure (they stay when the
    Specimen is replaced)."""
    c, apex = fig.centroid(), fig.front()
    base = c - 0.5 * (apex - c)          # an Isosceles' centroid is two thirds down from the apex
    u = unit(apex - base)
    n = np.array([-u[1], u[0], 0.0])
    fracs = np.linspace(0.22, 0.72, bars) if bars > 1 else [0.45]
    segs = [[base + (apex - base) * f - n * length / 2, base + (apex - base) * f + n * length / 2]
            for f in fracs]
    return lines(segs, px=px, z=st.Z.OVER)


class Calendar:
    """`diagram.calendar` (script/s05.md LR17, scene code): a small page (`STONE` outline
    0.9 × 1.1 u, a header rule) with the month on it; `turn()` lifts the page, slides it up, and
    fades it as the next page with the next month shows (0.8 s, pure tweens). `page` is the
    page now shown (add it to the scene)."""

    W, H = 0.9, 1.1

    def __init__(self, at: np.ndarray, *, month: int = 1) -> None:
        self.at = np.asarray(at, float)
        self.month = int(month)
        self.page = self._page(self.month)

    def _page(self, month: int) -> m.VGroup:
        c, w, h = self.at, self.W, self.H
        x0, x1, y0, y1 = c[0] - w / 2, c[0] + w / 2, c[1] - h / 2, c[1] + h / 2
        frame = lines([[p(x0, y0), p(x1, y0), p(x1, y1), p(x0, y1), p(x0, y0)],
                       [p(x0, y1 - 0.26), p(x1, y1 - 0.26)]])
        number = readout_at(str(month), p(c[0], c[1] - 0.12))
        return m.VGroup(frame, number)

    def turn(self, *, run_time: float = 0.8) -> m.Animation:
        old = self.page
        self.month += 1
        self.page = self._page(self.month)
        return m.AnimationGroup(m.FadeOut(old, shift=0.7 * m.UP, run_time=run_time),
                                m.FadeIn(self.page, run_time=run_time))


# ── the marks of the three methods (s05.006, s05.013, s05.060) ───────────────────────────


class SeenMark(m.VGroup):
    """Mark 3, sight: `dg.seen_bar` with a peaked brightness profile. Its opacity is set on the
    gradient bar and its outline only: the bar's invisible gradient frame (a circle) must stay
    transparent, so `set_opacity` and `.animate.set_opacity` are safe on it."""

    def __init__(self, at: np.ndarray, *, width: float = 1.6) -> None:
        n = 64
        i = np.arange(n)
        v = 0.12 + 0.88 * np.exp(-((i - (n - 1) / 2) / (0.17 * n)) ** 2)
        g, e = np.array(st.GROUND.to_rgb()), np.array(st.EDGE.to_rgb())
        rows = np.column_stack([g * (1 - v)[:, None] + e * v[:, None], np.ones(n)])
        c = np.asarray(at, float)
        bar = dg.seen_bar(c + p(-width / 2, 0), c + p(width / 2, 0), rows, thickness=0.12)
        super().__init__(bar)

    def set_opacity(self, opacity: float, family: bool = True) -> SeenMark:  # noqa: ARG002
        bar = self.submobjects[0]
        bar[0].set_fill(opacity=opacity)
        bar[1].set_stroke(opacity=opacity)
        bar[2].set_fill(opacity=0.0).set_stroke(opacity=0.0)
        return self


def marks(state: str) -> tuple[Outline, Outline, SeenMark]:
    """The three marks at p(−3.6, 0.4), p(0, 0.4), p(3.6, 0.4): hearing (an `EDGE` dot inside two
    rings), feeling (two right-angle corners meeting point to point, those of two small squares
    on their corners, a contact ring), sight (the
    seen bar at 0.35, its turn is § 6). `state`: "first" (as built), "hearing" (as at s05.007),
    "feeling" (as at s05.060)."""
    c1, c2, c3 = p(-3.6, 0.4), p(0.0, 0.4), p(3.6, 0.4)
    dot = m.Dot(c1, radius=0.04).set_fill(st.EDGE, opacity=1.0).set_stroke(width=0)
    dot.set_z_index(st.Z.OVER)
    dot._solid = True
    mark1 = Outline(lines([circle_pts(c1, 0.30), circle_pts(c1, 0.55)]), dot)
    r = 0.3                     # two small squares standing on a corner, corner meeting corner
    mark2 = Outline(lines([regular_pts(c2 + p(-r, 0), r, 4, 0.0), regular_pts(c2 + p(r, 0), r, 4, np.pi),
                           circle_pts(c2, 0.15, 32)]))
    mark3 = SeenMark(c3)
    mark3.set_opacity(0.35)
    if state == "hearing":
        mark1.set_color(st.EDGE)
        mark2.set_opacity(0.2)
        mark3.set_opacity(0.1)
    elif state == "feeling":
        mark1.set_opacity(0.4)
        mark2.set_color(st.EDGE)
    return mark1, mark2, mark3


# ── S05A ─────────────────────────────────────────────────────────────────────────────────


class S05A(FlatScene):
    """¶ 1 to ¶ 6 (s05.000 to s05.034)."""

    section = "s05"
    start_width = st.ROOM
    start_center = (0.0, 0.0)

    def construct(self) -> None:
        self.part_open()                                   # the § 5 card over card_flat
        self.beat(0.5)                                     # 0.5 s of bare ground (bible § 9)
        self.readers_gifts()
        self.everyone_a_line()
        self.hearing()
        self.feeling_as_introduction()
        self.one_angle()
        self.danger_of_contact()
        self.part_close()                                  # to the ground; the bed is carried

    def span(self, line_id: str, phrase: str) -> float:
        """How long a phrase of the next line lasts (its first word's start to its last word's
        end), from the voice cache."""
        return self.predict(line_id, phrase, edge="end") - self.predict(line_id, phrase)

    # ¶ 1 (s05.001a to s05.002): the reader's gifts, in lines
    def readers_gifts(self) -> None:
        cells = {k: p(x, y) for k, (x, y) in enumerate(
            [(-4.6, 1.7), (0.0, 1.7), (4.6, 1.7), (-4.6, -1.5), (0.0, -1.5), (4.6, -1.5)], 1)}

        # 1. light and shade: a ball on a ground line, the sun, three rays past the ball, its shadow
        c = cells[1]
        B, R, gy = c + p(0.35, -0.35), 0.6, c[1] - 0.95
        S = c + p(-1.05, 0.95)
        d = B - S
        base, half = float(np.arctan2(d[1], d[0])), float(np.arcsin(R / np.linalg.norm(d[:2])))

        def to_ground(a: float, x_max: float) -> np.ndarray:
            u = polar(1.0, a)
            t = (gy - S[1]) / u[1]
            q = S + u * t
            if q[0] > x_max:                                  # clipped at the cell's edge
                q = S + u * (x_max - S[0]) / u[0]
            return q

        x_edge = c[0] + 1.5
        rays = [to_ground(base + half, x_edge), to_ground(base - half, x_edge),
                to_ground(base - half - 0.32, x_edge)]
        sun = [circle_pts(S, 0.12, 24)] + [[S + polar(0.19, k * np.pi / 4), S + polar(0.31, k * np.pi / 4)]
                                           for k in range(8)]
        x_sh0 = rays[1][0]
        shadow = dg.dashed_copy(m.Ellipse(width=x_edge - 0.05 - x_sh0, height=0.16).move_to(
            p((x_sh0 + x_edge - 0.05) / 2, gy)))
        light_shade = m.VGroup(lines([[c + p(-1.5, -0.95), c + p(1.5, -0.95)]]),
                               lines([circle_pts(B, R)]), lines(sun),
                               m.VGroup(*(st.dashed(S + unit(q - S) * 0.36, q) for q in rays)), shadow)

        # 2. two eyes, their sight lines converging on a dot
        c = cells[2]
        eyes = [dg.eye_glyph(c + p(-1.0, y), facing=EAST, size=0.45) for y in (0.45, -0.45)]
        target = c + p(1.15, 0.0)
        dot = m.Dot(target, radius=0.05).set_fill(st.STONE, opacity=1.0).set_stroke(width=0)
        two_eyes = m.VGroup(*eyes, *(dg.sight_line(c + p(-0.76, y), target) for y in (0.45, -0.45)), dot)

        # 3. perspective: two rails to a vanishing point, four ties shortening upward
        c = cells[3]
        vp, y0, half_w = c + p(0.0, 1.1), c[1] - 1.05, 1.2
        def rail_x(y: float) -> float:
            return half_w * (vp[1] - y) / (vp[1] - y0)
        ties = []
        for y in (y0 + 0.12, y0 + 0.78, y0 + 1.24, y0 + 1.55):
            w = rail_x(y) * 1.12
            ties.append([p(c[0] - w, y), p(c[0] + w, y)])
        perspective = lines([[p(c[0] - half_w, y0), vp, p(c[0] + half_w, y0)], *ties])

        # 4. colors as lines: a prism, one ray in, six dashed rays fanning out
        c = cells[4]
        pc, side = c + p(-0.15, -0.05), 1.2
        rad = side / np.sqrt(3)
        tri = regular_pts(pc, rad, 3, NORTH)
        left_mid, right_mid = (tri[0] + tri[1]) / 2, (tri[0] + tri[2]) / 2
        prism = m.VGroup(lines([tri]), lines([[c + p(-1.5, -0.45), left_mid]]),
                         m.VGroup(*(st.dashed(right_mid, c + p(1.5, 0.75 - 0.27 * k)) for k in range(6))))

        # 5. an angle of 40°
        c = cells[5]
        v = c + p(-0.9, -0.8)
        a1, a2 = v + polar(2.0, 0.0), v + polar(2.0, 40 * DEG)
        angle_diagram = m.VGroup(lines([[a1, v, a2]]), dg.angle_mark(v, a1, a2, radius=0.5))

        # 6. a circle, whole
        circle = lines([circle_pts(cells[6], 0.9, 64)])

        # the three dimensions, drawn flat: two solid axes and a third dashed, foreshortened
        o = p(0.06, -0.04)
        axes_xy = lines([[o + p(0.38, 0), o, o + p(0, 0.38)]])
        axes_z = dashed_path([o, o + polar(0.27, 225 * DEG)])

        self.line("s05.001a",
                  m.Create(light_shade, lag_ratio=0.3),
                  m.Create(two_eyes, run_time=1.2),
                  m.Create(perspective, run_time=1.2),
                  m.Create(prism, run_time=1.0),
                  cues=("shade as well as light", "two eyes", "knowledge of perspective",
                        "various colors"))
        self.sting("st_higher", at=self.word_time("shade as well as light"))
        self.line("s05.001b",
                  m.Create(angle_diagram, run_time=1.0),
                  m.Create(circle, run_time=2.0),
                  m.AnimationGroup(m.Create(axes_xy, run_time=0.9), m.Create(axes_z, run_time=0.9)),
                  cues=("see an angle", "complete circumference of a Circle", "Three Dimensions"))
        diagrams = [light_shade, two_eyes, perspective, prism, angle_diagram, circle, axes_xy]
        self.bed("bed_plane", carry=True, **PLANE)         # after the tableau sinks into the plane
        self.line("s05.002",
                  m.AnimationGroup(m.FadeOut(axes_z, run_time=1.0),
                                   *[d.animate(run_time=2.5).stretch(0.03, 1) for d in diagrams]),
                  m.AnimationGroup(*[d.animate(run_time=1.2).set_color(st.EDGE) for d in diagrams]),
                  cues=("how shall I make clear", "in Flatland"))

    # ¶ 2 (s05.003 to s05.005): everyone looks like a line
    def everyone_a_line(self) -> None:
        self.clear_shot()
        self.shot(p(-549, 86), st.STREET)
        town = world.TOWN.build((-590, 66, -508, 106), detail="plan")
        crowd = fg.Crowd.random(10, area=(-553.6, 85.5, -544.4, 93), seed=5, lite=True)
        members = crowd.members
        crowd.remove(*members)
        women = [f for f in members if isinstance(f, fg.Woman)]
        men = fg.Crowd([f for f in members if not isinstance(f, fg.Woman)])
        square = fg.character("square", heading=NORTH).move_to(p(-549, 82.0))
        self.add(town, men, *women)
        self.line("s05.003",
                  m.AnimationGroup(*[w.swaying("tick", seed=k) for k, w in enumerate(women)],
                                   square.appear(), men.mill(2.2, reach=0.6, seed=1)),
                  cues=("Recall what I told you above",))
        strip = self.sight(square, fog=FOG_STREET)        # "the Square's view"
        self.line("s05.004",
                  strip.show(),
                  square.turn_by(0.5, speed=0.3),
                  square.turn_by(-1.0, speed=0.4),
                  square.turn_by(0.5, speed=0.4),
                  cues=("All beings in Flatland", "animate or inanimate", "nearly the same",
                        "straight Line"))
        # The line does not breathe. The blind's fade, begun on its cue, takes the blind over
        # from the frame's breath, which then left it behind and bared a band of the street
        # at the frame's foot (13 px at 1080p in the final render, until the cut). The beat
        # breathes, and the blind, no longer tweened, rides it. The beat's breath draws the
        # random step that the line's would have drawn, so every breath after the cut is as
        # it was.
        self.line("s05.005", self.blind(), cues=("distinguished from another",), pause=0,
                  breathe=False)
        # the strip goes; the blind stays over the street until the cut, and lifts over the
        # next (empty) shot as its marks come in (lifted here, it showed the street again)
        self.beat(1.2, self.unsight())

    # ¶ 3 (s05.006 to s05.013): three methods; the first, hearing
    def hearing(self) -> None:
        # The blind is kept up across the cut, for s05.006 to lift. clear_shot keeps it in the
        # screen layer but forgets it, and blind(False) then faded a new, unseen blind, so the
        # real one vanished in one frame at the cut.
        blind = self._blind
        self.clear_shot(blind)
        self._blind = blind
        self.shot(p(0, 0), st.ROOM)
        mark1, mark2, mark3 = marks("first")
        self.line("s05.006", m.AnimationGroup(self.blind(False, run_time=0.6),
                                              m.LaggedStart(m.FadeIn(mark1), m.FadeIn(mark2),
                                                            m.FadeIn(mark3), lag_ratio=0.5,
                                                            run_time=1.5)))
        self.line("s05.007",
                  m.AnimationGroup(mark1.animate.set_color(st.EDGE), mark2.animate.set_opacity(0.2),
                                   mark3.animate.set_opacity(0.1)),
                  cues=("sense of hearing",))

        # the Square in the street; his friend in the house to the east, behind its west wall
        # (the Men's door is lower in that wall): every sight line from the Square to him
        # meets a wall, so only his voice reaches the Square
        self.clear_shot()
        self.shot(p(-546.5, 98.5), st.ROOM)
        self.add(world.TOWN.build((-590, 80, -508, 120), detail="plan"))
        square = fg.character("square", heading=NORTH).move_to(p(-548.4, 96.2))
        friend = fg.make("pentagon", heading=WEST).move_to(p(-541.4, 96.9))
        self.add(square, friend)
        cone = SightCone(square)
        print_friend = voiceprint(5, p(-541.4, 95.85))
        self.line("s05.008a",
                  m.FadeIn(cone),
                  m.AnimationGroup(friend.speak(), m.FadeIn(print_friend)),
                  m.AnimationGroup(square.face(friend), square.eye_to(1.2)),
                  cues=("far more highly developed", "distinguish by the voice",
                        "our personal friends"))

        # three unseen speakers just beyond the top edge, their rings arcing into view
        speakers = [(3, fg.make("tradesman", heading=SOUTH), -551.3),
                    (4, fg.make("square", heading=SOUTH), -548.2),
                    (5, fg.make("pentagon", heading=SOUTH), -545.1)]
        anims = []
        for sides, v, x in speakers:
            v.move_to(p(x, 103.45))
            anims.append(m.AnimationGroup(dg.rings(v, count=2, r1=1.2, run_time=0.7, gap=0.2),
                                          m.FadeIn(voiceprint(sides, p(x, 101.9)), run_time=0.6),
                                          square.face(v)))
        self.line("s05.008b", *anims, cues=("the Equilateral", "the Square", "the Pentagon"))

        # an Isosceles passes up the street, talking; the Square does not turn, no print
        iso = fg.make("workman", heading=NORTH).move_to(p(-550.9, 93.6))
        self.add(iso)
        self.line("s05.009",
                  m.AnimationGroup(iso.walk_to(p(-550.9, 97.6), speed=fg.HURRY),
                                   m.Succession(m.Wait(1.0), iso.speak())),
                  cues=("Isosceles",))

        # the ladder of voiceprints: the upper ones converge
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        sides = (3, 4, 5, 6, 8, 10, 12)
        prints = [voiceprint(n, p(0.4, -3.0 + k)) for k, n in enumerate(sides)]
        common = [voiceprint(0, pr.wave.get_center() - p(0.21, 0)).wave for pr in prints]
        for pr, cw in zip(prints, common):                 # the Circle's wave in each print's place
            cw.shift(pr.wave.get_center() - cw.get_center())
        # each print whole (its badge kept, the Circle's wave): a tween of a print's wave alone
        # brought the waves into the scene at the line's first word, ahead of their prints
        assimilated = [Outline(pr.badge.copy(), cw) for pr, cw in zip(prints, common)]
        self.line("s05.010",
                  m.LaggedStart(*[m.FadeIn(v) for v in prints], lag_ratio=0.25),
                  m.AnimationGroup(*[m.Transform(v, a, run_time=1.6)
                                     for v, a in zip(prints[3:], assimilated[3:])]),
                  m.AnimationGroup(*[v.animate.set_color(st.EDGE) for v in prints[:3]]),
                  m.AnimationGroup(*[v.animate.set_opacity(0.45) for v in prints[3:]]),
                  cues=("ascend in the social scale", "voices are assimilated", "a plebeian virtue",
                        "the Aristocracy"))

        # imposture: a noble Polygon's voice from beyond the frame, and an Isosceles steps in.
        # The feigned print is a Hexagon's, the lowest noble ("the highly organized Polygon" of
        # s05.033 is one too): a Decagon's badge, 0.2 u across, already reads as a circle, so
        # its change into the Circle's could not be seen. It keeps most of its own voice.
        self.clear_shot()
        house = world.House(p(1.6, 0.3), R=3.5)
        square = fg.character("square", heading=EAST).move_to(house.outside("men", distance=1.6))
        impostor = fg.make("workman", heading=SOUTH).move_to(p(-3.0, 4.95))
        self.add(house, square, impostor)
        feigned = voiceprint(6, p(-3.0, 3.4), width=1.6, height=0.46, blend=0.8)
        self.line("s05.011",
                  m.AnimationGroup(impostor.speak(reach=1.7), m.FadeIn(feigned),
                                   square.walk_to(square.get_center() + p(-0.8, 0), turn=False,
                                                  speed=fg.STROLL)),
                  cues=("danger of imposture",))
        circle_print = voiceprint(0, p(-3.0, 1.4), width=1.6, height=0.46)
        self.line("s05.012",
                  m.AnimationGroup(impostor.walk_to(p(-3.0, 2.6), speed=fg.HURRY),
                                   feigned.animate(run_time=1.0).shift(p(0, -2.0))),
                  m.AnimationGroup(impostor.speak(), m.Indicate(feigned, color=st.EDGE, scale_factor=1.0)),
                  m.AnimationGroup(impostor.speak(),
                                   m.Transform(feigned.wave, circle_print.wave, run_time=1.2),
                                   m.Transform(feigned.badge, circle_print.badge, run_time=1.2),
                                   m.Indicate(feigned, color=st.EDGE, scale_factor=1.0, run_time=1.2),
                                   square.eye_to(0.55)),
                  cues=("an Isosceles", "feign the voice of a Polygon", "that of a Circle himself"))

        # the second method
        self.clear_shot()
        mark1, mark2, mark3 = marks("hearing")
        self.add(mark1, mark2, mark3)
        self.line("s05.013",
                  m.AnimationGroup(mark1.animate.set_opacity(0.4),
                                   mark2.animate.set_color(st.EDGE).set_opacity(1.0)),
                  cues=("second method",))

    # ¶ 4 (s05.014 to s05.019b): feeling as introduction, in three panels
    def feeling_as_introduction(self) -> None:
        self.clear_shot()
        self.shot(p(-549, 110), st.ROOM)
        self.add(world.TOWN.build((-590, 92, -508, 128), detail="plan"))
        # wholly inside the frame (at its edges, y 106 and 114, they stood cut in half for 7 s)
        a = fg.make("tradesman", heading=NORTH).move_to(p(-548.4, 106.75))
        b = fg.make("tradesman", heading=SOUTH).move_to(p(-548.4, 113.25))
        self.add(a, b)
        # beside each, a small dashed guess flickering between two classes
        guesses = []
        for (k1, k2), at in ((("tradesman", "square"), p(-547.35, 109.0)),
                             (("square", "pentagon"), p(-549.45, 111.0))):
            g1 = fg.make(k1, R=0.25, heading=NORTH).move_to(at).hypothetical()
            g2 = fg.make(k2, R=0.25, heading=NORTH).move_to(at).hypothetical()
            guesses.append((g1, g2))
        self.line("s05.014",
                  m.AnimationGroup(a.walk_to(p(-548.4, 109.2)), b.walk_to(p(-548.4, 110.8))),
                  m.AnimationGroup(*(joining(g1, dg.flicker(g1, g2, rate=2.0, run_time=1.8))
                                     for g1, g2 in guesses)),
                  cues=("principal test of recognition", "not as to the individual"))

        # the triptych: the country, the town, fast society
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        rules = m.VGroup(*(dg.segment(p(x, -1.75), p(x, 3.6)) for x in (-2.37, 2.37)))
        cx = (-4.74, 0.0, 4.74)
        labels = m.VGroup(*(st.text(t, 32, smallcaps=True, color=st.STONE).move_to(p(x, 3.2))
                            for t, x in zip(("the country", "the town", "fast society"), cx)))
        trees = m.VGroup(world.tree(p(-6.2, 0.65), height=2.2, seed=3),     # clear of the frame's edge
                         world.tree(p(-3.1, 0.65), height=2.2, seed=4))
        wall = m.VGroup(st.polyline([p(-2.0, 2.55), p(-0.45, 2.55)], px=2.0),
                        st.polyline([p(0.45, 2.55), p(2.0, 2.55)], px=2.0))
        wall.set_z_index(st.Z.INANIMATE)
        intro_1 = fg.make("pentagon", heading=SOUTH).move_to(p(cx[0], 1.5))
        s1 = fg.make("square", heading=EAST).move_to(p(cx[0] - 1.0, 0.0))
        s2 = fg.make("tradesman", heading=WEST).move_to(p(cx[0] + 1.0, 0.0))
        intro_2 = fg.make("tradesman", heading=SOUTH).move_to(p(cx[1], 1.5))
        s3 = fg.make("tradesman", heading=EAST).move_to(p(cx[1] - 1.0, 0.0))
        s4 = fg.make("tradesman", heading=WEST).move_to(p(cx[1] + 1.0, 0.0))
        intro_3 = fg.Regular(6, R=0.46, heading=SOUTH).move_to(p(cx[2], 4.75))
        smith = fg.Regular(6, R=0.46, heading=NORTH).move_to(p(cx[2] - 1.0, -4.75))
        jones = fg.Regular(6, R=0.46, heading=WEST).move_to(p(7.85, 0.0))
        panel_1, panel_2, panel_3 = [intro_1, s1, s2], [intro_2, s3, s4], [intro_3, smith, jones]
        self.add(intro_3, smith, jones)
        self.line("s05.015",
                  m.Create(rules),
                  m.AnimationGroup(m.FadeIn(labels), m.FadeIn(trees), *[f.appear() for f in panel_1]),
                  cues=("introduction", "feeling"))
        self.line("s05.016a",
                  m.AnimationGroup(self.quote("\u201cPermit me to ask you to feel and be felt by my "
                                              "friend Mr. So-and-so\u201d", at=p(0, -2.7)),
                                   m.Succession(intro_1.turn_by(0.5), intro_1.turn_by(-1.0),
                                                intro_1.turn_by(0.5))),
                  cues=("Permit me",), speaker=intro_1)
        self.line("s05.016b", introduce(s1, s2, hold=0.8, sound=True), cues=("customary formula",))
        self.line("s05.017a",
                  m.AnimationGroup(*[f.animate.dim(0.5) for f in panel_1], m.FadeIn(wall),
                                   *[f.appear() for f in panel_2]),
                  intro_2.walk_to(p(cx[1], 0.9), speed=fg.HURRY),
                  cues=("in the towns", "are omitted"))
        self.line("s05.017b", speaker=intro_2)
        self.line("s05.017c", introduce(s3, s4, hold=0.5, sound=True, speed=0.8),
                  cues=("it is assumed",))
        self.line("s05.018a",
                  m.AnimationGroup(*[f.animate.dim(0.5) for f in panel_2],
                                   smith.walk_to(p(cx[2] - 1.0, 0.0), speed=fg.HURRY, end_heading=EAST),
                                   jones.walk_to(p(cx[2] + 1.0, 0.0), speed=fg.HURRY)),
                  intro_3.walk_to(p(cx[2], 1.0), speed=fg.HURRY),
                  cues=("dashing young gentlemen", "superfluous effort"))
        bars = []
        for x0, length in ((-6.6, 3.6), (-1.97, 2.0), (2.8, 0.5)):
            bar = m.Rectangle(width=length, height=0.07).set_fill(st.STONE, opacity=0.9).set_stroke(width=0)
            bar.move_to(p(x0 + length / 2, -1.3))
            bar.set_z_index(st.Z.OVER)
            bars.append(bar)
        self.line("s05.018b",
                  m.LaggedStart(*[m.GrowFromEdge(bar, m.LEFT) for bar in bars], lag_ratio=0.3),
                  m.Indicate(bars[2], color=st.EDGE, scale_factor=1.0),
                  cues=("still further curtailed", "technical sense"))
        # the older panels dim further (dim(k) is the amount: 0.3 would have brightened them
        # from the 0.5 they were dimmed to)
        self.line("s05.019a",
                  m.AnimationGroup(*[f.luster_to(1.15) for f in panel_3],
                                   *[f.animate.dim(0.7) for f in panel_1 + panel_2]),
                  cues=("polite or fast society",))
        self.line("s05.019b",
                  self.quote("\u201cMr. Smith, permit me to feel you Mr. Jones.\u201d", at=p(0, -2.7)),
                  introduce(smith, jones, hold=0.3, sound=True, speed=1.0),
                  cues=("Mr. Smith", "permit me to feel you"), speaker=intro_3)

    # ¶ 5 (s05.020 to s05.026): one angle tells all, except among the nobility
    def one_angle(self) -> None:
        self.clear_shot()
        square = fg.character("square", heading=EAST).move_to(p(-2.2, -0.6))
        pent = fg.make("pentagon", heading=WEST).move_to(p(0.6, -0.6))
        self.add(square, pent)
        c = pent.centroid()
        k = (0.5 + 0.14 / np.cos(np.pi / 5)) / 0.5        # 0.14 u outside every side, clear of the glow
        corners = [c + (v - c) * k for v in pent.vertices()]
        perimeter = m.VMobject()
        perimeter.set_points_as_corners([*corners, corners[0]])
        trace = dashed_path([*corners, corners[0]], closed=False)
        probe = m.Dot(corners[0], radius=0.05).set_fill(st.STONE, opacity=1.0).set_stroke(width=0)
        probe.set_z_index(st.Z.OVER + 1)
        self.line("s05.020",
                  m.AnimationGroup(m.FadeIn(probe, run_time=0.3),
                                   m.MoveAlongPath(probe, perimeter, run_time=6.0, rate_func=m.linear),
                                   m.Create(trace, run_time=6.0, rate_func=m.linear)),
                  m.FadeOut(probe, trace),
                  cues=("tedious process", "the class to which he belongs"))

        # three pairs: a felt corner and its readout for each class
        self.clear_shot()
        xs = (-4.6, 0.0, 4.6)
        feelers = [fg.make("square", heading=NORTH).move_to(p(x, -1.0)) for x in xs]
        tri = fg.make("tradesman", heading=SOUTH).move_to(p(xs[0], 0.4))
        sq = fg.make("square", heading=SOUTH).move_to(p(xs[1], 0.4))
        pent = fg.make("pentagon", heading=SOUTH).move_to(p(xs[2], 0.4))
        strangers = [tri, sq, pent]
        pairs = [f for pair in zip(feelers, strangers) for f in pair]
        readouts = [readout_at(t, s.front() + p(0.9, 0.05))
                    for t, s in zip(("60\u00b0", "90\u00b0", "108\u00b0"), strangers)]
        f3 = feelers[2]
        glide = p(0, 0.33)                                 # to 0.07 u from the corners
        feels = [planned_from(f, f.centroid() + glide, None,
                              lambda f=f, s=s: f.feel(s, hold=0.3, sound=True))
                 for f, s in zip(feelers, strangers)]
        self.line("s05.021",
                  m.LaggedStart(*[f.appear() for f in pairs], lag_ratio=0.1),
                  m.AnimationGroup(*(f.walk_to(f.centroid() + glide, turn=False, speed=0.5)
                                     for f in feelers)),
                  m.AnimationGroup(feels[0], m.FadeIn(readouts[0], run_time=0.6)),
                  m.AnimationGroup(feels[1], m.FadeIn(readouts[1], run_time=0.6)),
                  m.AnimationGroup(feels[2], m.FadeIn(readouts[2], run_time=0.6)),
                  cues=("Long practice and training", "discriminate at once", "equal-sided Triangle",
                        "Square", "Pentagon"))

        # a Soldier's brainless vertex: no contact needed
        soldier = fg.make("soldier", heading=WEST).move_to(p(7.95, -2.2))
        self.add(soldier)
        apex = p(4.4 - 0.667, -2.2)
        self.line("s05.022",
                  m.AnimationGroup(soldier.walk_to(p(4.4, -2.2), speed=fg.MARCH),
                                   m.Succession(m.Wait(1.7), f3.face(apex))),
                  m.FadeIn(readout_at(dg.degrees(2.6), apex + p(-0.15, -0.45)), run_time=0.6),
                  cues=("brainless vertex", "obvious to the dullest touch"))

        # one angle implies the whole figure; the nobility's do not settle
        corner = pent.front()
        close = st.Shot(st.CLOSE)
        inferred_5 = fg.make("pentagon", R=0.3, heading=SOUTH).move_to(p(6.5, 0.35)).hypothetical()
        inferred_5.restroke(close)
        dodeca = fg.make("polygon:12", heading=SOUTH).move_to(p(0.0, 4.75))
        self.add(dodeca)
        inferred_10 = fg.make("polygon:10", R=0.3, heading=SOUTH).move_to(p(1.15, 2.6)).hypothetical()
        inferred_12 = fg.make("polygon:12", R=0.3, heading=SOUTH).move_to(p(1.15, 2.6)).hypothetical()
        # the "108°" holds its size on screen through the zoom in and out (set for ROOM, it read
        # three times too large in the close-up)
        at108 = corner + p(0.9, 0.05)
        into_close, r108_close = resized(readouts[2], "108\u00b0", at108, st.CLOSE)
        back_out, _ = resized(r108_close, "108\u00b0", at108, st.ROOM)
        self.line("s05.023",
                  m.AnimationGroup(self.zoom(st.CLOSE, corner, run_time=2.0), into_close),
                  m.Create(inferred_5, run_time=1.2),
                  m.AnimationGroup(self.zoom(st.ROOM, p(0, 0), run_time=2.0), back_out,
                                   dodeca.walk_to(p(0.0, 2.6), speed=1.2),
                                   m.Succession(m.Wait(0.5), joining(
                                       inferred_10, dg.flicker(inferred_10, inferred_12, rate=3.0,
                                                               run_time=1.6)))),
                  cues=("feel a single angle", "once ascertained", "higher sections of the nobility"))

        # Wentbridge, the north lecture hall: a Master of Arts and a Doctor of Science
        self.clear_shot()
        self.shot(p(260, 235), st.ROOM)
        self.add(world.TOWN.building("university"))
        hall = p(260, 235)
        deca = fg.make("polygon:10", heading=SOUTH).move_to(hall + p(-1.6, 1.0))
        dodeca = fg.make("polygon:12", heading=SOUTH).move_to(hall + p(1.6, 1.0))
        ma = fg.make("hexagon", heading=NORTH).move_to(hall + p(0.0, -1.4))
        self.line("s05.024", m.LaggedStart(deca.appear(), dodeca.appear(), ma.appear(), lag_ratio=0.3))
        lens_at = (hall + p(-4.7, 1.45), hall + p(4.7, 1.45))
        ma_from = ma.centroid()
        deca_corner, ma_end = self.felt_corner(ma, deca)
        dodeca_corner = self.nearest_corner(dodeca, ma.front())
        lens_10, ro_10 = self.lens(deca, deca_corner, lens_at[0], "144\u00b0")
        lens_12, ro_12 = self.lens(dodeca, dodeca_corner, lens_at[1], "150\u00b0")
        r144 = readout_at("144\u00b0", ma_end + p(0, -0.9))
        r150 = readout_at("150\u00b0", ma_end + p(0, -0.9))
        self.line("s05.025",
                  ma.feel(deca, sound=False),
                  m.FadeIn(lens_10, ro_10),
                  m.AnimationGroup(m.FadeIn(lens_12, ro_12),
                                   joining(r144, dg.flicker(r144, r150, rate=4.0, run_time=1.3))),
                  cues=("Master of Arts", "ten-sided", "twelve-sided Polygon"))
        g20 = fg.make("polygon:20", heading=SOUTH).move_to(deca.centroid())
        g24 = fg.make("polygon:24", heading=SOUTH).move_to(dodeca.centroid())
        # the Doctor takes the Master's place, turned to the same corner, so he feels it at once
        # ("promptly") and his readout replaces the Master's where it stood (from the Master's
        # first place he faded in over the fading "144°" and walked 1.5 u to the corner)
        e = unit(deca_corner - ma_from)
        doctor = fg.make("polygon:8", heading=float(np.arctan2(e[1], e[0]))).move_to(ma_end)
        g20_corner, doctor_end = self.felt_corner(doctor, g20)
        g24_corner = self.nearest_corner(g24, doctor.front())
        lens_20, ro_20 = self.lens(g20, g20_corner, lens_at[0], "162\u00b0")
        lens_24, ro_24 = self.lens(g24, g24_corner, lens_at[1], "165\u00b0")
        r162 = readout_at("162\u00b0", doctor_end + p(0, -0.9))
        r165 = readout_at("165\u00b0", doctor_end + p(0, -0.9))

        def relens(old: m.VGroup, old_ro: m.Mobject, new: m.VGroup, new_ro: m.Mobject) -> m.Animation:
            """The lens morphs to the new corner; its readout crossfades (a morph of the figures
            scrambled them)."""
            return m.AnimationGroup(m.ReplacementTransform(old, new), m.FadeOut(old_ro, run_time=0.4),
                                    m.Succession(m.Wait(0.4), m.FadeIn(new_ro, run_time=0.5)))

        self.line("s05.026",
                  m.AnimationGroup(deca.vanish(), dodeca.vanish(), ma.vanish(), m.FadeOut(r144),
                                   g20.appear(), g24.appear(), doctor.appear()),
                  doctor.feel(g20, sound=False),
                  relens(lens_10, ro_10, lens_20, ro_20),
                  m.AnimationGroup(relens(lens_12, ro_12, lens_24, ro_24),
                                   joining(r162, dg.flicker(r162, r165, rate=8.0, run_time=2.8)),
                                   doctor.eye_to(0.7)),
                  cues=("Doctor of Science", "promptly and unhesitatingly", "twenty-sided",
                        "twenty-four sided member"))

    @staticmethod
    def nearest_corner(fig: fg.Figure, to: np.ndarray) -> np.ndarray:
        verts = fig.vertices()
        return verts[int(np.argmin(np.linalg.norm(verts - to, axis=1)))]

    def felt_corner(self, feeler: fg.Figure, felt: fg.Figure) -> tuple[np.ndarray, np.ndarray]:
        """The corner `feel` goes to (the one nearest the feeler's front) and where the feeler
        stands when the feeling is over (0.5 + 0.3 u back from it along his approach)."""
        P = self.nearest_corner(felt, feeler.front())
        e = unit(P - feeler.centroid())
        return P, P - 0.8 * e

    @staticmethod
    def lens(fig: fg.Figure, corner: np.ndarray, at: np.ndarray, label: str) -> tuple[m.VGroup, m.Mobject]:
        """A magnifier on a felt corner (zoom 6, radius 1.25: the script's 1.0 leaves no room for
        the readout inside) with its angle marked, and the angle's readout inside the lens (apart,
        so a change of lens can crossfade it)."""
        mag = dg.magnifier(fig, corner, zoom=6.0, radius=1.25, at=at)
        verts = list(fig.vertices())
        i = int(np.argmin([np.linalg.norm(v - corner) for v in verts]))
        a, b = verts[i - 1], verts[(i + 1) % len(verts)]
        c = np.asarray(at, float)
        mark = dg.angle_mark(c, c + (a - corner), c + (b - corner), radius=0.26)
        mark.set_z_index(st.Z.OVER + 2)
        inward = unit(fig.centroid() - corner)
        ro = readout_at(label, c + inward * 0.72)
        ro.set_z_index(st.Z.OVER + 2)
        return m.VGroup(mag, mark), ro

    # ¶ 6 (s05.027 to s05.034): the danger of contact
    def danger_of_contact(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        heading = st.text("The Female Code", 32, smallcaps=True, color=st.STONE).move_to(p(0, 3.0))
        rule = st.polyline([p(-2.4, 2.72), p(2.4, 2.72)], px=1.5)
        code_heading = m.VGroup(heading, rule)
        hexagon = fg.make("hexagon", heading=EAST).move_to(p(-1.6, 0.0))
        iso = fg.make("workman", heading=WEST).move_to(p(1.0, 0.0))
        self.add(hexagon, iso)
        apex = iso.front()
        near_apex = apex + p(-0.25 - 0.5, 0.0)
        self.line("s05.027",
                  m.FadeIn(code_heading),
                  hexagon.walk_to(near_apex, speed=fg.STROLL),
                  cues=("Legislative code concerning Women", "care and discretion"))
        self.line("s05.028",
                  m.AnimationGroup(m.FadeOut(code_heading), self.zoom(st.CLOSE, apex, run_time=2.0)),
                  cues=("the unwary Feeler",))
        close = st.Shot(st.CLOSE)
        contact = apex + p(-0.5, 0.0)
        self.line("s05.029",
                  m.AnimationGroup(hexagon.walk_to(contact, speed=0.5, turn=False),
                                   m.Succession(m.Wait(0.5), flash(apex, radius=0.15, shot=close))),
                  cues=("safety of the Feeler",), breathe=False)
        back_off = contact + p(-0.15, 0.0)
        lunge_span = self.span("s05.030", "promising friendship")
        self.line("s05.030",
                  m.AnimationGroup(iso.animate(rate_func=m.there_and_back, run_time=0.6).rotate(2 * DEG),
                                   hexagon.walk_to(back_off, turn=False, speed=0.5)),
                  iso.animate(rate_func=m.there_and_back, run_time=0.6).shift(p(0, 0.05)),
                  m.AnimationGroup(m.Wiggle(iso, scale_value=1.0, rotation_angle=0.01 * m.TAU,
                                            n_wiggles=6, run_time=1.5),
                                   iso.eye_to(1.4, run_time=0.15)),
                  m.Succession(m.Wait(max(0.0, lunge_span - 0.3)),
                               iso.animate(rate_func=m.rush_into, run_time=0.25).shift(p(-0.12, 0))),
                  cues=("A start", "a fidgety shifting", "violent sneeze", "promising friendship"))

        # cut before any contact: the measured reason
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        workman = fg.make("workman", heading=EAST).move_to(p(0.0, 0.6))
        square = fg.character("square", heading=EAST).move_to(p(0.0, -1.4))
        hexagon = fg.make("hexagon", heading=SOUTH).move_to(p(0.2, 1.7))
        self.line("s05.031",
                  m.AnimationGroup(workman.appear(), square.appear(), hexagon.appear()),
                  cues=("lower classes of the Triangles",))
        w_apex, w_eye = workman.front(), workman.eye_point()
        rulers = m.VGroup(self.ruler(w_eye, w_apex, below=0.28, label="10\u00bd in"),
                          self.ruler(square.eye_point(), square.front(), below=0.3, label="1 in"))
        self.line("s05.032",
                  m.FadeIn(rulers),
                  flash(w_apex, radius=0.12),
                  cues=("the eye is situated so far from their vertex", "that extremity of their frame"))
        side_point = p(0.2, 0.6 + 0.035 * (w_apex[0] - 0.2) / 1.0)
        self.line("s05.033",
                  m.Succession(hexagon.walk_to(side_point + p(0, 0.5), speed=0.5),
                               flash(side_point, radius=0.10)),
                  cues=("delicate touch of the highly organized Polygon",))

        # a row of nobles; the Octagon vanishes
        self.clear_shot()
        row = [fg.make(f"polygon:{n}", heading=SOUTH).move_to(p(x, 0.4))
               for n, x in zip((6, 8, 10, 12, 16), (-4.8, -2.4, 0.0, 2.4, 4.8))]
        self.add(*row)
        self.line("s05.034", row[1].vanish(), cues=("valuable life",))

    @staticmethod
    def ruler(a: np.ndarray, b: np.ndarray, *, below: float, label: str) -> m.VGroup:
        """A small Spaceland ruler from `a` to `b`, laid `below` u under them: a bar with a tick
        at each inch (11 to a unit) and its length read out at its right end (§ 5's eye to
        vertex, bible § 2.2: the Working Man's about 10½ in, the Square's about 1 in)."""
        a, b = np.asarray(a, float) + p(0, -below), np.asarray(b, float) + p(0, -below)
        d = unit(b - a)
        n = np.array([-d[1], d[0], 0.0])
        L = float(np.linalg.norm((b - a)[:2]))
        s = st.shot()
        ticks = [[a, b]]
        for i in range(int(np.floor(L * 11 + 1e-6)) + 1):
            q = a + d * i / 11.0
            h = s.u(10 if i % 5 == 0 else 6)
            ticks.append([q, q + n * h])
        ticks.append([b, b + n * s.u(10)])
        bar = lines(ticks, z=st.Z.OVER)
        t = caption(label, b + p(0.16, 0.02))
        return m.VGroup(bar, t)


# ── S05B ─────────────────────────────────────────────────────────────────────────────────


class S05B(FlatScene):
    """¶ 7 to ¶ 12 (s05.035 to s05.063)."""

    section = "s05"
    start_width = st.ROOM
    start_center = (3.0, 1.2)

    # the family staircase: generation k (0 the Ancestor, 5 the Grandfather, 6 the Father, 7 the
    # Square) at x = −9.0 + 2.4k on a rising diagonal, the Grandfather at (3.0, 0.6)
    # (the Ancestor 0.2 u further left, so his cell clears the next step's tread)
    X = [-9.2] + [-9.0 + 2.4 * k for k in range(1, 8)]
    Y = [0.6 + 0.8 * (k - 5) for k in range(8)]
    # a step below each figure; a readout under it, midway between the Ancestor's step and the
    # floor of his cell (at 0.62 and 1.05 the cell's wall ran along the readout's foot)
    TREAD, UNDER = 0.5, 0.98
    HOUSE_SHOT = st.Shot(st.HOUSE)
    ANGLES9 = (0.5, 1, 2, 5, 10, 20, 30, 45, 60)
    VALUES9 = (12, 9, 3, 2.5, 1.5, 1, 0.8, 0.6, 0.5)

    def construct(self) -> None:
        self.bed("bed_plane", carry=True, **PLANE)      # continues S05A's bed from 0 s
        self.build_staircase()                           # the world first: part_open fades it in
        self.part_open()                                 # 0.6 s from the bare ground
        self.beat(1.2, self.grandfather.appear(), m.Create(self.votes, lag_ratio=0.15))
        self.family_calamity()
        self.the_objection()
        self.touch_and_the_law()
        self.alphabet()
        self.cheap_and_dear()
        self.third_method()
        self.part_close()                                # the section's last part: to black

    def step(self, k: int) -> np.ndarray:
        return p(self.X[k], self.Y[k])

    def span(self, line_id: str, phrase: str) -> float:
        return self.predict(line_id, phrase, edge="end") - self.predict(line_id, phrase)

    def build_staircase(self) -> None:
        X, Y = self.X, self.Y
        self.treads = [lines([[p(X[k] - 0.85, Y[k] - self.TREAD), p(X[k] + 0.85, Y[k] - self.TREAD)]],
                             z=st.Z.INANIMATE) for k in range(8)]
        ancestor = fg.character("ancestor", heading=NORTH).move_to(self.step(0))
        gens = [fg.Isosceles(a, heading=NORTH, title="a son").move_to(self.step(k))
                for k, a in zip(range(1, 5), (58.0, 58.5, 59.0, 59.0))]
        for g in (ancestor, *gens):
            g.dim(0.6)
        relations = [fg.Isosceles(59.0, heading=NORTH, lite=True, title="a relation").move_to(p(x, y))
                     for x, y in ((-10.8, -5.4), (-9.6, -6.1), (-8.4, -5.75), (-7.2, -6.2), (-5.9, -5.7))]
        grandfather = fg.character("grandfather", heading=NORTH).move_to(self.step(5))
        father = fg.character("father", heading=NORTH).move_to(self.step(6))
        square = fg.character("square", heading=NORTH).move_to(self.step(7))
        # the Board's seven votes: short upright bars in an arc of radius 2.2 above the Grandfather
        votes = m.VGroup(*(lines([[q + p(0, -0.25), q + p(0, 0.25)]])
                           for q in (self.step(5) + polar(2.2, (40 + 100 * i / 6) * DEG) for i in range(7))))
        self.add(*self.treads[:6], ancestor, *gens, *relations)
        self.ancestor, self.gens, self.relations = ancestor, gens, relations
        self.grandfather, self.father, self.square, self.votes = grandfather, father, square, votes

    # ¶ 7 (s05.035 to s05.040): the family calamity
    def family_calamity(self) -> None:
        gf, anc, gens, votes = self.grandfather, self.ancestor, self.gens, self.votes
        gen1, gen2, gen3, gen4 = gens
        house = self.HOUSE_SHOT
        apex, bl, br = gf.vertices()
        four = readout_at("4 of 7", p(3.0, 3.45))
        ghost = fg.make("tradesman", R=1 / np.sqrt(3), heading=NORTH).move_to(gf.centroid()).hypothetical()
        self.line("s05.035",
                  gf.luster_to(1.1),
                  m.FadeIn(dg.equal_marks([bl, apex, br], count=1, closed=False)),
                  m.AnimationGroup(m.LaggedStart(*[v.animate.set_color(st.EDGE) for v in votes[:4]],
                                                 lag_ratio=0.3), m.FadeIn(four)),
                  m.Succession(m.Create(ghost, run_time=0.9), m.FadeOut(ghost, run_time=0.8)),
                  cues=("my excellent Grandfather", "least irregular of his unhappy Isosceles class",
                        "four out of seven votes", "the class of the Equal-sided"))
        at_anc = self.step(0) + p(0, -self.UNDER)
        r_anc = readout_at(dg.degrees(59.5), at_anc, shot=house)
        # "4 of 7", set for ROOM, keeps its size on screen as the camera draws back (shrunk with
        # the frame it fell under the type floor at HOUSE); 0.1 u higher, clear of the votes
        keep_four, four = resized(four, "4 of 7", p(3.0, 3.55), st.HOUSE)
        self.line("s05.036",
                  gf.weep(),
                  m.AnimationGroup(self.zoom(st.HOUSE, p(-0.6, -0.8), run_time=2.0), keep_four,
                                   m.Succession(m.Wait(2.0), m.LaggedStart(
                                       *[g.look_to(dim=0.0, run_time=0.6) for g in (gen4, gen3, gen2, gen1, anc)],
                                       lag_ratio=0.25))),
                  m.FadeIn(r_anc, run_time=0.6),
                  cues=("a tear in his venerable eye", "great-great-great-Grandfather", "59\u00b0 30\u2032"))

        # the accident, abstract: an apex enters an outline, the outline breaks into fragments
        a_apex = anc.front()
        great = fg.character("great_man", heading=SOUTH).move_to(a_apex + p(0, 0.02 + 0.5 + 0.8))
        contact = a_apex + p(0, 0.02 + 0.5)
        diagonal = st.dashed(a_apex + p(0, 0.02), a_apex + p(0, 1.02), px=2.0, color=st.EDGE)
        jolt = self.span("s05.037", "one sudden start")
        # the Ancestor's "59° 30′" keeps its size on screen through the close-up and back
        into_room, r_anc = resized(r_anc, dg.degrees(59.5), at_anc, st.ROOM)
        back_house, r_anc = resized(r_anc, dg.degrees(59.5), at_anc, st.HOUSE)
        self.line("s05.037",
                  m.AnimationGroup(self.zoom(st.ROOM, anc.get_center() + p(0.8, 0.6), run_time=2.0),
                                   into_room),
                  m.Wiggle(anc, scale_value=1.0, rotation_angle=0.004 * m.TAU, n_wiggles=6, run_time=1.6),
                  m.Succession(great.appear(run_time=0.3), great.walk_to(contact, speed=0.6),
                               dg.rings(a_apex + p(0, 0.01), count=1, r0=0.02, r1=0.15, run_time=0.4,
                                        opacity=0.6, color=st.EDGE)),
                  held(anc.animate(rate_func=m.there_and_back, run_time=0.3).shift(p(0.07, 0)), jolt),
                  m.AnimationGroup(anc.transfix(great), m.ShowPassingFlash(diagonal, time_width=0.6, run_time=1.0)),
                  cues=("my unfortunate Ancestor", "afflicted with rheumatism", "being felt by a Polygon",
                        "one sudden start", "through the diagonal"))
        self.sting("snap", at=self.word_time("through the diagonal") + 0.3, gain=-4)

        # the cell, the dimming relations, the step that drops
        cell = world.building("cell", self.step(0), R=1.8)      # on his step (the blow moved him)
        x1, y1 = self.X[1], self.Y[1]
        drop_line = st.dashed(p(x1 + 0.95, y1 - self.TREAD), p(x1 + 0.95, y1 - self.TREAD - 0.8), shot=house)
        r130 = readout_at(dg.degrees(1.5), p(x1 + 0.95 + 0.9, y1 - self.TREAD - 0.4), shot=house)
        self.line("s05.038",
                  m.Create(cell),
                  anc.luster_to(0.7),
                  m.AnimationGroup(self.zoom(st.HOUSE, p(-0.6, -0.8), run_time=2.0), back_house,
                                   m.Succession(m.Wait(2.0), m.LaggedStart(
                                       *[r.animate.dim(0.6) for r in self.relations], lag_ratio=0.15))),
                  m.AnimationGroup(gen1.animate.shift(p(0, -0.8)), self.treads[1].animate.shift(p(0, -0.8)),
                                   m.Create(drop_line), m.FadeIn(r130)),
                  cues=("long imprisonment", "degradation", "moral shock",
                        "threw back our family a degree and a half"))
        self.sting("door_soft", at=self.word_time("imprisonment"))

        # the register, the climb back, the Regulars
        register = cards.register("Register of Brains", [("the Ancestor", dg.degrees(59.5)),
                                                         ("the next generation", "58\u00b0")])
        register.move_to(p(-6.2, 3.1))
        count = dg.counter(0, p(-8.0, 0.45), align="right")
        count_cap = caption("generations", p(count.get_right()[0] + 0.3, 0.45))
        r58 = readout_at("58\u00b0", gen1.get_center() + p(0, -self.UNDER))
        r60 = readout_at("60\u00b0", self.step(6) + p(0, -self.UNDER))
        regulars_line = st.dashed(p(4.2, -1.4), p(4.2, 3.3))
        regulars_label = st.text("Regulars", 32, smallcaps=True, color=st.STONE)
        regulars_label.move_to(p(4.2 + 0.2 + regulars_label.width / 2, 3.55))
        father, square = self.father, self.square
        self.line("s05.039",
                  m.AnimationGroup(m.FadeIn(register), m.FadeIn(r58), m.FadeIn(count), m.FadeIn(count_cap),
                                   m.FadeOut(votes), m.FadeOut(four)),     # `four`: the HOUSE-sized one
                  m.AnimationGroup(m.LaggedStart(*[g.luster_to(1.15, run_time=0.7) for g in (gen2, gen3, gen4, gf)],
                                                 m.AnimationGroup(father.appear(), m.FadeIn(self.treads[6])),
                                                 lag_ratio=0.8),
                                   count.count_to(5, run_time=3.0, words=count_cap)),
                  m.FadeIn(r60, run_time=0.6),
                  m.AnimationGroup(m.Create(regulars_line), m.FadeIn(regulars_label), square.appear(),
                                   m.FadeIn(self.treads[7])),
                  cues=("registered at only 58\u00b0", "lapse of five generations", "the full 60\u00b0",
                        "Ascent from the Isosceles finally achieved"))
        self.line("s05.040", flash(anc.front(), radius=0.32, px=1.5, shot=house), cues=("one little accident",))

    # ¶ 8 (s05.041a to s05.043): the reader's objection, in a split frame
    def the_objection(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        v, a1, a2 = p(0, 0.9), p(-0.8, 2.3), p(0.8, 2.3)
        arm_1, arm_2 = dg.segment(v, a1, px=2.5, color=st.EDGE), dg.segment(v, a2, px=2.5, color=st.EDGE)
        arms = m.VGroup(arm_1, arm_2)
        square = fg.character("square", heading=NORTH).move_to(p(0, -1.2))
        # the Square from the paragraph's first words (a cut to an empty frame for 2.7 s before),
        # the angle with the readers
        self.line("s05.041a", square.appear(), m.Create(arms),
                  cues=("At this point", "better educated readers"))
        self.line("s05.041b",
                  m.AnimationGroup(m.Create(dg.angle_mark(v, a1, a2, radius=0.5)),
                                   m.FadeIn(readout_at(dg.degrees(59.5), p(1.9, 1.6)))),
                  cues=("angles and degrees",))
        self.line("s05.042", m.Indicate(arms, color=st.EYE, scale_factor=1.05),
                  cues=("two straight lines inclined to one another",))
        # R 0.7 ending at (1.1, 3.05): partly beyond the right arm as the Square sees it, and
        # 0.3 u under the frame's top (at R 0.8 and (1.15, 3.25) its top side lay on the edge)
        hexo = lines([regular_pts(p(1.1, 5.05), 0.7, 6, 0.0)], z=st.Z.INANIMATE)
        self.add(hexo)                                   # above the frame: the strip sees it come
        strip = self.sight(square, world=[Thing(arm_1), Thing(arm_2), Thing(hexo)], fog=FOG_STANDARD,
                           label="the Square\u2019s view")
        more = []
        for x, deg in ((-4.8, 30), (-2.6, 90), (4.8, 120)):
            vv = p(x, 1.6)
            pa, pb = vv + polar(0.9, NORTH + deg * DEG / 2), vv + polar(0.9, NORTH - deg * DEG / 2)
            more.append(m.VGroup(lines([[pa, vv, pb]]), dg.angle_mark(vv, pa, pb, radius=0.3),
                                 readout_at(f"{deg}\u00b0", vv + p(0, -0.42))))
        # each angle's arms and mark are drawn and its readout fades in: drawn by Create, a
        # glyph is filled before its counter is drawn, so every "0" and "°" showed as a solid
        # blob for a frame or two
        self.line("s05.043",
                  strip.show(),
                  hexo.animate(run_time=1.6).shift(p(0, -2.0)),
                  m.LaggedStart(*[m.AnimationGroup(m.Create(m.VGroup(a[0], a[1])), m.FadeIn(a[2]))
                                  for a in more], lag_ratio=0.3),
                  cues=("one straight line at a time", "bits of straight lines all in one straight line",
                        "register angles of different sizes"))
        self.objection_square = square

    # ¶ 9 (s05.044 to s05.048): touch is the protractor; the Law of Nature
    def touch_and_the_law(self) -> None:
        square = self.objection_square
        v = p(0, 0.9)
        prot = dg.protractor(v, radius=1.2)
        nums = prot[1]
        # 0, 90, and 180 only: the arms run through "60" and "120", and at this radius "30" and
        # "150" sit on "0" and "180"
        for t in [nums[1], nums[2], nums[4], nums[5]]:
            nums.remove(t)
        # the arc and its ticks are drawn and the figures fade in (drawn by Create, each "0"
        # and the "8" showed filled solid for a frame or two)
        self.line("s05.044",
                  m.AnimationGroup(self.unsight(), square.walk_to(p(0, 0.4), speed=fg.WALK)),
                  m.AnimationGroup(flash(v, radius=0.12), m.Create(prot[0]), m.FadeIn(nums)),
                  cues=("we can infer them", "great precision"))

        # two angles the eye cannot tell apart, told apart by touch
        self.clear_shot()
        left = fg.Isosceles(59.5, heading=NORTH).move_to(p(-1.0, -0.6))
        right = fg.Isosceles(59.98, heading=NORTH, title="an Isosceles").move_to(p(1.0, -0.6))  # reads as 60°
        square = fg.character("square", heading=SOUTH).move_to(p(0, 1.2))
        r_left = readout_at(dg.degrees(59.5), p(-1.0, -1.45))
        r_right = readout_at("60\u00b0", p(1.0, -1.45))
        feel_l = square.feel(left, sound=False, hold=0.3)
        P = left.front()
        e = unit(P - square.centroid())
        feel_r = planned_from(square, P - 0.8 * e, float(np.arctan2(e[1], e[0])),
                              lambda: square.feel(right, corner=0, sound=False, hold=0.3))
        t_l = feel_l.animations[0].marks.get("contact", 1.5)
        t_r = feel_r.animations[0].marks.get("contact", 1.5)
        self.line("s05.045",
                  m.AnimationGroup(left.appear(), right.appear(), square.appear()),
                  m.Succession(m.AnimationGroup(feel_l, m.Succession(m.Wait(t_l), m.FadeIn(r_left, run_time=0.5))),
                               m.AnimationGroup(feel_r, m.Succession(m.Wait(t_r), m.FadeIn(r_right, run_time=0.5)))),
                  cues=("sense of touch", "far more accurately"))

        # the Law of Nature: half a degree a generation, to the Regulars
        self.clear_shot()
        reg_line = st.dashed(p(-6.4, 2.4), p(6.4, 2.4))
        reg_label = st.text("Regulars", 32, smallcaps=True, color=st.STONE)
        reg_label.move_to(p(6.4 - reg_label.width / 2, 2.72))
        spec = fg.make("specimen:0.5", heading=NORTH).move_to(p(0, -0.6))
        # the Regulars' line from the first words (the cut left the frame empty for 2.9 s), the
        # Specimen with the "great natural helps"
        self.line("s05.046", m.AnimationGroup(m.Create(reg_line), m.FadeIn(reg_label)), spec.appear(),
                  cues=("Nor must I omit", "great natural helps"))
        angle = dg.angle_counter(p(0, -1.9), value=0.5)  # its ° set off (library)
        gen_cap = caption("generation", p(1.55, -1.9))
        gen = dg.counter(1, p(gen_cap.get_right()[0] + 0.3, -1.9), align="left")
        gen.shift(np.array([gen_cap.get_right()[0] + 0.25 - gen.get_left()[0], 0.0, 0.0]))
        steps = [m.AnimationGroup(spec.angle_to(a, run_time=0.6), angle.count_to(a, run_time=0.6),
                                  gen.count_to(k, run_time=0.6))
                 for k, a in enumerate((1.0, 1.5, 2.0, 2.5), 2)]
        self.line("s05.047",
                  m.AnimationGroup(m.FadeIn(angle), m.FadeIn(gen), m.FadeIn(gen_cap)),
                  m.Succession(*steps),
                  cues=("half a degree, or thirty minutes", "by half a degree in every generation"))
        self.line("s05.048",
                  m.AnimationGroup(spec.angle_to(60.0, run_time=3.0), angle.count_to(60.0, run_time=3.0),
                                   gen.count_to(120, run_time=3.0)),
                  spec.walk_to(p(0, 2.95), speed=fg.HURRY),       # across the line, its apex clear of the top
                  cues=("goal of 60\u00b0", "enters the class of Regulars"))

    # ¶ 10 (s05.049 to s05.052b): the Alphabet of angles
    def alphabet(self) -> None:
        self.clear_shot()
        xs = [-6.0 + 1.5 * k for k in range(9)]
        letters = [fg.make(f"specimen:{a}", heading=NORTH).move_to(p(x, 0.6)) for a, x in zip(self.ANGLES9, xs)]
        labels = [readout_at(dg.degrees(a), p(x, -0.5)) for a, x in zip(self.ANGLES9, xs)]
        wall = lines([[p(-6.9, 1.8), p(6.9, 1.8)]], px=2.0, z=st.Z.INANIMATE)
        self.bed("bed_iso")                              # the Alphabet of angles; the Specimens
        # the scale ascends from "Nature herself" to "up to 60°", left to right (on "Alphabet of
        # angles" the frame stood empty for the paragraph's first 4.8 s)
        self.line("s05.049",
                  m.LaggedStart(*[m.AnimationGroup(f.appear(), m.FadeIn(r)) for f, r in zip(letters, labels)],
                                lag_ratio=0.5, run_time=6.4),
                  m.Create(wall),
                  cues=("Nature herself", "Elementary School"))
        hist = dg.bars(self.VALUES9, origin=p(-6.75, -2.2), width=13.5, height=4.6)
        self.line("s05.050a",
                  m.AnimationGroup(*[f.vanish() for f in letters],
                                   *[r.animate.move_to(slot) for r, slot in zip(labels, hist.slots)],
                                   m.FadeOut(wall)),
                  m.AnimationGroup(m.Create(hist.baseline, run_time=0.6),
                                   m.LaggedStart(*[m.GrowFromEdge(b, m.DOWN) for b in hist.bars], lag_ratio=0.1)),
                  cues=("occasional retrogressions", "extraordinary fecundity"))
        self.line("s05.050b",
                  m.AnimationGroup(*[b.animate.set_color(st.EDGE) for b in hist.bars[:2]]),
                  m.AnimationGroup(*[b.animate.set_color(st.EDGE).set_fill(opacity=0.35).set_stroke(opacity=0.7)
                                     for b in hist.bars[2:5]]),
                  cues=("vast superfluity", "up to 10\u00b0"))
        x_div = -6.75 + 1.5 * 5                          # between the 10° and the 20° bars
        divide = st.dashed(p(x_div, -2.2), p(x_div, 2.75))
        tops = [float(b.get_top()[1]) for b in hist.bars]
        spots = [(4, 0.0), (3, -0.25), (3, 0.25), (2, -0.25), (2, 0.25), (1, -0.25), (1, 0.25),
                 (0, -0.25), (0, 0.25)]
        stream = []
        for k, ((i, dx), a) in enumerate(zip(spots, (1.0, 0.5, 2.0, 1.0, 5.0, 0.5, 1.0, 0.5, 1.0))):
            sliver = fg.Isosceles(a, side=0.45, heading=WEST, z=st.Z.OVER + 1, title="a Specimen")
            sliver.move_to(p(xs[i] + dx, tops[i] + 0.3))
            stream.append(m.Succession(m.Wait(0.18 * k), sliver.appear(run_time=0.3),
                                       sliver.walk_to(p(-7.8, tops[i] + 0.3), speed=3.2, turn=False)))
        self.line("s05.051",
                  m.Create(divide),
                  m.AnimationGroup(*stream),
                  cues=("destitute of civic rights", "devoted by the States"))

        # the Infant School: the Specimens fettered along its north wall
        self.clear_shot()
        self.shot(p(-520, 165), st.ROOM)
        self.add(world.TOWN.building("school"))
        wall_y = 166.93
        specimens = [fg.make(f"specimen:{a}", heading=SOUTH).move_to(p(-523.85 + 1.1 * k, wall_y - 0.12 - 0.333))
                     for k, a in enumerate((0.5, 1, 1.5, 2, 3, 5, 7, 10))]
        self.add(*specimens)
        label = st.text("Infant School", 32, smallcaps=True, color=st.STONE).move_to(p(-520, 163.55))
        pupils = [fg.Regular(n, R=0.35, heading=EAST, title="a pupil").move_to(p(-524.45 + 0.85 * k, 165.32))
                  for k, n in enumerate((3, 3, 4, 3, 5, 3))]    # one mixed class (ruling 18)
        self.line("s05.052a",
                  m.LaggedStart(*[m.Create(fetter(sp)) for sp in specimens], lag_ratio=0.1),
                  m.AnimationGroup(m.FadeIn(label), *[f.appear() for f in pupils]),
                  cues=("Fettered immovably", "Infant Schools"))
        self.line("s05.052b",
                  m.AnimationGroup(*[f.animate(run_time=8.8, rate_func=m.linear).shift(p(4.4, 0)) for f in pupils],
                                   m.LaggedStart(*[flash(sp.front(), radius=0.10) for sp in specimens],
                                                 lag_ratio=0.6, run_time=8.8)),
                  cues=("offspring of the Middle Classes",))

    # ¶ 11 (s05.053 to s05.059): the cheap system and the expensive one
    def halves(self, *, years: int = 1) -> dict:
        """Two schoolroom walls side by side (diagram space): each a wall at y = 1.4 with five
        fettered Specimens below it; the years on the left, a calendar on the right."""
        yc = 1.4 - 0.1 - 0.333
        angles = (0.5, 1, 2, 3, 5)

        def row(xs):
            return [fg.make(f"specimen:{a}", heading=SOUTH).move_to(p(x, yc)) for a, x in zip(angles, xs)]

        H = {"rule": lines([[p(0, -3.4), p(0, 2.3)]], z=st.Z.INANIMATE),
             "wall_l": lines([[p(-6.6, 1.4), p(-0.5, 1.4)]], px=2.0, z=st.Z.INANIMATE),
             "wall_r": lines([[p(0.5, 1.4), p(6.6, 1.4)]], px=2.0, z=st.Z.INANIMATE),
             "left": row((-5.6, -4.5, -3.4, -2.3, -1.2)),
             "right": row((1.2, 2.3, 3.4, 4.5, 5.6)),
             "right_2": row((1.2, 2.3, 3.4, 4.5, 5.6)),
             # the years and the calendar 1.35 u under the frame's top: s05.059's quotation
             # takes the top band, and the calendar must stay clear of it after the zoom
             "years": dg.counter(years, p(-5.3, 2.65), align="left"),
             "cal": Calendar(p(6.0, 2.65), month=1)}
        H["fet_l"] = [fetter(sp) for sp in H["left"]]
        H["fet_r"] = [fetter(sp) for sp in H["right"]]
        H["years_cap"] = caption("year", p(-6.6, 2.65))
        H["years"].shift(np.array([H["years_cap"].get_right()[0] + 0.25 - H["years"].get_left()[0], 0.0, 0.0]))
        return H

    def cheap_and_dear(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        H = self.halves()
        self.add(H["rule"], H["wall_l"], *H["left"], *H["fet_l"], H["years"], H["years_cap"])
        self.line("s05.053", H["years"].count_to(3, run_time=1.0), cues=("several years",))
        cal = H["cal"]
        self.line("s05.054",
                  m.AnimationGroup(m.FadeIn(H["wall_r"]), m.FadeIn(cal.page), *[sp.appear() for sp in H["right"]],
                                   *[m.Create(fe) for fe in H["fet_r"]]),
                  m.AnimationGroup(cal.turn(run_time=0.7),
                                   m.Succession(m.Wait(0.15), m.AnimationGroup(*[sp.vanish(run_time=0.35) for sp in H["right"]])),
                                   m.Succession(m.Wait(0.45), m.AnimationGroup(*[sp.appear(run_time=0.3)
                                                                                for sp in H["right_2"]]))),
                  cues=("better regulated regions", "every month"))
        t = self.word_time("every month")
        self.sting("page", at=t)
        self.sting("page", at=t + 0.7)
        self.line("s05.055", H["years"].count_to(4, run_time=1.5), cues=("average duration",))
        flick = []
        # every other readout a row lower: the worn values ("1° 30′" to "5° 30′") are as wide as
        # the Specimens are apart, and on one row they ran into one another
        for k, (sp, tv, wv) in enumerate(zip(
                H["left"], ("0\u00b0 30\u2032", "1\u00b0", "2\u00b0", "3\u00b0", "5\u00b0"),
                ("1\u00b0", "1\u00b0 30\u2032", "2\u00b0 30\u2032", "3\u00b0 30\u2032", "5\u00b0 30\u2032"))):
            at = sp.front() + p(0, -0.42 if k % 2 == 0 else -0.92)
            true_r = readout_at(tv, at)
            flick.append(joining(true_r, dg.flicker(true_r, readout_at(wv, at), rate=2.0, run_time=2.8)))
        apexes = [sp.front() for sp in H["left"]]
        self.line("s05.056",
                  m.Indicate(H["wall_l"], color=st.EDGE, scale_factor=1.0),
                  m.AnimationGroup(*flick),
                  m.LaggedStart(*[flash(a, radius=0.10) for a in apexes * 2], lag_ratio=0.14),
                  cues=("cheaper schools", "diminished accuracy of the angles", "a few weeks of constant"))

        # the statesman's histogram
        self.clear_shot()
        hist = dg.bars(self.VALUES9, origin=p(-4.2, -2.2), width=10.8, height=4.6)
        for b in hist.bars[:2]:
            b.set_color(st.EDGE)
        for b in hist.bars[2:5]:
            b.set_color(st.EDGE).set_fill(opacity=0.35).set_stroke(opacity=0.7)
        labels = [readout_at(dg.degrees(a), slot) for a, slot in zip(self.ANGLES9, hist.slots)]
        divide = st.dashed(p(-4.2 + 1.2 * 5, -2.2), p(-4.2 + 1.2 * 5, 2.75))
        priest = fg.make("priest", heading=EAST, title="a statesman").move_to(p(-5.6, 0.0))
        self.add(hist.baseline, *hist.bars, *labels, divide, priest)
        self.line("s05.057",
                  m.AnimationGroup(*[b.animate.stretch(0.93, 1, about_edge=m.DOWN) for b in hist.bars[:2]]),
                  priest.eye_to(1.15),
                  cues=("slightly yet perceptibly", "constantly keeps in view"))

        # the two walls again; the School Boards' votes; the verdict over empty fetters, in silence
        self.clear_shot()
        H = self.halves(years=4)
        cal = H["cal"]
        cal.month, cal.page = 2, cal._page(2)
        self.add(H["rule"], H["wall_l"], *H["left"], *H["fet_l"], H["years"], H["years_cap"],
                 H["wall_r"], *H["right_2"], *H["fet_r"], cal.page)
        votes = m.VGroup(*(lines([[q + p(0, -0.25), q + p(0, 0.25)]])
                           for q in (p(-3.4, -3.3) + polar(2.2, (40 + 100 * i / 6) * DEG) for i in range(7))))
        # each vote drawn by its own Create, so the second cue's tweens of four of them do not
        # bring those four into the scene at the line's first word
        self.line("s05.058",
                  m.LaggedStart(*[m.Create(v) for v in votes], lag_ratio=0.15),
                  m.LaggedStart(*[v.animate.set_color(st.EDGE) for v in votes[:4]], lag_ratio=0.3),
                  cues=("popularly elected School Boards", "the cheap system"))
        self.bed_stop("music", fade=1.5)                 # the verdict lands on nothing
        quote = cards.quotation("expense is the truest economy", shot=cards.SCREEN)
        quote.move_to(p(0.0, 3.2))
        level(quote, 0.0)
        self.add_to_screen(quote, live=True)             # held still while the camera moves in
        self.line("s05.059",
                  m.AnimationGroup(level_to(quote, 1.0, run_time=0.8),
                                   *[sp.vanish() for sp in H["right_2"]], cal.turn()),
                  self.zoom(8.0, p(3.0, 1.4), run_time=3.5),       # the calendar right of the quotation
                  cues=("I am myself disposed", "one of the many cases"), pause=0)
        self.beat(2.0, m.Succession(m.Wait(1.0), level_to(quote, 0.0, run_time=0.6)))
        self.remove_from_screen(quote)

    # ¶ 12 (s05.060 to s05.063): the third method waits in the fog
    def third_method(self) -> None:
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        mark1, mark2, mark3 = marks("feeling")
        self.bed("bed_plane", fade=3, **PLANE)           # to the end
        # the marks drift back in through the sentence, from its first word (on "divert me from my
        # subject" the frame stood empty for 3.9 s after the silence)
        self.line("s05.060",
                  m.LaggedStart(*[m.FadeIn(k, shift=0.6 * m.LEFT) for k in (mark1, mark2, mark3)],
                                lag_ratio=0.35, run_time=4.4),
                  cues=("But I must not allow",))
        self.line("s05.061",
                  mark2.animate.scale(1.15).set_color(st.EDGE),
                  mark1.animate.set_opacity(0.3),
                  cues=("Recognition by Feeling", "Recognition by hearing"))
        self.line("s05.062",
                  m.AnimationGroup(flash(p(0, 0.4), color=st.EDGE, radius=0.3), mark2.animate.set_opacity(0.6)),
                  cues=("not without danger",))
        # the wash covers the whole ROOM frame: it comes in while the zoom still runs, and an
        # area cut for the close-up showed its edges then (and, drifted by a tween listed
        # before its FadeIn, it stood in the frame from the line's first word)
        fog = world.FogWash((-7.4, -4.2, 7.4, 4.2), opacity=0.10)
        self.line("s05.063",
                  m.AnimationGroup(mark3.animate.set_opacity(1.0),
                                   self.zoom(st.CLOSE, mark3.get_center(), run_time=3.0)),
                  fog_in(fog, 5.6, fade=1.5),
                  mark3.animate.set_opacity(0.15),
                  cues=("Polygonal and Circular orders", "prefer a third method", "reserved for the next section"),
                  pause=0)
        self.beat(3.0, fog.drift(3.0))


def fog_in(fog: world.FogWash, duration: float, *, fade: float = 1.5) -> m.Animation:
    """The wash fading in over `fade` s while it drifts West at 0.15 u/s for `duration` s, as
    one procedure: a `FadeIn` and a `drift` begun together on one image fight over it (and a
    drift listed first brings the wash in at the line's first word). The image is widened as
    `FogWash.drift` widens it, so a later `drift` carries on from here; the wash is hidden
    until its cue."""
    fog.drift(duration)                              # widens the image for this drift (not played)
    target = 0.10 / fog.mean_alpha
    v = p(-0.15, 0.0)
    state: dict[str, np.ndarray] = {}

    def step(mob: m.Mobject, a: float) -> None:
        if "c0" not in state:
            state["c0"] = np.array(mob.get_center(), float)
        t = a * duration
        mob.move_to(state["c0"] + v * t)
        mob.set_opacity(target * min(1.0, t / fade))

    fog.set_opacity(0.0)
    return m.UpdateFromAlphaFunc(fog, step, run_time=duration, rate_func=m.linear)


# ── screen-layer text that fades by procedure (a live member: no tween of its points) ──────


def level(mob: m.Mobject, k: float) -> None:
    """Set a text's glyphs to `k` times their built opacity."""
    for leaf in mob.family_members_with_points():
        base = leaf.__dict__.setdefault("_level_base", float(leaf.get_fill_opacity()))
        leaf.set_fill(opacity=base * k)
    mob.__dict__["_level"] = float(k)


def level_to(mob: m.Mobject, k: float, *, run_time: float = 0.8) -> m.Animation:
    """Fade a text in the live screen layer to `k` of its built opacity, by procedure (its
    points are the scene's, which carries it with the frame)."""
    start: dict[str, float] = {}

    def step(_: m.Mobject, a: float) -> None:
        k0 = start.setdefault("k0", float(mob.__dict__.get("_level", 1.0)))
        level(mob, k0 + (k - k0) * a)

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time, remover=True)
