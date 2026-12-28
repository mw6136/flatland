"""The film's look as data: palette, stroke widths by shot, the glow, z-order, and text.

Everything here follows bible § 1 (the look), § 7 (typography), and § 11.2 (the contract).
Widths are given in pixels of the 1920 × 1080 master and turned into ManimGX stroke widths for
the current shot (`Shot.sw`), so a line keeps its width on screen whatever the frame width.
The only module state is the current shot (`shot()` / `set_shot()`), which the scene keeps in
sync with its camera.

Deviations from bible § 11.2, with their reasons:

- `text_lines` sets all its rows in one Typst call with each row labeled, then splits the
  glyphs by label, so baselines sit exactly `leading` font sizes apart (separate calls center
  each row's own ink box, which puts baselines unevenly). Its rows are `VGroup`s of glyphs.
- `text` escapes a few more characters than the contract lists, because Typst markup would
  otherwise eat them: `~` (a non-breaking space), and at a line's start `=`, `-`, `+`, `/`, and
  `1.` (a heading, list, or enumeration marker). `--` stays as typed (Typst sets an en dash).
- `WOMAN_GLOW` and `WOMAN_GLOW_LITE` hold the Woman's own glow (bible § 2.3), which the
  contract leaves to `figures`; `glow_bands` spreads any list of bands over the fewest leaves
  (Appendix C, ruling 2).
- `LIFT` is #151311, the center of the lift as bible § 1.5's formula draws it (GROUND + 8 ·
  (1.00, 0.92, 0.78) = (21, 19, 17)); the first palette table said #15130F.
- Additions: `escape`, `styled`, and `preamble` (the markup helpers `text` uses, public so that
  `cards` can set printed lines that mix faces), and `Run` with `rich`, one line of mixed runs.
- Library pass 2: `HARD`, the step rate function of a cut on a word (script/s14.md LR16);
  `escape` sets a straight apostrophe between two letters or digits as the book's ’
  (docs/library_requests.md #73: the scripts type "the Square's view", the line files ’).
  Typst's smart quotes already turned such an apostrophe into ’, and still curl the others
  (an opening ' becomes ‘); the explicit rule makes the commonest case independent of them.
  The superscripts ² and ³ ("3² = 9", "3³") are New Computer Modern's own glyphs
  (*measured*: the same outlines with Typst's font fallback off, set smaller and raised),
  so `text` sets them as typed (#72).
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass

import manimgx as m
import numpy as np
from manimgx.mobjects.shapes import dash_pattern

# ── palette (bible § 1.1) ───────────────────────────────────────────────────────────────


def _c(hex_code: str) -> m.ManimColor:
    return m.ManimColor(hex_code)


GROUND = _c("#0D0C0B")
"""The plane, in every Flatland shot."""
LIFT = _c("#151311")
"""The center of the ground's faint radial lift (bible § 1.5: GROUND + 8 · (1.00, 0.92, 0.78))."""
EDGE = _c("#F2E8D5")
"""People's edges and glow; titles."""
EYE = _c("#FFFFFF")
"""Eye marks; a Woman's lustrous front point."""
STONE = _c("#8A8479")
"""Inanimate lines, diagrams, sight lines, labels, rules."""
GOLD = _c("#F3C969")
"""The Square's glow, the whole film."""
PEARL = _c("#C9D8E8")
"""The Sphere's glow while he is a section in the plane."""
FOG = _c("#8A8479")
"""The fog wash in plan views (opacity 0.06 to 0.12)."""
LINE_VOID = _c("#050404")
"""Lineland's background."""
POINT_VOID = _c("#000000")
"""Pointland's background."""
SPACE_VOID = _c("#06080D")
"""Spaceland's background."""

JEWELS: dict[str, m.ManimColor] = {
    "vermilion": _c("#E34234"),
    "cobalt": _c("#3A6FD8"),
    "emerald": _c("#2EAF6F"),
    "gold": _c("#E0A526"),
    "violet": _c("#8A55D6"),
    "crimson": _c("#C41E4A"),
}
"""The color interlude's jewel tones (brief § 6)."""

ABBOTT: dict[str, m.ManimColor] = {
    "orange": _c("#F08A24"),
    "purple": _c("#8E44AD"),
    "somber_black": _c("#2E2924"),
    "red": _c("#D7263D"),
    "white": _c("#F4F1EA"),
    "blue": _c("#2F5DBE"),
    "mauve": _c("#C38FD6"),
    "ultramarine": _c("#3F48CC"),
    "gamboge": _c("#E4A112"),
    "burnt_umber": _c("#8A3324"),
    "vermilion": _c("#E34234"),
}
"""The colors § 8 names for the classes: Isosceles, militia, artillery and guns."""

BILL: dict[str, m.ManimColor] = {"red": _c("#D7263D"), "green": _c("#2E9E4F")}
"""The Universal Color Bill's two colors (§ 9)."""

SPACE: dict[str, object] = {
    "key": _c("#FFE2B8"),
    "fill": _c("#9DB8FF"),
    "ambient": _c("#3A4256"),
    "pearl": _c("#ECE6DC"),
    "card": _c("#E8DCC4"),
    "tesseract": _c("#9FE3F0"),
    "ceramic": (_c("#D9CBB3"), _c("#C9D6D9"), _c("#D8C4C4"), _c("#C8D3BE")),
}
"""Spaceland's lights and materials (bible § 1.1, § 6.2)."""

# ── shots (bible § 8.1) ─────────────────────────────────────────────────────────────────

CITY, TOWN, STREET, HOUSE, ROOM, CLOSE, DETAIL, LINE, POINT = (
    1200.0,
    160.0,
    30.0,
    22.0,
    14.222,
    4.8,
    1.6,
    6.4,
    4.0,
)


@dataclass(frozen=True)
class Level:
    """One row of bible § 1.2: the stroke widths (px on the master) at one scale level.

    Attributes:
        name: The level's name ("city" to "detail").
        width: The frame width it stands for, in units.
        edge: People's edge (regular figures, Priests).
        iso: An Isosceles' edge.
        woman: A Woman's line.
        wall: Outer walls of buildings.
        roof: Roof sides (the two northern sides).
        partition: Interior partitions and door jambs; 0 where not drawn.
        glow_scale: Multiplies glow widths; 0 means no glow.
        lite: The glow uses `GLOW_LITE`.
        eyes: Eyes are drawn.
    """

    name: str
    width: float
    edge: float
    iso: float
    woman: float
    wall: float
    roof: float
    partition: float
    glow_scale: float
    lite: bool
    eyes: bool


LEVELS: tuple[Level, ...] = (
    Level("city", CITY, 1.0, 1.0, 1.0, 0.8, 1.0, 0.0, 0.0, True, False),
    Level("town", TOWN, 1.6, 1.4, 1.6, 1.2, 1.8, 1.0, 0.5, True, False),
    Level("street", STREET, 3.0, 2.2, 3.0, 2.0, 3.5, 1.5, 1.0, False, True),
    Level("house", HOUSE, 3.0, 2.2, 3.0, 2.0, 3.5, 1.5, 1.0, False, True),
    Level("room", ROOM, 3.0, 2.2, 3.0, 2.0, 3.5, 1.5, 1.0, False, True),
    Level("close", CLOSE, 3.5, 2.6, 3.5, 2.4, 4.0, 1.8, 1.2, False, True),
    Level("detail", DETAIL, 4.0, 3.0, 4.0, 2.8, 4.5, 2.0, 1.5, False, True),
)
"""The scale levels of bible § 1.2, widest first."""


@dataclass(frozen=True)
class Shot:
    """A frame width and the conversions that keep sizes constant on screen.

    Attributes:
        width: The frame's width in units.
    """

    width: float

    @property
    def height(self) -> float:
        """The frame's height in units (16:9)."""
        return self.width * 9.0 / 16.0

    @property
    def upx(self) -> float:
        """Units per pixel of the 1080-line master."""
        return self.height / 1080.0

    def sw(self, px: float) -> float:
        """The ManimGX stroke width that draws `px` master pixels wide in this shot."""
        return px * self.height / 10.8

    def fs(self, size: float) -> float:
        """The Typst font size for `size` on an 8-unit frame, scaled to this shot."""
        return size * self.height / 8.0

    def u(self, px: float) -> float:
        """A length of `px` master pixels, in units."""
        return px * self.upx

    @property
    def level(self) -> Level:
        """The `LEVELS` row nearest this width by |log(width / row.width)|."""
        return min(LEVELS, key=lambda row: abs(math.log(self.width / row.width)))


_SHOT = Shot(ROOM)


def shot() -> Shot:
    """The current shot; `Shot(ROOM)` until a scene sets it."""
    return _SHOT


def set_shot(width: float) -> Shot:
    """Set the current shot's frame width (the scene calls it at every cut and zoom).

    Args:
        width: The frame width in units.

    Returns:
        The new current shot.
    """
    global _SHOT
    if not width > 0:
        raise ValueError(f"a shot needs a positive width, not {width}")
    _SHOT = Shot(float(width))
    return _SHOT


# ── the luminous edge (bible § 1.3) ─────────────────────────────────────────────────────

GLOW = ((21, 0.05), (15, 0.08), (11, 0.085), (8, 0.08), (5, 0.08))
"""The five glow bands (px, opacity), outermost first."""
GLOW_LITE = ((14, 0.06), (6, 0.12))
"""The two bands of background figures in shots with updaters, and of every figure at TOWN."""
GLOW_GAINS = {"people": (1.0, 1.0), "gold": (1.0, 1.4), "pearl": (1.25, 1.2), "iso": (0.7, 1.0)}
"""Width and opacity gains of the glow variants."""
GLOW_COLORS: dict[str, m.ManimColor] = {"people": EDGE, "gold": GOLD, "pearl": PEARL, "iso": EDGE}
"""The glow color of each variant."""
WOMAN_GLOW = ((18, 0.05), (10, 0.09), (5, 0.16))
"""A Woman's three glow bands (bible § 2.3), each fading toward her back as t²."""
WOMAN_GLOW_LITE = ((14, 0.06), (6, 0.14))
"""A lite Woman's two glow bands (the film's choice, after `GLOW_LITE`)."""


def glow_layers(
    kind: str = "people", *, lite: bool = False, shot: Shot | None = None
) -> list[tuple[float, float]]:
    """The glow of one variant at a shot: (stroke width, opacity) pairs, outermost first.

    Args:
        kind: "people", "gold", "pearl", or "iso" (bible § 1.3).
        lite: Use the two lite bands whatever the level.
        shot: The shot; the current one if None.

    Returns:
        The bands, scaled for the shot's level; [] at CITY, which has no glow.
    """
    s = _SHOT if shot is None else shot
    level = s.level
    if level.glow_scale <= 0:
        return []
    width_gain, opacity_gain = GLOW_GAINS[kind]
    base = GLOW_LITE if (lite or level.lite) else GLOW
    return [
        (s.sw(px * width_gain * level.glow_scale), min(1.0, a * opacity_gain)) for px, a in base
    ]


def glow_bands(
    bands: Sequence[tuple[float, float]], leaves: int
) -> tuple[tuple[float, float], list[tuple[tuple[float, float], tuple[float, float]]]]:
    """Spread glow bands over the fewest leaves (Appendix C, ruling 2).

    A VMobject draws its background stroke, then its fill, then its stroke, so the body's
    background stroke carries the innermost band (under its own faint fill, exactly as a copy
    behind it would be), and each aura copy carries two bands: its background stroke the outer
    one, its stroke the inner one. Drawn aura by aura and then the body, the bands come out in
    the order of six stacked copies, and the picture is the same to within a level (measured).

    Args:
        bands: (width, opacity) pairs, outermost first.
        leaves: How many aura leaves there are.

    Returns:
        The body's background band, and for each aura leaf its (background, stroke) bands;
        unused bands are (0, 0).
    """
    none = (0.0, 0.0)
    if not bands:
        return none, [(none, none)] * leaves
    *outer, inner = list(bands)
    pairs: list[tuple[tuple[float, float], tuple[float, float]]] = []
    for k in range(leaves):
        back = outer[2 * k] if 2 * k < len(outer) else none
        front = outer[2 * k + 1] if 2 * k + 1 < len(outer) else none
        pairs.append((back, front))
    if len(outer) > 2 * leaves:
        raise ValueError(f"{len(bands)} bands need {math.ceil(len(outer) / 2)} aura leaves")
    return inner, pairs


# ── z-order (bible § 1.6) ───────────────────────────────────────────────────────────────


class Z:
    """The z-index of each layer."""

    GROUND = -100
    MAP = -30
    INANIMATE = -20
    RAIN = -15
    UNDER = -10
    FIGURE = 0
    HERO = 2
    OVER = 5
    FOG = 8
    STRIP_BACK = 20
    STRIP = 21
    HUD = 22
    DAGGER = 23
    CARD = 30


# ── rate functions ──────────────────────────────────────────────────────────────────────


def HARD(t: float) -> float:  # noqa: N802 - the name the scripts use (script/s14.md LR16)
    """A step rate function: nothing at 0, everything after it. A tween with it changes on
    the first frame of its window that lies after the window's start, however long a cue
    stretches the window: a hard cut on a word (`FlatMixin.cut_now`, script/s14.md LR16).

    Args:
        t: The progress, 0 to 1.

    Returns:
        0.0 at t ≤ 0, else 1.0.
    """
    return 1.0 if t > 0 else 0.0


# ── text (bible § 7) ────────────────────────────────────────────────────────────────────

FONT = "New Computer Modern"
LEADING = 1.35
"""Baseline to baseline, in font sizes, for text of several lines."""
_ESCAPE = re.compile(r"([#*_$\[\]<>@\\`~])")
_LINE_START = re.compile(r"(?m)^(\s*)([=+/-]|\d+(?=[.)]))")
_APOSTROPHE = re.compile(r"(?<=[^\W_])'(?=[^\W_])")
APOSTROPHE = "\u2019"
"""The book's apostrophe, ’ (a straight one between letters is set as this)."""


def escape(s: str) -> str:
    """Typst markup for literal text: special characters escaped, line breaks kept, and a
    straight apostrophe between two letters or digits set as ’ (the book's)."""
    out = _APOSTROPHE.sub(APOSTROPHE, s)
    out = _ESCAPE.sub(r"\\\1", out)

    def start(match: re.Match[str]) -> str:
        lead, mark = match.group(1), match.group(2)
        return lead + (mark + "\\" if mark[0].isdigit() else "\\" + mark)

    out = _LINE_START.sub(start, out)
    return out.replace("\r\n", "\n").replace("\n", "\\\n")


def _floor(s: str, smallcaps: bool) -> float:
    """The smallest size allowed for a string (bible § 7.2): 36 with lowercase letters, 30
    for capitals and small caps."""
    return 30.0 if smallcaps or not any(ch.islower() for ch in s) else 36.0


def preamble(leading: float = LEADING) -> str:
    """The Typst preamble of every text: the film's font, its edges, the leading."""
    return (
        f'#set text(font: "{FONT}", top-edge: 1em, bottom-edge: 0em)\n'
        f"#set par(leading: {max(0.0, leading - 1.0):.4f}em)\n"
    )


def styled(markup: str, italic: bool = False, smallcaps: bool = False,
           tracking: float = 0.0) -> str:
    """Markup (already escaped) wrapped in the faces asked for: small caps, italic, tracking."""
    if smallcaps:
        markup = f"#smallcaps[{markup}]"
    args = []
    if italic:
        args.append('style: "italic"')
    if tracking:
        args.append(f"tracking: {tracking:.4f}em")
    if args:
        markup = f"#text({', '.join(args)})[{markup}]"
    return markup


_escape, _preamble, _styled = escape, preamble, styled  # the names the builders used


@dataclass(frozen=True)
class Run:
    """A run of one face in a printed line, for `rich`."""

    text: str
    italic: bool = False
    smallcaps: bool = False
    tracking: float = 0.0
    bold: bool = False


def rich(runs: Sequence[Run | str], size: float = 36, *, color: m.ManimColor = STONE,
         opacity: float = 1.0, shot: Shot | None = None) -> m.Typst:
    """One line that mixes faces (roman, italic, small caps, bold), set like `text`.

    Args:
        runs: The runs in order; a plain string is a roman run.
        size: The Typst size on an 8-unit frame (bible § 7.2).
        color: Fill color.
        opacity: Fill opacity.
        shot: The shot to size for; the current one if None.

    Returns:
        The typeset line, centered on the origin.

    Raises:
        ValueError: If `size` is under bible § 7.2's floor for any run.
    """
    pieces = []
    for run in runs:
        r = Run(run) if isinstance(run, str) else run
        floor = _floor(r.text, r.smallcaps)
        if r.text.strip() and size < floor:
            raise ValueError(f"text size {size} is under the floor of {floor:g} for {r.text!r}")
        piece = styled(escape(r.text), r.italic, r.smallcaps, r.tracking)
        pieces.append(f'#text(weight: "bold")[{piece}]' if r.bold else piece)
    s_ = _SHOT if shot is None else shot
    return m.Typst("".join(pieces), font_size=s_.fs(size), typst_preamble=preamble(),
                   fill_color=color, fill_opacity=opacity, stroke_width=0)


def text(
    s: str,
    size: float = 36,
    *,
    italic: bool = False,
    smallcaps: bool = False,
    tracking: float = 0.0,
    color: m.ManimColor = STONE,
    opacity: float = 1.0,
    shot: Shot | None = None,
) -> m.Typst:
    """Set a string in New Computer Modern, sized for the shot (bible § 7).

    Typst markup in the string is escaped, so it prints literally; `\\n` breaks the line.

    Args:
        s: The text.
        size: The Typst size on an 8-unit frame (bible § 7.2).
        italic: Italic face.
        smallcaps: True small caps.
        tracking: Letter-spacing in ems.
        color: Fill color.
        opacity: Fill opacity.
        shot: The shot to size for; the current one if None.

    Returns:
        The typeset text, centered on the origin.

    Raises:
        ValueError: If `size` is under the floor of bible § 7.2 (36 for text with lowercase
            letters, 30 for capitals and small caps).
    """
    floor = _floor(s, smallcaps)
    if size < floor:
        raise ValueError(f"text size {size} is under the floor of {floor:g} for {s!r}")
    s_ = _SHOT if shot is None else shot
    markup = _styled(_escape(s), italic, smallcaps, tracking)
    return m.Typst(
        markup,
        font_size=s_.fs(size),
        typst_preamble=_preamble(),
        fill_color=color,
        fill_opacity=opacity,
        stroke_width=0,
    )


def text_lines(
    rows: Sequence[str],
    size: float = 36,
    *,
    align: str = "center",
    leading: float = LEADING,
    **text_kw: object,
) -> m.VGroup:
    """Several lines of text with baselines `leading` font sizes apart.

    All rows are set in one Typst call, each labeled, so the baselines are exact; each row of
    the result is a `VGroup` of its glyphs (an empty row is an empty group).

    Args:
        rows: The lines, top first.
        size: The Typst size on an 8-unit frame.
        align: "left", "center", or "right".
        leading: Baseline to baseline, in font sizes.
        **text_kw: `italic`, `smallcaps`, `tracking`, `color`, `opacity`, `shot` as for `text`.

    Returns:
        A `VGroup` of rows, centered on the origin.
    """
    if align not in ("left", "center", "right"):
        raise ValueError(f"align must be left, center or right, not {align!r}")
    italic = bool(text_kw.pop("italic", False))
    smallcaps = bool(text_kw.pop("smallcaps", False))
    tracking = float(text_kw.pop("tracking", 0.0))  # type: ignore[arg-type]
    color = text_kw.pop("color", STONE)
    opacity = float(text_kw.pop("opacity", 1.0))  # type: ignore[arg-type]
    s_ = text_kw.pop("shot", None) or _SHOT
    if text_kw:
        raise TypeError(f"unknown keywords: {', '.join(text_kw)}")
    for row in rows:
        floor = _floor(row, smallcaps)
        if row.strip() and size < floor:
            raise ValueError(f"text size {size} is under the floor of {floor:g} for {row!r}")
    body = "\\\n".join(
        f"#box[{_styled(_escape(row), italic, smallcaps, tracking)}] <r{k}>"
        for k, row in enumerate(rows)
    )
    typeset = m.Typst(
        body,
        font_size=s_.fs(size),  # type: ignore[union-attr]
        typst_preamble=_preamble(leading) + f"#set align({align})\n",
        fill_color=color,
        fill_opacity=opacity,
        stroke_width=0,
    )
    return m.VGroup(*(m.VGroup(*typeset.select(f"r{k}")) for k in range(len(rows))))


# ── styled paths (bible § 11.1) ─────────────────────────────────────────────────────────


class StyledPath(m.VMobject):
    """A path whose stroke width is given in master pixels and reset for each shot.

    Attributes:
        px: The stroke width in master pixels.
    """

    px: float = 1.5

    def restroke(self, shot: Shot | None = None) -> StyledPath:
        """Reset the stroke width for a shot (bible § 1.2).

        Args:
            shot: The shot; the current one if None.

        Returns:
            Itself.
        """
        s = _SHOT if shot is None else shot
        self.set_stroke(width=s.sw(self.px))
        return self


class StyledDashed(m.DashedLine):
    """A dashed line whose width and dash length are in master pixels, reset for each shot.

    Attributes:
        px: The stroke width in master pixels.
        on: Dash length in master pixels.
        off: Gap length in master pixels.
    """

    px: float = 1.5
    on: float = 6.0
    off: float = 6.0

    def restroke(self, shot: Shot | None = None) -> StyledDashed:
        """Reset the stroke width and the dash pattern for a shot.

        Args:
            shot: The shot; the current one if None.

        Returns:
            Itself.
        """
        s = _SHOT if shot is None else shot
        ratio = self.on / (self.on + self.off)
        self.dash_length = s.u(self.on)
        self.dashed_ratio = ratio
        n = max(2, int(np.ceil(self.get_length() / s.u(self.on + self.off))))
        self.paint = self.paint.but(dash=dash_pattern(n, ratio, 0, False))
        self.set_stroke(width=s.sw(self.px))
        return self


def polyline(
    points: Sequence[np.ndarray],
    *,
    px: float,
    color: m.ManimColor = STONE,
    shot: Shot | None = None,
) -> StyledPath:
    """An open path through points with straight sides, stroked `px` master pixels wide.

    Args:
        points: The corners, in order (3-vectors or 2-vectors).
        px: Stroke width in master pixels.
        color: Stroke color.
        shot: The shot to stroke for; the current one if None.

    Returns:
        A styled path (it has `restroke`).
    """
    pts = [p(*q) if len(q) == 2 else np.asarray(q, dtype=float) for q in points]
    path = StyledPath()
    path.set_points_as_corners(pts)
    path.px = float(px)
    path.set_fill(opacity=0).set_stroke(color, opacity=1.0)
    return path.restroke(shot)


def dashed(
    a: np.ndarray,
    b: np.ndarray,
    *,
    px: float = 1.5,
    color: m.ManimColor = STONE,
    on: float = 6.0,
    off: float = 6.0,
    shot: Shot | None = None,
) -> StyledDashed:
    """A dashed line, `on` pixels drawn and `off` pixels blank (bible § 1.2: 6 on, 6 off).

    Args:
        a: Start.
        b: End.
        px: Stroke width in master pixels.
        color: Stroke color.
        on: Dash length in master pixels.
        off: Gap length in master pixels.
        shot: The shot; the current one if None.

    Returns:
        A styled dashed line (it has `restroke`).
    """
    s = _SHOT if shot is None else shot
    line = StyledDashed(
        np.asarray(a, dtype=float),
        np.asarray(b, dtype=float),
        dash_length=s.u(on),
        dashed_ratio=on / (on + off),
    )
    line.px, line.on, line.off = float(px), float(on), float(off)
    line.set_stroke(color, opacity=1.0)
    return line.restroke(s)


def p(x: float, y: float, z: float = 0.0) -> np.ndarray:
    """A point: the 3-vector (x, y, z) as floats."""
    return np.array([x, y, z], dtype=float)
