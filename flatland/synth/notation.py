"""How the score is typed: pitch names, durations, and a bar-checked parser (docs/sound.md § 4.1).

    >>> parse("A4:q D5:q E5:q | F5:h E5:e D5:e", "3/4")[:2]
    [Event(start=0.0, length=1.0, pitches=[69], tie=False), Event(start=1.0, length=1.0, ...)]

- Pitch in scientific notation, A4 = 440 Hz, C4 = middle C, equal temperament; `#` and `b`.
- Durations in quarter-note beats: `w` 4, `h` 2, `q` 1, `e` ½, `s` ¼; a dot multiplies by 1.5,
  a trailing `3` by ⅔ (triplets), `+` adds (`w+h` = 6); a trailing `~` ties the note to the next
  note of the same pitch.
- Tokens: `A4:q` a note, `r:q` a rest, `[D3 A3]:h.` a chord, `|` a bar line (checked: every bar
  must sum to the meter).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import NamedTuple

from flatland.synth import SR

_STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_LEN = {"w": 4.0, "h": 2.0, "q": 1.0, "e": 0.5, "s": 0.25}
_NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
_TOKEN = re.compile(r"\[[^\]]*\]:\S+|\S+")
_PITCH = re.compile(r"([A-G])(#|b)?(-?\d+)")
_DURATION = re.compile(r"([whqes])(\.?)(3?)")


class Event(NamedTuple):
    """One note or chord of a parsed passage (a rest makes no event).

    Attributes:
        start: Onset in quarter-note beats from the start of the passage.
        length: Duration in beats.
        pitches: MIDI numbers (one for a note, several for a chord).
        tie: The note is tied to the next note of the same pitch (`~`).
    """

    start: float
    length: float
    pitches: list[int]
    tie: bool


def midi(name: str) -> int:
    """The MIDI number of a pitch name: `midi("A4")` is 69, `midi("Bb1")` 34, `midi("C#5")` 73.

    Raises:
        ValueError: If the name is not a pitch.
    """
    m = _PITCH.fullmatch(name.strip())
    if not m:
        raise ValueError(f"not a pitch name: {name!r} (write e.g. A4, C#5, Bb1)")
    return _STEP[m[1]] + {"#": 1, "b": -1, None: 0}[m[2]] + 12 * (int(m[3]) + 1)


def hz(note: float | str) -> float:
    """The frequency of a MIDI number (fractions detune) or a pitch name, A4 = 440 Hz."""
    m = midi(note) if isinstance(note, str) else float(note)
    return 440.0 * 2.0 ** ((m - 69.0) / 12.0)


def name(number: int) -> str:
    """The pitch name of a MIDI number, with flats for B♭, E♭, A♭: `name(70)` is "Bb4"."""
    return f"{_NAMES[number % 12]}{number // 12 - 1}"


def beats(code: str) -> float:
    """The length in quarter-note beats of a duration code: "q" 1, "h." 3, "e3" ⅓, "w+h" 6.

    A trailing tie mark `~` is ignored here (see `parse`).

    Raises:
        ValueError: If the code is not a duration.
    """
    total = 0.0
    for part in code.rstrip("~").split("+"):
        m = _DURATION.fullmatch(part)
        if not m:
            raise ValueError(f"not a duration: {part!r} (w h q e s, a dot, a trailing 3, +)")
        total += _LEN[m[1]] * (1.5 if m[2] else 1.0) * (2.0 / 3.0 if m[3] else 1.0)
    return total


def meter_beats(meter: str | float | None) -> float | None:
    """Quarter-note beats in a bar: "3/4" 3, "2/4" 2, "6/4" 6, "6/8" 3, "7/8" 3.5; a number as is."""
    if meter is None or isinstance(meter, int | float):
        return None if meter is None else float(meter)
    num, den = meter.split("/")
    return 4.0 * int(num) / int(den)


def parse(text: str, meter: str | float | None = None) -> list[Event]:
    """The events of a passage, `[(start_beat, length_beats, [midi, ...], tie)]`.

    Args:
        text: Tokens separated by spaces, bars by `|` (see the module docstring).
        meter: "3/4", "6/8", ... or beats per bar; every bar must sum to it. None skips the
            check (a free passage such as a glissando).

    Returns:
        The notes and chords in order; rests advance time and make no event.

    Raises:
        ValueError: On a bad token, or a bar that does not sum to the meter.
    """
    per_bar = meter_beats(meter)
    events: list[Event] = []
    t = 0.0
    bars = [b for b in text.split("|")]
    for number, bar in enumerate(bars, 1):
        tokens = _TOKEN.findall(bar)
        if not tokens:
            continue
        length = 0.0
        for token in tokens:
            if ":" not in token:
                raise ValueError(f"bar {number}: token {token!r} has no duration (write A4:q)")
            pitch, code = token.rsplit(":", 1)
            d = beats(code)
            if pitch != "r":
                names = pitch.strip("[]").split()
                if not names:
                    raise ValueError(f"bar {number}: empty chord in {token!r}")
                events.append(Event(t, d, [midi(n) for n in names], code.endswith("~")))
            t += d
            length += d
        if per_bar is not None and abs(length - per_bar) > 1e-9:
            raise ValueError(
                f"bar {number} has {length:g} beats, the meter {meter} needs {per_bar:g}: {bar.strip()!r}"
            )
    return events


def tied(events: Iterable[Event]) -> list[Event]:
    """The events with every tie resolved: a tied note and the next note of the same pitches
    that starts where it ends become one longer note."""
    out: list[Event] = []
    for e in events:
        if out and out[-1].tie and out[-1].pitches == e.pitches and abs(out[-1].start + out[-1].length - e.start) < 1e-9:
            last = out.pop()
            e = Event(last.start, last.length + e.length, e.pitches, e.tie)
        out.append(e)
    return out


def total_beats(text: str) -> float:
    """The length of a passage in beats, rests included."""
    return sum(beats(t.rsplit(":", 1)[1]) for t in _TOKEN.findall(text.replace("|", " ")))


def seconds(beat: float, bpm: float) -> float:
    """The time of a beat at a tempo in quarter notes a minute: `beat × 60/bpm`."""
    return beat * 60.0 / bpm


def onset(beat: float, bpm: float) -> int:
    """The sample where a beat starts: `round(beat × 60/bpm × 48000)` (sound.md § 4.1)."""
    return round(beat * 60.0 / bpm * SR)
