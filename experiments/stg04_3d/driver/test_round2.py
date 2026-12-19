"""Dots, b31a858 items 2 and 6, and the driver part of item 1: a recorded stop holds on resume
(one failure plus a driver death starts no chunk; a failed launch gate is checked again), the
resume audit of every processed record, the reservation for dump j-1's records, the full
allocation in a deletion's confirmation, the clock through a failure after a chunk, the watcher
through processing stalls, and the per-dump products before a dump counts as processed."""
import json
import os

from experiments.stg04_3d.driver import chain, fakes, gates, watcher
from experiments.stg04_3d.driver.test_driver import Base, cfg, saves


class Counting(fakes.FakeEnzo):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.budgets = []

    def run_chunk(self, a, b, monitor=None, budget_h=float("inf")):
        self.budgets.append(budget_h)
        return super().run_chunk(a, b, monitor, budget_h)


class Stops(Base):
    def driver(self, enzo, disk, **kw):
        return chain.Driver(saves(), os.path.join(self.tmp, "work"), enzo, fakes.FakePass("reducer"),
                            fakes.FakePass("reference"), cfg(**kw), disk=disk)

    def test_one_failure_and_a_driver_death_start_no_new_chunk(self):
        run, disk = os.path.join(self.tmp, "run"), self.make_disk()
        d = self.driver(fakes.FakeEnzo(run, crash_on={1}, die_on={4}), disk)
        with self.assertRaises(fakes.DriverDied):
            d.run()
        self.assertEqual(d.res.failures, 1)
        again = Counting(run)
        r = self.driver(again, disk).run()
        self.assertEqual((r.status, r.failures), ("second failure", 2))
        self.assertEqual(again.started, 0)
        third = Counting(run)                       # and the stop stays recorded
        r = self.driver(third, disk).run()
        self.assertEqual((r.status, third.started), ("second failure", 0))

    def test_a_failed_launch_gate_is_checked_again_on_resume(self):
        run = os.path.join(self.tmp, "run")
        small = self.make_disk(capacity=0.5)
        r = self.driver(fakes.FakeEnzo(run), small).run()
        self.assertTrue(r.status.startswith("paused for Peter: launch gate"))
        again = Counting(run)
        r = self.driver(again, self.make_disk(capacity=0.5)).run()
        self.assertTrue(r.status.startswith("paused for Peter: launch gate"))
        self.assertEqual(again.started, 0)
        r = self.driver(fakes.FakeEnzo(run), self.make_disk()).run()
        self.assertEqual(r.status, "endpoint reached")

    def test_seven_days_recorded_holds_on_resume(self):
        run, disk = os.path.join(self.tmp, "run"), self.make_disk()
        r = self.driver(fakes.FakeEnzo(run, hours_per_chunk=30.0), disk).run()
        self.assertEqual(r.status, "7 days elapsed")
        again = Counting(run)
        r = self.driver(again, disk).run()
        self.assertEqual((r.status, again.started), ("7 days elapsed", 0))


class Audit(Base):
    def died(self):
        run, disk = os.path.join(self.tmp, "run"), self.make_disk()
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), fakes.FakeEnzo(run, die_on={6}),
                         fakes.FakePass("reducer"), fakes.FakePass("reference"), cfg(), disk=disk)
        with self.assertRaises(fakes.DriverDied):
            d.run()
        return d, run, disk

    def resume(self, run, disk):
        self.red2, self.ref2 = fakes.FakePass("reducer"), fakes.FakePass("reference")
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), fakes.FakeEnzo(run), self.red2, self.ref2,
                         cfg(), disk=disk)
        return d, d.run()

    def test_an_old_corrupt_record_with_its_dump_kept_is_replayed(self):
        d, run, disk = self.died()
        kept = 0                                    # the transition dump: retained, long processed
        self.assertIn(kept, d.processed)
        self.assertLess(kept, d.chain[-1] - 1)
        path = os.path.join(d.store_red.root, d.names[kept] + ".json")
        with open(path, "a") as f:
            f.write(" ")                            # bytes changed: the hash no longer holds
        d2, r = self.resume(run, disk)
        self.assertEqual(r.status, "endpoint reached")
        self.assertTrue(any(e[0] == "audit: record lost or corrupt" for e in r.events))
        self.assertTrue(d2.store_red.verify(d2.names[kept]))

    def test_both_files_gone_are_found_from_the_state(self):
        d, run, disk = self.died()
        kept = next(i for i, s in enumerate(saves()) if s.kind == "kept")
        for store in (d.store_red, d.store_ref):
            for ext in (".json", ".sha256"):
                os.remove(os.path.join(store.root, d.names[kept] + ext))
        d2, r = self.resume(run, disk)
        self.assertEqual(r.status, "endpoint reached")
        self.assertTrue(d2.store_ref.verify(d2.names[kept]))

    def test_a_lost_record_whose_dump_was_deleted_stops_the_run(self):
        d, run, disk = self.died()
        gone = d.deleted_idx[0]
        self.assertIn(gone, d.processed)
        os.remove(os.path.join(d.store_ref.root, d.names[gone] + ".json"))
        d2, r = self.resume(run, disk)
        self.assertEqual(r.status, chain.TERMINAL[2])
        _, r = self.resume(run, disk)               # held by the next process too
        self.assertEqual(r.status, chain.TERMINAL[2])


class AuditRestart(Base):
    """Dots, acf95f1 item 4: a restart in the middle of a repair."""

    class DiesOnce(fakes.FakePass):
        def process(self, path):
            if self.calls == 0:
                self.calls += 1
                raise fakes.DriverDied("driver died during the audit's replay")
            return super().process(path)

    def test_a_second_resume_still_repairs_before_downstream_work(self):
        run, disk, work = os.path.join(self.tmp, "run"), self.make_disk(), os.path.join(self.tmp, "work")
        r = chain.Driver(saves(), work, fakes.FakeEnzo(run), fakes.FakePass("reducer"),
                         fakes.FakePass("reference"), cfg(), disk=disk).run()
        self.assertEqual((r.status, r.failures), ("endpoint reached", 0))        # a clean stop
        with open(os.path.join(work, chain.STATE)) as f:
            name = json.load(f)["names"]["0"]                                   # the transition dump
        for store in ("reducer", "reference"):
            for ext in (".json", ".sha256"):
                os.remove(os.path.join(work, store, name + ext))
        d1 = chain.Driver(saves(), work, fakes.FakeEnzo(run), self.DiesOnce("reducer"),
                          fakes.FakePass("reference"), cfg(), disk=disk)
        with self.assertRaises(fakes.DriverDied):
            d1.run()                                                            # mid-repair
        self.assertNotIn(0, d1.processed)
        d2 = chain.Driver(saves(), work, fakes.FakeEnzo(run), fakes.FakePass("reducer"),
                          fakes.FakePass("reference"), cfg(), disk=disk)
        self.assertIn(0, d2.repairs)                                            # on disk
        r = d2.run()
        self.assertEqual((r.status, r.failures), ("endpoint reached", 1))     # the one death
        self.assertIn(0, d2.processed)
        self.assertTrue(d2.store_red.verify(name) and d2.store_ref.verify(name))
        self.assertEqual(d2.repairs, set())


class Space(Base):
    def test_dump_j_minus_1_records_are_reserved_while_j_is_written(self):
        d = chain.Driver(saves(), os.path.join(self.tmp, "work"), fakes.FakeEnzo(os.path.join(self.tmp, "run")),
                         fakes.FakePass("r"), fakes.FakePass("f"), cfg(sizes=gates.Sizes(1.0, 1.0, 0.25, 0.05)),
                         disk=self.make_disk())
        base = gates.reserved(d.saves, 4, d.cfg.sizes, True, ())
        self.assertAlmostEqual(d._reserved_unwritten(3), base + 0.3)
        d.processed.add(2)
        self.assertAlmostEqual(d._reserved_unwritten(3), base)

    def test_a_small_allocation_needs_its_full_release(self):
        self.assertFalse(gates.deletion_confirmed(False, 10.0, 10.0, 0.0005))
        self.assertFalse(gates.deletion_confirmed(False, 10.0, 10.0004, 0.0005))
        self.assertTrue(gates.deletion_confirmed(False, 10.0, 10.0005, 0.0005))


class Clock(Base):
    def test_a_3_h_chunk_then_a_persistent_disagreement_charges_the_chunk(self):
        enzo = Counting(os.path.join(self.tmp, "run"), hours_for=lambda i: 3.0 if i == 0 else 1.0)
        c = cfg(verify_hours=0.0, pause_hours=0.0)
        r = self.run_driver(enzo=enzo, cfg=c, red=fakes.FakePass("reducer", hours=0.0),
                            ref=fakes.FakePass("reference", hours=0.0, disagree_on={0, 1}))
        self.assertEqual((r.status, r.failures), ("endpoint reached", 1))
        # the 3 h chunk ran beside the transition dump's processing, which then failed twice:
        # the chunk's hours are charged, and the retry's chunk gets the reduced budget
        self.assertAlmostEqual(enzo.budgets[1], 168.0 - 3.0)

    def test_failed_processing_beyond_the_chunk_is_charged_once(self):
        enzo = Counting(os.path.join(self.tmp, "run"))
        c = cfg(verify_hours=0.0, pause_hours=0.0)
        r = self.run_driver(enzo=enzo, cfg=c, red=fakes.FakePass("reducer", hours=2.5),
                            ref=fakes.FakePass("reference", hours=0.0, disagree_on={0, 1}))
        self.assertEqual(r.failures, 1)
        # a 1 h chunk beside two failed 2.5 h passes: 5 h of processing, 4 h beyond the chunk
        self.assertAlmostEqual(enzo.budgets[1], 168.0 - 1.0 - 4.0)
        # the retry recomputes once from the dump: no divergence with the failed pair
        self.assertFalse(any(e[0] == "divergence" for e in r.events))

    def test_the_watcher_samples_through_a_processing_stall(self):
        seen = []

        def probe(d, t):
            seen.append(t)
            return watcher.Sample(t, 10, 1, 1, 500, t)
        r = self.run_driver(probe=probe, red=fakes.FakePass("reducer", hours=2.0),
                            ref=fakes.FakePass("reference", hours=0.0))
        self.assertEqual(r.status, "endpoint reached")
        # eight 1 h chunks, each with dump j-1's 2 h processing beside it (1 h stall after six
        # of them), and the drain's two dumps: samples through the stalls too
        self.assertGreater(len(seen), 8 * 120 + 6 * 120)

    def test_a_stall_stopped_by_the_watcher_is_a_failure(self):
        n = [0]

        def probe(d, t):
            n[0] += 1
            return watcher.Sample(t, 60 if n[0] == 8 * 120 + 5 else 10, 1, 1, 500, t)
        r = self.run_driver(probe=probe, red=fakes.FakePass("reducer", hours=2.0),
                            ref=fakes.FakePass("reference", hours=0.0))
        self.assertGreaterEqual(r.failures, 1)


class Overrun(Base):
    def test_the_watcher_samples_a_failed_pass_that_ran_past_its_chunk(self):
        # Dots, acf95f1 item 6: two failed 2.5 h passes beside a 1 h chunk overrun it by 4 h;
        # the watcher samples that overrun, and the time is charged once
        seen = []

        def probe(d, t):
            seen.append(t)
            return watcher.Sample(t, 10, 1, 1, 500, t)
        enzo = Counting(os.path.join(self.tmp, "run"))
        r = self.run_driver(enzo=enzo, probe=probe, cfg=cfg(verify_hours=0.0, pause_hours=0.0),
                            red=fakes.FakePass("reducer", hours=2.5),
                            ref=fakes.FakePass("reference", hours=0.0, disagree_on={0, 1}))
        self.assertEqual(r.failures, 1)
        first_chunk = 120
        self.assertEqual(seen[first_chunk:first_chunk + 3], [30.0, 60.0, 90.0])   # the overrun's samples
        self.assertGreaterEqual(len(seen), first_chunk + 4 * 120)
        self.assertAlmostEqual(enzo.budgets[1], 168.0 - 1.0 - 4.0)

    def test_a_watcher_stop_during_the_overrun_is_the_failure(self):
        n = [0]

        def probe(d, t):
            n[0] += 1
            return watcher.Sample(t, 60 if n[0] == 125 else 10, 1, 1, 500, t)
        r = self.run_driver(probe=probe, cfg=cfg(verify_hours=0.0, pause_hours=0.0),
                            red=fakes.FakePass("reducer", hours=2.5),
                            ref=fakes.FakePass("reference", hours=0.0, disagree_on={0, 1}))
        self.assertTrue(any(e[0] == "watcher" for e in r.events))
        self.assertEqual(r.failures, 1)


class Products(Base):
    class Omits(fakes.FakePass):
        def process(self, path):
            rec, h = super().process(path)
            if rec is not None and self.calls == 3:
                rec = {k: v for k, v in rec.items() if k != sorted(rec)[0]}
            return rec, h

    def test_a_failed_consistency_check_holds_the_dump(self):
        # the real run plugs rebuild/validate.check_dump in here (Dots, acf95f1 item 1)
        calls = []

        def check(path, rec):
            calls.append(path)
            return ["labelled components hold 0 cells, the native mask 5"] if len(calls) == 1 else []
        r = self.run_driver(cfg=cfg(product_check=check))
        self.assertTrue(any("native mask" in e[2] for e in r.events if e[0] == "pause"))
        self.assertEqual(r.status, "endpoint reached")

    def test_a_record_missing_a_product_is_not_processed(self):
        r = self.run_driver(red=self.Omits("reducer"), ref=self.Omits("reference"))
        self.assertTrue(self.pauses(r, "process"))
        self.assertTrue(any("lacks" in e[2] for e in r.events if e[0] == "pause"))
        self.assertEqual(r.status, "endpoint reached")             # recomputed whole on the retry
