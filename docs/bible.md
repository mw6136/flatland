# Flatland: Style Bible and Library Contract

The film's exact look, its world, its devices, and the API of the shared library `flatland/`.
It expands `docs/directors_brief.md`; where the two differ, the brief wins until it is revised.
Every rule about Flatland's look cites the book's section (§ n). "Brief § n" is the director's
brief; "bible § n" is this document. Where the brief left a choice, the choice is made here with
its reason in one line.

Everything marked *measured* was checked by a test render on this machine with `ManimGX 0.1.1`
(Appendix A lists the tests). Script writers read bible § 1 to § 10 and § 14; library builders
read § 1 to § 4, § 11, and § 13; scene authors read § 8, § 9, and § 11 to § 13.

## 0. Conventions

- **Units.** One film unit (u) is eleven inches, a full-grown Flatlander's greatest length (§ 3,
  brief § 4). World coordinates never rescale; a close-up is a camera zoom, not a bigger world.
  Recreations of the book's figures live in *diagram space*, at whatever scale fills the frame.
- **Axes.** x east, y north, so North is the top of every plan view (§ 2, brief § 3). z exists only
  in 3D shots, pointing up out of the plane.
- **Angles.** Radians in code; degrees and minutes on screen, written `59° 30′`.
- **Pixels.** "px" always means pixels of the 1920 × 1080 master. A 2D stroke width is in scene
  units (*measured*, zooming the camera 2x doubles it on screen), so the library converts:
  `stroke_width = px × frame_height / 10.8`.
- **Heading.** A figure's heading is the direction from its center to its front, namely the eye vertex,
  a Woman's front end, an Isosceles' apex. A figure faces where it moves (brief § 4).
- **Shots and frame widths.** A shot is named by its frame width in units (bible § 8), namely
  CITY 1200, TOWN 160, STREET 30, HOUSE 22, ROOM 14.222 (the default frame), CLOSE 4.8,
  DETAIL 1.6; LINE 6.4 in Lineland; POINT 4.0 in Pointland.
- **Spelling.** American in every on-screen word, label, comment, and identifier (brief § 1).

## 1. The look

### 1.1 Palette

| Name (constant in `style`) | Hex | Use |
| --- | --- | --- |
| `GROUND` | `#0D0C0B` | the plane, every Flatland shot (brief § 3) |
| `LIFT` | `#151311` | the center of the ground's faint radial lift: § 1.5's formula gives (21, 19, 17) (the first table said `#15130F`; the formula, which the ground draws, wins) |
| `EDGE` | `#F2E8D5` | people's edges and glow; titles (brief § 3) |
| `EYE` | `#FFFFFF` | eye marks; a Woman's lustrous front point |
| `STONE` | `#8A8479` | inanimate lines (§ 2), diagrams, sight lines, labels, rules (brief § 3) |
| `GOLD` | `#F3C969` | the Square's glow, the whole film (brief § 3) |
| `PEARL` | `#C9D8E8` | the Sphere's glow while he is a section in the plane (Part II only) |
| `FOG` | `#8A8479` | the fog wash in plan views, opacity 0.06 to 0.12 (§ 6) |
| `LINE_VOID` | `#050404` | Lineland's background: blacker than the ground, a dream (brief § 7) |
| `POINT_VOID` | `#000000` | Pointland (brief § 7) |
| `SPACE_VOID` | `#06080D` | Spaceland's background: a night blue, so the warm sheet stands out |

The color interlude (§ 8 to § 10) has its own palette, all saturated enough to read on `GROUND`
(*measured*).

| Set | Name | Hex | Source |
| --- | --- | --- | --- |
| `JEWELS` | vermilion | `#E34234` | brief § 6 |
| | cobalt | `#3A6FD8` | brief § 6 (cobalt itself, `#0047AB`, vanishes on the ground) |
| | emerald | `#2EAF6F` | brief § 6 |
| | gold | `#E0A526` | brief § 6; deeper than `GOLD`, so it is never taken for the Square |
| | violet | `#8A55D6` | brief § 6 |
| | crimson | `#C41E4A` | brief § 6 |
| `ABBOTT` | orange | `#F08A24` | § 8, the Isosceles' sides |
| | purple | `#8E44AD` | § 8, the Isosceles' sides |
| | somber black | `#2E2924` | § 8, the Isosceles' base: barely visible on the ground, on purpose |
| | red, white, blue | `#D7263D`, `#F4F1EA`, `#2F5DBE` | § 8, the Equilateral militia |
| | mauve, ultramarine, gamboge, burnt umber | `#C38FD6`, `#3F48CC`, `#E4A112`, `#8A3324` | § 8, the Square artillery |
| | vermilion (guns) | `#E34234` | § 8 |
| `BILL` | red, green | `#D7263D`, `#2E9E4F` | § 9, the Universal Color Bill |

Spaceland (§ 18, § 19) is the only lit world.

| Name (`style.SPACE[...]`) | Hex | Use |
| --- | --- | --- |
| `key` | `#FFE2B8` | warm key light (brief § 7) |
| `fill` | `#9DB8FF` | cool fill light (brief § 7) |
| `ambient` | `#3A4256` | ambient light |
| `pearl` | `#ECE6DC` | the Sphere's body (brief § 7) |
| `card` | `#E8DCC4` | the square cards the Cube is built of (§ 19) |
| `tesseract` | `#9FE3F0` | the four-dimensional figures, a color found nowhere else (§ 19, § 20) |
| `ceramic` | `#D9CBB3`, `#C9D6D9`, `#D8C4C4`, `#C8D3BE` | the parade of solids (§ 19) |

### 1.2 Stroke widths

All widths are px on the master; the library turns them into stroke widths for the current shot
(bible § 11, `style.Shot.sw`). Columns are scale levels (bible § 8).

| Element | STREET, HOUSE, ROOM | CLOSE | DETAIL | TOWN | CITY |
| --- | --- | --- | --- | --- | --- |
| people's edge (regular figures, Priests) | 3.0 | 3.5 | 4.0 | 1.6 | 1.0 |
| Isosceles edge | 2.2 | 2.6 | 3.0 | 1.4 | 1.0 |
| a Woman's line | 3.0 | 3.5 | 4.0 | 1.6 | 1.0 |
| outer walls of buildings | 2.0 | 2.4 | 2.8 | 1.2 | 0.8 |
| roof sides (the two northern sides) | 3.5 | 4.0 | 4.5 | 1.8 | 1.0 |
| interior partitions, door jambs | 1.5 | 1.8 | 2.0 | 1.0 | — |
| trees: trunk, branches | 2.0, 1.5 | 2.4, 1.8 | — | 1.2, 0.8 | 0.8, — |
| diagram lines, sight lines (dashed 6 px on, 6 px off) | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 |
| rules on cards | 1.5 | | | | |
| rain streaks | 1.2 | | | | |
| Linelanders (LINE width): men, the King | 8, 11 | | | | |

Inanimate lines are thinner than people's and have no glow, because "the lines of inanimate
objects (such as houses) [are] dimmer than the lines of Men and Women" (§ 2).

### 1.3 The luminous edge

People are "like shadows—only hard and with luminous edges" (§ 1). There is no 2D bloom in
`ManimGX`, so the glow is built from copies of the body's path, stroked wider and fainter, drawn
behind the edge. The layer opacities were solved from a Gaussian falloff (peak 0.35, σ = 7 px)
so that the steps between layers do not show (*measured*, a flat three-layer glow reads as a hard
gray band; this one reads as light).

| Layer (outermost first) | Width px | Opacity |
| --- | --- | --- |
| glow 1 | 21 | 0.050 |
| glow 2 | 15 | 0.080 |
| glow 3 | 11 | 0.085 |
| glow 4 | 8 | 0.080 |
| glow 5 | 5 | 0.080 |
| edge | 3 | 1.000 |

- Glow layers and the edge use round joints, so corners glow evenly. The Isosceles edge uses
  miter joints so the apex stays needle-sharp. *As built*: `ManimGX` bevels every stroke of an
  Isosceles under about 11.5° at the apex (its miter limit is five stroke widths), not only the
  outermost glow; this blunts the apex by about half a stroke width, which is harmless.
- *As built, approved* (docs/rulings.md 30): an Isosceles' glow copies inherit its edge's miter
  joints (round glow copies changed the approved soldier and servant visibly). Between about 12°
  and 45° the outer glow bands draw a faint spike 2 to 3 band widths past the apex.
- *As built* (Appendix C ruling 2): the five bands and the edge are carried by three leaves (the
  body's background stroke carries the innermost band; two aura copies carry two bands each, a
  background stroke outside and a stroke inside). They draw in the six-copy order and match the
  six-copy version within one level in 255 (`review/lib_glow_ab.png`).
- **Variants.** `gold` (the Square) keeps the widths, with opacities × 1.4; `pearl` (the Sphere's
  section) has widths × 1.25 and opacities × 1.2; `lite` (background figures in shots with
  updaters, bible § 13) has two layers, 14 px at 0.06 and 6 px at 0.12; `iso` has widths × 0.7.
  Scale levels multiply the widths by 1.2 at CLOSE, 1.5 at DETAIL, and 0.5 at TOWN (with `lite`);
  CITY has no glow.
- **The eye.** A core dot of radius 0.035 u in `EYE`, over a halo dot of radius 0.07 u in `EYE` at
  opacity 0.14. Eyes are hidden at TOWN and CITY. *As built*: one dot, its fill the core and its
  stroke the halo (a Woman's second halo is its background stroke); an Isosceles' core shrinks to
  0.4 of its base below 8° (0.015 to 0.035 u), so it stays inside a needle's base.
- **No core line.** A white core over the edge was tested and dropped, because it turns the warm edge
  white, and the brief names one edge color.

### 1.4 Fills and opacities

| What | Fill | Why |
| --- | --- | --- |
| people's interiors | `EDGE` at 0.05 | the reader sees insides; Flatlanders never do (brief § 3) |
| houses and buildings | none | a fill would close the door gaps (each path's fill closes it) |
| the fog wash | `FOG` at 0.06 to 0.12 | § 6, only when the text turns to fog |
| a background figure (`dim`) | edge opacity 0.7, glow × 0.5 | keeps the hero legible in crowds |
| a hypothetical figure (§ 7 "if sides were unequal", the Square's boasts in § 14) | none; `STONE` dashed edge, no glow | imagined, not present: every imagined, feared, or counterfactual figure is `x.hypothetical()` (docs/rulings.md 17) |
| colored sides (§ 8 to § 10) | `EDGE` at 0.05; each side's glow in its own color | |
| the Woman's line | per-stop opacity along the line (bible § 2.3) | |

### 1.5 The ground and its lift

- Every Flatland shot's background is `GROUND`.
- The lift is one `ImageMobject` of 960 × 540 px, exactly the size of the frame, carried in the
  screen layer (bible § 11) so it stays put on screen at z = −100. Each pixel is
  `GROUND + Δ · exp(−r² / (2σ²)) · (1.00, 0.92, 0.78)` in 0 to 255 sRGB levels, with Δ = 8 at the
  center (`LIFT`), σ = 0.42 frame widths, r measured in frame widths from the center, plus a
  static ±0.5-level dither (seed 1884). It is barely visible, as the brief asks, and shows no
  banding after encoding at CRF 16 (*measured*).
- In § 21 and § 22, Δ = 3, the "tighter, darker framing" of brief § 2.
- `Ground.tint(PEARL, 1.0)` shifts the lift's color toward pearl while the unseen Sphere speaks
  (§ 15 to § 17), a cue the Flatlanders cannot see.
- Lineland and Pointland have no lift. Spaceland's background is `SPACE_VOID`.

### 1.6 Z-order

| z | Layer |
| --- | --- |
| −100 | the ground lift (screen layer) |
| −30 | map regions, hill outlines, cemetery rows |
| −20 | inanimate lines: houses, walls, furniture, trees |
| −15 | rain |
| −10 | under-diagrams: sight cones, paths, measuring guides |
| 0 | figures (glow, body, eye, in that family order) |
| 2 | the shot's hero (the Square by default) |
| 5 | over-diagrams: sight lines, letters, readouts, rings |
| 8 | the fog wash |
| 20 to 23 | screen layer: strip backing 20, strip 21, ticks and labels 22, dagger 23 |
| 30 | cards |

## 2. The figures

### 2.1 Geometry by class

| Class (§ 3) | Drawn as | Geometry in units | Angle | Grounding |
| --- | --- | --- | --- | --- |
| Women | a straight line pointed at both ends | length 1.00 (11 in); girl 0.75; a tall Woman up to 1.09; newborn 0.09 | — | § 3, § 7 ("about an inch" at birth, "a foot" tall) |
| Soldiers and lowest Workmen | Isosceles triangle | two sides 1.00; base = 2 sin(θ/2) | θ = 2.6° (base ½ in = 0.0455 u); the "most degraded" 0.65° (⅛ in = 0.0114 u) | § 3 |
| Middle class, Tradesmen | equilateral triangle | circumradius R = 0.50 (side 0.866) | 60° | § 3 |
| Professional men, gentlemen | square, pentagon | R = 0.50 (sides 0.707, 0.588) | 90°, 108° | § 3 |
| Nobility | hexagon and up, "Polygonal" | R = 0.50 | 120° and up | § 3 |
| Priests | circle | R = 0.52 (perimeter three feet) | — | § 11 |
| the Sphere | in Space a sphere; in the plane his section | R = 0.591 (13 in across); section r = √(R² − h²) | — | § 16 |
| Linelanders | segments on one line; women points | the King 0.587 (6·457 in); men 0.35 to 0.50; boys 0.15 to 0.25 | — | § 13, § 14 |
| the Monarch of Pointland | a point | core radius 0.012 at POINT width | — | § 20 |

- Every regular figure has R = 0.50, so all fit an eleven-inch circle (§ 3). § 7 gives "about three
  feet" for an adult male's perimeter; at R = 0.50 the perimeters run from 28 to 34 inches, inside
  the book's looseness, and the brief fixes eleven inches.
- Boys are smaller regular figures of their class, so the Grandsons are R = 0.40 and 0.46 (§ 7,
  where size grows with age).

### 2.2 The eye

| Class | Where the eye sits | Grounding |
| --- | --- | --- |
| Square and every regular figure | just inside the front vertex, 0.10 u along the bisector toward the center | "a perfect luminary at the juncture of two of my sides" (§ 16) |
| Priest (Circle) | on the rim at the front, inset 0.06 u | the Square feels the Circle "beginning from his eye" (§ 16) |
| Isosceles | on the axis, 0.05 u inside the base; the apex is the front | "the eye is situated so far from their vertex" (§ 5) |
| Woman | the front end itself, eye and mouth in one lustrous point | "for with us these two organs are identical" (§ 4) |
| Linelander | one eye at each end | § 13 |
| the Sphere's section | on the rim at the front, as a Circle's | he is felt as a perfect Circle (§ 15, § 16) |
| Irregular | inside its front vertex | as regular figures |

- The eye's brightness shows feeling, with 1.0 normal, 0.55 for incredulity ("The diminished
  brightness of your eye indicates incredulity", § 16), up to 1.4 for joy or ecstasy.
- No separate mouth is ever drawn. Speech comes from the eye point (bible § 2.7).
- Posture is luster. What Flatlanders call sitting or standing shows as "a slight increase of
  luster" (§ 15, footnote), and `set_luster(1.15)` raises the glow's opacities by 30 %.

### 2.3 Women

- A line of length L with its heading toward the front end.
- **Plan view.** The line's opacity runs from 1.0 at the front to 0.15 at the back
  (`0.15 + 0.85 t^1.6`, t from 0 at the back to 1 at the front), drawn as one line with a per-stop
  opacity gradient along it (*measured*, the gradient turns with the line). Three glow layers
  (18 px at 0.05, 10 px at 0.09, 5 px at 0.16) follow `t²`, so the glow gathers at the front. The
  front point is lustrous, an `EYE` core of radius 0.022 u with halos of radius 0.04 u at 0.30 and
  0.075 u at 0.12. Caps are round. The brief asks the back to fade "to near-invisible".
- **Seen by a Flatlander** (the sight strip, bible § 4) the back is "almost as dim as an inanimate
  object" (§ 4), with luminance 0.35 against the walls' 0.45, and the front a highly lustrous point.
  The plan view stylizes; the strip keeps to the text.
- In public a Woman sways her back (`Woman.swaying`) in every section: the sway is the visible
  Peace-cry. Its hum is heard only where docs/sound.md places it, § 4 and § 19 (docs/rulings.md 1).
- Women's apartments are 0.45 u deep, less than a Woman's length, so she can never turn round in
  them (§ 4), because turning a segment of length L through a half turn needs a width of at least L.
- A Woman is never shown with an angle, and wives and daughters of Circular households face the
  husband (§ 4).

### 2.4 Isosceles

The Isosceles is drawn from its vertex angle θ, its "brain" (§ 5), with sides 1.00.

| Who | θ | Grounding |
| --- | --- | --- |
| Specimens of the Infant Schools | 0.5° to 10° | § 5 |
| the "most degraded" | 0.65° | § 3 |
| Soldiers, the lowest Workmen | 2.6° | § 3 (bases "often not exceeding half an inch") |
| a Working Man (`workman`) | 4° | the film's choice: § 4 makes running against him "a gash", against a Private's vertex "death", so he is a little blunter |
| the impostor painted as a Dodecagon | 4° | § 10 |
| policemen "of a low type" | 3° | § 18 (in the p. 87 figure the longest, thinnest triangles) |
| the cheap guard | 2° to 3° | § 22 |
| servants (Scullion, Footman, Butler) | 8° | § 18 figure, "long, narrow" |
| the Page | 6°, sides 0.70 ("little") | § 16, § 18 |
| the "better sort" of police | 55° | § 22 |
| the rheumatic Ancestor | 59° 30′ | § 5 |
| the Grandfather | 59° 30′ | inferred: § 5's half-degree law puts him one step short of his son, the Equilateral Father (§ 6) |

- The eye sits at the base; the figure moves apex first (brief § 4). At STREET width a soldier's
  base is under 3 px, so a soldier reads as a line, as the book says ("can hardly be distinguished
  from Straight Lines or Women", § 3). Even brightness along his length, no lustrous point, and
  the eye at the back tell him from a Woman. At CLOSE the wedge is plain.

### 2.5 Priests

- Drawn as a true circle (`m.Circle`) at every scale up to CLOSE.
- Under magnification (DETAIL, or the magnifier of bible § 11 `diagram.magnifier`) a Priest is
  replaced by a regular polygon of his side count, so the facets resolve, with 300 to 700 sides
  ordinarily and 10,000 for the Chief Circle "by courtesy" (§ 11). The side count is a property of
  the figure (`Priest.sides`), never shown otherwise.
- Priests "do nothing themselves" (§ 11), so they move at STROLL or not at all, and nobody touches
  one except as a transgression (§ 11, § 16).

### 2.6 Irregulars

- Same luminous edge, same glow; irregularity is the only mark (brief § 4).
- Built from the regular shape of the class by moving each vertex radius by ±8 % to ±15 % and each
  angle by ±5° to ±10°, with at least one side 25 % longer than another so the irregularity reads at
  STREET width (`Irregular.perturbed`).
- Special forms are "a triangular front and a polygonal back" (§ 7), the Tradesman whose regular
  vertex drags "a parallelogram of twelve or thirteen inches in diagonal" (1.1 to 1.2 u, § 7), and the
  Irregular Circle who wrote the Bill, a 24-gon whose radius wanders by ±6 % (§ 9).

### 2.7 Motion and gesture

| Motion | Rule |
| --- | --- |
| walk | 1.0 u/s (`WALK`); stroll 0.6; hurry 2.0; soldiers march 1.4; crowds mill at 0.4 |
| turn | at most 90° per second (`TURN`), never under 0.4 s; turn first, then walk |
| path | straight legs joined by turns; no curves except the Woman's sway |
| creep | Flatlanders have no feet and no gait (§ 11, § 19 "a common creeping Square"): a figure glides rigidly, with no bobbing |
| the South | idle loose things drift south at 0.03 u/s in § 2 only; a Woman going north moves at 0.7 × (§ 2: the attraction "bears more heavily" on the weak and on Females) |
| Linelanders | all at 0.8 u/s, together, to and fro (§ 13 "with the same velocity") |
| the Sphere | rises or sinks at 0.4 u/s unless the text hurries him |

- **The Women's back-sway** (§ 4). The front point keeps its course and the back swings about it.
  `tick` (the Equilateral's "monotonous swing, like the ticking of a pendulum") is 1.0 Hz at ±8°,
  linear swings with a sharp turn at each end. `undulation` (ladies of Circular rank, "rhythmical
  and ... well-modulated") is a 0.6 Hz sine at ±10° whose amplitude breathes ±30 % at 0.15 Hz.
  `copy` (the aspiring Isosceles' wife) is `tick` at ±7° with 10 % timing jitter. Ladies in the
  street sway with `tick` unless the text says otherwise (§ 4, where the practice "has been
  universal among ladies of any pretensions to breeding").
- **The Peace-cry** (§ 4). The sway is its visible form in every section; the hum (`peacecry`, at
  −36 dBFS, panned by the Woman's x) is heard only where docs/sound.md places it, § 4 and § 19
  (docs/rulings.md 1, amending "always the hum"). When the text speaks of it, also faint rings from
  her front point, one every 0.8 s, radius 0.06 to 0.7 u in 1.4 s, `STONE` at 0.25 fading to 0.
- **Feeling** (§ 5). The feeler glides to contact at 0.5 u/s over the last 0.5 u; corner meets
  corner; a contact ring (radius 0.02 to 0.15 u, 0.4 s) and a `tap` where the cue sheet places one
  (built-in contact sounds are silent, docs/rulings.md 2); the felt one stands
  perfectly still (§ 5); contact held 0.6 s; withdrawal 0.4 s. Feeling is reciprocal ("feel and be
  felt"). Feeling a Circle is a contact point traveling the whole rim, starting and ending at his
  eye (§ 16).
- **Speaking.** A figure that speaks in dialogue sends two rings from its eye at the line's start,
  0.25 s apart, radius 0.1 to 0.9 u in 1.1 s, `EDGE` at 0.30 fading to 0, from where the eye is
  when the speech begins (docs/rulings.md 25); its eye is at full brightness. Narration makes no rings. Voices are how Flatlanders know one another (§ 5, § 13),
  so the rings belong to the world, not to the film.
- **Violence** (brief § 9). In `shatter`, the eye goes out (0.2 s); a gap cracks open at the point of
  contact with a short bright flash (0.15 s); the sides separate into fragments (one per side,
  two for sides over 0.4 u) that drift 0.3 to 0.6 u outward, spin up to ±40°, and fade over 1.0 s;
  a `snap` where the cue sheet places one (docs/rulings.md 2). In `transfix`, the attacker's apex enters the outline by 0.1 u, then the victim
  shatters at that point. Never red, never anything but lines.

### 2.8 Recurring characters

Each recurring character has an id in `figures.CHARACTERS` (bible § 11). Flatlanders of one class
look alike, which is the book's point, so recognition comes from the reader's aids (gold, pearl),
from size, from place, and from voice (cast in `flatland/cast.py`).

| Id | Who | Drawn as | Recognized by | Appears (docs/continuity.md § 2) |
| --- | --- | --- | --- | --- |
| `square` | A Square, the narrator | `Regular(4)`, R 0.50, `gold` glow, hero z | the gold glow, all film long | every section but § 9 (§ 0: the byline square); above the Line in § 13, § 14; lying in Space in § 18, § 19 |
| `wife` | his Wife | `Woman`, L 1.00 | the house, her voice (`wife`), her Peace-cry | § 12, § 15, § 16, § 17, § 18 (roving the Hall), § 19's end (her Peace-cry), § 20, § 21 |
| `daughter` | his Daughter | `Woman`, L 0.92 | her strip room | § 12, § 15 to § 17, § 18 (named on the p. 87 plan), § 19's end, § 20, § 21 |
| `son_1` to `son_4` | four Sons, physicians | `Regular(5)`, R 0.50 | four in a row, the north-west rooms | § 6, § 12, § 15 to § 18, § 20, § 21 |
| `grandson` | the younger Grandson, of 3³ | `Regular(6)`, R 0.40, luster 1.1 ("brilliancy", § 15), eye 1.2 | the smallest hexagon, the brightest eye | § 6, § 12, § 15 to § 18, § 20, § 21; remembered (hypothetical) in § 22 |
| `grandson2` | the elder Grandson | `Regular(6)`, R 0.46 | § 6, § 12, § 15 to § 18, § 20, § 21 |
| `father` | the Square's Father | `Regular(3)` (an Equilateral) | § 5, § 6, § 12 |
| `grandfather` | the Grandfather | `Isosceles(59.5)`; a tear is a bright drop at the eye | "a tear in his venerable eye" | § 5 |
| `ancestor` | the rheumatic Ancestor | `Isosceles(59.5)` | | § 5 |
| `great_man` | the Polygon he transfixed | `Regular(10)` | | § 5 |
| `brother` | the Square's brother, Chief Clerk | `Regular(4)`, R 0.50, no gold | his clerk's place in the Council's ring; the prison visits | § 18, § 19 (led away), § 22 |
| `sphere` | the Stranger, the Sphere | in the plane `Section`, `pearl` glow; in Space a pearl sphere | the pearl glow; a circle that grows and shrinks | § 15 to § 20; remembered in § 21, § 22 |
| `king` | the King of Lineland | `Linelander("king")`, 0.587 u, 11 px | the longest, thickest segment | § 13, § 14 |
| `point` | the Monarch of Pointland | `Monarch` | the only thing there is | § 20 |
| `pantocyclus` | Pantocyclus, Chief Circle in § 10 | `Priest`, sides 10,000 | the motionless figure at the center of the Assembly | § 10, § 12 |
| `president` | President of the Council | `Priest`, sides 4,000 | the north point of the Council's ring | § 18, § 19 (its opening), § 22 |
| `chief_circle` | the Chief Circle "for the time being" | `Priest`, sides 10,000 | § 3, § 10 (a later Chief Circle's deathbed), § 11, § 12 (the empty seat) |
| `chromatistes` | Chromatistes | `Regular(5)` painted vermilion, cobalt, emerald, gold, violet, clockwise from the eye | his five colors, the same in § 8 and § 10 | § 8, § 10 |
| `bill_author` | the Irregular Circle | `Irregular`, 24-gon, radius ±6 % | lopsided | § 9 |
| `impostor` | the 4° Isosceles painted as a Dodecagon | `Isosceles(4)` with twelve colored strokes | in the strip a Dodecagon; from above a sliver | § 10 |
| `maiden` | the orphan daughter of a noble Polygon | `Woman` | | § 10 |
| `merchant`, `physician` | the two strangers | `Regular(3)`, `Regular(5)` | | § 6 |
| `servants`, `page` | Scullion, Footman, Butler; the Page | `Isosceles(8)` × 3; `Isosceles(6)`, side 0.70 | § 12, § 15, § 16, § 17, § 18, § 20, § 21 |
| `police_low`, `police_good`, `police_cheap` | policemen | `Isosceles(3)`, `(55)`, `(2.5)` | § 3, § 7, § 10 (the Convicts), § 18, § 19, § 20, § 22 |
| `neighbor` | the neighbor Hexagon | `Regular(6)` | next door | § 17 |
| `counselors` (alias `counsellors`) | the Council | `Priest` × 11 in a ring | | § 18, § 19, § 22 |
| `herald` | the herald | never shown; voice only (`herald`) | "O yes! O yes!" | § 21 |

## 3. The world

### 3.1 The standard house

The house of § 2, as drawn on the book's p. 15.

- A regular pentagon with one vertex due north (vertices N, W, SW, SE, E). Its side walls run
  roughly north and south (§ 2) and it is never turned.
- **Roof.** The roof is the two northern sides, N to W and N to E, drawn heavier (§ 2; the figure
  draws them heavier). They usually have no doors.
- **Men's door.** A gap of 1.40 u centered in the West wall, wide enough for any man (§ 2, "a
  much larger" door). **Women's door.** A gap of 0.40 u in the East wall, one third of the way down
  from E (§ 2, and the p. 87 figure). The floor (South side) has no door.
- Each gap has jambs, 0.12 u ticks at 1.5 px across the wall at both sides of the gap, as in both
  of the book's plans. A shut door is a 1.5 px line across the gap.
- No windows (§ 2), no fill, no shading. Light is the same inside and out (§ 2), so a camera that
  passes through a wall finds no change of light.
- Sizes are R 3.0 for a cottage, R 3.5 for an ordinary house (side 4.11 u, 45 in), R 6.0 for a
  gentleman's house (the Square's), and R 6.5 to 8 for a noble's. The pentagon's 108° is the sharpest corner the law allows in
  towns (§ 2); an antiquarian's square house (§ 2) has sides of 4 u.

### 3.2 The Square's house

The Square's "new house" (§ 15) follows the book's own plan on p. 87, with R 6.0, North up, and the
rooms the figure labels. Coordinates are in house units from the house's center; the town places
the center at (−558, 38) (bible § 3.3). In a test render every occupant fits his room, and the
Women's strip rooms are too narrow to turn in (*measured*).

| Wall (polyline) | Points |
| --- | --- |
| roof, 3.5 px | (−5.71, 1.85) (0.00, 6.00) (5.71, 1.85) |
| west wall above the Men's door | (−5.71, 1.85) (−4.83, −0.83) |
| west wall below it, and the floor | (−4.40, −2.17) (−3.53, −4.85) (3.53, −4.85) |
| east wall below the Women's door | (3.53, −4.85) (4.92, −0.57) |
| east wall above it | (5.04, −0.19) (5.71, 1.85) |
| spine, from the apex | (0.00, 6.00) (0.00, 2.00) |
| Sons' inner wall, parallel to the roof at depth 1.70, in five pieces between four doors | (0.00, 3.90) (−0.32, 3.67); (−0.97, 3.20) (−1.61, 2.73); (−2.26, 2.26) (−2.90, 1.79); (−3.54, 1.32) (−4.19, 0.86); (−4.83, 0.39) (−5.15, 0.15) |
| Sons' cross walls | (−1.29, 2.96) (−2.29, 4.34); (−2.58, 2.03) (−3.58, 3.40); (−3.87, 1.09) (−4.86, 2.47) |
| south wall of the study and bedroom | (0.00, 2.00) (0.75, 2.00); (1.65, 2.00) (3.20, 2.00); (4.05, 2.00) (5.51, 2.00) |
| study and bedroom | (2.30, 2.00) (2.30, 2.55); (2.30, 3.35) (2.30, 4.33) |
| the Wife's apartment (0.45 deep) and its jamb | (5.62, 1.59) (5.19, 1.72) (4.69, 0.18) (4.65, 0.05); (5.12, 0.04) (5.00, 0.08) |
| the Women's passage, open at the strip rooms' mouths (docs/rulings.md 9) | (4.65, 0.05) (3.84, 0.31); (4.88, −0.70) (4.76, −0.66); (4.45, −0.56) (3.64, −0.29) |
| the Daughter's room (0.45 deep) | (4.72, −0.79) (4.83, −0.83); (4.45, −0.56) (4.41, −0.69) (3.93, −2.17) (4.35, −2.30) |
| the kitchen (servants' room) | (3.93, −2.17) (2.74, −1.78) (2.57, −2.30); (2.35, −2.96) (2.26, −3.26) (3.88, −3.78) |
| the cellar | (1.40, −3.70) (1.95, −3.70); (2.75, −3.70) (3.90, −3.70); (1.40, −3.70) (1.40, −4.85) |
| the Grandsons' rooms | (−4.05, −3.25) (−3.55, −3.25); (−2.75, −3.25) (−1.95, −3.25); (−1.15, −3.25) (−0.55, −3.25) (−0.55, −4.85); (−2.30, −3.25) (−2.30, −4.85) |

Outer walls 2.0 px, roof 3.5 px, partitions 1.5 px. The doors are the gaps between the
polylines above.

| Door (`SquareHouse.door` name) | Between | Width |
| --- | --- | --- |
| `men`, West wall | (−4.83, −0.83) and (−4.40, −2.17) | 1.40 |
| `women`, East wall | (5.04, −0.19) and (4.92, −0.57) | 0.40 |
| `son_1` to `son_4` | (−0.32, 3.67)–(−0.97, 3.20); (−1.61, 2.73)–(−2.26, 2.26); (−2.90, 1.79)–(−3.54, 1.32); (−4.19, 0.86)–(−4.83, 0.39) | 0.80 |
| `study`, `bedroom`, to the Hall | (0.75, 2.00)–(1.65, 2.00); (3.20, 2.00)–(4.05, 2.00) | 0.90, 0.85 |
| `study_bedroom` | (2.30, 2.55)–(2.30, 3.35) | 0.80 |
| `wife`, `daughter` (the strip rooms' open ends, on the passage) | (4.69, 0.18)–(5.12, 0.04); (4.72, −0.79)–(4.41, −0.69) | 0.45, 0.33 |
| `kitchen` | (2.57, −2.30)–(2.35, −2.96) | 0.70 |
| `cellar_trap`, in the cellar's north wall | (1.95, −3.70)–(2.75, −3.70) | 0.80 |
| `grandson_1`, `grandson_2` | (−3.55, −3.25)–(−2.75, −3.25); (−1.95, −3.25)–(−1.15, −3.25) | 0.80 |

Anchors are where people stand (`SquareHouse.room` names).

| Anchor | Point | Anchor | Point |
| --- | --- | --- | --- |
| `hall` | (−0.60, −0.40) | `study`: the § 15 to § 17 "sitting-room", the § 19 and § 21 "Study" | (1.05, 3.25) |
| `bedroom`: the § 20 "chamber" | (3.35, 2.75) | `cupboard`: the § 17 cupboard, the § 18 study cabinet | (0.32, 4.35) |
| `son_1`, `son_2` | (−1.14, 4.12), (−2.43, 3.18) | `son_3`, `son_4` | (−3.72, 2.25), (−5.01, 1.31) |
| `wife_apartment` | (5.15, 0.88) | `women_passage` | (4.31, −0.17) |
| `daughter_room` | (4.38, −1.50) | `kitchen` | (3.26, −2.62) |
| `scullery`: the kitchen's south-west corner (§ 16) | (2.68, −3.10) | `cellar` | (2.45, −4.30) |
| `grandson_1`, `grandson_2` | (−3.25, −4.05), (−1.42, −4.05) | `men_door`, `women_door` (the gaps' middles) | (−4.62, −1.50), (4.98, −0.38) |

- **The study is the "sitting-room".** § 16 calls the room of the Stranger's visit "a
  sitting-room" and § 17 "the apartment" with a locked cupboard holding boxes of money and two
  tablets; § 18 puts "the two chests of gold" and the tablets in "the study cabinet". One room, so
  one set, the study. § 19 ends "in my Study at home", § 20 retires to "my chamber" (the bedroom
  next door), § 21 locks the study's door for the lesson.
- **The cupboard.** A closed 0.9 × 0.5 u box against the spine in the study's north-west corner,
  with a door line and a lock dot; inside, two open-topped boxes ("they have no tops nor bottoms",
  § 17) holding coin dots, and two tablets (short lines). It has no top, so from above everything in
  it shows (§ 17).
- **The trap-door** sits in the cellar's north wall, because in a plane whose "down" is South, falling
  "through the trap-door of the cellar" (§ 20) is a slide southward into it, and the slight
  southward pull (§ 2) is why the Wife can hardly believe it.
- **Who lives where** (§ 15, § 16, § 18). The four Sons live in the north-west rooms, the two
  Grandsons in the south-west, the Wife and the Daughter in their strip rooms off the Women's
  passage, three Isosceles servants in the kitchen, and the little Page in its scullery corner (§ 16)
  or prying in the study cabinet (§ 18); two policemen stand outside to the south (the p. 87 figure).
- The house has no apertures but its doors ("no aperture by which even a Woman could penetrate",
  § 16), and it has no ventilators (§ 15).
- **The passage and the doors** (docs/rulings.md 9). The plan's door widths stand, and so does the
  rule every script keeps: adults change rooms only by a cut, and the Wife is never shown inside
  the Women's passage. The passage's walls open where the strip rooms' mouths meet them (the north
  wall at the Wife's apartment, the south wall at the Daughter's room), a gap the mouth's width, and
  each strip room's inner partition is carried 0.14 u to the passage wall, so a plan view never shows
  a Woman walled in and no seam opens into the Hall.
- **The cupboard's parts** (docs/library_requests.md #19). The box is centered at H(0.48, 4.95);
  its door is its south side, hinged at the west end; the lock dot is at its east end.

### 3.3 The town, one map

The Square's "native city" (§ 18) is the western quarter of the Metropolis, so the whole film uses
one map in one coordinate system, origin at the center of the General Assembly Hall. The reason is
that § 22 speaks of "the Assembly Hall in our Metropolis", and § 18's "afar off" fits a hall on the far
side of the same city seen from on high.

- **Street grid.** Houses stand in north-south columns, each house's Men's door opening onto the
  street to its west and its Women's door onto the street to its east (§ 2). North-south streets
  are 5 u wide, centered at x = 18k + 9; house columns are centered at x = 18k. Ordinary houses
  (R 3.5) stand at y = 8j, apex north, 1.67 u apart. Every tenth lot is an east-west cross street.
  These are § 18's "dense lines of Pentagonal buildings at right angles to each other".
- **Etiquette.** In east-west streets, women keep to the northern half ("give a Lady the North side
  of the way", § 2).

| Place | Center (u) | Shape, size | Sections |
| --- | --- | --- | --- |
| General Assembly Hall | (0, 0) | regular 24-gon, R 60, four entrances (N, E, S, W) | § 10, § 18, § 22 |
| the Council Chamber, inside it | (0, 0) | 12-gon, R 18; the ring of Counsellors at radius 10, the President at its north point, the Chief Clerk just south of him | § 18, § 22 |
| the Assembly's ranks | (0, 0) | concentric zones by class: Circles inside R 24, then Gentlemen, Professional Classes, Tradesmen, and the Isosceles outermost (R 40 to 56) | § 10 |
| the State Prison | (210, −230) | equilateral triangle, vertex north, R 36 (state buildings may be triangular, § 2); cells are closed pentagons R 1.8 along its south wall | § 12, § 19, § 22 |
| the University of Wentbridge | (260, 210) | an octagonal court R 40 with four hexagonal lecture halls R 9 at N, E, S, W and the Examination hall at the center | § 5, § 6, § 9, § 10 |
| the Square's house | (−558, 38) | bible § 3.2 | § 15 to § 21 |
| the neighbor Hexagon's house | (−558, 50.5) | house, R 4.5 (next door north) | § 17 |
| a Circle's house and study | (−540, 38) | house, R 5 (across the street, east) | § 17 |
| the Theater | (−558, 124) | decagon R 10, stage on its north side ("ten doors off", § 17) | § 8, § 17 |
| the Prefect's palace | (−470, −120) | dodecagon R 16; the Local Speculative Society meets in its central 12-gon hall, R 9 | § 21, § 22 |
| the Market Place | (−300, −40) | open ground 60 × 40 bounded by house columns | § 10 |
| the Infant School | (−520, 160) | hexagon R 8; the Specimens fettered along its north wall | § 5, § 9 |
| the Isosceles Hospital; the Regular Hospitals | (380, −60); (380, 40) | heptagons R 14 | § 3, § 12 |
| the Neo-Therapeutic Gymnasium; its Cemetery | (420, 140); (470, 140) | 16-gon R 12; rows of tombstones (0.6 u lines, 1.2 u apart) in a 40 × 30 field | § 11 |
| the district Asylum | (−700, −220) | hexagon R 14 | § 2, § 18 |
| barracks, powder-magazines | (160, −420) | equilateral triangles R 20 | § 2 |
| the color manufactory | (520, −300) | octagon R 8, standing alone | § 10 |
| the city's edge | x from −800 to 600, y from −500 to 400 | | |
| the hills, with mines and caverns | north of the city, y from 700 to 1400 | wavy `STONE` outlines with hollows | § 11, § 18 |
| the desolate plain | around (−1600, −1200) | nothing at all | § 2 |
| the south, less temperate | y below −3000 | stronger attraction, stricter laws | § 4 |
| a remote district with a square house | (−2200, −1500) | farms, trees, one square house | § 2 |

### 3.4 Trees, rain, compass, the South, fog, light

- **Trees** (§ 2, where in the country "the trunks of the trees serve as guides"). A trunk running due
  north-south, 2 to 5 u long, with branches angled 35° off the trunk toward the North on both sides,
  shortening toward the top, a herringbone that is itself a compass (*measured*, reads at a glance).
  `STONE`, no glow.
- **Rain** comes "always from the North" and "at stated intervals" (§ 2). Streaks 0.5 u long fall
  due south at 9 u/s in `STONE` at 0.45, 1.2 px, about one streak per 2 u² of view, all in one
  path. A streak that reaches a roof ends there; the ground just south of a house stays dry for a
  few units. A soft chime marks the start of rain in § 2; in § 15 "the pattering of the rain"
  announces nightfall.
- **Compass.** The book's own (p. 87), a vertical `STONE` line with *N* above and *S* below, crossed a
  third of the way down by a short bar with *W* and *E*, italic letters. Shown only when the text
  turns to directions (§ 2, § 4, § 13, § 14, § 18, § 20); in the screen layer's top right corner.
- **The attraction to the South** is slight (§ 2). It shows as drift only in § 2 (bible § 2.7), and as
  a faint field of `STONE` arrows in § 2's diagram. The half-hour glass is turned "Northward" so its
  sand runs South (§ 15).
- **Fog** "prevails during the greater part of the year in all parts save the torrid zones" (§ 6).
  The sight strip always models it (bible § 4). Plan views show it only when the text turns to it
  (§ 6; § 9; § 16 "no Fog" indoors), as a tiling noise image tinted `FOG` at 0.06 to 0.12 opacity,
  drifting west at 0.15 u/s.
- **Light** is sourceless and constant, indoors and out, by day and by night (§ 2). Time is never
  shown by light; use the rain, the half-hour glass, a counter, or a tally (§ 10's day-long speech,
  § 15's midnight).

## 4. The sight strip

What a Flatlander sees (brief § 5) is one line whose brightness varies along its length, computed
live from the plan view above it, so the two always agree.

### 4.1 Placement and size (px on the master)

| Part | Size and place |
| --- | --- |
| the seen line | 1536 long (80 % of the width), 8 tall, centered, its center 96 above the bottom edge |
| its glow | two more bands with the same colors, 18 tall at 0.32 and 34 tall at 0.10 |
| backing | 1600 × 130, its center 110 above the bottom edge, `GROUND` at 0.9, no edge: hides plan-view lines behind the strip and its label (so `inspect` finds no line crossing the text); it reads as ground, not as a box |
| center ticks | `STONE`, 1.5 px, 10 long, 6 above and below the outer glow band: straight ahead |
| end ticks | `STONE` at 0.5, 1.5 px, 8 tall, at both ends: the edges of the field of view |
| label | italic, size 36 (bible § 7), `STONE`, left-aligned on the line's left end, baseline 18 above the glow |

- The strip lives in the screen layer (bible § 11), so it stays put through pans, zooms, and the
  breathing drift.
- **Strip-safe zone.** While the strip shows, keep plan-view action above the bottom 180 px of the
  frame (y > −2.67 at an 8-unit frame height); frame the shot higher, never shrink the strip.
- **Two heights** (docs/rulings.md 28). The plain strip keeps the 130 px backing above. With its
  brightness curve (`SightStrip(curve=True)`, bible § 4.5) the backing is 347 px tall, 45 to
  392 px above the bottom edge, and plan-view action stays above the bottom 392 px; the diagram
  sections that use it are framed for it. A second strip (`row=1`) raises every part 144 px and
  the safe zone grows to the bottom 330 px.
- **The label** names the viewer in the possessive ("the Square's view", "the Merchant's view",
  "the King's view", "a Soldier's view"), one viewer at a time.

### 4.2 How it is computed

- **Rays.** 480 rays from the viewer's eye point, evenly spaced in angle across a 120° field of
  view centered on the heading; the left end of the strip is the viewer's left
  (counterclockwise of the heading). The reasons are that a single eye with a wide field (the Square "edged my
  eye round him", § 6) needs room to show a crowd, that equal angles keep the ends
  undistorted, and that left-is-left means a viewer facing North sees west on the left, as the plan shows.
- **Hits.** Every ray takes the nearest crossing with any segment in the world, except the viewer's
  own. Polygons give their sides; circles their 24 chords; houses and trees their lines.
- **Luminance** of what is hit follows this table.

| Thing | Luminance |
| --- | --- |
| people's edges, the Sphere's section | 1.00 × the figure's luster |
| a Woman along her body | 0.35 at the back to 1.00 at the front, linear |
| a Woman's front point; her back point | bumps of 1.30 and 0.35, Gaussian, 2 rays wide, where not hidden: a Woman end-on is "a highly lustrous point" or "a dim sub-lustrous point" (§ 4), since a segment pointing at the eye is never crossed by a ray |
| inanimate lines (walls, roofs, trees, furniture) | 0.45 |
| colored sides (§ 8 to § 10) | 1.00, in the side's color |
| eyes, glow, fills | not seen |

- **Fading.** A figure fading in or out (`appear`, `vanish`, a `FadeIn` or `FadeOut`, `shatter`)
  is seen at the opacity a the plan shows it at. On each ray its nearest side shows over what lies
  behind it, v = a · v_figure + (1 − a) · v_behind, colors weighted alike, so the strip fades with
  the plan and never shows a figure the plan does not. The Sphere's section is seen at the
  visibility the plan draws, which falls to 0 over the last 0.03 u of height, during a `pass_to`
  too.
- **Fog.** The brightness shown is `v = tanh(L · exp((d₀ − d) / λ))` for luminance L at distance d,
  so a line of luminance 1 at the reference distance d₀ shows at 0.76, nearer lines saturate softly,
  and farther ones fade by e every λ units ("dimmed measurably with every inch of distance", § 6).
  Without fog, `v = 0.85 · L` everywhere, since "all lines appear equally and indistinguishably clear"
  (§ 6). The color shown is `GROUND · (1 − v) + color · v`.

| Fog preset (`sight`) | λ | d₀ | Use |
| --- | --- | --- | --- |
| `FOG_CLEAR` | none | — | dry countries (§ 6), indoors in a dry season (§ 16), the needle on the table (§ 4) |
| `FOG_STREET` | 4.0 | 2.0 | street scenes, crowds |
| `FOG_STANDARD` | 3.0 | 1.5 | the default |
| `FOG_DENSE` | 1.2 | 1.5 | § 6's demonstrations: an Equilateral's line ends at about half its center's brightness, a Pentagon's at three quarters, as the book says ("shades away rapidly" against "less rapidly") |

### 4.3 The sight cone

While the strip shows, a cone on the plan view marks what the viewer sees with two `STONE` dashed
lines (1.5 px, 6 on 6 off) at ±60° from the heading, 2.5 u long from the eye point, at 0.4 opacity,
over a wedge of `EDGE` at 0.03. It follows the viewer by its own small updater; it is not part of
the figure (a child would upset the figure's pivot, bible § 11).

### 4.4 Update rule and budget

- A per-frame updater recomputes the rows and assigns them to the three bands' gradient stops
  (`fill_rgbas`, one stop per ray; *measured*, smooth). Inanimate segments are gathered once per
  shot; figures' segments every frame. When no figure has moved since the last frame, nothing is
  recomputed or assigned.
- The budget is at most 10 ms a frame (*measured*, 9 to 14 ms with 380 segments and 480 rays), at most
  600 segments.
- The strip makes the whole shot run frame by frame in `Python` (bible § 13), so show it only for the
  lines that turn to sight, then detach it.

### 4.5 Variants

| Variant | Where | Rule |
| --- | --- | --- |
| a crowd | § 1, § 6 (the ball-room), § 7 | the general strip, `FOG_STREET`; background figures `lite` |
| the brightness curve | § 6 (the Merchant and the Physician, the lecture) | the strip's brightness also drawn as a curve 130 px tall, its baseline 60 px above the strip's outer glow band (`diagram.brightness_curve`); frame the plan above the bottom 392 px while it shows |
| without fog | § 4 needle, § 6 dry country, § 16 sitting-room | `FOG_CLEAR`: every line equally bright, so shapes cannot be read |
| colored | § 8 to § 10 | segments carry their side's color: the Pentagon reads at a glance (§ 8), the painted impostor reads as a Dodecagon (§ 10) |
| the Sphere's section | § 15 to § 17 | the general strip: the section is a circle whose radius changes, so its line lengthens and shortens; its ends fall away faster than a Woman's (§ 15) by themselves |
| Lineland's view | § 13, § 14 | `LineSight`: a Linelander sees only a point (§ 13). Two square pips, 24 × 24 px, 220 px apart at the strip's place, labeled *North* and *South*; each shows the nearest thing that way, brightness `tanh(exp((0.5 − d) / 2))`; a Man, a Woman, and a child look identical |
| the Square looking into Lineland | § 14 | the plan view itself: what lies on the Line is highlighted where the Square cuts it |
| a viewer's tablets | § 21, § 22 | the Grandson's or the Square's view of a "tablet": segments of one line differing in size and brightness |
| an Isosceles' view | § 10 (the invisible charge) | from the eye at his base; Women coming back foremost show only dim back points, lost in the fog beyond a few units |

## 5. Color (§ 8 to § 10)

- **Before.** Flatland is monochrome; every view is "a single line, with no varieties except
  degrees of brightness and obscurity" (§ 8).
- **Painting side by side.** "Distinction of sides is intended by Nature to imply distinction of
  colors" (§ 8), so every side of a figure is its own stroke in its own color, with its own glow in
  that color; the eye stays white; the faint fill stays `EDGE` (*measured*, sides meet cleanly at
  round caps). The number of colors equals the number of sides.
- **Who wears what** (§ 8). The Isosceles wear a somber black base with orange and purple sides (so a
  line of soldiers "facing about" flashes from near-black to orange and purple); the Equilateral
  militia red, white, and blue; the Square artillery mauve, ultramarine, gamboge, and burnt umber,
  their guns vermilion; Pentagons five colors and Hexagons six, from `JEWELS`. Chromatistes wears,
  clockwise from his eye, vermilion, cobalt, emerald, gold, violet, in § 8 and again in § 10, so the
  discoverer and the leader of the Sedition read as one man; the book does not say whether they are.
- **Never painted.** Women and Priests, who have "no sides" (§ 8), stay unpainted until the Bill.
- **The order of painting.** Chromatistes paints "his house, his slaves, his Father, his Sons and
  Grandsons, and finally himself" (§ 8); each figure takes its colors side by side in 1.2 s,
  clockwise from the eye, with 0.6 s between figures.
- **Spread** ("like wildfire", § 8). A wavefront expands from Chromatistes's district; each figure
  it reaches is painted. On the town map the calendar of § 8 sets the pace (a week for the Squares
  and Triangles of his district, a month or two for the Dodecagons, a year for all but the highest
  Nobility, two generations for all Flatland); in a street, the front moves at 6 u/s.
- **The Bill** (§ 9). Every Woman is red on her front half and green behind, every Priest red on the
  semicircle centered on his eye and mouth, green on the other (`BILL`). A Woman seen from one side
  and a Priest seen along his dividing diameter both show, in the strip, a line half red and half
  green (the p. 44 figure; *measured*, unmistakable).
- **The Sedition** (§ 10). In the last colored years everyone but Women and Circles is painted.
- **The drain** (§ 10). At the suppression, color drains out of the whole frame toward the South,
  the way Flatland's attraction pulls (§ 2), as a front sweeps from the top of the frame to the bottom
  in 5 s; each side passes through gray at its own brightness (OKLab interpolation toward a gray
  of equal lightness) and settles on `EDGE`. The music drains with it (bible § 11 `music`).
- **After** (§ 10). Color is abolished; the film is monochrome again until Spaceland (brief § 6).
  The one exception the book allows is a single sparing touch of color in a diagram of the
  University's "very highest and most esoteric classes" (§ 10), one `JEWELS` line in one shot.

## 6. Lineland, Spaceland, Pointland

### 6.1 Lineland (§ 13, § 14)

- **Frame.** `LINE_VOID`, no lift. One horizontal line across the whole frame at y = −0.9 (frame
  units at LINE width, 6.4 × 3.6 u), in `STONE` at 0.55, 1.2 px. Nothing else exists but the Square.
- **People** (§ 13). Men are short luminous segments with round caps (8 px, `EDGE`, a glow of three
  layers at 4×, 2.4×, and 1.5× the width), with a tiny `EYE` dot at each end, for "two eyes" (§ 13).
  The King is the longest, 0.587 u, at 11 px. Boys are short segments; women are lustrous points
  (core 0.032 u, halo 0.07 u at 0.15). Neighbors keep gaps of 0.12 to 0.26 u, because touching is death
  (§ 14). The book's figure p. 61 puts four women, a boy, and five men to the King's left, seven men,
  a boy, and seven women to his right; when the text gives counts (§ 14, seven Men and a Woman on his
  left, eight Men and two Women on his right) the picture follows the text.
- **Directions.** Lineland knows only North and South (§ 14). North is screen-left, because the King hears
  "left" and "right" as "Northward and Southward", in that order (§ 14). The compass shows only
  *N* at the left end and *S* at the right.
- **Motion.** All move "to and fro in one and the same Straight Line" at one velocity (§ 13), so the
  whole row slides together, stops together in silence, resumes. The weekly dance is a violent
  oscillation for a count of 101; at the 51st pulsation all freeze and sing (§ 13).
- **Voices** carry everything (§ 13, § 14). A voice is a short bright dash running along the Line
  from the speaker's end at 12 u/s, fading; a Man's bass leaves one end, his tenor the other; the
  King's two voices reach his two wives "six thousand miles" off a moment apart (§ 14). Motion is
  heard as chirping (bible § 11 `sfx`).
- **The Square** is drawn in the Plane above the Line as his own square with his gold glow, seen by us
  and invisible to Lineland (brief § 2), his eye at his lower-left corner as in the p. 61 figure.
  When he puts his mouth into the Line (§ 13), his corner touches it. When he leaves (§ 14), he
  straddles the Line and moves perpendicular to it; the segment where he cuts the Line glows `EDGE`
  (what the King sees, "I see you still"), keeps its length until his last side leaves, and is
  gone.
- **In and out.** Going in, the Square's bedroom goes dark as he sleeps, and one bright line draws
  itself from the center to both edges in 2 s (§ 13). Coming out, the breakfast-bell rings (§ 14)
  and the film cuts hard to morning in Flatland.
- **As built** (`flatland/lineland.py`). The dance pulses 4 times a second and freezes 4.0 s at the
  51st pulse (29.0 s in all), the timing of the `chorus` cue (docs/sound.md, ruling 1); start the
  cue and `world.dance()` in the same play. The Linelanders beyond the full row are two leaves (Men
  and boys one many-subpath path, Women and girls one point cloud). Beyond LINE width they thin as
  (LINE/width)^0.3, never below a quarter. A Woman's halo is two discs (0.07 u at 0.07 over 0.045 u
  at 0.18); one flat disc read as a gray target. The glow's opacities, which this section leaves
  open, follow a Gaussian (0.04, 0.105, 0.095), on two leaves. Voice dashes have a white 5 px core,
  an `EDGE` glow of 22 px at 0.24, and are 0.36 u long.

### 6.2 Spaceland (§ 18, § 19)

- **Scene.** A `SpaceScene` (a `ThreeDScene`), background `SPACE_VOID`.
- **Lighting rig** (the first light and shadow in the film, brief § 2). A key `SunLight` from
  (−4, −3, 5) in `SPACE["key"]` at intensity 2.2, casting shadows; a fill `SunLight` from (5, 2, 3)
  in `SPACE["fill"]` at 0.5, no shadows; an `AmbientLight` in `SPACE["ambient"]` at 0.15; tone
  mapping `"agx"`, bloom 0.05, no ambient occlusion. One shadow-casting light only (bible § 13).
- **Materials.**

| Thing | Material |
| --- | --- |
| Flatland, the sheet | base `GROUND`, roughness 0.7 (*measured*, it reads as warm dark slate under the key) |
| the Sphere | base `SPACE["pearl"]`, metallic 0, roughness 0.30, reflectance 0.70, R 0.591 u, resolution (48, 24) |
| the Cube's cards | `SPACE["card"]`, roughness 0.85; 12 cards 1/12 u thick |
| the parade of solids | `SPACE["ceramic"]`, roughness 0.5 |
| the tesseract and higher figures | unlit lines in `SPACE["tesseract"]`, 2 px |
| Flatlanders on the sheet | unlit, exactly as in 2D: luminous edges never take light |

- **Flatland seen from Space** (§ 18). The town is drawn on the sheet with every interior open, the
  insides of houses, cabinets, and chests, and in the hills the mines and caverns (§ 18). "The
  further we receded ... the larger became the field of vision" (§ 18), so rising is zooming out.
- **Camera paths.** Every 3D shot begins at phi 0, theta −90°, focal distance 60, zoom 1, from
  directly above, identical to a 2D shot (*measured*, unlit paint is pixel-identical in both). Tilt
  to phi 55° to 65° while the focal distance falls to 18 over 3 to 4 s (weak, then strong
  perspective). Orbit at most 15° per second in theta; ambient rotation 0.03 rad/s for idling. Never
  roll (gamma 0). Zoom as in 2D: `zoom` and `shot` scale the frame and restroke every styled
  object, so a `TiltScene` at phi 0 matches 2D to the pixel; the zoom tracker stays at 1.
- **The entry** (seamless). The sheet is two layers, the lit sheet and an unlit cover of `GROUND`
  on top of it (z 0) with the town drawn over both. At the first frame the cover makes the shot
  identical to the 2D one; the cover fades out as the camera tilts, and light arrives (*measured*,
  a lit sheet alone reads as gray 66 at phi 0, so it cannot open a shot unseen).
- **Shadows and fades.** A mesh casts its full shadow even while it fades in (*measured*), so bring the
  Sphere in opaque from outside the frame or from below the plane, or keep the key's shadows off
  until he is opaque. A fade of a mesh is refused by `space.guard` (Appendix C ruling 6).
- **The shadow map** (*measured*). The key's shadow map is fitted to everything that casts, so the
  sheet is sized to the shot (`SpaceScene`: 2.5 × `start_width` wide, 0.7 of that high); a 60 u
  sheet gives soft shadows and acne in close-ups. For the Sphere crossing the plane in close-up, use
  a 16 to 20 u sheet or `self.rig.shadows(False)`. Every stroke casts, and thin or glowing strokes
  cast blotchy shadows: turn the key's shadows off in shots with the tesseract or a hypercube, or
  with a Flatlander raised above the sheet (the swept Cube's rider, a lifted Square).
- **The Cube of cards** alternates two tones of `SPACE["card"]` (every other card 6 % darker) and
  draws no edges: it reads as stacked cards and renders about 10 % cheaper.
- **In and out.** Going in, § 17 ends with a `TiltScene` in the study; on "Once, twice, thrice! 'Tis
  done!" the camera tilts and rises with the Square; cut to black; § 18 opens in black with "a dizzy,
  sickening sensation of sight", the plane seen from just above as a bright line that opens into a
  surface. Coming out, § 19's fall ("Down! down! down!") gives one last view of the "dull level
  wilderness" from above, darkness, and the thunder-peal; then phi returns to 0 with the cover faded
  in, and the film cuts to the 2D study (§ 19, § 20).

### 6.3 Pointland (§ 20)

- **Frame.** `POINT_VOID`, no lift, POINT width (4 u).
- **The Monarch.** A point, `EYE` core of radius 0.012 u (about 6 px), halos at 0.03 u (0.25) and
  0.07 u (0.10). Zooming in changes nothing, because it has no size to resolve (§ 20): `Monarch.restroke`
  keeps its size on screen through every zoom. *As built*: the halo is ten discs following a
  Gaussian through those levels (0.325 at 0.03 u, about 0.06 at 0.07 u, gone by 0.075 u); two flat
  discs read as a gray target.
- **When it speaks.** Two faint rings per sentence leave it, radius 0.05 to 1.5 u in 1.6 s, `EDGE`
  at 0.25 to 0. Its luster grows when it is pleased (§ 20, "beamed more brightly"), its halo
  opacities rising × 1.6. Its hum (§ 20, like a blue-bottle "less resonant by far") is audible only
  within "something under twenty human diagonals", and twenty diagonals of the Square, 20 u, laid
  end to end, measure the approach.
- **"It fills all Space"** (§ 20). The frame floods to `EDGE` at 0.85 for 1.2 s from the Point's
  point of view, then cuts back to the speck.
- **In and out.** Going in, the Square sleeps repeating "Upward yet not Northward" (§ 20); the
  Sphere leads him "downward" through a still, black vacuum; the frame empties; the point appears.
  Coming out, as they float back, the Sphere's Extra-Solids appear as 2D projections of the
  tesseract and the five-dimensional cube in `SPACE["tesseract"]` lines, and § 21 wakes in his
  chamber, the bedroom (docs/rulings.md 12).

## 7. Typography

### 7.1 Fonts

- **One family, New Computer Modern**, bundled with `ManimGX`, in roman, italic, and true small caps
  (`Typst` `#smallcaps`), with letter-spacing by `Typst` `tracking`. It renders the same on any
  machine, and its Modern face belongs to the nineteenth-century printing Abbott was set in.
  §, †, ′, °, curly quotes, and small caps all render (*measured*).
- Not used are Libertinus Serif (bundled, but one family is enough); Georgia, Garamond, Palatino
  Linotype, and Book Antiqua (they render here only because Windows has them, and fall back silently
  elsewhere); EB Garamond (not installed; *measured*, it silently falls back to New Computer Modern).
- All text is set through `style.text` (a `Typst` mobject), which escapes `Typst` markup in the string.

### 7.2 Sizes

Sizes are `Typst` font sizes on an 8-unit frame (`style.text` scales them to the current shot).
A `Typst` capital is 0.0071 u per point (*measured*; `ManimGX` `Text` is 1.315 times larger at the same
number). `manimgx inspect` flags text under 20 px tall, so no text with lowercase letters is set
under 36, and no capitals or small caps under 30.

| Role | Size | Style | Color |
| --- | --- | --- | --- |
| FLATLAND on the title page | 150 | italic capitals, tracking 0.06 em | `EDGE` |
| subtitle, "A Romance of Many Dimensions" | 54 | roman (italic on the half-title, as printed) | `EDGE` |
| section card: Part line | 30 | small caps, tracking 0.25 em | `STONE` |
| section card: "§ 4" | 46 | roman, tracking 0.30 em | `EDGE` |
| section card: title | 76 | italic | `EDGE` |
| Part card: "PART I" | 40 | italic capitals, tracking 0.15 em | `STONE` |
| Part card: "THIS WORLD" | 104 | italic capitals, tracking 0.08 em | `EDGE` |
| epigraphs | 46 | italic, in the book's quotation marks | `EDGE` |
| on-screen quotation | 52 | italic | `EDGE` at 0.92 |
| official text (laws, registers, resolutions) | 40; headings 32 | roman; headings small caps | `EDGE`; `STONE` |
| speaker label | 40 | italic, with its period ("*Sphere.*") | `STONE` |
| the sight strip's label | 36 | italic | `STONE` |
| diagram letters | 40 | italic capitals | `STONE` |
| diagram captions (the book's script labels: "Eye-glance", "My eye") | 36 | italic | `STONE` |
| room labels | 32 | small caps | `STONE` |
| readouts and counters ("59° 30′", "120") | 42 | roman, lining figures | `EDGE` |
| the footnote dagger | 52 | roman | `STONE` |
| credits: names; headings | 42; 32 | roman; small caps | `EDGE`; `STONE` |

### 7.3 The section card

A centered block on the ground, with no box (brief § 10); a test mock read as legible and quiet
(*measured*).

| Line | y (8-unit frame) | Content |
| --- | --- | --- |
| Part line | +1.55 | "Part I · This World" or "Part II · Other Worlds", small caps |
| number | +0.75 | "§ 4" |
| upper rule | +0.28 | 6.4 u long, `STONE`, 1.5 px |
| title | −0.35 | the section's title in italics, American spelling ("Of the Universal Color Bill") |
| lower rule | −1.00 | as the upper |

The card shows while the narrator reads the title line (kind `title`, such as "Section four. Concerning
the Women."). It fades in over 0.6 s (the rules draw outward from the center), holds through the
title line and its pause, and fades out over 0.6 s, about 6 s in all, over the `card` phrase (bible
§ 11 `music`). § 12b has no card; the Part II card replaces it.

Long titles wrap to two or three lines (never abbreviated). The rules keep the same clearance from
the title on both sides, measured from the ink, not the baseline: the lower rule lies as far below
the title's descenders as the upper rule lies above its tallest letters, 46 to 48 px at 1080 lines
(docs/rulings.md 29).

### 7.4 The Part cards

As on the book's pp. 9 and 59, the card centers "PART I" (or "PART II"), then "THIS WORLD" (or "OTHER WORLDS"),
then the epigraph in italics within its quotation marks. Part II's epigraph keeps its two verse
lines, the first indented 1.2 u. Both cards share one layout (the change of one word carries the act
break). Each line appears as it is read; the card holds 3 s after the epigraph over the
`part_card` cue. Part I's card is the last page of the prologue (bible § 9); Part II's opens with
2 s of black (the blank verso, p. 60).

### 7.5 The opening title sequence (§ 0)

A `PrologueScene` (3D and unlit, since there is no light or shade before Spaceland). A sheet of the 1884 page's
proportions (5.0 × 7.8 u, `GROUND` with a `STONE` rim at 0.6) hangs upright in a pure black void
and turns slowly to lie flat under the camera (brief § 2). The pages, each a sheet turned like a
leaf (a half turn about its west edge in 2.4 s), carry the book's front matter in its own
arrangement, each line appearing as it is read, in this order.

1. the half-title (FLATLAND, *A Romance of Many Dimensions*);
2. the title page, with "With Illustrations by the Author, A SQUARE", the epigraph
   "“Fie, fie, how franticly I square my talk!’" (its odd closing mark as printed), and the imprint
   of Seeley & Co., 1884; the byline's square draws itself and turns edge-on into a line;
3. the printer's imprint (R. Clay, Sons, and Taylor);
4. the dedication, a centered column; "Of THREE Dimensions" lifts a square into a cube drawn as a
   flat projection, "With ONLY Two" flattens it, "FOUR FIVE OR EVEN SIX" shows a turning tesseract
   projection and two empty frames (all in `EDGE`, because color first comes in § 8, and the tesseract's
   own color belongs to Part II), "SOLID HUMANITY" sets the line over small solid figures so its
   sense is dimensional;
5. the Contents, shown and not read (brief § 1), under the `part_card` cue;
6. the Part I page, which lies flat under the camera as it is read and becomes the ground; the
   lettering fades, the lift comes up, the camera descends straight down, and § 1 begins.

### 7.6 End credits

After the last line of § 22 and the tailpiece (bible § 14), 2 s of black, then a crawl rising at
0.5 u/s (screen units) over the `credits` cue, centered, timed to the cue's 180 s (docs/rulings.md
6; docs/sound.md is authoritative), with these lines.

- *Flatland: A Romance of Many Dimensions*, by A Square (Edwin A. Abbott), London: Seeley & Co., 1884;
- read unabridged, in American spelling;
- voices by Kokoro, run offline (each character and its voice, from `flatland/cast.py`);
- animated with ManimGX 0.1.1; set in New Computer Modern; music synthesized in code.

No name appears that the book, the cast file, or the software does not supply.

### 7.7 Quotations, labels, letters, the dagger

- **On-screen quotations.** Only lines the notes list as key quotes, at most three per section, at
  most two lines of 40 characters, in an empty region, never over a figure (brief § 10). They fade in
  on the line's first words and out 1 s after its end. The voice says them; the picture only marks
  them.
- **Speaker labels.** When a line has a `label` (the book's play-script tags, such as *Sphere.*, *I.*,
  *King.*, *Stranger.*), the label shows for the line, 0.3 s fades, beside the speaking figure (above
  right, 0.4 u clear of its glow) or, if the speaker is not in view, in the screen layer's lower
  left (above the strip zone). *I.* goes beside the Square.
- **Diagram lettering.** Italic capitals, 0.28 u outside each corner along the corner's bisector,
  as in the book's figures (O, R, F, B, A on p. 15; C, B, D, E on p. 31; M, A, B, C, D on p. 44).
  The book's script labels ("Eye-glance", "My eye", "Men's door", "The KING") in italic lowercase.
  Lettering follows the figures where the printed text slips (the notes list the slips in § 6, "AC and
  AD" for AC and AB, "D and C" for D and E, "D′A′E" for D′A′E′).
- **The footnote dagger.** While a line of kind `footnote` is read ("A note: ..."), a dagger shows
  in the screen layer's top right corner, 0.5 u from both edges, with 0.3 s fades. Nothing else
  changes; the picture goes on with the paragraph's idea.
- **On-screen text** sits on the ground directly, never in boxes, and never covers a figure (brief
  § 10); `manimgx inspect` must report no "covered" or "crossing" problem for it.

## 8. Camera

### 8.1 Plan views

- From directly above, North up, always (§ 2, brief § 3, § 8). The 2D camera never turns (turning
  the frame does not turn the view in `ManimGX`); to show a figure's turn, turn the figure.
- **Standard frame widths** (u), with what a full-grown figure (1 u) measures on screen.

| Shot | Width | A figure | Use |
| --- | --- | --- | --- |
| CITY | 1200 | under 2 px | the Metropolis from Space (§ 18); houses as one combined path |
| TOWN | 160 | 12 px | a quarter, a map, the spread of color, the Assembly from above |
| STREET | 30 | 64 px | street life, crowds, rain, a row of houses |
| HOUSE | 22 | 87 px | the Square's whole house in plan |
| ROOM | 14.222 | 135 px | one room, two or three figures, diagrams |
| CLOSE | 4.8 | 400 px | a figure, a feeling, a face-off |
| DETAIL | 1.6 | 1200 px | an eye, a vertex, a Priest's facets under magnification |
| LINE | 6.4 | the King 176 px | Lineland |
| POINT | 4.0 | the Point 6 px | Pointland |

- **Strokes stay the same on screen** whatever the width, because a cut sets the stroke widths for the new
  width (`FlatScene.shot`), and a zoom re-strokes every figure in the same play
  (`FlatScene.zoom`, bible § 11). The screen layer keeps its own widths.

### 8.2 Moves

- **Pans.** At most a quarter of the frame width per second, `smooth` easing; default run time
  `max(1.5, distance / (0.2 × width))`. A pan longer than 1.5 frame widths is a cut instead.
- **Zooms.** At most ×2 in 1.2 s; between levels more than ×4 apart, cut.
- **Breathing.** Every narrated line drifts the camera by up to 1.5 % of the frame width and zooms
  by ±1.5 % over the line, alternating direction from line to line, so no frame stays still longer
  than about eight seconds (brief § 8). A move the author gives in the line takes over from it.
- **Following the Square.** The frame's center eases toward his position with a 0.5 s time
  constant once he leaves the middle 30 % of the frame (a dead zone); an updater, so the shot runs
  frame by frame (bible § 13).
- **One camera move at a time.** In `ManimGX` a move that starts while another is running takes the
  frame over, and the first stops where it is. Give a line one camera move (`zoom` takes a center,
  so a zoom and a pan are one move), or start the second after the first has ended.
- **Cuts** fall between lines or in a paragraph's pause, never inside a sentence. Cut on a change of
  place or of scale by more than ×4; when one object appears in both shots, keep its screen position
  (a match cut). There are two exceptions and no others (docs/rulings.md 7): the hard cut on
  "breakfast-bell" in s14.100 (the dream breaks: `cut_now`), and the cut after the colon between
  s14.012a and s14.012b, at a change of speaker and place.

### 8.3 3D shots

Start from directly above (phi 0, theta −90°, focal distance 60, zoom 1), so a cut from a 2D shot
is seamless (brief § 8), then tilt (bible § 6.2). A shot that ever tilts is a `ThreeDScene` from
its first frame (`TiltScene` or `SpaceScene`). In § 15 to § 17 the camera stays flat until the
Sphere lifts the Square (brief § 2), so § 16's Cube and "stack of Circles" are flat drawings, side
views, and oblique projections in the manner of the book's figures, not tilts. In 3D, "width w at
C" means the visible frame width w, as the built `zoom(width)`, `shot`, `cut_to(width=)`, and
`land` give it: the frame scales and the zoom tracker stays at 1 (docs/rulings.md 26).

## 9. Rhythm and transitions

| Moment | Rule |
| --- | --- |
| section open | the section card, about 6 s, with the `card` phrase while the title is read (brief § 12); then 0.5 s to the first shot |
| between lines in a paragraph | the line file's pause, 0.45 s; 0.15 s where a line was split inside a sentence with no punctuation and no change of speaker, so the sentence runs on (s10.009a, s10.032a, s10.049a; docs/rulings.md 22) |
| a reverberant voice (the Sphere, his unseen voice, the Point, Pantocyclus, the herald, the crowd) | the line holds the scene until its last word ends plus 0.35 s (or its animations end); the clip's room tail rings on under the pause and the next line, uncaptioned and unducked (docs/rulings.md 23b) |
| paragraph turn | the line file's pause, 1.2 s; the visual idea changes here: a cut, or a move that begins in the pause (brief § 12: every paragraph gets its own idea) |
| section close | the last line's 3 s pause (in the line file), with breathing; then 1.0 s fade to black |
| part change inside a section | the outgoing part fades to the ground in 0.6 s; the incoming part opens on the ground and fades its world in over 0.6 s. Music never spans a part: each part starts and ends its own cues (scenes are rendered separately) |
| prologue to § 1 | the Part I page lies flat and becomes the ground; a straight cut to § 1's first shot from directly above |
| end of Part I | § 12's last line, fade to black, then the Part II card (`s12b`) |
| stillness | no frame still for more than about 8 s (breathing does it by default) |
| a figure's entrance | `appear()`, 0.8 s; exits `vanish()`, 0.8 s; or walking in and out of frame |
| footnotes | read where the anchor falls, the dagger shown (brief § 1) |

## 10. Staging the satire and the violence

The narrator is a complacent Victorian gentleman, and the film adds no commentary (brief § 9). The
irony is staged, never spoken.

- **Measure everything.** What the book measures, the film measures with clean, official
  instruments, namely the Isosceles' brain as a vertex angle in degrees and minutes on an official register
  (§ 3, § 5, § 10); a Lady's certificate and a State pedigree (§ 3, § 12); the Sanitary and Social
  Board's seven votes (§ 5); the tally of 120 rebellions and 235 outbreaks (§ 3); 140,000 dead in
  half an hour (§ 10). The calmer the readout, the harder it lands.
- **The law's language.** Laws, resolutions, and penalties appear as official text (bible § 7.2),
  numbered and clean, while the picture stays schematic, as in the Female Code (§ 4), the Irregular Penal
  Laws (§ 7), the millennial resolution (§ 18), the herald's proclamation (§ 21).
- **Let the geometry argue.** Women confined to rooms too narrow to turn in (§ 4, bible § 3.2); the
  Specimens fettered in a row and replaced by an identical row as a calendar page turns (§ 5); the
  child taken from "proud yet sorrowing parents" (§ 3) played straight, with weight; a Circle who
  does nothing at the center of a busy city (§ 11).
- **Contradiction by juxtaposition.** When the narrator praises ("How admirable is this Law of
  Compensation!", § 3), the picture holds on what he praises, without comment; when he sneers at
  Women (§ 4, § 9, § 12), the picture shows the women plainly and with dignity, never as jokes.
- **Violence is abstract** (brief § 9). Lines snap, shapes break into fragments and fade (bible
  § 2.7); no red, no wounds, nothing that drips. Executions, the "painless" consumption of Irregular
  infants (§ 7), the domestic killings (§ 4, § 10), and the maiden's death (§ 10) happen off screen,
  where the frame empties or a tally changes. The book's numbers carry the horror.
- **Sensitive words.** "Superior Races Of SOLID HUMANITY" (dedication) is set over solid figures so
  its sense is dimensional. Words of caste and disability (§ 3, § 7) are the narrator's; the picture
  never makes an Irregular grotesque, keeping the same luminous edge with only unequal sides.

## 11. The library contract

The contract as built (library pass 2, December 26, 2026): every public name, its signature, and
what it returns. docs/library.md is the scene authors' guide to it (how to use each call, its
cost, the gotchas, where the build departs from the scripts); the docstrings in `flatland/` give
the reasons. Where an entry departs from § 1 to § 10, it says so.

### 11.1 Rules for every module

- `Python 3.13`; `import manimgx as m` and `import numpy as np` (never `m.np`). `ManimGX 0.1.1` as
  installed has no `set_width`, `set_height`, or `get_height`; points are 3-vectors; `rotate` takes its
  pivot by keyword; the settings module is `manimgx.config`.
- Existing modules keep their interfaces, namely `voices` (KokoroVoice), `cast` (CAST, NARRATOR, `voice`),
  `lines` (`load`, `Line`, `Part`, `Section`, `cue`), `text` (`americanize` and the word lists).
- Functions return mobjects or animations and never play them; only `FlatMixin` methods with verb
  names play (`line`, `lines_until`, `say`, `beat`, `part_open`, `part_close`, `shot`, `land`).
- Every animation the library returns is a pure tween (computed in one batch by `ManimGX`) unless its
  entry below says *procedure* (it sets its mobjects each frame), *updater* (it runs a dt updater
  through lines and pauses), or *instant* (it acts once, when it begins: it starts or ends an
  updater, as a cue's animation). Procedures, updaters, and instants make the play run frame by
  frame (bible § 13).
- **Read when it begins.** An animation reads what it acts on when it begins, not when it is
  written (docs/rulings.md 25): rings from a figure's eye, a turn toward a figure, a feel, a
  shatter's fragments, a dissolve, a count, a recolor. A tween that reads a figure it does not
  drive keeps the play one batch while that figure stands, and makes it frame by frame only when
  the figure moves earlier in the same play. The few that are fixed when written say so.
- **`ManimGX`'s takeover rule.** Tweens of one leaf begun together share it (each paint field takes
  the last changer); a tween begun later takes the leaf over and the earlier one stops where it
  is. The library works round it where it can (a figure's look changes wait for its motion; a
  zoom's play ends with every styled mobject restroked) and says so where it cannot.
- The only module state is `style.shot()`, the current shot, which the scene keeps in sync.
- Everything the library draws for the world (figures, houses, trees, diagrams) is *styled*, which means it has
  `restroke(shot=None) -> Self`, which resets its stroke widths for that shot (bible § 1.2), so that
  `.animate(lambda x: x.restroke(s))` animates them (*measured*, `.animate` takes a function).
  Restroking changes widths (and a dashed path's dash layout), never colors or opacities a scene
  set.
- Seeded randomness only (`np.random.default_rng(seed)`); no `random`.
- Every module has `tests/test_<module>.py`, which builds each object, renders a two-second scene
  with `Scene().render()` and no output path (frames are counted, not drawn), and checks geometry
  (centroids, eye points, door widths, ray-cast rows) numerically.
- The dependency order is `style` → `figures` → `world`, `sight`, `diagram`, `chroma`, `lineland`,
  `pointland` → `cards` → `space` → `scene`. A module calls a sibling only inside a function
  (`Crowd.dots` builds a `chroma.Populace`, `Monarch.ring_back` a `diagram.rings`). `music` and
  `sfx` depend only on `numpy` and `ManimGX`.

### 11.2 `flatland/style.py`

```python
GROUND, LIFT, EDGE, EYE, STONE, GOLD, PEARL, FOG, LINE_VOID, POINT_VOID, SPACE_VOID: m.ManimColor
JEWELS: dict[str, m.ManimColor]   # vermilion cobalt emerald gold violet crimson
ABBOTT: dict[str, m.ManimColor]   # orange purple somber_black red white blue mauve ultramarine
                                  # gamboge burnt_umber vermilion
BILL: dict[str, m.ManimColor]     # red green
SPACE: dict[str, object]          # key fill ambient pearl card tesseract: ManimColor; ceramic: tuple
CITY, TOWN, STREET, HOUSE, ROOM, CLOSE, DETAIL, LINE, POINT: float   # 1200 160 30 22 14.222 4.8 1.6 6.4 4.0

@dataclass(frozen=True)
class Level:                      # one row of bible § 1.2
    name: str; width: float
    edge: float; iso: float; woman: float; wall: float; roof: float; partition: float   # px
    glow_scale: float             # multiplies glow widths; 0 means no glow
    lite: bool                    # glow uses GLOW_LITE
    eyes: bool                    # eyes drawn

LEVELS: tuple[Level, ...]         # city town street house room close detail

@dataclass(frozen=True)
class Shot:
    width: float                  # frame width in units
    @property
    def height(self) -> float     # width * 9 / 16
    @property
    def upx(self) -> float        # height / 1080: units per master pixel
    def sw(self, px: float) -> float      # stroke width for px pixels: px * height / 10.8
    def fs(self, size: float) -> float    # Typst font size for `size` on an 8-unit frame: size * height / 8
    def u(self, px: float) -> float       # a length in units: px * upx
    @property
    def level(self) -> Level      # the LEVELS row nearest by |log(width / row.width)|

def shot() -> Shot                # the current shot; Shot(ROOM) until set
def set_shot(width: float) -> Shot

GLOW = ((21, 0.05), (15, 0.08), (11, 0.085), (8, 0.08), (5, 0.08))   # px, opacity; outermost first
GLOW_LITE = ((14, 0.06), (6, 0.12))
WOMAN_GLOW = ((18, 0.05), (10, 0.09), (5, 0.16)); WOMAN_GLOW_LITE = ((14, 0.06), (6, 0.14))
GLOW_GAINS = {"people": (1.0, 1.0), "gold": (1.0, 1.4), "pearl": (1.25, 1.2), "iso": (0.7, 1.0)}
GLOW_COLORS: dict[str, m.ManimColor]      # people gold pearl iso
def glow_layers(kind: str = "people", *, lite: bool = False, shot: Shot | None = None
                ) -> list[tuple[float, float]]
    # (stroke_width, opacity) pairs for the shot's level, outermost first; [] at CITY
def glow_bands(bands: Sequence[tuple[float, float]], leaves: int
               ) -> tuple[tuple[float, float], list[tuple[tuple[float, float], tuple[float, float]]]]
    # the bands on three leaves (Appendix C ruling 2): the inner band, then (back, front) pairs

class Z:
    GROUND = -100; MAP = -30; INANIMATE = -20; RAIN = -15; UNDER = -10; FIGURE = 0; HERO = 2
    OVER = 5; FOG = 8; STRIP_BACK = 20; STRIP = 21; HUD = 22; DAGGER = 23; CARD = 30

FONT = "New Computer Modern"; LEADING = 1.35; APOSTROPHE = "’"
def text(s: str, size: float = 36, *, italic: bool = False, smallcaps: bool = False,
         tracking: float = 0.0, color: m.ManimColor = STONE, opacity: float = 1.0,
         shot: Shot | None = None) -> m.Typst
def text_lines(rows: Sequence[str], size: float = 36, *, align: str = "center",
               leading: float = 1.35, **text_kw) -> m.VGroup
@dataclass(frozen=True)
class Run:                        # one run of a mixed line
    text: str; italic: bool = False; smallcaps: bool = False; tracking: float = 0.0; bold: bool = False
def rich(runs: Sequence[Run | str], size: float = 36, *, color: m.ManimColor = STONE,
         opacity: float = 1.0, shot: Shot | None = None) -> m.Typst
def escape(s: str) -> str; def styled(markup: str, italic=False, smallcaps=False, tracking=0.0) -> str
def preamble(leading: float = 1.35) -> str
class StyledPath(m.VMobject):     # px; restroke(shot=None) -> StyledPath
class StyledDashed(m.DashedLine): # px, on, off; restroke(shot=None) -> StyledDashed
def polyline(points: Sequence[np.ndarray], *, px: float, color: m.ManimColor = STONE,
             shot: Shot | None = None) -> StyledPath
def dashed(a: np.ndarray, b: np.ndarray, *, px: float = 1.5, color: m.ManimColor = STONE,
           on: float = 6.0, off: float = 6.0, shot: Shot | None = None) -> StyledDashed
def p(x: float, y: float, z: float = 0.0) -> np.ndarray     # a point
def HARD(t: float) -> float       # a step rate function: 0 at 0, 1 after (`FlatMixin.cut_now`)
```

- `text` sets `#set text(font: "New Computer Modern", ...)` in the `Typst` preamble, escapes `#`,
  `*`, `_`, `$`, `[`, `]`, `<`, `>`, `@`, `\`, backticks, `~`, and a line-start `=`, `-`, `+`, `/`,
  and `1.`, keeps `\n` as line breaks, and raises `ValueError` for sizes under the floors of bible
  § 7.2. Its font size is `shot.fs(size)`. `escape` sets a straight apostrophe between two
  letters or digits as ’ (`Typst`'s smart quotes curl the rest), so "the Square's view" and "the
  Square’s view" give the same glyphs; ² and ³ are New Computer Modern's own, set smaller and
  raised ("3² = 9").
- `text_lines` sets every row in one `Typst` call (baselines exactly `leading` sizes apart; its rows
  are groups of glyphs; `Typst` sets ligatures, so "fi" is one glyph). `rich` sets one line that
  mixes roman, italic, and small caps.
- `polyline` and `dashed` return styled paths; `dashed` uses `DashedLine` with
  `dash_length = shot.u(on)` and `dashed_ratio = on / (on + off)`.

### 11.3 `flatland/figures.py`

```python
WALK, STROLL, HURRY, MARCH, MILL, GLIDE = 1.0, 0.6, 2.0, 1.4, 0.4, 0.5   # u/s
TURN, MIN_TURN = np.pi / 2, 0.4                             # rad/s, s
DASH_ON, DASH_OFF, HYPOTHETICAL_PX = 6.0, 6.0, 1.5          # bible § 1.4's dashed outline, px
SWAYS: dict[str, tuple[float, float]]   # tick (1.0 Hz, 8°), undulation (0.6, 10°), copy (1.0, 7°)
DEFAULT_MIX: dict[str, float]           # Crowd.random's classes (bible § 3's ranks)

class Viewer(Protocol):                 # whatever can look: a Figure, sight.Eye
    def eye_point(self) -> np.ndarray: ...
    @property
    def heading(self) -> float: ...

@dataclass(frozen=True)
class Look:                             # what a figure's paint is computed from (replaced, never changed)
    glow: str = "people"; glow_color: m.ManimColor | None = None; gain: float = 1.0
    luster: float = 1.0; eye: float = 1.0; dim: float = 0.0; visible: float = 1.0
    lite: bool = False; shot_width: float = ROOM; scale: float = 1.0; firm: float = 1.0
    shade: float = 0.0; hypothetical: bool = False; hyp_eye: bool = False

class PivotRing(m.Mobject):             # the never-drawn ring of points: its box center is the centroid
    def __init__(self, center: np.ndarray, radius: float, count: int = 16, phase: float = 0.0) -> None

class Figure(m.Group):
    """A Flatlander. Family: [0] glow (aura copies of the body; one when lite), [1] body, [2] eye
    (one dot: fill the core, stroke the halo), [3] pivot ring (`PivotRing`: centrally symmetric
    about the centroid and enclosing the figure, so the bounding-box center that move_to,
    get_center, Rotate and .animate.rotate use is the centroid; its first point lies on the
    heading)."""
    title: str          # "the Square": labels and the sight strip's label
    kind: str           # "regular" "isosceles" "woman" "priest" "irregular" "section"
    look: Look
    dim: _Dim           # the int 3 ManimGX reads, and a method: fig.dim(0.5); also .animate.dim(k)
    def __init__(self, body: m.VMobject, eye_at: np.ndarray | None, *, heading: float,
                 glow: str = "people", lite: bool = False, title: str = "",
                 z: int = Z.FIGURE, scale: float = 1.0) -> None
    @property
    def heading(self) -> float                  # radians, center to front
    def centroid(self) -> np.ndarray
    def radius(self) -> float                   # farthest vertex from the centroid
    def front(self) -> np.ndarray
    def eye_point(self) -> np.ndarray
    def vertices(self) -> np.ndarray            # (k, 3), counterclockwise from the front vertex
    def side_colors(self) -> list[m.ManimColor] # a painted figure's colors clockwise from the eye; []
    def seen(self) -> "sight.Sightable"         # what a viewer sees of it (bible § 4.2)
    def restroke(self, shot: Shot | None = None) -> Self
    def set_glow(self, kind_or_color: str | m.ManimColor, gain: float = 1.0) -> Self
    def set_luster(self, k: float = 1.0) -> Self
    def set_eye(self, brightness: float = 1.0) -> Self
    def hypothetical(self, *, eye: bool = False) -> Self   # a new, dashed STONE copy (bible § 1.4)
    def inside(self, *, color: m.ManimColor | str = EDGE, opacity: float = 0.12,
               follow: bool = True) -> m.VMobject      # a fill-only copy; follow: an updater
    # animations
    def appear(self, run_time: float = 0.8) -> m.Animation
    def vanish(self, run_time: float = 0.8) -> m.Animation
    def turn_to(self, heading: float, *, speed: float = TURN) -> m.Animation
    def turn_by(self, angle: float, *, speed: float = TURN) -> m.Animation
    def face(self, target: np.ndarray | m.Mobject, *, speed: float = TURN) -> m.Animation
    def walk_to(self, target: np.ndarray | m.Mobject, *, speed: float = WALK, turn: bool = True,
                end_heading: float | None = None) -> m.Animation
    def walk(self, path: Sequence[np.ndarray], *, speed: float = WALK) -> m.Animation
    def feel(self, other: "Figure", *, corner: int | None = None, hold: float = 0.6,
             sound: bool = False) -> m.Animation
    def feel_round(self, circle: "Figure", *, run_time: float = 3.0, fraction: float = 1.0,
                   ccw: bool = True, sound: bool = False) -> m.Animation
    def speak(self, rings: int = 2, *, reach: float = 0.9,
              color: m.ManimColor | str | None = None) -> m.Animation
    def eye_to(self, brightness: float, *, run_time: float = 0.5) -> m.Animation
    def luster_to(self, k: float, *, run_time: float = 0.5) -> m.Animation
    def look_to(self, *, eye: float | None = None, luster: float | None = None,
                gain: float | None = None, dim: float | None = None,
                run_time: float = 0.5) -> m.Animation
    def grow(self, factor: float, *, about: np.ndarray | None = None,
             run_time: float = 1.0) -> m.Animation
    def reshape(self, vertices: Sequence[np.ndarray], *, run_time: float = 0.8) -> m.Animation
    def flex(self, duration: float, *, amplitude: float = 0.04, hz: float = 0.6,
             decay: bool = False, seed: int = 0) -> m.Animation
    def wobble(self, amount: float = 0.06, *, run_time: float = 1.0, seed: int = 0) -> m.Animation
    def weep(self, *, drops: int = 1, run_time: float = 1.5) -> m.Animation
    def keep_facing(self, target: "Figure" | np.ndarray, *, speed: float = TURN
                    ) -> m.Animation                   # instant: starts an updater
    def stop_facing(self) -> m.Animation               # instant
    def speaking(self, *, interval: float = 0.8) -> m.Animation   # instant: starts an updater
    def quiet(self) -> m.Animation                     # instant
    def shatter(self, *, at: np.ndarray | Callable[[], np.ndarray] | None = None, seed: int = 0,
                sound: bool = False) -> m.Animation
    def transfix(self, victim: "Figure", *, sound: bool = False) -> m.Animation

class Regular(Figure):
    def __init__(self, n: int, *, R: float = 0.5, heading: float = np.pi / 2, **kw) -> None
class Isosceles(Figure):
    def __init__(self, angle: float = 2.6, *, side: float = 1.0, heading: float = 0.0, **kw) -> None
    angle: float        # degrees, the "brain" (§ 5)
    side: float
    @property
    def base(self) -> float                     # 2 * side * sin(angle / 2)
    def angle_to(self, angle: float, *, side: float | None = None, pivot: str = "apex",
                 run_time: float = 1.0) -> m.Animation   # pivot "apex", "centroid" or "base"
class Woman(Figure):
    SHADE_FROM: float = 0.3
    def __init__(self, length: float = 1.0, *, heading: float = 0.0, **kw) -> None
    def back(self) -> np.ndarray
    def sway(self, duration: float, *, style: str = "tick",
             amplitude: float | None = None) -> m.Animation
    def swaying(self, style: str = "tick", amplitude: float | None = None, *, ramp: float = 0.4,
                seed: int = 0) -> m.Animation          # instant: starts the sway's updater
    def still(self, *, ramp: float = 0.4) -> m.Animation   # instant: ramps the sway out
    def unsway(self) -> Self                           # at once: stands her as she stood
    def shade_ends(self, amount: float, *, run_time: float = 1.5) -> m.Animation
    def walk_to(self, target: np.ndarray | m.Mobject, *, speed: float = WALK,
                sway: str | None = "tick", **kw) -> m.Animation
    def walk(self, path: Sequence[np.ndarray], *, speed: float = WALK,
             sway: str | None = "tick") -> m.Animation
    def peace_cry(self, duration: float, *, rings: bool = True, hum: bool = False,
                  pan: float = 0.0) -> m.Animation    # procedure
class Priest(Figure):
    def __init__(self, *, R: float = 0.52, sides: int = 600, heading: float = np.pi / 2,
                 **kw) -> None
    sides: int
    def facets(self) -> m.VMobject              # a regular polygon of min(sides, 2000) sides
class Irregular(Figure):
    def __init__(self, vertices: Sequence[np.ndarray], *, front: int = 0, **kw) -> None
    @classmethod
    def perturbed(cls, n: int, *, R: float = 0.5, jitter: float = 0.12,
                  angle_jitter: float = 8.0, seed: int = 0, **kw) -> "Irregular"
    @classmethod
    def wandering(cls, n: int = 24, *, R: float = 0.52, amount: float = 0.06, seed: int = 9,
                  **kw) -> "Irregular"
class Section(Figure):
    """The Sphere where he cuts the plane: a circle of radius sqrt(R² − h²), glow "pearl"."""
    def __init__(self, *, R: float = 0.591, h: float = 0.0, heading: float = np.pi / 2,
                 **kw) -> None
    h: float
    @staticmethod
    def radius_at(h: float, R: float = 0.591) -> float
    def height(self) -> float                   # signed h now, also mid-pass (as drawn)
    def at(self, h: float) -> Self
    def pass_to(self, h: float, *, speed: float = 0.4, run_time: float | None = None
                ) -> m.Animation

class Crowd(m.Group):
    def __init__(self, members: Sequence[Figure]) -> None
    members: list[Figure]                       # property
    @classmethod
    def random(cls, n: int, *, area: tuple[float, float, float, float],
               mix: dict[str, float] | None = None, seed: int = 0, lite: bool = True,
               avoid: Sequence[m.Mobject] = ()) -> "Crowd"
    @classmethod
    def dots(cls, n: int, area: tuple[float, float, float, float], *, opacity: float = 0.5,
             seed: int = 0, px: float = 2.5) -> "chroma.Populace"
    def mill(self, duration: float, *, reach: float = 1.5, seed: int = 0,
             sway: str | None = "tick") -> m.Animation
    def drift(self, velocity: np.ndarray, duration: float) -> m.Animation
    def make_way(self, around: np.ndarray, radius: float, *, run_time: float = 1.2) -> m.Animation
    def restroke(self, shot: Shot | None = None) -> "Crowd"

CHARACTERS: dict[str, Callable[..., Figure]]    # the ids of bible § 2.8
CHARACTER_ALIASES: dict[str, str]               # {"counsellors": "counselors"}
def character(cid: str, **overrides) -> Figure
def make(kind: str, **kw) -> Figure
def sway_curve(style: str, duration: float, amplitude: float | None = None,
               seed: int = 0) -> Callable[[float], float]
```

- **Construction.** Regular polygons have vertex 0 at the heading (`RegularPolygon(n,
  start_angle=heading)`); the eye is inset 0.10 u from vertex 0 toward the center. The Isosceles is
  built with its apex at the heading and its centroid at the origin; its eye is 0.05 u inside the
  base on the axis. A Woman is a `Line` from back to front with per-stop opacities (bible § 2.3) and
  `set_sheen_direction` along it; her eye group is the lustrous point. A Priest's body is
  `m.Circle(radius=R)` rotated so its point at angle 0 lies at the heading. Glow layers are copies of
  the body with fill 0, round joints (miter for the Isosceles: § 1.3), widths and opacities from
  `style.glow_layers`, on three leaves (lite: two). The pivot ring has radius (farthest vertex
  from the centroid) + 0.02, stroke 0, fill 0. `scale=` multiplies edge, glow, eye, and the eye's
  inset (a figure drawn small: s00's byline square, `character("square", R=0.22, scale=0.44)`);
  every Flatlander keeps `scale=1.0`.
- **Never** call `set_opacity` on a figure (it would fill the ring and the glow); use `appear`,
  `vanish`, `dim`, `eye_to`, `luster_to`, `look_to`. `Figure.dim` is a callable int: `fig.dim(0.5)`
  dims, `fig.animate.dim(0.3)` tweens it, `fig.dim == 3` stays true for `ManimGX`; never assign it.
  In per-frame code use `fig.centroid()` and `fig.heading`.
- **Motion.** Each motion is one tween (`_Track`), planned from the figure as it is when the
  animation begins. `turn_to` rotates about the centroid through the shorter way, `run_time =
  max(MIN_TURN, |Δ| / speed)`. `walk_to` turns to the direction of travel (if `turn`), then moves in
  a straight line at `speed` (`smooth` easing for legs under 2 u, `linear` with 0.3 s ease ends
  otherwise), then turns to `end_heading`. `walk` chains `walk_to` along the path in one tween.
  Women's motions are keyframed (at most 20° a key). Choreographed motions keep the figure's z (a
  figure lying in Space walks in its own plane; vertical motion is a shift). Two motions of one
  figure begun together add their displacements; a motion begun later stops an earlier one
  (`ManimGX`): chain motions with `walk(path)` or separate plays, and never put `grow` and a walk of
  one figure in one play. `face(figure)` turns to the target's centroid where it is when the turn
  begins; its run time is planned when written (at least 0.4 s).
- **Looks.** `eye_to`, `luster_to`, `look_to`, `shade_ends`, and the eye a speech brightens are one
  tween class; begun while another tween moves the figure they wait and land at once when that
  motion ends (they never stop it). Luster multiplies the glow's opacities by 1 + 2(k − 1).
  `seen()` reads the luster, the shaded ends, and the side colors the figure shows during a tween,
  so the strip follows a look change or a paint frame by frame. A figure tween that met another on
  the figure repaints it from its look when the last of them ends.
- `feel`: glide to contact (the feeler's front vertex onto `other`'s vertex nearest the feeler's
  front, or `corner`, fixed when written), a contact ring, hold, withdraw (bible § 2.7). `feel`,
  `feel_round`, and `transfix` read both figures when they begin and keep the contact at the moment
  the call timed (a feeler that walked up earlier in the line waits, then glides in at 0.5 u/s).
  `feel_round` runs the contact round a circle's rim from his eye (`fraction` stops partway and
  leaves the feeler in contact; a whole circuit withdraws 0.3 u; `ccw=False` clockwise); a whole
  circuit needs R + 1.0 u of room round the Sphere's section.
- `speak`: `rings` rings from the eye point where it is when the speech begins (ruling 25), radius
  0.1 to `reach` in 1.1 s at 0.30, 0.25 s apart, `color` tinting them, at `Z.UNDER`; a dim eye comes
  up to 1.0 in 0.3 s. Introduced and removed.
- `shatter`: bible § 2.7; the fragments are made when they appear, from the figure as it then is
  (its place, its colors); `at` is a point or a function read then; the figure is removed from the
  scene at the end (take it out of any group first). `transfix` drives the apex 0.1 u in, then
  shatters the victim there. Built-in sounds (`feel`, `feel_round`, `shatter`, `transfix`) are
  silent unless `sound=True` (ruling 2); `peace_cry(hum=True)` adds the hum.
- `hypothetical()`: a new figure of the same class, kind, corners, pivot ring, and heading, its
  outline `STONE`, dashed 6 px on 6 px off at 1.5 px, no glow, no fill; the eye hidden (or a
  `STONE` dot with `eye=True`); it walks, turns, grows, reshapes, shatters (into dashed pieces), and
  is drawn by `m.Create`; its `seen()` is empty (wrap it in `sight.Thing` to show it). Three drawn
  leaves. `Section.hypothetical()` is a dashed circle that still passes.
- `grow` scales the geometry about the centroid or `about`, keeping stroke, glow, the eye's size
  and inset; `R`, `side`, `length` update when it ends. `reshape` moves the corners (counterclockwise
  from the front vertex; clockwise lists are turned round) and leaves `kind` "irregular", or
  "regular" when the corners are regular (the class does not change); it refuses a Woman, a
  Circle, or the Section. `Isosceles.angle_to` keeps the apex by default; at 60° the figure takes the
  Equilateral's edge and glow. `flex` sways each corner on a seeded sine and returns exactly
  (`decay=True` firms the edge by 20 % for good, `look.firm`); `wobble` is one cycle of it. `weep`:
  `EYE` drops of 0.025 u × scale slide 0.12 u toward the back and fade, 0.35 s apart.
- Behaviors that run across lines (`Woman.swaying`/`still`, `keep_facing`/`stop_facing`,
  `speaking`/`quiet`) are instant animations that start or end a dt updater; while one runs, every
  play is frame by frame; `clear_shot` ends them (a kept swaying Woman is stood straight first).
  A Woman's walks add no sway while she is `swaying`. `inside(follow=True)` is an updater too.
- `Section.pass_to(h)`: a tween whose radius follows `sqrt(R² − h(t)²)` for h moving linearly at
  `speed` from his height when it begins (at a speed, its run time is measured from where the
  pass written before it ends); a pass that crosses h = 0 is two tweens in a `Succession`; the
  radius never goes below 0.002 and the figure is transparent at |h| ≥ R. `height()` reads the
  pass's drawn progress, so a side view's updater agrees with the plan.
- `Crowd.random`: kinds drawn from `mix` (default `DEFAULT_MIX`, by § 3's ranks), placed at least
  0.4 u apart (enclosing circles) and clear of `avoid`. `mill`: each member walks to a free point
  within `reach`, turning first; pure tweens. `Crowd.dots`: a distant crowd as a `chroma.Populace`
  of `EDGE` dots `px` across at every width (bible § 13.2, rule 5).
- `make(kind)` kinds: `woman`, `girl`, `soldier`, `workman` (4°), `degraded` (0.65°),
  `specimen:<degrees>`, `police_low`, `police_good`, `police_cheap`, `servant`, `page`, `tradesman`,
  `square`, `pentagon`, `hexagon`, `polygon:<n>`, `priest`, `chief_circle`, `irregular:<n>`.
  `CHARACTERS["counselors"]` is one Counselor (ruling 24; `"counsellors"` an alias).
- Internals `chroma` relies on (kept): `Figure._pieces`, `_painted_kind`, `_piece_leaves()`,
  `_piece_auras()`, `_apply_look()`, `_aura_count(lite)`, `_glow_color()`, `look`, `_edge_key`,
  `Priest._facet(on)`, `Woman.back()`, `DEFAULT_MIX`.

### 11.4 `flatland/world.py`

```python
class Sketch(m.Group):                  # a styled group: restroke(shot=None) restrokes its parts
class Lines(m.VMobject):                # styled polylines in one path
    def __init__(self, polylines: Iterable[Sequence], *, role: str = "wall",
                 color: m.ManimColor | None = None, opacity: float = 1.0, px: float | None = None,
                 shot: Shot | None = None, dash: tuple[float, float] | None = None) -> None
                                        # role: "roof" "wall" "partition" (bible § 1.2)

class Ground(m.Group):
    def __init__(self, *, lift: float = 8.0, seed: int = 1884) -> None   # bible § 1.5
    flat: m.ManimColor | None           # the flat color fade_to set; None while the lift shows
    def fit(self, width: float) -> Self
    def tint(self, color: m.ManimColor, amount: float = 1.0, *, run_time: float = 1.0) -> m.Animation
    def untint(self, *, run_time: float = 1.0) -> m.Animation
    def fade_to(self, color: m.ManimColor | None = None, *, run_time: float = 2.0) -> m.Animation
    def restore(self, *, run_time: float = 1.0) -> m.Animation

class _Doors:                           # every House, Building, Hall and cell
    def door(self, which: str | int | None = None) -> np.ndarray            # the gap's middle
    def doorway(self, which: str | int | None = None) -> tuple[np.ndarray, np.ndarray]
    def outside(self, which: str | int | None = None, *, distance: float = 0.8) -> np.ndarray
    def inside(self, which: str | int | None = None, *, distance: float = 0.8) -> np.ndarray
    def shut(self, which: str | int | None = None, *, run_time: float = 0.3) -> m.Animation
    def open(self, which: str | int | None = None, *, run_time: float = 0.3) -> m.Animation
    def lock(self, which: str | int | None = None, *, run_time: float = 0.3) -> m.Animation
    def unlock(self, which: str | int | None = None, *, run_time: float = 0.3) -> m.Animation
    def is_shut(self, which: str | int | None = None) -> bool
    def is_locked(self, which: str | int | None = None) -> bool

class House(_Doors, Sketch):
    """Bible § 3.1. Family: [0] roof, [1] walls, [2] jambs, [3] shut doors and lock dots."""
    def __init__(self, center: np.ndarray, *, R: float = 3.5, sides: int = 5, dashed: bool = False,
                 side: float | None = None, men_door: float = 1.4, women_door: float = 0.4,
                 label: str = "") -> None       # sides 5, 4 (on a side) or 3 (vertex North)
    R: float
    center: np.ndarray                  # property: where the house now stands (= center_point)
    def vertices(self) -> np.ndarray    # the k corners (a pentagon: N, W, SW, SE, E)
    def restroke(self, shot: Shot | None = None) -> Self
    def seen(self) -> "sight.Sightable" # luminance 0.45; STONE, a painted side in its color

class PlanHouse(House):                 # bible § 3.2's plan at any R (with ruling 9), no cupboard
    def __init__(self, center: np.ndarray, *, R: float | None = None, men_door: float = 1.4,
                 women_door: float = 0.4) -> None
    ROOMS, DOORS, WALLS, LABELS: ClassVar[dict]; R_REF: ClassVar[float] = 6.0
    scale_factor: float                 # R / R_REF
    def room(self, name: str) -> np.ndarray                 # world point of an anchor
    def apartment_heading(self) -> float                    # along the Wife's apartment to its mouth
    def labels(self, *rooms: str) -> m.VGroup               # small caps, 0.75 u below each anchor
class SquareHouse(PlanHouse):
    """Bible § 3.2, R 6.0, at the town's place "square_house" unless told otherwise. Family:
    [0] roof, [1] walls, [2] jambs, [3] shut doors and lock dots, [4] partitions, [5] cupboard."""
    def __init__(self, center: np.ndarray | None = None) -> None
    cupboard: "Cupboard"
    MOMENTS: ClassVar[tuple[str, ...]] = ("s15", "s16", "s18", "s20", "s21")
    def household(self, moment: str = "s18") -> dict[str, Figure]
class NobleHouse(PlanHouse):            # a Circle's house (s09, s10)
    def __init__(self, center: np.ndarray, *, R: float = 7.0) -> None
def family_house(center: np.ndarray, *, R: float = 4.5, family: str = "hexagon", seed: int = 0,
                 lite: bool = True) -> tuple[PlanHouse, dict[str, Figure]]

class Cupboard(Sketch):
    def __init__(self, at: np.ndarray) -> None
    frame_lines: Lines; door: Lines; lock: m.Dot; boxes: Sketch; tablets: Sketch
    def open(self, *, angle: float = np.pi / 2, run_time: float = 0.8) -> m.Animation
    def close(self, *, run_time: float = 0.8) -> m.Animation
    def take(self, item: m.Mobject) -> m.Mobject             # out of its group, before a FadeOut
    def free_spot(self, radius: float, *, near: np.ndarray | m.Mobject | None = None
                  ) -> np.ndarray | None

class Apartment(Sketch):
    mouth: np.ndarray; anchor: np.ndarray                    # properties
    def doorway(self) -> tuple[np.ndarray, np.ndarray]
def apartment(mouth: np.ndarray, heading: float = 0.0, *, length: float = 1.3,
              depth: float = 0.45) -> Apartment             # heading: from the mouth into the room

class Building(_Doors, Sketch):         # family: [0] walls, [1] jambs, [2] shut doors, then parts
    center: np.ndarray                  # property
    doorways: list[tuple[np.ndarray, np.ndarray]]            # property
    gate: tuple[np.ndarray, np.ndarray]                      # property: door "gate", else door 0
    def shut_gate(self, *, run_time: float = 0.5) -> m.Animation
    def open_gate(self, *, run_time: float = 0.5) -> m.Animation
class Hall(Building):                   # a lecture hall of the University
    def __init__(self, center: np.ndarray, *, key: str, R: float, toward: float,
                 width: float = 1.6) -> None
    key: str; label: str                # "Sight Recognition", "Mathematics", "Feeling", "Lecture Hall"
    def shut(self, which: str | int | None = "all", *, run_time: float = 0.3) -> m.Animation
    def open(self, which: str | int | None = "all", *, run_time: float = 0.3) -> m.Animation
    def labeled(self, text: str | None = None) -> m.Mobject
class University(Building):
    halls: dict[str, Hall]              # "N" "E" "S" "W"
    def hall(self, key: str) -> Hall
class Cemetery(Building):
    def __init__(self, center: np.ndarray, *, R: float = 40.0, gap_every: int = 10,
                 fill: float = 0.6) -> None
    ROW = 1.5; STEP = 1.2; STONE_LENGTH = 0.6
    stones: m.VMobject; slots: list[np.ndarray]
    def next_slot(self) -> np.ndarray | None
    def add_stone(self, *, run_time: float = 0.8) -> m.Animation
class Hills(Sketch):
    outlines: m.VMobject; caverns: m.VGroup                  # one path per hill
def hills(rect: tuple[float, float, float, float], *, seed: int = 0, mines: int = 3,
          count: int | None = None) -> Hills
def building(shape: str, center: np.ndarray, *, R: float, door_side: str | float | None = None,
             interior: bool = True, **shape_kw) -> Building | House | m.VGroup

@dataclass(frozen=True)
class Place:
    name: str; center: np.ndarray; shape: str; size: float; sections: tuple[str, ...]

class Town:                             # one map; its methods are class methods
    PLACES: ClassVar[dict[str, Place]]  # bible § 3.3
    CITY: ClassVar[tuple[float, float, float, float]] = (-800.0, -500.0, 600.0, 400.0)
    @classmethod
    def place(cls, name: str) -> np.ndarray
    @classmethod
    def lots(cls, rect: tuple[float, float, float, float]) -> list[np.ndarray]
    @classmethod
    def street_points(cls, rect: tuple[float, float, float, float], n: int, *, seed: int = 0,
                      spacing: float = 1.0) -> list[tuple[np.ndarray, float]]
    @classmethod
    def build(cls, rect: tuple[float, float, float, float], *, detail: str = "full",
              skip: Sequence[str] = ()) -> m.VGroup             # .places; "plan": .women_doors
    @classmethod
    def building(cls, name: str) -> m.VGroup

TOWN: Town
class Tree(Sketch): ...
def tree(base: np.ndarray, *, height: float = 3.0, branches: int = 6, seed: int = 0) -> m.VGroup

class Rain(m.VMobject):
    def __init__(self, *, area: tuple[float, float, float, float] | None = None,
                 density: float = 0.5, speed: float = 9.0, length: float = 0.5,
                 blockers: Sequence = (), seed: int = 0, frame: m.Mobject | None = None) -> None
    def start(self, *, sweep: bool = False) -> Self                 # updater (a flow)
    def stop(self, *, drain: bool = False) -> Self
    def begin(self, *, sweep: bool = True, run_time: float = 0.1) -> m.Animation   # updater
    def end(self, *, drain: bool = True, run_time: float = 0.1) -> m.Animation

def compass(*, size: float = 1.0) -> m.VGroup                 # for the screen layer
class FogWash(m.ImageMobject):
    def __init__(self, area: tuple[float, float, float, float], *, opacity: float = 0.08,
                 seed: int = 6, margin: float | None = None) -> None
    MARGIN: ClassVar[float] = 0.0
    def drift(self, duration: float, *, velocity: np.ndarray | None = None) -> m.Animation
    def roll_in(self, *, run_time: float = 3.0) -> m.Animation
def south_field(area: tuple[float, float, float, float], *, spacing: float = 2.0,
                gain: float = 1.0) -> m.VGroup

class HourGlass(Sketch):
    def __init__(self, at: np.ndarray, *, size: float = 0.8, top: float = 1.0) -> None
    def turn(self, *, run_time: float = 1.2) -> m.Animation        # turned "Northward" (§ 15)
    def run(self, duration: float, *, fraction: float = 1.0) -> m.Animation   # sand falls south
    def flow(self, seconds: float, *, fraction: float | None = None) -> Self   # updater
    def stop(self) -> Self
    def neck(self) -> np.ndarray

class Tablet(Sketch):                   # a tablet is a Line (§ 11, § 21, § 22)
    marks: m.VGroup; base: Lines
    def write(self, i: int, mark: Sequence[float], *, run_time: float = 0.6) -> m.Animation
    def rewrite(self, i: int, *marks: Sequence[float], run_time: float = 0.8) -> m.Animation
    def erase(self, *, run_time: float = 0.6) -> m.Animation
    def pulse(self, i: int, *, gain: float = 1.6, run_time: float = 0.5) -> m.Animation
    def seen(self) -> "sight.Sightable"
def tablet(center: np.ndarray, *, length: float = 1.2, angle: float = 0.0,
           marks: int | Sequence[Sequence[float]] = 9, seed: int = 0, bundle: int = 0) -> Tablet
class Prop(Sketch): ...
def prop(kind: str, at: np.ndarray, *, heading: float = np.pi / 2, size: float | None = None,
         color: m.ManimColor | None = None) -> Prop      # "baton" "crown" "pencil" "gun" "pigment"
```

- **Doors.** `which=None` is the default door ("men" for a house, 0 for a building, "inner" for a
  hall); `shut("all")` and `open("all")` act on every door. A shut door is a 1.5 px line across
  the gap; a lock adds a dot (radius 0.022 u, `STONE`) 0.05 u from the door's second end and
  0.035 u inside (in the room, or in the house for the outer doors). `run_time=0` applies at once
  (a set built shut); each call records the door's state as written, so calls chained in one play
  build on each other. Shut doors are seen by the strip, open gaps are not; an opened door keeps
  its line at opacity 0 (dim a house's parts, not the whole house). SquareHouse door names (§ 3.2):
  `men`, `women`, `study`, `bedroom`, `study_bedroom`, `son_1` to `son_4`, `grandson_1`,
  `grandson_2`, `wife`, `daughter`, `kitchen`, `cellar_trap`; a room's name also names its one door
  (`"wife_apartment"` is `"wife"`), and `"men_door"`, `"women_door"` the outer doors. NobleHouse:
  `men`, `women`, `study`, `nursery`, `kitchen`, `passage` (the Women's passage's mouth), `wife`,
  `daughter`; no door of the Hall.
- `House(sides=4)` stands on a side (the antiquarian's, § 2), `sides=3` is a triangle vertex North,
  `side=` gives the side's length instead of `R`, `dashed=True` is a hypothetical house (bible
  § 1.4: `STONE` dashed, no jambs, not seen). A door is at most 0.85 of its wall. `House.center`,
  `Building.center`, and `Hall.center` are properties (they shadow `Mobject.center()`: write
  `move_to(m.ORIGIN)`).
- `SquareHouse.household(moment)`: one figure per key for "s15", "s16", "s18", "s20" (as "s18",
  the Page back in the scullery; no "square", no "wife"), and "s21" (Sons, Grandsons, the Daughter,
  the Wife in her apartment facing its mouth, the servants, the Page; no policemen, no "square").
  The servants and the Page are placed by tested fit. `NobleHouse` anchors: "hall", "study",
  "nursery", "kitchen", "women_passage", "wife_apartment", "daughter_room" (the rooms' middles),
  "men_door", "women_door". `family_house` puts a family in a plan scaled to R ("triangle",
  "square", "pentagon", "hexagon", "polygon:n"; the father is "neighbor" for "hexagon"), every
  figure lite and clear of the walls.
- `Cupboard.open(angle=)`: from § 17 on pass `angle=60 * DEG` (the empty glass below it);
  `run_time=0` opens at once. `free_spot(0.09)` fits south of the boxes. `take(item)` takes a
  tablet or a box out of the cupboard's groups (a `FadeOut` of a nested member would make `ManimGX`
  take the whole house out of the scene and re-add its parts).
- `building(shape)` shapes and doors (width): "hall" 24-gon, "n" "e" "s" "w" (6.0); "chamber"
  12-gon, "s" (2.0), and "n" when R ≥ 10; "school" hexagon, "s" (1.6) also "men"; "hospital"
  heptagon, "s" (2.4) also "gate"; "gymnasium" 16-gon, "w" (1.6) also "gate", `.cots` (nine, ring of
  7 u, 10° off the axes), and `.cot_centers`; "asylum" hexagon, "s" (2.0); "manufactory" octagon, "s"
  (1.4); "theater" decagon, "s" (1.4), `.stage` (10 u, 0.48 R north of the center); "palace"
  12-gon, "s" (2.4), "inner" (1.6); "prison" triangle, "s" (3.0), `.closed_cells` (those that fit),
  `.cells` (`door_cells=`); "cell" pentagon, no door, or `door="NE"` (1.1 u, shut at the start);
  "university" octagon, "s", "w" (4.0), "exam" (1.6), `.halls`; "barracks" ("barracks",
  "magazine", 2.0); "cemetery" (a `Cemetery`); and "house", "square_house", "noble_house",
  "ranks", "hills", "remote". Door names are the sides' compass keys ("s", "ne"; "S", "south", and
  "north-east" resolve), a role, or an index (0 the main door). `door_side=` puts the main door in
  the middle of the side whose outward normal is nearest it (default South); `doors=[...]` lays
  several; `door_width=` sets them; `interior=False` draws outline and doors only (icons).
- `Town.build(detail="full")` returns `House` objects and buildings; `"plan"` returns every house
  in the rectangle as three leaves (roofs; walls with the Men's doors' jambs; `.women_doors`, the
  Women's doors' jambs) for any number of houses; `"blocks"` returns block outlines for CITY (the
  whole city at 34 fps against 6.9 fps for "plan"). `skip=` leaves named places out; `.places`
  holds the named places' buildings by name ("plan": only those that are not houses). Lots are
  deterministic from the grid of bible § 3.3; special places replace the lots they cover.
  `Town.PLACES` keys: "hall", "chamber", "ranks", "prison", "university", "square_house",
  "neighbor_house", "circle_house", "chromatistes_house" ((−306, 152), a House of R 6.0, its lots
  left out at every detail), "theater", "palace", "market", "school", "isosceles_hospital",
  "regular_hospital", "gymnasium", "cemetery", "asylum", "barracks", "manufactory", "city",
  "hills", "plain", "south", "remote". `street_points` gives points on the streets' center lines
  with each street's heading, at least `spacing` apart and 1 u clear of special places.
- `Cemetery`: stones 0.6 u long and 1.2 u apart in rows 1.5 u apart (s11 LR11; bible § 3.3's
  1.2 u is the stones' spacing), laid row by row from the north, every tenth place empty, the last row 60 % filled. `hills`: wavy outlines in staggered
  rows, `mines` caverns and shafts, 1.5 px at every width, z `MAP`; `building("hills",
  TOWN.place("hills"), R=700)` is seven hills over y 700 to 1400.
- `Ground.fade_to` cross-fades the lift to a flat color (None: `POINT_VOID`) and `restore` brings
  it back; `run_time=0` applies at once; a `tint` begun meanwhile goes under the flat color;
  `clear_shot` keeps it, and the scene's part veils use `Ground.flat`. In a `FlatScene` only.
- `Rain` keeps its streaks in one path; streaks reaching a blocker's roof end there; with
  `area=None` it fills the frame's current area each frame (the scene's `add` gives it the camera
  frame). `begin()` and `end()` start and stop it as a cue's animation. Importing
  `flatland.world` points `ManimGX`'s `subpath_ranges` at a vectorized copy with identical results
  (rain cost 35 ms a frame on stock 0.1.1; negligible with it).
- `FogWash` covers its area and no more (`margin` 0); `drift(duration)` widens the image east by
  what the drift needs when it is written; `roll_in` arrives from the area's edges (eight bands,
  pure tweens). `south_field` arrows lengthen toward the bottom to `gain` times.
- `HourGlass(top=)` is the share of sand in the North bulb; `flow` empties it at a steady rate over
  `seconds` of scene time through lines and pauses (called between lines, like `Rain.start`), and
  removes itself when done; `stop()` leaves the sand where it is.
- `tablet(marks=n)`: n seeded ticks in four brightness bands (at most five leaves); `marks=[(start,
  end, luminance), ...]` one leaf per mark (a dot when start = end); `marks=()` an empty tablet to
  write on (`write`, `rewrite`, `erase`, `pulse` refuse a counted tablet or a bundle);
  `bundle=n` a closed book. The strip sees each mark at its luminance and the bare line at 0.45.
  `prop`: inanimate, 2 px (a pigment 1.5 px), z `INANIMATE`, seen at 0.45 in its color.

### 11.5 `flatland/sight.py`

```python
@dataclass(frozen=True)
class Fog:
    length: float | None = 3.0      # λ in units; None: no fog
    near: float = 1.5               # d₀
FOG_CLEAR, FOG_STREET, FOG_STANDARD, FOG_DENSE: Fog      # bible § 4.2
FOV: float = 2 * np.pi / 3
RAYS: int = 480
BACKING_PX, CURVE_BACKING_PX, CURVE_PX = 130, 347, 130   # the strip's heights (ruling 28)
SAFE_PX, CURVE_SAFE_PX = 180, 392                        # plan action stays above these
ROW_PX, ROW_SAFE_PX = 144, 330                           # row=1 raised by; the safe zone with two

@dataclass(frozen=True)
class Sightable:
    segments: np.ndarray            # (M, 2, 2) end points
    luminance: np.ndarray           # (M, 2) at each end
    rgb: np.ndarray                 # (M, 3) floats in 0..1
    points: np.ndarray              # (P, 6): x, y, luminance, r, g, b (lustrous points)
    @staticmethod
    def empty() -> "Sightable"
    @staticmethod
    def concat(items: Iterable["Sightable"]) -> "Sightable"
    @staticmethod
    def of_lines(segments: np.ndarray, luminance: float = 0.45,
                 rgb: Sequence[float] | np.ndarray = STONE_RGB) -> "Sightable"
    def same_as(self, other: "Sightable | None") -> bool

class Eye:                          # a bare viewer, for diagrams
    def __init__(self, at: np.ndarray, heading: float) -> None
    def eye_point(self) -> np.ndarray; heading: float
    def move_to(self, at: np.ndarray) -> "Eye"; def turn_to(self, heading: float) -> "Eye"
class Thing:                        # a path, or anything with vertices(), made visible to the strip
    def __init__(self, vm: m.VMobject, *, luminance: float = 1.0,
                 color: m.ManimColor | None = None) -> None
    def seen(self) -> Sightable

def brightness(distance: np.ndarray, luminance: np.ndarray, fog: Fog) -> np.ndarray
def luma(rows: np.ndarray) -> np.ndarray
def chords(vm: m.VMobject, *, bend: float = 1e-3, pieces: int = 4) -> np.ndarray
def gather(world: Iterable[object], *, exclude: object | None = None) -> Sightable
def cast(eye: np.ndarray, heading: float, world: Sightable, *, fov: float = FOV, n: int = RAYS,
         fog: Fog = FOG_STANDARD) -> np.ndarray          # (n, 4) RGBA rows, row 0 the viewer's left

class SightStrip(m.Group):          # screen_live; family [0..4] the parts, [5] an invisible mark
    def __init__(self, viewer: Viewer, world: Iterable[object], *, fog: Fog = FOG_STANDARD,
                 fov: float = FOV, n: int = RAYS, label: str | None = None, cone: bool = True,
                 curve: bool = False, row: int = 0) -> None
    rows: np.ndarray                # the last rows computed
    top_px: float                   # the backing's top edge above the frame's bottom, px
    def attach(self, scene: "FlatMixin") -> Self       # into the screen layer; starts the updater
    def detach(self) -> Self
    def show(self, run_time: float = 0.6) -> m.Animation      # procedure
    def hide(self, run_time: float = 0.6) -> m.Animation      # procedure; detaches at its end
    def look_from(self, viewer: Viewer, *, label: str | None = None) -> Self
    def see(self, world: Iterable[object]) -> Self
    def set_fog(self, fog: Fog) -> Self
    def set_backing(self, color: m.ManimColor, *, opacity: float = 0.9) -> Self
    def switch_to(self, viewer: Viewer, *, label: str | None = None,
                  world: Iterable[object] | None = None, fog: Fog | None = None,
                  run_time: float = 0.4) -> m.Animation    # procedure
    def fog_to(self, fog: Fog, *, run_time: float = 1.5) -> m.Animation   # procedure
    def hide_label(self, *, run_time: float = 0.6) -> m.Animation     # procedure
    def show_label(self, *, run_time: float = 0.6) -> m.Animation     # procedure
    def indicate(self, part: str = "curve", *, color: m.ManimColor | None = None,
                 run_time: float = 1.0) -> m.Animation    # procedure: "curve" "line" "label"
    def flash(self, index: int | str | None = None, *, part: str = "curve",
              color: m.ManimColor | None = None, flash_radius: float = 0.1,
              line_length: float = 0.2, num_lines: int = 12, run_time: float = 1.0
              ) -> m.Animation                     # procedure; index a ray, None, "first", "last"
    def freeze_curve(self, *, opacity: float = 0.45) -> "CurveTrace"
    def reference(self, things: Iterable[object] | object, *, viewer: Viewer | None = None,
                  dashed: bool = True) -> "CurveTrace"
    def curve_point(self, index: int | None = None) -> np.ndarray
    def line_point(self, index: int | None = None) -> np.ndarray
    def lit_range(self, floor: float = 0.02) -> tuple[int, int] | None
    def compute(self) -> np.ndarray

class CurveTrace(m.VMobject):       # a world mobject following the strip (its own small updater)
    def opacity_now(self) -> float

class SightCone(m.Group):
    def __init__(self, viewer: Viewer, *, fov: float = FOV, length: float = 2.5) -> None
    def start(self) -> Self; def set_shown(self, k: float) -> Self
    def fade_to(self, k: float, *, run_time: float = 0.6) -> m.Animation
    def restroke(self, shot: Shot | None = None) -> Self

class LineSight(m.Group):           # screen_live; [0] pips (north, south), [1] pip labels,
                                    # [2] the viewer label, [3] an invisible mark
    def __init__(self, viewer: "lineland.Linelander", world: "lineland.LineWorld", *,
                 label: str | None = None, also: Iterable[object] = ()) -> None
    pips: m.Group                   # (north, south), each [glow, core, ring]
    values: tuple[float, float]
    def nearest(self) -> tuple[tuple[object | None, float], tuple[object | None, float]]
    def distances(self) -> tuple[float, float]
    def attach(self, scene: "FlatMixin") -> Self
    def detach(self) -> Self
    def show(self, run_time: float = 0.6) -> m.Animation      # procedure
    def hide(self, run_time: float = 0.6) -> m.Animation      # procedure; detaches
FLASH_SECONDS: float = 0.3; FLASH_MIN_D: float = 1e-4

class StillStrip(m.Group):          # screen_live; [0] backing, [1] line, [2] ticks, [3] label, [4] mark
    def attach(self, scene: "FlatMixin") -> Self; def detach(self) -> Self
    def show(self, run_time: float = 0.6) -> m.Animation      # procedure
    def hide(self, run_time: float = 0.6) -> m.Animation      # procedure
    def swim(self, amplitude_px: float = 40.0, *, period: float = 1.5,
             run_time: float | None = None) -> m.Animation     # procedure
def still_strip(rows: np.ndarray | None = None, *, label: str | None = None,
                backing: bool = False) -> StillStrip
```

- `cast` is pure `numpy` and has the test of bible § 11.1: a lone segment straight ahead fills the
  middle rows; a Square seen corner-on shows the § 6 peak; a Woman end-on shows the lustrous bump.
  It vectorizes rays × segments, takes the nearest hit per ray, interpolates luminance along the
  hit segment, applies `brightness`, then adds the points' bumps where they are not hidden.
- `gather` takes anything with a `seen()` method (`Figure`, `House`, `Tablet`, `Prop`, `Thing`,
  `Monarch`), takes any other path (town paths, buildings, trees, furniture) as inanimate lines
  (0.45, `STONE`), and searches groups recursively; it caches inanimate segments by object id for
  the strip's lifetime (a house is gathered once: a door shut while the strip runs shows from the
  next `see`). **The strip sees only what is in the scene**: a figure not yet added or vanished is
  not seen; inanimate lines gathered once always are.
- `SightStrip` is the strip of bible § 4.1 (three gradient `Rectangle`s, one stop per ray; backing,
  ticks, and label; with `curve=True` the brightness curve above it, ruling 28). Its updater asks a
  figure again whenever its pose, look, or paint changes (a figure's `seen()` reads the look and the
  colors it shows, so a `luster_to`, `shade_ends`, paint, or drain reaches the strip frame by
  frame). Visibility changes are procedures. Point at it with `indicate` and `flash`, never
  `m.Indicate`/`m.Flash` on its parts (the strip puts a tweened part back at its next frame, but a
  stray `Indicate` scales it). `row=1` raises every part 144 px. `switch_to` dims over the first
  half, then `look_from`, `see`, `set_fog` apply; with `label=None` a viewer with a title is named,
  an `Eye` keeps the label (`label=""` clears it). `fog_to` interpolates each ray between the two
  fogs (two casts a frame while it plays). `freeze_curve` and `reference` need `curve=True` and
  return a `CurveTrace` (z 20.5 under the live curve, 21.5 over it; `FadeIn`/`FadeOut` it; 2D only).
- `LineSight` sees Linelanders by `extent()` and plane figures where they touch, cut, or lie on the
  Line (a corner within 1e-4 u is a point): the world's members, `also=` (a `Thing` or a plain path
  lying on the Line), the world's `cutters`, and every plane figure and real Linelander on the
  world's Line in the scene; a vanished Linelander (`visible` 0) and a hypothetical figure are not
  seen. A pip flashes (its ring grows 40 to 80 px in 0.3 s) when the nearest thing that way changes,
  unless things swap within 1e-4 u. `set_opacity(k)` on a pip keeps its glow at a quarter of its
  core. `hide()` detaches; `attach(scene)` again before the next "strip on".
- `still_strip` is the strip's look as a still picture with no updater (s18): built hidden,
  `attach` puts it in the screen layer, `show`/`hide`/`swim` set paint only; never `FadeIn` it.

### 11.6 `flatland/cards.py`

```python
SCREEN: Shot = Shot(8.0 * 16 / 9)   # the screen layer's shot
PAGE_SHOT: Shot = Shot(5.0)         # a frame as wide as the page
MEASURE: float = 12.0               # a section title's measure, u
PAGES: tuple[str, ...]              # half_title title imprint dedication contents contents_1
                                    # contents_2 part_one
class SectionCard(m.Group):         # .part_line .number .rules .title  (bible § 7.3)
    def show(self, run_time: float = 0.6) -> m.Animation
    def hide(self, run_time: float = 0.6) -> m.Animation
class PartCard(m.Group):            # .part .world .epigraph  (bible § 7.4)
    def show(self, run_time: float = 1.2) -> m.Animation
    def hide(self, run_time: float = 1.0) -> m.Animation
class TheEnd(m.Group):              # .letters .clouds .words  (p. 108)
    def dissolve_clouds(self, run_time: float = 4.0, *, seed: int = 0) -> m.Animation
def section_card(section: str) -> SectionCard
def part_card(part: int) -> PartCard
def page(name: str) -> m.VGroup     # front matter in page units (5.0 × 7.8), one member per
                                    # printed line, in reading order
def sheet(*, width: float = 5.0, height: float = 7.8) -> m.VGroup
def turn(sheet: m.Mobject, lines: Sequence[m.Mobject], *, run_time: float = 2.4) -> m.Animation
def quotation(text: str, *, size: float = 52, width: float = 9.0,
              lines: Sequence[str] | None = None, shot: Shot | None = None,
              chars: int | None = None) -> m.VGroup
def official(heading: str, articles: Sequence[str], *, first: int = 1, width: float = 10.0,
             numbered: bool = True, shot: Shot | None = None) -> "Official"   # .heading .articles
def register(title: str, rows: Sequence[tuple[str, str]], *,
             shot: Shot | None = None) -> "Register"   # .title .rule .rows
def certificate(word: str = "", *, width: float = 1.3, shot: Shot | None = None) -> m.VGroup
def speaker_label(label: str, *, shot: Shot | None = None) -> m.Typst
def dagger(*, shot: Shot | None = None) -> m.Typst
def the_end() -> TheEnd
def credits() -> "Credits"          # bible § 7.6, built from cast.CAST
```

- `section_card` takes the title from the line file (`lines.load(section).title`: the section's
  own heading, in American spelling, exactly what the narrator reads) and the Part from the section
  number (§ 1 to § 12 Part I, § 13 to § 22 Part II). It wraps a long title (§ 14, 16, 19, 21, 22)
  into two or three balanced lines within 12.0 u, dropping from size 76 in steps of 4 to 60 only if
  needed (§ 19 uses 72), never abbreviated; the lower rule lies as far below the title's ink as the
  upper rule above it (ruling 29).
- `quotation` breaks lines at word boundaries to `width` and at most `chars` (the scene's
  `quote` passes 40) characters a line, refuses more than two lines; `lines=` chooses the break.
- `official` numbers articles from `first` ("1.", "2.", ...; Law 3 alone is `first=3`; `numbered=
  False` for a proclamation's single clause), breaks lines at word boundaries to `width`, and keeps
  the book's wording exactly. `register` sets two columns under a small-caps title with a `STONE`
  rule (the register of brains, § 3, § 5).
- `shot=` sizes the text for the shot it is read in (text that first shows after a zoom inside its
  own line). The cards, pages, tailpiece, and credits are laid out in screen or page units and placed
  by the scene. `page("contents_1")` and `("contents_2")` are pp. 7 and 8; pages are set at
  `PAGE_SHOT`. `part_card(2)`'s epigraph is two verse lines, the first indented 1.2 u. `the_end` is
  about 83 % of the frame wide; `dissolve_clouds` is a pure tween in which clouds and words drift
  0.12 to 0.5 screen units however the tailpiece is scaled, the letters holding. Printed lines
  that mix faces use `style.rich`.

### 11.7 `flatland/diagram.py`

Every helper that sets text or strokes takes `shot: Shot | None = None` (the shot it is read in;
None the current one; `cloud`'s default is the screen layer's): it is written once here and left
out of the signatures below where it is the last argument.

```python
def letter(s: str, at: np.ndarray, *, size: float = 40) -> m.Typst
def letters(vertices: Sequence[np.ndarray], names: Sequence[str], *, offset: float = 0.28,
            center: np.ndarray | None = None) -> m.VGroup
def segment(a: np.ndarray, b: np.ndarray, *, px: float = 1.5,
            color: m.ManimColor | None = None) -> m.VMobject
def sight_line(a: np.ndarray, b: np.ndarray, *, arrow: str | None = None) -> m.VMobject
                                    # arrow "barbed" "open" "filled": a group .line .head
def arrow(a: np.ndarray, b: np.ndarray, *, px: float = 1.5, color=None, dashed: bool = False,
          tip: float = 0.14) -> "Arrow"            # .shaft .tip, get_start(), get_end()
def eye_glyph(at: np.ndarray, *, facing: float, size: float = 0.35) -> m.VGroup
def glance(at: np.ndarray, direction: float, length: float, *, label: str = "Eye-glance",
           label_at: float = 0.5) -> m.VGroup
def seen_bar(a: np.ndarray, b: np.ndarray, rows: np.ndarray, *,
             thickness: float = 0.10) -> m.VGroup
def angle_mark(vertex: np.ndarray, a: np.ndarray, b: np.ndarray, *, radius: float = 0.3,
               label: str | None = None) -> m.VGroup
def degrees(value: float, *, minutes: bool = True) -> str     # 59.5 -> "59° 30′"
def readout(text: str, at: np.ndarray, *, size: float = 42) -> m.Typst
def counter(value: int, at: np.ndarray, *, size: float = 42, commas: bool = True,
            align: str = "left", italic: bool = False, color=None) -> "Counter"
class Counter(m.Integer):           # screen_live
    def set_value(self, number: float) -> "Counter"
    def count_to(self, value: float, *, run_time: float = 1.0,
                 rate_func=m.smooth) -> m.Animation             # procedure
def angle_counter(at: np.ndarray, *, value: float = 0.5, size: float = 42) -> "AngleCounter"
class AngleCounter(Sketch):         # screen_live
    def set_degrees(self, value: float) -> "AngleCounter"
    def get_degrees(self) -> float
    def count_to(self, value: float, *, run_time: float = 1.0,
                 rate_func=m.smooth) -> m.Animation             # procedure
def courtesy(value: str | int, at: np.ndarray, *, label: str = "by courtesy",
             counter: bool = False, fit: str | int | None = None) -> "Courtesy"
                                    # .ring .value .label (.counter: live in the screen layer)
def tally(n: int, at: np.ndarray, *, label: str = "", capacity: int | None = None) -> "Tally"
class Tally(Sketch):                # screen_live; members are its marks, .readout last
    def reveal(self, i: int, *, run_time: float = 0.3) -> m.Animation        # procedure
    def count_to(self, k: int, *, run_time: float = 1.0) -> m.Animation      # procedure
def ruler(a: np.ndarray, b: np.ndarray, *, inches: bool = True) -> m.VGroup
def equal_marks(vertices: Sequence[np.ndarray], *, count: int = 1,
                closed: bool = True) -> m.VGroup
class DashedPath(m.VMobject):       # 6 px on, 6 off, one leaf for any shape
    def __init__(self, polys: Sequence[tuple[np.ndarray, bool]], *, px: float = 1.5, color=None,
                 opacity: float = 1.0, on: float = 6.0, off: float = 6.0,
                 end_dash: bool = True, shot: Shot | None = None) -> None
def dashed_copy(vm: m.Mobject, *, on: float = 6.0, off: float = 6.0, color=None,
                px: float = 1.5, opacity: float = 1.0) -> DashedPath
def dashed_circle(center: np.ndarray, radius: float, *, px: float = 1.5, color=None,
                  on: float = 6.0, off: float = 6.0) -> DashedPath
def brightness_curve(rows: np.ndarray, width: float, height: float) -> m.VMobject
def side_view(width: float = 12.0, *, label: str | None = None, eye: bool = True,
              fluid: bool = False) -> "SideView"       # .line .eye .label .fluid
class SideView(Sketch):
    def ripple(self, run_time: float = 2.0, *, amplitude: float | None = None,
               cycles: float = 3.0) -> m.Animation
def sphere_side(center: np.ndarray, R: float, *, plane_y: float | None = None, slices: int = 0,
                section_color=None, ratio: float = 0.2) -> "SphereSide"
class SphereSide(Sketch):           # .outline .section .slices
    altitude: float                 # property: the center's height above the plane line
    def follow(self, plane_y: float | None = None) -> "SphereSide"    # updater on the section
    def unfollow(self) -> "SphereSide"
    def at_height(self, h: float) -> "SphereSide"
    def rise(self, dy: float, *, run_time: float = 1.0, rate_func=m.smooth) -> m.Animation
def magnifier(target: m.Mobject, center: np.ndarray, *, zoom: float = 8.0, radius: float = 1.2,
              at: np.ndarray, vertices: bool = False, veil: float = 0.0) -> "Magnifier"
class Magnifier(Sketch):            # [0] ground [1] .content [2] lens [3] spot [4] tangents
                                    # [5] .veil [6] .vertices
    def set_veil(self, v: float) -> "Magnifier"
    def veil_to(self, v: float, *, run_time: float = 1.0) -> m.Animation
    def midpoints(self) -> list[np.ndarray]
def rings(at: np.ndarray | m.Mobject, *, count: int = 2, r0: float = 0.1, r1: float = 0.9,
          run_time: float = 1.1, gap: float = 0.25, color=None, opacity: float = 0.30,
          px: float = 1.5, dashed: bool = False, returning: bool = False,
          z: float | None = None) -> m.Animation
def flicker(a: m.Mobject, b: m.Mobject | None = None, *, rate: float = 4.0,
            run_time: float = 2.0) -> m.Animation
def sweep(mob: m.Mobject, shift: np.ndarray, *, wakes: int = 7, luminous: bool = True,
          fill: float = 0.05, run_time: float = 2.0, rate_func=m.smooth,
          dashed: bool = False) -> tuple[m.Animation, m.VGroup]   # (animation, .wakes .fill)
def dissolve(vm: m.Mobject, *, run_time: float = 2.5, origin: np.ndarray | None = None,
             speed: float | None = None, hold: float = 0.0, seed: int = 0, pieces: int = 300,
             delay: float = 0.0) -> m.Animation     # shot None: the frame's width as it begins
def cloud(at: np.ndarray, *, width: float = 4.0, seed: int = 0, color=None,
          opacity: float = 1.0) -> "Cloud"         # .arcs
def plot(f_or_xs, ys: Sequence[float] | None = None, *, x: tuple[float, float],
         y: tuple[float, float], origin: np.ndarray | None = None, width: float = 6.0,
         height: float = 3.0, px: float = 2.5, color=None, axes: bool = True,
         x_ticks: Sequence[float] = (), xlabel: str | None = None,
         caption: str | None = None) -> "Plot"     # [0] .axes [1] .ticks [2] .curves [3] .labels
class Plot(Sketch):
    curve: m.VMobject               # the first curve; each curve has .caption and .f
    def point(self, x: float, y: float) -> np.ndarray
    def X(self, x: float) -> float; def Y(self, y: float) -> float
    def add_curve(self, f_or_xs, ys=None, *, color=None, px: float | None = None,
                  caption: str | None = None, name: str | None = None) -> m.VMobject
    def curve_of(self, f_or_xs, ys=None, *, color=None, px: float | None = None,
                 caption: str | None = None) -> m.VMobject          # not added
    def curve_between(self, x0: float, x1: float, *, curve: m.VMobject | None = None
                      ) -> m.VMobject                               # not added
def bars(values: Sequence[float], *, origin: np.ndarray, width: float, height: float,
         gap: float = 0.25, color=None) -> "Bars"  # .bars .baseline .slots
def waveform(cycles: float, *, width: float = 0.5, height: float = 0.12, cents: float = 0.0,
             dashed: bool = False, color=None) -> m.VMobject
class ChordChart(Sketch):           # screen_live; .waves .names .sum_wave .extras
    def __init__(self, cycles: Sequence[float] = (8, 5, 3, 2),
                 names: Sequence[str] = ("Soprano", "Contralto", "Tenor", "Bass"), *,
                 width: float = 4.0, gap: float = 0.32, sum_height: float = 0.5,
                 wave_height: float = 0.16, exaggerate: float = 3.0, sum_periods: int = 6,
                 shot: Shot | None = None) -> None
    def wave(self, name: str) -> m.VMobject
    def light(self, *names: str, run_time: float = 0.6) -> m.Animation
    def combine(self, run_time: float = 1.2) -> m.Animation
    def drop(self, name: str, run_time: float = 0.8) -> m.Animation
    def add_voice(self, cycles: float, *, dashed: bool = True, run_time: float = 0.8) -> m.Animation
    def add(self, *mobjects_or_cycles, **kw)    # add(cycles, dashed=True) is add_voice; mobjects: VGroup.add
    def restore(self, run_time: float = 0.4) -> m.Animation
    def set_state(self, cents: Sequence[float]) -> "ChordChart"
    def show_state(self, cents: Sequence[float], *, run_time: float = 0.6) -> m.Animation
    def follow(self, t_lock: float, *, tally: Tally | None = None, first_mark: int = 0,
               pulse: Sequence[m.Mobject] = (), start: Sequence[float] = (38.0, -45.0, 22.0),
               bursts: int = 6, spacing: float = 3.0, ease: float = 0.4) -> "ChordChart"  # updater
    def unfollow(self) -> "ChordChart"
def constitution(*, width: float = 9.0, pillars: int = 5,
                 label: str = "The Constitution of Flatland", center: np.ndarray | None = None,
                 R: float = 0.52) -> "Constitution"   # .beam .label .pillars .seats
class Constitution(Sketch):
    def lose(self, i: int, *, run_time: float = 1.2) -> m.Animation
    def sag(self, depth: float = 0.8, *, run_time: float = 2.5) -> m.Animation
    def standing(self) -> list[m.Mobject]
def bill_diagram(kind: str, *, size: float, at: np.ndarray,
                 heading: float = np.pi / 2) -> "BillDiagram"   # .front .back .mark (.diameter)
class BillDiagram(Sketch):
    def paint_front(self, *, run_time: float = 1.0) -> m.Animation
    def paint_back(self, *, run_time: float = 1.0) -> m.Animation
def world_thumb(kind: int | str, *, size: float = 2.0, frame: bool = True,
                person: str = "square") -> m.VGroup   # .frame .content .person .tesseract
def arc_label(text: str, center: np.ndarray, radius: float, *, start: float, end: float,
              size: float = 36, italic: bool = True, color=None) -> m.VGroup
def oblique_cube(side: float = 2.0, *, cards: int = 14, error: float = 0.0, seed: int = 0,
                 color=None, px: float | None = None) -> m.VGroup   # .corners .edges
def flat_cube(side: float = 2.0, *, seed: int = 0) -> m.VGroup
def wire_cube(side: float = 1.0, *, offset: tuple[float, float] | None = None,
              dashed: bool = False, color=None, px: float = 1.5,
              at: np.ndarray | None = None) -> "WireCube"     # .front .back .edges
class WireCube(Sketch):
    def set_folded(self, folded: bool = True) -> "WireCube"
    def fold(self, *, run_time: float = 1.0) -> m.Animation
    def grow(self, *, run_time: float = 1.4) -> m.Animation
def oblique_sweep(side: float = 2.0, *, center: np.ndarray | None = None,
                  recede: float = np.pi / 4, depth: float = 0.5, points: tuple[int, int] = (3, 3),
                  base_color=None) -> "ObliqueSweep"   # .base .top .trails .rings .dots .hidden
class ObliqueSweep(Sketch):
    def set_h(self, h: float) -> "ObliqueSweep"
    def sweep(self, to: float, *, run_time: float = 1.5) -> m.Animation
    def vertices(self, h: float | None = None) -> m.VGroup
    def faces(self, h: float | None = None) -> m.VGroup
    def edges(self, h: float | None = None) -> m.VGroup
    def from_plan(self, square: m.Mobject, *, run_time: float = 1.6) -> m.Animation
def recall(cube: m.VGroup, *, succeed: bool = True, error: float = 0.0, seed: int = 0,
           run_time: float = 2.0) -> m.Animation
def projected_tesseract(size: float = 1.5, *, angle: float = 0.0) -> m.VGroup
class Tesseract2D(Sketch):
    def __init__(self, size: float = 1.5, angle: float = 0.0, eye_w: float = 3.0,
                 view: float = 0.42) -> None
    center_point: np.ndarray        # read-only property
    def points_at(self, angle: float) -> np.ndarray
    def set_angle(self, angle: float) -> "Tesseract2D"
    def turning(self, run_time: float = 6.0, turns: float = 0.5) -> m.Animation
def protractor(vertex: np.ndarray, *, radius: float = 1.0) -> m.VGroup
def figure_p15(*, R: float = 2.6, center: np.ndarray | None = None) -> m.VGroup
def figure_p31(case: int = 1, *, scale: float = 1.0, center: np.ndarray | None = None,
               distance: float = 1.5, eye_gap: float | None = None) -> m.VGroup
```

- Everything is `STONE` at 1.5 px unless told otherwise; letters per bible § 7.7 (40), captions
  36, readouts 42 in `EDGE`. Sizes are given for ROOM and scale with the shot. Dashes are 6 px on,
  6 off, in one leaf (`DashedPath` cuts each subpath into equal straight pieces, a whole number of
  periods; `restroke` cuts it again for a new shot).
- `eye_glyph` is the book's profile eye; `seen_bar` the bar DAE of § 6; `side_view` the plane
  edge-on with an eye at its right end (`fluid=True` adds hatching below and `ripple()`);
  `magnifier` a lens holding a copy of `target` scaled by `zoom` (Priests swap to `facets()`),
  `vertices=True` adding `EYE` dots at the corners and `veil` hiding the count; `oblique_cube` and
  `flat_cube` the § 19 figures (1) and (2); `projected_tesseract` a turning tesseract for 2D
  scenes, which turns where it stands; `brightness_curve` rows' brightness as a `STONE` curve.
- **Counting.** A `Counter` is an `m.Integer` in New Computer Modern at true advances with struts
  (it neither jumps up at a comma nor sideways at a new digit); `align` is the edge that stays put.
  Count with `count_to` (reads its start when it begins) or `m.ChangeDecimalToValue` (reads it when
  written), never `.animate.set_value`; a counter keeps its glyphs' opacity as it counts.
  `AngleCounter` is degrees and minutes ("0° 39′"), never typeset anew. A `Tally`'s marks beyond
  `n` up to `capacity` are built hidden and come up by `reveal`/`count_to`. Counters, tallies,
  counting courtesies, and chord charts are live in the screen layer (`screen_live`).
- **Rings.** `rings` grow from `r0` to `r1` (`rush_from`) while fading from `opacity`, `gap` s apart,
  introduced and removed, at `Z.UNDER` (as `Figure.speak`'s; bible § 1.6's z 5 is superseded);
  a figure as `at` is its eye point when the first ring begins; `dashed=True` `STONE` dashed;
  `returning=True` one ring out and back, fading only as it returns (the Point, § 20).
- `sweep` moves a dot, segment, polygon, or figure while `wakes` points leave straight trails
  (luminous, `STONE` 1.5 px, or `dashed`) and the swept region fills faintly; the trails start
  where `mob` stands when called. **It returns a tuple.**
- `dissolve` works in place: when called it cuts `vm`'s paths into dashable pieces that look the
  same (a figure fades out while a dashed copy of its outline breaks in its place); when it begins
  every dash drifts outward from the drawing's center (0.05 to 0.3 of its distance, at most 36 px)
  and fades to `hold`; with `origin` and `speed` a front breaks the dashes as it arrives, a path in
  a group split into at most `pieces` paths. During a zoom begin it with the zoom (on the zoom's
  cue, `delay=` holding the breaking back, `shot=` the width the dashes are seen at). Its paths
  keep their dashes where they drifted through the restroke that ends a zoom's play.
- `cloud`: heaped outlines whole in their middle and breaking into ever shorter dashes toward
  their ends (the p. 108 tailpiece). `dashed_copy`: every stroked path of `vm` (a figure: its
  outline) as one `DashedPath`.
- `plot` and `bars`: a period chart with explicit ranges (curves share one scale), 63 segments a
  function curve; `name="fertility"` sets `plot.fertility`. `waveform` and `ChordChart`: the
  chorus's four voices and their sum, detunings drawn 3 times larger over six windows; `follow` is
  an updater on scene time through the `courtship` cue's states, revealing the next tally mark at
  each burst.
- `constitution`: the beam (3.5 px, two halves drawn outward), its small-caps label, five Priests
  under it with the Chief Circle in the middle; `lose(i)` fades a pillar and leaves a dashed seat;
  `sag` bends the beam over the pillars still standing. `bill_diagram`: the Bill as a `STONE`
  exhibit, `paint_front` `BILL["red"]`, `paint_back` `BILL["green"]`, no glow. `world_thumb`:
  emblems of the worlds by dimension (0 to 4, 5 and up an empty frame) or by name ("pointland",
  "lineland", "sphere", "hall", "cube", "house", "tesseract"); `person="hypothetical"` dashes the
  Square. `arc_label`: glyphs set along an arc, built once. `wire_cube`, `oblique_sweep`, `recall`,
  and `oblique_cube(error=)`: the cube drawings of § 0, § 16, and § 22 (`recall` changes the cube in
  place and introduces its edges when it begins; `cards=0` for a plain cube).
- Pure tweens throughout except where marked; things that may move (`Plot`, `ChordChart`,
  `ObliqueSweep`, `WireCube`, the Constitution's beam) carry a local frame, so their methods work
  after the drawing was moved or scaled. Made when written (call them in play order on a drawing
  that does not move first): `sweep`'s trails, `ripple`, `flicker`'s second readout, `from_plan`,
  `ChordChart.drop`/`add`/`restore`, `Constitution.lose`/`sag`.

### 11.8 `flatland/chroma.py`

```python
CHROMATISTES: tuple[str, ...] = ("vermilion", "cobalt", "emerald", "gold", "violet")
IMPOSTOR: tuple[m.ManimColor, ...]      # a Dodecagon's twelve jewels: colors_for("polygon:12")
POPULACE_MIX: dict[str, float]          # a street's mix with "noble_high" at 0.005
ASSEMBLY_ZONES: tuple[tuple[str, float, float], ...]   # the Hall's ranks (bible § 3.3, s10)
def colors_for(figure: Figure | str) -> list[m.ManimColor]   # § 8's scheme; a kind as fg.make names it
def painted(figure: Figure, colors: Sequence[m.ManimColor] | None = None) -> Figure
def paint(figure: Figure, colors: Sequence[m.ManimColor] | None = None, *,
          run_time: float = 1.2) -> m.Animation              # .figure .colors
def unpaint(figure: Figure, *, run_time: float = 0.4) -> m.Animation
def spread(figures: Sequence[Figure], origin: np.ndarray, *, speed: float = 6.0,
           speak: bool = False) -> m.Animation
def bill(figure: Figure, *, hypothetical: bool = False) -> Figure | "BillHalves"
class BillHalves(m.Group):              # .front_half .back_half
    def restroke(self, shot: Shot | None = None) -> Self
def paint_bill(figure: Figure, *, half: str | None = None, run_time: float = 1.0) -> m.Animation
def paint_building(house: m.Mobject, colors: Sequence[m.ManimColor] | None = None, *,
                   run_time: float = 1.2) -> m.Animation     # .building
def drain(things: Iterable[object] | object, *, run_time: float = 5.0, top: float | None = None,
          bottom: float | None = None, each: float = 1.2) -> m.Animation
def gray_like(color: m.ManimColor) -> m.ManimColor          # the gray of its OKLab lightness
def oklab_lightness(color: m.ManimColor) -> float

class Populace(m.Group):                # one PMobject per class ("tribe")
    def __init__(self, rect: Sequence[float] | None = None, n: int = 0, *,
                 mix: dict[str, float] | None = None, seed: int = 0, px: float = 2.5,
                 avoid: Sequence = (), margin: float = 2.0, opacity: float = 0.7,
                 painted: bool = False) -> None
    @classmethod
    def from_points(cls, points, colors=None, *, kinds: str | Sequence[str] | None = None,
                    px: float = 2.5, opacity: float = 0.7, seed: int = 0) -> "Populace"
    @classmethod
    def assembly(cls, *, spacing: float = 1.2, women: bool = True, convicts: bool = True,
                 center: Sequence[float] = (0.0, 0.0), painted: bool = True, seed: int = 0,
                 px: float = 2.5, opacity: float = 0.7) -> "Populace"
    kinds: list[str]                    # property
    def tribe(self, kind: str) -> m.PMobject
    def count(self, kind: str | None = None) -> int
    def places(self, rect: Sequence[float] | None = None, *,
               kind: str | None = None) -> list[tuple[str, np.ndarray]]
    def center_point(self) -> np.ndarray
    def set_painted(self, painted: bool = True, kinds: str | Iterable[str] | None = None) -> Self
    def restroke(self, shot: Shot | None = None) -> Self
    def front(self, origin: np.ndarray, radius: m.ValueTracker, *,
              delays: dict[str, float] | None = None, ramp: float = 2.0) -> Self   # updater
    def unfront(self) -> Self
    def release(self, kind: str, *, run_time: float = 1.5) -> m.Animation
    def pulse(self, kind: str | Iterable[str], *, run_time: float = 0.8, gain: float = 1.6,
              count: int | None = None) -> m.Animation
    def dim_except(self, kinds: str | Iterable[str], amount: float = 0.35, *,
                   run_time: float = 1.5) -> m.Animation
    def drain(self, *, run_time: float = 5.0, top: float | None = None,
              bottom: float | None = None, each: float = 1.2) -> m.Animation
    def mill(self, duration: float, *, kind: str | Iterable[str] | None = None,
             reach: float = 1.0, seed: int = 0) -> m.Animation
    def freeze(self, kind: str | Iterable[str] | None = None, *, run_time: float = 1.0) -> m.Animation
    def gather(self, at: np.ndarray, *, fraction: float, kind: str | Iterable[str] | None = None,
               run_time: float = 2.5, seed: int = 0, spacing: float = 0.6) -> m.Animation
    def turn_away(self, kind: str | Iterable[str], *, recoil: float = 0.5, dim: float = 0.6,
                  run_time: float = 1.2, center: np.ndarray | None = None) -> m.Animation
    def waiting(self, kind: str | Iterable[str] | None = None, *,
                entrances: Sequence[np.ndarray] | None = None,
                last: Sequence[str] = ("convict", "woman"), width: float = 5.0,
                spacing: float = 0.6) -> Self                        # at once
    def fill(self, kind: str | Iterable[str] | None = None, *,
             but: Sequence[str] = ("convict", "woman"), run_time: float = 6.0,
             entrances: Sequence[np.ndarray] | None = None) -> m.Animation
    def seal_entrances(self, *, kind: str = "convict", run_time: float = 2.5,
                       entrances: Sequence[np.ndarray] | None = None, width: float = 6.0,
                       depth: float = 6.0) -> m.Animation
    def break_up(self, kind: str, *, fraction: float = 1.0, run_time: float = 3.0,
                 seed: int = 0) -> m.Animation
    def decimate(self, kind: str, *, every: int = 10, run_time: float = 2.0) -> m.Animation
    def sweep_out(self, kinds: str | Iterable[str], *, fraction: float = 0.4,
                  run_time: float = 4.0, direction: float = 0.0, seed: int = 0) -> m.Animation
    def hide(self, rect: Sequence[float], *, run_time: float = 0.5) -> m.Animation
    def show(self, rect: Sequence[float], *, run_time: float = 0.5) -> m.Animation
```

- Sides run clockwise from the front vertex (the eye's vertex; an Isosceles' apex). `colors_for`:
  the Isosceles orange, somber black (base), purple; Equilaterals red, white, blue; Squares mauve,
  ultramarine, gamboge, burnt umber; Pentagons Chromatistes's five; Hexagons the six jewels; past
  six sides the jewels cycle, with orange where one color would fall on two adjacent sides; also
  the kinds "convict" and "noble_high"; Women and Priests raise `ValueError` ("no sides").
- `painted` returns a new figure whose body is one stroke per side, each with its glow in its own
  color (a painted n-gon draws 3n + 2 leaves), same centroid, heading, and eye. `paint` repaints in
  place side by side (handle and crowd membership survive; an unpainted figure is split into sides
  at once, still gray); more colors than sides cut the sides into equal strokes (an Isosceles keeps
  his somber base and his long sides take the colors). `unpaint` takes each side through the gray
  of its own lightness to `EDGE`. `spread` paints each figure when a front growing from `origin`
  at `speed` reaches it (Women and Priests stay gray; `speak=True` sends each one's rings in its
  first color). All the tweens of one paint begin together; a figure's recorded colors change when
  the animation begins, and the strip sees the colors the sides show.
- `bill(figure)` is a painted copy (front semicircle red, hinder green); `hypothetical=True` gives
  `BillHalves`, the two halves dashed at 0.6 over the gray figure, unseen by the strip.
  `paint_bill` paints a Woman or a Priest in place, `half="front"`, `"back"`, or both.
- `paint_building` paints a `world.House` side by side clockwise from its North vertex (five colors
  at most; fewer are cycled), each side its own stroke at the roof's or wall's width, door gaps
  kept, jambs `STONE`, no glow; the strip sees the sides in their colors. A `detail="plan"` town
  cannot be painted: build the house as a `House` (`TOWN.building("chromatistes_house")`).
- `drain` sweeps a front from `top` to `bottom` (default: the things' own y range; pass the
  frame's for a front across the whole frame): figures' sides and populace dots settle on `EDGE`,
  painted houses and colored paths on `STONE`, each through the gray of its own lightness. Pure
  tweens, one per leaf, all beginning with the drain.
- `Populace`: dots in the streets of `world.TOWN` (never in a house or building, at least 0.6 u
  apart), each tagged with a class, `EDGE` at `opacity` or in a color of its class; `px` pixels
  across at every width. One `PMobject` per class, so animations of different classes in one line
  stay pure tweens; a later cue on the same class takes it over from where the earlier one brought
  it. What a populace knows of its dots changes when an animation is made: make them in play order.
  `assembly()` seats the Hall's ranks (about 6,000 dots). Building 4,000 street dots takes about
  1.6 s once; moving or recoloring them costs about 0.7 to 0.9 s per second of film at 1080p.

### 11.9 `flatland/lineland.py` and `flatland/pointland.py`

```python
LINE_Y: float = -0.9; KING_LENGTH: float = 0.587; LINE_HALF: float = 500.0
SPEED: float = 0.8; VOICE_SPEED: float = 12.0
CHORUS_PERIOD, CHORUS_COUNT, CHORUS_FREEZE, CHORUS_RESUME, CHORUS_LAST, CHORUS_LENGTH = (
    0.25, 101, 12.5, 16.5, 28.75, 29.0)      # the `chorus` cue's clock, s

class Linelander(m.Group):      # segment: [0] glow, [1] body, [2] eyes (four drawn leaves);
                                # point: [0] halo, [1] core (three)
    def __init__(self, kind: str = "man", *, x: float = 0.0, length: float | None = None,
                 y: float = LINE_Y, hypothetical: bool = False) -> None
    kind: str                   # "man" "boy" "woman" "girl" "king"
    title: str                  # settable
    x: float; y: float; length: float; is_point: bool          # properties, read from the drawing
    eyes: m.Group               # north, south (a point's: its core)
    luster: float; brightness: float; visible: float           # properties
    dim: _DimInt                # the int 3 and a method: x.dim(k), x.animate.dim(k)
    def ends(self) -> tuple[np.ndarray, np.ndarray]            # north (screen-left), south end
    def extent(self) -> tuple[float, float]
    def centroid(self) -> np.ndarray
    def radius(self) -> float
    def voice(self, which: str = "bass", *, direction: str | None = None,
              reach: float | None = 6.0, speed: float = 12.0, fade: bool | None = None,
              shot: Shot | None = None) -> m.Animation
    def speak(self, *, reach: float | None = 6.0, fade: bool | None = None,
              shot: Shot | None = None) -> m.Animation
    def stir(self, *, pulses: int = 3, run_time: float = 1.2) -> m.Animation   # procedure
    def set_luster(self, k: float = 1.0) -> Self
    def set_visible(self, v: float = 1.0) -> Self
    def luster_to(self, k: float, *, run_time: float = 0.5) -> m.Animation
    def appear(self, run_time: float = 0.8) -> m.Animation
    def vanish(self, run_time: float = 0.8) -> m.Animation     # in place: stays in its world
    def hypothetical(self) -> "Linelander"
    def restroke(self, shot: Shot | None = None) -> Self

class LineWorld(m.Group):
    def __init__(self, members: Sequence[Linelander] | None = None, *,
                 king_x: float | None = 0.0) -> None
    line: m.Line; king: Linelander | None; members: list[Linelander]
    people, movers, cutters, riders, moves: list
    restroke_live: ClassVar[bool] = True        # a zoom restrokes it each frame, not by a tween
    moving: bool; dancing: bool                 # properties
    def neighbors(self, member: Linelander) -> tuple[list[Linelander], list[Linelander]]
    def nearest(self, member: Linelander) -> tuple[tuple[Linelander | None, float],
                                                   tuple[Linelander | None, float]]
    def view(self, member: Linelander) -> tuple[float, float]
    def offset(self, t: float | None = None) -> float
    def start_motion(self, *, speed: float = 0.8, amplitude: float = 0.6,
                     riders: Iterable[m.Mobject] = (), first: str = "north",
                     home_at: float | None = None) -> m.Animation   # instant: starts updaters
    def halt(self) -> m.Animation                                    # instant
    def add_rider(self, mob: m.Mobject) -> m.Animation              # instant
    def drop_rider(self, mob: m.Mobject) -> m.Animation             # instant
    def open_gap(self, next_to: Linelander, side: str, width: float, *,
                 run_time: float = 2.0) -> m.Animation
    def start_dance(self, t0: float, *, amplitude: float = 0.25,
                    counter: m.Mobject | None = None) -> None       # updater, between plays
    def stop_dance(self) -> None
    def to_and_fro(self, duration: float, *, amplitude: float = 0.6) -> m.Animation
    def dance(self, *, count: int = 101, rate: float = 4.0, freeze: float = 4.0,
              freeze_at: int = 51, amplitude: float = 0.25, counter: bool = True) -> m.Animation
    @staticmethod
    def dance_length(*, count: int = 101, rate: float = 4.0, freeze: float = 4.0,
                     freeze_at: int = 51) -> float
    def dance_counter(self) -> m.Mobject
    def strain(self, *, run_time: float = 4.0, span: tuple[float, float] | None = None,
               reach: float = 2.4) -> m.Animation
    def twitter(self, duration: float, *, rate: float = 14.0, seed: int = 0,
                span: tuple[float, float] | None = None) -> m.Animation   # procedure
    def war_cry(self, duration: float, *, start_rate: float = 6.0, end_rate: float = 40.0,
                seed: int = 0, span: tuple[float, float] | None = None, reach: float = 0.8,
                speed: float = 12.0) -> m.Animation                      # procedure
    def census_tags(self, members: Sequence[Linelander] | None = None) -> "CensusTags"
    def callouts(self, around: Linelander, *, count: int = 20,
                 run_time: float = 6.0) -> tuple["Callouts", m.Animation]
    def cut_by(self, figure: Figure) -> m.VMobject              # updater
    def cut_by_anim(self, figure: Figure) -> m.Animation        # instant: starts it on a cue
    def cut_of(self, figure: Figure) -> m.VMobject
    def draw_line(self, *, run_time: float = 2.0, half_width: float | None = None) -> m.Animation
    def restroke(self, shot: Shot | None = None) -> Self
class CensusTags(m.Group):      # each tag .member
    def outward(self, from_member: Linelander) -> list[m.VGroup]
class Callouts(m.Group):        # .items (nearest first: .member .number .ticks .gap .side)
    def write(self, *, run_time: float = 6.0, each: float = 0.5) -> m.Animation
    def in_span(self, x0: float, x1: float) -> m.VGroup
def chorus_pulse(t: float) -> int
def chorus_offset(t: float) -> float
def dash(x: float, direction: str = "both", *, reach: float | None = 6.0, speed: float = 12.0,
         color: m.ManimColor | None = None, dashed: bool = False, y: float = LINE_Y,
         fade: bool | None = None, hold: bool = False, shot: Shot | None = None) -> m.Animation
def ghost_ranks(kind: str, *, rows: int, cols: int, area: tuple[float, float, float, float],
                seed: int = 0) -> "GhostRanks"          # one dashed path a row, front first
def plate_p61(*, king_x: float = 0.0, shot: Shot | None = None) -> "Plate61"   # .full()
def plate_p70(square: Figure, world: LineWorld, *, frame_left: float, x: float | None = None,
              shot: Shot | None = None) -> "Plate70"   # .hatching .arch .lineland_label .king_label
def hatching(square: Figure, n: int = 16, *, seed: int = 0,
             shift: np.ndarray | None = None) -> "Hatching"   # .bottom_up()
def line_compass(*, size: float = 1.0) -> "LineCompass"        # .n .s .line
```

```python
class Monarch(m.Group):
    def __init__(self, at: np.ndarray | None = None, *, size: float = 0.012) -> None
    point: np.ndarray                                    # property
    def restroke(self, shot: Shot | None = None) -> Self # keeps its size on screen
    def eye_point(self) -> np.ndarray
    def centroid(self) -> np.ndarray
    def seen(self) -> "sight.Sightable"                  # a lustrous point, luminance 1.3 × the halo
    def speak(self, *, rings: int = 2) -> m.Animation
    def ring_back(self, *, reach: float = 1.5, run_time: float = 1.6) -> m.Animation
    def beam(self, gain: float = 1.6, *, run_time: float = 0.8) -> m.Animation
    def pulse(self, count: int = 1, *, run_time: float = 0.6, gain: float = 1.3) -> m.Animation
    def tinkle(self, duration: float = 2.0, *, rate: float = 4.0, depth: float = 0.15) -> m.Animation
    def absorb(self, origins: np.ndarray | Sequence[np.ndarray], *, run_time: float = 2.5,
               lag: float = 0.5, gain: float = 1.1, radius: float | None = None, color=None,
               opacity: float = 0.25) -> m.Animation
    def fill_space(self, *, run_time: float = 1.2) -> m.Animation
class Diagonals(m.Group):
    def joints(self) -> np.ndarray
def diagonals(a: np.ndarray, b: np.ndarray, *, count: int = 20) -> m.VGroup
```

- `LineWorld(None)` builds § 14's arrangement around the King: seven Men and a Woman to his north
  (screen-left; the Men nearest him), eight Men and two Women to his south, then more out to 6.4 u,
  the far crowd (one `PMobject`) to ±500, the Line from x = −500 to 500, so zooming out never finds
  its end. With members and `king_x=None` there is no King (s13.026's demonstration).
- `voice("bass")` runs a dash north from the north end, `"tenor"` south from the south end
  (`direction` "north", "south", "both": § 14's ranging); a Woman's voice leaves her point both
  ways; each dash starts where the mouth is when it begins (ruling 25), 0.36 u long at LINE width,
  12 u/s whatever a cue's longer run time (a group whose own run time is stretched slows every
  part). `reach=None` runs twice the shot's width without fading and holds the line until it has
  run. `shot=` sizes the dashes for the shot they play in (a voice cued after a zoom in its own
  line). `dash` is a voice from any point of the Line (`hold=True` leaves it where it stops).
  `speak` sends both voices; `line(speaker=king)` plays it.
- `stir` sets paint only (pulses from the middle to both ends), so it composes with the motion and
  with another tween of the same Linelander (in one group the later one shows its paint).
  `luster_to` multiplies the glow by 1 + 2(k − 1), as `Figure.luster_to`; `dim(k)` keeps the
  fraction k (`dim(1.0)` restores); `.animate` leaves the attributes as the look it ends with.
  `m.Indicate` on a Linelander plays the library's light (the edge whitens toward `EYE`, the glow
  rises 2.4×); `scale_factor` lengthens it about its middle. `vanish` fades out in place (a
  remover would split the world's group): the Linelander stays in the scene and in
  `world.members`, invisible, and `LineSight` no longer sees it. A hypothetical Linelander is a
  `STONE` dashed bar at half its body's weight (a point a dashed ring), no glow, no eyes; it speaks
  in dashed voices; the strip does not see it.
- `start_motion` (a triangle wave of `amplitude` at `speed`, turning over a short parabola) moves
  every member, the far crowd, and each rider by one function of scene time through lines and
  pauses until `halt` (*updater*; the updaters go at the halt). `home_at` is a scene time at which
  the row passes its rest place heading North. `start_motion` and `add_rider` drive their objects
  from the moment they are made, so any order in a group works; a tween of a moving member or
  rider composes with the ride (a rider turning during its walk stays within 0.02 u of its course,
  exact at the end).
- The Marriage Chorus: `start_dance(t0)` shifts everyone by `amplitude · chorus_offset(t − t0)`
  through lines and pauses and counts `chorus_pulse` on `counter` (set only when the number
  changes); it ends by itself after 29.0 s; `stop_dance` eases a swing to rest in 0.25 s. The tween
  `dance()` stays for a dance inside one play. `strain` is the 51st pulsation (every member in
  `span` sends both voices, the Line rises to `EDGE`). `twitter` and `war_cry` hold their line until
  they end; `span` defaults to the frame the scene shows.
- `census_tags`: a `STONE` tick and an `EDGE` bar over each member; `callouts`: order numbers, end
  ticks, and gap lines for the nearest `count` on each side, typeset once. `cut_by` keeps a bright
  segment where a plane figure crosses the Line (§ 14's exit; remove it when the exit shot ends);
  the King's view sees the figures in `cutters`. `open_gap` slides everything beyond `next_to` away
  (`run_time=0` at once). Before a `FadeOut` or `shatter` of a Linelander, take it out of
  `world.people` and `world.members`. `world.line` restrokes itself when it is in a scene without
  its world; after a cut, `self.add(world.line.restroke())` a Line added alone.
- `plate_p61` and `plate_p70` are the book's figures at their shots (PLATE 12.8, NEAR 4.8, unless
  `shot=`); `plate_p61`'s caption group (`eyes`, `v_arrows`, `caption`) is not in its own family
  (`full()` is everything); `plate_p70` takes the Square's outline as turned when it is made.
  `line_compass` is bible § 6.1's compass for the screen layer.
- `Monarch`: a speck that keeps its size on screen through zooms (bible § 6.3). `beam`, `pulse`,
  `tinkle`, and `absorb`'s halo are keyframe tweens of the halo (`pulse(gain < 1)` dips; `tinkle`
  rises from the halo's level and back); `absorb` closes rings from `origins` onto the Point,
  stepping the halo up to `gain`; `ring_back` is `diagram.rings(..., returning=True)` round it.
  `seen()` is one lustrous point in `EYE` (a bump two rays wide at any distance under
  `FOG_CLEAR`); helpers that take a figure take the Monarch (`eye_point`, `centroid`).

### 11.10 `flatland/space.py`

```python
@dataclass(eq=False)
class Rig:
    key: m.SunLight; fill: m.SunLight; ambient: m.AmbientLight
    scene: Any = None; home: np.ndarray | None = None; spot: m.SpotLight | None = None
    lamps: list[m.PointLight]
    key_level: float                       # property: the key's intensity as a sun gives it
    azimuth: float                         # property: the key's turn from home, −π to π
    def shadows(self, on: bool) -> None
    def set(self, *, key: float | None = None, fill: float | None = None,
            ambient: float | None = None, run_time: float = 1.0,
            rate_func=m.smooth) -> m.Animation
    def swing(self, angle: float, *, run_time: float = 2.0, rate_func=m.smooth
              ) -> m.Animation             # procedure
    def swing_home(self, *, run_time: float = 1.5, rate_func=m.smooth) -> m.Animation  # procedure
    def lamp(self, at: np.ndarray, *, color=None, intensity: float = 1.6, radius: float = 3.0,
             run_time: float = 1.5) -> m.Animation
    def lamp_off(self, *, run_time: float = 1.0) -> m.Animation
    def focus(self, center: np.ndarray, radius: float, *, softness: float = 0.3,
              share: float = 1.0) -> None
    def unfocus(self) -> None
def rig(scene: m.ThreeDScene, *, shadows: bool = True, bloom: float = 0.05,
        tone: str = "agx") -> Rig                             # bible § 6.2, adds the lights

class Sheet(m.Group):
    def __init__(self, *, width: float = 60.0, height: float = 34.0, center: np.ndarray | None = None,
                 town: tuple[float, float, float, float] | None = None,
                 detail: str = "auto") -> None   # "auto": "blocks" over 400 u wide, else "plan"
    lit: m.Rectangle; cover: m.Rectangle; drawing: m.VGroup
    def reveal(self, *, run_time: float = 3.0) -> m.Animation   # the cover fades: light arrives
    def conceal(self, *, run_time: float = 2.0) -> m.Animation
    def restroke(self, shot: Shot | None = None) -> Self

def pearl(center: np.ndarray | None = None, *, radius: float = 0.591) -> m.Sphere
def card_cube(side: float = 1.0, *, cards: int = 12, center: np.ndarray | None = None
              ) -> "CardCube"                                 # .cards .homes
def place(cube: "CardCube", index: int, *, run_time: float = 0.9) -> m.Animation
def stack(cube: "CardCube", *, start: int = 0, run_time: float | None = 6.0) -> m.Animation
def swept_cube(side: float = 1.0, *, center: np.ndarray | None = None,
               figure: m.Mobject | None = None) -> tuple["SweptCube", m.ValueTracker]  # updater
def tesseract(size: float = 1.0, *, center: np.ndarray | None = None, eye_w: float = 4.0
              ) -> tuple[m.Group, m.ValueTracker]           # updater
def hypercube(dim: int = 5, size: float = 1.0, *, center: np.ndarray | None = None,
              eye: float = 4.0, ratio: float = 0.5, planes: Sequence[tuple[int, int]] | None = None,
              sweep: float = 1.0, wake: bool = False, flat: bool = False,
              anchor: str = "center") -> tuple["HyperCube", m.ValueTracker]   # updater
class HyperCube(m.Group):           # drawn_by_updater = True
    dimensions: int; line_color: m.ManimColor
    size: float; origin: np.ndarray                 # properties, settable
    edges: m.VMobject; corners: m.PMobject; wake: m.VMobject | None
    sweep: m.ValueTracker; angle: m.ValueTracker; rate: m.ValueTracker   # shared with copies
    def project(self, angle: float, sweep: float | None = None) -> np.ndarray   # (2**n, 3)
    def vertices(self) -> np.ndarray
    def cells(self) -> list[m.VMobject]
    def flash_cells(self, *, lag: float = 0.3, duration: float = 0.35, color=None,
                    fill: float = 0.0, order: Sequence[int] | None = None) -> m.Animation
    def flash_corners(self, *, lag: float = 0.05, duration: float = 0.4,
                      color=None) -> m.Animation
    def luster_to(self, k: float, *, run_time: float = 1.0) -> m.Animation
    def spin(self, rate: float = 0.3) -> Self       # an updater; spin(0) stops it dead
    def restroke(self, shot: Shot | None = None) -> Self
class SweptCube(m.Group):           # drawn_by_updater = True
def sphere_through(center: np.ndarray | None = None, *, radius: float = 0.591, h: float = 0.0
                   ) -> tuple[m.Group, m.ValueTracker]      # updater; drawn_by_updater
def sections(solid: m.Mobject, *, count: int = 9, color=None) -> "Sections"   # .heights
def wire_box(a: np.ndarray, b: np.ndarray, *, dashed: bool = True, color=None,
             px: float = 1.5) -> "WireBox"                  # .lo .hi .corners
class WireBox(m.Group):
    def face(self, which: str = "top", *, color=None, px: float = 2.0) -> m.VMobject
def solids(*, center: np.ndarray | None = None, radius: float = 3.0) -> "Solids"
class Solids(m.Group):
    def parade(self, duration: float, *, turns: float = 0.25) -> m.Animation
def check_opaque(scene: m.Scene) -> None            # raises TranslucentMeshError
def guard(scene: m.Scene) -> Callable[[], None]
def translucent_meshes(mobjects: Iterable[m.Mobject]) -> list[m.Mobject]
class TranslucentMeshError(ValueError): ...
```

- The sheet's `lit` rectangle carries the material of bible § 6.2; `cover` is the same rectangle
  in `GROUND` without material at z 0, under the `drawing` (the town at `detail`, figures unlit,
  clipped 4 u inside its edges). `Sheet`, the section ring, `SweptCube`, `HyperCube`, `Sections`, and
  `WireBox` have `restroke`, so 3D zooms (which scale the frame) keep their strokes on screen.
- **Light.** `rig()` builds its lights from subclasses that blend `intensity` with their keyframes,
  so `set`, `lamp`, and `lamp_off` are pure tweens (a flash is one `set` with `rate_func=
  m.there_and_back`); `swing` and `swing_home` turn the key's direction about the vertical and are
  procedures, so they overlap `set` freely (turn the key only through them). `lamp` kindles a
  `PointLight` (a view uses its first eight lights). `focus` (between plays) hands the key's light
  to a spot aimed at `center`, as bright there, with a shadow map fitted to the region (choose a
  radius that covers what the shot shows; 30 to 40 u for S18A); `unfocus` gives it back.
- `card_cube` records each card's place (`.homes`); `place` lays one card (it glides to 0.6 u
  above its place and drops onto it in the last 0.25 s, landing at `run_time`; frame by frame);
  `stack(start=k)` lays cards k and up, 0.4 s apart (`run_time=None` the natural length; 6.0 holds
  the Cube; a shorter one brings the cards closer). `swept_cube`'s tracker is the height the Square
  has risen; it moves whole, its rider with it. `tesseract`'s tracker is the angle of a double
  rotation (x-w and half of it in y-z), projected from w = `eye_w`; it draws exactly as in pass 1.
- `hypercube`: a cube of 1 to 8 dimensions made by motion (axes 1 to 3 x, y, z; the fourth a
  perspective from `eye` half-sides out; 5 to 8 fixed oblique directions); `EDGE` below four
  dimensions, `SPACE["tesseract"]` from four up, 2 px over a 7 px glow band. `size` is the side of
  the cube it is swept from, so at sweep 0 an n-cube is exactly `hypercube(n − 1, size)`; tween
  `fig.sweep` 0 to 1; `anchor="start"` grows it out of the lower one in place; `wake=True` leaves
  faint copies; `flat=True` lays it in a 2D scene's plane with the book's oblique third axis;
  `cells()` gives the 2n bounding (n − 1)-cubes (tween their paint, never their points);
  `flash_cells`, `flash_corners`, and `luster_to` are keyframe tweens of paint; `m.Create(fig)` draws
  every part together. One updater draws it (`drawn_by_updater`: `clear_shot` keeps its updaters
  when it is kept). Keep the key's shadows off while hypercubes show.
- `sections(solid)`: its `count` horizontal sections as dashed `STONE` outlines at their heights
  (circles, squares, triangles, pentagons, and decagons by solid; from `solids()`, a pearl, or an
  upright `Sphere`, `Cylinder`, `Cone`, `Cube`, `Prism`); it does not touch the solid. `wire_box`:
  the twelve edges of an axis-aligned box, dashed (bible § 1.4) or solid; `face(which)` a face's
  outline as a new `EDGE` path. `solids()` sets the parade of § 19 (cylinder, cone, square pyramid,
  triangular prism standing on a triangle, cube, dodecahedron resting on a face, sphere) on a ring.
- `TiltScene.setup` installs `guard` and `tear_down` runs `check_opaque`: no translucent meshes
  (Appendix C ruling 6).

### 11.11 `flatland/scene.py`

```python
HOLD: float = 0.35                                   # ruling 23b: a line holds its last word + HOLD
QUOTE_CHARS: int = 40
CARD_CUES: dict[int, str]                            # section number -> card phrase (sound.md § 2.3)
BREATH: dict[str, object]                            # offset, zoom, speed of the breathing drift
def card_cue(section: str) -> str | None
def hold_time(duration: float, last_word_end: float | None) -> float
def split_speech(speech: m.Speech) -> tuple[m.Speech, m.Sound | None, Fraction | None]

class FlatMixin(ScoreMixin):
    section: ClassVar[str] = ""                  # the line file's stem: "s04", "s00_front", "s12b_part2_title"
    part: ClassVar[str | None] = None            # None: the class name ("S04A")
    background: ClassVar[m.ManimColor] = GROUND
    lift: ClassVar[float] = 8.0
    start_width: ClassVar[float] = STREET
    start_center: ClassVar[tuple[float, float]] = (0.0, 0.0)
    voice = cast.NARRATOR
    ground: Ground
    screen: m.Group                              # the static screen layer
    screen_live: m.Group                         # the live screen layer
    def setup(self) -> None
    # the book
    @property
    def book(self) -> lines.Section
    @property
    def part_lines(self) -> list[lines.Line]
    def line(self, line_id: str, *animations: m.Animation, cues: Sequence[str] = (),
             pause: float | None = None, breathe: bool = True, speaker: Any = None,
             label_at: Any = None) -> m.Speech
    def lines_until(self, last_id: str, *, breathe: bool = True) -> None
    def say(self, script: str, *animations: m.Animation, voice: Any = None) -> m.Speech
    def beat(self, seconds: float, *animations: m.Animation, breathe: bool = True) -> None
    def predict(self, line_id: str, phrase: str | None = None, *, edge: str = "start") -> float
    def time_of(self, line_id: str, phrase: str | None = None, *, edge: str = "start") -> float
    def quote(self, text: str, *, at: np.ndarray | None = None, size: float = 52,
              width: float = 9.0, lines: Sequence[str] | None = None,
              shot: Shot | None = None) -> m.Animation
    # structure
    def part_open(self, card: str | None = None) -> None
    def part_close(self, *, to: str = "auto") -> None        # "auto" "black" "ground" "none"
    def play(self, *animations: m.Animation, **options) -> None
    # camera
    def shot(self, center: np.ndarray, width: float) -> None
    def pan(self, center: np.ndarray, *, run_time: float | None = None,
            rate_func: Callable[[float], float] | None = None) -> m.Animation
    def zoom(self, width: float, center: np.ndarray | None = None, *,
             run_time: float | None = None, restroke: bool = True,
             rate_func: Callable[[float], float] | None = None, log: bool = False) -> m.Animation
    def frame_on(self, *mobjects: m.Mobject, margin: float = 1.0,
                 run_time: float | None = None) -> m.Animation
    def follow(self, target: m.Mobject, *, lag: float = 0.5, deadzone: float = 0.3) -> None
    def unfollow(self) -> None
    def view_rect(self) -> tuple[float, float, float, float]
    def drift(self, mob: m.Mobject, velocity: np.ndarray, *, duration: float) -> m.Animation
    def stop_drift(self, mob: m.Mobject) -> None
    def cut_now(self, *fade_out: m.Mobject, fade_in: Sequence[m.Mobject] = ()) -> m.Animation
    # the screen layer
    def add_to_screen(self, *mobjects: m.Mobject, live: bool | None = None) -> None
    def remove_from_screen(self, *mobjects: m.Mobject) -> None
    def veil(self, color, opacity: float = 0.0, *, z: int = 40) -> m.Mobject
    def blind(self, on: bool = True, *, run_time: float = 1.2) -> m.Animation
    def background_to(self, color, *, run_time: float = 1.0) -> m.Animation   # procedure
    # sight
    def sight(self, viewer: Viewer, *, world: Iterable[object] | None = None,
              fog: Fog | None = None, label: str | None = None, cone: bool = True,
              curve: bool = False, row: int = 0, n: int | None = None) -> SightStrip
    def unsight(self, row: int | None = None) -> m.Animation
    # sound (ScoreMixin, docs/sound.md § 8): bed, bed_gain, bed_stop, silence, sting,
    # word_time, record_line; shims:
    def music(self, cue: str, *, gain: float = 0.0, fade_in: float | None = None) -> str
    def music_stop(self, clip: str = "music", *, fade: float = 2.0) -> None
    def sfx(self, name: str, *, gain: float = 0.0, pan: float | None = None, **params) -> None
    # housekeeping
    def clear_shot(self, *keep: m.Mobject) -> None
    def restroke_all(self, shot: Shot | None = None) -> None
    def tear_down(self) -> None

class FlatScene(FlatMixin, m.Scene): ...         # FlatlandScene is the same class
class TiltScene(FlatMixin, m.ThreeDScene):
    flat_preview: ClassVar[bool] = False          # or FLATLAND_FLAT=1: built as a 2D scene
    @classmethod
    def flat_wanted(cls) -> bool
    is_flat_preview: bool                         # property
    def tilt(self, phi: float = 58 * m.DEGREES, *, theta: float = -90 * m.DEGREES,
             focal: float = 18.0, run_time: float = 3.5) -> m.Animation
    def flatten(self, *, run_time: float = 2.5) -> m.Animation
    def lift(self, mobject: m.Mobject, height: float, *, run_time: float = 4.0) -> m.Animation
    def cover(self, color=None, opacity: float = 1.0, *, run_time: float = 0.6) -> m.Animation
    def cut_to(self, *, phi: float | None = None, theta: float | None = None,
               focal: float | None = None, frame_center: np.ndarray | None = None,
               width: float | None = None) -> m.Animation
class SpaceScene(TiltScene):                     # background SPACE_VOID, lift 0
    rig: Rig; sheet: Sheet; overlay: m.VGroup | None
    sheet_size: ClassVar[tuple[float, float] | None]; sheet_center: ClassVar[tuple[float, float] | None]
    sheet_town: ClassVar[tuple | None]; sheet_detail: ClassVar[str] = "auto"
    sheet_overlay: ClassVar[tuple | None]
    def look_down(self, center: np.ndarray, height: float, *, run_time: float = 3.0) -> m.Animation
    def orbit(self, rate: float = 0.03) -> None
    def stop_orbit(self) -> None
    def bloom_to(self, value: float, *, run_time: float = 1.0) -> m.Animation   # procedure
    def land(self, center: np.ndarray, width: float, *, lift: float = 8.0) -> None
class LineScene(FlatScene):                      # background LINE_VOID, lift 0, start_width LINE
    world: LineWorld
class PointScene(FlatScene): ...                 # background POINT_VOID, lift 0, start_width POINT
class PrologueScene(TiltScene):                  # background POINT_VOID, lift 0, no lights
    def become_ground(self, *, run_time: float = 2.0) -> m.Animation
```

**`setup`.** Sets the background; adds `camera.frame` to the scene; builds the screen layer as two
groups. *Static* members (labels, the dagger, the compass, veils, the ground) are children of the
frame in 2D and ride every tween of it (pinned with `add_fixed_in_frame_mobjects` in 3D). *Live*
members, which change by themselves while lines play (the sight strip, `LineSight`, counters,
tallies), are kept out of the frame's family and carried with it by the scene (a frame tween
recomposes its whole family from the play's start and would undo their changes). Puts the
`Ground` in the screen layer in 2D (in a `TiltScene` it is a child of the frame in the plane at
z 0, with a `GROUND` cover path that fades in during `tilt` and out during `flatten`); scales the
frame to `start_width` at `start_center` and calls `style.set_shot`; adds one silent stereo
sample so the part's audio track is stereo; loads the part's lines and sets the line cursor to
the first. `SpaceScene.setup` adds the rig and a `Sheet` (2.5 × `start_width` by 0.7 of that,
unless `sheet_size`; around `sheet_center`, default `start_center`; `sheet_town`, `sheet_detail`;
`sheet_overlay` draws a rectangle of the town again at "plan", kept as `self.overlay`) with the
cover on; play `self.sheet.reveal()` as the camera tilts. `LineScene` builds `self.world` (a
`LineWorld`, not added) after the LINE shot is set.

**`line(line_id, *animations, cues=(), pause=None, breathe=True, speaker=None, label_at=None)`**
speaks one line:

1. Looks the line up; it must be the part's next unspoken line, else `ValueError` (the book is
   spoken in order and whole, brief § 1). Lines of kind `title` are spoken only by `part_open`.
2. Builds the script with `lines.cue(text, *cues)`; with cues there must be one animation per cue,
   in order, each starting on its phrase and lasting at least as long as its words; without cues
   every animation spans the whole line.
3. Speaks with `cast.voice(line.speaker)`. **Ruling 23b:** the speech is split (`split_speech`):
   the head, to the last word's end plus `HOLD` (0.35 s), holds the scene and makes the captions,
   the ducking, and `word_time`; the reverb tail is added as a plain `m.Sound` at the head's end
   (no caption, no ducking); a tail shorter than 0.35 s is not split. In the same group: the
   breathing drift (bible § 8.2) unless `breathe=False` or a camera move is among the animations or
   `follow` runs; the speaker label if the line has one (bible § 7.7; `label_at` "beside",
   "screen_ll", "screen_lr", or a point; in a `SpaceScene` or a tilted `TiltScene` the screen
   layer's lower left; at least 1.2 s on screen); the dagger for a `footnote`; `speaker.speak()` if
   `speaker` is given and the line is not the narrator's (anything with `speak()`: a figure, a
   Linelander, the Monarch).
4. Waits the line's pause (or `pause`), breathing, and returns the head `Speech`.

`lines_until(last_id)` speaks every remaining line up to and including `last_id` with breathing
only; `say(script, *animations)` speaks text outside the line files (bracketed spans, ruling 23b
too); `beat(seconds, *animations)` plays without narration. `predict(line_id, phrase)` is the scene
time a phrase of an unspoken line will be said if the lines from the cursor on are spoken back to
back with their file pauses (each counted for its hold); `time_of` gives it for a spoken line as
spoken. `quote(text)` is a cue's animation: an on-screen quotation (bible § 7.7) that fades out by
itself 1 s after the line, at most two lines of `QUOTE_CHARS` characters (`lines=` chooses the
break, `shot=` sizes it for a shot reached by a zoom in its line). `tear_down` holds the last
frame while a tail still rings.

**`part_open(card=None)`.** For the first part of a section: the section card (bible § 7.3) and
its title line, with the section's card phrase (`card_cue`; `card=""` none, a name that one)
unless one was stung at that moment; the card lies in the world over the frame and breathes with
its title line (in 3D, if the camera is already tilted or covered, it is pinned over the cover).
For later parts: 0.6 s from the bare ground into the world (a veil over every screen-layer member
already there; a ground faded to a flat color veils in that color; a lifted `TiltScene` from a
`GROUND` path). A section without a title line (the front matter, the Part II title) gets no
card. A scene with `section = ""` speaks nothing. **`part_close(to="auto")`** raises `ValueError`
naming any line of the part not spoken; fades to black in 1.0 s after a section's last part, else
to the ground in 0.6 s ("black", "ground", or "none" force it; after `become_ground`, "ground" ends
on the ground). The beds are the mixin's (a 2.0 s end fade, or a carry).

**Camera.** `shot` cuts: moves and scales the frame (the screen layer with it), sets the current
shot, and restrokes every styled mobject in the scene. `pan` and `zoom` return the frame's tween,
moving from the frame as it is when they begin (after a cut made in between); default run times
follow bible § 8.2 (a pan of more than 1.5 frame widths and a zoom of more than ×4 warn);
`rate_func` replaces `smooth`; `log=True` moves the width geometrically. `zoom(restroke=True)`
restrokes each styled mobject in the same play (a tween, or each frame for one driven by updaters
or with `restroke_live`), including those an animation of the play brings in (from the moment it
does, widths only), and when a play that changed the frame's width ends, every styled mobject is
restroked for the new shot (paths a dissolve is breaking keep their dashes). `frame_on` fits
mobjects through `zoom`. `follow` adds a `dt` updater on the frame; `unfollow` removes it.
`view_rect()` is the frame's rectangle now. In 3D, `zoom`, `shot`, `cut_to(width=)`, and `land`
scale the frame and the pinned layers (the visible width, ruling 26); the zoom tracker stays at 1.
`drift(mob, velocity, duration=)` is an instant that attaches a dt updater moving `mob` by exactly
`velocity × duration` through lines and pauses (`stop_drift`, `clear_shot` end it). `cut_now(
*fade_out, fade_in=())` is a hard cut on a cue's first frame (`style.HARD`), detaching every strip.

**3D.** `TiltScene.setup` sets `phi=0, theta=-90°, focal_distance=60, zoom=1` (bible § 6.2) before
anything is added; its screen layer is laid out around the origin in screen units. `tilt` and
`flatten` return tracker tweens (camera moves); `lift(mobject, height)` raises the mobject and the
frame's center together while tilting. `cover(color=None, opacity=1.0)` tweens one full-frame path
at z 19 in the pinned layer (the only way to fade a 3D frame; `color=None` keeps its color,
`SPACE_VOID` for a new cover); pinned members at z 20 or more draw over it, by z, then in add
order; `run_time=0` is a cut; `clear_shot` keeps it. `cut_to` is an instant camera change (the
trackers jump, the frame moves to `frame_center` and takes the visible `width`); written as a
statement it lands as the next line, beat, or play begins, and that line's breath, label, zooms,
and pans follow it; given to a cue it lands on the cue's first frame. `SpaceScene.bloom_to` tweens
the camera's bloom (a procedure); `land(center, width, lift=8.0)` sets a frame identical to a
`FlatScene` shot (straight down, the sheet taken away, a standard ground under the drawing):
do it under a cover. `PrologueScene.become_ground` turns the last page into the ground. With
`flat_preview` (or `FLATLAND_FLAT=1`) a `TiltScene` is built as a 2D scene for `manimgx inspect`
(`tilt`, `flatten`, and `lift` become waits of their run times, `cut_to` keeps its center and
width); `tools/render_film.py` never renders a preview.

**The screen layer.** `add_to_screen(*mobjects, live=None)` places mobjects laid out in screen
units (a frame 14.222 × 8 centered on the origin) for the frame as it is; `live=None` chooses the
live layer when any member of a mobject's family sets `screen_live` or is a `DecimalNumber`. A
member must lie inside the frame. `remove_from_screen`, `m.FadeOut`, `m.Uncreate`, and
`self.remove` of a member take it out of its group at any depth (the frame's family is never
split); `remove_from_screen(self.ground)` takes the lift away. The dagger moves left of whatever
holds the top right corner (the compass). `veil(color, opacity, z=40)` is a full-frame rectangle
in the screen layer; `blind(on)` a `GROUND` rectangle at z 19 over the plan, under the strip;
`background_to(color)` the camera's background (the ground's lift or a sheet hides it until it
goes).

**Sight.** `sight(viewer, world=None, ...)` builds a `SightStrip` over `world` (default: every
figure and inanimate object in the scene but the viewer), attaches it hidden, and returns it; play
its `show()` in a line. One strip per `row` (0, or 1 above it); a new strip replaces a hidden one
in its row at once, and one still showing stays until it hides. `n=` is its number of rays.
`unsight(row=None)` returns every attached strip's `hide()` (or one row's).

**Housekeeping.** `clear_shot(*keep)` detaches every strip, stops following and drifts, stops rain
it removes, clears every updater, and removes everything but the camera frame (with the screen
layer, the ground, and `TiltScene.cover`), the lights and sheet of a 3D scene, and `keep`. A kept
swaying Woman is stood straight first (`Woman.unsway`); a kept `world.Rain` and a kept mobject
drawn by its updater (`drawn_by_updater`: a hypercube, a swept cube, `sphere_through`) keep their
updaters. `restroke_all(shot)` restrokes every styled mobject in the world. A `tear_down` override
must call `super().tear_down()` last, after its final play. `add` gives a `world.Rain(area=None)`
the camera frame.

### 11.12 `flatland/music.py`

*Superseded* by docs/sound.md § 8.1 and § 8.3 (Appendix C ruling 1): the cues, levels, folders
(`ROOT/music/`), and `ScoreMixin` are sound.md's. The text below is kept for the record only.

```python
MUSIC_DIR: Path                     # ROOT / "film" / "music"
VERSION: int = 1                    # raise to synthesize every cue again
BED, CARD, DUCK = -24.0, -18.0, 10.0   # dBFS RMS of beds and of card phrases; dB of ducking

@dataclass(frozen=True)
class Cue:
    name: str; seconds: float; loop: bool; level: float; notes: str

CUES: dict[str, Cue]
def sound(name: str, *, seconds: float | None = None) -> m.Sound
```

`sound` synthesizes a cue with `numpy` at 48 kHz in stereo, levels it, writes it once as FLAC to
`film/music/<name>-v<VERSION>.flac`, and returns `m.Sound(path)`. The instruments, all synthesized,
are a **music box**, inharmonic tine partials at f × (1, 2.76, 5.40, 8.93) with amplitudes
(1, 0.35, 0.12, 0.05) and decays (1.2, 0.5, 0.25, 0.12) s, 2 ms attack; **pluck**, Karplus-Strong at
damping 0.996; **pad**, three sines detuned ±4 cents, 1.5 s attack, 2 s release, spread left and
right; **drone**, a sine with its third harmonic at 0.3; a one-pole low-pass and a feedback-delay
room (0.6 s) where noted.

The **Flatland theme** (brief § 11) is in A minor, three-four, at ♩ = 96 (a bar is 1.875 s), a music
box over a soft pluck on each downbeat.

| Bar | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| melody (quarters) | A4 C5 E5 | D5 (dotted half) | C5 B4 A4 | E4 (dotted half) | F4 A4 D5 | C5, B4 (half) | A4 G♯4 B4 | A4 (dotted half) |
| bass | A2 | D3 | A2 | E2 | F2 | D3 | E2 | A2 |

| Cue | Where | Music | Length | Level |
| --- | --- | --- | --- | --- |
| `theme` | Part I beds | the theme, then bars 1 to 8 an octave up with a pad on A minor and D minor | 30 s loop | `BED` |
| `card` | section cards | theme bars 1 and 2 with a pad, tail let ring | 6.0 s | `CARD` |
| `part_card` | Part cards, the Contents | theme bars 1 to 8 at ♩ = 72 with pad | 20 s | `CARD` |
| `sedition` | § 8 to § 10 | A major, two-four, ♩ = 132: the theme's contour in major, plucks and noise ticks, bright | 16 s loop | `BED` |
| `drain` | § 10's end | `sedition` slowing from 1.0 to 0.5 speed over 6 s, falling in pitch, then silence | 8 s | −22 |
| `lineland` | § 13, § 14 | drone on A2 and E3 beating at 0.2 Hz; a monotone chant on A3 in pulses | 20 s loop | −26 |
| `chorus` | § 13's marriage | 101 pulses at 2 a second; at the 51st the four voices: A2, E3, A4, C♯5 | 55 s | −20 |
| `stranger` | § 15, the Presence | a cold high cluster, E6 and F6 sines with slow tremolo | 10 s | −30 |
| `spaceland` | § 18, § 19 | the first full harmony: pads on A, F♯m, D, E (4 s each, open voicing) with rising music-box arpeggios in sixteenths at ♩ = 72 | 32 s loop | −22 |
| `ascent` | § 19's dimensions | `spaceland` with an endlessly rising tone ladder (Shepard), stopped by the crash | 30 s | −22 |
| `dream` | § 13's opening, § 20's vision | pad on A minor add 9, slow swells | 20 s loop | −28 |
| `pointland` | § 20 | one held tone: a pure 440 Hz sine with 0.3 Hz tremolo (brief § 11) | 15 s loop | −32 |
| `prison` | § 22 | solo music box, theme bars 1 and 2 at ♩ = 60, then 4 s of rest, with the room | 24 s loop | −26 |
| `credits` | credits | the theme, then its major form over the `spaceland` chords | 90 s | `CARD` |

Music sits well under the voice, with beds ducking 10 dB under speech (`ManimGX` ducks under every
`Speech`), rising in the pauses, and loudest on cards.

### 11.13 `flatland/sfx.py`

*Superseded* by docs/sound.md § 6 and § 8.2 (Appendix C ruling 1): the effects, their levels, and
`ROOT/sfx/` are sound.md's. The text below is kept for the record only.

```python
SFX_DIR: Path                       # ROOT / "film" / "sfx"
def sound(name: str, *, seconds: float = 1.0, seed: int = 0, **params) -> m.Sound
```

Effects are synthesized and cached like the music (`film/sfx/<name>-<params hash>.flac`).

| Name | Where | Synthesis | Level |
| --- | --- | --- | --- |
| `peace_cry` | Women in public (§ 4) | 196 Hz sine with 392 Hz at 0.3, tremolo 5 Hz at depth 0.2, 0.3 s attack | −36 dBFS RMS |
| `tap` | feeling (§ 5) | a 2 kHz burst of 12 ms with a 30 ms decay and a click | −24 peak |
| `rain` | rain (§ 2, § 15) | pink noise band-passed 1 to 6 kHz, with sparse 4 kHz drop clicks | −30 RMS |
| `chime` | rain's interval (§ 2) | bell partials on 660 Hz | −24 peak |
| `low_tone` | the unseen Sphere speaks (§ 15 to § 17) | 55 and 110 Hz sines swelling in 0.5 s | −28 RMS |
| `sweep` | the Sphere crossing the plane | a sine whose pitch follows the section's radius, 220 to 440 Hz | −30 RMS |
| `chirp_field` | Lineland in motion (§ 13) | Poisson chirps, 3 to 6 kHz, 40 a second, silent when they stop | −32 RMS |
| `pulse` | a Linelander's voice (§ 13, § 14) | sine blips: bass 110 Hz, tenor 220 Hz, contralto 440 Hz, soprano 880 Hz | −28 peak |
| `bell` | § 14's breakfast-bell | three strikes of bell partials on 880 Hz | −18 peak |
| `footsteps` | the Wife's retreating footsteps (§ 16) | soft low taps, two a second, fading | −30 peak |
| `lock` | the cupboard (§ 17) | two clicks | −24 peak |
| `glass` | the half-hour glass (§ 15) | a filtered noise trickle | −34 RMS |
| `hiss` | 120,000 Isosceles hissing (§ 10) | broadband noise, slow amplitude waves | −26 RMS |
| `snap` | violence (bible § 2.7) | a 25 ms noise burst with a 1.5 kHz click | −18 peak |
| `crash`, `thunder` | the fall (§ 19) | a low noise burst with a 40 Hz thump; brown noise swelling 3 s | −14 peak |
| `point_hum` | the Point (§ 20) | a 120 Hz buzz with harmonics, very soft | −34 RMS |

No sound is louder than the narration's peaks; nothing is sampled.

### 11.14 Tools

- `tools/check_lines.py` (exists) must pass for a section before its scenes are written.
- `tools/voice_lines.py` (exists) speaks a section's lines into `film/voice/` before rendering;
  `tools/voice_daemon.py` voices in the background and runs `tools/clean_voice.py` before every
  sweep (docs/rulings.md 23).
- `tools/render_film.py` renders the playlist of parts in film order (sections, then parts in the
  line files' order), one process per part, into `renders/` (`<file>-<Scene>.mp4`, a 32-bit float
  `.wav` of exact length, `.srt`, `.json` record, `.log`); it skips parts whose inputs have not
  changed and never joins. `python tools/render_film.py [--only s04] [--jobs 2] [--force]
  [--list]`; `--file F --section S --lines DIR` for a scene file outside the playlist. A part always
  renders as written (`FLATLAND_FLAT` is removed from the worker's environment). The record lists
  each spoken head under `"speech"` with its `"play_end"`, and the reverb tails under `"tails"`.
- `tools/draft.py S04A [-t 10,40,end] [--flat] [--out DIR]` renders a part at 960 × 540, 15 fps,
  ultrafast into `drafts/`, runs `manimgx inspect` (storyboards and the layout report; `--flat`
  inspects a `TiltScene`'s flat preview), and pulls one PNG per line, taken at the end of the play
  that speaks it (its `"play_end"`), or per given time; its bed carries go to `<out>/carry/`.
- `tools/flat_check.py SCENE [-t TIMES] [--file F --section S --lines DIR] [--out DIR]` checks a
  `TiltScene`'s flat stretches with `manimgx inspect` on its flat preview (S17, S22B); it exits
  with inspect's code.
- `tools/join_film.py [--only ...] [-o build/x.mp4]` joins the rendered parts with zero drift
  (video stream-copied, each part listed with its exact length, since `ffmpeg`'s edit lists are
  whole milliseconds and drifted 3.6 ms over the film; the parts' float WAVs concatenated,
  mastered by `tools/master.py` to −16 LUFS and −1.5 dBTP, encoded once as AAC; captions merged
  at frame-count offsets and
  reflowed to the usual subtitle limits: a cue under 5/6 s, or read faster than 22 characters a
  second, joins its neighbor of the same spoken line or is held into the pause after it, and a
  cue has at most two lines of 42 characters; chapters), and
  verifies the result: `build/Flatland.mp4` and `build/Flatland.srt`. Its last step (unless
  `--no-retime`) is `tools/retime_film.py`.
- `tools/retime_film.py [FILM] [-o OUT] [--srt S]` gives a joined film's video new decode times,
  without re-encoding (the method and its measurements are in its docstring), so that seeks land
  on time and `VLC` and Windows' `Media Foundation` play picture and sound in sync.
- `tools/check_mix.py S04A` (the scene's stems), `--renders` (the parts' soundtracks), `--film`
  (the finished film's loudness), sound.md § 7.5.
- `tools/render_score.py [names] [--list] [--check-only] [--workers N] [--determinism N]` builds
  and checks `music/` and `sfx/`.

## 12. Scene file template

`film/s04.py`, written against bible § 11. It shows the imports, the parts, lines with and without
cues, figures, camera moves, the sight strip twice, a diagram, official text, music, the section
card (through `part_open`), and a footnote (the dagger comes by itself). The example's parts are
short; real parts run 4 to 8 minutes, and every paragraph gets its own visual idea (brief § 12).

```python
"""§ 4, Concerning the Women.

film/lines/s04.json names the parts (this example stops at s04.022; the real file goes on with
S04C to s04.067):

    "parts": [{"scene": "S04A", "first": "s04.000", "last": "s04.011"},
              {"scene": "S04B", "first": "s04.012", "last": "s04.022"}]

Draft:  python tools/draft.py S04A                (frames per line, storyboards, layout report)
Look:   python tools/draft.py S04A -t 10,40,end
Mix:    python tools/check_mix.py S04A
Final:  python tools/render_film.py --only s04      (renders/s04-S04A.mp4, .wav, .srt, .json)
Join:   python tools/join_film.py --only s04 -o build/s04.mp4
"""

from __future__ import annotations

import numpy as np
import manimgx as m

from flatland import cards
from flatland import diagram as dg
from flatland import figures as fg
from flatland import style as st
from flatland import world
from flatland.scene import FlatScene
from flatland.sight import FOG_CLEAR, FOG_STANDARD, FOG_STREET, Eye, Thing
from flatland.style import p

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi


class S04A(FlatScene):
    """¶ 1 to ¶ 3: wedge and needle; the needle on the table; a Woman's three aspects."""

    section = "s04"
    start_width = st.ROOM

    def construct(self) -> None:
        self.part_open()                                 # the § 4 card and its title line
        self.bed("bed_women", carry=True)                # docs/sound.md § 3.3: carried to S04B

        # ¶ 1  "if a Soldier is a wedge, a Woman is a needle"
        soldier = fg.make("soldier", heading=EAST).move_to(p(-2.4, 0.9))
        woman = fg.Woman(heading=NORTH).move_to(p(2.4, 0.9))     # her side toward him
        self.line("s04.001", soldier.appear(), woman.appear(),
                  cues=("Triangles of the Soldier class", "our Women"))
        self.line("s04.002",
                  m.Indicate(soldier, scale_factor=1.15, color=st.EDGE),
                  self.zoom(st.CLOSE, woman.get_center()),    # one camera move per span
                  cues=("a Soldier is a wedge", "a Woman is a needle"))
        self.line("s04.003", woman.turn_to(EAST), cues=("practically invisible",))  # her back to him

        # ¶ 2  The question hangs; the frame widens, and she turns her side to him again.
        self.line("s04.004", self.zoom(st.ROOM, p(0, 0.9)), woman.turn_to(NORTH))
        self.lines_until("s04.006")

        # ¶ 3  A needle on a table, seen from above with the eye at the table's edge; then a
        # Woman, seen by the Square. The strip shows what the eye at that level sees.
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        edge = dg.segment(p(-5.5, -1.6), p(5.5, -1.6))             # the table's near edge
        needle = dg.segment(p(-0.9, 0.7), p(0.9, 0.7), px=3, color=st.EDGE)
        eye = dg.eye_glyph(p(0, -1.6), facing=NORTH)
        self.line("s04.007", m.FadeIn(needle), m.Create(edge), cues=("needle", "table"))
        strip = self.sight(Eye(p(0, -1.6), NORTH), world=[Thing(needle)], fog=FOG_CLEAR,
                           label="your view, at the level of the table", cone=False)
        self.line("s04.008",
                  m.FadeIn(eye),
                  strip.show(),
                  m.Rotate(needle, np.pi / 2, about_point=p(0, 0.7)),  # end-ways: a point
                  cues=("your eye", "whole length", "end-ways"))
        square = fg.character("square", heading=NORTH).move_to(p(0, -2.1))
        lady = fg.Woman(heading=EAST).move_to(p(0, 0.7))           # her side toward him
        self.line("s04.009",
                  m.AnimationGroup(m.FadeOut(needle), m.FadeOut(eye), m.FadeOut(edge),
                                   square.appear(), lady.appear()),
                  cues=("our Women",))
        strip.look_from(square, label="the Square's view").see([lady]).set_fog(FOG_STANDARD)
        self.line("s04.010", lady.turn_to(SOUTH), cues=("the end containing her eye",))
        self.line("s04.011", lady.turn_to(NORTH), cues=("the back",))   # the Invisible Cap
        self.beat(1.0, self.unsight())
        self.part_close()


class S04B(FlatScene):
    """¶ 4 to ¶ 8: collisions; the Code, with its footnote."""

    section = "s04"
    start_width = st.STREET
    start_center = (-558.0, 70.0)                        # the Square's street (bible § 3.3)

    def construct(self) -> None:
        self.bed("bed_women", carry=True)                # continues S04A's bed from 0 s

        # ¶ 4  Each collision worse than the last: a Tradesman, a Working Man and a Private
        # pass the Square ever closer; then a Woman comes back foremost, and we cut away.
        self.add(world.TOWN.build((-590, 50, -526, 92), detail="plan"))   # before part_open:
        square = fg.character("square", heading=NORTH).move_to(p(-549, 66))   # the veil
        tradesman = fg.make("tradesman", heading=SOUTH).move_to(p(-547.8, 76))  # reveals it
        workman = fg.make("workman", heading=SOUTH).move_to(p(-550.1, 79))
        private = fg.make("soldier", heading=SOUTH).move_to(p(-548.6, 82))
        self.add(square, tradesman, workman, private)
        self.part_open()                                 # 0.6 s from the bare ground
        self.beat(0.5)                                   # at least 1.0 s before the first line
        self.line("s04.012", self.zoom(st.ROOM, p(-549, 70)))
        self.line("s04.013",
                  tradesman.walk_to(p(-547.8, 60)),
                  workman.walk_to(p(-550.1, 60), speed=fg.HURRY),
                  cues=("a respectable Triangle", "a Working Man"))
        woman = fg.Woman(heading=NORTH).move_to(p(-549, 71.5))   # her back toward him
        self.line("s04.014",
                  private.walk_to(p(-548.6, 60), speed=fg.MARCH),
                  woman.appear(),
                  cues=("a Private Soldier", "run against a Woman"))
        strip = self.sight(square, fog=FOG_STREET)
        self.line("s04.015",
                  strip.show(),
                  woman.walk_to(p(-549, 68.4), sway=None, turn=False, speed=fg.STROLL),
                  cues=("invisible", "always to avoid collision"))
        self.play(self.unsight(), run_time=0.4)
        self.clear_shot()                                # cut before any contact (bible § 10)

        # ¶ 5  The laws differ by State, harsher toward the South (§ 2: the pull is stronger).
        self.shot(p(-558, 40), st.TOWN)
        self.add(world.TOWN.build((-640, -20, -476, 100), detail="plan"))
        south = world.south_field((-640, -20, -476, 100), spacing=8.0)
        self.line("s04.016")
        self.line("s04.017", self.pan(p(-558, 10), run_time=6.0), m.FadeIn(south, lag_ratio=0.02),
                  cues=("Southern and less temperate climates", "much more stringent"))
        self.line("s04.018")                             # then a cut: TOWN to HOUSE is over ×4

        # ¶ 6  Law 1 and its footnote: the Eastern door, for Females only.
        self.clear_shot()
        self.shot(p(-576, 28.5), st.HOUSE)
        house = world.House(p(-576, 30))
        wife = fg.Woman(heading=WEST).move_to(house.outside("women", distance=2.2))
        law = cards.official("The Female Code",
                             ["Every house shall have one entrance in the Eastern side, "
                              "for the use of Females only."]).move_to(p(-576, 24.0))
        self.add(house, wife)
        self.line("s04.019",
                  m.FadeIn(law),
                  m.Flash(house.door("women"), color=st.EDGE, flash_radius=0.35),
                  wife.walk_to(house.door("women") + 0.3 * m.LEFT, sway="tick"),
                  cues=("Every house", "the Eastern side", "becoming and respectful manner"))
        self.line("s04.020", m.FadeOut(law))             # "A note: ...": the dagger shows itself

        # ¶ 7  Law 2: the Peace-cry in every public place.
        self.clear_shot()
        self.shot(p(-567, 58), st.STREET)
        self.add(world.TOWN.build((-590, 40, -544, 80), detail="plan"))
        walker = fg.Woman(heading=NORTH).move_to(p(-567, 54))
        self.add(walker)
        self.line("s04.021", walker.walk_to(p(-567, 60), sway="tick"),
                  walker.peace_cry(6.0), cues=("walk in any public place", "Peace-cry"))

        # ¶ 8  Law 3, in the law's own words, over an empty frame.
        self.clear_shot()
        self.shot(p(0, 0), st.ROOM)
        law3 = cards.official("The Female Code",
                              ["Any Female, duly certified to be suffering from St. Vitus’s "
                               "Dance, fits, chronic cold accompanied by violent sneezing, or any "
                               "disease necessitating involuntary motions, shall be instantly "
                               "destroyed."], first=3)
        self.line("s04.022", m.FadeIn(law3, run_time=1.5), cues=("Any Female",))
        self.part_close()
```

## 13. Performance and render settings

### 13.1 What costs, on this machine

| Case (*measured*) | Cost |
| --- | --- |
| 10 s of 2D at 1080p30, 25 figures with full glow, houses, only tweens, `--preset ultrafast` | 6.3 s |
| the same shot with the sight strip running | 32 s |
| the strip's own computation (380 segments, 480 rays) | 9 to 14 ms a frame |
| frame-by-frame `Python` (profiled at 540p) | about 0.15 ms per animated leaf (paint is interpolated even for a plain shift), 0.06 ms per drawn leaf, 25 ms per frame for drawing and encoding |
| lit 3D (sheet, pearl, key with shadows, fill, AgX, bloom), 1080p30 ultrafast | 4.5 s for 4 s of film |
| the same without shadows (360p) | about half |
| the first lit render ever on the machine | about 100 s extra, once (shaders compile) |
| `x264` at `medium` against `ultrafast` (the brief's measure) | 26 s against 5 s per 10 s of simple 2D at 1080p30 |
| rain, one path of about 290 streaks | 35 ms a frame on stock 0.1.1; negligible with the vectorized `subpath_ranges` that `flatland.world` installs (`flatland.scene` imports it) |
| `Figure.seen()` (what the strip asks of a figure) | 0.024 ms a figure (40 figures 1 ms) |
| the sample scene (`film/sample.py`, two parts, strip on one line, a pan, a zoom, labels, a bed carried), 1920 × 1080, 30 fps, `medium`, CRF 16 | 77.3 s of film in 63 to 83 s of rendering over three runs (0.82 to 1.07 × real time, by the machine's other load; `x264` 14 to 28 s of it), plus about 6 s of process start-up per part; drafts at 960 × 540, 15 fps, ultrafast about 0.2 to 0.4 × real time |

A figure has four drawn leaves (two aura copies carrying the glow, the body, one eye dot; the pivot
ring is never drawn), a `lite` figure three, a Woman five, a painted n-gon 3n + 2. A still frame
costs nothing however long it holds, but breathing keeps the camera moving through every line, so
every frame of the film is drawn.

### 13.2 Rules for long scenes

1. Tweens by default. Updaters (the sight strip, `follow`, rain, `Section` updaters, swaying walks,
   `feel_round`, the tesseract and swept cube, `LineWorld.cut_by`) only for the shots that need
   them; end them at the shot's end (`unsight`, `unfollow`, `rain.stop()`, `clear_shot`).
2. In a shot with any updater, keep at most 40 moving figures and 400 drawn leaves; background figures
   `lite`; towns as `detail="plan"` (two leaves for any number of houses).
3. Call `clear_shot()` at every cut that changes place, so nothing off screen stays in the scene.
4. Crowds move by tweens (`Crowd.mill`, `drift`), never by one updater per member.
5. Distant crowds at TOWN or CITY are one `PMobject` of dots; rain is one path.
6. Never typeset per frame; use no `always_redraw` of text, and set counters with `Integer.set_value`.
7. No Boolean shape operations (`Union`, `Difference`) and no `become` of large groups per frame.
8. Never `set_opacity` on a figure (it fills the pivot ring and the glow).
9. In 3D, use one shadow-casting light, materials only in Spaceland, no ambient occlusion, spheres
   at (48, 24), and no stacks of translucent full-screen layers.
10. Seed every generator; no `Python` `random`.
11. `m.config.simulation_rate = 30`, equal to the frame rate, so a `dt` updater steps once a frame.
12. Speak a section's lines with `tools/voice_lines.py` before rendering its parts in parallel (two
    processes missing the same line would both synthesize it and race on the cache).
13. One part per render, one process per part; a part fails whole (no partial cache), so keep parts
    to 4 to 8 minutes.

### 13.3 Render settings

- Every scene file sets `m.config.frame_rate = 30` and `m.config.simulation_rate = 30` at its top;
  the base classes set the background.
- **Drafts.** `python tools/draft.py SNNA` renders at 960 × 540, 15 fps, ultrafast into `drafts/`,
  runs `manimgx inspect` (storyboards and the layout report, 2D only), and writes one PNG per line
  (`-t 10,40,end` for given times). Prefer it to the bare CLI: its bed carries go to
  `drafts/carry/`, while a CLI render or inspect writes `film/out/carry/` (`render_film` then renders
  that part again). `FLATLAND_MISSING=silent` drafts a scene whose cues are not rendered yet.
- **Final.** `python tools/render_film.py --only sNN` at 1920 × 1080, 30 fps, `medium`, CRF 16 (the
  defaults; Appendix C ruling 7 makes them a starting point), into `renders/`. CRF 16 keeps the dark
  gradients free of banding (*measured* with the lift); `x264`'s `slow` would take roughly twice as
  long for little visible gain at this CRF (an estimate, not measured). Then `python
  tools/check_mix.py SNNA` and, for the whole film, `python tools/join_film.py` (into
  `build/Flatland.mp4` and `.srt`, run when the machine is quiet: AAC encodes slowly under load).
- A part is final only when its render reports no layout problems (2D) and no sound cut short.
- Folders `drafts/` and `renders/` sit directly in the project root, because the root is already
  180 characters and Windows paths stop at 260. The narration cache is `film/voice/` (beside the scene
  files); the score and effects are in `music/` and `sfx/` at the root (sound.md § 8).
- The expected total is about 40 parts; simple 2D at `medium` renders at about 2.6 times real time, shots
  with updaters at 3 to 4 times; the whole film in about 10 to 16 hours of rendering, two parts at
  a time (an estimate from the measures above).
- `tools/render_film.py` renders the playlist; `tools/join_film.py` joins it (bible § 11.14). Let
  `tools/voice_daemon.py` finish (or stop it) before parallel renders: `render_film` speaks missing
  lines in its own process, and two writers of one cache entry race on Windows file locks.

## 14. Section by section

Each paragraph gives the section's base classes and parts (from its running time), its motifs, and
its set pieces, so that the script writers plan shots inside one consistent film. Running times
are estimated from the line files (about 234 minutes of narration and pauses in all).

**Prologue, the front matter** (`film/s00.py`, class `S00`, a `PrologueScene`, about 2 min). The
film opens where the reader stands, in Space, looking at a sheet of paper (brief § 2). The sheet
hangs in a black void, unlit, its pages turning like leaves, each carrying the book's own layout
(bible § 7.5). The byline's square draws itself and turns edge-on into a line, the film's first
lesson. The dedication climbs the ladder of dimensions in flat projections (square, cube,
tesseract, two empty frames) and sets "SOLID HUMANITY" over small solids as the camera draws back,
so that they look small. The Contents play silent as a map of the film, Part I a sheet and Part II
a line, a point, and a sheet with space above it. The Part I page lies flat and becomes the ground,
and the camera goes straight down into § 1. The music is `part_card`.

**§ 1, Of the Nature of Flatland** (`S01`, about 5.5 min). The law of the world and the film's two
views. A slow drift over a STREET of every class sliding, turning, and passing establishes the
luminous edge, the faint fills, North up, and the dim inanimate lines; "my universe" pulls back to
TOWN and stops short. The penny and the Tradesman are diagrams, not 3D, because Part I is flat. A
circle flattens through an oval to a line, then the p. 12 figure's three views of the Triangle
appear with vertical scales of 1, 1/7, and 1/30, labeled (1), (2), and (3). The distant coast is a
jagged plan of bays and forelands whose projection collapses to "a gray unbroken line". Then the
sight strip appears for the first time, plan above and strip below, as a Triangle, a Square, a
Pentagon, a Hexagon, and a Circle approach the Square in turn, each the same segment growing and
shrinking (`FOG_STREET`).

**§ 2, Of the climate and houses in Flatland** (`S02`, about 6 min). The book's compass appears;
loose things drift south over a faint field of arrows; a Woman travels north with effort. A chime
sounds and rain sweeps down from the top of the frame over a row of houses, stopped by the roofs,
while herringbone trees in the open country point north. The lost traveler stands motionless on
the desolate plain while a counter runs (the light never changes) until rain shows him North. A
Square and a Lady shuffle over the North side of the way. Showing the windowless house, the camera
passes through a wall into a room with no change of light. The forbidden question plays as
official text and tax stamps; then the Square stands alone among mockers, centered in the frame,
while for the audience only the lift brightens around him (`Ground.tint(EDGE, 0.5)`, light "from
the world of Three Dimensions"). The house is built from the p. 15 figure with its letters O, R, F,
B, and A and its script labels, the roof thickening, a protractor comparing 60°, 90°, and 108°; last
comes the antiquarian's square house in a remote district.

**§ 3, Concerning the Inhabitants of Flatland** (`S03A`, `S03B`, about 9 min). Scale and rank. A
Spaceland ruler beside a full-grown figure fixes eleven inches once for the whole film. The class
ladder climbs from a Woman to an Isosceles whose base narrows from ½ to ⅛ inch with its angle
readout (2.6° to 0.65°), an Equilateral, the Square stepping forward in his gold ("to which class I
myself belong"), a Pentagon, a Hexagon, and polygons gaining sides until the last is a Priest's
circle. The Law of Nature is a family tree of morphs (Square, Pentagon, Hexagon) beside an
Isosceles father and son who do not change; the slow rise of the Isosceles is a protractor opening
over generations; the footnote shows its dagger. The birth of a true Equilateral is played
straight, with rejoicing rings, the Board's instruments, a "Regular" certificate, the child led
away, and a door shut. The Law of Compensation couples a gauge to an angle while the picture holds
on it (bible § 10). Compression in a press, hospital gates, and executions off screen follow, and
the rebellions end in points turned inward and a tally of 120 and 235.

**§ 4, Concerning the Women** (`S04A` to `S04C`, about 14 min). Bible § 12 begins it. After the
wedge and the needle, the needle on the table becomes a Woman before the Square, and the strip
shows her three aspects (a line, a lustrous point, a dim point). Collisions escalate, and the shot
cuts away before contact. The Code appears as official text with the Eastern door, then the
footnote, the Peace-cry's rings, Law 3 over an empty frame, and the laws growing harsher toward
the South on the map. The Women's own danger is a schematic crack. Back-motion as fashion is three
sway studies (`undulation`, `tick`, `copy`) with a husband safe behind each. The apartments are a
Circular household's plan with strip rooms too narrow to turn in. A split frame compares
households, every lustrous point aimed at the Master amid speech rings against a Working Man's
house where the wife turns her back and only the hum is heard. With "Once a Woman, always a Woman",
an Isosceles' angle opens over generations beside an unchanging Woman, and the section ends on a
wide, quiet shot of the whole society.

**§ 5, Of our methods of recognizing one another** (`S05A`, `S05B`, about 13 min). Hearing and
feeling. The reader's gifts (two eyes, perspective, an angle seen whole) are named in flat line
diagrams, never in color or shade (Part I), and the strip then shows the Flatlander's share,
identical lines. Voices are rings with a voice-print glyph for each class, converging higher up,
and an unseen "Polygon" turns out to be an Isosceles. The three introduction formulas play in three
panels, the compound word shrinking as society grows faster. Corners meet with readouts (60°,
90°, 108°, then a decagon against a dodecagon, flickering). "The Felt should stand perfectly
still" ends in a sneeze and a cut. The family calamity is a tree of angle readouts, with the
Ancestor at 59° 30′, the Great Man transfixed "through the diagonal" (abstract), bars closing, and
generations climbing back by 30′; then the Grandfather faces the Board's seven votes with a tear
bright in his eye. The reader's objection plays in a split frame, and touch becomes a protractor.
The Alphabet of angles shows Specimens fettered in a row, a calendar page, and an identical row.
The section ends on a line fading into fog.

**§ 6, Of Recognition by Sight** (`S06A`, `S06B`, about 13 min). The strip's showcase. Fog rolls in
from the frame's edges, and a dry country (`FOG_CLEAR`, every line alike) is set against a foggy
one. Three feet against two feet eleven inches become two dots and a brightness meter. The
Merchant and the Physician are first the p. 31 figures, redrawn with their letters, "Eye-glance",
and the seen bar DAE, then a live approach with `FOG_DENSE` and the brightness curve, a sharp peak
against a broad hump, and a blind test. The Father side-on looks like a Woman until he turns. The
hexagonal Grandson full front (the p. 32 figure) is a plateau with dim shoulders as he rotates. In
the ball-room of rotating Polygons, the strip finally holds alone for several seconds. Then come
Wentbridge's Static and Kinetic professors, jostling one's betters, two childhoods racing, and the
failures turned away by both, a dim tumult and "true mercy". A cold end.

**§ 7, Of Irregular Figures** (`S07A`, `S07B`, about 9 min). Equal-side marks run down a line-up (a
straight Woman, two marks, three, the Square's four, every side), and growing up unrolls each
perimeter into a bar, the bars' range spanned by one bracket labeled *about 3 ft* (no yardstick;
docs/rulings.md 10). If sides were unequal, the readouts diverge and the strip turns
unreadable. The lunch invitation plays first in the strip (a proper Tradesman) and then from above
(a parallelogram jammed in the Men's door). Panic is flashes and broken lines. The reformers' plea
(voice `reformer`) is a life, an infant, siblings, a dotted police line following him, the
inspection frame, a Government Office, and a clerk alone. The rebuttal brings widened doors, a
ticket-collector's tape, and the shop entered "polygonal front foremost", a gentle gradient in the
strip until the triangular back's steep one. The Medical Board's corrections are clean geometry;
an infant's frame is "beginning to set"; the last sentence plays over a still frame, then black
(bible § 10).

**§ 8, Of the Ancient Practice of Painting** (`S08`, about 7 min, music `sedition`). Color arrives.
After a gray gallery seen as a strip, Chromatistes paints, in the book's order, his house, his
slaves, his Father, his Sons and Grandsons, and himself, side by side. A crowd parts for him, and a
split strip compares reading a gray figure with reading a colored one. "Like wildfire", the color
spreads across the town map with § 8's calendar, a few conservative Pentagons holding out, Women and
Priests left gray. The sophism leads to a limit sequence, a polygon of n colored sides blurring as
n grows, which the Priests refuse. A theater audience becomes a band of shifting hues. The showpiece
is the military review, twenty thousand Isosceles facing about from black to orange and purple, the
militia red, white, and blue, the artillery spinning mauve, ultramarine, gamboge, and burnt umber
beside vermilion guns, and the uncolored Circle general laying down bâton and crown.

**§ 9, Of the Universal Color Bill** (`S09A`, `S09B`, about 9.5 min). The University empties, a
lecture falling silent, a diagram fading, the Specimens' place bare. An Artisan reads a Pentagon at
a glance in the colored strip. The Bill comes before the Assembly of the States, seen from above,
as two diagrams being painted. The great confusion redraws the p. 44 figure exactly (M, A, B, C,
and D, the eye at three radii, the tangents at cos θ = 1/3, CD = √2 R); in the strip a Woman and a
Priest both show half red and half green, until the Woman learns to shade her ends and they cannot
be told apart. The Women's game is framed as the narrator's sneer, with the women shown plainly. In
the Circular nursery, an infant reads its parents by gradient until paint arrives and its
inferences collapse. The Irregular Circle works alone.

**§ 10, Of the Suppression of the Chromatic Sedition** (`S10A`, `S10B`, about 11 min). The last
colored years. In a battle seen from above, Polygons serving as private soldiers are overwhelmed
while Squares and Pentagons hold still at the edge. A wife pleads with a Circle, the shot cuts
away, and a tally reaches 23. The impostor, a 4° sliver, paints himself in twelve colors from a
plundered shop, a Dodecagon in the strip and a sliver from above; he meets the maiden in the Market
Place; her marriage and death stay off screen, an empty frame. News crosses the map and the Women
turn away. In the Assembly, 120,000 Isosceles hiss, Pantocyclus stands motionless at the center, and
Chromatistes walks in among the uncolored Circles; the day-long speech runs as a counter while
Pantocyclus walks the perimeter of a diagram of the Bill and block after block turns away. At "Come
death" Chromatistes is transfixed, his colors going out first. The invisible charge follows (Women
back foremost, nothing in a soldier's strip), the doors sealed, fragments, a half-hour counter,
140,000. The purge crosses the map. Then color drains to the South (bible § 5), and last comes the
secret, one touch of color in a University diagram, the manufactory, and a deathbed whisper.

**§ 11, Concerning our Priests** (`S11`, about 7 min). Gray again. On "*That* is my subject", a slow
zoom out stops short, a held breath (no tilt in Part I). In the closed catalog, a door shuts on
each subject the narrator skips (gliding without feet, walls without foundations, rain between the
zones, hills, mines, trees, harvest, a linear tablet). A motionless Circle sits at the center of
the town map with fine lines running to busy districts. To show that no Circle is really a
Circle, a polygon grows from 3 to 300 sides at a fixed perimeter of three feet while the
magnifier rides its edge with side-length readouts, a pin-head beside the 600-gon's side, and a
counter races to 10,000 "by courtesy" with the true count kept beside it. Then come the forbidden
touch and the generation ladder against the Circles' thinning line. In the Gymnasium an infant
200-gon cracks into twice the sides at a clinical distance, its ancestry doubling; the Cemetery
keeps nine stones for each survivor; the glad procession passes; the line at the gate grows.

**§ 12, Of the Doctrine of our Priests** (`S12A`, `S12C`, about 12.5 min; `S12B` is the Part II
title page, docs/rulings.md 14). "Attend to your
Configuration" runs down a street and every figure straightens. Pantocyclus's sorting machine
routes figures to the hospitals, the State Prison, or the Executioner's angle (cut away). Bodies go
wrong by a dent, a shrunken side, a cold snap with a thermometer. Praise and blame slide onto
right-angle marks and unequal ticks. The Magistrate's two phrases are mirrored as official text.
The sweetmeat defense is the first visit to the Square's study (bible § 3.2), where the younger
Grandson pleads the weather and the Square stalls, then scolds. Judges at home play in a split
frame, and honor arrows run down the generations. The pedigree archive follows, then suitors'
lenses shrinking with rank until the Circle turns to a brighter line, then the Chief Circle's seat
empty and the State's frame sagging. After the decree, two languages morph the book's own words
("love" into "the anticipation of benefits"); the boy of three crosses a threshold; the appeal
holds on silent women; black.

**Part II title** (`film/s12b.py`, class `S12B`, under a minute). Two seconds of black stand for the
blank verso. The Part II card is laid out as Part I's; at "worlds" three small frames show a point,
a line, and a plane of polygons, with a fourth left dark; night falls on the Square asleep.

**§ 13, How I had a Vision of Lineland** (`S13A`, `S13B`, about 12 min; a `LineScene` whose first
part opens on a `GROUND` rectangle over the bedroom that then fades). The constructions on his
tablets fade, and one bright line draws itself (bible § 6.1). "My view of Lineland" brings the
p. 61 figure alive, dashes and dots sliding together with chirping and stopping in silence, the
Square above with his script labels "Myself" and "My eye". In the interception, his corner enters
the Line, the King halts, and `LineSight` shows one point. A Man, a Woman, and a child give
identical pips and different voices. "Once neighbors, always neighbors" plays as a time-lapse. Two
voices and two eyes stand against the Square's one (a "feminine Monstrosity"). The Marriage Chorus
is the dance with a counter to 101, the freeze at 51, the four-note chord, and pulses racing
through everyone as the frame zooms out past a scale bar of twenty thousand leagues; partners
brighten, and a short Line and two Points appear. A long courtship shows three waveforms converging
over weekly choruses. The music is `dream`, `lineland`, and `chorus`.

**§ 14, How I vainly tried to explain the nature of Flatland** (`S14A`, `S14B`, about 14.5 min).
With "Space is Length", a ruler slides along the King to 6·457 inches until "Fool" cuts it off. Two
voices race North and South to two wives six thousand miles away and come back as a length. "Hark,
only hark!" sets the King's census tags against the Square's din of grasshoppers. Counters tally
the retinue (seven Men and a Woman north, eight Men and two Women south) under a compass with only
*N* and *S*. The play-script exchange carries *King.* and *I.* labels. The centerpiece is the exit,
the Square straddling the Line and rising perpendicular to it while `cut_by` keeps one segment ("I
see you still"), the p. 70 moment ("My body just before I disappeared"), then nothing ("She is
vanished; she is dead"). Callouts follow his recitation from outside, and his return reads as
magic. In the tirade, ghost figures fill the Plane unseen by the King, and "a Line of Lines" turns
his square into hatching. The King charges, the war-cry swells, ghost ranks of Isosceles and
Pentagon guns rise, the breakfast-bell rings, and the film cuts hard to morning.

**§ 15, Concerning a Stranger from Spaceland** (`S15A`, `S15B`, about 9.5 min). The Square's house
appears in full at HOUSE width (bible § 3.2), everyone in place; rain announces nightfall; the
household retires room by room; sitting shows as luster (the footnote). In the lesson in the Hall,
the Square and his four Sons turn on their centers while the Grandson's strip shows why his answers
are right. Nine squares make one, 3² = 9, and the edge-on view hides the inside. Point, Line, and
Square end in a square that can only drag across itself, an empty space labeled 3³ with no third
axis (brief § 2). "Go to bed." The half-hour glass is turned Northward, and "The boy is a fool."
For the Presence, sound drops away to the `stranger` cue, the Square turns everywhere, and the Wife
feels no draft; then the Voice speaks (`sphere_unseen`, the low tone, the ground's pearl tint). The
apparition in the study is a circle growing and shrinking, its strip line fading too fast at the
ends. The Wife introduces herself and `feel_round` finds no angles; she apologizes. "Many Circles
in one" becomes a side-view stack of circles for the audience. The last sands fall.

**§ 16, How the Stranger vainly endeavored to reveal to me in words the mysteries of Spaceland**
(`S16A` to `S16C`, about 17.5 min). The strip turns from `FOG_STANDARD` to `FOG_CLEAR` on "the
absence of Fog" (docs/rulings.md 8), so the Stranger is a line changing in size and brightness; the Square feels him round and recoils. The play-script
is at full use, the labels moving between *Stranger.*, *I.*, and *Sphere.* At "Up above and down
below" he swings his eye North and South; the camera stays flat, and a side-view diagram (the plane
edge-on, the book's grammar) holds what he cannot see. "All lying open" sets the Stranger's view of
the house with every interior lit (four Sons, two Grandsons, three servants at supper, the Page in
the scullery) against the Square's strip of walls. The Lineland echo splits the frame, the Square
crossing the Line beside the Sphere crossing the plane in side view. The rising is the p. 79 figure
with its three labeled positions, the strip shrinking to nothing, "Am I quite gone?" from inside
him, and a frozen plate for the narrator's aside. The luminous wake builds Point, Line, and Square
with counters; the wrong motion (Northward) is highlighted, then the Cube is drawn as the book draws
solids, an oblique projection counted to eight points and six sides. "Either thou or I must
perish" ends in a charge, cut on impact.

**§ 17, How the Sphere, having in vain tried words, resorted to deeds** (`S17`, about 7 min; a
`TiltScene`, flat until its last shot). The charge meets nothing; the section shrinks under his
corner without moving aside. The locked cupboard is seen from above with its boxes open; the
section appears inside without crossing the walls, a tablet vanishes, and it lands in the far
corner with a mocking laugh. The ascent tour is a zoom out from ROOM to TOWN while the Sphere names
the neighbor Hexagon's rooms, the Theater ten doors off, and a Circle at his books (the one map pays
off). In the touch in the stomach, a tiny circle appears inside the Square with a flash, a dull glow,
and laughter from within. Then the struggle, and footsteps approaching. At "Once, twice, thrice!
'Tis done!" three pulses sound, and on the third the camera tilts for the first time in the film as
the Square rises with it; cut to black.

**§ 18, How I came to Spaceland, and what I saw there** (`S18A`, `S18B`, about 12.5 min;
`SpaceScene`). After black, sight "that was not like seeing" shows the plane as a bright line
opening into a surface, and the Square sees his own body as a face. The first lit, shaded thing in
the film is the pearl Sphere, read first as a flat disc and then rounded by an orbit, with an
ordinary Circle below for contrast. For the visible angle the camera comes down over the house,
the p. 87 plan exactly (the Sons asleep, the Grandsons, the servants, the Daughter, the Wife roving
in the Hall, the Page at the cabinet, two policemen outside), with arcs glowing at every corner; he
cannot reach his Wife. One continuous rise takes in the house, the street, the city in miniature,
and the hills' mines and caverns. "I am become as a God" meets its rebuke. The Metropolis shows its
polygonal Hall amid streets at right angles, and the first hour of the year 2000 runs as a counter.
In the Council, the ring sits, the brother reads, and the resolution appears as official text with
its penalties by shape; the Sphere leaps in, six policemen close on nothing, the gags go on, "a
happy New Year", and the brother is condemned.

**§ 19, How, though the Sphere showed me other mysteries of Spaceland, I still desired more**
(`S19A` to `S19C`, about 17 min; `SpaceScene`, ending flat). The brother is led away; "no motion of
my own"; "Follow me." Cards stack into a Cube while a compass shows that no direction in the plane
is used. Figure (2) shows the Cube as the Square first sees it, an irregular hexagon that flickers
like a criminal shape, until it resolves into figure (1) as he feels the faces (counters to six
and eight) and a light moves round. A Circle sits beside a Sphere. The Square sweeps out his own
Cube, "so illustrious an offspring". "The Climax, the Paradise" is a held moment. "Pardon me"
freezes the parade of solids. The closed pearl surface answers "turn my stomach inside out". The
ladder of Analogy climbs to a turning tesseract with counters 2, 4, 8, 16 and 2, 4, 6, 8. A form
appears in a sealed Spaceland room and vanishes. The ascent to an Eighth Dimension (`ascent`) is cut
off at the double dash, the crash comes outside and in, "Down! down! down!", the last sight of the
dull level wilderness, darkness, thunder, and phi returns to 0 with the cover on, in the study, as
the Wife's Peace-cry approaches.

**§ 20, How the Sphere encouraged me in a Vision** (`S20A` and `S20B`, both `FlatScene`s, cut at
s20.022 / s20.023a, about 8 min; docs/rulings.md 13). At home, the trap-door story plays with an inset of a Square sliding
south into the cellar under a faint arrow (the pull is "so slight"); the Wife insists he is ill; in
his chamber, "Upward yet not Northward" fades like a charm. The vision opens on a still black
vacuum, the Sphere's pearl circle and the Square gliding toward a dot, twenty of his diagonals laid
end to end, and the hum. The Point's hymn sends rings; zooming in changes nothing; "It fills all
Space" floods the frame. The Square's harangue is drawn (the Point a speck on a Line) until "Hush,
hush" freezes it, and the Point beams brighter. Floating back, the Extra-Solids and Double
Extra-Solids appear as flat projections. The voices are `point` and `sphere` (the Wife has no
quoted words in § 20).

**§ 21, How I tried to teach the theory of Three Dimensions to my Grandson** (`S21`, about 7 min).
Tighter and darker (lift Δ 3). Voices in the street command silence, the herald speaks unseen, and
the camera pushes in on the Square as the Resolution appears in official text. Choosing a disciple,
the Wife comes and goes, the four Sons stand in a row (with an imagined beat of them leading him to
the Prefect), and the small Hexagon is chosen. The locked lesson in the study shows what the
Grandson sees on his tablets (a strip of segments) beside an inset of a Point sweeping a Line and a
Line a Square. "O yes! O yes!" sounds again; the boy freezes, weeps, recants, and laughs. The Square
shakes a moveable Square North, South, East, and West and turns it, all in the plane, while the
camera holds flat and still (the brief keeps § 21 flat); the boy unlocks the door and runs.

**§ 22, How I then tried to diffuse the Theory of Three Dimensions by other means** (`S22A`, a
`FlatScene`, and `S22B`, a `TiltScene` for its last shot, about 11 min). Writing on Lines, his
attempts at a Cube make only a strip of bright and dim segments. With his eye closed, a flat cube
tries to assemble and fails, and later closes slightly askew. Dangerous phrases ripple out at a
Polygonal gathering and heads turn. At the Speculative Society in the Prefect's palace, a pompous
lecturer gives way to the Square's account, a fast montage of flat thumbnails of the film so far.
The guard is changed, broad 55° policemen filing out and 2° and 3° needles filing in, the camera on
their vertices. The two questions appear as official text; he cannot point upward; the sentence
follows. Seven years in a closed pentagonal cell pass in weekly visits, the Square re-enacting the
Sphere's sections (a point, a circle, a point) for a brother who never moves (`prison`). Then the
Flatland Prometheus. At the last words the wall and tablets break into dashed outlines, and the
camera rises from the plane into the void, the plane turning edge-on into a line and the line
shrinking to a point (brief § 2); the p. 108 tailpiece "THE END OF FLATLAND" floats among
dissolving dashed clouds, shown and not read; black.

**End credits** (`film/credits.py`, class `Credits`, about 1.5 min). Bible § 7.6, over the
`credits` cue.

## Appendix A. Measured on this machine

`ManimGX 0.1.1` (PyPI), `Python 3.13`, Intel integrated graphics through `Vulkan`. The test scenes
(`t01.py` to `t16.py`, and `plan.py`, which constructs the house plan of bible § 3.2) are in
a scratch folder (`work/bible/`, not in this repository), a temporary
folder that may be cleared; their renders were deleted after viewing.

1. 2D stroke widths are in scene units; a 2x camera zoom doubles them on screen (t01).
2. A Line with per-stop stroke opacities and `set_sheen_direction` along it fades smoothly, and the
   gradient turns with the line (t01, t02).
3. Three flat glow layers read as a hard band; the five-layer table of bible § 1.3 reads as light
   (t02, t03).
4. `m.Rotate` without a pivot turns about the bounding-box center, which for a triangle is off its
   centroid (t15).
5. `mob.animate(lambda x: ...)` animates a custom method (t15).
6. A `Rotate` with an oscillating rate function that returns to 0 makes a sway; it composes with a
   simultaneous shift, but its pivot stays fixed in the world (t15).
7. In a 2D scene, `camera.add_fixed_in_frame_mobjects` cancels pans but not zooms (t09); children
   of `camera.frame` stay put through pans, zooms with `scale_stroke=True`, and updater moves, and
   leave the frame's size unchanged (t16).
8. New Computer Modern renders roman, italic, small caps, tracking, §, †, ′, °; Georgia, Garamond,
   Palatino Linotype, and Book Antiqua render; "EB Garamond" falls back silently (t04).
9. A `Typst` capital is 0.0071 u per point, a `Text` capital 0.00935 u, a ratio of 1.315.
10. The dithered lift of 8 levels shows no banding after `--preset medium --crf 16` (t10).
11. A `Rectangle` with 480 gradient stops renders smoothly; the strip costs 9 to 14 ms a frame;
    the 10 s street took 32 s with it and 6.3 s without (t03, profiled).
12. Frame-by-frame `Python` costs about 0.15 ms per animated leaf and 0.06 ms per drawn leaf a frame.
13. Unlit paint in a `ThreeDScene` at phi 0 is pixel-identical to a 2D scene (13, 12, 11 and 242,
    232, 213), with linear or AgX tone mapping; a lit sheet of the ground's color reads 66 gray (t08).
14. Lit 3D renders at about real time at 1080p30 ultrafast; the first lit render compiled shaders
    for about 100 s; shadows double the cost; a mesh fading in casts its full shadow (t05 to t07).
15. `Kokoro` speech through `manimgx.audio.spans` and `times`, with a parallel camera tween, works;
    "Place a needle on a table." lasts 2.48 s, its cue word at 0.52 s (t14).
16. The plan of bible § 3.2 fits every occupant in his room (t11, t12).
17. The jewel tones, Abbott's colors, and the Bill's red and green read on `GROUND`; the pearl glow
    tells the Sphere's section from a Priest (t13).

Measured by the library's builders and its integration (December 26, 2026; tests in `tests/`,
frames in `review/`):

18. The glow on three leaves matches six copies within one level in 255 (`review/lib_glow_ab.png`).
19. The key light's shadow map is fitted to everything that casts, and every stroke casts
    (`tests/test_space.py`; § 6.2).
20. Rain costs 35 ms a frame on stock 0.1.1 and next to nothing with the vectorized
    `subpath_ranges` (identical results on 300 random paths; `tests/test_world.py`).
21. A frame tween (breath, pan, zoom) recomposes every member of the frame's family each frame from
    its state at the play's start, undoing what an updater drew: the sight strip went blank in
    breathing lines until live members left the frame's family (`tests/test_scene.py`).
22. The sample scene joins with zero drift: its AAC track lies 0 samples from the pre-master in
    both parts, the bed is continuous across the join (a step of 2e-4 against 8e-3 inside), the
    captions start on the first words, and the film measures −16.1 LUFS, −1.5 dBTP.

## Appendix B. Open questions for the director

1. `film/lines/s00_front.json` reads the Contents' headings (s00.033 to s00.037); brief § 1 says the
   Contents is shown, not read. The proposal is to move them to the file's `unspoken` list.
2. The drafted line files give most quoted speech to the narrator. `cast.py` has voices for the
   Point (§ 20, for example s20.024), the Wife (§ 15, § 20, § 21), the Grandson (§ 12, § 15, § 21),
   the President (§ 18, § 22), the herald (§ 21), the critic (§ 3's footnote), and the reformers
   (§ 7); the speaker fields need assigning before voicing.
3. Every line file's `parts` list is empty; bible § 14 proposes the division (about 43 parts).
4. For Part II's name, the title page and Contents say "OTHER WORLDS" and § 13's running head
   "OTHER LANDS"; the film uses "Other Worlds" everywhere.
5. Brief § 2 keeps § 15 to § 17 flat until the lift, and § 21 and § 22 flat until the last shot; the
   notes propose tilts in § 16 and § 21. The bible follows the brief (flat diagrams instead).
6. Chromatistes of § 8 and of § 10 wear the same colors, so they read as one man; the book does not
   say they are. Confirm.
7. § 4's Officer of the military class has no angle in the book; scenes should give him no readout.

## Appendix C. The director's rulings (December 25, 2026)

These rulings settle Appendix B and the conflicts between this bible, `docs/sound.md`, and the
corrected guides in `docs/api/`. They override anything above that disagrees.

1. **Sound is `docs/sound.md`'s.** For music, effects, ducking, levels, and the master, `docs/sound.md`
   is authoritative and § 11.12 and § 11.13 above are superseded: its themes (D minor, the 47 cues),
   its effect list, its `music` and `sfx` API, its `ScoreMixin` (the hold-envelope ducking that
   replaces `ManimGX`'s `Sound.duck`, which pumps between lines), its folders (`ROOT/music/`,
   `ROOT/sfx/`), and its master (applied by the join step). `FlatMixin` inherits `ScoreMixin`, and its
   `music`/`sfx` helpers are `ScoreMixin`'s (`bed`, `bed_gain`, `bed_stop`, `silence`, `sting`, ...).
2. **The glow's look is § 1.3's; its construction is the builder's.** Realize the five Gaussian bands
   and the edge with as few leaves as possible: a VMobject draws its stroke over a background stroke,
   so three leaves can carry six bands. Compare the result with the six-copy version at STREET, ROOM, and
   CLOSE, and keep the cheaper one if the two cannot be told apart (the 2D guide's `luminous()` measured
   1.2 times a plain figure's cost against 3 times for six copies).
3. **Line ids are stable.** Script writers never renumber: a line split in two keeps its id with
   suffixes (`s04.019a`, `s04.019b`), merged lines keep the first id, and new lines between two ids take
   a suffix. Cue sheets and scripts can cite line ids safely.
4. **Parts.** Start from the division in `docs/sound.md` § 3.1 (38 parts and the credits); move a
   boundary only for a clear visual reason, at a paragraph boundary. The last line of every part but a
   section's last has a pause of 2.0 s, and every later part opens with at least 1.0 s of picture before
   its first line, so the music can carry across the join.
5. **Appendix B, answered.** (1) The Contents is shown, not read: those lines move to `unspoken`.
   (2) Speakers are assigned by the script writers under the rule of `flatland/cast.py`. (3) See ruling 4.
   (4) "Other Worlds", everywhere. (5) Flat until the lift in § 17; in § 21 and § 22 only the last shot
   rises. (6) Confirmed: Chromatistes wears the same five colors in § 8 and § 10. (7) No readout for the
   Officer.
6. **Translucent meshes are forbidden in 3D** (the 3D guide: they fail on this GPU). Translucency comes
   from paths only; the library checks it at the end of a 3D scene's `construct`.
7. **Final render settings** are set by `tools/render_film.py` after the first parts are timed alone on
   the machine; § 13.3's `medium`/CRF 16 is the starting point, not a rule.
