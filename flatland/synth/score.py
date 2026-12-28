"""The registry of cue builders and the pipeline that finishes them (docs/sound.md § 5.8, § 9).

Registry
    The builders live in three modules, each owned by its author:

    - `flatland.synth.cues_a`: the Flatland theme and its variations, titles, Part cards, section
      cards, credits (sound.md § 4.2, § 4.3, § 4.10, § 4.11);
    - `flatland.synth.cues_b`: color, Lineland, the Stranger, Spaceland, Pointland, the Council,
      the prison, and the end (§ 4.4 to § 4.9);
    - `flatland.synth.effects`: every effect (§ 6), and the parametric effects `flatland.sfx`
      computes at scene time (§ 6.3).

    A builder is a module-level function `build_<name>() -> Render`, named after its cue (the
    name must be in `flatland.music.CUES` or `flatland.sfx.EFFECTS`); a module may also define
    `BUILDERS: dict[str, Callable[[], Render]]` for builders made programmatically (variants such
    as `tap1` … `tap4`). `builders()` collects them; a name defined twice, or not in the tables,
    is an error. Nothing here needs editing when a builder is added.

Pipeline (`process`)
    1. Finish every stem (`Track.finish`: loops folded, steady generators periodic, filters
       circular) and fit it to the table's length.
    2. Sum the dry stems; add each room's reverb, `wet × (x ⊛ IR)`, circularly for loops.
    3. Band-limit (nothing below 20 Hz, nothing above 20 kHz: sound.md § 9 "Sanity").
    4. Normalize to −20 LUFS (§ 2.2: integrated for loops, measured over two periods, and for
       one-shots of 3 s or more; the largest momentary loudness for shorter one-shots); the bus
       compressor (music only, circular for loops) runs on the normalized mix, so that its
       −26 dBFS threshold has a fixed meaning; normalize again.
    5. True-peak limit (circular for loops) and renormalize until both hold.

    `render(name)` builds and processes; `write(output, root)` encodes 24-bit FLAC and returns the
    manifest entry; `check(...)` runs the per-file checks of § 9 on the file as written.
"""

from __future__ import annotations

import hashlib
import importlib
import io
import math
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from flatland.synth import SR, Render
from flatland.synth import dynamics as dyn
from flatland.synth.dsp import Track, fade, fast_len, fft_filter, samples, stereo
from flatland.synth.dsp import circular as dsp_circular
from flatland.synth.reverb import convolve, room, synth_ir

if TYPE_CHECKING:
    from flatland.music import Cue

ROOT = Path(__file__).resolve().parents[2]
MODULES = ("flatland.synth.cues_a", "flatland.synth.cues_b", "flatland.synth.effects")
TARGET = -20.0
"""Loudness of every file, LUFS (integrated or maximum momentary, sound.md § 2.2)."""
CEILING = -1.0
"""The true-peak limit of every file, dBTP (sound.md § 9)."""
LIMIT_AT = -1.1
"""Where the limiter acts: 0.1 dB under the ceiling for 24-bit rounding and meter differences."""
TOLERANCE = {"integrated": 0.3, "momentary": 0.5}
"""Loudness tolerance of the checks, LU (sound.md § 9)."""

_CUES_A = (
    "bed_plane bed_home bed_women bed_iso bed_circles bed_irreg titles st_title part_one part_two credits "
    "card_flat card_color card_line card_stranger card_space card_point card_late"
)
_CUES_B = (
    "bed_color bed_sedition review drain bed_gray st_color st_hue st_death bed_line chorus courtship st_dream "
    "bed_presence st_higher st_millennium bed_space swirl newworld st_paradise bed_rise bed_rise2 fall bed_point "
    "bed_council st_sentence bed_prison bed_cloud st_lost finale"
)
OWNER: dict[str, str] = {
    **{n: "flatland.synth.cues_a" for n in _CUES_A.split()},
    **{n: "flatland.synth.cues_b" for n in _CUES_B.split()},
}
"""Which module builds which music cue (every effect is `flatland.synth.effects`'s): 18 cues of
§ 4.2, § 4.3, § 4.10 and § 4.11 (all seven section cards) in `cues_a`, 29 of § 4.4 to § 4.9 in
`cues_b`."""


def owner(name: str) -> str:
    """The module that builds a cue or effect."""
    return OWNER.get(name, "flatland.synth.effects")


# ── the tables ──────────────────────────────────────────────────────────────────────────────


@cache
def table() -> dict[str, Cue]:
    """Every cue and effect: `flatland.music.CUES` and `flatland.sfx.EFFECTS` in one dict.

    Raises:
        ValueError: If a name is in both (names are unique across music and effects).
    """
    from flatland.music import CUES
    from flatland.sfx import EFFECTS

    both = set(CUES) & set(EFFECTS)
    if both:
        raise ValueError(f"names in both music.CUES and sfx.EFFECTS: {sorted(both)}")
    return {**CUES, **EFFECTS}


def spec(name: str) -> Cue:
    """The table entry of a cue or effect (kind, level, depth, hit, fade, folder, seconds)."""
    try:
        return table()[name]
    except KeyError:
        raise KeyError(f"{name!r} is in neither flatland.music.CUES nor flatland.sfx.EFFECTS") from None


def period(name: str) -> int:
    """A loop's period in samples, `round(seconds × 48000)` (sound.md § 2.2)."""
    return samples(spec(name).seconds)


def track(name: str, *, tail: float = 8.0) -> Track:
    """A `Track` sized from the table: the loop's period, or the one-shot's length."""
    c = spec(name)
    return Track(c.seconds, loop=c.kind == "loop", tail=tail)


# ── the registry ────────────────────────────────────────────────────────────────────────────


@cache
def builders() -> dict[str, Callable[[], Render]]:
    """Every builder: `build_<name>` functions and `BUILDERS` entries of the three modules.

    Raises:
        ValueError: If a name is defined twice or is not in the tables.
    """
    out: dict[str, Callable[[], Render]] = {}
    where: dict[str, str] = {}
    names = table()
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        found = {k[len("build_"):]: v for k, v in vars(module).items() if k.startswith("build_") and callable(v)}
        found.update(getattr(module, "BUILDERS", {}) or {})
        for name, fn in found.items():
            if name in out:
                raise ValueError(f"cue {name!r} is built in both {where[name]} and {module_name}")
            if name not in names:
                raise ValueError(f"{module_name} builds {name!r}, which is not in the cue tables")
            out[name] = fn
            where[name] = module_name
    _FOUND_IN.clear()
    _FOUND_IN.update(where)
    return out


_FOUND_IN: dict[str, str] = {}


def found_in(name: str) -> str:
    """The module whose builder makes a cue (after `builders()`), "" if none does."""
    builders()
    return _FOUND_IN.get(name, "")


def missing() -> list[str]:
    """Table names that no builder makes yet."""
    have = builders()
    return [n for n in table() if n not in have]


def build(name: str) -> Render:
    """Run the builder of a cue and check that it returned its own `Render`."""
    try:
        fn = builders()[name]
    except KeyError:
        raise KeyError(f"no builder for {name!r} yet (expected build_{name} in one of {', '.join(MODULES)})") from None
    r = fn()
    if not isinstance(r, Render) or r.name != name:
        raise TypeError(f"build_{name} must return Render(name={name!r}, ...), not {r!r:.80}")
    return r


# ── the pipeline ────────────────────────────────────────────────────────────────────────────


def _butterworth_highpass(f: np.ndarray, fc: float, order: int) -> np.ndarray:
    """The complex response of a causal Butterworth high-pass (bilinear transform, cascaded
    biquads) at f Hz: applied by FFT with zero padding it rings only after an onset."""
    z = np.exp(-2j * np.pi * np.asarray(f, dtype=np.float64) / SR)
    k = math.tan(math.pi * fc / SR)
    h = np.ones_like(z)
    for i in range(order // 2):
        q = 1.0 / (2.0 * math.sin(math.pi * (2 * i + 1) / (2 * order)))
        norm = 1.0 / (1.0 + k / q + k * k)
        b0, b1, b2 = norm, -2.0 * norm, norm
        a1, a2 = 2.0 * (k * k - 1.0) * norm, (1.0 - k / q + k * k) * norm
        h = h * (b0 + b1 * z + b2 * z * z) / (1.0 + a1 * z + a2 * z * z)
    return h


def band_limit(x: np.ndarray, *, circular: bool = False) -> np.ndarray:
    """x with nothing below 20 Hz and nothing above 20 kHz (sound.md § 9 "Sanity").

    A loop gets zero-phase raised-cosine edges (20 to 28 Hz, 19 to 20 kHz), applied circularly.
    A one-shot gets a causal 8th-order Butterworth high-pass at 25 Hz (a zero-phase edge would
    ring before the onset, and cutting that off leaves low-frequency energy in a short file) and
    the zero-phase edge at 20 kHz.
    """

    def top(f: np.ndarray) -> np.ndarray:
        hi = np.clip((20000.0 - f) / 1000.0, 0.0, 1.0)
        return 0.5 - 0.5 * np.cos(np.pi * hi)

    if circular:  # 1 s of the loop's own context each side (the response rings ~0.1 s), fast size

        def response(f: np.ndarray) -> np.ndarray:
            lo = np.clip((f - 20.0) / 8.0, 0.0, 1.0)
            return (0.5 - 0.5 * np.cos(np.pi * lo)) * top(f)

        return dsp_circular(lambda z: fft_filter(z, response, pad=0.25), x, 1.0)
    return fft_filter(x, lambda f: _butterworth_highpass(f, 25.0, 8) * top(f), pad=0.5)


def _rough_level(x: np.ndarray) -> float:
    """An unweighted, gated loudness estimate in dB (mean square of 400 ms blocks louder than
    −70 dB): enough to put the compressor's input near −20 LUFS."""
    blk = samples(0.4)
    n = (len(x) // blk) * blk
    if n == 0:
        ms = float(np.mean(np.square(x))) * x.shape[1]
        return 10.0 * math.log10(max(ms, 1e-30))
    z = np.mean(np.square(x[:n]).reshape(-1, blk, x.shape[1]), axis=1).sum(axis=1)
    z = z[z > 1e-7]
    return 10.0 * math.log10(max(float(np.mean(z)) if len(z) else 1e-30, 1e-30))


@dataclass
class Output:
    """A finished cue, before encoding: the samples and what the pipeline measured."""

    name: str
    folder: str
    kind: str
    seconds: float
    hit: float
    data: np.ndarray
    mode: str
    lufs: float
    max_momentary: float
    true_peak: float
    linear_error: float
    onset_at_zero: bool
    compressed: bool
    timings: dict[str, float] = field(default_factory=dict)
    notes: str = ""

    @property
    def loop(self) -> bool:
        return self.kind == "loop"


def _fit(y: np.ndarray, n: int, loop: bool, name: str, stem: str) -> np.ndarray:
    if loop:
        if len(y) != n:
            raise ValueError(f"{name}: loop stem {stem!r} has {len(y)} samples, the period is {n}")
        return y
    if len(y) >= n:
        cut = y[n:]
        y = y[:n]
        if len(cut) and float(np.max(np.abs(cut))) > 1e-4 * (float(np.max(np.abs(y))) + 1e-20):
            y = fade(y, 0.0, 0.05)  # cut short: fade the last 50 ms
        return y
    return np.concatenate([y, np.zeros((n - len(y), 2))])


def process(r: Render) -> Output:
    """Finish a `Render` into a file's samples (see the module docstring for the steps).

    Raises:
        ValueError: If a stem does not fit, or the cue is silent.
    """
    c = spec(r.name)
    kind = r.kind or ("loop" if c.kind == "loop" else "oneshot")
    loop = kind == "loop"
    seconds = float(r.seconds if r.seconds is not None else c.seconds)
    hit = float(r.hit if r.hit is not None else c.hit)
    compress = r.compress if r.compress is not None else c.folder == "music"
    n = samples(seconds)
    clock: dict[str, float] = {}
    t0 = time.perf_counter()

    stems: dict[str, np.ndarray] = {}
    linear_error = 0.0
    for key, s in r.stems.items():
        if isinstance(s, Track):
            if s.loop != loop:
                raise ValueError(f"{r.name}: stem {key!r} is {'a loop' if s.loop else 'a one-shot'} track")
            y = s.finish()
            linear_error = max(linear_error, s.fold_error, s.periodicity_error)
        else:
            y = stereo(np.asarray(s, dtype=np.float64))
        stems[key] = _fit(y, n, loop, r.name, key)
    if not stems:
        raise ValueError(f"{r.name}: no stems")
    clock["stems"] = time.perf_counter() - t0

    t1 = time.perf_counter()
    mix = sum(stems.values())
    sends: dict[Any, np.ndarray] = {}
    for key, y in stems.items():
        spec_room, wet = r.sends.get(key, (r.room, r.wet))
        rr = room(spec_room)
        if rr is None or wet == 0:
            continue
        sends[rr] = sends.get(rr, 0.0) + wet * y
    for rr, x in sends.items():
        mix = mix + convolve(x, synth_ir(rr), circular=loop)
    clock["reverb"] = time.perf_counter() - t1

    t2 = time.perf_counter()
    mix = band_limit(mix, circular=loop)
    if not loop:  # end in silence: 50 ms if the end still sounds, else 5 ms
        end = mix[-samples(0.01):]
        loud = float(np.sqrt(np.mean(end**2))) > 1e-3 * (float(np.max(np.abs(mix))) + 1e-20)
        mix = fade(mix, 0.0, 0.05 if loud else 0.005)
    mode = dyn.mode_for(kind, seconds)

    def level_of(x: np.ndarray) -> tuple[float, float, float]:
        integrated, momentary = dyn.meter(x, loop=loop)
        level = integrated if mode == "integrated" else momentary
        if not math.isfinite(level):
            raise ValueError(f"{r.name}: the cue is silent")
        return level, integrated, momentary

    total_db = 0.0  # the linear gain from the stems to the file (the compressor only lowers it)
    if compress:  # the compressor sees the cue near −20 LUFS, so its threshold has a fixed meaning
        pre = TARGET - _rough_level(mix)
        mix = dyn.compress(mix * 10.0 ** (pre / 20.0), circular=loop)
        total_db += pre
    level, integrated, momentary = level_of(mix)
    step = TARGET - level  # loudness is homogeneous: a gain of k dB moves every reading by k
    mix = mix * 10.0 ** (step / 20.0)
    integrated, momentary = integrated + step, momentary + step
    total_db += step
    ceiling = 10.0 ** (LIMIT_AT / 20.0)
    peaks = dyn.peaks_4x(mix, circular=loop, floor=ceiling)
    out, limited = mix, False
    for _ in range(6):  # limit, then raise the unlimited mix until the limited one hits the target
        if float(np.max(peaks)) <= ceiling:
            break
        out, limited = dyn.limit(mix, ceiling=LIMIT_AT, circular=loop, peaks=peaks), True
        level, integrated, momentary = level_of(out)
        if abs(level - TARGET) <= 0.05:
            break
        k = 10.0 ** ((TARGET - level) / 20.0)
        mix = mix * k
        peaks = dyn.peaks_4x(mix, circular=loop, floor=ceiling)
        total_db += TARGET - level
    true_peak = dyn.true_peak(out, loop=loop)
    clock["dynamics"] = time.perf_counter() - t2
    return Output(
        name=r.name, folder=c.folder, kind=kind, seconds=seconds, hit=hit, data=out, mode=mode,
        lufs=integrated, max_momentary=momentary, true_peak=true_peak,
        linear_error=linear_error * 10.0 ** (total_db / 20.0), onset_at_zero=r.onset_at_zero,
        compressed=compress, timings=clock, notes=r.notes,
    )


def render(name: str) -> Output:
    """Build and process one cue. `timings` holds wall seconds per stage ("build", "stems",
    "reverb", "dynamics", "total") and "cpu", the process's CPU seconds (the honest cost on a
    machine shared with other work)."""
    t0, c0 = time.perf_counter(), time.process_time()
    from flatland.synth import instruments

    instruments.clear_caches()  # the notes of the cues this worker rendered before (memory)
    r = build(name)
    built = time.perf_counter() - t0
    out = process(r)
    out.timings = {"build": built, **out.timings, "total": time.perf_counter() - t0,
                   "cpu": time.process_time() - c0}
    return out


# ── files ───────────────────────────────────────────────────────────────────────────────────


def encode(data: np.ndarray) -> bytes:
    """The samples as a 48 kHz, 24-bit FLAC file's bytes (float32 data, `PCM_24`)."""
    import soundfile as sf

    buf = io.BytesIO()
    sf.write(buf, np.asarray(data, dtype=np.float32), SR, format="FLAC", subtype="PCM_24")
    return buf.getvalue()


def path(name: str, root: Path = ROOT) -> Path:
    """`<root>/<folder>/<name>.flac` for a cue or effect."""
    return root / spec(name).folder / f"{name}.flac"


def write(out: Output, root: Path = ROOT) -> dict[str, Any]:
    """Write the FLAC file and return its manifest entry (sound.md § 5.8 step 8)."""
    data = encode(out.data)
    p = root / out.folder / f"{out.name}.flac"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    def num(v: float) -> float | None:  # strict JSON: no infinities (a 0.35 s tap has no 400 ms block)
        return round(v, 3) if math.isfinite(v) else None

    return {
        "name": out.name, "kind": spec(out.name).kind, "samples": int(len(out.data)),
        "seconds": round(len(out.data) / SR, 6), "lufs": num(out.lufs),
        "max_momentary": num(out.max_momentary), "true_peak": num(out.true_peak),
        "hit": out.hit, "onset_at_zero": bool(out.onset_at_zero), "sha256": hashlib.sha256(data).hexdigest(),
    }


# ── checks (sound.md § 9) ───────────────────────────────────────────────────────────────────


@dataclass
class Check:
    """One acceptance check of one file."""

    cue: str
    check: str
    ok: bool
    detail: str


def _db(ratio: float) -> float:
    return 10.0 * math.log10(max(ratio, 1e-30))


def measure(p: Path, *, loop: bool) -> dict[str, Any]:
    """Read a file back and measure what § 9 checks."""
    import soundfile as sf

    info = sf.info(str(p))
    x, rate = sf.read(str(p), dtype="float64", always_2d=True)
    m: dict[str, Any] = {
        "rate": rate, "channels": info.channels, "format": info.format, "subtype": info.subtype,
        "samples": len(x), "finite": bool(np.all(np.isfinite(x))),
    }
    if not m["finite"] or not len(x):
        return m
    m["dc"] = float(np.max(np.abs(np.mean(x, axis=0))))
    size = len(x) if loop else fast_len(len(x))
    power = np.sum(np.abs(np.fft.rfft(x, size, axis=0)) ** 2, axis=1)
    f = np.fft.rfftfreq(size, 1.0 / SR)
    total = float(np.sum(power)) or 1e-30
    m["below_20hz_db"] = _db(float(np.sum(power[f < 20.0])) / total)
    m["above_20khz_db"] = _db(float(np.sum(power[f > 20000.0])) / total)
    m["lufs"] = dyn.lufs(x, loop=loop)
    m["max_momentary"] = dyn.max_momentary(x, loop=loop)
    m["true_peak"] = dyn.true_peak(x, loop=loop)
    if loop and len(x) > SR // 10:
        d = np.max(np.abs(np.diff(x, axis=0)), axis=1)
        m["seam_step"] = float(np.max(np.abs(x[0] - x[-1])))
        m["inside_p9999"] = float(np.quantile(d, 0.9999))
        w = samples(0.05)
        last = float(np.sqrt(np.mean(x[-w:] ** 2))) + 1e-20
        first = float(np.sqrt(np.mean(x[:w] ** 2))) + 1e-20
        m["seam_rms_db"] = 20.0 * math.log10(first / last)
    m["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    return m


def _manifest_onset(name: str, p: Path) -> bool:
    """Whether the manifest beside a file says its score puts an onset at time 0."""
    import json

    try:
        entries = json.loads((p.parent / "manifest.json").read_text(encoding="utf-8")).get("entries", [])
    except (OSError, ValueError):
        return False
    return any(e.get("name") == name and bool(e.get("onset_at_zero")) for e in entries)


def check(name: str, p: Path, out: Output | None = None) -> list[Check]:
    """The per-file checks of sound.md § 9 on a written file: format, length, loudness, true
    peak, sanity, seams, and, given the pipeline's `Output`, the linear-render comparison.
    Without `out` (a check of the files on disk), whether a loop's score starts a note at 0 is
    read from the manifest beside the file ("onset_at_zero")."""
    c = spec(name)
    loop = c.kind == "loop"
    res: list[Check] = []
    onset = out.onset_at_zero if out is not None else (loop and _manifest_onset(name, p))

    def add(what: str, ok: bool, detail: str) -> None:
        res.append(Check(name, what, bool(ok), detail))

    if not p.is_file():
        add("file", False, f"missing: {p}")
        return res
    m = measure(p, loop=loop)
    add("format", m["rate"] == SR and m["channels"] == 2 and m["format"] == "FLAC" and m["subtype"] == "PCM_24",
        f"{m['rate']} Hz, {m['channels']} ch, {m['format']} {m['subtype']}")
    want = samples(c.seconds)
    if loop:
        add("length", m["samples"] == want, f"{m['samples']} samples, period {want}")
    else:
        add("length", abs(m["samples"] - want) <= samples(0.05), f"{m['samples'] / SR:.3f} s, table {c.seconds:g} s")
    if not m["finite"]:
        add("sanity", False, "NaN or inf")
        return res
    mode = dyn.mode_for("loop" if loop else "oneshot", c.seconds)
    level = m["lufs"] if mode == "integrated" else m["max_momentary"]
    tol = TOLERANCE[mode]
    what = "LUFS over two periods" if loop else ("LUFS integrated" if mode == "integrated" else "max momentary LUFS")
    add("loudness", abs(level - TARGET) <= tol, f"{level:.2f} {what} (target {TARGET:g} ± {tol})")
    add("true peak", m["true_peak"] <= CEILING, f"{m['true_peak']:.2f} dBTP")
    sane = m["dc"] < 1e-4 and m["below_20hz_db"] <= -40.0 and m["above_20khz_db"] <= -60.0
    add("sanity", sane, f"DC {m['dc']:.1e}, <20 Hz {m['below_20hz_db']:.0f} dB, >20 kHz {m['above_20khz_db']:.0f} dB")
    if loop:
        step_ok = m["seam_step"] <= m["inside_p9999"]
        rms_ok = abs(m["seam_rms_db"]) < 3.0 or onset
        detail = (f"seam step {m['seam_step']:.2e} vs 99.99% inside {m['inside_p9999']:.2e}; "
                  f"RMS first/last 50 ms {m['seam_rms_db']:+.1f} dB" + (" (onset at 0)" if onset else ""))
        add("seam", step_ok and rms_ok, detail)
        if out is not None:
            add("linear", out.linear_error <= 1e-6, f"folded vs linear middle period: {out.linear_error:.1e}")
    return res


# ── pitch probes (sound.md § 9) ─────────────────────────────────────────────────────────────


def measure_f0(x: np.ndarray, guess: float, start: float = 0.05, length: float = 3.0) -> float:
    """The frequency of the partial near `guess`: the band within ±10 % of it isolated by FFT,
    its analytic signal, and the slope of its unwrapped phase fitted over `length` seconds
    (weighted by the squared amplitude). Unlike a spectral peak, the slope is not pulled by the
    slow beating of a detuned double (the music box's second tine)."""
    seg = np.asarray(x[samples(start) : samples(start + length)], dtype=np.float64)
    n = len(seg)
    size = fast_len(2 * n)
    spec = np.fft.fft(seg, size)
    f = np.fft.fftfreq(size, 1.0 / SR)
    spec[(f < guess * 0.9) | (f > guess * 1.1)] = 0.0  # positive frequencies only: analytic
    z = np.fft.ifft(spec)[:n]
    w = np.abs(z) ** 2
    phase = np.unwrap(np.angle(z))
    t = np.arange(n) / SR
    tm = np.sum(w * t) / np.sum(w)
    slope = np.sum(w * (t - tm) * phase) / np.sum(w * (t - tm) ** 2)
    return float(slope / (2.0 * np.pi))


def pitch_probes() -> list[tuple[str, str, float]]:
    """`(instrument, note, cents error)` for the plucked string, music box, and celesta at A2,
    A4, and D5 (sound.md § 9: within ±2 cents)."""
    from flatland.synth.instruments import celesta, music_box, pluck
    from flatland.synth.notation import hz

    probes = {
        "pluck": lambda f: pluck(f, 3.5, t60=3.0, bright=0.5),
        "music_box": lambda f: music_box(f, 3.5),
        "celesta": lambda f: celesta(f, 3.5),
    }
    out = []
    for instrument, fn in probes.items():
        for note in ("A2", "A4", "D5"):
            f = hz(note)
            out.append((instrument, note, 1200.0 * math.log2(measure_f0(fn(f), f) / f)))
    return out
