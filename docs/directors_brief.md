# Flatland: Director's Brief

The decisions every script, scene, and sound in the film follows. The style bible
(`docs/bible.md`) expands them into exact specifications; where the two differ, this brief
wins until it is revised.

## 1. The film

- A complete, unabridged reading of *Flatland: A Romance of Many Dimensions* (Edwin A.
  Abbott, first edition, London: Seeley & Co., 1884), narrated by A Square and animated
  throughout with `ManimGX`.
- Every word of the book is spoken, in order: the title page and its epigraph, the
  dedication, both Part title pages with their epigraphs, all 22 sections, and the
  footnotes. The Contents page is shown, not read.
- Section titles are read aloud: "Section four. Concerning the Women." A footnote is read
  where its anchor falls, after the sentence that carries it, introduced as "A note:", and
  marked on screen by a small dagger in the corner.
- The words are Abbott's. The captions and every on-screen text use American spelling
  (color, honor, gray, center, neighbor), the owner's standing preference; the voice
  sounds the same either way. Nothing is modernized, paraphrased, or cut.
- 1920 × 1080, 30 frames a second, stereo. Running time about 3¾ hours in about 40 scenes
  of 4 to 8 minutes: a prologue, Part I (§ 1 to § 12), the Part II title, Part II (§ 13 to
  § 22), and end credits.

## 2. The idea that drives the look: the dimensions grow

The film's look follows the book's argument. It begins where the reader stands, in Space,
looking down; it teaches the eye to see as a Flatlander; then it rises with the Square into
Space, and falls back.

| Stretch | Dimension shown | Look |
| --- | --- | --- |
| Prologue (title, dedication) | 3D | A single sheet of paper hanging in a dark void, seen in perspective, slowly turning to lie flat under the camera. |
| Part I, § 1 to § 7, § 11, § 12 | 2D, from above | The plane seen from above, the reader's privilege, with the Flatlander's own view, the **sight strip**, shown when the text turns to what a Flatlander sees. Monochrome. |
| § 8 to § 10 | 2D in color | Color floods in with the Painting and the Color Bill, peaks in the Sedition, and drains out at its suppression. The only color in Part I. |
| § 13, § 14 Lineland | 1D | One horizontal line across a black screen. The plane appears only as the Square's own position, above the line, seen by us and invisible to Lineland. |
| § 15 to § 17 the Sphere arrives | 2D, then a hint of 3D | Flatland from above; the Sphere appears as a growing and shrinking circle; the camera tilts only when he lifts the Square. |
| § 18, § 19 Spaceland | full 3D | The first light and shadow in the film: lit solids, depth, color, a moving camera. Flatland below as a lit sheet with its town drawn on it. |
| § 20 Pointland | 0D | Black, and one small bright point. |
| § 21, § 22 home and prison | 2D again | Monochrome Flatland, tighter, darker framing. The last shot rises from the plane into the void, the plane shrinking to a line and the line to a point. |

## 3. Light, ground, and line

- **No light source and no shade in Flatland** (§ 2, § 5). Flat, shadowless rendering:
  every 2D scene is a plain `Scene` or `MovingCameraScene`, never lit.
- **Ground**: a near-black, faintly warm sheet (`#0D0C0B`), with a large, barely visible
  radial lift at the center so the frame reads as a surface, not a void.
- **People are "like shadows, only hard and with luminous edges"** (§ 1): each figure is a
  bright warm-white edge (`#F2E8D5`) over a soft glow (the same color, wide, at low opacity),
  with a very faint fill (the reader sees insides; Flatlanders never do).
- **Inanimate lines are dimmer than people's** (§ 2): houses, walls, trees, and furniture in
  a dim stone gray (`#8A8479`), thinner, with no glow.
- **North is at the top of the frame** in every plan view (§ 2). Rain falls from the north.
  The slight attraction to the south may be shown by drift.
- **The Square, our narrator**, is drawn like every gentleman, but his glow is a faint warm
  gold (`#F3C969`): a reader's aid for finding him in a crowd, kept the same for the whole
  film. No other figure in Part I has a tint, outside § 8 to § 10.
- Diagrams that recreate the book's own figures use its lettering (italic serif capitals at
  the corners) and dashed lines of sight, in the dim stone gray.

## 4. The figures

Sizes follow § 3: a full-grown inhabitant is about eleven inches at his greatest length or
breadth. One film unit is eleven inches in a street scene; close-ups scale everything.

- **Women**: straight lines pointed at both ends, about eleven inches. The front end, eye
  and mouth together, is a lustrous point; the back end fades to near-invisible (§ 4). In
  public a Woman sounds her Peace-cry (a soft hum) and sways her back from side to side as
  the law of her State requires.
- **Soldiers and Workmen**: Isosceles triangles with two sides of eleven inches and a base
  from an eighth to a half of an inch (vertex angles of about 0.65° to 2.6°, § 3), drawn as
  needle-sharp slivers. They move vertex first; their eye is near the base, far from the
  point (§ 5).
- **Tradesmen**: equilateral triangles. **Professional men and gentlemen**: squares and
  pentagons. **Nobility**: hexagons and more sides. **Priests**: circles, polygons of so
  many sides they read as circles (§ 3).
- **Irregulars**: visibly unequal sides and angles, drawn with the same luminous edge, so
  that their irregularity is the only thing that marks them.
- **The eye** of every figure is a small bright point just inside its front angle (for the
  Isosceles, near the base, as above; for a Woman, her front point). A figure faces where
  it moves.
- **Houses**: regular pentagons with the roof on the two northern sides, a small door on the
  east for Women and a large door on the west for Men, no windows (§ 2).

## 5. The sight strip: what a Flatlander sees

The film's signature device. A band across the lower part of the frame shows the
one-dimensional view of one named figure: a line whose brightness varies along its length,
computed by casting rays from that figure's eye across the plane and dimming each hit by the
fog (§ 6). It is shown whenever the text turns to sight: § 1 (all figures appear as
lines), § 5 and § 6 (recognition by sight, the bisected angle, the Hexagon side-on, a
crowd), § 7 (irregular figures), § 13 and § 14 (Lineland's view of points), § 15 to § 17
(the Sphere's cross-section as a line growing and shrinking), § 21, and § 22. It is drawn
by one shared component, live from the plan view above it, so the two always agree.

## 6. Color (§ 8 to § 10)

Saturated jewel tones (vermilion, cobalt, emerald, gold, violet, crimson), each figure
painted side by side in different colors, as Chromatistes and his imitators do; color
spreads through the crowds; the Universal Color Bill would paint the Priests too; at the
Sedition's suppression the color drains out to gray across the whole frame. After § 10
the film is monochrome again until Spaceland.

## 7. Spaceland, Lineland, and Pointland

- **Lineland**: a single horizontal line across the middle of a black frame. Its men are
  short luminous segments, its women points, all confined to the line; the King is the
  longest. Their voices matter: they recognize one another by voice.
- **Spaceland**: lit 3D: a warm key light, a cool fill, soft shadows, mild bloom. The
  Sphere is a softly luminous pearl; Flatland is a lit sheet seen from above, its town drawn
  on it with every interior visible (§ 18). The Cube is built by sweeping a square. The
  Square's longing for a fourth dimension (§ 19) is shown with a rotating tesseract
  projection.
- **Pointland**: pure black with one small bright point; faint rings spread from it when it
  speaks.

## 8. Camera

- Plan views from directly above. Slow drifts and pans; the camera follows the Square
  through the town; zooms move between street scale and close-ups.
- 3D shots start from directly above, so a cut from a 2D scene is seamless, then tilt.
- Never static: no frame stays without motion for more than about eight seconds.

## 9. Staging the satire

The narrator is a Victorian gentleman and his voice is the period's; the film adds no
commentary. The staging lets the absurdity and the injustice show, as Abbott intended: the
Isosceles' "brain" measured in degrees on an official register; Women confined to rooms
too narrow to turn in; the Irregulars' fate stated in the clinical language of the law.
Violence is abstract: lines snap, shapes break into fragments and fade, never gore.

## 10. Typography

- Title cards and on-screen quotations in a book serif. Section cards: "§ 4" small and
  spaced, the title below in italics, between two thin rules, with the Part named above.
- Diagram letters in italic serif capitals, as in the book's figures.
- On-screen text sits on the ground directly, never in boxes, and never covers a figure.

## 11. Sound and music

- **Voices**: `Kokoro`, offline, cast in `flatland/cast.py`. A Square narrates. The Sphere,
  the King of Lineland, the Monarch of Pointland, the Wife, the Grandson, the Chief
  Circle, and the others have their own voices in dialogue.
- **Music**: an original score, synthesized in code (no samples, no licenses): a Flatland
  theme (a plucked, music-box line in a minor key, in three-four), Lineland (a drone and a
  monotone chant), Spaceland (wide chords and rising arpeggios, the first full harmony),
  Pointland (one held tone), the Sedition (bright and rhythmic), and the prison (a sparse
  solo line). Music sits well under the voice, ducks under speech, and rises on title cards
  and in the pauses between paragraphs.
- **Effects**: sparse and soft: the Women's Peace-cry hum, the tap of feeling, rain, a
  low tone when the Sphere speaks from nowhere.

## 12. Rhythm

- A section card of about six seconds opens each section, with a short musical phrase,
  while the narrator reads its title.
- Pauses: about half a second between lines in a paragraph, about 1.2 seconds between
  paragraphs, three seconds at a section's end.
- Every paragraph gets a visual idea of its own: an action, a diagram, a recreated figure
  from the book, or a slow move over the world.

## 13. How the work is organized

- Every spoken line is data: `film/lines/sNN.json` holds each line's id, speaker, and
  verbatim text (American spelling), in order. Scene code refers to lines by id and marks
  the words animations start on; nobody types the words into scene code.
- The shared library `flatland/` holds the style, the figures, the world, the sight strip,
  the title cards, the 3D helpers, the voices, and the music cues. Scenes build from it.
- Scene files are `film/sNN.py`, one per section, with one scene class per part of about
  4 to 8 minutes, rendered and joined in order into the film.
