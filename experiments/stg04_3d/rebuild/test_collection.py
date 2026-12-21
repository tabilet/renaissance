"""The Paper II collection specification's checks before T2 (Dots' handoff of 2026-12-21 21:07
UTC; specification at e6313cc, tests 2, 3 and 5, and the per-tracer fields of test 1): per-tracer
phi and level in both paths, the floor-affected decision at T1's frozen threshold, the floor
provenance, the native tracer mass and the recovery rules, and the frozen mask boundaries on
tracers. Synthetic: none of this is a native result."""
import copy
import unittest
import warnings

import numpy as np

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.fixtures import analytic as A
from experiments.stg04_3d.fixtures.analytic import PROVENANCE
from experiments.stg04_3d.readers import floor as F
from experiments.stg04_3d.reducer import pipeline
from experiments.stg04_3d.reference import record
from experiments.stg04_3d.rebuild import rebuild as rb, validate as V
from experiments.stg04_3d.rebuild.test_rebuild import check, fixture

CFG = pipeline.Config(floor=PROVENANCE)


def both(snap):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return {"reducer": pipeline.reduce(snap, CFG), "reference": record.build(snap, PROVENANCE)}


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
        self.assertEqual({k: v for k, v in out["reducer"].items() if k[0] == "tracer"},
                         {k: v for k, v in out["reference"].items() if k[0] == "tracer"})

    def test_no_threshold_no_reduction(self):
        s = A.snapshot(6)
        bad = [None, F.Floor(F.PATCHED, None, "a" * 64, "x", "b" * 64),
               F.Floor(F.PATCHED, 1.5, "a" * 64, "x", "b" * 64),
               F.Floor(F.PATCHED, 0.25, "not a sha", "x", "b" * 64),
               F.Floor(F.PATCHED, 0.25, "a" * 64, "", "b" * 64),
               F.Floor(F.PATCHED, 0.25, "a" * 64, "x", "b" * 64, schema="old"),
               F.Floor("floor-off", 0.25, "a" * 64, "x", "b" * 64),
               F.Floor(F.UNPATCHED, None, None, None, None)]          # not written: explicit refusal
        for f in bad:
            with self.subTest(f):
                with self.assertRaises(ValueError):
                    pipeline.reduce(s, pipeline.Config(floor=f))
                with self.assertRaises(ValueError):
                    record.build(s, f)
        with self.assertRaises(ValueError):
            pipeline.reduce(s)                                      # Config() carries none
        self.assertNotIn("phi_c", pipeline.Config.__dataclass_fields__)   # no stored default
        self.assertIsNone(pipeline.Config().floor)

    def test_from_t1(self):
        rec = {"completed": True, "patch_accepted": True, "phi_c": 0.003, "attempt_id": "abc",
               "binding": {"binaries": {"patched": "c" * 64}}}
        f = F.from_t1(rec, "d" * 64)
        self.assertEqual((f.phi_c, f.attempt_id, f.build_sha256, f.t1_record_sha256), (0.003, "abc", "c" * 64, "d" * 64))
        for change in ({"completed": False}, {"patch_accepted": False}, {"phi_c": None}, {"attempt_id": None},
                       {"binding": {"binaries": {}}}):
            with self.subTest(change), self.assertRaises(ValueError):
                F.from_t1(dict(rec, **change), "d" * 64)


def tracers_of(run, j):
    return {k: v for k, v in run[j]["records"].items() if k[0] == "tracer"}


class Provenance(unittest.TestCase):
    """Test 2's rejections at the gate: a provenance that is missing or not the run's, an omitted
    phi or level, an affected decision the saved fields do not give, applied to both sides."""

    def mutate(self, fn):
        red, ref = (copy.deepcopy(x) for x in fixture())
        for run in (red, ref):
            fn(run)
        return check(red, ref)

    def test_the_fixture_passes(self):
        self.assertTrue(check(*fixture()).passed["P1"])

    def test_missing_or_other_provenance_fails_p1(self):
        def drop(run):
            del run[3]["records"][("floor", 0)]

        def other(run):
            run[3]["records"][("floor", 0)] = F.Floor(F.PATCHED, 0.3, "a" * 64, "synthetic-fixture",
                                                      "b" * 64).record()

        def attempt(run):
            run[0]["records"][("floor", 0)]["attempt_id"] = "another"
        for fn in (drop, other, attempt):
            with self.subTest(fn.__name__):
                g = self.mutate(fn)
                self.assertFalse(g.passed["P1"])
                self.assertTrue(any("floor provenance" in p for p in g.problems["P1"]), g.problems["P1"][:3])

    def test_omitted_phi_fails_p1_omitted_level_only_paper2(self):
        def no_phi(run):
            for v in tracers_of(run, 4).values():
                del v["phi"]

        def no_level(run):
            for v in tracers_of(run, 4).values():
                del v["level"]
        g = self.mutate(no_phi)
        self.assertFalse(g.passed["P1"])
        g = self.mutate(no_level)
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
                g = self.mutate(fn)
                self.assertTrue(any("affected" in p for p in g.problems["P1"]), g.problems["P1"][:3])


class Mass(unittest.TestCase):
    """Test 3: represented tracer mass against the native dataset, and the frozen P1 rules."""

    def test_recovery_and_classification(self):
        units = (7,) * 10
        self.assertEqual(rb.mass_recovery([2.0] * 10, 20.0), 1.0)
        self.assertEqual(rb.mass_recovery(list(reversed([1.5, 2.5] * 5)), 20.0), 1.0)
        for rec, status in ((1.0, "assessable"), (2.0, "assessable"), (0.5, "assessable"),
                            (2.0000001, "unassessable"), (0.4999999, "unassessable")):
            with self.subTest(rec):
                self.assertEqual(p1.core_status(p1.LabelledCore(units, rec))[0], status)
        self.assertEqual(p1.core_status(p1.LabelledCore((7,) * 9, 1.0)), ("unassessable", None))
        self.assertEqual(p1.core_status(p1.LabelledCore((7,) * 5 + (8,) * 5, 1.0)), ("ambiguous", None))
        self.assertEqual(p1.core_status(p1.LabelledCore((7,) * 6 + (8,) * 4, 1.0)), ("assessable", 7))
        # no members: the 1.0 placeholder gives no evidence; the core is unassessable
        self.assertEqual(rb.mass_recovery([], 20.0), 1.0)
        self.assertEqual(p1.core_status(p1.LabelledCore((), rb.mass_recovery([], 20.0))), ("unassessable", None))
        # an unresolved floor crossing takes precedence
        self.assertEqual(p1.core_status(p1.LabelledCore(units, 1.0, unresolved_crossing=True)), ("unresolved", None))
        self.assertEqual(p1.core_status(p1.LabelledCore((), 1.0, unresolved_crossing=True)), ("unresolved", None))
        self.assertIsNone(rb.mass_recovery([2.0, None], 20.0))

    def mutate(self, fn):
        red, ref = (copy.deepcopy(x) for x in fixture())
        for run in (red, ref):
            fn(run)
        return check(red, ref)

    def test_missing_zero_or_substituted_mass_fails_p1(self):
        def removed(run):
            v = next(iter(tracers_of(run, 6).values()))
            del v["mass"]
            v.setdefault("unavailable", {})["mass"] = "the snapshot carries no tracer masses"

        def zero(run):
            next(iter(tracers_of(run, 6).values()))["mass"] = 0.0

        def cell_mass(run):
            # two tracers in one cell given that cell's gas mass: finite, positive, not native
            for v in list(tracers_of(run, 6).values())[:2]:
                v["mass"] = 123.0
        for fn in (removed, zero, cell_mass):
            with self.subTest(fn.__name__):
                g = self.mutate(fn)
                self.assertFalse(g.passed["P1"], fn.__name__)

    def test_a_dump_without_native_masses_fails(self):
        red, _ = fixture()
        from experiments.stg04_3d.rebuild.test_rebuild import native
        e = copy.deepcopy(native()[4])
        e["tracer_mass"] = None
        self.assertTrue(any("no tracer masses" in p for _, p in V.check_dump(red[4]["records"], e)))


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
