"""Tests of the music cues of flatland.synth.cues_b (docs/sound.md § 4.4 to § 4.9, § 9).

Run: python tests/test_cues_b.py          the fast tests (about two minutes of CPU)
     python tests/test_cues_b.py --all    also renders every cue of the module and checks it, and
                                          runs § 9's checks on the files render_score.py wrote

Plain asserts; prints a summary and exits 1 on a failure. Checks the registry, the typed scores
(every bar, the Spaceland arpeggio rule, the just intonation), the periodic generators, the hits
of the cues that have one, the drain's processing, the courtship's beating that slows and
stops, the Point's frequency; renders a short ManimGX scene (no output path) that plays a cue;
and runs the per-file checks of § 9 on the files `tools/render_score.py` has written.
"""

from __future__ import annotations

import math
import sys
import tempfile
import time
import traceback
from functools import cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from flatland.synth import SR, dsp, notation, score  # noqa: E402
from flatland.synth import cues_b as cb  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []
MINE = sorted(n for n, owner in score.OWNER.items() if owner == "flatland.synth.cues_b")


def test(fn):
    """Run a test function now and record its result."""
    t0 = time.perf_counter()
    try:
        fn()
        RESULTS.append((fn.__name__, True, f"{time.perf_counter() - t0:.1f} s"))
    except Exception:  # noqa: BLE001
        RESULTS.append((fn.__name__, False, traceback.format_exc(limit=5)))
    return fn


@cache
def rendered(name: str) -> score.Output:
    """A cue through the whole pipeline (cached for the tests that share it)."""
    return score.render(name)


def mono(x: np.ndarray) -> np.ndarray:
    return x.mean(axis=1) if x.ndim == 2 else x


def envelope(x: np.ndarray, hop: float = 0.005) -> np.ndarray:
    """RMS in windows of `hop` seconds."""
    h = dsp.samples(hop)
    y = mono(x)
    k = len(y) // h
    return np.sqrt(np.mean(y[: k * h].reshape(k, h) ** 2, axis=1))


def onset_near(x: np.ndarray, t: float, search: float = 0.25, *, log: bool = True) -> float:
    """The time of the strongest rise of the envelope (5 ms hops) of x above 150 Hz within
    ±`search` s of t: of the log envelope (an entry after a silence) or of the energy (an accent
    over sound). Below 150 Hz the pipeline's causal 25 Hz high-pass delays a bell's hum and a sub
    by up to 0.1 s; the strike is heard in the partials above."""
    y = mono(x)
    size = dsp.fast_len(len(y))
    y = np.fft.irfft(np.fft.rfft(y, size) * (np.fft.rfftfreq(size, 1.0 / SR) > 150.0), size)[: len(y)]
    env = envelope(y)
    env = 20.0 * np.log10(env + 1e-9) if log else env**2
    flux = np.maximum(np.diff(env, prepend=env[0]), 0.0)
    a, b = int((t - search) / 0.005), int((t + search) / 0.005)
    return (a + int(np.argmax(flux[a:b]))) * 0.005


def band_envelope(x: np.ndarray, f0: float, width: float) -> np.ndarray:
    """The amplitude envelope of the partials of x within ±`width` Hz of f0 (analytic signal of
    the band, by FFT)."""
    y = mono(x)
    size = dsp.fast_len(len(y))
    spectrum = np.fft.fft(y, size)
    f = np.fft.fftfreq(size, 1.0 / SR)
    spectrum[np.abs(f - f0) > width] = 0.0  # positive frequencies only: analytic
    return 2.0 * np.abs(np.fft.ifft(spectrum)[: len(y)])


def rms_db(x: np.ndarray, t0: float, t1: float) -> float:
    seg = x[dsp.samples(t0) : dsp.samples(t1)]
    return 20.0 * math.log10(float(np.sqrt(np.mean(seg**2))) + 1e-30)


# ── registry and scores ─────────────────────────────────────────────────────────────────────


@test
def registry_every_cue_is_built_here():
    assert len(MINE) == 29
    built = score.builders()
    for name in MINE:
        assert name in built, name
        assert score.found_in(name) == "flatland.synth.cues_b", (name, score.found_in(name))
    mine = {k[len("build_"):] for k in vars(cb) if k.startswith("build_")}
    assert mine == set(MINE), sorted(mine ^ set(MINE))


@test
def scores_pass_the_bar_check():
    for text in cb.LINE_CHANT:
        notation.parse(text, "2/4")
    color = notation.parse(cb.COLOR_MELODY, "3/4")
    assert len(color) == 20 and notation.total_beats(cb.COLOR_MELODY) == 24
    for text in (cb.MELODY_A, cb.MELODY_B):
        assert notation.total_beats(text) == 24 and notation.parse(text, "6/8")
    assert len(notation.parse(cb.SPACE_MELODY, "6/4")) == 21 and notation.total_beats(cb.SPACE_MELODY) == 48
    prison = notation.parse(cb.PRISON_LINE, "3/4")
    assert len(prison) == 17 and notation.total_beats(cb.PRISON_LINE) == 48
    for _, text in cb.CLOUD_HEADS:
        notation.parse(text, "3/4")
    assert len(cb.SEDITION_CHORDS) == 16 and set(cb.SEDITION_CHORDS) == set(cb.SEDITION_BASS) == set(cb.SEDITION_TRIADS)
    for chord, third in cb.SEDITION_THIRDS.items():
        assert third in cb.SEDITION_TRIADS[chord]
    assert len(cb.COLOR_TRIADS) == len(cb.COLOR_BASS) == 8


@test
def space_chords_and_the_arpeggio_rule():
    """The typed arpeggios of § 4.7 follow its rule: from the lowest note of the bass's pitch
    class at or above G2, the chord's pitch classes upward until 12 notes (bar 8 on A7)."""
    chords = list(cb.SPACE_CHORDS[:7]) + [cb.SPACE_A7]
    for chord, typed in zip(chords, cb.SPACE_ARPEGGIOS):
        notes = [notation.midi(n) for n in chord.split()]
        assert notes == sorted(notes), chord
        pcs = {m % 12 for m in notes}
        m = next(k for k in range(notation.midi("G2"), notation.midi("G2") + 12) if k % 12 == notes[0] % 12)
        rule = []
        while len(rule) < 12:
            if m % 12 in pcs:
                rule.append(m)
            m += 1
        assert rule == [notation.midi(n) for n in typed.split()], (chord, typed)
    bar8 = cb._space_bar(7)
    assert sum(1 for _, s, _ in bar8 if s == 4.0) == 3 and all(s + b <= 6.0 for _, s, b in bar8)


@test
def the_four_in_one_is_just():
    (bass, _), (tenor, _), (alto, _), (soprano, _) = cb.FOUR_IN_ONE
    assert abs(tenor / bass - 1.5) < 1e-6
    assert abs(alto / 293.665 - 1.25) < 1e-6
    assert abs(soprano / bass - 4.0) < 2e-5
    assert cb.COURTSHIP_CENTS[-1] == (0.0, 0.0, 0.0)
    for a, b in zip(cb.COURTSHIP_CENTS, cb.COURTSHIP_CENTS[1:-1]):  # halved each week (as typed, ±0.05)
        assert all(abs(y - x / 2.0) <= 0.05 for x, y in zip(a, b)), (a, b)


@test
def the_pure_choir_does_not_beat():
    x = cb._just_voice(220.248, 2.0, "a", 0.3, 0.5, 4, 1)
    cents = 1200.0 * math.log2(score.measure_f0(x, 220.248, 0.4, 1.4) / 220.248)
    assert abs(cents) < 0.01, cents
    env = envelope(x, 0.02)[int(0.6 / 0.02) : int(1.9 / 0.02)]
    assert np.std(env) / np.mean(env) < 0.01


# ── periodic generators ─────────────────────────────────────────────────────────────────────


@test
def steady_generators_are_exactly_periodic():
    L = dsp.samples(10.0)
    g = cb._fall_gliss(10.0, L + SR)
    assert np.max(np.abs(g[L:] - g[:SR])) < 1e-9 * np.max(np.abs(g))
    spectrum = np.abs(np.fft.rfft(g[:L])) ** 2
    f = np.fft.rfftfreq(L, 1.0 / SR)
    assert np.sum(spectrum[f > 11000.0]) < 1e-10 * np.sum(spectrum)  # tapered: nothing near Nyquist
    L = dsp.samples(20.0)
    v = cb._swirl_voice(2, 0.1, 0.2, 0.3, 0.4, 20.0, L + SR)
    assert v.shape == (L + SR, 2) and np.max(np.abs(v[L:] - v[:SR])) < 1e-9 * np.max(np.abs(v))
    w = cb._swirl_whistle(20.0, 0.5, L + SR)
    assert np.max(np.abs(w[L:] - w[:SR])) < 1e-9
    L = dsp.samples(30.0)
    p = cb._point_tone(30.0, L + SR)
    assert np.max(np.abs(p[L:] - p[:SR])) < 1e-12
    for period in (64.0,):
        L = dsp.samples(period)
        s = cb._council_sub(period, 0.3, L + SR)
        assert np.max(np.abs(s[L:] - s[:SR])) < 1e-12


# ── cues through the pipeline ───────────────────────────────────────────────────────────────


@test
def bed_point_is_one_dry_tone():
    out = rendered("bed_point")
    x = out.data
    assert len(x) == 1_440_000 and np.array_equal(x[:, 0], x[:, 1])  # no stereo difference
    f = score.measure_f0(x[:, 0], 587.3333, 1.0, 10.0)
    assert abs(f - 17620.0 / 30.0) < 1e-3, f
    d = np.max(np.abs(np.diff(x[:, 0])))
    assert abs(x[0, 0] - x[-1, 0]) <= d  # the seam steps like the inside
    assert abs(out.lufs + 20.0) < 0.05 and out.true_peak < -10.0  # a pure tone: no limiting


@test
def hits_fall_where_the_table_puts_them():
    for name, log in (("st_color", False), ("newworld", True)):
        out = rendered(name)
        hit = score.spec(name).hit
        found = onset_near(out.data, hit, log=log)
        assert abs(found - hit) <= 0.02, (name, hit, found)
    # chorus and courtship: the just chord (attack 0.3 s) enters at the hit. Its partials on the
    # first formant of `a` (700 to 760 Hz) are weak in the dull pulses; the chord is at half its
    # height in the middle of its cosine attack
    for name in ("chorus", "courtship"):
        hit = score.spec(name).hit
        env = band_envelope(rendered(name).data, 730.0, 30.0)
        env = np.convolve(env, np.ones(dsp.samples(0.05)) / dsp.samples(0.05), mode="same")
        top = float(np.max(env[dsp.samples(hit - 0.5) : dsp.samples(hit + 3.0)]))
        after = dsp.samples(hit - 0.5)
        rise = (after + int(np.argmax(env[after:] > 0.5 * top))) / SR
        assert abs(rise - (hit + 0.15)) <= 0.06, (name, rise)
        if name == "chorus":  # the pulses stay far under the Four in One
            assert float(np.max(env[dsp.samples(9.0) : dsp.samples(12.2)])) < 0.18 * top
    # st_death: the bell and the sub strike at 1.5 s, the end of the swell
    death = rendered("st_death").data
    assert abs(onset_near(death, 1.5, 0.3) - 1.5) <= 0.02
    env = envelope(death, 0.05)
    assert np.argmax(env) * 0.05 >= 1.4 and env[int(1.0 / 0.05)] < env[int(1.6 / 0.05)]
    # st_paradise: the swell peaks at its hit, 3.0 s
    para = envelope(rendered("st_paradise").data, 0.1)
    assert 2.6 <= np.argmax(para) * 0.1 <= 3.6, np.argmax(para) * 0.1


@test
def the_courtship_beating_slows_and_stops():
    x = rendered("courtship").data

    def cv(t0: float, t1: float) -> float:
        env = envelope(x[dsp.samples(t0) : dsp.samples(t1)], 0.01)
        return float(np.std(env) / np.mean(env))

    first, lock = cv(0.3, 1.1), cv(19.0, 22.0)
    assert lock < first / 3.0, (first, lock)
    assert rms_db(x, 19.0, 22.0) > rms_db(x, 0.3, 1.1) + 3.0  # six dB louder by the lock (+ the long hold)


def band_db(x: np.ndarray, t0: float, t1: float, lo: float, hi: float = 24000.0) -> float:
    """Power of x between lo and hi Hz in a window, dB (for comparisons between windows)."""
    seg = mono(x[dsp.samples(t0) : dsp.samples(t1)])
    p = np.abs(np.fft.rfft(seg)) ** 2 / len(seg) ** 2
    f = np.fft.rfftfreq(len(seg), 1.0 / SR)
    return 10.0 * math.log10(float(np.sum(p[(f > lo) & (f < hi)])) + 1e-30)


@test
def the_drain_closes_slows_and_ends_on_the_drone():
    from flatland.synth import dynamics

    x = rendered("drain").data
    lu = [dynamics.lufs(x[dsp.samples(a) : dsp.samples(b)]) for a, b in ((2, 6), (8, 10), (12, 14), (18, 22))]
    assert lu[0] > lu[1] > lu[2] - 0.5 and 3.0 < lu[0] - lu[3] < 9.0, lu  # a steady fall, about 6 dB
    hf = [band_db(x, a, b, 3000.0) for a, b in ((0.5, 4.5), (18.0, 22.0), (26.0, 30.0))]
    assert hf[1] < hf[0] - 10.0 and hf[2] < hf[1] - 10.0, hf  # the low-pass closes
    late = mono(x[dsp.samples(34.0) : dsp.samples(35.5)])  # only the D2 drone is left (A2 fading)
    spectrum = np.abs(np.fft.rfft(late)) ** 2
    f = np.fft.rfftfreq(len(late), 1.0 / SR)
    assert spectrum[(f > 60) & (f < 90)].sum() > spectrum[(f > 100) & (f < 120)].sum()
    assert rms_db(x, 39.5, 40.0) < rms_db(x, 30.0, 34.0) - 20.0


@test
def the_tape_slows_and_sinks():
    n = dsp.samples(30.0)
    src = np.sin(2.0 * np.pi * 440.0 * dsp.t_axis(dsp.samples(30.0)))[:, None] * np.ones((1, 2))
    y = cb._tape(src, n, 12.0, 24.0, 0.8)
    assert np.array_equal(y[: dsp.samples(12.0)], src[: dsp.samples(12.0)])  # untouched before 12 s
    early, late = score.measure_f0(y[:, 0], 440.0, 2.0, 4.0), score.measure_f0(y[:, 0], 352.0, 25.0, 4.0)
    assert abs(early - 440.0) < 0.01 and abs(late - 352.0) < 0.05, (early, late)  # 0.8: 3.9 semitones down


@test
def the_chorus_chord_holds_still():
    x = rendered("chorus").data
    env = envelope(x[dsp.samples(13.5) : dsp.samples(15.5)], 0.01)
    assert np.std(env) / np.mean(env) < 0.08
    assert rms_db(x, 13.0, 15.5) > rms_db(x, 2.0, 12.0)  # the Four in One is the loudest moment


@test
def manimgx_plays_a_cue_at_its_offset():
    import manimgx as m
    import soundfile as sf

    m.config.frame_rate = 30
    m.config.simulation_rate = 30
    data = score.encode(rendered("st_hue").data)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "st_hue.flac"
        p.write_bytes(data)
        ref, rate = sf.read(str(p), dtype="float32", always_2d=True)

        class Hue(m.Scene):
            def construct(self) -> None:
                self.add(m.Square(side_length=2.0))
                self.add_sound(m.Sound(p), time_offset=0.5)
                self.wait(3.6)

        film = Hue().render()
        track = film.soundtrack()
        assert rate == SR and track is not None and track.shape[1] == 2
        assert abs(film.frame_count / film.fps - 3.6) < 0.05
        i = dsp.samples(0.5)
        assert np.max(np.abs(track[:i])) == 0.0  # silent until the cue
        assert np.max(np.abs(track[i : i + len(ref)] - ref)) < 1e-6


if "--all" in sys.argv:

    @test
    def written_files_pass_the_checks():
        """The files rendered by tools/render_score.py, checked as written (skipped if absent)."""
        import types

        found = 0
        for name in MINE:
            p = score.path(name)
            if not p.is_file():
                continue
            found += 1
            for c in score.check(name, p):
                if not c.ok and c.check == "seam":  # the RMS clause is waived where the score starts a note at 0
                    flag = types.SimpleNamespace(onset_at_zero=score.build(name).onset_at_zero, linear_error=0.0)
                    c = next(k for k in score.check(name, p, flag) if k.check == "seam")
                assert c.ok, (name, c.check, c.detail)
        print(f"   checked {found} written file(s)")

    @test
    def every_cue_renders_and_passes():
        for name in MINE:
            out = rendered(name)
            c = score.spec(name)
            n = dsp.samples(c.seconds)
            assert len(out.data) == n, name
            level = out.lufs if out.mode == "integrated" else out.max_momentary
            assert abs(level + 20.0) <= 0.3 and out.true_peak <= -1.0, (name, level, out.true_peak)
            assert out.linear_error <= 1e-6, (name, out.linear_error)
            assert np.all(np.isfinite(out.data))


if __name__ == "__main__":
    ok = sum(1 for _, passed, _ in RESULTS if passed)
    for name, passed, info in RESULTS:
        print(f"{'PASS' if passed else 'FAIL'} {name}: {info if passed else ''}")
        if not passed:
            print(info)
    print(f"\n{ok}/{len(RESULTS)} tests passed")
    sys.exit(0 if ok == len(RESULTS) else 1)
