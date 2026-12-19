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
            V.expectations(snaps)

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

    def test_a_ledger_difference_fails_p1(self):
        red, ref = runs_copy()
        for j in range(0, 3):                       # host B born below the floor on one side
            host(ref, j, B_KEY)["M200"] = 1.0
        g = quiet(check, red, ref)
        self.assertTrue(any("ledger" in p for p in g.problems["P1"]))


def rb_first():
    return "first detection or no main progenitor holding more than half"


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
        self.assertEqual(quiet(prefix.open_outcomes, rec, red, 16.0), {A_KEY: p1.POSITIVE, B_KEY: p1.NEGATIVE})
        host(red, 2, A_KEY)["r0.1_gas_net"] += 1.0            # a prefix record changed after sealing
        with self.assertRaises(ValueError):
            quiet(prefix.open_outcomes, rec, red, 16.0)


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
        fates = {tuple(sorted(a["assignment"].items()))[0][1]: a["fates"][("host", 0)] for a in iv["assignments"]}
        self.assertEqual(fates["100 succeeded at 0"], ("merger", "descendant used up"))
        self.assertEqual(len(iv["assignments"]), 2)
        self.assertEqual({a["site_rate"] for a in iv["assignments"]}, {1.0})   # one observed site
        self.assertEqual({a["confirmed_events"] for a in iv["assignments"]}, {0})


if __name__ == "__main__":
    unittest.main()
