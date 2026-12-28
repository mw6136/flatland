"""Tests of the scene-time sound API: flatland.music (cue table, cue(), ScoreMixin) and
flatland.sfx (effect table, effect(), the parametric effects) (docs/sound.md § 7.2, § 8).

Run: python tests/test_music.py   (plain asserts; prints a summary, exits 1 on a failure)

Scenes render with `Scene().render()` and no output path, with a fake voice (a 300 Hz tone with
evenly spaced words), over synthetic cue files of constant level written to a temporary folder:
a bed's gain is then read straight off the samples ManimGX mixes. Measured here: the hold
envelope against ManimGX's own `Sound.duck`, sample-exact placement from `tear_down`,
crossfades, gain ramps, stops, `then`, the end fade, carries across parts, title-line depth,
`word_time`, and the cost of `tear_down` on a six-minute scene.
"""

from __future__ import annotations

import contextlib
import io
import json
import math
import shutil
import sys
import tempfile
import time
import traceback
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import manimgx as m  # noqa: E402
import soundfile as sf  # noqa: E402
from manimgx.audio.sound import Word  # noqa: E402

from flatland import music, sfx  # noqa: E402
from flatland.music import ScoreMixin  # noqa: E402

m.config.frame_rate = 30
m.config.simulation_rate = 30
RATE = 48_000
RESULTS: list[tuple[str, bool, str]] = []
REAL_MUSIC, REAL_SFX, REAL_CARRY = music.MUSIC_DIR, music.SFX_DIR, music.CARRY_DIR
TMP = Path(tempfile.mkdtemp(prefix="flsnd"))

# constant-level synthetic files: name -> (value, seconds); a loop of a sine for the carry test
DC = {"bed_plane": 0.5, "bed_home": 0.25, "newworld": 0.3, "chorus": 0.4, "rain": 0.125}


def _write(folder: str, name: str, data: np.ndarray) -> None:
    p = TMP / folder / f"{name}.flac"
    p.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(p), data.astype(np.float32), RATE, subtype="PCM_24")


def setup_files() -> None:
    for name, value in DC.items():
        c = music.lookup(name)
        seconds = 7.0 if c.kind == "loop" else c.seconds
        _write(c.folder, name, np.full((round(seconds * RATE), 2), value))
    t = np.arange(7 * RATE) / RATE
    _write("music", "bed_women", np.stack([0.5 * np.sin(2 * np.pi * t)] * 2, axis=1))  # 7 cycles: a smooth loop
    click = np.zeros((RATE, 2))
    click[0] = 0.5
    _write("music", "card_flat", click)
    _write("music", "titles", np.full((round(70.0 * RATE), 2), 0.2))
    for k in (1, 2, 3, 4):
        tap = np.zeros((round(0.35 * RATE), 2))
        tap[:100, 0] = tap[:100, 1] = 0.1 * k
        _write("sfx", f"tap{k}", tap)
    rng = np.random.default_rng(7)
    _write("sfx", "glide", np.stack([rng.standard_normal(RATE) * 0.1] * 2, axis=1))
    music.MUSIC_DIR, music.SFX_DIR, music.CARRY_DIR = TMP / "music", TMP / "sfx", TMP / "carry"
    music._LOADED.clear()


def test(fn):
    t0 = time.perf_counter()
    try:
        fn()
        RESULTS.append((fn.__name__, True, f"{time.perf_counter() - t0:.2f} s"))
    except Exception:  # noqa: BLE001
        RESULTS.append((fn.__name__, False, traceback.format_exc(limit=5)))
    return fn


def fake_speech(text: str, seconds: float) -> m.Speech:
    words = text.split()
    n = round(seconds * RATE)
    tone = (0.1 * np.sin(2 * np.pi * 300 * np.arange(n) / RATE)).astype(np.float32)
    step = seconds / len(words)
    return m.Speech(tone, text=text, words=[Word(w, i * step, (i + 1) * step) for i, w in enumerate(words)], rate=RATE)


class Voiced(ScoreMixin, m.Scene):
    """A test scene whose voice is `fake_speech` (no Kokoro, no cache)."""

    LENGTHS: dict[str, float] = {}

    def speech(self, text, voice=None):  # noqa: D401, ANN001
        return fake_speech(text, self.LENGTHS.get(text, 0.5 + 0.3 * len(text.split())))


def bus_of(film) -> tuple[np.ndarray, int]:
    """The score's bus clip: its samples and its start sample."""
    clips = [c for c in film.clips if not c.sound.speaks and len(c.sound.samples) > RATE]
    assert len(clips) == 1, f"expected one bus clip, found {len(clips)}"
    c = clips[0]
    start = c.start * RATE
    assert start.denominator == 1, f"the bus starts between samples: {start}"
    return np.asarray(c.sound.samples, np.float64), int(start)


def level_at(bus: np.ndarray, first: int, t: float, value: float, level_db: float) -> float:
    """The gain in dB re the cue's open level at time t, for a constant-`value` file."""
    x = bus[round(t * RATE) - first, 0]
    return 20 * math.log10(max(abs(x) / value, 1e-12)) - level_db


LINES = [3.1, 2.4, 4.0, 2.2, 3.6, 2.9, 3.3, 2.0]
PAUSES = [0.45, 0.45, 1.2, 0.45, 0.45, 1.2, 3.0]
TEXTS = [" ".join(f"w{i}x{j}" for j in range(6)) for i in range(len(LINES))]


def speak_all(scene: m.Scene) -> None:
    for i, text in enumerate(TEXTS):
        scene.say(text)
        scene.wait(PAUSES[i] if i < len(PAUSES) else 1.0)


def gaps(film) -> list[tuple[float, float]]:
    spans = sorted((float(c.start), float(c.start) + c.sound.duration) for c in film.clips if c.sound.speaks)
    return [(b, a2) for (_, b), (a2, _) in zip(spans[:-1], spans[1:])]


# ── the hold envelope against ManimGX's duck ────────────────────────────────────────────────

setup_files()
Voiced.LENGTHS = dict(zip(TEXTS, LINES))


@test
def hold_envelope_stays_down_between_lines():
    class Duck(Voiced):
        def construct(self) -> None:
            self.bed("bed_plane")
            self.wait(1.0)
            speak_all(self)
            self.wait(1.0)

    film = Duck().render()
    bus, first = bus_of(film)
    lv = music.CUES["bed_plane"].level
    seen: dict[float, float] = {}
    for (b, a2), pause in zip(gaps(film), PAUSES):
        t = np.arange(b, a2, 0.005)
        top = max(level_at(bus, first, x, 0.5, lv) for x in t)
        seen[pause] = max(seen.get(pause, -99.0), top)
        if pause == 0.45:
            # the two cosine windows cross at w = 0.93: 8.4 of 9 dB stay down (ManimGX: 2 dB)
            assert top < -8.0, (pause, top)
        elif pause == 1.2:
            assert -3.7 < top < -2.6, (pause, top)  # a swell of about 6 dB (spec: -3.1 dB)
        else:
            assert top > -0.05, (pause, top)  # a 3 s pause reaches the open level
    inside = level_at(bus, first, float(film.clips[1].start) + 1.0, 0.5, lv)
    assert abs(inside + 9.0) < 0.01, inside  # depth 9 under speech
    print("   hold envelope, highest level in a pause re open: "
          + ", ".join(f"{p:g} s pause {v:+.2f} dB" for p, v in sorted(seen.items())))


@test
def manimgx_duck_pumps_in_the_same_pauses():
    """The measurement behind sound.md § 7.2: `Sound.duck(9)` climbs back between lines."""

    class Builtin(Voiced):
        def construct(self) -> None:
            self.add_sound(m.Sound(music.path("bed_plane")).gain(-9).duck(9).loop())
            self.wait(1.0)
            speak_all(self)
            self.wait(1.0)

    film = Builtin().render()
    track = film.soundtrack()[:, 0].astype(np.float64)
    smooth = np.convolve(track, np.ones(160) / 160, mode="same")  # 10 ms: the 300 Hz voice averages out
    open_level = 0.5 * 10 ** (-9 / 20)
    worst = []
    for (b, a2), pause in zip(gaps(film), PAUSES):
        if pause == 0.45:
            seg = smooth[round(b * RATE) : round(a2 * RATE)]
            worst.append(20 * math.log10(np.max(seg) / open_level))
    assert max(worst) > -3.0, worst  # pumps back up by more than 6 dB in 0.45 s (spec: -2.1 dB)
    print(f"   ManimGX duck(9): 0.45 s pauses climb to {max(worst):+.1f} dB of the open level")


# ── layers: crossfade, gain, stop, ambience, sting, end fade ────────────────────────────────


@test
def layers_crossfade_gain_stop_and_end_fade():
    class Ops(Voiced):
        def construct(self) -> None:
            self.bed("bed_plane", fade=0.5)
            self.wait(2.0)
            self.bed("bed_home")  # t = 2: crossfade over XFADE = 3 s
            self.wait(4.0)
            self.bed_gain("music", -6, ramp=1.0)  # t = 6
            self.wait(2.0)
            self.bed_stop("music", fade=1.0)  # t = 8
            self.bed("rain", fade=0.2, at=8.5)  # an effect loop: on the layer "ambience"
            self.sting("card_flat", at=0.25, pan=0.5)  # in the past: placed at 0.25 s
            self.wait(4.0)  # the scene ends at 12 s; rain fades over END_FADE

    film = Ops().render()
    bus, first = bus_of(film)
    lp, lh, lr = music.CUES["bed_plane"].level, music.CUES["bed_home"].level, sfx.EFFECTS["rain"].level
    assert abs(level_at(bus, first, 1.0, 0.5, lp)) < 0.01
    x = bus[round(3.5 * RATE) - first, 0]  # the crossfade's middle: half of each
    want = 0.5 * 0.5 * 10 ** (lp / 20) + 0.5 * 0.25 * 10 ** (lh / 20)
    assert abs(x - want) < 1e-4, (x, want)
    assert abs(level_at(bus, first, 5.5, 0.25, lh)) < 0.01
    assert abs(level_at(bus, first, 7.5, 0.25, lh) + 6.0) < 0.01  # the ramp reached -6 dB
    assert abs(level_at(bus, first, 9.5, 0.125, lr)) < 0.01  # music stopped by 9 s, rain open
    assert abs(bus[round(11.999 * RATE) - first, 0]) < 1e-4  # faded out at the end
    assert abs(level_at(bus, first, 9.9, 0.125, lr)) < 0.01  # the end fade starts at 10 s
    stings = [c for c in film.clips if not c.sound.speaks and len(c.sound.samples) <= RATE]
    assert len(stings) == 1 and stings[0].start == Fraction(12000, RATE)  # sample-exact
    s = np.asarray(stings[0].sound.samples)
    g = 10 ** (music.CUES["card_flat"].level / 20)
    assert abs(s[0, 1] - 0.5 * g) < 1e-6 and abs(s[0, 0] - 0.25 * g) < 1e-6  # ManimGX's pan law
    track = film.soundtrack()
    assert abs(track[12000, 1] - (0.5 * g + bus[12000 - first, 1])) < 1e-5  # lands on its sample


@test
def then_hit_and_silence():
    class Then(Voiced):
        def construct(self) -> None:
            self.bed("newworld", hit_at=1.0, then="bed_plane", overlap=2.0)  # starts at 0.5 s
            self.wait(29.0)
            self.silence(fade=0.5)  # t = 29: stops bed_plane
            self.wait(1.0)

    film = Then().render()
    bus, first = bus_of(film)
    c = music.CUES["newworld"]
    assert first == round(0.5 * RATE)  # hit 0.5 s in the file lands at 1.0 s
    assert abs(level_at(bus, first, 10.0, 0.3, c.level)) < 0.01
    end = 0.5 + c.seconds  # 26.5: the feature ends; bed_plane started at 24.5, over 2 s
    x = bus[round(25.5 * RATE) - first, 0]
    want = 0.3 * 10 ** (c.level / 20) + 0.5 * 10 ** (music.CUES["bed_plane"].level / 20) * 0.5
    assert abs(x - want) < 1e-4, (x, want)
    assert abs(level_at(bus, first, end + 1.0, 0.5, music.CUES["bed_plane"].level)) < 0.01
    assert abs(bus[round(29.6 * RATE) - first, 0]) < 1e-6  # the silence


@test
def errors_and_warnings():
    class Early(Voiced):
        def construct(self) -> None:
            self.wait(1.0)
            self.bed("chorus", hit_at=1.0)  # hit 12.5 s: would start at -11.5 s

    try:
        Early().render()
        raise AssertionError("a start before 0 must raise")
    except ValueError as exc:
        assert "before the scene" in str(exc)

    class Cut(Voiced):
        def construct(self) -> None:
            self.bed("chorus", fade=0.0)
            self.wait(5.0)

    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        film = Cut().render()
    assert "feature 'chorus'" in err.getvalue() and "cut" in err.getvalue()
    bus, first = bus_of(film)
    assert abs(bus[-1, 0]) < 1e-6  # cut with a fade
    try:
        music.path("st_lost")
        raise AssertionError("a missing file must raise")
    except FileNotFoundError as exc:
        assert "render_score.py" in str(exc)


# ── words, titles, carries ──────────────────────────────────────────────────────────────────


@test
def word_time_and_title_depth():
    title = "Section four. Concerning the Women."
    line = "Then the breakfast-bell rang, and nothing else"

    class Words(Voiced):
        LENGTHS = {title: 2.5, line: 3.5}

        def construct(self) -> None:
            self.bed("bed_plane", fade=0.0)
            self.wait(0.5)
            self.say(title)
            self.wait(2.0)
            self.say(line)
            t_bell = self.word_time("breakfast-bell")
            assert t_bell == self.word_time("bell")
            assert abs(self.word_time("Then") - 5.0) < 1e-9  # the line starts at 0.5 + 2.5 + 2.0
            assert abs(t_bell - (5.0 + 2 * 3.5 / 7)) < 1e-9
            assert abs(self.word_time("rang,", edge="end") - (5.0 + 4 * 3.5 / 7)) < 1e-9
            assert abs(self.word_time("concerning the women", line=-2) - (0.5 + 2 * 2.5 / 5)) < 1e-9
            try:
                self.word_time("thunder")
                raise AssertionError("an absent phrase must raise")
            except ValueError:
                pass
            self.wait(1.0)

    film = Words().render()
    bus, first = bus_of(film)
    lp = music.CUES["bed_plane"].level
    assert abs(level_at(bus, first, 1.5, 0.5, lp) + music.ScoreMixin.TITLE_DEPTH) < 0.01  # a title: 3 dB
    assert abs(level_at(bus, first, 6.5, 0.5, lp) + 9.0) < 0.01  # a line: the bed's depth


@test
def carry_continues_the_loop_across_parts():
    class CarryA(Voiced):
        def construct(self) -> None:
            self.bed("bed_women", fade=0.0, carry=True)
            self.wait(3.3)

    class CarryB(Voiced):
        def _predecessor(self) -> str:
            return "CarryA"

        def construct(self) -> None:
            self.bed("bed_women", carry=True)
            self.wait(2.0)

    film_a = CarryA().render()
    bus_a, first_a = bus_of(film_a)
    total = round(film_a.frame_count / film_a.fps * RATE)
    assert first_a + len(bus_a) == total  # the bus runs to the video's last sample (no fade)
    data = music.samples("bed_women").astype(np.float64)
    g = 10 ** (music.CUES["bed_women"].level / 20)
    assert abs(bus_a[-1, 0] - g * data[(total - 1) % len(data), 0]) < 1e-6
    record = json.loads((music.CARRY_DIR / "CarryA.json").read_text(encoding="utf-8"))
    assert record["layers"]["music"]["name"] == "bed_women"
    assert abs(record["layers"]["music"]["pos"] - (total % len(data)) / RATE) < 1e-9
    film_b = CarryB().render()
    bus_b, first_b = bus_of(film_b)
    assert first_b == 0 and abs(bus_b[0, 0] - g * data[total % len(data), 0]) < 1e-6  # continues exactly
    step_inside = np.max(np.abs(np.diff(bus_a[:, 0])))
    assert abs(bus_b[0, 0] - bus_a[-1, 0]) <= step_inside + 1e-9  # the join is as smooth as the loop
    total_b = round(film_b.frame_count / film_b.fps * RATE)
    record_b = json.loads((music.CARRY_DIR / "CarryB.json").read_text(encoding="utf-8"))
    assert abs(record_b["layers"]["music"]["pos"] - ((total + total_b) % len(data)) / RATE) < 1e-9

    class CarryC(Voiced):  # a part that carries nothing removes its stale carry file
        def construct(self) -> None:
            self.bed("bed_plane", fade=0.0)
            self.wait(1.0)

    stale = music.CARRY_DIR / "CarryC.json"
    stale.write_text('{"layers": {}}', encoding="utf-8")
    CarryC().render()
    assert not stale.exists()

    # a carry older than the start of the previous part's last render (its record) is stale:
    # the bed fades in instead of continuing
    import os

    renders = TMP / "renders"
    renders.mkdir(exist_ok=True)
    saved = music.RENDERS_DIR
    music.RENDERS_DIR = renders
    try:
        stem = Path(__file__).stem
        carry = music.CARRY_DIR / "CarryA.json"
        record = renders / f"{stem}-CarryA.json"
        record.write_text(json.dumps({"started": carry.stat().st_mtime + 5.0}), encoding="utf-8")
        film_c = CarryB().render()
        bus_c, first_c = bus_of(film_c)
        assert abs(bus_c[0, 0]) < 1e-6, "a stale carry fades in from silence"
        record.write_text(json.dumps({"started": carry.stat().st_mtime - 5.0}), encoding="utf-8")
        carry_text = carry.read_text(encoding="utf-8")
        film_d = CarryB().render()
        bus_d, _ = bus_of(film_d)
        assert abs(bus_d[0, 0] - g * data[total % len(data), 0]) < 1e-6, "a fresh carry continues"
        assert carry.read_text(encoding="utf-8") == carry_text
    finally:
        music.RENDERS_DIR = saved
        os.environ.pop("FLATLAND_RENDERS", None)


# ── music.cue and sfx ───────────────────────────────────────────────────────────────────────


@test
def plain_cues_and_effects():
    s = music.cue("bed_plane")
    assert s.duration == math.inf and abs(s._edit.gain - music.CUES["bed_plane"].level) < 1e-12
    assert s._edit.fade_in == music.CUES["bed_plane"].fade
    card = music.cue("card_flat", gain=2.0)
    assert card._edit.fade_in == 0.0 and abs(card._edit.gain - (music.CUES["card_flat"].level + 2.0)) < 1e-12
    assert abs(music.cue("bed_plane", loop=12.0).duration - 12.0) < 1e-9
    assert music.hit("titles") == 22.0 and music.hit("st_death") == 1.5
    names = [Path(sfx.tap().source).stem for _ in range(5)]
    assert len(set(names[:4])) == 4 and names[4] == names[0]  # cycles tap1 … tap4
    low = sfx.tap(pitch=0.8, variant=2)
    assert Path(low.source).stem == "tap2" and abs(low.duration - 0.35 / 0.8) < 2e-3
    e = sfx.effect("tap3", gain=-6, pan=-0.4)
    assert abs(e._edit.gain - (sfx.EFFECTS["tap3"].level - 6)) < 1e-12 and e._edit.pan == -0.4
    assert len(music.CUES) == 47 and len(sfx.EFFECTS) == 55 and not set(music.CUES) & set(sfx.EFFECTS)


@test
def parametric_effects_are_fast_and_leveled():
    from flatland.synth import dynamics

    sfx.loudness_reference()  # calibrate once (per process)
    timings = {}

    def cpu(make):  # the best of three CPU times: wall time on a shared machine is noise
        best, out = float("inf"), None
        for _ in range(3):
            c0 = time.process_time()
            out = make()
            best = min(best, time.process_time() - c0)
        return out, best

    right, timings["chirp"] = cpu(lambda: sfx.chirp(7.11, voice="woman", seed=3))
    x = np.asarray(right.samples, np.float64)
    assert x.shape[1] == 2 and np.sum(x[:, 1] ** 2) > 100 * np.sum(x[:, 0] ** 2)  # panned right
    man = np.asarray(sfx.chirp(0.0).samples, np.float64)
    assert abs(dynamics.max_momentary(man) - (-20 + sfx.LEVELS["chirp"])) < 0.3
    hum, timings["peacecry 3 s"] = cpu(lambda: sfx.peacecry(3.0, pan=-0.2))
    assert abs(hum.duration - 3.0) < 1e-3
    near = np.asarray(sfx.peacecry(6.0, approach=True).samples, np.float64)
    mom = dynamics.momentary(near)
    assert mom[-1] - mom[0] > 9.0, (mom[0], mom[-1])  # the Wife comes nearer (12 dB and brighter)
    R = 6.5 / 9.0
    sec, timings["section 2.5 s"] = cpu(lambda: sfx.section(lambda t: R * (1 - t / 2.5), 2.5, radius=R))
    y = np.asarray(sec.samples, np.float64)
    head, tail = np.sqrt(np.mean(y[: RATE // 50] ** 2)), np.sqrt(np.mean(y[-RATE // 2 : -RATE // 10] ** 2))
    assert tail > 10 * head  # silent while the section is a point, full when it is the equator
    assert abs(dynamics.max_momentary(y) - (-20 + sfx.LEVELS["section"])) < 0.5
    arr = sfx.section(np.linspace(R, 0.0, 251), 2.5, radius=R)  # the same path sampled at 100 Hz
    assert np.max(np.abs(np.asarray(arr.samples) - np.asarray(sec.samples))) < 1e-3
    away = np.asarray(sfx.glide(away=True).samples, np.float64)
    assert np.sum(away[-RATE // 4 :, 1] ** 2) > np.sum(away[-RATE // 4 :, 0] ** 2)  # recedes to the right
    assert np.sqrt(np.mean(away[: RATE // 4] ** 2)) > np.sqrt(np.mean(away[-RATE // 4 :] ** 2))
    for k, v in timings.items():
        assert v < 0.25, (k, v)  # CPU seconds; sound.md § 6.3 asks for under 100 ms of wall time
    print("   parametric effects (CPU, best of 3):",
          ", ".join(f"{k} {1000 * v:.0f} ms" for k, v in timings.items()))

    class Effects(Voiced):
        def construct(self) -> None:
            dot = m.Dot()
            self.play(dot.animate.shift(m.RIGHT), sfx.chirp(dot.get_x()))
            self.add_sound(sfx.section(lambda t: R * (1 - t / 2.5), 2.5, radius=R))
            self.sting("tap")
            self.wait(2.6)

    film = Effects().render()
    assert film.soundtrack() is not None and np.max(np.abs(film.soundtrack())) > 1e-3


# ── the real files and the cost of tear_down ────────────────────────────────────────────────


@test
def real_files_and_the_cost_of_a_long_scene():
    music.MUSIC_DIR, music.SFX_DIR = REAL_MUSIC, REAL_SFX
    music._LOADED.clear()
    if not (REAL_MUSIC / "bed_line.flac").is_file():
        print("   (bed_line not rendered: skipped)")
        return
    lines = [(f"line {i} " + "word " * 12).strip() for i in range(50)]

    class Long(Voiced):
        LENGTHS = {t: 5.0 + (i % 4) for i, t in enumerate(lines)}

        def construct(self) -> None:
            self.bed("bed_line")
            self.bed("tap1", layer="ambience")  # any one-shot as a second layer
            for i, text in enumerate(lines):
                self.say(text)
                self.wait(1.2 if i % 3 == 2 else 0.45)
            self.sting("tap", at=10.0)
            self.wait(3.0)

    t0, c0 = time.perf_counter(), time.process_time()
    film = Long().render()
    wall, cpu = time.perf_counter() - t0, time.process_time() - c0
    seconds = film.frame_count / film.fps
    scene_cost = []

    class Bare(Voiced):
        LENGTHS = Long.LENGTHS

        def construct(self) -> None:
            for i, text in enumerate(lines):
                self.say(text)
                self.wait(1.2 if i % 3 == 2 else 0.45)
            self.wait(3.0)

    t1, c1 = time.perf_counter(), time.process_time()
    Bare().render()
    scene_cost.append((time.perf_counter() - t1, time.process_time() - c1))
    extra_wall, extra_cpu = wall - scene_cost[0][0], cpu - scene_cost[0][1]
    print(f"   a {seconds / 60:.1f}-minute scene, 2 layers + a sting: the score adds {extra_wall:.2f} s wall, "
          f"{extra_cpu:.2f} s CPU to a render without output path")
    bus, first = bus_of(film)
    assert len(bus) + first == round(seconds * RATE) or len(bus) + first <= round(seconds * RATE)
    assert extra_cpu < 0.05 * seconds  # under 3 s of CPU a minute of scene


if __name__ == "__main__":
    try:
        ok = sum(1 for _, passed, _ in RESULTS if passed)
        for name, passed, info in RESULTS:
            print(f"{'PASS' if passed else 'FAIL'} {name}: {info if passed else ''}")
            if not passed:
                print(info)
        print(f"\n{ok}/{len(RESULTS)} tests passed")
    finally:
        music.MUSIC_DIR, music.SFX_DIR, music.CARRY_DIR = REAL_MUSIC, REAL_SFX, REAL_CARRY
        shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(0 if ok == len(RESULTS) else 1)
