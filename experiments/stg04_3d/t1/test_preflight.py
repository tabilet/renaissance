"""T1's preflight and the frozen space and time values (source notes §38)."""
import importlib.metadata
import os
import tempfile
import unittest

from experiments.stg04_3d.t1 import preflight as pf
from experiments.stg04_3d.t1 import real_dump as rd


class Env:
    def __init__(self, tmp):
        self.root = os.path.join(tmp, "root")
        self.camb = os.path.join(tmp, "CAMB-2.0.5")
        os.makedirs(os.path.join(self.root, "venv"))
        os.makedirs(os.path.join(self.camb, "camb"))
        open(os.path.join(self.camb, "camb", "camblib.so"), "w").close()
        self.locked = pf.locked_versions()
        self.free = {}
        self.dev = {}
        self.missing_tool = None
        self.bad_version = None
        self.bad_import = None
        self.roundtrip_ok = True
        self.mpi_rc = 0

    def run(self, step="stageA", **kw):
        def version(n):
            if n == self.bad_version:
                raise importlib.metadata.PackageNotFoundError(n)
            return self.locked[n]

        def importer(m):
            if m == self.bad_import:
                raise ImportError(m)
            return object()
        args = dict(which=lambda t: None if t == self.missing_tool else "/usr/bin/" + t,
                    prefix=os.path.join(self.root, "venv"), version=version, importer=importer,
                    free=lambda p: self.free.get(p, 10 ** 12), device=lambda p: self.dev.get(p, 1),
                    roundtrip=lambda h, d: self.roundtrip_ok, mpi=lambda: {"returncode": self.mpi_rc})
        args.update(kw)
        return pf.check(step, self.camb, self.root, self.root + "/t1", self.root + "/opt",
                        self.root, **args)


class Preflight(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.e = Env(self.tmp)

    def test_passes(self):
        for step in ("build", "stageA", "stageB"):
            r = self.e.run(step)
            self.assertTrue(r["ok"], r["problems"])
            self.assertEqual(r["needed_bytes"], pf.NEED_BYTES[step])

    def test_lock_read(self):
        v = pf.locked_versions()
        self.assertEqual(len(v), 23)
        self.assertEqual(v["yt"], "4.4.4")
        self.assertEqual(v["h5py"], "3.16.0")

    def test_missing_tool(self):
        self.e.missing_tool = "git"
        self.assertFalse(self.e.run("build")["ok"])
        self.assertTrue(self.e.run("stageA")["ok"])
        self.e.missing_tool = "mpirun"
        self.assertFalse(self.e.run("stageB")["ok"])

    def test_camb_layout(self):
        os.remove(os.path.join(self.e.camb, "camb", "camblib.so"))
        r = self.e.run()
        self.assertFalse(r["ok"])
        self.assertIn("camblib.so", r["problems"][0])

    def test_no_camb_path(self):
        r = pf.check("build", None, self.e.root, self.e.root, self.e.root, self.e.root,
                     which=lambda t: "/x", prefix=os.path.join(self.e.root, "venv"),
                     version=lambda n: self.e.locked[n], importer=lambda m: object(),
                     free=lambda p: 10 ** 12, device=lambda p: 1, roundtrip=lambda h, d: True,
                     mpi=lambda: {"returncode": 0})
        self.assertEqual(r["problems"], ["no --camb-path"])

    def test_mpi_must_launch_before_build_and_stages(self):
        self.e.mpi_rc = 1
        for step in ("build", "stageA", "stageB"):
            r = self.e.run(step)
            self.assertFalse(r["ok"], step)
            self.assertIn("mpirun could not launch", " ".join(r["problems"]))
        self.assertTrue(self.e.run("camb")["ok"])          # CAMB needs no MPI

    def test_not_in_venv(self):
        self.assertFalse(self.e.run(prefix="/usr")["ok"])

    def test_package_version(self):
        self.e.bad_version = "scipy"
        r = self.e.run()
        self.assertFalse(r["ok"])
        self.assertEqual(r["packages"]["scipy"], None)

    def test_import_fails(self):
        self.e.bad_import = "yt_astro_analysis"
        self.assertFalse(self.e.run()["ok"])

    def test_hdf5_roundtrip(self):
        self.e.roundtrip_ok = False
        r = self.e.run()
        self.assertFalse(r["ok"])
        self.assertIn("HDF5", " ".join(r["problems"]))

    def test_free_space_on_one_filesystem(self):
        need = pf.NEED_BYTES["stageA"] + pf.min_free_bytes()
        self.e.free[self.e.root] = need - 1
        r = self.e.run("stageA")
        self.assertFalse(r["ok"])
        self.assertIsNone(r["h5_roundtrip"])         # nothing is written when space is short
        self.e.free[self.e.root] = need
        self.assertTrue(self.e.run("stageA")["ok"])

    def test_each_destination_on_its_own_device(self):
        out = self.e.root + "/t1"
        os.makedirs(out)
        self.e.dev[out] = 2
        self.e.free[out] = pf.NEEDS["stageA"]["out"] + pf.min_free_bytes() - 1
        r = self.e.run("stageA")
        self.assertFalse(r["ok"])
        self.assertEqual(len(r["filesystems"]), 2)
        self.assertEqual(r["filesystems"]["2"]["roles"], ["out"])
        self.e.free[out] += 1
        self.e.free[self.e.root] = pf.NEEDS["stageA"]["tmp"] + pf.min_free_bytes()
        self.assertTrue(self.e.run("stageA")["ok"])
        self.e.free[self.e.root] -= 1                # the temporary directory's device short
        self.assertFalse(self.e.run("stageA")["ok"])

    def test_opt_is_budgeted_where_it_is(self):
        opt = self.e.root + "/opt"
        os.makedirs(opt)
        self.e.dev[opt] = 3
        self.e.free[opt] = pf.NEEDS["build"]["opt"] + pf.min_free_bytes() - 1
        self.assertFalse(self.e.run("build")["ok"])


class Probe(unittest.TestCase):
    class FakeH5:
        store = {}

        class File:
            def __init__(self, p, mode):
                self.p, self.mode = p, mode

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def create_dataset(self, name, data, **kw):
                Probe.FakeH5.store[self.p] = data.copy()
                with open(self.p, "wb") as f:
                    f.write(b"h5")

            def __getitem__(self, name):
                return Probe.FakeH5.store[self.p]

    def test_a_unique_file_and_only_it_removed(self):
        d = tempfile.mkdtemp()
        keep = os.path.join(d, "preflight.h5")
        with open(keep, "wb") as f:
            f.write(b"someone else's")
        self.assertTrue(pf.h5_roundtrip(self.FakeH5, d))
        self.assertEqual(os.listdir(d), ["preflight.h5"])
        with open(keep, "rb") as f:
            self.assertEqual(f.read(), b"someone else's")
        (path,) = self.FakeH5.store
        self.assertTrue(os.path.basename(path).startswith("preflight-"))


class CambStep(unittest.TestCase):
    def test_commands(self):
        from experiments.stg04_3d.t1 import run
        (l1, c1), (l2, c2) = run.camb_commands("/v/bin/python")
        self.assertEqual(c1[:4], ["/v/bin/python", "-m", "pip", "install"])
        self.assertIn("--require-hashes", c1)
        self.assertIn("--no-deps", c1)
        self.assertEqual(c1[-1], run.CAMB_BUILD_LOCK)
        self.assertTrue(c2[1].startswith("PATH=/v/bin:"))
        self.assertTrue(c2[-2].endswith("experiments/m07/build_camb.sh"))
        self.assertEqual(c2[-1], run.CAMB_ROOT)
        self.assertEqual(run.CAMB_PATH, run.CAMB_ROOT + "/CAMB-2.0.5")

    def test_build_lock(self):
        from experiments.stg04_3d.t1 import run
        v = pf.locked_versions(run.CAMB_BUILD_LOCK)
        self.assertEqual(v, {"setuptools": "84.2.1"})
        with open(run.CAMB_BUILD_LOCK) as f:
            self.assertIn("--hash=sha256:ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2",
                          f.read())

    def test_camb_preflight_needs_no_camb_path(self):
        e = Env(tempfile.mkdtemp())
        r = pf.check("camb", None, e.root, e.root, e.root, e.root, which=lambda t: "/x",
                     prefix=os.path.join(e.root, "venv"), version=lambda n: e.locked[n],
                     importer=lambda m: object(), free=lambda p: 10 ** 12, device=lambda p: 1,
                     roundtrip=lambda h, d: True)
        self.assertTrue(r["ok"], r["problems"])


class FrozenValues(unittest.TestCase):
    """The values the frozen T1 request names (source notes §38)."""

    def test_dump_and_leg_bytes(self):
        self.assertEqual(rd.estimated_dump_bytes(1, 1, 0), 8)
        self.assertEqual(rd.estimated_dump_bytes(0, 0, 1), 76)
        self.assertEqual(rd.CHUNK64_DUMP_BYTES, 64 ** 3 * 18 * 8 + 2 * 64 ** 3 * 76)
        self.assertEqual(rd.CHUNK64_DUMP_BYTES, 77594624)
        self.assertEqual(rd.LEG_BYTES, 775946240)
        self.assertEqual(rd.RESERVE_BYTES, 4655677440)
        self.assertEqual(rd.REST_OF_T1_BYTES, 6_000_000_000)

    def test_needs_fit_t0_space(self):
        # T0 and the install record saw 22G (df -h, GiB) available on /srv/kinet-data; camb, build
        # and stage A, with the floor kept free, must fit in it
        # (the temporary directory is / on yixin, another device, and its use is transient)
        kept = sum(b for step in ("camb", "build", "stageA")
                   for role, b in pf.NEEDS[step].items() if role != "tmp")
        self.assertLess(kept + pf.min_free_bytes(), 22 * 2 ** 30)
        self.assertGreater(kept + pf.min_free_bytes(), 21e9)     # a narrow margin, stated as such
        self.assertGreaterEqual(pf.NEED_BYTES["stageA"], rd.RESERVE_BYTES + rd.REST_OF_T1_BYTES)

    def test_chunk_phases(self):
        from experiments.stg04_3d.driver import enzo_output as eo
        p = rd.CHUNK_PHASES
        self.assertEqual((p.startup_s, p.compute_s, p.post_sample_s, p.write_s, p.verify_s),
                         (60.0, 30.0, 10.0, 30.0, 120.0))
        self.assertEqual(p.basis, "estimated")     # never a hard bound or a measurement
        b = eo.stop_budget(p, 1, rd.CHUNK_LEG_S)
        self.assertEqual(b.basis, "estimated allowance")
        self.assertEqual(b.stop_s, 1275)
        self.assertLessEqual(b.worst_wall_s, rd.CHUNK_LEG_S)


if __name__ == "__main__":
    unittest.main()
