"""Tests for `flatland.pointland` (bible § 6.3, § 11.1, § 11.9).

Run `python tests/test_pointland.py`: it builds the Monarch and the diagonals, renders short
scenes with `Scene().render()` (no output path; a small frame sink where a pixel matters),
checks sizes, timings, and pixels with asserts, and prints a summary.
"""

from __future__ import annotations

import sys
import traceback
from collections.abc import Callable

import numpy as np

import manimgx as m
from flatland import pointland as pl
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


def radius(vm: m.VMobject) -> float:
    pts = np.asarray(vm.points)
    return float((pts[:, 0].max() - pts[:, 0].min()) / 2)


def point_scene(cls: type[m.Scene]) -> type[m.Scene]:
    """A scene class whose camera frame is POINT wide on black, as `PointScene` sets it."""

    class Framed(cls):  # type: ignore[valid-type, misc]
        def setup(self) -> None:
            super().setup()
            self.camera.frame.scale(st.POINT / m.config.frame_width)
            self.camera.background_color = st.POINT_VOID
            st.set_shot(st.POINT)

    Framed.__name__ = cls.__name__
    return Framed


@test
def monarch_sizes() -> None:
    st.set_shot(st.POINT)
    king = pl.Monarch()
    assert len(king.family_members_with_points()) == 11
    # core 0.012 u (about 6 px); the halo fades out by 0.075 u and sums to the bible's two
    # discs (0.25 and 0.10) at 0.03 u (bible § 6.3)
    assert close(radius(king.core), 0.012, 1e-5), radius(king.core)
    radii = [radius(h) for h in king.halos]
    assert close(radii[0], 0.075, 1e-5) and radii[-1] > 0.012
    assert radii == sorted(radii, reverse=True), "outermost first"

    def summed(r: float) -> float:
        clear = 1.0
        for h, rr in zip(king.halos, radii, strict=True):
            if rr > r:
                clear *= 1 - h.fill_opacity
        return 1 - clear

    assert abs(summed(0.03) - (1 - 0.75 * 0.90)) < 0.03, summed(0.03)
    assert 0.04 <= summed(0.068) <= 0.10, summed(0.068)
    steps = np.diff([summed(r) for r in np.linspace(0.073, 0.013, 61)])
    assert steps.max() < 0.07, "no hard rim: small steps only"
    assert close(radius(king.core) * 1920 / st.POINT, 5.76, 1e-3), "about 6 px"
    assert np.allclose(king.point, 0.0, atol=1e-9)
    moved = pl.Monarch(np.array([1.0, -0.5, 0.0]), size=0.02)
    assert np.allclose(moved.point, [1.0, -0.5, 0.0]) and close(radius(moved.core), 0.02, 1e-5)


@test
def zooming_changes_nothing() -> None:
    st.set_shot(st.POINT)
    king = pl.Monarch()
    king.restroke(st.Shot(st.POINT / 8))  # an 8x zoom in
    assert close(radius(king.core), 0.012 / 8, 1e-6), "the same 6 px on screen"
    king.restroke(st.Shot(st.POINT * 5))
    assert close(radius(king.core), 0.06, 1e-6)
    assert np.allclose(king.point, 0.0, atol=1e-9), "restroke keeps the Point in place"


@test
def diagonals_measure() -> None:
    st.set_shot(st.STREET)
    a, b = np.array([-10.0, 0.0, 0.0]), np.array([10.0, 0.0, 0.0])
    row = pl.diagonals(a, b)
    assert isinstance(row, pl.Diagonals) and row.count == 20
    joints = row.joints()
    assert len(joints) == 21 and np.allclose(np.diff(joints[:, 0]), 1.0), "a diagonal is 1 u"
    assert len(row.diamonds.get_subpaths()) == 20
    # each diamond is a square on its corner: its other diagonal is as long, across the row
    first = np.asarray(row.diamonds.get_subpaths()[0])
    assert close(first[:, 1].max() - first[:, 1].min(), 1.0, 1e-6)
    assert close(row.line.stroke_width, st.shot().sw(1.5))
    row.restroke(st.Shot(st.POINT))
    assert close(row.line.stroke_width, st.Shot(st.POINT).sw(1.5))
    slanted = pl.diagonals(np.zeros(3), np.array([3.0, 4.0, 0.0]), count=5)
    assert np.allclose(np.linalg.norm(np.diff(slanted.joints(), axis=0), axis=1), 1.0)


@test
def render_speech_beam_flood() -> None:
    """Rings come and go, the halos brighten, the flood fills the frame for 1.2 s and is cut."""
    store: dict[str, object] = {}
    size = (320, 180)
    m.config.pixel_width, m.config.pixel_height = size
    probes: dict[int, np.ndarray] = {}
    want = {int(round(t * 30)) for t in (0.2, 3.3, 3.9, 4.3)}

    class Hymn(m.Scene):
        def construct(self) -> None:
            king = pl.Monarch()
            store["king"] = king
            store["halos0"] = [h.fill_opacity for h in king.halos]
            self.add(king)
            speech = king.speak()
            store["speech_time"] = speech.run_time
            before = len(self.mobjects)
            self.play(speech)                       # 0 to 1.95 s
            store["rings_gone"] = len(self.mobjects) == before
            self.play(king.beam(1.6))               # to 2.75 s
            store["halos"] = [h.fill_opacity for h in king.halos]
            self.wait(0.35)                         # to 3.1 s
            self.play(king.fill_space())            # 3.1 to 4.3 s
            store["flood_gone"] = len(self.mobjects) == before
            self.wait(0.2)

    def sink(frame: object) -> None:
        for k in range(frame.index, frame.index + frame.repeat):  # type: ignore[attr-defined]
            if k in want and k not in probes:
                px = np.frombuffer(frame.pixels(), np.uint8)  # type: ignore[attr-defined]
                probes[k] = px.reshape(size[1], size[0], 4)[:, :, :3].copy()

    try:
        film = point_scene(Hymn)().render(frames=sink)
    finally:
        m.config.pixel_width, m.config.pixel_height = 1920, 1080
    assert close(store["speech_time"], 1.6 + 0.35, 1e-6), store["speech_time"]
    assert store["rings_gone"] and store["flood_gone"]
    assert np.allclose(store["halos"], 1.6 * np.array(store["halos0"]), atol=1e-6), \
        "beaming raises the halo's opacities × 1.6 (bible § 6.3)"
    corner = {k: v[5, 5] for k, v in probes.items()}
    edge = np.array(m.ManimColor(st.EDGE).to_rgb()) * 255
    assert corner[6].max() <= 2, "Pointland is black"
    flooded = corner[int(round(3.9 * 30))]
    assert np.allclose(flooded, 0.85 * edge, atol=4), flooded  # EDGE at 0.85 over black
    assert corner[int(round(4.3 * 30))].max() <= 2, "cut back to the speck"
    # the core is 1 px across at this size, straddling the four middle pixels; with its halos
    # it lights them well above the halo's own level
    middle = probes[6][88:92, 158:162].max(axis=(0, 1))
    assert middle.min() >= 90, middle
    assert probes[6][90, 150].max() <= 40, "dark beyond the halos"
    assert abs(film.frame_count / 30 - 4.5) < 0.05


# ── library pass 2 ──────────────────────────────────────────────────────────────────────
@test
def monarch_seen() -> None:
    """`Monarch.seen()` (s20 LR4): one lustrous point, luminance 1.3, `EYE`; in a strip under
    `FOG_CLEAR` a bump two rays wide that no distance changes; nothing before it fades in."""
    from flatland import sight

    st.set_shot(st.POINT)
    king = pl.Monarch(np.array([3.0, 0.0, 0.0]))
    seen = king.seen()
    assert isinstance(seen, sight.Sightable) and len(seen.segments) == 0
    assert seen.points.shape == (1, 6)
    x, y, lum = seen.points[0, :3]
    assert close(x, 3.0) and close(y, 0.0) and close(lum, 1.3, 1e-9), seen.points
    eye_rgb = np.array(m.ManimColor(st.EYE).to_rgb())
    assert np.allclose(seen.points[0, 3:], eye_rgb)
    assert np.allclose(king.eye_point(), [3.0, 0.0, 0.0])
    assert np.allclose(king.centroid(), [3.0, 0.0, 0.0])
    gathered = sight.gather([king])
    assert len(gathered.points) == 1, "the strip's gather finds the Point like a figure"
    rows = {}
    for d in (2.0, 15.0):
        eye = np.array([3.0 - d, 0.0, 0.0])
        rows[d] = sight.luma(sight.cast(eye, 0.0, seen, fog=sight.FOG_CLEAR))
    near, far = rows[2.0], rows[15.0]
    assert np.allclose(near, far, atol=1e-9), "no distance changes it"
    # 0.85 × 1.3 saturates; dead ahead the Point lies between rays 239 and 240, so the two
    # rays either side of it read 0.93 (a Gaussian two rays wide at half height)
    assert near.max() > 0.9, near.max()
    lit = np.nonzero(near > 0.5)[0]
    assert len(lit) == 2 and abs(lit.mean() - (sight.RAYS - 1) / 2) <= 0.5, lit
    for halo in king.halos:  # beaming at 1.6 reads brighter in the Sightable
        halo.set_fill(opacity=halo.fill_opacity * 1.6)
    assert close(king.seen().points[0, 2], 1.3 * 1.6, 1e-6)
    king.core.set_fill(opacity=0.0)
    assert len(king.seen().points) == 0, "not seen before it fades in"


@test
def render_absorb_pulse_tinkle() -> None:
    """`absorb` brings rings in from the west edge into the Point, the halo stepping up at each;
    `pulse` and `tinkle` bump and flicker the halo and leave it where it was (s20 LR5, LR6)."""
    store: dict[str, object] = {}
    size = (320, 180)
    m.config.pixel_width, m.config.pixel_height = size
    probes: dict[int, np.ndarray] = {}
    want = {int(round(t * 30)) for t in (0.1, 0.9, 2.2, 2.9, 3.9, 5.25)}

    class Hymn(m.Scene):
        def construct(self) -> None:
            king = pl.Monarch()
            self.add(king)
            base = [h.fill_opacity for h in king.halos]
            store["base"] = base
            before = len(self.mobjects)
            west = [np.array([-2.0, y, 0.0]) for y in (0.5, 0.0, -0.5)]
            absorb = king.absorb(west, run_time=2.5, lag=0.5)
            store["absorb_time"] = absorb.run_time
            self.play(absorb)                                   # 0 to 2.5
            store["rings_gone"] = len(self.mobjects) == before
            store["after_absorb"] = [h.fill_opacity for h in king.halos]
            store["gain"] = king.gain
            pulse = king.pulse(count=6, run_time=3.0)
            store["pulse_time"] = pulse.run_time
            self.play(pulse)                                    # 2.5 to 5.5
            store["after_pulse"] = [h.fill_opacity for h in king.halos]
            self.play(king.tinkle(2.0))                         # 5.5 to 7.5
            store["after_tinkle"] = [h.fill_opacity for h in king.halos]

    def sink(frame: object) -> None:
        for k in range(frame.index, frame.index + frame.repeat):  # type: ignore[attr-defined]
            if k in want and k not in probes:
                px = np.frombuffer(frame.pixels(), np.uint8)  # type: ignore[attr-defined]
                probes[k] = px.reshape(size[1], size[0], 4)[:, :, :3].astype(int)

    pure: list[bool] = []
    original = m.Scene._pure_tweens

    def recorded(self, anim, alpha):  # noqa: ANN001, ANN202
        out = original(self, anim, alpha)
        pure.append(out is not None)
        return out

    m.Scene._pure_tweens = recorded
    try:
        film = point_scene(Hymn)().render(frames=sink)
    finally:
        m.Scene._pure_tweens = original
        m.config.pixel_width, m.config.pixel_height = 1920, 1080
    assert pure == [True, True, True], f"absorb, pulse and tinkle are pure tweens ({pure})"
    base = np.array(store["base"])
    assert close(store["absorb_time"], 2.5, 1e-9) and store["rings_gone"]
    assert np.allclose(store["after_absorb"], np.minimum(1.1 * base, 1.0), atol=1e-6)
    assert close(store["gain"], 1.1, 1e-9), "beam goes on from the absorbed level"
    assert close(store["pulse_time"], 3.0, 1e-9)
    assert np.allclose(store["after_pulse"], store["after_absorb"], atol=1e-6), "pulse returns"
    assert np.allclose(store["after_tinkle"], store["after_absorb"], atol=1e-6), "tinkle too"
    f = {k / 30: v for k, v in probes.items()}
    # a ring crossing the frame between the west edge and the Point at 0.9 s
    ring_band = f[0.9][60:120, 20:140].max()
    assert ring_band > 20, f"a ring is on its way in ({ring_band})"
    halo = (89, 165)  # just off the core: the halo's light
    assert f[2.9][halo].mean() > f[0.1][halo].mean(), "brighter after the rings came in"
    assert abs(film.frame_count / 30 - 7.5) < 0.05


@test
def absorb_then_beam_brightens() -> None:
    """s20.037 to s20.040 as the script writes them: `beam(1.6)`, then `absorb(west)` and
    `beam(1.8)` on the next cue: the halo rises at each ring and rises again with the beam
    (the Point is pleased, "to enhance Its happiness"), never dimming on the way."""
    store: dict[str, list[float]] = {"levels": [], "taken": []}
    phase = {"name": "levels"}

    class Pleased(m.Scene):
        def construct(self) -> None:
            king = pl.Monarch()
            self.add(king)
            self.play(king.beam(1.6))                                   # s20.037
            west = [np.array([-2.0, y, 0.0]) for y in (0.45, 0.0, -0.45)]
            absorb, beam = king.absorb(west, run_time=2.5, lag=0.5), king.beam(1.8)  # s20.040
            self.add_updater(lambda dt: store[phase["name"]].append(king._level()))
            self.play(absorb)
            self.play(beam)
            # a pulse taken over by a beam on a later cue that ends first: the beam holds
            # (`.animate` put the halo back at the pulse's peak when the pulse ended)
            phase["name"] = "taken"
            self.play(king.pulse(count=6, run_time=3.0),
                      m.Succession(m.Wait(1.0), king.beam(1.3, run_time=0.8)))
            store["taken"].append(king._level())

    point_scene(Pleased)().render()
    beamed = np.array(store["levels"])
    assert beamed[0] == min(beamed) and close(beamed[-1], 1.8, 1e-6), beamed[[0, -1]]
    assert (np.diff(beamed) > -1e-9).all(), "the halo never dims between the rings and the beam"
    assert close(store["taken"][-1], 1.3, 1e-6), f"the later beam holds ({store['taken'][-1]})"


@test
def returning_ring_round_the_monarch() -> None:
    """s20.029's ring that leaves the Point and comes back is `diagram.rings(..., returning=True)`
    (the diagram builder's); the Monarch passes for a figure there (`centroid`, `eye_point`)."""
    from flatland import diagram as dg

    store: dict[str, object] = {}

    class Back(m.Scene):
        def construct(self) -> None:
            king = pl.Monarch(np.array([0.5, 0.25, 0.0]))
            self.add(king)
            before = len(self.mobjects)
            ring = dg.rings(king, count=1, r1=1.5, run_time=1.6, returning=True)
            store["time"] = ring.run_time
            self.play(ring)
            store["gone"] = len(self.mobjects) == before

    film = point_scene(Back)().render()
    assert close(store["time"], 1.6) and store["gone"]
    assert abs(film.frame_count / 30 - 1.6) < 0.05



@test
def ring_back_is_the_returning_ring() -> None:
    """s20 LR5's `Monarch.ring_back(*, reach=1.5, run_time=1.6)`, as the script writes it: the
    returning ring of `diagram.rings`, its reach in proportion to the shot as `speak`'s."""
    store: dict[str, object] = {}

    class Back(m.Scene):
        def construct(self) -> None:
            king = pl.Monarch(np.array([0.5, 0.25, 0.0]))
            self.add(king)
            before = len(self.mobjects)
            ring = king.ring_back()
            store["time"] = ring.run_time
            self.play(ring)
            store["gone"] = len(self.mobjects) == before

    film = point_scene(Back)().render()
    assert close(store["time"], 1.6) and store["gone"]
    assert abs(film.frame_count / 30 - 1.6) < 0.05

@test
def monarch_keeps_size_through_flat_zoom() -> None:
    """s20 LR4's confirmation: through `FlatScene.zoom` and `shot` the Point stays the same
    size on screen (its restroke rescales its dots by the shot)."""
    import tempfile
    from pathlib import Path

    from flatland import music

    music.MISSING = "silent"
    music.CARRY_DIR = Path(tempfile.mkdtemp(prefix="flpoint"))
    from flatland.scene import FlatScene

    store: dict[str, float] = {}

    class Zoomed(FlatScene):
        background = st.POINT_VOID
        lift = 0.0
        start_width = st.POINT

        def construct(self) -> None:
            king = pl.Monarch(np.array([0.0, 0.0, 0.0]))
            self.add(king)
            store["start"] = radius(king.core) / st.shot().width
            self.play(self.zoom(2.0, np.zeros(3), run_time=1.0))
            store["zoomed"] = radius(king.core) / st.shot().width
            self.shot(np.zeros(3), 50.0)
            store["cut"] = radius(king.core) / st.shot().width

    Zoomed().render()
    assert close(store["zoomed"], store["start"], 1e-9), store
    assert close(store["cut"], store["start"], 1e-9), store
    st.set_shot(st.ROOM)


def main() -> int:
    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, err in RESULTS:
        print(f"{'ok  ' if ok else 'FAIL'} {name:<{width}}")
        if err:
            print(err)
    failed = sum(not ok for _, ok, _ in RESULTS)
    print(f"test_pointland: {len(RESULTS) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
