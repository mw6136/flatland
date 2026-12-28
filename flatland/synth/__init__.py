"""The film's synthesis engine: every music cue and effect computed with numpy (docs/sound.md § 5).

Modules, in dependency order:

- `notation`: pitch names, durations, the bar-checked score parser (§ 4.1).
- `dsp`: placement and panning, envelopes, FFT and STFT filters, noise, loops, `Track` (§ 5.2 to
  § 5.4, § 5.8).
- `instruments`: plucked string, music box, celesta, bells, pad, choir, drone, Shepard notes (§ 5.2).
- `reverb`: the synthetic stereo rooms and convolution (§ 5.5).
- `dynamics`: the BS.1770 meter, true peak, compressor, limiter, normalization (§ 5.6, § 5.7).
- `score`: the registry of cue builders and the pipeline that turns a `Render` into a finished
  file (§ 5.8, § 9). The builders live in `cues_a`, `cues_b`, and `effects`.

Everything is deterministic: a cue's random streams come from `rng(name, k)`.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    from flatland.synth.dsp import Track
    from flatland.synth.reverb import Room

SR = 48_000
"""The sample rate of every file: ManimGX's rate, so nothing is resampled at load."""


def seed(name: str) -> int:
    """The base seed of a cue: `zlib.crc32(name.encode())` (sound.md § 1.4)."""
    return zlib.crc32(name.encode())


def rng(name: str, k: int = 0) -> np.random.Generator:
    """The k-th random stream of a cue, `default_rng(crc32(name) + k)`; never the global one.

    Args:
        name: The cue's name.
        k: Which stream (use a different k for each independent use inside a cue).

    Returns:
        A seeded numpy generator.
    """
    return np.random.default_rng(seed(name) + k)


@dataclass
class Render:
    """What a cue builder returns: the dry stems of a cue and how to finish them.

    The pipeline (`score.process`) fills every field left as None from the cue's table entry in
    `flatland.music.CUES` or `flatland.sfx.EFFECTS`, sums the stems, adds each room's reverb
    (circularly for loops), band-limits, compresses (music only), normalizes, limits, and checks.

    Attributes:
        name: The cue's name, as in the tables.
        stems: Name to stem: a `dsp.Track` (preferred: it folds loops and records what the
            linear-render check needs) or a finished stereo array, `(n, 2)` float. For a loop an
            array must hold exactly one period and already be seamless.
        room: The room every stem is sent to unless `sends` names another: a name of
            `reverb.ROOMS` or a `reverb.Room`; "none" for a dry cue.
        wet: The send level of that room (sound.md § 5.5: added as `dry + wet × (x ⊛ IR)`).
        sends: Per-stem overrides, stem name to `(room, wet)`.
        kind: "loop" or "oneshot"; None takes the table's (a "feature" or "sting" is a one-shot).
        seconds: The period or the length; None takes the table's.
        hit: Seconds from the start to the aligned moment; None takes the table's.
        compress: Whether the gentle bus compressor runs; None means True for music cues and
            False for effects.
        onset_at_zero: The score puts an onset at time 0 of a loop, so the seam check does not
            require the RMS of the last and first 50 ms to match.
        notes: Free text for the manifest (what was built), optional.
    """

    name: str
    stems: dict[str, Track | np.ndarray]
    room: str | Room = "none"
    wet: float = 0.0
    sends: dict[str, tuple[str | Room, float]] = field(default_factory=dict)
    kind: str | None = None
    seconds: float | None = None
    hit: float | None = None
    compress: bool | None = None
    onset_at_zero: bool = False
    notes: str = ""
    extra: dict[str, Any] = field(default_factory=dict)
