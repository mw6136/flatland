"""Draft a section's line file from its transcript: one line per sentence, in order.

    python tools/split_lines.py s04 [s05 ...]     (or: all)      [--force]

Writes `film/lines/<s>.json` (refusing to overwrite unless --force) with:
- a title line, "Section four. Concerning the Women.", read aloud;
- every sentence of the transcript as a line, in American spelling, numbered by paragraph,
  sentences over 45 words split at a semicolon, colon, or dash;
- each footnote as a line of kind "footnote", opening "A note:", after the sentence that
  carries its anchor;
- play-script speeches ("*Sphere.* Oh, certainly.") with the tag as the line's label and the
  speaker set from it;
- pauses: 0.45 s within a paragraph, 1.2 s after one, 3 s after the last line.
The script writers then fix speakers in quoted dialogue and choose the parts. The front
matter and title pages (s00_front, s12b_part2_title) are drafted the same way and need the
most editing.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from flatland.lines import (  # noqa: E402
    LINES_DIR,
    PAUSE_AFTER_PARAGRAPH,
    PAUSE_AFTER_SECTION,
    PAUSE_IN_PARAGRAPH,
)
from flatland.text import americanize  # noqa: E402

NUMBERS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty twenty-one twenty-two"
).split()

LABELS = {  # play-script tags and who speaks them
    "Sphere.": "sphere",
    "Stranger.": "sphere",
    "I.": "narrator",
    "King.": "king",
}

# Abbreviations after which a full stop does not end a sentence.
_ABBREVIATIONS = re.compile(
    r"(?:\b(?:Mr|Mrs|Dr|St|No|viz|vol|cf|Lit|Ch|Fig|Figs|fig|figs)\.|\b[A-Z]\.|\bi\.e\.|\be\.g\.)$"
)
_END = re.compile(r"[.!?][\u201d\u2019\"')]*$")


def paragraphs(markdown: str) -> list[str]:
    """The transcript's paragraphs, without comments, headings, figures, or tables;
    footnote definitions are kept as their own paragraphs, marked `[^n]:`."""
    lines = []
    for line in markdown.splitlines():
        stripped = line.strip()
        if re.fullmatch(r"<!--.*?-->", stripped):
            continue  # a comment on its own line joins the paragraph around it
        stripped = re.sub(r"<!--.*?-->", "", stripped).strip()
        if stripped.startswith(("#", ">", "|")):
            lines.append("")
            continue
        lines.append(stripped)
    out, current = [], []
    for line in lines + [""]:
        if line:
            current.append(line)
        elif current:
            out.append(" ".join(current))
            current = []
    return out


def sentences(paragraph: str) -> list[str]:
    """A paragraph's sentences."""
    tokens = paragraph.split(" ")
    out, current = [], []
    for i, token in enumerate(tokens):
        current.append(token)
        following = tokens[i + 1] if i + 1 < len(tokens) else ""
        if (
            _END.search(token)
            and not _ABBREVIATIONS.search(token.rstrip("\u201d\u2019\"')"))
            and (not following or re.match(r"[\u201c\u2018\"'(*]?[A-Z0-9]", following))
        ):
            out.append(" ".join(current))
            current = []
    if current:
        out.append(" ".join(current))
    merged: list[str] = []
    for s in (s for s in out if s.strip()):
        if merged and re.fullmatch(r"\(?\d+\)?\.?", merged[-1].strip()):
            merged[-1] = f"{merged[-1]} {s}"  # "1." of a numbered clause opens its sentence
        else:
            merged.append(s)
    return merged


def shorter(sentence: str, limit: int = 45) -> list[str]:
    """A long sentence split at semicolons, colons, or dashes into pieces of at least 8
    words, as evenly as possible; a short one as it is."""
    words = sentence.split()
    if len(words) <= limit:
        return [sentence]
    cuts = [m.end() for m in re.finditer(r"(?:;|:|\u2014)\s?", sentence)]
    best = None
    for cut in cuts:
        left, right = sentence[:cut].strip(), sentence[cut:].strip()
        if len(left.split()) >= 8 and len(right.split()) >= 8:
            balance = abs(len(left.split()) - len(right.split()))
            if best is None or balance < best[0]:
                best = (balance, left, right)
    if best is None:
        return [sentence]
    return shorter(best[1], limit) + shorter(best[2], limit)


def draft(stem: str) -> dict:
    markdown = (ROOT / "book" / "sections" / f"{stem}.md").read_text(encoding="utf-8")
    heading = next((l for l in markdown.splitlines() if l.startswith("# ")), "# ")
    found = re.match(r"#\s*§\s*(\d+)\.\s*[\u2014-]\s*(.*)", heading)
    title = heading.lstrip("# ").strip()
    lines: list[dict] = []
    if found:
        number, title = int(found.group(1)), found.group(2).strip()
        title = re.sub(r"\s*\[sic.*\]$", "", title).replace(" ana ", " and ")
        title = title[0].upper() + title[1:]
        spoken = title if title.endswith(".") else title + "."
        lines.append({"speaker": "narrator", "kind": "title", "para": 0, "pause": 1.5,
                      "text": americanize(f"Section {NUMBERS[number]}. {spoken}")})
    paras = paragraphs(markdown)
    notes = {}
    for p in paras:
        if m := re.match(r"\[\^(\d+)\]:\s*(.*)", p):
            notes[m.group(1)] = m.group(2)
    number_of_para = 0
    for p in paras:
        if re.match(r"\[\^\d+\]:", p):
            continue
        number_of_para += 1
        speaker, label = "narrator", ""
        tag = re.match(r"\*([A-Z][a-z]*\.)\*\s*", p)
        if tag and tag.group(1) in LABELS:
            label, speaker = tag.group(1), LABELS[tag.group(1)]
            p = p[tag.end():]
        for sentence in sentences(p):
            anchors = re.findall(r"\[\^(\d+)\]", sentence)
            clean = re.sub(r"\s*\[\^\d+\]", "", sentence).replace("*", "")
            for piece in shorter(clean):
                lines.append({"speaker": speaker, "kind": "line", "para": number_of_para,
                              "pause": PAUSE_IN_PARAGRAPH, "text": americanize(piece),
                              "label": label})
                label = ""  # the tag goes with the speech's first line
            for a in anchors:
                text = notes.get(a, "").replace("*", "")
                lines.append({"speaker": "narrator", "kind": "footnote",
                              "para": number_of_para, "pause": PAUSE_IN_PARAGRAPH,
                              "text": americanize(f"A note: {text}"), "label": ""})
        if lines:
            lines[-1]["pause"] = PAUSE_AFTER_PARAGRAPH
    if lines:
        lines[-1]["pause"] = PAUSE_AFTER_SECTION
    for i, line in enumerate(lines):
        line["id"] = f"{stem.split('_')[0]}.{i:03d}"
        if not line.get("label"):
            line.pop("label", None)
    ordered = [{k: l[k] for k in ("id", "speaker", "kind", "para", "pause", "text", "label") if k in l}
               for l in lines]
    return {"section": stem, "title": americanize(title.rstrip(".")), "parts": [],
            "unspoken": [], "lines": ordered}


def main(argv: list[str]) -> int:
    force = "--force" in argv
    argv = [a for a in argv if a != "--force"]
    stems = (
        sorted(p.stem for p in (ROOT / "book" / "sections").glob("s*.md"))
        if argv == ["all"] else argv
    )
    LINES_DIR.mkdir(parents=True, exist_ok=True)
    for stem in stems:
        target = LINES_DIR / f"{stem}.json"
        if target.exists() and not force:
            print(f"{stem}: exists, skipped (use --force)")
            continue
        data = draft(stem)
        target.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{stem}: {len(data['lines'])} lines")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
