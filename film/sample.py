"""The sample scene: the library end to end, in two parts of a fake section (docs/library.md).

Its lines are `tests/lines/t02.json` ("Section two. Of Samples."), a section that is not in the
film: every line but its title is a real line of the book (s02.018, s02.019a, s02.019b,
s04.010a, s16.088, s16.089, s02.001, s02.007, s02.017, s15.006), so the voice cache already
holds them. The parts:

    "parts": [{"scene": "SampleA", "first": "t02.000", "last": "t02.006"},
              {"scene": "SampleB", "first": "t02.007", "last": "t02.010"}]

What it shows: the section card with its title read over the card phrase (`part_open`); a
house drawn in, with a diagram on it (letters and an angle); a Woman and the Square walking to
their doors, turning first; the sight strip on one line; a speaker label beside the Sphere's
section and another beside the Square; a music bed through ScoreMixin carried across the part
join (`bed(..., carry=True)` in both parts); a later part opening from the bare ground; the
compass in the screen layer; a pan and a zoom; a footnote with its dagger; the fade to black.

Draft:  python tools/draft.py --file film/sample.py --section t02 --lines tests/lines SampleA
Final:  python tools/render_film.py --file film/sample.py --section t02 --lines tests/lines
Join:   python tools/join_film.py --file film/sample.py --section t02 --lines tests/lines -o build/sample.mp4
Mix:    python tools/check_mix.py --renders   (or tools/check_mix.py SampleA with the same --lines)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import manimgx as m

from flatland import diagram as dg
from flatland import figures as fg
from flatland import lines as _lines
from flatland import music as _music
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_STREET
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

# The sample's lines live with the tests' (a fake section, not a film section).
_lines.LINES_DIR = Path(__file__).resolve().parent.parent / "tests" / "lines"
_lines.load.cache_clear()
_music._title_texts.cache_clear()

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi


class SampleA(FlatScene):
    """¶ 1 and ¶ 2: the house of p. 15 and its doors; a Woman seen side-on; the Sphere asks."""

    section = "t02"
    start_width = st.HOUSE
    start_center = (0.0, 0.4)

    def construct(self) -> None:
        self.part_open()                                    # card_flat, the card, the title read
        self.bed("bed_women", carry=True)                   # fades in 3 s, ducked, carried to SampleB

        # ¶ 1  The house drawn in; its roof lettered as on p. 15; the two doors.
        house = world.House(p(0.0, 0.6))
        n, w, sw, se, e = house.vertices()
        square = fg.character("square", heading=EAST).move_to(p(-7.4, -2.2))
        wife = fg.Woman(heading=WEST).move_to(p(7.4, -2.2))
        self.line("t02.001", m.Create(house, run_time=2.0), cues=("five-sided or pentagonal",))
        roof = dg.letters([w, n, e], ["R", "O", "F"], center=house.center_point)
        apex = dg.angle_mark(n, w, e, radius=0.55, label=dg.degrees(108))
        self.line("t02.002", m.FadeIn(roof, lag_ratio=0.3), m.FadeIn(apex),
                  cues=("RO, OF", "the roof"))
        self.add(square, wife)
        self.line("t02.003",
                  wife.walk_to(house.outside("women", distance=0.9), sway="tick"),
                  square.walk_to(house.outside("men", distance=1.1)),
                  m.ShowPassingFlash(dg.segment(sw, se, px=4.0, color=st.EDGE), time_width=0.6),
                  cues=("a small door for the Women", "a much larger one for the Men",
                        "usually doorless"))

        # ¶ 2  Cut: the Square and a Woman in the open; the strip shows what he sees as she
        # turns her side to him.
        self.clear_shot()
        self.shot(p(0.0, 0.0), st.ROOM)
        square = fg.character("square", heading=EAST).move_to(p(-3.0, -0.6))
        lady = fg.Woman(heading=WEST).move_to(p(2.6, -0.6))  # her eye toward him: a bright point
        self.add(square, lady)
        strip = self.sight(square, world=[lady], fog=FOG_STREET, label="the Square's view")
        self.line("t02.004", strip.show(), lady.turn_to(NORTH),
                  cues=("When her side", "turned towards us"))
        self.play(self.unsight(), run_time=0.6)
        sphere = fg.character("sphere").move_to(p(0.0, 2.2))
        self.line("t02.005", sphere.appear(), speaker=sphere, cues=("a straight Line",))
        self.line("t02.006", square.turn_to(NORTH), speaker=square)   # pause 2.0: the join
        self.part_close()


class SampleB(FlatScene):
    """¶ 3 to ¶ 5: the compass over a street; the trees; back to the houses; a footnote."""

    section = "t02"
    start_width = st.STREET
    start_center = (-558.0, 70.0)                           # the Square's street (bible § 3.3)

    def construct(self) -> None:
        self.bed("bed_women", carry=True)                   # continues SampleA's bed from 0 s
        self.add(world.TOWN.build((-590, 50, -545, 92), detail="plan"))   # open ground east
        square = fg.character("square", heading=NORTH).move_to(p(-549.0, 66.0))  # his street
        self.add(square)
        self.part_open()                                    # 0.6 s from the bare ground
        compass = world.compass()                           # laid out in screen units
        self.add_to_screen(compass)                         # after part_open: over the veil
        self.beat(0.5, m.FadeIn(compass, run_time=0.5))     # 1.1 s of picture before the first line

        # ¶ 3  The four points: the camera travels along the street (one move per line).
        self.line("t02.007", self.pan(p(-549.0, 66.0), run_time=4.0),
                  square.turn_to(EAST), cues=("four points of the compass", "East"))

        # ¶ 4  Trees in the open ground to the east; then back to the houses: a zoom.
        trees = m.VGroup(*(world.tree(p(-544.5 + 2.8 * k, 64.0 + 0.9 * (k % 2)), height=2.6,
                                      seed=k) for k in range(3)))
        self.line("t02.008", m.FadeIn(trees, lag_ratio=0.3), cues=("the trunks of the trees",))
        self.line("t02.009", self.zoom(st.ROOM, square.centroid()),
                  cues=("let me return to our houses",))

        # ¶ 5  A footnote: the dagger shows by itself while it is read.
        self.line("t02.010", square.turn_to(NORTH))
        self.part_close()                                   # the section's last part: to black
