"""Pointland (§ 20): pure black and one small bright point, the Monarch, who is his own World
(bible § 6.3, § 11.9).

Sizes are given in u at POINT width (4 u) and kept on screen at any shot by `restroke`, because
the Point "has no size to resolve": zooming in changes nothing (§ 20).

Deviation from bible § 6.3: the Monarch's two halo discs are smoothed into ten (see
`_halo_discs`), because two flat discs read as a gray target rather than as light; the summed
levels at 0.03 u and at the rim are kept.

Library pass 2 (docs/library_requests.md § 2.4, script/s20.md LR4 to LR6): `Monarch.seen()`,
the Point as the sight strip sees it (a lustrous point, luminance 1.3); `Monarch.eye_point()`,
so whatever takes a figure's eye (`diagram.rings`, whose `returning=True` ring is "what It
utters, that It hears") takes the Point; `Monarch.absorb`, rings closing on the Point;
`Monarch.pulse` and `Monarch.tinkle`, the halo's bumps and flicker. Each animation is a pure
tween. ManimGX clamps a tween's paint to its two ends, so a flicker can only rise from the
halo's level and fall back: `tinkle` swings between the level and (1 + 2 × depth) times it, the
same 30 % from trough to crest as the script's "±15 %". The halo's tweens (`beam` too) are
`Transform`s between keyframes (`_fill_to`), so one taken over by a later tween on another cue
never snaps back to its own target when it ends.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Self

import numpy as np

import manimgx as m

if TYPE_CHECKING:
    from flatland.style import Shot

__all__ = ["Diagonals", "Monarch", "diagonals"]


def _halo_discs(n: int = 10) -> tuple[tuple[float, float], ...]:
    """The halo as `n` discs, outermost first: (radius as a multiple of the core's, opacity).

    Bible § 6.3 gives two discs, 0.03 u at 0.25 and 0.07 u at 0.10; two flat discs read as a
    gray target, not as light. These discs sum to a Gaussian through the bible's levels, 0.325
    (both of its discs) at 0.03 u and 0.06 at 0.07 u: 0.475 exp(−(r / 0.0487)²), in steps of a
    few levels, fading out by 0.075 u.
    """
    radii = np.linspace(0.075, 0.0165, n)
    inner = np.append(radii[1:], 0.012)
    target = 0.475 * np.exp(-(((radii + inner) / 2) / 0.0487) ** 2)
    out, clear = [], 1.0
    for r, t in zip(radii, target, strict=True):
        a = 1.0 - (1.0 - t) / clear
        clear *= 1.0 - a
        out.append((float(r / 0.012), float(a)))
    return tuple(out)


_HALOS: tuple[tuple[float, float], ...] = _halo_discs()
"""The halo's discs, outermost first: radius as a multiple of the core's, and opacity."""
_RINGS: tuple[float, float, float, float] = (0.05, 1.5, 1.6, 0.25)
"""A speech ring at POINT width: start and end radius in u, seconds, starting opacity."""
_RING_PX: float = 2.0
_RING_GAP: float = 0.35
"""Seconds between the rings of one sentence."""
_FLOOD: tuple[float, float] = (0.85, 0.1)
"""The flood of "It fills all Space": its opacity, and the share of its time spent rising."""
_SEEN_LUMINANCE: float = 1.3
"""The Point's luminance in the sight strip: a lustrous point, as a Woman's front end is."""
_ABSORB_RADIUS: float = 0.6
"""A ring `absorb` brings in starts this wide (u at POINT width; in proportion elsewhere)."""
_STEP: float = 0.25
"""Seconds over which the halo brightens as a ring arrives (`absorb`)."""
_ABSORB_GAIN: float = 1.1
"""`absorb`'s halo after the last ring, relative to its level before: "a little" (s20 LR5),
and below the next beam: s20.040 plays `beam(1.8)` right after it, from s20.037's 1.6, and
1.6 × 1.1 = 1.76 still rises to it (1.3 overshot to 2.08, and the beam dimmed the Point on
"to enhance Its happiness")."""


def _st():
    """The style module, imported lazily (it is built beside this one)."""
    from flatland import style

    return style


def _circle_points(center: np.ndarray, radius: float) -> np.ndarray:
    return m.Circle(radius=max(radius, 1e-5), arc_center=np.asarray(center, dtype=float)).points


def _fill_to(mob: m.Mobject, opacity: float, **options: Any) -> m.Animation:
    """A pure tween of `mob`'s fill opacity to `opacity`: a `Transform` between keyframes (as
    ManimGX's `Indicate` is), not `mob.animate`, which carries its call out on the mobject when
    it finishes. So a halo tween taken over by a later one that ends first (a `pulse` under a
    `beam`) leaves the halo where the later one did, not at its own peak (*measured*), and a
    bump whose rate function ends at 0 ends where it began."""
    level = float(opacity)

    def target(copy: m.Mobject) -> m.Mobject:
        return copy.set_fill(opacity=level)

    return m.Transform(mob, keys=(None, target), **options)


class Monarch(m.VGroup):
    """The Monarch of Pointland (§ 20): a point, an `EYE` core over a soft halo (bible § 6.3).

    Family: the halo's ten discs, outermost first, then the core. Its sizes stay the same on
    screen at any shot (`restroke`), because zooming in changes nothing.

    Args:
        at: Where the Point is; None is the origin.
        size: The core's radius in u at POINT width (0.012, about 6 px); the halo keeps its
            proportions (fading out by 0.075 u at the default).
    """

    def __init__(self, at: np.ndarray | None = None, *, size: float = 0.012) -> None:
        super().__init__()
        st = _st()
        c = np.zeros(3) if at is None else np.asarray(at, dtype=float)
        self.size = float(size)
        ppu = 1920 / st.POINT  # master px per unit at POINT width
        self._core_px = self.size * ppu
        self._halo_px = [k * self.size * ppu for k, _ in _HALOS]
        self._halo_alpha = [a for _, a in _HALOS]
        self.gain = 1.0
        self.halos = [
            m.VMobject(stroke_width=0, fill_color=st.EYE, fill_opacity=a) for _, a in _HALOS
        ]
        for halo, (k, _) in zip(self.halos, _HALOS, strict=True):
            halo.set_points(_circle_points(c, k * self.size))
        self.core = m.VMobject(stroke_width=0, fill_color=st.EYE, fill_opacity=1.0)
        self.core.set_points(_circle_points(c, self.size))
        self.add(*self.halos, self.core)
        self.set_z_index(st.Z.FIGURE)
        self.restroke()

    @property
    def point(self) -> np.ndarray:
        """Where the Point is."""
        return self.core.points.mean(axis=0)

    def restroke(self, shot: Shot | None = None) -> Self:
        """Keep the core and halos their size on screen at a shot.

        Args:
            shot: The shot; None is the current one.

        Returns:
            Self.
        """
        sh = shot if shot is not None else _st().shot()
        c = self.point
        self.core.set_points(_circle_points(c, sh.u(self._core_px)))
        for halo, px in zip(self.halos, self._halo_px, strict=True):
            halo.set_points(_circle_points(c, sh.u(px)))
        return self

    def speak(self, *, rings: int = 2) -> m.Animation:
        """Faint rings leave the Point when it speaks, two a sentence: radius 0.05 to 1.5 u (at
        POINT width; in proportion at other shots) in 1.6 s, `EDGE` at 0.25 fading to 0, each
        0.35 s after the last (bible § 6.3). A pure tween; the rings join and leave the scene.

        Args:
            rings: How many rings.

        Returns:
            The animation.
        """
        st = _st()
        sh = st.shot()
        k = sh.width / st.POINT
        r0, r1, seconds, alpha = _RINGS
        c = self.point
        parts: list[m.Animation] = []
        for i in range(max(int(rings), 1)):
            ring = m.Circle(radius=r0 * k, arc_center=c, stroke_color=st.EDGE,
                            stroke_width=sh.sw(_RING_PX), stroke_opacity=alpha)
            ring.set_z_index(st.Z.OVER)
            grow = ring.animate(run_time=seconds, rate_func=m.linear, introducer=True,
                                remover=True).scale(r1 / r0).set_stroke(opacity=0.0)
            parts.append(grow if i == 0 else m.Succession(m.Wait(i * _RING_GAP), grow))
        return parts[0] if len(parts) == 1 else m.AnimationGroup(*parts)

    def ring_back(self, *, reach: float = 1.5, run_time: float = 1.6) -> m.Animation:
        """One ring that grows from the Point to `reach` (at POINT width; in proportion at
        other shots, as `speak`'s) and closes back into it, fading only as it returns: "what
        It utters, that It hears" (s20 LR5; s20.029, s20.042). It is `dg.rings(self, count=1,
        r1=reach, run_time=run_time, returning=True)`, introduced and removed. A pure tween.

        Args:
            reach: The ring's widest radius, in units at POINT width.
            run_time: Seconds, out and back.

        Returns:
            The animation.
        """
        from flatland import diagram as dg

        st = _st()
        k = st.shot().width / st.POINT
        return dg.rings(self, count=1, r1=float(reach) * k, run_time=float(run_time),
                        returning=True)

    def beam(self, gain: float = 1.6, *, run_time: float = 0.8) -> m.Animation:
        """The Point beams more brightly when it is pleased (§ 20): its halos' opacities go to
        `gain` times their own (bible § 6.3); `beam(1.0)` returns them. A pure tween.

        Args:
            gain: The halos' brightness relative to their own.
            run_time: Seconds.

        Returns:
            The animation.
        """
        self.gain = float(gain)
        return m.AnimationGroup(
            *(_fill_to(halo, min(a * gain, 1.0))
              for halo, a in zip(self.halos, self._halo_alpha, strict=True)),
            run_time=run_time,
        )

    def fill_space(self, *, run_time: float = 1.2) -> m.Animation:
        """"It fills all Space" (§ 20): the frame floods to `EDGE` at 0.85, rising in the first
        tenth of `run_time`, held, then cut back to the speck at the end (bible § 6.3). The flood
        is a square four frame widths across around the Point, over the world (z of the fog). A
        pure tween; the flood joins and leaves the scene.

        Args:
            run_time: How long the flood lasts, in seconds.

        Returns:
            The animation.
        """
        st = _st()
        side = max(4 * st.shot().width, 40.0)
        alpha, rise = _FLOOD
        flood = m.Rectangle(width=side, height=side, stroke_width=0, fill_color=st.EDGE,
                            fill_opacity=alpha).move_to(self.point)
        flood.set_z_index(st.Z.FOG)

        def flash(t: float) -> float:
            return 0.0 if t >= 1.0 else min(1.0, t / rise)

        return m.FadeIn(flood, rate_func=flash, run_time=run_time, remover=True)

    # ── library pass 2 ──────────────────────────────────────────────────────────────
    def eye_point(self) -> np.ndarray:
        """Where the Point is: what a figure's eye point is to helpers that take a figure
        (`diagram.rings(monarch, ...)`, a speaker's rings)."""
        return self.point

    def centroid(self) -> np.ndarray:
        """Where the Point is: what a figure's centroid is to helpers that take a figure
        (`diagram.rings` takes anything with `centroid()` and `eye_point()` as one)."""
        return self.point

    def _level(self) -> float:
        """The halo's brightness now, relative to its own (1 at rest, 1.6 beaming)."""
        base = sum(self._halo_alpha)
        return sum(float(h.fill_opacity) for h in self.halos) / base if base > 0 else 1.0

    def seen(self) -> Any:
        """What a Flatlander's eye sees of the Point (script/s20.md LR4): one lustrous point in
        `EYE`, of luminance 1.3 times the halo's present brightness and the core's opacity
        (none before it fades in). In a sight strip it is a bump two rays wide, the same at any
        distance under `FOG_CLEAR` (s20.013: "one bright pip that never grows"); `sight.gather`
        finds it in a world like any figure.

        Returns:
            A `sight.Sightable` with no segments and one lustrous point.
        """
        from flatland import sight

        st = _st()
        lum = _SEEN_LUMINANCE * self._level() * float(self.core.fill_opacity)
        if lum <= 1e-6:
            return sight.Sightable.empty()
        c = self.point
        rgb = np.array(m.ManimColor(st.EYE).to_rgb(), dtype=float)
        pts = np.array([[c[0], c[1], lum, *rgb]])
        return sight.Sightable(np.zeros((0, 2, 2)), np.zeros((0, 2)), np.zeros((0, 3)), pts)

    def _halo_to(self, gain: float, run_time: float, rate_func: Any) -> list[m.Animation]:
        """One tween per halo disc toward `gain` times the halo's own levels (at most 1)."""
        return [_fill_to(halo, min(a * gain, 1.0), run_time=run_time, rate_func=rate_func)
                for halo, a in zip(self.halos, self._halo_alpha, strict=True)]

    def pulse(self, count: int = 1, *, run_time: float = 0.6, gain: float = 1.3) -> m.Animation:
        """`count` bumps of the halo's brightness spread over `run_time`, each rising to `gain`
        times its present level and falling back (s20.029: six pulses, one on each of
        "Thinker, Utterer, Hearer, Thought, Word, Audition", about 3 s; s20.041: two). A pure
        tween; the halo ends where it began.

        Args:
            count: How many bumps.
            run_time: Seconds for all of them.
            gain: Each bump's peak, relative to the halo's present level.

        Returns:
            The animation.
        """
        k = max(int(count), 1)

        def bumps(t: float) -> float:
            return float(np.sin(np.pi * k * t) ** 2)

        return m.AnimationGroup(*self._halo_to(self.gain * float(gain), float(run_time), bumps))

    def tinkle(self, duration: float = 2.0, *, rate: float = 4.0, depth: float = 0.15
               ) -> m.Animation:
        """The Point's voice, "a tiny, low, monotonous, but distinct tinkling" (s20.023a): the
        halo flickers `rate` times a second for `duration`, rising from its level to
        (1 + 2 × `depth`) times it and back each time (the script's ±15 % from trough to crest;
        a tween's paint cannot go below its start). A pure tween; the halo ends where it began.

        Args:
            duration: Seconds.
            rate: Flickers a second (rounded so that a whole number fit).
            depth: Half the flicker's swing, as a share of the halo's level.

        Returns:
            The animation.
        """
        cycles = max(1, int(round(float(rate) * float(duration))))

        def flicker(t: float) -> float:
            return float(np.sin(np.pi * cycles * t) ** 2)

        swing = self.gain * (1.0 + 2.0 * float(depth))
        return m.AnimationGroup(*self._halo_to(swing, float(duration), flicker))

    def absorb(self, origins: np.ndarray | Sequence[np.ndarray], *, run_time: float = 2.5,
               lag: float = 0.5, gain: float = _ABSORB_GAIN, radius: float | None = None,
               color: Any = None, opacity: float = _RINGS[3]) -> m.Animation:
        """Rings come to the Point and vanish into it, "Its own Thought coming to Itself"
        (s20.040): each starts round its origin (the Square's speech rings, from the frame's
        west edge), closes on the Point while it shrinks, and is gone into it; the halo
        brightens a little as each arrives, to `gain` times its present level at the last.
        The rings join and leave the scene. A pure tween.

        Args:
            origins: Where the rings start: one point, or several (one ring each, `lag` s apart).
            run_time: Seconds from the first ring's start to the last one's arrival.
            lag: Seconds between one ring's start and the next.
            gain: The halo's brightness after the last arrival, relative to its present level
                (`beam` afterwards goes on from there). 1.1, so that s20.040's `beam(1.8)`
                after it, from s20.037's 1.6, still brightens the Point.
            radius: The rings' starting radius; None is 0.6 u at POINT width, in proportion at
                other shots.
            color: Their color; None is `EDGE`.
            opacity: Their stroke opacity (a speech ring's 0.25 by default).

        Returns:
            The animation.
        """
        st = _st()
        sh = st.shot()
        starts = np.asarray(origins, dtype=float)
        starts = starts.reshape(-1, starts.shape[-1])
        if starts.shape[1] == 2:
            starts = np.column_stack([starts, np.zeros(len(starts))])
        n = len(starts)
        run_time, lag = float(run_time), max(float(lag), 0.0)
        travel = max(run_time - lag * (n - 1), 0.1)
        total = travel + lag * (n - 1)
        r0 = _ABSORB_RADIUS * sh.width / st.POINT if radius is None else float(radius)
        c = self.point
        parts: list[m.Animation] = []
        for i, start in enumerate(starts):
            ring = m.Circle(radius=max(r0, 1e-4), arc_center=start,
                            stroke_color=st.EDGE if color is None else color,
                            stroke_width=sh.sw(_RING_PX), stroke_opacity=float(opacity))
            ring.set_z_index(st.Z.OVER)
            close = ring.animate(run_time=travel, rate_func=m.rush_into, introducer=True,
                                 remover=True).scale(1e-3).move_to(c)
            parts.append(close if i == 0 or lag <= 0 else m.Succession(m.Wait(i * lag), close))
        arrivals = [(i * lag + travel) / total for i in range(n)]
        width = min(_STEP / total, min(arrivals))

        def stairs(t: float) -> float:
            steps = 0.0
            for a in arrivals:
                steps += m.smooth(float(np.clip((t - (a - width)) / width, 0.0, 1.0)))
            return steps / n

        before = self.gain
        self.gain = before * float(gain)
        parts += self._halo_to(self.gain, total, stairs)
        return m.AnimationGroup(*parts)


class Diagonals(m.VGroup):
    """Twenty diagonals of the Square laid end to end (§ 20's "something under twenty human
    diagonals"): a `STONE` line from `a` to `b` through a row of faint diamonds, each a square
    standing on its corners whose diagonal is one length of the line.

    Family: [0] the line, [1] the diamonds (one path). Styled: `restroke` keeps their 1.5 px.

    Args:
        a: Where the row begins (the Square).
        b: Where it ends (the Point).
        count: How many diagonals.
    """

    def __init__(self, a: np.ndarray, b: np.ndarray, *, count: int = 20) -> None:
        super().__init__()
        st = _st()
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        self.a, self.b, self.count = a, b, max(int(count), 1)
        self.line = m.Line(a, b, stroke_color=st.STONE)
        along = (b - a) / self.count
        half = along / 2
        side = np.array([-half[1], half[0], 0.0])
        pts = []
        for i in range(self.count):
            p0 = a + i * along
            corners = [p0, p0 + half + side, p0 + along, p0 + half - side, p0]
            for u, v in zip(corners[:-1], corners[1:], strict=True):
                pts += [u, u + (v - u) / 3, u + 2 * (v - u) / 3, v]
        self.diamonds = m.VMobject(stroke_color=st.STONE)
        self.diamonds.set_points(np.array(pts))
        self.add(self.line, self.diamonds)
        self.set_z_index(st.Z.UNDER)
        self.restroke()

    def joints(self) -> np.ndarray:
        """The `count + 1` points where the diagonals meet, from `a` to `b`."""
        return np.array([self.a + (self.b - self.a) * i / self.count
                         for i in range(self.count + 1)])

    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset the 1.5 px strokes for a shot.

        Args:
            shot: The shot; None is the current one.

        Returns:
            Self.
        """
        sh = shot if shot is not None else _st().shot()
        st = _st()
        self.line.set_stroke(st.STONE, width=sh.sw(1.5), opacity=1.0)
        self.diamonds.set_stroke(st.STONE, width=sh.sw(1.5), opacity=0.35)
        return self


def diagonals(a: np.ndarray, b: np.ndarray, *, count: int = 20) -> m.VGroup:
    """Twenty diagonals of the Square laid end to end, from `a` to `b` (bible § 6.3): the
    measure of the Square's approach to the Point.

    Args:
        a: Where the row begins.
        b: Where it ends.
        count: How many diagonals (each `|b − a| / count` long).

    Returns:
        A `Diagonals` group (styled, with `restroke`).
    """
    return Diagonals(a, b, count=count)
