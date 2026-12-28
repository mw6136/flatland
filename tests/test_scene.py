"""Tests of flatland.scene: the base classes, the line cursor, cards at part joins, the camera,
the screen layer, breathing, labels and the dagger, the sight strip, the 3D bases.

Run: python tests/test_scene.py   (plain asserts; prints a summary, exits 1 on a failure)

Lines come from tests/lines/t01.json (three short lines: a title, a line of the Sphere's with
its label, a footnote), read by pointing `flatland.lines.LINES_DIR` at tests/lines; their audio
is synthesized once by Kokoro into tests/voice/ (beside this file, where ManimGX caches the
voices of the scenes it defines). Scenes render with `Scene().render()` and no output path:
frames are counted, not drawn. Missing score files play as silence (`FLATLAND_MISSING`'s
"silent"), and carry files go to a temporary folder.
"""

from __future__ import annotations

import math
import sys
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import manimgx as m  # noqa: E402

from flatland import lines as lines_mod  # noqa: E402
from flatland import music  # noqa: E402

lines_mod.LINES_DIR = ROOT / "tests" / "lines"
lines_mod.load.cache_clear()
music._title_texts.cache_clear()
music.MISSING = "silent"
music.CARRY_DIR = Path(tempfile.mkdtemp(prefix="flscene"))

from flatland import cards  # noqa: E402
from flatland import figures as fg  # noqa: E402
from flatland import style as st  # noqa: E402
from flatland.scene import (  # noqa: E402
    BREATH,
    CARD_CUES,
    FlatScene,
    LineScene,
    PointScene,
    PrologueScene,
    SpaceScene,
    TiltScene,
    card_cue,
)
from flatland.style import p  # noqa: E402

m.config.frame_rate = 30
m.config.simulation_rate = 30
RESULTS: list[tuple[str, bool, str]] = []
PURE: list[bool] = []  # what `_pure_tweens` decided for each play, while recording


def test(fn):
    t0 = time.perf_counter()
    try:
        fn()
        RESULTS.append((fn.__name__, True, f"{time.perf_counter() - t0:.2f} s"))
    except Exception:  # noqa: BLE001
        RESULTS.append((fn.__name__, False, traceback.format_exc(limit=6)))
    return fn


def close(a, b, tol=1e-6) -> bool:
    return bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=tol))


def record_purity(on: bool) -> None:
    """Record whether each play is computed in one batch (`_pure_tweens` not None)."""
    original = getattr(m.Scene, "_flat_original_pure", None)
    if original is None:
        original = m.Scene._pure_tweens
        m.Scene._flat_original_pure = original
    if on:
        def wrapped(self, anim, alpha):  # noqa: ANN001, ANN202
            out = original(self, anim, alpha)
            PURE.append(out is not None)
            return out

        m.Scene._pure_tweens = wrapped
    else:
        m.Scene._pure_tweens = original


# ── scenes ──────────────────────────────────────────────────────────────────────────────


class T01A(FlatScene):
    """The first part of t01: the card and its title, then the Sphere's labeled line."""

    section = "t01"
    start_width = st.ROOM
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        log.clear()
        log["rates"] = (m.config.frame_rate, m.config.simulation_rate)
        log["start"] = (self._frame_center().copy(), self._frame_width(), st.shot().width)
        log["screen0"] = list(self.screen.submobjects)
        try:
            self.line("t01.000")
        except ValueError as e:
            log["title_refused"] = str(e)
        try:
            self.line("t01.001")
        except ValueError as e:
            log["order_refused"] = str(e)
        self.part_open()
        log["after_open"] = (self.time, self._cursor, len(self.mobjects))
        log["card_sting"] = [e.name for e in self._score_state().events if e.op == "sting"]
        sphere = fg.make("hexagon", heading=np.pi / 2).move_to(p(-2.0, -0.5))
        self.add(sphere)
        before = (self._frame_center().copy(), self._frame_width())
        t0 = self.time
        speech = self.line("t01.001", sphere.animate.shift(p(0.5, 0.0)), speaker=sphere)
        log["line"] = (t0, self.time, float(speech.duration), before,
                       (self._frame_center().copy(), self._frame_width()))
        log["labels_left"] = [mob for mob in self.mobjects if isinstance(mob, m.Typst)]
        try:
            self.part_close()
        except ValueError as e:
            log["close_error"] = str(e)
        log["end_screen"] = list(self.screen.submobjects)
        log["lines_recorded"] = len(self._score_state().lines)


class T01B(FlatScene):
    """The second part of t01: the veil from the ground, then the footnote with its dagger."""

    section = "t01"
    start_width = st.ROOM
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        log.clear()
        sq = fg.character("square", heading=np.pi / 2).move_to(p(0.0, 0.0))
        self.add(sq)
        self.part_open()
        log["after_open"] = (self.time, list(self.screen.submobjects))
        seen = []

        original = self._dagger

        def spy():  # noqa: ANN202
            d = original()
            seen.append((d, d in self.screen.submobjects, d.get_center().copy(),
                         self._frame_center().copy(), self._frame_width()))
            return d

        self._dagger = spy
        self.line("t01.002", sq.turn_to(0.0))
        log["dagger"] = seen
        log["dagger_after"] = [d in self.screen.submobjects for d, *_ in seen]
        self.part_close()
        log["veil_top"] = [mob.z_index for mob in self.screen.submobjects]


class Camera2D(FlatScene):
    """No narration: cuts, zooms, pans, framing, following, the screen layer, breathing."""

    start_width = st.STREET
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        log.clear()
        sq = fg.character("square", heading=np.pi / 2).move_to(p(0.0, 0.0))
        house = __import__("flatland.world", fromlist=["House"]).House(p(6.0, 2.0))
        self.add(house, sq)
        marker = m.Dot(p(3.0, 2.0, 0.0), radius=0.05)
        self.add_to_screen(marker)  # screen units
        log["marker0"] = self._screen_pos(marker)
        self.beat(2.0)
        log["after_beat"] = (self._frame_center().copy(), self._frame_width())
        log["marker_beat"] = self._screen_pos(marker)
        self.play(self.zoom(st.ROOM, p(1.0, 0.5)))
        log["after_zoom"] = (self._frame_center().copy(), self._frame_width(), st.shot().width,
                             float(sq[1].stroke_width), float(house[1].stroke_width))
        log["marker_zoom"] = self._screen_pos(marker)
        self.play(self.pan(p(2.0, 1.0), run_time=1.5))
        log["after_pan"] = self._frame_center().copy()
        log["marker_pan"] = self._screen_pos(marker)
        self.shot(p(-5.0, 0.0), st.CLOSE)
        log["after_shot"] = (self._frame_center().copy(), self._frame_width(), st.shot().width,
                             float(sq[1].stroke_width))
        self.play(self.frame_on(sq, house, margin=1.0))
        log["after_frame_on"] = (self._frame_center().copy(), self._frame_width())
        self.follow(sq, lag=0.2)
        self.play(sq.walk_to(p(30.0, 0.0), speed=10.0))
        log["during_follow"] = (self._frame_center().copy(), self._frame_width(), sq.centroid().copy())
        self.wait(1.5)  # the frame catches up: the square ends at the dead zone's edge
        log["after_follow"] = (self._frame_center().copy(), self._frame_width(), sq.centroid().copy())
        self.unfollow()
        self.play(self.zoom(st.ROOM, p(0.0, 0.0), log=True, run_time=2.0))
        log["after_log_zoom"] = self._frame_width()
        try:
            self.add_to_screen(m.Dot(p(9.0, 0.0, 0.0)))
            log["outside"] = "accepted"
        except ValueError:
            log["outside"] = "refused"
        self.remove_from_screen(marker)
        log["marker_removed"] = marker not in self.screen.submobjects
        self.clear_shot(sq)
        log["cleared"] = ([mob for mob in self.mobjects], list(self.screen.submobjects))

    def _screen_pos(self, mob: m.Mobject) -> np.ndarray:
        """A screen member's position in screen units."""
        return (mob.get_center() - self._frame_center()) / (self._frame_height() / 8.0)


class Breathing(FlatScene):
    """Breaths: their sizes, their alternation, the pure plays."""

    start_width = st.ROOM
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        log.clear()
        sq = fg.character("square", heading=np.pi / 2).move_to(p(0.0, 0.0))
        self.add(sq)
        base = (self._frame_center().copy(), self._frame_width())
        poses = []
        for k in range(6):
            self.beat(4.0, sq.turn_by(0.3))
            poses.append((self._frame_center().copy(), self._frame_width()))
        log["base"] = base
        log["poses"] = poses
        lab = cards.speaker_label("King.")
        self.add(lab.move_to(p(2.0, 2.0)))
        PURE.clear()
        record_purity(True)
        self.beat(3.0, self._shown_for(lab, 3.0), sq.turn_by(0.2))
        record_purity(False)
        log["pure_label_beat"] = list(PURE)


class Tilt3D(TiltScene):
    """The 3D base: orientation, the ground as a child of the frame, tilt and flatten, zoom with
    the pinned screen layer."""

    start_width = st.ROOM
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        log.clear()
        cam = self.camera
        log["orient"] = (cam.get_phi(), cam.get_theta(), cam.get_focal_distance(), cam.get_zoom())
        log["ground_in_frame"] = self.ground in cam.frame.submobjects
        log["screen_pinned"] = self.screen in cam._fixed_in_frame
        sq = fg.character("square", heading=np.pi / 2).move_to(p(0.0, 0.0))
        self.add(sq)
        tag = m.Dot(p(-3.0, -2.0, 0.0), radius=0.05)
        self.add_to_screen(tag)
        log["tag0"] = tag.get_center().copy()
        self.play(self.zoom(st.CLOSE, p(0.5, 0.0)))
        log["after_zoom"] = (self._frame_width(), tag.get_center().copy(), self._frame_height(),
                             float(self.ground.width))
        self.play(self.tilt(55 * m.DEGREES, run_time=1.5))
        log["after_tilt"] = (cam.get_phi(), float(self._ground_cover.fill_opacity))
        self.play(self.flatten(run_time=1.0))
        log["after_flatten"] = (cam.get_phi(), float(self._ground_cover.fill_opacity),
                                cam.get_focal_distance())
        self.play(self.lift(sq, 2.0, run_time=1.0))
        log["after_lift"] = (self._frame_center().copy(), sq.centroid().copy(),
                             float(self.ground.get_center()[2]))
        self.play(self.cover(st.SPACE_VOID, 1.0, run_time=0.5))
        log["cover"] = float(self._cover_rect.fill_opacity)


class Space3D(SpaceScene):
    """Spaceland's base: background, rig, sheet; look_down, orbit."""

    start_width = st.ROOM
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        log.clear()
        log["bg"] = self.camera.background_color.to_hex()
        log["rig"] = (self.rig is not None, self.sheet in self.mobjects)
        self.play(self.tilt(50 * m.DEGREES, run_time=1.0), self.sheet.reveal(run_time=1.0))
        self.orbit(0.05)
        self.wait(1.0)
        theta = self.camera.get_theta()
        self.stop_orbit()
        self.play(self.look_down(p(1.0, 1.0), 6.0, run_time=1.5))
        log["after_look_down"] = (self.camera.get_phi(), theta, self._frame_height(),
                                  self._frame_center().copy())


class Line1D(LineScene):
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        log.clear()
        log["bg"] = (self.camera.background_color.to_hex(), self._frame_width(),
                     len(self.ground.submobjects))
        w = self.world
        log["world"] = (type(w).__name__, w is self.world, w in self.mobjects)
        self.add(w)
        self.beat(1.0)


class Point0D(PointScene):
    log: dict = {}

    def construct(self) -> None:
        type(self).log["bg"] = (self.camera.background_color.to_hex(), self._frame_width())
        self.beat(0.5)


class Prologue(PrologueScene):
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        log["bg"] = (self.camera.background_color.to_hex(), self.ground in self.camera.frame.submobjects)
        page = cards.page("half_title")
        self.add(page)
        self.play(self.become_ground(run_time=1.0))
        log["ground_pinned"] = [g for g in self.screen.submobjects if hasattr(g, "lift")]
        self.part_close(to="none")


class Sighted(FlatScene):
    start_width = st.ROOM
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        sq = fg.character("square", heading=np.pi / 2).move_to(p(0.0, -1.0))
        tri = fg.make("tradesman", heading=-np.pi / 2).move_to(p(0.0, 1.5))
        self.add(sq, tri)
        strip = self.sight(sq)
        log["attached"] = strip in self.screen_live.submobjects  # its updater draws it: live
        self.play(strip.show())
        self.play(tri.animate.shift(p(1.0, 0.0)), run_time=1.0)
        log["rows"] = float(np.max(strip.values))
        self.play(self.unsight())
        log["detached"] = strip not in self.screen_live.submobjects


class Quoted(FlatScene):
    start_width = st.ROOM
    log: dict = {}

    def construct(self) -> None:
        log = type(self).log
        fade = self.quote("\u201cOnce a Woman, always a Woman\u201d")
        q = self._quotes[-1]
        self.play(fade)
        self._pause(0.45, [q])  # a short pause: the fade-out is carried into the next play
        self._quotes.clear()
        log["carried"] = len(self._carry)
        self.beat(1.0)
        log["quote_gone"] = q not in self.mobjects
        blind = self.blind(True, run_time=0.5)
        self.play(blind)
        log["blind"] = float(self._blind.fill_opacity)
        self.play(self.background_to(st.POINT_VOID, run_time=0.5))
        log["bg"] = self.camera.background_color.to_hex()


# ── tests ───────────────────────────────────────────────────────────────────────────────


@test
def test_card_cues():
    assert card_cue("s04") == "card_flat" and card_cue("s09") == "card_color"
    assert card_cue("s13") == "card_line" and card_cue("s16") == "card_stranger"
    assert card_cue("s18") == "card_space" and card_cue("s20") == "card_point"
    assert card_cue("s22") == "card_late" and card_cue("s12b_part2_title") is None
    assert set(CARD_CUES) == set(range(1, 23))
    for name in set(CARD_CUES.values()):
        assert name in music.CUES and music.CUES[name].kind == "sting", name


@test
def test_first_part():
    film = T01A().render()
    log = T01A.log
    assert log["rates"] == (30, 30), log["rates"]
    c0, w0, s0 = log["start"]
    assert close(c0, [0, 0, 0]) and abs(w0 - st.ROOM) < 1e-6 and abs(s0 - st.ROOM) < 1e-6
    assert len(log["screen0"]) == 1, "the screen layer starts with the ground alone"
    assert "part_open" in log["title_refused"], log["title_refused"]
    assert "not the next line" in log["order_refused"], log["order_refused"]
    t_open, cursor, _ = log["after_open"]
    assert cursor == 1, "part_open speaks the title line"
    assert log["card_sting"] == ["card_flat"], log["card_sting"]
    t0, t1, dur, before, after = log["line"]
    assert t1 - t0 >= dur + 2.0 - 1e-6, "the line and its 2.0 s pause"
    # the breath: at most 1.5 % of the width in offset and in zoom
    (cb, wb), (ca, wa) = before, after
    assert np.linalg.norm((ca - cb)[:2]) <= BREATH["offset"][1] * wb + 1e-6
    assert abs(wa / wb - 1.0) <= BREATH["zoom"][1] + 1e-6
    assert np.linalg.norm((ca - cb)[:2]) > 1e-4, "the line breathed"
    assert not log["labels_left"], "the label is gone after its line"
    assert "close_error" not in log, log.get("close_error")
    assert log["lines_recorded"] == 2
    assert log["end_screen"][0] is not None and len(log["end_screen"]) >= 2, "the black veil"
    # the card's title line was read under the card: the film holds both speeches
    speeches = [c for c in film.clips if getattr(c.sound, "speaks", False)]
    assert [s.sound.text for s in speeches] == ["Section one. Of Tests.", "I am many Circles in one."]
    assert t_open > float(speeches[0].start) + float(speeches[0].sound.duration)


@test
def test_later_part():
    T01B().render()
    log = T01B.log
    t_open, screen = log["after_open"]
    assert abs(t_open - 0.6) < 1e-6, "a later part opens in 0.6 s"
    assert len(screen) == 1, "the veil is taken out after it fades"
    (d, inside, center, fc, fw), = log["dagger"]
    assert inside, "the dagger is in the screen layer while the footnote is read"
    k = fw / (8 * 16 / 9)
    rel = (center - fc) / k  # screen units
    assert rel[0] > 6.0 and rel[1] > 3.0, rel
    assert log["dagger_after"] == [False], "the dagger leaves the screen layer after the line"


@test
def test_part_close_refuses():
    class T01Short(FlatScene):
        section = "t01"
        part = "T01A"

        def construct(self) -> None:
            self.part_open(card="")
            self.part_close()

    try:
        T01Short().render()
    except ValueError as e:
        assert "t01.001" in str(e), e
    else:
        raise AssertionError("part_close accepted an unspoken line")


@test
def test_camera_2d():
    Camera2D().render()
    log = Camera2D.log
    m0 = log["marker0"]
    assert close(m0, [3.0, 2.0, 0.0], 1e-6), m0
    for key in ("marker_beat", "marker_zoom", "marker_pan"):
        assert close(log[key], m0, 1e-6), (key, log[key])
    c, w = log["after_beat"]
    assert abs(w / st.STREET - 1) <= BREATH["zoom"][1] + 1e-9
    c, w, shot, sq_w, house_w = log["after_zoom"]
    assert close(c, [1.0, 0.5, 0.0], 1e-6) and abs(w - st.ROOM) < 1e-6 and abs(shot - st.ROOM) < 1e-6
    room = st.Shot(st.ROOM)
    assert abs(sq_w - room.sw(room.level.edge)) < 1e-6, (sq_w, room.sw(room.level.edge))
    assert abs(house_w - room.sw(room.level.wall)) < 1e-6, (house_w, room.sw(room.level.wall))
    assert close(log["after_pan"], [2.0, 1.0, 0.0], 1e-6)
    c, w, shot, sq_w = log["after_shot"]
    close_ = st.Shot(st.CLOSE)
    assert close(c, [-5.0, 0.0, 0.0]) and abs(w - st.CLOSE) < 1e-9 and abs(shot - st.CLOSE) < 1e-9
    assert abs(sq_w - close_.sw(close_.level.edge)) < 1e-6
    c, w = log["after_frame_on"]
    assert w > 6.0, w
    c, w, sqc = log["during_follow"]
    assert c[0] > 10.0, ("the frame moved with the square", c)
    c, w, sqc = log["after_follow"]
    off = (sqc - c)[:2]
    assert abs(abs(off[0]) - 0.15 * w) < 0.05, ("the square rests at the dead zone's edge", off, w)
    assert abs(log["after_log_zoom"] - st.ROOM) < 1e-6
    assert log["outside"] == "refused"
    assert log["marker_removed"]
    mobs, screen = log["cleared"]
    assert len(screen) == 1, "clear_shot leaves the ground in the screen layer"
    assert len(mobs) == 3, mobs  # the frame, the live screen layer (empty), and the kept square


@test
def test_breathing():
    Breathing().render()
    log = Breathing.log
    (cb, wb), poses = log["base"], log["poses"]
    offsets = [np.linalg.norm((c - cb)[:2]) / wb for c, _ in poses]
    zooms = [w / wb - 1 for _, w in poses]
    assert max(offsets) <= BREATH["offset"][1] + 1e-9, offsets
    assert all(abs(z) <= BREATH["zoom"][1] + 1e-9 for z in zooms), zooms
    # out, home, out, home ...: every second breath returns to the base
    assert offsets[0] > 0.009 and offsets[1] < 1e-9 and offsets[2] > 0.009 and offsets[3] < 1e-9, offsets
    assert log["pure_label_beat"] == [True], ("a breath, a turn and a world label in one batch",
                                               log["pure_label_beat"])


@test
def test_tilt_scene():
    Tilt3D().render()
    log = Tilt3D.log
    phi, theta, focal, zoom = log["orient"]
    assert abs(phi) < 1e-9 and abs(theta + math.pi / 2) < 1e-9 and abs(focal - 60) < 1e-9 and zoom == 1
    assert log["ground_in_frame"] and log["screen_pinned"]
    w, tag, h, gw = log["after_zoom"]
    assert abs(w - st.CLOSE) < 1e-6
    # the pinned tag scales with the frame: drawn where it was, on screen
    assert close(tag / (h / 8.0), log["tag0"] / (st.ROOM * 9 / 16 / 8.0), 1e-6), (tag, log["tag0"])
    assert abs(gw - st.CLOSE) < 1e-6, "the ground spans the frame after the zoom"
    phi, cover = log["after_tilt"]
    assert abs(phi - 55 * m.DEGREES) < 1e-9 and abs(cover - 1.0) < 1e-9
    phi, cover, focal = log["after_flatten"]
    assert abs(phi) < 1e-9 and cover < 1e-9 and abs(focal - 60) < 1e-9
    fc, sqc, gz = log["after_lift"]
    assert abs(fc[2] - 2.0) < 1e-6 and abs(sqc[2] - 2.0) < 1e-6 and abs(gz) < 1e-6
    assert abs(log["cover"] - 1.0) < 1e-9


@test
def test_space_scene():
    Space3D().render()
    log = Space3D.log
    assert log["bg"].upper() == st.SPACE_VOID.to_hex().upper()
    assert log["rig"] == (True, True)
    phi, theta, h, c = log["after_look_down"]
    assert abs(phi) < 1e-9 and theta > -math.pi / 2 + 0.03, (phi, theta)
    assert abs(h - 6.0) < 1e-6 and close(c[:2], [1.0, 1.0]), (h, c)


@test
def test_line_and_point_scenes():
    Line1D().render()
    bg, w, ground_parts = Line1D.log["bg"]
    assert bg.upper() == st.LINE_VOID.to_hex().upper() and abs(w - st.LINE) < 1e-9 and ground_parts == 0
    assert Line1D.log["world"] == ("LineWorld", True, False)
    Point0D().render()
    bg, w = Point0D.log["bg"]
    assert bg.upper() == st.POINT_VOID.to_hex().upper() and abs(w - st.POINT) < 1e-9


@test
def test_prologue():
    Prologue().render()
    bg, ground = Prologue.log["bg"]
    assert bg.upper() == st.POINT_VOID.to_hex().upper() and not ground
    assert len(Prologue.log["ground_pinned"]) == 1


@test
def test_sight_strip():
    Sighted().render()
    log = Sighted.log
    assert log["attached"] and log["detached"]
    assert log["rows"] > 0.1, log["rows"]


@test
def test_quote_blind_background():
    Quoted().render()
    log = Quoted.log
    assert log["carried"] == 1 and log["quote_gone"]
    assert abs(log["blind"] - 1.0) < 1e-9
    assert log["bg"].upper() == st.POINT_VOID.to_hex().upper()


@test
def test_predict():
    times: dict = {}

    class T01P(FlatScene):
        section = "t01"
        part = "T01A"

        def construct(self) -> None:
            self.part_open(card="")
            times["predicted"] = self.predict("t01.001", "Circles")
            times["now"] = self.time
            self.line("t01.001")
            times["actual"] = self.word_time("Circles", line=-1)
            self.part_close(to="none")

    T01P().render()
    assert abs(times["predicted"] - times["actual"]) < 1e-6, times


# ── drawn: what shows on screen ─────────────────────────────────────────────────────────


def drawn(kind, times, size=(320, 180)):
    """Draw the frames of a scene at `times` (seconds), as (h, w, 3) int16 arrays."""
    w, h = size
    saved = (m.config.pixel_width, m.config.pixel_height)
    m.config.pixel_width, m.config.pixel_height = w, h
    want = {round(t * 30): t for t in times}
    out = {}

    def sink(frame):  # a held frame is sent once, shown `repeat` times
        hits = [k for k in want if frame.index <= k < frame.index + frame.repeat]
        if hits:
            img = np.frombuffer(frame.pixels(), np.uint8).reshape(h, w, 4)[..., :3].astype(np.int16)
            for k in hits:
                out[want[k]] = img

    try:
        kind().render(frames=sink)
    finally:
        m.config.pixel_width, m.config.pixel_height = saved
    return out


@test
def test_card_shows_during_title():
    class T01A(FlatScene):  # the same part as above, drawn: the card shows while its title is read
        section = "t01"
        start_width = st.ROOM

        def construct(self) -> None:
            self.part_open()
            type(self).end = self.time

    f = drawn(T01A, (0.0, 1.5, 3.0))
    band = (slice(90 - 8, 90 + 18), slice(60, 260))  # the title's line, at 320 x 180
    peaks = {t: int(img[band].max()) for t, img in f.items()}
    assert peaks[0.0] < 40, peaks
    assert peaks[1.5] > 170 and peaks[3.0] > 170, ("the card shows during the title line", peaks)


@test
def test_tilt_scene_flat_is_2d():
    """A TiltScene at phi 0 is the FlatScene to the pixel (bible § 8.3), through a zoom that
    restrokes and through breathing, the ground's lift included."""
    from flatland import world
    from flatland.scene import _Breath

    def stage(scene):
        scene._breath = _Breath(7)
        sq = fg.character("square", heading=np.pi / 2).move_to(p(1.0, 0.5))
        scene.add(world.House(p(-4.0, 1.0)), sq)
        scene.play(scene.zoom(st.HOUSE, p(-1.0, 0.5), run_time=1.0))
        scene.beat(1.0)

    class Flat(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            stage(self)

    class Tilted(TiltScene):
        start_width = st.ROOM

        def construct(self) -> None:
            stage(self)

    times = (0.0, 0.5, 1.0, 1.9)
    a, b = drawn(Flat, times), drawn(Tilted, times)
    for t in times:
        diff = int(np.abs(a[t] - b[t]).max())
        assert diff == 0, (t, diff)
    assert int(a[0.0][90, 160].max()) >= 16, "the lift shows at the middle"


@test
def test_integration_rules():
    """The integrator's rules: rain made with area=None follows the frame once added and keeps
    falling through a zoom (its restroke runs each frame);
    clear_shot stops rain that goes and keeps rain that stays; the ground is in the screen
    layer; LineScene builds its world; SpaceScene sizes its sheet; TiltScene guards fades."""
    from flatland import lineland, space, world

    log: dict = {}

    class Rainy(FlatScene):
        start_width = st.STREET
        start_center = (40.0, 20.0)

        def construct(self) -> None:
            log["ground_in_screen"] = self.ground in self.screen.submobjects
            rain = world.Rain(density=0.3)
            self.add(rain)
            log["frame_set"] = rain.frame is self.camera.frame
            x0, y0, x1, y1 = self.view_rect()
            log["rect"] = (x0, y0, x1, y1)
            log["seeded_here"] = bool(np.all((rain.x > x0 - 2) & (rain.x < x1 + 2)))
            rain.start()
            steps = []
            advance = rain._advance
            rain._advance = lambda dt: (steps.append(dt), advance(dt))  # count the frames it falls
            self.play(self.zoom(st.HOUSE, run_time=1.0))
            log["fell"] = len(steps)
            log["width"] = float(rain.stroke_width)
            other = world.Rain(area=(30, 10, 50, 30), density=0.2).start()
            self.add(other)
            self.clear_shot(rain)
            log["kept_runs"] = bool(rain.updaters)
            log["gone_stopped"] = not other.updaters and len(other.points) == 0

    Rainy().render()
    assert log["ground_in_screen"] and log["frame_set"] and log["seeded_here"], log
    assert log["fell"] >= 29, ("rain fell through the zoom, frame by frame", log["fell"])
    assert abs(log["width"] - st.Shot(st.HOUSE).sw(1.2)) < 1e-9, log["width"]
    assert log["kept_runs"] and log["gone_stopped"], log

    class Liney(LineScene):
        def construct(self) -> None:
            log["world"] = isinstance(self.world, lineland.LineWorld)
            log["line_shot"] = st.shot().width

    Liney().render()
    assert log["world"] and abs(log["line_shot"] - st.LINE) < 1e-9

    class Spacey(SpaceScene):
        start_width = 16.0

        def construct(self) -> None:
            log["sheet"] = (float(self.sheet.lit.width), float(self.sheet.lit.height))
            ball = space.pearl(p(0, 0, 1))
            try:
                self.play(m.FadeIn(ball))
            except space.TranslucentMeshError:
                log["fade_refused"] = True
            self.add(ball)

    Spacey().render()
    assert abs(log["sheet"][0] - 40.0) < 1e-6 and abs(log["sheet"][1] - 28.0) < 1e-6, log["sheet"]
    assert log.get("fade_refused"), "the guard refuses a fade of a mesh in 3D"


@test
def test_strip_shows_while_the_camera_breathes():
    """The sight strip is in the live screen layer, out of the frame's family: a breathing line
    (a frame tween) must not undo what its updater draws (it did: the strip went blank)."""
    from flatland import sight as sg

    info: dict = {}

    class StripLine(FlatScene):
        section = "t01"
        part = "T01A"
        start_width = st.ROOM

        def construct(self) -> None:
            self.part_open(card="")
            square = fg.character("square", heading=0.0).move_to(p(-3.0, -0.6))
            lady = fg.Woman(heading=np.pi / 2).move_to(p(2.6, -0.6))
            self.add(square, lady)
            strip = self.sight(square, world=[lady], fog=sg.FOG_STREET)
            info["live"] = strip in self.screen_live.submobjects and strip not in self.screen.submobjects
            info["start"] = self.time
            self.line("t01.001", strip.show(), cues=("many Circles",))
            info["end"] = self.time
            self.play(self.pan(p(-1.0, 0.0), run_time=1.0))
            info["band_y"] = float(strip.bands[2].get_center()[1] - self._frame_center()[1])
            info["frame_h"] = self._frame_height()
            self.part_close(to="none")

    StripLine().render()  # learn the line's times first
    assert info["live"], "the strip is in the live screen layer"
    rel = info["band_y"] / info["frame_h"]  # the strip rode the pan: still near the bottom
    assert -0.5 < rel < -0.4, rel
    t = info["end"] - 0.6
    f = drawn(StripLine, (t,), size=(480, 270))
    img = f[t]
    row = int(270 * (1 - 96 / 1080))  # the seen line's middle, 96 px above the master's bottom
    band = img[row - 6:row + 7, 210:270]
    assert int(band.max()) > 60, ("the strip's middle shows the Woman's side", int(band.max()))


@test
def test_dagger_clears_the_compass_and_short_labels_stay():
    """The dagger and the compass both want the top right corner (bible § 7.7, § 3.4): the
    dagger goes left of the compass. A labeled line shorter than 1.2 s keeps its label into
    its pause, and the part's timing is unchanged."""
    from flatland import world

    info: dict = {}

    class Corner(FlatScene):
        start_width = st.STREET
        start_center = (10.0, 5.0)

        def construct(self) -> None:
            compass = world.compass()
            self.add_to_screen(compass)
            dag = self._dagger()
            a, b = dag.get_corner(m.DL), dag.get_corner(m.UR)
            c, d = compass.get_corner(m.DL), compass.get_corner(m.UR)
            info["apart"] = b[0] < c[0] or a[0] > d[0] or b[1] < c[1] or a[1] > d[1]
            info["right_half"] = a[0] > self._frame_center()[0]
            self.wait(0.1)

    Corner().render()
    assert info["apart"] and info["right_half"], info


@test
def test_space_restroke():
    """space.py's stroked objects keep their widths on screen through a cut (bible § 11.1)."""
    from flatland import space

    st.set_shot(st.ROOM)
    cube, h = space.swept_cube(0.707)
    hyper, a = space.tesseract(1.0)
    room, close = st.Shot(st.ROOM), st.Shot(st.CLOSE)
    assert abs(cube.lid.stroke_width - room.sw(3.0)) < 1e-9
    cube.restroke(close)
    hyper.restroke(close)
    assert abs(cube.lid.stroke_width - close.sw(3.0)) < 1e-9
    assert abs(cube.floor.stroke_width - close.sw(1.5)) < 1e-9
    assert abs(hyper.edges.stroke_width - close.sw(2.0)) < 1e-9
    assert abs(hyper.edges.background_stroke_width - close.sw(7.0)) < 1e-9
    assert abs(hyper.corners.paint.stroke_width - 100 * close.u(5.0)) < 1e-9
    assert not hasattr(space.CardCube, "restroke") and not hasattr(space.Solids, "restroke")
    sheet = space.Sheet(width=600.0, height=400.0, town=(-300, -200, 300, 200))
    assert sheet.detail == "blocks"
    assert space.Sheet(width=40.0, height=28.0).detail == "plan"
    st.set_shot(st.ROOM)


# ── library pass 2 ──────────────────────────────────────────────────────────────────────


def _voice_dir(folder: str):
    """A `speech` that reads (never writes) a voice cache: film/voice holds every line of the
    book, so the sample section t02 can be spoken here without synthesizing."""
    from manimgx.audio import cached

    path = ROOT / folder

    def speech(self, text, voice=None):  # noqa: ANN001, ANN202
        return cached(voice, text, path)

    return speech


def _cached(section: str, folder: str) -> bool:
    """Whether every line of a test section is in a voice cache (so nothing is synthesized)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import render_film as rf

    book = lines_mod.load(section)
    return all((ROOT / folder / f"{rf.voice_stem(ln.speaker, ln.text)}.json").is_file()
               for ln in book.lines.values())


def cast_voice(speaker: str):  # noqa: ANN201
    from flatland import cast

    return cast.voice(speaker)


@test
def test_reverb_tail_rings_on():
    """docs/rulings.md 23b: a Sphere line holds the scene until its last word's end + 0.35 s;
    its tail is a plain sound at the head's end (no caption, no ducking, not recorded as
    speech); the mixed audio still holds the whole clip, sample for sample; and the part waits
    for the tail, so nothing is cut short."""
    from flatland.scene import HOLD, hold_time, split_speech

    log: dict = {}

    class Tail(FlatScene):
        section = "t01"
        part = "T01A"
        speech = _voice_dir("tests/voice")

        def construct(self) -> None:
            self.part_open(card="")
            log["t0"] = self.time
            log["head"] = self.line("t01.001", pause=0)
            log["t1"] = self.time
            log["recorded"] = self._score_state().lines[-1][1]
            self.part_close(to="none")
            log["closed"] = self.time

    film = Tail().render()
    full = Tail.speech(None, "I am many Circles in one.", cast_voice("sphere"))
    last = float(full.words[-1].end)
    held = log["t1"] - log["t0"]
    hold = round((last + HOLD) * 48_000) / 48_000
    assert abs(held - hold) < 1e-6, (held, hold)
    saved = float(full.duration) - held
    assert 1.3 < saved < 2.0, ("about 1.6 s less", saved)
    assert abs(hold_time(float(full.duration), last) - (last + HOLD)) < 1e-12
    head, tail, at = split_speech(full)
    assert abs(float(at) - hold) < 1e-12 and abs(float(tail.duration) - saved) < 1e-6
    # the clips: the head speaks (ducks, captions); the tail is a plain sound, marked
    speaking = [c for c in film.clips if getattr(c.sound, "speaks", False)]
    tails = [c for c in film.clips if getattr(c.sound, "voice_tail", False)]
    assert len(tails) == 1 and not tails[0].sound.speaks and type(tails[0].sound) is m.Sound
    sphere = speaking[-1]
    assert abs(float(sphere.start) - log["t0"]) < 1e-9 and abs(sphere.sound.duration - hold) < 1e-9
    assert float(tails[0].start) == float(sphere.start) + float(at), "the tail starts at the head's end"
    assert log["recorded"] is log["head"] and log["head"].duration == sphere.sound.duration
    texts = [c.text for c in film.captions()]
    assert texts[-1] == "I am many Circles in one." and len(texts) == 3, texts
    # the whole clip, sample for sample, in the mix (nothing else sounds there)
    track = film.soundtrack()
    a = round(log["t0"] * 48_000)
    clip = np.asarray(full.samples)
    seg = track[a:a + len(clip)]
    assert len(seg) == len(clip)
    assert float(np.abs(seg[:, 0] - clip[:, 0]).max()) < 1e-7 and float(np.abs(seg[:, 1] - clip[:, 0]).max()) < 1e-7
    # the tail is the room's decay (about -67 dB at the hold, falling): quiet, not silence
    assert float(np.abs(clip[round(hold * 48_000):]).max()) > 1e-4, "the tail is not digital silence"
    # the part held its last frame until the tail rang out: no sound cut short
    assert not film.cut(), film.cut()
    assert film.frame_count / 30 >= log["t0"] + float(full.duration) - 1e-9
    assert log["closed"] < log["t0"] + float(full.duration), "the tail rang on past part_close"


@test
def test_say_splits_the_tail_too():
    """FlatMixin.say (text outside the line files) holds the scene for the head alone as well."""
    log: dict = {}

    class Said(FlatScene):
        start_width = st.ROOM
        speech = _voice_dir("tests/voice")

        def construct(self) -> None:
            t0 = self.time
            head = self.say("I am [many Circles] in one.", m.Wait(0.2), voice=cast_voice("sphere"))
            log["held"], log["head"] = self.time - t0, head
            log["recorded"] = len(self._score_state().lines)

    film = Said().render()
    assert abs(log["held"] - float(log["head"].duration)) < 1e-9 and log["recorded"] == 1
    assert len([c for c in film.clips if getattr(c.sound, "voice_tail", False)]) == 1
    assert not film.cut()


@test
def test_sphere_lines_hold_about_1_6_s_less():
    """Over the voice cache's 178 Sphere lines (film/voice): the median line holds 1.6 s less
    than its clip (docs/rulings.md 23b: 6.2 min over the film's reverberant voices)."""
    import json

    import soundfile as sf

    from flatland.scene import hold_time

    sys.path.insert(0, str(ROOT / "tools"))
    import render_film as rf

    test_lines, lines_mod.LINES_DIR = lines_mod.LINES_DIR, ROOT / "film" / "lines"
    lines_mod.load.cache_clear()
    saved: dict[str, list[float]] = {}
    try:
        for section in rf.ORDER:
            for ln in lines_mod.load(section).lines.values():
                if ln.speaker not in ("sphere", "sphere_unseen", "point", "narrator"):
                    continue
                meta = ROOT / "film" / "voice" / f"{rf.voice_stem(ln.speaker, ln.text)}.json"
                if not meta.is_file():
                    continue
                data = json.loads(meta.read_text(encoding="utf-8"))
                length = sf.info(str(meta.with_suffix(data.get("suffix", ".flac")))).duration
                words = data.get("words") or []
                last = float(words[-1][2]) if words else None
                saved.setdefault(ln.speaker, []).append(length - hold_time(length, last))
    finally:
        lines_mod.LINES_DIR = test_lines
        lines_mod.load.cache_clear()
    if len(saved.get("sphere", [])) < 100:
        return  # the cache is not there (a fresh checkout): nothing to measure
    median = float(np.median(saved["sphere"]))
    assert 1.45 < median < 1.75, median
    assert min(saved["sphere"]) > 1.2, "every Sphere line rings on"
    assert max(saved["narrator"]) == 0.0, "no narrator line changes"
    assert float(np.median(saved["point"])) > 2.5, "the Point's room is the longest"


@test
def test_predict_and_time_of_count_the_hold():
    """predict and time_of count a reverberant line for its hold (ruling 23b): predicted before
    the Sphere's line (t02.005, sample section), "Two." lands where it is then spoken."""
    if not _cached("t02", "film/voice"):
        return
    times: dict = {}

    class Pred(FlatScene):
        section = "t02"
        part = "SampleA"
        speech = _voice_dir("film/voice")

        def construct(self) -> None:
            self.part_open(card="")
            self.lines_until("t02.004")
            times["predicted"] = self.predict("t02.006", "Two")
            times["time_of_before"] = self.time_of("t02.006", "Two", edge="end")
            self.line("t02.005")
            self.line("t02.006")
            times["actual"] = self.word_time("Two", line=-1)
            times["time_of_after"] = self.time_of("t02.006", "Two", edge="end")
            times["spoken_end"] = self.word_time("Two", edge="end", line=-1)
            times["sphere_line"] = self.time_of("t02.005")
            self.part_close(to="none")

    Pred().render()
    assert abs(times["predicted"] - times["actual"]) < 1e-6, times
    assert abs(times["time_of_before"] - times["spoken_end"]) < 1e-6, times
    assert abs(times["time_of_after"] - times["spoken_end"]) < 1e-9, times


@test
def test_live_layer_follows_two_moves_in_one_play():
    """Known limit of pass 1, fixed: a zoom and a pan in one play (two frame moves) carry the live
    screen layer exactly as the static one (both end where they started on screen)."""
    log: dict = {}

    class Live(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            static = m.Dot(p(3.0, 2.0, 0.0), radius=0.05)
            live = m.Dot(p(-3.0, -2.0, 0.0), radius=0.05)
            self.add_to_screen(static)
            self.add_to_screen(live, live=True)
            k0 = self._frame_height() / 8.0
            log["live0"] = (live.get_center() - self._frame_center()) / k0
            log["static0"] = (static.get_center() - self._frame_center()) / k0
            self.play(self.zoom(st.CLOSE, p(1.0, 0.5), run_time=1.0),
                      self.pan(p(-2.0, 1.0), run_time=1.0))
            k = self._frame_height() / 8.0
            log["live1"] = (live.get_center() - self._frame_center()) / k
            log["static1"] = (static.get_center() - self._frame_center()) / k
            log["live_r"] = float(live.width) / k
            log["frame"] = (self._frame_center().copy(), self._frame_width())

    Live().render()
    assert close(log["static1"], log["static0"], 1e-6), (log["static0"], log["static1"])
    assert close(log["live1"], log["live0"], 1e-6), (log["live0"], log["live1"])
    assert abs(log["live_r"] - 0.1) < 1e-6, log["live_r"]


@test
def test_members_added_before_part_open_fade_in():
    """Known limit of pass 1, fixed: a later part's veil lies over screen-layer members added
    before part_open (the compass, z 22), so they fade in with the world; part_close's ground
    veil covers them too."""
    from flatland import world

    info: dict = {}

    class Early(FlatScene):
        section = "t01"
        part = "T01B"
        start_width = st.ROOM

        def construct(self) -> None:
            compass = world.compass()
            self.add_to_screen(compass)
            info["compass_z"] = max(x.z_index for x in compass.family_members_with_points())
            original = self._ground_veil

            def spy(opacity):  # noqa: ANN001, ANN202
                v = original(opacity)
                info.setdefault("veils", []).append(max(x.z_index for x in v.family_members_with_points()))
                return v

            self._ground_veil = spy
            self.part_open()
            self.line("t01.002")
            self.part_close(to="ground")

    Early().render()
    zc = info["compass_z"]
    assert len(info["veils"]) == 2 and all(z > zc for z in info["veils"]), info

    class Drawn(Early):
        pass

    f = drawn(Drawn, (0.0, 1.0))
    # the compass's place: the top right corner of the screen layer, at 320 x 180
    corner = (slice(5, 45), slice(270, 318))
    assert int(f[0.0][corner].max()) < 40, ("under the veil at first", int(f[0.0][corner].max()))
    assert int(f[1.0][corner].max()) > 60, ("shown once the world has faded in", int(f[1.0][corner].max()))


@test
def test_part_veils_keep_the_grounds_flat_color():
    """A part whose ground was faded to a flat color before part_open (S20B opens in the Vacuum:
    `self.ground.fade_to(st.POINT_VOID, run_time=0)`) opens from that color, not from the lit
    ground; part_close fades to it too."""
    from flatland import world

    if not callable(getattr(world.Ground, "fade_to", None)):
        return  # the world builder's Ground.fade_to is not there yet

    class Vacuum(FlatScene):
        section = "t01"
        part = "T01B"
        start_width = st.ROOM

        def construct(self) -> None:
            self.ground.fade_to(st.POINT_VOID, run_time=0)
            self.part_open()
            self.line("t01.002")
            self.part_close(to="ground")

    f = drawn(Vacuum, (0.0, 0.3))
    centre = (slice(80, 100), slice(150, 170))  # the lift's brightest place, at 320 x 180
    assert int(f[0.0][centre].max()) <= 2, ("black from the first frame", int(f[0.0][centre].max()))
    assert int(f[0.3][centre].max()) <= 2, int(f[0.3][centre].max())


@test
def test_quote_with_a_shot_and_40_characters():
    """FlatMixin.quote(shot=) sizes the quotation for the shot it is read in; more than two lines
    of 40 characters is refused (bible § 7.7)."""
    log: dict = {}

    class Q(FlatScene):
        start_width = st.HOUSE

        def construct(self) -> None:
            self.quote("like the image of a half-grasped, tantalizing dream",
                       shot=st.Shot(st.ROOM), at=p(0.0, 2.0))
            q = self._quotes[-1]
            log["rows"] = len(q)
            log["height"] = float(q[0].height)
            ref = cards.quotation("like the image of a half-grasped, tantalizing dream",
                                  shot=st.Shot(st.ROOM))
            log["ref"] = float(ref[0].height)
            try:
                self.quote(" ".join(["Flatland"] * 12), width=40.0)
                log["long"] = "accepted"
            except ValueError:
                log["long"] = "refused"
            self._quotes.clear()
            self.wait(0.1)

    Q().render()
    assert log["rows"] == 2 and abs(log["height"] - log["ref"]) < 1e-9, log
    assert log["long"] == "refused"


@test
def test_part_open_card_choices():
    """part_open(card=None) stings the section's phrase, card="" none, a named card that one, and a
    phrase already stung at that moment is not doubled."""
    stung: dict = {}

    def make(card, pre):  # noqa: ANN001, ANN202
        class Opened(FlatScene):
            section = "t01"
            part = "T01A"

            def construct(self) -> None:
                if pre:
                    self.sting("card_line")
                self.part_open(card=card)
                stung[(card, pre)] = [e.name for e in self._score_state().events if e.op == "sting"]
                self.line("t01.001")
                self.part_close(to="none")

        return Opened

    for card, pre in ((None, False), ("", False), ("card_space", False), (None, True)):
        make(card, pre)().render()
    assert stung[(None, False)] == ["card_flat"]
    assert stung[("", False)] == []
    assert stung[("card_space", False)] == ["card_space"]
    assert stung[(None, True)] == ["card_line"], stung


@test
def test_blind_and_background_in_3d():
    """blind() fades the plan out under the strip (z 19) and back; background_to works in a
    TiltScene too (the camera reads it every frame)."""
    log: dict = {}

    class B(TiltScene):
        start_width = st.ROOM

        def construct(self) -> None:
            self.play(self.blind(True, run_time=0.3))
            log["on"] = (float(self._blind.fill_opacity), self._blind.z_index)
            self.play(self.blind(False, run_time=0.3))
            log["off"] = float(self._blind.fill_opacity)
            self.play(self.background_to(st.POINT_VOID, run_time=0.3))
            log["bg"] = self.camera.background_color.to_hex()

    B().render()
    assert log["on"] == (1.0, st.Z.STRIP_BACK - 1) and log["off"] == 0.0, log
    assert log["bg"].upper() == st.POINT_VOID.to_hex().upper()


@test
def test_zoom_pan_rates_and_log():
    """pan(rate_func=) and zoom(rate_func=, log=True): the frame follows the easing given; a log
    zoom is at the geometric mean of its widths halfway (×2 per equal step of time)."""
    log: dict = {"w": [], "x": []}

    class Rates(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            self.add_updater(lambda dt: log["w"].append((self.time, self._frame_width())))
            self.play(self.zoom(st.ROOM / 4, run_time=1.2, log=True, rate_func=m.linear))
            self.updaters.clear()
            self.add_updater(lambda dt: log["x"].append((self.time, self._frame_center()[0])))
            self.play(self.pan(p(2.0, 0.0), run_time=1.0, rate_func=m.rush_into))

    Rates().render()
    mid = [w for t, w in log["w"] if abs(t - 0.6) < 1e-6]
    assert mid and abs(mid[0] - st.ROOM / 2) < 1e-6, ("the geometric mean halfway", mid)
    xs = [(t, x) for t, x in log["x"]]
    t0 = xs[0][0]
    half = [x for t, x in xs if abs(t - (t0 + 0.5)) < 1e-6]
    assert half and abs(half[0] - (-0.0 + 2.0 * m.rush_into(0.5))) < 1e-6, half


@test
def test_cut_to():
    """TiltScene.cut_to: a statement takes effect at once (before the next play: the first
    frame shows it); played on a cue it lands on the first frame after the cue begins; the
    width is the visible width (ruling 26), the pinned screen layer and the styled strokes
    follow it; the line does not breathe."""
    log: dict = {}

    class Cut(TiltScene):
        start_width = st.ROOM

        def construct(self) -> None:
            sq = fg.character("square", heading=np.pi / 2).move_to(p(0.0, 0.0))
            self.add(sq)
            tag = m.Dot(p(-3.0, -2.0, 0.0), radius=0.05)
            self.add_to_screen(tag)
            self.cut_to(phi=45 * m.DEGREES, theta=-120 * m.DEGREES, focal=18.0,
                        frame_center=p(2.0, 1.0, 3.0), width=st.CLOSE)
            log["pending"] = len(self._pending)
            self.wait(0.2)
            cam = self.camera
            log["after"] = (cam.get_phi(), cam.get_theta(), cam.get_focal_distance(),
                            self._frame_center().copy(), self._frame_width(), st.shot().width,
                            float(sq[1].stroke_width), float(tag.width), cam.get_zoom())
            seen: list = []
            self.add_updater(lambda dt: seen.append((self.time, cam.get_phi(), self._frame_width())))
            t0 = self.time
            self.beat(1.0, self.cut_to(phi=0.0, theta=-90 * m.DEGREES, focal=60.0, width=st.ROOM))
            self.updaters.clear()
            log["seen"] = (t0, seen)
            log["back"] = (cam.get_phi(), self._frame_width(), float(sq[1].stroke_width))

    Cut().render()
    pending, (phi, theta, focal, c, w, shot, sw, tag_w, zoom) = log["pending"], log["after"]
    assert pending == 1
    assert abs(phi - 45 * m.DEGREES) < 1e-9 and abs(theta + 120 * m.DEGREES) < 1e-9 and abs(focal - 18) < 1e-9
    assert close(c, [2.0, 1.0, 3.0]) and abs(w - st.CLOSE) < 1e-9 and abs(shot - st.CLOSE) < 1e-9
    close_shot = st.Shot(st.CLOSE)
    assert abs(sw - close_shot.sw(close_shot.level.edge)) < 1e-9, "restroked for the new width"
    assert abs(tag_w / (st.CLOSE * 9 / 16 / 8) - 0.1) < 1e-6, "the pinned layer scaled with the frame"
    assert zoom == 1, "the zoom tracker stays at 1 (ruling 26)"
    t0, seen = log["seen"]
    first = [s for s in seen if s[0] > t0 - 1e-9]
    assert first[0][1] > 0.5 and first[1][1] == 0.0, ("the cut lands on the first frame after", first[:3])
    phi, w, sw = log["back"]
    room = st.Shot(st.ROOM)
    assert phi == 0.0 and abs(w - st.ROOM) < 1e-9 and abs(sw - room.sw(room.level.edge)) < 1e-9


@test
def test_flat_preview():
    """TiltScene.flat_preview (and FLATLAND_FLAT=1) builds the scene in 2D for manimgx inspect:
    the camera is 2D, tilt/flatten/lift are waits of their run times, and the frames are the
    FlatScene's to the pixel."""
    import os

    from flatland import world
    from flatland.scene import _Breath

    def stage(scene):  # noqa: ANN001, ANN202
        scene._breath = _Breath(11)
        sq = fg.character("square", heading=np.pi / 2).move_to(p(1.0, 0.5))
        scene.add(world.House(p(-4.0, 1.0)), sq)
        if isinstance(scene, TiltScene):
            scene.play(scene.tilt(50 * m.DEGREES, run_time=0.5))
            scene.play(scene.lift(sq, 2.0, run_time=0.5), scene.flatten(run_time=0.5))
        else:
            scene.wait(0.5)
            scene.wait(0.5)
        scene.beat(1.0)

    class Flat(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            stage(self)

    info: dict = {}

    class Preview(TiltScene):
        start_width = st.ROOM
        flat_preview = True

        def construct(self) -> None:
            info["three_d"] = (self.three_d, self.camera.three_d, self.is_flat_preview)
            stage(self)
            info["time"] = self.time

    times = (0.2, 0.7, 1.5)
    a, b = drawn(Flat, times), drawn(Preview, times)
    for t in times:
        assert int(np.abs(a[t] - b[t]).max()) == 0, t
    assert info["three_d"] == (False, False, True) and abs(info["time"] - 2.0) < 1e-6, info

    class ByEnv(TiltScene):
        def construct(self) -> None:
            info["env"] = self.three_d
            self.wait(0.1)

    os.environ["FLATLAND_FLAT"] = "1"
    try:
        ByEnv().render()
    finally:
        del os.environ["FLATLAND_FLAT"]
    ByEnv().render()
    assert info["env"] is True and ByEnv.flat_wanted() is False
    os.environ["FLATLAND_FLAT"] = "1"
    try:
        assert ByEnv.flat_wanted() is True
    finally:
        del os.environ["FLATLAND_FLAT"]


@test
def test_ground_follows_a_flat_tiltscene():
    """#41 / s17 LR4: a TiltScene at phi 0 keeps its ground under the frame through a ×40 zoom (S17
    zooms from CLOSE to 190 u before it tilts) and a pan: the lift never shows its edge."""
    log: dict = {}

    class Wide(TiltScene):
        start_width = st.CLOSE

        def construct(self) -> None:
            self.play(self.zoom(19.2, run_time=1.2))
            self.play(self.zoom(76.8, run_time=1.2))
            self.play(self.zoom(190.0, p(30.0, 10.0), run_time=1.5))
            self.play(self.pan(p(60.0, 20.0), run_time=2.0))
            g = self.ground
            log["ground"] = (float(g.width), float(g.height), g.get_center().copy())
            log["frame"] = (self._frame_width(), self._frame_height(), self._frame_center().copy())

    Wide().render()
    (gw, gh, gc), (fw, fh, fc) = log["ground"], log["frame"]
    assert abs(gw - fw) < 1e-6 and abs(gh - fh) < 1e-6 and close(gc[:2], fc[:2], 1e-6), log


@test
def test_a_pan_waiting_for_its_cue_keeps_the_ground():
    """A play whose pan waits behind its cue, as `line` builds it (Succession(Wait, pan)), keeps
    the static screen layer in place until the pan begins once `_frame_by_frame` is in it: the
    ground's lift shows as it did before the play. Computed at once, ManimGX laid the layer out
    at the pan's end from the play's start (the final render's s04.017, s10.053b, s11.022a)."""

    def scene(fixed: bool):  # noqa: ANN202
        class Waiting(FlatScene):
            start_width = st.ROOM

            def construct(self) -> None:
                self.play(m.Wait(0.5))
                parts = [m.Wait(2.0), m.Succession(m.Wait(1.0), self.pan(p(3.0, 0.0), run_time=1.0))]
                if fixed:
                    parts.append(self._frame_by_frame(2.0))
                self.play(m.AnimationGroup(*parts))

        return Waiting

    times = (0.2, 0.6, 1.0, 1.4)  # before the play; in it, while the pan waits (it begins at 1.5)
    fixed = drawn(scene(True), times)
    moved = {t: int(np.abs(fixed[t] - fixed[0.2]).max()) for t in times[1:]}
    assert max(moved.values()) <= 2, ("the ground moved before the pan began", moved)
    broken = drawn(scene(False), times)
    shown = {t: int(np.abs(broken[t] - broken[0.2]).max()) for t in times[1:]}
    print(f"  computed at once, the waiting pan moves the ground by up to {max(shown.values())} "
          "levels before it begins (ManimGX's pure path)", flush=True)


@test
def test_cover_order_and_cut():
    """TiltScene.cover lies at z 19: it hides the world, and screen-layer members over the strip's
    backing (a label at HUD 22) draw over it whether added before or after (s17 LR6); a cover
    with run_time=0 written as a statement lands at once."""
    def make(label_first):  # noqa: ANN001, ANN202
        class Covered(TiltScene):
            start_width = st.ROOM

            def construct(self) -> None:
                self.add(fg.character("square", heading=np.pi / 2).move_to(p(0.0, 0.0)))
                lab = m.Rectangle(width=3.0, height=1.5, stroke_width=0).set_fill(m.WHITE, opacity=1.0)
                lab.set_z_index(st.Z.HUD).move_to(p(-4.0, 2.0))
                if label_first:
                    self.add_to_screen(lab)
                self.cover(st.POINT_VOID, 1.0, run_time=0)  # a statement: a cut at once
                if not label_first:
                    self.add_to_screen(lab)
                self.wait(0.5)

        return Covered

    x, y = int((-4 / (8 * 16 / 9) + 0.5) * 320), int((0.5 - 2 / 8) * 180)
    for first in (True, False):
        img = drawn(make(first), (0.2,))[0.2]
        assert int(img[90, 160].max()) < 5, "the cover hides the world"
        assert int(img[y, x].max()) > 250, ("the label over the cover", first)


@test
def test_drift_through_lines():
    """FlatMixin.drift moves a mobject at a constant velocity through plays and pauses, exactly
    velocity × duration, then stops by itself; stop_drift ends one early."""
    log: dict = {}

    class Drift(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            dot = m.Dot(p(0.0, 0.0, 0.0))
            other = m.Dot(p(0.0, 1.0, 0.0))
            self.add(dot, other)
            self.beat(0.5, self.drift(dot, np.array([1.0, 0.5, 0.0]), duration=2.0),
                      self.drift(other, np.array([-1.0, 0.0, 0.0]), duration=5.0))
            self.wait(0.75)
            log["mid"] = dot.get_center().copy()
            self.beat(1.0)
            self.stop_drift(other)
            log["other_stop"] = other.get_center().copy()
            self.wait(1.5)
            log["end"] = (dot.get_center().copy(), list(dot.updaters), other.get_center().copy(),
                          list(other.updaters))

    Drift().render()
    assert close(log["mid"], [1.25, 0.625, 0.0], 1e-9), log["mid"]
    end, ups, other, other_ups = log["end"]
    assert close(end, [2.0, 1.0, 0.0], 1e-9) and not ups, (end, ups)
    assert close(other, log["other_stop"]) and not other_ups and abs(other[0] + 2.25) < 1e-9, other


@test
def test_cut_now():
    """FlatMixin.cut_now: a hard cut on a word; the fading out and in land on the first frame after
    the cue begins (style.HARD), and every attached strip is detached at that frame."""
    log: dict = {}

    class Cut(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            a = fg.character("square", heading=np.pi / 2).move_to(p(-2.0, 0.0))
            b = fg.make("pentagon", heading=np.pi / 2).move_to(p(2.0, 0.0))
            seen_by = fg.make("tradesman", heading=-np.pi / 2).move_to(p(-2.0, 2.0))
            self.add(a, seen_by)
            strip = self.sight(a, world=[seen_by])
            self.play(strip.show(run_time=0.3))
            samples: list = []
            self.add_updater(lambda dt: samples.append((self.time, a in self.mobjects or
                                                         float(a[1].stroke_opacity) > 0,
                                                         strip in self.screen_live.submobjects)))
            t0 = self.time
            self.beat(1.0, self.cut_now(a, strip, fade_in=[b]))
            self.updaters.clear()
            log["t0"], log["samples"] = t0, samples
            log["after"] = (a in self.mobjects, b in self.mobjects, strip in self.screen_live.submobjects,
                            bool(strip.bands.updaters), self._strip)

    Cut().render()
    a_in, b_in, strip_in, strip_ticking, row0 = log["after"]
    assert not a_in and b_in and not strip_in and not strip_ticking and row0 is None, log["after"]
    first = [s for s in log["samples"] if s[0] > log["t0"] - 1e-9]
    assert first[0][2] is True and first[1][2] is False, ("the strip goes on the frame after", first[:3])


@test
def test_two_rows_bookkeeping():
    """sight(row=): a new strip in a row replaces a hidden one at once and lets a showing one hide
    by itself; unsight() hides every attached strip. (row=1 itself needs SightStrip(row=), #52.)"""
    log: dict = {}

    class Rows(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            sq = fg.character("square", heading=np.pi / 2).move_to(p(0.0, -1.0))
            tri = fg.make("tradesman", heading=-np.pi / 2).move_to(p(0.0, 1.5))
            self.add(sq, tri)
            hidden = self.sight(sq, world=[tri])
            again = self.sight(sq, world=[tri])  # the hidden one goes at once
            log["replaced"] = (hidden not in self.screen_live.submobjects,
                               again in self.screen_live.submobjects)
            self.play(again.show(run_time=0.3))
            newer = self.sight(tri, world=[sq])  # the showing one stays, to hide by itself
            log["kept"] = again in self.screen_live.submobjects and again in self._old_strips
            try:
                upper = self.sight(tri, world=[sq], row=1)
                log["row1"] = upper.screen_live
            except TypeError as error:
                log["row1"] = str(error)
                upper = None
            self.play(newer.show(run_time=0.3), *([upper.show(run_time=0.3)] if upper else []))
            log["both"] = (upper is None or (upper in self.screen_live.submobjects
                                             and newer in self.screen_live.submobjects
                                             and self._strips == {0: newer, 1: upper}))
            if upper is not None:  # the upper strip lies 144 px above the lower one
                k = self._frame_height() / 8.0
                dy = (upper.bands[2].get_center()[1] - newer.bands[2].get_center()[1]) / k
                log["dy_px"] = dy * 1080 / 8
            self.play(self.unsight())
            log["after"] = [s for s in self.screen_live.submobjects]

    Rows().render()
    assert log["replaced"] == (True, True) and log["kept"], log
    assert log["row1"] is True or "SightStrip(..., row=)" in str(log["row1"]), log["row1"]
    assert log["both"], "two rows attached and showing at once"
    if "dy_px" in log:
        assert abs(log["dy_px"] - 144.0) < 1.0, log["dy_px"]
    assert log["after"] == [], log["after"]


@test
def test_labels_in_3d():
    """Speaker labels (s16 #5, s17, s18, s19 LR18): in a SpaceScene a labeled line with
    speaker=None puts its label in the screen layer's lower left, above the strip zone; in a
    tilted TiltScene too, even with a speaker; at phi 0 a TiltScene puts it beside the speaker."""
    seen: dict = {}

    def scene(base, tilt, speaker):  # noqa: ANN001, ANN202
        class Labeled(base):
            section = "t01"
            part = "T01A"
            start_width = st.ROOM

            def construct(self) -> None:
                self.part_open(card="")
                fig = fg.make("hexagon", heading=np.pi / 2).move_to(p(-2.0, -0.5))
                self.add(fig)
                if tilt:
                    self.play(self.tilt(50 * m.DEGREES, run_time=0.5))
                original = self._label

                def spy(ln, spk, at):  # noqa: ANN001, ANN202
                    mob, on_screen = original(ln, spk, at)
                    k = self._screen_k()
                    c = mob.get_center() / k if self._3d else (mob.get_center() - self._frame_center()) / k
                    seen[(base.__name__, tilt, speaker)] = (on_screen, c, mob.get_bottom()[1] / k if self._3d else None)
                    return mob, on_screen

                self._label = spy
                self.line("t01.001", speaker=fig if speaker else None)
                self.part_close(to="none")

        return Labeled

    for base, tilt, speaker in ((SpaceScene, False, False), (TiltScene, True, True), (TiltScene, False, True)):
        scene(base, tilt, speaker)().render()
    on, c, bottom = seen[("SpaceScene", False, False)]
    # lower left: its baseline 200 px above the bottom, just over the strip zone (bible § 7.7)
    assert on and c[0] < -5.0 and c[1] < -2.0 and abs(bottom - (-4.0 + 200 * 8 / 1080)) < 0.02, (c, bottom)
    on, c, _ = seen[("TiltScene", True, True)]
    assert on and c[0] < -5.0 and c[1] < -2.0, c
    on, c, _ = seen[("TiltScene", False, True)]
    assert not on, "beside the speaker at phi 0"


@test
def test_space_scene_sheet_attributes_and_bloom():
    """SpaceScene.sheet_center (default start_center) and sheet_overlay (the town again at "plan"
    over a "blocks" sheet); bloom_to tweens the camera's bloom from what it is when it begins."""
    log: dict = {}

    class Sheeted(SpaceScene):
        start_width = 40.0
        start_center = (-417.6, 179.6)
        sheet_size = (1600.0, 1100.0)
        sheet_center = (-100.0, -50.0)
        sheet_town = (-800, -500, 600, 400)
        sheet_detail = "blocks"
        sheet_overlay = (-160, -120, 160, 120)

        def construct(self) -> None:
            log["sheet"] = (self.sheet.lit.get_center().copy(), float(self.sheet.lit.width), self.sheet.detail)
            ov = self.overlay
            log["overlay"] = (ov is not None and ov in self.sheet.drawing.submobjects,
                              ov.get_corner(m.DL).copy() if ov is not None else None,
                              ov.get_corner(m.UR).copy() if ov is not None else None)
            seen: list = []
            self.add_updater(lambda dt: seen.append(float(self.camera.bloom)))
            log["b0"] = float(self.camera.bloom)
            self.play(self.bloom_to(0.12, run_time=1.0))
            log["bloom"] = (seen, float(self.camera.bloom))
            self.updaters.clear()

    class Default(SpaceScene):
        start_width = 16.0
        start_center = (3.0, 4.0)

        def construct(self) -> None:
            log["default"] = (self.sheet.lit.get_center().copy(), self.overlay)
            self.wait(0.1)

    Sheeted().render()
    Default().render()
    c, w, detail = log["sheet"]
    assert close(c[:2], [-100.0, -50.0]) and abs(w - 1600.0) < 1e-6 and detail == "blocks", log["sheet"]
    inside, lo, hi = log["overlay"]
    assert inside and lo[0] >= -160 - 7 and hi[0] <= 160 + 7 and lo[1] >= -120 - 7 and hi[1] <= 120 + 7, log["overlay"]
    dc, dov = log["default"]
    assert close(dc[:2], [3.0, 4.0]) and dov is None
    seen, final = log["bloom"]
    assert abs(log["b0"] - 0.05) < 1e-9 and abs(final - 0.12) < 1e-9, (log["b0"], final)
    assert min(seen) >= 0.05 - 1e-9 and any(0.06 < s < 0.11 for s in seen), seen


@test
def test_space_scene_lands_as_a_flat_scene():
    """SpaceScene.land(center, width): after a tilt into Space, the frames are a FlatScene's shot at
    that center and width, to the pixel (s19 LR15: S20A opens on the same study)."""
    from flatland import world
    from flatland.scene import _Breath

    center = p(5.0, 2.0)

    def furnish(scene):  # noqa: ANN001, ANN202
        scene.add(world.House(center + p(-3.5, 0.5)),
                  fg.character("square", heading=0.0).move_to(center + p(2.0, -0.5)))

    class Flat(FlatScene):
        start_width = st.ROOM
        start_center = (5.0, 2.0)

        def construct(self) -> None:
            self._breath = _Breath(3)
            furnish(self)
            self.wait(0.5)
            self.beat(1.0)

    info: dict = {}

    class Landed(SpaceScene):
        start_width = st.ROOM

        def construct(self) -> None:
            self.play(self.tilt(55 * m.DEGREES, run_time=0.2), self.sheet.reveal(run_time=0.2))
            self.clear_shot()
            self.land(center, st.ROOM)
            self._breath = _Breath(3)
            furnish(self)
            info["state"] = (self.camera.get_phi(), self._frame_center().copy(), self._frame_width(),
                             self.sheet in self.mobjects, st.shot().width)
            self.wait(0.3)
            self.beat(1.0)

    a = drawn(Flat, (0.25, 1.0, 1.4))
    b = drawn(Landed, (0.45, 1.0, 1.4))  # both beats breathe from 0.5 s
    for ta, tb in ((0.25, 0.45), (1.0, 1.0), (1.4, 1.4)):
        diff = int(np.abs(a[ta] - b[tb]).max())
        assert diff == 0, (ta, diff)
    phi, c, w, sheet_in, shot = info["state"]
    assert phi == 0 and close(c, [5.0, 2.0, 0.0]) and abs(w - st.ROOM) < 1e-9 and not sheet_in
    assert abs(shot - st.ROOM) < 1e-9


@test
def test_part_close_to_ground_in_the_prologue():
    """part_close(to="ground") and PrologueScene.become_ground: the prologue ends on a 2D scene's
    empty ground (s00 LR1)."""
    log: dict = {}

    class P(PrologueScene):
        def construct(self) -> None:
            self.play(self.become_ground(run_time=0.5))
            self.part_close(to="ground")
            log["screen"] = [type(x).__name__ for x in self.screen.submobjects]

    P().render()
    assert log["screen"].count("Ground") >= 2, log


# ── library pass 2, verification (December 26) ──────────────────────────────────────────


@test
def test_statement_cut_then_breath_zoom_and_pan():
    """A cut_to written as a statement between lines (S18A's "a cut at the paragraph turn", then
    a line that breathes, or a line with a zoom built before it) lands as the next line begins:
    the breath is made for the frame after the cut, and a zoom or pan built before the cut
    landed moves from where the cut put the frame, to its own center and width."""
    log: dict = {}

    class Cut(TiltScene):
        start_width = st.ROOM

        def construct(self) -> None:
            self.add(fg.character("square", heading=np.pi / 2).move_to(p(200.0, 100.0)))
            self.beat(0.5)
            self.cut_to(phi=45 * m.DEGREES, frame_center=p(200.0, 100.0, 3.0), width=st.CLOSE)
            seen: list = []
            self.add_updater(lambda dt: seen.append((self._frame_center().copy(), self._frame_width())))
            self.beat(3.0)
            self.updaters.clear()
            log["breath"] = seen
            self.cut_to(phi=0.0, frame_center=p(200.0, 100.0), width=st.CLOSE)
            self.play(self.zoom(st.ROOM, p(201.0, 100.0), run_time=1.0))  # built before the cut lands
            log["zoom"] = (self._frame_center().copy(), self._frame_width(), st.shot().width)
            self.cut_to(frame_center=p(150.0, 80.0), width=st.HOUSE)
            self.play(self.zoom(st.STREET, run_time=1.0))  # no center: the cut's center is kept
            log["zoom_kept"] = (self._frame_center().copy(), self._frame_width())
            self.cut_to(frame_center=p(0.0, 0.0), width=st.CLOSE)
            self.play(self.pan(p(1.0, 0.5), run_time=1.0))  # a pan keeps the cut's width
            log["pan"] = (self._frame_center().copy(), self._frame_width())

    Cut().render()
    dev_c = max(float(np.linalg.norm(c - np.array([200.0, 100.0, 3.0]))) for c, _ in log["breath"])
    dev_w = max(abs(w / st.CLOSE - 1.0) for _, w in log["breath"])
    assert dev_c < 0.02 * st.CLOSE and dev_w < 0.016, ("the breath stays at the cut", dev_c, dev_w)
    c, w, shot = log["zoom"]
    assert close(c[:2], [201.0, 100.0]) and abs(w - st.ROOM) < 1e-6 and abs(shot - st.ROOM) < 1e-6, log["zoom"]
    c, w = log["zoom_kept"]
    assert close(c[:2], [150.0, 80.0]) and abs(w - st.STREET) < 1e-6, log["zoom_kept"]
    c, w = log["pan"]
    assert close(c[:2], [1.0, 0.5]) and abs(w - st.CLOSE) < 1e-6, log["pan"]


@test
def test_removers_keep_the_screen_layer():
    """A remover of a screen-layer member (`m.FadeOut(compass)`, s14; `m.FadeOut(side)`, s17;
    `m.FadeOut(point)`, s22) takes it out of its group: in 2D the camera frame stays in the
    scene (follow goes on), in 3D the pinned layer does (a cover added later is drawn); adding
    a member again changes nothing."""
    from flatland import world

    log: dict = {}

    class Flat(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            sq = fg.character("square", heading=0.0).move_to(p(0.0, 0.0))
            self.add(sq)
            compass = world.compass()
            self.add_to_screen(compass)
            self.add(compass)  # adding a member again does not split the frame's family
            self.play(m.FadeOut(compass, run_time=0.3))
            log["2d"] = (self.camera.frame in self.mobjects, self.screen in self.camera.frame.submobjects,
                         compass not in self.screen.submobjects, self.ground in self.screen.submobjects)
            self.follow(sq, lag=0.2)
            c0 = self._frame_center().copy()
            self.play(sq.walk_to(p(12.0, 0.0), speed=8.0))
            log["followed"] = float(self._frame_center()[0] - c0[0])

    class Pinned(TiltScene):
        start_width = st.ROOM

        def construct(self) -> None:
            point = m.Dot(p(0.0, 0.0, 0.0), radius=0.1)
            self.add_to_screen(point)
            self.play(m.FadeOut(point, run_time=0.3))
            self.cover(st.POINT_VOID, 1.0, run_time=0)
            self.wait(0.3)
            log["3d"] = (self.screen in self.mobjects, point not in self.screen.submobjects)

    Flat().render()
    assert all(log["2d"]) and log["followed"] > 1.0, log
    img = drawn(Pinned, (0.5,))[0.5]
    assert all(log["3d"]) and int(img.max()) <= 2, (log["3d"], "the cover added after the FadeOut is drawn")


@test
def test_first_part_card_over_a_cover_in_3d():
    """S18A opens in black with the camera already cut to phi 89° (a cover and a cut_to written
    before part_open): the section card is pinned over the cover and shows while its title is
    read; at phi 0 with no cover (S17, S19A) it lies in the world as in 2D."""

    class Covered(SpaceScene):
        section = "t01"
        part = "T01A"
        start_width = 40.0
        speech = _voice_dir("tests/voice")

        def construct(self) -> None:
            self.cover(st.POINT_VOID, 1.0, run_time=0)
            self.cut_to(phi=89 * m.DEGREES, focal=18.0, frame_center=p(0.0, -15.0, 0.6), width=30)
            self.part_open()
            type(self).after = (self._covered(), [type(x).__name__ for x in self.screen.submobjects])
            self.line("t01.001")
            self.part_close(to="none")

    f = drawn(Covered, (0.05, 1.5))
    band = (slice(90 - 8, 90 + 18), slice(60, 260))
    assert int(f[0.05][band].max()) < 40 and int(f[1.5][band].max()) > 170, "the card shows over the cover"
    covered, members = Covered.after
    assert covered and "SectionCard" not in members, ("the cover stays, the card goes", Covered.after)


@test
def test_tilt_scene_later_part_fades_from_the_ground():
    """S22B (a TiltScene, lift 3) opens from the bare ground in 0.6 s: the veil is a path in 3D,
    because a translucent image over the 3D world drew as if opaque (the opening was a cut)."""
    from flatland import world

    veils: list = []

    class Later(TiltScene):
        section = "t01"
        part = "T01B"
        lift = 3.0
        start_width = st.ROOM
        speech = _voice_dir("tests/voice")

        def construct(self) -> None:
            self.add(world.House(p(0.0, 0.0)), fg.character("square", heading=np.pi / 2))
            original = self._ground_veil
            self._ground_veil = lambda opacity: veils.append(original(opacity)) or veils[-1]
            self.part_open()
            self.line("t01.002")
            self.part_close(to="none")

    f = drawn(Later, (0.0, 0.3, 0.6))
    window = (slice(20, 160), slice(80, 240))
    lum = {t: float(img[window].mean()) for t, img in f.items()}
    assert isinstance(veils[0], m.Rectangle), type(veils[0])
    assert lum[0.0] + 0.3 < lum[0.3] < lum[0.6] - 0.3, ("halfway at 0.3 s", lum)


@test
def test_ground_taken_away():
    """remove_from_screen(self.ground) takes the bare ground away in 2D and in a TiltScene (S22B
    from s22.047a: the sheet is all the ground there is): in 3D the lift and the path that covers
    it while tilted leave the frame, `tilt` fades nothing in, the part's ground veil is the
    background; TiltScene.cover keeps its color when none is given; clear_shot keeps the cover
    (a cut made in black stays unseen, S19C)."""
    log: dict = {}

    class Gone(TiltScene):
        lift = 3.0
        start_width = st.ROOM

        def construct(self) -> None:
            frame = self.camera.frame
            self.remove_from_screen(self.ground)
            log["frame"] = (self.ground in frame.submobjects, self._ground_cover)
            log["tilt"] = len(self.tilt(40 * m.DEGREES, run_time=0.5).animations)
            self.play(self.background_to(st.POINT_VOID, run_time=0.2))
            veil = self._ground_veil(0.0)
            log["veil"] = (type(veil).__name__, veil.get_fill_color().to_hex().upper())
            self.remove_from_screen(veil)
            self.play(self.cover(st.GROUND, 0.85, run_time=0.2))
            self.play(self.cover(opacity=0.4, run_time=0.2))
            log["kept_color"] = self._cover_rect.get_fill_color().to_hex().upper()
            self.play(self.cover(st.POINT_VOID, 1.0, run_time=0.2))
            self.clear_shot()
            log["cleared"] = (self._cover_rect in self.screen.submobjects, float(self._cover_rect.fill_opacity))

    Gone().render()
    assert log["frame"] == (False, None) and log["tilt"] == 3, log
    assert log["veil"] == ("Rectangle", st.POINT_VOID.to_hex().upper()), log["veil"]
    assert log["kept_color"] == st.GROUND.to_hex().upper(), log["kept_color"]
    assert log["cleared"] == (True, 1.0), log["cleared"]



@test
def test_zoom_restrokes_what_its_play_brings_in():
    """Integration of pass 2 (the sight verifier's s12.034): a styled mobject that an animation
    of a zoom's own play brings in (`other.appear()`) is restroked with the zoom from the moment
    it comes in, begun with the zoom or on a later cue, widths only (it still fades in); one
    brought in after the zoom ends comes in at the new widths."""
    log: dict = {}

    def width(f) -> float:
        return float(f.submobjects[1].stroke_width)

    class Zoom(FlatScene):
        start_width = 24.0

        def construct(self) -> None:
            a = fg.Woman(heading=0.0).move_to(p(-2.0, 0.0))
            self.add(a)
            b = fg.Woman(heading=0.0).move_to(p(2.0, 0.0))
            c = fg.make("square").move_to(p(0.0, 2.0))
            d = fg.make("pentagon").move_to(p(0.0, -2.0))
            rec: list = []

            def record(dt: float) -> None:
                rec.append((float(self.time), width(a), width(b), width(c),
                            float(np.asarray(c.submobjects[1].stroke_rgbas)[:, 3].max())))

            self.add_updater(record)
            self.play(m.AnimationGroup(self.zoom(9.0, p(0.0, 0.0), run_time=2.4), b.appear(),
                                       m.Succession(m.Wait(1.2), c.appear()),
                                       m.Succession(m.Wait(3.0), d.appear())))
            log["rec"], log["end"] = rec, (width(a), width(b), width(c), width(d))
            log["looks"] = (b.look.shot_width, c.look.shot_width, d.look.shot_width)

    Zoom().render()
    rec = log["rec"]
    together = [abs(wb - wa) for t, wa, wb, _, _ in rec if 0.05 < t < 2.4]
    assert max(together) < 1e-6, max(together)
    later = [abs(wc - wa) for t, wa, _, wc, _ in rec if 1.3 < t < 2.4]
    assert later and max(later) < 1e-6, later
    fading = [op for t, _, _, _, op in rec if 1.35 < t < 1.85]
    assert fading and min(fading) < 0.9, fading  # c fades in as usual while it follows
    want = log["end"][0]
    assert all(abs(x - want) < 1e-9 for x in log["end"]), log["end"]
    assert log["looks"] == (9.0, 9.0, 9.0), log["looks"]


@test
def test_restroke_after_a_zoom_whose_restroke_was_taken_over():
    """Integration of pass 2 (the diagram builder's request): a tween begun later on a path takes
    it over from the zoom's restroke (ManimGX's rule); when the play ends every styled mobject
    is restroked for the new shot, so the path does not rest at the widths it was taken at. A
    zoom made with `restroke=False` is left as it is."""
    log: dict = {}
    from flatland import diagram as dg

    class Taken(FlatScene):
        start_width = 24.0

        def construct(self) -> None:
            seg = dg.segment(p(-3.0, 0.0), p(3.0, 0.0))
            self.add(seg)
            self.play(m.AnimationGroup(self.zoom(12.0, p(0.0, 0.0), run_time=2.0),
                                       m.Succession(m.Wait(0.8),
                                                    seg.animate(run_time=0.4).set_stroke(opacity=0.5))))
            log["taken"] = (float(seg.stroke_width), float(st.Shot(12.0).sw(1.5)),
                            float(seg.stroke_opacity))
            self.play(self.zoom(24.0, run_time=1.0, restroke=False))
            log["kept"] = float(seg.stroke_width)

    Taken().render()
    w, want, opacity = log["taken"]
    assert abs(w - want) < 1e-9, log["taken"]
    assert abs(opacity - 0.5) < 1e-6, log["taken"]  # the tween's own change stands
    assert abs(log["kept"] - want) < 1e-9, log["kept"]



@test
def test_restroke_after_a_zoom_keeps_a_dissolve_where_it_drifted():
    """Integration of pass 2: the restroke that ends a zoom's play keeps the points and dashes
    of the paths a dissolve is breaking (s22.053's town and jailer, held at 0.35): a dashed
    path's restroke would cut its drifted dashes again."""
    from flatland import diagram as dg
    from flatland import world

    log: dict = {}

    class Held(FlatScene):
        start_width = 12.0

        def construct(self) -> None:
            sq = fg.make("square").move_to(p(-2.0, 0.0))
            house = world.House(p(2.0, 0.0), R=1.5)
            group = m.VGroup(sq, house)
            self.add(group)
            last: dict = {}

            def leaves() -> list:
                return [x for mob in self.mobjects if mob is not self.camera.frame
                        for x in mob.family_members_with_points()]

            self.add_updater(lambda dt: last.update(pts=[x.points.copy() for x in leaves()]))
            self.play(m.AnimationGroup(self.zoom(24.0, p(0.0, 0.0), run_time=2.0),
                                       dg.dissolve(group, run_time=1.5, hold=0.35,
                                                   shot=st.Shot(24.0))))
            after = [x.points.copy() for x in leaves()]
            log["same"] = len(after) == len(last["pts"]) and all(
                a.shape == b.shape and np.array_equal(a, b) for a, b in zip(after, last["pts"]))
            log["flagged"] = sum(bool(x.__dict__.get("_flat_dissolved")) for x in leaves())

    Held().render()
    assert log["same"] and log["flagged"] >= 2, log

@test
def test_clear_shot_stands_women_straight_and_keeps_drawn_figures():
    """Integration of pass 2 (the figures and space reports): `clear_shot` stands a kept swaying
    Woman as she stood (`unsway`), and keeps the updaters of a kept figure drawn by its updater
    (`drawn_by_updater`: a spinning hypercube goes on turning)."""
    from flatland import space as sp

    log: dict = {}

    class Cut(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            w = fg.Woman(heading=math.pi / 2).move_to(p(-2.0, 0.0))
            cube, _ = sp.hypercube(4, 1.0, center=p(2.0, 0.0))
            other = fg.make("square").move_to(p(0.0, 2.0))
            other.add_updater(lambda mob, dt: None)
            self.add(w, cube, other)
            cube.spin(0.5)
            self.play(w.swaying("tick"))
            self.wait(0.6)
            log["swung"] = abs(w._sway_offset())
            front = w.front().copy()
            self.clear_shot(w, cube, other)
            log["woman"] = (abs(w._sway_offset()), len(w.updaters), close(w.front(), front, 1e-9),
                            abs(fg._wrap(w.heading - math.pi / 2)))
            log["cube"] = len(cube.updaters) > 0
            log["other"] = len(other.updaters)
            a0 = float(cube.angle.get_value())
            self.wait(0.5)
            log["turned"] = float(cube.angle.get_value()) - a0

    Cut().render()
    assert log["swung"] > math.radians(2), log
    off, n, kept_front, dh = log["woman"]
    assert off < 1e-12 and n == 0 and kept_front and dh < 1e-9, log["woman"]
    assert log["cube"] and log["other"] == 0, log
    assert abs(log["turned"] - 0.25) < 0.02, log["turned"]


@test
def test_screen_group_holding_a_counter_is_live():
    """Integration of pass 2 (the diagram verifier's s22.039): `add_to_screen(live=None)` puts a
    group in the live layer when any member of its family is live (a Counter, a Tally), and
    `sight(n=)` hands the strip its number of rays (#52's budget fallback)."""
    from flatland import diagram as dg

    log: dict = {}

    class Screen(FlatScene):
        start_width = st.ROOM

        def construct(self) -> None:
            weeks = dg.counter(5, p(-5.0, 3.0), shot=cards.SCREEN)
            caption = st.text("weeks", 36, italic=True, shot=cards.SCREEN).next_to(weeks, m.RIGHT)
            group = m.VGroup(weeks, caption)
            plain = m.VGroup(st.text("a label", 36, shot=cards.SCREEN).move_to(p(0.0, -3.0)))
            self.add_to_screen(group, plain)
            log["live"] = (group in self.screen_live.submobjects, plain in self.screen.submobjects)
            self.play(weeks.count_to(9, run_time=0.5))
            log["count"] = int(weeks.get_value())
            viewer = fg.make("square").move_to(p(0.0, 0.0))
            self.add(viewer, fg.make("pentagon").move_to(p(0.0, 2.0)))
            strip = self.sight(viewer, n=240)
            log["n"] = strip.n

    Screen().render()
    assert log["live"] == (True, True), log
    assert log["count"] == 9 and log["n"] == 240, log


if __name__ == "__main__":
    t_all = time.perf_counter()
    for name, ok, info in RESULTS:
        print(f"{'ok  ' if ok else 'FAIL'} {name}  {info if ok else ''}")
        if not ok:
            print(info)
    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    sys.exit(1 if failed else 0)
