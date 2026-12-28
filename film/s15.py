"""§ 15, Concerning a Stranger from Spaceland.

script/s15.md, two parts, both `FlatScene`s (the camera never tilts in § 15):

- `S15A` (s15.000 to s15.022): the card; Lineland's Line opening into the Square's house on the
  last night of 1999, rain from the North; sitting shown as luster (the footnotes); the household
  retiring room by room; the flashback: the lesson in Sight Recognition in the Hall (the
  Grandson's view with its brightness curve), nine Squares making one in the study, 3² = 9, the
  inside the boy cannot see, Point, Line, and Square, the square that can only drag across
  itself, the empty place labeled 3³; "Go to bed".
- `S15B` (s15.023a to s15.052): back to the present; the glass turned Northward, "The boy is a
  fool", and the sudden silence; the Presence and the Wife's defense; the Square's view searching
  the room; the Voice from nowhere (the ground's pearl tint, its words in the top band); the
  apparition, a circle that will not keep its size (the strip's curve against a Woman seen
  sideways); the Wife's imagined ventilator; the introduction by feeling, no angles; "many
  Circles in one" for the audience; the Wife retires; the last sands; "2000".

Draft:  python tools/draft.py S15A   (and S15B)
Mix:    python tools/check_mix.py S15A
"""

from __future__ import annotations

import math

import numpy as np
import manimgx as m

from flatland import cards
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_STANDARD
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180

# ── places (script/s15.md, Conventions; house units from the house's center) ──────────────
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


# the fixed marks of the study (script/s15.md, checked there against the walls)
SQ = H(0.60, 2.60)                    # the Square, heading 45°
WF = H(1.70, 2.60)                    # the Wife in the present, heading 182°
WF0 = H(1.60, 2.30)                   # the Wife in the flashback, heading 180°
GL = H(0.21, 3.60)                    # the half-hour glass
SP = H(1.45, 3.80)                    # the Stranger's spot (§ 15, § 16)
UA = u(86.8 * DEG)                    # the Wife's approach axis, from the study's door to SP
WA = H(1.364, 2.243)                  # drawn back, front point 0.55 u from the rim
W5 = H(1.391, 2.743)                  # 0.05 u short of the rim
WC = H(1.394, 2.793)                  # front point on the rim (h 0.30)
WR = H(1.361, 2.193)                  # recoiled 0.6 u
WR2 = H(1.350, 1.994)                 # 0.2 u more, in the doorway
WS = H(1.358, 2.143)                  # a step forward from WR2
WO = H(1.308, 1.245)                  # backed out into the Hall
GS = H(1.65, 3.85)                    # the Grandson at the demonstration
# His heading there: 230°, not the script's 225°. From his eye at 225° the Square's north-west
# corner showed 0.6° past the tiles' edge, a bright speck beside the "one plain dim line" of
# s15.011b; at 230° the tiles hide the whole Square (207.8° to 251.4° against 209.0° to 249.7°).
GS_HEADING = 230 * DEG
TILES = H(1.15, 3.25)                 # the demonstration's center
INCH = 1.0 / 11.0                     # an inch: eleven to a unit (bible § 0)
R_SPHERE = 0.591

# shots (a NAME is the frame centered there at the width given)
HOUSE_VIEW = H(0.0, 0.0)              # st.HOUSE
STUDY_ROOM = H(1.10, 3.60)            # st.ROOM: the study, the top band above the apex
STUDY_CLOSE = H(1.00, 3.20)           # st.CLOSE
# The Grandson's view in the Hall carries its brightness curve (curve=True: plan action above
# the bottom 392 px, sight.CURVE_SAFE_PX), so the Hall is framed 0.95 u lower than the
# script's HALL_ROOM H(-0.40, -0.40): the boy (his lowest corner at house y -2.30) clears the
# curve's backing.
HALL = H(-0.40, -1.35)
# The demonstration (s15.011a to s15.021) is framed 1.95 u wide, not DETAIL's 1.6: the boy's
# view of it (s15.011b) must be at least 7.43 u wide, or `inspect` finds the strip's own label
# within 0.03 u (its fixed margin, in units) of the backing's edge, and a zoom between the two
# frames must stay within ×4 (bible § 8.2) with no cut inside the sentence (ruling 7).
DEMO_W = 1.95
STRIP_W = 7.6
STRIP_C = H(1.15, 3.20)
# S15B: the quotations of the top band need it 1.6 u tall and more with the breath (s15.034b,
# s15.043c, s15.047c), so those lines are framed 0.15 u higher than STUDY_ROOM; the Square's
# view with its curve (s15.037 to s15.043a) needs the study's action above the bottom 392 px,
# so it is framed lower (the plain strip of s15.029 to s15.036 fits STUDY_ROOM itself).
STUDY_Q = H(1.10, 3.75)
STUDY_CURVE = H(1.10, 3.15)
WIFE_CURVE = H(1.55, 2.85)            # s15.039: onto the Wife; her back end at WA clears the curve
QUOTE_Y = 6.82                        # house y of a quotation's center in the top band
MID_W = 8.0                           # s15.052: the frame the cut from the glass lands in
MID = H(1.10, 3.40)
# The mix (docs/sound.md § 7.1, tools/check_mix.py): `bed_presence` plays 4 dB under its table
# level, as § 16 plays it (S16A measured it 12.9 to 15 LU under the quieter lines).
BED_GAIN = -4.0
# `bed_home` plays at -4 dB, the cue sheet's -2 lowered by 2 dB: at -2 the music measured 14.6 LU
# under the voice in s15.019a and s15.021 (tools/check_mix.py asks 15); one gain in both parts,
# so the carried join keeps its level. The `st_higher` sting likewise plays 2 dB down.
HOME_GAIN = -4.0
HIGHER_GAIN = -2.0
# `unseen` (depth 0) at -16 dB, as § 16 and § 17 play it (ruling 3: the voice from nowhere sounds
# the same throughout); at its table level it measured 8.5 LU under the Voice.
UNSEEN_GAIN = -16.0
# The midnight bell (`st_millennium`, sustained at full strength from 1.5 to 6 s after its hit)
# rings under s15.052, as the cue sheet asks; played as a one-shot on its own layer it is ducked
# 10 dB under that line (it measured 7.8 LU under the voice there), and rings at full strength in
# the pauses on either side.
BELL_DEPTH = 10.0


# ── the shared look of the readouts in the screen layer ────────────────────────────────────
SCREEN = cards.SCREEN
SCREEN_W, SCREEN_H = 8.0 * 16 / 9, 8.0
MARGIN = 0.6


def ul(mob: m.Mobject, dx: float = 0.0, dy: float = 0.0) -> m.Mobject:
    """Put a screen-layer mobject's upper left corner 0.6 u from the top left edges, moved
    right by dx and down by dy (screen units)."""
    target = np.array([-SCREEN_W / 2 + MARGIN + dx, SCREEN_H / 2 - MARGIN - dy, 0.0])
    mob.shift(target - mob.get_corner(m.UL))
    return mob


def lift_color(x: float, y: float, lift: float = 8.0) -> m.ManimColor:
    """The ground's lift at a point of the screen (screen units): bible § 1.5's formula, so a
    patch of it reads as the ground it lies on."""
    w = SCREEN_W
    r2 = (x / w) ** 2 + (y / w) ** 2
    g = np.array(m.ManimColor(st.GROUND).to_rgb()) * 255.0
    rgb = g + lift * math.exp(-r2 / (2 * 0.42 ** 2)) * np.array([1.0, 0.92, 0.78])
    return m.ManimColor(tuple(float(c) / 255.0 for c in rgb))


class _RainArea:
    """The rain's area, fixed and reaching above the roof's apex: with `area=None` the rain
    follows the frame, and at CLOSE inside the study the frame's top lies under the apex, so
    streaks re-entered at the area's top inside the house (`Rain._entries` checks only the
    dry patches' edges against the blockers, not the area's top) and fell through the study."""

    S15A = (float(HC[0]) - 11.8, float(HC[1]) - 7.0, float(HC[0]) + 11.8, float(HC[1]) + 8.4)
    S15B = (float(HC[0]) - 6.8, float(HC[1]) - 1.4, float(HC[0]) + 9.0, float(HC[1]) + 8.4)


def dagger_box() -> tuple[np.ndarray, np.ndarray]:
    """The footnote dagger's box in screen units, where `FlatMixin._dagger` puts it."""
    d = cards.dagger()
    d.shift([SCREEN_W / 2 - 0.5 - d.get_right()[0], SCREEN_H / 2 - 0.5 - d.get_top()[1], 0.0])
    return d.get_corner(m.DL), d.get_corner(m.UR)


def dry_patch(lo: np.ndarray, hi: np.ndarray, *, margin: float = 0.25,
              opacity: float = 0.95) -> m.Rectangle:
    """A patch of the ground (its lift's own color there) under screen-layer text, over the
    world's rain: the streaks fall behind the text, not through it. Screen units."""
    c = (np.asarray(lo, float) + np.asarray(hi, float)) / 2
    rect = m.Rectangle(width=float(hi[0] - lo[0]) + 2 * margin,
                       height=float(hi[1] - lo[1]) + 2 * margin)
    rect.move_to(p(float(c[0]), float(c[1]))).set_stroke(width=0)
    rect.set_fill(lift_color(float(c[0]), float(c[1])), opacity=opacity)
    rect.set_z_index(st.Z.OVER - 1)
    return rect


def _smooth(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def square_path(center: np.ndarray, side: float, angle: float = 0.0) -> list[np.ndarray]:
    """The corners of a square (closed: the first corner repeated), turned by `angle`."""
    h = side / 2
    pts = [p(-h, -h), p(h, -h), p(h, h), p(-h, h), p(-h, -h)]
    c, s = math.cos(angle), math.sin(angle)
    return [center + p(c * q[0] - s * q[1], s * q[0] + c * q[1]) for q in pts]


def near_edge(eye: np.ndarray, center: np.ndarray, half: float) -> np.ndarray:
    """Where the line from `eye` to the center of an axis-aligned square (half-side `half`)
    first meets the square's outline: the near edge a sight line stops at."""
    d = np.asarray(center, float) - np.asarray(eye, float)
    best = 1.0
    for k in (0, 1):
        if abs(d[k]) < 1e-12:
            continue
        for side in (-half, half):
            t = (center[k] + side - eye[k]) / d[k]
            other = eye[1 - k] + t * d[1 - k]
            if 0.0 <= t < best and abs(other - center[1 - k]) <= half + 1e-9:
                best = t
    return np.asarray(eye, float) + best * d


def ellipse_points(center: np.ndarray, a: float, b: float, n: int = 64) -> np.ndarray:
    t = np.linspace(0.0, 2 * np.pi, n + 1)
    return np.column_stack([center[0] + a * np.cos(t), center[1] + b * np.sin(t), np.zeros(n + 1)])


class _S15:
    """Helpers shared by the two parts (scene code, docs/library.md § 19)."""

    # ── timing ──────────────────────────────────────────────────────────────────────────
    def span(self, lid: str, phrase: str) -> float:
        """How long a phrase of the next line takes to say."""
        return self.predict(lid, phrase, edge="end") - self.predict(lid, phrase)

    def at_pace(self, lid: str, phrase: str, *anims: m.Animation) -> m.Animation:
        """The animations on a cue at their own pace: a cue stretches its animation to its
        words; a wait as long as the words keeps a quick move quick."""
        return m.AnimationGroup(*anims, m.Wait(self.span(lid, phrase)))

    @staticmethod
    def call(fn) -> m.Animation:
        """An instant: `fn()` once, when the animation begins (as `Rain.end` does)."""
        done: list[bool] = []
        tracker = m.ValueTracker(0.0)

        def act(mob: m.Mobject, alpha: float) -> None:
            if not done:
                done.append(True)
                fn()

        return m.UpdateFromAlphaFunc(tracker, act, run_time=0.05)

    # ── fades through the bare ground ───────────────────────────────────────────────────
    def to_ground(self, run_time: float = 0.45) -> m.Animation:
        """The picture fading to the bare ground (the library's veil of the ground)."""
        veil = self._ground_veil(0.0)
        return veil.animate(run_time=run_time).set_opacity(1.0)

    def from_ground(self, run_time: float = 0.5) -> tuple[m.Mobject, m.Animation]:
        """A veil of the bare ground over the new set, and its fade (give the fade to the
        line's first cue; take the veil away after the line).

        The veil is the ground with its lift, made as the library's `_ground_veil` makes it, but
        it is a live member of the screen layer, faded by a procedure on its opacity. As a
        static member tweened on a cue of a breathing line, it was taken over from the frame's
        drift (ManimGX's takeover rule, docs/library.md § 6) and stayed where the drift had
        found it, so the full-frame veil poked out of the drifting frame and widened the view.
        In the final render this left a band of bare background along the right and bottom
        edges through s15.009, and the whole picture jumped back as the veil left before
        s15.010. The scene carries the live layer with the frame step by step, and no tween
        acts on the veil."""
        veil = world.Ground(lift=self._lift_value())
        veil.set_z_index(self._veil_z())
        veil.set_opacity(1.0)
        self.add_to_screen(veil, live=True)

        def fade(_: m.Mobject, a: float) -> None:
            veil.set_opacity(1.0 - float(a))

        return veil, m.UpdateFromAlphaFunc(m.VectorizedPoint(), fade, run_time=run_time,
                                           rate_func=m.smooth, remover=True)

    def ground_patch(self, lo: np.ndarray, hi: np.ndarray) -> m.Rectangle:
        """`dry_patch` (screen units) laid on the ground for the frame as it is now: it rides
        the frame with the ground, and the library's corner logic does not see it."""
        patch = dry_patch(lo, hi)
        k, c = self._screen_k(), self._frame_center()
        patch.scale(k, about_point=m.ORIGIN).shift(np.array([c[0], c[1], 0.0]))
        self.ground.add(patch)
        return patch

    # ── chained motions of one figure ───────────────────────────────────────────────────
    @staticmethod
    def _pose(fig: fg.Figure, c: np.ndarray, h: float) -> None:
        fig.rotate(h - fig.heading, about_point=fig.centroid())
        fig.move_to(c)

    def chain(self, fig: fg.Figure, *legs) -> m.Animation:
        """Motions of one figure in a `Succession`, each planned from where the one before it
        ends. A figure's motion fixes its run time when it is written, from the figure as it
        stands then (`figures._Motion`), so each leg is (make, end center, end heading): the
        figure is put at each end in turn while the next leg is written, then back."""
        c0, h0 = fig.centroid().copy(), float(fig.heading)
        anims = []
        for make, c, h in legs:
            anims.append(make())
            self._pose(fig, c, h)
        self._pose(fig, c0, h0)
        return m.Succession(*anims)

    # ── small marks ─────────────────────────────────────────────────────────────────────
    @staticmethod
    def flash(point: np.ndarray, *, color=st.EDGE, radius: float = 0.1, run_time: float = 0.6,
              shot: st.Shot | None = None) -> m.Animation:
        """`m.Flash` with its lines at 2 px for the shot it is seen in."""
        s = st.shot() if shot is None else shot
        return m.Flash(point, color=color, flash_radius=radius, line_length=0.8 * radius,
                       line_stroke_width=s.sw(2.0), run_time=run_time)

    @staticmethod
    def pulse(mob: m.Mobject, *, px: float = 3.0, run_time: float = 0.6, color=st.EDGE,
              shot: st.Shot | None = None) -> m.Animation:
        """A stroke that swells and brightens and settles (there and back)."""
        w = (st.shot() if shot is None else shot).sw(px)
        return mob.animate(rate_func=m.there_and_back, run_time=run_time).set_stroke(
            color, width=w, opacity=1.0)

    @staticmethod
    def shiver(fig: fg.Figure, k_end: float = 1.08) -> m.Animation:
        """The chilling breath as luster (VR 8): 1.15, 0.95, 1.10, 0.98, then `k_end`."""
        return m.Succession(*(fig.luster_to(k, run_time=0.3)
                              for k in (1.15, 0.95, 1.10, 0.98, k_end)))

    @staticmethod
    def stone_path(points, *, px: float = 1.5, color=st.STONE,
                   shot: st.Shot | None = None) -> m.VMobject:
        g = st.polyline(list(points), px=px, color=color, shot=shot)
        g.set_z_index(st.Z.OVER)
        return g

    @staticmethod
    def dashed_poly(points, *, closed: bool = True, color=st.STONE, opacity: float = 1.0,
                    shot: st.Shot | None = None) -> dg.DashedPath:
        pts = np.asarray([np.asarray(q, float) for q in points])
        d = dg.DashedPath([(pts, closed)], color=color, opacity=opacity, shot=shot)
        d.set_z_index(st.Z.OVER)
        return d

    # ── the house and the household (bible § 3.2) ───────────────────────────────────────
    @staticmethod
    def household(house: world.SquareHouse, *, asleep: bool) -> dict[str, fg.Figure]:
        """The household of the night ("s16"), not the Square or the Wife: the Sons and the
        elder Grandson lite in their rooms, the younger Grandson in his (full: S15A looks at
        him close), the servants at supper, the Page in his corner, the Daughter in hers."""
        out: dict[str, fg.Figure] = {}
        for k, f in house.household("s16").items():
            if k in ("square", "wife"):
                continue
            if k in ("scullion", "footman", "butler"):
                g = fg.make("servant", heading=f.heading, lite=True)
            elif k == "page":
                g = fg.make("page", heading=f.heading, lite=True)
            elif k == "grandson":
                g = fg.character(k, heading=f.heading)
            else:
                g = fg.character(k, heading=f.heading, lite=True)
            g.move_to(f.centroid())
            if k.startswith("son_") or k == "grandson2":
                g.set_luster(1.0 if asleep else 1.08)
                g.set_eye(0.4 if asleep else 1.0)
            if k == "grandson":  # already abed (lying), his eye dim (VR 3, VR 15)
                g.set_luster(1.0)
                g.set_eye(0.4 if asleep else 0.6)
            out[k] = g
        return out


# ════════════════════════════════════════════════════════════════════════════════════════
class S15A(_S15, FlatScene):
    """¶ 0 to ¶ 10: the house at nightfall, the lesson, 3³, "Go to bed" (s15.000–s15.022)."""

    section = "s15"
    start_width = st.HOUSE
    start_center = (float(HOUSE_VIEW[0]), float(HOUSE_VIEW[1]))

    def construct(self) -> None:
        self.card_and_line()
        self.the_house()                  # ¶ 1, ¶ 2
        self.sitting()                    # the footnotes
        self.retiring()                   # ¶ 5
        self.brilliant_boy()              # ¶ 6 (s15.008)
        self.lesson()                     # ¶ 6, the Hall (s15.009, s15.010)
        self.nine_squares()               # ¶ 7
        self.point_line_square()          # ¶ 8
        self.something_else()             # ¶ 9
        self.go_to_bed()                  # ¶ 10
        self.part_close()

    # ¶ 0  The card; Lineland's Line draws itself from the center (bible § 6.1).
    def card_and_line(self) -> None:
        self.part_open()                                   # card_stranger, the title read
        house_shot = st.Shot(st.HOUSE)
        self.dream_line = m.Line(H(-11.2, 0.0), H(11.2, 0.0))
        self.dream_line.set_stroke(st.STONE, width=house_shot.sw(1.2), opacity=0.55)
        self.dream_line.set_z_index(st.Z.OVER)
        self.beat(0.8, m.GrowFromCenter(self.dream_line, run_time=0.8))

    # ¶ 1, ¶ 2  From dreams to facts: the house draws itself; the last day of 1999; the rain.
    def the_house(self) -> None:
        house = world.SquareHouse()
        glass = world.HourGlass(GL, size=0.6, top=0.33)
        square = fg.character("square", heading=45 * DEG).move_to(SQ)
        square.set_luster(1.08)
        wife = fg.character("wife", heading=182 * DEG).move_to(WF)
        wife.set_luster(1.08)
        family = self.household(house, asleep=False)
        self.house, self.glass, self.square, self.wife, self.family = (house, glass, square,
                                                                        wife, family)
        everyone = [square, wife, *(family[f"son_{k}"] for k in range(1, 5)), family["grandson2"],
                    family["grandson"], family["daughter"], family["scullion"],
                    family["footman"], family["butler"], family["page"]]
        line = self.dream_line
        glow = line.animate(rate_func=m.there_and_back, run_time=1.0).set_stroke(
            st.EDGE, width=st.Shot(st.HOUSE).sw(3.0), opacity=1.0)
        build = m.AnimationGroup(
            m.FadeOut(line, run_time=0.8),
            m.Create(house, lag_ratio=0.1, run_time=2.5),
            m.Succession(m.Wait(0.9), m.FadeIn(glass, run_time=0.8)),
            m.Succession(m.Wait(0.5), m.LaggedStart(*(f.appear() for f in everyone),
                                                     lag_ratio=0.08)))
        # the roof's two heavier sides drawn last (the script): `Create` draws the family in
        # order and the roof is the house's first part, so it goes to the end for this line
        # only (nothing reads the parts by index while it plays) and comes back after it
        parts = list(house.submobjects)
        house.submobjects = parts[1:] + parts[:1]
        self.line("s15.001", glow, build, cues=("From dreams", "facts"), pause=0)
        house.submobjects = parts

        # the year in the screen layer's top left (bible § 7.2: a readout, 42, EDGE)
        year = ul(dg.readout("1999", p(0, 0), size=42, shot=SCREEN))
        year.set_fill(opacity=0.0)
        # a patch of dry ground under it, for s15.003: the rain comes in on "pattering of the
        # rain" and the year goes only on "announced nightfall", so the first streaks would
        # fall through the readout (as S15B's year readouts, laid out in screen units here,
        # before the scene places them)
        year_dry = dry_patch(year.get_corner(m.DL), year.get_corner(m.UR))
        self.add_to_screen(year)
        sons = [family[f"son_{k}"] for k in range(1, 5)] + [family["grandson2"]]
        turns = m.LaggedStart(*(self.chain(f, (lambda f=f, a=a: f.turn_by(a), f.centroid(),
                                                f.heading + a),
                                           (lambda f=f, a=a: f.turn_by(-a), f.centroid(),
                                            f.heading))
                                for f, a in zip(sons, (14 * DEG, -12 * DEG, 10 * DEG, -15 * DEG,
                                                       12 * DEG))), lag_ratio=0.2)
        self.line("s15.002", turns, year.animate(run_time=0.8).set_fill(opacity=1.0),
                  cues=("last day", "1999th"))

        # the rain (bible § 3.4), started before the line and brought in on its words
        rain = world.Rain(blockers=[house], area=_RainArea.S15A)
        rain.start()
        self.rain = rain
        self.bed("rain_far", fade=4, carry=True)
        self.bed("bed_home", gain=HOME_GAIN, fade=4, carry=True)
        self.add_to_screen(year_dry)          # the ground's own color: unseen until it rains
        self.line("s15.003",
                  m.FadeIn(rain, run_time=1.0),
                  m.AnimationGroup(year.animate(run_time=0.6).set_fill(opacity=0.0),
                                   year_dry.animate(run_time=0.6).set_fill(opacity=0.0)),
                  self.zoom(st.ROOM, STUDY_ROOM, run_time=2.0),
                  m.Indicate(glass, color=st.STONE, scale_factor=1.15),
                  cues=("pattering of the rain", "announced nightfall",
                        "sitting in the company of my wife", "the coming Millennium"))
        self.remove_from_screen(year, year_dry)

    # The footnotes: sitting, without feet; posture as luster; a thousand other subjects.
    def sitting(self) -> None:
        square, wife = self.square, self.wife
        close = st.Shot(st.CLOSE)
        ghost = square.hypothetical()
        ghost.restroke(close)
        shear = m.Succession(
            m.FadeIn(ghost, run_time=0.3),
            m.ApplyMatrix(np.array([[1.0, 0.35, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]), ghost,
                          about_point=SQ, rate_func=m.there_and_back, run_time=1.2),
            m.FadeOut(ghost, run_time=0.4))
        creep = self.chain(square,
                           (lambda: square.walk_to(SQ + 0.2 * m.UP, turn=False, speed=0.25),
                            SQ + 0.2 * m.UP, square.heading),
                           (lambda: square.walk_to(SQ, turn=False, speed=0.25), SQ,
                            square.heading))
        # the flounder: a flat fish, imagined (dashed, no glow), both eyes on its upper side
        fc = H(1.60, 3.10)
        body = self.dashed_poly(ellipse_points(fc, 0.275, 0.125), shot=close)
        tail = self.dashed_poly([fc + p(0.26, 0.0), fc + p(0.40, 0.08), fc + p(0.40, -0.08),
                                 fc + p(0.26, 0.0)], shot=close)
        eyes = m.VGroup(*(m.Dot(fc + q, radius=0.016).set_fill(st.STONE, opacity=1.0)
                          .set_stroke(width=0) for q in (p(-0.17, 0.05), p(-0.10, 0.07))))
        flounder = m.VGroup(body, tail, eyes)
        flounder.set_z_index(st.Z.OVER)
        # the footnotes' dagger sits in the top right corner, open sky where the rain falls:
        # a patch of dry ground under it while the three footnotes are read (a child of the
        # ground, which rides the frame: `_dagger` moves the dagger left of any other member
        # holding that corner, so a patch in the screen layer itself would push it aside)
        self.dagger_patch = self.ground_patch(*dagger_box())
        # the flounder's parts are faded in by name, not as their group: the zoom's restroke
        # of a dashed path the play brings in waits for the animation that introduces that
        # very path (`FlatMixin._zoom_followers`, ManimGX's `Scene._bring`), and with the
        # group introduced instead it brought the outline in at the line's first frame, 14 s
        # before "soles or flounders"
        self.line("s15.004",
                  self.zoom(st.CLOSE, STUDY_CLOSE, run_time=2.0),
                  shear, creep,
                  m.FadeIn(body, tail, eyes, shift=0.3 * m.LEFT, run_time=1.0),
                  cues=("When I say", "change of attitude", "we have no feet",
                        "soles or flounders"))

        # the luster gauge (VR 2): lying, sitting, standing, the marker climbing
        x0, y_lie, y_sit, y_stand = 1.00, 3.35, 3.75, 4.15
        spine = self.stone_path([H(x0, y_lie), H(x0, y_stand)], shot=close)
        ticks = m.VGroup(*(self.stone_path([H(x0, y), H(x0 + 0.12, y)], shot=close)
                           for y in (y_lie, y_sit, y_stand)))
        labels = m.VGroup()
        for word, y in (("lying", y_lie), ("sitting", y_sit), ("standing", y_stand)):
            t = st.text(word, 36, italic=True, color=st.STONE, shot=close)
            t.move_to(H(x0 + 0.20, y) + p(t.width / 2, 0.0))
            labels.add(t)
        mk = m.Polygon(p(-0.075, 0.045), p(-0.075, -0.045), p(0.0, 0.0))
        mk.set_fill(st.EDGE, opacity=1.0).set_stroke(width=0)
        marker = mk.move_to(H(x0 - 0.07, y_sit))
        marker.set_z_index(st.Z.OVER)
        gauge = m.VGroup(spine, ticks, marker)

        def to_tick(y: float, k: float) -> m.Animation:
            return m.AnimationGroup(marker.animate(run_time=0.5).move_to(H(x0 - 0.07, y)),
                                    square.luster_to(k, run_time=0.5))

        # the marker is faded in by name with the gauge's other parts: its moves on the later
        # cues are tweens of the marker itself, and a play brings in at its start whatever a
        # tween acts on that no animation of the play introduces (ManimGX's `Scene._bring`),
        # so with only its group introduced the marker stood alone for 3.5 s before the gauge
        self.line("s15.005",
                  m.FadeIn(spine, ticks, marker, labels, run_time=0.8),
                  to_tick(y_lie, 1.00), to_tick(y_sit, 1.08), to_tick(y_stand, 1.15),
                  wife.luster_to(1.08),
                  cues=("different mental states of volition", "“lying,”", "“sitting,”",
                        "“standing,”", "slight increase of luster"))

        # the § 11 catalog gesture: into a small box (its west side open), a door drawn across
        # it, gone; the labels fade as their lines slide in (text is never shrunk), and the box
        # is drawn after they have gone (drawn with their fade, its top edge ran across the
        # tops of "standing" while the word still showed)
        bc = H(1.86, 3.98)
        bw, bh = 0.70, 0.45
        box = self.stone_path([bc + p(-bw / 2, bh / 2), bc + p(bw / 2, bh / 2),
                               bc + p(bw / 2, -bh / 2), bc + p(-bw / 2, -bh / 2)], shot=close)
        door_line = self.stone_path([bc + p(-bw / 2, -bh / 2), bc + p(-bw / 2, bh / 2)],
                                    shot=close)
        g_to = bc + p(-0.12, 0.0)
        f_to = bc + p(0.12, -0.02)
        slide = m.AnimationGroup(m.Succession(m.FadeOut(labels, run_time=0.3),
                                              m.Create(box, run_time=0.4)),
                                 gauge.animate(run_time=0.8).scale(0.28).move_to(g_to),
                                 flounder.animate(run_time=0.8).scale(0.30).move_to(f_to))
        self.line("s15.006",
                  slide,
                  m.AnimationGroup(m.Succession(m.Create(door_line, run_time=0.4),
                                                m.FadeOut(box, door_line, gauge, flounder,
                                                          run_time=0.6)),
                                   square.luster_to(1.08)),
                  cues=("a thousand other kindred subjects", "time forbids me to dwell"))
        self.ground.remove(self.dagger_patch)

    # ¶ 5  The household retires room by room (a cut to the whole house, ×4.6 from CLOSE).
    def retiring(self) -> None:
        house, family, glass = self.house, self.family, self.glass
        self.shot(HOUSE_VIEW, st.HOUSE)
        sons = [family[f"son_{k}"] for k in range(1, 5)]
        settle = m.LaggedStart(*(s.look_to(luster=1.0, eye=0.4) for s in sons), lag_ratio=0.3)
        boys = m.AnimationGroup(family["grandson2"].look_to(luster=1.0, eye=0.4),
                                family["grandson"].eye_to(0.4))
        doors = m.LaggedStart(*(house.shut(d) for d in ("son_1", "son_2", "son_3", "son_4",
                                                         "grandson_1", "grandson_2")),
                              lag_ratio=0.25)
        self.line("s15.007", settle, boys, doors,
                  self.zoom(st.ROOM, STUDY_ROOM, run_time=2.0),
                  glass.run(1.2, fraction=0.05),
                  cues=("My four Sons", "two orphan Grandchildren", "their several apartments",
                        "my Wife alone remained with me", "the new one in"))

    # ¶ 6  Rapt in thought; the youngest Grandson, brilliant, perfectly angular.
    def brilliant_boy(self) -> None:
        square, boy = self.square, self.family["grandson"]
        close = st.Shot(st.CLOSE)
        room = self.house.room("grandson_2")
        marks = dg.equal_marks(boy.vertices(), count=1, shot=close)
        self.line("s15.008",
                  square.eye_to(0.8),
                  self.zoom(st.CLOSE, room, run_time=3.0),
                  m.Succession(boy.luster_to(1.35, run_time=0.8), boy.luster_to(1.0, run_time=0.8)),
                  m.Succession(m.FadeIn(marks, run_time=0.4), m.Wait(0.6),
                               m.FadeOut(marks, run_time=0.4)),
                  cues=("rapt in thought", "my youngest Grandson", "unusual brilliancy",
                        "perfect angularity"), pause=0)
        self.beat(0.45, self.to_ground(0.45))             # the dissolve to the flashback

    # ¶ 6  The lesson in Sight Recognition, in the Hall (the flashback).
    def lesson(self) -> None:
        self.clear_shot()
        self.shot(HALL, st.ROOM)
        house = world.SquareHouse()
        square = fg.character("square", heading=SOUTH).move_to(H(-0.40, 0.90))
        xs = (-2.60, -1.50, 0.70, 1.80)
        ys = (0.75, 0.90, 0.90, 0.75)
        sons = [fg.character(f"son_{k + 1}", heading=SOUTH).move_to(H(x, y))
                for k, (x, y) in enumerate(zip(xs, ys))]
        boy = fg.character("grandson", heading=NORTH).move_to(H(-0.40, -1.90))
        self.add(house, square, *sons, boy)
        strip = self.sight(boy, world=[house, square, *sons], fog=FOG_STANDARD,
                           label="the Grandson's view", curve=True)
        veil, fade_in = self.from_ground(0.5)

        # the turning: each figure one smooth rotation from the cue to its stop, its speed
        # changing on "now rapidly" (the Square, Sons 1 and 3 to 90° a second) and "now more
        # slowly" (Sons 2 and 4 to 30° a second); they stop at assorted headings, two
        # corner-on to the boy, two side-on, one between (VR 4)
        t0 = self.predict("s15.009", "turning ourselves upon our centers")
        t_fast = self.predict("s15.009", "now rapidly") - t0
        t_slow = self.predict("s15.009", "now more slowly") - t0
        t_q = self.predict("s15.009", "questioning him as to our positions") - t0
        eye = boy.eye_point()
        # (figure, sides, direction, group, stop time, final offset in sides from corner-on)
        plan = [(sons[0], 5, -1, "fast", t_q + 0.35, 0.0),      # corner-on: a peak
                (sons[1], 5, +1, "slow", t_q + 0.05, 0.5),      # side-on
                (square, 4, +1, "fast", t_q + 0.60, 0.25),      # between
                (sons[2], 5, -1, "fast", t_q + 0.20, 0.0),      # corner-on: a peak
                (sons[3], 5, +1, "slow", t_q + 0.45, 0.5)]      # side-on
        spins = [self._spin(fig, n, d, grp, T, off, t_fast, t_slow, eye)
                 for fig, n, d, grp, T, off in plan]
        self.line("s15.009",
                  fade_in, strip.show(), m.AnimationGroup(*spins),
                  self.at_pace("s15.009", "questioning him as to our positions", boy.speak()),
                  cues=("His uncles", "lesson in Sight Recognition",
                        "turning ourselves upon our centers",
                        "questioning him as to our positions"))
        self.remove_from_screen(veil)

        # ¶ 6 (s15.010)  The answers satisfy; the reward; the pan toward the study
        faces = m.AnimationGroup(boy.eye_to(1.4), *(f.face(boy) for f in sons))
        away = m.AnimationGroup(*(m.AnimationGroup(f.turn_to(NORTH), f.look_to(luster=0.9))
                                  for f in sons),
                                boy.walk_to(H(-0.40, -0.70), speed=fg.STROLL))
        self.line("s15.010", faces, self.unsight(), away, self.pan(STUDY_ROOM),
                  cues=("so satisfactory", "reward him", "a few hints on Arithmetic",
                        "applied to Geometry"))
        self.hall_house = house

    def _spin(self, fig: fg.Figure, n: int, direction: int, group: str, T: float,
              offset: float, t_fast: float, t_slow: float, eye: np.ndarray) -> m.Animation:
        """One figure's turning as a rotation about its centroid with a planned speed: up to
        50° a second, then 90° (fast) or down to 30° (slow) on their words, easing to rest at
        T seconds at the heading the plan asks for (a pure tween)."""
        w1, w_fast, w_slow = 50 * DEG, 90 * DEG, 30 * DEG
        dt = 1.0 / 120
        ts = np.arange(0.0, T + dt / 2, dt)

        def omega(t: float) -> float:
            w = w1 * _smooth(t / 0.6)
            if group == "fast":
                w += (w_fast - w1) * _smooth((t - t_fast) / 0.5)
            else:
                w += (w_slow - w1) * _smooth((t - t_slow) / 0.6)
            return w * (1.0 - _smooth((t - (T - 0.9)) / 0.9))

        ws = np.array([omega(t) for t in ts])
        cum = np.concatenate([[0.0], np.cumsum((ws[1:] + ws[:-1]) / 2 * dt)])
        A0 = float(cum[-1])
        c = fig.centroid()
        phi = ang(eye - c)
        h0 = float(fig.heading)
        target = phi + offset * 2 * np.pi / n          # a vertex toward the eye, or a side
        step = 2 * np.pi / n
        # the total turn: as near the planned one as lands on the heading wanted (a regular
        # figure looks the same every 2π/n)
        base = (direction * (target - h0)) % step      # ≥ 0, the way it turns
        k = max(0, round((A0 - base) / step))
        A = direction * (base + step * k)
        frac = cum / A0

        def rate(t: float) -> float:
            return float(np.interp(t, ts / T, frac))

        return m.Rotate(fig, angle=float(A), about_point=c, rate_func=rate, run_time=float(T))

    # ¶ 7  Nine Squares make one (the flashback, in the study).
    def nine_squares(self) -> None:
        self.clear_shot(self.hall_house)
        house = self.hall_house
        self.shot(TILES, DEMO_W)
        detail, close = st.Shot(DEMO_W), st.Shot(st.CLOSE)
        glass = world.HourGlass(GL, size=0.6, top=0.33)
        square = fg.character("square", heading=45 * DEG).move_to(SQ)
        square.set_luster(1.08)
        boy = fg.character("grandson", heading=GS_HEADING).move_to(GS)
        wife = fg.character("wife", heading=WEST).move_to(WF0)
        wife.set_luster(1.08)
        self.add(glass, square, boy, wife)
        self.square, self.boy, self.wife, self.glass, self.house = square, boy, wife, glass, house

        # nine one-inch tiles, scattered, slid together into one three-inch Square
        cells = [TILES + p((i - 1) * INCH, (j - 1) * INCH) for j in range(3) for i in range(3)]
        scatter = [(H(1.02, 3.42), 12), (H(1.20, 3.47), -20), (H(1.36, 3.40), 8),
                   (H(0.99, 3.24), -15), (H(1.49, 3.28), 25), (H(1.11, 3.08), -8),
                   (H(1.30, 3.13), 18), (H(1.52, 3.10), -25), (H(1.25, 3.29), 5)]
        tiles = []
        for (q, a), cell in zip(scatter, cells):
            t = self.stone_path(square_path(q, INCH, a * DEG), shot=detail)
            t.set_z_index(st.Z.INANIMATE)
            t.cell, t.turn = cell, a * DEG
            tiles.append(t)
        together = m.AnimationGroup(*(t.animate(run_time=1.5, rate_func=m.smooth)
                                      .rotate(-t.turn).move_to(t.cell) for t in tiles))
        sw, se = TILES + p(-1.5 * INCH, -1.5 * INCH), TILES + p(1.5 * INCH, -1.5 * INCH)
        # the side measured, as the book draws a dimension: a line under the south side with
        # a tick at every inch and "3 inches" beneath it (`dg.ruler` sets its figures 8 px
        # from its ticks, closer than `inspect` allows at DETAIL, where 0.03 u is 36 px)
        yd = float(sw[1]) - 0.05
        dim = self.stone_path([p(sw[0], yd), p(se[0], yd)], shot=detail)
        dticks = m.VGroup(*(self.stone_path([p(sw[0] + k * INCH, yd), p(sw[0] + k * INCH,
                                                                         yd + 0.016)],
                                            shot=detail) for k in range(4)))
        dlabel = st.text("3 inches", 36, italic=True, color=st.STONE, shot=detail)
        dlabel.move_to(p(float(TILES[0]), yd - 0.04 - dlabel.height / 2))
        ruler = m.VGroup(dim, dticks, dlabel)
        self.line("s15.011a",
                  m.LaggedStart(*(m.FadeIn(t) for t in tiles), lag_ratio=0.1),
                  together, m.FadeIn(ruler),
                  cues=("nine Squares", "put them together", "a side of three inches"))
        self.tiles = tiles

        # s15.011b  The boy's view: one plain dim line; the inside never shows (VR 5, SP 3)
        strip = self.sight(boy, world=[house, square, wife, *tiles], fog=FOG_STANDARD,
                           label="the Grandson's view")
        h = 1.5 * INCH
        # the inner tile lines and the outline, over the tiles' own edges (the zoom restrokes
        # them with everything; their pulses are made for CLOSE, where they play)
        inner = m.VGroup(*(self.stone_path(seg, shot=detail) for seg in (
            [TILES + p(-INCH / 2, -h), TILES + p(-INCH / 2, h)],
            [TILES + p(INCH / 2, -h), TILES + p(INCH / 2, h)],
            [TILES + p(-h, -INCH / 2), TILES + p(h, -INCH / 2)],
            [TILES + p(-h, INCH / 2), TILES + p(h, INCH / 2)])))
        outline = self.stone_path(square_path(TILES, 3 * INCH), shot=detail)
        self.add(inner, outline)
        b_eye = boy.eye_point()
        enter = near_edge(b_eye, TILES, h)  # the near edge, on the line to the square's center
        # the strip's frame, STRIP_W wide (see DEMO_W); the Square (lowest at house y 2.25) and
        # the Wife (2.30) clear its 180 px
        strip_w, strip_c = STRIP_W, STRIP_C
        wide = st.Shot(strip_w)
        look = dg.sight_line(b_eye, enter, shot=wide)
        self.line("s15.011b",
                  m.AnimationGroup(strip.show(), self.zoom(strip_w, strip_c, run_time=2.4),
                                   m.FadeOut(ruler, run_time=0.6)),
                  m.AnimationGroup(m.Succession(self.pulse(inner, px=2.5, run_time=0.8, shot=wide),
                                                self.pulse(inner, px=2.5, run_time=0.8, shot=wide)),
                                   m.Succession(m.Create(look, run_time=0.8), m.Wait(2.0),
                                                m.FadeOut(look, run_time=0.6))),
                  self.pulse(outline, px=3.0, run_time=1.0, shot=wide),
                  cues=("my little Grandson", "impossible for us to see the inside",
                        "squaring the number of inches"))

        # s15.014  "and thus": back to the demonstration; 3² = 9
        r9 = dg.readout("3² = 9", H(1.03, 3.50), shot=detail)
        south = self.stone_path([sw, se], shot=detail)
        self.line("s15.014",
                  m.AnimationGroup(square.speak(reach=0.45), self.unsight(),
                                   self.zoom(DEMO_W, TILES, run_time=2.4)),
                  m.FadeIn(r9),
                  self.pulse(south, px=3.0, run_time=1.0, shot=detail),
                  cues=("and thus", "3², or 9", "whose side is 3 inches long"))
        self.remove(south)
        self.r9, self.inner, self.outline = r9, inner, outline

    # ¶ 8  "What does it mean?": nothing, in two dimensions; Point, Line, Square.
    def point_line_square(self) -> None:
        square, boy, tiles = self.square, self.boy, self.tiles
        detail = st.Shot(DEMO_W)
        self.line("s15.015a",
                  m.Succession(boy.luster_to(1.2, run_time=1.2), boy.luster_to(1.1, run_time=1.2)),
                  cues=("meditated on this a while",))
        r33 = dg.readout("3³", H(1.27, 3.50), shot=detail)
        self.line("s15.015b", boy.speak(reach=0.35), m.FadeIn(r33),
                  cues=("But you have been", "raise numbers to the third power"))
        corner = TILES + p(-1.5 * INCH - 0.025, -1.5 * INCH - 0.025)
        north = dg.arrow(corner, corner + p(0, 0.27), shot=detail)
        east = dg.arrow(corner, corner + p(0.27, 0), shot=detail)
        arrows = m.VGroup(north, east)
        arrows.set_z_index(st.Z.OVER)
        # faded out by name, the arrows GrowArrow introduces: a FadeOut of their group (which
        # nothing introduces) brought both in, drawn whole, at the line's first frame, 4 s
        # before "only Two Dimensions"
        self.line("s15.016",
                  m.AnimationGroup(square.speak(reach=0.35),
                                   r33.animate(run_time=0.6).set_fill(opacity=0.3)),
                  m.Succession(m.AnimationGroup(m.GrowArrow(north), m.GrowArrow(east),
                                                run_time=0.8),
                               m.Wait(0.6), m.FadeOut(north, east, run_time=0.5)),
                  cues=("Nothing at all", "only Two Dimensions"))

        # s15.017  The Square's teaching marks, STONE: a Point moving makes a Line (3)
        s = 3 * INCH
        x_line, y0 = 0.78, 3.07
        aside = H(0.58, 3.53) - TILES
        # the tiles and 3² = 9 to the upper left; the dim 3³ to the third place of the row,
        # under the room the third exhibit would take (clear of the boy and of the drags).
        # 3² = 9 goes from above the tiles to below them, so it fades out before the tiles
        # reach it, moves unseen, and fades in as they settle (slid, it crossed the grid).
        r9_to = m.Succession(self.r9.animate(run_time=0.25).set_fill(opacity=0.0),
                             self.r9.animate(run_time=0.3).move_to(H(0.58, 3.33)),
                             self.r9.animate(run_time=0.25).set_fill(opacity=1.0))
        slide = m.AnimationGroup(*(x.animate(run_time=0.8).shift(aside)
                                   for x in (*tiles, self.inner, self.outline)),
                                 r9_to,
                                 r33.animate(run_time=0.8).move_to(H(1.42 + s / 2, 3.005)))
        dot = m.Dot(H(x_line, y0), radius=0.008).set_fill(st.STONE, opacity=1.0)
        dot.set_stroke(width=0)
        dot.set_z_index(st.Z.OVER)
        draw_line, line_g = dg.sweep(dot, p(0, s), wakes=1, luminous=False, fill=0.0,
                                     run_time=2.5, shot=detail)
        r3 = dg.readout("3", H(x_line + 0.065, y0 + s / 2), shot=detail)
        self.line("s15.017",
                  m.AnimationGroup(slide, m.Succession(m.Wait(0.4), m.FadeIn(dot, run_time=0.3))),
                  draw_line, m.FadeIn(r3),
                  cues=("show the boy", "a Point by moving", "represented by 3"))

        # s15.018  A Line moving parallel to itself makes a Square (3²)
        x_sq = 0.98
        seg = self.stone_path([H(x_sq, y0), H(x_sq, y0 + s)], shot=detail)
        draw_sq, sq_g = dg.sweep(seg, p(s, 0), wakes=5, luminous=False, fill=0.05,
                                 run_time=2.5, shot=detail)
        border = self.stone_path(square_path(H(x_sq + s / 2, y0 + s / 2), s), shot=detail)
        r32 = dg.readout("3²", H(x_sq + s / 2, 3.005), shot=detail)
        self.line("s15.018",
                  m.FadeIn(seg, shift=p(x_sq - x_line, 0.0), run_time=0.6),
                  draw_sq, m.Create(border, run_time=1.0), m.FadeIn(r32),
                  cues=("a Line of three inches", "moving parallel to itself",
                        "a Square of three inches every way", "represented by 3²"))
        self.exhibits = dict(dot=dot, line=line_g, r3=r3, seg=seg, sq=sq_g, border=border,
                             r32=r32, r33=r33, x_line=x_line, x_sq=x_sq, y0=y0, s=s)

    # ¶ 9  The boy's leap: "a Something else (but I don't see what)".
    def something_else(self) -> None:
        square, boy = self.square, self.boy
        detail = st.Shot(DEMO_W)
        ex = self.exhibits
        s, y0, x_line, x_sq = ex["s"], ex["y0"], ex["x_line"], ex["x_sq"]
        dart = GS + 0.05 * u(GS_HEADING)
        self.line("s15.019a",
                  self.at_pace("s15.019a", "took me up rather suddenly", boy.luster_to(1.3),
                               boy.walk_to(dart, turn=False, speed=0.05 / 0.3)),
                  cues=("took me up rather suddenly",))

        # s15.019b  the Line re-swept from its Point (a bright point runs up it)
        runner = m.Dot(H(x_line, y0), radius=0.009).set_fill(st.EDGE, opacity=1.0)
        runner.set_stroke(width=0)
        runner.set_z_index(st.Z.OVER)
        trail = self.stone_path([H(x_line, y0), H(x_line, y0 + s)], color=st.EDGE, px=2.5,
                                shot=detail)
        resweep = m.AnimationGroup(
            m.Succession(m.FadeIn(runner, run_time=0.1),
                         runner.animate(run_time=0.6, rate_func=m.smooth).shift(p(0, s)),
                         m.FadeOut(runner, run_time=0.1)),
            m.ShowPassingFlash(trail, time_width=0.6, run_time=0.8))
        self.line("s15.019b", boy.speak(reach=0.35),
                  self.at_pace("s15.019b", "a Point by moving three inches", resweep),
                  cues=("Well, then", "a Point by moving three inches"))

        # s15.020  the Square re-swept from its Line (a bright Line crosses it)
        bar = self.stone_path([H(x_sq, y0), H(x_sq, y0 + s)], color=st.EDGE, px=2.5, shot=detail)
        bar.set_stroke(opacity=0.0)
        cross = m.Succession(bar.animate(run_time=0.1).set_stroke(opacity=1.0),
                             bar.animate(run_time=0.6, rate_func=m.smooth).shift(p(s, 0)),
                             bar.animate(run_time=0.1).set_stroke(opacity=0.0))
        self.line("s15.020", boy.speak(reach=0.35),
                  self.at_pace("s15.020", "moving parallel to itself", cross),
                  cues=("and if a straight Line", "moving parallel to itself"))
        self.remove(bar)

        # s15.021  the Square can only drag across itself: north, then east (dashed sweeps),
        # back each time; the third place stays empty, a dashed outline labeled 3³
        sq_parts = [ex["seg"], ex["sq"].fill, *ex["sq"].wakes, ex["border"]]
        dashed_bits: list[m.Mobject] = []

        def drag(v: np.ndarray, lead_a, lead_b, T: float) -> m.Animation:
            """The square slides by v and back (T s); the side it leaves dashes behind it on
            the way out, its far side on the way back: a dashed rectangle twice its size."""
            half = T / 2
            e0 = m.Line(lead_a, lead_b).set_stroke(opacity=0.0)
            e1 = m.Line(lead_a + 2 * v, lead_b + 2 * v).set_stroke(opacity=0.0)
            out_anim, out_g = dg.sweep(e0, v, wakes=2, luminous=False, dashed=True, fill=0.04,
                                       run_time=half, shot=detail)
            back_anim, back_g = dg.sweep(e1, -v, wakes=2, luminous=False, dashed=True, fill=0.04,
                                         run_time=half, shot=detail)
            near = self.dashed_poly([lead_a, lead_b], closed=False, shot=detail)
            far = self.dashed_poly([lead_a + 2 * v, lead_b + 2 * v], closed=False, shot=detail)
            dashed_bits.extend([out_g.fill, *out_g.wakes, back_g.fill, *back_g.wakes, near, far,
                                e0, e1])
            return m.AnimationGroup(
                *(x.animate(rate_func=m.there_and_back, run_time=T).shift(v) for x in sq_parts),
                m.FadeIn(near, run_time=0.2),
                out_anim,
                m.Succession(m.Wait(half), m.AnimationGroup(back_anim,
                                                            m.FadeIn(far, run_time=0.2))))

        a, b = H(x_sq, y0), H(x_sq + s, y0)       # the south side leaves first going north
        north_drag = drag(p(0, s), a, b, 1.6)
        c_, d_ = H(x_sq, y0), H(x_sq, y0 + s)     # the west side, going east
        east_drag = drag(p(s, 0), c_, d_, 1.4)
        slot_c = H(1.42 + s / 2, y0 + s / 2)
        slot_pts = np.array(square_path(slot_c, s)[:-1])
        slot = self.dashed_poly(np.vstack([slot_pts, slot_pts[:1]]), shot=detail)
        creep = self._creeping(slot, slot_pts, detail, run_time=2.0)
        r33 = ex["r33"]
        # the Grandson's speech goes on from s15.020: his rings at this line's first words too,
        # as at s15.019b and s15.020 (a character line, script/s15.md "Speech")
        self.line("s15.021",
                  boy.speak(reach=0.35),
                  self.at_pace("s15.021", "moving somehow parallel to itself", north_drag),
                  m.Succession(east_drag, m.FadeOut(*dashed_bits, run_time=0.5)),
                  m.Create(slot, run_time=1.0),
                  creep,
                  r33.animate(run_time=0.8).set_fill(opacity=1.0),
                  cues=("it must be that", "moving somehow parallel to itself",
                        "but I don’t see how", "a Something else", "but I don’t see what",
                        "represented by 3³"),
                  pause=0)
        self.sting("st_higher", gain=HIGHER_GAIN, at=self.word_time("a Something else"))
        lettering = [ex["dot"], *ex["line"].wakes, ex["r3"], *sq_parts, ex["r32"], r33, slot,
                     self.r9, *self.tiles, self.inner, self.outline]
        self.beat(0.8, m.FadeOut(*lettering, run_time=0.8))

    def _creeping(self, slot: dg.DashedPath, corners: np.ndarray, shot: st.Shot,
                  run_time: float) -> m.Animation:
        """The slot's dashes creep slowly round its outline (a procedure: the dashed path is
        cut again from a start that travels round the square)."""
        per = shot.u(12.0)                       # one dash period: 6 px on, 6 off
        k = len(corners)
        ring = np.vstack([corners, corners[:1]])
        seglen = np.linalg.norm(np.diff(ring, axis=0), axis=1)
        total = float(seglen.sum())

        def rolled(phase: float) -> np.ndarray:
            """The outline from the point `phase` along it, round through the corners in
            order, back to that point: the same square, its dashes laid from there."""
            d = phase % total
            i = 0
            while d > seglen[i] and i < k - 1:
                d -= seglen[i]
                i += 1
            start = ring[i] + (ring[i + 1] - ring[i]) * (d / seglen[i])
            pts = [start] + [corners[(i + j) % k] for j in range(1, k + 1)] + [start]
            return np.array(pts)

        def act(mob: m.Mobject, alpha: float) -> None:
            phase = 2.0 * per * alpha             # two periods: a slow creep
            fresh = dg.DashedPath([(rolled(phase), True)], color=st.STONE, shot=shot)
            mob.set_points(fresh.points)

        return m.UpdateFromAlphaFunc(slot, act, run_time=run_time)

    # ¶ 10  "Go to bed": the boy leaves by the bedroom (a cut to STUDY_CLOSE, ×3).
    def go_to_bed(self) -> None:
        square, boy, wife = self.square, self.boy, self.wife
        self.shot(STUDY_CLOSE, st.CLOSE)
        # his way out by the bedroom (P1 the study_bedroom door, crossed at y 2.95; the
        # bedroom's door to the Hall); he goes in disgrace on "talk less nonsense", dimming
        # as he goes (a look change begun with the motion), so the walk ends near the line's
        # end; the Wife's front point brightens as she watches him go. Then the line file's
        # 2.0 s pause on the study without him (the part's closing row, the join of every
        # part A to its part B), from the end of the walk.
        P1, P2, P3 = H(1.95, 2.95), H(2.75, 2.95), H(3.625, 2.45)
        exit_walk = boy.walk([P1, P2, P3, H(3.625, 1.30)], speed=fg.HURRY)
        self.line("s15.022",
                  m.AnimationGroup(square.face(boy), square.speak()),
                  m.Succession(square.luster_to(1.25, run_time=0.5),
                               square.luster_to(1.08, run_time=0.7)),
                  m.AnimationGroup(exit_walk, boy.look_to(luster=0.85, eye=0.6)),
                  wife.eye_to(1.3),
                  cues=("Go to bed", "a little ruffled", "talk less nonsense",
                        "remember more sense"))


# ════════════════════════════════════════════════════════════════════════════════════════
class S15B(_S15, FlatScene):
    """¶ 11 to ¶ 17: midnight, the Presence, the apparition, the Wife, the last sands
    (s15.023a–s15.052)."""

    section = "s15"
    start_width = st.ROOM
    start_center = (float(STUDY_ROOM[0]), float(STUDY_ROOM[1]))

    def construct(self) -> None:
        self.the_study()                  # the opening: rain beyond the roof, the last grains
        self.glass_turned()               # ¶ 11
        self.presence()                   # ¶ 12
        self.apparition()                 # ¶ 13
        self.jealousy()                   # ¶ 14
        self.introduction()               # ¶ 15
        self.many_circles()               # ¶ 16
        self.last_sands()                 # ¶ 17
        self.part_close()

    def resync(self) -> None:
        """Time the glass's flow again to end on "fallen" (s15.051), from the lines as they are
        now spoken: a line that ran past its words moved the word later than first planned."""
        self.glass.flow(self.time_of("s15.051", "fallen", edge="end") - float(self.time))

    # The opening: the study at half past eleven; rain beyond the roof; the last grains.
    def the_study(self) -> None:
        house = world.SquareHouse()
        for d in ("son_1", "son_2", "son_3", "son_4", "grandson_1", "grandson_2"):
            house.shut(d, run_time=0)
        glass = world.HourGlass(GL, size=0.6, top=0.06)
        square = fg.character("square", heading=45 * DEG).move_to(SQ)
        square.set_luster(1.08)
        wife = fg.character("wife", heading=182 * DEG).move_to(WF)
        wife.set_luster(1.08)
        family = self.household(house, asleep=True)
        # the Daughter is left out: S15B's stage (script/s15.md) does not hold her, no frame
        # of the part shows her room, and at WIFE_CURVE (s15.039 to s15.042) her lustrous
        # front point stood in the frame's bottom 45 px, under none of the curve strip's
        # backing (45 to 392 px): a white speck at the edge of the picture for 25 s
        family.pop("daughter", None)
        rain = world.Rain(blockers=[house], area=_RainArea.S15B)
        self.add(house, glass, *family.values(), square, wife, rain)
        rain.start()
        self.house, self.glass, self.square, self.wife, self.rain = house, glass, square, wife, rain
        self.bed("bed_home", gain=HOME_GAIN, carry=True)
        self.bed("rain_far", carry=True)
        self.part_open()                                   # 0.6 s from the bare ground
        self.beat(1.2, glass.run(1.2, fraction=0.3))       # at least 1.0 s before the first line

    # ¶ 11  Back to the present; the glass turned Northward; "The boy is a fool".
    def glass_turned(self) -> None:
        square, wife, glass, rain = self.square, self.wife, self.glass, self.rain
        # the year and its possibility (top left), on a patch of dry ground: the rain falls
        # behind the readouts, not through them
        year = ul(dg.readout("1999", p(0, 0), size=42, shot=SCREEN))
        ghost = st.text("2000", 42, color=st.STONE, shot=SCREEN)
        ghost.move_to(year.get_center() + p(year.width / 2 + 0.35 + ghost.width / 2, 0.0))
        ghost.align_to(year, m.DOWN)
        lo, hi = year.get_corner(m.DL), ghost.get_corner(m.UR)
        mid = (lo + hi) / 2
        dry = m.Rectangle(width=float(hi[0] - lo[0]) + 0.5, height=float(hi[1] - lo[1]) + 0.4)
        dry.move_to(mid).set_stroke(width=0)
        dry.set_fill(lift_color(float(mid[0]), float(mid[1])), opacity=0.0)
        dry.set_z_index(st.Z.OVER - 1)
        for t in (year, ghost):
            t.set_z_index(st.Z.OVER + 1)
            t.set_fill(opacity=0.0)
        self.add_to_screen(dry, year, ghost)
        self.line("s15.023a",
                  self.pan(STUDY_ROOM + 0.4 * m.DOWN, run_time=1.5),
                  m.AnimationGroup(year.animate(run_time=0.8).set_fill(opacity=1.0),
                                   dry.animate(run_time=0.8).set_fill(opacity=0.95)),
                  ghost.animate(run_time=0.8).set_fill(opacity=0.4),
                  cues=("disappeared in disgrace", "the year 1999", "the year 2000"))

        # what he cannot shake off: the empty dashed place of 3³ flickers at SP
        room = st.Shot(st.ROOM)
        mem_side = 0.45
        mem = self.dashed_poly(square_path(SP, mem_side), opacity=0.35, shot=room)
        mem_label = st.text("3³", 42, color=st.STONE, opacity=0.35, shot=room)
        mem_label.move_to(SP + p(0.0, -mem_side / 2 - 0.25))
        memory = m.VGroup(mem, mem_label)
        # (screen-layer members fade by their fill and leave after the line: an `m.FadeOut` of
        # one in a breathing play gave the ground's lift image a rectangle's points)
        self.line("s15.023b",
                  m.AnimationGroup(*(x.animate(run_time=0.6).set_fill(opacity=0.0)
                                     for x in (year, ghost, dry))),
                  m.Succession(m.FadeIn(memory, run_time=0.4), m.FadeOut(memory, run_time=1.2)),
                  cues=("not quite able to shake off", "my bright little Hexagon"))
        self.remove_from_screen(year, ghost, dry)

        self.line("s15.024",
                  self.zoom(st.CLOSE, GL + p(0.6, -0.2), run_time=2.0),
                  glass.run(1.6, fraction=0.5),
                  cues=("Only a few sands", "the half-hour glass"))

        # the turn; the sand runs from the turn to "fallen" in s15.051 (a flow, started by an
        # instant at the turn's end and timed again later, `resync`)
        t_fallen = self.predict("s15.051", "fallen", edge="end")
        t_boy = self.predict("s15.025", "The boy is a fool")
        t_fool = self.predict("s15.025", "fool", edge="end")
        # The glass stands 0.02 u from the study's west wall, and its half turn about its
        # center swept the bulbs' corners (0.35 u out) 0.14 u through the wall. It slides 0.2 u
        # east, turns there clear of the wall (0.06 u to spare), and slides back. `turn` reads
        # the center and makes the settled sand when it is written, so it is written with the
        # glass at the clear place. The four moves (2.15 s) outlast their words (1.75 s), so
        # the flow starts when they end and runs to "fallen" from there.
        clear = 0.2 * m.RIGHT
        glass.shift(clear)
        turned = glass.turn()
        glass.shift(-clear)
        t_turn = self.predict("s15.025", "turned the glass Northward")
        t_flow = t_turn + 0.3 + 1.2 + 0.35 + 0.3
        self.line("s15.025",
                  m.AnimationGroup(square.luster_to(1.15), square.face(glass)),
                  m.Succession(glass.animate(run_time=0.3).shift(clear), turned,
                               glass.animate(run_time=0.3).shift(-clear),
                               self.call(lambda: glass.flow(t_fallen - t_flow))),
                  m.AnimationGroup(square.speak(),
                                   m.Succession(m.Wait(max(0.0, t_fool - t_boy)),
                                                rain.end(drain=True))),
                  cues=("Rousing myself", "turned the glass Northward", "The boy is a fool"))
        self.sting("glass_turn", at=self.word_time("turned the glass Northward"))
        # The script starts the sand bed at the end of "Northward", where the stream started
        # before the turn moved clear of the wall. It starts with the stream instead, when the
        # four moves end (t_flow - t_turn after the cue as spoken), so the hiss no longer comes
        # 0.4 s before the glass is back in its place and its sand runs. A 0.3 s fade-in (the
        # cue table's is 3 s) brings the hiss in with the stream, not over the next 3 s.
        self.bed("sand", layer="ambience2", fade=0.3,
                 at=self.word_time("turned the glass Northward") + (t_flow - t_turn))
        self.silence(fade=0.5, at=self.word_time("fool", edge="end"))

    # ¶ 12  The Presence; the Wife defends the boy; the Square's view finds nothing; the Voice.
    def presence(self) -> None:
        square, wife, glass, house = self.square, self.wife, self.glass, self.house
        self.line("s15.026",
                  self.zoom(st.ROOM, STUDY_ROOM, run_time=2.2),
                  m.Succession(m.Wait(0.55), self.shiver(square, 1.08)),
                  cues=("a Presence in the room", "a chilling breath"))
        self.sting("presence", at=self.word_time("chilling breath"))

        self.line("s15.027a", wife.look_to(luster=1.15, eye=1.3),
                  cues=("He is no such thing",), speaker=wife)
        self.line("s15.027b")
        self.line("s15.027c",
                  m.Succession(wife.eye_to(1.4, run_time=0.3), wife.eye_to(1.2, run_time=0.6)),
                  cues=("breaking the Commandments",), speaker=wife)
        # his front turned from her (she is east of him; he turns west, away)
        self.line("s15.028", square.turn_by(60 * DEG), cues=("took no notice of her",))

        strip = self.sight(square, world=[house, wife, glass], fog=FOG_STANDARD,
                           label="the Square's view")
        self.strip = strip
        start_up = H(0.60, 2.75)
        self.line("s15.029",
                  m.AnimationGroup(strip.show(), square.turn_by(2 * np.pi)),
                  self.shiver(square, 1.08),
                  self.at_pace("s15.029", "I started up", square.luster_to(1.20),
                               square.walk_to(start_up, turn=False)),
                  cues=("Looking round in every direction",
                        "shivered as the cold whisper came again", "I started up"))
        self.line("s15.031a", speaker=wife)
        self.line("s15.031b")
        self.line("s15.031c", speaker=wife)
        self.line("s15.032", speaker=wife)
        self.line("s15.033",
                  m.AnimationGroup(square.luster_to(1.08),
                                   square.walk_to(SQ, turn=False, speed=fg.STROLL)),
                  square.speak(),
                  cues=("I resumed my seat", "The boy is a fool, I say"))

        # the Voice: the ground's lift turns faintly pearl (bible § 1.5); its words in the top
        # band; the two turn two different wrong ways (SP 6)
        self.bed("unseen", layer="unseen", depth=0, gain=UNSEEN_GAIN, fade=0.5)
        self.line("s15.034a",
                  m.AnimationGroup(self.ground.tint(st.PEARL, 1.0, run_time=0.8),
                                   self.pan(STUDY_Q, run_time=1.2)),
                  cues=("distinctly audible reply",))
        quote = cards.quotation("The boy is not a fool; and 3³ has an obvious Geometrical "
                                "meaning.", chars=40, shot=st.Shot(st.ROOM))
        quote.move_to(H(1.10, QUOTE_Y))
        quote.set_z_index(st.Z.OVER)
        self.line("s15.034b",
                  m.AnimationGroup(m.FadeIn(quote, run_time=0.8), square.turn_by(70 * DEG),
                                   wife.turn_by(-50 * DEG)),
                  cues=("The boy is not a fool",), pause=0, breathe=False)
        self.bed_stop("unseen", fade=1.5, at=self.word_time("meaning", edge="end") + 0.35)
        self.beat(1.2, self.ground.untint(run_time=1.0),
                  m.Succession(m.Wait(0.7), m.FadeOut(quote, run_time=0.5)))

    # ¶ 13  The apparition: a Woman seen sideways? a Circle that will not keep its size.
    def apparition(self) -> None:
        square, wife, glass, house, strip = (self.square, self.wife, self.glass, self.house,
                                             self.strip)
        step = SQ + 0.15 * u(ang(SP - SQ))
        self.line("s15.035",
                  m.AnimationGroup(square.eye_to(1.15), wife.eye_to(1.15),
                                   self.pan(STUDY_CURVE, run_time=1.8)),
                  m.AnimationGroup(square.walk_to(step, speed=fg.HURRY), wife.face(SP)),
                  cues=("heard the words", "sprang forward"))

        # a point appears at SP and swells into a circle; in the strip a short segment grows
        section = fg.character("sphere", heading=ang(step - SP)).move_to(SP)
        section.at(R_SPHERE)                     # not in the plane yet: transparent
        self.add(section)
        self.sphere = section
        strip.see([house, wife, glass, section])
        self.line("s15.036",
                  m.Succession(section.pass_to(0.57, run_time=0.2),
                               section.pass_to(0.10, run_time=1.5)),
                  cues=("a Figure",), pause=0)
        self.sting("arrive", at=self.word_time("a Figure"))
        self.bed("bed_presence", fade=4, gain=BED_GAIN, at=self.word_time("a Figure"))

        # the comparison: the strip takes its brightness curve (the frame lowered for it at
        # s15.035); a Woman of his length seen sideways at SP, as a dashed reference curve
        curve = self.sight(square, world=[house, wife, glass, section], fog=FOG_STANDARD,
                           label="the Square's view", curve=True)
        self.curve = curve
        r = float(section.radius())
        los = ang(SP - square.eye_point())
        woman = fg.Woman(length=2 * r, heading=los + np.pi / 2).move_to(SP)
        reference = curve.reference([woman])
        # the Figure's two extremities on the live curve: the rays just inside its tangents
        # ("first" and "last" would flash the ends of all that is lit, the walls included)
        eye, hd = square.eye_point(), float(square.heading)
        tc = ang(SP - eye)
        al = math.asin(min(1.0, r / float(np.linalg.norm((SP - eye)[:2]))))
        fov, n = 2 * np.pi / 3, 480

        def ray(theta: float) -> int:
            rel = (theta - hd + np.pi) % (2 * np.pi) - np.pi
            return int(round((fov / 2 - rel) / fov * (n - 1)))

        i_left, i_right = ray(tc + al) + 3, ray(tc - al) - 3
        self.line("s15.037",
                  m.AnimationGroup(strip.hide(), curve.show()),
                  m.FadeIn(reference, run_time=0.8),
                  m.AnimationGroup(curve.flash(i_left, color=st.EDGE),
                                   curve.flash(i_right, color=st.EDGE)),
                  m.FadeOut(reference, run_time=0.8),
                  cues=("At the first glance", "a Woman, seen sideways",
                        "the extremities passed into dimness", "too rapidly"))
        self.line("s15.038",
                  m.Indicate(section, color=st.PEARL, scale_factor=1.0),
                  m.Succession(section.pass_to(0.35), section.pass_to(0.05),
                               section.pass_to(0.30)),
                  cues=("a Circle", "change its size"))

    # ¶ 14  The Wife's jealousy (shown plainly); Sight Recognition dismissed.
    def jealousy(self) -> None:
        square, wife, section, curve = self.square, self.wife, self.sphere, self.curve
        self.line("s15.039", self.pan(WIFE_CURVE), cues=("my Wife had not my experience",))

        # her conclusion as her thought: a dashed Woman through a dashed gap in the roof
        room = st.Shot(st.ROOM)
        G = H(1.50, 4.91)                              # on the roof's east side
        t_roof = u(ang(H(5.71, 1.85) - H(0.0, 6.0)))   # along the roof, eastward
        n_in = u(234 * DEG)                            # into the house, square to the roof
        gap = self.dashed_poly([G - 0.22 * t_roof - 0.06 * n_in, G + 0.22 * t_roof - 0.06 * n_in,
                                G + 0.22 * t_roof + 0.06 * n_in, G - 0.22 * t_roof + 0.06 * n_in,
                                G - 0.22 * t_roof - 0.06 * n_in], shot=room)
        ghost = fg.Woman(heading=234 * DEG).move_to(G - 0.5 * n_in).hypothetical()
        ghost.restroke(room)
        slip = m.Succession(
            m.FadeIn(ghost, run_time=0.3),
            ghost.walk_to(G - 0.5 * n_in + 0.296 * n_in, turn=False, sway=None, speed=0.25),
            m.FadeOut(ghost, run_time=0.4))
        self.line("s15.040", m.Create(gap, run_time=0.8), slip,
                  cues=("flew at once to the conclusion", "some small aperture"))

        draw_back = self.chain(
            wife,
            (lambda: wife.walk_to(H(1.42, 2.55), turn=False, end_heading=86.8 * DEG,
                                  speed=fg.STROLL, sway=None), H(1.42, 2.55), 86.8 * DEG),
            (lambda: wife.walk_to(WA, turn=False, speed=fg.STROLL, sway=None), WA, 86.8 * DEG))
        self.line("s15.041a", draw_back, cues=("How comes this person here",), speaker=wife)
        self.line("s15.041b")
        walls = st.polyline([H(-4.83, -0.83), H(-5.71, 1.85), H(0.0, 6.0), H(5.71, 1.85),
                             H(5.04, -0.19)], px=4.0, color=st.EDGE)
        self.line("s15.041c", m.ShowPassingFlash(walls, time_width=0.35, run_time=1.4),
                  cues=("no ventilators in our new house",), speaker=wife)
        self.line("s15.042",
                  m.AnimationGroup(square.speak(), m.FadeOut(gap, run_time=0.6)),
                  curve.indicate(),
                  cues=("Nor are there any", "my power of Sight Recognition"))
        self.line("s15.043a",
                  m.AnimationGroup(self.unsight(), self.pan(H(1.55, 3.75), run_time=1.5)),
                  cues=("no patience with your Sight Recognition",), speaker=wife)
        self.line("s15.043b")
        proverb = cards.quotation("A Straight Line to the touch is worth a Circle to the sight",
                                  lines=["A Straight Line to the touch",
                                         "is worth a Circle to the sight"],
                                  chars=40, shot=room)
        proverb.move_to(H(1.55, QUOTE_Y))
        proverb.set_z_index(st.Z.OVER)
        self.line("s15.043c", m.FadeIn(proverb, run_time=0.8),
                  cues=("A Straight Line to the touch",), speaker=wife)
        self.line("s15.043d", m.FadeOut(proverb, run_time=0.6), self.pan(H(1.40, 3.40)),
                  cues=("very common", "the Frailer Sex"))

    # ¶ 15  The introduction by feeling: no angles.
    def introduction(self) -> None:
        square, wife, section = self.square, self.wife, self.sphere
        self.resync()
        self.line("s15.044",
                  square.speak(),
                  m.AnimationGroup(square.luster_to(1.0),
                                   square.walk_to(SQ, turn=False, speed=fg.STROLL)),
                  m.AnimationGroup(square.face(section),
                                   self.zoom(st.CLOSE, STUDY_CLOSE, run_time=2.0)),
                  cues=("Well", "afraid of irritating her", "if it must be so"))
        self.line("s15.045a",
                  wife.walk_to(W5, turn=False, sway="undulation", speed=0.3),
                  cues=("her most gracious manner",))
        self.line("s15.045b",
                  wife.walk_to(WC, turn=False, speed=0.5, sway=None),
                  wife.feel_round(section, run_time=1.2, fraction=0.03),
                  cues=("Permit me, Madam", "to feel and be felt"), speaker=wife)
        t = self.word_time("feel and be felt")
        self.bed("feel", layer="touch", gain=-2, fade=0.1, at=t)
        self.bed_stop("touch", fade=0.4, at=t + 1.1)
        self.line("s15.045c",
                  self.at_pace("s15.045c", "suddenly recoiling",
                               wife.walk_to(WR, turn=False, end_heading=86.8 * DEG,
                                            speed=fg.HURRY, sway=None)),
                  cues=("suddenly recoiling",))
        self.line("s15.045d",
                  m.Succession(wife.eye_to(1.3, run_time=0.2), wife.eye_to(0.9, run_time=0.2),
                               wife.eye_to(1.2, run_time=0.2)),
                  cues=("not a trace of one",), speaker=wife)
        self.line("s15.046",
                  m.AnimationGroup(wife.luster_to(0.8),
                                   wife.walk_to(WR2, turn=False, speed=0.2, sway=None)),
                  cues=("misbehaved to a perfect Circle",), speaker=wife)

    # ¶ 16  "Many Circles in one" (for the audience); a message; the Wife retires.
    def many_circles(self) -> None:
        square, wife, section = self.square, self.wife, self.sphere
        room = st.Shot(st.ROOM)
        self.line("s15.047a", self.zoom(st.ROOM, STUDY_Q, run_time=2.0),
                  cues=("in a certain sense a Circle",), speaker=section)
        self.line("s15.047b")
        # the side view in the west sky: the plane edge-on, the Sphere, his slices (p. 79)
        sc = H(-4.30, 6.10)
        side = dg.sphere_side(sc, 0.7, plane_y=float(sc[1]), slices=7, shot=room)
        plane = st.dashed(sc + p(-1.3, 0.0), sc + p(1.3, 0.0), px=1.5, color=st.STONE, shot=room)
        stack = m.VGroup(plane, side)
        stack.set_z_index(st.Z.OVER)
        many = cards.quotation("I am many Circles in one.", chars=40, shot=room)
        many.move_to(H(0.25, QUOTE_Y) + p(many.width / 2, 0.0))
        many.set_z_index(st.Z.OVER)
        settle = m.AnimationGroup(section.pass_to(0.0, run_time=1.2),
                                  m.Succession(section.luster_to(1.2, run_time=1.2),
                                               section.luster_to(1.0, run_time=0.6)))
        self.line("s15.047c",
                  settle,
                  m.AnimationGroup(m.Create(stack, lag_ratio=0.15, run_time=1.5),
                                   m.FadeIn(many, run_time=0.8)),
                  cues=("a more perfect Circle than any in Flatland", "I am many Circles in one"),
                  speaker=section)
        self.line("s15.048a",
                  m.FadeOut(stack, many, run_time=0.6),
                  section.luster_to(0.95, run_time=1.0),
                  cues=("added", "more mildly"))
        self.line("s15.048b",
                  section.face(square),
                  section.walk_to(SP + p(-0.10, -0.20), turn=False, speed=fg.STROLL),
                  cues=("to your husband", "suffer us to retire"), speaker=section)
        self.line("s15.049a",
                  wife.walk_to(WS, turn=False, speed=fg.STROLL, sway=None),
                  section.walk_to(SP, turn=False, speed=fg.STROLL),
                  cues=("would not listen to the proposal", "so incommode himself"))
        dips = m.Succession(*(wife.luster_to(v, run_time=0.2)
                              for v in (0.6, 0.8, 0.6, 0.8, 0.6, 0.8)))
        hall = H(2.80, 0.60)
        leave = self.chain(
            wife,
            (lambda: wife.walk_to(WO, turn=False, speed=fg.WALK, sway=None), WO, 86.8 * DEG),
            (lambda: wife.walk_to(hall, speed=fg.WALK, sway=None), hall, ang(hall - WO)))
        t_go = self.predict("s15.049b", "she at last retreated to her apartment")
        overrun = max(0.0, t_go + float(leave.run_time)
                      - (self.predict("s15.049b", "apartment", edge="end") + 0.35))
        self.line("s15.049b",
                  self.at_pace("s15.049b", "assuring the Circle", wife.speak(rings=1)),
                  dips, leave,
                  cues=("assuring the Circle", "many reiterated apologies",
                        "she at last retreated to her apartment"),
                  pause=max(0.45, 1.2 - overrun))

    # ¶ 17  The last sands; the second Millennium.
    def last_sands(self) -> None:
        square, glass, wife = self.square, self.glass, self.wife
        self.remove(wife)                                  # gone to her apartment
        self.shot(STUDY_CLOSE, st.CLOSE)                   # the cut at the paragraph turn
        self.resync()
        self.line("s15.050", m.AnimationGroup(square.face(glass), square.eye_to(1.0)),
                  cues=("I glanced",))
        detail = st.Shot(st.DETAIL)
        t_cue = self.predict("s15.051", "had fallen")
        t_end = self.predict("s15.051", "fallen", edge="end")
        self.line("s15.051",
                  self.zoom(st.DETAIL, GL, run_time=2.0),
                  m.Succession(m.Wait(max(0.0, t_end - t_cue - 0.1)),
                               self.flash(glass.neck(), color=st.STONE, radius=0.08,
                                          run_time=0.4, shot=detail)),
                  cues=("The last sands", "had fallen"))
        glass.stop()
        self.bed("st_millennium", layer="bell", depth=BELL_DEPTH, fade=0.0,
                 hit_at=self.word_time("fallen", edge="end"))

        # the cut from the glass (×5) to a frame whose top left is open ground, then out to
        # the study: the Square and the Stranger alone, the glass empty, "2000" in the corner
        self.shot(MID, MID_W)
        year = ul(dg.readout("1999", p(0, 0), size=42, shot=SCREEN))
        y2000 = ul(dg.readout("2000", p(0, 0), size=42, shot=SCREEN))
        for t in (year, y2000):
            t.set_fill(opacity=0.0)
        self.add_to_screen(year, y2000)
        # the flip: the old digits go, then the new come (a cross-fade laid "1999" over
        # "2000" for 0.3 s, which `inspect` reports as overlapping texts). The line does not
        # breathe: a readout a tween is fading stops riding the frame's drift, and "1999",
        # faded in and out within the line, stood 10 px off from "2000" at the flip.
        flip = m.Succession(year.animate(run_time=0.15).set_fill(opacity=0.0),
                            y2000.animate(run_time=0.15).set_fill(opacity=1.0))
        self.line("s15.052",
                  year.animate(run_time=0.6).set_fill(opacity=1.0),
                  self.at_pace("s15.052", "had begun", flip),
                  cues=("The second Millennium", "had begun"), pause=0, breathe=False)
        self.beat(3.0, self.zoom(st.ROOM, STUDY_ROOM, run_time=3.0))
        # the bell rings out (st_millennium, 9 s from "fallen"); "2000" goes in the last
        # 0.6 s of the hold, so the fade to black covers no text (still, as above). Its fade
        # is a procedure on its fill from the hold's first frame, because a tween behind a
        # wait blanked "2000" for the wait (3 frames in the final render) and brought it back
        # at full as the fade began.
        t_ring = self.word_time("fallen", edge="end", line=-2) + 9.0
        hold = max(0.6, t_ring - float(self.time) - 1.0)
        wait = hold - 0.6

        def fade(_: m.Mobject, a: float) -> None:
            k = min(1.0, max(0.0, (float(a) * hold - wait) / 0.6))
            y2000.set_fill(opacity=1.0 - m.smooth(k))

        self.beat(hold, m.UpdateFromAlphaFunc(m.VectorizedPoint(), fade, run_time=hold,
                                              rate_func=m.linear, remover=True),
                  breathe=False)
        self.remove_from_screen(year, y2000)
