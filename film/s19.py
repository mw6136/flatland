"""§ 19, How, though the Sphere showed me other mysteries of Spaceland, I still desired more;
and what came of it (script/s19.md).

Three `SpaceScene` parts, as film/lines/s19.json names them:

- `S19A` (s19.000 to s19.030): the brother led away; "no motion of my own"; the ascent to the
  stage 40 u above the Council; the Cube built of cards beside a compass that is not used;
  figure (1), then figure (2) as the Square sees it; light, shade, and perspective; the Hexagon
  that looks like a Line to an untaught eye; feeling the Cube (six faces, eight corners); the
  Square sweeping out his own Cube; light moving round; a Circle beside a Sphere; "the Climax,
  the Paradise"; the frieze of worlds; the view from straight above.
- `S19B` (s19.031a to s19.074): the parade of solids, frozen by "Pardon me"; the closed pearl;
  many Circles in One and the imagined One above; the X-ray of the solids; the countrymen far
  below; the Square's abasement; a Spaceland seen from a Fourth Dimension; "There is no such
  land" over the Council; the nested worlds; the ladder of Analogy to a turning tesseract.
- `S19C` (s19.075a to s19.112b): the sealed room and its visitor; the reports; contracted
  sections; the perturbed angularity of the Seer; the ascent in words through the gates of the
  Fifth to the Eighth Dimension, cut off; the crash; "Down! down! down!"; the dull level
  wilderness; darkness; thunder; the study at home, flat again, as the Wife's Peace-cry nears.

Screen-layer drawings that must appear on a word in 3D (figures (1) and (2), the Hexagon inset)
are pinned to the camera unadded and introduced by their own animation, then handed to the
screen layer between lines (`_pin`, `_adopt`, `_unadopt`): a member of the screen layer is in
the scene from the moment it is added, so an introducer could not hide it until its cue.

Draft:  python tools/draft.py S19A   (through the queue)
Mix:    python tools/check_mix.py S19A
"""

from __future__ import annotations

import math

import numpy as np
import manimgx as m

from manimgx.animation.motion import trimmed
from manimgx.mobject import flow as m_flow

from flatland import cards, lineland, sfx
from flatland import diagram as dg
from flatland import figures as fg
from flatland import space as sp
from flatland import style as st
from flatland import world
from flatland.scene import SpaceScene
from flatland.sight import FOG_CLEAR, Eye
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
OUT, IN, UP = np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, -1.0]), np.array([0.0, 1.0, 0.0])

# ── places in Space (script/s19.md, "Places in Space") ──────────────────────────────────────
CH = p(0, 0, 0)                      # the Council Chamber
SQC, SPC = p(-0.8, 13.0, 8.0), p(0.6, 13.0, 8.3)   # where S18B leaves the pair
SQ = p(-0.8, 13.0, 40.0)             # the Square on the stage
SP = p(0.6, 13.0, 40.3)              # the pearl on the stage
SIDE = 0.707                          # the Square's side: the Cube's
C1 = p(2.4, 13.6, 40.0 + SIDE / 2)   # the card cube's center (its bottom at z 40)
KEY_AT = np.array([-4.0, -3.0, 5.0])  # the key light's direction (space.KEY_AT)
FAR_OPACITY = 0.3                     # the town 40 u below the stage (strokes keep their width
                                      # in 3D, so the far plane is dimmed to read as far)
RISE2_GAIN = -1.0                     # dB on bed_rise2 from s19.094 (the cue sheet's +4 failed
                                      # the mix check by 3 LU)
FALL_GAIN = -4.0                      # dB on the fall's bed from s19.107 (mix check)
TAP_GAIN = -12.0                      # dB on the taps laid in s19.009 to s19.011 (mix check)
BED_TRIM = -3.0                       # dB on bed_space in S19A: its swells came within 15 LU of
                                      # the voice (s19.007, s19.012, s19.016); cue gains shift by it
FLAT_AMBIENT = 5.0                    # the ambient light alone, for figure (2)'s flat view
SCREEN_W, SCREEN_H = 8.0 * 16 / 9, 8.0
VOICE_CEILING = 10 ** (-1.0 / 20)     # a voice clip's sample peak after ManimGX resamples it
                                      # to 48 kHz (s19.003b's overshoots to +1.25 dBFS)


def _limited(samples: np.ndarray, ceiling: float, rate: int) -> np.ndarray:
    """The samples with every peak over `ceiling` pulled down to it by a smooth dip of gain
    5 ms each side (a peak limiter for the few transients the 24 to 48 kHz resampling of the
    voice cache lifts over full scale; the clip's loudness is unchanged)."""
    x = np.asarray(samples, np.float32)
    level = np.abs(x).max(axis=1) if x.ndim > 1 else np.abs(x)
    over = np.nonzero(level > ceiling)[0]
    if not len(over):
        return x
    gain = np.ones(len(level), np.float32)
    w = max(1, int(0.005 * rate))
    win = 0.5 - 0.5 * np.cos(np.linspace(0.0, 2 * np.pi, 2 * w + 1))   # 1 in the middle
    for i in over:
        a, b = max(0, i - w), min(len(level), i + w + 1)
        dip = 1.0 - (1.0 - ceiling / float(level[i])) * win[a - (i - w):b - (i - w)]
        gain[a:b] = np.minimum(gain[a:b], dip)
    return (x * (gain[:, None] if x.ndim > 1 else gain)).astype(np.float32)


def _unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v


def swell(pearl: m.Mobject, k: float = 1.02, run_time: float = 0.6) -> m.Animation:
    """The pearl swell: the Sphere begins to speak (a mesh has no eye, so no rings)."""
    return pearl.animate(rate_func=m.there_and_back, run_time=run_time).scale(k)


def swells(pearl: m.Mobject, n: int, k: float, gap: float, run_time: float = 0.35) -> m.Animation:
    """`n` pearl swells `gap` seconds apart (start to start)."""
    return m.AnimationGroup(*(m.Succession(m.Wait(gap * i), swell(pearl, k, run_time))
                              if i else swell(pearl, k, run_time) for i in range(n)))


def jolt(fig: m.Mobject, depth: float, run_time: float) -> m.Animation:
    """A strain toward the plane and back: he has no motion of his own."""
    return fig.animate(rate_func=m.there_and_back, run_time=run_time).shift(depth * IN)


def contact_ring(at: np.ndarray, normal: np.ndarray, *, r0: float = 0.02, r1: float = 0.15,
                 run_time: float = 0.4, px: float = 2.0) -> m.Animation:
    """Bible § 2.7's contact ring, lying in the plane with `normal` through `at` (a face of the
    Cube, the pearl's tangent plane): `EDGE`, radius r0 to r1 while it fades; introduced and
    removed. A procedure."""
    at = np.asarray(at, float)
    n = _unit(normal)
    a = np.array([1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    u = _unit(np.cross(n, a))
    v = np.cross(n, u)
    t = np.linspace(0.0, 2 * np.pi, 49)
    base = np.array([np.cos(x) * u + np.sin(x) * v for x in t])
    ring = m.VMobject()
    ring.set_points_as_corners(at + r1 * base)
    ring.set_stroke(st.EDGE, width=st.shot().sw(px), opacity=1.0).set_fill(opacity=0.0)
    ring.set_z_index(st.Z.OVER)

    def step(mob: m.Mobject, alpha: float) -> None:
        r = r0 + (r1 - r0) * m.rush_from(alpha)
        mob.set_points_as_corners(at + r * base)
        mob.set_stroke(opacity=1.0 - alpha)

    return m.UpdateFromAlphaFunc(ring, step, run_time=run_time, introducer=True, remover=True)


def steps_rate(n: int):
    """A rate in n even steps (a counter that counts in step with flashes)."""
    def rate(t: float) -> float:
        return min(math.floor(t * n + 1e-6), n) / n
    return rate


def flash_rate(t: float) -> float:
    """Up in 0.15 of 0.65 s, held 0.2, down 0.3 (a face's flash, s19.017b)."""
    up, hold = 0.15 / 0.65, 0.35 / 0.65
    if t < up:
        return m.smooth(t / up)
    if t < hold:
        return 1.0
    return m.smooth((1.0 - t) / (1.0 - hold))


def path3(points, *, px: float = 1.5, color=None, opacity: float = 1.0) -> st.StyledPath:
    """A styled open path through 3D points."""
    path = st.polyline([np.asarray(q, float) for q in points], px=px,
                       color=st.STONE if color is None else color)
    path.set_stroke(opacity=opacity)
    return path


def dashed3(a, b, *, px: float = 1.5, color=None) -> st.StyledDashed:
    """A styled dashed line between 3D points (bible § 1.4's hypothetical style)."""
    return st.dashed(np.asarray(a, float), np.asarray(b, float), px=px,
                     color=st.STONE if color is None else color)


def instant(fn) -> m.Animation:
    """An animation that calls `fn` once, on its first frame (a removal or an addition in one
    frame: "replaced, in one frame, by its stack of sections"). A procedure."""
    done = {"yes": False}

    def step(_: m.Mobject, alpha: float) -> None:
        if not done["yes"] and alpha > 0:
            done["yes"] = True
            fn()

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=1 / 30, rate_func=m.linear,
                                 remover=True)


def each_frame(fn, *, run_time: float = 1 / 30, from_start: bool = False) -> m.Animation:
    """An animation that calls `fn` on every frame of its run, from its first frame (or, with
    `from_start`, already as it begins). Placed after a tween in the same play, it has the last
    word over the paint that tween writes, even on the frame the tween ends (`instant` acts
    once, and a tween ending after it wrote over it). A procedure."""
    def step(_: m.Mobject, alpha: float) -> None:
        if from_start or alpha > 0:
            fn()

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time, rate_func=m.linear,
                                 remover=True)


def zoom_strokes(mob: m.Mobject, w0: float, w1: float, run_time: float,
                 rate_func=m.smooth) -> m.Animation:
    """A procedure that restrokes `mob` on every frame for the width that a zoom from `w0` to
    `w1` over `run_time`, begun with it, has reached. A zoom restrokes what was in the scene
    when it was made, and no zoom follower takes a figure that its updater draws: a hypercube
    added by an instant as the zoom began kept the old shot's strokes, and they snapped at the
    play's end (s19.061c)."""
    def step(_: m.Mobject, alpha: float) -> None:
        mob.restroke(st.Shot(w0 + (w1 - w0) * rate_func(alpha)))

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time, rate_func=m.linear,
                                 remover=True)


def unglow(paths: list[m.VMobject], run_time: float) -> m.Animation:
    """A procedure that fades the glow bands (background strokes) of dissolving paths with their
    dashes, to (1 − t)² of the opacity they have when it begins, as `dg.dissolve` fades the
    dashes: the dissolve fades the stroke alone, and the hypercubes' glow bands hung in the sky
    after their edges broke (s19.107). Placed after the dissolves in their play, it paints over
    what they write on each frame."""
    start: dict[int, float] = {}

    def step(_: m.Mobject, alpha: float) -> None:
        for path in paths:
            if id(path) not in start:
                rows = np.asarray(path.background_stroke_rgbas, float)
                start[id(path)] = float(rows[:, 3].max()) if len(rows) else 0.0
            path.set_stroke(opacity=start[id(path)] * (1.0 - alpha) ** 2, background=True)

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time, rate_func=m.linear,
                                 remover=True)


def draw_on(path: m.VMobject, start: float, run_time: float) -> m.Animation:
    """A procedure that draws `path` on from `start` of its length to its end at an even pace,
    the rest of a `Create` that stopped part way (s19.101's eight-cube, finished in s19.104). A
    second `Create` cannot do it, because its end state is the path as it begins, still trimmed.
    Paint only."""
    def step(_: m.Mobject, alpha: float) -> None:
        trimmed(path, 0.0, start + (1.0 - start) * alpha)

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time, rate_func=m.linear,
                                 remover=True)


def place_lifted(cube: m.Group, index: int, *, run_time: float = 0.9, lift: float = 0.15,
                 up: float = 0.15) -> m.Animation:
    """`space.place`, with the card first lifted `lift` u straight up in `up` seconds within the
    same run time, so it still lands on its beat. The script has each card rise from the grid,
    and `place` alone glides it off at grid height (s19.010)."""
    rise = cube.cards[index].animate(run_time=up, rate_func=m.smooth).shift(lift * OUT)
    return m.Succession(rise, sp.place(cube, index, run_time=run_time - up))


def ring3(center: np.ndarray, radius: float, u: np.ndarray, v: np.ndarray,
          pieces: int = 96) -> np.ndarray:
    """Points of a circle in the plane spanned by the unit vectors u and v."""
    t = np.linspace(0.0, 2 * np.pi, pieces, endpoint=False)
    c = np.asarray(center, float)
    return np.array([c + radius * (np.cos(x) * u + np.sin(x) * v) for x in t])


def solid_ring(center: np.ndarray, radius: float, u: np.ndarray, v: np.ndarray, *,
               px: float = 1.5, color=None, opacity: float = 1.0) -> st.StyledPath:
    """A closed styled circle in 3D."""
    pts = ring3(center, radius, u, v)
    path = st.polyline([*pts, pts[0]], px=px, color=st.EDGE if color is None else color)
    path.set_stroke(opacity=opacity)
    return path


def dashed_ring(center: np.ndarray, radius: float, u: np.ndarray, v: np.ndarray, *,
                color=None, opacity: float = 1.0) -> m.VMobject:
    """A closed dashed circle in 3D (6 px on, 6 off, kept through zooms by its restroke)."""
    loop = sp._loop(ring3(center, radius, u, v), color=st.STONE if color is None else color)
    loop.set_stroke(opacity=opacity)
    return loop


def dashed_sphere(center: np.ndarray, radius: float, toward: np.ndarray, *,
                  opacity: float = 0.45) -> m.VGroup:
    """An imagined sphere (bible § 1.4): a dashed outline facing the viewer and a dashed
    equator (its horizontal circle, an ellipse in perspective)."""
    w = _unit(toward)
    a = np.array([0.0, 0.0, 1.0]) if abs(w[2]) < 0.95 else np.array([1.0, 0.0, 0.0])
    u = _unit(np.cross(a, w))
    v = np.cross(w, u)
    return m.VGroup(dashed_ring(center, radius, u, v, opacity=opacity),
                    dashed_ring(center, radius, np.array([1.0, 0, 0]), np.array([0, 1.0, 0]),
                                opacity=opacity))


def glide(mob: m.Mobject, start: np.ndarray, end: np.ndarray, run_time: float,
          rate_func=m.smooth) -> m.Animation:
    """Move a mobject from `start` to `end`, placed absolutely on every frame (a procedure).
    For the fall, where the Square is moved on a cut in the same play: `.animate.shift` after
    an instant `move_to` worked from his place before it (in s19.108's third cut he vanished
    from the frame and ended the line at x -0.8)."""
    a, b = np.asarray(start, float), np.asarray(end, float)

    def step(m_: m.Mobject, alpha: float) -> None:
        m_.move_to(a + (b - a) * rate_func(alpha))

    return m.UpdateFromAlphaFunc(mob, step, run_time=run_time, rate_func=m.linear)


def pulse(mob: m.Mobject, k: float = 1.15, run_time: float = 0.6) -> m.Animation:
    """A swell and back (scale there and back)."""
    return mob.animate(rate_func=m.there_and_back, run_time=run_time).scale(k)


class CubeMarks(m.Group):
    """Overlays for feeling a Cube (scene code, script/s19.md LR2): six square outlines just
    outside its faces (`EDGE` 2 px, a fill that can flash to 0.12) and eight corner points, all
    invisible until flashed."""

    def __init__(self, center: np.ndarray, side: float) -> None:
        super().__init__()
        c = np.asarray(center, float)
        h = side / 2 + 0.006
        self.faces: list[m.VMobject] = []
        for axis in range(3):
            for sign in (-1.0, 1.0):
                j, k = (a for a in range(3) if a != axis)
                ring = []
                for sj, sk in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)):
                    q = c.copy()
                    q[axis] += sign * h
                    q[j] += sj * h
                    q[k] += sk * h
                    ring.append(q)
                face = m.VMobject()
                face.set_points_as_corners(ring)
                face.set_stroke(st.EDGE, width=st.shot().sw(2.0), opacity=0.0)
                face.set_fill(st.EDGE, opacity=0.0)
                face.set_z_index(st.Z.OVER)
                self.faces.append(face)
        self.corners: list[m.PMobject] = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    q = c + side / 2 * np.array([sx, sy, sz], float)
                    dot = m.PMobject(stroke_width=100 * st.shot().u(11.0))
                    dot.add_points(q[None, :], color=m.ManimColor(st.EDGE), alpha=0.0)
                    dot.set_z_index(st.Z.OVER)
                    self.corners.append(dot)
        self.add(*self.faces, *self.corners)

    def flash_faces(self, lag: float = 0.3) -> m.Animation:
        def lit(face: m.VMobject) -> m.VMobject:
            return face.set_stroke(opacity=1.0).set_fill(opacity=0.12)

        flashes = [m.Transform(f, keys=(None, lit), run_time=0.65, rate_func=flash_rate)
                   for f in self.faces]
        return m.LaggedStart(*flashes, lag_ratio=lag / 0.65)

    def flash_corners(self, lag: float = 0.22) -> m.Animation:
        def lit(dot: m.PMobject) -> m.PMobject:
            return dot.set_fill(st.EDGE, opacity=1.0)

        flashes = [m.Transform(d, keys=(None, lit), run_time=0.5, rate_func=flash_rate)
                   for d in self.corners]
        return m.LaggedStart(*flashes, lag_ratio=lag / 0.5)


class S19Base(SpaceScene):
    """What the three parts share: pinned drawings that appear on a word, the taps, the voice
    clips' peak limit, and the padding of short gestures on long cue phrases."""

    section = "s19"
    start_width = 40.0

    # ── pinned drawings ─────────────────────────────────────────────────────────────────
    def _pin(self, mob: m.Mobject, *, z: float = 24, width: float | None = None) -> m.Mobject:
        """A drawing laid out in screen units (the 14.222 × 8 frame), scaled for the frame as
        it is now (or as it will be at `width`, after a zoom of its line) and pinned to the
        camera, but not added: its own introducer (`Create`, `FadeIn`, `appear`) brings it
        into the scene on its cue."""
        k = self._screen_k() if width is None else float(width) * 9 / 16 / SCREEN_H
        mob.scale(k, about_point=m.ORIGIN, scale_stroke=True)
        mob.set_z_index(z)
        self.camera.add_fixed_in_frame_mobjects(mob)
        return mob

    def _adopt(self, *mobs: m.Mobject) -> None:
        """Hand pinned drawings to the static screen layer (points kept), so the frame's zooms
        and breaths carry them from now on; whatever of their families an introducer brought
        to the scene's top level leaves it (it is drawn through the layer instead)."""
        for mob in mobs:
            family = {id(x) for x in mob.get_family()}
            tops = [x for x in self.mobjects if id(x) in family]
            if tops:
                m.ThreeDScene.remove(self, *tops)
            if mob not in self.screen.submobjects:
                self.screen.add(mob)

    def _unadopt(self, *mobs: m.Mobject) -> None:
        """The reverse of `_adopt`: a screen-layer member back at the scene's top level,
        pinned (points kept), so a replacement transform can act on it."""
        for mob in mobs:
            if mob in self.screen.submobjects:
                self.screen.remove(mob)
            self.camera.add_fixed_in_frame_mobjects(mob)
            m.ThreeDScene.add(self, mob)

    def _screen_hidden(self, mob: m.Mobject, *, live: bool | None = None) -> float:
        """Put a drawing (screen units) into the screen layer with its fill at 0; returns the
        opacity to bring it back to."""
        alpha = float(max([float(x.fill_opacity) for x in mob.family_members_with_points()]
                          or [1.0]))
        mob.set_fill(opacity=0.0)
        self.add_to_screen(mob, live=live)
        return alpha

    def _pinned_quote(self, text: str, lines: list[str], at: tuple[float, float],
                      *, run_time: float = 0.8, left: bool = False
                      ) -> tuple[m.Mobject, m.Animation]:
        """A key quotation pinned in the screen layer (bible § 7.7) and its fade-in for a cue.
        The caller fades it out 1 s after its line, in a play that keeps the frame's width (a
        removal in a play whose breath or zoom tweens the screen layer is undone when that
        tween ends: it puts back the members it began with)."""
        q = cards.quotation(text, lines=lines, shot=cards.SCREEN)
        q.move_to(p(*at))
        if left:                       # `at` is then its left edge's middle
            q.shift(p(at[0] - float(q.get_left()[0]), 0))
        q.set_z_index(st.Z.HUD)
        alpha = self._screen_hidden(q, live=False)
        return q, q.animate(run_time=run_time).set_fill(opacity=alpha)

    def _tap(self, at: float, pitch: float, gain: float = TAP_GAIN) -> None:
        """A tap of feeling at an absolute scene time (docs/sound.md § 6.2), `gain` dB under its
        table level (the mix check wants the music 15 LU under the voice inside a line)."""
        self.add_sound(sfx.tap(pitch=pitch), time_offset=float(at) - float(self.time), gain=gain)

    # ── speech and cues ─────────────────────────────────────────────────────────────────
    def speech(self, text: str, voice=None) -> m.Speech:  # noqa: ANN001 - a manimgx Voice
        """The cached speech, its peaks limited to `VOICE_CEILING` where ManimGX's resampling
        of the 24 kHz cache to 48 kHz lifts them over it (s19.003b reached +1.25 dBFS and
        failed the mix check's true peak). An unedited `Speech` of the same words, so the
        library still splits its reverb tail (ruling 23b); clips under the ceiling pass."""
        made = self.__dict__.setdefault("_limited_speech", {})
        key = (text, repr(voice))
        if key in made:
            return made[key]
        sp = super().speech(text, voice)
        x = np.asarray(sp.samples)
        if x.size and float(np.max(np.abs(x))) > VOICE_CEILING:
            from manimgx.audio.sound import RATE as AUDIO_RATE
            sp = m.Speech(_limited(x, VOICE_CEILING, AUDIO_RATE), rate=AUDIO_RATE,
                          text=sp.text, words=sp.words)
        made[key] = sp
        return sp

    def _brief(self, line_id: str, phrase: str, anim: m.Animation) -> m.Animation:
        """`anim` at its own pace on a cue phrase longer than it: `line()` stretches a cue's
        animation to last as long as its words, so a short gesture (a jolt, a contact ring, a
        flicker, a flash on a ping, a cut to black) is padded with a wait to the phrase's
        length instead of being slowed down."""
        dur = self.predict(line_id, phrase, edge="end") - self.predict(line_id, phrase)
        pad = dur - float(anim.run_time)
        return m.Succession(anim, m.Wait(pad + 0.02)) if pad > 0 else anim


# ══════════════════════════════════════════════════════════════════════════════════════════
class S19A(S19Base):
    """¶ 1 to ¶ 8 (s19.000 to s19.030): the brother led away; the ascent; the Cube of cards;
    figures (1) and (2); the Hexagon; feeling the Cube; the Square's own Cube; light moving
    round; a Circle and a Sphere; the Paradise; the frieze of worlds; straight above."""

    start_center = (0.0, 0.0)
    sheet_size = (600.0, 400.0)
    sheet_center = (0.0, 0.0)
    sheet_town = (-300.0, -200.0, 300.0, 200.0)
    sheet_detail = "plan"

    def construct(self) -> None:
        rig = self.rig
        cam = self.camera

        # ── the Council on the sheet; the pair in Space, out of the first frame ─────────────
        president = fg.character("president", heading=SOUTH).move_to(p(0, 10))
        counselors = []
        for k in range(1, 12):
            b = (90.0 - 30.0 * k) * DEG
            where = p(10 * np.cos(b), 10 * np.sin(b))
            counselors.append(fg.character("counselors", heading=b + np.pi).move_to(where))
        brother = fg.character("brother", heading=SOUTH).move_to(p(0, 4.0))
        guards = [fg.make("police_good", heading=SOUTH).move_to(p(0, y)) for y in (2.7, 5.3)]
        square = fg.character("square", heading=SOUTH).move_to(SQC)
        pearl = sp.pearl(SPC)
        self.add(president, *counselors, brother, *guards, square, pearl)

        # the key's shadow map fitted round the pair's shadows (Shot 1 only; § 18 focuses too)
        shadow = SPC - SPC[2] / KEY_AT[2] * KEY_AT
        shadow[2] = 0.0
        rig.focus(shadow, 40.0, share=0.75)

        # the card over a cover of the ground's color; then the 2D-identical plan
        self.cover(st.GROUND, 1.0, run_time=0)
        self.part_open()
        self.beat(0.6, self.cover(opacity=0.0, run_time=0.6))

        # ── ¶ 1. The brother led away; no motion of his own ───────────────────────────────
        walkers = [brother, *guards]
        led = m.AnimationGroup(*(f.walk_to(f.centroid() + p(0, -10.0), speed=fg.MARCH)
                                 for f in walkers))
        rise_in = m.AnimationGroup(self.tilt(58 * DEG, focal=18.0, run_time=3.5),
                                   self.sheet.reveal(run_time=3.0))
        # the luster first: a look change begun during a motion of the figure waits and lands
        # as a jump when the motion ends
        strain = m.Succession(square.luster_to(1.3, run_time=0.3), jolt(square, 0.15, 0.5),
                              jolt(square, 0.15, 0.5))
        self.line("s19.001", led, rise_in, strain, self.pan(p(0, 11.5, 6.5), run_time=1.7),
                  cues=("led away to imprisonment", "I attempted to leap down",
                        "desiring to intercede", "bid him farewell"))
        self.sting("door_soft", gain=-4, at=self.word_time("led away to imprisonment"))

        self.bed("bed_space", carry=True)
        self.bed_gain("music", BED_TRIM, ramp=0.5)
        # width 10, not 8: a zoom of more than ×4 is a cut (bible § 8.2)
        on = m.AnimationGroup(self.zoom(10.0, SQC, run_time=2.5),
                              *(f.walk_to(f.centroid() + p(0, -4.5), speed=fg.MARCH)
                                for f in walkers))
        # the last strain after the zoom has ended: begun during it, the jolt took the Square's
        # strokes over from the zoom's restroke (frozen wide) and the luster landed as a jump
        self.line("s19.002", on, m.Succession(m.Wait(0.95), jolt(square, 0.1, 0.4),
                                              square.luster_to(1.0, run_time=0.4)),
                  cues=("But I found", "no motion of my own"))
        two = (SQC + SPC) / 2
        self.line("s19.003a",
                  m.AnimationGroup(self.zoom(6.0, two, run_time=2.5),
                                   *(f.walk_to(f.centroid() + p(0, -4.0), speed=fg.MARCH)
                                     for f in walkers)),
                  rig.set(key=1.3, run_time=1.2),
                  cues=("the volition of my Guide", "gloomy tones"))
        self.line("s19.003b", swell(pearl), m.AnimationGroup(*(f.vanish() for f in walkers)),
                  cues=("Heed not thy brother", "ample time hereafter"))
        def rise(h: float, run_time: float) -> m.Animation:
            return m.AnimationGroup(self.lift(pearl, h, run_time=run_time),
                                    square.animate(run_time=run_time).shift(h * OUT))

        self.line("s19.004", rise(1.0, 1.0), cues=("Follow me",))

        # ── ¶ 2. The ascent; the Cube built of cards ──────────────────────────────────────
        rig.unfocus()
        rig.shadows(False)
        far = self.sheet.drawing.animate(run_time=2.5).set_stroke(opacity=FAR_OPACITY)
        self.line("s19.005", m.AnimationGroup(rise(31.0, 2.5), rig.set(key=2.2, run_time=2.5),
                                              far),
                  cues=("ascended into space",), pause=0.0)
        self.sting("lift", gain=-6, at=self.word_time("ascended"))
        stage = p(2.6, 13.4, 40.2)
        self.beat(1.2, self.zoom(9.0, stage, run_time=1.2))      # in the line's pause

        self.line("s19.006a", swell(pearl))
        self.line("s19.006b")
        self.line("s19.006c", self.tilt(0.0, run_time=3.0),
                  cues=("Plane Figures and their interiors",))

        cube = sp.card_cube(side=SIDE, cards=12, center=C1)
        # cards 0 to 3 lie in the grid's back (north) row, 4 to 7 in the middle one, and 8 to 11
        # in the front one, so the cards are laid from the back, and a card lifted from the grid
        # passes over no card still lying there as the camera sees it from the south. Laid from
        # the front row, each glided across the rows behind it and seemed to merge with a card
        # there for a frame (s19.009 to s19.011). Every place keeps its tone (every other
        # column darker).
        grid = [p(3.6 + 0.85 * (k % 4), 12.6 + 0.85 * (2 - k // 4), 40.0 + SIDE / 24)
                for k in range(12)]
        for card, at in zip(cube.cards, grid, strict=True):
            card.move_to(at)
        # the grid grows, and ripples, from its front row back, as before
        front_first = [cube.cards[4 * (2 - j // 4) + j % 4] for j in range(12)]
        self.line("s19.007", self.tilt(62 * DEG, run_time=3.0),
                  m.LaggedStart(*(m.GrowFromCenter(c) for c in front_first), lag_ratio=0.08),
                  cues=("introduce you to Solids", "the plan upon which they are constructed"))

        compass = world.compass(size=1.2)
        compass.scale(0.62, about_point=compass.get_center())
        compass.move_to(p(2.4, 12.35, 40.004))
        compass.restroke(st.shot())
        ripple = m.LaggedStart(*(c.animate(rate_func=m.there_and_back, run_time=0.5).shift(
            0.08 * OUT) for c in front_first), lag_ratio=0.12)
        self.line("s19.008", m.Create(compass, run_time=1.0), ripple,
                  cues=("this multitude", "movable square cards"))

        top0 = C1[2] - SIDE / 2 + SIDE / 12 + 0.004
        hx = SIDE / 2
        corners = [p(C1[0] + sx * hx, C1[1] + sy * hx, top0)
                   for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
        ghost = m.VGroup(*(dashed3(a, b) for a, b in zip(corners[:-1], corners[1:])))
        north = m.AnimationGroup(
            m.Succession(m.FadeIn(ghost, run_time=0.1),
                         ghost.animate(run_time=0.8).shift(0.75 * UP)),
            m.Indicate(compass[1], color=st.EDGE, scale_factor=1.3))
        sw = p(C1[0] - hx, C1[1] - hx, C1[2] - SIDE / 2)
        tip = sw + 1.1 * OUT
        arrow = m.VGroup(path3([sw, tip], px=2.0, color=st.EDGE),
                         path3([tip + p(-0.07, 0, -0.12), tip, tip + p(0.07, 0, -0.12)], px=2.0,
                               color=st.EDGE))
        # padded to their phrases: stretched to the words, card 1 and card 3 landed 0.5 s and
        # 0.3 s after their taps; each card is lifted off the grid before it glides
        # (`place_lifted`), and the back row goes first (the grid above), so no card passes
        # over another on its way
        self.line("s19.009", place_lifted(cube, 0), north,
                  self._brief("s19.009", "but on the other", m.AnimationGroup(
                      m.FadeOut(ghost, run_time=0.3), place_lifted(cube, 1),
                      m.Create(arrow, run_time=0.9))),
                  cues=("I put one", "Northward of the other", "but on the other"))
        self._tap(self.word_time("but on the other") + 0.9, 1.00)

        self.line("s19.010", self._brief("s19.010", "a second", place_lifted(cube, 2)),
                  self._brief("s19.010", "a third", place_lifted(cube, 3)),
                  cues=("a second", "a third"))
        self._tap(self.word_time("a second") + 0.9, 1.05)
        self._tap(self.word_time("a third") + 0.9, 1.10)

        laid = m.LaggedStart(*(place_lifted(cube, k) for k in (4, 5, 6)), lag_ratio=0.5 / 0.9)
        orbit = self.tilt(62 * DEG, theta=-130 * DEG, focal=18.0, run_time=4.8)
        self.line("s19.011", m.AnimationGroup(laid, orbit), sp.stack(cube, start=7, run_time=2.4),
                  cues=("building up a Solid", "parallel to one another"))
        t_built = self.word_time("building up a Solid")
        for k, pitch in enumerate((1.15, 1.20, 1.25)):
            self._tap(t_built + 0.9 + 0.5 * k, pitch)

        # equal marks: two short ticks across the middle of each edge at the stack's top
        # south-west corner (nearest us), lying just off the visible faces
        c0 = p(C1[0] - hx, C1[1] - hx, C1[2] + hx)
        lift_ = 0.004
        ticks = []
        for d, into, off in ((p(1, 0, 0), p(0, 1, 0), p(0, 0, lift_)),      # top face
                             (p(0, 1, 0), p(1, 0, 0), p(0, 0, lift_)),      # top face
                             (p(0, 0, -1), p(1, 0, 0), p(0, -lift_, 0))):   # south face
            mid = c0 + d * hx + off
            # dark pen marks: the cards' cream would swallow EDGE strokes
            ticks.append(m.VGroup(*(path3([mid + d * o, mid + d * o + into * 0.085], px=2.0,
                                          color=st.GROUND)
                                    for o in (-0.024, 0.024))))
        figure1 = dg.oblique_cube(side=2.44, cards=14, shot=cards.SCREEN)
        figure1.move_to(p(4.6, -0.25))
        label1 = st.text("(1)", 40, color=st.STONE, shot=cards.SCREEN)
        label1.next_to(figure1, m.UP, buff=0.35)
        closing = self.zoom(5.0, p(3.4, 13.6, 40.35), run_time=2.5)
        self._pin(figure1, width=5.0)          # laid out for the frame the zoom ends at
        self._pin(label1, width=5.0)
        fig1 = m.VGroup(figure1, label1)
        self.line("s19.012",
                  m.AnimationGroup(m.FadeOut(arrow, run_time=0.8), m.FadeOut(compass, run_time=0.8),
                                   closing),
                  m.LaggedStart(*(m.Create(t) for t in ticks), lag_ratio=0.3),
                  m.AnimationGroup(m.Create(figure1, lag_ratio=0.02, run_time=2.0),
                                   m.FadeIn(label1, run_time=1.0)),
                  cues=("the Solid is complete", "as high as it is long and broad",
                        "we call it a Cube"), pause=0.0)
        self.beat(1.2, self.tilt(65 * DEG, theta=-115 * DEG, focal=18.0, run_time=1.2))
        self._adopt(fig1)

        # ── ¶ 3. What the Square sees: figure (2) ─────────────────────────────────────────
        figure2 = dg.flat_cube(side=1.8, seed=0, shot=cards.SCREEN)
        outline2 = figure2[0]
        scribble2 = figure2[1]
        outline2.set_stroke(width=cards.SCREEN.sw(1.5))
        label2 = st.text("(2)", 40, color=st.STONE, shot=cards.SCREEN)
        label2.next_to(figure2, m.UP, buff=0.35)
        fig2 = m.VGroup(figure2, label2)
        self._pin(fig2)
        r = sp_axes(65 * DEG, -115 * DEG)
        centered = C1 - 0.28 * r[1]          # the stack a little above the frame's middle
        flat = m.Succession(m.Wait(0.85), m.AnimationGroup(
            rig.set(key=0.0, fill=0.0, ambient=FLAT_AMBIENT, run_time=0.1),
            self.cut_to(focal=120.0, frame_center=centered)))
        self.line("s19.013", square.speak(),
                  m.AnimationGroup(self.cover(st.SPACE_VOID, 1.0, run_time=0.8),
                                   m.FadeOut(fig1, run_time=0.8),
                                   m.Create(outline2, run_time=1.0),
                                   m.FadeIn(label2, run_time=0.6), flat),
                  outline2.animate(run_time=0.6).set_stroke(width=st.shot().sw(3.0)),
                  m.Create(scribble2, lag_ratio=0.01, run_time=1.4),
                  cues=("Pardon me, my Lord", "to my eye", "an Irregular Figure",
                        "laid open to the view"))
        self._adopt(fig2)
        self.remove(*ticks)                  # under the cover: the marks have said their piece

        fc = fig2.get_center()
        turn = m.Rotate(fig2, 5 * DEG, about_point=fc, rate_func=m.there_and_back, run_time=2.0)
        wiggle = m.Wiggle(fig2, scale_value=1.04, rotation_angle=0.02, n_wiggles=6, run_time=2.0)

        def dim(o: m.Mobject) -> m.Mobject:
            return o.set_stroke(opacity=0.3)

        flick = m.Succession(*(m.Transform(outline2, keys=(None, dim, None), run_time=0.24,
                                           rate_func=m.linear) for _ in range(3)))
        self.line("s19.014", turn, wiggle, self._brief("s19.014", "painful to my eyes", flick),
                  breathe=False,
                  cues=("I see no Solid, but a Plane", "some monstrous criminal",
                        "painful to my eyes"))

        # ── ¶ 4. Light, shade, and perspective; the Hexagon that looks like a Line ────────
        k_now = self._screen_k()
        shrink = fig2.animate(run_time=0.9).scale(0.55, about_point=fig2.get_center()).move_to(
            p(4.6, 0.3) * k_now)
        self.line("s19.015a", self.cover(opacity=0.0, run_time=0.5), shrink, swell(pearl),
                  breathe=False)
        self.line("s19.015b")
        self.line("s19.015c", rig.set(key=2.2, run_time=1.0),
                  rig.set(ambient=0.15, fill=0.5, run_time=1.0),
                  cam.focal_distance_tracker.animate(run_time=2.0).set_value(18.0),
                  cues=("light", "shade", "perspective"))

        hexagon = fg.Regular(6, R=0.59, heading=NORTH)
        hexagon.restroke(st.Shot(st.ROOM))
        hexagon.move_to(p(-4.7, 2.55))
        inset_eye = dg.eye_glyph(p(-4.7, 2.55 - 150 * SCREEN_H / 1080), facing=NORTH, size=0.7,
                                 shot=cards.SCREEN)
        patch = m.Rectangle(width=2.5, height=2.35, stroke_width=0)
        patch.set_fill(st.GROUND, opacity=0.9).move_to(p(-4.7, 2.12))
        self._pin(patch, z=23)
        self._pin(hexagon)
        self._pin(inset_eye)
        eye_at = hexagon.centroid() + p(0, -150 * self._frame_height() / 1080)
        strip = self.sight(Eye(eye_at, NORTH), world=[hexagon], fog=FOG_CLEAR,
                           label="an untaught Flatlander\u2019s view", cone=False)
        self.line("s19.015d",
                  m.AnimationGroup(m.FadeIn(patch, run_time=0.6), m.FadeIn(inset_eye, run_time=0.6),
                                   hexagon.appear()),
                  strip.show(),
                  hexagon.turn_by(np.pi / 3, speed=np.pi / 7.5), breathe=False,
                  cues=("a Hexagon", "a Straight Line", "Art of Sight Recognition"))

        wp = p(0.4, 14.1, 40.0)
        touch1 = p(C1[0] - hx - 0.5, C1[1], 40.0)      # his front vertex on the west face
        carried = m.Succession(m.Wait(0.2),
                               square.walk_to(wp, turn=False, speed=2.5),
                               square.walk_to(touch1, turn=False, speed=2.5),
                               square.turn_to(EAST, speed=np.pi))
        self.line("s19.016", m.AnimationGroup(self.unsight(), hexagon.vanish(),
                                              m.FadeOut(patch, run_time=0.8),
                                              m.FadeOut(inset_eye, run_time=0.8)),
                  m.AnimationGroup(swell(pearl), carried,
                                   self.zoom(6.0, p(2.2, 13.6, 40.2), run_time=2.0)),
                  cues=("But in reality it is a Solid", "the sense of Feeling"))

        # ── ¶ 5. Feeling the Cube; the Progenitor ─────────────────────────────────────────
        self._unadopt(fig2)
        small = dg.oblique_cube(side=0.99, cards=14, shot=cards.SCREEN)
        small_label = st.text("(1)", 40, color=st.STONE, shot=cards.SCREEN)
        small.move_to(p(4.6, 0.3) - p(0, 0.25))
        small_label.next_to(small, m.UP, buff=0.35)
        fig1s = m.VGroup(small, small_label)
        self._pin(fig1s)
        self.line("s19.017a",
                  self._brief("s19.017a", "introduced me to the Cube",
                              contact_ring(touch1 + p(0.5, 0, 0), p(1, 0, 0))),
                  m.AnimationGroup(m.ReplacementTransform(fig2, fig1s, run_time=1.5),
                                   self.tilt(65 * DEG, theta=-75 * DEG, focal=18.0, run_time=2.7)),
                  cues=("introduced me to the Cube", "no Plane, but a Solid"))
        self._adopt(fig1s)

        marks = CubeMarks(C1, SIDE)
        self.add(marks)
        c6 = dg.counter(1, p(-6.1, 3.25), shot=cards.SCREEN)
        c8 = dg.counter(1, p(-5.1, 3.25), shot=cards.SCREEN)
        self._pin(c6)
        self._pin(c8)
        count6 = m.Succession(m.FadeIn(c6, run_time=0.12),
                              c6.count_to(6, run_time=1.5, rate_func=steps_rate(5)))
        count8 = m.Succession(m.FadeIn(c8, run_time=0.12),
                              c8.count_to(8, run_time=7 * 0.22, rate_func=steps_rate(7)))
        self.line("s19.017b", m.AnimationGroup(marks.flash_faces(0.3), count6),
                  m.AnimationGroup(marks.flash_corners(0.22), count8),
                  cues=("six plane sides", "eight terminal points"))

        sq2 = p(1.0, 15.2, 40.0)          # 0.4 u north of the script's (1.0, 14.8): see the notes
        swept, height = sp.swept_cube(side=SIDE, center=sq2)
        for part in (swept.aura, swept.lid):    # the Square himself rides up: no drawn lid
            part.set_stroke(opacity=0.0)
            part.set_stroke(opacity=0.0, background=True)
        swept.lid.set_fill(opacity=0.0)
        goodbye = m.AnimationGroup(m.FadeOut(fig1s, run_time=0.8), m.FadeOut(c6, run_time=0.8),
                                   m.FadeOut(c8, run_time=0.8), swell(pearl),
                                   m.Succession(m.Wait(0.2), square.walk_to(
                                       sq2, turn=False, end_heading=np.pi / 4, speed=1.0)))
        self.line("s19.018", goodbye,
                  m.AnimationGroup(m.FadeIn(swept, run_time=0.3),
                                   square.animate(run_time=3.0).shift(SIDE * OUT),
                                   height.animate(run_time=3.0).set_value(SIDE)),
                  self.tilt(72 * DEG, theta=-75 * DEG, focal=18.0, run_time=1.4),
                  cues=("the saying of the Sphere", "a Square moving", "parallel to himself"))
        self.remove(marks)

        stage_c = p(1.4, 14.0, 40.4)
        brighten = m.AnimationGroup(*(w.animate.set_fill(opacity=0.2) for w in swept.walls),
                                    swept.risers.animate.set_stroke(opacity=1.0), run_time=1.2)
        self.line("s19.019", self.zoom(9.0, stage_c, run_time=2.5),
                  square.look_to(eye=1.4, luster=1.3), brighten,
                  cues=("so insignificant a Creature as I", "the Progenitor",
                        "so illustrious an offspring"))

        # ── ¶ 6. Light moves round; the Square does not change ────────────────────────────
        sq3 = p(-1.2, 14.4, 40.0)          # set down in view (behind the pearl at the script's spot)
        dip = cam.focal_distance_tracker.animate(rate_func=m.there_and_back,
                                                 run_time=2.5).set_value(9.0)
        # off the top westward first, then down beside it: straight down to sq3 he slid
        # through his own cube's west wall
        off_top = p(sq2[0] - 0.75, sq2[1], 40.0 + SIDE)
        self.line("s19.020",
                  m.AnimationGroup(swell(pearl), m.Succession(
                      m.Wait(0.2), square.animate(run_time=0.6).move_to(off_top),
                      square.animate(run_time=0.9).move_to(sq3))),
                  rig.swing(100 * DEG, run_time=3.0), dip, square.speak(),
                  cues=("But still I could not", "light", "perspective", "my difficulties"))

        # ── ¶ 7. The lesson in fast motion; a Circle and a Sphere ─────────────────────────
        self.line("s19.021", rig.swing(180 * DEG, run_time=3.0),
                  self.zoom(22.0, stage_c, run_time=4.0),
                  cues=("succinct and clear", "an inhabitant of Space"))

        a_card, a_swept = C1.copy(), np.array(sq2 + p(0, 0, SIDE / 2))
        shift = a_swept - a_card
        homes = [np.asarray(c.get_center(), float).copy() for c in cube.cards]
        arc_h = float(np.linalg.norm(shift[:2])) / 2

        def over(_: m.Mobject, alpha: float) -> None:
            s = m.smooth(alpha)
            lift = arc_h * math.sin(math.pi * s)
            for c, h0 in zip(cube.cards, homes, strict=True):
                c.move_to(h0 + shift * s + lift * OUT)

        swap = m.AnimationGroup(
            m.UpdateFromAlphaFunc(m.VectorizedPoint(), over, run_time=2.0, remover=True),
            swept.animate(run_time=2.0).shift(-shift),
            rig.swing(180 * DEG, run_time=2.0))
        # the card cube's south-east corner (its corner nearest the camera, then at sq2): his
        # north-west vertex touches it. The south-west corner of the draft lay straight behind
        # the pearl from theta -75 degrees, so the first touch was hidden.
        corner = p(sq2[0] + hx, sq2[1] - hx, 40.0)
        nw = np.array([np.cos(3 * np.pi / 4), np.sin(3 * np.pi / 4), 0.0])
        f1 = corner - 0.5 * nw
        below = p(0.9, 14.15, 40.0)          # south of the card cube, clear of the pearl by 0.3
        r40 = math.sqrt(sp.SPHERE_R ** 2 - 0.3 ** 2)            # the pearl's section at z 40
        diag = np.array([np.cos(np.pi / 4), np.sin(np.pi / 4), 0.0])
        touch_p = p(SP[0], SP[1], 40.0) + r40 * diag             # his south-west vertex there
        f2 = touch_p + 0.5 * diag
        feel1 = m.AnimationGroup(swell(pearl), m.Succession(
            m.Wait(0.2), square.walk_to(below, turn=False, speed=2.0),
            square.walk_to(f1, turn=False, speed=2.0), contact_ring(corner, OUT)))
        feel2 = self._brief("s19.022a", "his own sacred Person", m.AnimationGroup(
            swell(pearl), m.Succession(m.Wait(0.2), square.walk_to(f2, turn=False, speed=1.5),
                                       contact_ring(touch_p, touch_p - SP))))
        stage_c2 = p(1.0, 14.2, 40.4)
        self.line("s19.022a", self.zoom(9.0, stage_c2, run_time=3.0), swap, feel1, feel2,
                  cues=("Suffice it", "changing the position of objects and lights",
                        "feel the several objects", "his own sacred Person"))

        circle = fg.make("priest", heading=EAST).move_to(SP + p(-1.4, 0, 0))
        self.line("s19.022b", rig.swing_home(run_time=1.5), circle.appear(),
                  self.tilt(86 * DEG, theta=-75 * DEG, focal=18.0, run_time=2.2),
                  cues=("made all things clear", "a Circle and a Sphere",
                        "a Plane Figure and a Solid"))

        # ── ¶ 8. The Paradise, and the Fall foreseen ──────────────────────────────────────
        q, show_q = self._pinned_quote("This was the Climax, the Paradise, of my strange "
                                       "eventful History.", ["This was the Climax, the Paradise,",
                                                             "of my strange eventful History."],
                                       (0.0, 2.75))
        self.line("s19.023",
                  m.AnimationGroup(self.tilt(62 * DEG, theta=-90 * DEG, focal=18.0, run_time=4.0),
                                   show_q),
                  self.bloom_to(0.12, run_time=2.0),
                  cues=("This was the Climax", "the Paradise"), pause=0.0)
        # the sting 10 dB down and the cue sheet's +3 swell after the words: inside the line
        # both brought the music within 7 LU of the voice (mix check)
        self.sting("st_paradise", hit_at=self.word_time("Paradise"), gain=-10)
        self.bed_gain("music", BED_TRIM + 3, ramp=1.5)
        self.orbit(0.03)
        self.beat(1.5, m.Succession(m.Wait(1.0), m.FadeOut(q, run_time=0.5)), breathe=False)

        self.bed_gain("music", BED_TRIM - 6, ramp=3)
        fall = m.AnimationGroup(self.bloom_to(0.05, run_time=2.0), rig.set(key=1.2, run_time=2.0),
                                m.Succession(m.Wait(0.2),
                                             square.animate(run_time=1.5).shift(0.3 * IN)))
        self.line("s19.024", fall, cues=("my miserable Fall",))
        self.line("s19.025", square.eye_to(1.3), square.eye_to(0.55),
                  cues=("the thirst for knowledge", "disappointed and punished"))
        # the luster as the zoom ends (begun with it, it waited and landed as a jump)
        self.line("s19.026", m.AnimationGroup(self.zoom(13.0, run_time=3.0),
                                              m.Succession(m.Wait(3.0),
                                                           square.luster_to(0.85, run_time=1.0))),
                  cues=("My volition shrinks",))
        self.line("s19.027a",
                  rig.lamp(square.get_center(), color=st.SPACE["key"], intensity=1.6,
                           radius=3.0, run_time=1.5),
                  square.look_to(luster=1.3, eye=1.2),
                  cues=("a second Prometheus", "endure this and worse"))

        # the frieze of worlds, pinned across the upper half, each 0.85 times the last
        thumbs, x = [], -6.6
        for d in range(10):
            size = 1.85 * 0.85 ** d
            t = dg.world_thumb(d, size=size, shot=cards.SCREEN)
            t.move_to(p(x + size / 2, 2.35))
            x += 1.12 * size
            thumbs.append(t)
        bars = []
        for i in (2, 3):
            gx = (thumbs[i].get_right()[0] + thumbs[i + 1].get_left()[0]) / 2
            hgt = 1.4 * 0.75 * 1.85 * 0.85 ** i
            bars.append(st.polyline([p(gx, 2.35 - hgt / 2), p(gx, 2.35 + hgt / 2)], px=3.0,
                                    color=st.STONE, shot=cards.SCREEN))
        dots = st.dashed(p(thumbs[-1].get_right()[0] + 0.12, 2.35), p(SCREEN_W / 2 - 0.02, 2.35),
                         px=1.5, color=st.STONE, on=2.0, off=6.0, shot=cards.SCREEN)
        for piece in (*thumbs, *bars, dots):
            self._pin(piece)
        k_now = self._screen_k()
        drop = m.Succession(*(m.FadeIn(bar, shift=0.6 * k_now * m.DOWN, run_time=0.4)
                              for bar in bars))
        breakup = [dg.dissolve(bar, run_time=0.6) for bar in bars]
        rest = m.LaggedStart(*(m.FadeIn(t, run_time=0.5) for t in thumbs[4:]),
                             m.Create(dots, run_time=0.5), lag_ratio=0.5, run_time=2.0)
        self.line("s19.027b",
                  m.LaggedStart(*(m.FadeIn(t, run_time=0.6) for t in thumbs[:4]),
                                lag_ratio=0.25 / 0.6),
                  drop, m.AnimationGroup(*breakup, rest),
                  breathe=False, cues=("Plane and Solid Humanity", "Two or Three",
                                       "short of Infinity"))
        away = m.AnimationGroup(
            *(m.FadeOut(t, shift=2.5 * k_now * m.RIGHT, run_time=1.0) for t in (*thumbs, dots)),
            rig.lamp_off(run_time=1.0))
        self.line("s19.028", away, breathe=False, cues=("Away then",))
        self.remove(*bars)

        self.stop_orbit()
        here = square.get_center()
        plumb = m.VGroup(dashed3(here + 0.02 * IN, p(here[0], here[1], 0.0)))
        self.line("s19.029",
                  m.AnimationGroup(self.flatten(run_time=8.5), self.pan(here, run_time=8.5)),
                  m.Create(plumb, run_time=2.5),
                  cues=("Let me continue to the end", "the plain path"))
        self.line("s19.030",
                  m.Succession(square.eye_to(1.4, run_time=0.75), square.eye_to(1.0, run_time=0.75)),
                  self.zoom(30.0, here, run_time=3.5),
                  cues=("burned in upon my brain", "let my Readers judge"))
        self.part_close()


def sp_axes(phi: float, theta: float) -> np.ndarray:
    """The camera's rows (screen right, screen up, toward the viewer) at phi and theta, as the
    engine sets them (docs/api/three_d.md § 1.1), gamma 0."""
    def turn_z(a: float) -> np.ndarray:
        return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])

    c, s = np.cos(phi), np.sin(phi)
    tilt = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
    return tilt @ turn_z(-theta - np.pi / 2)


# ══════════════════════════════════════════════════════════════════════════════════════════
RC = p(0.8, 16.6, 40.6)               # the parade's ring (its solids stand on z 40.6)
TWO = (SQ + SP) / 2                   # the two-shot's center
LADDER = p(0.4, 16.5, 41.4)           # the ladder's frame
RUNGS = (p(-3.6, 17.0, 41.2), p(-1.2, 17.0, 41.6), p(1.4, 17.0, 42.0), p(4.4, 17.0, 42.6))
N0 = p(-3.4, 13.4, 40.8)              # the nested worlds' diagram
PLATE = 1.3                           # its plate and wire cube (2.4 in the script: see the notes)


class S19B(S19Base):
    """¶ 9 to ¶ 29 (s19.031a to s19.074): the parade of solids; "Pardon me"; many Circles in
    One and the One above; looking down and up; the X-ray of the solids; the countrymen below;
    the abasement; the closed surface; a Spaceland seen from a Fourth Dimension; "There is no
    such land"; the nested worlds; the ladder of Analogy to the turning tesseract."""

    start_center = (0.0, 13.0)
    sheet_size = (600.0, 400.0)
    sheet_center = (0.0, 0.0)
    sheet_town = (-300.0, -200.0, 300.0, 200.0)
    sheet_detail = "plan"

    def construct(self) -> None:
        rig = self.rig
        rig.shadows(False)
        self.sheet.drawing.set_stroke(opacity=FAR_OPACITY)

        # ── the Council far below, a sparse crowd in the streets west of the Hall ─────────
        president = fg.character("president", heading=SOUTH).move_to(p(0, 10))
        counselors = []
        for k in range(1, 12):
            b = (90.0 - 30.0 * k) * DEG
            counselors.append(fg.character("counselors", heading=b + np.pi).move_to(
                p(10 * np.cos(b), 10 * np.sin(b))))
        crowds = [fg.Crowd.random(n, area=area, seed=seed, lite=True)
                  for n, area, seed in ((14, (-65.5, -20, -60.5, 20), 19),
                                        (13, (-83.5, -20, -78.5, 20), 20),
                                        (13, (-101.5, -20, -96.5, 20), 21))]
        women = [f for c in crowds for f in c if isinstance(f, fg.Woman)]

        # ── on the stage: the pair and the parade of solids turning on its ring ───────────
        square = fg.character("square", heading=NORTH).move_to(SQ)
        pearl = sp.pearl(SP)
        parade = sp.solids(center=RC, radius=2.4)
        offsets = [np.asarray(x.get_center(), float) - RC for x in parade]
        bobs = [m.ValueTracker(0.0) for _ in parade]
        ring_rate = m.ValueTracker(0.10)
        ring_angle = [0.0]

        @m_flow
        def turn(_: m.Mobject, dt: float) -> None:
            ring_angle[0] += ring_rate.get_value() * dt
            a = ring_angle[0]
            c, s_ = np.cos(a), np.sin(a)
            for solid, off, bob in zip(parade, offsets, bobs, strict=True):
                solid.move_to(RC + np.array([c * off[0] - s_ * off[1], s_ * off[0] + c * off[1],
                                             off[2] + bob.get_value()]))

        parade.add_updater(turn)
        self.add(president, *counselors, *crowds, square, pearl, parade)

        self.cut_to(phi=0.0, frame_center=p(0.4, 15.85, 40.0), width=13.5)
        self.bed("bed_space", carry=True)
        self.bed_gain("music", BED_TRIM, ramp=0.5)      # as in S19A (the same bed, carried)
        self.part_open()
        self.beat(1.2)

        # ── Shot 1. The parade of solids ──────────────────────────────────────────────────
        def bob(i: int) -> m.Animation:
            return bobs[i].animate(rate_func=m.there_and_back, run_time=0.6).set_value(0.25)

        self.line("s19.031a",
                  m.AnimationGroup(self.tilt(60 * DEG, focal=18.0, run_time=3.5),
                                   self.sheet.reveal(run_time=3.0)),
                  *(bob(i) for i in range(7)),
                  cues=("all regular Solids", "Cylinders", "Cones", "Pyramids", "Pentahedrons",
                        "Hexahedrons", "Dodecahedrons", "Spheres"))
        self.line("s19.031b", ring_rate.animate(run_time=1.5).set_value(0.03),
                  cues=("interrupt him",))
        here = p(0.4, 15.85, 40.0)
        toward = _unit((SQ - here) * np.array([1.0, 1.0, 0.0]))
        self.line("s19.032", self.pan(here + 1.2 * toward, run_time=2.0),
                  cues=("Not that I was wearied",))
        self.line("s19.033", square.look_to(eye=1.3, luster=1.2),
                  cues=("deeper and fuller drafts",))

        # ── Shot 2. "Pardon me"; "My what?" ───────────────────────────────────────────────
        freeze = instant(lambda: parade.remove_updater(turn))
        self.line("s19.034", m.AnimationGroup(freeze, square.speak()),
                  self.zoom(4.5, TWO, run_time=2.0),
                  self.zoom(3.4, TWO + 0.4 * (SP - TWO), run_time=2.5),
                  cues=("Pardon me", "the Perfection of all Beauty", "a sight of thine interior"))
        self.cut_to(phi=74 * DEG, theta=-80 * DEG, focal=18.0, frame_center=SP, width=2.6)
        self.line("s19.035", swell(pearl, 1.03))
        self.cut_to(phi=60 * DEG, theta=-90 * DEG, focal=18.0, frame_center=SQ, width=2.2)
        self.line("s19.036", square.speak())
        self.cut_to(phi=60 * DEG, theta=-90 * DEG, focal=18.0, frame_center=TWO, width=4.5)
        self.line("s19.037", swell(pearl), rig.set(key=1.6, fill=0.8, run_time=1.2))
        # the orbit widens to s19.039's width 8 here: inside s19.039, a labeled line, the zoom
        # left the label at its old size, and it shrank and drifted from its corner into the
        # picture (library: a width change inside a labeled line; cut between lines there)
        self.line("s19.038",
                  m.AnimationGroup(self.tilt(60 * DEG, theta=-60 * DEG, run_time=3.0),
                                   self.zoom(8.0, SP, run_time=3.0)),
                  cues=("the Perfection of all Beauty",))

        # ── Shot 3. Many Circles in One; the One above; insides ───────────────────────────
        high = p(SP[0], SP[1], 41.8)
        self.line("s19.039", square.speak(),
                  m.AnimationGroup(self.tilt(75 * DEG, theta=-60 * DEG, run_time=3.0),
                                   self.pan(high, run_time=3.0)),
                  cues=("My Lord", "to aspire to One even more great"))

        R = sp.SPHERE_R
        ex, ey = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
        circles = [solid_ring(SP + p(0, 0, R * (k - 4) / 5),
                              1.01 * math.sqrt(R * R - (R * (k - 4) / 5) ** 2), ex, ey)
                   for k in range(9)]
        r_cam = sp_axes(75 * DEG, -60 * DEG)
        row = []
        for i, w in enumerate(np.linspace(-0.9, 0.9, 7)):
            radius = 0.27 * math.sqrt(1.2 ** 2 - w * w)
            center = p(SP[0], SP[1], 43.3) + (i - 3) * 0.62 * r_cam[0]
            row.append(dashed_sphere(center, radius, r_cam[2], opacity=0.45))
        self.line("s19.040",
                  m.LaggedStart(*(m.Create(c) for c in circles), lag_ratio=0.1, run_time=2.0),
                  m.LaggedStart(*(m.Create(x) for x in row), lag_ratio=0.15, run_time=2.5),
                  m.AnimationGroup(*(x.animate(run_time=1.0).set_stroke(opacity=0.8) for x in row)),
                  cues=("combine many Circles in One", "many Spheres in One Supreme Existence",
                        "surpassing even the Solids of Spaceland"))

        glow = self._glow_sprite()
        look_down = m.AnimationGroup(*(m.FadeOut(x, run_time=0.6) for x in (*circles, *row)),
                                     self.tilt(0.0, run_time=3.0))
        look_up = m.AnimationGroup(self.tilt(105 * DEG, theta=-90 * DEG, run_time=5.0),
                                   self.pan(high + p(0, 0, 4.5), run_time=5.0))
        self.line("s19.041", look_down, look_up, m.FadeIn(glow, run_time=1.5),
                  cues=("look down on Flatland", "yet above us", "some higher, purer region"))

        def luster_pulse(k: float, base: float) -> m.Animation:
            return m.Succession(square.luster_to(k, run_time=0.2),
                                square.luster_to(base, run_time=0.25))

        back = m.AnimationGroup(m.FadeOut(glow, run_time=1.0),
                                self.tilt(62 * DEG, theta=-90 * DEG, run_time=3.0),
                                self.zoom(4.5, TWO, run_time=3.0))
        self.line("s19.042", back, luster_pulse(1.25, 1.2), luster_pulse(1.25, 1.2),
                  luster_pulse(1.25, 1.2),
                  cues=("O Thou Whom I shall always call", "my Priest", "Philosopher", "Friend"))

        cuts = [sp.sections(x, count=9) for x in parade]
        # laid out for width 7, the frame they are drawn in (the zoom ends before their cue):
        # built at 4.5, their dashes were 0.64 times too short, a dotted outline, until the
        # play's end
        for c in cuts:
            c.restroke(st.Shot(7.0))
        vantage = TWO + p(0, 0, 3.0)
        self.line("s19.043a",
                  m.AnimationGroup(self.tilt(45 * DEG, theta=-90 * DEG, run_time=3.0),
                                   self.zoom(7.0, vantage, run_time=3.0)),
                  m.AnimationGroup(instant(lambda: self.remove(parade)),
                                   m.LaggedStart(*(m.Create(c) for c in cuts), lag_ratio=0.05,
                                                 run_time=2.0)),
                  cues=("some yet more spacious Space", "the revealed insides of Solid things"))
        pearl_cut = sp.sections(pearl, count=9)
        kin = [sp.sections(m.Sphere(center=c, radius=R, resolution=(16, 8)), count=9)
               for c in (p(3.0, 13.6, 41.1), p(-3.6, 16.0, 38.0))]
        self.line("s19.043b",
                  m.AnimationGroup(instant(lambda: self.remove(pearl)),
                                   m.Create(pearl_cut, run_time=1.5)),
                  m.AnimationGroup(*(m.Create(k_, run_time=1.5) for k_ in kin)),
                  self.pan(p(-0.6, 13.5, 41.4), run_time=2.5),
                  cues=("thine own intestines", "thy kindred Spheres",
                        "the poor wandering exile from Flatland"))

        # ── Shot 4. "Pooh! Stuff!"; the countrymen below ──────────────────────────────────
        self.remove(*cuts, pearl_cut, *kin)
        self.add(parade, pearl)
        self.cut_to(phi=62 * DEG, theta=-90 * DEG, focal=18.0, frame_center=TWO, width=4.5)
        self.line("s19.044", swell(pearl, 1.04, 0.35), swell(pearl, 1.04, 0.35),
                  rig.set(key=2.6, fill=0.3, run_time=0.8),
                  cues=("Pooh", "Stuff", "Enough of this trifling"))
        # the cut to the countrymen falls between the lines (bible § 8.2, ruling 7: never
        # inside a sentence; the draft cut on "your blind benighted countrymen"); the streets
        # lie 90 u from the stage, too far for one move. The cut lands at once (`shot`), so the
        # line's pull-back is measured from it.
        self.cut_to(phi=0.0, theta=-90 * DEG, focal=60.0)
        self.shot(p(-81, -11, 0), 11.5)         # the stretch of the middle street where five
                                                # of its crowd stand
        self.line("s19.047",
                  m.AnimationGroup(rig.set(key=2.2, fill=0.5, run_time=1.5),
                                   *(w.swaying("tick") for w in women)),
                  self.zoom(44.4, p(-81, 0, 0), run_time=3.0),
                  cues=("The time is short", "your blind benighted countrymen in Flatland"))

        # ── Shot 5. The abasement ─────────────────────────────────────────────────────────
        for w in women:
            w.unsway()
        self.cut_to(phi=62 * DEG, theta=-90 * DEG, focal=18.0, frame_center=TWO, width=4.5)
        self.line("s19.048", square.speak(),
                  self.tilt(62 * DEG, theta=-70 * DEG, run_time=2.0),
                  cues=("Nay, gracious Teacher", "in thy power to perform"))
        self.line("s19.049", self.zoom(2.4, SQ, run_time=2.5), square.luster_to(0.9),
                  square.eye_to(0.8),
                  m.AnimationGroup(self.tilt(68 * DEG, theta=-70 * DEG, run_time=2.5),
                                   self.zoom(3.4, SQ + 0.5 * (SP - SQ), run_time=2.5)),
                  cues=("one glimpse of thine interior", "thy docile pupil",
                        "thy unemancipable slave", "the words that fall from thy lips"))

        # ── Shot 6. The closed surface ────────────────────────────────────────────────────
        self.line("s19.050", swell(pearl),
                  m.AnimationGroup(self.tilt(68 * DEG, theta=-45 * DEG, run_time=3.0),
                                   self.pan(SP, run_time=3.0)),
                  cues=("Well, then", "I would show you what you wish if I could"))
        # width 3 fills 70 % of the frame's height with the pearl (the script's width 1.6
        # would overfill it)
        self.line("s19.051",
                  m.AnimationGroup(self.zoom(3.0, SP, run_time=3.0),
                                   rig.swing(30 * DEG, run_time=3.0)),
                  cues=("turn my stomach inside out",))

        # ── Shot 7. A Spaceland seen from a Fourth Dimension ──────────────────────────────
        self.cut_to(phi=62 * DEG, theta=-90 * DEG, focal=18.0, frame_center=TWO, width=4.5)
        self.line("s19.052", square.speak(), self.tilt(0.0, run_time=3.0),
                  self.tilt(62 * DEG, run_time=2.5),
                  cues=("But my Lord", "the intestines of all my countrymen",
                        "into the Land of Three"))
        risen = TWO + p(0, 0, 6.0)
        tess, _tess_angle = sp.tesseract(size=0.5, center=p(-3.0, 15.0, 44.0))
        tess.restroke(st.Shot(10.5))         # drawn after the zoom to 10.5 has ended (an updater
                                             # draws it: no zoom follower would take it)
        # widths 10.5 (9 and 8 in the draft): the pair stood half under the frame's bottom edge
        # and the parade's far side was cut at the top
        self.line("s19.053a",
                  m.AnimationGroup(self.tilt(50 * DEG, run_time=3.0),
                                   self.zoom(10.5, TWO + p(0, 0, 3.0), run_time=3.0)),
                  m.Succession(m.Create(tess, run_time=1.0), instant(lambda: tess.spin(0.2))),
                  cues=("a second journey", "the Fourth Dimension"))
        self.line("s19.053b",
                  m.AnimationGroup(self.tilt(20 * DEG, run_time=3.0),
                                   self.zoom(10.5, p(1.6, 13.6, risen[2]), run_time=3.0),
                                   m.FadeOut(tess, run_time=0.8)),
                  cues=("look down with him once more",))

        hb = p(4.8, 14.0, 40.0)                       # the imagined house's base (in view)
        lo, hi = hb + p(-0.7, -0.5, 0), hb + p(0.7, 0.5, 0.9)
        walls = sp.wire_box(lo, hi)
        ridge_z, ym = hi[2] + 0.45, hb[1]
        roof = m.VGroup(*(dashed3(a, b) for a, b in (
            (p(lo[0], lo[1], hi[2]), p(lo[0], ym, ridge_z)), (p(lo[0], hi[1], hi[2]), p(lo[0], ym, ridge_z)),
            (p(hi[0], lo[1], hi[2]), p(hi[0], ym, ridge_z)), (p(hi[0], hi[1], hi[2]), p(hi[0], ym, ridge_z)),
            (p(lo[0], ym, ridge_z), p(hi[0], ym, ridge_z)))))
        mid_z = (lo[2] + hi[2]) / 2
        floor_ = m.VGroup(*(dashed3(a, b) for a, b in (
            (p(lo[0], lo[1], mid_z), p(hi[0], lo[1], mid_z)), (p(hi[0], lo[1], mid_z), p(hi[0], hi[1], mid_z)),
            (p(hi[0], hi[1], mid_z), p(lo[0], hi[1], mid_z)), (p(lo[0], hi[1], mid_z), p(lo[0], lo[1], mid_z)))))
        wall_x = hb[0]
        partition = m.VGroup(*(dashed3(a, b) for a, b in (
            (p(wall_x, lo[1], lo[2]), p(wall_x, hi[1], lo[2])), (p(wall_x, hi[1], lo[2]), p(wall_x, hi[1], hi[2])),
            (p(wall_x, hi[1], hi[2]), p(wall_x, lo[1], hi[2])), (p(wall_x, lo[1], hi[2]), p(wall_x, lo[1], lo[2])))))
        house = m.VGroup(walls, roof, floor_, partition)
        earth = sp.wire_box(hb + p(-1.3, -1.0, -1.2), hb + p(1.3, 1.0, 0.0))
        shaft_top = hb + p(0.9, 0.0, 0.0)
        gallery_z = hb[2] - 0.9
        mine = m.VGroup(dashed3(shaft_top, p(shaft_top[0], shaft_top[1], gallery_z)),
                        dashed3(p(shaft_top[0], shaft_top[1], gallery_z),
                                p(hb[0] - 0.8, hb[1], gallery_z)))
        gold = m.PMobject(stroke_width=100 * st.shot().u(9.0))
        gold.add_points(np.array([p(hb[0] - 0.8 + 0.12 * i, hb[1] + 0.06 * (i % 2 - 0.5),
                                    gallery_z + 0.05) for i in range(5)]),
                        color=m.ManimColor(st.JEWELS["gold"]))
        self.line("s19.053c",
                  m.LaggedStart(*(m.Create(x) for x in (walls, roof, floor_, partition)),
                                lag_ratio=0.03, run_time=1.5),
                  m.Create(earth, run_time=1.2),
                  m.AnimationGroup(m.Create(mine, run_time=1.0), m.FadeIn(gold, run_time=1.0)),
                  self.pan(p(3.0, 13.6, risen[2]), run_time=3.0),
                  cues=("every three-dimensioned house", "the secrets of the solid earth",
                        "the treasures of the mines", "the noble and adorable Spheres"))

        # ── Shot 8. "There is no such land" ───────────────────────────────────────────────
        self.remove(walls, roof, floor_, partition, earth, mine, gold)
        self.cut_to(phi=62 * DEG, theta=-90 * DEG, focal=18.0, frame_center=TWO, width=4.5)
        self.line("s19.054", swell(pearl))
        self.line("s19.055", square.speak(), self.pan(SP, run_time=1.5),
                  cues=("I know not", "my Teacher knows"))
        # the cut to the Council between the lines: inside s19.056 it shrank the line's label
        # (library: a width cut inside a labeled line leaves the label at its old size) and
        # fell inside the line (bible § 8.2)
        council = CH + p(-6.0, 0, 0)                  # the ring right of the quote
        self.cut_to(phi=0.0, theta=-90 * DEG, focal=60.0)
        self.shot(council, 53.0)
        q, show_q = self._pinned_quote("Not I. There is no such land.",
                                       ["Not I. There is no such land."], (-6.4, 3.2),
                                       run_time=0.6, left=True)
        self.line("s19.056", m.AnimationGroup(swell(pearl), show_q),
                  self.zoom(48.0, council, run_time=2.4),
                  cues=("Not I", "There is no such land"))
        self.bed_gain("music", BED_TRIM - 4, ramp=2, at=self.word_time("There is no such land"))
        self.line("s19.057",
                  m.AnimationGroup(*(c.luster_to(1.2, run_time=1.0) for c in counselors),
                                   president.eye_to(1.3, run_time=1.0)),
                  cues=("utterly inconceivable",), pause=0.0)
        self.beat(1.6, m.Succession(m.Wait(1.0), m.FadeOut(q, run_time=0.6)), breathe=False)

        # ── Shot 9. No eye in our stomachs; the nested worlds ─────────────────────────────
        self.bed("bed_rise", fade=4, carry=True)
        self.bed_gain("music", 0, ramp=4)
        self.cut_to(phi=62 * DEG, theta=-90 * DEG, focal=18.0, frame_center=TWO, width=4.5)
        self.line("s19.058", square.speak(), cues=("Your Lordship tempts",))

        def pulse_luster(k: float) -> m.Animation:
            return m.Succession(square.luster_to(k, run_time=0.2),
                                square.luster_to(0.9, run_time=0.25))

        self.line("s19.059", pulse_luster(1.25), pulse_luster(1.3), cues=("I crave", "I thirst"))
        no_eye = dg.dashed_copy(dg.eye_glyph(SQ + p(0, 0, 0.002), facing=NORTH, size=0.3,
                                             shot=st.Shot(2.6)), shot=st.Shot(2.6))
        self.line("s19.060", self.zoom(2.6, SQ, run_time=2.5),
                  m.Succession(m.FadeIn(no_eye, run_time=0.6), m.FadeOut(no_eye, run_time=0.8)),
                  cues=("Doubtless we cannot see", "no eye in our stomachs"))

        half = PLATE / 2
        z0 = N0[2]
        corners_ = [N0 + p(sx * half, sy * half, 0) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        plate = path3([*corners_, corners_[0]], px=1.5)
        tiny = fg.character("square", R=0.16, scale=0.32, heading=NORTH).move_to(N0 + p(-0.3, -0.25, 0))
        line_y = N0[1] + 0.32
        kline = path3([p(N0[0] - half, line_y, z0), p(N0[0] + half, line_y, z0)], px=1.5)
        king = lineland.Linelander("king")
        king.scale(0.5 / 0.587)
        king.move_to(p(N0[0], line_y, z0))
        king_ends = (p(N0[0] - 0.25, line_y, z0), p(N0[0] + 0.25, line_y, z0))

        def dash_run(start: np.ndarray, direction: float, delay: float) -> m.Animation:
            seg = path3([start, start + p(0.07 * direction, 0, 0)], px=3.0, color=st.EDGE)

            def run(mob: m.Mobject, a: float) -> None:
                off = p(0.35 * direction * a, 0, 0)
                mob.set_points_as_corners([start + off, start + off + p(0.07 * direction, 0, 0)])
                mob.set_stroke(opacity=1.0 - a)

            return m.Succession(m.Wait(delay), m.UpdateFromAlphaFunc(
                seg, run, run_time=0.4, introducer=True, remover=True))

        dashes = m.AnimationGroup(*(dash_run(king_ends[0 if d < 0 else 1], d, t)
                                    for d in (-1.0, 1.0) for t in (0.0, 0.4)))
        # the King painted for width 6 as his fade ends: `appear` ends by repainting him for the
        # shot set when the play began (2.6), and he showed thin and eyeless until its end
        crowned = m.Succession(king.appear(), each_frame(lambda: king.restroke(st.Shot(6.0)),
                                                         from_start=True))
        self.line("s19.061a", self.zoom(6.0, N0 + p(0, 0, 0.6), run_time=3.2),
                  m.AnimationGroup(m.Create(plate, run_time=1.0), tiny.appear()),
                  m.AnimationGroup(m.Create(kline, run_time=0.8), crowned),
                  self._brief("s19.061a", "neither turn to left nor right", dashes),
                  cues=("But, just as there was", "the realm of Flatland", "Lineland Monarch",
                        "neither turn to left nor right"))
        # just above the frame's top edge (clear of the breath), so it comes into view 0.8 s
        # into its descent (at 2.6 it stood cut by the edge for a second before its cue)
        small = sp.pearl(N0 + p(0.15, -0.25, 3.0), radius=0.18)
        self.add(small)
        rest = N0 + p(0.15, -0.25, 0.18)
        box = sp.wire_box(N0 + p(-half, -half, 0), N0 + p(half, half, PLATE), dashed=False)
        self.line("s19.061b",
                  small.animate(run_time=2.0).move_to(rest),
                  m.Create(box, run_time=1.5),
                  tiny.eye_to(0.55),
                  cues=("close at hand, and touching my frame", "the land of Three Dimensions",
                        "no eye in my interior"))
        tess4, tess4_angle = sp.hypercube(4, size=PLATE, center=N0 + p(0, 0, half), sweep=0.0)
        # added as the zoom begins, it follows the zoom's width frame by frame (`zoom_strokes`):
        # it kept width 6's strokes and thickened in one frame at the play's end
        self.line("s19.061c",
                  m.AnimationGroup(m.Succession(instant(lambda: (self.remove(box), self.add(tess4))),
                                                tess4.sweep.animate(run_time=3.0).set_value(1.0)),
                                   self.zoom(7.5, N0 + p(0, 0, 0.75), run_time=3.0),
                                   zoom_strokes(tess4, 6.0, 7.5, 3.0)),
                  tess4_angle.animate(run_time=2.0).set_value(np.pi / 3),
                  cues=("a Fourth Dimension", "the inner eye of thought"))

        dim_all = m.AnimationGroup(plate.animate.set_stroke(opacity=0.35),
                                   kline.animate.set_stroke(opacity=0.35),
                                   king.animate.dim(0.35), tiny.animate.dim(0.65),
                                   tess4.luster_to(0.35), run_time=1.2)
        self.line("s19.062",
                  m.AnimationGroup(dim_all,
                                   small.animate(run_time=1.0).scale(0.01),
                                   self.zoom(4.5, TWO, run_time=2.5)),
                  cues=("my Lord himself has taught me",))
        self.remove(small)
        self.line("s19.063",
                  m.AnimationGroup(*(m.FadeOut(x, run_time=1.2) for x in (plate, kline, king, tess4)),
                                   tiny.vanish(run_time=1.2)),
                  square.eye_to(1.2),
                  cues=("Or can he have forgotten", "imparted to his servant"))

        # ── Shot 10. The ladder of Analogy ────────────────────────────────────────────────
        self.remove(parade)
        rungs = [sp.hypercube(n, 1.2, center=c, sweep=0.0)[0] for n, c in zip(range(1, 5), RUNGS)]
        self.add(*rungs)
        # the two series, each number (with the comma before it) its own screen member, a unit
        # left of the middle (centered, row 2's last "8" lay in the path of the tesseract's
        # corner in s19.073's swing to the pair)
        row1 = st.text("2, 4, 8, 16", 42, color=st.EDGE, shot=cards.SCREEN).move_to(p(-1.0, 3.3))
        row2 = st.text("2, 4, 6, 8", 42, color=st.EDGE, shot=cards.SCREEN).move_to(p(-1.0, 2.62))
        glyphs1, glyphs2 = row1.family_members_with_points(), row2.family_members_with_points()
        g1 = [m.VGroup(*glyphs1[a:b]) for a, b in ((0, 1), (1, 3), (3, 5), (5, 8))]
        g2 = [m.VGroup(*glyphs2[a:b]) for a, b in ((0, 1), (1, 3), (3, 5), (5, 7))]
        for g in (*g1, *g2):
            g.set_z_index(st.Z.HUD)
            self._screen_hidden(g, live=False)
        self.cut_to(phi=72 * DEG, theta=-90 * DEG, focal=18.0, frame_center=LADDER, width=13.0)

        def show(g: m.Mobject) -> m.Animation:
            return g.animate(run_time=0.3).set_fill(opacity=1.0)

        # the flashes padded to their phrases, so they land with their pings (stretched to the
        # words, they peaked up to 0.7 s after them)
        self.line("s19.064", rungs[0].sweep.animate(run_time=2.0).set_value(1.0),
                  self._brief("s19.064", "two terminal points", m.AnimationGroup(
                      rungs[0].flash_cells(lag=0.1), show(g1[0]))),
                  cues=("a moving Point", "two terminal points"))
        self.sting("ping2", at=self.word_time("two terminal points"))
        self.line("s19.065", rungs[1].sweep.animate(run_time=2.0).set_value(1.0),
                  self._brief("s19.065", "four terminal points", m.AnimationGroup(
                      rungs[1].flash_corners(lag=0.12), show(g1[1]))),
                  cues=("a moving Line", "four terminal points"))
        self.sting("ping4", at=self.word_time("four terminal points"))
        self.line("s19.066", rungs[2].sweep.animate(run_time=2.5).set_value(1.0),
                  m.Succession(square.eye_to(1.4, run_time=0.6), square.eye_to(1.2, run_time=0.6)),
                  self._brief("s19.066", "eight terminal points", m.AnimationGroup(
                      rungs[2].flash_corners(lag=0.08), show(g1[2]))),
                  cues=("a moving Square", "did not this eye of mine behold it",
                        "eight terminal points"))
        self.sting("ping8", at=self.word_time("eight terminal points"))
        tesseract = rungs[3]
        self.line("s19.067a", tesseract.sweep.animate(run_time=3.0).set_value(0.5),
                  self.zoom(9.0, RUNGS[3], run_time=4.0),
                  cues=("a moving Cube", "alas, for Analogy"))
        self.line("s19.067b", tesseract.sweep.animate(run_time=2.5).set_value(1.0),
                  tesseract.flash_corners(lag=0.05),
                  cues=("the motion of a divine Cube", "sixteen terminal points"))
        in_turn = m.AnimationGroup(*(m.Succession(m.Wait(0.3 * i), m.AnimationGroup(
            pulse(g1[i]), pulse(rungs[i]), *((show(g1[3]),) if i == 3 else ())))
            for i in range(4)))
        self.line("s19.068", in_turn,
                  m.AnimationGroup(self.zoom(13.0, LADDER, run_time=2.5),
                                   instant(lambda: tesseract.spin(0.25))),
                  cues=("2, 4, 8, 16", "a Geometrical Progression"))
        self.sting("ping16", at=self.word_time("16"))
        self.line("s19.069",
                  m.AnimationGroup(*(m.Succession(r.luster_to(1.3, run_time=0.6),
                                                  r.luster_to(1.0, run_time=0.6)) for r in rungs)),
                  cues=("strictly according to Analogy",))
        self.line("s19.070",
                  self._brief("s19.070", "two bounding Points", m.AnimationGroup(
                      rungs[0].flash_cells(lag=0.1), show(g2[0]))),
                  self._brief("s19.070", "four bounding Lines", m.AnimationGroup(
                      rungs[1].flash_cells(lag=0.2), show(g2[1]))),
                  m.AnimationGroup(rungs[2].flash_cells(lag=0.25, fill=0.18), show(g2[2])),
                  cues=("two bounding Points", "four bounding Lines", "six bounding Squares"))
        self.line("s19.071",
                  m.AnimationGroup(*(m.Succession(m.Wait(0.3 * i), pulse(g2[i])) for i in range(3))),
                  m.AnimationGroup(*(pulse(r) for r in rungs[:3])),
                  cues=("2, 4, 6", "an Arithmetical Progression"))
        self.line("s19.072a", self.zoom(8.0, RUNGS[3] + p(0, 0, 0.5), run_time=3.0),
                  m.AnimationGroup(tesseract.flash_cells(lag=0.25, duration=0.35), show(g2[3])),
                  cues=("the more divine offspring", "8 bounding Cubes"))
        self.line("s19.072b",
                  m.AnimationGroup(*(g.animate(rate_func=m.there_and_back, run_time=1.2).set_fill(st.EYE)
                                     for g in (*g1, *g2))),
                  cues=("strictly according to Analogy",))
        closing = p(2.0, 15.5, 41.7)
        self.line("s19.073",
                  m.AnimationGroup(self.tilt(66 * DEG, run_time=3.0),
                                   self.zoom(11.5, closing, run_time=3.0)),
                  # after the zoom (begun during it, a look change waits and lands as a jump)
                  m.Succession(m.Wait(0.8), square.luster_to(1.3)),
                  # a zoom at the same width, not a pan: a pan measures its speed against
                  # the frame as it is before the line, here the ladder's close shot
                  self.zoom(11.5, closing + 0.5 * _unit(SP - closing), run_time=1.5),
                  cues=("O, my Lord, my Lord", "I cast myself in faith upon conjecture",
                        "confirm or deny"))
        here = closing + 0.5 * _unit(SP - closing)
        self.line("s19.074",
                  m.AnimationGroup(*(r.luster_to(0.3, run_time=1.2) for r in rungs),
                                   *(g.animate(run_time=1.2).set_fill(opacity=0.3)
                                     for g in (*g1, *g2))),
                  tesseract.luster_to(1.0, run_time=1.2),
                  self.pan(here + p(0, 0, 0.35), run_time=1.6),
                  cues=("If I am wrong, I yield", "if I am right", "listen to reason"))
        self.part_close()

    def _glow_sprite(self) -> m.Mobject:
        """A soft glow pinned at the top center: `EDGE` at 0.12 in its middle, 40 % of the
        frame wide (a radial gradient image, pinned: a pinned image may be translucent)."""
        h, w = 96, 192
        yy, xx = np.mgrid[0:h, 0:w]
        r2 = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
        alpha = 0.12 * np.exp(-r2 / (2 * 0.3 ** 2))
        rgb = np.array(m.ManimColor(st.EDGE).to_rgb()) * 255
        img = np.zeros((h, w, 4), np.uint8)
        img[..., :3] = rgb.astype(np.uint8)
        img[..., 3] = (alpha * 255).astype(np.uint8)
        sprite = m.ImageMobject(img)
        sprite.scale(0.4 * SCREEN_W / float(sprite.width))
        sprite.move_to(p(0, 2.7))
        return self._pin(sprite, z=21)


# ══════════════════════════════════════════════════════════════════════════════════════════
ROOM_C = p(3.2, 15.5, 40.0)           # the sealed room's floor center
ROOM_W, ROOM_D, ROOM_H = 4.0, 3.0, 2.6
VC = p(3.2, 15.5, 41.3)               # where the visitor appears
GATES = {4: p(0.6, 13.0, 46.0), 5: p(0.6, 13.0, 50.5), 6: p(0.6, 13.0, 53.5),
         7: p(0.6, 13.0, 56.5), 8: p(0.6, 13.0, 59.5)}
SIZES = {5: 0.6, 6: 0.5, 7: 0.44, 8: 0.4}   # within 90 % of a gate as they spin (library § 17)


def H(x: float, y: float) -> np.ndarray:
    """A point of the Square's house in house units (bible § 3.2)."""
    return p(-558.0 + x, 38.0 + y)


class Room(m.Group):
    """A cut-away Spaceland room (scene code, script/s19.md LR6): floor, north wall, and west
    wall as opaque lit slabs 0.02 u thick in `SPACE["ceramic"]` (the south and east walls left
    out, so the camera sees in), a shut door outlined on the north wall with a knob, and a shut
    window outlined on the west wall with a cross bar (`.door`, `.window`, paths, so they may
    flash). The slabs are unlit, their glazes shaded by hand for the key from the south-west
    (floor brightest, the west wall's inner face darkest): *measured*, lit, the glazes came out
    near `STONE`'s own brightness and the dashed `STONE` reports inside the room (and the door)
    did not read; unlit and lighter, they do."""

    def __init__(self, center: np.ndarray, width: float, depth: float, height: float) -> None:
        super().__init__()
        cx, cy, z0 = (float(v) for v in center)
        x0, x1, y0, y1, z1 = cx - width / 2, cx + width / 2, cy - depth / 2, cy + depth / 2, z0 + height
        glaze = [m.ManimColor(c) for c in st.SPACE["ceramic"]]

        t = 0.02

        def slab(dims: tuple[float, float, float], at: np.ndarray, color) -> m.Prism:
            face = m.Prism(dimensions=dims, fill_color=color, fill_opacity=1.0, stroke_width=0)
            face.set_material(None)
            return face.move_to(at)

        self.floor = slab((width, depth, t), p(cx, cy, z0 - t / 2), glaze[0].darker(0.12))
        self.north = slab((width + t, t, height), p(cx - t / 2, y1 + t / 2, z0 + height / 2),
                          glaze[1].darker(0.15))
        self.west = slab((t, depth, height), p(x0 - t / 2, cy, z0 + height / 2),
                         glaze[3].darker(0.35))
        e = 0.012
        dx0, dx1 = cx - 0.95, cx - 0.15
        door_pts = [p(dx0, y1 - e, z0), p(dx0, y1 - e, z0 + 1.7), p(dx1, y1 - e, z0 + 1.7),
                    p(dx1, y1 - e, z0)]
        self.door = m.VGroup(path3(door_pts, px=2.0, color=st.STONE),
                             path3([p(dx1 - 0.12, y1 - e, z0 + 0.85), p(dx1 - 0.10, y1 - e, z0 + 0.85)],
                                   px=5.0, color=st.STONE))
        wy0, wy1, wz0, wz1 = cy - 0.5, cy + 0.5, z0 + 1.0, z0 + 1.8
        win = [p(x0 + e, wy0, wz0), p(x0 + e, wy1, wz0), p(x0 + e, wy1, wz1), p(x0 + e, wy0, wz1),
               p(x0 + e, wy0, wz0)]
        self.window = m.VGroup(path3(win, px=2.0, color=st.STONE),
                               path3([p(x0 + e, cy, wz0), p(x0 + e, cy, wz1)], px=1.5, color=st.STONE),
                               path3([p(x0 + e, wy0, (wz0 + wz1) / 2), p(x0 + e, wy1, (wz0 + wz1) / 2)],
                                     px=1.5, color=st.STONE))
        self.box = (p(x0, y0, z0), p(x1, y1, z1))
        self.add(self.floor, self.north, self.west, self.door, self.window)


class Gate(m.VGroup):
    """A gate in a vertical plane facing south (scene code, script/s19.md LR8): two `EDGE`
    posts and a lintel, and two leaves drawn as dashed `STONE` rectangles hinged on the posts;
    `open(fraction)` swings the leaves toward the viewer about their posts (90° at 1)."""

    def __init__(self, center: np.ndarray, *, width: float = 2.0, height: float = 2.6) -> None:
        super().__init__()
        cx, cy, cz = (float(v) for v in center)
        self.hinges = (p(cx - width / 2, cy, cz), p(cx + width / 2, cy, cz))
        zb, zt = cz - height / 2, cz + height / 2
        self.frame = m.VGroup(path3([p(cx - width / 2, cy, zb), p(cx - width / 2, cy, zt),
                                     p(cx + width / 2, cy, zt), p(cx + width / 2, cy, zb)],
                                    px=2.0, color=st.EDGE))
        inset = 0.06
        self.leaves = []
        for side in (-1.0, 1.0):
            xh = cx + side * width / 2
            xm = cx + side * 0.01
            ring = np.array([p(xh - side * inset, cy, zb + inset), p(xm, cy, zb + inset),
                             p(xm, cy, zt - inset), p(xh - side * inset, cy, zt - inset)])
            leaf = sp._loop(ring, color=st.STONE)
            self.leaves.append(leaf)
        self.add(self.frame, *self.leaves)
        self._opened = 0.0

    def open(self, fraction: float = 1.0, *, run_time: float = 1.0) -> m.Animation:
        """The leaves swing toward the viewer (south) about their posts to `fraction` of 90°."""
        turn = (float(fraction) - self._opened) * np.pi / 2
        self._opened = float(fraction)
        return m.AnimationGroup(*(m.Rotate(leaf, side * turn, axis=OUT, about_point=hinge)
                                  for leaf, hinge, side in zip(self.leaves, self.hinges, (1.0, -1.0))),
                                run_time=run_time)


class S19C(S19Base):
    """¶ 30 to ¶ 35 (s19.075a to s19.112b): the sealed room and its visitor; the reports;
    contracted sections; the perturbed angularity of the Seer; the ascent in words through the
    gates to an Eighth Dimension, cut off; the crash; "Down! down! down!"; the dull level
    wilderness; darkness; thunder; the study at home, flat again, as the Wife's Peace-cry nears."""

    start_center = (0.0, 13.0)
    sheet_size = (1600.0, 1000.0)
    sheet_center = (-100.0, -50.0)
    sheet_town = (-800.0, -500.0, 600.0, 400.0)
    sheet_detail = "blocks"
    sheet_overlay = (-640.0, -10.0, -480.0, 90.0)

    def construct(self) -> None:
        rig, cam = self.rig, self.camera
        rig.shadows(False)
        self.sheet.cover.set_fill(opacity=0.0)
        self.sheet.drawing.set_stroke(opacity=FAR_OPACITY)

        square = fg.character("square", heading=EAST).move_to(SQ)
        pearl = sp.pearl(SP)
        room = Room(ROOM_C, ROOM_W, ROOM_D, ROOM_H)
        # the visitor: an opaque sphere whose radius follows sqrt(R² − w²) (scene code, LR7)
        R_v = 0.6
        visitor = m.Sphere(center=VC, radius=R_v, resolution=(32, 16), checkerboard_colors=False,
                           stroke_width=0)
        visitor.set_fill(st.SPACE["tesseract"], opacity=1.0)
        visitor.set_material(m.Material(metallic=0.0, roughness=0.3, reflectance=0.7))
        w_v = m.ValueTracker(-R_v)
        size_now = [R_v]

        def grow_visitor(mob: m.Mobject) -> None:
            r = math.sqrt(max(R_v * R_v - w_v.get_value() ** 2, 0.0))
            r = max(r, 0.001)
            if abs(r / size_now[0] - 1.0) > 1e-9:
                mob.scale(r / size_now[0], about_point=VC)
                size_now[0] = r

        grow_visitor(visitor)
        visitor.add_updater(grow_visitor)
        self.add(square, pearl, room, visitor)

        # the whole room and the whole pair (the draft opened with the Square half under the
        # frame's bottom edge)
        self.cut_to(phi=60 * DEG, focal=18.0, frame_center=p(1.9, 14.6, 41.1), width=9.5)
        self.bed("bed_rise", carry=True)
        self.part_open()
        self.beat(1.2, self.tilt(60 * DEG, theta=-86 * DEG, run_time=1.2))

        # the inset: the Square's closed study in plan, its pearl section unseen (h = R); one
        # for the width of s19.075b and one for s19.088's
        inset_a, section_a, sec_r_a = self._inset(5.5)
        inset_b, section_b, sec_r_b = self._inset(10.0)

        # ── Shot 1. The sealed room ──────────────────────────────────────────────────────
        def flash(*mobs: m.Mobject) -> m.Animation:
            return m.AnimationGroup(*(m.Indicate(x, color=st.EDGE, scale_factor=1.0) for x in mobs))

        self.line("s19.075a", self.zoom(5.5, p(3.2, 15.6, 41.5), run_time=4.0),
                  flash(room.door, room.window),
                  cues=("your countrymen", "a higher order than their own"))
        self.line("s19.075b",
                  w_v.animate(run_time=2.0).set_value(0.0),
                  m.AnimationGroup(*self._inset_in(inset_a, 0.6),
                                   m.Succession(m.Wait(0.3), section_a.pass_to(0.0, run_time=2.0))),
                  flash(room.door, room.window, inset_a[2]),
                  m.AnimationGroup(w_v.animate(run_time=2.0).set_value(R_v),
                                   section_a.pass_to(sec_r_a, run_time=2.0)),
                  cues=("entering closed rooms", "even as your Lordship entered mine",
                        "without the opening of doors or windows",
                        "appearing and vanishing at will"))
        self.line("s19.076", m.AnimationGroup(*self._inset_out(inset_a, 0.8)),
                  self.zoom(8.0, p(1.0, 14.2, 40.8), run_time=2.0),
                  cues=("On the reply", "stake everything"))
        self.remove(section_a)
        # the pair in the middle of the frame and the room to the right: at width 9 on
        # p(2.0, 14.6) they stood in the lower left, under s19.079's label
        self.line("s19.077", square.luster_to(1.2), self.zoom(11.0, p(0.2, 13.8, 40.9), run_time=2.0),
                  cues=("Deny it", "Only vouchsafe an answer"))

        # ── Shot 2. "It is reported so" ───────────────────────────────────────────────────
        toward = sp_axes(60 * DEG, -90 * DEG)[2]
        report = dashed_sphere(VC, R_v, toward, opacity=0.9)
        self.bed_gain("music", -5, ramp=1.5)
        self.line("s19.079", m.AnimationGroup(swell(pearl), m.Create(report, run_time=0.6)),
                  cues=("reported so",))
        twin = report.copy()
        self.add(twin)
        right_ = sp_axes(60 * DEG, -90 * DEG)[0]
        self.line("s19.081",
                  m.AnimationGroup(report.animate(run_time=1.5).shift(-0.55 * right_),
                                   twin.animate(run_time=1.5).shift(0.55 * right_)),
                  cues=("divided in opinion",))
        three = [dashed_sphere(VC - 1.1 * right_, 0.5, toward, opacity=0.9),
                 sp.wire_box(VC - p(0.4, 0.4, 0.4), VC + p(0.4, 0.4, 0.4)),
                 self._lump(VC + 1.1 * right_, 0.5, toward, seed=3)]
        self.line("s19.082",
                  m.AnimationGroup(m.FadeOut(report, run_time=1.2), m.FadeOut(twin, run_time=1.2),
                                   *(m.FadeIn(x, run_time=1.2) for x in three)),
                  cues=("different ways",))
        spots = [p(1.9, 14.8, 40.7), p(4.6, 14.9, 41.0), p(2.4, 16.2, 41.8), p(4.1, 16.3, 40.6)]
        more = [dashed_sphere(spots[0], 0.35, toward, opacity=0.9),
                sp.wire_box(spots[1] - p(0.3, 0.3, 0.3), spots[1] + p(0.3, 0.3, 0.3)),
                self._lump(spots[2], 0.4, toward, seed=8),
                dashed_sphere(spots[3], 0.28, toward, opacity=0.9)]
        flicker_t, _ = sp.hypercube(4, 0.35, center=p(3.3, 15.0, 40.9))
        self.line("s19.083",
                  m.LaggedStart(*(m.FadeIn(x, run_time=0.6) for x in more), lag_ratio=0.25,
                                run_time=1.5),
                  self._brief("s19.083", "the theory of a Fourth Dimension", m.Succession(
                      m.FadeIn(flicker_t, run_time=0.3), m.FadeOut(flicker_t, run_time=0.6))),
                  cues=("the number of different explanations",
                        "the theory of a Fourth Dimension"))
        self.line("s19.084",
                  m.AnimationGroup(*(m.FadeOut(x, run_time=0.4) for x in (*three, *more))),
                  self.pan(p(TWO[0], TWO[1], 40.6), run_time=2.5),
                  cues=("have done with this trifling", "return to business"))
        self.bed_gain("music", 0, ramp=1.5)

        # ── Shot 3. Contracted sections ───────────────────────────────────────────────────
        self.line("s19.085", m.AnimationGroup(square.speak(), square.luster_to(1.3)),
                  cues=("I was certain of it",))
        self.line("s19.087", self.pan(p(SP[0], SP[1], 40.6), run_time=1.5),
                  cues=("best of Teachers",))
        glint, _ = sp.hypercube(4, 0.45, center=VC)
        # the room to the right and the whole pair in the lower middle, clear of s19.089's
        # label (at width 8.5 on p(1.9, 15.0) the pair stood half under the bottom edge, in the
        # lower left)
        self.line("s19.088", self.zoom(10.0, p(0.6, 14.5, 41.2), run_time=2.5),
                  w_v.animate(run_time=2.0).set_value(0.0),
                  m.AnimationGroup(w_v.animate(run_time=2.0).set_value(R_v),
                                   *self._inset_in(inset_b, 0.4),
                                   m.Succession(section_b.pass_to(0.0, run_time=0.3),
                                                section_b.pass_to(sec_r_b, run_time=2.0))),
                  self._brief("s19.088", "that more Spacious Space", m.Succession(
                      m.FadeIn(glint, run_time=0.4), m.FadeOut(glint, run_time=0.8))),
                  cues=("Those who have thus appeared", "no one knows whence",
                        "contracted their sections", "that more Spacious Space"))

        # ── Shot 4. "Moodily"; the perturbed angularity ──────────────────────────────────
        self.bed_gain("music", -5, ramp=1.5)
        self.line("s19.089",
                  m.AnimationGroup(*self._inset_out(inset_b, 0.8), swell(pearl),
                                   rig.swing(120 * DEG, run_time=3.0)),
                  cues=("They have vanished",))
        self.remove(section_b)
        q, show_q = self._pinned_quote("from the perturbed angularity of the Seer.",
                                       ["from the perturbed angularity", "of the Seer."],
                                       (-6.4, 2.85), left=True)
        # The wobble on a stand-in, swapped in and out unseen between lines: after a wobble
        # the Square's body was not drawn once he moved along z (s19.107's fall showed his eye
        # alone; library: `wobble` rebuilds the figure). It begins as the zoom ends, so the
        # zoom's restroke is not taken over (the stand-in's strokes froze wide in the draft).
        stand = square.copy()
        self.remove(square)
        self.add(stand)
        self.line("s19.091", show_q, self.zoom(3.0, square.get_center(), run_time=2.5),
                  m.Succession(m.Wait(0.85), stand.wobble(0.06, run_time=1.6)),
                  cues=("But most people say", "from the brain",
                        "the perturbed angularity of the Seer"), pause=0.0)
        self.remove(stand)
        self.add(square.restroke(st.shot()))
        self.beat(1.6, m.Succession(m.Wait(1.0), m.FadeOut(q, run_time=0.6)), breathe=False)
        self.bed_gain("music", 0, ramp=1.5)

        # ── Shot 5. The ascent in words ───────────────────────────────────────────────────
        self.line("s19.092", square.speak(),
                  m.AnimationGroup(square.luster_to(1.3), rig.swing(-120 * DEG, run_time=2.0)),
                  cues=("Say they so", "believe them not"))
        self.bed("bed_rise2", fade=3)
        self.bed_gain("music", RISE2_GAIN, ramp=8)
        x0b, x1b = room.box
        room_wire = sp.wire_box(x0b, x1b)
        pearl_cut = sp.sections(pearl, count=9)
        for xray_ in (room_wire, pearl_cut):  # laid out for width 10, the frame they are swapped
            xray_.restroke(st.Shot(10.0))     # into (built at 3, they were faint hairlines until
                                              # the play's end, then the dashes popped in)
        solid_room = [room.floor, room.north, room.west, room.door, room.window]
        xray = instant(lambda: (self.remove(room, pearl), self.add(room_wire, pearl_cut)))
        self.line("s19.094",
                  m.AnimationGroup(self.tilt(40 * DEG, run_time=4.0),
                                   self.zoom(10.0, p(1.8, 12.2, 45.2), run_time=4.0)),
                  xray,
                  cues=("really Thoughtland", "the insides of all solid things"))

        cube3, _ = sp.hypercube(3, 1.6, center=GATES[4])
        tess, _tess_angle = sp.hypercube(4, 1.6, center=GATES[4], sweep=0.0, wake=True)
        for fig in (cube3, tess):            # laid out for width 9, the frame they are drawn in
            fig.restroke(st.Shot(9.0))       # (an updater draws them: no zoom follower takes them)
        # width 9, not 6 or 7.5: the turning tesseract (1.6) overran the frame's top and bottom
        # (at 7.5 its corners were cut from 140 to 142.5 s, in s19.096)
        self.line("s19.095",
                  m.AnimationGroup(self.tilt(70 * DEG, run_time=3.0),
                                   self.zoom(9.0, GATES[4], run_time=3.0)),
                  m.Create(cube3, run_time=1.0),
                  m.Succession(instant(lambda: (self.remove(cube3), self.add(tess))),
                               tess.sweep.animate(run_time=3.0).set_value(0.6)),
                  tess.wake.animate(run_time=1.0).set_stroke(opacity=0.35),
                  cues=("There, before my ravished eye", "a Cube", "altogether new direction",
                        "a wake of its own"))
        readout = dg.counter(16, p(5.9, 3.3), shot=cards.SCREEN)
        readout.set_z_index(st.Z.HUD)
        self._screen_hidden(readout, live=True)

        def jump(n: int) -> m.Animation:
            return readout.count_to(n, run_time=0.2, rate_func=lambda t: 1.0)

        self.line("s19.096",
                  m.AnimationGroup(tess.sweep.animate(run_time=2.0).set_value(1.0),
                                   instant(lambda: tess.spin(0.3))),
                  m.AnimationGroup(tess.flash_corners(lag=0.05),
                                   readout.animate(run_time=0.4).set_fill(opacity=1.0)),
                  tess.flash_cells(lag=0.2),
                  cues=("a still more perfect perfection", "sixteen terminal Extra-solid angles",
                        "Eight solid Cubes for his Perimeter"))
        # back to width 7.5 as the camera rises past the tesseract, so the gates and their
        # figures are laid out, and s19.098's zoom made, for the frame they were drawn for
        self.line("s19.097", self.zoom(7.5, GATES[4] + p(0, 0, 2.5), run_time=2.2),
                  cues=("our upward course",))
        gates = {n: Gate(GATES[n]) for n in (5, 6, 7, 8)}
        for leaf in gates[5].leaves:         # dashed for width 4.5, where s19.098's zoom ends (its
            leaf.restroke(st.Shot(4.5))      # follower changes widths only: cut for 7.5, the
                                             # dashes snapped shorter at the play's end)
        # each figure centered on its gate, about which the oblique axes 5 to 8 lie symmetric, so
        # the eight-cube keeps 0.13 u inside each post as it turns (set 0.35 u west, the whole
        # figure crossed the west post from s19.104 on, as its half-drawn copy did in s19.101)
        figs = {n: sp.hypercube(n, SIZES[n], center=GATES[n])[0] for n in (5, 6, 7, 8)}
        self.line("s19.098", m.Create(gates[5], run_time=1.2),
                  self.zoom(4.5, GATES[5], run_time=2.0),
                  cues=("the threshold of the Fifth", "not enter therein"))
        # each next gate draws itself, shut, as the camera rises to it, and flies open on its
        # cue: the camera arrived at an empty frame for 3.3 s before "the gates of the Sixth
        # Dimension shall fly open"
        self.line("s19.099",
                  m.AnimationGroup(gates[5].open(1.0, run_time=1.0), m.FadeIn(figs[5], run_time=0.6),
                                   instant(lambda: figs[5].spin(0.35)), jump(32)),
                  m.AnimationGroup(self.pan(GATES[6], run_time=2.5),
                                   m.Succession(m.Wait(1.2), m.Create(gates[6], run_time=1.2))),
                  cues=("Ah, no", "soar with our corporal ascent"))
        # half drawn on a copy: a Create leaves its trim on the path it draws, and the real
        # edges, trimmed to half, were drawn as a sparse comb once the dissolve cut them again
        half = figs[8].edges.copy()
        half_drawn = m.Create(half, run_time=1.2, rate_func=lambda t: 0.5 * t)
        self.line("s19.101",
                  m.Succession(m.AnimationGroup(gates[6].open(1.0, run_time=0.6),
                                                m.FadeIn(figs[6], run_time=0.4), jump(64),
                                                instant(lambda: figs[6].spin(0.35))),
                               m.AnimationGroup(self.pan(GATES[7], run_time=2.0),
                                                m.Create(gates[7], run_time=1.0))),
                  m.Succession(m.AnimationGroup(gates[7].open(1.0, run_time=0.4),
                                                m.FadeIn(figs[7], run_time=0.3), jump(128),
                                                instant(lambda: figs[7].spin(0.35))),
                               m.AnimationGroup(self.pan(GATES[8], run_time=1.2),
                                                m.Create(gates[8], run_time=0.8))),
                  m.AnimationGroup(gates[8].open(0.4, run_time=0.8), half_drawn, jump(256)),
                  cues=("the gates of the Sixth Dimension shall fly open", "a Seventh",
                        "an Eighth"), breathe=False, pause=0.0)
        spinning = [tess, figs[5], figs[6], figs[7]]
        for fig in spinning:                 # the cut-off: every flow and the camera stop dead
            fig.spin(0)
        self.beat(1.5, breathe=False)
        self.line("s19.102", breathe=False)

        # ── Shot 6. The voice of thunder; the crash ───────────────────────────────────────
        self.remove(room_wire, pearl_cut)
        self.add(room, pearl)
        self.cut_to(phi=62 * DEG, theta=-90 * DEG, focal=18.0, frame_center=TWO, width=5.0)
        readout.set_fill(opacity=0.0)        # the visions' readout stays with the visions (it hung
                                             # over the room's corner in the stage shot)
        thunder = m.AnimationGroup(*(m.Succession(m.Wait(0.55 * i), m.AnimationGroup(
            rig.set(key=6.0, run_time=0.3, rate_func=m.there_and_back),
            swell(pearl, 1.04, 0.3))) if i else m.AnimationGroup(
            rig.set(key=6.0, run_time=0.3, rate_func=m.there_and_back), swell(pearl, 1.04, 0.3))
            for i in range(3)))
        self.line("s19.103", thunder, rig.set(key=1.2, fill=1.0, run_time=1.0),
                  cues=("his voice of thunder", "the direst penalties"))
        self.cut_to(phi=95 * DEG, theta=-90 * DEG, focal=18.0, frame_center=p(0.6, 13.0, 50.0),
                    width=42.0)
        readout.set_fill(opacity=1.0)

        def eighth() -> None:          # the eight-cube, whole now, takes its copy's place and turns
            self.remove(half)
            self.add(figs[8])
            figs[8].spin(0.6)

        # the copy draws its missing half on before the figure turns (swapped at once on the cue,
        # the missing half appeared in one frame); the group is stretched to its phrase
        restart = m.AnimationGroup(*(instant(lambda f=f: f.spin(0.6)) for f in spinning),
                                   m.Succession(draw_on(half, 0.5, 0.5 - 1 / 30), instant(eighth)),
                                   gates[8].open(1.0, run_time=0.5))
        self.line("s19.104", restart, square.look_to(luster=1.4, eye=1.4),
                  cues=("Nothing could stem", "my ecstatic aspirations"))
        sway = m.Succession(*(self.tilt(95 * DEG, theta=(-90 + a) * DEG, run_time=0.75)
                              for a in (6, -6, 6, 0)))
        quicken = m.AnimationGroup(*(f.rate.animate(run_time=3.0).set_value(1.0)
                                     for f in (*spinning, figs[8])))
        self.line("s19.105", m.AnimationGroup(sway, quicken), cues=("intoxicated",))
        self.line("s19.106",
                  m.AnimationGroup(*(f.rate.animate(run_time=0.4).set_value(0.0)
                                     for f in (*spinning, figs[8]))),
                  cues=("However",))
        visions = [*spinning, figs[8], *gates.values()]
        for f in (*spinning, figs[8]):        # stopped: drawn as they stand, to break
            f.clear_updaters()
        pieces = [*(f.edges for f in (*spinning, figs[8])), tess.wake, *gates.values()]
        # the figures' glow bands fade with their dashes (`unglow`, after the dissolves: they
        # fade the stroke alone, and the glow hung in the sky as dim teal ghosts through the
        # fall, until the first cut)
        breakup = m.AnimationGroup(*(dg.dissolve(v, run_time=1.0, seed=i)
                                     for i, v in enumerate(pieces)),
                                   *(m.FadeOut(f.corners, run_time=0.6) for f in (*spinning, figs[8])),
                                   m.FadeOut(readout, run_time=0.6),
                                   unglow([f.edges for f in (*spinning, figs[8])], 1.0))
        jolt_in = m.AnimationGroup(
            square.animate(rate_func=m.there_and_back, run_time=0.12).shift(0.25 * m.RIGHT),
            m.Flash(square.get_center(), color=st.EDGE, flash_radius=0.3, run_time=0.15))
        # the jolt padded to its phrase: stretched to the words it was a 2.2 s drift, not a jolt
        self.line("s19.107", breakup,
                  self._brief("s19.107", "a simultaneous crash inside me", jolt_in),
                  self.lift(square, -12.0, run_time=2.0),
                  cues=("a crash outside", "a simultaneous crash inside me",
                        "impelled me through Space"), breathe=False)
        self.sting("crash", at=self.word_time("crash outside"))
        self.bed("fall", fade=0.1, at=self.word_time("crash outside"))
        self.bed_gain("music", FALL_GAIN, ramp=0.5, at=self.word_time("crash outside") + 0.1)
        self.sting("boom", at=self.word_time("crash inside me"))

        # ── Shot 7. Down! down! down!; the dull level wilderness; darkness; home ──────────
        self.remove(*visions, *pieces)       # the broken paths too (they stayed in the scene)
        falls = ((p(-150.0, 30.0, 300.0), 60.0, 60.0), (p(-450.0, 36.0, 120.0), 30.0, 40.0),
                 (p(-550.0, 38.0, 40.0), 15.0, 25.0))

        def down(at: np.ndarray, width: float, focal: float) -> m.Animation:
            # framed 4 u below where he appears, so the 8 u drop stays in view in every cut
            # (from the third, at width 15, he fell out of the frame and s19.109 never showed him)
            return m.AnimationGroup(
                self.cut_to(phi=35 * DEG, theta=-90 * DEG, focal=focal, frame_center=at + 4.0 * IN,
                            width=width),
                glide(square, at, at + 8.0 * IN, 0.35, m.linear))

        # the plane's lines at full strength from the first cut on (set between the lines, they
        # brightened in the old low shot three frames before it): on every frame of the cut,
        # after it, since the cut's restroke of the sheet writes the dim lines again as it ends
        near = each_frame(lambda: self.sheet.drawing.set_stroke(opacity=1.0))
        self.line("s19.108", m.AnimationGroup(down(*falls[0]), near),
                  *(down(*f) for f in falls[1:]), cues=("Down", "down", "down"))
        low = falls[-1][0] + 8.0 * IN                    # where the last cut leaves him
        # the frame falls with him (the library's lift on a stand-in point), he by `glide`,
        # ending before the plunge begins; then he plunges below the frame, into the plane,
        # where s19.110's sinking camera finds him lying in the dull level wilderness
        self.line("s19.109",
                  m.AnimationGroup(self.tilt(72 * DEG, run_time=3.0),
                                   self.lift(m.VectorizedPoint(low), -8.0, run_time=3.0),
                                   glide(square, low, low + 8.0 * IN, 2.75)),
                  m.AnimationGroup(glide(square, low + 8.0 * IN, p(low[0], low[1], 0.0), 1.5,
                                         m.rush_into),        # into the plane: home
                                   self.pan(p(-550.0, 30.0, 12.0), run_time=2.5)),
                  cues=("I was rapidly descending", "return to Flatland was my doom"))
        self.line("s19.110", self.sheet.conceal(run_time=3.0),
                  self.pan(p(-550.0, 30.0, 6.0), run_time=4.0),
                  cues=("that dull level wilderness", "my Universe again"))
        self.silence(fade=0.3)
        self.line("s19.111", self._brief("s19.111", "Then a darkness",
                                         self.cover(st.POINT_VOID, 1.0, run_time=0.3)),
                  cues=("Then a darkness",), breathe=False)
        bolt = self.veil(st.EDGE, 0.0, z=20)
        self.line("s19.112a",
                  m.Succession(bolt.animate(run_time=0.05).set_fill(opacity=0.35),
                               bolt.animate(run_time=0.6).set_fill(opacity=0.0)),
                  cues=("thunder-peal",), breathe=False)
        self.sting("thunder", at=self.word_time("thunder-peal"))
        self.remove_from_screen(bolt)

        # unseen in the black: flat again, the study at home (bible § 6.2, "Coming out")
        self.clear_shot()
        self.land(p(-557.2, 39.6), st.ROOM)
        house = world.SquareHouse()
        household = house.household("s20")
        for f in household.values():
            f.dim(0.5)
            f.set_eye(0.5)
        cup = house.cupboard
        cup.open(angle=60 * DEG, run_time=0)
        fallen = cup.take(cup.tablets[1])
        fallen.move_to(H(1.80, 3.60))
        glass = world.HourGlass(H(0.21, 3.60), size=0.6, top=0.0)
        me = fg.character("square", heading=SOUTH).move_to(H(1.35, 3.25))
        me.set_eye(0.05)
        wife = fg.character("wife", heading=NORTH).move_to(p(-556.9, 37.45))
        self.add(house, *household.values(), fallen, glass, me)
        strip = self.sight(me, world=[*self._world_mobjects(), wife], fog=FOG_CLEAR,
                           label="the Square\u2019s view")
        coming = m.Succession(m.AnimationGroup(wife.swaying("tick"), wife.appear(run_time=0.6)),
                              wife.walk_to(H(1.20, 0.65), speed=fg.STROLL))
        # west to south, a quarter turn to his left in 1 s: `turn_to(SOUTH)`, written while he
        # still faced south, was timed for no turn (1 ms) and swung him round in one frame
        self.line("s19.112b",
                  m.AnimationGroup(self.cover(opacity=0.0, run_time=1.5), me.eye_to(1.0, run_time=1.5)),
                  m.AnimationGroup(me.walk_to(house.room("study"), speed=fg.STROLL), strip.show()),
                  m.AnimationGroup(coming, wife.peace_cry(2.4), me.turn_by(np.pi / 2)),
                  cues=("when I came to myself", "a common creeping Square",
                        "the Peace-Cry of my approaching Wife"), pause=0.0)
        t_cry = self.word_time("Peace-Cry")
        d = float(self.time) - t_cry + 3.0 + 1.0        # through the pause and the fade to black
        self.add_sound(sfx.peacecry(d, approach=True), time_offset=t_cry - float(self.time))
        self.beat(3.0, wife.peace_cry(2.8))             # the line's 3.0 s pause
        self.part_close()

    def _inset(self, width: float) -> tuple[list[m.Mobject], fg.Section, float]:
        """The left-third inset (script: about 330 × 240 px): the closed study in plan, its
        door a shut line, the tiny gold Square at its left, and the pearl's section, unseen
        (h = R). Pinned for a frame `width` wide. The section is built in frame units, since
        `Section.pass_to` draws at its own R whatever the figure was scaled by.

        Returns:
            [walls, door, tiny Square], the section, its R (frame units).
        """
        k_in = (-4.6, 2.0)             # above the room's west window (at 1.2 it hid the window's
        rw, rh = 2.44, 1.78            # top as the window flashed, s19.075b)
        x0_, x1_, y0_, y1_ = k_in[0] - rw / 2, k_in[0] + rw / 2, k_in[1] - rh / 2, k_in[1] + rh / 2
        gap0, gap1 = k_in[0] + 0.25, k_in[0] + 0.75
        walls_in = st.polyline([p(gap0, y1_), p(x0_, y1_), p(x0_, y0_), p(x1_, y0_), p(x1_, y1_),
                                p(gap1, y1_)], px=2.0, color=st.STONE, shot=cards.SCREEN)
        door_in = st.polyline([p(gap0, y1_), p(gap1, y1_)], px=1.5, color=st.STONE,
                              shot=cards.SCREEN)
        tiny = fg.character("square", R=0.24, heading=EAST).move_to(p(k_in[0] - 0.7, k_in[1]))
        tiny.restroke(cards.SCREEN)
        ground = m.Rectangle(width=rw + 0.5, height=rh + 0.45, stroke_width=0)
        ground.set_fill(st.GROUND, opacity=0.9).move_to(p(*k_in))
        self._pin(ground, z=23, width=width)
        for piece in (walls_in, door_in, tiny):
            self._pin(piece, width=width)
        kk = float(width) * 9 / 16 / SCREEN_H                 # frame units per screen unit
        r = 0.42 * kk
        section = fg.Section(R=r, h=r, heading=WEST)
        section.restroke(st.Shot(float(width)))
        section.move_to(p(k_in[0] + 0.45, k_in[1]) * kk)
        section.set_z_index(24)
        self.camera.add_fixed_in_frame_mobjects(section)
        m.ThreeDScene.add(self, section)                     # unseen until it passes
        return [ground, walls_in, door_in, tiny], section, r

    @staticmethod
    def _inset_in(inset: list[m.Mobject], run_time: float) -> list[m.Animation]:
        ground, walls_in, door_in, tiny = inset
        return [m.FadeIn(ground, run_time=run_time), m.FadeIn(walls_in, run_time=run_time),
                m.FadeIn(door_in, run_time=run_time), tiny.appear(run_time=run_time)]

    @staticmethod
    def _inset_out(inset: list[m.Mobject], run_time: float) -> list[m.Animation]:
        ground, walls_in, door_in, tiny = inset
        return [m.FadeOut(ground, run_time=run_time), m.FadeOut(walls_in, run_time=run_time),
                m.FadeOut(door_in, run_time=run_time), tiny.vanish(run_time=run_time)]

    def _lump(self, center: np.ndarray, radius: float, toward: np.ndarray, *, seed: int) -> m.VMobject:
        """A lumpy closed dashed curve facing the viewer: a report that fits no figure."""
        rng = np.random.default_rng(seed)
        w = _unit(toward)
        a = np.array([0.0, 0.0, 1.0]) if abs(w[2]) < 0.95 else np.array([1.0, 0.0, 0.0])
        u = _unit(np.cross(a, w))
        v = np.cross(w, u)
        t = np.linspace(0.0, 2 * np.pi, 96, endpoint=False)
        k = rng.uniform(0.15, 0.3, 3)
        ph = rng.uniform(0, 2 * np.pi, 3)
        r = radius * (1 + k[0] * np.sin(2 * t + ph[0]) + k[1] * np.sin(3 * t + ph[1])
                      + k[2] * np.sin(5 * t + ph[2]) * 0.5)
        ring = np.array([np.asarray(center, float) + rr * (np.cos(x) * u + np.sin(x) * v)
                         for rr, x in zip(r, t)])
        loop = sp._loop(ring, color=st.STONE)
        loop.set_stroke(opacity=0.9)
        return loop
