"""§ 18, How I came to Spaceland, and what I saw there (script/s18.md).

Two `SpaceScene` parts, as film/lines/s18.json names them:

- `S18A` (s18.000 to s18.050): black; the still strip swims, rises, and opens into the plane seen
  edge-on, which opens into a surface; the Square sees his own body as a face and shuts his eye;
  "behold, a new world!": the pearl, front-lit and flat, rounded by the camera's move round it
  while the light arrives on the sheet; the Many in the One (an ordinary Circle below, the
  pearl's sections, the box's square face, the outline from above); the glide down to the house;
  the p. 87 plan with its labels and an arc at every corner; nearer, to the open cabinet; the
  Square cannot move; the rise over house, street, city, and the hills' caverns; "I am become as
  a God" and the eight watchers who see as much; the play-script on omnividence, the Wife
  waiting by the study's door; "Look yonder": the far Metropolis.
- `S18B` (s18.053 to s18.080b): the flight to the Metropolis; down onto the Hall and the Council
  in the first hour of the year 2000, with the meetings of 1000 and 0 in register; the brother
  reads the minutes and the resolution is set out as official text with the shapes it names;
  the Sphere's leap into "the sea" of Flatland, six policemen closing on nothing; the secret
  archives; the gags; "a happy New Year"; the brother condemned; the Square's vantage.

Scene code for what the library leaves to the scene (docs/library.md § 19): the p. 87 labels
(`Plate87`, s18 LR2), `ghost_sphere` and `sight_fan` (LR6), the ripples (LR7, as `dg.rings`
lying on the sheet), `waterline` (LR8), and `OutlineRing` (LR9); the town on the sheet is built
here too (`town_drawing`), so the city's blocks and the "plan" quarter do not draw one
another's houses twice; and the resolution is set again (`respaced`), its articles being of
several rows.

Draft:  python tools/draft.py S18A   (through the queue)
Mix:    python tools/check_mix.py S18A
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import manimgx as m

from flatland import cards, chroma, sight
from flatland import diagram as dg
from flatland import figures as fg
from flatland import space as sp
from flatland import style as st
from flatland import world
from flatland.scene import SpaceScene
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180
OUT, IN = np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, -1.0])
SCREEN_W, SCREEN_H = 8.0 * 16 / 9, 8.0
R_PEARL = sp.SPHERE_R
KEY_AT = np.asarray(sp.KEY_AT, float)

# ── places (script/s18.md, "Places") ───────────────────────────────────────────────────────
HC = p(-558, 38)


def H(x: float, y: float, z: float = 0.0) -> np.ndarray:
    """A point in the Square's house units (bible § 3.2)."""
    return HC + p(x, y, z)


Q1 = p(-556.90, 41.69, 3.0)                              # where § 17 left the Square
SQA, SPA = p(-550.2, 38.4, 12.0), p(-548.4, 38.9, 12.3)  # "a new world"
CIR = p(-539.0, 39.5)                                    # the ordinary Circle in his study
SQH, SPH = p(-567.5, 39.0, 4.0), p(-569.0, 39.6, 4.3)    # over the street west of the house
SQT, SPT = p(-420, 180, 600), p(-418.4, 180.5, 600.3)    # high above the city's west quarter
FAR = p(-417.6, 179.6, 601.2)                            # the far view toward the Metropolis
VANTAGE = p(0, 6, 5)                                     # the Square's vantage over the Council
CH = p(0, 0, 0)                                          # the Council Chamber
SQC, SPC = p(-0.8, 13.0, 8.0), p(0.6, 13.0, 8.3)         # the pair above the Chamber (S19A)
TF = H(1.80, 3.60)                                       # the tablet that fell in § 17
GL = H(0.21, 3.60)                                       # the empty half-hour glass
# where the Wife waits in the Hall, before the study's door (1.2, 2.0): 0.55 u clear of the
# plate's "My Wife" and 0.26 u of "THE HALL"
WIFE_DOOR = H(1.15, 0.25)
# the p. 87 plan with its labels: they span H(-10.19 to 11.47, -6.37 to 6.00), centered in the frame
PLATE_C, PLATE_W = H(0.64, -0.19), 24.0

CITY = (-800.0, -500.0, 600.0, 400.0)
PLAN_PHI = 1.0 * DEG           # the rising survey's "straight down" (see s18.029)

# the mix (tools/check_mix.py wants the music 15 LU under the voice in every line; the Sphere's
# voice sits lower than the narrator's): dB on the cue sheet's beds in § 18
SWIRL_GAIN = -3.5        # swirl, from s18.001
NEWWORLD_DEPTH = 10.5    # newworld's dip under speech (its table depth is 6): full in the pauses
BED_TRIM = -3.5          # bed_space, from its start (carried into S18B with this gain)
COUNCIL_GAIN = -2.5      # bed_council (S18B), under the Clerk's and the President's voices
MURMUR_GAIN = -4.0       # murmur (the cue sheet's -2): with bed_council, 15 LU under the voice
ARRIVE_GAIN = -4.0       # the effect arrive (s18.069a), with the murmur's fade and the bed


def shadow_of(q: np.ndarray) -> np.ndarray:
    """Where the key light (from `KEY_AT`) casts a point's shadow on the plane z = 0."""
    q = np.asarray(q, float)
    out = q - q[2] / KEY_AT[2] * KEY_AT
    out[2] = 0.0
    return out


# ── small animations ──────────────────────────────────────────────────────────────────────
def swell(pearl: m.Mobject, k: float = 1.02, run_time: float = 0.6) -> m.Animation:
    """The pearl swell: the Sphere begins to speak (a mesh has no eye, so no rings)."""
    return pearl.animate(rate_func=m.there_and_back, run_time=run_time).scale(k)


def jolt(fig: m.Mobject, depth: float = 0.15, run_time: float = 0.5) -> m.Animation:
    """A strain toward the plane and back: he has no motion of his own."""
    return fig.animate(rate_func=m.there_and_back, run_time=run_time).shift(depth * IN)


def instant(fn) -> m.Animation:
    """An animation that calls `fn` once, on its first frame (a counter that jumps). A
    procedure."""
    done = {"yes": False}

    def step(_: m.Mobject, alpha: float) -> None:
        if not done["yes"] and alpha > 0:
            done["yes"] = True
            fn()

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=1 / 30,
                                 rate_func=m.linear, remover=True)


def fade_paint(mob: m.Mobject, value: float, run_time: float = 0.6,
               rate_func=m.smooth) -> m.Animation:
    """A procedure: every leaf of a drawing from its opacity as the animation begins to
    `value` times its look (`_base_fill`, `_base_stroke`, recorded when it was hidden), the
    paint only. For members of the live screen layer, which the scene scales with the frame
    each frame: a tween would write their points back to where they were when it was made."""
    leaves = mob.family_members_with_points()
    start: dict[str, list[tuple[float, float]]] = {}

    def step(_: m.Mobject, a: float) -> None:
        if not start:
            start["v"] = [(float(x.fill_opacity), float(x.stroke_opacity)) for x in leaves]
        for x, (f0, s0) in zip(leaves, start["v"]):
            fb = float(getattr(x, "_base_fill", 1.0))
            sb = float(getattr(x, "_base_stroke", 1.0))
            x.set_fill(opacity=f0 + (value * fb - f0) * a, family=False)
            x.set_stroke(opacity=s0 + (value * sb - s0) * a, family=False)

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=rate_func, remover=True)


def fade_out(mobs, run_time: float = 0.6) -> m.Animation:
    """FadeOut of each drawing given (each was brought in on its own, so the group that holds
    them is not in the scene: a FadeOut of the group would not take them out)."""
    return m.AnimationGroup(*(m.FadeOut(x, run_time=run_time) for x in mobs))


# ── the camera's projection (docs/api/three_d.md § 1.1) ───────────────────────────────────
def camera_axes(phi: float, theta: float, gamma: float = 0.0) -> np.ndarray:
    """The camera's rows: screen right, screen up, toward the viewer."""
    def turn_z(a: float) -> np.ndarray:
        return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])

    c, s = np.cos(phi), np.sin(phi)
    tilt = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
    return turn_z(gamma) @ tilt @ turn_z(-theta - np.pi / 2)


def projected(cam: m.Camera, point: np.ndarray) -> tuple[np.ndarray, float]:
    """Where a 3D point shows in the pinned layer (frame units), and the perspective scale
    there (a length at that depth, facing the camera, shows that many times as long)."""
    r = camera_axes(cam.get_phi(), cam.get_theta(), cam.get_gamma())
    d = r @ (np.asarray(point, float) - np.asarray(cam.frame_center, float))
    k = cam.get_zoom() / (1.0 - d[2] / cam.get_focal_distance())
    return np.array([d[0] * k, d[1] * k, 0.0]), float(k)


# ── the people of the city, in miniature (bible § 13.2 rule 5) ────────────────────────────
class Folk(m.PMobject):
    """Every creature of the city as one cloud of `EDGE` dots in the streets (script/s18.md:
    "folk"). A point's size is a length in 3D (it shrinks with the distance, while strokes
    keep their width on screen), so once `watch`ed by a scene the dots are sized each frame for
    the camera as it is: `px` pixels across where the line of sight meets the sheet, from the
    plan views to 600 u up. `twinkle` sends a ripple of brightness west to east; `jitter` lets
    every dot wander a little and come back ("go about as before"). Both are procedures (paint
    and points set each frame)."""

    def __init__(self, points: np.ndarray, *, px: float = 2.5, opacity: float = 0.6) -> None:
        super().__init__(stroke_width=st.shot().sw(px))
        self.home = np.asarray(points, float).copy()
        self.home[:, 2] = 0.0
        self.add_points(self.home, color=m.ManimColor(st.EDGE), alpha=opacity)
        self.px = float(px)
        self.scene = None
        self.alpha0 = float(opacity)
        rng = np.random.default_rng(1818)
        self._phase = rng.uniform(0, 2 * np.pi, (len(self.home), 2))
        self._rate = rng.uniform(0.6, 1.4, (len(self.home), 2))
        self.set_z_index(st.Z.FIGURE)
        self.restroke()

    def watch(self, scene: SpaceScene) -> "Folk":
        """Size the dots for `scene`'s camera, every frame (an updater: cheap, one width)."""
        self.scene = scene
        self.add_updater(lambda mob: mob.restroke())
        return self.restroke()

    def restroke(self, shot: st.Shot | None = None) -> "Folk":
        """`px` pixels across where the camera's line of sight meets the sheet (a scene's
        camera when watched, else the shot's frame width at the focal plane)."""
        scene = self.scene
        if scene is None:
            s = st.shot() if shot is None else shot
            self.paint = self.paint.but(stroke_width=s.sw(self.px))
            return self
        cam = scene.camera
        w = st.Shot(scene._frame_width()).sw(self.px)
        phi, f = float(cam.get_phi()), float(cam.get_focal_distance())
        r = camera_axes(phi, float(cam.get_theta()), float(cam.get_gamma()))
        eye = np.asarray(cam.frame_center, float) + f * r[2]
        reach = max(float(eye[2]), 0.0) / max(math.cos(phi), 0.25)
        self.paint = self.paint.but(stroke_width=w * max(1.0, reach / max(f, 1e-6)))
        return self

    def _alphas(self, values: np.ndarray) -> None:
        rgba = np.array(self.paint.fill, dtype=float)
        if rgba.ndim == 1:
            rgba = np.tile(rgba, (len(self.home), 1))
        rgba[:, 3] = np.clip(values, 0.0, 1.0)
        self.paint = self.paint.but(fill=rgba)

    def twinkle(self, run_time: float = 2.0, *, width: float = 160.0) -> m.Animation:
        """A ripple of brightness crossing the dots from west to east."""
        x = self.home[:, 0]
        x0, x1 = float(x.min()) - width, float(x.max()) + width

        def step(mob: "Folk", a: float) -> None:
            front = x0 + (x1 - x0) * a
            bump = np.exp(-((x - front) / (0.35 * width)) ** 2)
            mob._alphas(mob.alpha0 + (1.0 - mob.alpha0) * bump)

        return m.UpdateFromAlphaFunc(self, step, run_time=run_time, rate_func=m.linear)

    def jitter(self, run_time: float = 6.0, *, reach: float = 1.2) -> m.Animation:
        """Each dot wanders within `reach` of its place and comes back (a slow shimmer)."""
        ph, rt = self._phase, self._rate

        def step(mob: "Folk", a: float) -> None:
            t = a * run_time
            env = math.sin(math.pi * a)
            off = np.zeros_like(mob.home)
            off[:, 0] = reach * env * np.sin(rt[:, 0] * t * 1.3 + ph[:, 0])
            off[:, 1] = reach * env * np.sin(rt[:, 1] * t * 1.1 + ph[:, 1])
            mob.set_points(mob.home + off)

        return m.UpdateFromAlphaFunc(self, step, run_time=run_time, rate_func=m.linear)

    def fade_with_veil(self, level: float, *, run_time: float = 0.6) -> "Folk":
        """Fade the dots' alphas from where they are to `level` times their own over the next
        `run_time` seconds of scene time, `smooth`, in step with the veil of `part_open` or
        `part_close`. The library makes that play, so no animation can join it, and the fade
        is a dt updater that takes itself off when it is done. The dots draw over the pinned
        veil (a PMobject's points over a pinned path, library issue), so they fade with it or
        show through it as specks."""
        state: dict[str, object] = {"t": 0.0}

        def step(mob: "Folk", dt: float) -> None:
            if "a0" not in state:
                rgba = np.array(mob.paint.fill, dtype=float)
                state["a0"] = (rgba[:, 3].copy() if rgba.ndim == 2
                               else np.full(len(mob.home), float(rgba[3])))
            t = float(state["t"]) + float(dt)
            state["t"] = t
            a0 = np.asarray(state["a0"])
            mob._alphas(a0 + (level * mob.alpha0 - a0) * m.smooth(min(t / run_time, 1.0)))
            if t >= run_time - 1e-9:
                mob.remove_updater(step)

        self.add_updater(step)
        return self


def folk_points(n: int, avoid: list[tuple[float, float, float, float]], seed: int = 18) -> np.ndarray:
    """`n` places in the city's streets (`chroma.Populace` finds them), clear of `avoid`."""
    pop = chroma.Populace(CITY, n, seed=seed, avoid=avoid, margin=2.0)
    return np.array([q for _, q in pop.places()], float)


# ── the town on the sheet ─────────────────────────────────────────────────────────────────
def town_drawing(plan_rect: tuple[float, float, float, float], *,
                 plan_skip: tuple[str, ...] = (), strips: int = 1
                 ) -> tuple[m.VGroup, m.VGroup, dict]:
    """The city as block outlines with one quarter at "plan" (`SpaceScene.sheet_overlay`'s
    idea, built so that nothing is drawn twice: the blocks leave the quarter out, and every
    named place is drawn by the one rectangle that holds its center). `plan_rect`'s edges
    should lie on street lines (x = 18k + 9) and between lots (y = 8j + 4), so no house falls
    in two rectangles; `strips` cuts the quarter into that many columns at street lines (a
    sweep of light can cross them one by one). The Assembly's ranks (§ 10) are left out.

    Returns:
        (the blocks, the plan (one group per strip, west to east), the named places'
        buildings by name).
    """
    x0, y0, x1, y1 = CITY
    px0, py0, px1, py1 = plan_rect
    rects = [(x0, y0, px0, y1), (px1, y0, x1, y1), (px0, y0, px1, py0), (px0, py1, px1, y1)]
    places = world.Town.PLACES

    def holds(r: tuple[float, float, float, float], name: str) -> bool:
        c = places[name].center
        return r[0] <= c[0] <= r[2] and r[1] <= c[1] <= r[3]

    blocks = m.VGroup()
    named: dict = {}
    for r in rects:
        if r[0] >= r[2] or r[1] >= r[3]:
            continue
        skip = tuple(n for n in places if not holds(r, n) or n == "ranks")
        b = world.TOWN.build(r, detail="blocks", skip=skip)
        named.update(getattr(b, "places", {}))
        blocks.add(b)
    cols = int(round((px1 - px0) / world.Town.COLUMN))
    cuts = [px0 + world.Town.COLUMN * round(k * cols / strips) for k in range(strips + 1)]
    plan = m.VGroup()
    for a, b in zip(cuts[:-1], cuts[1:]):
        r = (a, py0, b, py1)
        skip = tuple(n for n in places if not holds(r, n) or n == "ranks") + tuple(plan_skip)
        part = world.TOWN.build(r, detail="plan", skip=skip)
        named.update(getattr(part, "places", {}))
        plan.add(part)
    return blocks, plan, named


# ── the Square's flat reading of the pearl (s18 LR9) ──────────────────────────────────────
class OutlineRing(m.VMobject):
    """A circle pinned over a sphere's outline as the camera sees it, by its projection each
    frame (scene code for s18 LR9): the Square's reading of the pearl as an open Circle
    (s18.007a), the outline from above (s18.013). Its look is driven by trackers, never by a
    tween of the ring itself (its updater sets its points): `alpha` (visibility), `fill`
    (the fill's opacity at full visibility), and `trace` (the share of the circle drawn, from
    the top, clockwise)."""

    def __init__(self, scene: SpaceScene, target: m.Mobject, radius: float = R_PEARL, *,
                 px: float = 2.0, stroke: float = 0.6, fill: float = 0.0, alpha: float = 0.0,
                 trace: float = 1.0) -> None:
        super().__init__()
        self.scene, self.target, self.radius = scene, target, float(radius)
        self.px, self.stroke = float(px), float(stroke)
        self.alpha = m.ValueTracker(float(alpha))
        self.fill_k = m.ValueTracker(float(fill))
        self.trace = m.ValueTracker(float(trace))
        self.set_z_index(st.Z.HUD)
        self._draw()
        self.add_updater(lambda mob: mob._draw())

    def _draw(self) -> None:
        cam = self.scene.camera
        c, k = projected(cam, self.target.get_center())
        r = self.radius * k
        frac = float(np.clip(self.trace.get_value(), 0.0, 1.0))
        n = max(2, int(round(96 * max(frac, 0.02))))
        t = np.pi / 2 - np.linspace(0.0, 2 * np.pi * max(frac, 1e-3), n + 1)
        pts = np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t), np.zeros_like(t)], axis=1)
        self.set_points_as_corners(pts)
        a = float(np.clip(self.alpha.get_value(), 0.0, 1.0))
        w = st.Shot(self.scene._frame_width()).sw(self.px)
        self.set_stroke(st.EDGE, width=w, opacity=self.stroke * a)
        self.set_fill(st.EDGE, opacity=float(self.fill_k.get_value()) * a if frac >= 1 else 0.0)

    def pin(self) -> "OutlineRing":
        """Pin it to the camera and put it in the scene (its updater runs from now)."""
        self.scene.camera.add_fixed_in_frame_mobjects(self)
        m.ThreeDScene.add(self.scene, self)
        return self


# ── imagined Spacelanders (s18 LR6) ───────────────────────────────────────────────────────
def _ring3(center: np.ndarray, radius: float, u: np.ndarray, v: np.ndarray,
           pieces: int = 96) -> np.ndarray:
    t = np.linspace(0.0, 2 * np.pi, pieces, endpoint=False)
    c = np.asarray(center, float)
    return np.array([c + radius * (np.cos(x) * u + np.sin(x) * v) for x in t])


def ghost_sphere(center: np.ndarray, radius: float, cam: m.Camera) -> m.VMobject:
    """A hypothetical Spacelander (bible § 1.4): a dashed `STONE` circle facing the camera
    as it is now (the camera does not turn while the ghosts show)."""
    r = camera_axes(cam.get_phi(), cam.get_theta(), cam.get_gamma())
    loop = sp._loop(_ring3(center, radius, r[0], r[1]), color=st.STONE)
    loop.set_z_index(st.Z.OVER)
    return loop


def sight_fan(origin: np.ndarray, directions: list[np.ndarray], reach: float) -> m.VGroup:
    """Dashed `STONE` sight lines from a point (bible § 1.2: 1.5 px, 6 on, 6 off)."""
    o = np.asarray(origin, float)
    lines = [st.dashed(o, o + reach * np.asarray(d, float) / np.linalg.norm(d)) for d in directions]
    for ln in lines:
        ln.set_z_index(st.Z.OVER)
    return m.VGroup(*lines)


def fan_directions(count: int, cam: m.Camera, *, spread: float = 55 * DEG,
                   down: float = 0.6, lean: float = 0.35) -> list[np.ndarray]:
    """Directions fanning out below a point, across the screen (left to right) and down
    toward the sheet, leaning a little away from the camera."""
    r = camera_axes(cam.get_phi(), cam.get_theta(), cam.get_gamma())
    right = r[0].copy()
    right[2] = 0.0
    right /= np.linalg.norm(right)
    away = -r[2].copy()
    away[2] = 0.0
    away /= max(float(np.linalg.norm(away)), 1e-9)
    out = []
    for a in np.linspace(-spread, spread, count):
        d = math.sin(a) * right + down * math.cos(a) * IN + lean * away
        out.append(d / np.linalg.norm(d))
    return out


# ── the book's p. 87 figure (script/s18.md LR2, scene code on SquareHouse.labels) ─────────
class Plate87(m.VGroup):
    """The labels of the p. 87 figure as printed, laid on the sheet over the plan: rooms and
    doors in small caps (32), persons in italic (36), the book's compass at the left. Narrow
    rooms are named outside their walls or on two lines (the type floor, bible § 7.2): MY STUDY
    and MY BEDROOM inside on two lines, MY WIFE'S APARTMENT, My Daughter, the servants, and THE
    CELLAR outside the east wall, The Page above the roof by the study."""

    def __init__(self) -> None:
        super().__init__()
        sh = st.Shot(PLATE_W)

        def caps(s: str, at: tuple[float, float], angle: float = 0.0) -> m.Mobject:
            t = st.text(s, 32, smallcaps=True, color=st.STONE, shot=sh)
            if angle:
                t.rotate(angle * DEG, about_point=t.get_center())
            return t.move_to(H(*at))

        def ital(s: str, at: tuple[float, float], angle: float = 0.0, *, left: bool = False
                 ) -> m.Mobject:
            t = st.text(s, 36, italic=True, color=st.STONE, shot=sh)
            if angle:
                t.rotate(angle * DEG, about_point=t.get_center())
            t.move_to(H(*at))
            if left:
                t.shift(H(*at) - t.get_left())
            return t

        self.study = m.VGroup(caps("My", (1.15, 2.88)), caps("Study", (1.15, 2.42)))
        self.bedroom = m.VGroup(caps("My", (3.55, 2.83)), caps("Bedroom", (3.70, 2.37)))
        self.apartment = caps("My Wife\u2019s Apartment", (8.45, 1.00))
        self.women_door = caps("Women\u2019s Door", (7.25, -0.62), -10.0)
        self.hall = caps("The Hall", (0.60, 1.20))
        self.cellar = caps("The Cellar", (5.55, -4.40))
        self.men_door = caps("Men\u2019s Door", (-4.62, -1.50), 18.0)
        self.page = ital("The Page", (2.65, 5.60))
        self.daughter = ital("My Daughter", (6.55, -1.58))
        self.scullion = ital("The Scullion", (4.72, -2.30), left=True)
        self.footman = ital("The Footman", (4.72, -2.85), left=True)
        self.butler = ital("The Butler", (4.72, -3.40), left=True)
        self.grandsons = ital("My Grandsons", (-2.30, -2.85))
        self.wife = ital("My Wife", (-0.60, 0.17))
        self.sons = ital("My Sons", (-2.29, 1.63), 36.0)
        self.police = m.VGroup(ital("Policeman", (-2.60, -6.15)), ital("Policeman", (2.60, -6.15)))
        self.compass = self._compass(sh)
        self.servants = m.VGroup(self.scullion, self.footman, self.butler)
        self.rooms = m.VGroup(self.study, self.bedroom, self.apartment, self.hall, self.cellar,
                              self.men_door, self.women_door)
        self.add(self.study, self.bedroom, self.apartment, self.women_door, self.hall,
                 self.cellar, self.men_door, self.page, self.daughter, self.servants,
                 self.grandsons, self.wife, self.sons, self.police, self.compass)
        self.set_z_index(st.Z.OVER)
        # what the scene brings in, one by one (and takes out the same way)
        self.shown = [self.sons, self.grandsons, *self.servants, self.daughter, *self.rooms,
                      self.police, self.compass, self.wife, self.page]

    @staticmethod
    def _compass(sh: st.Shot) -> m.VGroup:
        """The book's compass (p. 87): a long vertical line, N above and S below, crossed a
        third of the way down by a short bar with W and E, a small knot just under N."""
        x, top, bot = -9.0, 2.3, -2.3
        bar_y = top - (top - bot) / 3
        lines = world.Lines([[H(x, top), H(x, bot)], [H(x - 0.55, bar_y), H(x + 0.55, bar_y)]],
                            role="diagram", shot=sh)
        knot = m.Circle(radius=0.07).move_to(H(x, top - 0.25))
        knot.set_stroke(st.STONE, width=sh.sw(1.5)).set_fill(opacity=0)
        letters = m.VGroup(*(st.text(s, 36, italic=True, color=st.STONE, shot=sh).move_to(H(*q))
                             for s, q in (("N", (x, top + 0.38)), ("S", (x, bot - 0.38)),
                                          ("W", (x - 0.9, bar_y)), ("E", (x + 0.9, bar_y)))))
        return m.VGroup(lines, knot, letters)


def corner_arcs(house: world.SquareHouse, people: list[fg.Figure], apexes: list[fg.Figure],
                shot: st.Shot) -> list[m.Mobject]:
    """An `EDGE` arc at every corner (s18.021): the house's five, every corner of the
    regular people given, and the apex of each Isosceles given."""
    arcs = []

    def arc(v: np.ndarray, a: np.ndarray, b: np.ndarray, radius: float) -> None:
        mark = dg.angle_mark(v, a, b, radius=radius, shot=shot)
        mark.set_stroke(st.EDGE, opacity=0.8)
        arcs.append(mark)

    hv = house.vertices()
    for i in range(len(hv)):
        arc(hv[i], hv[i - 1], hv[(i + 1) % len(hv)], 0.6)
    for f in people:
        v = f.vertices()
        r = 0.09 if f.radius() < 0.45 else 0.11
        for i in range(len(v)):
            arc(v[i], v[i - 1], v[(i + 1) % len(v)], r)
    for f in apexes:
        v = f.vertices()
        arc(v[0], v[-1], v[1], 0.2)
    return arcs


def inferred_sketch() -> m.VGroup:
    """The house as he had inferred it (s18.022), hypothetical (bible § 1.4): a pentagon
    10 % too small and turned 4°, five guessed rooms, dashed figures in the wrong rooms."""
    c = H(0.35, -0.30)
    shell = world.House(c, R=5.4, dashed=True)
    shell.rotate(4 * DEG, about_point=c)
    guesses = [((-1.2, 4.4), (-1.2, -3.6)), ((-1.2, 0.4), (4.2, 0.4)), ((2.0, 0.4), (2.0, 3.6)),
               ((-4.1, -1.2), (-1.2, -1.2)), ((1.0, -3.9), (1.0, -1.4))]
    turn = np.array([[np.cos(4 * DEG), -np.sin(4 * DEG)], [np.sin(4 * DEG), np.cos(4 * DEG)]])

    def g(q: tuple[float, float]) -> np.ndarray:
        x, y = turn @ np.array(q)
        return c + p(x, y)

    rooms = [st.dashed(g(a), g(b)) for a, b in guesses]
    figs = [fg.make("pentagon", heading=NORTH).move_to(g((-2.6, -2.4))).hypothetical(),
            fg.make("hexagon", R=0.42, heading=EAST).move_to(g((-2.8, 2.2))).hypothetical(),
            fg.Woman(heading=WEST).move_to(g((0.4, 2.0))).hypothetical(),
            fg.make("servant", heading=SOUTH).move_to(g((-0.2, -2.6))).hypothetical(),
            fg.make("pentagon", heading=WEST).move_to(g((3.0, -2.2))).hypothetical()]
    group = m.VGroup(shell, *rooms, *figs)
    group.set_z_index(st.Z.OVER)
    return group


# ══════════════════════════════════════════════════════════════════════════════════════════
class S18Base(SpaceScene):
    """What the two parts share: drawings pinned in the screen layer that appear on a word
    and leave by fading (a member is taken out between plays: a removal in a play whose breath
    or zoom tweens the screen layer would be undone when that tween ends)."""

    section = "s18"
    start_width = 40.0
    sheet_town = None
    sheet_overlay = None

    def _screen_hidden(self, mob: m.Mobject) -> m.Animation:
        """Put a drawing laid out in screen units into the live screen layer, transparent, and
        return the procedure that fades it to its look (`fade_paint`). Live, so neither a
        breath nor a zoom tweens it (the scene scales it with the frame each frame)."""
        for leaf in mob.family_members_with_points():
            leaf._base_fill, leaf._base_stroke = float(leaf.fill_opacity), float(leaf.stroke_opacity)
            leaf.set_fill(opacity=0.0, family=False).set_stroke(opacity=0.0, family=False)
        self.add_to_screen(mob, live=True)
        return fade_paint(mob, 1.0, run_time=0.6)

    def _quote(self, text: str, lines: list[str], y: float = 2.55,
               x: float = 0.0) -> tuple[m.Mobject, m.Animation]:
        """A key quotation (bible § 7.7) pinned in the void above the pair, and its fade-in."""
        q = cards.quotation(text, lines=lines, shot=cards.SCREEN)
        q.move_to(p(x, y))
        q.set_z_index(st.Z.HUD)
        show = self._screen_hidden(q)
        show.run_time = 0.8
        return q, show


# ══════════════════════════════════════════════════════════════════════════════════════════
class S18A(S18Base):
    """¶ 1 to ¶ 12 (s18.000 to s18.050): sight that was not like seeing; "behold, a new world";
    the Many in the One; the visible angle; the house of p. 87; incapable of motion; the rising
    survey; "I am become as a God"; the play-script on omnividence; "Look yonder"."""

    start_center = (-556.90, 41.69)
    sheet_size = (4000.0, 3200.0)
    sheet_center = (-100.0, 450.0)

    def build(self) -> SimpleNamespace:
        """The world of S18A, on the sheet and in Space, as at the first frame."""
        w = SimpleNamespace()
        blocks, plan, named = town_drawing((-639.0, -20.0, -477.0, 116.0),
                                           plan_skip=("square_house",))
        hills = world.hills((-900.0, 700.0, 700.0, 1400.0), seed=18, count=7, mines=21)
        w.caverns = list(hills.caverns.submobjects)
        hills.remove(hills.caverns)
        self.sheet.drawing.add(blocks, plan, hills)
        w.hall = named["hall"]

        w.house = house = world.SquareHouse()
        w.cup = cup = house.cupboard
        cup.open(angle=60 * DEG, run_time=0)
        w.fallen = cup.take(cup.tablets[1])
        w.fallen.move_to(TF)
        w.glass = world.HourGlass(GL, size=0.6, top=0.0)
        w.home = home = house.household("s18")
        w.sons = [home[f"son_{k}"] for k in range(1, 5)]
        for son in w.sons:
            son.set_eye(0.4)                       # asleep (as in § 17)
        w.wife = home["wife"]
        w.page = home["page"]
        w.servants = [home[k] for k in ("scullion", "footman", "butler")]
        w.police = [home["policeman_1"], home["policeman_2"]]
        w.grandsons = [home["grandson2"], home["grandson"]]
        w.circle = fg.make("priest", heading=WEST).move_to(CIR)
        w.circle.set_luster(1.08)                  # sitting at his books
        w.books = [world.tablet(q, length=0.5, angle=a, marks=5, seed=s)
                   for q, a, s in ((p(-540.4, 40.3), NORTH, 1), (p(-540.6, 38.9), 0.3, 2),
                                   (p(-537.7, 40.5), NORTH, 3))]
        w.folk = Folk(folk_points(3000, [(-572.0, 26.0, -530.0, 52.0)]), opacity=0.7).watch(self)
        self.add(house, w.fallen, w.glass, *home.values(), w.circle, *w.books)
        w.square = fg.character("square", heading=-60 * DEG).move_to(Q1)
        self.add(w.square)
        w.pearl = sp.pearl(SPA)                    # brought in at s18.004b, under the cover
        return w

    def construct(self) -> None:
        cam = self.camera
        rig = self.rig
        w = self.build()
        house, cup, fallen, glass, hall = w.house, w.cup, w.fallen, w.glass, w.hall
        sons, wife, page, servants, police = w.sons, w.wife, w.page, w.servants, w.police
        grandsons, circle, folk, square, pearl = w.grandsons, w.circle, w.folk, w.square, w.pearl
        caverns = w.caverns
        cam.bloom = 0.0                            # the first light comes with "behold"
        # the sheet's far strokes and the folk's points show through the pinned black cover at
        # phi 89° (library issue): the drawing is hidden until the cover lifts in s18.002, and
        # the folk come in at s18.005
        drawing = self.sheet.drawing
        for leaf in drawing.family_members_with_points():
            leaf._base_fill = float(leaf.fill_opacity)
            leaf._base_stroke = float(leaf.stroke_opacity)
            leaf.set_fill(opacity=0.0, family=False).set_stroke(opacity=0.0, family=False)

        # ── the opening: the card on the void, then black (bible § 6.2) ─────────────────────
        self.cut_to(phi=89 * DEG, theta=-90 * DEG, focal=18.0,
                    frame_center=p(-556.9, 29.5, 0.6), width=30.0)
        # the card on the night-blue void (script/s18.md, docs/continuity.md § 9), then black
        self.cover(st.SPACE_VOID, 1.0, run_time=0)
        self.part_open()

        # ── ¶ 1. Sight that was not like seeing ────────────────────────────────────────────
        self.bed("swirl", layer="swirl", fade=2, gain=SWIRL_GAIN)
        # the void goes black under the first words; no breath while the cover is tweened (see
        # s18.003)
        self.line("s18.001", self.cover(st.POINT_VOID, 1.0, run_time=0.8), breathe=False)
        still = sight.still_strip(label="the Square's view").attach(self)
        face = square.inside(color=st.GOLD, opacity=0.10, follow=False)
        rise = still.line.animate(run_time=1.5).move_to(m.ORIGIN).stretch(6, 1).set_opacity(0)
        # the label and ticks fade by a tween of their own: `still.hide()` would paint the
        # risen line back before fading it (its procedure sets every band from its fade)
        rest = m.VGroup(still.label, still.ticks)
        self.line("s18.002",
                  m.AnimationGroup(still.show(), still.swim(40, period=1.5, run_time=4.4)),
                  m.AnimationGroup(rise, self.cover(opacity=0, run_time=1.5),
                                   fade_paint(drawing, 1.0, run_time=1.5)),
                  m.AnimationGroup(self.tilt(62 * DEG, focal=18.0, run_time=1.8),
                                   self.pan(Q1, run_time=1.8), fade_paint(rest, 0.0)),
                  m.AnimationGroup(self.tilt(30 * DEG, run_time=2.5),
                                   self.zoom(8.0, Q1, run_time=2.5),
                                   m.FadeIn(face, run_time=0.8)),
                  cues=("a dizzy, sickening sensation of sight", "a Line that was no Line",
                        "Space that was not Space", "I was myself, and not myself"))
        still.detach()
        # no breath while the cover is tweened: its tween holds the rectangle's points as they
        # were when it was made, so a frame breathing wider leaves its edge pixels uncovered
        self.line("s18.003",
                  m.AnimationGroup(square.speak(), square.luster_to(1.6, run_time=0.2)),
                  m.AnimationGroup(square.eye_to(0.0, run_time=0.4),
                                   self.cover(color=st.POINT_VOID, opacity=1.0, run_time=0.8)),
                  cues=("I shrieked aloud in agony", "madness or it is Hell"), breathe=False)
        self.line("s18.004a")
        # unseen, in black: the camera on the key light's side of the pearl (it will read
        # flat), the Square carried to SQA, heading North
        self.remove(face)
        square.rotate(NORTH - square.heading, about_point=square.centroid())
        square.move_to(SQA)
        square.set_luster(1.0)
        self.add(pearl)
        self.cut_to(phi=45 * DEG, theta=-143 * DEG, focal=18.0, frame_center=SPA, width=4.0)
        self.line("s18.004b")
        self.line("s18.004c",
                  m.Succession(self.cover(opacity=0.85, run_time=0.4),
                               self.cover(opacity=1.0, run_time=0.4)),
                  cues=("open your eye once again",), breathe=False)

        # ── ¶ 2. "Behold, a new world!" ────────────────────────────────────────────────────
        rig.focus(shadow_of(SPA), 40.0)
        self.add(folk)                             # none in this frame (the house's quarter)
        self.line("s18.005",
                  self.cover(opacity=0, run_time=1.0),
                  m.AnimationGroup(self.sheet.reveal(run_time=3.0), square.eye_to(1.2),
                                   self.bloom_to(0.05, run_time=3.0)),
                  cues=("I looked", "behold"))
        t_behold = self.word_time("behold")
        self.bed_stop("swirl", fade=2.0, at=t_behold - 0.5)
        self.bed("newworld", fade=0.3, hit_at=t_behold, then="bed_space", overlap=6, carry=True,
                 depth=NEWWORLD_DEPTH)
        # bed_space (started by newworld's `then`) a little under its table level, as in § 19
        self.bed_gain("music", BED_TRIM, ramp=0.5, at=t_behold + 20.0)
        self.line("s18.006", self.tilt(52 * DEG, theta=-125 * DEG, run_time=7.0),
                  cues=("visibly incorporate",))
        disc = OutlineRing(self, pearl, fill=0.05, stroke=0.6).pin()
        self.line("s18.007a",
                  self.tilt(55 * DEG, theta=-112 * DEG, run_time=4.5),
                  disc.alpha.animate(run_time=0.6).set_value(1.0),
                  cues=("the center of the Stranger", "lay open to my view"))
        self.line("s18.007b",
                  m.AnimationGroup(disc.fill_k.animate(run_time=2.0).set_value(0.0),
                                   self.tilt(58 * DEG, theta=-95 * DEG, run_time=10.0)),
                  disc.alpha.animate(run_time=0.8).set_value(0.0),
                  cues=("no heart, nor lungs, nor arteries", "a beautiful harmonious Something"))
        self.remove(disc)

        # ── ¶ 3. The Many in the One ───────────────────────────────────────────────────────
        mid = (SQA + SPA) / 2
        self.cut_to(phi=62 * DEG, theta=-75 * DEG, focal=18.0, frame_center=mid, width=5.0)
        self.line("s18.009", square.look_to(eye=1.3, luster=1.3), square.speak(),
                  cues=("Prostrating myself mentally", "I cried"))
        quote1, show1 = self._quote("What you think you see, you see not",
                                    ["What you think you see,", "you see not"], y=-2.75)
        self.line("s18.010a", m.AnimationGroup(swell(pearl), show1),
                  cues=("What you think you see",))
        self.line("s18.010b", m.Succession(m.Wait(0.7), fade_paint(quote1, 0.0, run_time=0.5)))
        self.remove_from_screen(quote1)
        self.line("s18.010c")
        self.line("s18.011",
                  m.AnimationGroup(self.tilt(25 * DEG, theta=-75 * DEG, run_time=3.0),
                                   self.zoom(14.0, p(-543.5, 39.2, 6.0), run_time=3.0)),
                  cues=("a different order of Beings",))
        inner = circle.inside(opacity=0.12, follow=False)
        rings = m.VGroup(*(dg.dashed_circle(p(SPA[0], SPA[1], z), r * 1.03)
                           for z, r in self._sections(SPA, R_PEARL, 9)))
        rings.set_z_index(st.Z.OVER)
        # the rings are drawn in 1.5 s and hold until "a Sphere" (2 s after their cue): drawn
        # over 2.2 s they began to fade on "called" before the last of them was drawn
        self.line("s18.012",
                  m.AnimationGroup(m.FadeIn(inner, run_time=0.6), circle.eye_to(1.2)),
                  m.AnimationGroup(self.tilt(60 * DEG, theta=-75 * DEG, run_time=2.5),
                                   self.zoom(5.0, SPA, run_time=2.5),
                                   m.FadeOut(inner, run_time=0.6),
                                   m.LaggedStart(*(m.Create(x) for x in rings), lag_ratio=0.1,
                                                 run_time=1.5)),
                  m.Succession(m.Wait(0.45), fade_out(rings, 0.8)),
                  cues=("Were I a Circle", "many Circles, the Many in the One",
                        "called in this country a Sphere"))
        box_c = SPA + p(1.25, 0.0, 0.0)
        box = sp.wire_box(box_c - 0.3535, box_c + 0.3535)
        top = box.face("top")
        trace = OutlineRing(self, pearl, radius=R_PEARL * 1.01, stroke=1.0, alpha=1.0,
                            trace=0.0).pin()
        # the rise begins on "the outside of a Sphere", 1.7 s before "the appearance of a
        # Circle": the ring traces on "Circle" and the move ends with the line
        self.line("s18.013",
                  m.Succession(m.Create(box, run_time=1.0), m.Create(top, run_time=0.8)),
                  m.AnimationGroup(self.tilt(0.0, theta=-90 * DEG, run_time=3.0),
                                   fade_out([box, top], 0.8),
                                   m.Succession(m.Wait(2.4),
                                                trace.trace.animate(run_time=0.8).set_value(1.0),
                                                trace.alpha.animate(run_time=0.5).set_value(0.0))),
                  cues=("the outside of a Cube is a Square", "the outside of a Sphere"))
        self.remove(trace)

        # ── ¶ 4. "A visible angle" ─────────────────────────────────────────────────────────
        breaths = [square.luster_to(k, run_time=0.5) for k in (1.5, 1.15, 1.5, 1.15)]
        self.line("s18.014",
                  m.AnimationGroup(self.tilt(55 * DEG, theta=-75 * DEG, run_time=3.0),
                                   self.pan(mid, run_time=3.0)),
                  m.Succession(*breaths),
                  cues=("my Teacher", "silent adoration"))
        self.line("s18.015a")
        self.line("s18.015b", swell(pearl), cues=("Distress",))
        self.orbit(0.03)
        self.line("s18.016", rig.set(key=2.4, run_time=2.0), cues=("dawn upon you",))
        self.stop_orbit()
        self.line("s18.017", self.tilt(30 * DEG, theta=float(cam.get_theta()), run_time=3.0),
                  cues=("casting back a glance",))
        hv = house.vertices()                      # N, W, SW, SE, E
        apex_arc = dg.angle_mark(hv[0], hv[1], hv[4], radius=0.6, shot=st.Shot(14.0))
        apex_arc.set_stroke(st.EDGE, width=st.Shot(14.0).sw(2.5), opacity=1.0)
        apex_arc.set_z_index(st.Z.OVER)
        rig.shadows(False)                         # the pair come down near the plane
        self.line("s18.018",
                  m.AnimationGroup(pearl.animate(run_time=8.0).move_to(SPH),
                                   square.animate(run_time=8.0).move_to(SQH),
                                   self.zoom(14.0, p(-564.5, 39.6, 3.0), run_time=8.0)),
                  m.Create(apex_arc, run_time=0.8),
                  cues=("Return with me a while", "a visible angle"))
        west = p(-1.0, 0.0)
        self.line("s18.019",
                  square.speak(),
                  m.AnimationGroup(pearl.animate(run_time=4.0).shift(west),
                                   square.animate(run_time=4.0).shift(west),
                                   self.tilt(40 * DEG, theta=-90 * DEG, run_time=4.0),
                                   self.pan(p(-565.0, 39.6, 3.0), run_time=4.0)),
                  cues=("Impossible!", "as if in a dream"))
        self.line("s18.020b",
                  swell(pearl),
                  m.AnimationGroup(self.tilt(12 * DEG, theta=-90 * DEG, run_time=3.0),
                                   self.zoom(16.0, HC, run_time=3.0)),
                  cues=("Look yonder", "behold your own Pentagonal house"))

        # ── ¶ 5. The house of p. 87 ────────────────────────────────────────────────────────
        shot = st.Shot(PLATE_W)
        arcs = corner_arcs(house, [*sons, *grandsons], [*servants, page, *police], shot)
        arcs = arcs[1:]                            # the apex's arc is the one already glowing
        all_arcs = m.VGroup(apex_arc, *arcs)
        self.line("s18.021",
                  m.AnimationGroup(self.tilt(0.0, theta=-90 * DEG, run_time=2.0),
                                   self.zoom(PLATE_W, PLATE_C, run_time=2.0),
                                   apex_arc.animate(run_time=2.0).set_stroke(
                                       width=shot.sw(1.5), opacity=0.8)),
                  m.LaggedStart(*(m.Create(a) for a in arcs), lag_ratio=0.03, run_time=3.0),
                  m.AnimationGroup(*(a.animate(run_time=0.8).set_stroke(opacity=0.5)
                                     for a in all_arcs)),
                  cues=("I looked below", "my physical eye",
                        "merely inferred with the understanding"))
        sketch = inferred_sketch()
        self.line("s18.022", m.FadeIn(sketch, run_time=0.6), m.FadeOut(sketch, run_time=1.5),
                  cues=("poor and shadowy", "the reality which I now beheld"))
        plate = Plate87()
        glints = [m.Succession(s.eye_to(1.0, run_time=0.3), s.eye_to(0.4, run_time=0.5))
                  for s in sons]
        self.line("s18.023",
                  m.AnimationGroup(m.FadeIn(plate.sons, run_time=0.6), *glints),
                  m.FadeIn(plate.grandsons, run_time=0.6),
                  m.LaggedStart(*(m.FadeIn(x, run_time=0.5) for x in plate.servants),
                                lag_ratio=0.35),
                  m.FadeIn(plate.daughter, run_time=0.6),
                  m.AnimationGroup(m.LaggedStart(*(m.FadeIn(x, run_time=0.5) for x in plate.rooms),
                                                 lag_ratio=0.12),
                                   m.FadeIn(plate.police, run_time=0.8),
                                   m.FadeIn(plate.compass, run_time=0.8)),
                  cues=("My four Sons", "my two orphan Grandsons", "the Servants, the Butler",
                        "my Daughter", "all in their several apartments"))
        # three legs across the Hall and back, the last to the study's door, where she stops
        # facing it (¶ 11 finds her there): each turn made first, at twice the walking turn's
        # speed, so the three legs fit between "had quitted her room" and "anxiously awaiting
        # my return" (at fg.STROLL they would take 13 s); indoors she does not sway
        door = house.door("study")
        legs = [H(1.00, -0.15), H(-0.40, -0.75), WIFE_DOOR]
        roving = []
        at, heading = wife.centroid(), float(wife.heading)
        for q in legs:
            d = q - at
            h1 = math.atan2(d[1], d[0])
            if abs(math.remainder(h1 - heading, 2 * math.pi)) > 3 * DEG:
                roving.append(wife.turn_to(h1, speed=2 * fg.TURN))
            roving.append(wife.walk_to(q, sway=None, speed=fg.HURRY, turn=False))
            at, heading = q, h1
        d = door - at
        roving.append(wife.turn_to(math.atan2(d[1], d[0]), speed=2 * fg.TURN))
        self.line("s18.024",
                  m.FadeIn(plate.wife, run_time=0.6),
                  m.Succession(*roving),
                  cues=("my affectionate Wife", "had quitted her room"),
                  breathe=False)                   # 11 s of breath would push the east labels out
        toward = np.array([math.cos(page.heading), math.sin(page.heading), 0.0])
        dips = m.Succession(*(page.animate(rate_func=m.there_and_back, run_time=0.6)
                              .shift(0.12 * toward) for _ in range(2)))
        self.line("s18.025", m.FadeIn(plate.page, run_time=0.6), dips,
                  cues=("the Page", "prying into the cabinet in my study"))
        coins = [dot for box_ in cup.boxes for dot in box_.submobjects[1:]]
        tablets = [cup.tablets[0], fallen]
        self.line("s18.026",
                  m.AnimationGroup(*(a.animate(rate_func=m.there_and_back, run_time=1.0)
                                     .set_stroke(opacity=0.9) for a in all_arcs)),
                  m.AnimationGroup(self.zoom(9.0, H(0.80, 3.80), run_time=2.0),
                                   fade_out(plate.shown, 0.6)),
                  self.zoom(5.0, H(0.55, 4.25), run_time=2.0),
                  m.LaggedStart(*(m.Indicate(d, color=st.EDGE, scale_factor=1.6) for d in coins),
                                lag_ratio=0.04),
                  m.AnimationGroup(*(t.animate(run_time=0.8).set_stroke(st.EDGE, opacity=1.0)
                                     for t in tablets)),
                  cues=("now see", "nearer and nearer", "the contents of my cabinet",
                        "the two chests of gold",
                        "the tablets of which the Sphere had made mention"))

        # ── ¶ 6. Incapable of motion ───────────────────────────────────────────────────────
        # the jolts and the luster begin on "downward", once the zoom has ended. A look change
        # begun while the zoom's restroke still runs is made for the width before the zoom
        # (the figure's look takes the new width only as the restroke ends), so on "sprung",
        # 0.23 s before the zoom's end, the glow thinned to a third over the first jolt and
        # snapped back as it ended
        self.line("s18.027",
                  m.AnimationGroup(self.tilt(45 * DEG, theta=-135 * DEG, run_time=3.0),
                                   self.zoom(14.0, p(-564.5, 39.5, 2.5), run_time=3.0)),
                  m.AnimationGroup(m.Succession(jolt(square), jolt(square)),
                                   square.luster_to(1.4)),
                  square.luster_to(1.0),
                  cues=("Touched by my Wife", "downward to reassure her",
                        "incapable of motion"))
        self.line("s18.028a", swell(pearl), fade_out(all_arcs, 1.2),
                  cues=("Trouble", "about your Wife"))
        self.line("s18.028b")
        self.line("s18.028c", self.lift(m.Group(pearl, square), 2.0, run_time=2.0),
                  cues=("a survey of Flatland",))

        # ── ¶ 7. The rising survey ─────────────────────────────────────────────────────────
        rig.unfocus()
        self.remove(pearl, square)
        # phi 1°, not 0: ManimGX draws no point of a PMobject at phi exactly 0 (library issue),
        # and the folk are "every creature therein" of s18.032; at 1° the plan is undistorted
        # the angles by `cut_to`, the frame by `shot`, which lands it at once: the rise below
        # is then built for width 22 (built against the width before a pending cut, its zoom
        # to 60 was reported as ×4.3)
        self.cut_to(phi=PLAN_PHI, theta=-90 * DEG, focal=2.5 * st.HOUSE)
        self.shot(HC, st.HOUSE)

        def rise(width: float, center: np.ndarray, run_time: float) -> m.Animation:
            """A zoom out over the plane, the eye kept far above it (focal 2.5 widths)."""
            return m.AnimationGroup(
                self.zoom(width, center, run_time=run_time),
                cam.focal_distance_tracker.animate(run_time=run_time).set_value(2.5 * width))

        self.line("s18.029", rise(60.0, p(-555, 45), 2.5), cues=("rising through space",))
        self.sting("lift", gain=-6, at=self.word_time("rising through space"))
        self.line("s18.030", rise(160.0, p(-540, 60), 3.0), cues=("even as the Sphere had said",))
        self.line("s18.031", rise(450.0, p(-420, 80), 3.5),
                  cues=("the larger became the field of vision",))
        self.line("s18.032", rise(1200.0, p(-100, -50), 4.5), folk.twinkle(2.0),
                  cues=("My native city", "every creature therein"))
        self.line("s18.033", rise(2800.0, p(-100, 580), 4.5),
                  m.LaggedStart(*(m.Create(c) for c in caverns), lag_ratio=0.1, run_time=3.0),
                  cues=("We mounted higher", "the depths of mines and inmost caverns of the hills"))

        # ── ¶ 8. "I am become as a God" ────────────────────────────────────────────────────
        two = (SQT + SPT) / 2
        square.move_to(SQT)
        pearl.move_to(SPT)
        self.add(square, pearl)
        # the angles by `cut_to`, the frame by `shot`, which lands it at once (as for the rise):
        # the Square's speech rings of s18.034 are then made for width 5 (made while the cut
        # was pending, for the rise's width 2,800, their 1.5 px strokes covered half the frame)
        self.cut_to(phi=62 * DEG, theta=-90 * DEG, focal=18.0)
        self.shot(two, 5.0)
        # higher and a little left: at y 2.55 the end of "as a God." touched the pearl's rim
        quote2, show2 = self._quote("Behold, I am become as a God.",
                                    ["Behold, I am become", "as a God."], y=2.9, x=-0.4)
        self.line("s18.034",
                  square.luster_to(1.2),
                  m.AnimationGroup(square.speak(), square.luster_to(1.5), show2),
                  cues=("Awestruck at the sight", "Behold, I am become as a God"))
        fan = sight_fan(square.eye_point(), fan_directions(24, cam), 4.0)
        self.line("s18.035",
                  m.Succession(m.Wait(0.5), fade_paint(quote2, 0.0, run_time=0.6)),
                  m.LaggedStart(*(m.Create(x) for x in fan), lag_ratio=0.04, run_time=1.5),
                  cues=("For the wise men", "omnividence"))
        self.remove_from_screen(quote2)
        self.line("s18.036a",
                  m.AnimationGroup(fade_out(fan, 0.8),
                                   self.zoom(9.0, two, run_time=2.5)),
                  cues=("something of scorn",))
        spots = [p(-2.9, 0.6, 0.4), p(-3.4, -1.3, -0.2), p(-1.6, 2.2, 0.8), p(1.4, 2.5, 0.6),
                 p(3.3, 1.0, 0.3), p(3.6, -1.0, -0.3), p(-0.6, -2.2, -0.6), p(1.9, -2.0, -0.5)]
        radii = [0.6, 0.45, 0.7, 0.5, 0.8, 0.4, 0.55, 0.65]
        ghosts = [ghost_sphere(two + q, r, cam) for q, r in zip(spots, radii)]
        fans = [sight_fan(two + q + r * IN, fan_directions(5, cam, spread=35 * DEG, down=1.0,
                                                          lean=0.2), 2.2)
                for q, r in zip(spots, radii)]
        self.line("s18.036b",
                  swell(pearl),
                  m.LaggedStart(*(m.Create(g) for g in ghosts), lag_ratio=0.3, run_time=2.6),
                  m.LaggedStart(*(m.Create(f) for f in fans), lag_ratio=0.1, run_time=1.5),
                  cues=("Is it so", "the very pickpockets and cut-throats of my country",
                        "as much as you see now"))
        self.line("s18.038",
                  m.AnimationGroup(fade_out([*ghosts, *fans], 0.8),
                                   square.luster_to(1.0)),
                  cues=("your wise men are wrong",))

        # ── ¶ 9 to ¶ 12. The play-script on omnividence ────────────────────────────────────
        self.line("s18.039", square.speak(), cues=("Then is omnividence",))
        self.line("s18.040",
                  swell(pearl),
                  self.tilt(15 * DEG, theta=-90 * DEG, run_time=4.0),
                  cues=("I do not know", "everything that is in your country"))
        self.line("s18.042", folk.jitter(6.0, reach=1.5), cues=("does it make you more just",))
        self.line("s18.043", self.tilt(62 * DEG, theta=-90 * DEG, run_time=3.0),
                  cues=("Not in the least",))
        # the Wife where ¶ 5 left her, before the study's door
        self.cut_to(phi=0.0, theta=-90 * DEG, frame_center=PLATE_C, width=PLATE_W)
        self.line("s18.045", wife.turn_to(NORTH), cues=("the qualities of women",))
        self.line("s18.047",
                  m.Succession(wife.walk_to(WIFE_DOOR + p(0, 0.23), sway=None, speed=fg.STROLL),
                               m.Wait(0.3),
                               wife.walk_to(WIFE_DOOR + p(0, 0.46), sway=None,
                                            speed=fg.STROLL)),
                  cues=("a higher Being than a Straight Line",))
        self.cut_to(phi=62 * DEG, theta=-145 * DEG, focal=18.0, frame_center=two + p(0, 0, 0.9),
                    width=8.0)
        self.line("s18.048", swell(pearl), cues=("It is not for me",))
        quote3, show3 = self._quote(
            "more of your despised Straight Lines than of your belauded Circles",
            ["more of your despised Straight Lines", "than of your belauded Circles"])
        self.line("s18.049", show3, square.luster_to(0.9),
                  cues=("more of your despised Straight Lines", "your belauded Circles"))
        self.line("s18.050",
                  m.AnimationGroup(self.tilt(30 * DEG, theta=-203.3 * DEG, run_time=4.0),
                                   self.zoom(12.0, FAR, run_time=4.0),
                                   m.Succession(m.Wait(0.41), fade_paint(quote3, 0.0, run_time=0.6))),
                  hall.animate(run_time=1.0).set_stroke(st.EDGE, opacity=0.8),
                  cues=("But enough of this", "that building"))
        self.remove_from_screen(quote3)
        folk.fade_with_veil(0.0)                   # its points draw over the closing veil
        self.part_close()

    @staticmethod
    def _sections(center: np.ndarray, radius: float, count: int) -> list[tuple[float, float]]:
        """The heights and radii of a sphere's `count` horizontal sections, bottom first, at
        (k + ½)/count of its height (as `space.sections` lays them)."""
        out = []
        for k in range(count):
            dz = -radius + (k + 0.5) * 2 * radius / count
            out.append((float(center[2] + dz), float(math.sqrt(max(radius ** 2 - dz ** 2, 0.0)))))
        return out


# ── the Council's helpers (S18B) ──────────────────────────────────────────────────────────
ARTICLES = ["to destroy all such as were Isosceles of any degree,",
            "to scourge and imprison any regular Triangle,",
            "to cause any Square or Pentagon to be sent to the district Asylum,",
            "and to arrest any one of higher rank, sending him straightway to the Capital to "
            "be examined and judged by the Council."]
POLICE_BEARINGS = (15.0, 75.0, 135.0, 195.0, 255.0, 315.0)   # between the Counselors' places
# the four of the guard: at the two doors (north pair, then south pair), come in to the edge of
# the frame of width 40, 0.8 u clear of the President and the Counselor at -90° (s18.075), and
# closing on the six (s18.076)
GUARD_DOOR = [p(-0.55, 16.6), p(0.55, 16.6), p(-0.55, -16.6), p(0.55, -16.6)]
GUARD_WAY = [p(-1.8, 10.9), p(1.8, 10.9), p(-1.8, -10.9), p(1.8, -10.9)]
GUARD_NEAR = [p(-1.6, 2.0), p(1.6, 2.0), p(-2.4, -1.0), p(2.4, -1.0)]
# s18.078's file: through the gap between the Counselors at -90° and -120°. A gap of 0.695 s
# between arrivals ends the file where it ended while its walks were mistimed, so s18.078's
# play, and every line after it, keep their times
EXIT_BEARING = -105.0 * DEG
FILE_SPEED, FILE_GAP, FILE_BEYOND = 2.4, 0.695, 3.5  # u/s; s between arrivals at the gap; u past it


def _reach_time(length: float, d: float, speed: float) -> float:
    """When a straight walk of `length` at `speed` (fg's trapezoid: 0.3 s ease at each end)
    has covered `d`."""
    r = 0.3
    v = speed                       # the cruising speed (the walk lasts length / speed + r)
    if d <= v * r / 2:
        return math.sqrt(2 * r * d / v)
    return (d - v * r / 2) / v + r


def planned(fig: fg.Figure, center: np.ndarray, heading: float, make) -> m.Animation:
    """A motion of `fig` written as if it stood at `center` facing `heading`. A motion's run
    time is fixed when it is written, from where the figure stands then, while it plays the
    path planned when it begins (docs/library.md § 6), so a later step of a `Succession` is
    written from the pose the steps before it leave, or it is stretched or squeezed. The
    figure is set there for the call and put back (no frame is drawn meanwhile)."""
    c0, h0 = fig.centroid().copy(), float(fig.heading)
    fig.rotate(float(heading) - h0, about_point=c0)
    fig.shift(np.asarray(center, float) - fig.centroid())
    try:
        return make()
    finally:
        fig.shift(c0 - fig.centroid())
        fig.rotate(h0 - float(heading), about_point=fig.centroid())


def unit(angle: float) -> np.ndarray:
    return np.array([math.cos(angle), math.sin(angle), 0.0])


def waterline(section: fg.Section, pearl: m.Mobject, center: np.ndarray,
              radius: float = R_PEARL) -> None:
    """Keep the Sphere's section on the sheet in step with the pearl (scene code for s18
    LR8): over `center` its height is the pearl's, elsewhere it is out of the plane
    (transparent). An updater on the section."""
    c0 = np.asarray(center, float)

    def follow(sec: fg.Section) -> None:
        q = np.asarray(pearl.get_center(), float)
        h = float(q[2]) if math.hypot(q[0] - c0[0], q[1] - c0[1]) < 0.05 else 2.0 * radius
        if abs(h - float(sec.h)) > 1e-9:
            sec.at(h)

    section.add_updater(follow)


class Gag(st.StyledPath):
    """A short `STONE` bar laid across a policeman's eye point (s18.076: abstract, never
    more; bible § 10), kept there by an updater as he is led away."""

    def __init__(self, fig: fg.Figure, half: float = 0.08) -> None:
        super().__init__()
        self.fig, self.half, self.px = fig, float(half), 2.0
        self.set_fill(opacity=0.0).set_stroke(st.STONE, opacity=1.0)
        self.set_z_index(st.Z.OVER)
        self._place()
        self.restroke()
        self.add_updater(lambda bar: bar._place())

    def _place(self) -> None:
        e, h = self.fig.eye_point(), self.fig.heading
        n = np.array([-math.sin(h), math.cos(h), 0.0])
        self.set_points_as_corners([e - self.half * n, e + self.half * n])


def apex_reach(fig: fg.Figure) -> float:
    """How far a figure's front vertex lies from its centroid."""
    return float(np.linalg.norm((fig.front() - fig.centroid())[:2]))


def respaced(law: cards.Official) -> cards.Official:
    """`cards.official` sets each article by the median bottom of all its glyphs (its middle
    row, for an article of several rows) where its first row's baseline belongs, so articles of
    several rows run into each other (library issue): set them again, each first row one and a
    half rows below the last row of the article before it, as the card means to."""
    blocks = list(law.articles.submobjects)
    bodies = [b.submobjects[-1] for b in blocks]
    pitch = next((cards._baseline(b[0]) - cards._baseline(b[1]) for b in bodies
                  if len(b.submobjects) > 1), None)
    if pitch is None:
        return law
    y = cards._baseline(bodies[0][0])
    for block, body in zip(blocks, bodies):
        block.shift([0.0, y - cards._baseline(body[0]), 0.0])
        y -= pitch * (len(body.submobjects) + 0.5)
    return law


def icon(kind: str, **kw) -> m.VGroup:
    """A small figure for the resolution's panel, laid out in screen units: its body and eye
    as plain drawings, so that it fades with the text (a Figure, or a copy of its parts,
    hidden by opacity in the screen layer still showed faintly before its article and after
    the panel's fade)."""
    fig = fg.make(kind, lite=True, scale=0.55, **kw)
    fig.restroke(cards.SCREEN)
    out = m.VGroup()
    for x in fig.family_members_with_points():
        if type(x).__name__ == "PivotRing" or (float(x.stroke_width) <= 0
                                                and float(x.fill_opacity) <= 0):
            continue
        # fresh paths with the figure's points (a copy of a figure's part keeps a glow that
        # no opacity hides)
        v = m.VMobject()
        v.set_points(np.array(x.points, dtype=float))
        if isinstance(x, m.Dot):
            v.set_fill(st.EDGE, opacity=1.0).set_stroke(width=0, opacity=0.0)
        else:
            v.set_fill(st.EDGE, opacity=float(x.fill_opacity))
            v.set_stroke(st.EDGE, width=float(x.stroke_width), opacity=1.0)
        out.add(v)
    return out


# ══════════════════════════════════════════════════════════════════════════════════════════
class S18B(S18Base):
    """¶ 13 to ¶ 19 (s18.053 to s18.080b): the Metropolis; the first hour of the year 2000;
    the minutes read by the brother and the resolution; "You hear your fate"; the leap; six
    policemen close on nothing; the secret archives; the gags; "a happy New Year"; the brother
    condemned; the Square's vantage."""

    start_center = (-417.6, 179.6)
    sheet_size = (1600.0, 1100.0)
    sheet_center = (-100.0, -50.0)

    def build(self) -> SimpleNamespace:
        """The world of S18B, on the sheet and in Space, as at the first frame."""
        w = SimpleNamespace()
        blocks, plan, _ = town_drawing((-153.0, -116.0, 153.0, 116.0),
                                       plan_skip=("hall", "chamber"), strips=8)
        self.sheet.drawing.add(blocks, plan)
        self.sheet.cover.set_fill(opacity=0.0)            # S18A ended on the lit sheet
        w.strips = list(plan.submobjects)
        w.hall = world.building("hall", CH, R=60)
        w.hall.set_stroke(st.EDGE, opacity=0.8)            # as "that building" left it
        w.chamber = world.building("chamber", CH, R=18)
        w.president = fg.character("president", heading=SOUTH).move_to(p(0, 10))
        w.counselors = []
        for k in range(1, 12):
            b = (90.0 - 30.0 * k) * DEG
            c = fg.character("counselors", heading=b + np.pi).move_to(10.0 * unit(b))
            c.bearing = b
            w.counselors.append(c)
        w.council = [w.president, *w.counselors]
        w.younger = [w.counselors[k] for k in (3, 4, 6, 7)]    # −30°, −60°, −120°, −150°
        w.brother = fg.character("brother", heading=SOUTH).move_to(p(0, 7.6))
        w.minutes = world.tablet(p(0, 6.92), length=0.6, angle=0.0, marks=6, seed=58)
        w.police = []
        for b in POLICE_BEARINGS:
            q = fg.make("police_low", heading=b * DEG + np.pi).move_to(14.0 * unit(b * DEG))
            q.bearing = b * DEG
            w.police.append(q)
        # inside the two doors, each already facing the point it walks to first (s18.075)
        w.guards = [fg.make("police_good", heading=math.atan2(*(q1 - q0)[1::-1]))
                    .move_to(q0) for q0, q1 in zip(GUARD_DOOR, GUARD_WAY)]
        w.section = fg.character("sphere", heading=NORTH).move_to(CH)
        w.section.at(2.0 * R_PEARL)                        # out of the plane, transparent
        w.folk = Folk(folk_points(3000, []), opacity=0.7).watch(self)
        w.folk._alphas(np.zeros(len(w.folk.home)))         # in with the opening veil
        w.square = fg.character("square", heading=NORTH).move_to(SQT)
        w.pearl = sp.pearl(SPT)
        self.add(w.hall, w.chamber, *w.council, w.brother, w.minutes, w.section, w.folk,
                 w.square, w.pearl)
        waterline(w.section, w.pearl, CH)
        return w

    def _focal(self, value: float, run_time: float) -> m.Animation:
        """The focal distance's tween: in plan views over the Chamber the eye stays far above
        (2.5 widths), so the sheet's light does not show the lights' highlights as wedges."""
        return self.camera.focal_distance_tracker.animate(run_time=run_time).set_value(value)

    def _flash(self, mob: m.Mobject) -> m.Mobject:
        """Eight short `EDGE` rays round a readout laid out in screen units, put into the screen
        layer transparent: the readout's flash."""
        c = mob.get_center()
        rx, ry = mob.width / 2 + 0.16, mob.height / 2 + 0.16
        rays = m.VGroup()
        for k in range(8):
            a = k * np.pi / 4 + np.pi / 8
            u = np.array([math.cos(a), math.sin(a), 0.0])
            q0 = c + np.array([rx * u[0], ry * u[1], 0.0])
            ray = m.Line(q0, q0 + 0.17 * u)
            ray.set_stroke(st.EDGE, width=cards.SCREEN.sw(2.0), opacity=1.0)
            rays.add(ray)
        rays.set_z_index(st.Z.HUD)
        self._screen_hidden(rays)
        return rays

    def construct(self) -> None:
        cam, rig = self.camera, self.rig
        w = self.build()
        square, pearl, pres, brother = w.square, w.pearl, w.president, w.brother
        council, police, guards, section = w.council, w.police, w.guards, w.section
        rig.shadows(False)                                 # the pair are far above the sheet

        self.bed("bed_space", carry=True)
        self.bed_gain("music", BED_TRIM, ramp=0.0)          # as S18A left it
        self.cut_to(phi=30 * DEG, theta=-203.3 * DEG, focal=18.0, frame_center=FAR, width=12.0)
        w.folk.fade_with_veil(1.0)                         # its points draw over the veil
        self.part_open()
        self.beat(1.2)

        # ── ¶ 13. The Metropolis ───────────────────────────────────────────────────────────
        v = p(380.0, -170.0, -390.0)
        tint = m.interpolate_color(st.STONE, st.EDGE, 0.5)
        sweep = m.LaggedStart(*(s_.animate(rate_func=m.there_and_back, run_time=1.0)
                                .set_stroke(tint) for s_ in w.strips),
                              lag_ratio=0.25, run_time=3.0)
        self.line("s18.053",
                  w.hall.animate(run_time=1.0).set_stroke(st.EDGE, opacity=0.9),
                  m.AnimationGroup(pearl.animate(run_time=11.0).shift(v),
                                   square.animate(run_time=11.0).shift(v),
                                   self.pan(FAR + v, run_time=11.0),
                                   self.tilt(15 * DEG, theta=-195 * DEG, run_time=11.0)),
                  sweep,
                  cues=("afar off I saw an immense Polygonal structure",
                        "the General Assembly Hall of the States of Flatland",
                        "dense lines of Pentagonal buildings at right angles to each other"))
        self.line("s18.054", self.tilt(10 * DEG, theta=-195 * DEG, run_time=2.4),
                  cues=("approaching the great Metropolis",))

        # ── ¶ 14. The first hour of the year 2000 ──────────────────────────────────────────
        self.bed("bed_council", fade=4, gain=COUNCIL_GAIN)
        self.line("s18.055a", m.AnimationGroup(swell(pearl),
                                               square.turn_to(SOUTH, speed=1.3 * fg.TURN)),
                  cues=("Here",))
        year = dg.counter(2000, p(0, 0), commas=False, shot=cards.SCREEN, align="right")
        year.shift(p(SCREEN_W / 2 - 0.6 - year.get_right()[0], SCREEN_H / 2 - 0.6
                     - year.get_center()[1]))
        flash = self._flash(year)
        show_year = self._screen_hidden(year)
        self.line("s18.055b",
                  m.AnimationGroup(self.tilt(0.0, theta=-90 * DEG, focal=325.0, run_time=7.0),
                                   self.zoom(130.0, CH, run_time=7.0),
                                   pearl.animate(run_time=7.0).move_to(SPC),
                                   square.animate(run_time=7.0).move_to(SQC)),
                  show_year,
                  cues=("said my Guide", "the two thousandth year of our era"))
        self.bed("murmur", layer="ambience", gain=MURMUR_GAIN, depth=6,
                 at=self.word_time("It was now morning"))

        def jump(value: int) -> m.Animation:
            return instant(lambda: year.set_value(value))

        def blink() -> m.Animation:
            return fade_paint(flash, 1.0, run_time=0.5, rate_func=m.there_and_back)

        self.line("s18.057a",
                  m.AnimationGroup(self.zoom(40.0, CH, run_time=3.0), self._focal(100.0, 3.0)),
                  m.AnimationGroup(*(c.luster_to(1.08, run_time=0.8) for c in council)),
                  cues=("the highest Circles of the realm", "in solemn conclave"))
        living = [*council, brother]
        ghost1 = m.VGroup(*(f.hypothetical() for f in living))
        ghost0 = m.VGroup(*(f.hypothetical() for f in living))

        def precedent(ghost: m.VGroup) -> m.Animation:
            """The dashed Council of an earlier millennium in register: the living one
            dissolves into it and back (laid over a bright edge, even a dimmed one, a 1.5 px
            dashed line cannot be seen)."""
            return m.AnimationGroup(
                m.Succession(m.FadeIn(ghost, run_time=0.4), m.Wait(0.5),
                             m.FadeOut(ghost, run_time=1.0)),
                *(m.Succession(f.vanish(run_time=0.4), m.Wait(0.5), f.appear(run_time=1.0))
                  for f in living))

        self.line("s18.057b",
                  m.AnimationGroup(jump(1000), blink(), precedent(ghost1)),
                  m.AnimationGroup(jump(0), blink(), precedent(ghost0),
                                   m.Succession(m.Wait(1.25), jump(2000))),
                  cues=("the year 1000", "the year 0"))

        # ── ¶ 15. The minutes, read by the brother ─────────────────────────────────────────
        sh17 = st.Shot(17.0)
        corners = brother.vertices()
        equal = dg.equal_marks(corners, count=1, shot=sh17)
        rights = [dg.angle_mark(corners[i], corners[i - 1], corners[(i + 1) % 4], radius=0.17,
                                shot=sh17) for i in range(4)]
        for mk in (equal, *rights):
            mk.set_stroke(st.EDGE, opacity=0.9)
        self.line("s18.058",
                  m.AnimationGroup(self.zoom(17.0, p(0, 7.6), run_time=2.5),
                                   self._focal(40.0, 2.5)),
                  m.AnimationGroup(*(m.Create(x, run_time=0.8) for x in (equal, *rights))),
                  m.AnimationGroup(fade_out([equal, *rights], 0.6),
                                   m.Indicate(w.minutes, color=st.EDGE, scale_factor=1.0)),
                  cues=("my brother", "a perfectly Symmetrical Square",
                        "the Chief Clerk of the High Council"))
        self.line("s18.059", w.minutes.animate(run_time=0.8).set_stroke(st.EDGE, opacity=1.0),
                  cues=("recorded on each occasion",))
        # the year readout goes while the minutes are read: in this frame, at the vantage, and
        # over the leap the Chamber's north-east wall runs through the top right corner; it
        # comes back with the plan view of s18.073a, where the year matters again
        self.line("s18.060a",
                  m.AnimationGroup(self.zoom(65.0, p(-21.2, 0.0), run_time=8.0),
                                   self._focal(162.5, 8.0), fade_paint(year, 0.0, run_time=0.8)),
                  cues=("Whereas the States",), speaker=brother)
        # the resolution, in the screen layer's left half (the open floor west of the Chamber)
        law = respaced(cards.official("Resolved by the Grand Council", ARTICLES, width=7.0,
                                      shot=cards.SCREEN))
        law.shift(p(-SCREEN_W / 2 + 0.3 - law.get_left()[0], -law.get_center()[1]))
        x_icon = float(law.get_right()[0]) + 0.5      # clear of the text and of the wall
        groups = []
        for art, kinds in zip(law.articles,
                              ((("specimen:3", {"side": 0.5, "heading": NORTH}),
                                ("specimen:20", {"side": 0.5, "heading": NORTH})),
                               (("tradesman", {"R": 0.24}),),
                               (("square", {"R": 0.24}), ("pentagon", {"R": 0.24})),
                               (("hexagon", {"R": 0.24}), ("priest", {"R": 0.25})))):
            figs = [icon(k, **kw) for k, kw in kinds]
            cy = float(art.get_center()[1])
            if kinds[0][0].startswith("specimen"):
                for f, dx in zip(figs, (-0.16, 0.16)):
                    f.move_to(p(x_icon + dx, cy))
            elif len(figs) == 1:
                figs[0].move_to(p(x_icon, cy))
            else:
                for f, dy in zip(figs, (0.32, -0.32)):
                    f.move_to(p(x_icon, cy + dy))
            groups.append(m.VGroup(art, *figs))
        show_head = self._screen_hidden(law.heading)
        shows = [self._screen_hidden(g) for g in groups]
        # the injunctions go out: four dashed lines from the Chamber's west wall across the
        # open floor to the frame's edge, toward the districts (the Chamber's two doors lie at
        # the top and bottom edges of this frame, where lines from them would show for less
        # than a unit; the heading, above, is 2.5 u clear of the highest)
        starts = [p(-17.0, 6.0), p(-17.8, 2.0), p(-17.8, -2.0), p(-17.0, -6.0)]
        ends = [p(-56.0, 12.0), p(-56.0, 4.0), p(-56.0, -4.0), p(-56.0, -12.0)]
        injunctions = [st.dashed(a, b) for a, b in zip(starts, ends)]
        self.line("s18.060b",
                  show_head,
                  m.Succession(m.LaggedStart(*(m.Create(x) for x in injunctions), lag_ratio=0.15,
                                             run_time=2.0),
                               fade_out(injunctions, 0.8)),
                  brother.speak(),
                  cues=("resolved by the Grand Council",
                        "special injunctions be sent to the Prefects", "such misguided persons"),
                  speaker=brother)
        self.line("s18.060c", shows[0], shows[1],
                  cues=("to destroy all such as were Isosceles of any degree",
                        "to scourge and imprison any regular Triangle"), speaker=brother)
        self.line("s18.060d", shows[2], shows[3],
                  w.minutes.animate(run_time=0.8).set_stroke(st.STONE, opacity=0.7),
                  cues=("any Square or Pentagon", "any one of higher rank",
                        "judged by the Council"), speaker=brother, pause=0.6)
        # the panel fades in the last 0.6 s of the paragraph's 1.2 s pause, before the cut:
        # faded with s18.061a, it lay over the vantage's figures for 0.6 s (bible § 7.7). The
        # beat holds the frame still, since s18.060d's breath ends with its own pause; a fresh
        # 0.6 s breath here nudged the Chamber 4.4 px (1080p) in the 0.27 s before the cut
        panel = [law.heading, *groups]
        self.beat(0.6, *(fade_paint(x, 0.0, run_time=0.6) for x in panel), breathe=False)
        for x in panel:
            self.remove_from_screen(x)

        # ── ¶ 16. "You hear your fate"; the leap ───────────────────────────────────────────
        self.cut_to(phi=35 * DEG, theta=-90 * DEG, focal=18.0, frame_center=VANTAGE, width=28.0)
        self.line("s18.061a", swell(pearl), cues=("You hear",))
        pulses = []
        for _ in range(3):
            pulses.append(m.AnimationGroup(*(c.luster_to(1.25, run_time=0.25) for c in council)))
            pulses.append(m.AnimationGroup(*(c.luster_to(1.08, run_time=0.25) for c in council)))
        self.line("s18.061b", m.Succession(*pulses), cues=("for the third time",))
        self.line("s18.062",
                  m.AnimationGroup(swell(pearl),
                                   m.Succession(brother.luster_to(1.3, run_time=0.4),
                                                brother.luster_to(1.0, run_time=0.6))),
                  cues=("Death or imprisonment",))
        self.line("s18.063", square.speak(), square.luster_to(1.3),
                  cues=("Not so", "make a child understand it"))
        self.line("s18.064", m.Succession(jolt(square), jolt(square), square.luster_to(1.0)),
                  cues=("descend at this moment",))
        self.line("s18.065a", swell(pearl), cues=("Not yet",))
        self.line("s18.065b")
        self.line("s18.065c", pearl.animate(run_time=3.0).move_to(p(0, 0, 4.0)),
                  square.luster_to(0.95),
                  cues=("perform my mission", "Stay thou there in thy place"))
        # the frame comes down with the pearl (begun on "into the sea", after the drop, the zoom
        # left his lowest pixels below the frame's edge for 0.6 s)
        self.line("s18.068",
                  m.AnimationGroup(pearl.animate(rate_func=m.rush_into, run_time=1.5)
                                   .move_to(p(0, 0, 0.62)),
                                   self.zoom(24.0, p(0, 1, 1), run_time=3.0)),
                  cues=("he leaped with great dexterity",))
        # the pearl's own shadow, sharp, from his entry into the plane, deepening under the
        # splash. Switched on before s18.068, it popped onto the floor in a held frame, and while
        # the camera held still ManimGX's export refreshed only the macroblocks round the falling
        # pearl, so the shadow he cast from z 4 stayed until the zoom began. Switched on with
        # s18.069a, it still darkened in one frame (3,031 px at 1080p), so the sun, which casts
        # no shadow while the rig is focused, hands its light to the spot over the line's first
        # 0.5 s. Both shine from the key's direction, so the floor keeps its light and only the
        # shadow grows; the line breathes, so the whole frame is drawn anew through the handover
        rig.focus(CH, 40.0)
        rig.shadows(True)
        level = rig.key_level
        rig.spot.intensity, rig.key.intensity = 0.0, level
        handover = (rig.set(key=level, run_time=0.5),
                    m.Transform(rig.key, keys=(None, lambda c: c.set(intensity=0.0)),
                                run_time=0.5, rate_func=m.smooth))
        self.sting("arrive", gain=ARRIVE_GAIN)
        self.bed_stop("ambience", fade=2)
        self.line("s18.069a",
                  m.AnimationGroup(pearl.animate(run_time=1.2).move_to(p(0, 0, 0.45)),
                                   dg.rings(CH, count=3, r0=0.4, r1=6.0, run_time=0.95, gap=0.2,
                                            opacity=0.4),
                                   *handover))
        self.line("s18.069b")
        self.line("s18.069c",
                  m.AnimationGroup(pearl.animate(run_time=1.5).move_to(p(0, 0, 0.25)),
                                   self.zoom(36.0, p(0, -6, 0), run_time=3.0),
                                   self.tilt(40 * DEG, run_time=3.0)),
                  speaker=section)

        # ── ¶ 17. Six policemen close on nothing ───────────────────────────────────────────
        homes = {id(c): c.centroid() for c in w.younger}
        back = [m.AnimationGroup(c.walk_to(c.centroid() + 0.8 * unit(c.bearing), turn=False,
                                           speed=1.6), c.eye_to(1.4))
                for c in w.younger]
        self.line("s18.070",
                  m.AnimationGroup(*back),
                  pearl.animate(run_time=1.5).move_to(p(0, 0, 0.0)),
                  cues=("start back in manifest horror", "circular section widened"))

        def rim(q: fg.Figure, r: float) -> np.ndarray:
            """Where a policeman's centroid stands with his apex `r` from the center."""
            return CH + (r + apex_reach(q)) * unit(q.bearing)

        self.line("s18.071",
                  m.AnimationGroup(m.Succession(pres.eye_to(1.5, run_time=0.2),
                                                pres.eye_to(1.0, run_time=0.4)),
                                   pres.speak(rings=1)),
                  m.LaggedStart(*(q.appear(run_time=0.6) for q in police), lag_ratio=0.1),
                  m.AnimationGroup(*(q.walk_to(rim(q, R_PEARL), speed=6.5, turn=False)
                                     for q in police)),
                  cues=("a sign from the presiding Circle", "six Isosceles of a low type",
                        "rushed upon the Sphere"))
        self.sting("scuffle", at=self.word_time("rushed"))
        self.line("s18.072a", m.AnimationGroup(*(q.speak() for q in police)))
        self.line("s18.072b")
        r_still = fg.Section.radius_at(0.35)

        def follow(r: float, seconds: float) -> list[m.Animation]:
            out_ = []
            for q in police:
                d = float(np.linalg.norm((rim(q, r) - q.centroid())[:2]))
                out_.append(q.walk_to(rim(q, r), speed=max(d / seconds, 0.01), turn=False))
            return out_

        jostle = m.AnimationGroup(*(m.AnimationGroup(
            q.speak(), q.animate(rate_func=m.there_and_back, run_time=0.4)
            .shift(-0.05 * unit(q.bearing))) for q in police))
        hold_on = m.AnimationGroup(pearl.animate(run_time=0.8).move_to(p(0, 0, 0.35)),
                                   *follow(r_still, 0.8))
        self.line("s18.072c",
                  jostle,
                  hold_on,
                  m.AnimationGroup(pearl.animate(run_time=0.5).move_to(p(0, 0, 0.62)),
                                   *(q.walk_to(rim(q, 0.1), speed=max(float(np.linalg.norm(
                                       (rim(q, 0.1) - rim(q, r_still))[:2])) / 0.5, 0.01),
                                       turn=False) for q in police)),
                  pearl.animate(run_time=1.2).move_to(p(0, 0, 3.0)),
                  cues=("No; yes", "we have him still", "going", "gone"))
        self.sting("depart", at=self.word_time("going"))

        # ── ¶ 18. The secret archives ──────────────────────────────────────────────────────
        pearl.move_to(SPC)
        rig.shadows(False)
        rig.unfocus()
        self.cut_to(phi=0.0, theta=-90 * DEG, focal=100.0, frame_center=CH, width=40.0)
        self.line("s18.073a",
                  m.AnimationGroup(*(m.AnimationGroup(c.walk_to(homes[id(c)], turn=False,
                                                                speed=0.6), c.eye_to(1.0))
                                     for c in w.younger),
                                   fade_paint(year, 1.0, run_time=0.6)),
                  speaker=pres)
        self.line("s18.073b")

        def replay() -> m.Animation:
            ghosts = []
            for q in police:
                g = fg.make("police_low", heading=q.bearing + np.pi).move_to(
                    14.0 * unit(q.bearing)).hypothetical()
                star = q.centroid()
                d = float(np.linalg.norm((star - g.centroid())[:2]))
                ghosts.append(m.Succession(m.FadeIn(g, run_time=0.25),
                                           g.walk_to(star, speed=d / 1.8, turn=False),
                                           m.FadeOut(g, run_time=0.4)))
            return m.AnimationGroup(*ghosts)

        self.line("s18.073c",
                  m.AnimationGroup(jump(1000), blink(), replay()),
                  m.AnimationGroup(jump(0), blink(), replay(),
                                   m.Succession(m.Wait(2.4), jump(2000))),
                  cues=("the secret archives", "the last two millennial commencements"),
                  speaker=pres)
        # the zoom out first (at width 40 the doors, 17.4 u from the center, are out of frame),
        # and back in over the paragraph's 1.2 s pause, before the guard walk: a zoom's restroke
        # stops a figure walking in its play, and in the wide view the pair hovering over the
        # Chamber's north side show where the north guard would pass under them
        self.line("s18.074",
                  m.AnimationGroup(self.zoom(68.0, CH, run_time=1.8), self._focal(170.0, 1.8)),
                  m.Succession(w.chamber.shut("n"), m.Wait(0.15), w.chamber.shut("s")),
                  cues=("say nothing of these trifles", "outside the Cabinet"), speaker=pres,
                  pause=0.0)
        self.beat(1.2, m.AnimationGroup(self.zoom(40.0, CH, run_time=1.2),
                                        self._focal(100.0, 1.2)))

        # ── ¶ 19. The gags; "a happy New Year"; the brother condemned ──────────────────────
        # the guard come in at the two doors to the frame's edge (no breath, which would cut
        # them), then close on the six: a dogleg that keeps 0.75 u from the President, his
        # Clerk, and the Counselor at -90° (straight from a door, a guard would brush them)
        enter = [m.Succession(g.appear(run_time=0.3), g.walk_to(q, speed=6.0))
                 for g, q in zip(guards, GUARD_WAY)]
        self.line("s18.075",
                  pres.speak(reach=1.8),
                  m.AnimationGroup(w.chamber.open("n"), w.chamber.open("s"), *enter),
                  cues=("Raising his voice", "summoned the guard"), breathe=False)
        gags = [Gag(q) for q in police]
        self.line("s18.076",
                  m.AnimationGroup(*(g.walk_to(q, speed=6.0) for g, q in zip(guards, GUARD_NEAR))),
                  m.Succession(m.Wait(1.3), m.AnimationGroup(
                      *(m.FadeIn(b, run_time=0.4) for b in gags),
                      *(q.eye_to(0.2, run_time=0.6) for q in police))),
                  cues=("Arrest the policemen", "gag them"), speaker=pres)
        self.line("s18.078", self._led_out(police, guards), pres.eye_to(1.2),
                  cues=("consigned to their fate", "again addressed the Counselors"),
                  breathe=False)
        self.remove(*police, *guards, *gags)
        self.line("s18.079",
                  m.AnimationGroup(*(c.luster_to(1.15, run_time=0.8) for c in council)),
                  blink(),
                  cues=("the business of the Council being concluded", "a happy New Year"),
                  speaker=pres)
        cell_c = p(0.0, 4.0)
        pent = m.Polygon(*(cell_c + 1.8 * unit(NORTH + k * 2 * np.pi / 5) for k in range(5)))
        cell = dg.dashed_copy(pent, opacity=0.5)
        # "perpetual imprisonment": the brother, dimmed, steps forward to his place (the zoom
        # has ended 6 s before, so it cannot stop the walk)
        self.line("s18.080a",
                  m.Succession(*(pres.speak() for _ in range(3))),
                  m.AnimationGroup(self.zoom(16.0, p(0, 6.3), run_time=3.0), self._focal(40.0, 3.0)),
                  m.AnimationGroup(brother.walk_to(cell_c, speed=2.2),
                                   brother.eye_to(0.6, run_time=1.0)),
                  cues=("at some length", "most unfortunate brother", "perpetual imprisonment"))
        self.sting("st_sentence", at=self.word_time("perpetual imprisonment"))
        # two of the guard, come in by the south door while the frame held the President and
        # his Clerk, wait just below it (out of frame); they take their places on either side
        # of him (heading South, where S19A finds them), and only then does the dashed cell
        # draw itself round the three: nobody walks through its line. Everything has stopped
        # 1.5 s before the camera moves on "his life would be spared" (a zoom's restroke
        # stops a figure walking in its play)
        warders = [fg.make("police_good", heading=NORTH).move_to(p(x, 0.5)) for x in (-1.5, 1.5)]
        self.add(*warders)
        walks = m.AnimationGroup(
            warders[0].walk_to(p(0.0, 2.7), speed=3.0, end_heading=SOUTH),
            m.Succession(warders[1].walk_to(p(1.5, 5.3), speed=4.0),
                         warders[1].walk_to(p(0.0, 5.3), speed=4.0, turn=False),
                         warders[1].turn_to(SOUTH, speed=2 * fg.TURN)),
            m.Succession(m.Wait(3.3), m.Create(cell, run_time=1.2)))
        self.line("s18.080b",
                  walks,
                  m.AnimationGroup(self.tilt(35 * DEG, theta=-90 * DEG, run_time=4.0),
                                   self.zoom(28.0, VANTAGE, run_time=4.0)),
                  cues=("but added his satisfaction", "his life would be spared"))
        self.part_close()

    def _led_out(self, police: list[fg.Figure], guards: list[fg.Figure]) -> m.Animation:
        """s18.078: the guard lead the six out in a file by the south side, through the gap
        between the Counselors at -90° and -120° (the one in front of the south door would
        stand in a straight way out), and out of the frame (script: "in a file").

        The needles first step back 0.68 u from their star (turning there, a needle would
        sweep through its neighbors), then all ten turn together toward the gap, then go
        through it one after another, one arriving there every `FILE_GAP` s at `FILE_SPEED`,
        each on a straight line through it (no turn there). Built after s18.076, from where
        everyone stands; each walk is written from the pose it sets off from (`planned`).
        Checked with a simulation of the motions as ManimGX plays them (each written run time,
        the path planned when it begins), outline to outline: at least 0.35 u between any two
        of them while they turn, 0.45 u while they walk, and 1.4 u from the Counselors; the
        last leaves the frame 12.4 s after the cue.

        Returns:
            One group of `Succession`s (a figure's walks in a play must be chained).
        """
        gap = CH + 10.0 * unit(EXIT_BEARING)
        order = [guards[2], police[4], police[3], police[5], guards[3], police[2], police[0],
                 police[1], guards[0], guards[1]]
        t_step, t_turn = 0.49, 1.0
        plans = []
        for f in order:
            c = f.centroid()
            steps: list[m.Animation] = []
            if any(f is q for q in police):
                c1 = CH + 1.45 * unit(f.bearing)
                steps.append(f.walk_to(c1, speed=1.4, turn=False))
            else:
                c1 = c
                steps.append(m.Wait(t_step))
            d = gap - c1
            h1 = math.atan2(d[1], d[0])
            turn = f.turn_to(h1, speed=2 * fg.TURN)
            steps.append(turn)
            # the turn's own run time: a turn of nothing (the needle at 75°, already facing the
            # gap) is skipped in 1 ms, not MIN_TURN, and its walk set off 0.4 s early
            if t_turn - float(turn.run_time) > 1e-3:
                steps.append(m.Wait(t_turn - float(turn.run_time)))
            dist = float(np.linalg.norm(d[:2]))
            end = gap + FILE_BEYOND * d / dist
            lead = sum(float(a.run_time) for a in steps)
            plans.append((f, steps, end, c1, h1, lead,
                          _reach_time(dist + FILE_BEYOND, dist, FILE_SPEED)))
        t0 = plans[0][5] + plans[0][6]
        out = []
        for k, (f, steps, end, c1, h1, lead, tt) in enumerate(plans):
            wait = t0 + k * FILE_GAP - tt - lead
            if wait > 1e-3:
                steps.append(m.Wait(wait))
            # written at the gap's heading where it sets off: written from where it stood, its
            # run time held a turn at fg.TURN that it never makes, and the walk was stretched by
            # up to 2 s (two needles walked through the guard ahead of them)
            steps.append(planned(f, c1, h1,
                                 lambda f=f, end=end: f.walk_to(end, speed=FILE_SPEED)))
            out.append(m.Succession(*steps))
        return m.AnimationGroup(*out)
