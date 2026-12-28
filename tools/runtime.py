"""Estimate the film's running time, part by part, from the line files (docs/runtime.md).

    python tools/runtime.py            (prints the table of docs/runtime.md in Markdown)

Each part's time is its lines' speech, their pauses (from the line file), and the fixed picture
time around them. A line already voiced in `film/voice/` counts with the time it holds the scene:
its clip's length, or its last word's end plus 0.35 s if a reverb tail of at least 0.35 s rings on
after that (docs/rulings.md 23b, `flatland.scene.hold_time`); any other line is estimated from a model fitted to the voiced narrator
lines (a constant and terms in words, clauses, sentences, and characters), scaled for its speaker
from that speaker's voiced lines. When every line is voiced, the estimate is a measurement.
Reads only; synthesizes nothing.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from flatland.cast import voice  # noqa: E402
from flatland.scene import hold_time  # noqa: E402  # docs/rulings.md 23b

ORDER = ["s00_front", "s01", "s02", "s03", "s04", "s05", "s06", "s07", "s08", "s09", "s10", "s11",
         "s12", "s12b_part2_title", "s13", "s14", "s15", "s16", "s17", "s18", "s19", "s20", "s21",
         "s22"]
# speakers not voiced yet: a scale by kin (reverb tails lengthen a line, a faster voice shortens it)
KIN = {"point": 1.45, "president": 0.92, "clerk": 0.86, "isosceles": 0.86, "herald": 1.05}
CARD, OPEN_LATER, CLOSE_PART, CLOSE_SECTION = 1.7, 1.8, 0.6, 1.0   # seconds, bible § 7.3, § 9
OPEN_SHORT = {"S13B": 1.2, "S14B": 1.2}                              # their scripts' opening beats
CREDITS = 0.5 + 180.0 + 2.0                                          # docs/sound.md § 3.3, END


def clips() -> dict[tuple[str, str], float]:
    """The voice cache: (text, voice repr) -> seconds."""
    out = {}
    for meta in (ROOT / "film" / "voice").glob("*.json"):
        data = json.loads(meta.read_text(encoding="utf-8"))
        audio = meta.with_suffix(data.get("suffix", ".flac"))
        if audio.exists():
            try:
                length = sf.info(str(audio)).duration
            except RuntimeError:  # a clip being written
                continue
            words = data.get("words") or []
            # docs/rulings.md 23b: a line holds the scene as the scene plays it
            length = hold_time(length, float(words[-1][2]) if words else None)
            out[(data["text"], data["voice"])] = length
    return out


def features(text: str) -> np.ndarray:
    words = len(text.split())
    clauses = len(re.findall(r"[,;:\u2014\u2013()]", text))
    sentences = max(1, len(re.findall(r"[.!?](?=\s|$|[\u201d\u2019\"])", text)))
    chars = len(re.sub(r"\s", "", text))
    return np.array([1.0, words, clauses, sentences, chars])


def main() -> int:
    cache = clips()
    sections = {s: json.loads((ROOT / "film" / "lines" / f"{s}.json").read_text(encoding="utf-8"))
                for s in ORDER}
    every = [ln for s in ORDER for ln in sections[s]["lines"]]

    def measured(ln: dict) -> float | None:
        return cache.get((ln["text"], repr(voice(ln["speaker"]))))

    pairs = [(features(ln["text"]), measured(ln)) for ln in every if ln["speaker"] == "narrator"]
    pairs = [(x, y) for x, y in pairs if y is not None]
    coef = np.linalg.lstsq(np.array([x for x, _ in pairs]), np.array([y for _, y in pairs]),
                           rcond=None)[0]
    scale: dict[str, float] = {"narrator": 1.0}
    for spk in {ln["speaker"] for ln in every} - {"narrator"}:
        known = [(features(ln["text"]) @ coef, measured(ln)) for ln in every
                 if ln["speaker"] == spk and measured(ln) is not None]
        scale[spk] = (sum(y for _, y in known) / sum(x for x, _ in known) if len(known) >= 3
                      else KIN.get(spk, 1.0))

    print("| Part | Lines | Voiced | Speech | Pauses | Other | Total |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    film = 0.0
    for stem in ORDER:
        data = sections[stem]
        lines = data["lines"]
        ids = [ln["id"] for ln in lines]
        for k, part in enumerate(data["parts"]):
            seg = lines[ids.index(part["first"]): ids.index(part["last"]) + 1]
            times = {}
            voiced = 0
            for ln in seg:
                t = measured(ln)
                voiced += t is not None
                times[ln["id"]] = (t if t is not None else
                                   float(features(ln["text"]) @ coef) * scale[ln["speaker"]])
            speech = sum(times.values())
            pauses = sum(ln["pause"] for ln in seg)
            last = k == len(data["parts"]) - 1
            if part["scene"] == "S00":
                other = 22.0 + 21.5 + 3.5          # the void, the silent Contents, the last beat
            elif part["scene"] == "S12B":
                other = 21.0 - speech - pauses     # the part_two phrase sets the length
            else:
                first = seg[0].get("kind") == "title"
                other = CARD if first else OPEN_SHORT.get(part["scene"], OPEN_LATER)
                other += CLOSE_SECTION if last else CLOSE_PART
                if part["scene"] == "S15B":
                    other += 1.0                   # held for st_millennium
                if part["scene"] == "S22B":        # the finale: 46 s from the start of s22.053
                    s053 = next(ln for ln in seg if ln["id"] == "s22.053")
                    other += max(0.0, 46.0 - times["s22.053"] - s053["pause"])
            total = speech + pauses + other
            film += total
            print(f"| {part['scene']} ({part['first']}–{part['last']}) | {len(seg)} | {voiced} "
                  f"| {speech / 60:.2f} min | {pauses:.1f} s | {other:.1f} s | {total / 60:.2f} min |")
    film += CREDITS
    print(f"| Credits | 0 | 0 | 0 | 0 | {CREDITS:.1f} s | {CREDITS / 60:.2f} min |")
    print(f"\nFilm: {film / 60:.1f} min ({film / 3600:.2f} h)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
