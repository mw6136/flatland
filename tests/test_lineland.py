"""Tests for `flatland.lineland` (bible § 6.1, § 11.1, § 11.9; script/s13.md, script/s14.md).

Run `python tests/test_lineland.py`: it builds every object, renders short scenes with
`Scene().render()` and no output path (frames are counted, not drawn), checks geometry and
numbers with asserts, and prints a summary.
"""

from __future__ import annotations

import math
import sys
import traceback
from collections.abc import Callable

import numpy as np

import manimgx as m
from flatland import lineland as ll
from flatland import style as st

m.config.frame_rate = 30
m.config.simulation_rate = 30

RESULTS: list[tuple[str, bool, str]] = []


def test(fn: Callable[[], None]) -> Callable[[], None]:
    """Run a test function now and record whether its asserts held."""
    try:
        fn()
        RESULTS.append((fn.__name__, True, ""))
    except Exception:  # noqa: BLE001 - a test harness reports every failure
        RESULTS.append((fn.__name__, False, traceback.format_exc()))
    return fn


def close(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(float(a) - float(b)) <= tol


def line_shot() -> None:
    st.set_shot(st.LINE)


def frame_scene(cls: type[m.Scene], width: float = st.LINE) -> type[m.Scene]:
    """A scene class whose camera frame is `width` wide (LINE as `LineScene` sets it)."""

    class Framed(cls):  # type: ignore[valid-type, misc]
        def setup(self) -> None:
            super().setup()
            self.camera.frame.scale(width / m.config.frame_width)
            self.camera.background_color = st.LINE_VOID
            st.set_shot(width)

    Framed.__name__ = cls.__name__
    return Framed


def stroke_alpha(vm: m.VMobject, background: bool = False) -> float:
    rows = vm.background_stroke_rgbas if background else vm.stroke_rgbas
    return float(np.asarray(rows)[:, 3].max())


# ── Linelanders ──────────────────────────────────────────────────────────────────────────


@test
def linelander_kinds() -> None:
    line_shot()
    king = ll.Linelander("king", x=1.0)
    assert king.kind == "king" and close(king.length, ll.KING_LENGTH)
    assert close(king.x, 1.0) and close(king.y, ll.LINE_Y)
    north, south = king.ends()
    assert close(north[0], 1.0 - ll.KING_LENGTH / 2) and close(south[0], 1.0 + ll.KING_LENGTH / 2)
    assert north[0] < south[0], "North is screen-left (§ 14)"
    assert king.title == "the King"
    man = ll.Linelander("man", x=-2.0, length=0.45)
    assert close(man.length, 0.45) and close(ll.Linelander("man").length, 0.42)
    assert close(ll.Linelander("boy").length, 0.20)
    # strokes in px at LINE width (bible § 1.2): men 8, the King 11
    assert close(man.body.stroke_width, st.shot().sw(8.0)), man.body.stroke_width
    assert close(king.body.stroke_width, st.shot().sw(11.0)), king.body.stroke_width
    # the glow: background stroke 1.5×, aura 2.4× and 4× (bible § 6.1)
    assert close(man.body.background_stroke_width, st.shot().sw(12.0))
    assert close(man.glow.stroke_width, st.shot().sw(19.2))
    assert close(man.glow.background_stroke_width, st.shot().sw(32.0))
    # an eye at each end (§ 13): two dots, north first, centered on the ends (s13.045 indexes them)
    assert len(man.eyes) == 2
    centers = [float(np.asarray(e.points)[:, 0].mean()) for e in man.eyes]
    assert close(centers[0], -2.0 - 0.225, 1e-4) and close(centers[1], -2.0 + 0.225, 1e-4)
    # four leaves for a segment (glow, body, two eyes), three for a point (two halo discs, core)
    assert len(man.family_members_with_points()) == 4
    woman = ll.Linelander("woman", x=0.5)
    assert woman.is_point and woman.length == 0.0 and len(woman.family_members_with_points()) == 3
    assert len(woman.eyes) == 1 and woman.eyes[0] is woman.body
    a, b = woman.ends()
    assert np.allclose(a, b) and close(a[0], 0.5)
    core = np.asarray(woman.body.points)
    assert close((core[:, 0].max() - core[:, 0].min()) / 2, 0.032, 1e-4), "core radius 0.032 u"
    # ManimGX still reads the point dimension through `dim`
    assert man.dim == 3 and int(man.dim) == 3
    # elsewhere on another Line (§ 16), and scaled: the ends follow the drawing
    other = ll.Linelander("king", x=-1.4, y=-0.4)
    assert close(other.y, -0.4) and close(other.ends()[0][1], -0.4)
    other.scale(1.8)
    assert close(other.length, 1.8 * ll.KING_LENGTH, 1e-6), other.length
    assert close(other.x, -1.4) and close(other.radius(), 0.9 * ll.KING_LENGTH, 1e-6)
    assert np.allclose(other.centroid(), [-1.4, -0.4, 0.0])
    try:
        ll.Linelander("dog")
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown kind must raise")


@test
def restroke_keeps_screen_size() -> None:
    line_shot()
    man = ll.Linelander("man")
    wide = st.Shot(st.LINE * 2)
    man.restroke(wide)
    factor = (st.LINE / wide.width) ** 0.3  # zoom-out thinning
    assert close(man.body.stroke_width, wide.sw(8.0 * factor)), man.body.stroke_width
    close_shot = st.Shot(st.LINE / 2)
    man.restroke(close_shot)
    assert close(man.body.stroke_width, close_shot.sw(8.0)), "no thinning when closer"
    woman = ll.Linelander("woman")
    woman.restroke(close_shot)
    core = np.asarray(woman.body.points)
    assert close((core[:, 0].max() - core[:, 0].min()) / 2, 0.016, 1e-4), "same px at 2x zoom"


@test
def look_luster_dim_visible() -> None:
    """luster_to as Figure's (glow × (1 + 2 (k − 1))); dim(k) keeps the fraction k and dim(1)
    restores; set_visible multiplies everything; all survive a restroke."""
    line_shot()
    king = ll.Linelander("king")
    g0 = stroke_alpha(king.glow)
    b0 = stroke_alpha(king.body, background=True)
    king.set_luster(1.5)
    assert close(stroke_alpha(king.glow), 2.0 * g0) and close(
        stroke_alpha(king.body, background=True), 2.0 * b0)
    assert close(stroke_alpha(king.body), 1.0), "luster leaves the edge"
    king.restroke(st.Shot(3.2))
    assert close(stroke_alpha(king.glow), 2.0 * g0), "the luster survives a restroke"
    king.set_luster(1.0)
    king.dim(0.3)
    assert close(stroke_alpha(king.body), 0.3) and close(stroke_alpha(king.glow), 0.3 * g0)
    assert close(float(king.eyes[0].fill_opacity), 0.3)
    assert close(king.brightness, 0.3)
    king.dim(1.0)
    assert close(stroke_alpha(king.body), 1.0) and close(stroke_alpha(king.glow), g0)
    king.set_visible(0.0)
    assert close(stroke_alpha(king.body), 0.0) and close(float(king.eyes[1].fill_opacity), 0.0)
    king.set_visible(1.0)
    woman = ll.Linelander("woman")
    h0 = float(woman.glow[0].fill_opacity)
    woman.set_luster(1.25)
    assert close(float(woman.glow[0].fill_opacity), 1.5 * h0)
    woman.dim(0.5)
    assert close(float(woman.body.fill_opacity), 0.5)
    # `.animate.dim(k)` records like a method (s13.040, s13.041, s14.049)
    anim = king.animate(run_time=1.0).dim(0.15)
    assert isinstance(anim, m.Animation)


@test
def hypothetical_bar() -> None:
    """bible § 1.4: a STONE dashed bar, no glow, no eyes; the original untouched (s14.012c)."""
    line_shot()
    king = ll.Linelander("king", x=0.4)
    ghost = king.hypothetical()
    assert ghost is not king and ghost.kind == "king" and ghost.imagined
    assert close(ghost.x, 0.4) and close(ghost.length, ll.KING_LENGTH, 1e-9)
    assert not king.imagined and close(stroke_alpha(king.glow), 0.105)
    assert close(ghost.glow.stroke_width, 0.0) and close(stroke_alpha(ghost.glow), 0.0)
    assert len(ghost.body.get_subpaths()) >= 6, "dashes, not a solid bar"
    rgb = np.asarray(ghost.body.stroke_rgbas)[0, :3]
    assert np.allclose(rgb, m.ManimColor(st.STONE).to_rgb(), atol=1e-6)
    assert close(float(ghost.eyes[0].fill_opacity), 0.0)
    start, end = ghost.ends()
    assert close(start[0], 0.4 - ll.KING_LENGTH / 2, 1e-6) and close(end[0], 0.4 + ll.KING_LENGTH / 2, 1e-6)
    ghost._stir_paint(0.4)  # an imagined Linelander has no light to stir: it stays dashed STONE
    assert np.allclose(np.asarray(ghost.body.stroke_rgbas)[:, :3], m.ManimColor(st.STONE).to_rgb())
    ghost.shift(0.6 * m.UP)
    assert close(ghost.y, ll.LINE_Y + 0.6) and close(king.y, ll.LINE_Y)
    point = ll.Linelander("woman", x=1.0).hypothetical()
    assert point.imagined and close(float(point.body.fill_opacity), 0.0)


@test
def voices_and_dashes() -> None:
    line_shot()
    king = ll.Linelander("king")
    bass = king.voice("bass", reach=3.0)
    assert close(bass.run_time, 3.0 / ll.VOICE_SPEED)
    four = king.voice("both", direction="both", reach=None)
    assert isinstance(four, m.AnimationGroup) and len(four.animations) == 4
    assert all(close(d.run_time, 2 * st.LINE / ll.VOICE_SPEED) for d in four.animations)
    assert not four.animations[0]._fades, "a voice that must arrive does not fade"
    assert len(king.speak().animations) == 2
    assert len(ll.Linelander("woman").speak().animations) == 2
    one = ll.dash(-0.41, "north", reach=1.2)
    assert close(one.run_time, 0.1)
    one.run_time = 3.0  # a cue's span: the dash keeps its speed
    assert close(one.run_time, 0.1)
    both = ll.dash(0.0, "both", dashed=True)
    assert len(both.animations) == 2 and both.animations[0].mobject.paint.dash is not None
    slow = ll.dash(2.0, "north", reach=1.587, speed=0.6, fade=False, hold=True)
    assert close(slow.run_time, 1.587 / 0.6) and not slow.is_remover()
    for bad in (lambda: king.voice("alto"), lambda: ll.dash(0.0, "east")):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("bad names must raise")


@test
def render_voice_reads_speaker_late() -> None:
    """A dash starts where its speaker is when it begins (ruling 25), runs at 12 u/s, and is
    gone at its end; stir and luster tweens render and leave the plain look."""
    store: dict[str, object] = {}

    class Voices(m.Scene):
        def construct(self) -> None:
            king = ll.Linelander("king")
            self.add(king)
            dash = king.voice("tenor", reach=2.4)
            king.shift(1.0 * m.RIGHT)  # after the call, before the play
            seen: list[float] = []
            probe = m.Mobject()
            probe.add_updater(lambda _: seen.append(float(dash.mobject.get_start()[0])))
            self.add(probe)
            before = len(self.mobjects)
            self.play(dash)
            store["first"] = seen[0] if seen else None
            store["gone"] = len(self.mobjects) == before
            store["south"] = float(king.ends()[1][0])
            self.play(king.stir(pulses=2, run_time=1.0))
            store["stirred_rows"] = np.asarray(king.body.stroke_rgbas).copy()
            self.play(king.luster_to(1.5))
            store["luster"] = king.luster
            self.play(king.vanish(0.4))
            store["vanished"] = (king.visible, stroke_alpha(king.body))
            self.play(king.appear(0.4))
            store["back"] = (king.visible, stroke_alpha(king.body))

    film = frame_scene(Voices)().render()
    first = store["first"]
    assert first is not None and abs(first - store["south"]) < 2.4 / 8, (first, store["south"])
    assert store["gone"], "a dash leaves the scene"
    rows = store["stirred_rows"]
    assert np.allclose(rows[:, :3], rows[0, :3]), "after a stir the edge is plain again"
    assert close(store["luster"], 1.5), "luster_to leaves the attribute set"
    assert store["vanished"] == (0.0, 0.0), store["vanished"]
    assert store["back"] == (1.0, 1.0), store["back"]
    assert abs(film.frame_count / 30 - (0.2 + 1.0 + 0.5 + 0.4 + 0.4)) < 0.1, film.frame_count


# ── the world ────────────────────────────────────────────────────────────────────────────


@test
def world_arrangement() -> None:
    line_shot()
    world = ll.LineWorld()
    king = world.king
    assert king is not None and close(king.x, 0.0) and king.kind == "king"
    # § 14: seven Men and a Woman north (left), eight Men and two Women south (right), Men
    # nearest the King (s13.036 "none but Men")
    north, south = world.neighbors(king)
    assert [p.kind for p in north[:8]] == ["man"] * 7 + ["woman"], [p.kind for p in north[:8]]
    assert [p.kind for p in south[:10]] == ["man"] * 8 + ["woman"] * 2
    assert all(n.x < king.x for n in north) and all(s.x > king.x for s in south)
    assert [p.x for p in north] == sorted((p.x for p in north), reverse=True), "nearest first"
    # the King is the longest (§ 14)
    assert all(p.length < king.length for p in world.members if p is not king)
    # gaps 0.12 to 0.26 u, never touching (§ 14)
    xs = [p.extent() for p in world.members]
    gaps = [b[0] - a[1] for a, b in zip(xs, xs[1:], strict=False)]
    assert min(gaps) >= 0.12 - 1e-9 and max(gaps) <= 0.26 + 1e-9, (min(gaps), max(gaps))
    assert world.members == sorted(world.members, key=lambda p: p.x)
    # full Linelanders cover the frame at LINE width and twice it; the far crowd reaches ±500
    lo, hi = world.members[0].extent()[0], world.members[-1].extent()[1]
    assert lo < -st.LINE and hi > st.LINE, (lo, hi)
    pts = np.asarray(world.crowd_men.points)
    assert pts[:, 0].min() < -490 and pts[:, 0].max() > 490
    women = np.asarray(world.crowd_women.points)
    assert len(women) > 300 and np.allclose(women[:, 1], ll.LINE_Y)
    # the Line: x from −500 to 500, STONE at 0.55, 1.2 px (bible § 6.1)
    a, b = world.line.get_start(), world.line.get_end()
    assert close(a[0], -500) and close(b[0], 500) and close(a[1], ll.LINE_Y)
    assert close(world.line.stroke_width, st.shot().sw(1.2))
    assert close(world.line.stroke_opacity, 0.55)
    # z order: the Line under the people (bible § 1.6)
    assert world.line.z_index < king.body.z_index
    # leaves stay modest (bible § 13.2): four a segment, three a point, two for the far crowd
    assert len(world.family_members_with_points()) < 140
    assert not world.moving and not world.dancing and close(world.offset(), 0.0)


@test
def world_with_members() -> None:
    line_shot()
    people = [ll.Linelander("man", x=-1.0), ll.Linelander("woman", x=1.0)]
    world = ll.LineWorld(people, king_x=0.0)
    assert world.king is not None and world.king.kind == "king"
    assert world.king in world.members and len(world.members) == 3
    assert [p.kind for p in world.members] == ["man", "king", "woman"]
    (n, dn), (s, ds) = world.nearest(world.king)
    assert n is people[0] and s is people[1]
    assert close(dn, (0.0 - ll.KING_LENGTH / 2) - (-1.0 + 0.21)), dn
    # what the King sees: tanh(exp((0.5 − d) / 2)) each way (bible § 4.5)
    vn, vs = world.view(world.king)
    assert close(vn, np.tanh(np.exp((0.5 - dn) / 2))) and close(vs, np.tanh(np.exp((0.5 - ds) / 2)))
    lonely = ll.LineWorld([ll.Linelander("king", x=3.0)])
    assert lonely.view(lonely.king) == (0.0, 0.0)
    try:
        world.neighbors(ll.Linelander("man"))
    except ValueError:
        pass
    else:
        raise AssertionError("a stranger has no neighbors")
    # a world without a King (s13.026's demonstration, LR 7b)
    viewer = ll.Linelander("man", x=-0.9, length=0.45)
    demo = ll.LineWorld([viewer], king_x=None)
    assert demo.king is None and demo.members == [viewer] and close(demo.king_x, -0.9)
    try:
        ll.LineWorld(None, king_x=None)
    except ValueError:
        pass
    else:
        raise AssertionError("the default arrangement needs its King")


@test
def crossing_math() -> None:
    square = np.array([[-0.5, -0.5, 0], [0.5, -0.5, 0], [0.5, 0.5, 0], [-0.5, 0.5, 0]])
    assert ll._crossing(square, 0.0) == (-0.5, 0.5)
    assert ll._crossing(square, 0.7) is None
    diamond = np.array([[0, -1, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0]])
    lo, hi = ll._crossing(diamond, 0.5)
    assert close(lo, -0.5) and close(hi, 0.5)


@test
def dance_timing() -> None:
    # the chorus cue: pulses a quarter second apart, the chord at 12.5 s held 4 s, the 101st
    # pulse at 28.75 s, the motion done at 29.0 s (docs/sound.md, `chorus`)
    assert close(ll.LineWorld.dance_length(), 29.0)
    assert close(ll.LineWorld.dance_length(count=20, freeze_at=51), 5.0)
    assert ll.chorus_pulse(-0.1) == 0 and ll.chorus_pulse(0.0) == 1
    assert ll.chorus_pulse(0.26) == 2 and ll.chorus_pulse(12.49) == 50
    assert ll.chorus_pulse(12.5) == 51 and ll.chorus_pulse(16.49) == 51
    assert ll.chorus_pulse(16.5) == 52 and ll.chorus_pulse(28.74) == 100
    assert ll.chorus_pulse(28.75) == 101 and ll.chorus_pulse(60.0) == 101
    for k in range(1, 51):
        assert ll.chorus_pulse(0.25 * (k - 1)) == k
    for k in range(52, 102):
        assert ll.chorus_pulse(16.5 + 0.25 * (k - 52)) == k
    assert close(ll.chorus_offset(0.0625), 1.0) and close(ll.chorus_offset(0.1875), -1.0)
    assert ll.chorus_offset(13.0) == 0.0 and ll.chorus_offset(29.0) == 0.0
    assert ll.chorus_offset(-1.0) == 0.0 and close(ll.chorus_offset(16.5 + 0.0625), 1.0)
    # the motion's wave: from rest heading North, ±amplitude, period 4·A / v / 0.95
    period = ll._wave_period(0.6, 0.8)
    assert close(period, 4 * 0.6 / 0.95 / 0.8)
    assert close(ll._wave(0.0, 0.6, 0.8), 0.0) and ll._wave(0.1, 0.6, 0.8) < 0
    assert close(ll._wave(0.25 * period, 0.6, 0.8), -0.6) and close(ll._wave(0.75 * period, 0.6, 0.8), 0.6)
    slope = (ll._wave(0.2, 0.6, 0.8) - ll._wave(0.1, 0.6, 0.8)) / 0.1
    assert close(slope, -0.8, 1e-9), "the legs run at the speed given"
    for value in (-0.5, -0.1, 0.0, 0.3, 0.55):
        tau = ll._phase_for(value, 0.6, 0.8)
        assert close(ll._wave(tau, 0.6, 0.8), value, 1e-6)
        assert ll._wave(tau + 0.01, 0.6, 0.8) < ll._wave(tau, 0.6, 0.8) + 1e-12, "heading North"
    # start_motion(home_at=): the row passes its rest place heading North exactly then
    ride = ll._Ride()
    v = ll._speed_for(0.0, 0.6, 0.8, "north", 5.0)
    assert abs(v / 0.8 - 1) < 0.35, v
    ride.start(10.0, v, 0.6, "north")
    assert close(ride.motion(15.0), 0.0, 1e-6) and ride.motion(15.05) < 0
    other = ll._Ride()
    other.start(0.0, 0.8, 0.6, "north")
    other.halt(1.0)
    m0 = other.motion(1.0)
    v2 = ll._speed_for(m0, 0.6, 0.8, "south", 7.3)
    other.start(1.0, v2, 0.6, "south")
    assert close(other.motion(1.0001), m0, 1e-3), "a restart does not jump"
    assert close(other.motion(8.3), 0.0, 1e-6) and other.motion(8.35) < 0


@test
def render_motion() -> None:
    """Render the world's tweens and procedures; positions return home; the counter counts."""
    store: dict[str, object] = {}

    class Motion(m.Scene):
        def construct(self) -> None:
            world = ll.LineWorld()
            store["world"] = world
            store["start"] = [p.x for p in world.members]
            self.add(world)
            self.play(world.draw_line(run_time=1.0))
            store["line"] = (world.line.get_start()[0], world.line.get_end()[0])
            dash = world.king.voice("bass", reach=3.0)
            assert close(dash.run_time, 3.0 / ll.VOICE_SPEED)
            before = len(self.mobjects)
            self.play(dash, world.members[0].voice())
            store["dash_gone"] = len(self.mobjects) == before
            self.play(world.to_and_fro(2.0))
            store["moves"] = list(world.moves)
            store["after_fro"] = [p.x for p in world.members]
            self.play(world.dance(count=8, rate=4.0, freeze_at=5, freeze=0.5))
            store["count"] = world.counter.get_value() if world.counter is not None else None
            store["after_dance"] = [p.x for p in world.members]
            self.play(world.dance(count=4, counter=False))

    film = frame_scene(Motion)().render()
    world = store["world"]
    assert isinstance(world, ll.LineWorld)
    lo, hi = store["line"]
    assert close(lo, -500) and close(hi, 500), "the drawn Line ends whole"
    assert store["dash_gone"], "voice dashes leave the scene"
    moves = store["moves"]
    assert moves and all(0 <= a < b <= 2.0 + 1e-9 for a, b in moves)
    assert np.allclose(store["after_fro"], store["start"], atol=1e-6), "to and fro ends home"
    assert store["count"] == 8, store["count"]
    assert np.allclose(store["after_dance"], store["start"], atol=1e-6), "the dance ends home"
    # draw 1.0, voices 0.5 (the longer dash: 6 u at 12 u/s), to and fro 2.0, two dances
    expected = 1.0 + 0.5 + 2.0 + ll.LineWorld.dance_length(count=8, freeze_at=5, freeze=0.5) + 1.0
    assert abs(film.frame_count / 30 - expected) < 0.1, (film.frame_count, expected)


@test
def render_start_motion_halt_riders() -> None:
    """LR 7c: the to-and-fro runs through plays and waits as one function of scene time; a
    tween on a moving member stays in step (composition); riders move with the row; halt
    stops everyone at once and the updaters go (so later plays batch again)."""
    store: dict[str, object] = {"rows": []}

    class Moving(m.Scene):
        def construct(self) -> None:
            world = ll.LineWorld()
            king = world.king
            far0 = float(world.crowd_women.points[0, 0])
            square = m.Square(0.5).move_to([-0.41, 0.0, 0.0])
            arc = m.Line([1.0, -0.5, 0.0], [2.0, -0.5, 0.0])
            self.add(world, square)
            probe = m.Mobject()
            rows = store["rows"]
            probe.add_updater(lambda _: rows.append(
                (self.time, king.x, float(square.get_center()[0]),
                 float(world.members[3].x), float(world.crowd_women.points[0, 0]))))
            self.add(probe)
            t0 = self.time
            store["t0"] = t0
            self.play(world.start_motion(riders=[square]))
            store["moving"] = world.moving
            self.wait(1.0)
            self.play(king.luster_to(1.4, run_time=1.0), world.add_rider(arc))
            self.add(arc)
            self.wait(0.5)
            store["t_halt"] = self.time
            store["arc_before"] = float(arc.get_center()[0])
            self.play(world.halt(), world.drop_rider(square))
            store["after_halt"] = (king.x, float(square.get_center()[0]))
            store["stopped"] = not world.moving
            store["updaters"] = sum(1 for p in world.members if p.updaters) + len(square.updaters)
            self.wait(0.5)
            store["still"] = (king.x, float(square.get_center()[0]))
            store["offset"] = world.offset()
            store["far_moved"] = float(world.crowd_women.points[0, 0]) - far0
            store["arc_after"] = float(arc.get_center()[0])
            store["world"] = world

    frame_scene(Moving)().render()
    world = store["world"]
    t0 = store["t0"]
    rows = store["rows"]
    assert store["moving"] and store["stopped"]
    assert len(rows) > 60
    # every frame: the King, the rider, another member, and the far crowd moved by the row's
    # displacement since the start, the King's luster tween notwithstanding
    for t, kx, sx, mx, fx in rows:
        d = world.offset(t)
        assert close(kx, d, 1e-6), (t, kx, d)
        assert close(sx - (-0.41), d, 1e-6), (t, sx, d)
    # the displacement is the triangle wave from rest heading North at 0.8 u/s
    t_check = t0 + 0.5
    assert close(world.offset(t_check), ll._wave(0.5, 0.6, 0.8), 1e-9)
    assert world.offset(t0 + 0.3) < 0, "North first"
    kx, sx = store["after_halt"]
    assert store["still"] == store["after_halt"], "halted: nobody moves"
    assert close(kx, store["offset"], 1e-6)
    assert store["updaters"] == 0, "the updaters go at the halt"
    assert close(store["far_moved"], store["offset"], 1e-6), "the far crowd moves with the row"


@test
def render_dim_wave_and_figure_rider() -> None:
    """s13.040 and s13.041's dim(k) waves through `.animate`, played; a Figure rider walking
    straight (no turn) while the row moves ends at its target plus the ride (s13.011a)."""
    store: dict[str, object] = {}

    class Ride(m.Scene):
        def construct(self) -> None:
            world = ll.LineWorld()
            others = [p for p in world.members if p is not world.king]
            self.add(world)
            self.play(m.LaggedStart(*(p.animate.dim(0.15) for p in others), lag_ratio=0.03,
                                    run_time=1.0))
            store["dimmed"] = {round(p.brightness, 6) for p in others}
            store["edge"] = stroke_alpha(others[0].body) if not others[0].is_point else float(
                others[0].body.fill_opacity)
            self.play(m.AnimationGroup(*(p.animate.dim(1.0) for p in others), run_time=0.6))
            store["back"] = {round(p.brightness, 6) for p in others}
            try:
                from flatland import figures as fg

                sq = fg.character("square", heading=-np.pi / 2).move_to([-0.41, 0.0, 0.0])
            except Exception:  # noqa: BLE001 - figures may be mid-edit
                store["skip"] = True
                return
            self.add(sq)
            self.play(world.start_motion(riders=[sq]))
            self.wait(0.4)
            t_walk = self.time
            target = np.array([-0.41, -0.35, 0.0])
            self.play(sq.walk_to(target, turn=False))
            t_end = self.time
            store["ride"] = (np.asarray(sq.centroid()) - target,
                             world.offset(t_end) - world.offset(t_walk))
            self.play(world.halt())

    frame_scene(Ride)().render()
    assert store["dimmed"] == {0.15}, store["dimmed"]
    assert close(store["edge"], 0.15, 1e-6), store["edge"]
    assert store["back"] == {1.0}, store["back"]
    if not store.get("skip"):
        delta, ride = store["ride"]
        assert close(delta[0], ride, 1e-5) and close(delta[1], 0.0, 1e-5), (delta, ride)


@test
def render_turning_rider_and_two_tweens() -> None:
    """s13.009 as scripted: the Square rides while he walks down and turns to face the Line
    (a turning tween); his twin walks the same way without riding, so the two differ by the
    ride alone. And two tweens of one moving member at once (a luster and a stir) keep it in
    step with the row."""
    store: dict[str, object] = {"rows": [], "king": []}

    class Turning(m.Scene):
        def construct(self) -> None:
            try:
                from flatland import figures as fg

                a = fg.character("square", heading=5 * np.pi / 4).move_to([0.0, 1.094, 0.0])
                b = fg.character("square", heading=5 * np.pi / 4).move_to([0.0, 1.094, 0.0])
            except Exception:  # noqa: BLE001 - figures may be mid-edit
                store["skip"] = True
                return
            world = ll.LineWorld()
            king = world.king
            self.add(world, a, b)
            t0 = self.time
            rows, kings = store["rows"], store["king"]
            probe = m.Mobject()
            probe.add_updater(lambda _: (
                rows.append(np.asarray(a.centroid()) - np.asarray(b.centroid())
                            - [world.offset(self.time) - world.offset(t0), 0.0, 0.0]),
                kings.append(king.x - world.offset(self.time))))
            self.add(probe)
            target = np.array([-0.41, -0.15, 0.0])
            self.play(world.start_motion(riders=[a]),
                      a.walk_to(target, end_heading=-np.pi / 2, turn=True),
                      b.walk_to(target, end_heading=-np.pi / 2, turn=True))
            self.play(king.luster_to(1.3, run_time=0.8), king.stir(run_time=0.8))
            self.play(world.halt(), world.drop_rider(a))
            store["after"] = (float(a.heading), float(b.heading))

    frame_scene(Turning)().render()
    if store.get("skip"):
        return
    err = [float(np.linalg.norm(r[:2])) for r in store["rows"]]
    assert max(err) < 0.03 and err[-1] < 1e-3, (max(err), err[-1])
    assert max(abs(k) for k in store["king"]) < 1e-6, "two tweens of a moving member"
    ha, hb = store["after"]
    assert close(ha, hb, 1e-6)
    # a zoom built before the ride restrokes the rider with a tween: started after the motion
    # (the motion first in the group), it carries the ride, and the walk's turn must not turn it
    rows: list[np.ndarray] = []

    class Zoomed(m.Scene):
        def construct(self) -> None:
            from flatland import figures as fg

            a = fg.character("square", heading=5 * np.pi / 4).move_to([0.0, 1.094, 0.0])
            b = fg.character("square", heading=5 * np.pi / 4).move_to([0.0, 1.094, 0.0])
            world = ll.LineWorld()
            self.add(world, a, b)
            t0 = self.time
            probe = m.Mobject()
            probe.add_updater(lambda _: rows.append(
                np.asarray(a.centroid()) - np.asarray(b.centroid())
                - [world.offset(self.time) - world.offset(t0), 0.0, 0.0]))
            self.add(probe)
            target = np.array([-0.41, -0.15, 0.0])
            restroke = [x.animate(lambda f: f.restroke(st.Shot(6.4)), run_time=2.5) for x in (a, b)]
            self.play(world.start_motion(riders=[a]), *restroke,
                      a.walk_to(target, end_heading=-np.pi / 2, turn=True),
                      b.walk_to(target, end_heading=-np.pi / 2, turn=True))
            self.play(world.halt())

    frame_scene(Zoomed)().render()
    zerr = [float(np.linalg.norm(r[:2])) for r in rows]
    assert max(zerr) < 1e-6, max(zerr)


@test
def render_motion_in_the_scripts_order() -> None:
    """s13.009, s13.029, s13.030, and s14.044 as written: the zoom's restroke tweens (built
    first, listed first) and a walk come before `start_motion` in the group, `Create(bond_arc)`
    before `add_rider`; the row, the riders, and the arc still move exactly with `offset()`. A
    rider added in a later cue keeps still until it; start, Indicates, and halt in one play."""
    store: dict[str, object] = {"king": [], "twin": []}

    class AsWritten(m.Scene):
        def construct(self) -> None:
            world = ll.LineWorld()
            king = world.king
            self.add(world)
            have_figures = True
            try:
                from flatland import figures as fg

                a = fg.character("square", heading=5 * np.pi / 4).move_to([0.0, 1.094, 0.0])
                b = fg.character("square", heading=5 * np.pi / 4).move_to([0.0, 1.094, 0.0])
                self.add(a, b)
            except Exception:  # noqa: BLE001 - figures may be mid-edit
                have_figures = False
                a = m.Square(0.5).move_to([0.0, 1.094, 0.0])
                b = m.Square(0.5).move_to([0.0, 1.094, 0.0])
                self.add(a, b)
            t0 = self.time
            k0 = king.x
            probe = m.Mobject()
            probe.add_updater(lambda _: store["king"].append(  # type: ignore[union-attr]
                king.x - k0 - (world.offset(self.time) - world.offset(t0))))
            self.add(probe)
            # s13.009: the zoom's restroke tweens are built before start_motion is called
            restroke = [x.animate(lambda f: f.restroke(st.Shot(6.4)), run_time=2.0)
                        for x in (world, a, b) if callable(getattr(x, "restroke", None))]
            target = np.array([-0.41, -0.15, 0.0])
            if have_figures:
                walks = [a.walk_to(target, end_heading=-np.pi / 2, turn=True),
                         b.walk_to(target, end_heading=-np.pi / 2, turn=True)]
            else:
                walks = [a.animate(run_time=1.5).move_to(target),
                         b.animate(run_time=1.5).move_to(target)]
            start = world.start_motion(speed=0.8, amplitude=0.6, riders=[a])
            self.play(*restroke, start, *walks)
            store["twin_end"] = (np.asarray(a.get_center()) - np.asarray(b.get_center())
                                 - [world.offset(self.time) - world.offset(t0), 0.0, 0.0])
            # s13.030: Create(bond_arc) listed before add_rider, the row moving
            arc = m.Line([1.0, -0.6, 0.0], [1.6, -0.6, 0.0])
            c0, o0 = arc.get_center().copy(), world.offset()
            self.play(m.Create(arc, run_time=1.0), world.add_rider(arc))
            self.wait(0.3)
            store["arc"] = (arc.get_center()[0] - c0[0]) - (world.offset() - o0)
            # a rider added in a later cue keeps still until then
            dot = m.Dot([2.0, 0.5, 0.0])
            self.add(dot)
            x0 = float(dot.get_center()[0])
            seen: list[tuple[float, float]] = []
            spy = m.Mobject()
            spy.add_updater(lambda _: seen.append((self.time, float(dot.get_center()[0]))))
            self.add(spy)
            t_cue = self.time + 0.5
            self.play(m.Succession(m.Wait(0.5), world.add_rider(dot)), m.Wait(0.8))
            self.remove(spy)
            store["late_still"] = max(abs(x - x0) for t, x in seen if t < t_cue - 1e-9)
            store["late_rode"] = abs((float(dot.get_center()[0]) - x0)
                                     - (world.offset() - world.offset(t_cue)))
            self.play(world.halt(), world.drop_rider(a), world.drop_rider(arc), world.drop_rider(dot))
            store["after"] = (world.moving, sum(1 for p in world.members if p.updaters),
                              len(a.updaters), len(arc.updaters), len(dot.updaters))
            # s14.044 in one play: start, Indicates on the moving members, a halt in a cue
            n8 = world.neighbors(king)[0][:8]
            x_before = [p.x for p in world.members]
            o2 = world.offset()
            self.play(world.start_motion(speed=0.8, amplitude=0.6),
                      m.LaggedStart(*(m.Indicate(n, color=st.EDGE, scale_factor=1.0) for n in n8),
                                    lag_ratio=0.2, run_time=1.6),
                      m.Succession(m.Wait(2.0), world.halt()))
            d = world.offset() - o2
            store["s14_044"] = (max(abs(p.x - x0_ - d) for p, x0_ in zip(world.members, x_before,
                                                                          strict=True)),
                                world.moving, sum(1 for p in world.members if p.updaters),
                                {round(p.luster, 9) for p in n8})

    frame_scene(AsWritten)().render()
    kerr = max(abs(v) for v in store["king"])  # type: ignore[arg-type]
    assert kerr < 1e-6, f"the King off the motion by {kerr} u with the zoom listed first"
    twin = np.asarray(store["twin_end"])
    assert float(np.linalg.norm(twin[:2])) < 1e-3, twin
    assert abs(store["arc"]) < 1e-6, store["arc"]  # type: ignore[arg-type]
    assert store["late_still"] < 1e-9, store["late_still"]
    assert store["late_rode"] < 1e-6, store["late_rode"]
    assert store["after"] == (False, 0, 0, 0, 0), store["after"]
    err, moving, updaters, lusters = store["s14_044"]  # type: ignore[misc]
    assert err < 1e-6 and not moving and updaters == 0 and lusters == {1.0}, store["s14_044"]


@test
def indicate_lights_and_there_and_back() -> None:
    """`m.Indicate(member, color=st.EDGE)` lights a Linelander (its edge toward EYE, its glow
    up) and leaves it as it was (s13.036, s14.044); the cut pulses the same way (s14.077a);
    a there_and_back dim leaves the attributes as the look it shows (s14.049)."""
    line_shot()
    king = ll.Linelander("king")
    woman = ll.Linelander("woman", x=1.0)
    store: dict[str, object] = {}

    class Lit(m.Scene):
        def construct(self) -> None:
            self.add(king, woman)
            body0 = np.asarray(king.body.stroke_rgbas).copy()
            glow0 = stroke_alpha(king.glow)
            halo0 = float(woman.glow[0].fill_opacity)
            peak: list[tuple[float, float, float]] = []
            spy = m.Mobject()
            spy.add_updater(lambda _: peak.append((
                float(np.asarray(king.body.stroke_rgbas)[0, 2]), stroke_alpha(king.glow),
                float(woman.glow[0].fill_opacity))))
            self.add(spy)
            self.play(m.Indicate(king, color=st.EDGE, scale_factor=1.0),
                      m.Indicate(woman, color=st.EDGE, scale_factor=1.0), run_time=1.0)
            self.remove(spy)
            store["peak"] = (max(b for b, _, _ in peak) - body0[0, 2],
                             max(g for _, g, _ in peak) / glow0, max(h for _, _, h in peak) / halo0)
            store["back"] = (np.allclose(np.asarray(king.body.stroke_rgbas), body0),
                             close(stroke_alpha(king.glow), glow0), king.luster, king.brightness,
                             close(king.length, ll.KING_LENGTH, 1e-9))
            self.play(king.animate(rate_func=m.there_and_back, run_time=0.6).dim(0.8),
                      woman.animate(rate_func=m.there_and_back, run_time=0.6).set_luster(1.4))
            store["tab"] = (king.brightness, woman.luster)
            king.restroke(st.Shot(3.2))
            store["tab_restroked"] = stroke_alpha(king.body)
            self.play(king.animate(run_time=0.4).dim(0.3))
            store["dim"] = (king.brightness, stroke_alpha(king.body))
            # the cut of a square crossing the Line pulses and keeps its length
            world = ll.LineWorld([ll.Linelander("king", x=3.0)])
            sq = m.Square(0.707).move_to([1.0, ll.LINE_Y, 0.0])
            seg = world.cut_by(sq)
            self.add(world, sq, seg)
            core0 = float(np.asarray(seg.stroke_rgbas)[0, 2])
            cut: list[tuple[float, float]] = []
            spy2 = m.Mobject()
            spy2.add_updater(lambda _: cut.append((float(np.asarray(seg.stroke_rgbas)[0, 2]),
                                                   float(seg.get_end()[0] - seg.get_start()[0]))))
            self.add(spy2)
            self.play(m.Indicate(world.cut_of(sq), color=st.EDGE, scale_factor=1.0), run_time=0.8)
            store["cut"] = (max(c for c, _ in cut) - core0, min(w for _, w in cut),
                            max(w for _, w in cut))

    frame_scene(Lit)().render()
    db, glow_up, halo_up = store["peak"]  # type: ignore[misc]
    assert db > 0.05 and glow_up > 1.8 and halo_up > 1.8, store["peak"]
    assert store["back"] == (True, True, 1.0, 1.0, True), store["back"]
    assert store["tab"] == (1.0, 1.0), f"there_and_back ends on the look it began with: {store['tab']}"
    assert close(store["tab_restroked"], 1.0), "a later restroke must not dim it"
    assert store["dim"] == (0.3, 0.3) or (close(store["dim"][0], 0.3) and close(store["dim"][1], 0.3))  # type: ignore[index]
    dc, w0, w1 = store["cut"]  # type: ignore[misc]
    assert dc > 0.05 and abs(w0 - 0.707) < 2e-3 and abs(w1 - 0.707) < 2e-3, store["cut"]


@test
def voices_take_a_shot_and_frame_spans() -> None:
    """voice(shot=, fade=) for a dash built before the zoom it plays after (s13.050a); strain,
    war_cry, and twitter default to the frame the scene shows, twitter following a zoom out
    (s14.033)."""
    line_shot()
    king = ll.Linelander("king")
    wide = st.Shot(12.8)
    v = king.voice("bass", reach=None, shot=wide)
    assert close(v.run_time, 25.6 / ll.VOICE_SPEED) and close(v._length, 0.72)
    assert close(v.mobject.stroke_width, wide.sw(5.0 * ll._zoom_factor(wide)))
    v2 = king.voice("tenor", reach=14.0, fade=False)
    assert not v2._fades and close(v2.run_time, 14.0 / ll.VOICE_SPEED)
    both = king.speak(reach=None, fade=True, shot=wide)
    assert all(d._fades and close(d._length, 0.72) for d in both.animations)
    store: dict[str, object] = {}

    class OffKing(m.Scene):
        def setup(self) -> None:
            super().setup()
            self.camera.frame.scale(st.LINE / m.config.frame_width)
            self.camera.frame.move_to([3.0, 0.0, 0.0])  # x from -0.2 to 6.2
            self.camera.background_color = st.LINE_VOID
            st.set_shot(st.LINE)

        def construct(self) -> None:
            world = ll.LineWorld()
            self.add(world)
            strain = world.strain(run_time=0.6)
            self.play(strain)
            burst = strain.animations[1]
            store["strain"] = (len(burst.mobject.get_subpaths()), len(world._in_span((-0.2, 6.2))))
            cry = world.war_cry(0.6, start_rate=30.0, end_rate=30.0)
            xs: list[float] = []
            spy = m.Mobject()
            spy.add_updater(lambda _: xs.extend(
                float(q[0]) for leaf in cry.mobject.submobjects for q in np.asarray(leaf.points)[::4]
                if leaf.get_stroke_opacity() > 0))
            self.add(spy)
            self.play(cry)
            self.remove(spy)
            store["cry"] = (min(xs), max(xs)) if xs else None
            tw = world.twitter(2.0, rate=60.0)
            sparks: list[tuple[float, float]] = []
            spy2 = m.Mobject()
            spy2.add_updater(lambda _: sparks.extend(
                (self.time, float(q[0])) for q in np.asarray(tw.mobject.submobjects[2].points)
                if float(np.asarray(tw.mobject.submobjects[2].paint.fill)[:, 3].max()) > 0.0))
            self.add(spy2)
            t_start = self.time
            self.play(tw, self.camera.frame.animate(run_time=1.0).scale(2.0))
            store["sparks"] = [(t - t_start, x) for t, x in sparks]

    OffKing().render()
    n_paths, n_in = store["strain"]  # type: ignore[misc]
    assert n_paths == 2 * n_in and n_in > 5, store["strain"]
    lo, hi = store["cry"]  # type: ignore[misc]
    assert lo > -0.2 - 1.3 and hi < 6.2 + 1.3, store["cry"]
    late = [x for t, x in store["sparks"] if t > 1.2]  # type: ignore[union-attr]
    assert late and min(late) >= 3.0 - 6.4 - 1e-6 and max(late) <= 3.0 + 6.4 + 1e-6, (min(late), max(late))
    assert any(x < -0.2 or x > 6.2 for x in late), "the sparks follow the zoom out"


@test
def restroke_keeps_moves_and_z() -> None:
    """Ghost ranks re-laid for a shot keep a move made since (they used to snap back); a
    Linelander's centroid keeps its z (§ 19 lays the King on a plate in Space)."""
    st.set_shot(6.4)
    ranks = ll.ghost_ranks("pentagon", rows=1, cols=4, area=(-2.0, 0.0, 2.0, 0.8))
    row = ranks[0]
    c0 = np.asarray(row.get_center()).copy()
    row.shift(np.array([0.5, 0.2, 0.0]))
    ranks.restroke(st.Shot(12.8))
    assert np.allclose(np.asarray(row.get_center())[:2], c0[:2] + [0.5, 0.2], atol=0.02), row.get_center()
    king = ll.Linelander("king").shift(np.array([0.0, 0.0, 2.0]))
    assert close(king.centroid()[2], 2.0) and close(king.centroid()[0], 0.0)


@test
def render_open_gap() -> None:
    """LR 7d: everything north of the King glides 1.6 u north (the far crowd too); run_time=0
    applies at once."""
    line_shot()
    world = ll.LineWorld()
    king = world.king
    north0 = [p.x for p in world.neighbors(king)[0]]
    south0 = [p.x for p in world.neighbors(king)[1]]
    far = np.asarray(world.crowd_women.points)[:, 0].copy()
    anim = world.open_gap(king, "north", 1.6, run_time=0)
    assert isinstance(anim, m.Animation)
    north1 = [p.x for p in world.neighbors(king)[0]]
    assert np.allclose(np.array(north1), np.array(north0) - 1.6)
    assert np.allclose([p.x for p in world.neighbors(king)[1]], south0)
    far1 = np.asarray(world.crowd_women.points)[:, 0]
    assert np.allclose(far1[far < 0], far[far < 0] - 1.6) and np.allclose(far1[far > 0], far[far > 0])
    store: dict[str, object] = {}

    class Gap(m.Scene):
        def construct(self) -> None:
            w = ll.LineWorld()
            self.add(w)
            s0 = [p.x for p in w.neighbors(w.king)[1]]
            self.play(w.open_gap(w.king, "south", 0.8, run_time=1.0))
            store["moved"] = np.array([p.x for p in w.neighbors(w.king)[1]]) - np.array(s0)
            store["king"] = w.king.x

    film = frame_scene(Gap)().render()
    assert np.allclose(store["moved"], 0.8) and close(store["king"], 0.0)
    assert abs(film.frame_count / 30 - 1.0) < 0.05
    try:
        world.open_gap(king, "east", 1.0)
    except ValueError:
        pass
    else:
        raise AssertionError("a bad side must raise")


@test
def render_chorus() -> None:
    """LR 7e: the dance follows amplitude · chorus_offset(t − t0) through plays, the counter
    counts with the cue, the freeze holds, and the updaters remove themselves at the end."""
    store: dict[str, object] = {"rows": []}

    class Chorus(m.Scene):
        def construct(self) -> None:
            world = ll.LineWorld()
            king = world.king
            counter = m.Integer(0)
            self.add(world, counter)
            rows = store["rows"]
            probe = m.Mobject()
            probe.add_updater(lambda _: rows.append((self.time, king.x, counter.get_value())))
            self.add(probe)
            t0 = self.time - 11.5  # the dance is 11.5 s in: through the freeze and on
            store["t0"] = t0
            world.start_dance(t0, amplitude=0.25, counter=counter)
            self.wait(6.0)
            store["mid"] = world.dancing
            # skip ahead to its end: a second Chorus scheduled near its close
            t1 = self.time - 28.0
            store["t1"] = t1
            world.start_dance(t1, amplitude=0.25, counter=counter)
            self.wait(1.5)
            store["end"] = (world.dancing, sum(1 for p in world.members if p.updaters),
                            king.x, counter.get_value(), len(counter.updaters))
            self.play(king.luster_to(1.2, run_time=0.5))  # batched again: nothing runs

    frame_scene(Chorus)().render()
    t0, t1 = store["t0"], store["t1"]
    rows = store["rows"]
    first = [r for r in rows if r[0] <= t1 + 27.99]
    for t, kx, count in first:
        tt = t - t0
        assert close(kx, 0.25 * ll.chorus_offset(tt), 1e-6), (tt, kx)
        assert count == ll.chorus_pulse(tt), (tt, count)
    frozen = [r for r in first if 12.5 <= r[0] - t0 < 16.5]
    assert frozen and all(close(kx, 0.0) and c == 51 for _, kx, c in frozen), "the freeze"
    assert store["mid"]
    dancing, updaters, kx, count, cu = store["end"]
    assert not dancing and updaters == 0 and close(kx, 0.0) and count == 101 and cu == 0, store["end"]


@test
def render_strain_twitter_war_cry() -> None:
    """LR 7f, 7g: strain lights the Line and sends every member's voices; twitter and the
    war-cry are procedures of two leaves each, gone at their end."""
    store: dict[str, object] = {}

    class Din(m.Scene):
        def construct(self) -> None:
            world = ll.LineWorld()
            self.add(world)
            n0 = len(self.mobjects)
            seen: list[int] = []
            probe = m.Mobject()
            probe.add_updater(lambda _: seen.append(len(self.get_mobject_family_members())))
            self.add(probe)
            strain = world.strain(run_time=1.2, span=(-3.0, 3.0))
            self.play(strain)
            store["line"] = (stroke_alpha(world.line), float(world.line.background_stroke_width))
            dashes = strain.animations[1]
            store["dashes"] = len(dashes.mobject.get_subpaths())
            store["in_span"] = len(world._in_span((-3.0, 3.0)))
            tw = world.twitter(1.0, rate=20.0, span=(-6.4, 6.4))
            lit: list[int] = []
            spy = m.Mobject()
            spy.add_updater(lambda _: lit.append(sum(
                int(np.asarray(pm.paint.fill)[:, 3].max() > 0.5)
                for pm in tw.mobject.submobjects if tw.mobject in self.mobjects)))
            self.add(spy)
            self.play(tw)
            self.remove(spy)
            store["sparks_seen"] = max(lit) if lit else 0
            self.play(world.war_cry(1.0, start_rate=6.0, end_rate=40.0, span=(-3.2, 3.2)))
            store["gone"] = len(self.mobjects) == n0 + 1
            store["peak"] = max(seen) - min(seen)

    film = frame_scene(Din, 12.8)().render()
    alpha, width = store["line"]
    assert close(alpha, 0.55) and close(width, 0.0), "the Line returns to STONE at 0.55"
    assert store["dashes"] == 2 * store["in_span"], (store["dashes"], store["in_span"])
    assert store["gone"], "sparks and dashes leave the scene"
    assert store["sparks_seen"] >= 1, "the sparks join the scene and light"
    assert 0 < store["peak"] <= 5, store["peak"]
    assert abs(film.frame_count / 30 - 3.2) < 0.1, film.frame_count


@test
def census_and_callouts() -> None:
    """LR 7h, 7i: a tag over every member but the King, ordered outward; callouts number the
    nearest members on each side, alternately above and below, typeset once."""
    st.set_shot(12.8)
    world = ll.LineWorld()
    king = world.king
    census = world.census_tags()
    assert len(census.tags) == len(world.members) - 1
    for tag in census.tags:
        p = tag.member
        tick, bar = tag
        assert tick.get_bottom()[1] >= p.y + 0.03 - 1e-6 and close(tick.get_top()[1], p.y + 0.08, 1e-6)
        if p.is_point:  # the tick starts clear of her core
            core_top = float(np.asarray(p.body.points)[:, 1].max())
            assert tick.get_bottom()[1] > core_top, (tick.get_bottom()[1], core_top)
        assert close(bar.get_center()[1], p.y + 0.13, 1e-6)
        if not p.is_point:
            assert close(bar.width, p.length, 1e-6)
        assert close(tick.get_center()[0], p.x, 1e-6)
    order = census.outward(king)
    dists = [abs(t.member.x - king.x) for t in order]
    assert dists == sorted(dists)
    callouts, anim = world.callouts(king, count=12, run_time=4.0)
    assert len(callouts.items) == 24
    north, south = world.neighbors(king)
    for side, people in (("north", north[:12]), ("south", south[:12])):
        items = [it for it in callouts.items if it.side == side]
        items.sort(key=lambda it: abs(it.member.x - king.x))
        assert [it.member for it in items] == people
        for k, it in enumerate(items):
            cy = it.number.get_center()[1]
            assert close(cy, ll.LINE_Y + (0.25 if k % 2 == 0 else -0.25), 1e-6), (side, k, cy)
            assert close(it.number.get_center()[0], it.member.x, 1e-6)
    sub = callouts.in_span(-1.0, 1.0)
    assert 0 < len(sub) < 6
    assert abs(anim.run_time - 4.0) < 1e-6, anim.run_time
    store: dict[str, object] = {}

    class Write(m.Scene):
        def construct(self) -> None:
            self.add(world)
            self.play(m.LaggedStart(*(m.FadeIn(t) for t in order), lag_ratio=0.03, run_time=1.0))
            self.play(anim)
            store["held"] = len(self.mobjects)

    film = frame_scene(Write, 12.8)().render()
    assert abs(film.frame_count / 30 - 5.0) < 0.1


@test
def render_cut_by() -> None:
    """A square rising through the Line leaves a segment of its width until it is gone."""
    store: dict[str, list[tuple[float, float, float]]] = {"spans": []}

    class Exit(m.Scene):
        def construct(self) -> None:
            world = ll.LineWorld()
            square = m.Square(0.707).move_to([2.0, ll.LINE_Y, 0])
            try:
                from flatland import figures as fg

                square = fg.character("square", heading=-3 * np.pi / 4).move_to([2.0, ll.LINE_Y, 0])
            except Exception:  # noqa: BLE001 - figures may not exist yet
                pass
            seg = world.cut_by(square)
            self.add(world, square, seg)

            def look(_: m.Mobject) -> None:
                a, b = seg.get_start(), seg.get_end()
                store["spans"].append((float(a[0]), float(b[0]), float(seg.stroke_opacity)))

            probe = m.Mobject()
            probe.add_updater(look)
            self.add(probe)
            self.play(square.animate(rate_func=m.linear).shift(1.0 * m.UP), run_time=1.0)

    frame_scene(Exit)().render()
    spans = store["spans"]
    assert len(spans) > 20
    first = spans[0]
    assert close(first[1] - first[0], 0.707, 2e-3) and close(first[2], 1.0), first
    visible = [s for s in spans if s[2] > 0.5]
    assert all(close(s[1] - s[0], 0.707, 2e-3) for s in visible), "the cut keeps its length"
    assert close(spans[-1][2], 0.0), "gone once the last side leaves"


@test
def render_cut_by_anim() -> None:
    """LR 7j: the cut starts on its cue (the figure registered then) and `cut_of` is it."""
    store: dict[str, object] = {}

    class Straddle(m.Scene):
        def construct(self) -> None:
            world = ll.LineWorld()
            square = m.Square(0.707).move_to([-1.4955, ll.LINE_Y, 0])
            self.add(world, square)
            anim = world.cut_by_anim(square)
            store["before"] = list(world.cutters)
            seg = world.cut_of(square)
            self.play(m.Succession(m.Wait(0.3), anim))
            store["after"] = list(world.cutters)
            store["in_scene"] = seg in self.mobjects
            store["same"] = world.cut_of(square) is seg
            self.play(square.animate(rate_func=m.linear).shift(0.2 * m.UP), run_time=0.5)
            store["span"] = float(seg.get_end()[0] - seg.get_start()[0])

    frame_scene(Straddle)().render()
    assert store["before"] == [] and len(store["after"]) == 1
    assert store["in_scene"] and store["same"]
    assert close(store["span"], 0.707, 2e-3), store["span"]


# ── the book's figures, the compass, the ghosts ─────────────────────────────────────────


@test
def plate_p61_geometry() -> None:
    plate = ll.plate_p61(king_x=0.0)
    K, Y = ll.KING_LENGTH, ll.LINE_Y
    assert len(plate.dashes) == 15 and len(plate.dots) == 11
    king_bar = plate.dashes[6]
    assert close(king_bar.get_left()[0], -0.5 * K, 1e-6) and close(king_bar.get_right()[0], 0.5 * K, 1e-6)
    assert close(king_bar.stroke_width, st.Shot(12.8).sw(6.0)) and close(plate.dashes[0].stroke_width, st.Shot(12.8).sw(4.0))
    assert close(plate.line.get_left()[0], -9.0 * K, 1e-6) and close(plate.line.get_right()[0], 11.0 * K, 1e-6)
    assert all(close(d.get_center()[1], Y, 1e-6) for d in plate.dots)
    assert close(plate.box.width, 2.35 * K, 1e-6) and close(plate.box.get_bottom()[1], Y + 2.8 * K, 1e-6)
    assert close(plate.my_eye[0].get_center()[0], -1.175 * K, 1e-6)
    assert len(plate.title) == len("Myviewof Lineland".replace(" ", "")), len(plate.title)
    assert plate.title.get_top()[1] > plate.box.get_top()[1] + 0.9 * K
    assert len(plate.caption) == 4 and plate.caption.get_top()[1] < Y - 1.0 * K
    assert len(plate.men_labels) == 4 and len(plate.women_labels) == 2 and len(plate.eyes) == 2
    # the caption group is kept out of the plate's own family (s13.024 adds the plate alone)
    family = {id(x) for x in plate.get_family()}
    assert id(plate.caption) not in family and id(plate.eyes) not in family
    assert all(id(x) in family for x in plate.labels.family_members_with_points())
    assert plate.eyes[0].get_right()[0] <= -0.5 * K + 1e-6 <= plate.eyes[1].get_left()[0] + 1e-6
    assert len(plate.full().get_family()) > len(plate.get_family())
    plate.restroke(st.Shot(25.6))
    assert close(king_bar.stroke_width, st.Shot(25.6).sw(6.0))


@test
def plate_p70_and_hatching() -> None:
    st.set_shot(4.8)
    world = ll.LineWorld()
    world.open_gap(world.king, "north", 1.6, run_time=0)
    square = m.Square(0.707).move_to([-1.4955, ll.LINE_Y, 0])  # the straddle
    hatch = ll.hatching(square)
    lines = hatch.bottom_up()
    assert len(lines) == 16
    ys = [float(h.get_center()[1]) for h in lines]
    assert ys == sorted(ys) and close(ys[1] - ys[0], 0.707 / 16, 1e-6)
    assert all(-1.85 - 0.031 <= h.get_left()[0] and h.get_right()[0] <= -1.14 + 0.031 for h in lines)
    over = [h for h in lines if h.get_left()[0] < -1.85 - 1e-6 or h.get_right()[0] > -1.14 + 1e-6]
    assert 1 <= len(over) <= 6, len(over)
    plate = ll.plate_p70(square, world, frame_left=-3.6)
    # at the p. 70 moment his lower side lies on the Line
    bottoms = [float(h.get_center()[1]) for h in plate.hatching]
    assert min(bottoms) > ll.LINE_Y and max(bottoms) < ll.LINE_Y + 0.707
    top = ll.LINE_Y + 0.707
    assert plate.arch.get_bottom()[1] > ll.LINE_Y + 0.3 and plate.arch.get_top()[1] > top + 0.3
    assert close(plate.lineland_label[0].get_left()[0], -3.3, 0.03)
    assert plate.king_label.get_bottom()[1] > ll.LINE_Y
    assert plate.king_label.get_right()[0] < world.king.x + 0.1, "it ends over the King"
    assert plate.king_label.get_left()[0] > plate.arch.get_right()[0], "clear of the arch"
    assert hasattr(plate, "restroke") and plate.restroke(st.Shot(6.4)) is plate


@test
def compass_and_ghost_ranks() -> None:
    compass = ll.line_compass()
    w, h = 8.0 * 16 / 9, 8.0
    assert close(compass.s.get_right()[0], w / 2 - 0.5, 1e-6)
    assert close(max(compass.n.get_top()[1], compass.s.get_top()[1]), h / 2 - 0.5, 1e-6)
    assert compass.n.get_center()[0] < compass.line.get_center()[0] < compass.s.get_center()[0]
    assert close(compass.line.width, 0.8, 1e-6) and close(compass.line.height, 0.0, 1e-6)
    assert compass.z_index == st.Z.HUD
    st.set_shot(6.4)
    ranks = ll.ghost_ranks("soldier", rows=5, cols=24, area=(-4.0, 0.2, 2.0, 0.95), seed=3)
    assert len(ranks) == 5 and len(ranks.family_members_with_points()) == 5
    for row in ranks:
        assert row.get_left()[0] > -4.1 and row.get_right()[0] < 2.1
        assert row.get_bottom()[1] > 0.15 and row.get_top()[1] < 1.0
        assert len(row.get_subpaths()) >= 24 * 3, len(row.get_subpaths())
    guns = ll.ghost_ranks("pentagon", rows=2, cols=10, area=(-4.0, 1.05, 2.0, 1.45))
    assert len(guns) == 2 and guns[1].get_center()[1] > guns[0].get_center()[1]
    again = ll.ghost_ranks("soldier", rows=5, cols=24, area=(-4.0, 0.2, 2.0, 0.95), seed=3)
    assert np.allclose(again[2].points, ranks[2].points), "seeded"
    try:
        ll.ghost_ranks("dragon", rows=1, cols=1, area=(0, 0, 1, 1))
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown kind must raise")


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, err in RESULTS:
        print(f"{'ok  ' if ok else 'FAIL'} {name:<{width}}")
        if err:
            print(err)
    failed = sum(not ok for _, ok, _ in RESULTS)
    print(f"test_lineland: {len(RESULTS) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
