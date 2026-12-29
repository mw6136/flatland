"""Join the rendered parts into the film: build/Flatland.mp4 and build/Flatland.srt.

    python tools/join_film.py                                 the whole film, in playlist order
    python tools/join_film.py --only s04 -o build/s04.mp4     a review copy of some parts
    python tools/join_film.py --file film/sample.py --section t02 --lines tests/lines -o build/sample.mp4
                                                              the parts of a scene file outside the playlist
    options: --folder renders/   --skip-missing (join what exists)   --keep (keep the WAVs)
             --no-master (encode the pre-master as it is)   --no-verify
             --no-retime (keep the join's own decode times, step 8)

Zero drift (docs/api/sound_render.md § 6.5, measured there): each part's video is stream-copied
into a file of its own (no audio among the concat inputs, which is what made every join add
about 40 ms), the copies are concatenated, each listed with its exact length (`concat_entry`),
and the sound is one sample-exact WAV of every part's soundtrack, encoded once. The soundtracks are the parts' 32-bit float WAVs written by
tools/render_film.py (never their AAC tracks, sound.md § 7.4); a part without one (rendered by
the CLI) has its AAC decoded instead, with a warning.

Steps:
1. For each part, its frame count and frame rate are read from its MP4's movie header; every
   part must have the same frame rate and size, and should share preset and CRF (a stream copy
   keeps the first part's H.264 parameter sets).
2. The float soundtracks are concatenated into `build/<name>.premaster.wav` (32-bit float, RF64
   past 4 GB), each exactly frame_count / fps * 48000 samples long.
3. tools/master.py applies the master of sound.md § 7.4: the gain to -16 LUFS and the true-peak
   limiter at -1.5 dBTP, into `build/<name>.master.wav` (24-bit).
4. The captions of the parts are merged into `build/<name>.srt`, each part's shifted by the exact
   length of the parts before it, taken from the MP4s' frame counts (never from the seconds the
   renders print, which are the scenes' clocks), and reflowed to the usual subtitle limits
   (`reflow`): a cue shorter than 5/6 s joins its neighbor of the same spoken line, or is held
   into the pause after it; at most two lines of 42 characters.
5. One chapter per section, titled as its section card ("§ 4 · Concerning the Women"; the front
   matter, the Part II title, and the credits by their own names).
6. ffmpeg muxes the video copies, the master encoded as AAC-LC at 320 kbps, the captions as a
   soft subtitle track, and the chapters into `build/<name>.mp4` (fast start), with a movie
   timescale of 1000. Left to itself, FFmpeg 9 chose 48,000,000 ticks a second (the least
   common multiple of the tracks' timescales) and gave the QuickTime chapter track that
   timescale, whose 32-bit durations overflow past 89 s: the 4-hour film kept one chapter track
   entry, 21 s long, though its Nero chapter list was whole.
7. The result is checked: every video packet copied, each part's first picture at its offset
   and the last picture ending at the parts' total length (within 1 ms; read from the packets'
   presentation times without decoding, since ManimGX stores a held picture as one long packet
   and B-frames shift decode times), the chapters as ffmpeg reads them back (titles, starts, and
   ends within 1 ms), and its sound with ffmpeg's `ebur128` (sound.md § 7.5: -16.0 ± 0.5 LUFS,
   true peak ≤ -1.0 dBTP).
8. tools/retime_film.py gives the video new decode times, without re-encoding, and checks the
   result packet by packet: the concat join keeps each part's decode-time shift, so seeks land
   up to 8 s late and Windows' Media Foundation, which ignores the join's edit list, shows the
   picture 1.2 s behind the sound (its docstring has the measurements and the method).

Temporary files sit directly in build/ (the project root is 180 characters long and Windows
paths stop at 260) and are deleted at the end unless --keep.

Deviations from docs/api/sound_render.md § 6.5, with their reasons:
- No `<name>_join` work folder: build/ itself (the path-length rule).
- The pre-master is 32-bit float and the master 24-bit, as sound.md § 7.4 asks, and both are
  written as RF64 when they pass RIFF's 4 GB (a 3¾-hour float stereo pre-master is 5.2 GB).
- The sound comes from the parts' float WAVs, not from decoding their AAC (sound.md § 7.4).
- Each copy is listed with its exact length (a `duration` line). Without one, the concat
  demuxer starts the next part where the copy's edit list ends, and ffmpeg writes edit lists in
  whole milliseconds, sometimes rounded down: a part of 11842 frames at 30 fps (394.7333 s) is
  listed as 394.733 s, and every part after it starts 1/3 ms early. The 43 parts of the film
  drifted 3.6 ms that way by the credits; with the lengths given, every part starts on its tick.
- The result is verified (step 7); measured on synthetic parts (tests/test_tools.py) and on the
  film, the join adds 0.00 ms between picture and sound, with ultrafast parts and with medium's
  B-frames.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import master as mastering  # noqa: E402
import render_film as rf  # noqa: E402

ROOT = rf.ROOT
BUILD = ROOT / "build"
FILM_NAME = "Flatland"
TITLE = "Flatland: A Romance of Many Dimensions"
RATE = rf.RATE
LOUDNESS = (-16.0, 0.5)  # sound.md § 7.5: the finished film, integrated, ± tolerance
MAX_TRUE_PEAK = -1.0  # dBTP, the finished film


# ── captions ──────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Cue:
    """One caption: shown from `start` to `end` seconds."""

    start: Fraction
    end: Fraction
    text: str


def parse_stamp(text: str) -> Fraction:
    """"00:01:02,345" as exact seconds."""
    h, m, rest = text.strip().split(":")
    s, ms = re.split(r"[,.]", rest)
    return Fraction(int(h) * 3600 + int(m) * 60 + int(s)) + Fraction(int(ms), 1000)


def stamp(t: Fraction | float) -> str:
    """Seconds as an SRT time, to the millisecond."""
    ms = round(Fraction(t) * 1000)
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def read_srt(path: Path, offset: Fraction = Fraction(0)) -> list[Cue]:
    """A part's captions (LF or CRLF, with or without a byte-order mark), shifted by `offset`.

    Args:
        path: The .srt file; a missing file has no captions.
        offset: Seconds added to every time.

    Returns:
        The cues, in the file's order.
    """
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()
    cues = []
    for block in re.split(r"\n\s*\n", text):
        lines = block.split("\n")
        timing = next((i for i, x in enumerate(lines) if "-->" in x), None)
        if timing is None:
            continue
        a, b = lines[timing].split("-->")
        body = "\n".join(lines[timing + 1 :]).strip()
        if body:
            cues.append(Cue(offset + parse_stamp(a), offset + parse_stamp(b.split()[0]), body))
    return cues


def srt_text(cues: Sequence[Cue]) -> str:
    """Cues as SubRip text, numbered from 1."""
    return "".join(f"{i}\n{stamp(c.start)} --> {stamp(c.end)}\n{c.text}\n\n"
                   for i, c in enumerate(cues, 1))


# ManimGX captions a spoken line a few words at a time, as the words are said, so a short word
# at the end of a sentence or an exclamation gets a cue of its own that flashes by ("Ha!" for
# 0.14 s). The merged captions are reflowed to the usual subtitle limits; the words and their
# order never change, and a cue never takes words from another spoken line.
MIN_CUE = Fraction(5, 6)  # the shortest time a cue stays on screen, in seconds
MAX_LINE = 42  # characters on a line of a cue
MAX_LINES = 2  # lines in a cue
READ_CPS = 20  # the reading speed a cue is held for, where the pause after it allows
FAST_CPS = 22  # a cue read faster than this joins its neighbor where the two fit
MAX_HOLD = Fraction(1)  # the longest a cue stays past its last word, in seconds
CUE_GAP = Fraction(1, 15)  # kept between a held cue and the next, in seconds


def wrap(text: str, width: int = MAX_LINE) -> list[str] | None:
    """`text` on one line, or on two balanced lines of at most `width` characters.

    Lines break at spaces; a hyphenated word longer than a line also breaks after a hyphen.

    Returns:
        The lines; None if the text does not fit on MAX_LINES lines.
    """
    flat = " ".join(text.split())
    if len(flat) <= width:
        return [flat]
    tokens: list[tuple[str, bool]] = []  # (piece, followed by a space)
    for word in flat.split(" "):
        if len(word) > width and "-" in word.strip("-"):
            pieces = word.split("-")
            tokens += [(p + "-", False) for p in pieces[:-1]] + [(pieces[-1], True)]
        else:
            tokens.append((word, True))

    def line(a: int, b: int) -> str:
        return "".join(p + (" " if space else "") for p, space in tokens[a:b]).rstrip()

    best = None
    for k in range(1, len(tokens)):
        first, second = line(0, k), line(k, len(tokens))
        if len(first) <= width and len(second) <= width:
            score = max(len(first), len(second))
            if best is None or score < best[0]:
                best = (score, [first, second])
    return best[1] if best is not None and MAX_LINES >= 2 else None


def reflow(cues: Sequence[Cue], spans: Sequence[tuple[Fraction, Fraction]] = ()) -> list[Cue]:
    """Captions within the usual subtitle limits.

    A cue shorter than MIN_CUE, or read faster than FAST_CPS, joins the cue before or after it
    when both belong to the same spoken line (a span of `spans`, the speech's start and end) and
    the two fit on MAX_LINES lines of MAX_LINE characters. A cue still shorter than MIN_CUE, or
    too long to read at READ_CPS, is then held into the pause after it, up to MAX_HOLD past its
    words and never closer than CUE_GAP to the next cue. Lines longer than MAX_LINE are wrapped.

    Args:
        cues: The captions, in order, as the parts made them.
        spans: The spoken lines, in film seconds; cues outside them are never joined.

    Returns:
        The reflowed cues.
    """
    slack = Fraction(1, 100)

    def line_of(cue: Cue) -> int | None:
        mid = (cue.start + cue.end) / 2
        for k, (a, b) in enumerate(spans):
            if a - slack <= mid <= b + slack:
                return k
        return None

    def hurried(cue: Cue) -> bool:
        length = cue.end - cue.start
        return length < MIN_CUE or len(cue.text) > FAST_CPS * length

    merged: list[tuple[Cue, int | None]] = []
    for cue in cues:
        text = " ".join(cue.text.split())
        here = line_of(cue)
        if merged:
            last, there = merged[-1]
            short = hurried(last) or hurried(Cue(cue.start, cue.end, text))
            if short and here is not None and here == there:
                joined = f"{last.text} {text}"
                if wrap(joined) is not None:
                    merged[-1] = (Cue(last.start, cue.end, joined), there)
                    continue
        merged.append((Cue(cue.start, cue.end, text), here))
    out = []
    for k, (cue, _) in enumerate(merged):
        end = cue.end
        need = max(MIN_CUE, Fraction(len(cue.text), READ_CPS))
        if end - cue.start < need:
            limit = merged[k + 1][0].start - CUE_GAP if k + 1 < len(merged) else end + MAX_HOLD
            end = max(end, min(cue.start + need, end + MAX_HOLD, limit))
        out.append(Cue(cue.start, end, "\n".join(wrap(cue.text) or [cue.text])))
    return out


def speech_spans(record: Path, offset: Fraction = Fraction(0)) -> list[tuple[Fraction, Fraction]]:
    """The spoken lines of a part (from its render's .json record), shifted by `offset`.

    Args:
        record: The part's .json record; a missing or unreadable one has no lines.
        offset: Seconds added to every time.

    Returns:
        (start, end) of each line's speech, in film seconds.
    """
    try:
        speech = json.loads(record.read_text(encoding="utf-8"))["speech"]
    except (OSError, ValueError, KeyError):
        return []
    return [(offset + Fraction(s["start"]).limit_denominator(100_000),
             offset + Fraction(s["end"]).limit_denominator(100_000)) for s in speech]


# ── chapters ──────────────────────────────────────────────────────────────────────────────


def chapter_title(section: str) -> str:
    """A section's chapter title, as its section card shows it (bible § 7.3, § 11.6).

    "§ 4 · Concerning the Women" for a numbered section (the title from its line file, as the
    card takes it); the front matter, the Part II title, and the credits by their own names.
    """
    if not section:
        return "Credits"
    if section.startswith("s00"):
        return TITLE
    if section.startswith("s12b"):
        return "Part II · Other Worlds"
    from flatland import lines

    try:
        title = lines.load(section).title
    except FileNotFoundError:
        title = section
    number = re.fullmatch(r"s(\d+)", section)
    return f"§ {int(number.group(1))} · {title}" if number else title


def _meta_escape(text: str) -> str:
    return re.sub(r"([=;#\\\n])", r"\\\1", text)


def _meta_unescape(text: str) -> str:
    return re.sub(r"\\(.)", r"\1", text)


def read_chapters(path: Path) -> list[tuple[Fraction, Fraction, str]]:
    """A file's chapters as ffmpeg reads them back: (start, end, title), in seconds."""
    meta = _run([mastering.ffmpeg(), "-v", "error", "-i", str(path), "-f", "ffmetadata", "-"]).stdout
    out = []
    for block in meta.split("[CHAPTER]")[1:]:
        num, den = re.search(r"TIMEBASE=(\d+)/(\d+)", block).groups()
        base = Fraction(int(num), int(den))
        start = int(re.search(r"^START=(-?\d+)", block, flags=re.M).group(1)) * base
        end = int(re.search(r"^END=(-?\d+)", block, flags=re.M).group(1)) * base
        title = re.search(r"^title=(.*)$", block, flags=re.M)
        out.append((start, end, _meta_unescape(title.group(1)) if title else ""))
    return out


def chapters_match(got: Sequence[tuple[Fraction, Fraction, str]],
                   want: Sequence[tuple[Fraction, Fraction, str]],
                   tolerance: Fraction = Fraction(1, 1000)) -> bool:
    """Whether chapters read back are those written: the same titles, in order, with starts and
    ends within `tolerance` seconds."""
    return len(got) == len(want) and all(
        g[2] == w[2] and abs(g[0] - w[0]) <= tolerance and abs(g[1] - w[1]) <= tolerance
        for g, w in zip(got, want, strict=True))


def chapters_text(chapters: Sequence[tuple[Fraction, Fraction, str]], title: str = TITLE) -> str:
    """An ffmetadata file with the film's title and its chapters (times in ms)."""
    out = [";FFMETADATA1", f"title={_meta_escape(title)}", ""]
    for a, b, name in chapters:
        out += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={round(a * 1000)}",
                f"END={round(b * 1000)}", f"title={_meta_escape(name)}", ""]
    return "\n".join(out)


# ── sound ─────────────────────────────────────────────────────────────────────────────────


def decode_sound(mp4: Path, samples: int) -> "np.ndarray":  # noqa: F821
    """An MP4's sound decoded by ffmpeg as stereo float32 at 48 kHz, exactly `samples` long
    (silence if it has none)."""
    import numpy as np

    run = subprocess.run([mastering.ffmpeg(), "-v", "error", "-i", str(mp4), "-map", "0:a:0?",
                          "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"],
                         capture_output=True, check=True)
    track = np.frombuffer(run.stdout, np.float32).reshape(-1, 2)[:samples]
    return np.pad(track, ((0, samples - len(track)), (0, 0)))


def part_sound(out: rf.Outputs, info: rf.Mp4Info, warn: Callable[[str], None]) -> "np.ndarray":  # noqa: F821
    """A part's soundtrack, stereo float32, exactly as long as its video.

    The float WAV render_film.py wrote, if it matches the video (its record's frame count);
    else the MP4's AAC track, decoded, with a warning.
    """
    import numpy as np
    import soundfile as sf

    samples = info.samples
    try:
        record = json.loads(out.json.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        record = {}
    if out.wav.is_file() and record.get("frame_count") == info.frames:
        data, rate = sf.read(str(out.wav), dtype="float32", always_2d=True)
        if rate != RATE:
            raise ValueError(f"{out.wav}: {rate} Hz, not {RATE}")
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
        if len(data) != samples:
            warn(f"{out.wav.name}: {len(data)} samples for a {samples}-sample video; fitted")
            data = np.pad(data[:samples], ((0, max(0, samples - len(data))), (0, 0)))
        return np.ascontiguousarray(data[:, :2])
    warn(f"{out.mp4.name}: no float soundtrack matching the video; its AAC track is used")
    return decode_sound(out.mp4, samples) if info.has_sound else np.zeros((samples, 2), np.float32)


# ── the join ──────────────────────────────────────────────────────────────────────────────


@dataclass
class PartEntry:
    """A part as it lies in the film."""

    stem: str
    section: str
    start: float  # seconds into the film
    frames: int
    captions: int


@dataclass
class JoinReport:
    """What `join()` made and measured."""

    output: str
    subtitles: str
    frames: int
    fps: int
    seconds: float
    parts: list[PartEntry]
    chapters: list[tuple[float, float, str]]
    captions: int
    master: dict | None = None
    film: dict | None = None  # ffmpeg's ebur128 of the finished file, and its frame count
    retime: dict | None = None  # tools/retime_film.py's report (step 8)
    checks: dict[str, bool] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    elapsed: float = 0.0

    @property
    def ok(self) -> bool:
        """True if every check passed."""
        return all(self.checks.values())

    def text(self) -> str:
        """A short report."""
        lines = [f"{self.output}: {len(self.parts)} parts, {self.frames} frames "
                 f"({rf._clock(self.seconds)}), {len(self.chapters)} chapters, {self.captions} captions"]
        for a, _, name in self.chapters:
            lines.append(f"  chapter {rf._clock(a):>10}  {name}")
        if self.master:
            lines.append(f"  master: gain {self.master['gain']:+.2f} dB, I "
                         f"{self.master['after']['integrated']:.2f} LUFS, true peak "
                         f"{self.master['after']['true_peak']:.2f} dBTP (WAV)")
        if self.film:
            lines.append(f"  film:   {self.film['ebur128']}")
        if self.retime:
            lines.append(f"  retime: {self.retime['packets']} video packets, keyframes decoding more "
                         f"than 2 frames early {self.retime['keyframes_decoding_more_than_2_frames_early']}, "
                         f"{self.retime['search']['slowed_falls']} falls slowed")
        for name, passed in self.checks.items():
            lines.append(f"  {'ok  ' if passed else 'FAIL'}  {name}")
        lines += [f"  warning: {w}" for w in self.warnings]
        lines.append(f"  {rf._clock(self.elapsed)} to join")
        return "\n".join(lines)


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    run = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if run.returncode:
        raise RuntimeError(f"ffmpeg failed ({run.returncode}): {' '.join(cmd[:8])} ...\n"
                           f"{run.stderr[-3000:]}")
    return run


def concat_entry(path: Path, start: Fraction, seconds: Fraction) -> str:
    """A part's lines in ffmpeg's concat list: its file and its exact length.

    The length is what places the next part: without it the concat demuxer takes the copy's
    edit list, which ffmpeg writes in whole milliseconds and sometimes rounds down (see the
    deviations above). The length is given to the microsecond, rounded so that the parts' starts
    add up to their exact offsets rounded to the microsecond, which the demuxer then rounds to
    the exact tick of its 1/15360 s time base; no error accumulates from part to part.

    Args:
        path: The part's video copy.
        start: Where the part starts in the film, seconds.
        seconds: The part's length (its frame count over the frame rate).

    Returns:
        A `file` line and a `duration` line.
    """
    quoted = path.resolve().as_posix().replace("'", "'\\''")  # the concat list's quoting
    us = round((start + seconds) * 1_000_000) - round(start * 1_000_000)
    return f"file '{quoted}'\nduration {us // 1_000_000}.{us % 1_000_000:06d}\n"


def video_packets(path: Path) -> tuple[Fraction, list[tuple[int, int, int]]]:
    """A file's video packets in decode order, as (decode time, presentation time, duration) in
    its time base, listed by ffmpeg without decoding (`-c copy -f framemd5`).

    Returns:
        The time base and the packets.
    """
    run = _run([mastering.ffmpeg(), "-v", "error", "-i", str(path), "-map", "0:v:0", "-c", "copy",
                "-f", "framemd5", "-"])
    base, packets = Fraction(1), []
    for line in run.stdout.splitlines():
        if line.startswith("#tb"):
            num, den = re.search(r"(\d+)\s*/\s*(\d+)", line).groups()
            base = Fraction(int(num), int(den))
        elif line.strip() and not line.startswith("#"):
            fields = [x.strip() for x in line.split(",")]
            packets.append((int(fields[1]), int(fields[2]), int(fields[3])))
    return base, packets


def timeline_errors(path: Path, counts: Sequence[int], offsets: Sequence[Fraction],
                    total: Fraction) -> tuple[float, float, int]:
    """How far the joined video's parts start from their offsets, and its end from the total.

    A held picture is one long packet in ManimGX's MP4s and B-frames shift decode times, so the
    picture's timeline is read from the packets' presentation times: part k is the k-th run of
    `counts[k]` packets in decode order, and its first picture is its earliest presentation time.

    Args:
        path: The joined MP4.
        counts: The video packets of each part (`Track.samples`).
        offsets: Where each part should start, seconds.
        total: Where the picture should end, seconds.

    Returns:
        The largest start error and the end error, in seconds, and the number of packets.
    """
    base, packets = video_packets(path)
    starts, at = [], 0
    for n in counts:
        run = packets[at : at + n]
        at += n
        starts.append(min(p[1] for p in run) * base if run else Fraction(-1))
    end = max(p[1] + p[2] for p in packets) * base if packets else Fraction(0)
    worst = max((abs(s - o) for s, o in zip(starts, offsets, strict=True)), default=Fraction(0))
    return float(worst), float(abs(end - total)), len(packets)


def join(parts: Sequence[rf.Part], output: Path | str = BUILD / f"{FILM_NAME}.mp4", *,
         folder: Path = rf.RENDERS, master_audio: bool = True, keep: bool = False,
         verify: bool = True, skip_missing: bool = False, retime: bool = True,
         echo: Callable[[str], None] = print) -> JoinReport:
    """Join rendered parts into one film with zero drift.

    Args:
        parts: The parts, in film order.
        output: The MP4 to write; its captions go beside it as .srt.
        folder: Where the parts' renders are.
        master_audio: Apply the master of sound.md § 7.4 (else encode the pre-master as is).
        keep: Keep the pre-master and master WAVs and the video copies.
        verify: Check the result's frame count and loudness with ffmpeg.
        skip_missing: Leave out parts that have no render (else raise).
        retime: Give the video new decode times at the end (step 8, tools/retime_film.py).
        echo: Where progress goes.

    Returns:
        A `JoinReport` (also written beside the film as <name>.join.json).
    """
    import soundfile as sf

    t0 = time.perf_counter()
    output = Path(output)
    work = output.parent
    work.mkdir(parents=True, exist_ok=True)
    name = output.stem
    warnings: list[str] = []

    def warn(text: str) -> None:
        warnings.append(text)
        echo(f"warning: {text}")

    present, missing = [], []
    for part in parts:
        (present if part.outputs(folder).mp4.is_file() else missing).append(part)
    if missing:
        names = ", ".join(p.stem for p in missing)
        if not skip_missing:
            raise FileNotFoundError(f"no render for {names} in {folder} (render them, or pass "
                                    "--skip-missing for a partial film)")
        warn(f"left out (no render): {names}")
    if not present:
        raise FileNotFoundError("nothing to join")
    infos = [rf.mp4_info(p.outputs(folder).mp4) for p in present]
    fps = infos[0].fps
    for part, info in zip(present, infos, strict=True):
        if info.fps != fps:
            raise ValueError(f"{part.stem}: {info.fps} fps, but the film is {fps} fps")
        if (info.width, info.height) != (infos[0].width, infos[0].height):
            raise ValueError(f"{part.stem}: {info.width}x{info.height}, but the film is "
                             f"{infos[0].width}x{infos[0].height}")
        if (info.frames * RATE) % info.fps:
            raise ValueError(f"{part.stem}: {info.fps} fps is not a whole number of samples a frame")
    settings = set()
    for part in present:
        try:
            s = json.loads(part.outputs(folder).json.read_text(encoding="utf-8"))["settings"]
            settings.add((s["preset"], s["crf"]))
        except (OSError, ValueError, KeyError):
            pass
    if len(settings) > 1:
        warn(f"parts rendered with different presets or CRFs {sorted(settings)}: the copy keeps "
             "the first part's H.264 parameters (ffmpeg writes the others in-band)")

    temps: list[Path] = []
    videos, cues, entries = [], [], []
    spans: list[tuple[Fraction, Fraction]] = []
    offset = Fraction(0)
    premaster = work / f"{name}.premaster.wav"
    total = sum(i.samples for i in infos)
    fmt = mastering.wav_format(total, 2, 4)
    temps.append(premaster)
    echo(f"join: {len(present)} parts, {rf._clock(float(sum(i.seconds for i in infos)))} of film")
    with sf.SoundFile(str(premaster), "w", RATE, 2, subtype="FLOAT", format=fmt) as wav:
        for k, (part, info) in enumerate(zip(present, infos, strict=True)):
            out = part.outputs(folder)
            copy = work / f"{name}.v{k:03d}.mp4"
            temps.append(copy)
            # video only: an audio stream among the concat inputs delays the video by a frame
            _run([mastering.ffmpeg(), "-v", "error", "-y", "-i", str(out.mp4), "-map", "0:v:0",
                  "-c", "copy", str(copy)])
            videos.append(concat_entry(copy, offset, info.seconds))
            track = part_sound(out, info, warn)
            assert len(track) == info.samples
            wav.write(track)
            del track
            shifted = read_srt(out.srt, offset)
            cues += shifted
            spans += speech_spans(out.json, offset)
            entries.append(PartEntry(part.stem, part.section, float(offset), info.frames, len(shifted)))
            offset += info.seconds
    frames = sum(i.frames for i in infos)

    chapters: list[tuple[Fraction, Fraction, str]] = []
    start = Fraction(0)
    for k, (part, info) in enumerate(zip(present, infos, strict=True)):
        if k == 0 or part.section != present[k - 1].section:
            chapters.append((start, start + info.seconds, chapter_title(part.section)))
        else:
            a, _, title = chapters[-1]
            chapters[-1] = (a, start + info.seconds, title)
        start += info.seconds

    master_report = None
    sound = premaster
    if master_audio:
        sound = work / f"{name}.master.wav"
        temps.append(sound)
        report = mastering.master(premaster, sound, log=echo)
        echo(report.text())
        master_report = report.as_dict()

    cues = reflow(cues, spans)
    srt = output.with_suffix(".srt")
    srt.write_text(srt_text(cues), encoding="utf-8", newline="\n")
    listing = work / f"{name}.videos.txt"
    meta = work / f"{name}.chapters.txt"
    listing.write_text("".join(videos), encoding="utf-8")
    meta.write_text(chapters_text(chapters), encoding="utf-8", newline="\n")
    temps += [listing, meta]

    partial = output.with_name(f"{name}.part.mp4")
    subs = ["-i", str(srt)] if cues else []
    meta_input = "3" if cues else "2"
    echo(f"join: muxing {output.name}")
    _run([
        mastering.ffmpeg(), "-v", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(listing),
        "-i", str(sound), *subs,
        "-f", "ffmetadata", "-i", str(meta),
        "-map", "0:v", "-map", "1:a", *(["-map", "2:s"] if cues else []),
        "-map_metadata", meta_input, "-map_chapters", meta_input,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
        *(["-c:s", "mov_text", "-metadata:s:s:0", "language=eng"] if cues else []),
        "-metadata:s:a:0", "language=eng",
        # milliseconds: the QuickTime chapter track takes the movie timescale, and at FFmpeg 9's
        # own choice (48,000,000) its 32-bit durations overflow past 89 s (step 6 above)
        "-movie_timescale", "1000",
        "-movflags", "+faststart", str(partial),
    ])
    rf._replace(partial, output)

    report = JoinReport(str(output), str(srt), frames, fps, float(offset), entries,
                        [(float(a), float(b), t) for a, b, t in chapters], len(cues),
                        master=master_report, warnings=warnings)
    if master_report:
        after = master_report["after"]
        report.checks["master WAV at -16.0 ± 0.3 LUFS"] = abs(after["integrated"] + 16.0) <= 0.3
    if verify:
        counts = [next(t.samples for t in rf.mp4_tracks(p.outputs(folder).mp4) if t.kind == "vide")
                  for p in present]
        starts = [Fraction(0)]
        for info in infos[:-1]:
            starts.append(starts[-1] + info.seconds)
        start_error, end_error, packets = timeline_errors(output, counts, starts, offset)
        loud = mastering.ebur128(output)
        report.film = {"start_error_ms": round(1000 * start_error, 3),
                       "end_error_ms": round(1000 * end_error, 3), "packets": packets,
                       "ebur128": loud.line(), **asdict(loud)}
        report.checks["every video packet copied"] = packets == sum(counts)
        report.checks["each part's picture starts at its offset (within 1 ms)"] = start_error <= 0.001
        report.checks["the picture ends at the parts' total length (within 1 ms)"] = end_error <= 0.001
        written = [(Fraction(round(a * 1000), 1000), Fraction(round(b * 1000), 1000), t)
                   for a, b, t in chapters]
        report.checks["chapters read back as written (within 1 ms)"] = chapters_match(
            read_chapters(output), written)
        report.checks["sound as long as the video (within a frame)"] = (
            abs(loud.seconds - float(offset)) <= 0.1 + 1 / fps)
        if master_audio:
            report.checks[f"film at {LOUDNESS[0]} ± {LOUDNESS[1]} LUFS (ebur128)"] = (
                abs(loud.integrated - LOUDNESS[0]) <= LOUDNESS[1])
            report.checks[f"film true peak ≤ {MAX_TRUE_PEAK} dBTP (ebur128)"] = (
                loud.true_peak <= MAX_TRUE_PEAK)
    if retime:
        import retime_film

        echo(f"join: retiming {output.name}")
        report.retime = retime_film.retime(output, output, srt if cues else None, verify=verify,
                                           echo=echo)
        report.checks.update({f"retimed: {k}": v for k, v in report.retime["checks"].items()})
    if not keep:
        for path in temps:
            path.unlink(missing_ok=True)
    report.elapsed = time.perf_counter() - t0
    output.with_name(f"{name}.join.json").write_text(
        json.dumps(asdict(report), indent=1, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8")
    return report


def main(argv: list[str]) -> int:
    """The command line (see the module's docstring)."""
    parser = argparse.ArgumentParser(description="Join the rendered parts into the film.")
    parser.add_argument("-o", "--output", type=Path, default=BUILD / f"{FILM_NAME}.mp4",
                        help="the film to write (default build/Flatland.mp4)")
    parser.add_argument("--only", help="sections or parts, comma-separated (a review copy)")
    parser.add_argument("--folder", type=Path, default=rf.RENDERS, help="the renders (renders/)")
    parser.add_argument("--skip-missing", action="store_true", help="leave out parts not rendered")
    parser.add_argument("--keep", action="store_true", help="keep the WAVs and video copies")
    parser.add_argument("--no-master", action="store_true", help="encode the pre-master as is")
    parser.add_argument("--no-verify", action="store_true", help="skip the checks of the result")
    parser.add_argument("--no-retime", action="store_true",
                        help="keep the join's own decode times (step 8)")
    parser.add_argument("--file", type=Path, help="a scene file outside the playlist (its parts)")
    parser.add_argument("--section", help="with --file: the line file naming its parts")
    parser.add_argument("--lines", type=Path, help="the line files' folder (default film/lines)")
    args = parser.parse_args(argv)
    rf.use_lines(args.lines)
    every = (rf.file_parts(args.file, args.section) if args.file is not None
             else rf.playlist(warn=lambda w: print(f"note: {w}")))
    parts = rf.select(every, args.only)
    report = join(parts, args.output, folder=args.folder, master_audio=not args.no_master,
                  keep=args.keep, verify=not args.no_verify, skip_missing=args.skip_missing,
                  retime=not args.no_retime)
    print(report.text())
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
