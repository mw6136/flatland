"""Speak the film's lines in the background as their line files become final.

    python tools/voice_daemon.py [--until-done] [--idle-exit MINUTES] [--trash DIR]

A section is ready when its line file has parts (the script writer's last step) and passes
tools/check_lines.py. Each sweep first moves aside the cached lines that the pronunciation
rules now read differently (tools/clean_voice.py, into --trash, by default a folder in the
system's temporary directory), then speaks, in film order, every line of every ready section
that is not in `film/voice/`, through ManimGX's own cache. So a line edited later is spoken
again on the next sweep, and unchanged lines are never spoken twice.

Every sweep runs in a fresh Python process, so edits to the line files, the spelling list,
the pronunciation rules, or the cast take effect at the next sweep without a restart.
Between sweeps it sleeps a minute. With --until-done it exits after a sweep in which every
section was ready and nothing was left to speak; with --idle-exit it also exits after that
many minutes with nothing to do. Progress goes to stdout and to film/voice/progress.txt.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOICE_DIR = ROOT / "film" / "voice"
ORDER = [
    "s00_front", "s01", "s02", "s03", "s04", "s05", "s06", "s07", "s08", "s09", "s10", "s11",
    "s12", "s12b_part2_title", "s13", "s14", "s15", "s16", "s17", "s18", "s19", "s20", "s21",
    "s22",
]
DEFAULT_TRASH = Path(tempfile.gettempdir()) / "flatland_voice_trash"


def log(message: str) -> None:
    line = f"{time.strftime('%m-%d %H:%M')} {message}"
    print(line, flush=True)
    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    with open(VOICE_DIR / "progress.txt", "a", encoding="utf-8") as out:
        out.write(line + "\n")


def sweep(trash: Path) -> dict[str, int]:
    """One pass, in this process: returns sections ready and lines spoken."""
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "tools"))
    from manimgx.audio.sound import cached

    import clean_voice
    import flatland.lines as lines_module
    from check_lines import check
    from flatland.cast import voice

    stale, _ = clean_voice.out_of_date()
    if stale:
        stems = [clean_voice.stem_for(line.speaker, line.text) for line, _ in stale]
        clean_voice.move(stems, trash)
        log(f"moved {len(stale)} stale lines aside (spoken from older rules): "
            + ", ".join(line.id for line, _ in stale[:12]) + (" ..." if len(stale) > 12 else ""))
    n_ready = spoken = 0
    for stem in ORDER:
        lines_module.load.cache_clear()
        try:
            section = lines_module.load(stem)
            ready = bool(section.parts) and not check(stem)
        except Exception:  # a file being written, or invalid for now
            ready = False
        if not ready:
            continue
        n_ready += 1
        started, seconds, new = time.time(), 0.0, 0
        for line in section.lines.values():
            t0 = time.time()
            speech = cached(voice(line.speaker), line.text, VOICE_DIR)
            if time.time() - t0 > 0.3:  # a cache hit reads two small files; speaking takes seconds
                new += 1
                seconds += speech.duration
        if new:
            spoken += new
            log(f"{stem}: spoke {new} lines, {seconds / 60:.1f} min of speech "
                f"in {(time.time() - started) / 60:.1f} min")
    return {"ready": n_ready, "spoken": spoken}


def main(argv: list[str]) -> int:
    trash = Path(argv[argv.index("--trash") + 1]) if "--trash" in argv else DEFAULT_TRASH
    if "--once" in argv:
        print("RESULT " + json.dumps(sweep(trash)), flush=True)
        return 0
    until_done = "--until-done" in argv
    idle_exit = float(argv[argv.index("--idle-exit") + 1]) if "--idle-exit" in argv else None
    log(f"started; stale audio goes to {trash}")
    idle_since = time.time()
    while True:
        child = subprocess.run([sys.executable, __file__, "--once", "--trash", str(trash)],
                               capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
        result = {"ready": 0, "spoken": 0}
        for row in child.stdout.splitlines():  # the child has logged its lines to progress.txt
            if row.startswith("RESULT "):
                result = json.loads(row[7:])
            else:
                print(row, flush=True)
        if child.returncode != 0:
            log(f"sweep failed ({child.returncode}): {child.stderr.strip()[-600:]}")
        if result["spoken"]:
            idle_since = time.time()
        if until_done and result["ready"] == len(ORDER) and not result["spoken"]:
            log("every section is ready and spoken")
            return 0
        if idle_exit is not None and time.time() - idle_since > idle_exit * 60:
            log(f"idle for {idle_exit} min; {result['ready']} of {len(ORDER)} sections ready")
            return 0
        time.sleep(60)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
