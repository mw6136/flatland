"""Keep film/voice/ in step with the line files and the pronunciation rules.

    python tools/clean_voice.py                       (lists what is out of date)
    python tools/clean_voice.py --trash DIR           (moves stale files into DIR)
    python tools/clean_voice.py --trash DIR --orphans (moves orphans into DIR as well)

Cached audio goes out of date in two ways:

- stale: the line is unchanged, but `flatland.voices.spoken` now reads it differently (a
  pronunciation fix). ManimGX's cache key covers only the voice and the caption text, so it
  cannot see this; `film/voice/spoken.jsonl` records what each file was synthesized from.
  A file with no record counts as stale. Moving a stale file out of the cache makes the next
  render or voicing sweep synthesize the line again.
- orphan: no line file holds the line any more (its text, speaker, or voice changed). An orphan
  is harmless, so it is only moved with --orphans. Scenes that speak text outside the line
  files (none should) would lose that audio: check the list first.

Files are moved, never deleted, so a mistake can be undone by moving them back.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from flatland.cast import voice  # noqa: E402
from flatland.lines import LINES_DIR, Line, load  # noqa: E402
from flatland.voices import cache_stem, spoken, spoken_record  # noqa: E402

VOICE_DIR = ROOT / "film" / "voice"
NOT_AUDIO = {".txt", ".jsonl"}
SAMPLE_LINES = ROOT / "tests" / "lines" / "t02.json"
"""The sample scene's lines (film/sample.py): they speak from film/voice too."""


def stem_for(speaker: str, text: str) -> str:
    """The file stem ManimGX 0.1.1 gives a line in its voice cache."""
    return cache_stem(voice(speaker), text)


def expected() -> dict[str, Line]:
    """Every current line (the film's and the sample scene's), by the cache stem its audio has."""
    load.cache_clear()
    out = {stem_for(line.speaker, line.text): line
           for path in sorted(LINES_DIR.glob("*.json"))
           for line in load(path.stem).lines.values()}
    if SAMPLE_LINES.is_file():
        import json

        for raw in json.loads(SAMPLE_LINES.read_text(encoding="utf-8"))["lines"]:
            line = Line(raw["id"], raw["speaker"], raw["text"])
            out.setdefault(stem_for(line.speaker, line.text), line)
    return out


def out_of_date() -> tuple[list[tuple[Line, str | None]], list[str]]:
    """(stale lines with what they were spoken from, orphan stems) in the cache now."""
    lines = expected()
    record = spoken_record()
    cached = {p.stem for p in VOICE_DIR.glob("*") if p.is_file() and p.suffix not in NOT_AUDIO}
    stale = [(line, record.get(stem)) for stem, line in lines.items()
             if stem in cached and record.get(stem) != spoken(line.text)]
    orphans = sorted(cached - set(lines))
    return stale, orphans


def move(stems: list[str], trash: Path) -> int:
    """Move each stem's files (audio and word timings) from the cache into `trash`."""
    trash.mkdir(parents=True, exist_ok=True)
    moved = 0
    for stem in stems:
        for p in VOICE_DIR.glob(f"{stem}.*"):
            target = trash / p.name
            if target.exists():
                target.unlink()  # an older copy moved aside before; this one is newer
            shutil.move(p, target)
            moved += 1
    return moved


def main(argv: list[str]) -> int:
    stale, orphans = out_of_date()
    for line, was in stale:
        print(f"stale  {line.id}: {'no record' if was is None else 'reads differently now'}")
    print(f"{len(stale)} stale lines; {len(orphans)} orphan files")
    if "--trash" in argv:
        trash = Path(argv[argv.index("--trash") + 1])
        stems = [stem_for(line.speaker, line.text) for line, _ in stale]
        if "--orphans" in argv:
            stems += orphans
        print(f"moved {move(stems, trash)} files to {trash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
