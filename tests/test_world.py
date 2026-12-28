"""Tests of flatland/world.py (bible § 3, § 11.4): run `python tests/test_world.py`.

Each test builds objects and checks their geometry numerically; the animations are played in
short scenes with `Scene().render()` and no output path (frames are counted, not drawn).
"""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

import manimgx as m
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flatland import style as st  # noqa: E402
from flatland import world  # noqa: E402
from flatland.style import p  # noqa: E402

m.config.frame_rate = 30
m.config.simulation_rate = 30

NORTH, SOUTH, EAST, WEST = np.pi / 2, -np.pi / 2, 0.0, np.pi
DEG = np.pi / 180


def close(a, b, tol=1e-6) -> bool:
    return bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=tol))


def _cross(a, b, c, d) -> bool:
    """Whether segments ab and cd cross properly (2D)."""
    def orient(p_, q, r):
        return np.sign((q[0] - p_[0]) * (r[1] - p_[1]) - (q[1] - p_[1]) * (r[0] - p_[0]))
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    return o1 * o2 < 0 and o3 * o4 < 0


def _inside(poly: np.ndarray, q: np.ndarray) -> bool:
    x, y = q[0], q[1]
    c = False
    k = len(poly)
    for i in range(k):
        (x1, y1), (x2, y2) = poly[i][:2], poly[(i + 1) % k][:2]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _path_clear(path, walls) -> bool:
    """Whether a polyline crosses none of the wall segments."""
    for a, b in zip(path[:-1], path[1:]):
        for c, d in walls:
            if _cross(a[:2], b[:2], c, d):
                return False
    return True


def _figure_clear(fig, walls) -> bool:
    return all(not _cross(a, b, c, d) for a, b in fig.seen().segments for c, d in walls)


def _run(construct, size=(320, 180)) -> m.Scene:
    """Render a short scene that runs `construct(scene)` (frames counted, not drawn)."""
    m.config.pixel_width, m.config.pixel_height = size

    class _S(m.Scene):
        def construct(self):
            construct(self)

    sc = _S()
    sc.film = sc.render()
    return sc


# ── the ground ──────────────────────────────────────────────────────────────────────────


def test_ground_pixels():
    px = world._lift_pixels(8.0, 1884)
    assert px.shape == (540, 960, 3)
    center = px[268:272, 478:482].reshape(-1, 3).mean(axis=0)
    g = np.array(st.GROUND.to_rgb()) * 255
    want = g + 8 * np.array([1.0, 0.92, 0.78])
    assert np.all(np.abs(center - want) < 0.8), (center, want)
    corner = px[:4, :4].reshape(-1, 3).mean(axis=0)
    r = 0.5 * np.hypot(1.0, 9 / 16)
    assert np.all(np.abs(corner - (g + 8 * np.exp(-r**2 / (2 * 0.42**2)) * np.array([1, .92, .78]))) < 0.8)
    assert px.std(axis=(0, 1)).max() > 0.5  # dithered
    assert np.array_equal(px, world._lift_pixels(8.0, 1884))  # seeded


def test_ground_object():
    gr = world.Ground()
    assert close(gr.base.width, 8 * 16 / 9, 1e-3) and close(gr.base.height, 8, 1e-3)
    assert gr.base.z_index == st.Z.GROUND
    gr.fit(30.0)
    assert close(gr.base.width, 30.0, 1e-3)
    anim = gr.tint(st.PEARL, 1.0)
    assert isinstance(anim, m.Animation) and len(gr.overlays) == 1
    assert close(gr.overlays[0].width, 30.0, 1e-3)
    assert world.Ground(lift=0).base is None and len(world.Ground(lift=0).submobjects) == 0


def test_ground_fade_and_restore():
    gr = world.Ground()
    a = gr.fade_to(run_time=0)  # S20B starts in the Vacuum this way
    assert isinstance(a, m.Animation) and a.run_time == 0
    flat = gr.flats[0]
    assert float(flat.get_fill_opacity()) == 1.0 and gr.flat == m.ManimColor(st.POINT_VOID)
    assert close(flat.width, gr.base.width, 1e-6) and flat.z_index == st.Z.GROUND
    assert gr.submobjects[-1] is flat  # over the lift (and any tint)
    gr.restore(run_time=0)
    assert float(flat.get_fill_opacity()) == 0.0 and gr.flat is None
    g2 = world.Ground()
    store = {}

    def construct(sc):
        sc.add(g2)
        sc.play(g2.fade_to(st.LINE_VOID, run_time=0.5))
        store["up"] = float(g2.flats[0].get_fill_opacity())
        sc.play(g2.restore(run_time=0.5))
        store["down"] = float(g2.flats[0].get_fill_opacity())

    _run(construct)
    assert store == {"up": 1.0, "down": 0.0}, store
    assert world.Ground().flats == [] and world.Ground().flat is None
    black = world.Ground()
    black.fade_to(run_time=0)
    assert np.asarray(black.flats[0].pixel_array)[..., :3].max() == 0  # POINT_VOID
    black.tint(st.PEARL)  # a tint begun in the Vacuum goes under its flat color
    assert black.submobjects[-1] is black.flats[-1] and black.overlays[-1] in black.submobjects


# ── houses ──────────────────────────────────────────────────────────────────────────────


def test_house_geometry():
    h = world.House(p(10, 20))
    v = h.vertices()
    assert close(v[0], p(10, 23.5))
    assert close(np.linalg.norm(v[1] - v[2]), 2 * 3.5 * np.sin(np.pi / 5))  # side 4.11
    assert close(np.linalg.norm(v[1] - v[2]), 4.114, 1e-3)
    a, b = h.doorway("men")
    assert close(np.linalg.norm(b - a), 1.40)
    assert close((a + b) / 2, (v[1] + v[2]) / 2)  # centered in the West wall
    a, b = h.doorway("women")
    assert close(np.linalg.norm(b - a), 0.40)
    assert close((a + b) / 2, v[4] + (v[3] - v[4]) / 3)  # a third of the way down from E
    out = h.outside("men", distance=0.8)
    assert close(np.linalg.norm(out - h.door("men")), 0.8)
    assert out[0] < h.door("men")[0]  # West of the door
    assert h.outside("women")[0] > h.door("women")[0]
    assert h.inside("men")[0] > h.door("men")[0]
    assert len(h.submobjects) == 4 and len(h[2].points) == 4 * 4  # four jambs
    h.shift(p(5, -2))
    assert close(h.door("men"), (a + b) / 2 * 0 + h.door("men"))
    assert close(h.vertices()[0], p(15, 21.5))


def test_centers_and_door_names():
    sq = world.House(p(-700, 300), sides=4, side=4.0)
    assert close(sq.center, p(-700, 300)) and close(sq.copy().shift(p(1, 0)).center, p(-699, 300))
    pent = world.House(sq.center, R=3.5)  # script/s02.md s02.024, as written
    assert close(pent.vertices()[0], p(-700, 303.5))
    uni = world.TOWN.building("university")
    assert close(uni.center, p(260, 210)) and close(uni.halls["N"].center, p(260, 235))
    assert close(world.building("cemetery", p(470, 140), R=40).center, p(470, 140))
    assert close(world.SquareHouse().center, p(-558, 38))
    nh, sh = world.NobleHouse(p(0, 0)), world.SquareHouse()
    for alias, name in (("wife_apartment", "wife"), ("daughter_room", "daughter"),
                        ("women_passage", "passage"), ("men_door", "men"), ("women_door", "women")):
        assert close(nh.door(alias), nh.door(name)), alias  # script/s09.md LR7: room names
    for alias, name in (("wife_apartment", "wife"), ("daughter_room", "daughter"),
                        ("cellar", "cellar_trap"), ("men_door", "men")):
        assert close(sh.door(alias), sh.door(name)), alias
    assert close(sh.door("study"), sh.door("study")) and close(world.House(p(0, 0)).door("men_door"),
                                                              world.House(p(0, 0)).door("men"))
    for bad in ("hall", "women_passage"):
        try:
            sh.door(bad)
            raise AssertionError(f"a door named {bad!r}")
        except KeyError:
            pass
    rect = (-610, 45, -488, 115)  # docs/library_requests.md #63 writes it on the class
    assert ([tuple(q) for q, _ in world.Town.street_points(rect, 12, seed=2)]
            == [tuple(q) for q, _ in world.TOWN.street_points(rect, 12, seed=2)])
    assert close(world.Town.place("theater"), world.TOWN.place("theater"))
    assert len(world.Town.lots(rect)) == len(world.TOWN.lots(rect))


def test_house_doors_and_restroke():
    h = world.House(p(0, 0))
    anim = h.shut("men")
    assert isinstance(anim, m.Animation) and len(h[3]) == 1
    assert not h.is_shut("men")
    h.restroke(st.Shot(st.STREET))
    assert close(h[1].stroke_width, st.Shot(st.STREET).sw(2.0))
    assert close(h[0].stroke_width, st.Shot(st.STREET).sw(3.5))
    assert close(h[2].stroke_width, st.Shot(st.STREET).sw(1.5))
    h.restroke(st.Shot(st.TOWN))
    assert close(h[1].stroke_width, st.Shot(st.TOWN).sw(1.2))
    h.restroke(st.Shot(st.CITY))
    assert h[2].stroke_width == 0  # no partitions at CITY
    s = h.seen()
    assert len(s.segments) == 2 + 5 and np.allclose(s.luminance, 0.45)  # roof 2, walls 5
    assert h.sight_static


def test_house_sides_and_dashed():
    sq = world.House(p(0, 0), sides=4, side=4.0)  # the antiquarian's (bible § 3.1)
    v = sq.vertices()
    assert close(sq.R, 4.0 / np.sqrt(2)) and close(np.linalg.norm(v[1] - v[0]), 4.0)
    assert close(v[0], p(-2, 2)) and close(v[3], p(2, 2))  # NW, SW, SE, NE: on a side
    assert close(sq[0].points[[0, -1]], [p(-2, 2), p(2, 2)])  # the roof is its North side
    a, b = sq.doorway("men")
    assert close((a + b) / 2, p(-2, 0)) and close(np.linalg.norm(b - a), 1.4)
    a, b = sq.doorway("women")
    assert close((a + b) / 2, p(2, 2 - 4 / 3)) and close(np.linalg.norm(b - a), 0.4)
    assert sq.outside("men")[0] < -2 and len(sq.seen().segments) == 1 + 5
    tri = world.House(p(4.4, 0.4), sides=3, side=2.6)
    v = tri.vertices()
    assert close(v[0], p(4.4, 0.4 + 2.6 / np.sqrt(3))) and close(np.linalg.norm(v[1] - v[2]), 2.6)
    a, b = tri.doorway("men")
    assert close((a + b) / 2, (v[0] + v[1]) / 2)  # the middle of its West side
    a, b = tri.doorway("women")
    assert close((a + b) / 2, v[0] + (v[2] - v[0]) / 3)
    assert tri[1].points.shape[0] == 4 and close(tri[1].points[[0, -1]], [v[1], v[2]])  # floor
    assert len(tri.seen().segments) == 4 + 1  # roof pieces 4 (two sides cut by doors), floor 1
    ghost = world.House(p(0, 0.5), sides=4, side=2.2, dashed=True)
    assert ghost._unseen and len(ghost.seen().segments) == 0 and len(ghost[2].points) == 0
    shot = st.shot()
    dashes = ghost[1].points.reshape(-1, 4, 3)
    lengths = np.linalg.norm(dashes[:, 3] - dashes[:, 0], axis=1)
    assert np.isclose(np.median(lengths), shot.u(6.0), rtol=0.05)  # 6 px on
    assert close(ghost[1].stroke_width, shot.sw(1.5)) and close(ghost[0].stroke_width, shot.sw(1.5))
    n_room = len(world._subpath_ranges(ghost[1].points, 1e-9))
    ghost.restroke(st.Shot(st.CLOSE))
    n_close = len(world._subpath_ranges(ghost[1].points, 1e-9))
    assert n_close > 2.5 * n_room  # the dashes stay 6 px on screen
    ghost.shift(p(3, 0)).restroke(st.Shot(st.ROOM))
    assert close(ghost.center_point, p(3, 0.5)) and close(ghost[0].points[0], p(3 - 1.1, 0.5 + 1.1))
    st.set_shot(st.ROOM)
    try:
        world.House(p(0, 0), sides=6)
        raise AssertionError("a hexagonal house")
    except ValueError:
        pass


def test_house_door_control():
    h = world.House(p(0, 0))
    a = h.shut("women", run_time=0)
    assert a.run_time == 0 and h.is_shut("women")
    lock = h.lock("women", run_time=0)
    assert lock.run_time == 0 and h.is_locked("women")
    dot = h._locks["women"].get_center()
    q0, q1 = h.doorway("women")
    n_out = h._normal("women")
    assert np.dot(dot - (q0 + q1) / 2, n_out) < 0  # the lock dot is inside
    assert np.linalg.norm(dot - q1) < 0.08
    assert isinstance(h.unlock("women"), m.Animation)
    assert isinstance(h.shut("all"), m.AnimationGroup)
    h2 = world.House(p(0, 0))
    store = {}

    def construct(sc):
        sc.add(h2)
        sc.play(h2.lock("men"))  # shut, then the dot
        store["locked"] = (h2.is_shut("men"), h2.is_locked("men"))
        sc.play(m.Succession(h2.unlock("men"), h2.open("men")))  # written one after another
        store["open"] = (h2.is_shut("men"), h2.is_locked("men"))
        sc.play(h2.shut("all", run_time=0.4))
        store["all"] = h2.is_shut("men") and h2.is_shut("women")

    _run(construct)
    assert store == {"locked": (True, True), "open": (False, False), "all": True}, store
    assert len(h2.seen().segments) == 7 + 2  # shut doors are seen


def test_square_house_plan():
    sh = world.SquareHouse()
    assert close(sh.center_point, p(-558, 38))
    want = {"son_1": 0.80, "son_2": 0.80, "son_3": 0.80, "son_4": 0.80, "study": 0.90,
            "bedroom": 0.85, "study_bedroom": 0.80, "wife": 0.45, "daughter": 0.33,
            "kitchen": 0.70, "cellar_trap": 0.80, "grandson_1": 0.80, "grandson_2": 0.80,
            "men": 1.40, "women": 0.40}
    for name, w in want.items():  # ruling 9: the plan's door widths stand
        a, b = sh.doorway(name)
        assert abs(np.linalg.norm(b - a) - w) < 0.015, (name, np.linalg.norm(b - a))
    assert close(sh.doorway("men")[0] - sh.center_point, p(-4.83, -0.83), 0.006)
    assert close(sh.doorway("women")[0] - sh.center_point, p(5.04, -0.19), 0.006)
    assert close(sh.room("hall"), p(-558.6, 37.6))
    assert len(sh.submobjects) == 6 and isinstance(sh.cupboard, world.Cupboard)
    for name in sh.ROOMS:  # every anchor lies inside the house (the doors' on its walls)
        if not name.endswith("_door"):
            assert _inside(sh.vertices(), sh.room(name)), name
    # the Women's strip rooms are 0.45 deep: too narrow for a Woman (1.0) to turn in
    E, SE = sh.vertices()[4], sh.vertices()[3]
    d = (SE - E) / np.linalg.norm(SE - E)
    n = np.array([-d[1], d[0], 0])
    inner = sh.center_point + p(5.19, 1.72)
    depth = abs(np.dot(inner - E, n))
    assert abs(depth - 0.45) < 0.02 and depth < 1.0
    labels = sh.labels("hall", "study")
    assert len(labels) == 2 and labels[0].get_center()[1] < sh.room("hall")[1]
    assert len(sh.labels()) == len(sh.DEFAULT_LABELS)
    assert sh.outside("son_1")[1] < sh.door("son_1")[1]  # toward the Hall (south-east)
    seen = sh.seen()
    assert len(seen.segments) > 40


def test_passage_opens_to_the_strip_rooms():
    """Ruling 9: the passage's walls open where the strip rooms' mouths meet them, a gap the
    mouth's width, so neither Woman is walled in; nobody need pass, but the plan is right."""
    sh = world.SquareHouse()
    H = sh.center_point
    walls = sh.seen().segments
    north, south = world._PASSAGE_N, world._PASSAGE_S
    # the north wall now runs only from the Wife's partition, carried to it, to its west end
    pieces = world.PlanHouse.WALLS["passage"]
    assert close(pieces[0][0], world._WIFE_FOOT) and close(pieces[0][1], north[1])
    gap_n = np.linalg.norm(np.subtract(north[0], world._WIFE_FOOT))
    assert abs(gap_n - 0.45) < 0.01, gap_n  # the mouth's width
    gap_s = np.linalg.norm(np.subtract(pieces[1][1], pieces[2][0]))
    assert abs(gap_s - 0.33) < 0.01, gap_s
    assert close(world.PlanHouse.WALLS["wife"][0][-1], world._WIFE_FOOT)  # no seam to the Hall
    assert close(world.PlanHouse.WALLS["daughter"][1][0], world._DAUGHTER_FOOT)

    def mid(name):
        a, b = sh.DOORS[name]
        return (np.asarray(a) + np.asarray(b)) / 2

    gap_mid_n = (np.asarray(north[0]) + np.asarray(world._WIFE_FOOT)) / 2
    gap_mid_s = (np.asarray(pieces[1][1]) + np.asarray(pieces[2][0])) / 2
    out = sh.outside("women", distance=0.8)
    for room, mouth, gap in (("wife_apartment", mid("wife"), gap_mid_n),
                             ("daughter_room", mid("daughter"), gap_mid_s)):
        path = [sh.room(room), H + p(*mouth), H + p(*gap), sh.room("women_passage"),
                sh.door("women"), out]
        assert _path_clear(path, walls), room
    # before ruling 9 the same way was walled
    old = [np.array([north[0], north[1]]), np.array([south[0], south[1]])]
    old = [seg + H[:2] for seg in old]
    assert not _path_clear([sh.room("wife_apartment"), H + p(*mid("wife")), H + p(*gap_mid_n),
                            sh.room("women_passage")], old)


def test_square_house_doors():
    sh = world.SquareHouse()
    names = ("study", "bedroom", "study_bedroom", "son_1", "son_2", "son_3", "son_4",
             "grandson_1", "grandson_2", "wife", "daughter", "kitchen", "cellar_trap",
             "men", "women")
    for name in names:  # every door of bible § 3.2's table, built shut at once
        anim = sh.shut(name, run_time=0)
        assert anim.run_time == 0 and sh.is_shut(name), name
    for name in ("study", "son_1", "kitchen", "cellar_trap", "wife", "grandson_2"):
        sh.lock(name, run_time=0)
        dot = sh._locks[name].get_center()
        room = sh.room(sh._DOOR_ROOM[name])
        door = sh.door(name)
        out = sh.outside(name, distance=1.0) - door
        assert np.dot(dot - door, out) < 0 and np.dot(room - door, out) < 0, name  # inside
        assert np.linalg.norm(dot - door) < 0.6, name
    sh2 = world.SquareHouse()
    store = {}

    def construct(sc):
        sc.add(sh2)
        sc.play(m.AnimationGroup(sh2.shut("study"), sh2.shut("study_bedroom")))
        sc.play(sh2.lock("study"))
        store["a"] = (sh2.is_shut("study"), sh2.is_locked("study"), sh2.is_shut("study_bedroom"))
        sc.play(m.Succession(sh2.unlock("study"), sh2.open("study")))
        store["b"] = (sh2.is_shut("study"), sh2.is_locked("study"))

    _run(construct)
    assert store == {"a": (True, True, True), "b": (False, False)}, store


def test_household_fits():
    sh = world.SquareHouse()
    walls = sh.seen().segments
    for moment in ("s15", "s16", "s18"):
        people = sh.household(moment)
        expect = {"wife", "daughter", "son_1", "son_2", "son_3", "son_4", "grandson",
                  "grandson2", "scullion", "footman", "butler", "page"}
        assert expect <= set(people), (moment, set(people))
        assert ("square" in people) == (moment != "s18")
        for name, fig in people.items():
            assert _figure_clear(fig, walls), (moment, name)
            inside = _inside(sh.vertices(), fig.centroid())
            assert inside == (not name.startswith("policeman")), (moment, name)


def test_household_s20_s21():
    sh = world.SquareHouse()
    walls = sh.seen().segments
    s20, s21 = sh.household("s20"), sh.household("s21")
    base = {"daughter", "son_1", "son_2", "son_3", "son_4", "grandson", "grandson2",
            "scullion", "footman", "butler", "page"}
    assert set(s20) == base | {"policeman_1", "policeman_2"}  # the Wife left to the scene
    assert set(s21) == base | {"wife"}  # no policemen; the Square left to the scene
    for people in (s20, s21):
        assert close(people["page"].centroid(), sh.center_point + p(2.90, -3.30), 1e-6)  # scullery
        assert close(people["grandson"].centroid(), sh.room("grandson_2"), 1e-6)
        for name, fig in people.items():
            assert _figure_clear(fig, walls), name
            assert _inside(sh.vertices(), fig.centroid()) == (not name.startswith("policeman"))
    wife = s21["wife"]
    assert close(wife.centroid(), sh.room("wife_apartment"), 1e-6)
    assert abs(wife.heading - sh.apartment_heading()) < 1e-9
    assert abs(np.rad2deg(sh.apartment_heading()) + 108) < 0.5  # her front toward the open end
    front = wife.eye_point()
    assert np.linalg.norm(front - sh.center_point - p(4.905, 0.11)) < 0.5
    try:
        sh.household("s19")
        raise AssertionError("an unknown moment")
    except ValueError:
        pass


def test_noble_house():
    nh = world.NobleHouse(p(0, 0))
    assert nh.R == 7.0 and len(nh.submobjects) == 5
    widths = {"men": 1.4, "women": 0.4, "study": 1.2, "nursery": 1.2, "kitchen": 1.0,
              "passage": 0.7, "wife": 0.473, "daughter": 0.473}
    for name, w in widths.items():
        a, b = nh.doorway(name)
        assert abs(np.linalg.norm(b - a) - w) < 0.005, name
    for name in nh.ROOMS:
        if not name.endswith("_door"):
            assert _inside(nh.vertices(), nh.room(name)), name
    for name, want in (("study", (-2.6, 3.0)), ("hall", (0, -0.5)), ("nursery", (-2.6, -3.6)),
                       ("kitchen", (2.6, -3.6)), ("women_passage", (4.3, -0.4))):
        assert close(nh.room(name), p(*want)), name  # script/s09.md LR7's anchors
    walls = nh.seen().segments
    from flatland import figures as fg

    staged = [  # script/s09.md shots 9, 11, 12, and s10 shot 3, as written
        fg.make("priest", heading=EAST).move_to(p(-2.6, 3.0)),
        fg.make("pentagon", heading=WEST).move_to(p(-1.5, 3.0)),
        fg.Woman(heading=WEST).move_to(p(4.3, -0.4)),
        fg.Woman(heading=WEST).move_to(p(3.6, -0.6)),
        fg.make("servant", heading=NORTH).move_to(p(2.6, -3.6)),
        fg.Woman(0.92, heading=72 * DEG).move_to(p(5.0, -1.8)),
        fg.make("priest", heading=0.5).move_to(p(-3.6, -2.4)),
        fg.Woman(heading=np.arctan2(0.2, -2.0)).move_to(p(-1.6, -2.6)),
        fg.make("priest", R=0.22, heading=NORTH).move_to(p(-2.6, -4.2)),
        fg.make("priest", R=0.22, heading=NORTH).move_to(p(-2.6, -3.6)),
    ]
    for fig in staged:
        assert _figure_clear(fig, walls), fig.centroid()
    # s10.004: the Wife glides from the passage to the study's door
    assert _path_clear([p(4.3, -0.4), nh.door("study") + 0.6 * m.DOWN], walls)
    assert close(nh.door("study") + 0.6 * m.DOWN, p(-2.0, 1.0))
    assert _path_clear([p(2.6, -3.6), nh.door("kitchen")], walls)
    # the strip rooms open on the passage, the passage on the Hall: nobody walled in
    for room, door in (("wife_apartment", "wife"), ("daughter_room", "daughter")):
        assert _path_clear([nh.room(room), nh.door(door), nh.room("women_passage"),
                            nh.door("women"), nh.outside("women")], walls), room
    assert _path_clear([nh.room("women_passage"), nh.door("passage"), nh.room("hall")], walls)
    assert len(nh.labels()) == len(nh.DEFAULT_LABELS)
    big = world.NobleHouse(p(18, 0), R=6.5)
    assert close(big.room("study"), p(18, 0) + p(-2.6, 3.0) * 6.5 / 7.0)
    assert close(world.building("noble_house", p(0, 0), R=7.0).room("kitchen"), nh.room("kitchen"))


def test_family_house():
    house, fam = world.family_house(world.TOWN.place("neighbor_house"), R=4.5, family="hexagon")
    assert isinstance(house, world.PlanHouse) and not isinstance(house, world.SquareHouse)
    assert set(fam) == {"neighbor", "wife", "son_1", "son_2", "daughter"}
    assert fam["neighbor"].title == "the neighbor" and fam["neighbor"].n == 6
    assert {fam["son_1"].n, fam["son_2"].n} == {7} and close([fam["son_1"].R, fam["son_2"].R], [0.40, 0.46])
    assert all(f.look.lite for f in fam.values())
    walls = house.seen().segments
    for name, fig in fam.items():
        assert _inside(house.vertices(), fig.centroid()), name
        assert _figure_clear(fig, walls), name
    a, b = house.doorway("son_1")
    assert abs(np.linalg.norm(b - a) - 0.6) < 0.01  # the plan scaled 0.75; the outer doors not
    assert abs(np.linalg.norm(np.subtract(*house.doorway("men"))) - 1.4) < 1e-9
    _, other = world.family_house(p(0, 0), family="pentagon", seed=3)
    assert "father" in other and other["son_1"].n == 6


def test_cupboard():
    c = world.Cupboard(p(0, 0))
    a0 = c.door.points[[0, -1]].copy()
    assert close(np.linalg.norm(a0[1] - a0[0]), 0.9)
    anim = c.open()
    sc = m.Scene()
    sc.add(c)
    sc.play(anim)
    a1 = c.door.points[[0, -1]]
    assert close(a1[0], a0[0], 1e-6)  # the hinge stays
    assert close(a1[1], a0[0] + p(0, -0.9), 1e-6)  # swung out to the South
    assert isinstance(c.lock, m.Dot) and len(c.boxes) == 2 and len(c.tablets) == 2


def test_cupboard_angle_spot_take():
    c = world.Cupboard(p(0, 0))
    a0 = c.door.points[[0, -1]].copy()
    assert c.open(angle=60 * DEG, run_time=0).run_time == 0
    end = c.door.points[-1]
    assert close(end, a0[0] + 0.9 * np.array([np.cos(-60 * DEG), np.sin(-60 * DEG), 0]), 1e-9)
    assert isinstance(c.open(angle=60 * DEG), m.Wait)  # already open
    c.close(run_time=0)
    assert close(c.door.points[[0, -1]], a0, 1e-9)
    spot = c.free_spot(0.09)
    assert spot is not None and spot[1] < -0.05  # south of the boxes
    assert c.free_spot(0.2) is None  # script/s17.md LR9: only about 0.10 fits
    near = c.free_spot(0.09, near=c.tablets[1])  # s17.016: "the free spot nearest that tablet"
    t1 = c.tablets[1].get_center()
    assert np.linalg.norm(near - t1) < np.linalg.norm(spot - t1) - 0.05
    assert close(c.free_spot(0.09, near=t1), near)
    for box in c.boxes:  # it is free
        lo, hi = box[0].points.min(axis=0), box[0].points.max(axis=0)
        gap = np.maximum(np.maximum(lo - near, near - hi), 0.0)[:2]
        assert np.hypot(*gap) >= 0.09 - 1e-9
    t = c.tablets[0]
    assert c.take(t) is t and len(c.tablets) == 1 and t not in c.family_members_with_points()
    box = c.boxes[1]
    c.take(box)
    assert len(c.boxes) == 1 and c.free_spot(0.15) is not None  # room where the box stood
    sh = world.SquareHouse()
    store = {}

    def construct(sc):
        sc.add(sh)
        sc.play(sh.cupboard.open(angle=60 * DEG))
        store["open"] = sh.cupboard.door.points[-1].copy()
        sc.play(sh.cupboard.close())

    _run(construct)
    hinge = sh.cupboard.door.points[0]
    assert close(store["open"], hinge + 0.9 * np.array([0.5, -np.sqrt(3) / 2, 0]), 1e-6)


def test_apartment():
    ap = world.apartment(p(0, -1.0), NORTH, length=1.3, depth=0.45)  # s04.045
    assert isinstance(ap, world.Apartment) and close(ap.anchor, p(0, -0.35))
    walls = ap[0].points.reshape(-1, 4, 3)
    ends = [(w[0], w[3]) for w in walls]
    assert len(ends) == 3
    assert close(ends[0], [p(-0.225, -1.0), p(-0.225, 0.3)])  # one side, 1.3 long
    assert close(ends[2], [p(0.225, 0.3), p(0.225, -1.0)])  # the other, 0.45 across
    assert close([q[1] for q in ap.doorway()], [-1.0, -1.0]) and close(ap.mouth, p(0, -1.0))
    from flatland import figures as fg
    from flatland import sight

    woman = fg.Woman(heading=SOUTH).move_to(ap.anchor)
    assert _figure_clear(woman, sight.gather([ap]).segments)
    assert len(sight.gather([ap]).segments) == 3 and np.allclose(sight.gather([ap]).luminance, 0.45)
    ap.restroke(st.Shot(st.STREET))
    assert close(ap[0].stroke_width, st.Shot(st.STREET).sw(1.5))
    ap.shift(p(2, 0))
    assert close(ap.anchor, p(2, -0.35))
    west = world.apartment(p(-3.4, 1.8), WEST, length=2.4)  # s12: closed at the west
    assert close(west.anchor, p(-4.6, 1.8)) and west[0].points[:, 0].min() > -5.8 - 1e-9


# ── buildings ───────────────────────────────────────────────────────────────────────────


def test_buildings():
    for shape, R in (("hall", 60), ("chamber", 18), ("prison", 36), ("cell", 1.8),
                     ("university", 40), ("theater", 10), ("palace", 16), ("school", 8),
                     ("hospital", 14), ("gymnasium", 12), ("cemetery", 40), ("asylum", 14),
                     ("barracks", 20), ("manufactory", 8), ("house", 4.5), ("ranks", 56),
                     ("hills", 700), ("remote", 30)):
        b = world.building(shape, p(0, 0), R=R)
        assert len(b.family_members_with_points()) >= 1, shape
    hall = world.building("hall", p(0, 0), R=60)
    from flatland.world import _subpath_ranges
    assert len(_subpath_ranges(hall[0].points, 1e-6)) == 4  # four entrances
    assert len(hall[1].points) == 8 * 4  # two jambs each
    sq = world.building("square_house", p(-558, 38), R=6)
    assert isinstance(sq, world.SquareHouse)


def test_building_doors():
    W = lambda a, b: float(np.linalg.norm(b - a))  # noqa: E731
    hall = world.building("hall", p(0, 0), R=60)
    assert isinstance(hall, world.Building) and hall._door_names() == ["n", "e", "s", "w"]
    for name, want in (("N", p(0, 59.5)), ("E", p(59.5, 0)), ("S", p(0, -59.5)), ("W", p(-59.5, 0))):
        assert close(hall.door(name), want, 0.5) and abs(W(*hall.doorway(name)) - 6.0) < 1e-9
    assert close(hall.door("north"), hall.door(0)) and len(hall.doorways) == 4
    assert hall.outside("S")[1] < hall.door("S")[1] < hall.inside("S")[1]
    ch = world.TOWN.building("chamber")  # the Council Chamber's doors (script/s18.md LR4)
    assert ch._door_names() == ["s", "n"] and close(ch.door("N")[0], 0) and ch.door("N")[1] > 17
    assert world.building("chamber", p(8, 2.2), R=4.0)._door_names() == ["s"]  # a seminary room
    th = world.building("theater", p(-558, 124), R=10)
    assert close(th.stage.points[[0, -1]], [p(-563, 128.8), p(-553, 128.8)])  # s08 shot 25
    assert abs(W(*th.doorway("south")) - 1.4) < 1e-9 and th.door("south")[1] < 115
    mf = world.TOWN.building("manufactory")
    assert abs(W(*mf.doorway("south")) - 1.4) < 1e-9 and close(mf.door("south"), p(520, -300 - 8 * np.cos(np.pi / 8)))
    school = world.TOWN.building("school")
    assert close(school.door("men"), school.door()) and close(school.door(), p(-520, 160 - 8 * np.cos(np.pi / 6)))
    gym = world.building("gymnasium", p(420, 140), R=12)  # script/s11.md LR11
    a, b = gym.gate
    assert close(sorted([a[1], b[1]]), [139.2, 140.8], 1e-6) and close(a[0], 408.23, 0.01)
    assert len(gym.cots) == 9 and close(gym.cot_centers[0], p(420, 140))
    assert close([np.linalg.norm(q - p(420, 140)) for q in gym.cot_centers[1:]], [7.0] * 8)
    cot = gym.cots[1].points.reshape(-1, 4, 3)
    assert close(sorted({round(W(c[0], c[3]), 6) for c in cot}), [0.6, 1.0])
    for c_ in gym.cots[1:]:  # the way in from the gate stays clear (s11 shot 11's file, y 140)
        q = c_.points
        assert not ((q[:, 0] < 414.4) & (np.abs(q[:, 1] - 140.0) < 0.6)).any()
    for c_ in gym.cots:  # and no cot lies under s11.026's magnifier (r 1.5 at (424.8, 142.4))
        assert np.linalg.norm(c_.points - p(424.8, 142.4), axis=1).min() > 1.5 + 0.2
    hosp = world.building("hospital", p(6.5, -4.4), R=3.2, door_side="W")  # script/s03.md LR5
    a, b = hosp.gate
    assert min(a[1], b[1]) < -4.4 - 0.45 < -4.4 + 0.45 < max(a[1], b[1])  # the file passes
    assert hosp.door()[0] < 4.0 and isinstance(hosp.shut_gate(), m.Animation)
    assert close(world.building("hospital", p(0, 0), R=14).door(), p(0, -14 * np.cos(np.pi / 7)))
    cell = world.building("cell", p(214, -246.04), R=1.8, door="NE", door_width=1.1)
    assert cell.is_shut() and abs(W(*cell.doorway("NE")) - 1.1) < 1e-9
    assert close(cell.outside(distance=0.8), p(215.33, -244.21), 0.01)  # script/s22.md
    assert close(cell.inside(distance=0.6), p(214.50, -245.35), 0.01)
    assert world.building("cell", p(0, 0), R=1.8)._door_names() == []  # closed (§ 5's)
    prison = world.building("prison", p(210, -230), R=36, door_cells=(4.0, 8.0))
    assert set(prison.cells) == {4.0, 8.0} and prison.cells[4] is prison.cells[4.0]
    assert close(prison.cells[4.0].door(), cell.door(), 0.01) and prison.cells[8.0].is_shut()
    n_closed = len(world._subpath_ranges(prison.closed_cells.points, 1e-6))
    assert n_closed == 10 and close(prison.door(), p(210, -248), 1e-6)
    icon = world.building("prison", p(0.4, -5.0), R=2.4, door_side="W", interior=False)
    assert close(icon.door(), p(-0.64, -4.40), 0.01) and len(icon.submobjects) == 3  # s12
    small = world.building("prison", p(0.4, -5.0), R=2.4, door_side="W")  # no room for a cell
    assert len(small.closed_cells.points) == 0 and close(small.door(), icon.door())
    xs = np.concatenate([leaf.points[:, 0] for leaf in small.family_members_with_points()])
    assert xs.min() > 0.4 - 2.4 - 1e-6 and xs.max() < 0.4 + 2.4 + 1e-6
    assert world.building("theater", p(0, 0), R=10, interior=False).__dict__.get("stage") is None
    uni = world.TOWN.building("university")
    assert isinstance(uni, world.University) and uni.hall("N") is uni.halls["N"]
    assert close(uni.halls["N"].center, p(260, 235)) and close(uni.halls["E"].center, p(285, 210))
    assert close(uni.hall("N").door(), p(260, 235 - 9 * np.cos(np.pi / 6)), 1e-6)  # s10 shot 19
    assert close(uni.hall("W").door(), p(235 + 9 * np.cos(np.pi / 6), 210), 1e-6)  # its east side
    assert close(uni.hall("east").door()[1], 210) and uni.hall("E").door()[0] < 285
    assert close(uni.door("W"), p(260 - 40 * np.cos(np.pi / 8), 210), 1e-6)  # the west gate
    assert uni.hall("W").label == "Sight Recognition"
    lab = uni.hall("N").labeled()
    assert close(lab.get_center(), p(260, 234.25), 1e-6)
    assert isinstance(uni.hall("W").shut(), m.Animation)
    bar = world.TOWN.building("barracks")
    assert bar._door_names() == ["barracks", "magazine"] and bar.door("barracks")[0] < 160
    pal = world.TOWN.building("palace")
    assert pal._door_names() == ["s", "inner"] and pal.door("inner")[1] > pal.door("s")[1]
    try:
        world.building("school", p(0, 0), R=8, colour="red")
        raise AssertionError("an unknown keyword")
    except TypeError:
        pass
    store = {}

    def construct(sc):
        sc.add(uni, prison, ch)
        sc.play(uni.hall("W").shut(), prison.cells[4.0].open(), ch.shut(0), ch.shut(1))
        store["a"] = (uni.hall("W").is_shut(), prison.cells[4.0].is_shut(), ch.is_shut("N"))
        sc.play(prison.cells[4.0].shut(), ch.open("S"))
        store["b"] = (prison.cells[4.0].is_shut(), ch.is_shut("S"))

    _run(construct)
    assert store == {"a": (True, False, True), "b": (True, False)}, store


def test_cemetery():
    cem = world.building("cemetery", p(470, 140), R=40)
    assert isinstance(cem, world.Cemetery) and cem.z_index == st.Z.MAP
    ys = sorted({round(float(q[1]), 6) for q in cem.slots}, reverse=True)
    assert np.allclose(-np.diff(ys), 1.5) and 139.25 in ys  # s11 shot 8 tracks along y 139.25
    xs = sorted({round(float(q[0]), 6) for q in cem.slots})
    assert np.allclose(np.diff(xs), 1.2) and 450 < xs[0] < xs[-1] < 490
    stones = cem.stones.points.reshape(-1, 4, 3)
    assert np.allclose(np.linalg.norm(stones[:, 3] - stones[:, 0], axis=1), 0.6)
    row = sorted(float((s[0][0] + s[3][0]) / 2) for s in stones if abs(s[0][1] - ys[0]) < 1e-6)
    filled = [x for x in xs if any(abs(x - r) < 1e-6 for r in row)]
    missing = [i for i, x in enumerate(xs) if x not in filled]
    assert missing == [9, 19, 29], missing  # every tenth place empty
    slot = cem.next_slot()
    assert slot is not None and abs(slot[1] - ys[-1]) < 1e-9  # the last (southern) row
    n0 = len(cem.added)
    sc_store = {}

    def construct(sc):
        sc.add(cem)
        sc.play(cem.add_stone(run_time=0.8))
        leaf = cem.added[-1]
        sc_store["ends"] = leaf.points[[0, -1]].copy()
        sc_store["op"] = float(leaf.stroke_opacity)

    _run(construct)
    assert len(cem.added) == n0 + 1 and sc_store["op"] == 1.0
    assert close(sc_store["ends"], [slot - p(0.3, 0), slot + p(0.3, 0)], 1e-6)
    assert not close(cem.next_slot(), slot)
    full = world.Cemetery(p(0, 0), R=10, fill=1.0, gap_every=0)
    assert full.next_slot() is None and isinstance(full.add_stone(), m.Wait)


def test_hills():
    h = world.hills((25.0, -2.0, 29.0, 1.2), seed=11, mines=2)  # s11 room 4
    assert isinstance(h, world.Hills) and h.caverns is h[1] and h.outlines is h[0]
    pts = h.outlines.points
    assert pts[:, 0].min() >= 25.0 - 1e-6 and pts[:, 0].max() <= 29.0 + 1e-6
    assert pts[:, 1].min() >= -2.0 - 1e-6 and pts[:, 1].max() <= 1.2 + 1e-6
    holes = [q for leaf in h.caverns for q in leaf.points]
    assert len(h.caverns) >= 1 and len(holes) > 0
    st.set_shot(st.CITY)
    big = world.building("hills", world.TOWN.place("hills"), R=700)  # s18
    big.restroke()
    assert len(big.caverns) == 7 and all(leaf.stroke_width > 0 for leaf in big.caverns)
    assert close(big.caverns[0].stroke_width, st.Shot(st.CITY).sw(1.5))  # seen from CITY height
    st.set_shot(st.ROOM)
    assert big.z_index == st.Z.MAP and big.sight_static


def test_places():
    T = world.TOWN
    assert close(T.place("hall"), p(0, 0)) and close(T.place("square_house"), p(-558, 38))
    assert close(T.place("prison"), p(210, -230)) and T.PLACES["prison"].size == 36
    assert close(T.place("theater"), p(-558, 124))
    assert T.PLACES["hall"].sections == ("s10", "s18", "s22")
    for name, pl in T.PLACES.items():
        assert pl.name == name
    for key in ("square_house", "neighbor_house", "circle_house", "theater", "chromatistes_house"):
        assert key in T.PLACES  # bible § 11.4 (script/s17.md LR3)


def test_chromatistes_house():
    T = world.TOWN
    pl = T.PLACES["chromatistes_house"]
    assert pl.shape == "house" and pl.size == 6.0 and close(pl.center, p(-306, 152))
    rect = (-386, 107, -226, 197)
    for q in T.lots(rect):  # its lots (x −306, y 144, 152, 160) are left out
        assert not (q[0] == -306 and q[1] in (144, 152, 160)), q
    assert any(q[0] == -306 and q[1] == 136 for q in T.lots(rect))
    full = T.build(rect, detail="full")
    house = full.places["chromatistes_house"]
    assert isinstance(house, world.House) and house.R == 6.0 and close(house.center_point, p(-306, 152))
    plan = T.build((-320, 140, -292, 164), detail="plan")
    roofs = plan[0].points.reshape(-1, 4, 3)
    assert any(close(r[3], p(-306, 158)) for r in roofs)  # its apex, R 6
    blocks = T.build(rect, detail="blocks")
    assert len(blocks.family_members_with_points()) >= 2
    skipped = T.build(rect, detail="full", skip=("chromatistes_house",))
    assert "chromatistes_house" not in skipped.places


def test_lots():
    T = world.TOWN
    rect = (-640, -20, -476, 100)
    lots = T.lots(rect)
    assert lots and [tuple(q) for q in lots] == [tuple(q) for q in T.lots(rect)]
    for q in lots:
        assert q[0] % 18 == 0 and q[1] % 8 == 0 and q[1] % 80 != 0
        assert np.linalg.norm(q - T.place("square_house")) > 6 + 3.5
        assert np.linalg.norm(q - T.place("theater")) > 10 + 3.5
    col = sorted(q[1] for q in lots if q[0] == -576)
    gaps = np.diff(col)
    assert 8.0 in gaps  # neighbors 8 apart: 1.67 u between a floor and the next roof
    assert abs((8 - 3.5 - 3.5 * np.cos(np.pi / 5)) - 1.67) < 0.01
    allots = T._all_lots()
    assert np.all(np.hypot(allots[:, 0], allots[:, 1]) > 63.5)  # the Hall's ground
    assert not np.any((np.abs(allots[:, 0] + 300) < 30) & (np.abs(allots[:, 1] + 40) < 20))


def test_street_points():
    T = world.TOWN
    rect = (-610, 45, -488, 115)  # s01 shot 2
    pts = T.street_points(rect, 40, seed=2)
    assert len(pts) == 40 and [tuple(q) for q, _ in pts] == [tuple(q) for q, _ in T.street_points(rect, 40, seed=2)]
    qs = np.array([q for q, _ in pts])
    d = np.linalg.norm(qs[:, None, :2] - qs[None, :, :2], axis=2) + np.eye(len(qs)) * 99
    assert d.min() >= 1.0  # at least 1 u apart
    houses = [world.House(c) for c in T.lots(rect)]
    for q, heading in pts:
        on_ns = abs((q[0] - 9) / 18 - round((q[0] - 9) / 18)) < 1e-9
        on_ew = abs(q[1] / 80 - round(q[1] / 80)) < 1e-9
        assert on_ns or on_ew, q
        assert (abs(abs(heading) - np.pi / 2) < 1e-9) if on_ns else (heading in (0.0, np.pi)), (q, heading)
        assert rect[0] <= q[0] <= rect[2] and rect[1] <= q[1] <= rect[3]
        assert not any(_inside(h.vertices(), q) for h in houses), q
        assert np.linalg.norm(q - T.place("theater")) > 10 + 1.0  # clear of the Theater
    few = T.street_points((-551, 30, -547, 33), 50, seed=1)  # a 3 u stretch of one street
    assert 1 <= len(few) <= 4 and all(close(q[0], -549) for q, _ in few)
    assert T.street_points((-560, 30, -555, 33), 5) == []  # no street in it
    assert T.street_points((900, 900, 950, 950), 5) == []  # outside the city


def test_build_details():
    T = world.TOWN
    rect = (-590, 50, -526, 92)
    plan = T.build(rect, detail="plan")
    assert len(plan.family_members_with_points()) == 3  # roofs, walls, the Women's doors
    full = T.build(rect, detail="full")
    assert any(isinstance(h, world.House) for h in full)
    plan2 = T.build((-640, -20, -476, 100), detail="plan")
    roofs, walls = plan2[0], plan2[1]
    assert isinstance(roofs, world.Lines) and isinstance(walls, world.Lines)
    blocks = T.build((-640, -20, -476, 100), detail="blocks")
    assert len(blocks.family_members_with_points()) >= 1
    skipped = T.build((-570, 30, -546, 46), detail="plan", skip=("square_house",))
    assert len(skipped[0].points) < len(T.build((-570, 30, -546, 46), detail="plan")[0].points)


def test_plan_women_doors():
    T = world.TOWN
    rect = (-600, 0, -440, 120)  # the last shot of § 4
    plan = T.build(rect, detail="plan")
    n_houses = len(T.lots(rect)) + sum(1 for p_ in T._places_in(rect, ()) if p_.shape in ("house", "square_house"))
    jambs = plan.women_doors.points.reshape(-1, 4, 3)
    assert plan.women_doors is plan[2] and len(jambs) == 2 * n_houses
    assert np.allclose(np.linalg.norm(jambs[:, 3] - jambs[:, 0], axis=1), 0.12)
    walls = plan[1].points.reshape(-1, 4, 3)
    assert len(walls) == 7 * n_houses  # five walls and the Men's jambs
    h = world.House(p(-576, 64))
    a, b = h.doorway("women")
    mids = (jambs[:, 0] + jambs[:, 3]) / 2
    assert any(close(q, a, 1e-6) for q in mids) and any(close(q, b, 1e-6) for q in mids)
    assert "theater" in plan.places and isinstance(plan.places["theater"], world.Building)


# ── tablets ─────────────────────────────────────────────────────────────────────────────


def test_tablet_ticks():
    t = world.tablet(p(45.0, -0.3), length=2.6, marks=14, seed=3)  # s11 room 6
    assert isinstance(t, world.Tablet) and t.base is t[0] and t.marks is t[1]
    assert close(t.base.points[[0, -1]], [p(43.7, -0.3), p(46.3, -0.3)])
    segs = [s for leaf in t.marks for s in leaf.points.reshape(-1, 4, 3)]
    assert len(segs) == 14
    lengths = [np.linalg.norm(s[3] - s[0]) for s in segs]
    assert min(lengths) >= 0.03 - 1e-9 and max(lengths) <= 0.12 + 1e-9
    assert all(43.7 + 0.13 - 1e-9 <= s[0][0] <= 46.3 - 0.13 + 1e-9 for s in segs)
    ops = [float(leaf.stroke_opacity) for leaf in t.marks]
    assert set(ops) <= set(world.Tablet.BANDS) and len(t.marks) == len(set(ops))  # one path a band
    assert close(t.marks[0].stroke_width, st.shot().sw(3.0)) and close(t.base.stroke_width, st.shot().sw(2.0))
    seen = t.seen()
    marks = np.isclose(seen.rgb, st.EDGE.to_rgb(), atol=1e-6).all(axis=1)
    assert marks.sum() == 14 and (~marks).sum() == 15  # 14 marks, the base between them
    assert np.isclose(seen.luminance[~marks], 0.45).all()
    want = sorted((op - 0.25) / 0.75 for leaf in t.marks for op in [float(leaf.stroke_opacity)]
                  for _ in range(len(leaf.points) // 4))
    assert close(sorted(seen.luminance[marks, 0]), want)  # opacity = 0.25 + 0.75 luminance
    total = sum(np.linalg.norm(s[1] - s[0]) for s in seen.segments)
    assert abs(total - 2.6) < 1e-6  # the marks and the base pieces tile the line
    reg = world.tablet(p(0, 0), length=12.0, marks=40, seed=5)  # s12's registers: cheap
    assert len(reg.family_members_with_points()) <= 5
    try:
        t.write(0, (0.1, 0.2, 1.0))
        raise AssertionError("writing on a counted tablet")
    except ValueError:
        pass


def test_tablet_marks_and_bundle():
    cube = [(0.49, 0.51, 1.0)]
    t = world.tablet(p(214.15, -246.24), length=0.9, angle=np.pi / 2, marks=cube)  # s22's cell
    leaf = t.marks[0]
    a, b = leaf.points[0], leaf.points[-1]
    assert close(np.linalg.norm(b - a), 0.018) and close((a + b) / 2, p(214.15, -246.24), 1e-9)
    assert close(leaf.stroke_opacity, 1.0)
    dot = world.tablet(p(0, 0), length=1.0, marks=[(0.5, 0.5, 0.2)])
    q = dot.marks[0].points
    assert close(np.linalg.norm(q[-1] - q[0]), world.Tablet.DOT) and close(dot.marks[0].stroke_opacity, 0.4)
    empty = world.tablet(p(0, 0), length=1.0, marks=())
    assert len(empty.marks) == 0 and len(empty.seen().segments) == 1
    book = world.tablet(p(6.0, -2.6), length=0.8, marks=6, bundle=5)  # s12's closed volume
    assert len(book.submobjects) == 3 and len(world._subpath_ranges(book.base.points, 1e-9)) == 5
    cover = book.cover.points
    assert cover[:, 0].max() - cover[:, 0].min() > 0.8 and len(book.seen().segments) == 4
    try:
        book.write(0, (0.1, 0.2, 1.0))
        raise AssertionError("writing in a closed book")
    except ValueError:
        pass


def test_tablet_animations():
    page = world.tablet(p(0, 0), length=0.8, angle=np.pi / 2, marks=())
    grow = page.write(0, (0.05, 0.25, 1.0), run_time=0.25)
    assert isinstance(grow, m.Transform) and float(page.marks[0].stroke_opacity) == 0.0  # hidden
    chain = m.Succession(*(page.write(i, (0.05 + 0.25 * i, 0.25 + 0.25 * i, 0.6), run_time=0.2)
                           for i in range(1, 3)))
    lesson = world.tablet(p(3, 0), length=1.0, marks=())  # s21.027
    steps = [lesson.write(0, (0.48, 0.52, 1.0)), lesson.rewrite(0, (0.25, 0.75, 0.9)),
             lesson.rewrite(0, (0.05, 0.27, 1.0), (0.28, 0.50, 0.6), (0.51, 0.73, 1.0),
                            (0.74, 0.96, 0.6))]
    assert len(lesson._leaves) == 4 and len(lesson.marks) == 4
    store = {}

    def construct(sc):
        sc.add(page, lesson)
        sc.play(grow)
        sc.play(chain)
        sc.play(m.Succession(*steps))
        store["page"] = [leaf.points[[0, -1]].copy() for leaf in page.marks]
        store["ops"] = [float(leaf.stroke_opacity) for leaf in lesson.marks]
        store["lesson"] = [leaf.points[[0, -1]].copy() for leaf in lesson.marks]
        sc.play(m.LaggedStart(*(page.pulse(i) for i in range(3)), lag_ratio=0.3))
        store["after_pulse"] = float(page.marks[0].stroke_width)
        sc.play(lesson.erase(run_time=0.3))
        store["erased"] = [float(leaf.stroke_opacity) for leaf in lesson.marks]
        sc.play(lesson.write(0, (0.4, 0.6, 1.0), run_time=0.3))
        store["rewritten"] = len(lesson.marks)

    _run(construct)
    a, b = store["page"][0]
    assert close(a, p(0, -0.4 + 0.04), 1e-6) and close(b, p(0, -0.4 + 0.2), 1e-6)  # grew from its start
    assert close(store["page"][2], [p(0, -0.4 + 0.44), p(0, -0.4 + 0.6)], 1e-6)
    assert close(store["ops"], [1.0, 0.7, 1.0, 0.7])
    assert close(store["lesson"][1], [p(2.5 + 0.28, 0), p(2.5 + 0.50, 0)], 1e-6)
    assert close(store["after_pulse"], page._leaves[0]._w0)  # settled
    assert store["erased"] == [0.0] * 4 and store["rewritten"] == 1  # the faded marks pruned
    # the strip sees a pulse brighter at its peak
    t = world.tablet(p(0, 0), length=1.0, marks=[(0.4, 0.6, 1.0)])
    t.marks[0].set_stroke(width=t.marks[0]._w0 * 1.6)
    assert t.seen().luminance.max() > 1.5
    # a pulse that takes over a write still running (the later animation on a mobject wins)
    # settles on the mark as written
    late = world.tablet(p(0, 0), length=1.0, marks=())
    store2 = {}

    def overlap(sc):
        sc.add(late)
        sc.play(m.AnimationGroup(late.write(0, (0.2, 0.8, 0.6), run_time=1.0),
                                 m.Succession(m.Wait(0.3), late.pulse(0, run_time=0.4))))
        leaf = late.marks[0]
        store2["end"] = (leaf.points[[0, -1]].copy(), float(leaf.stroke_opacity),
                         float(leaf.stroke_width), leaf._w0)

    _run(overlap)
    ends, op, width, w0 = store2["end"]
    assert close(ends, [p(-0.3, 0), p(0.3, 0)], 1e-6) and abs(op - 0.7) < 1e-6 and close(width, w0)


# ── trees, rain, fog, the South, the compass, the glass, props ──────────────────────────


def test_tree():
    t = world.tree(p(2, 3), height=3.0, branches=6, seed=4)
    trunk = t[0].points
    assert close(trunk[0], p(2, 3)) and close(trunk[-1], p(2, 6))
    br = t[1].points.reshape(-1, 4, 3)
    assert len(br) == 12
    lengths = []
    for c in br:
        d = c[3] - c[0]
        assert d[1] > 0  # toward the North
        ang = np.degrees(np.arctan2(abs(d[0]), d[1]))
        assert abs(ang - 35) < 1e-6
        lengths.append(np.linalg.norm(d))
    assert lengths[0] > lengths[-1]  # shortening toward the top
    t.restroke(st.Shot(st.STREET))
    assert close(t[0].stroke_width, st.Shot(st.STREET).sw(2.0))
    assert close(t[1].stroke_width, st.Shot(st.STREET).sw(1.5))


def test_rain():
    houses = [world.House(p(0, 0)), world.House(p(18, 0))]
    area = (-10.0, -8.0, 26.0, 10.0)
    r = world.Rain(area=area, blockers=houses, seed=2)
    n = len(r.x)
    assert abs(n - 0.5 * 36 * 18) <= 1
    pts = r.points.reshape(-1, 4, 3)
    assert len(pts) > 0.8 * n
    for h in houses:  # no streak inside a house
        poly = h.vertices()
        mids = (pts[:, 0] + pts[:, 3]) / 2
        assert not any(_inside(poly, q) for q in mids)
    heads0 = r.head.copy()
    r.start()
    assert r.updaters
    r._advance(1 / 30)
    moved = np.isclose(r.head, heads0 - 9.0 / 30)
    assert moved.mean() > 0.9
    for _ in range(90):  # three seconds: streaks never fall through a roof
        r._advance(1 / 30)
        pts = r.points.reshape(-1, 4, 3)
        mids = (pts[:, 0] + pts[:, 3]) / 2
        for h in houses:
            assert not any(_inside(h.vertices(), q) for q in mids)
    # the ground just South of a house stays dry
    pts = r.points.reshape(-1, 4, 3)
    lo = np.minimum(pts[:, 0, 1], pts[:, 3, 1])
    dry = (np.abs(pts[:, 0, 0]) < 2.5) & (lo < -2.9) & (lo > -2.9 - 2.5)
    assert dry.sum() == 0
    r.stop()
    assert not r.updaters and not r.has_points()
    assert len(r.seen().segments) == 0


def test_rain_follows_frame():
    sc = m.Scene()
    fr = sc.camera.frame
    fr.scale(30 / fr.width).move_to(p(100, 50))
    r = world.Rain(frame=fr, seed=1)
    x0, y0, x1, y1 = r._area_now()
    assert x0 < 85 and x1 > 115 and y0 < 50 - 8.4 and y1 > 50 + 8.4
    assert abs(len(r.x) - 0.5 * (x1 - x0) * (y1 - y0)) <= 1


def test_rain_begin_end():
    houses = [world.House(p(0, 0))]
    rain = world.Rain(area=(-10, -8, 10, 8), blockers=houses, seed=4)
    begin = rain.begin(sweep=True)
    assert isinstance(begin, m.Animation) and begin.run_time == 0.1
    assert float(rain.stroke_opacity) == 0.0 and not rain.updaters  # hidden until its cue
    store = {}

    def construct(sc):
        sc.add(rain)
        sc.play(m.Wait(0.3))
        store["before"] = (float(rain.stroke_opacity), bool(rain.updaters))
        sc.play(rain.begin(sweep=True), m.Wait(1.0))  # the rain arrives on a word
        store["during"] = (float(rain.stroke_opacity), bool(rain.updaters), rain.has_points())
        store["front"] = rain._front
        sc.play(rain.end(drain=False))
        store["after"] = (bool(rain.updaters), rain.has_points())

    _run(construct)
    assert store["before"] == (0.0, False), store
    assert store["during"] == (0.45, True, True), store
    assert store["front"] is not None and store["front"] < 8 + 1e-9  # sweeping down
    assert store["after"] == (False, False), store
    drain = world.Rain(area=(-5, -5, 5, 5), seed=1).start()
    _run(lambda sc: (sc.add(drain), sc.play(drain.end(drain=True)), sc.wait(1.6)))
    assert not drain.updaters  # the last streaks fell out and the updater went


def test_fog_wash():
    f = world.FogWash((0, 0, 30, 17), opacity=0.08)
    assert close([f.get_left()[0], f.get_right()[0]], [0, 30], 1e-6)  # its area, no more
    assert close(f.height, 17, 1e-6)
    assert abs(f.mean_alpha * float(f.get_fill_opacity()) - 0.08) < 1e-6
    assert f.z_index == st.Z.FOG
    a = f.drift(10.0)  # 1.5 u west: widened now, east, from the noise's continuation
    assert f.get_right()[0] >= 31.5 - 1e-6 and f.get_right()[0] < 31.5 + 0.2
    assert close(f.get_left()[0], 0, 1e-6)
    sc = m.Scene()
    sc.add(f)
    c0 = f.get_center()
    sc.play(a)
    assert close(f.get_center() - c0, p(-1.5, 0), 1e-6)
    assert f.get_right()[0] >= 30 - 1e-6  # the area stays covered
    seam = f._rgba[:, f._tile.shape[1] - 1:f._tile.shape[1] + 1, 3].astype(float)
    inner = f._rgba[:, 10:12, 3].astype(float)  # the noise is smooth across the seam
    assert np.abs(np.diff(seam, axis=1)).mean() < 3 * np.abs(np.diff(inner, axis=1)).mean() + 1.0


def test_fog_wash_diagram_and_drifts():
    """The washes of script/s06.md stay inside their areas; s05.063's and s06.007's drifting
    washes keep their frames covered (the image widens as each drift is written)."""
    for area in ((-6.2, -0.3, 6.2, 3.4), (-6.6, -0.2, -1.4, 2.4), (0.6, -0.8, 4.4, 2.8),
                 (4.4, -1.4, 11.6, 5.8)):
        f = world.FogWash(area, opacity=0.08)
        assert close([f.get_left()[0], f.get_right()[0]], [area[0], area[2]], 1e-6), area
    street = world.FogWash((-716, 511, -684, 529), opacity=0.10)  # s06.007, the frame
    store = {}

    def construct(sc):
        fr = sc.camera.frame
        fr.scale(st.STREET / fr.width).move_to(p(-700, 520))
        sc.add(street)
        sc.play(street.drift(15.0))
        store["street"] = (float(street.get_left()[0]), float(street.get_right()[0]))
        five = world.FogWash((1.0, -2.0, 6.2, 2.8), opacity=0.10)  # s05.063
        sc.play(m.AnimationGroup(m.FadeIn(five), five.drift(5.0)))
        sc.play(m.Succession(five.drift(1.5), five.drift(1.5)))  # two drifts in one play
        store["five"] = (float(five.get_left()[0]), float(five.get_right()[0]),
                         float(five.get_fill_opacity()), five._opacity)

    _run(construct)
    assert store["street"][0] <= -716 and store["street"][1] >= -684 - 1e-6, store
    left, right, op, want = store["five"]
    assert left <= 1.0 - 1.2 + 1e-6 and right >= 6.2 - 1e-6 and abs(op - want) < 1e-6, store
    explicit = world.FogWash((0, 0, 10, 6), margin=5.0)  # a reach given at once is kept
    assert close(explicit.get_right()[0], 15, 1e-6)


def test_fog_roll_in():
    fog = world.FogWash((-6.2, -0.3, 6.2, 3.4), opacity=0.12)  # s06.006
    target = float(fog.get_fill_opacity())
    roll = fog.roll_in(run_time=1.5)
    assert float(fog.get_fill_opacity()) == 0.0  # hidden until the cue
    bands = [an.mobject for an in roll.animations[:-1]]
    assert len(bands) == world.FogWash.BANDS and roll.animations[-1].mobject is fog
    alphas = np.sum([b.pixel_array[..., 3].astype(float) for b in bands], axis=0)
    assert np.abs(alphas - fog._rgba[..., 3]).max() <= world.FogWash.BANDS / 2  # they tile it
    edge, middle = bands[0].pixel_array[..., 3], bands[-1].pixel_array[..., 3]
    assert edge[:, 0].max() > 0 and middle[:, 0].max() == 0  # the front starts at the edges
    still = world.FogWash((-6.2, -0.3, 6.2, 3.4), opacity=0.12, margin=0)  # a diagram's
    assert close(still.get_right()[0], 6.2, 1e-6) and still.margin == 0.0
    assert len(still.roll_in(run_time=1.0).animations) == world.FogWash.BANDS + 1
    store = {}

    def construct(sc):
        sc.play(roll)
        store["op"] = float(fog.get_fill_opacity())
        store["bands_left"] = sum(1 for b in bands if b in sc.mobjects)
        store["fog_in"] = fog in sc.mobjects

    _run(construct)
    assert abs(store["op"] - target) < 1e-9 and store["bands_left"] == 0 and store["fog_in"], store


def test_south_field_and_compass():
    sf = world.south_field((0, 0, 20, 10), spacing=2.0)
    assert len(sf) == 5
    seg = sf[0].points.reshape(-1, 4, 3)
    shaft = seg[0]
    assert shaft[3][1] < shaft[0][1] and close(shaft[3][0], shaft[0][0])  # pointing South
    c = world.compass()
    assert c.get_right()[0] <= 8 * 16 / 9 / 2 - 0.5 + 1e-6 + 0.01
    assert c.get_top()[1] <= 4 - 0.5 + 0.01 and c.get_top()[1] > 2.0
    assert len(c) == 5


def test_south_field_gain():
    flat = world.south_field((-6.5, -3.6, 6.5, 3.2), spacing=0.9)
    sf = world.south_field((-6.5, -3.6, 6.5, 3.2), spacing=0.9, gain=2.5)  # s04.017
    shaft = lambda row: float(np.linalg.norm(row.points[3] - row.points[0]))  # noqa: E731
    assert close([shaft(r) for r in flat], [0.45 * 0.9] * len(flat))
    lengths = [shaft(r) for r in sf]
    assert all(b > a for a, b in zip(lengths, lengths[1:]))  # longer toward the South
    top_f = (3.2 - (3.2 - 0.45)) / 6.8
    assert close(lengths[0], 0.405 * (1 + 1.5 * top_f), 1e-9)
    ys = [float(r.points[0][1]) for r in sf]
    assert close(lengths[-1] / 0.405, 1 + 1.5 * (3.2 - (ys[-1] - lengths[-1] / 2)) / 6.8, 1e-6)


def test_hourglass():
    g = world.HourGlass(p(0, 0), size=0.8)
    sc = m.Scene()
    sc.add(g)

    def area(mob):
        q = mob.points[0::4][:, :2]
        return 0.5 * abs(np.dot(q[:, 0], np.roll(q[:, 1], -1)) - np.dot(q[:, 1], np.roll(q[:, 0], -1)))

    full = area(g.north_sand)
    sc.play(g.run(2.0, fraction=0.5))
    assert abs(g.amount_north - 0.5) < 1e-9
    assert abs(area(g.north_sand) / full - 0.5) < 0.05
    assert g.south_sand.get_center()[1] < 0 < g.north_sand.get_center()[1]
    sc.play(g.turn())
    assert abs(g.amount_north - 0.5) < 1e-9
    assert g.north_sand.get_center()[1] > 0 > g.south_sand.get_center()[1]
    sc.play(g.run(1.0, fraction=1.0))
    assert g.amount_north == 0.0


def test_hourglass_top_flow_stop():
    def area(mob):
        q = mob.points[0::4][:, :2]
        return 0.5 * abs(np.dot(q[:, 0], np.roll(q[:, 1], -1)) - np.dot(q[:, 1], np.roll(q[:, 0], -1)))

    full = area(world.HourGlass(p(0, 0), size=0.6).north_sand)
    third = world.HourGlass(p(0.21, 3.60), size=0.6, top=0.33)  # § 15's
    assert third.amount_north == 0.33 and abs(area(third.north_sand) / full - 0.33) < 0.03
    empty = world.HourGlass(p(0, 0), size=0.6, top=0.0)  # from § 16 on
    assert area(empty.north_sand) < 1e-6 and close(empty.neck(), p(0, 0))
    g = world.HourGlass(p(0, 0), size=0.6, top=0.5)
    store = {}

    def construct(sc):
        sc.add(g)
        assert g.flow(2.0) is g
        sc.wait(1.0)
        store["half"] = g.amount_north
        store["stream"] = float(g.stream.stroke_opacity)
        sc.wait(1.2)
        store["done"] = (g.amount_north, bool(g.updaters), float(g.stream.stroke_opacity))
        g.amount_north = 0.6
        g.flow(10.0, fraction=0.5)
        sc.wait(1.0)
        g.stop()
        store["stopped"] = g.amount_north
        sc.wait(0.5)
        store["still"] = (g.amount_north, bool(g.updaters))

    _run(construct)
    assert abs(store["half"] - 0.25) < 0.02 and store["stream"] == 0.8, store
    assert store["done"] == (0.0, False, 0.0), store
    assert abs(store["stopped"] - (0.6 - 0.3 * 0.1)) < 0.01, store
    assert store["still"] == (store["stopped"], False), store


def test_props():
    for kind, size in (("baton", 0.6), ("crown", 0.5), ("pencil", 0.6), ("gun", 1.2), ("pigment", 0.4)):
        pr = world.prop(kind, p(1, 2), heading=EAST)
        assert isinstance(pr, world.Prop) and pr.kind == kind and pr.z_index == st.Z.INANIMATE
        body = pr[0].points
        extent = body[:, 1].max() - body[:, 1].min() if kind == "crown" else body[:, 0].max() - body[:, 0].min()
        assert abs(extent - size) < 1e-6, (kind, extent)
        s = pr.seen()
        assert len(s.segments) > 0 and np.allclose(s.luminance, 0.45)
        big = world.prop(kind, p(0, 0), size=2 * size, heading=NORTH)
        pts = big[0].points
        ext = pts[:, 0].max() - pts[:, 0].min() if kind == "crown" else pts[:, 1].max() - pts[:, 1].min()
        assert abs(ext - 2 * size) < 1e-6, kind
    gun = world.prop("gun", p(0, 0))
    assert close(gun.seen().rgb[0], st.ABBOTT["vermilion"].to_rgb(), 1e-6)
    pig = world.prop("pigment", p(0, 0), color=st.JEWELS["cobalt"])
    assert close(pig.seen().rgb[0], st.JEWELS["cobalt"].to_rgb(), 1e-6)
    pencil = world.prop("pencil", p(0, 0), heading=EAST)
    assert len(pencil) == 2 and close(pencil[1].get_center(), p(0.3, 0)) and close(pencil[1].radius, 0.04)
    assert close(world.prop("baton", p(0, 0))[0].stroke_width, st.shot().sw(2.0))
    assert close(world.prop("pigment", p(0, 0))[0].stroke_width, st.shot().sw(1.5))  # s08 shot 8
    try:
        world.prop("sword", p(0, 0))
        raise AssertionError("an unknown prop")
    except ValueError:
        pass


def test_subpath_shim_identical():
    from manimgx.drawing import geometry

    from flatland.world import _subpath_ranges
    original = _subpath_ranges._original
    assert geometry.subpath_ranges is _subpath_ranges
    rng = np.random.default_rng(0)
    for _ in range(300):
        segs = []
        for _ in range(int(rng.integers(0, 40))):
            start = rng.normal(size=3)
            cur = start
            for _ in range(int(rng.integers(1, 5))):
                nxt = rng.normal(size=3)
                segs.append(np.array([cur, cur + (nxt - cur) / 3, cur + 2 * (nxt - cur) / 3, nxt]))
                cur = nxt
            if rng.random() < 0.4:
                segs.append(np.array([cur, cur, start, start + rng.normal(size=3) * 1e-8]))
        pts = np.concatenate(segs) if segs else np.zeros((0, 3))
        for atol, dims in ((1e-6, 3), (1e-6, 2), (1e-3, 3)):
            assert original(pts, atol, dims) == _subpath_ranges(pts, atol, dims)


# ── a two-second scene ──────────────────────────────────────────────────────────────────


class _WorldScene(m.Scene):
    def construct(self):
        fr = self.camera.frame
        self.add(fr)
        fr.scale(st.HOUSE / fr.width).move_to(p(-558, 40))
        st.set_shot(st.HOUSE)
        gr = world.Ground().fit(8 * 16 / 9)
        gr.scale(fr.height / 8).move_to(fr.get_center())
        fr.add(gr)
        sh = world.SquareHouse()
        town = world.TOWN.build((-575, 25, -541, 55), detail="plan", skip=("square_house",))
        rain = world.Rain(frame=fr, blockers=[sh], seed=5).start()
        glass = world.HourGlass(sh.room("study") + p(0.6, 0.0), size=0.6)
        fog = world.FogWash((-570, 30, -546, 50), opacity=0.08)
        self.add(town, sh, rain, glass, fog)
        self.play(glass.run(1.0, fraction=0.6), gr.tint(st.PEARL), fog.drift(1.0),
                  sh.shut("men"), sh.cupboard.open(), run_time=1.0)
        self.play(glass.turn(run_time=0.6), gr.untint(run_time=0.6), sh.open("men"))
        rain.stop(drain=True)
        self.wait(0.05)
        self.result = (rain, glass, sh)


def test_render_two_seconds():
    m.config.pixel_width, m.config.pixel_height = 960, 540
    sc = _WorldScene()
    film = sc.render()
    secs = film.frame_count / float(film.fps)
    assert 1.9 <= secs <= 2.2, secs
    rain, glass, sh = sc.result
    assert sh.is_shut("men") is False
    st.set_shot(st.ROOM)


# ── runner ──────────────────────────────────────────────────────────────────────────────



def test_painted_house_seen_in_its_colors():
    """Integration of pass 2 (the chroma builder's request, s08 LR5): a house painted by
    `chroma.paint_building` is seen in its sides' colors (its own roof and wall strokes are
    hidden), and in `STONE` once drained; doors keep their gaps."""
    from flatland import chroma

    st.set_shot(st.STREET)
    house = world.House(p(-306, 152), R=6.0)
    plain = house.seen()
    stone = np.array(m.ManimColor(st.STONE).to_rgb())
    assert np.allclose(plain.rgb, stone)
    anim = chroma.paint_building(house, [st.JEWELS[c] for c in chroma.CHROMATISTES])

    class S(m.Scene):
        def construct(self) -> None:
            self.add(house)
            self.play(anim)

    S().render()
    painted = house.seen()
    colors = {tuple(np.round(c, 4)) for c in painted.rgb}
    jewels = {tuple(np.round(m.ManimColor(st.JEWELS[c]).to_rgb(), 4)) for c in chroma.CHROMATISTES}
    assert jewels <= colors, (colors, jewels)
    assert len(painted.segments) == len(plain.segments), (len(painted.segments), len(plain.segments))
    drain = chroma.drain([house], run_time=0)

    class D(m.Scene):
        def construct(self) -> None:
            self.add(house)
            self.play(drain)

    D().render()
    assert np.allclose(house.seen().rgb, stone, atol=1e-3)
    sq_house = world.SquareHouse()
    assert np.allclose(sq_house.seen().rgb, stone)


def main() -> int:
    tests = [(k, v) for k, v in globals().items() if k.startswith("test_") and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"ok    {name}")
        except Exception:  # noqa: BLE001
            failed += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
        finally:
            st.set_shot(st.ROOM)
    print(f"\n{len(tests) - failed} passed, {failed} failed ({len(tests)} tests, test_world)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
