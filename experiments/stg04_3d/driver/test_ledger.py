"""Ledger version 3 (driver/ledger.py): a union of immutable keyed intervals on a coordinate
that never runs backwards (Dots, Dec 27 06:39 UTC answer 5, 09:39 UTC review)."""
import json
import os
import random
import tempfile
import unittest

from experiments.stg04_3d.driver import ledger as L

RUN = {"nonce": "a" * 32, "role": "T2"}


class Clocks:
    def __init__(self, wall=1_000_000.0, boot=50.0, boot_id="boot-1"):
        self.w, self.b, self.id = wall, boot, boot_id

    def tick(self, s):
        self.w += s
        self.b += s

    def kw(self):
        return {"wall": lambda: self.w, "boottime": lambda: self.b, "boot_id": lambda: self.id}


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "ledger.json")
        self.c = Clocks()

    def led(self, budget=36 * 3600.0, run=RUN):
        return L.Ledger(self.p, budget, run, **self.c.kw())


class Union(Base):
    def test_the_union_is_order_free_for_adjacent_equal_nested_and_disjoint_spans(self):
        spans = [(0, 10), (10, 20), (5, 5), (2, 8), (30, 40), (30, 40), (35, 36)]
        want = 20 + 10
        for _ in range(50):
            random.shuffle(spans)
            self.assertEqual(L.union_s(spans), want)

    def test_overlapping_owners_are_counted_once_whatever_the_settle_order(self):
        for order in (("enzo", "worker"), ("worker", "enzo")):
            with self.subTest(order):
                self.setUp()
                led = self.led()
                led.begin("enzo/1", "enzo")
                self.c.tick(100)
                led.begin("worker/1", "worker")
                self.c.tick(50)
                for k in order:
                    led.settle(k + "/1", k)
                    self.c.tick(10)
                # enzo [0,150]∪[0..] worker [100, 150 or 160]: the union, not the sum
                ivs = [led.interval("enzo/1"), led.interval("worker/1")]
                want = L.union_s([(i["start"], i["end"]) for i in ivs])
                self.assertAlmostEqual(led.used_s(), want)
                self.assertLess(want, sum(i["end"] - i["start"] for i in ivs))

    def test_an_open_sibling_counts_before_anything_ends(self):
        led = self.led(budget=1000.0)
        led.begin("enzo/1", "enzo")
        self.c.tick(600)
        w = led.begin("worker/1", "worker")              # the budget the open Enzo used is gone
        self.assertAlmostEqual(w["cap_s"], 400.0)
        self.c.tick(100)
        self.assertAlmostEqual(led.remaining_s(), 300.0)
        self.assertAlmostEqual(led.left_for("worker/1"), 300.0)

    def test_a_spent_budget_with_nothing_ended_gives_a_zero_cap(self):
        led = self.led(budget=100.0)
        led.begin("enzo/1", "enzo")
        self.c.tick(150)
        self.assertEqual(led.begin("worker/1", "worker")["cap_s"], 0.0)
        self.assertEqual(led.left_for("enzo/1"), 0.0)


class Identity(Base):
    def test_a_replayed_begin_returns_the_stored_interval_and_never_a_larger_cap(self):
        led = self.led(budget=1000.0)
        first = led.begin("enzo/1", "enzo", cap_s=500.0)
        self.c.tick(10)
        again = L.Ledger(self.p, 1000.0, RUN, **self.c.kw()).begin("enzo/1", "enzo", cap_s=900.0,
                                                                  start=first["start"])
        self.assertEqual(again, first)

    def test_a_replayed_begin_with_another_owner_or_start_is_a_conflict(self):
        led = self.led()
        first = led.begin("enzo/1", "enzo")
        with self.assertRaises(L.LedgerError):
            led.begin("enzo/1", "worker")
        with self.assertRaises(L.LedgerError):
            led.begin("enzo/1", "enzo", start=first["start"] + 1)
        with self.assertRaises(L.LedgerError):
            led.begin("enzo/2", "enzo", start=first["start"])     # no start for a new interval

    def test_a_settle_is_once_a_replay_keeps_its_end_and_a_new_end_conflicts(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        self.c.tick(30)
        iv, new = led.settle("enzo/1", "enzo")
        self.assertTrue(new)
        self.c.tick(30)
        self.assertEqual(led.settle("enzo/1", "enzo", end=iv["end"]), (iv, False))
        for bad in (None, iv["end"] + 1):
            with self.assertRaises(L.LedgerError):
                led.settle("enzo/1", "enzo", end=bad)
        with self.assertRaises(L.LedgerError):
            led.settle("enzo/1", "worker", end=iv["end"])

    def test_a_cut_after_the_settle_recovers_the_same_end(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        self.c.tick(30)
        iv, _ = led.settle("enzo/1", "enzo")
        self.c.tick(500)                                 # the process died; a later recovery
        again = L.Ledger(self.p, 36 * 3600.0, RUN, **self.c.kw())
        stored = again.interval("enzo/1")
        self.assertEqual(again.settle("enzo/1", "enzo", end=stored["end"]), (iv, False))
        self.assertAlmostEqual(again.used_s(), 30.0)

    def test_an_end_outside_the_start_and_now_is_refused(self):
        led = self.led()
        iv = led.begin("enzo/1", "enzo")
        self.c.tick(10)
        for e in (iv["start"] - 1, iv["start"] + 11, float("nan"), float("inf")):
            with self.assertRaises(L.LedgerError):
                led.settle("enzo/1", "enzo", end=e)

    def test_a_preflight_hands_off_to_its_attempt_at_one_boundary(self):
        led = self.led(budget=1000.0)
        led.begin("preflight/1", "enzo")
        self.c.tick(20)
        pre, _ = led.settle("preflight/1", "enzo")
        self.c.tick(5)
        att = led.begin("attempt-001", "enzo", after="preflight/1")
        self.assertEqual(att["start"], pre["end"])       # no gap, no overlap
        self.c.tick(10)
        self.assertAlmostEqual(led.used_s(), 35.0)
        self.assertAlmostEqual(att["deadline"] - pre["start"], 1000.0)   # the budget ends where it should
        self.assertAlmostEqual(att["cap_s"], 980.0)
        with self.assertRaises(L.LedgerError):
            led.begin("attempt-002", "enzo", after="attempt-001")   # not settled
        again = led.begin("attempt-001", "enzo", after="preflight/1", start=att["start"])
        self.assertEqual(again, att)

    def test_a_cap_never_exceeds_its_absolute_deadline_or_a_day(self):
        led = self.led()
        t = led.now()
        self.assertAlmostEqual(led.begin("a", "enzo", deadline=t + 50)["cap_s"], 50.0)
        self.assertEqual(led.begin("b", "enzo", deadline=t - 5)["cap_s"], 0.0)   # already expired
        with self.assertRaises(L.LedgerError):
            led.begin("c", "enzo", cap_s=L.DAY_S + 1)
        for bad in (float("nan"), float("inf"), -1):
            with self.assertRaises(L.LedgerError):
                led.begin("d", "enzo", cap_s=bad)


class Clock(Base):
    def test_wall_adjustments_within_a_boot_do_not_move_the_coordinate(self):
        led = self.led()
        t0 = led.now()
        for jump in (-0.4, -0.4, -0.4, -3600.0, +7200.0):  # repeated small regressions, large jumps
            self.c.w += jump
            self.c.b += 1.0
            t = led.now()
            self.assertAlmostEqual(t - t0, 1.0)
            t0 = t

    def test_suspension_counts_against_the_budget(self):
        led = self.led(budget=1000.0)
        led.begin("enzo/1", "enzo")
        self.c.b += 300.0                                # boot time counts a suspension
        self.assertAlmostEqual(led.used_s(), 300.0)

    def test_a_new_boot_anchors_forward_and_a_wall_time_behind_pauses(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        self.c.tick(100)
        last = led.now()
        self.c.id, self.c.b = "boot-2", 3.0             # a reboot: boot time starts over
        self.c.w = last + 600.0                          # the down time is consumed, conservatively
        led2 = L.Ledger(self.p, 36 * 3600.0, RUN, **self.c.kw())
        self.assertAlmostEqual(led2.used_s(), 700.0)
        self.c.id, self.c.b, self.c.w = "boot-3", 1.0, last  # behind the last accepted time
        with self.assertRaises(L.LedgerError):
            L.Ledger(self.p, 36 * 3600.0, RUN, **self.c.kw()).now()

    def test_a_boot_clock_running_backwards_or_nonfinite_pauses(self):
        led = self.led()
        led.now()
        self.c.b -= 1.0
        with self.assertRaises(L.LedgerError):
            led.now()
        self.c.b += 2.0
        self.c.w = float("nan")
        with self.assertRaises(L.LedgerError):
            led.now()


class RealClocks(Base):
    def test_the_host_clocks_give_a_coordinate_that_moves_forward(self):
        import time
        led = L.Ledger(self.p, 3600.0, RUN)            # CLOCK_BOOTTIME and this boot's id
        a = led.now()
        time.sleep(0.05)
        b = led.now()
        self.assertGreater(b, a)
        self.assertEqual(json.load(open(self.p))["anchor"]["boot"], L._boot_id())


class File(Base):
    def test_an_earlier_ledger_is_not_migrated(self):
        for old in ({"budget_s": 3600.0, "used_s": 10.0, "keys": []},
                    {"version": 2, "identity": "T2", "budget_s": 3600.0, "unkeyed_s": 0.0, "legacy_keys": [],
                     "keys": [], "amounts": {}, "used_s": 0.0}):
            with open(self.p, "w") as f:
                json.dump(old, f)
            with self.assertRaises(L.LedgerError):
                self.led(budget=3600.0)

    def test_another_run_budget_or_a_forged_total_is_refused(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        self.c.tick(10)
        led.settle("enzo/1", "enzo")
        with self.assertRaises(L.LedgerError):
            L.Ledger(self.p, 36 * 3600.0, {"nonce": "b" * 32, "role": "T2"}, **self.c.kw())
        with self.assertRaises(L.LedgerError):
            L.Ledger(self.p, 3600.0, RUN, **self.c.kw())
        st = json.load(open(self.p))
        for forge in ({"used_s": 1.0}, {"intervals": {"enzo/1": dict(st["intervals"]["enzo/1"], end=None, start=0)}},
                      {"last_seen": None}):
            with open(self.p, "w") as f:
                json.dump(dict(st, **forge), f)
            with self.assertRaises(L.LedgerError):
                L.Ledger(self.p, 36 * 3600.0, RUN, **self.c.kw())

    def test_a_ledger_changed_under_a_running_process_is_refused(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        other = L.Ledger(self.p, 36 * 3600.0, RUN, **self.c.kw())
        self.c.tick(5)
        other.begin("worker/1", "worker")
        with self.assertRaises(L.LedgerError):
            led.used_s()

    def test_a_removed_ledger_is_refused(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        os.remove(self.p)
        with self.assertRaises(L.LedgerError):
            led.remaining_s()

    def test_the_total_matches_an_independent_union_after_random_work(self):
        rng = random.Random(7)
        led = self.led(budget=10 ** 7)
        opened = []
        for n in range(60):
            if opened and rng.random() < 0.5:
                k = opened.pop(rng.randrange(len(opened)))
                led.settle(k, "o")
            else:
                k = f"k{n}"
                led.begin(k, "o")
                opened.append(k)
            self.c.tick(rng.uniform(0, 30))
        st = json.load(open(self.p))
        now = led.now()
        spans = [(iv["start"], now if iv["end"] is None else iv["end"]) for iv in st["intervals"].values()]
        self.assertAlmostEqual(led.used_s(), L.union_s(spans))


if __name__ == "__main__":
    unittest.main()
