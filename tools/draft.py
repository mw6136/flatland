"""Draft one part for review: render it small and fast, inspect it, and pull frames as PNGs.

    python tools/draft.py S04A                     a frame at the end of each line
    python tools/draft.py S04A -t 10,40.5,end      frames at those times (seconds, or "end")
    python tools/draft.py --file film/s04.py S04A  a scene not (yet) in a line file's parts
    python tools/draft.py --file film/sample.py --section t02 --lines tests/lines SampleA
                                                   a scene outside the playlist, its frames named
                                                   by the line ids of that line file
    options: --resolution 960x540 --fps 15 --preset ultrafast --crf 23 (the defaults)
             --no-inspect   --out drafts/   --flat (a TiltScene inspected as its flat preview)

A draft's bed carries go to `drafts/carry/`, never to `film/out/carry/` (render_film's worker).
`tools/flat_check.py` runs the flat inspection alone (library pass 2, docs/library_requests.md
#42).

What it does (bible § 13.3):
1. renders the part through tools/render_film.py's worker (its own process, the Python API) at
   960x540, 15 fps, ultrafast, into `drafts/<file>-<Scene>.mp4` (with its .srt, .json, and .log);
2. runs `manimgx inspect` on the scene at the same moments, which writes storyboards to
   `drafts/<Scene>/storyboard.png` (six tiles a sheet) and reports layout problems (2D scenes);
   its output is kept in `drafts/<Scene>/inspect.txt` and its end printed;
3. extracts the frames as PNGs into `drafts/<Scene>/`: `<line id>.png` for one per line (the
   last frame of the play that speaks it, when its animations have landed: the record's
   "play_end"; a reverberant voice's tail rings on after it, docs/rulings.md 23b), or
   `t012.50.png` and `end.png` for given times.

Draft timing is the film's (the same scene clock); only the frame rate and size differ.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import master as mastering  # noqa: E402
import render_film as rf  # noqa: E402

DRAFTS = rf.ROOT / "drafts"
DRAFT = rf.Settings(960, 540, 15, "ultrafast", 23.0)
INSPECT_TILES = 36  # moments passed to `manimgx inspect` at most (six sheets)


@dataclass
class DraftReport:
    """What `draft()` made."""

    part: str
    video: Path | None
    frames: list[Path] = field(default_factory=list)
    storyboards: list[Path] = field(default_factory=list)
    inspect_code: int | None = None
    render_seconds: float = 0.0
    video_seconds: float = 0.0
    error: str = ""

    def text(self) -> str:
        """A short report."""
        if self.error:
            return f"{self.part}: FAILED: {self.error}"
        lines = [f"{self.part}: {rf._clock(self.video_seconds)} of film drafted in "
                 f"{rf._clock(self.render_seconds)} -> {self.video}"]
        if self.storyboards:
            state = {0: "no layout problems", 1: "layout problems (see inspect.txt)"}.get(
                self.inspect_code if self.inspect_code is not None else -1,
                f"inspect exited {self.inspect_code}")
            lines.append(f"  storyboards: {len(self.storyboards)} sheet(s) in "
                         f"{self.storyboards[0].parent}; {state}")
        if self.frames:
            lines.append(f"  frames: {len(self.frames)} PNG(s) in {self.frames[0].parent}")
        return "\n".join(lines)


def moments(record: dict, part: rf.Part, times: list[str] | None) -> list[tuple[str, float]]:
    """The moments to look at: (name, seconds), in order.

    Args:
        record: The draft's record (`<stem>.json`): its frame count, frame rate, and speech.
        part: The part (its lines name the frames).
        times: Seconds or "end"; None for one frame per line.

    Returns:
        Each moment's file name (without .png) and time, clamped to the video.
    """
    fps = float(eval_fraction(record["fps"]))
    last = (record["frame_count"] - 1) / fps
    out: list[tuple[str, float]] = []
    if times:
        for t in times:
            if t.strip().lower() == "end":
                out.append(("end", last))
            else:
                v = min(max(0.0, float(t)), last)
                out.append((f"t{v:06.2f}", v))
        return out
    try:
        ids = {line.text: line.id for line in part.lines()}
    except Exception:  # a line file being edited: name the frames by number
        ids = {}
    seen: set[str] = set()
    for k, s in enumerate(record.get("speech", []), 1):
        name = ids.get(s["text"]) or f"speech-{k:02d}"
        if name in seen:
            name = f"{name}-{k:02d}"
        seen.add(name)
        end = float(s.get("play_end", s["end"]))  # when the line's animations have landed
        out.append((name, min(max(0.0, end - 1.0 / fps), last)))
    if not out:  # a scene that speaks nothing (the credits): a frame every 10 s, and the last
        out = [(f"t{v:06.2f}", float(v)) for v in range(0, int(last), 10)] + [("end", last)]
    return out


def eval_fraction(text: str) -> float:
    """"30" or "30000/1001" as a number."""
    a, _, b = str(text).partition("/")
    return float(a) / float(b or 1)


def extract_frames(video: Path, fps: float, wanted: list[tuple[str, float]], folder: Path) -> list[Path]:
    """Write the frames shown at the given times as PNGs, in one pass over the video.

    The video is first resampled to a constant frame rate (ManimGX stores a held picture as
    one long frame), then frame round(t * fps) is kept for each time.

    Args:
        video: The MP4.
        fps: Its frame rate.
        wanted: (name, seconds) pairs.
        folder: Where the PNGs go (made if missing).

    Returns:
        The PNGs written, in the order asked.
    """
    folder.mkdir(parents=True, exist_ok=True)
    if not wanted:
        return []
    numbers = sorted({round(t * fps) for _, t in wanted})
    expression = "+".join(f"eq(n\\,{n})" for n in numbers)
    for old in folder.glob("_frame_*.png"):
        old.unlink()
    pattern = folder / "_frame_%05d.png"
    subprocess.run([mastering.ffmpeg(), "-v", "error", "-y", "-i", str(video),
                    "-vf", f"fps={fps:g},select='{expression}'", "-fps_mode", "passthrough",
                    str(pattern)], check=True)
    made = sorted(folder.glob("_frame_*.png"))
    by_number = dict(zip(numbers, made, strict=False))
    out = []
    for name, t in wanted:
        source = by_number.get(round(t * fps))
        if source is None:
            continue
        target = folder / f"{name}.png"
        target.write_bytes(source.read_bytes())
        out.append(target)
    for path in made:
        path.unlink()
    return out


def inspect(part: rf.Part, wanted: list[tuple[str, float]], last: float, folder: Path, *,
            flat: bool = False) -> tuple[int, list[Path], str]:
    """Run `manimgx inspect` on the scene at (some of) the moments.

    Args:
        part: The part.
        wanted: The moments; at most `INSPECT_TILES` evenly chosen are passed; none for
            inspect's own sampling (the end of every play).
        last: The video's last frame time; moments near it are passed as "end".
        folder: Where the storyboards and inspect.txt go.
        flat: Inspect a `TiltScene` as its flat preview (`FLATLAND_FLAT=1`), so its layout is
            checked (inspect skips 3D scenes).

    Returns:
        Its exit code (1: layout problems), the storyboard sheets, and its output.
    """
    folder.mkdir(parents=True, exist_ok=True)
    picks = wanted
    if len(picks) > INSPECT_TILES:
        # evenly chosen, the first and the last included: inspect runs the scene only to its
        # last moment, so a part's last lines were never checked (s08, s16)
        top = len(picks) - 1
        chosen = sorted({round(i * top / (INSPECT_TILES - 1)) for i in range(INSPECT_TILES)})
        picks = [picks[k] for k in chosen]
    marks = sorted({"end" if t >= last - 0.1 else f"{t:.3f}" for _, t in picks},
                   key=lambda s: float("inf") if s == "end" else float(s))
    for old in folder.glob("storyboard*.png"):
        old.unlink()
    cmd = [sys.executable, "-m", "manimgx", "inspect", str(part.file), part.scene,
           "-o", str(folder / "storyboard.png")]
    if marks:
        cmd += ["-t", ",".join(marks)]
    env = dict(_env(), **rf.worker_env(folder.parent))
    if flat:
        env["FLATLAND_FLAT"] = "1"
    else:
        env.pop("FLATLAND_FLAT", None)
    run = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         cwd=str(rf.ROOT), env=env)
    output = run.stdout + run.stderr
    (folder / "inspect.txt").write_text(output, encoding="utf-8")
    sheets = sorted(folder.glob("storyboard*.png"),
                    key=lambda p: int(re.search(r"-(\d+)\.png$", p.name).group(1))
                    if re.search(r"-(\d+)\.png$", p.name) else 1)
    return run.returncode, sheets, output


def _env() -> dict[str, str]:
    import os

    return dict(os.environ, PYTHONIOENCODING="utf-8")


def draft(part: rf.Part, *, settings: rf.Settings = DRAFT, times: list[str] | None = None,
          run_inspect: bool = True, out: Path = DRAFTS, echo=print,  # noqa: ANN001
          flat: bool = False) -> DraftReport:
    """Draft a part: render, inspect, extract frames.

    Args:
        part: The part.
        settings: The draft's settings (default 960x540, 15 fps, ultrafast, CRF 23).
        times: Seconds or "end" to pull frames at; None for one per line.
        run_inspect: Also run `manimgx inspect`.
        out: The drafts folder.
        echo: Where progress goes.
        flat: Inspect a `TiltScene` as its flat preview, so its layout is checked (the video
            is rendered as the scene is, in 3D).

    Returns:
        A `DraftReport`.
    """
    echo(f"draft: rendering {part.stem} at {settings.label()}")
    outcome = rf.render_part(part, settings, out, reason="draft", wav=False)
    report = DraftReport(part.stem, None)
    if outcome.status != "rendered":
        report.error = outcome.message
        return report
    record = outcome.record
    report.video = part.outputs(out).mp4
    report.render_seconds = float(record.get("render_seconds") or 0.0)
    report.video_seconds = float(record.get("video_seconds") or 0.0)
    wanted = moments(record, part, times)
    folder = out / part.scene
    fps = eval_fraction(record["fps"])
    last = (record["frame_count"] - 1) / fps
    if run_inspect:
        echo(f"draft: manimgx inspect at {min(len(wanted), INSPECT_TILES)} moment(s)"
             f"{' (the flat preview)' if flat else ''}")
        code, sheets, output = inspect(part, wanted, last, folder, flat=flat)
        report.inspect_code, report.storyboards = code, sheets
        tail = [x for x in output.splitlines() if x.strip()][-25:]
        echo("\n".join(f"  | {x}" for x in tail))
    echo(f"draft: extracting {len(wanted)} frame(s)")
    report.frames = extract_frames(report.video, fps, wanted, folder)
    return report


def _part(name: str, file: Path | None, section: str | None = None) -> rf.Part:
    if file is not None:
        if section:
            for part in rf.file_parts(file, section):
                if name.lower() in (part.scene.lower(), part.stem.lower()):
                    return part
            raise SystemExit(f"no part {name!r} in {section}'s line file")
        return rf.Part(0, "", name, file.resolve())
    parts = rf.playlist()
    for part in parts:
        if name.lower() in (part.scene.lower(), part.stem.lower()):
            return part
    raise SystemExit(f"no part {name!r} in the playlist (give --file for a scene outside it); "
                     f"known: {', '.join(p.scene for p in parts) or 'none'}")


def main(argv: list[str]) -> int:
    """The command line (see the module's docstring)."""
    parser = argparse.ArgumentParser(description="Draft one part: render, inspect, frames.")
    parser.add_argument("scene", help="the scene class (S04A) or output stem (s04-S04A)")
    parser.add_argument("-t", "--times", help="comma-separated seconds or 'end' (default: one "
                        "frame per line)")
    parser.add_argument("--file", type=Path, help="the scene file, for a scene outside the playlist")
    parser.add_argument("--resolution", default="960x540")
    parser.add_argument("--fps", type=int, default=15)
    parser.add_argument("--preset", default="ultrafast", choices=rf.PRESETS)
    parser.add_argument("--crf", type=float, default=23.0)
    parser.add_argument("--no-inspect", action="store_true", help="skip manimgx inspect")
    parser.add_argument("--out", type=Path, default=DRAFTS, help="the drafts folder (drafts/)")
    parser.add_argument("--section", help="with --file: the line file naming its parts")
    parser.add_argument("--lines", type=Path, help="the line files' folder (default film/lines)")
    parser.add_argument("--flat", action="store_true",
                        help="inspect a TiltScene as its flat preview (layout checked)")
    args = parser.parse_args(argv)
    rf.use_lines(args.lines)
    settings = rf.Settings.parse(args.resolution, args.fps, args.preset, args.crf)
    times = [t for t in args.times.split(",") if t.strip()] if args.times else None
    t0 = time.perf_counter()
    report = draft(_part(args.scene, args.file, args.section), settings=settings, times=times,
                   run_inspect=not args.no_inspect, out=args.out, flat=args.flat)
    print(report.text())
    print(f"({rf._clock(time.perf_counter() - t0)} in all)")
    return 1 if report.error else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
