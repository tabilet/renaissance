"""Ledger version 3 (driver/ledger.py): a union of immutable keyed intervals on a coordinate
that never runs backwards (Dots, Dec 27 06:39 UTC answer 5, 09:39 UTC review)."""
import json
import os
import random
import tempfile
import unittest

from experiments.stg04_3d.driver import ledger as L

RUN = {"nonce": "a" * 32, "role": "T2"}
# this checkout's root (four levels above this file), never a fixed path
CHECKOUT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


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

    def led(self, budget=36 * 3600.0, run=RUN, **kw):
        led = L.Ledger(self.p, budget, run, **self.c.kw(), **kw)
        self.addCleanup(led.close)
        return led

    def restart(self, led, budget=36 * 3600.0, run=RUN, **kw):
        """The controller ends (its lock released) and a new one starts."""
        led.close()
        return self.led(budget, run, **kw)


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
        again = self.restart(led, 1000.0).begin("enzo/1", "enzo", cap_s=900.0, start=first["start"])
        self.assertEqual(again, first)

    def test_a_replay_that_would_tighten_an_open_interval_is_refused_and_admits_are_unchanged(self):
        led = self.led(budget=1000.0)
        first = led.begin("enzo/1", "enzo", cap_s=500.0)
        for kw in ({"cap_s": 100.0}, {"deadline": first["start"] + 30.0}):
            with self.assertRaises(L.LedgerError):
                led.begin("enzo/1", "enzo", start=first["start"], **kw)
        self.assertEqual(led.interval("enzo/1"), first)            # the stored interval, unchanged
        self.c.tick(120)
        self.assertAlmostEqual(led.admit("enzo/1", "enzo"), 380.0)   # one ceiling, the original
        self.assertEqual(led.begin("enzo/1", "enzo", cap_s=500.0, start=first["start"]), first)
        self.c.tick(10)
        led.settle("enzo/1", "enzo")
        receipt = led.begin("enzo/1", "enzo", cap_s=1.0)          # a settled one: receipt only
        self.assertEqual(receipt, led.interval("enzo/1"))
        with self.assertRaises(L.LedgerError):
            led.admit("enzo/1", "enzo")

    def test_a_settled_interval_is_never_runnable_again(self):
        led = self.led(budget=1000.0)
        led.begin("enzo/1", "enzo", cap_s=100.0)
        self.assertAlmostEqual(led.admit("enzo/1", "enzo"), 100.0)
        self.c.tick(10)
        iv, _ = led.settle("enzo/1", "enzo")
        self.c.tick(10)
        self.assertEqual(led.begin("enzo/1", "enzo")["end"], iv["end"])   # the replay's receipt
        self.assertEqual(led.left_for("enzo/1"), 0.0)
        with self.assertRaises(L.LedgerError):
            led.admit("enzo/1", "enzo")                         # the launch gate refuses it
        with self.assertRaises(L.LedgerError):
            led.admit("never/1", "enzo")
        led.begin("enzo/2", "enzo", cap_s=5.0)
        self.c.tick(6)
        with self.assertRaises(L.LedgerError):
            led.admit("enzo/2", "enzo")                         # its time is gone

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
        again = self.restart(led)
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
        led.begin("preflight/1", "enzo", cap_s=1000.0)
        self.c.tick(20)
        pre, _ = led.settle("preflight/1", "enzo")
        self.c.tick(5)
        att = led.begin("attempt-001", "enzo", after="preflight/1")
        self.assertEqual(att["start"], pre["end"])       # no gap, no overlap
        self.c.tick(10)
        self.assertAlmostEqual(led.used_s(), 35.0)
        self.assertEqual(att["deadline"], pre["deadline"])        # the preflight's fixed deadline carries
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

    def test_a_new_boot_needs_a_trusted_wall_time_and_never_one_behind(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        self.c.tick(100)
        last = led.now()
        self.c.id, self.c.b = "boot-2", 3.0             # a reboot: boot time starts over
        self.c.w = last + 600.0
        led2 = self.restart(led)
        with self.assertRaises(L.LedgerError):
            led2.used_s()                                # no trusted mapping: refused
        led3 = self.restart(led2, trusted_wall=lambda: last + 600.0)
        self.assertAlmostEqual(led3.used_s(), 700.0)     # the vouched downtime, consumed
        self.c.id, self.c.b = "boot-3", 1.0
        led4 = self.restart(led3, trusted_wall=lambda: last)   # vouched, but behind
        with self.assertRaises(L.LedgerError):
            led4.now()
        led5 = self.restart(led4, trusted_wall=lambda: None)   # the source cannot vouch now
        with self.assertRaises(L.LedgerError):
            led5.now()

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
        self.addCleanup(led.close)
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
        led.close()
        with self.assertRaises(L.LedgerError):
            L.Ledger(self.p, 36 * 3600.0, {"nonce": "b" * 32, "role": "T2"}, **self.c.kw())
        with self.assertRaises(L.LedgerError):
            L.Ledger(self.p, 3600.0, RUN, **self.c.kw())
        st = json.load(open(self.p))
        for forge in ({"used_s": 1.0}, {"intervals": {"enzo/1": dict(st["intervals"]["enzo/1"], end=None, start=0)}},
                      {"last_seen": None},
                      {"intervals": {"enzo/1": dict(st["intervals"]["enzo/1"], cap_s=L.DAY_S + 1,
                                                    deadline=st["intervals"]["enzo/1"]["start"] + L.DAY_S + 1)}}):
            with open(self.p, "w") as f:
                json.dump(dict(st, **forge), f)
            with self.assertRaises(L.LedgerError):
                L.Ledger(self.p, 36 * 3600.0, RUN, **self.c.kw())

    def test_a_ledger_changed_under_a_running_process_is_refused(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        st = json.load(open(self.p))
        st["intervals"]["enzo/1"]["owner"] = "worker"          # edited outside the controller
        with open(self.p, "w") as f:
            json.dump(st, f)
        with self.assertRaises(L.LedgerError):
            led.used_s()

    def test_a_second_controller_is_refused_while_the_first_holds_the_ledger(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        with self.assertRaises(L.LedgerError) as e:
            L.Ledger(self.p, 36 * 3600.0, RUN, **self.c.kw())
        self.assertIn(str(os.getpid()), str(e.exception))        # the holder is named
        led.close()
        with self.assertRaises(L.LedgerError):
            led.begin("enzo/2", "enzo")                          # a closed controller does nothing
        self.restart(led).begin("enzo/2", "enzo")

    def test_simultaneous_controllers_admit_exactly_one(self):
        import subprocess
        import sys
        import time as _t
        go = _t.time() + 1.0
        code = (
            "import sys, time; sys.path.insert(0, %r)\n"
            "from experiments.stg04_3d.driver import ledger as L\n"
            "while time.time() < %r: pass\n"
            "try:\n"
            "    led = L.Ledger(%r, 3600.0, {'nonce': 'a' * 32, 'role': 'T2'})\n"
            "    led.begin('k' + sys.argv[1], 'o'); time.sleep(0.5); print('won')\n"
            "except L.LedgerError as e: print('refused')\n"
        ) % (CHECKOUT, go, self.p)
        ps = [subprocess.Popen([sys.executable, "-c", code, str(i)], stdout=subprocess.PIPE, text=True)
              for i in range(6)]
        outs = sorted(p.communicate(timeout=60)[0].strip() for p in ps)
        self.assertEqual(outs, ["refused"] * 5 + ["won"])
        st = json.load(open(self.p))
        self.assertEqual(len(st["intervals"]), 1)                 # no debit lost or doubled

    def test_a_forked_child_cannot_use_its_parents_ledger(self):
        led = self.led()
        r, w = os.pipe()
        pid = os.fork()
        if pid == 0:
            try:
                led.begin("child/1", "o")
                os.write(w, b"used")
            except L.LedgerError:
                os.write(w, b"refused")
            finally:
                os._exit(0)
        os.waitpid(pid, 0)
        self.assertEqual(os.read(r, 16), b"refused")
        os.close(r)
        os.close(w)

    def test_a_removed_or_replaced_lock_file_stops_the_holder(self):
        for how in ("removed", "replaced"):
            with self.subTest(how):
                self.setUp()
                led = self.led()
                led.begin("enzo/1", "enzo")
                os.remove(self.p + ".lock")
                if how == "replaced":
                    open(self.p + ".lock", "w").close()
                second = L.Ledger(self.p, 36 * 3600.0, RUN, **self.c.kw())   # it locks another inode
                self.addCleanup(second.close)
                with self.assertRaises(L.LedgerError):
                    led.begin("enzo/2", "enzo")              # the first controller fails closed
                with self.assertRaises(L.LedgerError):
                    led.admit("enzo/1", "enzo")

    def test_a_forked_child_closing_its_copy_leaves_the_parents_lock(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        pid = os.fork()
        if pid == 0:
            try:
                led.close()                                  # closes its inherited copy only
            finally:
                os._exit(0)
        os.waitpid(pid, 0)
        with self.assertRaises(L.LedgerError):
            L.Ledger(self.p, 36 * 3600.0, RUN, **self.c.kw())   # the parent still holds it
        self.c.tick(1)
        led.begin("enzo/2", "enzo")                          # and still works

    def test_the_lock_descriptor_is_not_inherited_across_exec(self):
        import fcntl as F
        led = self.led()
        self.assertTrue(F.fcntl(led.lock_fd, F.F_GETFD) & F.FD_CLOEXEC)

    def test_a_failure_after_the_rename_and_before_the_directory_flush_fails_closed(self):
        led = self.led()
        real = os.fsync
        calls = []

        def flaky(fd):
            calls.append(fd)
            if len(calls) == 2:                                   # the directory's flush
                raise OSError("the flush failed")
            return real(fd)
        os.fsync = flaky
        try:
            with self.assertRaises(OSError):
                led.begin("enzo/1", "enzo")
        finally:
            os.fsync = real
        with self.assertRaises(L.LedgerError):
            led.used_s()                                          # memory and file disagree: stop
        again = self.restart(led)
        iv = again.interval("enzo/1")                             # the renamed file is the record
        self.assertEqual(again.begin("enzo/1", "enzo", start=iv["start"])["start"], iv["start"])

    def test_a_removed_ledger_is_refused(self):
        led = self.led()
        led.begin("enzo/1", "enzo")
        os.remove(self.p)
        with self.assertRaises(L.LedgerError):
            led.remaining_s()

    def test_the_total_matches_an_integer_grid_occupancy_oracle(self):
        """An oracle that shares no code with the ledger: integer clocks, and the count of unit
        cells covered by any interval's [start, end)."""
        for seed in range(8):
            with self.subTest(seed=seed):
                self.setUp()
                self.c = Clocks(wall=1000.0, boot=0.0)
                rng = random.Random(seed)
                led = self.led(budget=10 ** 7)
                opened, closed = [], {}
                for n in range(60):
                    if opened and rng.random() < 0.5:
                        k = opened.pop(rng.randrange(len(opened)))
                        iv, _ = led.settle(k, "o")
                        closed[k] = iv
                    else:
                        k = f"k{n}"
                        led.begin(k, "o")
                        opened.append(k)
                    self.c.tick(rng.randint(0, 30))
                for k in (opened if seed % 2 else list(reversed(opened))):   # both close orders
                    closed[k], _ = led.settle(k, "o")
                cells = set()
                for iv in closed.values():
                    cells.update(range(int(iv["start"]), int(iv["end"])))
                self.assertEqual(led.used_s(), float(len(cells)))
                st = json.load(open(self.p))
                self.assertEqual({k: (v["start"], v["end"]) for k, v in st["intervals"].items()},
                                 {k: (v["start"], v["end"]) for k, v in closed.items()})


if __name__ == "__main__":
    unittest.main()
