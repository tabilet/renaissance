"""The reserved try sequence over the real version-3 ledger, and the ledger's read-only clock
projection for children (overlap step 2b-2 part 2 W2; Dots, Dec 30 19:20 and 19:24 UTC)."""
import os
import shutil
import tempfile
import unittest

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import ledger as lg
from experiments.stg04_3d.driver.tries import Tries


class Clock:
    """Separate wall and boot clocks for one host, and its boot id."""
    def __init__(self, wall=1000.0, boot=50.0, boot_id="boot-1"):
        self.w, self.b, self.id = wall, boot, boot_id

    def tick(self, s):
        self.w += s
        self.b += s


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.c = Clock()
        self.led = self.ledger()
        self.saves = []
        self.t = self.tries()

    def tearDown(self):
        self.led.close()
        shutil.rmtree(self.dir)

    def ledger(self, budget=1000.0):
        return lg.Ledger(os.path.join(self.dir, "ledger.json"), budget, run={"nonce": "a" * 32, "role": "T2"},
                         wall=lambda: self.c.w, boottime=lambda: self.c.b, boot_id=lambda: self.c.id)

    def tries(self, state=None, owner="T2:" + "a" * 32):
        return Tries(self.led, owner, "s1", state=state, save=lambda: self.saves.append(1))


class Sequence(Base):
    def test_one_try_reserved_begun_admitted_and_settled_once(self):
        key = self.t.reserve()
        self.assertEqual((key, self.t.state["open"]["state"], self.t.state["next"]), ("s1/try-0", "reserved", 1))
        iv = self.t.begin(600.0)
        self.assertEqual((iv["start"], iv["deadline"]), (1000.0, 1600.0))
        self.assertEqual(self.t.state["open"], {"key": key, "state": "begun", "start": 1000.0, "deadline": 1600.0})
        self.c.tick(100.0)
        self.assertEqual(self.t.admit(), 500.0)                  # the fixed bound, never a fresh cap
        self.c.tick(50.0)
        iv = self.t.settle()
        self.assertEqual((iv["start"], iv["end"]), (1000.0, 1150.0))
        self.assertIsNone(self.t.state["open"])
        self.assertEqual(self.t.reserve(), "s1/try-1")           # monotone, never reused

    def test_no_try_is_reserved_over_an_open_one(self):
        self.t.reserve()
        with self.assertRaises(chain.StopRun):
            self.t.reserve()

    def test_admit_refuses_a_settled_foreign_or_expired_try_before_any_launch(self):
        self.t.reserve()
        self.t.begin(10.0)
        self.c.tick(20.0)                                        # past its fixed deadline
        with self.assertRaises(chain.StopRun):
            self.t.admit()
        self.t.settle()
        other = self.tries(owner="main:" + "b" * 32)
        other.state = {"next": 1, "open": {"key": "s1/try-0", "state": "begun", "start": 1000.0, "deadline": 1010.0}}
        with self.assertRaises(chain.StopRun):                   # another owner
            other.admit()
        self.t.state = {"next": 1, "open": {"key": "s1/try-0", "state": "begun", "start": 1000.0, "deadline": 1010.0}}
        with self.assertRaises(chain.StopRun):                   # settled: nothing more runs under it
            self.t.admit()

    def test_overlap_with_another_open_interval_is_counted_once_and_caps_the_try(self):
        self.led.begin("worker/try-0", "T2:" + "a" * 32, 400.0)  # a synthetic open worker interval
        self.c.tick(100.0)
        self.t.reserve()
        iv = self.t.begin(2000.0)
        self.assertEqual(iv["cap_s"], 1000.0 - 100.0 - 0.0)      # the budget left on the union at begin
        self.c.tick(100.0)
        self.led.settle("worker/try-0", "T2:" + "a" * 32)
        self.t.settle()
        self.assertEqual(self.led.used_s(), 200.0)               # the union, not 300


class Recovery(Base):
    def test_reserved_with_no_interval_is_voided(self):
        self.t.reserve()                                         # a cut before the ledger's begin
        fresh = self.tries(state=dict(self.t.state))
        self.assertIsNone(fresh.recover())
        self.assertEqual(fresh.state, {"next": 1, "open": None})
        self.assertEqual(fresh.reserve(), "s1/try-1")

    def test_reserved_with_an_interval_copies_its_start_then_settles(self):
        self.t.reserve()
        self.led.begin("s1/try-0", self.t.owner, 600.0)          # begun, cut before the journal copy
        fresh = self.tries(state={"next": 1, "open": {"key": "s1/try-0", "state": "reserved"}})
        self.c.tick(30.0)
        iv = fresh.recover()                                     # no record: never launched
        self.assertEqual((iv["start"], iv["end"]), (1000.0, 1030.0))
        self.assertEqual(fresh.recover(), None)

    def test_a_record_naming_the_try_is_owned_until_reconcile_settles_it(self):
        self.t.reserve()
        self.t.begin(600.0)
        fresh = self.tries(state=dict(self.t.state, open=dict(self.t.state["open"])))
        self.assertEqual(fresh.recover("s1/try-0", record=True), "owned")
        self.assertIsNone(self.led.interval("s1/try-0")["end"])  # nothing settled by recovery itself

    def test_a_settled_try_keeps_its_stored_end(self):
        self.t.reserve()
        self.t.begin(600.0)
        self.c.tick(10.0)
        stored = self.led.settle("s1/try-0", self.t.owner)[0]    # settled, cut before the journal
        fresh = self.tries(state={"next": 1, "open": {"key": "s1/try-0", "state": "begun",
                                                      "start": 1000.0, "deadline": 1600.0}})
        self.c.tick(500.0)
        self.assertEqual(fresh.recover("s1/try-0", record=True), stored)
        self.assertIsNone(fresh.state["open"])
        self.assertEqual(fresh.recover("s1/try-0", record=True), stored)   # record not yet closed

    def test_unknown_or_conflicting_records_pause(self):
        self.t.reserve()
        self.t.begin(600.0)
        cases = {
            "a record with no try key": dict(record_key=None, record=True),
            "a record naming another try": dict(record_key="s1/try-7", record=True),
        }
        for name, kw in cases.items():
            with self.subTest(name), self.assertRaises(chain.StopRun):
                self.tries(state=dict(self.t.state, open=dict(self.t.state["open"]))).recover(**kw)
        with self.subTest("a record the journal does not hold"), self.assertRaises(chain.StopRun):
            self.tries(state={"next": 0, "open": None}).recover("s1/try-0", record=True)
        with self.subTest("a begun try the ledger does not hold"), self.assertRaises(chain.StopRun):
            self.tries(state={"next": 3, "open": {"key": "s1/try-2", "state": "begun", "start": 1.0,
                                                  "deadline": 2.0}}).recover()
        with self.subTest("another journaled start"), self.assertRaises(chain.StopRun):
            self.tries(state={"next": 1, "open": {"key": "s1/try-0", "state": "begun", "start": 999.0,
                                                  "deadline": 1600.0}}).recover()
        with self.subTest("another owner"), self.assertRaises(chain.StopRun):
            self.tries(state=dict(self.t.state, open=dict(self.t.state["open"])),
                       owner="main:" + "b" * 32).recover()
        with self.subTest("a malformed sequence"), self.assertRaises(chain.StopRun):
            self.tries(state={"next": -1, "open": None})


class Ownership(Base):
    """The durable launch intent and the ledger audit (Dots, Dec 30 20:10 UTC, item 1)."""

    def test_an_owned_try_with_no_record_is_unknown_never_unlaunched(self):
        self.t.reserve()
        self.t.begin(600.0)
        self.t.own()
        self.assertEqual(self.t.state["open"]["state"], "owned")
        fresh = self.tries(state=dict(self.t.state, open=dict(self.t.state["open"])))
        with self.assertRaises(chain.StopRun):
            fresh.recover()
        self.assertIsNone(self.led.interval("s1/try-0")["end"])
        self.assertEqual(fresh.recover("s1/try-0", record=True), "owned")   # its record found: owned

    def test_a_record_written_before_the_owned_marker_is_still_owned(self):
        self.t.reserve()
        self.t.begin(600.0)                                      # begun; the record then the cut
        fresh = self.tries(state=dict(self.t.state, open=dict(self.t.state["open"])))
        self.assertEqual(fresh.recover("s1/try-0", record=True), "owned")

    def test_the_audit_refuses_what_the_journal_does_not_explain(self):
        owner = self.t.owner
        cases = {}

        def orphan():                                            # an open interval, no journal entry
            self.led.begin("s1/try-0", owner, 10.0)
            return self.tries(state={"next": 1, "open": None})
        cases["an unexplained open interval"] = orphan

        def behind():                                            # the journal removed or rolled back
            self.led.begin("s1/try-0", owner, 10.0)
            self.led.settle("s1/try-0", owner)
            return self.tries(state={"next": 0, "open": None})
        cases["a counter behind the ledger"] = behind

        def foreign():
            self.led.begin("s1/try-0", "main:" + "b" * 32, 10.0)
            self.led.settle("s1/try-0", "main:" + "b" * 32)
            return self.tries(state={"next": 1, "open": None})
        cases["another owner's key"] = foreign

        def odd():
            self.led.begin("s1/extra", owner, 10.0)
            return self.tries(state={"next": 0, "open": None})
        cases["a key outside the sequence"] = odd
        for name, make in cases.items():
            with self.subTest(name):
                self.tearDown()
                self.setUp()
                t = make()
                with self.assertRaises(chain.StopRun):
                    t.recover()
                with self.assertRaises(chain.StopRun):
                    t.reserve()                                  # and no new try over it

    def test_every_state_has_exactly_its_fields(self):
        bad = [{"next": 1, "open": {"key": "s1/try-0", "state": "reserved", "start": 1.0}},
               {"next": 1, "open": {"key": "s1/try-0", "state": "begun", "start": 1.0}},
               {"next": 1, "open": {"key": "s1/try-0", "state": "owned", "start": 2.0, "deadline": 1.0}},
               {"next": 2, "open": {"key": "s1/try-0", "state": "begun", "start": 1.0, "deadline": 2.0}},
               {"next": 1, "open": {"key": "s2/try-0", "state": "begun", "start": 1.0, "deadline": 2.0}},
               {"next": 1, "open": {"key": "s1/try-0", "state": "settled", "start": 1.0, "deadline": 2.0}},
               {"next": True, "open": None}]
        for st in bad:
            with self.subTest(st), self.assertRaises(chain.StopRun):
                self.tries(state=st)
        self.tries(state={"next": 1, "open": {"key": "s1/try-0", "state": "owned", "start": 1.0, "deadline": 2.0}})


class Guarded(Base):
    def test_a_refused_identity_or_journal_write_changes_nothing_in_the_ledger(self):
        from experiments.stg04_3d.driver.tries import LedgerStop
        self.t.reserve()
        self.t.begin(600.0)
        self.t.own()
        ok = [True]

        def guard():
            if not ok[0]:
                raise chain.StopRun("the run's manifest is not the one this controller bound")
        self.t.guard = guard
        ok[0] = False
        for call in (self.t.settle, self.t.admit, self.t.left, self.t.recover, self.t.audit):
            with self.subTest(call.__name__), self.assertRaises(LedgerStop):
                call()
        self.assertIsNone(self.led.interval("s1/try-0")["end"])     # no debit
        ok[0] = True
        self.t.save = lambda: (_ for _ in ()).throw(OSError("disk full"))
        with self.assertRaises(LedgerStop):
            self.t.settle()                                      # the ledger settled; the journal refused
        self.assertIsNotNone(self.led.interval("s1/try-0")["end"])
        fresh = self.tries(state={"next": 1, "open": {"key": "s1/try-0", "state": "owned",
                                                      "start": 1000.0, "deadline": 1600.0}})
        self.assertEqual(fresh.recover("s1/try-0", record=True)["end"],
                         self.led.interval("s1/try-0")["end"])  # recovery reuses its stored end


class Projection(Base):
    def test_a_same_boot_wall_jump_moves_nothing_and_the_child_agrees(self):
        t0 = self.led.now()
        a = self.led.projection()
        for jump in (+3600.0, -3600.0):
            with self.subTest(jump):
                self.c.w += jump                                 # the wall clock is set; boot time is not
                self.c.b += 10.0
                now = self.led.now()
                child = lg.project(a, boot_id=lambda: self.c.id, boottime=lambda: self.c.b)
                self.assertEqual(now, child)
        self.assertEqual(now, t0 + 20.0)

    def test_the_child_refuses_another_boot_or_a_bad_anchor(self):
        a = self.led.projection()
        with self.assertRaises(lg.LedgerError):
            lg.project(a, boot_id=lambda: "boot-2", boottime=lambda: self.c.b)
        with self.assertRaises(lg.LedgerError):
            lg.project(a, boot_id=lambda: self.c.id, boottime=lambda: a["boot0"] - 1.0)
        for bad in (None, {}, dict(a, wall0=float("nan")), dict(a, extra=1)):
            with self.subTest(bad), self.assertRaises(lg.LedgerError):
                lg.project(bad, boot_id=lambda: self.c.id, boottime=lambda: self.c.b)

    def test_a_new_boot_without_a_trusted_wall_is_refused_by_the_controller(self):
        self.led.now()
        self.led.close()
        self.c.id, self.c.b = "boot-2", 5.0
        self.led = self.ledger()
        with self.assertRaises(lg.LedgerError):                  # its first reading of time
            self.led.now()
        with self.assertRaises(lg.LedgerError):                  # and so every projection
            self.led.projection()


if __name__ == "__main__":
    unittest.main()
