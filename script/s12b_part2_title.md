# The Part II title page: shot script

For the scene author of `film/s12b.py`. Lines are `film/lines/s12b_part2_title.json` (final,
checked, one part). Everything follows `docs/directors_brief.md`, `docs/bible.md` (with its
Appendix C), and `docs/sound.md`; component, method, and parameter names are the bible's § 11
contract and sound.md § 8. "SP n" cites the *Set pieces* of `book/notes/s12b_part2_title.md`.

## Conventions for this script

- **The page** (p. 59, notes "Figures in the book"): a centered block, "PART II" in italic
  capitals, "OTHER WORLDS" larger, then the two-line epigraph in italics within its quotation
  marks, the first line indented. The verso (p. 60) is blank: two seconds of black (bible § 7.4).
- **One layout with Part I** (SP 3, bible § 7.4): the card is `cards.part_card(2)`, the Part I
  card's layout with one word changed.
- **The clock is the sting's.** sound.md (scene "P2") places the `part_two` phrase 2.0 s into the
  scene and wants "PART II" at 2.0 s into the phrase and the epigraph over its three worlds
  (6 to 12 s); the dark fourth sounds from 12 to 18 s. Below, `T = 2.0` is the sting's start in
  scene time, and every absolute time is `T + …`. The line file's pauses after s12b.001 and
  s12b.002 are nominal; the scene overrides them (`pause=0` plus a `beat`) to land on the clock.
- **The frames** are emblems in diagram space (bible § 0), drawn with `style.polyline`,
  `diagram.segment`, and dots at the px widths given (bible § 1.2), not world figures, which would
  be too small at this size. Their order is the book's ladder of worlds: a point, a line, a plane,
  and a fourth left dark so that the Sphere keeps his surprise (SP 2, bible § 14).
- No breathing on pure black; breathing on from the first card line (bible § 8.2).

---

## Part S12B: the act break (s12b.000 to s12b.002)

| | |
| --- | --- |
| Class | `S12B(FlatScene)`, `section = "s12b_part2_title"`, `background = st.POINT_VOID`, `lift = 0`, `start_width = st.ROOM`, `start_center = (0.0, 0.0)` |
| Setting | The blank verso (black), the Part II card, four small frames; then, as the dark frame swallows the screen, the Square asleep in his bedroom: night falls on him (bible § 14, SP 4) |
| On stage at the start | Nothing. Built but not added: `card = cards.part_card(2)` (members `.part`, `.world`, `.epigraph`, the last with its two verse lines); the four frames; the bedroom set (below) |
| Music | `self.sting("part_two", at=2.0)`; nothing else (sound.md P2). No bed, no effect. |
| Opening | `self.part_open()`: a title page has no section card (bible § 11.11), so the scene opens on black |
| Closing | `self.part_close()` at T + 18.0: fade to black in 1.0 s, ending 1 s after the sting's tail |
| Estimated duration | 21 s (0.35 min; the sting sets the length, the three lines take about 7 s of it) |

**Layout** (ROOM, 8-unit frame, origin at the center).
- The card block centered on x = 0, moved as a whole so that "PART II" sits at y = +2.60,
  "OTHER WORLDS" at y = +1.65, and the epigraph's lines at y = +0.55 and −0.05 (sizes 40, 104, and
  46, bible § 7.2; colors `STONE`, `EDGE`, `EDGE`). Nothing else is above y = −1.2.
- The four frames: `m.Rectangle(width=2.4, height=1.35)` (16:9), `STONE`, 1.5 px, no fill except
  as given, centers (−4.05, −2.35), (−1.35, −2.35), (1.35, −2.35), (4.05, −2.35); 0.3 u apart,
  0.9 u clear of the epigraph. Contents, each inset 0.1 u from its frame:
  1. **A point.** Fill `POINT_VOID`. At the center an `EYE` dot of radius 0.025 u with halos of
     0.06 u (`EYE`, 0.25) and 0.13 u (`EYE`, 0.10): the Monarch of bible § 6.3, enlarged to read.
  2. **A line.** Fill `LINE_VOID`. A horizontal `STONE` line at 0.55 opacity, 1.2 px, across the
     frame at mid-height. On it, left to right, with gaps of 0.06 to 0.10 u: a point, a segment
     0.16 u, a point, a segment 0.20 u, the King's segment 0.30 u (4.5 px), a segment 0.18 u, a
     point, a segment 0.15 u, a point. Segments `EDGE` 3 px, round caps; points `EDGE` dots of
     0.022 u with a 0.05 u halo at 0.15 (bible § 6.1 in small).
  3. **A plane.** Fill `GROUND`. Four small figures as `EDGE` polylines at 2 px: a square of
     circumradius 0.16 u with a `GOLD` 5 px copy behind it at 0.25 (the Square), heading 45°; an
     equilateral triangle, R 0.14; a pentagon, R 0.15; a Woman, a 0.30 u line whose north end is an
     `EYE` dot of 0.02 u. Placed at (−0.55, 0.15), (0.45, 0.30), (0.20, −0.30), (−0.30, −0.25)
     from the frame's center.
  4. **The dark fourth.** Fill `POINT_VOID`; the outline `style.dashed` 6 on, 6 off instead of
     solid. Nothing inside.
- **The bedroom set** (for the end): `house = world.SquareHouse()` at its town place (−558, 38)
  (bible § 3.2, § 3.3); `square = fg.character("square", heading=np.pi / 2)` at
  `house.room("bedroom")`, `set_luster(0.85)`, `set_eye(0.5)`; the study and bedroom doors shut
  (`house.shut("study")`, `house.shut("bedroom")`, `house.shut("study_bedroom")`, applied at
  once); `ground = world.Ground(lift=8.0)` for the screen layer. Shot `BEDROOM`: center
  `house.room("bedroom") + p(-1.2, 0.3)`, width `st.ROOM` (the bedroom, the study, and the roof's
  east slope).

### The blank verso (no line)

**t = 0.0 to 4.0** · black · strip off
- `self.beat(2.0, breathe=False)`: two seconds of black and silence for p. 60 (bible § 7.4).
- `self.sting("part_two", at=2.0)`, then `self.beat(2.0, breathe=False)`: the phrase's theme head
  begins on black; the first line starts at T + 2.0 = 4.0.

### The card

**s12b.000** · card · strip off
- Picture: "PART II" fades up in its place, in `STONE`.
- Cues: none → `m.FadeIn(card.part, shift=0.1 * m.UP, run_time=0.8)` (it spans the line).
- Camera: breathing begins. Sound: the sting (theme head).

**s12b.001** · card · strip off
- Picture: "OTHER WORLDS" fades up below it, large, in `EDGE`: the one word that changed since
  Part I (SP 3).
- Cues: none → `m.FadeIn(card.world, shift=0.1 * m.UP, run_time=0.8)`.
- Timing: `self.line("s12b.001", ..., pause=0)`, then `self.beat(max(0.5, T + 6.0 - self.time))`,
  so the epigraph starts at T + 6.0, where the phrase leaves the theme head for its worlds
  (sound.md § 4.10 `part_two`, step 2).

**s12b.002** · card · strip off
- Picture: the epigraph writes itself line by line; below it, the frames open one by one on the
  phrase's own clock: a point at T + 6.0 (its single tone), a line at T + 8.0 (drone and chant), a
  plane at T + 10.0 (the plucked dyad). The fourth stays unopened until the phrase turns dark.
- Cues: `"“O brave new worlds,"` → `AnimationGroup(FadeIn(card.epigraph[0], run_time=0.8), frames)`;
  `"That have such people in them!”"` → `FadeIn(card.epigraph[1], run_time=0.8)`.
  Here `frames = AnimationGroup(*(Succession(Wait(max(0.0, T + 6.0 + 2.0 * k - t_first)),
  FadeIn(frame_k, run_time=0.8)) for k in (0, 1, 2)))`, where `t_first` is the scene time of the
  line's first word: `self.time` when the line starts plus the first word's start in its cached
  speech, `self.speech(line.text, voice=cast.voice(line.speaker)).words[0].start` (`ManimGX`'s
  `Scene.speech` returns the cached `Speech` without playing it; calling the voice itself would
  synthesize the line again), or `self.predict("s12b.002")` (Library request 1). The group lasts
  past the line's last word, so the play ends at about T + 10.8, which is intended.
- `pause=0`. Sound: the sting's three worlds under the words.

### Night falls (no line)

**T + 10.8 to T + 12.0** · `self.beat(max(0.3, T + 12.0 - self.time), <line-frame slide>, <plane drift>)`
- The second frame's row slides 0.08 u north and back (`there_and_back`, 1.0 s, as one group);
  the four little figures of the third drift 0.06 u each on their own headings. The point is still.

**T + 12.0** · `self.beat(1.2, FadeIn(frame_4, run_time=0.8))`
- The dark fourth opens: its dashed outline only, nothing inside, under the phrase's low tone.

**T + 13.2** · `self.beat(2.2, ...)`
- `AnimationGroup(FadeOut(card, run_time=0.8), FadeOut(frames 1 to 3, run_time=0.8),
  frame_4.animate(run_time=2.2).scale(6.5).move_to(m.ORIGIN))`: the dark frame grows over the
  screen until its dashed outline passes the edges and the screen is black. The world that is
  coming has no picture yet.

**T + 15.4** · in the black, cut: `self.clear_shot()`, `self.shot(BEDROOM_CENTER, st.ROOM)`,
`self.add_to_screen(ground)`; then `self.beat(1.2, FadeIn(ground), FadeIn(house),
FadeIn(square))`
- The Square's study and bedroom from above, every line where bible § 3.2 puts it, the doors shut
  for the night. There is no change of light: Flatland's light is the same by night (bible § 3.4);
  the shut doors, the stillness, and the sleeper's lowered luster say that it is night.

**T + 16.6 to T + 18.0** · `self.beat(1.4, square.eye_to(0.15, run_time=1.2))`
- His eye dims almost to nothing: asleep (posture and state are luster and eye, bible § 2.2).
  Breathing on. S13A opens on this room after its card.

**T + 18.0** · `self.part_close()` (fade to black, 1.0 s; the scene ends at 21.0 s).

---

## Library requests

1. **`FlatMixin.predict(line_id: str, phrase: str | None = None, *, edge: str = "start") -> float`.**
   The scene time at which a phrase of an upcoming line will be spoken (its first word if
   `phrase` is None), computed from the cached speeches (`manimgx.audio.sound.cached`, the voice
   daemon has made them) and the line file's pauses of the lines between the cursor and it,
   assuming they are spoken back to back with their file pauses. It lets an animation start on
   the music's clock rather than on a word (here, the frames at T + 6, 8, 10). Also used in
   § 13 and § 14.
2. **`cards.part_card(2)` members.** Confirm `.part`, `.world`, and `.epigraph` with the epigraph as
   a two-member group (one per verse line, the first indented 1.2 u), so each fades in as read.
3. **Pronunciation: "PART II"** (no request: already done). `flatland/voices.py` reads "PART II" as
   "Part two" and "PART I" as "Part one" (`_SPOKEN`), with `LEXICON["II"] = "two"`; the caption
   keeps "PART II". Listen to the voiced s12b.000 before rendering.
4. **`world.SquareHouse.shut(which)` for interior doors.** `shut` with the door names of bible
   § 3.2's table (`study`, `bedroom`, `study_bedroom`) and an instant form (`run_time=0`), so a set
   can be built with its doors shut (the same need as s21's LR3).
