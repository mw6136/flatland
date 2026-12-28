# The Flatland library: a guide for scene authors

The one guide to writing a part of the film on `flatland/`, as the library stands after library
pass 2 (December 26, 2026). The contract is the bible ([§ 11](bible.md#11-the-library-contract):
every public name, signature, and return type) and the sound plan
([sound.md § 8](sound.md#8-api-for-scene-authors)); this guide says how to use them, what each
costs, and what to avoid. The director's rulings ([docs/rulings.md](rulings.md)) stand over both.
`film/sample.py` is a working two-part example, and the template of
[bible § 12](bible.md#12-scene-file-template) is the model of a real section file. Read
[bible § 8](bible.md#8-camera), [§ 9](bible.md#9-rhythm-and-transitions), and
[§ 13](bible.md#13-performance-and-render-settings), your section's script (`script/sNN.md`), its
cue sheet ([sound.md § 3.3](sound.md#33-scene-by-scene)), and [§ 17](#17-where-the-build-departs-from-the-scripts)
below, which lists what to write differently from your script, first.

Contents: [1](#1-a-scene-file) a scene file · [2](#2-speaking-the-book) speaking the book ·
[3](#3-sound) sound · [4](#4-the-camera) the camera · [5](#5-the-screen-layer) the screen layer ·
[6](#6-how-animations-play) how animations play · [7](#7-figures) figures ·
[8](#8-the-world) the world · [9](#9-sight) sight · [10](#10-diagrams) diagrams ·
[11](#11-color) color · [12](#12-lineland) Lineland · [13](#13-pointland-and-spaceland) Pointland and
Spaceland · [14](#14-cards-and-text) cards and text · [15](#15-costs) costs ·
[16](#16-gotchas) gotchas · [17](#17-where-the-build-departs-from-the-scripts) where the build
departs from the scripts · [18](#18-drafting-and-checking) drafting and checking ·
[19](#19-what-stays-in-scene-code) what stays in scene code.

Conventions: `fg` = `flatland.figures`, `dg` = `flatland.diagram`, `st` = `flatland.style`,
`p` = `st.p`, `ll` = `flatland.lineland`, `pl` = `flatland.pointland`, `sp` = `flatland.space`,
`DEG = np.pi / 180`, `H(x, y)` = the Square's house center + `p(x, y)`. Every library function
returns mobjects or animations and plays nothing; only the scene's verb methods play.

## 1. A scene file

A section's parts live in `film/<stem>.py` (`film/s04.py`; `s00_front` is `film/s00.py`,
`s12b_part2_title` is `film/s12b.py`, the credits `film/credits.py`), one class per part, named
as the line file's `parts` name it. Part names must be unique within a file.

```python
"""§ 4, Concerning the Women. (the docstring says what each part shows)"""

from __future__ import annotations

import numpy as np
import manimgx as m

from flatland import cards, chroma
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_STANDARD, FOG_STREET, Eye, Thing
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180

class S04A(FlatScene):
    section = "s04"                 # the line file's stem
    start_width = st.ROOM           # the first shot's frame width (a shot name of bible § 0)
    start_center = (0.0, 0.0)

    def construct(self) -> None:
        self.part_open()                            # the card, its title read over card_flat
        self.bed("bed_women", carry=True)           # the cue sheet's bed, carried to S04B
        soldier = fg.make("soldier", heading=EAST).move_to(p(-2.4, 0.9))
        self.line("s04.001", soldier.appear(), cues=("Triangles of the Soldier class",))
        ...
        self.part_close()                           # refuses if a line was not spoken

class S04B(FlatScene):
    section = "s04"
    start_width = st.STREET

    def construct(self) -> None:
        self.bed("bed_women", carry=True)           # continues S04A's bed from 0 s
        self.add(world.TOWN.build((-590, 50, -526, 92), detail="plan"))  # the world first,
        self.part_open()                            # then 0.6 s from the bare ground,
        self.beat(0.5)                              # and at least 1.0 s before the first line
        ...
        self.part_close()                           # the section's last part: to black
```

Base classes ([bible § 11.11](bible.md#1111-flatlandscenepy)):

| Class | For | Notes |
| --- | --- | --- |
| `FlatScene` | every 2D part | ground with its lift; `lift = 3.0` in § 21 and § 22 |
| `TiltScene` | a part that ever tilts (§ 17's lift; the last shots of § 21 and § 22) | a `ThreeDScene` identical to 2D at phi 0; `tilt`, `flatten`, `lift(mob, h)`, `cover`, `cut_to`; `flat_preview` for `inspect` |
| `SpaceScene` | Spaceland (§ 18, § 19) | rig and sheet built in `setup` (`sheet_size`, `sheet_center`, `sheet_town`, `sheet_detail`, `sheet_overlay`); play `self.sheet.reveal()` as the camera tilts; `land`, `bloom_to` |
| `LineScene` | Lineland (§ 13, § 14) | `self.world` (a `LineWorld`) is built in `setup`, not added |
| `PointScene` | a Pointland frame | `POINT_VOID`, POINT width (§ 20 itself is two `FlatScene`s, ruling 13) |
| `PrologueScene` | the front matter | 3D, unlit, `become_ground()` for the last shot |

A `tear_down` override must call `super().tear_down()` last, after its final play, so the score
sees the whole scene (and a reverb tail still ringing is held, § 2).

## 2. Speaking the book

- `self.line(id, *animations, cues=(), pause=None, breathe=True, speaker=None, label_at=None)`
  speaks the part's next line and waits its pause. Lines go in order and whole; a title line is
  spoken only by `part_open`. It returns the line's `Speech`.
- With `cues`, give one animation per cue phrase, in order; each starts on its phrase and lasts at
  least as long as its words (a longer `run_time` runs on, and holds the line). Without cues every
  animation spans the line. Cue phrases are the line's exact words (`flatland.lines.cue`).
- **All of a line's animations are made before it is spoken.** A zoom sets the shot only when it
  ends, so anything that first shows after a zoom inside its own line is built for the shot it is
  read in: pass `shot=st.Shot(w)` (text, diagrams, voices, quotations; § 10, § 12, § 14).
  Animations themselves read the figures they act on when they begin (§ 6).
- A line's play also carries the breathing drift (none if a camera move is among its animations or
  `follow` runs), its speaker label (`label_at`: `"beside"` the speaker, default; `"screen_ll"`,
  `"screen_lr"`, or a world point; in a `SpaceScene`, or a tilted `TiltScene`, the screen layer's
  lower left; *I.* goes beside the Square; at least 1.2 s on screen), the dagger for a footnote,
  and the speaker's rings when `speaker` is not the narrator (`speaker` is anything with `speak()`:
  a figure, a Linelander, the Monarch).
- **Ruling 23b, the reverb hold.** The Sphere, his unseen voice, the Point, Pantocyclus, the herald,
  and the crowd carry a synthetic room whose tail (1.6 to 3.3 s) is part of each clip. A line holds
  the scene only until its last word ends plus 0.35 s (`scene.HOLD`), or until its animations end
  if later; the library splits the speech, plays the head, and adds the tail as a plain sound at the
  head's end, so the tail makes no caption, ducks nothing, and rings on under the pause and the next
  line. Narrator lines (tails under 0.35 s) are unchanged. Scene authors change nothing; just do not
  time a picture to a reverberant clip's full length. `tear_down` holds the last frame while a tail
  still rings.
- `self.lines_until(id)` speaks the rest of a passage over the visual idea already playing;
  `self.beat(seconds, *animations)` plays without narration; `self.say(script, *animations)` speaks
  text outside the line files (bracketed spans; the hold applies).
- `self.predict(id, phrase=None, *, edge="start")` is the scene time a phrase of an unspoken line
  will be said if the lines from the cursor on are spoken back to back with their file pauses, each
  counted for its hold; a line whose animations outlast its words, or a `pause=` you give, moves
  what follows (predict after it). `self.time_of(id, phrase)` gives it for a line already spoken as
  spoken, for a later one as `predict` does. `self.word_time(phrase)` is the time a phrase of a
  spoken line was said (for `at=` of a long sound).
- `self.quote(text, *, at=None, size=52, width=9.0, lines=None, shot=None)` (a cue's animation)
  fades a key quotation in; it fades out by itself 1 s after the line, without lengthening it. At
  most two lines of 40 characters (it refuses more); `lines=` chooses the break; `at=None` is the
  upper middle of the frame as it is when `quote` is called (give `at` when the line moves the
  camera first, and after a `cut_to` written as a statement); `shot=` sizes it for a shot a zoom
  of its line reaches ([bible § 7.7](bible.md#77-quotations-labels-letters-the-dagger)).
- Part joins: the last line of a part that is not the section's last has a 2.0 s pause in the line
  file, and every later part opens with at least 1.0 s of picture (`part_open` gives 0.6 s, add a
  `beat(0.5)`). Build the world before `part_open`, which fades it in from the bare ground (and
  any screen-layer members already added with it); add later screen-layer things after it.
- `part_open(card=None)`: a section's first part stings its card phrase (sound.md § 2.3) unless one
  was stung at that moment; `card=""` plays none, `card="card_line"` that one. `part_close(to=
  "auto")` refuses if a line of the part was not spoken; it fades to black after the section's
  last part, else to the ground (`to="black"`, `"ground"`, `"none"` force it). A ground faded to a
  flat color (`self.ground.fade_to`, § 8) is the color the part opens from and closes to.

## 3. Sound

Sound follows [sound.md § 8](sound.md#8-api-for-scene-authors) (Appendix C ruling 1).

- Beds and features, ducked under speech: `self.bed(name, *, layer=None, gain=0.0, depth=None,
  fade=None, at=None, pan=None, offset=0.0, hit_at=None, carry=False, then=None, overlap=None)`.
  A new cue on a busy layer crossfades. `carry=True` in a part and in the part after it continues
  the loop sample-exact across the join ([sound.md § 7.3](sound.md#73-scene-edges-and-part-joins)).
- `self.bed_gain(layer, dB, ramp=2.0)`, `self.bed_stop(layer, fade=2.5)`, `self.silence(fade=1.5)`.
- Stings, cards, and one-shot effects, never ducked: `self.sting(name, *, at=None, hit_at=None,
  gain=0.0, pan=None)`. For an effect longer than about 1 s, place it after the line with
  `at=self.word_time("words")` (inside a cue it would hold the line open until it ends). Short
  sounds (`sfx.tap()`, `sfx.chirp(x)`, `sfx.effect("door")`, `sfx.section(...)`) may be a cue's
  animation.
- Figures make no sound unless asked (ruling 2): `feel`, `feel_round`, `shatter`, and `transfix`
  take `sound=True`, `peace_cry` takes `hum=True`; the cue sheet places taps, snaps, and the
  Peace-cry bed. A Woman in public sways in every section (`Woman.swaying`, ruling 1), but the hum
  is heard only where sound.md places it (§ 4, § 19).
- Never use `ManimGX`'s `Sound.duck` under narration (it pumps). `FLATLAND_MISSING=silent` drafts a
  scene before its cues exist; the final render must not need it.
- Every cue and effect exists in `music/` and `sfx/` (`python tools/render_score.py --list`).

## 4. The camera

- `self.shot(center, width)` cuts (and restrokes everything). `self.pan(center, *, run_time=None,
  rate_func=None)`, `self.zoom(width, center=None, *, run_time=None, restroke=True,
  rate_func=None, log=False)`, and `self.frame_on(*mobjects)` return moves to give a line or a beat.
  Pans go at most a quarter of the frame's width a second; zooms more than ×4 should be cuts (the
  scene warns). `rate_func` replaces `smooth` (`m.rush_into` stops short); `log=True` moves the
  width geometrically (halfway in time is the geometric mean: § 22's ×256). A move starts from the
  frame as it is when it begins, so a zoom built for a line after a cut lands on its own center.
- **Give a line one camera move** (a zoom with a center is one move; two moves on one frame
  compose additively). A zoom restrokes every styled mobject in its play, those the play brings in
  included (from the moment they come in), and when a play that changed the frame's width ends,
  everything is restroked for the new shot, so no stroke rests at a half-done width (§ 6).
- `self.follow(target, *, lag=0.5, deadzone=0.3)` and `self.unfollow()` (an updater: frame by
  frame). `self.view_rect()` is the frame's rectangle now (`fg.Crowd.random(area=...)`,
  `chroma.drain(top=y1, bottom=y0)`).
- `self.clear_shot(*keep)` at every cut that changes place: it detaches every strip, stops rain,
  following, and drifts, clears updaters, and removes everything else (the ground, the frame, a
  `TiltScene` cover, and 3D lights and sheet stay). A kept swaying Woman is stood straight first
  (call `w.swaying(...)` again after the cut); a kept `Rain` and a kept hypercube, swept cube, or
  `sphere_through` (drawn by their updaters) keep their updaters. A styled thing added after a cut
  that it was not restroked by needs `self.add(x.restroke())` (a Lineland Line alone, § 12).
- `self.drift(mob, velocity, *, duration)` (an instant animation for a cue) moves `mob` by exactly
  `velocity × duration` over `duration` seconds of scene time, through lines and pauses (an
  updater; never tween the drifting mobject); `self.stop_drift(mob)` ends it. `self.cut_now(
  *fade_out, fade_in=())` is a hard cut on a word (ruling 7: only s14.100's "breakfast-bell"): the
  `fade_out` mobjects vanish and the `fade_in` ones appear on the cue's first frame, and every
  attached strip is detached (pass strips themselves, not inside a group). `style.HARD` is its step
  rate function.
- **3D.** In a `TiltScene`, `zoom`, `shot`, `cut_to(width=)`, and `land` scale the frame as in 2D:
  "width w at C" in the scripts is the visible frame width w (ruling 26). `tilt()` and `flatten()`
  are camera moves usable in a line. `self.cut_to(*, phi=None, theta=None, focal=None,
  frame_center=None, width=None)` is an instant camera change: written as a statement (before the
  first frame, between lines) it lands as the next line, beat, or play begins, and that line's
  breath, label, zooms, and pans follow it; given to a cue it lands on the cue's first frame (several
  on one line's cues land in turn: "Down! down! down!"). Inside a line whose label shows in the
  screen layer, a change of width leaves the label at its old size: cut between lines there.
- `TiltScene.cover(color=None, opacity=1.0, *, run_time=0.6)` tweens one full-frame path at z 19
  (pinned): the only way to fade a 3D frame. `color=None` keeps the cover's color (`SPACE_VOID`
  for a new one), so `self.cover(opacity=0)` uncovers a black cover in black; screen-layer members
  at z 20 or more draw over it (labels 22, the dagger 23, the strip 20 to 22). `run_time=0` is a
  cut (written as a statement, it lands as the next play begins). There is one cover: a flash over
  a black cover is a second rectangle, `flash = self.veil(st.EDGE, 0.0, z=20)`. `clear_shot` keeps
  the cover, so a cut made in black stays unseen.
- `SpaceScene.land(center, width, *, lift=8.0)` (a statement) sets the camera straight down, the
  frame at `center` with visible `width`, the sheet taken away, a standard ground under the
  drawing: the frames that follow are a `FlatScene`'s to the pixel. Do it under a cover.
  `SpaceScene.bloom_to(value, *, run_time=1.0)` tweens the camera's bloom (a procedure).
  `self.background_to(color, *, run_time=1.0)` the camera's background (a procedure; the ground's
  lift or a sheet hides it).
- **The flat preview.** `TiltScene.flat_preview = True` (or `FLATLAND_FLAT=1`) builds a
  `TiltScene` as a 2D scene, so `manimgx inspect` checks its flat stretches (`tilt`, `flatten`,
  `lift` become waits; `cut_to` keeps center and width). Use `tools/flat_check.py` (§ 18);
  `render_film` never renders a preview.

## 5. The screen layer

Things that stay put on screen (labels, the dagger, the compass, the sight strip, counters) go in
the screen layer with `self.add_to_screen(*mobjects, live=None)`, laid out in screen units (a frame
14.222 × 8 centered on the origin; build their text with `shot=cards.SCREEN`); the scene places
them for the frame as it is.

- *Static* members ride every pan, zoom, and breath of the frame. *Live* members, those that change
  by themselves while lines play (the sight strip, `LineSight`, a still strip, a `Counter`, an
  `AngleCounter`, a `Tally`, a counting `Courtesy`, a `ChordChart`), are kept out of the frame's
  family and carried with it by the scene; a frame tween would undo their changes. `live=None`
  chooses the live layer when the mobject or any member of its family is live, so a group holding
  a counter and its caption goes live whole; pass `live=True` for anything else an updater or a
  procedure changes.
- `m.FadeOut`, `m.Uncreate`, `self.remove`, and `self.remove_from_screen(mob)` all take a member out
  of its group, at any depth, without splitting the frame's family (the old rule against removers
  is lifted). A member must lie inside the frame (in 2D the scene refuses one outside it).
- The compass (`world.compass()`, or `ll.line_compass()` in Lineland) and the dagger share the top
  right corner; the dagger moves left of the compass by itself.
- `self.veil(color, opacity=0.0, *, z=40)` is a full-frame rectangle in the screen layer;
  `self.blind(on=True, *, run_time=1.2)` a `GROUND` rectangle at z 19 over the plan and under the
  strip's backing (the strip holds alone: "in the mind"). `self.remove_from_screen(self.ground)`
  takes the ground's lift away (S22B from s22.047a: the black void round the sheet).
- In 3D the screen layer is pinned and drawn over the world by z-index, then in add order.

## 6. How animations play

A play is computed in one batch (a *pure tween*) unless something in it runs frame by frame: an
updater anywhere in the scene, a *procedure* (sets its mobjects each frame), an *instant* (acts
once when it begins, starting or ending an updater), or a tween whose figure moves earlier in the
same play. Frame-by-frame costs about 0.15 ms per animated leaf a frame
([bible § 13.1](bible.md#131-what-costs-on-this-machine)). Each entry below says which it is.

- **A camera move that waits for its cue.** A line (or `say`) whose pan or zoom begins on a later
  cue is computed frame by frame: the library adds a no-op procedure to its play
  (`FlatMixin._frame_by_frame`). In one batch, every part begins at the play's start, and while
  the move waited `ManimGX` laid the static screen layer (the ground's lift, the compass, readouts)
  out where the move would end, so bare background showed until the move began (the final
  render's s04.017 for 15 frames, s10.053b for 3, s11.022a for 0.9 s). s07's anchoring no-op pan
  did the same by hand; a play built outside `line` and `say` with a waiting move needs
  `self._frame_by_frame(run_time)` among its parts.
- **A screen-layer tween that waits for its cue.** In a play of pure tweens, a tween of a static
  screen-layer member that begins after the play's start can show its end state during part of
  its wait: a veil in `Succession(Wait, tween)` (12 frames of bare ground after s16.055b), keyed
  fades on a later cue (s16.062's void for 3 frames), a readout faded behind a `Wait` (s15's
  '2000'). Begin it at its own play's start (a separate beat), or make the play frame by frame
  with `self._frame_by_frame(run_time)` or a paint-only `m.UpdateFromAlphaFunc` that sets the
  member's opacity.
- **A 3D cover taken over by a later tween.** In 3D the ground and its cover are members of the
  camera frame's family, and `ManimGX` draws the bounding box of that family. A tween of the cover
  begun on a later cue than a frame tween of the same play (a breath, pan, or zoom) takes the cover
  over: the frame moves on without it and the view widens to hold both (s17.060c: 1.06 % wider
  and 1.90 % taller until the cover left the frame and the picture jumped). Fade the cover with a
  procedure that moves a level and an updater that writes it (s17's `fill_to`), or begin the fade
  together with the frame's move.

- **`ManimGX`'s takeover rule.** Tweens of one leaf begun together share it (each paint field takes
  the last changer); a tween begun later takes the leaf over, and the earlier one stops where it
  is. So: never begin two motions of one figure at different moments of one play (the later stops
  the earlier): give `walk` a path, chain them in a `Succession` (the play then runs frame by
  frame), or use two plays; never put `grow` and a walk of one figure in one play (begun
  together, their displacements add); begin a dissolve, a populace animation, or a chroma tween on
  the zoom's cue rather than during it, and begin a zoom no later than the motions it plays with
  (a zoom begun after a figure's walk or turn has begun in the same play restrokes the figure and
  stops the motion where it is: s06, s07, s08, s22).
- **A motion's run time is fixed when its call is written.** `walk_to`, `walk`, `turn_to`, and
  `face` (and `feel`'s approach) take their run time from where the figure stands when the call is
  written; `ManimGX` schedules a play, and every step of a `Succession`, from run times fixed before
  the play starts, so they cannot be planned again when they begin. A motion written for a pose
  the figure has not reached yet is timed from the wrong pose: written where the figure already
  stands it gets 1 ms and snaps (s06's `b.walk_to(p(2, 0))` after a shift), and a far approach
  holds its line. Write a later motion while the figure stands where the earlier one leaves it:
  the sections' helpers (`_posed`, `planned`, `planned_at`, `chain`) set the figure there while
  the call is written and put it back. A public helper would replace them (not built).
- The library softens the takeover rule where it can: a figure's look
  changes (`eye_to`, `luster_to`, `look_to`, `shade_ends`, a speech's eye) begun while another tween
  moves the figure wait and land at once when the motion ends; a figure tween that met another
  repaints the figure from its look when the last of them ends; a zoom's play ends with every
  styled mobject restroked.
- **An `.animate` tween that is taken over snaps back** (space.md's measurement, for stock
  mobjects too): when two tweens of one mobject overlap on different cues and the later one ends
  first, an earlier `.animate` tween carries its own call out at its end (a `Square` faded to 1.0
  over 2 s, taken over at 0.5 s by a 0.5 s fade to 0.5, ends at 1.0). Make the later tween end
  last, or write the earlier one as `m.Transform(mob, keys=(None, lambda c: c.set_fill(opacity=
  1.0)))`. The library's own light, halo, and paint tweens are keyframe `Transform`s for this reason.
- **Read when it begins** (ruling 25). Rings from a figure (`speak`, `dg.rings(at=figure)`), `face`
  toward a figure, `feel`, `feel_round`, `transfix`, `shatter`'s fragments, counts (`count_to`),
  `dissolve`, `ChordChart.combine`, cube folds, `sweep(to)`, `veil_to`, `show_state`, `rise`,
  `reveal`, a strip's `switch_to` and `flash`, chroma's recorded colors, and Lineland's voices all
  read what they act on when they begin, so earlier cues of the same line may move, fade, or light
  it. A tween that reads a figure it does not drive keeps the play one batch while that figure
  stands. Fixed when written (make them in play order, on a drawing that does not move first):
  `sweep`'s trails, `ripple`, `flicker`'s second readout, `from_plan`, `ChordChart.drop`/`add`/
  `restore`, `Constitution.lose`/`sag`, `face`'s run time, `feel(corner=None)`'s corner, and what a
  `Populace` knows of its dots.
- **Behaviors across lines** are instant animations that start or end a dt updater, because a
  tween cannot run through pauses: `Woman.swaying`/`still`, `keep_facing`/`stop_facing`,
  `speaking`/`quiet`, `drift`, `world.start_motion`/`halt`/`add_rider`, `Rain.begin`/`end`,
  `cut_by_anim`. Give them to a cue, a line, or a beat. While any updater runs, every play is frame
  by frame: end them (`still`, `stop_facing`, `quiet`, `halt`, `clear_shot`). `Rain.start`,
  `HourGlass.flow`, `start_dance`, `hypercube.spin`, and `Populace.front` are called between plays.
- **Procedures** (frame by frame by nature): the strip's `show`/`hide`/`switch_to`/`fog_to`/
  `indicate`/`flash`, `count_to`, `stir`, `twitter`, `war_cry`, `Rig.swing`, `background_to`,
  `bloom_to`, `space.place`, `peace_cry`. `twitter` and `war_cry` hold their line until they end.

## 7. Figures

`flatland/figures.py`: the Flatlanders, their looks, motions, touch, and behaviors (bible § 2, § 11.3).

### The imagined figure (ruling 17)

#### `Figure.hypothetical(*, eye: bool = False) -> Figure`

A new figure of the same class and kind, with the same corners, pivot ring, and heading at the same
place, drawn as bible § 1.4's hypothetical figure: the outline `STONE`, dashed 6 px on 6 px off at
1.5 px, no glow, no fill; the eye hidden, or with `eye=True` a small `STONE` dot (radius 0.035 u)
at the eye point, for imagined figures whose facing matters. The original is untouched. It walks,
turns, grows, reshapes, changes its angle, and shatters (silently, into dashed `STONE` pieces) like
any figure; `m.Create` draws it; `restroke` keeps its dashes in pixels at every shot. Its `seen()`
is empty: the strip shows it only when it is wrapped in `sight.Thing(fig)`. A hypothetical Woman
keeps her ramp (bright front, dim back) in `STONE`, so "turned away" reads. `Section.hypothetical()`
is a dashed circle at the current radius that still passes (`at`, `pass_to`). A copy of a swaying
or speaking figure does not sway or speak.

```python
victim = fg.make("square", heading=EAST).hypothetical()              # s04 ¶ 11
ghost = fg.Woman(heading=wife.heading + np.pi).move_to(wife.get_center()).hypothetical()
twin = fg.make("square", R=1.0, heading=NORTH).hypothetical()         # s07
remembered = fg.Section(h=0.0).hypothetical()                         # s21
seen_ghost = square.hypothetical(eye=True)                            # s13: facing matters
goal = fg.make("tradesman", R=1 / np.sqrt(3), heading=NORTH).hypothetical()   # s03.015
# its cue "his posterity may ultimately rise" → m.Create(goal)
```

A polygon's dashed outline is cut into pieces of about 0.08 u so its dashes stay even on unequal
sides (an Isosceles' base, a reshaped side); `vertices()` still gives the corners. Cost: three
drawn leaves (body, a hidden eye, nothing in the glow group). `Linelander.hypothetical()` is
`lineland`'s.

### Speech and facing (ruling 25)

#### `Figure.speak(rings: int = 2, *, reach: float = 0.9, color: m.ManimColor | str | None = None) -> m.Animation`

Rings from the eye (bible § 2.7): radius 0.1 to `reach` in 1.1 s, at 0.30 fading out, 0.25 s
apart, all from the eye point where it is when the speech begins, so a figure that walked or
turned earlier in the same line speaks from where it came to. `reach` 1.8 is a raised voice
(s17, s18, s20); `color` tints the rings (a painted figure speaks in its colors, s08). A dim eye
(below 1.0 when the call is written and when the speech begins) comes to full brightness in
0.3 s, as the bible asks; if another tween is moving the figure at that moment, the eye comes up
when that motion ends instead (it never stops the walk). Each ring is introduced and removed.
For imagined speech (a hypothetical figure), use `dg.rings(at=ghost, dashed=True)`: `speak()`
draws plain rings.

```python
self.line("s21.014", wife.walk_to(W3, sway="tick"), m.Succession(wife.speak(), square.speak()),
          cues=("my Wife entered the room", "commonplace conversation"))
square.speak(rings=3, reach=2.5)                 # s20.034, a shout
m.LaggedStart(*(f.speak(color=f.side_colors()[0]) for f in talkers), lag_ratio=0.1)   # s08.035
```

Cost: when nothing moves the speaker earlier in the play, the play stays one batch; when
something does, `ManimGX` computes that play frame by frame (that is how the rings learn where the
eye went). `dg.rings(at=figure)` reads a figure the same way.

#### `Figure.face(target: np.ndarray | m.Mobject, *, speed: float = TURN) -> m.Animation`

Turns to face a point, or a figure's centroid where it is when the turn begins (ruling 25): a
face toward a figure that moves earlier in the line turns to where it went. The run time is
planned when the call is written (at least 0.4 s for a figure target); a target that moved far by
then is reached in that time. Same cost rule as `speak`.

```python
# s22.010: the Pentagon faces the Square as he passes, in the same line as his walk
m.AnimationGroup(square.walk(path), m.Succession(m.Wait(1.0), pentagon.face(square)))
```

#### `Figure.side_colors() -> list[m.ManimColor]`

A painted figure's colors clockwise from the eye (one per side, or per stripe for the impostor; a
Bill-painted Woman front half first); `[]` for an unpainted figure (s08 LR7).

### Looks

#### `Figure.look_to(*, eye=None, luster=None, gain=None, dim=None, run_time: float = 0.5) -> m.Animation`

Several look changes in one tween; None keeps a value (`gain` is the glow's gain of `set_glow`,
`dim` the `dim(k)` amount, 0 undims). Two look tweens of one figure begun together keep only the
last changer of each paint field while they play (the look they leave is right); this one
changes them all smoothly. Begin a look change with the figure's motion or after it. Begun while
another tween is moving the figure, a look change (`look_to`, `eye_to`, `luster_to`,
`shade_ends`) would take the figure over and stop the motion (`ManimGX`'s rule), so it waits
instead and lands, at once, when that motion ends.

```python
self.line("s21.001", self.zoom(16.0, H(2.4, 2.8), run_time=4.5),
          square.look_to(eye=1.4, luster=1.15, run_time=0.8))
```

### Shapes that change

#### `Isosceles.angle_to(angle: float, *, side: float | None = None, pivot: str = "apex", run_time: float = 1.0) -> m.Animation`

Opens or closes the vertex angle (the "brain", § 3 to § 5) and, with `side`, the equal sides, read
from the figure when it begins. `pivot` keeps the apex (default), `"centroid"` (pass 1's
behavior), or `"base"` (the base's middle) in place. Body, glow, fill, eye (riding the base, its
size following the base), and pivot ring follow; `angle` and `side` update when it ends. At 60° the
figure is an Equilateral by shape and takes the people's edge (3.0 px) and glow; below 60° again,
the Isosceles' look. Several steps in one line follow one another.

```python
iso.angle_to(4.0, side=0.97, run_time=1.5)                  # s03.016
spec.angle_to(60.0, run_time=3.0)                           # s05.048: enters the Regulars
```

#### `Figure.grow(factor: float, *, about: np.ndarray | None = None, run_time: float = 1.0) -> m.Animation`

Scales the geometry about the centroid or `about`, keeping stroke and glow widths, the eye's size,
and its inset from the front (bible § 2.2), the pivot ring rebuilt round the new shape; `R`,
`side`, `length` (a Section's `R` and `h`) update when it ends. Never in one play with a walk of the
same figure (two tweens of one figure add up): grow first, then walk.

```python
m.AnimationGroup(boy_left.grow(1.25), boy_right.grow(1.25))            # s06.041
newborn.grow(12.0, about=newborn.back(), run_time=2.0)                 # s07.005: from her back
m.Succession(infant.grow(2.0, run_time=1.5), infant.walk_to(door))     # s06.043
```

#### `Figure.reshape(vertices: Sequence[np.ndarray], *, run_time: float = 0.8) -> m.Animation`

Moves the corners to new places (world points, as many as `vertices()` gives, in its order:
counterclockwise from the front vertex; given clockwise they are turned round, the first kept
first). Body, glow, fill, a painted figure's sides and stripes, and a hypothetical figure's dashes
follow; the eye keeps its 0.10 u inset at the front vertex; the pivot ring moves to the new
centroid. Afterwards `kind == "irregular"`, or `"regular"` if the new corners are regular. Read when
it begins, so several reshapes in one line chain. A figure lying in Space keeps its height.
Raises `ValueError` for a Woman, a Circle, the Sphere's section, or a wrong count.

```python
irr.reshape(v_1, run_time=1.2)                        # s07.044, the surgeons' compressions
irr.reshape(regular_vertices, run_time=1.0)           # "wholly cured": a Regular again
twin.reshape(twin_irregular_vertices, run_time=2.0)   # s07.009, on a hypothetical twin
```

#### `Figure.flex(duration: float, *, amplitude: float = 0.04, hz: float = 0.6, decay: bool = False, seed: int = 0) -> m.Animation`

Each corner sways about its place on a slow seeded sine (amplitude in units, smooth ramps at both
ends) and comes back exactly. `decay=True` dies away and firms the edge by 20 % for good ("the
frame is just beginning to set", § 7; kept in `look.firm`, so `restroke` keeps it). One tween of
keyframes, 12 a second. Raises `ValueError` for a Woman, a Circle, or the Sphere's section.

`Figure.wobble(amount: float = 0.06, *, run_time: float = 1.0, seed: int = 0) -> m.Animation`
is one cycle of `flex` at `amplitude=amount` with no firming: the name s19 asked for.

```python
m.Succession(baby.appear(run_time=0.6), baby.flex(1.4, amplitude=0.04))   # s07.046a
baby.flex(2.5, decay=True)
square.wobble(0.06, run_time=1.6)                                         # s19.091
```

#### `Figure.weep(*, drops: int = 1, run_time: float = 1.5) -> m.Animation`

Tears (bible § 2.8): an `EYE` drop of radius 0.025 u (times the figure's `scale`) forms at the
eye's back edge, brightens, slides 0.12 u toward the back (away from the heading; an Isosceles,
whose eye sits at his base, sheds it out through the base, as s05 asks), and fades; drops 0.35 s
apart, each read from the eye when it begins. Introduced and removed. Total run time
`run_time + 0.35 (drops − 1)`.

```python
self.line("s05.036", grandfather.weep(), cues=("a tear in his venerable eye",))
grandson.weep(drops=2)                                                    # s21.033a
```

### Touch

#### Silent built-in sounds

`feel(other, *, corner=None, hold=0.6, sound=False)`, `feel_round(..., sound=False)`,
`shatter(*, at=None, seed=0, sound=False)`, `transfix(victim, *, sound=False)`, and
`Woman.peace_cry(duration, *, rings=True, hum=False, pan=0.0)` make no sound unless asked
(ruling 2): the cue sheet places every tap, snap, and the Peace-cry bed. `sound=True` adds
`sfx.tap()` (cycling `tap1` to `tap4`), `sfx.effect("snap")` (the victim's, for `transfix`), or
`sfx.effect("feel")`; tested. s10.035 and s10.043 write `transfix(victim, sound=False)`: that works.

#### Reading when they begin: `feel`, `feel_round`, `transfix`, `shatter`

Each reads both figures when it begins, not when the call is written (they watch the other
figure, as `face` does: a play stays one batch unless that figure moves first). Their contact
(or blow) keeps the moment the call timed: a feeler that walked up earlier in the same line
(s05.021) or felt another figure first (s05.045's `Succession`) waits where it stands and then
glides in at 0.5 u/s, so the touch, the contact ring, and the tap come together; an approach
longer than the call planned is hurried. `feel(corner=None)` takes the corner nearest the
feeler's front when the call is written (s05.045's second feeling goes to the apex it faced),
and reads where that corner is when the feeling begins. `feel_round`'s marker starts where the
touch is. `shatter` makes its fragments as they appear, from the figure as it then is (its place,
its colors: Chromatistes unpainted just before, s10.035, breaks gray); its `at` is a point or a
function read then. The fragments are one tween.

#### `Figure.feel_round(circle: Figure, *, run_time: float = 3.0, fraction: float = 1.0, ccw: bool = True, sound: bool = False) -> m.Animation`

The feeler comes to his eye, turns to his center, glides to contact, and turns rigidly about his
center, its front point sliding along the rim (a Woman's line stays pointed at his center). A
feeler already touching the rim (front within 0.06 u of it, facing his center) starts where it
touches, without stepping back. `fraction` stops partway (the Wife's interrupted introduction,
s15.045b, 0.03: about 11°) and leaves the feeler in contact; a whole circuit ends at his eye and
withdraws 0.3 u. `ccw=False` goes clockwise. A marker dot travels the rim with the contact, from
where the touch is. Feeler and Circle are read when it begins: s15.045b's glide to the rim
(`wife.walk_to(WC, turn=False, speed=0.5)`) on an earlier cue of the same line leaves her
touching, and the feeling starts there.

Clearance: a whole circuit sweeps a ring round him from his rim out to the feeler's depth behind
its front point (a Square 1.0 u, a Woman her length), plus 0.5 u at his eye for the approach and
the withdrawal: R + 1.0 u round the Sphere's section for the Square (1.59 u). The study gives
0.85 u round SP, so s16 clears the room for the circuit.

```python
wife.feel_round(section, run_time=1.2, fraction=0.03)                 # s15.045b
square.feel_round(section, run_time=5.5)                              # s16.008
```

### Behaviors that run across lines

Each is an *instant animation*: give it to a cue, a line, or a beat; it starts (or ends) a dt
updater at its own moment, because `line()` waits for its animations and a tween cannot run
through pauses. A play holding one is computed frame by frame, and while the updater runs every
play in the scene is. `clear_shot` ends them all.

#### `Woman.swaying(style: str = "tick", amplitude: float | None = None, *, ramp: float = 0.4, seed: int = 0) -> m.Animation`

Starts the § 4 back-sway and leaves it running (ruling 1: a Woman in public sways in every
section): her back swings about her front point, `tick` (1 Hz, ±8°), `undulation` (0.6 Hz, ±10°,
breathing ±30 %), or `copy` (tick at ±7°, jittered), its amplitude ramping in over `ramp`. Her
walks, turns, feeling, and facing go on as usual meanwhile and are planned from her pose without
the sway; a walk then adds no sway of its own (start `swaying` in an earlier cue or play than her
first walk). A second call changes the style, carrying on from her present angle. The sway's
clock starts when her updater first runs: begun in one group with her `appear()` (s04.035) or a
walk, it waits for that tween (`ManimGX` holds her updater back) and then ramps in, never jumping
in at full swing; list `swaying(...)` before `appear()` in the group to have her sway while she
fades in. A Woman must be in the scene for her sway to run.

#### `Woman.still(*, ramp: float = 0.4) -> m.Animation`

Ramps the sway out; she ends exactly as she stood, and the updater goes.

#### `Woman.unsway() -> Woman`

At once, not an animation: ends a running sway and stands her as she stood, her front point
kept. `clear_shot` calls it for every kept Woman (it clears updaters, which would leave her turned
mid-swing, up to 8°); call `woman.swaying(...)` again after the cut for her to sway on.

```python
self.line("s04.023", strip.show(), woman.swaying("tick"),
          cues=("additional Law", "moving their backs"))
self.beat(0.45, self.unsight(), woman.still())
```

#### `Figure.keep_facing(target: Figure | np.ndarray, *, speed: float = TURN) -> m.Animation` and `Figure.stop_facing() -> m.Animation`

Turns toward the target and keeps turning to it as it moves, at most `speed` (90° a second),
easing in its last 17°; a second call replaces the first. `stop_facing()` ends it: the figure
stays as it is turned.

```python
self.line("s04.055", priest.walk_to(p(1.0, -2.0), speed=fg.STROLL),
          *[w.keep_facing(priest) for w in (wife, d1, d2)])   # no cues: all span the line
```

#### `Figure.speaking(*, interval: float = 0.8) -> m.Animation` and `Figure.quiet() -> m.Animation`

Speech rings every `interval` seconds from the eye, wherever it goes, with no sound ("the stream
of feminine discourse", s04); `quiet()` ends the stream and the rings in the air fade out. The
rings are a few reused circles brought into the scene by `speaking` (they stay there, invisible,
until `clear_shot`).

```python
self.line("s04.061", m.AnimationGroup(strip.show(), *[w.keep_facing(master) for w in women_r]),
          m.AnimationGroup(*[w.speaking(interval=0.8) for w in women_r]),
          cues=("ever directed towards the Master", "stream of feminine discourse"))
self.beat(0.5, *[w.quiet() for w in women_r], *[w.stop_facing() for w in women_r])
```

### Women

#### `Woman.shade_ends(amount: float, *, run_time: float = 1.5) -> m.Animation`

The Women's imitation of the Circles (§ 9, "shade off their extremities"): both ends of her line
dim to 1 − `amount`, from 0.3 of her half-length out from her middle, in the plan (her line, glow,
and front point) and in what the strip sees (`seen()`), so seen broadside she shades off like a
Circle. It lasts until `shade_ends(0.0)`; `restroke` keeps it.

```python
woman.shade_ends(0.7, run_time=2.0)                                   # s09.026
```

#### `Woman.seen()`

Her body (0.35 at the back to 1.00 at the front) and both end bumps (1.30 front, 0.35 back) are
multiplied by her luster, as people's edges are (s12 LR13), and by her shaded ends; with shaded
ends she is eight segments (the strip interpolates linearly within a segment). A hypothetical
figure's `seen()` is empty. During a look tween (`luster_to`, `look_to`, `shade_ends`) every
figure's `seen()` reports the luster and shading it shows, read from its paint, and a painted
figure's the colors its sides show, so the strip brightens, shades off, or takes its colors with
the plan, frame by frame (s12.034, s09.026, s09.022).

### Overlays

#### `Figure.inside(*, color=EDGE, opacity: float = 0.12, follow: bool = True) -> m.VMobject`

A fill-only copy of the body (no stroke, no glow) for overlays where the text points at an inside
(s16); fade it in and out, never `set_opacity` on the figure. With `follow` it keeps to the figure
as it moves (a per-frame updater: the plays it is in are computed frame by frame; `follow=False`
for a still copy). A Woman has no inside (an empty path). Not added to the scene.

```python
ins = square.inside(opacity=0.14)       # s16: "what you would probably call your inside"
pulse = m.Succession(m.FadeIn(ins, run_time=0.8), m.FadeOut(ins, run_time=0.8))
# `pulse` is that phrase's cue animation; the FadeOut takes `ins` (and its updater) away
```

### The Sphere

#### `Section.height() -> float`

His center's signed height above the plane now (h > 0 above), also in the middle of a `pass_to`:
an updater (a side view, `dg.sphere_side(...).follow`, `dg.elevation`) reads it every frame, and the
plan and the side view agree, also when the pass is inside a group that a line stretches to its
words (`m.AnimationGroup(section.pass_to(0.9, run_time=1.6), ...)` as a cue, s15 to s17: it
follows the pass as drawn). Outside a pass it is `section.h`. (`dg.sphere_side` is in § 10.)

`Section.pass_to(h, *, speed=0.4, run_time=None)` starts from his height when it begins; at a
speed, its run time is measured from the height the pass written before it ends at, so
`Succession(section.pass_to(0.35), section.pass_to(0.05), section.pass_to(0.30))` (s15.038,
s16.002) keeps 0.4 u/s on every leg.

### Figures in Space and small figures in 3D

Tested in a `ThreeDScene` with `space.rig`, `space.Sheet`, and the pearl, the camera tilted to 60°: a
figure lying parallel to the plane at any height draws unlit (no material, no 3D shading) with its
glow and eye; it walks, turns, and feels in its own plane (every leg keeps its z) and rises or sinks
by a shift (`square.animate.shift(0.4 * m.OUT)`); `speak()` rings and contact rings lie in its
plane. Strokes keep one width on screen in 3D whatever the depth (3D guide § 0.2 rule 6).

A figure drawn small takes `scale=`: edge, glow, eye, and eye inset scale with it (the figure's look,
kept by `restroke`). Every Flatlander keeps `scale=1.0` (the Grandsons at R 0.40 and 0.46 too).

```python
square = fg.character("square", R=0.22, scale=0.44, heading=PI / 4)   # s00's byline square
native = fg.character("square", R=0.30, scale=0.60)                   # s00's humble native
```

### Crowds

#### `Crowd.dots(n: int, area: tuple[float, float, float, float], *, opacity: float = 0.5, seed: int = 0, px: float = 2.5) -> chroma.Populace`

A distant crowd (bible § 13.2, rule 5): `chroma.Populace`'s unpainted form, one point cloud per
class of `n` `EDGE` dots about `px` pixels across at every width, seeded, at least 0.6 u apart where
the area allows and evenly closer where `n` does not fit (s07's 1,200 in a 2.6 × 2.25 u box), each
tagged with a class of `DEFAULT_MIX` so the Populace's own animations can sort them. It moves by
tweens of the whole. Built with `chroma.Populace.from_points(points, None, kinds=..., px=...,
opacity=..., seed=...)`.

```python
dots = fg.Crowd.dots(1200, area=(1.4, 0.15, 4.0, 2.4), opacity=0.6)   # s07.032
dots.animate(run_time=3.5).shift(np.array([2.1, 0, 0]))               # s10
```

### Characters

`CHARACTERS["counselors"]` (ruling 24) makes one Counselor (`Priest`, 600 sides);
`"counsellors"` is kept as an alias (`CHARACTER_ALIASES`).

### Costs

| Call | How it plays | Notes |
| --- | --- | --- |
| `hypothetical()` | like any figure | 3 drawn leaves; `seen()` empty |
| `speak`, `face` (figure target), `weep`, `feel`, `feel_round`, `transfix` | tweens | frame by frame only in a play where the figure they read moves first |
| `look_to`, `eye_to`, `luster_to`, `shade_ends` | one tween each | begun while another tween moves the figure: waits, lands as the motion ends |
| `grow`, `reshape`, `angle_to`, `flex`, `wobble` | one tween each | never two motions of one figure begun apart in one play (the later one stops the earlier) |
| `shatter` | tweens; the fragments one tween | made as they appear |
| `swaying`, `keep_facing`, `speaking` | instant animations starting updaters | every play is frame by frame while they run; end them (`still`, `stop_facing`, `quiet`, `clear_shot`) |
| `inside(follow=True)` | a per-frame updater | `follow=False` for a still overlay |
| `Section.height()` | a read | exact at every frame an updater asks |

#### Dimming

`fig.dim(k)` dims a background figure at once (bible § 1.4: at 0.5 its edge opacity 0.7, its glow
× 0.5; `dim(0)` undims); `fig.animate(run_time=1.0).dim(0.3)` tweens it (s13.018, s13.021), and
`look_to(dim=k)` changes it with other look values in one tween.

## 8. The world

`flatland/world.py`: the ground, houses and their doors, buildings, the town, rain, fog, the half-hour glass, tablets, and props (bible § 3, § 11.4).

### Doors: one way for houses and buildings

Every `House` (with `SquareHouse`, `NobleHouse`, `PlanHouse`), every `Building`, every `Hall`, and
every cell has the same door handling.

```python
door(which=None) -> np.ndarray                      # the gap's middle
doorway(which=None) -> tuple[np.ndarray, np.ndarray]  # the gap's two ends
outside(which=None, *, distance=0.8) -> np.ndarray  # on the line through the middle
inside(which=None, *, distance=0.8) -> np.ndarray   # the other way, into its room
shut(which=None, *, run_time=0.3) -> m.Animation    # a 1.5 px line fades in across the gap
open(which=None, *, run_time=0.3) -> m.Animation    # it fades out (and the lock dot)
lock(which=None, *, run_time=0.3) -> m.Animation    # shut if open, then a lock dot inside
unlock(which=None, *, run_time=0.3) -> m.Animation  # the dot goes; the door stays shut
is_shut(which=None) -> bool; is_locked(which=None) -> bool   # as drawn now
```

- `which=None` is the default door ("men" for a house, 0 for a building, "inner" for a hall);
  `shut("all")` and `open("all")` act on every door.
- A plan house also takes a room's name for its one door: `door("wife_apartment")` is
  `door("wife")`, `"daughter_room"` is `"daughter"`, `"cellar"` is `"cellar_trap"`, a
  NobleHouse's `"women_passage"` is `"passage"`; every house takes the anchors' `"men_door"`
  and `"women_door"` for its outer doors. The Hall has no door of its own (`door("hall")` raises).
- `run_time=0` applies the change at once and returns a zero-length animation, so a set is
  built shut or locked: `house.shut("study", run_time=0)`. Each call records the door's state as it
  is written, so calls chained for one play build on each other:
  `m.Succession(house.unlock("study"), house.open("study"))`.
- The lock dot (radius 0.022 u, `STONE`, as the cupboard's) sits 0.05 u from the door's second end
  and 0.035 u inside: for an interior door, inside its room (`_DOOR_ROOM`); for the outer doors,
  inside the house.
- Shut doors are seen by the strip; open gaps are not; a painted house's sides are seen in their
  colors (`chroma.paint_building`). Default run time is 0.3 s. A strip gathers a house once, when it is set up (bible § 4.4), so a door shut or
  opened while a strip runs shows in it from its next `strip.see(...)`.
- An opened door keeps its line, at opacity 0. Dimming a whole house (`house.set_stroke(opacity=
  0.4)`, `set_opacity`) would show it as shut: dim the parts ([0] roof, [1] walls, [2] jambs,
  [4] partitions) instead, or build the faint house before any door is used. `FadeIn(house)` and
  `FadeOut(house)` are safe.

```python
house.lock("study")                                    # s21: "carefully secured the door"
m.Succession(house.unlock("study"), house.open("study"), grandson.walk([...]))   # s21.043
m.AnimationGroup(house.shut("study"), house.shut("study_bedroom"))                # s22.001
for name in ("study", "bedroom", "study_bedroom"):                                 # s12b's set
    house.shut(name, run_time=0)
```

SquareHouse door names (bible § 3.2): `men`, `women`, `study`, `bedroom`, `study_bedroom`,
`son_1` to `son_4`, `grandson_1`, `grandson_2`, `wife`, `daughter`, `kitchen`, `cellar_trap`.

### The Square's house

`world.SquareHouse(center=None)`: unchanged in use (R 6.0 at (−558, 38), family [0] roof, [1] walls,
[2] jambs, [3] shut doors and lock dots, [4] partitions, [5] cupboard). The plan's door widths
stand. **Ruling 9:** the Women's passage's walls now open where the strip rooms' mouths meet them,
a gap the mouth's width, and each strip room's inner partition is carried 0.14 u from its mouth to
the passage wall, so there is no seam into the Hall. A plan never shows a Woman walled in
(`review/lib2_passage.png`). Bible § 3.2's wall table becomes:

| Wall | Points |
| --- | --- |
| the Wife's apartment | (5.62, 1.59) (5.19, 1.72) (4.69, 0.18) **(4.65, 0.05)**; (5.12, 0.04) (5.00, 0.08) |
| the Women's passage | **(4.65, 0.05)** (3.84, 0.31); (4.88, −0.70) **(4.76, −0.66)**; **(4.45, −0.56)** (3.64, −0.29) |
| the Daughter's room | (4.72, −0.79) (4.83, −0.83); **(4.45, −0.56)** (4.41, −0.69) (3.93, −2.17) (4.35, −2.30) |

Both walls open: the north one at the Wife's apartment and the south one at the Daughter's room
(request #10 (b) and script/s15.md #12; the ruling's text names the north wall only, but the
Daughter's room opens on the south wall). No script moves through the gaps.

`SquareHouse.household(moment="s18") -> dict[str, Figure]`, moments "s15", "s16", "s18", "s20",
"s21" (`SquareHouse.MOMENTS`):

- **"s20"** (the night of § 19's end and § 20): as "s18" (Sons asleep, Grandsons, Daughter,
  servants, two policemen outside), the Page back in the scullery corner; **no "square", no
  "wife"** (the scene places both).
- **"s21"** (the morning of § 21 and § 22): Sons and Grandsons in their rooms (`grandson` in
  `grandson_2`), the Daughter in hers, the Wife in her apartment at `room("wife_apartment")`
  facing its open end (`house.apartment_heading()`, −108°), the servants in the kitchen, the Page
  in the scullery corner; no policemen, **no "square"**.

```python
household = house.household("s21")
self.beat(0.5, m.FadeIn(house), *(f.appear(run_time=0.5) for f in household.values()),
          square.appear(run_time=0.5))
```

New on every plan house: `apartment_heading() -> float` (the heading along the Wife's apartment
toward its mouth).

### House variants

`world.House(center, *, R=3.5, sides=5, dashed=False, side=None, men_door=1.4, women_door=0.4,
label="")`

- `sides=4`: the antiquarian's square house standing on a side (§ 2; bible § 3.1): corners NW,
  SW, SE, NE; the roof is its North side; the Men's door in the middle of the West wall, the
  Women's a third of the way down the East wall from NE. `sides=3`: an equilateral triangle,
  vertex North; its two sloping sides are the roof (heavier) and hold the doors (the Men's in the
  middle of the West side, the Women's a third of the way down the East side from the apex); the
  floor is plain wall. `vertices()` gives the k corners (Rain's blockers use them).
- `side=`: the side's length instead of `R` (the antiquarian's: `side=4.0`).
- `.center` (new, a property, as `Hall.center`): the polygon's center wherever the house has
  been moved, the same as `center_point`; s02.024's `world.House(h.center, R=3.5)` works as
  written. It shadows `Mobject.center()` (the method that moves a mobject to the origin: write
  `move_to(m.ORIGIN)`).
- `dashed=True`: a hypothetical house (bible § 1.4): roof and walls `STONE` dashed 6 px on, 6 off
  at 1.5 px, no jambs, not seen by the strip; `restroke` lays the dashes out again per shot.
- A door is at most 0.85 of its wall (small houses keep a stub and a jamb at each side).

```python
sq_house = world.House(p(0.0, 0.5), sides=4, side=2.2, dashed=True)    # s02.020
tri_house = world.House(p(4.4, 0.4), sides=3, side=2.6, dashed=True)
solid = world.House(p(0.0, 0.5), sides=4, side=2.2)                    # s02.021b's solid copy
antiquarian = world.House(p(-2200, -1500), sides=4, side=4.0)          # s02.026
```

`world.NobleHouse(center, *, R=7.0)` (s09 LR7, s10): the standard pentagon with a study in the
north-west (its east wall the spine), the Hall, a nursery in the south-west (its north wall
chamfered below the Men's door), a kitchen in the south-east, and a Women's passage running due
West from the Women's door (y −0.8 to −0.1, open onto the Hall at x 3.4) with the Wife's apartment
and the Daughter's room as strip rooms 0.45 u deep along the East wall. Interior doors pass a
Circle of R 0.52. `room(name)`: "hall" (0, −0.5), "study" (−2.6, 3.0), "nursery" (−2.6, −3.6),
"kitchen" (2.6, −3.6), "women_passage" (4.3, −0.4), "wife_apartment" (6.01, 0.90),
"daughter_room" (5.17, −1.70), "men_door", "women_door" (house units, scaled by R / 7).
`door(name)`: "men", "women", "study" (1.2), "nursery" (1.2), "kitchen" (1.0), "passage" (the
passage's mouth, 0.7), "wife", "daughter" (the strip rooms' mouths, 0.47); the room names
"women_passage", "wife_apartment", "daughter_room" name the same doors (s09 LR7's "door(name)
for each room"; the Hall has none). `labels()`, `seen()`,
`shut`/`lock` as above. Every staging point of s09 shots 9 to 12 and 14 and s10 shot 3 is clear of
the walls (tested), and s10.004's glide from the passage to `door("study") + 0.6 * m.DOWN` crosses
none.

```python
house = world.NobleHouse(p(0, 0))
wife.walk_to(house.door("study") + 0.6 * m.DOWN, speed=fg.HURRY)       # s10.004
servant.walk_to(house.door("kitchen"), speed=fg.HURRY)                  # s09.030
```

`world.PlanHouse(center, *, R=None, men_door=1.4, women_door=0.4)`: bible § 3.2's plan (with
ruling 9) at any R, without the cupboard; `scale_factor` = R / 6. `SquareHouse` and `NobleHouse`
are plan houses.

`world.family_house(center, *, R=4.5, family="hexagon", seed=0, lite=True) -> tuple[PlanHouse,
dict[str, Figure]]` (s17 LR2): the plan scaled to R with a family in its rooms: the father in the
study facing the Hall ("neighbor", `fg.character("neighbor")`, for "hexagon"; else "father"), the
Wife in her apartment and the Daughter in her room facing their open ends, two sons of one side
more (R 0.40 and 0.46) in two of the first three Sons' rooms (chosen by `seed`; the fourth, cut
by the roof, is too small at R 4.5). All lite, all clear of the walls (tested). Families:
"triangle", "square", "pentagon", "hexagon", "polygon:n".

```python
nhouse, nfamily = world.family_house(world.TOWN.place("neighbor_house"), R=4.5)   # s17.031
nfamily["neighbor"].eye_to(1.2)
m.LaggedStart(*(f.eye_to(1.2) for k, f in nfamily.items() if k != "neighbor"), lag_ratio=0.3)
```

### The cupboard

`Cupboard.open(*, angle=np.pi / 2, run_time=0.8)`: the door swings out by `angle` (from § 17 on
pass `angle=60 * DEG`: the empty glass below the cupboard; a full swing would lay the door across
it); `run_time=0` opens it at once (S20A starts with it open). `close(*, run_time=0.8)` swings it
back by the angle it opened.

`Cupboard.free_spot(radius, *, near=None) -> np.ndarray | None`: the center of the roomiest free
disk of that radius inside the box, clear of its sides, boxes, tablets, and lock, or with `near`
(a point or a mobject) the free disk nearest it; None if none fits. With the contents as built
about 0.10 u fits, south of the boxes (`free_spot(0.09)` works, `free_spot(0.2)` is None; s17
LR9 accepted r 0.09). s17.016's "the free spot nearest that tablet" is
`cup.free_spot(0.09, near=cup.tablets[1])`, H(0.67, 4.81) as built (the roomiest is H(0.48, 4.80)).

`Cupboard.take(item) -> m.Mobject`: takes a tablet or a box out of the cupboard's groups (it is
then not drawn until it is added or an animation brings it). Use it before a `FadeOut`, a move,
or a fall: a `FadeOut` of a member nested in the house makes `ManimGX` take the whole house out of
the scene and re-add its other parts one by one, after which `clear_shot(house, ...)` no longer
keeps them. For s21.026 write:

```python
cup = house.cupboard
m.Succession(cup.open(angle=60 * DEG),
             m.AnimationGroup(m.FadeOut(*(cup.take(t) for t in list(cup.tablets))),
                              m.FadeIn(tablet), m.FadeIn(tablet2)),
             cup.close())
```

`cupboard.tablets[i]` and `cupboard.boxes[i]` are separate mobjects (a tablet is a `Lines`, a box
a group of its outline and five coin dots). The box is centered at H(0.48, 4.95), its door is its
south side hinged at the west end, the lock at its east end (for bible § 3.2).

### The half-hour glass

`world.HourGlass(at, *, size=0.8, top=1.0)`: `top` is the share of the sand in the North (upper)
bulb at the start (§ 15 `top=0.33`, the end of S15A's flashback `top=0.06`, § 16 on `top=0.0`).

`HourGlass.flow(seconds, *, fraction=None) -> HourGlass` (*updater*, a flow): empties the North
bulb at a steady rate over `seconds` of scene time (`fraction` of what is left; None, all),
across lines and pauses, the stream showing; it removes itself when done. Called between lines,
like `Rain.start`. `HourGlass.stop() -> HourGlass` leaves the sand where it has got to.
`HourGlass.neck() -> np.ndarray` is where the sand falls through (for s15.051's `Flash`).
`run(duration, *, fraction=1.0)` and `turn()` are as before. Cost: two 4-corner polygons reset per
frame, negligible; `clear_shot` ends it.

```python
self.line("s15.025", ..., cues=(...))
glass.flow(self.time_of("s15.051", "fallen", edge="end") - self.time)            # after the line
...
self.line("s15.051", self.zoom(st.DETAIL, GL, run_time=2.0),
          m.Flash(glass.neck(), color=st.STONE, flash_radius=0.08), cues=(...))
glass.stop()
```

### The ground

`Ground.fade_to(color=None, *, run_time=2.0) -> m.Animation`: the lift cross-fades to a flat color
(None: `POINT_VOID`), a pure tween of a flat overlay over the lift and any tint; `run_time=0`
applies it at once. `Ground.restore(*, run_time=1.0)`: back to the lift. `Ground.flat` is the flat
color now (None while the lift shows). In a `FlatScene` only (a 3D ground is a mesh, which cannot
fade on this machine). A `tint` begun while a flat color shows goes under it. `clear_shot` keeps
the ground, so a flat color holds across cuts until `restore`; `part_open` and `part_close`
veil with it (flatland/scene.py `_ground_veil` reads `Ground.flat`).

```python
self.ground.fade_to(st.POINT_VOID, run_time=0)          # S20B, before the first frame
self.beat(3.0, ..., self.ground.restore(run_time=1.2))  # S20B's last beat
```

### Buildings

`world.building(shape, center, *, R, door_side=None, interior=True, **shape_kw) -> Building | House
| m.VGroup`. Polygonal shapes return a `Building`: family [0] walls, [1] jambs, [2] shut doors, then
the parts; door handling as above; `doorways` (each door's ends, in order); `gate`, `shut_gate()`,
`open_gate()` (the door named "gate", else door 0); `.center` (a property on every `Building`, as
on `Hall`: its middle, wherever it has been moved).

- **Door names** are the sides' compass keys, lowercase ("s", "n", "w", "ne"; `door("S")`,
  `door("south")`, `door("north-east")` resolve too), or a role, or an index (0 is the main door).
- `door_side`: a compass name or an angle; the main door goes in the middle of the side whose
  outward normal is nearest it (default: the South side). `doors=["s", "n"]` lays several
  doors; `door_width=` sets every door's width; a door is at most 0.85 of its side.
- `interior=False`: outline and doors only (no stage, cots, cells, halls, inner hall), for icons at
  diagram scale.

| Shape | Doors (width) | Parts |
| --- | --- | --- |
| "hall" (24-gon) | "n", "e", "s", "w" (6.0) | |
| "chamber" (12-gon) | "s" (2.0); also "n" when R ≥ 10 (the Council Chamber) | |
| "school" (hexagon) | "s" (1.6), also "men" | |
| "hospital" (heptagon) | "s" (2.4), also "gate" | |
| "gymnasium" (16-gon) | "w" (1.6), also "gate" | `.cots` (nine 1.0 × 0.6 u cots: one at the center, eight on a ring of 7 u, radial, at bearings 10°, 55°, 100° … 325° counterclockwise from East, so none lies on the way in from the gate), `.cot_centers` (center first, then the ring in that order) |
| "asylum" (hexagon) | "s" (2.0) | |
| "manufactory" (octagon) | "s" (1.4) | |
| "theater" (decagon) | "s" (1.4) | `.stage`: the stage edge, 10 u long, 0.48 R north of the center |
| "palace" (12-gon) | "s" (2.4), "inner" (1.6) | the central 12-gon hall, R 9 R / 16 |
| "prison" (triangle) | "s" (3.0) | `.closed_cells` (closed pentagons R 1.8 at x ±4 … ±24 along the South wall, those that fit inside: all ten at R 36, none at s12's R 2.4), `.cells` (the `door_cells`) |
| "cell" (pentagon) | none; `door="NE"` (or `door_side`) gives one, 1.1 u, **shut at the start** | |
| "university" (octagon) | "s", "w" (4.0), "exam" (1.6) | `.halls["N"]` … `["W"]` and `hall(key)`: four `Hall`s, the Examination hall |
| "barracks" | "barracks", "magazine" (2.0) | |
| "cemetery" | | a `Cemetery` (below) |

```python
th = world.building("theater", p(-558, 124), R=10)        # th.stage, th.door("south")
mf = world.building("manufactory", p(520, -300), R=8)      # mf.door("south")
hall = world.building("hall", p(0, 0), R=60)               # hall.door("N") ... hall.door("W")
chamber = world.building("chamber", p(0, 0), R=18)         # s18.074: chamber.shut(0), shut(1)
m.AnimationGroup(chamber.open("N"), chamber.open("S"))     # s18.075
hosp = world.building("hospital", p(6.5, -4.4), R=3.2, door_side="W")   # s03.035
m.Succession(m.AnimationGroup(*walks), hosp.shut_gate())   # for s03.035's m.Create(gate_line)
gym = world.building("gymnasium", p(420, 140), R=12)       # gate (408.23, 139.2 to 140.8)
school = world.TOWN.building("school"); school.door("men") # s09.003
cell = world.building("cell", p(214, -246.04), R=1.8, door="NE", door_width=1.1)   # s22
icon = world.building("prison", p(0.4, -5.0), R=2.4, door_side="W")  # s12.005 (no cell fits)
```

**`world.Hall`** (s09 LR1): a lecture hall, a hexagon R 9 R / 40 with one door toward the court
("inner"; the West hall's on its east side, the North hall's on its south side, at (260, 227.21)
for the North hall). `.center` (a property: the hall's middle; it shadows `Mobject.center()`),
`.key`, `.label` ("Sight Recognition", "Mathematics", "Feeling" as s09 shot 8 names them;
"Lecture Hall" for the South), `door(which="inner")`, `shut(which="all")`, `open(which="all")`,
`labeled(text=None)` (the room label, small caps 32, 0.75 u below the center, not added).

```python
uni = world.TOWN.building("university")
self.shot(uni.halls["E"].center, st.ROOM)                 # s06 shot B2: (285, 210)
m.AnimationGroup(uni.hall("W").shut(), label_w.animate.set_opacity(0.3))   # s09.007c
dg.rings(uni.hall("N").door(), count=2, r1=0.6, opacity=0.15)              # s10.054
```

**`world.Cemetery(center, *, R=40.0, gap_every=10, fill=0.6)`** (s11 LR11): a field R × 0.75 R in a
faint border, stones 0.6 u long and 1.2 u apart in rows 1.5 u apart (a row at y 139.25 for s11
shot 8's track), laid row by row from the north, west to east, every tenth place empty (counted
through the rows), the last (southern) row 60 % filled. `stones` (one path), `slots`, `next_slot()
-> np.ndarray | None`, `add_stone(*, run_time=0.8) -> m.Animation` (one more stone grows west to
east at the next place). z `MAP`.

```python
cemetery = world.building("cemetery", p(470, 140), R=40)
self.line("s11.032", ..., cemetery.add_stone(run_time=0.8), cues=(...))
```

`building()` also knows "house" (`House`, with `sides=`, `dashed=`), "square_house"
(`SquareHouse`; `interior=False` a plain R 6 house), "noble_house" (`NobleHouse`), "ranks",
"hills", and "remote".

### Hills

`world.hills(rect, *, seed=0, mines=3, count=None) -> Hills`: wavy closed outlines broader than
tall filling `rect` (about 1.6 hills per height of width, in staggered rows), with `mines` hollows
inside, caverns (closed rounded hollows) and mine shafts (a shaft from near the top with dead-end
tunnels) by turns. `.outlines` (one path), `.caverns` (one path per hill holding its caverns and
shafts: `m.Create(hills.caverns)` draws them all, a `LaggedStart` over it hill by hill). 1.5 px at
every width, so the caverns show at CITY (partitions are not drawn there); z `MAP`.
`world.building("hills", TOWN.place("hills"), R=700)` is seven hills over y 700 to 1400.

```python
hills = world.hills((25.0, -2.0, 29.0, 1.2), seed=11, mines=2)                 # s11 room 4
hills = world.building("hills", world.TOWN.place("hills"), R=700)              # s18.033
m.LaggedStart(*(m.Create(c) for c in hills.caverns), lag_ratio=0.1)
```

### Apartments

`world.apartment(mouth, heading=0.0, *, length=1.3, depth=0.45) -> Apartment`: a Women's
apartment for any house, two partitions `depth` apart and `length` long **running from the mouth
toward `heading`**, closed at the inner end, open at the mouth; 1.5 px, seen as inanimate lines.
`.anchor` (its middle, where a Woman stands facing out along `heading + π`), `.mouth`,
`doorway()`.

```python
room = world.apartment(p(0, -1.0), NORTH, length=1.3, depth=0.45)      # s04.045: anchor (0, −0.35)
rooms = [world.apartment(p(-3.4, y), WEST, length=2.4) for y in (1.8, 0.2, -1.4)]   # s12 shot 7
```

### The town

`Town`'s methods are class methods (one map): `world.TOWN.street_points(...)` and
`world.Town.street_points(...)`, as docs/library_requests.md #63 writes it, are the same call;
likewise `place`, `lots`, `building`, and `build`.

`Town.PLACES` keys (for bible § 11.4): "hall", "chamber", "ranks", "prison", "university",
"square_house", "neighbor_house", "circle_house", **"chromatistes_house"** (new: (−306, 152), a
house of R 6.0, its lots at x −306, y 144 to 160 left out at every detail), "theater", "palace",
"market", "school", "isosceles_hospital", "regular_hospital", "gymnasium", "cemetery", "asylum",
"barracks", "manufactory", "city", "hills", "plain", "south", "remote". `Town.place(name)`,
`Town.building(name)`, `Town.lots(rect)`.

`Town.build(rect, *, detail="full", skip=())`: `skip` leaves named places out (a place drawn on its
own). New: the result's `.places` holds the named places' buildings in it by name ("plan": only
those that are not houses), and **"plan" is three leaves**: roofs, walls (with the Men's doors'
jambs), and `.women_doors`, the Women's doors' jambs (s04 #20).

```python
town = world.TOWN.build((-600, 0, -440, 120), detail="plan")
town.women_doors.animate(rate_func=m.there_and_back, run_time=2.0).set_stroke(
    st.EDGE, width=st.shot().sw(8.0))                     # s04.067b: every Eastern door glints
district = world.TOWN.build((-386, 107, -226, 197), detail="full")
house = district.places["chromatistes_house"]             # a House of R 6 to paint (s08)
```

At TOWN width a jamb is about 1.4 px long, so `m.Indicate(town.women_doors, color=st.EDGE, ...)`
(as s04.067b writes it) brightens single pixels; tween the leaf's width with its color, as above
(`review/lib2_town_plan.png`).

`Town.street_points(rect, n, *, seed=0, spacing=1.0) -> list[tuple[np.ndarray, float]]` (s01
LR2): points on the streets' center lines (north-south at x = 18k + 9, cross streets at y = 80j)
inside `rect` and the city, at least `spacing` apart, clear of every special place's building
(by 1 u), each with its street's heading (NORTH or SOUTH, EAST or WEST, seeded); fewer than `n`
if the streets in `rect` hold fewer.

```python
folk = [fg.make(kind, heading=h, lite=True).move_to(q)
        for (q, h), kind in zip(world.TOWN.street_points((-610, 45, -488, 115), 40, seed=2), kinds)]
```

### Rain, fog, the South

`Rain(*, area=None, density=0.5, speed=9.0, length=0.5, blockers=(), seed=0, frame=None)`,
`start(*, sweep=False)`, `stop(*, drain=False)` as built (for bible § 11.4: `frame` is the camera
frame `area=None` follows; a `FlatScene` gives it on `add`).

`Rain.begin(*, sweep=True, run_time=0.1) -> m.Animation` and `Rain.end(*, drain=True,
run_time=0.1) -> m.Animation` (s02 LR4; *updater*): a cue's short animation that starts or stops
the rain as it begins. `begin()` hides the rain's streaks when it is called, so a rain added before
its cue does not hang still; the play brings the rain into the scene if it is not there.

```python
rain = world.Rain(area=None, frame=self.camera.frame, blockers=houses)
self.line("s02.005", rain.begin(sweep=True), cues=("Moreover the rain",))
self.line("s02.008", rain.end(drain=True), cues=(...))
```

`FogWash.roll_in(*, run_time=3.0) -> m.Animation` (s06 LR4): the wash arrives from its area's edges
inward (eight soft bands by distance from the edge fade in one after another and hand over to the
wash at the end; pure tweens, nine image leaves while it plays, one after). It hides the wash when
called; do not drift it in the same play.

**The wash covers its area and no more.** `FogWash(area, *, opacity=0.08, seed=6, margin=None)`: `margin` (default 0,
`FogWash.MARGIN`) is how far the image reaches east from the start. `drift(duration)` widens the
image eastward when it is written, by just what that drift needs, from the noise's own
continuation (the noise tiles, so no seam shows), so a drifting wash never uncovers its area
(s06.007's 15 s drift, s05.063's two); while it drifts, what has moved west of the area shows
there, so a drifting wash should cover the frame, as s06.007's does. Every wash the scripts write
works as written.

```python
fog = world.FogWash((-6.2, -0.3, 6.2, 3.4), opacity=0.12)               # s06.006, as written
self.line("s06.006", m.Create(band), fog.roll_in(run_time=3.0), ..., cues=(...))
fog = world.FogWash((-716, 511, -684, 529), opacity=0.10)               # s06.007
self.line("s06.007", m.AnimationGroup(m.FadeIn(quote), fog.drift(15.0), ...), cues=(...))
```

`world.south_field(area, *, spacing=2.0, gain=1.0) -> m.VGroup` (s04 #21): arrows lengthening
evenly toward the bottom of `area` to `gain` times their length at the top.

```python
m.FadeIn(world.south_field((-6.5, -3.6, 6.5, 3.2), spacing=0.9, gain=2.5), lag_ratio=0.02)
```

### Tablets

`world.tablet(center, *, length=1.2, angle=0.0, marks=9, seed=0, bundle=0) -> Tablet`: a tablet,
which in Flatland is a Line: a `STONE` base line (2 px at ROOM) with `EDGE` marks on it at the
people's edge width (3 px at ROOM).

- `marks=n`: n seeded ticks, 0.03 to 0.12 u, opacities 0.4 to 1.0 in four bands, one path per band
  (cheap: a 40-mark register is at most five leaves); `.marks` is the bands' group, for
  `m.Write(tablet.marks)`.
- `marks=[(start, end, luminance), ...]` in fractions of the length: one leaf per mark, opacity
  0.25 + 0.75 × luminance; start = end is a dot (0.02 u). **`marks=()` is an empty tablet to
  write on.**
- `bundle=n`: n tablets 0.07 u apart inside a closed rectangle, a closed book (its cover is what
  the strip sees).
- The strip sees the tablet itself (`seen()`): each mark a segment at its luminance, the base line
  (0.45) where no mark lies, so a viewer's tablets are "segments of one line differing in size and
  brightness" (bible § 4.5). Ticks at opacity 0.4 (luminance 0.2) are darker than the bare line.

Methods (list-marked tablets; a counted tablet or a bundle refuses with a `ValueError`):

```python
write(i, mark, *, run_time=0.6)    # i = the next index: the mark grows from its start;
                                   # an existing i: the mark moves and brightens to the new one
rewrite(i, *marks, run_time=0.8)   # mark i becomes one or more marks (later indices shift)
erase(*, run_time=0.6)             # every mark fades; the tablet is empty again
pulse(i, *, gain=1.6, run_time=0.5)  # mark i swells in width and brightness and settles on the
                                     # mark as written (even if it takes over a write still
                                     # running); the strip sees it gain times as bright at the peak
restroke(shot=None)
```

All are pure tweens; several calls on one tablet chained in one play (a `Succession` of writes)
make that play run frame by frame (one leaf, several tweens), which costs little.

```python
tablet = world.tablet(H(0.70, 3.85), length=1.0, angle=0.0, marks=())          # s21.026
self.line("s21.027", tablet.write(0, (0.48, 0.52, 1.0)), tablet.rewrite(0, (0.25, 0.75, 0.9)),
          tablet.rewrite(0, (0.05, 0.27, 1.0), (0.28, 0.50, 0.6), (0.51, 0.73, 1.0),
                         (0.74, 0.96, 0.6)), cues=(...))
page = world.tablet(H(1.15, 3.00), length=0.8, angle=np.pi / 2, marks=())       # s22
m.Succession(*(page.write(i, mk, run_time=0.25) for i, mk in enumerate(cube_marks[:8])))
m.LaggedStart(*(page.pulse(i) for i in range(32)), lag_ratio=0.08)
pile = [world.tablet(H(x, 3.00), length=0.8, angle=np.pi / 2, marks=14, seed=k) for k, x in ...]
cell_tablet = world.tablet(p(214.15, -246.24), length=0.9, angle=np.pi / 2, marks=[(0.49, 0.51, 1.0)])
volume = world.tablet(p(6.0, -2.6), length=0.8, marks=6, bundle=5)              # s12
```

### Props

`world.prop(kind, at, *, heading=np.pi / 2, size=None, color=None) -> Prop` (s08 LR10): inanimate,
2 px (wall width; a pigment 1.5 px, as s08 shot 8's table gives it), z `INANIMATE`, styled, seen by
the strip at 0.45 in its color. "baton" (a 0.6 u
segment, round caps), "crown" (a closed zigzag of five points, 0.5 u wide, points toward
`heading`), "pencil" (a slender 0.6 u wedge pointing along `heading`, its point an
`ABBOTT["vermilion"]` dot of radius 0.04 u), "gun" (a 1.2 × 0.16 u bar, vermilion unless
`color=`), "pigment" (a 0.4 × 0.12 u bar). `size` is its length (the crown's width); `color=None`
is the kind's own (`STONE`, the gun's vermilion).

```python
shelf = [world.prop("pigment", p(-482.0 + 0.6 * (k % 6), 9.6 - 0.5 * (k // 6)), color=c)
         for k, c in enumerate(colors)]                    # s10's plundered shop
crown = world.prop("crown", p(0, 1.0))
```

### Costs

Everything here is static except `Rain` (an updater, negligible draw cost), `HourGlass.flow` (an
updater, negligible), and `Rain.begin`/`end` (they start or stop the rain's updater). A town plan is
three leaves; a counted tablet at most five; a written tablet one leaf per mark; `roll_in` nine
image leaves while it plays. Door lines and lock dots are added only when first used.

## 9. Sight

`flatland/sight.py`: the sight strip, its brightness curve, Lineland's two pips, the strip as a still picture (bible § 4, § 11.5). `strip` is what `self.sight(...)` returned.

### Rules for every strip

- **The strip sees only what is in the scene.** A figure (or a `Thing`'s path) in the strip's world
  is seen while it is in the scene: one that has not appeared yet, or has vanished (`vanish`,
  `FadeOut` take it out of the scene), is not. Inanimate lines, gathered once when the strip is
  built, are always seen. So add the world before `self.sight(...)` or let figures `appear()`
  later; never rely on the strip seeing something you have not added.
- **Visibility changes are procedures.** `show`, `hide`, `switch_to`, `hide_label`, and
  `show_label` set opacities frame by frame; they never tween the strip's parts (a tween left the
  backing, ticks, and label behind when the frame moved). The strip runs frame by frame anyway, so
  this costs nothing.
- **Point at the strip with `strip.indicate(...)` and `strip.flash(...)`, not `m.Indicate` or
  `m.Flash`**. "Indicate on the strip's curve" (s15.042, s16.004) is
  `strip.indicate()`, "on the flat curve, `STONE`" `strip.indicate(color=st.STONE)`, "on the
  strip's segment" (s16.004) `strip.indicate("line")`; s06.017's flash on the curve's peak is
  `strip.flash(color=st.EDGE, flash_radius=0.2)`. A tween of a strip part played while the frame
  moves (every breath) left the part behind for good (*measured*: `m.Indicate(strip.bands)` in a
  pan, the line 77 px from its label; 7.6 px in a breathing beat); the strip now puts such a part
  back at its next frame, by an invisible mark that nothing tweens, so a stray `m.Indicate` does
  no lasting harm, but it scales the part (the line by 1.2 overruns the strip's ends) and paints
  every stop of the line, lit or not.
- **Families gained an invisible mark** that fixes where the group is: `SightStrip` [5],
  `LineSight` [3], `StillStrip` [4]. The earlier members keep their indices.
- **Attach again after `hide()`.** A strip, a still strip, and a `LineSight` hidden (so detached)
  can be attached again, laid out for the frame as it is then (s14: one `LineSight` serves every
  "strip on" block).
- **A viewer without a title keeps the label.** `look_from` and `switch_to` with `label=None`
  name a viewer that has a `title` ("the Merchant’s view"); an `Eye` keeps the present label
  (s06.019a turns to eye (2) and keeps "the Square's view"). Pass `label=""` for none.
- **The previous viewer is seen after a switch if it was part of the strip's world** (the Square,
  when the strip was built over the scene's world). A viewer built after `sight()` is not added;
  pass `world=` to see it.
- **`Thing(figure)` sees the figure whole.** Wrapping anything with `vertices()` (a figure, a
  hypothetical figure from `Figure.hypothetical()`, whose own `seen()` is empty) shows its
  outline, closed for a polygon and open for a Woman, in `EDGE` unless `color=` is given, dashes or
  no dashes. A plain path is seen by its curves, as before.
- **The strip asks a figure again when its look or paint changes** (every side of a painted
  figure), or when a fade scales it (the pivot ring's paint), not only when it moves; a figure's
  `seen()` reads the luster, the shaded ends, and the colors it shows, so the strip follows
  `luster_to`, `look_to`, `shade_ends`, a paint, a Bill, and a drain frame by frame.
- **A fading figure fades in the strip.** A figure is seen at the opacity it shows, over what lies
  behind it (`Sightable.alpha`, one group per figure, so it hides its own far sides). `appear`,
  `vanish`, `FadeIn`, `FadeOut`, and `shatter` fade its segment with the plan, and a Section in a
  `pass_to` grows and fades in or out as the pass draws it. To swap figures on one word, see both
  before the line (`strip.see([old, new])`, s09.022), and the strip cross-fades as the plan does.

### Heights (ruling 28)

```python
sight.BACKING_PX        # 130: the plain strip's backing, 45 to 175 px above the frame's bottom
sight.CURVE_BACKING_PX  # 347: with curve=True, 45 to 392 px
sight.SAFE_PX           # 180: keep plan-view action above the bottom 180 px (bible § 4.1)
sight.CURVE_SAFE_PX     # 392: ... above the bottom 392 px with the curve (bible § 4.5)
sight.ROW_PX            # 144: how far row=1 raises every part (its line 240 px up)
sight.ROW_SAFE_PX       # 330: the safe zone with two plain strips
strip.top_px            # the backing's top edge above the frame's bottom, px, for this strip
```

At a frame of height h (8 at ROOM) centered on y = c, plan action stays above
`c - h / 2 + h * sight.CURVE_SAFE_PX / 1080` with a curve strip (ROOM at c = 0.6: y > −0.50).

### Changing the viewer on a word

#### `SightStrip.switch_to(viewer, *, label=None, world=None, fog=None, run_time=0.4) -> m.Animation`

A cueable change of viewer: over the first half the bands, curve, label, and cone dim to the
backing; at the midpoint `look_from(viewer, label=label)`, `see(world)` (if given), and
`set_fog(fog)` (if given) apply; over the second half they return. A procedure. A hidden strip
changes and stays hidden. `look_from`, `see`, and `set_fog` stay for changes between lines.

```python
strip.switch_to(tradesman, label="a Tradesman's view")                     # s06.034
strip.switch_to(sight.Eye(p(-504.0, 97.0), NORTH), label="your view")
strip.switch_to(sight.Eye(eye_pt2, np.radians(198)), world=[physician2], fog=fog2)   # s06.019a
```

### A fog that changes visibly

#### `SightStrip.fog_to(fog, *, run_time=1.5) -> m.Animation`

Each ray shows `(1 − s) · v_old + s · v_new`, s eased from 0 to 1, v_old and v_new its brightness
under the two fogs (bible § 4.2); at the end `set_fog(fog)`. Reaches `FOG_CLEAR` smoothly; the
curve follows. A procedure (the contract's *updater*). Cost: two casts a frame while it plays
(street: 2 to 7 ms).

```python
m.AnimationGroup(fog.roll_in(run_time=2.5), strip.fog_to(sight.FOG_DENSE, run_time=2.5))  # s06.010
strip.fog_to(sight.FOG_CLEAR, run_time=1.0)                                                # § 16
```

`set_fog(fog)` stays: the change at once.

### Static brightness curves

Both need a strip built with `curve=True` (else `ValueError`) and return a `CurveTrace`: a world
mobject that follows the strip through pans, zooms, and breathing by its own small updater (one
`set_points` a frame, negligible), not part of the screen layer, so **`m.FadeIn(trace)` brings it
in and `m.FadeOut(trace)` takes it out**, as the scripts write. The strip's `hide()` fades the traces
in the scene with it, and `detach()` (or `unsight()`, `clear_shot()`) removes them. 2D scenes only.

#### `SightStrip.freeze_curve(*, opacity=0.45) -> CurveTrace`

A copy of the present curve, `STONE` at `opacity`, at the live curve's place, under it (z 20.5):
the Merchant's peak kept under the Physician's hump. Take it just before the line.

```python
trace = strip.freeze_curve(opacity=0.45)          # before s06.019a
self.line("s06.019a", ..., m.AnimationGroup(m.FadeIn(trace), strip.switch_to(...), ...), ...)
```

#### `SightStrip.reference(things, *, viewer=None, dashed=True) -> CurveTrace`

The curve a viewer (default the strip's, as it is now) would see of `things` that are not in the
scene, alone, through the strip's fog and field of view: `STONE` at 0.7, dashed 6 px on 6 px off,
over the live curve (z 21.5). `things` is one figure or several.

```python
woman_at_SP = fg.Woman(length=2 * section.radius(), heading=EAST).move_to(SP)   # not added
reference = strip.reference([woman_at_SP])                                       # s15.037
... "a Woman, seen sideways" → m.FadeIn(reference) ... "too rapidly" → m.FadeOut(reference)
```

#### Pointing at the strip: `flash`, `indicate`; `curve_point`, `line_point`, `lit_range`

##### `SightStrip.flash(index=None, *, part="curve", color=None, flash_radius=0.1, line_length=0.2, num_lines=12, run_time=1.0) -> m.Animation`

`m.Flash`'s burst (same look, same arguments) at a point of the live curve (`part="curve"`,
needs `curve=True`) or of the seen line (`part="line"`), riding with the strip. `index` is a ray
(0 the viewer's left), None for the brightest, or "first" / "last" for the ends of what is lit,
taken when the flash begins. A procedure. Use it for the scripts' flashes on the strip: an
`m.Flash(strip.curve_point())` built before the line keeps its world point while the strip rides
the breath (*measured*: 4 px off by the middle of a 9 s line at ROOM, more with a later cue or a
camera move).

```python
strip.flash(color=st.EDGE, flash_radius=0.2)                     # s06.017's flash on curve_peak_point
m.AnimationGroup(strip.flash("first", color=st.EDGE),            # s15.037: the live curve's two ends
                 strip.flash("last", color=st.EDGE))
```

##### `SightStrip.indicate(part="curve", *, color=None, run_time=1.0) -> m.Animation`

A part brightens toward `color` (None: `EDGE`) and back, nothing moving: `"curve"` (its color,
and twice as wide at the peak; needs `curve=True`), `"line"` (what the seen line shows, toward
`color` where it is lit, the glow bands two and a half times as strong: "the strip's segment"),
`"label"`. A procedure.

```python
strip.indicate()                         # s15.042 "Indicate on the strip's curve"
strip.indicate(color=st.STONE)           # s16.004 "Indicate on the flat curve, STONE" (it thickens)
strip.indicate("line")                   # s16.004 "Indicate on the strip's segment"
```

##### `curve_point(index=None)`, `line_point(index=None)`, `lit_range(floor=0.02)`

`curve_point` is where the live curve is now at ray `index` (row 0 the viewer's left; None its
highest point), in world coordinates; `line_point` the same on the seen line (None its brightest
ray); `lit_range` the first and last rays brighter than `floor`, or None. For anything else a
scene must place at the strip; for flashes prefer `flash`.

### Two strips at once

#### `SightStrip(..., row=0)`; `self.sight(..., row=1)`

`row=1` raises every part of bible § 4.1 by 144 px (its line 240 px above the bottom edge); its
backing reaches down to the first row's (144 px tall), so no plan line runs between the two.
Each strip has its own viewer, world, fog, label, and updater, 480 rays each: in § 8 and § 9 each
sees one figure (well under 1 ms a frame); over a street of 30 milling figures, each seeing them
all, the two take 8 to 13 ms a frame together on this machine under load (pass `n=240` to each,
`self.sight(..., row=1, n=240)`, if such a shot misses the budget). The scene keeps the rows:
a new strip replaces a hidden one in its row; one still showing stays until its own `hide()` or
`unsight()`, which hides every row.

```python
upper = self.sight(gray_square, world=[gray_pentagon], fog=sight.FOG_STREET, label="a Square's view", row=1)
lower = self.sight(soldier, world=[chromatistes], fog=sight.FOG_STREET, label="a Soldier's view")
... "No one now needed" → m.AnimationGroup(upper.show(), lower.show())      # s08.011
```

### Lineland's view

#### `LineSight(viewer, world, *, label=None, also=())`

- **What it sees.** Linelanders (by `extent()`), and plane figures and things where they touch,
  cut, or lie on the Line: a corner on the Line (within 1e-4 u) is a point, a side lying on it or a
  figure across it a stretch, a `Thing` lying on it (a dim `STONE` segment) a stretch. They come from
  the world's members (anything with `seen()` among them too); once attached, **every plane figure
  in the scene** (a `figures.Figure`; a hypothetical one shows nothing) and **every Linelander in
  the scene on the world's Line** that is not imagined (so `LineSight(king, world, label="the
  King's view")` sees the Square's vertex in s13.011a, s13.022, s13.037, and s14.005, and s13.027's
  trio, as the scripts write it); `also=`; and the figures the world's `cut_by` registered (`LineWorld.cutters`). Only
  what is in the scene: the Square who has vanished is not seen, and appears again with
  `square.appear()`; a Linelander who vanished in place (`vanish`, s13.031: still in the world,
  `visible` 0) is not seen either.
- **`also=`** is for things lying on the Line, which nothing can tell from the Line's own drawing:
  a `sight.Thing`, or a plain path (taken as `Thing(path)`), so the path itself can be faded.
- **Flashes.** When the nearest thing one way changes, that pip's ring (a 2 px `EDGE` square
  outline) leaves the glow's edge and grows from 40 to 80 px as it fades, in 0.3 s
  (`sight.FLASH_SECONDS`): the Square's vertex 0.12 u off in place of a neighbor at 0.12 to
  0.18 u, both showing at about 0.83. Things that take each other's place exactly
  (`sight.FLASH_MIN_D`, 1e-4 u) do not flash: s13.026's visitors.
- **`.pips`** is (north, south), each a group of glow (40 px), core (24 px), and ring. Script them
  with ordinary animations: `set_opacity(k)` keeps each glow at a quarter of its core, so a pip dims
  and comes back to its normal look. Never `FadeOut` a pip (a remover splits the view). The pips'
  updaters keep each pip at its place by the view's mark, so these tweens may play while the frame
  breathes or moves.
- `nearest() -> ((thing or None, d), (thing or None, d))`, north then south; `distances()` as
  before; `values` the two brightnesses.
- `show()` and `hide()` are procedures (the pips from their present opacity); `hide()` detaches;
  `attach(self)` again before the next "strip on" (s14 builds one `sight` and shows it in many
  blocks).

```python
sight = LineSight(king, world, label="the King's view").attach(self)       # s13.011a, as written
self.line("s13.011a", ..., m.AnimationGroup(world.halt(), ..., sight.show()), cues=(...))
m.Indicate(sight.pips[1], color=st.EDGE, scale_factor=1.3)                    # s13.026, s14.005
sight.pips.animate(run_time=0.6).set_opacity(0.0)                            # s14.040, and back:
sight.pips.animate(run_time=0.6).set_opacity(1.0)
sight.pips[0].animate(run_time=0.4).set_opacity(0.2)                         # s14.087
self.play(sight.hide(), run_time=0.3)                                        # s13.023
sight.attach(self)                                                           # s14: the next block
# s13.026: the visitors are Linelanders, seen once FadeIn adds them; the thing is a plain path
visitor_thing = m.Line(p(x0, LINE_Y), p(x0 + 0.3, LINE_Y)).set_stroke(st.STONE, width=2, opacity=0.6)
demo_view = LineSight(viewer, demo, label="a Man's view", also=[visitor_thing])
... "thing—each" → AnimationGroup(FadeOut(visitor_boy, run_time=0.25), FadeIn(visitor_thing, run_time=0.25))
```

`FadeIn(sight.Thing(...))` fails (a `Thing` is not a mobject): pass the path itself in `also=`,
or fade `thing.vm`. The visitors' near ends must coincide within `FLASH_MIN_D` (1e-4 u), or each
swap flashes; place each by its `extent()`.

### The still strip, the label, the backing

#### `sight.still_strip(rows=None, *, label=None, backing=False) -> StillStrip`

The strip's look as a still picture with no updater (s18 LR1), laid out in screen units and used
as the strip is: **built hidden**, `still.attach(self)` puts it in the screen layer (pinned in 3D;
a live member in 2D, carried with the frame), `still.show(run_time=0.6)` fades it in,
`still.hide(run_time=0.6)` fades it out and takes it away. Members `.backing`, `.line` (glow
34 px, glow 18 px, the 8 px line), `.ticks` (center, ends), `.label`. `rows`: (n, 4) RGBA rows
(`cast`, or a strip's `rows`) or (n,) brightness values; None for a seeded street view computed
once by `cast` (16 figures of three to eight sides, three Women, house fronts, `FOG_STREET`).
`label=None` means none. The backing is transparent unless `backing=True` (over a cover or a void
it would read as a box). `show`, `hide`, and `swim` are procedures that set paint only, so nothing
they play fights the frame's moves; do not `FadeIn` or `FadeOut` it (built hidden, a `FadeIn`
shows nothing, and a remover splits the screen layer).

#### `StillStrip.swim(amplitude_px=40.0, *, period=1.5, run_time=None) -> m.Animation`

The gradient slides to and fro along the line, ±`amplitude_px` (at most 64: the still strip keeps
64 px of view beyond each end; given rows are padded with ground), the line's ends staying put.
The swings are fitted to the run time when it begins (a line may lengthen it), so it ends where
it began. `run_time=None` is two swings. A procedure, not the pure tween LR1 asked for: a tween
writes its leaves' points too, and in a `FlatScene` it left the line 1.7 px off its label after
one breathing beat (*measured*); in s18's `SpaceScene` every play runs frame by frame anyway.

```python
still = sight.still_strip(label="the Square's view").attach(self)          # s18.002, before the line
... "a dizzy, sickening sensation of sight" → m.AnimationGroup(still.show(), still.swim(40, period=1.5))
... "a Line that was no Line" → still.line.animate(run_time=1.5).move_to(...).stretch(6, 1).set_opacity(0)
```

The rise of `still.line` is a tween of its points: fine in 3D, where the pinned screen layer does
not move; in a `FlatScene`, play it in a beat without a camera move. "Rises to the frame's middle"
is `move_to(m.ORIGIN)` in 3D (the pinned layer is laid out about the origin). The label and ticks
stay at the bottom while the line rises: play `still.hide()` when the shot is done with them
(*measured* in a `SpaceScene` at phi 89°: the strip stays pinned, the line rises, thickens, and
fades over the uncovering plane).

#### `SightStrip.hide_label(*, run_time=0.6) -> m.Animation`, `show_label(*, run_time=0.6)`

The label alone fades out, or back (s09 LR6); the strip goes on. Procedures. A label hidden this
way stays hidden through `switch_to`.

```python
m.AnimationGroup(upper.hide_label(), lower.hide_label())                    # s09.027
```

#### A Woman's luster in the strip

`Woman.seen()` multiplies her body and both end points by her luster and her shaded ends, as they
show: the strip brightens with `luster_to` (s12.034; the bride's point 167 to 188 in
`lib2_luster.png`) and shades off with `shade_ends` (s09.026) frame by frame.

```python
m.AnimationGroup(strip.show(), bride_c.luster_to(1.25), ...)                 # s12.034
```

#### `SightStrip.set_backing(color, *, opacity=0.9) -> SightStrip`

The backing takes the color of the ground it stands on, so it reads as ground, not as a box:
§ 20's Vacuum, `strip.set_backing(st.POINT_VOID)` right after `self.sight(...)`.

### Costs

| Thing | Cost (this machine, 1920 × 1080) |
| --- | --- |
| a strip's frame, street of 30 figures all moving | 3 to 7 ms (cast 1.2 ms, figures' `seen()` and poses 1.2 ms, the scene walked once for what is in it 0.06 ms) |
| a strip's frame when nothing moves | about 1 ms (nothing cast) |
| `fog_to` while it plays | twice the cast |
| two strips (`row=1`) | the sum; 8 to 13 ms over 30 milling figures, under 1 ms in § 8, § 9 |
| `CurveTrace` (frozen trace, reference) | one `set_points` a frame |
| keeping the strip's parts in place | a bounding box per part a frame (about 0.1 ms) |
| `indicate`, `flash` | a repaint a frame while they play; `flash` sets 12 short paths |
| `LineSight` | two pips, each asks the world and walks the scene once a frame: 1.6 ms for both over § 14's world (29 Linelanders and the Square) |
| `StillStrip.swim`, `show`, `hide` | procedures over four leaves (negligible) |

## 10. Diagrams

`flatland/diagram.py`: diagrams in the manner of the book's figures (bible § 11.7). Sizes and offsets are for the ROOM shot and scale with the shot (letters 40, captions 36, readouts 42 in `EDGE`; lines `STONE` at 1.5 px); every drawing is styled.

### Rules for every diagram

- **`shot=` on everything that sets text or strokes** (#49). A line's animations are all made
  before it is spoken, and a zoom sets the shot only when it ends: text that first shows after a
  zoom in its own line is built for the shot it is read in, `dg.readout("3³", at,
  shot=st.Shot(st.CLOSE))`, `dg.angle_mark(apex, a, b, radius=0.35, shot=st.Shot(44.0))` (its
  arc's width, label, and gap). The helpers that take it: `letter`, `letters`, `segment`,
  `sight_line`, `arrow`, `eye_glyph`, `glance`, `seen_bar`, `angle_mark`, `readout`, `counter`,
  `angle_counter`, `courtesy`, `tally`, `ruler`, `equal_marks`, `brightness_curve`, `side_view`,
  `sphere_side`, `magnifier`, `rings`, `sweep`, `dissolve`, `plot`, `bars`, `waveform`,
  `ChordChart`, `constitution`, `bill_diagram`, `world_thumb`, `cloud` (default: the screen
  layer's ROOM shot), `arc_label`, `oblique_cube`, `flat_cube`, `wire_cube`, `oblique_sweep`,
  `protractor`, `dashed_copy`, `dashed_circle`.
- **Dashes are 6 px on, 6 px off, one leaf.** `DashedPath` cuts each subpath into straight
  pieces of equal length, four to a period, a whole number of periods (an open subpath starts
  and ends with a dash), so any shape dashes evenly in one path; `restroke` cuts it again for a
  new shot. Dashed rings keep their dashes about 6 px while they grow.
- **Reading a figure "when it begins".** `ManimGX` computes a play of tweens in one batch and then
  derives every part's keyframes at the play's start. A tween that reads a figure it does not
  drive (rings from its eye) stands the figure among its keys until it begins, as
  `Figure.speak` does: the play stays one batch while the figure stands, and goes frame by frame
  (each part beginning at its own moment) only when the figure moves earlier in the same play
  (*tested*: `test_pure_tweens`).
- **Counters count by procedure.** `m.ChangeDecimalToValue(c, n)` reads its start when the call
  is written, so a `Succession` of them (or two in one line) jumps back to the first value at
  each step; use `c.count_to(n)`, which reads it when it begins. Never `c.animate.set_value(n)`
  (it blends the digits' shapes). Counting runs the play frame by frame. A counter keeps its
  glyphs' opacity as it counts, so `m.AnimationGroup(m.FadeIn(c), m.ChangeDecimalToValue(c,
  n))` fades it in while it counts (list the fade first). In the screen layer a `Counter`, an
  `AngleCounter`, a counting `Courtesy`, a `Tally`, and a `ChordChart` are live by themselves,
  and so is a group holding one (`add_to_screen` looks through the family).
- **Animations read what they act on when they begin.** Rings from a figure, counts,
  `dissolve`, `combine`, `fold`/`grow`, `sweep(to)`, `veil_to`, `show_state`, `rise`, and
  `reveal` take the drawing as it stands when their cue comes, so earlier cues of the same line
  may move, fade, or light it. Made when written (call them in the order they play, on a
  drawing that does not move before them): `sweep`'s trails (from where `mob` stands), `ripple`,
  `flicker`'s second readout, `from_plan`, `ChordChart.drop`, `add`, and `restore`,
  `Constitution.lose` and `sag`; `recall` follows a cube only through its card lines.
- **Things that may move are rebuilt where they stand.** `Plot`, `ChordChart`, `ObliqueSweep`,
  `WireCube`, and the Constitution's beam carry a local frame (three invisible points), so
  `add_curve`, `set_state`, `set_h`, `set_folded`, and `sag` work after the drawing was moved or
  scaled.
- **Tweens begun later take a leaf over.** A tween begun after another on the same path stops
  the first (`ManimGX`). This matters for a dissolve during a zoom: see `dissolve`.

### The diagrams

#### `dg.rings`

```python
rings(at: np.ndarray | Figure, *, count: int = 2, r0: float = 0.1, r1: float = 0.9,
      run_time: float = 1.1, gap: float = 0.25, color=None, opacity: float = 0.30,
      px: float = 1.5, dashed: bool = False, returning: bool = False, z: float | None = None,
      shot: Shot | None = None) -> m.Animation
```

Speech rings with no figure behind them: each circle starts `gap` s after the last, grows from
`r0` to `r1` (`rush_from`, as `Figure.speak`'s) while fading from `opacity` to 0, introduced and
removed. `EDGE`; `dashed=True` draws them `STONE` dashed (imagined sound, a purge's front);
`returning=True` grows one out and closes it back in, fading only as it returns (the Point of
§ 20). A figure as `at` means its eye point when the first ring begins (see the rules). z is
`Z.UNDER` (under figures, over houses), as `Figure.speak`'s; bible § 1.6 lists rings at 5.
Pure tweens: a dashed ring is a keyed tween (up to 24 states) so its dashes stay 6 px.

```python
dg.rings(p(-567.0, 39.0), count=3, r0=0.3, r1=16.0, run_time=3.0, gap=0.5, opacity=0.30)
dg.rings(p(0, 0), count=1, r0=60.0, r1=900.0, run_time=2.5, opacity=0.35, dashed=True)   # CITY
dg.rings(talker, count=1, r1=0.3, run_time=0.4)          # from his eye, wherever he is then
dg.rings(M, count=1, r1=1.5, run_time=1.6, returning=True)
```

#### `dg.arrow`

```python
arrow(a, b, *, px: float = 1.5, color=None, dashed: bool = False, tip: float = 0.14,
      shot=None) -> Arrow
```

A styled straight arrow, `STONE`, with a filled triangular tip `tip` u long at ROOM width (it
scales with the shot like the letters); `dashed=True` dashes the shaft (6 on, 6 off). An
`Arrow` (a group: `.shaft`, `.tip`) with `get_start()` and `get_end()`, so `m.GrowArrow`,
`m.Create`, and `m.FadeIn` all work.

```python
m.GrowArrow(dg.arrow(p(29.4, 0.45), p(29.4, -1.15)))
pressure = m.VGroup(dg.arrow(p(7.2, -0.4), p(7.95, -0.4), dashed=True),
                    dg.arrow(p(10.8, -0.4), p(10.05, -0.4), dashed=True))
```

#### `dg.plot`, `dg.bars`

```python
plot(f_or_xs, ys=None, *, x: tuple[float, float], y: tuple[float, float], origin=None,
     width: float = 6.0, height: float = 3.0, px: float = 2.5, color=None, axes: bool = True,
     x_ticks=(), xlabel: str | None = None, caption: str | None = None, shot=None) -> Plot
Plot.add_curve(f_or_xs, ys=None, *, color=None, px=None, caption=None, name=None) -> curve
Plot.curve_of(f_or_xs, ys=None, *, color=None, px=None, caption=None) -> curve   # not added
Plot.curve_between(x0, x1, *, curve=None) -> curve                             # not added
Plot.point(x, y) -> np.ndarray
bars(values, *, origin, width, height, gap: float = 0.25, color=None, shot=None) -> Bars
```

A clean period chart: `STONE` axes with three small ticks each (or `x_ticks` with numerals at
36), the curve in `EDGE` at 2.5 px through 64 samples of a function (or through given points,
smoothed), captions italic 36 `STONE` (`xlabel` under the axis, `caption` at the curve's right
end). The ranges are required, so curves share one scale. Family: [0] `.axes`, [1] `.ticks`
(each a mark and its numeral), [2] `.curves` (`.curve` the first), [3] `.labels`; each curve has
`.caption` (not a child of it) and `.f`. Every function curve has 63 segments, so `m.Transform`
between two curves of a chart is clean. `name="fertility"` sets `plot.fertility`.

`bars`: `STONE` bars (fill 0.55) of equal width on a baseline, heights in proportion (the
largest `height`), no numbers: `.bars` (each growable with `m.GrowFromEdge(b, m.DOWN)`),
`.baseline`, `.slots` (the label place under each bar).

```python
chart = dg.plot(gains_f, x=(0, 8), y=(0, 2.1), origin=p(-3.6, -2.2), width=9.0, height=4.4,
                x_ticks=range(1, 9), xlabel="restrictions", caption="gains")
losses = chart.curve_of(losses_f, caption="losses")          # drawn in two strokes, so not added
losses_low, losses_high = chart.curve_between(0, 4, curve=losses), chart.curve_between(4, 8, curve=losses)
self.line("s04.025a", priest.appear(), m.AnimationGroup(m.Create(chart.axes),
          m.LaggedStart(*(m.FadeIn(t) for t in chart.ticks), lag_ratio=0.15),
          m.Create(chart.curve, run_time=2.5)), m.Create(losses_low, run_time=2.5), cues=(...))
hist = dg.bars([12, 9, 3, 2.5, 1.5, 1, 0.8, 0.6, 0.5], origin=p(-6.0, -1.2), width=12.0, height=3.2)
```

#### `dg.counter`

```python
counter(value: int, at, *, size: float = 42, commas: bool = True, shot=None,
        align: str = "left", italic: bool = False, color=None) -> Counter
Counter.count_to(value, *, run_time: float = 1.0, rate_func=m.smooth, words=None) -> m.Animation
agree(counter, words) -> None
```

A readout that counts: thousands separated by commas ("10,000") unless `commas=False` (the year
"1999"). A `Counter` is an `m.Integer` whose glyphs are New Computer Modern at their true
advances (*tested*: the same figures as `readout("140,000")`), with invisible struts so it
neither jumps up when a comma appears nor sideways when its first digit changes. `align` is the
edge that stays put as it grows: "left" (a corner at the top left), "right" (the lower right,
or a caption on its right), "center". Count with `count_to` or `m.ChangeDecimalToValue`
(procedures); set at once with `set_value`. A new row keeps the opacity of the glyphs it
replaces (*tested*: `m.FadeIn(m.Group(c1, cap1))` with `m.ChangeDecimalToValue(c1, 120)`
fades the number in with its caption; `ManimGX` would repaint each row at full strength).

**A caption in grammatical number.** A count from 0 under a plural caption passes "1 weeks";
give the caption to the count, `count_to(n, words=caption)`, and its last glyph (the "s") hides
while the counter shows 1 or −1, at the opacity of the caption's first glyph otherwise (so it
follows a fade). Where the singular is no prefix of the plural ("Woman" and "Women", "year
ago" and "years ago"), lay both on one place and give the pair, `words=(one, many)`: the agreeing
one shows at the opacity the shown one had when the count began, the other is hidden; call
`dg.agree(counter, (one, many))` once when they are built, so the right one shows before the
first count. Do not give a pair to a count that runs with its own fade-in (the pair would hold
the opacity the fade began with); a plural caption follows it. A procedure that sets paint only
(*tested*: `test_counter_caption_agrees`, every frame of a count 0 → 4 and a pair 0 → 2). Used in
s02.009b, s02.012, s04.027, s05.039, s10.039, s11.030b, s12.042, s14.044, and s22.040; s10's
"1 hour" keeps its own pair of labels.

```python
pop = dg.counter(6200, p(5.6, -2.9), align="right")
self.add_to_screen(pop)
self.line("s02.024", m.ChangeDecimalToValue(pop, 10400, run_time=2.5), cues=(...))
self.line("s10.001", populace.mill(9.0), m.Succession(*(count.count_to(k, run_time=1.0) for k in (1, 2, 3))), ...)
weeks = dg.counter(0, p(5.3, 3.2), shot=cards.SCREEN, align="right")
weeks_caption = st.text("weeks", 36, italic=True, shot=cards.SCREEN)
self.say("s22.040", m.Succession(weeks_lit.to(1.0, run_time=0.6),
         weeks.count_to(52, run_time=8.4, rate_func=m.linear, words=weeks_caption)), ...)
```

#### `dg.equal_marks(..., closed=)`

```python
equal_marks(vertices, *, count: int = 1, closed: bool = True, shot=None) -> m.VGroup
```

`count` ticks across the middle of each side; `closed=False` marks only the sides between
consecutive corners given (two sides of a triangle without the base). Two points mark one side.

```python
m.FadeIn(dg.equal_marks([base_left, apex, base_right], count=1, closed=False))
```

#### `dg.constitution`

```python
constitution(*, width: float = 9.0, pillars: int = 5,
             label: str = "The Constitution of Flatland", center=None, R: float = 0.52,
             shot=None) -> Constitution
Constitution.lose(i, *, run_time: float = 1.2) -> m.Animation
Constitution.sag(depth: float = 0.8, *, run_time: float = 2.5) -> m.Animation
Constitution.standing() -> list[Figure]
```

The frame of the State: `.beam` (roof width, 3.5 px at ROOM, `STONE`; two halves, so
`m.Create(c.beam)` draws it outward from its middle), `.label` (small caps 32, 0.55 u above the
beam), `.pillars` (a list, indices fixed: `fg.Priest(R=0.52)` tangent under the beam, evenly over
0.8 of its length, `fg.character("chief_circle")` in the middle), `.seats`. `center` is the
beam's middle, (0, 1.9) by default (S11 shot 3, S12C). `lose(i)` fades pillar i out (taken out of
the group when called) and fades in a dashed `STONE` empty seat. `sag` bends the beam: the
pillars still standing hold it where they stand and every other point drops by the square of
its distance from the nearest of them, the farthest by `depth`; with none standing, an arc
through its middle lowered by `depth`. The label drops and tilts with the beam under it. Pure
tweens.

```python
con = dg.constitution(width=9.0, center=p(0, 2.9))                            # s03.031
self.line("s11.008a", m.Create(con.beam), m.LaggedStart(*(c.appear() for c in con.pillars),
          lag_ratio=0.2), m.FadeIn(con.label), cues=(...))
self.line("s12.039", con.lose(0), m.AnimationGroup(con.lose(4, run_time=0.8),
          m.Succession(m.Wait(0.4), con.lose(1, run_time=0.8))), con.lose(2, run_time=1.2),
          con.sag(depth=0.9, run_time=2.5), cues=(...))
```

#### `dg.sweep`

```python
sweep(mob, shift, *, wakes: int = 7, luminous: bool = True, fill: float = 0.05,
      run_time: float = 2.0, rate_func=m.smooth, dashed: bool = False,
      shot=None) -> tuple[m.Animation, m.VGroup]
```

Moves a dot, segment, polygon, or figure by `shift` while `wakes` points of it (evenly along it;
one: a dot's center or a segment's middle; two: a segment's ends) leave straight trails,
luminous (`EDGE` with the people's glow) or `STONE` 1.5 px, and the swept region fills faintly
(`EDGE` or `STONE` at `fill`). `dashed=True` draws the trails `STONE` dashed (6 on, 6 off, the
dashes standing still as each trail is drawn along its length): a supposed sweep, s14.095's
dashed square. The trails start where `mob` stands when `sweep` is called. Returns the animation
(pure tweens; the trails and fill are introduced and stay) and the swept group (`.wakes`, each
trail its own part so they can pulse in turn; `.fill`). **It is a tuple**: unpack it before
giving the animation to a cue.

```python
anim, swept = dg.sweep(line, p(2.4, 0), wakes=7, luminous=True, fill=0.05, run_time=2.5)
self.line("s16.090", anim, m.LaggedStart(*(m.Indicate(w, color=st.EDGE, scale_factor=1.0)
          for w in swept.wakes), lag_ratio=0.15), cues=(...))
```

#### `dg.sphere_side`

```python
sphere_side(center, R, *, plane_y=None, slices: int = 0, section_color=None,
            ratio: float = 0.2, shot=None) -> SphereSide
SphereSide.follow(plane_y=None) -> Self      # updater on the section
SphereSide.unfollow() -> Self
SphereSide.rise(dy, *, run_time: float = 1.0, rate_func=m.smooth) -> m.Animation
SphereSide.at_height(h) -> Self
SphereSide.altitude -> float                  # the center's height above the plane line
```

The book's p. 79 grammar: a `STONE` circle and, where the plane's line at `plane_y` cuts it, the
section as a flat ellipse along the line (width the chord, height `ratio` of it), far half
dashed, near half solid, in `section_color` (`PEARL`; the plate passes `STONE`); `slices=n` stacks
n flat `STONE` ellipses from the bottom point to the top, the widest at the middle; the section
is drawn over them (z `OVER` + 0.01), so the `PEARL` slice on the line shows (s15.047c,
s16.059). Out of the plane the section goes. `follow` keeps the section on the line while the
outline moves (an updater: the shot runs frame by frame); move it with `rise` (or animate
`.outline` itself), never the whole group (`sphere.animate.shift(...)` suspends its updater and
carries the section off the line). Without following, `rise` tweens the section to its new
width. `Section.height()` (the figures module's) gives the plan's h for `at_height`.

```python
sphere = dg.sphere_side(p(-3.0, -0.6), 1.8, plane_y=-0.6, slices=11)
self.line("s16.058", m.Create(sphere.outline, run_time=1.5), cues=("but a Solid",))
right = dg.sphere_side(p(3.4, 1.6), 0.9, plane_y=-0.4).follow()
self.line("s16.064", right.rise(-2.0, run_time=2.0), ...)
dg.sphere_side(p(4.40, 0.18), 1.20, plane_y=-0.9, section_color=st.STONE, ratio=0.076)  # p. 79 (3)
```

#### `dg.world_thumb`

```python
world_thumb(kind: int | str, *, size: float = 2.0, frame: bool = True,
            person: str = "square", shot=None) -> m.VGroup
```

A small emblem of a world fitting a `size` × 0.75 `size` box on the origin: 0 a lustrous point
with two rings, 1 a line with segments and a dot, 2 a pentagon house and two small figures, 3 an
oblique cube, 4 a projected tesseract in `SPACE["tesseract"]`, 5 and up an empty frame; by name
"pointland", "lineland", "sphere" (the plane edge-on and a circle above it), "hall" (the 24-gon,
the Council's ring, a circle beside the Square), "cube", "house" (the Square's house with him in
his study), "tesseract" (`EDGE`). `EDGE` for what lives, `STONE` for planes and frames.
`.frame` (dashed `STONE`, or None), `.content`, `.person` (the Square where he appears: a small
gold square, or dashed with `person="hypothetical"`; else None), `.tesseract` (turn it with
`.turning()`).

```python
v_hall = dg.world_thumb("hall", size=1.4, frame=False, person="hypothetical").move_to(slot_2)
gold = dg.world_thumb("hall", size=1.4, frame=False).person.move_to(v_hall.person)
self.line("s22.025", m.ReplacementTransform(v_hall.person, gold), cues=("throw off all disguise",))
frieze = [dg.world_thumb(d, size=1.2 * 0.85 ** d) for d in range(10)]           # s19.027b
```

#### `dg.arc_label`

```python
arc_label(text, center, radius, *, start: float, end: float, size: float = 36,
          italic: bool = True, color=None, shot=None) -> m.VGroup
```

Lettering set glyph by glyph along an arc, built once: the baseline on the circle of `radius`,
from angle `start` to `end` (radians), glyphs spread to fill it in proportion to their places in
the set line. Clockwise (start > end, over the top) the letters stand outward; counterclockwise
(under a circle) inward; either reads left to right.

```python
dg.arc_label("The Sphere rising", p(0.20, -0.18), 1.32, start=2.4, end=0.74)
```

#### Cube drawings

```python
wire_cube(side: float = 1.0, *, offset=None, dashed: bool = False, color=None, px: float = 1.5,
          at=None, shot=None) -> WireCube          # .front .back .edges; fold() grow() set_folded()
oblique_sweep(side: float = 2.0, *, center=None, recede: float = np.pi / 4, depth: float = 0.5,
              points=(3, 3), base_color=None, shot=None) -> ObliqueSweep
recall(cube, *, succeed: bool = True, error: float = 0.0, seed: int = 0,
       run_time: float = 2.0) -> m.Animation
oblique_cube(side: float = 2.0, *, cards: int = 14, error: float = 0.0, seed: int = 0,
             color=None, px=None, shot=None) -> m.VGroup
```

`wire_cube`: a plain wireframe in oblique projection, its front square centered at `at`, the
back square moved by `offset` (None: (0.6, 0.44) × `side`, the contract's default at side 1),
four joining edges; `EDGE` 1.5 px, dashed for a hypothetical solid. `fold()` slides the back onto
the front while the edges shrink into its corners; `grow()` the reverse (build it folded with
`set_folded()`). Pure tweens, reading the cube as it stands when they begin; a dashed cube's are
keyed (12 states), so its joining edges keep 6 px dashes as they shrink (s01.008). `restroke`
lays the dashes out again for a new shot.

`oblique_sweep` (s16.104): the base a parallelogram receding at 45°, half the side deep, in the
Square's gold with his glow; `sweep(to)` raises the top to `to` of the side (a pure tween) while
the three visible corners and a 3 × 3 grid of interior points climb on thin luminous trails, each
interior point leaving a hollow ring where it began; as it rises, the base's back and left sides
give way to dashed hidden edges. `.base` ([0] front and right, [1] back and left), `.top`,
`.trails`, `.rings`, `.dots`, `.hidden`; `vertices()`, `faces()`, `edges()` (not added) are built
for the height of the last `sweep` asked for, so writing `oblique.sweep(1.0)` before
`oblique.vertices()` in one line gives the Cube's corners. `from_plan(square)` maps the plan square
(a figure) into the base, its eye fading, the grid points following.

`oblique_cube(error=, seed=)`: one visible corner moved by `error` units, its three edges askew
(the near-miss Cubes of s22.050a). Its twelve edges are separate segments; `.corners`, `.edges`;
`color=` (`EDGE` for a remembered Cube), `cards=0` for a plain cube.

`recall`: the cube's twelve edges start scattered (up to a third of the side, turned up to 30°)
and drift in; `succeed=False` stops them at 70 % of the way, gaps at every corner, and fades;
`succeed=True` closes them (one visible corner askew by `error`) and brings the card lines up
last. The cube is changed in place and recalled again from its true shape: recall it where it
stands. Pure tweens that introduce the cube's edges: a cube not yet in the scene joins it when
the recall begins (s22.012's third cue), not at the start of its line.

```python
cube = dg.wire_cube(0.42, offset=(0.30, 0.22), at=square.get_center()).set_folded()
self.line("s00.019", m.FadeIn(ded[5]), m.FadeIn(ded[6]), m.AnimationGroup(m.FadeIn(ded[7]),
          cube.grow(run_time=1.4)), cues=(...))
mind_cube = dg.oblique_cube(side=0.32, cards=0, color=st.EDGE).move_to(square.centroid())
self.line("s22.012", ..., dg.recall(mind_cube, succeed=False, run_time=2.2), cues=(...))
self.line("s22.013", dg.recall(mind_cube, succeed=True, error=0.03, run_time=2.0), ...)
```

#### `dg.angle_counter`

```python
angle_counter(at, *, value: float = 0.5, size: float = 42, shot=None) -> AngleCounter
AngleCounter.set_degrees(x) -> Self
AngleCounter.count_to(x, *, run_time: float = 1.0, rate_func=m.smooth) -> m.Animation
AngleCounter.get_degrees() -> float
```

Degrees and minutes as two `Counter`s round static ° and ′, never typeset anew: "0° 39′". The
degrees grow to the left of the °, the ′ follows the minutes; whole degrees show "60° 0′" (the
counter keeps its fields). `count_to` is a procedure (the minutes roll). The °, the minutes, and
the ′ sit `dg.SIGN_GAP_PX` = 5.4 px (0.04 u at ROOM) right of where they are typeset: as typeset,
the degree sign's box meets the degrees' counter and `manimgx inspect` reports a glyph through
the text at every width (s04.065 and s05.047 each moved them so; the readout reads "30 °" with
that small gap).

```python
angle = dg.angle_counter(p(0, -1.9), value=0.5)
self.line("s05.048", m.AnimationGroup(spec.angle_to(60.0, run_time=3.0),
          angle.count_to(60.0, run_time=3.0), gen.count_to(120, run_time=3.0)), ...)
```

#### `dg.flicker`

```python
flicker(a, b=None, *, rate: float = 4.0, run_time: float = 2.0) -> m.Animation
```

`a` and `b` swap every 1/`rate` s (an even number of swaps), or `a` against nothing; it ends as
it began, `a` shown (it stays in the scene) and `b` gone (introduced and removed, its own look
kept). Pure tweens with a square-wave rate.

```python
dg.flicker(r144, r150, rate=4.0, run_time=2.0)
dg.flicker(ghost, None, rate=3.0, run_time=1.5)
```

#### `dg.magnifier(..., vertices=, veil=)`

```python
magnifier(target, center, *, zoom: float = 8.0, radius: float = 1.2, at,
          vertices: bool = False, veil: float = 0.0, shot=None) -> Magnifier
Magnifier.veil_to(v, *, run_time: float = 1.0) -> m.Animation
Magnifier.set_veil(v) -> Self
Magnifier.midpoints() -> list[np.ndarray]
```

A lens holding a copy of `target` scaled by `zoom` round `center` (a Priest swaps to his facets
inside the lens), joined to the spot by two tangents; `vertices=True` adds an `EYE` dot
of 2 px at each polygon vertex inside the lens, so a 300-gon's facets read at zoom 16; and the
veil of mystery: at `v` the facets and dots fade to 1 − v and a wide `EDGE` band (40 px) along
the magnified edge rises to 0.10 · v, so at 1 nothing can be counted. Family: [0] ground, [1]
`.content`, [2] lens, [3] spot, [4] tangents, [5] `.veil`, [6] `.vertices` (one leaf).
`m.Indicate(lens.vertices, scale_factor=1.3, color=...)` grows each dot about its own center
(s11.012; scaled whole, the dots would spread off their corners and out of the lens).
`midpoints()` gives the magnified facets' midpoints inside the lens (a new vertex at each,
s11.026). `fatten_dots(factor)` enlarges the vertex dots about their own centers (s11's lenses
2.25 and 1.8, s12's 1.8), where a draft showed them too fine.

```python
lens = dg.magnifier(priest, priest.centroid() + p(0.52, 0), zoom=16, radius=0.95,
                    at=p(1.45, 0.15), vertices=True)
self.line("s11.018", ..., lens.veil_to(1.0), ...)
m.LaggedStart(*(m.Flash(q, color=st.EDGE, flash_radius=0.05) for q in lens.midpoints()), lag_ratio=0.08)
```

#### `dg.dashed_copy`, `dg.dissolve`, `dg.cloud`

```python
dashed_copy(vm, *, on: float = 6.0, off: float = 6.0, color=None, px: float = 1.5,
            opacity: float = 1.0, shot=None) -> DashedPath
dashed_circle(center, radius, *, px: float = 1.5, color=None, on=6.0, off=6.0, shot=None) -> DashedPath
dissolve(vm, *, run_time: float = 2.5, origin=None, speed=None, hold: float = 0.0, seed: int = 0,
         pieces: int = 300, delay: float = 0.0, shot=None) -> m.Animation   # shot None: the frame's width when it begins
cloud(at, *, width: float = 4.0, seed: int = 0, color=None, opacity: float = 1.0,
      shot=None) -> Cloud
```

`dashed_copy`: every stroked path of `vm` (a figure: its outline only, bible § 1.4's
hypothetical look) as one `DashedPath`, `STONE` 1.5 px; `vm` is unchanged. `dashed_circle` is
s04 #19's dashed circle.

`dissolve`: each stroked path goes dashed, then every dash drifts outward from the drawing's
center (0.05 to 0.3 of its distance from it, at most 36 px) and fades to `hold` of its own
opacity; filled shapes (letters, dots) drift and fade whole; a figure fades out and leaves the
scene while a dashed copy of its outline breaks up in its place. **In place**: when it is called,
`vm`'s paths are cut into dashable pieces that look the same, and every member stays where it is
(in a group, in the screen layer, pinned in 3D). **When it begins** its dashes, drifts, and
opacities are made from the paths as they stand then (*tested*: s21.013's square slid 0.8 u
north and its trail stretched by an updater on earlier cues break where they are; s22.011's
memory, faded to 0.25 on earlier cues, fades from 0.25), and a figure's dashed copy is drawn
from where the figure then is; with `shot=None` the dashes are cut for the frame's width at that
moment (in a play `ManimGX` computes in one batch, its start: pass `shot=` for a dissolve that
follows a zoom in its own line). With `origin` and `speed` a front grows from `origin` and each dash breaks when it
arrives; a path held in a group is split there into at most `pieces` paths by distance (a town
at `detail="plan"`). Pure tweens, all beginning together, lasting `delay` + the front's travel
+ `run_time` (fixed when it is called). *Measured*: a town plan of 6 leaves over 320 × 180 u
split into 252 bands, `dissolve()` 3.6 s to build, its 11 s play computed in 11.7 s at
960 × 540.

**During a zoom**: a dissolve begun after the zoom in the same line takes its paths over from the
zoom's restroke, and their widths stop following the widening frame (lines thin away) until the
play ends. Begin it on the zoom's cue, hold the breaking back with `delay`, and cut its dashes for
the width they are seen at with `shot=`. A figure's dashed copy, new to the scene, is restroked
with the zoom from the moment the dissolve begins (the scene restrokes what a zoom's play brings
in), and the dissolving paths keep their drifted dashes through the restroke that ends the play.

`cloud`: two or three heaped outlines (the upper envelopes of overlapping circles), thin wavy
`STONE` lines whole in their middle and breaking into ever shorter dashes and dots toward their
ends, as the p. 108 tailpiece draws them; `width` in screen units (the default shot is the
screen layer's). `.arcs`, each one path.

```python
cube = dg.dashed_copy(dg.oblique_cube(side=1.6, cards=0)).move_to(p(-549.6, 42.3))
self.line("s21.034", ..., dg.dissolve(inset, run_time=2.0, seed=22), ...)
clouds = [dg.cloud(p(x, 3.3), width=w, seed=s) for x, w, s in ((-4.4, 5, 1), (0.6, 4, 2), (4.6, 6, 3))]
for c in clouds:
    c.set_stroke(opacity=0.30)
self.add_to_screen(*clouds)
# s22.053: the town breaks from the cell outward, begun with the zoom
t_tab = self.predict("s22.053", "these very tablets")
t_all = self.predict("s22.053", "all the substantial realities")
breakup = dg.dissolve(flatland, origin=p(214, -246), speed=22.0, hold=0.35,
                      delay=t_all - t_tab, shot=st.Shot(330.0))
```

#### `dg.bill_diagram`

```python
bill_diagram(kind: str, *, size: float, at, heading: float = np.pi / 2, shot=None) -> BillDiagram
BillDiagram.paint_front(*, run_time: float = 1.0) -> m.Animation
BillDiagram.paint_back(*, run_time: float = 1.0) -> m.Animation
```

The Bill as an exhibit in `STONE`: "woman", a line `size` long with its front point marked by a
small `EDGE` dot; "priest", a circle of radius `size` with M (eye and mouth) marked at the
heading by a dot and its letter, and `.diameter`, the dashed dividing diameter at right angles
(not added: `m.Create(priest_d.diameter)`). `.front`, `.back` (the halves), `.mark`.
`paint_front` turns the front half `BILL["red"]`, `paint_back` the hinder `BILL["green"]`; the
strokes keep the diagram's width, no glow. Pure tweens.

```python
woman_d = dg.bill_diagram("woman", size=8.0, at=p(-7, 0))
priest_d = dg.bill_diagram("priest", size=4.0, at=p(7, 0))
self.line("s09.012", m.FadeIn(article_2), priest_d.paint_front(run_time=1.2),
          m.AnimationGroup(priest_d.paint_back(run_time=1.2), m.Create(priest_d.diameter)), cues=(...))
```

#### `dg.waveform`, `dg.ChordChart`

```python
waveform(cycles, *, width: float = 0.5, height: float = 0.12, cents: float = 0.0,
         dashed: bool = False, color=None, shot=None) -> m.VMobject
ChordChart(cycles=(8, 5, 3, 2), names=("Soprano", "Contralto", "Tenor", "Bass"), *,
           width: float = 4.0, gap: float = 0.32, sum_height: float = 0.5,
           wave_height: float = 0.16, exaggerate: float = 3.0, sum_periods: int = 6, shot=None)
```

`waveform`: one voice as a `STONE` sine of `cycles` periods over `width`, `height` peak to peak,
centered on the origin; `cents` detunes it; `dashed` for a missing or supposed voice.

`ChordChart`: four waves one above another with their names (italic 36, set once) and their sum
below: `.waves`, `.names`, `.sum_wave`, `.extras`. The cycles are the chorus's just ratios over
two Bass periods; detunings are drawn 3 times larger and the sum spans six such windows, so a
few cents show as an envelope that swells and pinches along it. Animations: `light(*names,
run_time=0.6)` (to `EDGE`), `combine(run_time=1.2)` (copies of the four, peeled off the waves as
they are when it begins, lit by a `light` before it, gather into the sum, which comes up from
hidden), `drop(name)` (the wave turns dashed and fades; the sum redrawn without it, dashed),
`add(cycles, dashed=True)` (a supposed fifth voice; the sum goes ragged, dashed),
`restore(run_time=0.4)`, `show_state((tenor, contralto, soprano) cents, run_time=0.6)` (a tween),
`wave(name)`; `set_state(cents)` at once. `follow(t_lock, *, tally=None, first_mark=0,
pulse=())` is an updater on scene time: the `courtship` cue's states, (+38, −45, +22) halved at
each burst at `t_lock − 18 + 3k` (k = 0 … 5) and (0, 0, 0) at `t_lock`, each step eased over
0.4 s; at each of the six bursts (not at the lock) the next mark of `tally` comes up and the
mobjects in `pulse` swell their strokes (s13's tally: 11 marks before, 17 after); curves are
rebuilt only at a change of state. `unfollow()` ends it.

```python
chart = dg.ChordChart().move_to(p(-0.6, 3.1))
self.line("s13.051", m.AnimationGroup(m.Create(chart.waves, lag_ratio=0.15, run_time=1.4),
          m.Write(chart.names, run_time=1.4)), m.AnimationGroup(chart.light("Bass", "Tenor"), ...),
          m.Succession(chart.light("Soprano", "Contralto", run_time=0.6), chart.combine(run_time=1.2)),
          cues=(...))
court_chart.follow(t_lock, tally=tally, first_mark=11)
```

#### Sight lines, side views, the courtesy

```python
sight_line(a, b, *, arrow: str | None = None, shot=None) -> m.VMobject
side_view(width: float = 12.0, *, label=None, eye: bool = True, fluid: bool = False,
          shot=None) -> SideView
SideView.ripple(run_time: float = 2.0, *, amplitude=None, cycles: float = 3.0) -> m.Animation
courtesy(value: str | int, at, *, label: str = "by courtesy", counter: bool = False,
         fit=None, shot=None) -> Courtesy
```

`sight_line(arrow=)`: the book's arrowheads at `b`, `STONE`, 0.14 u at ROOM: "barbed" (a solid
dart with a notched back, p. 31 figure (1)), "open" (a V of two strokes, figure (2)), "filled"
(a solid triangle, p. 32). Without an arrow it is the plain dashed line (a `StyledDashed`); with
one, a group `.line`, `.head`.

`side_view(fluid=True)`: `.fluid`, faint `STONE` hatching below the line (35 %); `ripple()` sends
a slow wave along the line, `cycles` crests traveling one wavelength, swelling and settling flat
again (a keyed tween, 12 states a second). Members `.line` (121 points), `.eye`, `.label`,
`.fluid` (None where absent). The parts may be animated in one by one.

`courtesy`: the value in italic 42 `EDGE` inside a dashed `STONE` ellipse 24 px clear of it (and
of `fit`, the widest value it must hold: 10,000 for a counter by default), the label italic 36
beneath. `counter=True` makes the value an italic `Counter` (`.counter`) that stays centered as
it counts; the group is then live in the screen layer. `.ring`, `.value`, `.label`.

```python
dg.sight_line(c_corner, eye_pt, arrow="barbed")
side = dg.side_view(width=12.0, eye=True, fluid=True).shift(p(0, -0.6))
self.line("s16.057", m.AnimationGroup(m.FadeIn(side.fluid), side.ripple()), ...)
courtesy = dg.courtesy(700, p(-0.4, 1.25), counter=True)
self.line("s11.018", ..., m.AnimationGroup(m.FadeIn(courtesy),
          m.ChangeDecimalToValue(courtesy.counter, 10000, run_time=1.2)), cues=(...))
```

### Earlier helpers

- `tally(n, at, *, label="", capacity=None, shot=None) -> Tally`: its members are its marks,
  `tally[i]` the i-th (the fifth of each gate the slash), the readout last (`.readout`) and only
  with a `label` ("23 rebellions"). Marks beyond `n` up to `capacity` are built hidden;
  `tally.reveal(i)` and `tally.count_to(k, run_time=...)` bring them up (procedures on the
  marks' opacity alone). A `Tally` is live in the screen layer (`screen_live`), so marks revealed
  while a line plays (by `reveal`, `count_to`, or `ChordChart.follow`) show at once; in the static
  layer each breath would undo them until the line ended. The scripts' `m.FadeIn(tally[i])`
  works for a tally that is not in the scene; one in the screen layer must be built with
  `capacity` and revealed.
- `projected_tesseract` (and `world_thumb`'s `.tesseract`) turns where it stands: it carries a
  local frame, so `turning()` and `set_angle()` keep the place and size a group, a tween, or a
  scale gave it (*tested*: a thumbnail moved to its slot turns there, s22.023b; it jumped back
  to the origin before). `center_point` is a read-only property.
- `world_thumb` takes a `numpy` integer for `kind` (`np.arange`).
- `side_view` returns a `SideView` whose line has 121 points (still 12 u wide at the default).
- `oblique_cube` draws its twelve edges as separate segments (family [0] nine visible, [1] three
  dashed, [2] card lines, as before) and takes `color=`, `px=`, `error=`, `seed=`.
- `magnifier` returns a `Magnifier`; family [0] to [4] as before.
- `counter` returns a `Counter` (an `m.Integer`), with `align=` and `italic=`.

## 11. Color

`flatland/chroma.py`: painting side by side, the spread, the Bill, painted buildings, the people as dots, the drain (§ 8 to § 10; bible § 5, § 11.8). Sides run clockwise from the front vertex (the eye's; an Isosceles' apex). `J[...]` is `st.JEWELS[...]`.

#### When things change

- A figure's colors as the library reports them (its look when a zoom restrokes it, what the
  sight strip sees, the colors of its fragments when it shatters) change when the color
  animation *begins* (all its sides then), not when the call is written, and what the strip sees
  is the colors the sides show, side by side as they are painted (s09.022: the Priest turns red on
  "front semicircle" with the plan's fade). So a zoom earlier in a line keeps Chromatistes's
  colors until "transfixed" (s10.035) and does not paint the figures a spread has not reached yet
  (s08.020b). A painted house's recorded colors likewise. Make a figure's chroma animations in the order they
  play: each reads what the ones made before it will have done.
- All the tweens of one `paint`, `unpaint`, `paint_bill`, `paint_building`, or `drain` begin
  together (each holds until its side's turn). A walk begun with a paint composes with it; a
  motion begun during it takes the figure over: its colors stop, it stays whole, and it takes
  its colors at once when the motion ends.
- When a chroma tween ends, the figure is repainted from its look unless another tween of the
  play still drives it, and then as soon as none does. A chroma tween that begins while a zoom
  runs holds its sides' width until it ends (`ManimGX`'s rule: the later tween takes the leaves),
  so they thin or thicken against the rest of the figure while both run, and the strokes end
  the play at the zoom's widths. Begin chroma tweens on a figure before a zoom or after it.

### Colors by class

#### `colors_for(figure: Figure | str) -> list[m.ManimColor]`

§ 8's colors, one per side, clockwise from the eye: the Isosceles orange, somber black (base),
purple; Equilaterals red, white, blue; Squares mauve, ultramarine, gamboge, burnt umber;
Pentagons Chromatistes's five; Hexagons the six jewels. Past six sides the jewels cycle
(vermilion, cobalt, emerald, gold, violet, crimson), with orange where the cycle would put one
color on two adjacent sides (7 sides: the six and orange; 12: the six twice; 13: twice and
orange). It also takes a kind as `fg.make` names it, and the populace's kinds `"convict"` and
`"noble_high"` (24 sides). Women and Priests raise `ValueError` (§ 8: "no sides").

```python
chroma.colors_for(fg.make("polygon:7", R=0.40))   # Chromatistes's Grandsons
chroma.colors_for("polygon:12")                   # a Dodecagon's twelve colors
```

`IMPOSTOR` is now those twelve colors (`tuple(colors_for("polygon:12"))`); see `paint`.

### Painting figures

#### `paint(figure, colors=None, *, run_time=1.2) -> m.Animation`

Paints in place, side by side clockwise from the eye (`animation.figure` is the figure,
`animation.colors` its side colors). An unpainted figure is split into side strokes at once,
still gray (a gold or pearl glow stays until its side is painted); a painted one is retinted
from the colors it shows (s10.029), or split again with each side keeping its color when the
count of strokes changes. More colors than sides cut the sides into equal strokes, the colors
running in order; an Isosceles keeps his somber black base and his long sides take the colors,
half each. One tween per leaf (a painted n-gon draws 3n + 2 leaves), all beginning together.
Never a Woman or a Priest (`paint_bill`). `run_time=0` paints at once.

```python
chroma.paint(impostor, colors=chroma.colors_for(fg.make("polygon:12")), run_time=2.4)
# 6 strokes down each long side and the somber base: he now equals fg.character("impostor")
```

#### `unpaint(figure, *, run_time=0.4) -> m.Animation`

A painted figure's colors go out side by side, clockwise from the eye, each through the gray of
its own OKLab lightness (read from the side as the tween begins) to `EDGE`, as the drain does;
the eye stays white. Its recorded colors turn `EDGE` as it begins, so the line's zoom
on "the preconcerted signal" keeps his colors, and the fragments of the transfix that follows
are gray (they are made as they appear). A `Wait` for an unpainted figure.

```python
m.Succession(chroma.unpaint(chromatistes, run_time=0.4),
             guards[0].transfix(chromatistes, sound=False))          # s10.035, as written
```

#### `spread(figures, origin, *, speed=6.0, speak=False) -> m.Animation`

A front grows from `origin` at `speed` u/s and paints each figure it reaches; Women and Priests
stay gray. With `speak=True` each figure sends its speech rings, in its first color, as it is
painted (`Figure.speak(color=)`).

```python
chroma.spread(outer_figures, origin=p(-0.8, 3.3), speed=6.0, speak=True)   # s08.020b
```

#### `painted(figure, colors=None) -> Figure`

Unchanged: a painted copy, with the same stroke rules as `paint`.

### The Universal Color Bill (§ 9)

#### `paint_bill(figure, *, half=None, run_time=1.0) -> m.Animation`

Paints a Woman or a Priest in place as the Bill would: `half="front"` the front half (his
semicircle centered on eye and mouth) red, `half="back"` the hinder green, `None` both, front
first. The first call splits the figure into its halves at once, still gray. A Woman keeps her
fading line and lustrous front; the strip sees the halves in the colors they show as they are
painted (s09.022 with the strip on).
`wife.shade_ends(0.7)`, `eye_to`, and `turn_by` work on the painted figure (s09.039, s09.040).
Style frame: `review/lib2_bill_strip.png` (s09.022, the p. 44 Priest and "your view").

```python
chroma.paint_bill(woman, half="front")                               # s09.019
chroma.paint_bill(woman, half="back")
m.LaggedStart(chroma.paint_bill(circle), chroma.paint_bill(wife),
              chroma.paint_bill(infant), lag_ratio=0.3)              # s09.039
```

#### `bill(figure, *, hypothetical=False) -> Figure | BillHalves`

`bill(figure)` is unchanged (a painted copy). `hypothetical=True` returns `BillHalves`: the two
halves dashed (6 px on, 6 off) in red and green at 0.6 opacity, at the figure's own edge width,
laid over the gray figure where it stands, no glow, unseen by the strip; `.front_half`,
`.back_half`, `restroke(shot)`. Keep the handle to fade it out.

```python
imagined = [chroma.bill(w, hypothetical=True) for w in women[:3]]
self.line("s09.029", m.LaggedStart(*(m.Create(x) for x in imagined), lag_ratio=0.3),
          m.FadeOut(*imagined), cues=("anticipated", "the confusion that would ensue"))
```

### Painted buildings

#### `paint_building(house, colors=None, *, run_time=1.2) -> m.Animation`

Paints a `world.House` (or `SquareHouse`) side by side, clockwise from its North vertex: N→E,
E→SE, SE→SW, SW→W, W→N (default Chromatistes's five; fewer are cycled; more than five raise).
Each side becomes its own stroke, a child of the roof or walls path, at the roof's or wall's
width, door gaps kept, jambs left `STONE`, no glow; `restroke`, doors, and copies keep working.
`animation.building` is the house. The plan's combined houses (`detail="plan"`) cannot be
painted: build the house as a `House`.

```python
house = world.TOWN.building("chromatistes_house")                    # or world.House(p(-306, 152), R=6.0)
chroma.paint_building(house, [J[c] for c in chroma.CHROMATISTES])     # s08.008b
```

The strip sees the painted sides in their colors, and in `STONE` once drained.

### The drain (§ 10)

#### `drain(things, *, run_time=5.0, top=None, bottom=None, each=1.2) -> m.Animation`

A front sweeps from `top` to `bottom`; as it passes each painted thing, its color goes through
the gray of its own lightness and settles: figures' sides (Bill halves too) and populace dots on
`EDGE`, painted houses and props (any colored path: pigment bars, the vermilion dab) on `STONE`.
`things` may mix figures, crowds, populaces, painted houses, props, and groups of them; unpainted
ones are left alone. `top` and `bottom` default to the things' own y range: pass the frame's for
a front across the whole frame. One tween per leaf, pure; all begin with the drain, and each
side's gray is read from it then. What figures and houses report turns `EDGE` (`STONE`) as the
drain begins. `run_time=0` drains at once.

```python
x0, y0, x1, y1 = self.view_rect()
chroma.drain([crowd, *houses, *pigments], run_time=5.0, top=y1, bottom=y0)   # s10.051
```

A motion of the same figures that starts later in the line takes their leaves over: the colors
of the sides the front has not finished stop where they are until the motion ends, and then turn
`EDGE` at once (measured on s10.051 as written: the southern figures hold their half-drained
colors from 4.2 s to 6.2 s). Start such a motion on the drain's own cue: begun together, the two
compose and the drain runs smoothly.

### The people of the town map as dots

#### `Populace(rect=None, n=0, *, mix=None, seed=0, px=2.5, avoid=(), margin=2.0, opacity=0.7, painted=False)`

The people as one point cloud per class ("tribe"), each dot tagged with its class: `n` dots in
the streets of `world.TOWN` inside `rect` (the north-south streets, the east-west cross streets,
the Market Place's open ground; never in a house or a special place's building; at least 0.6 u
apart), classes drawn from `mix` (default `POPULACE_MIX`: a street's mix with `"noble_high"` at
0.005). Gray dots are `EDGE` at `opacity`; each dot's painted color is one of its class's side
colors, chosen in proportion to side length (an Isosceles is orange or purple). `painted=True`
starts in color. `avoid` keeps dots `margin` away from mobjects or rectangles (where lite figures
stand in). `restroke` keeps the dots `px` pixels across at every width. A `Group` of one
`PMobject` per class (about nine leaves for any number), so animations of different classes in
one line stay pure.

```python
populace = chroma.Populace(world.Town.CITY, 4000, seed=8, avoid=[h1_group, h2_group])  # s08
populace = chroma.Populace((-380, -100, -220, 20), 2000, seed=10, painted=True)        # s10 shot 1
```

Cost: building 4,000 street dots takes about 1.6 s once. A still populace costs its few leaves;
moving or recoloring 4,000 dots costs about 0.7 to 0.9 s per second of film at 1920 × 1080
ultrafast (measured: 10 s of the plan alone 9.3 s with start-up, with the front 16.1 s, with
`mill` 18.5 s), the cloud's upload each frame.

##### `Populace.from_points(points, colors=None, *, kinds=None, px=2.5, opacity=0.7, seed=0) -> Populace`

From given points. `colors`: None (gray), `"painted"` (each class in its colors; Women, Priests,
and plain dots gray), one color, or n colors (colors or rows of r, g, b, and optionally opacity).
`kinds`: one per point, one for all, or None (`"dot"`, never painted). `Crowd.dots` calls it.

```python
dots = chroma.Populace.from_points(points, px=2.0, opacity=0.5)               # Crowd.dots
ranks = chroma.Populace.from_points(points, "painted", kinds=kinds)
```

##### `Populace.assembly(*, spacing=1.2, women=True, convicts=True, center=(0, 0), painted=True, seed=0, px=2.5, opacity=0.7) -> Populace`

The Hall's ranks (bible § 3.3 as s10 splits them, `ASSEMBLY_ZONES`): Circles 18 to 23, the
reactionary Women 23.5 to 25.5, Gentlemen 26 to 30, Professional Classes 30 to 35, Tradesmen 35
to 40, Artisans (`"workman"`) 40 to 44, Soldiers 44 to 56, and the guard (`"convict"`) in the
four entrances, blocks 6 u wide from R 56 to 62; painted but the Circles and Women. `women=False,
convicts=False` gives s09's Hall (Circles to 24, Gentlemen from 24). About 6,000 dots.

```python
assembly = chroma.Populace.assembly(women=False, convicts=False)   # s09 shot 12
assembly = chroma.Populace.assembly()                              # s10
```

##### Reading it

`kinds` (classes present), `tribe(kind)` (one class's `PMobject`), `count(kind=None)` (living
dots), `places(rect=None, *, kind=None)` (each living dot's class and position: where lite
figures stand in), `center_point()`, `set_painted(painted=True, kinds=None) -> Self` (at once),
`restroke(shot=None) -> Self`.

What the populace knows of its dots (alive, hidden, dimmed, where they settle) changes when an
animation is made: make them in the order they play. Each reads the dots as they are when it
begins. The dots' size follows a zoom: a populace animation begun with a zoom, listed before or
after it in the group, leaves the size to the zoom (the two compose); one begun while a zoom runs
takes the class over and brings its dots to the zoom's size within 1.2 s, with no jump (s10.019's
mill, s10.049a's sweep: within 0.3 px of 2.5 px). A zoom that begins while a populace animation
runs takes the class over and stops that animation: begin the zoom first, with it, or after it.
A copy of a populace shares its dot size with the original.

##### `front(origin, radius, *, delays=None, ramp=2.0) -> Self` (updater)

A dot takes its class's color when the tracker `radius` passes its distance from `origin` plus
its class's delay (in units); Women and Priests never change. `unfront()` (or `clear_shot`) ends
it; a drain ends it first.

```python
r = m.ValueTracker(0.0)
populace.front(p(-306, 152), r, delays={"pentagon": 18.0, "noble_high": 1e9})
self.line("s08.013", r.animate(run_time=1.5).set_value(6.0), cues=("spread like wildfire",))
```

##### Color tweens

| Call | What it does |
| --- | --- |
| `release(kind, *, run_time=1.5)` | a held class takes its colors now; during a front, a tween of the tracker the front reads |
| `pulse(kind, *, run_time=0.8, gain=1.6, count=None)` | the class brightens: one pulse (under a second; the dots also swell by half) or, longer, `run_time / 0.6` flickers dot by dot (applause, assent, agitation) |
| `dim_except(kinds, amount=0.35, *, run_time=1.5)` | every other class dims to `amount` |
| `drain(*, run_time=5.0, top=None, bottom=None, each=1.2)` | the drain over the dots (`chroma.drain` takes a populace among other things for one front) |

```python
populace.pulse("noble_high")                                        # s08.016
m.AnimationGroup(populace.release("noble_high", run_time=1.5), readout_change)   # s08.017
populace.dim_except({"woman", "priest"}, 0.35, run_time=1.5)
assembly.pulse("soldier", run_time=1.5)                             # s10.021, applause
```

##### Motion

| Call | What it does |
| --- | --- |
| `mill(duration, *, kind=None, reach=1.0, seed=0)` | each dot wanders smoothly within `reach` of where it is, starting from rest and slowing to rest over the last 0.6 s; it ends where its path brought it |
| `freeze(kind=None, *, run_time=1.0)` | the dots glide back to their places |
| `gather(at, *, fraction, kind=None, run_time=2.5, seed=0, spacing=0.6)` | a share of the living dots flows to `at` along two straight legs (north-south, then east-west) and packs round it |
| `turn_away(kind, *, recoil=0.5, dim=0.6, run_time=1.2, center=None)` | a class draws back from the center and dims; it settles there |
| `waiting(kind=None, *, entrances=None, last=("convict", "woman"), width=5.0, spacing=0.6) -> Self` | at once: dots stand in streams outside their nearest entrances, `last` classes at the back |
| `fill(kind=None, *, but=("convict", "woman"), run_time=6.0, entrances=None)` | dots stream in by their nearest entrance to their places, in queue order; `kind=None` is every class but `but` |
| `seal_entrances(*, kind="convict", run_time=2.5, entrances=None, width=6.0, depth=6.0)` | each entrance's guard closes into a dense block filling the doorway, and its dots swell |

Entrances default to the populace's north, east, south, and west at its outermost dot's distance
(the Hall's four doors for `assembly`). The one-step animations (`release`, `freeze`,
`turn_away`, `hide`, `show`, `dim_except`, `seal_entrances`) run through six keyframes along
their easing. A later cue on the same class takes it over from where the earlier one has
brought it (s10.001's gather stops the mill for the dots it takes, s10.024b's freeze ends the
murmurs): that is how the scripts use them.

```python
populace.mill(9.0, reach=2.0)                                       # s10.001
populace.gather(p(-300, -40), fraction=0.3, run_time=2.5)
assembly.waiting()                                                  # s10.018's setup
assembly.fill(run_time=6.0); assembly.fill("convict", run_time=1.5); assembly.fill("woman", run_time=2.0)
assembly.turn_away("tradesman")                                     # s10.024a
assembly.seal_entrances(run_time=2.5)                               # s10.037
```

##### Going out

| Call | What it does |
| --- | --- |
| `break_up(kind, *, fraction=1.0, run_time=3.0, seed=0)` | a share of the class's living dots go out one by one and leave two `STONE` fragments each (short lines at random angles, 0.35, 1.5 px), which stay |
| `decimate(kind, *, every=10, run_time=2.0)` | every tenth living dot, in rows of 4 u west to east, goes out in that order: a regular pattern |
| `sweep_out(kinds, *, fraction=0.4, run_time=4.0, direction=0.0, seed=0)` | a front crosses the dots (west to east) and a share of those classes goes out as it passes |
| `hide(rect, *, run_time=0.5)` / `show(rect, *, run_time=0.5)` | dots inside a rectangle fade out / the hidden ones return, as dim as they were (the dead stay gone) |

```python
m.AnimationGroup(m.FadeIn(minutes), assembly.break_up("soldier", fraction=0.1, run_time=3.0))  # s10.038
populace.decimate("workman", every=10, run_time=2.0)                # s10.046
populace.sweep_out({"soldier", "workman"}, fraction=0.4, run_time=4.0)  # s10.049a
stand_ins = assembly.places(slice_rect)                             # s10.036: lite figures there
self.beat(0.5, assembly.hide(slice_rect))                           # while the slice is off screen
```

## 12. Lineland

`flatland/lineland.py` (§ 13, § 14; bible § 6.1, § 11.9). `world` is a `LineScene`'s `self.world`, `king` its King.

### Linelanders

#### `Linelander(kind="man", *, x=0.0, length=None, y=LINE_Y, hypothetical=False)`

A Man, boy, or the King is a luminous segment with an eye at each end; a Woman or girl a lustrous
point. `y` puts it on a Line drawn elsewhere (§ 16's echo at y = −0.4); `length`, `x`, `y`, and
`ends()` are read from the drawing, so a scaled Linelander (§ 16 ×1.8, § 19 at 0.5 u) answers
right. Family: [0] glow, [1] body, [2] eyes, so a segment has **four** drawn leaves (it had
three), a point three. `centroid()` and `radius()` let `line(..., speaker=king)` put the *King.*
label beside him. `dim` is `ManimGX`'s int 3 and a method at once (as `Figure.dim`).

#### `eyes`

`king.eyes` is a group of the two `EYE` dots, north then south (a point's holds its core).

```python
m.Indicate(king.eyes[0], color=st.EYE, scale_factor=1.8)                     # s13.045
```

#### `m.Indicate` on a Linelander

`ManimGX`'s `Indicate` turns its object `color` for a moment, which shows nothing on a body that is
already `EDGE`. On a Linelander it plays the library's light instead: the edge whitens toward
`EYE` (toward `color` if that is not `EDGE`), the glow (a point's halo) rises 2.4×, there and
back; `scale_factor` lengthens it about its middle (1.0 keeps it). A pure tween; it composes with
the row's motion and leaves the look and the attributes as they were. The cut of a plane figure
(`world.cut_of(square)`) lights the same way, at the same length. The scripts' calls work as
written:

```python
m.LaggedStart(*(m.Indicate(m_, color=st.EDGE, scale_factor=1.0) for m_ in men_outward),
              lag_ratio=0.12)                                                 # s13.036
m.Indicate(world.cut_of(square), color=st.EDGE, scale_factor=1.0)             # s14.077a
```

#### `Linelander.speak(*, reach: float | None = 6.0, fade: bool | None = None, shot: Shot | None = None) -> m.Animation`

His two voices at once: the bass North from his north end, the tenor South from his south end; a
Woman's voice both ways from her point. `self.line(id, speaker=king)` plays it at the line's
start (scene.py already takes any object with `speak()`). `reach=1.2` for a ripple of many
voices; `None` for voices that must arrive.

```python
self.line("s13.012a", flash, cues=("“I am no Woman,”",), speaker=king)
m.LaggedStart(*(x.speak(reach=1.2) for x in members_outward), lag_ratio=0.06)  # s14.028
```

#### `Linelander.voice(which="bass", *, direction=None, reach=6.0, speed=12.0, fade=None, shot=None) -> m.Animation`

A dash from a mouth: `which` picks the mouth ("bass" north end, "tenor" south end, "both"),
`direction` the way it runs (None: away from him; "north", "south", "both": § 14's ranging,
the bass's southward dash running through his body, his length behind the tenor's). Each dash
starts where his mouth is **when the animation begins** (ruling 25), so a voice in a line that
moves him, or during the dance, leaves from where he is (in a play of pure tweens every part
begins as the play does). `reach=None` runs twice the shot's width without fading, and holds its
line until it has run (4.3 s at FAR). A pure tween; a cue that stretches it is ignored, so it
keeps its 12 u/s (in a group whose own run time is stretched, `ManimGX` slows every part, the dash
too). A hypothetical Linelander speaks in dashed voices.

`fade` (None: unless `reach` is None) and `shot`: the shot
whose sizes the dashes take (their px, their 0.36 u length at LINE width, `reach=None`'s
distance); None is the shot current when the call is made. A line's animations are made before it
plays, so a voice cued after a zoom in the same line needs the shot it plays in (s13.050a).

```python
m.AnimationGroup(king.voice("bass", reach=None), king.voice("tenor", reach=None))  # s13.041
king.voice("bass", direction="both", reach=None)                                     # s14.012a
m.AnimationGroup(king.voice("bass", reach=None, shot=st.Shot(12.8)),
                 king.voice("tenor", reach=None, shot=st.Shot(12.8)))               # s13.050a
```

#### `ll.dash(x, direction="both", *, reach=6.0, speed=12.0, color=None, dashed=False, y=LINE_Y, fade=None, hold=False, shot=None) -> m.Animation`

A voice dash from any point of the Line: the Square's voice from his vertex or cut, disguised
voices, the arrivals at the wives. `color` is the glow's (default `EDGE`); `dashed=True` draws
the imagined voice `STONE`, dashed 6 on 6 off, no glow. `fade` (default: unless `reach` is None)
and `hold` (the dash stays where it stops, not removed) are additions for dashes that must stop
and be measured; `shot` as `voice`'s. The dash is 0.36 u (at LINE width) long, ahead of `x` in
its direction, so a held dash whose leading end must stop at a point is given `reach` = the
distance minus that length; two dashes in step keep their spacing.

```python
ll.dash(-0.41, "both")                                                        # the Square's voice
ll.dash(S2.x - S2.length / 2, "north", dashed=True)                           # s14.017
lead = ll.dash(wife.x + 1.0, "north", reach=1.587, speed=0.6, fade=False, hold=True)  # s14.012b
```

#### `Linelander.stir(*, pulses: int = 3, run_time: float = 1.2) -> m.Animation`

Sound from the plane striking his side: pulses of light spread from the segment's middle to both
ends (`EDGE` to `EYE` along the body, the glow lifted under the pulse); he does not move; a
point's halo pulses. A *procedure* that sets paint only, so it composes with the motion and with
another tween of the same Linelander (in one group the later of the two shows its paint).

```python
m.AnimationGroup(square.speak(), king.stir())                                 # s13.009
m.LaggedStart(*(x.stir(pulses=1, run_time=0.4) for x in (S1, S2, S3, S4)), lag_ratio=0.75)
```

#### `luster_to(k, *, run_time=0.5)`, `set_luster(k)`, `dim(k)`, `set_visible(v)`, `appear(run_time=0.8)`, `vanish(run_time=0.8)`

`luster_to` as `Figure.luster_to`: the glow's opacities × (1 + 2 (k − 1)) (1.25 raises them by
half, 1.5 doubles them). `dim(k)` keeps the fraction k of the brightness of edge, glow, and eyes,
`dim(1.0)` restores, and works through `.animate`. `appear` fades in from nothing (and joins the
scene); `vanish` fades out **in place**: the Linelander stays in the scene and in its world,
invisible (a remover would split the world's group), and the King's view no longer sees it. Properties `luster`, `brightness`, `visible`. Pure tweens; each composes with the
row's motion. The look survives every restroke and cut. A Linelander's `.animate` leaves the three
attributes as the look it shows when it ends: `x.animate(rate_func=m.there_and_back).dim(0.8)`
ends at full brightness, `brightness` 1.0 included, so the next cut or zoom does not dim it.

```python
m.Succession(king.luster_to(1.25, run_time=0.6), king.luster_to(1.0, run_time=0.8))  # s13.012b
m.LaggedStart(*(x.animate.dim(0.15) for x in members_from_edges), lag_ratio=0.03)   # s13.040
x.animate(rate_func=m.there_and_back, run_time=1.6).dim(0.8)                       # s14.049
S3.vanish(1.2)                                                                      # s13.031
```

#### `Linelander.hypothetical() -> Linelander`

A new Linelander of the same kind, size, and place drawn as bible § 1.4's imagined figure: a
`STONE` dashed bar at half its body's weight (a 1.5 px line would vanish into the Line), no glow,
no eyes; a point is a small dashed ring. The original is untouched; it moves, fades, and speaks
(in dashed voices) like any Linelander; the strip does not see it.

```python
king_trace = ll.Linelander("king", x=x_mid).hypothetical()                    # s14.012c
king_ghost = king.hypothetical()                                              # s14.029, s14.054
```

#### `ll.ghost_ranks(kind, *, rows, cols, area, seed=0) -> GhostRanks`

Many ghost figures of one kind in ranks, one dashed `STONE` path a row (five rows of 24 needles
are five leaves): "soldier" (2.6°, apex North, its base at least 7 % of its height so the sides
part), "pentagon", "triangle", "square", "hexagon", "polygon:<n>". Each fits its cell of `area`
(x0, y0, x1, y1), jittered ±0.05 u (at most a fifth of a cell), seeded. Iterate for the rows,
front (South) first. Static, styled (`restroke` lays the dashes out again in px).

```python
iso_rows = ll.ghost_ranks("soldier", rows=5, cols=24, area=(-4.2, 0.2, 2.2, 0.95))   # s14.099
gun_rows = ll.ghost_ranks("pentagon", rows=2, cols=10, area=(-4.2, 1.05, 2.2, 1.45))
m.LaggedStart(*(m.FadeIn(r, shift=0.2 * m.UP) for r in iso_rows), lag_ratio=0.2, run_time=1.6)
```

### The world

#### `LineWorld(members=None, *, king_x: float | None = 0.0)`

`LineWorld(None)` is § 14's arrangement: seven Men and a Woman north (the Men nearest him, the
Woman 8th), eight Men and two Women south (9th and 10th), then more out to 6.4 u, the far crowd
to ±500 (built, unchanged). With members and `king_x=None` there is no King (`world.king is
None`): the demonstration of s13.026. `LineWorld(None, king_x=None)` raises `ValueError`.

```python
demo = ll.LineWorld([viewer], king_x=None)                                    # s13.026
```

#### `start_motion(*, speed=0.8, amplitude=0.6, riders=(), first="north", home_at=None)`, `halt()`, `add_rider(mob)`, `drop_rider(mob)`

Instant animations for cues (each acts when its window opens). The to-and-fro is a triangle wave
of `amplitude` at `speed` (turning round over a short parabola), from where the row stands,
heading `first`; every member, the far crowd, and each rider move by the same displacement until
`halt`, through lines and pauses. *Updater*: a dt updater on each Linelander, far crowd leaf, and
rider, all driven by one function of scene time; plays run frame by frame while it moves, and
the updaters go at the halt (later plays batch again). `home_at` (an addition) is a scene time
at which the row is to pass its rest place heading North (the King at x = 0 on "intercept her
motion"): the speed is changed as little as a whole number of swings needs. `world.offset(t)`
gives the displacement at any scene time; `moving`, `riders`.

- A tween of a moving member or rider (`luster_to`, `dim`, `Indicate`, `walk_to`, `.animate`)
  composes with the ride, also two tweens at once, whichever ends first (`ManimGX` runs the
  updaters on the copy of the first tween only; when it ends, the ride passes to the other). A
  rider that turns during its tween (a walk with turns) stays within 0.02 u of its course while
  turning and ends exactly.
- **Any order in a group**: `start_motion` and `add_rider` drive their
  objects from the moment they are called, still until their instant acts, so the scripts'
  order works as written: the zoom first, the motion, then the walk (s13.009, s13.029), or
  `Create(bond_arc)` before `add_rider` (s13.030). Measured exact against `offset()` every frame.
  Play such an animation once you have made it: until it acts, the world's updaters stay on.
  An instant at the start of a play acts at the play's start even when `ManimGX` computes it at
  the first frame, so a rider added there misses no part of the ride.

```python
self.line("s13.009", m.AnimationGroup(self.zoom(6.4, p(-0.3, 0.0), run_time=3.0),
                                      world.start_motion(speed=0.8, amplitude=0.6,
                                                         riders=[square], home_at=t_int),
                                      square.walk_to(p(-0.41, -0.15), end_heading=-np.pi / 2,
                                                     turn=True)),
          ..., cues=("Approaching one of the largest", "I accosted her"))
m.AnimationGroup(world.halt(), world.drop_rider(square),
                 world.open_gap(king, "north", 1.6, run_time=2.0), sight.show())   # s13.011a
m.AnimationGroup(m.Create(bond_arc, run_time=1.0), world.add_rider(bond_arc))      # s13.030
```

Cost: about 7 ms a frame of `Python` for the whole world moving (measured, frames not drawn;
1 ms when it stands); a 3 s zoom of the moving world costs 28 ms a frame with the zoom listed
first (the world restroked by a tween over a copy of it), 17 ms with the motion first.

#### `open_gap(next_to, side, width, *, run_time=2.0) -> m.Animation`

Everything beyond `next_to` on `side` ("north", "south"), the far crowd included, glides away by
`width` at a constant pace with eased ends. A pure tween (it composes with a halt in the same
cue). `run_time=0` applies it at once, when called, and returns an animation that does nothing.

```python
world.open_gap(king, "north", 1.6, run_time=0)                                # rebuild CONV
```

#### `ll.chorus_pulse(t) -> int`, `ll.chorus_offset(t) -> float`, `start_dance(t0, *, amplitude=0.25, counter=None) -> None`, `stop_dance() -> None`

The `chorus` cue's clock, t seconds after pulse 1: pulses 1 to 50 a quarter second apart, the
51st at 12.5 s held through the 4.0 s freeze, 52 to 101 from 16.5 s, the last at 28.75 s
(`CHORUS_FREEZE`, `CHORUS_RESUME`, `CHORUS_LAST`, `CHORUS_LENGTH` = 29.0); the offset is one sine
swing per pulse, 0 through the freeze. `start_dance` (called between plays; it plays nothing)
shifts everyone by `amplitude · chorus_offset(t − t0)` through every line and pause and counts
`chorus_pulse(t − t0)` on `counter` (an `Integer`, set only when the number changes). *Updater*;
it ends by itself after 29.0 s. `stop_dance` ends it now, a swing in progress easing to rest in
0.25 s. `dancing`. The tween `dance(rate=4.0, freeze=4.0)` stays for a dance inside one play.

```python
t_hit = self.predict("s13.056", "sends forth")
self.bed("chorus", hit_at=t_hit, fade=2, then="bed_line")
pulse = dg.counter(0, at)                                    # in the screen layer
world.start_dance(t_hit - 12.5, amplitude=0.25, counter=pulse)
...
world.stop_dance()                                           # after s13.058, in any case
```

Cost: about 8 ms a frame while it dances.

#### `strain(*, run_time=4.0, span=None, reach=2.4) -> m.Animation`

The 51st pulsation: every member in `span` sends both voices at once (one path of dashes, gone in
0.2 s: the row fuses into one bright line) and the Line rises to `EDGE` at 0.9 with a faint glow,
holds, and falls back (0.3 s up, 0.5 s down, the chord's attack and release). A pure tween; the
dashes start where the members are when it begins. `span` defaults to the frame the scene shows
when it begins (outside a scene, the shot's width about the King).

```python
world.strain(run_time=4.0)                                                    # s13.056
```

#### `twitter(duration, *, rate=14.0, seed=0, span=None)`, `war_cry(duration, *, start_rate=6.0, end_rate=40.0, seed=0, span=None, reach=0.8, speed=12.0)`

*Procedures* (each holds its line until it ends: give it the line's remaining speech).
`twitter`: sparks flash on random Linelanders in `span` (the far crowd too), `rate` a second,
each 0.15 s: an `EYE` core in a two-step `EDGE` halo, wider than a body, keeping its size in
units, so a zoom out turns them to dust (three leaves). `war_cry`: voice dashes from random
members in `span`, `reach` long, at a rate rising from `start_rate` to `end_rate` (two leaves).
`span` is an x range; by default the frame the scene shows: `war_cry` takes the members in frame
when it begins, `twitter` puts each spark on someone in frame as it is born, so its sparks follow
a zoom out (s14.033) at `rate` a second across the frame. Outside a scene (no frame known), the
shot's width about the King.

```python
m.AnimationGroup(world.twitter(3.5), census.animate.set_stroke(opacity=1.0))  # s14.032
m.AnimationGroup(m.FadeOut(census, run_time=0.5), world.twitter(5.5, rate=24.0))  # s14.033
world.war_cry(d99, start_rate=6.0, end_rate=24.0)                             # s14.099
```

Cost: about 2.5 ms a frame each.

#### `census_tags(members=None) -> CensusTags`

Over each member (default: every member but the King) a `STONE` tick ending 0.08 u above the Line
at its center (starting clear of a Woman's core) and an `EDGE` bar 0.13 u above the Line as long
as the member (a dot for a point), at opacity 0.85 and 0.8 (so `set_stroke(opacity=1.0)` glows).
`outward(king)` gives the tags nearest first; each tag has `.member`. Static, styled.

```python
census = world.census_tags()
m.LaggedStart(*(m.FadeIn(t) for t in census.outward(king)), lag_ratio=0.03, run_time=1.6)
```

#### `callouts(around, *, count=20, run_time=6.0) -> tuple[Callouts, m.Animation]`

For the `count` nearest members on each side: order numbers 1, 2, 3, … per side (30, `EDGE`,
alternately 0.25 u above and below the Line), `STONE` end ticks at each member's ends (its size),
and a thin line across each gap (the interval). Typeset once (one `Typst` call). The animation
writes them outward from `around` at a steady pace. `callouts.items` (nearest first; each with
`.member`, `.number`, `.ticks`, `.gap`, `.side`), `callouts.in_span(x0, x1)`.

```python
callouts, write = world.callouts(king, count=20, run_time=6.0)                # s14.081
m.Succession(m.FadeIn(callouts.in_span(x0, x1), run_time=0.4),
             m.FadeOut(callouts.in_span(x0, x1), run_time=0.6))                # s14.088
```

#### `cut_by_anim(figure) -> m.Animation`, `cut_of(figure) -> m.VMobject`

`cut_by` as an instant animation for a cue: when it begins the figure is registered in `cutters`
(the King's view sees its cut) and the cut joins the scene, following the figure frame by frame
(*updater*). `cut_of` is that live segment (made now if neither ran). The segment keeps its pixel
width through zooms (`restroke`). Remove it, or `clear_shot`, when the exit is over.

```python
m.AnimationGroup(world.cut_by_anim(square), square.animate(run_time=0.5).shift(0.15 * m.DOWN))
m.Indicate(world.cut_of(square), color=st.EDGE, scale_factor=1.0)              # s14.077a
```

### The book's figures, the compass

#### `ll.plate_p61(*, king_x=0.0, shot=None) -> Plate61`

"My view of Lineland" at the King's scale on the live Line, every position as script/s13.md LR 10
gives it: dashes `EDGE` 4 px (the King 6 px), dots `EDGE` 0.03 u, everything else `STONE` 1.5 px,
lettering italic 36, the title italic 46 on an arch of 9 K. Members `line`, `dashes` (left to
right, the King's 7th), `dots`, `men_arcs`, `men_labels`, `women_labels`, `women_arrows`,
`boy_labels`, `king_label`, `box`, `myself`, `my_eye`, `title`, `labels` (arcs, labels, and arrows:
what s13.007 dims and fades), and the caption group `eyes`, `v_arrows`, `caption` (four rows).
The caption group is **not** in the plate's own family: `self.add(plate)` shows the figure
without it (s13.024), s13.025 draws it; `plate.full()` is everything. Set for PLATE (12.8) unless
`shot=` (it is built at ROOM width in S13A).

```python
plate = ll.plate_p61(king_x=0.0)
m.AnimationGroup(m.Create(plate.box), m.Write(plate.myself), m.FadeIn(plate.my_eye),
                 m.Write(plate.title), run_time=1.5)                           # s13.006
m.AnimationGroup(m.Create(plate.eyes), m.Create(plate.v_arrows), m.Write(plate.caption))
```

#### `ll.plate_p70(square, world, *, frame_left, x=None, shot=None) -> Plate70`, `ll.hatching(square, n=16, *, seed=0, shift=None) -> Hatching`

The p. 70 overlay at its moment, the Square's lowest side on the Line (built from his outline as
he is turned now, set down on the Line; `x` his center then, if he is not there yet): `hatching`
(sixteen `STONE` 1.5 px lines, a few overrunning by up to 0.03 u), `arch` ("My body just before I
disappeared", italic 36, from his left side at two thirds of his height over his top, half a side
above it, widened where the words need it), `lineland_label` ("Lineland" on the Line at
`frame_left + 0.3` and a short arrow along it), `king_label` ("The King", descending toward him
from the upper left). Set for NEAR (4.8) unless `shot=`. `hatching(square)` alone fills him where
he is now; `bottom_up()` orders the lines.

```python
plate70 = ll.plate_p70(square, world, frame_left=-3.6)                        # built after s14.075
m.LaggedStart(*(m.Create(h) for h in ll.hatching(square).bottom_up()), lag_ratio=0.05)  # s14.096
```

#### `ll.line_compass(*, size=1.0) -> LineCompass`

Bible § 6.1's compass for the screen layer: a horizontal `STONE` line 0.8 u long with italic *N*
at its left end and *S* at its right (40, `STONE`), in the top right corner, 0.5 u from both
edges, z HUD; `.n`, `.s`, `.line`. Add it with `self.add_to_screen(compass)`.

```python
compass = ll.line_compass()
m.Indicate(compass.n, color=st.EDGE, scale_factor=1.3)                         # s14.010c
```

### Costs

| What | Kind | Cost (measured, `Python` only) |
| --- | --- | --- |
| a world standing, a tween on it | batched | 1 ms a frame |
| `start_motion` running | updater | about 7 ms a frame, for 29 members and the far crowd |
| a zoom of the moving world (3 s) | tweens and updaters | 28 ms a frame listed before the motion, 17 ms after |
| `start_dance` running | updater | about 6 ms a frame |
| `twitter`, `war_cry` | procedure | about 1.5 to 2 ms a frame, two or three leaves |
| `stir` | procedure | negligible (paint only) |
| a voice dash, `strain`, look tweens, `Indicate`, `open_gap` | pure tweens | |
| `LineWorld()` | build | about 1 s (once a part) |

A rider that turns during its walk (s13.009) stays within 0.02 u of its course while it turns and
ends exactly: the library turns the ride back on the copy the walk runs on. (An exact carry for any
translating updater needs a coordinated change of `figures._Motion` and `lineland._ride_copy`,
not made.) A zoom restrokes a `LineWorld` each frame rather than by a tween (`restroke_live`).

## 13. Pointland and Spaceland

`flatland/pointland.py` and `flatland/space.py` (§ 18 to § 20; bible § 6.2, § 6.3, § 11.9, § 11.10). Any updater in the scene (every hypercube, swept cube, and `sphere_through` carries one) makes every play frame by frame.

### Light as an animatable thing and a focused shadow map

```python
@dataclass(eq=False)
class Rig:
    key: m.SunLight; fill: m.SunLight; ambient: m.AmbientLight
    scene: Any = None                      # set by rig(scene): focus adds its spot there
    home: np.ndarray | None = None         # the key's starting direction
    spot: m.SpotLight | None = None        # the key's light while focused
    lamps: list[m.PointLight] = []
    def shadows(self, on: bool) -> None
    key_level: float                       # property: the key's intensity as a sun gives it
    def set(self, *, key=None, fill=None, ambient=None, run_time=1.0,
            rate_func=m.smooth) -> m.Animation                            # pure tween
    azimuth: float                         # property: the key's turn from home, −π to π
    def swing(self, angle, *, run_time=2.0, rate_func=m.smooth) -> m.Animation   # procedure
    def swing_home(self, *, run_time=1.5, rate_func=m.smooth) -> m.Animation     # procedure
    def lamp(self, at, *, color=None, intensity=1.6, radius=3.0, run_time=1.5) -> m.Animation
    def lamp_off(self, *, run_time=1.0) -> m.Animation
    def focus(self, center, radius, *, softness=0.3, share=1.0) -> None
    def unfocus(self) -> None
def rig(scene, *, shadows=True, bloom=0.05, tone="agx") -> Rig     # unchanged signature
```

**How it is a tween.** `ManimGX` keeps a light's intensity as a plain attribute that transforms do not
blend, so `rig()` now builds its lights from small subclasses of `SunLight`, `AmbientLight`,
`PointLight`, and `SpotLight` that blend `intensity` with their keyframes. `light.animate.set(
intensity=x)` is then a pure tween: the renderer steps the lights of a pure play frame by frame
(*measured*: a lit sheet darkens smoothly through `set`; `tests/test_space.py` records that `set`,
`lamp`, and `lamp_off` play in one batch). A light's tween writes only what its keyframes change, so
a tween that does not move the light leaves its place to `swing`. The tweens are `Transform`s
between keyframes (`ManimGX`'s `Indicate` pattern), not `light.animate`: see [§ 6](#6-how-animations-play).

**Why `swing` is a procedure.** Two tweens of one light take each other over (`ManimGX`'s rule): a
`set` and a turn of the key overlapping in one play, on one cue or on two, left one of them stopped
short (*measured*: begun together, the level held and jumped at the end; a turn begun 0.4 s into a
`set` froze the level for good, and a `set` begun inside a turn froze the direction). `swing` and
`swing_home` therefore move only the lights' points, frame by frame, and overlap `set` freely. Turn
or move the key only through them: a tween of the key's point of the scene's own (`m.Rotate(rig.key,
…)`, `rig.key.animate.move_to(…)`) and a `set` that overlap it still take each other over.

**`Rig.set(*, key=None, fill=None, ambient=None, run_time=1.0, rate_func=m.smooth)`.** Tweens
the lights to absolute levels (standard light: key 2.2, fill 0.5, ambient 0.15). Raises
`ValueError` with no level. A flash is one call with `rate_func=m.there_and_back` (to the level and
back, one tween). While focused, `key` drives the spot so the region gets that light.

```python
self.line("s19.003a", self.zoom(6.0, mid), self.rig.set(key=1.3, run_time=1.5),
          cues=("the volition of my Guide", "gloomy tones"))
self.line("s19.103", m.AnimationGroup(*(m.Succession(m.Wait(0.55 * i),     # three flashes
          self.rig.set(key=6.0, run_time=0.3, rate_func=m.there_and_back)) for i in range(3))),
          self.rig.set(key=1.2, fill=1.0, run_time=1.0),
          cues=("his voice of thunder", "the direst penalties"))
```

**`Rig.swing(angle, *, run_time=2.0)`, `swing_home(*, run_time=1.5)`, `azimuth`.** Turns the key's
direction about the vertical (a sun is a direction: its point turns about the z axis through the
origin, keeping its height), so the shading travels round the subject (s19.020, s19.021, s19.051,
s19.089); a focused rig's spot turns about the region's center with it. `swing_home` turns back to
the home direction the shorter way. Both are procedures (their plays run frame by frame) that read
the key's direction when they begin, so `m.Succession(rig.swing(a), rig.swing_home())` comes home,
and they overlap `set` in one play. A swing that begins while another runs takes the direction
over, and the other stops where it is.

```python
self.line("s19.020", ..., self.rig.swing(100 * DEG, run_time=3.0), ..., cues=(..., "light", ...))
self.line("s19.022b", self.rig.swing_home(run_time=1.5), ..., cues=("made all things clear", ...))
```

**`Rig.lamp(at, *, color=None, intensity=1.6, radius=3.0, run_time=1.5)`, `lamp_off(*,
run_time=1.0)`.** A `PointLight` at `at` (color `SPACE["key"]` unless given; intensity at 1 u,
falling with the square of the distance, gone by `radius`) kindles from 0 and joins the scene as
the animation begins; `lamp_off` puts out every lit lamp and removes it at the end (`ValueError`
if none is lit). A view uses its first eight lights: the rig has three, four while focused.

```python
self.line("s19.027a", self.rig.lamp(square.get_center(), color=st.SPACE["key"], intensity=1.6,
          radius=3.0, run_time=1.5), m.AnimationGroup(square.luster_to(1.3), square.eye_to(1.2)),
          cues=("a second Prometheus", "endure this and worse"))
self.line("s19.028", frieze_out, self.rig.lamp_off(run_time=1.0), cues=("Away then",))
```

**`Rig.focus(center, radius, *, softness=0.3, share=1.0)`, `unfocus()`.** Instant: call them between
plays. The engine fits a sun's shadow map to every caster in the scene (`rust/engine/src/
shadow.rs`), so on S18A's 4,000 u sheet a texel is 2.8 u wide and the pearl (R 0.591) casts nothing
visible. A spot's map is fitted to its cone instead. Focusing hands the key's light to a spot
`40 × radius` out along the key's direction (at least 100 u), aimed at `center`, exactly as bright
there as the key: the region keeps its light and shading and gets a 2,048-texel shadow map across
about 1.2 × its diameter (*measured*: the pearl's shadow sharp; the lit sheet within 4 levels in
255 of the sun-lit one, and the frame's mean 43.4 against 44.0). Beyond the region (its edge softened over `softness` of the cone) only the fill
and the ambient light remain, so **choose a radius that covers what the shot shows of the sheet**
(30 to 40 u for S18A's shots near the pair). `share < 1` leaves that much of the key on the sun
(the sheet beyond stays partly lit; the shadows fade to the share). `set`, `swing`, and `shadows`
drive the spot while focused; `unfocus` gives light and shadows back to the sun at the spot's
level. With a small radius (texels under about 0.05 u) the lifted Square's own outline also casts
a faint dotted shadow (every stroke casts; there is no per-object switch): a 40 u region keeps it
below visibility (`review/lib2_rig_focus.png`).

```python
class S18A(SpaceScene):
    ...
    def construct(self) -> None:
        ...
        shadow = SPA - SPA[2] / KEY[2] * KEY            # where the pearl's shadow falls
        self.rig.focus(shadow, 40.0)                    # before s18.005's "behold"
        ...
        self.rig.unfocus()                              # before the rise over the city
```

### `space.hypercube`: sweep, cells, low dimensions

```python
def hypercube(dim: int = 5, size: float = 1.0, *, center=None, eye: float = 4.0,
              ratio: float = 0.5, planes=None, sweep: float = 1.0, wake: bool = False,
              flat: bool = False, anchor: str = "center") -> tuple[HyperCube, m.ValueTracker]
class HyperCube(m.Group):
    dimensions: int; line_color: m.ManimColor
    size: float                       # property, settable: twice the distance of its two pins
    origin: np.ndarray                # property, settable
    edges: m.VMobject; corners: m.PMobject; wake: m.VMobject | None
    sweep: m.ValueTracker; angle: m.ValueTracker; rate: m.ValueTracker   # shared with copies
    drawn_by_updater = True
    def project(self, angle: float, sweep: float | None = None) -> np.ndarray   # (2**n, 3)
    def vertices(self) -> np.ndarray
    def cells(self) -> list[m.VMobject]
    def flash_cells(self, *, lag=0.3, duration=0.35, color=None, fill=0.0, order=None)
    def flash_corners(self, *, lag=0.05, duration=0.4, color=None) -> m.Animation
    def luster_to(self, k: float, *, run_time: float = 1.0) -> m.Animation
    def spin(self, rate: float = 0.3) -> Self
    def restroke(self, shot=None) -> Self
def tesseract(size=1.0, *, center=None, eye_w=4.0)      # unchanged: draws exactly as before
```

A cube of 1 to 8 dimensions made by motion: a moving point makes a line (1), a line a square (2),
a square a cube (3), a cube "in some altogether new direction" a tesseract (4), and so on. Axes 1 to
3 are x, y, z; the fourth is a perspective from an eye `eye` half-sides out (the cube in a cube);
axes 5 to 8 are fixed oblique directions, edges 0.9 × `size` long, so each new sweep reads as a new
direction (seen from the south at phi 60° to 95° their lines lie near 30°, 150°, 60°, and 120°, between
x and z). Lines are `EDGE` below four dimensions and `SPACE["tesseract"]` from four up, 2 px over a
7 px glow band; vertices are 5 px points. One updater draws it from the angle tracker (returned) and
the sweep tracker (`fig.sweep`).

- **`size`** is the side of the cube the figure is swept from: below four dimensions its edges, from
  four up its inner cell (the outer cell is 5/3 of it at the default eye). So **at sweep 0 an
  n-cube is exactly `hypercube(n − 1, size)`** at angle 0 (for four dimensions at any anchor; for
  others with `anchor="start"`): one replaces the other in one frame (s20.049a's "the same cube",
  s19.061c's "the inner cube at the old cube's place", s19.095's wire cube at `G4`).
  `tesseract(size)` keeps its old meaning, the middle section (its inner cell is 0.8 × `size`).
- **`sweep`** (`fig.sweep`, 0 to 1) is the extent of the last axis: 0 the (n − 1)-cube, 1 the whole.
  Tween it: `fig.sweep.animate.set_value(1.0)`.
- **`anchor`**: "center" centers the whole figure on `center`; "start" puts the face the sweep starts
  from at `center` (a figure growing out of the lower one at the same center).
- **`wake=True`**: faint copies (1.5 px at 0.15) of the swept (n − 1)-cube at sweeps 0.2, 0.4, 0.6,
  0.8, left as the sweep passes them (`fig.wake`, one path, below the edges): "a wake of its own".
- **`flat=True`**, for a 2D scene (§ 20): laid in the plane through `center`, its third axis drawn
  receding up and to the left at 30°, six tenths long (the book's oblique, `dg.oblique_cube`'s), so
  a cube looks like a cube; without it a 2D scene shows the top view (a cube at angle 0 is a square).
- **`cells()`**: the 2n bounding (n − 1)-cubes as paths that follow the figure (axis by axis, −1
  then +1): a tesseract's 8 cubes, a cube's 6 squares (closed, fillable), a square's 4 sides, a
  segment's 2 end points (dots). Transparent at rest; built on the first call. Tween their paint,
  never their points (the updater owns the points).
- **`flash_cells`** lights the cells one after another (edges at full `EDGE` with a glow; a cube's
  faces with `fill`) and puts them out; **`flash_corners`** swells a bright dot at each vertex in
  turn. Both follow a turning figure. Tweens of paint.
- **`luster_to(k)`** dims or brightens the figure (edges and corners × k up to 1, glow and wake × k);
  `luster_to(1)` restores; above 1 only the glow band brightens (s19.069's "brighten and settle" is
  `luster_to(1.3)`, then `luster_to(1.0)`). It also resets the wake to 0.15 × k, undoing s19.095's
  brightening to 0.35. Never `set_opacity`/`set_stroke(opacity=)` on the whole figure: that shows
  its resting cells and flashes. `FadeIn`, `FadeOut`, `Indicate` (pass the color), `GrowFromCenter`,
  `m.Create(fig)`, and `m.Create(fig.edges)` are safe.
- **`m.Create(fig, run_time=t)`** draws every part (wake, edges, corners) together over t: the
  figure overrides `Create` with `lag_ratio=0` (`Create`'s own lag of 1 drew its parts one after
  another, the edges in the first third of t or less). `m.Create(fig.edges)` draws only the edges,
  the corners showing from the start.
- **`spin(rate)`** turns it steadily (rad/s) from now on with a flow updater on the figure (the angle
  tracker need not be in the scene); `spin(0)` stops it dead; tween `fig.rate` for a ramp. Do not
  tween the angle while it spins. `clear_shot` keeps a kept hypercube's updaters
  (`drawn_by_updater`), so it goes on turning across the cut; `spin` attaches its drawing and its
  turning again in any case (`fig.spin(0)` revives a figure that does not turn).
- **Under animations of the whole figure.** `ManimGX` runs a mobject's updaters on a copy while an
  animation of the whole mobject plays; the copies share the figure's trackers, so a spinning figure
  goes on turning under `FadeOut`, `Indicate`, or a pulse and does not jump when it ends.
- `vertices()` gives the corners now, for rings at the corners of a figure that is not turning.
- **Moving and resizing it.** Two undrawn points in its family carry `origin` and `size` (twice
  their distance), so `move_to`, `shift`, `scale`, and their tweens move and resize the figure, and a
  lasting `scale` holds: s19.068's "rungs pulsing in step" is `rung.animate(rate_func=
  m.there_and_back, run_time=0.6).scale(1.15)`. `fig.size` and `fig.origin` may be set. Its turning
  comes from its trackers: a lasting `rotate` does not hold.
- **Cost.** One updater (frame by frame). An 8-cube is 1,024 edges in one path, its cells 16 paths
  of 448 edges (only if asked for): a few ms a frame. Keep the key's shadows off while hypercubes
  show (thin strokes cast blotchy shadows, bible § 6.2).
- **Extents** at size 1, angle 0, sweep 1 (x × y × z, u): 1-cube 1 × 0 × 0; 2-cube 1 × 1 × 0; 3-cube
  1 × 1 × 1; 4-cube 1.67 cubed; 5-cube 2.37 × 2.11 × 2.01; 6-cube 3.08 × 2.55 × 2.34; 7-cube 3.47
  × 2.89 × 3.08; 8-cube 3.85 × 3.23 × 3.82. **The largest over a whole turn** (default planes,
  ratio 0.5): 2-cube 1.41 × 1.41 × 0; 3-cube 1.70 × 1.70 × 1.41; 4-cube 1.77 × 2.59 × 2.59; 5-cube
  2.88 × 2.33 × 2.36; 6-cube 3.54 × 3.05 × 2.60; 7-cube 4.09 × 3.35 × 3.50; 8-cube 4.36 × 3.75 ×
  4.37. Frame a spinning figure by these.
- Raises `ValueError` for fewer than 1 or more than 8 dimensions, a bad plane, `eye ≤ 1`, or an
  unknown anchor.

```python
rungs = [sp.hypercube(n, 1.2, center=c, sweep=0.0)[0] for n, c in zip(range(1, 5), (L1, L2, L3, L4))]
self.add(*rungs)
self.line("s19.064", rungs[0].sweep.animate(run_time=2.0).set_value(1.0),
          m.AnimationGroup(rungs[0].flash_cells(), readout_2), cues=("a moving Point", "two terminal points"))
self.line("s19.070", ..., rungs[2].flash_cells(lag=0.25, fill=0.18), ..., cues=(..., "six bounding Squares"))
tess = rungs[3]
self.line("s19.067b", tess.sweep.animate(run_time=2.5).set_value(1.0), tess.flash_corners(lag=0.05),
          cues=("the motion of a divine Cube", "sixteen terminal points"))
tess.spin(0.25)                                                 # s19.068's flow, to the part's end
self.line("s19.072a", self.zoom(8.0, L4), tess.flash_cells(lag=0.3, duration=0.35), ...)
self.line("s19.074", m.AnimationGroup(*(r.luster_to(0.3, run_time=1.2) for r in rungs)),
          tess.luster_to(1.0, run_time=1.2), ..., cues=("If I am wrong, I yield", "if I am right", ...))
four, _ = sp.hypercube(4, size=1.2, center=c, sweep=0.0, flat=True)    # § 20, in a FlatScene
five, a5 = sp.hypercube(5, size=1.2, center=c, sweep=0.0, flat=True, anchor="start")
```

### `space.sections`

```python
def sections(solid: m.Mobject, *, count: int = 9, color=None) -> Sections
class Sections(m.VGroup):
    heights: list[float]
    def restroke(self, shot=None) -> Self
```

A solid as the book teaches it, built of planes (s19 LR4; s18.012): its `count` horizontal sections
at (k + ½)/count of its height, each a dashed outline (`STONE`, 1.5 px, 6 on 6 off) at its height,
bottom first. Circles for the cylinder, the cone, the sphere, and the pearl; squares for the cube and
the pyramid; triangles for the prism; pentagons and decagons for the dodecahedron. Takes one member
of `solids()`, a `pearl`, or any upright `Sphere`, `Cylinder`, `Cone`, or convex solid of planar
polygon faces (`Cube`, `Prism`), as it stands now; raises `TypeError` otherwise. It does not touch
the solid: the scene swaps one for the other. Each outline is cut into curves of nearly equal
length, so the dashes are even, and `restroke` keeps the dashes' screen length through zooms.

```python
rings = sp.sections(pearl, count=9)                                   # s18.012
self.line("s18.012", ..., m.LaggedStart(*(m.Create(x) for x in rings), lag_ratio=0.1), ...)
cut = {name: sp.sections(parade[name]) for name in parade.names}       # s19.043a's X-ray
self.remove(*parade); self.add(*cut.values())                          # in one frame
```

### `space.wire_box`

```python
def wire_box(a, b, *, dashed: bool = True, color=None, px: float = 1.5) -> WireBox
class WireBox(m.VGroup):
    lo: np.ndarray; hi: np.ndarray; corners: np.ndarray       # 8 corners: bottom 4, top 4
    def face(self, which="top", *, color=None, px=2.0) -> m.VMobject
    def restroke(self, shot=None) -> Self
```

The twelve edges of the axis-aligned box with opposite corners `a` and `b`: bottom four, top four,
uprights, each a styled line, dashed 6 on 6 off (`st.dashed`) or solid, `STONE` 1.5 px by default
(bible § 1.4's hypothetical style). `face(which)` ("top", "bottom", "north", "south", "east",
"west") is that face's outline as a new solid path (`EDGE`, 2 px), not a member.

```python
box = sp.wire_box(a, a + 0.707)                                       # s18.013, beside the pearl
self.line("s18.013", m.AnimationGroup(m.Create(box), m.Create(box.face("top"))), ...)
house = sp.wire_box(p(3.0, 15.0, 40.0), p(4.4, 16.0, 40.9))           # s19.053c (roof: st.dashed)
```

### Cards laid one on another

```python
def card_cube(side=1.0, *, cards=12, center=None) -> CardCube       # now records .homes
def place(cube, index: int, *, run_time: float = 0.9) -> m.Animation
def stack(cube, *, start: int = 0, run_time: float | None = 6.0) -> m.Animation
```

`CardCube.homes` holds each card's place in the finished Cube (fixed when it is built: build it
where it stands, `center=C1`, then lay the cards out). **`place`** lays one card: from wherever it
lies (s19's grid) it glides to 0.6 u above its place and drops onto it in the last 0.25 s, landing
exactly at `run_time` (put the tap there); a card never laid out appears 0.6 u above its place as it
falls. Frame by frame (two motions in a `Succession`; a card is six faces, so it costs little).
**`stack(start=k)`** lays cards k and up, 0.4 s apart: cards still at their places are lifted when
`stack` is called and join the scene as they fall (as before: call it before the Cube is in the
scene); cards laid out elsewhere glide to above their places (0.5 s), then drop. `run_time=None`
is the natural length (0.25 + 0.4 × (n − 1), plus 0.5 if any card glides); 6.0, the contract's
default, holds the Cube; a shorter one brings the cards closer, then shortens the glide and, below
0.25 s, the falls (the animation never outlasts `run_time`). No sounds inside.

s19.011 writes `m.LaggedStart(*(space.place(cube, k) for k in (4, 5, 6)), lag_ratio=0.5)` for cards
"placed 0.5 s apart": a `LaggedStart`'s lag is a share of each part's run time, so these start
0.45 s apart and land 0.9, 1.35, and 1.8 s after the cue (put the taps there). For 0.5 s write
`lag_ratio=0.5 / 0.9`; the landings are then 0.9, 1.4, and 1.9 s after the cue.

```python
cube = sp.card_cube(side=0.707, cards=12, center=C1)
for card, at in zip(cube.cards, grid): card.move_to(at)               # the 4 × 3 grid
self.line("s19.010", sp.place(cube, 2), sp.place(cube, 3), cues=("a second", "a third"))
self.line("s19.011", m.AnimationGroup(m.LaggedStart(*(sp.place(cube, k) for k in (4, 5, 6)),
          lag_ratio=0.5), orbit), sp.stack(cube, start=7, run_time=2.4),
          cues=("building up a Solid", "parallel to one another"))
```

### Pointland

```python
class Monarch(m.VGroup):
    def seen(self) -> sight.Sightable
    def eye_point(self) -> np.ndarray
    def centroid(self) -> np.ndarray
    def absorb(self, origins, *, run_time=2.5, lag=0.5, gain=1.1, radius=None, color=None,
               opacity=0.25) -> m.Animation
    def pulse(self, count: int = 1, *, run_time: float = 0.6, gain: float = 1.3) -> m.Animation
    def tinkle(self, duration: float = 2.0, *, rate: float = 4.0, depth: float = 0.15)
```

- **`seen()`**: the Point as the sight strip sees it, one lustrous point in `EYE` of luminance 1.3
  times the halo's present brightness and the core's opacity (nothing before it fades in). In a
  strip under `FOG_CLEAR` it is a bump two rays wide (0.93 on the two rays either side of dead
  ahead), the same at 2 u and 15 u: s20.013's "one bright pip that never grows". `sight.gather`
  finds it like a figure (`world=[monarch]`).
- **`eye_point()`, `centroid()`**: where the Point is, so helpers that take a figure take the Point:
  the returning ring of s20.029 and s20.042, `dg.rings(monarch, count=1, r1=1.5, run_time=1.6,
  returning=True)`, plays round it.
- **`ring_back(*, reach=1.5, run_time=1.6)`** (s20 LR5, as the script writes it): that returning
  ring, its reach at POINT width and in proportion at other shots, as `speak`'s. A pure tween.
- **`absorb(origins, *, run_time=2.5, lag=0.5, gain=1.1, ...)`**: rings start round each origin
  (s20.040: three at the frame's west edge, 0.5 s apart), close on the Point while they shrink
  (0.6 u at POINT width, in proportion at other shots), and vanish into it; the halo steps up a
  little as each arrives, to `gain` times its level at the last (`beam` goes on from there). The
  default is 1.1 so that s20.040's `beam(1.8)` on the next cue still brightens the Point from
  s20.037's 1.6 (1.6 × 1.1 = 1.76; at 1.3 the halo would reach 2.08 and the beam dim it on "to
  enhance Its happiness"). The rings join and leave the scene. A pure tween.
- **`pulse(count, ...)`**: `count` bumps of the halo to `gain` times its level, spread over
  `run_time`, ending where it began (s20.029: `pulse(count=6, run_time=3.0)`; s20.041's "two pulses":
  `pulse(count=2, run_time=…)`). A `gain` below 1 dips instead: s20.020's "the Monarch's halo dims
  to 0.6 and returns (1.5 s)" is `pulse(gain=0.6, run_time=1.5)`, and the halo that "breathes
  once" (`beam(1.15)` and back: s20.014b, s20.017, S20B's opening) is `pulse(gain=1.15,
  run_time=1.2)`; `beam(1.15)` alone leaves the halo at 1.15. A pure tween.
- **`tinkle(duration, ...)`**: the halo flickers `rate` times a second (rounded to whole flickers),
  rising from its level to (1 + 2 × `depth`) times it and back each time: the script's ±15 % read
  as 30 % from trough to crest, because a tween's paint cannot go below its start (`ManimGX` clamps a
  tween's paint between its two ends). A pure tween.
- Through `FlatScene.zoom` and `shot` the Point keeps its size on screen (tested in a `FlatScene`).

```python
self.line("s20.023a", monarch.tinkle(2.0), cues=("a tiny, low, monotonous, but distinct tinkling",))
self.line("s20.029", monarch.ring_back(), monarch.ring_back(), monarch.pulse(count=6, run_time=3.0),
          monarch.beam(1.6), cues=("What It thinks, that It utters", "that It hears",
          "Thinker, Utterer, Hearer, Thought, Word, Audition", "the All in All"), speaker=monarch)
west = [p(M[0] - 2.0, M[1] + y) for y in (0.45, 0.0, -0.45)]
self.line("s20.040", monarch.absorb(west, run_time=2.5, lag=0.5), monarch.beam(1.8),
          cues=("Its own Thought coming to Itself", "to enhance Its happiness"), speaker=monarch)
```

## 14. Cards and text

- `cards.section_card(section)`, `part_card(part)`, `page(name)`, `sheet()`, `turn(sheet, lines)`,
  `the_end()`, `credits()`: laid out in screen or page units and placed by the scene (`part_open`
  shows the section card). Long section titles wrap to two or three lines, never abbreviated; the
  rules keep the same clearance from the title's ink on both sides (ruling 29). `page("contents_1")`
  and `("contents_2")` are pp. 7 and 8. `part_card(2)` has `.part` "PART II", `.world` "OTHER
  WORLDS", `.epigraph` (two verse lines, the first indented 1.2 u).
- World text helpers take `shot=` for text that first shows after a zoom inside its own line:
  `cards.quotation(text, *, size=52, width=9.0, lines=None, shot=None, chars=None)`,
  `official(heading, articles, *, first=1, width=10.0, numbered=True, shot=None)` (`.heading`,
  `.articles`, one member per article), `register(title, rows, *, shot=None)` (`.title`, `.rule`,
  `.rows`), `certificate(word="", *, width=1.3, shot=None)`, `speaker_label(label, *, shot=None)`,
  `dagger(*, shot=None)`. Build screen-layer text with `shot=cards.SCREEN`.
- `cards.the_end()` is the p. 108 tailpiece: `.letters`, `.clouds`, `.words`, and
  `dissolve_clouds(run_time=4.0, *, seed=0)`, a pure tween in which the clouds and words drift
  0.12 to 0.5 screen units however it is scaled, the letters holding:
  `end = cards.the_end(); self.add_to_screen(end); self.beat(hold, end.dissolve_clouds(run_time=hold))`.
- `style.text(s, size=36, *, italic=False, smallcaps=False, tracking=0.0, color=STONE, opacity=1.0,
  shot=None)` refuses sizes under the floors of bible § 7.2 (36; 30 for capitals and small caps):
  never shrink text to fit, shorten it. A straight apostrophe between letters or digits is set as ’
  ("the Square's view" and "the Square’s view" give the same glyphs); ² and ³ are the font's own
  ("3² = 9"). `style.text_lines` sets rows in one `Typst` call; `style.rich(runs)` mixes roman, italic,
  and small caps in one line. `Typst` is called once per text: never typeset per frame.

## 15. Costs

Measured on this machine (1920 × 1080, 30 fps). "Frame by frame" costs about 0.15 ms per animated
leaf a frame; "batched" plays cost almost nothing but their draw.

| Component | How it plays | Cost |
| --- | --- | --- |
| a figure (`fg.make`, `fg.character`, `fg.Woman`, `fg.Regular`, ...) | each motion and look change one tween | 4 drawn leaves (lite 3, a Woman 5, a painted n-gon 3n + 2, a hypothetical figure 3) |
| `speak`, `face(figure)`, `feel`, `feel_round`, `transfix`, `weep` | tweens | frame by frame only in a play where the figure they read moves first |
| `grow`, `reshape`, `angle_to`, `flex`, `wobble`, `shatter` | one tween each (fragments one tween) | |
| `swaying`, `keep_facing`, `speaking`, `inside(follow=True)` | updaters | every play frame by frame while they run |
| `fg.Crowd.random(n, area=...)`, `mill`, `drift`, `make_way` | tweens | `lite` members; at most 40 moving figures in a shot with an updater |
| `fg.Crowd.dots`, `chroma.Populace` | tweens of a few point clouds | about nine leaves for any number; 4,000 dots built in 1.6 s; moving or recoloring them 0.7 to 0.9 s per second of film |
| `world.House`, `SquareHouse`, `NobleHouse`, buildings, `world.TOWN.build(rect, detail=...)` | static | "plan" is three leaves for any number of houses; "blocks" at CITY (34 fps for the whole city) |
| `world.Rain`, `HourGlass.flow` | updaters | negligible draw cost; `stop()` or `clear_shot` ends them |
| `FogWash.roll_in` | tweens | nine image leaves while it plays, one after |
| tablets | static or tweens | a counted tablet at most five leaves; a written one one leaf per mark |
| `self.sight(...)`, `strip.show()`, `self.unsight()` | an updater | 3 to 7 ms a frame over a street of 30 moving figures, about 1 ms when nothing moves; `fog_to` doubles the cast while it plays; two strips the sum (8 to 13 ms over 30 milling figures; `n=240` each if a shot misses the budget) |
| `LineSight` | an updater | 1.6 ms a frame for both pips over § 14's world |
| `CurveTrace` (frozen curve, reference) | a small updater | one `set_points` a frame |
| `StillStrip.show`, `hide`, `swim` | procedures | negligible |
| `cards.*` | tweens | `Typst` once; never typeset per frame |
| `diagram.*` | static or tweens | 1.5 px `STONE`; count with `count_to` (a procedure) |
| `dg.dissolve` | tweens | a town plan of 6 leaves split into 252 bands: 3.6 s to build, its 11 s play computed in 11.7 s at 960 × 540; begun with a zoom, frame by frame |
| `chroma.paint`, `unpaint`, `spread`, `paint_bill`, `paint_building`, `drain` | tweens, all beginning together | repaints in place |
| `lineland.LineWorld()` | build | about 1 s once a part |
| `start_motion` running | updaters | about 7 ms a frame (29 members and the far crowd); a 3 s zoom of the moving world 17 to 28 ms a frame |
| `start_dance` running | updaters | about 6 to 8 ms a frame |
| `twitter`, `war_cry` | procedures | 1.5 to 2.5 ms a frame each |
| `stir` | procedure | negligible (paint only) |
| voices, `strain`, look tweens, `Indicate`, `open_gap` | pure tweens | |
| `pointland.Monarch` | tweens | keeps its size through zooms |
| `space.Sheet`, `rig`, `pearl`, `card_cube`, `stack`, `place`, `swept_cube`, `tesseract`, `hypercube` | trackers drive updaters (frame by frame) | lit 3D about real time at 1080p ultrafast; shadows double it; an 8-cube is 1,024 edges in one path, a few ms a frame |
| `Rig.set`, `lamp`, `lamp_off` | pure tweens | `swing`, `swing_home` are procedures |

Measured on the sample scene (`film/sample.py`: a card, figures walking, the strip on one line,
labels, a pan, a zoom, a bed carried): 75.7 s of film in 63 to 83 s of rendering at 1920 × 1080,
30 fps, `medium`, CRF 16 (0.82 to 1.07 × real time, by the machine's other load), plus about 6 s of
process start-up per part; its drafts take 0.1 to 0.4 × real time.

## 16. Gotchas

- **What not to call on a Figure.** Never `set_opacity` (it fills the pivot ring and the glow), and
  never set its stroke or fill directly: use `appear`, `vanish`, `dim(k)` (also `.animate.dim(k)`),
  `eye_to`, `luster_to`, `look_to`, `shade_ends`, `inside()` for a filled overlay. `fig.dim` is a
  method that also reads as 3 for `ManimGX`; never assign it. In per-frame code use `fig.centroid()`
  and `fig.heading`, not `get_center()`. A figure's `vanish` and `shatter` take it out of the
  scene: take it out of any group first.
- **Motions of one figure.** Two motions begun together add; a motion begun later stops the
  earlier (§ 6). Never `grow` and walk one figure in one play. A look change begun during a motion
  lands at once when the motion ends: for a smooth change, begin it with the motion or after it.
  A motion's run time is fixed when its call is written (§ 6): write a chained motion while the
  figure stands where the one before leaves it.
- **What an introducer brings in** (the continuity pass, `FlatMixin._bring`). A `FadeIn` or
  `Create` makes its promise for its mobject's whole family before anything is brought in, so a
  member that another animation of the same play acts on (a zoom's width follower, an `Indicate`
  of a child, a door opened beside its house's `FadeIn`) joins with the rest when the introducer
  begins, at the introducer's opacity; before, it joined at the play's start at full strength
  (s04's standalone door lines, s07's Sketch groups, and s08's and s12's separate fades worked
  round that and still work). A mobject that only non-introducing animations act on still joins
  at its play's start (`ManimGX` by design): a `FadeTransform` target, a dissolve of a hidden
  group, a counter in a new `VGroup`, `FadeOut(VGroup(new, old))`. Add such a mobject at opacity
  0 before the play, or introduce it.
- **Small fixes of the continuity pass.** `fg.make(kind, side=...)` sets an Isosceles kind's side
  (`fg.make("workman", side=0.7)` raised a `TypeError` before); `dg.ruler` sets its figures and
  its unit off the bar by their extent along the ruler's normal, so an upright ruler's "10" no
  longer sits on its tick nor its unit across the bar (horizontal rulers unchanged);
  `Magnifier.fatten_dots` and the `AngleCounter`'s sign gap (§ 10) replace copies in s04, s05,
  s11, and s12; `tools/draft.py` hands `manimgx inspect` at most 36 moments spread evenly with the
  first and last always among them, so a part's last lines are checked too.
- **Groups and removers.** Take a member out of its group before a `FadeOut`, `vanish`, or `shatter`
  (`ManimGX` splits groups otherwise): for a Linelander, `world.people.remove(x)` and
  `world.members.remove(x)`; for a cupboard's tablets, `cup.take(t)`. Use `ReplacementTransform`
  when the part counts differ (0.1.1's `Transform` leaves duplicates).
- **Counters.** Count with `c.count_to(n)` (it reads its start when it begins) or
  `m.ChangeDecimalToValue` (it reads it when written: a `Succession` of them jumps back to the
  first value at each step). Never `c.animate.set_value(n)` (it blends the digits).
- **Indicate.** `m.Indicate` defaults to yellow: pass the color. On a Linelander it plays the
  library's light; on a strip part use `strip.indicate()`; on a lens's dots it grows each about its
  own center. At TOWN width a door jamb is a pixel: tween its width instead (s04.067b).
- **The strip** sees only what is in the scene; add the world before `self.sight(...)` or let
  figures `appear()` later. Never `FadeIn`/`FadeOut` a strip, still strip, `LineSight`, or pip
  (visibility changes are procedures: `show`, `hide`); never tween a strip part (point at it with
  `strip.indicate` and `strip.flash`). While the strip shows, keep the plan's action above the
  bottom 180 px (392 px with the brightness curve, 330 px with two strips).
- **Dashed things and zooms.** A dissolve, a populace animation, a chroma tween, or a motion begun
  during a zoom takes its leaves from the zoom's restroke until it ends; begin it on the zoom's
  cue. Everything is restroked when the zoom's play ends.
- **Doors.** An opened door keeps its line at opacity 0: dim a house's parts ([0] roof, [1] walls,
  [2] jambs, [4] partitions), not the whole house. `House.center`, `Building.center`, and
  `Hall.center` are properties that shadow `Mobject.center()`: write `move_to(m.ORIGIN)`.
- **cut_by** leaves a segment with an updater: remove it when the exit shot ends.
- **`ManimGX 0.1.1`** has no `set_width`, `set_height`, or `get_height` (use the `width`/`height`
  properties or `scale`); `rotate` and `scale` take `about_point=`; points are 3-vectors; the
  settings module is `manimgx.config`; `m.config.frame_rate` and `simulation_rate` must be 30;
  rendering with `-o` into a missing folder fails.
- **3D.** No translucent meshes (Appendix C ruling 6): `TiltScene` refuses a fade of a mesh and
  checks at the end; bring the pearl in opaque, from outside the frame or below the plane; `DX12` draws
  lit meshes black (`Vulkan` is the adapter here). Turn the key's shadows off
  (`self.rig.shadows(False)`) with the tesseract, a hypercube, or a Flatlander raised above the sheet;
  for the Sphere crossing the plane in close-up use a 16 to 20 u sheet; focus the shadow map on a
  region (`Rig.focus`, 30 to 40 u) for a small caster on a big sheet. Turn the key only through
  `Rig.swing` (a `set` and a tween of the key's point take each other over).
- A shot that only holds a still frame is stored as one long frame (a 1 fps MP4): extract its
  frames with `tools/draft.py`, which resamples, or at time 0. Never grab a frame with
  `ffmpeg -ss` alone: inside a long held frame it returns the next frame, which reads as a held
  frame drawn with the next frame's mobjects (the "still-frame merge" s13 once worked round was
  this artifact; resample, for example with an `fps` filter, and read the frame at its time).
- Draft with `tools/draft.py`, not the bare CLI: a CLI render or `manimgx inspect` writes the bed
  carry of the final renders (`film/out/carry/`), and `render_film` then renders that part again.
  Never write drafts or scratch videos into the project folder.
- The section card wraps long titles; never shorten a title. Text has size floors (36, or 30 for
  capitals and small caps; [bible § 7.2](bible.md#72-sizes)); recreations of the book's figures
  (p. 15, p. 31) need nearly the whole frame for that reason.

## 17. Where the build departs from the scripts

What scene authors write differently from their scripts, found when every library call the
scripts make was run as written (library pass 2, December 26). The rest of each script's calls
work as written.

**Every section.**
- `Isosceles.angle_to` keeps the apex by default (pass 1 kept the centroid: `pivot="centroid"`).
- `stop_facing()` and `quiet()` are instant animations (s04 LR7, LR8 asked for `-> Self`): give them
  to a beat or a cue, `self.beat(0.5, *[w.quiet() for w in women], *[w.stop_facing() for w in women])`.
- A swaying Woman's walks add no sway of their own: start `swaying` in an earlier cue or play than
  her first walk; list `w.swaying(...)` before `w.appear()` in a group for her to sway while she
  fades in. `clear_shot` stands a kept swaying Woman straight: call `swaying` again after the cut.
- `face(figure)` plans its run time when written (at least 0.4 s); `feel(corner=None)` fixes its
  corner (the one nearest the feeler's front) when written.
- Imagined speech is `dg.rings(at=ghost, dashed=True)`; `ghost.speak()` draws plain `EDGE` rings. A
  hypothetical figure wrapped in `sight.Thing(fig)` is seen in `EDGE` at luminance 1.0
  (`color=st.STONE` for its stroke color).
- `Crowd.dots` returns a `chroma.Populace` (a group of point clouds), not a bare `PMobject`;
  `.animate.shift`, `FadeIn`, and `m.VGroup(..., dots)` work.
- Tablets that are written on need `marks=()` (the default is 9 seeded ticks; a write on a counted
  tablet raises): s21's `tablet` and `tablet2`, s22's `page`.
- `world.apartment(mouth, heading)`: the heading points from the mouth into the room (s04's sense).
- `dg.sweep(...)` returns `(animation, group)`: give a cue `dg.sweep(...)[0]` or unpack it (s15.017,
  s15.018, s16.086, s16.090, s16.115, s16.116).
- A tally in the screen layer is built with `capacity=` and revealed with `tally.reveal(i)` or
  `tally.count_to(k)`; `m.FadeIn(tally[i])` only outside the screen layer (s10.005 to s10.006,
  s13.029 to s13.031, s13.066 to s13.071, s22.039 to s22.043b). `ChordChart.follow(tally=...)`
  reveals marks itself.
- Point at the strip with `strip.indicate(...)` and `strip.flash(...)` (s06.017, s15.037, s15.042,
  s16.004); a `LineSight` hidden (so detached) is attached again before the next "strip on" (s13,
  s14: one `LineSight` serves every block).
- Make a populace's animations, and a figure's chroma animations, in the order they play.

**§ 0.** s00 writes `fg.character("square", R=0.22, heading=PI / 4)`: add `scale=0.44` (and
`scale=0.6` for the native at R 0.30) so glow, eye, and edge scale with R.

**§ 2.** s02.024: `pop = dg.counter(6200, p(5.6, -2.9), align="right")` (the lower-right counter
grows leftward); `world.House(h.center, R=3.5)` works (`House.center`). Rain: `rain.begin(sweep=
True)` and `rain.end(drain=True)` as cue animations.

**§ 3.** s03.035: `hosp = world.building("hospital", p(6.5, -4.4), R=3.2, door_side="W")` (the
default door is South); the gate is 2.36 u in the west side's middle, the file on y −4.4 passing
0.5 u inside its lower jamb. `m.Create(gate_line)` (never defined) is `hosp.shut_gate()`:
`m.Succession(m.AnimationGroup(*walks), hosp.shut_gate())`. s03.010: the Priest is made with
`.set_luster(1.2)` (film/s03.py:399), so his glow rises with the cross-fade on "cannot be
distinguished from a circle,"; the script's `priest.luster_to(1.2)` on "the Circular or Priestly
order;" is dropped, because a look change begun between his `appear` and the end of the line's
zoom waits for the zoom's follower and landed in one frame at the play's end.

**§ 4.** s04.025a: build the losses curve with `losses = chart.curve_of(losses_f, caption="losses")`
(not added) and draw `chart.curve_between(0, 4, curve=losses)` and `(4, 8)`. s04.054: "There is
peace, in so far as..." needs `width=9.5` (two lines of 40 and 39 characters). s04.065:
`angle.count_to(a, run_time=...)` replaces the sketched `UpdateFromAlphaFunc` (`angle.set_degrees(a)`
sets it at once; whole degrees show "60° 0′"). s04.067b: every Eastern door glints with
`town.women_doors.animate(rate_func=m.there_and_back, run_time=2.0).set_stroke(st.EDGE,
width=st.shot().sw(8.0))` (an `Indicate` at TOWN width brightens single pixels).

**§ 5.** s05.047, s05.048: `angle.count_to(a, run_time=...)`. s05.036: `grandfather.weep()` slides
the drop out through the base (his eye sits at his base).

**§ 6.** s06.006's wash works as written (`FogWash` covers its area and no more). s06.017's flash
on `curve_peak_point` is `strip.flash(color=st.EDGE, flash_radius=0.2)`. s06.019a: take `trace =
strip.freeze_curve(opacity=0.45)` just before the line; `switch_to` to an `Eye` keeps the label.
s06.034: the Tradesman and the Serf, built after `sight()`, are not in the strip's world (pass
`world=` if they must be seen). s06.047: the seminary room's door is 1.76 u (a door is at most 0.85
of its side); the youths still pass. s06.031b: an arrow bent along an arc is the script's own
fallback (three `m.Arc` with a tick).

**§ 7.** s07.011, s07.029: `counter(..., align="right")` (a caption on its right). s07.032:
`fg.Crowd.dots(1200, area=(1.4, 0.15, 4.0, 2.4), opacity=0.6)` works. s07.006's perimeters are
bars with one bracket *about 3 ft* (ruling 10; `dg.unroll` is scene code).

**§ 8.** s08.008b: paint Chromatistes's house as a `House`: `world.TOWN.building(
"chromatistes_house")` with `skip=("chromatistes_house",)` in the plan (a `detail="plan"` house
cannot be painted). s08.014, s08.015: a magnifier copies what its target shows when it is built,
so build the lens from painted copies: `dg.magnifier(fg.Crowd([h1_pentagon.copy(),
*(chroma.painted(f) for f in h1_squares_and_tradesmen)]), center=p(-315, 162), zoom=8.0,
radius=12.0, at=p(-262, 176))` (likewise lens 2 with the Dodecagon and attendants). s08.020b:
`chroma.spread(outer_figures, origin=p(-0.8, 3.3), speed=10.0, speak=True)` (the rings "from mouth
to mouth"; at 6 u/s the zoom on "converting whole towns" begins while the front still paints
figures more than 11 u out, and their sides keep their width during the zoom). s08.023:
`n.count_to(6 * 2 ** (k + 1), run_time=0.3)` in the `Succession`. The theater's `.stage` is 0.48 R
north of its center (s08 shot 25's own line). Two strips (LR1): a strip built in a row where
another still shows stays until its own `hide()` or `unsight()`.

**§ 9.** The Hall: `chroma.Populace.assembly(women=False, convicts=False)` (and `assembly()` in
§ 10), so both sections seat the same ranks. s09.029, s09.033: keep handles to fade the imagined
halves, `imagined = [chroma.bill(w, hypothetical=True) for w in women[:3]]`, then
`m.LaggedStart(*(m.Create(x) for x in imagined), lag_ratio=0.3)` and `m.FadeOut(*imagined)`.
`NobleHouse` anchors are the rooms' middles (s09 LR7's (5.3, 1.0) lies outside the Wife's
apartment: use `house.room("wife_apartment")`); its doors are named as § 8 of this guide lists
(no door of the Hall). The University's East and West halls have their doors toward the court.
s09.027: `m.AnimationGroup(upper.hide_label(), lower.hide_label())`.

**§ 10.** s10.001: `m.Succession(*(count.count_to(k, run_time=1.0) for k in (1, 2, 3)))`. s10.018:
call `assembly.waiting()` when building the Hall; `assembly.fill(run_time=6.0)` leaves the guard
and the Women to `fill("convict")` and `fill("woman")`. s10.019, s10.036: `assembly.hide(rect)` and
`show(rect)` are 0.5 s animations: play `hide` in the line before or in a beat, while the slice is
off screen; `assembly.places(rect)` gives the stand-ins' classes and places. s10.035, s10.043:
`transfix(victim, sound=False)` works as written. s10.051: start the mill on "henceforth" with the
drain, `m.AnimationGroup(chroma.drain(painted_things, run_time=5.0), crowd.mill(5.0, reach=0.6,
seed=51))`, or in the pause (begun later, the mill takes the figures over and their colors stop
half drained).

**§ 11.** s11.013: `counter.count_to(n, run_time=0.55)` for each of the nine steps, the side counter
`align="right"`; s11.017: `counter.count_to(600)`, then `counter.count_to(700)`. s11.022:
`plot.development` comes from `add_curve(..., name="development")`. The cemetery's rows are 1.5 u
apart (bible § 3.3's 1.2 u is the stones'); the gymnasium's gate is 1.6 u in its West side.
s11.012: `m.Indicate(lens.vertices, scale_factor=1.3, color=...)` grows each dot in place.

**§ 12.** s12.005: the prison icon needs `door_side="W"` (its door then at (−0.64, −4.40); no cell
fits at R 2.4, so `interior=False` no longer matters). s12's apartments, closed at the west and open
at the east: `world.apartment(p(-3.4, y), WEST, length=2.4)`. s12.038: `plot.fertility` from
`add_curve(..., name="fertility")`. s12.034: the bride's luster reaches the strip as it rises.

**§ 13.** The motion with the zoom and the walk listed first (s13.009, s13.029) and
`Create(bond_arc)` before `add_rider` (s13.030) work as written. s13.011a:
`world.start_motion(..., home_at=self.predict("s13.011a", "intercept her motion"))` in s13.009.
s13.005: after `self.shot(...)`, `self.add(world.line.restroke())` for a Line added alone.
s13.007: `FadeIn(VGroup(*members_in_frame))` takes the world out of the scene's top level (later
zooms restroke the members one by one, not the far crowd): add the world whole with those members
`set_visible(0)` and play `m.AnimationGroup(*(x.appear() for x in members_in_frame))`, or keep the
`FadeIn` and `self.add(world)` after the line. s13.018 `square.animate(run_time=1.0).dim(0.3)` and
s13.021 `ghost.animate.dim(0.4)` work. s13.024: `self.add(plate)` adds the figure without its
caption group, as wanted. s13.026: make `visitor_thing` a plain dim `STONE` segment on the Line,
`LineSight(viewer, demo, label="a Man's view", also=[visitor_thing])`, and `FadeIn`/`FadeOut(
visitor_thing)` as written (`FadeIn(sight.Thing(...))` fails: a `Thing` is not a mobject); place
each visitor by its `extent()` so the near ends match within 1e-4 u, or every swap flashes.
s13.031: `S3.vanish(1.2)` leaves S3 in the world, invisible; the King's view no longer sees him.
s13.045: `king.eyes[0]` is his north eye. s13.050a: `m.AnimationGroup(king.voice("bass",
reach=None, shot=st.Shot(12.8)), king.voice("tenor", reach=None, shot=st.Shot(12.8)))` (made before
the line's zoom plays). The chorus: `world.start_dance(t_hit - 12.5, amplitude=0.25,
counter=pulse)` with `t_hit = self.predict("s13.056", "sends forth")`.

**§ 14.** s14.012a (optional): `king.voice(..., direction="both", reach=14.0, fade=False)` on both
voices frees the line about 3 s earlier than `reach=None` at FAR. s14.012b, s14.013: the arrivals
at the wives are `ll.dash(x0, "north", reach=d, speed=0.6, fade=False, hold=True)` (d is the
distance minus the dash's 0.36 u), and after `self.shot(...)` write `self.add(world.line.restroke())`.
s14.020: list `king.luster_to(1.3)` before `king.stir()` for the stir to show from the start.
s14.076: `self.drift(square, ...)` with `predict`. s14.078a: build `plate70 = ll.plate_p70(square,
world, frame_left=-3.6)` after the s14.075 turn, not in S14B's header. s14.095: the dashed square is
`dg.sweep(king_copy, 0.587 * m.UP, wakes=2, luminous=False, dashed=True, run_time=1.5)`.
s14.100: `self.cut_now(world_all, square, ghosts, sight, fade_in=[morning_house, morning_square])`.

**§ 15.** s15.037: `reference = strip.reference([woman_at_SP])` (not added), `m.FadeIn(reference)`
and `m.FadeOut(reference)` on its cues; the two flashes at the live curve's ends are
`m.AnimationGroup(strip.flash("first", color=st.EDGE), strip.flash("last", color=st.EDGE))`.
s15.042: `strip.indicate()`. s15.045b: `wife.feel_round(section, run_time=1.2, fraction=0.03)`
leaves her in contact. s15.051: `glass.flow(self.time_of("s15.051", "fallen", edge="end") -
self.time)` after s15.025, `glass.stop()` after s15.051.

**§ 16.** s16.004: `strip.indicate(color=st.STONE)` ("on the flat curve") and
`strip.indicate("line")` ("on the strip's segment"). s16.008: a whole `feel_round` needs R + 1.0 u
round the section; the study gives 0.85 u round `SP`, so clear the room. s16.060:
`m.Succession(sphere.rise(0.6, run_time=1.5), sphere.rise(-0.6, run_time=1.5))`; s16.064:
`sphere_right.rise(-2.0, run_time=2.0)` (never `sphere.animate.shift`, which suspends the section's
updater). s16.067: `dg.sphere_side(center, 0.5, plane_y=...)` (it needs its center). The strip
turns from `FOG_STANDARD` to `FOG_CLEAR` on "the absence of Fog" (ruling 8):
`strip.fog_to(sight.FOG_CLEAR, run_time=1.0)`.

**§ 17.** S17 is one part (`tools/flat_check.py S17`). LR6: give the side-view plate a z of 20 or
more to draw over the cover (or 19, added after the cover). s17.016: `cup.free_spot(0.09,
near=cup.tablets[1])`; from § 17 on the cupboard opens `angle=60 * DEG`. s17.031: `nhouse, nfamily =
world.family_house(world.TOWN.place("neighbor_house"), R=4.5)`.

**§ 18.** `cut_to(width=)` is the visible width (ruling 26), not the zoom tracker at
`start_width / width` (LR14). s18.002: `still = sight.still_strip(label="the Square's view")
.attach(self)` before the line, then `m.AnimationGroup(still.show(), still.swim(40, period=1.5))` on
the cue; "rises to the frame's middle, thickens ×6 and fades" is `m.AnimationGroup(still.line
.animate(run_time=1.5).move_to(m.ORIGIN).stretch(6, 1).set_opacity(0), self.cover(opacity=0,
run_time=1.5))`, and `still.hide()` when the shot is done with the label and ticks. s18.004c: "the
cover opens a crack and shuts" is `m.Succession(self.cover(opacity=0.85, run_time=0.4),
self.cover(opacity=1.0, run_time=0.4))`. S18A: `self.rig.focus(shadow, 40.0)` before "behold",
`self.rig.unfocus()` before the rise over the city. s18.033: `m.LaggedStart(*(m.Create(c) for c in
hills.caverns), lag_ratio=0.1)` (one path per hill). s18.058: `m.Create(dg.equal_marks(
brother.vertices(), count=1))` (an `AnimationGroup` of a mobject raises).

**§ 19.** S19C's gates: hypercubes of sizes 0.6, 0.5, 0.44, and 0.4 for n = 5 to 8 stay within 90 %
of a gate while they spin; s19.099 is `sp.hypercube(5, size=0.6, center=G5, sweep=0.0)`. S19B's
ladder: the turning tesseract at `L4` (size 1.2) reaches about 2.8 u above `L4`: keep the readouts
clear. s19.011: for cards "placed 0.5 s apart" write `lag_ratio=0.5 / 0.9` (a `LaggedStart`'s lag
is a share of each part's run time). s19.022a: the swept Cube moves whole (`swept.animate(
path_arc=...).move_to(...)`). s19.022b: `self.rig.swing_home(run_time=1.5)`, with `self.rig.set(
key=2.2, fill=0.5, ambient=0.15)` in the same group if the light is not standard. s19.061c: pass
`center=N0 + p(0, 0, 1.2)` (the inner cell is centered on it). s19.095: the wire cube at `G4` is
`sp.hypercube(3, size=1.6, center=G4)`. "A flow updater turns it at r rad/s" is `fig.spin(r)`;
"every flow stops dead" `fig.spin(0)`; "quickens to 1.0 rad/s" `fig.rate.animate.set_value(1.0)`;
"half drawn" (s19.101) `m.Create(fig.edges, rate_func=lambda t: 0.5 * t)`. s19.091:
`square.wobble(0.06, run_time=1.6)` works. s19.103: three flashes `self.rig.set(key=6.0,
run_time=0.3, rate_func=m.there_and_back)` starting 0.55 s apart, in an `AnimationGroup` of
`m.Succession(m.Wait(0.55 * i), ...)`. s19.112a: the thunder's flash over the black cover is a
second rectangle (`flash = self.veil(st.EDGE, 0.0, z=20)`, its fill 0 → 0.35 in 0.05 s and out in
0.6 s, then `self.remove_from_screen(flash)`); `self.cover(opacity=0, run_time=1.5)` on "when I
came to myself". The scripts' `space.cube_marks`, `room`, `visitor`, `gate` (and s18's
`ghost_sphere`, `ripples`, `waterline`, `outline_ring`) are scene code (§ 19 of this guide).

**§ 20.** S20B: `self.ground.fade_to(st.POINT_VOID, run_time=0)` before the first frame (the part
opens and closes in that color); `self.ground.restore(run_time=1.2)` in its last beat. s20.013:
`strip.set_backing(st.POINT_VOID)` right after `self.sight(...)`. s20.023a: `tinkle` rises from the
halo's level and falls back. s20.029, s20.042: the returning ring is `monarch.ring_back()` (s20
LR5; `dg.rings(monarch, count=1, r1=1.5, run_time=1.6, returning=True)` is the same). s20.040:
`monarch.absorb(west, run_time=2.5, lag=0.5)` then `monarch.beam(1.8)` as written. s20.049a: pass
`flat=True` in its `FlatScene`, and `anchor="start"` to the five-cube.

**§ 21.** s21.026: `m.FadeOut(house.cupboard.tablets)` would make `ManimGX` take the whole house out
of the scene: write `cup = house.cupboard`, then `m.FadeOut(*(cup.take(t) for t in
list(cup.tablets)))`. s21.024a: `dg.dashed_copy(dg.oblique_cube(side=..., cards=0))` (the default
14 cards dash 31 card lines too). s21.024a's quotation: `self.quote(..., at=p(-557.0, 45.0),
shot=st.Shot(st.ROOM))`.

**§ 22.** s22.005b: `dg.dashed_copy(dg.oblique_cube(side=..., cards=0))`. s22.012, s22.050a:
`dg.oblique_cube(side=0.32, cards=0, color=st.EDGE)` for a plain remembered Cube. s22.023a: build the
montage's hall and house with `dg.world_thumb("hall", size=1.4, frame=False,
person="hypothetical")` (and "house"), so the Square shows dashed until s22.025. s22.039:
`m.VGroup(weeks, weeks_caption, years)` goes to the live layer by itself now. s22.047a: "the lift
image is hidden at the cut" is `self.remove_from_screen(self.ground)`. s22.053: begin
`dg.dissolve(flatland, origin=p(214, -246), speed=22.0, hold=0.35, delay=t_all - t_tab,
shot=st.Shot(330.0))` on "these very tablets" together with the zoom, `t_tab =
self.predict("s22.053", "these very tablets")`, `t_all = self.predict("s22.053", "all the
substantial realities")` (begun later it takes the town's paths from the zoom's restroke). The
point after the ×256 zoom: `point = pl.Monarch(p(0, 0)); point.restroke(cards.SCREEN);
self.add_to_screen(point)` (built at 84,480 u it fills the frame). The cover is at z 19: members
above it stay visible through "Then a darkness".

## 18. Drafting and checking

| Step | Command | Output |
| --- | --- | --- |
| draft a part | `python tools/draft.py S04A` (`-t 10,40,end` for given times, `--out DIR`) | `drafts/s04-S04A.mp4`, one PNG per line (the end of the play that speaks it) and storyboards in `drafts/S04A/`, the layout report |
| check a `TiltScene`'s layout | `python tools/flat_check.py S17` (`-t ...`), or `python tools/draft.py S17 --flat` | `inspect` on the flat preview: judge only the flat stretches |
| check its mix | `python tools/check_mix.py S04A` | voice at −19.75 ± 1 LUFS, music at least 15 LU under every line, true peak ≤ 0 dBTP |
| render finals | `python tools/render_film.py --only s04 [--jobs 2]` (`--list` shows what is stale) | `renders/s04-S04A.mp4`, `.wav` (float, exact length), `.srt`, `.json` (heads, play ends, tails), `.log` |
| join | `python tools/join_film.py --only s04 -o build/s04.mp4` (the film: no arguments) | the MP4 with captions and chapters, mastered to −16 LUFS, −1.5 dBTP, verified |
| the score | `python tools/render_score.py --list`, `--check-only` | `music/`, `sfx/`, their manifests |

A scene file outside the playlist takes `--file F --section S --lines DIR` with every tool (the
sample: `--file film/sample.py --section t02 --lines tests/lines`). A part is final when its draft
reports no layout problem, its render cuts no sound short, and `check_mix` passes. Let
`tools/voice_daemon.py` finish before parallel renders, and run the join when the machine is
quiet. Style frames of every component are in `review/lib_*.png` (pass 1, approved by ruling 30)
and `review/lib2_*.png` (pass 2).

## 19. What stays in scene code

One section, one set piece, buildable from the contract (docs/library_requests.md § 3): define
these in the scene file, where a small helper function is welcome (paths and opaque meshes only in
3D): `dg.solid_glyph` (§ 0), `dg.coastline`, `dg.view_holder` (§ 1), `dg.sun_glyph`,
`dg.star_glyph` (§ 2), `dg.gauge` (§ 3), `figures.crack`, `diagram.sway_trace` (§ 4),
`figures.introduce`, `dg.voiceprint`, `dg.fetter`, `dg.calendar` (§ 5), `Crowd.whirl` (§ 6),
`dg.unroll` (§ 7), `world.flower`, `chroma.cycled` (§ 8), `dg.inference` (§ 9),
`Crowd.drift_toward` (§ 10), `dg.thermometer`, `dg.token` (§ 12), `dg.cut_mark` (§ 16),
`dg.elevation` (on `dg.sphere_side(...).follow` and `Section.height()`), `Figure.shudder` (§ 17),
`SquareHouse.plate87` (on `SquareHouse.labels`), `space.ghost_sphere`, `ripples`, `waterline`,
`outline_ring` (§ 18), `space.cube_marks`, `room`, `visitor`, `gate` (§ 19), `dg.flame` (§ 22).
(`FlatMixin.drift`, `style.HARD`, and `cut_now`, once listed here, are in the library.)
