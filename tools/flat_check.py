"""Check the layout of a `TiltScene`'s flat stretches: `manimgx inspect` on its flat preview.

    python tools/flat_check.py S17                   at the end of every play (inspect's sampling)
    python tools/flat_check.py S22B -t 120,180.5,end at those times (seconds, or "end")
    python tools/flat_check.py --file film/s17.py S17
    python tools/flat_check.py --file F --section S --lines DIR SCENE
                                                     a scene outside the playlist
    options: --out DIR (default drafts/; the sheets go to <out>/<Scene>-flat/)

`manimgx inspect` skips its layout checks in 3D scenes ("layout: not checked (a 3D scene)"), and
S17 and S22B are `TiltScene`s that stay flat for all but their last shots (script/s17.md LR5,
s22.md LR22). With `FLATLAND_FLAT=1` the library builds a `TiltScene` as a 2D scene
(`flatland.scene.TiltScene.flat_preview`): `tilt`, `flatten`, and `lift` become waits of their
run times, so the timing is the scene's, and every text on screen gets the "covered",
"crossing", "clipped", and "small" checks of a 2D part (bible § 7.7, § 13.3). The tilted shots
themselves show flat in the sheets; judge only the flat stretches.

Writes `<out>/<Scene>-flat/storyboard.png` (six moments a sheet; more as storyboard-2.png ...)
and `inspect.txt`, prints the report's end, and exits with inspect's code: 0 no layout problems,
1 layout problems, anything else a failure. The inspection's bed carry goes to `<out>/carry/`,
never to `film/out/carry/` (tools/draft.py's rule). Docs: docs/library.md § 4, § 18.
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import draft as drafting  # noqa: E402
import render_film as rf  # noqa: E402


def moments(times: list[str] | None) -> list[tuple[str, float]]:
    """The moments asked for: (name, seconds), "end" as infinity; none for inspect's own
    sampling (the end of every play)."""
    out: list[tuple[str, float]] = []
    for t in times or []:
        t = t.strip()
        if not t:
            continue
        if t.lower() == "end":
            out.append(("end", math.inf))
        else:
            v = max(0.0, float(t))
            out.append((f"t{v:06.2f}", v))
    return out


def flat_check(part: rf.Part, *, times: list[str] | None = None, out: Path = drafting.DRAFTS,
               echo=print) -> tuple[int, list[Path], str]:  # noqa: ANN001
    """Inspect a part's flat preview.

    Args:
        part: The part (a `TiltScene`; a 2D part is inspected as it is).
        times: Seconds or "end"; None for the end of every play.
        out: The drafts folder.
        echo: Where progress goes.

    Returns:
        inspect's exit code (0: no layout problems, 1: problems), the storyboard sheets, and
        inspect's output.
    """
    folder = out / f"{part.scene}-flat"
    wanted = moments(times)
    echo(f"flat_check: manimgx inspect on {part.scene}'s flat preview"
         f"{f' at {len(wanted)} moment(s)' if wanted else ' at the end of every play'}")
    code, sheets, output = drafting.inspect(part, wanted, math.inf, folder, flat=True)
    return code, sheets, output


def main(argv: list[str]) -> int:
    """The command line (see the module's docstring)."""
    parser = argparse.ArgumentParser(description="Check a TiltScene's flat stretches with "
                                                 "manimgx inspect (its flat preview).")
    parser.add_argument("scene", help="the scene class (S17) or output stem (s17-S17)")
    parser.add_argument("-t", "--times", help="comma-separated seconds or 'end' (default: the "
                        "end of every play)")
    parser.add_argument("--file", type=Path, help="the scene file, for a scene outside the playlist")
    parser.add_argument("--section", help="with --file: the line file naming its parts")
    parser.add_argument("--lines", type=Path, help="the line files' folder (default film/lines)")
    parser.add_argument("--out", type=Path, default=drafting.DRAFTS,
                        help="the drafts folder (drafts/); the sheets go to <out>/<Scene>-flat/")
    args = parser.parse_args(argv)
    rf.use_lines(args.lines)
    times = [t for t in args.times.split(",") if t.strip()] if args.times else None
    t0 = time.perf_counter()
    part = drafting._part(args.scene, args.file, args.section)
    code, sheets, output = flat_check(part, times=times, out=args.out)
    tail = [x for x in output.splitlines() if x.strip()][-25:]
    print("\n".join(f"  | {x}" for x in tail))
    state = {0: "no layout problems", 1: "layout problems (see inspect.txt)"}.get(code, f"inspect exited {code}")
    where = sheets[0].parent if sheets else args.out / f"{part.scene}-flat"
    print(f"{part.scene}: {state}; {len(sheets)} sheet(s) in {where} "
          f"({rf._clock(time.perf_counter() - t0)})")
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
