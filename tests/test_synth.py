"""Tests of the synthesis engine, flatland.synth (docs/sound.md § 5, § 9).

Run: python tests/test_synth.py   (plain asserts; prints a summary, exits 1 on a failure)

Checks notation, DSP, instruments, rooms, the meter and dynamics, the registry, and the pipeline
numerically; cross-checks the loudness meter with ffmpeg's ebur128; and renders a short ManimGX
scene (no output path) that plays a 24-bit FLAC from the pipeline, checking that ManimGX decodes
it exactly.
"""

from __future__ import annotations

import math
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from flatland.synth import SR, Render, rng, seed  # noqa: E402
from flatland.synth import dsp, dynamics, instruments, notation, reverb, score  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


def test(fn):
    """Run a test function now and record its result."""
    t0 = time.perf_counter()
    try:
        fn()
        RESULTS.append((fn.__name__, True, f"{time.perf_counter() - t0:.2f} s"))
    except Exception:  # noqa: BLE001
        RESULTS.append((fn.__name__, False, traceback.format_exc(limit=4)))
    return fn


def db(x: float) -> float:
    return 20.0 * math.log10(max(abs(x), 1e-30))


def samples(t: float) -> int:
    return dsp.samples(t)


# ── notation ────────────────────────────────────────────────────────────────────────────────


@test
def notation_pitches_and_durations():
    assert notation.midi("A4") == 69 and notation.midi("C4") == 60 and notation.midi("Bb1") == 34
    assert notation.midi("C#5") == 73 and notation.name(70) == "Bb4"
    assert abs(notation.hz("A4") - 440.0) < 1e-12 and abs(notation.hz("D5") - 587.3295) < 1e-3
    assert notation.beats("q") == 1 and notation.beats("h.") == 3 and abs(notation.beats("e3") - 1 / 3) < 1e-12
    assert notation.beats("w+h") == 6 and notation.beats("h~") == 2
    assert notation.meter_beats("6/8") == 3 and notation.meter_beats("7/8") == 3.5 and notation.meter_beats("6/4") == 6
    assert notation.onset(3.0, 72.0) == round(3 * 60 / 72 * SR)


@test
def notation_parse_checks_bars_and_ties():
    theme = "A4:q D5:q E5:q | F5:h E5:e D5:e | C5:q A4:q Bb4:q | A4:h."
    ev = notation.parse(theme, "3/4")
    assert len(ev) == 10 and ev[0] == (0.0, 1.0, [69], False) and ev[-1].start == 9.0
    chord = notation.parse("[D3 A3]:h. | r:q [F3 C4]:h", "3/4")
    assert chord[0].pitches == [50, 57] and chord[1].start == 4.0
    try:
        notation.parse("A4:q D5:q | F5:h E5:e", "3/4")
        raise AssertionError("a bar of 2.5 beats in 3/4 must raise")
    except ValueError as exc:
        assert "bar 1" in str(exc)
    held = notation.tied(notation.parse("r:h | A3:h~ | A3:h | r:h", "2/4"))
    assert len(held) == 1 and held[0].start == 2.0 and held[0].length == 4.0
    assert notation.total_beats("A3:e A3:e A3:q | A3:h") == 4.0
    # every score string of sound.md § 4 that the examples use passes the bar check
    from flatland.synth import cues_a, cues_b

    notation.parse(cues_a.THEME_MELODY, "3/4")
    for text in cues_b.LINE_CHANT:
        notation.parse(text, "2/4")


# ── dsp ─────────────────────────────────────────────────────────────────────────────────────


@test
def dsp_pan_place_envelopes():
    gl, gr = dsp.pan_gains(0.0)
    assert abs(gl - gr) < 1e-12 and abs(gl**2 + gr**2 - 1.0) < 1e-12  # constant power
    assert dsp.pan_gains(-1.0) == (1.0, 0.0) or abs(dsp.pan_gains(-1.0)[1]) < 1e-12
    buf = np.zeros((100, 2))
    dsp.place(buf, np.ones(30), 90 / SR, loop=True)  # wraps 20 samples onto the start
    assert buf[:, 0].sum() > 0 and abs(buf[:20, 0].sum() - 20 * gl) < 1e-9 and buf[20:90, 0].sum() == 0
    env = dsp.adsr(samples(3.0), 0.5, 0.5, 0.8, 1.0, 2.0)
    assert env[0] == 0.0 and abs(env[samples(0.5)] - 1.0) < 1e-3 and abs(env[samples(1.5)] - 0.8) < 1e-9
    assert abs(env[samples(2.0)] - 0.8) < 1e-3 and env[-1] < 1e-4
    y = dsp.fade(np.ones(1000), 100 / SR, 100 / SR)
    assert y[0] == 0.0 and y[500] == 1.0 and y[-1] < 0.01



@test
def dsp_filters():
    t = dsp.t_axis(SR)
    sine = np.sin(2 * np.pi * 1000 * t)
    y = dsp.fft_filter(sine, dsp.lowpass(1000.0, 2), circular=True)
    assert abs(np.max(np.abs(y)) - 1 / math.sqrt(2)) < 1e-3  # −3 dB at the cutoff
    x = rng("test", 1).standard_normal((SR * 3, 2))
    same = dsp.stft_filter(x, lambda tt, f: np.ones(np.broadcast_shapes(tt.shape, f.shape)))
    assert np.max(np.abs(same - x)) < 1e-9  # unity gain reconstructs (linear)
    same_c = dsp.stft_filter(x, lambda tt, f: np.ones(np.broadcast_shapes(tt.shape, f.shape)), circular=True)
    assert np.max(np.abs(same_c - x)) < 1e-9  # and circularly
    mono = np.stack([x[:, 0], x[:, 0]], axis=1)
    g = dsp.breathing_lowpass(400.0, 1100.0, 1.5)
    a = dsp.stft_filter(mono, g, circular=True)
    b = dsp.stft_filter(np.stack([x[:, 0], x[:, 0] + 1e-12], axis=1), g, circular=True)
    assert np.max(np.abs(a - b)) < 1e-9  # the centered shortcut changes nothing
    n = dsp.band_noise(SR, 300.0, 3000.0, rng=rng("test", 2), circular=True)
    assert abs(np.sqrt(np.mean(n**2)) - 1.0) < 1e-9


@test
def dsp_loops():
    L = 1000
    buf = np.zeros((1500, 2))
    buf[900:1200] = 1.0
    w = dsp.wrap_loop(buf, L)
    assert w.shape == (L, 2) and w[:200].sum() == 400 and w[900:].sum() == 200
    noise = rng("test", 3).standard_normal((L + dsp.samples(0.01), 2))
    lp = dsp.loop_crossfade(noise, L, 0.01)
    assert lp.shape == (L, 2) and np.allclose(lp[0], noise[L]) and np.allclose(lp[-1], noise[L - 1])
    assert abs(dsp.quantize(440.0, 160 / 3) * (160 / 3) - round(440 * 160 / 3)) < 1e-9
    T = dsp.exact_period(32 * 3 * 60 / 66)
    assert dsp.samples(T) == 4189091 and abs(dsp.quantize(73.42, 32 * 3 * 60 / 66) * T % 1) < 1e-9


@test
def dsp_track_fold_and_periodicity():
    tr = dsp.Track(2.0, loop=True, tail=1.0)
    tr.place(np.ones(dsp.samples(0.5)), 1.8)  # rings 0.3 s past the end
    tr.steady(lambda n: np.sin(2 * np.pi * dsp.quantize(5.3, 2.0) * dsp.t_axis(n)))
    y = tr.finish()
    assert y.shape == (dsp.samples(2.0), 2) and tr.fold_error < 1e-12 and tr.periodicity_error < 1e-9
    gl = dsp.pan_gains(0.0)[0]
    assert abs(y[dsp.samples(0.1), 0] - gl * (1 + np.sin(2 * np.pi * dsp.quantize(5.3, 2.0) * 0.1))) < 1e-9
    bad = dsp.Track(2.0, loop=True)
    bad.steady(lambda n: np.sin(2 * np.pi * 5.3 * dsp.t_axis(n)))  # not quantized: not periodic
    bad.finish()
    assert bad.periodicity_error > 0.1
    one = dsp.Track(1.0, loop=False)
    one.place(np.ones(dsp.samples(2.0)), 0.5)
    assert one.finish().shape == (SR, 2)


# ── instruments ─────────────────────────────────────────────────────────────────────────────


@test
def instruments_pitch_and_shape():
    for instrument, note, cents in score.pitch_probes():
        assert abs(cents) <= 2.0, (instrument, note, cents)
    x = instruments.pluck(110.0, 1.0, t60=1.0)
    assert abs(np.max(np.abs(x)) - 1.0) < 1e-12 and not x.flags.writeable
    assert instruments.pluck(110.0, 1.0, t60=1.0) is x  # cached
    early = np.sqrt(np.mean(x[: SR // 10] ** 2))
    late = np.sqrt(np.mean(x[SR // 2 : SR // 2 + SR // 10] ** 2))
    assert 15 < db(early / late) < 45  # decays (t60 1 s: about 30 dB in 0.5 s for the fundamental)
    bell = instruments.bell(73.42, 6.0)
    spec = np.abs(np.fft.rfft(bell[: 4 * SR]))
    f = np.fft.rfftfreq(4 * SR, 1 / SR)
    for ratio in (0.5, 1.0, 1.189, 2.0):  # hum, prime, tierce, nominal present
        band = (f > 73.42 * ratio * 0.99) & (f < 73.42 * ratio * 1.01)
        assert spec[band].max() > 0.05 * spec.max(), ratio
    sh = instruments.shepard(293.66, 1.0)
    s2 = np.abs(np.fft.rfft(sh))
    fr = np.fft.rfftfreq(len(sh), 1 / SR)
    peak = fr[np.argmax(s2)]
    assert abs(math.log2(peak / 293.66) - round(math.log2(peak / 293.66))) < 0.01  # an octave of D
    p = instruments.pad(146.83, 2.0, attack=0.5, release=1.0)
    assert len(p) == dsp.samples(3.0) and abs(p[-1]) < 1e-6
    bend = instruments.glide([(0.0, 1.0), (1.0, 1.0), (2.0, 2.0)])
    r = bend(np.array([0.5, 1.0, 1.5, 2.5]))
    assert abs(r[0] - 1) < 1e-12 and abs(r[1] - 1) < 1e-12 and abs(r[2] - math.sqrt(2)) < 1e-9 and abs(r[3] - 2) < 1e-12


@test
def instruments_steady_generators_are_periodic():
    period = 3.0
    L = dsp.samples(period)
    for fn in (lambda n: instruments.drone(73.42, n / SR, 0.4, 1.5, loop=period),
               lambda n: instruments.pad_steady(110.0, n / SR, period),
               lambda n: instruments.choir_steady(220.0, n / SR, period, "a", voices=2)):
        y = fn(L + SR // 2)
        assert np.max(np.abs(y[L : L + SR // 2] - y[: SR // 2])) < 1e-6
    d = instruments.drone(73.42, 1.0, 0.0)
    spec = np.abs(np.fft.rfft(d))
    assert np.argmax(spec) in range(72, 75)  # the fundamental leads (1 Hz bins)


# ── rooms ───────────────────────────────────────────────────────────────────────────────────


@test
def reverb_rooms():
    for name in reverb.ROOMS:
        ir = reverb.synth_ir(name)
        assert ir.shape[1] == 2 and np.allclose(np.sum(ir**2, axis=0), 1.0)
    hall = reverb.synth_ir("hall")
    mid = dsp.fft_filter(hall[:, 0], dsp.bandpass(700.0, 1400.0, 4))
    edc = np.cumsum((mid**2)[::-1])[::-1]
    edc_db = 10 * np.log10(edc / edc[0] + 1e-30)
    t5, t25 = np.argmax(edc_db < -5) / SR, np.argmax(edc_db < -25) / SR
    rt = 3 * (t25 - t5)  # T20 × 3
    assert 2.4 < rt < 3.6, rt  # hall RT60 at 1 kHz: 3.0 s
    n = 3 * SR  # a loop longer than the parlor's 2.3 s response: three periods hold its steady state
    x = rng("test", 4).standard_normal((n, 2))
    ir = reverb.synth_ir("parlor")
    circ = reverb.convolve(x, ir, circular=True)
    lin = reverb.convolve(np.concatenate([x, x, x]), ir)[n : 2 * n]
    assert np.max(np.abs(circ - lin)) < 1e-9  # the steady state of endless playback


# ── meter and dynamics ──────────────────────────────────────────────────────────────────────


@test
def dynamics_meter_and_true_peak():
    t = dsp.t_axis(10 * SR)
    sine = 0.1 * np.sin(2 * np.pi * 997.0 * t)
    stereo_sine = np.stack([sine, sine], axis=1)
    assert abs(dynamics.lufs(stereo_sine) - (-20.0)) < 0.1  # BS.1770: a stereo 997 Hz sine at 0.1
    assert abs(dynamics.lufs(stereo_sine, loop=True) - dynamics.lufs(stereo_sine)) < 0.05
    integrated, momentary = dynamics.meter(stereo_sine)
    assert abs(integrated - dynamics.lufs(stereo_sine)) < 1e-9 and abs(momentary - integrated) < 0.1
    quarter = np.sin(2 * np.pi * (SR / 4) * dsp.t_axis(SR) + np.pi / 4)  # samples at ±0.707
    assert abs(np.max(np.abs(quarter)) - math.sqrt(0.5)) < 1e-9
    assert abs(dynamics.true_peak(np.stack([quarter, quarter], axis=1))) < 0.1  # true peak 0 dBTP
    short = np.zeros(dsp.samples(0.15))
    short[:100] = 0.5
    assert math.isfinite(dynamics.max_momentary(short))  # a 0.15 s tick is measurable


@test
def dynamics_meter_agrees_with_ffmpeg():
    ffmpeg = Path(sys.executable).parent.parent / "Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe"
    if not ffmpeg.is_file():
        try:
            import imageio_ffmpeg

            ffmpeg = Path(imageio_ffmpeg.get_ffmpeg_exe())
        except ImportError:
            return
    import soundfile as sf

    x = rng("test", 5).standard_normal((12 * SR, 2)) * 0.05
    x = dsp.fft_filter(x, dsp.bandpass(100.0, 5000.0))
    x *= np.repeat(0.3 + 0.7 * np.abs(np.sin(np.arange(12 * SR) / SR * 1.3)), 1).reshape(-1, 1)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "m.wav"
        sf.write(str(p), x.astype(np.float32), SR, subtype="FLOAT")
        out = subprocess.run([str(ffmpeg), "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true",
                              "-f", "null", "-"], capture_output=True, text=True).stderr
    ff_i = float(out.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0])
    ff_tp = float(out.split("True peak:")[1].split("Peak:")[1].split("dBFS")[0])
    ours_i = dynamics.lufs(x.astype(np.float32))
    ours_tp = dynamics.true_peak(x.astype(np.float32))
    assert abs(ours_i - ff_i) < 0.15, (ours_i, ff_i)
    assert abs(ours_tp - ff_tp) < 0.3, (ours_tp, ff_tp)


@test
def dynamics_limit_compress_normalize():
    x = rng("test", 6).standard_normal((4 * SR, 2)) * 0.4
    y = dynamics.limit(x, ceiling=-1.0)
    assert dynamics.true_peak(y) <= -1.0 + 1e-6 and dynamics.true_peak(x) > 0
    loop = dynamics.limit(x, ceiling=-1.0, circular=True)
    d = np.max(np.abs(np.diff(loop, axis=0)), axis=1)
    assert np.max(np.abs(loop[0] - loop[-1])) <= np.quantile(d, 0.9999)  # seamless
    quiet = 0.01 * np.sin(2 * np.pi * 220 * dsp.t_axis(2 * SR))
    assert np.allclose(dynamics.compress(np.stack([quiet, quiet], 1)), np.stack([quiet, quiet], 1))  # under threshold
    loud = np.stack([0.5 * np.sin(2 * np.pi * 220 * dsp.t_axis(2 * SR))] * 2, axis=1)
    reduced = dynamics.compress(loud)
    over = 10 * math.log10(np.mean(loud**2)) + 26.0  # dB over the threshold
    got = db(np.sqrt(np.mean(reduced[SR:] ** 2)) / np.sqrt(np.mean(loud[SR:] ** 2)))
    assert abs(got + over * (1 - 1 / 1.5)) < 0.3, (got, over)
    z, gain = dynamics.normalize(loud, -20.0)
    assert abs(dynamics.lufs(z) + 20.0) < 1e-6
    assert dynamics.mode_for("loop", 1.0) == "integrated" and dynamics.mode_for("oneshot", 0.5) == "momentary"


# ── registry and pipeline ───────────────────────────────────────────────────────────────────


@test
def registry_and_tables():
    table = score.table()
    assert len([c for c in table.values() if c.folder == "music"]) == 47
    assert len([c for c in table.values() if c.folder == "sfx"]) == 55
    assert all(len(n) <= 16 for n in table)
    music = {n for n, c in table.items() if c.folder == "music"}
    assert set(score.OWNER) == music  # every music cue has one owner
    b = score.builders()
    assert {"titles", "bed_line", "tap1", "tap2", "tap3", "tap4"} <= set(b)
    assert score.found_in("titles").endswith("cues_a") and score.found_in("tap1").endswith("effects")
    assert score.period("bed_home") == 4189091 and score.period("bed_line") == 2560000
    assert seed("bed_line") == __import__("zlib").crc32(b"bed_line")


@test
def pipeline_tap_and_a_toy_loop():
    out = score.render("tap1")
    assert out.data.shape == (dsp.samples(0.35), 2) and abs(out.max_momentary + 20.0) < 0.05
    assert out.true_peak <= score.CEILING
    assert score.render("tap1").data.tobytes() == out.data.tobytes()  # deterministic
    # a toy loop through process(): a drone and folded notes must come out seamless at -20 LUFS
    from flatland import music

    music.CUES["_toy"] = music.Cue("loop", 0.0, 0.0, 0.0, 3.0, "music", 4.0)
    score.table.cache_clear()
    try:
        tr = dsp.Track(4.0, loop=True)
        tr.steady(lambda n: instruments.drone(110.0, n / SR, 0.5, 2.0, loop=4.0))
        for k in range(4):
            tr.place(instruments.celesta(880.0 * 2 ** (k / 12), 3.0), 1.0 * k + 0.5, pan=0.3)
        toy = score.process(Render("_toy", {"x": tr}, room="parlor", wet=0.25))
        x = toy.data
        assert abs(dynamics.lufs(x, loop=True) + 20.0) < 0.05 and toy.linear_error < 1e-9
        d = np.max(np.abs(np.diff(x, axis=0)), axis=1)
        assert np.max(np.abs(x[0] - x[-1])) <= np.quantile(d, 0.9999)
    finally:
        del music.CUES["_toy"]
        score.table.cache_clear()


@test
def written_files_pass_the_checks():
    """The examples rendered by tools/render_score.py, checked as written (skipped if absent)."""
    for name in ("titles", "bed_line", "tap1", "tap2", "tap3", "tap4"):
        p = score.path(name)
        if not p.is_file():
            continue
        for c in score.check(name, p):
            assert c.ok, (name, c.check, c.detail)


@test
def manimgx_decodes_the_flac_exactly_and_plays_it():
    import manimgx as m
    import soundfile as sf

    m.config.frame_rate = 30
    m.config.simulation_rate = 30
    data = score.encode(score.render("tap2").data)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "tap2.flac"
        p.write_bytes(data)
        ref, rate = sf.read(str(p), dtype="float32", always_2d=True)
        snd = m.Sound(p)
        assert rate == 48000 and np.max(np.abs(snd.samples - ref)) == 0.0

        class Plays(m.Scene):
            def construct(self) -> None:
                self.add(m.Circle(radius=1.0))
                self.play(m.Sound(p), run_time=0.5)
                self.add_sound(m.Sound(instruments.music_box(587.33, 1.0), rate=SR), time_offset=0.25)
                self.wait(1.0)

        film = Plays().render()
        track = film.soundtrack()
        assert track is not None and track.shape[1] == 2
        assert abs(film.frame_count / film.fps - 1.4) < 0.05
        i = round(0.25 * SR)
        assert np.max(np.abs(track[:200] - ref[:200])) < 1e-6  # the tap starts at 0
        assert np.max(np.abs(track[i : i + 10])) > 0  # the music box starts at 0.25 s


if __name__ == "__main__":
    ok = sum(1 for _, passed, _ in RESULTS if passed)
    for name, passed, info in RESULTS:
        print(f"{'PASS' if passed else 'FAIL'} {name}: {info if passed else ''}")
        if not passed:
            print(info)
    print(f"\n{ok}/{len(RESULTS)} tests passed")
    sys.exit(0 if ok == len(RESULTS) else 1)
