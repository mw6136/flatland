"""Prove that a section's line file speaks every word of the book, in order, and nothing else.

    python tools/check_lines.py s04 [s05 ...]     (or: all)

For each section it compares the words of `book/sections/<s>.md` (American spelling,
without headings, figure blocks, or comments, footnotes included) with the words of
`film/lines/<s>.json` (without title lines and the "A note:" that opens a footnote, and
with the file's "unspoken" passages taken out of the book's side). It also checks the
speakers, the American spelling, the pauses, and the parts. Exit code 1 on any problem.
"""

from __future__ import annotations

import difflib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flatland.cast import CAST  # noqa: E402
from flatland.lines import LINES_DIR, load  # noqa: E402
from flatland.text import americanize, book_words, words  # noqa: E402


def check(stem: str) -> list[str]:
    problems: list[str] = []
    section = load(stem)
    book = book_words(stem)
    for passage in section.unspoken:
        cut = words(americanize(passage))
        for i in range(len(book) - len(cut) + 1):
            if book[i : i + len(cut)] == cut:
                del book[i : i + len(cut)]
                break
        else:
            problems.append(f"unspoken passage not found in the book: {passage[:60]!r}")
    spoken: list[str] = []
    for line in section.lines.values():
        if line.speaker not in CAST:
            problems.append(f"{line.id}: unknown speaker {line.speaker!r}")
        if americanize(line.text) != line.text:
            problems.append(f"{line.id}: British spelling left in: {line.text[:60]!r}")
        if not 0 <= line.pause <= 8:
            problems.append(f"{line.id}: pause {line.pause} out of range")
        if line.kind not in ("title", "line", "footnote", "card"):
            problems.append(f"{line.id}: unknown kind {line.kind!r}")
        if line.kind == "title":
            continue
        w = words(line.label) + words(line.text)
        if line.kind == "footnote" and w[:2] == ["a", "note"]:
            w = w[2:]
        spoken += w
    ids = list(section.lines)
    covered: list[str] = []
    for part in section.parts:
        if part.first not in section.lines or part.last not in section.lines:
            problems.append(f"part {part.scene}: unknown first or last line")
            continue
        covered += ids[ids.index(part.first) : ids.index(part.last) + 1]
    if section.parts and covered != ids:
        problems.append("the parts do not cover every line exactly once, in order")
    matcher = difflib.SequenceMatcher(a=book, b=spoken, autojunk=False)
    for op, a0, a1, b0, b1 in matcher.get_opcodes():
        if op == "equal":
            continue
        context = " ".join(book[max(0, a0 - 6) : a0])
        problems.append(
            f"{op}: book has {' '.join(book[a0:a1])!r}, lines have {' '.join(spoken[b0:b1])!r}"
            f" (after ...{context!r})"
        )
    return problems


def main(argv: list[str]) -> int:
    stems = sorted(p.stem for p in LINES_DIR.glob("*.json")) if argv == ["all"] else argv
    failed = 0
    for stem in stems:
        problems = check(stem)
        words_spoken = sum(
            len(words(line.text)) for line in load(stem).lines.values()
        )
        print(f"{stem}: {'OK' if not problems else f'{len(problems)} problem(s)'}"
              f" ({len(load(stem).lines)} lines, {words_spoken} words)")
        for p in problems[:40]:
            print("   ", p)
        failed += bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
