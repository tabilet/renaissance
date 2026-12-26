"""The Paper II collection specification's checks before T2 (Dots' handoff of 2026-12-21 21:07
UTC; specification at e6313cc, tests 2, 3 and 5, and the per-tracer fields of test 1; Dots'
review of 5a58605): per-tracer phi and level in both paths, the floor-affected decision at T1's
frozen threshold, the floor provenance read from T1's record bytes, the production run's link to
it and every dump's to the run, the native tracer mass kept apart from section 6.3's represented
weight, the recovery rules, and the frozen mask boundaries on tracers. Synthetic: none of this
is a native result."""
import copy
import dataclasses
import hashlib
import json
import unittest
import warnings

import numpy as np

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.fixtures import analytic as A
from experiments.stg04_3d.fixtures.analytic import LAUNCH, PROVENANCE, RUN, RUN_BYTES, T1_BYTES, T1_RECORD
from experiments.stg04_3d.readers import floor as F
from experiments.stg04_3d.reducer import pipeline
from experiments.stg04_3d.reference import record
from experiments.stg04_3d.rebuild import rebuild as rb, validate as V
from experiments.stg04_3d.rebuild.test_rebuild import check, fixture, native

CFG = pipeline.Config(floor=PROVENANCE, run=RUN)
R = dataclasses.replace


def both(snap):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return {"reducer": pipeline.reduce(snap, CFG), "reference": record.build(snap, PROVENANCE, RUN)}


def tracer_cells(snap, n):
    """n tracers in n distinct uniform-grid cells, as (tracer index, cell)."""
    out, seen = [], set()
    for i, c in enumerate(np.asarray(snap.tracers["cell"])):
        if int(c) not in seen:
            seen.add(int(c))
            out.append((i, int(c)))
        if len(out) == n:
            break
    return out


def tracers_of(run, j):
    return {k: v for k, v in run[j]["records"].items() if k[0] == "tracer"}


def mutate(fn):
    """Apply fn to both record sets (two equally wrong reductions) and run the gate."""
    red, ref = (copy.deepcopy(x) for x in fixture())
    for run in (red, ref):
        fn(run)
    return check(red, ref)


class Threshold(unittest.TestCase):
    """Test 2: an explicit threshold (0.25, not 0.5), inclusive, sticky."""

    def test_phi_level_and_affected_in_both_paths(self):
        s = A.snapshot(5)
        phi_c = PROVENANCE.phi_c
        cases = [(0.0, 0, False), (0.1, 0, False), (phi_c, 0, True), (0.6, 0, True), (0.0, 1, True)]
        picks = tracer_cells(s, len(cases) + 1)
        s.gas["phi"] = np.zeros(len(s.gas["mass"]))
        s.tracers["flag"] = np.zeros(len(s.tracers["id"]), int)
        for (i, c), (phi, flag, _) in zip(picks, cases):
            s.gas["phi"][c] = phi
            s.tracers["flag"][i] = flag
        # a level-8 cell with phi = 0: refinement alone is no floor action
        i8, c8 = picks[-1]
        s.gas["level"] = np.asarray(s.gas["level"]).copy()
        s.gas["level"][c8] = 8
        out = both(s)
        for name, rec in out.items():
            for (i, c), (phi, flag, want) in zip(picks, cases):
                r = rec[("tracer", int(s.tracers["id"][i]))]
                self.assertEqual((r["phi"], r["affected"], r["level"]), (phi, want, int(s.gas["level"][c])),
                                 (name, phi, flag))
            r8 = rec[("tracer", int(s.tracers["id"][i8]))]
            self.assertEqual((r8["level"], r8["affected"]), (8, False), name)
            self.assertEqual(rec[("floor", 0)], PROVENANCE.record(), name)
            self.assertEqual(rec[("run", 0)], RUN.identity(), name)
            self.assertEqual(rec[("weight", 0)], RUN.weight(), name)
        self.assertEqual({k: v for k, v in out["reducer"].items() if k[0] == "tracer"},
                         {k: v for k, v in out["reference"].items() if k[0] == "tracer"})

    def test_no_threshold_no_reduction(self):
        s = A.snapshot(6)
        bad = [None, R(PROVENANCE, phi_c=None), R(PROVENANCE, phi_c=1.5), R(PROVENANCE, phi_c=True),
               R(PROVENANCE, t1_record_sha256="not a sha"), R(PROVENANCE, t1_attempt_id=""),
               R(PROVENANCE, t1_inputs_sha256=None), R(PROVENANCE, schema="old"), R(PROVENANCE, mode="floor-off"),
               R(PROVENANCE, mode=F.UNPATCHED, phi_c=None)]               # not written: explicit refusal
        for f in bad:
            with self.subTest(f):
                with self.assertRaises(ValueError):
                    pipeline.reduce(s, pipeline.Config(floor=f, run=RUN))
                with self.assertRaises(ValueError):
                    record.build(s, f, RUN)
        with self.assertRaises(ValueError):
            pipeline.reduce(s)                                      # Config() carries none
        with self.assertRaises(ValueError):
            pipeline.reduce(s, pipeline.Config(floor=PROVENANCE))   # nor a run
        self.assertNotIn("phi_c", pipeline.Config.__dataclass_fields__)   # no stored default
        self.assertIsNone(pipeline.Config().floor)

    def test_from_t1_reads_the_accepted_record_bytes(self):
        f = F.from_t1_bytes(T1_BYTES, hashlib.sha256(T1_BYTES).hexdigest())
        self.assertEqual(f, PROVENANCE)
        self.assertEqual((f.phi_c, f.t1_attempt_id, f.build_sha256), (0.25, "t1-synthetic-attempt", "b" * 64))
        self.assertEqual(f.t1_inputs_sha256, F.digest(T1_RECORD["inputs"]))
        with self.assertRaises(ValueError):                     # other bytes under the accepted digest
            F.from_t1_bytes(T1_BYTES + b" ", hashlib.sha256(T1_BYTES).hexdigest())
        for change in ({"completed": False}, {"patch_accepted": False}, {"phi_c": None}, {"attempt_id": None},
                       {"attempt_sha256": None}, {"inputs": None}, {"binding": {"binaries": {}}}):
            raw = json.dumps(dict(T1_RECORD, **change)).encode()
            with self.subTest(change), self.assertRaises(ValueError):
                F.from_t1_bytes(raw, hashlib.sha256(raw).hexdigest())
        with self.assertRaises(ValueError):                     # no accepted digest: refused
            F.from_t1_bytes(T1_BYTES, None)


class Run(unittest.TestCase):
    """Dots' review of 5a58605, item 1: the production run linked to the accepted T1 record, and
    every dump to the run, checked from bytes, even when both record copies agree."""

    def test_the_launch_record_anchors_both_inputs(self):
        self.assertEqual(F.load(LAUNCH, T1_BYTES, RUN_BYTES), (PROVENANCE, RUN))
        # a valid record of another T1 attempt, with a run manifest made to match it: each is
        # consistent with the other, but neither is what the launch record froze
        other_t1 = json.dumps(dict(T1_RECORD, attempt_id="another-t1-attempt")).encode()
        other_fl = F.from_t1_bytes(other_t1, hashlib.sha256(other_t1).hexdigest())
        other_run = R(RUN, t1_record_sha256=other_fl.t1_record_sha256, t1_attempt_id=other_fl.t1_attempt_id)
        other_manifest = json.dumps(dataclasses.asdict(other_run)).encode()
        F.load(F.Launch(other_fl.t1_record_sha256, hashlib.sha256(other_manifest).hexdigest()),
               other_t1, other_manifest)                         # self-consistent under its own anchor
        for t1, manifest in ((other_t1, other_manifest), (other_t1, RUN_BYTES), (T1_BYTES, other_manifest)):
            with self.subTest(t1=t1 is other_t1, manifest=manifest is other_manifest):
                with self.assertRaises(ValueError):
                    F.load(LAUNCH, t1, manifest)
                with self.assertRaises(ValueError):
                    V.expectations([], LAUNCH, t1, manifest)
        for bad in (F.Launch(None, LAUNCH.run_manifest_sha256), F.Launch(LAUNCH.t1_record_sha256, "x")):
            with self.subTest(bad), self.assertRaises(ValueError):
                F.load(bad, T1_BYTES, RUN_BYTES)

    def test_the_run_must_name_the_accepted_record_and_build(self):
        for r in (R(RUN, build_sha256="9" * 64), R(RUN, t1_record_sha256="8" * 64), R(RUN, t1_attempt_id="x"),
                  R(RUN, run_id=PROVENANCE.t1_attempt_id), R(RUN, n_seeded=0), R(RUN, initial_gas_mass=True),
                  R(RUN, ic_sha256="?")):
            with self.subTest(r), self.assertRaises(ValueError):
                r.check(PROVENANCE)
        with self.assertRaises(ValueError):                     # wrong bytes under the expected digest
            V.expectations([], LAUNCH, T1_BYTES + b"\n", RUN_BYTES)

    def test_a_dump_of_another_run_is_refused_and_fails_the_gate(self):
        s = A.snapshot(7)
        for change in ({"run_id": "other"}, {"build_sha256": "9" * 64}, {"ic_sha256": "8" * 64}):
            t = copy.deepcopy(s)
            t.run = dict(s.run, **change)
            with self.subTest(change):
                with self.assertRaises(ValueError):
                    pipeline.reduce(t, CFG)
                with self.assertRaises(ValueError):
                    record.build(t, PROVENANCE, RUN)
        # both record copies claim the run, but the native dump was written by another
        red, _ = fixture()
        e = copy.deepcopy(native()[4])
        e["native_run"] = dict(e["native_run"], ic_sha256="7" * 64)
        self.assertTrue(any("not written by this run" in p for _, p in V.check_dump(red[4]["records"], e)))


class Provenance(unittest.TestCase):
    """Test 2's rejections at the gate: a provenance or run identity that is missing or not the
    run's, an omitted phi or level, an affected decision the saved fields do not give, applied
    to both sides alike."""

    def test_the_fixture_passes(self):
        self.assertTrue(check(*fixture()).passed["P1"])

    def test_missing_or_other_provenance_fails_p1(self):
        def drop(run):
            del run[3]["records"][("floor", 0)]

        def other(run):
            run[3]["records"][("floor", 0)] = R(PROVENANCE, phi_c=0.3).record()

        def attempt(run):
            run[0]["records"][("floor", 0)]["t1_attempt_id"] = "another"

        def run_id(run):
            run[2]["records"][("run", 0)]["run_id"] = "another-run"
        for fn in (drop, other, attempt, run_id):
            with self.subTest(fn.__name__):
                g = mutate(fn)
                self.assertFalse(g.passed["P1"])
                self.assertTrue(any("provenance" in p or "run identity" in p for p in g.problems["P1"]),
                                g.problems["P1"][:3])

    def test_a_production_dump_without_chemistry_fails_p1(self):
        """Both paths reporting chemistry unavailable alike (a test dump's state) cannot pass a
        production collection (Dots' review of 4fa1679, item 3)."""
        def no_chem(run):
            run[4]["records"][("chemistry", 0)] = {"available": False}
        g = mutate(no_chem)
        self.assertFalse(g.passed["P1"])
        self.assertTrue(any("no chemistry" in p for p in g.problems["P1"]))

    def test_omitted_phi_fails_p1_omitted_level_only_paper2(self):
        def no_phi(run):
            for v in tracers_of(run, 4).values():
                del v["phi"]

        def no_level(run):
            for v in tracers_of(run, 4).values():
                del v["level"]
        g = mutate(no_phi)
        self.assertFalse(g.passed["P1"])
        g = mutate(no_level)
        self.assertTrue(g.passed["P1"], g.problems["P1"][:3])          # P1a is not invalidated
        self.assertFalse(g.passed["paper2"])

    def test_a_wrong_affected_decision_fails(self):
        def flip(run):
            v = next(iter(tracers_of(run, 5).values()))
            v["affected"] = not v["affected"]

        def at_threshold(run):
            v = next(iter(tracers_of(run, 5).values()))
            v["phi"] = PROVENANCE.phi_c                  # equality is affected, but the row says clean
            v["affected"] = False
        for fn in (flip, at_threshold):
            with self.subTest(fn.__name__):
                g = mutate(fn)
                self.assertTrue(any("affected" in p for p in g.problems["P1"]), g.problems["P1"][:3])


class Mass(unittest.TestCase):
    """Test 3, with Dots' review of 5a58605 item 2: the represented weight is the run's
    normalization; the native particle mass is a transport check only."""

    def test_recovery_and_classification(self):
        units = (7,) * 10
        self.assertEqual(rb.mass_recovery(10, 2.0, 20.0), 1.0)         # ten members of weight 2, gas 20
        for bad in (None, 0.0, -1.0, float("nan"), True):
            self.assertIsNone(rb.mass_recovery(10, bad, 20.0))
            self.assertIsNone(rb.mass_recovery(10, 2.0, bad))          # the core's AMR gas mass too
        for rec, status in ((1.0, "assessable"), (2.0, "assessable"), (0.5, "assessable"),
                            (2.0000001, "unassessable"), (0.4999999, "unassessable")):
            with self.subTest(rec):
                self.assertEqual(p1.core_status(p1.LabelledCore(units, rec))[0], status)
        self.assertEqual(p1.core_status(p1.LabelledCore((7,) * 9, 1.0)), ("unassessable", None))
        self.assertEqual(p1.core_status(p1.LabelledCore((7,) * 5 + (8,) * 5, 1.0)), ("ambiguous", None))
        self.assertEqual(p1.core_status(p1.LabelledCore((7,) * 6 + (8,) * 4, 1.0)), ("assessable", 7))
        self.assertEqual(p1.core_status(p1.LabelledCore((8,) * 4 + (7,) * 6, 1.0)), ("assessable", 7))
        # no members: the 1.0 placeholder gives no evidence; the core is unassessable
        self.assertEqual(rb.mass_recovery(0, 2.0, 20.0), 1.0)
        self.assertEqual(p1.core_status(p1.LabelledCore((), rb.mass_recovery(0, 2.0, 20.0))), ("unassessable", None))
        # an unresolved floor crossing takes precedence
        self.assertEqual(p1.core_status(p1.LabelledCore(units, 1.0, unresolved_crossing=True)), ("unresolved", None))
        self.assertEqual(p1.core_status(p1.LabelledCore((), 1.0, unresolved_crossing=True)), ("unresolved", None))

    def test_the_weight_is_the_runs_normalization_not_the_native_mass(self):
        red, _ = fixture()
        w = RUN.weight()["weight"]
        self.assertEqual(w, RUN.initial_gas_mass / RUN.n_seeded)
        native_masses = {v["mass"] for k, v in red[20]["records"].items() if k[0] == "tracer"}
        self.assertNotIn(w, native_masses)                      # the fixture keeps them apart
        self.assertEqual(red[20]["records"][("weight", 0)], RUN.weight())

        def wrong_weight(run):
            for d in run:
                d["records"][("weight", 0)]["weight"] *= 2       # both paths, the same wrong measure
        g = mutate(wrong_weight)
        self.assertTrue(any("tracer weight" in p for p in g.problems["P1"]), g.problems["P1"][:3])

        def drop_tracer(run):
            del run[6]["records"][next(k for k in run[6]["records"] if k[0] == "tracer")]
        self.assertFalse(mutate(drop_tracer).passed["P1"])

    def test_a_boolean_weight_fails_before_scoring(self):
        # a normalization of exactly 1.0, saved in both streams as True (== 1.0 in Python)
        red, _ = fixture()
        e = copy.deepcopy(native()[4])
        e["weight"] = {"initial_gas_mass": 300.0, "n_seeded": 300, "weight": 1.0, "units": "Msun"}
        rec = copy.deepcopy(red[4]["records"])
        rec[("weight", 0)] = dict(e["weight"])
        self.assertFalse([p for c, p in V.check_dump(rec, e) if "tracer weight" in p])
        for f, v in (("weight", True), ("n_seeded", 300.0), ("n_seeded", True), ("initial_gas_mass", float("inf")),
                     ("units", "g")):
            bad = copy.deepcopy(rec)
            bad[("weight", 0)][f] = v
            with self.subTest(f=f, v=v):
                self.assertTrue([p for c, p in V.check_dump(bad, e) if c == "P1" and "tracer weight" in p])

    def test_missing_null_boolean_or_substituted_native_mass_fails_p1(self):
        def removed(run):
            v = next(iter(tracers_of(run, 6).values()))
            del v["mass"]
            v.setdefault("unavailable", {})["mass"] = "the snapshot carries no tracer masses"

        def null(run):
            next(iter(tracers_of(run, 6).values()))["mass"] = None

        def boolean(run):
            next(iter(tracers_of(run, 6).values()))["mass"] = True

        def cell_mass(run):
            # two tracers given one cell's gas mass: finite and positive, but not the native value
            for v in list(tracers_of(run, 6).values())[:2]:
                v["mass"] = 123.0
        for fn in (removed, null, boolean, cell_mass):
            with self.subTest(fn.__name__):
                self.assertFalse(mutate(fn).passed["P1"], fn.__name__)

    def test_a_dump_without_native_masses_or_ids_fails(self):
        red, _ = fixture()
        e = copy.deepcopy(native()[4])
        e["tracer_mass"] = None
        self.assertTrue(any("no tracer masses" in p for _, p in V.check_dump(red[4]["records"], e)))
        e = copy.deepcopy(native()[4])
        e["tracer_mass"].pop(next(iter(e["tracer_mass"])))
        self.assertTrue(any("no native mass for this ID" in p for _, p in V.check_dump(red[4]["records"], e)))
        e = copy.deepcopy(native()[4])
        e["weight"] = dict(e["weight"], n_seeded=e["weight"]["n_seeded"] + 1)
        self.assertTrue(any("the run seeded" in p for _, p in V.check_dump(red[4]["records"], e)))


class RoundTrip(unittest.TestCase):
    """Dots' review of 5a58605, item 3: threshold equality survives the record store's own
    serialization (driver/store.py), with the provenance and the weight."""

    def test_equality_through_the_store(self):
        import tempfile
        from experiments.stg04_3d.driver.store import RecordStore
        s = A.snapshot(9)
        (i, c), = tracer_cells(s, 1)
        s.gas["phi"] = np.zeros(len(s.gas["mass"]))
        s.gas["phi"][c] = PROVENANCE.phi_c
        rec = both(s)["reducer"]
        with tempfile.TemporaryDirectory() as d:
            st = RecordStore(d)
            st.commit("dump", rec)
            back = st.read("dump")
        t = back[("tracer", int(s.tracers["id"][i]))]
        self.assertEqual(t["phi"], PROVENANCE.phi_c)
        self.assertIs(t["affected"], True)
        self.assertEqual(back[("floor", 0)], PROVENANCE.record())
        self.assertEqual(back[("weight", 0)], RUN.weight())
        e = copy.deepcopy(native()[0])
        self.assertFalse([p for p in V._floor_and_mass({k: v for k, v in back.items() if k[0] in ("floor",)}, e)
                          if "floor provenance" in p[1]])


class Boundaries(unittest.TestCase):
    """Test 5: the frozen cuts on a tracer's own record, inclusive, in both paths."""

    def test_e1_and_label_at_the_edges(self):
        s = A.snapshot(8)
        (i1, c1), (i2, c2) = tracer_cells(s, 2)
        for c, T in ((c1, 500.0), (c2, 400.0)):
            s.gas["nH"][c], s.gas["T"][c], s.gas["xH2"][c] = 100.0, T, 1e-4
        for name, rec in both(s).items():
            r1 = rec[("tracer", int(s.tracers["id"][i1]))]
            r2 = rec[("tracer", int(s.tracers["id"][i2]))]
            self.assertEqual((r1["e1"], r1["label"]), (True, False), name)
            self.assertEqual((r2["e1"], r2["label"]), (True, True), name)


if __name__ == "__main__":
    unittest.main()
