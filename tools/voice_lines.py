"""Speak every line of the given sections ahead of rendering, into `film/voice/`.

    python tools/voice_lines.py s04 [s05 ...]     (or: all)

Each line is spoken through ManimGX's own cache (`manimgx.audio.sound.cached`) with its
speaker's voice, into the folder the scenes in `film/` read from, so a scene finds every
line already spoken. Lines already in the cache are skipped. Prints the running total of
audio and the time each section took.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from manimgx.audio.sound import cached  # noqa: E402

from flatland.cast import voice  # noqa: E402
from flatland.lines import LINES_DIR, load  # noqa: E402

VOICE_DIR = ROOT / "film" / "voice"  # where ManimGX looks for scenes in film/


def main(argv: list[str]) -> int:
    stems = sorted(p.stem for p in LINES_DIR.glob("*.json")) if argv == ["all"] else argv
    total = 0.0
    for stem in stems:
        started = time.time()
        seconds = 0.0
        for line in load(stem).lines.values():
            speech = cached(voice(line.speaker), line.text, VOICE_DIR)
            seconds += speech.duration
        total += seconds
        print(f"{stem}: {seconds / 60:.1f} min of speech ({time.time() - started:.0f} s);"
              f" total {total / 60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
