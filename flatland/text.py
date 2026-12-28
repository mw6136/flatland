"""The book's text as the film speaks and captions it.

`americanize` turns Abbott's British spellings into American ones (the owner's standing
preference for every caption and on-screen text); `book_words` and `line_words` reduce a
transcript and a line file to comparable word lists, so a check can prove that the lines
hold every word of the book, in order (`tools/check_lines.py`).
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Every British spelling in the 1884 text (found by scanning the transcript), and its
# American form. Matched as whole words; a capital initial is kept.
AMERICAN: dict[str, str] = {
    "apologised": "apologized",
    "behaviour": "behavior",
    # a phrase, not the word: the participle of § 19 ("burnt in upon my brain") takes the owner's
    # "burned"; § 8's pigment "burnt umber" keeps its name
    "burnt in": "burned in",
    "centre": "center",
    "centres": "centers",
    "civilised": "civilized",
    "colour": "color",
    "coloured": "colored",
    "colourless": "colorless",
    "colours": "colors",
    "counsellors": "counselors",
    "defence": "defense",
    "disfavour": "disfavor",
    "dishonouring": "dishonoring",
    "di\u00e6tetic": "dietetic",
    "\u00e6sthetic": "aesthetic",
    "\u00e6sthetically": "aesthetically",
    "draught": "draft",
    "draughts": "drafts",
    "endeavour": "endeavor",
    "endeavoured": "endeavored",
    "endeavouring": "endeavoring",
    "enquire": "inquire",
    "favour": "favor",
    "favourable": "favorable",
    "favourably": "favorably",
    "favourite": "favorite",
    "five-coloured": "five-colored",
    "for ever": "forever",
    "grey": "gray",
    "harmonise": "harmonize",
    "honour": "honor",
    "honourable": "honorable",
    "humour": "humor",
    "labour": "labor",
    "laboured": "labored",
    "labours": "labors",
    "lustre": "luster",
    "marvellous": "marvelous",
    "monopolising": "monopolizing",
    "moveable": "movable",
    "neighbour": "neighbor",
    "neighbourhood": "neighborhood",
    "neighbouring": "neighboring",
    "neighbours": "neighbors",
    "offence": "offense",
    "practised": "practiced",
    "recognise": "recognize",
    "recognised": "recognized",
    "rivalled": "rivaled",
    "six-coloured": "six-colored",
    "skilful": "skillful",
    "skilfully": "skillfully",
    "sombre": "somber",
    "theatre": "theater",
    "traveller": "traveler",
    "travelling": "traveling",
    "tricoloured": "tricolored",
    "unfavourable": "unfavorable",
    "vigour": "vigor",
    "vulgarise": "vulgarize",
    "worshipped": "worshiped",
}
_AMERICAN_RE = re.compile(
    r"\b(" + "|".join(sorted(map(re.escape, AMERICAN), key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def americanize(text: str) -> str:
    """The text with American spellings, keeping each word's capitalization."""

    def swap(match: re.Match[str]) -> str:
        word = match.group(0)
        american = AMERICAN[word.lower()]
        if word.isupper() and len(word) > 1:
            return american.upper()
        if word[0].isupper():
            return american[0].upper() + american[1:]
        return american

    return _AMERICAN_RE.sub(swap, text)


# The end of a sentence: a full stop, question, or exclamation mark, and any closing marks.
_SENTENCE_END = r"[.!?][\u201d\u2019\"')]*"


def plain(text: str) -> str:
    """Prose without Markdown: no emphasis marks, comments, figure blocks, or headings.

    A footnote's text is spoken where its anchor falls, after the sentence that carries the
    anchor (brief § 1), so it is moved there from its definition (§ 3's anchor ends the first
    of two sentences; § 4's and § 15's sentences end their paragraphs).
    """
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    notes: dict[str, str] = {}
    kept = []
    for line in text.splitlines():
        stripped = line.strip()
        note = re.fullmatch(r"\[\^(\d+)\]:\s*(.*)", stripped)
        if note:  # a footnote's text: placed at its anchor below
            notes[note.group(1)] = note.group(2)
            kept.append(f"\x00{note.group(1)}\x00")
            continue
        if stripped.startswith((">", "#", "|")):
            continue
        kept.append(line)
    text = "\n".join(kept)
    placed: set[str] = set()

    def note_text(number: str) -> str:
        placed.add(number)
        return notes.get(number, "")

    # an anchor just after a sentence's end: the note follows at once
    text = re.sub(rf"({_SENTENCE_END})\[\^(\d+)\]",
                  lambda m: f"{m.group(1)} {note_text(m.group(2))} ", text)
    # an anchor inside a sentence: the note follows the end of that sentence
    text = re.sub(rf"\[\^(\d+)\](.*?{_SENTENCE_END})(?=\s|$)",
                  lambda m: f"{m.group(2)} {note_text(m.group(1))} ", text)
    # a definition whose note found its anchor leaves nothing behind; one without stays put
    text = re.sub(r"\x00(\d+)\x00",
                  lambda m: " " if m.group(1) in placed else notes[m.group(1)], text)
    text = re.sub(r"\[\^\d+\]", " ", text)  # anchors without a note
    return text.replace("*", "").replace("_", " ")


def words(text: str) -> list[str]:
    """The words of a text, lower case, without punctuation (hyphens and dashes split)."""
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = re.sub(r"[\u2014\u2013\-]", " ", text)
    return [w.strip("'").lower() for w in re.findall(r"[A-Za-z0-9'\u00e9]+", text) if w.strip("'")]


def book_words(stem: str) -> list[str]:
    """The words of one transcript in `book/sections/`, American spelling."""
    text = (ROOT / "book" / "sections" / f"{stem}.md").read_text(encoding="utf-8")
    return words(americanize(plain(text)))
