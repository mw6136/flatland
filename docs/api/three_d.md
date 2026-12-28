# `ManimGX` 3D: scenes, cameras, light

Guide for scene authors of the Flatland film, for the installed `ManimGX 0.1.1`. Every claim
cites the source. Package paths are relative to the installed package
(`venv/Lib/site-packages/manimgx/`, byte-identical to `src/manimgx/` of the v0.1.1 tag):
`scene.py:1962` is its `scene.py`, line 1962. Other paths are in the v0.1.1 checkout
(`scratchpad/mgx011`): `rust/`, `examples/`, `tests/`, `docs/`. "Tested" marks a claim checked
by rendering a scene on this machine. "Main only" marks what the main branch has and 0.1.1
lacks. Code assumes `import manimgx as m` and `import numpy as np`.

## Verified against `manimgx 0.1.1`

What was done, on Windows 11 with an Intel Core Ultra 7 165U and its integrated Intel
Graphics (`Vulkan`, driver 101.8801):

- The installed package was compared with the v0.1.1 tag (identical) and with main at
  `1fb4dd7` (41 commits later); every citation was re-read in 0.1.1 and its line updated.
- Every name, signature, and default in this guide was checked with `hasattr` and
  `inspect.signature` (`api_checks.py`).
- About 60 test scenes were rendered to PNG frames through `Scene.render(frames=...)` and
  looked at, with pixel comparisons where a claim is numeric. They are in
  `scratchpad/work/verify-3d/`: `flat.py` (2D against 3D), `depth.py`, `persp.py`, `pins.py`,
  `pins2d.py`, `trans.py`, `trans2d.py`, `trans3.py`, `sph.py`, `sec.py`, `litcal.py`,
  `style.py`, `stylevar.py`, `misc.py`, `misc2.py`, `pinimg.py`, `shade2d.py`, `trk.py`,
  `snip.py`, `r61.py`, `recipes_orig.py` (the recipes as first written); `grabm.py` renders
  and tiles frames, `cmp.py` compares them, `timeit.py` times CLI renders.
- The recipes of section 6 were rendered: 6.2 to 6.5 run unchanged; 6.1 was fixed (its
  see-through Sphere was invisible); 6.6, a Spaceland style frame, is new.
- The transparency, lighting, and style-frame scenes were also rendered on `Direct3D 12`, forced
  as section 0.1 says, and compared pixel by pixel with `Vulkan`.
- Speed was measured at 1280 × 720 and 1920 × 1080, 30 fps (section 7). Other agents' work
  kept the CPU near 90% busy during the timings.

The findings that most change how scenes are written:

1. On this machine 0.1.1 draws through `Vulkan`. On `Vulkan` a see-through mesh (any `Surface`,
   `Sphere`, `MeshMobject`, or `ImageMobject` with opacity or alpha below 1) is not drawn at
   all in a `ThreeDScene`. `Direct3D 12` draws it but renders every mesh with a `Material`
   black. Render with the default and keep meshes opaque (section 0.1).
2. A `ThreeDScene` at `phi=0` is pixel-identical to a 2D `Scene` for paths at z = 0, so a flat
   shot can cut invisibly to a shot that tilts (section 1.5).
3. `remove_fixed_in_frame_mobjects` is main only; unpin with
   `self.camera._fixed_in_frame.pop(mob, None)` (section 5).
4. `Scene.say` lengthens an animation to its bracketed words but never shortens it
   (section 1.3).

## 0. Rules to read first

### 0.1 The GPU backend

- 0.1.1 offers `wgpu` every primary API and takes the high-performance adapter
  (`rust/engine/src/render.rs:1078`, `1097`); on Windows `wgpu` then takes the GPU's `Vulkan`
  driver. Tested here: `{'backend': 'Vulkan', 'name': 'Intel(R) Graphics', 'driver_info':
  '101.8801'}` from `manimgx._engine.adapter_info()` after `_engine.start_gpu()`. The
  developer guide's "Direct3D 12 on Windows" (`docs/content/developer-guide/engine.md:109-110`)
  is main's behavior: main's commit `c217a81` switched Windows to `Direct3D 12` because Intel's
  `Vulkan` driver crashed (an access violation in `igvk64.dll`, issue #50). No crash occurred in
  this verification's renders. `WGPU_BACKEND` is ignored (tested).
- Tested on `Vulkan`: in a `ThreeDScene`, a mesh whose fill opacity is below 1, or whose texture
  has any pixel with alpha below 1, is not drawn at all, at opacity 0.99 too and at every size
  from 320 × 180 to 1920 × 1080: `Surface` and its children, `MeshMobject`, `ImageMobject`.
  Its strokes are still drawn (a translucent sphere with `stroke_width=1` shows as a
  wireframe), and it still casts a full shadow. Not affected: see-through paths (every 2D
  shape, text, `Cube`, `Polyhedron` faces), see-through `PMobject` points, pinned mobjects (a
  pinned image with alpha draws), opaque meshes, meshes with materials, and every 2D `Scene`.
- `Direct3D 12` can be forced for one render by hiding the `Vulkan` drivers from the process:
  `VK_LOADER_DRIVERS_DISABLE='*' manimgx render ...` in `Git Bash`, or
  `$env:VK_LOADER_DRIVERS_DISABLE='*'` before the command in `PowerShell`. It must be in the
  environment before `manimgx` starts; `os.environ` set in the scene file is too late (tested).
  Tested on `Direct3D 12`: see-through meshes draw and composite correctly, but every mesh with
  a `Material` renders black (a white matte sphere facing a sun of intensity 1 shows 0 where
  `Vulkan` shows 255; lit paths are identical on both). Each process also spends about 10 s more
  starting the GPU and 10 to 15 s more on its first 3D frame (shaders compiled, no cache).
- The film's rule: render 3D shots with the default (`Vulkan`). Keep meshes opaque. Build
  see-through sheets, halos, and glows from paths (fills, or wide strokes at low opacity), or
  pin them. Never give a mesh `fill_opacity` below 1 or an image with alpha in a 3D shot. A shot
  that needs an unlit see-through mesh, with no material anywhere, may be rendered on
  `Direct3D 12`.

### 0.2 Rules

1. A shot that is ever 3D is an `m.ThreeDScene` from its first frame. `three_d` is a class
   attribute that fixes the camera when the scene is made (`scene.py:526`, `533`, `1960`).
   Start it at `phi=0`, where it shows flat paths exactly as a 2D shot does (section 1.5),
   then tilt.
2. Angles are radians: `phi=60 * m.DEGREES`. Camera defaults are `phi=0`, `theta=-90°`,
   `gamma=0`, `zoom=1`, `focal_distance=20` (`scene.py:180-188`), as in `CE`.
3. A 3D view is always in perspective; there is no orthographic switch. A large focal distance
   is nearly orthographic and does not shrink the view: the examples use 120, and 1e4 and 1e6
   render correctly too (tested).
4. A 3D view sorts everything by depth, per pixel: paths, meshes, and points. Add order,
   `z_index`, and `add_foreground_mobjects` only break ties between paths lying in one plane
   (tested: a `Text` given to `add_foreground_mobjects` stays hidden behind a `Sphere`). To keep
   something on top, pin it (`add_fixed_in_frame_mobjects`) or move it nearer.
5. Pinned mobjects ignore the camera's angles, `zoom`, and center, are never lit, and draw over
   everything (tested). In 3D, zoom with `zoom`, not `camera.frame.scale()`: the pinned layout
   and stroke widths follow the frame's size (`rendering/feed.py:433`, `466`). Tested: scaling
   the frame by 0.5 doubles pinned mobjects about the screen's center, so a title in a corner
   leaves the screen.
6. A stroke keeps one width on screen (`stroke_width`/100 scene units at the frame's scale):
   it does not thin with distance and does not grow with `zoom`; it does grow when the frame is
   scaled down (tested).
7. Lights and `Material` are `ManimGX`'s physically based lighting. A mobject without a material
   ignores every light (tested: pixel-identical with and without lights); with
   `shade_in_3d=True` it gets `Manim`'s old shading from `camera.light_source`. Surfaces, cube
   faces, polyhedra, `Dot3D`, and `ThreeDAxes` default to `shade_in_3d=True`; ordinary 2D shapes
   do not (tested). Neither acts in a 2D `Scene` (shading tested: a shaded `Sphere` is a flat
   disc there; lights by `feed.py:474-485`).
8. `Surface` and its children (`Sphere`, `Torus`, `Cylinder`, `Cone`, `Line3D`, `Arrow3D`,
   `Dot3D`) are one `MeshMobject`, drawn as a smooth spline through the samples. Low
   resolutions look round, and there are no face submobjects (`len(m.Sphere().submobjects)` is
   0). `Cylinder`'s end discs and `Cone`'s base are `Circle` paths added as submobjects.
9. `VGroup` is `Group`, a plain `Mobject`, not a `VMobject` (`mobject.py:4337`, `5995`;
   tested `m.VGroup is m.Group`). `VMobject` methods such as `set_points_as_corners` do not
   exist on groups, and no class has `set_shade_in_3d`. Pass `shade_in_3d=True` or
   `material=...` to each constructor, or call `set_material` (it reaches the family).
10. Camera parts (trackers, `camera.frame`, `camera.light_source`) run their updaters only
    while they are in the scene: `self.add(self.camera.theta_tracker)` (tested).
11. Any updater in the scene (ambient rotation, `always_redraw`, and every `Polyhedron`, which
    adds one to itself, `mobjects/three_d.py:1327`) turns off the fast "pure play" path, and
    every frame is then computed in `Python` (`scene.py:899-902`).
12. Not in `ManimGX 0.1.1`: `ThreeDCamera`, `add_fixed_orientation_mobjects`,
    `set_to_default_angled_camera_orientation`, `camera.set_zoom`,
    `camera.set_focal_distance`, `remove_fixed_in_frame_mobjects` (scene and camera; main
    only), `get_height`, `set_width`, `set_height` (main only: read `.height`, use
    `scale_to_fit_width`, `stretch_to_fit_height`, `set(width=...)`), `m.Polyline` (use
    `m.VMobject().set_points_as_corners(points)`), `m.flow` (import it from
    `manimgx.mobject`), fog, emissive materials, orthographic projection. `m.np` exists.

## 1. ThreeDScene and its camera

### 1.1 The camera model

The camera (`scene.py:146-262`) is a frame rectangle plus five `ValueTracker`s and a light point.

| Setting | Lives in | Default | Meaning |
| --- | --- | --- | --- |
| `phi` | `camera.phi_tracker` | 0 | angle of the line of sight from the z axis; 0 looks straight down |
| `theta` | `camera.theta_tracker` | -90° | angle around z, counterclockwise from x; -90° sits on the -y side, x points right |
| `gamma` | `camera.gamma_tracker` | 0 | roll about the line of sight |
| `zoom` | `camera.zoom_tracker` | 1 | magnification about the frame center |
| `focal_distance` | `camera.focal_distance_tracker` | 20.0 | distance from the frame center to the eye |
| frame center | center of `camera.frame` (a `VMobject` rectangle, stroke 0) | ORIGIN | the point looked at |
| `light_source` | `camera.light_source` (a `Point`) | (-7, -9, 10) | `Manim` shading's light, a point; the sun's direction for materials when the scene has no lights |

With `r = rotation(phi, theta, gamma)` (`rendering/feed.py:327-337`, rows: screen right, screen
up, toward the viewer) and `d = r @ (p - frame_center)`, a point shows at
`x = zoom * d[0] / (1 - d[2]/f)`, `y = zoom * d[1] / (1 - d[2]/f)` in frame units
(`feed.py:434-449`). The eye is at `frame_center + f * r[2]` (`feed.py:449`). Consequences:

- The plane through the frame center facing the camera keeps scale `zoom` at every focal
  distance. Animating `focal_distance` changes the perspective without resizing the subject
  (a dolly zoom, tested in recipe 6.5); a large `focal_distance` is nearly orthographic.
- The near plane is 0.05 units in front of the eye (`feed.py:57`); what lies behind the eye is
  not drawn (`tests/integration/test_perspective.py:90-92`). Tested at `f = 20`: a square 19.98
  units toward the camera from the frame center (inside the near plane) and one 21 units
  toward it are not drawn; one 10 units toward it shows twice as large, one 20 units away half
  as large.
- A 2D `Scene` is orthographic and ignores z entirely (`feed.py:450-460`; tested).

These helpers reproduce the engine's numbers (checked against `feed.py:327-337`, `434-449`;
tested: a pinned tag placed with `to_screen` stays on a moving `Dot3D` while the camera turns;
the examples carry the same `camera_axes`, `examples/clifford_torus.py:18-31`):

```python
def camera_axes(phi: float, theta: float, gamma: float) -> np.ndarray:
    """The camera's rows: screen right, screen up, toward the viewer."""

    def turn_z(a: float) -> np.ndarray:
        return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])

    c, s = np.cos(phi), np.sin(phi)
    tilt = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
    return turn_z(gamma) @ tilt @ turn_z(-theta - np.pi / 2)


def eye(cam: m.Camera) -> np.ndarray:
    """Where the camera sees from."""
    r = camera_axes(cam.get_phi(), cam.get_theta(), cam.get_gamma())
    return cam.frame_center + cam.get_focal_distance() * r[2]


def to_screen(cam: m.Camera, point: np.ndarray) -> np.ndarray:
    """Where a 3D point shows, in the coordinates pinned mobjects are drawn in."""
    r = camera_axes(cam.get_phi(), cam.get_theta(), cam.get_gamma())
    d = r @ (np.asarray(point, dtype=float) - cam.frame_center)
    return np.array([*(cam.get_zoom() * d[:2] / (1 - d[2] / cam.get_focal_distance())), 0.0])
```

### 1.2 API

| Call | Signature and defaults | Notes |
| --- | --- | --- |
| `set_camera_orientation` | `(phi=None, theta=None, gamma=None, zoom=None, focal_distance=None, frame_center=None)` `scene.py:1962` | instant (a cut); None keeps a value; `frame_center` is a point or a mobject (its center) |
| `move_camera` | `(phi=None, theta=None, gamma=None, zoom=None, focal_distance=None, frame_center=None, added_anims=(), **TransformOptions)` `scene.py:2097` | one `play`; `run_time`, `rate_func` apply to every animation, the added ones too; each value goes from its number to the target, eased, with no angle wrapping, so a `theta` 2π larger circles once; afterwards it removes `camera.frame` from the scene if `frame_center` was given (`2161-2162`) |
| `begin_ambient_camera_rotation` | `(rate=0.02, about="theta")` `scene.py:2007` | radians per second; adds a flow updater and adds the tracker to the scene; a second call stacks a second updater |
| `stop_ambient_camera_rotation` | `(about="theta")` `scene.py:2042` | `clear_updaters()` on that tracker (yours too) and removes it from the scene; the camera stays where it turned to (tested) |
| `begin_3dillusion_camera_rotation` | `(rate=1, origin_phi=None, origin_theta=None)` `scene.py:2053` | sways theta by ±0.2 rad, phi between `origin_phi` and `origin_phi - 0.2` |
| `stop_3dillusion_camera_rotation` | `()` `scene.py:2090` | clears the theta and phi trackers' updaters |
| `add_fixed_in_frame_mobjects` | `(*mobjects)` `scene.py:2164` | adds to the scene and pins (section 5) |
| unpin (no method in 0.1.1) | `self.camera._fixed_in_frame.pop(mob, None)` | the body of main's `remove_fixed_in_frame_mobjects`; the mobject stays in the scene and joins its depths (tested) |
| `camera.get_phi/get_theta/get_gamma/get_zoom/get_focal_distance` | `()` `scene.py:382-420` | |
| `camera.set_phi/set_theta/set_gamma` | `(value)` `scene.py:422-444` | instant; there is no `set_zoom` or `set_focal_distance`: use the trackers |
| `camera.frame`, `frame_center` (settable), `frame_width`, `frame_height` | `scene.py:194`, `276-293` | |
| `m.Camera` | `(*, three_d=False, frame_width=None, phi=0, theta=-90°, gamma=0, focal_distance=20.0, zoom=1, light_source_start_point=9*DOWN + 7*LEFT + 10*OUT)` `scene.py:177` | a second camera for `m.ImageMobjectFromCamera(camera)` (`mobjects/images.py:255`): tested in 3D as a pinned picture of a second 3D camera whose `phi_tracker` animates; the picture is an opaque mesh, so it draws on `Vulkan` |

### 1.3 Animating the camera with trackers

`move_camera` is sugar for tracker animations; animate the trackers yourself to combine camera
moves with anything else (the examples do this constantly, `examples/rupert_cube.py:242-253`;
this block tested):

```python
cam = self.camera
self.play(
    cam.phi_tracker.animate.set_value(70 * m.DEGREES),
    cam.theta_tracker.animate(rate_func=m.linear).set_value(-30 * m.DEGREES),
    cam.frame.animate.move_to(2 * m.OUT),          # the point looked at
    run_time=4,
)
```

Narration. `move_camera` calls `play` itself, so it cannot go inside `self.say`; pass tracker
animations instead. `say` gives each animation the run time `max(its own run time, its
bracketed words' duration)` and starts it on the first bracketed word (`scene.py:1652-1658`):
it lengthens an animation to its words but never shortens it, so an animation longer than its
words runs past them. An `AnimationGroup` stretches its whole layout to a new run time
(`animation/timeline.py:1160-1167`). Tested with the narrator's `Kokoro` voice: the tilt starts
on "up", and the camera ends at `phi` 55°, `zoom` 0.8, frame center (0, 0, 3):

```python
from flatland.cast import voice

self.say(
    "And then I was lifted [up, out of the plane].",
    m.AnimationGroup(
        cam.phi_tracker.animate.set_value(55 * m.DEGREES),
        cam.zoom_tracker.animate.set_value(0.8),
        cam.frame.animate.move_to(3 * m.OUT),
    ),
    voice=voice("narrator"),
)
```

Continuous motion. A tracker's updaters run only while the tracker is in the scene (tested;
`examples/kaleidoscope_sphere.py:465-479`). A `dt` updater that is not a flow steps on the
60 Hz simulation clock (`mobject.py:222-238`, `config.py:44`); declare steady motions a flow:

```python
from manimgx.mobject import flow  # not exported as m.flow


@flow
def drift(t: m.ValueTracker, dt: float) -> None:
    t.increment_value(0.05 * dt)


cam.theta_tracker.add_updater(drift)
self.add(cam.theta_tracker)
# or driven by the scene's time (a per-frame updater, no dt; tested):
cam.phi_tracker.add_updater(lambda t: t.set_value(0.6 + 0.1 * np.sin(self.time)))
self.add(cam.phi_tracker)
```

Following a mobject. A scene updater runs after the mobjects' updaters at every computed
instant (`scene.py:1159-1175`). Tested: this keeps the frame exactly on the hero through a
play (at 30 fps every frame falls on a simulation tick; wrap it in `flow` to be exact at any
frame rate):

```python
self.add_updater(lambda dt: self.camera.frame.move_to(hero.get_center()))
```

An updater on `camera.frame` itself also works once `self.add(self.camera.frame)` is called
(tested). Do not combine it with `move_camera(frame_center=...)`: tested, the animation moves
the frame during the play, the updater snaps it back to the hero at the play's end, and
`move_camera` then removes the frame from the scene, so the updater stops (`scene.py:2161-2162`).
Call `self.camera.frame.clear_updaters()` first.

Gotchas:

- `.animate` reads its target when the animation starts; `move_camera(frame_center=mob)` aims
  at `mob`'s center as it is then.
- Ambient rotation and an animation of `theta` (tested): while the animation plays it sets the
  value, and it ends exactly at its target; the rotation then continues from there at its
  rate. Stop the rotation first if the camera must rest at the target.
- `exposure`, `bloom`, `tone_mapping`, and the other look settings are plain attributes of the
  camera, not mobjects. Animate one through a tracker and a scene updater; tested in a render
  (bloom 0 to 0.4 and exposure 1 to 0.25 over one second):
  `self.add_updater(lambda dt: setattr(cam, "bloom", glow.get_value()))`. The view reads them
  each frame (`feed.py:423-489`).

### 1.4 Projection: perspective only

| Want | Do |
| --- | --- |
| normal 3D | default `focal_distance=20` |
| nearly orthographic (isometric looks, "magic views") | `focal_distance=120` (`examples/sugihara_cylinder.py:157-163`, `examples/lozenge_cubes.py:161-168`); 1e4 and 1e6 also render correctly (tested) |
| flat start with weak perspective, then strong | `set_camera_orientation(phi=0, focal_distance=60)`, then `move_camera(phi=..., focal_distance=18)` (`examples/life_spacetime.py:183-208`) |
| dolly zoom | animate `focal_distance` alone; the frame-center plane keeps its size (tested) |

### 1.5 Is `phi = 0` the same picture as a 2D Scene?

For paths at the frame center's depth, yes, to the pixel. Tested at 1280 × 720: a ground
rectangle, polygons with strokes, a see-through fill, an arc, a dashed line, a line, and a
`Text`, all at z = 0, give a 2D `Scene` frame and a `ThreeDScene` frame whose largest channel
difference is 0. With `theta=-90°`, `gamma=0`, `r` is the identity, and the 3D projection rows
(`feed.py:438-446`) reduce to the 2D ones (`feed.py:453-460`) with `w = 1`; strokes use the same
pixel width in both (`feed.py:466`, `rust/engine/src/vector.rs:840`). One shot can therefore
start flat and tilt, and a 2D shot can cut to it. What differs:

| Aspect | 2D `Scene` | `ThreeDScene` at phi 0, theta -90°, gamma 0, zoom 1, frame center at z 0 |
| --- | --- | --- |
| paths with z = 0 | orthographic | identical (tested) |
| points with z ≠ 0 | z ignored (tested) | perspective, scaled by `f / (f - z)`: z = 1 shows 5% larger at f = 20, z = 10 twice as large (tested) |
| overlapping things | draw order (z_index, then add order) | depth first; draw order only between paths in one plane (tested) |
| a mesh (image, `MeshMobject`, `Surface`) and a path in one plane | draw order: a later image covers a path (tested) | the path always shows over the mesh (`feed.py:58`, tested) |
| see-through meshes and images | drawn (tested) | not drawn on `Vulkan` (section 0.1) |
| `shade_in_3d=True` mobjects | flat paint; a `Sphere` is a flat disc (tested) | `Manim` shading from the point `light_source`: a face toward +z gains +0.14 per channel at the origin and +0.17 at x = -2 (tested: 128 shows as 171 there) |
| lights, materials, bloom, occlusion | ignored (`feed.py:474-485`) | active |
| caps and joints | as styled | as styled (tested: round caps and joints on flat, vertical, and helical strokes, flat and tilted). The docstrings saying 3D miters every stroke and ends it flat (`constants.py:154-156`, `195-196`) are wrong for 0.1.1 |
| `manimgx inspect` | checks layout | storyboard and timeline, prints "layout: not checked (a 3D scene)" (tested; `docs/content/user-guide/rendering.md:86`) |

Advice: make purely flat shots `m.Scene` (keeps the layout checks and the draw-order rules for
images), and make any shot that tilts a `ThreeDScene` that starts at `phi=0` with flat content
at z = 0 and `shade_in_3d` off. Images and other meshes are the exception to the invisible cut:
in 3D a coplanar path covers them, and a see-through one vanishes. At `phi=0`, `theta` and
`gamma` both just roll the picture, so keep `theta=-90°` for north up, and tilt by raising `phi`
(the camera moves to the -y side and looks toward +y).

## 2. 3D mobjects

### 2.1 Catalog

Signatures and defaults below were checked with `inspect.signature` and by reading the
constructed objects' attributes.

| Class | Signature (defaults), source | Made of | Default look |
| --- | --- | --- | --- |
| `Surface` | `(func, u_range=(0, 1), v_range=(0, 1), resolution=32, surface_piece_config=None, checkerboard_colors=(BLUE_D, BLUE_E), should_make_jagged=False, pre_function_handle_to_anchor_scale_factor=1e-05, **style)` `mobjects/three_d.py:239` | one mesh, (u+1)(v+1) samples | checker BLUE_D/BLUE_E, fill opacity 1, face edges LIGHT_GREY width 0.5, `shade_in_3d=True` (`230-237`) |
| `Sphere` | `(center=ORIGIN, radius=1, resolution=None, u_range=(0, TAU), v_range=(0, PI), **SurfaceLook)` `:501` | Surface; u longitude, v from the south pole | as Surface; resolution None is (24, 12) |
| `Dot3D` | `(point=ORIGIN, radius=0.08, resolution=(8, 8), **SurfaceLook)` `:564` | Sphere | solid white; `color=` paints it |
| `Torus` | `(major_radius=3, minor_radius=1, u_range=(0, TAU), v_range=(0, TAU), resolution=None, **SurfaceLook)` `:1206` | Surface in the xy plane | checker; None is (24, 24) |
| `Cylinder` | `(radius=1, height=2, direction=Z_AXIS, v_range=(0, TAU), show_ends=True, resolution=(24, 24), **SurfaceLook)` `:831` | Surface + two `Circle` discs (`base_top`, `base_bottom`, shaded paths) | checker; discs in the fill color; centered at the origin |
| `Cone` | `(base_radius=1, height=1, direction=Z_AXIS, show_base=False, v_range=(0, TAU), u_min=0, **SurfaceOptions)` `:737` | Surface + `base_circle` (added with `show_base`) + two `VectorizedPoint`s (`start_point`, `end_point`) | solid BLUE_D (checker off); apex at the origin, base `height` back along `direction`; `u_min > 0` cuts the tip off |
| `Line3D` | `(start=LEFT, end=RIGHT, thickness=0.02, resolution=24, **SurfaceLook)` `:938` | thin Cylinder, resolution (2, 24) | checker unless `color=`; ends may be mobjects; `Line3D.parallel_to(line, point, length=5)`, `perpendicular_to(...)` |
| `Arrow3D` | `(start=LEFT, end=RIGHT, thickness=0.02, height=0.3, base_radius=0.08, resolution=24, **SurfaceLook)` `:1137` | Line3D + `.cone` | white |
| `Cube` | `(side_length=2, **style)` `:608` | `VGroup` of 6 `Square` paths, `shade_in_3d`, bevel joints | BLUE, fill opacity 0.75, stroke width 0 (`602-606`) |
| `Prism` | `(dimensions=None, **style)` `:651` | Cube stretched; None is (3, 2, 1) | as Cube |
| `Polyhedron` | `(vertex_coords, faces_list, faces_config=None, graph_config=None)` `:1293` | `VGroup(faces, graph)`: `faces` is a group of `Polygon`s, `graph` a `Graph` of `Dot3D` vertices with invisible edges; an updater keeps the faces on the vertices (`:1327`) | faces BLUE, fill opacity 0.5, blue outlines (the edges), `shade_in_3d`; white vertex dots |
| `Tetrahedron`, `Octahedron`, `Icosahedron`, `Dodecahedron` | `(edge_length=1, faces_config=None, graph_config=None)` `:1412`, `:1451`, `:1498`, `:1566` | Polyhedron centered at the origin | as Polyhedron |
| `ConvexHull3D` | `(*points, tolerance=1e-05, faces_config=None, graph_config=None)` `:1643` | Polyhedron of triangles | needs at least 4 points |
| `MeshMobject` | `(vertices=None, triangles=None, *, vertex_colors=None, uvs=None, texture=None, **style)` `mobject.py:6525` | raw triangles | white, fill 1, no stroke, `shade_in_3d=False` (`6519-6523`) |
| `ThreeDAxes` | `(x_range=(-6, 6, 1), y_range=(-5, 5, 1), z_range=(-4, 4, 1), x_length=None, y_length=None, z_length=None, z_axis_config=None, **AxesOptions)` `mobjects/plotting.py:2985` | Axes + z axis, shaded pieces | white with tips; `c2p(x, y, z)`; flat 2D axes when seen from above |
| `ThreeDVMobject` | deprecated (`three_d.py:96`) | `VMobject(shade_in_3d=True)` | |

`SurfaceLook` is the style keywords plus `checkerboard_colors` (and the ignored compatibility
keys); `SurfaceOptions` adds `resolution` (`three_d.py:116-143`). `material=` and `shade_in_3d=`
are style keywords of every mobject (`drawing/paint.py:1195-1199`; `material=` as a constructor
keyword tested). There is no `ParametricSurface` (the CLI hint maps it to `Surface`,
`cli/scenes.py:124`) and no `OpenGLSurface` or `SurfaceMesh`.

### 2.2 Surfaces in practice

- Drawing. The samples are joined by a C² cubic spline, periodic where the surface closes, and
  each face is refined into m × m cells, m from its curvature, at most 16 per direction
  (`feed.py:168-181`, `261-274`). Refinement depends on the shape's own size, not the zoom; at
  extreme zoom raise `resolution`. A sphere's default (24, 12) is round.
- Color gotcha (tested). The checkerboard is applied after the style (`three_d.py:263-265`), so
  `m.Sphere(fill_color=m.RED)` is still blue. Use `checkerboard_colors=False` (then `fill_color`
  counts) or call `.set_fill(...)` / `.set_color(...)` after construction. `set_color` paints the
  edge strokes too. `set_fill(color)` keeps the opacity.
- Smooth bodies: `stroke_width=0`. Edges are drawn per face, curved with the surface.
- `set_fill_by_checkerboard(*colors, opacity=None)` (`:330`); `set_fill_by_value(axes,
  colorscale=None, axis=2, colors=None)` (`:355`) blends values across the surface through a
  colormap texture, where `CE` colors whole faces.
- `Create(surface)` reveals the surface progressively (a crescent of longitudes at a quarter
  of the way, tested); `Transform` morphs one mesh into another (tested: `Sphere` into `Torus`;
  the corpus case `tests/integration/cases/sphere_to_torus_morph/scene.py`).
- Meshes are two-sided (`wgpu::PrimitiveState::default()`, no culling,
  `rust/engine/src/render.rs:1249`). A see-through sphere shows its far side through its near
  side only on `Direct3D 12`; on `Vulkan` it is not drawn (section 0.1).
- `Cone` and `Cylinder` turn with `set_direction(vector)`, which replaces the previous
  direction and turns about the origin (`three_d.py:671-697`).
- `Polyhedron` keeps its faces through its vertices by an updater: move `poly.graph[i]` and the
  faces follow (tested; `three_d.py:1327`, `1367-1376`). Hide the dots with
  `graph_config={"vertex_type": m.VectorizedPoint}` (tested). The updater makes every play of
  a scene holding a polyhedron computed frame by frame (rule 11).

### 2.3 Meshes from `numpy` (the examples' main tool)

Tested: a placeholder rebuilt each frame with new points, triangles, and per-vertex colors.

```python
mesh = m.MeshMobject(verts, tris, shade_in_3d=True, fill_color="#6fb6ff")  # opaque: section 0.1
placeholder = m.MeshMobject(np.zeros((3, 3)), np.array([[0, 1, 2]]), shade_in_3d=True)


def rebuild(mob: m.MeshMobject) -> None:
    v, t = make_mesh(tracker.get_value())
    mob.points, mob.triangles = v, t           # assign both: "a change of triangles alone is
    mob.paint = mob.paint.but(fill=rows)       # not redrawn" (examples/hopf_fibration.py:215)


placeholder.add_updater(rebuild)
```

- `vertex_colors` and per-vertex `fill` rows are (n, 4) floats from 0 to 1, with alpha 1 on
  `Vulkan`; `texture` is an (h, w, 4) `uint8` array (opaque on `Vulkan`) or a `Camera`; `uvs` (n, 2)
  with (0, 0) at the picture's top left.
- Normals are summed over the faces that share a vertex (smooth light). For flat shading, give
  every face its own vertices (`examples/rupert_cube.py:25-48`).
- `mob.paint = mob.paint.but(fill=...)` and `.but(texture=...)` are internal API, used by the
  official examples (`examples/traffic_helix.py:140`, `examples/menger_slice.py:284`).
- Same-length updates may use `mob.set_points(verts)` (`examples/sugihara_cylinder.py:131-138`).
- Recompute expensive geometry once per frame and share it between updaters through a cache
  keyed by the trackers' values (`examples/clifford_torus.py:227-235`).

## 3. 2D mobjects in 3D

### 3.1 Placing them

Every mobject has x, y, and z; `Polygon`, `Square`, `Circle`, `Text`, `NumberPlane` lie in z = 0
until moved.

| Want | Do |
| --- | --- |
| lift out of the plane | `.shift(h * m.OUT)` |
| stand up (xy plane to xz plane, facing the default camera at -y) | `.rotate(90 * m.DEGREES, axis=m.RIGHT)` (tested with a `Text`) |
| any orientation | `.apply_matrix(M, *, about_point=None, about_edge=None)` (about ORIGIN unless told, `mobject.py:2019-2020`); `.rotate(angle, axis=OUT, *, about_point=None, about_edge=None)` (pivots keyword-only, `mobject.py:1829`) |
| a polygon anywhere | `m.Polygon([x, y, z], ...)` with planar 3D vertices |
| turn in an animation | `.animate.rotate(...)` turns rigidly through space (`mobject.py:1841`; `CE` moves points straight, collapsing a half turn) |
| a dot seen from any side | `Dot3D` (a sphere) or `PMobject` points (camera-facing disks, diameter `stroke_width`/100 units; opaque and see-through points tested in 3D); a 2D `Dot` is a flat disc |
| an image in space | an opaque `ImageMobject` only (section 0.1): rotate it, or set its corners `img.points = np.array([UL, UR, DL, DR])`; swap pixels with `img.paint = img.paint.but(texture=rgba)` (`examples/menger_slice.py:140-150`, `271`, `284`) |
| a grid floor or wall | `NumberPlane(...)`, rotated like any group of lines |

### 3.2 Depth testing between 2D and 3D mobjects

Rules of the 3D compositor (`rust/engine/src/vector.rs:1-11`, `236-242`;
`rust/engine/src/vector.wgsl:1-22`; tests in `tests/integration/test_perspective.py`):

1. Paths lying in one plane (a "flat") share one depth plane, so where they overlap the one
   drawn later shows, at any camera distance (tested, tilted to phi 60°). A whole Flatland at
   z = 0 behaves like a 2D scene among itself, also when the camera tilts.
2. Paths in different planes meet by depth, even 0.001 apart: the nearer shows, whatever the
   add order (tested).
3. A path on a mesh's surface (within 1e-6 of its depth) is drawn on it (`feed.py:58`): shapes
   lying on a `Surface` floor show. A coplanar mesh never covers a path, whatever the order
   (tested). Lift the mesh 0.001 toward the camera to put it on top (tested).
4. Shapes and surfaces that cross are cut per pixel along their intersection, anti-aliased
   (tested: an opaque sphere through a plane shows a clean waterline).
5. A straight line lying in a flat joins it (draw order applies); one running parallel to a
   nearby flat lies in that flat's plane (a line just above a floor shows its whole width);
   any other line faces the camera, with depth along it. A curve that is not planar takes its
   stroke's depth pixel by pixel (`vector.rs:236-242`, `1033`; read in code, not tested).
6. Two coplanar meshes z-fight (tested): the overlap shows a jagged mix of both, mostly the one
   added later. Offset one of them by about 0.001 toward the camera.
7. `z_index` sorts the draw order (`scene.py:690-708`), so in 3D it only breaks ties of rule 1
   (tested: a square added last with `z_index=-1` lies under the others).

### 3.3 Fill opacity and transparency

- On `Vulkan` (this machine's default), see-through meshes are not drawn at all in 3D (section
  0.1). Everything below about meshes holds on `Direct3D 12` only.
- See-through paths are composited per pixel in depth order (tested: translucent cube faces,
  a translucent plane over an opaque sphere, a translucent sheet hovering over Flatland, the
  tesseract's faces); see-through points are sorted far to near (tested); see-through mesh
  fragments are kept in per-pixel lists (`rust/engine/src/blend_lists.wgsl:13-38`; render.rs
  sends see-through records there, except pinned ones, `render.rs:939-952`). The result is
  right in any add order, except where two see-through surfaces cross inside one pixel. `CE`'s
  `set_shade_in_3d(True, z_index_as_group=True)` workarounds are unnecessary.
- Pinned mobjects are drawn in their own overlay, so a pinned see-through image draws on `Vulkan`
  (tested: a screen-sized vignette and a half-transparent badge). An image with alpha in a 3D
  shot must therefore be pinned (placed with `to_screen`, section 1.1), and it then lies over
  everything: right for a vignette or a wash of light, wrong for a halo behind an object.
- When the lists overflow, the frame is drawn again with more room
  (`tests/integration/test_compositing.py:208-213`), so many stacked translucent full-screen
  layers cost memory and time.
- `set_opacity(x)` sets fill, stroke, and background stroke alike, so an unfilled shape gets a
  fill (`mobject.py:3523-3526`). Use `set_fill(opacity=...)` / `set_stroke(opacity=...)`.
- `Vulkan`-safe ways to show see-through things: a sheet is a filled path (`Rectangle`,
  `Polygon`) at low fill opacity; a glow is a copy of the shape with a wide stroke at low
  opacity under the shape (tested in 3D, `misc2.py`, `FlatlandIn3D`); a see-through solid is a
  `Cube`, `Prism`, or `Polyhedron` (paths) or a set of `Polygon` faces; a sphere whose inside
  must show is drawn opaque and cut by a see-through plane (recipe 6.1).

### 3.4 Strokes, shading, and text

- Stroke width on screen = `stroke_width * 0.01 * pixel_height / frame_height` pixels
  (`vector.rs:840` with `feed.py:466`), whatever the depth or `zoom` (tested).
- Shading of a 2D shape: none by default, so it looks as in 2D. With `shade_in_3d=True`, the
  whole path is lightened or darkened by one amount, from its plane's normal and the direction
  from its center to `camera.light_source` (`rust/engine/src/render.rs:615-628`). With a
  material, its fill is lit by the lights and its stroke keeps its color (`vector.rs:940-955`;
  tested: on a lit sheet, dim strokes such as the brief's stone gray `#8A8479` nearly vanish,
  so pick a sheet color they contrast with).
- `Text` and `MathTex` are paths in z = 0, seen in perspective. Pin titles and captions
  (section 5). For a label at a 3D point, pin it and place it with `to_screen` every frame
  (tested), or turn it to face the camera every frame (a billboard,
  `examples/lagrange_points.py:124-141`). Animate a billboard's opacity through a tracker in
  its updater, not with `FadeIn` (the updater rewrites its points).

```python
tag = m.Text("A. Square", font_size=24)
tag.add_updater(lambda t: t.move_to(to_screen(self.camera, hero.get_center()) + 0.45 * m.UP))
self.add_fixed_in_frame_mobjects(tag)
```

- A Flatlander's own view: `phi = 90°` puts the camera in the plane, where flat figures show
  edge-on as lines of their stroke width, at any distance; a figure with `stroke_width=0` (fill
  only) vanishes (tested).

## 4. Lights and materials

### 4.1 What the engine offers

The lighting is adapted from Google's `Filament` (0.1.1 says so in its docstrings,
`drawing/paint.py:1109`, `rust/engine/src/light.wgsl:1-5`; the README credit is main only):
metallic-roughness materials, sun, point, spot, ambient, and image-based light, shadow maps,
screen-space ambient occlusion, bloom, AgX tone mapping. There is no emissive term and no fog.
Each of these rendered correctly on `Vulkan` (ambient occlusion was switched on but not measured);
on `Direct3D 12` meshes with materials render black (section 0.1).

Lights are mobjects that draw nothing; add them to the scene; move, rotate, and animate them like
any mobject (`mobjects/lights.py:1-4`). A view uses its first 8 (`feed.py:108`, `372`); more are
ignored silently. Intensity 1 makes a white matte surface facing the light show white (tested:
255 with linear tone mapping, 201 with AgX; GREY shows 137).

| Light | Signature (defaults) | Its point means |
| --- | --- | --- |
| `AmbientLight` | `(color=WHITE, intensity=0.1)` `lights.py:87` | nothing; light from every side |
| `SunLight` | `(location=4*UP + 3*LEFT + 5*OUT, color=WHITE, intensity=1.0, shadows=True)` `:126` | the direction the light comes from, seen from the origin |
| `PointLight` | `(location=3*OUT, color=WHITE, intensity=1.0, radius=20.0)` `:170` | a bulb; falls off as 1/d², `intensity` is its value at 1 unit, zero past `radius` |
| `SpotLight` | `(location=4*OUT, toward=ORIGIN, color=WHITE, intensity=1.0, radius=20.0, angle=PI/6, softness=0.2, shadows=True)` `:219` | the bulb; `angle` is the cone's half opening; `softness` the faded share of it (tested: a soft-edged disc on the floor) |
| `EnvironmentLight` | `(picture=None, color=WHITE, intensity=1.0, shadows=True)` `:306` | rotate it to turn its picture; `picture` is an equirectangular Radiance `.hdr` path, None a built-in studio (tested: a metal ball reflects it); one picture per scene; a sun in the picture lights and casts shadows |

`Material(metallic=0.0, roughness=0.5, reflectance=0.5)` (`drawing/paint.py:1107-1149`), a
frozen dataclass: metallic 0 (plastic, stone, paint) to 1 (metal); roughness 0 (mirror) to 1
(matte); reflectance 0.5 is 4% (most things), 0.35 water, 1 gems. Its base color is the fill
color, a mesh's texture included. A metal under suns alone looks dark but for its highlight
(tested); give it an `EnvironmentLight` to reflect.

### 4.2 Per object

Tested, the floor's `material=` keyword included:

```python
ball = m.Sphere(radius=1.5, resolution=(48, 24), checkerboard_colors=False, stroke_width=0)
ball.set_fill(m.GREY_A).set_material(m.Material(metallic=0.0, roughness=0.35))
floor = m.Rectangle(width=14, height=9, stroke_width=0, fill_opacity=1,
                    material=m.Material(roughness=0.9)).set_fill(m.GREY_D)
self.play(ball.animate.set_material(m.Material(metallic=1, roughness=0.2)))  # materials tween
```

- `set_material(material, family=True)` (`mobject.py:3453`); `set_material(None)` returns to
  `Manim` shading (tested); `mob.material = x` sets the mobject's own paint only (`mobject.py:724`).
- Lit: meshes, and planar filled paths (their fill). Never lit: strokes, pinned mobjects
  (`tests/integration/test_light.py:583-599`), anything in a 2D `Scene`.
- A material replaces `Manim` shading: a cube's faces with a material show the lights alone
  (`test_light.py:492-509`; tested in section 6.6).

### 4.3 Per scene (camera attributes, `scene.py:219-262`)

| Attribute | Default | Effect |
| --- | --- | --- |
| `background_color` | `config.background_color` (BLACK) | settable per scene (tested) |
| `background_opacity` | 1.0 | |
| `exposure` | 1.0 | scales the light of material mobjects only (tested: 2 brightens a lit sphere, leaves an unlit one) |
| `tone_mapping` | `"linear"` | `"agx"` rolls highlights off like film instead of clipping (tested) |
| `bloom` | 0.0 | 0 to 1; 0.05 is a faint lens glow; spread from lit light only, laid over everything, pinned mobjects too (`scene.py:246-262`; tested) |
| `ambient_occlusion` | 0.0 | 1 is `Filament`'s strength; darkens the ambient and environment light of material mobjects in creases and under things (screen space); see-through mobjects neither cast nor receive it |
| `ambient_occlusion_radius` | 0.3 | units; about the size of the creases to darken |
| `light_source` | `Point` at (-7, -9, 10) | `Manim` shading's light; move with `cam.light_source.move_to(p)` |

Defaults when the scene has no lights: material mobjects get a white sun from the
`light_source` direction plus ambient 0.1 (`feed.py:355-370`). Lights never change mobjects
without a material (`test_light.py:512-529`; tested, pixel-identical).

`Manim` shading (no material, `shade_in_3d=True`): adds `0.5 * cos³` of the angle toward
`light_source` to each channel, halved when negative, so from +0.5 to -0.25
(`rust/engine/src/blend.wgsl:387-401`, `test_light.py:70-88`); per vertex on meshes, once per
path on paths. The light is a point, so the angle is taken from each vertex or path center:
the same face shades differently in different places (tested). Make the light follow the
camera with an updater on `cam.light_source` plus `self.add(cam.light_source)`
(`examples/kaleidoscope_sphere.py:469-479`).

### 4.4 Shadows, occlusion, glow, fog

- Shadows. `SunLight` and `SpotLight` cast them by default (`shadows=True`), with soft edges
  (tested). Paths and meshes cast; only material mobjects receive (tested: a lit floor receives
  a sphere's and a square's shadow; a floor without a material beside it receives none). A
  see-through mesh casts a full, dark shadow (tested on `Vulkan`, where the mesh itself is not
  drawn). At most 4 shadow maps of 2048² per view (`rust/engine/src/shadow.rs:7-9`), drawn only
  when something has a material. Pass `shadows=False` when not needed; shadows were the largest
  lighting cost measured (section 7).
- Emissive glow does not exist; paint never glows. Fakes: (a) a material lit above white (a
  strong key or a `PointLight` close to it) with `tone_mapping="agx"` and `camera.bloom` about
  0.05 (tested; bloom spreads around the bright parts); (b) a soft sprite, an `ImageMobject`
  whose alpha is a radial gradient, pinned at `to_screen(...)` as the vignette in
  `examples/clifford_torus.py:182-194` is (an unpinned one is not drawn on `Vulkan`); pinned, it
  lies over the object as a wash of light, never behind it; (c) for a halo behind an object,
  concentric see-through path copies or wide translucent strokes, which take part in the depths
  (tested).
- Fog does not exist. Fake it per object (it costs an updater; tested in a 2D `Scene`):

```python
from collections.abc import Callable

FOG = m.ManimColor("#8c949c")


def fogged(mob: m.Mobject, where: Callable[[], np.ndarray], reach: float = 5.0) -> m.Mobject:
    """Dim each leaf toward FOG by its distance from where(): in Flatland the viewer's center
    (lambda: square.get_center()), in Spaceland the eye (lambda: eye(self.camera))."""
    leaves = [(leaf, leaf.fill_color, leaf.stroke_color)
              for leaf in mob.family_members_with_points()]

    def dim(_: m.Mobject) -> None:
        here = where()
        for leaf, fill, stroke in leaves:
            k = 1 - np.exp(-np.linalg.norm(leaf.get_center() - here) / reach)
            leaf.set_fill(m.interpolate_color(fill, FOG, k), family=False)
            leaf.set_stroke(m.interpolate_color(stroke, FOG, k), family=False)

    mob.add_updater(dim)
    return mob
```

`interpolate_color` mixes in OKLab (`drawing/paint.py:692`); `CE` mixes in RGB.

A Spaceland look, all `ManimGX`-specific (the full style frame is recipe 6.6):

```python
cam = self.camera
cam.tone_mapping, cam.bloom, cam.ambient_occlusion = "agx", 0.06, 1.0
self.add(m.SunLight([-4, -3, 6], color="#FFD2A0", intensity=2.4),            # warm key, shadows
         m.SunLight([5, -1, 2], color="#A8C2FF", intensity=0.6, shadows=False),  # cool fill
         m.AmbientLight("#A8C2FF", intensity=0.15))
```

## 5. Fixed-in-frame mobjects (titles, captions, insets)

- `self.add_fixed_in_frame_mobjects(*mobs)` adds and pins (`scene.py:2164-2174`).
  `self.camera.add_fixed_in_frame_mobjects(...)` pins without adding (`scene.py:455-467`).
- Unpin on 0.1.1 (no method; `remove_fixed_in_frame_mobjects` is main only):
  `self.camera._fixed_in_frame.pop(mob, None)`, with `mob` as it was pinned. It stays in the
  scene and from the next frame lies in the scene's depths, seen in perspective (tested).
- A pinned mobject is drawn where its points are, in a frame-sized view centered on the origin,
  over everything, outside the scene's depths, unlit (`scene.py:455-467`,
  `test_compositing.py:149-169`; tested). Lay it out with `to_corner`, `to_edge`, `next_to` in
  ordinary frame coordinates; it may move and animate like any mobject.
- Its whole family is pinned, now and later: digits a `DecimalNumber` gains, what `become`,
  `always_redraw`, or a `Transform` makes in it (`scene.py:447-453`; tested with an
  `always_redraw` inset and an updating `DecimalNumber` while the camera turns). A member of a
  pinned group cannot be unpinned alone.
- Removing a pinned mobject keeps the pin. The examples' idiom pins everything once, removes
  what comes later, and fades it in when needed (`examples/rupert_cube.py:189-190`,
  `examples/traffic_helix.py:188-196`). Tested, `become` included:

```python
self.add_fixed_in_frame_mobjects(title, caption)
self.remove(caption)
...
self.play(m.FadeIn(caption))      # still pinned
caption.become(m.Text("new words", font_size=28).to_edge(m.DOWN))  # same object, still pinned
```

- `ReplacementTransform(old, new)` ends with `new` in the scene, and `new` is pinned only if you
  pinned it. Tested: an unpinned target lands in the scene's plane, in perspective. Pin the
  target first with `self.camera.add_fixed_in_frame_mobjects(new)` (tested).
- Scaling `camera.frame` by s scales pinned mobjects by 1/s about the screen's center (the
  overlay uses the frame's current size, `feed.py:433`; tested in 3D and in 2D: at s = 0.5 a
  title in a corner and a caption at the bottom edge leave the screen). Pan with
  `frame_center`, zoom with `zoom`.
- A screen-sized pinned `ImageMobject` with alpha can darken the edges under the text
  (`examples/clifford_torus.py:182-194`); pinned, it draws on `Vulkan` (tested).
- In a 2D `Scene`, `self.camera.add_fixed_in_frame_mobjects(m); self.add(m)` keeps a caption
  still while the frame pans (tested). There it keeps its draw-order place (tested: a dot added
  after it is drawn over it), so add it last. A 2D zoom (`camera.frame.animate.scale(...)`)
  moves and scales it as above, so a caption that must survive a 2D zoom is not pinned this
  way.
- Burned-in captions are pinned `Text`; `self.say` and `self.add_subcaption` also write `.srt`
  subtitles (`scene.py:1589`, `1605`).

## 6. Recipes

All recipes were rendered on 0.1.1 at 960 × 540 and their frames looked at. 6.2 to 6.5 run as
first written; 6.1 was changed (its see-through Sphere was invisible on `Vulkan`); 6.6 is new.

### 6.1 A Sphere passes down through the plane; its section grows and shrinks

The Sphere is opaque; the plane is a see-through path, so the part below shows through it, and
the section ring lies on the waterline, its near half visible. A pinned inset shows what
Flatland gets.

```python
R = 1.6  # the Sphere's radius


class SphereThroughFlatland(m.ThreeDScene):
    def construct(self) -> None:
        self.set_camera_orientation(phi=62 * m.DEGREES, theta=-70 * m.DEGREES, zoom=0.9)
        plane = m.Rectangle(width=11, height=7, stroke_width=1, stroke_color=m.GREY_B)
        plane.set_fill(m.BLUE_E, opacity=0.35)          # a see-through path: the part below shows
        height = m.ValueTracker(R + 1.2)                 # the Sphere's center above the plane
        sphere = m.Sphere(radius=R, resolution=(32, 16), checkerboard_colors=False,
                          stroke_width=0).set_fill(m.GREY_B)   # opaque: see section 3.3
        sphere.move_to(height.get_value() * m.OUT)
        sphere.add_updater(lambda s: s.move_to(height.get_value() * m.OUT))

        def radius() -> float:
            h = height.get_value()
            return float(np.sqrt(max(R * R - h * h, 0.0)))

        def section() -> m.Circle:
            r = radius()
            ring = m.Circle(radius=max(r, 1e-3), color=m.YELLOW, stroke_width=4)
            ring.set_fill(m.YELLOW, opacity=0.45 if r > 0 else 0.0)
            return ring.set_stroke(opacity=1.0 if r > 0 else 0.0)

        ring = m.always_redraw(section)                  # z = 0, on the waterline
        box = m.Square(side_length=2.2, stroke_color=m.GREY_B, stroke_width=2)
        box.to_corner(m.DR, buff=0.35)
        label = m.Text("what Flatland gets", font_size=22).next_to(box, m.UP, buff=0.12)
        inset = m.always_redraw(lambda: section().scale(0.5).move_to(box))
        self.add(plane, sphere, ring)
        self.add_fixed_in_frame_mobjects(box, label, inset)
        self.play(height.animate.set_value(-R - 1.2), run_time=10, rate_func=m.linear)
```

Spaceland variant with the Sphere's shadow (tested, `sec.py`, `LitSection`): add
`m.SunLight([-4, -3, 6], color="#FFD2A0", intensity=2.2)` and a cool fill, make the plane opaque
with `material=m.Material(roughness=0.9)`, and give the Sphere
`m.Material(roughness=0.3, reflectance=0.7)`. The opaque sheet then hides the part below, and
the ring marks the waterline.

### 6.2 The Square lifted out of the plane, the camera following, the plane seen from above

```python
class LiftedOut(m.ThreeDScene):
    def construct(self) -> None:
        self.set_camera_orientation(phi=0, theta=-90 * m.DEGREES)  # Flatland, as a 2D shot shows it
        house = m.RegularPolygon(5, radius=1.4, color=m.GREY_B, stroke_width=6)
        town = m.VGroup(
            m.RegularPolygon(6, radius=0.45, color=m.TEAL, fill_opacity=1).move_to([3.0, 1.5, 0]),
            m.Triangle(radius=0.35, color=m.RED, fill_opacity=1).move_to([-3.2, -1.4, 0]),
        )
        square = m.Square(side_length=0.7, color=m.BLUE, fill_opacity=1)  # at the origin, in the house
        self.add(house, town, square)
        self.wait()
        lift = 3.0 * m.OUT
        # same run_time and rate_func: the point looked at rides with the Square
        self.move_camera(
            phi=50 * m.DEGREES,
            zoom=0.8,
            frame_center=square.get_center() + lift,
            added_anims=[square.animate.shift(lift)],
            run_time=4,
        )
        # look straight down from the height: the whole plane, every inside open to view
        self.move_camera(phi=0, run_time=3)
        self.wait()
```

From 3 units up, the plane lies 3 units behind the focal plane and shows at `20 / 23` of its
size; `zoom` sets how much of it fits. Tested: the Square stays at the frame's center through
the lift. For later motion of the Square, keep the frame on it with the scene updater of
section 1.3.

### 6.3 A Cube made by moving a Square perpendicular to itself

```python
CORNERS = [np.array([x, y, 0.0]) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def face(*points: np.ndarray) -> m.Polygon:
    return m.Polygon(*points, fill_color=m.BLUE, fill_opacity=0.3,
                     stroke_color=m.BLUE_A, stroke_width=2, shade_in_3d=True)


class SweptCube(m.ThreeDScene):
    def construct(self) -> None:
        self.set_camera_orientation(phi=62 * m.DEGREES, theta=-55 * m.DEGREES)
        h = m.ValueTracker(0.0)  # how far the Square has moved out of its plane

        def solid() -> m.VGroup:
            top = [c + max(h.get_value(), 1e-3) * m.OUT for c in CORNERS]
            walls = [face(CORNERS[i], CORNERS[(i + 1) % 4], top[(i + 1) % 4], top[i])
                     for i in range(4)]
            return m.VGroup(*walls, face(*top))

        self.add(face(*CORNERS), m.always_redraw(solid))
        self.play(h.animate.set_value(2.0), run_time=4, rate_func=m.linear)
        self.move_camera(theta=-20 * m.DEGREES, run_time=3)
```

`shade_in_3d=True` goes to each `Polygon` because no class has `set_shade_in_3d` (rule 9). The
faces are see-through paths; the compositor orders them per pixel, on `Vulkan` too (tested).

### 6.4 A tesseract turning in four dimensions

```python
import itertools

V4 = np.array(list(itertools.product((-1.0, 1.0), repeat=4)))                  # 16 vertices
EDGES = [(i, j) for i, j in itertools.combinations(range(16), 2)
         if np.count_nonzero(V4[i] != V4[j]) == 1]                              # 32 edges
FACES = []                                                                      # 24 squares
for a, b in itertools.combinations(range(4), 2):
    rest = [k for k in range(4) if k not in (a, b)]
    for fixed in itertools.product((0, 1), repeat=2):
        ring = []
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
            bits = {a: u, b: v, rest[0]: fixed[0], rest[1]: fixed[1]}
            ring.append(sum(bits[k] << (3 - k) for k in range(4)))  # index into V4
        FACES.append(ring)


def rotation4(a: float, b: float) -> np.ndarray:
    """A double rotation: angle a in the x-w plane, angle b in the y-z plane."""
    c, s = np.cos(a), np.sin(a)
    xw = np.array([[c, 0, 0, -s], [0, 1, 0, 0], [0, 0, 1, 0], [s, 0, 0, c]])
    c, s = np.cos(b), np.sin(b)
    yz = np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]])
    return yz @ xw


def project(p4: np.ndarray, eye_w: float = 4.0, size: float = 1.4) -> np.ndarray:
    """Perspective from 4D to 3D, the eye on the w axis at w = eye_w (|w| <= 2 here)."""
    return size * p4[:, :3] * (eye_w / (eye_w - p4[:, 3]))[:, None]


class Tesseract(m.ThreeDScene):
    def construct(self) -> None:
        self.set_camera_orientation(phi=68 * m.DEGREES, theta=-50 * m.DEGREES)
        angle = m.ValueTracker(0.0)
        edges = m.VGroup(*(m.Line(m.ORIGIN, m.RIGHT, color=m.TEAL_B, stroke_width=3) for _ in EDGES))
        faces = m.VGroup(*(m.Polygon(m.ORIGIN, m.RIGHT, m.UP, stroke_width=0,
                                     fill_color=m.TEAL, fill_opacity=0.12) for _ in FACES))
        dots = m.VGroup(*(m.Dot3D(radius=0.06, color=m.YELLOW) for _ in V4))

        def follow(_: m.Mobject) -> None:
            a = angle.get_value()
            p = project(V4 @ rotation4(a, 0.6 * a).T)
            for line, (i, j) in zip(edges, EDGES, strict=True):
                line.set_points_as_corners([p[i], p[j]])
            for poly, ring in zip(faces, FACES, strict=True):
                poly.set_points_as_corners([*p[ring], p[ring[0]]])
            for dot, q in zip(dots, p, strict=True):
                dot.move_to(q)

        rig = m.Group(faces, edges, dots)
        rig.add_updater(follow)
        follow(rig)
        self.add(rig)
        self.play(angle.animate.set_value(m.TAU), run_time=16, rate_func=m.linear)
```

Central projection keeps the squares planar, so their fills are well defined. Moving `Dot3D`s
is a placement of one shared mesh (cheap); the lines and faces are reshaped each frame, and the
updater makes every frame computed in `Python`: 20 s to render the 16 s at 1080p30 (section 7).
For the 4D rotation idiom at scale, see `examples/clifford_torus.py:53-84`.

### 6.5 From top-down to oblique

```python
class TiltUp(m.ThreeDScene):
    def construct(self) -> None:
        self.set_camera_orientation(phi=0, theta=-90 * m.DEGREES, focal_distance=40)
        ground = m.Rectangle(width=13, height=7.5, stroke_width=0, fill_opacity=1).set_fill(m.GREY_E)
        figures = m.VGroup(*(m.RegularPolygon(n, radius=0.4, color=c, fill_opacity=1).move_to(p)
                             for n, c, p in ((3, m.RED, [-3, 1, 0]), (4, m.BLUE, [0, -1, 0]),
                                             (5, m.GREEN, [3, 1.5, 0]))))
        self.add(ground, figures)
        self.wait(2)
        # tilt toward the viewer, north stays up, perspective strengthens as it tilts
        self.move_camera(phi=60 * m.DEGREES, focal_distance=18, zoom=0.85, run_time=3)
        self.move_camera(theta=-50 * m.DEGREES, run_time=3)   # then swing around
        self.move_camera(focal_distance=9, run_time=3)        # dolly zoom: the center keeps its size
```

The same tilt during narration: `self.say("Look [from above].", m.AnimationGroup(...tracker
animations...))` as in section 1.3. `RegularPolygon(4, ...)` stands on a corner (a diamond);
use `m.Square` for the brief's squares.

### 6.6 A Spaceland style frame

The brief's Spaceland (a warm key light, a cool fill, soft shadows, mild bloom, a pearl Sphere,
Flatland as a lit sheet with its town drawn on it). Tested on `Vulkan` (`style.py`); on
`Direct3D 12` the pearl renders black. The sheet, cube, and fills are lit paths; the strokes stay unlit.

```python
WARM, COOL = "#FFD2A0", "#A8C2FF"
SHEET, EDGE, STONE, GOLD = "#A9A196", "#F2E8D5", "#8A8479", "#F3C969"


class StyleFrame(m.ThreeDScene):
    def construct(self) -> None:
        cam = self.camera
        cam.tone_mapping, cam.bloom, cam.ambient_occlusion = "agx", 0.06, 1.0
        cam.background_color = "#07080B"
        self.set_camera_orientation(phi=58 * m.DEGREES, theta=-62 * m.DEGREES, zoom=0.95)
        key = m.SunLight([-4, -3, 6], color=WARM, intensity=2.4)              # shadows on
        fill = m.SunLight([5, -1, 2], color=COOL, intensity=0.6, shadows=False)
        sky = m.AmbientLight(COOL, intensity=0.15)
        sheet = m.Rectangle(width=12, height=7, stroke_width=0, fill_opacity=1).set_fill(SHEET)
        sheet.set_material(m.Material(roughness=0.9))
        houses = m.VGroup(*(
            m.RegularPolygon(5, radius=0.8, stroke_color=STONE, stroke_width=3)
            .rotate(np.pi / 10).move_to(p)
            for p in ([-4.2, 1.6, 0], [-1.8, -1.9, 0], [3.6, -1.4, 0])))   # too dim on this sheet
        people = m.VGroup(
            m.Square(0.5, stroke_color=GOLD, stroke_width=4, fill_color=GOLD,
                     fill_opacity=0.25).move_to([-4.2, 1.5, 0]),
            m.Triangle(stroke_color=EDGE, stroke_width=4, fill_color=EDGE,
                       fill_opacity=0.15).scale(0.3).move_to([0.2, -2.6, 0]),
        ).set_material(m.Material(roughness=0.8))                           # their fills lit
        pearl = m.Sphere(radius=1.0, resolution=(48, 24), checkerboard_colors=False,
                         stroke_width=0)
        pearl.set_fill("#F7F2EA").set_material(m.Material(roughness=0.25, reflectance=0.7))
        pearl.move_to([1.2, 0.6, 1.7])
        cube = m.Cube(side_length=1.1, fill_opacity=1, fill_color="#C9A86A").move_to([3.4, 1.8, 0.55])
        cube.set_material(m.Material(roughness=0.6))
        title = m.Text("Spaceland", font_size=44, color=EDGE).to_corner(m.UL)
        self.add(key, fill, sky, sheet, houses, people, pearl, cube)
        self.add_fixed_in_frame_mobjects(title)
        self.wait(0.2)
```

What it shows: the pearl lit warm on one side and cool on the other with a specular highlight,
soft shadows of the pearl and the cube on the sheet, a faint bloom along the bright edges, the
title unlit. The stone-gray house strokes almost disappear on the lit sheet; darken the sheet or
brighten the lines. Ten seconds of it with the camera orbiting render in 4.5 s at 720p and 9 to
13 s at 1080p (section 7).

## 7. Performance on an integrated GPU, and known limits

Measured on 0.1.1 (Intel Core Ultra 7 165U, its Intel Graphics through `Vulkan`, Windows 11, 30
fps, `x264` `ultrafast` unless noted; other agents kept the CPU near 90% busy, so times vary by
about 30% from one render to the next). "Render" is what `manimgx render` reports; "wall"
adds the process start (import, GPU start, scene build: 5 to 7 s).

| Clip | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
| Lit Spaceland frame (6.6) moving 10 s: camera orbit and pearl sinking as pure tweens; 2 suns, 1 shadow map, occlusion, bloom, AgX | render 4.5 to 5.3 s | render 8.6 to 12.6 s (wall 14.5 to 18 s) |
| the same with `x264` `medium` (the CLI default) | | render 18.0 s |
| the same without shadows | | render 8.0 s |
| the same without shadows, occlusion, and bloom | | render 6.6 s |
| the same, the camera turned by ambient rotation (an updater) | | render 8.9 s |
| Flat polygons on a ground, tilt, swing, and dolly zoom (6.5), 11 s | render 1.9 s | render 3.1 s |
| Tesseract (6.4), 16 s, reshaped each frame by an updater | | render 20.1 s |
| Main's `orbit` benchmark (48 × 48 surface, axes, a curve drawn, a ball, ambient rotation), 10 s | 1080p30: render 4.2 s | 1080p60: render 7.0 to 7.7 s, wall 12.4 s |

Main's `benchmarks/README.md:14` (main only) gives the `orbit` benchmark 1.18 s wall at 1080p60
on an Apple M4 Pro with 0.1.0, about 10 times faster than here. At 1080p30 a lit Spaceland part
of 8 minutes as busy as the style frame takes about 7 to 10 minutes with `ultrafast` and about
14 with `medium`; flat Flatland-in-3D shots take about a third of their length.

Facts from the source:

- The backend: section 0.1. The GPU must blend float32 targets and support
  Depth32FloatStencil8 (`rust/engine/src/render.rs:49`, `1071`, `1122`).
- Paths are flattened on the GPU every frame at their size on screen (up to 256 segments per
  curve) (`docs/content/developer-guide/engine.md:124-141`); cost grows with curves and screen
  area, and text is many curves. Paths that overflow the 4096-wide atlases are composited in
  several groups (`vector.rs:9-11`, `16-17`).
- In 3D, pixels where depths cross take a second compositing pass (`vector.wgsl:1606-1611`);
  see-through meshes (`Direct3D 12` only) fill per-pixel lists that grow on overflow
  (`render.rs:2526`).
- Meshes are rasterized with 4 samples per pixel (`rendering/film.py:281` uses the default of
  `rust/engine/src/python.rs:80`).
- A surface face is refined up to 16 × 16 cells (`feed.py:181`): resolution beyond what the
  silhouette needs is wasted triangles.
- Shadow maps (up to 4 of 2048²), ambient occlusion, and bloom are extra passes, active only with
  materials and nonzero settings; shadows cost the most of the three (table above).
- Updaters switch off pure plays (`scene.py:899-902`); `dt` updaters that are not flows step at
  `config.simulation_rate` = 60 per second even at 24 fps (`config.py:44`). With few mobjects
  the difference is small (the orbit by updater rendered as fast as the tween); it grows with
  the number of mobjects an updater touches.
- Free or nearly free: a still picture held for any time (encoded once,
  `tests/benchmarks/test_laws.py:26-27`); congruent shapes moved, turned, or scaled (one upload,
  then placements, `test_laws.py:24-25`); restating unchanged points or colors
  (`test_laws.py:30-31`).
- Residency: a shape stays on the GPU 120 frames after its last use, and 768 MB of live data
  forces eviction (`feed.py:53-56`); an integrated GPU's memory is system memory.

Advice:

- Draft with `manimgx render shot.py Shot -r 960x540 --fps 15 --preset ultrafast`; check single
  frames with `manimgx inspect shot.py Shot -t 3,10,end` (no encoding; works for 3D, without
  layout checks).
- One scene per shot or short sequence, each rendered in its own process; join the MP4s later.
- Prefer `move_camera` and `.animate` on trackers (pure tweens) to updaters; use ambient rotation
  only where it shows.
- Keep Flatland-in-3D shots free of materials, shadows, occlusion, and bloom; save them for
  Spaceland. Set `shadows=False` on lights that need none.
- Crowds and rain: reuse congruent shapes and move them; `PMobject` clouds are cheap
  (`blend_lists.wgsl:32-38`). Rebuilding shapes every frame (`always_redraw`, `set_points`)
  uploads them again.
- `stroke_width=0` on large surfaces; avoid dozens of stacked translucent full-screen layers.

Limits: see-through meshes not drawn in 3D on `Vulkan`, lit meshes black on `Direct3D 12`; 8
lights; 4 shadow maps; one environment picture; perspective only; near plane 0.05 units from
the eye; strokes of constant pixel width; no fog, no emissive light, no camera-facing mobjects
(write a billboard); coplanar mesh-versus-path ties go to the path; coplanar meshes z-fight; 3D
layout checks skipped in `inspect`; a camera picture (`ImageMobjectFromCamera`) also switches off
pure plays (`scene.py:900-901`).

## 8. Differences from `Manim CE` that matter in 3D

See also `docs/content/user-guide/coming-from-manim-ce.md`.

1. Per-pixel depth sorting of everything; `CE` draws in add order, sorting only `shade_in_3d`
   mobjects. `CE` scenes that relied on add order to keep a 2D label in front of a 3D body now see
   it hidden when it is behind (tested); pin it.
2. `Surface` is one `MeshMobject`, drawn smooth; `CE`'s is a `VGroup` of flat faces.
   `surface_piece_config`, `should_make_jagged`, and `pre_function_handle_to_anchor_scale_factor`
   are accepted and ignored (`three_d.py:116-127`).
3. Lights, `Material`, exposure, tone mapping, bloom, and ambient occlusion exist only in `ManimGX`.
   Without them the look is `CE`'s shading.
4. No `ThreeDCamera` (use `m.Camera(three_d=True)`), no `set_zoom` / `set_focal_distance`, no
   `add_fixed_orientation_mobjects`, no `set_to_default_angled_camera_orientation`, no
   `exponential_projection` or `should_apply_shading`, and in 0.1.1 no
   `remove_fixed_in_frame_mobjects`. `self.renderer` is deprecated: use `self.camera`
   (`scene.py:574`).
5. `.animate.rotate(...)` turns rigidly ("the mobject turns rigidly through the whole angle",
   `mobject.py:1841`); `CE` moves points in straight lines. `rotate`'s `about_point` and
   `about_edge` are keyword-only.
6. `VGroup` is `Group`, not a `VMobject`: no `set_points_as_corners` and the like on groups, and
   `set_shade_in_3d` on nothing.
7. `MovingCameraScene` is `Scene`: every scene has `camera.frame`; in 3D its center is the orbit
   center.
8. Colors interpolate in OKLab. `set_fill_by_value` blends per point. `Polyhedron.get_edges`
   lists each edge once (`CE` twice, `three_d.py:1330`). `ConvexHull3D` order is deterministic.
9. Strokes have a constant pixel width set by the frame's height; the `zoom` tracker does not
   thicken them, scaling `camera.frame` does, and depth never thins them (tested).
10. Frames sample exact times; `.animate` reads its target when it starts; updaters run during
    animations of their mobject (`coming-from-manim-ce.md`, "Time and animations").
11. `stop_ambient_camera_rotation` clears every updater of the tracker.
12. Caps and joints are drawn in 3D as styled (tested), whatever the 0.1.1 docstrings say.

## 9. Idioms of the 3D examples

The examples are identical in 0.1.1 and main.

| Idiom | Where |
| --- | --- |
| Start flat from straight above, then `move_camera` up with `added_anims` that lift the content | `examples/traffic_helix.py:175-198`, `examples/life_spacetime.py:183-208` |
| Nearly orthographic "magic view" at `focal_distance=120`, `zoom` to fit | `examples/sugihara_cylinder.py:156-163`, `examples/lozenge_cubes.py:158-178` |
| Camera tracker animations mixed into ordinary `play` calls | `examples/rupert_cube.py:242-253`, `examples/sphere_packing.py:384-425` |
| `move_camera(..., frame_center=..., added_anims=[...])` for a move plus content change | `examples/rupert_cube.py:218-226`, `examples/clifford_torus.py:388-393` |
| Pin all HUD text once, `remove` the later parts, `FadeIn` them later | `examples/rupert_cube.py:189-190`, `examples/menger_slice.py:211-212` |
| `counter.become(new_text)` to change pinned text in place | `examples/menger_slice.py:253` |
| Placeholder `MeshMobject` rebuilt each frame from `numpy`; points and triangles together | `examples/hopf_fibration.py:213-216`, `examples/kaleidoscope_sphere.py:340-356` |
| Per-vertex colors through `mob.paint = mob.paint.but(fill=rows)` | `examples/traffic_helix.py:135-140` |
| One cached computation per frame shared by several meshes | `examples/clifford_torus.py:196-273` |
| A simulation clock: an empty `m.Mobject()` with a `dt` updater | `examples/traffic_helix.py:125-129` |
| Custom camera turning (`theta_tracker` updater) and a light that follows the camera | `examples/kaleidoscope_sphere.py:465-479` |
| `ImageMobject` placed by its corners and re-textured each frame | `examples/menger_slice.py:270-286` |
| Screen-space projection of 3D points for pinned labels | `examples/harmonic_drive.py:284-289` |
| Billboard labels that face the camera | `examples/lagrange_points.py:124-141` |
| Two-sided coloring from the eye position | `examples/clifford_torus.py:244-247` |
| Flat-shaded box mesh, a face's own vertices | `examples/rupert_cube.py:25-48` |
| Removed pieces shrinking to their centers through an updater on a tracker | `examples/menger_slice.py:222-260` |
| A pinned vignette image (draws on `Vulkan` because it is pinned) | `examples/clifford_torus.py:182-194` |

None of the examples uses lights or materials; their look is `Manim` shading with
`shade_in_3d=True` and a moved `camera.light_source` (`examples/kuramoto_fireflies.py:94`,
`examples/miura_ori.py:134`). `examples/surface_plots.py:49` gives its `Surface`
`fill_opacity=0.95`; by the test of section 0.1 such a surface shows only its edges on `Vulkan`
here (the example itself was not rendered).
