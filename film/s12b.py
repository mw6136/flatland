"""The Part II title page (script/s12b_part2_title.md): one part, `S12B` (docs/rulings.md 14).

S12B: two seconds of black for the blank verso (p. 60); the `part_two` phrase begins on black at
T = 2.0 s and the scene keeps its clock. "PART II" and "OTHER WORLDS" fade up as they are read
(the Part I card's layout, one word changed); the epigraph writes itself line by line while,
below it, three small frames open on the phrase's own worlds: a point (T + 6), a line (T + 8), a
plane (T + 10). The line's row slides to and fro along it, the plane's figures drift, the point
is still. The dark fourth frame opens under the phrase's low tone (T + 12) and grows over the
screen until all is black: the world that is coming has no picture yet. In the black, a cut to
the Square's study and bedroom by night, the doors shut; his eye dims almost to nothing, asleep.
The fade to black runs from T + 18, as the phrase ends; the part ends, black, at 21.0 s. S13A
opens on the same room.

Local helpers (docs/library.md § 19): the four frames are emblems in diagram space, built here
from `style.polyline`, `diagram.DashedPath`, and discs at the script's px widths (the library's
`world_thumb` draws other contents). The point is the library's own Monarch, enlarged; the
Linelanders' points glow as soft discs and the Woman's line fades toward her back, as the film
draws them (bible § 6.3, § 6.1, and § 2.3: flat halos read as gray targets).

Draft:  python tools/draft.py S12B
Mix:    python tools/check_mix.py S12B
"""

from __future__ import annotations

import numpy as np
import manimgx as m

from flatland import cards, world
from flatland import diagram as dg
from flatland import figures as fg
from flatland import pointland as pl
from flatland import style as st
from flatland.scene import FlatScene
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180

T = 2.0  # the `part_two` phrase's start in scene time: every clock time below is T + ...

# The card (bible § 7.4) as `cards.part_card(2)` builds it: capitals of "PART II" centered at
# +1.75, "OTHER WORLDS" at +0.60, the epigraph's lines at -0.85 and -1.60 (screen units = world
# units at ROOM about the origin). Moved as a whole so that "OTHER WORLDS" sits at +1.65.
CARD_SHIFT = 1.65 - 0.60

# The four frames: 16:9, 0.3 u apart, their tops 0.87 u below the epigraph's lowest ink.
FRAME_W, FRAME_H = 2.4, 1.35
FRAME_Y = -2.35
FRAME_XS = (-4.05, -1.35, 1.35, 4.05)
Z_FILL, Z_CONTENT, Z_OUTLINE = 1, 2, 3          # frames 1 to 3
Z_DARK = st.Z.CARD + 1                           # the dark fourth swallows everything it grows over

# The Square's house by night (bible § 3.2): the bedroom, the study, and the roof's east slope.
HOUSE = np.array(world.TOWN.place("square_house"), dtype=float)


def H(x: float, y: float) -> np.ndarray:
    """A point of the Square's house in house units (its center (-558, 38) plus (x, y))."""
    return HOUSE + p(x, y)


# ── the emblems ─────────────────────────────────────────────────────────────────────────


def _u(a: float) -> np.ndarray:
    return np.array([np.cos(a), np.sin(a), 0.0])


def _disc(at: np.ndarray, r: float, color: m.ManimColor, opacity: float, z: int) -> m.Circle:
    """A filled disc with no edge (a dot)."""
    d = m.Circle(radius=r).set_fill(color, opacity=opacity).set_stroke(width=0)
    return d.move_to(at).set_z_index(z)


def _soft_dot(at: np.ndarray, core: float, color: m.ManimColor, z: int, *, reach: float,
              peak: float, sigma: float, n: int = 6) -> m.VGroup:
    """A lustrous point: a core over `n` halo discs, outermost first, whose overlap follows
    peak · exp(−(r / sigma)²) out to `reach`, as `pointland.Monarch` builds its halo (bible
    § 6.3 and § 6.1: one flat halo disc reads as a gray target, not as light)."""
    radii = np.linspace(reach, 1.375 * core, n)
    inner = np.append(radii[1:], core)
    target = peak * np.exp(-(((radii + inner) / 2) / sigma) ** 2)
    dot, clear = m.VGroup(), 1.0
    for r, t in zip(radii, target, strict=True):
        a = 1.0 - (1.0 - float(t)) / clear  # each disc adds what the ones outside it lack
        clear *= 1.0 - a
        dot.add(_disc(at, float(r), color, a, z))
    dot.add(_disc(at, core, color, 1.0, z))
    return dot


def _woman_line(back: np.ndarray, front: np.ndarray, px: float, z: int) -> st.StyledPath:
    """A Woman's line, round-capped, its opacity 0.15 at the back rising to 1.0 at the front
    as 0.15 + 0.85 t^1.6 (bible § 2.3): a stroke gradient along her, so she reads as the
    film's Women do and not as a pin."""
    path = st.polyline([back, front], px=px, color=st.EDGE)
    path.cap_style = m.CapStyleType.ROUND
    t = np.linspace(0.0, 1.0, 16)
    path.set_stroke(st.EDGE, opacity=list(0.15 + 0.85 * t ** 1.6))
    d = np.asarray(front, float) - np.asarray(back, float)
    path.set_sheen_direction(d / np.linalg.norm(d))  # the gradient runs from back to front
    return path.set_z_index(z)


def _bar(a: np.ndarray, b: np.ndarray, px: float, color: m.ManimColor, z: int,
         opacity: float = 1.0) -> st.StyledPath:
    """A straight stroke with round caps (a Linelander, the Line)."""
    path = st.polyline([a, b], px=px, color=color)
    path.cap_style = m.CapStyleType.ROUND
    if opacity < 1.0:
        path.set_stroke(opacity=opacity)
    return path.set_z_index(z)


def _polygon(center: np.ndarray, R: float, n: int, heading: float, *, px: float,
             color: m.ManimColor, z: int, opacity: float = 1.0) -> st.StyledPath:
    """A regular n-gon's outline, vertex 0 at `heading`; the path starts and ends mid-side,
    so no seam shows at a corner."""
    vs = [center + R * _u(heading + 2 * np.pi * k / n) for k in range(n)]
    start = (vs[0] + vs[1]) / 2
    path = st.polyline([start, *vs[1:], vs[0], start], px=px, color=color)
    path.joint_type = m.LineJointType.ROUND
    if opacity < 1.0:
        path.set_stroke(opacity=opacity)
    return path.set_z_index(z)


def _frame(center: np.ndarray, fill: m.ManimColor, *, dashed: bool = False,
           z_fill: int = Z_FILL, z_outline: int = Z_OUTLINE) -> tuple[m.Rectangle, m.VMobject]:
    """A frame's ground (its world's color, no edge) and its `STONE` 1.5 px outline, solid or
    dashed 6 px on, 6 px off."""
    ground = m.Rectangle(width=FRAME_W, height=FRAME_H, stroke_width=0)
    ground.set_fill(fill, opacity=1.0).set_stroke(width=0).move_to(center).set_z_index(z_fill)
    hw, hh = FRAME_W / 2, FRAME_H / 2
    corners = [center + p(hw, -hh), center + p(hw, hh), center + p(-hw, hh), center + p(-hw, -hh)]
    if dashed:  # each side its own open subpath, starting and ending with a dash, so all four
        # corners close (one closed subpath leaves its corners wherever its period falls)
        sides = [(np.array([corners[k], corners[(k + 1) % 4]]), False) for k in range(4)]
        outline = dg.DashedPath(sides, px=1.5, color=st.STONE)
    else:
        start = center + p(0.0, -hh)
        outline = st.polyline([start, *corners, start], px=1.5, color=st.STONE)
        outline.joint_type = m.LineJointType.MITER
    return ground, outline.set_z_index(z_outline)


def point_frame(center: np.ndarray) -> m.VGroup:
    """Frame 1, a point: the Monarch of bible § 6.3 enlarged to read, on `POINT_VOID`. It is
    `pointland.Monarch` itself, its core 0.025 u at ROOM (its size is given at POINT width),
    its soft halo through the script's levels (0.325 at 0.06 u, about 0.06 at 0.15 u)."""
    ground, outline = _frame(center, st.POINT_VOID)
    point = pl.Monarch(center, size=0.025 * st.POINT / st.ROOM).restroke(st.Shot(st.ROOM))
    point.set_z_index(Z_CONTENT)
    return m.VGroup(ground, point, outline)


def line_frame(center: np.ndarray) -> tuple[m.VGroup, m.VGroup]:
    """Frame 2, a line, on `LINE_VOID`: the Line (`STONE` at 0.55, 1.2 px) and on it, left to
    right, a point, a segment 0.16, a point, a segment 0.20, the King's 0.30 (4.5 px), a segment
    0.18, a point, a segment 0.15, a point (bible § 6.1 in small), the King at the middle.
    Returns the frame and its row (the Linelanders, which slide together)."""
    ground, outline = _frame(center, st.LINE_VOID)
    the_line = _bar(center + p(-1.1, 0.0), center + p(1.1, 0.0), 1.2, st.STONE, Z_CONTENT,
                    opacity=0.55)
    # edge-to-edge gaps of 0.06 to 0.10 u; a point's extent is its 0.022 u core
    r = 0.022
    items = [("seg", -0.15, 0.15, 4.5)]  # the King
    x = -0.15
    for kind, size, gap in (("seg", 0.20, 0.10), ("pt", 0.0, 0.09), ("seg", 0.16, 0.07),
                            ("pt", 0.0, 0.08)):
        if kind == "seg":
            items.append(("seg", x - gap - size, x - gap, 3.0))
            x = x - gap - size
        else:
            items.append(("pt", x - gap - r, 0.0, 0.0))
            x = x - gap - 2 * r
    x = 0.15
    for kind, size, gap in (("seg", 0.18, 0.09), ("pt", 0.0, 0.08), ("seg", 0.15, 0.10),
                            ("pt", 0.0, 0.08)):
        if kind == "seg":
            items.append(("seg", x + gap, x + gap + size, 3.0))
            x = x + gap + size
        else:
            items.append(("pt", x + gap + r, 0.0, 0.0))
            x = x + gap + 2 * r
    row = m.VGroup()
    for kind, a, b, px in items:
        if kind == "seg":
            row.add(_bar(center + p(a, 0.0), center + p(b, 0.0), px, st.EDGE, Z_CONTENT + 1))
        else:  # the script's 0.05 u halo at 0.15, soft: 0.15 at 0.03 u, gone by 0.06 u
            row.add(_soft_dot(center + p(a, 0.0), r, st.EDGE, Z_CONTENT + 1, reach=0.06,
                              peak=0.40, sigma=0.03))
    return m.VGroup(ground, the_line, row, outline), row


# (place from the frame's center, heading) of the plane's four figures; each drifts 0.06 u on
# its own heading as night falls: the Square north-east, the Triangle toward him, the Pentagon
# east, the Woman north (her north end is her eye)
PLANE_FIGURES = {"square": (p(-0.55, 0.15), 45 * DEG), "triangle": (p(0.45, 0.30), 190 * DEG),
                 "pentagon": (p(0.20, -0.30), -15 * DEG), "woman": (p(-0.30, -0.25), NORTH)}


def plane_frame(center: np.ndarray) -> tuple[m.VGroup, list[tuple[m.VGroup, float]]]:
    """Frame 3, a plane, on `GROUND`: four small figures as `EDGE` polylines at 2 px: the
    Square (R 0.16, a `GOLD` 5 px copy behind it at 0.25), an equilateral Triangle (R 0.14), a
    Pentagon (R 0.15), and a Woman (a 0.30 u line whose north end is an `EYE` dot of 0.02 u,
    fading toward her back as every Woman of the film does). Returns the frame and each
    figure with its heading."""
    ground, outline = _frame(center, st.GROUND)
    figs: list[tuple[m.VGroup, float]] = []
    c, h = PLANE_FIGURES["square"]
    figs.append((m.VGroup(_polygon(center + c, 0.16, 4, h, px=5.0, color=st.GOLD, z=Z_CONTENT,
                                   opacity=0.25),
                          _polygon(center + c, 0.16, 4, h, px=2.0, color=st.EDGE,
                                   z=Z_CONTENT + 1)), h))
    c, h = PLANE_FIGURES["triangle"]
    figs.append((m.VGroup(_polygon(center + c, 0.14, 3, h, px=2.0, color=st.EDGE,
                                   z=Z_CONTENT + 1)), h))
    c, h = PLANE_FIGURES["pentagon"]
    figs.append((m.VGroup(_polygon(center + c, 0.15, 5, h, px=2.0, color=st.EDGE,
                                   z=Z_CONTENT + 1)), h))
    c, h = PLANE_FIGURES["woman"]
    front, back = center + c + 0.15 * _u(h), center + c - 0.15 * _u(h)
    figs.append((m.VGroup(_woman_line(back, front, 2.0, Z_CONTENT + 1),
                          _disc(front, 0.02, st.EYE, 1.0, Z_CONTENT + 2)), h))
    return m.VGroup(ground, *(f for f, _ in figs), outline), figs


def dark_frame(center: np.ndarray) -> m.VGroup:
    """Frame 4, the dark fourth: `POINT_VOID`, its outline dashed, nothing inside; above
    everything, so that as it grows it swallows the screen."""
    ground, outline = _frame(center, st.POINT_VOID, dashed=True, z_fill=Z_DARK,
                             z_outline=Z_DARK + 1)
    return m.VGroup(ground, outline)


def _on_clock(frame: m.Mobject, at: float, t_cue: float) -> m.Animation:
    """A frame fading in (0.8 s) at scene time `at`, in an animation that starts at `t_cue`."""
    fade = m.FadeIn(frame, run_time=0.8)
    wait = at - t_cue
    return m.Succession(m.Wait(wait), fade) if wait > 1e-3 else fade


# ── the part ────────────────────────────────────────────────────────────────────────────


class S12B(FlatScene):
    """s12b.000 to s12b.002: the blank verso, the Part II card, the ladder of worlds with its
    dark fourth; night falls on the Square asleep."""

    section = "s12b_part2_title"
    background = st.POINT_VOID
    lift = 0
    start_width = st.ROOM
    start_center = (0.0, 0.0)

    def construct(self) -> None:
        self.part_open()  # a title page has no section card (bible § 11.11): it opens on black

        card = cards.part_card(2)
        card.shift(p(0.0, CARD_SHIFT))
        frames = [point_frame(p(FRAME_XS[0], FRAME_Y))]
        line_f, row = line_frame(p(FRAME_XS[1], FRAME_Y))
        plane_f, plane_figs = plane_frame(p(FRAME_XS[2], FRAME_Y))
        frames += [line_f, plane_f]
        dark = dark_frame(p(FRAME_XS[3], FRAME_Y))

        # The blank verso: two seconds of black and silence (bible § 7.4); then the phrase's
        # theme head begins on black, and the first line starts 2.0 s into it.
        self.beat(2.0, breathe=False)
        self.sting("part_two", at=T)
        self.beat(2.0, breathe=False)

        # The card: each line fades up as it is read; breathing begins with the first.
        self.line("s12b.000", m.FadeIn(card.part, shift=0.1 * m.UP, run_time=0.8))
        self.line("s12b.001", m.FadeIn(card.world, shift=0.1 * m.UP, run_time=0.8), pause=0)
        # the epigraph starts at T + 6, where the phrase leaves its theme head for its worlds
        # (docs/sound.md § 4.10, step 2)
        self.beat(max(0.5, T + 6.0 - self.time))

        # The epigraph, line by line; below it the frames open on the phrase's clock: a point
        # at T + 6 (its single tone), a line at T + 8 (drone and chant), a plane at T + 10 (the
        # plucked dyad). The group runs past the last word to about T + 10.8, as intended.
        t_first = self.predict("s12b.002")
        opening = m.AnimationGroup(*(_on_clock(frames[k], T + 6.0 + 2.0 * k, t_first)
                                     for k in range(3)))
        self.line("s12b.002",
                  m.AnimationGroup(m.FadeIn(card.epigraph[0], run_time=0.8), opening),
                  m.FadeIn(card.epigraph[1], run_time=0.8),
                  cues=("\u201cO brave new worlds,", "That have such people in them!\u201d"),
                  pause=0)

        # Night falls: the line's row slides to and fro along it (Lineland's North is screen
        # left), the plane's figures drift on their headings; the point is still.
        slide = row.animate(rate_func=m.there_and_back, run_time=1.0).shift(0.08 * m.LEFT)
        drifts = [f.animate(run_time=1.2).shift(0.06 * _u(h)) for f, h in plane_figs]
        self.beat(max(0.3, T + 12.0 - self.time), slide, *drifts)

        # The dark fourth opens under the phrase's low tone: its dashed outline, nothing inside.
        self.beat(1.2, m.FadeIn(dark, run_time=0.8))

        # It grows over the screen until its outline passes the edges and all is black.
        self.beat(2.2,
                  m.FadeOut(card.part, card.world, *card.epigraph, run_time=0.8),
                  m.FadeOut(*frames, run_time=0.8),
                  dark.animate(run_time=2.2).scale(6.5).move_to(m.ORIGIN))

        # In the black, cut: the Square's study and bedroom from above, the doors shut for the
        # night (bible § 3.2); no change of light (bible § 3.4). The tablets on the study floor
        # are the ones S13A opens on.
        self.clear_shot()
        house = world.SquareHouse()
        self.shot(house.room("bedroom") + p(-1.2, 0.3), st.ROOM)  # BEDROOM, as S13A opens
        for name in ("study", "bedroom", "study_bedroom"):
            house.shut(name, run_time=0)
        square = fg.character("square", heading=NORTH).move_to(house.room("bedroom"))
        square.set_luster(0.85).set_eye(0.5)
        tablets = m.VGroup(world.tablet(H(0.55, 2.20), length=0.8, angle=0.0, seed=13),
                           world.tablet(H(0.55, 2.35), length=0.8, angle=0.0, seed=14))
        ground = world.Ground(lift=8.0)
        self.add_to_screen(ground)
        self.beat(1.2, m.FadeIn(ground, run_time=1.2), m.FadeIn(house, run_time=1.2),
                  m.FadeIn(tablets, run_time=1.2), square.appear(run_time=1.2))

        # His eye dims almost to nothing: asleep (posture and state are luster and eye).
        self.beat(1.4, square.eye_to(0.15, run_time=1.2))

        self.part_close()  # to black in 1.0 s, 1 s after the phrase's tail (T + 18 to 21.0 s)
