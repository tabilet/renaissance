"""Histories and the cohort ledger rebuilt from records (Dots, 0054989 item 6): mixed merger
orders as independent assignments, one shared descendant with at most one new event on its
main parent, used-up and unknown descendants, uncertain earlier success across its feasible
times, losses with their reasons, and V1's coverage and decision boundary."""
import unittest

from experiments.stg04_3d.analysis import replay
from experiments.stg04_3d.rebuild import history as H, rebuild as rb

BOX = 10.0


def host(ids, centre, M=1e6, R=1.0):
    return {"dm_ids": sorted(ids), "n_dm": len(ids), "centre": list(centre), "R200": R, "M200": M}


def core(centre, floor=False, e2=False):
    return {"centre": list(centre), "floor": floor, "e2": e2, "members": [], "mass": 1.0}


def dump(t, hosts, cores=(), labelled=()):
    rec = {("host", min(v["dm_ids"])): v for v in hosts}
    for i, c in enumerate(cores):
        rec[("core", 100 + i)] = c
    for i, c in enumerate(labelled):
        rec[("labelled", 200 + i)] = c
    return {"t": t, "z": 30.0 - t, "cycle": int(t), "box": BOX, "records": rec}


def ids(a, n=40):
    return list(range(a, a + n))


def born(d0):
    """The same hosts one Myr earlier and below the mass floor (10 < 100): their history starts
    there, at risk, and they enter A at d0 only once at or above the floor (Dots, b31a858
    item 4). Hosts already given a mass in d0 keep it; the others reach 1e6 at d0."""
    b = {"t": d0["t"] - 1.0, "z": 31.0 - d0["t"], "cycle": int(d0["t"]) - 1, "box": BOX, "records": {}}
    for k, v in d0["records"].items():
        if k[0] == "host":
            b["records"][k] = dict(v, M200=10.0)
    return b


def L(dumps, ep="E1"):
    """The ledger intervals after the birth dump."""
    return rb.ledger([born(dumps[0])] + list(dumps), ep, mass_floor=100.0)[1:]


class Merging(unittest.TestCase):
    def two_mergers(self):
        # four at-risk hosts born below the mass floor at t = -1; at t = 1 a1+a2 -> one host and
        # b1+b2 -> another, each with E1 observed after the merger: two independent orders
        d0 = dump(0.0, [host(ids(0), (1, 1, 1)), host(ids(100, 30), (1, 1.5, 1)),
                        host(ids(200), (6, 6, 6)), host(ids(300, 30), (6, 6.5, 6))])
        d1 = dump(1.0, [host(ids(0) + ids(100, 30), (1, 1.2, 1)), host(ids(200) + ids(300, 30), (6, 6.2, 6))],
                  cores=[core((1, 1.2, 1)), core((6, 6.2, 6))])
        return [d0, d1]

    def test_two_independent_ambiguous_mergers_give_four_assignments(self):
        iv = L(self.two_mergers())[0]["ledger"]
        self.assertEqual(len(iv["assignments"]), 4)
        self.assertEqual(sorted(a["events"] for a in iv["assignments"]), [0, 1, 1, 2])
        for a in iv["assignments"]:
            for h, on in a["assignment"].items():
                self.assertEqual(a["fates"][h][0], "event" if on else "merger")   # never "merger" for an event

    def test_one_shared_descendant_counts_at_most_one_event_on_its_main(self):
        d0 = dump(0.0, [host(ids(0, 50), (1, 1, 1)), host(ids(100, 20), (1, 2, 1)),
                        host(ids(200), (2, 1, 1))])
        d1 = dump(1.0, [host(ids(0, 50) + ids(100, 20) + ids(200), (1, 1.2, 1))], cores=[core((1, 1.2, 1))])
        iv = L([d0, d1])[0]["ledger"]
        self.assertEqual(len(iv["assignments"]), 2)                      # only the main is unresolved
        self.assertEqual([a["events"] for a in iv["assignments"]], [0, 1])
        on = iv["assignments"][1]
        self.assertEqual(on["fates"][("host", 0)][0], "event")
        self.assertEqual({on["fates"][("host", k)][0] for k in (100, 200)}, {"merger"})

    def test_a_used_up_parent_adds_no_event(self):
        d0 = dump(0.0, [host(ids(0), (1, 1, 1)), host(ids(100), (5, 5, 5))], cores=[core((5, 5, 5))])
        d1 = dump(1.0, [host(ids(0) + ids(100), (1, 1, 1))], cores=[core((1, 1, 1))])
        led = L([d0, d1])[0]["ledger"]
        self.assertEqual(led["events"], 0)
        self.assertEqual(led["fates"][("host", 0)], ("merger", "descendant used up"))

    def test_an_unknown_parent_makes_the_descendant_unknown(self):
        # host 100 is first detected above the mass floor: unknown ancestry, never in A
        b = dump(-1.0, [host(ids(0), (1, 1, 1), 10)])
        d0 = dump(0.0, [host(ids(0), (1, 1, 1)), host(ids(100), (5, 5, 5), 1e9)])
        d1 = dump(1.0, [host(ids(0) + ids(100), (1, 1, 1))])
        led = rb.ledger([b, d0, d1], "E1", mass_floor=100.0)[1]["ledger"]
        self.assertEqual(led["A"], 1)
        self.assertEqual(led["fates"][("host", 0)], ("merger", "descendant unknown"))

    def test_merger_fates_rules(self):
        f = H.merger_fates({"a": H.AT_RISK, "b": H.AT_RISK}, "a", True)
        self.assertTrue(f["a"].unresolved_order and not f["b"].unresolved_order)
        f = H.merger_fates({"a": H.AT_RISK, "b": H.AT_RISK}, "a", False)
        self.assertEqual({x.reason for x in f.values()}, {"descendant at risk"})

    def test_uncertain_earlier_success_across_its_feasible_times(self):
        F = [3.0, 4.0, 5.0]
        self.assertEqual(H.after_uncertain_success(F, 5.0), H.USED_UP)
        self.assertEqual(H.after_uncertain_success(F, 6.0), H.USED_UP)
        a = H.after_uncertain_success(F, 4.0)["assignments"]
        self.assertEqual(a, {3.0: H.USED_UP, 4.0: H.USED_UP, 5.0: H.AT_RISK})
        self.assertEqual(set(H.after_uncertain_success(F, 2.0)["assignments"].values()), {H.AT_RISK})


class Losses(unittest.TestCase):
    def test_loss_reasons_from_records(self):
        d0 = dump(0.0, [host(ids(0), (1, 1, 1)), host(ids(100), (3, 3, 3)),
                        host(ids(200), (5, 5, 5)), host(ids(300), (7, 7, 7))])
        lost_centre = host(ids(100), (3, 3, 3))
        lost_centre["R200"] = float("nan")
        d1 = dump(1.0, [host(ids(0), (1, 1, 1)), lost_centre, host(ids(200), (5, 5, 5))],
                  cores=[core((5, 5, 5), floor=True)])
        led = L([d0, d1])[0]["ledger"]
        self.assertEqual(led["losses"], {"lost link": 1, "failed centre": 1, "floor censored": 1})
        self.assertEqual(led["fates"][("host", 0)], ("linked", ""))

    def test_a_missed_dump_widens_the_interval_and_is_recorded(self):
        d0 = dump(0.0, [host(ids(0), (1, 1, 1))])
        gap = {"t": 1.0, "z": 29.0, "cycle": 1, "box": BOX, "records": None, "reason": "failed verification"}
        d2 = dump(2.0, [host(ids(0), (1, 1, 1))], cores=[core((1, 1, 1))])
        out = L([d0, gap, d2])
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0]["gap"])
        self.assertEqual(out[0]["ledger"]["dt_myr"], 2.0)
        # not a longer complete link: the member of A is lost to the missed dump, and the
        # event seen after it is not counted (Dots, b31a858 item 4)
        self.assertEqual(out[0]["ledger"]["losses"], {"missed dump": 1})
        self.assertEqual(out[0]["ledger"]["events"], 0)


class V1(unittest.TestCase):
    def unit(self):
        return replay.Unit("u", [0.0, 1.0, 2.0, 3.0], {"mass": 0.0}, [1.0, 1.0, 1.0],
                           measured={"E1": (None, None)}, covered_to=1.0)

    def test_prediction_after_coverage_is_unknown_not_spurious(self):
        u = self.unit()
        out = replay.compare_to_brackets(u, {"E1": 2.0, "E2": None})
        self.assertEqual(out["E1"], "unknown coverage")
        u.covered_to = 3.0
        self.assertEqual(replay.compare_to_brackets(u, {"E1": 2.0})["E1"], "spurious")

    def test_the_decision_must_be_a_sampled_boundary(self):
        rule = replay.toy_rule(1.5, 9.0)
        with self.assertRaises(ValueError):
            replay.run(self.unit(), rule, "forecast", decision_t=1.5, predict=lambda s, t: 0.0)
        out = replay.run(self.unit(), rule, "forecast", decision_t=1.0, predict=lambda s, t: 0.0)
        self.assertIsNone(out["E1"])                 # supply stops at the decision


if __name__ == "__main__":
    unittest.main()
