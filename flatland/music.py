"""The score at scene time: the music cue table, `cue()`, and `ScoreMixin` (docs/sound.md § 8).

    from flatland import music

    music.CUES["bed_plane"]          # Cue(kind="loop", level=-9.0, depth=9.0, ...)
    music.path("bed_plane")          # <root>/music/bed_plane.flac
    music.cue("card_flat")           # an m.Sound at the cue's level
    music.hit("titles")              # 22.0

Scenes place music through `ScoreMixin` (the film's base class inherits it): `bed`, `bed_gain`,
`bed_stop`, `silence`, `sting`, `word_time`. Everything is recorded during `construct` and
rendered in `tear_down`, when every speech clip is known: each bed gets the hold envelope of
§ 7.2 (it stays down through the 0.45 s pauses between lines, rises about 6 dB in paragraph
pauses and fully in pauses of 2.5 s or more), replacing ManimGX's `Sound.duck`, which pumps by
6.9 dB in every pause (measured).

The files are made by `tools/render_score.py` from `flatland.synth`; this module imports ManimGX
only when it makes sounds, so the synthesis workers can read the tables without the engine.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from fractions import Fraction
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    import manimgx as m

ROOT = Path(__file__).resolve().parent.parent
MUSIC_DIR = ROOT / "music"
SFX_DIR = ROOT / "sfx"
CARRY_DIR = Path(os.environ.get("FLATLAND_CARRY") or ROOT / "film" / "out" / "carry")
"""Where parts hand their beds over (sound.md § 7.3). tools/render_film.py's worker points it
(through the environment variable `FLATLAND_CARRY`) at `<folder>/carry` for any output folder
but `renders/`, so drafts never overwrite the carries of the final renders."""
RENDERS_DIR = Path(os.environ.get("FLATLAND_RENDERS") or ROOT / "renders")
"""Where a part's render record (`<scene file stem>-<Scene>.json`) is read to judge a carry."""
RATE = 48_000

MISSING = os.environ.get("FLATLAND_MISSING", "raise")
"""What a missing cue file does: "raise" (the default: FileNotFoundError, as sound.md § 8.1
asks) or "silent" (a warning, and silence of the cue's length: for drafting scenes before the
score is rendered). Set the environment variable `FLATLAND_MISSING` before importing."""


@dataclass(frozen=True)
class Cue:
    """A music cue or an effect, as the scenes play it (sound.md § 8.1).

    Attributes:
        kind: "loop", "feature" (one-shot, ducked like a bed), or "sting" (one-shot, not ducked).
        level: dB added to the −20 LUFS file.
        depth: dB the cue dips while someone speaks.
        hit: Seconds from the start of the file to the aligned moment.
        fade: Default fade-in when it starts as a bed; for a feature, the longest fade-in a
            crossfade may give it (its entrance is composed into the file).
        folder: "music" or "sfx".
        seconds: The loop's exact period, or the one-shot's length (sound.md § 2.3, § 6).
    """

    kind: str
    level: float
    depth: float = 0.0
    hit: float = 0.0
    fade: float = 3.0
    folder: str = "music"
    seconds: float = 0.0


def _bed(level: float, depth: float, seconds: float) -> Cue:
    return Cue("loop", level, depth, 0.0, 3.0, "music", seconds)


def _feature(seconds: float, level: float, depth: float, hit: float, fade: float) -> Cue:
    return Cue("feature", level, depth, hit, fade, "music", seconds)


def _sting(seconds: float, level: float, hit: float = 0.0) -> Cue:
    return Cue("sting", level, 0.0, hit, 0.0, "music", seconds)


CUES: dict[str, Cue] = {
    # beds (loops), sound.md § 2.3; periods are exact: bars × beats a bar × 60/tempo
    "bed_plane": _bed(-9, 9, 32 * 3 * 60 / 72),
    "bed_home": _bed(-9, 9, 32 * 3 * 60 / 66),
    "bed_women": _bed(-10, 9, 24 * 3 * 60 / 60),
    "bed_iso": _bed(-11, 9, 32 * 3 * 60 / 96),
    "bed_circles": _bed(-9, 9, 24 * 3 * 60 / 54),
    "bed_irreg": _bed(-10, 9, 40 * 7 * 60 / 168),
    "bed_color": _bed(-10, 10, 32 * 3 * 60 / 80),
    "bed_sedition": _bed(-11, 10, 48 * 3 * 60 / 150),
    "bed_gray": _bed(-10, 8, 48.0),
    "bed_line": _bed(-11, 10, 32 * 2 * 60 / 72),
    "bed_presence": _bed(-9, 8, 64.0),
    "bed_space": _bed(-8, 9, 16 * 6 * 60 / 60),
    "bed_council": _bed(-9, 8, 64.0),
    "bed_rise": _bed(-10, 9, 40.0),
    "bed_rise2": _bed(-9, 8, 40.0),
    "bed_point": _bed(-12, 6, 30.0),
    "bed_prison": _bed(-8, 8, 16 * 3 * 60 / 48),
    "bed_cloud": _bed(-9, 9, 24 * 3 * 60 / 56),
    "swirl": _bed(-9, 6, 20.0),
    "fall": _bed(-8, 6, 10.0),
    # features (one-shots under narration, ducked); `fade` caps a crossfade's fade-in
    "titles": _feature(70.0, -2, 3, 22.0, 0.0),
    "review": _feature(40.0, -8, 8, 0.0, 3.0),
    "drain": _feature(40.0, -11, 8, 0.0, 3.0),
    "chorus": _feature(31.0, -9, 8, 12.5, 3.0),
    "courtship": _feature(25.0, -9, 8, 18.0, 3.0),
    "newworld": _feature(26.0, -6, 6, 0.5, 0.05),
    "finale": _feature(45.0, -4, 6, 0.0, 1.0),
    "credits": _feature(180.0, 0, 0, 0.0, 0.0),
    # stings and cards (one-shots, never ducked)
    "card_flat": _sting(9.0, -6),
    "card_color": _sting(9.0, -6),
    "card_line": _sting(8.0, -6),
    "card_stranger": _sting(9.5, -6),
    "card_space": _sting(9.0, -5),
    "card_point": _sting(8.0, -8),
    "card_late": _sting(10.0, -6),
    "part_one": _sting(14.0, -5),
    "part_two": _sting(18.0, -5),
    "st_title": _sting(6.0, -4, 0.75),
    "st_higher": _sting(5.0, -10),
    "st_color": _sting(6.0, -8, 0.4),
    "st_hue": _sting(3.0, -12),
    "st_death": _sting(7.0, -2, 1.5),
    "st_sentence": _sting(8.0, -6),
    "st_millennium": _sting(9.0, -8),
    "st_paradise": _sting(8.0, -8, 3.0),
    "st_lost": _sting(4.0, -10),
    "st_dream": _sting(12.0, -8),
}
"""Every music cue of sound.md § 2.3 (47)."""


# ── files and plain sounds ──────────────────────────────────────────────────────────────────


def lookup(name: str) -> Cue:
    """The table entry of a music cue or an effect (names are unique across both tables)."""
    if name in CUES:
        return CUES[name]
    from flatland.sfx import EFFECTS

    if name in EFFECTS:
        return EFFECTS[name]
    raise KeyError(f"no cue or effect named {name!r}")


def path(name: str) -> Path:
    """`<root>/music/<name>.flac` (or `<root>/sfx/...` for an effect).

    Raises:
        FileNotFoundError: If the file has not been rendered yet.
    """
    c = lookup(name)
    p = (MUSIC_DIR if c.folder == "music" else SFX_DIR) / f"{name}.flac"
    if not p.is_file():
        raise FileNotFoundError(
            f"no file for {name!r} at {p}: render it with "
            f"`python tools/render_score.py {name}` (or set FLATLAND_MISSING=silent to draft without it)"
        )
    return p


def hit(name: str) -> float:
    """Seconds from the start of a cue's file to its hit (the moment aligned to a word)."""
    return lookup(name).hit


def cue(name: str, *, gain: float = 0.0, fade_in: float | None = None, fade_out: float | None = None,
        loop: float | None = None, duck: float | None = None) -> m.Sound:
    """A cue as a plain `m.Sound` at its level plus `gain` (sound.md § 8.1).

    A loop loops endlessly (`loop=None`: add it with `add_sound` and stop its clip) or for `loop`
    seconds. `fade_in` defaults to the cue's fade for loops and features, 0 for stings; `duck`
    applies ManimGX's own `Sound.duck(dB)`. Under narration use `ScoreMixin.bed` instead.
    """
    import manimgx as m

    c = lookup(name)
    s = m.Sound(path(name)).gain(c.level + gain)
    if c.kind == "loop":
        s = s.loop(loop)
    fi = fade_in if fade_in is not None else (c.fade if c.kind in ("loop", "feature") else 0.0)
    if fi:
        s = s.fade_in(fi)
    if fade_out:
        s = s.fade_out(fade_out)
    if duck:
        s = s.duck(duck)
    return s


_LOADED: OrderedDict[str, np.ndarray] = OrderedDict()


def samples(name: str) -> np.ndarray:
    """A cue's file as float32 `(n, 2)` at 48 kHz (a few files are kept in memory).

    With `FLATLAND_MISSING=silent` a missing file reads as silence of the cue's length.
    """
    if name in _LOADED:
        _LOADED.move_to_end(name)
        return _LOADED[name]
    try:
        p = path(name)
    except FileNotFoundError:
        if MISSING != "silent":
            raise
        print(f"score: {name!r} is not rendered yet; it plays as silence", file=sys.stderr)
        data = np.zeros((max(1, round(lookup(name).seconds * RATE)), 2), np.float32)
    else:
        try:
            import soundfile as sf

            data = sf.read(str(p), dtype="float32", always_2d=True)[0]
        except ImportError:  # ManimGX decodes 24-bit FLAC exactly (sound.md § 2.2)
            import manimgx as m

            data = np.asarray(m.Sound(p).samples, np.float32)
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
    data.flags.writeable = False
    _LOADED[name] = data
    while len(_LOADED) > 12:
        _LOADED.popitem(last=False)
    return data


# ── the mixin ───────────────────────────────────────────────────────────────────────────────


@dataclass
class _Event:
    time: float
    seq: int
    op: str  # "bed", "gain", "stop", "silence", "sting"
    layer: str | None = None
    name: str = ""
    gain: float = 0.0
    depth: float | None = None
    fade: float | None = None
    pan: float | None = None
    offset: float = 0.0
    carry: bool = False
    then: str | None = None
    overlap: float | None = None
    ramp: float = 0.0
    value: float = 0.0


@dataclass
class _Segment:
    name: str
    cue: Cue
    layer: str
    start: float
    offset: float
    fade_in: float
    gain: float
    depth: float
    pan: float | None
    carry: bool
    auto: list[tuple[float, float, float]] = field(default_factory=list)
    auto0: float = 0.0
    stop: float | None = None
    fade_out: float = 0.0
    length: float = math.inf  # seconds of file from `offset` (inf for a loop)

    @property
    def natural_end(self) -> float:
        return self.start + self.length

    def sounding(self, t: float) -> bool:
        return self.start <= t < self.natural_end and (self.stop is None or t < self.stop)


@dataclass
class _State:
    events: list[_Event] = field(default_factory=list)
    lines: list[tuple[float, Any]] = field(default_factory=list)
    variants: dict[str, int] = field(default_factory=dict)
    seq: int = 0


VARIANTS: dict[str, tuple[str, ...]] = {"tap": ("tap1", "tap2", "tap3", "tap4")}
"""Names that cycle through variant files when played (`sting("tap")`, `sfx.tap()`)."""


@cache
def _title_texts() -> frozenset[str]:
    """The texts of every title and card line, and of every line of the front matter and the
    Part II title (sound.md § 7.2: ducked at most `TITLE_DEPTH`)."""
    from flatland.lines import LINES_DIR

    out: set[str] = set()
    for f in sorted(LINES_DIR.glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        whole = data.get("section") in ("s00_front", "s12b_part2_title")
        for line in data.get("lines", []):
            if whole or line.get("kind") in ("title", "card"):
                out.add(" ".join(str(line.get("text", "")).split()))
    return frozenset(out)


def _tokens(text: str) -> list[str]:
    """Words for matching: split at white space and dashes, lowercased, letters and digits only."""
    out = []
    for piece in re.split(r"[\s\-\u2010-\u2015]+", text):
        t = "".join(ch for ch in piece.lower() if ch.isalnum())
        if t:
            out.append(t)
    return out


class ScoreMixin:
    """Music and effects for a narrated scene: `class FlatlandScene(ScoreMixin, m.Scene)`.

    Calls record events; `tear_down` renders every bed with the hold-envelope ducking of
    sound.md § 7.2 into one float32 stereo sound added with a negative `time_offset` (verified
    to land sample-exact in ManimGX 0.1.1), adds each sting, and writes the carry file of § 7.3.
    A subclass that overrides `tear_down` must call `super().tear_down()` at its end, after its
    last play, so the score sees the whole scene.

    Times (`at`, `hit_at`) are absolute scene seconds and may lie in the past (so a call can come
    after the line it refers to), but never before 0.
    """

    LEAD, HOLD, RELEASE = 0.35, 0.15, 1.4  # ducking envelope (§ 7.2)
    TITLE_DEPTH, END_FADE, XFADE = 3.0, 2.0, 3.0
    CARRY_FADE = 2.0  # a carry that cannot be honored fades in over this instead (§ 7.3)
    CUT_FADE = 0.05  # a cue cut short by the scene's end
    MIN_FADE = 0.01  # the shortest start or stop: no clicks
    GRID = 100  # gain points a second

    # ── recording ───────────────────────────────────────────────────────────────────────────

    def _score_state(self) -> _State:
        state = self.__dict__.get("_score")
        if state is None:
            state = self.__dict__["_score"] = _State()
        return state

    def _record(self, event: _Event) -> None:
        state = self._score_state()
        event.seq = state.seq
        state.seq += 1
        state.events.append(event)

    def _now(self, at: float | None) -> float:
        t = float(self.time) if at is None else float(at)  # type: ignore[attr-defined]
        if t < 0:
            raise ValueError(f"a sound cannot start before the scene does (time {t:.3f} s < 0)")
        return t

    def say(self, script: str, *animations: Any, voice: Any = None) -> Any:
        """Speak a line as `Scene.say` does, and record when it started and its `Speech`."""
        start = float(self.time)  # type: ignore[attr-defined]
        speech = super().say(script, *animations, voice=voice)  # type: ignore[misc]
        self.record_line(start, speech)
        return speech

    def record_line(self, start: float, speech: Any) -> None:
        """Record a line spoken by a play the scene built itself (its start in scene seconds,
        its `Speech`), as `say` does. The ducking reads the speech clips in `self.film.clips`;
        this record keeps the lines in order for the scene's own bookkeeping."""
        self._score_state().lines.append((float(start), speech))

    def word_time(self, phrase: str, *, edge: str = "start", line: int = -1) -> float:
        """The scene time of a phrase in a line already spoken.

        Args:
            phrase: Words of the line, matched case-insensitively without punctuation (words
                joined by a dash, as in "breakfast-bell", match either way).
            edge: "start" (the first word's start) or "end" (the last word's end).
            line: Which spoken line: -1 the last, -2 the one before, ...

        Raises:
            ValueError: If no line was spoken, or the phrase is not in the line.
        """
        if edge not in ("start", "end"):
            raise ValueError(f"edge is 'start' or 'end', not {edge!r}")
        clips = [c for c in self.film.clips if getattr(c.sound, "speaks", False)]  # type: ignore[attr-defined]
        clips.sort(key=lambda c: c.start)
        if not clips:
            raise ValueError("word_time: no line has been spoken yet")
        try:
            clip = clips[line]
        except IndexError:
            raise ValueError(f"word_time: line {line} does not exist ({len(clips)} spoken)") from None
        speech = clip.sound
        pieces: list[tuple[str, float, float]] = []
        for w in speech.words:
            for tok in _tokens(w.text):
                pieces.append((tok, w.start, w.end))
        want = _tokens(phrase)
        if not want:
            raise ValueError(f"word_time: {phrase!r} has no words")
        toks = [p[0] for p in pieces]
        for i in range(len(toks) - len(want) + 1):
            if toks[i : i + len(want)] == want:
                w = pieces[i][1] if edge == "start" else pieces[i + len(want) - 1][2]
                return float(clip.start) + w
        raise ValueError(f"word_time: {phrase!r} is not in the line {speech.text!r}")

    def bed(self, name: str, *, layer: str | None = None, gain: float = 0.0, depth: float | None = None,
            fade: float | None = None, at: float | None = None, pan: float | None = None, offset: float = 0.0,
            hit_at: float | None = None, carry: bool = False, then: str | None = None,
            overlap: float | None = None) -> None:
        """Play a loop (endlessly, from `offset` seconds into the file) or a feature (once),
        ducked under speech (sound.md § 8.3).

        Args:
            name: A music cue or an effect (an ambience loop goes on the layer "ambience").
            layer: One cue plays per layer; starting a cue on a busy layer crossfades. Default
                "music" for music cues, "ambience" for effects.
            gain: dB added to the cue's level.
            depth: The dip while someone speaks (default: the cue's).
            fade: Fade-in (default: the cue's); on a busy layer, the crossfade's length
                (default `XFADE`), which a feature's entrance takes only up to its table fade.
            at: Start time (default: now).
            pan: -1 to 1, ManimGX's balance law.
            offset: Seconds into the file to start from.
            hit_at: Start so that the cue's hit falls at this time instead of `at`.
            carry: Continue the bed into the next part of the section (§ 7.3); in a later part,
                continue it from where the previous part left it, from the scene's start.
            then: For a feature: a bed to start when it ends, overlapping by `overlap` (3 s).
            overlap: See `then`.
        """
        c = lookup(name)
        path(name) if MISSING != "silent" else None
        if then is not None:
            if c.kind == "loop":
                raise ValueError(f"bed({name!r}, then=...): only a one-shot feature can have a 'then'")
            lookup(then)
        if hit_at is not None:
            start = float(hit_at) - (0.0 if c.kind == "loop" else c.hit - offset)
        else:
            start = self._now(at)
        if start < 0:
            raise ValueError(f"bed({name!r}): its start {start:.3f} s would be before the scene's start")
        if pan is not None and not -1.0 <= pan <= 1.0:
            raise ValueError(f"pan must lie in [-1, 1], not {pan}")
        self._record(_Event(start, 0, "bed", layer or ("music" if c.folder == "music" else "ambience"), name,
                            gain=gain, depth=depth, fade=fade, pan=pan, offset=offset, carry=carry, then=then,
                            overlap=overlap))

    def bed_gain(self, layer: str, decibels: float, *, ramp: float = 2.0, at: float | None = None) -> None:
        """Move a layer's gain to `decibels` relative to its cue's level, over `ramp` seconds
        (cosine) from `at`. A new cue on the layer starts again at 0 dB."""
        self._record(_Event(self._now(at), 0, "gain", layer, ramp=max(0.0, ramp), value=float(decibels)))

    def bed_stop(self, layer: str = "music", *, fade: float = 2.5, at: float | None = None) -> None:
        """Fade a layer out over `fade` seconds from `at` (default now)."""
        self._record(_Event(self._now(at), 0, "stop", layer, fade=max(0.0, fade)))

    def silence(self, *, fade: float = 1.5, at: float | None = None) -> None:
        """Stop every layer (stings already placed play on)."""
        self._record(_Event(self._now(at), 0, "silence", None, fade=max(0.0, fade)))

    def sting(self, name: str, *, at: float | None = None, hit_at: float | None = None, gain: float = 0.0,
              pan: float | None = None) -> None:
        """Place a one-shot (sting, card, or effect) at its level, not ducked.

        Args:
            name: A one-shot cue or effect; "tap" cycles through `tap1` … `tap4`.
            at: Start time (default now).
            hit_at: Start so that the cue's hit falls at this time instead.
            gain: dB added to its level.
            pan: -1 to 1, ManimGX's balance law.
        """
        if name in VARIANTS:
            state = self._score_state()
            k = state.variants.get(name, 0)
            state.variants[name] = k + 1
            name = VARIANTS[name][k % len(VARIANTS[name])]
        c = lookup(name)
        if c.kind == "loop":
            raise ValueError(f"sting({name!r}): a loop plays with bed()")
        path(name) if MISSING != "silent" else None
        start = float(hit_at) - c.hit if hit_at is not None else self._now(at)
        if start < 0:
            raise ValueError(f"sting({name!r}): its start {start:.3f} s would be before the scene's start")
        self._record(_Event(start, 0, "sting", None, name, gain=gain, pan=pan))

    # ── rendering at the end of the scene ───────────────────────────────────────────────────

    def tear_down(self) -> None:
        """Render the score of the scene (beds, stings, carry), then the base class's tear_down."""
        self._score_render()
        super().tear_down()  # type: ignore[misc]

    def _part_name(self) -> str:
        return getattr(self, "part", None) or type(self).__name__

    def _predecessor(self) -> str | None:
        section = getattr(self, "section", "") or ""
        if not section:
            return None
        try:
            from flatland.lines import load

            parts = [p.scene for p in load(section).parts]
        except Exception:  # noqa: BLE001: no line file, or no parts yet
            return None
        me = self._part_name()
        if me in parts and parts.index(me) > 0:
            return parts[parts.index(me) - 1]
        return None

    def _carry_in(self, layer: str, name: str) -> tuple[float, float] | None | bool:
        """`(pos, gain)` from the previous part's carry file; False if this part has no
        predecessor; None if the file is missing, names another cue, or is stale.

        Stale means older than the start of the previous part's last render, as its record
        says (`RENDERS_DIR/<scene file stem>-<Scene>.json`, field "started"): the carry is
        written at that render's `tear_down`, after it started and before its video exists
        (render_film renames the video into place at the very end), so a carry older than
        "started" was left by an earlier render. Without a record (a CLI render) the file is
        taken as it is."""
        before = self._predecessor()
        if before is None:
            return False
        f = CARRY_DIR / f"{before}.json"
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            entry = data["layers"][layer]
        except (OSError, ValueError, KeyError):
            return None
        if entry.get("name") != name:
            return None
        started = self._started_of(before)
        if started is not None and f.stat().st_mtime < started:
            return None  # the previous part was rendered again since: the position is stale
        return float(entry["pos"]), float(entry.get("gain", 0.0))

    def _started_of(self, scene: str) -> float | None:
        """When the last render of a part of this scene file started, from its record."""
        import inspect

        try:
            stem = Path(inspect.getfile(type(self))).stem
            record = json.loads((RENDERS_DIR / f"{stem}-{scene}.json").read_text(encoding="utf-8"))
            return float(record["started"])
        except (OSError, TypeError, ValueError, KeyError):
            return None

    def _speech_windows(self) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
        lines, titles = [], []
        whole = (getattr(self, "section", "") or "") in ("s00_front", "s12b_part2_title")
        texts = _title_texts() if not whole else frozenset()
        for c in self.film.clips:  # type: ignore[attr-defined]
            s = c.sound
            if not getattr(s, "speaks", False):
                continue
            a = float(c.start)
            b = a + s.duration
            if c.end is not None:
                b = min(b, float(c.end))
            if b <= a:
                continue
            title = whole or " ".join(str(getattr(s, "text", "")).split()) in texts
            (titles if title else lines).append((a, b))
        return lines, titles

    def _windows(self, spans: list[tuple[float, float]], tg: np.ndarray) -> np.ndarray:
        """`max_i w_i(t)` on the grid: 0 before `a − LEAD`, cosine up to 1 at `a`, 1 until
        `b + HOLD`, cosine down to 0 over `RELEASE` (sound.md § 7.2)."""
        w = np.zeros(len(tg))
        lead, hold, rel = self.LEAD, self.HOLD, self.RELEASE
        for a, b in spans:
            i0 = max(0, int(np.searchsorted(tg, a - lead)))
            i1 = min(len(tg), int(np.searchsorted(tg, b + hold + rel)) + 1)
            t = tg[i0:i1]
            up = np.clip((t - (a - lead)) / lead, 0.0, 1.0)
            down = np.clip((t - (b + hold)) / rel, 0.0, 1.0)
            wi = np.where(t < a, 0.5 - 0.5 * np.cos(np.pi * up),
                          np.where(t <= b + hold, 1.0, 0.5 + 0.5 * np.cos(np.pi * down)))
            w[i0:i1] = np.maximum(w[i0:i1], wi)
        return w

    def _segments(self, events: list[_Event], end: float) -> list[_Segment]:
        """Run each layer's events in time order into segments (one cue playing once)."""
        layers = sorted({e.layer for e in events if e.layer is not None})
        out: list[_Segment] = []
        for layer in layers:
            evs = sorted((e for e in events if e.layer == layer or e.op == "silence"), key=lambda e: (e.time, e.seq))
            alive: list[_Segment] = []  # what may still sound on the layer; the last is current
            pending: tuple[float, str, float, bool] | None = None
            i = 0
            while True:
                nxt = evs[i] if i < len(evs) else None
                if pending is not None and pending[0] < end and (nxt is None or pending[0] <= nxt.time):
                    t, name, overlap, carry = pending
                    c = lookup(name)
                    seg = _Segment(name, c, layer, t, 0.0, max(self.MIN_FADE, overlap), 0.0, c.depth, None, carry,
                                   length=math.inf if c.kind == "loop" else c.seconds)
                    out.append(seg)
                    alive.append(seg)  # the feature it follows rings out by itself
                    pending = None
                    continue
                if nxt is None:
                    break
                e, i = nxt, i + 1
                sounding = [s for s in alive if s.sounding(e.time)]
                if e.op == "bed":
                    c = lookup(e.name)
                    length = math.inf if c.kind == "loop" else max(0.0, c.seconds - e.offset)
                    start, offset, auto0 = e.time, e.offset, 0.0
                    if sounding:
                        x = self.XFADE if e.fade is None else e.fade
                        for s in sounding:
                            s.stop, s.fade_out = e.time, max(self.MIN_FADE, x)
                        fade_in = x if c.kind == "loop" else min(x, c.fade)
                    else:
                        fade_in = c.fade if e.fade is None else e.fade
                    if e.carry:
                        carried = self._carry_in(layer, e.name)
                        if isinstance(carried, tuple):
                            start, offset, auto0, fade_in = 0.0, carried[0], carried[1], 0.0
                            if e.time > 0.05:
                                print(f"score: bed({e.name!r}, carry=True) continues the previous part from 0 s, "
                                      f"not from {e.time:.2f} s", file=sys.stderr)
                        elif carried is None:
                            fade_in = self.CARRY_FADE
                    seg = _Segment(e.name, c, layer, start, offset, max(0.0, fade_in), e.gain,
                                   c.depth if e.depth is None else e.depth, e.pan, e.carry, auto0=auto0, length=length)
                    out.append(seg)
                    alive = [seg]
                    pending = None
                    if e.then is not None:
                        ov = 3.0 if e.overlap is None else e.overlap
                        pending = (max(start, seg.natural_end - ov), e.then, ov, e.carry)
                elif e.op == "gain":
                    if alive and alive[-1].sounding(e.time):
                        alive[-1].auto.append((e.time, e.ramp, e.value))
                    else:
                        print(f"score: bed_gain({layer!r}) at {e.time:.2f} s: nothing plays there", file=sys.stderr)
                elif e.op in ("stop", "silence"):
                    for s in sounding:
                        s.stop, s.fade_out = e.time, max(self.MIN_FADE, e.fade or 0.0)
                    alive, pending = [], None
        return out

    @staticmethod
    def _automation(seg: _Segment, tg: np.ndarray) -> np.ndarray:
        v = np.full(len(tg), seg.auto0)
        for t0, ramp, target in sorted(seg.auto, key=lambda p: p[0]):
            k = int(np.searchsorted(tg, t0))
            start = float(v[min(k, len(v) - 1)]) if len(v) else 0.0
            if ramp > 0:
                a = np.clip((tg - t0) / ramp, 0.0, 1.0)
                shaped = start + (target - start) * (0.5 - 0.5 * np.cos(np.pi * a))
            else:
                shaped = np.full(len(tg), float(target))
            v = np.where(tg >= t0, shaped, v)
        return v

    def _score_render(self) -> None:
        state = self.__dict__.get("_score")
        if state is None or not state.events:
            self._write_carry({}, None)
            return
        import manimgx as m
        from manimgx.animation import clock

        now = clock.now
        end = float(now)
        fps = clock.rational(m.config.frame_rate)
        frames = math.ceil(now * fps) + 1  # the closing frame (sound_render.md § 5.5)
        video_end = float(frames / fps)
        total = round(frames / fps * RATE)
        stings = [e for e in state.events if e.op == "sting"]
        segments = self._segments([e for e in state.events if e.op != "sting"], end)
        for s in [s for s in segments if s.start >= end]:
            print(f"score: bed {s.name!r} at {s.start:.2f} s starts after the scene ends ({end:.2f} s)", file=sys.stderr)
        segments = [s for s in segments if s.start < end]

        if segments:
            lines, titles = self._speech_windows()
            tg = np.arange(0, math.ceil(video_end * self.GRID) + 2) / self.GRID
            w_line, w_title = self._windows(lines, tg), self._windows(titles, tg)
            first = min(round(s.start * RATE) for s in segments)
            bus = np.zeros((total - first, 2), np.float32)
            carry_out: dict[str, dict[str, Any]] = {}
            for seg in segments:
                self._render_segment(seg, bus, first, total, end, tg, w_line, w_title, carry_out)
            if np.any(bus):  # an exact Fraction offset: the bus lands on its sample
                self.add_sound(m.Sound(bus, rate=RATE), time_offset=Fraction(first, RATE) - now)  # type: ignore[attr-defined]
            del bus
            self._write_carry(carry_out, video_end)
        else:
            self._write_carry({}, video_end)

        for e in stings:
            c = lookup(e.name)
            if e.time >= end:
                print(f"score: sting {e.name!r} at {e.time:.2f} s starts after the scene ends ({end:.2f} s)",
                      file=sys.stderr)
                continue
            data = samples(e.name)
            room = total - round(e.time * RATE)
            x = np.asarray(data, np.float32) * np.float32(10.0 ** ((c.level + e.gain) / 20.0))
            if len(x) > room:
                lost = (len(x) - room) / RATE
                x = x[:room].copy()
                k = min(room, round(self.CUT_FADE * RATE))
                x[room - k :] *= np.linspace(1.0, 0.0, k, dtype=np.float32)[:, None]
                if lost > 0.1:
                    print(f"score: sting {e.name!r} at {e.time:.2f} s is cut {lost:.2f} s short: the scene ends first",
                          file=sys.stderr)
            if e.pan:
                x[:, 0] *= min(1.0, 1.0 - e.pan)
                x[:, 1] *= min(1.0, 1.0 + e.pan)
            self.add_sound(m.Sound(x, rate=RATE), time_offset=e.time - end)  # type: ignore[attr-defined]

    def _render_segment(self, seg: _Segment, bus: np.ndarray, first: int, total: int, end: float, tg: np.ndarray,
                        w_line: np.ndarray, w_title: np.ndarray, carry_out: dict[str, dict[str, Any]]) -> None:
        data = samples(seg.name)
        n_file = len(data)
        loop = seg.cue.kind == "loop"
        s0 = round(seg.start * RATE)
        o0 = round(seg.offset * RATE) % n_file if loop else round(seg.offset * RATE)
        stop_end = math.inf if seg.stop is None else seg.stop + seg.fade_out
        natural = seg.natural_end
        still = seg.stop is None and natural > end
        carried = still and seg.carry
        if carried:
            s1 = total
        else:
            s1 = min(total, math.ceil(min(stop_end, natural, end) * RATE) + 1)
        if not loop:
            s1 = min(s1, s0 + n_file - o0)
        if s1 <= s0:
            return
        if still and not carried and not loop:
            print(f"score: feature {seg.name!r} at {seg.start:.2f} s is cut {natural - end:.2f} s short: "
                  "the scene ends first", file=sys.stderr)
        g0, g1 = max(0, int(seg.start * self.GRID) - 1), min(len(tg), int(s1 / RATE * self.GRID) + 3)
        tgs = tg[g0:g1]
        duck = np.maximum(seg.depth * w_line[g0:g1], min(seg.depth, self.TITLE_DEPTH) * w_title[g0:g1])
        gain_db = seg.cue.level + seg.gain + self._automation(seg, tgs) - duck
        lin = 10.0 ** (gain_db / 20.0)
        left = min(1.0, 1.0 - seg.pan) if seg.pan else 1.0
        right = min(1.0, 1.0 + seg.pan) if seg.pan else 1.0
        chunk = 10 * RATE
        for a in range(s0, s1, chunk):
            b = min(s1, a + chunk)
            idx = np.arange(a, b)
            t = idx / RATE
            g = np.interp(t, tgs, lin)
            if seg.fade_in > 0:
                g *= 0.5 - 0.5 * np.cos(np.pi * np.clip((t - seg.start) / seg.fade_in, 0.0, 1.0))
            if seg.stop is not None:
                g *= 0.5 + 0.5 * np.cos(np.pi * np.clip((t - seg.stop) / seg.fade_out, 0.0, 1.0))
            if not carried:
                tail = self.END_FADE if loop else self.CUT_FADE
                g *= 0.5 + 0.5 * np.cos(np.pi * np.clip((t - (end - tail)) / tail, 0.0, 1.0))
            src = (o0 + (idx - s0)) % n_file if loop else o0 + (idx - s0)
            x = data[src] * g[:, None].astype(np.float32)
            if seg.pan:
                x[:, 0] *= left
                x[:, 1] *= right
            bus[a - first : b - first] += x
        if carried:
            pos = ((o0 + (total - s0)) % n_file) / RATE
            carry_out[seg.layer] = {"name": seg.name, "pos": pos,
                                    "gain": float(self._automation(seg, np.array([total / RATE]))[0])}

    def _write_carry(self, layers: dict[str, dict[str, Any]], video_end: float | None) -> None:
        f = CARRY_DIR / f"{self._part_name()}.json"
        if not layers:
            if f.is_file():
                f.unlink()
            return
        video = getattr(self.film, "video", None)  # type: ignore[attr-defined]
        payload = {"layers": layers, "end": video_end, "video": str(video) if video else None,
                   "written": time.time()}
        CARRY_DIR.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(payload, indent=1), encoding="utf-8")
