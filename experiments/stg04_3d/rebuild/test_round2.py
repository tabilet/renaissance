"""Dots, b31a858 items 1, 3 and 4: completeness against the native dumps, justified
availability, P2 charging and the complete rebuild in the gate; strict-majority follow-up,
ancestry over every progenitor, DM growth from the reducer history, valid samples and the
sealed features; the mass floor, missed dumps, floored entrants and uncertain first events in
the hazard."""
import copy
import unittest
import warnings

import numpy as np

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.fixtures import runs
from experiments.stg04_3d.fixtures.analytic import LAUNCH, PROVENANCE, RUN, RUN_BYTES, T1_BYTES
from experiments.stg04_3d.rebuild import history as Hs, prefix, rebuild as rb, tracks as T, validate as V
from experiments.stg04_3d.rebuild.test_history import BOX, core, dump, host as mk, ids
from experiments.stg04_3d.rebuild.test_prefix import models
from experiments.stg04_3d.rebuild.test_rebuild import (A_KEY, B_KEY, DEC, FLOOR, check, expected, fixture,
                                                       host, runs_copy)


def quiet(f, *a, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return f(*a, **kw)


class Completeness(unittest.TestCase):
    """Item 1."""

    def test_emptied_records_on_both_sides_fail(self):
        red, ref = runs_copy()
        for run in (red, ref):
            for d in run:
                d["records"] = {}
        g = quiet(check, red, ref)
        self.assertFalse(g.passed["P1"])
        self.assertFalse(g.passed["P2"])
        self.assertTrue(any("no inventory record" in p for p in g.problems["P1"]))

    def test_the_same_tracer_and_unit_deleted_on_both_sides_fail(self):
        red, ref = runs_copy()
        t = next(k for k in red[19]["records"] if k[0] == "tracer")
        for run in (red, ref):
            del run[19]["records"][t]
            del run[19]["records"][("unit", t[1])]
        g = quiet(check, red, ref)
        self.assertFalse(g.passed["P1"])
        self.assertTrue(any("tracer records" in p for p in g.problems["P1"]))
        self.assertTrue(any("unit records" in p for p in g.problems["P1"]))

    def test_an_inventory_that_disagrees_with_the_native_dump_fails(self):
        red, ref = runs_copy()
        for run in (red, ref):
            run[4]["records"][("inventory", 0)]["n_fine"] = 0
        g = quiet(check, red, ref)
        self.assertTrue(any("n_fine differs from the native dump" in p for p in g.problems["P1"]))

    def test_a_first_detection_reason_excuses_only_backward_differences_with_no_progenitor(self):
        red, ref = runs_copy()
        for run in (red, ref):
            h = host(run, 9, A_KEY)
            h["unavailable"]["r0.1_gas_net"] = rb_first()
            del h["r0.1_gas_net"]
        g = quiet(check, red, ref)
        self.assertTrue(any("r0.1_gas_net unavailable" in p for p in g.problems["P1"]))
        red, ref = runs_copy()
        for run in (red, ref):
            h = host(run, 9, A_KEY)                   # has a main progenitor at dump 8
            h["unavailable"]["v_s"] = rb_first()
            del h["v_s"]
        g = quiet(check, red, ref)
        self.assertTrue(any("v_s unavailable" in p for p in g.problems["replay"]))

    def test_a_failed_centre_cannot_be_claimed_for_a_converged_aperture(self):
        red, ref = runs_copy()
        for run in (red, ref):
            h = host(run, 9, A_KEY)
            del h["ap_K_res"]
            h["unavailable"]["ap_K_res"] = V.NO_CENTRE
        g = quiet(check, red, ref)
        self.assertTrue(any("ap_K_res unavailable" in p for p in g.problems["replay"]))
        self.assertTrue(quiet(check, *fixture()).unknown_coverage)       # host B, honestly

    def test_a_p2_row_missing_on_one_side_is_charged_to_p2_only(self):
        red, ref = runs_copy()
        del red[3]["records"][("p2", 0)]
        g = quiet(check, red, ref)
        self.assertTrue(g.passed["P1"], g.problems["P1"][:3])
        self.assertTrue(any("no P2 row" in p for p in g.problems["P2"]))
        self.assertTrue(any("one side only" in p for p in g.problems["P2"]))

    def test_a_bare_schedule_or_a_missing_horizon_is_not_enough(self):
        red, ref = fixture()
        sched = [(d["t"], d["cycle"]) for d in red]
        g = quiet(rb.full_cadence_check, red, ref, sched, decisions=DEC, mass_floor=FLOOR)
        self.assertFalse(any(g.passed.values()))
        snaps = [s for s in runs.sequence(30) if s.z != 16.0]
        with self.assertRaises(ValueError):
            V.expectations(snaps, LAUNCH, T1_BYTES, RUN_BYTES)

    def test_the_gate_needs_the_complete_rebuild_and_ledger(self):
        red, ref = fixture()
        with self.assertRaises(ValueError):
            rb.full_cadence_check(red, ref, expected(), decisions=DEC)
        res = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)
        kinds = {k[0] for k in res}
        self.assertTrue({"ledger", "track_bracket", "core_track", "backward"} <= kinds)
        e2 = res[("bracket", 18.0, A_KEY, "E2")]
        for f in ("loss_lower_t", "loss_upper_t", "loss_widened"):
            self.assertIn(f, e2)
        self.assertTrue(quiet(check, red, ref).v1_pass.startswith("not run"))

    def test_removing_every_labelled_region_after_z18_fails(self):
        # Dots, acf95f1 item 1: on both sides, with the tracers' label flags left as they were
        red, ref = runs_copy()
        di = rb._index(red, 18.0)
        for run in (red, ref):
            for d in run[di + 1:]:
                d["records"] = {k: v for k, v in d["records"].items() if k[0] != "labelled"}
        g = quiet(check, red, ref)
        self.assertFalse(g.passed["P1"])
        self.assertTrue(any("labelled components hold 0 cells" in p for p in g.problems["P1"]))
        self.assertTrue(any("label True but in 0 labelled components" in p for p in g.problems["P1"]))

    def test_an_unknown_member_in_a_labelled_component_fails(self):
        # Dots, 22ffe5d item 2: one nonexistent tracer appended to each of A's labelled
        # components through z = 16, on both sides; mask totals and every flag still agree
        red, ref = runs_copy()
        z16 = next(j for j, d in enumerate(red) if d["z"] == 16.0)
        for run in (red, ref):
            for d in run[:z16 + 1]:
                for k, v in d["records"].items():
                    if k[0] == "labelled":
                        v["members"] = list(v["members"]) + [9_999_999]
        g = quiet(check, red, ref)
        self.assertFalse(g.passed["P1"])
        self.assertTrue(any("lists tracer 9999999, which the native dump does not hold" in p
                            for p in g.problems["P1"]))
        e = expected()[z16]
        rec = dict(red[z16]["records"])
        t = next(k for k in rec if k[0] == "tracer")
        del rec[t]                                         # a native tracer with no record
        self.assertTrue(any("has no tracer record" in p for _, p in V.check_dump(rec, e, red[z16])))

    def test_a_tracerless_component_still_counts_its_cells(self):
        red, ref = runs_copy()
        for run in (red, ref):
            k = next(k for k in run[12]["records"] if k[0] == "core")
            run[12]["records"][k]["n_cells"] -= 1            # one cell short of the native mask
        g = quiet(check, red, ref)
        self.assertTrue(any("core components hold" in p for p in g.problems["P1"]))

    def test_a_unit_on_a_missing_host_and_a_wrong_redshift_or_kept_flag_fail(self):
        red, ref = runs_copy()
        di = rb._index(red, 18.0)
        for run in (red, ref):
            u = next(k for k in run[di]["records"] if k[0] == "unit")
            run[di]["records"][u]["unit"] = 777
            run[5]["z"] += 0.01
            run[5]["records"][("inventory", 0)]["z"] += 0.01
            run[6]["records"][("inventory", 0)]["kept"] = not run[6]["records"][("inventory", 0)]["kept"]
        g = quiet(check, red, ref)
        p1s = g.problems["P1"]
        self.assertTrue(any("assigned to host 777" in p for p in p1s))
        self.assertTrue(any("redshift" in p and "dump 5" in p for p in p1s))
        self.assertTrue(any("kept flag" in p for p in p1s))

    def test_a_ledger_difference_fails_p1(self):
        red, ref = runs_copy()
        for j in range(0, 3):                       # host B born below the floor on one side
            host(ref, j, B_KEY)["M200"] = 1.0
        g = quiet(check, red, ref)
        self.assertTrue(any("ledger" in p for p in g.problems["P1"]))


def rb_first():
    return "first detection or no main progenitor holding more than half"


class CoreTracks(unittest.TestCase):
    """Dots, acf95f1 item 1: plan 6.6 item 7's core links."""

    def lab(self, members, e2=False):
        c = core((1, 1, 1), e2=e2)
        c["members"] = list(members)
        return c

    def run_of(self, *cores_per_dump):
        return [dump(float(t), [mk(ids(0), (1, 1, 1))], cores=cs) for t, cs in enumerate(cores_per_dump)]

    def test_a_7_3_split_keeps_the_id_on_the_larger_child(self):
        run = self.run_of([self.lab(range(10))], [self.lab(range(7)), self.lab(range(7, 10))])
        tr = rb.core_tracks(run, T.Tracks(run))
        cores = {k: v for k, v in tr.items() if k[0] == "core"}
        self.assertEqual(len(cores), 2)
        main = cores[("core", 0.0, 100)]
        self.assertEqual(main["n_seen"], 2)                       # one track, counted once a dump
        child = cores[("core", 1.0, 101)]
        self.assertEqual(child["parents"], [["core", 0.0, 100]])

    def test_a_merger_records_every_parent(self):
        run = self.run_of([self.lab(range(6)), self.lab(range(6, 10))], [self.lab(range(10))])
        tr = {k: v for k, v in rb.core_tracks(run, T.Tracks(run)).items() if k[0] == "core"}
        merged = tr[("core", 0.0, 100)]                           # the parent holding most tracers
        self.assertEqual(merged["n_seen"], 2)
        self.assertEqual(merged["merged_from"], [[1.0, "core", 0.0, 101]])
        self.assertEqual(merged["parents"], [])                     # no parent at birth

    def test_e2_brackets_tell_a_continuous_e2_from_an_intervening_loss(self):
        on = self.run_of(*[[self.lab(range(10), e2=True)] for _ in range(3)])
        gap = self.run_of([self.lab(range(10), e2=True)], [self.lab(range(10), e2=False)],
                          [self.lab(range(10), e2=True)])
        a = rb.core_tracks(on, T.Tracks(on))[("core", 0.0, 100)]["E2"]
        b = rb.core_tracks(gap, T.Tracks(gap))[("core", 0.0, 100)]["E2"]
        self.assertEqual((a["loss_lower_t"], a["loss_upper_t"]), (None, None))
        self.assertEqual((b["loss_lower_t"], b["loss_upper_t"]), (0.0, 1.0))


class CoreTrackEdges(unittest.TestCase):
    """Dots, 22ffe5d item 3."""

    def lab(self, members, e2=False):
        c = core((1, 1, 1), e2=e2)
        c["members"] = list(members)
        return c

    def test_a_missed_dump_is_censored_not_an_e2_loss(self):
        gap = {"t": 1.0, "z": 29.0, "cycle": 1, "box": BOX, "records": None}
        run = [dump(0.0, [mk(ids(0), (1, 1, 1))], cores=[self.lab(range(10), e2=True)]), gap,
               dump(2.0, [mk(ids(0), (1, 1, 1))], cores=[self.lab(range(10), e2=True)])]
        tr = rb.core_tracks(run, T.Tracks(run))
        old = tr[("core", 0.0, 100)]
        self.assertEqual((old["E2"]["loss_lower_t"], old["E2"]["loss_upper_t"]), (None, None))
        self.assertEqual((old["present"]["loss_lower_t"], old["present"]["loss_upper_t"]), (None, None))
        self.assertTrue(tr[("core", 2.0, 100)]["present"]["left_censored"])   # new ID after the gap

    def test_a_later_merger_keeps_the_measured_onsets(self):
        # Dots, d9cf915 item 1: a verified empty dump 0; two E2-positive cores of six and four
        # tracers at dump 1; merged at dump 2. The six-tracer ID continues with its onsets
        # (0, 1] for presence and E2, and the merger is recorded apart
        e = lambda m: self.lab(m, e2=True)
        run = [dump(0.0, [mk(ids(0), (1, 1, 1))]),
               dump(1.0, [mk(ids(0), (1, 1, 1))], cores=[e(range(6)), e(range(6, 10))])]
        before = rb.core_tracks(run, T.Tracks(run))[("core", 1.0, 100)]
        run.append(dump(2.0, [mk(ids(0), (1, 1, 1))], cores=[e(range(10))]))
        after = rb.core_tracks(run, T.Tracks(run))[("core", 1.0, 100)]
        for ep in ("present", "E2"):
            self.assertEqual((before[ep]["lower_t"], before[ep]["upper_t"]), (0.0, 1.0), ep)
            self.assertEqual((after[ep]["lower_t"], after[ep]["upper_t"], after[ep]["left_censored"]),
                             (0.0, 1.0, False), ep)
        self.assertEqual(after["merged_from"], [[2.0, "core", 1.0, 101]])
        self.assertEqual(after["n_seen"], 2)

    def test_an_observed_absence_brackets_the_onset(self):
        run = [dump(0.0, [mk(ids(0), (1, 1, 1))]),
               dump(1.0, [mk(ids(0), (1, 1, 1))], cores=[self.lab(range(10))]),
               dump(2.0, [mk(ids(0), (1, 1, 1))], cores=[self.lab(range(10))])]
        p = rb.core_tracks(run, T.Tracks(run))[("core", 1.0, 100)]["present"]
        self.assertEqual((p["lower_t"], p["upper_t"], p["left_censored"]), (0.0, 1.0, False))
        # an observed end is a loss: the next retained dump shows no such core
        run.append(dump(3.0, [mk(ids(0), (1, 1, 1))]))
        p = rb.core_tracks(run, T.Tracks(run))[("core", 1.0, 100)]["present"]
        self.assertEqual((p["loss_lower_t"], p["loss_upper_t"]), (2.0, 3.0))


class DMSensitivity(unittest.TestCase):
    """Dots, 22ffe5d item 5: the DM-centred aperture rebuilt from the retained DM centres."""

    def test_its_velocity_and_supply_come_from_the_retained_centres(self):
        pc = 1e-3
        hs = []
        for t, x in ((0.0, 0.0), (1.0, 0.0), (2.0, 2 * pc)):
            h = mk(ids(0), (1.0 + x, 1, 1))
            h["ap_converged"] = False                     # independent of the gas centre
            h["apdm_shell"] = {"dr": 0.005, "centre": h["centre"],
                               "gas": {"d": [[0.02, 0, 0]], "v": [[0.0, 0, 0]], "m": [1.0]},
                               "dm": {"d": [], "v": [], "m": []}}
            hs.append(dump(t, [h]))
        res = rb.backward_differences(rb.subsample(hs, [0, 2]), T.Tracks(rb.subsample(hs, [0, 2])))
        v = res[(1, ("host", 0))]
        per_step = 2 * pc / 2.0 / rb.KMS_KPC_MYR          # 2 pc over two 1 Myr steps
        self.assertAlmostEqual(v["apdm_centre_v"][0], per_step)
        full = rb.backward_differences(hs, T.Tracks(hs))[(2, ("host", 0))]
        self.assertAlmostEqual(full["apdm_centre_v"][0], 2 * per_step)
        # gas at rest at +x on the surface, the centre moving toward it: an inflow
        self.assertGreater(v["apdm_gas_in"], 0.0)
        self.assertLess(v["apdm_gas_in"], full["apdm_gas_in"])


class Links(unittest.TestCase):
    """Item 3."""

    def split(self):
        d0 = dump(0.0, [mk(ids(0, 100), (1, 1, 1))])
        d1 = dump(1.0, [mk(ids(0, 40), (1, 1, 1)), mk(ids(40, 35), (3, 3, 3)), mk(ids(75, 25), (5, 5, 5))])
        return [d0, d1]

    def test_a_40_35_25_split_is_a_lost_link_but_keeps_its_shares(self):
        run = self.split()
        tr = T.Tracks(run)
        chain, end = tr.forward(0, ("host", 0))
        self.assertEqual(end, (1, "lost link"))
        self.assertEqual(chain, {0: ("host", 0)})
        self.assertIn((0, ("host", 0)), tr.ancestors(1, ("host", 40)))     # ancestry kept

    def test_follow_up_stops_at_a_missed_dump_a_failed_centre_and_the_floor(self):
        gap = {"t": 1.0, "z": 29.0, "cycle": 1, "box": BOX, "records": None}
        run = [dump(0.0, [mk(ids(0), (1, 1, 1))]), gap, dump(2.0, [mk(ids(0), (1, 1, 1))])]
        self.assertEqual(T.Tracks(run).forward(0, ("host", 0))[1], (1, "missed dump"))
        bad = mk(ids(0), (1, 1, 1))
        bad["R200"] = float("nan")
        run = [dump(0.0, [mk(ids(0), (1, 1, 1))]), dump(1.0, [bad])]
        self.assertEqual(T.Tracks(run).forward(0, ("host", 0))[1], (1, "failed centre"))
        run = [dump(0.0, [mk(ids(0), (1, 1, 1))]), dump(1.0, [mk(ids(0), (1, 1, 1), M=50.0)])]
        self.assertEqual(T.Tracks(run).forward(0, ("host", 0), 100.0)[1], (1, "below mass floor"))
        run = [dump(0.0, [mk(ids(0), (1, 1, 1))]), dump(1.0, [mk(ids(0), (1, 1, 1), M=100.0)])]
        self.assertIsNone(T.Tracks(run).forward(0, ("host", 0), 100.0)[1])   # equality is in

    def test_a_cooled_secondary_parent_excludes_the_descendant(self):
        d0 = dump(0.0, [mk(ids(0, 60), (1, 1, 1)), mk(ids(100, 30), (5, 5, 5))], labelled=[core((5, 5, 5))])
        d1 = dump(1.0, [mk(ids(0, 60) + ids(100, 30), (1, 1, 1))])
        d2 = dump(2.0, [mk(ids(0, 60) + ids(100, 30), (1, 1, 1))])
        run = [d0, d1, d2]
        tr = T.Tracks(run)
        self.assertEqual(tr.backward(2, ("host", 0)), {2: ("host", 0), 1: ("host", 0), 0: ("host", 0)})
        self.assertTrue(rb._ancestry_cooled(run, tr, 2, ("host", 0)))
        never = [dump(0.0, [mk(ids(0, 60), (1, 1, 1)), mk(ids(100, 30), (5, 5, 5))]), d1, d2]
        self.assertFalse(rb._ancestry_cooled(never, T.Tracks(never), 2, ("host", 0)))

    def test_growth_uses_dm_mass_from_the_reducer_history(self):
        red, _ = runs_copy()
        base = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("feature", 18.0, A_KEY)]
        for d in red:
            for k, v in d["records"].items():
                if k[0] == "host":
                    v["M200"] *= 1.0 + 0.01 * d["t"]          # total mass changes, DM does not
        same = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("feature", 18.0, A_KEY)]
        self.assertEqual(base["growth"], same["growth"])
        for d in red:
            v = d["records"][("host", A_KEY)]
            v["M_dm_fof"] *= 1.0 + 0.01 * d["t"]
        moved = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("feature", 18.0, A_KEY)]
        self.assertNotEqual(base["growth"], moved["growth"])

    def test_growth_never_uses_an_earlier_kept_dump(self):
        red, _ = runs_copy()
        di = rb._index(red, 18.0)
        f = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("feature", 18.0, A_KEY)]
        self.assertLessEqual(f["growth_span"], rb.GROWTH_MYR + 1e-9)
        j0 = next(j for j in range(di + 1) if red[di]["t"] - red[j]["t"] <= rb.GROWTH_MYR + 1e-9)
        red[j0]["sampled"] = False                   # a kept dump off the sampling grid
        g = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("feature", 18.0, A_KEY)]
        self.assertLess(g["growth_span"], f["growth_span"])

    def test_nonfinite_flux_samples_are_excluded_and_reported(self):
        red, _ = runs_copy()
        base = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("feature", 18.0, A_KEY)]
        host(red, 2, A_KEY)["r0.1_gas_in"] = float("nan")
        f = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("feature", 18.0, A_KEY)]
        self.assertEqual(f["r0.1_n_samples"], base["r0.1_n_samples"] - 1)
        self.assertEqual(f["r0.05_n_samples"], base["r0.05_n_samples"])
        self.assertIn([red[2]["t"], "r0.1", "no finite gas_in"], f["excluded_samples"])

    def test_a_missing_r5_disables_hfb(self):
        red, _ = fixture()
        u, _ = quiet(prefix.universe, red, 18.0)
        rec = prefix.seal(u, models(u), 1, 18.0)
        self.assertNotIn("HFB", rec["body"]["top_k"])
        self.assertEqual(rec["body"]["disabled"]["HFB"], prefix.R5_MISSING)

    def test_opening_outcomes_rechecks_the_sealed_features_and_roster(self):
        red, _ = runs_copy()
        u, _ = quiet(prefix.universe, red, 18.0)
        rec = prefix.seal(u, models(u), 1, 18.0)
        self.assertEqual(quiet(prefix.open_outcomes, rec, red, 16.0, FLOOR), {A_KEY: p1.POSITIVE, B_KEY: p1.NEGATIVE})
        host(red, 2, A_KEY)["r0.1_gas_net"] += 1.0            # a prefix record changed after sealing
        with self.assertRaises(ValueError):
            quiet(prefix.open_outcomes, rec, red, 16.0, FLOOR)


class Samples(unittest.TestCase):
    """Dots, acf95f1 item 3."""

    def test_eligibility_counts_dumps_valid_at_every_radius_at_once(self):
        red, _ = runs_copy()
        base = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("feature", 18.0, A_KEY)]
        for j, r in ((1, "r0.2"), (2, "r0.1"), (3, "r0.05")):
            host(red, j, A_KEY)[r + "_gas_in"] = float("nan")
        f = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("feature", 18.0, A_KEY)]
        for r in ("r0.05", "r0.1", "r0.2"):
            self.assertEqual(f[r + "_n_samples"], base[r + "_n_samples"] - 1)
        self.assertEqual(f["n_samples_joint"], base["n_samples_joint"] - 3)

    def test_valid_sets_with_one_shared_dump_are_too_few(self):
        # valid dumps {0,1,2}, {0,1,3}, {0,2,3}: every radius has three, but only dump 0 is
        # valid at all three, so the unit has one sample, not three
        red, _ = runs_copy()
        di = rb._index(red, 18.0)
        win = [j for j in range(di + 1)]
        keep = {"r0.05": {0, 1, 2}, "r0.1": {0, 1, 3}, "r0.2": {0, 2, 3}}
        for j in win:
            for r, ok in keep.items():
                if j not in ok:
                    host(red, j, A_KEY)[r + "_gas_net"] = float("nan")
        res = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)
        f = res[("feature", 18.0, A_KEY)]
        self.assertEqual([f[r + "_n_samples"] for r in ("r0.05", "r0.1", "r0.2")], [3, 3, 3])
        self.assertEqual(f["n_samples_joint"], 1)
        self.assertIn("too few samples", res[("eligibility", 18.0, A_KEY)]["reasons"])

    def test_follow_up_that_stops_before_the_horizon_is_never_negative(self):
        red, _ = fixture()
        z16 = next(j for j, d in enumerate(red) if d["z"] == 16.0)
        cut = red[:z16]                                  # truncated just before z = 16
        res = quiet(rb.rebuild, cut, 18.0, 16.0, FLOOR)
        self.assertEqual(res[("outcome", 18.0, 16.0, B_KEY)]["outcome"], p1.UNKNOWN)
        self.assertTrue(res[("outcome", 18.0, 16.0, B_KEY)]["lost"])
        self.assertEqual(res[("outcome", 18.0, 16.0, A_KEY)]["outcome"], p1.POSITIVE)  # seen before
        # the lost fraction counts B only: A had already succeeded (Dots, 22ffe5d item 4)
        self.assertFalse(res[("outcome", 18.0, 16.0, A_KEY)]["lost"])
        self.assertFalse(res[("coverage", 18.0)]["horizon_covered"])
        self.assertTrue(quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)[("coverage", 18.0)]["horizon_covered"])
        full = quiet(rb.rebuild, red, 18.0, 16.0, FLOOR)
        self.assertEqual(full[("outcome", 18.0, 16.0, B_KEY)]["outcome"], p1.NEGATIVE)

    def test_the_scoring_path_needs_the_floor(self):
        red, _ = fixture()
        u, _ = quiet(prefix.universe, red, 18.0)
        rec = prefix.seal(u, models(u), 1, 18.0)
        with self.assertRaises(ValueError):
            prefix.open_outcomes(rec, red, 16.0, None)


class Hazard(unittest.TestCase):
    """Item 4."""

    def test_below_floor_history_counts_but_stays_out_of_a(self):
        run = [dump(0.0, [mk(ids(0), (1, 1, 1), M=10.0)]), dump(1.0, [mk(ids(0), (1, 1, 1), M=50.0)]),
               dump(2.0, [mk(ids(0), (1, 1, 1), M=100.0)]), dump(3.0, [mk(ids(0), (1, 1, 1), M=200.0)]),
               dump(4.0, [mk(ids(0), (1, 1, 1), M=80.0)])]
        led = rb.ledger(run, "E1", 100.0)
        self.assertEqual([iv["ledger"]["A"] for iv in led], [0, 0, 1, 1])   # tracked crossing, equality in
        self.assertEqual(led[3]["ledger"]["losses"], {"below mass floor": 1})   # a later drop

    def test_an_above_floor_arrival_of_unknown_ancestry_is_never_in_a(self):
        run = [dump(0.0, [mk(ids(0), (1, 1, 1), M=500.0)]), dump(1.0, [mk(ids(0), (1, 1, 1), M=500.0)]),
               dump(2.0, [mk(ids(0), (1, 1, 1), M=500.0)])]
        self.assertEqual([iv["ledger"]["A"] for iv in rb.ledger(run, "E1", 100.0)], [0, 0])

    def test_a_floored_entrant_adds_no_event(self):
        run = [dump(0.0, [mk(ids(0), (1, 1, 1), M=10.0)]),
               dump(1.0, [mk(ids(0), (1, 1, 1), M=10.0), mk(ids(500), (6, 6, 6), M=10.0)],
                    cores=[core((6, 6, 6), floor=True)])]
        led = rb.ledger(run, "E1", 100.0)[0]["ledger"]
        self.assertEqual(led["entrants"], 1)
        self.assertEqual(led["site_rate"], 0.0)

    def born_pair(self):
        return dump(-1.0, [mk(ids(0, 60), (1, 1, 1), M=10.0), mk(ids(100, 30), (1, 1.5, 1), M=10.0)])

    def test_an_unresolved_first_event_is_not_a_confirmed_event_and_its_site_counts_once(self):
        d0 = dump(0.0, [mk(ids(0, 60), (1, 1, 1)), mk(ids(100, 30), (1, 1.5, 1))])
        d1 = dump(1.0, [mk(ids(0, 60) + ids(100, 30), (1, 1.2, 1))], cores=[core((1, 1.2, 1))])
        iv = rb.ledger([self.born_pair(), d0, d1], "E1", 100.0)[1]["ledger"]
        self.assertEqual(len(iv["assignments"]), 2)
        self.assertEqual({a["confirmed_events"] for a in iv["assignments"]}, {0})
        self.assertEqual({a["site_rate"] for a in iv["assignments"]}, {1.0})

    def test_an_uncertain_success_time_is_carried_through_its_assignments(self):
        # host 100's own state is unseen at t = 0 (its centre failed, R_200 not finite), then it
        # merges into host 0, whose descendant shows E1 at t = 1: host 100 succeeded at 0 or at 1
        b = self.born_pair()
        p = mk(ids(100, 30), (1, 1.5, 1))
        p["R200"] = float("nan")
        d0 = dump(0.0, [mk(ids(0, 60), (1, 1, 1)), p])
        d1 = dump(1.0, [mk(ids(0, 60) + ids(100, 30), (1, 1.2, 1))], cores=[core((1, 1.2, 1))])
        iv = rb.ledger([b, d0, d1], "E1", 100.0)[1]["ledger"]
        self.assertEqual(iv["uncertain"], [("host", 0)])
        # Dots, acf95f1 item 2: success at 0 uses the descendant up (one merger history); success
        # at 1 leaves both parents at risk, so both S-M5 orders follow: three histories
        src = "parent 100 at 0"
        early = [a for a in iv["assignments"] if a["assignment"][src] == "succeeded at 0"]
        late = [a for a in iv["assignments"] if a["assignment"][src] == "succeeded at 1"]
        self.assertEqual((len(early), len(late)), (1, 2))
        self.assertEqual(early[0]["fates"][("host", 0)], ("merger", "descendant used up"))
        self.assertEqual(sorted(a["events"] for a in late), [0, 1])
        self.assertEqual({a["events"] for a in iv["assignments"]}, {0, 1})
        self.assertEqual({a["confirmed_events"] for a in iv["assignments"]}, {0})
        self.assertEqual({a["site_rate"] for a in iv["assignments"]}, {1.0})   # one observed site

    def test_one_uncertain_parent_feeding_two_descendants_has_one_success_time(self):
        # Dots, 22ffe5d item 1: two at-risk mains of 60 particles and a tracked 40-particle
        # parent whose centre failed at t = 0; at t = 1 each main keeps its 60 and takes 20 of
        # that parent, and both descendants show E1. One choice of the parent's time for both:
        # one early history and four late ones (two S-M5 orders each), five in all
        b = dump(-1.0, [mk(ids(0, 60), (1, 1, 1), M=10.0), mk(ids(100, 60), (6, 6, 6), M=10.0),
                        mk(ids(200, 40), (3, 3, 3), M=10.0)])
        p = mk(ids(200, 40), (3, 3, 3))
        p["R200"] = float("nan")
        d0 = dump(0.0, [mk(ids(0, 60), (1, 1, 1)), mk(ids(100, 60), (6, 6, 6)), p])
        d1 = dump(1.0, [mk(ids(0, 60) + ids(200, 20), (1, 1, 1)), mk(ids(100, 60) + ids(220, 20), (6, 6, 6))],
                  cores=[core((1, 1, 1)), core((6, 6, 6))])
        iv = rb.ledger([b, d0, d1], "E1", 100.0)[1]["ledger"]
        self.assertEqual(len(iv["assignments"]), 5)
        src = "parent 200 at 0"
        early = [a for a in iv["assignments"] if a["assignment"][src] == "succeeded at 0"]
        late = [a for a in iv["assignments"] if a["assignment"][src] == "succeeded at 1"]
        self.assertEqual((len(early), len(late)), (1, 4))
        self.assertEqual(early[0]["events"], 0)
        self.assertEqual(sorted(a["events"] for a in late), [0, 1, 1, 2])
        self.assertEqual({a["confirmed_events"] for a in iv["assignments"]}, {0})

    def test_a_shared_parent_choice_reaches_a_descendant_without_the_endpoint(self):
        # Dots, d9cf915 item 2: the shared-parent case with only the first descendant showing
        # E1. Early (the parent succeeded at 0): both descendants used up. Late: the first
        # descendant's two S-M5 orders, and no new event for host 100. Three histories
        b = dump(-1.0, [mk(ids(0, 60), (1, 1, 1), M=10.0), mk(ids(100, 60), (6, 6, 6), M=10.0),
                        mk(ids(200, 40), (3, 3, 3), M=10.0)])
        p = mk(ids(200, 40), (3, 3, 3))
        p["R200"] = float("nan")
        d0 = dump(0.0, [mk(ids(0, 60), (1, 1, 1)), mk(ids(100, 60), (6, 6, 6)), p])
        d1 = dump(1.0, [mk(ids(0, 60) + ids(200, 20), (1, 1, 1)), mk(ids(100, 60) + ids(220, 20), (6, 6, 6))],
                  cores=[core((1, 1, 1))])
        iv = rb.ledger([b, d0, d1], "E1", 100.0)[1]["ledger"]
        src = "parent 200 at 0"
        early = [a for a in iv["assignments"] if a["assignment"][src] == "succeeded at 0"]
        late = [a for a in iv["assignments"] if a["assignment"][src] == "succeeded at 1"]
        self.assertEqual((len(early), len(late)), (1, 2))
        self.assertEqual(early[0]["fates"][("host", 0)], ("merger", "descendant used up"))
        self.assertEqual(early[0]["fates"][("host", 100)], ("merger", "descendant used up"))
        for a in iv["assignments"]:
            self.assertNotEqual(a["fates"][("host", 100)][0], "event")
        self.assertEqual(sorted(a["events"] for a in late), [0, 1])
        # genuinely unknown ancestry stays apart: with no descendant showing E1, the parent's
        # time is not uncertain, and host 100's descendant stays unknown
        d1n = dump(1.0, [v for k, v in d1["records"].items() if k[0] == "host"])
        iv = rb.ledger([b, d0, d1n], "E1", 100.0)[1]["ledger"]
        self.assertNotIn("assignments", iv)
        self.assertEqual(iv["fates"][("host", 100)], ("merger", "descendant unknown"))

    def test_the_30_dump_fixture_has_an_empty_risk_roster(self):
        # stated, not hidden (Dots, 22ffe5d): both fixture hosts are first seen above the floor,
        # so their ancestry is unknown and A is empty in every interval; the hazard rules are
        # exercised on the synthetic histories in this class
        red, _ = fixture()
        for ep in rb.ENDPOINTS:
            self.assertEqual({iv["ledger"]["A"] for iv in rb.ledger(red, ep, FLOOR)}, {0}, ep)

    def test_unresolved_ancestry_after_a_gap_stays_out_of_the_next_a(self):
        gap = {"t": 1.0, "z": 29.0, "cycle": 1, "box": BOX, "records": None}
        run = [dump(-1.0, [mk(ids(0), (1, 1, 1), M=10.0)]), dump(0.0, [mk(ids(0), (1, 1, 1))]), gap,
               dump(2.0, [mk(ids(0), (1, 1, 1))]), dump(3.0, [mk(ids(0), (1, 1, 1))])]
        led = rb.ledger(run, "E1", 100.0)
        self.assertEqual(led[1]["ledger"]["losses"], {"missed dump": 1})
        self.assertEqual(led[2]["ledger"]["A"], 0)      # an event-free reappearance, not at risk

    def test_a_used_up_minority_parent_still_uses_the_descendant_up(self):
        # host 100 had E1 at t = 0 and sends 40% of its particles to host 0's descendant, the
        # rest elsewhere: the continuing main cannot claim a new event
        b = dump(-1.0, [mk(ids(0, 60), (1, 1, 1), M=10.0), mk(ids(100, 50), (5, 5, 5), M=10.0)])
        d0 = dump(0.0, [mk(ids(0, 60), (1, 1, 1)), mk(ids(100, 50), (5, 5, 5))], cores=[core((5, 5, 5))])
        d1 = dump(1.0, [mk(ids(0, 60) + ids(100, 20), (1, 1, 1)), mk(ids(120, 30), (7, 7, 7))],
                  cores=[core((1, 1, 1))])
        iv = rb.ledger([b, d0, d1], "E1", 100.0)[1]["ledger"]
        self.assertEqual(iv["events"], 0)
        self.assertEqual(iv["fates"][("host", 0)], ("merger", "descendant used up"))
        self.assertEqual(iv["site_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
