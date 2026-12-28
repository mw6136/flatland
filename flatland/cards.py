"""Title cards and on-screen text: section and Part cards, the front matter's pages, quotations,
official text, registers, speaker labels, the footnote dagger, the tailpiece, and the credits
(bible § 7, § 11.6).

Everything is set in New Computer Modern through `style.text` and `style.text_lines` (or, for a
printed line that mixes faces, the same Typst preamble), sits on the ground with no box (brief
§ 10), and is returned, never played (bible § 11.1).

Units. The cards, the dagger, the tailpiece, and the credits are laid out in *screen units*: an
8-unit-tall frame (14.222 × 8) centered on the origin, the layout of the scene's screen layer
(`FlatMixin.add_to_screen` places them for the frame as it is). Quotations, official text,
registers, and speaker labels are world objects, sized for the current shot (or `shot=`), and
their `width` is in screen units too, scaled with the shot as the font size is, so a width of 9.0
is 63 % of the frame's width at any shot. The front matter's pages are in *page units*: the
sheet is 5.0 × 7.8 u, centered on the origin.

Deviations from the contract (bible § 11.6), each with its reason:

- `section_card` wraps a long title (the titles of § 14, § 16, § 19, § 21, and § 22 are 18 to 37
  units wide at size 76; the frame is 14.2) to two or three balanced lines at word boundaries,
  steps the size down from 76 (by 4, to 60 at the least) only when three lines still exceed the
  measure of 12.0 units, moves the lower rule down by the added lines, and centers the whole
  block on the frame again. The title is never abbreviated (script/s19.md LR9, s21.md LR10).
- The two cards are `SectionCard` and `PartCard` (VGroups with the contract's members) with
  `show()` and `hide()`, so `part_open` and a Part II scene animate them the same way; `hide()`
  fades and never removes (the caller removes, because a remover splits any group that holds
  the card, such as the screen layer).
- `page` also knows "contents_1" and "contents_2" (pp. 7 and 8: the Contents fill two printed
  pages and the film turns between them, script/s00_front.md LR3); "contents" is p. 7. Pages
  are typeset at the scale of a frame as wide as the page (`PAGE_SHOT`, 5.0 u), so the sizes of
  bible § 7.2 keep their floors relative to the page; the Contents use the Contents' own
  wording (§ 7 "Concerning Irregular Figures"), in American spelling.
- Additions: `sheet()` and `turn()` (the prologue's paper and its page turn, s00_front.md LR2);
  `certificate()` (script/s03.md LR4); `quotation(lines=, shot=, chars=)`;
  `official(numbered=, shot=)` with `.heading` and `.articles`; `register(shot=)` with
  `.title`, `.rule`, and `.rows`; `speaker_label(shot=)` and `dagger(shot=)`; `the_end()` with
  `.letters`, `.clouds`, `.words`, and `dissolve_clouds()` (s22.md LR21); `credits()` with
  `.rows`.
- Library pass 2: the section card's lower rule lies as far below the title's ink as the upper
  rule lies above it (ruling 29; the upper part of the card is as approved, the lower rule
  moves, about 17 px lower under a title that descends); `quotation(chars=)` holds each line to
  that many characters (bible § 7.7's 40, which `FlatMixin.quote` passes). Every helper that sets
  world text takes `shot=` (quotation, official, register, certificate, speaker_label, dagger;
  script/s21.md LR24); the cards, pages, tailpiece, and credits are laid out in screen or page
  units and placed by the scene, so they need none.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from typing import Any

import manimgx as m
import numpy as np

from flatland import style as st
from flatland.style import Shot, p

__all__ = [
    "MEASURE",
    "PAGE_SHOT",
    "PAGES",
    "SCREEN",
    "PartCard",
    "SectionCard",
    "TheEnd",
    "certificate",
    "credits",
    "dagger",
    "official",
    "page",
    "part_card",
    "quotation",
    "register",
    "section_card",
    "sheet",
    "speaker_label",
    "the_end",
    "turn",
]

SCREEN = Shot(8.0 * 16 / 9)
"""The screen layer's shot: an 8-unit-tall frame, 14.222 wide (bible § 11.11)."""
PX = 8.0 / 1080.0
"""Screen units per master pixel."""
MEASURE = 12.0
"""The widest a card's line may be, in screen units (the frame is 14.222 wide)."""
PAGE_SHOT = Shot(5.0)
"""The scale the front matter's pages are typeset at: a frame as wide as the page."""
PAGE_W, PAGE_H = 5.0, 7.8
"""The sheet of the 1884 page's proportions, in page units (bible § 7.5)."""
CAP = 0.0071145
"""A Typst capital's height per point of font size, in units of an 8-unit frame (measured)."""

_ROMAN = ["", "I", "II"]
_CARD_RULE = 6.4
_LEADING = 1.35


# ── typesetting helpers ─────────────────────────────────────────────────────────────────


def _shot(shot: Shot | None) -> Shot:
    return st.shot() if shot is None else shot


def _k(shot: Shot) -> float:
    """Units of `shot` per screen unit (an 8-unit frame's unit)."""
    return shot.height / 8.0


def _cap(size: float, shot: Shot) -> float:
    """A capital's height at `size` in `shot`, in units."""
    return CAP * size * _k(shot)


def _em(size: float, shot: Shot) -> float:
    """One em at `size` in `shot`, in units (Typst sets an em at font_size / 96)."""
    return shot.fs(size) / 96.0


def _glyphs(mob: m.Mobject) -> list[m.Mobject]:
    return [g for g in mob.family_members_with_points()]


def _baseline(mob: m.Mobject) -> float:
    """The baseline of a line of text: the median bottom of its glyphs (descenders and
    marks are the exceptions, so the median sits on the line)."""
    glyphs = _glyphs(mob)
    if not glyphs:
        return float(mob.get_center()[1])
    return float(np.median([g.get_bottom()[1] for g in glyphs]))


def _set_baseline(mob: m.Mobject, y: float) -> m.Mobject:
    mob.shift([0.0, y - _baseline(mob), 0.0])
    return mob


def _floor(text: str, smallcaps: bool) -> float:
    return 30.0 if smallcaps or not any(ch.islower() for ch in text) else 36.0


@dataclass(frozen=True)
class _Seg:
    """A run of one face in a printed line."""

    text: str
    italic: bool = False
    smallcaps: bool = False
    tracking: float = 0.0
    bold: bool = False


def _markup(segs: Sequence[_Seg]) -> str:
    out = []
    for s in segs:
        piece = st.styled(st.escape(s.text), s.italic, s.smallcaps, s.tracking)
        if s.bold:
            piece = f'#text(weight: "bold")[{piece}]'
        out.append(piece)
    return "".join(out)


def _rich(segs: Sequence[_Seg], size: float, *, color: Any = None, opacity: float = 1.0,
          shot: Shot | None = None) -> m.Typst:
    """One printed line that mixes faces (italic, small caps, roman), set like `style.text`.

    Raises:
        ValueError: If `size` is under bible § 7.2's floor for any run.
    """
    s_ = _shot(shot)
    for seg in segs:
        floor = _floor(seg.text, seg.smallcaps)
        if seg.text.strip() and size < floor:
            raise ValueError(f"text size {size} is under the floor of {floor:g} for {seg.text!r}")
    return m.Typst(
        _markup(segs),
        font_size=s_.fs(size),
        typst_preamble=st.preamble(),
        fill_color=st.EDGE if color is None else color,
        fill_opacity=opacity,
        stroke_width=0,
    )


def _word_spans(words: Sequence[str], size: float, shot: Shot, **face: Any) -> list[tuple[float, float]]:
    """Each word's left and right ink edge when the words are set on one line (one Typst
    layout, each word in a labeled box), so any run of them measures what it would alone."""
    italic = bool(face.get("italic", False))
    smallcaps = bool(face.get("smallcaps", False))
    tracking = float(face.get("tracking", 0.0))
    body = " ".join(f"#box[{st.styled(st.escape(w), italic, smallcaps, tracking)}] <w{k}>"
                    for k, w in enumerate(words))
    typeset = m.Typst(body, font_size=shot.fs(size), typst_preamble=st.preamble(),
                      fill_color=st.EDGE, stroke_width=0)
    spans = []
    for k in range(len(words)):
        glyphs = typeset.select(f"w{k}")
        if not glyphs:
            spans.append((spans[-1][1] if spans else 0.0,) * 2)
            continue
        group = m.VGroup(*glyphs)
        spans.append((float(group.get_left()[0]), float(group.get_right()[0])))
    return spans


def _balanced(spans: Sequence[tuple[float, float]], n: int) -> tuple[float, list[int]]:
    """The split of words into `n` lines whose widest line is narrowest: (its width, the index
    of each line's first word)."""
    w = len(spans)
    if n <= 1 or w <= 1:
        return spans[-1][1] - spans[0][0], [0]
    best: tuple[float, list[int]] = (math.inf, [0])

    def width(a: int, b: int) -> float:  # words a .. b-1
        return spans[b - 1][1] - spans[a][0]

    if n == 2:
        for i in range(1, w):
            worst = max(width(0, i), width(i, w))
            if worst < best[0] - 1e-9:
                best = (worst, [0, i])
        return best
    for i in range(1, w - 1):
        for j in range(i + 1, w):
            worst = max(width(0, i), width(i, j), width(j, w))
            if worst < best[0] - 1e-9:
                best = (worst, [0, i, j])
    return best


def _wrap(text: str, size: float, width: float, *, shot: Shot, max_lines: int,
          balanced: bool = True, **face: Any) -> list[str] | None:
    """Break `text` at word boundaries into the fewest lines (at most `max_lines`) no wider
    than `width` units; balanced lines (the widest as narrow as it can be) or greedy ones.
    None if it cannot be done."""
    words = text.split()
    if not words:
        return [""]
    spans = _word_spans(words, size, shot, **face)
    if spans[-1][1] - spans[0][0] <= width + 1e-9:
        return [" ".join(words)]
    if balanced and max_lines <= 3:
        for n in range(2, max_lines + 1):
            if n > len(words):
                break
            worst, starts = _balanced(spans, n)
            if worst <= width + 1e-9:
                bounds = [*starts, len(words)]
                return [" ".join(words[a:b]) for a, b in zip(bounds[:-1], bounds[1:])]
        return None
    rows, start = [], 0  # greedy: as many words on each line as fit (a word too long stands alone)
    for i in range(1, len(words)):
        if spans[i][1] - spans[start][0] > width + 1e-9:
            rows.append(" ".join(words[start:i]))
            start = i
    rows.append(" ".join(words[start:]))
    if len(rows) > max_lines:
        return None
    return rows


def _rows_group(rows: Sequence[str], size: float, *, align: str = "center",
                leading: float = _LEADING, **text_kw: Any) -> m.VGroup:
    """`style.text_lines`, every row a group of glyphs (an empty row keeps its place)."""
    return st.text_lines(list(rows), size, align=align, leading=leading, **text_kw)


def _section_number(section: str) -> int:
    found = re.match(r"^[a-z]+(\d+)$", section)
    if not found:
        raise ValueError(f"{section!r} is not a numbered section (s01 to s22)")
    return int(found.group(1))


def _title_of(section: str) -> str:
    from flatland import lines
    from flatland.text import americanize

    return americanize(lines.load(section).title)


def _line_text(section: str, line_id: str) -> str:
    from flatland import lines

    return lines.load(section)[line_id].text


def _halves(center: np.ndarray, length: float, *, px: float, color: Any, shot: Shot,
            opacity: float = 1.0) -> m.VGroup:
    """A horizontal rule as two halves drawn from its middle outward (for `Create`)."""
    half = length / 2
    left = st.polyline([center, center + np.array([-half, 0.0, 0.0])], px=px, color=color, shot=shot)
    right = st.polyline([center, center + np.array([half, 0.0, 0.0])], px=px, color=color, shot=shot)
    for r in (left, right):
        r.set_stroke(opacity=opacity)
    return m.VGroup(left, right)


def _fade_to(mob: m.Mobject, opacity: float, run_time: float) -> m.Animation:
    """A tween of a group's fills and strokes to `opacity` (relative fades are not kept: text
    and rules here are drawn at full opacity or at their own constant)."""
    return mob.animate(run_time=run_time).set_opacity(opacity)


# ── the section card (bible § 7.3) ──────────────────────────────────────────────────────


class SectionCard(m.VGroup):
    """A section card: the Part line, "§ n", two thin rules, and the title in italics between
    them, a centered block on the ground (bible § 7.3), in screen units.

    Attributes:
        part_line: "Part I · This World", small caps 30, tracking 0.25 em, `STONE`.
        number: "§ 4", roman 46, tracking 0.30 em, `EDGE`.
        rules: The upper and lower rules (6.4 u, `STONE`, 1.5 px), each two halves drawn from
            the middle outward.
        title: The title in italics, `EDGE`, one group per line.
        size: The title's size (76 unless a long title needed less).
        section: The line file's stem.
    """

    part_line: m.Mobject
    number: m.Mobject
    rules: m.VGroup
    title: m.VGroup
    size: float
    section: str

    def show(self, run_time: float = 0.6) -> m.Animation:
        """Fade the card in, the rules drawing outward from their middles (bible § 7.3). Give
        it the card as built, at full opacity (in the scene already or not): the fade starts
        from nothing at its first frame and ends at the card's own opacity."""
        halves = [h for rule in self.rules for h in rule]
        return m.AnimationGroup(
            m.FadeIn(self.part_line, run_time=run_time),
            m.FadeIn(self.number, run_time=run_time),
            m.FadeIn(self.title, run_time=run_time),
            *(m.Create(h, run_time=run_time) for h in halves),
        )

    def hide(self, run_time: float = 0.6) -> m.Animation:
        """Fade the whole card out (it stays in the scene, invisible: remove it after)."""
        return _fade_to(self, 0.0, run_time)


def _title_layout(title: str, shot: Shot) -> tuple[list[str], float]:
    """The title's lines and size: one line at 76 if it fits the measure, else two or three
    balanced lines, stepping the size down by 4 (to 60) only as needed."""
    for size in (76.0, 72.0, 68.0, 64.0, 60.0):
        rows = _wrap(title, size, MEASURE, shot=shot, max_lines=3, italic=True)
        if rows is not None:
            return rows, size
    rows = _wrap(title, 60.0, MEASURE, shot=shot, max_lines=12, balanced=False, italic=True)
    return rows or [title], 60.0


def section_card(section: str) -> SectionCard:
    """The section card of bible § 7.3, in screen units, centered on the origin.

    The title is the line file's own heading (`lines.load(section).title`, American spelling),
    exactly what the narrator reads; the Part comes from the section's number (§ 1 to § 12
    Part I, § 13 to § 22 Part II). Lines at y +1.55 (Part line), +0.75 ("§ 4"), +0.28 (upper
    rule), and −0.36 (title), as the centers of their capitals; the lower rule lies as far
    below the title's ink (its descenders) as the upper rule lies above its ink (ruling 29:
    about 46 px both ways, so −1.13 under a one-line title that descends). A long title wraps
    (see the module's notes) and the block is centered again.

    Args:
        section: The line file's stem ("s04").

    Returns:
        The card (`.part_line`, `.number`, `.rules`, `.title`), fully opaque; `show()` and
        `hide()` animate it.
    """
    shot = SCREEN
    n = _section_number(section)
    part = 1 if n <= 12 else 2
    world = "This World" if part == 1 else "Other Worlds"
    part_line = st.text(f"Part {_ROMAN[part]} \u00b7 {world}", 30, smallcaps=True, tracking=0.25,
                        color=st.STONE, shot=shot)
    number = st.text(f"\u00a7 {n}", 46, tracking=0.30, color=st.EDGE, shot=shot)
    title_text = _title_of(section)
    rows, size = _title_layout(title_text, shot)
    title = _rows_group(rows, size, italic=True, color=st.EDGE, shot=shot)
    pitch = _LEADING * _em(size, shot)
    extra = (len(rows) - 1) * pitch

    for mob, y, s in ((part_line, 1.55, 30.0), (number, 0.75, 46.0)):
        mob.move_to([0.0, mob.get_center()[1], 0.0])
        _set_baseline(mob, y - _cap(s, shot) / 2)
    upper, lower = 0.28, -1.00 - extra
    # the title: the middle between its first and last rows' capitals halfway between the
    # bible's rules (+0.28 and -1.00 for one line), as approved
    cap = _cap(size, shot)
    title.move_to([0.0, title.get_center()[1], 0.0])
    first = _baseline(title[0])
    last = _baseline(title[-1])
    middle = (first + last) / 2 + cap / 2
    title.shift([0.0, (upper + lower) / 2 - middle, 0.0])
    # ruling 29: the lower rule as far below the title's ink (its descenders) as the upper
    # rule is above its ink (ascenders and capitals), measured from the ink, not the baseline
    clearance = upper - float(title.get_top()[1])
    lower = float(title.get_bottom()[1]) - clearance
    rule_px = 1.5
    rules = m.VGroup(
        _halves(np.array([0.0, upper, 0.0]), _CARD_RULE, px=rule_px, color=st.STONE, shot=shot),
        _halves(np.array([0.0, lower, 0.0]), _CARD_RULE, px=rule_px, color=st.STONE, shot=shot),
    )
    card = SectionCard(part_line, number, rules, title)
    card.part_line, card.number, card.rules, card.title = part_line, number, rules, title
    card.size, card.section = size, section
    card.shift([0.0, extra / 2, 0.0])
    card.set_z_index(st.Z.CARD)
    return card


# ── the Part cards (bible § 7.4) ────────────────────────────────────────────────────────


class PartCard(m.VGroup):
    """A Part card: "PART I", "THIS WORLD", and the epigraph, centered (bible § 7.4), in screen
    units.

    Attributes:
        part: "PART I" or "PART II", italic capitals 40, tracking 0.15 em, `STONE`.
        world: "THIS WORLD" or "OTHER WORLDS", italic capitals 104, tracking 0.08 em, `EDGE`.
        epigraph: The epigraph in italics within its quotation marks, one member per printed
            line (Part II's two verse lines, the first indented 1.2 u).
    """

    part: m.Mobject
    world: m.Mobject
    epigraph: m.VGroup

    def show(self, run_time: float = 1.2) -> m.Animation:
        """Fade every line in at once (a scene usually fades each as it is read)."""
        return m.FadeIn(self, run_time=run_time)

    def hide(self, run_time: float = 1.0) -> m.Animation:
        """Fade the card out (it stays in the scene, invisible: remove it after)."""
        return _fade_to(self, 0.0, run_time)


_PART_LINES = {
    1: ("s00_front", "s00.038", "s00.039", "s00.040"),
    2: ("s12b_part2_title", "s12b.000", "s12b.001", "s12b.002"),
}
_PART_FALLBACK = {
    1: ("PART I", "THIS WORLD", "\u201cBe patient, for the world is broad and wide.\u201d"),
    2: ("PART II", "OTHER WORLDS", "\u201cO brave new worlds, That have such people in them!\u201d"),
}


def part_card(part: int) -> PartCard:
    """The Part card of bible § 7.4 (pp. 9 and 59), in screen units, centered on the origin.

    The words come from the line files (s00.038 to s00.040, s12b.000 to s12b.002); Part II's
    epigraph keeps its two verse lines, broken after "worlds,", the first indented 1.2 u. Both
    cards share one layout: the capitals of "PART I" centered at y +1.75, those of the world's
    name at +0.60, the epigraph's first line at −0.85, and its second 0.75 u lower.

    Args:
        part: 1 or 2.

    Returns:
        The card (`.part`, `.world`, `.epigraph`), fully opaque.
    """
    if part not in (1, 2):
        raise ValueError(f"part is 1 or 2, not {part!r}")
    shot = SCREEN
    try:
        section, a, b, c = _PART_LINES[part]
        words = (_line_text(section, a), _line_text(section, b), _line_text(section, c))
    except (OSError, KeyError, ValueError):
        words = _PART_FALLBACK[part]
    head = st.text(words[0], 40, italic=True, tracking=0.15, color=st.STONE, shot=shot)
    name = st.text(words[1], 104, italic=True, tracking=0.08, color=st.EDGE, shot=shot)
    for mob, y, s in ((head, 1.75, 40.0), (name, 0.60, 104.0)):
        mob.move_to([0.0, mob.get_center()[1], 0.0])
        _set_baseline(mob, y - _cap(s, shot) / 2)
    verse = words[2]
    if part == 2 and "That have" in verse:
        cut = verse.index("That have")
        rows = [verse[:cut].strip(), verse[cut:].strip()]
    else:
        rows = [verse]
    lines_ = [st.text(r, 46, italic=True, color=st.EDGE, shot=shot) for r in rows]
    y0 = -0.85 - _cap(46, shot) / 2
    for k, mob in enumerate(lines_):
        _set_baseline(mob, y0 - 0.75 * k)
    if len(lines_) == 2:  # verse: left-aligned, the first line indented 1.2 u, centered as a block
        left = float(lines_[1].get_left()[0])
        lines_[1].shift([-left, 0.0, 0.0])
        lines_[0].shift([1.2 - float(lines_[0].get_left()[0]), 0.0, 0.0])
        block = m.VGroup(*lines_)
        block.shift([-block.get_center()[0], 0.0, 0.0])
    else:
        lines_[0].shift([-lines_[0].get_center()[0], 0.0, 0.0])
    epigraph = m.VGroup(*lines_)
    card = PartCard(head, name, epigraph)
    card.part, card.world, card.epigraph = head, name, epigraph
    card.set_z_index(st.Z.CARD)
    return card


# ── the front matter's pages (bible § 7.5) ──────────────────────────────────────────────

_I = dict(italic=True)
_SC = dict(smallcaps=True)


def _line(*segs: _Seg | str) -> list[_Seg]:
    return [s if isinstance(s, _Seg) else _Seg(s) for s in segs]


# Each page: (y of the capitals' middle, size on PAGE_SHOT, alignment, runs). Alignment is
# "c" (centered on the page), or ("l", x) for a left edge at x. Sizes follow bible § 7.2's
# roles where a page has the room, and fit the page's 4.4-unit measure where it has not.
_TRACK_TITLE = 0.06


def _contents_entries(first: int, last: int) -> list[tuple[int, str]]:
    rows = [
        (1, "Of the Nature of Flatland"),
        (2, "Of the Climate and Houses in Flatland"),
        (3, "Concerning the Inhabitants of Flatland"),
        (4, "Concerning the Women"),
        (5, "Of our Methods of Recognizing one another"),
        (6, "Of Recognition by Sight"),
        (7, "Concerning Irregular Figures"),
        (8, "Of the Ancient Practice of Painting"),
        (9, "Of the Universal Color Bill"),
        (10, "Of the Suppression of the Chromatic Sedition"),
        (11, "Concerning our Priests"),
        (12, "Of the Doctrine of our Priests"),
        (13, "How I had a Vision of Lineland"),
        (14, "How in my Vision I endeavored to explain the nature of Flatland, but could not"),
        (15, "Concerning a Stranger from Spaceland"),
        (16, "How the Stranger vainly endeavored to reveal to me in words the mysteries of Spaceland"),
        (17, "How the Sphere, having in vain tried words, resorted to deeds"),
        (18, "How I came to Spaceland and what I saw there"),
        (19, "How, though the Sphere showed me other mysteries of Spaceland, I still desired more; "
             "and what came of it"),
        (20, "How the Sphere encouraged me in a Vision"),
        (21, "How I tried to teach the Theory of Three Dimensions to my Grandson, and with what success"),
        (22, "How I then tried to diffuse the Theory of Three Dimensions by other means, and of the result"),
    ]
    return [r for r in rows if first <= r[0] <= last]


PAGES = ("half_title", "title", "imprint", "dedication", "contents", "contents_1", "contents_2",
         "part_one")
"""The pages `page()` sets, in the book's order ("contents" is "contents_1")."""


def _page_spec(name: str) -> list[tuple[float, float, Any, list[_Seg]]]:
    if name == "half_title":
        return [
            (1.40, 170, "c", [_Seg("FLATLAND", italic=True, tracking=_TRACK_TITLE)]),
            (0.55, 60, "c", [_Seg("A Romance of Many Dimensions", italic=True)]),
        ]
    if name == "title":
        return [
            (2.85, 170, "c", [_Seg("FLATLAND", italic=True, tracking=_TRACK_TITLE)]),
            (2.02, 60, "c", [_Seg("A Romance of Many Dimensions")]),
            (1.12, 46, "c", [_Seg("With Illustrations", italic=True)]),
            (0.76, 46, "c", _line(_Seg("by the Author, ", italic=True), "A SQUARE")),
            (-0.10, 46, "c", [_Seg("\u201cFie, fie, how franticly I square my talk!\u2019", italic=True)]),
            (-2.02, 44, "c", [_Seg("LONDON", tracking=0.2)]),
            (-2.42, 38, "c", [_Seg("SEELEY & CO., 46, 47 & 48, ESSEX STREET, STRAND")]),
            (-2.76, 40, "c", _line("(", _Seg("Late of ", italic=True), "54 ",
                                    _Seg("Fleet Street", smallcaps=True), ")")),
            (-3.24, 44, "c", [_Seg("1884")]),
        ]
    if name == "imprint":
        return [
            (0.32, 36, "c", [_Seg("LONDON:")]),
            (0.00, 36, "c", [_Seg("R. CLAY, SONS, AND TAYLOR,")]),
            (-0.32, 36, "c", [_Seg("BREAD STREET HILL.")]),
        ]
    if name == "dedication":
        rows: list[list[_Seg]] = [
            _line("To"),
            _line("The Inhabitants of ", _Seg("Space in General", smallcaps=True)),
            _line("And H. C. ", _Seg("in Particular", smallcaps=True)),
            _line("This Work is Dedicated"),
            _line("By a Humble Native of Flatland"),
            _line("In the Hope that"),
            _line("Even as he was Initiated into the Mysteries"),
            _line("Of ", _Seg("Three", smallcaps=True), " Dimensions"),
            _line("Having been previously conversant"),
            _line("With ", _Seg("Only", smallcaps=True), " Two"),
            _line("So the Citizens of that Celestial Region"),
            _line("May aspire yet higher and higher"),
            _line("To the Secrets of ", _Seg("Four Five or even Six", smallcaps=True), " Dimensions"),
            _line("Thereby contributing"),
            _line("To the Enlargement of ", _Seg("The Imagination", smallcaps=True)),
            _line("And the possible Development"),
            _line("Of that most rare and excellent Gift of ", _Seg("Modesty", smallcaps=True)),
            _line("Among the Superior Races"),
            _line("Of ", _Seg("Solid Humanity", smallcaps=True)),
        ]
        return [(3.12 - 0.35 * k, 46, "c", segs) for k, segs in enumerate(rows)]
    if name in ("contents", "contents_1", "contents_2"):
        second = name == "contents_2"
        spec: list[tuple[float, float, Any, list[_Seg]]] = []
        y = 3.30
        if not second:
            spec.append((y, 60, "c", [_Seg("CONTENTS", italic=True, tracking=0.1)]))
            y -= 0.62
        spec.append((y, 44, "c", [_Seg("PART II" if second else "PART I", italic=True, tracking=0.15)]))
        y -= 0.40
        spec.append((y, 60, "c", [_Seg("OTHER WORLDS" if second else "THIS WORLD", italic=True,
                                       tracking=0.08)]))
        y -= 0.55
        spec.append((y, 38, ("l", -2.15), [_Seg("Section", italic=True)]))
        y -= 0.42
        entries = _contents_entries(13, 22) if second else _contents_entries(1, 12)
        for number, title in entries:  # a wrapped entry pushes the ones after it down (page())
            spec.append((y, 38, ("entry", number), [_Seg(title, italic=True)]))
            y -= _ENTRY_PITCH
        return spec
    if name == "part_one":
        return [
            (1.70, 60, "c", [_Seg("PART I", italic=True, tracking=0.15)]),
            (0.95, 130, "c", [_Seg("THIS WORLD", italic=True, tracking=0.08)]),
            (0.02, 44, "c", [_Seg("\u201cBe patient, for the world is broad and wide.\u201d", italic=True)]),
        ]
    raise ValueError(f"no page {name!r}; pages: {', '.join(PAGES)}")


_ENTRY_NUMBER_X = -1.78  # the right edge of the section numbers
_ENTRY_X = -1.55  # the left edge of the titles
_ENTRY_RIGHT = 2.20
_ENTRY_PITCH = 0.38  # baseline to baseline between entries
_TURN_PITCH = 0.29  # between an entry's printed lines
_TURN_INDENT = 0.30  # a turned line's indent


def page(name: str) -> m.VGroup:
    """A page of the front matter in its printed arrangement, in page units (bible § 7.5).

    The sheet is 5.0 × 7.8 u centered on the origin (x across the page, y up it); every
    printed line is one member, in reading order, in `EDGE`, so a scene can fade each in as it
    is read: "half_title" (FLATLAND, the subtitle), "title" (nine lines: FLATLAND, the
    subtitle, "With Illustrations", the byline, the epigraph, LONDON, the publisher, "(Late of
    54 FLEET STREET)", 1884), "imprint" (three lines), "dedication" (nineteen lines, 0.35 u
    apart, small capitals with full-size initials where the book has them), "contents_1"
    (CONTENTS, PART I, THIS WORLD, *Section*, § 1 to § 12) and "contents_2" (PART II, OTHER
    WORLDS, *Section*, § 13 to § 22, a long entry wrapping onto a second printed line, which is
    its own member), "part_one" (PART I, THIS WORLD, the epigraph).

    Args:
        name: One of `PAGES`.

    Returns:
        The page's lines, each a Typst mobject (a Contents entry is a group of its number and
        its title), at full opacity.
    """
    shot = PAGE_SHOT
    out = m.VGroup()
    measure = PAGE_W - 0.6
    drop = 0.0  # how far the wrapped Contents entries above have pushed this line down
    for y, size, align, segs in _page_spec(name):
        y = y - drop
        if isinstance(align, tuple) and align[0] == "entry":
            number, title = align[1], segs[0].text
            width = _ENTRY_RIGHT - _ENTRY_X
            rows = _wrap(title, size, width, shot=shot, max_lines=4, balanced=False, italic=True)
            rows = rows or [title]
            if len(rows) > 1:  # turned lines indent, so a narrower measure: wrap the rest again
                rest = _wrap(" ".join(rows[1:]), size, width - _TURN_INDENT, shot=shot, max_lines=4,
                             balanced=False, italic=True)
                rows = [rows[0], *(rest or rows[1:])]
            drop += _TURN_PITCH * (len(rows) - 1)
            for k, row in enumerate(rows):
                mob = _rich([_Seg(row, italic=True)], size, color=st.EDGE, shot=shot)
                mob.shift([_ENTRY_X + (_TURN_INDENT if k else 0.0) - mob.get_left()[0], 0.0, 0.0])
                _set_baseline(mob, y - _TURN_PITCH * k - _cap(size, shot) / 2)
                if k == 0:
                    num = _rich([_Seg(str(number))], size, color=st.EDGE, shot=shot)
                    num.shift([_ENTRY_NUMBER_X - num.get_right()[0], 0.0, 0.0])
                    _set_baseline(num, _baseline(mob))
                    out.add(m.VGroup(num, mob))
                else:
                    out.add(mob)
            continue
        mob = _rich(segs, size, color=st.EDGE, shot=shot)
        if float(mob.width) > measure + 1e-6:
            raise ValueError(f"page {name!r}: {''.join(s.text for s in segs)!r} is "
                             f"{float(mob.width):.2f} u wide; the measure is {measure:.2f}")
        if align == "c":
            mob.shift([-mob.get_center()[0], 0.0, 0.0])
        else:
            mob.shift([align[1] - mob.get_left()[0], 0.0, 0.0])
        _set_baseline(mob, y - _cap(size, shot) / 2)
        out.add(mob)
    if name.startswith("contents"):  # shift the entries up if the last ones wrapped below the page
        bottom = float(out.get_bottom()[1])
        if bottom < -PAGE_H / 2 + 0.3:
            out.shift([0.0, (-PAGE_H / 2 + 0.3) - bottom, 0.0])
    return out


def sheet(*, width: float = PAGE_W, height: float = PAGE_H) -> m.VGroup:
    """The sheet of paper the front matter is printed on (bible § 7.5): `GROUND` with a
    `STONE` rim at 0.6, 1.5 px, centered on the origin.

    Returns:
        A group with `.fill` (the paper, a filled path, so it may fade in a 3D scene) and
        `.rim` (a styled outline: `restroke` keeps it 1.5 px on screen).
    """
    fill = m.Rectangle(width=width, height=height, stroke_width=0)
    fill.set_fill(st.GROUND, opacity=1.0)
    w, h = width / 2, height / 2
    rim = st.polyline([p(-w, h), p(w, h), p(w, -h), p(-w, -h), p(-w, h)], px=1.5, color=st.STONE)
    rim.set_stroke(opacity=0.6)
    group = _Sheet(fill, rim)
    group.fill, group.rim = fill, rim
    return group


class _Sheet(m.VGroup):
    """The paper: `.fill` and `.rim`; `restroke` keeps the rim's width on screen."""

    fill: m.Mobject
    rim: m.Mobject

    def restroke(self, shot: Shot | None = None) -> _Sheet:
        """Reset the rim's stroke width for a shot (bible § 1.2)."""
        self.rim.restroke(shot)
        return self


def _corners(mob: m.Mobject) -> np.ndarray:
    """A flat sheet's corners as it lies now: UR, UL, DL, DR."""
    fill = getattr(mob, "fill", mob)
    pts = np.asarray(fill.points)
    anchors = pts[0::4][:4]
    if len(anchors) < 4:
        lo, hi = fill.get_corner(m.DL), fill.get_corner(m.UR)
        return np.array([[hi[0], hi[1], 0], [lo[0], hi[1], 0], [lo[0], lo[1], 0], [hi[0], lo[1], 0]],
                        dtype=float)
    return anchors


def turn(sheet: m.Mobject, lines: Sequence[m.Mobject], *, run_time: float = 2.4) -> m.Animation:
    """A page turned like a leaf, a half turn about the sheet's west edge (bible § 7.5).

    A leaf made of copies of the sheet and of the given lines lifts toward the viewer (out of
    the page, on the side its face looks to) and turns over to the west; its lines fade out by
    the half-way point, when it is edge-on, and its paper over the second half; it is removed
    at the end. The lines given are hidden as it begins (the sheet under it stays, blank).
    Pure tweens: each copy is one keyed transform along an arc about the edge.

    Args:
        sheet: The sheet (from `sheet()`), lying flat (unturned in its plane).
        lines: The page's lines now shown.
        run_time: Seconds.

    Returns:
        The animation.
    """
    ur, ul, dl, dr = _corners(sheet)[:4]
    north = ul - dl
    north = north / max(1e-9, float(np.linalg.norm(north)))
    pivot = (ul + dl) / 2
    # a quarter turn about the edge, toward the side the page faces: rotating the page's east
    # direction about its north edge by -90 degrees takes it onto the page's normal
    quarter = -np.pi / 2
    path = m.path_along_circles(quarter, pivot, north)

    def faded(x: m.Mobject, k: float) -> m.Mobject:
        for leaf in x.family_members_with_points():
            leaf.set_fill(opacity=float(leaf.fill_opacity) * k, family=False)
            leaf.set_stroke(opacity=float(leaf.stroke_opacity) * k, family=False)
        return x

    anims: list[m.Animation] = []
    paper = sheet.copy()
    anims.append(m.Transform(
        paper, keys=(None, lambda x: x.rotate(quarter, axis=north, about_point=pivot),
                     lambda x: faded(x.rotate(2 * quarter, axis=north, about_point=pivot), 0.0)),
        path_func=path, run_time=run_time, rate_func=m.smooth, remover=True))
    for line in lines:
        leaf = line.copy()
        anims.append(m.Transform(
            leaf, keys=(None, lambda x: faded(x.rotate(quarter, axis=north, about_point=pivot), 0.0),
                        lambda x: faded(x.rotate(2 * quarter, axis=north, about_point=pivot), 0.0)),
            path_func=path, run_time=run_time, rate_func=m.smooth, remover=True))
        anims.append(m.Transform(line, keys=(None, lambda x: faded(x, 0.0)), run_time=run_time,
                                 rate_func=_step))
    return m.AnimationGroup(*anims)


_step = st.HARD
"""A rate function that jumps at once: the change is made from the first frame after 0
(`style.HARD`)."""


# ── text on the ground: quotations, official text, registers ────────────────────────────


def _wrap_chars(text: str, size: float, width: float, chars: int, *, shot: Shot) -> list[str] | None:
    """`text` on one line, or on two balanced lines, each no wider than `width` units and no
    longer than `chars` characters; None if no break does it."""
    words = text.split()
    if not words:
        return [""]
    spans = _word_spans(words, size, shot, italic=True)
    if spans[-1][1] - spans[0][0] <= width + 1e-9 and len(" ".join(words)) <= chars:
        return [" ".join(words)]
    best: tuple[float, int] | None = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if len(a) > chars or len(b) > chars:
            continue
        worst = max(spans[i - 1][1] - spans[0][0], spans[-1][1] - spans[i][0])
        if worst <= width + 1e-9 and (best is None or worst < best[0] - 1e-9):
            best = (worst, i)
    if best is None:
        return None
    return [" ".join(words[:best[1]]), " ".join(words[best[1]:])]


def quotation(text: str, *, size: float = 52, width: float = 9.0,
              lines: Sequence[str] | None = None, shot: Shot | None = None,
              chars: int | None = None) -> m.VGroup:
    """An on-screen quotation (bible § 7.7): italic, `EDGE` at 0.92, at most two lines.

    Lines break at word boundaries, balanced, to `width` (screen units, scaled with the shot
    as the size is). The voice says the words; the picture only marks them.

    Args:
        text: The words, exactly as the line file has them (with their quotation marks if the
            book prints them).
        size: The Typst size on an 8-unit frame (52).
        width: The measure, in units of an 8-unit frame.
        lines: The lines, if the breaks are chosen by hand (their words must be the text's).
        shot: The shot to size for; the current one if None. Text that first shows after a
            zoom inside its own line is built for the shot it is read in (script/s21.md LR24).
        chars: At most this many characters a line (bible § 7.7: 40), breaking where both
            limits hold; None for the measure alone. `FlatMixin.quote` passes 40.

    Returns:
        The quotation, centered on the origin: one group per line.

    Raises:
        ValueError: If it needs more than two lines (of `chars` characters, if given), or
            `lines` changes the words.
    """
    s_ = _shot(shot)
    if lines is not None:
        rows = [r.strip() for r in lines]
        if " ".join(" ".join(rows).split()) != " ".join(text.split()):
            raise ValueError("quotation: the lines given do not hold the text's words in order")
        if chars is not None and any(len(r) > chars for r in rows):
            raise ValueError(f"quotation: a line given is longer than {chars} characters "
                             "(bible § 7.7)")
    elif chars is not None:
        rows = _wrap_chars(text, size, width * _k(s_), int(chars), shot=s_)
        if rows is None:
            raise ValueError(f"quotation: {text!r} needs more than two lines of {chars} "
                             f"characters at size {size} and width {width} (bible § 7.7)")
    else:
        rows = _wrap(text, size, width * _k(s_), shot=s_, max_lines=2, italic=True)
        if rows is None:
            raise ValueError(f"quotation: {text!r} needs more than two lines at size {size} "
                             f"and width {width}; on-screen quotations are at most two lines")
    if len(rows) > 2:
        raise ValueError("quotation: at most two lines (bible § 7.7)")
    group = _rows_group(rows, size, italic=True, color=st.EDGE, opacity=0.92, shot=s_)
    group.move_to(m.ORIGIN)
    group.set_z_index(st.Z.OVER)
    return group


class Official(m.VGroup):
    """Official text: a small-caps heading over numbered articles (bible § 7.2, § 10).

    Attributes:
        heading: The heading, small caps 32, `STONE`.
        articles: One group per article (its number and its lines), in order.
    """

    heading: m.Mobject
    articles: m.VGroup


def official(heading: str, articles: Sequence[str], *, first: int = 1, width: float = 10.0,
             numbered: bool = True, shot: Shot | None = None) -> Official:
    """Official text (laws, resolutions, penalties): a heading in small caps (32, `STONE`) over
    articles in roman (40, `EDGE`), numbered from `first` ("1.", "2.", ...; Law 3 alone is
    `first=3`), each broken at word boundaries to `width` with a hanging indent. The book's
    wording is kept exactly (an article may be cut short at a clause's end, never reworded).

    Args:
        heading: The heading ("The Female Code").
        articles: The articles' words.
        first: The first article's number.
        width: The measure of the articles' text, in units of an 8-unit frame (scaled with the
            shot as the size is).
        numbered: False sets the articles without numbers (a proclamation's single clause).
        shot: The shot to size for; the current one if None.

    Returns:
        The block, left-aligned and centered on the origin (`.heading`, `.articles`).
    """
    s_ = _shot(shot)
    k = _k(s_)
    head = st.text(heading, 32, smallcaps=True, tracking=0.08, color=st.STONE, shot=s_)
    blocks = []
    number_w = 0.0
    numbers = []
    if numbered:
        for i in range(len(articles)):
            num = st.text(f"{first + i}.", 40, color=st.EDGE, shot=s_)
            numbers.append(num)
            number_w = max(number_w, float(num.width))
    indent = (number_w + 0.28 * k) if numbered else 0.0
    measure = width * k - indent
    pitch = _LEADING * _em(40, s_)
    y = 0.0
    for i, text in enumerate(articles):
        rows = _wrap(text, 40, measure, shot=s_, max_lines=40, balanced=False)
        rows = rows or [text]
        body = _rows_group(rows, 40, align="left", color=st.EDGE, shot=s_)
        body.shift([indent - body.get_left()[0], 0.0, 0.0])
        _set_baseline(body, y)
        parts = [body]
        if numbered:
            num = numbers[i]
            num.shift([0.0 - num.get_left()[0], 0.0, 0.0])
            _set_baseline(num, _baseline(body[0]))
            parts.insert(0, num)
        blocks.append(m.VGroup(*parts))
        y -= pitch * (len(rows) + 0.5)
    arts = m.VGroup(*blocks)
    head.shift([-head.get_left()[0], 0.0, 0.0])
    top = float(arts.get_top()[1]) if blocks else 0.0
    _set_baseline(head, top + 0.38 * k)
    group = Official(head, arts)
    group.heading, group.articles = head, arts
    group.move_to(m.ORIGIN)
    group.set_z_index(st.Z.OVER)
    return group


class Register(m.VGroup):
    """An official register: a small-caps title over a `STONE` rule and rows of name and value.

    Attributes:
        title: The title, small caps 32, `STONE`.
        rule: The rule under it.
        rows: One group per row: its name (roman 40, `EDGE`) and its value (roman 42, `EDGE`,
            right-aligned).
    """

    title: m.Mobject
    rule: m.Mobject
    rows: m.VGroup


def register(title: str, rows: Sequence[tuple[str, str]], *, shot: Shot | None = None) -> Register:
    """The official register of brains in degrees (§ 3, § 5): two columns, names on the left and
    values right-aligned, under a small-caps title with a `STONE` rule (bible § 10).

    Args:
        title: The register's title ("Register of Brains").
        rows: (name, value) pairs, such as ("the Ancestor", "59° 30′").
        shot: The shot to size for; the current one if None.

    Returns:
        The register, centered on the origin (`.title`, `.rule`, `.rows`).
    """
    s_ = _shot(shot)
    k = _k(s_)
    head = st.text(title, 32, smallcaps=True, tracking=0.08, color=st.STONE, shot=s_)
    names = [st.text(n, 40, color=st.EDGE, shot=s_) for n, _ in rows]
    values = [st.text(v, 42, color=st.EDGE, shot=s_) for _, v in rows]
    gap = 0.9 * k
    name_w = max([float(n.width) for n in names] + [0.0])
    value_w = max([float(v.width) for v in values] + [0.0])
    total = max(name_w + gap + value_w, float(head.width))
    pitch = _LEADING * _em(42, s_)
    groups = []
    for i, (n, v) in enumerate(zip(names, values, strict=True)):
        base = -pitch * (i + 1)
        n.shift([-n.get_left()[0], 0.0, 0.0])
        v.shift([total - v.get_right()[0], 0.0, 0.0])
        _set_baseline(n, base)
        _set_baseline(v, base)
        groups.append(m.VGroup(n, v))
    head.shift([-head.get_left()[0], 0.0, 0.0])
    _set_baseline(head, 0.42 * k)
    rule = st.polyline([p(0.0, 0.22 * k), p(total, 0.22 * k)], px=1.5, color=st.STONE, shot=s_)
    body = m.VGroup(*groups)
    group = Register(head, rule, body)
    group.title, group.rule, group.rows = head, rule, body
    group.move_to(m.ORIGIN)
    group.set_z_index(st.Z.OVER)
    return group


def certificate(word: str = "", *, width: float = 1.3, shot: Shot | None = None) -> m.VGroup:
    """A document glyph on the ground (script/s03.md LR4): a `STONE` rectangle (3:4) with three
    short ruled lines and a seal ring at its foot; with `word`, the word in small caps (32,
    `EDGE`) across its middle ("Regular").

    Args:
        word: The word, or "" for a blank certificate.
        width: The paper's width in units.
        shot: The shot to stroke and size for; the current one if None.

    Returns:
        A group centered on the origin with `.paper`, `.lines`, `.seal`, and `.word` (an empty
        group without a word), styled (`restroke`).
    """
    s_ = _shot(shot)
    w, h = width / 2, width * 4 / 3 / 2
    paper = st.polyline([p(-w, h), p(w, h), p(w, -h), p(-w, -h), p(-w, h)], px=1.5, color=st.STONE,
                        shot=s_)
    rules = m.VGroup(*(st.polyline([p(-0.62 * w, y), p(0.62 * w, y)], px=1.0, color=st.STONE, shot=s_)
                       for y in (0.62 * h, 0.44 * h, -0.34 * h)))
    seal = m.Circle(radius=0.16 * width).move_to(p(0.0, -0.68 * h))
    seal_path = st.StyledPath()
    seal_path.set_points(seal.points)
    seal_path.px = 1.5
    seal_path.set_fill(opacity=0).set_stroke(st.STONE, opacity=1.0)
    seal_path.restroke(s_)
    if word:
        label = st.text(word, 32, smallcaps=True, color=st.EDGE, shot=s_)
        if float(label.width) > 1.7 * w:
            label.scale(1.7 * w / float(label.width))
        label.move_to(p(0.0, 0.08 * h))
    else:
        label = m.VGroup()
    group = _Styled(paper, rules, seal_path, label)
    group.paper, group.lines, group.seal, group.word = paper, rules, seal_path, label
    group.set_z_index(st.Z.OVER)
    return group


class _Styled(m.VGroup):
    """A group of styled parts: `restroke` restrokes the members that can be."""

    def restroke(self, shot: Shot | None = None) -> _Styled:
        """Reset the stroke widths of every styled member for a shot."""
        for mob in self.get_family():
            if mob is not self and hasattr(mob, "restroke") and not isinstance(mob, _Styled):
                mob.restroke(shot)
        return self


# ── labels and the dagger ───────────────────────────────────────────────────────────────


def speaker_label(label: str, *, shot: Shot | None = None) -> m.Typst:
    """A play-script speaker label (bible § 7.7): italic, size 40, `STONE`, with its period as
    the line file gives it ("*Sphere.*", "*I.*", "*King.*").

    Args:
        label: The label, such as "Sphere.".
        shot: The shot to size for; the current one if None (`SCREEN` for the screen layer).

    Returns:
        The label, centered on the origin, at the over-diagrams' z (5); the screen layer's
        labels go to `Z.HUD` (22).
    """
    t = st.text(label, 40, italic=True, color=st.STONE, shot=_shot(shot))
    t.set_z_index(st.Z.OVER)
    return t


def dagger(*, shot: Shot | None = None) -> m.Typst:
    """The footnote dagger "†" (bible § 7.7): roman, size 52, `STONE`.

    Args:
        shot: The shot to size for; `SCREEN` (the screen layer's) if None.

    Returns:
        The dagger, centered on the origin; `FlatMixin.line` puts it in the screen layer's top
        right corner, 0.5 u from both edges, while a footnote is read.
    """
    t = st.text("\u2020", 52, color=st.STONE, shot=SCREEN if shot is None else shot)
    t.set_z_index(st.Z.DAGGER)
    return t


# ── the tailpiece (p. 108) ──────────────────────────────────────────────────────────────


def _wavy_cloud(center: np.ndarray, width: float, height: float, *, bumps: int, seed: int,
                start: float = 0.0, end: float = 1.0) -> np.ndarray:
    """Points along the upper outline of a heaped cloud: the upper envelope of overlapping
    circles of varying size, whose crossings make shallow notches between the heaps, falling
    to the base at both ends, with a slight wave (a pen line)."""
    rng = np.random.default_rng(seed)
    x0 = center[0] - width / 2 + start * width
    x1 = center[0] - width / 2 + end * width
    span = x1 - x0
    step = span / bumps
    cx = x0 + step * (np.arange(bumps) + 0.5) + rng.uniform(-0.12, 0.12, bumps) * step
    r = step * rng.uniform(0.62, 0.86, bumps)
    r[bumps // 2] *= 1.25  # the heap in the middle stands highest
    cy = center[1] - 0.35 * r + height * 0.25 * rng.uniform(-1, 1, bumps)
    x = np.linspace(x0 + 0.02 * span, x1 - 0.02 * span, 160)
    tops = np.full_like(x, -np.inf)
    for c, rr, yy in zip(cx, r, cy):
        inside = np.abs(x - c) < rr
        tops[inside] = np.maximum(tops[inside], yy + np.sqrt(rr**2 - (x[inside] - c) ** 2))
    keep = np.isfinite(tops) & (tops > center[1] - 1e-9)
    x, y = x[keep], np.maximum(tops[keep], center[1])
    scale = height / max(1e-9, float(y.max() - center[1]))
    y = center[1] + (y - center[1]) * min(1.0, scale)
    y += 0.01 * width * np.sin(np.linspace(0, 7 * np.pi, len(x)) + rng.random() * 6)
    return np.stack([x, y, np.zeros_like(x)], axis=1)


def _dashes(points: np.ndarray, *, solid: float, shot: Shot, px: float = 1.5, seed: int = 0) -> m.VGroup:
    """A pen line along `points` that is whole in its middle `solid` share and breaks into
    ever shorter dashes and dots toward both ends, as the tailpiece's dissolving clouds do;
    every dash is its own path (so it can drift away by itself)."""
    rng = np.random.default_rng(seed)
    seg = np.linalg.norm(np.diff(points[:, :2], axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(s[-1])
    if total <= 0:
        return m.VGroup()

    def at(d: float) -> np.ndarray:
        return np.array([np.interp(d, s, points[:, i]) for i in range(3)])

    pieces = []
    lo, hi = (1 - solid) / 2 * total, (1 + solid) / 2 * total
    unit = total / 60.0
    # the left end: dashes growing toward the middle, then the whole stretch, then the right end
    d = 0.0
    while d < lo:
        frac = d / max(lo, 1e-9)
        length = unit * (0.15 + 0.85 * frac) * (0.7 + 0.6 * rng.random())
        gap = unit * (0.9 - 0.6 * frac) * (0.7 + 0.6 * rng.random())
        pieces.append((d, min(lo, d + length)))
        d += length + gap
    pieces.append((lo, hi))
    d = hi + unit * 0.3
    while d < total:
        frac = 1 - (d - hi) / max(total - hi, 1e-9)
        length = unit * (0.15 + 0.85 * frac) * (0.7 + 0.6 * rng.random())
        gap = unit * (0.9 - 0.6 * frac) * (0.7 + 0.6 * rng.random())
        pieces.append((d, min(total, d + length)))
        d += length + gap
    out = m.VGroup()
    for a, b in pieces:
        n = max(2, int(math.ceil((b - a) / (total / 120))) + 1)
        pts = [at(a + (b - a) * t) for t in np.linspace(0.0, 1.0, n)]
        if np.linalg.norm(pts[-1] - pts[0]) < 1e-4:
            pts[-1] = pts[0] + np.array([1e-3, 0.0, 0.0])
        dash = st.polyline(pts, px=px, color=st.STONE, shot=shot)
        dash.cap_style = m.CapStyleType.ROUND
        out.add(dash)
    return out


class TheEnd(m.VGroup):
    """The p. 108 tailpiece, "THE END OF FLATLAND" among dissolving clouds, in screen units.

    Attributes:
        letters: "THE END", "OF" with its streaks, and "FLATLAND" with its long F stroke
            (`EDGE`).
        clouds: The cloud outlines (`STONE`), each a group of dashes.
        words: The tiny Tempest phrases threaded along the clouds (italic, `STONE` at 0.5).
    """

    letters: m.VGroup
    clouds: m.VGroup
    words: m.VGroup

    def dissolve_clouds(self, run_time: float = 4.0, *, seed: int = 0) -> m.Animation:
        """The clouds and their words break up dash by dash and drift away, the letters holding
        (script/s22.md LR21). Pure tweens; the pieces stay in the scene, invisible. Each piece
        drifts 0.12 to 0.5 screen units (16 to 64 px at 1080 lines) wherever the tailpiece is
        placed: the drift is scaled with the tailpiece (`add_to_screen` scales it to the frame).

        Args:
            run_time: Seconds.
            seed: The drift's seed.

        Returns:
            The animation.
        """
        rng = np.random.default_rng(seed)
        center = self.letters.get_center()
        built = float(getattr(self, "_letters_width", 0.0))
        unit = float(self.letters.width) / built if built > 0 else 1.0  # its scale since it was built
        pieces = [d for cloud in self.clouds for d in cloud] + list(self.words)
        anims = []
        for piece in pieces:
            c = piece.get_center()
            away = c - center
            away = away / max(1e-6, float(np.linalg.norm(away)))
            drift = unit * (away * (0.12 + 0.35 * rng.random())
                            + np.array([0.0, 0.05 * rng.random(), 0.0]))
            anims.append(piece.animate(run_time=run_time * (0.45 + 0.3 * rng.random()))
                         .shift(drift).set_opacity(0.0))
        order = rng.permutation(len(anims))
        return m.LaggedStart(*(anims[i] for i in order), lag_ratio=min(0.02, 0.6 / max(1, len(anims))),
                             run_time=run_time)


def the_end() -> TheEnd:
    """The p. 108 tailpiece, recreated after the book's figure (bible § 14, script/s22.md): a
    centered block in screen units, about four fifths of the frame's width (the book's is three
    fifths of its text, but the Tempest phrases cannot be set under size 36, bible § 7.2, and
    the clouds that carry them are as wide as they are). "THE END" in
    medium italic capitals a little right of center, its T and E taller; "OF" in small heavy
    capitals below it between short streaks; "FLATLAND" in large capitals across nearly the
    whole width, its F's stem drawn out in a long shallow stroke down to the left; heaped cloud
    outlines in thin wavy `STONE` lines that break into dashes and dots; and the tiny Tempest
    phrases along them, broken and partly illegible as printed. Shown, never read.

    Returns:
        The tailpiece (`.letters`, `.clouds`, `.words`; `dissolve_clouds()`).
    """
    shot = SCREEN
    the = st.text("THE", 64, italic=True, color=st.EDGE, shot=shot)
    end = st.text("END", 64, italic=True, color=st.EDGE, shot=shot)
    for word in (the, end):  # the first capital of each word taller than the others
        first = _glyphs(word)[0]
        first.scale(1.22, about_edge=m.DOWN)
    the.move_to(p(0.0, 1.25))
    end.next_to(the, m.RIGHT, buff=0.32)
    top = m.VGroup(the, end)
    top.move_to(p(0.85, 1.30))
    of = _rich([_Seg("OF", italic=True, bold=True)], 44, color=st.EDGE, shot=shot)
    of.move_to(p(0.45, 0.42))
    streaks = m.VGroup()
    for side in (-1, 1):
        for k, (length, dy) in enumerate(((0.55, 0.06), (0.35, -0.06))):
            x = float(of.get_center()[0]) + side * (0.55 + 0.32 * length + 0.12 * k)
            streaks.add(st.polyline([p(x - length / 2, 0.42 + dy), p(x + length / 2, 0.42 + dy)],
                                    px=1.5, color=st.EDGE, shot=shot))
    flat = st.text("FLATLAND", 112, italic=True, tracking=0.04, color=st.EDGE, shot=shot)
    flat.move_to(p(0.35, -0.55))
    f = _glyphs(flat)[0]
    fb = f.get_corner(m.DL)
    sweep = st.StyledPath()
    sweep.set_points_smoothly([fb + np.array([0.06, 0.02, 0.0]), fb + np.array([-0.55, -0.32, 0.0]),
                               fb + np.array([-1.35, -0.48, 0.0]), fb + np.array([-2.05, -0.50, 0.0])])
    sweep.px = 3.0
    sweep.set_fill(opacity=0).set_stroke(st.EDGE, opacity=1.0)
    sweep.cap_style = m.CapStyleType.ROUND
    sweep.restroke(shot)
    letters = m.VGroup(top, m.VGroup(of, streaks), m.VGroup(flat, sweep))

    clouds = m.VGroup(  # as the book's figure places them
        _dashes(_wavy_cloud(p(-2.75, 1.05), 3.3, 0.62, bumps=4, seed=1), solid=0.50, shot=shot, seed=1),
        _dashes(_wavy_cloud(p(-3.05, -0.02), 2.9, 0.48, bumps=4, seed=2), solid=0.45, shot=shot, seed=2),
        _dashes(_wavy_cloud(p(3.05, 0.28), 2.8, 0.50, bumps=3, seed=3), solid=0.45, shot=shot, seed=3),
        _dashes(np.array([[x, -1.38 + 0.03 * np.sin(3 * x), 0.0] for x in np.linspace(-3.0, 3.9, 40)]),
                solid=0.30, shot=shot, seed=4),
        _dashes(np.array([[x, -1.58 + 0.02 * np.sin(4 * x), 0.0] for x in np.linspace(-1.4, 2.6, 24)]),
                solid=0.15, shot=shot, seed=5),
    )
    words = m.VGroup()
    vision = st.text("The baseless fabric of this vision", 36, italic=True, color=st.STONE,
                     opacity=0.5, shot=shot)
    glyphs = _glyphs(vision)
    legible = set(range(0, 6)) | set(range(len(glyphs) - 6, len(glyphs)))
    rng = np.random.default_rng(1884)
    for i, g in enumerate(glyphs):
        if i not in legible:
            g.set_fill(opacity=0.5 if rng.random() < 0.25 else 0.10)
    vision.move_to(p(-3.25, 0.70)).rotate(0.05, about_point=p(-3.25, 0.70))
    melted = st.text("Melted into air, into thin air", 36, italic=True, color=st.STONE, opacity=0.5,
                     shot=shot)
    melted.move_to(p(3.55, 0.52)).rotate(-0.04, about_point=p(3.55, 0.52))
    such = st.text("Such stuff as dreams", 36, italic=True, color=st.STONE, opacity=0.5, shot=shot)
    such.move_to(p(-2.85, -1.82))
    made = st.text("made of", 36, italic=True, color=st.STONE, opacity=0.5, shot=shot)
    made.move_to(p(0.65, -1.95))
    words.add(vision, melted, such, made)
    end_card = TheEnd(clouds, words, letters)
    end_card.letters, end_card.clouds, end_card.words = letters, clouds, words
    end_card.move_to(m.ORIGIN)
    end_card.set_z_index(st.Z.CARD)
    end_card._letters_width = float(letters.width)  # its scale, for dissolve_clouds's drift
    return end_card


# ── the end credits (bible § 7.6) ───────────────────────────────────────────────────────

_ROLES = {
    "narrator": "A Square, the narrator",
    "sphere": "the Sphere",
    "sphere_unseen": "the Sphere, unseen",
    "king": "the King of Lineland",
    "point": "the Monarch of Pointland",
    "wife": "the Wife",
    "grandson": "the Grandson",
    "pantocyclus": "Pantocyclus",
    "president": "the President of the Council",
    "clerk": "the Chief Clerk",
    "isosceles": "an Isosceles",
    "critic": "a reader in Spaceland",
    "reformer": "the reformers",
    "herald": "the herald",
    "introducer": "the introducer",
    "crowd": "the crowd",
}
"""The cast ids of `flatland/cast.py`, named as the book and the cast file name them."""


def _voice_name(voice: Any) -> str:
    name = str(getattr(voice, "name", voice))
    parts = [piece.split("*")[0].strip() for piece in name.split("+")]
    return " and ".join(parts)


@cache
def _speakers_used() -> tuple[str, ...]:
    import json

    from flatland import lines

    used: list[str] = []
    for f in sorted(lines.LINES_DIR.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for line in data.get("lines", []):
            sp = line.get("speaker")
            if sp and sp not in used:
                used.append(sp)
    return tuple(used)


class Credits(m.VGroup):
    """The end credits' column (bible § 7.6): one member per row, top first.

    Attributes:
        rows: The rows, in order.
    """

    rows: m.VGroup


def credits() -> Credits:
    """The end credits (bible § 7.6), a centered column in screen units whose top row sits at
    the origin, for a crawl rising at 0.5 u/s (screen units).

    Rows: *Flatland: A Romance of Many Dimensions*; by A Square (Edwin A. Abbott); London:
    Seeley & Co., 1884; read unabridged, in American spelling; voices by Kokoro, run offline,
    with each character who speaks in the line files and its Kokoro voice (from
    `flatland/cast.py`); animated with ManimGX 0.1.1; set in New Computer Modern; music
    synthesized in code. Names 42 roman `EDGE`, headings 32 small caps `STONE`. No name appears
    that the book, the cast file, or the software does not supply.

    Returns:
        The column (`.rows`).
    """
    from flatland import cast

    shot = SCREEN
    rows: list[m.Mobject] = []
    gaps: list[float] = []
    paired: set[int] = set()  # rows of a role and its voice, set either side of the middle

    def add(mob: m.Mobject, gap: float, *, pair: bool = False) -> None:
        rows.append(mob)
        gaps.append(gap)
        if pair:
            paired.add(id(mob))

    add(_rich([_Seg("Flatland: A Romance of Many Dimensions", italic=True)], 54, color=st.EDGE,
              shot=shot), 0.0)
    add(st.text("by A Square (Edwin A. Abbott)", 42, color=st.EDGE, shot=shot), 0.75)
    add(st.text("London: Seeley & Co., 1884", 42, color=st.EDGE, shot=shot), 0.62)
    add(st.text("read unabridged, in American spelling", 42, color=st.EDGE, shot=shot), 1.10)
    add(st.text("voices", 32, smallcaps=True, tracking=0.12, color=st.STONE, shot=shot), 1.40)
    add(st.text("by Kokoro, run offline", 42, color=st.EDGE, shot=shot), 0.62)
    used = _speakers_used() or tuple(cast.CAST)
    for sid in cast.CAST:
        if sid not in used:
            continue
        role = _ROLES.get(sid, sid.replace("_", " "))
        voice = _voice_name(cast.CAST[sid])
        row = m.VGroup(
            st.text(role, 42, color=st.EDGE, shot=shot),
            st.text(voice, 36, italic=True, color=st.STONE, shot=shot),
        )
        row[0].shift([-0.25 - row[0].get_right()[0], 0.0, 0.0])
        row[1].shift([0.25 - row[1].get_left()[0], 0.0, 0.0])
        _set_baseline(row[1], _baseline(row[0]))
        add(row, 0.62, pair=True)
    add(st.text("pictures", 32, smallcaps=True, tracking=0.12, color=st.STONE, shot=shot), 1.40)
    add(st.text("animated with ManimGX 0.1.1", 42, color=st.EDGE, shot=shot), 0.62)
    add(st.text("set in New Computer Modern", 42, color=st.EDGE, shot=shot), 0.62)
    add(st.text("music", 32, smallcaps=True, tracking=0.12, color=st.STONE, shot=shot), 1.40)
    add(st.text("synthesized in code", 42, color=st.EDGE, shot=shot), 0.62)
    y = 0.0
    for mob, gap in zip(rows, gaps, strict=True):
        y -= gap
        if id(mob) not in paired:
            mob.shift([-mob.get_center()[0], 0.0, 0.0])
        _set_baseline(mob, y)
    column = Credits(*rows)
    column.rows = m.VGroup(*rows)
    return column
