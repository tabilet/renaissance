"""The full-cadence gate and the rebuild on the plan's 30-dump fixture (Dots, 0054989 items 2
and 4): both complete paths, coolers and a noncooler, each side validated on its own, IDs and
flags compared exactly, frozen tolerances carried through both comparisons, separate P1, P1b,
P2 and replay results; then outcomes with explicit horizons, zero-tracer units, measured
recovery, empty cores in descendants, lost units, the permitted prefix and links rebuilt
after subsampling."""
import copy
import functools
import unittest
import warnings

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.common.compare import compare
from experiments.stg04_3d.fixtures import runs
from experiments.stg04_3d.rebuild import rebuild as rb, tracks as T, validate as V
from experiments.stg04_3d.reducer import pipeline
from experiments.stg04_3d.reference import record
from experiments.stg04_3d.fixtures.analytic import LAUNCH, PROVENANCE, RUN, RUN_BYTES, T1_BYTES

DEC = ((18.0, 16.0), (22.0, 16.0))
FLOOR = 1e3                       # Msun: below both fixture hosts
A_KEY, B_KEY = 1000, 2500


@functools.lru_cache(maxsize=1)
def fixture():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        snaps = runs.sequence(30)
        red = runs.reduce_run(snaps, lambda s, prev: pipeline.reduce(s, pipeline.Config(floor=PROVENANCE, run=RUN), prev=prev))
        ref = runs.reduce_run(snaps, lambda s, prev: record.build(s, PROVENANCE, RUN, prev=prev))
    return red, ref


def runs_copy():
    red, ref = fixture()
    return copy.deepcopy(red), copy.deepcopy(ref)


@functools.lru_cache(maxsize=1)
def native():
    """The expectations read from the native dumps, independently of both paths."""
    return V.expectations(runs.sequence(30), LAUNCH, T1_BYTES, RUN_BYTES)


def expected(run=None):
    return native()


def host(run, j, key):
    return run[j]["records"][("host", key)]


def check(red, ref, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        kw.setdefault("mass_floor", FLOOR)
        return rb.full_cadence_check(red, ref, expected(), decisions=DEC, **kw)


class Gate(unittest.TestCase):
    def test_both_complete_paths_pass_p1_and_replay_and_defer_p1b_and_p2(self):
        g = check(*fixture())
        self.assertEqual(g.passed, {"P1": True, "P1b": False, "replay": True, "P2": False, "paper2": True}, (g.problems["P1"][:3], g.problems["replay"][:3]))
        self.assertTrue(all("SciPy" in p for p in g.problems["P2"]))
        self.assertTrue(all("R5" in p for p in g.problems["P1b"]))

    def test_the_fixture_has_a_cooler_and_a_noncooler(self):
        red, _ = fixture()
        self.assertEqual(len(red), 30)
        lab = lambda j: [k for k in red[j]["records"] if k[0] == "labelled"]
        self.assertTrue(lab(26))
        b = host(red, 26, B_KEY)
        self.assertFalse(any(T.inside(b, red[26]["records"][k]["centre"], 2.0) for k in lab(26)))

    def test_empty_runs_and_a_wrong_grid_fail(self):
        with self.assertRaises(ValueError):
            rb.full_cadence_check([], [], [], mass_floor=FLOOR)
        g = rb.full_cadence_check([], [], expected(), mass_floor=FLOOR)
        self.assertFalse(any(g.passed.values()))
        red, ref = runs_copy()
        for d in (red, ref):            # equal length on both sides, the same wrong time
            d[5]["t"] += 0.5
        g = check(red, ref)
        self.assertFalse(g.schedule_ok)
        self.assertFalse(any(g.passed.values()))

    def test_ids_compare_exactly(self):
        k = ("tracer", 1)
        self.assertFalse(compare({k: {"id": 1_000_000}}, {k: {"id": 1_000_001}}, rtol=1e-6).agree)
        self.assertFalse(compare({k: {"n": 3}}, {k: {"n": 3.0}}).agree)
        red, ref = runs_copy()
        ids = host(ref, 4, A_KEY)["dm_ids"]
        ids[-1] += 1
        g = check(red, ref)
        self.assertFalse(g.passed["P1"])
        self.assertTrue(any("dm_ids" in p for p in g.problems["P1"]))

    def test_a_common_omission_is_caught_by_validation(self):
        red, ref = runs_copy()
        for run in (red, ref):
            del host(run, 5, A_KEY)["r0.1_gas_net"]
        g = check(red, ref)
        self.assertFalse(g.passed["P1"])
        self.assertTrue(any("r0.1_gas_net missing with no reason" in p for p in g.problems["P1"]))

    def test_one_sided_errors_in_each_direction(self):
        red, ref = runs_copy()
        del host(red, 7, B_KEY)["r0.2_dm_in"]                          # reducer lacks a field
        ref[12]["records"][("labelled", 7)] = dict(ref[12]["records"][next(k for k in ref[12]["records"]
                                                                         if k[0] == "core")])
        g = check(red, ref)
        self.assertFalse(g.passed["replay"])
        self.assertFalse(g.passed["P1"])                                # the extra key
        self.assertTrue(any("one side only" in p for p in g.problems["P1"]))

    def test_a_replay_only_drift_leaves_p1_standing(self):
        red, ref = runs_copy()
        host(ref, 12, A_KEY)["r0.1_dm_in"] *= 1.01
        g = check(red, ref)
        self.assertTrue(g.passed["P1"])
        self.assertFalse(g.passed["replay"])

    def test_frozen_tolerances_reach_both_comparisons(self):
        red, ref = runs_copy()
        for j in range(len(ref)):
            for k, v in ref[j]["records"].items():
                if k[0] == "host" and "M200" in v:
                    v["M200"] *= 1 + 1e-4
        self.assertFalse(check(red, ref).passed["P1"])
        loose = {"M200": (1e-3, 0.0), "growth": (1e-2, 0.0)}
        self.assertTrue(check(red, ref, tolerances=loose).passed["P1"])

    def test_a_missed_dump_is_a_gap_for_every_claim(self):
        red, ref = runs_copy()
        for run in (red, ref):
            run[3]["records"], run[3]["reason"] = None, "failed verification"
        g = check(red, ref)
        self.assertFalse(any(g.passed.values()))
        self.assertTrue(any("failed verification" in p for p in g.problems["P1"]))


class Outcomes(unittest.TestCase):
    def out(self, run, dz=18.0, hz=16.0):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = rb.rebuild(run, dz, hz, FLOOR)
        return {k[3]: v["outcome"] for k, v in res.items() if k[0] == "outcome"}, res

    def test_explicit_horizons(self):
        red, _ = fixture()
        o16, _ = self.out(red, 18.0, 16.0)
        o15, _ = self.out(red, 18.0, 15.0)
        self.assertEqual((o16[A_KEY], o16[B_KEY]), (p1.POSITIVE, p1.NEGATIVE))
        # B's first qualifying core is at z = 15: it changes only the z = 15 horizon
        self.assertEqual(o15[B_KEY], p1.POSITIVE)
        with self.assertRaises(TypeError):
            rb.rebuild(red, 18.0)                   # no default horizon or floor

    def test_units_with_no_assigned_tracers_are_included(self):
        red, _ = runs_copy()
        for k, v in red[19]["records"].items():
            if k[0] == "unit" and v["unit"] == B_KEY:
                v["unit"] = -1
        o, _ = self.out(red)
        self.assertEqual(o[B_KEY], p1.NEGATIVE)

    def test_measured_recovery_0_4_makes_the_majority_core_unknown(self):
        red, _ = runs_copy()
        for j in range(20, 27):
            for k, v in red[j]["records"].items():
                if k[0] == "labelled":
                    v["mass"] *= 2.5                  # recovery near 0.4
                    self.assertGreaterEqual(len(v["members"]), 10)
        o, _ = self.out(red)
        self.assertEqual(o[A_KEY], p1.UNKNOWN)

    def test_an_empty_core_in_the_descendant_makes_the_unit_unknown(self):
        red, _ = runs_copy()
        for j in range(20, 27):
            for k, v in red[j]["records"].items():
                if k[0] == "labelled":
                    v["members"] = []
        o, _ = self.out(red)
        self.assertEqual(o[A_KEY], p1.UNKNOWN)
        self.assertEqual(o[B_KEY], p1.NEGATIVE)

    def test_a_lost_unit_is_unknown(self):
        red, _ = runs_copy()
        del red[24]["records"][("host", B_KEY)]
        o, res = self.out(red)
        self.assertEqual(o[B_KEY], p1.UNKNOWN)
        self.assertTrue(res[("outcome", 18.0, 16.0, B_KEY)]["lost"])

    def test_first_crossing_floor_history(self):
        red, _ = runs_copy()
        first = next(j for j in range(20, 27) if any(k[0] == "labelled" for k in red[j]["records"]))
        for k, v in red[first]["records"].items():
            if k[0] == "labelled":
                v["floor"] = True                      # floor-affected when first seen only
        o, _ = self.out(red)
        self.assertEqual(o[A_KEY], p1.UNKNOWN)         # an unresolved crossing, carried on

    def test_features_use_the_permitted_prefix_only(self):
        red, _ = runs_copy()
        _, before = self.out(red)
        for j in range(20, 30):
            for k, v in red[j]["records"].items():
                if k[0] == "host":
                    v["M200"] *= 3.0
                    v["r0.1_gas_net"] = -1e9
        _, after = self.out(red)
        self.assertEqual(before[("feature", 18.0, A_KEY)], after[("feature", 18.0, A_KEY)])

    def test_pre_crossing_flux_window(self):
        red, _ = fixture()
        _, res = self.out(red)
        f = res[("feature", 18.0, A_KEY)]
        first = next(j for j in range(30) if host(red, j, A_KEY)["proxy"] <= rb.PROXY_THRESHOLD)
        self.assertEqual(f["first_crossing_t"], red[first]["t"])
        self.assertEqual(f["r0.1_n_samples"], first)
        self.assertGreaterEqual(first, 3)

    def test_links_and_backward_differences_rebuilt_after_subsampling(self):
        red, _ = fixture()
        keep = sorted(set(range(0, 30, 4)) | {6, 19, 26, 29})
        sub = rb.subsample(red, keep)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = rb.rebuild(sub, 18.0, 16.0, FLOOR)
        j = keep.index(19)
        R, Rp = host(red, 19, A_KEY)["R200"], host(red, keep[j - 1], A_KEY)["R200"]
        v_s = (R - Rp) / (red[19]["t"] - red[keep[j - 1]]["t"]) / rb.KMS_KPC_MYR
        got = res[("backward", red[19]["t"], A_KEY)]
        self.assertAlmostEqual(got["v_s"], v_s)
        self.assertNotAlmostEqual(got["v_s"], host(red, 19, A_KEY)["v_s"])   # not copied
        f = res[("feature", 18.0, A_KEY)]
        self.assertLessEqual(f["r0.1_n_samples"], len([k for k in keep if k < 19]))

    def test_a_changed_smallest_id_keeps_the_lineage(self):
        red, _ = runs_copy()
        for j in range(21, 30):
            recs = red[j]["records"]
            h = recs.pop(("host", A_KEY))
            h["dm_ids"] = [i for i in h["dm_ids"] if i != A_KEY]
            recs[("host", h["dm_ids"][0])] = h
        o, res = self.out(red)
        self.assertEqual(o[A_KEY], p1.POSITIVE)
        self.assertFalse(res[("outcome", 18.0, 16.0, A_KEY)]["lost"])


if __name__ == "__main__":
    unittest.main()
