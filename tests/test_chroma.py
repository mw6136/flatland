"""Tests for flatland/chroma.py (bible § 5, § 11.8). Run: python tests/test_chroma.py"""

from __future__ import annotations

import math
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import manimgx as m  # noqa: E402
import numpy as np  # noqa: E402

from flatland import chroma  # noqa: E402
from flatland import figures as fg  # noqa: E402
from flatland import style as st  # noqa: E402
from flatland.style import ABBOTT, BILL, EDGE, JEWELS, p  # noqa: E402

m.config.frame_rate = 30
m.config.simulation_rate = 30
NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
RESULTS: list[tuple[str, bool, str]] = []
PURE: list[bool] = []
_original_pure = m.Scene._pure_tweens


def _recording(self, anim, alpha):  # type: ignore[no-untyped-def]
    out = _original_pure(self, anim, alpha)
    PURE.append(out is not None)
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
    class S(m.Scene):
        def construct(self) -> None:
            self.add(*mobjects)
            steps(self)

    scene = S()
    scene.render()
    return scene


def near(a, b, tol: float = 1e-6) -> bool:  # type: ignore[no-untyped-def]
    return bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=tol))


def rgb(c: m.ManimColor) -> np.ndarray:
    return np.array(m.ManimColor(c).to_rgb())


def stroke_rgb(leaf: m.VMobject) -> np.ndarray:
    return np.asarray(leaf.stroke_rgbas)[0, :3]


@check
def test_colors_for() -> None:
    assert chroma.CHROMATISTES == ("vermilion", "cobalt", "emerald", "gold", "violet")
    assert chroma.colors_for(fg.make("soldier")) == [ABBOTT["orange"], ABBOTT["somber_black"],
                                                     ABBOTT["purple"]]
    assert chroma.colors_for(fg.make("tradesman")) == [ABBOTT["red"], ABBOTT["white"],
                                                       ABBOTT["blue"]]
    assert chroma.colors_for(fg.make("square")) == [ABBOTT[k] for k in (
        "mauve", "ultramarine", "gamboge", "burnt_umber")]
    assert chroma.colors_for(fg.make("pentagon")) == [JEWELS[k] for k in chroma.CHROMATISTES]
    hexa = chroma.colors_for(fg.make("hexagon"))
    assert len(hexa) == 6 and len(set(c.to_hex() for c in hexa)) == 6
    for n in (7, 8, 12, 13):
        cols = chroma.colors_for(fg.make(f"polygon:{n}"))
        assert len(cols) == n
        assert all(cols[i] != cols[(i + 1) % n] for i in range(n)), n
    for f in (fg.Woman(), fg.Priest(), fg.Section()):
        try:
            chroma.colors_for(f)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{f.kind} has sides")


@check
def test_painted() -> None:
    pent = fg.make("pentagon", heading=NORTH).move_to(p(1, 2))
    chrom = chroma.painted(pent)
    assert pent._pieces is None and len(pent[1].family_members_with_points()) == 1
    assert chrom is not pent and chrom._pieces is not None
    assert near(chrom.centroid(), pent.centroid()) and abs(chrom.heading - pent.heading) < 1e-9
    assert near(chrom.eye_point(), pent.eye_point())
    assert near(chrom.vertices(), pent.vertices())
    sides = chrom._piece_leaves()
    assert len(sides) == 5 and len(chrom[0]) == 10  # two aura leaves per side
    # clockwise from the eye: the first side runs from the front vertex to the last vertex
    v = pent.vertices()
    assert near(sides[0].points[0], v[0]) and near(sides[0].points[-1], v[4])
    assert near(sides[1].points[0], v[4]) and near(sides[4].points[-1], v[0])
    for leaf, auras, name in zip(sides, chrom._piece_auras(), chroma.CHROMATISTES):
        c = rgb(JEWELS[name])
        assert near(stroke_rgb(leaf), c), name
        assert near(np.asarray(leaf.background_stroke_rgbas)[0, :3], c)  # its glow, its color
        for a in auras:
            assert near(stroke_rgb(a), c) and near(np.asarray(a.fill_rgbas)[0, 3], 0)
    fill = chrom[1][0]
    assert near(np.asarray(fill.fill_rgbas)[0], [*rgb(EDGE), 0.05]) and fill.stroke_width == 0
    eye = chrom[2][0]
    assert near(np.asarray(eye.fill_rgbas)[0, :3], [1, 1, 1])  # the eye stays white
    seg, lum, cols, _ = chrom._seen_arrays()
    assert seg.shape == (5, 2, 2) and near(cols[0], rgb(JEWELS["vermilion"]))
    chrom.restroke(st.Shot(st.STREET))  # restroke keeps the colors
    assert near(stroke_rgb(chrom._piece_leaves()[2]), rgb(JEWELS["emerald"]))
    assert near(chrom._piece_leaves()[2].stroke_width, st.Shot(st.STREET).sw(3.0))
    lite = chroma.painted(fg.make("square", lite=True))
    assert len(lite[0]) == 4  # one aura leaf per side
    for f in (fg.Woman(), fg.Priest()):
        try:
            chroma.painted(f)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{f.kind} was painted")


@check
def test_impostor_stripes() -> None:
    imp = fg.character("impostor", heading=NORTH)
    leaves = imp._piece_leaves()
    assert len(leaves) == 13 and len(imp._pieces) == 13
    v = imp.vertices()  # apex, base left, base right
    # clockwise from the apex: six stripes down the right side, the base, six up the left
    right = [leaf for leaf in leaves[:6]]
    assert near(right[0].points[0], v[0]) and near(right[5].points[-1], v[2])
    assert near(leaves[6].points[0], v[2]) and near(leaves[6].points[-1], v[1])
    assert near(stroke_rgb(leaves[6]), rgb(ABBOTT["somber_black"]))
    assert near(leaves[12].points[-1], v[0])
    lengths = [np.linalg.norm(x.points[-1] - x.points[0]) for x in right]
    assert near(lengths, lengths[0], 1e-9)


@check
def test_paint_in_place() -> None:
    sq = fg.make("square", heading=NORTH)
    tri = fg.make("tradesman", heading=EAST).move_to(p(2, 0))
    crowd = fg.Crowd([sq, tri])
    anim = chroma.paint(sq)
    assert anim.figure is sq and sq._pieces is not None
    # nothing shows yet: every side still EDGE
    assert all(near(stroke_rgb(x), rgb(EDGE)) for x in sq._piece_leaves())
    assert sq in crowd.members
    PURE.clear()
    play(crowd, steps=lambda s: s.play(anim, chroma.paint(tri, run_time=0.6)))
    assert PURE == [True], PURE
    for leaf, c in zip(sq._piece_leaves(), chroma.colors_for(fg.make("square"))):
        assert near(stroke_rgb(leaf), rgb(c))
    assert near(stroke_rgb(tri._piece_leaves()[0]), rgb(ABBOTT["red"]))
    # repainting with as many colors keeps the sides
    again = chroma.paint(sq, [JEWELS["violet"]] * 4)
    play(crowd, steps=lambda s: s.play(again))
    assert all(near(stroke_rgb(x), rgb(JEWELS["violet"])) for x in sq._piece_leaves())
    assert len(sq._piece_leaves()) == 4


@check
def test_spread() -> None:
    figs = [fg.make("square").move_to(p(x, 0)) for x in (0, 3, 6)]
    woman = fg.Woman().move_to(p(1.5, 0))
    priest = fg.Priest().move_to(p(4.5, 0))
    anim = chroma.spread([*figs, woman, priest], p(-1, 0), speed=6.0)
    assert len(anim.animations) == 3  # Women and Priests stay gray
    assert math.isclose(anim.run_time, 7 / 6 + 1.2, rel_tol=1e-9)
    PURE.clear()
    play(*figs, woman, priest, steps=lambda s: s.play(anim))
    assert PURE == [True]
    assert woman._pieces is None and priest._pieces is None
    assert all(f._pieces is not None for f in figs)


@check
def test_bill() -> None:
    w = fg.Woman(heading=EAST).move_to(p(1, 1))
    bw = chroma.bill(w)
    assert w._pieces is None and bw._pieces == [BILL["green"], BILL["red"]]
    back, front = bw._piece_leaves()
    assert near(back.points[0], w.back()) and near(front.points[-1], w.front())
    assert near(bw.front(), w.front()) and near(bw.back(), w.back())
    assert len(bw[0]) == 6 and all(x.gradient_frame is bw[3] for x in (back, front, *bw[0]))
    rows = np.asarray(front.stroke_rgbas)
    assert len(rows) == fg._STOPS and near(rows[-1, :3], rgb(BILL["red"]))
    seg, lum, cols, pts = bw._seen_arrays()
    assert seg.shape == (2, 2, 2) and near(cols[0], rgb(BILL["green"]))
    assert near(cols[1], rgb(BILL["red"])) and near(pts[0, 3:], rgb(BILL["red"]))
    pr = fg.Priest(heading=NORTH)
    bp = chroma.bill(pr)
    red, green = bp._piece_leaves()
    # red on the semicircle centered on his eye
    mid_red = red.points[len(red.points) // 2]
    assert mid_red[1] > 0.5 and near(np.linalg.norm(mid_red - bp.centroid()), 0.52, 1e-3)
    assert near(stroke_rgb(red), rgb(BILL["red"])) and near(stroke_rgb(green), rgb(BILL["green"]))
    assert bp.vertices().shape == (24, 3) and near(bp.eye_point(), pr.eye_point())
    try:
        chroma.bill(fg.make("square"))
    except ValueError:
        pass
    else:
        raise AssertionError("the Bill painted a Square")
    PURE.clear()
    play(bw, bp, steps=lambda s: s.play(bw.walk_to(p(3, 1), sway="tick"), bp.turn_by(0.5)))
    assert PURE == [True] and near(bw.centroid(), [3, 1, 0], 1e-6)


@check
def test_drain() -> None:
    for c in list(JEWELS.values()) + list(ABBOTT.values()):
        g = chroma.gray_like(c)
        r, gg, b = g.to_rgb()
        assert abs(r - gg) < 1e-3 and abs(gg - b) < 1e-3
        assert abs(chroma.oklab_lightness(g) - chroma.oklab_lightness(c)) < 2e-3
    assert abs(chroma.oklab_lightness(m.ManimColor("#FFFFFF")) - 1.0) < 1e-6
    top = chroma.painted(fg.make("hexagon")).move_to(p(0, 2))
    low = chroma.painted(fg.make("soldier")).move_to(p(0, -2))
    plain = fg.make("square").move_to(p(3, 0))
    anim = chroma.drain([top, low, plain], run_time=5.0)
    # recorded as the drain begins, not when it is made (what a zoom or the strip reads)
    assert plain._pieces is None and top._pieces == chroma.colors_for(fg.make("hexagon"))
    PURE.clear()
    sampled: dict[str, np.ndarray] = {}

    def steps(s: m.Scene) -> None:
        s.play(anim)

    play(top, low, plain, steps=steps)
    assert PURE == [True], PURE
    assert all(c == EDGE for c in top._pieces) and all(c == EDGE for c in low._pieces)
    for f in (top, low):
        for leaf in f._piece_leaves():
            assert near(stroke_rgb(leaf), rgb(EDGE)), stroke_rgb(leaf)
            assert near(np.asarray(leaf.background_stroke_rgbas)[0, :3], rgb(EDGE))
    # the front comes from the top: the upper figure's sides start first
    rates = [a.rate_func for a in anim.animations]
    starts = [next(t for t in np.linspace(0, 1, 1001) if r(t) > 0) for r in rates]
    n_top = len(top._piece_leaves()) * 3
    assert max(starts[:n_top]) < min(starts[n_top:]), (max(starts[:n_top]), min(starts[n_top:]))
    assert sampled == {}


@check
def test_painted_motion_and_shatter() -> None:
    chrom = fg.character("chromatistes", heading=NORTH)
    soldier = fg.make("soldier", heading=EAST).move_to(p(-3, 0))
    frags = chrom._fragment_paths(chrom.front())
    assert len(frags) == 10 and {c.to_hex() for _, c in frags} == {
        JEWELS[k].to_hex() for k in chroma.CHROMATISTES}
    PURE.clear()

    def steps(s: m.Scene) -> None:
        s.play(chrom.turn_to(EAST), chrom.speak())
        s.play(soldier.transfix(chrom))
        assert chrom not in s.mobjects

    play(chrom, soldier, steps=steps)
    assert PURE == [True, True], PURE


# ── library pass 2 ──────────────────────────────────────────────────────────────────────


def fill_of(t: m.Mobject) -> np.ndarray:
    return np.asarray(t.paint.fill, dtype=float)


def inside_polygon(q: np.ndarray, poly: np.ndarray) -> bool:
    x, y = float(q[0]), float(q[1])
    hit = False
    k = len(poly)
    for i in range(k):
        (x1, y1), (x2, y2) = poly[i][:2], poly[(i + 1) % k][:2]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


@check
def test_colors_past_six() -> None:
    J = [JEWELS[k] for k in ("vermilion", "cobalt", "emerald", "gold", "violet", "crimson")]
    assert chroma.colors_for(fg.make("polygon:7")) == J + [ABBOTT["orange"]]
    assert chroma.colors_for(fg.make("polygon:12")) == J + J
    assert chroma.colors_for(fg.make("polygon:13")) == J + J + [ABBOTT["orange"]]
    assert chroma.colors_for(fg.make("polygon:8")) == J + J[:2]
    assert chroma.colors_for(fg.make("hexagon")) == J
    for n in range(7, 40):
        cols = chroma.colors_for(fg.make(f"polygon:{n}"))
        assert len(cols) == n and all(cols[i] != cols[(i + 1) % n] for i in range(n)), n
    # kinds as figures.make names them, and the populace's own
    assert chroma.colors_for("polygon:12") == J + J
    assert chroma.colors_for("soldier") == chroma.colors_for(fg.make("soldier"))
    assert chroma.colors_for("convict") == chroma.colors_for("soldier")
    assert chroma.colors_for("specimen:4") == chroma.colors_for("soldier")
    assert chroma.colors_for("tradesman") == chroma.colors_for(fg.make("tradesman"))
    assert len(chroma.colors_for("noble_high")) == 24
    assert chroma.colors_for(fg.make("polygon:7", R=0.40)) == J + [ABBOTT["orange"]]  # Grandsons
    assert chroma.IMPOSTOR == tuple(J + J)
    for bad in ("woman", "priest", "girl", "nonsense"):
        try:
            chroma.colors_for(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


@check
def test_impostor_paint() -> None:
    """s10.011: a 4° specimen painted with a Dodecagon's twelve colors equals the character."""
    imp = fg.make("specimen:4", heading=NORTH).move_to(p(1.0, 0.5))
    ref = fg.character("impostor", heading=NORTH).move_to(p(1.0, 0.5))
    anim = chroma.paint(imp, colors=chroma.colors_for(fg.make("polygon:12")), run_time=2.4)
    assert len(imp._piece_leaves()) == 13 and math.isclose(anim.run_time, 2.4, rel_tol=1e-9)
    assert all(near(stroke_rgb(x), rgb(EDGE)) for x in imp._piece_leaves())  # nothing shows
    PURE.clear()
    play(imp, steps=lambda s: s.play(anim))
    assert PURE == [True], PURE
    assert [c.to_hex() for c in imp._pieces] == [c.to_hex() for c in ref._pieces]
    for a, b in zip(imp._piece_leaves(), ref._piece_leaves(), strict=True):
        assert near(a.points, b.points) and near(stroke_rgb(a), stroke_rgb(b))
    assert near(stroke_rgb(imp._piece_leaves()[6]), rgb(ABBOTT["somber_black"]))
    seg, lum, cols, _ = imp._seen_arrays()
    assert seg.shape == (13, 2, 2) and near(cols[0], rgb(JEWELS["vermilion"]))
    # seen broadside, one long side carries six of the twelve colors
    assert len({tuple(np.round(c, 4)) for c in cols[:6]}) == 6
    try:
        chroma.paint(fg.Woman())
    except ValueError:
        pass
    else:
        raise AssertionError("a Woman was painted side by side")


@check
def test_repaint_from_shown_colors() -> None:
    """Repainting a painted figure starts from the colors it shows (s10.029)."""
    tri = chroma.painted(fg.make("tradesman"))
    before = [stroke_rgb(x).copy() for x in tri._piece_leaves()]
    anim = chroma.paint(tri, colors=chroma.colors_for("soldier"))
    assert all(near(stroke_rgb(x), b) for x, b in zip(tri._piece_leaves(), before))
    play(tri, steps=lambda s: s.play(anim))
    assert near(stroke_rgb(tri._piece_leaves()[1]), rgb(ABBOTT["somber_black"]))


@check
def test_unpaint() -> None:
    chrom = fg.character("chromatistes", heading=NORTH)
    leaves = chrom._piece_leaves()
    colors = list(chrom._pieces)
    anim = chroma.unpaint(chrom, run_time=0.4)
    assert chrom._pieces == colors and anim.figure is chrom  # recorded as it begins
    assert math.isclose(anim.run_time, 0.4, rel_tol=1e-9)
    assert near(stroke_rgb(leaves[0]), rgb(colors[0]))  # unchanged until it plays
    PURE.clear()
    play(chrom, steps=lambda s: s.play(anim))
    assert PURE == [True], PURE
    assert all(c == EDGE for c in chrom._pieces)
    for leaf, auras in zip(leaves, chrom._piece_auras()):
        for x in (leaf, *auras):
            assert near(stroke_rgb(x), rgb(EDGE)) and near(
                np.asarray(x.background_stroke_rgbas)[0, :3], rgb(EDGE))
    assert near(np.asarray(chrom[2][0].fill_rgbas)[0, :3], [1, 1, 1])  # the eye stays white
    # the gray each side passes through has its own lightness (read as the tween begins)
    first = anim.animations[0]
    gray = first.keys[1](fg.character("chromatistes", heading=NORTH)._piece_leaves()[0].copy())
    g = stroke_rgb(gray)
    assert abs(g[0] - g[1]) < 1e-3 and abs(chroma.oklab_lightness(m.ManimColor(tuple(g)))
                                           - chroma.oklab_lightness(colors[0])) < 2e-3
    assert isinstance(chroma.unpaint(fg.make("square")), m.Wait)
    # s10.035: his colors go out, then the guard transfixes him
    victim = fg.character("chromatistes", heading=NORTH)
    guard = fg.make("police_low", heading=EAST).move_to(p(-2.5, 0))

    def steps(s: m.Scene) -> None:
        s.play(m.Succession(chroma.unpaint(victim, run_time=0.4), guard.transfix(victim)))
        assert victim not in s.mobjects

    play(victim, guard, steps=steps)


@check
def test_paint_bill() -> None:
    w = fg.Woman(length=1.0, heading=NORTH).move_to(p(-1, 0))
    front = chroma.paint_bill(w, half="front", run_time=1.0)
    assert w._painted_kind == "bill" and front.figure is w
    assert len(w._piece_leaves()) == 2 and len(w[0]) == 6
    assert w._pieces == [EDGE, EDGE]  # recorded as the half's tween begins
    assert near(w.front(), [-1, 0.5, 0]) and near(w.back(), [-1, -0.5, 0])
    assert all(len(np.asarray(x.stroke_rgbas)) == fg._STOPS for x in w._piece_leaves())
    PURE.clear()
    play(w, steps=lambda s: s.play(front))
    assert w._pieces == [EDGE, BILL["red"]]
    back_leaf, front_leaf = w._piece_leaves()
    assert near(np.asarray(front_leaf.stroke_rgbas)[-1, :3], rgb(BILL["red"]))
    assert near(np.asarray(back_leaf.stroke_rgbas)[0, :3], rgb(EDGE))
    rows = np.asarray(back_leaf.stroke_rgbas)
    assert rows[0, 3] < rows[-1, 3]  # her line still fades toward the back
    play(w, steps=lambda s: s.play(chroma.paint_bill(w, half="back")))
    assert PURE == [True, True], PURE
    assert near(np.asarray(back_leaf.stroke_rgbas)[0, :3], rgb(BILL["green"]))
    seg, lum, cols, pts = w._seen_arrays()
    assert near(cols[0], rgb(BILL["green"])) and near(cols[1], rgb(BILL["red"]))
    assert near(pts[0, 3:], rgb(BILL["red"]))  # her lustrous front point is red
    pr = fg.make("priest", R=1.6, heading=NORTH).move_to(p(-3.0, 0.6))  # the p. 44 figure
    anim = chroma.paint_bill(pr, run_time=1.2)
    red, green = pr._piece_leaves()
    mid = red.points[len(red.points) // 2]
    assert mid[1] > 2.1 and near(np.linalg.norm(mid - pr.centroid()), 1.6, 2e-3)
    PURE.clear()
    play(pr, steps=lambda s: s.play(anim))
    assert PURE == [True], PURE
    assert near(stroke_rgb(red), rgb(BILL["red"])) and near(stroke_rgb(green), rgb(BILL["green"]))
    assert near(pr.eye_point(), fg.make("priest", R=1.6, heading=NORTH).move_to(
        p(-3.0, 0.6)).eye_point())
    for bad, kw in ((fg.make("square"), {}), (fg.Woman(), {"half": "side"})):
        try:
            chroma.paint_bill(bad, **kw)
        except ValueError:
            pass
        else:
            raise AssertionError(kw)


@check
def test_bill_hypothetical() -> None:
    from flatland import sight

    w = fg.Woman(heading=EAST).move_to(p(0, 1))
    pr = fg.make("priest", heading=NORTH).move_to(p(2, 1))
    hw = chroma.bill(w, hypothetical=True)
    hp = chroma.bill(pr, hypothetical=True)
    assert w._pieces is None and pr._pieces is None  # the figures stay gray
    for halves, fig in ((hw, w), (hp, pr)):
        assert isinstance(halves, chroma.BillHalves) and len(halves) == 2
        assert near(stroke_rgb(halves.front_half), rgb(BILL["red"]))
        assert near(stroke_rgb(halves.back_half), rgb(BILL["green"]))
        assert near(np.asarray(halves.front_half.stroke_rgbas)[0, 3], 0.6)
        assert halves.front_half.z_index > fig[1].z_index
        assert sight.gather([halves]).segments.shape[0] == 0  # unseen by the strip
    edge_w = st.shot().sw(st.shot().level.woman)
    assert near(hw.front_half.stroke_width, edge_w)
    # the Woman's front half runs from her middle to her front, in dashes
    pts = hw.front_half.points
    assert len(pts) % 4 == 0 and len(pts) // 4 >= 3
    assert pts[:, 0].min() >= -1e-9 and pts[:, 0].max() <= 0.5 + 1e-9 and near(pts[:, 1], 1.0)
    # the Priest's red half is the semicircle centered on his eye
    q = hp.front_half.points
    assert q[:, 1].min() > 1.0 - 1e-6 and near(np.linalg.norm(q - pr.centroid(), axis=1), 0.52,
                                                2e-3)
    hw.restroke(st.Shot(st.STREET))
    assert near(hw.front_half.stroke_width, st.Shot(st.STREET).sw(3.0))
    play(w, pr, steps=lambda s: (s.play(m.Create(hw), m.Create(hp)),
                                 s.play(m.FadeOut(hw, hp))))


@check
def test_spread_speak() -> None:
    figs = [fg.make("square").move_to(p(x, 0)) for x in (0, 2, 4)]
    woman = fg.Woman().move_to(p(1, 1))
    quiet = chroma.spread(figs[:1], p(-1, 0))
    anim = chroma.spread([*figs, woman], p(-1, 0), speed=6.0, speak=True)
    assert len(anim.animations) == 3
    assert anim.run_time > quiet.run_time  # the rings outlast the paint
    PURE.clear()
    play(*figs, woman, steps=lambda s: s.play(anim))
    assert PURE == [True], PURE
    assert all(f._pieces is not None for f in figs) and woman._pieces is None


@check
def test_paint_building() -> None:
    from flatland import world

    st.set_shot(st.STREET)
    house = world.House(p(-306, 152), R=6.0)  # Chromatistes's house (s08 LR3)
    men_door = house.door("men").copy()
    roof_w, wall_w = float(house[0].stroke_width), float(house[1].stroke_width)
    anim = chroma.paint_building(house, [JEWELS[c] for c in chroma.CHROMATISTES])
    sides = house._chroma_sides
    assert len(sides) == 5 and anim.building is house
    v = house.vertices()  # N, W, SW, SE, E
    mids = [leaf.points.reshape(-1, 4, 3)[:, [0, 3]].reshape(-1, 3).mean(axis=0) for leaf in sides]
    # clockwise from the North vertex: N→E, E→SE, SE→SW, SW→W, W→N
    for mid, (a, b) in zip(mids, [(v[0], v[4]), (v[4], v[3]), (v[3], v[2]), (v[2], v[1]),
                                  (v[1], v[0])]):
        assert np.linalg.norm(mid[:2] - ((a + b) / 2)[:2]) < 0.8, (mid, a, b)
    # the west wall keeps the Men's door gap: two pieces, the gap between them
    west = sides[3].points.reshape(-1, 4, 3)
    assert len(west) == 2 and near(np.linalg.norm(west[0, 3] - west[1, 0]), 1.4, 1e-6) or \
        near(np.linalg.norm(west[1, 3] - west[0, 0]), 1.4, 1e-6)
    assert len(sides[1].points) // 4 == 2  # the east wall: the Women's door
    assert near(sides[0].stroke_width, roof_w) and near(sides[1].stroke_width, wall_w)
    assert all(s.z_index == st.Z.INANIMATE for s in sides)
    assert float(np.asarray(house[0].stroke_rgbas)[0, 3]) == 0.0  # the plain roof hides
    assert all(near(stroke_rgb(s), rgb(st.STONE)) for s in sides)  # nothing shows yet
    PURE.clear()
    play(house, steps=lambda s: s.play(anim))
    assert PURE == [True], PURE
    for leaf, name in zip(sides, chroma.CHROMATISTES):
        assert near(stroke_rgb(leaf), rgb(JEWELS[name]))
        assert float(leaf.background_stroke_width) == 0.0  # no glow: inanimate
    house.restroke(st.Shot(st.ROOM))
    assert near(sides[0].stroke_width, st.Shot(st.ROOM).sw(3.5))
    assert near(sides[2].stroke_width, st.Shot(st.ROOM).sw(2.0))
    assert near(stroke_rgb(sides[2]), rgb(JEWELS["emerald"]))
    assert near(house.door("men"), men_door) and len(house.copy()._chroma_sides) == 5
    # a second painting reuses the strokes
    again = chroma.paint_building(house, [JEWELS["crimson"]])
    assert house._chroma_sides is sides and len(again.animations) == 5
    play(house, steps=lambda s: s.play(again))
    assert all(near(stroke_rgb(x), rgb(JEWELS["crimson"])) for x in sides)
    try:
        chroma.paint_building(house, [JEWELS["gold"]] * 6)
    except ValueError:
        pass
    else:
        raise AssertionError("six colors on five sides")


@check
def test_drain_things() -> None:
    """s10.051: figures, painted houses, props, and a populace drain in one front."""
    from flatland import world

    st.set_shot(st.STREET)
    house = world.House(p(0, 8), R=3.5)
    paint_now = chroma.paint_building(house)
    play(house, steps=lambda s: s.play(paint_now))
    hexa = chroma.painted(fg.make("hexagon")).move_to(p(-3, 2))
    soldier = chroma.painted(fg.make("soldier")).move_to(p(3, -4))
    bw = chroma.bill(fg.Woman()).move_to(p(-5, -2))
    gray = fg.make("square").move_to(p(5, 0))
    pigment = st.polyline([p(-6, 5), p(-6, 5.4)], px=1.5, color=JEWELS["violet"])
    pop = chroma.Populace.from_points([[x, y] for x in (-6, 0, 6) for y in (-6, 0, 6)], "painted",
                                      kinds=["square", "woman", "soldier"] * 3)
    crowd = fg.Crowd([hexa, soldier, bw, gray])
    anim = chroma.drain([crowd, house, pigment, pop], run_time=5.0)
    assert hexa._pieces == chroma.colors_for("hexagon")  # recorded as the drain begins
    PURE.clear()
    play(crowd, house, pigment, pop, steps=lambda s: s.play(anim))
    assert PURE == [True], PURE
    assert all(c == EDGE for c in hexa._pieces) and house._chroma_colors == [st.STONE] * 5
    for f in (hexa, soldier, bw):
        assert all(near(np.asarray(x.stroke_rgbas)[-1, :3], rgb(EDGE)) for x in f._piece_leaves())
    assert gray._pieces is None
    assert all(near(stroke_rgb(x), rgb(st.STONE)) for x in house._chroma_sides)
    assert near(stroke_rgb(pigment), rgb(st.STONE))
    for t in pop._tribes.values():
        assert near(fill_of(t)[:, :3], np.tile(rgb(EDGE), (3, 1))) and near(fill_of(t)[:, 3], 0.7)
    # the front comes from the top: the house's roof drains before the soldier
    rates = {id(a.mobject): a.rate_func for a in anim.animations if hasattr(a, "rate_func")}

    def start(leaf: m.Mobject) -> float:
        r = rates[id(leaf)]
        return next(t for t in np.linspace(0, 1, 1001) if r(t) > 0)

    assert start(house._chroma_sides[0]) < start(soldier._piece_leaves()[0])


@check
def test_populace_streets() -> None:
    from flatland import world

    st.set_shot(st.TOWN)
    rect = (-380.0, 100.0, -230.0, 200.0)
    keep = fg.Crowd([fg.make("pentagon").move_to(p(-315, 162))])
    pop = chroma.Populace(rect, 700, seed=3, avoid=[keep])
    pts = np.concatenate([t.points for t in pop._tribes.values()])
    assert len(pts) == 700 and pop.count() == 700
    assert pts[:, 0].min() >= rect[0] and pts[:, 0].max() <= rect[2]
    assert pts[:, 1].min() >= rect[1] and pts[:, 1].max() <= rect[3]
    d = np.linalg.norm(pts[:, None, :2] - pts[None, :, :2], axis=2) + np.eye(len(pts)) * 9
    assert d.min() >= 0.6 - 1e-9, d.min()
    lots = world.TOWN.lots(rect)
    for q in pts:  # never in a house
        for c in lots:
            if abs(q[0] - c[0]) < 4 and abs(q[1] - c[1]) < 4:
                assert not inside_polygon(q, world._pentagon(3.5) + c), (q, c)
    assert not any(abs(q[0] + 315) < 2.5 and abs(q[1] - 162) < 2.5 for q in pts)  # avoided
    assert set(pop.kinds) <= set(chroma.POPULACE_MIX) and "woman" in pop.kinds
    for t in pop._tribes.values():
        assert near(fill_of(t)[:, :3], np.tile(rgb(EDGE), (len(t.points), 1)))
        assert near(fill_of(t)[:, 3], 0.7) and t.z_index == st.Z.FIGURE
        assert near(t.paint.stroke_width, st.Shot(st.TOWN).sw(2.5))
    pop.restroke(st.Shot(st.CITY))
    assert near(pop.tribe("woman").paint.stroke_width, st.Shot(st.CITY).sw(2.5))
    # its painted colors come from the class's scheme; Women and Priests never change
    sq = pop.tribe("square")
    scheme = {tuple(np.round(c.to_rgb(), 6)) for c in chroma.colors_for("square")}
    assert {tuple(np.round(r, 6)) for r in sq.paint_rgb} <= scheme
    assert not pop.tribe("woman").paints
    solds = pop.tribe("soldier").paint_rgb
    assert {tuple(np.round(r, 6)) for r in solds} <= {tuple(np.round(rgb(ABBOTT[k]), 6))
                                                       for k in ("orange", "purple",
                                                                 "somber_black")}
    pop.set_painted(True)
    assert near(fill_of(sq)[:, :3], sq.paint_rgb)
    lit = chroma.Populace(rect, 200, seed=3, painted=True)
    assert near(fill_of(lit.tribe("square"))[:, :3], lit.tribe("square").paint_rgb)
    assert near(fill_of(lit.tribe("woman"))[:, :3], np.tile(rgb(EDGE), (
        len(lit.tribe("woman").points), 1)))
    assert len(chroma.Populace((-5000, -5000, -4900, -4900), 50)._tribes) == 0  # off the map
    try:
        pop.tribe("dragon")
    except KeyError:
        pass
    else:
        raise AssertionError("an unknown class")


@check
def test_populace_from_points() -> None:
    pts = np.array([[0, 0], [1, 0], [2, 0], [3, 0]], dtype=float)
    gray = chroma.Populace.from_points(pts)
    assert gray.kinds == ["dot"] and near(fill_of(gray.tribe("dot"))[:, 3], 0.7)
    dots = chroma.Populace.from_points(pts, px=2.0, opacity=0.5)  # Crowd.dots's call
    assert near(fill_of(dots.tribe("dot"))[:, 3], 0.5)
    assert near(dots.tribe("dot").paint.stroke_width, st.shot().sw(2.0))
    one = chroma.Populace.from_points(pts, JEWELS["cobalt"])
    assert near(fill_of(one.tribe("dot"))[0, :3], rgb(JEWELS["cobalt"]))
    each = chroma.Populace.from_points(pts, [JEWELS["gold"], EDGE, "#FF0000", BILL["red"]])
    assert near(fill_of(each.tribe("dot"))[2, :3], [1, 0, 0])
    rows = chroma.Populace.from_points(pts, [[1, 0, 0, 0.2]] * 4)
    assert near(fill_of(rows.tribe("dot"))[:, 3], 0.2)
    kinds = ["woman", "pentagon", "pentagon", "priest"]
    lit = chroma.Populace.from_points(pts, "painted", kinds=kinds)
    assert lit.kinds == ["woman", "pentagon", "priest"]
    pent = lit.tribe("pentagon")
    assert near(pent.points, [[1, 0, 0], [2, 0, 0]]) and near(fill_of(pent)[:, :3], pent.paint_rgb)
    assert near(fill_of(lit.tribe("woman"))[:, :3], [rgb(EDGE)])
    assert lit.places() and lit.count("pentagon") == 2
    try:
        chroma.Populace.from_points(pts, kinds=["woman"])
    except ValueError:
        pass
    else:
        raise AssertionError("kinds must match points")


@check
def test_populace_assembly() -> None:
    hall = chroma.Populace.assembly(seed=1)
    assert hall.kinds == ["priest", "woman", "pentagon", "square", "tradesman", "workman",
                          "soldier", "convict"]
    for kind, r0, r1 in chroma.ASSEMBLY_ZONES:
        r = np.linalg.norm(hall.tribe(kind).points[:, :2], axis=1)
        assert r.min() >= r0 - 0.2 and r.max() <= r1 + 0.2, (kind, r.min(), r.max())
    conv = hall.tribe("convict").points
    r = np.linalg.norm(conv[:, :2], axis=1)
    assert r.min() >= 56 and r.max() <= 62
    assert (np.minimum(np.abs(conv[:, 0]), np.abs(conv[:, 1])) <= 3.0).all()  # in the doors
    assert near(fill_of(hall.tribe("pentagon"))[:, :3], hall.tribe("pentagon").paint_rgb)
    assert near(fill_of(hall.tribe("priest"))[:, :3], np.tile(rgb(EDGE), (
        len(hall.tribe("priest").points), 1)))
    s09 = chroma.Populace.assembly(women=False, convicts=False)
    assert "woman" not in s09.kinds and "convict" not in s09.kinds
    assert np.linalg.norm(s09.tribe("priest").points[:, :2], axis=1).max() <= 24.2
    assert 4000 < hall.count() < 9000


@check
def test_populace_front_release() -> None:
    st.set_shot(st.TOWN)
    pts = [[x, 0.0] for x in np.arange(0.0, 40.0, 2.0)]
    kinds = ["square", "pentagon", "woman", "noble_high"] * 5
    pop = chroma.Populace.from_points(pts, kinds=kinds)
    r = m.ValueTracker(0.0)
    assert pop.front(p(0, 0), r, delays={"pentagon": 18.0, "noble_high": 1e9}, ramp=1.0) is pop
    PURE.clear()

    def steps(s: m.Scene) -> None:
        s.add(r)
        s.play(r.animate(run_time=1.0).set_value(20.0), pop.pulse("woman", run_time=0.8))
        s.wait(0.1)

    play(pop, steps=steps)
    assert PURE[0] is False  # the front is an updater
    sq, pent = pop.tribe("square"), pop.tribe("pentagon")
    x = sq.points[:, 0]
    assert near(fill_of(sq)[x < 18.5, :3], sq.paint_rgb[x < 18.5])
    assert near(fill_of(sq)[x > 20.5, :3], np.tile(rgb(EDGE), ((x > 20.5).sum(), 1)))
    assert near(fill_of(pent)[:, :3], np.tile(rgb(EDGE), (5, 1)))  # held back by 18 u
    assert near(fill_of(pop.tribe("woman"))[:, :3], np.tile(rgb(EDGE), (5, 1)))
    assert near(fill_of(pop.tribe("woman"))[:, 3], 0.7)  # the pulse returned
    nobles = pop.tribe("noble_high")
    play(pop, steps=lambda s: (s.add(r), s.play(r.animate(run_time=1.0).set_value(500.0),
                                                pop.release("noble_high", run_time=1.0))))
    assert near(fill_of(nobles)[:, :3], nobles.paint_rgb)  # released within two generations
    assert near(fill_of(pent)[:, :3], pent.paint_rgb)
    pop.unfront()
    assert not any(t.updaters for t in pop._tribes.values())
    # a drain ends a front still running, so the drained dots stay gray
    again = chroma.Populace.from_points(pts, kinds=kinds)
    again.front(p(0, 0), m.ValueTracker(100.0))
    play(again, steps=lambda s: (s.wait(0.1), s.play(again.drain(run_time=2.0)), s.wait(0.2)))
    assert not any(t.updaters for t in again._tribes.values())
    for t in again._tribes.values():
        assert near(fill_of(t)[:, :3], np.tile(rgb(EDGE), (len(t.points), 1)), 1e-6), t.kind
    # without a front, release is a pure tween of the class's colors
    still = chroma.Populace.from_points(pts, kinds=kinds)
    PURE.clear()
    play(still, steps=lambda s: s.play(still.release("noble_high")))
    assert PURE == [True] and near(fill_of(still.tribe("noble_high"))[:, :3],
                                   still.tribe("noble_high").paint_rgb)


@check
def test_populace_color_tweens() -> None:
    st.set_shot(st.CITY)
    pop = chroma.Populace((-400.0, -100.0, -200.0, 100.0), 900, seed=5, painted=True)
    nobles = [k for k in pop.kinds if k != "woman" and k != "priest"]
    w = pop.tribe("woman")
    size0 = float(w.paint.stroke_width)
    log: list[float] = []
    spy = m.VectorizedPoint()
    spy.add_updater(lambda mob, dt: log.append(float(w.paint.stroke_width)))
    PURE.clear()
    play(pop, steps=lambda s: s.play(pop.pulse("woman", run_time=0.8)))
    assert PURE == [True] and near(fill_of(w)[:, 3], 0.7) and near(w.paint.stroke_width, size0)
    play(pop, spy, steps=lambda s: s.play(pop.pulse("woman", run_time=0.8)))
    assert max(log) > 1.3 * size0  # one pulse swells the dots
    PURE.clear()
    play(pop, steps=lambda s: s.play(pop.pulse("soldier", run_time=1.5)))  # applause: flickers
    assert PURE == [True] and near(fill_of(pop.tribe("soldier"))[:, 3], 0.7)
    play(pop, steps=lambda s: s.play(pop.dim_except({"woman", "priest"}, 0.35, run_time=1.5)))
    assert PURE == [True, True], PURE
    for k in nobles:
        assert near(fill_of(pop.tribe(k))[:, 3], 0.7 * 0.35), k
    assert near(fill_of(w)[:, 3], 0.7)
    play(pop, steps=lambda s: s.play(pop.drain(run_time=5.0)))
    assert PURE == [True, True, True], PURE
    for k in nobles:
        t = pop.tribe(k)
        assert near(fill_of(t)[:, :3], np.tile(rgb(EDGE), (len(t.points), 1)), 1e-6), k
        assert near(fill_of(t)[:, 3], 0.7 * 0.35)


@check
def test_populace_motion() -> None:
    st.set_shot(st.TOWN)
    pop = chroma.Populace((-360.0, -80.0, -240.0, 0.0), 600, seed=7, painted=True)
    home = {k: t.home.copy() for k, t in pop._tribes.items()}
    log: list[np.ndarray] = []
    spy = m.VectorizedPoint()
    spy.add_updater(lambda mob, dt: log.append(pop.tribe("woman").points.copy()))
    PURE.clear()
    play(pop, steps=lambda s: s.play(pop.mill(3.0, reach=2.0)))
    assert PURE == [True]
    moved = np.linalg.norm(pop.tribe("woman").points - home["woman"], axis=1)
    assert moved.max() <= 2.0 + 1e-6 and moved.mean() > 0.2
    play(pop, spy, steps=lambda s: s.play(pop.mill(2.0, kind="soldier", reach=1.0)))
    assert np.ptp([q[0, 0] for q in log]) < 1e-9  # the Women stood still
    play(pop, steps=lambda s: s.play(pop.freeze(run_time=1.0)))
    for k, t in pop._tribes.items():
        assert near(t.points, home[k]), k
    target = p(-300.0, -40.0)  # the Market Place
    total = pop.count()
    anim = pop.gather(target, fraction=0.3, run_time=2.5)
    PURE.clear()
    play(pop, steps=lambda s: s.play(anim))
    assert PURE == [True]
    allpts = np.concatenate([t.points for t in pop._tribes.values()])
    close = np.linalg.norm(allpts[:, :2] - target[:2], axis=1) < 0.6 * 0.56 * math.sqrt(
        0.3 * total) + 0.5
    assert abs(int(close.sum()) - round(0.3 * total)) <= 0.05 * total, (close.sum(), total)
    squads = pop.gather(p(-260, -20), fraction=0.5, kind="soldier", run_time=2.0, seed=2)
    play(pop, steps=lambda s: s.play(squads))
    s = pop.tribe("soldier")
    near_school = np.linalg.norm(s.points[:, :2] - np.array([-260, -20]), axis=1) < 3.0
    assert near_school.sum() >= 0.45 * len(s.points)


@check
def test_populace_assembly_sequence() -> None:
    """s10.018 to s10.044 on the Hall's populace: fill, mill, freeze, pulse, turn_away,
    seal_entrances, break_up; then decimate, sweep_out, hide, and show."""
    st.set_shot(220.0)
    hall = chroma.Populace.assembly(seed=2, spacing=1.6)
    seats = {k: t.home.copy() for k, t in hall._tribes.items()}
    assert hall.waiting() is hall
    for k, t in hall._tribes.items():
        r = np.linalg.norm(t.points[:, :2], axis=1)
        assert r.min() > 62.0, k  # outside the entrances
    PURE.clear()
    play(hall, steps=lambda s: s.play(hall.fill(run_time=6.0)))
    assert PURE == [True]
    for k in ("priest", "pentagon", "soldier"):
        assert near(hall.tribe(k).points, seats[k], 1e-6), k
    assert np.linalg.norm(hall.tribe("convict").points[:, :2], axis=1).min() > 62.0  # not yet
    play(hall, steps=lambda s: (s.play(hall.fill("convict", run_time=1.5)),
                                s.play(hall.fill("woman", run_time=2.0))))
    assert near(hall.tribe("woman").points, seats["woman"], 1e-6)
    assert near(hall.tribe("convict").points, seats["convict"], 1e-6)
    # s10.024a: three classes turn away in one line, each its own leaf
    PURE.clear()
    trio = m.AnimationGroup(hall.turn_away("tradesman"),
                            m.Succession(m.Wait(0.5), hall.turn_away("square")),
                            m.Succession(m.Wait(1.0), hall.turn_away("pentagon")))
    play(hall, steps=lambda s: s.play(trio))
    assert PURE == [True], PURE
    for k in ("tradesman", "square", "pentagon"):
        t = hall.tribe(k)
        dr = np.linalg.norm(t.points[:, :2], axis=1) - np.linalg.norm(seats[k][:, :2], axis=1)
        assert near(dr, 0.5, 1e-6) and near(fill_of(t)[:, 3], 0.7 * 0.6), k
    # s10.024b: murmurs, then the boiling stills (one leaf, taken over)
    play(hall, steps=lambda s: s.play(hall.mill(3.0, kind="soldier", reach=0.8),
                                      m.Succession(m.Wait(2.0), hall.freeze("soldier"))))
    assert near(hall.tribe("soldier").points, seats["soldier"], 1e-6)
    doors = np.array([[0.0, 62.0, 0.0], [62.0, 0.0, 0.0], [0.0, -62.0, 0.0], [-62.0, 0.0, 0.0]])
    play(hall, steps=lambda s: s.play(hall.seal_entrances(run_time=2.5, entrances=doors)))
    conv = hall.tribe("convict")
    assert conv.gain == 1.35 and near(conv.paint.stroke_width, st.shot().sw(2.5 * 1.35))
    q = conv.points
    assert (np.minimum(np.abs(q[:, 0]), np.abs(q[:, 1])) <= 3.0 + 1e-9).all()
    r = np.linalg.norm(q[:, :2], axis=1)
    assert r.min() >= 56.0 - 1e-6 and r.max() <= 62.0 + 1e-6
    soldiers = hall.tribe("soldier")
    n0 = hall.count("soldier")
    PURE.clear()
    play(hall, steps=lambda s: s.play(hall.break_up("soldier", fraction=0.1, run_time=3.0)))
    assert PURE == [True], PURE
    assert hall.count("soldier") == n0 - round(0.1 * n0)
    gone = ~soldiers.alive
    assert near(fill_of(soldiers)[gone, 3], 0.0) and near(fill_of(soldiers)[~gone, 3], 0.7)
    debris = hall._debris[0]
    seg = debris.points.reshape(-1, 4, 3)
    assert len(seg) == 2 * gone.sum()
    assert near(np.linalg.norm(seg[:, 3] - seg[:, 0], axis=1), 0.35, 1e-6)  # grown
    assert near(np.asarray(debris.stroke_rgbas)[0], [*rgb(st.STONE), 0.35])
    assert debris.z_index == st.Z.UNDER
    play(hall, steps=lambda s: s.play(hall.break_up("soldier", fraction=1.0, run_time=3.0)))
    assert hall.count("soldier") == 0 and near(fill_of(soldiers)[:, 3], 0.0)
    assert len(hall._debris) == 2
    hall.restroke(st.Shot(110.0))
    assert near(debris.stroke_width, st.Shot(110.0).sw(1.5))
    # decimate: every tenth Workman, in a regular pattern
    st.set_shot(220.0)
    wk = hall.tribe("workman")
    n_w = hall.count("workman")
    live = np.flatnonzero(wk.alive)
    q = wk.points[live]
    raster = live[np.lexsort((q[:, 0], np.floor(q[:, 1] / 4.0)))]
    play(hall, steps=lambda s: s.play(hall.decimate("workman", every=10, run_time=2.0)))
    assert hall.count("workman") == n_w - n_w // 10
    assert set(np.flatnonzero(~wk.alive)) == set(raster[9::10])  # every tenth, in rows
    assert near(fill_of(wk)[raster[9::10], 3], 0.0)
    # sweep_out: a share of the classes, west to east
    n_t = hall.count("tradesman")
    sw = hall.sweep_out({"tradesman", "square"}, fraction=0.4, run_time=4.0)
    assert hall.count("tradesman") == round(0.6 * n_t)  # known when the animation is made
    PURE.clear()
    play(hall, steps=lambda s: s.play(sw))
    assert PURE == [True] and abs(hall.count("tradesman") - round(0.6 * n_t)) <= 1
    # hide and show keep each dot's dimming and leave the dead out
    rect = (20.0, -10.0, 60.0, 10.0)
    sq = hall.tribe("square")
    before = fill_of(sq)[:, 3].copy()
    play(hall, steps=lambda s: s.play(hall.hide(rect)))
    x, y = sq.points[:, 0], sq.points[:, 1]
    box = (x >= 20) & (x <= 60) & (y >= -10) & (y <= 10)
    assert box.any() and near(fill_of(sq)[box, 3], 0.0) and near(fill_of(sq)[~box, 3],
                                                                 before[~box])
    assert hall.places(rect, kind="square")  # where lite figures stand in
    play(hall, steps=lambda s: s.play(hall.show(rect)))
    assert near(fill_of(sq)[:, 3], before)


@check
def test_populace_zoom_and_group() -> None:
    """A populace animation that starts during a zoom ends at the zoom's dot size; the
    populace fades, shifts, and copies as one mobject."""
    st.set_shot(st.TOWN)
    pop = chroma.Populace((-360.0, -80.0, -240.0, 0.0), 300, seed=9)
    wide = st.Shot(4 * st.TOWN)
    zoom = pop.animate(lambda x: x.restroke(wide), run_time=2.0)
    play(pop, steps=lambda s: s.play(zoom, m.Succession(m.Wait(1.0),
                                                        pop.pulse("woman", run_time=0.6))))
    for t in pop._tribes.values():
        assert near(t.paint.stroke_width, wide.sw(2.5)), (t.kind, t.paint.stroke_width)
    PURE.clear()
    dots = chroma.Populace.from_points([[0, 0], [1, 1]], opacity=0.5)
    play(steps=lambda s: (s.play(m.FadeIn(dots)),
                          s.play(dots.animate(run_time=0.5).shift(np.array([2.1, 0, 0])))))
    assert PURE == [True, True] and near(dots.tribe("dot").points[0], [2.1, 0, 0])
    assert near(fill_of(dots.tribe("dot"))[:, 3], 0.5)
    twin = pop.copy()
    assert twin.kinds == pop.kinds and twin.tribe("woman") is not pop.tribe("woman")
    assert near(twin.tribe("woman").points, pop.tribe("woman").points)
    from flatland import sight

    assert sight.gather([pop]).segments.shape[0] == 0  # the strip never sees dots


# ── verification pass (December 26): what is recorded when, zooms, motions ─────────────


def flat(build, width: float, center=(0.0, 0.0)):  # type: ignore[no-untyped-def]
    """Render a short FlatScene (no lines spoken) whose construct is `build(scene)`."""
    from flatland.scene import FlatScene

    class S(FlatScene):
        section = ""
        start_width = width
        start_center = center

        def construct(self) -> None:
            build(self)

    S().render()


def cue_group(*pairs):  # type: ignore[no-untyped-def]
    """One line's group: (start, animation) pairs, as FlatMixin._speak builds them."""
    return m.AnimationGroup(*(m.Succession(m.Wait(t), a) if t > 0 else a for t, a in pairs))


@check
def test_recorded_when_begun() -> None:
    """s09.022: the strip sees the Priest's halves when they are painted, not when the line is
    made; s10.035: a zoom earlier in the line keeps Chromatistes's colors until "transfixed",
    and his fragments are gray."""
    pr = fg.make("priest", R=1.6, heading=NORTH).move_to(p(-3.0, 0.6))
    seen: list[tuple[float, bool, bool]] = []
    red, green = rgb(BILL["red"]), rgb(BILL["green"])

    def demo(s: m.Scene) -> None:
        def watch(mob: m.Mobject, dt: float) -> None:
            cols = pr._seen_arrays()[2]
            seen.append((float(s.time), bool(np.any(np.all(np.isclose(cols, red), axis=1))),
                         bool(np.any(np.all(np.isclose(cols, green), axis=1)))))

        spy = m.VectorizedPoint()
        spy.add_updater(watch)
        s.add(spy)
        s.play(cue_group((0.0, pr.appear()), (2.0, chroma.paint_bill(pr, half="front")),
                         (4.0, chroma.paint_bill(pr, half="back"))))

    flat(demo, st.ROOM, (-0.6, 0.6))
    assert not any(r or g for t, r, g in seen if t < 1.95), "the strip saw the Bill early"
    assert any(r and not g for t, r, g in seen if 2.05 < t < 3.95)
    assert seen[-1][1] and seen[-1][2]

    st.set_shot(28.0)
    chrom = fg.character("chromatistes", heading=NORTH).move_to(p(2.0, 0))
    guard = fg.make("police_low").move_to(p(0.85, -1.15))
    for f in (chrom, guard):
        f.restroke(st.Shot(28.0))
    side: list[tuple[float, np.ndarray]] = []
    shards: list[list[str]] = []
    real = fg._Shards.begin if hasattr(fg, "_Shards") else None

    def spying(self):  # type: ignore[no-untyped-def]
        real(self)
        shards.append([c.to_hex() for c in chrom._pieces])

    if real is not None:
        fg._Shards.begin = spying

    def signal(s: m.Scene) -> None:
        s.add(chrom, guard)
        s.play(guard.face(chrom))
        leaf = chrom._piece_leaves()[0]
        spy = m.VectorizedPoint()
        t0 = float(s.time)
        spy.add_updater(lambda mob, dt: side.append((float(s.time) - t0, stroke_rgb(leaf).copy())))
        s.add(spy)
        s.play(cue_group((1.52, s.zoom(st.ROOM, p(1.0, 0.6), run_time=3.0)),
                         (6.59, m.Succession(chroma.unpaint(chrom, run_time=0.4),
                                             guard.transfix(chrom)))))

    try:
        flat(signal, 28.0, (1.0, 1.0))
    finally:
        if real is not None:
            fg._Shards.begin = real
    early = [c for t, c in side if t < 6.55]
    assert all(near(c, rgb(JEWELS["vermilion"]), 2e-3) for c in early), "colors went out early"
    assert near(side[-1][1], rgb(EDGE), 2e-3) or not side
    if shards:  # figures makes the fragments as they appear: from the gray figure
        assert all(h == EDGE.to_hex() for h in shards[0]), shards


@check
def test_paint_with_motion() -> None:
    """The tweens of one paint begin together: a walk begun with them composes with every
    side; one begun during the paint leaves the figure whole and painted."""
    for start in (0.0, 0.3):
        sq = fg.make("square", heading=EAST)
        play(sq, steps=lambda s, sq=sq, start=start: s.play(cue_group(
            (0.0, chroma.paint(sq)), (start, sq.walk_to(p(3, 0))))))
        body = np.concatenate([x.points for x in sq._piece_leaves()])
        assert near(sq.centroid(), [3, 0, 0], 1e-3), start
        assert near(body.mean(axis=0)[:2], sq.centroid()[:2], 1e-6), f"torn apart ({start})"
        for leaf, auras in zip(sq._piece_leaves(), sq._piece_auras()):
            for x in auras:
                assert near(x.points, leaf.points, 1e-6)
        assert all(near(stroke_rgb(x), rgb(c), 2e-3) for x, c in zip(sq._piece_leaves(),
                                                                      sq._pieces))


@check
def test_tints_and_zoom_widths() -> None:
    """A chroma tween begun during a zoom holds its sides' width while both run; the figure
    is repainted from its look when nothing drives it any more, so its strokes end the play
    at the zoom's widths (also when the tween ends first), with no updater left over."""
    from flatland.scene import FlatScene  # noqa: F401  (FlatScene is used through flat())

    cases = (("paint", lambda f: chroma.paint(f, run_time=0.6), lambda: fg.make("square")),
             ("repaint", lambda f: chroma.paint(f, [JEWELS["violet"]] * 4),
              lambda: chroma.painted(fg.make("square"))),
             ("unpaint", lambda f: chroma.unpaint(f), lambda: fg.character("chromatistes")),
             ("drain", lambda f: chroma.drain([f], run_time=3.0),
              lambda: chroma.painted(fg.make("hexagon"))),
             ("paint_bill", lambda f: chroma.paint_bill(f), lambda: fg.Woman(heading=NORTH)))
    for name, make, build in cases:
        st.set_shot(10.0)
        fig = build()
        fig.restroke(st.Shot(10.0))
        out: dict[str, object] = {}

        def steps(s: m.Scene, fig=fig, make=make, out=out) -> None:  # type: ignore[no-untyped-def]
            s.add(fig)
            s.play(cue_group((0.0, s.zoom(20.0, run_time=2.0)), (0.5, make(fig))))
            out["updaters"] = len(fig.updaters)
            PURE.clear()
            s.play(fig.turn_by(0.3))
            out["pure"] = list(PURE)

        flat(steps, 10.0)
        want = fig.copy().restroke(st.Shot(20.0))
        for a, b in zip(fig.family_members_with_points(), want.family_members_with_points(),
                        strict=True):
            assert math.isclose(float(a.stroke_width), float(b.stroke_width), rel_tol=1e-6), name
        assert out["updaters"] == 0 and out["pure"] == [True], (name, out)


@check
def test_populace_zoom_any_order() -> None:
    """A populace animation begun with a zoom, listed before or after it, or begun while it
    runs: the dots stay about px pixels across, with no jump, and end at the zoom's size."""
    from flatland.scene import FlatScene  # noqa: F401

    cases = (
        ("zoom, pulse", lambda s, h: [(0.0, s.zoom(55.0, run_time=4.0)),
                                      (0.0, h.pulse("soldier", run_time=1.5))], 0.01),
        ("pulse, zoom", lambda s, h: [(0.0, h.pulse("soldier", run_time=1.5)),
                                      (0.0, s.zoom(55.0, run_time=4.0))], 0.01),
        ("mill during", lambda s, h: [(0.0, s.zoom(55.0, run_time=4.0)),
                                      (2.75, h.mill(4.5, kind="soldier", reach=1.0))], 0.4),
        ("turn_away during", lambda s, h: [(0.0, s.zoom(55.0, run_time=4.0)),
                                           (2.0, h.turn_away("soldier"))], 0.6),
    )
    for name, pairs, slack in cases:
        st.set_shot(220.0)
        hall = chroma.Populace.assembly(seed=2, spacing=2.4)
        hall.restroke(st.Shot(220.0))
        log: list[float] = []

        def steps(s: m.Scene, hall=hall, pairs=pairs, log=log) -> None:  # type: ignore[no-untyped-def]
            s.add(hall)
            spy = m.VectorizedPoint()
            spy.add_updater(lambda mob, dt: log.append(
                float(hall.tribe("soldier").paint.stroke_width) / st.Shot(s._frame_width()).sw(1.0)))
            s.add(spy)
            s.play(cue_group(*pairs(s, hall)))
            s.wait(0.1)

        flat(steps, 220.0)
        px = np.array(log)
        assert abs(px[-1] - 2.5) < 1e-6, (name, px[-1])
        assert np.abs(px - 2.5).max() < slack, (name, px.min(), px.max())
        assert np.abs(np.diff(px)).max() < 0.15, (name, np.abs(np.diff(px)).max())


@check
def test_mill_eases_out_and_run_time_zero() -> None:
    st.set_shot(st.TOWN)
    pop = chroma.Populace((-360.0, -80.0, -240.0, 0.0), 300, seed=4)
    log: list[np.ndarray] = []
    spy = m.VectorizedPoint()
    spy.add_updater(lambda mob, dt: log.append(pop.tribe("woman").points.copy()))
    play(pop, spy, steps=lambda s: s.play(pop.mill(3.0, reach=2.0)))
    speed = [float(np.linalg.norm(b - a, axis=1).max()) * 30 for a, b in zip(log, log[1:])]
    assert max(speed) > 0.3 and speed[-1] < 0.1 * max(speed), (max(speed), speed[-3:])
    # run_time 0: at once, no division by zero
    hexa = chroma.painted(fg.make("hexagon"))
    dots = chroma.Populace.from_points([[0, 0], [1, 0]], "painted", kinds=["square", "soldier"])
    play(hexa, dots, steps=lambda s: s.play(chroma.drain([hexa, dots], run_time=0)))
    assert all(near(stroke_rgb(x), rgb(EDGE)) for x in hexa._piece_leaves())
    for t in dots._tribes.values():
        f = fill_of(t)
        assert np.isfinite(f).all() and near(f[:, :3], np.tile(rgb(EDGE), (len(f), 1)))


if __name__ == "__main__":
    failed = [r for r in RESULTS if not r[1]]
    for name, ok, err in RESULTS:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
        if not ok:
            print(err)
    print(f"test_chroma: {len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    sys.exit(1 if failed else 0)
