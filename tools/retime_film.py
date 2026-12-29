"""Give the joined film's video new decode times, without re-encoding: the film of the release.

    python tools/retime_film.py                                build/Flatland.mp4, in place
    python tools/retime_film.py build/s04.mp4 -o build/s04.retimed.mp4
    options: --srt build/Flatland.srt (default: beside the film)   --no-verify

tools/join_film.py runs this as its last step (pass --no-retime there to keep the join's own
timing). Only decode times change: every video packet keeps its bytes and presentation time, the
sound and the chapters are copied, and the subtitles are muxed again from the .srt.

Why (measured on the film in December 2026). `ffmpeg`'s concat demuxer keeps the decode-time
shift of each stream-copied part as composition offsets, so a keyframe decodes up to 283 frames
before it shows. Seeks that search decode times (`FFmpeg`, Chromium, VLC) then land on a later
keyframe at about 35 % of all times, up to 246 frames (8.2 s) late, with the picture frozen
meanwhile. The joined file also starts its video with an edit list of 37 frames, which Windows'
`Media Foundation` ignores, so Windows' own players show the picture 1.2 s behind the sound, and
it freezes or shows black at about 20 part openings. ManimGX's own decode clock (each picture's
display time summed in decode order) is what Media Foundation needs, because it keeps a picture up
for its packet's duration, but that clock runs past the presentation times after a held picture,
and VLC 3 delays the whole picture by the largest such (negative) composition offset.

How. The decode time of each packet is that clock (restarted at each keyframe at its
presentation time) minus a shift. The shift is 0 at the first picture (no edit list), at least
what keeps every decode time at or before its presentation time (composition offsets of version
0), and at least 2 frames where it can be (so a keyframe decodes at most 2 frames early); it may
rise only by a packet's display time less one tick (decode times increase). After a long hold it
rises for the pictures decoded after the held one, and where it falls back, the packet whose
duration takes up the fall keeps its picture up longer in Windows playback (an overstay). An
overstay of more than 2 frames is measured: the overstaying picture and each picture it covers
are decoded at 192 × 108, and if any 8 × 8 block's mean luma differs by more than 2 levels (or a
picture does not decode), that packet's fall is slowed to half a frame and the rest of the fall
moves to the next packet, which is measured in turn, until no measured overstay shows. On the
film: every keyframe decodes at most 2 frames early except 10 next to the longest holds (6 to
158 frames), so seeks land at most 2 frames late except in those 10 windows (about 600 frame
times); VLC and Windows play picture and sound in sync; overstays of 1 to 2 frames are left.

The video is written with PyAV (packets copied, times set), then `ffmpeg` muxes it with the
joined film's sound, global and stream metadata, and chapters, and with the subtitles from the
.srt as `mov_text` (a copied `mov_text` track gained a second `btrt` box), interleaving packets
by time (`-max_interleave_delta 0`; without it the sound was stored up to 202 s ahead of the
picture near the end).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import master as mastering  # noqa: E402
import render_film as rf  # noqa: E402

FILM = rf.ROOT / "build" / "Flatland.mp4"
SHIFT = 2  # frames: the shift's floor, so a keyframe decodes at most this many frames early
LEFT = 2  # frames: overstays this short are left unmeasured
VISIBLE = 2.0  # luma levels: the largest 8 x 8 block mean difference at 192 x 108 that is seen
ROUNDS = 400  # rounds of measuring and slowing falls, at most
THUMB = (192, 108)


def video_packets(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """A file's video packets in decode order, empty ones left out (PyAV, no decoding).

    Returns:
        pts, durations, keyframes, and the end of the picture (the last picture in display
        order: its time plus its duration), all in the stream's time base.
    """
    import av

    with av.open(str(path)) as c:
        v = c.streams.video[0]
        rows = [(p.pts, p.duration, bool(p.is_keyframe)) for p in c.demux(v) if p.size]
    pts = np.array([r[0] for r in rows], np.int64)
    dur = np.array([r[1] for r in rows], np.int64)
    key = np.array([r[2] for r in rows], bool)
    last = np.argsort(pts, kind="stable")[-1]
    return pts, dur, key, int(pts[last] + dur[last])


def decode_times(film: Path, pts: np.ndarray, key: np.ndarray, end: int, *,
                 echo: Callable[[str], None] = print) -> tuple[np.ndarray, dict]:
    """The new decode times (see the module's docstring).

    Args:
        film: The joined film, whose pictures are decoded to measure overstays.
        pts: The video packets' presentation times, in decode order.
        key: Which packets are keyframes.
        end: Where the picture ends.
        echo: Where progress goes.

    Returns:
        The decode times, in the stream's time base, and what the search did.
    """
    import av

    n = len(pts)
    order = np.argsort(pts, kind="stable")
    p = pts[order]
    rank = np.empty(n, np.int64)
    rank[order] = np.arange(n)
    disp = np.empty(n, np.int64)  # each picture's own display time
    disp[order] = np.append(np.diff(p), end - p[-1])
    tick = int(np.gcd.reduce(disp))  # one frame
    slow = tick // 2
    kp = np.sort(pts[key])
    kidx = np.nonzero(key)[0]
    clock = np.zeros(n, np.int64)
    for k0, k1 in zip(kidx, [*kidx[1:], n], strict=True):
        clock[k0] = pts[k0]
        clock[k0 + 1 : k1] = pts[k0] + np.cumsum(disp[k0 : k1 - 1])
    need = np.maximum(clock - pts, 0)
    rise = disp - 1
    floor = np.minimum(SHIFT * tick, np.append(0, np.cumsum(rise[:-1])))
    base = np.maximum(need, floor)
    base[0] = 0

    def shift(fall_cap: np.ndarray) -> np.ndarray:
        s = base.copy()
        for _ in range(100):
            prev = s.copy()
            for i in range(n - 2, 0, -1):  # rise no faster than the packets allow
                v = s[i + 1] - rise[i]
                if v > s[i]:
                    s[i] = v
            for i in np.nonzero(fall_cap < 10**12)[0]:  # slow falls only where asked
                if i + 1 < n:
                    v = s[i] - fall_cap[i]
                    if v > s[i + 1]:
                        s[i + 1] = v
            s[0] = 0
            if (s == prev).all():
                break
        dts = clock - s
        if pts[-1] > dts[-2]:
            dts[-1] = max(dts[-1], pts[-1])
        for i in range(1, n):  # no packet's presentation time plus duration past the end
            dts[i] = min(dts[i], dts[i - 1] + end - pts[i - 1])
        return dts

    cache: dict[tuple[int, tuple[int, ...]], float] = {}

    def blockmax(a: np.ndarray, b: np.ndarray) -> float:
        d = np.abs(a - b)[:104, :192].reshape(13, 8, 24, 8).mean(axis=(1, 3))
        return float(d.max())

    def visible(events: np.ndarray, dts: np.ndarray) -> dict[int, float]:
        """The largest local difference between each overstaying picture and those it covers."""
        dur = np.append(np.diff(dts), end - dts[-1])
        todo = {}
        for i in events:
            b = int(pts[i] + dur[i])
            k = rank[i] + 1
            cov = []
            while k < n and p[k] < b:
                cov.append(int(p[k]))
                k += 1
            todo[int(i)] = (int(pts[i]), tuple(cov))
        want = sorted({t for x, cov in todo.values() for t in (x, *cov) if (x, cov) not in cache})
        thumbs = {}
        if want:
            want_a = np.array(want, np.int64)
            starts = kp[np.searchsorted(kp, want_a, side="right") - 1]
            ranges: list[list[int]] = []
            for s0, e0 in zip(starts, want_a, strict=True):
                if ranges and s0 <= ranges[-1][1]:
                    ranges[-1][1] = max(ranges[-1][1], int(e0))
                else:
                    ranges.append([int(s0), int(e0)])
            wset = set(want)
            with av.open(str(film)) as c:
                v = c.streams.video[0]
                v.thread_type = "AUTO"
                for s0, e0 in ranges:
                    c.seek(int(s0), stream=v, backward=True, any_frame=False)
                    for fr in c.decode(v):
                        if fr.pts is None or fr.pts < s0:
                            continue
                        if fr.pts in wset:
                            thumbs[fr.pts] = fr.reformat(width=THUMB[0], height=THUMB[1],
                                                         format="gray").to_ndarray().astype(np.int16)
                        if fr.pts >= e0:
                            break
        res = {}
        for i, (x, cov) in todo.items():
            if (x, cov) not in cache:
                if x not in thumbs or any(c not in thumbs for c in cov) or not cov:
                    cache[(x, cov)] = float("inf") if cov else 0.0
                else:
                    cache[(x, cov)] = max(blockmax(thumbs[x], thumbs[c]) for c in cov)
            res[i] = cache[(x, cov)]
        return res

    fall_cap = np.full(n, 10**12, np.int64)
    converged = False
    rounds = 0
    for rounds in range(1, ROUNDS + 1):
        dts = shift(fall_cap)
        dur = np.append(np.diff(dts), end - dts[-1])
        events = np.nonzero(dur - disp > max(tick // 2, LEFT * tick))[0]
        vis = visible(events, dts)
        bad = [i for i, d in vis.items() if d > VISIBLE]
        echo(f"retime: round {rounds}, {len(events)} overstays longer than {LEFT} frames, "
             f"{len(bad)} visible")
        if not bad:
            converged = True
            break
        for i in bad:  # this packet falls slowly; the rest of the fall moves to the next one
            fall_cap[i] = slow
    search = {"rounds": rounds, "converged": converged, "slowed_falls": int((fall_cap < 10**12).sum()),
              "overstays_measured": len(cache), "tick": tick}
    return dts, search


def write_video(film: Path, out: Path, pts: np.ndarray, dts: np.ndarray, steps: np.ndarray) -> int:
    """The film's video alone, its packets copied with the new times (PyAV), into `out`."""
    import av

    with av.open(str(film)) as c, av.open(str(out), "w", format="mp4") as o:
        v = c.streams.video[0]
        st = o.add_stream_from_template(v)
        st.time_base = v.time_base
        i = 0
        for pkt in c.demux(v):
            if pkt.size == 0:
                continue
            pkt.stream, pkt.time_base = st, v.time_base
            pkt.pts, pkt.dts, pkt.duration = int(pts[i]), int(dts[i]), int(steps[i])
            o.mux(pkt)
            i += 1
    return i


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    run = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if run.returncode:
        raise RuntimeError(f"ffmpeg failed ({run.returncode}): {' '.join(cmd[:8])} ...\n"
                           f"{run.stderr[-3000:]}")
    return run


def mux(video: Path, film: Path, srt: Path | None, out: Path) -> None:
    """The retimed video with the film's sound, metadata, chapters, and subtitles (`ffmpeg`)."""
    subs = ["-i", str(srt)] if srt else []
    _run([
        mastering.ffmpeg(), "-v", "error", "-y", "-i", str(video), "-i", str(film), *subs,
        "-map", "0:v", "-map", "1:a", *(["-map", "2:s"] if srt else ["-map", "1:s?"]),
        "-map_metadata", "1", "-map_metadata:s:v:0", "1:s:v:0", "-map_metadata:s:a:0", "1:s:a:0",
        "-map_chapters", "1", "-c:v", "copy", "-c:a", "copy",
        *(["-c:s", "mov_text", "-metadata:s:s:0", "language=eng"] if srt else ["-c:s", "copy"]),
        "-max_interleave_delta", "0", "-movie_timescale", "1000", "-movflags", "+faststart",
        str(out),
    ])


def _packets(path: Path, kind: str) -> list[tuple[int, int, int]]:
    """A stream's packets as (pts, dts, size), in decode order (PyAV, no decoding)."""
    import av

    with av.open(str(path)) as c:
        streams = getattr(c.streams, kind)
        if not streams:
            return []
        return [(p.pts, p.dts, p.size) for p in c.demux(streams[0]) if p.size]


def _chapters(path: Path) -> str:
    """The chapters as `ffmpeg` reads them back (its ffmetadata, from the first chapter on)."""
    meta = _run([mastering.ffmpeg(), "-v", "error", "-i", str(path), "-f", "ffmetadata", "-"]).stdout
    return meta[meta.find("[CHAPTER]"):] if "[CHAPTER]" in meta else ""


def retime(film: Path | str = FILM, output: Path | str | None = None, srt: Path | str | None = None,
           *, verify: bool = True, echo: Callable[[str], None] = print) -> dict:
    """Write the film with new video decode times (see the module's docstring).

    Args:
        film: The joined film.
        output: Where to write (default: the film itself, replaced when the new file is whole).
        srt: The subtitles to mux (default: the .srt beside the film, if there is one and it is
            not empty; without one, the film's own subtitle track, if any, is copied).
        verify: Check the result against the film, packet by packet.
        echo: Where progress goes.

    Returns:
        A report: the decode times' properties, the search, and the checks.
    """
    t0 = time.perf_counter()
    film = Path(film)
    output = film if output is None else Path(output)
    srt = Path(srt) if srt is not None else film.with_suffix(".srt")
    srt = srt if srt.is_file() and srt.stat().st_size else None  # an empty .srt: no captions
    pts, _, key, end = video_packets(film)
    if not len(pts) or not key[0] or pts[0] != 0:
        raise ValueError(f"{film}: the video must start with a keyframe at time 0")
    echo(f"retime: {film.name}, {len(pts)} video packets, {int(key.sum())} keyframes")
    dts, search = decode_times(film, pts, key, end, echo=echo)
    tick = search["tick"]
    steps = np.append(np.diff(dts), end - dts[-1])
    order = np.argsort(pts, kind="stable")
    disp = np.empty(len(pts), np.int64)
    disp[order] = np.append(np.diff(pts[order]), end - pts[order][-1])
    lead = (pts - dts)[key]
    report: dict = {
        "film": str(film), "output": str(output), "subtitles": str(srt) if srt else None,
        "packets": len(pts), "keyframes": int(key.sum()),
        "keyframes_decoding_more_than_2_frames_early": int((lead > 2 * tick).sum()),
        "keyframe_lead_max_frames": float(lead.max() / tick),
        "durations_equal_to_display_time": int((steps == disp).sum()),
        "durations_longer_than_display_by_more_than_half_a_frame": int((steps - disp > tick // 2).sum()),
        "steps_of_one_tick": int((steps == 1).sum()),
        "most_common_steps": Counter(steps.tolist()).most_common(4),
        "end_frames": end / tick, "search": search, "checks": {},
    }
    checks = report["checks"]
    checks["decode times start at 0 and increase"] = bool(dts[0] == 0 and (np.diff(dts) > 0).all())
    checks["no decode time after its presentation time"] = bool((dts <= pts).all())
    checks["no picture past the end"] = bool((pts + steps).max() <= end)
    if not all(checks.values()):
        raise RuntimeError(f"retime: decode times break a rule: {checks}")
    checks[f"no measured overstay left visible (within {ROUNDS} rounds)"] = search["converged"]

    video = output.with_name(f"{output.stem}.retime.video.mp4")
    partial = output.with_name(f"{output.stem}.retime.mp4")
    try:
        report["written"] = write_video(film, video, pts, dts, steps)
        echo(f"retime: muxing {output.name}")
        mux(video, film, srt, partial)
        if verify:
            got = _packets(partial, "video")
            checks["every video packet copied, at its time"] = (
                [(a, s) for a, _, s in got] == [(a, s) for a, _, s in _packets(film, "video")])
            checks["decode times as computed"] = [b for _, b, _ in got] == dts.tolist()
            checks["sound copied packet for packet"] = _packets(partial, "audio") == _packets(film, "audio")
            checks["chapters as in the film"] = _chapters(partial) == _chapters(film)
            subs_in, subs_out = _packets(film, "subtitles"), _packets(partial, "subtitles")
            checks["subtitles as in the film"] = [(a, s) for a, _, s in subs_out] == [(a, s) for a, _, s in subs_in]
        rf._replace(partial, output)
    finally:
        video.unlink(missing_ok=True)
        partial.unlink(missing_ok=True)
    report["elapsed"] = round(time.perf_counter() - t0, 1)
    return report


def text(report: dict) -> str:
    """A short report."""
    s = report["search"]
    lines = [(f"{report['output']}: {report['packets']} video packets retimed in {s['rounds']} rounds "
              f"({s['slowed_falls']} falls slowed, {s['overstays_measured']} overstays measured)"),
             (f"  keyframes decoding more than 2 frames early: "
              f"{report['keyframes_decoding_more_than_2_frames_early']} of {report['keyframes']} "
              f"(at most {report['keyframe_lead_max_frames']:.0f} frames)"),
             (f"  durations equal to their picture's display time: "
              f"{report['durations_equal_to_display_time']} of {report['packets']}")]
    lines += [f"  {'ok  ' if ok else 'FAIL'}  {name}" for name, ok in report["checks"].items()]
    lines.append(f"  {rf._clock(report['elapsed'])} to retime")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    """The command line (see the module's docstring)."""
    parser = argparse.ArgumentParser(description="Give the joined film's video new decode times.")
    parser.add_argument("film", nargs="?", type=Path, default=FILM, help="default build/Flatland.mp4")
    parser.add_argument("-o", "--output", type=Path, help="default: the film, in place")
    parser.add_argument("--srt", type=Path, help="the subtitles (default: beside the film)")
    parser.add_argument("--no-verify", action="store_true", help="skip the checks of the result")
    args = parser.parse_args(argv)
    report = retime(args.film, args.output, args.srt, verify=not args.no_verify)
    print(text(report))
    out = Path(report["output"])
    out.with_name(f"{out.stem}.retime.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if all(report["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
