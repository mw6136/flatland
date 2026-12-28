"""Check the mix: per scene, per rendered part, and for the finished film (docs/sound.md § 7.5).

    python tools/check_mix.py S04A [S04B ...]          scenes: re-run without video (fast)
    python tools/check_mix.py --file f.py SCENE        a scene not (yet) in a line file's parts
    python tools/check_mix.py --file film/sample.py --section t02 --lines tests/lines SampleA SampleB
                                                       a scene file outside the playlist, its parts
                                                       from that line file (also with --renders)
    python tools/check_mix.py --renders [--only s04]   the parts' float soundtracks in renders/
    python tools/check_mix.py --film [build/Flatland.mp4]

**Per scene.** The scene is rendered without a video (`Scene().render()` with no path: frames
are counted, not drawn), which gives its `Film`: the full mix (`film.soundtrack()`) and the voice
stem, mixed by ManimGX's own mixer from the clips that speak
(`manimgx.audio.sound.mix([c for c in film.clips if c.sound.speaks], duration)`), with the reverb
tails the scenes split from their lines (`voice_tail`, docs/rulings.md 23b). The music stem
is the mix minus the voice stem, which equals ManimGX's mix of the other clips (sound.md § 7.5)
and also keeps any ducking those clips get from the speech. Reported: the integrated loudness of
each stem and of the mix, the mix's true peak, its maximum momentary and short-term loudness,
and the music-to-voice ratio inside lines: for each speech clip, the median over the 400 ms
blocks (every 100 ms) that lie inside its words (from the first word's start to the last word's
end: a voice with reverb, as the Sphere's, rings on past its words), trimmed by 0.3 s at each
end, of the voice's loudness minus the music's; a line too short for a block after the trim
("Two.") is measured on the one block nearest its middle. It passes if

- the ratio is at least 15 LU in every line but card lines (kind "title" or "card", and every
  line of s00_front and s12b_part2_title, which the score lets sit 3 dB under the voice);
- the mix's true peak is at most 0 dBTP (before the master);
- the voice stem is at -19.75 ± 1 LUFS (a mono voice counts as dual mono, as ManimGX puts it on
  both channels).

**Per rendered part** (`--renders`): the loudness and true peak of each part's float soundtrack,
and of all of them together: the film's pre-master, and the gain the master will apply.

**The film** (`--film`): ffmpeg's `ebur128` over the finished MP4 must show -16.0 ± 0.5 LUFS and a
true peak of at most -1.0 dBTP; its loudness range (expected 4 to 8 LU) and maximum short-term
loudness (at most -10 LUFS) are reported (sound.md § 7.4).

Exit code 1 if anything fails.

A scene re-run here reads the bed carried from the part before it (film/out/carry/) but writes
its own carry into a temporary folder, so a check never changes what render_film rendered with.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import master as mastering  # noqa: E402
import render_film as rf  # noqa: E402

VOICE_TARGET, VOICE_TOLERANCE = -19.75, 1.0  # LUFS, the voice stem (sound.md § 7.5)
MIN_RATIO = 15.0  # LU: music under the voice, inside lines
MAX_MIX_PEAK = 0.0  # dBTP, before the master
TRIM = 0.3  # s cut from each end of a speech clip
CARD_SECTIONS = ("s00_front", "s12b_part2_title")
FILM_TARGET, FILM_TOLERANCE, FILM_PEAK, FILM_MAX_SHORT = -16.0, 0.5, -1.0, -10.0


@dataclass
class LineRatio:
    """The music-to-voice ratio inside one speech clip."""

    line: str  # the line's id, or "?" if its text is in no line file of the part
    text: str
    start: float
    end: float
    card: bool
    ratio: float  # LU: the median over its blocks (nan if the clip is too short)
    blocks: int


@dataclass
class MixReport:
    """One scene's mix."""

    scene: str
    file: str
    seconds: float
    voice: mastering.Loudness | None
    music: mastering.Loudness
    mix: mastering.Loudness
    lines: list[LineRatio]
    median_ratio: float
    checks: dict[str, bool] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    elapsed: float = 0.0

    @property
    def ok(self) -> bool:
        """True if every check passed."""
        return all(self.checks.values())

    def text(self) -> str:
        """A short report."""
        out = [f"{self.scene}  {self.file}  {rf._clock(self.seconds)}"]
        if self.voice is not None:
            out.append(f"  voice   {self.voice.line()}")
        out.append(f"  music   {self.music.line()}")
        out.append(f"  mix     {self.mix.line()}")
        spoken = [r for r in self.lines if not r.card and r.ratio == r.ratio]
        if spoken:
            worst = min(spoken, key=lambda r: r.ratio)
            out.append(f"  music under the voice: median {self.median_ratio:.1f} LU over "
                       f"{sum(r.blocks for r in spoken)} blocks in {len(spoken)} lines; lowest "
                       f"{worst.line} {worst.ratio:.1f} LU")
            low = [r for r in spoken if r.ratio < MIN_RATIO]
            for r in low[:12]:
                out.append(f"    {r.line:<10} {r.ratio:5.1f} LU at {r.start:7.2f} s  {r.text[:50]!r}")
            if len(low) > 12:
                out.append(f"    ... and {len(low) - 12} more")
        for name, passed in self.checks.items():
            out.append(f"  {'ok  ' if passed else 'FAIL'}  {name}")
        out += [f"  note: {n}" for n in self.notes]
        out.append(f"  {'PASS' if self.ok else 'FAIL'} ({self.elapsed:.1f} s)")
        return "\n".join(out)


def _stereo(x: np.ndarray | None, n: int) -> np.ndarray:
    if x is None:
        return np.zeros((n, 2), np.float32)
    x = np.asarray(x, np.float32)
    if x.ndim == 1:
        x = x[:, None]
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    return x[:, :2]


def stems(film) -> tuple[np.ndarray, np.ndarray, np.ndarray, list]:  # noqa: ANN001 - a manimgx Film
    """A film's full mix, its voice stem, and its music stem (everything else), stereo float32.

    Returns:
        (mix, voice, music, speech clips).
    """
    from manimgx.audio.sound import mix

    duration = Fraction(film.frame_count) / Fraction(film.fps)
    n = round(duration * mastering.RATE)
    full = _stereo(film.soundtrack(), n)
    speaking = [c for c in film.clips if getattr(c.sound, "speaks", False)]
    # a line's reverb tail (docs/rulings.md 23b) is voice too, but it is no line of its own
    tails = [c for c in film.clips if getattr(c.sound, "voice_tail", False)]
    voiced = speaking + tails
    voice = _stereo(mix(voiced, duration) if voiced else None, n)
    return full, voice, full - voice, speaking


def music_to_voice(voice: np.ndarray, music: np.ndarray,
                   spans: list[tuple[float, float]], trim: float = TRIM) -> list[tuple[float, int]]:
    """The median music-to-voice ratio inside each span (sound.md § 7.5).

    Args:
        voice: The voice stem (n, 2).
        music: The music stem (n, 2).
        spans: (start, end) of each speech clip, seconds.
        trim: Seconds cut from each end.

    Returns:
        For each span, (median of voice minus music loudness over its 400 ms blocks in LU, the
        number of blocks); (nan, 0) if no block fits.
    """
    meters = []
    for stem in (voice, music):
        meter = mastering.Meter()
        meter.feed(stem)
        meters.append(mastering.windows(meter.sub_blocks(), 4))
    loud_v = -0.691 + 10 * np.log10(np.maximum(meters[0], mastering.FLOOR))
    loud_m = -0.691 + 10 * np.log10(np.maximum(meters[1], mastering.FLOOR))
    starts = np.arange(len(loud_v)) * 0.1
    out = []
    for a, b in spans:
        inside = (starts >= a + trim - 1e-9) & (starts + 0.4 <= b - trim + 1e-9)
        if not inside.any() and len(starts) and b - a > 0.05:  # a short line: its middle block
            k = int(np.argmin(np.abs(starts + 0.2 - (a + b) / 2)))
            inside = np.zeros(len(starts), bool)
            inside[k] = True
        if not inside.any():
            out.append((float("nan"), 0))
            continue
        out.append((float(np.median(loud_v[inside] - loud_m[inside])), int(inside.sum())))
    return out


def _card_texts(part: rf.Part | None) -> tuple[dict[str, str], set[str]]:
    """The part's lines by text, and the texts of its card lines."""
    if part is None or not part.section:
        return {}, set()
    from flatland import lines

    section = lines.load(part.section)
    by_text = {line.text: line.id for line in section.lines.values()}
    cards = {line.text for line in section.lines.values()
             if line.kind in ("title", "card") or part.section in CARD_SECTIONS}
    return by_text, cards


def check_film_object(film, *, scene: str, file: str, part: rf.Part | None = None,  # noqa: ANN001
                      elapsed: float = 0.0) -> MixReport:
    """Check the mix of a rendered `Film` (see the module's docstring).

    Args:
        film: The `manimgx` Film returned by `Scene().render()`.
        scene: The scene's name, for the report.
        file: The scene file, for the report.
        part: The part (for its line ids and card lines), if known.
        elapsed: Time already spent, for the report.

    Returns:
        A `MixReport`.
    """
    t0 = time.perf_counter()
    full, voice, music, speaking = stems(film)
    by_text, cards = _card_texts(part)
    spans, words_spans = [], []
    for clip in speaking:
        a = float(clip.start)
        b = a + float(clip.sound.duration)
        if clip.end is not None:
            b = min(b, float(clip.end))
        spans.append((a, b))
        words = list(getattr(clip.sound, "words", ()) or ())
        if words:  # the words themselves, not a reverb tail after them
            words_spans.append((max(a, a + float(words[0].start)), min(b, a + float(words[-1].end))))
        else:
            words_spans.append((a, b))
    ratios = music_to_voice(voice, music, words_spans) if spans else []
    rows = []
    for clip, (a, b), (ratio, blocks) in zip(speaking, spans, ratios, strict=True):
        text = getattr(clip.sound, "text", "")
        rows.append(LineRatio(by_text.get(text, "?"), text, a, b, text in cards, ratio, blocks))
    has_voice = bool(speaking)
    report = MixReport(
        scene=scene, file=file, seconds=len(full) / mastering.RATE,
        voice=mastering.measure(voice, true_peak=False) if has_voice else None,
        music=mastering.measure(music, true_peak=False),
        mix=mastering.measure(full, floor=-12.0),
        lines=rows, median_ratio=float("nan"))
    spoken = [r for r in rows if not r.card and r.blocks]
    if spoken:
        report.median_ratio = float(np.median([r.ratio for r in spoken]))
        report.checks[f"music at least {MIN_RATIO:.0f} LU under the voice in every line"] = all(
            r.ratio >= MIN_RATIO for r in spoken)
    tp = report.mix.true_peak if report.mix.true_peak is not None else 0.0
    report.checks[f"mix true peak ≤ {MAX_MIX_PEAK:.0f} dBTP"] = tp <= MAX_MIX_PEAK
    if has_voice and report.voice is not None:
        report.checks[f"voice stem at {VOICE_TARGET} ± {VOICE_TOLERANCE:.0f} LUFS"] = (
            abs(report.voice.integrated - VOICE_TARGET) <= VOICE_TOLERANCE)
    unknown = sum(1 for r in rows if r.line == "?")
    if part is not None and part.section and unknown:
        report.notes.append(f"{unknown} speech clip(s) say text found in no line of {part.section}")
    too_short = sum(1 for r in rows if not r.blocks)
    if too_short:
        report.notes.append(f"{too_short} speech clip(s) too short for a 400 ms block after trimming")
    report.elapsed = elapsed + time.perf_counter() - t0
    return report


def check_scene(part: rf.Part, *, fps: int = 30) -> MixReport:
    """Re-run a scene without video and check its mix.

    Args:
        part: The part (its scene file and class).
        fps: The film's frame rate.

    Returns:
        A `MixReport`.
    """
    import manimgx as m

    import shutil
    import tempfile

    t0 = time.perf_counter()
    module = rf.load_scene(part.file)
    from flatland import music

    scratch = Path(tempfile.mkdtemp(prefix="flmix"))  # the carries it reads, not the ones it writes
    if rf.CARRY_DIR.is_dir():
        for f in rf.CARRY_DIR.glob("*.json"):
            shutil.copy2(f, scratch / f.name)
    music.CARRY_DIR = scratch
    cls = getattr(module, part.scene)
    m.config.frame_rate = fps
    if m.config.simulation_rate % fps:
        m.config.simulation_rate = fps
    film = cls().render()  # no video: frames are counted, not drawn
    return check_film_object(film, scene=part.scene, file=rf._rel(part.file), part=part,
                             elapsed=time.perf_counter() - t0)


def find_part(name: str, parts: list[rf.Part]) -> rf.Part:
    """The part whose scene (or output stem) is `name`, any case."""
    for part in parts:
        if name.lower() in (part.scene.lower(), part.stem.lower()):
            return part
    raise KeyError(f"no part {name!r} in the playlist; known: "
                   f"{', '.join(p.scene for p in parts) or 'none (no line file has parts yet)'}")


@dataclass
class FilmReport:
    """The finished film, as ffmpeg's `ebur128` measures it."""

    path: str
    loudness: mastering.Ebur128
    checks: dict[str, bool]

    @property
    def ok(self) -> bool:
        """True if every check passed."""
        return all(self.checks.values())

    def text(self) -> str:
        """A short report."""
        return "\n".join([f"{self.path}", f"  {self.loudness.line()}",
                          f"  loudness range {self.loudness.range:.1f} LU (expected 4 to 8)",
                          *[f"  {'ok  ' if v else 'FAIL'}  {k}" for k, v in self.checks.items()],
                          f"  {'PASS' if self.ok else 'FAIL'}"])


def check_film(path: Path) -> FilmReport:
    """Check the finished film with ffmpeg's `ebur128` (sound.md § 7.4, § 7.5)."""
    loud = mastering.ebur128(path)
    checks = {
        f"integrated {FILM_TARGET} ± {FILM_TOLERANCE} LUFS": abs(loud.integrated - FILM_TARGET) <= FILM_TOLERANCE,
        f"true peak ≤ {FILM_PEAK} dBTP": loud.true_peak <= FILM_PEAK,
        f"maximum short-term ≤ {FILM_MAX_SHORT:.0f} LUFS": loud.max_short_term <= FILM_MAX_SHORT,
    }
    return FilmReport(str(path), loud, checks)


def check_renders(parts: list[rf.Part], folder: Path = rf.RENDERS) -> tuple[list[str], float]:
    """The loudness of each part's float soundtrack, and of all of them together.

    Returns:
        The report's lines and the combined integrated loudness (LUFS).
    """
    import soundfile as sf

    lines, powers = [], []
    for part in parts:
        wav = part.outputs(folder).wav
        if not wav.is_file():
            lines.append(f"{part.stem:<16} no soundtrack")
            continue
        data, _ = sf.read(str(wav), dtype="float32", always_2d=True)
        meter = mastering.Meter()
        meter.feed(data)
        result = meter.result(mastering.peak_db(data, -12.0), -12.0)
        powers.append(meter.sub_blocks())
        lines.append(f"{part.stem:<16} {result.line()}")
    combined = (mastering.gated_loudness(mastering.windows(np.concatenate(powers), 4))
                if powers else -200.0)
    lines.append(f"{'all parts':<16} I {combined:.2f} LUFS: the master's gain will be about "
                 f"{FILM_TARGET - combined:+.2f} dB")
    return lines, combined


def main(argv: list[str]) -> int:
    """The command line (see the module's docstring)."""
    parser = argparse.ArgumentParser(description="Check the mix of scenes, renders or the film.")
    parser.add_argument("scenes", nargs="*", help="scene names (S04A ...), or with --file one scene")
    parser.add_argument("--file", type=Path, help="a scene file outside the playlist")
    parser.add_argument("--renders", action="store_true", help="the parts' soundtracks in renders/")
    parser.add_argument("--only", help="with --renders: sections or parts")
    parser.add_argument("--folder", type=Path, default=rf.RENDERS, help="the renders (renders/)")
    parser.add_argument("--film", nargs="?", const=str(rf.ROOT / "build" / "Flatland.mp4"),
                        help="the finished film (default build/Flatland.mp4)")
    parser.add_argument("--json", type=Path, help="also write the reports as JSON here")
    parser.add_argument("--section", help="with --file: the line file naming its parts")
    parser.add_argument("--lines", type=Path, help="the line files' folder (default film/lines)")
    args = parser.parse_args(argv)
    rf.use_lines(args.lines)
    file_parts = rf.file_parts(args.file, args.section) if args.file and args.section else None
    ok, dump = True, []
    if args.film:
        report = check_film(Path(args.film))
        print(report.text())
        ok &= report.ok
        dump.append(asdict(report))
    if args.renders:
        parts = rf.select(file_parts if file_parts is not None else rf.playlist(), args.only)
        lines, combined = check_renders(parts, args.folder)
        print("\n".join(lines))
        dump.append({"renders": lines, "integrated": combined})
    if args.file:
        for scene in args.scenes:
            part = (find_part(scene, file_parts) if file_parts is not None
                    else rf.Part(0, "", scene, args.file.resolve()))
            report = check_scene(part)
            print(report.text())
            ok &= report.ok
            dump.append(asdict(report))
    elif args.scenes:
        parts = rf.playlist()
        for scene in args.scenes:
            report = check_scene(find_part(scene, parts))
            print(report.text())
            ok &= report.ok
            dump.append(asdict(report))
    if not (args.film or args.renders or args.scenes):
        parser.print_help()
        return 2
    if args.json:
        args.json.write_text(json.dumps(dump, indent=1, default=str, ensure_ascii=False) + "\n",
                             encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
