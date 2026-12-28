"""§ 16, How the Stranger vainly endeavored to reveal to me in words the mysteries of Spaceland.

script/s16.md, three parts, all `FlatScene`s (the camera never tilts in § 16):

- `S16A` (s16.000 to s16.041): the house in the first minutes of 2000; the Stranger in the
  study, a circle that will not hold still (the strip turning from `FOG_STANDARD` to `FOG_CLEAR`);
  the feared Irregular, imagined and dissolved; the Square feels him round; the play-script
  dialogue ("From Space, from Space, Sir"), the axes of height and breadth, the side-view inset of
  "up above and down below", the eye in his side; the whole house from above, every inside open.
- `S16B` (s16.042 to s16.080): the household reported on the plan; the roof; the neighbors and
  their informants; the Plane as a fluid and the stack of Circles (diagram plates); the Lineland
  echo; the rising, with the voice from nowhere; the p. 79 figure as a frozen plate.
- `S16C` (s16.081 to s16.142): the sigh and the juggler; the Analogy plate (the luminous wake:
  Point, Line, Square; the wrong motion Northward; the oblique Cube counted to eight points and six
  sides); the study interludes; the charge, cut on impact.

Draft:  python tools/draft.py S16A   (and S16B, S16C)
Mix:    python tools/check_mix.py S16A
"""

from __future__ import annotations

import math

import numpy as np
import manimgx as m

from flatland import cards
from flatland import cast
from flatland import diagram as dg
from flatland import figures as fg
from flatland import lineland as ll
from flatland import sfx
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene, split_speech
from flatland.sight import FOG_CLEAR, FOG_STANDARD, SightCone
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180

# ── places (script/s16.md, Conventions; house units from the house's center) ──────────────
HC = p(-558.0, 38.0)


def H(x: float, y: float) -> np.ndarray:
    """A point in house units (bible § 3.2): the Square's house center plus (x, y)."""
    return HC + p(x, y)


def u(angle: float) -> np.ndarray:
    """The unit vector at `angle` (radians)."""
    return p(math.cos(angle), math.sin(angle))


def ang(v: np.ndarray) -> float:
    """The direction of a vector, in radians."""
    return math.atan2(float(v[1]), float(v[0]))


SP = H(1.45, 3.80)                    # the Stranger's spot (§ 15, § 16, § 17)
SQ16 = H(0.60, 2.60)                  # the Square at the start (§ 15's SQ)
NEAR = H(0.73, 2.75)                  # after his approach
TOUCH = H(0.84, 2.90)                 # in contact, his corner on the rim at CONTACT
CONTACT = H(1.12, 3.31)
BACK = H(0.65, 2.62)                  # for the dialogue
GL = H(0.21, 3.60)                    # the empty half-hour glass
WM = H(5.057, 0.595)                  # the Wife inside the mouth of her strip room
WF = H(1.70, 2.60)                    # § 15's Wife in the study
GS = H(1.65, 3.85)                    # § 15's Grandson in the study
AWAY = ang(BACK - SP)                 # from the section toward the Square
TOWARD = AWAY + np.pi
FACE_SP = ang(SP - BACK)              # the Square's heading at BACK (55.9°)

HOUSE_VIEW = H(0.0, 0.5)              # st.HOUSE: the whole house, centered, apex and floor in frame
STREET_W = 42.0                       # s16.053: the neighborhood, both neighbors' houses whole
STREET_VIEW = H(8.5, 6.0)
PLAN24 = H(0.0, -0.45)                # width 24
STUDY_ROOM = H(1.10, 3.60)            # st.ROOM: the top band and the west sky above the roof
STUDY_STRIP = H(1.10, 3.05)           # st.ROOM, framed for the strip's curve (see S16A)
STUDY_CLOSE = H(1.00, 3.20)           # st.CLOSE
PLATE = p(0.0, 0.0)                   # diagram space, st.ROOM

R_SPHERE = 0.591
# The mix (docs/sound.md § 7.1, checked by tools/check_mix.py: music at least 15 LU under the
# voice in every line): `bed_presence` measured 12.9 to 15 LU under the quieter lines at its
# table level, so all three parts play it 4 dB down (one gain, so the carried joins match).
BED_GAIN = -4.0

# the Sons' rooms (bible § 3.2: roof, cross walls, the Sons' inner wall) and the kitchen
SON_ROOMS = [
    [H(0.0, 6.0), H(-2.29, 4.336), H(-1.29, 2.96), H(0.0, 3.90), H(0.0, 6.0)],
    [H(-2.29, 4.336), H(-3.58, 3.398), H(-2.58, 2.03), H(-1.29, 2.96), H(-2.29, 4.336)],
    [H(-3.58, 3.398), H(-4.86, 2.468), H(-3.87, 1.09), H(-2.58, 2.03), H(-3.58, 3.398)],
    [H(-4.86, 2.468), H(-5.71, 1.85), H(-5.152, 0.15), H(-3.87, 1.09), H(-4.86, 2.468)],
]
KITCHEN = [H(2.74, -1.78), H(3.93, -2.17), H(4.358, -2.30), H(3.877, -3.78), H(2.26, -3.26),
           H(2.35, -2.96), H(2.57, -2.30), H(2.74, -1.78)]


def _ramped(x: float) -> float:
    """Constant speed with eased ends (10 % each): the clock of `feel_round`'s orbit."""
    x = min(1.0, max(0.0, x))
    r = 0.1
    v = 1.0 / (1.0 - r)
    if x <= r:
        return v * x * x / (2 * r)
    if x >= 1 - r:
        q = 1 - x
        return 1 - v * q * q / (2 * r)
    return v * r / 2 + v * (x - r)


def _arc_points(center: np.ndarray, radius: float, a0: float, a1: float,
                n: int = 160) -> np.ndarray:
    """Points of an arc from angle a0 to a1 (radians)."""
    t = np.linspace(a0, a1, n)
    return np.column_stack([center[0] + radius * np.cos(t), center[1] + radius * np.sin(t),
                            np.zeros(n)])


class _S16:
    """Helpers shared by the three parts (scene code, docs/library.md § 19)."""

    # ── timing ──────────────────────────────────────────────────────────────────────────
    def span(self, lid: str, phrase: str) -> float:
        """How long a phrase of the next line takes to say."""
        return self.predict(lid, phrase, edge="end") - self.predict(lid, phrase)

    def at_pace(self, lid: str, phrase: str, *anims: m.Animation) -> m.Animation:
        """The animations on a cue at their own pace: a cue stretches its animation to its
        words; a wait as long as the words keeps a quick move quick."""
        return m.AnimationGroup(*anims, m.Wait(self.span(lid, phrase)))

    # ── the breath ──────────────────────────────────────────────────────────────────────
    def breath_held(self) -> None:
        """Count a line just played with `breathe=False` as a step of the breath's alternation
        (out, home, out, and so on) without moving the frame. Breathing out, a line draws a
        random offset from the part's own generator (`FlatMixin._breath`); a held line draws
        none, so every later breath of the part would draw another offset and its framing would
        change. Called after a line that would have breathed out, this takes that line's draw
        and leaves the frame where it is, so the next line's breath home has nothing to undo
        and the lines after it breathe as before."""
        self._breath.step(0.0)

    # ── fades through the bare ground ───────────────────────────────────────────────────
    def _ground_veil(self, opacity: float) -> m.Mobject:
        g = world.Ground(lift=8.0)
        g.set_z_index(st.Z.STRIP_BACK - 1)
        g.set_opacity(float(opacity))
        self.add_to_screen(g)
        return g

    def to_ground(self, run_time: float = 0.6) -> m.Animation:
        """The picture fading to the bare ground (a veil of the ground over the world)."""
        veil = self._ground_veil(0.0)
        return veil.animate(run_time=run_time).set_opacity(1.0)

    def fade_in(self, seconds: float = 0.6) -> None:
        """A beat in which the world comes in from the bare ground; the veil leaves after it
        (a remover in a breathing play would take it out of the frame's family mid-play).
        The beat does not breathe: a tween of a static screen-layer member begun while the
        frame drifts leaves it behind, and a full-frame veil left behind pokes out of the
        frame, which widens the view (a band of background at an edge)."""
        veil = self._ground_veil(1.0)
        self.beat(seconds, veil.animate(run_time=seconds).set_opacity(0.0), breathe=False)
        self.remove_from_screen(veil)

    def to_ground_beat(self, seconds: float, *, wait: float = 0.0, fade: float | None = None,
                       also: tuple[m.Animation, ...] = ()) -> None:
        """A still beat in which the picture fades to the bare ground (`to_ground`), after
        `wait` seconds; still for the reason `fade_in` gives. The wait is a still beat of its
        own, and `also` plays with the fade: a veil's tween that waited inside its play, in a
        play of pure tweens (computed at once, every part begun at the play's start), showed
        the veil at its end state from the play's start, so after s16.055b the picture cut to
        the bare ground for the 0.4 s wait, came back, and only then faded."""
        fade = seconds - wait if fade is None else fade
        if wait > 0:
            self.beat(wait, breathe=False)
        self.beat(seconds - wait, self.to_ground(fade), *also, breathe=False)

    # ── a labeled line whose camera move waits for a later cue ──────────────────────────
    def line_held(self, lid: str, *animations: m.Animation, cues: tuple[str, ...],
                  **options) -> m.Speech:
        """`line` for a line whose speaker label shows in the screen layer and whose camera
        move (a pan or a zoom) comes on a later cue: the move begins with the play, the frame
        held still until its phrase, then moves as it would have; every other animation
        starts on its phrase and lasts at least as long as its words, as `line` times cues.

        The label belongs to the frame's family and fades by a keyed tween begun with the
        play. A frame move begun later takes the label over (ManimGX's takeover rule) and
        stops its fade where it is: s16.019's and s16.053's labels held and vanished in one
        frame at the play's end, s16.020's stopped at 70 %. Begun together, the move and the
        fade share the label, which rides the move and fades. The animations go to `line`
        uncued, as one animation timed here, so that the move can begin before the first
        word. A styled mobject brought in during the move is not restroked with it (it rests
        at the new width when the play ends)."""
        t0 = float(self.time)
        ln = self.book[lid]
        head, _, _ = split_speech(self.speech(ln.text, cast.voice(ln.speaker)))
        parts: list[m.Animation] = [m.Wait(float(head.duration))]   # the line as it holds
        for anim, phrase in zip(animations, cues, strict=True):
            start = self.predict(lid, phrase) - t0
            anim.run_time = max(float(anim.run_time), self.span(lid, phrase))
            if self._moves_camera(anim):
                total = start + float(anim.run_time)
                k = start / total

                def held(t: float, k: float = k) -> float:
                    return max(0.0, (t - k) / (1.0 - k))

                parts.append(m.AnimationGroup(anim, run_time=total, rate_func=held))
            else:
                parts.append(m.Succession(m.Wait(start), anim) if start > 0 else anim)
        return self.line(lid, m.AnimationGroup(*parts), **options)

    # ── chained motions of one figure ───────────────────────────────────────────────────
    @staticmethod
    def _pose(fig: fg.Figure, c: np.ndarray, h: float) -> None:
        fig.rotate(h - fig.heading, about_point=fig.centroid())
        fig.move_to(c)

    def chain(self, fig: fg.Figure, *legs) -> m.Animation:
        """Motions of one figure in a `Succession`, each planned from where the one before it
        ends. A figure's motion fixes its run time when it is written, from the figure as it
        stands then (`figures._Motion`), so a second leg written before the first has played
        gets the wrong length (a turn back planned as no turn snaps in one frame). Each leg is
        (make, end center, end heading): the figure is put at each end in turn while the next
        leg is written, then back where it stands."""
        c0, h0 = fig.centroid().copy(), float(fig.heading)
        anims = []
        for make, c, h in legs:
            anims.append(make())
            self._pose(fig, c, h)
        self._pose(fig, c0, h0)
        return m.Succession(*anims)

    # ── small marks ─────────────────────────────────────────────────────────────────────
    @staticmethod
    def flash(point: np.ndarray, *, color=st.EDGE, radius: float = 0.1,
              run_time: float = 0.6) -> m.Animation:
        """`m.Flash` with its lines at 2 px for the current shot."""
        s = st.shot()
        return m.Flash(point, color=color, flash_radius=radius, line_length=0.8 * radius,
                       line_stroke_width=s.sw(2.0), run_time=run_time)

    @staticmethod
    def pulse(mob: m.Mobject, *, px: float = 3.0, run_time: float = 0.6,
              color=None, shot: st.Shot | None = None) -> m.Animation:
        """A stroke that swells and settles (there and back)."""
        w = (st.shot() if shot is None else shot).sw(px)
        if color is None:
            return mob.animate(rate_func=m.there_and_back, run_time=run_time).set_stroke(width=w)
        return mob.animate(rate_func=m.there_and_back, run_time=run_time).set_stroke(color,
                                                                                      width=w)

    @staticmethod
    def glint(fig: fg.Figure, k: float = 1.7) -> m.Animation:
        """A figure pointed out: its glow flares and settles (luster is the library's light;
        an `Indicate` in `EDGE` would not show on an `EDGE` body)."""
        k0 = float(fig.look.luster)
        return m.Succession(fig.luster_to(k, run_time=0.3), fig.luster_to(k0, run_time=0.5))

    @staticmethod
    def cut_mark(shape: m.Mobject, a: np.ndarray, b: np.ndarray, *, px: float = 3.0
                 ) -> m.VGroup:
        """The bright segment where a closed shape crosses the line ab (horizontal),
        recomputed every frame (`dg.cut_mark`, scene code by docs/library.md § 19): what the
        King of Lineland sees of the Square."""
        y, x0, x1 = float(a[1]), float(a[0]), float(b[0])
        s = st.shot()
        glow = m.Line(p(x0, y), p(x0 + 0.1, y)).set_stroke(st.EDGE, width=s.sw(12.0), opacity=0.0)
        core = m.Line(p(x0, y), p(x0 + 0.1, y)).set_stroke(st.EDGE, width=s.sw(px), opacity=0.0)
        g = m.VGroup(glow, core)

        def update(grp: m.VGroup) -> None:
            v = shape.vertices()
            xs = []
            for i in range(len(v)):
                p0, p1 = v[i], v[(i + 1) % len(v)]
                if abs(p1[1] - p0[1]) < 1e-9:
                    continue
                if (p0[1] - y) * (p1[1] - y) <= 0:
                    t = (y - p0[1]) / (p1[1] - p0[1])
                    xs.append(p0[0] + t * (p1[0] - p0[0]))
            if len(xs) >= 2:
                lo, hi = max(min(xs), x0), min(max(xs), x1)
                if hi - lo > 1e-3:
                    for ln in grp.submobjects:
                        ln.put_start_and_end_on(p(lo, y), p(hi, y))
                    glow.set_stroke(opacity=0.22)
                    core.set_stroke(opacity=1.0)
                    return
            glow.set_stroke(opacity=0.0)
            core.set_stroke(opacity=0.0)

        g.add_updater(update)
        g.set_z_index(st.Z.OVER)
        return g

    # ── the house and the household (bible § 3.2, the night of the visit) ───────────────
    def build_house(self) -> world.SquareHouse:
        """The Square's house as § 15 left it: the Sons' and Grandsons' doors shut."""
        house = world.SquareHouse()
        for d in ("son_1", "son_2", "son_3", "son_4", "grandson_1", "grandson_2"):
            house.shut(d, run_time=0)
        return house

    @staticmethod
    def build_household(house: world.SquareHouse, keys: tuple[str, ...] | None = None
                        ) -> dict[str, fg.Figure]:
        """The household of "s16" as lite background figures (bible § 13.2): the Sons and
        Grandsons asleep in their rooms (eye 0.4), the servants at supper, the Page in the
        scullery, the Daughter in her room. Not the Square, not the Wife."""
        out: dict[str, fg.Figure] = {}
        for k, f in house.household("s16").items():
            if k in ("square", "wife") or (keys is not None and k not in keys):
                continue
            if k in ("scullion", "footman", "butler"):
                g = fg.make("servant", heading=f.heading, lite=True)
            elif k == "page":
                g = fg.make("page", heading=f.heading, lite=True)
            else:
                g = fg.character(k, heading=f.heading, lite=True)
            g.move_to(f.centroid())
            if k.startswith("son_") or k.startswith("grandson"):
                g.set_luster(1.0)
                g.set_eye(0.4)
            out[k] = g
        return out

    @staticmethod
    def study_walls() -> m.VMobject:
        """The study's four walls (spine, south wall, east wall, roof) as one closed path."""
        return st.polyline([H(0.0, 6.0), H(0.0, 2.0), H(2.30, 2.0), H(2.30, 4.328), H(0.0, 6.0)],
                           px=4.0, color=st.EDGE)


# ════════════════════════════════════════════════════════════════════════════════════════
class S16A(_S16, FlatScene):
    """¶ 0 to ¶ 19: the Stranger felt; the dialogue up to "all lying open" (s16.000–s16.041).

    The strip of s16.002 to s16.004 carries its brightness curve (`curve=True`, 392 px), so the
    study is framed 0.55 u lower than STUDY_ROOM for it (`STUDY_STRIP`): the Square's lowest
    corner and its glow stay above the curve's backing, through s16.003's flinch too (at 0.35 u
    the backing's edge cut the corner flat from 46 to 51 s). The study's south wall then rests
    on the backing's edge; framed lower still, the Wife's eye, in her apartment, came into the
    frame's bottom edge below the strip. The line s16.002 holds the frame still (`breath_held`),
    because its breath out carried the wall under the edge at 34 s and s16.003's breath home
    brought it back out at 52 s."""

    section = "s16"
    start_width = st.HOUSE
    start_center = (float(HOUSE_VIEW[0]), float(HOUSE_VIEW[1]))

    def construct(self) -> None:
        # ── the set: the house in the first minutes of the year 2000 ───────────────────
        house = self.build_house()
        glass = world.HourGlass(GL, size=0.6, top=0.0)
        household = self.build_household(house)
        wife = fg.character("wife", heading=72 * DEG, lite=True).move_to(WM)
        wife.set_luster(0.85)                                 # mortified, as § 15 left her
        square = fg.character("square", heading=ang(SP - SQ16)).move_to(SQ16)
        section = fg.character("sphere", heading=ang(SQ16 - SP)).move_to(SP)
        sons, daughter = household, household["daughter"]

        # ¶ 0  The card and its title line; then the house fades in from the ground.
        self.part_open()
        self.add(house, glass, *household.values(), wife, square, section)
        self.fade_in(0.6)
        self.beat(0.5)

        # ¶ 1  A figure that will not hold still; the fear of an Irregular.
        self.bed("bed_presence", carry=True, gain=BED_GAIN)
        self.line("s16.001",
                  wife.walk_to(house.room("wife_apartment"), turn=False, sway=None,
                               speed=fg.STROLL),
                  wife.luster_to(1.0),
                  m.AnimationGroup(self.zoom(st.ROOM, STUDY_STRIP, run_time=2.0),
                                   square.walk_to(NEAR, turn=False, end_heading=55.6 * DEG,
                                                  speed=0.026)),
                  square.eye_to(1.3),
                  cues=("retreating footsteps", "had died away",
                        "I began to approach the Stranger", "struck me dumb and motionless"))
        self.add_sound(sfx.glide(away=True),
                       time_offset=self.word_time("retreating footsteps") - float(self.time))

        strip = self.sight(square, world=[house, section], fog=FOG_STANDARD,
                           label="the Square's view", curve=True)
        # the circle's radius and brightness wander: size, then brightness, by turns
        wander = m.Succession(section.pass_to(0.20), section.luster_to(1.2, run_time=0.3),
                              section.pass_to(0.08), section.luster_to(0.9, run_time=0.3),
                              section.pass_to(0.28), section.luster_to(1.3, run_time=0.3),
                              section.pass_to(0.0), section.luster_to(1.0, run_time=0.3))
        again = m.Succession(section.pass_to(0.15), section.pass_to(0.04), section.pass_to(0.0))
        # The frame holds still through s16.002. Its breath out drifted the study 18 px down (at
        # 1080p) and s16.003's breath home brought it back, so the south wall, resting 6 px above
        # the backing's top edge, sank under the edge at 34 s and came back out at 52 s, its
        # three door-jamb ticks standing on the edge in between. `breath_held` keeps the breath's
        # alternation, so s16.003's breath home has nothing to undo and s16.004 and every later
        # line breathe as before.
        self.line("s16.002",
                  self.at_pace("s16.002", "Without the slightest symptoms of angularity",
                               strip.show(run_time=1.0)),
                  wander, again,
                  cues=("Without the slightest symptoms of angularity", "varied every instant",
                        "scarcely possible for any Figure"), breathe=False)
        self.breath_held()

        # his fear, drawn as fear: a dashed irregular Isosceles over the calm pearl circle
        flinch = NEAR - 0.08 * u(55.6 * DEG)
        h_fear = ang(flinch - SP)
        fear = fg.Irregular([p(0.737, -0.667), p(0.0, 0.15), p(0.0, -0.15)], front=0,
                            heading=h_fear).move_to(SP).hypothetical()
        self.line("s16.003",
                  self.at_pace("s16.003", "a burglar or cut-throat", square.luster_to(1.3),
                               square.walk_to(flinch, turn=False, speed=0.4)),
                  m.FadeIn(fear),
                  m.Wiggle(fear, scale_value=1.03),
                  m.AnimationGroup(square.luster_to(1.08),
                                   m.Succession(fear.walk_to(SP + 0.12 * u(h_fear), turn=False,
                                                             speed=0.5),
                                                dg.dissolve(fear, run_time=1.4))),
                  cues=("a burglar or cut-throat", "some monstrous Irregular Isosceles",
                        "feigning the voice of a Circle", "stab me with his acute angle"))

        # ¶ 2  No Fog: the curve flattens; then he feels him.
        self.line("s16.004",
                  strip.fog_to(FOG_CLEAR, run_time=1.0),
                  strip.indicate(color=st.STONE),
                  strip.indicate("line"),
                  cues=("the absence of Fog", "difficult for me to trust to Sight Recognition",
                        "the short distance at which I was standing"))

        ring = dg.rings(CONTACT, count=1, r0=0.02, r1=0.15, run_time=0.4, opacity=0.6,
                        shot=st.Shot(st.CLOSE))
        self.line("s16.005",
                  m.AnimationGroup(self.unsight(), self.zoom(st.CLOSE, STUDY_CLOSE, run_time=2.0)),
                  square.speak(),
                  m.AnimationGroup(square.walk_to(TOUCH, turn=False, end_heading=FACE_SP,
                                                  speed=0.5),
                                   m.Succession(m.Wait(0.5), ring)),
                  cues=("Desperate with fear", "You must permit me, Sir", "felt him"))
        self.line("s16.006", square.luster_to(0.95), cues=("My Wife was right",))

        # the rim alone under the lens (glow and edge, not his eye, which lies at the contact).
        # The lens samples each arc of a path six times; the section's circles have eight arcs,
        # so at zoom 8 the magnified rim showed a corner of 7.5 degrees: "not the trace of an
        # angle" under a lens that drew one. Each copy is subdivided into 128 arcs (0.5 degrees).
        rim_only = m.VGroup()
        for leaf in [*section[0].family_members_with_points(),
                     *section[1].family_members_with_points()]:
            smooth_leaf = leaf.copy()
            smooth_leaf.clear_updaters()
            smooth_leaf.insert_n_curves(120)
            rim_only.add(smooth_leaf)
        lens = dg.magnifier(rim_only, CONTACT, zoom=8.0, radius=0.5, at=H(2.80, 3.0))
        self.line("s16.007",
                  m.FadeIn(lens),
                  m.Indicate(lens.content, color=st.PEARL, scale_factor=1.0),
                  cues=("not the trace of an angle", "a more perfect Circle"))

        # the walk round him: the room fades away, the two figures on the bare ground
        room_set = [house, glass, sons["son_1"]]
        round_ = square.feel_round(section, run_time=5.5)
        motion = round_.animations[0] if getattr(round_, "animations", None) else None
        t0 = float(getattr(motion, "marks", {}).get("contact", 0.0)) if motion else 0.0
        a0 = ang(CONTACT - SP)
        trace = dg.DashedPath([(_arc_points(SP, R_SPHERE + 0.06, a0, a0 + 2 * np.pi), False)],
                              px=1.5, color=st.STONE, shot=st.Shot(6.4))
        start = self.predict("s16.008", "He remained motionless")
        back = self.predict("s16.008", "returning to it again")
        arrive = start + t0 + 5.5 - back
        self.line("s16.008",
                  m.AnimationGroup(self.zoom(6.4, SP, run_time=1.4),
                                   m.FadeOut(*room_set, run_time=0.8),
                                   m.FadeOut(lens, run_time=0.6),
                                   round_,
                                   m.Succession(m.Wait(t0), m.Create(trace, run_time=5.5,
                                                                     rate_func=_ramped))),
                  m.Succession(m.Wait(max(0.0, arrive - 0.3)),
                               self.flash(section.eye_point(), radius=0.08)),
                  cues=("He remained motionless", "returning to it again"))
        self.sting("feel", gain=-4, at=self.word_time("beginning from his eye"))

        self.line("s16.009",
                  m.AnimationGroup(self.zoom(st.CLOSE, STUDY_CLOSE, run_time=1.4),
                                   m.FadeIn(*room_set, run_time=0.8),
                                   m.FadeOut(trace, run_time=1.4)),
                  m.Indicate(section, color=st.PEARL, scale_factor=1.0),
                  cues=("Circular he was throughout", "a perfectly satisfactory Circle"))

        bows = m.Succession(*(square.luster_to(v, run_time=0.25)
                              for v in (0.85, 0.95, 0.85, 0.95, 0.85, 0.95)))
        self.line("s16.010",
                  square.walk_to(BACK, turn=False, speed=fg.STROLL),
                  bows,
                  cues=("Then followed a dialogue", "my profuse apologies"))
        self.line("s16.011",
                  square.look_to(luster=0.8, eye=0.7),
                  m.Indicate(square, color=st.GOLD, scale_factor=1.0),
                  m.Indicate(section, color=st.PEARL, scale_factor=1.0),
                  cues=("shame and humiliation", "I, a Square", "feeling a Circle"))
        ticks = m.Succession(*(section.luster_to(v, run_time=0.125)
                               for v in (1.15, 1.0, 1.15, 1.0, 1.15, 1.0)))
        self.line("s16.012", ticks, square.luster_to(1.0),
                  cues=("some impatience", "my introductory process"))

        # ¶ 3 to ¶ 7  The play begins: "From Space, from Space, Sir".
        lr = "screen_lr"  # labels: open ground in every study frame (bedroom, east of house)
        back5 = BACK + 0.05 * u(AWAY)
        self.line("s16.013", section.luster_to(1.2), cues=("felt me enough",),
                  speaker=section, label_at=lr)
        self.line("s16.014",
                  m.AnimationGroup(section.luster_to(1.0), square.walk_to(back5, turn=False)),
                  cues=("introduced to me yet",), speaker=section)
        flicker = m.Succession(square.luster_to(0.95, run_time=0.2),
                               square.luster_to(1.05, run_time=0.2),
                               square.luster_to(1.0, run_time=0.2))
        self.line("s16.015",
                  m.AnimationGroup(square.speak(), square.luster_to(0.9)),
                  flicker,
                  cues=("Most illustrious Sir", "surprise and nervousness"), label_at=lr)
        apt, c_sq, h_sq = house.room("wife_apartment"), square.centroid(), square.heading
        self.line("s16.016",
                  self.chain(square, (lambda: square.face(apt), c_sq, ang(apt - c_sq)),
                             (lambda: square.face(SP), c_sq, h_sq)),
                  cues=("especially not to my Wife",))
        self.line("s16.017", square.eye_to(1.1), cues=("whence his Visitor came",))
        self.line("s16.018",
                  m.Succession(section.luster_to(1.25), section.luster_to(1.0)),
                  cues=("From Space, from Space",), speaker=section, label_at=lr)
        # the two zooms begin with their lines' plays, held until their words (`line_held`),
        # so the labels fade in and out with them
        self.line_held("s16.019",
                       square.speak(),
                       self.zoom(st.ROOM, STUDY_ROOM, run_time=2.0),
                       cues=("Pardon me", "already in Space"), label_at=lr)
        self.line_held("s16.020",
                       self.zoom(st.CLOSE, STUDY_CLOSE, run_time=2.0),
                       section.luster_to(1.2),
                       cues=("Pooh", "Define Space"), speaker=section, label_at=lr)

        # ¶ 8 to ¶ 11  Two dimensions, four names; "Three Dimensions".
        q = back5
        ns_axis = st.dashed(q + p(0.0, -1.4), q + p(0.0, 2.6), px=1.5, color=st.STONE)
        ew_axis = st.dashed(q + p(-2.6, 0.0), q + p(3.4, 0.0), px=1.5, color=st.STONE)
        axes = m.VGroup(ns_axis, ew_axis)
        height_cap = st.text("height", 36, italic=True, color=st.STONE).move_to(H(0.40, 4.28))
        breadth_cap = st.text("breadth", 36, italic=True, color=st.STONE).move_to(H(2.80, 2.70))
        length_cap = st.text("length", 36, italic=True, color=st.STONE).move_to(H(1.42, 2.36))
        thick_cap = st.text("thickness", 36, italic=True, color=st.STONE).move_to(H(2.82, 2.90))
        rays = m.VGroup(*(st.polyline([q, q + v], px=3.0, color=st.EDGE)
                          for v in (p(0, 1.4), p(0, -0.75), p(2.9, 0), p(-2.5, 0))))
        # while the axes' captions stand, the labels take the lower left (the Hall's open
        # floor, script/s16.md's STUDY_CLOSE place): in the lower right a label stood under
        # "breadth" and "thickness" in the same italic, and read as a third caption
        ll_ = "screen_ll"
        self.line("s16.022",
                  square.speak(),
                  m.AnimationGroup(m.GrowFromCenter(ns_axis), m.GrowFromCenter(ew_axis),
                                   m.Write(height_cap), m.Write(breadth_cap)),
                  m.AnimationGroup(*(m.ShowPassingFlash(r, time_width=0.5) for r in rays)),
                  cues=("Space, my Lord", "height and breadth", "indefinitely prolonged"),
                  label_at=ll_)
        self.line("s16.023", axes.animate.set_stroke(opacity=0.4),
                  cues=("you do not even know",), speaker=section, label_at=ll_)
        self.line("s16.024",
                  m.Succession(self.pulse(ns_axis, px=3.0, run_time=0.5, color=st.EDGE),
                               self.pulse(ew_axis, px=3.0, run_time=0.5, color=st.EDGE)),
                  m.FadeIn(length_cap),
                  cues=("Two Dimensions only", "a Third"), speaker=section)
        self.line("s16.025",
                  m.AnimationGroup(square.speak(), square.luster_to(1.15)),
                  cues=("pleased to be merry",), label_at=ll_)
        caps = [height_cap, length_cap, breadth_cap, thick_cap]
        self.line("s16.026",
                  length_cap.animate.move_to(H(0.40, 4.07)),
                  m.Write(thick_cap),
                  m.Succession(m.AnimationGroup(self.pulse(ns_axis, px=3.0, run_time=0.5,
                                                           color=st.EDGE),
                                                self.pulse(ew_axis, px=3.0, run_time=0.5,
                                                           color=st.EDGE)),
                               m.LaggedStart(*(m.Indicate(c, color=st.EDGE, scale_factor=1.1,
                                                          run_time=0.6)
                                               for c in caps), lag_ratio=0.5)),
                  cues=("length and height", "breadth and thickness",
                        "Two Dimensions by four names"))
        self.line("s16.027",
                  m.AnimationGroup(m.FadeOut(axes, *caps),
                                   m.Succession(section.luster_to(1.3), section.luster_to(1.0))),
                  cues=("Three Dimensions",), speaker=section, label_at=ll_)

        # ¶ 12 to ¶ 15  "Up above and down below": the direction he cannot look in.
        cone = SightCone(square)
        self.line("s16.028",
                  square.speak(),
                  m.AnimationGroup(m.FadeIn(cone), square.turn_by(2 * np.pi)),
                  cues=("Would your Lordship indicate", "in what direction"), label_at=lr)
        self.line("s16.029", m.AnimationGroup(m.FadeOut(cone), section.luster_to(1.2)),
                  cues=("I came from it",), speaker=section, label_at=lr)

        room = st.Shot(st.ROOM)
        side = dg.side_view(width=3.2, eye=True, shot=room)
        side.shift(H(-3.90, 6.0) - side.line.get_center())
        up = dg.arrow(H(-4.40, 6.08), H(-4.40, 6.85), shot=room)
        down = dg.arrow(H(-4.40, 5.92), H(-4.40, 5.15), shot=room)
        eye_c = side.eye.get_center()
        eye_front = eye_c + p(-0.16, 0.0)
        sight = st.dashed(eye_front, eye_front + p(-1.15, 0.0), px=1.5, color=st.STONE,
                          shot=room)
        # s16.031: the plane goes on behind his eye; turned South he looks along it the other
        # way (the eye and its sight line mirror about the eye), never off the line
        plane_on = st.polyline([eye_c + p(0.22, 0.0), eye_c + p(1.45, 0.0)], px=1.5,
                               color=st.STONE, shot=room)

        def mirrored(run_time: float) -> m.Animation:
            return m.AnimationGroup(
                sight.animate(run_time=run_time).stretch(-1, 0, about_point=eye_c),
                side.eye.animate(run_time=run_time).stretch(-1, 0, about_point=eye_c))
        self.line("s16.030",
                  m.AnimationGroup(self.zoom(st.ROOM, STUDY_ROOM, run_time=2.0), m.FadeIn(side),
                                   m.GrowArrow(up), m.GrowArrow(down),
                                   self.quote("It is up above and down below.",
                                              at=H(2.0, 6.85), shot=room)),
                  cues=("up above and down below",), speaker=section)
        # a sting is never ducked; on a short line its rising arpeggio fills every block the
        # check measures (5.2 LU under the voice at its level, 14.7 at -11 dB)
        self.sting("st_higher", gain=-14, at=self.word_time("up above and down below"))

        # North, then South, quickly enough to end with the words (at 90 degrees a second the
        # half turn held the line 0.5 s); the inset follows the second turn
        fast = 2.0 * fg.TURN
        t_north = max(0.4, abs(NORTH - FACE_SP) / fast)
        t_south = max(0.4, np.pi / fast)
        self.line("s16.031",
                  square.speak(),
                  m.AnimationGroup(self.chain(square,
                                              (lambda: square.turn_to(NORTH, speed=fast), back5,
                                               NORTH),
                                              (lambda: square.turn_to(SOUTH, speed=fast), back5,
                                               SOUTH)),
                                   m.Succession(m.AnimationGroup(m.FadeIn(sight, run_time=0.3),
                                                                 m.FadeIn(plane_on, run_time=0.3),
                                                                 m.Wait(t_north)),
                                                mirrored(t_south))),
                  cues=("My Lord means seemingly", "Northward and Southward"), label_at=lr)
        t_back = max(0.4, abs(math.remainder(FACE_SP - SOUTH, 2 * np.pi)) / fg.TURN)
        self.line("s16.032",
                  m.AnimationGroup(section.luster_to(1.2), square.face(SP), mirrored(t_back)),
                  cues=("nothing of the kind",), speaker=section, label_at=lr)
        self.line("s16.033",
                  self.at_pace("s16.033", "a direction in which you cannot look",
                               m.Rotate(sight, -25 * DEG, about_point=eye_front,
                                        rate_func=m.there_and_back, run_time=1.2),
                               m.FadeOut(plane_on, run_time=0.5)),
                  m.Indicate(side.eye, color=st.EDGE, scale_factor=1.15),
                  cues=("a direction in which you cannot look", "no eye in your side"),
                  speaker=section, pause=0)
        self.beat(0.4, m.FadeOut(side, up, down, sight, run_time=0.4))

        # ¶ 16 to ¶ 18  "A perfect luminary"; an eye in his side; "Your Lordship jests".
        v = square.vertices()
        front, left_c, right_c = v[0], v[1], v[3]
        detail_c = (front + square.eye_point()) / 2
        self.shot(detail_c, st.DETAIL)
        # the right angle at his eye: the arc clear of the eye's halo (at 0.15 u it lay inside
        # it), and the two sides lit toward the corner in EYE (a GOLD flash on his gold-glowing
        # edge did not show)
        mark = dg.angle_mark(front, left_c, right_c, radius=0.26)
        sides2 = [st.polyline([a, front], px=9.0, color=st.EYE) for a in (left_c, right_c)]
        self.line("s16.034",
                  square.speak(),
                  square.eye_to(1.4),
                  m.AnimationGroup(m.Create(mark),
                                   *(m.ShowPassingFlash(s_, time_width=0.6) for s_ in sides2)),
                  cues=("Pardon me, my Lord", "a perfect luminary",
                        "the juncture of two of my sides"), label_at=lr)

        # cut back to the study: the plate in the west sky (the Square as a thin plate)
        self.remove(mark)
        self.shot(STUDY_ROOM, st.ROOM)
        square.set_eye(1.0)
        d = 0.9 * u(45 * DEG)
        fl, fr = H(-5.05, 5.55), H(-2.85, 5.55)
        plane = st.polyline([H(-5.60, 5.55), H(-2.10, 5.55)], px=1.5, color=st.STONE)
        rim = st.polyline([fl, fr, fr + d, fl + d, fl], px=2.0, color=st.EDGE)
        sliver = st.polyline([fl, fl + p(0, -0.06), fr + p(0, -0.06), fr, fr + d,
                              fr + d + p(0, -0.06), fr + p(0, -0.06)], px=1.5, color=st.STONE)
        face = m.Polygon(fl, fr, fr + d, fl + d).set_stroke(width=0, opacity=0)
        face.set_fill(st.EDGE, opacity=0.0)
        face_eye = dg.dashed_copy(dg.eye_glyph((fl + fr + d) / 2 + p(0.0, 0.03), facing=NORTH,
                                               size=0.3))
        plate = m.VGroup(face, plane, sliver, rim)
        self.add(plate)
        ins = square.inside(opacity=0.14, follow=False)
        self.line("s16.035",
                  m.Indicate(rim, color=st.EYE, scale_factor=1.0),
                  m.AnimationGroup(face.animate.set_fill(st.EDGE, 0.10), m.FadeIn(face_eye)),
                  m.Succession(m.FadeIn(ins, run_time=0.8), m.FadeOut(ins, run_time=0.8)),
                  face.animate(rate_func=m.there_and_back).set_fill(opacity=0.22),
                  cues=("not on your Perimeter", "but on your side",
                        "what you would probably call your inside",
                        "we in Spaceland should call it your side"),
                  speaker=section, label_at=lr, pause=0)
        self.beat(0.45, m.FadeOut(plate, face_eye, run_time=0.45))

        self.shot(STUDY_CLOSE, st.CLOSE)
        stomach = dg.dashed_copy(dg.eye_glyph(square.centroid(), facing=EAST, size=0.3))
        self.line("s16.036",
                  m.AnimationGroup(square.speak(), m.FadeIn(stomach)),
                  stomach.animate(rate_func=m.there_and_back, run_time=0.3).stretch(0.1, 1),
                  m.AnimationGroup(m.FadeOut(stomach, scale=0.5), square.luster_to(1.25)),
                  cues=("An eye in my inside", "An eye in my stomach", "Your Lordship jests"),
                  label_at=lr)

        # ¶ 19  "All lying open and exposed to my view."
        self.line("s16.039",
                  m.AnimationGroup(section.luster_to(1.35), square.luster_to(1.0)),
                  cues=("no jesting humor",), speaker=section, label_at=lr)
        self.line("s16.040",
                  section.luster_to(1.15),
                  self.zoom(st.ROOM, STUDY_ROOM, run_time=2.0),
                  cues=("the Land of Three Dimensions", "looked down upon your Plane"),
                  speaker=section)
        figs = [square, section, *(f for k, f in household.items() if k != "daughter")]
        insides = [f.inside(opacity=0.12, follow=False) for f in figs]
        self.line("s16.041",
                  self.zoom(st.HOUSE, HOUSE_VIEW, run_time=2.0),
                  m.ShowPassingFlash(self.study_walls(), time_width=0.4),
                  m.AnimationGroup(m.Indicate(house[0], color=st.EDGE, scale_factor=1.0),
                                   m.Indicate(house[1], color=st.EDGE, scale_factor=1.0)),
                  m.Indicate(house.cupboard, color=st.EDGE, scale_factor=1.0),
                  m.LaggedStart(*(m.FadeIn(i, run_time=0.8) for i in insides),
                                m.AnimationGroup(wife.luster_to(1.2), daughter.luster_to(1.2)),
                                lag_ratio=0.05),
                  cues=("From that position of advantage", "enclosed on four sides",
                        "your houses", "your very chests and safes", "your insides and stomachs"),
                  speaker=section)
        self.part_close()


# ════════════════════════════════════════════════════════════════════════════════════════
class S16B(_S16, FlatScene):
    """¶ 20 to ¶ 32: proof by report, the Plane, the stack of Circles, Lineland, the rising
    (s16.042–s16.080)."""

    section = "s16"
    start_width = 24.0
    start_center = (float(PLAN24[0]), float(PLAN24[1]))

    def construct(self) -> None:
        self.bed("bed_presence", carry=True, gain=BED_GAIN)
        house = self.build_house()
        glass = world.HourGlass(GL, size=0.6, top=0.0)
        household = self.build_household(house)
        wife = fg.character("wife", heading=72 * DEG, lite=True).move_to(
            house.room("wife_apartment"))
        square = fg.character("square", heading=FACE_SP).move_to(BACK)
        section = fg.character("sphere", heading=AWAY).move_to(SP)
        section.set_luster(1.15)
        people = [*household.values(), wife]
        study_set = [house, glass, *people, square, section]
        self.add(*study_set)
        self.part_open()
        strip = self.sight(square, world=[house, section, *people], fog=FOG_CLEAR,
                           label="the Square's view")
        self.beat(1.2, strip.show())
        ll_, lr = "screen_ll", "screen_lr"
        room = st.Shot(st.ROOM)

        # ¶ 20 to ¶ 22  The household reported: all open from above, walls from within.
        self.line("s16.042", square.speak(), cues=("Such assertions are easily made",),
                  label_at=ll_)
        self.line("s16.043", speaker=section, label_at=ll_)
        self.line("s16.044", section.luster_to(1.2), cues=("I mean to prove mine",),
                  speaker=section)
        sons = [household[f"son_{k}"] for k in range(1, 5)]
        son_rooms = [m.AnimationGroup(self.glint(s_),
                                      m.ShowPassingFlash(st.polyline(SON_ROOMS[i], px=3.0,
                                                                     color=st.EDGE),
                                                         time_width=0.5, run_time=1.0))
                     for i, s_ in enumerate(sons)]
        boy = fg.character("grandson", heading=225 * DEG).move_to(GS).hypothetical()
        route = [H(1.95, 2.95), H(2.30, 2.95), H(2.75, 2.95), H(3.625, 2.45), H(3.625, 1.30),
                 H(-1.55, -2.72)]
        gone = fg.Woman(heading=182 * DEG).move_to(WF).hypothetical()
        self.line("s16.045",
                  m.LaggedStart(*son_rooms, lag_ratio=0.3),
                  m.AnimationGroup(self.glint(household["grandson"]),
                                   self.glint(household["grandson2"])),
                  m.Succession(m.FadeIn(boy, run_time=0.3), boy.walk(route, speed=5.0),
                               m.FadeOut(boy, run_time=0.4)),
                  m.Succession(m.FadeIn(gone, run_time=0.4), m.Wait(0.4),
                               m.FadeOut(gone, run_time=1.2)),
                  cues=("your four Sons, the Pentagons, each in his apartment",
                        "your two Grandsons the Hexagons",
                        "your youngest Hexagon remain a while with you and then retire to his room",
                        "leaving you and your Wife alone"),
                  speaker=section)
        servants = [household[k] for k in ("scullion", "footman", "butler")]
        tally = dg.tally(3, at=H(1.6, -2.4))
        self.line("s16.046",
                  m.AnimationGroup(m.LaggedStart(*(self.glint(s_) for s_ in servants),
                                                 lag_ratio=0.3),
                                   m.FadeIn(tally)),
                  m.ShowPassingFlash(st.polyline(KITCHEN, px=3.0, color=st.EDGE), time_width=0.5,
                                     run_time=1.2),
                  self.glint(household["page"]),
                  cues=("three in number", "in the kitchen at supper",
                        "the little Page in the scullery"),
                  speaker=section)
        self.line("s16.047",
                  m.AnimationGroup(m.FadeOut(tally), self.zoom(st.ROOM, STUDY_ROOM, run_time=2.0)),
                  section.luster_to(1.1),
                  cues=("Then I came here", "how do you think I came"), speaker=section)

        # ¶ 23 to ¶ 25  Not through the roof; "any one in the neighborhood".
        self.line("s16.048",
                  m.AnimationGroup(square.speak(),
                                   m.Indicate(house[0], color=st.EDGE, scale_factor=1.0)),
                  cues=("Through the roof",), label_at=lr)
        roof = st.polyline([H(-5.71, 1.85), H(0.0, 6.0), H(5.71, 1.85)], px=5.0, color=st.EDGE)
        intruder = fg.Woman(heading=SOUTH).move_to(H(1.5, 6.45)).hypothetical()
        self.line("s16.049",
                  m.ShowPassingFlash(roof, time_width=0.3, run_time=1.5),
                  m.Succession(m.FadeIn(intruder, run_time=0.4),
                               intruder.walk_to(H(1.5, 5.44), turn=False, sway=None, speed=0.6),
                               m.Wait(0.3), m.FadeOut(intruder, run_time=0.6)),
                  cues=("recently repaired", "no aperture by which even a Woman could penetrate"),
                  speaker=section, label_at=lr)
        self.line("s16.051", section.luster_to(1.2), cues=("I come from Space",),
                  speaker=section)
        self.line("s16.052", section.luster_to(1.0), cues=("your children and household",),
                  speaker=section)

        # the street round the house, off the ROOM frame until the zoom, out of the strip
        town = world.TOWN.build((-574, 24, -530, 58), detail="plan",
                                skip=("square_house", "neighbor_house", "circle_house"))
        neighbor = world.TOWN.building("neighbor_house")
        circle_house = world.TOWN.building("circle_house")
        self.add(town, neighbor, circle_house)
        cv = circle_house.vertices()
        door = (cv[1] + cv[2]) / 2                         # its Men's door, in the West wall
        along = u(ang(H(5.71, 1.85) - H(3.53, -4.85)))     # up the Square's east wall
        # the neighborhood framed whole (both neighbors' houses: at STREET width the
        # Hexagon's house north lay almost wholly above the frame); the informants are drawn
        # a little larger to read at that width, and stroked for it (they come in after the
        # zoom has ended, so its restroke never reaches them before the line ends)
        street = st.Shot(STREET_W)
        spies, errands = [], []
        for i in range(3):
            start = door + p(0.55, 0.35 * (i - 1))
            a = H(4.95, -2.4) + 0.9 * i * along
            b = a + 0.6 * along
            spy = fg.Isosceles(16.0, side=1.1, heading=WEST).move_to(start).hypothetical()
            spy.restroke(street)
            h_out = ang(a - start)
            spies.append(spy)
            errands.append(m.Succession(
                m.FadeIn(spy, run_time=0.2),
                self.chain(spy,
                           (lambda s_=spy, q=a: s_.walk_to(q, speed=10.0), a, h_out),
                           (lambda s_=spy, q=b: s_.walk_to(q, turn=False, speed=1.0), b, h_out),
                           (lambda s_=spy, q=start: s_.walk_to(q, turn=False, speed=10.0),
                            start, h_out)),
                m.FadeOut(spy, run_time=0.3)))
        # the zoom begins with the play, held until its words (`line_held`): begun on its cue
        # it held the label at full until the play's end, where it vanished in one frame
        self.line_held("s16.053",
                       m.AnimationGroup(square.speak(), self.unsight()),
                       m.AnimationGroup(self.zoom(STREET_W, STREET_VIEW, run_time=2.4),
                                        m.Succession(m.Wait(2.45),
                                                     m.AnimationGroup(
                                                         self.pulse(neighbor, px=4.0,
                                                                    run_time=0.9, shot=street),
                                                         self.pulse(circle_house, px=4.0,
                                                                    run_time=0.9, shot=street)))),
                       m.LaggedStart(*errands, lag_ratio=0.12),
                       cues=("Your Lordship must be aware", "any one in the neighborhood",
                             "possessing your Lordship\u2019s ample means of obtaining "
                             "information"),
                       label_at=lr)

        # ¶ 26 to ¶ 28  "Now, Sir; listen to me": the Plane as a fluid; a Solid.
        self.remove(town, neighbor, circle_house)
        self.shot(STUDY_CLOSE, st.CLOSE)
        self.line("s16.054",
                  m.AnimationGroup(section.turn_by(120 * DEG), section.speak(rings=1)),
                  cues=("How shall I convince him",), label_at=lr)
        self.line("s16.055a",
                  m.AnimationGroup(section.speak(rings=1), section.luster_to(1.15)),
                  cues=("ocular demonstration",))
        self.line("s16.055b", section.face(square), cues=("Now, Sir",), speaker=section,
                  pause=0)
        self.to_ground_beat(1.2, wait=0.4)
        self.clear_shot()
        self.shot(PLATE, st.ROOM)

        side = dg.side_view(width=12.0, eye=True, fluid=True)
        side.shift(p(0.0, -0.6) - side.line.get_center())
        self.line("s16.056",
                  m.AnimationGroup(m.Create(side.line, run_time=1.5), m.FadeIn(side.eye)),
                  cues=("living on a Plane",))
        # five countrymen moving both ways and ending spread (0.76 u apart at least: the earlier
        # offsets left them in two pairs nearly touching)
        xs, dxs = [-4.6, -2.7, -0.9, 1.5, 3.5], [-0.6, 0.6, 0.6, -0.6, 0.6]
        dashes = [dg.segment(p(x - 0.22, -0.6), p(x + 0.22, -0.6), px=4.0,
                             color=st.GOLD if i == 3 else st.EDGE) for i, x in enumerate(xs)]
        x1, x4 = xs[1] + dxs[1], xs[4] + dxs[4]
        rise_ghost = dg.dashed_copy(dg.segment(p(x1 - 0.22, -0.6), p(x1 + 0.22, -0.6)))
        sink_ghost = dg.dashed_copy(dg.segment(p(x4 - 0.22, -0.6), p(x4 + 0.22, -0.6)))
        self.line("s16.057",
                  m.AnimationGroup(m.FadeIn(side.fluid), side.ripple()),
                  m.AnimationGroup(*(m.Succession(m.FadeIn(d_, run_time=0.3),
                                                  d_.animate(run_time=1.6).shift(p(dx, 0.0)))
                                     for d_, dx in zip(dashes, dxs))),
                  m.AnimationGroup(
                      m.Succession(m.FadeIn(rise_ghost, run_time=0.2),
                                   rise_ghost.animate(rate_func=m.there_and_back,
                                                      run_time=1.2).shift(p(0.0, 0.3)),
                                   m.FadeOut(rise_ghost, run_time=0.3)),
                      m.Succession(m.Wait(0.5), m.FadeIn(sink_ghost, run_time=0.2),
                                   sink_ghost.animate(rate_func=m.there_and_back,
                                                      run_time=1.2).shift(p(0.0, -0.3)),
                                   m.FadeOut(sink_ghost, run_time=0.3))),
                  cues=("the vast level surface of what I may call a fluid",
                        "you and your countrymen move about",
                        "without rising above it or falling below it"))
        sphere = dg.sphere_side(p(-3.0, -0.6), 1.8, plane_y=-0.6, slices=11)
        self.line("s16.058",
                  m.FadeOut(*dashes),
                  m.AnimationGroup(m.Create(sphere.outline, run_time=1.5),
                                   m.FadeIn(sphere.section)),
                  cues=("not a plane Figure", "but a Solid"))
        self.sting("st_higher", gain=-8, at=self.word_time("but a Solid"))

        dim = m.VGroup(st.polyline([p(-4.8, -2.78), p(-1.2, -2.78)], px=1.5, color=st.STONE),
                       st.polyline([p(-4.8, -2.66), p(-4.8, -2.90)], px=1.5, color=st.STONE),
                       st.polyline([p(-1.2, -2.66), p(-1.2, -2.90)], px=1.5, color=st.STONE))
        inches = dg.readout("13 inches", p(-3.0, -3.18))
        self.line("s16.059",
                  m.LaggedStart(*(m.Create(s_) for s_ in sphere.slices), lag_ratio=0.12),
                  self.flash(p(-3.0, -2.4), radius=0.15),
                  m.AnimationGroup(m.Create(dim), m.FadeIn(inches)),
                  m.LaggedStart(*(self.pulse(s_, px=3.0, color=st.EDGE)
                                  for s_ in sphere.slices), lag_ratio=0.15),
                  cues=("an infinite number of Circles", "from a Point",
                        "thirteen inches in diameter", "one placed on the top of the other"))

        # the cut: the sphere rises and comes back; its section shrinks and regrows on the line
        sphere.follow(-0.6)
        plan_c = p(4.7, 2.3)
        plan_circle = fg.Section(R=0.6).move_to(plan_c)
        plan_num = dg.readout("13 inches", plan_c + p(0.0, -0.95))
        reach = plan_c - 0.68 * u(ang(plan_c - p(-1.2, -0.6)))
        link = st.dashed(p(-1.2, -0.6), reach, px=1.5, color=st.STONE)
        self.line("s16.060",
                  m.Succession(sphere.rise(0.6, run_time=1.5), sphere.rise(-0.6, run_time=1.5)),
                  m.AnimationGroup(plan_circle.appear(), m.FadeIn(plan_num), m.Create(link)),
                  cues=("as I am now doing", "call a Circle"))
        sphere_cap = st.text("Sphere", 36, italic=True, color=st.STONE).move_to(p(-3.0, 1.55))
        gold = dg.segment(p(5.05, -0.6), p(5.5, -0.6), px=4.0, color=st.GOLD)
        self.line("s16.061",
                  m.AnimationGroup(m.Indicate(sphere.outline, color=st.PEARL, scale_factor=1.0),
                                   m.Write(sphere_cap)),
                  m.Succession(m.FadeIn(gold, run_time=0.3), self.pulse(gold, px=8.0,
                                                                         run_time=0.8)),
                  m.Succession(plan_circle.luster_to(1.6, run_time=0.4),
                               plan_circle.luster_to(1.0, run_time=0.6)),
                  cues=("For even a Sphere", "an inhabitant of Flatland",
                        "manifest himself as a Circle"), pause=0)
        self.to_ground_beat(1.2, wait=0.4)
        self.clear_shot()
        self.shot(PLATE, st.ROOM)

        # ¶ 29  The Lineland echo: a slice of the Square, a slice of the Sphere.
        # the split (screen units): Lineland's dream black on the left half, a hairline
        sw_, sh_ = 8.0 * 16 / 9, 8.0
        void = m.Rectangle(width=sw_ / 2, height=sh_).set_stroke(width=0, opacity=0)
        void.set_fill(st.LINE_VOID, opacity=0.0).move_to(p(-sw_ / 4, 0.0))
        void.set_z_index(st.Z.MAP - 5)
        hair = m.Line(p(0.0, -sh_ / 2), p(0.0, sh_ / 2)).set_stroke(
            st.STONE, width=cards.SCREEN.sw(1.5), opacity=0.0)
        self.add_to_screen(void, hair)

        def split_in(_: m.Mobject, a: float) -> None:
            void.set_fill(opacity=a)
            hair.set_stroke(opacity=0.4 * a)

        # added unseen; a procedure raises them from its cue: keyed tweens of the two (static
        # screen-layer members) in a play of pure tweens showed them at their end state in the
        # lead-in, half the frame black for 3 frames on the bare ground before they faded in
        split = m.UpdateFromAlphaFunc(m.VectorizedPoint(), split_in, run_time=0.5, remover=True)
        line_l = st.polyline([p(-6.5, -0.4), p(-0.4, -0.4)], px=1.2, color=st.STONE)
        line_l.set_stroke(opacity=0.55)
        lineland_lbl = st.text("Lineland", 36, italic=True, color=st.STONE)
        lineland_lbl.move_to(p(-6.5 + lineland_lbl.width / 2, -0.78))
        lineland_arrow = dg.arrow(p(-4.98, -0.80), p(-4.58, -0.80))
        king = ll.Linelander("king", x=-1.4, y=-0.4)
        king.scale(1.8)
        sq_l = fg.Regular(4, R=0.9, heading=np.pi / 4, glow="gold").move_to(p(-3.7, 0.65))
        line_r = st.polyline([p(0.4, -0.4), p(6.5, -0.4)], px=1.5, color=st.STONE)
        flat_lbl = st.text("Flatland", 36, italic=True, color=st.STONE)
        flat_lbl.move_to(p(0.6 + flat_lbl.width / 2, -0.78))
        sph_r = dg.sphere_side(p(3.4, 1.6), 0.9, plane_y=-0.4)
        self.line("s16.062",
                  m.AnimationGroup(split,
                                   m.Create(line_l, run_time=1.0), m.Create(line_r, run_time=1.0),
                                   king.appear(), m.FadeIn(sq_l), m.FadeIn(lineland_lbl),
                                   m.FadeIn(lineland_arrow), m.FadeIn(flat_lbl), m.FadeIn(sph_r)),
                  king.voice("bass"),
                  cues=("Do you not remember", "the phantasmal vision of Lineland"),
                  # still: the void and hairline (static screen-layer members) fade in by a
                  # procedure that sets their paint; a breath, a frame tween, would set it back
                  # every frame (and tweens of them begun while the frame breathed were left
                  # behind: the frame-high void poked out of the frame and widened the view)
                  breathe=False)
        cut_l = self.cut_mark(sq_l, p(-6.5, -0.4), p(-0.4, -0.4))
        self.add(cut_l)
        shown_l = fg.Regular(4, R=0.9, heading=np.pi / 4).move_to(p(-3.7, -0.4)).hypothetical()
        self.line("s16.063a",
                  sq_l.walk_to(p(-3.7, -0.4), turn=False, speed=0.5),
                  m.AnimationGroup(m.FadeOut(sq_l), m.FadeIn(shown_l)),
                  cues=("when you entered the realm of Lineland",
                        "not as a Square, but as a Line"))
        half = 0.9 / math.sqrt(2)
        lit_l = st.polyline([p(-3.7 - half, -0.4), p(-3.7 + half, -0.4)], px=7.0, color=st.EYE)
        self.line("s16.063b",
                  m.Succession(m.FadeIn(lit_l, run_time=0.3), m.FadeOut(lit_l, run_time=0.7)),
                  cues=("only a slice or section of you",))
        sph_r.follow(-0.4)
        dashed_r = dg.dashed_circle(p(3.4, -0.4), 0.9)
        lit_l2 = st.polyline([p(-3.7 - half, -0.4), p(-3.7 + half, -0.4)], px=7.0, color=st.EYE)
        lit_r = m.Ellipse(width=1.8, height=0.36).move_to(p(3.4, -0.4))
        lit_r.set_stroke(st.EYE, width=st.shot().sw(4.0)).set_fill(opacity=0)
        self.line("s16.064",
                  sph_r.rise(-2.0, run_time=2.0),
                  m.AnimationGroup(m.FadeOut(sph_r.outline), m.FadeIn(dashed_r)),
                  m.AnimationGroup(*(m.Succession(m.FadeIn(x_, run_time=0.3),
                                                  m.FadeOut(x_, run_time=0.7))
                                     for x_ in (lit_l2, lit_r))),
                  cues=("In precisely the same way", "a slice or section of me",
                        "which is what you call a Circle"), pause=0)

        # ¶ 30 and ¶ 31  The proof: he rises and vanishes; the voice from nowhere.
        self.beat(0.4)
        self.to_ground_beat(0.4)
        self.clear_shot()
        self.shot(STUDY_CLOSE, st.CLOSE)
        self.add(*study_set)
        square.set_eye(0.55)                              # incredulity (bible § 2.2)
        self.fade_in(0.4)
        self.line("s16.065", self.zoom(st.DETAIL, square.eye_point(), run_time=2.0),
                  cues=("The diminished brightness of your eye",), speaker=section)
        self.shot(STUDY_ROOM, st.ROOM)
        self.line("s16.066", section.luster_to(1.25), section.luster_to(1.0),
                  cues=("prepare to receive proof positive", "the truth of my assertions"),
                  speaker=section)

        side2 = dg.side_view(width=3.0, eye=True, shot=room)
        side2.shift(H(-3.95, 6.0) - side2.line.get_center())
        plane_y = float(side2.line.get_center()[1])
        small = dg.sphere_side(H(-4.55, 6.0), 0.5, plane_y=plane_y, shot=room)
        eye2 = side2.eye.get_center() + p(-0.16, 0.0)
        sight2 = st.dashed(eye2, eye2 + p(-1.0, 0.0), px=1.5, color=st.STONE, shot=room)
        inset = m.VGroup(side2, small)
        self.line("s16.067",
                  m.FadeIn(inset),
                  m.Succession(m.FadeIn(sight2, run_time=0.3),
                               m.Rotate(sight2, -25 * DEG, about_point=eye2,
                                        rate_func=m.there_and_back, run_time=1.2)),
                  cues=("more than one of my sections",
                        "no power to raise your eye out of the plane"), speaker=section)
        small.follow(plane_y)
        self.line("s16.068", small.rise(0.3, run_time=1.6, rate_func=m.there_and_back),
                  cues=("as I rise in Space",), speaker=section)
        strip2 = self.sight(square, world=[house, section], fog=FOG_CLEAR,
                            label="the Square's view")
        self.line("s16.069",
                  m.AnimationGroup(m.FadeOut(inset, sight2), strip2.show()),
                  section.pass_to(0.10, run_time=2.0),
                  cues=("See now, I will rise", "smaller and smaller"), speaker=section, pause=0)
        self.beat(1.5, section.pass_to(0.25, run_time=1.5))
        VANISH = 2.6    # from "he diminished" (2.79 s) to just past the line's end (5.30 s)
        self.line("s16.070",
                  square.eye_to(0.7),
                  section.pass_to(R_SPHERE, run_time=VANISH),
                  cues=("no \u201crising\u201d that I could see",
                        "he diminished and finally vanished"))
        h0 = 0.25
        self.add_sound(sfx.section(lambda t: h0 + (R_SPHERE - h0) * np.clip(np.asarray(t) / VANISH,
                                                                          0.0, 1.0),
                                   VANISH, radius=R_SPHERE),
                       time_offset=self.word_time("he diminished") - float(self.time))
        blinks = m.Succession(square.eye_to(0.0, run_time=0.1), square.eye_to(0.7, run_time=0.12),
                              m.Wait(0.2), square.eye_to(0.0, run_time=0.1),
                              square.eye_to(0.7, run_time=0.12))
        self.line("s16.071", self.at_pace("s16.071", "I winked once or twice", blinks),
                  cues=("I winked once or twice",))

        line_y = 5.6
        heart_line = st.polyline([H(-5.6, line_y), H(-2.6, line_y)], px=1.5, color=st.STONE)
        heart_sq = dg.segment(H(-4.45, line_y), H(-3.75, line_y), px=4.0, color=st.GOLD)
        plane_h = float(H(0.0, line_y)[1])
        heart_sph = dg.sphere_side(H(-4.1, line_y + 0.54), 0.5, plane_y=plane_h, shot=room)
        heart = m.VGroup(heart_line, heart_sq, heart_sph)
        held = square.inside(color=st.PEARL, opacity=0.08, follow=False)
        # the drift toward the Square rises 0.25 u as well, so the two-line quotation of
        # s16.073b has 0.37 u above it (at H(0.9, 3.6) its first line touched the frame's top)
        self.line("s16.073a",
                  self.ground.tint(st.PEARL, 1.0),
                  m.AnimationGroup(self.pan(H(0.9, 3.85), run_time=1.5), m.FadeIn(heart),
                                   m.FadeIn(held)),
                  cues=("from the depths of nowhere", "close to my heart it seemed"))
        # depth 0 (it sits under his voice): at its table level it measured 5.7 LU under him in
        # s16.075, at -13 dB still 14.7; -16 dB gives the 15 LU of check_mix with a margin
        self.bed("unseen", layer="unseen", gain=-16, fade=0.5)
        self.line("s16.073b",
                  self.quote("Am I quite gone? Are you convinced now?", at=H(1.6, 6.85),
                             width=6.0, lines=["Am I quite gone?", "Are you convinced now?"],
                             shot=room),
                  cues=("Am I quite gone",))
        heart_sph.follow(plane_h)
        self.line("s16.075",
                  heart_sph.rise(-0.15, run_time=1.5),
                  m.AnimationGroup(m.FadeOut(heart), m.FadeOut(held)),
                  cues=("gradually return to Flatland", "larger and larger"), pause=0)
        self.bed_stop("unseen", fade=1.5)
        self.to_ground_beat(1.2, also=(self.ground.untint(run_time=0.8), self.unsight()))
        self.clear_shot()
        self.shot(PLATE, st.ROOM)

        # ¶ 32  The narrator's aside: the p. 79 figure as a frozen plate.
        y0 = -0.9
        solid = [(-5.5, -2.8), (-0.76, 1.16), (3.877, 4.923), (5.53, 6.12)]
        dashed = [(-6.3, -5.5), (-2.8, -0.76), (1.16, 3.877), (4.923, 5.53)]
        pieces = sorted([(a, b, False) for a, b in solid] + [(a, b, True) for a, b in dashed])
        plate_line = m.VGroup(*(st.dashed(p(a, y0), p(b, y0), px=1.5, color=st.STONE) if dsh
                                else st.polyline([p(a, y0), p(b, y0)], px=1.5, color=st.STONE)
                                for a, b, dsh in pieces))
        lbl_land = st.text("Lineland", 36, italic=True, color=st.STONE)
        lbl_land.move_to(p(-6.3 + lbl_land.width / 2, -2.55))
        arr_land = dg.arrow(p(-4.75, -2.57), p(-4.15, -2.57))
        land = m.VGroup(lbl_land, arr_land)
        s1 = dg.sphere_side(p(-4.15, y0), 1.35, plane_y=y0, section_color=st.STONE)
        s2 = dg.sphere_side(p(0.20, -0.18), 1.20, plane_y=y0, section_color=st.STONE)
        s3 = dg.sphere_side(p(4.40, 0.18), 1.20, plane_y=y0, section_color=st.STONE, ratio=0.076)
        lab1 = dg.arc_label("The Sphere with his Section at full Size", p(-4.15, y0), 2.25,
                            start=172 * DEG, end=8 * DEG)
        lab2 = dg.arc_label("The Sphere rising", p(0.20, -0.18), 1.5,
                            start=145 * DEG, end=35 * DEG)
        lab3 = dg.arc_label("The Sphere on the point of vanishing", p(4.40, 0.18), 1.6,
                            start=198 * DEG, end=-17 * DEG)
        n2 = dg.letter("(2)", p(0.20, 1.95))
        n3 = dg.letter("(3)", p(4.40, 2.42))
        eye_p = dg.eye_glyph(p(6.30, y0), facing=np.pi, size=0.35)
        my_eye = st.text("My eye", 36, italic=True, color=st.STONE)
        my_eye.move_to(p(6.5 - my_eye.width / 2, -1.32))
        bars = [st.polyline([p(a, -3.2), p(b, -3.2)], px=4.0, color=st.EDGE)
                for a, b in ((-5.5, -2.8), (-0.76, 1.16), (3.877, 4.923))]
        self.line("s16.076",
                  m.AnimationGroup(m.Create(plate_line, run_time=2.0), m.Write(land)),
                  m.AnimationGroup(m.Create(s1.outline), m.Create(s1.section), m.Write(lab1),
                                   run_time=2.0),
                  cues=("Every reader in Spaceland",
                        "the language of truth and even of simplicity"))
        self.line("s16.077",
                  m.AnimationGroup(m.FadeIn(eye_p), m.Write(my_eye)),
                  self.pan(p(0.12, 0.08), run_time=2.4),
                  cues=("But to me", "by no means a simple matter"))
        self.line("s16.078a",
                  m.LaggedStart(m.Create(s2.outline), m.Create(s2.section),
                                m.Write(m.VGroup(lab2, n2)), m.Create(s3.outline),
                                m.Create(s3.section), m.Write(m.VGroup(lab3, n3)),
                                lag_ratio=0.2, run_time=2.5),
                  m.LaggedStart(*(m.Indicate(c, color=st.EDGE, scale_factor=1.0)
                                  for c in (s1.outline, s2.outline, s3.outline)), lag_ratio=0.4),
                  cues=("The rough diagram given above", "the three positions indicated there"))
        self.line("s16.078b",
                  m.AnimationGroup(m.Indicate(s1.section, color=st.PEARL, scale_factor=1.0),
                                   m.Create(bars[0])),
                  m.AnimationGroup(m.Indicate(s2.section, color=st.PEARL, scale_factor=1.0),
                                   m.Create(bars[1])),
                  m.AnimationGroup(m.Indicate(s3.section, color=st.PEARL, scale_factor=1.0),
                                   m.Create(bars[2])),
                  self.pulse(bars[2], px=8.0, run_time=0.8, color=st.EYE),
                  cues=("at first of full size", "then small", "at last very small indeed",
                        "approaching to a Point"))
        strokes = m.VGroup(s1.outline, s1.section, s2.outline, s2.section, s3.outline,
                           s3.section, arr_land)
        letters = m.VGroup(lab1, lab2, lab3, n2, n3, lbl_land, my_eye)
        self.line("s16.079",
                  m.AnimationGroup(*(b.animate.set_stroke(st.EYE, width=st.shot().sw(5.0))
                                     for b in bars)),
                  m.AnimationGroup(strokes.animate.set_stroke(opacity=0.12),
                                   letters.animate.set_fill(opacity=0.12)),
                  cues=("I saw the facts before me", "the causes were as dark as ever"))

        # back in the study: he has reappeared
        self.clear_shot()
        self.shot(STUDY_ROOM, st.ROOM)
        section.at(R_SPHERE)
        self.add(*study_set)
        strip3 = self.sight(square, world=[house, section], fog=FOG_CLEAR,
                            label="the Square's view")
        self.line("s16.080",
                  strip3.show(),
                  section.pass_to(0.0, run_time=2.5),
                  square.eye_to(0.55),
                  cues=("smaller and vanished", "he had now reappeared",
                        "rapidly making himself larger"), pause=0)
        self.sting("arrive", at=self.word_time("reappeared"))
        self.beat(2.0, self.unsight())
        self.part_close()


# ════════════════════════════════════════════════════════════════════════════════════════
def _hatch(x0: float, y0: float, x1: float, y1: float, *, step: float = 0.22) -> m.VMobject:
    """Diagonal hatching (45°) clipped to a box, one path."""
    h = m.VMobject()
    for c in np.arange(x0 - y1, x1 - y0, step):        # the lines y = x − c
        lo, hi = max(x0, y0 + c), min(x1, y1 + c)
        if hi - lo > 0.02:
            h.start_new_path(p(lo, lo - c))
            h.add_line_to(p(hi, hi - c))
    h.set_stroke(st.STONE, width=st.shot().sw(1.5), opacity=0.3).set_fill(opacity=0)
    return h


def _curl(a: np.ndarray, b: np.ndarray, *, angle: float = 0.6 * np.pi) -> m.VGroup:
    """A small curved `STONE` arrow from a to b, turning counterclockwise by `angle` (from a
    cell up to the cell above, it bulges to the right), with a filled tip at b (the ladder's
    "one Dimension behind")."""
    s = st.shot()
    arc = m.ArcBetweenPoints(a, b, angle=angle)
    arc.set_stroke(st.STONE, width=s.sw(1.5)).set_fill(opacity=0)
    pts = arc.points
    d = pts[-1] - pts[-2]
    d = d / max(1e-9, float(np.linalg.norm(d)))
    n = p(-d[1], d[0])
    size = 0.12
    tip = m.Polygon(b, b - d * size + n * size * 0.42, b - d * size - n * size * 0.42)
    tip.set_stroke(width=0, opacity=0).set_fill(st.STONE, opacity=1.0)
    return m.VGroup(arc, tip)


def _hidden(mob: m.Mobject, run_time: float = 0.5) -> m.Animation:
    """A keyed tween to nothing (not a remover): for a screen-layer member, taken out of the
    screen layer after its play (`remove_from_screen`)."""

    def hide(c: m.Mobject) -> m.Mobject:
        for x in c.family_members_with_points():
            x.set_stroke(opacity=0.0)
            x.set_fill(opacity=0.0)
        return c

    return m.Transform(mob, keys=(None, hide), run_time=run_time)


def _shown_later(mob: m.Mobject, run_time: float = 0.5) -> m.Animation:
    """Hide a mobject at once and return the tween that shows it again (for a screen-layer
    member that must come in on a cue: a `FadeIn` would first show it, then fade it up)."""
    leaves = mob.family_members_with_points()
    so = [float(np.max(np.asarray(x.stroke_rgbas)[:, 3])) if len(x.stroke_rgbas) else 0.0
          for x in leaves]
    fo = [float(np.max(np.asarray(x.fill_rgbas)[:, 3])) if len(x.fill_rgbas) else 0.0
          for x in leaves]
    for x in leaves:
        x.set_stroke(opacity=0.0)
        x.set_fill(opacity=0.0)

    def show(c: m.Mobject) -> m.Mobject:
        for x, s_, f_ in zip(c.family_members_with_points(), so, fo):
            x.set_stroke(opacity=s_)
            x.set_fill(opacity=f_)
        return c

    return m.Transform(mob, keys=(None, show), run_time=run_time)


_CHANNELS = ("stroke_rgbas", "background_stroke_rgbas", "fill_rgbas")


def _alphas(mob: m.Mobject) -> list[list[np.ndarray]]:
    """The opacities of a mobject's leaves in every channel (stroke, background stroke, fill:
    a luminous line's innermost glow band is its background stroke), for `_set_alphas`."""
    return [[np.array(getattr(x, c), float)[:, 3].copy() for c in _CHANNELS]
            for x in mob.family_members_with_points()]


def _set_alphas(mob: m.Mobject, alphas: list[list[np.ndarray]] | None) -> m.Mobject:
    """Give a mobject's leaves the opacities `_alphas` read from it (None: every opacity 0)."""
    for i, x in enumerate(mob.family_members_with_points()):
        for j, c in enumerate(_CHANNELS):
            rows = np.array(getattr(x, c), float)
            if not len(rows):
                continue
            if alphas is None:
                rows[:, 3] = 0.0
            elif len(alphas[i][j]):
                rows[:, 3] = np.resize(alphas[i][j], len(rows))
            setattr(x, c, rows)
    return mob


class S16C(_S16, FlatScene):
    """¶ 33 to ¶ 65: Analogy; the Cube counted; "Either thou or I must perish"
    (s16.081–s16.142)."""

    section = "s16"
    start_width = st.CLOSE
    start_center = (float(STUDY_CLOSE[0]), float(STUDY_CLOSE[1]))

    def construct(self) -> None:
        self.bed("bed_presence", carry=True, gain=BED_GAIN)
        house = self.build_house()
        glass = world.HourGlass(GL, size=0.6, top=0.0)
        son1 = self.build_household(house, keys=("son_1",))["son_1"]
        square = fg.character("square", heading=FACE_SP).move_to(BACK)
        square.set_eye(0.55)
        section = fg.character("sphere", heading=AWAY).move_to(SP)
        section.set_luster(1.1)
        study = [house, glass, son1, square, section]
        self.add(*study)
        self.part_open()
        self.beat(1.2, section.luster_to(1.0, run_time=1.2))       # the regrown circle settles
        ll_, lr = "screen_ll", "screen_lr"
        room = st.Shot(st.ROOM)

        # ¶ 33 and ¶ 34  A sigh; juggler or Enchanter; "the method of Analogy".
        self.line("s16.081",
                  m.Succession(section.luster_to(0.8, run_time=1.1),
                               section.luster_to(1.0, run_time=1.1)),
                  cues=("he heaved a deep sigh",))
        wary = BACK + 0.10 * u(AWAY)
        trick_c = H(1.95, 2.55)
        trick = dg.dashed_circle(trick_c, 0.18)
        jerked = [trick.copy().scale(k, about_point=trick_c) for k in (0.3, 1.0, 0.2)]
        jerks = m.Succession(m.FadeIn(trick, run_time=0.3), m.Wait(0.19),
                             m.Transform(trick, jerked[0], run_time=0.06), m.Wait(0.19),
                             m.Transform(trick, jerked[1], run_time=0.06), m.Wait(0.19),
                             m.Transform(trick, jerked[2], run_time=0.06))
        self.line("s16.082",
                  square.walk_to(wary, turn=False, speed=fg.STROLL),
                  self.at_pace("s16.082", "some extremely clever juggler", jerks),
                  m.AnimationGroup(m.FadeOut(trick), self.flash(trick_c, color=st.STONE,
                                                                radius=0.1)),
                  cues=("no Circle at all", "some extremely clever juggler",
                        "Enchanters and Magicians"))
        self.line("s16.083a", section.turn_by(110 * DEG), cues=("muttered to himself",))
        self.line("s16.083b",
                  section.speak(rings=1),
                  m.Succession(section.pass_to(0.12, run_time=0.3),
                               section.pass_to(0.0, run_time=0.3)),
                  cues=("One resource alone remains", "resort to action"))
        self.line("s16.084",
                  m.AnimationGroup(section.luster_to(1.15), section.face(square)),
                  cues=("the method of Analogy",))
        self.line("s16.085", square.eye_to(0.7), cues=("a still longer silence",), pause=0)
        self.to_ground_beat(1.0)
        self.clear_shot()
        self.shot(PLATE, st.ROOM)

        # ¶ 35 to ¶ 42  The luminous wake: Point, Line, Square (the Analogy plate).
        A, B, C, D = p(-2.8, -1.6), p(-0.4, -1.6), p(-0.4, 0.8), p(-2.8, 0.8)
        point = m.Dot(A, radius=0.055, color=st.EDGE)
        # the table 0.6 u under the compass (screen y 1.75 and up): its heads 0.3 u under the
        # compass's S read as the compass's caption
        rows_y = {"Point": 0.4, "Line": -0.35, "Square": -1.1, "Cube": -1.85}
        mid_y = ((rows_y["Point"] + rows_y["Line"]) / 2, (rows_y["Line"] + rows_y["Square"]) / 2)
        col_pts, col_sides = 5.15, 6.2
        head_y = 1.05
        head_pts = st.text("points", 30, smallcaps=True, color=st.STONE).move_to(
            p(col_pts, head_y))
        head_sides = st.text("sides", 30, smallcaps=True, color=st.STONE).move_to(
            p(col_sides, head_y))
        names = [st.text(n, 36, italic=True, color=st.STONE) for n in rows_y]
        for t, y in zip(names, rows_y.values()):
            t.move_to(p(3.2 + t.width / 2, y))
        table = m.VGroup(head_pts, head_sides, *names)
        pts_ = {n: dg.readout(v, p(col_pts, y))
                for (n, y), v in zip(rows_y.items(), ("1", "2", "4", "8"))}
        sides_ = {n: dg.readout(v, p(col_sides, y))
                  for (n, y), v in zip(rows_y.items(), ("0", "2", "4", "6"))}
        self.beat(1.5, m.FadeIn(point), m.FadeIn(table))

        compass = world.compass()
        compass_in = _shown_later(compass)
        self.add_to_screen(compass)
        wake_anim, swept1 = dg.sweep(point, p(0.0, 2.4), wakes=1, luminous=True, run_time=1.5)
        wake = swept1.wakes.submobjects[0]
        self.line("s16.086",
                  compass_in,
                  wake_anim,
                  m.Indicate(wake, color=st.EYE, scale_factor=1.0),
                  cues=("Mr. Mathematician", "a Point moves Northward", "leaves a luminous wake"),
                  label_at=ll_, breathe=False)   # the compass (screen layer) fades by a tween
        self.line("s16.087", m.FadeOut(point), cues=("A straight Line",), label_at=ll_)
        self.line("s16.088",
                  m.AnimationGroup(*(dg.rings(q, count=1, r0=0.05, r1=0.32, run_time=0.9,
                                              opacity=0.6) for q in (A, D))),
                  cues=("how many extremities",), label_at=ll_)
        self.line("s16.089",
                  m.AnimationGroup(self.flash(A, radius=0.12), self.flash(D, radius=0.12),
                                   m.FadeIn(pts_["Line"], run_time=0.5)),
                  cues=("Two",), label_at=ll_)
        self.sting("ping2", at=self.word_time("Two", edge="end"))   # rings out of the word

        sweep_anim, swept2 = dg.sweep(wake, p(2.4, 0.0), wakes=7, luminous=True, fill=0.05,
                                      run_time=2.5)
        self.line("s16.090",
                  sweep_anim,
                  m.LaggedStart(*(m.Indicate(w, color=st.EYE, scale_factor=1.0)
                                  for w in swept2.wakes), lag_ratio=0.15),
                  cues=("moving parallel to itself, East and West", "the wake of a straight Line"),
                  label_at=ll_)
        sides4 = [st.polyline([a, b], px=3.0, color=st.EDGE) for a, b in ((A, B), (B, C), (C, D),
                                                                          (D, A))]
        border = m.VGroup(*sides4)
        self.line("s16.091", m.Create(border), cues=("the Figure thereby formed",))
        eq = dg.equal_marks([A, B, C, D], count=1)
        self.line("s16.092",
                  m.FadeIn(eq),
                  self.pulse(border, px=6.0, run_time=0.8),
                  cues=("a distance equal to the original straight Line", "What name, I say"))
        self.line("s16.093", m.FadeOut(*swept2.wakes, wake), cues=("A Square",), label_at=ll_)
        corners = [(A, B, D), (B, C, A), (C, D, B), (D, A, C)]
        angles = [dg.angle_mark(v, a, b, radius=0.25) for v, a, b in corners]
        self.line("s16.094",
                  m.LaggedStart(*(m.Indicate(s_, color=st.EYE, scale_factor=1.0) for s_ in sides4),
                                lag_ratio=0.25),
                  m.LaggedStart(*(m.Create(a_) for a_ in angles), lag_ratio=0.2),
                  cues=("how many sides", "how many Angles"), label_at=ll_)
        mids = [(A + B) / 2, (B + C) / 2, (C + D) / 2, (D + A) / 2]
        self.line("s16.096",
                  m.AnimationGroup(*(self.flash(q, radius=0.14) for q in mids),
                                   m.FadeIn(pts_["Square"])),
                  m.LaggedStart(*(m.Indicate(a_, color=st.EDGE, scale_factor=1.0, run_time=0.6)
                                  for a_ in angles), lag_ratio=0.25),
                  cues=("Four sides", "four angles"), label_at=ll_)
        self.sting("ping4", gain=-6, at=self.word_time("Four sides"))

        # ¶ 43 to ¶ 47  "No, not Northward; upward": the wrong motion, then a Line of its own.
        fancy = dg.dashed_copy(border)
        self.line("s16.097",
                  m.FadeOut(*angles, eq),
                  m.AnimationGroup(m.FadeIn(fancy, run_time=0.4),
                                   m.Wiggle(fancy, scale_value=1.02)),
                  cues=("conceive a Square in Flatland", "moving parallel to itself upward"),
                  label_at=ll_)
        self.line("s16.098", fancy.animate(run_time=0.9).shift(p(0.0, 2.4)),
                  cues=("Northward",), label_at=ll_)
        self.line("s16.100",
                  m.Indicate(fancy, color=st.EDGE, scale_factor=1.0),
                  m.Indicate(compass, color=st.EDGE, scale_factor=1.15),
                  m.FadeOut(fancy),
                  cues=("not Northward", "upward", "out of Flatland altogether"),
                  label_at=ll_, breathe=False)
        dots = m.VGroup(*(m.Dot(p(-2.8 + 0.6 * i, -1.6), radius=0.05, color=st.EDGE)
                          for i in range(5)))
        rings = m.VGroup(*(m.Circle(radius=0.09).move_to(p(-2.8 + 0.6 * i, 0.8))
                           .set_stroke(st.STONE, width=st.shot().sw(2.0)).set_fill(opacity=0)
                           for i in range(5)))
        hatch = _hatch(-2.8, -1.6, -0.4, 0.8)
        moving = m.VGroup(border, swept2.fill, dots)
        slide = moving.animate(run_time=2.4).shift(p(0.0, 2.4))
        # the dots hidden at once and shown on their cue: the slide brings `moving`, the dots
        # with it, into the scene at the play's start (a FadeIn first showed them at full for
        # 5 frames, then faded them up)
        dots_in = _shown_later(dots, run_time=1.0)
        self.line("s16.101",
                  m.AnimationGroup(dots_in, m.FadeIn(rings)),
                  m.AnimationGroup(slide,
                                   m.Succession(m.Wait(2.2),
                                                m.AnimationGroup(*(self.flash(r_.get_center(),
                                                                              color=st.STONE,
                                                                              radius=0.14)
                                                                   for r_ in rings))),
                                   m.FadeIn(hatch, run_time=2.4)),
                  cues=("If it moved Northward",
                        "move through the positions previously occupied by the Northern points"))
        self.line("s16.102",
                  m.AnimationGroup(moving.animate(run_time=1.0).shift(p(0.0, -2.4)),
                                   m.FadeOut(dots, run_time=1.0), m.FadeOut(rings, hatch),
                                   _hidden(compass)),
                  cues=("not my meaning",), breathe=False)
        self.remove_from_screen(compass)
        gold = fg.Regular(4, R=1.697, heading=np.pi / 4, glow="gold").move_to(p(-1.6, -0.4))
        self.line("s16.103",
                  self.at_pace("s16.103", "every Point in you",
                               self.pulse(border, px=6.0, run_time=0.7)),
                  m.AnimationGroup(m.FadeOut(border), m.FadeOut(swept2.fill), gold.appear()),
                  cues=("every Point in you", "for you are a Square"))

        # the base 0.5 u under the plan square (the morph carries it down): risen to the
        # Cube, the drawing's top then keeps 0.6 u under the Cube's two-line name (s16.120),
        # which it all but touched
        oblique = dg.oblique_sweep(2.4, center=p(-1.6, -0.9))
        morph = oblique.from_plan(gold)       # made now: the grid dots go to the plan square
        oblique._planned = 0.35

        # the drawing takes over from the gold Square by a cross-fade, then climbs: introduced
        # whole, its doubled saturated-gold base and the nine rings popped in at once over the
        # morphed Square's thin edge. Base, top, trails, and rings are hidden here; the
        # introducer shows them at height 0 while the gold fades (both linear, 0.3 s of the
        # 2.0), then the climb keeps the eased course it had (0.35 × smooth). Two tweens, not
        # one with a middle key: ManimGX aligns a key only with the mobject, and the dashed
        # hidden edge has 16 points at height 0 and 152 at 0.35
        def lit(o: dg.ObliqueSweep) -> tuple[m.Mobject, ...]:
            return (o.base, o.top, o.trails, o.rings)

        lit_alphas = [_alphas(x) for x in lit(oblique)]
        for x in lit(oblique):
            _set_alphas(x, None)

        def shown(o: dg.ObliqueSweep) -> dg.ObliqueSweep:
            for x, a_ in zip(lit(o), lit_alphas, strict=True):
                _set_alphas(x, a_)
            return o

        fade = 0.15                           # the cross-fade's share: the gold's 0.3 s of 2.0
        s_f = float(m.smooth(fade))

        def climb_rate(u: float) -> float:
            return (float(m.smooth(fade + (1.0 - fade) * u)) - s_f) / (1.0 - s_f)

        rise_in = m.Succession(
            m.Transform(oblique, keys=(None, shown), run_time=2.0 * fade, rate_func=m.linear,
                        introducer=True),
            oblique.animate(lambda o: o.set_h(0.35), run_time=2.0 * (1.0 - fade),
                            rate_func=climb_rate))
        self.line("s16.104",
                  m.FadeIn(oblique.dots),
                  morph,
                  m.AnimationGroup(m.FadeOut(gold, run_time=0.3, rate_func=m.linear), rise_in),
                  cues=("what you call your inside", "pass upwards through Space",
                        "no Point shall pass through the position previously occupied by any "
                        "other Point"))
        self.line("s16.105",
                  m.Succession(oblique.sweep(0.5, run_time=1.2),
                               m.LaggedStart(*(m.Indicate(t, color=st.EYE, scale_factor=1.0,
                                                          run_time=0.6)
                                               for t in oblique.trails), lag_ratio=0.1)),
                  cues=("a straight Line of its own",))
        self.line("s16.106", pause=0)
        plate = [oblique, table, pts_["Line"], pts_["Square"]]
        self.beat(0.4)
        self.to_ground_beat(0.4)

        # ¶ 48 to ¶ 50  The Square's impatience; "not as being a Figure, but as a Solid".
        self.clear_shot()
        self.shot(STUDY_CLOSE, st.CLOSE)
        square.move_to(wary)
        self.add(*study)
        self.fade_in(0.4)
        shove = section.hypothetical()
        self.line("s16.107",
                  square.luster_to(1.3),
                  self.at_pace("s16.107", "a strong temptation to rush blindly at my Visitor",
                               square.walk_to(BACK + 0.12 * u(TOWARD), turn=False,
                                              speed=fg.HURRY)),
                  m.Succession(m.FadeIn(shove, run_time=0.2),
                               m.AnimationGroup(shove.walk_to(SP + 1.3 * u(TOWARD), turn=False,
                                                              speed=2.0),
                                                m.FadeOut(shove, run_time=0.8))),
                  m.AnimationGroup(square.luster_to(1.0), square.walk_to(BACK, turn=False)),
                  cues=("Restraining my impatience",
                        "a strong temptation to rush blindly at my Visitor",
                        "precipitate him into Space", "I replied"))
        self.line("s16.108",
                  m.AnimationGroup(square.speak(), square.eye_to(0.8)),
                  square.luster_to(0.95),
                  cues=("And what may be the nature", "the word \u2018upward\u2019"))
        self.line("s16.109")
        solid = dg.dashed_copy(dg.oblique_cube(side=0.42, cards=0)).move_to(H(2.80, 3.05))
        # hidden at once and shown on its cue (the word before the thing): a flicker does not
        # introduce its mobject, which joined the scene at the play's start, 9.5 s early
        solid_in = _shown_later(solid, run_time=0.05)
        self.line("s16.110",
                  section.luster_to(1.15),
                  m.Succession(solid_in, dg.flicker(solid, None, rate=4.0, run_time=1.0),
                               m.FadeOut(solid, run_time=0.5)),
                  cues=("plain and simple", "but as a Solid"), speaker=section, label_at=lr)
        self.line("s16.112", section.luster_to(1.0), cues=("describe it to you",),
                  speaker=section)
        self.line("s16.113",
                  m.Succession(section.turn_by(-30 * DEG), section.turn_by(30 * DEG)),
                  cues=("not I, but Analogy",), speaker=section, pause=0)
        self.beat(0.3)
        self.to_ground_beat(0.4)
        self.clear_shot()
        self.shot(PLATE, st.ROOM)
        self.add(*plate)
        self.fade_in(0.3)

        # ¶ 51 to ¶ 56  Terminal Points: 1, 2, 4, 8; the Cube named.
        cells_y = (1.9, 0.8, -0.3, -1.4)
        lx = -6.2
        cells = [st.polyline([p(lx - 0.35, y - 0.35), p(lx + 0.35, y - 0.35), p(lx + 0.35, y + 0.35),
                              p(lx - 0.35, y + 0.35), p(lx - 0.35, y - 0.35)], px=1.5, color=st.STONE)
                 for y in cells_y]
        for c_ in cells:
            c_.set_stroke(opacity=0.5)
        dot1 = m.Dot(p(lx, cells_y[0]), radius=0.045, color=st.EDGE)
        self.line("s16.114",
                  m.AnimationGroup(m.FadeIn(*cells), m.FadeIn(dot1),
                                   m.Indicate(names[0], color=st.EDGE, scale_factor=1.15)),
                  m.FadeIn(pts_["Point"]),
                  cues=("a single Point", "only one terminal Point"))
        dot2 = m.Dot(p(lx, cells_y[1] - 0.3), radius=0.045, color=st.EDGE)
        l2_anim, l2 = dg.sweep(dot2, p(0.0, 0.6), wakes=1, luminous=True, run_time=0.8)
        e2 = (p(lx, cells_y[1] - 0.3), p(lx, cells_y[1] + 0.3))
        self.line("s16.115",
                  m.Succession(m.FadeIn(dot2, run_time=0.2), l2_anim),
                  m.AnimationGroup(*(self.flash(q, radius=0.09) for q in e2),
                                   m.Indicate(pts_["Line"], color=st.EYE, scale_factor=1.2)),
                  cues=("One Point produces a Line", "two terminal Points"))
        y3 = cells_y[2]
        bar3 = st.polyline([p(lx - 0.3, y3 - 0.3), p(lx - 0.3, y3 + 0.3)], px=3.0, color=st.EDGE)
        s3_anim, s3 = dg.sweep(bar3, p(0.6, 0.0), wakes=4, luminous=True, fill=0.05, run_time=0.8)
        c3 = [p(lx - 0.3, y3 - 0.3), p(lx + 0.3, y3 - 0.3), p(lx + 0.3, y3 + 0.3),
              p(lx - 0.3, y3 + 0.3)]
        sq3 = m.VGroup(*(st.polyline([c3[i], c3[(i + 1) % 4]], px=3.0, color=st.EDGE)
                         for i in range(4)))
        self.line("s16.116",
                  m.Succession(m.FadeIn(bar3, run_time=0.2), s3_anim,
                               m.AnimationGroup(m.FadeIn(sq3, run_time=0.3),
                                                m.FadeOut(*s3.wakes, run_time=0.3))),
                  m.AnimationGroup(*(self.flash(q, radius=0.09) for q in c3),
                                   m.Indicate(pts_["Square"], color=st.EYE, scale_factor=1.2)),
                  cues=("One Line produces a Square", "four terminal Points"))
        x2 = [st.text("\u00d72", 36, italic=True, color=st.STONE).move_to(p(4.62, y))
              for y in mid_y]
        empty_box = dg.dashed_copy(m.Square(side_length=0.5).move_to(p(col_pts, rows_y["Cube"])))
        self.line("s16.117",
                  m.LaggedStart(*(m.Indicate(pts_[n], color=st.EYE, scale_factor=1.2)
                                  for n in ("Point", "Line", "Square")), lag_ratio=0.35),
                  m.FadeIn(*x2),
                  m.Succession(m.FadeIn(empty_box, run_time=0.3), m.Wait(0.5),
                               m.FadeOut(empty_box, run_time=0.5)),
                  cues=("1, 2, 4", "Geometrical Progression", "What is the next number"))
        cube_sweep = oblique.sweep(1.0, run_time=0.9)
        # the eight terminal Points as EYE dots large enough to pop over his gold corners
        # (the library's 3 px dots were lost in their glow)
        verts = oblique.vertices()
        for v in verts:
            v.scale(2.0).set_color(st.EYE)
        mini = dg.oblique_cube(side=0.38, cards=0, color=st.EDGE).move_to(p(lx - 0.02, cells_y[3]))
        # "Eight." is a one-word line: everything lands within 0.3 s of the word (it held 0.55 s)
        self.line("s16.119",
                  m.AnimationGroup(cube_sweep,
                                   m.Succession(m.Wait(0.4),
                                                m.LaggedStart(*(m.FadeIn(v, scale=0.5,
                                                                         run_time=0.3)
                                                                for v in verts), lag_ratio=0.12)),
                                   m.FadeIn(pts_["Cube"], run_time=0.5),
                                   m.FadeIn(mini, run_time=0.5)),
                  cues=("Eight",), label_at=ll_)
        self.sting("ping8", at=self.word_time("Eight", edge="end"))
        long_word = "Something-which-you-do-not-as-yet-know-a-name-for-but-which-we-call-a-Cube"
        rows = ["Something-which-you-do-not-as-yet-know-", "a-name-for-but-which-we-call-a-Cube"]
        # centered in the band between the risen Cube (top 1.92 u) and the frame's top
        cube_name = cards.quotation(" ".join(rows), lines=rows, shot=room).move_to(p(0.0, 3.0))
        self.line("s16.120",
                  m.Write(cube_name),
                  m.AnimationGroup(*(self.flash(v.get_center(), radius=0.12) for v in verts)),
                  cues=(long_word, "eight terminal Points"), label_at=ll_)

        # ¶ 57 to ¶ 64  Sides: 0, 2, 4, 6; "six of your insides".
        edges = oblique.edges().set_stroke(st.EDGE, opacity=0.8)
        edges2 = oblique.edges().set_stroke(st.EDGE, opacity=0.9)
        self.line("s16.123",
                  m.AnimationGroup(m.FadeOut(cube_name),
                                   m.Succession(m.FadeIn(edges, run_time=0.5),
                                                m.FadeOut(edges, run_time=0.8))),
                  m.LaggedStart(*(m.Indicate(v, color=st.EYE, scale_factor=1.6, run_time=0.6)
                                  for v in verts), lag_ratio=0.1),
                  cues=("has this Creature sides", "terminal Points"), label_at=ll_)
        self.line("s16.124", m.Indicate(head_sides, color=st.EDGE, scale_factor=1.15),
                  cues=("according to Analogy",), label_at=ll_)
        faces = oblique.faces()
        for f_ in faces:
            f_.set_stroke(opacity=0.0).set_fill(st.EDGE, opacity=0.0)
        self.add(*faces)
        front = faces[0]
        rim = oblique.faces()[0].set_stroke(st.EDGE, width=st.shot().sw(4.0), opacity=1.0)
        self.line("s16.125",
                  m.Succession(m.FadeIn(edges2, run_time=0.4), m.FadeOut(edges2, run_time=0.7)),
                  front.animate.set_fill(st.EDGE, 0.10),
                  m.ShowPassingFlash(rim, time_width=0.5, run_time=1.2),
                  cues=("not what you call sides", "what we call sides",
                        "You would call them solids"))
        self.line("s16.127",
                  m.Indicate(oblique.base, color=st.EYE, scale_factor=1.0),
                  m.LaggedStart(*(m.Indicate(t, color=st.EYE, scale_factor=1.0)
                                  for t in oblique.trails), lag_ratio=0.1),
                  front.animate.set_fill(opacity=0.0),
                  cues=("the motion of my inside", "an \u201cupward\u201d direction",
                        "whom you call a Cube"), label_at=ll_)
        self.line("s16.128",
                  m.LaggedStart(*(m.Indicate(c_, color=st.EDGE, scale_factor=1.0)
                                  for c_ in cells), lag_ratio=0.2),
                  cues=("How can you ask",), label_at=ll_)
        curls = [_curl(p(lx + 0.40, cells_y[k] + 0.05), p(lx + 0.40, cells_y[k - 1] - 0.05),
                       angle=0.8 * np.pi) for k in (1, 2, 3)]
        self.line("s16.130",
                  m.LaggedStart(*(m.Create(c_) for c_ in curls), lag_ratio=0.3),
                  cues=("one Dimension behind the thing",))
        cell0 = dg.dashed_copy(cells[0].copy().shift(p(0.0, 1.1)))
        cell0_in = _shown_later(cell0, run_time=0.05)   # on its cue, as s16.110's Cube
        self.line("s16.131",
                  m.Succession(cell0_in, dg.flicker(cell0, None, rate=4.0, run_time=1.0),
                               m.FadeOut(cell0, run_time=0.4)),
                  m.FadeIn(sides_["Point"]),
                  cues=("no Dimension behind a Point", "a Point has 0 sides"))
        plus2 = [st.text("+2", 36, italic=True, color=st.STONE).move_to(p(5.68, y))
                 for y in mid_y]
        sq3_flash = [st.polyline([c3[i], c3[(i + 1) % 4]], px=5.0, color=st.EYE) for i in range(4)]
        self.line("s16.132",
                  m.AnimationGroup(*(self.flash(q, radius=0.09) for q in e2),
                                   m.FadeIn(sides_["Line"])),
                  m.AnimationGroup(m.LaggedStart(*(m.ShowPassingFlash(f_, time_width=0.6,
                                                                      run_time=0.6)
                                                   for f_ in sq3_flash), lag_ratio=0.25),
                                   m.FadeIn(sides_["Square"])),
                  m.LaggedStart(*(m.Indicate(sides_[n], color=st.EYE, scale_factor=1.2)
                                  for n in ("Point", "Line", "Square")), lag_ratio=0.35),
                  m.FadeIn(*plus2),
                  cues=("has 2 sides", "a Square has 4 sides", "0, 2, 4", "what Progression"))
        self.line("s16.133",
                  m.AnimationGroup(*(m.Indicate(t, color=st.EDGE, scale_factor=1.15)
                                     for t in plus2)),
                  cues=("Arithmetical",), label_at=ll_)
        empty_box2 = dg.dashed_copy(m.Square(side_length=0.5).move_to(p(col_sides,
                                                                         rows_y["Cube"])))
        self.line("s16.134",
                  m.Succession(m.FadeIn(empty_box2, run_time=0.3), m.Wait(0.4),
                               m.FadeOut(empty_box2, run_time=0.5)),
                  cues=("the next number",), label_at=ll_)
        order = [faces[i] for i in (4, 5, 0, 1, 2, 3)]   # bottom, top, front, back, left, right
        self.line("s16.135",
                  m.AnimationGroup(m.LaggedStart(*(f_.animate(rate_func=m.there_and_back,
                                                              run_time=0.3)
                                                   .set_fill(st.EDGE, 0.12) for f_ in order),
                                                 lag_ratio=0.35),
                                   m.FadeIn(sides_["Cube"], run_time=0.5)),
                  cues=("Six",), label_at=ll_)   # within the one word (it held 0.3 s)
        self.sting("ping6", at=self.word_time("Six", edge="end"))
        numbers = [*pts_.values(), *sides_.values()]
        self.line("s16.136",
                  m.AnimationGroup(*(m.Indicate(n_, color=st.EYE, scale_factor=1.15)
                                     for n_ in numbers)),
                  cues=("answered your own question",), label_at=ll_)
        t139 = self.predict("s16.139")
        self.line("s16.138",
                  m.AnimationGroup(*(f_.animate.set_fill(st.EDGE, 0.06) for f_ in faces)),
                  m.Succession(*(f_.animate(rate_func=m.there_and_back, run_time=0.25)
                                 .set_fill(st.GOLD, 0.15) for f_ in order)),
                  cues=("bounded by six sides", "six of your insides"))
        # the bed 2 dB down from just before "You see it all now, eh?" to the end of the part
        # (the silence on "perish"): with the one-word lines no longer held, a louder stretch of
        # the carried loop fell under that quiet line, 14.0 LU under the voice (check_mix: 15)
        self.bed_gain("music", -2.0, ramp=1.5, at=t139 - 2.0)
        self.line("s16.139", pause=0)
        self.to_ground_beat(0.4)
        self.clear_shot()
        self.shot(STUDY_CLOSE, st.CLOSE)
        self.add(*study)
        self.fade_in(0.4)

        # ¶ 65  "Monster ... Either thou or I must perish": the charge, cut on impact.
        self.line("s16.140",
                  m.AnimationGroup(square.speak(), square.look_to(luster=1.4, eye=1.4)),
                  square.face(SP),
                  square.walk_to(BACK + 0.12 * u(AWAY), turn=False),
                  cues=("Monster", "juggler, enchanter, dream, or devil",
                        "no more will I endure thy mockeries"))
        self.line("s16.141",
                  square.luster_to(1.45),
                  square.luster_to(1.5, run_time=0.2),
                  cues=("Either thou or I", "perish"))
        self.silence(fade=0.1, at=self.word_time("perish", edge="end"))
        charge = self.span("s16.142", "precipitated myself upon him")
        self.line("s16.142",
                  m.Succession(m.Wait(max(0.0, charge - 0.36)),
                               square.walk_to(TOUCH, turn=False, speed=1.3)),
                  cues=("precipitated myself upon him",), pause=0)
        self.sting("whoosh", at=self.word_time("precipitated"))
        self.clear_shot()                                 # the cut on impact: the bare ground
        self.beat(3.0)
        self.part_close()
