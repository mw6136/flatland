# `ManimGX` guide: authoring 2D scenes

For agents writing the 2D scenes of the *Flatland* film: Flatland seen from above, Lineland, and
Pointland. Spaceland is in `three_d.md`; sound, narration, captions, rendering, and project layout
are in `sound_render.md`.

## Verified against `manimgx 0.1.1`

Checked on 2026-12-25 against the installed package (`manimgx 0.1.1` from PyPI, `Python 3.13`,
Windows 11, Intel integrated GPU through `Vulkan`). Its `Python` sources are identical to the `v0.1.1`
tag, checked out in a scratch folder (`mgx011/`, not in this repository).
What was run (scripts in a scratch folder, `work/verify-2d/`, not in this repository):

- every signature in the tables, read with `inspect.signature` from the installed classes, and
  every stated default (colors, widths, run times, rate functions, lag ratios) read from fresh
  instances;
- about 150 one-line checks of stated behavior: constants, color parsing, style setters, text
  sizes, the errors raised;
- probe scenes rendered with `manimgx render` and `manimgx inspect`, their frames looked at: a font
  specimen (13 families in 4 faces), the camera (pan, zoom, following a mobject, restore, a turned
  frame, pinned and screen-locked overlays, a sight strip locked to the screen), stroke gradients
  and a Woman's fading line, five glow styles in close-up and at street scale, group splitting,
  `.animate` and composition, updater call counts, what a Transform leaves behind, the small-text
  check, and section 14 assembled verbatim into one module and rendered;
- timings of 10 s clips at 1920x1080, 30 fps, `--preset ultrafast` (section 12), quoting the
  render time `manimgx render` reports; about 10 s of start-up per command comes on top.

Citations are `file:line` in the installed package (`.../venv/Lib/site-packages/manimgx/`, the
same lines as `src/manimgx/` in the checkout); paths under `rust/`, `tests/`, `docs/`, and
`examples/` are in the checkout. `ManimGX` copies `Manim CE`'s *names*, not its *behavior*: where your
memory of `CE` and this guide disagree, this guide wins.

**0.1.1 versus `main`.** The guide was first written from `main` (commit `1fb4dd7`, 41 commits
later, not installed). In 0.1.1: the settings module is `manimgx.config` (`main`:
`manimgx.settings`; `m.config` is the settings object in both); `from manimgx import *` binds `np`
and `voices` (the audio module, so `m.voices.Fal`); `TypstError` is not top level;
`get_height()` and `camera.remove_fixed_in_frame_mobjects()` exist on `main` only, and
`set_width()`/`set_height()` on neither; `interpolate_color` accepts hex strings; a `Transform`
does not end with `become(target)` and leaves the parts its matching added (section 6.1); `{{...}}`
in `MathTex` cannot hold braces of its own; `manimgx render -o dir/x.mp4` fails when `dir` is
missing; `inspect` measures text as if every video were 1080 px tall. Code here runs on 0.1.1.

## 0. Ten rules

1. `import manimgx as m` and `import numpy as np`. Nearly every public name is top level
   (`m.smooth`, never `m.rate_functions.smooth`); `flow` comes from `manimgx.mobject` and
   `TypstError` from `manimgx.drawing.typesetting`.
2. A point is always a 3-vector `[x, y, 0]`; two-element points raise. The direction constants
   (`m.UP`, ...) and `mob.points` are read-only arrays: build new arrays, never edit in place.
3. The frame is 8 units tall and 14.222 wide (16:9), origin at the center, y up. Stroke widths are
   hundredths of a unit (4 is 0.04 units, 5.4 px at 1080p).
4. Time passes only in `play` and `wait`; frame k shows the exact instant k/fps.
5. `.animate` runs its calls on the mobject as it is when the animation begins; mobject arguments
   are snapshots taken where the call is written. `.animate.rotate` turns rigidly.
6. Animations of one mobject that start together compose (their motions add). One that starts
   later takes the mobject over and the earlier one stops acting on it.
7. Updaters keep running while their mobject is animated: under `.animate` their motion adds; a
   `Transform` or `MoveToTarget` toward a fixed target still ends exactly on the target. An updater
   is time-based only if its parameter is named `dt`; those step on the simulation clock (60 Hz by
   default) unless declared `flow`. For this film set `m.config.simulation_rate = 30`.
8. While any updater is in the scene, every play is computed frame by frame in `Python`; without
   updaters a play is computed in one batch. Clear updaters when the shot that needs them ends.
9. Text is set by `Typst` in New Computer Modern unless a font is named. A family that is not found
   (a typo, a face name such as "Georgia Bold", a font not installed) silently falls back to New
   Computer Modern, and a missing italic or bold face is never synthesized. No `LaTeX` installation,
   no `MarkupText`, no `TexTemplate`.
10. There is no glow or bloom in 2D (bloom needs a 3D scene and a `Material`); fake it with wide
    translucent strokes (section 4.4).

## 1. File, configuration, render

```python
import numpy as np                  # never rely on m.np (0.1.1 binds it; main does not)
import manimgx as m
from manimgx.mobject import flow    # not exported at top level

m.config.frame_rate = 30            # the CLI's --fps overrides it after the file loads
m.config.simulation_rate = 30       # = the frame rate: dt updaters tick once per frame
m.config.background_color = m.ManimColor("#0D0C0B")

class OurWorld(m.Scene):
    def construct(self) -> None:
        square = m.Square(1.0, color=m.BLUE_B, stroke_width=3)
        self.play(m.Create(square))                 # 0 s to 1 s
        self.wait(2)                                # 1 s to 3 s, one held frame if nothing updates
        self.play(square.animate.rotate(m.PI / 4), run_time=1.5)
```

- `Python 3.13` or newer. Build mobjects in `setup` or `construct`, not at module level. Render with
  `manimgx render f01.py OurWorld -r 1920x1080 --fps 30 -o out/f01.mp4` (drafts `-r 960x540` or
  `-r 640x360 --fps 15 --preset ultrafast`). **In 0.1.1 the folder of `-o` must exist**: a missing
  `out/` raises `RuntimeError: The system cannot find the path specified` (`main` makes it).
  `manimgx inspect f01.py OurWorld -t 3.5,end` checks the 2D layout and writes
  `<Scene>.storyboard.png`; `manimgx preview` replays on save.
- `m.config` (`config.py:19-79`): `pixel_width` 1920, `pixel_height` 1080, `frame_rate` 60,
  `simulation_rate` 60, `background_color` BLACK, `frame_height` 8 (settable). `frame_width` has no
  setter (`AttributeError`). An unknown name (a `CE` setting) is stored without error and does
  nothing. There is no `tempconfig`.

## 2. Scene structure, frame, time, draw order

### 2.1 The scene

| Call | Signature (defaults) | Behavior |
|---|---|---|
| `construct` | `def construct(self) -> None` | runs once, top to bottom (`scene.py:598`); `setup` before, `tear_down` after |
| `play` | `play(*animations, **options)` (`scene.py:1190`) | all start now; the play lasts as long as the longest; `options` replace each animation's own (`run_time=2` makes each one 2 s: animations of 1 s and 3 s then last 2 s) |
| `wait` | `wait(duration=1.0, stop_condition=None, frozen_frame=None)` (`scene.py:1480`) | updaters run; `stop_condition()` checked each frame |
| `pause` | `pause(duration=1.0)` | `wait(frozen_frame=True)`: picture and updaters stand still (no updater call) |
| `wait_until` | `wait_until(stop_condition, max_time=60)` | |
| `add` | `add(*mobjects) -> Self` (`scene.py:998`) | shown from now; the last is on top; adding again brings to front |
| `remove` | `remove(*mobjects) -> Self` (`scene.py:1039`) | not drawn, updaters stop; the mobject is unchanged |
| `add_foreground_mobjects` | `(*mobjects)` (`scene.py:1057`) | always over the others at equal z-index |
| `bring_to_front` / `bring_to_back` | `(*mobjects)` | front is the same as `add` |
| `time` | property (`scene.py:580`) | scene time in seconds (a float) |
| `next_section` | `next_section(name="unnamed", section_type="default.normal", skip_animations=False, *, notes="")` | a section of the same video |

- Playing any animation on a mobject that is not in the scene adds it, as in `CE`:
  `self.play(m.Rotate(removed, 1))` brings `removed` back.
- **Gotcha (groups split).** Adding or removing a member of a group the scene holds splits the
  group: its other members stay in the scene one by one, and **the group's own updaters stop**
  (`scene.py:1003-1005`, `_restructure` at `scene.py:2268`). `FadeOut(member)` and
  `Uncreate(member)` remove the member at the end, so they split it too (tested: after
  `FadeOut(c)` the scene held `a, b, d` and the group's updater no longer ran). `.animate`,
  `Indicate`, and `FadeIn` of a member already shown do not split. Write `group.remove(member)`
  first, then `self.play(m.FadeOut(member))`; bring a member forward with `set_z_index`, not `add`.

### 2.2 The frame

| Quantity | Value at 16:9 |
|---|---|
| `m.config.frame_height` | 8.0 (the short side is 8 units unless set) |
| `m.config.frame_width` | 14.222 |
| edges | x = ±7.111 (`frame_x_radius`), y = ±4 (`frame_y_radius`); `config.left_side`, `right_side`, `top`, `bottom` are the edge midpoints |
| origin | `m.ORIGIN`, the center; x right, y up; z is depth only (2D draws in painter's order, `rendering/feed.py:426`) |
| scale | 1 unit = 135 px at 1080p |
| stroke width | `stroke_width / 100` units: the default 4 is 0.04 units, 5.4 px at 1080p (`constants.py:136`) |

Directions: `RIGHT (1,0,0)`, `LEFT`, `UP (0,1,0)`, `DOWN`, `UR (1,1,0)`, `UL`, `DR`, `DL` (not
normalized), `OUT (0,0,1)`, `IN`, `ORIGIN`. Angles: `PI`, `TAU`, `DEGREES` (`30 * m.DEGREES`).
Buffers: `SMALL_BUFF` 0.1, `MED_SMALL_BUFF` 0.25, `MED_LARGE_BUFF` 0.5, `LARGE_BUFF` 1.

**Gotcha.** The constants are read-only (`constants.py:68-73`): `p = m.ORIGIN; p += m.UP` raises
`ValueError: output array is read-only`. Write `p = m.ORIGIN + m.UP` or `p = m.ORIGIN.copy()`.

### 2.3 Background

Set `m.config.background_color` at module level, or `self.camera.background_color = ...` inside
`construct` (`scene.py:265-272`; read every frame). To fade it in a play, put
`m.FullScreenRectangle(stroke_width=0, fill_color=c, fill_opacity=1)` at the bottom
(`self.bring_to_back(rect)`) and animate its fill.

### 2.4 Draw order

A frame draws the leaves (members with points) of `self.mobjects` in family order, foreground
mobjects last, then sorts them stably by `z_index` (`display_list`, `scene.py:690-708`). So a higher
`z_index` is on top anywhere in the scene, inside or across groups; at equal `z_index`, later-added
mobjects and later group members are on top (tested). `mob.set_z_index(z, family=True)` sets every
member (`mobject.py:3278`); members added afterward keep 0; `z_index=` is also a constructor
keyword. Mobjects fixed in the frame are drawn after everything, over a world mobject at
`z_index=100` too (tested; `rust/engine/src/render.rs:1911-1929`).

## 3. Shapes

Every constructor also takes the style keywords of section 4. Points must be 3-vectors. Classes in
`mobjects/shapes.py` unless noted; every default look below was read from a fresh instance.

| Class | Signature (defaults) | Default look | Notes |
|---|---|---|---|
| `Polygon` (1655) | `Polygon(*vertices)` | BLUE stroke, no fill | closed through the vertices; `get_vertices()` |
| `Polygram` (1487) | `Polygram(*vertex_groups)` | BLUE | each group a closed path; opposite winding cuts a hole |
| `RegularPolygon` (1758) | `RegularPolygon(n=6, *, radius=1, start_angle=None)` | BLUE | vertices counterclockwise from `start_angle`; None is π/2 (vertex up) for odd n, 0 (vertex right) for even n (`drawing/geometry.py:340`) |
| `RegularPolygram` (1698) | `RegularPolygram(num_vertices, *, density=2, radius=1, start_angle=None)` | BLUE | star polygons |
| `Triangle` (1861) | `Triangle(*, radius=1, start_angle=None)` | BLUE | equilateral, vertex up |
| `Star` (1789) | `Star(n=5, *, outer_radius=1, inner_radius=None, density=2, start_angle=TAU/4)` | BLUE | |
| `Rectangle` (1918) | `Rectangle(color=None, height=2.0, width=4.0, grid_xstep=None, grid_ystep=None, mark_paths_closed=False)` | WHITE | the first positional argument is the color; vertices counterclockwise from the top right |
| `Square` (2096) | `Square(side_length=2.0)` | WHITE | `side_length` property |
| `RoundedRectangle` (2133) | `RoundedRectangle(corner_radius=0.5, *, height=2.0, width=4.0)` | WHITE | `Polygram.round_corners(radius)` (1563) rounds any polygon |
| `Line` (2683) | `Line(start=LEFT, end=RIGHT, buff=0, path_arc=0)` | WHITE, width 4 | one cubic curve; an end may be a mobject: the line stops at the anchor of its outline farthest toward the other end (a square's corner, not the middle of its edge); `get_length`, `get_angle`, `get_unit_vector`, `set_length`, `set_angle`, `put_start_and_end_on(a, b)` |
| `DashedLine` (3122) | `DashedLine(start=LEFT, end=RIGHT, buff=0, path_arc=0, *, dash_length=0.05, dashed_ratio=0.5)` | WHITE | one path drawn through a dash window, at least 2 dashes; **no dash submobjects** |
| `DashedVMobject` (2995) | `DashedVMobject(vmobject, num_dashes=15, dashed_ratio=0.5, dash_offset=0, equal_lengths=True)` | the path's | one path with a dash window as well (0 submobjects) |
| `Arrow` (3309) | `Arrow(start=LEFT, end=RIGHT, *, buff=0.25, max_tip_length_to_length_ratio=0.25, max_stroke_width_to_length_ratio=5, tip_shape=ArrowTriangleFilledTip)` | WHITE, width 6 | `Vector(direction=RIGHT, buff=0)`, `DoubleArrow` |
| `Dot` (1060) | `Dot(point=ORIGIN, radius=0.08)` | WHITE fill, no stroke | |
| `Circle` (936) | `Circle(radius=None, color=None, *, num_components=9, arc_center=ORIGIN)` | RED | radius None is 1; 8 cubic arcs counterclockwise from the rightmost point; `point_at_angle(a)`, `surround(mob)`, `Circle.from_three_points(p1, p2, p3)` |
| `Ellipse` (1138) | `Ellipse(width=2, height=1)` | RED | |
| `Arc` (648) | `Arc(radius=1.0, start_angle=0, angle=TAU/4, num_components=9, arc_center=ORIGIN)` | WHITE | `get_arc_center()` |
| `ArcBetweenPoints` (763) | `ArcBetweenPoints(start, end, angle=TAU/4, radius=None)` | WHITE | |
| `Annulus` (1258) | `Annulus(inner_radius=1, outer_radius=2)` | WHITE fill, no stroke | |
| `AnnularSector` (1171) | `AnnularSector(inner_radius=1, outer_radius=2, angle=TAU/4, start_angle=0)` | WHITE fill, no stroke | |
| `Sector` (1228) | `Sector(radius=1, *, angle=TAU/4, start_angle=0)` | WHITE fill, no stroke | `outer_radius=` raises `TypeError` |
| `CubicBezier` (1311) | `CubicBezier(start_anchor, start_handle, end_handle, end_anchor)` | WHITE | |
| `ArcPolygon` (1356) | `ArcPolygon(*vertices, angle=PI/4, radius=None, arc_config=None)` | WHITE | |
| `Elbow` (3269) | `Elbow(width=0.2, angle=0)` | WHITE | `RightAngle(line1, line2, length=None)` |
| `Cutout` (2173) | `Cutout(main_shape, *holes)` | WHITE | |
| `ConvexHull` (2217) | `ConvexHull(*points, tolerance=1e-5)` | BLUE | |
| `Union` (3959), `Intersection` (4034) | `(*vmobjects)` | WHITE | Boolean regions as a new path (`skia-pathops`); z is dropped |
| `Difference` (4000), `Exclusion` (4067) | `(subject, clip)` | WHITE | |
| `FullScreenRectangle` (2065) | `FullScreenRectangle(aspect_ratio=16/9)` | WHITE stroke | as tall as the frame (8 by 14.222); `ScreenRectangle(aspect_ratio=16/9, height=4)` |
| `CurvesAsSubmobjects` (2935) | `CurvesAsSubmobjects(vmobject)` | the path's | one part per curve (for stepped color along a path) |
| `VectorizedPoint` (`mobject.py:5999`) | `VectorizedPoint(location=ORIGIN)` | invisible | |
| `PMobject` (`mobject.py:6213`) | `PMobject(stroke_width=4).add_points(points, rgbas=None, color=None, alpha=1.0)` | WHITE | a cloud of disks `stroke_width/100` units wide; one mobject for thousands of dots |
| `MeshMobject` (`mobject.py:6480`) | `MeshMobject(vertices, triangles, *, vertex_colors=None, uvs=None, texture=None)` | WHITE, opaque | colors blend across triangles |

`SurroundingRectangle(*mobjects, buff=0.1, corner_radius=0.0)` is PURE_YELLOW by default.

**Paths by hand** (`VMobject`, `mobject.py:4697`): cubic curves, four control points each; a new
subpath starts wherever a curve does not begin where the last one ended. The fill closes every
subpath with a straight line, so do not fill a path made of separate segments.

```python
path = m.VMobject(stroke_color=m.GREY_B, stroke_width=4)
path.set_points_as_corners([a, b, c, a])     # straight sides; open unless it ends where it began
path.start_new_path(d)                       # a second subpath
path.add_line_to(e)                          # also add_points_as_corners(pts), close_path()
path.add_cubic_bezier_curve_to(h1, h2, f)    # also add_quadratic_bezier_curve_to(h, f), add_smooth_curve_to(f)
curve = m.VMobject().set_points_smoothly([p0, p1, p2, p3])   # a spline; make_smooth(), make_jagged()
path.set_points(new_array)                   # four per curve; mob.points is read-only, never edit it
```

## 4. Style

### 4.1 Keywords and setters

Style keywords taken by every mobject (`drawing/paint.py:1173-1277`), with defaults: `color`
(WHITE unless the class says otherwise), `fill_color`, `fill_opacity` (0), `stroke_color`,
`stroke_opacity` (1), `stroke_width` (4), `background_stroke_color` (BLACK),
`background_stroke_width` (0), `background_stroke_opacity` (1), `sheen_factor` (0),
`sheen_direction` (UL), `joint_type` (AUTO, mitered), `cap_style` (AUTO, butt), `z_index` (0),
`name`. An unknown keyword is silently ignored at run time (a misspelled `Circle(colr=m.BLUE)` stays red).
Style keywords given to a `VGroup` do not restyle its members (`VGroup(sq, color=RED)` leaves `sq`
white); use the setters.

| Setter | Signature (`mobject.py`) | Notes |
|---|---|---|
| `set_fill` | `set_fill(color=None, opacity=None, family=True)` (3316) | None keeps the present value; lists of colors and opacities make gradient stops |
| `set_stroke` | `set_stroke(color=None, width=None, opacity=None, background=False, family=True)` (3351) | `background=True` sets the background stroke |
| `set_color` | `set_color(color, family=True)` (3492) | fill and stroke colors; opacities are kept, so an unfilled shape stays unfilled |
| `set_opacity` | `set_opacity(opacity, family=True)` (3523) | sets fill, stroke, and background opacity alike: **an unfilled shape becomes filled** |
| `fade` | `fade(darkness=0.5, family=True)` (3550) | multiplies every opacity by `1 - darkness` |
| `set_style` | `set_style(fill_color=..., fill_opacity=..., stroke_color=..., stroke_width=..., ...)` (3402) | |
| `match_style` | `match_style(mobject, family=True)` | |
| `set_sheen` | `set_sheen(factor, direction=None, family=True)` (3570) | |
| `set_sheen_direction` | `set_sheen_direction(direction, family=True)` (3599) | also the axis of every gradient |
| `set_cap_style` | `set_cap_style(m.CapStyleType.ROUND)` (4751) | there is no `set_joint_type`; pass `joint_type=` or assign `mob.joint_type` (own paint only) |

Properties read the mobject's own value and set the whole family: `color`, `fill_color`,
`stroke_color`, `fill_opacity`, `stroke_opacity`, `stroke_width` (`mobject.py:3684-3709`). The
getters `get_color()`, `get_fill_color()`, and the like still work; they are deprecated for type
checkers only (no warning at run time). `fill_rgbas`, `stroke_rgbas`, and `background_stroke_rgbas`
(`mobject.py:734-741`) read and assign raw `(n, 4)` RGBA rows of the mobject's own paint, the
fastest way to set many gradient stops every frame (section 12).

### 4.2 Colors

- Named (`CE 0.21`'s values, `drawing/paint.py:908-998`): `WHITE`, `BLACK`, `GREY`/`GRAY`, `BLUE`,
  `TEAL`, `GREEN`, `YELLOW`, `GOLD`, `RED`, `MAROON`, `PURPLE` (each with `_A` lightest to `_E`
  darkest; the plain name is `_C`), `PINK`, `LIGHT_PINK`, `ORANGE`, `LIGHT_BROWN`, `DARK_BROWN`,
  `GREY_BROWN`, `DARK_BLUE`, `PURE_RED`, `PURE_GREEN`, `PURE_BLUE`, `PURE_CYAN`, `PURE_MAGENTA`,
  `PURE_YELLOW`. Each is a `ManimColor`, which is also a hex string.
- `m.ManimColor(value, alpha=1.0)` (`paint.py:273`) reads `"#58C4DD"`, `"#RGB"`, a name in any
  case, an int `0xFC6255`, or three or four numbers. **Gotcha.** Numbers are 0 to 1 only if all are
  floats: `(1.0, 0.5, 0.0)` is orange (`#FF8000`), `(1, 0.5, 0)` is read on a 0 to 255 scale
  (`#010000`, nearly black). Methods: `to_rgb()`, `to_rgba()`, `to_hex()`, `lighter(0.2)`,
  `darker(0.2)`, `interpolate(other, t)`, `invert()`; `ManimColor.from_hsv((h, s, v))`, `from_hsl`,
  `from_rgb`, `from_rgba`.
- **A color's alpha is ignored by the style setters** (`paint.py:1351-1363`): `"#FF000080"` paints
  opaque red, through `color=` and `set_fill` alike. Give opacity with `fill_opacity`,
  `stroke_opacity`, or `opacity=`.
- `m.interpolate_color(a, b, alpha)` (`paint.py:692`) and every color blend (transforms,
  gradients) mix in **OKLab**, weighted by opacity, not in RGB as `CE` does: red and blue mix to
  `#8C53A2`. In 0.1.1, `a` and `b` may be hex strings or names; on `main` they must be `ManimColor`
  objects, so wrapping them keeps code portable: `m.interpolate_color(m.ManimColor("#C0A060"), BG, 0.3)`.
  One call costs about 0.6 ms: for many colors per frame, mix `numpy` rows (section 14.3).
- Also: `m.color_gradient(colors, n)` (`paint.py:725`), `m.average_color(*colors)`,
  `m.invert_color(c)`, `m.random_color()`, `m.random_bright_color()`,
  `m.colors_by_value(colorscale, values, low, high)`. `CE`'s `rgb_to_hex`, `hex_to_rgb`, and
  `color_to_rgba` do not exist; `color_to_rgb` and `rgb_to_color` are deprecated.

### 4.3 Gradients

- Several colors make a **linear gradient across the mobject's bounding box** along its
  `sheen_direction` (`get_gradient_start_and_end_points`, `mobject.py:4798`; drawn per pixel with
  evenly spaced stops, `rust/engine/src/paint.wgsl:61-66`). This holds for fills and for strokes:
  a stroke gradient is spatial, not along the path (rendered: an arc stroked `[RED, BLUE]` runs
  red to blue from left to right, whatever the path does). Any number of stops;
  `set_fill(colors, opacity=[...])` and `set_stroke(colors, opacity=[...])` give each stop its own
  opacity.
- The first color sits at the side opposite the direction, the last toward it. With the default
  UL the first color is at the **lower right corner**. For a left to right ramp write
  `mob.set_sheen_direction(m.RIGHT)`.
- The axis runs from the box's center minus to plus **half the box's size times the direction,
  component by component**. With a unit direction on a diagonal line, the ramp spans only about
  71% of the line (steeper, clamped near the ends); see the Woman below for an exact fix.
- `rotate` (also `.animate.rotate`, `Rotate`) turns the sheen direction with the mobject
  (`mobject.py:1871-1877`), so a gradient keeps its place on a turning figure.
- `set_color_by_gradient(*colors)` (`mobject.py:3740`) gives each drawn member of the family one
  solid color, in family order (glyphs of a text, dots of a group). On a lone shape it yields one
  solid color, the last (rendered: a square given RED, GREEN, BLUE is blue). For stepped color along
  a path, split it with `CurvesAsSubmobjects(path.insert_n_curves(k))` and call
  `set_color_by_gradient` on the parts (the steps show). `set_colors_by_radial_gradient(center,
  radius, inner_color, outer_color)` colors members by distance.
- `path.gradient_frame = other` makes the gradient span `other`'s box instead of the path's; parts
  that share one show a single gradient across them all. A copy of a group remaps it to the copy's
  member.
- `set_sheen(factor, direction)` turns each color into a two-stop gradient toward the color plus
  `factor` (clipped RGB); a negative factor darkens toward black, opaque (it does not fade).

**A Woman's line, bright at the front and fading behind** (rendered and checked at five headings):

```python
EDGE = m.ManimColor("#F2E8D5")

def woman(length: float = 1.0, heading: float = 0.0, width: float = 3) -> m.VGroup:
    """VGroup(line, span): a stroke gradient from near-invisible (back) to full (front). The span,
    an invisible circle of half the length, is the gradient's box: the same at every angle, so
    the ramp runs exactly end to end whatever the heading."""
    line = m.Line(m.LEFT * length / 2, m.RIGHT * length / 2, stroke_width=width)
    line.set_stroke([EDGE, EDGE], opacity=[0.05, 1.0]).set_sheen_direction(m.RIGHT)  # front: +x
    span = m.Circle(radius=length / 2, stroke_width=0)
    line.gradient_frame = span
    return m.VGroup(line, span).rotate(heading)     # rotate turns the gradient with her
```

Without the span the line alone works too (`set_sheen_direction(heading direction)`), with the
steeper ramp on diagonals described above. Keep the span in the same group so it moves with her.

### 4.4 Background strokes, glow, dashes, caps, and joints

- **Background stroke**: an outline drawn behind the fill, e.g. dark edges for captions over busy
  art: `text.set_stroke(m.BLACK, width=8, background=True)`. A translucent one is a free glow band.
- **Glow and bloom do not exist in 2D.** `camera.bloom` acts only in a `ThreeDScene` on mobjects
  with a `Material` (`rendering/feed.py:477` sends 0 in 2D). Fake it with wide translucent strokes.
  One mobject can carry two translucent bands (its stroke and its background stroke); each extra
  leaf costs drawing time. Rendered side by side (close-up and street scale) and timed on 40
  figures moving by `.animate` for 10 s at 1080p30, `--preset ultrafast` (best of three runs,
  section 12):

| Style | Leaves per figure | Look | 40 figures, 300 frames |
|---|---|---|---|
| plain edge | 1 | crisp, no glow | 4.9 s (61 fps) |
| edge + translucent background stroke | 1 | a flat band with a hard outer edge | 4.6 s (65 fps): free |
| `luminous` below: body with background stroke + one aura copy | 2 | soft four-band glow, close to the next row | 6.0 s (50 fps) |
| `glowing` below, 3 aura copies + body | 4 | soft glow | 10.0 s (30 fps) |
| 6 aura copies + body | 7 | softest, brightest | 15.3 s (20 fps) |

```python
def luminous(mob: m.VMobject, color: m.ManimColor, edge: float = 3,
             inner=(7, 0.18), outer=((14, 0.07), (26, 0.035))) -> m.VGroup:
    """A bright edge over a soft glow in two leaves (the recommended figure look). The body's
    background stroke is the inner band; one aura copy behind carries two outer bands."""
    mob.set_stroke(color, width=edge)
    mob.set_stroke(color, width=inner[0], opacity=inner[1], background=True)
    mob.joint_type = m.LineJointType.ROUND
    aura = mob.copy().clear_updaters().set_fill(opacity=0)
    aura.set_stroke(color, width=outer[0][0], opacity=outer[0][1])
    aura.set_stroke(color, width=outer[1][0], opacity=outer[1][1], background=True)
    return m.VGroup(aura, mob)               # the aura is drawn first, behind

def glowing(mob: m.VMobject, color: m.ManimColor,
            layers=((16, 0.05), (9, 0.10), (5, 0.20))) -> m.VGroup:
    """Stacked copies: soft, but four leaves; about twice the render time of a plain figure,
    under `.animate` and under updaters alike (section 12). Only the aura takes `color`: style
    the body first (a default `Triangle` stays blue)."""
    aura = m.VGroup(*(mob.copy().clear_updaters().set_fill(opacity=0)
                      .set_stroke(color, width=w, opacity=a) for w, a in layers))
    return m.VGroup(aura, mob)
```

  Other fakes: concentric translucent `Dot`s, or two or three `PMobject` layers of large
  translucent points (`examples/kuramoto_fireflies.py:149-165`). Glow widths are in scene units,
  so a camera zoom widens the glow with the figure.
- **Dashes**: `DashedLine` and `DashedVMobject` above. The pattern is fixed when made; for moving
  dashes rebuild it every frame (tested),
  `m.always_redraw(lambda: m.DashedVMobject(path, num_dashes=30, dash_offset=t.get_value()))`.
- **Caps** (`constants.py:188`): `m.CapStyleType.AUTO` (butt), `ROUND`, `BUTT`, `SQUARE`. They end
  open paths, every dash, and the moving end of `Create`. **Joints** (`constants.py:151`):
  `m.LineJointType.AUTO` (miter), `ROUND`, `BEVEL`, `MITER`; a miter whose point would lie more
  than 5 stroke widths from the corner is beveled (an Isosceles needle's apex always is). A 2D
  scene draws both, for the stroke and the background stroke alike; a 3D scene draws butt caps and
  miters.

## 5. Placement and transforms

All return the mobject, so they chain. All act on the whole family.

| Method | Signature (`mobject.py`) | Notes |
|---|---|---|
| `shift` | `shift(*vectors)` (1720) | several vectors are added |
| `move_to` | `move_to(point_or_mobject, aligned_edge=ORIGIN, coor_mask=(1,1,1))` (2453) | |
| `next_to` | `next_to(mobject_or_point, direction=RIGHT, buff=0.25, aligned_edge=ORIGIN, submobject_to_align=None, index_of_submobject_to_align=None, coor_mask=(1,1,1))` (2494) | a diagonal puts corner to corner |
| `align_to` | `align_to(mobject_or_point, direction=ORIGIN)` (2719) | `align_to(floor, DOWN)` moves vertically only |
| `to_edge` / `to_corner` | `to_edge(edge=LEFT, buff=0.5)`, `to_corner(corner=DL, buff=0.5)` (2615, 2587) | measured on the configured frame at the origin, **not the moved camera** (tested: with the frame at x = 5, `to_edge(UP)` still centers at x = 0) |
| `center`, `set_x`, `set_y` | `set_x(x, direction=ORIGIN)` | `get_x(direction=ORIGIN)`, `get_y` |
| `rotate` | `rotate(angle, axis=OUT, *, about_point=None, about_edge=None)` (1829) | **the pivot is keyword-only**; default pivot is the bounding-box center; counterclockwise for positive angles |
| `scale` | `scale(scale_factor, scale_stroke=False, *, about_point=None, about_edge=None)` (1765) | stroke widths are kept unless `scale_stroke`; a list gives per-axis factors; negative reflects |
| `stretch` | `stretch(factor, dim, *, about_point=None, about_edge=None)` (1945) | `stretch_to_fit_width(w)`, `stretch_to_fit_height(h)` |
| `flip` | `flip(axis=UP, *, about_point=None, about_edge=None)` (1894) | a half turn about `axis`: mirrors; animated, it turns over through space |
| size | `width`, `height` properties (settable: scales); `scale_to_fit_width(w)`, `scale_to_fit_height(h)`, `set(width=w)` | **`set_width`/`set_height` do not exist** (AttributeError); `get_width()` works (deprecated); **`get_height()` does not exist in 0.1.1** (main only) |
| `arrange` | `arrange(direction=RIGHT, buff=0.25, center=True, aligned_edge=..., ...)` (3019) | centers at the origin unless `center=False` |
| `arrange_in_grid` | `arrange_in_grid(rows=None, cols=None, buff=0.25, cell_alignment=ORIGIN, row_alignments=None, col_alignments=None, row_heights=None, col_widths=None, flow_order="rd")` (3068) | |
| `replace`, `match_width`, `match_height`, `match_x`, `match_y` | `replace(mobject, dim_to_match=0, stretch=False)` | |
| `get_center` | `get_center()` (2267) | **bounding-box center**: for a triangle or pentagon it is not the polygon's center (section 14.1); computed from the curves, so it is slow in per-frame loops (section 12) |
| corners | `get_critical_point(d)` (2226) = `get_corner(d)`, `get_top()`, `get_bottom()`, `get_left()`, `get_right()` | `get_boundary_point(d)`: the farthest anchor |
| along a path | `get_start()`, `get_end()`, `point_from_proportion(alpha)` (5581) | by arc length; `alpha` outside [0, 1] raises `ValueError` |
| polygon | `get_vertices()` (`shapes.py:1537`) | Polygram family only; counterclockwise from vertex 0 |
| state | `copy()` (1258), `generate_target()` (1268), `save_state()` (1298), `restore()`, `become(mob)` (4060) | a copy shares points and paint until changed (cheap) and runs the same updater functions |

**Groups.** `m.VGroup` is `m.Group` (`mobject.py:5995`): it holds any mobjects, images and clouds
included. `group[i]`, slices (a new `Group`), iteration, `len`, `add`, `add_to_back`, `insert`,
`remove`, `+=`, `-=`. A non-group mobject that has points and submobjects iterates itself first:
for a square with a dot added, `sq[0] is sq` and `sq[1]` is the dot. Build characters as `VGroup`s.

## 6. Animations

### 6.1 Catalog

Options every animation takes (`animation/timeline.py:61-110`): `run_time` (1), `rate_func`
(`smooth`), `lag_ratio` (0), `reverse_rate_function` (False), `remover`, `introducer`,
`suspend_mobject_updating` (True: updaters keep acting beneath the animation), `name`.
Transforms add `path_arc` (0), `path_arc_axis` (OUT), `path_arc_centers`, `path_func`
(`animation/transform.py:169`). Unknown keywords are ignored.

| Animation | Signature (defaults) | File:line, notes |
|---|---|---|
| `Create` | `Create(mobject)`; `lag_ratio=1` | `motion.py:155`; draws parts one after another; adds at start |
| `Uncreate` | `Uncreate(mobject)` | `motion.py:183`; removes at end |
| `DrawBorderThenFill` | `DrawBorderThenFill(vmobject, stroke_width=2, stroke_color=None)`; 2 s, `double_smooth` | `motion.py:264` |
| `Write` | `Write(vmobject, reverse=False)`; `linear`, 1 s below 15 parts else 2 s, `lag_ratio=min(4/n, 0.2)` | `motion.py:355`; `Unwrite(vmobject, reverse=True)` |
| `FadeIn` / `FadeOut` | `FadeIn(*mobjects, shift=None, target_position=None, scale=1)` | `motion.py:483`, `527`; `FadeOut` removes at the end and leaves the mobject as it was (tested: position and opacity restored) |
| `GrowFromCenter` | `GrowFromCenter(mobject, point_color=None)` | `motion.py:621`; `GrowFromPoint(mob, point)`, `GrowFromEdge(mob, edge)`, `GrowArrow(arrow)`, `SpinInFromNothing(mob, angle=PI/2)`, `ShrinkToCenter(mob)` |
| `Transform` | `Transform(mobject, target_mobject, path_func=None, path_arc=0, path_arc_axis=OUT, path_arc_centers=None, replace_mobject_with_target_in_scene=False)` | `transform.py:191`; `mobject` takes the target's shape and style; the target is not added. **In 0.1.1 the mobject keeps the parts the matching added**: `Transform(four_parts, one_part)` leaves `len(mob) == 4`, three of them stacked invisible copies (opacity 0), so a later `set_opacity` or `set_fill(opacity=...)` on it shows the duplicates. When part counts differ, use `ReplacementTransform`, or carry on with the target |
| `ReplacementTransform` | `ReplacementTransform(mobject, target_mobject)` | `motion.py:919`; the target takes the place, even inside a group (tested: no split, `group[i] is target`) |
| `TransformFromCopy` | `TransformFromCopy(mobject, target_mobject)` | `motion.py:955` |
| `TransformMatchingShapes` | `TransformMatchingShapes(mobject, target_mobject, transform_mismatches=False, fade_transform_mismatches=False, key_map=None)` | `matching.py:173`; `TransformMatchingTex` (227) |
| `FadeTransform` | `FadeTransform(mobject, target_mobject, stretch=True, dim_to_match=1)` | `motion.py:1491` |
| `MoveToTarget` / `Restore` | `MoveToTarget(mobject)` after `generate_target()`; `Restore(mobject)` after `save_state()` | `motion.py:1064`, `1264` |
| `Rotate` | `Rotate(mobject, angle=PI, axis=OUT, about_point=None, about_edge=None)` | `motion.py:825`; rigid; an unset pivot is read when the animation begins |
| `Rotating` | `Rotating(mobject, angle=TAU, axis=OUT, about_point=None, about_edge=None)`; 5 s, `linear` | `motion.py:1808`; write `angle=` (a `CE` `radians=` is ignored) |
| `MoveAlongPath` | `MoveAlongPath(mobject, path)` | `motion.py:1852`; center travels by arc length from the path's start |
| `Indicate` | `Indicate(mobject, scale_factor=1.2, color=PURE_YELLOW)`; `there_and_back` | `motion.py:784` |
| `Flash` | `Flash(point_or_mobject, line_length=0.2, num_lines=12, flash_radius=0.1, line_stroke_width=3, color=PURE_YELLOW, time_width=1)` | `motion.py:2761` |
| `Circumscribe` | `Circumscribe(mobject, shape=None, fade_in=False, fade_out=False, time_width=0.3, buff=0.1, color=PURE_YELLOW, stroke_width=4)` | `motion.py:2892`; `shape=m.Circle` for a ring |
| `Wiggle` | `Wiggle(mobject, scale_value=1.1, rotation_angle=0.01*TAU, n_wiggles=6, scale_about_point=None, rotate_about_point=None)`; 2 s | `motion.py:2171` |
| `ShowPassingFlash` | `ShowPassingFlash(vmobject, time_width=0.1)` | `motion.py:215`; removes at end |
| `Blink`, `FocusOn`, `ApplyWave`, `Broadcast` | `Blink(mob, time_on=0.5, time_off=0.5, blinks=1, hide_at_end=False)` (1.5 s), `FocusOn(point, opacity=0.2, color=GREY)` (2 s), `ApplyWave(mob, direction=UP, amplitude=0.2)` (2 s) | `motion.py:2970`, `1620`, `2013`, `3021` |
| `UpdateFromFunc` / `UpdateFromAlphaFunc` | `UpdateFromFunc(mob, f)` with `f(mob)`; `UpdateFromAlphaFunc(mob, f)` with `f(mob, eased_alpha)` | `motion.py:1670`, `1716` |
| text reveals | `AddTextLetterByLetter(text, time_per_char=0.1)`, `AddTextWordByWord(text, time_per_char=0.06)`, `TypeWithCursor(text, cursor)`, `ShowIncreasingSubsets(group)` | `motion.py:2449`, `2712`, `2531`, `2327` |
| `AnimationGroup` | `AnimationGroup(*animations, group=None, lag_ratio=0, run_time=None, rate_func=linear)` | `timeline.py:1015`; `run_time` stretches the whole layout; each part keeps its own easing |
| `Succession` | `Succession(*animations)`; `lag_ratio=1` | `timeline.py:1319` |
| `LaggedStart` | `LaggedStart(*animations, lag_ratio=0.05)` | `timeline.py:1355` |
| `LaggedStartMap` | `LaggedStartMap(AnimationClass, mobject, arg_creator=None, run_time=2, lag_ratio=0.05, **per_animation)` | `timeline.py:1390` |
| `ChangeSpeed` | `ChangeSpeed(anim, speedinfo={progress: speed}, affects_speed_updaters=True)` | `timeline.py:1442` |
| `Wait` / `Add` | `Wait(run_time=1, stop_condition=None, frozen_frame=None)`; `Add(*mobjects)` adds at its moment in a `Succession` | `timeline.py:695`, `750` |

Deprecated but working: `ApplyMethod`, `ScaleInPlace`, `FadeToColor` (use `.animate`).
Default colors differ from `CE`: `Indicate`, `Flash`, `Circumscribe`, and `SurroundingRectangle` use
`PURE_YELLOW` (#FFFF00), not `YELLOW` (#F7D96F). `become(other)` in 0.1.1 also first gives both
families the same structure, so `four_parts.become(one_part)` keeps four parts.

### 6.2 `.animate`: what it does, and its limits

`mob.animate.method(...).method(...)` (`mobject.py:4245`, `transform.py:823`) records calls; each
is tried at once on a copy, so a wrong call fails where it is written (`AttributeError` for a
missing method, `ValueError` for a bad argument).

- The calls run on the mobject **as it is when the animation begins** (`_replay`,
  `transform.py:971`): `m.Succession(sq.animate.shift(2 * m.RIGHT), sq.animate.rotate(m.PI / 4))`
  turns the square where the shift left it (tested; `tests/integration/test_motion.py:71-80`).
- Mobject arguments are **copied where the call is written** (`_Call`, `transform.py:425`):
  `dot.animate.move_to(other)` goes where `other` was at that line, even if `other` moves before
  the play (tested); arrays (`about_point`) too.
- Motion: `rotate` and `flip` turn the mobject rigidly about their pivot through the whole angle
  (`rotate(TAU)` is a full turn; a 2-unit square turned a quarter is 2.83 wide halfway); every
  other call moves the center in a straight line, and the rest of the change (size, color, shape)
  blends along the way. A function given as `mob.animate(lambda x: x.rotate(a))` is not a turn: it
  blends straight (the same square passes through a diamond 2.0 wide).
- Options go first, once: `mob.animate(run_time=2, rate_func=m.linear, path_arc=m.PI / 2).shift(...)`.
  Options after a method raise `ValueError`. `path_arc` or `path_func` replace the motion.
- A type checker knows only `ManimGX`'s methods through `.animate`; record your own with
  `mob.animate(lambda x: x.my_method())`.
- `MoveToTarget` and `Transform` with a target that carries updaters (a `generate_target()` copy of
  an updating mobject) run the target's updaters during the play, so the target moves and the
  mobject chases it (`transform.py:349-383`; tested: a target drifting up 1 unit per second ended
  the 1 s play 1 unit higher; with `mob.target.clear_updaters()` it ended on the target). Clear
  them first.

### 6.3 Composition

- Transforms of one mobject that **begin together** compose: `sq.animate.shift(RIGHT)` and
  `m.Rotate(sq, PI / 4)` in one play move and turn it (tested); for paint, the last changer of each
  field wins (`tests/integration/test_motion.py:142-158`). `CE` lets the last animation win.
- A transform that **begins later** takes the mobject over: the earlier one no longer moves it
  (`test_motion.py:160-176`; tested: a 2 s shift of 4 units joined at 1 s by a `Rotate` ended at
  x = 2, turned). To walk and turn with overlap, use one `.animate` chain or an updater.
- `lag_ratio` on one animation staggers its **parts**, the leaves of its family: a character's
  body and eye are separate parts (tested: `FadeIn(group, lag_ratio=0.5)` halfway showed opacities
  1, 0.5, 0). To stagger characters, use
  `m.LaggedStart(*(m.FadeIn(c) for c in crowd), lag_ratio=0.1)`.

### 6.4 Rate functions

All top level (`animation/easing.py`): `linear`, `smooth(t, inflection=10.0)`, `smoothstep`,
`smootherstep`, `rush_into`, `rush_from`, `slow_into`, `double_smooth`, `there_and_back`,
`there_and_back_with_pause(t, pause_ratio=1/3)`, `running_start(t, pull_factor=-0.5)`,
`wiggle(t, wiggles=2)`, `lingering`, `exponential_decay(t, half_life=0.1)`, and the `ease_in_`,
`ease_out_`, `ease_in_out_` families of `sine`, `quad`, `cubic`, `quart`, `quint`, `expo`, `circ`,
`back`, `elastic`, `bounce`. Factories: `squish_rate_func(func, a=0.4, b=0.6)`,
`not_quite_there(func=smooth, proportion=0.7)`; decorators `unit_interval` and `zero` for your
own. `CE`'s `smoothererstep` does not exist. Defaults: `smooth` for most; `linear` for `Write`,
`Rotating`, `Flash`, `Wait`, and the time of groups; `double_smooth` for `DrawBorderThenFill`;
`there_and_back` for `Indicate`.

## 7. Updaters and trackers

```python
label.add_updater(lambda mob: mob.next_to(dot, m.UP))         # per frame: restores a relation
dot.add_updater(lambda mob, dt: mob.shift(0.5 * dt * m.RIGHT))  # time-based: the name must be dt
```

- `add_updater(update_function, index=None, call_updater=False)` (`mobject.py:1447`). It is
  time-based if and only if a parameter is named `dt` (`_per_frame`, `mobject.py:204`); a
  `lambda m, delta:` is called as per-frame and fails (`TypeError: missing ... 'delta'`).
- Per-frame updaters run at each frame and at the end of each play and wait (31 calls in a 1 s
  wait at 30 fps), never at simulation ticks. They must restore a relation (idempotent); one that
  adds a fixed step per call depends on the frame rate.
- Time-based updaters get the exact seconds since their last call. Unless declared a **flow**,
  they are simulated: they step at `config.simulation_rate` ticks per second (60) and at play
  ends, never at frames, and a frame shows the last tick (`config.py:44-53`; 61 calls in a 1 s
  wait). At 30 fps the default 60 doubles the cost of every integrator: set
  `m.config.simulation_rate = 30` (or a multiple of the frame rate) so frames fall on ticks.
- `@flow` (`from manimgx.mobject import flow`, `mobject.py:222`) declares a time-based updater whose
  result does not depend on how time is split (constant velocity or spin, or a pure function of
  elapsed time): it then runs at each frame and costs no ticks (31 calls a second at 30 fps). But
  while any simulated updater is in the scene, the scene computes every tick and flows run at
  every tick too (61 calls). Do not declare an integrator (a turn followed by a step along the new
  heading) a flow.
- Order (tested): the scene's mobjects in the order added, a mobject's own updaters before its
  submobjects'; then scene updaters `self.add_updater(f)` with `f(dt)`. Add a follower after what
  it follows. Updaters run only for mobjects in the scene: the camera frame's updaters do nothing
  until `self.add(self.camera.frame)` (tested).
- They keep running while an animation plays the mobject (`CE` suspends them); under `.animate`
  each frame shows the animation applied on top of what the updaters made (a dot drifting up 1
  unit per second while `.animate.shift(2 * RIGHT)` plays for 2 s ends at (2, 2)). A `Transform`
  or `MoveToTarget` toward a fixed target ends on the target: the updaters' motion during the play
  is blended out by its end (the same dot transformed onto a dot at (3, 0) ends at (3, 0)). Stop
  them with `remove_updater(f)`, `clear_updaters(recursive=True)`, `suspend_updating()`,
  `resume_updating()`.

| Helper | Signature | Notes |
|---|---|---|
| `mob.always.next_to(dot, m.UP)` | proxy (`mobject.py:1597`) | each call made now and every frame; pass mobjects, not positions |
| `m.always(method, *args, **kwargs)` | `updaters.py:74` | `m.always(label.next_to, dot, m.UP)` |
| `m.always_redraw(func)` | `updaters.py:131` | `func()` rebuilt every frame, then `become`; costly for text |
| `m.always_shift(mob, direction=RIGHT, rate=0.1)` | `updaters.py:168` | a flow; units per second |
| `m.always_rotate(mob, rate=20*DEGREES, axis=OUT, about_point=None)` | `updaters.py:205` | a flow |
| `m.turn_animation_into_updater(anim, cycle=False, delay=0)`, `m.cycle_animation(anim, delay=0)` | `updaters.py:248`, `333` | an animation on the mobject's own clock |
| `m.TracedPath(point_func, dissipating_time=None, stroke_color=WHITE, stroke_width=2)` | `updaters.py:484` | `m.TracedPath(dot.get_center)` |
| `m.ValueTracker(value=0)` | `mobject.py:4542` | `get_value()`, `set_value(v)`, `increment_value(d)`, `+=`, `-=`, `tracker.animate.set_value(v)`; never drawn; playing it adds it to the scene, which is harmless |
| `m.DecimalNumber(number=0, num_decimal_places=2, mob_class=MathTex, include_sign=False, group_with_commas=True, digit_buff_per_font_unit=0.001, show_ellipsis=False, unit=None, unit_buff_per_font_unit=0, include_background_rectangle=False, edge_to_fix=LEFT, font_size=48)` | `mobjects/numbers.py:80` | `set_value(v)`; `m.ChangeDecimalToValue(dec, target)`; `m.Integer`, `m.Variable` |

```python
level = m.ValueTracker(0.0)          # drive motion by dt, self.time or trackers; never count frames
bar = m.always_redraw(lambda: m.Line(m.ORIGIN, [level.get_value(), 0, 0], color=m.GOLD))
reading = m.DecimalNumber(0, num_decimal_places=1).add_updater(lambda d: d.set_value(level.get_value()))
self.add(bar, reading)
self.play(level.animate.set_value(4), run_time=3)
```

## 8. Text and mathematics

### 8.1 `Text`

`Text(text, line_spacing=-1, font="", slant=NORMAL, weight=NORMAL, t2c=None, t2g=None, t2s=None,
t2w=None, gradient=None, tab_width=4, disable_ligatures=False, **typst_options)`
(`mobjects/text.py:877`). `Typst` options (`text.py:116-143`): `font_size=48`, `color`, `width`,
`height`, `should_center=True`, `font_paths=None`, `typst_preamble=""`, `font_scale=1.0`,
`package_path=None`, and paint keywords (`fill_color`, `fill_opacity`, `stroke_color`,
`stroke_width`, `opacity`) that paint over every glyph.

- Characters are literal: `\n` breaks a line, nothing is markup. Parts are glyphs, spaces excluded:
  `Text("Hello")[0]` is the H (`Text("Hello world")` has 10 parts). A ligature ("fi", "ffi") is one
  glyph unless `disable_ligatures=True` ("fine": 3 parts, or 4).
- **Default font: New Computer Modern** (the `LaTeX` look), not `CE`'s sans. Generic names
  (`text.py:594-600`): `"serif"` is New Computer Modern, `"sans-serif"` or `"sans"` is Noto Sans,
  `"monospace"` or `"mono"` is DejaVu Sans Mono. Shipped with `ManimGX`: New Computer Modern, New
  Computer Modern Math, Libertinus Serif, and DejaVu Sans Mono (`Typst`'s, inside the engine); Noto
  Sans (variable weight, with italic), Noto Sans faces for other scripts, Noto Sans Symbols, and Noto
  Emoji (the `manimgx_fonts` package); Noto Sans CJK (`manimgx_fonts_cjk`). **Noto Serif and EB
  Garamond are not shipped.** All four faces of New Computer Modern and Libertinus Serif exist.
- **System fonts are used only when named**, by family name, case-insensitively (`"georgia"`
  works): `m.Text("A Square", font="Georgia")`. On Windows the engine scans `%SYSTEMROOT%\Fonts`,
  `%USERPROFILE%\AppData\Local\Microsoft\Windows\Fonts` (tested: a per-user font is found),
  `...\AppData\Roaming\Microsoft\Windows\Fonts`, and Adobe's font folders
  (`rust/engine/src/typeset.rs:178-208`, `554-603`). The font list is the named family, then New
  Computer Modern (`_fonts`, `text.py:641`). Tested on this machine (a specimen of each family in
  four faces, compared glyph by glyph with New Computer Modern):

| Family as written in `font=` | Regular | Italic | Bold | Bold italic |
|---|---|---|---|---|
| Georgia, Palatino Linotype, Book Antiqua, Constantia, Cambria, Times New Roman, Bookman Old Style | yes | yes | yes | yes |
| Garamond, Bell MT | yes | yes | yes | the italic (no bold italic face) |
| Baskerville Old Face, Centaur, Century | yes | upright regular | upright regular | upright regular |
| "EB Garamond", "Noto Serif", "Palatino", "Baskerville", "Georgia Bold", any typo | New Computer Modern, silently | | | |

  **Italic and bold are never synthesized**: a family without the face sets the nearest face it
  has (upright regular for a one-face family), with no warning. A family found nowhere silently
  falls back to New Computer Modern; 0.1.1 gives no warning, so check a specimen by eye.
- **Font files in the project**: `font_paths=[dir]` takes directories, searched recursively before
  the shipped fonts, and finds a family by name (tested with a font that exists only there). A
  relative path resolves against the **process's working directory**, not the scene file, and a
  wrong path falls back silently: build it from the file,
  `FONTS = [Path(__file__).resolve().parent.parent / "assets" / "fonts"]`. EB Garamond (OFL) would
  suit Abbott if added this way; on this machine the installed candidates with all four faces are
  Palatino Linotype, Book Antiqua, Georgia, and Constantia.
- `weight` takes a name: the constants are strings (`m.BOLD == "BOLD"`), mapped to `THIN` 100,
  `ULTRALIGHT` 200, `LIGHT` 300, `SEMILIGHT` 350, `BOOK` 380, `NORMAL` 400, `MEDIUM` 500, `SEMIBOLD`
  600, `BOLD` 700, `ULTRABOLD` 800, `HEAVY` 900, `ULTRAHEAVY` 950 (`text.py:609-622`); an unknown
  name is 400; the font's nearest face is used. `slant`: `m.NORMAL`, `m.ITALIC`, `m.OBLIQUE`.
- **Size.** In every font a capital H is 0.449 units tall at `font_size=48` (61 px at 1080p), in
  proportion at other sizes (`text.py:605`, calibrated per font from its regular H; "A" measures
  0.471 with its apex). `Typst`, `Tex`, and `MathTex` set an em at `font_size/96` units (0.5 at 48),
  so their capitals are about a third of a unit (H: 0.342 in `MathTex` and `Tex`, 0.325 in `Typst`'s
  Libertinus): a formula looks about three quarters the size of a `Text` of the same `font_size`.
  `font_size` is a property; setting it scales (48 to 24 halves the height).
- Baselines are `(1 + line_spacing)` em apart (-1 means 0.3; measured 1.30 em). **No wrapping**
  (break lines yourself) and **no alignment** keyword (`Text(..., alignment=...)` is silently
  ignored; lines start at the left): use
  `m.Paragraph(*lines, alignment="left" | "center" | "right" | None, **text_options)`
  (`text.py:1052`), whose parts are lines.
- Coloring: `t2c={"Square": m.BLUE, "[0:5]": m.GOLD}` (substrings, or slices of the text as
  written, spaces counted), `gradient=(c1, c2)`, `t2g`, or `set_color_by_gradient(c1, c2)` glyph by
  glyph; `t2w` and `t2s` set the weight and slant of what they pick. **`MarkupText` does not
  exist**: use these, or `Typst` markup.

### 8.2 `Typst`, `Tex`, `MathTex`

- `m.Typst(code, *, font_size=48, typst_preamble="", font_paths=None, should_center=True,
  height=None, width=None, package_path=None, font_scale=1.0, color=None, ...)` (`text.py:182`)
  takes `Typst` markup, its text in Libertinus Serif unless set otherwise (tested). `select("name")`
  returns the glyphs of `#box[...] <name>`. Errors raise `TypstError`, which is not top level:
  `from manimgx.drawing.typesetting import TypstError` (`drawing/typesetting.py:33`). Bold and
  italic words in one line of Georgia (tested: the glyphs are Georgia's):
  `m.Typst("*Flatland*, _a romance_", typst_preamble='#set text(font: "Georgia")')`.
- `m.MathTex(*tex_strings, arg_separator=" ", substrings_to_isolate=None, tex_to_color_map=None,
  tex_environment="align*")` (`text.py:1353`) and `m.Tex(*tex_strings)` (text with `$...$` math,
  joined with no separator, centered; `text.py:1743`). `LaTeX` is converted to `Typst` by `mitex` inside
  the engine. Works: fractions, roots, sums, integrals, `pmatrix`, `bmatrix`, `array`, `cases`,
  `aligned`, accents, `\mathbb` and the other alphabets, `\text`, `\left`/`\right`, `\color`,
  `\newcommand`, `\textbf`, `\emph`. Does not: `\usepackage` and package commands (`\SI`, `\ce`),
  `\def`, `tex_template`. An unknown command raises `TypstError` naming it
  (`unknown command: \notacommand`). `{{...}}` makes a part anywhere in a string (`CE`: only at the
  start or after a space); in 0.1.1 it ends at the first `}}`, so it cannot hold braces of its own
  (`{{\frac{1}{3}}}` splits wrongly; `main` fixes this).
- `m.MathTypst(expr)`, `m.Title(*parts)` (top edge, underlined, about 100 by default),
  `m.BulletedList(*items, buff=0.5)`.

### 8.3 Size limits and cost

- `manimgx inspect` (and `render`'s report) flags a text whose whole ink box is under **20 px tall
  at 1080p** (`cli/diagnostics.py:285`, `423-427`), measured against the camera frame's height (a
  camera zoomed out shrinks the text) and, in 0.1.1, always as if the video were 1080 px tall
  whatever `-r`. Measured at the default font: text of x-height letters only ("ace", "x") is 20.4
  px at size 24 and flagged at 23.5 or less; words with an ascender or a capital ("the narrator")
  pass down to 16 (15 is flagged); a capital with a descender ("A Square") passes at 13. Keep
  captions at 28 to 36 and labels at 24 or more. It also flags overlapping texts, a text cut by the
  frame, a line within 0.03 units of a text, and a fill over a text.
- Default sizes: 48 for `Text`, `Typst`, `MathTex`, `Tex`, `BulletedList`, `DecimalNumber`, and
  `Integer`.
- Typesetting is cached on disk and in memory; making the same text again costs nothing, but a new
  string every frame (`always_redraw` of `Text`) typesets every frame. For numbers, use
  `DecimalNumber.set_value`.

## 9. Images and SVG

- `m.ImageMobject(filename_or_array, scale_to_resolution=1080, invert=False, image_mode="RGBA",
  resampling_algorithm=3, stroke_width=0, stroke_color=WHITE)` (`mobjects/images.py:99`). An
  image 1080 px tall is 8 units tall (108 px: 0.8; `scale_to_resolution=0`: 3 units). Arrays are
  uint8 `(h, w)`, `(h, w, 3)`, or `(h, w, 4)`. `resampling_algorithm=m.RESAMPLING_ALGORITHMS["nearest"]`
  for pixel art (keys `nearest`, `none`, `bilinear`, `linear`, `bicubic`, `cubic`).
  `set_opacity(a)` multiplies the pixels' alpha; `set_color(color, alpha=None)` makes a silhouette;
  `pixel_array` is read-only. An image is a mesh of two triangles: use `FadeIn`, not `Create`.
- `m.SVGMobject(file_name, should_center=True, height=2, width=None, color=None, opacity=None,
  fill_color=None, fill_opacity=None, stroke_color=None, stroke_opacity=None, stroke_width=None,
  svg_default=None, path_string_config=None, use_svg_cache=True)` (`mobjects/svg.py:100`): parts
  in file order with the file's paint. `color` and `opacity` have no effect (paint over with
  `fill_color` and friends); `<text>` is skipped with a warning; groups by id in `id_to_vgroup_dict`.

## 10. The camera in 2D

Every `Scene` has a movable camera; `MovingCameraScene` is a deprecated alias of `Scene`
(`scene.py:1724-1732`). Tested in a render: pan, zoom, following a moving mobject, and `Restore`
all behave as below.

```python
frame = self.camera.frame                     # a rectangle; its center and size are the view
frame.save_state()
self.play(frame.animate.scale(0.5).move_to(hero), run_time=2)    # zoom in 2x on the hero
self.play(self.camera.auto_zoom([house, hero], margin=1.0))       # fit them (scene.py:320)
frame.add_updater(lambda f: f.move_to(hero))  # follow the hero
self.add(frame)                               # needed: updaters run only in the scene
self.play(hero.animate.shift(4 * m.RIGHT), run_time=3)
frame.clear_updaters()                        # before animating the frame itself again
self.play(m.Restore(frame))
```

- `auto_zoom(mobjects, margin=0, animate=True)` returns an animation of the frame (`animate=False`
  fits at once) and keeps the frame's 16:9 proportions.
- Zoom is a smaller frame (`frame.scale(0.5)` shows half as much); keep its proportions (a
  non-uniform scale stretches the picture). **Strokes are in scene units**, so zooming in thickens
  them on screen; scale widths by `frame.height / 8` to keep them (`examples/fourier_pi.py:152-166`).
- **Rotating the frame does not rotate the view.** The 2D view reads only the frame's center and
  bounding box (`rendering/feed.py:430-432`), so a turned frame zooms out to the box and stretches
  the picture to the box's proportions (rendered: a 30° turn gave a 16.3 by 14.0 box, squashed
  vertically). Turn the world.
- `to_edge` and `to_corner` ignore the camera. A `Scene` has no `add_fixed_in_frame_mobjects`
  (only `ThreeDScene` does), but `self.camera.add_fixed_in_frame_mobjects(mob)` plus `self.add(mob)`
  works in 2D (`scene.py:455-467`). **Rendered: it cancels panning but not zooming.** The overlay
  is scaled by the frame's current size (`rendering/feed.py:430-433`): at a 2x zoom a caption
  pinned in a corner is drawn twice as large about the screen center and leaves the screen; when
  the frame grows, pinned mobjects shrink. Pinned mobjects are drawn over everything. Use pinning
  only for shots whose camera pans without zooming. 0.1.1 has no
  `remove_fixed_in_frame_mobjects` (`main` only); `self.remove(mob)` takes a pinned mobject out of
  the picture. For captions, insets, and the sight strip that must stay put while the camera pans
  and zooms, use this updater (rendered: a caption and the section 14 sight strip held their place
  and size through pans, a 0.6x and a 2x zoom, and a follow, and the strip kept updating):

```python
def screen_locked(scene: m.Scene, mob: m.Mobject) -> m.Mobject:
    """Keep mob where it is on the screen (laid out for the frame as it is now) as the camera
    pans and zooms. Add mob to the scene after the frame if the frame has updaters of its own."""
    frame = scene.camera.frame
    last = {"k": frame.height, "c": frame.get_center()}

    def hold(x: m.Mobject) -> None:
        k, c = frame.height, frame.get_center()
        x.scale(k / last["k"], scale_stroke=True, about_point=last["c"]).shift(c - last["c"])
        last["k"], last["c"] = k, c

    mob.add_updater(hold)
    return mob.set_z_index(100)
```

It moves the mobject's matrices only and keeps its paint, so it composes with an updater that
recolors the mobject. It is an updater, so plays in its shots run frame by frame (section 12), and
it assumes an unturned frame.

## 11. Narration, music, and captions in a 2D scene

Details are in `sound_render.md`. `self.say("The square [turns], and [walks east].",
m.Rotate(hero, -m.PI / 2), walk)` (`say(script, *animations, voice=None)`, `scene.py:1605`) speaks
the line, starts each animation at its bracketed words, and waits until both end. In 0.1.1 a stray
bracket is spoken rather than rejected, and words are split at white space. Music runs under
everything with
`music = self.add_sound(m.Sound("assets/music/theme.mp3").gain(-18).fade_in(2).loop().duck(12))`;
`add_sound` returns a clip, and `music.stop(fade=2)` stops it (`audio/sound.py:218`). Captions go
to an `.srt` beside the video; captions in the picture are `Text` or `Paragraph` mobjects that you
fade in and out (and `screen_locked`).

## 12. Performance: keeping a 4 to 8 minute scene fast

Measured on this machine, 10 s clips at 1920x1080, 30 fps, `--preset ultrafast` (300 frames),
quoting the render time `manimgx render` reports, best of three runs; runs differed by about 20%,
and by up to 2 times while other renders shared the machine. Each command adds about 10 s of
start-up. The final `medium` preset encodes about 5 times slower in simple 2D.

| Clip | Render | Frames per second |
|---|---|---|
| one dot moving by `.animate` | 1.5 s | 200 |
| 40 plain figures moving and turning in the frame by `.animate` (one play) | 4.9 s | 61 |
| 40 figures on a longer path, partly leaving the frame, by `.animate` | 3.4 s | 88 |
| the same, with one do-nothing updater somewhere in the scene | 5.9 s | 51 |
| the same motion by one `flow` updater on their group | 6.3 s | 48 |
| the same motion by one `flow` updater per figure | 6.0 s | 50 |
| the same motion by one simulated `dt` updater per figure (60 Hz clock, 2 ticks a frame) | 9.8 s | 31 |
| 40 `luminous` figures by one group updater / 40 `glowing` (3 copies) figures | 5.5 s / 12.7 s | 55 / 24 |
| a 30 s still of 40 figures (with a do-nothing updater) | 0.6 s (0.9 s) | |
| sight strip: 180 thin `Rectangle`s, `set_fill(opacity=...)` each every frame | 8.2 s | 37 |
| sight strip: 180 `Rectangle`s, assigning `fill_rgbas` each every frame | 6.0 s | 50 |
| sight strip: one `Rectangle`, 180 gradient stops through `fill_rgbas` every frame | 1.2 s (1.5 s when the colors, not opacities, change) | 250 (200) |

Section 14's `Street` (18 walkers, fog, sight strip, rain), 11 s at 960x540 and 15 fps: 20.2 s
with the helpers as first written; 9.0 s with `simulation_rate` equal to the frame rate; 5.8 s
with the walkers' state in `numpy`, explicit pivots, and the fog mixed in `numpy` (the code in section
14 now). At 1920x1080 and 30 fps (330 frames): 26.9 s first, 11.6 s now, about real time.
Profiled, the time went to `get_center()` and default-pivot `rotate()` of polygons (each computes
a bounding box from the curves) inside the walking integrator at 4 ticks a frame; the ray-cast
sight strip and the rain cost under 1%.

What costs (`docs/content/developer-guide/understanding-manimgx.md`, `tests/benchmarks/test_laws.py:1-33`):

- **`Python` per frame is the bottleneck.** A play with no updaters in the scene, made only of
  transforms (`.animate`, `Create`, `FadeIn`, `Write`, `Rotate`, `MoveAlongPath`, `Transform`,
  groups of them), is computed for all its frames at once (`_pure_tweens`, `scene.py:879`). **Any
  updater on any mobject in the scene**, a scene updater, or a procedure (`Wiggle`,
  `UpdateFromFunc`) makes every frame of that play run in `Python` (about 1.7 times slower for 40
  figures).
- **Still is free.** A wait with nothing updating is one held frame: 30 s cost what 1 s costs.
  Frames that come out identical under updaters are cheap too.
- **Shapes upload once.** Copies, moves, turns, and scales are placements of one uploaded shape (a
  matrix each). Changing points (`set_points`, `become`, `always_redraw`, Boolean operations)
  uploads a new shape. Assigning the points or colors a mobject already holds costs nothing.
- **Many mobjects.** Each leaf is one GPU record per frame; drawing time grows with leaves (a
  4-leaf glow doubles a street's render time), and `Python` time with the leaves your updaters
  touch (the same 4-leaf glow under an updater doubles it too). One updater on a group looping in
  `numpy` beats one per member; one `VMobject` with many subpaths (rain) or one `PMobject` beats
  hundreds of mobjects; one mobject with many gradient stops beats many mobjects with one color
  each (the sight strip). Never typeset per frame.
- **Measuring is not free.** `get_center()`, `width`, `height`, `get_corner()`, and a `rotate()` or
  `scale()` without `about_point` compute a bounding box from the curves. In per-frame code keep
  positions and headings in `numpy` arrays, pass `about_point=` explicitly, and assign
  `stroke_rgbas`/`fill_rgbas` rather than calling `interpolate_color` and `set_stroke` per figure.
- **Practice.** Attach updaters only for the shots that need them, then `clear_updaters()` or
  `remove`. Set `m.config.simulation_rate = 30`. Seed randomness (`np.random.default_rng(seed)`).
  Draft at `-r 640x360 --fps 15 --preset ultrafast` and run `manimgx inspect` first. Setting
  `m.config.simulation_rate = m.config.frame_rate` inside `construct` (after the CLI's `--fps`)
  makes drafts tick once per frame too, but an integrator then takes different steps in a draft
  than in the final render, so its paths differ slightly; a fixed 30 keeps them identical. Every
  render starts at frame 0 (no partial-movie cache), so keep a scene to one part of a section.

## 13. Differences from `Manim CE` that matter in 2D

| Topic | `Manim CE` | `ManimGX 0.1.1` |
|---|---|---|
| Imports | `from manim import *` brings `np`; module paths such as `manim.utils.rate_functions` | import `numpy` yourself (0.1.1 binds `m.np`, `main` does not); every name is top level except `flow` and `TypstError`; `m.rate_functions` does not exist |
| Time | float dt of 1/fps | exact rational clock; frames sample exact instants (16:9 frame unchanged) |
| `.animate` | methods applied to the target when written | applied when the animation begins; mobject arguments snapshotted when written |
| `.animate.rotate(PI)` | points move straight (the shape shrinks through the middle) | rigid turn through the whole angle |
| Two animations of one mobject in one play | the last one wins | they compose; a later-starting one takes over |
| Updaters during an animation | suspended | keep running beneath it |
| `dt` updaters | called once a frame | simulated at `simulation_rate` unless `flow` |
| Camera | `MovingCameraScene` | every `Scene`; `MovingCameraScene` deprecated; pinning cancels pans, not zooms |
| `VGroup` | VMobjects only | the same class as `Group`, any mobject |
| Getters | `get_width()`, `get_height()`, `get_color()`, `set_width(w)` | properties `width`, `height`, `color`; `get_height`, `set_width`, `set_height` **missing** |
| `rotate(a, axis, point)` | pivot positional | pivot keyword-only (`about_point=`) |
| Points and constants | writable arrays | read-only; `mob.points[...] = ...` raises |
| Color mixing | RGB | OKLab; a color's alpha is ignored |
| `Text` | `Pango`, sans default, `MarkupText` | `Typst`, New Computer Modern default, system fonts by family name only, no synthetic italic or bold, silent fallback, no `MarkupText` |
| `Tex`/`MathTex` | system `LaTeX`, `TexTemplate` | `mitex` to `Typst`; no packages, `\def`, `tex_template` |
| `DashedLine` | dashes as submobjects | one path with a dash window |
| `SVGMobject(color=...)` | recolors | no effect; use `fill_color`/`stroke_color` |
| Glow | none | none in 2D; bloom only in 3D with `Material` |
| Defaults | `Indicate`/`Flash`/`Circumscribe` YELLOW | PURE_YELLOW |
| Old signatures | `Sector(outer_radius=)`, `Rotating(radians=)` (older `CE`) | `Sector(radius=)` (TypeError otherwise), `Rotating(angle=)` (`radians=` silently ignored) |
| Unknown keywords | often TypeError | silently ignored at run time (`ty` reports them) |
| `play(subcaption=...)` | a caption | ignored; use `add_subcaption` or `say` |
| Sections, sound, voiceover | plugins, separate files | `next_section`, `add_sound`, `say` built in |

## 14. Patterns for Flatland

The helpers below form one module (call it `flatland_kit/flat.py`). Assembled verbatim and
rendered (`Street`, 14.7): it runs without errors on 0.1.1 and looks right: door gaps in the walls,
the crowd dimming with distance from the viewer, a sight strip that changes as figures cross the
view, and rain. North is screen up, as in Abbott: the rain comes from the North, and houses keep
their roofs to the North (Part I, §2). For the film's figure look use `luminous` (section 4.4) and
the brief's colors.

### 14.1 A Flatlander: polygon, eye at the front vertex, true pivot

```python
import numpy as np
import manimgx as m
from manimgx.mobject import flow

BG = m.ManimColor("#0D0C0B")             # the brief's ground; also the fog color
EYE = m.ManimColor("#FFD54A")

def flatlander(sides: int, radius: float = 0.35, color: m.ManimColor = m.WHITE,
               heading: float = 0.0) -> m.VGroup:
    """VGroup(body, eye, halo). sides >= 3: a regular polygon; 2: a Woman (a segment);
    0: a Priest (a circle). The eye marks the front, at `heading` (radians from +x)."""
    front = np.array([np.cos(heading), np.sin(heading), 0.0])
    if sides == 2:
        body = m.Line(-radius * front, radius * front, color=color, stroke_width=4)
        tip = body.get_end()
    elif sides == 0:
        body = m.Circle(radius=radius, color=color, stroke_width=3)
        tip = radius * front
    else:
        body = m.RegularPolygon(sides, radius=radius, start_angle=heading,
                                color=color, stroke_width=3)
        tip = body.get_vertices()[0]       # vertex 0 lies at start_angle
    eye = m.Dot(tip, radius=0.04, color=EYE)
    # An invisible circle on the body's center: its bounding box stays centered there at every
    # angle, so get_center(), rotate(), Rotate() and .animate.rotate() all pivot on the true
    # center (a triangle's or pentagon's bounding-box center is off it: by 0.125 for a
    # triangle of radius 0.5).
    halo = m.Circle(radius=radius + 0.06, stroke_width=0)
    return m.VGroup(body, eye, halo)

def heading_of(person: m.VGroup) -> float:
    d = person[1].get_center() - person.get_center()
    return float(np.arctan2(d[1], d[0]))

# in construct():
#   hero = flatlander(4, color=m.BLUE_B, heading=m.PI / 2).move_to([-3, -1, 0])
#   self.play(m.FadeIn(hero))
#   self.play(hero.animate.rotate(-m.PI / 2))          # turns about its own center
#   self.play(hero.animate.shift(2 * m.RIGHT), run_time=2)
```

Tested: the group's center is the halo's center, and it stays there through a turn. An isosceles
soldier is `m.Polygon(tip, base_left, base_right)` built around the origin with the same eye and
halo. Do not call `set_opacity` on a person (the halo would fill, red); use `FadeIn`, `FadeOut`,
`fade`, or `set_stroke(opacity=...)`. `Create(person)` gives the invisible halo a third of the run
time (`lag_ratio=1` over three parts); write `m.Create(person, lag_ratio=0)` or use `FadeIn`.

### 14.2 A crowd moving with one updater

```python
def crowd_of(n: int, rng: np.random.Generator) -> m.VGroup:
    sides = rng.choice([2, 3, 4, 5, 6, 0], size=n, p=[0.3, 0.3, 0.15, 0.1, 0.1, 0.05])
    crowd = m.VGroup(*(flatlander(int(k), heading=rng.uniform(0, m.TAU)) for k in sides))
    for person in crowd:
        person.move_to([rng.uniform(-6.5, 6.5), rng.uniform(-3.5, 3.5), 0])
    return crowd

def walking(crowd: m.VGroup, speed: np.ndarray, turn: np.ndarray):
    """One time-based updater for the whole crowd: each person turns, then steps forward, and
    wraps around at the frame's edges. An integrator, so not a flow. The positions and headings
    live in numpy and every turn has an explicit pivot: no bounding box is measured per tick."""
    pos = np.array([p.get_center() for p in crowd])
    head = np.array([heading_of(p) for p in crowd])

    def walk(group: m.Mobject, dt: float) -> None:          # the parameter must be named dt
        nonlocal pos, head
        turned = turn * dt
        head = head + turned
        step = (speed * dt)[:, None] * np.column_stack([np.cos(head), np.sin(head), np.zeros(len(head))])
        new = pos + step
        new[:, 0] -= np.where(np.abs(new[:, 0]) > 7.6, 15.2 * np.sign(new[:, 0]), 0.0)
        new[:, 1] -= np.where(np.abs(new[:, 1]) > 4.4, 8.8 * np.sign(new[:, 1]), 0.0)
        for person, here, a, d in zip(group.submobjects, pos, turned, new - pos):
            person.rotate(a, about_point=here).shift(d)
        pos = new
    return walk
```

Use `crowd.add_updater(walking(crowd, rng.uniform(0.3, 0.9, n), rng.normal(0, 0.25, n)))`, then
`self.add(crowd)`, with `simulation_rate` at the frame rate (a fixed 30 for the film, section 12)
so the walk ticks once per frame. While it walks, every play runs frame by frame;
`crowd.clear_updaters()` when the shot ends. The updater owns the positions: do not also move its
people by animations while it runs. To
take one person out, `crowd.remove(p)`, then `self.play(m.FadeOut(p))` (section 2.1), after
clearing or rebuilding the walk (its arrays are per person).

### 14.3 Fog: dimming with distance from a viewer

```python
def fogged(color: m.ManimColor, distance: float, near: float = 1.0, far: float = 9.0) -> m.ManimColor:
    """A color seen through Flatland's fog: itself up to `near`, the fog color from `far`
    (one figure, e.g. Lineland's point: OKLab, about 0.6 ms a call)."""
    t = float(np.clip((distance - near) / (far - near), 0.0, 1.0))
    return m.interpolate_color(color, BG, t)               # OKLab; both are ManimColor

def remember_colors(people: m.VGroup) -> None:
    for person in people:                                   # once, before any fogging
        person.true_colors = (person[0].stroke_color, person[1].fill_color)

def fog_from(viewer: m.VGroup, people: m.VGroup, near: float = 1.0, far: float = 9.0):
    """A crowd's fog in numpy: each body and eye mixed toward the fog color in RGB."""
    body = np.array([p.true_colors[0].to_rgb() for p in people])
    eye = np.array([p.true_colors[1].to_rgb() for p in people])
    bg = np.array(BG.to_rgb())

    def fog(group: m.Mobject) -> None:                      # per frame: restores a relation
        here = viewer.get_center()
        centers = np.array([p[2].get_center() for p in group.submobjects])   # the halos
        t = np.clip((np.linalg.norm(centers - here, axis=1) - near) / (far - near), 0, 1)[:, None]
        for p, b, e in zip(group.submobjects, body * (1 - t) + bg * t, eye * (1 - t) + bg * t):
            p[0].stroke_rgbas = np.array([[*b, 1.0]])
            p[1].fill_rgbas = np.array([[*e, 1.0]])
    return fog
```

`crowd.add_updater(fog_from(viewer, crowd), call_updater=True)` after the walking updater, so it
fogs the new positions. Mixing toward the background color, rather than lowering opacity, keeps
overlapping figures from showing through each other. A figure with gradient stops (a Woman) needs
one row per stop in `stroke_rgbas`.

### 14.4 The line of sight: what a Flatlander sees

One ray per column of a strip; each ray takes the color of the nearest edge it meets, fogged by the
distance. The strip is a single `Rectangle` whose fill has one gradient stop per ray (the cheapest
form measured, section 12; stops blend smoothly into each other).

```python
def chords(vm: m.VMobject) -> np.ndarray:
    """A path's curves as straight segments, shape (M, 2, 2): exact for polygons and lines,
    chords for circles. Door gaps in a wall stay open."""
    return vm.points.reshape(-1, 4, 3)[:, [0, 3], :2]

def sight(eye: np.ndarray, heading: float, segs: np.ndarray, rgb: np.ndarray, n: int = 180,
          fov: float = 2 * np.pi / 3, near: float = 0.3, far: float = 9.0) -> np.ndarray:
    """RGBA rows, from the left of the field of view to its right."""
    a = heading + np.linspace(fov / 2, -fov / 2, n)            # left edge first
    d = np.stack([np.cos(a), np.sin(a)], axis=1)[:, None, :]   # (n, 1, 2) rays
    p = segs[None, :, 0, :]                                    # (1, M, 2) segment starts
    e = (segs[:, 1, :] - segs[:, 0, :])[None]                  # (1, M, 2) segment vectors
    w = p - eye[:2]
    with np.errstate(divide="ignore", invalid="ignore"):
        den = d[..., 0] * e[..., 1] - d[..., 1] * e[..., 0]               # cross(d, e)
        t = (w[..., 0] * e[..., 1] - w[..., 1] * e[..., 0]) / den         # distance on the ray
        u = (w[..., 0] * d[..., 1] - w[..., 1] * d[..., 0]) / den         # place on the segment
        hit = (np.abs(den) > 1e-9) & (t > 1e-6) & (u >= 0) & (u <= 1)
    t = np.where(hit, t, np.inf)
    k = t.argmin(axis=1)                                       # nearest segment per ray
    dist = t[np.arange(n), k]
    fog = np.clip((dist - near) / (far - near), 0.0, 1.0)[:, None]   # nothing hit: all fog
    rows = np.ones((n, 4))
    rows[:, :3] = rgb[k] * (1 - fog) + BG.to_rgb() * fog
    return rows

def sight_strip(viewer: m.VGroup, people: m.VGroup, walls: list[m.VMobject]) -> m.VGroup:
    strip = m.Rectangle(width=12, height=0.3, stroke_width=0, fill_opacity=1)
    strip.set_sheen_direction(m.RIGHT)                         # stop 0 at the left end
    border = m.SurroundingRectangle(strip, buff=0.04, color=m.GREY_B, stroke_width=2)

    def look(s: m.Mobject) -> None:
        parts = [(chords(p[0]), p.true_colors[0]) for p in people]
        parts += [(chords(w), m.GREY_C) for w in walls]
        segs = np.concatenate([c for c, _ in parts])
        rgb = np.concatenate([np.tile(col.to_rgb(), (len(c), 1)) for c, col in parts])
        s.fill_rgbas = sight(viewer[1].get_center(), heading_of(viewer), segs, rgb)

    strip.add_updater(look, call_updater=True)
    return m.VGroup(strip, border).to_edge(m.DOWN, buff=0.3).set_z_index(10)
```

The viewer must not be among `people` (its own edges meet its eye). Add the strip after the crowd
so it reads their new positions; with a moving camera, wrap it in `screen_locked` (section 10;
rendered through pans and zooms). It reads each person's true color, not the fogged one, and fogs
by distance itself. A thick `m.Line` with `set_sheen_direction(m.RIGHT)` and `stroke_rgbas = rows`
works the same way (tested).

### 14.5 A pentagonal house with doors

```python
def house(center, radius: float = 1.3, color: m.ManimColor = m.GREY_C,
          men_door: float = 0.45, women_door: float = 0.2) -> m.VGroup:
    """Abbott's house: the two northern sides are the roof, a large Men's door in the West wall,
    a small Women's door in the East wall, a doorless floor. VGroup(floor, wall)."""
    ang = np.pi / 2 + np.arange(5) * 2 * np.pi / 5          # vertex 0 north, counterclockwise
    v = np.column_stack([radius * np.cos(ang), radius * np.sin(ang), np.zeros(5)])
    v = v + np.asarray(center, dtype=float)                 # v0 N, v1 NW, v2 SW, v3 SE, v4 NE

    def on(a: int, b: int, t: float) -> np.ndarray:
        return v[a] + t * (v[b] - v[a])

    west_top, west_bottom = on(1, 2, 0.5 - men_door / 2), on(1, 2, 0.5 + men_door / 2)
    east_bottom, east_top = on(3, 4, 0.5 - women_door / 2), on(3, 4, 0.5 + women_door / 2)
    wall = m.VMobject(stroke_color=color, stroke_width=5)
    wall.set_points_as_corners([west_top, v[1], v[0], v[4], east_top])   # over the roof
    wall.start_new_path(east_bottom)
    wall.add_points_as_corners([v[3], v[2], west_bottom])                 # around the floor
    floor = m.Polygon(*v, stroke_width=0, fill_color=color, fill_opacity=0.15)
    return m.VGroup(floor, wall)
```

Two open polylines keep mitered corners and leave the doors as gaps with butt ends (the wall is
unfilled, since a fill would close each subpath). Abbott draws inanimate lines dimmer than
people's, hence the gray (the brief's stone gray is `#8A8479`). A door can be a short `m.Line`
animated across its gap.

### 14.6 Rain falling from the North

```python
def rain(n: int = 260, speed: float = 7.0, length: float = 0.22, seed: int = 1) -> m.VMobject:
    """n straight streaks in ONE path: one mobject and one numpy step per frame."""
    rng = np.random.default_rng(seed)
    wx, wy = m.config.frame_x_radius + 0.5, m.config.frame_y_radius + 0.5
    heads = np.column_stack([rng.uniform(-wx, wx, n), rng.uniform(-wy, wy, n), np.zeros(n)])
    thirds = np.array([0.0, 1 / 3, 2 / 3, 1.0])[None, :, None]   # a straight cubic's 4 points
    tail = np.array([0.0, length, 0.0])                            # each streak trails north

    def streaks() -> np.ndarray:
        return (heads[:, None, :] + thirds * tail).reshape(-1, 3)

    drops = m.VMobject(stroke_color=m.BLUE_B, stroke_width=2, stroke_opacity=0.55)
    drops.set_points(streaks())

    @flow                                    # constant speed: exact at every frame, no ticks
    def fall(mob: m.Mobject, dt: float) -> None:
        heads[:, 1] -= speed * dt
        heads[heads[:, 1] < -wy, 1] += 2 * wy                     # back in at the north edge
        mob.set_points(streaks())

    drops.add_updater(fall)
    return drops.set_z_index(5)
```

Each streak is its own subpath because it does not start where the previous one ends. For wind,
give `tail` and the step an x component. With a panning camera, add `frame.get_center()` to the
points (and scale them by `frame.height / 8`) inside `fall`. Profiled: under 1% of a street
shot's time.

### 14.7 All together

```python
class Street(m.Scene):
    def construct(self) -> None:
        m.config.simulation_rate = m.config.frame_rate     # the walk ticks once per frame
        self.camera.background_color = BG
        rng = np.random.default_rng(7)
        houses = m.VGroup(house([-4.0, 1.7, 0]), house([3.6, 1.9, 0], radius=1.1))
        viewer = flatlander(4, color=m.BLUE_B, heading=0.0).move_to([-5.5, -1.6, 0])
        crowd = crowd_of(18, rng)
        remember_colors(crowd)
        crowd.add_updater(walking(crowd, rng.uniform(0.3, 0.9, 18), rng.normal(0, 0.25, 18)))
        crowd.add_updater(fog_from(viewer, crowd), call_updater=True)
        hud = sight_strip(viewer, crowd, [h[1] for h in houses])
        self.add(houses, crowd, viewer, hud, rain())
        self.wait(5)
        self.play(viewer.animate.rotate(m.PI / 3))
        self.play(viewer.animate.shift(2 * m.RIGHT), run_time=2)
        self.wait(3)
        for mob in self.mobjects:
            mob.clear_updaters()            # what follows can take the batch path again
```

Rendered at 960x540 and 15 fps: 11 s of film in 5.8 s; at 1920x1080 and 30 fps in 11.6 s (the
first version of these helpers, with `get_center()` in the walk and `interpolate_color` per figure
on the default 60 Hz clock, took 20.2 s and 26.9 s). `inspect` reports one layout problem, the
crowd past the frame's edges: people wrap around outside the frame, so it is expected.

### 14.8 Lineland and Pointland

Lineland: inhabitants are short thick segments on one line,
`m.Line(a, b, stroke_width=12, cap_style=m.CapStyleType.ROUND)` (`cap_style=` works as a
constructor keyword, tested); what a Linelander sees is one point, a `Dot` recolored by an updater
with `fogged(color, distance)`. Pointland: one `m.Dot` with the `luminous` or `glowing` layers of
section 4.4, or concentric translucent `Dot`s.

## 15. Items the first version could not check, now tested

1. 2D `self.camera.add_fixed_in_frame_mobjects`: rendered. It pins against panning, does **not**
   pin against zooming (pinned mobjects scale about the screen center with the frame; at 2x a
   corner caption leaves the screen), and is drawn over everything, a `z_index=100` world mobject
   included (section 10). `screen_locked` holds through both.
2. A target with updaters makes `MoveToTarget`/`Transform` chase it: confirmed (section 6.2). A
   fixed target overrides the mobject's own updaters by the play's end (section 7).
3. System fonts by name on Windows: confirmed for Georgia, Palatino Linotype, Book Antiqua,
   Garamond, Baskerville Old Face, Constantia, and others, case-insensitively, per-user fonts too;
   wrong or absent names fall back silently; missing faces are not synthesized (section 8.1).
4. Section 14 as running code: assembled verbatim and rendered; it ran and looked right. The ray
   cast, the gradient strip, and `screen_locked` work (the strip also through a moving camera). The
   walking and fog helpers were then rewritten for speed and rendered again (3.5 times faster at
   draft settings, 2.3 times at 1080p30).
5. Sizes from font metrics: a formula's capital H is 0.342 units at 48 (`MathTex`), 0.325 in
   `Typst`; x-height-only `Text` at 24 is 20.4 px (not flagged, flagged from 23.5 down), words with
   ascenders pass down to 16 (section 8.3). The nearest-face fallback: Garamond bold italic sets
   Garamond italic; one-face families stay upright regular.
