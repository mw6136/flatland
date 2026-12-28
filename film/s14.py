"""§ 14, How I vainly tried to explain the nature of Flatland (script/s14.md).

Two `LineScene` parts (film/lines/s14.json):

    S14A (s14.000 to s14.045): the card; "Space is Length", the ruler cut off by "Fool"; the
        King's two voices ranging his wives six thousand miles off; fraud and feeling; the law
        of the interval; the census by audition against the Square's din of grasshoppers; the
        Square's pity and his proof, a flashback of the dance with the retinue counted.
    S14B (s14.046a to s14.100): "It is correct", but not seen; the play-script cross-cut
        (King. / I.); the exit, the p. 70 moment, "She is vanished"; the enumeration from
        outside and the return as by magic; the tirade with its imagined figures; the charge,
        the war-cry, and the hard cut on "breakfast-bell" to the morning.

The Line is `self.world.line` at y = -0.9, North screen-left; the King at x = 0. A shot "w @ x"
is centered on (x, fy(w)), so the Line sits 270 px below the frame's center, clear of the King's
view at the bottom (script/s14.md, Conventions). Every cue animation keeps its own run time
(`Section14.cued`): a cue never stretches it to the length of its words.

Draft:  python tools/draft.py S14A          (frames per line, storyboards, layout report)
Mix:    python tools/check_mix.py S14A
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import numpy as np
import manimgx as m

from flatland import cards, sfx
from flatland import diagram as dg
from flatland import figures as fg
from flatland import lineland as ll
from flatland import sight
from flatland import style as st
from flatland import world as fw
from flatland.scene import LineScene
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
LINE_Y = ll.LINE_Y                          # -0.9
K = ll.KING_LENGTH                          # 0.587 u, 6·457 inches
HALF_SIDE = 0.5 / np.sqrt(2.0)              # the Square's half side (R 0.50)
DOT = "\u22c5"                               # the book's middle dot in 6·457 (U+00B7 sets wide)
KING_INCHES = f"6{DOT}457 inches"


def fy(w: float) -> float:
    """The camera center's y for a frame width w: the Line 270 px below the center."""
    return LINE_Y + 0.25 * (9 * w / 16)


# The named shots (width, center).
LINE_K = (6.4, p(-0.3, fy(6.4)))
WIDE = (12.8, p(-0.6, fy(12.8)))
KING_CLOSE = (3.2, p(-0.15, fy(3.2)))
KING_DETAIL = (1.6, p(0.0, fy(1.6)))
FAR = (25.6, p(0.0, fy(25.6)))
EXIT = (6.4, p(-1.0, -0.2))                 # the straddle, the Line 210 px below the center
NEAR = (4.8, p(-1.2, -0.4))                 # the p. 70 moment
STRADDLE = p(-1.4955, LINE_Y)               # the Square's center in the straddle
# The play-script's *King.* label at KING_DETAIL: just above his south half, clear of the
# cross arrow (the library's "beside" keeps 0.4 u off, which at 1.6 u wide is the top corner).
KING_LABEL_AT = p(0.2, LINE_Y + 0.075)
CONV_CENTER = p(-0.41, -0.4)                # the Square's center in CONV
VERTEX_X = -0.41                            # his vertex on the Line in CONV
# While the King's view shows, the Square's speech rings keep above its zone, the bottom 180 px
# (bible § 4.1): the bible's 0.9 u ran through the view's label. In CONV at LINE_K his eye
# stands 0.1 u above the Line (y 780 px), and 0.35 u brings the rings to y 885 px; the
# reaches of the other frames are given where he speaks in them.
RING_LINE_K = 0.35


# ── small helpers (scene code) ─────────────────────────────────────────────────────────────

def flash(point: np.ndarray, radius: float, *, run_time: float = 1.0) -> m.Animation:
    """ManimGX's Flash with rays the same on screen at every width (script/s14.md)."""
    return m.Flash(point, color=st.EDGE, flash_radius=radius, line_length=st.shot().u(14),
                   line_stroke_width=st.shot().sw(1.5), run_time=run_time)


def seg(a: np.ndarray, b: np.ndarray, *, px: float = 1.5, color: Any = None,
        shot: st.Shot | None = None) -> m.VMobject:
    """A `STONE` diagram line (styled)."""
    return dg.segment(a, b, px=px, color=color, shot=shot)


def tick_up(x: float, lo: float, hi: float, *, shot: st.Shot | None = None) -> m.VMobject:
    """A vertical `STONE` tick at x from LINE_Y + lo to LINE_Y + hi."""
    return seg(p(x, LINE_Y + lo), p(x, LINE_Y + hi), shot=shot)


def bracket(x0: float, x1: float, lo: float, hi: float, *,
            shot: st.Shot | None = None) -> m.VMobject:
    """A `STONE` bracket over the Line from x0 to x1 (under it for negative heights): feet at
    LINE_Y + lo, its bar at LINE_Y + hi."""
    pts = [p(x0, LINE_Y + lo), p(x0, LINE_Y + hi), p(x1, LINE_Y + hi), p(x1, LINE_Y + lo)]
    return dg._over(st.polyline(pts, px=1.5, color=st.STONE, shot=shot))


def inch_ruler(x0: float, x1: float, y: float, *, down: bool = True,
               shot: st.Shot | None = None) -> m.VGroup:
    """A small unlabeled ruler: a `STONE` base from x0 to x1 at y with a tick every inch
    (eleven to the unit) and taller end ticks, hanging down (or standing up)."""
    s = st.shot() if shot is None else shot
    sgn = -1.0 if down else 1.0
    parts = [seg(p(x0, y), p(x1, y), shot=s)]
    n = int(np.floor((x1 - x0) * 11 + 1e-9))
    for i in range(n + 1):
        x = x0 + i / 11
        parts.append(seg(p(x, y), p(x, y + sgn * s.u(6)), shot=s))
    for x in (x0, x1):
        parts.append(seg(p(x, y), p(x, y + sgn * s.u(12)), shot=s))
    return m.VGroup(*parts)


def plain_ruler(x0: float, x1: float, y: float, *, shot: st.Shot) -> m.VGroup:
    """`inch_ruler` (hanging down) drawn with plain lines, `STONE` at 1.5 px for `shot`. For a
    ruler drawn after a zoom in its own line: the zoom's restroke of a styled line brought in
    later shows it at full strength from the line's start (measured: s14.007a's ruler 3.5 s
    early); a plain line has no restroke, so its `Create` begins on its cue. It must not
    outlive its shot (nothing restrokes it)."""
    def line(a: np.ndarray, b: np.ndarray) -> m.Line:
        return m.Line(a, b, stroke_color=st.STONE, stroke_width=shot.sw(1.5))

    parts = [line(p(x0, y), p(x1, y))]
    for i in range(int(np.floor((x1 - x0) * 11 + 1e-9)) + 1):
        x = x0 + i / 11
        parts.append(line(p(x, y), p(x, y - shot.u(6))))
    for x in (x0, x1):
        parts.append(line(p(x, y), p(x, y - shot.u(12))))
    return m.VGroup(*parts)


def relit(lin: Any, shot: st.Shot, *, luster: float | None = None,
          shift: np.ndarray | None = None, run_time: float = 0.5) -> m.Animation:
    """A Linelander's luster change or move in a line whose zoom has not yet set the shot
    (`style.shot()` changes only when the zoom's play ends): its look is repainted for
    `shot`, the width the zoom reaches. `luster_to` and `.animate.shift` keep the old
    shot's widths until the play ends (measured: the King drawn twice as thick for 3 s in
    s14.007a and 5 s in s14.098, then a snap)."""
    def to(x: Any) -> Any:
        if luster is not None:
            x.set_luster(luster)
        if shift is not None:
            x.shift(shift)
        return x.restroke(shot)

    return lin.animate(to, run_time=run_time)


def dashed_ruler(x0: float, x1: float, y: float, *, shot: st.Shot | None = None) -> m.VGroup:
    """A remembered or supposed ruler: a dashed `STONE` base with two solid end ticks."""
    s = st.shot() if shot is None else shot
    base = st.dashed(p(x0, y), p(x1, y), px=1.5, color=st.STONE, shot=s)
    return m.VGroup(dg._over(base), seg(p(x0, y - s.u(8)), p(x0, y + s.u(8)), shot=s),
                    seg(p(x1, y - s.u(8)), p(x1, y + s.u(8)), shot=s))


def inches(length: float, places: int = 2) -> str:
    """A length in inches with the book's middle dot: 0.3788 u -> "4·17 inches"."""
    return f"{11.0 * length:.{places}f}".replace(".", DOT) + " inches"


def _alphas(mob: m.Mobject) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    return [(np.array(leaf.stroke_rgbas, float)[:, 3].copy(),
             np.array(leaf.background_stroke_rgbas, float)[:, 3].copy(),
             np.array(leaf.fill_rgbas, float)[:, 3].copy())
            for leaf in mob.family_members_with_points() if isinstance(leaf, m.VMobject)]


def _set_alphas(mob: m.Mobject, alphas: Sequence[tuple[np.ndarray, np.ndarray, np.ndarray]],
                k: float) -> m.Mobject:
    leaves = [leaf for leaf in mob.family_members_with_points() if isinstance(leaf, m.VMobject)]
    for leaf, saved in zip(leaves, alphas):
        for name, a in zip(("stroke_rgbas", "background_stroke_rgbas", "fill_rgbas"), saved):
            rows = np.array(getattr(leaf, name), float)
            if len(rows) and len(a):
                rows[:, 3] = np.resize(a, len(rows)) * k
                setattr(leaf, name, rows)
    return mob


def hidden_reveal(mob: m.Mobject, *, run_time: float = 0.6) -> m.Animation:
    """Hide a mobject that is already in the scene (the screen layer) now, and return the tween
    that brings back its own opacities: a delayed FadeIn would show it at full strength until
    its cue, and a FadeIn of a hidden mobject ends hidden."""
    saved = _alphas(mob)
    _set_alphas(mob, saved, 0.0)
    return m.Transform(mob, keys=(None, lambda c: _set_alphas(c, saved, 1.0)), run_time=run_time)


def delayed(t: float, anim: m.Animation) -> m.Animation:
    """`anim` begun `t` seconds into its group."""
    return m.Succession(m.Wait(t), anim) if t > 1e-6 else anim


class CloseVoices:
    """A Linelander's voices in a close shot, and the speaker of its lines there
    (`line(speaker=...)` plays any object's `speak()`). At the library's 12 u/s a dash runs
    480 px a frame at KING_DETAIL: it crosses the frame in one or two frames and reads as a
    flicker at its edges. Here speed and reach are scaled by the shot's width to LINE's, so a
    voice keeps the look it has at LINE width (120 px a frame for 0.5 s) and the King's bass
    is seen to leave his north end and his tenor his south end (bible § 6.1); only its speed
    in the world departs from the bible's 12 u/s."""

    def __init__(self, lin: Any, width: float) -> None:
        self.lin, self.k = lin, width / st.LINE

    def voice(self, which: str) -> m.Animation:
        return self.lin.voice(which, reach=6.0 * self.k, speed=ll.VOICE_SPEED * self.k)

    def speak(self) -> m.Animation:
        return self.voice("both")


def ripple(items: Sequence[Any], make: Callable[[Any], m.Animation], *, span: float,
           key: Callable[[Any], float]) -> m.Animation:
    """Each item's animation begun in order of `key` (distance), spread over `span` seconds,
    each at its own speed (a LaggedStart with a run time would slow them all)."""
    ks = [float(key(x)) for x in items]
    k0, k1 = min(ks), max(ks)
    return m.AnimationGroup(*(delayed(span * (k - k0) / max(k1 - k0, 1e-9), make(x))
                              for x, k in zip(items, ks)))


class Section14(LineScene):
    """What both parts share: CONV, the cued line, the quotations, the King's view."""

    section = "s14"
    start_width = 6.4
    start_center = (-0.3, 0.0)

    # ── the stage ────────────────────────────────────────────────────────────────────────
    def build_conv(self) -> None:
        """CONV: the King at rest at x = 0, everything north of him moved 1.6 u north, the
        Square facing the Line with his vertex in it 0.12 u north of the King."""
        world = self.world
        world.open_gap(world.king, "north", 1.6, run_time=0)
        self.king = world.king
        self.north, self.south = world.neighbors(self.king)
        square = fg.character("square", heading=SOUTH)
        square.shift(CONV_CENTER - square.centroid())
        self.square = square
        self.sight_ = sight.LineSight(self.king, world, label="the King's view")

    def cut(self, shot: tuple[float, np.ndarray]) -> None:
        """A cut to a named shot (width, center)."""
        self.shot(shot[1], shot[0])

    def strip_on(self) -> sight.LineSight:
        """Attach the King's view (hidden) for a "strip on" block (one view serves them all)."""
        return self.sight_.attach(self)

    def king_end(self, which: int) -> np.ndarray:
        return np.asarray(self.king.ends()[which], float)

    def members_in(self, x0: float, x1: float, *, king: bool = True) -> list[Any]:
        return [q for q in self.world.members
                if x1 >= q.x >= x0 and (king or q is not self.king)]

    def frame_x(self) -> tuple[float, float]:
        x0, _, x1, _ = self.view_rect()
        return x0, x1

    # ── speaking ─────────────────────────────────────────────────────────────────────────
    def rel(self, line_id: str, phrase: str | None = None, edge: str = "start") -> float:
        """When a phrase of the next line is said, in seconds from the line's start."""
        return self.predict(line_id, phrase, edge=edge) - float(self.time)

    def cued(self, line_id: str, *pairs: tuple[str, m.Animation], **kw: Any) -> Any:
        """`line` with (phrase, animation) pairs; each animation keeps its own run time from
        its phrase on (padded by a wait as long as the phrase's words, so the cue does not
        stretch it)."""
        cues, anims = [], []
        for phrase, anim in pairs:
            words = self.rel(line_id, phrase, "end") - self.rel(line_id, phrase)
            cues.append(phrase)
            anims.append(m.AnimationGroup(anim, m.Wait(max(words, 1 / 30))))
        return self.line(line_id, *anims, cues=tuple(cues), **kw)

    def quote_top(self, text: str, lines: Sequence[str], shot: tuple[float, np.ndarray]
                  ) -> m.Animation:
        """The on-screen quotation in the top band of `shot`: its top 80 px below the frame's
        top edge (script/s14.md)."""
        w, c = shot
        s = st.Shot(w)
        probe = cards.quotation(text, lines=lines, shot=s, chars=40)
        top = c[1] + s.height / 2 - s.u(80)
        return self.quote(text, at=p(c[0], top - probe.height / 2), lines=lines, shot=s)

    def square_voice(self, x: float = VERTEX_X, *, rings: int = 2,
                     reach: float = 0.9) -> m.Animation:
        """The Square speaks aloud: his rings, and his voice entering the Line at x."""
        return m.AnimationGroup(self.square.speak(rings=rings, reach=reach), ll.dash(x, "both"))

    def count_board(self, center: np.ndarray, width: float, *, north_x: float, south_x: float,
                    final: bool = False) -> dict[str, Any]:
        """The retinue's counts in the screen layer, above each side of the King: north,
        "7" over "Men" and "1" over "Woman"; south, "8" over "Men" and "2" over "Women"
        (counters from 0, or with `final` the values as static readouts). A counter has both
        forms of its noun on one place, `groups["words"]` the (singular, plural) pair of each,
        so that a count reads "0 Women" and "1 Man" on the way (`count_to(..., words=)`)."""
        scr = cards.SCREEN
        k = (16 / 9 * 8) / width                     # screen units per world unit
        forms = {"Men": "Man", "Women": "Woman", "Woman": "Woman"}
        plurals = {"Woman": "Women"}
        groups, counters, words = {}, [], []
        for side, wx, pairs in (("north", north_x, ((7, "Men"), (1, "Woman"))),
                                ("south", south_x, ((8, "Men"), (2, "Women")))):
            sx = (wx - center[0]) * k
            parts = []
            for j, (n, word) in enumerate(pairs):
                cx = sx + (j - 0.5) * 1.7
                if final:
                    num = dg.readout(str(n), p(cx, 2.95), shot=scr)
                    cap = st.text(word, 36, italic=True, color=st.STONE, shot=scr)
                    cap.move_to(p(cx, 2.4))
                    parts.append(m.VGroup(num, cap))
                    continue
                num = dg.counter(0, p(cx, 2.95), shot=scr, align="center")
                counters.append(num)
                pair = tuple(st.text(w, 36, italic=True, color=st.STONE, shot=scr).move_to(p(cx, 2.4))
                             for w in (forms[word], plurals.get(word, word)))
                dg.agree(num, pair)                    # at 0, the plural
                words.append(pair)
                parts.append(m.VGroup(num, *pair))
            g = m.VGroup(*parts)
            self.add_to_screen(g)
            groups[side] = g
        groups["counters"] = counters
        groups["words"] = words
        return groups


class S14A(Section14):
    """¶ 0 to ¶ 8: "Space is Length"; the two voices and the two wives; fraud and feeling; the
    law of the interval; the census and the grasshoppers; pity, and the proof by the dance."""

    def construct(self) -> None:
        self.build_conv()
        self.king.set_luster(1.3)               # still in his raptures (§ 13's end)
        self.part_open()                        # the § 14 card, its title over card_line
        veil = self.veil(st.LINE_VOID, 1.0)     # then 0.5 s from the void into LINE_K
        self.add(self.world, self.square)
        self.play(veil.animate(run_time=0.5).set_fill(opacity=0.0))
        self.remove_from_screen(veil)
        self.bed("bed_line", carry=True)
        self.space_is_length()
        self.two_voices()
        self.ranging()
        self.fraud_and_feeling()
        self.touching_is_death()
        self.census()
        self.grasshoppers()
        self.pity_and_proof()
        self.part_close()                       # 0.6 s to the bare void; bed_line carried

    # ── ¶ 1, "Space is Length" ───────────────────────────────────────────────────────────
    def space_is_length(self) -> None:
        king, square = self.king, self.square
        S = self.south
        self.cued("s14.001",
                  ("bring down the Monarch from his raptures", king.luster_to(1.0, run_time=2.0)),
                  ("the nature of things in Flatland.", square.luster_to(1.15, run_time=0.8)))
        self.cued("s14.002",
                  ("“How does your Royal Highness", self.square_voice()),
                  ("the shapes and positions of his subjects?", self.zoom(*WIDE, run_time=1.2)))

        # s14.003 (WIDE): what he saw, before he entered: Lines and Points, larger and smaller.
        # His eye in CONV lies 0.1 u above the Line, so sight lines from it would lie on the
        # Line and not read; they leave the eye of his remembered self, dashed, above the
        # Line in the pose of s14.044's flashback (moved off the King, so that the line to
        # the King clears his present outline).
        S2, S9 = S[1], S[8]
        then = fg.character("square", heading=5 * np.pi / 4).hypothetical(eye=True)
        then.shift(p(1.0, 1.094) - then.centroid())
        eye = then.eye_point()
        sight_lines = m.VGroup(dg.sight_line(eye, S2.centroid()), dg.sight_line(eye, S9.centroid()),
                               dg.sight_line(eye, king.centroid()))
        lo, hi = S2.extent()
        length_ticks = m.VGroup(tick_up(lo, 0.08, 0.2), tick_up(hi, 0.08, 0.2),
                                tick_up(-K / 2, 0.08, 0.2), tick_up(K / 2, 0.08, 0.2))
        self.cued("s14.003",
                  ("noticed by the sense of sight", m.AnimationGroup(
                      m.FadeIn(then, run_time=0.5),
                      delayed(0.3, m.Create(sight_lines, lag_ratio=0.2, run_time=1.0)))),
                  ("some of your people are Lines and others Points",
                   m.AnimationGroup(m.Indicate(S2, color=st.EDGE, scale_factor=1.0),
                                    flash(S9.centroid(), 0.12))),
                  ("some of the Lines are larger——”", m.Create(length_ticks, run_time=0.6)))
        self.cued("s14.004a", ("“You speak", m.AnimationGroup(m.FadeOut(sight_lines, run_time=0.25),
                                                            m.FadeOut(length_ticks, run_time=0.25),
                                                            m.FadeOut(then, run_time=0.25))),
                  speaker=king)
        self.line("s14.004b")
        self.cued("s14.004c", ("“you must have seen", self.zoom(*LINE_K, run_time=1.2)), speaker=king)

        # s14.005, s14.006: the King's view, two pips alike; hearing tells them apart.
        view = self.strip_on()
        self.cued("s14.005", ("between a Line and a Point", view.show()),
                  ("impossible;", m.AnimationGroup(
                      m.Indicate(view.pips[0], color=st.EDGE, scale_factor=1.3),
                      m.Indicate(view.pips[1], color=st.EDGE, scale_factor=1.3))),
                  speaker=king)
        self.cued("s14.006",
                  ("the sense of hearing", m.AnimationGroup(flash(self.king_end(0), 0.08),
                                                          flash(self.king_end(1), 0.08))),
                  ("exactly ascertained.", view.hide()), speaker=king)

        # s14.007a: "Behold me": the camera closes; a ruler under him, 6·457 inches.
        close = st.Shot(KING_CLOSE[0])
        y_r = LINE_Y - 0.12
        ruler = plain_ruler(-K / 2, K / 2, y_r, shot=close)     # drawn after the zoom: plain
        readout = dg.readout(KING_INCHES, p(0, y_r), shot=close)
        readout.next_to(p(K / 2, y_r), m.RIGHT, buff=0.07)
        self.cued("s14.007a", ("Behold me—I", self.zoom(*KING_CLOSE, run_time=1.2)),
                  ("the longest in Lineland,", relit(king, close, luster=1.2, run_time=0.6)),
                  ("over six inches of Space——”", m.AnimationGroup(
                      m.Create(ruler, run_time=1.2), delayed(1.0, m.FadeIn(readout, run_time=0.3)))),
                  speaker=king, pause=0.2)
        self.cued("s14.007b", ("“Of Length,”", m.AnimationGroup(
            self.square_voice(), m.Indicate(readout, color=st.EDGE, scale_factor=1.15))))
        self.cued("s14.008a", ("“Fool,”", m.AnimationGroup(m.FadeOut(ruler, run_time=0.15),
                                                         m.FadeOut(readout, run_time=0.15))),
                  speaker=king)
        self.line("s14.008b")

        # s14.008c: Space is Length: light runs along the whole Line both ways from him.
        x0, x1 = self.frame_x()
        north_copy = st.polyline([self.king_end(0), p(x0, LINE_Y)], px=3.0, color=st.EDGE)
        south_copy = st.polyline([self.king_end(1), p(x1, LINE_Y)], px=3.0, color=st.EDGE)
        for c in (north_copy, south_copy):
            c.set_stroke(opacity=0.9)
            c.set_z_index(st.Z.OVER)
        quote = self.quote_top("Space is Length.", ["Space is Length."], KING_CLOSE)
        self.cued("s14.008c",
                  ("“Space is Length.", m.AnimationGroup(
                      quote, m.ShowPassingFlash(north_copy, time_width=0.4, run_time=1.4),
                      m.ShowPassingFlash(south_copy, time_width=0.4, run_time=1.4))),
                  ("Interrupt me again", king.luster_to(1.3, run_time=0.4)), speaker=king)

    # ── ¶ 2, two voices, two wives ───────────────────────────────────────────────────────
    def two_voices(self) -> None:
        king, square = self.king, self.square
        self.cued("s14.010a", ("I apologized;", m.AnimationGroup(
            square.speak(rings=1), square.luster_to(0.95), self.zoom(*LINE_K, run_time=1.2))))
        self.cued("s14.010b", ("my two voices", m.AnimationGroup(flash(self.king_end(0), 0.1),
                                                               flash(self.king_end(1), 0.1))),
                  speaker=king)

        # s14.010c: the distance, measured; the compass, N and S only.
        w, c = LINE_K
        s = st.Shot(w)
        top = c[1] + s.height / 2 - s.u(80)
        distance = dg.readout("6,000 miles 70 yards 2 feet 8 inches", p(c[0], top), shot=s)
        distance.shift(p(0, -distance.height / 2))
        y_a = LINE_Y - 0.15
        x0, x1 = self.frame_x()
        arrow_n = dg.arrow(p(-K / 2 - 0.05, y_a), p(x0 + 0.25, y_a))
        arrow_s = dg.arrow(p(K / 2 + 0.05, y_a), p(x1 - 0.25, y_a))
        self.compass = ll.line_compass()
        self.add_to_screen(self.compass)
        show_compass = hidden_reveal(self.compass, run_time=0.6)
        self.cued("s14.010c",
                  ("six thousand miles seventy yards two feet eight inches away,", m.AnimationGroup(
                      m.FadeIn(distance, run_time=1.0), m.Create(arrow_n, run_time=1.0),
                      m.Create(arrow_s, run_time=1.0))),
                  ("the one to the North,", m.Succession(
                      show_compass, m.Indicate(self.compass.n, color=st.EDGE, scale_factor=1.3))),
                  ("the other to the South.", m.Indicate(self.compass.s, color=st.EDGE,
                                                         scale_factor=1.3)),
                  speaker=king, breathe=False)    # screen-layer tweens: no frame tween under them
        # s14.011: he gathers himself; the frame opens for the call, then wider in the pause.
        self.cued("s14.011", ("Listen, I call to them.”", m.AnimationGroup(
            m.FadeOut(distance), m.FadeOut(arrow_n), m.FadeOut(arrow_s), king.luster_to(1.25),
            self.zoom(12.8, p(0.0, fy(12.8)), run_time=1.2))), speaker=king, pause=0)
        self.play(self.zoom(*FAR, run_time=1.2), m.FadeOut(self.compass, run_time=1.2))

    # ── ¶ 3, ranging by two voices ───────────────────────────────────────────────────────
    def wife_place(self, x: float) -> tuple[m.Mobject, list[Any]]:
        """A far-off place on the Line: a Woman at x with three Men on each side (a local
        cluster: the world's Line does not hold six thousand miles)."""
        wife = ll.Linelander("woman", x=x)
        cluster = [wife]
        for side, gaps, lengths in ((-1, (0.18, 0.22, 0.16), (0.42, 0.38, 0.46)),
                                    (1, (0.20, 0.15, 0.24), (0.40, 0.45, 0.37))):
            edge = x + side * 0.032
            for g, L in zip(gaps, lengths):
                cx = edge + side * (g + L / 2)
                cluster.append(ll.Linelander("man", x=cx, length=L).dim(0.45))
                edge = cx + side * L / 2
        return wife, cluster

    def arrivals(self, wife_x: float, sign: float, *, entry: float, speed: float,
                 at: float) -> tuple[m.Animation, Any, Any]:
        """The King's two voices arriving at a wife from the frame's edge (`entry`, where the
        lead dash's front enters), slowed to `speed`, the second the King's length behind;
        both halt as the second touches her, the first his length beyond her. `at` is when
        they set out in the animation. Returns the animation and the two dashes (held)."""
        direction = "north" if sign < 0 else "south"
        x0 = entry - sign * 0.36                 # the dashes' tails start just outside
        lead_reach = abs((wife_x + sign * K) - entry)
        second_reach = abs(wife_x - entry)
        lead = ll.dash(x0, direction, reach=lead_reach, speed=speed, fade=False, hold=True)
        second = ll.dash(x0, direction, reach=second_reach, speed=speed, fade=False, hold=True)
        behind = K / speed
        t1 = at + second_reach / speed           # the lead's front reaches her
        point = p(wife_x, LINE_Y)
        anim = m.AnimationGroup(delayed(at, lead), delayed(at + behind, second),
                                delayed(t1, flash(point, 0.12)), delayed(t1 + behind, flash(point, 0.12)))
        return anim, lead, second

    def ranging(self) -> None:
        king, world = self.king, self.world
        # s14.012a (FAR): he chirrups: four dashes, each pair his length apart, leave the frame.
        self.cued("s14.012a", ("He chirruped,", m.AnimationGroup(
            sfx.effect("chirrup"),
            king.voice("bass", direction="both", reach=14.0, fade=False),
            king.voice("tenor", direction="both", reach=14.0, fade=False))))

        # The cut after the colon (ruling 7): the north wife, far off.
        self.clear_shot()
        wife_x = -400.0
        self.shot(p(wife_x - 1.6, fy(6.4)), 6.4)   # she stands right of center: the voices
        self.add(world.line.restroke())            # enter from the frame's south edge
        wife, cluster = self.wife_place(wife_x)
        self.add(*cluster)
        speed = 0.45
        entry = wife_x + 1.6                        # the frame's south (right) edge
        anim, lead, second = self.arrivals(wife_x, -1.0, entry=entry, speed=speed, at=0.0)
        a, b = wife_x - K, wife_x                   # where the two fronts halt
        y_g = LINE_Y + 0.16
        gap_ruler = inch_ruler(a, b, y_g, down=False)
        gap_readout = dg.readout(KING_INCHES, p((a + b) / 2, y_g + 0.2))
        self.cued("s14.012b", ("“My wives at this moment", anim),
                  ("an interval in which sound can traverse 6·457 inches,", m.AnimationGroup(
                      m.Create(gap_ruler, run_time=0.8), m.FadeIn(gap_readout, run_time=0.8))),
                  speaker=king)
        trace = ll.Linelander("king", x=(a + b) / 2).hypothetical()
        dim_dashes = m.AnimationGroup(*(d.mobject.animate(run_time=0.8).set_stroke(opacity=0.35)
                                        .set_stroke(opacity=0.08, background=True)
                                        for d in (lead, second)))
        self.cued("s14.012c",
                  ("one of my mouths is 6·457 inches further", m.AnimationGroup(
                      m.FadeIn(trace, run_time=0.8), dim_dashes)),
                  ("my shape to be 6·457 inches.", m.AnimationGroup(
                      m.Indicate(gap_readout, color=st.EDGE, scale_factor=1.15),
                      m.Indicate(trace, color=st.EDGE, scale_factor=1.0))),
                  speaker=king)

        # s14.013: cut to the south wife: the same arrival, without a ruler.
        self.clear_shot()
        wife_x = 400.0
        self.shot(p(wife_x + 1.6, fy(6.4)), 6.4)
        self.add(world.line.restroke())
        wife, cluster = self.wife_place(wife_x)
        self.add(*cluster)
        entry = wife_x - 1.6                        # the frame's north (left) edge
        first_words = "But you will of course understand"
        arrive = self.rel("s14.013", "every time they hear") + 0.45
        set_out = max(0.0, arrive - abs(wife_x - entry) / speed - self.rel("s14.013", first_words))
        anim, lead, second = self.arrivals(wife_x, 1.0, entry=entry, speed=speed, at=set_out)
        self.cued("s14.013", (first_words, anim), speaker=king)
        a, b = wife_x, wife_x + K
        memory = dashed_ruler(a, b, LINE_Y + 0.16)

        def flicker() -> m.Animation:
            return m.Succession(m.FadeIn(memory, run_time=0.3), m.Wait(0.4),
                                m.FadeOut(memory, run_time=0.3))

        self.cued("s14.014", ("once for all,", flicker()), speaker=king)
        self.cued("s14.015", ("at any time.", flicker()), speaker=king)

        # s14.016: cut to WIDE (CONV): any Male subject, measured by his voices. The world
        # and the Square come back before the cut, so that it restrokes them (they were last
        # stroked for FAR: added after it, they showed twice as thick through the line).
        self.clear_shot()
        self.add(world, self.square)
        self.cut(WIDE)
        S = self.south
        rulers = []
        for s_, h in ((S[1], 0.35), (S[3], 0.8), (S[5], 1.25)):   # a staircase: no two touch
            lo, hi = s_.extent()
            r = inch_ruler(lo, hi, LINE_Y - 0.12, down=True)
            t = dg.readout(inches(s_.length), p(s_.x, LINE_Y + h))
            t.shift(p(lo - t.get_left()[0], 0))          # from his north end: clear of the Square
            rulers.append((s_, r, t))
        self.subject_rulers = m.VGroup(*(m.VGroup(r, t) for _, r, t in rulers))
        lag = 2.4 * 0.35 / (1 + 2 * 0.35)
        self.cued("s14.016", ("any of my Male subjects", m.AnimationGroup(*(
            delayed(i * lag, m.AnimationGroup(s_.speak(), m.Create(r), m.FadeIn(t)))
            for i, (s_, r, t) in enumerate(rulers)))), speaker=king)

    # ── ¶ 4, fraud and feeling ───────────────────────────────────────────────────────────
    def fraud_and_feeling(self) -> None:
        king, square = self.king, self.square
        S = self.south
        S2, S3 = S[1], S[2]
        line_k6 = st.Shot(6.4)
        self.cued("s14.017",
                  ("“But how,”", m.AnimationGroup(self.square_voice(), m.FadeOut(self.subject_rulers),
                                                 self.zoom(6.4, p(0.6, fy(6.4)), run_time=1.2))),
                  ("feigns a Woman’s voice", ll.dash(S2.x - S2.length / 2, "north", dashed=True,
                                                     color=st.EDGE, shot=line_k6)),
                  ("disguises his Southern voice", ll.dash(S2.x + S2.length / 2, "south",
                                                           dashed=True, shot=line_k6)))
        lo, _ = S2.extent()
        wrong = dashed_ruler(lo, lo + 0.65, LINE_Y + 0.14, shot=line_k6)
        self.cued("s14.018", ("great inconvenience?", m.Succession(
            m.FadeIn(wrong, run_time=0.3), m.Wait(0.6), m.FadeOut(wrong, run_time=0.3))))
        gap = S3.extent()[0] - S2.extent()[1]
        g2, g3 = S2.hypothetical(), S3.hypothetical()
        self.cued("s14.019", ("feel one another?”", m.Succession(
            m.AnimationGroup(m.FadeIn(g2, run_time=0.2), m.FadeIn(g3, run_time=0.2)),
            m.AnimationGroup(g2.animate(run_time=0.9).shift((gap - 0.01) / 2 * m.RIGHT),
                             g3.animate(run_time=0.9).shift((gap - 0.01) / 2 * m.LEFT)),
            m.AnimationGroup(m.FadeOut(g2, run_time=0.3), m.FadeOut(g3, run_time=0.3)))))
        self.cued("s14.020",
                  ("a very stupid question,", self.pan(LINE_K[1], run_time=1.5)),
                  ("irritating the Monarch,", m.AnimationGroup(king.luster_to(1.3), king.stir())),
                  ("I succeeded perfectly.", square.eye_to(1.25, run_time=0.5)))

    # ── ¶ 5, touching is death ───────────────────────────────────────────────────────────
    def touching_is_death(self) -> None:
        king, square, world = self.king, self.square, self.world
        S, N = self.south, self.north
        self.cued("s14.021a", ("“What!”", king.luster_to(1.5, run_time=0.2)), speaker=king)
        self.line("s14.021b")
        self.line("s14.021c", speaker=king)
        self.cued("s14.022", ("“Feel, touch, come into contact,”", m.AnimationGroup(
            self.square_voice(), square.eye_to(1.0))))
        self.line("s14.023a", speaker=king)
        self.line("s14.023b")

        # s14.023c: the interval, close; a supposed approach, cut away before contact.
        S2, S3 = S[1], S[2]
        lo, hi = S2.extent()[1], S3.extent()[0]
        gap = hi - lo
        detail = st.Shot(1.6)
        gap_ticks = m.VGroup(tick_up(lo, detail.u(20), detail.u(50), shot=detail),
                             tick_up(hi, detail.u(20), detail.u(50), shot=detail))
        ghost = S2.hypothetical()
        self.cued("s14.023c",
                  ("approaching so close", m.AnimationGroup(
                      self.zoom(1.6, p((lo + hi) / 2, fy(1.6)), run_time=2.4),
                      m.Create(gap_ticks, run_time=1.0))),
                  ("leave no space", m.Succession(m.FadeIn(ghost, run_time=0.3),
                                                  ghost.animate(run_time=1.4).shift((gap - 0.01) * m.RIGHT))),
                  ("by death.", m.AnimationGroup(m.FadeOut(ghost, run_time=0.2),
                                                 m.FadeOut(gap_ticks, run_time=0.2))),
                  speaker=king, pause=0)

        # s14.024: cut to the north Woman: the frail form, kept by the State's intervals.
        self.clear_shot(world, square)
        N7, N8, N9 = N[6], N[7], N[8]
        self.shot(p(N8.x, fy(1.6)), 1.6)
        self.beat(0.45)
        n_lo, n_hi = N8.extent()
        u = detail.u
        guards = m.VGroup(bracket(N9.extent()[1] + 0.012, n_lo - 0.012, u(26), u(56), shot=detail),
                          bracket(n_hi + 0.012, N7.extent()[0] - 0.012, u(26), u(56), shot=detail))
        self.cued("s14.024", ("The frail form of a Woman,", N8.luster_to(1.15, run_time=0.8)),
                  ("preserved by the State;", m.Create(guards, run_time=0.8)), speaker=king)

        # s14.026: in a Man's view her point and a Man's are one pip; then the Law.
        man_view = sight.LineSight(N7, world, label="a Man's view").attach(self)
        law = cards.official("The Law", ["neither Man nor Woman shall be approached so closely "
                                         "as to destroy the interval between the approximator "
                                         "and the approximated."], width=10.5, numbered=False,
                            shot=detail)                   # one clause: no "1."
        law.move_to(p(N8.x, -0.52))
        self.cued("s14.026",
                  ("cannot be distinguished by the sense of sight", man_view.show()),
                  ("the Law ordains universally", m.AnimationGroup(
                      man_view.hide(run_time=0.3), m.FadeOut(guards, run_time=0.3),
                      m.FadeIn(law, run_time=1.0))),
                  speaker=king, pause=0)
        self.play(m.FadeOut(law), run_time=0.4)
        self.clear_shot(world, square)
        self.cut(LINE_K)
        self.beat(0.8)

    # ── ¶ 6, hearing against touching; the census ────────────────────────────────────────
    def census(self) -> None:
        king, world = self.king, self.world
        S = self.south
        gap_ticks = m.VGroup(tick_up(K / 2, 0.1, 0.2), tick_up(S[0].extent()[0], 0.1, 0.2))
        self.cued("s14.027",
                  ("this illegal and unnatural excess of approximation", m.Create(gap_ticks, run_time=0.6)),
                  ("by the sense of hearing.", m.AnimationGroup(
                      m.FadeOut(gap_ticks, run_time=0.8), king.voice("bass"), king.voice("tenor"))),
                  speaker=king)
        wide = st.Shot(WIDE[0])
        x0, x1 = WIDE[1][0] - WIDE[0] / 2, WIDE[1][0] + WIDE[0] / 2
        outward = self.members_in(x0, x1, king=False)
        self.cued("s14.028", ("the essence of one’s Being,", m.AnimationGroup(
            self.zoom(*WIDE, run_time=1.2),
            ripple(outward, lambda q: q.speak(reach=1.2, shot=wide), span=2.2,
                   key=lambda q: abs(q.x)))), speaker=king)

        # s14.029, s14.030: the supposition: a ghost of the King passes through his subjects.
        ghost = king.hypothetical()
        run = 2.9
        speed = 3.2 / run
        stirs = m.AnimationGroup(*(delayed(max(0.0, abs(s_.x) / speed - 0.2),
                                           s_.stir(pulses=1, run_time=0.4)) for s_ in S[:4]))
        self.cued("s14.029",
                  ("passing through solid things,", m.FadeIn(ghost, run_time=0.4)),
                  ("penetrate my subjects, one after another,", m.AnimationGroup(
                      ghost.animate(run_time=run, rate_func=m.linear).shift(3.2 * m.RIGHT), stirs)),
                  ("even to the number of a billion,",
                   ghost.animate(run_time=1.2, rate_func=m.rush_into).shift(8.0 * m.RIGHT)),
                  speaker=king, pause=0.3)
        self.cued("s14.030", ("clumsy and inaccurate method!", m.FadeOut(ghost, run_time=0.6)),
                  speaker=king)

        # s14.031, s14.032: one moment of audition: the census; "Hark".
        census = world.census_tags()
        self.census_tags = census
        self.cued("s14.031",
                  ("in one moment of audition,", m.AnimationGroup(king.voice("bass", reach=None),
                                                                king.voice("tenor", reach=None))),
                  ("the census and statistics,", m.LaggedStart(
                      *(m.FadeIn(t) for t in census.outward(king)), lag_ratio=0.03, run_time=1.6)),
                  ("local, corporal, mental, and spiritual,",
                   m.Indicate(census, color=st.EDGE, scale_factor=1.0)),
                  speaker=king)
        self.bed("chirps", gain=6, depth=7)     # the ecstasy (sound.md S14A); ducked 7 dB under the words
        self.cued("s14.032", ("Hark, only hark!”", m.AnimationGroup(
            world.twitter(3.5), census.animate.set_stroke(opacity=1.0),
            king.luster_to(1.4, run_time=0.6))), speaker=king, pause=0)

    # ── ¶ 7, the lilliputian grasshoppers ────────────────────────────────────────────────
    def grasshoppers(self) -> None:
        king, world = self.king, self.world
        self.cued("s14.033",
                  ("as if in an ecstasy,", king.luster_to(1.5, run_time=0.6)),
                  ("seemed to me", m.AnimationGroup(m.FadeOut(self.census_tags, run_time=0.5),
                                                    world.twitter(5.5, rate=24.0))),
                  ("an innumerable multitude", self.zoom(25.6, p(-0.6, fy(25.6)), run_time=2.0)))
        self.bed_stop("ambience", fade=3, at=self.word_time("grasshoppers", edge="end"))

    # ── ¶ 8, pity, and the proof ─────────────────────────────────────────────────────────
    def pity_and_proof(self) -> None:
        king, square, world = self.king, self.square, self.world
        S = self.south
        # s14.034: a cut in the paragraph's pause (FAR to LINE_K is x4).
        self.clear_shot(world, square)
        self.cut(LINE_K)
        self.cued("s14.034", ("“Truly,”", m.AnimationGroup(self.square_voice(),
                                                          king.luster_to(1.0, run_time=1.0))))
        low = (6.4, p(-0.8, fy(6.4)))
        self.cued("s14.035", ("your life in Lineland", m.AnimationGroup(
            world.line.animate(run_time=1.5).set_stroke(opacity=0.40),
            self.pan(low[1], run_time=2.5))))
        view = self.strip_on()
        self.cued("s14.036", ("To see nothing but a Point!", view.show()))
        x0, x1 = low[1][0] - 3.2, low[1][0] + 3.2
        along = st.polyline([p(x0, LINE_Y), p(x1, LINE_Y)], px=3.0, color=st.EDGE)
        along.set_stroke(opacity=0.9)
        along.set_z_index(st.Z.OVER)
        self.cued("s14.037", ("a Straight Line!", m.ShowPassingFlash(along, time_width=0.35,
                                                                     run_time=1.4)))
        # under the Line (27 to 45 px at LINE_K, clear of the strip): over it, its north foot
        # met the Square's lower side, which passes 0.12 u above the King's north end
        king_bracket = bracket(-K / 2, K / 2, -0.09, -0.15)
        self.cued("s14.038", ("what a Straight Line is!", m.Create(king_bracket, run_time=0.8)))

        # s14.039: the Square's view in Flatland, a line of many brightnesses, above.
        to_eye = np.arctan2(-2.6, -0.9)
        pentagon = fg.make("pentagon", heading=to_eye).move_to(p(0.9, 2.6))
        triangle = fg.make("tradesman").move_to(p(-1.3, 3.2))
        house = fw.House(p(0.0, 7.0))
        rows = sight.cast(p(0, 0), NORTH, sight.gather([pentagon, triangle, house]),
                          fog=sight.FOG_STREET)
        bar_a, bar_b = p(x0 + 0.64, 1.25), p(x1 - 0.64, 1.25)
        square_view = dg.seen_bar(bar_a, bar_b, rows, thickness=0.033)
        s = st.Shot(6.4)
        label = st.text("the Square's view", 36, italic=True, color=st.STONE)
        label.next_to(bar_a + p(0, 0.0165 + s.u(18)), m.UR, buff=0)
        label.shift(p(bar_a[0] - label.get_left()[0], 0))
        self.cued("s14.039", ("those Linear prospects", m.AnimationGroup(
            m.FadeIn(square_view, run_time=0.8), m.Write(label, run_time=0.8),
            m.FadeOut(king_bracket))))
        self.cued("s14.040",
                  ("no sense of sight at all", view.pips.animate(run_time=0.6).set_opacity(0.0)),
                  ("to see so little!", view.pips.animate(run_time=0.6).set_opacity(1.0)))
        self.cued("s14.041", ("the concert of all Lineland", m.AnimationGroup(
            m.FadeOut(square_view, run_time=0.8), m.FadeOut(label, run_time=0.8),
            world.twitter(2.0, rate=6.0))))

        # s14.042: by sight, a Line from a Point.
        wide = st.Shot(WIDE[0])
        eye = square.eye_point()
        S9 = S[8]
        proof = m.VGroup(dg.sight_line(eye, king.centroid(), shot=wide),
                         dg.sight_line(eye, S9.centroid(), shot=wide))
        # under the Line, as s14.038's; 20 to 36 px at WIDE, so that drawn from the zoom's
        # start (twice as large) it keeps clear of the strip's label
        wide_bracket = bracket(-K / 2, K / 2, -wide.u(20), -wide.u(36), shot=wide)
        ring = dg.dashed_circle(S9.centroid(), wide.u(24), shot=wide)
        # each sight line brought in alone: a group of styled lines brought in after a zoom's
        # start in its line shows from the line's first frame (the zoom's restroke of its
        # parts; measured 1.5 s early here)
        self.cued("s14.042",
                  ("by sight, a Line from a Point.", m.AnimationGroup(
                      self.zoom(*WIDE, run_time=1.2), *(m.Create(x, run_time=1.0) for x in proof),
                      m.Create(wide_bracket), m.Create(ring))),
                  ("let me prove it.", m.AnimationGroup(
                      view.hide(), *(m.FadeOut(x) for x in proof), m.FadeOut(wide_bracket),
                      m.FadeOut(ring),
                      world.line.animate.set_stroke(opacity=0.55))),
                  pause=0)

        # s14.044: the flashback, cut in s14.042's pause: the world before he entered, the
        # Square above the King (HOVER); the row dances; his company counted on both sides.
        self.clear_shot()
        past = ll.LineWorld(None, king_x=0.0)
        pn, ps = past.neighbors(past.king)
        hover = fg.character("square", heading=5 * np.pi / 4)
        hover.shift(p(0.0, 1.094) - hover.centroid())
        self.add(past, hover)                   # before the cut, which strokes them for it
        self.shot(p(-0.2, fy(12.8)), 12.8)
        board = self.count_board(p(-0.2, fy(12.8)), 12.8, north_x=-2.6, south_x=3.0)
        nm, nw, sm, sw = board["counters"]
        w_nm, w_nw, w_sm, w_sw = board["words"]
        self.beat(0.45, m.FadeIn(board["north"], run_time=0.45), m.FadeIn(board["south"], run_time=0.45))
        self.cued("s14.044",
                  ("I saw you dancing from left to right,", past.start_motion(speed=0.8, amplitude=0.6)),
                  ("seven Men and a Woman", m.AnimationGroup(
                      nm.count_to(7, run_time=1.4, rate_func=m.linear, words=w_nm),
                      m.LaggedStart(*(m.Indicate(q, color=st.EDGE, scale_factor=1.0) for q in pn[:8]),
                                    lag_ratio=0.2, run_time=1.6),
                      delayed(1.4, nw.count_to(1, run_time=0.2, words=w_nw)))),
                  ("eight Men and two Women on your right.", m.AnimationGroup(
                      sm.count_to(8, run_time=1.6, rate_func=m.linear, words=w_sm),
                      m.LaggedStart(*(m.Indicate(q, color=st.EDGE, scale_factor=1.0) for q in ps[:10]),
                                    lag_ratio=0.2, run_time=2.0),
                      delayed(1.6, sw.count_to(2, run_time=0.4, words=w_sw)),
                      delayed(2.0, past.halt()))))
        self.bed("chirps", fade=0.3, at=self.time_of("s14.044", "I saw you dancing"))
        self.bed_stop("ambience", fade=0.3,
                      at=self.time_of("s14.044", "eight Men and two Women on your right.") + 2.0)

        # s14.045: back to the present (CONV), in the pause; the world and the Square come
        # back before the cut, which restrokes them (they were last stroked for WIDE).
        self.clear_shot()
        self.add(world, square)
        self.cut(LINE_K)
        self.cued("s14.045", ("Is not this correct?”", self.square_voice()))


class S14B(Section14):
    """¶ 9 to ¶ 25: "It is correct"; the play-script cross-cut; the exit and the p. 70 moment;
    the enumeration from outside and the return; the tirade; the charge, the war-cry, the bell."""

    WIDE_OUT = (12.8, p(-0.8, fy(12.8)))       # from outside: everything he can see

    def construct(self) -> None:
        self.bed("bed_line", carry=True)        # continues S14A's bed
        self.build_conv()
        self.add(self.world, self.square)
        self.part_open()                        # 0.6 s from the bare void into CONV
        self.beat(0.6)
        self.it_is_correct()
        self.play_script()
        self.the_exit()
        self.from_outside()
        self.magic_and_folly()
        self.tirade()
        self.charge_and_bell()
        self.part_close()                       # the section's end: 1.0 s to black

    # ── ¶ 9 and ¶ 10: "It is correct"; another motion ────────────────────────────────────
    def it_is_correct(self) -> None:
        king, world = self.king, self.world
        S = self.south
        board = self.count_board(LINE_K[1], LINE_K[0], north_x=-2.0, south_x=1.6, final=True)
        pairs = [*board["north"], *board["south"]]
        show_counts = m.AnimationGroup(hidden_reveal(board["north"], run_time=0.5),
                                       hidden_reveal(board["south"], run_time=0.5))
        self.cued("s14.046a", ("“It is correct,”", show_counts), speaker=king, breathe=False)
        self.line("s14.046b")
        self.compass = ll.line_compass()
        self.add_to_screen(self.compass)
        show_compass = hidden_reveal(self.compass, run_time=0.6)
        self.cued("s14.046c",
                  ("the numbers and sexes", m.Succession(
                      m.AnimationGroup(*(m.Indicate(q, color=st.EDGE, scale_factor=1.05) for q in pairs)),
                      m.AnimationGroup(m.FadeOut(board["north"], run_time=0.6),
                                       m.FadeOut(board["south"], run_time=0.6)))),
                  ("‘right’ and ‘left.’", show_compass), speaker=king, breathe=False)
        view = self.strip_on()
        self.cued("s14.047", ("I deny that you saw these things.", m.AnimationGroup(
            view.show(), king.luster_to(1.2))), speaker=king)
        S1 = S[0]
        self.cued("s14.048", ("see the Line, that is to say the inside,", S1.luster_to(1.4, run_time=0.6)),
                  ("of any Man?", m.AnimationGroup(S1.luster_to(1.0), m.Indicate(
                      view.pips[1], color=st.EDGE, scale_factor=1.3))), speaker=king)
        x0, x1 = self.frame_x()
        in_frame = self.members_in(x0 - 0.5, x1 + 0.5)
        self.cued("s14.049", ("and then dreamed", m.AnimationGroup(
            *(q.animate(rate_func=m.there_and_back, run_time=1.6).dim(0.8) for q in in_frame),
            world.line.animate(rate_func=m.there_and_back, run_time=1.6).set_stroke(opacity=0.35))),
            speaker=king)
        self.line("s14.050", speaker=king)
        self.cued("s14.051", ("Northward", m.Indicate(self.compass.n, color=st.EDGE, scale_factor=1.3)),
                  ("Southward.”", m.Indicate(self.compass.s, color=st.EDGE, scale_factor=1.3)),
                  speaker=king, breathe=False)

        # s14.052: another motion: a solid arrow across the Line through the King's middle,
        # and its twin for the King's close shots, the same on screen. It stops short of the
        # Square's corner above and of the King's view below (its label stands 170 px up).
        self.cross_arrow = dg.arrow(p(0, LINE_Y - 0.15), p(0, LINE_Y + 0.36))
        self.cross_arrow_d = dg.arrow(p(0, LINE_Y - 0.15 / 4), p(0, LINE_Y + 0.36 / 4),
                                      shot=st.Shot(KING_DETAIL[0]))
        self.arrow_on = False
        self.cued("s14.052", ("“Not so,”", self.square_voice(reach=RING_LINE_K)),
                  ("another motion which I call from right to left.”",
                   m.Create(self.cross_arrow, run_time=1.0)))
        self.arrow_on = True

    # ── ¶ 11 to ¶ 20, the play-script: cut on every turn ─────────────────────────────────
    def to_detail(self) -> None:
        """Cut to the King (KING_DETAIL), in the pause before his speech."""
        if self.arrow_on:
            self.remove(self.cross_arrow)
            self.add(self.cross_arrow_d)
        self.cut(KING_DETAIL)

    def to_line_k(self) -> None:
        """Cut back to the Square's frame (LINE_K)."""
        if self.arrow_on:
            self.remove(self.cross_arrow_d)
            self.add(self.cross_arrow)
        self.cut(LINE_K)

    def line_flash(self) -> m.Animation:
        """Light running along the Line across the frame (his World, his Space)."""
        x0, x1 = LINE_K[1][0] - 3.2, LINE_K[1][0] + 3.2
        along = st.polyline([p(x0, LINE_Y), p(x1, LINE_Y)], px=3.0, color=st.EDGE)
        along.set_stroke(opacity=0.9)
        along.set_z_index(st.Z.OVER)
        return m.ShowPassingFlash(along, time_width=0.35, run_time=1.2)

    def play_script(self) -> None:
        king, square = self.king, self.square
        detail = st.Shot(KING_DETAIL[0])
        king_d = CloseVoices(king, KING_DETAIL[0])  # the speaker of his lines at KING_DETAIL
        self.to_detail()
        self.cued("s14.053", ("this motion from left to right.",
                              m.Indicate(self.cross_arrow_d, color=st.EDGE, scale_factor=1.0)),
                  speaker=king_d, label_at=KING_LABEL_AT)
        self.to_line_k()
        ghost = king.hypothetical()
        self.cued("s14.054", ("Nay, that I cannot do,", square.speak(reach=RING_LINE_K)),
                  ("step out of your Line altogether.", m.Succession(
                      m.FadeIn(ghost, run_time=0.2), ghost.animate(run_time=1.2).shift(0.6 * m.UP),
                      m.FadeOut(ghost, run_time=0.4))),
                  speaker=square)
        self.to_detail()
        self.cued("s14.055", ("out of the World?", king.stir()),
                  ("Out of Space?", m.Succession(king.luster_to(1.4, run_time=0.3),
                                                 king.luster_to(1.1, run_time=0.5))),
                  speaker=king_d, label_at=KING_LABEL_AT)
        self.to_line_k()
        self.cued("s14.058", ("Out of your World.", m.AnimationGroup(square.speak(reach=RING_LINE_K),
                                                                     self.line_flash())),
                  ("Out of your Space.", self.line_flash()), speaker=square)
        self.cued("s14.061", ("the true Space.", square.luster_to(1.2, run_time=0.6)))

        # s14.062: the Plane: two axes cross at his center; the cross one goes. The arrow of
        # s14.052 gives way to them (the side arrow of s14.069 rises where it stood).
        c = square.centroid()
        along = seg(c + p(-0.8, 0), c + p(0.8, 0))
        across = seg(c + p(0, -0.8), c + p(0, 0.8))
        quote = self.quote_top("True Space is a Plane; but your Space is only a Line.",
                               ["True Space is a Plane;", "but your Space is only a Line."], LINE_K)
        self.cued("s14.062",
                  ("True Space is a Plane;", m.AnimationGroup(
                      quote, m.Create(along, run_time=1.0), m.Create(across, run_time=1.0),
                      m.FadeOut(self.cross_arrow, run_time=0.8))),
                  ("only a Line.", m.FadeOut(across, run_time=0.8)))
        self.arrow_on = False
        self.to_detail()
        self.cued("s14.063", ("describe it to me in words.", m.AnimationGroup(
            m.FadeOut(along), king_d.voice("bass"), king_d.voice("tenor"))), speaker=king_d,
            label_at=KING_LABEL_AT)
        self.to_line_k()
        side_ticks = m.VGroup(tick_up(0.0, 0.06, 0.11), tick_up(0.0, -0.11, -0.06))
        self.cued("s14.064", ("If you cannot tell your right side from my left,", m.AnimationGroup(
            square.speak(reach=RING_LINE_K), m.Create(side_ticks, run_time=0.6))), speaker=square)
        self.cued("s14.065", ("so simple a distinction.", m.FadeOut(side_ticks, run_time=0.6)))
        self.to_detail()
        self.line("s14.066", speaker=king_d, label_at=KING_LABEL_AT)
        self.to_line_k()
        self.cued("s14.067", ("Alas!", m.AnimationGroup(square.speak(rings=1, reach=RING_LINE_K),
                                                        square.eye_to(0.75))),
                  speaker=square)

        # s14.069, s14.070: the turn of an eye, imagined: his way, and where his side fronts.
        south = self.king_end(1)
        along_arrow = dg.arrow(p(south[0] + 0.03, LINE_Y + 0.1), p(south[0] + 0.5, LINE_Y + 0.1))
        eye_at = p(south[0], LINE_Y + 0.28)
        glyph = dg.eye_glyph(eye_at, facing=EAST, size=0.25)
        # dashed_copy keeps only the strokes; the pupil stays a small STONE dot, as an imagined
        # figure's eye (bible § 1.4), so the dashed almond still reads as an eye
        pupils = [x.copy() for x in glyph.family_members_with_points() if isinstance(x, m.Dot)]
        dashed_eye = m.VGroup(dg.dashed_copy(glyph), *pupils).set_z_index(st.Z.OVER)
        side_arrow = dg.arrow(p(0, LINE_Y + 0.06), p(0, LINE_Y + 0.33), dashed=True)
        self.cued("s14.069",
                  ("When you move straight on,", m.AnimationGroup(
                      square.eye_to(1.0), m.Create(along_arrow, run_time=0.8))),
                  ("turning your eye round", m.Succession(
                      m.FadeIn(dashed_eye, run_time=0.3),
                      m.Rotate(dashed_eye, np.pi / 2, about_point=eye_at, run_time=1.2))),
                  ("your side is now fronting?", m.Create(side_arrow, run_time=0.8)))
        self.cued("s14.070",
                  ("one of your extremities,", m.Indicate(along_arrow, color=st.EDGE, scale_factor=1.0)),
                  ("of your side?", m.Indicate(side_arrow, color=st.EDGE, scale_factor=1.0)))
        self.to_detail()
        self.cued("s14.071", ("Never.", m.AnimationGroup(
            m.FadeOut(dashed_eye, run_time=0.3), m.FadeOut(side_arrow, run_time=0.3),
            m.FadeOut(along_arrow, run_time=0.3))), speaker=king_d, label_at=KING_LABEL_AT)
        side_arrow_2 = dg.arrow(p(0, LINE_Y + 0.02), p(0, LINE_Y + 0.13), dashed=True, shot=detail)
        self.cued("s14.073", ("a man’s inside “front”", king.stir()),
                  ("the direction of his inside?", m.Succession(
                      m.FadeIn(side_arrow_2, run_time=0.3), m.FadeOut(side_arrow_2, run_time=0.6))),
                  speaker=king_d)

    # ── ¶ 21, the exit ───────────────────────────────────────────────────────────────────
    def the_exit(self) -> None:
        king, square, world = self.king, self.square, self.world
        view = self.sight_
        self.cut(EXIT)
        # s14.075: deeds. He glides north with his vertex on the Line, then sinks and turns into
        # the straddle (the p. 70 pose): his cut glows, one side long.
        glide = (STRADDLE[0] - CONV_CENTER[0]) * m.RIGHT
        self.cued("s14.075",
                  ("I will try deeds,", square.speak(rings=1, reach=0.5)),   # his eye at y 720 px
                  ("move gradually out of Lineland", m.Succession(
                      square.animate(run_time=1.6).shift(glide),
                      m.AnimationGroup(world.cut_by_anim(square),
                                       square.animate(run_time=0.5).shift(0.15 * m.DOWN)),
                      m.AnimationGroup(square.turn_by(-np.pi / 4),
                                       square.animate(run_time=1.2).shift(0.35 * m.DOWN)))),
                  ("desire to indicate to you.", m.FadeOut(self.compass, run_time=0.6)),
                  speaker=square, breathe=False)
        # The p. 70 overlay, built for his pose now (set down on the Line), shown at NEAR; its
        # hatching under him (the library's Z.OVER drew a line through his eye), showing
        # through his faint fill
        plate70 = ll.plate_p70(square, world, frame_left=NEAR[1][0] - NEAR[0] / 2)
        plate70.hatching.set_z_index(st.Z.HERO - 1)
        # s14.076 to s14.078a: he rises at a constant speed through three lines and two pauses,
        # until his lower side lies on the Line ("at last moved myself out of his Line").
        t_go = self.predict("s14.076", "move my body out of Lineland")
        t_out = self.predict("s14.078a", "at last moved myself out of his Line")
        rise = self.drift(square, (HALF_SIDE / (t_out - t_go)) * m.UP, duration=t_out - t_go)
        self.cued("s14.076", ("move my body out of Lineland.", rise))
        self.sting("fold_up", gain=-4, at=self.word_time("move my body out of Lineland"))
        cut = world.cut_of(square)
        self.cued("s14.077a", ("As long as any part of me remained", m.AnimationGroup(
            m.Indicate(cut, color=st.EDGE, scale_factor=1.0), self.zoom(*NEAR, run_time=4.0))))
        self.cued("s14.077b", ("I see you still;", m.Indicate(view.pips[0], color=st.EDGE,
                                                              scale_factor=1.25)), speaker=king)
        x0, x1 = NEAR[1][0] - NEAR[0] / 2, NEAR[1][0] + NEAR[0] / 2
        others = self.members_in(x0 - 0.3, x1 + 0.3, king=False)
        self.cued("s14.078a",
                  ("at last moved myself out of his Line,", m.AnimationGroup(
                      m.FadeIn(plate70, run_time=0.6),
                      *(q.animate(run_time=0.6).dim(0.25) for q in others))),
                  ("he cried in his shrillest voice,", m.Succession(
                      m.AnimationGroup(m.FadeOut(plate70, run_time=0.4),
                                       *(q.animate(run_time=0.4).dim(1.0) for q in others)),
                      square.animate(run_time=0.8).shift(0.25 * m.UP))))
        self.cued("s14.078b", ("“She is vanished;", king.luster_to(1.45, run_time=0.25)),
                  ("she is dead.”", king.luster_to(1.0, run_time=0.8)), speaker=king)

    # ── ¶ 21 continued: from outside ─────────────────────────────────────────────────────
    def from_outside(self) -> None:
        king, square, world = self.king, self.square, self.world
        self.cued("s14.079", ("“I am not dead,”", m.AnimationGroup(   # at NEAR his eye at y 625 px
                      square.speak(reach=0.65), king.stir())),
                  ("where I can see things as they are.", self.zoom(*self.WIDE_OUT, run_time=1.8)))
        self.cued("s14.080", ("I can see your Line,", king.luster_to(1.3, run_time=0.6)),
                  ("or inside as you are pleased to call it;", m.AnimationGroup(
                      king.luster_to(1.0), king.stir())))
        # s14.081: the enumeration: the compass, then the callouts outward on both sides, over
        # the line's end and its long pause.
        compass = ll.line_compass()
        self.add_to_screen(compass)
        show_compass = hidden_reveal(compass, run_time=0.5)
        callouts, write = world.callouts(king, count=20, run_time=8.0)
        t_enum = self.rel("s14.081", "whom I will now enumerate,")
        words_end = self.rel("s14.081", "and the interval between each,”", "end")
        over = max(0.0, t_enum + 8.0 - words_end)
        self.cued("s14.081",
                  ("the Men and Women on the North and South of you,", m.Succession(
                      show_compass, m.Indicate(compass, color=st.EDGE, scale_factor=1.1))),
                  ("whom I will now enumerate,", write),
                  pause=max(0.0, 2.5 - over), breathe=False)
        self.cued("s14.082",
                  ("at great length,", m.AnimationGroup(m.FadeOut(callouts, run_time=1.0),
                                                        m.FadeOut(compass, run_time=1.0))),
                  ("“Does this at last convince you?”", m.AnimationGroup(   # his eye at y 790 px
                      square.speak(reach=0.7), king.stir())),
                  breathe=False)
        self.cued("s14.083",
                  ("I once more entered Lineland,", square.animate(run_time=1.2).move_to(STRADDLE)),
                  ("taking up the same position as before.", self.zoom(*EXIT, run_time=1.5)))

    # ── ¶ 23, magic and folly ────────────────────────────────────────────────────────────
    def magic_and_folly(self) -> None:
        king, square, world = self.king, self.square, self.world
        view = self.sight_
        self.line("s14.084a")
        wave = dg.waveform(2.0, width=0.5, height=0.12).move_to(STRADDLE + p(0, HALF_SIDE + 0.16))
        self.cued("s14.084b", ("only one voice", m.Succession(
            m.FadeIn(wave, run_time=0.4), m.Wait(0.8), m.FadeOut(wave, run_time=0.4))),
                  ("not a Man but a Woman", square.eye_to(0.55, run_time=0.6)), speaker=king)
        x0, x1 = EXIT[1][0] - EXIT[0] / 2, EXIT[1][0] + EXIT[0] / 2
        other_line = dg._over(st.dashed(p(x0 + 0.1, LINE_Y + 0.8), p(x1 - 0.1, LINE_Y + 0.8),
                                        px=1.5, color=st.STONE))
        other_motion = dg.arrow(p(0.6, LINE_Y + 0.25), p(0.6, LINE_Y + 1.35), dashed=True)
        self.cued("s14.085",
                  ("another Line besides that which my senses indicate,", m.Succession(
                      m.Create(other_line, run_time=0.8), m.FadeOut(other_line, run_time=0.8))),
                  ("another motion", m.Succession(m.Create(other_motion, run_time=0.6),
                                                  m.FadeOut(other_motion, run_time=0.6))),
                  speaker=king)
        self.line("s14.086", speaker=king)
        self.cued("s14.087", ("vanishing", view.pips[0].animate(run_time=0.4).set_opacity(0.2)),
                  ("returning to sight;", view.pips[0].animate(run_time=0.4).set_opacity(1.0)),
                  speaker=king, pause=0.3)
        callouts, _ = world.callouts(king, count=20)      # set for this frame (EXIT)
        retinue = callouts.in_span(x0, x1)
        self.cued("s14.088", ("some forty of my retinue,", m.Succession(
            m.FadeIn(retinue, run_time=0.4), m.FadeOut(retinue, run_time=0.6))),
                  ("facts known to any child", king.luster_to(1.25, run_time=0.6)), speaker=king)
        self.line("s14.089", speaker=king)
        self.cued("s14.090", ("depart from my dominions.”", m.AnimationGroup(
            king.voice("bass", reach=None), king.voice("tenor", reach=None), king.luster_to(1.4))),
                  speaker=king)

    # ── ¶ 24, the tirade ─────────────────────────────────────────────────────────────────
    def tirade(self) -> None:
        king, square, world = self.king, self.square, self.world
        view = self.sight_
        cut_south = STRADDLE[0] + HALF_SIDE          # the south end of his cut (-1.14)
        # In the straddle his eye stands 36 px above the strip's zone, so his rings end 0.11 u
        # (33 px) from it; at 0.13 u they still touched the zone's top row. `speak` starts each
        # ring at 0.1 u, which would leave them almost nothing to grow, so they are `dg.rings`
        # from his eye with `speak`'s count, timing, and look, starting at 0.09 u, the edge of
        # the eye's glow.
        self.cued("s14.091", ("Furious at his perversity,", square.look_to(eye=1.4, luster=1.3)),
                  ("“Besotted Being!", m.AnimationGroup(dg.rings(square, r0=0.09, r1=0.11),
                                                        ll.dash(cut_south, "both"))))
        self.cued("s14.092", ("the perfection of existence,", ll.dash(cut_south, "both")))
        self.cued("s14.093", ("nothing but a Point!", m.Indicate(view.pips[0], color=st.EDGE,
                                                                  scale_factor=1.3)))
        # s14.094: what he infers: imagined figures in the Plane above, unseen by the King.
        wide = st.Shot(self.WIDE_OUT[0])
        apex = p(-4.2, 1.6)
        arm_a, arm_b = apex + p(0.7, 0), apex + 0.7 * p(np.cos(np.pi / 3), np.sin(np.pi / 3))
        g_angle = m.VGroup(dg._over(st.dashed(apex, arm_a, shot=wide)),
                           dg._over(st.dashed(apex, arm_b, shot=wide)),
                           dg.angle_mark(apex, arm_a, arm_b, radius=0.3, shot=wide))
        ghosts = []
        for kind, at in (("tradesman", (-3.0, 2.4)), ("square", (-1.6, 2.8)), ("pentagon", (-0.2, 2.4)),
                         ("hexagon", (1.2, 1.9)), ("priest", (2.6, 2.6))):
            g = fg.make(kind).move_to(p(*at)).hypothetical()
            g.restroke(wide)
            ghosts.append(g)
        self.cued("s14.094",
                  ("I can see Straight Lines", self.zoom(*self.WIDE_OUT, run_time=1.2)),
                  ("Angles,", m.AnimationGroup(*(m.Create(x) for x in g_angle))),   # each part
                  ("Triangles,", m.Create(ghosts[0])),                                 # alone
                  ("Squares,", m.Create(ghosts[1])), ("Pentagons,", m.Create(ghosts[2])),
                  ("Hexagons,", m.Create(ghosts[3])), ("and even Circles.", m.Create(ghosts[4])))
        # s14.095: the completion: a copy of the King's segment rises by its own length and
        # leaves a dashed square behind it.
        a, b = self.king_end(0), self.king_end(1)
        copy = dg._over(st.dashed(a, b, px=1.5, color=st.STONE))
        sweep_anim, swept = dg.sweep(copy, K * m.UP, wakes=2, luminous=False, dashed=True,
                                     run_time=1.5)
        self.cued("s14.095",
                  ("Why waste more words?", m.AnimationGroup(
                      *(m.FadeOut(x, run_time=0.6) for x in g_angle),
                      *(m.FadeOut(g, run_time=0.6) for g in ghosts))),
                  ("the completion of your incomplete self.", m.Succession(
                      m.FadeIn(copy, run_time=0.25), sweep_anim)))
        # s14.096: a Line of Lines: hatching fills him from the bottom up, under his edge and
        # eye (as the p. 70 overlay's)
        hatch = ll.hatching(square)
        hatch.set_z_index(st.Z.HERO - 1)
        quote = self.quote_top("You are a Line, but I am a Line of Lines, called in my country a Square",
                               ["You are a Line, but I am a Line", "of Lines, called in my country a Square"],
                               self.WIDE_OUT)
        self.cued("s14.096", ("You are a Line,", quote),
                  ("a Line of Lines,", m.LaggedStart(*(m.Create(h) for h in hatch.bottom_up()),
                                                     lag_ratio=0.05, run_time=1.0)),
                  ("called in my country a Square:", m.AnimationGroup(
                      m.FadeOut(swept, run_time=0.8), m.FadeOut(copy, run_time=0.8))),
                  pause=0.3)
        # s14.097: superiority, then its limit: the great Nobles far above.
        nobles = []
        for kind, at in (("hexagon", (-2.6, 2.7)), ("polygon:12", (-0.8, 3.0)), ("polygon:20", (1.0, 2.6))):
            g = fg.make(kind).move_to(p(*at)).hypothetical()
            g.restroke(wide)
            nobles.append(g)
        self.cued("s14.097", ("infinitely superior", square.luster_to(1.35, run_time=0.5)),
                  ("the great Nobles of Flatland,", m.AnimationGroup(
                      m.LaggedStart(*(m.Create(n_) for n_ in nobles), lag_ratio=0.25, run_time=1.2),
                      square.luster_to(1.0, run_time=1.2))),
                  ("enlightening your ignorance.”", m.AnimationGroup(
                      m.FadeOut(hatch, run_time=1.0), *(m.FadeOut(n_, run_time=1.0) for n_ in nobles))))

    # ── ¶ 25, the charge, the war-cry, the bell ──────────────────────────────────────────
    def charge_and_bell(self) -> None:
        king, square, world = self.king, self.square, self.world
        exit_shot = st.Shot(EXIT[0])
        lo = STRADDLE + p(HALF_SIDE, -HALF_SIDE)
        hi = STRADDLE + p(-HALF_SIDE, HALF_SIDE)
        diagonal = dg._over(st.dashed(lo, hi, px=1.5, color=st.STONE, shot=exit_shot))
        self.cued("s14.098",
                  ("the King advanced towards me", m.AnimationGroup(
                      self.zoom(*EXIT, run_time=1.2),
                      relit(king, exit_shot, shift=0.4 * m.LEFT, run_time=1.5),
                      king.voice("bass"), king.voice("tenor"))),
                  ("pierce me through the diagonal;", m.Succession(
                      m.Create(diagonal, run_time=0.5), m.Indicate(diagonal, color=st.EDGE, scale_factor=1.0))),
                  pause=0.3)
        # s14.099: the war-cry rises; above, the imagined army and its artillery.
        iso_rows = ll.ghost_ranks("soldier", rows=5, cols=24, area=(-4.2, 0.2, 2.2, 0.95))
        gun_rows = ll.ghost_ranks("pentagon", rows=2, cols=10, area=(-4.2, 1.05, 2.2, 1.45))
        d99 = (self.rel("s14.099", "the artillery of a thousand Pentagons.", "end")
               - self.rel("s14.099", "a multitudinous war-cry,"))
        self.cued("s14.099",
                  ("a multitudinous war-cry,", world.war_cry(d99, start_rate=6.0, end_rate=24.0)),
                  ("a hundred thousand Isosceles,", m.LaggedStart(
                      *(m.FadeIn(r, shift=0.2 * m.UP) for r in iso_rows), lag_ratio=0.2, run_time=1.6)),
                  ("the artillery of a thousand Pentagons.", m.AnimationGroup(
                      m.LaggedStart(*(m.FadeIn(r, shift=0.2 * m.UP) for r in gun_rows),
                                    lag_ratio=0.3, run_time=1.2),
                      king.animate(run_time=2.0).shift(0.1 * m.LEFT))))
        # The war-cry swells from "a multitudinous war-cry" (fade 10, then +6 over 15 s) under
        # the words, ducked 17 dB while they are spoken, and the music rises 2 dB, not 6: the
        # cue sheet's levels left the voice only 2.5 LU over them in s14.100 (check_mix asks 15).
        t_cry = self.word_time("a multitudinous war-cry")
        self.bed("warcry", fade=10, depth=17, at=t_cry)
        self.bed_gain("ambience", 6, ramp=15, at=t_cry)
        self.bed_gain("music", 2, ramp=4, at=t_cry)

        # s14.100: the morning set, built in place before the line (the cut needs no camera
        # move): the Square's bedroom at EXIT's center, on the ground, hidden until the bell.
        ground = fw.Ground(lift=8.0)
        self.add_to_screen(ground)
        ground.set_opacity(0.0)
        bedroom = np.array(fw.SquareHouse.ROOMS["bedroom"], float)
        house = fw.SquareHouse(EXIT[1] - p(bedroom[0], bedroom[1]))
        morning = fg.character("square", heading=NORTH, eye=0.15)
        morning.shift(house.room("bedroom") - morning.centroid())
        d100 = self.rel("s14.100", "breakfast-bell") - self.rel("s14.100", "Spell-bound and motionless") - 0.05
        cut = self.cut_now(world, square, world.cut_of(square), *iso_rows, *gun_rows, diagonal,
                           self.sight_, fade_in=[house])
        # the morning Square comes in a one-frame step: under cut_now's 1 s fade his eye's
        # opening, begun while the fade still drove him, waited and landed at once at its end
        self.cued("s14.100",
                  ("Spell-bound and motionless", m.AnimationGroup(
                      square.look_to(eye=1.0, luster=1.0),
                      world.war_cry(d100, start_rate=24.0, end_rate=40.0))),
                  ("the King came closer,", king.animate(run_time=2.0, rate_func=m.rush_into)
                   .shift(0.30 * m.LEFT)),
                  ("breakfast-bell", m.AnimationGroup(
                      cut, ground.animate(rate_func=st.HARD).set_opacity(1.0),
                      m.FadeIn(morning, rate_func=st.HARD, run_time=1 / 30),
                      delayed(0.3, morning.eye_to(1.0, run_time=0.8)))),
                  breathe=False)
        t_bell = self.word_time("breakfast-bell")
        self.silence(fade=0.05, at=t_bell)
        self.sting("bell", at=t_bell)
