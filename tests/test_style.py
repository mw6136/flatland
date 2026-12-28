"""Tests for flatland/style.py (bible § 1, § 7, § 11.2). Run: python tests/test_style.py"""

from __future__ import annotations

import math
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import manimgx as m  # noqa: E402
import numpy as np  # noqa: E402

from flatland import style as st  # noqa: E402

m.config.frame_rate = 30
m.config.simulation_rate = 30

RESULTS: list[tuple[str, bool, str]] = []


def check(fn):
    """Run one test, record its result."""
    try:
        fn()
        RESULTS.append((fn.__name__, True, ""))
    except Exception:  # noqa: BLE001
        RESULTS.append((fn.__name__, False, traceback.format_exc()))
    return fn


def close(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) <= tol


@check
def test_palette() -> None:
    expect = {"GROUND": "#0D0C0B", "LIFT": "#151311", "EDGE": "#F2E8D5", "EYE": "#FFFFFF",
              "STONE": "#8A8479", "GOLD": "#F3C969", "PEARL": "#C9D8E8", "FOG": "#8A8479",
              "LINE_VOID": "#050404", "POINT_VOID": "#000000", "SPACE_VOID": "#06080D"}
    for name, hx in expect.items():
        c = getattr(st, name)
        assert isinstance(c, m.ManimColor), name
        assert c.to_hex().upper() == hx, (name, c.to_hex())
    assert set(st.JEWELS) == {"vermilion", "cobalt", "emerald", "gold", "violet", "crimson"}
    assert set(st.ABBOTT) == {"orange", "purple", "somber_black", "red", "white", "blue", "mauve",
                              "ultramarine", "gamboge", "burnt_umber", "vermilion"}
    assert st.JEWELS["cobalt"].to_hex().upper() == "#3A6FD8"
    assert st.ABBOTT["somber_black"].to_hex().upper() == "#2E2924"
    assert set(st.BILL) == {"red", "green"}
    assert set(st.SPACE) == {"key", "fill", "ambient", "pearl", "card", "tesseract", "ceramic"}
    assert isinstance(st.SPACE["ceramic"], tuple) and len(st.SPACE["ceramic"]) == 4


@check
def test_shots_and_levels() -> None:
    assert (st.CITY, st.TOWN, st.STREET, st.HOUSE, st.ROOM, st.CLOSE, st.DETAIL, st.LINE,
            st.POINT) == (1200, 160, 30, 22, 14.222, 4.8, 1.6, 6.4, 4.0)
    s = st.Shot(st.ROOM)
    assert close(s.height, 14.222 * 9 / 16)
    assert close(s.upx, s.height / 1080)
    assert close(s.sw(3.0), 3.0 * s.height / 10.8)
    assert close(s.fs(36), 36 * s.height / 8)
    assert close(s.u(1080), s.height)
    names = {w: st.Shot(w).level.name for w in (1200, 160, 30, 22, 14.222, 4.8, 1.6, 6.4, 4.0)}
    assert names == {1200: "city", 160: "town", 30: "street", 22: "house", 14.222: "room",
                     4.8: "close", 1.6: "detail", 6.4: "close", 4.0: "close"}, names
    assert [lv.name for lv in st.LEVELS] == ["city", "town", "street", "house", "room", "close",
                                            "detail"]
    town = st.Shot(st.TOWN).level
    assert town.lite and not town.eyes and town.glow_scale == 0.5 and town.edge == 1.6
    city = st.Shot(st.CITY).level
    assert city.glow_scale == 0 and not city.eyes and city.partition == 0
    close_ = st.Shot(st.CLOSE).level
    assert (close_.edge, close_.iso, close_.woman, close_.wall, close_.roof, close_.partition,
            close_.glow_scale) == (3.5, 2.6, 3.5, 2.4, 4.0, 1.8, 1.2)
    detail = st.Shot(st.DETAIL).level
    assert (detail.edge, detail.glow_scale) == (4.0, 1.5)
    # a stroke keeps its width on screen: px on the master whatever the frame width
    for w in (st.STREET, st.ROOM, st.CLOSE):
        sh = st.Shot(w)
        assert close(sh.sw(3.0) / 100 / sh.height * 1080, 3.0)


@check
def test_current_shot() -> None:
    before = st.shot()
    try:
        assert st.set_shot(st.STREET) == st.Shot(st.STREET)
        assert st.shot().width == st.STREET
        try:
            st.set_shot(0)
        except ValueError:
            pass
        else:
            raise AssertionError("a zero width was accepted")
    finally:
        st.set_shot(before.width)


@check
def test_glow_layers() -> None:
    room = st.Shot(st.ROOM)
    layers = st.glow_layers(shot=room)
    assert [round(a, 3) for _, a in layers] == [0.05, 0.08, 0.085, 0.08, 0.08]
    assert [round(w / room.sw(1), 6) for w, _ in layers] == [21, 15, 11, 8, 5]
    gold = st.glow_layers("gold", shot=room)
    assert [round(a, 4) for _, a in gold] == [0.07, 0.112, 0.119, 0.112, 0.112]
    pearl = st.glow_layers("pearl", shot=room)
    assert close(pearl[0][0], room.sw(21 * 1.25)) and close(pearl[0][1], 0.06)
    iso = st.glow_layers("iso", shot=room)
    assert close(iso[1][0], room.sw(15 * 0.7))
    lite = st.glow_layers(lite=True, shot=room)
    assert [(round(w / room.sw(1), 6), a) for w, a in lite] == [(14, 0.06), (6, 0.12)]
    close_ = st.Shot(st.CLOSE)
    assert close(st.glow_layers(shot=close_)[0][0], close_.sw(21 * 1.2))
    detail = st.Shot(st.DETAIL)
    assert close(st.glow_layers(shot=detail)[0][0], detail.sw(21 * 1.5))
    town = st.Shot(st.TOWN)
    tl = st.glow_layers(shot=town)
    assert len(tl) == 2 and close(tl[0][0], town.sw(14 * 0.5)), tl
    assert st.glow_layers(shot=st.Shot(st.CITY)) == []


@check
def test_glow_bands() -> None:
    bands = st.glow_layers(shot=st.Shot(st.ROOM))
    inner, pairs = st.glow_bands(bands, 2)
    assert inner == bands[4]
    assert pairs == [(bands[0], bands[1]), (bands[2], bands[3])]
    inner, pairs = st.glow_bands(bands[:2], 2)
    assert inner == bands[1] and pairs[0] == (bands[0], (0.0, 0.0)) and pairs[1] == (
        (0.0, 0.0), (0.0, 0.0))
    inner, pairs = st.glow_bands([], 1)
    assert inner == (0.0, 0.0) and pairs == [((0.0, 0.0), (0.0, 0.0))]
    try:
        st.glow_bands(bands, 1)
    except ValueError:
        pass
    else:
        raise AssertionError("five bands fit one aura leaf")


@check
def test_z() -> None:
    assert (st.Z.GROUND, st.Z.MAP, st.Z.INANIMATE, st.Z.RAIN, st.Z.UNDER, st.Z.FIGURE,
            st.Z.HERO, st.Z.OVER, st.Z.FOG, st.Z.STRIP_BACK, st.Z.STRIP, st.Z.HUD, st.Z.DAGGER,
            st.Z.CARD) == (-100, -30, -20, -15, -10, 0, 2, 5, 8, 20, 21, 22, 23, 30)


@check
def test_text() -> None:
    room = st.Shot(st.ROOM)
    t = st.text("Of the Universal Color Bill", 76, italic=True, color=st.EDGE, shot=room)
    assert isinstance(t, m.Typst)
    assert len(t.family_members_with_points()) == len("OfTheUniversalColorBill")
    # the floors of bible § 7.2
    for s, size in (("lowercase", 35), ("CAPS", 29), ("small caps", 29)):
        try:
            st.text(s, size, smallcaps=s == "small caps")
        except ValueError:
            pass
        else:
            raise AssertionError(f"{s!r} at {size} passed the floor")
    st.text("CAPS", 30)
    st.text("Part I · This World", 30, smallcaps=True, tracking=0.25)
    # markup prints literally: every character a glyph
    raw = "#a *b* _c_ $d$ [e] <f> @g \\h `i` ~j"
    lit = st.text(raw, 36)
    assert len(lit.family_members_with_points()) == len(raw.replace(" ", "")), len(
        lit.family_members_with_points())
    assert len(st.text("1. Every house", 40).family_members_with_points()) == len("1.Everyhouse")
    assert len(st.text("- a", 36).family_members_with_points()) == 2
    two = st.text("upper line\nsecond", 36, shot=room)  # (no ligatures: "fi" is one glyph)
    assert len(two.family_members_with_points()) == len("upperlinesecond")
    assert two.height > 2.0 * st.text("upper line", 36, shot=room).height
    # sized for the shot: the same size on screen at any frame width
    h_room = st.text("Hello", 40, shot=room).height / room.height
    street = st.Shot(st.STREET)
    h_street = st.text("Hello", 40, shot=street).height / street.height
    assert close(h_room, h_street, 1e-6)
    # a Typst capital is 0.0071 u per point on an 8-unit frame
    cap = st.text("H", 100, shot=st.Shot(8 * 16 / 9)).height
    assert 0.65 < cap < 0.75, cap


@check
def test_text_lines() -> None:
    room = st.Shot(st.ROOM)
    rows = st.text_lines(["Hag upper", "x", "", "THE Third line"], 36, align="left", shot=room)
    assert isinstance(rows, m.VGroup) and len(rows) == 4
    assert [len(r) for r in rows] == [8, 1, 0, 12]
    em = room.fs(36) / 96
    bottom = [rows[0][0].boundary_box()[0][1], rows[1][0].boundary_box()[0][1],
              rows[3][0].boundary_box()[0][1]]
    assert abs((bottom[0] - bottom[1]) - st.LEADING * em) < 0.02 * em, bottom
    assert abs((bottom[1] - bottom[2]) - 2 * st.LEADING * em) < 0.02 * em, bottom
    left = [r.boundary_box()[0][0] for r in rows if len(r)]
    assert max(left) - min(left) < 0.05, left
    centered = st.text_lines(["short", "a much longer line"], 36, shot=room)
    mids = [(r.boundary_box()[0][0] + r.boundary_box()[1][0]) / 2 for r in centered]
    assert abs(mids[0] - mids[1]) < 0.02, mids
    try:
        st.text_lines(["x"], 36, align="justify")
    except ValueError:
        pass
    else:
        raise AssertionError("a bad alignment passed")


@check
def test_paths() -> None:
    room, street, close_ = st.Shot(st.ROOM), st.Shot(st.STREET), st.Shot(st.CLOSE)
    pl = st.polyline([st.p(0, 0), st.p(1, 0), (1.0, 1.0)], px=2.0, shot=room)
    assert isinstance(pl, m.VMobject) and pl.get_num_curves() == 2
    assert close(pl.stroke_width, room.sw(2.0))
    assert pl.restroke(street) is pl and close(pl.stroke_width, street.sw(2.0))
    assert pl.stroke_color.to_hex().upper() == st.STONE.to_hex().upper()
    d = st.dashed(st.p(0, 0), st.p(6, 0), shot=room)
    assert close(d.stroke_width, room.sw(1.5))
    period, duty, _ = d.paint.dash
    n = round(1 / period)
    assert abs(n - math.ceil(6 / room.u(12))) <= 1, (n, 6 / room.u(12))
    assert abs(duty - 0.5) < 0.02
    d.restroke(close_)
    n2 = round(1 / d.paint.dash[0])
    assert abs(n2 - math.ceil(6 / close_.u(12))) <= 1 and close(d.stroke_width, close_.sw(1.5))
    q = st.p(1, 2)
    assert q.shape == (3,) and q.dtype == float and tuple(q) == (1.0, 2.0, 0.0)


@check
def test_rich() -> None:
    line = st.rich(["Edwin A. Abbott, ", st.Run("Flatland", italic=True), st.Run(" part ii", smallcaps=True)],
                   40, color=st.EDGE, shot=st.Shot(st.ROOM))
    assert isinstance(line, m.Typst) and len(line.family_members_with_points()) > 10
    assert st.escape("#a") == "\\#a" and st.styled("x", italic=True).startswith("#text(")
    assert st.preamble().startswith("#set text(font:")
    try:
        st.rich(["tiny"], 20)
    except ValueError:
        pass
    else:
        raise AssertionError("rich ignored the size floor")


def _outlines(mob: m.Mobject) -> list[np.ndarray]:
    """Each glyph's outline points, relative to its own lower left corner."""
    out = []
    for g in mob.family_members_with_points():
        pts = np.asarray(g.points, float)
        out.append(pts - pts.min(axis=0))
    return out


def _same_glyph(a: np.ndarray, b: np.ndarray) -> bool:
    return a.shape == b.shape and bool(np.allclose(a, b, atol=1e-9))


@check
def test_apostrophe() -> None:
    """docs/library_requests.md #73: a straight apostrophe between letters is set as the book's
    ’, in the markup (escape) and in the glyphs (text, text_lines, rich)."""
    assert st.escape("the Square's view") == "the Square\u2019s view"
    assert st.escape("the 1880's") == "the 1880\u2019s"
    assert st.escape("'tis") == "'tis" and st.escape("Squares' houses") == "Squares' houses"
    room = st.Shot(st.ROOM)
    straight = _outlines(st.text("the Square's view", 52, shot=room))
    curly = _outlines(st.text("the Square\u2019s view", 52, shot=room))
    assert len(straight) == len(curly) and all(_same_glyph(a, b) for a, b in zip(straight, curly))
    left = _outlines(st.text("\u2018", 52, shot=room))[0]
    right = _outlines(st.text("\u2019", 52, shot=room))[0]
    assert not _same_glyph(left, right), "’ and ‘ are distinct glyphs"
    rows = st.text_lines(["the Square's view"], 52, shot=room)
    assert all(_same_glyph(a, b) for a, b in zip(_outlines(rows[0]), curly))
    rich = st.rich(["the Square's ", st.Run("view", italic=True)], 52, shot=room)
    assert _same_glyph(_outlines(rich)[9], curly[9]), "rich sets ’ too"


@check
def test_superscripts() -> None:
    """docs/library_requests.md #72: New Computer Modern has ² and ³ (no font fallback: the
    same outlines with Typst's fallback off), set smaller than a figure and raised."""
    room = st.Shot(st.ROOM)

    def typeset(s: str, fallback: bool) -> m.Typst:
        pre = st.preamble()
        if not fallback:
            pre = pre.replace(f'font: "{st.FONT}",', f'font: "{st.FONT}", fallback: false,')
            assert "fallback: false" in pre
        return m.Typst(st.escape(s), font_size=room.fs(52), typst_preamble=pre,
                       fill_color=st.EDGE, stroke_width=0)

    for s in ("3\u00b2 = 9", "3\u00b3", "x\u00b2 + y\u00b2"):
        a, b = _outlines(typeset(s, True)), _outlines(typeset(s, False))
        assert len(a) == len(b) and all(_same_glyph(x, y) for x, y in zip(a, b)), s
    three, sup = st.text("3\u00b2", 52, shot=room).family_members_with_points()
    assert 0.5 < sup.height / three.height < 0.7, (sup.height, three.height)
    assert sup.get_bottom()[1] > three.get_bottom()[1] + 0.3 * three.height, "raised"
    cube = st.text("3\u00b3", 52, shot=room).family_members_with_points()
    assert len(cube) == 2 and cube[1].height < 0.7 * cube[0].height


@check
def test_hard() -> None:
    """HARD, the step rate function of a cut on a word (script/s14.md LR16)."""
    assert st.HARD(0.0) == 0.0 and st.HARD(1e-9) == 1.0 and st.HARD(0.5) == 1.0 and st.HARD(1.0) == 1.0

    log: dict[str, float] = {}

    class S(m.Scene):
        def construct(self) -> None:
            sq = m.Square().set_fill(opacity=1.0)
            self.add(sq)
            seen: list[float] = []
            self.add_updater(lambda dt: seen.append(float(sq.fill_opacity)))
            self.play(sq.animate(rate_func=st.HARD, run_time=1.0).set_fill(opacity=0.0))
            log["first"], log["second"], log["after"] = seen[0], seen[1], float(sq.fill_opacity)

    S().render()
    # the window's first instant still shows the old state; every frame after it the new
    assert log["first"] == 1.0 and log["second"] == 0.0 and log["after"] == 0.0, log


@check
def test_render() -> None:
    class S(m.Scene):
        def construct(self) -> None:
            st.set_shot(st.ROOM)
            pl = st.polyline([st.p(-3, 0), st.p(3, 0)], px=2.0)
            d = st.dashed(st.p(-3, -1), st.p(3, -1))
            t = st.text("Section four", 46, color=st.EDGE).shift(st.p(0, 1.5))
            rows = st.text_lines(["one", "two"], 40)
            self.add(pl, d, t, rows)
            self.play(pl.animate(lambda x: x.restroke(st.Shot(st.STREET))), m.FadeIn(t),
                      run_time=1.0)
            self.wait(1.0)
            assert close(pl.stroke_width, st.Shot(st.STREET).sw(2.0))

    film = S().render()
    assert film.frame_count == 61, film.frame_count


if __name__ == "__main__":
    st.set_shot(st.ROOM)
    failed = [r for r in RESULTS if not r[1]]
    for name, ok, err in RESULTS:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
        if not ok:
            print(err)
    print(f"test_style: {len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    sys.exit(1 if failed else 0)
