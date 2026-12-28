"""The spoken lines of the film, read from `film/lines/<section>.json`.

A line file holds a section's lines in order: each line's id, speaker, verbatim text
(American spelling), kind, paragraph, and the pause after it; and the section's parts, the
scenes it is rendered in. Scene code refers to lines by id and marks the words its
animations start on with `cue`; it never retypes the words.

    {
      "section": "s04",
      "title": "Concerning the Women",
      "parts": [{"scene": "S04A", "first": "s04.000", "last": "s04.041"}, ...],
      "unspoken": ["text of the transcript deliberately shown and not read"],
      "lines": [
        {"id": "s04.000", "speaker": "narrator", "kind": "title",
         "text": "Section four. Concerning the Women.", "para": 0, "pause": 1.5},
        {"id": "s04.001", "speaker": "narrator", "kind": "line",
         "text": "If our highly pointed Triangles ...", "para": 1, "pause": 0.45},
        ...
      ]
    }

Kinds: "title" (a section or part title, read aloud), "line" (the book's text), "footnote"
(a footnote, read where its anchor falls, opening with "A note:"), "card" (text shown on
screen and read, such as the title page).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINES_DIR = Path(os.environ.get("FLATLAND_LINES") or ROOT / "film" / "lines")
"""The line files' folder; the environment variable `FLATLAND_LINES` points it elsewhere (the
sample scene's and the tests' lines are in `tests/lines`)."""

PAUSE_IN_PARAGRAPH = 0.45
PAUSE_AFTER_PARAGRAPH = 1.2
PAUSE_AFTER_SECTION = 3.0


@dataclass(frozen=True)
class Line:
    """One spoken line. `label` is a play-script speaker tag the book prints before a
    speech ("Sphere.", "I."): shown on screen, not spoken."""

    id: str
    speaker: str
    text: str
    kind: str = "line"
    para: int = 0
    pause: float = PAUSE_IN_PARAGRAPH
    label: str = ""


@dataclass(frozen=True)
class Part:
    scene: str
    first: str
    last: str


@dataclass(frozen=True)
class Section:
    section: str
    title: str
    lines: dict[str, Line]
    parts: tuple[Part, ...]
    unspoken: tuple[str, ...] = field(default=())

    def __getitem__(self, line_id: str) -> Line:
        try:
            return self.lines[line_id]
        except KeyError:
            raise KeyError(f"{self.section} has no line {line_id!r}") from None

    def part(self, scene: str) -> list[Line]:
        """The lines of one part, in order."""
        for p in self.parts:
            if p.scene == scene:
                ids = list(self.lines)
                return [self.lines[i] for i in ids[ids.index(p.first) : ids.index(p.last) + 1]]
        raise KeyError(f"{self.section} has no part {scene!r}")


@cache
def load(section: str) -> Section:
    """A section's lines, from `film/lines/<section>.json`."""
    data = json.loads((LINES_DIR / f"{section}.json").read_text(encoding="utf-8"))
    lines: dict[str, Line] = {}
    for raw in data["lines"]:
        line = Line(**raw)
        if line.id in lines:
            raise ValueError(f"{section}: line id {line.id!r} appears twice")
        if "[" in line.text or "]" in line.text:
            raise ValueError(f"{line.id}: square brackets are say()'s cue marks; use ( )")
        lines[line.id] = line
    parts = tuple(Part(**p) for p in data.get("parts", []))
    return Section(data["section"], data["title"], lines, parts, tuple(data.get("unspoken", [])))


def cue(text: str, *phrases: str) -> str:
    """The text with each phrase in brackets, for `Scene.say`: each phrase is found after
    the previous one, and an animation given to `say` starts when its phrase is spoken.

    `cue("Imagine a vast sheet of paper", "vast sheet")` is
    `"Imagine a [vast sheet] of paper"`. Raises if a phrase is not found, in order.
    """
    out, at = [], 0
    for phrase in phrases:
        found = re.search(re.escape(phrase), text[at:])
        if not found:
            raise ValueError(f"cue {phrase!r} not found (in order) in: {text!r}")
        begin, end = at + found.start(), at + found.end()
        out += [text[at:begin], "[", text[begin:end], "]"]
        at = end
    out.append(text[at:])
    return "".join(out)
