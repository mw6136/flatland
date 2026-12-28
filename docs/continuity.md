# Flatland: Continuity

A reference of every element that recurs across the film's shot scripts (`script/*.md`) and line
files (`film/lines/*.json`), where each appears, and the fixes made in the film-wide continuity pass
of December 26, 2026. It sits beside `docs/directors_brief.md`, `docs/bible.md` (with its Appendix C
rulings), and `docs/sound.md`, which it does not override; where the scripts disagreed with one
another or with those documents, the scripts were brought into line, and where the documents
disagree with themselves or with the book, the point is listed under "Open questions and errata" at
the end. Library requests are merged in `docs/library_requests.md`; running times are in
`docs/runtime.md`.

## 1. The fixes made in this pass

Each fix names the files changed. The book's words are untouched; `tools/check_lines.py` prints OK
for all 24 line files after the pass.

1. **The card phrase is played by `part_open()` in every section.** The Part I scripts (§ 1 to § 12)
   placed `self.sting("card_flat")` or `self.sting("card_color")` before `self.part_open()`, while
   the Part II scripts let `part_open()` play the card phrase, as bible § 11.11 has it and as
   `flatland/scene.py` is built (it plays the section's phrase from `docs/sound.md` § 2.3). The
   Part I openings now read "`self.part_open()`, which plays the section's card phrase". Changed:
   s01 to s12 (the Music and Opening rows; s06 and s07 shot entries).
2. **One name for the hypothetical figure.** Bible § 1.4's dashed figure was requested under four
   names: `Figure.hypothetical()` (Part I), `fg.ghost(fig)` and `figures.ghost(...)` (§ 13 to § 17),
   `Figure.imagined()` (§ 20 to § 22), and `Linelander.ghost()`. All scripts now call
   `x.hypothetical()`, which returns a new figure and leaves `x` as it was (`fg.make("priest")
   .hypothetical()`, `square.hypothetical()`, `king.hypothetical()`). Changed: s13 to s17, s20 to
   s22 (code, prose, and their requests).
3. **One tablet.** `world.tablet` (s11, s12, s13) and `dg.tablet` (s21, s22) were the same thing
   with different modules and argument names. All scripts use `world.tablet(center, *, length,
   angle, marks, seed, bundle)`; s11's `heading=` became `angle=`. Changed: s11, s13, s21, s22.
4. **One Women's apartment.** s04's `world.strip_room(mouth, heading, ...)` and s12's
   `world.apartment(...)` became one call, `world.apartment(mouth, heading, *, length, depth)`.
   Changed: s04, s12.
5. **One weeping.** s05's `fg.tear(grandfather)` and s21's `Figure.weep()` became
   `grandfather.weep()`. Changed: s05.
6. **One thumbnail of a world.** s22's `dg.vignette(kind, ...)` and s19/s20's `dg.world_thumb(dim)`
   became `dg.world_thumb(kind, *, size, frame, person)`, with `frame=False` for § 22's thumbnails.
   Changed: s22.
7. **One thousands-separator option.** s02's `dg.counter(..., group=True)` and s15's
   `commas=False` became `commas=` (default on, off for years). Changed: s02.
8. **Where the Square wakes in § 21.** The book puts him to sleep "to my chamber" (s20.006) and
   wakes him there; bible § 3.2 makes the chamber the bedroom, and S20 ended there, but S21 opened
   with him asleep in the study (following bible § 6.3) and both scripts flagged the clash. S21 now
   opens on S20B's last frame, the Square asleep in the bedroom, and moves him to the study at
   `S6 = H(1.70, 3.00)` in its cut before s21.004; its first push is centered on the bedroom.
   Changed: s21 (conventions, stage table, s21.001, s21.004), s20 (closing row and note).
9. **The half-hour glass stays in the study, and the fallen tablet no longer lies inside it.** § 15
   sets the glass at `GL = H(0.21, 3.60)` and § 16 leaves it there, empty, but S17, which continues
   the same minute, left it out and put the tablet that "appeared upon the floor" at `TF =
   H(0.35, 3.55)`, inside the glass's outline (x 0.02 to 0.40, y 3.30 to 3.90). The glass now
   stands in S17, S18A (the p. 87 view), S19C's last shot, and S20A, the same night. `TF` moved to
   `H(1.80, 3.60)` (checked numerically: 0.14 u outside the Sphere's full rim at `CN`, 0.25 u from
   the Square at the cupboard, 0.32 u from his pinning pose, 0.12 u and more from his marks in
   § 19 and § 20), and the pickup pose `SQT` to `H(1.446, 3.954)`, heading −45°. Because the glass
   stands against the spine below the cupboard, the cupboard's door swings 60°, not 90°
   (`cupboard.open(angle=60 * DEG)`; a 90° swing would lay it across the glass). Changed: s16 (its
   stale handover note), s17, s18, s19, s20.
10. **The Wife no longer passes through a wall in § 17.** S17 showed her backing out of her strip
    apartment into the Women's passage and turning in it. As the plan is built, the passage's north
    wall runs across the apartment's mouth (s15's request 12), and a Woman 1.0 u long cannot turn in
    the 0.64 u passage; § 15, § 16, and § 21 never show her pass there. S17 now cuts to
    `STUDY_CLOSE` at the paragraph turn after s17.045 (the strip is hidden first), moves her unseen
    to the passage's west mouth in the Hall (`H(3.30, 0.25)`), and reveals her there with a zoom out
    at s17.048a. Changed: s17.
11. **§ 20 is two parts.** Voiced, § 20 runs 9:23, beyond the 8 minutes a part may run (bible § 13.2,
    rule 13); its script had estimated 7.7 min at 164 words a minute. The line file now has `S20A`
    (s20.000 to s20.022: home, the Vacuum, the descent, the Sphere's lesson) and `S20B` (s20.023a to
    s20.049b: the Point's own voice onward), cut at a paragraph boundary where the picture already
    cut. s20.022 takes the 2.0 s pause of a part's end; `bed_point` and the `buzz` ambience are
    carried. Changed: `film/lines/s20.json` (parts, one pause), s20, s19 and s21 (references).
12. **"neighbourhood" is American.** `flatland/text.py` lacked the word, so s13.030, s13.041, and
    s16.053 kept the British spelling, and both scripts deferred the shared change. The word is now in
    `AMERICAN`, the three lines read "neighborhood", and s16's cue phrase matches. Changed:
    `flatland/text.py`, `film/lines/s13.json`, `film/lines/s16.json`, s13, s16. The three lines must
    be voiced again (Section 12).
13. **American spelling in the scripts' own prose.** s22's "Counsellors" became "Counselors" (and
    its `fg.Priest` became `fg.character("counsellors")`, as in § 18 and § 19); s02's and s04's
    "travelling" became "traveling".
14. **The University's halls have one set of keys and one place.** s06 used `halls["east"]` and
    claimed s09 and s10 used full names; they use "N", "E", "S", "W". All three now use the letters,
    with each hall an object with `.center`. s10's North hall stood at (260, 238), 28 u out; the
    library builds the halls 25 u from the court's center, where s05 and s06 put them, so s10's shot
    19 moved 3 u south (hall center (260, 235), door (260, 227.2), the Square at (260, 226.0)).
    Changed: s06, s09, s10.
15. **Smaller corrections.** In § 4 the compass, kept in the screen layer's top right since ¶ 5, now
    fades out in s04.019's pause, before the footnote's dagger takes the same corner at s04.020. S17's tilt is "the first tilt out of the plane since the prologue",
    because the prologue tilts too; S22B's trial spot is confirmed as the Chamber's center `CH`,
    where S18B puts the Sphere's section.
16. **A running-time tool.** `tools/runtime.py` recomputes `docs/runtime.md` from the line files and
    the voice cache.

Checked and found consistent (no change needed): every one of the 2,703 cue phrases quoted in the
scripts occurs in its line's text; every music cue and effect a script names exists in
`docs/sound.md`; every part list covers its section's lines once, in order, and every part but a
section's last ends with a 2.0 s pause; every carried bed is started with `carry=True` on both sides
of its join; the town places agree with bible § 3.3 (Section 3); the colored and lit stretches stay
inside § 8 to § 10 and § 18 to § 19 (Section 10).

## 2. Characters

Each recurring character has its id in `figures.CHARACTERS` (bible § 2.8). The table records how
each is drawn, named, and voiced across the scripts, where the film first shows him or her, and every
section that does. Voices are `flatland/cast.py`'s; only words in quotation marks or in the book's
play-script are voiced, the rest is the narrator's (cast rule).

| Id | Who | Drawn as | Voice | First seen | Sections |
| --- | --- | --- | --- | --- | --- |
| `square` | A Square, the narrator | `Regular(4)`, R 0.50, gold glow, hero z; small on the prologue's pages | `narrator` (his quoted words and *I.* lines too, with `square.speak()` rings where he speaks aloud) | § 0, the byline square of the title page; in Flatland, § 1 shot 1 | every section but § 9; above the Line in § 13, § 14; unlit, lying parallel to the plane in § 18, § 19 |
| `wife` | his Wife | `Woman`, L 1.00 | `wife` (§ 15 only; elsewhere reported, with rings and no voice) | § 12, dimmed in her apartment in the study shot | § 12, § 15, § 16, § 17, § 18 (roving the Hall), § 19's end (her Peace-cry), § 20, § 21 |
| `daughter` | his Daughter | `Woman`, L 0.92 | none | § 12 (the household), unnamed until § 18 | § 12, § 15, § 16, § 17, § 18 (named on the p. 87 plan), § 19's end, § 20, § 21 |
| `son_1` to `son_4` | four Sons | `Regular(5)`, R 0.50, the north-west rooms | none | § 6, "my Father and my Sons" | § 6, § 12, § 15, § 16, § 17, § 18, § 20, § 21 |
| `grandson` | the younger Grandson | `Regular(6)`, R 0.40, luster 1.1, eye 1.2; room `grandson_2` | `grandson` (§ 15, § 21) | § 6, in the street and the p. 32 figure | § 6, § 12, § 15, § 16, § 17, § 18, § 20, § 21; remembered (hypothetical) in § 22 |
| `grandson2` | the elder Grandson | `Regular(6)`, R 0.46; room `grandson_1` | none | § 6 | § 6, § 12, § 15 to § 18, § 20, § 21 |
| `father` | the Square's Father | `Regular(3)` | none | § 5, the family staircase | § 5, § 6, § 12 |
| `grandfather`, `ancestor`, `great_man` | the family calamity | `Isosceles(59.5)` (the tear by `Figure.weep`); `Isosceles(59.5)`; `Regular(10)` | none | § 5 | § 5 |
| `merchant`, `physician` | the two strangers | `Regular(3)`, `Regular(5)` | none | § 6 | § 6 |
| `chief_circle` | the Chief Circle of the day | `Priest`, 10,000 sides | none | § 3, the middle pillar of the Constitution frame | § 3, § 10 (a later Chief Circle's deathbed), § 11, § 12 (the empty seat) |
| `pantocyclus` | Pantocyclus | `Priest`, 10,000 sides, at the Assembly's center (0, 3.0) | `pantocyclus` ("Come death", s10.034b; also the Circles' maxim, s12.001b, see Section 11) | § 10 | § 10, § 12 |
| `chromatistes` | Chromatistes | `Regular(5)` painted vermilion, cobalt, emerald, gold, violet clockwise from the eye | none | § 8 | § 8, § 10 (the same colors, App. C.5) |
| `bill_author` | the Irregular Circle | `Irregular` 24-gon, radius ±6 % | none | § 9 | § 9 |
| `impostor`, `maiden` | the painted Isosceles; the orphan | `Isosceles(4)` in twelve colored strokes; `Woman` | none | § 10 | § 10 |
| `servants`, `page` | Scullion, Footman, Butler; the Page | `Isosceles(8)` × 3 (household keys `scullion`, `footman`, `butler`); `Isosceles(6)`, side 0.70 | none | § 12 (the household) | § 12, § 15, § 16 (at supper), § 17, § 18 (the Page at the cabinet), § 20, § 21 |
| `police_low`, `police_good`, `police_cheap` | policemen | `Isosceles(3)`, `(55)`, `(2.5)`; § 22's cheap guard alternates `Isosceles(2.0)` and `(3.0)` for its readouts | `isosceles` (§ 18's "We have him") | § 3 | § 3, § 7, § 10 (the Convicts), § 18 (two outside the house, six in the Council, four of the guard), § 19, § 20 (two outside), § 22 |
| `neighbor` | the neighbor Hexagon | `Regular(6)`, his house at (−558, 50.5) | none | § 17 | § 17 |
| `king` | the King of Lineland | `Linelander("king")`, 0.587 u at 11 px, at x = 0 | `king` | § 13 | § 13, § 14 |
| `sphere` | the Stranger, the Sphere | in the plane a `Section` (R 0.591, pearl glow); in Space a pearl mesh (R 0.591); in the dream a `Section`; remembered, hypothetical | `sphere`; `sphere_unseen` while he speaks from nowhere (the ground's lift tints pearl, no rings) | § 15, the Voice (s15.034b) and the apparition (s15.036) | § 15 to § 20; remembered in § 21, § 22; his sections re-enacted in § 22 |
| `brother` | the Square's brother, Chief Clerk | `Regular(4)`, R 0.50, no gold | `clerk` (the minutes, § 18) | § 18, at p(0, 7.6) | § 18, § 19 (led away), § 22 (the visits, his cell at x 218) |
| `president` | President of the Council | `Priest`, 4,000 sides, at p(0, 10) heading `SOUTH` | `president` | § 18 | § 18, § 19 (its opening), § 22 |
| `counsellors` | the Council | `Priest` × 11 at radius 10, bearings 90° − 30° k | none | § 18 | § 18, § 19, § 22 |
| `point` | the Monarch of Pointland | `Monarch`, core 0.012 u, the same size on screen at every zoom | `point` | § 20 (S20A) | § 20 |
| `herald` | the herald | never shown: rings from the west street | `herald` | § 21 | § 21 |

Voices without a recurring figure: `critic` (a Spaceland reader, § 3's footnote and § 5; no figure),
`introducer` (§ 5's three formulas, from the panel's introducer), `reformer` (§ 7's plea, three
reformers on screen for its first words), `crowd` (§ 8, § 9, § 10).

## 3. Places

The film uses one town map in one coordinate system (bible § 3.3); every place below agrees with it.

| Place | Where (u) | Sections |
| --- | --- | --- |
| the Square's house, R 6.0 | (−558, 38) | § 12 (the study), § 12b (the bedroom), § 13, § 14 (the morning, built inside Lineland's frame for the hard cut), § 15 to § 17, § 18 (from Space, the p. 87 plan), § 19's end, § 20, § 21, § 22 (S22A) |
| the east street (the Women's doors) | x = −549 | § 1, § 4, § 5, § 8 |
| the west street (the Men's doors) | x = −567 | § 6, § 21 (the voices and the herald, never shown), § 22 (the walk) |
| the cross street | y = 80 | § 1 (the first frame, (−549, 80)), § 12, § 21 |
| the neighbor Hexagon's house, R 4.5 | (−558, 50.5) | § 17; the memory corner `M = p(−551.6, 43.4)` between it and the roof (§ 21, § 22) |
| a Circle's house, R 5 | (−540, 38) | § 17, § 18 (`CIR`), § 22 (the Polygonal gathering) |
| the Theater, R 10 | (−558, 124), "ten doors off" | § 8, § 17 |
| Chromatistes's house, R 6 | (−306, 152) (a new place, s08's request 3) | § 8 |
| the Market Place | (−300, −40) | § 4, § 8, § 9, § 10 |
| the Infant School, R 8 | (−520, 160) | § 5, § 9, § 10. § 6's "Public Elementary School" and Seminary (around (−530, 229)) and its University gate at x = −491 are a schematic set in town coordinates, not map places |
| the University of Wentbridge, R 40 | (260, 210); halls "N", "E", "S", "W" 25 u out (the North hall at (260, 235)) | § 5, § 6, § 9, § 10 |
| the General Assembly Hall, R 60, and the Council Chamber, R 18 | (0, 0) | § 9, § 10, § 18, § 19, § 22 |
| the State Prison, R 36 | (210, −230); cells along the south wall at y −246.04; the Square's cell at x 214, the brother's at x 218 | § 12 (an icon), § 22 |
| the Hospitals | (380, −60), (380, 40) | § 3, § 12 (icons) |
| the Gymnasium and its Cemetery | (420, 140), (470, 140) | § 11 |
| the Prefect's palace, the Speculative Society | (−470, −120) | § 22 (§ 21's Prefect is imagined) |
| the district Asylum | (−700, −220) | § 2 |
| the barracks; the review field | (160, −420); (160, −470) | § 4; § 8 |
| the color manufactory | (520, −300) | § 10 |
| the hills, mines, and caverns | y 700 to 1400 | § 11, § 18 |
| the remote district; the South | (−2200, −1500); y below −3000 (a village at (−600, −3400)) | § 2, § 4; § 4 |
| Lineland | the Line at y = −0.9, the King at x = 0 (a `LineScene`'s own coordinates) | § 13, § 14 |
| Space | § 18's marks (`Q1` 3 u above the study, `SQA`/`SPA`, `SQH`/`SPH`, `SQT`/`SPT`, `FAR`, `VANTAGE`, `SQC`/`SPC` over the Chamber); § 19's stage `O = p(0, 13, 40)` | § 18, § 19 |
| Pointland | `M = p(3015, 0)`, far from the town | § 20 |

### The Square's house

The plan is bible § 3.2's. Marks are in house units, `H(x, y) = p(−558 + x, 38 + y)`.

- **Shared study marks.** The Square `SQ = H(0.60, 2.60)` and the Wife `WF = H(1.70, 2.60)` (§ 15,
  § 16); the Sphere's spot `SP = H(1.45, 3.80)` (§ 15, § 16, § 17); the glass `GL = H(0.21, 3.60)`
  (§ 15 to § 20); `TOUCH = H(0.84, 2.90)`, heading 56°, with the corner at `CONTACT = H(1.12, 3.31)`
  (§ 16's last frame, § 17's first); the far corner `CN = H(1.65, 2.75)` and the fallen tablet
  `TF = H(1.80, 3.60)` (§ 17, and on the floor until § 20's night ends); the study anchor
  `H(1.05, 3.25)` (§ 19's end, § 20); `S6 = H(1.70, 3.00)` (§ 21); `Q = H(1.78, 3.00)` (§ 22).
- **Shared frames.** `STUDY_ROOM`, `H(1.10, 3.60)` at ROOM, and `STUDY_CLOSE`, `H(1.00, 3.20)` at
  CLOSE (§ 15, § 16, § 17; the study's strip shots are `STUDY_ROOM`); the whole house at HOUSE width
  (`F_HOUSE` in § 20 to § 22).
- **The household by moment** (`SquareHouse.household`): `"s15"` (the lesson in the Hall), `"s16"`
  (the night of the visit: § 12, § 15, § 16, § 17), `"s18"` (the p. 87 figure, with two policemen
  outside: § 18, and the policemen in S17), `"s20"` (to build: § 19's end, § 20), and `"s21"` (to
  build: the morning, § 21, § 22). The younger Grandson is always in `grandson_2`, the elder in
  `grandson_1`.
- **Rules every script keeps.** No adult passes an interior door on screen (the doors are 0.80 to
  0.90 u, a Square or Pentagon vertex first 1.0 or 0.95 u), so an adult's change of room is a cut;
  the Wife is never shown passing between her apartment and the Women's passage; the study is "the
  sitting-room" of § 15 to § 17 and the "Study" of § 19 and § 21; the bedroom is § 20's "chamber".
- **The study's props by section.** § 13, two tablets on the floor and the evening's construction;
  § 15, the cupboard shut and locked, the glass turned Northward at s15.025 and run out at s15.051;
  § 16, the glass empty; § 17, the cupboard opened 60° at s17.020, one tablet taken and dropped at
  `TF`; § 18 (the p. 87 view), § 19's end, and § 20, the same; § 21 (the next morning), the cupboard
  shut with both tablets, the glass gone (the Grandson's place `G6` would overlap it), the
  Grandson's and the Square's tablets, and the moveable Square; § 22, the treatise and its pile.

### The Council's hall and the prison

The Chamber is the 12-gon R 18 inside the Hall's 24-gon R 60. The ring of eleven Counselors stands
at radius 10 at bearings 90° − 30° k, the President at its north point p(0, 10), the Chief Clerk
(the brother) just south at p(0, 7.6) with his tablet. § 18 seats them and brings the Sphere's
section in at the center `CH`; six 3° policemen wait at radius 14 between the places, four 55°
guards outside the doors. S18B ends with the brother at p(0, 4.0) between two 55° guards, where S19A
finds him and leads him out by the south door. § 22 reuses the ring with the Clerk's place empty,
the Square at `CH`, the guard of six changed from 55° to 2° and 3° through two gaps in the ring.
The prison is the triangle R 36 at (210, −230), its door in the middle of the south wall; § 22's two
cells are the first two east of it, each a pentagon R 1.8 with a 1.1 u door in its north-east side
(s22's request 16).

## 4. Props

| Prop | Built by | Sections |
| --- | --- | --- |
| tablets (Lines with marks of size and brightness) | `world.tablet` | § 11 (the closed catalog), § 12 (registers, a closed volume), § 13, § 17, § 18 (the cupboard's; the brother's minutes), § 21, § 22 |
| the cupboard and its boxes of coin | `SquareHouse.cupboard` | § 15, § 17, § 18, § 19's end, § 20, § 21 |
| the half-hour glass | `world.HourGlass(GL, size=0.6, top=...)` | § 15, § 16, § 17, § 18, § 19's end, § 20 |
| the year readout | `dg.counter(..., commas=False)` or `dg.readout` | § 13 ("1999" on a line of days, top band), § 15 ("1999" → "2000", top left), § 17 ("2000", top right, since the side view takes the top left), § 18 ("2000", "1000", "0") |
| the Constitution frame | `dg.constitution` | § 3 (first seen), § 11, § 12 (it sags) |
| official texts | `cards.official` | § 4 (The Female Code), § 6 (University of Wentbridge; A Proposed Enactment), § 7 (An Axiom of Policy; Report of the Medical Board), § 12 (Decree of the Chief Circle), § 14 (The Law), § 18 (Resolved by the Grand Council), § 21 (The Resolution of the Council: the same law, in § 21's words), § 22 (Two questions) |
| registers | `cards.register` | § 4, § 5 (Register of Brains), § 22 (The guard in attendance) |
| certificates | `cards.certificate` | § 3 |
| the compass | `world.compass` (screen layer, top right, only while the text turns to directions; never with the footnote dagger, which takes the same corner); Lineland's N–S compass; the p. 87 plate's compass on the sheet; a compass lying in the plane | § 2, § 4 (s04.016 to s04.019); § 13, § 14; § 18; § 19 (no direction in the plane is used) |
| the book's profile eye | `dg.eye_glyph` | § 4, § 6 (pp. 31, 32), § 9 (p. 44), § 13 (p. 61) |
| the magnifier | `dg.magnifier` | § 11, § 12 |
| the side view (the plane edge-on) | `dg.side_view`, `dg.sphere_side`, § 17's `dg.elevation` | § 15, § 16, § 17; § 22's Prometheus |
| cube drawings | `dg.oblique_cube`, `flat_cube`, the requested `wire_cube`, `oblique_sweep`, `recall` | § 0 (dedication), § 16 (the Cube counted), § 19 (figures (1), (2)), § 22 (the Cube he cannot draw or recall) |
| the tesseract | `dg.projected_tesseract` in `EDGE` (2D); `space.tesseract`, `space.hypercube` in `SPACE["tesseract"]` | § 0 (`EDGE`), § 19, § 20 (the Extra-Solids), § 22 (a thumbnail, `EDGE`) |
| dashed clouds | `dg.cloud`, `cards.the_end` | § 22 (s22.009 to s22.011, and the end) |
| the moveable Square | a `st.polyline` | § 21 |

## 5. Motifs and devices

| Motif | Rule | Sections |
| --- | --- | --- |
| the gold glow | the Square alone, all film long (brief § 3) | every section with the Square |
| the pearl glow and the pearl tint | the Sphere's section glows pearl; while he speaks unseen the ground's lift tints pearl | § 15, § 16, § 17; the section again in § 18's Council and § 20's dream |
| speech rings | two rings from a speaker's eye (`speak()`); the Point's rings, Linelanders' voice dashes; in Space the pearl swells 2 % instead (a mesh has no eye); reported speech may give rings without a voice | every section with speech |
| the hypothetical figure | `STONE` dashed, no glow, no fill (bible § 1.4), `x.hypothetical()`; dashed houses, glyphs, and cubes in the same style | § 1 to § 22 (dashed things in § 1, § 2; dashed figures from § 3) |
| the sight strip | Section 8 | most sections |
| on-screen quotations | key quotes only, at most three a section, fading out 1 s after the line (`FlatMixin.quote`) | every section but § 3, § 7, and the title pages |
| readouts and counters | numbers only, roman 42, never re-typeset in a tween | throughout ("measure everything", bible § 10) |
| the footnote dagger | top right, while a footnote line is read | § 3, § 4, § 15 |
| the courtesy device | the courtesy number in a dashed ring beside the true count | § 11 |
| the Line | one line drawing itself from the center: § 13's dream entry; § 15's opening ("From dreams I proceed to facts"); § 22's end, the plane edge-on into a line and the line into a point | § 13, § 15, § 22 |
| the ladder of worlds | small framed emblems of a point, a line, a plane (and a dark fourth) | § 12b, § 19 (the frieze), § 20 (the column above the Point), § 22 (the Speculative Society, the three lands) |
| "Upward, not Northward" | shown as a quotation in § 20 (twice, the charm) and § 22 (s22.050b); spoken but not shown in § 21 | § 20, § 22 |

## 6. Music and effects, part by part

The cue sheet is `docs/sound.md` § 3.3, keyed to line ids; the scripts follow it, with the cues kept
on their words where ids were split (sound.md § 8.5, rule 2). Every section card's phrase is played
by `part_open()`. "Carried" beds continue across a part join (`carry=True` on both sides).

| Part | Music and effects, in order |
| --- | --- |
| S00 | `titles` (theme enters at 22.0 s on s00.000), `st_title`, `bed_rise` (s00.014), `fold_up` (s00.019), `fold_down` (s00.022), gains, `bed_plane` (the Contents), `part_one` (s00.038), stop |
| S01 | `card_flat`, `bed_plane` (s01.004), `st_higher` ("higher views") |
| S02 | `card_flat`, `bed_plane`, `rain` (s02.005 to s02.008), `rain_far` (s02.009b to s02.010b), `st_higher` (s02.016), `bed_home` (s02.018), `tap` (s02.021c) |
| S03A, S03B | `card_flat`, `bed_plane`, `bed_iso` (s03.013); not carried: `bed_home` (s03.021), `stamp`, `door_soft`, `bed_circles` (s03.030), `snap`, silence before s03.039 |
| S04A, S04B | `card_flat`, `bed_women` (carried), `peacecry` (s04.021), `tick` × 4 (s04.035); `peacecry` (s04.059 to s04.061), gain −4 from s04.064 |
| S05A, S05B | `card_flat`, `st_higher`, `bed_plane` (carried), `tap` × 6; `snap`, `door_soft`, `bed_iso` (s05.049), `page` × 2, silence before s05.059, `bed_plane` (s05.060) |
| S06A, S06B | `card_flat`, `bed_plane` and `fog` (both carried); `murmur` (s06.030 to s06.038), `bed_irreg` (s06.049), silence before s06.056a |
| S07A, S07B | `card_flat`, `bed_irreg` (carried), `door`, `snap` × 2; gain −6 for the plea, silence before s07.046a, cut to black |
| S08 | `card_color`, `bed_plane`, `st_color` and `bed_color` ("simpler colors"), `review` (placed by its cadence on "pencil"), gain −6 (s08.037) |
| S09A, S09B | `card_color`, `bed_color`, `bed_sedition` (carried); `bed_color` (s09.019), `bed_circles` (s09.034) |
| S10A, S10B | `card_color`, `bed_sedition`, `bed_iso`, silence (s10.010 to s10.014), `bed_circles`, `bed_council` with `crowd`, `clamor`, `applause` (both carried); `st_death` ("death"), `carnage`, `clamor`, `shatter`, `bed_council`, `drain` → `bed_gray` (s10.051), `st_hue` (s10.053b) |
| S11 | `card_flat`, `st_higher`, `bed_circles`, `latch` × 6, silence (s11.028, s11.029), `bed_home` (s11.033), stop |
| S12A, S12C | `card_flat`, `bed_circles`, `bed_home` (s12.016a), `bed_circles` (carried); `bed_women` (s12.024), silence before s12.057 |
| S12B | 2 s of black, `part_two` at 2.0 s |
| S13A, S13B | `card_line`, `bed_home`, `st_dream` (s13.005), `bed_line` (carried), `chirps` with every motion; `chorus` (hit on "sends forth"), `chirrup`, `courtship` (hit on "exact harmony") |
| S14A, S14B | `card_line`, `bed_line` (carried), `chirrup`, `chirps` +6 (s14.032, s14.033); `fold_up` (s14.076), `warcry` (s14.099), the hard cut: silence and `bell` on "breakfast-bell" |
| S15A, S15B | `card_stranger`, `rain_far` and `bed_home` (both carried), `st_higher`; `glass_turn`, `sand`, sudden silence ("fool"), `presence`, `unseen` (s15.034), `arrive` and `bed_presence` ("a Figure"), `feel`, `st_millennium` ("fallen") |
| S16A, S16B, S16C | `card_stranger`, `glide`, `bed_presence` (carried through all three), `feel`, `st_higher`; `st_higher`, `depart` (or `sfx.section`), `unseen` (s16.073b to s16.075), `arrive`; `ping2`, `ping4`, `ping8`, `ping6`, the hard cut on "perish", `whoosh` |
| S17 | `card_stranger`, `tap`, `depart`, `bed_presence` (s17.004), `arrive` on "descend" and `depart` on "ascend" (Section 11), `arrive` and `tap` (the tablet), `pain`, `unseen` 2 s, `murmur`, `glide` × 2, `pulse1` to `pulse3`, `lift`, silence on "done" |
| S18A, S18B | `card_space`, `swirl`, `newworld` (hit on "behold") → `bed_space` (carried), `lift`; `bed_council` (s18.055a), `murmur`, `arrive`, `scuffle`, `depart`, `st_sentence` |
| S19A, S19B, S19C | `card_space`, `door_soft`, `bed_space` (carried), `lift`, `tap` × 6, `st_paradise`; `bed_rise` (s19.058, carried), `ping2`, `ping4`, `ping8`, `ping16`; `bed_rise2` (s19.094), `fall`, `crash`, `boom`, silence ("Then a darkness"), `thunder`, the approaching Peace-cry |
| S20A, S20B | `card_point`, `bed_home`, stop (s20.010), silence (s20.011 to s20.013), `buzz` and `bed_point` (both carried); `point_flare` (s20.028a, s20.037), stops (s20.046), `bed_rise` (s20.047) |
| S21 | `card_late`, `bed_home`, `murmur`, `herald` and stop (s21.006), `bed_home` again, `lock`, `herald` and stop (s21.030b), silence (s21.032 to s21.039), `glide` × 3, `lock` and `door_soft`, silence |
| S22A, S22B | `card_late`, `bed_cloud`, `st_lost`, `murmur`, stop at s22.025 (not carried); `door`, `bed_council`, silence before s22.036, `st_sentence`, `door`, `bed_prison` (s22.040), gains, `finale` (s22.053) |
| Credits | `credits` (180 s) |

## 7. Voices by section

| Section | Voices besides the narrator |
| --- | --- |
| § 3 | `critic` (2) |
| § 5 | `introducer` (3), `critic` (3) |
| § 7 | `reformer` (6) |
| § 8, § 9 | `crowd` (1 each) |
| § 10 | `pantocyclus` (1), `crowd` (1) |
| § 12 | `pantocyclus` (1) |
| § 13, § 14 | `king` (40, 50) |
| § 15 | `wife` (12), `grandson` (4), `sphere_unseen` (1), `sphere` (3) |
| § 16 | `sphere` (75), `sphere_unseen` (2) |
| § 17 | `sphere_unseen` (14), `sphere` (21) |
| § 18 | `sphere` (29), `clerk` (4), `isosceles` (2), `president` (5) |
| § 19 | `sphere` (31) |
| § 20 | `sphere` (19), `point` (12) |
| § 21 | `herald` (1), `grandson` (6) |
| § 0 to § 2, § 4, § 6, § 11, § 12b, § 22 | narrator only |

## 8. The sight strip

The strip is one shared component, live from the plan above it (brief § 5); its label always names
one viewer in the possessive (bible § 4.1).

| Section | Where and whose |
| --- | --- |
| § 1 | its first appearance, s01.025 to s01.029, "the Square's view", `FOG_STREET` |
| § 2, § 3, § 11 | off |
| § 4 | the needle ("your view, at the level of the table", `FOG_CLEAR`); a Woman's three aspects; the collisions ("the Tradesman's view"); "the Master's view" |
| § 5 | s05.005 (alone behind a blind); the critic's split frame |
| § 6 | the showcase: dry against foggy, the p. 31 and p. 32 figures (`FOG_DENSE`, the brightness curve), the blind test, the ball-room strip alone; "a Tradesman's", "a Serf's", "the Pentagon's", and "your" views |
| § 7 | the line-up, the lunch seen only in the strip, the shop |
| § 8 to § 10 | colored: § 8 (gray first, two strips at s08.011, the theater, the review), § 9 (the Workman, the demonstration with two strips, the infant), § 10 (the maiden's view of the impostor, a Soldier's view of the invisible charge) |
| § 12 | once, s12.034, "the Circle's view" |
| § 13, § 14 | `LineSight`, "the King's view" (and "a Man's view") |
| § 15 | "the Grandson's view" (the lesson), "the Square's view" (the apparition) |
| § 16 | "the Square's view", `FOG_STANDARD` turning to `FOG_CLEAR` at "the absence of Fog" |
| § 17 | three spans, `FOG_CLEAR`, "the Square's view" |
| § 18 | once, as a still image (no updater) at the opening |
| § 19 | "an untaught Flatlander's view" (s19.015d to s19.016), "the Square's view" back in the study (s19.112b) |
| § 20 | the Square's view in the Vacuum (s20.013 to s20.014b), the Point one pip that never grows |
| § 21 | "the Grandson's view" twice (the tablets, the moveable Square) |
| § 22 | four: the Square's tablet, the street, a guard's view at the trial, the brother's view in the cell |

## 9. Transitions

| From | To | How |
| --- | --- | --- |
| S00 | S01 | the Part I page lies flat and becomes the ground; no fade; § 1's card fades in over the same ground |
| a section's last part | the next section | fade to black (1.0 s), the next card |
| S07B | S08 | a hard cut to black at the end of s07.046b's speech; the pause in black |
| S10B | S11 | the manufactory, gray, to black; § 11 opens gray |
| S12C | S12B | black; 2 s of black (the blank verso), the Part II card, the dark fourth frame swallowing the screen, the Square asleep in his bedroom; black |
| S12B | S13A | § 13 opens on the same bedroom; the room goes dark and one line draws itself |
| S14B | S15A | the hard cut on "breakfast-bell" to the bedroom in the morning; black; § 15 opens on one line that opens into the house |
| S16C | S17 | cut on impact to the bare ground; black; S17 fades in on § 16's last frame (`TOUCH`, `CONTACT`, `SP`) |
| S17 | S18A | the first tilt out of the plane since the prologue, the rise, a cut to black; § 18's card on the night-blue void, then black |
| S18B | S19A | the vantage over the Council; black; § 19 opens on the Chamber from directly above |
| S19C | S20A | flat again in the study (`land`), the Wife approaching; black; § 20 opens on both where § 19 left them |
| S20A | S20B | the push toward the Point; to the black ground; S20B opens on the Point at POINT width (beds carried) |
| S20B | S21 | the faint house, the Square asleep in the bedroom; black; § 21 opens on the same frame (fix 8) |
| S22B | Credits | the tailpiece among dissolving clouds, black |
| any part A | its part B or C | the last line's 2.0 s pause, 0.6 s to the bare ground; the next part 0.6 s from the ground into its world and at least 1.0 s of picture before its first line (1.2 s in S13B, S14B; 1.8 s elsewhere); in 3D through the pinned cover |

## 10. The growth through the dimensions

Brief § 2's progression holds in every script.

| Stretch | Base class | Ground and light | Color | Camera |
| --- | --- | --- | --- | --- |
| Prologue | `PrologueScene` (3D, unlit) | a sheet in a pure black void, becoming the ground | `EDGE` and `STONE` only (the tesseract too) | the sheet turns to lie flat; the descent |
| § 1 to § 7, § 11, § 12 | `FlatScene` | `GROUND`, lift 8, no light or shade | monochrome | plan views; § 11's zoom stops short, no tilt |
| § 8 to § 10 | `FlatScene` | as above | color floods in (s08.008a), the drain at s10.051, one cobalt edge at s10.053b | plan views |
| Part II title | `FlatScene` on `POINT_VOID` | none | emblems; the Square's gold | still |
| § 13, § 14 | `LineScene` | `LINE_VOID`; the house on a `GROUND` rectangle at the entry and the exit | monochrome, the Square's gold above the Line | along the Line |
| § 15, § 16 | `FlatScene` | standard; the lift tints pearl for the unseen Sphere | the pearl glow | flat; the third dimension only in side views and oblique drawings |
| § 17 | `TiltScene` | standard | the pearl glow | flat until "thrice" |
| § 18, § 19 | `SpaceScene` | `SPACE_VOID`, the lit sheet (the rig), shadows until s19.005 | Spaceland's palette, the tesseract's color | tilts, orbits; § 19 ends flat at phi 0 |
| § 20 | `FlatScene` (S20A, S20B) | standard, faded to `POINT_VOID` for the dream and back | the Extra-Solids in the tesseract's color | flat |
| § 21 | `FlatScene` | lift 3, tighter and darker | monochrome | flat and still for the moveable Square |
| § 22 | `FlatScene` (S22A), `TiltScene` (S22B) | lift 3; black under the rising sheet | monochrome | flat until s22.053, then the rise into the void |

## 11. Open questions and errata

For the director and the owners of the documents named; the scripts already follow the choice given.

1. **Bible § 6.3** says "§ 21 wakes in the study"; the book and bible § 3.2 put him in his chamber.
   The scripts follow the book (fix 8). Suggested wording: "§ 21 wakes in his chamber, the bedroom".
2. **Bible § 14, § 20** describes "`S20A`, a `FlatScene`, and `S20B`, a `PointScene`" and "the
   voices are `point` and `wife`". § 20 is now `S20A` and `S20B`, both `FlatScene`s cut at
   s20.022 / s20.023a (fix 11), and the Wife has no quoted words in § 20, so the voices are `point`
   and `sphere`.
3. **Bible § 2.8's "Appears" column** is older than the scripts; Section 2 above gives where each
   character actually appears (the household is first seen in § 12, the Sons and Grandsons in § 6).
4. **Bible § 7.6** gives the credits crawl "about 90 s"; `docs/sound.md`'s `credits` feature is
   180 s and the scene 182.5 s. Sound is authoritative (App. C.1): time the crawl to the cue.
5. **Bible § 3.2's plan.** The Women's passage's north wall closes the Wife's apartment's mouth, and
   the interior doors are narrower than an adult moving vertex first (s15 requests 11, 12; s16 17;
   s21 LR12). Every script now works round both (Section 3); a widened door or a gap in the passage
   wall would let later scenes show these moves (docs/library_requests.md).
6. **`docs/sound.md` § 3.1 and § 3.3** name parts the line files no longer use: its "S12B, § 12,
   part 2" is the film's `S12C` and its "P2" is `S12B`; § 3, § 7, § 15, and § 20 are now two parts
   each; § 6's join moved to s06.027c / s06.028, § 19's to s19.074 / s19.075a, and § 18's is
   s18.050 / s18.053. The cues are keyed to line ids and hold.
7. **`docs/sound.md` S17** puts `depart` on "descend" (s17.016) and `arrive` on "ascend" (it says
   s17.018; the word is in s17.019), against its own § 6.2, where `arrive` is the section appearing
   and `depart` its vanishing. The Sphere's section appears in the cupboard on "descend" and leaves on
   "ascend", so S17 places `arrive`, then `depart`. Please confirm.
8. **The unseen Sphere's voice in § 17.** § 15 and § 16 lay the `unseen` low tone under his voice
   from nowhere; the S17 cue sheet gives it only 2 s at the laugh, so his fourteen unseen lines in
   § 17 sound different from § 15's. `unseen` at depth 0 under s17.006 to s17.016 and s17.031 to
   s17.035 would match; the script adds nothing beyond the cue sheet.
9. **`pantocyclus` for the Circles' maxim.** s12.001b, "Attend to your Configuration.", is spoken in
   § 12's present-day street by an anonymous Circle with Pantocyclus's voice, two lines before
   Pantocyclus (long dead, the queller of § 10's revolt) is named. Either keep it as the voice of his
   doctrine, or give the line the `president` voice (another Circle).
10. **The `counsellors` id** in `figures.CHARACTERS` and bible § 2.8 is British in an identifier
    (bible § 0 asks for American everywhere); `counselors`, with the old key kept as an alias,
    would agree with the line files' "Counselors".
11. **3D zooms as built.** `flatland/scene.py` scales the frame in 3D, as in 2D, instead of animating
    the zoom tracker (its docstring gives the reason). The § 18 and § 19 scripts write "width w at C"
    as the zoom tracker at 40 / w; read it as the visible width w, which the built `zoom(width)`
    gives.
12. **The book's own fog.** § 15 recognizes the Stranger's extremities passing "into dimness too
    rapidly", which takes fog, and § 16 then speaks of "the absence of Fog" in the same room; the
    scripts follow each section (§ 16's strip turns from `FOG_STANDARD` to `FOG_CLEAR` on its words).

## 12. Operations

- **The voice daemon** started at 20:33 on December 25 (`tools/voice_daemon.py --until-done`, still
  running at this pass) holds the `flatland/voices.py`, `flatland/text.py`, and `tools/check_lines.py`
  it loaded then. So: the lines the scripts list as read with old rules must be voiced again (§ 0:
  s00.011, s00.014, s00.026, s00.038, and s02.019a; § 4 and § 5: eleven lines listed in
  `script/s04.md` request 22; § 8 to § 10: twenty-two lines listed in `script/s08.md`); § 3 is
  skipped by its old check; and since this pass americanized "neighborhood", the old check now also
  skips § 13 and § 16, whose three changed lines (s13.030, s13.041, s16.053) need voicing. Restart
  the daemon, then delete the stale clips (`tools/clean_voice.py` names them) so that they are
  spoken again with the current rules.
- `python tools/runtime.py` recomputes the running time when more lines are voiced.
