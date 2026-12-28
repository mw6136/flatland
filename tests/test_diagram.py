"""Tests of flatland/diagram.py (bible § 7.7, § 11.7): run `python tests/test_diagram.py`.

Each diagram is built and checked numerically (letters along bisectors, the bar's ends, arc
radii, the tesseract's edges ...); scenes render with `Scene().render()` and no output path.
Library pass 2 adds checks of every new helper (rings, arrows, plots and bars, counters and
the angle counter, courtesy, tallies, `equal_marks(closed=)`, the Constitution, sweeps, the
Sphere's side view, world thumbnails, arc labels, cubes, magnifier vertices and veil, dashed
copies, dissolves, clouds, the Bill's diagrams, waveforms and the chord chart, sight lines'
arrowheads, the fluid side view, `shot=`), short renders of each animation, and which plays
ManimGX computes in one batch (the pure tweens the contract promises).
"""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

import manimgx as m
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flatland import diagram as dg  # noqa: E402
from flatland import figures as fg  # noqa: E402
from flatland import sight  # noqa: E402
from flatland import style as st  # noqa: E402
from flatland import world  # noqa: E402
from flatland.style import p  # noqa: E402

m.config.frame_rate = 30
m.config.simulation_rate = 30


def close(a, b, tol=1e-6) -> bool:
    return bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=tol))


def small() -> None:
    m.config.pixel_width, m.config.pixel_height = 320, 180


class Probe(m.Scene):
    """A scene that records, play by play, whether ManimGX computed it in one batch."""

    def __init__(self, build) -> None:
        super().__init__()
        self.build = build
        self.batched: list[bool] = []

    def _advance_tweens(self, *args, **kwargs):  # noqa: ANN002, ANN003
        self.batched[-1] = True
        return super()._advance_tweens(*args, **kwargs)

    def play(self, *animations, **options):  # noqa: ANN002, ANN003
        self.batched.append(False)
        return super().play(*animations, **options)

    def construct(self):
        self.build(self)


def probe(build) -> list[bool]:
    small()
    sc = Probe(build)
    sc.render()
    return sc.batched


# ── pass 1 (kept) ───────────────────────────────────────────────────────────────────────


def test_degrees():
    assert dg.degrees(59.5) == "59\u00b0 30\u2032"
    assert dg.degrees(60) == "60\u00b0"
    assert dg.degrees(2.6) == "2\u00b0 36\u2032"
    assert dg.degrees(0.65) == "0\u00b0 39\u2032"
    assert dg.degrees(2.6, minutes=False) == "2.6\u00b0"
    assert dg.degrees(108, minutes=False) == "108\u00b0"
    assert dg.degrees(59.999) == "60\u00b0"


def test_letters_on_bisectors():
    st.set_shot(st.ROOM)
    tri = [p(0, 1), p(-0.866, -0.5), p(0.866, -0.5)]
    group = dg.letters(tri, ["A", "B", "C"])
    assert len(group) == 3
    for v, t in zip(tri, group):
        c = t.get_center()
        assert abs(np.linalg.norm(c - v) - 0.28) < 1e-4  # ROOM is 14.222 u, rounded
        assert np.dot(c - v, v) > 0  # outside, along the bisector (here radial)
    st.set_shot(st.CLOSE)
    near = dg.letters(tri, ["A", "", ""])
    assert len(near) == 1
    assert abs(np.linalg.norm(near[0].get_center() - tri[0]) - 0.28 * st.CLOSE / st.ROOM) < 1e-3
    st.set_shot(st.ROOM)
    seg = dg.letters([p(0, 0), p(1, 0)], ["D", "E"])
    assert seg[0].get_center()[0] < 0 < 1 < seg[1].get_center()[0]
    radial = dg.letters([p(0, 1), p(0, -1)], ["D", "E"], center=p(0, 0))
    assert radial[0].get_center()[1] > 1 and radial[1].get_center()[1] < -1


def test_lines():
    st.set_shot(st.ROOM)
    a, b = p(-1, 0), p(1, 0)
    s = dg.segment(a, b)
    assert close(s.points[0], a) and close(s.points[-1], b)
    assert close(s.stroke_width, st.Shot(st.ROOM).sw(1.5))
    s.restroke(st.Shot(st.STREET))
    assert close(s.stroke_width, st.Shot(st.STREET).sw(1.5))
    d = dg.sight_line(a, b)
    assert isinstance(d, m.DashedLine) and d.z_index == st.Z.OVER
    assert close(d.dash_length, st.Shot(st.ROOM).u(6))


def test_eye_glyph():
    left = dg.eye_glyph(p(0, 0), facing=np.pi, size=0.4)
    right = dg.eye_glyph(p(0, 0), facing=0.0, size=0.4)
    for eye in (left, right):
        lash = eye[1].points
        assert lash[:, 1].mean() > 0  # lashes on top whichever way it looks
    pupil_l, pupil_r = left[2].get_center(), right[2].get_center()
    assert pupil_l[0] < 0 < pupil_r[0]  # the pupil sits toward where it looks
    assert abs(left.width - right.width) < 1e-9


def test_glance_and_bar():
    g = dg.glance(p(0, 0), np.pi, 2.0)
    line = g[0]
    assert close(line.points[0], p(0, 0)) and close(line.points[-1], p(-2, 0))
    assert g[2].get_center()[1] > 0  # the label above the arrow
    rows = sight.cast(np.zeros(3), np.pi / 2,
                      sight.Sightable.of_lines(np.array([[[-0.5, 2], [0.5, 2]]]), 1.0), n=64,
                      fov=np.deg2rad(40))
    bar = dg.seen_bar(p(0, -1), p(0, 1), rows, thickness=0.1)
    fill = bar[0]
    assert close(fill.get_center(), p(0, 0), 1e-9)
    assert abs(fill.width - 0.1) < 1e-6 and abs(fill.height - 2.0) < 1e-6
    assert len(fill.fill_rgbas) == 64 and np.all(fill.fill_rgbas[:, 3] == 1)


def test_angle_mark():
    st.set_shot(st.ROOM)
    mark = dg.angle_mark(p(0, 0), p(1, 0), p(0, 1), radius=0.4, label="90\u00b0")
    pts = mark[0].points
    anchors = np.vstack([pts[0::4], pts[-1:]])  # chords of the arc: their ends lie on it
    assert np.allclose(np.linalg.norm(anchors[:, :2], axis=1), 0.4, atol=1e-6)
    assert close(pts[0], p(0.4, 0)) and close(pts[-1], p(0, 0.4))
    lab = mark[1].get_center()
    assert abs(lab[0] - lab[1]) < 1e-6 and lab[0] > 0.4 / np.sqrt(2)
    reflex = dg.angle_mark(p(0, 0), p(1, 0), p(0, -1))
    assert reflex[0].points[:, 1].min() < -0.29 and reflex[0].points[:, 1].max() < 1e-9


def test_ruler_and_marks():
    st.set_shot(st.CLOSE)
    r = dg.ruler(p(0, 0), p(1, 0))  # one unit: eleven inches
    ticks = r[0].points.reshape(-1, 4, 3)[1:]
    xs = sorted(set(np.round(ticks[:, 0, 0], 6)))
    assert len(xs) == 12 and abs(xs[1] - 1 / 11) < 1e-6
    assert len(r[1]) >= 2
    st.set_shot(st.ROOM)
    em = dg.equal_marks([p(0, 0), p(1, 0), p(1, 1), p(0, 1)], count=2)
    assert len(em[0].points.reshape(-1, 4, 3)) == 8
    mids = em[0].points.reshape(-1, 4, 3)[:2]
    assert np.all(np.abs(mids[:, :, 0] - 0.5) < 0.06)


def test_brightness_curve():
    v = np.zeros(480)
    v[200:280] = 1.0
    c = dg.brightness_curve(v, 10.0, 2.0)
    pts = c.points
    assert abs(pts[:, 0].min() + 5) < 1e-9 and abs(pts[:, 0].max() - 5) < 1e-9
    assert abs(pts[:, 1].max() - 2.0) < 1e-9 and abs(pts[:, 1].min()) < 1e-9
    rows = sight._rows(v, np.tile(np.array(st.EDGE.to_rgb()), (480, 1)))
    c2 = dg.brightness_curve(rows, 10.0, 2.0)
    assert np.allclose(c2.points, pts, atol=1e-6)


def test_side_view_and_magnifier():
    st.set_shot(st.ROOM)
    sv = dg.side_view(12.0, label="Flatland")
    assert abs(sv[0].width - 12.0) < 1e-9 and len(sv) == 3
    priest = fg.Priest(sides=24).move_to(p(0, 0))
    mag = dg.magnifier(priest, priest.front(), zoom=6.0, radius=1.0, at=p(3, 2))
    lens, content = mag[2], mag[1]
    ends = lens.points[0::4]
    assert np.allclose(np.linalg.norm(ends[:, :2] - [3, 2], axis=1), 1.0, atol=1e-6)
    for leaf in content.family_members_with_points():  # clipped to the lens (curve ends)
        d = np.linalg.norm(leaf.points[0::4, :2] - [3, 2], axis=1)
        assert d.max() <= 1.0 + 1e-6
    # the 24-gon's facets resolve inside: the magnified edge has corners, not a smooth arc
    body = [leaf for leaf in content if float(leaf.stroke_width) > 0][-1]
    q = body.points[0::4]
    turns = np.diff(np.unwrap(np.arctan2(np.diff(q[:, 1]), np.diff(q[:, 0]))))
    assert np.count_nonzero(np.abs(turns) > np.deg2rad(5)) >= 1
    tl = mag[4].points.reshape(-1, 4, 3)
    assert len(tl) == 2
    for seg in tl:  # tangent to the lens: the touch point is 1.0 from its center
        assert abs(np.linalg.norm(seg[3][:2] - [3, 2]) - 1.0) < 1e-6


def test_solids():
    cube = dg.oblique_cube(2.0, cards=14)
    assert len(cube[1]) == 3  # three hidden edges, dashed
    card_lines = cube[2].points.reshape(-1, 4, 3)
    assert len(card_lines) == 13 * 2 + 5
    assert len(cube[0].points.reshape(-1, 4, 3)) == 9  # nine visible edges, each its own
    flat = dg.flat_cube(2.0, seed=1)
    outline = flat[0].points.reshape(-1, 4, 3)
    assert len(outline) == 6  # a six-sided outline, no inner edges
    t = dg.projected_tesseract(1.5, angle=0.3)
    edges = t[0].points.reshape(-1, 4, 3)
    assert len(edges) == 32
    before = t[0].points.copy()
    t.set_angle(1.0)
    assert not np.allclose(before, t[0].points)
    t.shift(p(2, 0))
    t.set_angle(0.3)
    assert np.allclose(t[0].points, before + p(2, 0), atol=1e-9)
    pr = dg.protractor(p(0, 0), radius=1.0)
    assert len(pr[1]) == 7  # 0, 30, ..., 180


def test_book_figures():
    st.set_shot(st.ROOM)
    house = dg.figure_p15(R=2.6)
    assert len(house.letters) == 5
    names = [t for t in house.letters]
    assert len(names) == 5 and len(house.labels) == 3
    roof = house.roof.points
    assert close(roof[3], p(0, 2.6))  # O, due North
    assert house.roof.stroke_width > house.walls.stroke_width
    for case in (1, 2):
        fig = dg.figure_p31(case, scale=1.5)
        v = sight.luma(fig.rows)
        assert abs(int(np.argmax(v)) - len(v) / 2) <= 3  # brightest where the vertex touches
        assert v[2] < v.max() and v[-3] < v.max()
    tri = sight.luma(dg.figure_p31(1).rows)
    pent = sight.luma(dg.figure_p31(2).rows)
    q_tri = (tri[2] + tri[-3]) / 2 / tri.max()
    q_pent = (pent[2] + pent[-3]) / 2 / pent.max()
    assert q_tri < q_pent  # the Triangle shades away fast, the Pentagon slowly
    one = dg.figure_p31(1, scale=1.5)
    bar = one.bar[0]
    assert abs(bar.get_center()[1] - one.figure.points[0][1]) < 1e-6  # centered on A


# ── dashes ──────────────────────────────────────────────────────────────────────────────


def _dash_runs(path: dg.DashedPath) -> np.ndarray:
    """Lengths of each dash window's drawn pieces: (curves, length per curve)."""
    cub = path.points.reshape(-1, 4, 3)
    return np.linalg.norm(cub[:, 3] - cub[:, 0], axis=1)


def test_dashed_path_even_dashes():
    st.set_shot(st.ROOM)
    shot = st.Shot(st.ROOM)
    sq = fg.make("square").move_to(p(1, 1))
    d = dg.dashed_copy(sq)
    period, duty, phase = d.paint.dash
    n = len(d.points) // 4
    assert abs(period * n - 4) < 1e-9 and duty == 0.5 and phase == 0.0  # four pieces a period
    lens = _dash_runs(d)
    assert abs(lens.mean() - shot.u(3.0)) / shot.u(3.0) < 0.05  # 3 px pieces: 6 on, 6 off
    assert lens.max() / lens.min() < 1.1  # even, across unequal sides
    assert n % 4 == 0  # a closed outline holds whole periods
    assert d.stroke_width == shot.sw(1.5) and d.get_stroke_color() == st.STONE
    assert close(d.get_center(), sq.centroid(), 1e-3)
    # an open subpath ends with a dash: whole periods and two pieces, then two empty curves
    line = dg.DashedPath([(np.array([p(0, 0), p(1, 0)]), False)])
    cub = line.points.reshape(-1, 4, 3)
    empty = np.all(np.abs(cub - cub[:, :1]) < 1e-12, axis=(1, 2))
    assert empty[-2:].all() and not empty[:-2].any() and len(cub) % 4 == 0
    assert close(cub[-3][3], p(1, 0))
    # restroke cuts again for a new shot: the dashes stay 6 px
    wide = st.Shot(st.HOUSE)
    line.restroke(wide)
    lens = _dash_runs(line)
    assert abs(lens[lens > 0].mean() - wide.u(3.0)) / wide.u(3.0) < 0.1
    c = dg.dashed_circle(p(0, 0), 1.0)
    r = np.linalg.norm(c.points[0::4, :2], axis=1)
    assert np.allclose(r, 1.0, atol=1e-3)


# ── letters, arrows, readouts, counters ─────────────────────────────────────────────────


def test_sight_line_arrows():
    st.set_shot(st.ROOM)
    for kind in ("barbed", "open", "filled"):
        g = dg.sight_line(p(0, 0), p(2, 0), arrow=kind)
        assert isinstance(g.line, m.DashedLine)
        head = g.head
        assert abs(head.get_right()[0] - 2.0) < 0.01  # the tip at b
        assert abs(head.width - 0.14 * st.ROOM / st.ROOM * (8 / 8)) < 0.08
    filled = dg.sight_line(p(0, 0), p(2, 0), arrow="filled").head
    assert filled.get_fill_opacity() == 1.0
    try:
        dg.sight_line(p(0, 0), p(1, 0), arrow="hooked")
        raise AssertionError("an unknown arrowhead must raise")
    except ValueError:
        pass


def test_arrow():
    st.set_shot(st.ROOM)
    a = dg.arrow(p(0, 0), p(2, 1))
    assert close(a.get_start(), p(0, 0)) and close(a.get_end(), p(2, 1))
    assert a.tip.get_fill_opacity() == 1.0 and a.shaft.stroke_width == st.shot().sw(1.5)
    tip_len = np.linalg.norm(a.get_end() - a.tip.points[4])
    assert abs(tip_len - 0.14 / np.cos(0.40)) < 0.02
    d = dg.arrow(p(0, 0), p(0, 3), dashed=True)
    assert isinstance(d.shaft, m.DashedLine)
    d.restroke(st.Shot(st.STREET))
    assert close(d.shaft.stroke_width, st.Shot(st.STREET).sw(1.5))


def test_counter_typography():
    st.set_shot(st.ROOM)
    c = dg.counter(140000, p(0, 0))
    assert isinstance(c, m.Integer) and c.get_value() == 140000
    ref = st.text("140,000", 42, color=st.EDGE)
    glyphs = [g for g in c if g.has_points() and len(g.points) > 4]
    assert len(glyphs) == len(ref.submobjects) == 7
    a = np.array([g.get_center() for g in glyphs])
    b = np.array([g.get_center() for g in ref.submobjects])
    assert np.allclose(a - a[0], b - b[0], atol=2e-3)  # the figures of a readout, to the ink
    # no jump: the struts hold the row as digits and commas come and go
    n = dg.counter(999, p(0, 0))
    y0, left0 = n.get_center()[1], n.get_left()[0]
    n.set_value(1000)
    assert abs(n.get_center()[1] - y0) < 1e-9 and abs(n.get_left()[0] - left0) < 1e-9
    assert n.get_value() == 1000
    year = dg.counter(1999, p(0, 0), commas=False)
    assert len([g for g in year if len(g.points) > 4]) == 4
    right = dg.counter(5, p(0, 0), align="right")
    r0 = right.get_right()[0]
    right.set_value(12345)
    assert abs(right.get_right()[0] - r0) < 1e-9
    big = dg.counter(1, p(0, 0), shot=st.Shot(2 * st.ROOM))
    small_ = dg.counter(1, p(0, 0), shot=st.Shot(st.ROOM))
    assert abs(big.height / small_.height - 2.0) < 1e-6  # built for the shot it is read in


def test_angle_counter():
    st.set_shot(st.ROOM)
    ac = dg.angle_counter(p(0, 0), value=0.65)
    deg, mins = ac.degrees_counter, ac.minutes_counter
    assert deg.get_value() == 0 and mins.get_value() == 39
    right_of_deg = deg.get_right()[0]
    sign_x = ac.sign.get_center()[0]
    ac.set_degrees(59.5)
    assert deg.get_value() == 59 and mins.get_value() == 30
    assert abs(deg.get_right()[0] - right_of_deg) < 1e-9  # the degrees grow leftward
    assert abs(ac.sign.get_center()[0] - sign_x) < 1e-12  # the ° never moves
    assert ac.prime.get_left()[0] > mins.get_right()[0] - 0.01  # the ′ follows the minutes
    assert ac.get_degrees() == 59.5
    ac.set_degrees(60.0)
    assert deg.get_value() == 60 and mins.get_value() == 0
    gap = ac.prime.get_left()[0] - mins.get_right()[0]
    ac.scale(2.0)  # as the screen layer scales its members to the frame
    ac.set_degrees(1.5)
    assert abs((ac.prime.get_left()[0] - mins.get_right()[0]) - 2.0 * gap) < 1e-6


def test_courtesy():
    st.set_shot(st.ROOM)
    shot = st.shot()
    c = dg.courtesy(700, p(-0.4, 1.25), counter=True)
    assert isinstance(c.counter, m.Integer) and c.counter.get_value() == 700
    assert c.screen_live
    probe_ = st.text("10,000", 42, italic=True)
    ring = c.ring.points[0::4]
    w, h = probe_.width / 2, probe_.height / 2
    # 24 px clear of the widest value on every side
    ell = (ring - p(-0.4, 1.25))[:, :2]
    a, b = np.abs(ell[:, 0]).max(), np.abs(ell[:, 1]).max()
    assert a - w >= shot.u(24) - 1e-6 and b - h >= shot.u(24) - 1e-6
    assert c.label.get_top()[1] < 1.25 - b
    t = dg.courtesy("Circle", p(0, 0))
    assert t.counter is None and not t.screen_live


def test_tally():
    st.set_shot(st.ROOM)
    t = dg.tally(23, p(0, 0), label="rebellions")
    assert len(t.marks) == 23 and t[0] is t.marks[0] and t[22] is t.marks[22]
    assert t.readout is t[23] and t.readout.get_center()[1] < min(k.get_bottom()[1] for k in t.marks)
    slashes = [t.marks[i] for i in (4, 9, 14, 19)]
    for s in slashes:  # every fifth mark is the slash across its gate
        q = s.points
        assert abs(q[-1, 1] - q[0, 1]) < abs(q[-1, 0] - q[0, 0]) * 2
    plain = dg.tally(6, p(0, 0))
    assert plain.readout is None and len(plain) == 6
    cap = dg.tally(0, p(0, 0), capacity=12)
    assert len(cap.marks) == 12 and cap.count == 0
    assert all(float(k.stroke_rgbas[:, 3].max()) == 0 for k in cap.marks)
    cap.count_to(5, run_time=1.0)
    assert cap.count == 5


def test_equal_marks_closed():
    st.set_shot(st.ROOM)
    tri = [p(-1, 0), p(0, 1.6), p(1, 0)]
    both = dg.equal_marks(tri, count=1)
    two = dg.equal_marks(tri, count=1, closed=False)
    assert len(both[0].points.reshape(-1, 4, 3)) == 3
    sides = two[0].points.reshape(-1, 4, 3)
    assert len(sides) == 2
    mids = sorted(s[0][0] for s in sides)  # the two long sides, not the base
    assert mids[0] < 0 < mids[1]
    seg = dg.equal_marks([p(0, 0), p(1, 0)], closed=False)
    assert len(seg[0].points.reshape(-1, 4, 3)) == 1


# ── charts ──────────────────────────────────────────────────────────────────────────────


def test_plot():
    st.set_shot(st.ROOM)

    def gains(x):
        return 0.5 * (1 - np.exp(-x / 1.2))

    def losses(x):
        return 0.05 * x + 0.049 * x ** 1.68

    pl = dg.plot(gains, x=(0, 8), y=(0, 2.1), origin=p(-3.6, -2.2), width=9.0, height=4.4,
                 x_ticks=range(1, 9), xlabel="restrictions", caption="gains")
    assert close(pl.point(0, 0), p(-3.6, -2.2)) and close(pl.point(8, 2.1), p(5.4, 2.2))
    assert len(pl.ticks) == 8 and len(pl.curve.points) == 63 * 4
    assert close(pl.curve.points[-1], pl.point(8, gains(8)), 1e-9)
    lo = pl.add_curve(losses, caption="losses", name="losses")
    assert pl.losses is lo and len(pl.curves) == 2 and len(pl.labels) == 3
    assert close(lo.points[-1], pl.point(8, losses(8)), 1e-9)
    assert lo.caption.get_left()[0] > lo.points[-1][0]  # the caption at the right end
    piece = pl.curve_between(0, 4, curve=lo)
    assert close(piece.points[0], pl.point(0, 0), 1e-9) and close(piece.points[-1],
                                                                 pl.point(4, losses(4)), 1e-9)
    assert piece not in pl.curves
    # the two curves cross near x = 3 on one scale (s04.025)
    xs = np.linspace(0, 8, 801)
    assert abs(xs[np.argmin(np.abs(gains(xs) - losses(xs)) + (xs < 1))] - 3.0) < 0.05
    # moved, it still draws new curves where it stands
    pl.shift(p(1.0, 0.5))
    again = pl.curve_of(losses)
    assert close(again.points[-1], lo.points[-1], 1e-9)
    data = dg.plot([0, 1, 2], [0, 1, 0], x=(0, 2), y=(0, 1), width=2.0, height=1.0)
    assert close(data.curve.points[0], p(-1, -0.5)) and close(data.curve.points[-1], p(1, -0.5))


def test_bars():
    st.set_shot(st.ROOM)
    b = dg.bars([4, 2, 1], origin=p(0, 0), width=3.0, height=2.0)
    heights = [r.height for r in b.bars]
    assert np.allclose(heights, [2.0, 1.0, 0.5], atol=1e-6)
    for r, slot in zip(b.bars, b.slots):
        assert abs(r.get_center()[0] - slot[0]) < 1e-9 and slot[1] < 0
        assert abs(r.get_bottom()[1]) < 1e-3
    assert abs(b.baseline.width - 3.0) < 1e-9


def test_waveform_and_chart():
    st.set_shot(st.ROOM)
    w = dg.waveform(2, width=0.5, height=0.12)
    pts = w.points
    assert abs(pts[:, 0].min() + 0.25) < 1e-9 and abs(pts[:, 0].max() - 0.25) < 1e-9
    assert abs(pts[:, 1].max() - 0.06) < 0.003
    ys = pts[0::4, 1]
    crossings = np.count_nonzero(np.diff(np.sign(ys[np.abs(ys) > 1e-6])))
    assert crossings == 3  # two cycles: three sign changes inside
    sharp = dg.waveform(2, cents=1200)  # an octave up: twice the cycles
    ys2 = sharp.points[0::4, 1]
    assert np.count_nonzero(np.diff(np.sign(ys2[np.abs(ys2) > 1e-6]))) == 7
    assert isinstance(dg.waveform(3, dashed=True), dg.DashedPath)
    ch = dg.ChordChart()
    assert len(ch.waves) == 4 and len(ch.names) == 4
    for wv, name in zip(ch.waves, ch.names):
        assert abs(wv.get_center()[1] - name.get_center()[1]) < 0.02
        assert name.get_right()[0] < wv.get_left()[0]
    just = ch.sum_wave.points.copy()
    ch.set_state((38, -45, 22))
    assert not np.allclose(just, ch.sum_wave.points)
    ch.set_state((0, 0, 0))
    assert np.allclose(just, ch.sum_wave.points, atol=1e-9)
    ch.shift(p(2, 1))
    ch.set_state((0, 0, 0))
    assert np.allclose(just + p(2, 1), ch.sum_wave.points, atol=1e-9)  # rebuilt where it stands
    assert ch.wave("Bass") is ch.waves[3]
    assert isinstance(ch.add(6, dashed=True), m.Animation)
    assert ch.screen_live


# ── exhibits ────────────────────────────────────────────────────────────────────────────


def test_constitution():
    st.set_shot(st.ROOM)
    c = dg.constitution()
    beam = np.vstack([h.points for h in c.beam.submobjects[:2]])
    assert abs(beam[:, 0].min() + 4.5) < 1e-9 and abs(beam[:, 0].max() - 4.5) < 1e-9
    assert np.allclose(beam[:, 1], 1.9)
    assert abs(c.label.get_center()[1] - 2.45) < 1e-4
    xs = [f.centroid()[0] for f in c.pillars]
    assert np.allclose(xs, [-3.6, -1.8, 0.0, 1.8, 3.6], atol=1e-9)
    assert np.allclose([f.centroid()[1] for f in c.pillars], 1.36, atol=1e-9)
    assert c.pillars[2].sides == 10000  # the Chief Circle in the middle
    for half in c.beam.submobjects[:2]:  # drawn outward from the middle
        assert abs(half.points[0][0]) < 1e-9
    anim = c.lose(0)
    assert c.pillars[0] not in c.submobjects[2] and len(c.seats) == 1
    assert isinstance(anim, m.Animation)
    assert isinstance(c.lose(0), m.Wait)  # a seat is lost once
    for i in (4, 1, 2):
        c.lose(i)
    assert c.standing() == [c.pillars[3]]
    sag = c.sag(depth=0.9)
    assert isinstance(sag, m.Animation)
    # the bend itself: the standing pillar holds, the farthest point drops by the depth
    dy = None

    def capture(fn):
        nonlocal dy
        dy = fn
        return c.beam

    c.beam.bend(lambda x: 0.9 * (np.abs(np.asarray(x) - 1.8) / 6.3) ** 2)
    pts = np.vstack([h.points for h in c.beam.submobjects[:2]])
    at_support = pts[np.argmin(np.abs(pts[:, 0] - 1.8))]
    assert abs(at_support[1] - 1.9) < 0.01
    assert abs(pts[np.argmin(pts[:, 0])][1] - (1.9 - 0.9)) < 1e-6
    moved = dg.constitution(center=p(0, 2.9))
    assert abs(moved.label.get_center()[1] - 3.45) < 1e-4


def test_bill_diagram():
    st.set_shot(st.ROOM)
    w = dg.bill_diagram("woman", size=8.0, at=p(-7, 0))
    assert close(w.front.points[-1], p(-7, 4)) and close(w.back.points[0], p(-7, -4))
    assert close(w.mark.get_center(), p(-7, 4)) and w.diameter is None
    pr = dg.bill_diagram("priest", size=4.0, at=p(7, 0))
    assert close(pr.mark.get_center(), p(7, 4))
    assert pr.front.get_top()[1] > 3.99 and pr.back.get_bottom()[1] < -3.99
    assert abs(pr.diameter.get_center()[1]) < 1e-9 and abs(pr.diameter.width - 8.0) < 1e-6
    assert pr.diameter not in pr.submobjects
    assert isinstance(pr.paint_front(), m.Animation)
    try:
        dg.bill_diagram("square", size=1.0, at=p(0, 0))
        raise AssertionError("a Bill diagram is of a woman or a priest")
    except ValueError:
        pass


def test_world_thumb():
    st.set_shot(st.ROOM)
    S = 2.0
    for kind in [0, 1, 2, 3, 4, 5, 9, "pointland", "lineland", "sphere", "hall", "cube",
                 "house", "tesseract"]:
        t = dg.world_thumb(kind, size=S, frame=True)
        assert t.frame is not None
        if t.content.family_members_with_points():
            assert t.content.width <= S + 1e-6 and t.content.height <= 0.75 * S + 1e-6, kind
    assert dg.world_thumb(5).content.family_members_with_points() == []
    assert dg.world_thumb("hall").person is not None and dg.world_thumb(3).person is None
    hyp = dg.world_thumb("house", person="hypothetical", frame=False)
    assert isinstance(hyp.person, dg.DashedPath) and hyp.frame is None
    tess = dg.world_thumb(4)
    assert tess.tesseract is not None
    assert tess.tesseract[0].get_stroke_color() == st.SPACE["tesseract"]
    assert dg.world_thumb("tesseract").tesseract[0].get_stroke_color() == st.EDGE
    try:
        dg.world_thumb("castle")
        raise AssertionError("an unknown kind must raise")
    except ValueError:
        pass


def test_cloud():
    st.set_shot(st.ROOM)
    c = dg.cloud(p(0, 2), width=4.0, seed=1)
    assert 2 <= len(c.arcs) <= 3
    assert c.width <= 4.0 * 1.25 and c.get_bottom()[1] > 2 - 4.0 * 0.4
    subs = [len(a.points) // 4 for a in c.arcs]
    assert all(n > 3 for n in subs)
    first = c.arcs[0]
    pieces = dg._subpaths(first.points)
    assert len(pieces) > 4  # whole in the middle, broken into dashes toward its ends
    assert abs(dg.cloud(p(0, 0), width=4.0, seed=1).width - dg.cloud(p(9, 9), width=4.0,
                                                                     seed=1).width) < 1e-9


def test_arc_label():
    st.set_shot(st.ROOM)
    text = "The Sphere rising"
    lab = dg.arc_label(text, p(0, 0), 2.0, start=2.6, end=0.5)
    assert len(lab) == len(text.replace(" ", ""))
    cs = np.array([g.get_center() for g in lab])
    ang = np.arctan2(cs[:, 1], cs[:, 0])
    assert np.all(np.diff(ang) < 0)  # read clockwise, left to right over the top
    r = np.linalg.norm(cs[:, :2], axis=1)
    assert np.all(r > 1.95) and np.all(r < 2.4)  # on the arc, standing outward
    under = dg.arc_label("under", p(0, 0), 2.0, start=-2.6, end=-0.5)
    ru = np.linalg.norm(np.array([g.get_center() for g in under])[:, :2], axis=1)
    assert np.all(ru < 2.05)  # standing inward under the circle


# ── the Sphere's side view, the lens ────────────────────────────────────────────────────


def test_sphere_side():
    st.set_shot(st.ROOM)
    R = 1.2
    s = dg.sphere_side(p(0.2, -0.18), R, plane_y=-0.9, slices=0, section_color=st.STONE)
    far, near = s.section.submobjects
    h = -0.9 - (-0.18)
    w = np.sqrt(R * R - h * h)
    assert abs(near.width - 2 * w) < 1e-3 and abs(near.get_top()[1] + 0.9) < 1e-3
    assert abs(near.height - 0.2 * w) < 0.01  # a flat ellipse a fifth as tall
    assert isinstance(far, dg.DashedPath) and far.get_bottom()[1] > -0.9 - 1e-6
    assert abs(s.altitude - 0.72) < 1e-6
    full = dg.sphere_side(p(0, 0), 1.8, plane_y=0.0, slices=11)
    assert len(full.slices) == 11
    widths = [sl.width for sl in full.slices]
    assert int(np.argmax(widths)) == 5  # the widest at the middle
    s.at_height(2.0)  # out of the plane: the section goes
    assert float(near.stroke_rgbas[:, 3].max()) == 0.0
    s.at_height(0.0)
    assert abs(near.width - 2 * R) < 1e-3 and float(near.stroke_rgbas[:, 3].max()) > 0
    s.follow()
    assert s.section.updaters
    s.outline.shift(p(0, 0.6))
    s.section.update(0)
    assert abs(near.width - 2 * np.sqrt(R * R - 0.36)) < 1e-3
    s.unfollow()
    assert not s.section.updaters
    assert isinstance(s.rise(0.15), m.Animation)


def test_magnifier_vertices_and_veil():
    st.set_shot(6.0)
    pr = fg.Priest(R=0.52, sides=300).move_to(p(-1.3, 0.1))
    rim = pr.centroid() + p(0.52, 0)
    lens = dg.magnifier(pr, rim, zoom=16, radius=0.95, at=p(1.45, 0.15), vertices=True)
    dots = lens.vertices
    n_dots = len(dots.points) // 32  # an 8-arc circle a dot
    side = 2 * 0.52 * np.sin(np.pi / 300) * 16
    expect = 2 * 0.95 * 0.985 / side
    assert abs(n_dots - expect) <= 2 and n_dots >= 8
    q = dots.points.reshape(-1, 4, 3)[:, 0]
    assert np.all(np.linalg.norm(q[:, :2] - [1.45, 0.15], axis=1) < 0.95)
    assert len(lens.midpoints()) >= n_dots - 1
    assert lens.content is lens[1] and lens.vertices is lens[6] and lens.veil is lens[5]
    lens.set_veil(1.0)
    for leaf in lens.content.family_members_with_points():
        assert float(np.array(leaf.stroke_rgbas)[:, 3].max()) < 1e-9
    assert abs(float(lens.veil.stroke_rgbas[:, 3].max()) - 0.10) < 1e-9
    lens.set_veil(0.0)
    assert float(np.array(lens.content[-1].stroke_rgbas)[:, 3].max()) > 0.5
    veiled = dg.magnifier(pr, rim, zoom=16, radius=1.5, at=p(1.45, 0.15), veil=1.0)
    assert veiled.level == 1.0 and isinstance(veiled.veil_to(0.0), m.Animation)
    st.set_shot(st.ROOM)


# ── solids ──────────────────────────────────────────────────────────────────────────────


def test_oblique_cube_error_and_recall():
    st.set_shot(st.ROOM)
    true = dg.oblique_cube(1.0, cards=0)
    off = dg.oblique_cube(1.0, cards=0, error=0.05, seed=3)
    moved = [k for k in true.corners if not close(true.corners[k], off.corners[k])]
    assert len(moved) == 1
    assert abs(np.linalg.norm(off.corners[moved[0]] - true.corners[moved[0]]) - 0.05) < 1e-9
    assert len(true.edges) == 12
    cube = dg.oblique_cube(0.32, color=st.EDGE)
    ends = dg._edge_points(cube).copy()
    fail = dg.recall(cube, succeed=False, run_time=2.0)
    assert isinstance(fail, m.AnimationGroup)
    vis_keys = fail.animations[0].keys
    assert float(np.array(vis_keys[-1].stroke_rgbas)[:, 3].max()) == 0.0  # it fades
    last = vis_keys[-1].points.reshape(-1, 4, 3)
    gaps = np.linalg.norm(last[:, 0] - ends[:9, 0], axis=1)
    assert gaps.max() > 1e-3  # stopped short: the corners do not meet
    ok = dg.recall(cube, succeed=True, run_time=2.0)
    final = ok.animations[0].keys[-1].points.reshape(-1, 4, 3)
    assert np.allclose(final[:, 0], ends[:9, 0], atol=1e-9)  # closed on its true shape
    askew = dg.recall(cube, succeed=True, error=0.03, seed=2)
    fin = askew.animations[0].keys[-1].points.reshape(-1, 4, 3)
    diff = np.linalg.norm(np.concatenate([fin[:, 0] - ends[:9, 0], fin[:, 3] - ends[:9, 1]]),
                          axis=1)
    assert abs(diff.max() - 0.03) < 1e-9 and np.count_nonzero(diff > 1e-9) >= 2


def test_wire_cube():
    st.set_shot(st.ROOM)
    c = dg.wire_cube(0.42, offset=(0.30, 0.22))
    assert close(c.back.get_center() - c.front.get_center(), p(0.30, 0.22), 1e-9)
    assert len(c.edges) == 4 and close(c.front.get_center(), p(0, 0))
    d = dg.wire_cube(1.0)
    assert close(d.back.get_center() - d.front.get_center(), p(0.6, 0.44), 1e-9)
    c.set_folded(True)
    assert close(c.back.get_center(), c.front.get_center(), 1e-6)
    assert max(e.width for e in c.edges) < 1e-5
    c.shift(p(3, 1))
    c.set_folded(False)  # wherever it stands
    assert close(c.back.get_center() - c.front.get_center(), p(0.30, 0.22), 1e-6)
    assert close(c.front.get_center(), p(3, 1), 1e-9)
    h = dg.wire_cube(1.4, dashed=True, color=st.STONE)
    assert isinstance(h.front, dg.DashedPath)
    h.set_folded(True)
    assert close(h.back.get_center(), h.front.get_center(), 1e-3)
    assert isinstance(c.fold(), m.Animation) and isinstance(c.grow(), m.Animation)


def test_oblique_sweep():
    st.set_shot(st.ROOM)
    o = dg.oblique_sweep(2.4, center=p(0, -1))
    c0 = o._corners(0.0)
    assert close((c0["fl"] + c0["br"]) / 2, p(0, -1))  # the base centered there
    d = c0["bl"] - c0["fl"]
    assert abs(np.linalg.norm(d) - 1.2) < 1e-9 and abs(np.arctan2(d[1], d[0]) - np.pi / 4) < 1e-9
    o.set_h(1.0)
    top = o.top[1].points
    assert abs(top[:, 1].min() - (c0["fl"][1] + 2.4)) < 1e-9
    assert len(o.dots) == 9 and len(o.trails) == 3 + 9 and len(o.rings) == 9
    assert float(np.array(o.hidden[0].stroke_rgbas)[:, 3].max()) == 1.0
    back = o.base[1].submobjects[1]
    assert float(np.array(back.stroke_rgbas)[:, 3].max()) < 1e-9  # its back sides hidden now
    assert len(o.vertices(1.0)) == 8 and len(o.edges(1.0)) == 12 and len(o.faces(1.0)) == 6
    o.shift(p(3, 2))
    o.set_h(0.5)  # rebuilt where it stands
    assert close(o._corners(0.0)["fl"], c0["fl"] + p(3, 2), 1e-9)
    sq = fg.Regular(4, R=1.697, heading=np.pi / 4, glow="gold").move_to(p(3, 1))
    assert isinstance(o.from_plan(sq), m.Animation)


# ── animations: numbers ─────────────────────────────────────────────────────────────────


def test_rings_keys():
    st.set_shot(st.ROOM)
    ring = dg.rings(p(1, 2), count=1, r0=0.1, r1=0.9)
    assert isinstance(ring, dg._RingTween) and ring.run_time == 1.1
    group = dg.rings(p(0, 0), count=3, gap=0.25, run_time=1.1)
    assert abs(group.run_time - (1.1 + 0.5)) < 1e-9
    dashed = dg.rings(p(0, 0), count=1, r0=60.0, r1=900.0, dashed=True)
    assert len(dashed.profile) >= 16
    assert dashed.mobject.get_stroke_color() == st.STONE and dashed.mobject.paint.dash
    back = dg.rings(p(0, 0), count=1, r1=1.5, returning=True)
    assert abs(back.profile[0][0] - back.profile[-1][0]) < 1e-9
    assert abs(max(r for r, _ in back.profile) - 1.5) < 1e-9 and back.profile[-1][1] == 0.0


def test_sweep_numbers():
    st.set_shot(st.ROOM)
    line = dg.segment(p(-1, 0), p(1, 0))
    anim, g = dg.sweep(line, p(0, 2), wakes=5, luminous=False, fill=0.05)
    assert len(g.wakes) == 5
    starts = sorted(w.points[0][0] for w in g.wakes)
    assert np.allclose(starts, np.linspace(-1, 1, 5), atol=1e-9)
    tr = anim.animations[1]
    end = tr.target_mobject.points
    assert close(end[0], tr.mobject.points[0]) and abs(end[-1][1] - 2.0) < 1e-9
    fill_end = anim.animations[-1].target_mobject
    assert abs(fill_end.width - 2.0) < 1e-9 and abs(fill_end.height - 2.0) < 1e-9
    dot = m.Dot(p(3, 0), radius=0.05)
    _, gd = dg.sweep(dot, p(0, 1), wakes=1)
    assert len(gd.wakes) == 1 and close(gd.wakes[0][1].points[0], p(3, 0))
    sq = fg.Regular(4, R=0.5, heading=np.pi / 4)
    _, gs = dg.sweep(sq, p(1, 0), wakes=4, luminous=True)
    assert len(gs.wakes) == 4 and isinstance(gs.wakes[0], dg._Luminous)


def test_dissolve_in_place():
    st.set_shot(st.ROOM)
    cube = dg.oblique_cube(1.0, color=st.EDGE)
    vis = cube[0]
    anim = dg.dissolve(cube, run_time=2.0, hold=0.35, seed=1)
    assert cube[0] is vis  # in place: the same paths, cut into dashable pieces
    assert vis.paint.dash is not None and vis.paint.dash[1] == 1.0  # still looking solid
    tw = [a for a in anim.animations if a.mobject is vis][0]
    before = vis.points.copy()
    probe(lambda sc: (sc.add(cube), sc.play(anim)))  # its keyframes are made as it begins
    last = tw.keys[-1]
    assert abs(last.paint.dash[1] - 0.5) < 1e-9
    assert abs(float(np.array(last.stroke_rgbas)[:, 3].max()) - 0.35) < 1e-9
    shift = np.linalg.norm(last.points - before, axis=1)
    assert shift.max() <= st.shot().u(36) * 1.3 + 1e-9 and shift.max() > 0
    # a figure fades out and a dashed copy of its outline breaks up in its place
    sq = fg.make("square")
    group = m.VGroup(sq, dg.readout("x", p(2, 0)))
    a2 = dg.dissolve(group, run_time=1.0)
    kinds = [type(x).__name__ for x in a2.animations]
    assert "FadeOut" in kinds
    # with a front, a held path is split into bands, at most `pieces` in all
    town = world.TOWN.build((-600, 0, -540, 40), detail="plan")
    before = len(town.family_members_with_points())
    a3 = dg.dissolve(m.VGroup(town), origin=p(-570, 20), speed=22.0, hold=0.35, pieces=40)
    after = len(town.family_members_with_points())
    assert before < after <= before + 40
    assert a3.run_time > 1.0


def test_flicker_keys():
    st.set_shot(st.ROOM)
    a, b = dg.readout("144\u00b0", p(0, 0)), dg.readout("150\u00b0", p(0, 0))
    f = dg.flicker(a, b, rate=4.0, run_time=2.0)
    ta, tb = f.animations
    qa, qb = ta.rate_func, tb.rate_func
    assert qa(0.0) == 0.0 and qa(1 / 8 + 0.01) == 1.0 and qa(1.0) == 0.0  # 8 swaps, a again
    assert qb(1 / 8 + 0.01) == 1.0 and qb(1.0) == 1.0  # b ends as it is, then leaves
    assert tb.is_remover() and tb.is_introducer()
    alone = dg.flicker(a, None)
    assert len(alone.animations) == 1


def test_shot_on_text_helpers():
    st.set_shot(st.ROOM)
    big = st.Shot(9.6)
    r_room = dg.readout("3\u00b3", p(0, 0))
    r_big = dg.readout("3\u00b3", p(0, 0), shot=big)
    assert abs(r_big.height / r_room.height - 9.6 / st.ROOM) < 1e-6
    mark = dg.angle_mark(p(0, 0), p(1, 0), p(0, 1), radius=0.35, label="55\u00b0",
                         shot=st.Shot(44.0))
    assert close(mark[0].stroke_width, st.Shot(44.0).sw(1.5))
    wide = st.Shot(2 * st.ROOM)
    assert abs(dg.letter("A", p(0, 0), shot=wide).height / dg.letter("A", p(0, 0)).height
               - 2.0) < 1e-6


# ── renders and batching ────────────────────────────────────────────────────────────────


def test_render_two_seconds():
    small()

    class _DiagramScene(m.Scene):
        def construct(self):
            st.set_shot(st.ROOM)
            house = dg.figure_p15(R=2.2, center=p(-3.5, 0.3))
            glance = dg.figure_p31(1, scale=1.0, center=p(3.0, 0.5))
            tess = dg.projected_tesseract(1.2).shift(p(0, -2.6))
            self.play(m.Create(house.walls), m.Create(house.roof), m.FadeIn(glance), run_time=1.0)
            self.play(tess.turning(0.8, turns=0.1), m.FadeIn(house.letters), run_time=0.8)
            self.wait(0.2)

    film = _DiagramScene().render()
    secs = film.frame_count / float(film.fps)
    assert 1.9 <= secs <= 2.2, secs


def test_pure_tweens():
    """The animations the contract calls tweens are computed in one batch."""
    st.set_shot(st.ROOM)

    def build(sc):
        sq = fg.character("square").move_to(p(-3, 0))
        line = dg.segment(p(1, -1), p(1, 1))
        con = dg.constitution()
        bill = dg.bill_diagram("priest", size=1.0, at=p(4, 2))
        sv = dg.side_view(6.0, fluid=True)
        cube = dg.oblique_cube(0.8, color=st.EDGE).move_to(p(3, -2))
        wc = dg.wire_cube(0.5, at=p(-5, 2))
        ob = dg.oblique_sweep(1.0, center=p(5, -2))
        ch = dg.ChordChart().move_to(p(0, 3))
        a, b = dg.readout("144\u00b0", p(-5, -3)), dg.readout("150\u00b0", p(-5, -3))
        mag = dg.magnifier(fg.Priest(sides=300).move_to(p(-1, -2)), p(-0.48, -2), zoom=16,
                           radius=0.8, at=p(1, -3), vertices=True)
        sc.add(sq, line, con, bill, sv, cube, wc, ob, ch, a, mag)
        sc.play(dg.rings(p(0, 0)), dg.rings(p(1, 0), dashed=True, r1=2.0), run_time=1.0)  # 0
        sc.play(dg.rings(p(0, 0), returning=True, count=1))                                # 1
        sc.play(dg.flicker(a, b, rate=4.0, run_time=0.6))                                  # 2
        anim, _ = dg.sweep(line, p(1, 0), wakes=3, run_time=0.6)
        sc.play(anim)                                                                      # 3
        sc.play(con.lose(0, run_time=0.4))                                                 # 4
        sc.play(con.sag(depth=0.5, run_time=0.4))                                          # 5
        sc.play(bill.paint_front(run_time=0.3), bill.paint_back(run_time=0.3))            # 6
        sc.play(sv.ripple(run_time=0.6))                                                   # 7
        sc.play(dg.recall(cube, succeed=False, run_time=0.5))                              # 8
        sc.play(wc.fold(run_time=0.3))                                                     # 9
        sc.play(ob.sweep(0.5, run_time=0.4))                                               # 10
        sc.play(ch.show_state((38, -45, 22), run_time=0.3))                                # 11
        sc.play(mag.veil_to(1.0, run_time=0.3))                                            # 12
        sc.play(dg.dissolve(wc, run_time=0.5, hold=0.35))                                  # 13
        # rings from a figure: one batch while it stands; frame by frame only if it moves
        sc.play(sq.turn_by(0.5), dg.rings(sq, count=1))                                    # 14
        sc.play(sq.walk_to(p(-2, 1)), m.Succession(m.Wait(0.5), dg.rings(sq, count=1)))     # 15

    batched = probe(build)
    assert all(batched[:14]), batched
    assert batched[14] and not batched[15], batched


def test_render_procedures_and_follow():
    """Counting, following, and the chart's follower run frame by frame and land."""
    st.set_shot(st.ROOM)
    seen = {}

    def build(sc):
        c = dg.counter(0, p(-4, 2))
        ac = dg.angle_counter(p(0, 2), value=0.5)
        steps = dg.counter(0, p(4, 2))
        t = dg.tally(0, p(4, -2), capacity=6)
        ch = dg.ChordChart().move_to(p(-2, -1))
        sph = dg.sphere_side(p(3, 0), 0.8, plane_y=0.0)
        sc.add(c, ac, steps, t, ch, sph)
        sc.play(m.ChangeDecimalToValue(c, 140000, run_time=0.5), ac.count_to(59.5, run_time=0.5))
        sc.play(m.Succession(*(steps.count_to(k, run_time=0.2) for k in (1, 2, 3))))
        sc.play(t.count_to(4, run_time=0.4))
        sph.follow()
        sc.play(sph.rise(0.4, run_time=0.5))
        sph.unfollow()
        ch.follow(sc.time + 1.0, tally=t, first_mark=4, bursts=2, spacing=0.3, ease=0.1)
        sc.wait(1.3)
        ch.unfollow()
        seen.update(c=c.get_value(), deg=ac.degrees_counter.get_value(),
                    mins=ac.minutes_counter.get_value(), steps=steps.get_value(),
                    marks=sum(float(k.stroke_rgbas[:, 3].max()) > 0.5 for k in t.marks),
                    cents=dict(ch.cents), alt=sph.altitude,
                    sec=sph.section[1].width)

    probe(build)
    assert seen["c"] == 140000 and (seen["deg"], seen["mins"]) == (59, 30)
    assert seen["steps"] == 3  # each step counted on from where the last left it
    assert seen["marks"] == 6  # four counted in, two more at the follower's bursts
    assert all(abs(v) < 1e-9 for v in seen["cents"].values())  # locked at t_lock
    assert abs(seen["alt"] - 0.4) < 1e-6
    assert abs(seen["sec"] - 2 * np.sqrt(0.64 - 0.16)) < 1e-3  # the section followed


def test_render_chart_and_solids():
    """The chord chart's states, the Bill, a sweep from the plan, and the wire cube render and
    leave nothing stray in the scene."""
    st.set_shot(st.ROOM)
    seen = {}

    def build(sc):
        ch = dg.ChordChart().move_to(p(-2, 1))
        sc.add(ch)
        roots = len(sc.mobjects)
        sc.play(ch.light("Bass", "Tenor", run_time=0.3))
        sc.play(ch.combine(run_time=0.4))
        seen["after_combine"] = len(sc.mobjects) - roots
        sc.play(ch.drop("Contralto", run_time=0.4))
        sc.play(ch.add(6, dashed=True))
        sc.play(ch.restore(run_time=0.3))
        seen["sum_alpha"] = float(np.array(ch.sum_wave.stroke_rgbas)[:, 3].max())
        seen["contralto"] = float(np.array(ch.wave("Contralto").stroke_rgbas)[:, 3].max())
        ob = dg.oblique_sweep(1.2, center=p(3, -1))
        sq = fg.Regular(4, R=1.2 / np.sqrt(2), heading=np.pi / 4, glow="gold").move_to(p(3, -1))
        sc.add(ob, sq)
        sc.play(ob.from_plan(sq, run_time=0.4))
        sc.play(ob.sweep(1.0, run_time=0.4))
        wc = dg.wire_cube(0.6, at=p(-4, -2)).set_folded(True)
        sc.add(wc)
        sc.play(wc.grow(run_time=0.3))
        seen["offset"] = wc.back.get_center() - wc.front.get_center()
        seen["top"] = ob.top[1].points[:, 1].max()

    probe(build)
    assert seen["after_combine"] == 0  # the four copies left with the animation
    assert seen["sum_alpha"] == 1.0 and seen["contralto"] == 1.0  # restored
    assert close(seen["offset"], p(0.6 * 0.6, 0.44 * 0.6), 1e-6)
    assert seen["top"] > -1.0 + 1.0  # the Cube swept a side up


# ── verification pass: what the scripts rely on ─────────────────────────────────────────


def _rect(x0, y0, x1, y1):
    return np.array([p(x0, y0), p(x1, y0), p(x1, y1), p(x0, y1), p(x0, y0)])


def test_dissolve_reads_when_it_begins():
    """s21.013: a dissolve on a later cue breaks the square where the line's first cue moved it
    and the trail as an updater stretched it; s22.011: it fades from the opacity a fade left."""
    st.set_shot(st.ROOM)
    seen = {}

    def build(sc):
        square = dg.DashedPath([(_rect(-0.85, -0.85, -0.35, -0.35), True)])
        trail = dg.DashedPath([(_rect(-0.85, -0.85, -0.35, -0.35), True)])

        def stretch(mob, a):
            mob._cut([(_rect(-0.85, -0.85, -0.35, -0.35 + 0.8 * a), True)], st.shot())

        moves = m.AnimationGroup(square.animate(run_time=2.0).shift(p(0, 0.8)),
                                 m.UpdateFromAlphaFunc(trail, stretch, run_time=2.0))
        breakup = dg.dissolve(m.VGroup(square, trail), run_time=1.0)  # written before it plays
        sc.add(square, trail)
        sc.play(m.AnimationGroup(moves, m.Succession(m.Wait(2.2), breakup)))
        seen.update(square=square.get_center()[1], trail=trail.get_top()[1])
        memory = m.VGroup(dg.dashed_circle(p(3, 0), 0.4)).set_stroke(opacity=0.6)
        sc.add(memory)
        fade = dg.dissolve(memory, run_time=1.0, seed=5)
        sc.play(m.Succession(memory.animate(run_time=0.4).set_stroke(opacity=0.25), fade))
        seen["peak"] = max(float(np.array(k.stroke_rgbas)[:, 3].max())
                           for a in fade.animations for k in a.keys[1:])

    probe(build)
    assert abs(seen["square"] - 0.2) < 0.15, seen  # not jumped back to y −0.6
    assert seen["trail"] > 0.3, seen  # broken stretched, as the updater left it
    assert seen["peak"] <= 0.25 + 1e-9, seen  # from 0.25, never back up to 0.6


def test_counter_fades_while_counting():
    """`m.FadeIn(counter)` with `m.ChangeDecimalToValue(counter, n)` (s02.024, s03.039,
    s07.011, s11.018): every new row keeps the opacity the fade gave the glyphs it replaces."""
    st.set_shot(st.ROOM)
    c = dg.counter(0, p(0, 0))
    for g in c._glyphs():
        rows = np.array(g.fill_rgbas, float)
        rows[:, 3] = 0.3
        g.fill_rgbas = rows
    c.set_value(1234)
    assert len(c._glyphs()) == 5
    assert all(abs(float(np.array(g.fill_rgbas)[:, 3].max()) - 0.3) < 1e-9 for g in c._glyphs())
    seen = {}

    def build(sc):
        n = dg.counter(0, p(0, 0))
        cap = dg.readout("x", p(0, -0.6))
        sc.play(m.AnimationGroup(m.FadeIn(m.Group(n, cap)),
                                 m.ChangeDecimalToValue(n, 120, run_time=2.0)))
        seen.update(value=n.get_value(), glyphs=len(n._glyphs()),
                    alpha=min(float(np.array(g.fill_rgbas)[:, 3].max()) for g in n._glyphs()))

    probe(build)
    assert seen == {"value": 120, "glyphs": 3, "alpha": 1.0}, seen


def test_counter_caption_agrees():
    """`count_to(..., words=)` and `agree` (s02, s04, s05, s10, s11, s14, s22): a count from 0
    never reads "1 weeks", "0 Woman", or "1 Women"; the hidden "s" or caption comes back at
    the shown caption's opacity."""
    st.set_shot(st.ROOM)

    def alpha(mob):
        return max(float(np.array(g.fill_rgbas)[:, 3].max()) for g in mob.get_family()
                   if len(np.array(g.fill_rgbas)))

    c = dg.counter(1, p(0, 0))
    cap = st.text("weeks", 36, italic=True)
    dg.agree(c, cap)
    assert alpha(cap[-1]) == 0.0 and alpha(cap[0]) == 1.0
    c.set_value(2)
    dg.agree(c, cap)
    assert alpha(cap[-1]) == 1.0
    one, many = st.text("Woman", 36, italic=True), st.text("Women", 36, italic=True)
    c.set_value(0)
    dg.agree(c, (one, many))
    assert (alpha(one), alpha(many)) == (0.0, 1.0)
    seen = {"plural": [], "pair": []}

    def build(sc):
        n = dg.counter(0, p(0, 0))
        word = st.text("weeks", 36, italic=True).move_to(p(1.0, 0))
        k = dg.counter(0, p(0, -1))
        a, b = st.text("Woman", 36, italic=True), st.text("Women", 36, italic=True)
        for w in (a, b):
            w.move_to(p(1.0, -1))
        dg.agree(k, (a, b))
        sc.add(n, word, k, a, b)
        rec = m.VectorizedPoint()
        sc.add(rec)

        def look(mob, t):  # noqa: ARG001
            seen["plural"].append((n.get_value(), alpha(word[-1]), alpha(word[0])))
            seen["pair"].append((k.get_value(), alpha(a), alpha(b)))

        sc.play(m.AnimationGroup(n.count_to(4, run_time=1.0, rate_func=m.linear, words=word),
                                 k.count_to(2, run_time=1.0, rate_func=m.linear, words=(a, b)),
                                 m.UpdateFromAlphaFunc(rec, look, run_time=1.0)))

    probe(build)
    plural, pair = seen["plural"], seen["pair"]
    assert {v for v, _, _ in plural} >= {0, 1, 2, 3, 4} and {v for v, _, _ in pair} >= {0, 1, 2}
    assert all(s == (0.0 if v == 1 else w) for v, s, w in plural), plural
    assert all((a, b) == ((1.0, 0.0) if v == 1 else (0.0, 1.0)) for v, a, b in pair), pair


def test_tesseract_turns_where_it_stands():
    """s22.023b: the tesseract thumbnail turns at its slot, moved and scaled with its group."""
    st.set_shot(st.ROOM)
    v = dg.world_thumb("tesseract", size=1.4, frame=False).move_to(p(2.4, -1.1))
    c0, w0 = v.tesseract.get_center().copy(), v.tesseract.width
    probe(lambda sc: (sc.add(v), sc.play(v.tesseract.turning(0.5, turns=0.5))))
    assert close(v.tesseract.get_center(), c0, 0.05) and abs(v.tesseract.width - w0) < 0.05
    f4 = dg.world_thumb(np.int64(4), size=1.0)  # a dimension from np.arange
    f4.scale(0.5)
    w = f4.tesseract.width
    f4.tesseract.set_angle(0.9)
    assert abs(f4.tesseract.width / w - 1) < 0.3


def test_sphere_section_over_slices():
    """s15.047c, s16.059: the PEARL section on the plane's line shows over the STONE slice that
    lies on it."""
    st.set_shot(st.ROOM)
    s = dg.sphere_side(p(0, 0), 1.3, plane_y=0.0, slices=11)
    assert s.section.z_index > max(x.z_index for x in s.slices.get_family())
    assert all(x.z_index == st.Z.OVER for x in s.outline.get_family())


def test_wire_cube_dashed_fold_keeps_dashes():
    """s01.008: the hypothetical cube folds with its edges' dashes 6 px at every state."""
    st.set_shot(st.ROOM)
    shot = st.Shot(st.ROOM)
    h = dg.wire_cube(1.4, dashed=True, color=st.STONE)
    fold = h.fold(run_time=1.0)
    assert isinstance(fold, m.Transform) and len(fold.keys) == 13
    counts = set()
    for i in (3, 6, 9):
        state = fold.keys[i](h.copy())
        for e in state.edges:
            L = float(np.linalg.norm(e.points[-1] - e.points[0]))
            counts.add(len(e.points))
            if L > shot.u(30):
                assert abs(e.paint.dash[0] * L / shot.u(12) - 1) < 0.3  # a 12 px period
    assert len(counts) == 1  # every state the same pieces, so they tween piece for piece
    probe(lambda sc: (sc.add(h), sc.play(fold)))
    assert close(h.back.get_center(), h.front.get_center(), 1e-3) and h.folded
    h.restroke(st.Shot(st.HOUSE))
    assert close(h.edges[0].stroke_width, st.Shot(st.HOUSE).sw(1.5))


def test_lens_vertex_dots_indicate():
    """s11.012: `m.Indicate(lens.vertices, scale_factor=1.3, ...)` grows each dot about its own
    center instead of spreading the dots off their corners."""
    st.set_shot(6.0)
    pr = fg.Priest(R=0.52, sides=300).move_to(p(-1.3, 0.1))
    lens = dg.magnifier(pr, pr.centroid() + p(0.52, 0), zoom=16, radius=0.95, at=p(1.45, 0.15),
                        vertices=True)
    from manimgx.animation.timeline import prepare

    ind = prepare(m.Indicate(lens.vertices, scale_factor=1.3, color=st.EYE))
    grown = ind.keys[1](lens.vertices.copy())
    a = lens.vertices.points.reshape(-1, 32, 3)
    b = grown.points.reshape(-1, 32, 3)
    assert np.allclose(a[:, 0::4].mean(axis=1), b[:, 0::4].mean(axis=1), atol=1e-9)
    ra = np.linalg.norm(a[:, 0] - a[:, 0::4].mean(axis=1), axis=1)
    rb = np.linalg.norm(b[:, 0] - b[:, 0::4].mean(axis=1), axis=1)
    assert np.allclose(rb / ra, 1.3)
    probe(lambda sc: (sc.add(lens), sc.play(m.Indicate(lens.vertices, scale_factor=1.3,
                                                       color=st.EYE))))
    st.set_shot(st.ROOM)


def test_recall_introduces_the_cube():
    """s22.012: a remembered Cube not yet in the scene joins it when its recall begins, not at
    the start of the line (its first cue would show it whole)."""
    st.set_shot(st.ROOM)
    cube = dg.oblique_cube(side=0.32, cards=0, color=st.EDGE)
    rec = dg.recall(cube, succeed=False, run_time=1.0)
    assert all(a.is_introducer() for a in rec.animations)
    seen = {}

    def build(sc):
        sc.play(m.AnimationGroup(m.Wait(0.5), m.Succession(m.Wait(0.4), rec)))
        seen["n"] = len(sc.mobjects)

    probe(build)
    assert seen["n"] >= 1


def test_tally_live_and_revealed_by_opacity():
    """A tally in the screen layer is live (the follower's and `reveal`'s marks show at once);
    `reveal` changes only the mark's opacity (a procedure the live layer can carry)."""
    st.set_shot(st.ROOM)
    t = dg.tally(0, p(0, 0), capacity=8)
    assert t.screen_live
    mark = t.marks[3]
    pts = mark.points.copy()
    an = t.reveal(3, run_time=0.2)
    assert not isinstance(an, m.Transform)
    probe(lambda sc: (sc.add(t), sc.play(an)))
    assert float(mark.stroke_rgbas[:, 3].max()) == 1.0 and close(mark.points, pts)


def test_follow_marks_each_burst():
    """`ChordChart.follow`: one mark and one pulse at each burst, none at the lock."""
    st.set_shot(st.ROOM)
    seen = {}

    def build(sc):
        t = dg.tally(0, p(4, -2), capacity=12)
        ch = dg.ChordChart().move_to(p(-2, -1))
        sc.add(t, ch)
        sc.play(t.count_to(4, run_time=0.4))
        ch.follow(sc.time + 1.0, tally=t, first_mark=4, bursts=3, spacing=0.3, ease=0.1)
        sc.wait(1.4)
        ch.unfollow()
        seen["marks"] = sum(float(k.stroke_rgbas[:, 3].max()) > 0.5 for k in t.marks)

    probe(build)
    assert seen["marks"] == 4 + 3, seen


def test_combine_peels_the_lit_waves():
    """s13.051: `combine` after `light` in one line peels its copies off the waves as they
    are then (lit), not as they were when the line was written."""
    st.set_shot(st.ROOM)
    ch = dg.ChordChart()
    seen = {}

    def build(sc):
        sc.add(ch)
        comb = ch.combine(run_time=0.4)
        sc.play(m.Succession(ch.light("Soprano", "Contralto", "Tenor", "Bass", run_time=0.3),
                             comb))
        seen["colors"] = {a.frames[0].get_stroke_color().to_hex() for a in comb.animations[:4]}

    probe(build)
    assert seen["colors"] == {m.ManimColor(st.EDGE).to_hex()}, seen


def test_sweep_dashed():
    """s14.095: a dashed copy swept up leaves a dashed square: `dashed=True` trails, drawn as
    they grow."""
    st.set_shot(st.ROOM)
    king = dg.dashed_copy(dg.segment(p(-0.3, 0), p(0.3, 0)))
    anim, sq = dg.sweep(king, 0.6 * m.UP, wakes=2, dashed=True, run_time=1.0)
    assert len(sq.wakes) == 2 and all(isinstance(w, dg.DashedPath) for w in sq.wakes)
    assert sq.fill.get_fill_color().to_hex() == m.ManimColor(st.STONE).to_hex()
    probe(lambda sc: (sc.add(king), sc.play(anim)))
    ends = sorted(round(float(w.points[0][0]), 6) for w in sq.wakes)
    assert ends == [-0.3, 0.3] and abs(king.get_center()[1] - 0.6) < 1e-9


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
    print(f"\n{len(tests) - failed} passed, {failed} failed ({len(tests)} tests, test_diagram)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
