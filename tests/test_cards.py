"""Tests of flatland.cards: the section and Part cards, the front matter's pages, quotations,
official text, registers, labels, the dagger, the tailpiece, the credits, the sheet, and its turn.

Run: python tests/test_cards.py   (plain asserts; prints a summary, exits 1 on a failure)

Each object is built and measured (positions of the capitals' middles, rules, measures,
alignments, reading order); short scenes render with `Scene().render()` and no output path, and
two draw a few small frames to check that what should show does show (a card fading in from an
opacity of nothing would be invisible).
"""

from __future__ import annotations

import sys
import time
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import manimgx as m  # noqa: E402

from flatland import cards  # noqa: E402
from flatland import lines as lines_mod  # noqa: E402
from flatland import music  # noqa: E402
from flatland import style as st  # noqa: E402
from flatland.cards import CAP, MEASURE, SCREEN  # noqa: E402

music.MISSING = "silent"
m.config.frame_rate = 30
m.config.simulation_rate = 30
RESULTS: list[tuple[str, bool, str]] = []


def test(fn):
    t0 = time.perf_counter()
    try:
        fn()
        RESULTS.append((fn.__name__, True, f"{time.perf_counter() - t0:.2f} s"))
    except Exception:  # noqa: BLE001
        RESULTS.append((fn.__name__, False, traceback.format_exc(limit=6)))
    return fn


def baseline(mob) -> float:
    return cards._baseline(mob)


def cap_middle(mob, size: float, shot=SCREEN) -> float:
    return baseline(mob) + CAP * size * shot.height / 8 / 2


def glyph_count(mob) -> int:
    return len(mob.family_members_with_points())


def ligatures(text: str) -> int:
    """How many glyphs New Computer Modern's ligatures (ff, fi, fl, ffi, ffl) save in a text."""
    import re

    return sum(len(m_.group(0)) - 1 for m_ in re.finditer(r"ff[il]|f[fil]", text))


def frames_of(kind, times, size=(480, 270)):
    """Draw the frames at `times` (seconds) of a scene, as (h, w, 3) uint8 arrays."""
    w, h = size
    saved = (m.config.pixel_width, m.config.pixel_height)
    m.config.pixel_width, m.config.pixel_height = w, h
    want = {round(t * 30): t for t in times}
    out = {}

    def sink(frame):  # a held frame is sent once, shown `repeat` times
        hits = [k for k in want if frame.index <= k < frame.index + frame.repeat]
        if hits:
            img = np.frombuffer(frame.pixels(), np.uint8).reshape(h, w, 4)[..., :3].copy()
            for k in hits:
                out[want[k]] = img

    try:
        kind().render(frames=sink)
    finally:
        m.config.pixel_width, m.config.pixel_height = saved
    return out


# ── the section card ────────────────────────────────────────────────────────────────────


@test
def test_section_card_layout():
    c = cards.section_card("s04")
    assert isinstance(c, cards.SectionCard) and c.section == "s04"
    assert len(c.title) == 1 and c.size == 76
    assert abs(cap_middle(c.part_line, 30) - 1.55) < 1e-6
    assert abs(cap_middle(c.number, 46) - 0.75) < 1e-6
    upper = c.rules[0][0].get_center()[1]
    lower = c.rules[1][0].get_center()[1]
    assert abs(upper - 0.28) < 1e-6, upper
    assert abs(cap_middle(c.title[0], 76) + 0.36) < 1e-6, "the title as approved (bible § 7.3)"
    # ruling 29: the rules' clearance from the title's ink is the same above and below
    above, below = upper - c.title.get_top()[1], c.title.get_bottom()[1] - lower
    assert abs(above - below) < 1e-6 and 0.3 < above < 0.4, (above, below)
    assert lower < -1.00, "the lower rule clears the descenders of 'Concerning'"
    for rule in c.rules:  # two halves from the middle outward, 6.4 u in all
        left, right = rule
        assert abs(left.points[0][0]) < 1e-9 and abs(right.points[0][0]) < 1e-9, "drawn from the middle"
        assert abs((right.get_right()[0] - left.get_left()[0]) - 6.4) < 1e-6
        assert abs(left.stroke_width - SCREEN.sw(1.5)) < 1e-9
    for part in (c.part_line, c.number, c.title):
        assert abs(part.get_center()[0]) < 1e-6, "centered"
    assert glyph_count(c.title) == len("Concerning the Women".replace(" ", ""))
    assert all(x.z_index == st.Z.CARD for x in c.family_members_with_points())
    # Part II from § 13
    assert glyph_count(cards.section_card("s13").part_line) == len("PartII·OtherWorlds")


@test
def test_section_card_long_titles():
    pitch = 1.35 * 76 / 96
    for sec in ("s14", "s16", "s19", "s21", "s22", "s01", "s13"):
        c = cards.section_card(sec)
        title = lines_mod.load(sec).title
        assert glyph_count(c.title) == len(title.replace(" ", "")) - ligatures(title), sec
        assert len(c.title) <= 3 and c.size >= 60, (sec, len(c.title), c.size)
        assert max(float(r.width) for r in c.title) <= MEASURE + 1e-6, sec
        p = 1.35 * c.size / 96
        upper = c.rules[0][0].get_center()[1]
        lower = c.rules[1][0].get_center()[1]
        # the title's capitals where the approved layout puts them: their middle halfway
        # between the upper rule and where the bible's lower rule would fall
        mid_block = (cap_middle(c.title[0], c.size) + cap_middle(c.title[-1], c.size)) / 2
        bible_lower = upper - (1.28 + (len(c.title) - 1) * p)
        assert abs(mid_block - (upper + bible_lower) / 2) < 1e-6, sec
        # ruling 29: the same clearance from the ink above and below, whatever the last line
        above, below = upper - c.title.get_top()[1], c.title.get_bottom()[1] - lower
        assert abs(above - below) < 1e-6 and 0.3 < above < 0.4, (sec, above, below)
        # the whole block is centered on the frame again: the shift is half the added lines
        assert abs(upper - (0.28 + (len(c.title) - 1) * p / 2)) < 1e-6, sec
        assert c.get_top()[1] < 4.0 and c.get_bottom()[1] > -4.0
    assert cards.section_card("s19").size < 76 <= cards.section_card("s16").size
    assert pitch > 1.0


@test
def test_section_card_clearance_drawn():
    """Ruling 29, measured on the picture: § 19's three-line title (72) and § 4's one line; the
    rows of pixels from the upper rule to the title's first ink, and from its last ink to the
    lower rule, differ by at most 2 px at 1080 lines (anti-aliasing)."""

    def gaps(section: str) -> tuple[int, int]:
        class Card(m.Scene):
            def construct(self) -> None:
                self.camera.background_color = st.GROUND
                c = cards.section_card(section)
                self.add(c)
                self.wait(0.2)

        f = frames_of(Card, (0.1,), size=(1920, 1080))
        img = f[0.1].astype(int).max(axis=2)
        # the rules: 6.4 u = 864 px long, centered; rows lit across both of their ends
        rule_rows = [y for y in range(1080) if (img[y, 545:585] > 40).mean() > 0.9
                     and (img[y, 1335:1375] > 40).mean() > 0.9]
        bands: list[tuple[int, int]] = []
        for y in rule_rows:
            if bands and y == bands[-1][1] + 1:
                bands[-1] = (bands[-1][0], y)
            else:
                bands.append((y, y))
        assert len(bands) == 2, (section, bands)
        (_, u1), (l0, _) = bands
        ink = [y for y in range(u1 + 1, l0) if img[y, 100:1820].max() > 40]
        return ink[0] - u1 - 1, l0 - ink[-1] - 1

    for section in ("s19", "s04"):
        above, below = gaps(section)
        assert abs(above - below) <= 2 and above > 35, (section, above, below)


# ── the Part cards ──────────────────────────────────────────────────────────────────────


@test
def test_part_cards():
    one, two = cards.part_card(1), cards.part_card(2)
    for c in (one, two):
        assert abs(cap_middle(c.part, 40) - 1.75) < 1e-6
        assert abs(cap_middle(c.world, 104) - 0.60) < 1e-6
        assert abs(cap_middle(c.epigraph[0], 46) + 0.85) < 1e-6
        assert abs(c.world.get_center()[0]) < 1e-6
    assert len(one.epigraph) == 1 and len(two.epigraph) == 2
    first, second = two.epigraph
    assert abs((first.get_left()[0] - second.get_left()[0]) - 1.2) < 1e-6, "the first verse indented 1.2 u"
    assert abs(baseline(first) - baseline(second) - 0.75) < 1e-6
    assert abs(two.epigraph.get_center()[0]) < 1e-6, "the verse centered as a block"
    assert glyph_count(one.world) == len("THISWORLD") and glyph_count(two.world) == len("OTHERWORLDS")
    # Part II's card (script/s12b): .part, .world, .epigraph with its two verse lines
    assert glyph_count(two.part) == len("PARTII")
    assert glyph_count(two.epigraph[0]) == len("\u201cObravenewworlds,")
    assert glyph_count(two.epigraph[1]) == len("Thathavesuchpeopleinthem!\u201d")
    assert set(map(id, two.submobjects)) == {id(two.part), id(two.world), id(two.epigraph)}
    try:
        cards.part_card(3)
    except ValueError:
        pass
    else:
        raise AssertionError("part 3 accepted")


# ── the front matter's pages ────────────────────────────────────────────────────────────


@test
def test_pages():
    counts = {"half_title": 2, "title": 9, "imprint": 3, "dedication": 19, "contents_1": 16,
              "part_one": 3}
    for name in cards.PAGES:
        pg = cards.page(name)
        if name in counts:
            assert len(pg) == counts[name], (name, len(pg))
        lo, hi = pg.get_corner(m.DL), pg.get_corner(m.UR)
        assert lo[0] >= -2.5 + 0.25 and hi[0] <= 2.5 - 0.25, (name, lo, hi)
        assert lo[1] >= -3.9 + 0.2 and hi[1] <= 3.9 - 0.2, (name, lo, hi)
        ys = [baseline(mob) for mob in pg]
        assert all(a > b for a, b in zip(ys, ys[1:])), f"{name}: reading order runs down the page"
    ded = cards.page("dedication")
    gaps = np.diff([baseline(mob) for mob in ded])
    assert np.allclose(gaps, -0.35, atol=1e-6), gaps
    c1, c2 = cards.page("contents_1"), cards.page("contents_2")  # both Contents pages (s00 LR3)
    assert len([mob for mob in c1 if isinstance(mob, m.VGroup) and len(mob.submobjects) == 2]) == 12
    entries = [mob for mob in c2 if isinstance(mob, m.VGroup) and len(mob.submobjects) == 2]
    assert len(entries) == 10, len(entries)
    assert len(c2) == 3 + 10 + 5, len(c2)  # five entries turn onto a second printed line
    assert cards.page("contents").submobjects.__len__() == cards.page("contents_1").submobjects.__len__()
    assert glyph_count(cards.page("title")[0]) == len("FLATLAND")
    try:
        cards.page("index")
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown page was accepted")


@test
def test_sheet_and_turn():
    sh = cards.sheet()
    assert abs(sh.fill.width - 5.0) < 1e-9 and abs(sh.fill.height - 7.8) < 1e-9
    assert abs(sh.rim.stroke_opacity - 0.6) < 1e-9
    sh.restroke(st.Shot(16.0))
    assert abs(sh.rim.stroke_width - st.Shot(16.0).sw(1.5)) < 1e-9
    PURE: list[bool] = []
    original = m.Scene._pure_tweens

    def spy(self, anim, alpha):  # noqa: ANN001, ANN202
        out = original(self, anim, alpha)
        PURE.append(out is not None)
        return out

    log = {}

    class Turned(m.Scene):
        def construct(self) -> None:
            paper = cards.sheet()
            page = cards.page("imprint")
            self.add(paper, page)
            n = len(self.mobjects)
            m.Scene._pure_tweens = spy
            try:
                self.play(cards.turn(paper, list(page), run_time=1.0))
            finally:
                m.Scene._pure_tweens = original
            log["mobjects"] = (n, len(self.mobjects))
            log["hidden"] = [float(g.fill_opacity) for line in page for g in line.family_members_with_points()]

    Turned().render()
    assert log["mobjects"][0] == log["mobjects"][1], "the leaf's copies are removed at the end"
    assert max(log["hidden"]) == 0.0, "the page's lines are hidden under the leaf"
    assert PURE == [True], PURE


# ── text on the ground ──────────────────────────────────────────────────────────────────


@test
def test_quotation():
    q1 = cards.quotation("\u201cOnce a Woman, always a Woman\u201d")
    assert len(q1) == 1 and abs(q1.get_center()[0]) < 1e-6
    q2 = cards.quotation("A Straight Line to the touch is worth a Circle to the sight.")
    assert len(q2) == 2 and max(float(r.width) for r in q2) <= 9.0 + 1e-6
    widths = [float(r.width) for r in q2]
    assert abs(widths[0] - widths[1]) < 2.5, ("balanced lines", widths)
    fills = {round(float(g.fill_opacity), 3) for g in q1.family_members_with_points()}
    assert fills == {0.92}, fills
    q3 = cards.quotation("one ought to be a Polygon oneself.", lines=["one ought to be", "a Polygon oneself."])
    assert len(q3) == 2
    for bad in (lambda: cards.quotation(" ".join(["Flatland"] * 40)),
                lambda: cards.quotation("a b c", lines=["a", "c b"])):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("a bad quotation was accepted")
    # sized for the shot: twice the frame, twice the size
    big = cards.quotation("It was not always thus.", shot=st.Shot(2 * st.ROOM))
    small = cards.quotation("It was not always thus.", shot=st.Shot(st.ROOM))
    assert abs(float(big.width) / float(small.width) - 2.0) < 1e-3


def _row_text(row) -> int:
    return len(row.family_members_with_points())


@test
def test_quotation_chars():
    """bible § 7.7: at most two lines of 40 characters (`chars=40`, as `FlatMixin.quote` asks)."""
    text = "\u201cPermit me to ask you to feel and be felt by my friend Mr. So-and-so\u201d"
    q = cards.quotation(text, chars=40, shot=SCREEN)
    rows = cards._wrap_chars(text, 52, 9.0, 40, shot=SCREEN)
    assert len(q) == len(rows) == 2 and all(len(r) <= 40 for r in rows), rows
    for row, mob in zip(rows, q, strict=True):  # the quotation sets exactly those lines
        assert _row_text(mob) == len(row.replace(" ", "")) - ligatures(row), (row, _row_text(mob))
    # s04.054's 80 characters fit two lines of 40 only at a measure of 9.5
    peace = "There is peace, in so far as the absence of slaughter may be called by that name"
    q2 = cards.quotation(peace, width=9.5, chars=40, shot=SCREEN)
    assert len(q2) == 2 and max(float(r.width) for r in q2) <= 9.5 + 1e-6
    for bad in (lambda: cards.quotation(peace, chars=40, shot=SCREEN),  # too wide at 9.0
                lambda: cards.quotation(" ".join(["Flatland"] * 12), width=30.0, chars=40),
                lambda: cards.quotation("a b", lines=["a" * 41, "b"], chars=40)):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("a quotation over the limits was accepted")
    assert len(cards.quotation("It was not always thus.", chars=40)) == 1


@test
def test_world_text_takes_a_shot():
    """Every helper that sets world text sizes it for `shot=`, whatever the current shot (a zoom
    inside a line sets the shot only when it ends: script/s21.md LR24)."""
    st.set_shot(st.HOUSE)
    try:
        room, close = st.Shot(st.ROOM), st.Shot(st.CLOSE)
        makers = {
            "quotation": lambda s: cards.quotation("as patent as Arithmetic", shot=s),
            "official": lambda s: cards.official("The Resolution", ["enjoining the arrest"],
                                                 numbered=False, shot=s),
            "register": lambda s: cards.register("Register", [("the Ancestor", "59\u00b0")], shot=s),
            "certificate": lambda s: cards.certificate("Regular", shot=s),
            "speaker_label": lambda s: cards.speaker_label("Sphere.", shot=s),
            "dagger": lambda s: cards.dagger(shot=s),
        }
        for name, make in makers.items():
            a, b = make(room), make(close)
            if name != "certificate":
                ratio = float(a.height) / float(b.height)
                assert abs(ratio - st.ROOM / st.CLOSE) < 1e-3, (name, ratio)
            else:  # its paper has a size in units (its word fits the paper): strokes per shot
                ratio = float(a.paper.stroke_width) / float(b.paper.stroke_width)
                assert abs(ratio - st.ROOM / st.CLOSE) < 1e-6, (name, ratio)
        assert abs(st.shot().width - st.HOUSE) < 1e-9, "the current shot is untouched"
    finally:
        st.set_shot(st.ROOM)


@test
def test_official():
    law = cards.official("The Female Code", [
        "Any Female, duly certified to be suffering from St. Vitus\u2019s Dance, fits, chronic cold "
        "accompanied by violent sneezing, or any disease necessitating involuntary motions, shall "
        "be instantly destroyed."], first=3, shot=st.Shot(st.ROOM))
    assert len(law.articles) == 1
    number, body = law.articles[0]
    assert glyph_count(number) == 2, "3."
    assert len(body) >= 3 and max(float(r.width) for r in body) <= 10.0 + 1e-6
    lefts = [r.get_left()[0] for r in body]  # (ink edges: the first letters' bearings differ)
    assert np.allclose(lefts, lefts[0], atol=0.06), ("a hanging indent: the lines start together", lefts)
    assert lefts[0] > number.get_right()[0], "the text hangs right of the number"
    assert law.heading.get_bottom()[1] > law.articles.get_top()[1], "the heading over the articles"
    two = cards.official("The Female Code", ["Every house shall have one entrance in the Eastern side, "
                                             "for the use of Females only.", "No Female shall walk."])
    assert [glyph_count(a[0]) for a in two.articles] == [2, 2]
    plain = cards.official("The Resolution", ["enjoining the arrest of any one"], numbered=False)
    assert len(plain.articles[0]) == 1, "no number without numbering"
    # the book's words kept: every non-space character of the article is a glyph
    text = "Every house shall have one entrance in the Eastern side, for the use of Females only."
    assert glyph_count(two.articles[0][1]) == len(text.replace(" ", ""))


@test
def test_register():
    rows = [("the Ancestor", "59\u00b0 30\u2032"), ("his son", "60\u00b0 0\u2032"), ("the Grandson", "60\u00b0 30\u2032")]
    reg = cards.register("Register of Brains", rows, shot=st.Shot(st.ROOM))
    assert len(reg.rows) == 3
    rights = [r[1].get_right()[0] for r in reg.rows]
    lefts = [r[0].get_left()[0] for r in reg.rows]
    assert np.allclose(rights, rights[0], atol=1e-6) and np.allclose(lefts, lefts[0], atol=1e-6)
    rule_y = reg.rule.get_center()[1]
    assert reg.title.get_bottom()[1] > rule_y > reg.rows.get_top()[1]
    bases = [baseline(r[0]) for r in reg.rows]
    assert all(a > b for a, b in zip(bases, bases[1:]))


@test
def test_label_dagger_certificate():
    lab = cards.speaker_label("Sphere.", shot=SCREEN)
    assert glyph_count(lab) == len("Sphere.")
    assert abs(CAP * 40 - lab.family_members_with_points()[0].height) < 0.05
    dag = cards.dagger()
    assert glyph_count(dag) == 1 and dag.z_index == st.Z.DAGGER
    cert = cards.certificate("Regular", width=1.2)
    assert abs(cert.paper.width - 1.2) < 1e-6 and abs(cert.paper.height - 1.6) < 1e-6
    assert len(cert.lines) == 3 and glyph_count(cert.word) == len("Regular")
    assert len(cards.certificate().word) == 0


# ── the tailpiece and the credits ───────────────────────────────────────────────────────


@test
def test_the_end():
    end = cards.the_end()
    assert set(map(id, end.submobjects)) == {id(end.clouds), id(end.words), id(end.letters)}
    w = float(end.width)  # wider than the book's three fifths: its phrases stay at size 36
    assert 0.5 * 14.222 < w < 0.86 * 14.222, w
    assert abs(end.get_center()[0]) < 1e-6 and end.get_left()[0] > -7.111 and end.get_top()[1] < 4.0
    assert len(end.clouds) >= 4 and sum(len(c) for c in end.clouds) > 60
    assert len(end.words) == 4
    flat = end.letters[2][0]
    assert glyph_count(flat) == len("FLATLAND")
    assert flat.get_center()[1] < end.letters[0].get_center()[1], "FLATLAND under THE END"
    log = {}

    class Dissolve(m.Scene):
        def construct(self) -> None:
            e = cards.the_end()
            self.add(e)
            before = [d.get_center().copy() for d in e.clouds[0]]
            self.play(e.dissolve_clouds(run_time=2.0))
            log["drift"] = float(np.median([np.linalg.norm(d.get_center() - b)
                                            for d, b in zip(e.clouds[0], before)]))
            log["clouds"] = max(float(d.stroke_opacity) for c in e.clouds for d in c)
            log["letters"] = min(float(g.fill_opacity) for g in e.letters[2][0].family_members_with_points())
            # placed in a screen layer scaled for a wide frame (S22B: x5940 after its last zoom),
            # the pieces drift as far on screen: the drift scales with the tailpiece
            big = cards.the_end().scale(40.0, about_point=m.ORIGIN)
            self.add(big)
            before = [d.get_center().copy() for d in big.clouds[0]]
            self.play(big.dissolve_clouds(run_time=2.0))
            log["drift_big"] = float(np.median([np.linalg.norm(d.get_center() - b)
                                                for d, b in zip(big.clouds[0], before)])) / 40.0

    Dissolve().render()
    assert log["clouds"] < 1e-6 and log["letters"] == 1.0, log
    assert 0.12 <= log["drift"] < 0.55 and abs(log["drift_big"] - log["drift"]) < 1e-6, log


@test
def test_credits():
    from flatland import cast

    col = cards.credits()
    assert len(col.rows) >= 12
    tops = [baseline(r) for r in col.rows]
    assert all(a > b for a, b in zip(tops, tops[1:]))
    assert abs(baseline(col.rows[0])) < 1e-6, "the top row sits at the origin"
    texts = []
    for r in col.rows:
        if isinstance(r, m.VGroup) and len(r.submobjects) == 2:
            texts.append(len(r[1].family_members_with_points()))
    assert texts, "the voices are listed"
    used = cards._speakers_used()
    assert "narrator" in used and all(s in cast.CAST for s in used)
    assert abs(col.rows[0].get_center()[0]) < 1e-6 and float(col.width) < 14.222


# ── drawn: the cards show ───────────────────────────────────────────────────────────────


@test
def test_cards_show_on_screen():
    class Shown(m.Scene):
        def construct(self) -> None:
            self.camera.background_color = st.GROUND
            c = cards.section_card("s04")
            self.add(c)
            self.play(c.show(0.6))
            self.wait(0.6)
            self.play(c.hide(0.6))
            self.wait(0.3)

    f = frames_of(Shown, (0.0, 0.3, 1.0, 1.9))
    title_band = (slice(135 - 12, 135 + 30), slice(100, 380))  # the title, at 480 x 270
    peak = {t: int(img[title_band].max()) for t, img in f.items()}
    assert peak[0.0] < 40, peak
    assert peak[1.0] > 180, ("the card shows once it has faded in", peak)
    assert 40 < peak[0.3] < peak[1.0], ("it fades in", peak)
    assert peak[1.9] < 40, ("it fades out", peak)


if __name__ == "__main__":
    for name, ok, info in RESULTS:
        print(f"{'ok  ' if ok else 'FAIL'} {name}  {info if ok else ''}")
        if not ok:
            print(info)
    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    sys.exit(1 if failed else 0)
