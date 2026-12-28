"""Front matter (the prologue): the book's own pages in the void, read as cards.

script/s00_front.md, one part, `S00` (s00.000 to s00.040), a `PrologueScene` (3D, unlit, no
lights): the film opens where the reader stands, in Space, looking at a sheet of paper.

What it shows, shot by shot: a single page hanging in pure black, seen in perspective, that
tips back to lie flat under the camera (22 s, before any line, over the `titles` chord); the
half-title, its word seen edge-on as one glowing line (the film's first lesson); the title
page, whose byline square draws itself and turns edge-on into a line, and face-up again on
"square"; the printer's imprint; the dedication beside the ladder of dimensions in the void
(the humble native lifted into a cube and folded back, then square, cube, turning tesseract,
and two empty frames that enlarge and brighten), "SOLID HUMANITY" set over five small solids
as the camera draws back; the Contents, shown and not read, a silent map of the film (icons:
a sheet; a line, a sheet with space above it, a point, a dimmer sheet); the Part I page, whose
edges run out past the frame until it is the ground, the lettering fading as the camera
descends straight down into the plane. The last frame is the bare ground with its lift, a 2D
scene's empty ground, and the part ends without a fade (bible § 9: the cut to § 1's card is
invisible).

Draft:  python tools/draft.py S00          (the 3D render: frames, storyboards)
Flat:   python tools/flat_check.py S00     (inspect on the flat preview: judge the flat stretches)
Mix:    python tools/check_mix.py S00
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import manimgx as m

from flatland import cards
from flatland import cast
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland.scene import PrologueScene
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

PI = np.pi
TAU = 2 * np.pi
DEG = np.pi / 180
ON_PAGE = 0.01                        # the printed lines lie 0.01 u above the sheet
PART_ONE_SECONDS = 14.0               # the `part_one` phrase (docs/sound.md § 2.3), heard out

# the byline square: just after "A SQUARE" (its capitals end at x 1.00, their middle at y 0.76
# on the page as built; the script's p(1.85, 0.62) lies 0.7 u off and low)
BYLINE_AT = p(1.34, 0.76)
# The byline square stands this far above the sheet while it turns about its middle, edge-on
# and face-up again. Its half side is 0.16 u, so 0.01 u above the sheet its lower half swung
# under the opaque paper and was cut off flat (the final render's 41.17 to 45.47 s). Seen
# straight down at focal 60, the lift enlarges it by 0.3 %. It settles back on the page over
# the 1 s fade of "1884" (s00.010), before the leaf turns, so that its copy rides the leaf. Set
# back between two plays, it dropped 0.6 px (1080p) in one frame as the turn began
BYLINE_LIFT = 0.2

# the half-title seen edge-on: at 89° (the script's) the page is still a sliver with two rim
# lines and the word a row of dots, and at 89.7° still a trapezoid 7 px tall (1080p) with its
# near and far rims apart; at 89.95° the rims and the word close to one line 3 px tall (90°
# itself is singular: the projection flips; the camera stays 0.05 u above the plane, clear of
# the lettering 0.01 u above the sheet). The word's glyphs take a thin EDGE outline as they go
# edge-on (a filled glyph has no thickness to show), which they lose as the page opens out
EDGE_ON_PHI = 89.95 * DEG
EDGE_ON_PX = 1.5
# the hold on the line once it has formed (the bell of `st_title` rings over it): the script's
# 2.5 s less half a second, so that the title theme's final D (56.3 s) still falls by "1884"
EDGE_ON_HOLD = 2.0

# the dedication's camera: the script's x 2.3 put the ladder's last frame, enlarged × 1.3, on the
# frame's right edge (x 7.555 against 7.635); at x 2.5 the page still fills the left half
DED_X = 2.5

# the ladder of dimensions: five slots in one row at the height of the dedication's line 12
SLOT_Y = -1.08
SLOTS = (3.1, 4.1, 5.1, 6.1, 7.1)
NATIVE_AT = p(4.6, 0.4)               # the humble native, in the void right of the page
TESS_SIZE = 0.5                       # 0.64 u across as built; the script's 0.35 is only 0.45 u,
                                      # smaller than the cube beside it (0.67 u)

# the Contents' frame: at the script's width 12 the entries (38 pt on the page) are 15 to 17 px
# tall at 1080p (the section numbers the smallest), under bible § 7.2's 20 px floor; at 8.8 the
# numbers are 20 px and the titles more. The icons stand 0.7 u right of the page (x 3.2 to 5.3)
# and the frame, centered on the page and its icons at x 1.4, keeps 0.5 u of void beyond both.
# The glide down each page waits 0.8 s at its top, so that p. 7's sheet is seen with its
# figures drifting before it leaves the narrower frame.
CONTENTS_W, CONTENTS_X, ICONS_X = 8.8, 1.4, 4.2
CONTENTS_TOP, CONTENTS_FOOT = 1.6, -1.6

# the five small solids under the dedication's last line (script: 0.35 u, 0.25 u apart)
SOLIDS = ("cube", "pyramid", "cylinder", "cone", "sphere")
SOLID_SIZE, SOLID_GAP, SOLID_Y = 0.35, 0.25, -3.55


# ── small helpers (scene code: docs/library.md § 19) ─────────────────────────────────────
def _on_page(*mobs: m.Mobject) -> None:
    """Lay printed lines (or drawings on the page) 0.01 u above the sheet."""
    for mob in mobs:
        mob.shift(ON_PAGE * m.OUT)


def _ellipse(c: np.ndarray, rx: float, ry: float, a0: float = 0.0, a1: float = TAU,
             n: int = 40) -> list[np.ndarray]:
    """Points along an ellipse arc (radians, counterclockwise from +x)."""
    return [c + p(rx * math.cos(a), ry * math.sin(a)) for a in np.linspace(a0, a1, n + 1)]


def _stroke(points: Sequence[np.ndarray], *, px: float = 1.5, color=st.EDGE,
            opacity: float = 1.0) -> st.StyledPath:
    """A styled polyline (its width kept in master pixels through zooms)."""
    path = st.polyline(list(points), px=px, color=color)
    if opacity < 1.0:
        path.set_stroke(opacity=opacity)
    return path


def solid_glyph(kind: str, at: np.ndarray, *, size: float = SOLID_SIZE,
                color=st.EDGE) -> m.VGroup:
    """A small solid as a flat line drawing (script/s00_front.md LR7, `dg.solid_glyph`, which
    stays in scene code): "cube", "pyramid", "cylinder", "cone", or "sphere" (a circle and its
    equator), `size` across, in `EDGE` 1.5 px lines, hidden edges left out.

    Args:
        kind: The solid.
        at: Its center.
        size: Its width and height, in units.
        color: The lines' color.

    Returns:
        A group of styled paths (each keeps 1.5 px through zooms).
    """
    h = size / 2
    c = np.asarray(at, dtype=float)
    q = lambda x, y: c + p(x, y)  # noqa: E731
    paths: list[list[np.ndarray]] = []
    if kind == "cube":
        a, d = size * 5 / 7, size * 2 / 7                     # front side, oblique offset
        front = [q(-h, -h), q(-h + a, -h), q(-h + a, -h + a), q(-h, -h + a), q(-h, -h)]
        back = [x + p(d, d) for x in front]
        paths += [front, back] + [[front[k], back[k]] for k in range(4)]
    elif kind == "pyramid":
        a, dx, dy = size * 5 / 7, size * 2 / 7, size * 0.2
        fl, fr, br = q(-h, -h), q(-h + a, -h), q(-h + a + dx, -h + dy)
        apex = q(-h + (a + dx) / 2, h)
        paths += [[fl, fr, br], [apex, fl], [apex, fr], [apex, br]]
    elif kind == "cylinder":
        rx, ry = 0.43 * size, 0.14 * size
        top, bottom = q(0, h - ry), q(0, -h + ry)
        paths += [_ellipse(top, rx, ry), _ellipse(bottom, rx, ry, PI, TAU, 20),
                  [top + p(-rx, 0), bottom + p(-rx, 0)], [top + p(rx, 0), bottom + p(rx, 0)]]
    elif kind == "cone":
        rx, ry = 0.46 * size, 0.14 * size
        base, apex = q(0, -h + ry), q(0, h)
        paths += [_ellipse(base, rx, ry, PI, TAU, 20), [base + p(-rx, 0), apex],
                  [base + p(rx, 0), apex]]
    elif kind == "sphere":
        paths += [_ellipse(c, h, h, n=56), _ellipse(c, h, 0.14 * size)]
    else:
        raise ValueError(f"no solid {kind!r}")
    return m.VGroup(*(_stroke(pts, color=color) for pts in paths))


def parallelogram(center: np.ndarray, *, width: float = 1.6, height: float = 0.9,
                  lean: float = 0.4, opacity: float = 1.0) -> st.StyledPath:
    """"A sheet" in oblique view (script/s00_front.md, shot 6): a parallelogram `width` ×
    `height`, its top edge `lean` to the right, centered on `center`, `EDGE` 1.5 px."""
    c = np.asarray(center, dtype=float)
    w, hh, s = width / 2, height / 2, lean / 2
    pts = [c + p(-w - s, -hh), c + p(w - s, -hh), c + p(w + s, hh), c + p(-w + s, hh),
           c + p(-w - s, -hh)]
    return _stroke(pts, opacity=opacity)


def eye_point(at: np.ndarray, *, core: float = 0.03, halo: float = 0.085) -> m.VGroup:
    """A lustrous point: an `EYE` core over a faint halo (Pointland's single point)."""
    glow = m.Dot(np.asarray(at, float), radius=halo).set_fill(st.EYE, opacity=0.16)
    dot = m.Dot(np.asarray(at, float), radius=core).set_fill(st.EYE, opacity=1.0)
    for d in (glow, dot):
        d.set_stroke(width=0, opacity=0)
    return m.VGroup(glow, dot)


def _west_edge(sheet: m.Mobject) -> np.ndarray:
    """The middle of a flat sheet's west edge (the hinge `cards.turn` turns its leaf about)."""
    lo, hi = sheet.fill.get_corner(m.DL), sheet.fill.get_corner(m.UR)
    return np.array([lo[0], (lo[1] + hi[1]) / 2, lo[2]])


def turn_figure(sheet: m.Mobject, fig: m.Mobject, *, run_time: float = 2.4) -> m.Animation:
    """A figure printed on a page, turned over with the page's leaf, as `cards.turn` turns
    the page's lines: a copy rides the leaf about the sheet's west edge and is gone by the
    half-way point; the figure itself is hidden as the turn begins.

    `cards.turn` fades a line by its fill and front stroke only, so a figure's glow (its
    background strokes) would stay on screen; `fade` takes every paint row (library issue).
    Take the figure out of the scene after the turn (a later restroke would repaint it).
    """
    pivot, north, quarter = _west_edge(sheet), m.UP, -PI / 2
    path = m.path_along_circles(quarter, pivot, north)
    leaf = fig.copy()

    def gone(k: int):
        return lambda x: x.rotate(k * quarter, axis=north, about_point=pivot).fade(1.0)

    return m.AnimationGroup(
        m.Transform(leaf, keys=(None, gone(1), gone(2)), path_func=path, run_time=run_time,
                    rate_func=m.smooth, remover=True),
        m.Transform(fig, keys=(None, lambda x: x.fade(1.0)), run_time=run_time,
                    rate_func=st.HARD))


def turn_drawings(sheet: m.Mobject, mobs: Sequence[m.Mobject], *, run_time: float = 2.4,
                  steps: int = 3) -> m.Animation:
    """Line drawings printed on a page, turned over with the page's leaf: a copy of each rides
    the leaf about the sheet's west edge (in step with `cards.turn`'s paper) and is gone by the
    first of `steps` equal parts of the turn (60° at 3).

    `cards.turn` fades a page's lines by the half-way point, when the leaf is edge-on; filled
    lettering thins away as the leaf leans, but a stroke keeps its width on screen in 3D, so
    drawings faded on that schedule stay bright on an almost edge-on leaf after the lettering
    beside them has gone. Take the originals out of the scene before the turn's play (and
    before a zoom of the same play is made, so that it does not restroke them).
    """
    pivot, north = _west_edge(sheet), m.UP
    part = -PI / steps
    path = m.path_along_circles(part, pivot, north)

    def gone(k: int):
        return lambda x: x.rotate(k * part, axis=north, about_point=pivot).fade(1.0)

    keys = (None, *(gone(k) for k in range(1, steps + 1)))
    return m.AnimationGroup(*(m.Transform(mob.copy(), keys=keys, path_func=path, run_time=run_time,
                                          rate_func=m.smooth, remover=True) for mob in mobs))


def turn_about(mob: m.Mobject, angle: float, *, axis: np.ndarray, about: np.ndarray,
               run_time: float) -> m.Animation:
    """A rotation played as a procedure on a stand-in point (the mobject is turned frame by
    frame): unlike `m.Rotate`, it does not bring `mob` into the scene as the play begins, so
    a figure whose parts are drawn in earlier in the same play (`m.Create` of its body, a fade
    of its glow and eye) is not shown whole at the line's start."""
    done = {"a": 0.0}

    def step(_: m.Mobject, a: float) -> None:
        d = angle * float(a) - done["a"]
        if abs(d) > 1e-12:
            mob.rotate(d, axis=axis, about_point=about)
            done["a"] += d

    return m.UpdateFromAlphaFunc(m.VectorizedPoint(), step, run_time=run_time,
                                 rate_func=m.smooth, remover=True)


def read_down(lines: Sequence[m.Mobject], *, first: float = 0.2, last: float = 5.2,
              run_time: float = 0.9) -> tuple[m.Animation, dict[int, float]]:
    """A page's lines fading in top to bottom as the camera glides down it: each line starts
    at a time linear in its height on the page, from `first` (the top line) to `last`.

    Returns:
        The animation, and each line's start time by id (for icons beside them).
    """
    tops = [float(x.get_top()[1]) for x in lines]
    y0, y1 = max(tops), min(tops)
    starts: dict[int, float] = {}
    anims: list[m.Animation] = []
    for x, y in zip(lines, tops):
        t = first + (last - first) * (y0 - y) / max(1e-9, y0 - y1)
        starts[id(x)] = t
        anims.append(m.Succession(m.Wait(t), m.FadeIn(x, run_time=run_time)))
    return m.AnimationGroup(*anims), starts


def _entries(page: m.VGroup, first: int) -> dict[int, list[m.Mobject]]:
    """A Contents page's entries by section number, from `first`: each entry's printed lines
    (the group of its number and its title, then its turned lines, plain Typst lines)."""
    out: dict[int, list[m.Mobject]] = {}
    current = first - 1
    for mob in page:
        if isinstance(mob, m.Group) and not isinstance(mob, m.Typst):
            current += 1
            out[current] = [mob]
        elif current in out:
            out[current].append(mob)
    return out


def _span_y(mobs: Sequence[m.Mobject]) -> float:
    """The middle height of printed lines."""
    return (max(float(x.get_top()[1]) for x in mobs) + min(float(x.get_bottom()[1]) for x in mobs)) / 2


class S00(PrologueScene):
    """The prologue: the half-title, the title page, the imprint, the dedication and its
    ladder, the Contents as a silent map, the Part I page becoming the ground."""

    section = "s00_front"
    start_width = 16.0                # frame 16 × 9 u: the flat page is 87 % of its height
    start_center = (0.0, 0.0)

    # ── timing helpers ──────────────────────────────────────────────────────────────────
    def _run_past(self, line_id: str, *ends: tuple[str | None, float]) -> float:
        """How far a line's animations run past its speech: each end is (cue phrase, the
        animation's run time from that phrase). The next line must be `line_id`."""
        ln = self.book[line_id]
        speech = self.speech(ln.text, cast.voice(ln.speaker))
        t0 = float(self.time)
        last = max(self.predict(line_id, phrase) - t0 + float(run) for phrase, run in ends)
        return max(0.0, last - float(speech.duration))

    def _pause_after(self, line_id: str, *ends: tuple[str | None, float], floor: float = 0.45) -> float:
        """The line's pause less its animations' overrun (script conventions: a move ends
        within its line or its pause), never under `floor` (nor over the file's pause)."""
        file_pause = float(self.book[line_id].pause)
        return max(min(floor, file_pause), file_pause - self._run_past(line_id, *ends))

    def _camera_zoom(self, value: float, run_time: float) -> m.Animation:
        """The camera's zoom tracker tweened (a different tracker from the frame's width, so
        it composes with a tilt); a wait in the flat preview."""
        if self.is_flat_preview:
            return m.Wait(run_time)
        return self.camera.zoom_tracker.animate(run_time=run_time).set_value(float(value))

    def _page_turn(self, paper: m.Mobject, lines: Sequence[m.Mobject], *extra: m.Animation,
                   seconds: float = 2.5, breathe: bool = True) -> None:
        """A page turn (`cards.turn`, 2.4 s) as a beat, then the turned lines out of the
        scene (hidden by the turn, they would otherwise stay as invisible members)."""
        self.beat(seconds, cards.turn(paper, list(lines)), *extra, breathe=breathe)
        self.remove(*lines)

    # ── the part ────────────────────────────────────────────────────────────────────────
    def construct(self) -> None:
        self.part_open()                  # the front matter has no title line: nothing plays
        flat = self.is_flat_preview
        if not flat:                      # strong perspective, the page from its left, above
            self.set_camera_orientation(phi=68 * DEG, theta=-110 * DEG, focal_distance=16,
                                        zoom=0.8)

        paper = cards.sheet()             # 5.0 × 7.8 u, GROUND with a STONE rim at 0.6
        paper.rotate(PI / 2, axis=m.RIGHT, about_point=m.ORIGIN)   # hanging upright

        half = cards.page("half_title")
        title = cards.page("title")
        imprint = cards.page("imprint")
        ded = cards.page("dedication")
        c1 = cards.page("contents_1")
        c2 = cards.page("contents_2")
        part1 = cards.page("part_one")
        for pg in (half, title, imprint, ded, c1, c2, part1):
            _on_page(pg)

        # ── Shot 1. The sheet in the void (0 to 22 s, before any line) ──────────────────
        self.bed("titles")                # its hit, the theme's entry, at 22.0 s: s00.000
        self.beat(14.0, m.FadeIn(paper, run_time=6.0),
                  self.tilt(phi=68 * DEG, theta=-90 * DEG, focal=16.0, run_time=14.0),
                  self._camera_zoom(0.9, 14.0), breathe=False)
        self.beat(8.0, m.Rotate(paper, -PI / 2, axis=m.RIGHT, about_point=m.ORIGIN, run_time=5.0),
                  m.Succession(m.Wait(1.5), m.AnimationGroup(self.flatten(run_time=6.5),
                                                             self._camera_zoom(1.0, 6.5))),
                  breathe=False)

        # ── Shot 2. The half-title, and the title seen edge-on ───────────────────────────
        word = half[0]
        glow = st.shot().sw(EDGE_ON_PX)
        edge_on = m.Succession(
            m.Write(word, run_time=0.9),
            m.AnimationGroup(self.tilt(phi=EDGE_ON_PHI, theta=-90 * DEG, focal=60.0, run_time=2.4),
                             m.Succession(m.Wait(1.5), word.animate(run_time=0.9).set_stroke(
                                 st.EDGE, width=glow, opacity=1.0))))
        # the line holds on the glowing line once it has formed, while the bell rings (the
        # film's first lesson: a plane seen edge-on is a line)
        self.line("s00.000", edge_on, cues=("FLATLAND",), pause=EDGE_ON_HOLD, breathe=False)
        self.sting("st_title", hit_at=self.word_time("FLATLAND") + 3.3)
        self.line("s00.001", m.AnimationGroup(self.flatten(run_time=2.4),
                                               word.animate(run_time=0.6).set_stroke(width=0.0,
                                                                                     opacity=0.0),
                                               m.FadeIn(half[1], run_time=1.2, lag_ratio=0.1)),
                  cues=("A Romance",), pause=0, breathe=False)
        self._page_turn(paper, half)          # to the title page (the theme plays on)

        # ── Shot 3. The title page ───────────────────────────────────────────────────────
        self.line("s00.002", m.FadeIn(title[0], run_time=1.0), m.FadeIn(title[1], run_time=1.0),
                  cues=("FLATLAND", "A Romance"))
        square = fg.character("square", R=0.22, scale=0.44, heading=PI / 4)
        square.move_to(BYLINE_AT + BYLINE_LIFT * m.OUT)            # beside "A SQUARE", lifted
        byline = m.Succession(m.Create(square[1], run_time=1.0),
                              m.FadeIn(m.Group(square[0], square[2]), run_time=0.3),
                              turn_about(square, PI / 2, axis=m.RIGHT,
                                         about=square.get_center(), run_time=1.2))
        self.line("s00.004", m.FadeIn(title[2], run_time=1.0), m.FadeIn(title[3], run_time=1.0),
                  byline, cues=("With Illustrations", "by the Author,", "SQUARE"),
                  pause=self._pause_after("s00.004", ("SQUARE", 2.5)))
        self.add(square)                  # its parts, brought in one by one, one figure again
        self.line("s00.006", m.FadeIn(title[4], run_time=1.5),
                  m.Rotate(square, -PI / 2, axis=m.RIGHT, about_point=square.get_center(),
                           run_time=1.0),
                  cues=("\u201cFie,", "square"))                     # the pun, in geometry
        self.line("s00.007", m.FadeIn(title[5], run_time=1.0), cues=("LONDON",))
        self.line("s00.008", m.FadeIn(title[6], run_time=1.5), cues=("SEELEY",))
        self.line("s00.009", m.FadeIn(title[7], run_time=1.0), cues=("(Late of",))
        self.line("s00.010", m.AnimationGroup(                     # back on the page for the turn
                      m.FadeIn(title[8], run_time=1.0),
                      square.animate(run_time=1.0).shift((ON_PAGE - BYLINE_LIFT) * m.OUT)),
                  cues=("1884",), pause=0)
        self._page_turn(paper, title, turn_figure(paper, square))
        self.remove(square)

        # ── Shot 4. The printer's imprint ────────────────────────────────────────────────
        self.line("s00.011", m.FadeIn(imprint[0], run_time=1.0), m.FadeIn(imprint[1], run_time=1.0),
                  m.FadeIn(imprint[2], run_time=1.0),
                  cues=("LONDON:", "R. CLAY,", "BREAD STREET HILL."), pause=0)
        # the leaf turns to the dedication as the camera moves in and right: the page fills
        # the left half of the frame and the void opens on the right (x 2.5 to 7.8)
        self._page_turn(paper, imprint, self.zoom(10.67, center=p(DED_X, 1.0), run_time=2.4),
                        breathe=False)

        # ── Shot 5. The dedication: the ladder of dimensions ─────────────────────────────
        self.bed("bed_rise", gain=-2, depth=6, fade=4)              # the ascent (4 s crossfade)
        self.line("s00.014", m.FadeIn(ded[0], run_time=1.0),
                  m.AnimationGroup(m.FadeIn(ded[1], run_time=1.0),
                                   self.tilt(phi=18 * DEG, theta=-90 * DEG, focal=60.0, run_time=1.5)),
                  m.AnimationGroup(m.FadeIn(ded[2], run_time=1.0), self.flatten(run_time=2.0)),
                  cues=("To", "The Inhabitants", "And H. C."), breathe=False,
                  pause=self._pause_after("s00.014", ("And H. C.", 2.0), floor=0.3))

        sq = fg.character("square", R=0.30, scale=0.6, heading=PI / 4).move_to(NATIVE_AT)
        self.line("s00.017", m.FadeIn(ded[3], run_time=1.0), m.FadeIn(ded[4], run_time=1.0),
                  sq.appear(run_time=0.8), cues=("This Work", "By a Humble", "Native of Flatland"))

        look0 = (sq.look.eye, sq.look.gain)
        cube = dg.wire_cube(0.42, offset=(0.30, 0.22), at=sq.centroid()).set_folded()
        grow = m.AnimationGroup(cube.grow(run_time=1.4),           # a cube is no Flatlander
                                sq.look_to(eye=0.0, gain=0.0, run_time=1.4))
        self.line("s00.019", m.FadeIn(ded[5], run_time=1.0), m.FadeIn(ded[6], run_time=1.0),
                  m.AnimationGroup(m.FadeIn(ded[7], run_time=1.0), grow),
                  cues=("In the Hope", "Even as he", "Of THREE Dimensions"))
        self.sting("fold_up", at=self.word_time("THREE Dimensions"))

        fold = m.AnimationGroup(cube.fold(run_time=1.2),
                                sq.look_to(eye=look0[0], gain=look0[1], run_time=1.2))
        self.line("s00.022", m.FadeIn(ded[8], run_time=1.0),
                  m.AnimationGroup(m.FadeIn(ded[9], run_time=1.0), fold),
                  cues=("Having been", "With ONLY Two"))
        self.sting("fold_down", at=self.word_time("ONLY Two"))
        self.remove(cube)                 # folded onto the square's outline: nothing changes

        # the slow ascending crawl, in steps through s00.027 (the pans meet end to end)
        self.line("s00.024", m.FadeIn(ded[10], run_time=1.0),
                  m.AnimationGroup(m.FadeIn(ded[11], run_time=1.0),
                                   self.pan(p(DED_X, 0.3), run_time=3.5)),
                  cues=("So the Citizens", "May aspire"), breathe=False,
                  pause=self._pause_after("s00.024", ("May aspire", 3.5), floor=0.2))

        # the ladder in one row at the height of the printed line, slots 1.0 u apart
        cube2 = dg.wire_cube(0.42)                                   # bounding box on slot 2
        cube2.shift(p(SLOTS[1], SLOT_Y) - cube2.get_center())
        tess = dg.projected_tesseract(TESS_SIZE)
        tess.set_stroke(st.EDGE)                                     # all in EDGE (bible § 7.5)
        tess.move_to(p(SLOTS[2], SLOT_Y))
        frames = [dg.dashed_copy(m.Square(side_length=0.7).move_to(p(x, SLOT_Y)), color=st.STONE)
                  for x in SLOTS[3:]]
        frame5, frame6 = frames
        self.bed_gain("music", 3, ramp=3)
        self.line("s00.026",
                  m.AnimationGroup(m.FadeIn(ded[12], run_time=1.0),
                                   sq.animate(run_time=2.0).move_to(p(SLOTS[0], SLOT_Y)),
                                   m.Create(cube2, run_time=1.0),
                                   self.pan(p(DED_X, -0.4), run_time=3.0)),
                  m.FadeIn(tess, run_time=1.0), m.Create(frame5, run_time=1.0),
                  m.Create(frame6, run_time=1.0),
                  cues=("To the Secrets", "FOUR", "FIVE", "SIX Dimensions"), breathe=False,
                  pause=self._pause_after("s00.026", ("To the Secrets", 3.0), ("SIX Dimensions", 1.0)))
        # the tesseract turns, one turn in 12 s, through the lines and pauses of the shot (an
        # updater on its angle, kept in one place so a copy an animation plays on agrees)
        spin = {"a": float(tess.angle)}

        def turning(mob: m.Mobject, dt: float) -> None:
            spin["a"] += TAU * float(dt) / 12.0
            mob.set_angle(spin["a"])

        tess.add_updater(turning)

        enlarge = m.Succession(
            m.AnimationGroup(frame5.animate(run_time=0.8).scale(1.3),
                             frame6.animate(run_time=0.8).scale(1.3)),
            m.AnimationGroup(frame5.animate(run_time=0.8).set_stroke(st.EDGE, opacity=0.8),
                             frame6.animate(run_time=0.8).set_stroke(st.EDGE, opacity=0.8)))
        self.line("s00.027",
                  m.AnimationGroup(m.FadeIn(ded[13], run_time=1.0),
                                   self.pan(p(DED_X, -1.1), run_time=3.0)),
                  m.AnimationGroup(m.FadeIn(ded[14], run_time=1.0), enlarge),
                  cues=("Thereby contributing", "the Enlargement"), breathe=False,
                  pause=self._pause_after("s00.027", ("Thereby contributing", 3.0),
                                    ("the Enlargement", 1.6), floor=0.3))

        self.line("s00.029", m.FadeIn(ded[15], run_time=1.0), m.FadeIn(ded[16], run_time=1.0),
                  self.zoom(16.0, center=p(1.6, -0.8), run_time=2.0),
                  cues=("And the possible", "Of that most", "MODESTY"), breathe=False,
                  pause=self._pause_after("s00.029", ("MODESTY", 2.0), floor=0.0))
        self.bed_gain("music", -6, ramp=4, at=self.word_time("Of that most"))

        solids = [solid_glyph(kind, p(x, SOLID_Y)) for kind, x in
                  zip(SOLIDS, np.arange(5) * (SOLID_SIZE + SOLID_GAP) - 2 * (SOLID_SIZE + SOLID_GAP))]
        _on_page(*solids)
        draw_solids = m.LaggedStart(*(m.Create(s, run_time=1.0, lag_ratio=0.0) for s in solids),
                                    lag_ratio=0.2)
        over = self._run_past("s00.031", ("Of SOLID HUMANITY", 3.0))
        self.line("s00.031", m.AnimationGroup(m.FadeIn(ded[17], run_time=1.0), draw_solids),
                  m.AnimationGroup(m.FadeIn(ded[18], run_time=1.0),
                                   self.zoom(32.0, center=p(1.0, -0.4), run_time=3.0,
                                             rate_func=m.rush_into)),
                  cues=("Among the Superior Races", "Of SOLID HUMANITY"), breathe=False, pause=0)
        # the small page holds in the void, the tesseract turning (the file's 2.5 s pause,
        # less the zoom's run past the words, but at least 1.5 s)
        self.beat(max(1.5, float(self.book["s00.031"].pause) - over))

        # ── Shot 6. The Contents: a silent map of the film ────────────────────────────────
        self.bed("bed_plane", gain=-3)    # a 3 s crossfade from bed_rise
        tess.clear_updaters()
        # the dashed frames and the solids leave the scene before the zoom is made: its restroke
        # of a dashed path (cut again for each width) would take a fade of it over, so the
        # frames held full and vanished at the fade's end; the fade brings them back for its
        # play, the leaf's copies replace the solids (turn_drawings)
        self.remove(frame5, frame6, *solids)
        self._page_turn(paper, ded, turn_drawings(paper, solids),
                        m.FadeOut(sq, cube2, tess, run_time=1.2),
                        m.FadeOut(frame5, frame6, run_time=1.2),
                        self.zoom(CONTENTS_W, center=p(CONTENTS_X, CONTENTS_TOP), run_time=2.5),
                        breathe=False)

        def glide() -> m.Animation:       # down the page, after 0.8 s at its top
            return m.Succession(m.Wait(0.8), self.pan(p(CONTENTS_X, CONTENTS_FOOT), run_time=6.2))

        # p. 7: CONTENTS / PART I / THIS WORLD; beside PART I, a sheet with four tiny figures
        lines7, starts7 = read_down(c1)
        sheet7_at = p(ICONS_X + 0.1, _span_y(c1[1:3]))
        sheet7 = parallelogram(sheet7_at)
        tiny = [m.Dot(sheet7_at + p(-0.42, 0.10), radius=0.03),
                m.Dot(sheet7_at + p(0.38, -0.18), radius=0.03),
                _stroke([sheet7_at + p(-0.05, -0.20), sheet7_at + p(0.09, -0.20)], px=2.0),
                _stroke([sheet7_at + p(0.20, 0.18), sheet7_at + p(0.20, 0.32)], px=2.0)]
        for d in tiny[:2]:
            d.set_fill(st.EDGE, opacity=1.0).set_stroke(width=0, opacity=0)
        drifts = (p(0.30, 0.04), p(-0.26, 0.10), p(0.06, 0.22), p(-0.20, -0.16))
        t7 = starts7[id(c1[1])]
        icon7 = m.AnimationGroup(         # the figures drift while the sheet is in the frame
            m.Succession(m.Wait(t7), m.FadeIn(sheet7, *tiny, run_time=0.8)),
            *(m.Succession(m.Wait(t7 + 0.8), x.animate(run_time=3.0, rate_func=m.linear).shift(v))
              for x, v in zip(tiny, drifts)))
        self.beat(7.0, lines7, glide(), icon7, breathe=False)
        self.remove(sheet7, *tiny)        # above the frame by now
        self._page_turn(paper, c1, self.pan(p(CONTENTS_X, CONTENTS_TOP), run_time=2.5),
                        breathe=False)

        # p. 8: PART II / OTHER WORLDS; a line, a sheet with space above it, a point, the
        # sheet again, dimmer. Nothing is labeled.
        lines8, starts8 = read_down(c2)
        entries = _entries(c2, 13)
        line_y = _span_y(entries[13] + entries[14])
        x0 = ICONS_X
        lineland = m.VGroup(
            _stroke([p(x0 - 0.8, line_y), p(x0 + 0.8, line_y)], color=st.STONE),
            *(_stroke([p(x, line_y), p(x + 0.13, line_y)], px=3.0) for x in (x0 - 0.62, x0 - 0.12, x0 + 0.36)),
            *(eye_point(p(x, line_y), core=0.025, halo=0.06) for x in (x0 - 0.33, x0 + 0.62)))
        space_y = _span_y([x for k in range(15, 20) for x in entries[k]])
        sheet_c = p(x0, space_y - 0.15)
        ball_c = sheet_c + p(0, 0.6)
        spaceland = m.VGroup(parallelogram(sheet_c),
                             _stroke(_ellipse(ball_c, 0.13, 0.13, n=40)),
                             st.dashed(ball_c + p(0, -0.13), sheet_c, color=st.STONE))
        pointland = eye_point(p(x0, _span_y(entries[20])))
        later = parallelogram(p(x0, _span_y(entries[21] + entries[22])), opacity=0.6)
        icons8 = [(lineland, entries[13][0]), (spaceland, entries[15][0]),
                  (pointland, entries[20][0]), (later, entries[21][0])]
        icon_anims = [m.Succession(m.Wait(starts8[id(row)] + 0.2), m.FadeIn(icon, run_time=0.8))
                      for icon, row in icons8]
        self.beat(7.0, lines8, glide(), *icon_anims, breathe=False)

        # ── Shot 7. The Part I page, and the descent ──────────────────────────────────────
        self._page_turn(paper, c2, self.zoom(16.0, center=p(0, 0), run_time=2.5),
                        m.FadeOut(*(icon for icon, _ in icons8), run_time=1.0), breathe=False)

        self.sting("part_one")
        self.bed_stop("music", fade=2)
        t_card = float(self.time)
        self.line("s00.038", m.FadeIn(part1[0], run_time=1.2), cues=("PART I",),
                  pause=self._pause_after("s00.038", ("PART I", 1.2)))
        self.line("s00.039", m.FadeIn(part1[1], run_time=1.2), cues=("THIS WORLD",),
                  pause=self._pause_after("s00.039", ("THIS WORLD", 1.2)))
        # "broad and wide": the page's edges run out past the frame and its rim dissolves (by
        # half-way), so the sheet is no longer a page but a plane, GROUND from edge to edge
        rim = paper.rim
        widen = m.AnimationGroup(
            paper.fill.animate(run_time=4.0).scale(6.0, about_point=m.ORIGIN),
            m.Transform(rim, keys=(None,
                                   lambda x: x.scale(3.5, about_point=m.ORIGIN).set_stroke(opacity=0.0),
                                   lambda x: x.scale(6.0, about_point=m.ORIGIN).set_stroke(opacity=0.0)),
                        run_time=4.0, rate_func=m.smooth))
        self.line("s00.040", m.FadeIn(part1[2], run_time=1.6), widen,
                  cues=("\u201cBe patient,", "broad and wide.\u201d"), breathe=False, pause=0)
        # the line's pause and the end of `part_one`, heard out: the lettering fades, the camera
        # descends straight down (the words swell as we fall through them), the lift comes up;
        # the frame empties as the phrase collapses to its single A3
        close = 0.6                       # part_close's veil (the same ground: no visible fade)
        last = max(3.4, t_card + PART_ONE_SECONDS + 0.1 - float(self.time) - close)
        self.beat(last, m.FadeOut(*part1, run_time=min(3.0, last - 0.6)),
                  self._camera_zoom(2.5, last),
                  m.Succession(m.Wait(0.4 * last), self.become_ground(run_time=0.5 * last)),
                  breathe=False)
        self.part_close(to="ground")
