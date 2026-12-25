"""The course painter: pure parts, and the whole thing inside BeamNG.Earth's real map data, road tiles and grading.

Needs numpy and a BeamNG.Earth checkout: EARTH_ROOT (default ../../../ref, else skipped).
"""
import json
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COMPANION = os.path.dirname(HERE)
EARTH_ROOT = os.environ.get("EARTH_ROOT") or os.path.abspath(os.path.join(COMPANION, "..", "..", "ref"))
SERVER = os.path.join(EARTH_ROOT, "server")
sys.path.insert(0, SERVER)
sys.path.append(COMPANION)

try:
    import numpy as np
    HAVE_NP = True
except ImportError:
    HAVE_NP = False

os.environ["EARTHGPS_DIR"] = tempfile.mkdtemp(prefix="egps-")
os.environ["EARTHGPS_PREFETCH"] = "off"     # (no planner process racing the tests for their windows: prefetch_once is tested itself)

if HAVE_NP:
    from gpsd import courseroads as cr

LAT0, LON0 = 31.0, -115.5
KX = math.radians(1) * cr.R_EARTH * math.cos(math.radians(LAT0)) if HAVE_NP else 1
KY = math.radians(1) * cr.R_EARTH if HAVE_NP else 1


def corridor_clear():
    from gpsd import corridor
    return corridor.CLEAR_M


def route_clear():
    from gpsd import corridor
    return corridor.ROUTE_CLEAR_M


def mock_current(st, plan):
    from unittest import mock
    return mock.patch.object(st, "current", lambda *a, **k: plan)


def ll(x, y):
    return LAT0 + y / KY, LON0 + x / KX


def xy(lat, lon):
    return (np.asarray(lon) - LON0) * KX, (np.asarray(lat) - LAT0) * KY


# the test world: a course 6 km due east along y = 0; the ground (east x, north y):
#   x < 2000   flat open desert
#   2000-3000  a mapped dirt road runs along the course (no track wanted)
#   3500-4800  a hillside: 30 % side slope across the course
#   5000-6000  a canyon floor 10 m wide between steep walls
def ground(lat, lon):
    x, y = xy(lat, lon)
    z = np.zeros_like(x, dtype=np.float64)
    hill = (x >= 3500) & (x < 4800)
    z = np.where(hill, 0.30 * y, z)
    canyon = x >= 5000
    z = np.where(canyon, np.where(np.abs(y) > 5, (np.abs(y) - 5) * 1.5, 0.0), z)
    # the overpass at x 2500: a long flyover on 7 m embankments (a real overpass with headroom over the mapped road)
    emb = (np.abs(x - 2500) < 15) & (np.abs(y) >= 40) & (np.abs(y) <= 200)
    z = np.where(emb, 7.0, z)
    # the overpass at x 2700 over the same road in a cutting: a 60 m bridge whose ends stand at the cutting's top
    # edge, 8 m up (the user's Carretera Tijuana - Ensenada): BeamNG.Earth's road profile through each end takes in
    # the low ground of the cutting, so the deck stays a metre or so over the road
    cut = (np.abs(x - 2700) < 15) & (np.abs(y) >= 30) & (np.abs(y) <= 200)
    z = np.where(cut, 8.0, z)
    return z


@unittest.skipUnless(HAVE_NP, "numpy (the test world)")
class TestPure(unittest.TestCase):
    def test_ruts_follow_the_track_surface(self):
        """Ruts take the track's own nodes and heights (not every 8 m in straight lines: they cut into crests and
        floated over dips)."""
        from gpsd import ruts
        xs = np.arange(0.0, 200.1, 2.0)
        zs = 3.0 * np.sin(xs / 9.0)                         # rolling ground, a crest every ~57 m
        chunk = {"m": "m_dirt_road", "w": 6.0, "n": [[float(x), 0.0, float(z)] for x, z in zip(xs, zs)]}

        class Frame:
            def enu_to_geodetic(self, e, n_, u):
                return np.asarray(n_) / 111000.0, np.asarray(e) / 111000.0, u
        out = ruts.rut_chunks([chunk], Frame(), None, "on", [np.array([[-10.0, 0.0], [210.0, 0.0]])])
        self.assertEqual(len(out), 2, "a pair")
        for r in out:
            p = np.array(r["n"])
            self.assertGreaterEqual(len(p), len(xs) - 2, "the track's node density")
            want = np.interp(p[:, 0], xs, zs)
            self.assertLess(np.abs(p[:, 2] - want).max(), 0.01, "on the track's surface")
            self.assertAlmostEqual(abs(p[5, 1]), 0.95, places=2)
            self.assertNotIn("fixed", r, "draped on the ground like the track (not at its nodes' heights)")
        deck = dict(chunk, fixed=True)
        self.assertTrue(all(r.get("fixed") for r in ruts.rut_chunks([deck], Frame(), None, "on",
                                                                    [np.array([[-10.0, 0.0], [210.0, 0.0]])])),
                        "on a deck: its heights")

    def test_rutted_sections_braid(self):
        """Terrain 5's rutted sections (relief.ruts_at): the ruts there whatever the contrast, with braids beside the
        main pair that wander, the same wherever the world's frame is."""
        from gpsd import ruts
        xs = np.arange(0.0, 600.1, 2.0)
        chunk = {"m": "m_dirt_road", "w": 6.0, "n": [[float(x), 0.0, 0.0] for x in xs]}

        def make_frame(ox):
            class Frame:
                def enu_to_geodetic(self, e, n_, u):
                    return 31.0 + np.asarray(n_) / 111000.0, -115.0 + (np.asarray(e) + ox) / 95000.0, u
            return Frame()
        line = [np.array([[-10.0, 0.0], [610.0, 0.0]])]
        rutted = lambda xy: np.where(xy[:, 0] > 200.0, 1.0, 0.0)
        out = ruts.rut_chunks([chunk], make_frame(0.0), None, "auto", line, rutted_fn=rutted)
        self.assertGreaterEqual(len(out), 4, "the main pair over the rutted run, and braids")
        ys = [np.array(r["n"])[:, 1] for r in out]
        self.assertTrue(all(np.array(r["n"])[:, 0].min() >= 195.0 for r in out), "only over the rutted section")
        braids = [y for y in ys if np.ptp(y) > 0.05]
        self.assertTrue(braids, "braids wander")
        self.assertTrue(all(np.abs(y).max() < 0.95 + 0.4 + 0.31 for y in ys), "within the track")
        self.assertEqual(ruts.rut_chunks([chunk], make_frame(0.0), None, "auto", line), [],
                         "no rutted sections, no imagery: none")
        self.assertEqual(ruts.rut_chunks([chunk], make_frame(0.0), None, "off", line, rutted_fn=rutted), [], "Off")
        # the same chunk in another frame, 300 m on: the same braids at the same places on the Earth
        moved = dict(chunk, n=[[x - 300.0, 0.0, 0.0] for x in xs])
        out2 = ruts.rut_chunks([moved], make_frame(300.0), None, "auto", [line[0] - [300.0, 0.0]],
                               rutted_fn=lambda xy: rutted(xy + [300.0, 0.0]))
        key = lambda rs: sorted((round(p[0], 1), round(p[1], 2)) for r in rs for p in r["n"])
        self.assertEqual(key(out), key([dict(r, n=[[p[0] + 300.0, p[1], p[2]] for p in r["n"]]) for r in out2]))

    def test_ruts_never_wait_on_the_ground(self):
        """The road tiles' workers ask where the rutted sections are (State.ruts_at): only from relief windows
        already planned, never planning one (that asks for elevation from the block process, which may be waiting on
        those road tiles: 1.6.4's first build hung so, "roads & buildings 0/32", the user 2026-10-29)."""
        from gpsd import earthpatch as ep, courseroads as cr, relief as rf, paintfile
        was = os.environ.get("EARTHGPS_DIR")
        os.environ["EARTHGPS_DIR"] = tempfile.mkdtemp(prefix="egps-ruts-")     # (other tests drop it: a fresh folder)
        self.addCleanup(lambda: os.environ.__setitem__("EARTHGPS_DIR", was) if was is not None
                        else os.environ.pop("EARTHGPS_DIR", None))
        st = ep._State(None, None, None, None, None, None, None)
        c = cr.Course([(31.0 + i * 0.0009, -115.4) for i in range(40)], 1.0, "Hang", rf.RUTS_TV)
        c.rough = "extra"

        class P:
            paint = c
        st.current = lambda: P

        def never(*a, **k):
            raise AssertionError("planned a window from a road tile")
        st.window = st.elev = never
        st.md = object()                # (a road worker reads the map data too)
        la = np.array([31.001, 31.01]); lo = np.array([-115.4, -115.4])
        self.assertFalse(st.ruts_at(la, lo).any(), "nothing planned yet: none, at once")
        self.assertEqual(st.rwins, {})
        # planned (by the ground's own process, or the planner ahead of the car): read from disk
        pieces = lambda k: [{"w": 6.0, "ll": [[c.lon[i], c.lat[i]] for i in range(*c.inner(k))]}]
        os.makedirs(paintfile.windows_dir(c.cid), exist_ok=True)
        for k in range(c.nwin):
            prof = rf.window_profile(c, k, pieces(k), lambda *a: [], lambda la_, lo_: [0.0] * len(la_),
                                     lambda la_, lo_: [0.0] * len(la_))
            with open(os.path.join(paintfile.windows_dir(c.cid), f"r{k:06d}.json"), "w") as f:
                json.dump(prof, f)
        st.ruts_at(la, lo)
        self.assertTrue(st.rwins, "the planned windows used")

    def test_dirt_road_wear_by_setting(self):
        """BeamNG.Earth 1.8.2's dirt road wear by the course's terrain setting (earthpatch.dirt_wear, the user
        2026-11-06): Default BeamNG.Earth's own, the track too; Flat none anywhere; Baja, Mild, Rough, Extra the track
        unworn and the other roads leaning only rarely (lean_kept: about LEAN_SHARE of them, the same everywhere)."""
        from gpsd import earthpatch as ep
        E = ("earth", "earth", "earth")
        self.assertEqual(ep.dirt_wear(None, False), E, "no course: BeamNG.Earth's own")
        self.assertEqual(ep.dirt_wear("default", True), E)
        self.assertEqual(ep.dirt_wear("default", False), E)
        for mode in ("off", "auto", "mild", "on", "extra"):
            self.assertEqual(ep.dirt_wear(mode, True), (None, None, "smooth"), mode)
        self.assertEqual(ep.dirt_wear("off", False), (None, None, "smooth"))
        for mode in ("auto", "mild", "on", "extra"):
            self.assertEqual(ep.dirt_wear(mode, False), ("earth", "rare", "earth"), mode)
        import numpy as np
        rng = np.random.default_rng(3)
        kept = [ep.lean_kept([[float(x), float(y)]]) for x, y in rng.uniform(-50000, 50000, (4000, 2))]
        self.assertAlmostEqual(sum(kept) / len(kept), ep.LEAN_SHARE, delta=0.015)
        self.assertEqual(ep.lean_kept([[1234.5, -77.0], [0, 0]]), ep.lean_kept([[1234.5, -77.0]]), "its first point")
        self.assertFalse(ep.lean_kept([]))
        from gpsd import terrain
        a = terrain.seal("c", rough="on", earth="1.8.1-beta")
        b = terrain.seal("c", rough="on", earth="1.8.2-beta")
        self.assertNotEqual(terrain.seal("c", rough="default", earth="1.8.2-beta"), b)
        self.assertEqual(a, terrain.seal("c", rough="on", earth="1.8.1-beta"), "1.8.1's seals as they were")
        self.assertNotEqual(a, b)

    def test_one_planner_for_the_whole_server(self):
        """The heartbeat and the planner ahead of the car run in the server's own process only: a worker it spawns
        (which installs the painter while still named after its parent) never starts one (1.6.x on BeamNG.Earth 1.7:
        ten planners at once, roads & buildings stalled at 0, the user 2026-10-29)."""
        import multiprocessing
        from gpsd import earthpatch as ep
        self.assertTrue(ep._is_server_main(), "the server itself")
        with multiprocessing.get_context("spawn").Pool(1) as pool:
            self.assertFalse(pool.apply(ep._is_server_main), "a worker it started")

        class St:
            cache_dir = "x"
            prefetch_proc = None
        real = multiprocessing.current_process().name
        try:
            multiprocessing.current_process().name = "SpawnProcess-3"
            ep._start_prefetch(St())
        finally:
            multiprocessing.current_process().name = real
        self.assertIsNone(St.prefetch_proc, "a worker starts no planner")

    def test_kept_geotiles_sent_again_for_a_new_course(self):
        """BeamNG.Earth 1.7.2 keeps vegetation and far building geotiles in the game across rebases and teleports. For
        a new course the game drops its roads and trees and sends GEO_RESET (main.lua refreshRoads): BeamNG.Earth's
        connection then makes its vegetation and far buildings' trackers anew, so they are sent again into a game that
        has none of them (1.6.8-1.6.11 sent them again into the trees the game kept: trees in the sky, 2026-10-31).
        Every other message goes to BeamNG.Earth as before; an anchor's own tiles are left to the next world shift."""
        import sys
        import types
        from gpsd import earthpatch as ep

        class Tr:
            def __init__(self, *a, **kw):
                self.a, self.kw, self.closed = a, kw, False
                self.send_m, self.drop_m, self.geo = 100.0, 150.0, kw.get("geo", False)

            def close(self):
                self.closed = True

        class Conn:
            def __init__(self, geo):
                self.road_geo, self.far_geo = geo, geo
                self.roads, self.veg = Tr(), Tr(geo=geo)
                self.far, self.got = 0, []

            def make_far_trackers(self, geo):
                self.far += 1

            def dispatch(self, msg):
                self.got.append(msg["type"])
                return "theirs"
        earthd = types.ModuleType("earthd")
        earthd.Connection = Conn
        veg = types.ModuleType("vegetation")
        veg.Tracker = Tr
        was = {k: sys.modules.get(k) for k in ("earthd", "vegetation")}
        sys.modules["earthd"], sys.modules["vegetation"] = earthd, veg
        try:
            geo, plain = Conn(True), Conn(False)
            r0, v0 = geo.roads, geo.veg
            self.assertEqual(ep.refresh_geo(geo), ["vegetation", "far buildings"])
            self.assertTrue(v0.closed and geo.veg is not v0 and geo.veg.geo and geo.far == 1)
            self.assertEqual((geo.veg.a, geo.veg.kw), ((100.0, 150.0), {"geo": True}), "the same reach")
            self.assertIs(geo.roads, r0, "the roads: BeamNG.Earth's own roads_reset, just before")
            p0 = plain.veg
            self.assertEqual(ep.refresh_geo(plain), [], "an anchor's tiles: left to the next world shift")
            self.assertIs(plain.veg, p0)
            # the message
            self.assertTrue(ep._install_geo_reset())
            self.assertTrue(ep._install_geo_reset(), "once")
            c = Conn(True)
            v1 = c.veg
            self.assertEqual(c.dispatch({"type": "hello"}), "theirs")
            self.assertEqual(c.got, ["hello"], "BeamNG.Earth's messages as before")
            self.assertIsNone(c.dispatch({"type": ep.GEO_RESET}))
            self.assertEqual(c.got, ["hello"], "ours answered here")
            self.assertTrue(v1.closed and c.veg is not v1 and c.far == 1)
            self.assertEqual(ep.GEO_RESET, "offroad_geo_reset", "main.lua's M.GEO_RESET")
        finally:
            for k, v in was.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v

    def test_rut_contrast_and_runs(self):
        from gpsd import ruts
        de = ruts.delta_e(np.array([[214, 188, 150], [166, 143, 113], [92, 104, 60], [60, 60, 62]], float))
        self.assertLess(de[0], ruts.DE_MAX, "light desert sand: the track blends in")
        self.assertLess(de[1], 1.0)
        self.assertGreater(de[2], ruts.DE_MAX, "green scrub: the track shows")
        self.assertGreater(de[3], ruts.DE_MAX, "dark rock")
        s = np.arange(0.0, 400.0, 8.0)
        low = (s < 100) | ((s >= 116) & (s < 200)) | ((s >= 300) & (s < 320))
        self.assertEqual(ruts.runs(low, s), [(0, 24)], "a 16 m gap closed, a 20 m stretch dropped")
        xy = np.array([[0.0, 0.0], [10.0, 0.0], [20.0, 0.0]])
        self.assertTrue(np.allclose(ruts.offset(xy, 1.0)[:, 1], 1.0), "offset to the left")

    def test_walls_on_the_followed_road_cut(self):
        """A divided highway along x (carriageways at y = +-8, 12 m wide), the GPS route on the north one, near its
        edge: a crossing road's wall reaching across it is cut over the whole carriageway (not only near the line),
        the highway's own walls beside it stay."""
        from gpsd import corridor
        xs = np.arange(-200.0, 201.0, 20.0)
        road = (np.concatenate([np.stack([xs[:-1], np.full(len(xs) - 1, y)], 1) for y in (8.0, -8.0)]),
                np.concatenate([np.stack([xs[1:], np.full(len(xs) - 1, y)], 1) for y in (8.0, -8.0)]),
                np.full(2 * (len(xs) - 1), 6.0))
        route = [np.stack([xs, np.full(len(xs), 12.0)], 1)]
        m = corridor.followed(road, route)
        self.assertTrue(m[:len(xs) - 1].all() and not m[len(xs) - 1:].any(), "the north carriageway followed")
        ys = np.arange(-40.0, 40.1, 2.0)
        across = {"base": np.stack([np.full(len(ys), 50.0), ys], 1), "top": ys * 0 + 3, "foot": ys * 0,
                  "toward": np.tile([1.0, 0.0], (len(ys), 1))}
        own = {"base": np.stack([xs, np.full(len(xs), 8.0 + 6.0 + 1.0 + 2.8)], 1), "top": xs * 0 + 3, "foot": xs * 0,
               "toward": np.tile([0.0, -1.0], (len(xs), 1))}
        out = corridor.cut_walls([across, own], route, clear_m=corridor.ROUTE_CLEAR_M + corridor.WALL_PAD_M,
                                 on_roads=tuple(v[m] for v in road))
        left = np.concatenate([w["base"] for w in out if abs(w["base"][0, 0] - 50.0) < 1e-6 and w["base"][-1, 0] == 50.0])
        self.assertFalse((np.abs(left[:, 1] - 8) <= 7).any(), f"nothing left on the carriageway: {sorted(left[:, 1])}")
        self.assertTrue((left[:, 1] > 25).any() and (left[:, 1] < -10).any(), "the wall stays off it")
        kept = [w for w in out if np.allclose(w["base"][:, 1], 17.8)]
        self.assertEqual(sum(len(w["base"]) for w in kept), len(xs), "the highway's own wall stays whole")

    def test_paint_mask(self):
        cov = [bool(v) for v in [0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1, 1]]
        m = cr.paint_mask(cov)
        self.assertTrue(m[7] and m[8], "a 2-sample covered gap is painted through")
        self.assertTrue(m[15], "the run reaches one sample onto the road")
        self.assertFalse(m[17])
        self.assertFalse(any(m[21:24]), "a 3-sample painted run is dropped")

    def test_clearance_and_widths(self):
        off = cr.side_offsets()
        n = 30
        zc = [0.0] * n
        flat = [[0.0] * len(off) for _ in range(n)]
        room_flat = cr.clearance(zc, flat, flat)
        self.assertAlmostEqual(room_flat[0], 2 * (cr.SIDE_M + 1), places=6)
        up = [[0.3 * d for d in off] for _ in range(n)]
        down = [[-0.3 * d for d in off] for _ in range(n)]
        room_hill = cr.clearance(zc, up, down)
        self.assertLessEqual(room_hill[0], 10)
        trees = [[10.0 if d >= 6 else 0.0 for d in off] for _ in range(n)]
        room_trees = cr.clearance(zc, flat, flat, trees, trees)
        self.assertAlmostEqual(room_trees[0], 2 * 5.0, places=6)
        self.assertEqual(cr.widths(room_flat)[0], cr.WIDTH_MAX)
        self.assertLessEqual(cr.widths(room_hill)[0], 4.0)
        self.assertEqual(cr.widths(room_flat, 0.75)[0], 7.0)            # 9 x 0.75 = 6.75 -> 7.0 (0.5 steps)

    def test_pieces_share_samples_at_width_steps(self):
        lat = [i * 0.0001 for i in range(11)]
        lon = [0.0] * 11
        paint = [bool(v) for v in [0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0]]
        w = [0, 4, 4, 4, 5, 5, 5, 5, 0, 0, 0]
        ps = cr.pieces("abc", 0, lat, lon, paint, w, 0, 10, z=[float(i) for i in range(11)])
        self.assertEqual([len(p["ll"]) for p in ps], [4, 4])
        self.assertEqual(ps[0]["ll"][-1], ps[1]["ll"][0])
        self.assertEqual([p["w"] for p in ps], [4.0, 5.0])
        self.assertEqual(ps[1]["z"], [4.0, 5.0, 6.0, 7.0])

    def test_track_laid_along_the_dirt_road(self):
        """(terrain 27; the user, 2026-12-24: the track pale and stepped where the course runs along a mapped dirt road,
        BeamNG.Earth 1.11's faint track there) The course along y = 0, a dirt road 20 m north between x 1000 and 2000:
        the course's own track goes on along it, on its middle, eased on and off, one track the whole way, as wide as
        the course's own. A paved road still covers the course."""
        pts = [ll(x, 0.0) for x in range(0, 3001, 25)]
        c = cr.Course(pts, 1.0, "Course", cr.OVER_DIRT_TV)

        def segs_for(paved, off=20.0):
            def segs(lat0, lon0, lat1, lon1, plane):
                out = []
                for x0 in range(1000, 2000, 50):
                    ax, ay = plane.xy(*ll(x0, off))
                    bx, by = plane.xy(*ll(x0 + 50, off))
                    out.append((ax, ay, bx, by, 2.0, paved))
                return out
            return segs

        def flat(lat, lon):
            return np.zeros(len(lat))
        got = sum((cr.window_pieces(c, k, segs_for(0), flat) for k in range(c.nwin)), [])
        pts_ = [(q, p) for p in got for q in p["ll"]]
        X, Y = xy([q[1] for q, _ in pts_], [q[0] for q, _ in pts_])
        o = np.argsort(X, kind="stable")
        X, Y = X[o], Y[o]
        self.assertLess(np.diff(np.unique(np.round(X, 3))).max(), cr.STEP_M + 0.5, "one track the whole way, no gap")
        mid = (X > 1150) & (X < 1850)
        self.assertTrue(mid.any())
        self.assertLess(np.abs(Y[mid] - 20.0).max(), 0.05, "on the dirt road's middle")
        self.assertLess(np.abs(Y[(X < 900) | (X > 2100)]).max(), 0.05, "on the course line off the road")
        for x0, x1 in ((900, 1200), (1800, 2100)):
            s = (X >= x0) & (X <= x1)
            sl = np.abs(np.diff(Y[s])) / np.maximum(np.diff(X[s]), 1e-9)
            self.assertLess(sl.max(), 1.0, "eased on and off, not a jog")
        ws = {p["w"] for p in got}
        self.assertEqual(len(ws), 1, f"the course's own width along the road too: {ws}")
        self.assertGreater(min(ws), 2 * 2.0, "wider than the dirt road")
        # the relief follows: its middle on the road, the track's own width, not the road's
        from gpsd import relief
        k = c.windows_near(*ll(1500, 0), 10)[0]
        prof = relief.window_profile(c, k, cr.window_pieces(c, k, segs_for(0), flat), segs_for(0), flat)
        i = int(round(1500 / cr.STEP_M)) - prof["a"]
        self.assertAlmostEqual(prof["ctr"][i], 20.0, delta=0.2)
        self.assertEqual(prof["hw"][i], min(ws) / 2)
        # a paved road the course runs on still covers it (no track on it)
        gp = sum((cr.window_pieces(c, k, segs_for(1, 2.0), flat) for k in range(c.nwin)), [])
        Xp, _ = xy([q[1] for p in gp for q in p["ll"]], [q[0] for p in gp for q in p["ll"]])
        self.assertFalse(((Xp > 1200) & (Xp < 1800)).any(), "a paved road the course follows: no track on it")
        # terrain 26 as it was: the track bends onto the road and stops (the golden test holds the rest)
        old = sum((cr.window_pieces(cr.Course(pts, 1.0, "Course", 26), k, segs_for(0), flat)
                   for k in range(c.nwin)), [])
        Xo, _ = xy([q[1] for p in old for q in p["ll"]], [q[0] for p in old for q in p["ll"]])
        self.assertFalse(((Xo > 1100) & (Xo < 1900)).any())

    def test_track_bends_onto_the_dirt_road_it_meets(self):
        # the course along y = 0; a dirt road 20 m north of it between x 1000 and 2000: the course takes the road
        # there, the track before it bends onto the road's middle (and leaves it the same way after), no stub beside it
        # (up to terrain 26: from 27 the course's own track goes along the dirt road, test_track_laid_along_the_dirt_road)
        pts = [ll(x, 0.0) for x in range(0, 3001, 25)]
        c = cr.Course(pts, 1.0, "Course", 26)

        def segs(lat0, lon0, lat1, lon1, plane):
            out = []
            for x0 in range(1000, 2000, 50):
                ax, ay = plane.xy(*ll(x0, 20.0))
                bx, by = plane.xy(*ll(x0 + 50, 20.0))
                out.append((ax, ay, bx, by, 2.0, 0))
            return out

        def flat(lat, lon):
            return np.zeros(len(lat))
        got = sum((cr.window_pieces(c, k, segs, flat) for k in range(c.nwin)), [])
        pts_ = [(q, p) for p in got for q in p["ll"]]
        X, Y = xy([q[1] for q, _ in pts_], [q[0] for q, _ in pts_])
        on_road = (X > 1000) & (X < 2000)
        self.assertTrue(on_road.any(), "the track reaches onto the road")
        self.assertLess(np.abs(Y[on_road] - 20.0).min(), 0.05, "and ends on the road's middle")
        self.assertFalse(((X > 1100) & (X < 1900)).any(), "no second track beside the road")
        before = sorted((x_, y_) for x_, y_ in zip(X, Y) if 900 <= x_ <= 1100)
        after = sorted((x_, y_) for x_, y_ in zip(X, Y) if 1900 <= x_ <= 2100)
        for run in (before, after):
            for (x0, y0), (x1, y1) in zip(run, run[1:]):
                if x1 > x0:
                    self.assertLess(abs(y1 - y0) / (x1 - x0), 1.0, f"a smooth bend, not a jog: {run}")
        self.assertGreater(after[0][1], 19.9, "the track after the road starts on it")
        self.assertLess(after[-1][1], 0.1)
        # the relief profile knows where the bent ends lie (for the signs beside them and the whoops on them)
        from gpsd import relief
        k = c.windows_near(*ll(950, 0), 10)[0]
        prof = relief.window_profile(c, k, cr.window_pieces(c, k, segs, flat), segs, flat)
        a = prof["a"]
        i = int(round(1000 / cr.STEP_M)) - a
        self.assertGreater(prof["ctr"][i], 5.0, f"ctr follows the bend: {prof['ctr'][i - 6:i + 4]}")

    def test_followed_rows_fast_answers_as_before(self):
        # (1.7.10) rows_followed, made fast (a ring's points at once, only the course segments in reach), answers as
        # 1.7.7 - 1.7.9's did on any roads: ground version 10's and 11's ground depend on it
        from gpsd import corridor
        rng = np.random.default_rng(7)

        class F:
            pass

        def make(nrows, nv):
            f, coords, co, ro, po = F(), [], [0], [0], [0]
            for _ in range(nrows):
                x0, y0 = rng.uniform(-800, 800, 2)
                steps = rng.normal(0, 0.3, nv).cumsum() + rng.uniform(0, 2 * np.pi)
                xs = x0 + np.cumsum(np.cos(steps) * rng.uniform(5, 30, nv))
                ys = y0 + np.cumsum(np.sin(steps) * rng.uniform(5, 30, nv))
                la, lo = ll(xs, ys)
                coords.append(np.stack([lo, la], 1))
                co.append(co[-1] + nv)
                ro.append(len(co) - 1)
                po.append(len(ro) - 1)
            f.lonlat, f.coord_off = np.concatenate(coords), np.array(co)
            f.ring_off, f.part_off = np.array(ro), np.array(po)
            return f
        hits = 0
        for _ in range(12):
            f = make(25, 40)
            xs = np.arange(-1500.0, 1500.0, rng.uniform(5, 40))
            la, lo = ll(xs, rng.uniform(50, 400) * np.sin(xs / rng.uniform(100, 800)) + rng.uniform(-300, 300))
            k = int(rng.integers(0, 25))
            near = f.lonlat[f.coord_off[k]:f.coord_off[k + 1]] + rng.normal(0, 0.0001, 2)
            lines = [np.stack([lo, la], 1), near]
            half = {i: float(rng.uniform(1, 5)) for i in range(25)}
            a = corridor.rows_followed_slow(f, range(25), lines, half, 25.0, 25.0)
            self.assertEqual(corridor.rows_followed(f, range(25), lines, half, 25.0, 25.0), a)
            hits += len(a)
        self.assertGreater(hits, 5, "some roads followed")

    def test_track_meets_a_paved_road_at_its_edge(self):
        # (terrain 11; the user 2026-11-10: the dirt track spilling over the asphalt where the course leaves a highway)
        # the course along y = 0; a paved road (7 m wide) along y = 8 between x 1000 and 2000: the course takes it
        # there; the track before and after it ends at its southern edge, PAVED_EDGE_IN_M onto the asphalt at most
        pts = [ll(x, 0.0) for x in range(0, 3001, 25)]

        def segs(lat0, lon0, lat1, lon1, plane):
            out = []
            for x0 in range(1000, 2000, 50):
                ax, ay = plane.xy(*ll(x0, 8.0))
                bx, by = plane.xy(*ll(x0 + 50, 8.0))
                out.append((ax, ay, bx, by, 3.5, 1))
            return out

        def flat(lat, lon):
            return np.zeros(len(lat))
        for tv, edge in ((10, False), (11, True)):
            c = cr.Course(pts, 1.0, "Edge", tv)
            got = sum((cr.window_pieces(c, k, segs, flat) for k in range(c.nwin)), [])
            reach = []
            for p in got:
                X, Y = xy([q[1] for q in p["ll"]], [q[0] for q in p["ll"]])
                for x_, y_ in zip(X, Y):
                    if 1000 <= x_ <= 1060 or 1940 <= x_ <= 2000:          # (on the road stretch)
                        reach.append(y_ + p["w"] / 2)          # (the track's northern edge there)
            self.assertTrue(reach, f"terrain {tv}: the track reaches the road")
            if edge:
                self.assertLessEqual(max(reach), 8.0 - 3.5 + cr.PAVED_EDGE_IN_M + 0.05,
                                     f"terrain {tv}: the dirt stops at the asphalt's edge: {reach}")
            else:
                self.assertGreater(max(reach), 8.0, f"terrain {tv} as it was: onto the road's middle")

    def test_windows_agree_with_one_long_window(self):
        pts = [ll(x, 30 * math.sin(x / 300)) for x in range(0, 3001, 25)]
        c = cr.Course(pts)

        def segs(lat0, lon0, lat1, lon1, plane):
            # a road along the course between x 800 and 1500
            out = []
            xs = list(range(800, 1500, 20))
            for x0, x1 in zip(xs, xs[1:]):
                a, b = ll(x0, 30 * math.sin(x0 / 300)), ll(x1, 30 * math.sin(x1 / 300))
                ax, ay = plane.xy(*a)
                bx, by = plane.xy(*b)
                out.append((ax, ay, bx, by, 2.5))
            return out
        got = [cr.window_pieces(c, k, segs, ground) for k in range(c.nwin)]
        for k in range(c.nwin - 1):
            if got[k] and got[k + 1] and got[k][-1]["ll"][-1] == got[k + 1][0]["ll"][0]:
                self.assertEqual(got[k][-1]["w"], got[k + 1][0]["w"])
        old = cr.WINDOW
        try:
            cr.WINDOW = 10 ** 6
            whole = cr.Course(pts)
            one = cr.window_pieces(whole, 0, segs, ground)
        finally:
            cr.WINDOW = old
        a = {tuple(q) for p in sum(got, []) for q in p["ll"]}
        b = {tuple(q) for p in one for q in p["ll"]}
        self.assertEqual(a, b)
        x, _ = xy([q[1] for q in a], [q[0] for q in a])
        self.assertFalse(((x > 830) & (x < 1470)).any(), "nothing painted on the road")


@unittest.skipUnless(HAVE_NP and os.path.isfile(os.path.join(SERVER, "earthd.py")), "BeamNG.Earth checkout")
class TestInsideEarth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import geodesy
        import mapcells
        import mapdata
        import mapgeom
        cls.geodesy, cls.mapcells, cls.mapdata, cls.mapgeom = geodesy, mapcells, mapdata, mapgeom

        # the mapped roads: a dirt road along the course (x 2000-3000) and a road across it at x 4200
        def road_arrays(key):
            lon0, lat0, lon1, lat1 = key.bounds()
            roads = []
            xs = np.arange(2000.0, 3001.0, 25.0)
            la, lo = ll(xs, np.zeros_like(xs))
            roads.append(("0aa1", np.stack([lo, la], 1), "unclassified", "dirt"))
            # a dirt road 300 m off the course, along it but not followed: BeamNG.Earth's own wear stays on it
            xs = np.arange(2000.0, 2601.0, 25.0)
            la, lo = ll(xs, np.full_like(xs, 300.0))
            roads.append(("0aa2", np.stack([lo, la], 1), "unclassified", "dirt"))
            ys = np.arange(-600.0, 601.0, 50.0)
            la, lo = ll(np.full_like(ys, 4200.0), ys)
            roads.append(("0bb2", np.stack([lo, la], 1), "residential", "paved"))
            # a paved road over the creek the course runs along, on a 40 m bridge (the user's Ensenada crossing)
            ys = np.arange(-200.0, 201.0, 10.0)
            la, lo = ll(np.full_like(ys, 1500.0), ys)
            roads.append(("0cc3", np.stack([lo, la], 1), "residential", "paved", (0.45, 0.55)))
            # an overpass over the mapped dirt road the course follows: an underpass for the course, kept
            la, lo = ll(np.full_like(ys, 2500.0), ys)
            roads.append(("0dd4", np.stack([lo, la], 1), "residential", "paved", (0.35, 0.65)))
            # an overpass over the same road whose ends lie at the road's height: a wall across it (the user's
            # Libramiento de Ensenada): made a crossing at grade
            la, lo = ll(np.full_like(ys, 2200.0), ys)
            roads.append(("0ee5", np.stack([lo, la], 1), "residential", "paved", (0.45, 0.55)))
            la, lo = ll(np.full_like(ys, 2700.0), ys)
            roads.append(("0ff6", np.stack([lo, la], 1), "motorway", "paved", (0.425, 0.575)))
            # the toll road through the plaza at x 3300 (the course follows it there)
            xs = np.arange(3150.0, 3451.0, 25.0)
            la, lo = ll(xs, np.zeros_like(xs))
            roads.append(("0ff7", np.stack([lo, la], 1), "trunk", "paved"))
            # a motorway on a 40 m bridge over the course where it runs off the roads: over flat desert (a wash the
            # 30 m elevation filled in: the user's Libramiento de Ensenada) and over the canyon (a real gap)
            ys = np.arange(-200.0, 201.0, 10.0)
            la, lo = ll(np.full_like(ys, 1800.0), ys)
            roads.append(("0ff8", np.stack([lo, la], 1), "motorway", "paved", (0.45, 0.55)))
            la, lo = ll(np.full_like(ys, 5500.0), ys)
            roads.append(("0ff9", np.stack([lo, la], 1), "motorway", "paved", (0.45, 0.55)))
            # a dirt track across the course at x 3800 (terrain 22: the track's relief carried into it)
            ys = np.arange(-300.0, 301.0, 25.0)
            la, lo = ll(np.full_like(ys, 3800.0), ys)
            roads.append(("0gg8", np.stack([lo, la], 1), "track", "dirt"))
            keep = [r for r in roads if r[1][:, 0].max() >= lon0 and r[1][:, 0].min() <= lon1
                    and r[1][:, 1].max() >= lat0 and r[1][:, 1].min() <= lat1]
            f = mapgeom.build("roads", np.array([r[0] for r in keep]) if keep else np.array([], "<U4"),
                              [(mapgeom.LINE, [[r[1]]]) for r in keep])
            n = len(keep)
            f.attrs = {"subtype": np.array(["road"] * n, "<U8"), "class": np.array([r[2] for r in keep], "<U16"),
                       "subclass": np.array([""] * n, "<U8"), "name": np.array(["Camino"] * n, "<U16"),
                       "src_dataset": np.array(["OpenStreetMap"] * n, "<U16"),
                       "src_record": np.array([""] * n, "<U8")}
            br = [(j, r[4]) for j, r in enumerate(keep) if len(r) > 4]
            f.rules = {"surface": mapgeom.RuleTable(np.arange(n, dtype=np.int32), np.array([r[3] for r in keep]),
                                                    np.zeros(n, np.float32), np.ones(n, np.float32)),
                       "level": mapgeom.RuleTable(np.array([j for j, _ in br], np.int32),
                                                  np.array([1.0 for _ in br], np.float32),
                                                  np.array([a for _, (a, b) in br], np.float32),
                                                  np.array([b for _, (a, b) in br], np.float32)),
                       "width": mapgeom.RuleTable(np.zeros(0, np.int32), np.zeros(0, np.float32),
                                                  np.zeros(0, np.float32), np.zeros(0, np.float32))}
            f.own = np.ones(n, bool)
            f.clipped = np.zeros(n, bool)
            a = f.to_arrays("")
            a["provenance"] = np.array(json.dumps({"id": "overture", "datasets": []}))
            return a

        # footprints: id, centre x, y, half sizes along x, y, height. A house on the course (b1) and one 40 m off it
        # (b2); a toll plaza on the course at x 3300 (BeamNG.Earth draws it as West Coast USA's toll booths): its flat
        # footprint (t0), two islands 20 x 2 m, 0.2 m tall (t1, t2); a low square slab on the course (s1, no island)
        BLDS = [("b1", 800.0, 2.0, 5, 5, 6.0), ("b2", 800.0, 40.0, 5, 5, 6.0),
                ("s1", 3360.0, 0.0, 5, 5, 0.5), ("t0", 3300.0, 0.0, 20, 15, 0.05),
                ("t1", 3300.0, -3.0, 10, 1, 0.2), ("t2", 3300.0, 3.0, 10, 1, 0.2)]
        # building parts: the booths on the islands (p1, p2: 3 m tall, 3 x 2 m), and a kiosk on the course on no
        # island (k1)
        # (the booths are parts of the plaza's footprint, as the Golden Gate's are in OpenStreetMap)
        PARTS = [("k1", 3420.0, 0.0, 1.5, 1.0, 3.0, "s9"), ("p1", 3300.0, -3.0, 1.5, 1.0, 3.0, "t0"),
                 ("p2", 3300.0, 3.0, 1.5, 1.0, 3.0, "t0")]

        def feature_arrays(key, layer, rows):
            lon0, lat0, lon1, lat1 = key.bounds()
            keep, geoms, hs, bids = [], [], [], []
            for row in rows:
                bid, cx, cy, hx, hy, h = row[:6]
                ring = np.array([ll(cx - hx, cy - hy), ll(cx + hx, cy - hy), ll(cx + hx, cy + hy), ll(cx - hx, cy + hy),
                                 ll(cx - hx, cy - hy)])[:, ::-1]
                if ring[:, 0].max() >= lon0 and ring[:, 0].min() <= lon1 and ring[:, 1].max() >= lat0 and \
                        ring[:, 1].min() <= lat1:
                    keep.append(bid)
                    geoms.append((mapgeom.POLYGON, [[ring]]))
                    hs.append(h)
                    bids.append(row[6] if len(row) > 6 else "")
            f = mapgeom.build(layer, np.array(keep) if keep else np.array([], "<U4"), geoms)
            n = len(keep)
            f.attrs = {"class": np.array(["house"] * n, "<U8"), "height": np.array(hs, np.float32)}
            if layer == "building_parts":
                f.attrs["building_id"] = np.array(bids, "<U4")
            f.rules = {}
            f.own, f.clipped = np.ones(n, bool), np.zeros(n, bool)
            a = f.to_arrays("")
            a["provenance"] = np.array(json.dumps({"id": "overture", "datasets": []}))
            return a

        def building_arrays(key):
            return feature_arrays(key, "buildings", BLDS)

        def water_arrays(key):
            """A dry wash across the course at x 600 (a stream mapped intermittent): surfaces.py's ground."""
            lon0, lat0, lon1, lat1 = key.bounds()
            ys = np.arange(-300.0, 301.0, 20.0)
            la, lo = ll(np.full_like(ys, 600.0), ys)
            line = np.stack([lo, la], 1)
            keep = line[:, 0].max() >= lon0 and line[:, 0].min() <= lon1 and line[:, 1].max() >= lat0 and \
                line[:, 1].min() <= lat1
            f = mapgeom.build("water", np.array(["w1"] if keep else [], "<U4"),
                              [(mapgeom.LINE, [[line]])] if keep else [])
            n = 1 if keep else 0
            f.attrs = {"subtype": np.array(["stream"] * n, "<U8"), "class": np.array(["stream"] * n, "<U8"),
                       "is_intermittent": np.ones(n, bool), "is_salt": np.zeros(n, bool)}
            f.rules = {}
            f.own, f.clipped = np.ones(n, bool), np.zeros(n, bool)
            a = f.to_arrays("")
            a["provenance"] = np.array(json.dumps({"id": "overture", "datasets": []}))
            return a

        def layer_arrays(self, key, layer, kind="demand"):
            key = mapdata._key(key)
            if layer == "roads":
                return road_arrays(key), True
            if layer == "water":
                return water_arrays(key), True
            if layer == "buildings":
                return building_arrays(key), True
            if layer == "building_parts":
                return feature_arrays(key, "building_parts", PARTS), True
            if layer in mapdata.VECTOR_LAYERS:          # (an empty layer, as BeamNG.Earth's where there is none)
                return feature_arrays(key, layer, []), True
            return {"missing": np.array(True), "provenance": np.array("{}")}, True
        mapdata.MapData.layer_arrays = layer_arrays

        from gpsd import earthpatch, paintfile
        earthpatch.install()

        class FakeDem:
            def sample(self, lat, lon, zoom, progress=None):
                return ground(np.asarray(lat), np.asarray(lon))
        earthpatch.state().dems.insert(0, FakeDem())
        cls.paintfile, cls.earthpatch = paintfile, earthpatch
        cls.md = mapdata.MapData(tempfile.mkdtemp(prefix="egps-md-"), fetcher=object())
        pts = [list(ll(x, 0.0)) for x in range(0, 6001, 50)]
        paintfile.write_course(pts, "Test 1000", 1.0, True, "test:1")
        earthpatch.state().checked = -1e9

    def roads(self, lat, lon):
        return self.md.cell(self.mapcells.cell_of(lat, lon), layers=("roads",)).layers["roads"]

    def painted(self):
        """{x of every painted sample: width} over all the cells the course crosses."""
        keys = self.mapcells.cells_for_bbox(*ll(-100, -100), *ll(6100, 100))
        seen = {}
        for key in keys:
            f = self.md.cell(key, layers=("roads",)).layers["roads"]
            if f is None:
                continue
            w = f.rules["width"]
            for i in range(len(f)):
                fid = str(f.ids[i])
                if not fid.startswith(cr.ID_PREFIX) or fid in seen:
                    continue
                self.assertEqual(str(f.attrs["class"][i]), "track")
                ring = f.parts(i)[0][0]
                x, _ = xy(ring[:, 1], ring[:, 0])
                seen[fid] = (x, float(w.value[w.major(i)]))
        return seen

    def test_cells_keep_their_roads_and_get_the_track(self):
        f = self.roads(*ll(2500, 0))
        ids = [str(i) for i in f.ids]
        self.assertIn("0aa1", ids)
        self.assertTrue(all(ids[k] <= ids[k + 1] for k in range(len(ids) - 1)), "ids stay sorted")
        self.assertEqual(len(f.en), len(f.lonlat))

    def test_relief_waited_for_by_a_cells_roads(self):
        """(1.7.32) A build's roads (kind demand) wait for a relief window another process is planning (its lock held),
        so the cell's rock stretches come with its first roads; a background read peeks only."""
        import threading
        import time
        from gpsd import relief
        st = self.earthpatch.state()
        c = st.current().paint
        k = c.nwin - 1                                   # (a window no test plans)
        path = os.path.join(self.paintfile.windows_dir(c.cid), f"r{k:06d}.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lock = path + ".lock"
        kept = st.rwins.pop((c.cid, k), None)            # (another test's window there: set aside, put back after)
        if os.path.exists(path):
            os.replace(path, path + ".kept")
        open(lock, "w").close()

        def restore():
            for f in (path, lock):
                if os.path.exists(f):
                    os.remove(f)
            if os.path.exists(path + ".kept"):
                os.replace(path + ".kept", path)
            st.rwins.pop((c.cid, k), None)
            if kept is not None:
                st.rwins[(c.cid, k)] = kept
        self.addCleanup(restore)
        self.assertIsNone(st.relief_for_roads(self.md, c, k, "background"), "a background read: not waited for")

        def plan():
            time.sleep(0.6)
            self.paintfile.write_json(path, {"algo": relief.ALGO, "a": 0, "b": 0, "mark": 7})
        threading.Thread(target=plan, daemon=True).start()
        t0 = time.monotonic()
        got = st.relief_for_roads(self.md, c, k, "demand")
        self.assertEqual((got or {}).get("mark"), 7, "waited for the other process's window")
        self.assertLess(time.monotonic() - t0, 5.0)

    def test_banks_off_the_paved_roads(self):
        """(terrain 24) The cut banks beside the track (banks.py) are none within banks.PAVED24_IN_M of a paved road's
        asphalt (the residential road across the course at x 4200): beside a paved road BeamNG.Earth's own ground."""
        from gpsd import banks
        from unittest import mock
        st = self.earthpatch.state()
        c = st.current().paint
        if c.tv < banks.PAVED24_TV:
            self.skipTest("terrain before 24")
        xs = np.array([4200.0, 4205.0, 4212.0, 4230.0, 4260.0])
        la, lo = ll(xs, np.full_like(xs, 60.0))
        graded = np.zeros(len(xs))

        class G:
            md = self.md

            @staticmethod
            def elev(a, b):
                return np.zeros(np.size(a))
        with mock.patch.object(banks, "banks", lambda *a, **k: np.asarray(a[5], np.float64) + 2.0):
            out = st.banks_at(G(), None, la, lo, graded, graded, (c, {}), None)
        self.assertEqual(float(out[0]), 0.0, "on the asphalt: none")
        self.assertEqual(float(out[1]), 0.0, "on its side: none")
        self.assertEqual(float(out[-1]), 2.0, "away from it: the bank")
        self.assertTrue(np.all(np.diff(out) >= -1e-9), "fading in away from the road")

    def test_track_stops_short_of_the_paved_roads(self):
        """(terrain 25) The track handed to BeamNG.Earth (roads_for) has no point within courseroads.PAVED_GAP_M of a
        paved road's carriageway (the residential road across the course at x 4200), and runs right up to that gap
        either side of it (BeamNG.Earth's junction snap still takes it to the road's height)."""
        from gpsd import courseroads as cr, relief as rf
        st = self.earthpatch.state()
        c = st.current().paint
        if c.tv < cr.PAVED_GAP_TV:
            self.skipTest("terrain before 25")
        with st.lock:
            st.merged.clear()
        ends, hws = [], []
        pts = []
        for key in self.mapcells.cells_for_bbox(*ll(4100, -60), *ll(4300, 60)):
            e, hw, pv = st.cell_roads(self.md, key, "demand")
            ends.append(e[pv])
            hws.append(hw[pv])
            base = st.orig_cell(self.md, key, ("roads",), "demand").layers.get("roads")
            f = st.roads_for(self.md, key, base, "demand")
            for i in range(len(f)):
                if str(f.ids[i]).startswith(cr.ID_PREFIX):
                    pts.append(np.asarray(f.parts(i)[0][0], np.float64))
        ends, hws = np.concatenate(ends), np.concatenate(hws)
        self.assertTrue(len(ends) and pts)
        p = np.concatenate(pts)
        m = rf.paved_margin(p[:, 0], p[:, 1], ends, hws)
        self.assertGreaterEqual(float(m.min()), cr.PAVED_GAP_M - 0.02, "none on the asphalt nor its gap")
        x, y = xy(p[:, 1], p[:, 0])
        near = np.abs(y) < 20
        self.assertTrue(np.any(near & (x < 4200) & (m < cr.PAVED_GAP_M + 0.05)), "up to the gap west of it")
        self.assertTrue(np.any(near & (x > 4200) & (m < cr.PAVED_GAP_M + 0.05)), "and east of it")

    def test_ground_tag_kept_across_updates(self):
        """(1.7.33) The caches of the course's ground are keyed by its plan, terrain.GROUND_CACHE and BeamNG.Earth's
        version, not the painter's code: an update that leaves the ground as it was keeps every place built before."""
        from unittest import mock
        from gpsd import terrain
        st = self.earthpatch.state()
        tag = self.earthpatch.share_tag(st)
        self.assertNotEqual(tag, "-")
        with mock.patch.object(self.earthpatch, "gps_code_id", lambda: "another-build"):
            self.assertEqual(self.earthpatch.share_tag(st), tag, "the painter's code changed: the same")
        with mock.patch.object(terrain, "GROUND_CACHE", terrain.GROUND_CACHE + "x"):
            self.assertNotEqual(self.earthpatch.share_tag(st), tag, "GROUND_CACHE changed: another")

    def _joins(self, dz, *, paved=True, gap=2.0, n_plans=4, seg_m=20.0, step=2.0):
        """(fake BeamNG.Earth plans) A track along x ending gap m past the carriageway of a road along y at x 0, its
        height dz off the road's; the track in n_plans stretches end to end."""
        import types
        from gpsd import courseroads as cr
        ep = self.earthpatch

        def plan(xy, z, half, rid):
            xy = np.asarray(xy, np.float64)
            return types.SimpleNamespace(xy=xy, z=np.asarray(z, np.float64), road_half=half, rid=rid,
                                         bbox=(xy[:, 0].min() - 5, xy[:, 1].min() - 5, xy[:, 0].max() + 5,
                                               xy[:, 1].max() + 5))
        road = plan([[0.0, -100.0], [0.0, 100.0]], [100.0, 100.0], 4.0, 1)
        tracks, x0 = [], 4.0 + gap
        for k in range(n_plans):
            xs = np.arange(x0 + k * seg_m, x0 + (k + 1) * seg_m + 1e-9, step)
            tracks.append(plan(np.c_[xs, np.zeros(len(xs))], np.full(len(xs), 100.0 + dz), 4.0, 100 + k))
        specs = [types.SimpleNamespace(kind="asphalt" if paved else "dirt")] + \
            [types.SimpleNamespace(kind="dirt")] * n_plans
        g = types.SimpleNamespace(JUNCTION_TAPER_M=40.0)
        n = ep.deep_joins([road] + tracks, specs, {100 + k for k in range(n_plans)}, {"asphalt"}, g)
        xs = np.concatenate([p.xy[:, 0] if k == 0 else p.xy[1:, 0] for k, p in enumerate(tracks)])
        zs = np.concatenate([p.z if k == 0 else p.z[1:] for k, p in enumerate(tracks)])
        return n, xs, zs, cr

    def test_track_eased_down_to_a_paved_road(self):
        """(terrain 26) A track run ending at a paved road 7 m below it (past BeamNG.Earth's 6 m snap: a cliff) is
        eased down to the road's height along the track, across its plans' stretches, at DEEP_JOIN_GRADE on average."""
        n, xs, zs, cr = self._joins(7.0)
        self.assertEqual(n, 1)
        self.assertAlmostEqual(zs[0], 100.0, places=6, msg="the end at the road's height")
        span = 7.0 / cr.DEEP_JOIN_GRADE
        self.assertTrue(np.all(np.diff(zs) >= -1e-9), "climbing away from the road all the way")
        far = xs - xs[0] >= span
        self.assertTrue(far.any() and np.allclose(zs[far], 107.0), "past the ease: as it was")
        grade = np.diff(zs) / np.diff(xs)
        self.assertLessEqual(grade.max(), cr.DEEP_JOIN_GRADE * np.pi / 2 + 0.01)
        n, xs, zs, _ = self._joins(-9.0, gap=4.5)
        self.assertEqual(n, 1, "below it, past BeamNG.Earth's 3 m reach: up to it")
        self.assertAlmostEqual(zs[0], 100.0, places=6)

    def test_track_joins_left_to_beamng_earth(self):
        """(terrain 26) A step BeamNG.Earth's own snap and blend take (under DEEP_JOIN_MIN_M), one too big to be a
        junction (over DEEP_JOIN_MAX_M), a dirt road, an end far from the road, and where the track goes on: unchanged."""
        for kw in ({"dz": 2.0}, {"dz": 20.0}, {"dz": 7.0, "paved": False}, {"dz": 7.0, "gap": 9.0}):
            n, _xs, zs, _ = self._joins(**kw)
            self.assertEqual(n, 0, kw)
            self.assertTrue(np.allclose(zs, 100.0 + kw["dz"]), kw)

    def test_deep_joins_hooked(self):
        """(terrain 26) grading.snap_junctions wrapped once a process: BeamNG.Earth's own snap first, then the track's
        joins, from terrain 26 only."""
        import grading
        import types
        from unittest import mock
        from gpsd import courseroads as cr
        ep = self.earthpatch
        st = ep.state()
        self.assertTrue(getattr(grading.snap_junctions, "_earthgps", False))
        self.assertFalse(ep.install_deep_joins(st), "once")
        calls = []
        plan = st.current()
        for tv, want in ((cr.DEEP_JOIN_TV - 1, 0), (cr.DEEP_JOIN_TV, 1)):
            fake = types.SimpleNamespace(paint=types.SimpleNamespace(tv=tv), clearing=plan.clearing, key=plan.key)
            with mock.patch.object(ep, "deep_joins", lambda *a: calls.append("ours") or 0), mock_current(st, fake):
                saved = grading.snap_junctions
                try:
                    st2 = types.SimpleNamespace(current=lambda: fake, track_rids=set(), stats={}, lock=st.lock)
                    with mock.patch.object(grading, "snap_junctions", lambda p, s: calls.append("earth")):
                        self.assertTrue(ep.install_deep_joins(st2))
                        n0 = len(calls)
                        grading.snap_junctions(["plan"], ["spec"])
                        self.assertEqual(calls[n0:], ["earth"] + ["ours"] * want, tv)
                finally:
                    grading.snap_junctions = saved

    def test_provisional_wait_longer_under_a_course(self):
        """(1.7.33) While a course is painted, a follow block's running graded build gets PROVISIONAL_EXTRA_S more
        before BeamNG.Earth sends an ungraded stand-in (swapped for the graded one under the car later)."""
        import asyncio
        import types
        ep = self.earthpatch
        seen = []

        class Connection:
            async def provisional_follow(self, anchor, cx, cy, job):
                seen.append(em.PROVISIONAL_RUNNING_S)
                return None
        em = types.SimpleNamespace(Connection=Connection, PROVISIONAL_RUNNING_S=7.0)
        self.assertTrue(ep._install_provisional(em))
        self.assertFalse(ep._install_provisional(em), "once")
        asyncio.run(Connection().provisional_follow(None, 0, 0, None))
        self.assertEqual(seen[-1], 7.0 + ep.PROVISIONAL_EXTRA_S, "a course painted: longer")
        st = ep.state()
        with mock_current(st, None):
            asyncio.run(Connection().provisional_follow(None, 0, 0, None))
        self.assertEqual(seen[-1], 7.0, "no course: BeamNG.Earth's own")
        self.assertFalse(ep._install_provisional(types.SimpleNamespace(Connection=type("C", (), {}))),
                         "an Earth without provisional blocks: no hook")

    def test_roads_changed_logged(self):
        """(1.7.30) A cell's roads handed to BeamNG.Earth's builds unlike before under the same course: logged (what
        was built from the first keeps its ground); the same again, or the first time: nothing."""
        st = self.earthpatch.state()
        n0 = st.stats.get("roads_changed", 0)
        k = "14/1/2"
        with self.assertNoLogs("earthd.offroad", level="INFO"):
            st.note_roads(k, "p1", (False, (), ("a",), 0))
            st.note_roads(k, "p1", (False, (), ("a",), 0))
            st.note_roads(k, "p2", (True, (), ("a", "b"), 0))         # (another course: its own first time)
        with self.assertLogs("earthd.offroad", level="INFO") as cm:
            st.note_roads(k, "p1", (True, ("br",), ("a", "b"), 1))
        self.assertIn("complete now", cm.output[0])
        self.assertIn("bridges made ground roads 0 -> 1", cm.output[0])
        self.assertIn("track pieces 1 -> 2", cm.output[0])
        self.assertEqual(st.stats["roads_changed"], n0 + 1)

    def test_short_plans_hooked(self):
        import grading
        P = getattr(grading, "_Planner", None)
        if P is None:
            self.skipTest("no _Planner")
        self.assertTrue(getattr(P._plan_cell, "_earthgps", False))

    def test_spot_report(self):
        """The app's "Report this spot" (earthpatch.report_spot): one zip with the place's map cells, the course's
        windows there and the ground round the car at each stage of the grading, the last the ground itself."""
        import grading
        import io
        import pickle
        import zipfile
        ep = self.earthpatch
        lat, lon = ll(1150.0, 6.0)
        frame = self.geodesy.EnuFrame(*ll(1000.0, 0.0), 0.0)
        md = self.md

        class Dem:
            def sample(self, la, lo, z):
                return ground(la, lo)

        class Anchor:
            pass
        an = Anchor()
        an.frame, an.hm_zoom = frame, 17
        grader = grading.Grader(frame, md, lambda a, b: ground(a, b))

        import farfield
        size = farfield.Tile(0, 0, 0).size
        t0 = farfield.Tile(0, int(150.0 // size), int(6.0 // size))           # (the tile under the spot)
        far = farfield.Tile(0, int(150.0 // size) + 20, 0)                       # (one far off)

        class Info:
            def __init__(self, z):
                self.pos, self.err, self.sink, self.skirt, self.stale, self.seconds = [0, 0, z], 0.1, 0.5, 2.0, False, 1.0
                self.grid = np.full((65, 65), z, np.float32)

        class Conn:
            sent = {t0.key: t0}

        class Server:
            anchors = {7: an}
            dem = Dem()
            mapdata = md
            near_visual = "mesh"
            tiles = {(7, t0.key): Info(3.0), (7, far.key): Info(9.0), (8, t0.key): Info(5.0)}

            def ground(self, fr, la, lo, z):
                return np.asarray(z, np.float64)

            def grader_for(self, a):
                return grader

            def _plan_elev(self, la, lo):
                return ground(la, lo)
        old = ep.SPOT_HALF_M, ep.SPOT_ELEV_HALF_M, ep.SPOT_CELLS_M
        ep.SPOT_HALF_M, ep.SPOT_ELEV_HALF_M, ep.SPOT_CELLS_M = 20.0, 60.0, 200.0
        try:
            game = {"x0": 140.0, "y0": -4.0, "step": 2.0, "n": 3, "z": [1.0, 2.0, False, 1.0, 2.0, 3.0, 1, 2, 3],
                    "car": {"x": 150.0, "y": 6.0, "z": 2.5}}
            logf = os.path.join(tempfile.mkdtemp(prefix="egps-log-"), "server.log")
            with open(logf, "w") as f:
                f.write("a line of the server's log\n")
            from unittest import mock
            with mock.patch.dict(os.environ, {"BNGE_SERVER_LOG": logf}):
                path = ep.report_spot(Server(), 7, lat, lon, "walls here", conn=Conn(), game=game)
        finally:
            ep.SPOT_HALF_M, ep.SPOT_ELEV_HALF_M, ep.SPOT_CELLS_M = old
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        self.assertTrue(path.startswith(ep.spots_dir()) and path.endswith(".zip"))
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
            info = __import__("json").loads(z.read("info.json"))
            g = np.load(io.BytesIO(z.read("grid.npz")))
            cells = pickle.loads(z.read("cells.pkl"))
            gm = np.load(io.BytesIO(z.read("game.npz")))
            dr = np.load(io.BytesIO(z.read("drawn.npz")))
            tiles = __import__("json").loads(z.read("tiles.json"))
            self.assertIn(b"a line of the server's log", z.read("server.log"), "the launcher's log (reportsend's)")
        # (1.7.29) the game's own ground, the far tiles drawn there
        self.assertEqual(gm["z"].shape, (3, 3))
        self.assertTrue(np.isnan(gm["z"][0, 2]) and gm["z"][2, 2] == 3.0, "row by row from the south; false: none")
        self.assertEqual(float(gm["x"][0, 1]), 142.0)
        np.testing.assert_array_equal(gm["car"], [150.0, 6.0, 2.5])
        self.assertEqual([(d["key"], d["sent"]) for d in tiles], [(t0.key, True)], "this anchor's, near: on screen")
        self.assertEqual(float(dr[tiles[0]["name"]][0, 0]), 3.0)
        self.assertEqual((info["near_visual"], info["drawn_tiles"], info["game_samples"]), ("mesh", 1, 8))
        self.assertIsNone(tiles[0]["came"], "(held before it was watched: when unknown)")
        # (the server's tiles watched: each one's arrival and the GPS ground then)
        srv = Server()
        srv.tiles = __import__("collections").OrderedDict(srv.tiles)
        self.assertTrue(ep.watch_tiles(srv) and not ep.watch_tiles(srv), "once")
        self.assertIn((7, far.key), srv.tiles, "the tiles held kept")
        srv.tiles[(7, t0.key)] = Info(4.0)
        when, tag = srv.tiles.egps_when[(7, t0.key)]
        self.assertEqual(tag, ep.share_tag(ep.state()))
        self.assertLessEqual(abs(when - __import__("time").time()), 5.0)
        self.assertEqual(ep._spot_game({"x0": 0, "y0": 0, "step": 2, "n": 2, "z": [1, 2]}), None, "a short grid: none")
        self.assertEqual(info["note"], "walls here")
        self.assertEqual(info["errors"], [])
        self.assertAlmostEqual(info["s"], 1150.0, delta=15.0)
        self.assertIn("course.json", names)
        self.assertTrue(any(n.startswith("windows/r") for n in names), "the relief profiles there")
        for k in ("lat", "lon", "dem", "ground", "earth", "banks", "shaping", "relief", "final"):
            self.assertIn(k, g.files, k)
            self.assertEqual(g[k].shape, (41, 41))
        np.testing.assert_array_equal(g["relief"], g["final"], "the last stage is the ground")
        self.assertGreater(float(np.abs(g["final"] - g["earth"]).max()), 0.01, "the course's own ground in it")
        self.assertTrue(cells)
        some = next(iter(cells.values()))
        self.assertIn("roads", some["earth"])
        back = self.mapgeom.Features.from_arrays("roads", some["earth"]["roads"], "")
        self.assertEqual(len(back.ids), len(some["earth"]["roads"]["ids"]), "read back as BeamNG.Earth's features")

        def tr(a):
            return [str(i) for i in (a["ids"] if a is not None else ()) if str(i).startswith(ep.courseroads.ID_PREFIX)]
        self.assertTrue(any(tr(v["course"].get("roads")) for v in cells.values()), "the track in the course's cells")
        self.assertFalse(any(tr(v["earth"].get("roads")) for v in cells.values()), "and not in BeamNG.Earth's own")

    def test_cells_read_together_get_the_track_too(self):
        """BeamNG.Earth 1.10 reads the road tiles' cells (and the AI road graph's, the buildings') side by side
        (MapData.cells, mapcells.load_cells), never through MapData.cell: the track and the cleared buildings there as
        cell() has them (the user, 2026-11-16: "no texture on our course", the road tiles without the track)."""
        if not hasattr(self.mapdata.MapData, "cells"):
            self.skipTest("BeamNG.Earth before 1.10: no MapData.cells")
        from gpsd import courseroads as cr_
        keys = self.mapcells.cells_for_bbox(*ll(500, -50), *ll(900, 50))
        self.assertTrue(keys)
        one = [self.md.cell(k, layers=("roads",)).layers.get("roads") for k in keys]
        many = [cd.layers.get("roads") for cd in self.mapcells.load_cells(self.md, keys, ("roads",))]
        track = lambda f: sorted(str(i) for i in (f.ids if f is not None else ()) if str(i).startswith(cr_.ID_PREFIX))
        self.assertTrue(any(track(f) for f in one), "the track in these cells")
        self.assertEqual([track(f) for f in many], [track(f) for f in one], "the same track read side by side")
        self.assertEqual([f.__dict__.get("_bnge_cell") for f in many if f is not None],
                         [f.__dict__.get("_bnge_cell") for f in one if f is not None], "the same cell ids")

    def test_sand_rock_and_crawls_drawn_as_the_ground(self):
        """Terrain 7: a stretch of track in a sand trap, a rock section or a crawl is a "rock" surface road (BeamNG.Earth
        draws no dirt decal over it: the ground itself shows), the rest "dirt"; the same stretches variety.bare
        says. (Here also a sand trap from x 1000 to 1400 by hand.)"""
        from gpsd import relief as rf, variety
        st = self.earthpatch.state()
        c = st.current().paint
        self.assertGreaterEqual(c.tv, variety.VARIETY_TV)
        orig = variety.weights

        def weights(course, s, f):
            ws, wr, wg = orig(course, s, f)
            return np.where((s > 1003) & (s < 1397), 1.0, ws), wr, wg
        keys = self.mapcells.cells_for_bbox(*ll(-100, -100), *ll(6100, 100))
        kinds = {}
        # (the road tiles' builders only read the relief windows already planned: the ground's blocks plan them)
        profs = {k: st.relief_window(self.md, c, k, "demand") for k in range(c.nwin)}
        self.assertTrue(all(profs.values()))
        variety.weights = weights
        try:
            with st.lock:
                st.merged.clear()
            for key in keys:
                base = st.orig_cell(self.md, key, ("roads",), "demand").layers.get("roads")
                f = st.roads_for(self.md, key, base, "demand")
                if f is None or f is base:
                    continue
                sr = f.rules["surface"]
                for i in range(len(f)):
                    fid = str(f.ids[i])
                    if fid.startswith(cr.ID_PREFIX) and fid not in kinds:
                        j = np.flatnonzero(np.asarray(sr.feature) == i)
                        ring = f.parts(i)[0][0]
                        kinds[fid] = (str(np.asarray(sr.value)[j[0]]) if len(j) else None, ring)
            self.assertTrue(kinds)
            self.assertTrue({k for k, _ in kinds.values()} <= {"dirt", "rock"})
            rock = 0
            for fid, (kind, ring) in kinds.items():
                idx, d, s = rf.nearest(c, profs, ring[1:-1, 1] if len(ring) > 2 else ring[:1, 1],
                                       ring[1:-1, 0] if len(ring) > 2 else ring[:1, 0])
                b = variety.bare(c, profs, s)
                self.assertTrue(np.all(b == (kind == "rock")), fid)
                x, _ = xy(ring[:, 1], ring[:, 0])
                if kind == "rock" and np.all((x > 990) & (x < 1410)):
                    rock += 1
            self.assertGreater(rock, 0, "the sand trap drawn as the ground")
            # the ground's photo: BeamNG.Earth paints its roads into it, the track as dirt; not over the sand trap
            import surface
            if hasattr(surface, "_road_segments"):
                frame = self.geodesy.EnuFrame(*ll(1200, 0), 0.0)
                cells = [self.md.cell(k, layers=("roads",)).layers["roads"]
                         for k in self.mapcells.cells_for_bbox(*ll(900, -100), *ll(1500, 100))]
                got = surface._road_segments(frame, -300.0, -300.0, 600.0, 600, 600, cells)
                segs = got[0] if got is not None else np.zeros((0, 4))
                ex = (segs[:, 0] + segs[:, 2]) / 2 - 300.0          # (pixels of 1 m, east of x 1200)
                self.assertTrue(len(ex) and not np.any((ex > -180) & (ex < 180)), "no dirt painted over it")
                self.assertTrue(np.any(ex < -200) or np.any(ex > 200), "the dirt track either side")
        finally:
            variety.weights = orig
            with st.lock:
                st.merged.clear()

    def test_no_mapped_prop_on_the_course(self):
        """1.8's props are left out of a road tile where they stand on the course (its blockworker._tile_parts)."""
        try:
            import blockworker
        except ImportError:
            self.skipTest("no blockworker")
        if not hasattr(blockworker, "_tile_parts"):
            self.skipTest("BeamNG.Earth before 1.7: no mapped props")
        self.assertTrue(getattr(blockworker._tile_parts, "_earthgps", False), "the road tiles' parts hooked")
        st = self.earthpatch.state()
        frame = self.geodesy.EnuFrame(*ll(1000, 0), 0.0)
        rows = [["chainlink", 0.0, 0.0, 0.0, 0.0, 1.0, 2.0, 0.0], ["chainlink", 0.0, 30.0, 0.0, 0.0, 1.0, 2.0, 0.0],
                ["tree_oak", 0.0, 1.0, 0.0, 0.0, 1.0, 9.0, 0.0]]
        got = self.earthpatch.props_off_course(st, frame, rows)
        self.assertEqual([r[2] for r in got], [30.0, 1.0], "the fence on the course goes; off it, and other rows, stay")

    def test_a_gap_in_the_guard_rail_the_course_goes_through(self):
        """A road tile's guard rails (P.guardrail_rows) get a gap where the course goes through them; a rail beside
        the course, along it, stays (the user, 2026-11-12)."""
        try:
            import blockworker
        except ImportError:
            self.skipTest("no blockworker")
        if not hasattr(blockworker, "_tile_parts"):
            self.skipTest("BeamNG.Earth before 1.7")
        from gpsd import corridor
        st = self.earthpatch.state()
        frame = self.geodesy.EnuFrame(*ll(1000, 0), 0.0)
        across = [[0, 0.0, float(y), 0.0, 90.0, 0.0, 0.9, 0] for y in range(-42, 43, 3)]     # (the course: y = 0)
        beside = [[0, float(x), 9.0, 0.0, 0.0, 0.0, 0.9, 0] for x in range(-30, 31, 3)]
        got = self.earthpatch.rails_off_course(st, frame, across + beside)
        ys = [r[2] for r in got if r[1] == 0.0 and r[4] == 90.0]
        self.assertTrue(ys and all(abs(y) > corridor.RAIL_GAP_M for y in ys), ys)
        self.assertTrue(any(abs(y) < 15 for y in ys), "only a gap, not the whole rail")
        self.assertEqual(len([r for r in got if r[4] == 0.0]), len(beside), "the rail along the course stays")

    def test_the_layer_with_the_track_has_its_own_cell_id(self):
        """1.8 keeps a cell's road facts by its layer's cell id (roads._FACTS_MEM, the revisit cache) and takes a road's
        lanes and bridges from its home cell's copy (_bnge_neighbours): the layer with the track has the neighbours as
        BeamNG.Earth's own has them, and an id of its own, of this ground."""
        st = self.earthpatch.state()
        key = self.mapcells.cell_of(*ll(2500, 0))
        base = st.orig_cell(self.md, key, ("roads",), "demand").layers["roads"]
        f = self.roads(*ll(2500, 0))
        self.assertIsNot(f, base)
        cid = base.__dict__.get("_bnge_cell")
        if cid is None:
            self.skipTest("BeamNG.Earth before 1.7: no cell ids")
        mine = f.__dict__.get("_bnge_cell")
        self.assertEqual(mine[0], cid[0], "the same cell (home_copy compares it)")
        self.assertEqual(mine[2:], cid[2:], "the same map data")
        self.assertNotEqual(mine, cid)
        self.assertIn(self.earthpatch.share_tag(st), mine[1])
        if "_bnge_neighbours" in base.__dict__:
            self.assertIs(f.__dict__.get("_bnge_neighbours"), base.__dict__["_bnge_neighbours"])

    def test_cells_keep_earths_extras(self):
        """BeamNG.Earth 1.7 hangs per-cell extras on a decoded roads layer (OpenStreetMap's railway nodes for the level
        crossings, the grade separations' hook): the layer made with the track keeps them, the latter for its own
        rows."""
        base = self.earthpatch.state().orig_cell(self.md, self.mapcells.cell_of(*ll(2500, 0)), ("roads",)).layers["roads"]
        f = self.roads(*ll(2500, 0))
        self.assertIsNot(f, base, "the track was added in this cell")
        if "_bnge_gradesep" in base.__dict__:
            hook = f.__dict__.get("_bnge_gradesep")
            self.assertTrue(callable(hook) and hook is not base.__dict__["_bnge_gradesep"])
            self.assertIsInstance(hook(f), dict)
        nodes = [(-116.6, 31.8, {"railway": "level_crossing", "crossing:barrier": "full"})]
        base.__dict__["_rail_nodes"], base.__dict__["_rails_built"] = nodes, "v9"
        base.__dict__["_lanes_built"] = "L3"            # (1.7.1: OpenStreetMap's lane tags)
        try:
            f2 = self.roads(*ll(2500, 0))
            self.assertEqual(f2.__dict__.get("_rail_nodes"), nodes, "the railway nodes go along")
            self.assertEqual(f2.__dict__.get("_rails_built"), "v9")
            self.assertEqual(f2.__dict__.get("_lanes_built"), "L3", "the lane tags' mark too")
        finally:
            base.__dict__.pop("_rail_nodes", None)
            base.__dict__.pop("_rails_built", None)
            base.__dict__.pop("_lanes_built", None)

    def test_track_only_where_no_road_and_width_from_terrain(self):
        seen = self.painted()
        self.assertTrue(seen, "something painted")
        xs = np.concatenate([x for x, _ in seen.values()])
        if self.earthpatch.state().current().paint.tv >= cr.OVER_DIRT_TV:
            # (terrain 27: the course's own track along the mapped dirt road it follows too, the whole way)
            self.assertTrue(((xs > 2200) & (xs < 2400)).any() and ((xs > 2600) & (xs < 2800)).any(),
                            "the track along the mapped dirt road")
        else:
            self.assertFalse(((xs > 2020) & (xs < 2980)).any(), "no track on top of the mapped road")
        self.assertTrue(((xs > 100) & (xs < 1900)).any() and ((xs > 3100) & (xs < 4100)).any() and (xs > 4300).any(),
                        "track where the course leaves the roads, and across the crossing road")

        def width_at(x0):
            ws = [w for x, w in seen.values() if x.min() <= x0 <= x.max()]
            return min(ws) if ws else None
        v8 = self.earthpatch.state().current().paint.tv >= cr.CURVES_TV        # (terrain 8: wider tracks)
        self.assertEqual(width_at(1000), cr.WIDTH_MAX_V8 if v8 else cr.WIDTH_MAX, "open desert: wide")
        self.assertLessEqual(width_at(4000), 6.0 if v8 else 4.0, "hillside: narrow")
        lo, hi = (5.0, 8.5) if v8 else (4.0, 6.5)
        self.assertTrue(lo <= width_at(5600) <= hi, f"canyon floor: medium ({width_at(5600)})")
        self.assertLessEqual(width_at(4000), width_at(5600))
        self.assertLess(width_at(5600), width_at(1000))

    def drawn_dirt(self, frame, tx, ty, cells, chunks):
        """The dirt track as this BeamNG.Earth draws it in a road tile: its DecalRoad pieces (up to 1.5.5), or (1.6:
        the carriageways painted into the ground's photo, roads.ROADS_IN_GROUND) the dirt the photo gets painted with,
        as (width m,) per painted segment."""
        import roads as roadsmod
        if not getattr(roadsmod, "ROADS_IN_GROUND", False):
            return [c["w"] for c in chunks if c["m"] == "m_dirt_road"]
        import surface
        x0, y0, x1, y1 = roadsmod.tile_bbox(tx, ty)
        px = 256
        got = surface._road_segments(frame, x0, y0, x1 - x0, px, px, cells)
        if got is None:
            return []
        _, hws, kind = got
        dirt = list(surface.PHOTO_ROAD_RGBA).index("dirt")
        edge = getattr(surface, "PHOTO_ROAD_EDGE_M", 0.0)       # (1.7.1: painted this much past each edge)
        return [round(float(h) * 2 * (x1 - x0) / px - 2 * edge, 2) for h, k in zip(hws, kind) if k == dirt]

    def drawn_paved(self, frame, tx, ty, cells, chunks):
        import roads as roadsmod
        if not getattr(roadsmod, "ROADS_IN_GROUND", False):
            return [c for c in chunks if c["m"] == "road_asphalt_2lane"]
        import surface
        x0, y0, x1, y1 = roadsmod.tile_bbox(tx, ty)
        got = surface._road_segments(frame, x0, y0, x1 - x0, 256, 256, cells)
        paved = list(surface.PHOTO_ROAD_RGBA).index("paved")
        return [] if got is None else [k for k in got[2] if k == paved]

    def test_strip_shade_by_the_land(self):
        """The track's shade by its land, half a kilometre at a time: bare desert the lightest dirt, green country the
        darkest; one shade for a whole stretch; none without the land's facts."""
        from gpsd import courseroads as cr_
        ep = self.earthpatch
        c = cr_.Course([ll(x, 0.0) for x in range(0, 2001, 50)], 1.0, "Shade", 14)
        n = 101
        desert = {"a": 0, "b": 100, "arid": [1.0] * n, "cover": [0.0] * n, "lake": [0.0] * n, "rock": [0.0] * n}
        green = dict(desert, arid=[0.1] * n, cover=[0.9] * n)
        self.assertEqual(ep.strip_shade(c, {0: desert}, 10), 3)
        self.assertEqual(ep.strip_shade(c, {0: green}, 10), 2)
        mixed = dict(desert, arid=[1.0] * 50 + [0.1] * 51, cover=[0.0] * 50 + [0.9] * 51)
        self.assertEqual({ep.strip_shade(c, {0: mixed}, i) for i in range(0, 50)}, {3}, "one shade per stretch")
        self.assertEqual({ep.strip_shade(c, {0: mixed}, i) for i in range(50, 100)}, {2})
        self.assertIsNone(ep.strip_shade(c, {0: {"a": 0, "b": 100}}, 10))
        self.assertIsNone(ep.strip_shade(c, {}, 10))

    def test_one_strip_look_along_the_track(self):
        """BeamNG.Earth 1.8's dirt strips over the course's track: the pieces of a stretch one shade (by its land), one
        texture length, its texture running on from the piece before (strip_look; the user, 2026-11-12: the track a
        patchwork of light and dark blocks)."""
        import roads as roadsmod
        if not getattr(roadsmod, "DIRT_STRIPS", False) or not hasattr(roadsmod, "DIRT_LOOK"):
            self.skipTest("no dirt strips in this BeamNG.Earth")
        from gpsd import courseroads as cr_
        frame = self.geodesy.EnuFrame(*ll(600, 0), 0.0)
        tx, ty = 0, 0
        cells = [self.md.cell(k, layers=("roads",)).layers["roads"] for k in roadsmod.cells_of_tile(frame, tx, ty)]
        ids = {str(i) for f in cells if f is not None for i in f.ids if str(i).startswith(cr_.ID_PREFIX)}
        self.assertGreater(len(ids), 1, "the track in pieces here")
        chunks = roadsmod.build_tile(frame, tx, ty, cells, lambda la, lo: ground(la, lo))
        vary = set(roadsmod.DIRT_LOOK["dirt"].get("vary") or ())
        strips = [c for c in chunks if c.get("m") in vary and c.get("s0") is not None]
        self.assertTrue(strips, "dirt strips drawn")
        by = {}
        for c in strips:
            by.setdefault(int(c["s0"] // (self.earthpatch.SHADE_STRETCH_N * cr_.STEP_M)), set()).add(c["m"])
        self.assertTrue(all(len(v) == 1 for v in by.values()), f"one shade per stretch of the course: {by}")
        self.assertEqual({c["tl"] for c in strips}, {round(roadsmod.DIRT_LOOK["dirt"]["aspect"] *
                                                           self.earthpatch.STRIP_WIDTH_M, 2)})
        self.assertGreater(max(c["s0"] for c in strips), 100.0, "the pieces' distance along the course")

    def test_road_tiles_and_grading(self):
        import grading
        import roads as roadsmod
        frame = self.geodesy.EnuFrame(*ll(3800, 0), 0.0)

        def elev(lat, lon):
            return ground(lat, lon)
        # the tile with the hillside's track in it
        tx, ty = int(math.floor(200 / roadsmod.TILE)), int(math.floor(0 / roadsmod.TILE))
        cells = [self.md.cell(k, layers=("roads",)).layers["roads"] for k in roadsmod.cells_of_tile(frame, tx, ty)]
        chunks = roadsmod.build_tile(frame, tx, ty, cells, elev)
        dirt = self.drawn_dirt(frame, tx, ty, cells, chunks)
        self.assertTrue(dirt, "the dirt track drawn in the tile")
        # (1.8 tapers a road's width over its last metres where it meets a road of another width: roads.road_tapers)
        hill = 6.0 if self.earthpatch.state().current().paint.tv >= cr.CURVES_TV else 4.0     # (terrain 8: wider)
        self.assertTrue(np.median(dirt) <= hill and all(w <= hill + 0.5 for w in dirt), dirt)
        # the ground graded flat across the track on the 30 % hillside: a shelf
        g = grading.Grader(frame, self.md, elev)
        la, lo = ll(np.full(5, 4000.0), np.array([-1.0, -0.5, 0.0, 0.5, 1.0]))
        z = g.apply(la, lo, elev(la, lo))
        self.assertLess(np.ptp(z), 0.1, f"flat across the core: {z}")
        self.assertGreater(np.ptp(elev(la, lo)), 0.5)

    def test_bridges_the_course_goes_under_kept(self):
        """(terrain 17; the user, 2026-11-13: "the bridge should be on top and dirt road below") The bridges the course
        goes under off the roads or on a dirt road stay bridges (their ground dug down under them: shaping.py)."""
        import roads as roadsmod
        if self.earthpatch.state().current().paint.tv != 17:
            self.skipTest("terrain 17 only (18 keeps those standing over the course: test_terrain_18_bridges)")
        for x, fid in ((1500, "0cc3"), (1800, "0ff8"), (2200, "0ee5"), (2500, "0dd4"), (2700, "0ff6")):
            f = self.roads(*ll(x, 0))
            self.assertEqual([k for _, _, k in roadsmod.level_ranges(f, f.index(fid))], ["bridge"], fid)

    def test_creek_bridge_on_the_course_made_a_ground_road(self):
        import roads as roadsmod
        if self.earthpatch.state().current().paint.tv == 17:
            self.skipTest("terrain 17 keeps it (test_bridges_the_course_goes_under_kept)")
        f = self.roads(*ll(1500, 0))
        i = f.index("0cc3")
        self.assertGreaterEqual(i, 0)
        self.assertEqual([k for _, _, k in roadsmod.level_ranges(f, i)], [], "no bridge range left")
        self.assertEqual(len(roadsmod.ground_parts(f, i)), 1, "the whole road on the ground")
        self.assertIsNone(roadsmod.bridge_specs(f)[i])
        # an overpass over the mapped road the course follows, high enough on its embankments: stays a bridge
        g = self.roads(*ll(2500, 0))
        j = g.index("0dd4")
        self.assertEqual([k for _, _, k in roadsmod.level_ranges(g, j)], ["bridge"])
        # one whose deck cannot clear that road (its ends at the road's height): a crossing at grade
        h = self.roads(*ll(2200, 0))
        self.assertEqual([k for _, _, k in roadsmod.level_ranges(h, h.index("0ee5"))], [], "the low overpass flattened")
        # one over the road in a cutting: the hills are high, but its ends are graded down to the road (and a motorway)
        c = self.roads(*ll(2700, 0))
        if self.earthpatch.state().current().paint.tv >= 18:
            # (terrain 18: over a dirt road its deck can still stand a few metres over it: kept, dug under)
            self.assertEqual([k for _, _, k in roadsmod.level_ranges(c, c.index("0ff6"))], ["bridge"],
                             "the overpass in a cutting over the dirt road kept")
        else:
            self.assertEqual([k for _, _, k in roadsmod.level_ranges(c, c.index("0ff6"))], [],
                             "the overpass in a cutting flattened")
        # the road tile at the crossing: no bridge deck, the dirt track crossing the road
        frame = self.geodesy.EnuFrame(*ll(1500, 0), 0.0)
        tx, ty = int(math.floor(0 / roadsmod.TILE)), int(math.floor(0 / roadsmod.TILE))
        cells = [self.md.cell(k, layers=("roads",)).layers["roads"] for k in roadsmod.cells_of_tile(frame, tx, ty)]
        chunks = roadsmod.build_tile(frame, tx, ty, cells, lambda la, lo: ground(la, lo))
        self.assertFalse([c for c in chunks if c.get("deck") or c.get("ctx")], "no deck")
        self.assertTrue(self.drawn_dirt(frame, tx, ty, cells, chunks), "the track")
        self.assertTrue(self.drawn_paved(frame, tx, ty, cells, chunks), "the road, at grade")

    def test_motorway_bridge_over_the_course_judged_by_its_headroom(self):
        """A motorway's bridge the course passes under off the roads: kept where the deck can stand high over the
        course (a canyon), a crossing at grade where it cannot (a wash the elevation data filled in: the deck stood a
        metre over the course, a wall across it; the user's Libramiento de Ensenada, 2026-10-31)."""
        import roads as roadsmod
        if self.earthpatch.state().current().paint.tv == 17:
            self.skipTest("terrain 17 keeps it (test_bridges_the_course_goes_under_kept)")
        f = self.roads(*ll(1800, 0))
        self.assertEqual([k for _, _, k in roadsmod.level_ranges(f, f.index("0ff8"))], [], "no headroom: at grade")
        g = self.roads(*ll(5500, 0))
        self.assertEqual([k for _, _, k in roadsmod.level_ranges(g, g.index("0ff9"))], ["bridge"],
                         "over the canyon: the course passes under")

    def test_bridges_over_the_course_listed(self):
        """(terrain 13) The relief windows list the bridges crossing the course (the dips under them: shaping.py), each
        marked when the clear course makes it a crossing at grade."""
        st = self.earthpatch.state()
        course = st.current().paint
        if course.tv < 13:
            self.skipTest("an older terrain version")
        from gpsd import courseroads as cr_
        got = {}
        for x in (1800.0, 5500.0):
            k = int(x / cr_.STEP_M) // cr_.WINDOW
            prof = st.relief_window(self.md, course, k, "demand")
            for b in prof.get("ux") or ():
                got[b["id"]] = b
        self.assertIn("0ff8", got)
        self.assertEqual(got["0ff8"]["f"], 0 if course.tv == 17 else 1,
                         "the wash's: kept (terrain 17), a crossing at grade (before)")
        self.assertIn("0ff9", got)
        self.assertEqual(got["0ff9"]["f"], 0, "over the canyon: kept")
        self.assertGreater(got["0ff9"]["hw"], 3.0)

    def test_toll_plaza_kept(self):
        """A toll plaza on the course stays for BeamNG.Earth to draw its booths (its islands, their booths, its flat
        footprint); a low slab and a kiosk on the course that are not a plaza's are still left out."""
        key = self.mapcells.cell_of(*ll(3300, 0))
        cd = self.md.cell(key, layers=("buildings", "building_parts"))
        self.assertEqual(sorted(str(i) for i in cd.layers["buildings"].ids), ["t0", "t1", "t2"])
        self.assertEqual(sorted(str(i) for i in cd.layers["building_parts"].ids), ["p1", "p2"])
        from gpsd import corridor
        self.assertTrue(corridor.toll_like(cd.layers["buildings"], 1))
        # and BeamNG.Earth draws its toll booths there (its own detection, on what the cells now hold)
        import buildings as bm
        import roads as roadsmod
        frame = self.geodesy.EnuFrame(*ll(3200, -100), 0.0)
        x0, y0, x1, y1 = roadsmod.tile_bbox(0, 0)
        cds = [self.md.cell(k, layers=("buildings", "building_parts", "roads"))
               for k in roadsmod.cells_of_tile(frame, 0, 0, margin=0.0)]
        items = bm.tile_buildings(frame, x0, y0, x1, y1, [c.layers.get("buildings") for c in cds],
                                  lambda la, lo: ground(la, lo), part_layers=[c.layers.get("building_parts") for c in cds],
                                  roads_xy=bm.road_lines(frame, [c.layers.get("roads") for c in cds], x0, y0))
        if hasattr(bm, "toll_booth_rows"):              # (BeamNG.Earth 1.5.5 on)
            self.assertEqual(len(bm.toll_booth_rows(items, x0, y0)), 2, "both toll booths drawn")

    def test_buildings_on_the_course_left_out(self):
        f = self.md.cell(self.mapcells.cell_of(*ll(800, 0)), layers=("buildings",)).layers["buildings"]
        self.assertEqual([str(i) for i in f.ids], ["b2"])
        self.assertEqual(len(f.parts(0)[0][0]), 5)
        # clearing off: both
        pts = [list(ll(x, 0.0)) for x in range(0, 6001, 50)]
        self.paintfile.write_json(self.paintfile.course_path(), {"enabled": True, "paint": True, "clear": False,
                                                                   "name": "Test 1000", "scale": 1.0, "points": pts})
        self.earthpatch.state().checked = -1e9
        os.utime(self.paintfile.course_path())
        f = self.md.cell(self.mapcells.cell_of(*ll(800, 0)), layers=("buildings",)).layers["buildings"]
        self.assertEqual(sorted(str(i) for i in f.ids), ["b1", "b2"])
        self.paintfile.write_course(pts, "Test 1000", 1.0, True, "test:1")
        self.earthpatch.state().checked = -1e9
        os.utime(self.paintfile.course_path())

    def test_walls_cut_along_the_course(self):
        from gpsd import corridor
        wall = {"base": np.array([[x, 3.0] for x in range(-50, 51, 5)], float), "top": np.ones(21),
                "foot": np.zeros(21), "toward": np.tile([0.0, -1.0], (21, 1))}
        course = [np.array([[0.0, -100.0], [0.0, 100.0]])]          # crossing the wall's road at x = 0
        cut = corridor.cut_walls([wall], course)
        self.assertEqual(len(cut), 2)
        self.assertTrue(all(np.abs(w["base"][:, 0]).min() > corridor.CLEAR_M for w in cut))
        self.assertEqual(len(cut[0]["top"]), len(cut[0]["base"]))

    def test_props_in_the_way_left_out(self):
        """BeamNG.Earth 1.8's mapped props: a fence the course crosses gets a gap where it goes through, a container
        on the course goes; the rest (a street lamp beside it, the fence and the containers further off) stay."""
        from gpsd import corridor
        course = [np.array([[0.0, -100.0], [0.0, 100.0]])]
        rows = [["chainlink", float(x), 5.0, 0.0, 0.0, 1.0, 2.0, 0.0] for x in range(-30, 31, 3)]
        rows += [["streetlamp", 1.0, 0.0, 0.0, 0.0, 1.0, 8.0, 0.0], ["container", 12.0, 0.0, 0.0, 0.0, 1.0, 2.6, 0.0],
                 ["container", 14.0, 30.0, 0.0, 0.0, 1.0, 2.6, 0.0], ["noisewall", -3.0, -40.0, 0.0, 0.0, 1.0, 2.4, 0.0]]
        got = corridor.props_off(rows, course, corridor.CLEAR_M)
        fence = sorted(r[1] for r in got if r[0] == "chainlink")
        self.assertTrue(fence and all(abs(x) > corridor.CLEAR_M + 1.5 for x in fence), fence)
        self.assertEqual(len(fence), len([x for x in range(-30, 31, 3) if abs(x) > 7.5]), "only where it goes through")
        kinds = [(r[0], r[1]) for r in got if r[0] != "chainlink"]
        self.assertEqual(kinds, [("streetlamp", 1.0), ("container", 14.0)], "the lamp and the far container stay")
        self.assertEqual(corridor.props_off(rows, [], corridor.CLEAR_M), rows)

    def test_rail_gaps(self):
        """corridor.rails_off: a perpendicular crossing opens ~2 x RAIL_GAP_M, a shallow one more along the rail (the
        way out of a lane onto a dirt road beside it), and another rail across the road stays."""
        from gpsd import corridor
        rail = [[0, float(x), 0.0, 0.0, 0.0, 0.0, 0.9, 0] for x in range(-60, 61, 3)]      # along y = 0, yaw 0
        other = [[0, float(x), -8.0, 0.0, 180.0, 0.0, 0.9, 0] for x in range(-60, 61, 3)]  # the far side's
        def gap(course):
            got = corridor.rails_off(rail + other, course)
            xs = sorted(r[1] for r in got if r[2] == 0.0)
            return [x for x in range(-60, 61, 3) if x not in xs], len([r for r in got if r[2] == -8.0])
        cut, far = gap([np.array([[0.5, -50.0], [0.5, 50.0]])])
        self.assertTrue(cut and max(abs(x) for x in cut) <= corridor.RAIL_GAP_M + 3, cut)
        self.assertTrue(len(other) - 5 <= far < len(other), "a course across the road: a gap in the far rail too")
        a = math.radians(15.0)
        shallow = [np.array([[-10.0, -4.0], [60.0, 70.0 * math.tan(a) - 4.0]])]     # (from the lane between them)
        cut, far = gap(shallow)
        self.assertTrue(cut and max(cut) - min(cut) > 25, cut)
        self.assertEqual(far, len(other), "the far side's rail, not crossed, stays")
        self.assertEqual(corridor.rails_off(rail, []), rail)
        self.assertEqual(corridor.rails_off(rail, [np.array([[-60.0, 5.0], [60.0, 5.0]])]), rail, "alongside: none")

    def test_walls_alongside_stay(self):
        from gpsd import corridor
        wall = {"base": np.array([[5.0, y] for y in range(-50, 51, 5)], float), "top": np.ones(21),
                "foot": np.zeros(21), "toward": np.tile([-1.0, 0.0], (21, 1))}
        course = [np.array([[0.0, -100.0], [0.0, 100.0]])]          # along the wall, 5 m from it
        self.assertEqual(len(corridor.cut_walls([wall], course)), 1)
        self.assertEqual(len(corridor.cut_walls([wall], course)[0]["base"]), 21)

    def test_plan_with_a_route(self):
        from gpsd import earthpatch
        pts = [list(ll(x, 0.0)) for x in range(0, 2001, 50)]
        route = [list(ll(x, 300.0)) for x in range(0, 2001, 50)]
        plan = earthpatch.parse_plan({"enabled": True, "lines": [
            {"kind": "course", "points": pts, "name": "C", "paint": True, "clear": True},
            {"kind": "route", "points": route, "name": "R", "clear": True, "paint": True}]})
        self.assertEqual([c.kind for c in plan.lines], ["course", "route"])
        self.assertIs(plan.paint, plan.lines[0], "only the course gets a dirt track")
        self.assertEqual([c.clear_m for c in plan.clearing], [corridor_clear(), route_clear()])
        legacy = earthpatch.parse_plan({"enabled": True, "points": pts, "name": "Old", "paint": False})
        self.assertIsNone(legacy.paint)
        self.assertEqual(len(legacy.clearing), 1)
        self.assertIsNone(earthpatch.parse_plan({"enabled": False, "lines": []}))

    def test_missing_data_is_never_kept_as_terrain(self):
        """A fetch that failed (or was put off) is not "no trees" / "no lake", and heights from the fallback DEM are not
        kept: the course's ground is planned once on complete data, the same every time."""
        from gpsd import earthpatch as ep
        st = self.earthpatch.state()

        class Boom(Exception):
            pass
        orig = st.orig_cell

        def failing(md, key, layers, kind="demand"):
            if "canopy" in layers or "water" in layers:
                raise Boom("deferred")
            return orig(md, key, layers, kind)
        st.orig_cell = failing
        try:
            la, lo = ll(np.array([100.0, 200.0]), np.zeros(2))
            with self.assertRaises(Boom):
                st.canopy_fn(self.md, "background")(la, lo)
            st.water.clear()
            with self.assertRaises(Boom):
                st.lake_fn(self.md, "background")(la, lo)
        finally:
            st.orig_cell = orig
            st.water.clear()

        class FakeDem:
            served = {}
        la, lo = ll(np.array([0.0, 50.0]), np.zeros(2))
        self.assertFalse(ep.dem_fallback(FakeDem(), la, lo, 15))
        z, tile = 15, 512
        fx = (lo / 360.0 + 0.5) * (2 ** z) * tile - 0.5
        fy = (0.5 - np.arcsinh(np.tan(np.radians(la))) / (2 * np.pi)) * (2 ** z) * tile - 0.5
        key = (z, int(fx[0]) // tile, int(fy[0]) // tile)
        FakeDem.served = {key: "mapterhorn"}
        self.assertFalse(ep.dem_fallback(FakeDem(), la, lo, 15))
        FakeDem.served = {key: "aws-terrarium"}
        self.assertTrue(ep.dem_fallback(FakeDem(), la, lo, 15))

    def test_auto_terrain_plan(self):
        from gpsd import earthpatch
        import vegetation
        pts = [list(ll(x, 0.0)) for x in range(0, 2001, 50)]
        base = {"enabled": True, "lines": [{"kind": "course", "points": pts, "name": "C", "rough": "auto"}]}
        plain = earthpatch.parse_plan(base).paint
        self.assertEqual((plain.rough, plain.dangers), ("auto", []))
        base["lines"][0]["dangers"] = [list(ll(1000, 30)), list(ll(1500, 400)), ["bad"]]
        c = earthpatch.parse_plan(base).paint
        self.assertEqual(c.dangers, [1000.0], "the one by the line, at its place along it")
        self.assertNotEqual(c.key, plain.key, "the ground is made again with them")
        # the boulders' model: the cell's own rocks' (they fit the place), else by region
        it = vegetation.Items(*(np.zeros(3) for _ in range(9)))
        it.kind = np.array([vegetation.KIND_TREE, vegetation.KIND_ROCK, vegetation.KIND_ROCK], np.uint8)
        it.group = np.array([vegetation.G_CONIFER, vegetation.G_ROCK, vegetation.G_ROCK], np.uint8)
        g = earthpatch.rock_groups(it, vegetation, np.array([31.0, 31.0]), np.array([-115.0, -115.0]))
        self.assertEqual(g.tolist(), [vegetation.G_ROCK] * 2)
        g = earthpatch.rock_groups(vegetation._empty(), vegetation, np.array([31.0]), np.array([-115.0]))
        self.assertEqual(g.tolist(), [vegetation.G_DESERT_ROCK])

    def test_grade_separation_reads_the_map_as_it_is(self):
        """BeamNG.Earth 1.7's grade separation reads a cell's neighbours in its own threads: they get its roads without
        the course's track (merging the track plans windows, whose road specs ask the grade separation again: the
        road workers deadlocked, the user's server.log 2026-10-29)."""
        import threading
        f = self.roads(*ll(1000, 0))
        self.assertTrue(any(str(i).startswith(cr.ID_PREFIX) for i in f.ids), "the track, for everyone else")
        got = {}

        def read():
            got["f"] = self.roads(*ll(1000, 0))
        t = threading.Thread(target=read, name=self.earthpatch.GRADESEP_THREADS + "_3")
        t.start(); t.join(60)
        self.assertIn("f", got)
        g = got["f"]
        self.assertFalse(any(str(i).startswith(cr.ID_PREFIX) for i in (g.ids if g is not None else [])),
                         "the grade separation's neighbour read: the map's roads only")

    def test_no_deadlock_with_grade_separation_on(self):
        """The deadlock itself: grade separation reading every cell's neighbours (BNE_GRADESEP=on; Ensenada's cells
        with short tunnels do so in the default mode), a course whose windows nobody planned yet, a fresh map data:
        a cell on the course still comes back."""
        import threading
        try:
            import gradesep
        except ImportError:
            self.skipTest("BeamNG.Earth before 1.7: no grade separation")
        import mapdata
        on, tun = gradesep.ON, getattr(gradesep, "TUNNELS", None)       # (1.7.0: ON only)
        gradesep.ON = gradesep.TUNNELS = True
        pts = [list(ll(x, 3.0)) for x in range(0, 6001, 50)]
        try:
            self.paintfile.write_course(pts, "Deadlock", 1.0, True, "test:deadlock")
            self.earthpatch.state().checked = -1e9
            md = mapdata.MapData(tempfile.mkdtemp(prefix="egps-md-gs-"), fetcher=object())
            got = {}

            def read():
                f = md.cell(self.mapcells.cell_of(*ll(1000, 3)), layers=("roads",)).layers["roads"]
                import roads
                roads.road_specs(f, None, None)         # (its level ranges: the grade separation, the neighbours)
                got["f"] = f
            t = threading.Thread(target=read, daemon=True)
            t.start(); t.join(90)
            self.assertIn("f", got, "came back (deadlocked before 1.6.7)")
        finally:
            gradesep.ON = on
            if tun is None:
                del gradesep.TUNNELS
            else:
                gradesep.TUNNELS = tun
            pts = [list(ll(x, 0.0)) for x in range(0, 6001, 50)]
            self.paintfile.write_course(pts, "Test 1000", 1.0, True, "test:1")
            self.earthpatch.state().checked = -1e9
            os.utime(self.paintfile.course_path())

    def test_turning_off(self):
        self.paintfile.write_course([], "", 1.0, False, "")
        self.earthpatch.state().checked = -1e9
        f = self.roads(*ll(1000, 0))
        self.assertFalse(any(str(i).startswith(cr.ID_PREFIX) for i in (f.ids if f is not None else [])))
        pts = [list(ll(x, 0.0)) for x in range(0, 6001, 50)]
        self.paintfile.write_course(pts, "Test 1000", 1.0, True, "test:1")
        self.earthpatch.state().checked = -1e9
        os.utime(self.paintfile.course_path())

    def test_the_first_ground_stays_and_a_pin_brings_back_a_snapshot(self):
        """A window is written once: what another process planned first is everyone's. A plan pinned to a snapshot
        (a replay's ground) uses the snapshot's windows as they are."""
        import time as _t
        ep, pf = self.earthpatch, self.paintfile
        st = ep.state()
        course = st.current().paint
        k = course.windows_near(*ll(1000, 0), 10)[0]
        path = os.path.join(pf.windows_dir(course.cid), f"w{k:06d}.json")
        mine = {"algo": cr.ALGO, "pieces": [{"id": "mine"}]}
        first = {"algo": cr.ALGO, "pieces": [{"id": "first"}]}
        if os.path.exists(path):
            os.unlink(path)
        self.assertEqual(pf.write_json_first(path, first), first)
        self.assertEqual(pf.write_json_first(path, mine), first, "never replaced")
        os.unlink(path)
        # pinned: a snapshot of this course with its own window k
        snap = pf.snapshots_dir("rec_pin_test")
        os.makedirs(snap, exist_ok=True)
        pf.write_json(os.path.join(snap, "meta.json"), {"cid": course.cid})
        pf.write_json(os.path.join(snap, f"w{k:06d}.json"), {"algo": cr.ALGO, "pieces": [{"id": "recorded"}]})
        obj = pf.read_json(pf.course_path())
        try:
            obj["pin"] = "rec_pin_test"
            pf.write_json(pf.course_path(), obj)
            t = _t.time_ns()
            os.utime(pf.course_path(), ns=(t, t))
            st.checked = -1e9
            c2 = st.current().paint
            self.assertTrue(c2.pin and c2.key != course.key)
            self.assertEqual(st.window(self.md, c2, k, "demand"), [{"id": "recorded"}])
            self.assertFalse(os.path.exists(path), "nothing written to the course's own ground")
            obj["pin"] = "not_this_course"
            pf.write_json(pf.course_path(), obj)
            os.utime(pf.course_path(), ns=(t + 10 ** 9, t + 10 ** 9))
            st.checked = -1e9
            self.assertIsNone(st.current().paint.pin, "another course's snapshot: planned as usual")
        finally:
            obj.pop("pin", None)
            pf.write_json(pf.course_path(), obj)
            os.utime(pf.course_path(), ns=(_t.time_ns() + 2 * 10 ** 9,) * 2)
            st.checked = -1e9
            st.current()

    def test_plan_cache_kept_per_ground(self):
        """BeamNG.Earth 1.6.1's plan cache (road plans shared by its processes on disk, per anchor): the dirt track is
        in those plans, so each GPS ground has its own folder; another course or setting at the same anchor never reads
        the old one's plans."""
        try:
            import plancache
        except ImportError:
            self.skipTest("BeamNG.Earth before 1.6.1: no plan cache")
        import grading
        ep, pf = self.earthpatch, self.paintfile
        st = ep.state()
        frame = self.geodesy.EnuFrame(*ll(1000, 0), 0.0)
        g = grading.Grader(frame, self.md, lambda la, lo: ground(la, lo))
        old = os.environ.get(plancache.RUN_ENV)
        os.environ[plancache.RUN_ENV] = "test_run"
        try:
            a = plancache.for_grader(self.md.cache_dir, g, None, None)
            self.assertIn("egps-" + ep.share_tag(st), a.dir, "the GPS ground in the folder")
            self.assertTrue(os.path.basename(a.dir).split(".v")[0] == a.signature, "the folder still named by its "
                            "signature (1.8's world bundles export it by that name; 1.11 adds the map data's versions)")
            if hasattr(a, "_bake_expect") and a.persist is not None:
                # (1.8: plans shared with the BeamMP server's players and baked packs are matched by this; kept
                # across updates by format_key)
                self.assertEqual(a._bake_expect().get("egps"), ep.share_tag(st), "shared plans: this ground's only")
                import revisit
                fk = revisit.format_key
                self.assertNotEqual(fk("plans", 3, "x"), fk._orig("plans", 3, "x"), "kept plans: by the ground too")
                self.assertEqual(fk("cellfacts", 2, "x"), fk._orig("cellfacts", 2, "x"),
                                 "BeamNG.Earth's own cell facts as they are (a layer with the track has its own id)")
            obj = pf.read_json(pf.course_path())
            try:
                pf.write_json(pf.course_path(), dict(obj, rough="extra" if obj.get("rough") != "extra" else "mild"))
                t = __import__("time").time_ns()
                os.utime(pf.course_path(), ns=(t, t))
                st.checked = -1e9
                b = plancache.for_grader(self.md.cache_dir, g, None, None)
                self.assertNotEqual(a.dir, b.dir, "another ground at the same anchor: another folder")
            finally:
                pf.write_json(pf.course_path(), obj)
                os.utime(pf.course_path(), ns=(__import__("time").time_ns() + 10 ** 9,) * 2)
                st.checked = -1e9
                st.current()
        finally:
            if old is None:
                os.environ.pop(plancache.RUN_ENV, None)
            else:
                os.environ[plancache.RUN_ENV] = old

    def test_revisit_cache_kept_per_ground(self):
        """BeamNG.Earth 1.6.3's revisit cache (a place's road tiles, far tiles, road plans and cell facts kept for the
        next visit): keyed by the GPS ground too, so a place built with one course or setting never comes back under
        another; with nothing painted, BeamNG.Earth's own key; a build the painter could not finish is not kept."""
        try:
            import revisit
        except ImportError:
            self.skipTest("BeamNG.Earth before 1.6.3: no revisit cache")
        ep, pf = self.earthpatch, self.paintfile
        st = ep.state()
        self.assertTrue(getattr(revisit.key, "_earthgps", False), "the hook is in")
        orig = revisit.key.__closure__ and [c.cell_contents for c in revisit.key.__closure__
                                             if callable(c.cell_contents) and c.cell_contents is not ep.share_tag]
        a = revisit.key("roads", 31.86, -116.6, 15, 1, 2)
        self.assertNotEqual(a, revisit.key("roads", 31.86, -116.6, 15, 1, 3), "still the tile's own")
        obj = pf.read_json(pf.course_path())
        try:
            pf.write_json(pf.course_path(), dict(obj, rough="extra" if obj.get("rough") != "extra" else "mild"))
            t = __import__("time").time_ns()
            os.utime(pf.course_path(), ns=(t, t))
            st.checked = -1e9
            b = revisit.key("roads", 31.86, -116.6, 15, 1, 2)
            self.assertNotEqual(a, b, "another ground at the same place: another key")
        finally:
            pf.write_json(pf.course_path(), obj)
            os.utime(pf.course_path(), ns=(__import__("time").time_ns() + 10 ** 9,) * 2)
            st.checked = -1e9
            st.current()
        self.assertEqual(revisit.key("roads", 31.86, -116.6, 15, 1, 2), a, "the same ground again: the same key")
        # nothing painted: BeamNG.Earth's own key (its cache shared as it is)
        from unittest import mock
        with mock.patch.object(ep, "share_tag", lambda s: "-"):
            plain = revisit.key("roads", 31.86, -116.6, 15, 1, 2)
        self.assertTrue(orig, "the original key function kept")
        self.assertEqual(plain, orig[0]("roads", 31.86, -116.6, 15, 1, 2))
        # a window the painter could not plan (its data not there yet): the builds running now are not kept
        before = revisit.faults()
        course = st.current().paint
        k = max(kk for _c, kk in st.wins) + 50 if st.wins else 999
        st.plan_failed[("w", k, False)] = __import__("time").monotonic()
        self.assertIsNone(st.window(self.md, course, k, "background"))
        self.assertGreater(revisit.faults(), before, "marked: not kept")
        st.plan_failed.pop(("w", k, False), None)

    def test_roads_without_a_window_not_kept(self):
        """(1.7.35) A cell's roads read while a window of the track over it is still being planned elsewhere (a
        background read does not wait: BeamNG.Earth 1.11's generated ground reads its roads so): what is built from them
        is not kept (a revisit fault), and that roads layer is not remembered either: the next read has the track."""
        try:
            import revisit
        except ImportError:
            self.skipTest("BeamNG.Earth before 1.6.3: no revisit cache")
        from unittest import mock
        st = self.earthpatch.state()
        key = self.mapcells.cell_of(*ll(800, 0))
        md_key = __import__("mapdata")._key(key)
        with st.lock:
            st.merged.clear()
        base = st.orig_cell(self.md, key, ("roads",), "background").layers.get("roads")
        before = revisit.faults()
        with mock.patch.object(type(st), "window", lambda self, md, course, k, kind, wait=None: None):
            out = st.roads_for(self.md, md_key, base, "background")
        self.assertGreater(revisit.faults(), before, "built without the track's window: not kept")
        self.assertFalse(any(str(i).startswith(self.earthpatch.courseroads.ID_PREFIX) for i in out.ids),
                         "no track there yet")
        full = st.roads_for(self.md, md_key, base, "demand")
        self.assertTrue(any(str(i).startswith(self.earthpatch.courseroads.ID_PREFIX) for i in full.ids),
                        "the next read: the track (the first not remembered)")

    def _roads_base(self, x=800):
        import copy
        st = self.earthpatch.state()
        key = self.mapcells.cell_of(*ll(x, 0))
        md_key = __import__("mapdata")._key(key)
        with st.lock:
            st.merged.clear()
        base = st.orig_cell(self.md, key, ("roads",), "demand").layers.get("roads")
        fresh = copy.copy(base)             # (a layer decoded again: another object, the same rows)
        fresh.__dict__ = dict(base.__dict__)
        fresh.__dict__.pop("_bnge_short", None)
        for f in (base, fresh):             # (as the map data whole: the test world's is a stand-in on 1.11.4+)
            f.__dict__.pop("_bnge_fallback", None)
        return st, md_key, base, fresh

    def test_course_ground_masks_kept(self):
        """(1.7.38, the user 2026-12-24: "Next ground is still building: paused until it is ready") BeamNG.Earth 1.11.4
        leaves a block's masks off from its last material, New Zealand's bush, where no sample is bush; the course's
        sand and gravel come after it and lost their masks too: the block's message then failed (IndexError) and the
        game waited for it for ever. A block with them gets every mask; one without keeps BeamNG.Earth's own list."""
        import tempfile
        import surface
        if not hasattr(surface, "BUSH"):
            self.skipTest("BeamNG.Earth before 1.11.4: no bush layer")
        ep = self.earthpatch
        mats = ep.surface_mats(surface)
        every = surface.mask_names("hm_t")
        self.assertGreater(mats["SAND"], surface.BUSH, "the course's sand after the bush")
        idx = np.full((64, 64), surface.GRASS, np.uint8)
        idx[10:20, 30:40] = mats["SAND"]
        idx[40:44, 5:9] = mats["GRAVEL"]
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(surface.write_masks._orig(idx, d, "hm_t")), surface.BUSH,
                             "BeamNG.Earth's own leaves the sand's and gravel's masks off (why the hook is there)")
            names = surface.write_masks(idx, d, "hm_t")
            self.assertEqual(list(names), list(every), "every mask")
            self.assertGreater(len(surface.message_materials(names)), int(idx.max()), "the message names every one")
            from PIL import Image
            sand = np.asarray(Image.open(os.path.join(d, every[mats["SAND"]])))   # (rows as given: south_first off)
            self.assertTrue((sand[10:20, 30:40] == 255).all() and sand.sum() == 255 * 100, "the sand's mask its own")
            bush = np.asarray(Image.open(os.path.join(d, every[surface.BUSH])))
            self.assertFalse(bush.any(), "the bush's empty")
            idx[idx > surface.BUSH] = surface.GRASS
            self.assertEqual(len(surface.write_masks(idx, d, "hm_t")), surface.BUSH, "no sand, gravel or bush: as before")
        # A kept block holds its layer indices, its masks written again at each read (BeamNG.Earth's blockcache, through
        # surface.write_masks, so with this hook): no ground cache to drop for them (1.7.38 dropped it, and with it
        # every place's road plans: blocks graded minutes late, the user 2026-12-24)
        import inspect, blockcache
        self.assertIn("surfacemod.write_masks(", inspect.getsource(blockcache.Build._write),
                      "masks made at each read")
        self.assertEqual(__import__("gpsd.terrain", fromlist=["x"]).GROUND_CACHE, "1", "the places built before kept")

    def test_course_specs_kept_as_beamng_earths(self):
        """(1.7.37, the user 2026-12-24: "terrain not loading in") BeamNG.Earth keeps road specs on disk through its
        native code (roads._specs_json: the road facts, the measured widths' specs, the plan cache's open ends), which
        takes its own roads.Spec only: the course's track's specs (CourseSpec) raised TypeError there and failed every
        graded block, far tile and road tile with the track. They are kept as plain specs, and marked again when read."""
        import roads
        ep = self.earthpatch
        if not hasattr(roads, "_specs_json"):
            self.skipTest("BeamNG.Earth without kept road specs")
        st, md_key, base, _ = self._roads_base()
        out = st.roads_for(self.md, md_key, base, "demand")
        specs = roads.road_specs(out)
        cls = ep.course_spec_class(roads)
        marked = [i for i, s in enumerate(specs) if type(s) is cls]
        self.assertTrue(marked, "the track's specs marked")
        with self.assertRaises(TypeError, msg="BeamNG.Earth's own takes no CourseSpec (why the hook is there)"):
            roads._specs_json._orig([specs[marked[0]]])
        stored = roads._specs_json(specs)               # (hooked: no TypeError)
        self.assertEqual(len(stored), len(specs))
        back = roads._specs_load(stored)
        self.assertTrue(all(type(s) is roads.Spec for s in back if s is not None), "read back: BeamNG.Earth's own")
        self.assertEqual([tuple(s) for s in back if s is not None], [tuple(s) for s in specs if s is not None],
                         "the same fields")
        self.assertEqual(type(roads._spec_json(specs[marked[0]])), dict, "one spec too (the plan cache's ends)")

    def test_roads_with_the_track_say_what_theirs_say(self):
        """(1.7.36) The roads layer with the track says what BeamNG.Earth's says of being whole: its stand-in mark
        (_bnge_fallback: no grade separation, bridge alignment or plan kept on it) and its short mark, one holder for
        both (BeamNG.Earth 1.11.4 marks the layer it was handed and looks at the one it keeps): a mark on the layer with
        the track is seen on BeamNG.Earth's, which it then decodes again."""
        st, md_key, base, _ = self._roads_base()
        base.__dict__.pop("_bnge_short", None)
        out = st.roads_for(self.md, md_key, base, "demand")
        self.assertIsNot(out, base, "the track is there")
        self.assertIs(out.__dict__["_bnge_short"], base.__dict__["_bnge_short"], "one short holder")
        __import__("roads")._mark(out.__dict__) if hasattr(__import__("roads"), "_mark") else \
            out.__dict__["_bnge_short"].__setitem__(0, 1.0)
        self.assertIsNotNone(base.__dict__["_bnge_short"][0], "marked on the layer with the track: seen on theirs")
        base.__dict__["_bnge_short"][0] = None
        with st.lock:
            st.merged.clear()
        base.__dict__["_bnge_fallback"] = 123.0
        try:
            out = st.roads_for(self.md, md_key, base, "demand")
            self.assertEqual(out.__dict__.get("_bnge_fallback"), 123.0, "a stand-in's: one too")
            again = st.roads_for(self.md, md_key, base, "demand")
            self.assertIsNot(again, out, "a stand-in's not remembered (decoded again when the data comes)")
        finally:
            base.__dict__.pop("_bnge_fallback", None)

    def test_roads_with_the_track_remembered_for_that_layer_only(self):
        """(1.7.36) The roads layer with the track is remembered with the decoded layer it was made from and served
        again only for that very layer: BeamNG.Earth 1.11.4 decodes a cell's roads again when the map data comes in
        after a stand-in, when it was made short of something and when its joined tags move on."""
        st, md_key, base, fresh = self._roads_base()
        out = st.roads_for(self.md, md_key, base, "demand")
        self.assertIs(st.roads_for(self.md, md_key, base, "demand"), out, "the same layer: remembered")
        out2 = st.roads_for(self.md, md_key, fresh, "demand")
        self.assertIsNot(out2, out, "decoded again: made again from it")
        self.assertTrue(any(str(i).startswith(self.earthpatch.courseroads.ID_PREFIX) for i in out2.ids))
        self.assertIs(out2.__dict__["_bnge_short"], fresh.__dict__["_bnge_short"], "with that layer's marks")
        fresh._road_revision = getattr(fresh, "_road_revision", 0) + 1      # (lane tags joined in place later)
        self.assertIsNot(st.roads_for(self.md, md_key, fresh, "demand"), out2, "its rows joined again: made again")

    def test_buildings_off_the_course_say_what_theirs_say(self):
        """(1.7.36) The buildings layer without the course's buildings: the stand-in and short marks of the layer it
        was made from (one short holder), and remembered for that very layer only."""
        import copy
        st = self.earthpatch.state()
        key = self.mapcells.cell_of(*ll(800, 0))
        f = st.orig_cell(self.md, key, ("buildings",), "demand").layers["buildings"]
        md_key = __import__("mapdata")._key(key)
        with st.lock:
            st.bld.clear()
        f.__dict__.pop("_bnge_short", None)
        out = self.earthpatch._buildings_for(st, self.md, md_key, f, "buildings")
        self.assertIsNot(out, f, "a building on the course left out")
        self.assertIs(out.__dict__["_bnge_short"], f.__dict__["_bnge_short"], "one short holder")
        self.assertIs(self.earthpatch._buildings_for(st, self.md, md_key, f, "buildings"), out, "remembered")
        g = copy.copy(f)
        g.__dict__ = {k: v for k, v in f.__dict__.items() if k != "_bnge_short"}
        g.__dict__["_bnge_fallback"] = 5.0
        out2 = self.earthpatch._buildings_for(st, self.md, md_key, g, "buildings")
        self.assertIsNot(out2, out, "another decoded layer: made again")
        self.assertEqual(out2.__dict__.get("_bnge_fallback"), 5.0, "a stand-in's: one too")
        self.assertIsNot(self.earthpatch._buildings_for(st, self.md, md_key, g, "buildings"), out2,
                         "a stand-in's not remembered")

    def test_block_cache_kept_per_ground(self):
        """BeamNG.Earth 1.10's graded block cache (blockcache.py: graded terrain blocks kept on disk by their settings):
        the GPS ground is in the settings, so a block graded with one course never comes back under another or none;
        with nothing painted, BeamNG.Earth's own settings."""
        try:
            import blockcache
        except ImportError:
            self.skipTest("BeamNG.Earth before 1.10: no block cache")
        from unittest import mock
        ep, pf = self.earthpatch, self.paintfile
        st = ep.state()
        self.assertTrue(getattr(blockcache.settings, "_earthgps", False), "the hook is in")
        args = (True, None, None, None, None, None, None)
        a = blockcache.settings(*args)
        plain = blockcache.settings._orig(*args)
        self.assertNotEqual(a, plain, "a course: not BeamNG.Earth's own block key")
        self.assertEqual(len(a), len(plain))
        self.assertIn(ep.share_tag(st), repr(a[0]), "the ground in the grading setting")
        self.assertNotEqual(blockcache.ground_rules(*args), plain[:9], "the ground rules (road tiles, trees) too")
        self.assertEqual(blockcache.ground_rules(*args), a[:9], "and the place's latest note (settings[:9])")
        obj = pf.read_json(pf.course_path())
        try:
            pf.write_json(pf.course_path(), dict(obj, rough="extra" if obj.get("rough") != "extra" else "mild"))
            t = __import__("time").time_ns()
            os.utime(pf.course_path(), ns=(t, t))
            st.checked = -1e9
            self.assertNotEqual(blockcache.settings(*args), a, "another ground: another key")
        finally:
            pf.write_json(pf.course_path(), obj)
            os.utime(pf.course_path(), ns=(__import__("time").time_ns() + 10 ** 9,) * 2)
            st.checked = -1e9
            st.current()
        self.assertEqual(blockcache.settings(*args), a, "the same ground again: the same key")
        with mock.patch.object(ep, "share_tag", lambda s: "-"):
            self.assertEqual(blockcache.settings(*args), plain, "nothing painted: BeamNG.Earth's own")

    def test_no_shared_decision_plans_under_a_course(self):
        """BeamNG.Earth 1.10's shared decision archives (road plans built on the project's machine, without the
        track): none read while a course is painted; with nothing painted, as BeamNG.Earth reads them."""
        try:
            import decisions
        except ImportError:
            self.skipTest("BeamNG.Earth before 1.10: no decision archives")
        from unittest import mock
        ep = self.earthpatch
        for name, none in (("plans", None), ("has_plans", False)):
            f = getattr(decisions, name)
            self.assertTrue(getattr(f, "_earthgps", False), name)
            calls = []
            spy = lambda *a, **kw: calls.append(a) or "got"      # (in place of the archive: the hook's _orig)
            self.assertEqual(f("cache", "sig", (14, 1, 2), {}, _orig=spy), none, name + ": none under a course")
            self.assertEqual(calls, [], name + ": the archive not asked")
            with mock.patch.object(ep, "share_tag", lambda s: "-"):
                self.assertEqual(f("cache", "sig", (14, 1, 2), {}, _orig=spy), "got", name + ": BeamNG.Earth's own")
            self.assertTrue(callable(f._orig))

    def test_compute_sharing_only_between_the_same_ground(self):
        """BeamNG.Earth 1.6's compute sharing: a far tile is asked of / served to another server only when both build
        the same GPS ground (course, settings, painter code); replies of another ground or of a server without the
        painter are refused (the tile is built here)."""
        try:
            import peerwork as pw
        except ImportError:
            self.skipTest("BeamNG.Earth before 1.6: no compute sharing")
        import farfield
        ep = self.earthpatch
        st = ep.state()
        mine = ep.share_tag(st)
        self.assertNotEqual(mine, "-", "a course is painted")
        args = (1, LAT0, LON0, farfield.Tile(0, 0, 0), 12, None, None, False, farfield.Layout(32, (getattr(farfield, "BLOCK_SIZES", None) or (512,))[0], True, None))
        h = pw.job_header("far_geometry", args, {"roads": True, "grading": True})
        self.assertEqual(h["settings"]["egps"], mine, "the job says which ground")
        pw.check_job(h)                                         # the same ground: served
        other = dict(h, settings=dict(h["settings"], egps="0123456789ab"))
        with self.assertRaises(ValueError):
            pw.check_job(other)
        vanilla = dict(h, settings={k: v for k, v in h["settings"].items() if k != "egps"})
        with self.assertRaises(ValueError):
            pw.check_job(vanilla)                               # (a server without the painter asking)
        self.assertNotEqual(pw.job_key(h), pw.job_key(other), "kept apart in the reply cache")

        # replies, as they come off the network
        base = {"ok": True, "built": {}}
        ep._check_reply(st, dict(base, egps=mine))
        for bad in (dict(base, egps="0123456789ab"), dict(base)):
            with self.assertRaises(RuntimeError):
                ep._check_reply(st, bad)            # another ground, or a server without the painter
        ep._check_reply(st, {"ok": False, "miss": True})        # (not a tile: nothing to check)
        saved = pw.built_msg
        try:
            pw.built_msg = lambda built: ({}, [])
            head, _ = pw.reply_of("far_geometry", None)
        finally:
            pw.built_msg = saved
        self.assertEqual(head["egps"], mine, "our replies say which ground")

    def test_prefetch_plans_the_track_around_the_car(self):
        """The prefetch process's pass: the windows around the car's pose, nearest to where it is going first, planned
        and written for every process (so a cell's road data does not wait for them)."""
        ep = self.earthpatch
        st = ep.state()
        plan = st.current()
        course = plan.paint
        la, lo = ll(4000, 0)
        order = ep.prefetch_order(course, {"lat": la, "lon": lo, "speed": 40.0, "heading": 90.0})
        self.assertTrue(order, "windows near the car")
        mid = [(course.boxes[k][0] + course.boxes[k][2]) / 2 for k in order[:2]]
        self.assertTrue(all(m >= ll(4000, 0)[1] - 0.003 for m in mid), "ahead (east) first")
        with st.lock:
            for k in order:
                st.wins.pop((course.cid, k), None)
        for k in order:
            p = os.path.join(self.paintfile.windows_dir(course.cid), f"w{k:06d}.json")
            if os.path.exists(p):
                os.unlink(p)
        self.paintfile.write_json(self.paintfile.pose_path(), {"lat": la, "lon": lo, "speed": 40.0, "heading": 90.0,
                                                               "t": __import__("time").time()})
        made = ep.prefetch_once(st, self.md, limit=3)
        self.assertEqual(made, order[:3])
        for k in made:
            self.assertTrue(os.path.exists(os.path.join(self.paintfile.windows_dir(course.cid), f"w{k:06d}.json")),
                            "written for the other processes")
            self.assertTrue(os.path.exists(os.path.join(self.paintfile.windows_dir(course.cid), f"r{k:06d}.json")),
                            "and the track's relief there")
        self.paintfile.write_json(self.paintfile.pose_path(), {"lat": la, "lon": lo, "t": 0})
        self.assertEqual(ep.prefetch_once(st, self.md), [], "an old pose: nothing")

    def _fresh_window(self, st, course, k):
        with st.lock:
            st.wins.pop((course.cid, k), None)
            st.rwins.pop((course.cid, k), None)
            for key in [key for key in st.plan_failed if key[1] == k]:
                st.plan_failed.pop(key, None)
        for what in ("w", "r"):
            p = os.path.join(self.paintfile.windows_dir(course.cid), f"{what}{k:06d}.json")
            for q in (p, p + ".lock"):
                if os.path.exists(q):
                    os.unlink(q)
        return os.path.join(self.paintfile.windows_dir(course.cid), f"w{k:06d}.json")

    def test_windows_remembered_per_course(self):
        """(1.7.36) A window remembered for one course is never served for another's window of the same number: a build
        of the course before, still running when the course changed, kept its window after the change cleared them
        (the window memo was keyed by number only; seen in a test as another course's track pieces)."""
        from gpsd import courseroads as cr_
        st = self.earthpatch.state()
        live = st.current().paint
        other = cr_.Course(list(zip(live.lat, live.lon)), live.scale * 1.002, "Other test", live.tv)
        self.assertNotEqual(other.cid, live.cid)
        k = 2
        with st.lock:
            st.wins[(other.cid, k)] = [{"id": "~egps-other", "ll": []}]
            st.rwins[(other.cid, k)] = {"algo": "other"}
        try:
            got = st.window(self.md, live, k, "demand")
            self.assertTrue(got and all(not str(p.get("id")).startswith("~egps-other") for p in got),
                            "the live course's own window")
            self.assertNotEqual(st.relief_window(self.md, live, k, "peek"), {"algo": "other"}, "and relief window")
        finally:
            with st.lock:
                st.wins.pop((other.cid, k), None)
                st.rwins.pop((other.cid, k), None)

    def test_a_build_waits_for_the_window_it_needs(self):
        """(1.7.10, the user 2026-11-10: steps and walls where ground built without the course's track met ground built
        with it) A build's read of a window another process is planning waits for that one's file; one whose data is
        not there yet is planned again until it is; a background read never waits; only past DEMAND_WAIT_S is the
        ground built without it."""
        import threading
        import time
        from unittest import mock
        from gpsd import courseroads as cr_
        ep = self.earthpatch
        st = ep.state()
        live = st.current().paint
        # (a course of its own, the same line a hair wider: no other read of the test world plans its windows meanwhile)
        course = cr_.Course(list(zip(live.lat, live.lon)), live.scale * 1.001, "Race test", live.tv)
        k = 3
        try:                                # (no car on the course: no prefetcher plans these windows meanwhile)
            os.unlink(self.paintfile.pose_path())
        except OSError:
            pass
        path = self._fresh_window(st, course, k)
        want = st.window(self.md, course, k, "demand")
        self.assertTrue(want, "planned")
        # another process plans it (its lock beside the file): a build waits for its file, a background read does not
        path = self._fresh_window(st, course, k)
        with open(path + ".lock", "w") as f:
            f.write("12345")
        self.assertIsNone(st.window(self.md, course, k, "background"), "a background read leaves it to that process")
        self.assertNotIn(("w", k, False), st.plan_failed, "and that is no failure")

        def other():
            time.sleep(0.6)
            self.paintfile.write_json_first(path, {"algo": cr_.ALGO, "pieces": want})
            os.unlink(path + ".lock")
        t = threading.Thread(target=other)
        t.start()
        t0 = time.monotonic()
        got = st.window(self.md, course, k, "demand")
        t.join()
        self.assertGreaterEqual(time.monotonic() - t0, 0.5, "waited for the other process")
        self.assertEqual(got, want, "and took its plan")
        # its data not there yet the first time: planned again, not built without it
        path = self._fresh_window(st, course, k)
        real = cr_.window_pieces
        calls = []

        def flaky(*a, **kw):
            if not a or a[0] is not course:     # (another course's window planned meanwhile: as it is)
                return real(*a, **kw)
            calls.append(1)
            if len(calls) == 1:
                raise ValueError("cell not downloaded yet")
            return real(*a, **kw)
        with mock.patch.object(cr_, "window_pieces", flaky):
            got = st.window(self.md, course, k, "demand")
        self.assertEqual(got, want, "planned on the second try")
        self.assertEqual(len(calls), 2)
        # a background read's failure never keeps a build from planning it
        path = self._fresh_window(st, course, k)
        with mock.patch.object(cr_, "window_pieces", mock.Mock(side_effect=ValueError("deferred"))):
            self.assertIsNone(st.window(self.md, course, k, "background"))
        self.assertEqual(st.window(self.md, course, k, "demand"), want, "a build plans it all the same")
        # never to be had: past DEMAND_WAIT_S built without it (logged), and the next builds do not wait again
        path = self._fresh_window(st, course, k)
        bare = st.stats.get("bare_reads", 0)
        with mock.patch.object(ep, "DEMAND_WAIT_S", 1.2), \
                mock.patch.object(cr_, "window_pieces", mock.Mock(side_effect=ValueError("offline"))), \
                self.assertLogs("earthd.offroad", "WARNING") as cm:
            t0 = time.monotonic()
            self.assertIsNone(st.window(self.md, course, k, "demand"))
            self.assertLess(time.monotonic() - t0, 5.0)
            t0 = time.monotonic()
            self.assertIsNone(st.window(self.md, course, k, "demand"))
            self.assertLess(time.monotonic() - t0, 0.2, "given up: not waited for again at once")
        self.assertIn("built without it", cm.output[0])
        self.assertEqual(st.stats.get("bare_reads", 0), bare + 1)
        self.assertFalse(os.path.exists(path + ".lock"), "no lock left behind")
        # a planner gone (its lock old): taken over
        path = self._fresh_window(st, course, k)
        with open(path + ".lock", "w") as f:
            f.write("999999")
        old = time.time() - ep.PLAN_LOCK_STALE_S - 5
        os.utime(path + ".lock", (old, old))
        self.assertEqual(st.window(self.md, course, k, "demand"), want)
        self._fresh_window(st, course, k)
        st.window(self.md, course, k, "demand")

    def test_no_relief_on_paved_roads(self):
        """(terrain 12) The track's relief never on BeamNG.Earth's paved roads: the residential road across the course
        at x 4200 (7 m wide) keeps its own heights where the track's bumps reach it."""
        ep = self.earthpatch
        st = ep.state()
        course = st.current().paint
        if course.tv < 12:
            self.skipTest("an older terrain version")
        errs = st.stats["errors"]
        xs = np.arange(4150.0, 4251.0, 0.5)
        ys = np.arange(-25.0, 25.1, 0.5)
        gx, gy = np.meshgrid(xs, ys)
        la, lo = ll(gx.ravel(), gy.ravel())
        dz = st.relief_at(self.md, la, lo)
        self.assertEqual(st.stats["errors"], errs, "no error")
        if dz is None:
            self.skipTest("no relief here")
        on = np.abs(gx.ravel() - 4200.0) <= 3.0
        self.assertTrue(np.all(dz[on] == 0.0), "none on the asphalt")

    def test_prefetch_follows_the_course(self):
        """The windows planned ahead: along the course from the car's place on it (round its bends), the nearest
        ahead urgent, then behind it, then the other passes near; a car going the other way on an out-and-back is
        placed on its own pass."""
        ep = self.earthpatch
        from gpsd import courseroads as cr_
        # out 3 km east along y = 0, back west along y = 40
        pts = [ll(x, 0.0) for x in range(0, 3001, 50)] + [ll(x, 40.0) for x in range(3000, -1, -50)]
        c = cr_.Course(pts, 1.0, "Out and back", 11)
        la, lo = ll(500, 0.0)
        plan = ep.prefetch_plan(c, {"lat": la, "lon": lo, "speed": 30.0, "heading": 90.0})
        ks = [k for k, _ in plan]
        self.assertEqual(ks[:3], [0, 1, 2], "ahead along the course first")
        self.assertTrue(dict(plan)[0] and dict(plan)[1], "the nearest ahead urgent")
        self.assertIn(5, ks, "the other pass near the car too")
        # the same place, heading west: on the way back (km 5.5)
        i = ep.course_position(c, {"lat": la, "lon": lo, "speed": 30.0, "heading": 270.0})
        self.assertGreater(i * cr_.STEP_M, 3000, f"on its own pass: {i}")
        self.assertEqual(ep.prefetch_plan(c, {"lat": la + 1.0, "lon": lo, "speed": 0}), [], "far off: nothing")

    def set_rough(self, rough):
        pts = [list(ll(x, 0.0)) for x in range(0, 6001, 50)]
        obj = self.paintfile.write_course(pts, "Test 1000", 1.0, True, "test:1")
        obj["rough"] = rough
        self.paintfile.write_json(self.paintfile.course_path(), obj)
        t = __import__("time").time_ns()
        os.utime(self.paintfile.course_path(), ns=(t, t))
        self.earthpatch.state().checked = -1e9

    def test_shaping_in_the_graded_ground(self):
        """(terrain 13) The dips under bridges and the ramps off paved roads (shaping.py) run in BeamNG.Earth's grading
        without an error: under the motorway over the canyon (its deck high over the course: no dip needed) and at
        the paved roads the course meets."""
        import grading
        st = self.earthpatch.state()
        if st.current().paint.tv < 13:
            self.skipTest("an older terrain version")
        frame = self.geodesy.EnuFrame(*ll(5000, 0), 0.0)
        errs = st.stats["errors"]
        for x0, x1 in ((5300.0, 5700.0), (3100.0, 3500.0), (4150.0, 4250.0)):
            xs = np.arange(x0, x1, 2.0)
            la, lo = ll(xs, np.zeros_like(xs))
            g = grading.Grader(frame, self.md, lambda a, b: ground(a, b))
            z = g.apply(la, lo, ground(la, lo))
            self.assertTrue(np.all(np.isfinite(z)))
        self.assertEqual(st.stats["errors"], errs, "no error")

    def test_track_relief_in_the_graded_ground(self):
        """The track's relief (relief.py) in BeamNG.Earth's graded heights (everything takes them: the physics block,
        the road mesh, the ground tiles): on the dirt, not on the paved road across, the same at any lift."""
        import grading
        frame = self.geodesy.EnuFrame(*ll(3000, 0), 0.0)
        st = self.earthpatch.state()

        def graded(xs, ys, **kw):
            la, lo = ll(np.asarray(xs, float), np.asarray(ys, float))
            g = grading.Grader(frame, self.md, lambda a, b: ground(a, b))
            return g.apply(la, lo, ground(la, lo), **kw)
        xs = np.arange(600.0, 1400.0, 2.0)
        road = np.arange(2300.0, 2700.0, 2.0)
        cross = np.arange(4196.0, 4205.0, 1.0)
        rough = [graded(v, np.zeros_like(v)) for v in (xs, road, cross)]
        lifted = graded(xs, np.zeros_like(xs), lift=grading.ROAD_LIFT)
        tunnel = graded(xs, np.zeros_like(xs), roads_only=True)
        self.set_rough("off")
        try:
            flat = [graded(v, np.zeros_like(v)) for v in (xs, road, cross)]
            flat_lifted = graded(xs, np.zeros_like(xs), lift=grading.ROAD_LIFT)
        finally:
            self.set_rough("on")
        dz = rough[0] - flat[0]
        self.assertGreater(np.ptp(dz), 0.3, "rough along the desert track")
        la, lo = ll(xs, np.zeros_like(xs))
        self.assertTrue(np.allclose(dz, st.relief_at(self.md, la, lo)), "the relief, added to the graded ground")
        self.assertTrue(np.allclose(lifted - flat_lifted, dz), "the same under the road mesh's lift")
        self.assertTrue(np.allclose(tunnel, flat[0]), "a tunnel's ends: none")
        self.assertGreater(np.ptp(rough[1] - flat[1]), 0.2, "along the mapped dirt road too")
        # (terrain 17: the ramps off the road there feed the track's own profile, which BeamNG.Earth blends into the
        # road's at the junction: a centimetre or two, whichever look built the plan first)
        tol = 0.03 if st.current().paint.tv >= 17 else 1e-8
        self.assertTrue(np.allclose(rough[2], flat[2], atol=tol), "none where it crosses the paved road")
        self.set_rough("auto")
        try:
            auto = graded(xs, np.zeros_like(xs))
            self.assertTrue(np.allclose(auto - flat[0], st.relief_at(self.md, la, lo)), "auto: added the same way")
            self.assertFalse(np.allclose(auto, rough[0]), "and its own")
            self.assertGreater(np.ptp(auto - flat[0]), 0.2)
        finally:
            self.set_rough("on")

    def test_dirt_crossing_carries_the_track(self):
        """(terrain 22) A dirt road across the course (x 3800): the track's height at its edge carried into it and
        eased out along it (relief.dirt_carry), not a step 4 m past the edge; none further out; the same off it."""
        st = self.earthpatch.state()
        if st.current().paint.tv < 22:
            self.skipTest("terrain before 22")
        errs = st.stats["errors"]
        ys = np.arange(-60.0, 61.0, 0.5)
        la, lo = ll(np.full_like(ys, 3800.0), ys)
        on = np.asarray(st.relief_at(self.md, la, lo), float)
        la2, lo2 = ll(np.full_like(ys, 3830.0), ys)
        off = np.asarray(st.relief_at(self.md, la2, lo2), float)
        if os.environ.get("EGPS_PROBE"):
            for y, a, b in zip(ys, on, off):
                print(f"{y:6.1f} {a:8.4f} {b:8.4f}")
        far = np.abs(ys) > 45
        self.assertTrue(np.all(on[far] == 0) and np.all(off[far] == 0), "none far out")
        reach_on = np.abs(ys[on != 0]).max()
        reach_off = np.abs(ys[off != 0]).max()
        self.assertGreater(reach_on, reach_off + 3, "carried along the dirt road, beyond the track's own edge")
        for side in (ys >= 5.0, ys <= -5.0):
            r = np.abs(on[side])
            r = r if side[-1] else r[::-1]
            self.assertTrue(np.all(np.diff(r) <= 1e-9), "eased out along it: no step, no lip")
        self.assertEqual(st.stats["errors"], errs, "no error")

    def test_earths_dirt_road_wear_kept_on(self):
        """BeamNG.Earth 1.10 ships its dirt road wear off (BNE_DIRT_BUMP 0, BNE_DIRT_BANK 0); the painter keeps 1.9.1's
        (the user, 2026-11-17: the other dirt roads worn as on Default), in the build switches its caches key on, and
        a player's own setting wins."""
        import grading
        ep = self.earthpatch
        self.assertEqual(os.environ.get("BNE_DIRT_BUMP"), "1.0")
        self.assertEqual(os.environ.get("BNE_DIRT_BANK"), "0.015")
        self.assertEqual((grading.DIRT_ROUGH, grading.DIRT_BANK_M), (1.0, 0.015))
        from unittest import mock
        with mock.patch.dict(os.environ, {"BNE_DIRT_BUMP": "0.5"}):
            self.addCleanup(setattr, grading, "DIRT_ROUGH", grading.DIRT_ROUGH)
            ep.keep_dirt_wear()
            self.assertEqual(grading.DIRT_ROUGH, 0.5, "the player's own")
        ep.keep_dirt_wear()
        self.assertEqual(grading.DIRT_ROUGH, 1.0)

    def test_track_not_worn_by_earths_dirt_roads(self):
        """BeamNG.Earth 1.8.2 wears its dirt roads (potholes, patches, pits, a lean; a track's the worst), as the course's
        terrain setting has it (earthpatch.dirt_wear): Baja, Mild, Rough, Extra: the course's track its own ground (the
        same as on 1.8.1), the other dirt roads worn but rarely leaning; Flat: no wear anywhere (as before 1.8.2);
        Default: BeamNG.Earth's own, the track worn as a track."""
        import grading
        import roads as roadsmod
        if not hasattr(grading, "dirt_bumps"):
            self.skipTest("BeamNG.Earth before 1.8.2: no dirt road wear")
        # (BeamNG.Earth 1.10 ships its wear off; the painter turns it back on: earthpatch.keep_dirt_wear)
        self.assertEqual((grading.DIRT_ROUGH, grading.DIRT_BANK_M), (1.0, 0.015))
        # (the wear alone: from terrain 17 the bridges over the dirt road the course follows, x 2200 - 2700, are kept
        # and dug under, metres deep; shaping.py's own tests have those)
        st = self.earthpatch.state()
        keep_shape = st.shape_at
        st.shape_at = lambda *a, **k: None
        self.addCleanup(setattr, st, "shape_at", keep_shape)
        f = self.roads(*ll(1000, 0))
        rows = self.earthpatch.course_rows(f)
        self.assertTrue(rows, "the track's rows")
        specs = roadsmod.road_specs(f, None, None)
        cls = self.earthpatch.course_spec_class(roadsmod)
        own = [specs[i] for i in rows if specs[i] is not None]
        self.assertTrue(own and all(isinstance(s, cls) for s in own), "the track's specs marked")
        fol = set(self.earthpatch.followed_rows(self.earthpatch.state(), roadsmod, f, specs))
        self.assertEqual({i for i, s in enumerate(specs) if isinstance(s, cls)}, set(rows) | fol, "no other road's")
        f2 = self.roads(*ll(2500, 0))
        specs2 = roadsmod.road_specs(f2, None, None)
        ids = [str(v) for v in f2.ids]
        fol2 = {i for i, s in enumerate(specs2) if isinstance(s, cls)} - set(self.earthpatch.course_rows(f2))
        self.assertTrue(any(ids[i].endswith("0aa1") for i in fol2), ("the dirt road the course runs along: the "
                                                                      "course's", ids))
        self.assertFalse(any(ids[i].endswith(("0aa2", "0bb2", "0dd4", "0ff6")) for i in fol2), "not one beside or across")
        again = roadsmod.road_specs(f, None, None)
        self.assertTrue(all(isinstance(again[i], cls) for i in rows if again[i] is not None), "marked every time")
        self.assertEqual(again, specs)
        self.assertIsInstance(own[0]._replace(width=9.0), cls, "kept through _replace")
        import pickle
        self.assertIsInstance(pickle.loads(pickle.dumps(own[0])), cls, "and to another process")
        plain = roadsmod.Spec(*own[0])
        ep = self.earthpatch
        line = np.stack([np.arange(0.0, 300.0, 1.0), np.zeros(300)], axis=1)
        kept = next(np.stack([np.arange(0.0, 300.0, 1.0) + x0, np.zeros(300)], axis=1) for x0 in range(0, 100000, 7)
                    if ep.lean_kept([[x0, 0.0]]))
        dropped = next(np.stack([np.arange(0.0, 300.0, 1.0) + x0, np.zeros(300)], axis=1) for x0 in range(0, 100000, 7)
                       if not ep.lean_kept([[x0, 0.0]]))
        frame = self.geodesy.EnuFrame(*ll(1500, 0), 0.0)

        def graded(xs):
            la, lo = ll(xs, np.zeros_like(xs))
            return grading.Grader(frame, self.md, lambda a, b: ground(a, b)).apply(la, lo, ground(la, lo))
        xs, rs = np.arange(600.0, 1400.0, 1.0), np.arange(2300.0, 2680.0, 1.0)     # (a crossing at 2700)
        os_ = np.arange(2100.0, 2500.0, 1.0)                                        # (the dirt road 300 m off)

        def graded_off(xs_):
            la_, lo_ = ll(xs_, np.full_like(xs_, 300.0))
            return grading.Grader(frame, self.md, lambda a, b: ground(a, b)).apply(la_, lo_, ground(la_, lo_))
        seen = {}
        try:
            for mode in ("on", "auto", "off", "default"):
                self.set_rough(mode)
                c = self.earthpatch.state().current().paint
                self.assertEqual(c.rough, mode)
                seen[mode] = (graded(xs), graded(rs), graded_off(os_))
                if mode in ("on", "auto"):          # Rough, Baja: the track the painter's own; the roads keep their
                    self.assertIsNone(grading.dirt_bumps(line, own[0], 300), mode)        # potholes, rarely a lean
                    self.assertIsNone(grading.bank(line, own[0]), mode)
                    self.assertEqual(grading.profile_sigma(own[0]), grading.DIRT_SIGMA_M)
                    self.assertIsNotNone(grading.dirt_bumps(line, plain, 300), "a mapped track: worn")
                    self.assertIsNotNone(grading.bank(kept, plain), "the odd one leans")
                    self.assertIsNone(grading.bank(dropped, plain), "most do not")
                    self.assertEqual(grading.profile_sigma(plain), grading.DIRT_SIGMA_MINOR_M)
                elif mode == "off":                 # Flat: no wear anywhere, as before 1.8.2
                    for sp in (own[0], plain):
                        self.assertIsNone(grading.dirt_bumps(line, sp, 300))
                        self.assertIsNone(grading.bank(kept, sp))
                        self.assertEqual(grading.profile_sigma(sp), grading.DIRT_SIGMA_M)
                else:                               # Default: BeamNG.Earth's own, the track a worn track too
                    for sp in (own[0], plain):
                        self.assertIsNotNone(grading.dirt_bumps(line, sp, 300))
                        self.assertIsNotNone(grading.bank(dropped, sp))
                        self.assertEqual(grading.profile_sigma(sp), grading.DIRT_SIGMA_MINOR_M)
        finally:
            self.set_rough("on")
        la, lo = ll(xs, np.zeros_like(xs))
        self.assertLess(float(np.abs(seen["off"][0]).max()), 0.05, "Flat: the track flat")
        self.assertLess(float(np.ptp(seen["off"][1])), 0.05, "Flat: the dirt road the course follows")
        self.assertLess(float(np.ptp(seen["off"][2])), 0.05, "Flat: BeamNG.Earth's other dirt roads too")
        # (BeamNG.Earth 1.9 bounds its wear: about 0.1 m here, 1.8.2's up to 1 m)
        self.assertGreater(float(np.ptp(seen["default"][0])), 0.05, "Default: the track worn as a track")
        self.assertGreater(float(np.ptp(seen["default"][1])), 0.05, "Default: the dirt road it follows worn")
        self.assertGreater(float(np.ptp(seen["on"][2])), 0.05, "Rough: a dirt road off the course keeps its potholes")
        self.set_rough("on")
        relief = self.earthpatch.state().relief_at(self.md, la, lo)
        self.assertLess(float(np.abs(seen["on"][0] - relief).max()), 0.05, "Rough: the track its relief alone")
        la2, lo2 = ll(rs, np.zeros_like(rs))
        relief2 = self.earthpatch.state().relief_at(self.md, la2, lo2)
        self.assertLess(float(np.ptp(seen["on"][1] - relief2)), 0.02,
                        "Rough: the dirt road the course follows its relief alone, none of BeamNG.Earth's wear")
        self.set_rough("auto")
        relief2 = self.earthpatch.state().relief_at(self.md, la2, lo2)
        self.set_rough("on")
        self.assertLess(float(np.ptp(seen["auto"][1] - relief2)), 0.02, "Baja: the same")
        # one plan store all along (BeamNG.Earth 1.8's: one a process): another setting plans the roads again
        la, lo = ll(rs, np.zeros_like(rs))
        g = grading.Grader(frame, self.md, lambda a, b: ground(a, b))
        try:
            self.set_rough("off")
            flat = g.apply(la, lo, ground(la, lo))
            self.set_rough("default")
            self.earthpatch.state().current()
            worn = g.apply(la, lo, ground(la, lo))
        finally:
            self.set_rough("on")
        self.assertLess(float(np.ptp(flat)), 0.05)
        self.assertGreater(float(np.ptp(worn)), 0.05, "the same grader: the roads planned again for Default")

    def test_cut_bank_beside_the_track(self):
        """On a steep hillside BeamNG.Earth's grading cuts the dirt track in with a wall's step (a strip at the road's
        level, the ground straight up behind it) and no wall stands there on a dirt road: the course's own track gets a
        sloping cut bank instead (banks.py); the downhill side, the track itself and the ground past the bank stay."""
        import grading
        from gpsd import banks
        frame = self.geodesy.EnuFrame(*ll(1000, 0), 0.0)

        def steep(la, lo):
            _x, y = xy(np.asarray(la, float), np.asarray(lo, float))
            return 1.0 * np.maximum(y, 0.0)                 # 1:1 up to the north, a 3+ m cut at the core's edge

        def graded(ys):
            la, lo = ll(np.full_like(ys, 1000.3), ys)
            g = grading.Grader(frame, self.md, steep)
            return g.apply(la, lo, steep(la, lo))
        ys = np.arange(-12.0, 26.0, 0.25)
        self.set_rough("off")
        old = banks.FROM_TV
        try:
            with_banks = graded(ys)
            banks.FROM_TV = 99                              # (a course of the first terrain version: the step)
            step = graded(ys)
        finally:
            banks.FROM_TV = old
            self.set_rough("on")
        rise = np.diff(step) / 0.25
        self.assertGreater(rise.max(), 2.0, f"BeamNG.Earth's step (the test needs it): {rise.max():.2f}")
        bank = np.diff(with_banks) / 0.25
        self.assertLess(bank.max(), 1.6, "a sloping bank")
        self.assertTrue(np.all(with_banks <= steep(*ll(np.full_like(ys, 1000.3), ys)) + 0.05), "a cut, never a fill")
        same = (ys < 2.0) | (ys > 22.0)
        self.assertTrue(np.allclose(with_banks[same], step[same]), "the track, the downhill side, past the bank")
        self.assertGreater(self.earthpatch.state().stats["bank_points"], 0)

    def test_course_ground_in_the_blocks_surfaces(self):
        """BeamNG.Earth's block surfaces (surface.paint_lots, the last land paint of a block) get the course's ground
        (surfaces.py): the dry wash across the course at x 600 is a creek bed (the land cover there is unknown: not
        dry country: gravel), the sand and gravel layers are BeamNG.Earth's materials too, its own indices kept."""
        import surface as surfacemod
        from gpsd import surfaces
        st = self.earthpatch.state()
        names = [m[0] for m in surfacemod.MATERIALS]
        self.assertEqual(names[surfacemod.DIRT], "beamngEarthDirt", "BeamNG.Earth's own indices kept")
        self.assertIn(("bngEarthGroundOcSand", "SAND"), surfacemod.MATERIALS)
        self.assertIn(("bngEarthGroundOcGravel", "GRAVEL"), surfacemod.MATERIALS)
        gravel = names.index("bngEarthGroundOcGravel")
        st.md = self.md
        xs = np.arange(560.0, 641.0, 2.0)
        gx, gy = np.meshgrid(xs, np.array([-2.0, 0.0, 2.0]))
        la, lo = ll(gx, gy)                 # (a block's grid: rows by columns)
        idx = np.full(gx.shape, surfacemod.LOOSE, np.uint8)
        before = st.stats["surface_points"]
        out = surfacemod.paint_lots(idx, la, lo, [])[1]
        self.assertEqual(int(out[np.argmin(np.abs(xs - 600))]), gravel, "the wash's bed")
        self.assertEqual(int(out[0]), surfacemod.DIRT, "the track away from it: packed")
        self.assertGreater(st.stats["surface_points"], before)
        self.assertGreaterEqual(self.earthpatch.state().current().paint.tv, surfaces.FROM_TV)

    def test_boulders_in_the_canyon(self):
        """Rocks beside the track where it runs through the canyon (BeamNG.Earth's own vegetation rocks)."""
        import vegetation
        veg = vegetation.Vegetation(self.md, None)
        veg._load = lambda x, y, **kw: vegetation._empty()  # (the test world has no canopy or land cover data)
        rocks = []
        for key in self.mapcells.cells_for_bbox(*ll(-50, -60), *ll(6050, 60)):
            it = veg.cell(key)
            sel = it.kind == vegetation.KIND_ROCK
            x, y = xy(it.lat[sel], it.lon[sel])
            rocks += list(zip(x, y))
        r = np.array(rocks).reshape(-1, 2)
        self.assertGreater(len(r), 20, "rocks by the track")
        self.assertTrue(np.all(r[:, 0] > 4700), "in the canyon only")
        self.assertTrue(np.all(np.abs(r[:, 1]) > 2.5), "beside the track, not on it")

    def test_trees_off_the_track(self):
        """Trees, bushes and rocks standing on the course's track are taken out (BeamNG.Earth keeps them off a road by
        its class's width only, and a cell built before the course was loaded had none of it); beside it they stay.
        Cells are kept on disk per GPS ground."""
        import vegetation
        veg = vegetation.Vegetation(self.md, tempfile.mkdtemp(prefix="egps-veg-"))
        xs = np.array([800.0, 800.0, 800.0, 800.0, 1200.0, 2500.0, 2500.0])
        ys = np.array([0.0, 2.0, 9.0, -30.0, 1.5, 0.5, 14.0])
        la, lo = ll(xs, ys)
        n = len(xs)

        def build(x, y):
            return vegetation.Items(np.asarray(lo, np.float64), np.asarray(la, np.float64), np.full(n, 8, np.float32),
                                    np.full(n, 2, np.float32), np.zeros(n, np.uint8), np.zeros(n, np.uint8),
                                    np.zeros(n, np.float32), np.zeros(n, np.float32), np.ones(n, np.float32))
        veg._build = build
        key = self.mapcells.cell_of(*ll(800, 0))
        it = veg.cell(key)
        x, y = xy(it.lat, it.lon)
        got = sorted((round(float(a)), round(float(b))) for a, b in zip(x, y))
        self.assertNotIn((800, 0), got, "a tree in the middle of the track: gone")
        self.assertNotIn((800, 2), got, "one on its side: gone")
        self.assertIn((800, 9), got, "one past its edge: stays")
        self.assertIn((800, -30), got, "one well away: stays")
        key2 = self.mapcells.cell_of(*ll(2500, 0))
        it2 = veg.cell(key2)
        x2, y2 = xy(it2.lat, it2.lon)
        got2 = sorted((round(float(a)), round(float(b))) for a, b in zip(x2, y2))
        self.assertNotIn((2500, 0), got2, "one on the dirt road the course follows: gone")
        self.assertIn((2500, 14), got2, "beside that road: stays")
        p = veg._path(int(key[1]), int(key[2]))
        tag = "egps-" + self.earthpatch.share_tag(self.earthpatch.state())
        self.assertIn(tag, p, "kept per GPS ground")
        if hasattr(veg, "cell_ident"):      # (1.11.3: the folder keys its memory and the trees geotiles too)
            self.assertIn(tag, veg.cell_ident(), "the trees geotiles per GPS ground too")

    def test_tiles_as_the_server_builds_them(self):
        """build_tile with the options BeamNG.Earth's server passes (walls=, which calls the wrapped retaining_walls
        with its own extra arguments: 1.5.5's decks=), along the course: the tiles build, and walls come out."""
        import roads as roadsmod
        for x0 in (1500, 2200, 2700, 4000):
            frame = self.geodesy.EnuFrame(*ll(x0, 0), 0.0)
            cells = [self.md.cell(k, layers=("roads",)).layers["roads"] for k in roadsmod.cells_of_tile(frame, 0, 0)]
            walls = []
            chunks = roadsmod.build_tile(frame, 0, 0, cells, lambda la, lo: ground(la, lo), walls=walls)
            self.assertIsInstance(chunks, list, f"tile at x {x0} built")
            self.assertTrue(chunks or self.drawn_dirt(frame, 0, 0, cells, chunks), f"tile at x {x0}: something drawn")
            self.assertIsInstance(walls, list)

    def test_earth_builds_the_flattened_overpasses_as_walls(self):
        """What BeamNG.Earth itself builds without the clearing: the overpasses the clearing flattens get decks at the
        road's height (walls across it), the one it keeps a deck high over the road (the rule agrees with Earth)."""
        import roads as roadsmod
        self.paintfile.write_course([], "", 1.0, False, "")
        self.earthpatch.state().checked = -1e9
        try:
            got = {}
            for x0, fid in ((2200, "0ee5"), (2500, "0dd4"), (2700, "0ff6")):
                frame = self.geodesy.EnuFrame(*ll(x0, 0), 0.0)
                cells = [self.md.cell(k, layers=("roads",)).layers["roads"] for k in roadsmod.cells_of_tile(frame, 0, 0)]
                chunks = roadsmod.build_tile(frame, 0, 0, cells, lambda la, lo: ground(la, lo))
                zs = [p[2] for c in chunks if c.get("deck") and c.get("fid") == fid for p in c["n"]]
                got[fid] = max(zs) if zs else None
            self.assertLess(got["0ee5"], 1.0, f"low overpass: a wall in BeamNG.Earth ({got})")
            self.assertLess(got["0ff6"], 1.0, f"overpass in a cutting: a wall in BeamNG.Earth ({got})")
            self.assertGreater(got["0dd4"], 5.0, f"flyover: high over the road in BeamNG.Earth ({got})")
        finally:
            pts = [list(ll(x, 0.0)) for x in range(0, 6001, 50)]
            self.paintfile.write_course(pts, "Test 1000", 1.0, True, "test:1")
            self.earthpatch.state().checked = -1e9
            os.utime(self.paintfile.course_path())

    def test_ruts_where_the_track_blends_in(self):
        """Imagery in BeamNG.Earth's cache: light sand west of x 1150 (the dirt track's own colour), green scrub east
        of it. A road tile over both: rut strips (over the dirt, as road markings) only on the sand."""
        import roads as roadsmod
        from PIL import Image

        from gpsd import ruts
        root = os.path.join(self.md.cache_dir, "imagery", "eox2023")
        z = 14
        la0, lo0 = ll(-300, -400)
        la1, lo1 = ll(2500, 400)
        x0, y1 = (int(v // 256) for v in ruts.mercator_px(la0, lo0, z))
        x1, y0 = (int(v // 256) for v in ruts.mercator_px(la1, lo1, z))
        for tx in range(x0, x1 + 1):
            for ty in range(y0, y1 + 1):
                im = Image.new("RGB", (256, 256))
                px = im.load()
                for u in range(256):
                    lon = (tx * 256 + u + 0.5) / (256.0 * (1 << z)) * 360.0 - 180.0
                    ex, _ = xy(LAT0, lon)
                    c = (214, 188, 150) if ex < 1150 else (92, 104, 60)
                    for v in range(256):
                        px[u, v] = c
                os.makedirs(os.path.join(root, str(z), str(tx)), exist_ok=True)
                im.save(os.path.join(root, str(z), str(tx), f"{ty}.jpg"), quality=95)
        self.earthpatch.state()._imagery = None     # (earlier tests looked before these tiles were there)
        frame = self.geodesy.EnuFrame(*ll(1000, 0), 0.0)
        cells = [self.md.cell(k, layers=("roads",)).layers["roads"] for k in roadsmod.cells_of_tile(frame, 0, 0)]
        self.assertIsNotNone(self.earthpatch.state().cache_dir, "BeamNG.Earth's cache folder known")
        chunks = roadsmod.build_tile(frame, 0, 0, cells, lambda la, lo: ground(la, lo))
        track = [c for c in chunks if c["m"] == "m_dirt_road"]
        strips = [c for c in chunks if c["m"] in getattr(roadsmod, "DIRT_MATERIALS", ())]
        if strips and getattr(roadsmod, "DIRT_STRIPS", False):     # (1.8: a strip over the ground's dirt again)
            track = strips
        elif getattr(roadsmod, "ROADS_IN_GROUND", False):      # (1.6: painted into the ground; the ruts follow its line)
            self.assertFalse(track, "no dirt pieces of its own")
            self.assertTrue(self.drawn_dirt(frame, 0, 0, cells, chunks), "the track painted into the ground")
            track = self.earthpatch.dirt_chunks(roadsmod, frame, 0, 0, cells, lambda la, lo: ground(la, lo))
        rut = [c for c in chunks if c["m"] == ruts.RUT_MATERIAL]
        self.assertTrue(track, "the dirt track on this tile")
        self.assertEqual(len(rut) % 2, 0, "ruts in pairs")
        self.assertTrue(rut, "ruts on the sand")
        xs = np.array([p[0] for c in rut for p in c["n"]])
        self.assertLess(xs.max(), 150 + ruts.GAP_M, f"only over the sand (west of x 1150): {xs.max():.0f}")
        self.assertLess(min(p[2] for c in rut for p in c["n"]) - min(p[2] for c in track for p in c["n"]), 5.0)
        import roadmesh
        self.assertEqual(roadmesh.layer_of(rut[0]), "mark", "drawn over the dirt like a road marking")
        if not getattr(roadsmod, "ROADS_IN_GROUND", False):
            self.assertEqual(roadmesh.layer_of(track[0]), "base")


if __name__ == "__main__":
    unittest.main()
