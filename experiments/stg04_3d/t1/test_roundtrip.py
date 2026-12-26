"""The yt round trip's two readers on a synthetic two-level dump: the raw one (text hierarchy and
HDF5 groups, through a fake h5py) and the yt one (through a fake yt dataset), which must agree,
and which must disagree when yt would read a field, a grid, the ghost zones or the particles
wrongly."""
import os
import tempfile
import unittest

import numpy as np

from experiments.stg04_3d.t1 import roundtrip as rt, stages

NG = 3   # ghost zones


class Q:
    """A yt array: .d, and .in_units(...) returning itself."""

    def __init__(self, a):
        self.d = np.asarray(a)

    def in_units(self, _):
        return self


class FakeYtGrid:
    def __init__(self, ds, gid, level, left, right, n, fields, particles, child_mask):
        self.ds, self.id, self.Level = ds, gid, level
        self.LeftEdge, self.RightEdge = Q(left), Q(right)
        self.dds = Q((np.asarray(right) - np.asarray(left)) / np.asarray(n))
        self.child_mask = child_mask
        self._f = fields
        self._p = particles
        self.NumberOfParticles = len(particles.get("particle_index", []))

    def __getitem__(self, key):
        kind, name = key
        return Q(self._f[name] if kind == "enzo" else self._p[name])


class FakeDs:
    def __init__(self):
        self.field_list = [("enzo", "Density"), ("enzo", "x-velocity")]
        self.index = type("I", (), {"grids": []})()


class FakeH5:
    files = {}

    class File:
        def __init__(self, path, mode="r"):
            self.d = FakeH5.files[path]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def __getitem__(self, k):
            return self.d[k]


class Arr(dict):
    pass


def build(d, ghosts=True):
    """Root 8^3 on [0,1), child 4^3 at level 1 on [0.25, 0.5)^3, its tracers; returns the
    parameter path and a fake yt dataset for the same state."""
    rng = np.random.default_rng(5)
    specs = [(1, [0, 0, 0], [1, 1, 1], 8), (2, [0.25] * 3, [0.5] * 3, 4)]
    hier, ds, ytg = [], FakeDs(), []
    FakeH5.files.clear()
    for gid, left, right, n in specs:
        rho = rng.random((n, n, n)) + 1          # (x, y, z)
        vx = rng.random((n, n, n))
        npart = 5 if gid == 2 else 3
        lo, hi = np.array(left), np.array(right)
        pos = lo + rng.random((npart, 3)) * (hi - lo)
        ids = np.arange(npart) + 10 * gid
        def disk(a):
            z = a.transpose(2, 1, 0)
            return np.pad(z, NG, constant_values=-99.0) if ghosts else z
        grp = {"Density": disk(rho), "x-velocity": disk(vx), "particle_index": ids,
               **{f"particle_position_{a}": pos[:, i] for i, a in enumerate("xyz")}}
        fname = f"DD0001.cpu{gid - 1:04d}"
        FakeH5.files[os.path.join(d, fname)] = {f"Grid{gid:08d}": grp}
        hier.append("\n".join([
            f"Grid = {gid}", "Task = 0", "GridRank = 3",
            f"GridDimension = {n + 2 * NG} {n + 2 * NG} {n + 2 * NG}",
            f"GridStartIndex = {NG} {NG} {NG}", f"GridEndIndex = {n + NG - 1} {n + NG - 1} {n + NG - 1}",
            "GridLeftEdge = " + " ".join(map(str, left)), "GridRightEdge = " + " ".join(map(str, right)),
            f"BaryonFileName = ./DD0001/{fname}", f"NumberOfParticles = {npart}",
            f"Pointer: Grid[{gid}]->NextGridNextLevel = 0"]))
        mask = np.ones((n, n, n), bool)
        if gid == 1:
            mask[2:4, 2:4, 2:4] = False
        ytg.append(FakeYtGrid(ds, gid - 1, 0 if gid == 1 else 1, left, right, (n, n, n),
                              {"Density": rho, "x-velocity": vx},
                              {"particle_index": ids, **{f"particle_position_{a}": pos[:, i]
                                                         for i, a in enumerate("xyz")}}, mask))
    ds.index.grids = ytg
    p = os.path.join(d, "DD0001")
    with open(p + ".hierarchy", "w") as f:
        f.write("\n\n".join(hier) + "\n")
    return p, ds


FIELDS = ("Density", "x-velocity")


class RoundTrip(unittest.TestCase):
    def test_the_two_readers_agree_with_and_without_ghost_zones(self):
        for ghosts in (True, False):
            with tempfile.TemporaryDirectory() as d:
                p, ds = build(d, ghosts)
                r = rt.round_trip(p, FakeH5, ds=ds, fields=FIELDS)
                self.assertTrue(r["verdict"], r)
                self.assertEqual(r["n_grids"], 2)

    def test_leaf_mass_by_hand(self):
        with tempfile.TemporaryDirectory() as d:
            p, ds = build(d)
            raw = rt.raw_totals(p, FakeH5, FIELDS)
            root, child = ds.index.grids
            m = root.child_mask
            exp = (root._f["Density"][m].sum() / 8 ** 3 + child._f["Density"].sum() / 16 ** 3)
            self.assertAlmostEqual(raw["leaf_mass"], exp, places=12)
            self.assertEqual(raw["grids"][2]["level"], 1)
            r = rt.round_trip(p, FakeH5, ds=ds, fields=FIELDS, expected_mass=exp * (1 + 1e-6))
            self.assertFalse(r["verdict"])

    def test_wrong_readings_fail(self):
        with tempfile.TemporaryDirectory() as d:
            p, ds = build(d)
            ds.index.grids[1]._f["Density"] = ds.index.grids[1]._f["Density"] * (1 + 1e-9)
            self.assertIn("Density", rt.round_trip(p, FakeH5, ds=ds, fields=FIELDS)["why"])
        with tempfile.TemporaryDirectory() as d:
            p, ds = build(d)
            ds.index.grids[0]._p["particle_index"] = ds.index.grids[0]._p["particle_index"] + 1
            self.assertIn("particles", rt.round_trip(p, FakeH5, ds=ds, fields=FIELDS)["why"])
        with tempfile.TemporaryDirectory() as d:
            # the same ID and position sums with IDs swapped between two particles
            p, ds = build(d)
            ids = ds.index.grids[1]._p["particle_index"].copy()
            ids[[0, 1]] = ids[[1, 0]]
            ds.index.grids[1]._p["particle_index"] = ids
            self.assertIn("particles", rt.round_trip(p, FakeH5, ds=ds, fields=FIELDS)["why"])
        with tempfile.TemporaryDirectory() as d:
            p, ds = build(d)
            r = rt.round_trip(p, FakeH5, ds=ds, fields=FIELDS, required=FIELDS + ("GasEnergy",))
            self.assertIn("required", r["why"])
        with tempfile.TemporaryDirectory() as d:
            p, ds = build(d)
            ds.index.grids.pop()
            self.assertFalse(rt.round_trip(p, FakeH5, ds=ds, fields=FIELDS)["verdict"])
        with tempfile.TemporaryDirectory() as d:
            p, ds = build(d)
            ds.index.grids[0].child_mask = np.ones((8, 8, 8), bool)   # covered cells counted
            self.assertIn("leaf mass", rt.round_trip(p, FakeH5, ds=ds, fields=FIELDS)["why"])

    def test_a_dataset_of_another_shape_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            p, ds = build(d)
            grp = FakeH5.files[os.path.join(d, "DD0001.cpu0000")]["Grid00000001"]
            grp["Density"] = grp["Density"][1:]
            with self.assertRaises(ValueError):
                rt.raw_totals(p, FakeH5, FIELDS)


class Wired(unittest.TestCase):
    def test_both_dumps_of_each_verified_leg(self):
        from unittest import mock
        calls = []

        def fake(path, h5py, ds=None, fields=None, expected_mass=None, required=()):
            calls.append((path, expected_mass, tuple(required)))
            return {"verdict": not path.endswith("bad"), "leaf_mass": 2.5}
        with mock.patch.object(rt, "round_trip", fake):
            r = stages.round_trips({"pancake": (True, ["p0", "p1", "p2"]),
                                    "tracer_leaf_static": (True, ["s0", "s1"])}, h5py=object())
            self.assertTrue(r["verdict"], r)
            self.assertEqual(calls[0], ("p0", None, stages.ROUND_TRIP_FIELDS))
            self.assertEqual(calls[1], ("p2", 2.5, stages.ROUND_TRIP_FIELDS))
            self.assertEqual(calls[3][1], None)                  # no mass expected there
            r = stages.round_trips({"pancake": (True, ["p0", "bad"]),
                                    "tracer_leaf_static": (False, ["s0", "s1"])}, h5py=object())
            self.assertFalse(r["pancake"]["verdict"])
            self.assertIn("not verified", r["tracer_leaf_static"]["why"])


class Reducer(unittest.TestCase):
    def test_reducer_tests_command(self):
        seen = {}

        def execute(argv, cwd, log, timeout):
            seen.update(argv=argv, cwd=cwd)
            return {"returncode": 0, "timed_out": False}
        with tempfile.TemporaryDirectory() as out:
            r = stages.reducer_tests(execute, out)
        self.assertTrue(r["verdict"])
        self.assertEqual(seen["argv"][1:3], ["-m", "unittest"])
        self.assertTrue(os.path.isdir(os.path.join(seen["cwd"], "experiments", "stg04_3d")))


if __name__ == "__main__":
    unittest.main()
