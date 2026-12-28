"""The end credits (bible § 7.6, as amended by docs/rulings.md 6; docs/sound.md § 3.3, "END").

After S22B's tailpiece and its fade to black: 2 s of black, then the credits' column crawls up the
screen, centered, on black, over the `credits` feature (a suite of the worlds, 180 s from 0.5 s);
the scene ends 2 s after the cue's file ends, at 182.5 s. The column is the library's
(`cards.credits()`, the approved style frame `review/lib_credits.png`): *Flatland: A Romance of
Many Dimensions*, by A Square (Edwin A. Abbott), London: Seeley & Co., 1884; read unabridged, in
American spelling; voices by Kokoro, run offline, with each character who speaks in the line files
and its voice from `flatland/cast.py`; animated with ManimGX 0.1.1; set in New Computer Modern;
music synthesized in code. Nothing else is written, so no name appears that the book, the cast
file, or the software does not supply.

Timing. The column is 19.6 screen units tall. Its top meets the frame's bottom edge at 2.0 s, and
it rises at a constant rate until its last row leaves the top edge at 178.5 s, as the suite's last
tone (the D5 passing into the Pointland tone, docs/sound.md § 4.10) dies away. That is 27.6 u in
176.5 s, or 0.156 u/s; the crawl runs on 0.1 u further at that rate (to 179.13 s), then black and
silence hold to the end. Bible § 7.6's 0.5 u/s would carry the column past in 55 s and leave two
minutes of black under the music. Ruling 6 times the crawl to the 180 s cue (sound is
authoritative), so the rate yields, and the approved column keeps its spacing. Each block then
passes the frame's middle during a movement of the suite (scene times, 0.5 s after the same
moments in the file): the title at 29 s (the Flatland theme), "voices" at 54 s and the Sphere at
66 s (Spaceland), the cast's end at 122 s and "pictures" at 131 s (Lineland), "music" and
"synthesized in code" at 148 and 152 s (the theme's last strain), which leaves with the last tone.

The crawl is the camera moving down a still column, the same picture as the column rising past
a still camera on a ground without a lift (`lift = 0`: the `POINT_VOID` background alone), so
`manimgx inspect` reads the rows crossing the frame's edges as a moved camera's partial view of
one group, which a crawl is, and not as text cut off. It is one linear tween of the frame: no
updater, no breathing (the crawl is the motion; the frame is never still for long), no restroke
(the width never changes).

Draft:  python tools/draft.py Credits          (a frame every 10 s; -t 2.5,30,152,178,end)
Mix:    python tools/check_mix.py Credits
Final:  python tools/render_film.py --only Credits
"""

from __future__ import annotations

from fractions import Fraction

import manimgx as m

from flatland import cards, music
from flatland import style as st
from flatland.scene import FlatScene

m.config.frame_rate = 30
m.config.simulation_rate = 30

MUSIC_AT = 0.5  # the `credits` feature starts here (docs/sound.md § 3.3)
CUE = music.lookup("credits").seconds  # its file's length, 180 s (docs/sound.md § 2.3)
AFTER = 2.0  # the scene ends this long after the file's end (docs/sound.md § 3.3)
BLACK = 2.0  # black before the crawl (bible § 7.6)
# the last row leaves the top edge 2 s before the file ends (178.5 s), as the suite's last tone,
# its final D5 fading over the file's last 10 s, dies away
EXIT = MUSIC_AT + CUE - 2.0
CLEAR = 0.1  # the crawl goes on until the last row is this far past the edge (screen units)
CLOSE = 1.0  # part_close's fade to black, the last part's (bible § 9)


class Credits(FlatScene):
    """The end credits: the library's column crawls up over the `credits` suite, on black."""

    background = st.POINT_VOID  # S22B ends in this black; so does the approved style frame
    lift = 0.0  # no ground lift: the background shows
    start_width = st.ROOM  # 14.222: a world unit is a screen unit, as the column is laid out
    start_center = (0.0, 0.0)

    def construct(self) -> None:
        self.bed("credits", at=MUSIC_AT)  # a feature, level 0, no ducking (no one speaks)

        column = cards.credits()  # top row's baseline at the origin, centered, screen units
        top = float(column.get_top()[1])
        bottom = float(column.get_bottom()[1])
        edge = cards.SCREEN.height / 2  # 4.0: the frame's top and bottom edges
        column.shift((-edge - top) * m.UP)  # its top on the frame's bottom edge
        self.add(column)
        travel = (top - bottom) + 2 * edge  # until its last row leaves the top edge
        rate = travel / (EXIT - BLACK)  # 0.156 u/s, constant

        # on a little further at the same rate, so the last row ends clear of the edge (and of
        # the closing veil's edge, which `manimgx inspect` would read as a line through it).
        # Exact rational times (the crawl a whole number of frames at 15 and 30 fps, the hold
        # one at 30 fps; the scene's 182.5 s is itself half a frame at a draft's 15 fps), so no
        # float residue leaves the clock a sliver past a frame and the score's closing frame
        # is not cut.
        run = Fraction(round((travel + CLEAR) / rate * 15), 15)  # 177.13 s
        end = Fraction(MUSIC_AT) + Fraction(CUE) + Fraction(AFTER)  # 182.5 s
        hold = end - Fraction(CLOSE) - Fraction(BLACK) - run  # 2.37 s

        self.beat(BLACK, breathe=False)
        crawl = self.camera.frame.animate(run_time=float(run), rate_func=m.linear).shift(
            rate * float(run) * m.DOWN)
        self.beat(0.0, crawl, breathe=False)
        self.beat(float(hold), breathe=False)  # black: the last tone's whisper, then silence
        self.part_close()  # the film's last part: 1.0 s to black (already black)
