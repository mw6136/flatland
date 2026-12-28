"""Tests of the effect builders, flatland.synth.effects (docs/sound.md § 6, § 9).

Run: python tests/test_effects.py [--quick]   (plain asserts; prints a summary, exits 1 on a failure)

Builds every effect of § 6 and checks it numerically: the registry, the rooms § 6 names, lengths
and periods, what each recipe promises (event counts, bands, pitches, glides, envelopes, the
balance of the parts), loops seamless and periodic, determinism, the seam helper, and the
parametric effects of § 6.3 with their speed; runs every effect through the pipeline in memory
(`score.process`: § 9's length, loudness, true peak, sanity, and seams); and renders a short
ManimGX scene (`Scene().render()`, no output path) that plays effect files, written to a
temporary folder, and the scene-time effects. `--quick` runs the pipeline on the one-shots and
three short loops only.
"""

from __future__ import annotations

import math
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from flatland.sfx import EFFECTS  # noqa: E402
from flatland.synth import SR, Render, dsp  # noqa: E402
from flatland.synth import dynamics as dyn  # noqa: E402
from flatland.synth import effects as fx  # noqa: E402
from flatland.synth import score  # noqa: E402
from flatland.synth.dsp import Track  # noqa: E402

QUICK = "--quick" in sys.argv
RESULTS: list[tuple[str, bool, str]] = []
BUILT: dict[str, Render] = {}
DRY: dict[str, np.ndarray] = {}

ROOMS = {
    "murmur": ("parlor", 0.2), "crowd": ("hall", 0.4), "chirps": ("line", 0.2), "buzz": ("none", 0.0),
    "carnage": ("hall", 0.45), "warcry": ("line", 0.3), "clamor": ("hall", 0.35), "applause": ("hall", 0.35),
    "door": ("cell", 0.3), "door_soft": ("hall", 0.5), "point_flare": ("none", 0.0),
    **{f"ping{k}": ("space", 0.3) for k in (1, 2, 4, 6, 8, 16)},
}
"""The rooms § 6 states (or, for clamor, door and the applause, the typical wet of § 5.5); every
other effect uses the street at 0.2."""


def test(fn):
    """Run a test function now and record its result."""
    t0 = time.perf_counter()
    try:
        fn()
        RESULTS.append((fn.__name__, True, f"{time.perf_counter() - t0:.1f} s"))
    except Exception:  # noqa: BLE001
        RESULTS.append((fn.__name__, False, traceback.format_exc(limit=5)))
    return fn


# ── analysis helpers ────────────────────────────────────────────────────────────────────────


def db(x: float) -> float:
    return 10.0 * math.log10(max(x, 1e-30))


def mono(y: np.ndarray) -> np.ndarray:
    return y.mean(axis=1) if y.ndim == 2 else y


def seg(y: np.ndarray, t0: float, t1: float) -> np.ndarray:
    return y[dsp.samples(t0) : dsp.samples(t1)]


def power(y: np.ndarray) -> float:
    return float(np.mean(np.square(y)))


def band_fraction(y: np.ndarray, lo: float, hi: float) -> float:
    """The fraction of the power between lo and hi Hz."""
    x = mono(y)
    p = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    return float(np.sum(p[(f >= lo) & (f <= hi)]) / (np.sum(p) + 1e-30))


def peak_freq(y: np.ndarray, lo: float, hi: float) -> float:
    """The frequency of the strongest spectral peak between lo and hi Hz (Hann window, 4× zero
    padding, parabolic interpolation)."""
    x = mono(y) * np.hanning(len(mono(y)))
    size = dsp.fast_len(4 * len(x))
    p = np.abs(np.fft.rfft(x, size))
    f = np.fft.rfftfreq(size, 1.0 / SR)
    band = np.flatnonzero((f >= lo) & (f <= hi))
    k = int(band[np.argmax(p[band])])
    a, b, c = np.log(p[k - 1 : k + 2] + 1e-30)
    shift = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    return float((k + shift) * SR / size)


def mean_freq(y: np.ndarray, lo: float, hi: float) -> float:
    """The power-weighted mean frequency between lo and hi Hz: the carrier of a sinusoidal FM
    (whose spectral peaks sit near the extremes of the swing)."""
    x = mono(y)
    p = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    band = (f >= lo) & (f <= hi)
    return float(np.sum(f[band] * p[band]) / np.sum(p[band]))


def centroid(y: np.ndarray) -> float:
    x = mono(y)
    p = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    return float(np.sum(f * p) / (np.sum(p) + 1e-30))


def dry(r: Render) -> np.ndarray:
    """A Render's dry mix: its stems finished and summed at the table's length."""
    c = score.spec(r.name)
    n = dsp.samples(c.seconds)
    out = np.zeros((n, 2))
    for s in r.stems.values():
        y = s.finish() if isinstance(s, Track) else dsp.stereo(np.asarray(s, dtype=np.float64))
        k = min(n, len(y))
        out[:k] += y[:k]
    return out


def loud(x: np.ndarray, loop: bool = False) -> float:
    return fx._loudness(x, loop)


# ── the registry, rooms, and lengths ────────────────────────────────────────────────────────


@test
def registry_rooms_and_lengths():
    built = score.builders()
    mine = [n for n in EFFECTS if score.found_in(n) == "flatland.synth.effects"]
    assert len(EFFECTS) == 55 and len(mine) == 55, (len(EFFECTS), len(mine))
    assert set(fx.BUILDERS) == {*(f"tap{k}" for k in (1, 2, 3, 4)), "pulse1", "pulse2", "pulse3",
                                *(f"ping{k}" for k in (1, 2, 4, 6, 8, 16))}
    for name in EFFECTS:
        r = score.build(name)
        assert isinstance(r, Render) and r.name == name and r.stems
        room, wet = ROOMS.get(name, ("street", 0.2))
        assert (r.room, r.wet) == (room, wet), (name, r.room, r.wet)
        assert r.compress is None and not r.sends, name  # effects are not compressed
        c = EFFECTS[name]
        n = dsp.samples(c.seconds)
        for key, s in r.stems.items():
            if isinstance(s, Track):
                assert s.n == n and s.loop == (c.kind == "loop"), (name, key)
            else:
                assert s.ndim == 2 and s.shape[1] == 2, (name, key)
                assert (len(s) == n) if c.kind == "loop" else (len(s) <= n), (name, key, len(s), n)
        BUILT[name] = r
        DRY[name] = dry(r)
        assert np.all(np.isfinite(DRY[name])) and np.max(np.abs(DRY[name])) > 0, name


# ── loops ───────────────────────────────────────────────────────────────────────────────────


@test
def loops_are_seamless_and_periodic():
    loops = [n for n, c in EFFECTS.items() if c.kind == "loop"]
    assert len(loops) == 12
    for name in loops:
        y = DRY[name]
        n = dsp.samples(EFFECTS[name].seconds)
        assert len(y) == n and n % 6 == 0, name
        steps = np.max(np.abs(np.diff(y, axis=0)), axis=1)
        seam = float(np.max(np.abs(y[0] - y[-1])))
        assert seam <= float(np.quantile(steps, 0.9999)), (name, seam)
        w = dsp.samples(0.05)
        rms_db = db(power(y[:w]) / max(power(y[-w:]), 1e-30))
        assert abs(rms_db) < 3.0, (name, rms_db)
        peak = float(np.max(np.abs(y)))
        for s in BUILT[name].stems.values():
            if isinstance(s, Track):
                assert s.fold_error <= 1e-9 * peak and s.periodicity_error <= 1e-9 * peak, (name, s.fold_error,
                                                                                          s.periodicity_error)
    # an event loop folds exactly: the fold equals the sum of the periods of the unfolded render
    tr = Track(2.0, loop=True)
    fx.chirp_field(tr, 2.0, 40.0, (2400.0, 3600.0), (3800.0, 5600.0), np.random.default_rng(3))
    tr.place(fx.chirp_wave(2600.0, 4200.0, 0.06, 40.0), 1.98)  # one chirp across the seam
    tr.finish()
    assert tr.fold_error < 1e-12 and tr.events > 40
    # the voices fold at 8 kHz and upsample circularly: seamless at full rate
    v = fx.voices_samples(fx.Voices(count=4), 4.0, np.random.default_rng(5), loop=True)
    steps = np.max(np.abs(np.diff(v, axis=0)), axis=1)
    assert np.max(np.abs(v[0] - v[-1])) <= np.quantile(steps, 0.999)


# ── recipes of § 6.1 ────────────────────────────────────────────────────────────────────────


@test
def ambience_recipes():
    rain, far = BUILT["rain"], BUILT["rain_far"]
    assert abs(rain.stems["drops"].events - 60 * 30) < 5 * math.sqrt(1800), rain.stems["drops"].events
    assert abs(far.stems["drops"].events - 25 * 30) < 5 * math.sqrt(750), far.stems["drops"].events
    bed = rain.stems["bed"].finish()
    assert np.allclose(np.sqrt(np.mean(bed**2, axis=0)), 0.35, rtol=0.05)  # RMS 0.35 per channel
    assert abs(np.corrcoef(bed[:, 0], bed[:, 1])[0, 1]) < 0.02  # independent per channel
    assert band_fraction(DRY["rain_far"], 2500.0, 24000.0) < 0.5 * band_fraction(DRY["rain"], 2500.0, 24000.0)
    for name, cut in (("murmur", 2500.0), ("crowd", 2000.0)):
        y = DRY[name]
        assert 350.0 < centroid(y) < 900.0, (name, centroid(y))
        assert band_fraction(y, 4000.0, 24000.0) < 1e-6, name  # synthesized below 3.6 kHz
        assert band_fraction(y, 80.0, 2.0 * cut) > 0.97, name
    chirps = DRY["chirps"]
    assert band_fraction(chirps, 2200.0, 6500.0) > 0.9
    corr = np.corrcoef(chirps[:, 0], chirps[:, 1])[0, 1]
    assert corr < 0.8, corr  # spread over the line: uniform constant-power pans give 2/π = 0.64
    fog = DRY["fog"]
    assert band_fraction(fog, 100.0, 2000.0) > 0.9
    env = [power(seg(fog, a, a + 1.0)) for a in np.arange(0.0, 30.0, 1.0)]
    swing = db(max(env) / min(env))
    assert 2.5 < swing < 7.0, swing  # ±25 % with a 10 s period: 4.4 dB peak to trough
    assert abs(np.corrcoef(fog[:, 0], fog[:, 1])[0, 1]) < 0.05
    sand = DRY["sand"]
    assert band_fraction(sand, 2000.0, 14000.0) > 0.85 and np.corrcoef(sand[:, 0], sand[:, 1])[0, 1] > 0.9
    buzz = DRY["buzz"]
    assert abs(mean_freq(buzz, 120.0, 230.0) - 170.0) < 1.0, mean_freq(buzz, 120.0, 230.0)  # jitter ±3 %, ±1.5 %
    assert band_fraction(buzz, 3500.0, 24000.0) < 1e-3  # 4th-order low-pass at 1.8 kHz
    hum = DRY["peacecry"]
    assert abs(mean_freq(hum, 200.0, 270.0) - 2797.0 / 12.0) < 0.3, mean_freq(hum, 200.0, 270.0)  # B♭3, quantized
    assert 200.0 < centroid(hum) < 320.0, centroid(hum)  # soft and dark (measured 241 Hz in § 6.1)
    unseen = DRY["unseen"]
    spec = np.abs(np.fft.rfft(mono(unseen)))
    f = np.fft.rfftfreq(len(unseen), 1.0 / SR)
    a55, a110, a165 = (spec[np.argmin(np.abs(f - hz))] for hz in (55.0, 110.0, 165.0))
    assert abs(a110 / a55 - 0.45) < 0.02 and abs(a165 / a55 - 0.12) < 0.01, (a110 / a55, a165 / a55)
    parts = BUILT["carnage"].stems
    for key, want in (("rumble", -20.0), ("snaps", -23.0), ("cries", -30.0)):
        assert abs(loud(parts[key], True) - want) < 0.05, (key, loud(parts[key], True))
    parts = BUILT["warcry"].stems
    assert abs(loud(parts["chirps"], True) - loud(parts["roar"], True)) < 0.05
    assert band_fraction(parts["chirps"], 1100.0, 3200.0) > 0.8


# ── recipes of § 6.2 ────────────────────────────────────────────────────────────────────────


@test
def one_shot_recipes():
    y = DRY["feel"]
    assert band_fraction(y, 900.0, 8000.0) > 0.85  # the band's 2nd-order edges leak above 4 kHz
    assert power(seg(y, 0.0, 0.1)) < 0.2 * power(seg(y, 1.0, 2.0)) and power(seg(y, 2.9, 3.0)) < 0.1 * power(seg(y, 1.0, 2.0))
    env = np.sqrt(np.mean(seg(mono(y), 0.4, 2.4).reshape(-1, 480) ** 2, axis=1))  # 10 ms steps
    ripple = np.abs(np.fft.rfft(env - env.mean()))
    assert abs(np.argmax(ripple) * 100.0 / len(env) - 8.0) < 0.6  # the 8 Hz ripple
    snap = DRY["snap"]
    assert abs(peak_freq(snap, 2500.0, 4000.0) - 3100.0) < 30.0 and abs(peak_freq(snap, 80.0, 200.0) - 120.0) < 5.0
    assert np.argmax(np.abs(mono(snap))) < dsp.samples(0.012)  # the crack leads
    assert BUILT["shatter"].stems["glass"].events == 20
    sh = DRY["shatter"]
    assert power(seg(sh, 0.0, 0.3)) > power(seg(sh, 0.3, 0.6)) > power(seg(sh, 1.0, 1.8))  # thinning out
    cl = DRY["clamor"]
    assert power(seg(cl, 2.0, 6.0)) > 10 * power(seg(cl, 0.0, 0.4)) and power(seg(cl, 7.8, 8.0)) < 0.05 * power(seg(cl, 2.0, 6.0))
    for key, want in (("hiss", -20.0), ("hoots", -23.0), ("crowd", -26.0)):
        assert abs(loud(BUILT["clamor"].stems[key]) - want) < 0.05, key
    ap = DRY["applause"]
    assert band_fraction(ap, 500.0, 10000.0) > 0.85
    assert power(seg(ap, 0.0, 0.3)) < 0.25 * power(seg(ap, 1.0, 3.5)) and power(seg(ap, 5.6, 6.0)) < 0.05 * power(seg(ap, 1.0, 3.5))
    ch = DRY["chirrup"]
    lo_l, lo_r = (band_fraction(ch[:, c : c + 1], 350.0, 560.0) * power(ch[:, c]) for c in (0, 1))
    hi_l, hi_r = (band_fraction(ch[:, c : c + 1], 700.0, 1100.0) * power(ch[:, c]) for c in (0, 1))
    assert lo_l > 5 * lo_r and hi_r > 5 * hi_l  # the bass mostly left, the tenor mostly right
    for name, f0, strikes in (("bell", 1318.51, (0.0, 0.35, 0.70, 1.05)), ("herald", 880.0, (0.0, 0.5, 1.0))):
        y = mono(DRY[name])
        if name == "bell":
            assert abs(peak_freq(DRY[name], 0.9 * f0, 1.1 * f0) / f0 - 1.0) < 0.003, name
        else:  # the crier's bell swings: +10 cents, then -10 cents
            for (t0, t1), cents in (((0.01, 0.45), 10.0), ((0.51, 0.95), -10.0)):
                got = 1200.0 * math.log2(peak_freq(seg(DRY[name], t0, t1), 0.97 * f0, 1.03 * f0) / f0)
                assert abs(got - cents) < 3.0, (name, cents, got)
        e = np.sqrt(np.mean(y[: dsp.samples(1.5)].reshape(-1, 240) ** 2, axis=1))  # 5 ms steps
        rises = np.flatnonzero(np.diff(e, prepend=0.0) > 0.25 * np.max(np.diff(e, prepend=0.0)))  # silence before 0
        onsets = [rises[0]] + [b for a, b in zip(rises[:-1], rises[1:]) if b - a > 10]
        assert len(onsets) == len(strikes), (name, onsets)
        assert all(abs((o - 1) * 0.005 - s) < 0.02 for o, s in zip(onsets, strikes)), (name, onsets)
    gt = BUILT["glass_turn"].stems
    assert abs(peak_freq(gt["knock"], 250.0, 400.0) - 320.0) < 5.0 and abs(loud(gt["knock"]) - loud(gt["sand"]) - 6.0) < 0.05
    pr = DRY["presence"]
    assert abs(peak_freq(pr, 30.0, 100.0) - 55.0) < 1.5
    hi = [power(seg(pr, a, a + 0.2)) for a in np.arange(0.0, 3.4, 0.2)]
    assert 0.4 <= 0.2 * int(np.argmax(hi)) <= 1.2  # the breath peaks near 0.8 s
    ar, de = DRY["arrive"], DRY["depart"]
    # a point is silent: the section's radius grows like sqrt(t) from the pole, so only its first
    # (arrive) or last (depart) 30 ms are near silence
    assert power(seg(ar, 1.6, 2.0)) > 100 * power(seg(ar, 0.0, 0.03)) and power(seg(de, 0.5, 0.9)) > 100 * power(seg(de, 2.47, 2.5))
    # the pitch follows the radius, 520 Hz at a point to 1040 Hz at full size (720 Hz in 0.05 to 0.25 s)
    assert peak_freq(seg(ar, 0.05, 0.25), 500.0, 1100.0) < peak_freq(seg(ar, 1.8, 2.1), 500.0, 1100.0) - 250.0
    assert peak_freq(seg(de, 2.25, 2.45), 500.0, 1100.0) < peak_freq(seg(de, 0.4, 0.7), 500.0, 1100.0) - 250.0
    assert abs(peak_freq(seg(ar, 1.9, 2.2), 900.0, 1100.0) - 1040.0) < 10.0  # full size: 1040 Hz
    for k, f0 in fx.PULSE_NOTES.items():
        y = DRY[f"pulse{k}"]
        assert abs(peak_freq(seg(y, 0.1, 0.9), 0.85 * f0, 1.15 * f0) / f0 - 1.0) < 0.01, k
        assert abs(peak_freq(seg(y, 0.0, 0.3), 35.0, 70.0) - 50.0) < 3.0, k
    lift = DRY["lift"]
    assert centroid(seg(lift, 2.2, 2.8)) > 1.5 * centroid(seg(lift, 0.2, 0.8))
    up, down = DRY["fold_up"], DRY["fold_down"]
    assert abs(peak_freq(seg(up, 0.0, 0.15), 250.0, 340.0) - 293.66) < 6.0
    assert abs(peak_freq(seg(up, 1.7, 2.0), 500.0, 680.0) - 587.33) < 8.0
    assert abs(peak_freq(seg(down, 1.7, 2.0), 250.0, 340.0) - 293.66) < 6.0
    wh = DRY["whoosh"]
    assert centroid(seg(wh, 0.8, 1.1)) > 1.5 * centroid(seg(wh, 0.1, 0.4))
    assert power(seg(wh, 0.5, 0.7)) > 5 * power(seg(wh, 0.0, 0.15))  # sin² envelope
    door, soft = DRY["door"], DRY["door_soft"]
    assert abs(peak_freq(door, 70.0, 120.0) - 90.0) < 3.0
    hf = np.sqrt(np.mean(np.square(dsp.fft_filter(mono(door), dsp.bandpass(1900.0, 3600.0, 4)))[: dsp.samples(0.2)].reshape(-1, 240), axis=1))
    assert abs(np.argmax(hf) * 0.005 - 0.09) < 0.02  # the latch 90 ms after the thunk
    assert band_fraction(soft, 2000.0, 24000.0) < 0.1 * band_fraction(door, 2000.0, 24000.0)
    lock = mono(DRY["lock"])
    hf = np.sqrt(np.mean(np.square(dsp.fft_filter(lock, dsp.bandpass(2500.0, 4000.0, 4)))[: dsp.samples(0.3)].reshape(-1, 240), axis=1))
    peaks = [i for i in range(1, len(hf) - 1) if hf[i] >= hf[i - 1] and hf[i] > hf[i + 1] and hf[i] > 0.3 * hf.max()]
    assert len(peaks) == 2 and abs((peaks[1] - peaks[0]) * 0.005 - 0.18) < 0.012, peaks
    assert abs(peak_freq(DRY["latch"], 1900.0, 2400.0) - 2140.0) < 15.0
    crash = DRY["crash"]
    assert BUILT["crash"].stems["crash"].events == 11 and 38.0 < peak_freq(crash, 30.0, 60.0) < 52.0
    boom = DRY["boom"]
    assert abs(peak_freq(boom, 25.0, 50.0) - 35.0) < 1.5 and abs(peak_freq(boom, 55.0, 85.0) - 70.0) < 2.0
    th = DRY["thunder"]
    assert power(seg(th, 5.0, 6.0)) < 10 ** (-1.2) * power(seg(th, 0.5, 1.5))
    assert band_fraction(seg(th, 1.0, 6.0), 20.0, 450.0) > 0.8
    gl = DRY["glide"]
    assert band_fraction(gl, 200.0, 4500.0) > 0.85 and power(seg(gl, 0.4, 0.6)) > 5 * power(seg(gl, 0.0, 0.1))
    st = DRY["stamp"]
    assert abs(peak_freq(st, 130.0, 200.0) - 160.0) < 4.0 and abs(peak_freq(st, 220.0, 300.0) - 260.0) < 4.0
    slap = dsp.fft_filter(mono(st), dsp.bandpass(1000.0, 6000.0, 4))
    assert band_fraction(seg(st, 0.0, 0.01), 1000.0, 6000.0) > 0.05  # the paper slap (6 dB under the thump, K-weighted)
    assert power(slap[: dsp.samples(0.015)]) > 30 * power(slap[dsp.samples(0.05) : dsp.samples(0.1)])  # and brief
    tick = DRY["tick"]
    assert abs(peak_freq(tick, 1000.0, 1500.0) - 1200.0) < 25.0 and abs(peak_freq(tick, 2500.0, 3300.0) - 2900.0) < 40.0
    plr = dyn.true_peak(tick) - dyn.max_momentary(tick)
    assert plr < 19.5, plr  # room for −20 LUFS under −1 dBTP
    assert BUILT["scuffle"].stems["scuffle"].events == 10
    for k, f0 in fx.PING_NOTES.items():
        assert abs(peak_freq(DRY[f"ping{k}"], 0.9 * f0, 1.1 * f0) / f0 - 1.0) < 0.002, k
    page = mono(DRY["page"])
    env = np.sqrt(np.mean(seg(page, 0.1, 0.7).reshape(-1, 96) ** 2, axis=1))  # 2 ms steps
    flutter = np.abs(np.fft.rfft(env - env.mean()))
    fr = np.fft.rfftfreq(len(env), 0.002)
    assert abs(fr[np.argmax(flutter[fr > 5.0]) + np.count_nonzero(fr <= 5.0)] - 25.0) < 2.0
    pain = DRY["pain"]
    assert peak_freq(seg(pain, 0.01, 0.05), 1000.0, 3500.0) > 2400.0 and abs(peak_freq(seg(pain, 0.26, 0.3), 1000.0, 3500.0) - 1240.0) < 120.0
    assert abs(peak_freq(seg(pain, 0.5, 1.0), 80.0, 150.0) - 110.0) < 2.0
    fl = DRY["point_flare"]
    for k in (2, 3, 4, 5):
        assert abs(peak_freq(fl, (k - 0.3) * 587.333, (k + 0.3) * 587.333) / (k * 587.333) - 1.0) < 0.001, k


# ── determinism, helpers, parametric effects ────────────────────────────────────────────────


@test
def builds_are_deterministic():
    for name in ("tick", "chirps", "murmur", "clamor", "applause", "sand"):
        assert np.array_equal(dry(score.build(name)), DRY[name]), name


@test
def seam_cut_finds_a_typical_seam():
    gen = np.random.default_rng(11)
    n = dsp.samples(4.0)
    y = np.zeros((n, 2))
    for at in gen.uniform(0.0, 4.0, 12):  # sparse bursts: a careless start can land on one
        dsp.place(y, fx.burst_samples(0.3, 1000.0, 4000.0, 0.04, gen), at, loop=True)
    y += 0.01 * gen.standard_normal((n, 2))
    c = fx.seam_cut(y)
    z = np.roll(y, -c, axis=0)
    w = dsp.samples(0.05)
    assert abs(db(power(z[:w]) / power(z[-w:]))) < 1.0
    steps = np.max(np.abs(np.diff(z, axis=0)), axis=1)
    assert np.max(np.abs(z[0] - z[-1])) <= np.median(steps) * 1.0001


@test
def parametric_effects_and_their_speed():
    def best(fn, *args, **kw):  # the best of three CPU times: the machine is shared
        times = []
        for _ in range(3):
            c0 = time.process_time()
            out = fn(*args, **kw)
            times.append(time.process_time() - c0)
        return out, min(times)

    timings = {}
    man, timings["chirp"] = best(fx.chirp_samples, "man", 0)
    woman = fx.chirp_samples("woman", 3)
    assert len(man) == dsp.samples(0.06) and len(woman) == dsp.samples(0.04)
    zc = lambda x: np.count_nonzero(np.diff(np.signbit(x)))  # noqa: E731
    assert zc(man[len(man) // 2 :]) > zc(man[: len(man) // 2])  # gliding upward
    hum, timings["peacecry 3 s"] = best(fx.peacecry_samples, 3.0)
    assert len(hum) == dsp.samples(3.0) and abs(mean_freq(hum[SR:], 200.0, 270.0) - 233.08) < 0.5
    near = dyn.momentary(dsp.stereo(fx.peacecry_samples(6.0, approach=True)))
    assert near[-1] - near[0] > 9.0, (near[0], near[-1])  # the Wife comes nearer: 12 dB and brighter
    loop = fx.peacecry_samples(12.0, loop=12.0)
    steps = np.abs(np.diff(loop))
    assert abs(loop[0] - loop[-1]) <= np.quantile(steps, 0.9999)
    R = 6.5 / 9.0
    h = np.linspace(R, 0.0, dsp.samples(2.5))
    sec, timings["section 2.5 s"] = best(fx.section_samples, h, R)
    assert abs(sec[0]) < 1e-12 and power(sec[-SR // 2 : -SR // 10]) > 100 * power(sec[: SR // 50])  # a point is silent
    assert abs(peak_freq(sec[-SR // 4 :], 900.0, 1100.0) - 1040.0) < 10.0
    brush = fx.glide_samples(1.0, np.random.default_rng(2))
    away, timings["glide_motion 1 s"] = best(fx.glide_motion, brush, away=True)
    near = fx.glide_motion(brush, away=False)
    q = SR // 4
    assert power(away[-q:, 1]) > 1.5 * power(away[-q:, 0]) and power(near[:q, 1]) > 1.5 * power(near[:q, 0])
    assert centroid(away[-q:]) < centroid(away[:q]) and centroid(near[-q:]) > centroid(near[:q])
    for k, v in timings.items():
        assert v < 0.25, (k, v)  # sound.md § 6.3: under 100 ms each (0.25 s of CPU on this shared machine)
    print("   parametric effects (best of 3, CPU):", ", ".join(f"{k} {1000 * v:.0f} ms" for k, v in timings.items()))


# ── the pipeline and § 9 ────────────────────────────────────────────────────────────────────


@test
def pipeline_meets_section_9():
    shots = [n for n, c in EFFECTS.items() if c.kind != "loop"]
    names = shots + ["sand", "buzz", "unseen"] if QUICK else list(EFFECTS)
    cpu = {}
    for name in names:
        c0 = time.process_time()
        out = score.process(BUILT[name])
        cpu[name] = time.process_time() - c0
        c = EFFECTS[name]
        loop = c.kind == "loop"
        x = out.data
        assert np.all(np.isfinite(x)) and x.shape[1] == 2, name
        n = dsp.samples(c.seconds)
        assert (len(x) == n) if loop else abs(len(x) - n) <= dsp.samples(0.05), name
        mode = dyn.mode_for(c.kind if loop else "oneshot", c.seconds)
        level = dyn.lufs(x, loop=loop) if mode == "integrated" else dyn.max_momentary(x, loop=loop)
        assert abs(level + 20.0) <= (0.3 if mode == "integrated" else 0.5), (name, level)
        assert dyn.true_peak(x.astype(np.float32).astype(np.float64), loop=loop) <= -1.0, name
        assert float(np.max(np.abs(np.mean(x, axis=0)))) < 1e-4, name
        size = n if loop else dsp.fast_len(len(x))
        p = np.sum(np.abs(np.fft.rfft(x, size, axis=0)) ** 2, axis=1)
        f = np.fft.rfftfreq(size, 1.0 / SR)
        assert db(np.sum(p[f < 20.0]) / np.sum(p)) <= -40.0 and db(np.sum(p[f > 20000.0]) / np.sum(p)) <= -60.0, name
        if loop:
            steps = np.max(np.abs(np.diff(x, axis=0)), axis=1)
            assert np.max(np.abs(x[0] - x[-1])) <= np.quantile(steps, 0.9999), name
            w = dsp.samples(0.05)
            assert abs(db(power(x[:w]) / power(x[-w:]))) < 3.0, name
            assert out.linear_error <= 1e-6, name
    total = sum(cpu.values())
    top = sorted(cpu.items(), key=lambda kv: -kv[1])[:5]
    print(f"   pipeline: {len(names)} effects, {total:.1f} s CPU; costliest "
          + ", ".join(f"{k} {v:.1f} s" for k, v in top))


# ── a ManimGX scene ─────────────────────────────────────────────────────────────────────────


@test
def scene_plays_effects():
    import manimgx as m

    from flatland import music, sfx

    m.config.frame_rate = 30
    m.config.simulation_rate = 30
    tmp = Path(tempfile.mkdtemp(prefix="flfx"))
    saved = music.SFX_DIR
    try:
        for name in ("door", "sand", "glide", "tap1", "tap2", "tap3", "tap4"):
            score.write(score.render(name), tmp)
        music.SFX_DIR = tmp / "sfx"
        music._LOADED.clear()
        R = 6.5 / 9.0

        class Effects(m.Scene):
            def construct(self) -> None:
                dot = m.Dot()
                self.add(dot)
                self.add_sound(sfx.effect("door"))                                   # 0.0 s
                self.play(dot.animate.shift(m.RIGHT), run_time=1.0)
                self.play(dot.animate.shift(m.LEFT), sfx.chirp(7.11, voice="woman"), run_time=0.5)   # 1.0 s
                self.add_sound(sfx.section(lambda t: R * (1.0 - t), 1.0, radius=R))  # 1.5 s
                self.add_sound(sfx.effect("sand").loop(1.0))                         # 1.5 s
                self.wait(1.2)
                self.play(sfx.tap(), sfx.glide(away=True))                           # 2.7 s

        t0 = time.perf_counter()
        film = Effects().render()
        wall = time.perf_counter() - t0
        track = film.soundtrack()
        assert track is not None and track.shape[1] == 2
        x = np.asarray(track, np.float64)
        door = seg(x, 0.0, 0.95)
        assert abs(dyn.max_momentary(door) - (-20.0 + EFFECTS["door"].level)) < 0.5, dyn.max_momentary(door)
        chirp = seg(x, 1.0, 1.05)
        assert power(chirp[:, 1]) > 100 * power(chirp[:, 0])  # the woman at the right edge
        assert power(seg(x, 1.6, 2.4)) > 10 * power(seg(x, 0.95, 1.0))
        assert power(seg(x, 2.7, 2.9)) > 0 and np.max(np.abs(x)) < 1.0
        print(f"   scene of {film.frame_count / film.fps:.2f} s with 7 sounds: {wall:.2f} s to render without output")
    finally:
        music.SFX_DIR = saved
        music._LOADED.clear()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    ok = sum(1 for _, passed, _ in RESULTS if passed)
    for name, passed, info in RESULTS:
        print(f"{'PASS' if passed else 'FAIL'} {name}: {info if passed else ''}")
        if not passed:
            print(info)
    print(f"\n{ok}/{len(RESULTS)} tests passed")
    sys.exit(0 if ok == len(RESULTS) else 1)
