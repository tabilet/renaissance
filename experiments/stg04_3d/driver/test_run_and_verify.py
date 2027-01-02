"""The real-dump verifier and the run script on stand-ins: OutputLog, the hierarchy's files, a
full read through a fake h5py that raises where a checksum would, the digest sidecar format the
patch writes, Enzo's own load in a scratch directory that is removed, the ledger kept on disk,
T3's gate, and T3 end to end: one chunk, its dump verified, nothing released, the record's
basis; T2, T2b and the main run refused."""
import json
import shutil
import os
import tempfile
import types
import unittest

import numpy as np

from unittest import mock
from experiments.stg04_3d.driver import chain, enzo_chunk as ec, enzo_output as eo, enzo_verify as ev, gates
from experiments.stg04_3d.driver import run as R
from experiments.stg04_3d.driver import reload_compare as rc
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
        a = np.asarray(self.spec["data"], self.dtype).reshape(self.shape)
        return a[()] if k == () else a[k]


def ix(data, dtype="i8"):
    return {"shape": [len(data)], "dtype": dtype, "fletcher32": True, "data": data}


def fl(data):
    return {"shape": [len(data)], "dtype": "f8", "fletcher32": True, "data": data}


def rewrite(path, *edits):
    with open(path) as f:
        text = f.read()
    for old, new in edits:
        assert old in text, old
        text = text.replace(old, new, 1)
    with open(path, "w") as f:
        f.write(text)


def set_pointers(stem, lines):
    with open(stem + ".hierarchy") as f:
        kept = [l for l in f if not l.strip().startswith("Pointer")]
    with open(stem + ".hierarchy", "w") as f:
        f.write("".join(kept) + "".join(f"Pointer: {l}\n" for l in lines))


def cmp(d, a, b, schema_kw=None, scratch=None, **kw):
    kw.setdefault("limits", rc.Limits(reserve_bytes=0))
    if kw["limits"] is None:
        kw["limits"] = rc.Limits(reserve_bytes=0)
    return ev.compare_states(FAKE_H5PY, a, b, schema_kw=schema_kw or {},
                             scratch=scratch or os.path.join(d, "cmp"), **kw)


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
                f"CosmologyCurrentRedshift    = {z}\n"
                + "".join(f"{k} = {v}\n" for k, v in ec.OUTPUT_LAYOUT.items()) + "GlobalDir = .\n"
                + "".join(f"{k} = 0\n" for k in ec.OUTPUT_MODES_OFF + ec.ORDER_OFF)
                + "RestartDumpNumber = 0\n" +
                f"NumberOfParticleAttributes = 3\n"
                f"DataLabel[0] = {FIELDS[0]}\nDataLabel[1] = {FIELDS[1]}\n"
                f"BoundaryConditionName = {dirname}{number:04d}/{base}.boundary\n"
                f"Stg04CheckpointPhase = {phase}\nStg04CheckpointReason = {3 if phase == 1 else 0}\n"
                f"DataDumpNumber = {number + 1}\n")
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
            self.assertEqual(ev.compare_dumps(FAKE_H5PY, a, b, schema_kw={}), [])
            c = enzo_like_dump(d, 1, 90, 30.0, name="RedshiftOutput", dirname="RD", flagged=())
            self.assertTrue(ev.compare_dumps(FAKE_H5PY, a, c, schema_kw={}))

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
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0, extra={"Grid00000001/particle_index": ix([5, 5, 6])})
            self.assertEqual(cmp(d, a, a), [])                       # types 1, 3, 3: no repeat
            b = enzo_like_dump(d, 2, 90, 30.0, extra={"Grid00000001/particle_index": ix([5, 6, 6])})
            self.assertTrue(any("repeats particle identities" in x for x in cmp(d, b, b)))
            c = enzo_like_dump(d, 3, 90, 30.0, extra={"Grid00000001/particle_mass": fl([0.5, 0.5])})
            self.assertTrue(any("particle_mass: shape" in x for x in cmp(d, a, c)))
            e = enzo_like_dump(d, 4, 90, 30.0, drop=["Grid00000001/particle_position_x"])
            self.assertTrue(any("particle_position_x missing" in x for x in cmp(d, e, e)))
            f_ = enzo_like_dump(d, 5, 90, 30.0, grids=((1, (4, 3, 2), 3), (2, (4, 3, 2), 0)))
            rewrite(f_ + ".hierarchy", ("GridLeftEdge = 0.2 0 0", "GridLeftEdge = 0.1 0 0"),
                    ("GridRightEdge = 0.7 1 1", "GridRightEdge = 0.6 1 1"))
            self.assertTrue(any("same bounds" in x for x in cmp(d, f_, f_)))

    def test_the_comparison_is_bounded_and_catches_one_ulp(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0)
            b = enzo_like_dump(d, 2, 90, 30.0)
            c = enzo_like_dump(d, 3, 90, 30.0, extra={"Grid00000001/particle_mass": fl(
                [0.5, 0.5, 0.5000000000000001])})
            sc = os.path.join(d, "scratch")
            tiny = rc.Limits(slice_rows=1, buckets=4, bucket_bytes=10 ** 6, reserve_bytes=0)
            for lim in (None, tiny):
                self.assertEqual(cmp(d, a, b, limits=lim, scratch=sc), [])
                self.assertTrue(any("particle values differ by ID" in x
                                    for x in cmp(d, a, c, limits=lim, scratch=sc)))
            self.assertEqual(os.listdir(sc), [])                        # its scratch is removed
            rec = {}
            cmp(d, a, b, record=rec, scratch=sc)
            self.assertIn("scratch_needed_bytes", rec)
            self.assertEqual(len(rec["particles"]), 2)

    def test_limits_refuse_before_or_while_comparing(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0)
            self.assertTrue(any("row limit" in x for x in cmp(d, a, a, limits=rc.Limits(rows=2))))
            self.assertTrue(any("bytes free in scratch" in x
                                for x in cmp(d, a, a, free_bytes=lambda p: 10)))
            self.assertTrue(any("deadline passed" in x
                                for x in cmp(d, a, a, deadline=5.0, clock=lambda: 6.0)))
            many = enzo_like_dump(d, 2, 90, 30.0, grids=((1, (4, 3, 2), 40),),
                                  extra={"Grid00000001/particle_index": ix([7] * 40),
                                         "Grid00000001/particle_type": ix([3] * 40, ">i8")})
            small = rc.Limits(buckets=2, bucket_bytes=200, split_depth=1, reserve_bytes=0)
            out = cmp(d, many, many, limits=small)
            self.assertTrue(any("over the 200-byte cap" in x for x in out), out)
            split = rc.Limits(slice_rows=7, buckets=4, bucket_bytes=1500, split_depth=2, reserve_bytes=0)
            self.assertEqual(cmp(d, a, a, limits=split), [])               # splits, then equal
            c = enzo_like_dump(d, 3, 90, 30.0, extra={"Grid00000001/particle_mass": fl(
                [0.5, 0.5, 0.5000000000000001])})
            tiny_split = rc.Limits(slice_rows=1, buckets=2, bucket_bytes=150, split_depth=3, reserve_bytes=0)
            self.assertTrue(any("particle values differ by ID" in x for x in cmp(d, a, c, limits=tiny_split)))
            ok = rc.Limits(buckets=2, bucket_bytes=1 << 20, reserve_bytes=0)
            self.assertTrue(any("repeats particle identities (type, ID): 39" in x
                                for x in cmp(d, many, many, limits=ok)))

    def test_strided_ids_spread_over_buckets(self):
        ids = np.arange(0, 64 * 4096, 64)
        b = rc.bucket_of(np.full(len(ids), 3), ids, 0, 64)
        self.assertEqual(len(np.unique(b)), 64)
        self.assertLess(np.bincount(b).max(), 2 * len(ids) / 64)

    def test_one_schema_contract_on_both_sides(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0)
            no_mass = enzo_like_dump(d, 2, 90, 30.0, drop=["Grid00000001/particle_mass"])
            self.assertTrue(any("particle_mass missing" in x for x in cmp(d, a, no_mass)))
            no_vel = enzo_like_dump(d, 3, 90, 30.0, drop=["Grid00000001/particle_velocity_y"])
            self.assertTrue(any("particle_velocity_y missing" in x for x in cmp(d, no_vel, a)))
            no_attr = enzo_like_dump(d, 4, 90, 30.0, drop=["Grid00000001/metallicity_fraction"])
            self.assertTrue(any("metallicity_fraction missing" in x for x in cmp(d, a, no_attr)))
            extra = enzo_like_dump(d, 5, 90, 30.0, extra={"Grid00000001/particle_spin": fl([0.0] * 3)})
            self.assertTrue(any("particle_spin is not in the schema" in x for x in cmp(d, a, extra)))
            float_id = enzo_like_dump(d, 6, 90, 30.0, extra={"Grid00000001/particle_index": {
                "shape": [3], "dtype": "f8", "data": [100.0, 101.0, 102.0]}})
            self.assertTrue(any("particle_index: kind f" in x for x in cmp(d, a, float_id)))
            two_d = enzo_like_dump(d, 7, 90, 30.0, extra={"Grid00000001/particle_mass": {
                "shape": [3, 1], "dtype": "f8", "data": [0.5] * 3}})
            self.assertTrue(any("particle_mass: shape (3, 1)" in x for x in cmp(d, a, two_d)))
            # exact dtype from the frozen witness: particle_type is stored big-endian
            self.assertEqual(cmp(d, a, a, schema_kw={"dtypes": (("particle_type", ">i8"),)}), [])
            self.assertTrue(any("particle_type: dtype >i8, expected <i8" in x
                                for x in cmp(d, a, a, schema_kw={"dtypes": (("particle_type", "<i8"),)})))
            stray = enzo_like_dump(d, 8, 90, 30.0, extra={"Grid00000002/particle_mass": fl([])})
            self.assertTrue(any("has no particles but holds particle_mass" in x for x in cmp(d, a, stray)))

    def test_owner_change_fails_and_reorder_passes(self):
        two = ((1, (4, 3, 2), 3), (2, (2, 2, 2), 1))
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0, grids=two)              # IDs 100-102 and 103
            moved = enzo_like_dump(d, 2, 90, 30.0, grids=two, extra={
                "Grid00000001/particle_index": ix([100, 101, 103]),
                "Grid00000002/particle_index": ix([102]),
                "Grid00000001/particle_type": ix([1, 3, 1], ">i8"),
                "Grid00000002/particle_type": ix([3], ">i8")})
            base = enzo_like_dump(d, 3, 90, 30.0, grids=two, extra={
                "Grid00000001/particle_type": ix([1, 3, 1], ">i8"),
                "Grid00000002/particle_type": ix([3], ">i8"),
                "Grid00000001/particle_index": ix([100, 101, 102]),
                "Grid00000002/particle_index": ix([103])})
            self.assertTrue(any("particle values differ by ID" in x for x in cmp(d, base, moved)))
            # the same particles in another order, flags (a non-prefix attribute) included
            shuffled = enzo_like_dump(d, 4, 90, 30.0, grids=two, extra={
                "Grid00000001/particle_index": ix([102, 100, 101]),
                "Grid00000001/particle_type": ix([3, 1, 3], ">i8"),
                "Grid00000001/creation_time": fl([-99999.0, -99999.0, 1.0])})
            self.assertEqual(cmp(d, a, shuffled), [])

    def test_tree_is_walked_from_its_one_head(self):
        # Dots' 23:33 UTC review, item 1: a disconnected child cycle must not pass
        three = ((1, (4, 3, 2), 3), (2, (2, 2, 2), 0), (3, (2, 2, 2), 0))
        cases = {
            "child cycle": ["Grid[1]->NextGridThisLevel = 0", "Grid[2]->NextGridThisLevel = 0",
                            "Grid[3]->NextGridThisLevel = 0", "Grid[2]->NextGridNextLevel = 3",
                            "Grid[3]->NextGridNextLevel = 2"],
            "mixed cycle": ["Grid[1]->NextGridThisLevel = 0", "Grid[2]->NextGridThisLevel = 3",
                            "Grid[3]->NextGridNextLevel = 2"],
        }
        with tempfile.TemporaryDirectory() as d:
            for n, (what, ptrs) in enumerate(sorted(cases.items()), start=1):
                p = enzo_like_dump(d, n, 90, 30.0, grids=three)
                set_pointers(p, ptrs)
                out = cmp(d, p, p)
                self.assertTrue(any("not reached" in x for x in out), (what, out))
                self.assertTrue(any("loop" in x for x in out), (what, out))
            ok = enzo_like_dump(d, 9, 90, 30.0, grids=three)          # 2 and 3 children of 1
            set_pointers(ok, ["Grid[1]->NextGridThisLevel = 0", "Grid[1]->NextGridNextLevel = 2",
                              "Grid[2]->NextGridThisLevel = 3", "Grid[3]->NextGridThisLevel = 0"])
            self.assertEqual(cmp(d, ok, ok), [])
            spaced = enzo_like_dump(d, 10, 90, 30.0, grids=three)     # leading spaces still count
            rewrite(spaced + ".hierarchy", ("Pointer: Grid[3]", "   Pointer: Grid[3]"))
            self.assertEqual(cmp(d, spaced, spaced), [])
            rewrite(spaced + ".hierarchy", ("   Pointer: Grid[3]->NextGridThisLevel = 0",
                                            "   Pointer: Grid[3]->NextGridThisLevel = 0\n Pointer: Grid[3]->NextGridThisLevel = 0"))
            self.assertTrue(any("given twice" in x for x in cmp(d, spaced, spaced)))
            no_count = enzo_like_dump(d, 11, 90, 30.0, grids=three)
            rewrite(no_count + ".hierarchy", ("NumberOfParticles = 0\n", ""))
            self.assertTrue(any("lacks NumberOfParticles" in x for x in cmp(d, no_count, no_count)))

    def test_deep_splits_succeed_and_exhausted_splits_clean_up(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0, grids=((1, (4, 3, 2), 60),))
            sc = os.path.join(d, "s")
            deep = rc.Limits(slice_rows=5, buckets=4, bucket_bytes=400, split_depth=6, reserve_bytes=0)
            rec = {}
            self.assertEqual(cmp(d, a, a, limits=deep, scratch=sc, record=rec), [])
            self.assertGreaterEqual(rec["particles"][0]["deepest_split"], 2)
            self.assertEqual(os.listdir(sc), [])
            short = rc.Limits(slice_rows=5, buckets=2, bucket_bytes=200, split_depth=1, reserve_bytes=0)
            out = cmp(d, a, a, limits=short, scratch=sc)
            self.assertTrue(any("after 1 splits" in x for x in out), out)
            self.assertEqual(os.listdir(sc), [])                          # cleaned after refusal

    def test_every_phase_is_inside_the_deadline_and_the_reserve(self):
        gas = ((1, (4, 3, 2), 0), (2, (2, 2, 2), 0))
        with tempfile.TemporaryDirectory() as d:
            g = enzo_like_dump(d, 1, 90, 30.0, grids=gas)
            self.assertEqual(cmp(d, g, g), [])
            calls = []

            def late(after):
                def clock():
                    calls.append(1)
                    return 0.0 if len(calls) <= after else 10.0
                return clock
            for after in (0, 1, 3):                          # in the fields, or at the verdict
                calls.clear()
                out = cmp(d, g, g, deadline=5.0, clock=late(after))
                self.assertTrue(any("deadline passed" in x for x in out), (after, out))
            a = enzo_like_dump(d, 2, 90, 30.0)
            frees = []

            def shrinking(p):
                frees.append(1)
                return 10 ** 9 if len(frees) <= 2 else 100     # room at the start, not later
            lim = rc.Limits(slice_rows=1, buckets=2, reserve_bytes=1000)
            out = cmp(d, a, a, limits=lim, free_bytes=shrinking)
            self.assertTrue(any("reserve" in x for x in out), out)
            out = ev.compare_dumps(FAKE_H5PY, g, g, schema_kw={}, scratch=os.path.join(d, "c"),
                                   limits=rc.Limits(reserve_bytes=0), deadline=5.0, clock=late(10 ** 6))
            self.assertEqual(out, [])

    def test_a_deadline_passed_only_in_the_final_rehash_fails(self):
        # Dots' 00:08 UTC review, item 3: no late success
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            n = [0]

            def counting():
                n[0] += 1
                return 0.0
            ok, rec = ev.restart_check("/enzo", 8, p, os.path.join(d, "s"), FakeRestart(), FAKE_H5PY,
                                       free_bytes=lambda q: 1 << 40, deadline=lambda: 5.0,
                                       clock=counting, schema_kw={})
            self.assertTrue(ok, rec)
            last = n[0]
            n[0] = 0

            def late():
                n[0] += 1
                return 0.0 if n[0] < last else 10.0       # only the very last look is late
            ok, rec = ev.restart_check("/enzo", 8, p, os.path.join(d, "s2"), FakeRestart(), FAKE_H5PY,
                                       free_bytes=lambda q: 1 << 40, deadline=lambda: 5.0,
                                       clock=late, schema_kw={})
            self.assertFalse(ok)
            self.assertTrue(any("at the end of the restart check" in x for x in rec["problems"]), rec)
            self.assertTrue(os.path.exists(os.path.join(rec["dir"], "report.json")))   # evidence kept

    def test_every_bucket_and_split_slice_is_guarded(self):
        with tempfile.TemporaryDirectory() as d:
            dt = np.dtype(rc.KEY_DTYPE + [("particle_mass", "<f8")])
            rows = np.zeros(40, dt)
            rows["i"] = np.arange(40)
            path = os.path.join(d, "b000")
            rows.tofile(path)
            lim = rc.Limits(slice_rows=4, buckets=2, bucket_bytes=100, split_depth=3, reserve_bytes=10)
            late = rc.Guard(lim, deadline=5.0, clock=lambda: 10.0)
            with self.assertRaises(rc.Refused):              # a leaf, past the deadline
                rc._digest(path, rows.nbytes, dt, 3, rc.Limits(bucket_bytes=1 << 20), late, {})
            looks = []

            def drops(q):
                looks.append(q)
                return 10 ** 9 if len(looks) == 1 else 5      # room to start the split, then none
            g = rc.Guard(lim, free_bytes=drops, scratch=d)
            with self.assertRaisesRegex(rc.Refused, "reserve"):
                rc._digest(path, rows.nbytes, dt, 1, lim, g, {})
            self.assertGreaterEqual(len(looks), 2)

    def test_the_source_tree_is_checked_before_enzo_starts(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            rewrite(p + ".hierarchy", ("Grid[2]->NextGridThisLevel = 0", "Grid[2]->NextGridThisLevel = 1"))
            ex = FakeRestart()
            v = verifier(d, ex=ex)(p) if "ex" in verifier.__code__.co_varnames else None
            if v is None:
                v = ev.make_verifier(FAKE_H5PY, lambda q: d, "/enzo", 8, os.path.join(d, "ev"), ex,
                                     mode="fletcher32")(p)
            self.assertFalse(v)
            self.assertTrue(any(x.startswith("hierarchy:") for x in v.problems), v.problems)
            self.assertEqual(ex.calls, [])

    def test_a_witness_without_mixed_occupancy_cannot_seal_extras(self):
        with tempfile.TemporaryDirectory() as d:
            full = ((1, (4, 3, 2), 3), (2, (2, 2, 2), 2))
            p = enzo_like_dump(d, 1, 90, 30.0, grids=full, extra={
                "Grid00000001/Temperature": {"shape": [2, 3, 4], "dtype": "f8", "data": [1.0] * 24},
                "Grid00000002/Temperature": {"shape": [2, 2, 2], "dtype": "f8", "data": [1.0] * 8}})
            with self.assertRaisesRegex(ValueError, "mixed witness"):
                ev.freeze_schema(FAKE_H5PY, p, "b", "r")
            q = enzo_like_dump(d, 2, 90, 30.0, grids=full)           # no extras: nothing to place
            ev.freeze_schema(FAKE_H5PY, q, "b", "r")

    def test_the_seal_is_the_raw_label_list(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0)
            fz = ev.freeze_schema(FAKE_H5PY, a, "b", "r", required_fields=("Density",))
            self.assertEqual(fz["fields"], list(FIELDS))
            kw = ev.load_schema(json.loads(json.dumps(fz)), "b", "r")
            self.assertEqual(cmp(d, a, a, schema_kw=kw), [])

    def test_malformed_metadata_is_refused_before_it_is_read(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0, extra={"Grid00000001/particle_mass": {
                "shape": [5], "dtype": "f8", "data": [0.5] * 5, "bad": True}})
            v = verifier(d)(p)
            self.assertTrue(any("particle_mass: shape (5,)" in x for x in v.problems))
            self.assertFalse(any("filter returned failure" in x for x in v.problems))

    def test_the_sealed_schema_binds_both_dumps(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 1, 90, 30.0, extra={
                "Grid00000001/Temperature": {"shape": [2, 3, 4], "dtype": "f8", "data": [1.0] * 24},
                "Grid00000002/Temperature": {"shape": [2, 2, 2], "dtype": "f8", "data": [1.0] * 8}})
            fz = ev.freeze_schema(FAKE_H5PY, a, "b", "r")
            kw = ev.load_schema(json.loads(json.dumps(fz)), "b", "r")
            self.assertEqual(cmp(d, a, a, schema_kw=kw), [])
            no_t = enzo_like_dump(d, 2, 90, 30.0, extra={
                "Grid00000001/Temperature": {"shape": [2, 3, 4], "dtype": "f8", "data": [1.0] * 24}})
            self.assertTrue(any("extra Temperature missing" in x for x in cmp(d, a, no_t, schema_kw=kw)))
            self.assertFalse(verifier(d, schema_kw=kw)(no_t))              # the source check too
            other = enzo_like_dump(d, 3, 90, 30.0)
            rewrite(other, ("NumberOfParticleAttributes = 3", "NumberOfParticleAttributes = 2"))
            self.assertTrue(any("schema:" in x and "attributes" in x for x in cmp(d, a, other, schema_kw=kw)))
            fields_ = enzo_like_dump(d, 4, 90, 30.0)
            rewrite(fields_, ("DataLabel[1]", "DataLabel[2]"))
            rewrite(fields_, ("DataLabel[0] = ", "DataLabel[1] = Pressure\nDataLabel[0] = "))
            self.assertTrue(any("schema:" in x and "fields" in x for x in cmp(d, a, fields_, schema_kw=kw)))
            amb = dict(fz, kinds=dict(fz["kinds"], particle_mass=["<f8", ">f8"]))
            with self.assertRaises(ValueError):
                ev.load_schema(amb, "b", "r")

    def test_state_includes_bounds_and_tree(self):
        with tempfile.TemporaryDirectory() as d:
            a = enzo_like_dump(d, 5, 90, 30.0)
            b = enzo_like_dump(d, 0, 90, 30.0, name="RedshiftOutput", dirname="RD")
            with open(b + ".hierarchy") as f:
                text = f.read()
            with open(b + ".hierarchy", "w") as f:
                f.write(text.replace("GridLeftEdge = 0.1 0 0", "GridLeftEdge = 0.15 0 0"))
            self.assertTrue(any("bounds" in x for x in ev.compare_dumps(FAKE_H5PY, a, b, schema_kw={})))
            with open(b + ".hierarchy", "w") as f:
                f.write(text.replace("Grid[1]->NextGridThisLevel = 2", "Grid[1]->NextGridThisLevel = 0", 1))
            self.assertTrue(any("hierarchy" in x for x in ev.compare_dumps(FAKE_H5PY, a, b, schema_kw={})))

    def test_strict_tree(self):
        three = ((1, (4, 3, 2), 3), (2, (2, 2, 2), 0), (3, (2, 2, 2), 0))
        cases = {
            "loop": ("Grid[3]->NextGridThisLevel = 0", "Grid[3]->NextGridThisLevel = 1"),
            "pointed to 2 times": ("Grid[3]->NextGridThisLevel = 0",
                                   "Grid[3]->NextGridThisLevel = 0\nPointer: Grid[1]->NextGridNextLevel = 3"),
            "not in the hierarchy": ("Grid[3]->NextGridThisLevel = 0", "Grid[3]->NextGridThisLevel = 9"),
            "given twice": ("Grid[3]->NextGridThisLevel = 0",
                            "Grid[3]->NextGridThisLevel = 0\nPointer: Grid[3]->NextGridThisLevel = 0"),
            "malformed pointer": ("Grid[3]->NextGridThisLevel = 0", "Grid[3]->NextGridThisLevel = x"),
            "not reached": ("Grid[2]->NextGridThisLevel = 3", "Grid[2]->NextGridThisLevel = 0"),
        }
        with tempfile.TemporaryDirectory() as d:
            good = enzo_like_dump(d, 1, 90, 30.0, grids=three)
            self.assertEqual(cmp(d, good, good), [])
            for n, (what, edit) in enumerate(sorted(cases.items()), start=2):
                bad = enzo_like_dump(d, n, 90, 30.0, grids=three)
                rewrite(bad + ".hierarchy", edit)
                out = cmp(d, bad, bad)                                   # equal and malformed
                self.assertTrue(any(what in x for x in out), (what, out))
            child = enzo_like_dump(d, 20, 90, 30.0, grids=three)          # 3 a child of 2
            rewrite(child + ".hierarchy", ("Grid[2]->NextGridThisLevel = 3", "Grid[2]->NextGridThisLevel = 0"),
                    ("Grid[3]->NextGridThisLevel = 0",
                     "Grid[3]->NextGridThisLevel = 0\nPointer: Grid[2]->NextGridNextLevel = 3"))
            self.assertEqual(cmp(d, child, child), [])
            self.assertTrue(any("tree differs" in x for x in cmp(d, good, child)))

    def test_reload_time_taken_again_after_setup(self):
        with tempfile.TemporaryDirectory() as d:
            p = enzo_like_dump(d, 3, 40, 61.0)
            t = [900.0]

            calls = []

            def free(path):
                if not calls:
                    t[0] += 50.0                                   # setup takes time
                calls.append(path)
                return 1 << 40
            ex = FakeRestart()
            ok, rec = ev.restart_check("/enzo", 8, p, os.path.join(d, "s"), ex, FAKE_H5PY,
                                       free_bytes=free, deadline=lambda: 1000.0,
                                       clock=lambda: t[0], schema_kw={})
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


GiB = 2 ** 30


def t3_memory(**kw):
    """A sealed memory plan as T3 would carry it (synthetic figures), with fresh host readings."""
    p = {"ranks": 8, "root_rank": 0, "parallel_root_grid_io": True, "combined_cells": 0,
         "binary_sha256": "e" * 64,
         "baryon_fields": 15, "attributes": 1, "new_and_old": True, "derived_output_fields": 0,
         "write_scratch_bytes": 0, "running": [1.5 * GiB] * 8, "running_source": "allowance",
         "largest_grid_particles": [2 * 256 ** 3 // 8] * 8, "largest_grid_cells": [134 ** 3] * 8,
         "ram_bytes": 22 * GiB, "others_bytes": 2 * GiB}
    p.update(kw)
    return lambda: p


class T3(unittest.TestCase):
    def tearDown(self):
        R.close_admitted()                               # no admitted run outlives its test

    SIZES = gates.Sizes(transient=1.0, retained=1.0)

    def _run(self, measure, chunks, write_check="fletcher32", memory=None, **kw):
        R.close_admitted()                               # each call is a new controller
        with tempfile.TemporaryDirectory() as out:
            ics = out + "-ics"                       # beside the run directory, not inside it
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
                t[0] += 3.0                   # every look at the clock takes time
                return t[0]
            runner, ctx = R.build_runner("T3", out, "/enzo", 8, ph, self.SIZES, 3, ex, text,
                                         measure=measure, clock=clock, ic_dir=ics, h5py=FAKE_H5PY,
                                         write_check=write_check, free_bytes=lambda p: 10 ** 12,
                                         binary_sha256="e" * 64, fixture=True,
                                         memory_plan=memory or t3_memory(), **kw)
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
        # the kept checkpoint is sealed for any later restart, and the wiring requires the check
        self.assertEqual(list(runner.seals), [final])
        self.assertTrue(ctx["adapter"].require_seal and runner.check_seal and runner.seal)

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

    def test_memory_gate_stops_before_launch(self):
        # the real pre-launch path: a plan over 85% of RAM pauses the run before Enzo starts
        final, why, ctx = self._run(lambda p: 1000.0, [[(1, 50, 150.0)]],
                                    memory=t3_memory(running=[2.5 * GiB] * 8))
        self.assertIsNone(final)
        self.assertIn("memory budget", why)
        self.assertEqual(ctx["adapter"].budgets, [])                   # never invoked
        final, why, ctx = self._run(lambda p: 1000.0, [[(1, 50, 150.0)]],
                                    memory=t3_memory(running=[1.5 * GiB] * 7))
        self.assertIn("one entry per rank", why)
        with self.assertRaises(ValueError):                             # bound to the launched file
            self._run(lambda p: 1000.0, [[(1, 50, 150.0)]],
                      memory=t3_memory(parallel_root_grid_io=False, tiles=[[0, 10, 10]], combined_cells=10))
        with self.assertRaises(ValueError):          # a one-rank plan for an eight-rank launch
            self._run(lambda p: 1000.0, [[(1, 50, 150.0)]],
                      memory=t3_memory(ranks=1, running=[1.5 * GiB], largest_grid_particles=[10],
                                       largest_grid_cells=[10]))
        with self.assertRaises(ValueError):          # another build
            self._run(lambda p: 1000.0, [[(1, 50, 150.0)]], memory=t3_memory(binary_sha256="f" * 64))

    def test_a_restarted_driver_after_a_failed_first_launch_needs_measured_peaks(self):
        # the first launch may use the allowance; once an attempt exists on disk, a new driver
        # process (a fresh runner from the journal) may not (Dots' 13:02 UTC review)
        from experiments.stg04_3d.driver.segment1 import Segment1Runner
        with tempfile.TemporaryDirectory() as out:
            ics = out + "-ics"                       # beside the run directory, not inside it
            os.makedirs(ics)
            open(os.path.join(ics, "GridDensity"), "w").close()
            calls = []

            def crash(argv, cwd, timeout=None, on_start=None):
                calls.append(cwd)
                return 1
            text = R.enzo_text_for("T3", "fletcher32", gas_state={"T": 400.0, "x_e": 2e-4, "x_h2": 5e-7})
            ph = eo.Phases(300.0, 30.0, 10.0, 60.0, 120.0)
            t = [0.0]

            def clock():
                t[0] += 3.0
                return t[0]

            def build():
                return R.build_runner("T3", out, "/enzo", 8, ph, self.SIZES, 3, crash, text,
                                      measure=lambda p: 1000.0, clock=clock, ic_dir=ics,
                                      h5py=FAKE_H5PY, write_check="fletcher32",
                                      free_bytes=lambda p: 10 ** 12, binary_sha256="e" * 64,
                                      memory_plan=t3_memory(), fixture=True)
            runner, ctx = build()
            with self.assertRaises(chain.Failure):
                runner.write()
            self.assertEqual(len(calls), 1)
            R.close_run(ctx)                               # the first controller ends
            runner, ctx = build()                          # a new process, same disk
            self.assertIsNone(runner.resume)
            with self.assertRaises(chain.StopRun) as e:
                runner.write()
            self.assertIn("measured peaks", str(e.exception))
            self.assertEqual(len(calls), 1)                # nothing launched the second time

    def test_cli_refusals(self):
        base = ["--binary", "x", "--binary-sha256", "y", "--ranks", "8", "--phases", "{}",
                "--sizes", "{}", "--cycle-min-s", "1", "--cycle-max-s", "2", "--gas-state", "{}",
                "--ics", "/x", "--memory-plan", "/x.json", "--memory-plan-sha256", "0" * 64]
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
                    "--gas-state", "{}", "--ics", d, "--memory-plan", os.path.join(d, "m.json"),
                    "--memory-plan-sha256", "0" * 64]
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


class Segment2Wiring(unittest.TestCase):
    """run.build_segment2 with the real verifier and comparator on synthetic Enzo-shaped dumps
    (labelled as such), the real adapter, seals, journal and keyed ledger."""
    BODY = {"format": 1, "run": "T2", "option": "-", "combination": "-",
            "saves": [{"i": 0, "kind": "transition", "k": 0, "t_myr": "-", "z": "30"},
                      {"i": 1, "kind": "transient", "k": 1, "t_myr": "-", "z": "28.000000"},
                      {"i": 2, "kind": "transient", "k": 2, "t_myr": "-", "z": "26.000000"}]}
    PH = eo.Phases(300.0, 30.0, 10.0, 60.0, 120.0)

    def setUp(self):
        from experiments.stg04_3d.driver import sample_schedule as ss
        self.sched = dict(self.BODY, digest=ss._digest(self.BODY))
        self.out = tempfile.mkdtemp()
        self.binary = os.path.join(self.out, "enzo.exe")
        with open(self.binary, "w") as f:
            f.write("a build")
        self.B = ec.sha256(self.binary)
        self.root = os.path.join(self.out, "segment1")
        att = os.path.join(self.root, "attempt-001")
        os.makedirs(att)
        p = enzo_like_dump(att, 0, 95, 30.0, name="RedshiftOutput", dirname="RD", time_=10.0)
        self._native(p, 1, "30", 10.0)
        from experiments.stg04_3d.driver import dump_seal as ds
        self.d0 = ds.seal(self.root, p, self.B, ec.hashes(p))
        self.src = os.path.relpath(p, self.root)
        self.restart = FakeRestart()
        self.launches = []
        self.peer = None                 # None, "equal" or "different": a DD at the sample's cycle
        self.now = [1.0e6]
        self.advance = 0.0               # seconds a launch takes on the injected clock

    def tearDown(self):
        self.end_runs()
        R.close_admitted()                               # no admitted run outlives its test
        for dp, dn, fn in os.walk(self.out):
            for x in dn + fn:
                os.chmod(os.path.join(dp, x), 0o755)
        shutil.rmtree(self.out)

    @staticmethod
    def _native(p, reason, stop_z, stop_t):
        with open(p) as f:
            text = f.read()
        with open(p, "w") as f:
            f.write(ec.set_params(text, {"Stg04CheckpointReason": str(reason), "StopTime": repr(stop_t),
                                         "CosmologyFinalRedshift": stop_z, "ParallelRootGridIO": "1"}))

    def ex(self, argv, cwd, timeout=None, on_start=None):
        if "restart-check" in cwd:
            return self.restart(argv, cwd, timeout)
        prm = ec.read_params(os.path.join(cwd, argv[argv.index("-r") + 1]))
        self.launches.append(prm)
        self.now[0] += self.advance
        z = prm["CosmologyFinalRedshift"]
        i = int(next(k for k in prm if k.startswith("CosmologyOutputRedshift["))[24:-1])
        c0, t0 = int(prm["InitialCycleNumber"]), float(prm["InitialTime"])
        T = t0 + 2.0
        p = enzo_like_dump(cwd, i, c0 + 4, float(z), name="RedshiftOutput", dirname="RD", time_=T)
        self._native(p, 1, z, T)
        if self.peer:
            q = enzo_like_dump(cwd, 40 + i, c0 + 4, float(z), name="DD", dirname="DD", time_=T,
                               extra=None if self.peer == "equal" else
                               {"Grid00000001/Density": {"shape": [2, 3, 4], "dtype": "f8", "fletcher32": True,
                                                         "data": [9.0] * 24}})
            self._native(q, 3, z, T)
        return 0

    def plan(self, **kw):
        GiB = 2 ** 30
        base = {"ranks": 8, "root_rank": 0, "parallel_root_grid_io": True, "combined_cells": 0,
                "binary_sha256": self.B, "baryon_fields": 15, "attributes": 3, "new_and_old": True,
                "derived_output_fields": 0, "write_scratch_bytes": 0, "running": [GiB] * 8,
                "largest_grid_particles": [1000] * 8, "largest_grid_cells": [1000] * 8,
                "ram_bytes": 22 * GiB, "others_bytes": GiB}
        measured = {"binary_sha256": self.B, "ranks": 8, "plan": dict(base, running_source="allowance"),
                    "record_sha256": "c" * 64, "write_high_water_bytes": 1000}
        p = dict(base, running_source="measured", measured=measured)
        p.update(kw)
        return lambda: p

    def build(self, **kw):
        args = dict(write_check="fletcher32", memory_plan=self.plan(), sizes=gates.Sizes(transient=1.0, retained=1.0),
                    binary_sha256=self.B, measure=lambda p: 1000.0, h5py=FAKE_H5PY, fixture=True,
                    free_bytes=lambda p: 10 ** 12, phases=self.PH, clock=lambda: self.now[0])
        args.update(kw)
        self.end_runs()                                   # a new controller: the earlier one has ended
        built = R.build_segment2("T2", self.out, self.binary, args.pop("ranks", 8), self.sched,
                                 {"path": self.src, "digest": self.d0, "cycle": 95, "time": "10.0"},
                                 self.ex, **args)
        self.__dict__.setdefault("_ctxs", []).append(built[1])
        return built

    def end_runs(self):
        for c in self.__dict__.pop("_ctxs", []):
            R.close_run(c)

    def test_two_saves_unpinned_with_the_real_verifier_then_complete(self):
        runner, ctx = self.build()
        done = R.run_segment2(runner)
        self.assertEqual([x["i"] for x in done], [0, 1, 2])
        lines = [json.loads(x) for x in open(ctx["log"])]
        budgets = [x for x in lines if x["kind"] == "stop_budget"]
        self.assertEqual(len(budgets), 2)
        self.assertTrue(all(b["basis"] != "pinned" and 0 < b["stop_s"] < b["interval_s"] for b in budgets))
        self.assertTrue([x for x in lines if x["kind"] == "verdict"] and
                        all(x["ok"] for x in lines if x["kind"] == "verdict"))
        self.assertEqual(sorted(k for k in ctx["ledger"].intervals() if k.startswith("s2/")),
                         ["s2/try-0", "s2/try-1"])                 # one settled interval per chunk
        self.assertTrue(all(v["end"] is not None for v in ctx["ledger"].intervals().values()))
        again, _ = self.build()                                       # a new process
        self.assertEqual(R.run_segment2(again), done)
        self.assertEqual(len(self.launches), 2)

    def test_a_budget_too_short_never_launches(self):
        runner, _ = self.build(phases=eo.Phases(80000.0, 30.0, 10.0, 60.0, 120.0))
        with self.assertRaises(chain.Failure):
            runner.step()
        self.assertEqual(self.launches, [])

    def test_same_cycle_peers_are_compared(self):
        self.peer = "equal"
        runner, _ = self.build()
        self.assertEqual(runner.step(), 1)                            # the equal peer is held
        self.assertTrue(any("/DD" in h for h in runner.held))
        self.tearDown()
        self.setUp()
        self.peer = "different"
        runner, _ = self.build()
        with self.assertRaises(chain.Failure):
            runner.step()
        self.assertEqual([x["i"] for x in runner.done], [0])

    def test_refusals_before_any_launch(self):
        for why, kw in (("another rank count in the plan", {"memory_plan": self.plan(ranks=4)}),
                        ("another build in the plan", {"memory_plan": self.plan(binary_sha256="f" * 64)}),
                        ("a binary that is not the named build", {"binary_sha256": "f" * 64}),
                        ("a fixture schedule in production", {"fixture": False}),
                        ("no phases and no pin", {"phases": None})):
            with self.subTest(why):
                with self.assertRaises(ValueError):
                    self.build(**kw)
        runner, _ = self.build(measure=lambda p: 5.0 if p.endswith("evidence") else 1000.0)
        with self.assertRaises(chain.StopRun):
            runner.step()                                             # the scratch volume is short
        self.assertEqual(self.launches, [])
        changing = {"n": 0}
        good, four = self.plan()(), dict(self.plan()(), ranks=4, running=[2 ** 30] * 4,
                                         largest_grid_particles=[1000] * 4, largest_grid_cells=[1000] * 4)

        def live():
            changing["n"] += 1
            return good if changing["n"] == 1 else four                # valid at build, 4 ranks later
        self.tearDown()
        self.setUp()
        runner, _ = self.build(memory_plan=live)
        with self.assertRaises(chain.StopRun):
            runner.step()
        self.assertEqual(self.launches, [])
        self.tearDown()
        self.setUp()
        runner, _ = self.build(memory_plan=self.plan(running_source="allowance"))
        with self.assertRaises(chain.StopRun) as e:
            runner.step()
        self.assertIn("measured", str(e.exception))
        self.assertEqual(self.launches, [])

    def test_a_resumed_run_with_another_plan_or_rank_count_is_refused(self):
        runner, _ = self.build()
        runner.step()
        GiB = 2 ** 30
        for why, kw in (("another plan", {"memory_plan": self.plan(others_bytes=GiB, write_scratch_bytes=1)}),
                        ("another rank count", {"ranks": 4, "memory_plan": self.plan(
                            ranks=4, running=[GiB] * 4, largest_grid_particles=[1000] * 4,
                            largest_grid_cells=[1000] * 4)}),
                        ("another write check", {"write_check": "digest"})):
            with self.subTest(why):
                with self.assertRaises(ValueError):
                    self.build(**kw)

    def test_log_records_are_attributable(self):
        runner, ctx = self.build()
        runner.step()
        lines = [json.loads(x) for x in open(ctx["log"])]
        digests = {x["identity_sha256"] for x in lines}
        self.assertEqual(len(digests), 1)
        self.assertIsNotNone(next(iter(digests)))
        v = [x for x in lines if x["kind"] == "verdict"]
        self.assertTrue(v and all(x["path"].startswith("attempt-") and x["attempt"] == x["path"].split("/")[0]
                                  for x in v))
        b = [x for x in lines if x["kind"] == "stop_budget"]
        self.assertTrue(b and all(x["chunk"] == 1 and x["attempt"].startswith("attempt-") for x in b))


class Segment2Bounds(Segment2Wiring):
    """Dots' 15:27 UTC review: the cap bounds the runner, the comparison is bounded by the
    attempt's deadline, pins are fixture-only, and the build, the cap and phases are bound."""
    test_two_saves_unpinned_with_the_real_verifier_then_complete = None
    test_a_budget_too_short_never_launches = None
    test_same_cycle_peers_are_compared = None
    test_refusals_before_any_launch = None
    test_a_resumed_run_with_another_plan_or_rank_count_is_refused = None
    test_log_records_are_attributable = None

    def test_a_shorter_cap_bounds_the_attempt_and_promotion(self):
        self.advance = 4000.0                          # past a one-hour cap, well within a day
        runner, _ = self.build(wall_cap_s=3600.0)
        self.assertEqual(runner.interval_s, 3600.0)
        with self.assertRaises((chain.Failure, chain.StopRun)):
            runner.step()
        self.assertEqual([x["i"] for x in runner.done], [0])
        self.assertLessEqual(runner.deadline_now - (self.now[0] - 4000.0), 3600.0)
        self.tearDown()
        self.setUp()
        self.advance = 4000.0                          # the same launch under the day cap passes
        runner, _ = self.build()
        self.assertEqual(runner.step(), 1)

    def test_bad_caps_are_refused(self):
        for cap in (0, -1.0, float("nan"), float("inf"), eo.DAY_S + 1, True, "3600"):
            with self.subTest(cap=cap):
                with self.assertRaises(ValueError):
                    self.build(wall_cap_s=cap)

    def test_a_production_pin_is_refused(self):
        with self.assertRaises(ValueError) as e:
            self.build(fixture=False, cfg=object(), stop_s_for=lambda k: 3000.0)
        self.assertIn("fixtures only", str(e.exception))

    def test_the_comparison_is_bounded_by_the_attempt_deadline(self):
        self.peer = "equal"
        runner, ctx = self.build()
        orig = ev.compare_dumps
        seen = []

        def late(*a, **kw):                                # only the peer comparison runs late
            seen.append(kw)
            self.now[0] = runner.deadline_now + 1.0        # the comparison outlives the attempt
            return orig(*a, **kw)
        with mock.patch.object(ev, "compare_dumps", late):
            with self.assertRaises(chain.Failure):
                runner.step()
        self.assertEqual(seen[0]["deadline"], runner.deadline_now)
        self.assertIsNotNone(seen[0]["free_bytes"])
        self.assertEqual([x["i"] for x in runner.done], [0])
        comps = [y for y in map(json.loads, open(ctx["log"])) if y["kind"] == "compare"]
        self.assertTrue(comps and any(d.startswith("refused:") for d in comps[-1]["differences"]))

    def test_a_changed_executable_is_refused_before_launch(self):
        runner, _ = self.build()
        os.chmod(self.binary, 0o644)
        with open(self.binary, "a") as f:
            f.write(" changed")
        with self.assertRaises(chain.StopRun) as e:      # a run stop, never a chunk failure
            runner.step()
        self.assertNotIsInstance(e.exception, chain.Failure)
        self.assertIn("bound", str(e.exception))
        self.assertEqual(self.launches, [])
        st = json.load(open(os.path.join(self.out, "segment2.json")))
        st = st.get("state", st)
        self.assertEqual(st["failures"], [])                 # nothing journaled as a failed chunk

    def test_the_executable_check_uses_the_attempt_deadline(self):
        runner, _ = self.build()
        timeouts = []
        ex0 = self.ex

        def ex(argv, cwd, timeout=None, on_start=None):
            timeouts.append(timeout)
            return ex0(argv, cwd, timeout, on_start)
        self.ex = ex
        real = ec.sha256

        def slow(path, *a, **k):                       # hashing the executable takes all the time
            if path == self.binary and runner.deadline_now is not None:
                self.now[0] = runner.deadline_now + 1.0
            return real(path, *a, **k)
        runner, _ = self.build()
        with mock.patch.object(ec, "sha256", slow):
            with self.assertRaises(chain.StopRun) as e:     # admitted after hashing: no time left
                runner.step()
        self.assertNotIsInstance(e.exception, chain.Failure)
        self.assertIn("no time left", str(e.exception))
        self.assertEqual(self.launches, [])
        self.assertEqual([x["i"] for x in runner.done], [0])

    def test_a_resumed_run_with_another_cap_or_phases_is_refused(self):
        runner, _ = self.build()
        runner.step()
        for why, kw in (("another cap", {"wall_cap_s": 3600.0}),
                        ("other phases", {"phases": eo.Phases(301.0, 30.0, 10.0, 60.0, 120.0)})):
            with self.subTest(why):
                with self.assertRaises(ValueError):
                    self.build(**kw)

    def test_a_journal_whose_first_save_is_not_the_transition_is_refused(self):
        runner, _ = self.build()
        runner.step()
        path = os.path.join(self.out, "segment2.json")
        with open(path) as f:
            st = json.load(f)
        st["done"][0]["digest"] = "0" * 64
        os.chmod(path, 0o644)
        with open(path, "w") as f:
            json.dump(st, f)
        with self.assertRaises(ValueError) as e:
            self.build()
        self.assertIn("transition", str(e.exception))


PROD_ANALYSIS = {"reducer": "1" * 64, "reference": "2" * 64}   # a production T2's analysis digests


class T2bWiring(Segment2Wiring):
    """run.build_t2b: T2b from T2's journaled, sealed kept save, through the generator's schedules,
    with the real verifier, comparator, seals, journal and ledger (synthetic Enzo-shaped dumps)."""
    for _n in [n for n in dir(Segment2Wiring) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def setUp(self):
        from experiments.stg04_3d.driver import sample_schedule as ss, segment2 as s2, dump_seal as ds
        from experiments.stg04_3d.params import generator as g
        super().setUp()
        self.g, self.ss, self.s2, self.ds = g, ss, s2, ds
        self.t2cfg = g.VARIANTS["T2"]
        self.t2 = ss.sealed(self.t2cfg)
        self.t2out = os.path.join(self.out, "t2")
        self.t2root = os.path.join(self.t2out, "segment1")
        att = os.path.join(self.t2root, "attempt-053")
        os.makedirs(att)
        z52 = self.t2["saves"][52]["z"]
        p = enzo_like_dump(att, 52, 400, float(z52), name="RedshiftOutput", dirname="RD", time_=50.0)
        with open(p) as f:
            text = f.read()
        with open(p, "w") as f:
            f.write(ec.set_params(text, {"Stg04CheckpointReason": "1", "StopTime": "50.0",
                                         "CosmologyFinalRedshift": z52, "ParallelRootGridIO": "1"}))
            if getattr(self, "PRODUCTION_T2", False):     # the write-time identity T2 ran under
                f.write("MetaDataSimulationUUID = sim-uuid-t2\n")
        self.t2dump = p
        d = ds.seal(self.t2root, p, self.B, ec.hashes(p))
        self.entry = {"i": 52, "path": os.path.relpath(p, self.t2root), "digest": d, "cycle": 400, "time": "50.0"}
        # T2's committed history before save 52: small synthetic dumps, each sealed with this build
        self.history = []
        for k in range(52):
            z, c, t = (self.t2["saves"][k]["z"], 95 if k == 0 else 300 + k, 10.0 + 0.5 * k)
            q = enzo_like_dump(os.path.join(self.t2root, f"attempt-{k + 1:03d}"), k, c, float(z),
                               name="RedshiftOutput", dirname="RD", time_=t)
            with open(q) as f:
                txt = f.read()
            with open(q, "w") as f:
                f.write(ec.set_params(txt, {"Stg04CheckpointReason": "1", "StopTime": repr(t),
                                            "CosmologyFinalRedshift": z, "ParallelRootGridIO": "1"}))
            self.history.append({"i": k, "path": os.path.relpath(q, self.t2root),
                                 "digest": ds.seal(self.t2root, q, self.B, ec.hashes(q)), "cycle": c, "time": repr(t)})
        # T2's own manifest and segment-2 binding, as T2's run published them (a fixture: they stand
        # beside T2's records), then its journal under the same nonce
        from experiments.stg04_3d.driver import run_id
        prod = getattr(self, "PRODUCTION_T2", False)     # a production-shaped T2's records
        complete = prod and prod != "incomplete"           # with its ICs and analysis bound
        self.t2config = {"cfg": repr(self.t2cfg), "schema": None, "write_check": "fletcher32",
                         "sizes": {"transient": 1.0, "retained": 1.0},
                         "analysis": dict(PROD_ANALYSIS) if complete else None,
                         "readback_approval": None, "limits": None}
        self.t2phases = {k: getattr(self.PH, k) for k in ("startup_s", "compute_s", "post_sample_s",
                                                         "write_s", "verify_s", "basis")}
        lk = run_id.RunLock(self.t2out, adopt=True)
        policies = {"segments": ["segment1", "segment2"], "retention": "T2", "fixture": False} if prod else \
            {"fixture": True, "fixture_adopted": run_id.artifacts(self.t2out)}
        m = run_id.bind(lk, R.common_plan("T2", self.t2out, self.B, 8, 86400.0,
                                          ({"ics": {"GridDensity": "a" * 64}} if complete else {"ics": {}})
                                          if prod else {"ics": {}, "fixture": True},
                                          {}, self.t2config, policies), adopt=True)
        self.t2nonce = m["nonce"]
        self.t2binding = {"config": self.t2config, "identity_sha256": R._digest(self.t2_identity()),
                          "schedule_digest": self.t2["digest"],
                          "transition": {"path": self.history[0]["path"], "digest": self.history[0]["digest"]},
                          "wall_cap_s": 86400.0, "stop_pinned": False, "phases": self.t2phases,
                          "source": None}
        run_id.bind_successor(lk, m, "segment2-binding.json", self.t2binding)
        lk.close()
        self.write_t2()

    def t2_identity(self, **ident):
        """T2's journal identity, as T2's segment 2 binds and writes it."""
        return {"run": "T2", "schedule_digest": self.t2["digest"], "binary_sha256": self.B,
                "run_nonce": getattr(self, "t2nonce", None), "ranks": 8, "memory_plan_sha256": R._digest({}),
                "sizes": {"transient": 1.0, "retained": 1.0}, "schema_sha256": R._digest({}),
                "write_check": "fletcher32",
                "transition": {"path": self.history[0]["path"], "digest": self.history[0]["digest"]},
                "fixture_schedule": False, "wall_cap_s": 86400.0, "stop_pinned": False, "source": None,
                "phases": self.t2phases, "analysis": self.t2config["analysis"], **ident}

    def rebind_t2(self, **record):
        """T2's binding rewritten in place with these fields (the envelope kept)."""
        p = os.path.join(self.t2out, "segment2-binding.json")
        b = json.load(open(p))
        b["record"].update(record)
        os.chmod(p, 0o600)
        with open(p, "w") as f:
            json.dump(b, f)

    def write_t2(self, done=None, **ident):
        write, _ = self.s2.journal_file(os.path.join(self.t2out, "segment2.json"))
        done = self.history + [self.entry] if done is None else done
        identity = self.t2_identity(**ident)
        st = {k: [] for k in self.s2.STATE}
        st.update(identity=identity, done=done, resume=dict(done[-1], kind="save") if done else None,
                  verified={}, releasing=None)
        write(st)

    def t2b(self, out=None, **kw):
        args = dict(write_check="fletcher32", memory_plan=self.plan(), sizes=gates.Sizes(transient=1.0, retained=1.0),
                    binary_sha256=self.B, measure=lambda p: 1000.0, h5py=FAKE_H5PY,
                    free_bytes=lambda p: 10 ** 12, phases=self.PH, clock=lambda: self.now[0],
                    fixture=True)                         # fixture passes: no Analysis here
        args.update(kw)
        self.end_runs()
        built = R.build_t2b(self.t2out, out or os.path.join(self.out, "t2b"), self.binary,
                            args.pop("ranks", 8), args.pop("t2_cfg", self.t2cfg), args.pop("e1", 156.0),
                            self.ex, **args)
        self.__dict__.setdefault("_ctxs", []).append(built[1])
        return built

    def test_t2b_runs_from_t2s_kept_save_to_its_end(self):
        before = {n: os.stat(os.path.join(os.path.dirname(self.t2dump), n)) for n in os.listdir(os.path.dirname(self.t2dump))}
        runner, ctx = self.t2b()
        start = os.path.join(self.out, "t2b", "segment1", runner.done[0]["path"])
        self.assertEqual(runner.done[0]["path"], "start/RD0052/RedshiftOutput0052")
        for n, st in before.items():                      # hard links to T2's very files
            self.assertEqual(os.stat(os.path.join(os.path.dirname(start), n)).st_ino, st.st_ino)
        self.assertEqual(runner.step(), 1)
        self.assertEqual(runner.done[1]["path"].split("/")[-2:], ["RD0053", "RedshiftOutput0053"])
        self.assertEqual(self.launches[-1]["CosmologyFinalRedshift"], runner.sched["saves"][1]["z"])
        again, _ = self.t2b()                              # a new process: staging is idempotent
        self.assertEqual([x["i"] for x in again.done], [0, 1])
        done = R.run_segment2(again)
        n = len(runner.sched["saves"])
        self.assertEqual([x["i"] for x in done], list(range(n)))
        self.assertEqual(done[-1]["path"].split("/")[-2], f"RD{52 + n - 1:04d}")
        self.assertEqual(self.ds.check(self.t2root, self.t2dump, self.entry["digest"], self.B), [])
        for n_, st in before.items():                     # T2's files are untouched
            st2 = os.stat(os.path.join(os.path.dirname(self.t2dump), n_))
            self.assertEqual((st2.st_ino, st2.st_size, st2.st_mtime_ns), (st.st_ino, st.st_size, st.st_mtime_ns))
        idt = json.load(open(os.path.join(self.out, "t2b", "segment2.json")))["identity"]
        self.assertEqual(idt["source"], {"run": "T2", "schedule_digest": self.t2["digest"], "save": 52,
                                         "t2_seal_digest": self.entry["digest"], "t2_sparse_journal": False})
        self.assertEqual(idt["run"], "T2b")

    def test_refusals(self):
        def no(why, **kw):
            with self.subTest(why), self.assertRaises(ValueError):
                self.t2b(**kw)
        self.write_t2(run="main")
        no("not T2's journal")
        self.write_t2()
        no("not T2's configuration", t2_cfg=self.g.VARIANTS["main"])
        for e1 in (float("inf"), float("nan"), True, "156", 90.0, 300.0):
            no(f"E1 time {e1!r}", e1=e1)
        no("T2b's output inside T2's", out=os.path.join(self.t2out, "t2b"))
        self.write_t2(binary_sha256="f" * 64)
        no("T2 ran another build")
        self.write_t2(fixture_schedule=True)
        no("T2 ran a fixture schedule")
        self.write_t2(done=[self.entry])
        no("a sparse T2 journal in production")
        self.write_t2(done=self.history[:10] + self.history[11:] + [self.entry])
        no("a gap in T2's saves")
        h = [dict(x) for x in self.history]
        h[10]["path"] = "attempt-011/RD0011/RedshiftOutput0011"
        self.write_t2(done=h + [self.entry])
        no("a save at another sample path")
        h = [dict(x) for x in self.history]
        h[30]["cycle"] = 200
        self.write_t2(done=h + [self.entry])
        no("cycles that do not increase")
        self.write_t2(transition={"path": "x", "digest": "c" * 64})
        no("a first save that is not the transition")
        self.write_t2(done=self.history)
        no("T2 has not verified save 52")
        h = [dict(x) for x in self.history]
        h[20]["time"] = "nan"
        self.write_t2(done=h + [self.entry])
        no("a NaN time in T2's history")
        h = [dict(x) for x in self.history]
        h[20]["digest"] = h[21]["digest"]
        self.write_t2(done=h + [self.entry])
        no("a history save whose seal does not authenticate")
        h = [dict(x) for x in self.history]
        h[20]["cycle"], h[20]["time"] = h[20]["cycle"], repr(10.0 + 0.5 * 20 + 0.1)
        self.write_t2(done=h + [self.entry])
        no("a history save sealed at another time")
        self.write_t2(fixture_schedule=None)
        no("an identity that does not state a production schedule")
        write, _ = self.s2.journal_file(os.path.join(self.t2out, "segment2.json"))
        self.write_t2()
        st = json.load(open(os.path.join(self.t2out, "segment2.json")))
        st["resume"] = dict(self.history[3], kind="save")
        write(st)
        no("a resume that is not the last save")
        self.write_t2()
        no("the plan starts from save 73, not verified", e1=180.0)
        with open(self.t2dump) as f:
            text = f.read()
        os.chmod(self.t2dump, 0o644)
        with open(self.t2dump, "w") as f:
            f.write(ec.set_params(text, {"Stg04CheckpointReason": "3"}))
        no("T2's save 52 is not a redshift stop")
        with open(self.t2dump, "w") as f:
            f.write(text + "# edited\n")
        no("T2's dump no longer authenticates", fixture_t2=True)
        self.assertFalse(os.path.exists(os.path.join(self.out, "t2b", "segment1", "start")))
        with self.assertRaises(ValueError):                    # T2b's schedule outside T2b, and back
            R.build_segment2("T2", self.out, self.binary, 8, self.ss.t2b_from_t2(self.t2, self.t2cfg, 156.0),
                             {}, self.ex, write_check="fletcher32", memory_plan=self.plan(),
                             sizes=gates.Sizes(1.0, 1.0), binary_sha256=self.B, phases=self.PH,
                             cfg=self.g.VARIANTS["T2"])

    def test_a_sparse_t2_journal_is_a_fixture_only_path(self):
        self.write_t2(done=[self.entry])
        runner, _ = self.t2b(fixture_t2=True)
        idt = json.load(open(os.path.join(self.out, "t2b", "segment2.json")))["identity"]
        self.assertTrue(idt["source"]["t2_sparse_journal"])
        self.write_t2()
        with self.assertRaises(ValueError):                    # the identity names the sparse path
            self.t2b()

    def test_staging_resumes_after_a_partial_stage_and_refuses_anything_else(self):
        dst = os.path.join(self.out, "t2b", "segment1")
        src_dir = os.path.dirname(self.t2dump)
        names = sorted(os.listdir(src_dir))
        stage = os.path.join(dst, "start", "RD0052")
        os.makedirs(stage)
        os.link(os.path.join(src_dir, names[0]), os.path.join(stage, names[0]))    # died after one link
        t = self.s2.stage_start(self.t2root, self.entry, self.B, dst)
        self.assertEqual(sorted(os.listdir(stage)), names)
        for n in names:
            a, b = os.stat(os.path.join(src_dir, n)), os.stat(os.path.join(stage, n))
            self.assertEqual((a.st_dev, a.st_ino), (b.st_dev, b.st_ino))
        self.assertEqual(self.s2.stage_start(self.t2root, self.entry, self.B, dst), t)    # idempotent
        self.assertEqual(self.ds.check(self.t2root, self.t2dump, self.entry["digest"], self.B), [])
        for why, setup in (("an identical copy, not a link", "copy"), ("an extra file", "extra")):
            with self.subTest(why):
                d2 = os.path.join(self.out, f"t2b-{setup}", "segment1")
                s2dir = os.path.join(d2, "start", "RD0052")
                os.makedirs(s2dir)
                if setup == "copy":
                    shutil.copy2(os.path.join(src_dir, names[0]), os.path.join(s2dir, names[0]))
                else:
                    with open(os.path.join(s2dir, "stray"), "w") as f:
                        f.write("x")
                with self.assertRaises(ValueError):
                    self.s2.stage_start(self.t2root, self.entry, self.B, d2)
                self.assertFalse(os.path.exists(os.path.join(d2, "seals")))
        self.assertEqual(sorted(os.listdir(src_dir)), names)                      # T2's dump untouched

    def test_linked_roots_and_stage_ancestors_are_refused_before_anything_is_made(self):
        elsewhere = os.path.join(self.out, "elsewhere")
        os.makedirs(elsewhere)
        cases = {"start": lambda o: (os.makedirs(os.path.join(o, "segment1")),
                                     os.symlink(elsewhere, os.path.join(o, "segment1", "start"))),
                 "segment1": lambda o: (os.makedirs(o), os.symlink(elsewhere, os.path.join(o, "segment1"))),
                 "out": lambda o: os.symlink(elsewhere, o)}
        for why, make in cases.items():
            with self.subTest(f"a linked {why}"):
                o = os.path.join(self.out, f"t2b-{why}")
                make(o)
                with self.assertRaises(ValueError):
                    self.t2b(out=o)
                self.assertEqual(os.listdir(elsewhere), [])          # nothing made outside
        with self.assertRaises(ValueError):                           # stage_start itself, too
            self.s2.stage_start(self.t2root, self.entry, self.B, os.path.join(self.out, "t2b-start", "segment1"))
        self.assertEqual(os.listdir(elsewhere), [])

    def test_a_linked_parent_or_seal_directory_is_refused_before_anything_is_made(self):
        elsewhere = os.path.join(self.out, "elsewhere")
        os.makedirs(elsewhere)
        base = os.path.join(self.out, "base")
        os.makedirs(base)
        os.symlink(elsewhere, os.path.join(base, "alias"))
        with self.assertRaises(ValueError):                     # a missing out under a linked parent
            self.t2b(out=os.path.join(base, "alias", "new"))
        self.assertEqual(os.listdir(elsewhere), [])
        o = os.path.join(self.out, "t2b-seals")
        os.makedirs(os.path.join(o, "segment1"))
        os.symlink(elsewhere, os.path.join(o, "segment1", "seals"))
        with self.assertRaises(ValueError):                     # a linked seal directory
            self.t2b(out=o)
        self.assertEqual(os.listdir(elsewhere), [])
        self.assertFalse(os.path.exists(os.path.join(o, "segment1", "start")))
        q = enzo_like_dump(os.path.join(o, "segment1", "attempt-001"), 3, 10, 29.0, name="RedshiftOutput", dirname="RD")
        with self.assertRaises(self.ds.SealError) as e:         # the shared seal helper itself
            self.ds.seal(os.path.join(o, "segment1"), q, self.B, ec.hashes(q))
        self.assertIn("not a plain directory", str(e.exception))
        self.assertEqual(os.listdir(elsewhere), [])


class AnalysisWiring(Segment2Wiring):
    """run.build_segment2 with its analysis step: the pair processor, the run's deletion gate and
    the identity's analysis digests (fixture passes over the synthetic dumps, labelled as such)."""
    for _n in [n for n in dir(Segment2Wiring) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def analysis(self, **kw):
        from experiments.stg04_3d.driver.test_processing import Pass
        self.red, self.ref = Pass(), Pass()
        args = dict(floor=None, run=None, mode=None, write_identity={}, reducer_cfg=None,
                    passes={"reducer": self.red, "reference": self.ref}, read=ec.read_params,
                    products=lambda p, s=None: {"save", "gas"})
        args.update(kw)
        return R.Analysis(**args)

    def test_segment2_processes_every_save_and_binds_the_analysis(self):
        runner, ctx = self.build(analysis=self.analysis())
        runner.retention = lambda k, kind: (False, "held for this fixture")   # the real volume is shared
        done = R.run_segment2(runner)
        self.assertEqual([x["i"] for x in runner.processed], [0, 1, 2])
        self.assertEqual([x["i"] for x in done], [0, 1, 2])
        idt = json.load(open(os.path.join(self.out, "segment2.json")))["identity"]
        self.assertTrue(idt["analysis"]["fixture_passes"])
        self.assertEqual(sorted(os.listdir(os.path.join(self.out, "records", "reducer")))[-1], "save0002.sha256")
        again, _ = self.build(analysis=self.analysis())
        self.assertEqual(again.processed, runner.processed)       # re-authenticated, not recomputed
        self.assertEqual(self.red.calls, 0)

    def test_the_run_gate(self):
        a = self.analysis(retained_saves=(2,))
        t2, main = R._retention("T2", a), R._retention("main", a)
        self.assertTrue(t2(1, "transient")[0])
        self.assertTrue(R._retention("T2b", a)(1, "dense")[0])
        self.assertFalse(t2(2, "transient")[0])                 # a retained save of the run
        self.assertFalse(t2(3, "kept")[0])
        self.assertFalse(main(1, "transient")[0])               # the main run needs T2's evidence or a waiver

    def test_production_needs_a_real_analysis(self):
        from experiments.stg04_3d.params import generator as g
        for why, kw in (("none", {}), ("fixture passes", {"analysis": self.analysis()}),
                        ("no floor", {"analysis": self.analysis(passes=None, read=None)})):
            with self.subTest(why), self.assertRaises(ValueError):
                self.build(fixture=False, cfg=g.VARIANTS["T2"], **kw)

    def test_the_real_reader_and_passes_on_an_enzo_format_dump(self):
        import dataclasses
        from experiments.stg04_3d.readers import test_enzo_reader as TR
        from experiments.stg04_3d.reducer import pipeline, test_reducer as TRD
        run = dataclasses.replace(TRD.RUN, run_id=TR.IDENT["run_id"], ic_sha256=TR.IDENT["ic_sha256"])
        d = TR.Dump()
        path, h5 = d.write(os.path.join(self.out, "native"))
        a = R.Analysis(TRD.PROVENANCE, run, TR.mode_of(d), TR.IDENT, pipeline.Config(floor=TRD.PROVENANCE, run=run))
        self.assertFalse(a.digests()["fixture_passes"])
        proc = R._processor(a, os.path.join(self.out, "an"), h5, "r" * 64)
        entry = proc.run(0, path, "s" * 64, None, attempt="process-0-1-first", authenticate=lambda: [])
        self.assertEqual(proc.check(entry, path, None), [])
        rec = proc.stores["reducer"].read("save0000")["record"]
        self.assertIn(("chemistry", 0), rec)                      # the reducer's own products
        other = R._processor(R.Analysis(TRD.PROVENANCE, run, TR.mode_of(d), dict(TR.IDENT, simulation_uuid="x"),
                                        pipeline.Config(floor=TRD.PROVENANCE, run=run)),
                             os.path.join(self.out, "an2"), h5, "r" * 64)
        with self.assertRaises(ValueError):                       # another simulation's dump is refused
            other.run(0, path, "s" * 64, None, attempt="process-0-1-first", authenticate=lambda: [])

    # Dots, Dec 26 12:12 UTC: production binding, frozen inputs, lossless product inventory
    def launch(self, build=None, run_id="t2-run", sim="sim-uuid-1"):
        import copy
        import hashlib
        from experiments.stg04_3d.fixtures import analytic as A
        rec = copy.deepcopy(A.T1_RECORD)
        rec["binding"]["binaries"]["patched"] = build or self.B
        t1 = json.dumps(rec, indent=1).encode()
        man = json.dumps({"run_id": run_id, "build_sha256": build or self.B, "ic_sha256": "6" * 64,
                          "t1_record_sha256": hashlib.sha256(t1).hexdigest(), "t1_attempt_id": rec["attempt_id"],
                          "initial_gas_mass": 1.0e6, "n_seeded": 3}).encode()
        launch = json.dumps({"t1_record_sha256": hashlib.sha256(t1).hexdigest(),
                             "run_manifest_sha256": hashlib.sha256(man).hexdigest()}).encode()
        ident = {"simulation_uuid": sim, "run_id": run_id, "build_sha256": build or self.B, "ic_sha256": "6" * 64}
        return launch, t1, man, ident

    def prod(self, build=None, mode=None, ident_edit=None, **kw):
        from experiments.stg04_3d.readers import enzo as E
        launch, t1, man, ident = self.launch(build)
        if ident_edit:
            ident.update(ident_edit)
        return R.Analysis.from_launch(launch, t1, man, mode=mode or E.Mode(2, 1, True, production=True),
                                      write_identity=ident, **kw)

    def expected(self, build=None):
        import hashlib
        return hashlib.sha256(self.launch(build)[0]).hexdigest()

    def test_production_inputs_are_bound_to_the_driver_build_and_the_launch(self):
        from experiments.stg04_3d.params import generator as g
        from experiments.stg04_3d.readers import enzo as E
        good, want = self.prod(), self.expected()
        self.assertEqual(good.production_problems(self.B, want), [])
        launch, t1, man, ident = self.launch(run_id="another-t2-run")    # self-consistent, same build
        swapped = R.Analysis.from_launch(launch, t1, man, mode=E.Mode(2, 1, True, production=True),
                                         write_identity=ident)
        direct = R.Analysis(good.floor, good.run, good.mode, good.write_identity, good.reducer_cfg,
                            product_policy="stg04-v1")
        cases = {
            "no expected launch digest": (good, None, "no expected launch digest"),
            "another launch, same build": (swapped, want, "another launch record"),
            "not from the launch": (direct, want, "launch record"),
            "another build": (self.prod(build="f" * 64), self.expected("f" * 64), "another build"),
            "a test reader mode": (self.prod(mode=E.Mode(2, 1, True, production=False)), want, "production mode"),
            "a mode that fails its check": (self.prod(mode=E.Mode(1, 1, True, production=True)), want, "does not check"),
            "another write identity": (self.prod(ident_edit={"run_id": "x"}), want, "write-time identity"),
            "no simulation UUID": (self.prod(ident_edit={"simulation_uuid": ""}), want, "simulation UUID"),
            "other decision redshifts": (self.prod(reference_kw={"decision_z": (20.0,)}), want, "decision redshifts"),
            "a reference with its own floor": (self.prod(reference_kw={"floor": None}), want, "of their own"),
            "other aperture radii": (self.prod(reference_kw={"radii": (0.05, 0.1)}), want, "aperture radii"),
            "another shell width": (self.prod(reference_kw={"dr": 0.03}), want, "aperture radii"),
            "a transition of no recorded simulation": (good, want, "not the transition dump's")}
        for why, (a, exp, words) in cases.items():
            with self.subTest(why):
                with self.assertRaises(ValueError) as e:
                    self.build(fixture=False, cfg=g.VARIANTS["T2"], analysis=a, launch_sha256=exp)
                self.assertIn(words, str(e.exception))

    def test_launch_bytes_come_only_from_from_launch(self):
        from experiments.stg04_3d.reducer import pipeline
        import dataclasses
        good = self.prod()
        launch, t1, man, _ = self.launch()
        with self.assertRaises(ValueError):
            R.Analysis(good.floor, good.run, good.mode, good.write_identity, good.reducer_cfg,
                       product_policy="stg04-v1", _launch=(object(), launch, t1, man))
        with self.assertRaises(TypeError):
            R.Analysis(good.floor, good.run, good.mode, good.write_identity, good.reducer_cfg,
                       launch_sha256="not-a-hash")
        other = R.Analysis(good.floor, good.run, good.mode, good.write_identity,
                           pipeline.Config(floor=good.floor, run=dataclasses.replace(good.run, run_id="x")),
                           product_policy="stg04-v1")
        self.assertIn("the reducer's configuration is on another floor or run",
                      other.production_problems(self.B, self.expected()))

    def test_write_identity_against_the_sealed_transition(self):
        from experiments.stg04_3d.driver import dump_seal as ds
        from experiments.stg04_3d.driver.test_enzo_chunk import write_dump
        root = os.path.join(self.out, "prov")
        p = write_dump(os.path.join(root, "attempt-001"), 0, 95, 30.0)
        with open(p, "a") as f:
            f.write("MetaDataSimulationUUID = sim-uuid-1\n")
        d = ds.seal(root, p, self.B, ec.hashes(p))
        tr = {"path": os.path.relpath(p, root), "digest": d}
        self.assertEqual(R.write_provenance_problems(root, tr, self.B, self.prod()), [])
        self.assertTrue(R.write_provenance_problems(root, tr, self.B, self.prod(ident_edit={"simulation_uuid": "other"})))
        self.assertTrue(R.write_provenance_problems(root, dict(tr, digest="0" * 64), self.B, self.prod()))

    def test_no_input_can_be_replaced_after_construction(self):
        a = self.prod(retained_saves=(2,))
        for name, value in (("retained_saves", frozenset()), ("products", lambda p, s=None: set()),
                            ("product_policy", None), ("launch_sha256", "a" * 64), ("passes", {}),
                            ("read", len), ("product_check", len), ("_floor", None), ("_digests", {})):
            with self.subTest(name), self.assertRaises(AttributeError):
                setattr(a, name, value)
        with self.assertRaises(AttributeError):
            del a.retained_saves
        self.assertFalse(R._retention("T2", a)(2, "transient")[0])      # still held
        self.assertIsInstance(a.products, R.Stg04Products)
        with self.assertRaises(ValueError):
            R.Analysis(None, None, None, {}, None, product_policy="stg04-v1", products=lambda p, s=None: set())

    def test_inputs_are_frozen_when_made(self):
        tol = {"gas_mass": (1e-9, 0.0)}
        kw = {"fixed_radii": (0.05, 0.1, 0.2)}
        a = self.prod(tolerances=tol, reducer_kw=kw)
        before = a.digests()
        tol["gas_mass"] = (1.0, 1.0)                       # the caller's objects change afterwards
        kw["fixed_radii"] = (9.0,)
        cfg = a.reducer_cfg
        cfg.min_members = 1                                 # and a view handed out is changed
        self.assertEqual(a.digests(), before)
        self.assertEqual(a.tolerances, {"gas_mass": (1e-9, 0.0)})
        self.assertEqual(a.reducer_cfg.min_members, 32)
        self.assertEqual(a.reducer_cfg.fixed_radii, (0.05, 0.1, 0.2))

    def test_a_changed_gate_or_product_policy_is_another_run(self):
        from experiments.stg04_3d.driver import gates as G
        runner, _ = self.build(analysis=self.analysis())
        runner.step()
        for why, a in (("a waiver added", self.analysis(waiver=G.Waiver(True, True))),
                       ("evidence added", self.analysis(evidence="x")),
                       ("another product policy", self.analysis(products=None, product_policy="stg04-v1")),
                       ("another tolerance", self.analysis(tolerances={"mass": (1.0, 0.0)}))):
            with self.subTest(why), self.assertRaises(ValueError):
                self.build(analysis=a)                       # the journal's identity differs
        main = R._retention("main", self.analysis())
        self.assertFalse(main(1, "transient")[0])          # no deletion without the approved gate

    def test_tuple_key_products_survive_the_journal_intact_and_released(self):
        import dataclasses
        import shutil as sh
        from experiments.stg04_3d.readers import test_enzo_reader as TR
        from experiments.stg04_3d.reducer import pipeline, test_reducer as TRD
        run = dataclasses.replace(TRD.RUN, run_id=TR.IDENT["run_id"], ic_sha256=TR.IDENT["ic_sha256"])
        d = TR.Dump()
        path, h5 = d.write(os.path.join(self.out, "native"))
        a = R.Analysis(TRD.PROVENANCE, run, TR.mode_of(d), TR.IDENT, pipeline.Config(floor=TRD.PROVENANCE, run=run),
                       product_policy="stg04-v1")
        proc = R._processor(a, os.path.join(self.out, "an"), h5, "r" * 64)
        entry = proc.run(0, path, "s" * 64, None, attempt="process-0-1-first", authenticate=lambda: [])
        back = json.loads(json.dumps(entry))                # through the journal's JSON
        self.assertEqual(proc.check(back, path, None), [])
        from experiments.stg04_3d.driver.store import decode
        self.assertIn(("tracer", 7), decode(back["products"])["keys"])
        sh.rmtree(os.path.dirname(path))                    # the dump released
        self.assertEqual(proc.check(back, path, None), [])
        inv = decode(back["products"])
        from experiments.stg04_3d.driver.store import encode
        forged = dict(back, products=encode(dict(inv, keys=inv["keys"][:-1])))   # one product dropped
        self.assertTrue(proc.check(forged, path, None))

    def test_a_product_missing_on_both_sides_is_refused(self):
        import dataclasses
        from experiments.stg04_3d.driver import processing
        from experiments.stg04_3d.readers import test_enzo_reader as TR
        from experiments.stg04_3d.reducer import pipeline, test_reducer as TRD
        from experiments.stg04_3d.reference import record
        run = dataclasses.replace(TRD.RUN, run_id=TR.IDENT["run_id"], ic_sha256=TR.IDENT["ic_sha256"])
        cfg = pipeline.Config(floor=TRD.PROVENANCE, run=run)

        def drop(f):
            def g(snap, prev):
                rec = f(snap, prev)
                del rec[("tracer", 8)]                      # both passes agree, both incomplete
                return rec
            return g
        d = TR.Dump()
        path, h5 = d.write(os.path.join(self.out, "native"))
        from experiments.stg04_3d.readers import enzo as E
        a = R.Analysis(TRD.PROVENANCE, run, TR.mode_of(d), TR.IDENT, cfg, product_policy="stg04-v1",
                       passes={"reducer": drop(lambda s, p: pipeline.reduce(s, cfg, p)),
                               "reference": drop(lambda s, p: record.build(s, TRD.PROVENANCE, run, prev=p))},
                       read=lambda p: E.read_snapshot(p, h5, TR.IDENT, TR.mode_of(d)))
        proc = R._processor(a, os.path.join(self.out, "an"), h5, "r" * 64)
        with self.assertRaises(processing.PairFailed) as e:
            proc.run(0, path, "s" * 64, None, attempt="process-0-1-first", authenticate=lambda: [])
        self.assertIn("lacks", str(e.exception))


class ProductCensus(unittest.TestCase):
    """The stg04-v1 census (Dots, Dec 26 12:33 UTC, item 3) on the analytic snapshot, which has a
    host, a core, labelled regions and tracer units at a decision redshift: both real passes,
    then each kind omitted from both, an extra key on both, an essential field gone from both,
    and the real zero case of a dump without chemistry."""

    def setUp(self):
        import tempfile
        from experiments.stg04_3d.fixtures import analytic as A
        from experiments.stg04_3d.reducer import pipeline, test_reducer as TRD
        from experiments.stg04_3d.reference import record
        self.snap = A.snapshot(19)
        self.cfg = pipeline.Config(floor=TRD.PROVENANCE, run=TRD.RUN)
        self.real = {"reducer": lambda s, p: pipeline.reduce(s, self.cfg, p),
                     "reference": lambda s, p: record.build(s, TRD.PROVENANCE, TRD.RUN, prev=p)}
        class Loose(dict):                 # BothPaths' fixture tolerances: rtol 1e-6, atol 1e-9 elsewhere
            def get(self, k, default=None):
                return dict.get(self, k, (1e-6, 1e-9))
        self.tol = Loose(TRD.TOL)
        self.dir = tempfile.mkdtemp()
        self.n = 0
        self.policy = R.Stg04Products(self.cfg.decision_z, self.cfg.min_members, TRD.PROVENANCE, TRD.RUN)

    def bare(self):
        import dataclasses
        import numpy as np
        gas = dict(self.snap.gas, xH2=np.full(len(self.snap.gas["mass"]), np.nan),
                   xe=np.full(len(self.snap.gas["mass"]), np.nan))
        gas.pop("species", None)
        return dataclasses.replace(self.snap, gas=gas, unavailable={"species": "no chemistry in this test dump"})

    def run_pair(self, edit=None, snap=None, keep=None):
        from experiments.stg04_3d.driver import processing
        snap = snap or self.snap
        self.n += 1

        def wrap(f):
            def g(s, p):
                rec = f(s, p)
                if edit:
                    edit(rec)
                return rec
            return g
        proc = processing.PairProcessor(os.path.join(self.dir, str(self.n)),
                                        {k: wrap(f) for k, f in self.real.items()}, lambda p: snap, "r" * 64,
                                        {"reducer": "c" * 64, "reference": "d" * 64}, products=self.policy,
                                        tolerances=self.tol)
        entry = proc.run(0, os.path.join(self.dir, "absent"), "s" * 64, None, attempt="process-0-1-first",
                         authenticate=lambda: [])
        if keep is not None:
            keep.append(proc)
        return entry

    def test_the_census_is_the_pairs_and_accepts_it(self):
        want = self.policy("x", self.snap)
        kinds = {k[0] for k in want}
        self.assertTrue({"host", "core", "labelled", "unit", "tracer"} <= kinds)
        self.assertEqual(len([k for k in want if k[0] == "unit"]), len(self.snap.tracers["id"]))
        self.run_pair()

    def test_a_kind_omitted_by_both_passes_is_refused(self):
        from experiments.stg04_3d.driver import processing
        for kind in ("unit", "core", "labelled", "host"):
            def drop(rec, kind=kind):
                for k in [k for k in rec if k[0] == kind]:
                    del rec[k]
            with self.subTest(kind), self.assertRaises(processing.PairFailed) as e:
                self.run_pair(drop)
            self.assertIn("lacks", str(e.exception))

    def test_a_key_beyond_the_census_is_refused(self):
        from experiments.stg04_3d.driver import processing
        core = next(k for k in self.policy("x", self.snap) if k[0] == "core")

        def extra(rec):
            rec[("core", core[1] + 10 ** 6)] = dict(rec[core])
        with self.assertRaises(processing.PairFailed) as e:
            self.run_pair(extra)
        self.assertIn("native census does not", str(e.exception))

    def test_an_essential_field_gone_from_both_is_refused(self):
        from experiments.stg04_3d.driver import processing
        for kind, field in (("core", "members"), ("host", "R200"), ("unit", "unit"), ("tracer", "region")):
            def drop(rec, kind=kind, field=field):
                for k in [k for k in rec if k[0] == kind]:
                    rec[k].pop(field, None)
            with self.subTest(kind), self.assertRaises(processing.PairFailed) as e:
                self.run_pair(drop)
            self.assertRegex(str(e.exception), "lacks mandatory|is empty")

    def test_no_chemistry_needs_no_cores_but_still_its_hosts_and_units(self):
        import dataclasses
        import numpy as np
        from experiments.stg04_3d.driver import processing
        gas = dict(self.snap.gas, xH2=np.full(len(self.snap.gas["mass"]), np.nan),
                   xe=np.full(len(self.snap.gas["mass"]), np.nan))
        gas.pop("species", None)
        bare = dataclasses.replace(self.snap, gas=gas, unavailable={"species": "no chemistry in this test dump"})
        want = self.policy("x", bare)
        self.assertFalse([k for k in want if k[0] in ("core", "labelled")])      # a real zero
        self.run_pair(snap=bare)
        with self.assertRaises(processing.PairFailed):
            self.run_pair(lambda rec: [rec.pop(k) for k in [k for k in rec if k[0] == "host"]], snap=bare)

    def test_prohibited_unavailable_labels_on_both_sides_are_refused(self):
        from experiments.stg04_3d.driver import processing

        def unit_gone(rec):
            for k in [k for k in rec if k[0] == "unit"]:
                rec[k] = {"unavailable": {"unit": None}}

        def members_gone(rec):
            for k in [k for k in rec if k[0] == "core"]:
                rec[k].pop("members")
                rec[k]["unavailable"]["members"] = "not computed"

        def host_centre_gone(rec):
            for k in [k for k in rec if k[0] == "host"]:
                rec[k].pop("centre")
                rec[k]["unavailable"]["centre"] = "not computed"

        def mass_without_reason(rec):
            for k in [k for k in rec if k[0] == "tracer"]:
                rec[k]["unavailable"]["mass"] = ""

        def chemistry_said_absent(rec):
            for k in [k for k in rec if k[0] == "tracer"]:
                rec[k].pop("xH2")
                rec[k]["unavailable"]["xH2"] = "no chemistry"
        for why, edit in (("unit", unit_gone), ("core members", members_gone), ("host centre", host_centre_gone),
                          ("a reason left empty", mass_without_reason),
                          ("chemistry said absent in a dump that has it", chemistry_said_absent)):
            with self.subTest(why), self.assertRaises(processing.PairFailed):
                self.run_pair(edit)

    def test_empty_or_wrong_fixed_records_are_refused(self):
        from experiments.stg04_3d.driver import processing
        for kind in ("inventory", "floor", "run", "weight", "region", "chemistry", "p2"):
            with self.subTest(f"empty {kind}"), self.assertRaises(processing.PairFailed):
                self.run_pair(lambda rec, kind=kind: rec.__setitem__((kind, 0), {}))

        def edit(kind, f, v):
            def g(rec):
                rec[(kind, 0)] = dict(rec[(kind, 0)], **{f: v})
            return g
        for why, e in (("a tracer missing from the inventory", edit("inventory", "tracer_ids", [1])),
                       ("another host count", edit("inventory", "n_hosts", 7)),
                       ("another run", edit("run", "run_id", "x")),
                       ("another weight", edit("weight", "weight", 1.0)),
                       ("region counts short", edit("region", "n_in", 0)),
                       ("chemistry denied", edit("chemistry", "available", False))):
            with self.subTest(why), self.assertRaises(processing.PairFailed):
                self.run_pair(e)

    def test_the_contract_is_journaled_with_the_inventory(self):
        from experiments.stg04_3d.driver.store import decode
        inv = decode(self.run_pair()["products"])
        self.assertEqual(set(inv), {"keys", "contract"})
        self.assertTrue(inv["contract"]["chemistry"])
        self.assertFalse(inv["contract"]["tracer_mass"])          # permitted absence, with its reason
        self.assertEqual(len(inv["contract"]["tracer_ids"]), len(self.snap.tracers["id"]))

    def test_the_policy_is_frozen_and_handed_out_detached(self):
        from experiments.stg04_3d.reducer import test_reducer as TRD
        import dataclasses
        run = dataclasses.replace(TRD.RUN)
        a = R.Analysis(TRD.PROVENANCE, run, None, {}, self.cfg, product_policy="stg04-v1")
        before = a.digests()
        view = a.products
        self.assertIsNot(view, a._products)
        for name, value in (("decision_z", (99.0,)), ("min_members", 1), ("exact_kinds", ()),
                            ("_mandatory", {}), ("_exact", ()), ("_fixed", ()), ("_weight", None)):
            for obj in (view, a._products):
                with self.subTest(name), self.assertRaises(AttributeError):
                    setattr(obj, name, value)
        with self.assertRaises(TypeError):
            view._mandatory["unit"] = ()                         # a read-only mapping
        proc = R._processor(a, self.dir, None, "r" * 64)
        saved = R._MANDATORY
        try:
            R._MANDATORY = R._frozen({})                          # the module's table replaced afterwards
            self.assertEqual(a.digests(), before)
            self.assertEqual(proc.products.settings(), a.products.settings())
            self.assertIn("unit", proc.products.settings()["mandatory"])
        finally:
            R._MANDATORY = saved
        self.assertEqual(a.digests()["product_policy"], a.products.settings())

    def test_values_where_the_dump_has_no_native_input_are_refused(self):
        from experiments.stg04_3d.driver import processing

        def invent_chemistry(rec):
            for k in [k for k in rec if k[0] == "tracer"]:
                rec[k]["xH2"] = 1e-3                          # a value, and no longer unknown
                rec[k]["unavailable"].pop("xH2")

        def invent_and_say_unknown(rec):
            for k in [k for k in rec if k[0] == "tracer"]:
                rec[k]["xe"] = 1e-4                           # a value beside its own reason

        def invent_mass(rec):
            for k in [k for k in rec if k[0] == "tracer"]:
                rec[k]["mass"] = 1.0
                rec[k]["unavailable"].pop("mass")
        for why, edit, snap in (("chemistry", invent_chemistry, self.bare()),
                                ("a value beside its reason", invent_and_say_unknown, self.bare()),
                                ("a tracer mass", invent_mass, None)):
            with self.subTest(why), self.assertRaises(processing.PairFailed) as e:
                self.run_pair(edit, snap=snap)
            self.assertIn("no such native input", str(e.exception))

    def test_region_counts_are_the_tracers_own(self):
        from experiments.stg04_3d.driver import processing

        def swap(rec):
            r = rec[("region", 0)]
            rec[("region", 0)] = dict(r, n_in=r["n_outside_partial"], n_outside_partial=r["n_in"])

        def unknown_label(rec):
            k = next(k for k in rec if k[0] == "tracer")
            rec[k]["region"] = "elsewhere"
        for why, edit, words in (("counts swapped, total kept", swap, "tracers' own regions"),
                                 ("a label outside the enumeration", unknown_label, "outside")):
            with self.subTest(why), self.assertRaises(processing.PairFailed) as e:
                self.run_pair(edit)
            self.assertIn(words, str(e.exception))

    def test_genuine_absence_holds_through_the_journal_and_after_release(self):
        keep = []
        entry = self.run_pair(snap=self.bare(), keep=keep)
        back = json.loads(json.dumps(entry))
        self.assertEqual(keep[0].check(back, os.path.join(self.dir, "absent"), None), [])

    def test_public_settings_and_digests_are_detached(self):
        from experiments.stg04_3d.reducer import test_reducer as TRD
        a = R.Analysis(TRD.PROVENANCE, TRD.RUN, None, {}, self.cfg, product_policy="stg04-v1", retained_saves=(2,))
        before, settings = a.digests(), a.products.settings()
        proc = R._processor(a, self.dir, None, "r" * 64)
        for when in ("bound", "again"):
            view = a.products.settings()
            view["weight"]["weight"] = 0.0
            view["floor_record"]["phi_c"] = 0.0
            view["mandatory"]["unit"].clear()
            d = a.digests()
            d["product_policy"]["weight"]["weight"] = 0.0
            d["retained_saves"].clear()
            d["reducer"] = "0" * 64
            with self.subTest(when):
                self.assertEqual(a.digests(), before)
                self.assertEqual(a.products.settings(), settings)
                self.assertEqual(proc.products.settings(), settings)
                self.assertFalse(R._retention("T2", a)(2, "transient")[0])
        bad = proc.products.record_problems({("unit", 1): {"unavailable": {"unit": "x"}}}, {("unit", 1)},
                                            {"chemistry": True, "tracer_mass": True})
        self.assertTrue(bad)                                   # the schema the run uses is unchanged

    def test_a_changed_contract_with_fresh_hashes_is_refused_at_publication(self):
        """Dots, Dec 26 16:49 UTC: the parent makes the inventory and contract from the dump."""
        import hashlib
        from experiments.stg04_3d.driver import processing
        from experiments.stg04_3d.driver.store import _canon, decode, encode
        proc = processing.PairProcessor(os.path.join(self.dir, "c"), dict(self.real), lambda p: self.snap, "r" * 64,
                                        {"reducer": "c" * 64, "reference": "d" * 64}, products=self.policy,
                                        tolerances=self.tol)
        where = os.path.join(self.dir, "absent")
        proc.make(0, where, "s" * 64, None, attempt="process-0-1-first", authenticate=lambda: [])
        att = os.path.join(proc.attempts, "process-0-1-first")
        mf = os.path.join(att, "manifest.json")
        m = decode(json.load(open(mf)))
        inv = decode(m["products"])
        inv["contract"] = dict(inv["contract"], tracer_mass=True)    # claims masses the dump lacks
        enc = encode(inv)
        m["products"] = enc
        psha = hashlib.sha256(json.dumps(enc, sort_keys=True).encode()).hexdigest()
        for k in processing.PASSES:
            f = os.path.join(att, k + ".json")
            env = decode(json.load(open(f)))
            env["identity"]["products_sha256"] = psha
            data = _canon(env).encode()
            os.chmod(f, 0o644)
            open(f, "wb").write(data)
            m["candidates"][k]["sha256"] = hashlib.sha256(data).hexdigest()
        os.chmod(mf, 0o644)
        open(mf, "w").write(_canon(m))
        with self.assertRaises(processing.PairFailed) as e:
            proc.publish(0, where, "s" * 64, None, "process-0-1-first", authenticate=lambda: [])
        self.assertIn("another inventory or contract", str(e.exception))
        self.assertFalse(proc.stores["reducer"].exists("save0000"))
