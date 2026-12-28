"""§ 17, How the Sphere, having in vain tried words, resorted to deeds.

script/s17.md, one part, `S17` (s17.000 to s17.061), a `TiltScene`: flat (phi 0) until "thrice"
in s17.061, where the camera tilts out of the plane for the first time since the prologue and the
Square rises out of it; then a cut to black.

What it shows, paragraph by paragraph: the charge that meets nothing (the section shrinking under
his corner in place, the strip's segment shortening to a point); the voice from nowhere and
"Deeds, and not words"; the locked cupboard seen from above, the Sphere coming down inside it and
taking a tablet; the tablet on the floor in the far corner; the side view grown into a plate in
the manner of p. 79 (solid things are flat marks on one line; the higher, the more one sees); the
ascent tour (the neighbor Hexagon's family, the Theater emptying, a Circle at his books); the
touch in the stomach; the pinning wished for and tried; the household stirring and the Wife
coming; the Sphere swelling back; "Once, twice, thrice! 'Tis done!".

The § 17 motif is the side view (`SideView`, scene code for the script's `dg.elevation`,
docs/library.md § 19): the plane edge-on in a screen-layer inset, the Sphere's circle at his true
height (read from `Section.height()` every frame), the things he is over as marks on the line.

Draft:  python tools/draft.py S17          (the 3D render: frames, storyboards)
Flat:   python tools/flat_check.py S17     (inspect on the flat preview: judge the flat stretches)
Mix:    python tools/check_mix.py S17
"""

from __future__ import annotations

import math
from typing import Any, Callable

import numpy as np
import manimgx as m

from flatland import cards
from flatland import chroma
from flatland import diagram as dg
from flatland import figures as fg
from flatland import sfx
from flatland import style as st
from flatland import world
from flatland.scene import TiltScene
from flatland.sight import FOG_CLEAR, Thing
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180

# ── places (script/s17.md, Conventions; house units from the house's center) ──────────────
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


R_S = 0.591                           # the Sphere (bible § 2.1)
SP = H(1.45, 3.80)                    # his spot, the section's center at the first frame
H0 = 56 * DEG                         # the Square's heading at the first frame (toward SP)
SQ0 = H(0.84, 2.90)                   # the Square at the first frame (§ 16's TOUCH)
SQC = H(1.35, 4.05)                   # at the cupboard, heading 135°
TF = H(1.80, 3.60)                    # where the tablet lies on the floor (north-south, 0.26 u)
# taking it up: his front corner on the tablet's north end, heading −20°, so the tablet hangs
# whole below his corner (the script's H(1.446, 3.954) at −45° laid his east side along the
# north-south tablet and hid half of it); 0.23 u clear of the section at CN, 0.41 u of the
# open door, 0.44 u of the walls
H_TAKE = -20 * DEG
SQT = TF + p(0.0, 0.13) - 0.5 * p(math.cos(H_TAKE), math.sin(H_TAKE))   # H(1.330, 3.901)
CN = H(1.65, 2.75)                    # the study's south-east corner: where he reappears
SQ7 = H(0.95, 3.95)                   # the touch in the stomach, heading −60° (toward CN)
SQ9 = H(1.10, 3.69)                   # pinning him at CN, his corner on the full rim
WD = H(1.40, 1.45)                    # the Wife outside the study's door, heading NORTH
GL = H(0.21, 3.60)                    # the empty half-hour glass (§ 15, § 16)
BLANK = SP - 0.5 * u(H0) + 0.25 * u(H0)   # s17.004: where he overshoots to, H(1.31, 3.59)
PRIEST_AT = H(-0.72, 2.66)            # s17.002's imagined Circle (the Hall's empty north corner)
NINE_AT = H(1.75, 2.55)               # s17.007's memory of 3² = 9
WIFE_OUT = H(3.30, 0.25)              # s17.045: the Wife at the Women's passage's west mouth
WIFE_A = H(2.10, 1.00)                # s17.048a, s17.048b: her way across the Hall
WIFE_B = H(1.80, 1.25)
H_PIN = -60 * DEG                     # the Square's heading toward CN

STUDY_CLOSE = H(1.00, 3.20)           # st.CLOSE (§ 15, § 16)
STUDY_ROOM = H(1.10, 3.60)            # st.ROOM: the study and the top band above the roof's apex
CUPBOARD_CLOSE = H(0.75, 4.20)        # st.CLOSE: the whole cupboard and the Square below it
STUDY_HALL = H(1.60, 1.90)            # st.ROOM: the study, the Hall, the Wife's apartment
STRUGGLE = H(1.30, 3.30)              # 6.4 u: the struggle, the side view clear of the roof
W_STRUGGLE = 6.4
NEIGHBORS = p(-558.0, 44.5)           # width 50: the Square's house and the neighbor's
QUARTER = p(-552.0, 84.0)             # width 190: the quarter, the Theater at the top

# the side view's corners and the readout (screen units: a frame 14.222 × 8 on the origin)
SCREEN_W, SCREEN_H = 8.0 * 16 / 9, 8.0
PX = SCREEN_H / 1080.0                # a master pixel in screen units


# ── small helpers ─────────────────────────────────────────────────────────────────────────
def _straight(anchors: np.ndarray) -> np.ndarray:
    """Cubic control points of a polyline (four per segment)."""
    a = np.asarray(anchors, float)
    if len(a) < 2:
        return np.repeat(a[:1], 4, axis=0) if len(a) else np.zeros((4, 3))
    p0, p1 = a[:-1], a[1:]
    th = np.array([0.0, 1 / 3, 2 / 3, 1.0])[None, :, None]
    return (p0[:, None, :] + th * (p1 - p0)[:, None, :]).reshape(-1, 3)


def _segments(pairs: list[tuple[np.ndarray, np.ndarray]]) -> np.ndarray:
    """Cubic points of disjoint straight segments (each its own subpath)."""
    if not pairs:
        return np.zeros((4, 3))
    return np.concatenate([_straight(np.array([a, b])) for a, b in pairs])


def _dashes(poly: np.ndarray, on: float, off: float) -> list[tuple[np.ndarray, np.ndarray]]:
    """A polyline cut into straight dashes `on` long, `off` apart (its ends are dashes)."""
    P = np.asarray(poly, float)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    L = float(s[-1])
    if L < 1e-9:
        return []
    period = on + off
    n = max(1, int(round((L + off) / period)))
    k = L / max(1e-9, n * period - off)  # stretch the pattern to a whole number of dashes
    out = []
    for i in range(n):
        a0, a1 = i * period * k, min(L, (i * period + on) * k)
        q0 = np.array([np.interp(a0, s, P[:, j]) for j in range(3)])
        q1 = np.array([np.interp(a1, s, P[:, j]) for j in range(3)])
        out.append((q0, q1))
    return out


def _circle(center: np.ndarray, r: float, n: int = 64, a0: float = 0.0,
            a1: float = 2 * np.pi) -> np.ndarray:
    t = np.linspace(a0, a1, n + 1)
    return np.column_stack([center[0] + r * np.cos(t), center[1] + r * np.sin(t), np.zeros(n + 1)])


def _ellipse(center: np.ndarray, a: float, b: float, t0: float, t1: float,
             n: int = 32) -> np.ndarray:
    t = np.linspace(t0, t1, n + 1)
    return np.column_stack([center[0] + a * np.cos(t), center[1] + b * np.sin(t), np.zeros(n + 1)])


def _mix(c0: Any, c1: Any, t: float) -> m.ManimColor:
    return m.interpolate_color(m.ManimColor(c0), m.ManimColor(c1), float(np.clip(t, 0.0, 1.0)))


def _rim_rate(h0: float, h1: float) -> Callable[[float], float]:
    """The share of a rim-following move done at time t (0 to 1) of a linear pass from h0 to
    h1: the section's radius sqrt(R² − h²) changes as h moves, so the corner pressed on it
    keeps contact."""
    r0, r1 = Section_r(h0), Section_r(h1)
    span = r1 - r0

    def rate(t: float) -> float:
        if abs(span) < 1e-9:
            return 0.0
        h = h0 + (h1 - h0) * float(np.clip(t, 0.0, 1.0))
        return (Section_r(h) - r0) / span

    return rate


def Section_r(h: float) -> float:  # noqa: N802 - mirrors fg.Section.radius_at
    """The section's radius at height h."""
    return math.sqrt(max(0.0, R_S * R_S - h * h))


def _pulse_rate(t: float) -> float:
    """Up quickly and down slowly (a pulse of light: 0.15 s up, 0.4 s down at 0.55 s)."""
    t = float(np.clip(t, 0.0, 1.0))
    k = 0.27
    return t / k if t < k else 1.0 - (t - k) / (1.0 - k)


def _shudder_rate(hz: float, run_time: float) -> Callable[[float], float]:
    """A tremor: a sine at `hz` under an envelope that rises and falls (−1 to 1)."""

    def rate(t: float) -> float:
        t = float(np.clip(t, 0.0, 1.0))
        env = math.sin(math.pi * t)
        return env * math.sin(2 * math.pi * hz * run_time * t)

    return rate


# ── the side view (scene code for the script's `dg.elevation`, docs/library.md § 19) ──────
def _new_path(z: float) -> m.VMobject:
    vm = m.VMobject()
    vm.set_points(_straight(np.array([p(0.0, 0.0), p(0.01, 0.0)])))
    vm.set_fill(opacity=0.0)
    vm.set_stroke(st.STONE, width=0.0, opacity=0.0)
    vm.joint_type = m.LineJointType.ROUND
    vm.set_z_index(z)
    return vm


def _truncate(poly: np.ndarray, g: float) -> np.ndarray:
    """The first share `g` of a polyline's length."""
    P = np.asarray(poly, float)
    if g >= 1.0 - 1e-9 or len(P) < 2:
        return P
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    x = max(0.0, float(g)) * s[-1]
    k = int(np.searchsorted(s, x, side="right"))
    k = min(max(k, 1), len(P) - 1)
    q = np.array([np.interp(x, s, P[:, j]) for j in range(3)])
    return np.vstack([P[:k], q])


class SideView:
    """The reader's view of the Sphere: the plane edge-on in the screen layer (script/s17.md,
    the side view; LR1), as a live screen-layer group redrawn every frame.

    Layout: a 520 × 220 px inset whose corner is 60 px from the frame's top and left (or right)
    edges, the plane a `STONE` line 440 px long 128 px below the inset's top, 85 px to a unit;
    or the plate of ¶ 5, the same members 2.8 times the size about a line 150 px below the
    frame's middle. Marks on the line: the Square (`GOLD`, his outline's extent east and west),
    the cupboard's two ticks (`STONE`), its boxes and tablets (`EDGE`), the tablet carried, and
    the tablet on the floor. The Sphere's circle has his true height (`Section.height()`) and
    his place east and west (the section's center); where the line cuts it, the section as a
    flat ellipse (`PEARL`, upper half dashed). The plate's own drawings are *extras*: polylines
    in the plate's screen units, each with its opacity, the share of its length drawn, a lift,
    and a squash onto a line, all in the state.

    State lives in `self.st` and is changed by procedures (`to`, `set`), which the updater
    reads: nothing tweens the group, so the frame's moves never fight the updater, and nothing
    shows before its moment. Every member sits above the cover (z 20.6 to 20.9, LR6).

    Attributes:
        st: The state: `vis` (all), `lay` (0 top left, 1 top right), `plate` (0 inset, 1 plate),
            `follow` (the height read from the section; else `h`), `dash` (the circle dashed),
            `hi` (line and circle toward `EDGE`), `hisq` (the Square's mark brightening),
            `wob` (the circle's tremor), `circ` (the circle shown), `ext` (the plate's line
            out to the frame's edges), `ticks`, `boxes`, `tab0`, `tab1`, `carry`, `floor`
            (the marks' opacities); for each extra `<name>.a`, `.g`, `.dy`, `.sq`.
    """

    SCALE = 85.0
    PLATE = 2.8

    def __init__(self, scene: TiltScene, section: fg.Section, square: fg.Figure,
                 *, x0: float = 1.0) -> None:
        self.scene, self.section, self.square = scene, section, square
        self.x0 = float(x0)
        self.st: dict[str, float] = dict(
            vis=0.0, lay=0.0, plate=0.0, follow=1.0, h=0.0, dash=0.0, hi=0.0, hisq=0.0,
            wob=0.0, circ=1.0, ext=0.0, ticks=0.35, boxes=0.0, tab0=0.0, tab1=0.0, carry=0.0,
            floor=0.0)
        self.asleep = True
        self.attached = False
        self.extras: dict[str, dict[str, Any]] = {}
        self.labels: dict[str, tuple[m.Mobject, np.ndarray]] = {}
        self.line, self.ext, self.ticks = _new_path(20.6), _new_path(20.6), _new_path(20.6)
        self.boxes, self.tab0, self.tab1 = _new_path(20.7), _new_path(20.7), _new_path(20.7)
        self.carry, self.floor, self.sq = _new_path(20.7), _new_path(20.7), _new_path(20.75)
        self.far, self.near = _new_path(20.8), _new_path(20.8)
        self.circle, self.dcircle = _new_path(20.9), _new_path(20.9)
        self.group = m.VGroup(self.line, self.ext, self.ticks, self.boxes, self.tab0, self.tab1,
                              self.carry, self.floor, self.sq, self.far, self.near, self.circle,
                              self.dcircle)
        for vm in self.group.submobjects:
            vm.set_z_index(float(vm.z_index))

    def extra(self, name: str, polys: list[np.ndarray], *, dashed: bool = False,
              color: Any = st.STONE, px: float = 1.5, about: float | None = None,
              z: float = 20.65, closed: bool = False) -> None:
        """A drawing of the plate (before `attach`): polylines in screen units, hidden; its
        state `<name>.a` (opacity), `.g` (share drawn, 1), `.dy` (lift), `.sq` (squash onto
        the line y = `about`)."""
        if self.attached:
            raise RuntimeError("SideView.extra: define the extras before attach()")
        vm = _new_path(z)
        self.group.add(vm)
        self.extras[name] = dict(vm=vm, polys=[np.asarray(q, float) for q in polys],
                                 dashed=dashed, color=color, px=px, about=about, closed=closed)
        self.st.update({f"{name}.a": 0.0, f"{name}.g": 1.0, f"{name}.dy": 0.0, f"{name}.sq": 0.0})

    def label(self, name: str, mob: m.Mobject, at: np.ndarray) -> None:
        """A text of the plate (before `attach`), centered at `at` (screen units), hidden; its
        opacity is the state `<name>.a`."""
        if self.attached:
            raise RuntimeError("SideView.label: define the labels before attach()")
        mob.set_z_index(20.72)
        mob.set_fill(opacity=0.0)
        self.group.add(mob)
        self.labels[name] = (mob, np.asarray(at, float))
        self.st[f"{name}.a"] = 0.0

    # ── geometry ────────────────────────────────────────────────────────────────────────
    def layout(self, plate: float | None = None, lay: float | None = None
               ) -> tuple[float, float, float]:
        """The line's center (screen units) and the units per world unit, for the state (or a
        given plate and corner)."""
        pl = self.st["plate"] if plate is None else plate
        ly = self.st["lay"] if lay is None else lay
        cx_l = -SCREEN_W / 2 + (60 + 260) * PX
        cy_in = SCREEN_H / 2 - (60 + 128) * PX
        cx_in = (1 - ly) * cx_l + ly * (-cx_l)
        cx = (1 - pl) * cx_in
        cy = (1 - pl) * cy_in + pl * (-150 * PX)
        f = 1 + (self.PLATE - 1) * pl
        return cx, cy, self.SCALE * f * PX

    def X(self, x_house: float, plate: float | None = None, lay: float | None = None) -> float:
        """The screen x of a house x (units east of the house's center)."""
        cx, _, upx = self.layout(plate, lay)
        return cx + (float(x_house) - self.x0) * upx

    def Y(self, h: float, plate: float | None = None, lay: float | None = None) -> float:
        """The screen y of a height above the plane."""
        _, cy, upx = self.layout(plate, lay)
        return cy + float(h) * upx

    def height(self) -> float:
        return float(self.section.height()) if self.st["follow"] > 0.5 else float(self.st["h"])

    def sphere_x(self) -> float:
        return float(self.section.centroid()[0] - HC[0])

    # ── the updater ─────────────────────────────────────────────────────────────────────
    def _map(self, pts: np.ndarray) -> np.ndarray:
        sc = self.scene
        k = sc._frame_height() / 8.0
        out = np.asarray(pts, float) * k
        if not sc._3d:
            c = sc._frame_center()
            out[:, 0] += c[0]
            out[:, 1] += c[1]
        out[:, 2] = 0.0
        return out

    def update(self, *_: Any, screen: bool = False) -> None:
        """Redraw every member for the state and the frame (screen=True: in screen units, for
        the first build)."""
        s = self.st
        cx, cy, upx = self.layout()
        f = upx / (self.SCALE * PX)
        on, off = 6 * PX, 6 * PX
        vis = float(np.clip(s["vis"], 0.0, 1.0))
        k = 1.0 if screen else self.scene._frame_height() / 8.0
        sw = 8.0 / 10.8 * k  # a master pixel's stroke width now

        def put(vm: m.VMobject, pts: np.ndarray, color: Any, px: float, alpha: float) -> None:
            pts = np.asarray(pts, float)
            if len(pts) < 4 or alpha <= 1e-4:
                pts = _straight(np.array([p(cx, cy), p(cx + 0.01, cy)]))
                alpha = 0.0
            vm.set_points(pts if screen else self._map(pts))
            vm.set_stroke(color, width=px * sw, opacity=float(np.clip(alpha, 0.0, 1.0)))

        half = 220 * f * PX
        put(self.line, _straight(np.array([p(cx - half, cy), p(cx + half, cy)])),
            _mix(st.STONE, st.EDGE, s["hi"]), 1.5, vis)
        edge = SCREEN_W / 2 - 24 * PX
        ext = float(np.clip(s["ext"], 0.0, 1.0))
        reach_r = max(0.0, edge - (cx + half)) * ext
        reach_l = max(0.0, (cx - half) + edge) * ext
        put(self.ext, _segments([(p(cx + half, cy), p(cx + half + reach_r, cy)),
                                 (p(cx - half, cy), p(cx - half - reach_l, cy))]),
            st.STONE, 1.5, vis if reach_r > 1e-4 else 0.0)
        tk = 6 * f * PX
        put(self.ticks, _segments([(p(self.X(x), cy - tk), p(self.X(x), cy + tk))
                                   for x in (0.03, 0.93)]), st.STONE, 1.5, vis * s["ticks"])
        mw = 3.0 * (1 + 0.5 * (f - 1) / (self.PLATE - 1))
        put(self.boxes, _segments([(p(self.X(a), cy), p(self.X(b), cy))
                                   for a, b in ((0.09, 0.37), (0.41, 0.69))]),
            st.EDGE, mw, vis * s["boxes"])
        tw = 3 * f * PX
        put(self.tab0, _segments([(p(self.X(0.76) - tw, cy), p(self.X(0.76) + tw, cy))]),
            st.EDGE, mw, vis * s["tab0"])
        put(self.tab1, _segments([(p(self.X(0.84) - tw, cy), p(self.X(0.84) + tw, cy))]),
            st.EDGE, mw, vis * s["tab1"])
        xf = float(TF[0] - HC[0])
        put(self.floor, _segments([(p(self.X(xf) - tw, cy), p(self.X(xf) + tw, cy))]),
            st.EDGE, mw, vis * s["floor"])
        v = np.asarray(self.square.vertices(), float)
        xa, xb = float(v[:, 0].min() - HC[0]), float(v[:, 0].max() - HC[0])
        put(self.sq, _segments([(p(self.X(xa), cy), p(self.X(xb), cy))]),
            _mix(st.GOLD, st.EYE, 0.6 * s["hisq"]), mw * (1 + 0.6 * s["hisq"]), vis)
        # the Sphere
        h = self.height()
        xs = self.sphere_x()
        c = p(self.X(xs), cy + h * upx)
        r = R_S * upx * (1 + s["wob"])
        ring = _circle(c, r)
        col = _mix(st.STONE, st.EDGE, s["hi"])
        dash = float(np.clip(s["dash"], 0.0, 1.0))
        put(self.circle, dg._smooth(ring), col, 1.5, vis * s["circ"] * (1 - dash))
        put(self.dcircle, _segments(_dashes(ring, on, off)), col, 1.5, vis * s["circ"] * dash)
        if abs(h) < R_S - 1e-3:
            w = math.sqrt(R_S * R_S - h * h) * upx * (1 + s["wob"])
            mid = p(c[0], cy)
            put(self.far, _segments(_dashes(_ellipse(mid, w, 0.2 * w, 0.0, np.pi), on, off)),
                st.PEARL, 1.5, vis * s["circ"])
            put(self.near, dg._smooth(_ellipse(mid, w, 0.2 * w, np.pi, 2 * np.pi)), st.PEARL,
                1.5, vis * s["circ"])
        else:
            put(self.far, np.zeros((0, 3)), st.PEARL, 1.5, 0.0)
            put(self.near, np.zeros((0, 3)), st.PEARL, 1.5, 0.0)
        low = c[1] - r - 3 * f * PX
        put(self.carry, _segments([(p(c[0] - tw, low), p(c[0] + tw, low))]), st.EDGE, mw,
            vis * s["carry"])
        # the plate's drawings
        for name, e in self.extras.items():
            a = vis * float(s[f"{name}.a"])
            if a <= 1e-4:
                put(e["vm"], np.zeros((0, 3)), e["color"], e["px"], 0.0)
                continue
            g, dy, sq = float(s[f"{name}.g"]), float(s[f"{name}.dy"]), float(s[f"{name}.sq"])
            pieces = []
            for poly in e["polys"]:
                P = poly.copy()
                if sq > 0 and e["about"] is not None:
                    P[:, 1] = e["about"] + (P[:, 1] - e["about"]) * (1.0 - 0.995 * sq)
                P[:, 1] += dy
                P = _truncate(P, g)
                if len(P) < 2 or g <= 1e-4:
                    continue
                if e["dashed"]:
                    pieces.append(_segments(_dashes(P, on, off)))
                else:
                    pieces.append(_straight(P))
            pts = np.concatenate(pieces) if pieces else np.zeros((0, 3))
            put(e["vm"], pts, e["color"], e["px"], a)
        for name, (mob, at) in self.labels.items():
            q = at if screen else self._map(np.array([at]))[0]
            mob.move_to(q)
            mob.set_fill(opacity=float(np.clip(vis * float(s[f"{name}.a"]), 0.0, 1.0)))

    # ── the scene's side ────────────────────────────────────────────────────────────────
    def attach(self) -> SideView:
        """Put the group in the live screen layer and start redrawing it every frame."""
        self.update(screen=True)
        self.scene.add_to_screen(self.group, live=True)
        self.attached = True
        self.wake()
        return self

    def wake(self) -> SideView:
        if self.asleep:
            self.asleep = False
            self.group.add_updater(lambda g: self.update())
        return self

    def sleep(self) -> SideView:
        """Stop redrawing (after `vis` reached 0): the plays batch again."""
        self.st["vis"] = 0.0
        self.update()
        self.group.clear_updaters()
        self.asleep = True
        return self

    def to(self, run_time: float = 1.0, rate_func: Callable[[float], float] = m.smooth,
           **targets: float) -> m.Animation:
        """A procedure moving state values (keyword `a__b` for the key "a.b") from where they
        are when it begins to `targets`."""
        targets = {k.replace("__", "."): float(v) for k, v in targets.items()}
        starts: dict[str, float] = {}

        def step(_: m.Mobject, a: float) -> None:
            if not starts:
                starts.update({k: float(self.st[k]) for k in targets})
            w = float(rate_func(float(a)))
            for k, v in targets.items():
                self.st[k] = starts[k] + (v - starts[k]) * w

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=float(run_time),
                                     rate_func=m.linear, remover=True)

    def set(self, **values: float) -> m.Animation:
        """A one-frame procedure that sets state values (`a__b` for "a.b") as it begins."""
        values = {k.replace("__", "."): float(v) for k, v in values.items()}
        done = {"yes": False}

        def step(_: m.Mobject, a: float) -> None:
            if not done["yes"]:
                done["yes"] = True
                self.st.update(values)

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=1 / 30,
                                     rate_func=m.linear, remover=True)

    def draw(self, name: str, run_time: float = 0.7, **kw: Any) -> m.Animation:
        """An extra drawn along its length (opacity up, share drawn 0 to 1)."""
        return m.Succession(self.set(**{f"{name}__g": 0.0, f"{name}__a": 1.0}),
                            self.to(run_time=run_time, rate_func=kw.get("rate_func", m.smooth),
                                    **{f"{name}__g": 1.0}))

    def show(self, *names: str, run_time: float = 0.5, alpha: float = 1.0) -> m.Animation:
        """Extras faded in (or to `alpha`)."""
        return self.to(run_time=run_time, **{f"{n}__a": alpha for n in names})


# ── the part ──────────────────────────────────────────────────────────────────────────────
# The mix (docs/sound.md § 7.1; tools/check_mix.py wants music 15 LU under every line):
# `bed_presence` sat 12.9 to 15 LU under the quieter lines of § 16 at its table level, so it
# plays 4 dB down there; § 17 keeps that gain. `unseen` (depth 0) at -16 dB, as in § 16.
BED_GAIN = -4.0
UNSEEN_GAIN = -16.0
MURMUR_GAIN = -4.0                    # the cue sheet's -4 for the household's murmur


class S17(TiltScene):
    """¶ 1 to ¶ 12 (s17.000 to s17.061): the charge that meets nothing; the voice and "Deeds,
    and not words"; the locked cupboard; the tablet on the floor; the plate of p. 79's
    grammar; the ascent tour; the touch in the stomach; the pinning; the household stirs; the
    shudder and the Wife coming; "Fool! Madman! Irregular!"; "Once, twice, thrice! 'Tis done!".

    Flat until "thrice": every shot is a plan from directly above; the Sphere's height shows
    only in the side view (`SideView`). In s17.061 the camera tilts and the Square is lifted out
    of the plane; then a cut to black."""

    section = "s17"
    start_width = st.CLOSE
    start_center = (float(STUDY_CLOSE[0]), float(STUDY_CLOSE[1]))

    # ── timing ──────────────────────────────────────────────────────────────────────────
    def span(self, lid: str, phrase: str) -> float:
        """How long a phrase of the next line takes to say."""
        return self.predict(lid, phrase, edge="end") - self.predict(lid, phrase)

    def at_pace(self, lid: str, phrase: str, *anims: m.Animation) -> m.Animation:
        """The animations on a cue at their own pace: a cue stretches its animation to its
        words; a wait as long as the words keeps a quick move quick."""
        return m.AnimationGroup(*anims, m.Wait(self.span(lid, phrase)))

    # ── figures ─────────────────────────────────────────────────────────────────────────
    @staticmethod
    def pose(fig: fg.Figure, c: np.ndarray, h: float | None = None) -> None:
        """Put a figure at a center and heading at once."""
        if h is not None:
            fig.rotate(h - fig.heading, about_point=fig.centroid())
        fig.shift(np.asarray(c, float) - fig.centroid())

    def chain(self, fig: fg.Figure, *legs) -> m.Animation:
        """Motions of one figure in a `Succession`, each planned from where the one before it
        ends (a motion fixes its run time from the figure as it stands when written: script
        s16's helper). Each leg is (make, end center, end heading)."""
        c0, h0 = fig.centroid().copy(), float(fig.heading)
        anims = []
        for make, c, h in legs:
            anims.append(make())
            self.pose(fig, c, h)
        self.pose(fig, c0, h0)
        return m.Succession(*anims)

    @staticmethod
    def rim_follow(fig: fg.Figure, center: np.ndarray, heading: float, h0: float, h1: float,
                   run_time: float) -> m.Animation:
        """The figure pressed on the section's rim as the section passes from h0 to h1
        (linearly, as `pass_to`): `heading` points from the figure to the section's center,
        and the figure's center stays at center − (0.5 + r)·u(heading)."""
        d = -(Section_r(h1) - Section_r(h0)) * u(heading)
        return fig.animate(run_time=run_time, rate_func=_rim_rate(h0, h1)).shift(d)

    @staticmethod
    def jab(fig: fg.Figure, k: float = 0.05, run_time: float = 0.3) -> m.Animation:
        """A thrust of the corner along the heading and back."""
        return fig.animate(rate_func=m.there_and_back, run_time=run_time).shift(k * u(fig.heading))

    # ── marks ───────────────────────────────────────────────────────────────────────────
    @staticmethod
    def flash(point: np.ndarray, *, color: Any = st.EDGE, radius: float = 0.1,
              run_time: float = 0.6, shot: st.Shot | None = None) -> m.Animation:
        """`m.Flash` with its lines at 2 px for the shot."""
        s = st.shot() if shot is None else shot
        return m.Flash(np.asarray(point, float), color=color, flash_radius=radius,
                       line_length=0.8 * radius, line_stroke_width=s.sw(2.0), run_time=run_time)

    @staticmethod
    def contact(point: np.ndarray, shot: st.Shot | None = None) -> m.Animation:
        """The contact ring of a feeling or a charge (bible § 2.7): 0.02 to 0.15 u in 0.4 s."""
        return dg.rings(np.asarray(point, float), count=1, r0=0.02, r1=0.15, run_time=0.4,
                        opacity=0.6, shot=shot)

    @staticmethod
    def pulse(mob: m.Mobject, *, px: float = 3.5, color: Any = st.EDGE, run_time: float = 0.6,
              shot: st.Shot | None = None) -> m.Animation:
        """A line that swells and brightens and settles (there and back)."""
        w = (st.shot() if shot is None else shot).sw(px)
        return mob.animate(rate_func=m.there_and_back, run_time=run_time).set_stroke(color, width=w)

    def fade_in(self, seconds: float = 0.6) -> None:
        """A beat in which the world comes in from the bare ground (`part_open`'s veil for a
        later part: in 3D a path of the ground's color, in the flat preview the ground)."""
        veil = self._ground_veil(1.0)
        if isinstance(veil, world.Ground):
            anim = veil.animate(run_time=seconds).set_opacity(0.0)
        else:
            anim = veil.animate(run_time=seconds).set_fill(opacity=0.0)
        self.beat(seconds, anim)
        self.remove_from_screen(veil)

    def tint_to(self, amount: float, run_time: float = 1.0) -> m.Animation:
        """The pearl tint of the ground's lift while the Sphere speaks unseen (bible § 1.5;
        script/s17.md, Speech), cross-faded in place: a procedure on a stand-in point that
        blends the lift image's own pixels between its color and its tint (`Ground.tint`'s
        target: the center GROUND + 8 % of the way to PEARL) frame by frame, from the amount
        shown when it begins to `amount` (1 tinted, 0 not).

        `Ground.tint` fades a second image in over the lift. In a `TiltScene` the ground lies
        in the 3D world, where a translucent image is not drawn until it is all but opaque:
        the tint landed as a cut at the end of its fade (s17.005: 1.5 s after "still heard"),
        and the untint as a cut at its start. One opaque image whose pixels change fades in
        2D and 3D alike, and leaves nothing see-through for `space.check_opaque`."""
        g = self.ground
        base = getattr(g, "base", None)
        if base is None:
            return m.Wait(run_time)
        cache = self.__dict__.get("_tint_px")
        if cache is None:
            p0 = np.asarray(base.pixel_array, dtype=np.float32)
            rgb = world._lift_pixels(g.lift, g.seed, g._peak(st.PEARL, 1.0)).astype(np.float32)
            p1 = np.dstack([rgb, np.full(rgb.shape[:2], 255.0, dtype=np.float32)])
            cache = self._tint_px = (p0, p1 - p0, [0.0])
        p0, dp, shown = cache
        target = float(np.clip(amount, 0.0, 1.0))
        start: dict[str, float] = {}

        def step(_: m.Mobject, a: float) -> None:
            if "a" not in start:
                start["a"] = shown[0]
            w = start["a"] + (target - start["a"]) * float(m.smooth(float(a)))
            shown[0] = w
            pix = np.clip(np.rint(p0 + dp * w), 0, 255).astype(np.uint8)
            pix.flags.writeable = False
            base.paint = base.paint.but(texture=pix)

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=float(run_time),
                                     rate_func=m.linear, remover=True)

    @staticmethod
    def glint(mob: m.Mobject, *, color: Any = st.EYE, k: float = 0.7,
              run_time: float = 1.0) -> m.Animation:
        """`mob`'s strokes brighten toward `color` and back (`m.Indicate` without the scale),
        as a procedure on a stand-in point. ManimGX brings a tween's mobject into the scene
        as its play begins (`Scene._bring`), whatever its cue: `m.Indicate(lens.content)` on
        s17.032's last cue showed the magnified Circle and his books 3.8 s before the lens
        opened. A procedure acts on `mob` only from its cue."""
        leaves = list(mob.family_members_with_points())
        tgt = np.array(m.ManimColor(color).to_rgb(), dtype=float)
        saved: list[np.ndarray] = []

        def step(_: m.Mobject, a: float) -> None:
            if not saved:
                saved.extend(np.array(leaf.stroke_rgbas, dtype=float) for leaf in leaves)
            w = k * float(m.there_and_back(float(a)))
            for leaf, rgba in zip(leaves, saved):
                out = rgba.copy()
                out[:, :3] = rgba[:, :3] + (tgt - rgba[:, :3]) * w
                leaf.stroke_rgbas = out

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=float(run_time),
                                     rate_func=m.linear, remover=True)

    @staticmethod
    def fill_to(mob: m.VMobject, opacity: float, run_time: float = 1.0) -> m.Animation:
        """`mob`'s fill faded to `opacity` from where it is when it begins (smoothly) and held
        there until `mob.clear_updaters()`. An updater gives the fill a level every frame, and
        the procedure returned (on a stand-in point) moves that level.

        The ground's cover is a member of the camera frame's family, which the line's breath
        tweens whole. A tween of the cover begun on a cue takes it over from the breath
        (ManimGX's rule), so the frame breathed on without it and the view (the bounding box
        of the frame's family) widened to hold it, 1.1 % wider and 1.9 % taller in s17.060c,
        until "Once" took the cover away and the picture jumped. A frame tween also sets each
        member's fill from the play's start every frame, which undoes a procedure's fade once
        the procedure ends; the updater, run after the tweens, holds it through the line and
        its pause."""
        level = {"a": float(mob.fill_opacity)}
        mob.add_updater(lambda x: x.set_fill(opacity=level["a"]))
        target = float(opacity)
        start: dict[str, float] = {}

        def step(_: m.Mobject, a: float) -> None:
            if "a" not in start:
                start["a"] = level["a"]
            level["a"] = start["a"] + (target - start["a"]) * float(m.smooth(float(a)))

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=float(run_time),
                                     rate_func=m.linear, remover=True)

    def screen_add(self, *mobs: m.Mobject) -> None:
        """Static screen-layer members (built in screen units)."""
        self.add_to_screen(*mobs, live=False)

    def screen_point(self, q: np.ndarray) -> np.ndarray:
        """Where a screen-unit point is now in the scene (the screen layer as placed)."""
        return self.side._map(np.array([np.asarray(q, float)]))[0]

    # ── the set ─────────────────────────────────────────────────────────────────────────
    def build_household(self, house: world.SquareHouse) -> dict[str, fg.Figure]:
        """The household of the night (`house.household("s16")`), lite (bible § 13.2): the Sons
        and Grandsons asleep in their rooms (eye 0.4, luster 1.00), the servants in the
        kitchen, the Page in the scullery, the Daughter in her room; and the two policemen of
        the p. 87 figure outside the south wall (`"s18"`), so § 18 finds them there. Not the
        Square, not the Wife."""
        out: dict[str, fg.Figure] = {}
        for k, f in house.household("s16").items():
            if k in ("square", "wife"):
                continue
            if k in ("scullion", "footman", "butler"):
                g = fg.make("servant", heading=f.heading, lite=True)
            elif k == "page":
                g = fg.make("page", heading=f.heading, lite=True)
            else:
                g = fg.character(k, heading=f.heading, lite=True)
            self.pose(g, f.centroid())
            if k.startswith("son_") or k.startswith("grandson"):
                g.set_luster(1.0)
                g.set_eye(0.4)
            out[k] = g
        s18 = house.household("s18")
        for k in ("policeman_1", "policeman_2"):
            g = fg.make("police_low", heading=s18[k].heading, lite=True)
            self.pose(g, s18[k].centroid())
            out[k] = g
        return out

    def build_set(self) -> None:
        house = world.SquareHouse()
        for d in ("son_1", "son_2", "son_3", "son_4", "grandson_1", "grandson_2"):
            house.shut(d, run_time=0)
        self.house, self.cup = house, house.cupboard
        self.glass = world.HourGlass(GL, size=0.6, top=0.0)
        self.household = self.build_household(house)
        wife = fg.character("wife", heading=72 * DEG, lite=True)
        self.pose(wife, house.room("wife_apartment"))
        wife.set_luster(1.0)
        self.wife = wife
        sq = fg.character("square", heading=H0)
        self.pose(sq, SQ0)
        sq.set_luster(1.15)
        sq.set_eye(1.3)
        self.square = sq
        sec = fg.character("sphere", heading=ang(SQ0 - SP))
        self.pose(sec, SP)
        self.sec = sec
        self.side = SideView(self, sec, sq)
        self.spot = self.cup.free_spot(0.09)      # the roomiest free disk in the cupboard
        if self.spot is None:
            self.spot = H(0.48, 4.80)
        self.define_plate()

    def construct(self) -> None:
        self.build_set()
        # ¶ 0  The § 17 card over `card_stranger`; then the struggle fades in, already locked.
        self.part_open()
        self.add(self.house, self.glass, *self.household.values(), self.wife, self.sec,
                 self.square)
        self.fade_in(0.6)
        self.beat(0.5)
        self.p1()
        self.p2()
        self.p3()
        self.p4()
        self.p5()
        self.p6()
        self.p7()
        self.p8()
        self.p9()
        self.p10()
        self.p11()
        self.p12()

    # ── ¶ 1  The charge that meets nothing (s17.001 to s17.005) ──────────────────────────
    def p1(self) -> None:
        sq, sec, side, house = self.square, self.sec, self.side, self.house
        u0 = u(H0)
        nudge = sq.animate(rate_func=m.there_and_back, run_time=0.5).shift(0.04 * u0)
        self.line("s17.001", self.at_pace("s17.001", "in vain", nudge), cues=("in vain",))

        # he backs off 0.4 u and drives his corner home on "violent collision"
        t0 = self.predict("s17.002", "hardest right angle")
        t1 = self.predict("s17.002", "violent collision")
        back = SQ0 - 0.4 * u0
        wait = max(0.0, (t1 - t0) - 0.8 - 0.2)
        drive = self.chain(sq,
                           (lambda: sq.walk_to(back, turn=False, speed=0.5), back, H0),
                           (lambda: m.Wait(wait), back, H0),
                           (lambda: sq.walk_to(SQ0, turn=False, speed=fg.HURRY), SQ0, H0))
        close = st.Shot(st.CLOSE)
        hit = self.contact(SQ0 + 0.5 * u0, shot=close)
        # the force he spent, on a Circle that is not there: an imagined Circle breaks
        ghost = fg.make("priest").hypothetical()
        self.pose(ghost, PRIEST_AT)
        arcs, shifts = [], []
        for k in range(6):
            a0 = k * np.pi / 3 + 0.3
            pts = _circle(PRIEST_AT, 0.52, 24, a0 + 0.07, a0 + np.pi / 3 - 0.07)
            arcs.append(dg.DashedPath([(pts, False)], px=1.5, color=st.STONE, shot=close))
            shifts.append(0.3 * u(a0 + np.pi / 6))
        breaks = m.Succession(
            m.FadeIn(ghost, run_time=0.3),
            m.AnimationGroup(m.FadeOut(ghost, run_time=0.08),
                             *(m.Succession(m.FadeIn(a, run_time=0.08),
                                            m.FadeOut(a, shift=d, run_time=1.0))
                               for a, d in zip(arcs, shifts))))
        self.line("s17.002", drive, hit, breaks,
                  cues=("hardest right angle", "violent collision", "destroyed any ordinary Circle"))
        self.add_sound(sfx.tap(pitch=0.7).gain(4.0),
                       time_offset=self.word_time("violent collision") - float(self.time))

        # the circle shrinks under his corner in place: the strip's segment shortens to a
        # point, the side view's circle rises out of the plane (the pass waits for the zoom,
        # so his rim-following move never meets the zoom's restroke)
        strip = self.sight(sq, world=[sec, house, self.glass], fog=FOG_CLEAR,
                           label="the Square's view")
        side.attach()
        t_slip = self.predict("s17.003", "slowly and unarrestably slipping")
        t_edge = self.predict("s17.003", "not edging to the right nor to the left")
        t_out = self.predict("s17.003", "out of the world")
        zoom_t = 2.5
        h_a = 0.57
        run_a = max(1.0, t_out - t_slip - zoom_t)
        slip = m.AnimationGroup(
            self.zoom(st.ROOM, STUDY_ROOM, run_time=zoom_t),
            strip.show(),
            side.to(vis=1.0, run_time=0.8),
            m.Succession(m.Wait(zoom_t),
                         m.AnimationGroup(sec.pass_to(h_a, run_time=run_a),
                                          self.rim_follow(sq, SP, H0, 0.0, h_a, run_a))))
        tau = float(np.clip((t_edge - t_slip - zoom_t) / run_a, 0.0, 1.0))
        r_e = Section_r(h_a * tau)
        room = st.Shot(st.ROOM)
        arrows = [dg.arrow(SP + r_e * u(a), SP + (r_e + 0.6) * u(a), dashed=True, shot=room)
                  for a in (H0 + 90 * DEG, H0 - 90 * DEG)]
        not_aside = m.Succession(m.AnimationGroup(*(m.GrowArrow(a) for a in arrows), run_time=0.5),
                                 m.AnimationGroup(*(a.animate(run_time=0.8).set_opacity(0.15)
                                                    for a in arrows)))
        gone = m.AnimationGroup(sec.pass_to(0.9, run_time=1.6),
                                self.rim_follow(sq, SP, H0, h_a, 0.9, 1.6))
        self.line("s17.003", slip, not_aside, gone,
                  cues=("slowly and unarrestably slipping", "not edging to the right nor to the left",
                        "out of the world"))
        self.sting("depart", at=self.word_time("slipping from my contact"))

        # a blank: his corner overshoots into the empty place
        self.bed("bed_presence", gain=BED_GAIN)
        over = self.chain(sq, (lambda: sq.walk_to(BLANK, turn=False, speed=fg.HURRY), BLANK, H0))
        blank = m.AnimationGroup(
            m.Succession(over, sq.eye_to(0.8, run_time=0.3), sq.eye_to(1.0, run_time=0.3)),
            m.FadeOut(*arrows, run_time=0.6))
        self.line("s17.004", self.at_pace("s17.004", "a blank", blank), cues=("a blank",))
        self.line("s17.005",
                  m.AnimationGroup(self.unsight(), self.tint_to(1.0, run_time=1.5)),
                  cues=("still heard",))

    # ── ¶ 2  The voice from nowhere; deeds, not words (s17.006 to s17.009) ──────────────
    def p2(self) -> None:
        sq, sec, side = self.square, self.sec, self.side
        self.bed("unseen", layer="unseen", gain=UNSEEN_GAIN, fade=0.5)
        self.line("s17.006", sq.turn_by(60 * DEG), cues=("refuse to listen",), label_at="screen_lr")

        w11 = st.Shot(11.0)
        nine = dg.DashedPath(
            [(np.array([NINE_AT + p(0.2 * i + dx, 0.2 * j + dy)
                        for dx, dy in ((-0.1, -0.1), (0.1, -0.1), (0.1, 0.1), (-0.1, 0.1),
                                       (-0.1, -0.1))]), True)
             for i in (-1, 0, 1) for j in (-1, 0, 1)],
            px=1.5, color=st.STONE, opacity=0.35, shot=w11)
        nine.set_z_index(st.Z.UNDER)
        readout = dg.readout("2000", p(0.0, 0.0), shot=cards.SCREEN)
        readout.move_to(p(SCREEN_W / 2 - 0.5 - float(readout.width) / 2,
                          SCREEN_H / 2 - 0.5 - float(readout.height) / 2))
        readout.set_z_index(st.Z.HUD)
        self.screen_add(readout)
        readout.set_opacity(0.0)
        self.readout = readout
        bob = m.Succession(sec.pass_to(0.95, run_time=0.35), sec.pass_to(0.9, run_time=0.35))
        self.line("s17.007",
                  self.zoom(11.0, H(1.00, 3.90), run_time=4.0),
                  m.Succession(m.FadeIn(nine, run_time=0.6), m.Wait(0.6),
                               m.FadeOut(nine, run_time=1.5)),
                  m.AnimationGroup(readout.animate(run_time=0.8).set_opacity(1.0), bob),
                  cues=("I had hoped", "accomplished mathematician", "once only in a thousand years"))

        # he moves, toward two faint ticks that will be the cupboard (40 px in the side view);
        # the frame eases back to STUDY_ROOM, whose top band holds the quotation
        drift = sec.animate(run_time=2.0).shift(p(-40 / SideView.SCALE, 0.0))
        self.line("s17.008b",
                  m.AnimationGroup(self.zoom(st.ROOM, STUDY_ROOM, run_time=2.0), drift,
                                   sq.eye_to(0.8)),
                  cues=("know not how",))
        bounce = m.Succession(sec.animate(run_time=0.25).shift(p(-0.05, 0.0)),
                              sec.animate(run_time=0.3).shift(p(0.05, 0.0)))
        quote = self.quote("Deeds, and not words, shall proclaim the truth.",
                           at=H(1.45, 6.90), width=7.0,
                           lines=["Deeds, and not words,", "shall proclaim the truth."],
                           shot=st.Shot(st.ROOM))
        self.line("s17.009",
                  m.AnimationGroup(sq.turn_by(-60 * DEG), bounce),
                  quote,
                  m.AnimationGroup(readout.animate(run_time=0.6).set_opacity(0.0),
                                   sq.eye_to(1.0)),
                  cues=("Stay, I have it", "Deeds, and not words", "Listen, my friend"))
        self.remove_from_screen(readout)

    # ── ¶ 3  The locked cupboard (s17.012 to s17.019) ───────────────────────────────────
    def p3(self) -> None:
        sq, sec, side, cup = self.square, self.sec, self.side, self.cup
        close = st.Shot(st.CLOSE)
        self.line("s17.012",
                  m.AnimationGroup(self.zoom(st.CLOSE, CUPBOARD_CLOSE, run_time=2.0),
                                   side.to(lay=1.0, run_time=2.0)),
                  m.AnimationGroup(m.Indicate(cup.boxes, scale_factor=1.0, color=st.EDGE,
                                              run_time=2.0),
                                   m.Indicate(cup.tablets, scale_factor=1.0, color=st.EDGE,
                                              run_time=2.0)),
                  cues=("my position in Space", "the inside of all things"))

        coins = [d for box in cup.boxes for d in box.submobjects[1:]]
        self.line("s17.013",
                  m.Indicate(cup, scale_factor=1.0, color=st.EDGE, run_time=1.2),
                  m.Indicate(cup.boxes, scale_factor=1.0, color=st.EDGE, run_time=1.0),
                  side.to(ticks=1.0, boxes=1.0, tab0=1.0, tab1=1.0, run_time=0.8),
                  m.LaggedStart(*(self.flash(d.get_center(), radius=0.05, run_time=0.4, shot=close)
                                  for d in coins), lag_ratio=0.05),
                  m.AnimationGroup(*(self.pulse(t, px=4.0, shot=close) for t in cup.tablets)),
                  cues=("yonder cupboard", "boxes", "no tops nor bottoms", "full of money",
                        "two tablets of accounts"))

        # the circle glides over the cupboard (above the plane: the plan shows nothing)
        over = sec.animate(run_time=1.5).shift(self.spot - sec.centroid())
        tab = cup.tablets[0]                       # the western one: the circle can reach it
        self.line("s17.014", over, self.pulse(tab, px=4.0, shot=close),
                  cues=("descend into that cupboard", "one of those tablets"))

        heading = ang(sq.centroid() - self.spot)
        key = st.StyledPath()
        key.px = 1.5
        key.set_fill(opacity=0.0).set_stroke(st.STONE, opacity=1.0)

        def place_key(k: m.Mobject) -> None:
            c = sq.centroid() - 0.12 * u(sq.heading)
            d, n = u(sq.heading), u(sq.heading + np.pi / 2)
            a, b = c - 0.11 * d, c + 0.11 * d
            k.set_points(_segments([(a, b), (b - 0.03 * d, b - 0.03 * d - 0.05 * n),
                                    (b - 0.08 * d, b - 0.08 * d - 0.05 * n)]))

        place_key(key)
        key.restroke(close)
        key.set_z_index(st.Z.HERO + 0.5)
        self.key, self.place_key = key, place_key
        self.line("s17.015",
                  self.flash(cup.lock.get_center(), radius=0.15, shot=close),
                  m.Succession(m.FadeIn(key, run_time=0.5),
                               self.flash(sq.centroid() - 0.12 * u(sq.heading), radius=0.07,
                                          run_time=0.5, shot=close)),
                  cues=("lock the cupboard", "the key in your possession"))

        # he comes down inside walls he never crossed: a point widens to a small circle (r 0.09,
        # all the cupboard has room for: docs/library.md § 8, free_spot); its eye toward the
        # Square. The section fades over its last 0.004 u here (not 0.03), so so small a
        # circle shows whole.
        sec.rotate(heading - sec.heading, about_point=sec.centroid())
        sec.FADE = 0.004
        down = m.Succession(sec.pass_to(0.5905, run_time=0.05), sec.pass_to(0.584, run_time=1.5))
        self.line("s17.016", down,
                  m.AnimationGroup(m.Indicate(cup.door, scale_factor=1.0, color=st.EDGE),
                                   m.Indicate(cup.lock, scale_factor=1.0, color=st.EDGE)),
                  cues=("I descend from Space", "remain unmoved"))
        self.sting("arrive", gain=-6, at=self.word_time("descend"))
        self.bed_stop("unseen", fade=1.5)

        # in the plane now: his voice is the near one, and the pearl tint goes
        a, b = np.asarray(tab.points[0], float), np.asarray(tab.points[-1], float)
        self.tab_ends = (a.copy(), b.copy())       # its place, for the outline of s17.021
        low = a if a[1] < b[1] else b
        reach = p(float(low[0]) - math.sqrt(max(0.0, 0.09 ** 2 - (float(low[1]) - float(self.spot[1])) ** 2)),
                  float(self.spot[1]))
        self.line("s17.017", self.tint_to(0.0, run_time=1.0),
                  sec.walk_to(reach, turn=False, speed=0.2),
                  cues=("Now I am", "taking the tablet"), speaker=sec)
        cup.take(tab)
        self.add(tab)
        self.tab = tab
        self.line("s17.018", tab.animate(run_time=0.4).set_stroke(st.PEARL), cues=("have it",),
                  speaker=sec)
        c_tab = tab.get_center()
        self.line("s17.019",
                  m.AnimationGroup(sec.pass_to(0.9, run_time=1.6),
                                   tab.animate(run_time=1.6).scale(0.02, about_point=c_tab)
                                   .set_stroke(opacity=0.0),
                                   side.to(tab0=0.0, carry=1.0, run_time=0.4)),
                  cues=("ascend with it",), speaker=sec)
        # -9, not the cue sheet's -6: at -6 it sat 13.9 LU under this short line (check_mix: 15)
        self.sting("depart", gain=-9, at=self.word_time("ascend"))
        sec.__dict__.pop("FADE", None)
        self.remove(tab)

    # ── ¶ 4  The tablet on the floor (s17.020 to s17.023) ───────────────────────────────
    def p4(self) -> None:
        sq, sec, side, cup, house = self.square, self.sec, self.side, self.cup, self.house
        key = self.key
        key.add_updater(self.place_key)
        strip = self.sight(sq, world=[sec, house, self.glass], fog=FOG_CLEAR,
                           label="the Square's view")
        room = st.Shot(st.ROOM)
        self.line("s17.020",
                  m.AnimationGroup(self.zoom(st.ROOM, STUDY_ROOM, run_time=2.0),
                                   sq.walk_to(SQC, speed=fg.HURRY, end_heading=135 * DEG)),
                  m.AnimationGroup(cup.open(angle=60 * DEG), strip.show(),
                                   m.Succession(self.flash(SQC - 0.12 * u(135 * DEG), radius=0.08,
                                                           run_time=0.4, shot=room),
                                                m.FadeOut(key, run_time=0.4))),
                  cues=("rushed to the closet", "dashed the door open"))
        key.clear_updaters()

        # one tablet where there were two; meanwhile, above the plane, he goes to the corner
        a, b = self.tab_ends                       # where the tablet lay (it shrank away)
        outline = dg.DashedPath([(np.array([a, b]), False)], px=1.5, color=st.STONE, shot=room)
        outline.set_z_index(st.Z.INANIMATE)
        self.outline = outline
        turn = ang(SQC - CN) - sec.heading
        to_corner = sec.animate(run_time=1.6).shift(CN - sec.centroid()).rotate(turn)
        self.line("s17.021", to_corner,
                  m.AnimationGroup(m.FadeIn(outline, run_time=0.4),
                                   self.pulse(cup.tablets[0], px=3.5, shot=room)),
                  cues=("One of the tablets", "was gone"))

        floor = world.Lines([[TF + p(0.0, -0.13), TF + p(0.0, 0.13)]], role="wall")
        floor.set_z_index(st.Z.INANIMATE)
        self.floor_tab = floor
        strip.see([sec, house, self.glass, Thing(floor, luminance=0.45)])
        laugh = m.AnimationGroup(*(m.Succession(m.Wait(0.35 * k), sec.speak()) if k else sec.speak()
                                   for k in range(3)))
        self.line("s17.022",
                  m.AnimationGroup(sec.pass_to(0.0, run_time=2.0), laugh, sq.face(sec)),
                  m.AnimationGroup(m.FadeIn(floor, run_time=0.3), self.contact(TF, shot=room),
                                   side.to(carry=0.0, floor=1.0, run_time=0.3)),
                  cues=("mocking laugh", "the tablet appeared upon the floor"))
        self.sting("arrive", at=self.word_time("the tablet appeared upon the floor"))
        self.sting("tap", at=self.word_time("the tablet appeared upon the floor"))

        # he takes it up (it brightens at his corner) and knows it for the missing one: a turn
        # where he stands, then a step down onto the tablet's north end, corner first, so no
        # side of his crosses it (a walk's last turn would sweep his corner into the section)
        take = self.chain(sq, (lambda: sq.turn_to(H_TAKE), SQC, H_TAKE),
                          (lambda: sq.walk_to(SQT, turn=False, speed=fg.WALK), SQT, H_TAKE))
        self.line("s17.023",
                  m.Succession(take, floor.animate(run_time=0.4).set_stroke(st.EDGE)),
                  m.AnimationGroup(self.pulse(floor, px=4.0, shot=room),
                                   m.Succession(self.pulse(outline, px=3.0, shot=room),
                                                m.FadeOut(outline, run_time=0.6)),
                                   self.unsight()),
                  cues=("I took it up", "the missing tablet"))

    # ── ¶ 5  "What you call Space is really nothing but a great Plane" (s17.025 to 029) ──
    def define_plate(self) -> None:
        """The plate's own drawings, as the side view's extras (screen units of the plate's
        layout; the Square as he stands at SQT, heading −20°, when the plate is up)."""
        side = self.side
        scr = cards.SCREEN
        _, cy, upx = side.layout(plate=1.0)
        self.plate_cy, self.plate_upx = cy, upx

        def X(x: float) -> float:
            return side.X(x, plate=1.0)

        def Y(h: float) -> float:
            return side.Y(h, plate=1.0)

        def rect(xc: float, y0: float, w: float, h: float) -> np.ndarray:
            return np.array([p(xc - w / 2, y0), p(xc + w / 2, y0), p(xc + w / 2, y0 + h),
                             p(xc - w / 2, y0 + h), p(xc - w / 2, y0)])

        # solid things drawn in plan above their marks, then squashed onto them (s17.026b)
        top_cup = cy + 0.25 + 0.5 * upx
        side.extra("cup", [rect(X(0.48), cy + 0.25, 0.9 * upx, 0.5 * upx)], about=cy)
        side.extra("box", [rect(X(0.23), top_cup + 0.22, 0.28 * upx, 0.22 * upx)], about=cy)
        vq = [SQT + 0.5 * u(H_TAKE + k * np.pi / 2) for k in range(4)]
        y0q = min(float(q[1]) for q in vq)
        dia = [p(X(float(q[0] - HC[0])), cy + 1.25 + (float(q[1]) - y0q) * upx) for q in vq]
        side.extra("sqd", [np.array(dia + [dia[0]])], color=st.GOLD, px=2.0, about=cy)
        # s17.027: from the circle's lowest point 1.5 R up, five sight lines to the marks
        xq = float(SQT[0] - HC[0])
        xa = min(float(q[0] - HC[0]) for q in vq)
        xb = max(float(q[0] - HC[0]) for q in vq)
        xf = float(TF[0] - HC[0])
        low = p(X(float(CN[0] - HC[0])), Y(1.5 * R_S) - R_S * upx)
        for i, t in enumerate((0.23, 0.55, 0.84, xq, xf)):
            side.extra(f"fan{i}", [np.array([low, p(X(t), cy)])], dashed=True)
        # the profile eye on his mark, looking west along the line: the cupboard's outside
        eye = dg.eye_glyph(p(X(xq) - 0.05, cy + 0.13), facing=WEST, size=0.42, shot=scr)
        polys = [q for leaf in (eye[0], eye[1]) for q, _ in dg._subpaths(leaf.points)]
        polys.append(_circle(np.asarray(eye[2].get_center(), float), 0.022, 12))
        side.extra("eye", polys, px=1.5, z=20.72)
        side.extra("eyeline", [np.array([p(X(xq) - 0.29, cy + 0.10), p(X(0.93) + 0.02, cy + 0.10)])],
                   dashed=True)
        # s17.028, s17.029: his mark's dashed copies lifted and lowered 0.6 R; their fans
        lift = 0.6 * R_S * upx
        self.plate_lift = lift
        seg = np.array([p(X(xa), cy), p(X(xb), cy)])
        side.extra("up", [seg], dashed=True, px=3.0)
        side.extra("down", [seg], dashed=True, px=3.0)
        mid = X(0.5 * (xa + xb))
        self.fan_names = []
        for sgn, tag in ((1.0, "fu"), (-1.0, "fd")):
            for i, t in enumerate((0.23, 0.55, 0.84, xf)):
                name = f"{tag}{i}"
                side.extra(name, [np.array([p(mid, cy + sgn * lift), p(X(t), cy)])], dashed=True)
                self.fan_names.append(name)
        # s17.030: the circle at three heights, each with its cone of sight and its footprint
        r = R_S * upx
        tan = math.tan(35 * DEG)
        self.numbers = []
        for k, (x, hh) in enumerate(((-4.6, 0.5 * R_S), (0.0, 1.5 * R_S), (3.4, 3.0 * R_S))):
            c = p(x, Y(hh))
            side.extra(f"pc{k}", [_circle(c, r, 72)], dashed=k < 2)
            hy = float(c[1] - cy)
            side.extra(f"pk{k}", [np.array([c, p(x - hy * tan, cy)]),
                                  np.array([c, p(x + hy * tan, cy)])], dashed=True)
            yb = cy - 0.12 - 0.09 * k
            side.extra(f"pb{k}", [np.array([p(x - hy * tan, cy - 0.04), p(x - hy * tan, yb),
                                            p(x + hy * tan, yb), p(x + hy * tan, cy - 0.04)])],
                       color=st.EDGE, px=2.0, z=20.7)
            num = dg.letter(f"({k + 1})", p(0.0, 0.0), shot=scr)
            # (2) and (3) sit at their circles' upper right, in the open sky above the roof;
            # (1) at its upper left, on open ground clear of the Sons' rooms under the veil
            at = (c + (r + 0.42) * u(130 * DEG)) if k == 0 else c + p(0.80 * r + 0.28, 0.80 * r + 0.10)
            side.label(f"pn{k}", num, at)
            self.numbers.append(f"pn{k}")

    def p5(self) -> None:
        sq, sec, side = self.square, self.sec, self.side
        floor = self.floor_tab
        self.line("s17.025",
                  m.AnimationGroup(sq.look_to(eye=0.55, luster=0.95, run_time=0.5),
                                   floor.animate(run_time=0.6).set_stroke(st.STONE)),
                  m.Succession(sq.luster_to(1.3, run_time=0.25), sq.luster_to(1.15, run_time=0.4)),
                  cues=("groaned with horror", "out of my senses"))

        # the side view takes the frame: a plate over the veiled plan. The plan shows through
        # at 5 %, not the script's 15 %: at 15 % (and still at 7 %) the Square's gold glow sat
        # inside the plate's rising circle and circle (2), his gold drawing beside him, and
        # the section's pearl ring under the plate's marks, double images of its own members
        self.line("s17.026a",
                  m.AnimationGroup(self.cover(color=st.GROUND, opacity=0.95, run_time=0.8),
                                   side.to(plate=1.0, run_time=1.2)),
                  cues=("my explanation",), speaker=sec)

        squash = m.AnimationGroup(*(
            m.Succession(m.Wait(0.4 * i), side.show(name, run_time=0.3),
                         side.to(run_time=0.8, **{f"{name}__sq": 1.0}))
            for i, name in enumerate(("cup", "box", "sqd"))))
        self.line("s17.026b", squash, side.to(ext=1.0, run_time=1.2),
                  cues=("Solid things are really superficial", "a great Plane"), speaker=sec)

        side.st["h"] = float(sec.height())
        rise = m.Succession(m.AnimationGroup(side.set(follow=0.0),
                                             side.to(h=1.5 * R_S, run_time=1.2)),
                            m.LaggedStart(*(side.draw(f"fan{i}", 0.6) for i in range(5)),
                                          lag_ratio=0.25))
        look = m.AnimationGroup(side.show("eye", run_time=0.5),
                                m.Succession(m.Wait(0.3), side.draw("eyeline", 1.0)))
        self.line("s17.027", rise, look,
                  cues=("look down upon the insides", "only see the outsides"), speaker=sec)

        lift = self.plate_lift
        up = m.Succession(side.show("up", run_time=0.3), side.to(up__dy=lift, run_time=1.2))
        self.line("s17.028",
                  m.AnimationGroup(side.to(run_time=0.6, **{f"fan{i}__a": 0.0 for i in range(5)}),
                                   up),
                  cues=("leave this Plane yourself",), speaker=sec)
        down = m.Succession(side.show("down", run_time=0.3), side.to(down__dy=-lift, run_time=1.2))
        self.line("s17.029", down,
                  m.LaggedStart(*(side.draw(n, 0.6) for n in self.fan_names), lag_ratio=0.12),
                  cues=("upward or downward", "all that I can see"), speaker=sec, pause=0)
        gone = ["up", "down", "eye", "eyeline", *self.fan_names]
        self.beat(1.2, side.to(run_time=0.6, **{f"{n}__a": 0.0 for n in gone}))

    # ── ¶ 6  The ascent tour (s17.030 to s17.035) ───────────────────────────────────────
    def p6(self) -> None:
        sq, sec, side = self.square, self.sec, self.side
        drawn = [m.AnimationGroup(side.draw(f"pc{k}", 0.7), side.draw(f"pk{k}", 0.7),
                                  side.show(self.numbers[k], run_time=0.7))
                 for k in range(3)]
        # he steps back from the fallen tablet, gliding west as he stands, and turns to the
        # corner at SQ7: 0.09 u clear of the open door and 0.12 u of the glass (a walk turned
        # toward SQ7 first, as written, put his corner across the door's end)
        walk = self.chain(sq, (lambda: sq.walk_to(SQ7, turn=False, speed=fg.STROLL), SQ7, H_TAKE),
                          (lambda: sq.turn_to(H_PIN), SQ7, H_PIN))
        self.line("s17.030",
                  m.AnimationGroup(walk, side.to(circ=0.0, run_time=0.5), m.Succession(*drawn)),
                  m.LaggedStart(*(side.draw(f"pb{k}", 0.5) for k in range(3)), lag_ratio=0.6),
                  cues=("The higher I mount", "on a smaller scale"), speaker=sec)

        # the tour: the town is built out of frame, every lot but the four drawn on their own
        town = world.TOWN.build((-600, 20, -500, 140), detail="plan",
                                skip=("square_house", "neighbor_house", "circle_house", "theater"))
        nhouse, nfamily = world.family_house(world.TOWN.place("neighbor_house"), R=4.5,
                                             family="hexagon")
        theater = world.building("theater", p(-558.0, 124.0), R=10)
        rng = np.random.default_rng(17)
        seats = []
        while len(seats) < 240:  # the audience inside, south of the stage
            q = p(-558.0 + rng.uniform(-6.2, 6.2), 124.0 + rng.uniform(-8.6, 3.2))
            if np.hypot(q[0] + 558.0, q[1] - 124.0) < 8.3:
                seats.append(q)
        seats = np.array(seats)
        audience = chroma.Populace.from_points(seats, None, kinds="dot", px=2.5, opacity=0.8)
        chouse = world.House(p(-540.0, 38.0), R=5.0)
        circle = fg.make("priest", heading=SOUTH)
        self.pose(circle, p(-539.0, 39.5))
        circle.set_luster(1.08)
        books = m.VGroup(*(world.tablet(p(-539.0 + dx, 38.6), length=0.3, angle=np.pi / 2,
                                        marks=3, seed=k) for k, dx in enumerate((-0.3, 0.0, 0.3))))
        tour = [town, nhouse, *nfamily.values(), theater, audience, chouse, circle, books]
        self.add(town, nhouse, chouse, theater, audience, books, circle, *nfamily.values())

        self.bed("unseen", layer="unseen", gain=UNSEEN_GAIN, fade=0.5)
        extras = {f"{n}__a": 0.0 for n in [*side.extras, *side.labels]}
        nb = nfamily["neighbor"]
        kin = [f for k, f in nfamily.items() if k != "neighbor"]
        self.line("s17.031",
                  m.AnimationGroup(sec.pass_to(0.9, run_time=1.5),
                                   side.to(run_time=0.6, **extras),
                                   side.to(plate=0.0, vis=0.0, run_time=1.0),
                                   self.cover(opacity=0.0, run_time=0.8),
                                   self.tint_to(1.0, run_time=1.0),
                                   self.zoom(50.0, NEIGHBORS, run_time=3.5)),
                  m.Succession(nb.eye_to(1.2, run_time=0.4), nb.eye_to(1.0, run_time=0.6)),
                  m.LaggedStart(*(m.Succession(f.eye_to(1.2, run_time=0.3), f.eye_to(1.0, run_time=0.4))
                                  for f in kin), lag_ratio=0.3),
                  cues=("I am ascending", "your neighbor the Hexagon",
                        "his family in their several apartments"))
        side.sleep()
        side.st.update(follow=1.0, circ=1.0, ext=0.0)

        # the Theater emptying (after the zoom, so the zoom's restroke never meets the dots)
        door = theater.door("south")
        t_q = self.predict("s17.032", "the inside of the Theater")
        t_a = self.predict("s17.032", "the audience is only just departing")
        t_end = self.predict("s17.032", "sitting at his books", edge="end")
        delay = max(0.0, t_q + 5.05 - t_a)
        run = max(2.5, t_end + 0.2 - t_a - delay)
        stream = self.stream(audience, seats, door, run, seed=32)
        lens = dg.magnifier(m.Group(circle, books), circle.centroid(), zoom=12.0, radius=14.0,
                            at=p(-482.0, 62.0), shot=st.Shot(190.0))
        self.line("s17.032",
                  self.zoom(190.0, QUARTER, run_time=5.0),
                  m.Succession(m.Wait(delay), stream),
                  m.FadeIn(lens, run_time=0.8),
                  m.AnimationGroup(circle.luster_to(1.08),
                                   self.glint(lens.content, run_time=1.0)),
                  cues=("the inside of the Theater", "the audience is only just departing",
                        "a Circle in his study", "sitting at his books"))
        self.line("s17.033",
                  m.AnimationGroup(m.FadeOut(lens, run_time=0.6),
                                   self.zoom(50.0, H(0.60, 2.00), run_time=2.4)),
                  cues=("come back to you",))

        # down to the study; the town goes once it is out of frame; the side view returns,
        # the circle coming down over the Square's mark (the section waits at his center)
        sec.shift(sq.centroid() - sec.centroid())
        side.wake()
        self.line("s17.034",
                  m.AnimationGroup(self.zoom(st.ROOM, STUDY_ROOM, run_time=2.4),
                                   m.Succession(m.Wait(2.45), m.FadeOut(*tour, run_time=0.05))),
                  m.AnimationGroup(self.zoom(st.CLOSE, SQ7, run_time=2.0),
                                   side.to(vis=1.0, run_time=0.8),
                                   sec.pass_to(0.75, run_time=2.0)),
                  cues=("a crowning proof", "in your stomach"))
        self.line("s17.035",
                  m.Succession(sq.turn_by(25 * DEG), sq.turn_by(-50 * DEG), sq.turn_by(25 * DEG)),
                  sec.pass_to(R_S, run_time=1.5),
                  cues=("not seriously injure you", "the mental benefit"))
        self.bed_stop("unseen", fade=1.5)

    def stream(self, crowd: chroma.Populace, seats: np.ndarray, door: np.ndarray,
               run_time: float, *, seed: int = 0) -> m.Animation:
        """The audience leaving the Theater: each dot goes to the south door, out through it,
        down to the cross street, and along it (a procedure, frame by frame; dots leave in a
        stream, nearest the door first)."""
        rng = np.random.default_rng(seed)
        n = len(seats)
        door = np.asarray(door, float)
        inside = door + p(0.0, 0.8)
        outside = door + p(0.0, -1.2)
        order = np.argsort(np.linalg.norm(seats[:, :2] - inside[:2], axis=1))
        start = np.empty(n)
        start[order] = np.linspace(0.0, 0.55, n)
        street_y = 80.0                                     # the cross street (bible § 3.3)
        ends = np.column_stack([door[0] + rng.uniform(-28.0, 28.0, n),
                                street_y + rng.uniform(-1.6, 1.6, n), np.zeros(n)])
        streets = np.where(ends[:, 0] < door[0], -567.0, -549.0)   # the north-south streets
        legs = []
        for i in range(n):
            a = seats[i]
            b = inside
            c = outside
            d = p(float(streets[i]), float(outside[1]) - 1.0)
            e = p(float(streets[i]), street_y + float(rng.uniform(-1.4, 1.4)))
            f = ends[i]
            legs.append(np.array([a, b, c, d, e, f]))
        tribe = crowd.tribe("dot")

        def where(i: int, t: float) -> np.ndarray:
            P = legs[i]
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
            s = np.concatenate([[0.0], np.cumsum(seg)])
            x = float(np.clip(t, 0.0, 1.0)) * s[-1]
            return np.array([np.interp(x, s, P[:, j]) for j in range(3)])

        def step(_: m.Mobject, a: float) -> None:
            pts = np.array([where(i, (float(a) - start[i]) / 0.45) for i in range(n)])
            tribe.set_points(pts)

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                     rate_func=m.linear, remover=True)

    # ── ¶ 7  A touch in the stomach (s17.036 to s17.038) ────────────────────────────────
    def p7(self) -> None:
        sq, sec, side = self.square, self.sec, self.side
        close = st.Shot(st.CLOSE)
        c = sq.centroid()
        sec.FADE = 0.004                          # so the tiny circle inside him shows whole
        pain = m.AnimationGroup(
            m.Succession(sec.pass_to(0.55, run_time=0.5), sec.pass_to(0.585, run_time=0.7)),
            self.flash(c, color=st.EYE, radius=0.4, run_time=0.6, shot=close),
            m.Succession(sq.look_to(luster=1.6, eye=1.4, run_time=0.15),
                         sq.luster_to(1.15, run_time=0.8)))
        laugh = m.AnimationGroup(*(m.Succession(m.Wait(0.35 * k), sec.speak()) if k else sec.speak()
                                   for k in range(3)))
        self.line("s17.036", sq.speak(rings=1), pain, laugh,
                  cues=("a word of remonstrance", "shooting pain", "demoniacal laugh"))
        t_laugh = self.word_time("demoniacal laugh")
        self.sting("pain", at=self.word_time("shooting pain"))
        self.bed("unseen", layer="unseen", gain=UNSEEN_GAIN, fade=0.3, at=t_laugh)
        self.bed_stop("unseen", fade=0.8, at=t_laugh + 2.0)

        # the agony gone, a dull ache left; the Stranger grows back in the corner
        ache = m.Circle(radius=0.18, stroke_width=0).set_fill(st.GOLD, opacity=0.10)
        ache.move_to(c)
        ache.set_z_index(st.Z.HERO + 0.5)

        def restore(_: m.Mobject, a: float) -> None:
            sec.__dict__.pop("FADE", None)

        to_corner = sec.animate(run_time=1.5).shift(CN - sec.centroid()).rotate(
            ang(SQ7 - CN) - sec.heading)
        self.line("s17.037a",
                  sec.pass_to(0.9, run_time=0.8),
                  m.AnimationGroup(m.Succession(m.FadeIn(ache, run_time=0.3),
                                                m.FadeOut(ache, run_time=4.0)),
                                   self.zoom(8.0, H(1.20, 3.30), run_time=2.0),
                                   m.Succession(m.Wait(0.5), to_corner)),
                  m.AnimationGroup(m.Succession(m.UpdateFromAlphaFunc(m.VectorizedPoint(), restore,
                                                                      run_time=1 / 30, remover=True),
                                                sec.pass_to(0.0, run_time=4.0)),
                                   self.tint_to(0.0, run_time=1.0)),
                  cues=("the sharp agony had ceased", "a dull ache", "began to reappear"))
        sec.__dict__.pop("FADE", None)
        self.line("s17.037b", speaker=sec)
        self.line("s17.038", sec.speak(), cues=("What say you",), speaker=sec, pause=0)
        self.beat(1.2, side.to(vis=0.0, run_time=0.6))
        side.sleep()

    # ── ¶ 8  Resolution (s17.040 to s17.042) ────────────────────────────────────────────
    def p8(self) -> None:
        sq, sec = self.square, self.sec
        glow = m.Circle(radius=0.18, stroke_width=0).set_fill(st.GOLD, opacity=0.08)
        glow.move_to(sq.centroid())
        glow.set_z_index(st.Z.HERO + 0.5)
        self.line("s17.040",
                  m.AnimationGroup(sq.face(sec), sq.look_to(eye=1.3, luster=1.25)),
                  self.zoom(6.0, H(1.25, 3.25), run_time=4.0),
                  m.Succession(m.FadeIn(glow, run_time=0.2), m.FadeOut(glow, run_time=0.6)),
                  cues=("My resolution was taken", "arbitrary visitations of a Magician",
                        "very stomach"))

        # his wish: a dashed Square drives the circle into the corner, the walls lit
        ghost = sq.hypothetical()
        walls = st.polyline([H(1.65, 2.00), H(2.30, 2.00), H(2.30, 2.55)], px=2.4, color=st.EDGE)
        walls.set_stroke(opacity=0.6)
        walls.set_z_index(st.Z.INANIMATE + 1)
        self.line("s17.042",
                  m.AnimationGroup(m.Succession(m.FadeIn(ghost, run_time=0.3),
                                                ghost.walk_to(SQ9, turn=False, speed=0.3)),
                                   m.FadeIn(walls, run_time=0.8)),
                  m.FadeOut(ghost, walls, run_time=0.8),
                  cues=("pin him against the wall", "till help came"))

    # ── ¶ 9  The second charge; the household stirs (s17.043 to s17.045) ───────────────
    def p9(self) -> None:
        sq, sec, side, house = self.square, self.sec, self.side, self.house
        hh = self.household
        w6 = st.Shot(6.0)
        corner = SQ9 + 0.5 * u(H_PIN)
        charge = m.Succession(sq.walk_to(SQ9, speed=fg.HURRY, turn=False), self.contact(corner, shot=w6))
        cries = m.AnimationGroup(*(m.Succession(m.Wait(0.4 * k), sq.speak(reach=1.8)) if k
                                   else sq.speak(reach=1.8) for k in range(3)))
        sleepers = [hh[k] for k in ("son_1", "son_2", "son_3", "son_4", "grandson2", "grandson")]
        stir = m.LaggedStart(*(m.Succession(f.eye_to(0.8, run_time=0.4), f.eye_to(0.4, run_time=0.6))
                               for f in sleepers), lag_ratio=0.15)
        k_mid = 0.5 * (house.doorway("kitchen")[0] + house.doorway("kitchen")[1])
        page = hh["page"]
        self.line("s17.043", charge, self.zoom(st.ROOM, STUDY_HALL, run_time=2.4),
                  m.AnimationGroup(cries, stir, self.wife.luster_to(1.15, run_time=0.8),
                                   page.face(k_mid)),
                  cues=("dashed my hardest angle", "alarming the whole household", "cries for aid"))
        self.bed("murmur", layer="ambience", gain=MURMUR_GAIN, at=self.word_time("cries for aid"))

        # the narrator's guess, dashed: the Stranger sunk below the plane, the Square following
        # the rim in; the guess strains to rise (the side view's height free of the plan here)
        side.wake()
        h_low = -0.45
        sink = m.AnimationGroup(sec.pass_to(h_low, run_time=1.5),
                                self.rim_follow(sq, CN, H_PIN, 0.0, h_low, 1.5))
        strain = m.AnimationGroup(
            m.Succession(side.set(follow=0.0, h=h_low),
                         side.to(h=h_low + 0.06, run_time=0.25), side.to(h=h_low, run_time=0.3),
                         side.to(h=h_low + 0.06, run_time=0.25), side.to(h=h_low, run_time=0.3)),
            m.Succession(sec.pass_to(-0.437, run_time=0.25), sec.pass_to(-0.463, run_time=0.3),
                         sec.pass_to(-0.437, run_time=0.25), sec.pass_to(h_low, run_time=0.3)))
        self.line("s17.044",
                  m.AnimationGroup(side.set(dash=1.0), side.to(vis=1.0, run_time=0.8)),
                  sink, strain,
                  cues=("I believe", "sunk below our Plane", "difficulty in rising"))

        strip = self.sight(sq, world=[sec, house, self.glass, Thing(self.floor_tab, luminance=0.45)],
                           fog=FOG_CLEAR, label="the Square's view")
        k_in = house.inside("kitchen", distance=0.35)
        vigor = m.Succession(sq.luster_to(1.3, run_time=0.3), self.jab(sq), self.jab(sq),
                             self.jab(sq))
        self.line("s17.045",
                  strip.show(),
                  m.AnimationGroup(m.Succession(self.wife.luster_to(1.3, run_time=0.4),
                                                self.wife.luster_to(1.15, run_time=0.4)),
                                   page.walk_to(k_in, speed=fg.STROLL)),
                  vigor,
                  sq.speak(),
                  cues=("remained motionless", "the sound of some help approaching",
                        "redoubled vigor", "shout for assistance"), pause=0)
        # the paragraph turn: the strip goes, a cut to the struggle; out of frame meanwhile the
        # Wife comes out of the Women's passage into the Hall (never shown inside it)
        self.beat(0.6, self.unsight())
        self.shot(STRUGGLE, W_STRUGGLE)
        self.pose(self.wife, WIFE_OUT, WEST - 18 * DEG)
        self.beat(0.6)

    # ── ¶ 10  The shudder; "I hear her coming" (s17.046 to s17.053) ────────────────────
    def p10(self) -> None:
        sq, sec, side, wife = self.square, self.sec, self.side, self.wife
        shake = sec.animate(run_time=1.2, rate_func=_shudder_rate(8.0, 1.2)).scale(1.06)
        self.line("s17.046",
                  m.AnimationGroup(
                      m.Succession(sec.luster_to(1.3, run_time=0.12), sec.luster_to(1.0, run_time=0.25),
                                   shake),
                      m.Succession(m.Wait(0.37),
                                   side.to(wob=0.06, run_time=1.2, rate_func=_shudder_rate(8.0, 1.2)))),
                  cues=("convulsive shudder",))
        self.line("s17.047a", self.at_pace("s17.047a", "This must not be", sec.speak(rings=1)),
                  cues=("This must not be",))
        self.line("s17.047b")
        self.line("s17.047c",
                  self.at_pace("s17.047c", "either he must", sec.speak(rings=1)),
                  sec.luster_to(1.2, run_time=1.0),
                  cues=("either he must", "the last resource of civilization"))
        self.line("s17.048a",
                  m.AnimationGroup(self.zoom(st.ROOM, STUDY_HALL, run_time=2.0),
                                   wife.walk_to(WIFE_A, sway=None, speed=fg.STROLL)),
                  cues=("Then,",))
        self.line("s17.048b", wife.walk_to(WIFE_B, sway=None, speed=fg.STROLL),
                  cues=("no stranger must witness",), speaker=sec)
        self.line("s17.049", self.pan(H(1.60, 2.10), run_time=1.5),
                  cues=("Send your Wife back",), speaker=sec)
        self.line("s17.050",
                  m.Succession(side.to(h=-0.39, run_time=0.3), side.to(h=-0.45, run_time=0.45)),
                  cues=("thus frustrated",), speaker=sec)
        self.line("s17.051",
                  m.Succession(sec.luster_to(1.45, run_time=0.5), sec.luster_to(1.2, run_time=0.5)),
                  wife.walk_to(WD, sway=None, speed=fg.STROLL, end_heading=NORTH),
                  cues=("one thousand years", "I hear her coming"), speaker=sec)
        t_her = self.word_time("I hear her coming")
        for dt in (0.0, 1.0):
            self.add_sound(sfx.glide(approach=True), time_offset=t_her + dt - float(self.time))

        # "Away from me": he swells back to full size and pushes the Square off the rim
        swell = m.AnimationGroup(sec.pass_to(0.0, run_time=2.0),
                                 self.rim_follow(sq, CN, H_PIN, -0.45, 0.0, 2.0),
                                 m.Succession(side.set(follow=1.0),
                                              side.to(dash=0.0, run_time=2.0)))
        self.line("s17.053", swell,
                  side.to(hi=1.0, run_time=1.0, rate_func=m.there_and_back),
                  cues=("Away from me", "the Land of Three Dimensions"), speaker=sec)

    # ── ¶ 11  "Fool! Madman! Irregular!" (s17.055) ──────────────────────────────────────
    def p11(self) -> None:
        sq, wife = self.square, self.wife
        lid = "s17.055"
        self.line(lid,
                  self.at_pace(lid, "Fool!", self.jab(sq, run_time=0.25), sq.speak()),
                  self.at_pace(lid, "Madman!", self.jab(sq, run_time=0.25)),
                  self.at_pace(lid, "Irregular!", self.jab(sq, run_time=0.25), sq.eye_to(1.4)),
                  m.AnimationGroup(sq.speak(), wife.luster_to(1.0, run_time=0.6)),
                  cues=("Fool!", "Madman!", "Irregular!", "never will I release thee"))

    # ── ¶ 12  "Once, twice, thrice! 'Tis done!" (s17.059 to s17.061) ───────────────────
    def p12(self) -> None:
        sq, sec, side = self.square, self.sec, self.side
        self.line("s17.059",
                  m.AnimationGroup(sec.speak(reach=1.8), sec.luster_to(1.4, run_time=0.3)),
                  cues=("Is it come to this",), speaker=sec)
        mid = 0.5 * (SQ9 + CN) + p(0.0, 0.05)
        self.line("s17.060b", self.zoom(W_STRUGGLE, mid, run_time=2.0), cues=("thundered",))
        # the lift's glow goes before the tilt: `tilt` fades the ground's cover in over its
        # 3.5 s, but `lift` (on "done", 1.1 s later) tweens the same cover to keep it in the
        # plane and takes it over, so the fade would stop a third of the way and the lift's
        # image would show as a lit trapezoid with a hard far edge. Faded here, the cover is
        # whole when the camera tilts. It fades by `fill_to` (a procedure and an updater, not a
        # tween), so the line's breath carries it with the frame, and taking it away at "Once"
        # leaves the view as it is.
        cover = self.__dict__.get("_ground_cover")
        settle = self.fill_to(cover, 1.0, run_time=1.8) if cover is not None else m.Wait(1.8)
        self.line("s17.060c",
                  m.AnimationGroup(side.to(hi=1.0, hisq=1.0, run_time=0.6), settle),
                  cues=("out of your Plane you go",), speaker=sec)
        if cover is not None:
            # covered, the ground is the background's color: taking it away changes no pixel,
            # and the tilted plane then shows no edge of the lift's image (a faint horizon)
            cover.clear_updaters()
            self.remove_from_screen(self.ground)
        # the house hushes for the three pulses: bed and murmur fall 16 dB from "go" (at their
        # own level they and the pulses together sat 13.3 LU under the line; check_mix asks 15)
        t_go = self.word_time("go", edge="end")
        self.bed_gain("music", -16.0, ramp=0.8, at=t_go)       # added to each bed's own gain
        self.bed_gain("ambience", -16.0, ramp=0.8, at=t_go)

        def beat_of(k: float) -> m.Animation:
            return m.AnimationGroup(m.Succession(sec.luster_to(k, run_time=0.15),
                                                 sec.luster_to(1.4, run_time=0.4)),
                                    sec.speak(rings=1))

        lid = "s17.061"
        once = self.at_pace(lid, "Once", beat_of(1.5))
        twice = self.at_pace(lid, "twice", beat_of(1.8))
        thrice = m.AnimationGroup(beat_of(2.0), self.tilt(58 * DEG, focal=18.0, run_time=3.5),
                                  side.to(vis=0.0, run_time=0.8))
        done = m.AnimationGroup(self.lift(sq, 3.0, run_time=4.0), self.zoom(16.0, run_time=4.0),
                                sec.pass_to(0.9, run_time=2.0))
        self.line(lid, once, twice, thrice, done, cues=("Once", "twice", "thrice", "done"),
                  speaker=sec, pause=0.5)
        # the three pulses fill this short line's words, so where they start cannot keep them
        # out of it: at their table level the music sat 4.5 LU under the voice; 12 dB down,
        # about 16 (tools/check_mix.py asks 15). `lift` starts on "done", past the measured words.
        for name, word, gain in (("pulse1", "Once", -12.0), ("pulse2", "twice", -12.0),
                                 ("pulse3", "thrice", -12.0), ("lift", "done", 0.0)):
            self.sting(name, gain=gain, at=self.word_time(word))
        self.silence(fade=1.0, at=self.word_time("done"))
        side.sleep()
        # the cut to black (the pinned cover in one frame); § 18 opens in black
        self.cover(color=st.POINT_VOID, opacity=1.0, run_time=0)
        self.part_close()
