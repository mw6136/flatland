"""Spaceland (§ 18, § 19), the only lit world in the film, and the solids and higher figures
the Sphere shows the Square (bible § 6.2, § 11.10; docs/api/three_d.md).

Rules this module keeps, from the 3D guide's measurements on this machine (Vulkan):

- Meshes (the pearl, the parade's cylinder, cone, and sphere) are always opaque: a see-through
  mesh is not drawn at all. Translucency comes from paths only (the swept Cube's walls, the
  sheet's cover). `check_opaque` raises if a scene holds a translucent mesh (Appendix C ruling 6).
- One shadow-casting light (the key); materials only here, in Spaceland. *Measured*: its shadow
  map is fitted to everything that casts, so size the sheet to the shot (`Sheet`); in a close-up
  of the Sphere crossing the plane, a large sheet shows acne at the waterline. On a sheet too
  large for that (§ 18's 4,000 u city), `Rig.focus` fits the key's map to the action.
- Flatland on the sheet is unlit paint at z = 0, so a shot that starts at phi 0 is the 2D shot
  to the pixel; the unlit cover makes the lit sheet invisible until `Sheet.reveal`.
- Tracker-driven figures (`swept_cube`, `tesseract`, `hypercube`, `sphere_through`) carry one
  updater each: the plays they are in run frame by frame. Remove them when their shot ends.

Additions to the contract (bible § 11.10): `hypercube` (§ 19's ladder of Analogy and column of
visions, § 20's Extra-Solids), `sphere_through` (the Sphere and his section in the plane),
`check_opaque`, `translucent_meshes`, and `guard` (ruling 6), `swept_cube(figure=)` (the Square
riding his own Cube), `Solids.parade`, `Sheet.restroke`, and the classes behind the returned
groups (`CardCube`, `SweptCube`, `HyperCube`, `Solids`). Every stroked object has
`restroke(shot)` (bible § 11.1), so zooms in 3D, which scale the frame, keep its strokes' widths
on screen: `Sheet`, the stand-in section ring, `SweptCube`, `HyperCube`, `Sections`, `WireBox`.
`CardCube` and `Solids` have no strokes and no `restroke`: a no-op restroke would only add idle
tweens (and suspend their members' updaters) to every zoom.
`Sheet(detail="auto")`, the default, draws the town as block outlines ("blocks") on a sheet
wider than 400 u (*measured*: the whole city renders at 34 fps as blocks, 6.9 fps as "plan")
and as "plan" otherwise.

Library pass 2 (docs/library_requests.md #68 to #71 and § 2.4; docs/library.md § 13):

- Light is animatable (#69): `Rig.set`, `lamp`, `lamp_off` return pure tweens. ManimGX keeps a
  light's intensity as a plain attribute that transforms do not blend, so the rig's lights are
  subclasses that blend it with their keyframes (*measured*: a lit sheet darkens smoothly
  through `set`, in pure and frame-by-frame plays alike). `swing` and `swing_home` are
  procedures that move only the lights' points, from where they are when they begin: two
  tweens of one light take each other over (ManimGX's rule), so a `set` and a turn overlapping
  in one play left one of them stopped short (*measured*); now they overlap freely.
- `Rig.focus(center, radius)` (s18 LR5): the engine fits a sun's shadow map to every caster in
  the scene (`rust/engine/src/shadow.rs`: a 4,000 u sheet makes a texel 2.8 u wide, and the
  pearl casts nothing visible), but a spot's map to its cone. Focusing hands the key's light to a
  spot far out along the key's direction, aimed at the region: the same light there, a shadow
  map 2,048 texels across about 1.2 times the region (*measured*: the pearl's shadow sharp on a
  4,000 u sheet, the sheet's brightness unchanged), and beyond the region only the fill and the
  ambient light (`share` keeps part of the key on the sun).
- `hypercube` (#68) gains dimensions 1 and 2 and up to 8, a `sweep` tracker, `cells()`, a wake,
  `EDGE` lines below four dimensions, oblique axes 5 to 8, a flat oblique drawing for 2D scenes,
  and helpers that keep their marks on a turning figure (`flash_cells`, `flash_corners`,
  `luster_to`, `spin`). Its copies share its trackers, so a spinning figure goes on turning
  under an animation of the whole figure (`FadeOut`, `Indicate`), and `m.Create(fig)` draws
  every part over the whole run time. `tesseract` draws exactly as before.
- `sections` (#70), `wire_box` (#71), `place`, and `stack(start=)` (s19 LR1).

Deviations, each for a reason given where it is made: the Cube's cards alternate two tones of
`SPACE["card"]` instead of drawn edges (as legible, cheaper); `Sheet` clips its town to itself
(the shadow map fits whatever casts); `tesseract`'s y-z angle is half its x-w angle, so a turn
of the tracker from 0 to 2π loops; `hypercube`'s `size` is the side of the cube the figure is
swept from (for four dimensions and more, its inner cell), so an n-cube at sweep 0 is the
(n − 1)-cube of the same size (§ 20's "the same cube"); the parade's prism stands on a
triangle and its dodecahedron on a face, so their plans and sections are the triangle and the
decagon the scripts show (s19 S19B, LR4).
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar, Self

import numpy as np

import manimgx as m
from manimgx.mobject import flow

if TYPE_CHECKING:
    from flatland.style import Shot

__all__ = [
    "CardCube",
    "HyperCube",
    "Rig",
    "Sections",
    "Sheet",
    "Solids",
    "SweptCube",
    "TranslucentMeshError",
    "WireBox",
    "card_cube",
    "check_opaque",
    "guard",
    "hypercube",
    "pearl",
    "place",
    "rig",
    "sections",
    "solids",
    "sphere_through",
    "stack",
    "swept_cube",
    "tesseract",
    "translucent_meshes",
    "wire_box",
]

ORIGIN = np.zeros(3)
OUT = np.array([0.0, 0.0, 1.0])

SPHERE_R: float = 0.591
"""The Sphere's radius, 13 inches across (§ 16), in units of eleven inches."""
KEY_AT = np.array([-4.0, -3.0, 5.0])
FILL_AT = np.array([5.0, 2.0, 3.0])
_PEARL_MATERIAL = (0.0, 0.30, 0.70)   # metallic, roughness, reflectance (bible § 6.2)
_SHEET_ROUGHNESS = 0.7
_CARD_ROUGHNESS = 0.85
_CERAMIC_ROUGHNESS = 0.5
_DROP: tuple[float, float, float] = (0.25, 0.4, 0.6)
"""`stack`: seconds a card falls, seconds between cards, how far above its place it starts."""
_TRAVEL: float = 0.5
"""`stack`: seconds a card laid out elsewhere glides to its place above the stack."""
CITY_SHEET: float = 400.0
"""A sheet wider than this (u) draws its town as block outlines when `detail="auto"`."""
_TESSERACT_PX: float = 2.0
_HYPER_GLOW: tuple[float, float] = (7.0, 0.16)
"""The higher figures' glow band: px and opacity (a background stroke, no extra leaf)."""
_CORNER_PX: float = 5.0
_WAKE: tuple[float, float] = (1.5, 0.15)
"""The wake's copies: px and opacity (s19.095 brightens them to 0.35)."""
_CELL: tuple[float, float, float] = (3.0, 10.0, 0.22)
"""A lit cell: its edge px, its glow band's px and opacity (both transparent at rest)."""
_CELL_DOT_PX: float = 10.0
"""A segment's cells are its end points, drawn as dots this wide when lit."""
_FLASH_PX: float = 12.0
"""A corner's flash: a dot this wide."""
_OBLIQUE = np.array([[0.785, 0.49, 0.376], [-0.785, 0.49, 0.376],
                     [0.427, -0.38, 0.82], [-0.427, -0.38, 0.82]])
"""Axes 5 to 8 of a hypercube: fixed oblique directions (made unit below). Seen from the south
at phi 60° to 95° their lines lie near 30°, 150°, 60° and 120° on screen, between x (0°) and
z (90°); the fifth also reads in the flat drawing (46°, clear of x, y and the receding z)."""
_OBLIQUE = _OBLIQUE / np.linalg.norm(_OBLIQUE, axis=1)[:, None]
_OBLIQUE_LEN: float = 0.9
"""An edge along axes 5 to 8, as a share of `size`."""
_RECEDE = 0.6 * np.array([-np.cos(np.pi / 6), np.sin(np.pi / 6)])
"""The flat drawing's third axis: up and to the left at 30°, six tenths as long (the book's
figure (1), `diagram.oblique_cube`)."""
_MAX_DIM: int = 8
_SECTION_PX: tuple[float, float, float] = (1.5, 6.0, 6.0)
"""Sections and wire boxes: px, dash on, dash off (bible § 1.2, § 1.4)."""
_FOCUS_REACH: float = 40.0
"""`Rig.focus`: the spot stands this many region radii away (the light's fall-off across the
region is then about ±3.5 %)."""


def _st():
    """The style module, imported lazily (it is built beside this one)."""
    from flatland import style

    return style


def _point(p: np.ndarray | Sequence[float] | None, default: np.ndarray = ORIGIN) -> np.ndarray:
    q = np.array(default if p is None else p, dtype=float).reshape(-1)
    if len(q) == 2:
        q = np.append(q, 0.0)
    return q[:3]


def _unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v


def _segments(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Straight cubic curves from rows of `a` to rows of `b`, as a path's points (4 per curve)."""
    d = b - a
    return np.stack([a, a + d / 3, a + 2 * d / 3, b], axis=1).reshape(-1, 3)


def _tween(mob: m.Mobject, change: Callable[[m.Mobject], object], **options: Any
           ) -> m.Animation:
    """A pure tween of `mob` to what `change` makes of it when the tween begins: a `Transform`
    between keyframes, as ManimGX's own `Indicate` is, rather than `mob.animate`.

    `.animate` carries its calls out on the mobject when it finishes, so a tween taken over by a
    later one on another cue (ManimGX's rule) snapped back to its own target when it ended, if
    the later one had ended first (*measured*: a 2 s `set(key=6.0, rate_func=there_and_back)`
    taken over by a 0.5 s `set(key=1.0)` left the key at 6.0; a halo `pulse` taken over by a
    `beam` left the halo at the pulse's peak). A keyframe tween leaves its mobject where the
    later one did, and one whose rate function ends at 0 ends where it began."""

    def target(copy: m.Mobject) -> m.Mobject:
        change(copy)
        return copy

    return m.Transform(mob, keys=(None, target), **options)


# ── the lighting rig ───────────────────────────────────────────────────────────────────
class _Dimmable:
    """A light whose intensity is part of its keyframes, so `light.animate.set(intensity=x)`
    is a pure tween: ManimGX's `Mobject.interpolate` blends points and paint only, and the
    renderer reads `intensity` at every frame (pure plays step the lights' leaves frame by
    frame, `rendering/feed.py` `views`).

    A tween writes only what its keyframes change: one that does not move the light (`set`,
    `lamp`) leaves its place to whatever moves it meanwhile (`Rig.swing`, a procedure), and
    one that does not change its intensity leaves that alone, so a change of level and a turn
    of direction can overlap in one play."""

    intensity: float

    def interpolate(self, mobject1: m.Mobject, mobject2: m.Mobject, alpha: float,
                    *args: Any, **kwargs: Any) -> Self:
        still = np.array_equal(np.asarray(mobject1.points), np.asarray(mobject2.points))
        here = np.array(self.points, dtype=float) if still else None  # type: ignore[attr-defined]
        super().interpolate(mobject1, mobject2, alpha, *args, **kwargs)  # type: ignore[misc]
        if here is not None:
            # by value, a new geometry as every tween's frame makes one: kept by identity, the
            # compositor took the light for unmoved and joined the next tween to a finished
            # one (s19.103's second flash composed, its intensity lost)
            self.set_points(here)  # type: ignore[attr-defined]
        a = float(getattr(mobject1, "intensity", self.intensity))
        b = float(getattr(mobject2, "intensity", self.intensity))
        if a != b:
            self.intensity = max(a + (b - a) * float(alpha), 0.0)
        return self


class _Sun(_Dimmable, m.SunLight):
    """A sun whose intensity tweens."""


class _Ambient(_Dimmable, m.AmbientLight):
    """An ambient light whose intensity tweens."""


class _Lamp(_Dimmable, m.PointLight):
    """A point light whose intensity tweens."""


class _Spot(_Dimmable, m.SpotLight):
    """A spot light whose intensity tweens."""


_DIMMABLE: dict[type, type] = {m.SunLight: _Sun, m.AmbientLight: _Ambient,
                               m.PointLight: _Lamp, m.SpotLight: _Spot}


def _dimmable(light: m.Mobject) -> m.Mobject:
    """A stock ManimGX light made one whose intensity tweens (its class swapped for the
    subclass, which adds no state), so a rig built by hand tweens too."""
    if not isinstance(light, _Dimmable):
        cls = _DIMMABLE.get(type(light))
        if cls is not None:
            light.__class__ = cls
    return light


@dataclass(eq=False)
class Rig:
    """Spaceland's lights (bible § 6.2): a warm key that casts the only shadows, a cool fill,
    and a dim ambient light; changes of light are tweens (script/s19.md LR10).

    Attributes:
        key: The key, a sun (its point is the direction the light comes from).
        fill: The fill, a sun without shadows.
        ambient: The ambient light.
        scene: The scene the rig lights (`focus` adds its spot there).
        home: The key's direction at the start, which `swing_home` returns to.
        spot: The spot carrying the key's light while the rig is focused, else None.
        lamps: The lamps lit by `lamp` and not yet put out.
    """

    key: m.SunLight
    fill: m.SunLight
    ambient: m.AmbientLight
    scene: Any = field(default=None, repr=False)
    home: np.ndarray | None = field(default=None, repr=False)
    spot: m.SpotLight | None = field(default=None, repr=False)
    lamps: list[m.PointLight] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        for light in (self.key, self.fill, self.ambient):
            _dimmable(light)
        if self.home is None:
            self.home = np.asarray(self.key.get_center(), dtype=float).copy()
        self._cast = bool(getattr(self.key, "shadows", True))
        self._focus: tuple[np.ndarray, float, float, float, float] | None = None
        self._turning: object | None = None  # the swing that holds the direction

    # ── shadows ─────────────────────────────────────────────────────────────────────
    def shadows(self, on: bool) -> None:
        """Turn the key's shadows on or off (the fill never casts any). While the rig is
        focused, the spot carries them.

        A mesh casts its full shadow even while it fades in, so keep shadows off until a
        fading mesh is opaque, or bring meshes in opaque (bible § 6.2).

        Args:
            on: Whether the key casts shadows.
        """
        self._cast = bool(on)
        if self.spot is not None:
            self.spot.shadows = self._cast
        else:
            self.key.shadows = self._cast

    @property
    def key_level(self) -> float:
        """The key's intensity as a sun gives it (2.2 is the standard light), focused or not."""
        if self._focus is None or self.spot is None:
            return float(self.key.intensity)
        _, _, _, share, gain = self._focus
        if share >= 1.0 - 1e-9:
            return float(self.spot.intensity) / gain
        return float(self.key.intensity) / (1.0 - share)

    # ── intensities ─────────────────────────────────────────────────────────────────
    def set(self, *, key: float | None = None, fill: float | None = None,
            ambient: float | None = None, run_time: float = 1.0,
            rate_func: Callable[[float], float] = m.smooth) -> m.Animation:
        """Tween the lights' intensities to new levels: the light falls on "gloomy tones",
        returns, hardens (script/s19.md LR10, s18.016). A pure tween.

        Levels are absolute (the standard light is key 2.2, fill 0.5, ambient 0.15). While the
        rig is focused, `key` sets the spot so that the region gets that much light. A flash is
        one call with `rate_func=m.there_and_back` (it goes to the level and back).

        Args:
            key: The key's level, or None to leave it.
            fill: The fill's level, or None.
            ambient: The ambient light's level, or None.
            run_time: Seconds.
            rate_func: The easing.

        Returns:
            The animation.

        Raises:
            ValueError: If no level is given.
        """
        opts = {"run_time": float(run_time), "rate_func": rate_func}

        def to(light: m.Mobject, level: float) -> m.Animation:
            return _tween(light, lambda c, x=max(float(level), 0.0): c.set(intensity=x), **opts)

        anims: list[m.Animation] = []
        if key is not None:
            k = max(float(key), 0.0)
            if self._focus is not None and self.spot is not None:
                _, _, _, share, gain = self._focus
                anims.append(to(self.spot, k * share * gain))
                if share < 1.0 - 1e-9:
                    anims.append(to(self.key, k * (1.0 - share)))
            else:
                anims.append(to(self.key, k))
        if fill is not None:
            anims.append(to(self.fill, float(fill)))
        if ambient is not None:
            anims.append(to(self.ambient, float(ambient)))
        if not anims:
            raise ValueError("Rig.set needs a level: key=, fill= or ambient=")
        return anims[0] if len(anims) == 1 else m.AnimationGroup(*anims)

    # ── direction ───────────────────────────────────────────────────────────────────
    @property
    def azimuth(self) -> float:
        """How far the key has turned about the vertical from its home direction, in radians
        from −π to π (counterclockwise seen from above is positive)."""
        a = np.asarray(self.home, dtype=float)[:2]
        b = np.asarray(self.key.get_center(), dtype=float)[:2]
        return float(np.arctan2(a[0] * b[1] - a[1] * b[0], a @ b))

    def swing(self, angle: float, *, run_time: float = 2.0,
              rate_func: Callable[[float], float] = m.smooth) -> m.Animation:
        """Turn the key's direction about the vertical by `angle`, so its shading travels
        round a subject (script/s19.md LR10: "the light moves round"). The key keeps its
        height; a focused rig's spot turns about the region's center with it.

        A procedure (its play runs frame by frame) that moves only the lights' points, from
        where they are when it begins: it overlaps `set` in one play (a tween of the key would
        take the key over from `set`, or be taken over, ManimGX's rule, and one of the two
        stopped short), and it turns on from where the swings before it in a `Succession`
        left the key. A swing that begins while another runs takes the direction over, the
        other stopping where it is.

        Args:
            angle: Radians, counterclockwise seen from above.
            run_time: Seconds.
            rate_func: The easing.

        Returns:
            The animation.
        """
        return self._turn(lambda: float(angle), run_time, rate_func)

    def swing_home(self, *, run_time: float = 1.5,
                   rate_func: Callable[[float], float] = m.smooth) -> m.Animation:
        """Swing the key back to its home direction the shorter way (s19.022b), from wherever
        it is when the animation begins. A procedure, as `swing`.

        Args:
            run_time: Seconds.
            rate_func: The easing.

        Returns:
            The animation.
        """
        return self._turn(lambda: -self.azimuth, run_time, rate_func)

    def _turn(self, angle_of: Callable[[], float], run_time: float,
              rate_func: Callable[[float], float]) -> m.Animation:
        """`swing`'s procedure: the angle, the key's point, and a focused spot's are read when it
        begins; each frame sets the points turned by the eased share of the angle."""
        state: dict[str, Any] = {}
        token = object()

        def step(_: m.Mobject, alpha: float) -> None:
            if not state:
                state["angle"] = float(angle_of())
                state["key"] = np.asarray(self.key.get_center(), dtype=float).copy()
                if self._focus is not None and self.spot is not None:
                    state["spot"] = (self.spot, self._focus[0],
                                     np.asarray(self.spot.get_center(), dtype=float).copy())
                self._turning = token
            if self._turning is not token:  # a later swing took the direction over
                return
            t = state["angle"] * float(alpha)
            c, s = np.cos(t), np.sin(t)
            turn = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
            self.key.move_to(turn @ state["key"])
            if "spot" in state:
                spot, center, at = state["spot"]
                spot.move_to(center + turn @ (at - center))

        return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=float(run_time),
                                     rate_func=rate_func, remover=True)

    # ── a lamp ──────────────────────────────────────────────────────────────────────
    def lamp(self, at: np.ndarray, *, color: Any = None, intensity: float = 1.6,
             radius: float = 3.0, run_time: float = 1.5) -> m.Animation:
        """A warm point light kindles at `at`, its intensity rising from 0 ("a second
        Prometheus", s19.027a). The lamp joins the scene as the animation begins. A pure tween.

        A view lights by its first eight lights: the rig uses three (four while focused).

        Args:
            at: Where the lamp is.
            color: Its color; None is `SPACE["key"]`.
            intensity: Its intensity one unit away (it falls off with the square of the
                distance and is gone by `radius`).
            radius: How far its light reaches, in u.
            run_time: Seconds.

        Returns:
            The animation.
        """
        st = _st()
        light = _Lamp(_point(at), color=st.SPACE["key"] if color is None else color,
                      intensity=0.0, radius=float(radius))
        self.lamps.append(light)
        level = max(float(intensity), 0.0)
        return _tween(light, lambda c: c.set(intensity=level), run_time=float(run_time),
                      introducer=True)

    def lamp_off(self, *, run_time: float = 1.0) -> m.Animation:
        """Every lit lamp goes out and leaves the scene at the end. A pure tween.

        Args:
            run_time: Seconds.

        Returns:
            The animation.

        Raises:
            ValueError: If no lamp is lit.
        """
        if not self.lamps:
            raise ValueError("Rig.lamp_off: no lamp is lit (Rig.lamp lights one)")
        lamps, self.lamps = self.lamps, []
        anims = [_tween(x, lambda c: c.set(intensity=0.0), run_time=float(run_time), remover=True)
                 for x in lamps]
        return anims[0] if len(anims) == 1 else m.AnimationGroup(*anims)

    # ── a focused shadow map ───────────────────────────────────────────────────────
    def focus(self, center: np.ndarray, radius: float, *, softness: float = 0.3,
              share: float = 1.0) -> None:
        """Fit the key's shadow map to a region, so a small solid keeps a sharp shadow on a
        sheet far larger than the shot (s18 LR5: the pearl on S18A's 4,000 u sheet). Instant:
        call it between plays.

        The engine fits a sun's shadow map to every caster in the scene, a spot's to its cone.
        So the key's light passes to a spot far out along the key's direction, aimed at
        `center`, as bright there as the key: the region keeps its light, its shading, and a
        shadow map of 2,048 texels across about 1.2 × `2 radius`. Beyond the region (its edge
        softened over `softness` of the cone) the key's light ends and the fill and the
        ambient light remain: choose a radius that covers what the shot shows of the sheet, or
        keep part of the key on the sun with `share` (the shadows then fade to that share).
        `set` and `swing` drive the spot while focused; `unfocus` returns to the sun.

        Args:
            center: The region's center (on the sheet, where the shadows fall).
            radius: Its radius, in u.
            softness: The share of the cone over which the spot's light fades at its edge.
            share: The share of the key's light the spot carries (1: all, the shadows full).

        Raises:
            ValueError: For a radius that is not positive, or a share outside (0, 1].
            RuntimeError: If the rig knows no scene (build it with `rig(scene)`).
        """
        r = float(radius)
        share = float(share)
        if r <= 0:
            raise ValueError(f"Rig.focus needs a positive radius, not {radius}")
        if not 0.0 < share <= 1.0:
            raise ValueError(f"Rig.focus: share must lie in (0, 1], not {share}")
        if self.scene is None:
            raise RuntimeError("Rig.focus: this rig knows no scene; build it with rig(scene)")
        level = self.key_level
        if self.spot is not None:
            self.unfocus()
        soft = min(max(float(softness), 0.0), 0.9)
        c = _point(center)
        u = _unit(np.asarray(self.key.get_center(), dtype=float))
        d = max(_FOCUS_REACH * r, 100.0)
        reach = 4.0 * d
        window = (1.0 - (d * d / (reach * reach)) ** 2) ** 2   # the engine's fall-off window
        gain = d * d / window
        angle = float(np.arctan(r / d)) / (1.0 - soft)
        spot = _Spot(c + d * u, toward=c, color=self.key.light_color, intensity=level * share * gain,
                     radius=reach, angle=angle, softness=soft, shadows=self._cast)
        self.key.intensity = level * (1.0 - share)
        self.key.shadows = False
        self.scene.add(spot)
        self.spot = spot
        self._focus = (c, r, soft, share, gain)

    def unfocus(self) -> None:
        """Return the key's light and shadows to the sun, at the level the spot had. Instant."""
        if self.spot is None:
            return
        level = self.key_level
        if self.scene is not None:
            self.scene.remove(self.spot)
        self.spot = None
        self._focus = None
        self.key.intensity = level
        self.key.shadows = self._cast


def rig(scene: m.ThreeDScene, *, shadows: bool = True, bloom: float = 0.05,
        tone: str = "agx") -> Rig:
    """Light a 3D scene as Spaceland (bible § 6.2): a key `SunLight` from (−4, −3, 5) in
    `SPACE["key"]` at 2.2, casting shadows; a fill `SunLight` from (5, 2, 3) in `SPACE["fill"]`
    at 0.5, without; an `AmbientLight` in `SPACE["ambient"]` at 0.15; AgX tone mapping, bloom
    0.05, no ambient occlusion. Adds the lights to the scene.

    Args:
        scene: The scene (a `ThreeDScene`).
        shadows: Whether the key casts shadows.
        bloom: The camera's bloom.
        tone: The camera's tone mapping.

    Returns:
        The rig.
    """
    st = _st()
    key = _Sun(KEY_AT, color=st.SPACE["key"], intensity=2.2, shadows=bool(shadows))
    fill = _Sun(FILL_AT, color=st.SPACE["fill"], intensity=0.5, shadows=False)
    ambient = _Ambient(color=st.SPACE["ambient"], intensity=0.15)
    cam = scene.camera
    cam.tone_mapping = tone
    cam.bloom = float(bloom)
    cam.ambient_occlusion = 0.0
    scene.add(key, fill, ambient)
    return Rig(key, fill, ambient, scene=scene)


# ── Flatland seen from Space ───────────────────────────────────────────────────────────
class Sheet(m.Group):
    """Flatland seen from Space (§ 18): a lit sheet, an unlit cover of the ground's color over
    it, and the town drawn on both, every interior open (bible § 6.2).

    All three lie in the plane z = 0, where paths keep their draw order as in 2D, so at phi 0
    the covered sheet is the 2D ground to the pixel; `reveal` fades the cover as the camera
    tilts and the light arrives.

    Size it to the shot. *Measured*: the key's shadow map (2048²) is fitted to everything that
    casts, the sheet and its drawing included, so a 60 u sheet gives about 34 texels a unit:
    soft, blocky shadows and acne where the pearl meets the plane in a close-up; a 16 u sheet
    gives sharp shadows and almost none. About two to three frame widths is enough (the far
    edge shows only as a horizon against the void); the town is clipped to the sheet. A sheet
    that must be larger than that keeps sharp shadows with `Rig.focus`.

    Family: [0] `lit` (a `Rectangle` of `GROUND` with roughness 0.7), [1] `cover` (the same
    rectangle without material), [2] `drawing` (the town at `detail`; add figures to it, unlit).

    Args:
        width: The sheet's width in u.
        height: Its height in u.
        center: Its center; None is the origin.
        town: A rectangle (x0, y0, x1, y1) of the town map to draw on it (`world.TOWN.build`),
            clipped to the sheet; None draws nothing.
        detail: The town's detail ("plan": all houses as two paths; "full"; "blocks"; "auto",
            the default: "blocks" on a sheet wider than 400 u, a city, else "plan").
    """

    lit: m.Rectangle
    cover: m.Rectangle
    drawing: m.VGroup

    def __init__(self, *, width: float = 60.0, height: float = 34.0,
                 center: np.ndarray | None = None,
                 town: tuple[float, float, float, float] | None = None,
                 detail: str = "auto") -> None:
        super().__init__()
        st = _st()
        c = _point(center)
        if detail == "auto":
            detail = "blocks" if width > CITY_SHEET else "plan"
        self.detail = detail
        self.lit = m.Rectangle(width=width, height=height, stroke_width=0,
                               fill_color=st.GROUND, fill_opacity=1.0,
                               material=m.Material(roughness=_SHEET_ROUGHNESS)).move_to(c)
        self.cover = m.Rectangle(width=width, height=height, stroke_width=0,
                                 fill_color=st.GROUND, fill_opacity=1.0).move_to(c)
        self.lit.set_z_index(st.Z.GROUND - 2)
        self.cover.set_z_index(st.Z.GROUND - 1)
        self.drawing = m.VGroup()
        if town is not None:
            from flatland import world

            x0, y0, x1, y1 = town
            inset = 4.0  # an ordinary house's radius and a little: houses stay on the sheet
            clip = (max(min(x0, x1), c[0] - width / 2 + inset),
                    max(min(y0, y1), c[1] - height / 2 + inset),
                    min(max(x0, x1), c[0] + width / 2 - inset),
                    min(max(y0, y1), c[1] + height / 2 - inset))
            if clip[0] < clip[2] and clip[1] < clip[3]:
                self.drawing.add(world.TOWN.build(clip, detail=detail))
        self.add(self.lit, self.cover, self.drawing)

    def reveal(self, *, run_time: float = 3.0) -> m.Animation:
        """The cover fades: the lit sheet shows and the light arrives (play it as the camera
        tilts). The cover stays in the group, invisible, so the group never splits. A tween.

        Args:
            run_time: Seconds.

        Returns:
            The animation.
        """
        return self.cover.animate(run_time=run_time).set_fill(opacity=0.0)

    def conceal(self, *, run_time: float = 2.0) -> m.Animation:
        """The cover returns: the sheet is the unlit ground again (as phi returns to 0 at the
        end of § 19). A tween.

        Args:
            run_time: Seconds.

        Returns:
            The animation.
        """
        return self.cover.animate(run_time=run_time).set_fill(opacity=1.0)

    def restroke(self, shot: Shot | None = None) -> Self:
        """Restroke whatever on the drawing is styled (houses, figures).

        Args:
            shot: The shot; None is the current one.

        Returns:
            Self.
        """
        for mob in self.drawing.get_family():
            if mob is not self.drawing and hasattr(mob, "restroke"):
                mob.restroke(shot)
        return self


# ── the Sphere ─────────────────────────────────────────────────────────────────────────
def pearl(center: np.ndarray | None = None, *, radius: float = SPHERE_R) -> m.Sphere:
    """The Sphere in Space, a softly luminous pearl (bible § 6.2): an opaque `Sphere` of
    `SPACE["pearl"]`, metallic 0, roughness 0.30, reflectance 0.70, resolution (48, 24).

    Args:
        center: Its center; None is the origin.
        radius: Its radius in u (0.591, thirteen inches across, § 16).

    Returns:
        The sphere (a mesh: keep it opaque; bring it in from outside the frame or from below
        the plane rather than fading it, bible § 6.2).
    """
    st = _st()
    metallic, roughness, reflectance = _PEARL_MATERIAL
    ball = m.Sphere(center=_point(center), radius=radius, resolution=(48, 24),
                    checkerboard_colors=False, stroke_width=0)
    ball.set_fill(st.SPACE["pearl"], opacity=1.0)
    ball.set_material(m.Material(metallic=metallic, roughness=roughness,
                                 reflectance=reflectance))
    return ball


def sphere_through(center: np.ndarray | None = None, *, radius: float = SPHERE_R,
                   h: float = 0.0) -> tuple[m.Group, m.ValueTracker]:
    """The Sphere passing through the plane, with his section in it: the pearl centered at
    height h over `center`, and the section of radius √(R² − h²) lying in the plane with the
    pearl glow of a Section (bible § 2.1, § 2.8). The opaque sheet hides what is below.

    The tracker is h; an updater moves the pearl and resizes the section from it. The section
    is `figures.Section` when that module is available, otherwise a ring of the same look.
    In close-ups keep the sheet small (`Sheet`, about 16 u) or the key's shadows off
    (`Rig.shadows(False)`): with a large sheet the shadow map is coarse and shows acne on the
    pearl just above the waterline (*measured*).

    Args:
        center: The point of the plane his center passes through; None is the origin.
        radius: His radius.
        h: His center's starting height above the plane.

    Returns:
        (the group: [0] the pearl, [1] the section; the h tracker).
    """
    base = _point(center)
    base[2] = 0.0
    tracker = m.ValueTracker(float(h))
    ball = pearl(base + h * OUT, radius=radius)
    cut = _section(radius, h)
    if not isinstance(cut, _Ring):
        middle = cut.centroid() if hasattr(cut, "centroid") else cut.get_center()
        cut.shift(base - np.asarray(middle, dtype=float))
    group = m.Group(ball, cut)
    group.drawn_by_updater = True  # a cut that keeps it must keep its updater

    def follow(_: m.Mobject) -> None:
        z = tracker.get_value()
        ball.move_to(base + z * OUT)
        if isinstance(cut, _Ring):
            cut.set_radius(float(np.sqrt(max(radius * radius - z * z, 0.0))), base)
        else:
            cut.at(z)  # scales about the centroid: the section stays where it was put

    follow(group)
    group.add_updater(follow)
    return group, tracker


def _section(radius: float, h: float) -> m.Mobject:
    """The Sphere's section in the plane: `figures.Section` if available, else a pearl ring."""
    try:
        from flatland import figures

        return figures.Section(R=radius, h=h)
    except (ImportError, AttributeError, TypeError):
        return _Ring(radius)


class _Ring(m.VGroup):
    """A stand-in for `figures.Section`: an `EDGE` circle with the pearl glow (bible § 1.3,
    widths × 1.25, opacities × 1.2), carried by two leaves, transparent when the radius is 0."""

    def __init__(self, radius: float) -> None:
        super().__init__()
        st = _st()
        sh = st.shot()
        self.body = m.Circle(radius=max(radius, 1e-3), stroke_color=st.EDGE,
                             stroke_width=sh.sw(3.0), fill_color=st.EDGE, fill_opacity=0.05)
        self.body.set_stroke(st.PEARL, width=sh.sw(10.0), opacity=0.17, background=True)
        self.aura = m.Circle(radius=max(radius, 1e-3), stroke_color=st.PEARL,
                             stroke_width=sh.sw(19.0), stroke_opacity=0.10)
        self.aura.set_stroke(st.PEARL, width=sh.sw(26.0), opacity=0.06, background=True)
        self._unit = m.Circle(radius=1.0).points
        self.add(self.aura, self.body)

    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset the ring's widths for a shot (3 px edge, 10, 19, and 26 px glow)."""
        sh = shot or _st().shot()
        self.body.set_stroke(width=sh.sw(3.0))
        self.body.set_stroke(width=sh.sw(10.0), background=True)
        self.aura.set_stroke(width=sh.sw(19.0))
        self.aura.set_stroke(width=sh.sw(26.0), background=True)
        return self

    def set_radius(self, r: float, center: np.ndarray) -> None:
        pts = self._unit * max(r, 1e-3) + center
        self.body.set_points(pts)
        self.aura.set_points(pts)
        on = 1.0 if r > 2e-3 else 0.0
        self.body.set_stroke(opacity=on)
        self.body.set_fill(opacity=0.05 * on)
        self.body.set_stroke(opacity=0.17 * on, background=True)
        self.aura.set_stroke(opacity=0.10 * on)
        self.aura.set_stroke(opacity=0.06 * on, background=True)


# ── the Cube of cards, and the Cube swept by the Square ────────────────────────────────
class CardCube(m.Group):
    """A Cube of square cards laid one on another (§ 19), bottom card first.

    Attributes:
        cards: The cards, bottom first (each a `Prism` of `SPACE["card"]`, roughness 0.85).
        homes: Each card's center in the finished Cube, bottom first: fixed when the Cube is
            built, so build it where it will stand (`center=`) and lay the cards out from there.
        side: The Cube's side.
    """

    cards: list[m.Prism]
    homes: list[np.ndarray]
    side: float


def card_cube(side: float = 1.0, *, cards: int = 12, center: np.ndarray | None = None
              ) -> m.Group:
    """The Cube built of square cards (bible § 6.2): `cards` cards `side / cards` thick, each
    an opaque lit box in `SPACE["card"]`, every other card 6 % darker so the layers read
    (*measured*: as legible as drawn edges and 10 % cheaper to render, with no strokes).

    The cards are built in their places (`homes`); a scene that lays them out first (s19's
    grid beside the Cube) moves them, and `place` or `stack` brings them home.

    Args:
        side: The Cube's side in u.
        cards: How many cards (12, 1/12 u thick at side 1).
        center: The Cube's center; None rests it on the plane at the origin
            (center (0, 0, side / 2)).

    Returns:
        A `CardCube` (a `Group`; `.cards` and `.homes` bottom first).
    """
    st = _st()
    c = _point(center, np.array([0.0, 0.0, side / 2]))
    t = side / max(int(cards), 1)
    color = m.ManimColor(st.SPACE["card"])
    tones = (color, color.darker(0.06))
    cube = CardCube()
    cube.side = float(side)
    cube.cards = []
    cube.homes = []
    for i in range(max(int(cards), 1)):
        card = m.Prism(dimensions=(side, side, t), fill_color=tones[i % 2], fill_opacity=1.0,
                       stroke_width=0)
        card.set_material(m.Material(roughness=_CARD_ROUGHNESS))
        home = c + (-side / 2 + (i + 0.5) * t) * OUT
        card.move_to(home)
        cube.cards.append(card)
        cube.homes.append(home.copy())
        cube.add(card)
    return cube


def _cards_of(cube: m.Group) -> tuple[list[m.Mobject], list[np.ndarray]]:
    cards = list(getattr(cube, "cards", cube.submobjects))
    homes = getattr(cube, "homes", None)
    if homes is None or len(homes) != len(cards):
        homes = [np.asarray(card.get_center(), dtype=float).copy() for card in cards]
    return cards, [np.asarray(h, dtype=float) for h in homes]


def _at_home(card: m.Mobject, home: np.ndarray) -> bool:
    return bool(np.allclose(card.get_center(), home, atol=1e-6))


def place(cube: m.Group, index: int, *, run_time: float = 0.9) -> m.Animation:
    """One card of a `card_cube` is laid on the stack (script/s19.md LR1): from wherever it
    lies (s19's grid beside the Cube) it glides up to 0.6 u above its place and drops onto it
    in the last 0.25 s, so it lands at the end, on a cue word ("Now a second, now a third").
    A card still at its place, never laid out, appears 0.6 u above it as it begins to fall.
    No sound: the scene adds the tap at the landing (`run_time` after the cue).

    A frame-by-frame play (two motions of the card in one `Succession`), which costs little:
    a card is six faces.

    Args:
        cube: A `card_cube`.
        index: The card, 0 the bottom one.
        run_time: Seconds, from the cue to the landing.

    Returns:
        The animation.
    """
    cards, homes = _cards_of(cube)
    card, home = cards[index], homes[index]
    drop, _, rise = _DROP
    run_time = float(run_time)
    fall_time = min(drop, run_time)
    if _at_home(card, home):
        card.shift(rise * OUT)
        fall = card.animate(run_time=fall_time, rate_func=m.rush_into, introducer=True).shift(
            -rise * OUT)
        wait = run_time - fall_time
        return fall if wait <= 1e-9 else m.Succession(m.Wait(wait), fall)
    fall = card.animate(run_time=fall_time, rate_func=m.rush_into).move_to(home)
    glide_time = run_time - fall_time
    if glide_time <= 1e-9:
        return fall
    glide = card.animate(run_time=glide_time, rate_func=m.smooth).move_to(home + rise * OUT)
    return m.Succession(glide, fall)


def stack(cube: m.Group, *, start: int = 0, run_time: float | None = 6.0) -> m.Animation:
    """The cards are laid one on another, "not ... Northward of the other, but on the other"
    (§ 19): from card `start` up, each drops from 0.6 u above its place in 0.25 s, 0.4 s after
    the one below (bible § 11.10); a longer `run_time` holds the finished Cube to its end, a
    shorter one brings the cards closer together; None is the natural length.

    A card still at its place (never laid out) is lifted 0.6 u when `stack` is called and joins
    the scene as it begins to fall, so call it before the Cube is in the scene. A card laid out
    elsewhere (s19's grid) first glides to 0.6 u above its place (0.5 s), then drops: s19.011's
    `stack(cube, start=7, run_time=2.4)` deals cards 7 to 11 from the grid. A pure tween when
    every card is at its place; otherwise frame by frame. No sound.

    Args:
        cube: A `card_cube`.
        start: The first card laid (0 the bottom); the cards below it stay where they are.
        run_time: Seconds; None for the natural length.

    Returns:
        The animation.
    """
    cards, homes = _cards_of(cube)
    pairs = list(zip(cards, homes, strict=True))[int(start):]
    if not pairs:
        return m.Wait(float(run_time or 0.0))
    n = len(pairs)
    drop, gap, rise = _DROP
    travel = 0.0 if all(_at_home(c, h) for c, h in pairs) else _TRAVEL
    natural = travel + drop + gap * (n - 1)
    total = natural if run_time is None else float(run_time)
    if natural > total:  # bring the cards closer together, then shorten the glide and fall
        gap = max(total - travel - drop, 0.0) / max(n - 1, 1)
        if travel + drop > total:
            drop = max(min(drop, total), 0.0)
            travel = max(total - drop, 0.0) if travel > 0 else 0.0
    parts: list[m.Animation] = []
    for i, (card, home) in enumerate(pairs):
        delay = i * gap
        if _at_home(card, home):
            card.shift(rise * OUT)
            fall = card.animate(run_time=drop, rate_func=m.rush_into, introducer=True).shift(
                -rise * OUT)
            delay += travel
            parts.append(fall if delay <= 1e-9 else m.Succession(m.Wait(delay), fall))
        else:
            steps: list[m.Animation] = [] if delay <= 1e-9 else [m.Wait(delay)]
            if travel > 1e-9:
                steps.append(card.animate(run_time=travel, rate_func=m.smooth).move_to(
                    home + rise * OUT))
            steps.append(card.animate(run_time=drop, rate_func=m.rush_into).move_to(home))
            parts.append(steps[0] if len(steps) == 1 else m.Succession(*steps))
    if total > natural - 1e-9 and total > max(p.run_time for p in parts) + 1e-9:
        parts.append(m.Wait(total))
    return m.AnimationGroup(*parts)


class SweptCube(m.Group):
    """The Cube a Square sweeps out by moving "not Northward, but upward" (§ 19): the place he
    left, four translucent luminous walls, the risers at the corners, and the Square himself on
    top, all unlit paint (the Square is a Flatlander: luminous edges never take light).

    Family, for a square: [0] floor (the square he began in, `STONE`), [1] to [4] walls,
    [5] risers, [6] the Square's glow, [7] the Square (a drawn lid), and [8] the rider when one
    is given. A rider with n corners has n walls, and the later indices shift by n − 4.
    The parts are also attributes: `floor`, `walls`, `risers`, `aura`, `lid`, `rider`.
    """

    floor: m.VMobject
    walls: list[m.VMobject]
    risers: m.VMobject
    aura: m.VMobject
    lid: m.VMobject
    rider: m.Mobject | None = None
    drawn_by_updater = True
    """Its updater is its drawing: a cut that keeps it must keep the updater."""

    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset the widths for a shot: floor and risers 1.5 px, the lid 3 px over an 8 px
        glow, the aura 15 and 24 px; the rider restrokes itself."""
        sh = shot or _st().shot()
        self.floor.set_stroke(width=sh.sw(1.5))
        self.risers.set_stroke(width=sh.sw(1.5))
        self.aura.set_stroke(width=sh.sw(15.0))
        self.aura.set_stroke(width=sh.sw(24.0), background=True)
        self.lid.set_stroke(width=sh.sw(3.0))
        self.lid.set_stroke(width=sh.sw(8.0), background=True)
        if self.rider is not None and callable(getattr(self.rider, "restroke", None)):
            self.rider.restroke(sh)
        return self


def swept_cube(side: float = 1.0, *, center: np.ndarray | None = None,
               figure: m.Mobject | None = None) -> tuple[m.Group, m.ValueTracker]:
    """A Cube made by moving a Square perpendicular to himself (bible § 6.2, § 11.10). The
    tracker is the height he has risen; an updater rebuilds the walls from it each frame, on
    the floor where it is then, so the Cube may be moved whole (`move_to`, `shift`, and their
    tweens: s19.022a's two cubes change places).

    Over a lit sheet, keep the key's shadows off while he rises (`Rig.shadows(False)`):
    *measured*, the glow strokes of a figure above the plane cast blotchy shadows, and a
    luminous Flatlander is better without one.

    Args:
        side: The Square's side in u (the Square's own is 0.707); ignored with a `figure`.
        center: The center of the square he starts in, in the plane; None is the origin.
        figure: The Square himself (a `figures` figure), to ride on top in place of the drawn
            lid: it joins the group, is kept centered on the top face, and its own corners
            (`vertices()`, any heading, any polygon) shape the walls. None draws the lid.

    Returns:
        (the `SweptCube`; the height tracker, starting at 0).
    """
    st = _st()
    sh = st.shot()
    c = _point(center)
    corners = getattr(figure, "vertices", None) if figure is not None else None
    if callable(corners):
        v = np.asarray(corners(), dtype=float)
        middle = figure.centroid() if hasattr(figure, "centroid") else v.mean(axis=0)
        base = [c + np.array([p[0] - middle[0], p[1] - middle[1], 0.0]) for p in v]
    else:
        half = side / 2
        base = [c + np.array([sx * half, sy * half, 0.0])
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    n = len(base)
    tracker = m.ValueTracker(0.0)
    floor = m.Polygon(*base, stroke_color=st.STONE, stroke_width=sh.sw(1.5),
                      stroke_opacity=0.7, fill_opacity=0.0)
    walls = [m.Polygon(base[0], base[1], base[1] + 1e-3 * OUT, base[0] + 1e-3 * OUT,
                       stroke_width=0, fill_color=st.EDGE, fill_opacity=0.07)
             for _ in range(n)]
    risers = m.VMobject(stroke_color=st.EDGE, stroke_width=sh.sw(1.5), stroke_opacity=0.75)
    aura = m.Polygon(*base, stroke_color=st.GOLD, stroke_width=sh.sw(15.0), stroke_opacity=0.07,
                     fill_opacity=0.0)
    aura.set_stroke(st.GOLD, width=sh.sw(24.0), opacity=0.04, background=True)
    lid = m.Polygon(*base, stroke_color=st.EDGE, stroke_width=sh.sw(3.0),
                    fill_color=st.EDGE, fill_opacity=0.06)
    lid.set_stroke(st.GOLD, width=sh.sw(8.0), opacity=0.16, background=True)
    for mob in (aura, lid):
        mob.joint_type = m.LineJointType.ROUND
    cube = SweptCube(floor, *walls, risers, aura, lid)
    cube.floor, cube.walls, cube.risers, cube.aura, cube.lid = floor, walls, risers, aura, lid
    cube.rider = figure
    if figure is not None:
        for mob in (aura, lid):
            mob.set_stroke(opacity=0.0)
            mob.set_stroke(opacity=0.0, background=True)
        lid.set_fill(opacity=0.0)
        cube.add(figure)

    def rider_center() -> np.ndarray:
        middle = figure.centroid() if hasattr(figure, "centroid") else figure.get_center()
        return np.asarray(middle, dtype=float)

    start = np.mean(base, axis=0)

    def rebuild(_: m.Mobject) -> None:
        z = max(tracker.get_value(), 1e-4)
        # from where the floor is now: it is never rebuilt, so moving the cube moves it, and
        # the walls follow (s19.022a's cubes change places; from fixed corners the walls and
        # the lid snapped back to where the cube was built when the move ended)
        ground = [np.asarray(q, dtype=float) for q in floor.points[0::4][:n]]
        top = [b + z * OUT for b in ground]
        for i, wall in enumerate(walls):
            j = (i + 1) % n
            wall.set_points_as_corners([ground[i], ground[j], top[j], top[i], ground[i]])
        ring = [*top, top[0]]
        lid.set_points_as_corners(ring)
        aura.set_points_as_corners(ring)
        pts = []
        for b, t in zip(ground, top, strict=True):
            pts += [b, b + (t - b) / 3, b + 2 * (t - b) / 3, t]
        risers.set_points(np.array(pts))
        if figure is not None:
            here = c + (np.mean(ground, axis=0) - start)
            figure.shift(here + z * OUT - rider_center())

    rebuild(cube)
    cube.add_updater(rebuild)
    return cube, tracker


# ── the tesseract and higher figures ───────────────────────────────────────────────────
def _cube_vertices(n: int) -> np.ndarray:
    return np.array(list(itertools.product((-1.0, 1.0), repeat=n)))


def _cube_edges(v: np.ndarray) -> np.ndarray:
    pairs = [(i, j) for i, j in itertools.combinations(range(len(v)), 2)
             if np.count_nonzero(v[i] != v[j]) == 1]
    return np.array(pairs, dtype=int).reshape(-1, 2)


def _rotation(n: int, planes: Sequence[tuple[int, int]], angles: Sequence[float]) -> np.ndarray:
    """The product of rotations by `angles` in the coordinate `planes`."""
    r = np.eye(n)
    for (a, b), t in zip(planes, angles, strict=True):
        g = np.eye(n)
        c, s = np.cos(t), np.sin(t)
        g[a, a], g[a, b], g[b, a], g[b, b] = c, -s, s, c
        r = g @ r
    return r


def _perspective(p: np.ndarray, eyes: Sequence[float]) -> np.ndarray:
    """Project points from n dimensions down to 3, each step a central projection from the eye
    on the last axis at distance `eyes[k]` (in units of the cube's half side)."""
    q = p
    for eye in eyes:
        w = q[:, -1]
        q = q[:, :-1] * (eye / (eye - w))[:, None]
    return q


def _flash_rate(t: float) -> float:
    """A flash: up in the first fifth, held, down in the last fifth (ends where it began)."""
    if t < 0.2:
        return m.smooth(t / 0.2)
    if t > 0.8:
        return m.smooth((1.0 - t) / 0.2)
    return 1.0


class HyperCube(m.Group):
    """A projected cube of 1 to 8 dimensions, swept and turning (§ 19's ladder of Analogy and
    column of visions, § 20's Extra-Solids): its edges (one path, a glow band as its background
    stroke) and its vertices (one point cloud), in `EDGE` below four dimensions and in
    `SPACE["tesseract"]` from four up, unlit. One updater keeps every part in place from the
    angle tracker (returned by `hypercube`) and the `sweep` tracker.

    Family: [`wake`,] `edges`, `corners`, an undrawn point that carries `origin`, and a second
    whose distance from it carries `size` (so `move_to`, `shift`, `scale`, and their tweens move
    and resize the figure, and a lasting `scale` holds), then the cells (after the first
    `cells()` call) and the corner flashes (after the first `flash_corners()`), which are
    transparent at rest.

    Never `set_opacity` or `set_stroke(opacity=...)` on the whole figure: that would show its
    resting cells and flashes. Dim and brighten it with `luster_to`; `FadeIn`, `FadeOut`,
    `Indicate`, `GrowFromCenter`, `Create(fig)`, and `Create(fig.edges)` are safe, and so is a
    pulse (`fig.animate(rate_func=m.there_and_back).scale(1.15)`). A lasting `rotate` does not
    hold: the figure turns by its angle tracker (`spin`), and is drawn square to the axes again
    when the animation ends.

    Attributes:
        dimensions: The number of dimensions (not `dim`, which is ManimGX's own: the points'
            dimension, 3).
        edges: The edge path.
        corners: The vertex cloud.
        sweep: A tracker from 0 to 1, the extent of the last axis: 0 shows the (n − 1)-cube the
            figure is swept from, 1 the whole figure ("every rung made by motion").
        angle: The angle tracker (the same one `hypercube` returns).
        rate: The spin rate in radians a second (`spin`); tween it for a ramp.
        wake: Faint copies of the swept (n − 1)-cube left at every 0.2 of the sweep ("a wake of
            its own"), one path; None unless asked for.
        size: The side of the cube the figure is swept from (its edges below four dimensions,
            its inner cell from four up): twice the distance between its two undrawn points,
            so scaling the figure scales it; it may be set.
        origin: Its `center` (see `hypercube`'s `anchor`), where its undrawn point is now:
            moving the figure moves it; its turning comes from its trackers.
        line_color: The edges' color (not `color`, ManimGX's property that recolors a family).
    """

    dimensions: int
    edges: m.VMobject
    corners: m.PMobject
    drawn_by_updater = True
    """Its updater is its drawing: a cut that keeps it must keep the updater."""
    shared: ClassVar[frozenset[str]] = m.Group.shared | {"angle", "sweep", "rate"}
    """Copies share the trackers. An animation of the whole figure (`FadeIn`, `FadeOut`,
    `Indicate`, a move, a pulse) runs its updaters on a copy, its model, while it plays: with
    copied trackers the model stood still while `spin` turned the figure's own angle, and the
    figure jumped by the angle it had missed when the animation ended (*measured*: 0.4 rad
    after a 0.4 s `Indicate` at 1 rad/s)."""
    sweep: m.ValueTracker
    angle: m.ValueTracker
    rate: m.ValueTracker
    wake: m.VMobject | None
    line_color: m.ManimColor

    # ── geometry ────────────────────────────────────────────────────────────────────
    @property
    def origin(self) -> np.ndarray:
        """Its center (see `hypercube`'s `anchor`): where its undrawn point is now."""
        return np.asarray(self._pin.points[0], dtype=float).copy()

    @origin.setter
    def origin(self, value: np.ndarray) -> None:
        shift = _point(value) - self._pin.points[0]
        self._pin.shift(shift)
        self._gauge.shift(shift)

    @property
    def size(self) -> float:
        """The side of the cube the figure is swept from, in u: twice the distance between its
        two undrawn points (a lasting `scale` holds; without the second point the updater drew
        the old size again as the animation ended)."""
        return 2.0 * float(np.linalg.norm(self._gauge.points[0] - self._pin.points[0]))

    @size.setter
    def size(self, value: float) -> None:
        o = np.asarray(self._pin.points[0], dtype=float)
        d = np.asarray(self._gauge.points[0], dtype=float) - o
        n = float(np.linalg.norm(d))
        self._gauge.move_to(o + (d / n if n > 1e-12 else np.array([1.0, 0.0, 0.0]))
                            * max(float(value), 0.0) / 2)

    @m.override_animation(m.Create)
    def _create(self, **kwargs: Any) -> m.Animation:
        """`m.Create(fig)` draws every part together over its whole run time (s19.053a's
        "drawn with `m.Create`, 1.0 s"): with `Create`'s own lag of 1 the parts follow one
        another (the wake, the edges, the corners, the undrawn points), and the edges were
        drawn in the first part of the run time. A `lag_ratio` given is kept."""
        return m.Create(self, **{"lag_ratio": 0.0, **kwargs}, use_override=False)

    @m.override_animation(m.Uncreate)
    def _uncreate(self, **kwargs: Any) -> m.Animation:
        """`m.Uncreate(fig)`: every part undrawn together over the whole run time, as `Create`."""
        return m.Uncreate(self, **{"lag_ratio": 0.0, **kwargs}, use_override=False)

    def _setup(self, dim: int, size: float, eye: float, ratio: float,
               planes: tuple[tuple[int, int], ...], flat: bool, anchor: str) -> None:
        self.dimensions, self.size = dim, float(size)
        self._eye, self._ratio, self._planes = float(eye), float(ratio), planes
        self._flat, self._anchor = bool(flat), anchor
        self._v = _cube_vertices(dim)
        self._pairs = _cube_edges(self._v)
        last = self._v[:, dim - 1]
        self._rows_moving = last > 0
        start = np.nonzero(~self._rows_moving)[0]
        index = {int(j): k for k, j in enumerate(start)}
        self._face = start
        self._face_pairs = np.array([(index[int(a)], index[int(b)]) for a, b in self._pairs
                                     if a in index and b in index], dtype=int).reshape(-1, 2)
        self._cells: list[m.VMobject] | None = None
        self._cell_index: list[np.ndarray] = []
        self._flashes: list[m.PMobject] | None = None

    def _shift(self) -> np.ndarray:
        """Where the anchor puts the figure: for "start", the face the sweep starts from at
        `center` (at angle 0)."""
        if self._anchor != "start" or self.dimensions == 4:
            return np.zeros(3)
        if self.dimensions <= 3:
            d = np.zeros(3)
            d[self.dimensions - 1] = 1.0
        else:
            d = _OBLIQUE_LEN * _OBLIQUE[self.dimensions - 5]
        return (self.size / 2) * d

    def _rot(self, angle: float) -> np.ndarray:
        angles = [angle * self._ratio ** k for k in range(len(self._planes))]
        return _rotation(self.dimensions, self._planes, angles)

    def _project(self, q: np.ndarray, angle: float) -> np.ndarray:
        """Points of n-space (rows, in half-sides) to the scene, at a rotation angle."""
        n = self.dimensions
        r = q @ self._rot(angle).T
        p = np.zeros((len(r), 3))
        k = min(n, 3)
        p[:, :k] = r[:, :k]
        if n >= 4:
            p *= ((self._eye + 1.0) / np.maximum(self._eye - r[:, 3], 0.25))[:, None]
        for axis in range(4, n):
            p += r[:, axis:axis + 1] * (_OBLIQUE_LEN * _OBLIQUE[axis - 4])
        origin = self._pin.points[0]
        p = origin + (self.size / 2) * p + self._shift()
        if self._flat:
            dz = p[:, 2] - origin[2]
            p[:, 0] += dz * _RECEDE[0]
            p[:, 1] += dz * _RECEDE[1]
            p[:, 2] = origin[2]
        return p

    def _swept(self, s: float) -> np.ndarray:
        q = self._v.copy()
        q[self._rows_moving, self.dimensions - 1] = -1.0 + 2.0 * float(s)
        return q

    def project(self, angle: float, sweep: float | None = None) -> np.ndarray:
        """The vertices in the scene at a rotation angle and a sweep, (2**dim, 3).

        Args:
            angle: The angle tracker's value.
            sweep: The sweep (0 to 1, clipped as the drawing clips it); None is the `sweep`
                tracker's value.
        """
        s = self.sweep.get_value() if sweep is None else float(sweep)
        return self._project(self._swept(float(np.clip(s, 0.0, 1.0))), float(angle))

    def vertices(self) -> np.ndarray:
        """Where the vertices are now (from the trackers), (2**dim, 3): for rings or flashes
        at the corners of a figure that is not turning."""
        return self.project(self.angle.get_value())

    # ── the updater ─────────────────────────────────────────────────────────────────
    def _follow(self, *_: Any) -> None:
        angle = self.angle.get_value()
        s = float(np.clip(self.sweep.get_value(), 0.0, 1.0))
        p = self._project(self._swept(s), angle)
        pairs = self._pairs
        self.edges.set_points(_segments(p[pairs[:, 0]], p[pairs[:, 1]]))
        self.corners.set_points(p)
        if self.wake is not None:
            self.wake.set_points(self._wake_points(angle, s))
        if self._cells is not None:
            for cell, index in zip(self._cells, self._cell_index, strict=True):
                cell.set_points(self._cell_points(p, index))
        if self._flashes is not None:
            for k, mark in enumerate(self._flashes):
                mark.set_points(p[k:k + 1])

    def _wake_points(self, angle: float, s: float) -> np.ndarray:
        """Four copies of the start face, at sweeps 0.2, 0.4, 0.6, 0.8; a copy the sweep has
        not reached yet lies under the moving face (same color: it does not show)."""
        face = self._v[self._face].copy()
        out = []
        for t in (0.2, 0.4, 0.6, 0.8):
            q = face.copy()
            q[:, self.dimensions - 1] = -1.0 + 2.0 * min(t, s)
            p = self._project(q, angle)
            fp = self._face_pairs
            if len(fp):
                out.append(_segments(p[fp[:, 0]], p[fp[:, 1]]))
            else:  # a point's copies: zero-length curves (dots)
                out.append(_segments(p, p))
        return np.concatenate(out)

    def _cell_points(self, p: np.ndarray, index: np.ndarray) -> np.ndarray:
        if self.dimensions == 1:  # an end point: a zero-length curve, a dot by its round cap
            return _segments(p[index[:1]], p[index[:1]])
        if self.dimensions == 3:  # a square: a closed polygon, so it can be filled
            ring = p[index]
            return _segments(ring, np.roll(ring, -1, axis=0))
        return _segments(p[index[:, 0]], p[index[:, 1]])

    # ── cells, flashes, luster, spin ────────────────────────────────────────────────
    def cells(self) -> list[m.VMobject]:
        """The bounding (n − 1)-cubes, as paths that follow the figure ("8 bounding Cubes",
        "six bounding Squares", "four bounding Lines", "two bounding Points"): for each axis
        in turn, the cell at −1 and the cell at +1. A square's cells are closed polygons (fill
        them to flash a face); a segment's are its end points, dots when lit.

        They join the figure transparent (stroke and glow band at opacity 0) and stay; tween
        their paint (`flash_cells` does it), never their points. Built on the first call.

        Returns:
            The cells, 2 × dim paths.
        """
        if self._cells is not None:
            return list(self._cells)
        st = _st()
        sh = st.shot()
        n = self.dimensions
        v, pairs = self._v, self._pairs
        cells: list[m.VMobject] = []
        self._cell_index = []
        for axis in range(n):
            for sign in (-1.0, 1.0):
                inside = np.nonzero(v[:, axis] == sign)[0]
                if n == 1:
                    index = inside
                elif n == 3:
                    j, k = (a for a in range(3) if a != axis)
                    order = []
                    for sj, sk in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        hit = [i for i in inside if v[i, j] == sj and v[i, k] == sk]
                        order.append(hit[0])
                    index = np.array(order, dtype=int)
                else:
                    keep = np.isin(pairs[:, 0], inside) & np.isin(pairs[:, 1], inside)
                    index = pairs[keep]
                width = _CELL_DOT_PX if n == 1 else _CELL[0]
                cell = m.VMobject(stroke_color=st.EDGE, stroke_width=sh.sw(width),
                                  stroke_opacity=0.0, fill_color=st.EDGE, fill_opacity=0.0)
                cell.set_stroke(st.EDGE, width=sh.sw(_CELL[1]), opacity=0.0, background=True)
                cell.joint_type = m.LineJointType.ROUND
                cell.cap_style = m.CapStyleType.ROUND
                cell.set_z_index(1)
                cells.append(cell)
                self._cell_index.append(index)
        self._cells = cells
        self.add(*cells)
        self._follow()
        return list(cells)

    def flash_cells(self, *, lag: float = 0.3, duration: float = 0.35, color: Any = None,
                    fill: float = 0.0, order: Sequence[int] | None = None) -> m.Animation:
        """The cells light one after another, each its edges at full `EDGE` with a glow
        (s19.072a, s19.096; a square's faces with `fill`, s19.070), and go out. They follow
        the figure while it turns. Tweens of the cells' paint (the figure's updater makes the
        play frame by frame).

        Args:
            lag: Seconds between one cell's start and the next.
            duration: Seconds each cell is lit, its rise and fall included.
            color: The lit color; None is `EDGE`.
            fill: A square's faces: the fill opacity they flash to (s19.070: 0.18).
            order: The cells by index (`cells()`), None for all in order.

        Returns:
            The animation.
        """
        st = _st()
        cells = self.cells()
        chosen = [cells[i] for i in (range(len(cells)) if order is None else order)]
        c = st.EDGE if color is None else color
        face = float(fill) if fill > 0 and self.dimensions == 3 else None

        def lit(cell: m.VMobject) -> None:
            cell.set_stroke(c, opacity=1.0).set_stroke(c, opacity=_CELL[2], background=True)
            if face is not None:
                cell.set_fill(c, opacity=face)

        flashes = [_tween(cell, lit, run_time=float(duration), rate_func=_flash_rate)
                   for cell in chosen]
        if len(flashes) == 1:
            return flashes[0]
        return m.LaggedStart(*flashes, lag_ratio=float(lag) / max(float(duration), 1e-6))

    def flash_corners(self, *, lag: float = 0.05, duration: float = 0.4,
                      color: Any = None) -> m.Animation:
        """The vertices flash one after another, a bright dot swelling at each ("sixteen
        terminal points", s19.067b, s19.096), following the figure while it turns. The dots
        join the figure on the first call, transparent at rest. Tweens of their paint.

        Args:
            lag: Seconds between one corner's flash and the next.
            duration: Seconds each flash lasts.
            color: Their color; None is `EDGE`.

        Returns:
            The animation.
        """
        st = _st()
        c = m.ManimColor(st.EDGE if color is None else color)
        if self._flashes is None:
            sh = st.shot()
            p = self.vertices()
            self._flashes = []
            for k in range(len(p)):
                mark = m.PMobject(stroke_width=100 * sh.u(_FLASH_PX))
                mark.add_points(p[k:k + 1], color=c, alpha=0.0)
                mark.set_z_index(2)
                self._flashes.append(mark)
            self.add(*self._flashes)
        flashes = [_tween(mark, lambda x: x.set_fill(c, opacity=1.0), run_time=float(duration),
                          rate_func=_flash_rate) for mark in self._flashes]
        if len(flashes) == 1:
            return flashes[0]
        return m.LaggedStart(*flashes, lag_ratio=float(lag) / max(float(duration), 1e-6))

    def luster_to(self, k: float, *, run_time: float = 1.0) -> m.Animation:
        """Dim or brighten the figure: its edges and corners to `k` times their opacity (at
        most 1), its glow band and wake to `k` times theirs (s19.062 dims to 0.35; s19.074
        dims to 0.3 and brightens one back; `luster_to(1)` restores). Cells and flashes at rest
        stay transparent. A tween of each part's paint.

        Args:
            k: The level, 1 the figure's own.
            run_time: Seconds.

        Returns:
            The animation.
        """
        k = max(float(k), 0.0)
        opts = {"run_time": float(run_time)}
        line, glow, wake = min(k, 1.0), min(_HYPER_GLOW[1] * k, 1.0), min(_WAKE[1] * k, 1.0)
        color = self.line_color
        anims = [_tween(self.edges, lambda e: e.set_stroke(opacity=line).set_stroke(
                     opacity=glow, background=True), **opts),
                 _tween(self.corners, lambda c: c.set_fill(color, opacity=line), **opts)]
        if self.wake is not None:
            anims.append(_tween(self.wake, lambda w: w.set_stroke(opacity=wake), **opts))
        return m.AnimationGroup(*anims)

    def spin(self, rate: float = 0.3) -> Self:
        """Turn the figure steadily at `rate` radians a second from now on (the scripts'
        "a `flow` turns it at 0.3 rad/s"); `spin(0)` stops it dead. Instant: it sets `rate`
        (tween `fig.rate` for a ramp: "the rotation quickens", "every rotation stops (0.4 s)").
        A flow updater on the figure advances the angle tracker, so the tracker need not be in
        the scene; do not tween the angle while the figure spins. A cut that cleared the
        figure's updaters (`clear_shot`) is undone by the next `spin`: it attaches the drawing
        and the turning again.

        Args:
            rate: Radians a second.

        Returns:
            Self.
        """
        self.rate.set_value(float(rate))
        turner = getattr(self, "_turner", None)
        if turner is None:
            angle, speed = self.angle, self.rate

            @flow
            def turn(_: m.Mobject, dt: float) -> None:
                if dt:
                    angle.increment_value(speed.get_value() * dt)

            turner = self._turner = turn
        if all(u != self._follow for u in self.updaters):  # cleared by a cut (`clear_shot`)
            self.add_updater(self._follow)
        if all(u is not turner for u in self.updaters):  # new, or cleared by a cut
            self.add_updater(turner, index=0)
        return self

    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset the widths for a shot: edges 2 px over a 7 px glow band, corners 5 px, the
        wake 1.5 px, cells 3 px over a 10 px band (a segment's end points 10 px), flashes
        12 px."""
        sh = shot or _st().shot()
        self.edges.set_stroke(width=sh.sw(_TESSERACT_PX))
        self.edges.set_stroke(width=sh.sw(_HYPER_GLOW[0]), background=True)
        self.corners.set_stroke(width=100 * sh.u(_CORNER_PX))
        if self.wake is not None:
            self.wake.set_stroke(width=sh.sw(_WAKE[0]))
        for cell in self._cells or ():
            cell.set_stroke(width=sh.sw(_CELL_DOT_PX if self.dimensions == 1 else _CELL[0]))
            cell.set_stroke(width=sh.sw(_CELL[1]), background=True)
        for mark in self._flashes or ():
            mark.set_stroke(width=100 * sh.u(_FLASH_PX))
        return self


def hypercube(dim: int = 5, size: float = 1.0, *, center: np.ndarray | None = None,
              eye: float = 4.0, ratio: float = 0.5,
              planes: Sequence[tuple[int, int]] | None = None, sweep: float = 1.0,
              wake: bool = False, flat: bool = False, anchor: str = "center"
              ) -> tuple[m.Group, m.ValueTracker]:
    """A cube of `dim` dimensions, made by motion and turning (§ 19's ladder of Analogy and
    column of visions, § 20's Extra-Solids and Double Extra-Solids; script/s19.md LR3,
    s20.md LR7): a point moving makes a line (1), a line a square (2), a square a cube (3), a
    cube in "some altogether new direction" a tesseract (4), and so on to 8.

    Projection: the first three axes are x, y, z; the fourth is a perspective from an eye
    `eye` half-sides out (the tesseract's cube in a cube: its inner cell has side `size`, its
    outer `size × (eye + 1) / (eye − 1)`, 5/3 at the default); axes 5 to 8 are fixed oblique
    directions, edges 0.9 × `size` long, so each new sweep reads as a new direction. The
    vertices turn by the angle tracker in one plane and by `ratio` times it in a second before
    they are projected; with ratio 0.5 the figure looks the same again at 2π, so `0 → TAU`
    loops.

    The sweep (`fig.sweep`, 0 to 1) is the extent of the last axis: at 0 the figure is the
    (n − 1)-cube it is swept from, at angle 0 exactly `hypercube(n − 1, size)` at its own
    sweep 1 (for four dimensions, its inner cell); tween it to sweep the figure out. Lines are
    `EDGE` below four dimensions, `SPACE["tesseract"]` from four up (bible § 1.1), 2 px with a
    soft glow band; the vertices are points. One updater keeps everything in place.

    Over a lit sheet, turn the key's shadows off while it shows (`Rig.shadows(False)`):
    *measured*, every stroke casts, and lines this thin cast blotchy, aliased shadows (the
    engine has no per-mobject switch), and a figure of four dimensions has no business
    casting a shadow in three.

    Args:
        dim: The number of dimensions, 1 to 8 (4 is the tesseract, 5 the "Double
            Extra-Solid").
        size: The side of the cube the figure is swept from, in u (below four dimensions its
            edges; from four up its inner cell).
        center: Where the whole figure is centered (see `anchor`); None is the origin.
        eye: The fourth axis's eye, in half-sides from the figure's middle (above 1).
        ratio: The second rotation's angle as a share of the first.
        planes: The rotation planes as axis pairs; None is (x, last) and (y, second last) from
            four dimensions up, x-z and x-y for a cube, x-y for a square, none for a segment.
        sweep: The sweep's starting value (1 the whole figure).
        wake: Whether to leave faint copies of the swept (n − 1)-cube at every 0.2 of the
            sweep (`fig.wake`, s19.095: "a wake of its own").
        flat: For a 2D scene (§ 20): the figure is laid in the plane through `center`, its
            third axis drawn receding up and to the left at 30°, six tenths as long, the book's
            oblique (a flat projection of a cube that looks like a cube).
        anchor: "center" centers the whole figure on `center`; "start" puts the face the sweep
            starts from at `center`, so a figure grows out of the lower one drawn at the same
            center (§ 20's tesseract sweeping a five-cube).

    Returns:
        (the `HyperCube`; the angle tracker, starting at 0).

    Raises:
        ValueError: For fewer than 1 or more than 8 dimensions, a plane of one axis or of an
            axis the figure lacks, an eye at or below 1, or an unknown anchor.
    """
    dim = int(dim)
    if not 1 <= dim <= _MAX_DIM:
        raise ValueError(f"a hypercube has 1 to {_MAX_DIM} dimensions, not {dim}")
    if dim >= 4 and not eye > 1.0:
        raise ValueError(f"the fourth axis's eye must lie beyond the figure (above 1), not {eye}")
    if anchor not in ("center", "start"):
        raise ValueError(f"anchor must be 'center' or 'start', not {anchor!r}")
    if planes is None:
        planes = (((0, dim - 1), (1, dim - 2)) if dim > 3 else
                  ((0, 2), (0, 1)) if dim == 3 else ((0, 1),) if dim == 2 else ())
    planes = tuple((int(a), int(b)) for a, b in planes)
    for a, b in planes:
        if a == b or not (0 <= a < dim and 0 <= b < dim):
            raise ValueError(f"a rotation plane needs two different axes of the figure, "
                             f"not {(a, b)} in {dim} dimensions")
    st = _st()
    sh = st.shot()
    color = m.ManimColor(st.EDGE if dim <= 3 else st.SPACE["tesseract"])
    tracker = m.ValueTracker(0.0)
    edges = m.VMobject(stroke_color=color, stroke_width=sh.sw(_TESSERACT_PX))
    edges.set_stroke(color, width=sh.sw(_HYPER_GLOW[0]), opacity=_HYPER_GLOW[1], background=True)
    edges.joint_type = m.LineJointType.ROUND
    edges.cap_style = m.CapStyleType.ROUND
    corners = m.PMobject(stroke_width=100 * sh.u(_CORNER_PX))
    corners.add_points(np.zeros((2 ** dim, 3)), color=color)
    trail = None
    if wake:
        trail = m.VMobject(stroke_color=color, stroke_width=sh.sw(_WAKE[0]),
                           stroke_opacity=_WAKE[1])
        trail.cap_style = m.CapStyleType.ROUND
    pin = m.VectorizedPoint(_point(center))
    gauge = m.VectorizedPoint(_point(center) + np.array([float(size) / 2, 0.0, 0.0]))
    figure = HyperCube(*([trail] if trail is not None else []), edges, corners, pin, gauge)
    figure.edges, figure.corners, figure.wake, figure.line_color = edges, corners, trail, color
    figure._pin, figure._gauge = pin, gauge
    figure.angle = tracker
    figure.sweep = m.ValueTracker(float(sweep))
    figure.rate = m.ValueTracker(0.0)
    figure._setup(dim, float(size), float(eye), float(ratio), planes, bool(flat), anchor)
    figure._follow()
    figure.add_updater(figure._follow)
    return figure, tracker


def tesseract(size: float = 1.0, *, center: np.ndarray | None = None, eye_w: float = 4.0
              ) -> tuple[m.Group, m.ValueTracker]:
    """A turning tesseract (§ 19, bible § 11.10): the tracker is the angle of a double rotation
    in the x-w and y-z planes (the y-z angle half the x-w one, so 0 to 2π loops), projected
    from w = `eye_w`. Unlit lines in `SPACE["tesseract"]`, 2 px. An updater.

    `size` is the side of its middle section (w = 0), as before library pass 2: its inner cell
    is `size × eye_w / (eye_w + 1)` (0.8 × at the default). The figure is a `HyperCube`, with
    its sweep, cells, and helpers.

    Args:
        size: The side of its middle section after projection, in u.
        center: Where it is centered; None is the origin.
        eye_w: The eye's place on the w axis, in half-sides.

    Returns:
        (the `HyperCube`; the angle tracker, starting at 0).
    """
    return hypercube(4, size * eye_w / (eye_w + 1.0), center=center, eye=eye_w,
                     planes=((0, 3), (1, 2)))


# ── sections and wire boxes: insides and outlines ──────────────────────────────────────
class _Loop(m.VMobject):
    """A closed dashed outline (a solid's section): straight curves of nearly equal length,
    so the dash window, which runs over the curves, makes even dashes; `restroke` keeps the
    width and the dashes (6 px on, 6 px off) the same on screen."""

    px: float = _SECTION_PX[0]
    on: float = _SECTION_PX[1]
    off: float = _SECTION_PX[2]
    perimeter: float = 0.0

    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset the width and the dashes for a shot."""
        from manimgx.mobjects.shapes import dash_pattern

        sh = shot or _st().shot()
        period = sh.u(self.on + self.off)
        count = max(2, int(round(self.perimeter / max(period, 1e-9))))
        self.paint = self.paint.but(dash=dash_pattern(count, self.on / (self.on + self.off),
                                                      0, True))
        self.set_stroke(width=sh.sw(self.px))
        return self


def _loop(ring: np.ndarray, *, color: Any, px: float = _SECTION_PX[0],
          pieces: int = 96) -> _Loop:
    """A closed dashed outline through the corners `ring` (k, 3), each side cut into curves of
    about perimeter / `pieces`."""
    ring = np.asarray(ring, dtype=float)
    nxt = np.roll(ring, -1, axis=0)
    lengths = np.linalg.norm(nxt - ring, axis=1)
    perimeter = float(lengths.sum())
    step = perimeter / pieces if perimeter > 0 else 1.0
    a_list, b_list = [], []
    for p, q, length in zip(ring, nxt, lengths, strict=True):
        k = max(1, int(round(length / step)))
        t = np.linspace(0.0, 1.0, k + 1)[:, None]
        pts = p + (q - p) * t
        a_list.append(pts[:-1])
        b_list.append(pts[1:])
    loop = _Loop(stroke_color=color, fill_opacity=0.0)
    loop.set_points(_segments(np.concatenate(a_list), np.concatenate(b_list)))
    loop.px, loop.perimeter = float(px), perimeter
    loop.cap_style = m.CapStyleType.BUTT
    return loop.restroke()


def _hull2d(pts: np.ndarray) -> np.ndarray:
    """The convex hull of 2D points, counterclockwise (Andrew's monotone chain)."""
    p = np.unique(np.round(pts, 9), axis=0)
    if len(p) <= 2:
        return p
    p = p[np.lexsort((p[:, 1], p[:, 0]))]

    def turn(o: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
        return float((a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]))

    def half(points: np.ndarray) -> list[np.ndarray]:
        out: list[np.ndarray] = []
        for q in points:
            while len(out) >= 2 and turn(out[-2], out[-1], q) <= 1e-12:
                out.pop()
            out.append(q)
        return out

    lower, upper = half(p), half(p[::-1])
    return np.array(lower[:-1] + upper[:-1])


def _faces_of(solid: m.Mobject) -> list[np.ndarray]:
    """The corners of each planar face of a solid built of polygon paths (rows of a face)."""
    faces = []
    for leaf in solid.family_members_with_points():
        if not isinstance(leaf, m.VMobject) or isinstance(leaf, m.MeshMobject):
            continue
        pts = np.asarray(leaf.points, dtype=float)
        if len(pts) < 12:
            continue
        corners = pts[0::4]
        if np.allclose(corners[-1], corners[0], atol=1e-9) and len(corners) > 3:
            corners = corners[:-1]
        faces.append(corners)
    return faces


def _round_kind(solid: m.Mobject) -> str | None:
    for mob in [solid, *solid.get_family()]:
        if isinstance(mob, m.Cone):
            return "cone"
        if isinstance(mob, m.Cylinder):
            return "cylinder"
        if isinstance(mob, m.Sphere):
            return "sphere"
    return None


def _ring_at(c: np.ndarray, r: float, z: float, pieces: int = 96) -> np.ndarray:
    t = np.linspace(0.0, 2 * np.pi, pieces, endpoint=False)
    return np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t), np.full_like(t, z)], axis=1)


class Sections(m.VGroup):
    """A solid's horizontal sections, dashed outlines bottom first (`sections`).

    Attributes:
        heights: Each outline's height, bottom first.
    """

    heights: list[float]

    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset every outline's width and dashes for a shot."""
        for loop in self.submobjects:
            loop.restroke(shot)
        return self


def sections(solid: m.Mobject, *, count: int = 9, color: Any = None) -> m.VGroup:
    """A solid as the book teaches it, built of planes (script/s19.md LR4): its `count`
    horizontal sections at evenly spaced heights, each a dashed `STONE` outline (1.5 px, 6 on,
    6 off) at its height, aligned with the solid. Circles for the cylinder, the cone, the
    sphere, and the pearl; squares for the cube and the pyramid; triangles for the prism;
    pentagons and decagons for the dodecahedron: the shape each section is.

    Takes a member of `solids()`, a `pearl`, or any upright `Sphere`, `Cylinder`, `Cone`, or
    convex solid of planar polygon faces (`Cube`, `Prism`), as it stands now. The solid is
    not changed: the scene swaps it for its sections ("an X-ray cut ... in one frame").

    Args:
        solid: The solid.
        count: How many sections; they lie at (k + ½) / count of its height.
        color: The outlines' color; None is `STONE`.

    Returns:
        A `Sections` group (styled, with `restroke`), bottom first; `.heights`.

    Raises:
        TypeError: For a solid that is neither round nor built of planar faces.
    """
    st = _st()
    color = st.STONE if color is None else color
    pts = np.concatenate([np.asarray(x.points, dtype=float)
                          for x in solid.family_members_with_points()])
    lo, hi = float(pts[:, 2].min()), float(pts[:, 2].max())
    middle = (pts.min(axis=0) + pts.max(axis=0)) / 2
    radius = float(max(np.ptp(pts[:, 0]), np.ptp(pts[:, 1]))) / 2
    count = max(int(count), 1)
    heights = [lo + (k + 0.5) * (hi - lo) / count for k in range(count)]
    kind = _round_kind(solid)
    faces = [] if kind is not None else _faces_of(solid)
    if kind is None and not faces:
        raise TypeError(f"sections: {type(solid).__name__} is neither round nor built of "
                        "planar faces")
    group = Sections()
    group.heights = []
    for z in heights:
        if kind == "sphere":
            c = (lo + hi) / 2
            r = float(np.sqrt(max(radius * radius - (z - c) ** 2, 0.0)))
            ring = _ring_at(middle, r, z)
        elif kind == "cylinder":
            ring = _ring_at(middle, radius, z)
        elif kind == "cone":
            ring = _ring_at(middle, radius * (hi - z) / max(hi - lo, 1e-9), z)
        else:
            cuts = []
            for face in faces:
                nxt = np.roll(face, -1, axis=0)
                for p, q in zip(face, nxt, strict=True):
                    if (p[2] - z) * (q[2] - z) < 0:
                        t = (z - p[2]) / (q[2] - p[2])
                        cuts.append(p + (q - p) * t)
                    elif abs(p[2] - z) < 1e-12:
                        cuts.append(p)
            if len(cuts) < 3:
                continue
            hull = _hull2d(np.array(cuts)[:, :2])
            if len(hull) < 3:
                continue
            ring = np.column_stack([hull, np.full(len(hull), z)])
        loop = _loop(ring, color=color)
        loop.set_z_index(st.Z.OVER)
        group.add(loop)
        group.heights.append(float(z))
    return group


class WireBox(m.VGroup):
    """The twelve edges of an axis-aligned box (`wire_box`): bottom four, top four, then the
    four uprights, each a styled line (dashed by default).

    Attributes:
        lo, hi: The box's lowest and highest corners.
        corners: Its eight corners, bottom four then top four, counterclockwise from (lo x,
            lo y) seen from above.
    """

    lo: np.ndarray
    hi: np.ndarray
    corners: np.ndarray

    _FACES = {"bottom": (0, 1, 2, 3), "top": (4, 5, 6, 7), "south": (0, 1, 5, 4),
              "east": (1, 2, 6, 5), "north": (2, 3, 7, 6), "west": (3, 0, 4, 7)}

    def face(self, which: str = "top", *, color: Any = None, px: float = 2.0) -> m.VMobject:
        """One face's outline as a new solid path (not a member), to redraw it: s18.013's top
        face "redrawn in `EDGE`: a square".

        Args:
            which: "top", "bottom", "north", "south", "east", or "west".
            color: Its color; None is `EDGE`.
            px: Its width in master pixels.

        Returns:
            A styled closed path.
        """
        st = _st()
        if which not in self._FACES:
            raise ValueError(f"a box's face is one of {sorted(self._FACES)}, not {which!r}")
        ring = [self.corners[i] for i in self._FACES[which]]
        path = st.polyline([*ring, ring[0]], px=px, color=st.EDGE if color is None else color)
        path.set_z_index(st.Z.OVER)
        return path

    def restroke(self, shot: Shot | None = None) -> Self:
        """Reset every edge's width (and dashes) for a shot."""
        for edge in self.submobjects:
            edge.restroke(shot)
        return self


def wire_box(a: np.ndarray, b: np.ndarray, *, dashed: bool = True, color: Any = None,
             px: float = 1.5) -> m.VGroup:
    """The twelve edges of the axis-aligned box with opposite corners `a` and `b`, as paths
    (script/s19.md LR5): an imagined Spaceland house or block of earth (s19.053c), a reported
    cube (s19.082), an X-rayed room (s19.094), s18.013's Cube of side 0.707. Dashed 6 px on,
    6 off by default (bible § 1.4's hypothetical style), `STONE` 1.5 px.

    Args:
        a: One corner.
        b: The opposite corner.
        dashed: Dashed (the default) or solid lines.
        color: Their color; None is `STONE`.
        px: Their width in master pixels.

    Returns:
        A `WireBox` (styled, with `restroke`; `.corners`, `face(which)`).
    """
    st = _st()
    color = st.STONE if color is None else color
    pa, pb = _point(a), _point(b)
    lo, hi = np.minimum(pa, pb), np.maximum(pa, pb)
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    corners = np.array([[x, y, z0] for x, y in ring] + [[x, y, z1] for x, y in ring])
    pairs = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
             (0, 4), (1, 5), (2, 6), (3, 7)]
    box = WireBox()
    box.lo, box.hi, box.corners = lo, hi, corners
    for i, j in pairs:
        p, q = corners[i], corners[j]
        edge = (st.dashed(p, q, px=px, color=color) if dashed
                else st.polyline([p, q], px=px, color=color))
        edge.set_z_index(st.Z.OVER)
        box.add(edge)
    return box


# ── the parade of solids ───────────────────────────────────────────────────────────────
class Solids(m.Group):
    """The parade of § 19 on a ring: cylinder, cone, square pyramid, triangular prism, cube,
    dodecahedron, and sphere, each resting on the ring's plane.

    Attributes:
        names: The solids' names, in ring order.
        center: The ring's center.
    """

    names: list[str]
    center: np.ndarray

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, str):
            return self.submobjects[self.names.index(key)]
        return super().__getitem__(key)


    def parade(self, duration: float, *, turns: float = 0.25) -> m.Animation:
        """The ring turns about its center by `turns` of a full turn over `duration`, the
        solids keeping their own orientation in the world as a parade does. A pure tween.

        Args:
            duration: Seconds.
            turns: Full turns of the ring.

        Returns:
            The animation.
        """
        angle = 2 * np.pi * turns
        moves = []
        for solid in self.submobjects:
            here = solid.get_center()
            rel = here - self.center
            c, s = np.cos(angle), np.sin(angle)
            there = self.center + np.array([c * rel[0] - s * rel[1], s * rel[0] + c * rel[1],
                                            rel[2]])
            moves.append(solid.animate(path_arc=angle, path_arc_axis=OUT).move_to(there))
        return m.AnimationGroup(*moves, run_time=duration, rate_func=m.linear)


_SOLID_NAMES = ("cylinder", "cone", "square pyramid", "triangular prism", "cube",
                "dodecahedron", "sphere")


def _faces(polys: Iterable[Sequence[np.ndarray]], color: m.ManimColor) -> m.VGroup:
    """Opaque lit faces of a convex polyhedron, one planar path each, every face wound
    counterclockwise seen from outside (a face's winding sets the normal it is lit by). No
    `Polyhedron`: its updater would make every play run frame by frame."""
    polys = [[np.asarray(p, dtype=float) for p in poly] for poly in polys]
    middle = np.mean([p for poly in polys for p in poly], axis=0)
    group = m.VGroup()
    for poly in polys:
        ring = np.array(poly)
        normal = np.cross(ring[1] - ring[0], ring[2] - ring[1])
        if normal @ (ring.mean(axis=0) - middle) < 0:
            ring = ring[::-1]
        face = m.Polygon(*ring, stroke_width=0, fill_color=color, fill_opacity=1.0)
        group.add(face)
    return group


def _dodecahedron(edge: float) -> list[list[np.ndarray]]:
    """The 12 pentagonal faces of a regular dodecahedron of edge `edge`, centered at 0, turned
    to rest on a face (its top face level too), so its plan is a decagon round the top
    pentagon and its sections pentagons and decagons (script/s19.md S19B, LR4)."""
    phi = (1 + np.sqrt(5)) / 2
    pts = [np.array(p, dtype=float) for p in itertools.product((-1, 1), repeat=3)]
    for a, b in itertools.product((-1, 1), repeat=2):
        pts += [np.array([0, a / phi, b * phi]), np.array([a / phi, b * phi, 0]),
                np.array([b * phi, 0, a / phi])]
    pts_arr = np.array(pts) * (edge / (2 / phi))
    # a face's normal is (1, 0, φ) (the faces point to an icosahedron's vertices): turn it onto
    # +z (Rodrigues), so that face is the top and its opposite the one the solid rests on
    n = np.array([1.0, 0.0, phi]) / np.sqrt(1.0 + phi * phi)
    k = np.cross(n, OUT)
    sin, cos = float(np.linalg.norm(k)), float(n @ OUT)
    kx = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]]) / sin
    turn = np.eye(3) + sin * kx + (1.0 - cos) * (kx @ kx)
    pts_arr = pts_arr @ turn.T
    d = np.linalg.norm(pts_arr[:, None] - pts_arr[None], axis=2)
    near = np.isclose(d, edge, rtol=1e-6)
    faces: list[list[np.ndarray]] = []
    seen: set[frozenset[int]] = set()
    for i in range(len(pts_arr)):
        for j in np.nonzero(near[i])[0]:
            for k in np.nonzero(near[j])[0]:
                if k == i:
                    continue
                normal = np.cross(pts_arr[j] - pts_arr[i], pts_arr[k] - pts_arr[j])
                if np.linalg.norm(normal) < 1e-9:
                    continue
                normal /= np.linalg.norm(normal)
                plane = np.abs((pts_arr - pts_arr[i]) @ normal) < 1e-6
                idx = np.nonzero(plane)[0]
                if len(idx) != 5:
                    continue
                key = frozenset(int(x) for x in idx)
                if key in seen:
                    continue
                seen.add(key)
                ring = pts_arr[idx]
                mid = ring.mean(axis=0)
                u = ring[0] - mid
                u /= np.linalg.norm(u)
                w = np.cross(normal, u)
                order = np.argsort(np.arctan2((ring - mid) @ w, (ring - mid) @ u))
                faces.append([ring[o] for o in order])
    return faces


def solids(*, center: np.ndarray | None = None, radius: float = 3.0) -> m.Group:
    """The parade of solids of § 19 (bible § 11.10): a cylinder, a cone, a square pyramid, a
    triangular prism, a cube, a dodecahedron, and a sphere, each about 1.1 u across, set evenly
    on a ring of `radius` around `center` (the cylinder at the north), resting on the ring's
    plane: the prism on a triangle and the dodecahedron on a face, so that seen from directly
    above their plans are a circle, a circle, a square, a triangle, a square, a decagon round
    its top pentagon, and a circle (script/s19.md S19B). Opaque, lit, in the four
    `SPACE["ceramic"]` glazes, roughness 0.5.

    Args:
        center: The ring's center; None is the origin (the solids stand on the sheet).
        radius: The ring's radius in u.

    Returns:
        A `Solids` group (index it by name, or turn the ring with `parade`).
    """
    st = _st()
    c = _point(center)
    glazes = list(st.SPACE["ceramic"])
    material = m.Material(roughness=_CERAMIC_ROUGHNESS)
    made: list[m.Mobject] = []
    for i, name in enumerate(_SOLID_NAMES):
        color = m.ManimColor(glazes[i % len(glazes)])
        made.append(_solid(name, color))
    ring = Solids()
    ring.names, ring.center = list(_SOLID_NAMES), c
    for i, (name, solid) in enumerate(zip(_SOLID_NAMES, made, strict=True)):
        solid.set_material(material)
        angle = np.pi / 2 - 2 * np.pi * i / len(made)
        foot = c + radius * np.array([np.cos(angle), np.sin(angle), 0.0])
        bottom = min(p[2] for leaf in solid.family_members_with_points() for p in leaf.points)
        middle = solid.get_center()
        solid.shift(foot - np.array([middle[0], middle[1], bottom]))
        solid.name = name
        ring.add(solid)
    return ring


def _solid(name: str, color: m.ManimColor) -> m.Mobject:
    """One solid of the parade, centered at the origin, about 1.1 u across."""
    if name == "cylinder":
        body = m.Cylinder(radius=0.45, height=1.1, resolution=(8, 48), checkerboard_colors=False,
                          stroke_width=0)
        body.set_fill(color, opacity=1.0)
        for disc in body.submobjects:
            disc.set_stroke(width=0)
        return body
    if name == "cone":
        body = m.Cone(base_radius=0.55, height=1.15, direction=OUT, show_base=True,
                      resolution=(8, 48), checkerboard_colors=False, stroke_width=0)
        body.set_fill(color, opacity=1.0)
        for part in body.submobjects:
            part.set_stroke(width=0)
        return body
    if name == "sphere":
        ball = m.Sphere(radius=0.55, resolution=(48, 24), checkerboard_colors=False,
                        stroke_width=0)
        return ball.set_fill(color, opacity=1.0)
    if name == "cube":
        return m.Cube(side_length=0.95, fill_color=color, fill_opacity=1.0, stroke_width=0)
    if name == "square pyramid":
        s, h = 0.55, 1.05
        base = [np.array([x, y, 0.0]) for x, y in ((-s, -s), (s, -s), (s, s), (-s, s))]
        apex = np.array([0.0, 0.0, h])
        sides = [[base[i], base[(i + 1) % 4], apex] for i in range(4)]
        return _faces([base[::-1], *sides], color)
    if name == "triangular prism":  # standing on a triangle: its plan and sections are one
        r, height = 0.55, 1.1
        tri = [np.array([r * np.cos(a), r * np.sin(a), 0.0])
               for a in (np.pi / 2, np.pi / 2 + 2 * np.pi / 3, np.pi / 2 + 4 * np.pi / 3)]
        bottom = tri
        top = [p + np.array([0.0, 0.0, height]) for p in tri]
        sides = [[bottom[i], bottom[(i + 1) % 3], top[(i + 1) % 3], top[i]] for i in range(3)]
        return _faces([bottom[::-1], top, *sides], color)
    if name == "dodecahedron":
        return _faces(_dodecahedron(0.42), color)
    raise ValueError(f"unknown solid {name!r}")


# ── Appendix C ruling 6: no translucent meshes in 3D ───────────────────────────────────
class TranslucentMeshError(ValueError):
    """A 3D scene holds a mesh that is not opaque: on this machine's Vulkan it is not drawn
    at all (docs/api/three_d.md § 0.1). Make it opaque, or build the see-through thing from
    paths (a filled `Polygon` or `Rectangle` at low opacity, wide translucent strokes)."""


def translucent_meshes(mobjects: Iterable[m.Mobject]) -> list[m.Mobject]:
    """The meshes among mobjects and their families whose fill or picture is not opaque.

    Args:
        mobjects: Mobjects to search (families included).

    Returns:
        The see-through meshes (`Surface`, `Sphere`, `MeshMobject`, `ImageMobject`), in order.
    """
    found: list[m.Mobject] = []
    seen: set[int] = set()
    for root in mobjects:
        for mob in root.get_family():
            if id(mob) in seen or not isinstance(mob, m.MeshMobject):
                continue
            seen.add(id(mob))
            if not mob.has_points():
                continue
            fill = np.asarray(mob.paint.fill, dtype=float)
            texture = mob.paint.texture
            see_through = bool(fill.size and (fill[:, 3] < 1.0 - 1e-6).any())
            if isinstance(texture, np.ndarray) and texture.ndim == 3 and texture.shape[2] == 4:
                see_through = see_through or bool((texture[..., 3] < 255).any())
            if see_through:
                found.append(mob)
    return found


def check_opaque(scene: m.Scene) -> None:
    """Raise if a 3D scene holds a translucent mesh (Appendix C ruling 6). Pinned mobjects are
    exempt (pinned images with alpha draw); 2D scenes are not checked. Call it at the end of a
    3D scene's `construct` (`TiltScene` and `SpaceScene` should).

    Args:
        scene: The scene.

    Raises:
        TranslucentMeshError: Naming each see-through mesh.
    """
    if not getattr(scene, "three_d", False):
        return
    pinned = {id(x) for x in scene.camera.fixed_in_frame_mobjects}
    bad = [mob for mob in translucent_meshes(scene.mobjects) if id(mob) not in pinned]
    if bad:
        names = ", ".join(f"{type(b).__name__}" + (f" {b.name!r}" if b.name else "")
                          for b in bad)
        raise TranslucentMeshError(
            f"{type(scene).__name__} holds see-through meshes, which Vulkan does not draw "
            f"in 3D: {names}. Keep meshes opaque; build translucency from paths.")


def guard(scene: m.Scene) -> Callable[[], None]:
    """Watch a 3D scene's plays for translucent meshes (Appendix C ruling 6): after every
    play, `check_opaque`; before it, refuse a fade of a mesh (`FadeIn`, `FadeOut`,
    `FadeTransform`), which would hide the mesh for the whole fade. Wraps the scene's `play`.

    Args:
        scene: The scene, in `setup`.

    Returns:
        A function that removes the guard.
    """
    original = scene.play
    fades = tuple(getattr(m, n) for n in ("FadeIn", "FadeOut", "FadeTransform") if hasattr(m, n))

    def meshes_in(anim: m.Animation) -> list[m.Mobject]:
        from manimgx.animation.timeline import walk

        found: list[m.Mobject] = []
        for node, _, _ in walk(anim, np.zeros(1)):
            if isinstance(node, fades):
                for mob in getattr(node, "mobjects", None) or [getattr(node, "mobject", None)]:
                    if mob is not None:
                        found += [x for x in mob.get_family() if isinstance(x, m.MeshMobject)
                                  and x.has_points()]
        return found

    def play(*animations: m.Animation, **options: Any) -> None:
        if getattr(scene, "three_d", False):
            pinned = {id(x) for x in scene.camera.fixed_in_frame_mobjects}
            for anim in animations:
                bad = [x for x in meshes_in(anim) if id(x) not in pinned]
                if bad:
                    raise TranslucentMeshError(
                        f"a fade of {type(bad[0]).__name__} in a 3D scene: a mesh is not drawn "
                        "while it is see-through. Bring it in opaque, from outside the frame "
                        "or from below the plane (bible § 6.2).")
        original(*animations, **options)
        check_opaque(scene)

    scene.play = play  # type: ignore[method-assign]

    def remove() -> None:
        scene.play = original  # type: ignore[method-assign]

    return remove
