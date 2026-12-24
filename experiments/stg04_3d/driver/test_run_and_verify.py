"""The real-dump verifier and the run script on stand-ins: OutputLog, the hierarchy's files, a
full read through a fake h5py that raises where a checksum would, the digest sidecar format the
patch writes, Enzo's own load in a scratch directory that is removed, the ledger kept on disk,
T3's gate, and T3 end to end: one chunk, its dump verified, nothing released, the record's
basis; T2, T2b and the main run refused."""
import json
import os
import tempfile
import types
import unittest

import numpy as np

from experiments.stg04_3d.driver import chain, enzo_chunk as ec, enzo_output as eo, enzo_verify as ev, gates
from experiments.stg04_3d.driver import run as R
from experiments.stg04_3d.driver import test_enzo_chunk as tc


class FakeDataset:
    def __init__(self, spec):
        self.spec = spec
        self.shape = tuple(spec["shape"])
        self.dtype = np.dtype(spec["dtype"])
        self.fletcher32 = spec.get("fletcher32", True)

    def __getitem__(self, k):
        if self.spec.get("bad"):
            raise OSError("Can't read data (filter returned failure during read)")
        return np.asarray(self.spec["data"], self.dtype).reshape(self.shape)


class FakeFile:
    """An HDF5 file as JSON: {dataset path: {shape, dtype, fletcher32, data, bad}}."""

    def __init__(self, path, mode="r"):
        with open(path) as f:
            self.ds = json.load(f)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def visititems(self, fn):
        for name in sorted(self.ds):
            fn(name, FakeDataset(self.ds[name]))

    def __getitem__(self, name):
        name = name.lstrip("/")
        if name in self.ds:
            return FakeDataset(self.ds[name])
        if any(k.startswith(name + "/") for k in self.ds):          # a group
            return types.SimpleNamespace(keys=lambda: sorted({k[len(name) + 1:].split("/")[0]
                                                               for k in self.ds if k.startswith(name + "/")}))
        raise KeyError(name)

    def __contains__(self, name):
        name = name.lstrip("/")
        return name in self.ds or any(k.startswith(name + "/") for k in self.ds)

    def close(self):
        pass


FAKE_H5PY = types.SimpleNamespace(File=FakeFile)


def _read(path):
    with open(path) as f:
        return f.read()
FIELDS = ("Density", "TotalEnergy")


def enzo_like_dump(cwd, number, cycle, z, logged=True, grids=((1, (4, 3, 2), 3), (2, (2, 2, 2), 0)),
                   name="data", dirname="DD", fletcher=True, time_=1.5, ids_from=100,
                   flagged=(101,), extra=None, drop=None, phase=1):
    """An Enzo-shaped dump: parameter file with DataLabel and NumberOfParticleAttributes, a
    hierarchy with each grid's indices and particle count, one packed file per dump (JSON for
    the fake h5py), and an OutputLog line for its exact path."""
    d = os.path.join(cwd, f"{dirname}{number:04d}")
    os.makedirs(d, exist_ok=True)
    stem = os.path.join(d, f"{name}{number:04d}")
    base = os.path.basename(stem)
    with open(stem, "w") as f:
        f.write(f"InitialCycleNumber  = {cycle}\nInitialTime = {time_!r}\n"
                f"CosmologyCurrentRedshift    = {z}\nDataDumpName = data\n"
                f"RedshiftDumpName = RedshiftOutput\nNumberOfParticleAttributes = 3\n"
                f"DataLabel[0] = {FIELDS[0]}\nDataLabel[1] = {FIELDS[1]}\n"
                f"BoundaryConditionName = {dirname}{number:04d}/{base}.boundary\n"
                f"Stg04CheckpointPhase = {phase}\nStg04CheckpointReason = {3 if phase == 1 else 0}\n")
    ds, hier, pid = {}, [], ids_from
    for gid, dims, npart in grids:
        hier += [f"Grid = {gid}", "GridStartIndex = 3 3 3", f"GridLeftEdge = {0.1 * gid} 0 0",
                 f"GridRightEdge = {0.1 * gid + 0.5} 1 1",
                 "GridEndIndex = " + " ".join(str(3 + n - 1) for n in dims),
                 f"BaryonFileName = ./{dirname}{number:04d}/{base}.cpu0000",
                 f"NumberOfParticles = {npart}"]
        shape = list(reversed(dims))
        grp = f"Grid{gid:08d}"
        for fld in FIELDS:
            ds[f"{grp}/{fld}"] = {"shape": shape, "dtype": "f8", "fletcher32": fletcher,
                                  "data": [float(gid)] * int(np.prod(dims))}
        if npart:
            hier.append(f"ParticleFileName = ./{dirname}{number:04d}/{base}.cpu0000")
            ids = list(range(pid, pid + npart))
            pid += npart
            types_ = [1] + [3] * (npart - 1)
            for k in ev.POSITION + ev.VELOCITY + ("particle_mass",) + ev.ATTRIBUTES[1:3]:
                ds[f"{grp}/{k}"] = {"shape": [npart], "dtype": "f8", "fletcher32": fletcher,
                                    "data": [0.5] * npart}
            ds[f"{grp}/creation_time"] = {"shape": [npart], "dtype": "f8", "fletcher32": fletcher,
                                          "data": [1.0 if i in flagged else -99999.0 for i in ids]}
            ds[f"{grp}/particle_index"] = {"shape": [npart], "dtype": "i8", "fletcher32": fletcher,
                                           "data": ids}
            ds[f"{grp}/particle_type"] = {"shape": [npart], "dtype": ">i8", "fletcher32": fletcher,
                                          "data": types_}
    for k, v in (extra or {}).items():
        ds[k] = v
    for k in drop or ():
        ds.pop(k)
    with open(stem + ".cpu0000", "w") as f:
        json.dump(ds, f)
    ids_ = [gid for gid, _, _ in grids]                 # one top-level chain, as Enzo writes it
    hier += [f"Pointer: Grid[{gid}]->NextGridThisLevel = {ids_[k + 1] if k + 1 < len(ids_) else 0}"
             for k, gid in enumerate(ids_)]
    with open(stem + ".hierarchy", "w") as f:
        f.write("\n".join(hier) + "\n")
    with open(stem + ".boundary", "w") as f:
        f.write("b")
    if logged:
        with open(os.path.join(cwd, "OutputLog"), "a") as f:
            f.write(f"DATASET WRITTEN ./{dirname}{number:04d}/{base} {cycle} 1.0 0 1\n")
    return stem


class FakeRestart:
    """Enzo loading a dump with -r: copies what it loaded into RC<n>/rcheck<n> and logs it.
    `step` advances the cycle (a step was taken); `lose` drops the last particle's flag."""

    def __init__(self, rc=0, step=False, lose=False, tamper=False, write=True):
        self.rc, self.step, self.lose, self.tamper, self.write = rc, step, lose, tamper, write
        self.calls = []

    def __call__(self, argv, cwd, timeout=None, on_start=None):
        self.calls.append((argv, cwd, timeout))
        p = argv[argv.index("-r") + 1]
        prm = ec.read_params(p)
        assert prm["StopCycle"] == prm["InitialCycleNumber"]
        assert prm.get("Stg04RestartProbe") == "1" and prm.get("FloorLog") == "0"   # a scratch probe
        if self.tamper:
            with open(p + ".cpu0000", "a") as f:
                f.write(" ")
        if self.rc or not self.write:
            return self.rc
        number = int(os.path.basename(p)[-4:])
        out_dir = os.path.join(cwd, f"RC{number:04d}")
        os.makedirs(out_dir)
        out = os.path.join(out_dir, f"rcheck{number:04d}")
        text = _read(p)
        # as the patched build writes a probe's output: never a restartable checkpoint
        text = ec.set_params(text, {"Stg04CheckpointPhase": "0", "Stg04CheckpointReason": "0"})
        if self.step:
            text = ec.set_params(text, {"InitialCycleNumber": str(int(prm["InitialCycleNumber"]) + 1)})
        with open(out, "w") as f:
            f.write(text)
        hier = _read(p + ".hierarchy").replace(os.path.basename(p), os.path.basename(out))
        with open(out + ".hierarchy", "w") as f:
            f.write(hier)
        data = json.loads(_read(p + ".cpu0000"))
        if self.lose:
            for k, v in data.items():
                if k.endswith("creation_time"):
                    v["data"] = [-99999.0] * len(v["data"])
        with open(out + ".cpu0000", "w") as f:
            json.dump(data, f)
        with open(os.path.join(cwd, "OutputLog"), "a") as f:
            f.write(f"DATASET WRITTEN ./RC{number:04d}/rcheck{number:04d} 0 0 0 1\n")
        return 0


def verifier(d, ex=None, mode="fletcher32", free=10 ** 12, **kw):
    return ev.make_verifier(FAKE_H5PY, lambda q: d, "/enzo", 8, os.path.join(d, "ev"),
                            ex or FakeRestart(), mode=mode, free_bytes=lambda p: free, **kw)


class Verify(unittest.TestCase):
    def test_complete_dump_passes_and_records_hashes(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            ex = FakeRestart()
            v = verifier(d, ex)(p)
            self.assertTrue(v, v.problems)
            self.assertEqual(set(v.hashes), {"data0003", "data0003.boundary", "data0003.cpu0000",
                                             "data0003.hierarchy"})
            argv, cwd, timeout = ex.calls[0]
            self.assertEqual(argv[-2], "-r")
            self.assertEqual(timeout, 3600.0)
            self.assertFalse(os.path.exists(cwd))                    # scratch removed on success

    def test_schema_failures(self):
        cases = {"missing field": dict(drop=["Grid00000002/TotalEnergy"]),
                 "missing particle dataset": dict(drop=["Grid00000001/particle_index"]),
                 "extra dataset": dict(extra={"Grid00000001/Temperature": {
                     "shape": [2, 3, 4], "dtype": "f8", "data": [0.0] * 24}}),
                 "wrong shape": dict(extra={"Grid00000002/Density": {
                     "shape": [2, 2, 1], "dtype": "f8", "data": [0.0] * 4}}),
                 "wrong item size": dict(extra={"Grid00000002/Density": {
                     "shape": [2, 2, 2], "dtype": "f4", "data": [0.0] * 8}}),
                 "unreadable": dict(extra={"Grid00000002/Density": {
                     "shape": [2, 2, 2], "dtype": "f8", "data": [0.0] * 8, "bad": True}})}
        for what, kw in cases.items():
            with self.subTest(what), tempfile.TemporaryDirectory() as d:
                p = enzo_like_dump(d, 3, 40, 61.0, **kw)
                v = verifier(d)(p)
                self.assertFalse(v)
                self.assertTrue(v.problems)
        with tempfile.TemporaryDirectory() as d:                    # a frozen extra is allowed
            p = enzo_like_dump(d, 3, 40, 61.0, **cases["extra dataset"])
            self.assertTrue(verifier(d, schema_kw={"extra": ("Temperature",)})(p))

    def test_fletcher32_required_in_that_mode(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0, fletcher=False)
            v = verifier(d)(p)
            self.assertFalse(v)
            self.assertIn("without Fletcher32", v.problems[0])
            with self.assertRaises(ValueError):
                verifier(d, mode="readback")                          # needs Peter's approval
            self.assertTrue(verifier(d, mode="readback", readback_approval="Peter, date")(p))
            with self.assertRaises(TypeError):
                ev.make_verifier(FAKE_H5PY, lambda q: d, "/enzo", 8, d, FakeRestart())  # no mode

    def test_output_log_exact_path(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0, logged=False)
            with open(os.path.join(d, "OutputLog"), "w") as f:      # same name, other directory
                f.write("DATASET WRITTEN ./elsewhere/data0003 40 1.0 0 1\n")
            v = verifier(d)(p)
            self.assertIn("not in the run's OutputLog", v.problems)

    def test_restart_check_failures_keep_evidence(self):
        for what, ex in (("exit", FakeRestart(rc=1)), ("a step", FakeRestart(step=True)),
                         ("flags", FakeRestart(lose=True)), ("no dump", FakeRestart(write=False)),
                         ("input changed", FakeRestart(tamper=True))):
            with self.subTest(what), tempfile.TemporaryDirectory() as d:
                p = enzo_like_dump(d, 3, 40, 61.0)
                v = verifier(d, ex)(p)
                self.assertFalse(v)
                kept = v.restart["dir"]
                self.assertTrue(os.path.exists(os.path.join(kept, "report.json")))
                self.assertFalse([f for _, _, fs in os.walk(kept) for f in fs
                                  if f.startswith("rcheck") and ".cpu" in f])   # bulky files gone
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            v = verifier(d, free=10)(p)                               # no room for the copy
            self.assertFalse(v)
            self.assertIn("bytes free", v.problems[0])

    def test_digest_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0, fletcher=False)
            data = json.loads(_read(p + ".cpu0000"))
            lines, wrong = [], []
            for k, spec in sorted(data.items()):
                # what the writer hashed: its buffer in memory, made here independently of the
                # file's type (64-bit native integers and doubles), not the big-endian file bytes
                native = np.int64 if np.dtype(spec["dtype"]).kind == "i" else np.float64
                a = np.ascontiguousarray(np.array(spec["data"], dtype=native))
                if np.dtype(spec["dtype"]).byteorder == ">":
                    self.assertTrue(np.any(a != 0))                  # nonzero, so order shows
                    b = np.ascontiguousarray(np.asarray(spec["data"], spec["dtype"]))
                    wrong.append((k, b))
                lines.append(f"/abs/DD0003/data0003.cpu0000 /{k} {a.itemsize} {a.size} "
                             f"{ev.fnv1a64(memoryview(a).cast('B')):016x}")
            with open(p + ".cpu0000.digests", "w") as f:
                f.write("\n".join(lines) + "\n")
            self.assertTrue(verifier(d, mode="digest")(p))
            self.assertTrue(wrong)
            with open(p + ".cpu0000.digests", "w") as f:             # file-order bytes hashed
                bad = {f"/{k}": f"{ev.fnv1a64(memoryview(b).cast('B')):016x}" for k, b in wrong}
                f.write("\n".join(" ".join(ln.split()[:4] + [bad.get(ln.split()[1], ln.split()[4])])
                                  for ln in lines) + "\n")
            self.assertFalse(verifier(d, mode="digest")(p))
            with open(p + ".cpu0000.digests", "a") as f:             # an extra line
                f.write(f"/abs/DD0003/data0003.cpu0000 /Grid00000009/Density 8 1 {1:016x}\n")
            self.assertFalse(verifier(d, mode="digest")(p))
            with open(p + ".cpu0000.digests", "w") as f:             # a wrong count
                f.write("\n".join(lines[1:] + [lines[0].replace(" 24 ", " 23 ")]) + "\n")
            self.assertFalse(verifier(d, mode="digest")(p))
            with open(p + ".cpu0000.digests", "w") as f:             # one missing
                f.write("\n".join(lines[1:]) + "\n")
            self.assertFalse(verifier(d, mode="digest")(p))
            with open(p + ".cpu0000.digests", "w") as f:
                f.write("\n".join(lines + lines[:1]) + "\n")       # one twice
            with self.assertRaises(ValueError):
                ev.read_digests(p)

    def test_coincident_dumps_compared(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 5, 90, 30.0)
            b = enzo_like_dump(d, 0, 90, 30.0, name="RedshiftOutput", dirname="RD")
            self.assertEqual(ev.compare_dumps(FAKE_H5PY, a, b), [])
            c = enzo_like_dump(d, 1, 90, 30.0, name="RedshiftOutput", dirname="RD", flagged=())
            self.assertTrue(ev.compare_dumps(FAKE_H5PY, a, c))

    def test_observed_schema_for_freezing(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0, extra={"Grid00000001/Temperature": {
                "shape": [2, 3, 4], "dtype": "f8", "data": [0.0] * 24}})
            o = ev.observed_schema(FAKE_H5PY, p)
            self.assertEqual(o["extra"], ["Temperature"])
            self.assertEqual(o["itemsizes"]["particle_type"], [8])
            self.assertEqual(o["kinds"]["particle_type"], [">i8"])

    def test_frozen_schema_bound_to_build_and_role(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            fz = ev.freeze_schema(FAKE_H5PY, p, "enzo-7409c9a-floor", "main",
                                  required_fields=("Density",), min_attributes=3)
            self.assertEqual(fz["type_itemsize"], 8)
            json.loads(json.dumps(fz))                                 # written to JSON
            kw = ev.load_schema(fz, "enzo-7409c9a-floor", "main")
            self.assertTrue(verifier(d, schema_kw=kw)(p))
            with self.assertRaises(ValueError):
                ev.load_schema(fz, "enzo-7409c9a-diag", "main")          # another build
            with self.assertRaises(ValueError):
                ev.load_schema(fz, "enzo-7409c9a-floor", "t1")           # another role
            kw4 = dict(kw, type_itemsize=4)                              # the old expectation
            self.assertFalse(verifier(d, schema_kw=kw4)(p))

    def test_required_field_and_attribute_and_kind(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            v = verifier(d, schema_kw={"required_fields": ("Floor_Colour",)})(p)
            self.assertFalse(v)                                        # the flag field is missing
            self.assertTrue(any("Floor_Colour" in x for x in v.problems))
            v = verifier(d, schema_kw={"min_attributes": 4})(p)
            self.assertFalse(v)                                        # attribute 3 missing
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0, extra={"Grid00000001/particle_type": {
                "shape": [3], "dtype": "f8", "data": [1.0, 3.0, 3.0]}})
            v = verifier(d)(p)
            self.assertFalse(v)
            self.assertTrue(any("kind f, expected i" in x for x in v.problems))

    def test_particles_are_matched_by_type_and_id(self):
        # Dots' 22:18 UTC review: dark matter and tracer IDs overlap, so the key is (type, ID)
        def ix(data, dtype="i8"):
            return {"shape": [len(data)], "dtype": dtype, "fletcher32": True, "data": data}
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0, extra={"Grid00000001/particle_index": ix([5, 5, 6])})
            r = ev.particle_rows(FAKE_H5PY, a)                     # types 1, 3, 3: no repeat
            self.assertEqual((sorted(r["rows"]), r["repeated"], r["problems"]),
                             ([(1, 5), (3, 5), (3, 6)], [], []))
            b = enzo_like_dump(d, 2, 90, 30.0, extra={"Grid00000001/particle_index": ix([5, 6, 6])})
            self.assertEqual(ev.particle_rows(FAKE_H5PY, b)["repeated"], [(3, 6)])
            self.assertTrue(any("repeats particle identities" in x for x in ev.compare_states(FAKE_H5PY, a, b)))
            c = enzo_like_dump(d, 3, 90, 30.0, extra={"Grid00000001/particle_mass": {
                "shape": [2], "dtype": "f8", "fletcher32": True, "data": [0.5, 0.5]}})
            self.assertTrue(any("do not hold" in x for x in ev.particle_rows(FAKE_H5PY, c)["problems"]))
            e = enzo_like_dump(d, 4, 90, 30.0, drop=["Grid00000001/particle_position_x"])
            self.assertTrue(any("lacks" in x for x in ev.particle_rows(FAKE_H5PY, e)["problems"]))
            f_ = enzo_like_dump(d, 5, 90, 30.0, grids=((1, (4, 3, 2), 3), (2, (4, 3, 2), 0)))
            with open(f_ + ".hierarchy") as h:
                text = h.read()
            with open(f_ + ".hierarchy", "w") as h:                # grid 2 given grid 1's bounds
                h.write(text.replace("GridLeftEdge = 0.2 0 0", "GridLeftEdge = 0.1 0 0")
                        .replace("GridRightEdge = 0.7 1 1", "GridRightEdge = 0.6 1 1"))
            self.assertTrue(any("same bounds" in x for x in ev.particle_rows(FAKE_H5PY, f_)["problems"]))

    def test_bounded_particle_comparison_matches_and_catches(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0)
            b = enzo_like_dump(d, 2, 90, 30.0)
            sc = os.path.join(d, "scratch")
            self.assertEqual(ev.compare_particles_bounded(FAKE_H5PY, a, b, sc), [])
            c = enzo_like_dump(d, 3, 90, 30.0, extra={"Grid00000001/particle_mass": {
                "shape": [3], "dtype": "f8", "fletcher32": True, "data": [0.5, 0.5, 0.5000000000000001]}})
            self.assertIn("particle values by (type, ID) differ", ev.compare_particles_bounded(FAKE_H5PY, a, c, sc))
            e = enzo_like_dump(d, 4, 90, 30.0, extra={"Grid00000001/particle_index": {
                "shape": [3], "dtype": "i8", "fletcher32": True, "data": [100, 101, 101]}})
            self.assertTrue(any("repeated particle identities" in x
                                for x in ev.compare_particles_bounded(FAKE_H5PY, a, e, sc)))
            self.assertEqual(os.listdir(sc), [])                    # its scratch is removed
            old = ev.PARTICLE_ROWS_MAX
            ev.PARTICLE_ROWS_MAX = 0                                # compare_states takes this path
            try:
                self.assertEqual(ev.compare_states(FAKE_H5PY, a, b, scratch=sc), [])
                self.assertTrue(ev.compare_states(FAKE_H5PY, a, c, scratch=sc))
            finally:
                ev.PARTICLE_ROWS_MAX = old

    def test_state_includes_bounds_and_tree(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 5, 90, 30.0)
            b = enzo_like_dump(d, 0, 90, 30.0, name="RedshiftOutput", dirname="RD")
            with open(b + ".hierarchy") as f:
                text = f.read()
            with open(b + ".hierarchy", "w") as f:
                f.write(text.replace("GridLeftEdge = 0.1 0 0", "GridLeftEdge = 0.15 0 0"))
            self.assertTrue(any("bounds" in x for x in ev.compare_dumps(FAKE_H5PY, a, b)))
            with open(b + ".hierarchy", "w") as f:
                f.write(text.replace("Grid[1]->NextGridThisLevel = 2", "Grid[1]->NextGridThisLevel = 0", 1))
            self.assertTrue(any("tree" in x for x in ev.compare_dumps(FAKE_H5PY, a, b)))

    def test_reload_time_taken_again_after_setup(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            t = [900.0]

            def free(path):
                t[0] += 50.0                                       # setup takes time
                return 1 << 40
            ex = FakeRestart()
            ok, rec = ev.restart_check("/enzo", 8, p, os.path.join(d, "s"), ex, FAKE_H5PY,
                                       free_bytes=free, deadline=lambda: 1000.0,
                                       clock=lambda: t[0])
            self.assertTrue(ok, rec)
            self.assertEqual(ex.calls[0][2], 50.0)                 # 1000 - 950, not 100

    def test_reload_bounded_by_deadline(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            ex = FakeRestart()
            v = ev.make_verifier(FAKE_H5PY, lambda q: d, "/enzo", 8, d, ex, mode="fletcher32",
                                 deadline=lambda: 1000.0, clock=lambda: 900.0)(p)
            self.assertTrue(v)
            self.assertEqual(ex.calls[0][2], 100.0)                    # what is left, not 3600
            ex = FakeRestart()
            v = ev.make_verifier(FAKE_H5PY, lambda q: d, "/enzo", 8, d, ex, mode="fletcher32",
                                 deadline=lambda: 1000.0, clock=lambda: 1000.0)(p)
            self.assertFalse(v)
            self.assertFalse(ex.calls)                                 # not started
            self.assertTrue(any("deadline" in x for x in v.problems))

    def test_fnv(self):
        self.assertEqual(ev.fnv1a64(b""), 0xcbf29ce484222325)
        self.assertEqual(ev.fnv1a64(b"a"), 0xaf63dc4c8601ec8c)


class Ledger(unittest.TestCase):
    def test_persists(self):
        with tempfile.TemporaryDirectory() as d:
            led = R.Ledger(os.path.join(d, "l.json"), 2.0)
            led.charge(1800.0)
            again = R.Ledger(os.path.join(d, "l.json"), 2.0)
            self.assertEqual(again.remaining_s(), 5400.0)
            with self.assertRaises(ValueError):
                R.Ledger(os.path.join(d, "l.json"), 36.0)


class T3(unittest.TestCase):
    SIZES = gates.Sizes(transient=1.0, retained=1.0)

    def _run(self, measure, chunks, write_check="fletcher32", **kw):
        with tempfile.TemporaryDirectory() as out:
            ics = os.path.join(out, "ics")
            os.makedirs(ics)
            with open(os.path.join(ics, "GridDensity"), "w") as f:
                f.write("x")
            restart = FakeRestart()
            timeouts = []

            def ex(argv, cwd, timeout=None, on_start=None):
                if "-r" in argv and "restart-check" in cwd:
                    return restart(argv, cwd, timeout)
                timeouts.append(timeout)
                assert os.path.exists(os.path.join(cwd, "GridDensity"))   # ICs linked in
                plan = chunks.pop(0)
                top = max(cycle for _, cycle, _ in plan)
                for number, cycle, z in plan:
                    # sealed as the patched build does: only the stopping cycle restarts
                    enzo_like_dump(cwd, number, cycle, z, phase=1 if cycle == top else 0)
                return 0
            text = R.enzo_text_for("T3", write_check if write_check != "readback" else None,
                                   gas_state={"T": 400.0, "x_e": 2e-4, "x_h2": 5e-7},
                                   build="unpatched" if write_check == "readback" else "patched")
            ph = eo.Phases(300.0, 30.0, 10.0, 60.0, 120.0)
            t = [0.0]

            def clock():
                t[0] += 30.0
                return t[0]
            runner, ctx = R.build_runner("T3", out, "/enzo", 8, ph, self.SIZES, 3, ex, text,
                                         measure=measure, clock=clock, ic_dir=ics, h5py=FAKE_H5PY,
                                         write_check=write_check, free_bytes=lambda p: 10 ** 12, **kw)
            try:
                final = runner.write()
            except chain.StopRun as e:
                return None, str(e), ctx
            self.assertFalse(os.path.exists(os.path.join(out, "segment1", "attempt-001", "GridDensity")))
            with open(os.path.join(out, R.LEDGER)) as f:
                ledger = json.load(f)
            return final, runner, ctx | {"ledger_used": ledger["used_s"], "timeouts": timeouts}

    def test_one_chunk_verified_and_kept(self):
        final, runner, ctx = self._run(lambda p: 1000.0, [[(1, 50, 150.0), (2, 51, 149.9)]])
        self.assertTrue(final.endswith("data0002"))
        self.assertEqual(runner.invocations, 1)
        self.assertEqual(sorted(os.path.basename(h) for h in runner.held), ["data0001", "data0002"])
        self.assertLess(ctx["adapter"].budgets[0]["stop_s"], 7200)
        self.assertEqual(ctx["gate_need_gb"], 3 * 1.0 + 1.05 + 20.0)    # with the check's copy
        self.assertGreater(ctx["ledger_used"], 0)
        self.assertEqual(len(ctx["verdicts"]), 2)
        self.assertTrue(all(v["ok"] and v["hashes"] for v in ctx["verdicts"]))
        iv = ctx["adapter"].budgets[0]["interval_s"]          # wall limit, less what the
        self.assertEqual(len(ctx["timeouts"]), 1)             # attempt's one deadline has
        self.assertTrue(iv - 600.0 < ctx["timeouts"][0] <= iv)  # already spent

    def test_write_check_is_explicit(self):
        with self.assertRaises(TypeError):
            R.build_runner("T3", "/tmp/none", "/enzo", 8, None, self.SIZES, 3, None, "")
        final, why, ctx = None, None, None
        with self.assertRaises(ValueError):                          # read-back needs approval
            self._run(lambda p: 1000.0, [[(1, 50, 150.0)]], write_check="readback")
        final, runner, ctx = self._run(lambda p: 1000.0, [[(1, 50, 150.0)]], write_check="readback",
                                       readback_approval="Peter, recorded")
        self.assertTrue(final.endswith("data0001"))
        self.assertNotIn("WriteFletcher32", R.enzo_text_for("T3", None, build="unpatched"))
        self.assertIn("WriteDatasetDigests", R.enzo_text_for("T3", "digest"))

    def test_gate_stops_before_launch(self):
        final, why, ctx = self._run(lambda p: 10.0, [[(1, 50, 150.0)]])
        self.assertIsNone(final)
        self.assertIn("write gate", why)

    def test_cli_refusals(self):
        base = ["--binary", "x", "--binary-sha256", "y", "--ranks", "8", "--phases", "{}",
                "--sizes", "{}", "--cycle-min-s", "1", "--cycle-max-s", "2", "--gas-state", "{}",
                "--ics", "/x"]
        for role in ("T2", "T2b", "main"):
            with self.assertRaises(SystemExit):
                R.main([role, "--build", "patched", "--write-check", "fletcher32"] + base)
            with self.assertRaises(ValueError):
                R.build_runner(role, "/tmp/none", "/enzo", 8, None, self.SIZES, 3, None, "",
                               write_check="fletcher32")
        for extra in (["--build", "patched"],                                  # no write check
                      ["--build", "unpatched", "--write-check", "fletcher32"],
                      ["--build", "patched", "--write-check", "readback", "--readback-approved", "x"],
                      ["--build", "unpatched", "--write-check", "readback"]):  # no approval
            with self.assertRaises(SystemExit):
                R.main(["T3"] + extra + base + ["--schema", "/x.json"])

    def test_cli_needs_frozen_schema_for_this_build_and_role(self):
        from experiments.stg04_3d.t1 import run as t1run
        with tempfile.TemporaryDirectory() as d:
            binary = os.path.join(d, "enzo.exe")
            with open(binary, "w") as f:
                f.write("enzo")
            sha = t1run.sha256(binary)
            base = ["T3", "--binary", binary, "--binary-sha256", sha, "--build", "patched",
                    "--write-check", "fletcher32", "--ranks", "8", "--phases", "{}",
                    "--sizes", "{}", "--cycle-min-s", "1", "--cycle-max-s", "2",
                    "--gas-state", "{}", "--ics", d]
            with self.assertRaises(SystemExit):
                R.main(base)                                           # no --schema at all
            p = enzo_like_dump(d, 3, 40, 61.0)
            for build, role in ((sha, "T2"), ("other", "T3")):
                fz = ev.freeze_schema(FAKE_H5PY, p, build, role)
                with open(os.path.join(d, "s.json"), "w") as f:
                    json.dump(fz, f)
                with self.assertRaises(SystemExit) as cm:
                    R.main(base + ["--schema", os.path.join(d, "s.json")])
                self.assertIn("frozen schema", str(cm.exception.code))

    def test_freeze_refuses_disagreeing_size(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0, grids=((1, (4, 3, 2), 0),))
            fz = ev.freeze_schema(FAKE_H5PY, p, "b", "T3")             # no particles here
            self.assertEqual(fz["type_itemsize"], 8)
            self.assertIn("declared only", fz["source"]["type_itemsize"])
            with self.assertRaises(ValueError):
                ev.freeze_schema(FAKE_H5PY, p, "b", "T3", declared=dict(ev.BUILD_SIZES, field_itemsize=4))


if __name__ == "__main__":
    unittest.main()
