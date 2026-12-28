# Flatland: Library Requests, Merged

Every "Library requests" section of the 24 shot scripts (`script/*.md`), collected, with duplicates
merged under one name and one signature, each request sorted into the shared library (`flatland/`)
or a scene's own code, and ordered by how many scripts need it. Written in the continuity pass of
December 26, 2026 (docs/continuity.md), against the library as it stood at 00:30 that night, which
already meets a good part of the list.

**How the scripts were counted.** A script counts when it asks for the request or states that it
uses another script's request. Where scripts asked for the same thing under different names, the
scripts were changed to the merged name in this pass (docs/continuity.md, fixes 1 to 7 and 14).

**What goes in the library.** A request goes into `flatland/` when two or more sections need it, when
it must reach inside a library object (a figure's family of leaves, what the sight strip sees, the
scene base class, the 3D rig, a building's doors), or when it carries a rule of the bible that every
scene must keep alike. A request that one section needs for one set piece, and that can be built
from the contract, stays in that section's scene file (Section 3).

**Status** against the library as built: *Built* (present, matching the request; listed so the
contract can name it), *Partly built* (present, with the difference stated), *To build*, or
*Decision* (the director or a document's owner decides first). The Status columns of § 1 and
§ 2.4 give the library as it stands after library pass 2 (December 26, 2026; bible § 11,
docs/library.md); the italic statuses in § 2.1 and § 2.2 record the state at the continuity pass.

## 1. The list

| # | Request (merged name) | Module | Scripts | n | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | `part_open(card=None)` plays the section's card phrase | scene | s01 to s22 (every section card) | 22 | Built |
| 2 | `Figure.hypothetical()` | figures | s03 to s12, s13 to s17, s20 to s22 | 18 | Built |
| 3 | Buildings with doors and parts | world | s02, s03, s05, s06, s08, s09, s10, s11, s12, s18, s22 | 11 | Built |
| 4 | Silent built-in sounds (`feel`, `shatter`, `transfix`) | figures | s03, s05, s06, s07, s08, s09, s10, s16 | 8 | Built |
| 5 | `Figure.speak(rings, *, reach, color)` read when it begins; `Figure.face` likewise | figures | s08, s10, s17, s18, s20, s21, s22 | 7 | Built |
| 6 | `dg.rings` | diagram | s08, s10, s13, s20, s21, s22 | 6 | Built |
| 7 | `world.tablet` | world | s11, s12, s13, s21, s22 | 5 | Built |
| 8 | `chroma.Populace` (and `Crowd.dots`) | chroma | s06, s07, s08, s09, s10 | 5 | Built (`Crowd.dots` returns a `Populace`, a group of point clouds) |
| 9 | Long section titles wrap | cards | s17, s18, s19, s21, s22 (every card) | 5 | Built |
| 10 | The Square's house: doors and passage (bible § 3.2) | world | s15, s16, s17, s20, s21 | 5 | Built (ruling 9: the door widths stand; the passage walls open at the strip rooms' mouths) |
| 11 | `FlatMixin.blind` | scene | s05, s06, s07, s09 | 4 | Built |
| 12 | Speaker labels: `line(label_at=)`; lower left in 3D | scene | s16, s17, s18, s19 | 4 | Built |
| 13 | `dg.arrow` | diagram | s11, s12, s13, s14 | 4 | Built |
| 14 | `dg.plot` (with `dg.bars`) | diagram | s04, s05, s11, s12 | 4 | Built |
| 15 | `dg.counter(..., commas=, shot=)` | diagram | s02, s11, s15, s18 | 4 | Built |
| 16 | `SquareHouse.household("s20")`, `("s21")` | world | s19, s20, s21, s22 | 4 | Built |
| 17 | `SquareHouse` door control: `shut`, `open`, `lock`, `unlock` for every door | world | s12b, s15, s21, s22 | 4 | Built |
| 18 | House variants: `House(sides=, dashed=)`, `NobleHouse`, `family_house` | world | s02, s09, s10, s17 | 4 | Built |
| 19 | `Cupboard`: separable contents, `free_spot`, `open(angle=)` | world | s17, s18, s19, s20 | 4 | Built |
| 20 | `Isosceles.angle_to(angle, *, side=, pivot=)` | figures | s03, s04, s05 | 3 | Built (the apex kept by default) |
| 21 | `Figure.grow` | figures | s06, s07, s08 | 3 | Built |
| 22 | `FlatMixin.predict` | scene | s12b, s13, s14 | 3 | Built |
| 23 | `zoom`, `pan` with `rate_func=`; `zoom(log=)` | scene | s01, s11, s22 | 3 | Built |
| 24 | `TiltScene.cover` | scene | s17, s18, s19 | 3 | Built |
| 25 | `SightStrip.switch_to` | sight | s06, s07, s08 | 3 | Built |
| 26 | `dg.equal_marks(..., closed=)` | diagram | s05, s06, s08 | 3 | Built |
| 27 | `dg.constitution` | diagram | s03, s11, s12 | 3 | Built |
| 28 | `dg.sweep` | diagram | s14, s15, s16 | 3 | Built (returns `(animation, group)`) |
| 29 | `dg.sphere_side` and `Section.height()` | diagram, figures | s15, s16, s17 | 3 | Built |
| 30 | `dg.world_thumb` | diagram | s19, s20, s22 | 3 | Built |
| 31 | `dg.arc_label` | diagram | s13, s14, s16 | 3 | Built |
| 32 | Cube drawings: `wire_cube`, `oblique_sweep`, `recall`, `oblique_cube(error=)` | diagram | s00, s16, s22 | 3 | Built |
| 33 | `cards.register` handles | cards | s04, s05, s22 | 3 | Built |
| 34 | `cards.official(numbered=, shot=)`, `.heading`, `.articles` | cards | s18, s21, s22 | 3 | Built |
| 35 | `world.HourGlass(top=)`, `flow`, `stop` | world | s15, s16, s17 | 3 | Built |
| 36 | Figures in Space, and small figures in 3D | figures, space | s00, s18, s19 | 3 | Built (tested in 3D; `scale=` for small figures) |
| 37 | `FlatMixin.quote` | scene | s21, s22 (and every section with a quotation) | 2 | Built |
| 38 | Ground and background changes: `Ground.fade_to`, `restore`; `background_to` | world, scene | s20, s22 | 2 | Built |
| 39 | `TiltScene.cut_to` | scene | s18, s19 | 2 | Built |
| 40 | `SpaceScene` sheet attributes | scene | s18, s19 | 2 | Built |
| 41 | The ground follows the frame in a flat `TiltScene` | scene | s17, s22 | 2 | Built |
| 42 | A flat preview of a `TiltScene` for `inspect` | scene, tools | s17, s22 | 2 | Built |
| 43 | `Figure.look_to` | figures | s21, s22 | 2 | Built |
| 44 | `Figure.reshape` | figures | s07, s12 | 2 | Built |
| 45 | `Figure.weep` | figures | s05, s21 | 2 | Built |
| 46 | `Figure.flex` | figures | s07, s19 | 2 | Built |
| 47 | `Figure.feel_round(..., fraction=, ccw=)` and its clearance | figures | s15, s16 | 2 | Built (clearance R + 1.0 u documented) |
| 48 | Behaviors that run across lines: `Woman.swaying`, `Figure.keep_facing`, `Figure.speaking` | figures | s04, s05 | 2 | Built |
| 49 | `shot=` on every helper that sets text | diagram, cards | s21, s22 | 2 | Built |
| 50 | `SightStrip.fog_to` | sight | s06, s16 | 2 | Built |
| 51 | Static brightness curves: `SightStrip.freeze_curve`, `reference` | sight | s06, s15 | 2 | Built |
| 52 | Two strips at once (`row=1`) | sight, scene | s08, s09 | 2 | Built (`sight(row=1, n=)`) |
| 53 | `LineSight` additions | sight | s13, s14 | 2 | Built |
| 54 | Lineland additions (voices, motion, chorus, census, callouts, the cut) | lineland | s13, s14 | 2 | Built (a turning rider within 0.02 u of its course, exact at the end) |
| 55 | `dg.angle_counter` | diagram | s04, s05 | 2 | Built |
| 56 | `dg.flicker` | diagram | s04, s05 | 2 | Built |
| 57 | `dg.magnifier(..., vertices=, veil=)` | diagram | s11, s12 | 2 | Built |
| 58 | `dg.dashed_copy`, `dg.dissolve`, `dg.cloud`; `cards.the_end` parts | diagram, cards | s21, s22 | 2 | Built (`cards.the_end` keeps its own clouds) |
| 59 | `dg.bill_diagram` | diagram | s09, s10 | 2 | Built |
| 60 | `dg.waveform`, `dg.ChordChart` | diagram | s13, s14 | 2 | Built |
| 61 | `world.apartment` | world | s04, s12 | 2 | Built |
| 62 | `world.hills` with `.caverns` | world | s11, s18 | 2 | Built |
| 63 | `Town.street_points` | world | s01, s03 | 2 | Built |
| 64 | `Town.PLACES` keys and `build(skip=)` in the contract | world | s17, s22 | 2 | Built |
| 65 | `world.prop` | world | s08, s10 | 2 | Built |
| 66 | `chroma.colors_for` past six sides | chroma | s08, s10 | 2 | Built |
| 67 | `chroma.paint_building`; `drain` over painted things | chroma | s08, s10 | 2 | Built |
| 68 | `space.hypercube`: sweep, cells, low dimensions | space | s19, s20 | 2 | Built |
| 69 | `Rig.set`, `swing`, `lamp`; `SpaceScene.bloom_to` | space, scene | s18, s19 | 2 | Built |
| 70 | `space.sections` | space | s18, s19 | 2 | Built |
| 71 | `space.wire_box` | space | s18, s19 | 2 | Built |
| 72 | Superscripts ² and ³ in `style.text` | style | s15, s21 | 2 | Built (the font's own ² and ³) |
| 73 | `style.text` sets a straight apostrophe as ’ | style | every section (this pass) | — | Built |
| 74 | Singles that need the library (Section 2.4) | various | one each | 1 | Built (see § 2.4) |

## 2. The requests in detail

Signatures follow bible § 11.1: functions return mobjects or animations and never play them; an
animation is a pure tween unless marked *updater* or *procedure*.

### 2.1 Asked by many sections

**1. `FlatMixin.part_open(card: str | None = None) -> None`.** *Built.* A section's first part plays
its card phrase (`card_flat` § 1 to § 7, § 11, § 12; `card_color` § 8 to § 10; `card_line` § 13,
§ 14; `card_stranger` § 15 to § 17; `card_space` § 18, § 19; `card_point` § 20; `card_late` § 21,
§ 22; docs/sound.md § 2.3) just before the title line, unless a card phrase was already placed at
that moment; `card=""` plays none. Requested as s13 #15, s14 #15, s15 #9, s16 #14, s20 LR10,
s21 LR11 and relied on by every section; the Part I scripts no longer place the phrase themselves
(docs/continuity.md, fix 1). Name it in bible § 11.11.

**2. `Figure.hypothetical(self, *, eye: bool = False) -> Figure`.** *To build.* Bible § 1.4's
hypothetical figure as a new figure: the same class, kind, vertices, pivot ring, and heading at the
same place, the body stroked `STONE`, dashed 6 px on and 6 px off at 1.5 px, no glow, no fill; the eye
hidden, or with `eye=True` a small `STONE` dot (radius 0.035 u) at the eye point, for imagined
figures whose facing matters (s13, s21). The original is untouched. It walks, turns, reshapes, and
shatters (silently) like any figure, `m.Create` draws it, `restroke` keeps its dashes in pixels.
The strip does not see it unless it is wrapped in `sight.Thing(fig)`, which must then follow it as
it moves. `Section.hypothetical()` is a dashed circle at the current radius;
`Linelander.hypothetical()` a dashed bar (s14). Merges `Figure.hypothetical` (s03 LR1, s04 #2,
s05 #2, s06 LR1, s07 LR1, s11 LR4), `fg.ghost` (s13 #6, s14 #6), `figures.ghost` (s15 #1, s16 #1),
and `Figure.imagined` (s20 LR2, s21 LR4); used also by s08, s09, s10, s12, s17, s22.

**3. Buildings with doors and parts.** *Partly built* (`world.building` draws doors as gaps with
jambs; `House` has `door`, `doorway`, `outside`, `shut`, `open`). Every building gets the house's
door handling, and the shapes the scripts stage get their parts:

```python
def building(shape: str, center: np.ndarray, *, R: float, door_side: str | None = None,
             interior: bool = True, **shape_kw) -> Building
class Building(m.VGroup):
    doorways: list[tuple[np.ndarray, np.ndarray]]
    def door(self, name: str | int = 0) -> np.ndarray          # the gap's middle
    def shut(self, name: str | int = 0, *, run_time: float = 0.3) -> m.Animation
    def open(self, name: str | int = 0, *, run_time: float = 0.3) -> m.Animation
```

`door_side` overrides the default door (the middle of the southernmost side): the hospital's gate on
its north-west side (s03 LR5, with `.gate` and `shut_gate`); `interior=False` draws the outline and
doors only, for small icons (s12 LR11). Parts by shape: `"theater"` `.stage` and `door("south")`
(s08 LR8; § 17); `"university"` `.halls`, keyed "N", "E", "S", "W", each a `Hall` with `.center`,
`door(which="inner")`, `shut(which="all")`, and `.label`, and `hall(key)` for the same object
(s06 LR13, s09 LR1; § 5, § 10); `"school"` `door("men")` (s09 LR1); `"manufactory"` a south door,
`"hall"` its four entrances as `door("N")` to `door("W")` (s10 LR6); `"gymnasium"` a 1.6 u west gate
and `.cots`, `.cot_centers`; `"cemetery"` stones as one path with `gap_every=10`, `add_stone()`,
`next_slot()` (s11 LR11); the Chamber's doors (s18 LR4); `"cell"` with `door="NE"`,
`door_width=1.1`, and `"prison"` with `door_cells=(4.0, 8.0)` returning those cells as `.cells[x]`
(s22 LR16); the asylum's door in the middle of its south side, written into bible § 3.3 (s02's
note). Used by s05 and s10 for the halls.

**4. Silent built-in sounds.** *Built* (default `False`). `Figure.feel(other, *, corner=None,
hold=0.6, sound=False)`, `Figure.shatter(*, at=None, seed=0, sound=False)`, and `Figure.transfix(
victim)` (silent): the cue sheet places every tap, snap, and shatter itself (sound.md § 8.5, rule 6).
With `sound=True` the tap is `sfx.tap()`, cycling its variants (s05 #3). Requested by s05 #3, #10,
s06 LR10, s07 LR7, s10 LR1, s16 #3, relied on by s03, s08, s09. Write the defaults into bible § 11.3.

**5. `Figure.speak(self, rings: int = 2, *, reach: float = 0.9, color: m.ManimColor | None =
None) -> m.Animation`.** *To build.* `reach` is the rings' final radius (a raised voice 1.8 u: s17
LR8, s20 LR3, cited by s18); `color` tints them (a painted figure speaks in its colors: s08 LR7, with
`Figure.side_colors() -> list[m.ManimColor]` and `chroma.spread(..., speak=False)`; s10). The rings
start at the eye point where it is when the animation begins, not when it is written, and
`Figure.face(target)` turns toward a figure's centroid as it is at the start (s21 LR25; s22): lines
that speak or face after a move in the same line need it.

**6. `dg.rings(at: np.ndarray | Figure, *, count: int = 2, r0: float = 0.1, r1: float = 0.9,
run_time: float = 1.1, gap: float = 0.25, color=EDGE, opacity: float = 0.30, px: float = 1.5,
dashed: bool = False, returning: bool = False) -> m.Animation`.** *To build.* Speech rings with no
figure behind them (the herald, voices in the street, remembered laughter): each circle starts
`gap` s after the last, grows from `r0` to `r1` while fading from `opacity` to 0, introduced and
removed by the animation. A figure as `at` means its eye point at the start. `dashed=True` draws
them `STONE` dashed for imagined sound or thought (s08, s10 for the purge's front, s13);
`returning=True` grows a ring out and shrinks it back (the Point, "what It utters, that It hears",
s20 LR5). `Figure.speak` can call it. Requested by s21 LR1.

**7. `world.tablet(center: np.ndarray, *, length: float = 1.2, angle: float = 0.0, marks: int |
Sequence[tuple[float, float, float]] = 9, seed: int = 0, bundle: int = 0) -> Tablet`.** *To build.*
Flatland's writing, a Line (§ 11, § 21, § 22). A `STONE` base line of `length` at `angle`, 2 px, seen
by the strip as inanimate (0.45). `marks` as a number lays that many seeded ticks (0.03 to 0.12 u,
opacity 0.4 to 1.0, one path per brightness band, s11 LR9); as a list of `(start, end, luminance)`
in fractions of the length it lays `EDGE` segments at the people's edge width with opacity
`0.25 + 0.75 × luminance`, each a `sight.Thing` so the strip shows segments of different size and
brightness (bible § 4.5; s21 LR2). `bundle=n` makes n tablets inside a closed rectangle: a closed
book. Members `.marks`, `.base`; methods `write(i, mark, run_time=0.6)`, `rewrite(i, *marks,
run_time=0.8)`, `erase(run_time=0.6)`, `pulse(i, *, gain=1.6, run_time=0.5)` (s22's addition),
`restroke(shot)`. Merges s11 LR9 and s21 LR2 (first asked as `dg.tablet`); used by s12, s13, s22.

**8. `chroma.Populace(rect, n, *, mix=None, seed=0, px=2.5, avoid=())`, a paintable people of
dots.** *To build.* One `PMobject` (bible § 13.2, rule 5) of n dots in the streets of `world.TOWN`
inside `rect` (never inside a house; at least 0.6 u apart), each tagged with a class from `mix`
(default `Crowd.random`'s, with `"noble_high"` at 0.005), drawn `EDGE` at 0.7, about `px` pixels
across at every width (`restroke`). `Populace.from_points(points, colors, *, kinds=None, px=2.5)`
builds one from given points (the Assembly's zones). Animations, all pure tweens on the one
`PMobject`: `front(origin, radius_tracker, *, delays=None)` (*updater*: a dot takes its class's
painted color when the front passes it; Women and Priests never), `release(kind)`, `pulse(kind)`,
`dim_except(kinds, amount)`, `drain()` (s08 LR4); `mill`, `freeze`, `gather`, `turn_away`, `fill`,
`seal_entrances`, `break_up` (leaving `STONE` fragments), `decimate`, `sweep_out`, `hide(rect)`, and
`show(rect)` (s10 LR2). `Crowd.dots(n, area, *, opacity=0.5, seed=0)` (s06 LR8, s07 LR11, used by
s10) is an unpainted `Populace`. Used by s09 (`from_points`).

**9. Long section titles.** *Built* (`cards.section_card` wraps its title to balanced lines between
the rules). The titles of § 16, § 17, § 19, § 21, and § 22 run 61 to 104 characters; never
abbreviate them, step the size down only as needed (s19 LR9, s21 LR10, cited by s17, s18, s22).
Check § 19's 104 characters and § 16's 86 on the draft.

**10. The Square's house, bible § 3.2.** *Decision.* As drawn, the interior doors (`study` 0.90,
`bedroom` 0.85, `study_bedroom` 0.80, the Sons' 0.80) are narrower than a Square (1.0 u) or a
Pentagon (0.95 u) moving vertex first, and the elder Grandson (0.797 u at his narrowest) barely
fits his 0.80 u door (s15 #11, s21 LR12); and the Women's passage's walls run 0.14 u outside the
strip rooms' open ends, unbroken, so neither Woman can get in or out (s15 #12, s16 #17). Every
script now works round both: an adult's change of room is a cut, and the Wife is never shown
passing between her apartment and the passage (s15, s16, s17 after this pass, s20, s21). Either
record that rule in bible § 3.2, or (a) widen the adult doors to 1.05 u, the Sons' to 1.0 u, and the
Grandsons' to 0.9 u (the cross walls leave room), and (b) open each passage wall at its strip
room's mouth (x 4.69 to 5.07 on the north wall, 4.41 to 4.72 on the south). Even with (b) a Woman
1.0 u long cannot turn in the 0.64 u passage; she can only round the corner into it tail first.

**11. `FlatMixin.blind(on: bool = True, *, run_time: float = 1.2) -> m.Animation`.** *Built.* A
`GROUND` rectangle of the frame's size in the screen layer at z 19, over the plan and under the
strip's backing, fading in so the strip and its curve hold alone. s05 #24, s06 LR5, s07 LR2; s09.

**12. Speaker labels.** *Built* (`line(..., label_at=None)`: `"beside"`, `"screen_ll"`,
`"screen_lr"`, or a point; s16 #5). Confirm that in a `SpaceScene`, `speaker=None` puts the label in
the screen layer's lower left and needs no figure beside it, since the pearl is a mesh (s19 LR18;
s17 and s18 do the same).

**13. `dg.arrow(a: np.ndarray, b: np.ndarray, *, px: float = 1.5, color=STONE, dashed: bool = False,
tip: float = 0.14) -> m.VMobject`.** *To build.* A styled straight arrow with a filled triangular
tip `tip` u long; dashed per bible § 1.2. s11 LR5; s12, s13, s14.

**14. `dg.plot(f_or_xs, ys=None, *, x: tuple[float, float], y: tuple[float, float],
origin: np.ndarray | None = None, width: float = 6.0, height: float = 3.0, px: float = 2.5,
color=EDGE, axes: bool = True, x_ticks: Sequence[float] = (), xlabel: str | None = None,
caption: str | None = None) -> Plot`.** *To build.* A clean period chart (bible § 10, "measure
everything"): `STONE` axes with three small ticks (or `x_ticks` with numerals at 36), the curve in
`EDGE` through 64 samples of a function or through given points, captions italic 36 `STONE`.
Explicit ranges so two curves share a scale; `add_curve(g, color=...)` returns the new curve;
`curve_between(x0, x1)` gives a piece of the curve to draw separately. Members `.axes`, `.ticks`,
`.curve`, `.labels`. `dg.bars(values, *, origin, width, height) -> Bars` (members `.bars`, each
growable from the baseline, and `.slots`) is its histogram. Merges s04 #15, s05 #15, and s11 LR6;
used by s12.

**15. `dg.counter(value: int, at: np.ndarray, *, size: float = 42, commas: bool = True,
shot: Shot | None = None) -> m.Integer`.** *To build.* Thousands separated by commas ("10,000",
"120,000") unless `commas=False` (the year "1999", "2000"); counts with `m.ChangeDecimalToValue`
(`.animate.set_value` blends the digits' shapes in `ManimGX 0.1.1`). Merges s02 LR2 (first asked as
`group=`) and s15 #7; s11's courtesy counter and s18's year use it.

**16. `SquareHouse.household(moment)` for `"s20"` and `"s21"`.** *To build* (the library has
`"s15"`, `"s16"`, `"s18"`). `"s20"`, the night of § 19's end and § 20: as `"s18"` (the p. 87
figure, two policemen outside), with the Page back in the scullery corner and the Wife left to the
scene (s20 LR9; s19). `"s21"`, the morning of § 21 and § 22: the Sons and Grandsons in their rooms
(the younger in `grandson_2`), the Daughter in hers, the Wife in her apartment, the three servants
in the kitchen, the Page in the scullery corner, no policemen (s21 LR9; s22). One figure per key,
named as the other moments (`scullion`, `footman`, `butler`, `grandson2`).

**17. `SquareHouse` door control.** *Partly built* (`House.shut`, `open`, `is_shut` for the outer
doors). `shut(which, *, run_time=0.3)`, `open(which, ...)`, `lock(which)` (shut, then a lock dot on
the inside jamb, as the cupboard's), and `unlock(which)`, for every name in bible § 3.2's door table
(`study`, `bedroom`, `study_bedroom`, `son_1` to `son_4`, `grandson_1`, `grandson_2`, `wife`,
`daughter`, `kitchen`, `cellar_trap`), `run_time=0` applying at once so a set can be built shut.
s12b #4, s21 LR3; s15 (`shut("son_1")` ...), s22. Sounds stay with the scene.

**18. House variants.** *To build.* `world.House(center, *, R=3.5, sides: int = 5, dashed: bool =
False, men_door=1.4, women_door=0.4, label="")`: `sides=4` a square house standing on a side (the
antiquarian's, sides of 4 u), `sides=3` a triangle vertex north, `dashed=True` a hypothetical house
(s02 LR1). `world.NobleHouse(center, *, R=7.0)`: a Circle's house with a study, the Hall, a nursery,
a kitchen, and two strip rooms off a Women's passage, `room(name)` and `door(name)` (s09 LR7; s10).
`world.family_house(center, *, R=4.5, family="hexagon", seed=0) -> tuple[House, dict[str, Figure]]`:
bible § 3.2's partitions scaled to R with a household in its rooms (s17 LR2, the neighbor Hexagon).

**19. The cupboard.** *Partly built* (`Cupboard.open`, `close` at 90°). `Cupboard.open(*, angle:
float = np.pi / 2, run_time: float = 0.8)`: from § 17 on, the empty half-hour glass stands against
the spine below the cupboard, so the door opens 60° (`angle=60 * DEG`); a full swing would lay it
across the glass (this pass; S17, S18, S19's end, S20). `Cupboard.tablets[i]` and `.boxes[i]` are
separate mobjects that may leave the group (a tablet is taken, falls, is carried), and
`free_spot(radius) -> np.ndarray | None` finds room among the contents for a section of that radius
(s17 LR9). Write the box's place (centered H(0.48, 4.95)), its door (the south side, hinged at the
west end), and the lock (its east end) into bible § 3.2.

**20. `Isosceles.angle_to(angle: float, *, side: float | None = None, pivot: str = "apex",
run_time: float = 1.0) -> m.Animation`.** *Partly built* (it keeps the centroid, without `side`).
The requests keep the apex fixed while the base widens (§ 3's slow rise, § 4's and § 5's
generations), and may change the equal sides too; glow, eye, and pivot ring follow; at 60° the figure
is an Equilateral. s03 LR2, s04 #13, s05 #13.

**21. `Figure.grow(factor: float, *, about: np.ndarray | None = None, run_time: float = 1.0) ->
m.Animation`.** *To build.* Scales the geometry about the centroid (or `about`) keeping stroke and
glow widths and the eye's size: children growing up. Never with a walk of the same figure in one
play. s06 LR7, s07 LR6; s08.

**22. `FlatMixin.predict(line_id, phrase=None, *, edge="start") -> float`.** *Built.* The scene time
at which a phrase of an upcoming line will be spoken, from the cached speeches and the file's pauses.
s12b #1, s13 #13, s14 #13.

**23. `pan(..., rate_func=)`, `zoom(..., rate_func=, log=False)`.** *Built.* A move that stops short
(`m.rush_into`, § 1's "my universe", § 11's held breath) or tracks evenly; `log=True` interpolates
the width geometrically for large zooms (§ 22's last shot). s01 LR1, s11 LR12, s22 LR20.

**24. `TiltScene.cover(color=SPACE_VOID, opacity=1.0, *, run_time=0.6) -> m.Animation`.** *Built.*
A pinned full-frame path, the only way to fade a 3D frame (meshes cannot fade on this GPU, App. C.6),
used by `part_open` and `part_close` in 3D, by "Then a darkness" and the thunder's flash. s19 LR13;
s17, s18.

**25. `SightStrip.switch_to(viewer, *, label=None, world=None, fog=None, run_time=0.4) ->
m.Animation`.** *To build.* A cueable change of viewer: the bands and label dim over the first half,
`look_from`, `see`, and `set_fog` apply, they return. s06 LR9; s07 (the shop), s08 (shot 11's
fallback).

**26. `dg.equal_marks(vertices, *, count: int = 1, closed: bool = True)`.** *To build.* With
`closed=False` only the sides between consecutive given vertices are marked (two sides of a triangle
without the third). s06 LR11; s05 (s05.035), s08.

**27. `dg.constitution(*, width=9.0, pillars=5, label="The Constitution of Flatland", center=None)
-> Constitution`.** *To build.* A beam (3.5 px `STONE`), its label (small caps 32), five Priests
tangent under it with `fg.character("chief_circle")` in the middle; `.lose(i)` leaves a dashed empty
seat, `.sag(depth=0.8)` bends the beam. First seen in § 3 (s03.031), built in § 11, sagging in § 12.
s11 LR1; s03, s12.

**28. `dg.sweep(mob, shift, *, wakes: int = 7, luminous: bool = True, fill: float = 0.05,
run_time: float = 2.0) -> tuple[m.Animation, m.VGroup]`.** *To build.* Moves a dot, segment, or
polygon by `shift` while `wakes` sample points leave straight trails (luminous, with the people's
glow, or `STONE` 1.5 px) and the swept region fills faintly: Point, Line, and Square by motion. s15 #2;
s14 #17, s16 #10.

**29. `dg.sphere_side(center, R, *, plane_y=None, slices=0, section_color=PEARL) -> SphereSide`
and `Section.height() -> float`.** *To build.* The book's p. 79 grammar: a circle outline and, where
the plane's edge-on line cuts it, the section as a flat ellipse (far half dashed, near half solid);
`slices=n` stacks n ellipses; `follow(plane_y)` (*updater*), `unfollow()`; members `.outline`,
`.section`, `.slices`. `Section.height()` is the signed h at the current frame, also inside a
`pass_to` tween (h > 0 above the plane), so a side view can follow the plan. s15 #3, s16 #6; s17
builds its side-view inset on both (its LR1).

**30. `dg.world_thumb(kind: int | str, *, size: float = 2.0, frame: bool = True, person: str =
"square") -> m.VGroup`.** *To build.* A small emblem of a world: by dimension 0 a lustrous point,
1 a line with segments and a dot, 2 a pentagon house and two figures, 3 an oblique cube, 4 a projected
tesseract in `SPACE["tesseract"]`, 5 and up an empty frame (s19 LR11, s20 LR8); by name `"sphere"`
(the p. 79 side view), `"hall"`, `"cube"`, `"house"`, `"lineland"`, `"pointland"`, `"tesseract"`
(in `EDGE`, turning), monochrome (s22 LR13, first asked as `dg.vignette`). `frame=True` puts it in
a dashed `STONE` frame; `.person` is the Square where one appears (`person="hypothetical"` draws
him dashed). S12B's three frames may use it.

**31. `dg.arc_label(text, center, radius, *, start, end, size=36, italic=True) -> m.VGroup`.**
*To build.* Lettering set glyph by glyph along an arc, built once: the p. 79 labels (s16 #7), the
p. 61 title "My view of Lineland" (s13's plate), and the p. 70 "My body just before I disappeared"
(s14's plate).

**32. Cube drawings.** *To build* (`dg.oblique_cube` and `flat_cube` exist). `dg.wire_cube(side=1.0,
*, offset=(0.6, 0.44), dashed=False, color=EDGE) -> m.VGroup` with `.front`, `.back`, `.edges`,
grown out of a square and folded back (the dedication, s00 LR6). `dg.oblique_sweep(side=2.0, *,
center=ORIGIN, recede=np.pi / 4, depth=0.5, points=(3, 3)) -> ObliqueSweep`: a square swept upward
into a Cube in the book's oblique manner, with `.base`, `.top`, `.trails`, `.rings`, `.hidden`,
`vertices()`, `faces()`, `edges()`, `from_plan(square)`, and `sweep(to, *, run_time)` (s16 #9).
`dg.recall(cube, *, succeed=True, error=0.0, seed=0, run_time=2.0)` and `dg.oblique_cube(...,
error=0.0, seed=0)`: a remembered Cube whose edges drift in from scattered places, closing (one
corner askew by `error`) or stopping short with gaps (s22 LR18).

**33. `cards.register` handles.** *Built* (`.title`, `.rule`, `.rows`, each row its name and value).
s04 #23, s05 #23, s22 LR14.

**34. `cards.official(heading, articles, *, first=1, width=10.0, numbered=True, shot=None)`.**
*Built* (with `.heading` and `.articles`, one member per article). Unnumbered for a proclamation's
single clause (s21 LR5); articles appearing one by one (s18, s22).

**35. `world.HourGlass(at, *, size=0.8, top=1.0)`, `flow(seconds, *, fraction=None) -> Self`,
`stop() -> Self`.** *Partly built* (`run`, `turn`; it starts full). `top` is the share of sand in
the upper bulb at construction (§ 15 about a third, § 16 onward 0); `flow` is a cheap *updater*
emptying the upper bulb over `seconds` of scene time, started and stopped between lines like
`Rain.start` (the glass runs from s15.025 to s15.051, about 260 s). s15 #5; s16, s17 (the empty
glass).

**36. Figures in Space and small figures in 3D.** *To test.* A `Figure` (glow, body, eye dots, pivot
ring) lying parallel to the plane at any height in a `SpaceScene`, unlit, keeping its pixel widths
through zooms, moving along z, with `speak()` rings and contact rings in its own plane (s19 LR16,
s18); and `fg.character("square", R=0.22)` with glow and eye scaled to R, unlit in a `TiltScene`
(the prologue's byline, s00 LR5).

### 2.2 Asked by two sections

- **37. `FlatMixin.quote(text, *, at=None, size=52, width=9.0) -> m.Animation`.** *Built.* An
  on-screen quotation (bible § 7.7) returned as the cue's animation, its fade-out scheduled 1 s
  after the line ends without lengthening the line; refuses more than two lines of 40 characters.
  s21 LR23; the same rule holds in every section with a quotation.
- **38. `Ground.fade_to(color=POINT_VOID, *, run_time=2.0)` and `Ground.restore(*, run_time=1.0)`;
  `FlatMixin.background_to(color, *, run_time=1.0)`.** *Partly built* (`background_to` is built).
  The lift cross-fades to a flat color and back, so § 20's parts go from the house into the Vacuum
  and out again (S20B starts with `fade_to(..., run_time=0)`), s20 LR1; the background under § 22's
  rising sheet goes to the prologue's black, s22 LR15(c).
- **39. `TiltScene.cut_to(*, phi=None, theta=None, focal=None, frame_center=None, width=None) ->
  m.Animation`.** *To build.* An instant camera change as a one-frame animation, before the first
  frame, between lines, or on a cue ("Down! down! down!"). s19 LR14; s18.
- **40. `SpaceScene` sheet attributes.** *Partly built* (`sheet_size`, `sheet_town`,
  `sheet_detail`). Add `sheet_center` (default `start_center`) and `sheet_overlay` (a rectangle drawn
  again at `"plan"` over a `"blocks"` sheet). s19 LR17; s18.
- **41. The ground of a flat `TiltScene` follows the frame.** *Built* (the ground is a child of the
  frame). s17 LR4, s22 LR15(a). Note for the § 18 and § 19 scripts: the built `zoom` scales the frame
  in 3D, so "width w at C" is the visible width (docs/continuity.md, Section 11).
- **42. A flat preview of a `TiltScene`.** *To build.* `TiltScene.flat_preview: ClassVar[bool] =
  False` (or `FLATLAND_FLAT=1`) builds the scene as a `FlatScene`, `tilt`, `flatten`, and `lift`
  becoming waits of their run times, so `manimgx inspect` checks the layout of S17 and S22B's flat
  stretches (s17 LR5, s22 LR22, which also proposes `tools/flat_check.py`).
- **43. `Figure.look_to(*, eye=None, luster=None, gain=None, dim=None, run_time=0.5) ->
  m.Animation`.** *To build.* Several look changes in one tween (two separate ones begun together
  undo each other); never begun while the figure walks or turns. s21 LR26; s22.
- **44. `Figure.reshape(vertices, *, run_time=0.8) -> m.Animation`.** *To build.* The corners move,
  body, glow, eye inset, and pivot ring together, kind and heading kept; afterwards the figure counts
  as `Irregular`; works on hypothetical figures. s07 LR4, s12 LR8.
- **45. `Figure.weep(*, drops: int = 1, run_time: float = 1.5) -> m.Animation`.** *To build.* An
  `EYE` drop of radius 0.02 to 0.03 u forms at the eye, brightens, slides 0.12 u toward the back, and
  fades; drops 0.35 s apart. The Grandfather's tear (s05 #18, first asked as `figures.tear`), the
  Grandson's tears (s21 LR6).
- **46. `Figure.flex(duration: float, *, amplitude: float = 0.04, hz: float = 0.6, decay: bool =
  False, seed: int = 0) -> m.Animation`.** *To build.* Each vertex sways about its place on a slow
  seeded sine and returns; `decay=True` dies away while the edge firms by 20 % ("the frame is just
  beginning to set", s07 LR5); one cycle at `amplitude=0.06` is s19's "perturbed angularity of the
  Seer" (s19 LR12, asked as `Figure.wobble`).
- **47. `Figure.feel_round(circle, *, run_time=3.0, fraction=1.0, ccw=True)`.** *Partly built.*
  `fraction` stops the contact point partway (the Wife's interrupted introduction); a Woman feels
  with her front point, her line toward the center (s15 #6). Document the clearance a full circuit
  needs (R + 1.0 u; the study gives 0.85 u round `SP`, so § 16 clears the room for it, s16 #4).
- **48. Behaviors that run across lines.** *To build* (*updaters*). `Woman.swaying(style="tick",
  amplitude=None, *, ramp=0.4)` and `Woman.still(*, ramp=0.4)`; `Figure.keep_facing(target, *,
  speed=TURN)` and `stop_facing()`; `Figure.speaking(*, interval=0.8)` and `quiet()` (rings with no
  sound). Each is an instant animation that starts or ends a dt updater, because `line()` waits for
  its animations and a tween cannot run through pauses. s04 #5, #7, #8; s05.
- **49. `shot=` on every helper that sets text.** *Partly built* (`quotation`, `official`, `register`
  have it). Add it to `dg.readout`, `dg.counter`, `dg.angle_mark` (label and gap): text that first
  shows after a zoom inside its own line is built for the shot it is read in. s21 LR24; s22.
- **50. `SightStrip.fog_to(fog, *, run_time=1.5) -> m.Animation`.** *To build* (*updater*). Each row
  is `(1 − s) · v_old + s · v_new`, s eased 0 to 1, then `set_fog(fog)`; reaches `FOG_CLEAR`
  smoothly ("the absence of Fog", § 16; a dry country turning foggy, § 6). s06 LR3, s16 #16.
- **51. Static brightness curves.** *To build.* `SightStrip.freeze_curve(*, opacity=0.45) ->
  m.VMobject` keeps the current curve, `STONE`, at the live curve's place (the Merchant's peak under
  the Physician's hump, s06 LR2); `SightStrip.reference(things, *, viewer=None, dashed=True) ->
  m.VMobject` draws the curve a viewer would see of things not in the scene (a Woman seen sideways,
  s15 #4). Both need `curve=True`.
- **52. Two strips at once.** *To build.* `FlatMixin.sight(..., row: int = 0)` and `SightStrip(...,
  row=0)`: `row=1` raises every part of the strip by 144 px, the strip-safe zone growing to the
  bottom 330 px; one updater computes both (240 rays each if 480 + 480 breaks the 10 ms budget);
  `unsight()` hides every row. s08 LR1; s09.
- **53. `LineSight` additions.** *To build.* It sees a plane figure where it touches or cuts the Line
  (the Square's vertex and cut), flashes a pip when the nearest thing that way changes (brightness
  alone hardly changes), and exposes `.pips`. s13 #8, s14 #8.
- **54. Lineland additions.** *To build* (`Linelander.voice`, `LineWorld.to_and_fro`, `dance`,
  `cut_by` exist). For s13 and s14: `Linelander.speak(*, reach=6.0)` and `line(speaker=)` taking a
  Linelander (#1); `voice(which, *, direction=None, reach=6.0, speed=12.0)`, `reach=None` for dashes
  that must arrive (#2); `lineland.dash(x, direction="both", *, reach, speed, color, dashed, y)` (#3);
  `Linelander.stir(*, pulses=3, run_time=1.2)` (#4); `luster_to`, `dim(k)` with `dim(1.0)` restoring,
  `appear`, `vanish`, `.eyes` (#5; the same restorable `dim(k)` for `Figure`); `Linelander
  .hypothetical()` and `lineland.ghost_ranks(kind, *, rows, cols, area, seed)` (#6); `LineWorld`
  (#7): Men nearest the King, kingless worlds, `start_motion`/`halt`/`add_rider` (*updater*),
  `open_gap(next_to, side, width, *, run_time=2.0)`, the Marriage Chorus on the `chorus` cue's
  clock (`chorus_pulse(t)`, `chorus_offset(t)`, `start_dance`, `stop_dance`, replacing `dance`'s
  3 Hz), `strain()`, `twitter()`, and `war_cry()` (*procedures*), `census_tags()`, `callouts()`,
  `cut_by_anim(figure)`, and `cut_of(figure)`. Single-section Lineland pieces stay in `lineland.py`
  because they need its geometry: `plate_p61` (s13 #10), `plate_p70` and `hatching` (s14 #11),
  `line_compass` (s14 #9).
- **55. `dg.angle_counter(at, *, value=0.5, size=42)` with `.set_degrees(x)`.** *To build.* Degrees
  and minutes as two `m.Integer`s round static ° and ′, never re-typeset. s04 #12, s05 #12.
- **56. `dg.flicker(a, b=None, *, rate=4.0, run_time=2.0) -> m.Animation`.** *To build.* Alternates
  two outlines or readouts (or one against nothing) as a pure tween. s04 #14, s05 #14.
- **57. `dg.magnifier(..., vertices: bool = False, veil: float = 0.0)`, `Magnifier.veil_to(v, *,
  run_time=1.0)`.** *To build.* Vertex dots so a 300-gon's facets read at zoom 16; a veil of mystery
  that hides the count; members `.content`, `.vertices`. s11 LR2; s12.
- **58. Dashed copies, dissolving, and clouds.** *Partly built* (`cards.the_end()` with
  `dissolve_clouds`). `dg.dashed_copy(vm, *, on=6.0, off=6.0) -> m.VMobject` (also the dashed circle
  s04 #19 asked for); `dg.dissolve(vm, *, run_time=2.5, origin=None, speed=None, hold=0.0, seed=0,
  pieces=300)`, whose dashes drift apart and fade, a front from `origin` if given, long combined
  paths broken into at most `pieces` groups so § 22's last shot keeps the leaf budget; `dg.cloud(at,
  *, width=4.0, seed=0)`, the p. 108 tailpiece's clouds; `the_end()` exposing `.letters`, `.clouds`,
  `.words`. s21 LR7; s22 LR7, LR17, LR21.
- **59. `dg.bill_diagram(kind, *, size, at, heading=np.pi / 2) -> BillDiagram`.** *To build.* The
  Bill as an exhibit: a Woman's line or a Priest's circle with M and its dividing diameter;
  `paint_front()`, `paint_back()` in `BILL` red and green, no glow. s09 LR2; s10.
- **60. `dg.waveform(cycles, *, width=0.5, height=0.12, cents=0.0, dashed=False)` and
  `dg.ChordChart(...)`.** *To build.* One voice as a sine; the chorus's four voices and their sum,
  with `light`, `combine`, `drop`, `add`, `restore`, `show_state`, and `follow(t_lock, ...)`
  (*updater* stepping through the `courtship` cue's states). s13 #12, s14 #12.
- **61. `world.apartment(mouth: np.ndarray, heading: float = 0.0, *, length: float = 1.3, depth:
  float = 0.45) -> Apartment`.** *To build.* A Women's apartment for any house: two partitions
  `depth` apart and `length` long, closed at the inner end, open at `mouth`, styled, seen by the strip
  as inanimate; `.anchor` where a Woman stands. Merges s04 #1 (`world.strip_room`) and s12 LR15.
- **62. `world.hills(rect, *, seed=0, mines=3) -> m.VGroup` with `.caverns`.** *Partly built*
  (`world.building("hills", TOWN.place("hills"), R=700)` draws outlines and, in its second member,
  caverns and shafts together). Name that member `.caverns` and list the shape in bible § 11.4.
  s11 LR10, s18 LR3.
- **63. `world.Town.street_points(rect, n, *, seed=0) -> list[tuple[np.ndarray, float]]`.** *To
  build.* Points on the streets' center lines with the street's heading, at least 1 u apart and
  clear of special places, so background figures stand and walk in streets. s01 LR2; s03.
- **64. `Town.PLACES` keys and `Town.build(rect, *, detail, skip=())`.** *Built.* Write them into
  bible § 11.4 (`"square_house"`, `"neighbor_house"`, `"circle_house"`, `"theater"`, ...). s17 LR3;
  s22 (`skip=("prison",)`).
- **65. `world.prop(kind, at, *, heading=np.pi / 2, size=None, color=STONE) -> m.VGroup`.** *To
  build.* Inanimate props seen by the strip at 0.45 in their color: `"baton"`, `"crown"`,
  `"pencil"`, `"gun"`, `"pigment"`. s08 LR10; s10's plundered shop.
- **66. `chroma.colors_for` past six sides.** *To build.* n > 6 sides cycle the six `JEWELS`, with
  `ABBOTT["orange"]` where a color would fall on two adjacent sides. s08 LR2; s10 (the Dodecagon).
- **67. `chroma.paint_building(house, colors, *, run_time=1.2)` and `chroma.drain` over painted
  things.** *To build.* A house's sides painted at its wall widths, no glow, seen in their colors;
  the drain settles inanimate strokes on `STONE`. s08 LR5, s10 LR5.
- **68. `space.hypercube` extended.** *Partly built* (dimensions 3 and up, turning). Add dimensions
  1 and 2, a `sweep` tracker (0 the (n − 1)-cube, 1 the whole), `cells()`, `wake=False`, `EDGE`
  lines for n ≤ 3 (the tesseract's color is the fourth dimension's), axes 5 to 8 swept along fixed
  oblique directions. s19 LR3, s20 LR7.
- **69. Light as an animatable thing.** *To build.* `Rig.set(*, key=None, fill=None, ambient=None,
  run_time=1.0)`, `Rig.swing(angle, *, run_time=2.0)`, `Rig.lamp(at, *, color, intensity,
  radius=3.0)` and `lamp_off()`, `SpaceScene.bloom_to(value, *, run_time=1.0)`. s19 LR10; s18.
- **70. `space.sections(solid, *, count=9) -> m.VGroup`.** *To build.* A solid's horizontal
  sections as dashed outlines at their heights. s19 LR4; s18.
- **71. `space.wire_box(a, b, *, dashed=True, color=STONE, px=1.5) -> m.VGroup`.** *To build.* The
  twelve edges of an axis-aligned box, as paths. s19 LR5; s18.
- **72. Superscripts.** *To test.* That New Computer Modern renders ² and ³ in readouts and
  quotations ("3² = 9", "3³"); if not, `style.text` sets them as `Typst` `#super[...]`. s15 #8; s21.
- **73. `style.text` sets a straight apostrophe between letters as ’.** *To build.* The line files
  use the book's curly ’; most scripts type labels with a straight one ("the Square's view") and
  two with the curly one. Converting in `style.text` makes every label, caption, and readout match
  the book's typography whatever the script types.

### 2.3 For the director first

The Square's house (#10). Also, in this pass's notes (docs/continuity.md, Section 11): renaming the
`counsellors` id to `counselors` in `figures.CHARACTERS`, keeping the old key as an alias.

### 2.4 Singles that need the library

One section each, but each reaches inside a library object or carries a rule of the bible.

| Request | Status | For |
| --- | --- | --- |
| `part_close(*, to="auto")` with `"ground"`; `PrologueScene.become_ground(*, run_time=2.0)` | Built | s00 LR1 |
| `cards.sheet`, `cards.turn`; `cards.page("contents_1")`, `("contents_2")` | Built (both Contents pages confirmed) | s00 LR2, LR3 |
| `cards.certificate(word="", *, width=1.3)` | Built | s03 LR4 |
| `cards.quotation(text, *, size=52, width=9.0, lines=None, shot=None)` | Built (`chars=` added) | s16 #12 |
| `cards.part_card(2)` with `.part`, `.world`, `.epigraph` (two verse lines, the first indented 1.2 u) | Built (confirmed) | s12b #2 |
| `Woman.shade_ends(amount, *, run_time=1.5)`: her ends dim in the plan and in what the strip sees | Built (the strip follows it frame by frame) | s09 LR4 |
| `Woman.seen()` multiplied by her luster, as people's edges are | Built (the luster shown, frame by frame) | s12 LR13 |
| `Figure.inside(*, color=EDGE, opacity=0.12) -> m.VMobject`: a fill-only copy that follows the figure | Built (`follow=True` an updater) | s16 #2 |
| `Monarch.seen()` (a lustrous point, luminance 1.3); `Monarch.absorb(origins, ...)`, `pulse(count=1, ...)`, `tinkle(duration=2.0, ...)`; the returning ring is `dg.rings(returning=True)` | Built (with `Monarch.ring_back`) | s20 LR4 to LR6 |
| `sight.still_strip(rows=None, *, label=None) -> StillStrip` with `swim()`: the strip's look with no updater | Built (`swim` a procedure) | s18 LR1 |
| `SightStrip.hide_label()`, `show_label()` | Built | s09 LR6 |
| `SpaceScene.land(center, width, *, lift=8.0)`: back to a frame identical to a `FlatScene` shot (S20A opens on it) | Built | s19 LR15 |
| `Rig.focus(center, radius)`: the key's shadow map fitted to a region | Built (with `unfocus`) | s18 LR5 |
| `space.place(cube, index, *, run_time=0.9)`, `space.stack(cube, *, start=0)` | Built | s19 LR1 |
| `chroma.unpaint(figure, *, run_time=0.4)`; `chroma.paint` with more colors than sides (the impostor's twelve strokes) | Built | s10 LR4, LR7 |
| `chroma.paint_bill(figure, *, half=None)`, `chroma.bill(figure, *, hypothetical=False)` | Built | s09 LR3 |
| `Town.PLACES["chromatistes_house"]`, `(-306, 152)`, R 6, its lots left out at every detail | Built (a `House`) | s08 LR3 |
| `Town.build(..., detail="plan")` returning the Women's doors as their own leaf, `.women_doors` | Built (the plan is three leaves) | s04 #20 |
| `world.south_field(area, *, spacing=2.0, gain=1.0)` | Built | s04 #21 |
| `Rain.begin(*, sweep=True)`, `Rain.end(*, drain=True)` as cueable animations; `Rain(frame=)`, `start(sweep=)`, `stop(drain=)` written into the contract | Built | s02 LR4 |
| `FogWash.roll_in(*, run_time=3.0)` from the area's edges inward | Built | s06 LR4 |
| `dg.sight_line(a, b, *, arrow=None)`: the book's arrowheads (`"barbed"`, `"open"`, `"filled"`) | Built | s06 LR12 |
| `dg.side_view(..., fluid=False)` with `ripple()` | Built | s16 #11 |
| `dg.courtesy(value, at, *, label="by courtesy", counter=False)`: the film's one courtesy device | Built | s11 LR3 |
| `sfx.section(height, duration, *, radius=1.0, gain=0.0)` driven by the animation's own height function | Built by design (sound.md § 6.3) | s16 #15 |
| Screen-layer order over the cover in 3D (pinned mobjects drawn in add order) | Built (pinned members drawn by z, then in add order; the cover at z 19) | s17 LR6 |

## 3. Scene code, not library

One section, one set piece, buildable from the contract; each stays in its `film/sNN.py`, where a
small helper function is welcome.

| Request | Section | Note |
| --- | --- | --- |
| `dg.solid_glyph` | § 0 (s00 LR7) | small line drawings of solids for "SOLID HUMANITY" |
| `dg.coastline`, `dg.view_holder` | § 1 (s01 LR3, LR4) | the coast; the squash of "what the eye sees" |
| `dg.sun_glyph`, `dg.star_glyph` | § 2 (s02 LR3) | dashed glyphs for what Flatland lacks |
| `dg.gauge` | § 3 (s03 LR3) | the coupled gauges of the Law of Compensation |
| `figures.crack`, `diagram.sway_trace` | § 4 (s04 #4, #6) | a `GROUND` gap traveling a Woman's line; the sway traces |
| `figures.introduce`, `dg.voiceprint`, `dg.fetter`, `dg.calendar` | § 5 (s05 #3, #11, #16, #17) | composed from `feel`, contact rings, and `sfx.tap()`; the voice prints; the Specimens' fetters; the calendar page (`dg.bars` is part of #14) |
| `Crowd.whirl` | § 6 (s06 LR6) | the ball-room's turning figures |
| `dg.unroll` | § 7 (s07 LR3) | a perimeter straightened onto a line |
| `world.flower`, `chroma.cycled` | § 8 (s08 LR9, LR6) | the gallery's flower; the limit polygon of many colored sides |
| `dg.inference` | § 9 (s09 LR5) | a chain of reasoning coming apart |
| `Crowd.drift_toward` | § 10 (s10 LR3) | a crowd closing in |
| `dg.thermometer`, `dg.token` | § 12 (s12 LR7, LR14) | drawn instruments; praise and blame |
| `FlatMixin.drift`, the hard cut (`style.HARD`, `cut_now`) | § 14 (s14 #14, #16) | a dt updater; a step rate function in the scene file, for the one cut on a word |
| `dg.cut_mark` | § 16 (s16 #8) | the bright segment where a shape crosses a segment |
| `dg.elevation`, `Figure.shudder` | § 17 (s17 LR1, LR7) | the § 17 side-view inset, built on `dg.sphere_side.follow` and `Section.height()` (#29); a scale tween about the centroid |
| `SquareHouse.plate87`, `space.ghost_sphere`, `space.ripples`, `space.waterline`, `space.outline_ring` | § 18 (s18 LR2, LR6 to LR9) | the p. 87 labels (on `SquareHouse.labels`); § 18's 3D devices |
| `space.cube_marks`, `space.room`, `space.visitor`, `space.gate` | § 19 (s19 LR2, LR6 to LR8) | § 19's 3D set pieces, paths and opaque meshes only (App. C.6) |
| `dg.flame` | § 22 (s22 LR19) | Prometheus's fire |

## 4. Not library requests

- **Pronunciation and stale audio** (s00 LR4, s04 #22, s08, s09, s10 notes). Done in
  `flatland/voices.py`; the audio is not. The voice daemon started at 20:33 still runs the old
  `voices.py`, `text.py`, and check: restart it, then delete the stale clips the scripts list so they
  are spoken again, and voice s13.030, s13.041, and s16.053, changed in this pass (docs/continuity.md,
  Section 12).
- **`flatland/text.py`: "neighbourhood"** (s13 #16, s16 #13). Done in this pass.
- **Sound notes** (s13 #17, s17's notes 1 and 4). For the sound designer: docs/continuity.md,
  Section 11, items 7 and 8.
- **Document errata** found by the scripts (bible § 6.3, § 14 on § 20, § 2.8, § 7.6; sound.md's part
  names). docs/continuity.md, Section 11.

## 5. From the review of the final render (December 27, 2026)

The final render was reviewed stretch by stretch with adversarial verifiers (99 confirmed defects),
fixed in two rounds, and verified again at 1080p. Two library changes were made: a play whose pan or
zoom waits for its cue is computed frame by frame (`FlatMixin._frame_by_frame`, docs/library.md
§ 6), and the sight strip fades a figure with the plan (bible § 4.2). The requests below were left
open. Each has a clean workaround in the scene file named, so the film needs none of them, but
the next scene that meets the case would.

| Request | Module | Why | Workaround now |
| --- | --- | --- | --- |
| Draw Lineland's far crowd as the live members are drawn (cores, halos), not flat `EDGE` | lineland | s13.006 to s13.008: flat cream discs and bars beside glowing members (a nit, the one finding left open) | none; left as approved |
| `_Ring` takes its stroke width from the shot when it begins, not when it is made | figures | rings made before a pending cut get the old shot's strokes (s18.034's giant discs; s18.009's rings at 1.2 px for 1.5) | the shot lands before `speak()` is built (s18) |
| `clear_shot(*keep)` keeps the reference to a kept blind | scene | a later `blind(False)` faded a new, unseen veil, so a kept blind could not be lifted | s05's own blind handling |
| A zoom follower begins at the zoom's start when its introducer ended before it | scene | a look change on a figure the zoom brought in waits for the follower and lands at the play's end (s03.010) | the Priest is made with his luster (s03) |
| The end-of-zoom restroke of a `DashedPath` is idempotent | diagram, scene | each zoom's end cut the dashes again from their own pieces, moving points (s22.006's Cube) | a dash hold on the Cube (s22) |
| `dissolve` fades a path's glow band with its stroke | diagram | a broken hypercube left its glow at full strength (s19.107) | s19's `unglow` |
| `space.place` and `stack` lift a card before it glides | space | cards glided at grid height through their neighbors (s19.009 to s19.011) | s19's `place_lifted` and lifted deals |
| A Linelander's look setters repaint for the shot it was last laid out for | lineland | `appear` repainted the King for the play's starting shot during a zoom (s19.061a) | s19's per-frame restroke |
| `Linelander.speak(speed=)`, scaled with the shot below `st.LINE` | lineland, scene | at KING_DETAIL the voice dashes crossed the frame in one or two frames (s13.045, s14.063) | s13's `_Voices`, s14's `CloseVoices` |
| `walk` turns at a waypoint while moving, as an option | figures | a file closing up while each figure halts 0.4 s to turn (s22.029) | straight legs (s22) |
| Splitting a gray figure into side strokes changes nothing on screen | chroma | the corners brightened the moment the paint was made (s08.008b) | paints made before the line (s08) |
| `part_open` and `part_close` fade point clouds with their veils | scene | point clouds draw over the pinned veil (S18A's close, S18B's open) | s18's `Folk.fade_with_veil` |
| Breath offsets seeded per line | scene | a change in one line re-frames every later breath of the part (S12A) | none needed |
| `blind` as a world rectangle, not a screen-layer veil | scene | a screen-layer blind tweened in a breathing line was left behind by the frame | s06's and s07's `plan_blind` |
| `TiltScene._cover_to` fades the cover by a procedure | scene | a cover tween begun after a frame tween of the same play takes the cover over (s17.060c) | s17's `fill_to` |
| `ManimGX`: whole-frame damage when a shadow caster moves; an edge-on plane does not occlude | engine | stale shadows and a black wedge (s18.068); rows dropped at phi 90° (s22.053) | shadows only for the leap (s18); a 1 px camera offset (s22) |
