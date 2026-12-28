"""Tests for flatland/figures.py (bible § 2, § 11.3). Run: python tests/test_figures.py

Each test builds figures, plays them in a short scene rendered with Scene().render() and no
output path (frames are counted, not drawn), and checks geometry numerically. Plays the
library promises as pure tweens are checked to be computed in one batch.
"""

from __future__ import annotations

import math
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import manimgx as m  # noqa: E402
import numpy as np  # noqa: E402

from flatland import figures as fg  # noqa: E402
from flatland import style as st  # noqa: E402
from flatland.style import p  # noqa: E402

m.config.frame_rate = 30
m.config.simulation_rate = 30
NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
RESULTS: list[tuple[str, bool, str]] = []

# Record whether each play was computed in one batch (ManimGX's pure tweens), and what a batch
# play brought into the scene.
PURE: list[bool] = []
BATCH: list[tuple[object, set[int]]] = []
_original_pure = m.Scene._pure_tweens


def _recording(self, anim, alpha):  # type: ignore[no-untyped-def]
    out = _original_pure(self, anim, alpha)
    PURE.append(out is not None)
    if out is not None:
        BATCH.append(out)
    return out


m.Scene._pure_tweens = _recording  # type: ignore[method-assign]


def check(fn):
    """Run one test, record its result."""
    st.set_shot(st.ROOM)
    try:
        fn()
        RESULTS.append((fn.__name__, True, ""))
    except Exception:  # noqa: BLE001
        RESULTS.append((fn.__name__, False, traceback.format_exc()))
    return fn


def play(*mobjects: m.Mobject, steps) -> m.Scene:  # type: ignore[no-untyped-def]
    """Render a scene that adds `mobjects` and runs `steps(scene)`; frames are counted only."""

    class S(m.Scene):
        def construct(self) -> None:
            self.add(*mobjects)
            steps(self)

    scene = S()
    scene.render()
    return scene


def near(a, b, tol: float = 1e-6) -> bool:  # type: ignore[no-untyped-def]
    return bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=tol))


def ang(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(fg._wrap(a - b)) < tol


def drawn(fig: fg.Figure) -> int:
    """Leaves ManimGX draws (paths), not the pivot point set."""
    return sum(isinstance(x, m.VMobject) for x in fig.family_members_with_points())


@check
def test_regular() -> None:
    sq = fg.Regular(4, heading=NORTH)
    assert near(sq.centroid(), [0, 0, 0]) and ang(sq.heading, NORTH)
    assert near(sq.front(), [0, 0.5, 0])
    assert near(sq.eye_point(), [0, 0.4, 0])  # 0.10 u inside the front vertex
    v = sq.vertices()
    assert v.shape == (4, 3) and near(v[0], sq.front())
    x, y = v[:, 0], v[:, 1]
    assert (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0  # counterclockwise
    assert near(np.linalg.norm(v[1] - v[0]), 0.5 * math.sqrt(2))  # side 0.707
    for n in (3, 5, 6, 10):
        f = fg.Regular(n, heading=0.3)
        assert near(np.linalg.norm(f.vertices() - f.centroid(), axis=1), 0.5)
        assert ang(f.heading, 0.3)
    # the pivot ring makes the bounding-box center the centroid, at any heading
    tri = fg.Regular(3, heading=0.7).move_to(p(2, -1))
    assert near(tri.get_center(), [2, -1, 0]) and near(tri.centroid(), [2, -1, 0])
    tri.rotate(1.1)
    assert near(tri.centroid(), [2, -1, 0], 1e-9) and ang(tri.heading, 1.8)
    assert drawn(sq) == 4 and len(sq) == 4 and isinstance(sq[3], fg.PivotRing)
    assert drawn(fg.Regular(5, lite=True)) == 3
    try:
        fg.Regular(2)
    except ValueError:
        pass
    else:
        raise AssertionError("a two-sided regular figure was built")


@check
def test_look_and_restroke() -> None:
    sq = fg.character("square", heading=NORTH)
    room = st.Shot(st.ROOM)
    assert sq.z_index == st.Z.HERO and sq.title == "the Square"
    body, auras = sq[1], list(sq[0])
    assert len(auras) == 2
    gold = st.glow_layers("gold", shot=room)
    inner, pairs = st.glow_bands(gold, 2)
    assert near(body.stroke_width, room.sw(3.0)) and near(body.stroke_opacity, 1.0)
    assert near(body.background_stroke_width, inner[0])
    assert near(np.asarray(body.background_stroke_rgbas)[0, 3], inner[1])
    assert near(np.asarray(body.background_stroke_rgbas)[0, :3], st.GOLD.to_rgb())
    assert near(np.asarray(body.fill_rgbas)[0, 3], 0.05)
    for aura, (back, front) in zip(auras, pairs):
        assert near(aura.stroke_width, front[0]) and near(aura.background_stroke_width, back[0])
        assert near(np.asarray(aura.stroke_rgbas)[0, 3], front[1])
        assert near(np.asarray(aura.fill_rgbas)[0, 3], 0.0)
    # STREET, CLOSE, TOWN, CITY
    for width in (st.STREET, st.CLOSE, st.DETAIL):
        s = st.Shot(width)
        sq.restroke(s)
        assert near(sq[1].stroke_width, s.sw(s.level.edge))
        assert near(sq[1].background_stroke_width, st.glow_layers("gold", shot=s)[-1][0])
    town = st.Shot(st.TOWN)
    sq.restroke(town)
    lite = st.glow_layers("gold", shot=town)
    assert near(sq[1].background_stroke_width, lite[1][0])
    assert near(sq[0][0].background_stroke_width, lite[0][0]) and near(sq[0][1].stroke_width, 0)
    eye = sq[2][0]
    assert near(np.asarray(eye.fill_rgbas)[0, 3], 0.0)  # eyes hidden at TOWN
    sq.restroke(st.Shot(st.CITY))
    assert near(sq[1].background_stroke_width, 0) and near(sq[0][0].stroke_width, 0)
    sq.restroke(room)
    assert near(np.asarray(eye.fill_rgbas)[0, 3], 1.0)
    # luster, dim, eye
    base = np.asarray(sq[0][0].stroke_rgbas)[0, 3]
    sq.set_luster(1.15)
    assert near(np.asarray(sq[0][0].stroke_rgbas)[0, 3], base * 1.3)
    sq.set_luster(1.0)
    assert sq.dim == 3 and int(sq.dim) == 3  # ManimGX's point dimension still reads 3
    sq.dim(0.5)
    assert near(sq[1].stroke_opacity, 0.7) and near(np.asarray(sq[0][0].stroke_rgbas)[0, 3],
                                                    base * 0.5)
    sq.dim(0.0)
    sq.set_eye(0.55)
    assert near(np.asarray(eye.fill_rgbas)[0, 3], 0.55)
    sq.set_eye(1.4)
    assert near(np.asarray(eye.fill_rgbas)[0, 3], 1.0) and eye.stroke_width > 7.0
    sq.set_eye(1.0)
    assert near(eye.stroke_width, 200 * (0.07 - 0.035))
    sq.set_glow("pearl")
    assert near(np.asarray(sq[1].background_stroke_rgbas)[0, :3], st.PEARL.to_rgb())
    sq.set_glow(st.JEWELS["cobalt"], gain=0.5)
    assert near(np.asarray(sq[1].background_stroke_rgbas)[0, :3], st.JEWELS["cobalt"].to_rgb())
    # a copy keeps its look
    c = sq.copy()
    assert c.look == sq.look and c.dim == 3


@check
def test_isosceles() -> None:
    soldier = fg.Isosceles(2.6, heading=EAST)
    assert near(soldier.base, 2 * math.sin(math.radians(1.3)))
    assert abs(soldier.base - 0.0454) < 0.0005
    assert near(soldier.centroid(), [0, 0, 0]) and ang(soldier.heading, EAST)
    h = math.cos(math.radians(1.3))
    assert near(soldier.front(), [2 * h / 3, 0, 0])
    assert near(soldier.eye_point(), [-h / 3 + 0.05, 0, 0])  # on the axis, 0.05 inside the base
    assert soldier[1].joint_type == m.LineJointType.MITER
    assert near(soldier[1].stroke_width, st.Shot(st.ROOM).sw(2.2))
    assert near(soldier[1].background_stroke_width,
                st.glow_layers("iso", shot=st.Shot(st.ROOM))[-1][0])
    core = soldier[2][0]
    r = float(np.linalg.norm(core.points[0] - core.points.mean(axis=0)))
    assert r <= soldier.base / 2 + 1e-9, r  # the eye stays inside the base
    gf = fg.character("grandfather", heading=NORTH)
    assert gf.angle == 59.5 and near(gf.base, 2 * math.sin(math.radians(29.75)))
    page = fg.make("page")
    assert page.side == 0.70 and page.angle == 6.0
    # the brain opens: 2.6° to 59.5°, the apex and heading kept (pivot "apex"), one tween
    iso = fg.Isosceles(2.6, heading=NORTH).move_to(p(1, 1))
    apex = iso.front()
    PURE.clear()
    play(iso, steps=lambda s: s.play(iso.angle_to(59.5)))
    assert PURE == [True] and iso.angle == 59.5
    assert near(iso.front(), apex, 1e-9) and ang(iso.heading, NORTH, 1e-6)
    v = iso.vertices()
    assert near(np.linalg.norm(v[1] - v[2]), 2 * math.sin(math.radians(29.75)), 1e-6)
    # pivot "centroid" keeps the centroid (the pass-1 behavior)
    iso2 = fg.Isosceles(2.6, heading=NORTH).move_to(p(1, 1))
    play(iso2, steps=lambda s: s.play(iso2.angle_to(59.5, pivot="centroid")))
    assert near(iso2.centroid(), [1, 1, 0], 1e-6) and ang(iso2.heading, NORTH, 1e-6)


@check
def test_woman() -> None:
    w = fg.Woman(heading=0.4)
    assert w.length == 1.0 and near(w.centroid(), [0, 0, 0]) and ang(w.heading, 0.4)
    assert near(w.front(), 0.5 * fg._u(0.4)) and near(w.back(), -0.5 * fg._u(0.4))
    assert near(w.eye_point(), w.front())
    assert drawn(w) == 5 and len(w[0]) == 3
    rows = np.asarray(w[1].stroke_rgbas)
    assert len(rows) == fg._STOPS
    t = w._stop_t()
    assert near(rows[:, 3], 0.15 + 0.85 * t ** 1.6)
    assert near(rows[-1, 3], 1.0) and near(rows[0, 3], 0.15)
    glow = np.asarray(w[0][2].stroke_rgbas)[:, 3]
    assert near(glow, 0.16 * t ** 2)
    assert w[1].gradient_frame is w[3]
    # the gradient's axis runs exactly along her at every heading
    for hd in (0.0, 0.7, 2.0, 3.1, -1.2):
        x = fg.Woman(heading=hd).move_to(p(1, 2))
        a, b = x[1].get_gradient_start_and_end_points()
        e = fg._u(hd)
        assert near(np.cross(b - a, e)[2], 0.0, 1e-3), hd
        ring = x._ring_radius
        assert near(np.linalg.norm(b - a), 2 * ring, 2e-3 * ring), hd
        assert np.dot(b - a, e) > 0
    girl = fg.make("girl")
    assert girl.length == 0.75
    seg, lum, rgb, pts = w._seen_arrays()
    assert seg.shape == (1, 2, 2) and near(lum, [[0.35, 1.0]]) and pts.shape == (2, 6)
    assert near(pts[0, :2], w.front()[:2]) and near(pts[0, 2], 1.30)


@check
def test_priest_and_section() -> None:
    pr = fg.Priest(heading=NORTH)
    assert pr.sides == 600 and near(np.linalg.norm(pr.front() - pr.centroid()), 0.52)
    assert near(pr.eye_point(), [0, 0.52 - 0.06, 0])
    v = pr.vertices()
    assert v.shape == (24, 3) and near(v[0], pr.front())
    f = pr.facets()
    assert f.get_num_curves() == 600 and near(f.points[0], pr.front(), 1e-9)
    assert fg.make("chief_circle").facets().get_num_curves() == 2000
    pr.restroke(st.Shot(st.DETAIL))
    assert pr[1].get_num_curves() == 600 and pr[0][0].get_num_curves() == 600
    pr.restroke(st.Shot(st.CLOSE))
    assert pr[1].get_num_curves() == 8
    assert near(pr.centroid(), [0, 0, 0]) and ang(pr.heading, NORTH)
    assert fg.Section.radius_at(0.3) == math.sqrt(0.591 ** 2 - 0.09)
    sec = fg.Section(h=0.3, heading=EAST)
    assert near(np.linalg.norm(sec.front() - sec.centroid()), fg.Section.radius_at(0.3))
    assert sec.look.visible == 1.0 and sec.look.glow == "pearl"
    sec.at(0.7)
    assert sec.look.visible == 0.0 and near(np.linalg.norm(sec.front() - sec.centroid()), 0.002)
    sec.at(0.0)
    assert near(np.linalg.norm(sec.front() - sec.centroid()), 0.591)
    assert near(np.linalg.norm(sec.eye_point() - sec.centroid()), 0.591 - 0.06)
    assert sec.vertices().shape == (24, 3)


@check
def test_irregular() -> None:
    for n in (3, 4, 5, 6, 8):
        for seed in range(4):
            f = fg.Irregular.perturbed(n, seed=seed)
            v = f.vertices()
            sides = np.linalg.norm(np.roll(v, -1, axis=0) - v, axis=1)
            assert len(v) == n and sides.max() >= 1.25 * sides.min(), (n, seed)
            assert near(f.centroid(), [0, 0, 0])
            assert ang(f.heading, NORTH, 0.25)
    sq = fg.Irregular([p(0.5, 0.5), p(0.5, -0.5), p(-0.5, -0.5), p(-0.5, 0.5)], front=0)
    v = sq.vertices()  # given clockwise: turned counterclockwise, front kept first
    assert near(v[0], [0.5, 0.5, 0])
    x, y = v[:, 0], v[:, 1]
    assert (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0
    assert near(sq.eye_point(), [0.5 - 0.1 / math.sqrt(2), 0.5 - 0.1 / math.sqrt(2), 0])
    circle = fg.character("bill_author")
    r = np.linalg.norm(circle.vertices() - circle.centroid(), axis=1)
    assert len(r) == 24 and r.max() / r.min() > 1.07 and r.max() / 0.52 < 1.08, (
        r.max() / r.min(), r.max() / 0.52)


@check
def test_motion_is_one_tween() -> None:
    sq = fg.character("square", heading=NORTH)
    tri = fg.make("tradesman", heading=EAST).move_to(p(-3, 0))
    PURE.clear()
    walk = sq.walk_to(p(3, 0), end_heading=SOUTH)
    # turn east (90°) at 90°/s: 1 s; 3 u at 1 u/s with eased ends: 3.3 s; turn south: 1 s
    assert near(walk.run_time, 1.0 + 3.3 + 1.0)
    play(sq, tri, steps=lambda s: s.play(walk, tri.turn_to(WEST)))
    assert near(sq.centroid(), [3, 0, 0]) and ang(sq.heading, SOUTH)
    assert ang(tri.heading, WEST) and near(tri.centroid(), [-3, 0, 0])
    assert PURE == [True], PURE
    PURE.clear()
    path = [p(3, 2), p(1, 2), p(1, 1)]
    play(sq, steps=lambda s: s.play(sq.walk(path, speed=fg.HURRY)))
    assert near(sq.centroid(), [1, 1, 0]) and ang(sq.heading, SOUTH)
    assert PURE == [True], PURE
    # turns take the shorter way, never under 0.4 s
    t = sq.turn_to(SOUTH + 0.1)
    assert near(t.run_time, 0.4)
    t2 = sq.turn_to(NORTH)
    assert near(t2.run_time, 2.0)
    play(sq, steps=lambda s: s.play(sq.face(p(1, 5))))
    assert ang(sq.heading, NORTH)
    play(sq, steps=lambda s: s.play(sq.turn_by(-np.pi)))
    assert ang(sq.heading, SOUTH)
    # motions chain: the second leg starts where the first ended (frame by frame)
    PURE.clear()
    play(sq, steps=lambda s: s.play(m.Succession(sq.walk_to(p(0, 0)), sq.walk_to(p(0, -2)))))
    assert near(sq.centroid(), [0, -2, 0]) and PURE == [False]


@check
def test_woman_motion() -> None:
    w = fg.Woman(heading=NORTH).move_to(p(0, -1))
    PURE.clear()
    play(w, steps=lambda s: s.play(w.walk_to(p(2, 1), sway="tick")))
    assert near(w.centroid(), [2, 1, 0], 1e-6) and ang(w.heading, np.pi / 4, 1e-6)
    play(w, steps=lambda s: s.play(w.sway(2.0, style="undulation")))
    assert near(w.centroid(), [2, 1, 0], 1e-6) and ang(w.heading, np.pi / 4, 1e-6)
    play(w, steps=lambda s: s.play(w.walk_to(p(2, 3), sway=None, turn=False)))
    assert near(w.centroid(), [2, 3, 0]) and ang(w.heading, np.pi / 4)
    assert PURE == [True, True, True], PURE
    # a Woman's motion is keyframed: no keyframe turns more than 20° from the last, so the
    # gradient's axis (mixed in a straight line between keyframes) never collapses
    turn = w.turn_to(w.heading + np.pi - 0.01)
    turn.begin()
    heads = [w.heading] + [key(w.copy()).heading for key in turn.keys[1:]]
    steps = np.abs([fg._wrap(b - a) for a, b in zip(heads, heads[1:])])
    assert len(turn.keys) >= 10 and steps.max() <= math.radians(20) + 1e-9, (len(turn.keys), steps)
    hold = fg.Woman().walk_to(p(3, 0), sway=None, turn=False)
    hold.begin()
    assert len(hold.keys) < 12, len(hold.keys)  # a straight glide needs few keyframes
    for style in ("tick", "undulation", "copy"):
        curve = fg.sway_curve(style, 3.0)
        ts = np.linspace(0, 3.0, 301)
        vals = np.array([curve(t) for t in ts])
        assert abs(curve(0.0)) < 1e-9 and abs(curve(3.0)) < 1e-6, style
        amp = {"tick": 8, "undulation": 10 * 1.3, "copy": 7}[style]
        assert vals.max() <= math.radians(amp) + 1e-9 and vals.max() > math.radians(amp) * 0.6
    # the front point keeps its course while the back swings
    curve = fg.sway_curve("tick", 2.0)
    ch = fg._Choreo(p(0, 0), NORTH)
    ch.move_to(p(0, 2), run_time=2.0, sway=curve, half=0.5)
    for t in (0.3, 0.8, 1.4):
        c, h = ch.pose(t)
        front = c + 0.5 * fg._u(h)
        assert abs(front[0]) < 1e-9


@check
def test_feel_and_speak() -> None:
    sq = fg.character("square", heading=EAST).move_to(p(-3, 0))
    tri = fg.make("tradesman", heading=WEST).move_to(p(0, 0))
    anim = sq.feel(tri)
    motion = anim.animations[0]
    tc = motion.marks["contact"]
    choreo = motion._plan(sq)
    c, h = choreo.pose(tc)
    front = c + 0.5 * fg._u(h)
    corner = tri.vertices()[np.argmin(np.linalg.norm(tri.vertices() - sq.front(), axis=1))]
    assert near(front, corner, 1e-9)
    PURE.clear()
    scene = play(sq, tri, steps=lambda s: s.play(anim))
    assert PURE == [True], PURE
    assert near(np.linalg.norm(sq.front() - corner), 0.3, 1e-6)  # withdrawn 0.3 u
    assert near(tri.centroid(), [0, 0, 0])  # the felt one stands still
    assert all(not isinstance(x, m.Circle) or isinstance(x, fg.Figure) for x in scene.mobjects)
    pr = fg.Priest(heading=NORTH).move_to(p(3, 0))
    hexa = fg.make("hexagon", heading=WEST).move_to(p(5, 2))
    PURE.clear()
    play(pr, hexa, steps=lambda s: s.play(hexa.feel_round(pr, run_time=2.0)))
    assert PURE == [True], PURE
    d = np.linalg.norm(hexa.front() - pr.centroid())
    assert near(d, 0.52 + 0.3, 1e-6)  # back where it touched his eye, withdrawn 0.3 u
    assert ang(hexa.heading, SOUTH)
    n0 = None

    def steps(s: m.Scene) -> None:
        nonlocal n0
        n0 = len(s.mobjects)
        s.play(sq.speak())
        assert len(s.mobjects) == n0, "the rings were not removed"

    PURE.clear()
    play(sq, steps=steps)
    assert PURE == [True]
    sq.set_eye(0.55)
    PURE.clear()
    play(sq, steps=lambda s: s.play(sq.speak(), sq.eye_to(0.8)))
    play(sq, steps=lambda s: s.play(sq.eye_to(0.55), sq.luster_to(1.15)))
    assert sq.look.eye == 0.55 and sq.look.luster == 1.15


@check
def test_shatter_and_transfix() -> None:
    hexa = fg.make("hexagon", heading=WEST).move_to(p(0, 0))
    soldier = fg.make("soldier", heading=EAST).move_to(p(-3, 0))
    pent = fg.make("pentagon").move_to(p(3, 0))
    frags = pent._fragment_paths(pent.front())
    # five sides of 0.59 u, two pieces each (the crack opens at the contact)
    assert len(frags) == 10, len(frags)
    mid = (pent.vertices()[0] + pent.vertices()[1]) / 2
    assert len(pent._fragment_paths(mid)) == 10
    PURE.clear()

    def steps(s: m.Scene) -> None:
        s.play(soldier.transfix(hexa), pent.shatter(seed=2))
        assert hexa not in s.mobjects and pent not in s.mobjects
        assert soldier in s.mobjects and len(s.mobjects) == 1, s.mobjects

    play(hexa, soldier, pent, steps=steps)
    assert PURE == [True], PURE
    apex = soldier.front()
    assert near(apex[1], 0.0, 1e-9)
    # the apex ends 0.1 u inside the outline: the hexagon faces west, a vertex at x = -0.5
    assert near(apex[0], -0.5 + 0.1, 1e-6), apex
    w = fg.Woman(heading=NORTH)
    assert len(w._fragment_paths(w.front())) == 2


@check
def test_peace_cry_is_a_procedure() -> None:
    w = fg.Woman(heading=EAST).move_to(p(-2, 0))
    PURE.clear()

    walk = w.walk_to(p(2, 0), sway="tick")

    def steps(s: m.Scene) -> None:
        n = len(s.mobjects)
        s.play(walk, w.peace_cry(4.0))
        assert len(s.mobjects) == n

    scene = play(w, steps=steps)
    assert near(walk.run_time, 4.3)  # 4 u at 1 u/s with 0.3 s of eased ends
    assert PURE == [False] and scene.film.frame_count == round(4.3 * 30) + 1
    assert near(w.centroid(), [2, 0, 0], 1e-6)


@check
def test_section_pass() -> None:
    sec = fg.Section(h=-0.7, heading=NORTH)
    assert sec.look.visible == 0.0
    PURE.clear()
    anim = sec.pass_to(0.3, speed=0.4)
    assert near(anim.run_time, 1.0 / 0.4)
    play(sec, steps=lambda s: s.play(anim))
    assert PURE == [True] and sec.h == 0.3 and sec.look.visible == 1.0
    assert near(np.linalg.norm(sec.front() - sec.centroid()), fg.Section.radius_at(0.3), 1e-9)
    play(sec, steps=lambda s: s.play(sec.pass_to(0.8, run_time=1.0)))
    assert sec.h == 0.8 and sec.look.visible == 0.0
    assert near(np.linalg.norm(sec.front() - sec.centroid()), 0.002, 1e-9)


@check
def test_crowd() -> None:
    area = (-12.0, -6.0, 12.0, 6.0)
    block = m.Square(2.0).move_to(p(0, 0))
    crowd = fg.Crowd.random(30, area=area, seed=3, avoid=[block])
    members = crowd.members
    assert len(members) == 30
    kinds = {f.kind for f in members}
    assert "woman" in kinds and "isosceles" in kinds
    assert all(f.look.lite for f in members)
    c = np.array([f.centroid() for f in members])
    r = np.array([f.radius() for f in members])
    gaps = [np.linalg.norm(c[i] - c[j]) - r[i] - r[j] for i in range(30) for j in range(i)]
    assert min(gaps) >= 0.4 - 1e-9, min(gaps)
    assert all(area[0] <= x <= area[2] and area[1] <= y <= area[3] for x, y, _ in c)
    assert all(abs(x) > 1.0 + rr or abs(y) > 1.0 + rr for (x, y, _), rr in zip(c, r))
    before = c.copy()
    PURE.clear()
    play(crowd, steps=lambda s: s.play(crowd.mill(4.0, reach=1.5, seed=1)))
    after = np.array([f.centroid() for f in members])
    moved = np.linalg.norm(after - before, axis=1)
    assert PURE == [True] and moved.max() <= 1.5 + 1e-6 and (moved > 0.1).sum() >= 15
    PURE.clear()
    play(crowd, steps=lambda s: s.play(crowd.drift(p(0.5, 0), 2.0)))
    assert near(np.array([f.centroid() for f in members]) - after, np.tile([1.0, 0, 0], (30, 1)))
    center = members[0].centroid()
    play(crowd, steps=lambda s: s.play(crowd.make_way(center, 1.5)))
    assert crowd.restroke(st.Shot(st.STREET)) is crowd
    assert near(members[3][1].stroke_width, st.Shot(st.STREET).sw(
        getattr(st.Shot(st.STREET).level, members[3]._edge_key)))
    play(crowd, steps=lambda s: s.play(crowd.animate(lambda c: c.restroke(st.Shot(st.ROOM)))))
    for f in members:
        assert np.linalg.norm(f.centroid() - center) >= 1.5 + f.radius() + 0.1 - 1e-6
    assert PURE == [True, True, True], PURE


@check
def test_characters_and_kinds() -> None:
    skip = {"king", "point", "herald"}
    for cid in fg.CHARACTERS:
        if cid in skip:
            continue
        fig = fg.character(cid, heading=NORTH)
        assert isinstance(fig, fg.Figure), cid
        assert fig.title, cid
    assert fg.character("square").look.glow == "gold"
    g = fg.character("grandson")
    assert g.look.luster == 1.1 and g.look.eye == 1.2 and g.R == 0.40
    assert fg.character("sphere").kind == "section"
    assert fg.character("pantocyclus").sides == 10000
    assert fg.character("chromatistes")._pieces is not None
    try:
        fg.character("herald")
    except ValueError:
        pass
    else:
        raise AssertionError("the herald was shown")
    try:
        fg.character("nobody")
    except KeyError:
        pass
    else:
        raise AssertionError("an unknown id passed")
    angles = {"soldier": 2.6, "workman": 4.0, "degraded": 0.65, "police_low": 3.0,
              "police_good": 55.0, "police_cheap": 2.5, "servant": 8.0, "page": 6.0,
              "specimen:7.5": 7.5}
    for kind, a in angles.items():
        f = fg.make(kind)
        assert isinstance(f, fg.Isosceles) and f.angle == a, kind
    sides = {"tradesman": 3, "square": 4, "pentagon": 5, "hexagon": 6, "polygon:12": 12}
    for kind, n in sides.items():
        f = fg.make(kind)
        assert isinstance(f, fg.Regular) and f.n == n, kind
    assert isinstance(fg.make("woman"), fg.Woman) and isinstance(fg.make("priest"), fg.Priest)
    assert len(fg.make("irregular:7").vertices()) == 7
    try:
        fg.make("dragon")
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown kind passed")


@check
def test_seen() -> None:
    sq = fg.Regular(4, heading=NORTH).move_to(p(1, 1))
    seg, lum, rgb, pts = sq._seen_arrays()
    assert seg.shape == (4, 2, 2) and near(lum, 1.0) and near(rgb, np.tile(st.EDGE.to_rgb(),
                                                                            (4, 1)))
    assert near(seg[0, 0], sq.front()[:2])
    sq.set_luster(1.15)
    assert near(sq._seen_arrays()[1], 1.15)
    pr = fg.Priest()
    assert pr._seen_arrays()[0].shape == (24, 2, 2)
    try:
        from flatland import sight
    except ImportError:
        return
    s = sq.seen()
    assert isinstance(s, sight.Sightable) and s.segments.shape == (4, 2, 2)


@check
def test_render_all_classes() -> None:
    figs = [fg.make(k) for k in ("woman", "soldier", "tradesman", "square", "pentagon",
                                  "hexagon", "priest", "irregular:5")]
    figs.append(fg.character("sphere"))
    for k, f in enumerate(figs):
        f.move_to(p(-6 + 1.5 * k, 0))

    def steps(s: m.Scene) -> None:
        s.play(*(f.appear() for f in figs))
        s.play(*(f.turn_by(0.5) for f in figs))
        s.play(*(f.animate(lambda x: x.restroke(st.Shot(st.STREET))) for f in figs))
        s.play(figs[0].vanish())

    PURE.clear()
    scene = play(steps=steps)
    assert PURE == [True, True, True, True], PURE
    assert scene.film.frame_count == int((0.8 + 0.4 + 1.0 + 0.8) * 30) + 1, scene.film.frame_count
    assert near(figs[3][1].stroke_width, st.Shot(st.STREET).sw(3.0))


# ── library pass 2 ──────────────────────────────────────────────────────────────────────


def nodes(anim, kind=m.Animation):  # type: ignore[no-untyped-def]
    """Every animation in a tree of groups, of a kind."""
    out = []
    stack = [anim]
    while stack:
        a = stack.pop()
        if isinstance(a, kind):
            out.append(a)
        stack.extend(getattr(a, "animations", ()))
    return out


def rgba(leaf, which: str = "stroke") -> np.ndarray:  # type: ignore[no-untyped-def]
    return np.asarray(getattr(leaf, f"{which}_rgbas"), dtype=float)


def circle_center(mob: m.Mobject) -> np.ndarray:
    pts = mob.points
    return (pts[0] + pts[len(pts) // 2]) / 2


@check
def test_hypothetical() -> None:
    room = st.Shot(st.ROOM)
    figs = [fg.character("square", heading=0.4).move_to(p(1, 2)),
            fg.make("tradesman", R=1 / math.sqrt(3), heading=NORTH),
            fg.make("soldier", heading=EAST), fg.Woman(heading=2.0).move_to(p(-1, 0)),
            fg.make("priest"), fg.Section(h=0.3), fg.Irregular.perturbed(6, R=0.3, seed=7),
            fg.character("chromatistes")]
    for f in figs:
        n_before, look_before = len(f.family_members_with_points()), f.look
        h = f.hypothetical()
        assert type(h) is type(f) and h.kind == f.kind and h is not f
        assert f.look == look_before and len(f.family_members_with_points()) == n_before
        assert near(h.centroid(), f.centroid(), 1e-9) and ang(h.heading, f.heading, 1e-9)
        assert near(h.vertices(), f.vertices(), 1e-9), type(f)
        body = h[1]
        assert near(rgba(body)[:, :3], np.tile(st.STONE.to_rgb(), (len(rgba(body)), 1)))
        assert near(body.stroke_width, room.sw(1.5)) and near(rgba(body, "fill")[:, 3], 0.0)
        assert near(body.background_stroke_width, 0.0) and len(h[0]) == 0  # no glow
        assert body.paint.dash is not None, type(f)
        assert near(rgba(h[2][0], "fill")[0, 3], 0.0)  # the eye hidden
        seg, *_ = h._seen_arrays()
        assert seg.shape == (0, 2, 2)  # the strip does not see it
        assert h._pieces is None and h.look.hypothetical
    # dashes 6 on 6 off in pixels: a square's outline holds round(perimeter / 12 px) of them
    sq = fg.make("square").hypothetical()
    period, duty, _ = sq[1].paint.dash
    assert near(duty, 0.5) and abs(1 / period - 4 * 0.5 * math.sqrt(2) / room.u(12)) <= 1
    street = st.Shot(st.STREET)
    sq.restroke(street)
    assert near(sq[1].stroke_width, street.sw(1.5))
    assert abs(1 / sq[1].paint.dash[0] - 4 * 0.5 * math.sqrt(2) / street.u(12)) <= 1
    # an Isosceles' sides are cut into even pieces, so the base is not crowded with dashes
    iso = fg.make("soldier").hypothetical()
    pts = iso[1].points
    pieces = np.linalg.norm(pts[3::4] - pts[0::4], axis=1)
    assert len(iso._corner_ix) == 3 and pieces[:-1].max() < 1.3 * fg._PIECE
    # the eye as a small STONE dot
    seen = fg.make("square", heading=EAST).hypothetical(eye=True)
    assert near(rgba(seen[2][0], "fill")[0], [*st.STONE.to_rgb(), 1.0])
    assert near(seen.eye_point(), fg.make("square", heading=EAST).eye_point())
    # a hypothetical Woman keeps her ramp in STONE, so her facing reads
    w = fg.Woman(heading=NORTH).hypothetical()
    a = rgba(w[1])[:, 3]
    assert a[-1] > 0.95 and a[0] < 0.2
    # Thing makes it visible to the strip
    try:
        from flatland import sight
    except ImportError:
        sight = None
    if sight is not None:
        assert len(sight.Thing(sq).seen().segments) >= 4
        assert sight._skipped(sq)  # the strip passes a hypothetical figure by
    # an Isosceles keeps the approved miter joints on its edge and glow copies (ruling 30)
    soldier = fg.make("soldier")
    assert all(x.joint_type == m.LineJointType.MITER for x in (soldier[1], *soldier[0]))
    # it moves, turns, is drawn by Create, shatters silently in dashes: all pure tweens
    ghost = fg.make("pentagon", heading=NORTH).hypothetical().move_to(p(-2, 0))
    PURE.clear()

    def steps(s: m.Scene) -> None:
        s.play(m.Create(ghost))
        s.play(ghost.walk_to(p(1, 0)))
        s.play(ghost.turn_by(0.5))
        n = len(s.mobjects)
        anim = ghost.shatter(seed=3)
        assert not nodes(anim, m.Sound)
        s.play(anim)
        assert ghost not in s.mobjects and len(s.mobjects) == n - 1
        # the fragments, made when they began: dashed STONE pieces
        frags = nodes(anim, fg._Shards)[0].mobject.submobjects
        assert len(frags) == 10 and all(f.paint.dash is not None for f in frags)
        assert all(near(rgba(f)[0, :3], st.STONE.to_rgb()) for f in frags)

    play(ghost, steps=steps)
    assert PURE == [True, True, True, True], PURE
    # a hypothetical Section passes like the Sphere
    sec = fg.Section(h=0.0).hypothetical()
    play(sec, steps=lambda s: s.play(sec.pass_to(0.4, run_time=0.5)))
    assert near(np.linalg.norm(sec.front() - sec.centroid()), fg.Section.radius_at(0.4), 1e-9)
    assert sec[1].paint.dash is not None and sec.look.hypothetical


@check
def test_silent_sounds() -> None:
    sq = fg.character("square", heading=EAST).move_to(p(-3, 0))
    tri = fg.make("tradesman", heading=WEST)
    pr = fg.Priest().move_to(p(3, 0))
    w = fg.Woman()
    for anim in (sq.feel(tri), sq.shatter(), fg.make("soldier").transfix(tri),
                 sq.feel_round(pr), w.peace_cry(2.0)):
        assert not nodes(anim, m.Sound), anim
    import warnings as _w

    with _w.catch_warnings(record=True) as caught:
        _w.simplefilter("always")
        loud = [sq.feel(tri, sound=True), sq.shatter(sound=True), sq.feel_round(pr, sound=True)]
    # with sound=True each carries its effect (skipped, with a warning, only while the effect
    # files are not rendered yet)
    for anim in loud:
        assert len(nodes(anim, m.Sound)) == (0 if caught else 1)


@check
def test_speak_and_face_read_when_they_begin() -> None:
    sq = fg.character("square", heading=EAST).move_to(p(-2, 0))
    anim = sq.speak(rings=3, reach=1.8, color=st.JEWELS["cobalt"])
    rings = nodes(anim, fg._Ring)
    assert len(rings) == 3 and all(r.r1 == 1.8 for r in rings)
    assert near(rgba(rings[0].mobject)[0, :3], st.JEWELS["cobalt"].to_rgb())
    # rings given after a walk in the same play start where the eye has come to
    walk = sq.walk_to(p(1, 0), turn=False)
    talk = sq.speak()
    PURE.clear()
    play(sq, steps=lambda s: s.play(m.Succession(walk, talk)))
    assert PURE == [False], PURE  # the watched figure moved first: frame by frame
    eye = sq.eye_point()
    for r in nodes(talk, fg._Ring):
        assert near(circle_center(r.keys[-1]), eye, 1e-6), (circle_center(r.keys[-1]), eye)
    # nothing moves the speaker first: the play stays one batch
    PURE.clear()
    later = sq.speak()
    play(sq, steps=lambda s: s.play(m.Succession(m.Wait(0.5), later)))
    assert PURE == [True], PURE
    assert near(circle_center(nodes(later, fg._Ring)[0].keys[-1]), sq.eye_point(), 1e-9)
    # a face toward a figure that walks earlier in the line turns to where it went
    other = fg.make("tradesman").move_to(p(4, 0))
    move = other.walk_to(p(1, 3))
    turn = sq.face(other)
    play(sq, other, steps=lambda s: s.play(m.AnimationGroup(
        move, m.Succession(m.Wait(move.run_time + 0.1), turn))))
    want = fg._angle(other.centroid() - sq.centroid())
    assert ang(sq.heading, want, 1e-6), (sq.heading, want)
    # a dim eye still comes to full brightness with the speech
    sq.set_eye(0.6)
    play(sq, steps=lambda s: s.play(sq.speak()))
    assert sq.look.eye == 1.0
    # side colors: [] unpainted, clockwise from the eye once painted
    assert fg.make("pentagon").side_colors() == []
    chrom = fg.character("chromatistes").side_colors()
    assert [c.to_hex() for c in chrom] == [st.JEWELS[k].to_hex() for k in
                                         ("vermilion", "cobalt", "emerald", "gold", "violet")]
    assert fg.make("square").speak(rings=0).run_time > 0  # no rings, no crash


@check
def test_angle_to() -> None:
    iso = fg.Isosceles(2.6, heading=EAST).move_to(p(0, 1))
    apex = iso.front()
    PURE.clear()
    play(iso, steps=lambda s: s.play(iso.angle_to(30.0, side=0.8, run_time=0.6)))
    assert PURE == [True] and iso.angle == 30.0 and iso.side == 0.8
    v = iso.vertices()
    assert near(v[0], apex, 1e-9)
    assert near(np.linalg.norm(v[1] - v[0]), 0.8, 1e-9) and near(np.linalg.norm(v[2] - v[0]), 0.8)
    assert near(np.linalg.norm(v[1] - v[2]), 2 * 0.8 * math.sin(math.radians(15)), 1e-9)
    mid = (v[1] + v[2]) / 2
    assert near(iso.eye_point(), mid + 0.05 * fg._unit(v[0] - mid), 1e-9)  # it rides the base
    core = float(np.linalg.norm(iso[2][0].points[0] - iso.eye_point()))
    assert near(core, 0.035, 1e-6)  # a wide base: the full eye
    assert near(iso.centroid(), fg._area_centroid(v), 1e-9)  # the pivot ring followed
    # pivot "base" keeps the base's middle
    b = fg.Isosceles(10.0, heading=NORTH)
    mid0 = (b.vertices()[1] + b.vertices()[2]) / 2
    play(b, steps=lambda s: s.play(b.angle_to(40.0, pivot="base")))
    v = b.vertices()
    assert near((v[1] + v[2]) / 2, mid0, 1e-9)
    # at 60° the figure is an Equilateral: the people's edge and glow
    spec = fg.make("specimen:59.5", heading=NORTH)
    play(spec, steps=lambda s: s.play(spec.angle_to(60.0)))
    v = spec.vertices()
    sides = np.linalg.norm(np.roll(v, -1, axis=0) - v, axis=1)
    assert near(sides, sides[0], 1e-9) and spec.look.glow == "people"
    assert near(spec[1].stroke_width, st.Shot(st.ROOM).sw(3.0), 1e-9)
    # a hypothetical Isosceles keeps its dashes and corners
    ghost = fg.Isosceles(4.0, heading=NORTH).hypothetical()
    play(ghost, steps=lambda s: s.play(ghost.angle_to(20.0)))
    assert len(ghost.vertices()) == 3 and ghost[1].paint.dash is not None
    assert near(np.linalg.norm(ghost.vertices()[1] - ghost.vertices()[2]),
                2 * math.sin(math.radians(10)), 1e-9)
    try:
        iso.angle_to(10.0, pivot="middle")
    except ValueError:
        pass
    else:
        raise AssertionError("a wrong pivot passed")


@check
def test_grow() -> None:
    sq = fg.make("square", heading=NORTH).move_to(p(1, 1))
    width, glow = sq[1].stroke_width, sq[0][0].stroke_width
    PURE.clear()
    play(sq, steps=lambda s: s.play(sq.grow(2.0)))
    assert PURE == [True] and sq.R == 1.0
    assert near(np.linalg.norm(sq.vertices() - sq.centroid(), axis=1), 1.0, 1e-9)
    assert near(sq.centroid(), [1, 1, 0], 1e-9)
    assert near(sq[1].stroke_width, width) and near(sq[0][0].stroke_width, glow)
    core = float(np.linalg.norm(sq[2][0].points[0] - sq.eye_point()))
    assert near(core, 0.035, 1e-6)  # the eye keeps its size
    assert near(np.linalg.norm(sq.eye_point() - sq.front()), 0.10, 1e-9)  # and its inset
    assert near(sq.radius(), 1.0 + 0.02, 1e-6)
    # a newborn grows to a tall Woman from her back end
    baby = fg.Woman(0.09, heading=EAST).move_to(p(-5.0 + 0.045, -1.7))
    back = baby.back()
    play(baby, steps=lambda s: s.play(baby.grow(12.0, about=back, run_time=0.5)))
    assert near(baby.back(), back, 1e-9) and near(baby.length, 1.08, 1e-9)
    assert near(baby.eye_point(), baby.front(), 1e-9)
    t = baby._stop_t()
    assert near(rgba(baby[1])[:, 3], 0.15 + 0.85 * t ** 1.6)
    # an Isosceles' eye follows its base
    soldier = fg.make("soldier", heading=NORTH)
    play(soldier, steps=lambda s: s.play(soldier.grow(0.5)))
    assert near(soldier.side, 0.5) and near(soldier._eye_spec[0], 0.015)
    # a hypothetical figure grows with even dashes
    ghost = fg.make("hexagon").hypothetical()
    n0 = 1 / ghost[1].paint.dash[0]
    play(ghost, steps=lambda s: s.play(ghost.grow(2.0)))
    assert abs(1 / ghost[1].paint.dash[0] - 2 * n0) <= 1


@check
def test_section_height() -> None:
    sec = fg.Section(h=-0.7, heading=NORTH)
    assert sec.height() == -0.7
    from manimgx.animation import clock

    seen: list[tuple[float, float]] = []
    probe = m.Dot().set_fill(opacity=0)  # an updater: the scene computes every frame
    probe.add_updater(lambda d: seen.append((float(clock.now), sec.height())))

    class S(m.Scene):
        def construct(self) -> None:
            self.add(sec, probe)
            self.play(sec.pass_to(0.3, run_time=2.0))

    S().render()
    during = [(t, h) for t, h in seen if 0.0 < t < 2.0]
    assert during and all(near(h, -0.7 + t / 2.0, 1e-9) for t, h in during), during[:3]
    assert any(h < 0 for _, h in during) and any(h > 0 for _, h in during)
    assert sec.height() == 0.3 and "_passing" not in sec.__dict__
    # in a batch play nobody reads it, and it is right afterwards
    play(sec, steps=lambda s: s.play(sec.pass_to(-0.2, run_time=0.5)))
    assert sec.height() == -0.2


@check
def test_space_figures() -> None:
    try:
        from flatland import space as sp
    except ImportError:
        return
    sq = fg.character("square", heading=EAST).move_to(p(-1, 0, 0.5))
    tri = fg.make("tradesman", heading=WEST).move_to(p(1.2, 0, 0.5))
    small = fg.character("square", R=0.22, scale=0.44, heading=np.pi / 4).move_to(p(2, 2, 0.2))
    room = st.Shot(st.ROOM)
    # drawn small: edge, glow, and eye scale with it
    assert near(small[1].stroke_width, room.sw(3.0) * 0.44)
    assert near(small._eye_spec[0], 0.035 * 0.44)
    assert near(np.linalg.norm(small.eye_point() - small.front()), 0.10 * 0.44, 1e-9)
    # unlit: no material, no 3D shading
    for leaf in (*sq.family_members_with_points(), *small.family_members_with_points()):
        assert getattr(leaf.paint, "material", None) is None and not leaf.paint.shade_in_3d
    walk = sq.walk_to(p(0.0, 0.0))
    talk = sq.speak()
    touch = sq.feel(tri)
    store: dict[str, object] = {}

    class Space(m.ThreeDScene):
        def construct(self) -> None:
            self.camera.background_color = st.SPACE_VOID
            self.set_camera_orientation(phi=60 * m.DEGREES, theta=-90 * m.DEGREES,
                                        focal_distance=60, zoom=1)
            sp.rig(self)
            self.add(sp.Sheet(), sq, tri, small)
            self.play(walk)
            self.play(talk)
            self.play(touch)
            self.play(sq.animate(run_time=0.5).shift(0.4 * m.OUT))
            store["z"] = float(sq.centroid()[2])

    Space().render()
    assert near(store["z"], 0.9, 1e-9)  # it walked in its plane and rose by a shift
    ring = nodes(talk, fg._Ring)[0]
    assert near(circle_center(ring.keys[-1])[2], 0.5, 1e-9)  # the rings in its own plane
    contact = [r for r in nodes(touch, fg._Ring)][0]
    assert near(circle_center(contact.keys[-1])[2], 0.5, 1e-9)


@check
def test_look_to() -> None:
    sq = fg.character("square")
    PURE.clear()
    play(sq, steps=lambda s: s.play(sq.look_to(eye=1.3, luster=1.2, gain=1.3, dim=0.2)))
    assert PURE == [True]
    lk = sq.look
    assert (lk.eye, lk.luster, lk.gain, lk.dim) == (1.3, 1.2, 1.3, 0.2)
    assert isinstance(sq.look_to(), m.Wait)


@check
def test_reshape() -> None:
    sq = fg.make("square", heading=NORTH).move_to(p(0, 0))
    new = np.array([p(0.05, 0.6), p(-0.45, 0.1), p(0.0, -0.5), p(0.55, -0.05)])
    PURE.clear()
    play(sq, steps=lambda s: s.play(sq.reshape(new)))
    assert PURE == [True] and near(sq.vertices(), new, 1e-9) and sq.kind == "irregular"
    assert near(sq.centroid(), fg._area_centroid(new), 1e-9)
    b = fg._unit(new[-1] - new[0]) + fg._unit(new[1] - new[0])
    assert near(sq.eye_point(), new[0] + 0.10 * fg._unit(b), 1e-9)
    for aura in sq[0]:
        assert near(aura.points, sq[1].points, 1e-9)
    # given clockwise, turned round; back to regular, a Regular again
    regular = fg.make("square", heading=NORTH).vertices()
    play(sq, steps=lambda s: s.play(sq.reshape(regular[[0, 3, 2, 1]])))
    assert near(sq.vertices(), regular, 1e-9) and sq.kind == "regular"
    # several reshapes in one line follow one another
    irr = fg.Irregular.perturbed(6, R=0.9, jitter=0.15, angle_jitter=10, seed=61)
    v0 = irr.vertices()
    v1, v2 = v0 * 1.1, v0 * 0.9
    play(irr, steps=lambda s: s.play(m.Succession(irr.reshape(v1, run_time=0.4),
                                                 irr.reshape(v2, run_time=0.4))))
    assert near(irr.vertices(), v2, 1e-9)
    # a painted figure's sides and a hypothetical figure's dashes follow
    chrom = fg.character("chromatistes")
    target = chrom.vertices() + np.array([[0.1, 0.0, 0.0]] * 5) * np.arange(5)[:, None] * 0.2
    play(chrom, steps=lambda s: s.play(chrom.reshape(target)))
    v = chrom.vertices()
    ends = sorted(tuple(np.round(leaf.points[0][:2], 9)) for leaf in chrom._piece_leaves())
    assert ends == sorted(tuple(np.round(q[:2], 9)) for q in v)
    twin = fg.make("square", R=1.0, heading=NORTH).hypothetical()
    shape = twin.vertices() * np.array([1.1, 0.9, 1.0])
    play(twin, steps=lambda s: s.play(twin.reshape(shape, run_time=0.5)))
    assert near(twin.vertices(), shape, 1e-9) and twin[1].paint.dash is not None
    for bad in (fg.Woman(), fg.Priest()):
        try:
            bad.reshape([p(0, 0), p(1, 0)])
        except ValueError:
            pass
        else:
            raise AssertionError("a figure without corners was reshaped")
    try:
        fg.make("square").reshape([p(0, 0), p(1, 0), p(0, 1)])
    except ValueError:
        pass
    else:
        raise AssertionError("a wrong corner count passed")


@check
def test_weep() -> None:
    gf = fg.character("grandfather", heading=NORTH)
    anim = gf.weep(drops=2)
    assert near(anim.run_time, 1.5 + 0.35)
    n0 = None

    def steps(s: m.Scene) -> None:
        nonlocal n0
        n0 = len(s.mobjects)
        s.play(anim)
        assert len(s.mobjects) == n0  # the drops were removed

    PURE.clear()
    play(gf, steps=steps)
    assert PURE == [True], PURE
    drop = nodes(anim, fg._Drop)[0]
    back = fg._u(gf.heading + np.pi)
    start = gf.eye_point() + gf._eye_spec[0] * back
    assert near(circle_center(drop.keys[-1]), start + 0.12 * back, 1e-9)
    assert near(rgba(drop.keys[1], "fill")[0, :3], st.EYE.to_rgb())


@check
def test_flex() -> None:
    baby = fg.Irregular.perturbed(5, R=0.3, jitter=0.15, seed=71)
    v0 = baby.vertices()
    anim = baby.flex(1.4, amplitude=0.04)
    PURE.clear()
    play(baby, steps=lambda s: s.play(anim))
    assert PURE == [True] and near(baby.vertices(), v0, 1e-12)
    worst = max(float(np.max(np.linalg.norm(anim._corners(t) - v0, axis=1)))
                for t in np.linspace(0, 1.4, 50))
    assert 0.01 < worst <= 0.04 + 1e-12, worst
    width = baby[1].stroke_width
    play(baby, steps=lambda s: s.play(baby.flex(2.5, decay=True)))
    assert near(baby.look.firm, 1.2) and near(baby[1].stroke_width, 1.2 * width, 1e-9)
    assert near(baby.vertices(), v0, 1e-12)
    sq = fg.character("square")
    vs = sq.vertices()
    play(sq, steps=lambda s: s.play(sq.wobble(0.06, run_time=1.6)))
    assert near(sq.vertices(), vs, 1e-12) and sq.look.firm == 1.0
    try:
        fg.Woman().flex(1.0)
    except ValueError:
        pass
    else:
        raise AssertionError("a Woman flexed")


@check
def test_feel_round_fraction() -> None:
    sec = fg.Section(h=0.3, heading=NORTH)
    r = fg.Section.radius_at(0.3)
    wife = fg.Woman(heading=-np.pi / 2 + 0.1).move_to(p(0, 0))
    a0 = np.pi / 2 + 0.1  # she touches the rim there, facing the center
    wife.move_to(sec.centroid() + (r + 0.5) * fg._u(a0))
    wife.rotate(fg._wrap(a0 + np.pi - wife.heading))
    anim = wife.feel_round(sec, run_time=1.2, fraction=0.03)
    play(sec, wife, steps=lambda s: s.play(anim))
    front = wife.front() - sec.centroid()
    assert near(np.linalg.norm(front[:2]), r, 1e-6)  # still in contact
    assert ang(fg._angle(front), a0 + 0.03 * 2 * np.pi, 1e-6)  # 10.8° counterclockwise
    assert ang(wife.heading, fg._angle(-front), 1e-6)  # her line toward his center
    # clockwise
    wife2 = fg.Woman().move_to(sec.centroid() + (r + 0.5) * fg._u(a0))
    wife2.rotate(fg._wrap(a0 + np.pi - wife2.heading))
    play(sec, wife2, steps=lambda s: s.play(wife2.feel_round(sec, run_time=1.0, fraction=0.05,
                                                             ccw=False)))
    assert ang(fg._angle(wife2.front() - sec.centroid()), a0 - 0.05 * 2 * np.pi, 1e-6)


@check
def test_behaviors() -> None:
    w = fg.Woman(heading=NORTH).move_to(p(0, 0))
    front = w.front()
    offsets: list[float] = []
    axes: list[float] = []
    w_probe = m.Dot().set_fill(opacity=0)

    def probe(d: m.Mobject) -> None:
        offsets.append(w._sway_offset())
        a, b = w[1].get_gradient_start_and_end_points()  # her ramp turns with her line
        axes.append(abs(fg._wrap(fg._angle(b - a) - w.heading)))

    w_probe.add_updater(probe)

    class Sway(m.Scene):
        def construct(self) -> None:
            self.add(w, w_probe)
            self.play(w.swaying("tick"))
            self.wait(2.0)
            assert near(w.front(), front, 1e-9)  # the front point stays
            self.play(w.walk_to(p(2, 0)))  # she walks while swaying: no sway of her own
            self.wait(0.5)
            self.play(w.still(ramp=0.4))
            self.wait(0.6)

    Sway().render()
    peak = max(abs(x) for x in offsets)
    assert math.radians(6) < peak <= math.radians(8) + 1e-6, math.degrees(peak)
    assert max(axes) < 1e-3, max(axes)
    assert not w.updaters and abs(w._sway_offset()) < 1e-9
    assert ang(w.heading, EAST, 1e-6)  # her walk was planned from where she stood
    assert near(w.centroid(), [2, 0, 0], 1e-6)
    # keep_facing follows a moving figure until stop_facing
    looker = fg.make("pentagon", heading=NORTH).move_to(p(0, 0))
    target = fg.make("tradesman").move_to(p(3, 0))

    class Face(m.Scene):
        def construct(self) -> None:
            self.add(looker, target)
            self.play(looker.keep_facing(target))
            self.wait(1.5)
            self.play(target.walk_to(p(0, 3)))
            self.wait(1.5)
            self.play(looker.stop_facing())

    Face().render()
    assert ang(looker.heading, NORTH, 0.02) and not looker.updaters
    # speaking: rings every 0.8 s from the eye, silent, until quiet()
    talker = fg.Woman(heading=EAST)
    shown: list[float] = []
    store: dict[str, object] = {}

    class Talk(m.Scene):
        def construct(self) -> None:
            self.add(talker)
            anim = talker.speaking(interval=0.8)
            self.play(anim)
            chatter = anim.mobject
            store["chatter"] = chatter
            probe = m.Dot().set_fill(opacity=0)
            probe.add_updater(lambda d: shown.append(max(
                float(rgba(r)[0, 3]) for r in chatter.submobjects)))
            self.add(probe)
            self.wait(2.0)
            self.play(talker.quiet())
            self.wait(1.5)
            store["after"] = [float(rgba(r)[0, 3]) for r in chatter.submobjects]
            store["updaters"] = list(chatter.updaters)

    Talk().render()
    assert max(shown) > 0.2 and store["after"] == [0.0] * len(store["after"])
    assert store["updaters"] == []


@check
def test_shade_ends_and_luster_seen() -> None:
    w = fg.Woman(heading=EAST)
    PURE.clear()
    play(w, steps=lambda s: s.play(w.shade_ends(0.7, run_time=0.5)))
    assert PURE == [True] and w.look.shade == 0.7
    t = w._stop_t()
    plain = 0.15 + 0.85 * t ** 1.6
    a = rgba(w[1])[:, 3]
    mid = np.abs(2 * t - 1) <= 0.3
    assert near(a[mid], plain[mid]) and a[-1] < 0.31 * plain[-1] + 1e-9
    seg, lum, rgb, pts = w._seen_arrays()
    assert seg.shape == (8, 2, 2) and near(pts[0, 2], 1.30 * 0.3) and near(pts[1, 2], 0.35 * 0.3)
    assert near(lum[4, 0], 0.35 + 0.65 * 0.5)  # the middle unchanged
    w.set_luster(1.2)
    _, lum2, _, pts2 = w._seen_arrays()
    assert near(lum2, lum * 1.2) and near(pts2[:, 2], pts[:, 2] * 1.2)
    w.shade_ends(0.0)
    plain_w = fg.Woman()
    plain_w.set_luster(1.15)
    _, lum3, _, pts3 = plain_w._seen_arrays()
    assert near(lum3, [[0.35 * 1.15, 1.15]]) and near(pts3[:, 2], [1.30 * 1.15, 0.35 * 1.15])


@check
def test_inside() -> None:
    sq = fg.character("square").move_to(p(-1, 0))
    ins = sq.inside(opacity=0.14)
    assert near(rgba(ins, "fill")[0], [*st.EDGE.to_rgb(), 0.14])
    assert near(ins.stroke_width, 0.0) and near(ins.points, sq[1].points)
    PURE.clear()
    play(sq, ins, steps=lambda s: s.play(sq.walk_to(p(2, 1))))
    assert near(ins.points, sq[1].points, 1e-9)  # it kept to the figure
    # faded in and out while the figure turns: it follows, and the fade-out takes it away
    pulse = sq.inside(opacity=0.14)
    mid: list[float] = []

    def steps(s: m.Scene) -> None:
        s.play(sq.turn_by(0.6, speed=1.0), m.Succession(m.FadeIn(pulse, run_time=0.3),
                                                        m.FadeOut(pulse, run_time=0.3)))
        assert pulse not in s.mobjects
        mid.append(1.0)

    play(sq, steps=steps)
    assert mid == [1.0]
    still = sq.inside(color=st.PEARL, opacity=0.08, follow=False)
    assert not still.updaters
    assert len(fg.Woman().inside().points) == 0  # a Woman has no inside


@check
def test_crowd_dots() -> None:
    rng = np.random.default_rng(1)
    pts = fg._spread_points(200, (-50.0, -30.0, 50.0, 30.0), rng)
    d = np.linalg.norm(pts[:, None, :2] - pts[None, :, :2], axis=2) + np.eye(200) * 99
    assert len(pts) == 200 and d.min() >= 0.6 - 1e-9
    dense = fg._spread_points(1200, (1.4, 0.15, 4.0, 2.4), rng)  # s07's Greater Number
    assert len(dense) == 1200 and dense[:, 0].min() >= 1.4 and dense[:, 0].max() <= 4.0
    assert dense[:, 1].min() >= 0.15 and dense[:, 1].max() <= 2.4
    try:
        from flatland import chroma
    except ImportError:
        return
    if not hasattr(chroma, "Populace"):
        print("  (test_crowd_dots: chroma.Populace is not built yet; Crowd.dots untested)")
        return
    pop = fg.Crowd.dots(300, area=(-20.0, -10.0, 20.0, 10.0), opacity=0.6, seed=2)
    assert isinstance(pop, chroma.Populace)
    clouds = [x for x in pop.family_members_with_points() if isinstance(x, m.PMobject)]
    assert sum(len(c.points) for c in clouds) == 300
    assert all(near(np.asarray(c.paint.fill)[:, 3], 0.6) for c in clouds)


@check
def test_counselors() -> None:
    a = fg.character("counselors")
    b = fg.character("counsellors")
    assert isinstance(a, fg.Priest) and isinstance(b, fg.Priest) and a.sides == b.sides == 600
    assert fg.CHARACTER_ALIASES["counsellors"] == "counselors"


# ── library pass 2, verification fixes ──────────────────────────────────────────────────


def frontier(fig: fg.Figure, store: list):  # type: ignore[no-untyped-def]
    """An invisible dot whose updater records (scene time, fig.front()) every frame (an
    updater: the plays it is in are computed frame by frame)."""
    from manimgx.animation import clock

    d = m.Dot().set_fill(opacity=0)
    d.add_updater(lambda _: store.append((float(clock.now), fig.front().copy())))
    return d


@check
def test_transfix_sound() -> None:
    # s10.035, s10.043 write transfix(victim, sound=False)
    a = fg.make("soldier", heading=EAST).move_to(p(-3, 0))
    b = fg.make("soldier", heading=WEST).move_to(p(-1, 0))
    assert not nodes(a.transfix(b), m.Sound) and not nodes(a.transfix(b, sound=False), m.Sound)
    import warnings as _w

    with _w.catch_warnings(record=True) as caught:
        _w.simplefilter("always")
        loud = a.transfix(b, sound=True)
    assert len(nodes(loud, m.Sound)) == (0 if caught else 1)


@check
def test_look_changes_never_stop_a_motion() -> None:
    # a look change begun while the figure walks waits, and lands as the walk ends
    sq = fg.character("square", heading=EAST).move_to(p(-3, 0))
    play(sq, steps=lambda s: s.play(m.AnimationGroup(
        sq.walk_to(p(3, 0), turn=False),
        m.Succession(m.Wait(1.0), sq.look_to(luster=1.2, eye=1.3)))))
    ref = fg.character("square")
    ref.set_luster(1.2)
    ref.set_eye(1.3)
    assert near(sq.centroid(), [3, 0, 0], 1e-6) and (sq.look.luster, sq.look.eye) == (1.2, 1.3)
    assert near(rgba(sq[0][0])[0, 3], rgba(ref[0][0])[0, 3])
    assert near(rgba(sq[2][0], "fill"), rgba(ref[2][0], "fill"))
    # a dim-eyed speaker who walks: the speech's brightening never stops the walk
    sq.set_eye(0.55)
    play(sq, steps=lambda s: s.play(m.AnimationGroup(
        sq.walk_to(p(-3, 0), turn=False), m.Succession(m.Wait(1.0), sq.speak()))))
    assert near(sq.centroid(), [-3, 0, 0], 1e-6) and sq.look.eye == 1.0
    assert near(rgba(sq[2][0], "fill")[0, 3], 1.0)
    # a walk begun while the eye brightens: the eye rests bright (its look), not half-way
    sq.set_eye(0.55)
    play(sq, steps=lambda s: s.play(m.AnimationGroup(
        sq.speak(), m.Succession(m.Wait(0.15), sq.walk_to(p(0, 0), turn=False)))))
    assert sq.look.eye == 1.0 and near(rgba(sq[2][0], "fill")[0, 3], 1.0)
    # begun together, look changes and a walk compose, as before
    play(sq, steps=lambda s: s.play(sq.eye_to(1.2), sq.luster_to(1.1), sq.walk_to(p(1, 1))))
    ref = fg.character("square")
    ref.set_eye(1.2)
    ref.set_luster(1.1)
    assert (sq.look.eye, sq.look.luster) == (1.2, 1.1) and near(sq.centroid(), [1, 1, 0], 1e-6)
    assert near(rgba(sq[0][0])[0, 3], rgba(ref[0][0])[0, 3])
    assert near(rgba(sq[2][0], "fill"), rgba(ref[2][0], "fill"))


@check
def test_paint_settles_after_a_takeover() -> None:
    # a walk begun during a zoom's restroke ends with the zoom's widths
    w1 = st.Shot(st.ROOM / 2)
    for wait in (0.5, 1.2):  # the walk ends before the zoom, or after it
        sq = fg.character("square", heading=EAST).move_to(p(-3, 0))
        play(sq, steps=lambda s, sq=sq, wait=wait: s.play(m.AnimationGroup(
            sq.animate(lambda x: x.restroke(w1), run_time=2.0),
            m.Succession(m.Wait(wait), sq.walk_to(p(-1, 0), turn=False)))))
        assert near(sq[1].stroke_width, w1.sw(w1.level.edge), 1e-9)
        assert sq.look.shot_width == w1.width
    # a whole-line look change and a shorter walk on a cue: no drop back as the walk ends
    gs = fg.character("grandson", heading=EAST).move_to(p(-2, 0))
    look = gs.look_to(luster=1.3, eye=1.4)
    look.run_time = 6.0
    widths: list[float] = []
    probe = m.Dot().set_fill(opacity=0)
    probe.add_updater(lambda _: widths.append(float(gs[2][0].stroke_width)))
    play(gs, probe, steps=lambda s: s.play(m.AnimationGroup(
        look, m.Succession(m.Wait(2.0), gs.walk_to(p(-0.4, 0), turn=False)))))
    assert all(b >= a - 1e-9 for a, b in zip(widths, widths[1:]))
    ref = fg.character("grandson")
    ref.set_luster(1.3)
    ref.set_eye(1.4)
    assert near(gs[2][0].stroke_width, ref[2][0].stroke_width, 1e-9)
    # a walk begun while the figure fades in: it ends at full strength, not half faded
    for wait, goal in ((0.3, p(1, 0)), (0.1, p(-2.8, 0))):  # the fade ends first, or the walk
        fig = fg.character("square", heading=EAST).move_to(p(-3, 0))
        play(steps=lambda s, fig=fig, wait=wait, goal=goal: s.play(m.AnimationGroup(
            fig.appear(), m.Succession(m.Wait(wait), fig.walk_to(goal, turn=False)))))
        assert near(rgba(fig[1])[0, 3], 1.0) and near(rgba(fig[2][0], "fill")[0, 3], 1.0)
        assert near(fig.centroid(), goal, 1e-6)
    # a tween that ran alone leaves the paint it found (here, set by the scene directly)
    ghost = fg.make("tradesman").hypothetical()
    ghost[1].set_stroke(opacity=0.9, family=False)
    play(ghost, steps=lambda s: s.play(ghost.walk_to(p(1, 0))))
    assert near(rgba(ghost[1])[0, 3], 0.9)
    # a shape tween taken over keeps its attributes true to the shape it was left with
    spec = fg.make("specimen:10", heading=NORTH)
    play(spec, steps=lambda s: s.play(m.AnimationGroup(
        spec.angle_to(50.0, run_time=2.0),
        m.Succession(m.Wait(1.0), spec.walk_to(p(0, 2), turn=False)))))
    v = spec.vertices()
    a, b = v[1] - v[0], v[2] - v[0]
    shown = math.degrees(math.acos(np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b)))
    assert 10.0 < spec.angle < 50.0 and abs(spec.angle - shown) < 1e-6


@check
def test_touch_reads_when_it_begins() -> None:
    # s05.021: the feeler walks up on one cue and feels on a later one: touch and ring agree
    f1 = fg.make("square", heading=NORTH).move_to(p(0, -1.0))
    tri = fg.make("tradesman", heading=SOUTH).move_to(p(0, 0.4))
    corner = tri.vertices()[0]
    walk = f1.walk_to(corner - p(0, 0.65), turn=False)
    feel = f1.feel(tri, hold=0.3)
    t_ring = walk.run_time + 0.5 + feel.animations[0].marks["contact"]
    fronts: list = []
    play(f1, tri, frontier(f1, fronts), steps=lambda s: s.play(m.AnimationGroup(
        walk, m.Succession(m.Wait(walk.run_time + 0.5), feel))))
    touch = min(t for t, q in fronts if np.linalg.norm(q - corner) < 1e-3)
    assert abs(touch - t_ring) < 0.04, (touch, t_ring)
    assert near(circle_center(nodes(feel, fg._Ring)[0].keys[-1]), corner, 1e-6)
    # s05.045: two feels in a Succession: the second goes to the corner the Square faced
    left = fg.Isosceles(59.5, heading=NORTH).move_to(p(-1.0, -0.6))
    right = fg.Isosceles(60.0, heading=NORTH).move_to(p(1.0, -0.6))
    square = fg.character("square", heading=SOUTH).move_to(p(0, 1.2))
    first, second = square.feel(left, hold=0.3), square.feel(right, hold=0.3)
    fronts = []
    play(left, right, square, frontier(square, fronts),
         steps=lambda s: s.play(m.Succession(first, second)))
    apex = right.vertices()[0]
    t_ring = first.run_time + second.animations[0].marks["contact"]
    touch = min(t for t, q in fronts if t > first.run_time and np.linalg.norm(q - apex) < 1e-3)
    assert abs(touch - t_ring) < 0.04
    assert near(circle_center(nodes(second, fg._Ring)[0].keys[-1]), apex, 1e-6)
    # s15.045b: she glides to the rim, then feels round it: the marker starts at her touch
    sec = fg.Section(h=0.0, heading=NORTH)
    r = fg.Section.radius_at(0.0)
    a0 = np.pi / 2 + 0.6
    wife = fg.character("wife")
    wife.rotate(fg._wrap(a0 + np.pi - wife.heading))
    wife.move_to(sec.centroid() + (r + 0.55) * fg._u(a0))
    glide = wife.walk_to(sec.centroid() + (r + 0.5) * fg._u(a0), turn=False, speed=0.5)
    round_ = wife.feel_round(sec, run_time=1.2, fraction=0.03)
    play(sec, wife, steps=lambda s: s.play(m.AnimationGroup(
        glide, m.Succession(m.Wait(glide.run_time + 0.3), round_))))
    end = circle_center(nodes(round_, fg._RimMarker)[0].keys[-1]) - sec.centroid()
    assert ang(fg._angle(end), a0 + 0.03 * 2 * np.pi, 1e-6)
    assert near(np.linalg.norm((wife.front() - sec.centroid())[:2]), r, 1e-6)
    # a transfix after the attacker walked: the victim breaks as the apex enters
    soldier = fg.make("soldier", heading=EAST).move_to(p(-5, 0))
    hexa = fg.make("hexagon", heading=WEST)
    walk = soldier.walk_to(p(-2.5, 0), turn=False)
    blow = soldier.transfix(hexa)
    t_hit = walk.run_time + blow.animations[0].marks["hit"]
    fronts = []
    play(soldier, hexa, frontier(soldier, fronts), steps=lambda s: s.play(m.Succession(walk, blow)))
    entered = min(t for t, q in fronts if t > walk.run_time and q[0] >= -0.4 - 1e-6)
    assert abs(entered - t_hit) < 0.04, (entered, t_hit)
    # shatter: the fragments are made from the figure as it is when they appear
    pent = fg.make("pentagon").move_to(p(-2, 0))
    breaking = pent.shatter(seed=2)
    play(pent, steps=lambda s: s.play(m.Succession(pent.walk_to(p(2, 0)), breaking)))
    frags = nodes(breaking, fg._Shards)[0].mobject.submobjects
    assert len(frags) == 10 and abs(np.mean([f.points.mean(axis=0)[0] for f in frags]) - 2) < 0.6


@check
def test_shards_are_drawn() -> None:
    # the fragments, made as they appear, join the scene (ManimGX brings in only a mobject
    # with something to draw): in a batch play
    pent = fg.make("pentagon")
    breaking = pent.shatter(seed=1)
    group = nodes(breaking, fg._Shards)[0].mobject
    BATCH.clear()
    PURE.clear()
    play(pent, steps=lambda s: s.play(breaking))
    assert PURE == [True] and len(group.submobjects) == 10
    assert all(id(x) in BATCH[-1][1] for x in group.submobjects)
    # and frame by frame
    pent2 = fg.make("pentagon")
    breaking2 = pent2.shatter(seed=1)
    group2 = nodes(breaking2, fg._Shards)[0].mobject
    shown: list[float] = []  # the brightest fragment's opacity while the group is in the scene
    holder: dict[str, m.Scene] = {}
    probe = m.Dot().set_fill(opacity=0)
    probe.add_updater(lambda _: shown.append(
        max((float(rgba(x)[0, 3]) for x in group2.submobjects), default=0.0)
        if any(x is group2 for x in holder["s"].mobjects) else -1.0))

    def steps(s: m.Scene) -> None:
        holder["s"] = s
        s.play(breaking2)
        assert group2 not in s.mobjects  # gone with the fragments' fade

    play(pent2, probe, steps=steps)
    assert max(shown) > 0.5


@check
def test_section_passes() -> None:
    # passes in a Succession each keep the speed (s15.038, s16.002)
    sec = fg.Section(h=0.0)
    passes = [sec.pass_to(0.35), sec.pass_to(0.05), sec.pass_to(0.30)]
    assert near([x.run_time for x in passes], [0.35 / 0.4, 0.30 / 0.4, 0.25 / 0.4], 1e-9)
    play(sec, steps=lambda s: s.play(m.Succession(*passes)))
    assert sec.h == 0.30 and near(sec.pass_to(0.0).run_time, 0.30 / 0.4)
    # height() follows the pass as drawn, inside a group a line stretches to its words
    sec = fg.Section(h=-0.5, heading=NORTH)
    seen: list[tuple[float, float]] = []
    probe = m.Dot().set_fill(opacity=0)
    probe.add_updater(lambda _: seen.append(
        (sec.height(), float(np.linalg.norm(sec.front() - sec.centroid())))))
    group = m.AnimationGroup(sec.pass_to(0.4, run_time=2.0), sec.luster_to(1.2))
    group.run_time = 4.0
    play(sec, probe, steps=lambda s: s.play(group))
    worst = max(abs(fg.Section.radius_at(h) - r) for h, r in seen if abs(h) < 0.57)
    assert worst < 0.005, worst
    assert sec.height() == 0.4


@check
def test_sway_ramps_in_after_a_tween_begun_with_it() -> None:
    # s04.035: m.AnimationGroup(lady.appear(), ..., lady.swaying(...)): her updater waits for
    # the fade; the sway then ramps in instead of jumping in at full swing
    from manimgx.animation import clock

    for begin_with in ("appear", "walk"):
        lady = fg.Woman(heading=NORTH)
        track: list[tuple[float, float]] = []
        probe = m.Dot().set_fill(opacity=0)
        probe.add_updater(lambda _, lady=lady: track.append((float(clock.now),
                                                             lady._sway_offset())))
        first = lady.appear() if begin_with == "appear" else lady.walk_to(p(0, 2))

        def steps(s: m.Scene, lady=lady, first=first) -> None:
            s.add(probe)
            s.play(m.AnimationGroup(first, lady.swaying("tick")))
            s.wait(1.5)
            s.play(lady.still())
            s.wait(0.6)

        play(*([] if begin_with == "appear" else [lady]), steps=steps)
        steps_deg = [abs(math.degrees(b - a)) for (_, a), (_, b) in zip(track, track[1:])]
        assert max(steps_deg) < 2.5, (begin_with, max(steps_deg))
        assert max(abs(o) for _, o in track) > math.radians(6)
        assert not lady.updaters and abs(lady._sway_offset()) < 1e-9
    # at a cut: unsway() ends a running sway at once and stands her as she stood
    w = fg.Woman(heading=NORTH)
    front = w.front()

    def swing(s: m.Scene) -> None:
        s.play(w.swaying("tick"))
        s.wait(0.6)

    play(w, steps=swing)
    assert abs(w._sway_offset()) > math.radians(2)
    assert w.unsway() is w and not w.updaters and abs(w._sway_offset()) < 1e-12
    assert near(w.front(), front, 1e-9) and ang(w.heading, NORTH, 1e-9)



@check
def test_dim_through_animate() -> None:
    """Integration of pass 2 (lineland's report, s13.018 and s13.021): `Figure.dim` through
    `.animate` records as a method and leaves the look dimmed, as `Linelander.dim` does."""
    sq = fg.make("square", heading=NORTH)
    ghost = fg.make("square").hypothetical()
    play(sq, ghost, steps=lambda s: s.play(sq.animate(run_time=0.5).dim(0.3),
                                           ghost.animate.dim(0.4)))
    assert abs(sq.look.dim - 0.3) < 1e-12 and abs(ghost.look.dim - 0.4) < 1e-12
    assert sq.dim == 3 and callable(sq.dim)


@check
def test_seen_follows_a_look_tween() -> None:
    """Integration of pass 2 (the sight builder's request, s12.034, s09.026): while a look
    tween plays, `seen()` reports the luster and the shaded ends the figure shows, read from
    its paint, so the strip brightens and shades off with the plan, not in one step at the end."""
    sq = fg.make("square", heading=NORTH)
    w = fg.Woman(heading=EAST).move_to(p(2, 0))
    lum: list[tuple[float, float]] = []

    def steps(s: m.Scene) -> None:
        def record(dt: float) -> None:  # an updater: the play goes frame by frame, as with a strip
            lum.append((float(sq.seen().luminance.max()), float(w.seen().points[0, 2])))

        s.add_updater(record)
        s.play(sq.luster_to(1.4, run_time=1.0), w.shade_ends(0.7, run_time=1.0))

    play(sq, w, steps=steps)
    sq_l = [a for a, _ in lum]
    w_l = [b for _, b in lum]
    assert abs(sq_l[0] - 1.0) < 1e-6 and abs(sq_l[-1] - 1.4) < 1e-6, (sq_l[0], sq_l[-1])
    mid = [x for x in sq_l if 1.05 < x < 1.35]
    assert len(mid) >= 10, sq_l  # it brightens frame by frame
    assert all(b >= a - 1e-9 for a, b in zip(sq_l, sq_l[1:])), "luster must rise steadily"
    end = 1.30 * float(w._shade(1.0))
    assert w_l[0] > 1.29 and abs(w_l[-1] - end) < 1e-6, (w_l[0], w_l[-1], end)
    assert len([x for x in w_l if end + 0.05 < x < 1.25]) >= 10, w_l  # she shades off gradually
    assert "_look_span" not in sq.__dict__ and "_look_span" not in w.__dict__
    copy = sq.copy()  # a copy carries no running tween
    assert abs(copy._shown()[0] - 1.4) < 1e-9


@check
def test_seen_reads_the_colors_shown() -> None:
    """Integration of pass 2 (the chroma verifier's request, s09.022): a painted figure's
    `seen()` gives each side the color its stroke shows now, so a paint reaches the strip side
    by side as the plan shows it, not when the animation begins."""
    from flatland import chroma

    tri = fg.make("soldier", heading=NORTH)
    rows: list[np.ndarray] = []

    def steps(s: m.Scene) -> None:
        s.add_updater(lambda dt: rows.append(tri._piece_rgb().copy() if tri._pieces else None))
        s.play(chroma.paint(tri, run_time=1.5))

    play(tri, steps=steps)
    final = np.array([m.ManimColor(c).to_rgb() for c in tri._pieces])
    assert near(tri._piece_rgb(), final, 1e-6)
    seen = [r for r in rows if r is not None and r.shape == final.shape]
    assert seen, "the figure was split into sides"
    gray = np.array(m.ManimColor(st.EDGE).to_rgb())
    assert near(seen[0], np.tile(gray, (len(final), 1)), 0.02), seen[0]  # gray when it begins
    halfway = [r for r in seen if 0.05 < np.abs(r - final).max() < np.abs(gray - final).max() - 0.05]
    assert halfway, "the strip would see the colors arrive as they are painted"
    sight_rgb = tri.seen().rgb
    assert near(np.unique(sight_rgb, axis=0), np.unique(final, axis=0), 1e-6)


@check
def test_seen_follows_a_fade() -> None:
    """The strip sees a figure at the opacity it shows (the final review, s01.028). While
    `appear` or `vanish` plays, `seen()` carries the fade's opacity (`Sightable.alpha`, the
    figure's segments one group), read from the pivot ring, which a fade scales with the rest
    and no look paints; a dim leaves it be, and a repaint from the look puts it back to 1."""
    sq = fg.make("square", heading=NORTH)
    w = fg.Woman(heading=EAST).move_to(p(2, 0))
    assert sq.seen().alpha is None and sq._shown_opacity() == 1.0
    ghost = sq.copy().fade(0.6)  # what a fade leaves of it at 40 %
    s = ghost.seen()
    assert near(s.alpha, 0.4) and near(s.group, 0) and len(s.alpha) == len(s.segments)
    assert near(s.luminance, sq.seen().luminance)  # its luster as before, the opacity apart
    faint = w.copy().fade(0.75)
    assert near(faint.seen().alpha, 0.25) and near(faint.seen().point_alpha, 0.25)
    ghost._set_dim(0.5)  # repainted from its look, at full strength: nothing of the fade left
    assert ghost._shown_opacity() == 1.0 and ghost.seen().alpha is None
    track: list[tuple[float, float, bool]] = []

    def steps(s: m.Scene) -> None:
        def record(dt: float) -> None:  # an updater: the play goes frame by frame, as with a strip
            body = float(np.asarray(sq[1].stroke_rgbas, dtype=float)[:, 3].max())
            track.append((sq._shown_opacity(), body, sq in s.mobjects))

        s.add_updater(record)
        s.play(sq.appear(run_time=0.6))
        n_in = len(track)
        s.play(sq.look_to(dim=0.6, run_time=0.5))
        n_dim = len(track)
        s.play(sq.vanish(run_time=0.6))
        track.append((float(n_in), float(n_dim), False))

    play(steps=steps)
    n_in, n_dim = int(track[-1][0]), int(track[-1][1])
    fade_in, dim, fade_out = track[:n_in], track[n_in:n_dim], track[n_dim:-1]
    assert all(abs(o - b) < 1e-9 for o, b, _ in fade_in), fade_in  # its edge's opacity, 1 at rest
    rising = [o for o, _, here in fade_in if here]
    assert rising[0] < 0.05 and abs(rising[-1] - 1.0) < 1e-9
    assert len([o for o in rising if 0.1 < o < 0.9]) >= 6, rising  # frame by frame
    assert all(b >= a - 1e-9 for a, b in zip(rising, rising[1:]))
    assert all(abs(o - 1.0) < 1e-9 for o, _, _ in dim), dim  # a dim is no fade
    assert min(b for _, b, _ in dim) < 0.7  # though the edge dimmed (1 − 0.6 · 0.6 = 0.64)
    shown = [(o, b) for o, b, here in fade_out if here]
    assert all(abs(o - b / 0.64) < 1e-6 for o, b in shown), shown  # the fade, the dim apart
    assert shown[-1][0] < 0.05 and sq._shown_opacity() == 1.0  # FadeOut leaves it as it was


@check
def test_section_pass_seen_as_drawn() -> None:
    """A pass from out of the plane is seen as the pass draws it (the final review,
    s16.080, s17.022). `look.visible` changes only when a pass ends, so `seen()` reads his
    visibility at the height drawn (`Section._seen_visible`), and the strip sees the circle
    grow from its first frames in the plane; a pass going out (s16.070) still fades with the
    plan. Out of the plane, nothing is seen."""
    R = 0.591
    sec = fg.Section(R=R, h=R + 0.2, heading=NORTH)
    assert sec.look.visible == 0.0 and not len(sec.seen().segments)
    seen: list[tuple[float, float, float, int]] = []

    def steps(s: m.Scene) -> None:
        def record(dt: float) -> None:
            got = sec.seen()
            seg = np.asarray(got.segments).reshape(-1, 2)
            span = float(np.ptp(seg[:, 0])) if len(seg) else 0.0
            a = 1.0 if got.alpha is None else float(np.max(got.alpha))
            seen.append((sec.height(), span, a if len(seg) else 0.0, len(s.animations or ())
                         if hasattr(s, "animations") else 0))

        s.add_updater(record)
        s.play(sec.pass_to(0.0, run_time=1.0))
        seen.append((np.nan, np.nan, np.nan, -1))
        s.play(sec.pass_to(R + 0.1, run_time=1.0))

    play(sec, steps=steps)
    cut = next(i for i, x in enumerate(seen) if x[3] == -1)
    coming, going = seen[:cut], seen[cut + 1:]
    inside = [(h, span, a) for h, span, a, _ in coming if abs(h) < R - sec.FADE - 0.01]
    assert len(inside) >= 6, coming  # seen while the pass still plays, not only at its end
    assert all(abs(span - 2 * fg.Section.radius_at(h, R)) < 0.02 and a == 1.0
               for h, span, a in inside), inside  # the circle as drawn, growing
    assert all(a == 0.0 for h, _, a, _ in coming if abs(h) >= R)  # out of the plane: unseen
    assert all(abs(a - sec._visible_at(h)) < 1e-9 for h, _, a, _ in coming + going if a > 0)
    fading = [a for h, _, a, _ in going if 0.0 < a < 1.0]
    assert fading and going[-1][2] == 0.0, going  # going out, he fades with the plan
    assert sec.look.visible == 0.0 and not len(sec.seen().segments)


if __name__ == "__main__":
    failed = [r for r in RESULTS if not r[1]]
    for name, ok, err in RESULTS:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
        if not ok:
            print(err)
    print(f"test_figures: {len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    sys.exit(1 if failed else 0)
