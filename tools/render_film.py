"""Render the film's parts, each in its own process, into renders/ (bible § 11.14, § 13.3).

    python tools/render_film.py                       every part, in film order
    python tools/render_film.py --only s04,S05B       some sections or parts (globs work: "s1?")
    python tools/render_film.py --jobs 2              two parts at a time
    python tools/render_film.py --force               render even what is up to date
    python tools/render_film.py --list                the playlist and what is stale; renders nothing
    python tools/render_film.py --file film/sample.py --section t02 --lines tests/lines
                                                      a scene file outside the playlist: its
                                                      parts from that line file
    options: --resolution 1920x1080 --fps 30 --preset medium --crf 16 (the defaults)
             --timeout MIN (per part)  --no-prevoice  --folder PATH

The playlist is the film's order: s00_front, s01 to s12, s12b_part2_title, s13 to s22, then the
credits (`film/credits.py`, class `Credits`); each section's parts come from its line file's
"parts", in order. A section's scene file is `film/<stem before the first underscore>.py`
(`s00_front` is `film/s00.py`, `s12b_part2_title` is `film/s12b.py`).

Each part renders in a process of its own through the Python API (`Scene().render`, faster than
the CLI and without storyboards), at explicit settings, and writes, in `renders/`:

    <file>-<Scene>.mp4    the video, with ManimGX's AAC track (for review; the join ignores it)
    <file>-<Scene>.wav    the part's soundtrack as 32-bit float, exactly frame_count / fps * 48000
                          samples, stereo: the join's pre-master (docs/sound.md § 7.4)
    <file>-<Scene>.srt    its captions
    <file>-<Scene>.json   what was rendered, how, how long it took, the speech's times
    <file>-<Scene>.log    the render's own output

A part is skipped when its outputs are newer than its inputs (unless --force): the scene file, the
line file, the voice files its lines use, the `flatland` package, `music/` and `sfx/` (each
compared with the time its render started, so an edit made during a render is caught), the bed
position handed over by the part before it (`film/out/carry/<Scene>.json`, compared by content),
and the settings. A failed part never stops the others; the run ends with exit code 1 if any part
failed. Each part's render time and real-time factor (render seconds per second of film) go to
`renders/render_log.txt` and to the screen.

Before rendering, the lines the selected parts speak that are not yet in the voice cache are
spoken in this process, one after another (bible § 13.2 rule 12: two renders missing the same
line would both synthesize it and race on the cache).

With --jobs N, up to N parts render at once, but a part waits for the part before it in its
section, so the music it carries over (sound.md § 7.3) is the finished one.

Deviations from the contract, with their reasons:
- Bible § 11.14 has this tool also join the film; the join is tools/join_film.py, so that a
  review copy can be joined without rendering and the master runs once, at the end.
- Each part's soundtrack is written as a 32-bit float WAV from `film.soundtrack()`, which the
  join uses instead of the parts' AAC (sound.md § 7.4; the example driver of
  docs/api/sound_render.md § 6.5 clipped it to 16 bits).
- The worker starts the GPU (`_engine.start_gpu`) while the scene file imports and waits for it
  before the render's clock starts, so the logged render time is the scene's own.
- Outputs are written as `<stem>.new.*` and renamed into place (with retries), so a player
  holding the old video on Windows does not throw away a finished render; the record (.json) is
  written last and is what marks a render complete.
- The worker tells the music mixin where it renders (`FLATLAND_RENDERS`) and where carries go
  (`FLATLAND_CARRY`): `film/out/carry/` for renders/, `<folder>/carry/` for any other folder, so a
  draft never overwrites the bed position a final part was rendered with. The mixin judges a
  carry by the previous part's record ("started"), not by file times of the video.
- `--file`, `--section`, and `--lines` render a scene file outside the playlist (the sample
  scene), its parts taken from a line file in another folder (`FLATLAND_LINES`).
- Library pass 2: a part always renders as written, never as a `TiltScene`'s flat preview
  (`FLATLAND_FLAT` is removed from the worker's environment; tools/flat_check.py sets it for
  `manimgx inspect` only). A spoken line's reverb tail is a plain sound after its head
  (docs/rulings.md 23b): the record's "speech" holds the heads, which is what holds the scene,
  and `tear_down` waits for the last tail, so "cut" stays empty.
"""

from __future__ import annotations

import argparse
import fnmatch
import importlib.util
import json
import math
import os
import re
import struct
import subprocess
import sys
import threading
import time
import traceback
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent
FILM = ROOT / "film"
RENDERS = ROOT / "renders"
LOG_NAME = "render_log.txt"
CARRY_DIR = FILM / "out" / "carry"  # sound.md § 2.1, § 7.3: written by the music mixin
RATE = 48_000

ORDER: tuple[str, ...] = (
    "s00_front", "s01", "s02", "s03", "s04", "s05", "s06", "s07", "s08", "s09", "s10", "s11",
    "s12", "s12b_part2_title", "s13", "s14", "s15", "s16", "s17", "s18", "s19", "s20", "s21",
    "s22",
)
CREDITS_FILE, CREDITS_SCENE = "credits.py", "Credits"  # bible § 14: film/credits.py, Credits

PRESETS = ("ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower",
           "veryslow", "placebo")


# ── settings and parts ────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Settings:
    """How a part is rendered: resolution, frame rate, and x264's preset and CRF."""

    width: int = 1920
    height: int = 1080
    fps: int = 30
    preset: str = "medium"
    crf: float = 16.0

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0 or self.width % 2 or self.height % 2:
            raise ValueError(f"a video needs an even width and height, not {self.width}x{self.height}")
        if self.fps < 1 or RATE % self.fps:
            raise ValueError(f"{self.fps} fps: the frame rate must divide {RATE}, so that a frame"
                             " is a whole number of sound samples")
        if self.preset not in PRESETS:
            raise ValueError(f"unknown x264 preset {self.preset!r}; one of {', '.join(PRESETS)}")
        if not 1 <= self.crf <= 51:
            raise ValueError(f"CRF {self.crf}: x264 takes 1 to 51 here (below 1 it fails)")

    @classmethod
    def parse(cls, resolution: str = "1920x1080", fps: int = 30, preset: str = "medium",
              crf: float = 16.0) -> Settings:
        """Settings from command-line values.

        Args:
            resolution: "WIDTHxHEIGHT".
            fps: Frames per second.
            preset: x264 preset.
            crf: x264 constant rate factor.

        Returns:
            The settings (raises ValueError if they cannot make a video).
        """
        found = re.fullmatch(r"\s*(\d+)\s*[xX]\s*(\d+)\s*", resolution)
        if not found:
            raise ValueError(f"resolution {resolution!r}: write it as WIDTHxHEIGHT")
        return cls(int(found.group(1)), int(found.group(2)), int(fps), preset, float(crf))

    def as_dict(self) -> dict[str, object]:
        """The settings as plain data."""
        return asdict(self)

    def label(self) -> str:
        """For the log: "1920x1080 30 fps medium CRF 16"."""
        return f"{self.width}x{self.height} {self.fps} fps {self.preset} CRF {self.crf:g}"


@dataclass(frozen=True)
class Outputs:
    """The files a part's render writes."""

    mp4: Path
    wav: Path
    srt: Path
    json: Path
    log: Path


@dataclass(frozen=True)
class Part:
    """One part of the film: a scene class in a scene file, and the lines it speaks.

    Attributes:
        index: Its place in the playlist.
        section: The line file's stem ("s04", "s00_front"); "" for the credits.
        scene: The scene class's name ("S04A").
        file: The scene file.
        first: The id of its first line ("" if it speaks none).
        last: The id of its last line.
    """

    index: int
    section: str
    scene: str
    file: Path
    first: str = ""
    last: str = ""

    @property
    def stem(self) -> str:
        """The name of its outputs: "<scene file stem>-<Scene>" ("s04-S04A")."""
        return f"{self.file.stem}-{self.scene}"

    @property
    def voice_dir(self) -> Path:
        """Where ManimGX caches its narration: `voice/` beside the scene file."""
        return self.file.parent / "voice"

    def outputs(self, folder: Path = RENDERS) -> Outputs:
        """Its output files in `folder`."""
        base = folder / self.stem
        return Outputs(*(base.with_suffix(s) for s in (".mp4", ".wav", ".srt", ".json", ".log")))

    def lines(self) -> list:
        """The lines it speaks (`flatland.lines.Line`), in order; none for the credits."""
        if not self.section or not self.first:
            return []
        from flatland import lines

        return lines.load(self.section).part(self.scene)

    def matches(self, pattern: str) -> bool:
        """Whether a --only pattern names it: its section, scene file, scene, or output stem."""
        names = (self.section, self.file.stem, self.scene, self.stem)
        return any(n and fnmatch.fnmatch(n.lower(), pattern.lower()) for n in names)


def scene_file(section: str, film: Path = FILM) -> Path:
    """The scene file of a section: `film/<stem before the first underscore>.py`."""
    return film / f"{section.split('_')[0]}.py"


def playlist(order: Sequence[str] = ORDER, *, credits: bool = True, film: Path = FILM,
             warn: Callable[[str], None] | None = None) -> list[Part]:
    """The film's parts, in order.

    Args:
        order: The sections (line-file stems), in film order.
        credits: End with the credits scene (`film/credits.py`, `Credits`).
        film: The folder of the scene files.
        warn: Told about sections whose line file is missing or has no parts yet.

    Returns:
        The parts, indexed in order.
    """
    from flatland import lines

    lines.load.cache_clear()  # line files change while the film is made
    parts: list[Part] = []
    for section in order:
        try:
            sec = lines.load(section)
        except FileNotFoundError:
            if warn:
                warn(f"{section}: no line file")
            continue
        if not sec.parts:
            if warn:
                warn(f"{section}: its line file has no parts yet")
            continue
        for p in sec.parts:
            parts.append(Part(len(parts), section, p.scene, scene_file(section, film), p.first, p.last))
    if credits:
        parts.append(Part(len(parts), "", CREDITS_SCENE, film / CREDITS_FILE))
    return parts


def select(parts: Sequence[Part], only: str | None) -> list[Part]:
    """The parts a --only filter names, in film order.

    Args:
        parts: The playlist.
        only: Comma-separated patterns (section, scene file, scene, or output stem; globs and
            any case), or None for all.

    Returns:
        The selected parts. Raises ValueError for a pattern that names nothing.
    """
    if not only:
        return list(parts)
    patterns = [p.strip() for p in only.split(",") if p.strip()]
    unknown = [pat for pat in patterns if not any(part.matches(pat) for part in parts)]
    if unknown:
        raise ValueError(f"--only: nothing in the playlist matches {', '.join(unknown)}")
    return [part for part in parts if any(part.matches(pat) for pat in patterns)]


def previous_in_section(part: Part, parts: Sequence[Part]) -> Part | None:
    """The part before `part` in its section, among `parts` (None for a section's first)."""
    before = [p for p in parts if p.section == part.section and p.section and p.index < part.index]
    return before[-1] if before else None


# ── MP4 headers ───────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Mp4Info:
    """What a ManimGX MP4's boxes say: its movie header has the frame rate as its timescale
    and the frame count as its duration (docs/api/sound_render.md § 6.5)."""

    frames: int
    fps: int
    has_sound: bool
    width: int
    height: int

    @property
    def seconds(self) -> Fraction:
        """The video's exact length."""
        return Fraction(self.frames, self.fps)

    @property
    def samples(self) -> int:
        """Its length in sound samples at 48 kHz."""
        return int(self.frames * RATE // self.fps)


def mp4_info(path: Path) -> Mp4Info:
    """Read a ManimGX MP4's frame count, frame rate, sound, and size from its moov box.

    Args:
        path: The MP4.

    Returns:
        An `Mp4Info`. Raises ValueError if the file has no moov box.
    """
    with path.open("rb") as f:
        while len(head := f.read(8)) == 8:
            size, kind = struct.unpack(">I4s", head)
            if size == 1:
                size = struct.unpack(">Q", f.read(8))[0]
                body = size - 16
            elif size == 0:
                break
            else:
                body = size - 8
            if kind == b"moov":
                moov = f.read(body)
                at = moov.index(b"mvhd") + 4  # its version byte
                if moov[at] == 0:
                    scale, duration = struct.unpack(">II", moov[at + 12 : at + 20])
                else:
                    scale, duration = struct.unpack(">IQ", moov[at + 20 : at + 32])
                width = height = 0
                if (v := moov.find(b"avc1")) >= 0:
                    width, height = struct.unpack(">HH", moov[v + 4 + 24 : v + 4 + 28])
                return Mp4Info(int(duration), int(scale), b"soun" in moov, width, height)
            f.seek(body, 1)
    raise ValueError(f"{path}: no moov box (not a finished MP4)")


@dataclass(frozen=True)
class Track:
    """One track of an MP4: its handler ("vide", "soun", "sbtl", "text"), its media duration
    (from its mdhd box: the span of its decode times, which B-frames make longer than the
    picture's), and its number of samples (stsz)."""

    kind: str
    timescale: int
    duration: int
    samples: int = 0

    @property
    def seconds(self) -> Fraction:
        """The track's media duration."""
        return Fraction(self.duration, self.timescale)


def _boxes(data: bytes, start: int = 0, end: int | None = None):  # noqa: ANN202 - a generator
    """(kind, body start, body end) of each box in data[start:end]."""
    end = len(data) if end is None else end
    at = start
    while at + 8 <= end:
        size, kind = struct.unpack(">I4s", data[at : at + 8])
        head = 8
        if size == 1:
            size, head = struct.unpack(">Q", data[at + 8 : at + 16])[0], 16
        elif size == 0:
            size = end - at
        if size < head:
            return
        yield kind, at + head, at + size
        at += size


def mp4_tracks(path: Path) -> list[Track]:
    """The tracks of any MP4, each with its exact media duration (mdhd).

    Args:
        path: The MP4.

    Returns:
        The tracks in file order.
    """
    with path.open("rb") as f:
        moov = None
        while len(head := f.read(8)) == 8:
            size, kind = struct.unpack(">I4s", head)
            body = size - 8
            if size == 1:
                body = struct.unpack(">Q", f.read(8))[0] - 16
            elif size == 0:
                break
            if kind == b"moov":
                moov = f.read(body)
                break
            f.seek(body, 1)
    if moov is None:
        raise ValueError(f"{path}: no moov box")
    tracks = []
    for kind, a, b in _boxes(moov):
        if kind != b"trak":
            continue
        for kind2, a2, b2 in _boxes(moov, a, b):
            if kind2 != b"mdia":
                continue
            handler, scale, duration, samples = "", 0, 0, 0
            for kind3, a3, b3 in _boxes(moov, a2, b2):
                if kind3 == b"hdlr":
                    handler = moov[a3 + 8 : a3 + 12].decode("latin-1")
                elif kind3 == b"mdhd":
                    if moov[a3] == 0:
                        scale, duration = struct.unpack(">II", moov[a3 + 12 : a3 + 20])
                    else:
                        scale, duration = struct.unpack(">IQ", moov[a3 + 20 : a3 + 32])
                elif kind3 == b"minf":
                    for kind4, a4, b4 in _boxes(moov, a3, b3):
                        if kind4 != b"stbl":
                            continue
                        for kind5, a5, _ in _boxes(moov, a4, b4):
                            if kind5 in (b"stsz", b"stz2"):
                                samples = struct.unpack(">I", moov[a5 + 8 : a5 + 12])[0]
            tracks.append(Track(handler, scale, duration, samples))
    return tracks


# ── inputs: what a part's render depends on ───────────────────────────────────────────────


def _files(folder: Path, suffixes: tuple[str, ...] | None = None) -> list[Path]:
    if not folder.is_dir():
        return []
    return [p for p in folder.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
            and (suffixes is None or p.suffix in suffixes)]


def shared_inputs(root: Path = ROOT) -> list[Path]:
    """Inputs of every part: the `flatland` package's code and data (.py, .json; a cache or log
    a module might write there is not an input), and everything in `music/` and `sfx/`."""
    return (_files(root / "flatland", (".py", ".json")) + _files(root / "music")
            + _files(root / "sfx"))


def voice_stem(speaker: str, text: str) -> str:
    """The file stem ManimGX 0.1.1 gives a line in its voice cache (`cached` in
    manimgx/audio/sound.py): a slug of the text and a digest of the voice and the text."""
    from manimgx._engine import digest
    from manimgx.audio.sound import _identity

    from flatland.cast import voice

    key = f"{digest(_identity(voice(speaker)).encode(), b'\0', text.encode()):016x}"
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]
    return f"{slug}-{key[:10]}"


def voice_files(part: Part) -> list[tuple[str, Path]]:
    """The voice-cache JSON of each line the part speaks, with the line's id."""
    return [(line.id, part.voice_dir / f"{voice_stem(line.speaker, line.text)}.json")
            for line in part.lines()]


def carry_file(part: Part, parts: Sequence[Part]) -> Path | None:
    """The bed position the part before it in its section hands over (sound.md § 7.3)."""
    before = previous_in_section(part, parts)
    return None if before is None else CARRY_DIR / f"{before.scene}.json"


def _read_text(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def stale(part: Part, settings: Settings, folder: Path = RENDERS,
          parts: Sequence[Part] = ()) -> str | None:
    """Why a part needs rendering, or None if its outputs are up to date.

    Args:
        part: The part.
        settings: The settings it should be rendered at.
        folder: Where its outputs are.
        parts: The playlist (for the bed position carried from the part before it).

    Returns:
        A short reason ("no video", "film/s04.py changed", ...) or None.
    """
    out = part.outputs(folder)
    for name in ("mp4", "wav", "srt", "json"):
        if not getattr(out, name).is_file():
            return f"no {name}"
    try:
        meta = json.loads(out.json.read_text(encoding="utf-8"))
        info = mp4_info(out.mp4)
    except (OSError, ValueError) as error:
        return f"unreadable output ({error})"
    if meta.get("settings") != settings.as_dict():
        return "rendered at other settings"
    if meta.get("frame_count") != info.frames or meta.get("file") != str(part.file):
        return "the video and its record disagree"
    started = float(meta.get("started", 0))
    from flatland import lines

    lines.load.cache_clear()  # line files change during a long run: read them fresh
    for path in [part.file, *([_line_file(part.section)] if part.section else []),
                 *shared_inputs()]:
        try:
            if path.stat().st_mtime > started:
                return f"{_rel(path)} changed"
        except FileNotFoundError:
            return f"{_rel(path)} missing"
    done = out.mp4.stat().st_mtime
    for line_id, path in voice_files(part):
        try:
            if path.stat().st_mtime > done:
                return f"voice of {line_id} changed"
        except FileNotFoundError:
            return f"voice of {line_id} not in the cache"
    if _read_text(carry_file(part, parts)) != meta.get("carry_in"):
        return "the bed carried from the part before changed"
    own = CARRY_DIR / f"{part.scene}.json"  # written by this render's tear_down, before "finished"
    if folder.resolve() == RENDERS.resolve() and own.is_file():
        if own.stat().st_mtime > float(meta.get("finished", started)) + 1.0:
            return "its bed carry was overwritten by another render (a CLI draft or inspect)"
    return None


def _line_file(section: str) -> Path:
    from flatland import lines

    return lines.LINES_DIR / f"{section}.json"


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


# ── the worker: one part, in its own process ──────────────────────────────────────────────


def load_scene(file: Path) -> ModuleType:
    """Load a scene file as the ManimGX CLI does: a module named by its stem, its folder first
    on sys.path (docs/api/sound_render.md § 6.1).

    Args:
        file: The scene file.

    Returns:
        The module.
    """
    folder = str(file.parent)
    if folder not in sys.path:
        sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location(file.stem, file)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {file}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[file.stem] = module
    spec.loader.exec_module(module)
    return module


def _replace(source: Path, target: Path, tries: int = 6) -> None:
    """os.replace with retries: on Windows a player holding the target locks it."""
    for k in range(tries):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if k == tries - 1:
                raise PermissionError(f"cannot replace {target} (is it open in a player?); "
                                      f"the new file is kept as {source.name}") from None
            time.sleep(1.0)


def _stereo(track, samples: int):  # noqa: ANN001, ANN202 - numpy arrays
    import numpy as np

    if track is None:
        return np.zeros((samples, 2), np.float32)
    track = np.asarray(track, np.float32)
    if track.ndim == 1:
        track = track[:, None]
    if track.shape[1] == 1:
        track = np.repeat(track, 2, axis=1)  # ManimGX adds a mono clip to both channels in full
    elif track.shape[1] > 2:
        track = track[:, :2]
    if len(track) != samples:
        track = np.pad(track[:samples], ((0, max(0, samples - len(track))), (0, 0)))
    return np.ascontiguousarray(track)


def worker_env(folder: Path) -> dict[str, str]:
    """The environment a part's process gets: where it renders and where its bed carries go
    (`film/out/carry/` for renders/, else `<folder>/carry/`), and the line files' folder."""
    from flatland import lines

    try:
        final = folder.resolve() == RENDERS.resolve()
    except OSError:
        final = False
    return {"FLATLAND_RENDERS": str(folder), "FLATLAND_CARRY": str(CARRY_DIR if final else folder / "carry"),
            "FLATLAND_LINES": str(lines.LINES_DIR)}


def run_worker(spec: dict) -> dict:
    """Render one part in this process and write its outputs (the child's side).

    Args:
        spec: {"file", "scene", "folder", "stem", "settings", "wav", "carry"}: the scene file
            and class, the output folder and stem, the settings (`Settings.as_dict()`), whether
            to write the float soundtrack, and the carry file to record.

    Returns:
        The record written to `<stem>.json`.
    """
    started = time.time()
    t0 = time.perf_counter()
    file, scene = Path(spec["file"]), spec["scene"]
    folder, stem = Path(spec["folder"]), spec["stem"]
    settings = Settings(**spec["settings"])
    carry_in = _read_text(Path(spec["carry"])) if spec.get("carry") else None
    folder.mkdir(parents=True, exist_ok=True)  # ManimGX 0.1.1 does not make it
    os.environ.pop("FLATLAND_FLAT", None)  # a part renders as written: never its flat preview
    os.environ.update(worker_env(folder) | {k: v for k, v in spec.get("env", {}).items() if v})

    from manimgx import _engine

    _engine.start_gpu()  # on a thread of its own, while the scene loads

    import numpy as np

    import manimgx as m

    module = load_scene(file)
    from flatland import music as _music

    _music.CARRY_DIR = Path(os.environ["FLATLAND_CARRY"])  # even if the scene file imported it first
    _music.RENDERS_DIR = Path(os.environ["FLATLAND_RENDERS"])
    try:
        cls = getattr(module, scene)
    except AttributeError:
        names = sorted(n for n, v in vars(module).items() if isinstance(v, type)
                       and issubclass(v, m.Scene) and v.__module__ == module.__name__)
        raise AttributeError(f"{file.name} has no scene {scene!r}; its scenes: "
                             f"{', '.join(names) or 'none'}") from None
    # after the import, as the CLI applies -r and --fps: the file's own settings lose
    m.config.pixel_width, m.config.pixel_height = settings.width, settings.height
    m.config.frame_rate = settings.fps
    if m.config.simulation_rate % settings.fps:
        m.config.simulation_rate = settings.fps * math.ceil(m.config.simulation_rate / settings.fps)
    adapter = _engine.adapter_info()  # waits for the GPU, so the render's time is its own
    t1 = time.perf_counter()
    new = {k: folder / f"{stem}.new{k}" for k in (".mp4", ".wav", ".srt")}
    film = cls().render(new[".mp4"], preset=settings.preset, crf=settings.crf)
    t2 = time.perf_counter()

    fps = Fraction(film.fps)
    frames = int(film.frame_count)
    exact = Fraction(frames) * RATE / fps
    samples = int(exact)
    record_peak = None
    if spec.get("wav", True):
        import soundfile as sf

        track = _stereo(film.soundtrack(), samples)
        record_peak = float(np.max(np.abs(track))) if len(track) else 0.0
        sf.write(str(new[".wav"]), track, RATE, subtype="FLOAT",
                 format="RF64" if track.nbytes > 4_000_000_000 else "WAV")
        del track
    new[".srt"].write_text(film.subtitles(), encoding="utf-8", newline="\n")
    for suffix, path in new.items():
        if path.exists():
            _replace(path, folder / f"{stem}{suffix}")
    t3 = time.perf_counter()

    speech = []
    plays = sorted((float(p.start), float(p.end)) for p in film.plays)
    for clip in film.clips:
        if getattr(clip.sound, "speaks", False):
            begin = float(clip.start)
            end = begin + float(clip.sound.duration)
            if clip.end is not None:
                end = min(end, float(clip.end))
            words = clip.sound.words
            # the play that speaks it ends when its animations have landed (ruling 23b: the
            # speech is the head; a line's animations may outlast it)
            held = max([b for a, b in plays if a <= begin + 1e-9 < b] or [end])
            speech.append({"start": round(begin, 4), "end": round(end, 4),
                           "spoken_end": round(begin + (words[-1].end if words else 0.0), 4),
                           "play_end": round(max(held, end), 4),
                           "text": clip.sound.text})
    tails = [{"start": round(float(clip.start), 4),  # reverb tails ringing on (ruling 23b)
              "end": round(float(clip.start) + float(clip.sound.duration), 4)}
             for clip in film.clips if getattr(clip.sound, "voice_tail", False)]
    cut = []
    for clip, lost in film.cut():
        what = getattr(clip.sound, "text", None) or f"a sound of {clip.sound.duration:.2f} s"
        cut.append({"start": round(float(clip.start), 3), "lost": round(float(lost), 3),
                    "what": what[:80]})
    export = film.export
    video_seconds = frames / float(fps)
    record = {
        "part": stem,
        "scene": scene,
        "file": str(file),
        "settings": settings.as_dict(),
        "started": started,
        "finished": time.time(),
        "render_seconds": round(t2 - t1, 3),
        "total_seconds": round(t3 - t0, 3),
        "startup_seconds": round(t1 - t0, 3),
        "x264_seconds": round(export.x264, 3) if export else None,
        "bytes": export.bytes if export else None,
        "frame_count": frames,
        "fps": str(fps),
        "video_seconds": round(video_seconds, 4),
        "rtf": round((t2 - t1) / video_seconds, 4) if video_seconds else None,
        "fps_rendered": round(frames / (t2 - t1), 2) if t2 > t1 else None,
        "samples": samples if spec.get("wav", True) else None,
        "exact_samples": exact.denominator == 1,
        "peak": record_peak,
        "plays": len(film.plays),
        "cut": cut,
        "speech": speech,
        "tails": tails,
        "carry_in": carry_in,
        "manimgx": getattr(m, "__version__", "0.1.1"),
        "gpu": f"{adapter.get('name', '?')} ({adapter.get('backend', '?')})",
    }
    tmp = folder / f"{stem}.json.new"
    tmp.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    _replace(tmp, folder / f"{stem}.json")
    return record


# ── the parent: one process per part ──────────────────────────────────────────────────────


@dataclass
class Outcome:
    """What happened to one part in a run."""

    part: Part
    status: str  # "rendered", "skipped", or "failed"
    reason: str = ""  # why it was rendered or skipped
    seconds: float = 0.0  # wall time of its process
    message: str = ""  # the error, for a failed part
    record: dict = field(default_factory=dict)  # its <stem>.json

    def line(self) -> str:
        """One line for the log."""
        stem = f"{self.part.stem:<16}"
        if self.status == "skipped":
            return f"{stem} skipped   {self.reason}"
        if self.status == "failed":
            return f"{stem} FAILED    after {_clock(self.seconds)}: {self.message}"
        r = self.record
        film_s = float(r.get("video_seconds") or 0.0)
        render = float(r.get("render_seconds") or 0.0)
        x264 = r.get("x264_seconds")
        extra = f", x264 {_clock(x264)}" if x264 is not None else ""
        cut = f"; {len(r['cut'])} sound(s) cut short" if r.get("cut") else ""
        return (f"{stem} rendered  {_clock(film_s)} of film in {_clock(render)} "
                f"({render / film_s if film_s else 0:.2f}x real time; process {_clock(self.seconds)}"
                f"{extra}) [{self.reason}]{cut}")


def _clock(seconds: float | None) -> str:
    if seconds is None:
        return "?"
    seconds = float(seconds)
    h, rest = divmod(seconds, 3600)
    m_, s = divmod(rest, 60)
    return f"{int(h)}:{int(m_):02d}:{s:04.1f}" if h else f"{int(m_)}:{s:04.1f}"


_RUNNING: set[subprocess.Popen] = set()
_RUNNING_LOCK = threading.Lock()


def render_part(part: Part, settings: Settings, folder: Path = RENDERS, *,
                reason: str = "", wav: bool = True, carry: Path | None = None,
                timeout: float | None = None) -> Outcome:
    """Render one part in a new process and wait for it.

    Args:
        part: The part.
        settings: Resolution, frame rate, preset, CRF.
        folder: The output folder (made if missing).
        reason: Why it is rendered (for the log).
        wav: Write the float soundtrack (drafts need none).
        carry: The carry file of the part before it, recorded so a later run notices a change.
        timeout: Seconds before the process is killed.

    Returns:
        Its `Outcome`; a failure is reported, never raised.
    """
    folder.mkdir(parents=True, exist_ok=True)
    out = part.outputs(folder)
    if not part.file.is_file():
        return Outcome(part, "failed", reason, message=f"no scene file {_rel(part.file)}")
    spec = {"file": str(part.file), "scene": part.scene, "folder": str(folder), "stem": part.stem,
            "settings": settings.as_dict(), "wav": wav, "carry": str(carry) if carry else None}
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", **worker_env(folder))
    env.pop("FLATLAND_FLAT", None)  # the flat preview is for inspect (tools/flat_check.py) only
    t0 = time.perf_counter()
    with out.log.open("w", encoding="utf-8") as log:
        log.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {part.stem} at {settings.label()}\n")
        log.flush()
        proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--worker",
                                 json.dumps(spec)], stdout=log, stderr=subprocess.STDOUT,
                                cwd=str(ROOT), env=env)
        with _RUNNING_LOCK:
            _RUNNING.add(proc)
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            code = None
        finally:
            with _RUNNING_LOCK:
                _RUNNING.discard(proc)
    seconds = time.perf_counter() - t0
    if code is None:
        return Outcome(part, "failed", reason, seconds, f"timed out after {_clock(timeout)}")
    if code != 0:
        return Outcome(part, "failed", reason, seconds, _error_of(out.log))
    try:
        record = json.loads(out.json.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return Outcome(part, "failed", reason, seconds, f"no record written ({error})")
    return Outcome(part, "rendered", reason, seconds, record=record)


def _error_of(log: Path) -> str:
    """The last line of a traceback in a render's log, and where the log is."""
    try:
        lines = [x for x in log.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
    except OSError:
        lines = []
    last = next((x for x in reversed(lines) if re.match(r"^\w[\w.]*(Error|Exception|Interrupt)\b", x)),
                lines[-1] if lines else "the process failed")
    return f"{last.strip()[:300]} (see {_rel(log)})"


def kill_all() -> None:
    """Stop every render process this module started."""
    with _RUNNING_LOCK:
        for proc in list(_RUNNING):
            proc.kill()


def prevoice(parts: Iterable[Part], echo: Callable[[str], None] = print) -> int:
    """Speak, in this process, every line of `parts` not yet in its voice cache.

    Args:
        parts: The parts.
        echo: Where progress goes.

    Returns:
        How many lines were spoken.
    """
    missing = []
    for part in parts:
        try:
            for line in part.lines():
                if not (part.voice_dir / f"{voice_stem(line.speaker, line.text)}.json").is_file():
                    missing.append((part, line))
        except Exception as error:  # a line file being edited: the render will say more
            echo(f"  {part.stem}: cannot list its lines ({error})")
    if not missing:
        return 0
    from manimgx.audio.sound import cached

    from flatland.cast import voice

    echo(f"speaking {len(missing)} line(s) not yet in the voice cache ...")
    spoken = 0
    t0 = time.perf_counter()
    for part, line in missing:
        try:
            cached(voice(line.speaker), line.text, part.voice_dir)
            spoken += 1
        except Exception as error:  # the render will speak it, or fail with the reason
            echo(f"  {line.id}: {type(error).__name__}: {error}")
    echo(f"  spoke {spoken} line(s) in {_clock(time.perf_counter() - t0)}")
    return spoken


def render_parts(parts: Sequence[Part], settings: Settings, *, folder: Path = RENDERS,
                 jobs: int = 1, force: bool = False, prevoice_lines: bool = True,
                 timeout: float | None = None, playlist_parts: Sequence[Part] | None = None,
                 log_path: Path | None = None, echo: Callable[[str], None] = print,
                 runner: Callable[[Part, str], Outcome] | None = None) -> list[Outcome]:
    """Render the parts that are stale, up to `jobs` at a time, each in its own process.

    A part starts only after the part before it in its section has finished (if that part is
    in this run), and its staleness is judged just before it starts, so a predecessor's new
    render is seen. A failed part is logged and the others go on.

    Args:
        parts: The parts to consider, in film order.
        settings: The render settings.
        folder: The output folder.
        jobs: Parts rendered at once.
        force: Render every part, stale or not.
        prevoice_lines: Speak missing lines first, in this process.
        timeout: Seconds per part before its process is killed.
        playlist_parts: The whole playlist (for the carried beds); default `parts`.
        log_path: The log file (default `folder/render_log.txt`).
        echo: Where each log line is also shown.
        runner: Renders one part (for tests); default `render_part`.

    Returns:
        One `Outcome` per part, in film order.
    """
    folder.mkdir(parents=True, exist_ok=True)
    everything = list(playlist_parts or parts)
    log_path = log_path or folder / LOG_NAME
    lock = threading.Lock()

    def log(text: str) -> None:
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with lock:
            echo(f"{stamp}  {text}")
            with log_path.open("a", encoding="utf-8") as f:
                f.write(f"{stamp}  {text}\n")

    log(f"== render_film: {len(parts)} part(s) at {settings.label()}, jobs {jobs}"
        f"{', forced' if force else ''} ==")
    if prevoice_lines:
        prevoice(parts, echo=lambda s: log(s))

    def run(part: Part, reason: str) -> Outcome:
        if runner is not None:
            return runner(part, reason)
        return render_part(part, settings, folder, reason=reason, timeout=timeout,
                           carry=carry_file(part, everything))

    def guarded(part: Part, reason: str) -> Outcome:
        try:
            return run(part, reason)
        except Exception as error:  # a failed part never stops the others
            return Outcome(part, "failed", reason, message=f"{type(error).__name__}: {error}"
                           f"\n{traceback.format_exc(limit=3)}")

    pending = list(parts)
    selected = set(parts)
    running: dict[Future, Part] = {}
    finished: set[Part] = set()
    outcomes: dict[Part, Outcome] = {}
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        try:
            while pending or running:
                i = 0
                while i < len(pending) and len(running) < max(1, jobs):
                    part = pending[i]
                    before = previous_in_section(part, everything)
                    if before is not None and before in selected and before not in finished:
                        i += 1
                        continue
                    pending.pop(i)
                    try:
                        reason = "forced" if force else stale(part, settings, folder, everything)
                    except Exception as error:  # e.g. a line file being written
                        reason = f"cannot tell if up to date ({type(error).__name__}: {error})"
                    if reason is None:
                        outcomes[part] = Outcome(part, "skipped", "up to date")
                        finished.add(part)
                        log(outcomes[part].line())
                        continue
                    log(f"{part.stem:<16} started   [{reason}]")
                    running[pool.submit(guarded, part, reason)] = part
                if not running:
                    continue
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in done:
                    part = running.pop(future)
                    outcomes[part] = future.result()
                    finished.add(part)
                    log(outcomes[part].line())
        except KeyboardInterrupt:
            kill_all()
            log("interrupted: render processes stopped")
            raise
    rendered = [o for o in outcomes.values() if o.status == "rendered"]
    failed = [o for o in outcomes.values() if o.status == "failed"]
    film_s = sum(float(o.record.get("video_seconds") or 0) for o in rendered)
    render_s = sum(float(o.record.get("render_seconds") or 0) for o in rendered)
    log(f"== {len(rendered)} rendered, {len(outcomes) - len(rendered) - len(failed)} skipped, "
        f"{len(failed)} failed; {_clock(film_s)} of film in {_clock(render_s)} of rendering"
        f"{f' ({render_s / film_s:.2f}x real time)' if film_s else ''}, wall {_clock(time.perf_counter() - t0)} ==")
    return [outcomes[p] for p in parts]


# ── the command line ──────────────────────────────────────────────────────────────────────


def _arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render the film's parts, each in its own process, into renders/.")
    parser.add_argument("--only", help="sections or parts, comma-separated (globs work)")
    parser.add_argument("--jobs", type=int, default=1, help="parts rendered at once (default 1)")
    parser.add_argument("--force", action="store_true", help="render even what is up to date")
    parser.add_argument("--resolution", default="1920x1080", help="WIDTHxHEIGHT (default 1920x1080)")
    parser.add_argument("--fps", type=int, default=30, help="frames per second (default 30)")
    parser.add_argument("--preset", default="medium", choices=PRESETS, help="x264 preset (medium)")
    parser.add_argument("--crf", type=float, default=16.0, help="x264 CRF (default 16)")
    parser.add_argument("--timeout", type=float, help="minutes per part before it is stopped")
    parser.add_argument("--no-prevoice", action="store_true",
                        help="do not speak missing lines before rendering")
    parser.add_argument("--folder", type=Path, default=RENDERS, help="output folder (renders/)")
    parser.add_argument("--list", action="store_true", help="show the playlist and what is stale")
    parser.add_argument("--file", type=Path, help="a scene file outside the playlist")
    parser.add_argument("--section", help="with --file: the line file naming its parts "
                        "(default: the file's stem)")
    parser.add_argument("--lines", type=Path, help="the line files' folder (default film/lines)")
    parser.add_argument("--worker", help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def use_lines(folder: Path | None) -> None:
    """Read line files from `folder` (and tell the render processes), if given."""
    if folder is None:
        return
    from flatland import lines

    lines.LINES_DIR = folder.resolve()
    os.environ["FLATLAND_LINES"] = str(lines.LINES_DIR)
    lines.load.cache_clear()


def file_parts(file: Path, section: str | None = None) -> list[Part]:
    """The parts of a scene file outside the playlist, from its line file's "parts".

    Args:
        file: The scene file.
        section: The line file's stem; None for the file's stem.

    Returns:
        Its parts, indexed from 0.
    """
    from flatland import lines

    stem = section or file.stem
    lines.load.cache_clear()
    sec = lines.load(stem)
    if not sec.parts:
        raise ValueError(f"{stem}: its line file has no parts")
    return [Part(i, stem, p.scene, file.resolve(), p.first, p.last) for i, p in enumerate(sec.parts)]


def main(argv: list[str]) -> int:
    """The command line (see the module's docstring)."""
    args = _arguments(argv)
    if args.worker:
        try:
            run_worker(json.loads(args.worker))
        except BaseException:
            traceback.print_exc()
            return 1
        return 0
    warnings: list[str] = []
    try:
        settings = Settings.parse(args.resolution, args.fps, args.preset, args.crf)
        use_lines(args.lines)
        if args.file is not None:
            parts = file_parts(args.file, args.section)
        else:
            parts = playlist(warn=warnings.append)
        chosen = select(parts, args.only)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    for w in warnings:
        print(f"note: {w}")
    if args.list:
        for part in chosen:
            reason = stale(part, settings, args.folder, parts) if part.file.is_file() else "no scene file"
            print(f"{part.index:3d}  {part.stem:<16} {part.section or '(credits)':<17} "
                  f"{part.first or '':>9}..{part.last or '':<9} {reason or 'up to date'}")
        return 0
    try:
        outcomes = render_parts(chosen, settings, folder=args.folder, jobs=args.jobs,
                                force=args.force, prevoice_lines=not args.no_prevoice,
                                timeout=args.timeout * 60 if args.timeout else None,
                                playlist_parts=parts)
    except KeyboardInterrupt:
        return 130
    return 1 if any(o.status == "failed" for o in outcomes) else 0


if __name__ == "__main__":
    if str(ROOT) not in sys.path:
        sys.path.insert(1, str(ROOT))  # flatland, when run without the venv's .pth
    raise SystemExit(main(sys.argv[1:]))
