"""The rooms: synthetic stereo impulse responses and convolution (docs/sound.md § 5.5).

An impulse response is built once per room and process: independent seeded noise per channel,
split into nine octave bands (62.5 Hz to 16 kHz, raised-cosine masks on a log-frequency axis
that sum to one), each band decaying with its own RT60 (interpolated in log frequency between the
room's 125 Hz, 1 kHz, and 8 kHz values), a predelay, a 20 ms fade-in, sparse early reflections
(the right channel's taps up to 3 ms later than the left's), unit energy per channel.

Wet signals are added as `dry + wet × (x ⊛ IR)`; loops convolve circularly (one linear
convolution whose tail is folded onto the start), which equals the steady state of endless
playback.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np

from flatland.synth import SR
from flatland.synth.dsp import fast_len, samples, t_axis, wrap_loop


@dataclass(frozen=True)
class Room:
    """A room's acoustics.

    Attributes:
        rt_low: RT60 at 125 Hz, seconds.
        rt_mid: RT60 at 1 kHz.
        rt_high: RT60 at 8 kHz.
        predelay: Seconds before the diffuse tail.
        early: Number of early reflections.
        early_range: Their delays, seconds (from, to).
        early_gains: Their gains (from, to), before a 50 ms exponential decay.
        seed: Seed of the noise and the taps.
    """

    rt_low: float
    rt_mid: float
    rt_high: float
    predelay: float
    early: int
    early_range: tuple[float, float] = (0.004, 0.060)
    early_gains: tuple[float, float] = (0.2, 0.6)
    seed: int = 1884

    def but(self, **changes: float) -> Room:
        """A variant of this room (a darker hall: `ROOMS["hall"].but(rt_high=1.0)`)."""
        return replace(self, **changes)

    @property
    def length(self) -> float:
        """The impulse response's length in seconds: 1.2 × the longest RT60 plus the predelay."""
        return 1.2 * max(self.rt_low, self.rt_mid, self.rt_high) + self.predelay


def _seed(name: str) -> int:
    return zlib.crc32(name.encode()) & 0x7FFFFFFF


ROOMS: dict[str, Room] = {
    "parlor": Room(1.9, 1.6, 0.8, 0.018, 10, seed=_seed("parlor")),
    "hall": Room(3.4, 3.0, 1.6, 0.030, 12, seed=_seed("hall")),
    "space": Room(4.0, 3.6, 2.2, 0.040, 14, seed=_seed("space")),
    "line": Room(4.5, 4.0, 1.4, 0.050, 6, seed=_seed("line")),
    "cell": Room(1.1, 0.9, 0.5, 0.006, 8, (0.003, 0.025), (0.4, 0.7), seed=_seed("cell")),
    "street": Room(1.2, 1.0, 0.5, 0.012, 10, seed=_seed("street")),
}
"""The rooms of sound.md § 5.5 (typical wet: parlor 0.18 to 0.28, hall 0.35, space 0.40, line
0.45, cell 0.30, street 0.20); "none" means dry."""


def room(spec: str | Room) -> Room | None:
    """The `Room` for a name or a `Room` (None for "none")."""
    if isinstance(spec, Room):
        return spec
    if spec == "none":
        return None
    try:
        return ROOMS[spec]
    except KeyError:
        raise KeyError(f"no room {spec!r}; rooms: {', '.join(ROOMS)}, none") from None


@lru_cache(maxsize=32)
def synth_ir(spec: str | Room) -> np.ndarray:
    """The stereo impulse response of a room, `(M, 2)` float64, unit energy per channel."""
    r = room(spec)
    if r is None:
        raise ValueError("the room 'none' has no impulse response")
    n = samples(r.length)
    t = t_axis(n)
    rng = np.random.default_rng(r.seed)
    centers = 62.5 * 2.0 ** np.arange(9)
    rts = np.interp(np.log2(centers), np.log2([125.0, 1000.0, 8000.0]), [r.rt_low, r.rt_mid, r.rt_high])
    size = fast_len(n)
    lf = np.log2(np.maximum(np.fft.rfftfreq(size, 1.0 / SR), 1.0))
    ir = np.zeros((n, 2))
    for ch in range(2):
        spectrum = np.fft.rfft(rng.standard_normal(size))
        acc = np.zeros(n)
        for c, rt in zip(centers, rts):
            w = np.clip(1.0 - np.abs(lf - np.log2(c)), 0.0, 1.0)
            if c == centers[0]:
                w = np.where(lf < np.log2(c), 1.0, w)  # the lowest band takes everything below
            if c == centers[-1]:
                w = np.where(lf > np.log2(c), 1.0, w)  # the highest band everything above
            w = 0.5 - 0.5 * np.cos(np.pi * w)
            acc += np.fft.irfft(spectrum * w, size)[:n] * np.exp(-6.9078 * t / rt)
        ir[:, ch] = acc
    pd = samples(r.predelay)
    ir = np.concatenate([np.zeros((pd, 2)), ir[: n - pd]])
    onset = samples(0.02)
    ir[pd : pd + onset] *= np.linspace(0.0, 1.0, onset)[:, None]
    lo, hi = r.early_range
    glo, ghi = r.early_gains
    for _ in range(r.early):
        d = samples(rng.uniform(lo, hi))
        g = rng.uniform(glo, ghi) * np.exp(-d / SR / 0.05)
        ir[d, 0] += g * rng.choice([-1.0, 1.0])
        ir[min(n - 1, d + samples(rng.uniform(0.0, 0.003))), 1] += g * rng.choice([-1.0, 1.0])
    ir /= np.sqrt(np.sum(ir**2, axis=0))[None, :]
    ir.flags.writeable = False
    return ir


def convolve(x: np.ndarray, ir: np.ndarray, *, circular: bool = False) -> np.ndarray:
    """x `(n, 2)` (or mono, sent to both channels) convolved per channel with a stereo IR.

    Args:
        x: The signal.
        ir: `(M, 2)` impulse response.
        circular: x is one period of a loop: the result is one period of what endless
            playback produces (the linear convolution's tail folded onto the start).

    Returns:
        `(n, 2)`: for a one-shot the tail beyond n is dropped (give one-shots their tail in
        their length).
    """
    X = np.stack([x, x], axis=1) if x.ndim == 1 else x
    n, m = len(X), len(ir)
    size = fast_len(n + m - 1)
    spec_x = np.fft.rfft(X, size, axis=0)
    spec_h = np.fft.rfft(ir, size, axis=0)
    y = np.fft.irfft(spec_x * spec_h, size, axis=0)[: n + m - 1]
    return wrap_loop(y, n) if circular else y[:n]


def reverb(x: np.ndarray, spec: str | Room, wet: float, *, circular: bool = False) -> np.ndarray:
    """The wet part, `wet × (x ⊛ IR)`, as long as x (zeros for the room "none" or wet 0)."""
    r = room(spec)
    X = np.stack([x, x], axis=1) if x.ndim == 1 else x
    if r is None or wet == 0:
        return np.zeros_like(X, dtype=np.float64)
    return wet * convolve(X, synth_ir(r), circular=circular)
