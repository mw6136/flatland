# Front matter (prologue): shot script

Line file `film/lines/s00_front.json` (final, `tools/check_lines.py s00_front` prints OK): 22 card
lines, one part, `S00`. Sources: `book/sections/s00_front.md`, `book/notes/s00_front.md`, brief
§ 1, § 2, § 10; bible § 7.4, § 7.5, § 9, § 10, § 11.6, § 11.11, § 14 ("Prologue"), Appendix C;
`docs/sound.md` § 3.3 ("S00"), § 4.10. The front matter has no figure of the book (notes: "Figures in
the book: none"); the pages themselves are recreated in their printed arrangement.

## Decisions in the line file

- **Read, as cards** (kind `card`): the half-title, the whole title page with its epigraph and the
  publisher's imprint, the printer's imprint (p. 4), the dedication, the Part I page, and its epigraph.
  Brief § 1 has every word of the book spoken and excepts only the Contents (Appendix C.5); bible
  § 7.5 lists both imprints among the pages whose lines appear as they are read; docs/sound.md § 3.3
  reads the half-title, title page, and imprint under `titles` (its s00.000 to s00.013). All
  narrator; the two epigraphs are borrowed lines (Shakespeare, unattributed in the book), not
  characters' speech, as in `s12b_part2_title`.
- **Shown, not read** (`unspoken`, in book order): the Contents headings only (pp. 7 to 8; the section
  titles are a table and were never in the spoken text).
- **Merged printed lines** (ids kept from the first): the dedication is one unpunctuated sentence over
  19 printed lines, so it is read in nine phrases, each a few printed lines; every printed line still
  appears as it is read, through cue phrases. "FLATLAND" and "A Romance of Many Dimensions" stay
  separate on the half-title (the title's own beat), and are one line on the title page. The
  publisher's imprint keeps its four printed lines (s00.007 to s00.010); the printer's imprint is read
  as one phrase (s00.011, its three printed lines).
- **Pauses**: 2.5 s after "FLATLAND" (the foreshortening and `st_title`), 2.5 s after the half-title's
  subtitle, after "1884", and after the printer's imprint (page turns are played as beats in those
  pauses), 1.2 s after the epigraph, 0.45 s inside the imprint, 0.6 to 1.2 s between the dedication's
  phrases, 1.0 and 1.2 s on the Part card, 3.0 s at the end.

## Conventions of this script

- Code names follow the bible's contract: `cards`, `dg` = `flatland.diagram`, `st` =
  `flatland.style`, `fg` = `flatland.figures`, `world`, `sfx`; `p(x, y, z)` = `st.p`; `DEG` =
  `m.DEGREES`. Positions here are in **page units** (bible § 7.5): the sheet is 5.0 × 7.8 u, its center
  at the origin, x to the right of the page, y up the page; z is toward the camera once the sheet lies
  flat.
- **Cues (id):** each phrase is copied exactly from the line's text, in order; the arrow names the one
  animation it starts (several things on one cue are one `m.AnimationGroup`). Without a Cues bullet a
  line's animations span the whole line.
- `breathe=False` on every line that carries a camera move, and on every `self.beat` that does (the
  turns with a zoom or pan in shots 4, 6, and 7, and the descent); the other lines breathe (bible
  § 8.2), so nothing is still for more than about 8 s.
- An animation cued late in a line keeps the line playing until it ends (docs/api/sound_render.md
  § 3.1, rule 6), so every move below is sized to end within its line or its pause; nothing spans two
  lines.
- **A page turn** ("a half turn about its west edge in 2.4 s", bible § 7.5) is `turn(lines)` =
  `cards.turn(sheet, lines)` [LR2]: a leaf (a copy of the sheet and of the lines now shown) lifts off
  the page toward the camera and turns over to the west about the sheet's west edge, its lines fading
  out by the half-way point (when it is edge-on) and its paper fading out over the second half; under
  it the base sheet is already blank, and the next page's lines appear on it as they are read. Played
  as `self.beat(2.5, turn(...))` after a page's last line, which is called with `pause=0` (the line
  file's pause is the turn). Blank versos (pp. 2, 6, 10) are skipped.
- Pages: `half_title`, `title`, `imprint`, `ded`, `c1`, `c2`, `part1` = `cards.page("half_title")`,
  `"title"`, `"imprint"`, `"dedication"`, `"contents_1"`, `"contents_2"` [LR3], `"part_one"`. Every
  printed line is a member in reading order (bible § 11.6), so `title[4]` is the epigraph and `ded[7]`
  is "Of THREE Dimensions" (the 19 dedication lines are `ded[0]` "To" to `ded[18]` "Of SOLID HUMANITY").
  All pages lie on the sheet 0.01 u above it, built at the start as children of one group, `paper`,
  with every line at opacity 0, so they move with the sheet. Lines appear with `m.FadeIn` (1.0 s)
  unless stated. Colors: lettering `EDGE`; the rim and the ladder's empty frames `STONE`.
- No figure of the world has a voice here; there are no speech rings, labels, or captions.
- `[LRn]` marks a library request (end of file).

## Part S00

| | |
| --- | --- |
| Scene class | `S00(PrologueScene)` (a `TiltScene`: 3D, unlit, no lights), `section = "s00_front"`, `start_width = 16.0` (frame 16 × 9 u, so the flat page is 87 % of the frame's height at zoom 1), `start_center = (0.0, 0.0)` |
| Lines | s00.000 to s00.040 (22 lines) |
| Setting | the void (`POINT_VOID`, no lift, no light) and one sheet of paper, 5.0 × 7.8 u, fill `GROUND` at 1.0, rim `STONE` at 0.6, 1.5 px |
| Props on stage | `paper` = `sheet` (`cards.sheet()` [LR2]: `.fill`, `.rim`) with the seven pages listed above; the byline square `square = fg.character("square", R=0.22, heading=PI / 4)` [LR5] (gold glow, its eye at its upper right corner) at page `p(1.85, 0.62)` beside "A SQUARE", hidden; the humble native and the ladder in the void right of the page (s00.017 to s00.027); the five small solids under the dedication's last line (s00.031); the Contents' icons in the void right of the page (shot 6) |
| Starting position | `paper` stands upright, turned up out of the xy-plane: `paper.rotate(PI / 2, axis=m.RIGHT, about_point=ORIGIN)` (its face toward the camera at theta −90°); every page line at opacity 0; the sheet itself at opacity 0 |
| Camera at frame 0 | `self.set_camera_orientation(phi=68 * DEG, theta=-110 * DEG, focal_distance=16, zoom=0.8)`, an instant setting before anything is drawn (strong perspective, the page seen from its left and a little above) |
| Music (docs/sound.md § 3.3) | t = 0: `self.bed("titles")` (a feature; its hit, the theme's entry, falls at 22.0 s, where s00.000 begins; ducked only 3 dB under card lines); `self.sting("st_title", hit_at=...)` as the title becomes a line (s00.000); `self.bed("bed_rise", gain=-2, depth=6, fade=4)` immediately before s00.014; `self.sting("fold_up", ...)` on "THREE Dimensions" (s00.019); `self.sting("fold_down", ...)` on "ONLY Two" (s00.022); `self.bed_gain("music", 3, ramp=3)` immediately before s00.026; `self.bed_gain("music", -6, ramp=4, at=self.word_time("Of that most"))` after s00.029 (where s00.030 began; it holds through the pull-back); `self.bed("bed_plane", gain=-3)` as the Contents appear (where s00.033 was); `self.sting("part_one")` and `self.bed_stop("music", fade=2)` immediately before s00.038; the epigraph closes over the phrase's last bars and its single A3 rings through the end |
| Opening | the film's first frame is black; the sheet fades out of the black over 6 s (no card: the front matter has no title line, so `part_open()` only sets up, bible § 11.11) |
| Closing | the Part I page lies flat and becomes the ground: the lettering fades, the lift comes up, the camera descends straight down; the last frame is the bare ground with its lift, identical to a 2D scene's empty ground, and the part ends without a fade, so the cut to § 1's card is invisible (bible § 9, "prologue to § 1") [LR1] |
| Estimated duration | 2.6 min (22 s of void, 159 words at 164 a minute, pauses, about 30 s of silent pages and turns, the wait for `part_one`); the theme in `titles` (22.0 to 56.3 s) carries s00.000 to s00.009, its tail the printer's imprint |
| Motifs (bible § 7.5, § 14) | the sheet in the void turning to lie flat; the title seen edge-on as a glowing line; the byline's square turning edge-on into a line; the dedication's ladder of dimensions in flat projections, all in `EDGE` (square, cube, tesseract, two empty frames); "SOLID HUMANITY" set over small solids while the camera draws back; the Contents as a silent map of the film; the Part I page becoming the ground |

### Shot 1. The sheet in the void (0 to 22 s, before any line)

No narration. `self.bed("titles")` at t = 0.

- **0 to 14 s**: `self.beat(14.0, ...)` with `breathe=False`: the sheet (fill and rim, not its lines)
  fades in over the first 6 s (`m.FadeIn(sheet, run_time=6)`); the camera swings slowly round to face
  the page, `self.tilt(phi=68 * DEG, theta=-90 * DEG, focal=16, run_time=14)`, while
  `self.camera.zoom_tracker` rises 0.8 → 0.9 over the same 14 s (a different tracker, so the two
  compose). A single hanging page, seen in perspective, in pure black (brief § 2). The music's open
  chord, without a third, fades in under it.
- **14 to 22 s**: `self.beat(8.0, ...)`, `breathe=False`: the page tips back to lie flat,
  `m.Rotate(paper, -PI / 2, axis=m.RIGHT, about_point=ORIGIN, run_time=5.0)` (its top edge falls away
  from the camera), and, starting 1.5 s later (`m.Succession(m.Wait(1.5), ...)`), the camera rises to
  look straight down, `self.flatten(run_time=6.5)` (phi 0, theta −90°, focal 60) with the zoom tracker
  0.9 → 1.0. For about two seconds the flat page is seen obliquely, foreshortened, before it opens out
  square to the camera: it reads as a page settling, not as a camera move. The chord narrows to the
  dyad as it settles. At 22.0 s the view is exactly the 2D view (bible § 6.2).

### Shot 2. The half-title, and the title seen edge-on (s00.000, s00.001)

**s00.000** *FLATLAND*
- Screen: the blank page flat under the camera, filling 87 % of the frame's height.
- Cues: ("FLATLAND",) → `m.Succession(m.Write(half_title[0], run_time=0.9), self.tilt(phi=89 * DEG,
  theta=-90 * DEG, focal=60, run_time=2.4))`: the word writes itself in the title's italic capitals,
  then the camera sinks to the page's southern edge until the page and its word foreshorten into a
  single glowing horizontal line across the middle of the frame (the rim and the lettering, all that
  is left, read as one bright line). `breathe=False`.
- The line's 2.5 s pause holds on the line (the "first lesson" of the film: a plane seen edge-on is a
  line, notes set piece 1).
- Sound: after the line, `self.sting("st_title", hit_at=self.word_time("FLATLAND") + 3.3)`: the
  glissando runs as the page flattens and the low bell strikes the moment it becomes a line.

**s00.001** *A Romance of Many Dimensions*
- Cues: ("A Romance",) → `m.AnimationGroup(self.flatten(run_time=2.4), m.FadeIn(half_title[1],
  run_time=1.2, lag_ratio=0.1))`: the camera rises back over the page and the line opens out into the
  page again, its subtitle appearing beneath the title in italics, as the half-title prints it (bible
  § 7.2). `breathe=False`.
- Called with `pause=0`, then `self.beat(2.5, turn(half_title))`: the leaf turns to the title page
  (the theme plays on; nothing is read).
- No other shot of the film uses the camera's own tilt before § 17; here, in the 3D prologue, it is
  the reader's view (brief § 2), and the flat world begins only when the prologue ends.

### Shot 3. The title page (s00.002 to s00.010)

**s00.002** *FLATLAND A Romance of Many Dimensions*
- Cues: ("FLATLAND", "A Romance") → `m.FadeIn(title[0])`; `m.FadeIn(title[1])`. Breathing.

**s00.004** *With Illustrations by the Author, A SQUARE*
- Screen: the title and subtitle at the top of the page; the byline appears below them.
- Cues: ("With Illustrations", "by the Author,", "SQUARE") → `m.FadeIn(title[2])`;
  `m.FadeIn(title[3])`; `m.Succession(m.Create(square[1], run_time=1.0), m.FadeIn(m.Group(square[0],
  square[2]), run_time=0.3), m.Rotate(square, PI / 2, axis=m.RIGHT, about_point=square.get_center(),
  run_time=1.2))` (the figure's family: [0] glow, [1] body, [2] eye, bible § 11.3): beside "A SQUARE"
  a small square draws itself side by side in `EDGE`, takes its gold glow and its eye, then turns
  about its horizontal axis until it stands edge-on to the camera and is seen as a short bright line
  (bible § 7.5: the byline's square "draws itself and turns edge-on into a line"). Breathing.
- The 2.0 s pause holds the little line beside the byline.

**s00.006** *“Fie, fie, how franticly I square my talk!’*
- Cues: ("“Fie,", "square") → `m.FadeIn(title[4], run_time=1.5)` (the epigraph in italics with its
  printed marks, the odd closing mark as printed); `m.Rotate(square, -PI / 2, axis=m.RIGHT,
  about_point=square.get_center(), run_time=1.0)`: on "square" the little line turns face-up again
  and is a square: the pun, in geometry. Breathing. The 1.2 s pause leads to the imprint.

The publisher's imprint at the foot of the page, one printed line a line (the theme's last bars):

**s00.007** *LONDON*
- Cues: ("LONDON",) → `m.FadeIn(title[5])`. Breathing.

**s00.008** *SEELEY & CO., 46, 47 & 48, ESSEX STREET, STRAND*
- Cues: ("SEELEY",) → `m.FadeIn(title[6], run_time=1.5)`. Breathing.

**s00.009** *(Late of 54 FLEET STREET)*
- Cues: ("(Late of",) → `m.FadeIn(title[7])` (*Late of* in italics, the street in small capitals, as
  printed). Breathing.

**s00.010** *1884*
- Cues: ("1884",) → `m.FadeIn(title[8])`. Breathing. The theme's final D (56.3 s into `titles`) lands
  about here.
- Called with `pause=0`, then `self.beat(2.5, turn(title))`: the whole title page, read, turns over.

### Shot 4. The printer's imprint (s00.011)

**s00.011** *LONDON: R. CLAY, SONS, AND TAYLOR, BREAD STREET HILL.*
- Screen: p. 4, blank but for the imprint in small type at its middle (`imprint[0]` to `imprint[2]`).
- Cues: ("LONDON:", "R. CLAY,", "BREAD STREET HILL.") → `m.FadeIn(imprint[0])`; `m.FadeIn(imprint[1])`;
  `m.FadeIn(imprint[2])`, each printed line on its words. Breathing; the theme's tail rings under it.
- Called with `pause=0`, then `self.beat(2.5, m.AnimationGroup(turn(imprint), self.zoom(10.67,
  center=p(2.3, 1.0))))`: the leaf turns to the dedication while the camera moves in (zoom tracker to
  1.5) and right, so that the page fills the left half of the frame and the black void opens on the
  right (x from 2.5 to 7.6): the dedication's ladder will stand there, in Space, where its readers
  live. One camera move.

### Shot 5. The dedication: the ladder of dimensions (s00.014 to s00.031)

Layout on the page: the 19 printed lines, centered, about 0.35 u apart, line k at page y ≈
3.12 − 0.35 k. The ladder stands in the void at the right, in the page's plane, drawn in `EDGE` lines
(1.5 px, no fill, no glow; color first comes in § 8 and the tesseract's own color belongs to Part II,
bible § 7.5). Sound: immediately before s00.014, `self.bed("bed_rise", gain=-2, depth=6, fade=4)`
(a 4 s crossfade from `titles`).

**s00.014** *To The Inhabitants of SPACE IN GENERAL And H. C. IN PARTICULAR*
- Cues: ("To", "The Inhabitants", "And H. C.") → `m.FadeIn(ded[0])`;
  `m.AnimationGroup(m.FadeIn(ded[1]), self.tilt(phi=18 * DEG, theta=-90 * DEG, focal=60,
  run_time=1.5))`; `m.AnimationGroup(m.FadeIn(ded[2]), self.flatten(run_time=2.0))`: as the
  inhabitants of Space are named, the camera leans a little out of the vertical, so that for a moment
  the page is seen in perspective from where its readers stand, and it settles back as H. C. is named
  (the tilt ends before the flatten begins: one camera move at a time). `breathe=False`.

**s00.017** *This Work is Dedicated By a Humble Native of Flatland*
- Cues: ("This Work", "By a Humble", "Native of Flatland") → `m.FadeIn(ded[3])`; `m.FadeIn(ded[4])`;
  `sq.appear(run_time=0.8)` where `sq = fg.character("square", R=0.30, heading=PI / 4)` at `p(4.6, 0.4)`
  in the void: the humble native, a small luminous square with his gold glow, lying in the page's
  plane. Breathing.

**s00.019** *In the Hope that Even as he was Initiated into the Mysteries Of THREE Dimensions*
- Cues: ("In the Hope", "Even as he", "Of THREE Dimensions") → `m.FadeIn(ded[5])`;
  `m.FadeIn(ded[6])`; `m.AnimationGroup(m.FadeIn(ded[7]), grow)`, where `grow` turns the square into a
  cube drawn as a flat projection: `cube = dg.wire_cube(0.42, offset=(0.30, 0.22))` [LR6] laid over
  the square's outline; its back square slides out from the front one to the offset while the four
  joining edges grow from the corners (1.4 s), and the square's gold glow and eye fade out (a cube is
  no Flatlander). Breathing.
- Sound: after the line, `self.sting("fold_up", at=self.word_time("THREE Dimensions"))`.

**s00.022** *Having been previously conversant With ONLY Two*
- Cues: ("Having been", "With ONLY Two") → `m.FadeIn(ded[8])`; `m.AnimationGroup(m.FadeIn(ded[9]),
  fold)`, where `fold` is `grow` reversed (1.2 s): the back square slides back onto the front one, the
  joining edges shrink into the corners, and the square takes back its gold glow and its eye.
  Breathing.
- Sound: after the line, `self.sting("fold_down", at=self.word_time("ONLY Two"))`.

**s00.024** *So the Citizens of that Celestial Region May aspire yet higher and higher*
- Cues: ("So the Citizens", "May aspire") → `m.FadeIn(ded[10])`; `m.AnimationGroup(m.FadeIn(ded[11]),
  self.pan(p(2.3, 0.3), run_time=3.5))`: the slow ascending crawl begins, the printed lines rising up
  the frame as the camera moves down the page; it continues in steps through s00.027. `breathe=False`.

**s00.026** *To the Secrets of FOUR FIVE OR EVEN SIX Dimensions*
- Sound: immediately before the line, `self.bed_gain("music", 3, ramp=3)`.
- Screen: the ladder is laid out in one row at the height of this printed line (page y ≈ −1.08), five
  slots 1.0 u apart at x = 3.1, 4.1, 5.1, 6.1, 7.1, each figure about 0.7 u across.
- Cues: ("To the Secrets", "FOUR", "FIVE", "SIX Dimensions") →
  `m.AnimationGroup(m.FadeIn(ded[12]), sq.animate.move_to(p(3.1, -1.08)), m.Create(cube2),
  self.pan(p(2.3, -0.4), run_time=3.0))`: the square drops into the first slot and a second small cube
  (`dg.wire_cube(0.42)`) stands in the second; `m.FadeIn(tess)` with `tess =
  dg.projected_tesseract(0.35)` in slot 3, turning (a slow updater on its angle, one turn in 12 s,
  removed with the ladder at the end of the shot); `m.Create(frame5)`; `m.Create(frame6)`: two empty
  dashed `STONE` square frames (0.7 u, 6 on, 6 off) in slots 4 and 5, left empty: beyond four the film
  pretends to depict nothing (notes, "Hard to visualize"). `breathe=False`.

**s00.027** *Thereby contributing To the Enlargement of THE IMAGINATION*
- Cues: ("Thereby contributing", "the Enlargement") →
  `m.AnimationGroup(m.FadeIn(ded[13]), self.pan(p(2.3, -1.1), run_time=3.0))`;
  `m.AnimationGroup(m.FadeIn(ded[14]), m.Succession(m.AnimationGroup(frame5.animate(run_time=0.8)
  .scale(1.3), frame6.animate(run_time=0.8).scale(1.3)), m.AnimationGroup(frame5.animate(run_time=0.8)
  .set_stroke(st.EDGE, opacity=0.8), frame6.animate(run_time=0.8).set_stroke(st.EDGE, opacity=0.8))))`:
  on "Enlargement" the empty frames enlarge, then brighten as "THE IMAGINATION" is said: the only
  reward the dedication promises (one chain, so the brightening never cuts the enlargement short).
  `breathe=False`.

**s00.029** *And the possible Development Of that most rare and excellent Gift of MODESTY*
- Cues: ("And the possible", "Of that most", "MODESTY") → `m.FadeIn(ded[15])`; `m.FadeIn(ded[16])`;
  `self.zoom(16.0, center=p(1.6, -0.8), run_time=2.0)`: on "MODESTY" the camera begins to draw back
  (zoom tracker 1.5 → 1.0). `breathe=False`.
- Sound: after the line, `self.bed_gain("music", -6, ramp=4, at=self.word_time("Of that most"))`.

**s00.031** *Among the Superior Races Of SOLID HUMANITY*
- Screen: under the last printed line, on the page's bottom margin (page y ≈ −3.55), a row of five
  small solids drawn as flat projections in `EDGE` lines, 0.35 u each and 0.25 u apart, centered: a
  cube, a square pyramid, a cylinder, a cone, and a sphere (a circle with its equator) [LR7].
- Cues: ("Among the Superior Races", "Of SOLID HUMANITY") → `m.AnimationGroup(m.FadeIn(ded[17]),
  m.LaggedStart(*(m.Create(s) for s in solids), lag_ratio=0.2))`: the solids are drawn the moment
  "Superior Races" is heard, so its sense is dimensional before the line is over (bible § 10,
  notes "Sensitive content"); `m.AnimationGroup(m.FadeIn(ded[18]), self.zoom(32.0, center=p(1.0,
  -0.4), run_time=3.0, rate_func=m.rush_into))` [LR12 of script/s11.md]: the last line is set
  directly over the solids while the camera draws back to twice the distance, the page, its ladder, and
  its solids becoming small in a large dark space (notes set piece 4). `breathe=False`.
- Called with `pause=0`, then `self.beat(2.5)`: the small page holds in the void, the tesseract
  turning.

### Shot 6. The Contents: a silent map of the film (where s00.033 to s00.037 were)

Shown, not read (brief § 1, Appendix C.5). Sound: `self.bed("bed_plane", gain=-3)` at the start of the
shot (a 3 s crossfade from `bed_rise`). Icons in the void right of the page, `EDGE` 1.5 px, no fill;
each fades in (0.8 s) as the camera passes its entries. "A sheet" is a small parallelogram in oblique
view (1.6 × 0.9 u, top edge offset 0.4 u right).

- `self.beat(2.5, m.AnimationGroup(turn([*ded, *solids]), m.FadeOut(ladder, run_time=1.2),
  self.zoom(12.0, center=p(1.6, 1.6))))`, where `ladder` holds `sq`, `cube2`, `tess` (its updater
  removed), `frame5`, and `frame6`: the leaf takes the dedication and its solids, the ladder fades from
  the void, and the camera comes back in to the top of p. 7 (CONTENTS / PART I / THIS WORLD, then
  *Section* and § 1 to § 12; American spelling on the page: *Of the Universal Color Bill*).
- `self.beat(7.0, m.LaggedStart(*(m.FadeIn(c1[i]) for i in range(len(c1))), lag_ratio=0.08),
  self.pan(p(1.6, -1.6), run_time=7.0), icon_sheet)`: the page's lines appear top to bottom as the
  camera glides down; beside PART I / THIS WORLD, the sheet icon with four tiny figures (dots and
  short strokes) drifting on it (Part I is a sheet).
- `self.beat(2.5, m.AnimationGroup(turn(c1), self.pan(p(1.6, 1.6), run_time=2.5)))`.
- `self.beat(7.0, m.LaggedStart(*(m.FadeIn(c2[i]) for i in range(len(c2))), lag_ratio=0.08),
  self.pan(p(1.6, -1.6), run_time=7.0), icons_two)`: p. 8 (PART II / OTHER WORLDS, § 13 to § 22,
  American spelling: *endeavored*); beside § 13 and § 14 a horizontal line 1.6 u long with three short
  bright dashes and two points on it (Lineland); beside § 15 to § 19 the sheet with a small circle
  hovering 0.6 u above its middle and a dashed `STONE` line from it down to the sheet (a sheet with
  space above it); beside § 20 a single point, an `EYE` core with its halo (Pointland); beside § 21
  and § 22 the sheet again, dimmer (opacity 0.6). Nothing is labeled.

### Shot 7. The Part I page, and the descent (s00.038 to s00.040)

- `self.beat(2.5, m.AnimationGroup(turn(c2), self.zoom(16.0, center=p(0, 0))))`: the camera returns to
  the whole page, square under it, zoom 1.

**s00.038** *PART I*
- Sound: immediately before the line, `self.sting("part_one")` and `self.bed_stop("music", fade=2)`.
- Cues: ("PART I",) → `m.FadeIn(part1[0], run_time=1.2)` (italic capitals, tracking 0.15 em,
  bible § 7.4). Breathing.

**s00.039** *THIS WORLD*
- Cues: ("THIS WORLD",) → `m.FadeIn(part1[1], run_time=1.2)`. Breathing.

**s00.040** *“Be patient, for the world is broad and wide.”*
- Cues: ("“Be patient,", "broad and wide.”") → `m.FadeIn(part1[2], run_time=1.6)` (italic, in its
  quotation marks); `m.AnimationGroup(sheet.animate(run_time=4.0).scale(6.0), m.FadeOut(rim,
  run_time=2.0))`: as "broad and wide" is said, the page's edges run outward past the frame and its rim
  dissolves: the sheet is no longer a page but a plane, `GROUND` from edge to edge (notes set piece 6:
  "THIS WORLD" over a vast, empty plane stretching in every direction). `breathe=False`.
- Called with `pause=0`, then `self.beat(6.5, ...)` (the line's 3.0 s pause and the end of `part_one`,
  which must be heard out): the lettering fades (`m.FadeOut(part1, run_time=3.0)`); the camera descends
  straight down, the zoom tracker 1.0 → 2.5 over the 6.5 s (the fading words swell as we fall through
  them into the plane); from 2.0 s the lift comes up over 2.0 s, `self.become_ground(run_time=2.0)`
  [LR1]. The `part_one` phrase collapses to its single A3 while the frame empties. Then
  `self.part_close(to="ground")` [LR1]: no fade; the last frame is the bare ground with its lift, and
  § 1's card fades in over the same ground (bible § 9).

## Library requests

- **LR1 The prologue's ending.** (a) `FlatMixin.part_close(*, to: str = "auto")`, with `to="ground"`
  ending on the bare ground with no fade (and stopping the part's music as usual); bible § 9 asks for
  a straight cut from the prologue to § 1, while § 11.11 makes `part_close` fade a section's last part
  to black. (b) `PrologueScene.become_ground(*, run_time: float = 2.0) -> m.Animation`: fades in the
  standard `world.Ground(lift=8.0)` over the whole frame (pinned, since by then nothing else is on
  screen), so that the prologue's last frame equals a 2D scene's empty ground pixel for pixel.
- **LR2 The paper.** `cards.sheet(*, width: float = 5.0, height: float = 7.8) -> m.VGroup` (members
  `.fill`, `GROUND` at 1.0, and `.rim`, `STONE` at 0.6, 1.5 px) and
  `cards.turn(sheet: m.Mobject, lines: Sequence[m.Mobject], *, run_time: float = 2.4) -> m.Animation`:
  a leaf made of copies of the sheet and of the given lines, rotated by π about the sheet's west edge
  (axis `m.UP`), rising toward the camera, its lines fading to 0 by t = 0.5 (edge-on) and its paper
  fading over the second half, removed at the end; the originals are hidden at its start. Pure tweens.
- **LR3 Two Contents pages.** `cards.page("contents_1")` (p. 7: CONTENTS, PART I, THIS WORLD,
  *Section*, § 1 to § 12) and `cards.page("contents_2")` (p. 8: PART II, OTHER WORLDS, *Section*, § 13 to
  § 22), one member per printed line, in American spelling (*Color*, *endeavored*). The bible names a
  single `"contents"` page, but the Contents fills two printed pages and the film turns between them.
- **LR4 Front-matter pronunciation: a check, not new code.** `Espeak` reads `PART I` as "part eye"
  (checked). `flatland/voices.py` gained `PART I` → "Part one", `PART II` → "Part two", and initials
  ("H. C." → "H C", "R. CLAY" → "R CLAY") at 21:41; but the voice daemon running since 20:33 loaded the
  older module, and the cache key is the line's text, not its spoken form. If s00.011, s00.014, s00.026,
  or s00.038 (and s02.019a, "RO, OF", read "O F" by the new lexicon) are spoken by that process, delete
  their entries from `film/voice/` and speak them again with the current module (or restart the daemon
  before it reaches s00_front). The restored imprint reads correctly with the current module
  (phonemized: "Seeley and Company, forty-six, forty-seven and forty-eight, Essex Street, Strand";
  "eighteen eighty-four"; "London: R Clay, Sons, and Taylor, Bread Street Hill").
- **LR5 `fg.character("square", R=...)` and `fg.make(..., R=...)` at small sizes in 3D.** The byline
  square (R 0.22) and the humble native (R 0.30) are the Square drawn small on the page; his glow and
  eye must scale with R (or the figure must accept a scale) and draw unlit in a `TiltScene`.
- **LR6 `dg.wire_cube(side: float = 1.0, *, offset: tuple[float, float] = (0.6, 0.44), dashed: bool =
  False, color=EDGE) -> m.VGroup`.** A plain wireframe cube in oblique projection, members `.front`,
  `.back`, `.edges` (the four joining edges), so a scene can grow it out of a square and fold it back
  (here, and the hypothetical cube of § 1). `dg.oblique_cube` is the § 19 figure, built of cards.
- **LR7 `dg.solid_glyph(kind: str, *, size: float = 0.35, color=EDGE) -> m.VGroup`.** Small line
  drawings of solids in flat projection: `"cube"`, `"pyramid"`, `"cylinder"`, `"cone"`, `"sphere"` (a
  circle and its equator as an ellipse). For the dedication's "SOLID HUMANITY".
