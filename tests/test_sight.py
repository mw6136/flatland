"""Tests of flatland/sight.py (bible § 4, § 11.5): run `python tests/test_sight.py`.

The ray cast is checked numerically against the bible's cases (a lone segment straight ahead,
a Square corner-on, a Woman end-on, the fog presets of § 6); the strip is attached to a plain
scene and rendered for two seconds with `Scene().render()` and no output path. Library pass 2
adds numeric checks and short renders of `switch_to`, `fog_to`, `freeze_curve`, `reference`,
`hide_label`, `show_label`, two strips (`row=1`), what is in the scene, a Woman's luster,
`LineSight`'s pips and flashes, and `still_strip` with `swim`.
"""

from __future__ import annotations

import sys
import time
import traceback
from pathlib import Path

import manimgx as m
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flatland import figures as fg  # noqa: E402
from flatland import sight  # noqa: E402
from flatland import style as st  # noqa: E402
from flatland import world  # noqa: E402
from flatland.style import p  # noqa: E402

m.config.frame_rate = 30
m.config.simulation_rate = 30
NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
PX = 8 / 1080


def close(a, b, tol=1e-6) -> bool:
    return bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=tol))


def lit(v: np.ndarray, floor: float = 0.01) -> np.ndarray:
    return np.nonzero(v > floor)[0]


def small_render() -> None:
    m.config.pixel_width, m.config.pixel_height = 320, 180


# ── brightness and fog ──────────────────────────────────────────────────────────────────


def test_brightness():
    for fog in (sight.FOG_STREET, sight.FOG_STANDARD, sight.FOG_DENSE):
        assert abs(sight.brightness(fog.near, 1.0, fog) - np.tanh(1.0)) < 1e-12  # 0.76 at d0
        assert sight.brightness(fog.near - 1, 1.0, fog) > sight.brightness(fog.near, 1.0, fog)
        far = sight.brightness(fog.near + fog.length, 1.0, fog)
        assert abs(far - np.tanh(np.exp(-1))) < 1e-12  # fades by e every λ
    assert close(sight.brightness(np.array([1.0, 50.0]), 1.0, sight.FOG_CLEAR), [0.85, 0.85])
    assert sight.brightness(3.0, 1.3, sight.FOG_CLEAR) == 1.0
    assert (sight.FOG_STREET.length, sight.FOG_STREET.near) == (4.0, 2.0)
    assert (sight.FOG_STANDARD.length, sight.FOG_STANDARD.near) == (3.0, 1.5)
    assert (sight.FOG_DENSE.length, sight.FOG_DENSE.near) == (1.2, 1.5)
    assert sight.FOG_CLEAR.length is None
    assert sight.RAYS == 480 and abs(sight.FOV - 2 * np.pi / 3) < 1e-12


def _corner_on(n_sides: int, distance: float, fog: sight.Fog) -> tuple[float, float]:
    """(center, end) brightness of a regular figure seen corner-on from `distance`."""
    fig = fg.Regular(n_sides, heading=SOUTH)
    fig.move_to(p(0, distance + 0.5 - 0.0))
    shift = fig.front()[1] - distance  # put the near vertex exactly `distance` away
    fig.shift(p(0, -shift))
    v = sight.luma(sight.cast(np.zeros(3), NORTH, sight.gather([fig]), fog=fog))
    idx = lit(v, 0.002)
    return float(v[239:241].max()), float(min(v[idx[0]], v[idx[-1]]))


def test_dense_fog_reads_shapes():
    """§ 6 with FOG_DENSE: an Equilateral's line ends at about half its center's brightness,
    a Pentagon's at three quarters."""
    c3, e3 = _corner_on(3, 3.0, sight.FOG_DENSE)
    c5, e5 = _corner_on(5, 3.0, sight.FOG_DENSE)
    assert 0.40 < e3 / c3 < 0.62, e3 / c3
    assert 0.66 < e5 / c5 < 0.85, e5 / c5
    assert e3 / c3 < e5 / c5
    cc, ec = _corner_on(3, 3.0, sight.FOG_CLEAR)  # no fog: every line equally bright
    assert abs(ec - cc) < 0.02


# ── the cast ────────────────────────────────────────────────────────────────────────────


def test_lone_segment_fills_middle_rows():
    seg = sight.Sightable.of_lines(np.array([[[-0.5, 3.0], [0.5, 3.0]]]), 1.0, (1, 1, 1))
    rows = sight.cast(np.zeros(3), NORTH, seg)
    assert rows.shape == (480, 4) and np.all(rows[:, 3] == 1.0)
    v = sight.luma(rows)
    idx = lit(v)
    half = np.degrees(np.arctan(0.5 / 3.0))
    expect = 480 * half / 120
    assert abs((idx[-1] - idx[0] + 1) / 2 - expect) <= 1.5
    assert abs(idx[0] + idx[-1] - 479) <= 1  # centered
    assert np.all(v[idx[0] + 1:idx[-1]] > 0.3)


def test_row_zero_is_left():
    seg = sight.Sightable.of_lines(np.array([[[-3.0, 2.0], [-2.0, 2.0]]]), 1.0)
    v = sight.luma(sight.cast(np.zeros(3), NORTH, seg))
    assert lit(v).max() < 240  # facing North, West is on the left
    v = sight.luma(sight.cast(np.zeros(3), SOUTH, seg))
    assert v.max() == 0  # behind


def test_square_corner_on_peak():
    """A Square seen corner-on shows § 6's peak: brightest where the corner is."""
    sq = fg.character("square", heading=SOUTH).move_to(p(0, 3))
    v = sight.luma(sight.cast(np.zeros(3), NORTH, sight.gather([sq]), fog=sight.FOG_STANDARD))
    idx = lit(v)
    mid = v[idx[0]:idx[-1] + 1]
    assert mid.argmax() in range(len(mid) // 2 - 2, len(mid) // 2 + 3)
    assert max(v[idx[0]], v[idx[-1]]) < 0.95 * v[239:241].max()


def test_woman_lustrous_points():
    """End-on, a Woman is a highly lustrous point facing the eye and a dim one from behind;
    side-on, her line fades from front to back."""
    toward = fg.Woman(heading=SOUTH).move_to(p(0, 3))
    v = sight.luma(sight.cast(np.zeros(3), NORTH, sight.gather([toward])))
    assert 0 < len(lit(v)) <= 6 and v.max() > 0.5
    away = fg.Woman(heading=NORTH).move_to(p(0, 3))
    v2 = sight.luma(sight.cast(np.zeros(3), NORTH, sight.gather([away])))
    assert 0 < v2.max() < 0.45 * v.max()
    side = fg.Woman(heading=EAST).move_to(p(0, 3))
    v3 = sight.luma(sight.cast(np.zeros(3), NORTH, sight.gather([side])))
    idx = lit(v3)
    assert v3[idx[-1]] > 2 * v3[idx[0]]  # front (East, the right) bright, back dim


def test_occlusion_and_walls():
    near = sight.Sightable.of_lines(np.array([[[-1.0, 2.0], [1.0, 2.0]]]), 1.0)
    far = sight.Sightable.of_lines(np.array([[[-3.0, 6.0], [3.0, 6.0]]]), 1.0)
    v = sight.luma(sight.cast(np.zeros(3), NORTH, sight.Sightable.concat([near, far])))
    v_near = sight.luma(sight.cast(np.zeros(3), NORTH, near))
    assert close(v[239:241], v_near[239:241])  # the near segment hides the far one
    h = world.House(p(0, 6))
    wall = sight.luma(sight.cast(np.zeros(3), NORTH, sight.gather([h])))
    person = sight.luma(sight.cast(np.zeros(3), NORTH, sight.gather([fg.Regular(4).move_to(p(0, 6 - 2.83))])))
    assert 0 < wall.max() < person.max()  # inanimate lines are dimmer (0.45)


def test_gather_and_things():
    sq = fg.character("square")
    h = world.House(p(10, 0))
    path = m.Line(p(0, 3), p(1, 3)).set_stroke(st.STONE, width=2)
    text = st.text("not a wall")
    needle = m.Line(p(-1, 2), p(1, 2)).set_stroke(st.EDGE, width=3)
    w = sight.gather([sq, m.VGroup(h, path, text), sight.Thing(needle)], exclude=sq)
    assert len(w.segments) == 7 + 1 + 1  # the house, the needle, the plain path
    bright = np.nonzero(np.isclose(w.luminance[:, 0], 1.0))[0]
    assert len(bright) == 1 and close(w.rgb[bright[0]], st.EDGE.to_rgb(), 1e-6)
    assert np.isclose(w.luminance, 0.45).all(axis=1).sum() == 8
    e = sight.Eye(p(0, -1), NORTH)
    assert close(e.eye_point(), p(0, -1)) and e.heading == NORTH
    e.turn_to(EAST).move_to(p(2, 2))
    assert e.heading == EAST and close(e.eye_point(), p(2, 2))
    assert sight.Sightable.concat([]).segments.shape == (0, 2, 2)
    circle = m.Circle(radius=1).set_stroke(st.STONE, width=2)
    assert len(sight.chords(circle)) == 8 * 4  # arcs become chords


def test_thing_sees_a_figure_whole():
    """A Thing wrapping a figure sees its outline (closed for a polygon, open for a Woman) in
    `EDGE`, whatever its stroke looks like (a hypothetical figure is drawn dashed)."""
    tri = fg.make("tradesman", heading=SOUTH).move_to(p(0, 3))
    s = sight.Thing(tri).seen()
    assert len(s.segments) == 3 and close(s.rgb[0], st.EDGE.to_rgb(), 1e-6)
    assert close(s.segments[0, 1], s.segments[1, 0]) and close(s.segments[2, 1], s.segments[0, 0])
    lady = fg.Woman(heading=EAST).move_to(p(0, 3))
    s2 = sight.Thing(lady, luminance=0.8).seen()
    assert len(s2.segments) == 1 and np.allclose(s2.luminance, 0.8)
    if hasattr(tri, "hypothetical"):  # figures' bible § 1.4 figure: unseen unless a Thing
        ghost = tri.hypothetical()
        assert len(sight.gather([ghost]).segments) == 0
        s3 = sight.Thing(ghost).seen()
        assert len(s3.segments) == 3 and close(s3.segments[:, 0], tri.vertices()[:, :2], 1e-6)


def test_cast_speed():
    """The cast stays inside the strip's budget (bible § 4.4): 480 rays, a street's world."""
    st.set_shot(st.STREET)
    rect = (-576, 60, -540, 80)
    town = world.TOWN.build(rect, detail="plan")
    crowd = fg.Crowd.random(30, area=(-572, 62, -544, 78), seed=3)
    w = sight.gather([town, crowd])
    best = 1e9
    for _ in range(5):
        t = time.perf_counter()
        for _ in range(20):
            sight.cast(p(-558, 63), NORTH, w, fog=sight.FOG_STREET)
        best = min(best, (time.perf_counter() - t) / 20)
    print(f"      cast: {len(w.segments)} segments, {1000 * best:.2f} ms (best of 5)")
    # the budget is 10 ms (measured 1.1 to 2.5 ms on an idle machine); the bound here is
    # loose because the machine is shared, and catches only a gross regression
    assert best < 0.040
    st.set_shot(st.ROOM)


# ── the strip ───────────────────────────────────────────────────────────────────────────


def test_strip_layout():
    sq = fg.character("square")
    s = sight.SightStrip(sq, [], fog=sight.FOG_STREET)
    line = s.bands[2]
    assert close(line.width, 1536 * PX, 1e-6) and close(line.height, 8 * PX, 1e-6)
    assert close(line.get_center(), p(0, -4 + 96 * PX), 1e-6)
    assert close(s.bands[1].height, 18 * PX, 1e-6) and close(s.bands[0].height, 34 * PX, 1e-6)
    assert close(s.backing.width, 1600 * PX, 1e-6) and close(s.backing.height, 130 * PX, 1e-6)
    assert close(s.backing.get_center(), p(0, -4 + 110 * PX), 1e-6)
    assert s.label_text == "the Square\u2019s view"
    assert close(s.label.get_left()[0], -768 * PX, 1e-6)
    assert s.backing.z_index == st.Z.STRIP_BACK and line.z_index == st.Z.STRIP
    assert s.label.z_index == st.Z.HUD
    with_curve = sight.SightStrip(sq, [], curve=True)
    assert with_curve.curve is not None and with_curve.backing.height > 130 * PX
    assert sight.SightStrip(sight.Eye(p(0, 0), 0), [], label="").label_text == ""


def test_heights_and_rows():
    """Ruling 28's heights as constants; `row=1` raises every part by 144 px and its backing
    reaches down to the first row's."""
    assert sight.BACKING_PX == 130 and sight.CURVE_BACKING_PX == 347
    assert sight.SAFE_PX == 180 and sight.CURVE_SAFE_PX == 392
    assert sight.ROW_PX == 144 and sight.ROW_SAFE_PX == 330
    eye = sight.Eye(p(0, 0), NORTH)
    plain = sight.SightStrip(eye, [], label="your view", cone=False)
    curved = sight.SightStrip(eye, [], label="your view", cone=False, curve=True)
    upper = sight.SightStrip(eye, [], label="your view", cone=False, row=1)
    assert plain.top_px == 175 and curved.top_px == 392 and upper.top_px == 319
    assert upper.top_px < sight.ROW_SAFE_PX and plain.top_px < sight.SAFE_PX

    def px_y(y: float) -> float:
        return (y + 4.0) / PX

    assert close(px_y(curved.backing.get_bottom()[1]), 45, 1e-6)
    assert close(px_y(curved.backing.get_top()[1]), 392, 1e-6)
    assert close(px_y(upper.bands[2].get_center()[1]), 240, 1e-6)
    assert close(px_y(upper.backing.get_bottom()[1]), px_y(plain.backing.get_top()[1]), 1e-6)
    assert close(px_y(upper.backing.get_top()[1]), 319, 1e-6)
    for part in ("center_ticks", "end_ticks", "label"):
        dy = getattr(upper, part).get_center()[1] - getattr(plain, part).get_center()[1]
        assert close(dy / PX, 144, 1e-6), (part, dy / PX)
    try:
        sight.SightStrip(eye, [], row=-1)
    except ValueError:
        pass
    else:
        raise AssertionError("a negative row is refused")


def test_label_rules():
    """`look_from` names a viewer with a title, keeps the label for one without (an `Eye`),
    and puts the previous viewer into what is seen only if it was part of the world."""
    sq = fg.character("square", heading=NORTH).move_to(p(0, -1))
    merchant = fg.character("merchant", heading=SOUTH).move_to(p(-1, 2))
    s = sight.SightStrip(sq, [sq, merchant], cone=False)
    assert s._viewer_in_world and all(o is not sq for o in s._dynamic)
    s.look_from(sight.Eye(p(0, 0), NORTH))
    assert s.label_text == "the Square\u2019s view"  # an Eye has no title: the label stays
    assert any(o is sq for o in s._dynamic) and any(o is merchant for o in s._dynamic)
    s.look_from(merchant)
    assert s.label_text == merchant.title + "\u2019s view"
    assert all(o is not merchant for o in s._dynamic)
    s.look_from(sq, label="")
    assert s.label_text == ""
    s2 = sight.SightStrip(sq, [merchant], cone=False)  # the Square is not part of this world
    s2.look_from(merchant)
    assert not any(o is sq for o in s2._dynamic)


def test_only_what_is_in_the_scene():
    """A figure in the strip's world is seen only while it is in the scene."""
    sc = m.Scene()
    sq = fg.character("square", heading=NORTH).move_to(p(0, -1))
    tri = fg.make("tradesman", heading=SOUTH).move_to(p(0, 2))
    needle = m.Line(p(-1, 1), p(1, 1)).set_stroke(st.EDGE, width=3)
    s = sight.SightStrip(sq, [tri, sight.Thing(needle)], cone=False).attach(sc)
    assert sight.luma(s.compute()).max() < 1e-9
    sc.add(tri)
    assert sight.luma(s.compute()).max() > 0.1
    sc.remove(tri)
    sc.add(needle)
    v = sight.luma(s.compute())
    assert v.max() > 0.1 and len(lit(v)) > 100  # the needle, near and wide
    alone = sight.SightStrip(sq, [tri], cone=False)  # not attached: no scene to ask
    assert sight.luma(alone.compute()).max() > 0.1


def test_fog_blend():
    """While `fog_to` plays, each ray shows (1 − s) · v_old + s · v_new."""
    eye = sight.Eye(p(0, 0), NORTH)
    near = fg.make("tradesman", heading=SOUTH).move_to(p(-0.8, 2.0))
    far = fg.make("tradesman", heading=SOUTH).move_to(p(1.2, 7.5))
    s = sight.SightStrip(eye, [near, far], fog=sight.FOG_DENSE, cone=False)
    s.compute()
    dense = s.values.copy()
    s.set_fog(sight.FOG_CLEAR)
    s.compute()
    clear = s.values.copy()
    far_rows = slice(255, 300)  # the far one stands 9° right of the heading
    assert clear.max() > 0.8 and dense[far_rows].max() < 0.1 < clear[far_rows].max()
    s._fog_mix = (sight.FOG_DENSE, sight.FOG_CLEAR, 0.25)
    s.compute()
    assert close(s.values, 0.75 * dense + 0.25 * clear, 1e-9)
    s._fog_mix = None
    s.set_fog(sight.FOG_DENSE)
    s.compute()
    assert close(s.values, dense, 1e-12)


def test_curves_need_curve():
    s = sight.SightStrip(sight.Eye(p(0, 0), NORTH), [], cone=False)
    for call in (s.freeze_curve, lambda: s.reference([]), s.curve_point):
        try:
            call()
        except ValueError:
            continue
        raise AssertionError("a strip without its curve refuses static curves")


def test_freeze_curve_and_reference():
    """The trace copies the live curve where it is; the reference is the curve of things not
    in the scene; both follow the strip."""
    sc = m.Scene()
    fr = sc.camera.frame
    sc.add(fr)
    fr.scale(1.5).move_to(p(3, 2))
    eye = sight.Eye(p(0, 0), NORTH)
    merchant = fg.character("merchant", heading=SOUTH).move_to(p(0.3, 2.6))
    sc.add(merchant)
    s = sight.SightStrip(eye, [merchant], label="the Square's view", cone=False, curve=True)
    s.attach(sc)
    s._fade = 1.0
    s._tick(s.bands)
    trace = s.freeze_curve(opacity=0.45)
    assert close(trace.points, s.curve.points, 1e-9)
    assert close(trace.stroke_width, s.curve.stroke_width, 1e-9)
    assert abs(trace.opacity_now() - 0.45) < 1e-9 and trace.z_index == st.Z.STRIP_BACK + 0.5
    assert close(np.asarray(trace.stroke_rgbas)[0, :3], st.STONE.to_rgb(), 1e-6)
    k, off = s._placement()
    i = int(np.argmax(s.values))
    peak = s.curve_point()
    assert close(peak, k * s._curve_vertices(s.values)[i] + off, 1e-9)
    assert peak[1] > s.line_point()[1]  # the peak stands above the line
    lo, hi = s.lit_range()
    assert lo < i < hi
    lady = fg.Woman(heading=EAST).move_to(p(0.0, 3.0))  # not in the scene: sideways, a ramp
    expect = sight.luma(sight.cast(eye.eye_point(), NORTH, sight.gather([lady]), fog=s.fog))
    solid = s.reference(lady, dashed=False)
    assert close(solid.points[0::4], k * s._curve_vertices(expect)[:-1] + off, 1e-9)
    ref = s.reference([lady])
    assert len(ref.get_subpaths()) > 20  # dashed, 6 px on and 6 px off
    assert ref.get_left()[0] >= s.bands[2].get_left()[0] - 1e-9
    assert ref.get_right()[0] <= s.bands[2].get_right()[0] + 1e-9
    assert ref.z_index == st.Z.STRIP + 0.5 and abs(ref.opacity_now() - 0.7) < 1e-9
    # the strip moves (as the live layer carries it): the traces follow at their next update
    s.shift(p(0.7, -0.2))
    s.scale(1.1, about_point=p(3, 2), scale_stroke=True)
    for t in (trace, ref, solid):
        for up in t.updaters:
            up(t)
    s._tick(s.bands)
    assert close(trace.points, s.curve.points, 1e-9)
    assert close(trace.stroke_width, s.curve.stroke_width, 1e-9)
    k2, off2 = s._placement()
    assert close(solid.points[0::4], k2 * s._curve_vertices(expect)[:-1] + off2, 1e-9)


class _CurveScene(m.Scene):
    """A curve strip in a plain scene: the trace and the reference faded in and out with
    FadeIn and FadeOut while the strip runs; the strip stays whole."""

    def construct(self):
        fr = self.camera.frame
        self.add(fr)
        merchant = fg.character("merchant", heading=SOUTH).move_to(p(-0.6, 1.4))
        physician = fg.character("physician", heading=SOUTH).move_to(p(0.8, 1.6))
        self.add(merchant, physician)
        eye = sight.Eye(p(-0.6, -0.4), NORTH)
        s = sight.SightStrip(eye, [merchant, physician], fog=sight.FOG_DENSE, curve=True,
                             label="the Square's view", cone=False).attach(self)
        self.strip = s
        self.play(s.show(run_time=0.3))
        trace = s.freeze_curve()
        self.play(m.FadeIn(trace, run_time=0.3),
                  s.switch_to(sight.Eye(p(0.8, -0.4), NORTH), run_time=0.4))
        self.trace_in = trace in self.mobjects
        lady = fg.Woman(heading=EAST).move_to(p(0.8, 1.6))
        ref = s.reference([lady])
        self.play(m.FadeIn(ref, run_time=0.2))
        self.play(m.FadeOut(ref, run_time=0.2))
        self.ref_gone = ref not in self.mobjects
        self.whole = s in fr.submobjects and s.label in s.submobjects and len(s.submobjects) == 6
        self.play(s.hide(run_time=0.3))
        self.trace_gone = trace not in self.mobjects


def test_curves_in_a_scene():
    small_render()
    sc = _CurveScene()
    sc.render()
    assert sc.trace_in and sc.ref_gone and sc.whole and sc.trace_gone
    assert not sc.strip.bands.updaters


class _StripScene(m.Scene):
    def construct(self):
        st.set_shot(st.STREET)
        fr = self.camera.frame
        self.add(fr)
        fr.scale(st.STREET / fr.width).move_to(p(-558, 66))
        town = world.TOWN.build((-576, 56, -540, 76), detail="plan")
        sq = fg.character("square", heading=NORTH).move_to(p(-549, 62))
        lady = fg.Woman(heading=EAST).move_to(p(-549, 66))
        tri = fg.make("tradesman", heading=SOUTH).move_to(p(-546, 68))
        self.add(town, sq, lady, tri)
        strip = sight.SightStrip(sq, [town, lady, tri], fog=sight.FOG_STREET, curve=True)
        strip.attach(self)
        self.strip, self.sq, self.lady = strip, sq, lady
        self.play(strip.show())
        self.rows_before = strip.rows.copy()
        self.casts0 = strip.timing["casts"]
        self.wait(0.4)
        self.casts_still = strip.timing["casts"] - self.casts0
        self.play(lady.turn_to(SOUTH), fr.animate.shift(p(1.0, 0.5)).scale(1.2, scale_stroke=True),
                  run_time=0.6)
        self.rows_after = strip.rows.copy()
        self.cone_pose = sight.SightCone._pose(strip.cone)
        self.play(strip.hide(run_time=0.3))
        self.wait(0.1)


def test_strip_in_a_scene():
    m.config.pixel_width, m.config.pixel_height = 960, 540
    sc = _StripScene()
    film = sc.render()
    secs = film.frame_count / float(film.fps)
    assert 1.9 <= secs <= 2.2, secs
    s = sc.strip
    assert s.timing["frames"] > 30 and s.timing["casts"] >= 2
    assert sc.casts_still == 0  # nothing moved: nothing recomputed
    assert not np.allclose(sc.rows_before, sc.rows_after)  # she turned end-on
    assert not s.bands.updaters and s not in sc.camera.frame.submobjects  # hidden: detached
    eye, heading = sc.cone_pose
    assert close(eye, sc.sq.eye_point(), 1e-6) and abs(heading - sc.sq.heading) < 1e-6
    st.set_shot(st.ROOM)


def test_strip_follows_frame():
    sc = m.Scene()
    fr = sc.camera.frame
    sc.add(fr)
    fr.scale(2.0).move_to(p(10, 5))
    s = sight.SightStrip(sight.Eye(p(10, 0), NORTH), [], cone=False).attach(sc)
    line = s.bands[2]
    assert close(line.width, 2 * 1536 * PX, 1e-6)
    assert close(line.get_center(), p(10, 5 + 2 * (-4 + 96 * PX)), 1e-6)
    s.look_from(sight.Eye(p(10, 0), NORTH), label="a Soldier\u2019s view")
    assert abs(s.label.get_left()[0] - (10 - 2 * 768 * PX)) < 1e-6


class _LiveScene(m.Scene):
    """A stand-in for `flatland.scene`'s live screen layer: a group outside the frame, carried
    by a procedure while the strip's visibility changes play (the probe of December 26: tweened
    parts stayed behind)."""

    def construct(self):
        self.live = m.VGroup()
        self.add(self.live)
        sq = fg.character("square", heading=NORTH).move_to(p(0, -1))
        tri = fg.make("tradesman", heading=SOUTH).move_to(p(0.4, 2))
        self.add(sq, tri)
        s = sight.SightStrip(sq, [tri], label="the Square's view").attach(self)
        self.strip = s

        def rel():  # the label by its left end and baseline (its text changes on the way)
            b = s.bands[2].get_center()
            return np.array([*(s.backing.get_center() - b)[:2], s.label.get_left()[0] - b[0],
                             sight._baseline(s.label) - b[1],
                             *(s.center_ticks.get_center() - b)[:2]])

        self.before = rel()
        self.k0 = s._placement()[0]
        state = {"a": 0.0}

        def carry(_: m.Mobject, a: float) -> None:  # as `_live_follow` carries the live layer
            da = float(a) - state["a"]
            state["a"] = float(a)
            self.live.shift(p(0.6 * da, -0.3 * da))
            self.live.scale(1.0 + 0.2 * da, about_point=self.live.get_center())

        def mover(run_time):
            state["a"] = 0.0
            return m.UpdateFromAlphaFunc(m.VectorizedPoint(), carry, run_time=run_time)

        def label_alpha() -> float:
            return float(np.asarray(s.label.family_members_with_points()[0].fill_rgbas)[0, 3])

        self.play(mover(0.8), s.show(run_time=0.8))
        self.play(mover(0.6), s.switch_to(sight.Eye(p(0.2, -1), NORTH), label="your view",
                                          run_time=0.6))
        self.play(mover(0.5), s.hide_label(run_time=0.5))
        self.label_hidden = label_alpha()
        self.bands_on = float(np.asarray(s.bands[2].fill_rgbas)[:, 3].max())
        self.play(mover(0.5), s.show_label(run_time=0.5))
        self.after = rel()
        self.k1 = s._placement()[0]
        self.label_back = label_alpha()

    def add_to_screen(self, mob, live=None):
        self.live.add(mob)

    def remove_from_screen(self, mob):
        self.live.remove(mob)


def test_visibility_follows_the_live_layer():
    small_render()
    sc = _LiveScene()
    sc.render()
    assert sc.k1 > sc.k0 * 1.5  # the layer was carried and grew
    assert np.allclose(sc.after / sc.k1, sc.before / sc.k0, atol=1e-6), (sc.before, sc.after)
    assert sc.label_hidden < 1e-6 and sc.bands_on > 0.99 and abs(sc.label_back - 1.0) < 1e-6
    assert sc.strip.label_text == "your view"


class _CarriedLayer(m.Scene):
    """A stand-in for `flatland.scene`'s live screen layer (as `_LiveScene`), carried by a
    procedure while the plays given to `carried` run."""

    def setup(self):
        super().setup()
        self.live = m.VGroup()
        self.add(self.live)
        self._carry = {"a": 0.0}

    def mover(self, run_time, dx=0.6, dy=-0.3, grow=0.2):
        state = {"a": 0.0}

        def carry(_: m.Mobject, a: float) -> None:  # as `_live_follow` carries the live layer
            da = float(a) - state["a"]
            state["a"] = float(a)
            self.live.shift(p(dx * da, dy * da))
            self.live.scale(1.0 + grow * da, about_point=self.live.get_center())

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), carry, run_time=run_time)

    def add_to_screen(self, mob, live=None):
        self.live.add(mob)

    def remove_from_screen(self, mob):
        self.live.remove(mob)


def _strip_rel(s: sight.SightStrip) -> np.ndarray:
    """The strip's parts relative to its line, divided by its scale."""
    b = s.bands[2].get_center()
    k = s.bands[2].width / (1536 * PX)
    return np.array([*(s.backing.get_center() - b)[:2], s.label.get_left()[0] - b[0],
                     sight._baseline(s.label) - b[1], *(s.center_ticks.get_center() - b)[:2],
                     *(s.end_ticks.get_center() - b)[:2], s.bands[0].width,
                     s.bands[2].height, s.label.width]) / k


class _IndicateScene(_CarriedLayer):
    """`m.Indicate` on the strip's parts while the layer is carried (s15.042, s16.004 as a scene
    author would first write them): the strip puts them back; `indicate` and `flash` move
    nothing and leave nothing."""

    def construct(self):
        sq = fg.character("square", heading=NORTH).move_to(p(0, -1))
        tri = fg.make("tradesman", heading=SOUTH).move_to(p(0.4, 2))
        self.add(sq, tri)
        s = sight.SightStrip(sq, [tri], label="the Square's view", curve=True).attach(self)
        self.strip = s
        self.play(s.show(run_time=0.2))
        self.before = _strip_rel(s)
        self.rows0 = np.asarray(s.bands[2].fill_rgbas).copy()
        self.after = []
        for part in (s.bands, s.bands[2], s.label, s.curve):
            self.play(self.mover(0.5), m.Indicate(part, color=st.EDGE, run_time=0.5))
            self.wait(1 / 30)  # the strip's next frame puts back what the tween left behind
            self.after.append(_strip_rel(s))
        peaks = []
        self.play(self.mover(0.6), s.indicate(), s.indicate("line"), s.indicate("label"),
                  m.UpdateFromAlphaFunc(m.VectorizedPoint(), lambda _, a: peaks.append(
                      (a, float(np.asarray(s.bands[0].fill_rgbas)[:, 3].max()),
                       float(s.curve.stroke_width))), run_time=0.6))
        self.peaks = peaks
        burst = []

        def probe(_, a):
            extra = [x for x in s.submobjects[6:]]
            if extra and 0.3 < a < 0.7:
                lines = extra[0].submobjects
                k, off = s._placement()
                c = k * s._curve_vertices(s.values)[int(np.argmax(s.values))] + off
                mid = np.mean([ln.points[0] for ln in lines], axis=0)
                burst.append(float(np.linalg.norm((mid - c)[:2])))

        self.play(self.mover(0.8, dx=-0.5, dy=0.4, grow=-0.1), s.flash(color=st.EDGE, flash_radius=0.2),
                  m.UpdateFromAlphaFunc(m.VectorizedPoint(), probe, run_time=0.8))
        self.burst = burst
        self.final = _strip_rel(s)
        self.n_sub = len(s.submobjects)
        self.rows1 = np.asarray(s.bands[2].fill_rgbas).copy()
        self.curve_rgb = np.asarray(s.curve.stroke_rgbas)[0, :3].copy()
        self.label_rgb = np.asarray(s.label.family_members_with_points()[0].fill_rgbas)[0, :3].copy()


def test_strip_parts_put_back_and_indicate():
    small_render()
    sc = _IndicateScene()
    sc.render()
    for i, r in enumerate(sc.after):
        assert np.allclose(r, sc.before, atol=1e-6), (i, (r - sc.before) / PX)
    assert np.allclose(sc.final, sc.before, atol=1e-6)
    glow = max(a for _, a, _ in sc.peaks)
    widths = [w for _, _, w in sc.peaks]
    assert glow > 0.2 and max(widths) > 1.8 * min(widths), (glow, max(widths), min(widths))
    assert sc.burst and max(sc.burst) < 1e-6, sc.burst  # the burst rides on the curve's peak
    assert sc.n_sub == 6  # the burst is gone
    assert np.allclose(sc.rows1, sc.rows0, atol=1e-9)  # the paint as it was
    assert np.allclose(sc.curve_rgb, sight.STONE_RGB, atol=1e-6)
    assert np.allclose(sc.label_rgb, sight.STONE_RGB, atol=1e-6)
    s = sight.SightStrip(sight.Eye(p(0, 0), NORTH), [], cone=False)
    for bad in (lambda: s.indicate("curve"), lambda: s.indicate("backing"),
                lambda: s.flash(), lambda: s.flash("middle", part="line")):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("refused")


class _SwitchScene(m.Scene):
    def construct(self):
        fr = self.camera.frame
        self.add(fr)
        sq = fg.character("square", heading=NORTH).move_to(p(-1.5, -1.6))
        tradesman = fg.make("tradesman", heading=EAST).move_to(p(-3.0, 0.4))
        polygon = fg.make("hexagon", heading=SOUTH).move_to(p(0.6, 2.2))
        far = fg.make("tradesman", heading=SOUTH).move_to(p(-2.6, 7.0))
        self.add(sq, tradesman, polygon, far)
        s = sight.SightStrip(sq, [sq, tradesman, polygon, far], fog=sight.FOG_STREET,
                             label="the Square's view").attach(self)
        self.strip, self.sq, self.tradesman = s, sq, tradesman
        self.play(s.show(run_time=0.3))
        dips = []
        self.add_updater(lambda dt: dips.append(s._dip))
        self.play(s.switch_to(tradesman, label="a Tradesman's view", run_time=0.4))
        self.dips = list(dips)
        self.after_switch = (s.viewer is tradesman, s.label_text, s._dip,
                             any(o is sq for o in s._dynamic))
        self.values_dense0 = s.values.copy()
        self.play(s.fog_to(sight.FOG_CLEAR, run_time=0.5))
        self.after_fog = (s.fog, s._fog_mix, s.values.copy())
        self.play(s.switch_to(sight.Eye(p(0.0, -1.0), NORTH), label="your view",
                              world=[polygon], fog=sight.FOG_DENSE, run_time=0.3))
        self.final = (s.label_text, s.fog, len(s._dynamic))


def test_switch_to_and_fog_to():
    small_render()
    sc = _SwitchScene()
    sc.render()
    is_tr, label, dip, sq_seen = sc.after_switch
    assert is_tr and label == "a Tradesman's view", (is_tr, label)
    assert abs(dip - 1.0) < 1e-9 and sq_seen  # the Square, now seen by the Tradesman
    assert min(sc.dips) < 0.2 and sc.dips[-1] > 0.99, sc.dips
    fog, mix, clear_values = sc.after_fog
    assert fog == sight.FOG_CLEAR and mix is None
    shown = clear_values[clear_values > 0.05]
    assert len(shown) and len(np.unique(np.round(shown, 6))) <= 3  # no fog: equally bright
    label, fog, n_dyn = sc.final
    assert label == "your view" and fog == sight.FOG_DENSE and n_dyn == 1


class _TwoStrips(m.Scene):
    """Two strips at once (script/s08.md LR1) over a milling street crowd."""

    def construct(self):
        st.set_shot(st.STREET)
        fr = self.camera.frame
        self.add(fr)
        fr.scale(st.STREET / fr.width).move_to(p(-558, 70))
        town = world.TOWN.build((-576, 56, -540, 84), detail="plan")
        crowd = fg.Crowd.random(30, area=(-572, 66, -544, 80), seed=7)
        a = fg.character("square", heading=NORTH).move_to(p(-560, 64))
        b = fg.make("soldier", heading=NORTH).move_to(p(-554, 64))
        self.add(town, crowd, a, b)
        lower = sight.SightStrip(b, [town, crowd, a], fog=sight.FOG_STREET,
                                 label="a Soldier's view").attach(self)
        upper = sight.SightStrip(a, [town, crowd, b], fog=sight.FOG_STREET,
                                 label="a Square's view", row=1).attach(self)
        self.strips = (lower, upper)
        self.play(lower.show(run_time=0.3), upper.show(run_time=0.3))
        for s in self.strips:
            s.timing.update(frames=0, casts=0, seconds=0.0)
        self.play(crowd.mill(1.5, seed=3), run_time=1.5)
        self.play(lower.hide(run_time=0.2), upper.hide(run_time=0.2))


def test_two_strips():
    small_render()
    sc = _TwoStrips()
    sc.render()
    lower, upper = sc.strips
    ms = [1000 * s.timing["seconds"] / max(1, s.timing["frames"]) for s in sc.strips]
    print(f"      two strips: {ms[0]:.2f} + {ms[1]:.2f} ms a frame "
          f"({lower.timing['casts']} and {upper.timing['casts']} casts, 30 figures milling)")
    assert lower.timing["casts"] > 10 and upper.timing["casts"] > 10
    # budget 10 ms a frame for both (bible § 4.4); loose, the machine is shared
    assert ms[0] + ms[1] < 30.0, ms
    st.set_shot(st.ROOM)


def test_woman_luster_in_the_strip():
    """A Woman's luster brightens what the strip shows of her (script/s12.md LR13)."""
    lady = fg.Woman(heading=SOUTH).move_to(p(0, 3))
    s = sight.SightStrip(sight.Eye(p(0, 0), NORTH), [lady], cone=False)
    v0 = sight.luma(s.compute()).max()
    lady.set_luster(1.25)
    v1 = sight.luma(s.compute()).max()
    assert v1 > v0 + 0.03, (v0, v1)


class _LusterScene(m.Scene):
    def construct(self):
        fr = self.camera.frame
        self.add(fr)
        circle = fg.make("priest", heading=NORTH).move_to(p(0, -1.4))
        bride = fg.Woman(heading=SOUTH).move_to(p(-0.4, 1.8))
        other = fg.Woman(heading=SOUTH).move_to(p(0.5, 1.8))
        self.add(circle, bride, other)
        s = sight.SightStrip(circle, [bride, other], label="the Circle's view").attach(self)
        self.play(s.show(run_time=0.3))
        self.before = s.values.copy()
        self.play(bride.luster_to(1.25, run_time=0.4))
        self.wait(0.1)
        self.after = s.values.copy()


def test_woman_luster_in_a_scene():
    small_render()
    sc = _LusterScene()
    sc.render()
    left = slice(0, 240)  # the bride stands left of the Circle's heading
    assert sc.after[left].max() > sc.before[left].max() + 0.03
    assert abs(sc.after[240:].max() - sc.before[240:].max()) < 1e-9  # the other unchanged


# ── Lineland's view ─────────────────────────────────────────────────────────────────────


def test_line_sight():
    from flatland import lineland

    king = lineland.Linelander("king", x=0.0)
    man = lineland.Linelander("man", x=-1.4)
    woman = lineland.Linelander("woman", x=0.6)
    lw = lineland.LineWorld([king, man, woman])
    ls = sight.LineSight(king, lw)
    sc = m.Scene()
    sc.add(lw)
    dn, ds = ls.distances()
    (_, n_gap), (_, s_gap) = lw.nearest(king)
    assert abs(dn - n_gap) < 1e-9 and abs(ds - s_gap) < 1e-9
    assert ls.label_text == "the King\u2019s view"
    ls.attach(sc)
    ls._tick()
    assert close(ls.values, lw.view(king), 1e-9)
    square = fg.character("square", heading=SOUTH)  # his corner dips 0.1 into the Line
    square.shift(p(-0.7, lineland.LINE_Y - 0.1) - square.front())
    ls2 = sight.LineSight(king, lw, also=[square])
    assert ls2.distances()[0] < dn  # the Square's corner in the Line is nearer than the Man


def test_line_sight_pips_and_things():
    """`.pips` is (north, south); a corner touching the Line and a thing lying on it are seen;
    a figure out of the scene is not; `set_opacity` keeps each glow at a quarter of its core."""
    from flatland import lineland

    y = lineland.LINE_Y
    king = lineland.Linelander("king", x=0.0)
    n1 = lineland.Linelander("man", x=-1.0)
    lw = lineland.LineWorld([king, n1])
    sc = m.Scene()
    sc.add(lw)
    square = fg.character("square", heading=SOUTH)
    square.shift(p(-0.4, y) - square.front())  # his vertex exactly on the Line
    stick = m.Line(p(0.6, y), p(0.9, y)).set_stroke(st.STONE, width=2)  # a thing on the Line
    ls = sight.LineSight(king, lw, also=[square, sight.Thing(stick)]).attach(sc)
    assert len(ls.pips) == 2 and all(len(pip) == 3 for pip in ls.pips)
    assert ls.pips[0].get_center()[0] < ls.pips[1].get_center()[0]  # North on the left
    (who_n, dn), (who_s, ds) = ls.nearest()
    assert who_n is n1 and who_s is None  # neither is in the scene yet
    sc.add(square, stick)
    (who_n, dn), (who_s, ds) = ls.nearest()
    assert who_n is square and abs(dn - (-king.length / 2 + 0.4)) < 1e-9
    assert isinstance(who_s, sight.Thing) and abs(ds - (0.6 - king.length / 2)) < 1e-9
    square.shift(p(0.0, 2e-3))  # lifted clear of the Line: not seen
    assert ls.nearest()[0][0] is n1
    ls.pips[0].set_opacity(0.2)
    glow, core = ls.pips[0][0], ls.pips[0][1]
    assert abs(np.asarray(glow.fill_rgbas)[0, 3] - 0.05) < 1e-9
    assert abs(np.asarray(core.fill_rgbas)[0, 3] - 0.2) < 1e-9
    ls.pips.set_opacity(1.0)
    assert abs(np.asarray(ls.pips[1][0].fill_rgbas)[0, 3] - 0.25) < 1e-9


def test_line_sight_flashes():
    """A pip's ring flashes for 0.3 s when the nearest thing that way changes and its distance
    with it; things swapped at one place do not flash (s13.026)."""
    from flatland import lineland

    y = lineland.LINE_Y
    viewer = lineland.Linelander("man", x=-0.9)
    demo = lineland.LineWorld([viewer, lineland.Linelander("king", x=-30.0)])
    sc = m.Scene()
    sc.add(demo)
    a = m.Line(p(-0.275, y), p(0.025, y)).set_stroke(st.STONE, width=2)
    b = a.copy()
    near = m.Line(p(-0.55, y), p(-0.5, y)).set_stroke(st.STONE, width=2)
    things = [sight.Thing(a), sight.Thing(b), sight.Thing(near)]
    ls = sight.LineSight(viewer, demo, label="a Man's view", also=things).attach(sc)
    ls.pips.set_opacity(1.0)
    ring = ls.pips[1][2]

    def ring_alpha() -> float:
        return float(np.asarray(ring.stroke_rgbas)[:, 3].max())

    ls._tick(now=0.0)
    assert ls.nearest()[1][0] is None and ring_alpha() == 0.0
    sc.add(a)
    ls._tick(now=1.0)  # nothing, then a thing: a flash
    assert ls._flash_t0[1] == 1.0 and ring_alpha() > 0.5
    ls._tick(now=1.2)
    assert 0.0 < ring_alpha() < 0.5
    ls._tick(now=1.35)
    assert ring_alpha() == 0.0 and ls._flash_t0[1] is None
    sc.remove(a)
    sc.add(b)  # another thing at the same place: no flash
    ls._tick(now=2.0)
    assert ls.nearest()[1][0].vm is b and ls._flash_t0[1] is None and ring_alpha() == 0.0
    sc.add(near)  # a nearer thing: a flash
    ls._tick(now=3.0)
    assert ls._flash_t0[1] == 3.0
    v = float(np.tanh(np.exp((0.5 - (-0.55 - (-0.9 + viewer.length / 2))) / 2)))
    assert abs(ls.values[1] - v) < 1e-9


class _LineScene(m.Scene):
    def construct(self):
        from flatland import lineland

        y = lineland.LINE_Y
        fr = self.camera.frame
        self.add(fr)
        fr.scale(st.LINE / fr.width).move_to(p(0.0, 0.0))
        lw = lineland.LineWorld(None)
        self.add(lw)
        king = lw.king
        square = fg.character("square", heading=SOUTH)
        square.shift(p(king.x - king.length / 2 - 0.12, y + 0.25) - square.front())
        self.add(square)
        # as script/s13.md writes it (s13.011a): the Square is seen because he is in the scene
        ls = sight.LineSight(king, lw, label="the King's view").attach(self)
        self.ls, self.square = ls, square
        self.play(ls.show(run_time=0.3))
        self.north0 = ls.nearest()[0][0]
        self.play(square.animate(run_time=0.4).shift(0.25 * m.DOWN))
        self.north1 = ls.nearest()[0][0]
        self.flash_at = ls._flash_t0[0]
        self.play(m.Indicate(ls.pips[1], color=st.EDGE, scale_factor=1.3, run_time=0.4))
        self.south_after = float(ls.pips[1][1].width)
        self.play(ls.pips[0].animate(run_time=0.3).set_opacity(0.2))
        self.dimmed = (float(np.asarray(ls.pips[0][0].fill_rgbas)[0, 3]),
                       float(np.asarray(ls.pips[0][1].fill_rgbas)[0, 3]))
        self.play(ls.pips.animate(run_time=0.3).set_opacity(1.0))
        self.restored = (float(np.asarray(ls.pips[0][0].fill_rgbas)[0, 3]),
                         float(np.asarray(ls.pips[0][1].fill_rgbas)[0, 3]))
        self.play(ls.hide(run_time=0.3))


def test_line_sight_in_a_scene():
    small_render()
    sc = _LineScene()
    sc.render()
    assert sc.north0 is not sc.square and sc.north1 is sc.square
    assert sc.flash_at is not None  # the corner arrived: the North pip flashed
    assert abs(sc.dimmed[0] - 0.05) < 1e-6 and abs(sc.dimmed[1] - 0.2) < 1e-6
    assert abs(sc.restored[0] - 0.25) < 1e-6 and abs(sc.restored[1] - 1.0) < 1e-6
    assert abs(sc.south_after - sc.ls.pips[0][1].width) < 1e-9  # Indicate returned it
    assert not any(pip.updaters for pip in sc.ls.pips)  # hidden: detached


def test_line_sight_sees_the_scene():
    """Once attached, `LineSight` sees every plane figure in the scene where it touches or cuts
    the Line, and every real Linelander in the scene on the world's Line (s13.011a, s13.022,
    s14.005, s13.027 write no `also=`); not an imagined one, nor one on another Line; a plain
    path in `also` is taken as a `Thing`."""
    from flatland import lineland

    y = lineland.LINE_Y
    king = lineland.Linelander("king", x=0.0)
    n1 = lineland.Linelander("man", x=-1.5)
    lw = lineland.LineWorld([king, n1])
    sc = m.Scene()
    sc.add(lw)
    stick = m.Line(p(0.7, y), p(0.9, y)).set_stroke(st.STONE, width=2)
    ls = sight.LineSight(king, lw, also=[stick]).attach(sc)
    assert isinstance(ls.also[0], sight.Thing) and ls.also[0].vm is stick
    square = fg.character("square", heading=SOUTH)
    square.shift(p(-0.6, y) - square.front())  # his vertex on the Line, nearer than n1
    assert ls.nearest()[0][0] is n1  # not in the scene yet
    sc.add(square)
    assert ls.nearest()[0][0] is square
    ghost = square.hypothetical()
    sc.remove(square)
    sc.add(ghost)
    assert ls.nearest()[0][0] is n1  # an imagined figure shows nothing
    sc.remove(ghost)
    assert ls.nearest()[1][0] is None
    sc.add(stick)
    assert isinstance(ls.nearest()[1][0], sight.Thing)
    visitor = lineland.Linelander("woman", x=0.5)  # nearer than the stick, not a member
    imagined = lineland.Linelander("man", x=0.6, hypothetical=True)  # nearer still, if seen
    elsewhere = lineland.Linelander("man", x=0.6, y=y + 2.0)
    sc.add(m.VGroup(imagined, elsewhere))
    assert isinstance(ls.nearest()[1][0], sight.Thing)  # neither of these is seen
    sc.add(m.VGroup(visitor))
    assert ls.nearest()[1][0] is visitor


class _LinePlaces(_CarriedLayer):
    """The pips scripted (Indicate, `pips.animate.set_opacity`) while the layer is carried:
    they keep their places over their names; the view hidden and attached again after the
    frame moved sits where it did."""

    def construct(self):
        from flatland import lineland

        fr = self.camera.frame
        self.add(fr)
        lw = lineland.LineWorld(None)
        self.add(lw)
        ls = sight.LineSight(lw.king, lw, label="the King's view").attach(self)
        self.ls = ls

        def rel():
            out = []
            h = ls.names[0].height
            for pip, name in zip(ls.pips, ls.names):
                out += list((pip[1].get_center() - name.get_center())[:2] / h)
                out += [pip[1].width / h, pip[0].width / h]
            return np.array(out)

        self.play(ls.show(run_time=0.2))
        self.r0 = rel()
        self.after = []
        for anim in (m.Indicate(ls.pips[1], color=st.EDGE, scale_factor=1.3, run_time=0.5),
                     ls.pips.animate(run_time=0.5).set_opacity(0.0),
                     ls.pips.animate(run_time=0.5).set_opacity(1.0),
                     ls.pips[0].animate(run_time=0.5).set_opacity(0.2)):
            self.play(self.mover(0.5), anim)
            self.after.append(rel())
        self.play(ls.hide(run_time=0.2))
        self.live.shift(p(1.0, 0.5))  # the frame moved while it was hidden
        self.live.scale(0.7, about_point=self.live.get_center())
        fr.shift(p(1.0, 0.5))
        fr.scale(0.7)
        ls.attach(self)
        k = fr.height / 8
        self.place = [(pip[1].get_center() - fr.get_center()) / k / PX for pip in ls.pips]
        self.size = [pip[1].width / k / PX for pip in ls.pips]

    def add_to_screen(self, mob, live=None):  # as flatland.scene does: placed for the frame
        fr = self.camera.frame
        k = fr.height / 8
        mob.scale(k, about_point=m.ORIGIN, scale_stroke=True).shift(fr.get_center())
        self.live.add(mob)


def test_line_sight_keeps_its_place():
    small_render()
    sc = _LinePlaces()
    sc.render()
    for i, r in enumerate(sc.after):
        assert np.allclose(r, sc.r0, atol=1e-6), (i, r - sc.r0)
    for c, w, x in zip(sc.place, sc.size, (-110, 110)):
        assert close(c[:2], [x, -444], 1e-6) and abs(w - 24) < 1e-6, (c, w)


# ── the still strip ─────────────────────────────────────────────────────────────────────


def test_still_strip():
    still = sight.still_strip(label="the Square's view")
    assert isinstance(still, sight.StillStrip) and still.label_text == "the Square's view"
    assert len(still.line) == 3 and len(still.ticks) == 2 and still.screen_live
    rows = np.asarray(still.line[2].fill_rgbas)
    assert rows.shape == (480, 4) and np.allclose(rows[:, 3], 0.0)  # built hidden
    v = sight.luma(rows)
    edges = np.count_nonzero(np.abs(np.diff(v)) > 0.08)  # where one figure gives way to another
    assert v.max() > 0.5 and edges >= 8 and (v < 0.05).sum() > 20, (v.max(), edges)
    still._fade = 1.0
    still._apply()
    assert np.allclose(np.asarray(still.line[0].fill_rgbas)[:, 3], 0.10)
    assert np.allclose(np.asarray(still.line[2].fill_rgbas)[:, 3], 1.0)
    assert abs(float(np.asarray(still.backing.fill_rgbas)[0, 3])) < 1e-9  # no box by default
    boxed = sight.still_strip(backing=True)
    boxed._fade = 1.0
    boxed._apply()
    assert abs(float(np.asarray(boxed.backing.fill_rgbas)[0, 3]) - 0.9) < 1e-9
    given = sight.still_strip(np.linspace(0.0, 1.0, 64))
    assert np.asarray(given.line[2].fill_rgbas).shape == (64, 4)
    step = 1536.0 / 479  # px between rays: a shift of whole rays moves the view exactly
    assert close(still._shifted(12 * step)[100:200], still._shifted(0.0)[88:188], 1e-9)
    still._paint(20.0)
    assert not np.allclose(np.asarray(still.line[2].fill_rgbas)[:, :3], rows[:, :3])
    assert np.allclose(np.asarray(still.line[0].fill_rgbas)[:, 3], 0.10)  # the alphas are kept
    try:
        still.swim(80)
    except ValueError:
        pass
    else:
        raise AssertionError("a swim past the kept view is refused")


class _StillScene(m.Scene):
    """The still strip in a stand-in live layer carried while it shows, swims, and hides."""

    def construct(self):
        self.live = m.VGroup()
        self.add(self.live)
        still = sight.still_strip(label="the Square's view").attach(self)
        self.still = still
        start = np.asarray(still.line[2].fill_rgbas)[:, :3].copy()
        state = {"a": 0.0}

        def carry(_: m.Mobject, a: float) -> None:
            da = float(a) - state["a"]
            state["a"] = float(a)
            self.live.shift(p(0.5 * da, 0.2 * da))

        def mover(run_time):
            state["a"] = 0.0
            return m.UpdateFromAlphaFunc(m.VectorizedPoint(), carry, run_time=run_time)

        def rel():
            b = still.line[2].get_center()
            return np.array([*(still.label.get_left() - b)[:2], *(still.ticks[0].get_center() - b)[:2]])

        before = rel()
        self.play(still.show(run_time=0.3))
        self.shown = float(np.asarray(still.line[2].fill_rgbas)[:, 3].max())
        mid = {}
        self.play(mover(1.0), still.swim(40, period=0.5, run_time=1.0),
                  m.UpdateFromAlphaFunc(m.VectorizedPoint(), lambda _, a: mid.setdefault(
                      "rows", np.asarray(still.line[2].fill_rgbas)[:, :3].copy()) if a > 0.2 else None,
                      run_time=1.0))
        self.moved = not np.allclose(mid["rows"], start)
        self.back = np.allclose(np.asarray(still.line[2].fill_rgbas)[:, :3], start, atol=1e-9)
        self.aligned = np.allclose(rel(), before, atol=1e-9)
        self.play(still.hide(run_time=0.2))
        self.gone = still not in self.live.submobjects

    def add_to_screen(self, mob, live=None):
        self.live.add(mob)

    def remove_from_screen(self, mob):
        self.live.remove(mob)


def test_still_strip_swims():
    small_render()
    sc = _StillScene()
    sc.render()
    assert abs(sc.shown - 1.0) < 1e-9
    assert sc.moved and sc.back, "it swims and ends where it began"
    assert sc.aligned, "carried with the layer, its line keeps its place under the label"
    assert sc.gone


def test_attached_again_in_place():
    """A strip, a still strip, and a `LineSight` hidden (detached) and attached again after the
    frame moved are laid out for the frame as it is then (s14 shows one `LineSight` in many
    blocks; pass 2's still strip and Lineland view were placed twice: 247 px off, measured)."""
    from flatland import lineland

    class Placing(m.Scene):
        def add_to_screen(self, mob, live=None):  # as flatland.scene: placed for the frame
            fr = self.camera.frame
            k = fr.height / 8
            mob.scale(k, about_point=m.ORIGIN, scale_stroke=True).shift(fr.get_center())
            self.add(mob)

        def remove_from_screen(self, mob):
            self.remove(mob)

    sc = Placing()
    fr = sc.camera.frame
    lw = lineland.LineWorld(None)
    things = [sight.SightStrip(sight.Eye(p(0, 0), NORTH), [], label="your view", cone=False),
              sight.still_strip(label="the Square's view"),
              sight.LineSight(lw.king, lw)]
    for frame_move in ((p(0, 0), 1.0), (p(3.0, -1.0), 1.7), (p(-2.0, 4.0), 0.6)):
        fr.move_to(frame_move[0])
        fr.scale(frame_move[1])
        k, c = fr.height / 8, fr.get_center()
        for t in things:
            t.attach(sc)
            line = t.pips if isinstance(t, sight.LineSight) else (
                t.bands[2] if isinstance(t, sight.SightStrip) else t.line[2])
            center = (line.get_center() - c) / k / PX
            width = line.width / k / PX
            want = 220 + 40 if isinstance(t, sight.LineSight) else 1536  # the pips: glow to glow
            assert close(center[:2], [0, -444], 1e-6) and abs(width - want) < 1e-6, (
                type(t).__name__, center, width)
            t.detach()



def test_line_sight_ignores_a_vanished_member():
    """Integration of pass 2 (lineland's request, s13.031): a Linelander who vanished in place
    (`vanish`: still in his world and the scene, `visible` 0) is not seen by the King's view."""
    from flatland import lineland

    king = lineland.Linelander("king", x=0.0)
    s3 = lineland.Linelander("man", x=-0.8)
    far = lineland.Linelander("man", x=-1.6)
    lw = lineland.LineWorld([king, s3, far])
    sc = m.Scene()
    sc.add(lw)
    ls = sight.LineSight(king, lw).attach(sc)
    assert ls.nearest()[0][0] is s3
    s3.set_visible(0.0)  # where `vanish` leaves him
    assert s3 in lw.members and ls.nearest()[0][0] is far
    s3.set_visible(1.0)
    assert ls.nearest()[0][0] is s3


def test_strip_asks_a_painted_figure_again_for_each_side():
    """Integration of pass 2: the strip's fingerprint of a painted figure holds every side's
    paint, so a paint, a Bill, or a drain that recolors the sides in turn is seen side by side
    (`Figure._piece_rgb` reads the colors the sides show)."""
    from flatland import chroma

    sq = chroma.painted(fg.make("square"))
    key = sight._pose_key(sq)
    assert sight._same_key(key, sight._pose_key(sq))
    leaves = sq._piece_leaves()
    leaves[2].set_stroke(st.EDGE)  # one side recolored, as a paint's tween does
    assert not sight._same_key(key, sight._pose_key(sq))
    rows = sq.seen().rgb
    assert close(rows[2], m.ManimColor(st.EDGE).to_rgb())


def test_translucent_figures_in_the_cast():
    """A segment less than opaque (`Sightable.alpha`, a figure fading in or out) shows over
    what lies behind it as the plan composes it, a figure hiding its own farther sides
    (`group`); wholly transparent it hides nothing, and all opaque the rows are unchanged."""
    eye = np.zeros(3)
    wall = sight.Sightable.of_lines(np.array([[[-3.0, 4.0], [3.0, 4.0]]]), sight.INANIMATE)
    square = fg.make("square", heading=SOUTH).move_to(p(0, 2.0)).seen()
    k = len(square.segments)

    def faded(a: float, group: bool = True) -> sight.Sightable:
        return sight.Sightable(square.segments, square.luminance, square.rgb,
                               alpha=np.full(k, a), group=np.zeros(k, int) if group else None)

    def trace(world: sight.Sightable) -> tuple[np.ndarray, np.ndarray]:
        v, color, _ = sight._trace(eye, NORTH, world, sight.FOV, sight.RAYS, sight.FOG_STREET)
        return v, color

    v_fig, c_fig = trace(sight.Sightable.concat([wall, square]))
    v_wall, c_wall = trace(wall)
    v_near, _ = trace(square)  # the square alone: its near sides
    for a in (0.0, 0.3, 0.7):
        v, c = trace(sight.Sightable.concat([wall, faded(a)]))
        assert close(v, a * v_fig + (1 - a) * v_wall, 1e-12)
        assert close(sight._rows(v, c),
                     a * sight._rows(v_fig, c_fig) + (1 - a) * sight._rows(v_wall, c_wall), 1e-12)
        v_alone, _ = trace(faded(a))
        assert close(v_alone, a * v_near, 1e-12)  # its own far sides stay hidden
    v_ghost, _ = trace(faded(0.3, group=False))  # without a group each side shows through
    assert v_ghost.max() > 0.3 * v_near.max() + 0.05
    rows = sight.cast(eye, NORTH, sight.Sightable.concat([wall, square]))
    same = sight.cast(eye, NORTH, sight.Sightable.concat([wall, faded(1.0)]))
    assert np.array_equal(rows, same)
    # concat keeps two figures' groups apart and the opaque ones out of them
    both = sight.Sightable.concat([wall, faded(0.5), faded(0.5)])
    assert list(np.unique(both.group)) == [-1, 0, 1] and both.alpha[0] == 1.0
    assert not both.same_as(sight.Sightable.concat([wall, faded(0.5), faded(0.6)]))
    assert both.same_as(sight.Sightable.concat([wall, faded(0.5), faded(0.5)]))


class _FadeScene(m.Scene):
    """A visitor fades in before the Square and out again (s01.028); a Woman in front of a
    Priest fades out as he fades in (s09.022). The strip's values are kept frame by frame."""

    def construct(self):
        fr = self.camera.frame
        self.add(fr)
        sq = fg.character("square", heading=NORTH).move_to(p(0, -1.4))
        tri = fg.make("tradesman", heading=SOUTH).move_to(p(0, 1.6))
        self.add(sq)
        s = sight.SightStrip(sq, [tri], label="the Square's view").attach(self)
        self.play(s.show(run_time=0.2))
        self.visitor = []
        self.add_updater(lambda dt: self.visitor.append((tri._shown_opacity(),
                                                          float(np.max(s.values)),
                                                          tri in self.mobjects)))
        self.play(tri.appear(run_time=0.6))
        self.wait(0.2)
        self.play(tri.vanish(run_time=0.6))
        self.updaters.clear()
        self.play(s.hide(run_time=0.2))
        # the Woman (in front, wider) vanishes as the Priest behind her appears
        eye = sight.Eye(p(3.0, 0.0), WEST)
        woman = fg.Woman(length=1.6, heading=NORTH).move_to(p(1.0, 0.0))
        priest = fg.make("priest", R=0.5, heading=NORTH).move_to(p(0.0, 0.0))
        self.add(woman)
        s2 = sight.SightStrip(eye, [woman, priest], fog=sight.FOG_DENSE, label="your view",
                              cone=False).attach(self)
        self.play(s2.show(run_time=0.2))
        self.swap = []
        self.add_updater(lambda dt: self.swap.append(s2.values.copy()))
        self.play(woman.vanish(), priest.appear())
        self.wait(0.1)


def test_strip_fades_with_the_plan():
    """The final review (s01.028, s09.022). The strip sees a figure fading in or out at the
    opacity the plan shows it at, frame by frame, not at full strength from the fade's first
    frame; a figure fading out in front of one fading in cross-fades into it, with no empty
    frame and no jump."""
    small_render()
    sc = _FadeScene()
    sc.render()
    full = max(v for _, v, _ in sc.visitor)
    assert full > 0.5
    assert all(abs(v - a * full) < 1e-6 for a, v, here in sc.visitor if here), sc.visitor
    assert all(v == 0.0 for _, v, here in sc.visitor if not here)
    shown = [v for a, v, here in sc.visitor if here and 0.0 < a < 1.0]
    assert len(shown) >= 15 and min(shown) < 0.05 * full  # it fades in and out, not pops
    peaks = [float(np.max(v)) for v in sc.swap]
    assert min(peaks) > 0.25, peaks  # never empty while one fades into the other
    steps = [float(np.abs(b - a).max()) for a, b in zip(sc.swap, sc.swap[1:])]
    assert max(steps) < 0.12, max(steps)  # no jump: the most a ray changes in a frame
    wide, narrow = len(lit(sc.swap[0], 0.05)), len(lit(sc.swap[-1], 0.05))
    assert wide > narrow > 20, (wide, narrow)  # her line at first, his narrower one at the end


# ── run ─────────────────────────────────────────────────────────────────────────────────


def main() -> int:
    tests = [(k, v) for k, v in globals().items() if k.startswith("test_") and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"ok    {name}")
        except Exception:  # noqa: BLE001
            failed += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(tests) - failed} passed, {failed} failed ({len(tests)} tests, test_sight)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
