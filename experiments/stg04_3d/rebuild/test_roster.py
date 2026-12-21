"""Test 4 of the Paper II collection specification (e6313cc), roster and integrity, and plan
section 6.6's regional coverage flag: in both paths and the validator, and the roster built from
records followed by tracer ID. Synthetic: none of this is a native result."""
import copy
import dataclasses
import tempfile
import unittest
import warnings

import numpy as np

from experiments.stg04_3d.driver.store import RecordStore, _canon
from experiments.stg04_3d.fixtures import runs
from experiments.stg04_3d.fixtures.analytic import LAUNCH, PROVENANCE, RUN, RUN_BYTES, T1_BYTES
from experiments.stg04_3d.reducer import pipeline
from experiments.stg04_3d.reducer.test_leaves import CHILD, Builder, root
from experiments.stg04_3d.reference import record
from experiments.stg04_3d.rebuild import roster as R, validate as V
from experiments.stg04_3d.rebuild.test_rebuild import check, fixture, native

CFG = pipeline.Config(floor=PROVENANCE, run=RUN)


def red_fn(s, prev):
    return pipeline.reduce(s, CFG, prev=prev)


def ref_fn(s, prev):
    return record.build(s, PROVENANCE, RUN, prev=prev)


def quiet(fn, *a, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return fn(*a, **kw)


def diff(a, b, tol=0.0, at="", out=None):
    """Where two records differ: exact for keys, types, strings, ints, flags and lengths; floats
    equal (NaN equal to NaN) or within tol relative and absolute."""
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            out.append(f"{at}: keys {sorted(map(str, set(a) ^ set(b)))[:3]}")
        for k in set(a) & set(b):
            diff(a[k], b[k], tol, f"{at}/{k}", out)
    elif isinstance(a, (list, tuple, np.ndarray)) and isinstance(b, (list, tuple, np.ndarray)):
        if len(a) != len(b):
            out.append(f"{at}: lengths {len(a)} {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                diff(x, y, tol, f"{at}[{i}]", out)
    elif isinstance(a, (float, np.floating)) and isinstance(b, (float, np.floating)):
        if not ((np.isnan(a) and np.isnan(b)) or a == b or abs(a - b) <= tol * max(1.0, abs(a), abs(b))):
            out.append(f"{at}: {a!r} {b!r}")
    elif type(a) is not type(b) or a != b:
        out.append(f"{at}: {a!r} {b!r}")
    return out


def rows(dump):
    return {k[1]: v for k, v in dump["records"].items() if k[0] == "tracer"}


class Coverage(unittest.TestCase):
    """Plan section 6.6's union in both paths, recomputed by the validator."""

    def test_every_row_has_a_region_and_the_paths_and_validator_agree(self):
        red, ref = fixture()
        for j, (a, b) in enumerate(zip(red, ref)):
            for t, v in rows(a).items():
                self.assertIn(v["region"], ("in", "unknown", "out"))
                self.assertEqual((v["region"], v["region_terms"]), (rows(b)[t]["region"], rows(b)[t]["region_terms"]))
            self.assertEqual(a["records"][("region", 0)], b["records"][("region", 0)])
            self.assertFalse([p for c, p in V.check_dump(a["records"], native()[j]) if "region" in p])
        g = check(red, ref)
        self.assertTrue(g.passed["paper2"], g.problems["paper2"][:3])

    def test_a_parcel_in_two_regions_is_counted_once(self):
        red, _ = fixture()
        two = [t for t, v in rows(red[29]).items() if len(v["region_terms"]) >= 2]
        self.assertTrue(two)
        ros = R.roster(red, native())
        self.assertEqual(len(ros["qualified"]), len(set(ros["qualified"])))
        self.assertIn(two[0], ros["qualified"])
        self.assertEqual(red[29]["records"][("region", 0)]["n_in"],
                         sum(1 for v in rows(red[29]).values() if v["region"] == "in"))

    def test_both_paths_give_the_same_roster(self):
        red, ref = fixture()
        self.assertEqual(R.roster(red, native()), R.roster(ref, native()))

    def test_a_missing_region_flag_is_a_gap_not_outside(self):
        red, ref = (copy.deepcopy(x) for x in fixture())
        for run in (red, ref):
            t = next(iter(rows(run[5])))
            for f in ("region", "region_terms"):
                del run[5]["records"][("tracer", t)][f]
        g = check(red, ref)
        self.assertFalse(g.passed["paper2"])
        self.assertTrue(g.passed["P1"], g.problems["P1"][:3])            # a Paper II gap only
        self.assertTrue([p for p in g.problems["paper2"] if "region" in p])
        self.assertTrue([p for c, p in R.roster(red, native())["problems"] if "region flag" in p])

    def test_a_shared_wrong_region_fails(self):
        red, ref = (copy.deepcopy(x) for x in fixture())
        for run in (red, ref):
            t = next(t for t, v in rows(run[12]).items() if v["region"] == "in")
            run[12]["records"][("tracer", t)].update(region="out", region_terms=[])
            reg = run[12]["records"][("region", 0)]
            reg["n_in"], reg["n_out"] = reg["n_in"] - 1, reg["n_out"] + 1
        g = check(red, ref)
        self.assertTrue([p for p in g.problems["paper2"] if "recomputed" in p], g.problems["paper2"][:3])

    def test_a_hostless_entrant_in_coverage(self):
        # no group (one DM particle): the tracer at a core's peak is in coverage by the core term
        b = Builder()
        b.set(root(1, 1, 1), CHILD)
        s = b.snapshot([b.cells[root(1, 1, 1)]["pos"], b.cells[root(3, 3, 3)]["pos"]])
        for rec in (quiet(pipeline.reduce, s, CFG), quiet(record.build, s, PROVENANCE, RUN)):
            self.assertFalse([k for k in rec if k[0] == "host"])
            self.assertEqual((rec[("tracer", 10)]["region"], rec[("tracer", 10)]["region_terms"]), ("in", ["core"]))
            self.assertEqual(rec[("tracer", 11)]["region"], "out")


def _dump(t, recs, native_ids):
    """A hand-made save: recs {id: (region, nH)}; native_ids the native inventory."""
    rec = {("tracer", i): {"region": r, "region_terms": [], "nH": n} for i, (r, n) in recs.items()}
    return {"t": t, "records": rec}, {"inventory": {"tracer_ids": sorted(native_ids)}}


def _run(saves):
    run, exp = [], []
    for s in saves:
        if s is None:
            run.append({"t": len(run), "records": None})
            exp.append({"inventory": None})
        else:
            d, e = _dump(len(run), *s)
            run.append(d)
            exp.append(e)
    return run, exp


class Roster(unittest.TestCase):
    """Test 4's cases on hand-made records: statuses kept distinct, each ID counted once."""

    def test_a_warm_never_cooling_entrant(self):
        run, exp = _run([({1: ("out", 1.0)}, [1]), ({1: ("in", 5.0)}, [1]), ({1: ("in", 3.0)}, [1])])
        r = R.roster(run, exp)
        self.assertEqual(r["qualified"], [1])
        self.assertEqual(r["outcome"][1], {"result": "never dense in coverage"})
        self.assertEqual([s for _, s, _ in r["history"][1]], ["in", "in"])   # from its first coverage

    def test_leaving_coverage_while_dense_stays_unresolved(self):
        run, exp = _run([({1: ("in", 500.0)}, [1]), ({1: ("out", 50.0)}, [1]), ({1: ("out", 20.0)}, [1])])
        o = R.roster(run, exp)["outcome"][1]
        self.assertEqual((o["result"], o["reason"]), ("unresolved", "outside coverage"))

    def test_an_exit_is_measured_only_in_coverage_and_keeps_the_gap(self):
        run, exp = _run([({1: ("in", 500.0)}, [1]), None, ({1: ("in", 50.0)}, [1])])
        o = R.roster(run, exp)["outcome"][1]
        self.assertEqual(o, {"result": "exit", "bracket": (0, 2), "gap": "missing save"})
        run, exp = _run([({1: ("in", 500.0)}, [1]), ({1: ("in", 99.999)}, [1])])
        self.assertEqual(R.roster(run, exp)["outcome"][1], {"result": "exit", "bracket": (0, 1), "gap": None})
        run, exp = _run([({1: ("in", 500.0)}, [1]), ({1: ("in", 100.0)}, [1])])      # 100 is still dense
        self.assertEqual(R.roster(run, exp)["outcome"][1]["result"], "dense at the end")

    def test_statuses_are_distinct(self):
        run, exp = _run([({1: ("in", 500.0), 2: ("in", 1.0)}, [1, 2]), ({1: ("unknown", 500.0), 2: ("out", 1.0)}, [1, 2]),
                         None, ({2: ("in", 1.0)}, [2])])
        h = R.roster(run, exp)["history"]
        self.assertEqual([s for _, s, _ in h[1]], ["in", "unknown coverage", "missing save", "lost link"])
        self.assertEqual([s for _, s, _ in h[2]], ["in", "outside coverage", "missing save", "in"])
        self.assertEqual(R.roster(run, exp)["outcome"][1]["reason"], "unknown coverage")

    def test_corrupt_copies_are_problems_not_statuses(self):
        run, exp = _run([({1: ("in", 500.0)}, [1, 2]), ({1: ("in", 500.0), 2: ("in", 1.0)}, [1, 2, 2])])
        p = [x for _, x in R.roster(run, exp)["problems"]]
        self.assertTrue([x for x in p if "tracer 2 is in the native dump but has no row" in x])   # omitted
        self.assertTrue([x for x in p if "repeats a tracer ID" in x])
        run, exp = _run([({1: ("in", 500.0), 3: ("in", 1.0)}, [1])])
        self.assertTrue([x for _, x in R.roster(run, exp)["problems"] if "not in the native dump" in x])

    def test_the_roster_follows_ids_not_order(self):
        a = [({1: ("in", 500.0), 2: ("in", 1.0)}, [1, 2]), ({2: ("in", 1.0), 1: ("in", 50.0)}, [2, 1])]
        run, exp = _run(a)
        r = R.roster(run, exp)
        self.assertEqual(r["outcome"][1]["result"], "exit")
        self.assertEqual(r["outcome"][2]["result"], "never dense in coverage")


class Integrity(unittest.TestCase):
    """Test 4's integrity cases through both paths and the gate."""

    def test_rank_transfer_reorders_rows_and_changes_nothing(self):
        s = runs.sequence(30)[12]
        perm = np.random.default_rng(1).permutation(len(s.tracers["id"]))
        s2 = dataclasses.replace(s, tracers={k: np.asarray(v)[perm] for k, v in s.tracers.items()})
        for fn in (red_fn, ref_fn):
            self.assertEqual(_canon(quiet(fn, s, None)), _canon(quiet(fn, s2, None)))

    def test_periodic_wrapping_changes_nothing(self):
        s = runs.sequence(30)[12]
        tr = dict(s.tracers, pos=np.asarray(s.tracers["pos"], float) + np.array([s.box, -s.box, 2 * s.box]))
        s2 = dataclasses.replace(s, tracers=tr)
        for fn in (red_fn, ref_fn):
            # every key, flag, cell, locator, region and membership the same; a wrapped position
            # differs from the original in its last bits only
            self.assertEqual(diff(quiet(fn, s, None), quiet(fn, s2, None), tol=1e-12), [])

    def test_a_changed_leaf_keeps_the_history(self):
        # the tracer's cell is refined at the second save: its cell index and locator change,
        # its ID and history do not
        # (40 pc root cells, so a child's centre is 17 pc from its parent's: in coverage of the
        # core's peak at both saves)
        b1 = Builder(w0=0.04)
        b1.set(root(1, 1, 1), CHILD)
        p = b1.cells[root(1, 1, 1)]["pos"] - 0.01
        b2 = Builder(w0=0.04)
        kids = b2.refine(root(1, 1, 1), CHILD)
        b2.set(kids[0], dict(CHILD, nH=300.0))                     # the peak is the tracer's child
        snaps = [b1.snapshot([p]), dataclasses.replace(b2.snapshot([p]), t_myr=151.1, cycle=151)]
        for fn in (red_fn, ref_fn):
            run = quiet(runs.reduce_run, snaps, fn)
            a, b = rows(run[0])[10], rows(run[1])[10]
            self.assertNotEqual((a["cell"], a["leaf"]), (b["cell"], b["leaf"]))
            exp = quiet(V.expectations, snaps, LAUNCH, T1_BYTES, RUN_BYTES, decisions=(), horizons=())
            r = R.roster(run, exp)
            self.assertEqual(r["qualified"], [10])
            self.assertEqual([s for _, s, _ in r["history"][10]], ["in", "in"])
            self.assertEqual(r["outcome"][10]["result"], "dense at the end")

    def test_a_restart_gives_identical_records_and_histories(self):
        # stop after save 14, write every record to the store, restart from what is read back
        snaps = runs.sequence(30)
        for fn in (red_fn, ref_fn):
            whole = quiet(runs.reduce_run, snaps, fn)
            with tempfile.TemporaryDirectory() as d:
                st = RecordStore(d)
                first = quiet(runs.reduce_run, snaps[:15], fn)
                for j, x in enumerate(first):
                    st.commit(f"dump{j:03d}", x["records"])
                prev = dict(st.read("dump014"))
                prev["_t"] = snaps[14].t_myr
                rest, back = [], [{**x, "records": st.read(f"dump{j:03d}")} for j, x in enumerate(first)]
                for s in snaps[15:]:
                    rec = quiet(fn, s, prev=prev)
                    rest.append({"t": s.t_myr, "z": s.z, "cycle": s.cycle, "box": s.box, "records": rec})
                    prev = dict(rec)
                    prev["_t"] = s.t_myr
            resumed = back + rest
            self.assertEqual([_canon(x["records"]) for x in resumed], [_canon(x["records"]) for x in whole])
            self.assertEqual(R.roster(resumed, native()), R.roster(whole, native()))

    def test_duplicated_tracer_ids_are_refused(self):
        s = runs.sequence(30)[3]
        ids = np.asarray(s.tracers["id"]).copy()
        ids[1] = ids[0]
        s2 = dataclasses.replace(s, tracers=dict(s.tracers, id=ids))
        for fn in (red_fn, ref_fn):
            with self.assertRaises(ValueError):
                quiet(fn, s2, None)
        e = copy.deepcopy(native()[3])
        e["inventory"]["tracer_ids"].append(e["inventory"]["tracer_ids"][0])
        self.assertTrue([p for c, p in V.check_dump(fixture()[0][3]["records"], e) if c == "P1" and "repeats" in p])

    def test_a_row_omitted_by_both_fails(self):
        red, ref = (copy.deepcopy(x) for x in fixture())
        t = next(iter(rows(red[7])))
        for run in (red, ref):
            del run[7]["records"][("tracer", t)]
        g = check(red, ref)
        self.assertTrue([p for p in g.problems["P1"] if "tracer records" in p], g.problems["P1"][:3])

    def test_swapped_sticky_flags_fail(self):
        # tracer a carries the flag through save 9, then the flag moves to tracer b in both copies
        red, ref = (copy.deepcopy(x) for x in fixture())
        a, b = sorted(rows(red[0]))[:2]
        for run in (red, ref):
            for j, x in enumerate(run):
                x["records"][("tracer", a)]["flag"] = 1 if j <= 9 else 0
                x["records"][("tracer", b)]["flag"] = 0 if j <= 9 else 1
        g = check(red, ref)
        self.assertTrue([p for p in g.problems["P1"] if f"tracer {a}'s sticky flag cleared" in p], g.problems["P1"][:3])

    def test_a_native_copy_that_clears_a_flag_is_rejected(self):
        exp = copy.deepcopy(native())
        t = sorted(exp[0]["tracer_rows"])[0]
        for j, e in enumerate(exp):
            e["tracer_rows"][t]["flag"] = 1 if j < 5 else 0
        g = V.Gate()
        quiet(V.validate, fixture()[0], exp, g, "reducer")
        self.assertTrue([p for p in g.problems["P1"] if "native dump clears" in p])

    def test_an_absent_or_unknown_geometry_status_is_uncovered(self):
        red = fixture()[0]
        for status in (None, {"status": "maybe"}):
            exp = copy.deepcopy(native())
            exp[4]["geometry"] = status
            g = V.Gate()
            quiet(V.validate, red, exp, g, "reducer")
            for c in V.GEOMETRY_CLAIMS:
                self.assertFalse(g.passed[c])
                self.assertTrue(g.uncovered[c])


if __name__ == "__main__":
    unittest.main()
