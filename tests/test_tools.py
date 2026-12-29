"""Tests of the production tools: render_film, join_film, master, check_mix, and draft.

    python tests/test_tools.py              (FLATLAND_TOOLS_WORK sets the work folder)

Everything runs on three short synthetic scenes written into a work folder (by default
`<temp>/flatland_tools_test`), never on the film's scenes, and nothing is written into the
project. The scenes speak lines in the film's voices (`flatland.cast`), play a music-like bed
(a synthesized D-minor waltz), add a subcaption, and carry sync marks: a one-frame white flash
and a 20 ms 3 kHz click at the same instant, half a second after their start and half a second
before their end. A fourth scene raises, to show that a failed part stops nothing.

What is proven, with asserts:
- render_film: the playlist from line files, --only, the order and the dependency of a part on
  the part before it in its section (with a stub renderer, two at a time), one process per part,
  outputs (MP4, 32-bit float stereo WAV of exactly frame_count / fps * 48000 samples, SRT, JSON),
  skipping what is up to date and re-rendering what changed, a failure that stops nothing, and a
  render that counts frames without drawing them (`Scene().render()` with no path);
- master: the meter against ffmpeg's ebur128, true peak on a known intersample peak, the
  limiter's ceiling, and chunked processing equal to processing at once;
- join_film: no drift (each flash and its click in the joined film, at the place the part put
  them, to the frame), captions shifted by the exact frame-count offsets, chapters, and the
  loudness targets of docs/sound.md § 7.4 (master -16.0 ± 0.3 LUFS; the MP4 -16.0 ± 0.5 LUFS and
  a true peak of at most -1.0 dBTP by ffmpeg), after the retiming of tools/retime_film.py, whose
  own checks (every packet at its time, the sound, chapters, and captions as joined) must pass;
- check_mix: stems and the music-to-voice ratio of a scene re-run without video;
- draft: a draft render, `manimgx inspect` storyboards, and one PNG per line.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(1, str(ROOT))

import check_mix  # noqa: E402
import draft as drafting  # noqa: E402
import join_film  # noqa: E402
import master as ms  # noqa: E402
import render_film as rf  # noqa: E402

WORK = Path(os.environ.get("FLATLAND_TOOLS_WORK") or Path(tempfile.gettempdir()) / "flatland_tools_test")
SETTINGS = rf.Settings(640, 360, 30, "ultrafast", 23.0)  # small and fast; the join is the same
RESULTS: list[tuple[str, bool, str]] = []

LINES = {
    "t91": {
        "section": "t91", "title": "Of Joins", "unspoken": [],
        "parts": [{"scene": "T91", "first": "t91.000", "last": "t91.001"}],
        "lines": [
            {"id": "t91.000", "speaker": "narrator", "kind": "title", "para": 0, "pause": 0.6,
             "text": "Section ninety-one. Of Joins."},
            {"id": "t91.001", "speaker": "narrator", "kind": "line", "para": 1, "pause": 0.45,
             "text": "I call our world Flatland, not because we call it so."},
        ],
    },
    "t92": {
        "section": "t92", "title": "Of Captions", "unspoken": [],
        "parts": [{"scene": "T92A", "first": "t92.000", "last": "t92.001"},
                  {"scene": "T92B", "first": "t92.002", "last": "t92.002"}],
        "lines": [
            {"id": "t92.000", "speaker": "narrator", "kind": "title", "para": 0, "pause": 0.6,
             "text": "Section ninety-two. Of Captions."},
            {"id": "t92.001", "speaker": "sphere", "kind": "line", "para": 1, "pause": 2.0,
             "text": "I am not a plane Figure, but a Solid."},
            {"id": "t92.002", "speaker": "narrator", "kind": "line", "para": 2, "pause": 1.0,
             "text": "My Lord, your own words have overcome me."},
        ],
    },
}

MARKS_PY = '''"""Synthetic scenes for tests/test_tools.py: the film's voices, a music-like bed, captions,
and sync marks (a one-frame white flash with a 20 ms 3 kHz click at the same instant)."""
from pathlib import Path

import numpy as np
import manimgx as m

import flatland.lines as fl
from flatland import cast

HERE = Path(__file__).resolve().parent
fl.LINES_DIR = HERE / "lines"
fl.load.cache_clear()
m.config.frame_rate = 30
m.config.simulation_rate = 30
m.config.background_color = m.ManimColor("#0D0C0B")
EDGE = m.ManimColor("#F2E8D5")


class Marked(m.Scene):
    section = ""
    bed = -18.0  # dB of gain on the -20 LUFS music file; None: no music (a mono soundtrack)
    sides = 4

    def mark(self) -> None:
        white = m.Rectangle(width=30, height=20, fill_color=m.WHITE, fill_opacity=1,
                            stroke_width=0)
        self.add_sound(m.Sound.of(lambda t: 0.5 * np.sin(2 * np.pi * 3000 * t), 0.02))
        self.add(white)
        self.wait(1 / m.config.frame_rate)
        self.remove(white)

    def construct(self) -> None:
        shape = m.RegularPolygon(n=self.sides, color=EDGE, stroke_width=4).scale(1.6)
        label = m.Text(type(self).__name__, font_size=40, color=EDGE).to_edge(m.UP)
        self.add(shape, label)
        if self.bed is not None:
            self.add_sound(m.Sound(HERE / "music.wav").gain(self.bed).fade_in(0.5).loop())
        self.wait(0.5)
        self.mark()
        for line in fl.load(self.section).part(type(self).__name__):
            self.say(line.text, shape.animate.rotate(m.PI / 4), voice=cast.voice(line.speaker))
            self.wait(line.pause)
        self.mark()
        self.wait(0.5)
'''

T91_PY = '''from marks import Marked


class T91(Marked):
    section = "t91"
'''

T92_PY = '''from marks import Marked


class T92A(Marked):
    section = "t92"
    sides = 5

    def construct(self) -> None:
        self.add_subcaption("(a subcaption)", duration=1.0, offset=0.2)
        super().construct()


class T92B(Marked):
    section = "t92"
    sides = 6
    bed = None
'''

T93_PY = '''import manimgx as m


class T93(m.Scene):
    def construct(self) -> None:
        self.wait(0.2)
        raise RuntimeError("this scene fails on purpose")
'''

T95_PY = '''"""A TiltScene for tools/flat_check.py: flat text, then a tilt; it notes how it was built."""
from pathlib import Path

import manimgx as m

from flatland import style as st
from flatland.scene import TiltScene

HERE = Path(__file__).resolve().parent
m.config.frame_rate = 30
m.config.simulation_rate = 30


class T95(TiltScene):
    start_width = st.ROOM

    def construct(self) -> None:
        (HERE / "t95_mode.txt").write_text("3d" if self.three_d else "flat", encoding="utf-8")
        label = st.text("A label the layout check reads", 40, color=st.EDGE).shift(1.5 * m.UP)
        self.add(label)
        self.beat(0.5)
        self.play(self.tilt(40 * m.DEGREES, run_time=0.5))
        self.beat(0.3)
'''


# ── helpers ───────────────────────────────────────────────────────────────────────────────


def check(name: str):  # noqa: ANN201 - a decorator
    """Run a test function, record its result, and go on after a failure."""
    def wrap(fn):  # noqa: ANN001, ANN202
        t0 = time.perf_counter()
        try:
            note = fn() or ""
            RESULTS.append((name, True, f"{note} ({time.perf_counter() - t0:.1f} s)"))
            print(f"ok    {name}: {note} ({time.perf_counter() - t0:.1f} s)", flush=True)
        except Exception as error:  # report and continue
            traceback.print_exc()
            RESULTS.append((name, False, f"{type(error).__name__}: {error}"))
            print(f"FAIL  {name}: {type(error).__name__}: {error}", flush=True)
        return fn
    return wrap


def music_wav(path: Path, seconds: float = 8.0) -> None:
    """A music-like stereo bed: a plucked D-minor waltz over a soft pad, at -20 LUFS."""
    import soundfile as sf

    rate, n = 48_000, round(seconds * 48_000)
    t = np.arange(n) / rate
    out = np.zeros((n, 2))
    beat = 60 / 96
    melody = [62, 65, 69, 67, 65, 64, 62, 61, 62, 69, 74, 72, 70, 69]  # D4 F4 A4 G4 ...
    for k, note in enumerate(melody):
        start = k * beat
        if start >= seconds:
            break
        f = 440 * 2 ** ((note - 69) / 12)
        tt = t[t >= start] - start
        tone = sum(a * np.sin(2 * np.pi * f * h * tt) for h, a in ((1, 1.0), (2, 0.35), (3, 0.12)))
        tone = tone * np.exp(-tt / 0.6) * np.minimum(1, tt / 0.004)
        pan = 0.3 * np.sin(k)
        out[t >= start, 0] += tone * np.cos((pan + 1) * np.pi / 4)
        out[t >= start, 1] += tone * np.sin((pan + 1) * np.pi / 4)
    pad = sum(np.sin(2 * np.pi * 440 * 2 ** ((p - 69) / 12) * t) for p in (50, 57))  # D3, A3
    out += 0.25 * pad[:, None] * (0.6 + 0.4 * np.sin(2 * np.pi * t / seconds))[:, None]
    fade = np.minimum(1, np.minimum(t, seconds - t) / 0.05)[:, None]
    out *= fade
    out *= 10 ** ((-20 - ms.measure(out, true_peak=False).integrated) / 20)
    sf.write(str(path), out.astype(np.float32), rate, subtype="FLOAT")


def setup_work() -> list[rf.Part]:
    """Write the synthetic scenes, line files, and music into the work folder."""
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "lines").mkdir(exist_ok=True)
    for stem, data in LINES.items():
        (WORK / "lines" / f"{stem}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    for name, text in (("marks.py", MARKS_PY), ("t91.py", T91_PY), ("t92.py", T92_PY),
                       ("t93.py", T93_PY), ("t95.py", T95_PY)):
        path = WORK / name
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
    if not (WORK / "music.wav").exists():
        music_wav(WORK / "music.wav")
    for folder in ("renders", "drafts", "build"):
        shutil.rmtree(WORK / folder, ignore_errors=True)
    from flatland import lines

    lines.LINES_DIR = WORK / "lines"  # this process reads the test's line files
    lines.load.cache_clear()
    # The synthetic scenes' shared inputs are their helper module and their music, as the film's
    # are the flatland package, music/, and sfx/ (which other builders edit while this runs).
    rf.shared_inputs = lambda root=None: [WORK / "marks.py", WORK / "music.wav"]
    return rf.playlist(("t91", "t92"), credits=False, film=WORK)


FF = ms.ffmpeg()


def flashes(path: Path) -> list[float]:
    """Times of the mostly white frames (each decoded frame once)."""
    log = subprocess.run([FF, "-hide_banner", "-i", str(path), "-map", "0:v", "-fps_mode",
                          "passthrough", "-vf", "showinfo", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    out = []
    for line in log.splitlines():
        found = re.search(r"pts_time:\s*([-\d.]+).*?mean:\[\s*(\d+)", line)
        if found and float(found.group(2)) > 200:
            out.append(float(found.group(1)))
    return out


def decoded(path: Path) -> np.ndarray:
    """A file's sound decoded by ffmpeg, mono float32 at 48 kHz."""
    raw = subprocess.run([FF, "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "f32le",
                          "-ac", "1", "-ar", "48000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def clicks(x: np.ndarray, rate: int = 48_000) -> list[float]:
    """Onsets of the 3 kHz bursts: band-pass, envelope, rising crossings of half the peak."""
    n = 1 << (len(x) - 1).bit_length()
    spec = np.fft.rfft(x, n)
    f = np.fft.rfftfreq(n, 1 / rate)
    spec[(f < 2700) | (f > 3300)] = 0
    env = np.abs(np.fft.irfft(spec, n)[: len(x)])
    hop = 48
    k = len(env) // hop
    frames = env[: k * hop].reshape(k, hop).max(axis=1)
    level = 0.5 * frames.max()
    out, last = [], -10_000
    for i in np.flatnonzero(frames > level):
        if i - last > 200:
            seg = env[max(0, i * hop - hop) : (i + 1) * hop]
            out.append((max(0, i * hop - hop) + int(np.argmax(seg > level))) / rate)
        last = i
    return out


# ── the tests ─────────────────────────────────────────────────────────────────────────────


def main() -> int:
    t_all = time.perf_counter()
    print(f"work folder: {WORK}", flush=True)
    parts = setup_work()
    renders, drafts, build = WORK / "renders", WORK / "drafts", WORK / "build"
    failing = rf.Part(len(parts), "", "T93", WORK / "t93.py")
    state: dict = {}

    @check("playlist: parts from the line files, in order; --only")
    def _() -> str:
        assert [p.stem for p in parts] == ["t91-T91", "t92-T92A", "t92-T92B"], parts
        assert [p.index for p in parts] == [0, 1, 2]
        assert rf.select(parts, "t92") == parts[1:]
        assert rf.select(parts, "T92B,t91") == [parts[0], parts[2]]
        assert rf.select(parts, "t9?") == parts
        try:
            rf.select(parts, "s04")
            raise AssertionError("an unknown --only pattern was accepted")
        except ValueError:
            pass
        assert rf.previous_in_section(parts[2], parts) == parts[1]
        assert rf.previous_in_section(parts[1], parts) is None
        from flatland import lines

        test_lines, lines.LINES_DIR = lines.LINES_DIR, ROOT / "film" / "lines"
        try:  # the real film: whatever has parts now
            film_parts = rf.playlist(warn=lambda w: None)
        finally:
            lines.LINES_DIR = test_lines
            lines.load.cache_clear()
        assert film_parts[-1].scene == "Credits" and film_parts[-1].file.name == "credits.py"
        assert len({p.stem for p in film_parts}) == len(film_parts), "two parts share outputs"
        assert rf.scene_file("s00_front").name == "s00.py"
        assert rf.scene_file("s12b_part2_title").name == "s12b.py"
        return f"{len(parts)} test parts; the film's playlist has {len(film_parts)} entries now"

    @check("settings: validated as ManimGX needs them")
    def _() -> str:
        assert rf.Settings.parse("1920x1080", 30, "medium", 16) == rf.Settings()
        for bad in (lambda: rf.Settings(641, 360), lambda: rf.Settings(fps=7),
                    lambda: rf.Settings(preset="quick"), lambda: rf.Settings(crf=0.5)):
            try:
                bad()
                raise AssertionError("bad settings accepted")
            except ValueError:
                pass
        return "even sizes, frame rates dividing 48 kHz, presets, CRF 1 to 51"

    @check("scheduler: two at a time, a part waits for the part before it in its section")
    def _() -> str:
        events: list[tuple[str, str, float]] = []
        stub_parts = parts + [rf.Part(3, "t94", "T94", WORK / "t94.py")]

        def stub(part: rf.Part, reason: str) -> rf.Outcome:
            events.append(("start", part.scene, time.perf_counter()))
            time.sleep(0.3 if part.scene != "T92A" else 0.6)
            events.append(("end", part.scene, time.perf_counter()))
            return rf.Outcome(part, "rendered", reason, 0.3, record={"video_seconds": 1.0,
                                                                     "render_seconds": 0.3})

        out = rf.render_parts(stub_parts, SETTINGS, folder=WORK / "stub", jobs=2, force=True,
                              prevoice_lines=False, runner=stub, echo=lambda s: None)
        assert [o.status for o in out] == ["rendered"] * 4
        when = {(kind, scene): t for kind, scene, t in events}
        assert when[("start", "T92B")] >= when[("end", "T92A")], "T92B started before T92A ended"
        overlap = when[("start", "T92A")] < when[("end", "T91")]
        assert overlap, "two parts of different sections did not run at once"
        shutil.rmtree(WORK / "stub", ignore_errors=True)
        return "T92B started after T92A ended; T91 and T92A overlapped"

    @check("render_film: one process per part; a failure stops nothing")
    def _() -> str:
        out = rf.render_parts(parts + [failing], SETTINGS, folder=renders, jobs=1,
                              echo=lambda s: print("   ", s, flush=True))
        status = {o.part.scene: o.status for o in out}
        assert status == {"T91": "rendered", "T92A": "rendered", "T92B": "rendered",
                          "T93": "failed"}, status
        failed = next(o for o in out if o.part.scene == "T93")
        assert "fails on purpose" in failed.message, failed.message
        state["records"] = {o.part.scene: o.record for o in out if o.status == "rendered"}
        log = (renders / rf.LOG_NAME).read_text(encoding="utf-8")
        assert "x real time" in log and "FAILED" in log
        fps_list = [r["fps_rendered"] for r in state["records"].values()]
        return f"3 rendered, 1 failed as planned; {min(fps_list):.0f} to {max(fps_list):.0f} fps at 640x360"

    @check("render_film: outputs (MP4, float WAV of exact length, SRT, JSON)")
    def _() -> str:
        import soundfile as sf

        lines = []
        for part in parts:
            out = part.outputs(renders)
            info = rf.mp4_info(out.mp4)
            record = json.loads(out.json.read_text(encoding="utf-8"))
            assert (info.width, info.height, info.fps) == (640, 360, 30), info
            assert record["frame_count"] == info.frames
            wav = sf.info(str(out.wav))
            assert wav.subtype == "FLOAT" and wav.channels == 2 and wav.samplerate == 48_000, wav
            assert wav.frames == info.frames * 1600 == record["samples"], (wav.frames, info.frames)
            data, _ = sf.read(str(out.wav), dtype="float32")
            if part.scene == "T92B":  # voice and clicks only: mono, put on both channels
                assert np.array_equal(data[:, 0], data[:, 1])
            assert record["speech"] and record["speech"][0]["start"] > 0.5
            # each line's play end (draft's line frames: when its animations have landed)
            assert all(s["play_end"] >= s["end"] - 1e-6 for s in record["speech"]), record["speech"]
            assert record["tails"] == [], "no FlatScene here: no split tails"
            srt = join_film.read_srt(out.srt)
            assert srt, f"{out.srt} has no captions"
            if part.scene == "T92A":
                assert any(c.text == "(a subcaption)" for c in srt)
            lines.append(f"{part.scene} {info.frames} frames")
        return ", ".join(lines)

    @check("render_film: skips what is up to date, renders what changed")
    def _() -> str:
        for part in parts:
            assert rf.stale(part, SETTINGS, renders, parts) is None, (part, rf.stale(part, SETTINGS, renders, parts))
        assert rf.stale(parts[0], rf.Settings(640, 360, 30, "medium", 23.0), renders, parts) == \
            "rendered at other settings"
        future = time.time() + 2
        os.utime(WORK / "t91.py", (future, future))
        assert "t91.py changed" in (rf.stale(parts[0], SETTINGS, renders, parts) or "")
        time.sleep(2.1)
        out = rf.render_parts(parts, SETTINGS, folder=renders, jobs=1, echo=lambda s: None)
        status = [o.status for o in out]
        assert status == ["rendered", "skipped", "skipped"], status
        assert all(rf.stale(p, SETTINGS, renders, parts) is None for p in parts)
        wav = parts[2].outputs(renders).wav
        moved = wav.with_suffix(".bak")
        wav.rename(moved)
        assert rf.stale(parts[2], SETTINGS, renders, parts) == "no wav"
        moved.rename(wav)
        state["records"]["T91"] = out[0].record
        return "after touching t91.py only T91 rendered again; a missing WAV makes a part stale"

    @check("render_film: Scene().render() with no path counts frames without drawing")
    def _() -> str:
        import manimgx as m

        module = rf.load_scene(WORK / "t91.py")
        m.config.frame_rate = 30
        t0 = time.perf_counter()
        film = module.T91().render()
        seconds = time.perf_counter() - t0
        assert film.frame_count == state["records"]["T91"]["frame_count"], film.frame_count
        assert film.export is None
        return f"{film.frame_count} frames counted in {seconds:.2f} s"

    @check("master: meter agrees with ffmpeg ebur128; true peak; limiter ceiling")
    def _() -> str:
        import soundfile as sf

        rng = np.random.default_rng(1884)
        n = 48_000 * 20
        t = np.arange(n) / 48_000
        x = np.stack([0.1 * np.sin(2 * np.pi * 440 * t), 0.08 * np.sin(2 * np.pi * 660 * t)], 1)
        x += 0.05 * rng.standard_normal((n, 2)) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 5))[:, None]
        path = WORK / "meter.wav"
        sf.write(str(path), x.astype(np.float32), 48_000, subtype="FLOAT")
        mine, theirs = ms.measure(x), ms.ebur128(path)
        assert abs(mine.integrated - theirs.integrated) <= 0.06, (mine.integrated, theirs.integrated)
        assert abs(mine.range - theirs.range) <= 0.3, (mine.range, theirs.range)
        assert abs(ms.measure_file(path).integrated - mine.integrated) < 1e-6
        # a quarter-rate sine at 45 degrees: samples at 0.707 of its true peak
        k = np.arange(48_000)
        s = 0.9 * np.sin(2 * np.pi * k / 4 + np.pi / 4)
        tp = float(20 * np.log10(ms.tp_envelope(s)[1000:-1000].max()))
        assert abs(tp - 20 * np.log10(0.9)) < 0.01, tp
        assert abs(20 * np.log10(np.abs(s).max()) - 20 * np.log10(0.9 * np.sqrt(0.5))) < 1e-9
        loud = np.stack([s, 0.5 * s], 1) * 1.4
        limited = ms.limit(loud, -1.5)
        out_tp = float(20 * np.log10(ms.tp_envelope(limited)[1000:-1000].max()))
        assert -1.53 <= out_tp <= -1.49, out_tp
        quiet = loud.copy()
        quiet[:20_000] *= 0.05
        assert np.allclose(ms.limit(quiet, -1.5)[:19_000], quiet[:19_000])
        path.unlink()
        return (f"I {mine.integrated:.2f} vs ffmpeg {theirs.integrated:.1f} LUFS; quarter-rate "
                f"peak {tp:.3f} dBTP (samples -3.93 dB); limited to {out_tp:.3f} dBTP")

    @check("master: chunked equals at once; -16 LUFS reached with a loud passage")
    def _() -> str:
        import soundfile as sf

        rng = np.random.default_rng(7)
        n = 48_000 * 130
        t = np.arange(n) / 48_000
        bursts = (np.sin(2 * np.pi * 2.7 * t) ** 2) * (rng.random(n // 4800 + 1).repeat(4800)[:n] > 0.3)
        voice = np.convolve(rng.standard_normal(n), np.hanning(9) / 4, "same") * bursts
        x = np.stack([voice, voice], 1) * 0.12 + 0.02 * np.stack([np.sin(2 * np.pi * 220 * t)] * 2, 1)
        x[48_000 * 61 : 48_000 * 62] *= 5.0  # a loud second across a chunk edge
        src, a, b = WORK / "pre.wav", WORK / "a.wav", WORK / "b.wav"
        sf.write(str(src), x.astype(np.float32), 48_000, subtype="FLOAT")
        ra = ms.master(src, a, log=lambda s: None)
        rb = ms.master(src, b, seconds=1000.0, log=lambda s: None)
        ya, _ = sf.read(str(a))
        yb, _ = sf.read(str(b))
        assert sf.info(str(a)).subtype == "PCM_24"
        diff = np.abs(ya - yb).max() * 2**23
        assert diff <= 2, f"chunked and whole differ by {diff:.1f} LSB"
        assert abs(ra.after.integrated + 16.0) <= 0.3, ra.after.integrated
        assert ra.after.true_peak <= -1.45, ra.after.true_peak
        check_tp = float(20 * np.log10(ms.tp_envelope(ya).max()))
        assert check_tp <= -1.45, check_tp
        for p in (src, a, b):
            p.unlink()
        return (f"{diff:.0f} LSB apart; I {ra.after.integrated:.2f} LUFS, true peak "
                f"{check_tp:.2f} dBTP, gain {ra.gain:+.2f} dB in {ra.passes} pass(es), limiter on "
                f"{100 * ra.limited_share:.2f} % (max {ra.max_reduction:.1f} dB)")

    @check("join_film: captions reflowed (5/6 s at least, two lines of 42, within a spoken line)")
    def _() -> str:
        F, C = Fraction, join_film.Cue
        compound = "Something-which-you-do-not-as-yet-know-a-name-for-but-which-we-call-a-Cube"
        cues = [C(F(0), F(2), "Even if I were a baby, I could not be so"),
                C(F(2), F(3), "absurd as that."),
                C(F(31, 10), F(41, 10), "How silly it is!"),
                C(F(424, 100), F(438, 100), "Ha!"),
                C(F(445, 100), F(459, 100), "ha!"),
                C(F(466, 100), F(520, 100), "ha!”"),
                C(F(669, 100), F(904, 100), "“Not at all silly,” said I, losing my"),
                C(F(10), F(1021, 100), "Pooh!"),
                C(F(11), F(13), compound),
                C(F(20), F(2015, 100), "(a subcaption)")]
        spans = [(F(0), F(52, 10)), (F(669, 100), F(904, 100)), (F(10), F(1021, 100)),
                 (F(11), F(13))]
        out = join_film.reflow(cues, spans)
        texts = [c.text for c in out]
        # the words and their order never change
        flat = "".join("".join(c.text.split()) for c in cues)
        assert "".join("".join(c.text.split()) for c in out) == flat, texts
        # the laughs join the cue before them, within their spoken line
        assert "How silly it is! Ha! ha! ha!”" in texts, texts
        assert "“Not at all silly,” said I, losing my" in texts, texts
        # a cue alone in its line is held into the pause after it, never into the next cue
        pooh = next(c for c in out if c.text == "Pooh!")
        assert pooh.end - pooh.start == join_film.MIN_CUE, pooh
        assert all(b.start - a.end >= 0 for a, b in zip(out, out[1:])), out
        held = [(a, b) for a, b in zip(out, out[1:]) if a.end - a.start < join_film.MIN_CUE]
        assert all(b.start - a.end <= join_film.CUE_GAP for a, b in held), held
        # a word longer than a line breaks after a hyphen; at most two lines of 42 characters
        long = next(c for c in out if c.text.startswith("Something"))
        assert long.text.count("\n") == 1 and long.text.split("\n")[0].endswith("-"), long.text
        assert all(len(x) <= join_film.MAX_LINE for c in out for x in c.text.split("\n")), texts
        assert all(c.text.count("\n") < join_film.MAX_LINES for c in out), texts
        # a subcaption (no spoken line) is never joined, only held
        sub = next(c for c in out if c.text == "(a subcaption)")
        assert sub.end - sub.start == join_film.MIN_CUE, sub
        # a word longer than a line with no hyphen does not fit; two lines are balanced
        assert join_film.wrap("x" * 43) is None
        two = join_film.wrap("the square and the circle walked out of the house toward the sea")
        assert two == ["the square and the circle walked", "out of the house toward the sea"], two
        return f"{len(cues)} cues -> {len(out)}: {texts[2]!r}, Pooh! held to 5/6 s, compound on two lines"

    @check("join_film: each part listed with its exact length (edit lists are whole milliseconds)")
    def _() -> str:
        F = Fraction
        # parts of the film whose lengths end 1/3 or 2/3 ms past a millisecond
        frames = [11842, 7730, 8314, 631, 4631, 12985, 10708, 5476]
        start, text = F(0), ""
        for k, n in enumerate(frames):
            text += join_film.concat_entry(WORK / f"it's v{k:03d}.mp4", start, F(n, 30))
            start += F(n, 30)
        files = re.findall(r"^file '(.*)'$", text, flags=re.M)
        assert len(files) == len(frames) and files[0].endswith("it'\\''s v000.mp4"), files
        micros = [int(a) * 1_000_000 + int(b)
                  for a, b in re.findall(r"^duration (\d+)\.(\d{6})$", text, flags=re.M)]
        assert len(micros) == len(frames), text
        # where the concat demuxer starts each part: the lengths before it, in microseconds,
        # rounded to its 1/15360 s time base (512 ticks a frame at 30 fps)
        worst, at, exact = F(0), 0, 0
        for n, us in zip(frames, micros, strict=True):
            assert round(F(at * 15360, 1_000_000)) == exact, (n, at, exact)
            worst = max(worst, abs(F(at) - F(exact * 1_000_000, 15360)))
            at += us
            exact += n * 512
        assert worst <= F(1, 2), worst
        return (f"{len(frames)} parts start on their exact ticks ({float(worst):.2f} µs at most "
                "before the demuxer's rounding)")

    @check("join_film: zero drift, captions at frame-count offsets, chapters, loudness")
    def _() -> str:
        film = build / "Flatland.mp4"
        report = join_film.join(parts, film, folder=renders, keep=True, echo=lambda s: None)
        print(report.text(), flush=True)
        assert report.ok, report.checks
        infos = [rf.mp4_info(p.outputs(renders).mp4) for p in parts]
        offsets = [Fraction(0)]
        for info in infos[:-1]:
            offsets.append(offsets[-1] + info.seconds)
        # sync: each part's marks where the part put them, and clicks on their flashes
        expected_flash, expected_click = [], []
        for part, off in zip(parts, offsets, strict=True):
            mp4 = part.outputs(renders).mp4
            expected_flash += [off + Fraction(t).limit_denominator(3000) for t in flashes(mp4)]
            expected_click += [float(off) + c for c in clicks(decoded(mp4))]
        got_flash, got_click = flashes(film), clicks(decoded(film))
        assert len(got_flash) == len(expected_flash) == 6, (got_flash, expected_flash)
        assert len(got_click) == 6, got_click
        flash_err = max(abs(g - float(e)) for g, e in zip(got_flash, expected_flash, strict=True))
        assert flash_err < 0.002, f"flashes moved by {flash_err * 1000:.1f} ms"
        drift = [c - f for c, f in zip(got_click, got_flash, strict=True)]
        assert max(abs(d) for d in drift) < 1 / 30, drift
        added = [abs((gc - gf) - (ec - float(ef))) for gc, gf, ec, ef in
                 zip(got_click, got_flash, expected_click, expected_flash, strict=True)]
        assert max(added) < 0.002, f"the join added {max(added) * 1000:.2f} ms"
        # captions: each part's cues shifted by the exact length of the parts before it, reflowed
        merged = join_film.read_srt(film.with_suffix(".srt"))
        want, spans = [], []
        for part, off in zip(parts, offsets, strict=True):
            want += join_film.read_srt(part.outputs(renders).srt, off)
            spans += join_film.speech_spans(part.outputs(renders).json, off)
        assert spans, "no speech spans in the parts' records"
        want = join_film.reflow(want, spans)
        assert [c.text for c in merged] == [c.text for c in want]
        assert all(abs(a.start - b.start) <= Fraction(1, 1000) and abs(a.end - b.end) <= Fraction(1, 1000)
                   for a, b in zip(merged, want, strict=True))
        # chapters read back from the MP4
        meta = subprocess.run([FF, "-v", "error", "-i", str(film), "-f", "ffmetadata", "-"],
                              capture_output=True, text=True, encoding="utf-8").stdout
        chapters = []
        for block in meta.split("[CHAPTER]")[1:]:
            num, den = re.search(r"TIMEBASE=(\d+)/(\d+)", block).groups()
            start = Fraction(int(re.search(r"START=(\d+)", block).group(1)) * int(num), int(den))
            chapters.append((start, re.search(r"title=(.*)", block).group(1).strip()))
        assert [abs(s - o) <= Fraction(1, 1000) for (s, _), o in zip(chapters, offsets[:2], strict=True)] \
            == [True, True], chapters
        assert [t for _, t in chapters] == ["Of Joins", "Of Captions"], chapters
        # lengths: video frames, the WAVs, the decoded AAC
        import soundfile as sf

        master_wav = build / "Flatland.master.wav"
        assert sf.info(str(master_wav)).frames == sum(i.samples for i in infos)
        aac = len(decoded(film))
        assert abs(aac - sum(i.samples for i in infos)) <= 1600, (aac, sum(i.samples for i in infos))
        loud = ms.measure_file(master_wav)
        assert abs(loud.integrated + 16.0) <= 0.3, loud.integrated
        state["film"] = film
        return (f"6 marks: flashes within {flash_err * 1000:.2f} ms of their place, clicks "
                f"{min(drift) * 1000:+.2f} to {max(drift) * 1000:+.2f} ms from their flashes "
                f"(join added at most {max(added) * 1000:.2f} ms); {len(merged)} captions; "
                f"master WAV I {loud.integrated:.2f} LUFS; MP4 {report.film['ebur128']}; "
                f"AAC {aac - sum(i.samples for i in infos):+d} samples")

    @check("join_film with B-frames (the final medium preset): drift under a frame")
    def _() -> str:
        folder = WORK / "renders_b"
        medium = rf.Settings(640, 360, 30, "medium", 16.0)
        out = rf.render_parts(parts, medium, folder=folder, jobs=1, prevoice_lines=False,
                              echo=lambda s: None)
        assert all(o.status == "rendered" for o in out), [o.line() for o in out]
        film = build / "medium.mp4"
        report = join_film.join(parts, film, folder=folder, echo=lambda s: None)
        assert report.ok, report.checks
        offsets = [Fraction(0)]
        for part in parts[:-1]:
            offsets.append(offsets[-1] + rf.mp4_info(part.outputs(folder).mp4).seconds)
        want_f, want_c = [], []
        for part, off in zip(parts, offsets, strict=True):
            mp4 = part.outputs(folder).mp4
            want_f += [float(off) + t for t in flashes(mp4)]
            want_c += [float(off) + c for c in clicks(decoded(mp4))]
        got_f, got_c = flashes(film), clicks(decoded(film))
        assert len(got_f) == len(got_c) == len(want_f) == 6, (got_f, got_c, want_f)
        moved = max(abs(g - w) for g, w in zip(got_f, want_f, strict=True))
        added = max(abs((gc - gf) - (wc - wf)) for gc, gf, wc, wf in
                    zip(got_c, got_f, want_c, want_f, strict=True))
        assert moved < 0.001 and added < 0.001, (moved, added)
        shutil.rmtree(folder, ignore_errors=True)
        return (f"flashes within {moved * 1000:.2f} ms of their place, the join added at most "
                f"{added * 1000:.2f} ms between picture and sound; parts start within "
                f"{report.film['start_error_ms']:.2f} ms of their offsets")

    @check("check_mix: stems and the music-to-voice ratio of a scene run without video")
    def _() -> str:
        report = check_mix.check_scene(parts[0])
        print(report.text(), flush=True)
        assert report.voice is not None and abs(report.voice.integrated + 19.75) <= 1.0, report.voice
        assert report.median_ratio >= 15.0, report.median_ratio
        assert report.ok, report.checks
        assert [r.line for r in report.lines] == ["t91.000", "t91.001"]
        assert report.lines[0].card and not report.lines[1].card
        # a bed 10 dB too loud fails the ratio
        voice = np.zeros((48_000 * 4, 2))
        voice[48_000:144_000] = 0.1 * np.sin(2 * np.pi * 300 * np.arange(96_000) / 48_000)[:, None]
        music = 0.03 * np.sin(2 * np.pi * 500 * np.arange(48_000 * 4) / 48_000)[:, None] * np.ones(2)
        (ratio, blocks), = check_mix.music_to_voice(voice, music, [(1.0, 3.0)])
        # 11 blocks start from 1.3 s to 2.3 s; K-weighting is flat within 0.2 dB from 300 to 500 Hz
        assert blocks == 11 and abs(ratio - 20 * np.log10(0.1 / 0.03)) < 0.3, (ratio, blocks)
        assert ratio < check_mix.MIN_RATIO  # this bed would fail the check
        film_report = check_mix.check_film(state["film"])
        assert film_report.checks[f"true peak ≤ {check_mix.FILM_PEAK} dBTP"]
        lines, combined = check_mix.check_renders(parts, renders)
        assert len(lines) == 4 and -30 < combined < -15
        return (f"voice {report.voice.integrated:.2f} LUFS, music under voice {report.median_ratio:.1f}"
                f" LU, mix true peak {report.mix.true_peak:.2f} dBTP; renders together {combined:.2f} LUFS")

    @check("flat_check: a TiltScene's layout checked through its flat preview")
    def _() -> str:
        import math

        import flat_check

        part = rf.Part(0, "", "T95", WORK / "t95.py")
        code, sheets, output = flat_check.flat_check(part, out=drafts, echo=lambda s: None)
        assert code in (0, 1), (code, output[-2000:])
        assert "layout: not checked (a 3D scene)" not in output, output[-2000:]
        assert re.search(r"layout: (no problems in \d+ sample|\d+ problem)", output), output[-2000:]
        assert sheets and sheets[0].parent == drafts / "T95-flat" and sheets[0].is_file()
        assert (WORK / "t95_mode.txt").read_text(encoding="utf-8") == "flat"
        assert not (rf.CARRY_DIR / "T95.json").exists(), "an inspection wrote a final carry"
        code3, _, out3 = drafting.inspect(part, [], math.inf, drafts / "T95-3d")
        assert "layout: not checked (a 3D scene)" in out3, out3[-1500:]
        assert (WORK / "t95_mode.txt").read_text(encoding="utf-8") == "3d"
        timed = flat_check.moments(["0.4", "end"])
        assert timed == [("t000.40", 0.4), ("end", math.inf)], timed
        return f"flat preview inspected (exit {code}, {len(sheets)} sheet(s)); 3D skips layout"

    @check("render_film: a part renders as written even with FLATLAND_FLAT set; tails recorded")
    def _() -> str:
        part = rf.Part(0, "", "T95", WORK / "t95.py")
        os.environ["FLATLAND_FLAT"] = "1"
        try:
            outcome = rf.render_part(part, SETTINGS, WORK / "renders_flat", reason="test")
        finally:
            del os.environ["FLATLAND_FLAT"]
        assert outcome.status == "rendered", outcome.message
        assert (WORK / "t95_mode.txt").read_text(encoding="utf-8") == "3d"
        record = outcome.record
        assert record["tails"] == [] and record["cut"] == [], record
        shutil.rmtree(WORK / "renders_flat", ignore_errors=True)
        return f"rendered in 3D ({record['frame_count']} frames); the record lists its tails"

    @check("draft: render, inspect, one PNG per line and frames at given times")
    def _() -> str:
        from PIL import Image

        report = drafting.draft(parts[0], out=drafts, echo=lambda s: print("   ", s, flush=True))
        assert not report.error, report.error
        names = sorted(p.name for p in report.frames)
        assert names == ["t91.000.png", "t91.001.png"], names
        assert report.storyboards and report.storyboards[0].is_file()
        assert report.inspect_code in (0, 1)
        with Image.open(report.frames[0]) as im:
            assert im.size == (960, 540), im.size
            bright = np.asarray(im.convert("L"), float).mean()
            assert 2 < bright < 100, bright
        info = rf.mp4_info(report.video)
        assert info.fps == 15 and (info.width, info.height) == (960, 540)
        timed = drafting.draft(parts[0], out=drafts, times=["1.2", "end"], run_inspect=False,
                               echo=lambda s: None)
        assert sorted(p.name for p in timed.frames) == ["end.png", "t001.20.png"]
        silent = drafting.moments({"fps": "15", "frame_count": 301, "speech": []}, parts[0], None)
        assert silent == [("t000.00", 0.0), ("t010.00", 10.0), ("end", 20.0)], silent
        return (f"{len(report.frames)} line frames, {len(report.storyboards)} storyboard sheet(s), "
                f"inspect exit {report.inspect_code}")

    passed = sum(ok for _, ok, _ in RESULTS)
    print(f"\n{passed} of {len(RESULTS)} checks passed in {time.perf_counter() - t_all:.0f} s")
    for name, ok, note in RESULTS:
        print(f"  {'ok  ' if ok else 'FAIL'}  {name}: {note}")
    if passed == len(RESULTS):
        for folder in (renders, drafts, build):  # big files; the scenes and voices stay
            shutil.rmtree(folder, ignore_errors=True)
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
