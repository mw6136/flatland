"""Render the film's score and effects, write the manifests, run the acceptance checks.

    python tools/render_score.py                    # every cue and effect, 8 worker processes
    python tools/render_score.py tap1 bed_line      # only these (the manifests are updated)
    python tools/render_score.py --list             # what is built, what is missing, by module
    python tools/render_score.py --check-only ...   # check the files on disk, render nothing

Each cue is built by its builder (`flatland.synth.score.builders()`), finished by the pipeline
(reverb, band limits, compression, −20 LUFS, true-peak limit), written to `music/<name>.flac` or
`sfx/<name>.flac` (48 kHz, stereo, 24-bit FLAC), and checked as written (docs/sound.md § 9):
format, length, loudness, true peak, sanity (NaN, DC, energy below 20 Hz and above 20 kHz), seams
and the linear-render comparison of loops, pitch probes of three instruments, determinism (a
second render in a fresh process must be bit-identical), names (every table entry built and
present, no stray file), the render budget, and the manifests. Exit code 1 on any failure.

Times are printed per cue as wall seconds and CPU seconds; on a machine busy with other work the
CPU seconds are the honest cost, and their sum is the single-process estimate of the budget.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BUDGET_ONE_PROCESS = 600.0  # seconds, sound.md § 5.10 and § 9
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")  # one thread per worker: the pool is the parallelism


def _render(name: str) -> dict:
    """In a worker: render, write, check one cue."""
    from flatland.synth import score

    try:
        out = score.render(name)
        entry = score.write(out)
        checks = [asdict(c) for c in score.check(name, score.path(name), out)]
        return {"name": name, "entry": entry, "checks": checks, "timings": out.timings,
                "linear": out.linear_error, "error": None}
    except Exception as exc:  # noqa: BLE001: report and go on with the other cues
        import traceback

        return {"name": name, "entry": None, "checks": [], "timings": {}, "linear": None,
                "error": f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=6)}"}


def _again(name: str) -> tuple[str, str]:
    """In a fresh worker: render again and hash the encoded file."""
    import hashlib

    from flatland.synth import score

    out = score.render(name)
    return name, hashlib.sha256(score.encode(out.data)).hexdigest()


def _manifest(folder: Path, entries: dict[str, dict], names: set[str]) -> Path:
    """Merge entries into `<folder>/manifest.json`, keeping only names still in the tables."""
    path = folder / "manifest.json"
    old: dict[str, dict] = {}
    if path.is_file():
        try:
            old = {e["name"]: e for e in json.loads(path.read_text(encoding="utf-8")).get("entries", [])}
        except (ValueError, KeyError):
            old = {}
    old.update(entries)
    keep = [old[n] for n in sorted(old) if n in names and (folder / f"{n}.flac").is_file()]
    payload = {"format": "48000 Hz, 2 channels, FLAC PCM_24, -20 LUFS, true peak <= -1 dBTP",
               "fields": ["name", "kind", "samples", "seconds", "lufs", "max_momentary", "true_peak", "hit",
                          "onset_at_zero", "sha256"],
               "entries": keep}
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("names", nargs="*", help="cues or effects to render (default: all)")
    ap.add_argument("--workers", type=int, default=8, help="worker processes (default 8)")
    ap.add_argument("--check-only", action="store_true", help="check the files on disk; render nothing")
    ap.add_argument("--determinism", type=int, default=None,
                    help="cues to render twice (default: all named if at most 6, else 4)")
    ap.add_argument("--list", action="store_true", help="list built and missing cues by module")
    args = ap.parse_args(argv)

    from flatland.synth import score

    table = score.table()
    try:
        built = score.builders()
    except (ValueError, ImportError) as exc:
        print(f"registry error: {exc}")
        return 1
    if args.list:
        for module in score.MODULES:
            mine = sorted(n for n in table if score.owner(n) == module)
            have = [n for n in mine if n in built]
            print(f"{module}: {len(have)}/{len(mine)} built")
            print("   missing:", " ".join(n for n in mine if n not in built) or "-")
        return 0

    full = not args.names
    unknown = [n for n in args.names if n not in table]
    if unknown:
        print(f"unknown names: {' '.join(unknown)}")
        return 1
    names = sorted(table) if full else list(dict.fromkeys(args.names))
    todo = [n for n in names if n in built]
    unbuilt = [n for n in names if n not in built]
    failures: list[str] = []
    rows: list[dict] = []
    t_start = time.perf_counter()

    if not args.check_only:
        if unbuilt and not full:
            print(f"no builder yet for: {' '.join(unbuilt)}")
            failures.append("names: no builder for " + " ".join(unbuilt))
        order = sorted(todo, key=lambda n: -table[n].seconds)  # long cues first: better packing
        print(f"rendering {len(order)} cue(s) with {max(1, args.workers)} worker(s) ...")
        with ProcessPoolExecutor(max_workers=max(1, min(args.workers, len(order) or 1))) as pool:
            futures = {pool.submit(_render, n): n for n in order}
            for fut in as_completed(futures):
                res = fut.result()
                rows.append(res)
                tm = res["timings"]
                if res["error"]:
                    print(f"  {res['name']:16s} ERROR {res['error'].splitlines()[0]}")
                    failures.append(f"{res['name']}: {res['error'].splitlines()[0]}")
                    continue
                e = res["entry"]
                bad = [c["check"] for c in res["checks"] if not c["ok"]]
                lufs = f"{e['lufs']:6.2f}" if e["lufs"] is not None else "   n/a"
                print(f"  {res['name']:16s} {e['seconds']:7.2f} s  {tm['total']:6.1f} s wall  {tm['cpu']:6.1f} s cpu"
                      f"  {lufs} LUFS  max M {e['max_momentary']:6.2f}  TP {e['true_peak']:6.2f}"
                      + (f"  FAILED: {', '.join(bad)}" if bad else "  ok"))
    else:
        for n in names:
            p = score.path(n)
            rows.append({"name": n, "entry": None, "checks": [asdict(c) for c in score.check(n, p)],
                         "timings": {}, "linear": None, "error": None})
    wall = time.perf_counter() - t_start

    # ── per-file checks ──
    print("\nchecks per file:")
    for res in sorted(rows, key=lambda r: r["name"]):
        for c in res["checks"]:
            if not c["ok"]:
                failures.append(f"{c['cue']}: {c['check']}: {c['detail']}")
        ok = all(c["ok"] for c in res["checks"]) and not res["error"]
        detail = "; ".join(f"{c['check']} {'ok' if c['ok'] else 'FAIL'} ({c['detail']})" for c in res["checks"])
        print(f"  {'PASS' if ok else 'FAIL'} {res['name']}: {detail}")

    # ── determinism: render again in fresh processes ──
    rendered = [r for r in rows if r["entry"]]
    if rendered and not args.check_only:
        k = args.determinism if args.determinism is not None else (len(rendered) if len(rendered) <= 6 else 4)
        pick = sorted(rendered, key=lambda r: r["entry"]["seconds"])[:k]
        if pick:
            with ProcessPoolExecutor(max_workers=max(1, min(args.workers, len(pick)))) as pool:
                again = dict(pool.map(_again, [r["name"] for r in pick]))
            for r in pick:
                same = again[r["name"]] == r["entry"]["sha256"]
                print(f"  {'PASS' if same else 'FAIL'} determinism {r['name']}: second render "
                      f"{'bit-identical' if same else 'differs'}")
                if not same:
                    failures.append(f"{r['name']}: determinism: a second render differs")

    # ── pitch probes ──
    for instrument, note, cents in score.pitch_probes():
        ok = abs(cents) <= 2.0
        print(f"  {'PASS' if ok else 'FAIL'} pitch {instrument} {note}: {cents:+.2f} cents")
        if not ok:
            failures.append(f"pitch: {instrument} {note} {cents:+.2f} cents")

    # ── names ──
    for folder in ("music", "sfx"):
        names_here = {n for n, c in table.items() if c.folder == folder}
        on_disk = {p.stem for p in (ROOT / folder).glob("*.flac")}
        stray = sorted(on_disk - names_here)
        absent = sorted(names_here - on_disk)
        if stray:
            failures.append(f"names: stray files in {folder}/: {' '.join(stray)}")
            print(f"  FAIL names {folder}/: stray files {' '.join(stray)}")
        if full and absent:
            failures.append(f"names: {len(absent)} {folder} cue(s) not rendered: {' '.join(absent)}")
            print(f"  FAIL names {folder}/: {len(absent)} not rendered")
        elif absent:
            print(f"  note names {folder}/: {len(absent)} table entries not rendered yet (named run)")
        elif not stray:
            print(f"  PASS names {folder}/: every entry present, nothing else")
    for n in built:
        if score.found_in(n) != score.owner(n):
            print(f"  note {n} is built in {score.found_in(n)}, the plan gives it to {score.owner(n)}")

    # ── manifests ──
    for folder in ("music", "sfx"):
        entries = {r["name"]: r["entry"] for r in rows if r["entry"] and table[r["name"]].folder == folder}
        if entries or args.check_only:
            path = _manifest(ROOT / folder, entries, {n for n, c in table.items() if c.folder == folder})
            print(f"  manifest {path.relative_to(ROOT)}: {len(json.loads(path.read_text(encoding='utf-8'))['entries'])} entries")

    # ── budget ──
    cpu = sum(r["timings"].get("cpu", 0.0) for r in rows)
    each = sum(r["timings"].get("total", 0.0) for r in rows)
    audio = sum(r["entry"]["seconds"] for r in rendered)
    print(f"\nrendered {len(rendered)} file(s), {audio:.1f} s of audio: {wall:.1f} s wall with the pool; "
          f"per-cue sum {each:.1f} s wall, {cpu:.1f} s CPU (the one-process estimate)")
    if full and not args.check_only and cpu > BUDGET_ONE_PROCESS:
        failures.append(f"budget: {cpu:.0f} s CPU in one process, more than {BUDGET_ONE_PROCESS:.0f} s")

    if failures:
        print(f"\n{len(failures)} failure(s):")
        for f in failures:
            print("  -", f)
        return 1
    print("\nall checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
