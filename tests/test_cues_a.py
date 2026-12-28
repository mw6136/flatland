"""Tests of the music cue builders A, flatland.synth.cues_a (docs/sound.md § 4.2, § 4.3, § 4.10,
§ 4.11, § 9).

Run: python tests/test_cues_a.py   (plain asserts; prints a summary, exits 1 on a failure)

Checks every score string against its meter, the shared helpers, the theme's placement, the
registry (all 18 cues built here and nowhere else), builds and processes the short cues and the
cheapest bed through the engine's pipeline with the numbers of § 9 (length, loudness, true peak,
seam, linear render, hit, pitch, channels), checks the files `tools/render_score.py` wrote (when
present), and renders a two-second ManimGX scene (no output path) that plays a cue at an offset
and finds it sample-exact in the soundtrack.
"""

from __future__ import annotations

import math
import sys
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from flatland.synth import SR, cues_a, dsp, dynamics, score  # noqa: E402
from flatland.synth.notation import hz, parse, total_beats  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []
MINE = sorted(n for n, m in score.OWNER.items() if m == "flatland.synth.cues_a")
OUTPUTS: dict[str, score.Output] = {}


def test(fn):
    """Run a test function now and record its result."""
    t0 = time.perf_counter()
    try:
        fn()
        RESULTS.append((fn.__name__, True, f"{time.perf_counter() - t0:.1f} s"))
    except Exception:  # noqa: BLE001
        RESULTS.append((fn.__name__, False, traceback.format_exc(limit=5)))
    return fn


def render(name: str) -> score.Output:
    """Build and process a cue once per run."""
    if name not in OUTPUTS:
        OUTPUTS[name] = score.render(name)
    return OUTPUTS[name]


def band_energy(x: np.ndarray, t0: float, t1: float, lo: float, hi: float) -> float:
    """Energy of the mono sum between lo and hi Hz in [t0, t1) seconds."""
    seg = np.asarray(x[dsp.samples(t0) : dsp.samples(t1)]).mean(axis=1)
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    f = np.fft.rfftfreq(len(seg), 1.0 / SR)
    return float(spec[(f >= lo) & (f < hi)].sum())


def peak_hz(x: np.ndarray, t0: float, t1: float, lo: float = 30.0, hi: float = 4000.0) -> float:
    """The strongest frequency of the mono sum in [t0, t1) between lo and hi Hz."""
    seg = np.asarray(x[dsp.samples(t0) : dsp.samples(t1)]).mean(axis=1)
    size = dsp.fast_len(8 * len(seg))
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), size))
    f = np.fft.rfftfreq(size, 1.0 / SR)
    band = (f >= lo) & (f < hi)
    return float(f[band][np.argmax(spec[band])])


# ── the scores of § 4 ───────────────────────────────────────────────────────────────────────


@test
def score_strings_pass_their_bar_checks():
    a = cues_a
    checks = [
        (a.THEME_MELODY, "3/4", 16, 39), (a.HOME_TUNE, "3/4", 16, 39), (a.HOME_HEAD, "3/4", 2, 6),
        (a.WOMEN_LINE, "3/4", 24, 26), (a.ISO_OSTINATO, "3/4", 4, 10), (a.ISO_TURN, "3/4", 4, 13),
        (a.ISO_MARCH, "3/4", 8, 20), (a.IRREG_BASS, "7/8", 1, 3), (a.IRREG_TUNE, "7/8", 4, 14),
        (a.CARD_FLAT, "3/4", 3, 7), (a.CARD_COLOR, "3/4", 3, 7), (a.CARD_CHANT, "2/4", 2, 4),
        (a.CARD_STRANGER, "3/4", 3, 10), (a.CARD_LATE, "3/4", 3, 5), (a.SPACE_MELODY, "6/4", 8, 21),
        (a.SEDITION_A, "6/8", 8, 30), (a.LINE_CHANT, "2/4", 8, 15),
    ]
    beats = {"3/4": 3.0, "7/8": 3.5, "2/4": 2.0, "6/4": 6.0, "6/8": 3.0}
    for text, meter, bars, count in checks:
        ev = parse(text, meter)
        assert len(ev) == count, (text[:30], len(ev), count)
        assert abs(total_beats(text) - bars * beats[meter]) < 1e-9, (text[:30], total_beats(text))
    for _, figure in a.CIRCLE_FIGURES:
        assert len(parse(figure, "3/4")) == 6
    gliss = parse(a.TITLE_GLISSANDO)
    assert len(gliss) == 15 and abs(gliss[-1].start * 0.2 - 0.70) < 1e-9  # the last note 50 ms before the hit
    assert [m for e in gliss for m in e.pitches] == sorted(m for e in gliss for m in e.pitches)
    assert len(a.THEME_HARMONY) == 16 and len(a.HOME_HARMONY) == 16
    assert [len(c.split()) for c in a.SPACE_CHORDS] == [9, 7, 7, 8, 8, 8, 8, 7] and len(a.SPACE_A7.split()) == 8
    assert all(len(r.split()) == 12 for r in a.SPACE_ARPEGGIOS)
    for row in a.SPACE_ARPEGGIOS:  # each arpeggio rises
        m = [hz(n) for n in row.split()]
        assert all(b > c for b, c in zip(m[1:], m[:-1]))


@test
def every_cue_of_this_module_is_built_here():
    built = score.builders()
    assert len(MINE) == 18
    for name in MINE:
        assert name in built and score.found_in(name).endswith("cues_a"), name
        assert callable(getattr(cues_a, f"build_{name}"))


# ── helpers ─────────────────────────────────────────────────────────────────────────────────


@test
def helpers_levels_curves_tiles_soft_attacks():
    assert abs(cues_a.db(-6.0) - 0.501187) < 1e-6 and cues_a.db(0.0) == 1.0
    assert abs(cues_a.spread(9) + 9.542425) < 1e-6 and cues_a.spread(1) == 0.0
    t = dsp.t_axis(dsp.samples(3.0))
    c = cues_a.curve(t, [(0.5, 0.0), (1.5, 1.0), (2.5, 0.25)])
    assert c[0] == 0.0 and abs(c[dsp.samples(1.5)] - 1.0) < 1e-9 and abs(c[-1] - 0.25) < 1e-12
    assert np.all(np.diff(c[dsp.samples(0.5) : dsp.samples(1.5)]) >= 0)  # cosine segments are monotonic
    x = np.arange(10.0)
    g = cues_a.tile(x)(35)
    assert len(g) == 35 and np.array_equal(g[10:20], x) and g[34] == 4.0
    s = cues_a.soft(np.ones(1000), 480 / SR)
    assert s[0] == 0.0 and abs(s[240] - 0.5) < 1e-9 and np.all(s[480:] == 1.0)
    a1 = cues_a.held(220.0, 1.0, 0.2, 0.3, 7)
    assert cues_a.held(220.0, 1.0, 0.2, 0.3, 7) is a1 and len(a1) == dsp.samples(1.3)  # cached, dur + release
    cues_a.held.cache_clear()


@test
def line_places_humanized_notes():
    tr = dsp.Track(6.0, tail=3.0)
    end = cues_a.line(tr, cues_a.CARD_FLAT, 0.5, 84.0, name="_t", k=1)
    assert abs(end - (0.5 + 9 * 60.0 / 84.0)) < 1e-12 and tr.events == 7
    y = tr.finish()
    first = int(np.argmax(np.abs(y[:, 1]) > 1e-4))
    assert abs(first - dsp.samples(0.5)) <= 2  # the first note is exact (its attack ramp starts at 0)
    tr2 = dsp.Track(6.0, tail=3.0)
    cues_a.line(tr2, cues_a.CARD_FLAT, 0.5, 84.0, name="_t", k=1)
    assert np.array_equal(tr2.finish(), y)  # seeded: the same k repeats exactly


@test
def recurring_sounds_pitch_and_shape():
    tone = cues_a.point_tone(4.0)
    assert abs(np.max(np.abs(tone)) - 1.0) < 1e-12 and abs(tone[0]) < 1e-12
    f = score.measure_f0(tone, cues_a.POINT_HZ, start=0.5, length=3.0)
    assert abs(1200 * math.log2(f / cues_a.POINT_HZ)) < 0.05 and abs(cues_a.POINT_HZ - 587.3333) < 1e-3
    low = cues_a.low_tone(2.0)
    assert abs(score.measure_f0(low, hz("D2"), length=1.8) - hz("D2")) < 0.01
    gl = cues_a.glass("_t", 3, 2.0, rate=8.0)
    assert gl.shape == (dsp.samples(2.0), 2) and abs(np.max(np.abs(gl)) - 1.0) < 1e-12
    assert np.max(np.abs(gl[:, 0] - gl[:, 1])) > 0.1  # panned: a stereo image, not mono
    sh = cues_a.shimmer("_t", 1, 2.0)
    spec = np.abs(np.fft.rfft(sh.mean(axis=1)))
    freqs = np.fft.rfftfreq(len(sh), 1.0 / SR)
    tops = sorted(freqs[np.argsort(spec)[-200:]])
    for fr in cues_a.SHIMMER_HZ:  # the energy sits on the three resonances
        assert min(abs(t - fr) for t in tops) < 5.0, fr
    th = cues_a.thump("_t", 3)
    assert abs(np.max(np.abs(th)) - 1.0) < 1e-12 and len(th) == dsp.samples(0.45)
    br = cues_a.noise_hit("_t", 4, 1000.0, 5000.0, 0.06)
    assert np.sqrt(np.mean(br[-2400:] ** 2)) < 1e-2 * np.sqrt(np.mean(br[:2400] ** 2))  # it decays


@test
def theme_places_the_chosen_voices():
    spb = 60.0 / cues_a.THEME_BPM
    full = cues_a.theme_parts("card_flat", seconds=10.0)
    end = cues_a.theme(full, 0.25, name="_t", bars=range(2))
    assert abs(end - (0.25 + 6 * spb)) < 1e-12
    assert (full.melody.events, full.bass.events, full.dyads.events, full.pad.events) == (6, 2, 8, 4)
    one = dsp.Track(10.0)
    cues_a.theme(cues_a.ThemeParts(one, None, None, None), 0.25, name="_t", bars=range(2), voices=("melody",))
    assert one.events == 6 and np.array_equal(one.finish(), full.melody.finish())
    major = cues_a.theme_parts("card_flat", seconds=10.0)
    cues_a.theme(major, 0.0, name="_t", bars=[15], final_major=True, voices=("dyads",))
    y = major.dyads.finish()
    assert abs(peak_hz(y, 0.7, 2.1, 160.0, 200.0) - hz("F#3")) < 1.0  # D major's third, F#3 (not F3)
    cues_a.held.cache_clear()


# ── cues through the pipeline (§ 9) ─────────────────────────────────────────────────────────

SHORT = ("st_title", "part_one", "part_two", "card_flat", "card_color", "card_line", "card_stranger",
         "card_space", "card_point", "card_late")


@test
def short_cues_meet_the_acceptance_numbers():
    for name in SHORT:
        out = render(name)
        c = score.spec(name)
        assert out.data.shape == (dsp.samples(c.seconds), 2), name
        assert abs(out.lufs - score.TARGET) <= 0.3, (name, out.lufs)  # all are 3 s or longer
        assert out.true_peak <= score.CEILING, (name, out.true_peak)
        assert np.all(np.isfinite(out.data)) and float(np.max(np.abs(out.data.mean(axis=0)))) < 1e-4, name
        assert float(np.max(np.abs(out.data[-48:]))) < 0.02, name  # ends faded


@test
def st_title_lands_its_hit():
    out = render("st_title")
    x = out.data
    hit = score.spec("st_title").hit
    before = band_energy(x, hit - 0.06, hit - 0.005, 25.0, 200.0)
    after = band_energy(x, hit + 0.005, hit + 0.06, 25.0, 200.0)
    assert after > 100.0 * before  # the bell's low partials start at the hit
    mom = dynamics.momentary(x)
    assert int(np.argmax(mom)) * 0.1 <= hit <= int(np.argmax(mom)) * 0.1 + 0.4  # the loudest window holds it


@test
def part_cards_end_as_the_plan_says():
    one = render("part_one").data
    assert abs(peak_hz(one, 11.8, 12.8, 60.0, 600.0) - hz("A3")) < 2.0  # the single A3
    two = render("part_two").data
    assert abs(peak_hz(two, 6.2, 7.3, 300.0, 900.0) - cues_a.POINT_HZ) < 1.0  # the point
    assert abs(peak_hz(two, 14.0, 15.5, 40.0, 200.0) - hz("D2")) < 1.5  # the low tone of the fourth frame


@test
def card_point_is_the_point():
    x = render("card_point").data
    assert np.max(np.abs(x[:, 0] - x[:, 1])) < 1e-7  # no extent: no stereo difference
    f = score.measure_f0(x[dsp.samples(2.0) : dsp.samples(5.0), 0], cues_a.POINT_HZ, start=0.0, length=2.9)
    assert abs(f - cues_a.POINT_HZ) < 0.05


@test
def bed_iso_loops_seamlessly():
    name = "bed_iso"
    out = render(name)
    x = out.data
    assert len(x) == score.period(name) == 2_880_000
    assert out.linear_error <= 1e-6 and out.onset_at_zero
    d = np.max(np.abs(np.diff(x, axis=0)), axis=1)
    assert np.max(np.abs(x[0] - x[-1])) <= np.quantile(d, 0.9999)
    assert abs(dynamics.lufs(x, loop=True) - score.TARGET) <= 0.3 and out.true_peak <= score.CEILING
    assert out.true_peak < score.LIMIT_AT  # the arrangement keeps the limiter idle (see build_bed_iso)


ONSET_AT_ZERO: dict[str, bool] = {}
"""Each loop's `Render.onset_at_zero`, as the builders state it (the files cannot tell)."""


@test
def beds_build_one_period_each():
    for name in ("bed_plane", "bed_home", "bed_women", "bed_circles", "bed_irreg"):
        r = score.build(name)
        assert r.onset_at_zero and r.room in ("parlor", "hall")
        ONSET_AT_ZERO[name] = r.onset_at_zero
        for key, tr in r.stems.items():
            assert isinstance(tr, dsp.Track) and tr.loop and tr.n == score.period(name), (name, key)
        cues_a.held.cache_clear()


@test
def written_files_pass_the_checks():
    """The files tools/render_score.py wrote, checked as written (absent files are skipped).

    A file alone cannot say whether its score puts an onset at time 0, which exempts a loop's
    seam from the 3 dB RMS rule of § 9; `tools/render_score.py` passes it from the build, and so
    does this test (the folded-versus-linear comparison needs the build too: it ran there).
    """
    from types import SimpleNamespace

    present = [n for n in MINE if score.path(n).is_file()]
    for name in present:
        out = None
        if score.spec(name).kind == "loop":
            onset = ONSET_AT_ZERO.get(name)
            if onset is None:
                onset = OUTPUTS[name].onset_at_zero if name in OUTPUTS else score.build(name).onset_at_zero
            out = SimpleNamespace(onset_at_zero=onset, linear_error=0.0)  # "linear" ran in the render
        for c in score.check(name, score.path(name), out):
            assert c.ok, (name, c.check, c.detail)
    print(f"  ({len(present)} of {len(MINE)} files present and checked)")


# ── ManimGX plays a cue ─────────────────────────────────────────────────────────────────────


@test
def manimgx_plays_a_cue_at_its_offset():
    import manimgx as m
    import soundfile as sf

    m.config.frame_rate = 30
    m.config.simulation_rate = 30
    out = render("card_point")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "card_point.flac"
        p.write_bytes(score.encode(out.data))
        ref, rate = sf.read(str(p), dtype="float32", always_2d=True)

        class Plays(m.Scene):
            def construct(self) -> None:
                self.add(m.Circle(radius=1.0))
                self.add_sound(m.Sound(p), time_offset=0.5)
                self.wait(2.0)

        film = Plays().render()
        track = film.soundtrack()
        assert rate == SR and track is not None and track.shape[1] == 2
        assert abs(film.frame_count / film.fps - 2.0) < 0.05
        i = dsp.samples(0.5)
        k = min(len(track) - i, dsp.samples(1.4))
        assert np.max(np.abs(track[:i])) < 1e-7  # silence before the offset
        assert np.max(np.abs(track[i : i + k] - ref[:k])) < 1e-6  # the cue, sample-exact


if __name__ == "__main__":
    ok = sum(1 for _, passed, _ in RESULTS if passed)
    for name, passed, info in RESULTS:
        print(f"{'PASS' if passed else 'FAIL'} {name}: {info if passed else ''}")
        if not passed:
            print(info)
    print(f"\n{ok}/{len(RESULTS)} tests passed")
    sys.exit(0 if ok == len(RESULTS) else 1)
