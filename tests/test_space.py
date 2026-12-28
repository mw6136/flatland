"""Tests for `flatland.space` (bible § 6.2, § 11.1, § 11.10; Appendix C ruling 6).

Run `python tests/test_space.py`: it builds the rig, the sheet, the pearl, the Cubes, the higher
figures, and the parade, renders short 3D scenes with `Scene().render()` (no output path; a small
frame sink where a pixel matters, as for the seamless entry), checks geometry, materials, and
timings with asserts, and prints a summary.
"""

from __future__ import annotations

import itertools
import sys
import traceback
from collections.abc import Callable, Sequence

import numpy as np

import manimgx as m
from flatland import space as sp
from flatland import style as st

m.config.frame_rate = 30
m.config.simulation_rate = 30

RESULTS: list[tuple[str, bool, str]] = []


def test(fn: Callable[[], None]) -> Callable[[], None]:
    """Run a test function now and record whether its asserts held."""
    try:
        fn()
        RESULTS.append((fn.__name__, True, ""))
    except Exception:  # noqa: BLE001 - a test harness reports every failure
        RESULTS.append((fn.__name__, False, traceback.format_exc()))
    return fn


def close(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(float(a) - float(b)) <= tol


def top_view(scene: m.ThreeDScene) -> None:
    """Every 3D shot begins at phi 0, theta −90°, focal distance 60, zoom 1 (bible § 6.2)."""
    scene.set_camera_orientation(phi=0, theta=-90 * m.DEGREES, focal_distance=60, zoom=1)


@test
def rig_lights() -> None:
    st.set_shot(st.ROOM)
    store: dict[str, object] = {}

    class Lit(m.ThreeDScene):
        def construct(self) -> None:
            store["rig"] = sp.rig(self)
            store["lights"] = [x for x in self.mobjects if isinstance(x, m.Light)]
            store["cam"] = (self.camera.tone_mapping, self.camera.bloom,
                            self.camera.ambient_occlusion)
            self.wait(0.1)

    Lit().render()
    rig = store["rig"]
    assert isinstance(rig, sp.Rig) and len(store["lights"]) == 3
    key, fill, amb = rig.key, rig.fill, rig.ambient
    assert np.allclose(key.get_center(), [-4, -3, 5]) and close(key.intensity, 2.2) and key.shadows
    assert np.allclose(fill.get_center(), [5, 2, 3]) and close(fill.intensity, 0.5)
    assert not fill.shadows, "one shadow-casting light only (bible § 13.2)"
    assert close(amb.intensity, 0.15)
    assert key.light_color.to_hex().upper() == m.ManimColor(st.SPACE["key"]).to_hex().upper()
    assert fill.light_color.to_hex().upper() == m.ManimColor(st.SPACE["fill"]).to_hex().upper()
    assert store["cam"] == ("agx", 0.05, 0.0), store["cam"]
    rig.shadows(False)
    assert not key.shadows
    rig.shadows(True)
    assert key.shadows


@test
def sheet_layers() -> None:
    st.set_shot(st.ROOM)
    sheet = sp.Sheet(center=np.array([2.0, 1.0, 0.0]))
    assert sheet.submobjects == [sheet.lit, sheet.cover, sheet.drawing]
    assert np.allclose(sheet.lit.get_center(), [2, 1, 0]) and close(sheet.lit.width, 60.0)
    assert close(sheet.lit.height, 34.0)
    assert sheet.lit.material is not None and close(sheet.lit.material.roughness, 0.7)
    assert sheet.cover.material is None, "the cover is unlit"
    ground = m.ManimColor(st.GROUND).to_hex().upper()
    assert sheet.lit.fill_color.to_hex().upper() == ground
    assert sheet.cover.fill_color.to_hex().upper() == ground
    assert close(sheet.cover.fill_opacity, 1.0) and close(sheet.lit.fill_opacity, 1.0)
    assert sheet.lit.z_index < sheet.cover.z_index < st.Z.INANIMATE
    reveal = sheet.reveal()
    assert close(reveal.run_time, 3.0) and close(sheet.conceal().run_time, 2.0)


@test
def seamless_entry() -> None:
    """At phi 0 the covered sheet with its drawing is the 2D shot to the pixel (bible § 6.2)."""
    st.set_shot(st.ROOM)
    size = (480, 270)
    frames: dict[str, np.ndarray] = {}

    def drawing() -> m.VGroup:
        house = m.RegularPolygon(5, radius=2.0, start_angle=np.pi / 2)
        house.set_stroke(st.STONE, width=st.shot().sw(2.0)).move_to([-2.5, 0.8, 0])
        person = m.Square(0.707).set_stroke(st.EDGE, width=st.shot().sw(3.0))
        person.set_fill(st.EDGE, opacity=0.05).move_to([2.0, -1.0, 0])
        return m.VGroup(house, person)

    class Flat(m.Scene):
        def construct(self) -> None:
            self.camera.background_color = st.GROUND
            self.add(drawing())
            self.wait(0.1)

    class Entry(m.ThreeDScene):
        def construct(self) -> None:
            self.camera.background_color = st.SPACE_VOID
            top_view(self)
            sp.rig(self)
            sheet = sp.Sheet()
            sheet.drawing.add(drawing())
            self.add(sheet)
            self.wait(0.1)

    def grab(cls: type[m.Scene], key: str) -> None:
        def sink(frame: object) -> None:
            if key not in frames:
                px = np.frombuffer(frame.pixels(), np.uint8)  # type: ignore[attr-defined]
                frames[key] = px.reshape(size[1], size[0], 4)[:, :, :3].astype(int)
        cls().render(frames=sink)

    m.config.pixel_width, m.config.pixel_height = size
    try:
        grab(Flat, "2d")
        grab(Entry, "3d")
    finally:
        m.config.pixel_width, m.config.pixel_height = 1920, 1080
    diff = np.abs(frames["2d"] - frames["3d"]).max()
    assert diff <= 1, f"the entry differs from the 2D shot by {diff} levels"
    assert tuple(frames["3d"][5, 5]) == (13, 12, 11), frames["3d"][5, 5]


@test
def pearl_material() -> None:
    ball = sp.pearl(np.array([1.0, 2.0, 3.0]))
    assert isinstance(ball, m.Sphere) and np.allclose(ball.get_center(), [1, 2, 3], atol=1e-6)
    assert close(ball.width, 2 * 0.591, 1e-3)
    mat = ball.material
    assert close(mat.metallic, 0.0) and close(mat.roughness, 0.30) and close(mat.reflectance, 0.70)
    assert ball.fill_color.to_hex().upper() == m.ManimColor(st.SPACE["pearl"]).to_hex().upper()
    assert not sp.translucent_meshes([ball]), "the pearl is opaque"
    assert ball.grid == (48, 24), ball.grid


@test
def cards_and_stack() -> None:
    st.set_shot(st.ROOM)
    cube = sp.card_cube()
    assert isinstance(cube, sp.CardCube) and len(cube.cards) == 12
    tops = []
    for i, card in enumerate(cube.cards):
        lo, hi = card.get_zenith()[2], card.get_nadir()[2]
        assert close(abs(lo - hi), 1 / 12, 1e-6), "cards 1/12 u thick"
        tops.append(max(lo, hi))
        assert close(card.width, 1.0, 1e-6)
        assert close(card.submobjects[0].material.roughness, 0.85)
    assert close(min(c.get_center()[2] for c in cube.cards), 1 / 24, 1e-6), "resting on z = 0"
    assert np.allclose(np.diff(tops), 1 / 12), "laid one on another, not Northward (§ 19)"
    store: dict[str, object] = {}

    class Stack(m.ThreeDScene):
        def construct(self) -> None:
            top_view(self)
            sp.rig(self)
            home = [c.get_center().copy() for c in cube.cards]
            anim = sp.stack(cube)
            store["lifted"] = [c.get_center()[2] - h[2] for c, h in zip(cube.cards, home,
                                                                        strict=True)]
            store["in_before"] = any(c in self.mobjects for c in cube.cards)
            self.play(anim)
            store["home"] = all(np.allclose(c.get_center(), h, atol=1e-6)
                                for c, h in zip(cube.cards, home, strict=True))

    film = Stack().render()
    assert np.allclose(store["lifted"], 0.6), "each card starts 0.6 u above its place"
    assert not store["in_before"], "the cards join the scene as they fall"
    assert store["home"], "every card lands on its place"
    assert abs(film.frame_count / 30 - 6.0) < 0.05, film.frame_count
    quick = sp.card_cube(cards=12)
    assert sp.stack(quick, run_time=3.0).run_time <= 3.0 + 1e-9


@test
def swept_cube_heights() -> None:
    st.set_shot(st.ROOM)
    cube, height = sp.swept_cube(1.0, center=np.array([1.0, 0.0, 0.0]))
    assert isinstance(cube, sp.SweptCube) and len(cube.submobjects) == 8
    height.set_value(0.6)
    cube.update()
    lid = cube.submobjects[7]
    assert np.allclose(np.asarray(lid.points)[:, 2], 0.6), "the Square has risen 0.6"
    for wall in cube.submobjects[1:5]:
        z = np.asarray(wall.points)[:, 2]
        assert close(z.min(), 0.0) and close(z.max(), 0.6)
    xs = np.asarray(lid.points)[:, 0]
    assert close(xs.min(), 0.5) and close(xs.max(), 1.5)
    floor = cube.submobjects[0]
    assert np.allclose(np.asarray(floor.points)[:, 2], 0.0), "where he began"
    assert not sp.translucent_meshes([cube]), "translucency from paths only"
    # the Square himself riding on top in place of the drawn lid
    rider = m.Square(0.707).set_stroke(st.EDGE, width=st.shot().sw(3.0))
    try:
        from flatland import figures as fg

        rider = fg.character("square", heading=np.pi / 2)
    except Exception:  # noqa: BLE001 - figures may be missing; a plain square stands in
        pass
    ridden, up = sp.swept_cube(0.707, center=np.array([-1.0, 2.0, 0.0]), figure=rider)
    assert len(ridden.submobjects) == 9 and ridden.submobjects[8] is rider
    up.set_value(0.5)
    ridden.update()
    middle = rider.centroid() if hasattr(rider, "centroid") else rider.get_center()
    assert np.allclose(middle, [-1.0, 2.0, 0.5], atol=1e-6), middle
    assert close(ridden.submobjects[7].stroke_opacity, 0.0), "the drawn lid gives way"


@test
def swept_cube_moves_whole() -> None:
    """s19.022a: "the two cubes glide past each other ... and change places": the swept Cube
    moves whole, its walls and lid rebuilt from where its floor is now (from the corners it was
    built on, they snapped back when the move ended, leaving the floor at the new place)."""
    st.set_shot(9.0)
    store: dict[str, object] = {}

    class Change(m.ThreeDScene):
        def construct(self) -> None:
            top_view(self)
            sp.rig(self, shadows=False)
            swept, h = sp.swept_cube(0.707, center=np.array([1.0, 14.8, 40.0]))
            self.add(swept)
            self.play(h.animate(run_time=0.3).set_value(0.707))
            cards = sp.card_cube(0.707, cards=12, center=np.array([2.4, 13.6, 40.354]))
            self.add(cards)
            a, b = swept.get_center().copy(), cards.get_center().copy()
            self.play(swept.animate(path_arc=np.pi / 2, run_time=0.6).move_to(b),
                      cards.animate(path_arc=np.pi / 2, run_time=0.6).move_to(a))
            self.wait(0.1)
            store["target"] = b
            store["parts"] = [np.asarray(x.get_center()).copy()
                              for x in (swept.floor, swept.lid, *swept.walls)]
            store["lid_z"] = float(np.asarray(swept.lid.points)[:, 2].mean()
                                   - np.asarray(swept.floor.points)[:, 2].mean())

    Change().render()
    target = store["target"]
    for part in store["parts"]:
        assert np.allclose(part[:2], target[:2], atol=0.36), (part, target)
    assert np.allclose(store["parts"][1][:2], target[:2], atol=1e-6), "the lid over the new place"
    assert close(store["lid_z"], 0.707, 1e-6), "the lid 0.707 over the floor"
    st.set_shot(st.ROOM)


@test
def tesseract_projection() -> None:
    st.set_shot(st.ROOM)
    fig, angle = sp.tesseract(2.0, eye_w=4.0)
    assert isinstance(fig, sp.HyperCube) and fig.dimensions == 4
    assert fig.dim == 3, "ManimGX's own dim (the points' dimension) is left alone"
    assert np.allclose(fig.get_center(), 0.0, atol=1e-9), "get_center works on a tesseract"
    p = fig.project(0.0)
    assert p.shape == (16, 3)
    # at angle 0 the cube at w = +1 is magnified 4/3, the one at w = −1 shrunk 4/5
    r = np.sort(np.abs(p).max(axis=1))
    assert close(r[0], 0.8, 1e-9) and close(r[-1], 4 / 3, 1e-9), r
    assert len(fig.edges.get_subpaths()) == 32, "32 edges"
    assert close(fig.edges.stroke_width, st.shot().sw(2.0)), "2 px lines (bible § 6.2)"
    assert fig.edges.stroke_color.to_hex().upper() == \
        m.ManimColor(st.SPACE["tesseract"]).to_hex().upper()
    assert fig.edges.material is None, "unlit"
    # 0 to 2π loops: the y-z half turn maps the tesseract onto itself
    a, b = fig.project(0.0), fig.project(2 * np.pi)
    assert np.allclose(np.sort(a, axis=0), np.sort(b, axis=0), atol=1e-9)
    angle.set_value(0.7)
    fig.update()
    after = np.asarray(fig.corners.points)
    assert np.allclose(after, fig.project(0.7)), "the updater follows the tracker"
    penteract, _ = sp.hypercube(5)
    assert penteract.dimensions == 5 and len(penteract.corners.points) == 32
    assert len(penteract.edges.get_subpaths()) == 80, "a 5-cube has 80 edges"
    cube3, _ = sp.hypercube(3, 2.0)
    q = cube3.project(0.9)
    edges3 = sp._cube_edges(sp._cube_vertices(3))
    lengths = np.linalg.norm(q[edges3[:, 0]] - q[edges3[:, 1]], axis=1)
    assert np.allclose(lengths, 2.0), "a 3-cube only turns: its edges keep their length"
    for bad in (0, 9):
        try:
            sp.hypercube(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad} dimensions is not a hypercube the film draws")

    class Flat(m.Scene):
        """§ 20's Extra-Solids are flat projections in a 2D scene."""

        def construct(self) -> None:
            four, a4 = sp.hypercube(4, 1.0, center=np.array([-1.5, 0.0, 0.0]))
            five, a5 = sp.hypercube(5, 1.0, center=np.array([1.5, 0.0, 0.0]))
            self.add(four, five)
            self.play(a4.animate.set_value(1.0), a5.animate.set_value(1.0), run_time=1.0)

    film = Flat().render()
    assert abs(film.frame_count / 30 - 1.0) < 0.05


@test
def parade_of_solids() -> None:
    ring = sp.solids(center=np.array([0.0, 0.0, 0.0]), radius=3.0)
    assert isinstance(ring, sp.Solids) and len(ring.submobjects) == 7
    assert ring.names == ["cylinder", "cone", "square pyramid", "triangular prism", "cube",
                          "dodecahedron", "sphere"]
    for name, solid in zip(ring.names, ring.submobjects, strict=True):
        leaves = solid.family_members_with_points()
        bottom = min(np.asarray(leaf.points)[:, 2].min() for leaf in leaves)
        assert close(bottom, 0.0, 1e-6), f"the {name} rests on the plane"
        c = solid.get_center()
        assert close(np.hypot(c[0], c[1]), 3.0, 1e-6), f"the {name} is on the ring"
        assert all(leaf.material is not None and close(leaf.material.roughness, 0.5)
                   for leaf in leaves), name
        assert 0.8 < max(solid.width, solid.height) < 1.4, (name, solid.width)
    assert not sp.translucent_meshes([ring]), "the parade is opaque"
    assert ring["cube"] is ring.submobjects[4]
    north = ring["cylinder"].get_center()
    assert north[1] > 2.9, "the cylinder leads at the north"
    # the dodecahedron: 12 pentagons
    dodeca = ring["dodecahedron"]
    assert len(dodeca.submobjects) == 12
    assert ring.parade(4.0).run_time == 4.0


@test
def sphere_through_the_plane() -> None:
    st.set_shot(st.ROOM)
    group, h = sp.sphere_through(np.array([1.0, 1.0, 0.0]), h=0.5)
    ball, cut = group.submobjects
    assert np.allclose(ball.get_center(), [1, 1, 0.5], atol=1e-6)
    h.set_value(0.3)
    group.update()
    assert np.allclose(ball.get_center(), [1, 1, 0.3], atol=1e-6)
    leaves = [x for x in cut.family_members_with_points() if close(x.stroke_width,
                                                                   st.shot().sw(3.0), 1e-3)]
    assert leaves, "the section's edge"
    pts = np.asarray(leaves[0].points)
    r = (pts[:, 0].max() - pts[:, 0].min()) / 2
    assert close(r, np.sqrt(0.591**2 - 0.09), 2e-3), r
    assert np.allclose(pts[:, 2], 0.0, atol=1e-9), "the section lies in the plane"


@test
def translucent_meshes_are_refused() -> None:
    st.set_shot(st.ROOM)
    ghost = m.Sphere(radius=0.5, checkerboard_colors=False).set_fill(m.WHITE, opacity=0.6)
    solid = sp.pearl()
    assert sp.translucent_meshes([m.Group(ghost, solid)]) == [ghost]
    sheet = sp.Sheet()
    sheet.cover.set_fill(opacity=0.3)
    assert not sp.translucent_meshes([sheet]), "a see-through path is allowed"
    raised: dict[str, bool] = {}

    class Ghost(m.ThreeDScene):
        def construct(self) -> None:
            self.add(solid)
            sp.check_opaque(self)
            self.add(ghost)
            try:
                sp.check_opaque(self)
            except sp.TranslucentMeshError:
                raised["check"] = True
            self.remove(ghost)
            badge = m.ImageMobject(np.full((8, 8, 4), 128, np.uint8))
            self.add_fixed_in_frame_mobjects(badge)
            sp.check_opaque(self)  # pinned images with alpha are drawn: allowed
            sp.guard(self)
            self.play(solid.animate.shift(m.OUT), run_time=0.2)
            try:
                self.play(m.FadeIn(sp.pearl(np.array([2.0, 0, 0]))), run_time=0.2)
            except sp.TranslucentMeshError:
                raised["fade"] = True
            self.wait(0.1)

    Ghost().render()
    assert raised.get("check"), "check_opaque refuses a see-through sphere"
    assert raised.get("fade"), "guard refuses a fading mesh"

    class Flat(m.Scene):
        def construct(self) -> None:
            self.add(ghost)
            sp.check_opaque(self)  # 2D scenes draw see-through meshes: not checked
            self.wait(0.1)

    Flat().render()


@test
def render_spaceland() -> None:
    """Two seconds of everything together, as a `SpaceScene` would hold it."""
    st.set_shot(st.ROOM)
    store: dict[str, object] = {}

    class Space(m.ThreeDScene):
        def construct(self) -> None:
            self.camera.background_color = st.SPACE_VOID
            top_view(self)
            sp.rig(self)
            sheet = sp.Sheet()
            self.add(sheet)
            group, h = sp.sphere_through(np.array([0.0, 2.0, 0.0]), h=-1.0)
            swept, rise = sp.swept_cube(0.707, center=np.array([-2.0, -1.0, 0.0]))
            tes, angle = sp.tesseract(1.0, center=np.array([3.0, 1.0, 1.5]))
            self.add(group, swept, tes, sp.solids(radius=5.0))
            cam = self.camera
            self.play(sheet.reveal(run_time=2.0), h.animate.set_value(0.0),
                      rise.animate.set_value(0.707), angle.animate.set_value(1.0),
                      cam.phi_tracker.animate.set_value(58 * m.DEGREES),
                      cam.focal_distance_tracker.animate.set_value(18), run_time=2.0)
            sp.check_opaque(self)
            store["phi"] = cam.get_phi()
            store["cover"] = sheet.cover.fill_opacity

    film = Space().render()
    assert abs(film.frame_count / 30 - 2.0) < 0.05
    assert close(store["phi"], 58 * m.DEGREES, 1e-9) and close(store["cover"], 0.0)


# ── library pass 2 ──────────────────────────────────────────────────────────────────────
PURE: list[bool] = []


def record_purity(on: bool) -> None:
    """Record whether each play is computed in one batch (`_pure_tweens` not None)."""
    original = getattr(m.Scene, "_space_original_pure", None)
    if original is None:
        original = m.Scene._pure_tweens
        m.Scene._space_original_pure = original
    if on:
        def wrapped(self, anim, alpha):  # noqa: ANN001, ANN202
            out = original(self, anim, alpha)
            PURE.append(out is not None)
            return out

        m.Scene._pure_tweens = wrapped
    else:
        m.Scene._pure_tweens = original


def grab(cls: type[m.Scene], times: Sequence[float], size: tuple[int, int] = (320, 180)
         ) -> tuple[dict[float, np.ndarray], object]:
    """Render a scene into a small frame sink; the frames at the given times (RGB ints)."""
    out: dict[float, np.ndarray] = {}
    want = {int(round(t * 30)): t for t in times}

    def sink(frame: object) -> None:
        for k in range(frame.index, frame.index + frame.repeat):  # type: ignore[attr-defined]
            if k in want and want[k] not in out:
                px = np.frombuffer(frame.pixels(), np.uint8)  # type: ignore[attr-defined]
                out[want[k]] = px.reshape(size[1], size[0], 4)[:, :, :3].astype(int)

    m.config.pixel_width, m.config.pixel_height = size
    try:
        film = cls().render(frames=sink)
    finally:
        m.config.pixel_width, m.config.pixel_height = 1920, 1080
    return out, film


def lit_floor(width: float = 30.0, height: float = 20.0) -> m.Rectangle:
    return m.Rectangle(width=width, height=height, stroke_width=0, fill_color=m.GREY_B,
                       fill_opacity=1.0, material=m.Material(roughness=0.7))


@test
def rig_tweens() -> None:
    """`Rig.set`, `lamp`, and `lamp_off` (s19 LR10) change the light as pure tweens, `swing` and
    `swing_home` as procedures; a flash with `there_and_back` comes back."""
    st.set_shot(st.ROOM)
    store: dict[str, object] = {}

    class Lights(m.ThreeDScene):
        def construct(self) -> None:
            self.camera.background_color = st.SPACE_VOID
            top_view(self)
            rig = sp.rig(self, shadows=False)
            self.add(lit_floor())
            self.wait(0.2)                                                      # to 0.2
            self.play(rig.set(key=0.4, fill=0.1, ambient=0.3, run_time=1.0,
                              rate_func=m.linear))                              # to 1.2
            store["after_set"] = (rig.key.intensity, rig.fill.intensity, rig.ambient.intensity)
            self.play(rig.swing(np.pi / 2, run_time=0.5))                       # to 1.7
            store["azimuth"] = rig.azimuth
            store["key_at"] = np.asarray(rig.key.get_center()).copy()
            self.play(rig.swing_home(run_time=0.5))                             # to 2.2
            store["home_azimuth"] = rig.azimuth
            store["lights0"] = sum(isinstance(x, m.Light) for x in self.mobjects)
            self.play(rig.lamp(np.array([0.0, 0.0, 1.0]), intensity=2.0, run_time=0.5))  # 2.7
            lamp = rig.lamps[0]
            store["lamp_in"] = (sum(isinstance(x, m.Light) for x in self.mobjects),
                                lamp.intensity)
            self.wait(0.2)                                                      # to 2.9
            self.play(rig.lamp_off(run_time=0.5))                               # to 3.4
            store["lamp_out"] = (lamp in self.mobjects, len(rig.lamps), lamp.intensity)
            self.play(rig.set(key=4.0, run_time=0.4, rate_func=m.there_and_back))  # to 3.8
            store["flash_back"] = rig.key.intensity
            try:
                rig.set()
            except ValueError:
                store["empty_set"] = True
            try:
                rig.lamp_off()
            except ValueError:
                store["no_lamp"] = True

    PURE.clear()
    record_purity(True)
    try:
        frames, film = grab(Lights, [0.1, 0.7, 1.3, 2.1, 2.8, 3.5])
    finally:
        record_purity(False)
    assert np.allclose(store["after_set"], (0.4, 0.1, 0.3)), store["after_set"]
    assert PURE[:1] == [True], f"Rig.set plays as a pure tween ({PURE})"
    assert PURE[1:3] == [False, False], f"swing and swing_home are procedures ({PURE})"
    assert all(PURE[3:]), f"the lamp, its going out and the flash are pure tweens ({PURE})"
    assert close(store["azimuth"], np.pi / 2, 1e-6), store["azimuth"]
    key_at = store["key_at"]
    assert np.allclose(key_at, [3.0, -4.0, 5.0], atol=1e-6), "the key turned about the vertical"
    assert close(store["home_azimuth"], 0.0, 1e-6)
    assert store["lamp_in"] == (store["lights0"] + 1, 2.0), store["lamp_in"]
    assert store["lamp_out"] == (False, 0, 0.0), store["lamp_out"]
    assert close(store["flash_back"], 0.4, 1e-6), "a flash with there_and_back comes back"
    assert store.get("empty_set") and store.get("no_lamp")
    stock = sp.Rig(m.SunLight(sp.KEY_AT, intensity=2.2), m.SunLight(sp.FILL_AT, intensity=0.5),
                   m.AmbientLight(intensity=0.15))
    probe = stock.key.copy()
    probe.interpolate(stock.key, stock.key.copy().set(intensity=1.0), 0.5)
    assert close(probe.intensity, 1.6), "a rig built from stock lights tweens its intensities"
    level = [float(frames[t][90, 160].mean()) for t in (0.1, 0.7, 1.3)]
    assert level[0] > level[1] > level[2], f"the light falls through the tween: {level}"
    assert frames[2.8][90, 160].mean() > frames[2.1][90, 160].mean() + 10, "the lamp lights"
    assert abs(frames[3.5][90, 160].mean() - frames[2.1][90, 160].mean()) > 1, "the flash shows"
    assert abs(film.frame_count / 30 - 3.8) < 0.05, film.frame_count


@test
def rig_set_and_swing_overlap() -> None:
    """A change of level and a turn of the key may overlap in one play, begun together or on
    different cues: neither takes the key over from the other (a tween of the key would, by
    ManimGX's rule, and one of them stopped short); `swing_home` reads where the key is when
    it begins, so it follows a swing in a `Succession`; a later swing takes the direction
    over from an earlier one, which stops where it is."""
    st.set_shot(st.ROOM)
    log: list[tuple[str, float, float, float]] = []
    phase = {"name": ""}

    class Overlap(m.ThreeDScene):
        def construct(self) -> None:
            top_view(self)
            rig = sp.rig(self, shadows=False)
            self.add_updater(lambda dt: log.append((phase["name"], float(self.time),
                                                    rig.key.intensity, rig.azimuth)))
            phase["name"] = "together"
            self.play(rig.set(key=0.5, run_time=1.0), rig.swing(np.pi / 2, run_time=1.0))
            phase["name"] = "set, then swing"
            self.play(rig.set(key=2.2, run_time=1.0),
                      m.Succession(m.Wait(0.4), rig.swing(-np.pi / 2, run_time=1.0)))
            phase["name"] = "swing, then set"
            self.play(rig.swing(np.pi / 2, run_time=1.0),
                      m.Succession(m.Wait(0.4), rig.set(key=0.4, run_time=1.0)))
            phase["name"] = "out and home"
            self.play(m.Succession(rig.swing(np.pi / 3, run_time=0.5), rig.swing_home(run_time=0.5)))
            phase["name"] = "takeover"
            self.play(rig.swing(np.pi / 2, run_time=1.0),
                      m.Succession(m.Wait(0.5), rig.swing(-np.pi / 6, run_time=0.5)))
            phase["name"] = "flashes"  # s19.103: three flashes of one light in one play
            self.play(m.AnimationGroup(*(m.Succession(m.Wait(0.55 * i), rig.set(
                key=6.0, run_time=0.3, rate_func=m.there_and_back)) for i in range(3))))
            phase["name"] = "flash taken over"  # a later, shorter set wins: `.animate` lost
            self.play(rig.set(key=6.0, run_time=2.0, rate_func=m.there_and_back),
                      m.Succession(m.Wait(0.5), rig.set(key=1.0, run_time=0.5)))

    Overlap().render()

    def rows(name: str) -> list[tuple[str, float, float, float]]:
        return [r for r in log if r[0] == name]

    together = rows("together")
    mid = min(together, key=lambda r: abs(r[1] - 0.5))
    assert 0.6 < mid[2] < 2.1 and 0.2 < mid[3] < 1.4, f"both move at once: {mid}"
    assert close(together[-1][2], 0.5, 1e-6) and close(together[-1][3], np.pi / 2, 1e-6)
    first = rows("set, then swing")[-1]
    assert close(first[2], 2.2, 1e-6) and close(first[3], 0.0, 1e-6), first
    second = rows("swing, then set")[-1]
    assert close(second[2], 0.4, 1e-6) and close(second[3], np.pi / 2, 1e-6), second
    home = rows("out and home")
    assert max(r[3] for r in home) > 1.0 and close(home[-1][3], 0.0, 1e-6), home[-1]
    over = rows("takeover")
    assert close(over[-1][3], np.pi / 4 - np.pi / 6, 1e-3), over[-1]
    flashes = rows("flashes")
    start = flashes[0][1]
    peaks = [max(r[2] for r in flashes if 0.55 * i < r[1] - start < 0.55 * i + 0.3)
             for i in range(3)]
    assert min(peaks) > 5.0, f"each flash rises ({peaks})"
    assert close(flashes[-1][2], 0.4, 1e-6), f"and comes back ({flashes[-1][2]})"
    taken = rows("flash taken over")
    assert close(taken[-1][2], 1.0, 1e-6), f"the later set holds the key ({taken[-1][2]})"


@test
def rig_focus() -> None:
    """`Rig.focus` fits the key's shadow map to a region (s18 LR5): on a 4,000 u sheet the
    pearl's shadow shows, which the sun's map (2.8 u texels) cannot draw; the sheet keeps its
    light; `set` and `swing` drive the spot; `unfocus` gives the light back to the sun."""
    st.set_shot(10.0)
    height = 4.0
    d = sp.KEY_AT / np.linalg.norm(sp.KEY_AT)
    shadow = np.array([0.0, 0.0, height]) - height / d[2] * d
    store: dict[str, object] = {"focus": False}

    class Big(m.ThreeDScene):
        def construct(self) -> None:
            self.camera.background_color = st.SPACE_VOID
            top_view(self)
            self.set_camera_orientation(frame_center=shadow)
            self.camera.frame.scale(10.0 / m.config.frame_width)
            rig = sp.rig(self)
            sheet = sp.Sheet(width=4000.0, height=3200.0)
            sheet.cover.set_fill(opacity=0.0)
            self.add(sheet, sp.pearl(np.array([0.0, 0.0, height])))
            if store["focus"]:
                rig.focus(shadow, 12.0)
                store["state"] = (rig.spot in self.mobjects, rig.key.shadows, rig.spot.shadows,
                                  rig.key_level, np.asarray(rig.spot.toward).copy())
            self.wait(0.1)
            if store["focus"]:
                self.play(rig.set(key=1.1, run_time=0.2), rig.swing(0.5, run_time=0.2))
                store["focused_level"] = rig.key_level
                store["aim"] = (np.asarray(rig.spot.toward).copy(),
                                float(np.linalg.norm(rig.spot.get_center() - shadow)))
                spot = rig.spot
                rig.unfocus()
                store["after"] = (spot in self.mobjects, rig.spot, rig.key.intensity,
                                  rig.key.shadows)

    sun, _ = grab(Big, [0.0])
    store["focus"] = True
    focused, _ = grab(Big, [0.0])
    a, b = sun[0.0], focused[0.0]
    east = (90, 160 + 64)  # 2 u east of the shadow's center: lit sheet
    assert abs(a[90, 160].mean() - a[east].mean()) < 6, "the sun's map draws no pearl shadow"
    assert b[90, 160].mean() < 0.5 * b[east].mean(), (b[90, 160], b[east])
    assert abs(a[east].mean() - b[east].mean()) < 4, "the focused key lights the sheet as before"
    in_scene, key_casts, spot_casts, level, toward = store["state"]
    assert in_scene and not key_casts and spot_casts and close(level, 2.2, 1e-9)
    assert np.allclose(toward, shadow), toward
    assert close(store["focused_level"], 1.1, 1e-6), store["focused_level"]
    aim, dist = store["aim"]
    assert np.allclose(aim, shadow) and dist > 400, "the swing turns the spot about the region"
    gone, spot, intensity, casts = store["after"]
    assert not gone and spot is None and close(intensity, 1.1, 1e-6) and casts

    class Holder:  # stands in for a scene: focus only adds and removes its spot
        def __init__(self) -> None:
            self.mobjects: list[m.Mobject] = []

        def add(self, *mobs: m.Mobject) -> None:
            self.mobjects += list(mobs)

        def remove(self, *mobs: m.Mobject) -> None:
            self.mobjects = [x for x in self.mobjects if all(x is not y for y in mobs)]

    holder = Holder()
    half = sp.Rig(m.SunLight(sp.KEY_AT, intensity=2.2), m.SunLight(sp.FILL_AT, intensity=0.5),
                  m.AmbientLight(intensity=0.15), scene=holder)
    half.focus(shadow, 10.0, share=0.5)
    assert close(half.key.intensity, 1.1) and close(half.key_level, 2.2), "half stays on the sun"
    assert half.spot in holder.mobjects and not half.key.shadows and half.spot.shadows
    anim = half.set(key=1.0)
    assert isinstance(anim, m.AnimationGroup), "the spot and the sun both follow"
    half.shadows(False)
    assert not half.spot.shadows
    half.unfocus()
    assert half.spot is None and not holder.mobjects and close(half.key.intensity, 2.2)
    assert not half.key.shadows, "shadows(False) given while focused stays after"
    for bad in ({"radius": 0.0}, {"share": 0.0}):
        try:
            half.focus(shadow, **{"radius": 5.0, **bad})
        except ValueError:
            pass
        else:
            raise AssertionError(f"focus accepted {bad}")
    st.set_shot(st.ROOM)


@test
def hypercube_sweep_cells_wake() -> None:
    """`hypercube` (#68): dimensions 1 to 8, the sweep, the (n − 1)-cube at sweep 0, cells, the
    wake, `EDGE` lines below four dimensions, oblique axes 5 to 8, the flat drawing."""
    st.set_shot(st.ROOM)
    edge_hex = m.ManimColor(st.EDGE).to_hex().upper()
    tess_hex = m.ManimColor(st.SPACE["tesseract"]).to_hex().upper()
    for n in range(1, 9):
        fig, _ = sp.hypercube(n, 1.2)
        assert fig.dimensions == n and len(fig.corners.points) == 2 ** n
        assert len(fig.edges.get_subpaths()) == n * 2 ** (n - 1), n
        want = edge_hex if n <= 3 else tess_hex
        assert fig.edges.stroke_color.to_hex().upper() == want, (n, fig.edges.stroke_color)
        assert np.allclose(fig.get_center(), 0.0, atol=1e-9), n
        cells = fig.cells()
        assert len(cells) == 2 * n and all(c.stroke_opacity == 0.0 for c in cells)
        if n >= 4:
            assert len(cells[0].get_subpaths()) == (n - 1) * 2 ** (n - 2), n
        flat0 = fig.project(0.0, 0.0)
        assert len(np.unique(np.round(flat0, 9), axis=0)) == 2 ** (n - 1), "sweep 0: half"
    # sizes: below four dimensions the edges; the tesseract's inner cell
    seg, _ = sp.hypercube(1, 1.2)
    assert close(np.ptp(seg.project(0.0)[:, 0]), 1.2)
    four, _ = sp.hypercube(4, 1.2)
    p4 = four.project(0.0)
    inner = p4[sp._cube_vertices(4)[:, 3] < 0]
    assert close(np.ptp(inner[:, 0]), 1.2), "the inner cell is the cube it is swept from"
    assert close(np.ptp(p4[:, 0]), 1.2 * 5 / 3), "the outer cell at the default eye"
    # at sweep 0 an n-cube is the (n − 1)-cube of the same size (anchor "start"; any for four)
    for n in (2, 3, 4, 5):
        low, _ = sp.hypercube(n - 1, 1.2, center=np.array([1.0, 2.0, 3.0]))
        high, _ = sp.hypercube(n, 1.2, center=np.array([1.0, 2.0, 3.0]), anchor="start")
        a = np.unique(np.round(low.project(0.0), 9), axis=0)
        b = np.unique(np.round(high.project(0.0, 0.0), 9), axis=0)
        assert a.shape == b.shape and np.allclose(a, b), f"{n}-cube at sweep 0"
    centered, _ = sp.hypercube(3, 1.2)
    bottom = centered.project(0.0, 0.0)
    assert np.allclose(bottom[:, 2], -0.6), "centered: the square it sweeps from at the bottom"
    # moving the figure moves its origin, which the updater draws from
    moved, _ = sp.hypercube(4, 1.0)
    moved.move_to(np.array([1.0, 2.0, 3.0]))
    moved.update()
    assert np.allclose(moved.origin, [1.0, 2.0, 3.0])
    assert np.allclose(np.asarray(moved.corners.points).mean(axis=0), [1.0, 2.0, 3.0])
    # scaling it scales its size (a second undrawn point carries it); size may be set
    moved.scale(0.5)
    moved.update()
    assert close(moved.size, 0.5) and np.allclose(moved.origin, [1.0, 2.0, 3.0])
    assert close(np.ptp(np.asarray(moved.corners.points)[:, 0]), 0.5 * 5 / 3), "drawn smaller"
    moved.size = 1.2
    moved.update()
    assert close(np.ptp(moved.project(0.0)[:, 0]), 1.2 * 5 / 3)
    # the sweep tracker drives the updater
    cube, _ = sp.hypercube(3, 1.0)
    cube.sweep.set_value(0.5)
    cube.update()
    assert close(np.asarray(cube.corners.points)[:, 2].max(), 0.0, 1e-9), "half swept"
    # axes 5 to 8 are fixed oblique directions: each new axis moves the copy elsewhere
    dirs = []
    for n in (5, 6, 7, 8):
        fig, _ = sp.hypercube(n, 1.0)
        p = fig.project(0.0)
        v = sp._cube_vertices(n)
        off = p[(v[:, n - 1] > 0) & (v[:, :n - 1] < 0).all(axis=1)] - \
            p[(v[:, :n] < 0).all(axis=1)]
        dirs.append(off[0] / np.linalg.norm(off[0]))
        assert close(np.linalg.norm(off[0]), 0.9, 1e-9), "an oblique edge is 0.9 × size"
    for i, j in itertools.combinations(range(4), 2):
        assert abs(dirs[i] @ dirs[j]) < 0.9, "the oblique axes point different ways"
    for d in dirs:
        assert max(abs(d @ e) for e in np.eye(3)) < 0.9, "and not along x, y or z"
    # the wake: four copies of the start face, at sweeps 0.2 to 0.8
    tess, _ = sp.hypercube(4, 1.0, wake=True)
    assert tess.wake is not None and tess.submobjects[0] is tess.wake
    assert len(tess.wake.get_subpaths()) == 4 * 12
    assert close(tess.wake.stroke_opacity, 0.15)
    # cells follow the figure as it turns
    cells = tess.cells()
    tess.angle.set_value(0.7)
    tess.update()
    v = sp._cube_vertices(4)
    p = tess.project(0.7)
    cell0 = np.asarray(cells[0].points).reshape(-1, 4, 3)[:, [0, 3]].reshape(-1, 3)
    corners0 = p[v[:, 0] < 0]
    assert all(np.min(np.linalg.norm(corners0 - q, axis=1)) < 1e-9 for q in cell0)
    # a cube's cells are closed squares (fillable); a segment's are its end points
    sq_cells = sp.hypercube(3, 1.0)[0].cells()
    pts = np.asarray(sq_cells[0].points)
    assert len(pts) == 16 and np.allclose(pts[0], pts[-1])
    dots = sp.hypercube(1, 1.0)[0].cells()
    assert len(dots) == 2 and np.allclose(np.ptp(np.asarray(dots[0].points), axis=0), 0.0)
    # the flat drawing: one plane, the third axis receding up and to the left
    flat, _ = sp.hypercube(3, 1.0, center=np.array([0.0, 0.0, 2.0]), flat=True)
    q = flat.project(0.0)
    assert np.allclose(q[:, 2], 2.0)
    v3 = sp._cube_vertices(3)
    shift = q[(v3 == [1, 1, 1]).all(axis=1)][0] - q[(v3 == [1, 1, -1]).all(axis=1)][0]
    assert np.allclose(shift[:2], 0.6 * np.array([-np.cos(np.pi / 6), np.sin(np.pi / 6)]))
    # widths for a shot
    tess.flash_corners()
    tess.restroke(st.Shot(st.CLOSE))
    close_shot = st.Shot(st.CLOSE)
    assert close(tess.edges.stroke_width, close_shot.sw(2.0))
    assert close(tess.wake.stroke_width, close_shot.sw(1.5))
    assert close(cells[0].stroke_width, close_shot.sw(3.0))
    assert close(cells[0].background_stroke_width, close_shot.sw(10.0))
    for bad in ({"anchor": "middle"}, {"planes": ((0, 0),)}, {"planes": ((0, 7),)},
                {"eye": 1.0}):
        try:
            sp.hypercube(4, **bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"hypercube accepted {bad}")


@test
def hypercube_render() -> None:
    """A ladder of rungs swept out, a tesseract spinning with its cells and corners flashing
    (they follow it), its edges drawn by Create, dimmed, and brightened: two short renders, 3D
    and flat 2D."""
    st.set_shot(st.ROOM)
    store: dict[str, object] = {}

    class Ladder(m.ThreeDScene):
        def construct(self) -> None:
            self.camera.background_color = st.SPACE_VOID
            self.set_camera_orientation(phi=72 * m.DEGREES, theta=-90 * m.DEGREES,
                                        focal_distance=18)
            rungs = [sp.hypercube(n, 1.0, center=np.array([-3.6 + 2.4 * (n - 1), 0.0, 0.3 * n]),
                                  sweep=0.0)[0] for n in range(1, 5)]
            self.add(*rungs)
            tess = rungs[3]
            self.play(*(r.sweep.animate.set_value(1.0) for r in rungs), run_time=0.6)
            tess.spin(1.0)
            self.play(tess.flash_cells(lag=0.05, duration=0.2), run_time=0.6)
            self.play(tess.flash_corners(lag=0.02, duration=0.2))
            store["angle"] = tess.angle.get_value()
            store["cells_out"] = max(c.stroke_opacity for c in tess.cells())
            store["flashes_out"] = max(float(np.asarray(f.paint.fill)[:, 3].max())
                                       for f in tess._flashes)
            self.play(tess.luster_to(0.3, run_time=0.3))
            store["dim"] = (tess.edges.stroke_opacity, tess.edges.get_stroke_opacity(background=True))
            self.play(tess.luster_to(1.0, run_time=0.3), m.Create(rungs[2].edges, run_time=0.3),
                      rungs[0].animate(run_time=0.3).shift(np.array([0.0, 0.0, 1.0])),
                      rungs[1].animate(run_time=0.3).scale(1.5))
            store["back"] = tess.edges.stroke_opacity
            store["raised"] = np.asarray(rungs[0].corners.points)[:, 2].mean()
            store["scaled"] = (rungs[1].size, float(np.ptp(np.asarray(rungs[1].corners.points)[:, 0])))
            tess.spin(0.0)
            self.wait(0.2)
            store["stopped"] = tess.angle.get_value()
            self.wait(0.2)
            store["still"] = tess.angle.get_value()

    film = Ladder().render()
    assert abs(film.frame_count / 30 - (0.6 + 0.6 + 0.2 * 1 + 0.02 * 15 + 0.6 + 0.4)) < 0.1
    assert store["angle"] > 0.8, f"the tesseract spun ({store['angle']})"
    assert store["cells_out"] == 0.0 and store["flashes_out"] == 0.0, "flashes go out"
    assert np.allclose(store["dim"], (0.3, 0.3 * 0.16)), store["dim"]
    assert close(store["back"], 1.0)
    assert close(store["raised"], 0.3 + 1.0, 1e-6), "a tween that moves the figure stays"
    assert np.allclose(store["scaled"], (1.5, 1.5), atol=1e-6), ("a lasting scale holds",
                                                                 store["scaled"])
    assert close(store["stopped"], store["still"], 1e-9), "spin(0) stops it dead"

    class Flat(m.Scene):
        """§ 20's figure floating above the pair: a cube, then a tesseract swept from it."""

        def construct(self) -> None:
            self.camera.background_color = st.POINT_VOID
            three, _ = sp.hypercube(3, 1.2, flat=True)
            four, a4 = sp.hypercube(4, 1.2, sweep=0.0, flat=True)
            self.add(three)
            self.wait(0.2)
            self.remove(three)
            self.add(four)
            self.play(four.sweep.animate.set_value(1.0), a4.animate.set_value(0.4), run_time=0.6)

    film = Flat().render()
    assert abs(film.frame_count / 30 - 0.8) < 0.05


@test
def hypercube_turns_under_whole_figure_animations() -> None:
    """An animation of the whole figure (`Indicate`, a pulse, `FadeOut`) runs its updaters on
    a copy while it plays; the copy shares the trackers, so a spinning figure goes on turning
    under it and does not jump when it ends."""
    st.set_shot(st.ROOM)
    trace: list[tuple[str, np.ndarray]] = []
    phase = {"name": "idle"}
    store: dict[str, object] = {}

    class Spun(m.ThreeDScene):
        def construct(self) -> None:
            top_view(self)
            tess, _ = sp.hypercube(4, 1.2)
            copy = tess.copy()
            store["shared"] = (copy.angle is tess.angle, copy.sweep is tess.sweep,
                               copy.rate is tess.rate)
            tess.spin(1.0)
            self.add(tess)
            self.wait(0.2)
            self.add_updater(lambda dt: trace.append(
                (phase["name"], np.asarray(tess.corners.points)[0].copy())))
            for name, anim in (("indicate", m.Indicate(tess, color=st.EDGE, run_time=0.4)),
                               ("pulse", tess.animate(rate_func=m.there_and_back,
                                                      run_time=0.4).scale(1.15))):
                phase["name"] = name
                self.play(anim)
                phase["name"] = "after " + name
                self.wait(0.2)
            phase["name"] = "fade"
            store["angle0"] = tess.angle.get_value()
            self.play(m.FadeOut(tess, run_time=0.4))
            store["angle1"] = tess.angle.get_value()

    Spun().render()
    assert store["shared"] == (True, True, True), store["shared"]
    steps = [(trace[i][0], float(np.linalg.norm(trace[i][1] - trace[i - 1][1])))
             for i in range(1, len(trace))]
    idle = float(np.median([s for n, s in steps if n.startswith("after")]))
    jumps = [(n, s) for n, s in steps if s > 4 * idle]
    assert not jumps, f"a spinning figure jumps when an animation of it ends: {jumps} ({idle})"
    fading = [s for n, s in steps if n == "fade"]
    assert max(fading) > 0.5 * idle, "it goes on turning while it fades"
    # a cut that clears the updaters of a kept figure (clear_shot) is undone by the next spin
    cut, _ = sp.hypercube(4, 1.0)
    cut.spin(0.3)
    cut.clear_updaters()
    cut.spin(0.5)
    assert len(cut.updaters) == 2, cut.updaters
    cut.update(0.2)
    assert close(cut.angle.get_value(), 0.1, 1e-9), cut.angle.get_value()
    assert np.allclose(np.asarray(cut.corners.points), cut.project(0.1)), "drawn again"
    cut.spin(0.2)
    assert len(cut.updaters) == 2, "spin adds nothing twice"


@test
def hypercube_create_spans_its_run_time() -> None:
    """`m.Create(fig, run_time=1.0)` (s19.053a, s19.095) draws the whole figure over the whole
    second: with `Create`'s own lag the parts followed one another, the edges drawn in its
    first third or less."""
    st.set_shot(st.ROOM)
    trims: list[tuple[float, float]] = []

    class Drawn(m.ThreeDScene):
        def construct(self) -> None:
            top_view(self)
            tess, _ = sp.tesseract(size=0.5, center=np.array([0.6, 15.0, 9.0]))
            self.add_updater(lambda dt: trims.append(
                (float(self.time), float(np.asarray(tess.edges.paint.trim)[1]))))
            self.play(m.Create(tess, run_time=1.0))

    Drawn().render()
    at = {round(t, 2): v for t, v in trims}
    assert 0.3 < at[0.5] < 0.7, f"half drawn at half time ({at[0.5]})"
    assert at[0.27] < 0.5 and close(trims[-1][1], 1.0), (at[0.27], trims[-1])


@test
def sections_of_solids() -> None:
    """`sections` (#70): each solid's horizontal sections at their heights, the shapes the
    script names (circles, squares, triangles, pentagons, and decagons), dashed `STONE`."""
    st.set_shot(st.ROOM)
    ring = sp.solids(radius=3.0)

    def corners(loop: m.VMobject) -> int:
        pts = np.asarray(loop.points)[0::4, :2]
        d = np.diff(np.vstack([pts, pts[:1]]), axis=0)
        ang = np.arctan2(d[:, 1], d[:, 0])
        turn = np.abs((np.diff(np.append(ang, ang[0])) + np.pi) % (2 * np.pi) - np.pi)
        return int((turn > np.radians(2.0)).sum())

    for name, want in (("cube", {4}), ("square pyramid", {4}), ("triangular prism", {3}),
                       ("dodecahedron", {5, 10}), ("cylinder", {"circle"}), ("cone", {"circle"}),
                       ("sphere", {"circle"})):
        solid = ring[name]
        cut = sp.sections(solid, count=9)
        assert isinstance(cut, sp.Sections) and len(cut.submobjects) == 9, name
        pts = np.concatenate([np.asarray(x.points) for x in solid.family_members_with_points()])
        lo, hi = pts[:, 2].min(), pts[:, 2].max()
        assert np.allclose(cut.heights, lo + (np.arange(9) + 0.5) * (hi - lo) / 9), name
        for loop, z in zip(cut.submobjects, cut.heights, strict=True):
            q = np.asarray(loop.points)
            assert np.allclose(q[:, 2], z), name
            assert (q[:, :2] >= pts[:, :2].min(axis=0) - 1e-6).all()
            assert (q[:, :2] <= pts[:, :2].max(axis=0) + 1e-6).all(), name
            assert loop.paint.dash is not None, "dashed"
            assert loop.stroke_color.to_hex().upper() == m.ManimColor(st.STONE).to_hex().upper()
        kinds = {corners(x) for x in cut.submobjects}
        if "circle" in want:
            assert min(kinds) > 40, (name, kinds)
        else:
            assert kinds <= want and kinds, (name, kinds)
    # radii: the sphere's follow √(R² − z²), the cylinder's are equal, the cone's shrink evenly
    ball = sp.pearl(np.array([1.0, -2.0, 3.0]))
    cut = sp.sections(ball, count=9)
    for loop, z in zip(cut.submobjects, cut.heights, strict=True):
        r = np.linalg.norm(np.asarray(loop.points)[:, :2] - [1.0, -2.0], axis=1)
        assert np.allclose(r, np.sqrt(0.591**2 - (z - 3.0) ** 2), atol=2e-3), z
    cone = sp.sections(ring["cone"], count=4)
    radii = [np.ptp(np.asarray(x.points)[:, 0]) / 2 for x in cone.submobjects]
    assert np.allclose(np.diff(radii), np.diff(radii)[0], atol=2e-3) and radii[0] > radii[-1]
    # dashes keep their screen length through a zoom
    loop = cut.submobjects[4]
    wide = loop.paint.dash[0]
    cut.restroke(st.Shot(st.CLOSE))
    assert loop.paint.dash[0] < wide, "more dashes round a section seen closer"
    assert close(loop.stroke_width, st.Shot(st.CLOSE).sw(1.5))
    try:
        sp.sections(m.VMobject())
    except (TypeError, ValueError):
        pass
    else:
        raise AssertionError("sections of nothing")


@test
def wire_box_edges() -> None:
    """`wire_box` (#71): the twelve edges of an axis-aligned box, dashed by default."""
    st.set_shot(st.ROOM)
    box = sp.wire_box(np.array([1.0, 2.0, 0.0]), np.array([-0.4, 1.0, 0.9]))
    assert isinstance(box, sp.WireBox) and len(box.submobjects) == 12
    assert np.allclose(box.lo, [-0.4, 1.0, 0.0]) and np.allclose(box.hi, [1.0, 2.0, 0.9])
    lengths = sorted(round(float(np.linalg.norm(e.get_end() - e.get_start())), 6)
                     for e in box.submobjects)
    assert lengths == [0.9] * 4 + [1.0] * 4 + [1.4] * 4, lengths
    for e in box.submobjects:
        d = e.get_end() - e.get_start()
        assert np.count_nonzero(np.abs(d) > 1e-9) == 1, "axis-aligned"
        assert isinstance(e, st.StyledDashed)
        assert e.stroke_color.to_hex().upper() == m.ManimColor(st.STONE).to_hex().upper()
    solid = sp.wire_box(np.zeros(3), np.ones(3) * 0.707, dashed=False, color=st.EDGE)
    assert all(isinstance(e, st.StyledPath) for e in solid.submobjects)
    top = box.face("top")
    pts = np.asarray(top.points)
    assert np.allclose(pts[:, 2], 0.9) and np.allclose(pts[0], pts[-1])
    assert top.stroke_color.to_hex().upper() == m.ManimColor(st.EDGE).to_hex().upper()
    box.restroke(st.Shot(st.CLOSE))
    assert close(box.submobjects[0].stroke_width, st.Shot(st.CLOSE).sw(1.5))
    try:
        box.face("up")
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown face")


@test
def cards_place_and_stack() -> None:
    """`place` lays one card from a grid onto the stack, landing at its end; `stack(start=)`
    deals the rest (s19 LR1)."""
    st.set_shot(st.ROOM)
    cube = sp.card_cube(0.707, cards=12, center=np.array([2.4, 13.6, 40.354]))
    assert len(cube.homes) == 12 and np.allclose(cube.homes[0], cube.cards[0].get_center())
    grid = [np.array([3.6 + 0.85 * (i % 4), 12.6 + 0.85 * (i // 4), 40.03]) for i in range(12)]
    for card, at in zip(cube.cards, grid, strict=True):
        card.move_to(at)
    store: dict[str, object] = {}

    class Lay(m.ThreeDScene):
        def construct(self) -> None:
            self.camera.background_color = st.SPACE_VOID
            self.set_camera_orientation(phi=62 * m.DEGREES, theta=-90 * m.DEGREES,
                                        focal_distance=18, frame_center=np.array([3.0, 13.6, 40.3]))
            sp.rig(self, shadows=False)
            self.add(*cube.cards)
            first = sp.place(cube, 0)
            store["first_time"] = first.run_time
            self.play(first)                                            # 0.9
            store["home0"] = np.asarray(cube.cards[0].get_center()).copy()
            self.play(sp.place(cube, 1), sp.place(cube, 2, run_time=1.2))  # 1.2
            deal = sp.stack(cube, start=3, run_time=None)
            store["deal_time"] = deal.run_time
            self.play(deal)
            store["homes"] = all(np.allclose(c.get_center(), h, atol=1e-6)
                                 for c, h in zip(cube.cards, cube.homes, strict=True))

    film = Lay().render()
    assert close(store["first_time"], 0.9) and np.allclose(store["home0"], cube.homes[0])
    assert close(store["deal_time"], 0.5 + 0.25 + 0.4 * 8, 1e-9), store["deal_time"]
    assert store["homes"], "every card lands on its place"
    assert abs(film.frame_count / 30 - (0.9 + 1.2 + 3.95)) < 0.05, film.frame_count
    # a card never laid out appears above its place and falls, landing at the end
    fresh = sp.card_cube(1.0)
    anim = sp.place(fresh, 5)
    assert close(fresh.cards[5].get_center()[2] - fresh.homes[5][2], 0.6)
    assert close(anim.run_time, 0.9)
    shorter = sp.stack(sp.card_cube(1.0), start=6, run_time=1.0)
    assert shorter.run_time <= 1.0 + 1e-9
    for brief in (0.1, 0.0):  # shorter than one card's fall: the falls shorten too
        quick = sp.stack(sp.card_cube(1.0), start=6, run_time=brief)
        assert quick.run_time <= brief + 1e-9, (brief, quick.run_time)
        laid = sp.card_cube(0.707, center=np.array([0.0, 0.0, 1.0]))
        for card in laid.cards:
            card.shift(np.array([2.0, 0.0, 0.0]))
        assert sp.stack(laid, start=6, run_time=brief).run_time <= brief + 1e-9


@test
def solids_rest_on_faces() -> None:
    """The parade's prism stands on a triangle and its dodecahedron on a face, so their plans
    are a triangle and a decagon (script/s19.md S19B)."""
    ring = sp.solids()
    for name, n_low in (("triangular prism", 3), ("dodecahedron", 5), ("cube", 4),
                        ("square pyramid", 4)):
        pts = np.concatenate([np.asarray(x.points)[0::4]
                              for x in ring[name].family_members_with_points()])
        low = np.unique(np.round(pts[np.abs(pts[:, 2]) < 1e-6], 6), axis=0)
        assert len(low) == n_low, (name, len(low))
    dodeca = np.concatenate([np.asarray(x.points)[0::4]
                             for x in ring["dodecahedron"].family_members_with_points()])
    top = np.unique(np.round(dodeca[np.abs(dodeca[:, 2] - dodeca[:, 2].max()) < 1e-6], 6), axis=0)
    assert len(top) == 5, "its top face is level too"


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, err in RESULTS:
        print(f"{'ok  ' if ok else 'FAIL'} {name:<{width}}")
        if err:
            print(err)
    failed = sum(not ok for _, ok, _ in RESULTS)
    print(f"test_space: {len(RESULTS) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
