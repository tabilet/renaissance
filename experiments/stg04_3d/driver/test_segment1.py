"""The segment-1 runner (Dots' seventh and eighth reviews): gated before every invocation."""
import unittest

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import segment1 as s1
from experiments.stg04_3d.driver import fixture_tries as ft



def ck(dumps):
    """The names a real stop marks restartable: the dumps of the stopping (highest) cycle."""
    top = max(c for c, _, _ in dumps)
    return [n for c, _, n in dumps if c == top]

class Volume:
    """Measured free space: capacity less the files on it."""
    def __init__(self, capacity, size=10.0):
        self.capacity, self.size, self.files, self.others = capacity, size, set(), 0.0

    def free(self):
        return self.capacity - self.size * len(self.files) - self.others


class Fake:
    def __init__(self, vol, chunks=3, need=25.0, cpu_per_chunk=2, crash_at=(), bad=(),
                 undeletable=(), hours=(20.0,), cap_h=1000.0, end_as="final", end_bad=False):
        self.vol, self.chunks, self.need = vol, chunks, need
        self.cpu, self.crash_at, self.bad, self.undeletable = cpu_per_chunk, set(crash_at), set(bad), set(undeletable)
        self.calls, self.gates, self.t, self.hours = [], 0, 0.0, hours
        self.done, self.cap_s, self.intervals = 0, cap_h * 3600, []
        self.end_as, self.end_bad = end_as, end_bad
        self.tries = ft.make(lambda: self.t, self.cap_s)

    @property
    def spent(self):
        return self.tries.ledger.used_s()

    def scan(self):
        return set(self.vol.files)

    def invoke(self, resume, interval):
        k = len(self.calls)
        self.calls.append(resume)
        self.intervals.append(interval)
        self.t += 3600 * self.hours[min(k, len(self.hours) - 1)]
        if k in self.crash_at:
            self.vol.files.add(f"partial{k}")
            raise RuntimeError("killed")
        self.done += 1
        out = []
        for c in range(self.cpu):
            n = f"DD{k}_{c}"
            self.vol.files.add(n)
            out.append((10 * k + c, "cpu", n))
        end = self.done == self.chunks
        if end and self.end_as == "final":
            self.vol.files.add("transition")
            out.append((10 * k + self.cpu, "final", "transition"))
            return s1.ChunkOutput(out, end, "transition", checkpoints=ck(out))
        if end:
            # the CPU-time rule wrote on the StopTime cycle, so the final writer skipped: the
            # last CPU-time dump is the one at z = 30
            if self.end_bad:
                self.bad.add(out[-1][2])
            return s1.ChunkOutput(out, end, out[-1][2], checkpoints=ck(out))
        return s1.ChunkOutput(out, end, checkpoints=ck(out))

    def verify(self, n):
        return n not in self.bad

    def delete(self, n):
        if n in self.undeletable:
            return False
        self.vol.files.discard(n)
        return True

    def gate(self):
        self.gates += 1
        if self.vol.free() < self.need:
            raise chain.StopRun("paused for Peter: space for save 0")

    def pause(self, why):
        raise chain.StopRun(f"paused for Peter: {why}")

    def runner(self):
        return s1.Segment1Runner(self.invoke, self.verify, self.delete, self.gate, self.pause,
                                 lambda: self.t, self.tries, self.scan)


class Segment1(unittest.TestCase):
    def test_gated_before_every_invocation_and_resumes_from_the_newest(self):
        f = Fake(Volume(100.0))
        r = f.runner()
        self.assertEqual(r.write(), "transition")
        self.assertEqual(f.gates, 3)
        self.assertEqual(f.calls, [None, "DD0_1", "DD1_1"])
        # only the transition dump is left: each older generation deleted once the next verified
        self.assertEqual(f.vol.files, {"transition"})

    def test_space_lost_between_chunks_pauses_before_the_next_invocation(self):
        f = Fake(Volume(100.0))
        r = f.runner()
        real = f.invoke

        def invoke(resume, interval):
            out = real(resume, interval)
            f.vol.others += 70.0          # another process after the first chunk
            return out
        r.invoke = invoke
        with self.assertRaises(chain.StopRun):
            r.write()
        self.assertEqual(len(f.calls), 1)

    def test_unconfirmed_deletion_stays_held_and_the_gate_sees_it(self):
        # need 25 of 60; with one dump per chunk held because its deletion is not confirmed, the
        # measured free space falls and the gate stops before an invocation it could not finish
        f = Fake(Volume(60.0), chunks=5, undeletable={"DD0_0", "DD1_0", "DD2_0", "DD3_0"})
        r = f.runner()
        with self.assertRaises(chain.StopRun):
            r.write()
        self.assertIn("DD0_0", r.held)
        self.assertEqual(len(f.calls), 3)
        self.assertLess(f.vol.free(), f.need)

    def test_crash_is_a_failure_and_the_retry_is_gated_from_the_same_dump(self):
        f = Fake(Volume(100.0), crash_at={1})
        r = f.runner()
        with self.assertRaises(chain.Failure):
            r.write()
        self.assertEqual(r.resume, "DD0_1")
        self.assertEqual(r.evidence, ["partial1"])     # the crashed chunk's partial file kept
        f.vol.others += 70.0               # the partial file and others now hold the space
        with self.assertRaises(chain.StopRun):
            r.write()                      # the driver's retry: gated, nothing invoked
        self.assertEqual(len(f.calls), 2)
        f.vol.others -= 70.0
        self.assertEqual(r.write(), "transition")
        self.assertEqual(f.calls[2], "DD0_1")
        self.assertIn("partial1", f.vol.files)          # never released by the later success

    def test_failed_newest_is_evidence_and_the_continuation_resumes_before_it(self):
        f = Fake(Volume(100.0), bad={"DD1_1"})
        r = f.runner()
        with self.assertRaises(chain.Failure):
            r.write()                                   # failed twice: a failure, kept
        # a chunk with a failed dump promotes nothing, not even its verified sibling DD1_0
        # (Dots' review of c24b518, item 2): the last committed resume point stays
        self.assertEqual((r.resume, r.evidence), ("DD0_1", ["DD1_1"]))
        self.assertIn("DD1_0", r.held)                  # verified, held, not promoted
        self.assertEqual(r.write(), "transition")       # the driver's retry continues
        self.assertEqual(f.calls[2], "DD0_1")
        self.assertIn("DD1_1", f.vol.files)             # the failed dump is still on the volume
        self.assertEqual(f.vol.files, {"DD1_1", "transition"})
        f2 = Fake(Volume(100.0), bad={"DD0_0", "DD0_1"})
        r2 = f2.runner()
        with self.assertRaises(chain.Failure):
            r2.write()
        self.assertEqual(sorted(r2.evidence), ["DD0_0", "DD0_1"])

    def test_a_dump_that_verifies_on_its_retry_counts(self):
        f = Fake(Volume(100.0))
        seen = {}

        def verify(n):
            seen[n] = seen.get(n, 0) + 1
            return n != "DD0_1" or seen[n] > 1
        f.verify = verify
        self.assertEqual(f.runner().write(), "transition")
        self.assertEqual(seen["DD0_1"], 2)

    def test_cpu_dump_at_the_physical_endpoint_is_the_transition(self):
        f = Fake(Volume(100.0), end_as="cpu")
        r = f.runner()
        self.assertEqual(r.write(), "DD2_1")
        self.assertEqual(r.lineage, ["DD0_1", "DD1_1", "DD2_1"])
        self.assertEqual(f.vol.files, {"DD2_1"})

    def test_an_earlier_checkpoint_is_never_the_end(self):
        # segment 1 reports its end, but the dump at z = 30 fails: nothing in that chunk is
        # promoted, so the last committed DD1_1 stays the resume point, not the transition
        f = Fake(Volume(100.0), end_as="cpu", end_bad=True)
        r = f.runner()
        with self.assertRaises(chain.Failure):
            r.write()
        self.assertIsNone(r.final)
        self.assertEqual((r.resume, r.evidence), ("DD1_1", ["DD2_1"]))

    def test_every_attempt_is_charged_to_the_outer_budget(self):
        # three chunks of 20 h each fit the 24 h interval but not a 50 h cap: the third is
        # given the 10 h left, overruns it, and the ledger stops the run
        f = Fake(Volume(100.0), chunks=4, cap_h=50.0)
        r = f.runner()
        with self.assertRaises(chain.StopRun) as e:
            r.write()
        # the third try's fixed bound is the 10 h left of the cap: its 20 h chunk overruns it
        self.assertIn("over the 10.00 h interval", str(e.exception))
        self.assertEqual(f.intervals, [86400.0, 86400.0, 36000.0])
        self.assertEqual(r.charged_s, 60 * 3600.0)
        # a failed attempt is charged once too, and no time left means no invocation
        g = Fake(Volume(100.0), crash_at={0}, cap_h=20.0)
        rg = g.runner()
        with self.assertRaises(chain.Failure):
            rg.write()
        self.assertEqual(g.spent, 20 * 3600.0)
        with self.assertRaises(chain.StopRun):
            rg.write()
        self.assertEqual(len(g.calls), 1)

    def test_a_ledger_refusal_inside_the_verifier_is_not_a_failed_check(self):
        from experiments.stg04_3d.driver.tries import LedgerStop
        f = Fake(Volume(100.0))
        seen = []

        def verify(n):
            seen.append(n)
            raise LedgerStop("the run's clock: refused")
        f.verify = verify
        r = f.runner()
        with self.assertRaises(LedgerStop):
            r.write()
        self.assertEqual((len(f.calls), len(seen)), (1, 1))    # no retry of the check or the chunk
        self.assertIsNone(f.tries.ledger.interval("s1/try-0")["end"])   # nothing settled

    def test_late_checkpoint_pauses(self):
        f = Fake(Volume(100.0), hours=(20.0, 25.0))
        r = f.runner()
        with self.assertRaises(chain.StopRun) as e:
            r.write()
        self.assertIn("over the 24.00 h interval", str(e.exception))
        self.assertEqual(len(f.calls), 2)

    def test_a_crash_that_crosses_the_cap_keeps_its_partial_file(self):
        f = Fake(Volume(100.0), crash_at={0}, cap_h=10.0)
        r = f.runner()
        with self.assertRaises(chain.Failure):
            r.write()                       # the crash is a failure, settled after the bookkeeping
        self.assertEqual(r.evidence, ["partial0"])
        self.assertEqual(f.spent, 20 * 3600.0)
        with self.assertRaises(chain.StopRun) as e:
            r.write()                       # and nothing is left for another try
        self.assertIn("no time left", str(e.exception))
        self.assertEqual(len(f.calls), 1)

    def test_a_verifier_that_raises_has_failed_that_check(self):
        f = Fake(Volume(100.0))
        seen = {}

        def verify(n):
            seen[n] = seen.get(n, 0) + 1
            if n == "DD0_1" and seen[n] == 1:
                raise IOError("read error")
            return True
        f.verify = verify
        self.assertEqual(f.runner().write(), "transition")       # passed on its retry
        g = Fake(Volume(100.0))

        def broken(n):
            if n == "DD0_1":
                raise IOError("read error")
            return True
        g.verify = broken
        rg = g.runner()
        with self.assertRaises(chain.Failure):
            rg.write()
        self.assertEqual((rg.evidence, rg.resume), (["DD0_1"], None))     # nothing promoted
        self.assertEqual(g.spent, 20 * 3600.0)                   # charged once

    def test_outputs_are_journaled_before_verification(self):
        f = Fake(Volume(100.0), chunks=1)
        states = []
        r = f.runner()
        r.journal = states.append
        r.write()
        first = next(st for st in states if st["pending"])
        self.assertEqual(first["pending"], ["DD0_0", "DD0_1", "transition"])
        self.assertEqual(first["held"] + first["evidence"], [])

    def test_bookkeeping_cut_short_is_recovered_as_evidence(self):
        # a stop in the middle of verification leaves pending names; the next call keeps them
        f = Fake(Volume(100.0))
        r = f.runner()
        calls = {"n": 0}

        def verify(n):
            calls["n"] += 1
            if calls["n"] == 2:
                raise chain.StopRun("paused for Peter: operator stop")
            return True
        r.verify = verify
        with self.assertRaises(chain.StopRun):
            r.write()
        self.assertEqual(r.pending, ["DD0_1"])
        r.verify = f.verify
        self.assertEqual(r.write(), "transition")
        self.assertIn("DD0_1", r.evidence)
        self.assertIn("DD0_1", f.vol.files)

    def test_a_failed_scan_is_retried_before_the_next_invocation(self):
        f = Fake(Volume(100.0), crash_at={0})
        r = f.runner()
        r.scan = lambda: (_ for _ in ()).throw(IOError("listing failed"))
        with self.assertRaises(chain.Failure):
            r.write()
        self.assertTrue(r.rescan)
        r.scan = f.scan
        self.assertEqual(r.write(), "transition")
        self.assertIn("partial0", r.evidence)
        self.assertFalse(r.rescan)

    def test_sustained_listing_failure_launches_nothing_more(self):
        f = Fake(Volume(100.0), crash_at={0})
        r = f.runner()
        states = []
        r.journal = states.append

        def broken():
            raise IOError("listing failed")
        r.scan = broken
        with self.assertRaises(chain.Failure):
            r.write()
        for _ in range(3):                     # the driver's retries, and a resumed process
            with self.assertRaises(chain.StopRun) as e:
                r.write()
            self.assertIn("could not be listed", str(e.exception))
        self.assertEqual(len(f.calls), 1)      # no further writer invocation
        self.assertTrue(r.rescan and states[-1]["rescan"])
        r.scan = f.scan                        # once a listing succeeds, the run goes on
        self.assertEqual(r.write(), "transition")
        self.assertIn("partial0", r.evidence)

    def test_gate_and_cleanup_time_are_charged(self):
        f = Fake(Volume(100.0), chunks=2)
        real_delete, real_gate = f.delete, f.gate

        def slow_delete(n):
            f.t += 3600.0                    # one hour per deletion
            return real_delete(n)

        def slow_gate():
            f.t += 1800.0
            return real_gate()
        r = f.runner()
        r.delete, r.gate = slow_delete, slow_gate
        r.write()
        # two chunks of 20 h, two gates of 0.5 h, four deletions of 1 h (DD0_0 after the first
        # chunk; DD0_1, DD1_0 and DD1_1 after the end)
        self.assertEqual(f.spent, (2 * 20 + 2 * 0.5 + 4) * 3600.0)
        # a slow gate that uses up the budget pauses before any invocation
        g = Fake(Volume(100.0), cap_h=0.25)
        rg = g.runner()

        def eat():
            g.t += 3600.0
        rg.gate = eat
        with self.assertRaises(chain.StopRun):
            rg.write()
        self.assertEqual(g.calls, [])

    def test_one_chunk_mode_never_starts_a_second_chunk(self):
        f = Fake(Volume(100.0), chunks=5, hours=(1.5,))
        r = f.runner()
        r.one_chunk, r.limit_s = True, 7200.0
        self.assertEqual(r.write(), "DD0_1")       # the verified checkpoint, no z = 30 needed
        self.assertEqual(len(f.calls), 1)
        self.assertEqual(f.vol.files, {"DD0_0", "DD0_1"})   # nothing released
        late = Fake(Volume(100.0), hours=(2.5,))
        rl = late.runner()
        rl.one_chunk, rl.limit_s = True, 7200.0
        with self.assertRaises(chain.StopRun):     # a late checkpoint is a pause, not a finish
            rl.write()
        self.assertIsNone(rl.final)

    def test_driven_by_the_driver_with_its_own_gate(self):
        # the runner as segment 1's writer inside chain.Driver: the driver's segment1_gate and
        # pause are what the runner calls
        import os
        from experiments.stg04_3d.driver import gates
        from experiments.stg04_3d.driver.test_driver import Base, cfg

        class T(Base):
            def runTest(self):
                pass
        t = T()
        t.setUp()
        try:
            from experiments.stg04_3d.driver import fakes
            enzo = fakes.FakeEnzo(os.path.join(t.tmp, "run"))
            seen = {"gates": 0}
            holder = {}
            real_write = enzo.write

            def invoke(resume, interval):
                return s1.ChunkOutput([(0, "final", "t0")], True, "t0", checkpoints=["t0"])

            def gate():
                seen["gates"] += 1
                holder["d"].segment1_gate()

            runner = s1.Segment1Runner(invoke, lambda n: True, lambda n: True, gate,
                                       lambda why: holder["d"].pause_for_peter(why), lambda: 0.0,
                                       ft.make(lambda: 0.0, 36 * 3600.0))

            def write(save, finish=True):
                runner.write(save)
                return real_write(save, finish)      # the stand-in dump at save 0's path
            enzo.write = write
            orig = chain.Driver.__init__

            def init(self, *a, **k):
                orig(self, *a, **k)
                holder["d"] = self
            chain.Driver.__init__ = init
            try:
                r = t.run_driver(enzo=enzo, cfg=cfg(stops=gates.StopPlan(2, 2)), capacity=29.0)
            finally:
                chain.Driver.__init__ = orig
            self.assertEqual(r.status, "endpoint reached")
            self.assertEqual(seen["gates"], 1)
        finally:
            t.tearDown()


class CoincidentBeforeResume(unittest.TestCase):
    """Dots ebd2125 item 4: dumps on the newest cycle are compared before either becomes the
    resume point, in a one-chunk T3 run too; on disagreement the earlier resume point stays."""

    def _run(self, agree, one_chunk):
        outs = [s1.ChunkOutput(dumps=[(40, "cpu", "DD1"), (40, "redshift", "RD1")],
                               reached_end=False, endpoint=None, checkpoints=["DD1", "RD1"])]

        def select(names):
            if not agree:
                raise chain.Failure("they differ")
            return "RD1"

        def pause(why):
            raise chain.StopRun(why)
        r = s1.Segment1Runner(invoke=lambda resume, iv: outs.pop(0), verify=lambda n: True,
                              delete=lambda n: True, gate=lambda: None, pause=pause,
                              clock=lambda: 0.0, tries=ft.make(lambda: 0.0, 36 * 3600.0), scan=lambda: set(),
                              one_chunk=one_chunk, select_endpoint=select)
        r.resume = "DD0"
        return r

    def test_agreeing_pair_resumes_from_the_redshift_dump(self):
        r = self._run(True, True)
        self.assertEqual(r.write(), "RD1")
        self.assertEqual(r.resume, "RD1")

    def test_disagreeing_pair_keeps_the_earlier_resume(self):
        for one in (True, False):
            r = self._run(False, one)
            with self.assertRaises(chain.Failure):
                r.write()
            self.assertEqual(r.resume, "DD0")
            self.assertIsNone(r.final)
            self.assertEqual(sorted(r.evidence), ["DD1", "RD1"])
            self.assertFalse(set(r.held) & {"DD1", "RD1"})


class SinglePromotion(unittest.TestCase):
    """Dots' review of c24b518, item 2: the resume point moves only after every check."""

    def _runner(self, dumps, verify, clock, pause_at=None, journal=None):
        outs = [s1.ChunkOutput(dumps=dumps, reached_end=False, endpoint=None, checkpoints=ck(dumps))]

        def pause(why):
            raise chain.StopRun(why)
        return s1.Segment1Runner(invoke=lambda resume, iv: outs.pop(0), verify=verify,
                                 delete=lambda n: True, gate=lambda: None, pause=pause,
                                 clock=clock, tries=ft.make(clock, 100.0, charges=spent), scan=lambda: set(),
                                 one_chunk=False, journal=journal)

    def test_a_corrupt_terminal_dump_beside_a_verified_sibling_moves_nothing(self):
        global spent
        spent = []
        states = []
        r = self._runner([(10, "cpu", "DD1"), (20, "cpu", "DD2")], lambda n: n != "DD2", lambda: 0.0,
                         journal=lambda st: states.append(dict(st)))
        r.resume = "DD0"
        with self.assertRaises(chain.Failure):
            r.write()
        self.assertEqual(states[-1]["resume"], "DD0")                 # what a reopen would read
        self.assertTrue(all(st["resume"] in (None, "DD0") for st in states))
        self.assertEqual((r.resume, r.lineage[-1:] if r.lineage else []), ("DD0", []))
        self.assertEqual((r.held, r.evidence), (["DD1"], ["DD2"]))
        self.assertEqual(len(spent), 1)                                 # charged once

    def test_a_newer_dump_that_is_no_checkpoint_moves_nothing(self):
        # Dots' 20:55 UTC review, item 3: a verified dump whose sealed phase is not a
        # restartable checkpoint (written after the rebuild) never becomes the resume point
        global spent
        spent = []
        outs = [s1.ChunkOutput(dumps=[(10, "cpu", "DD1"), (20, "redshift", "RD1")], reached_end=False,
                               checkpoints=[])]

        def pause(why):
            raise chain.StopRun(why)
        r = s1.Segment1Runner(invoke=lambda resume, iv: outs.pop(0), verify=lambda n: True,
                              delete=lambda n: True, gate=lambda: None, pause=pause,
                              clock=lambda: 0.0, tries=ft.make(lambda: 0.0, 100.0, charges=spent),
                              scan=lambda: set(), one_chunk=False)
        r.resume = "DD0"
        with self.assertRaises(chain.Failure) as e:
            r.write()
        self.assertIn("no restartable checkpoint", str(e.exception))
        self.assertEqual(r.resume, "DD0")
        self.assertEqual(sorted(r.held), ["DD1", "RD1"])               # kept, not released

    def test_a_valid_but_late_checkpoint_moves_nothing(self):
        global spent
        spent = []
        t = [0.0]

        def verify(n):
            t[0] += 200.0                                               # verified after the limit
            return True
        r = self._runner([(10, "cpu", "DD1")], verify, lambda: t[0])
        r.resume = "DD0"
        with self.assertRaises(chain.StopRun):
            r.write()
        self.assertEqual(r.resume, "DD0")
        self.assertEqual(len(spent), 1)


class CommitAfterEveryComparison(unittest.TestCase):
    """Dots' review of cf9a3a0, item 3: the endpoint comparison comes before the time checks,
    and resume, lineage and final are persisted together, so a crash at that write never
    leaves a partly promoted state or relaunches a finished segment."""

    def _make(self, outs, t, select, journal, charges, one_chunk=False, state=None, invokes=None, tries=None):
        def invoke(resume, iv):
            invokes.append(resume)
            return outs.pop(0)

        def pause(why):
            raise chain.StopRun(why)
        kw = dict(state or {})
        return s1.Segment1Runner(invoke=invoke, verify=lambda n: True, delete=lambda n: True,
                                 gate=lambda: None, pause=pause, clock=lambda: t[0],
                                 tries=tries if tries is not None else ft.make(lambda: t[0], 100.0, charges=charges),
                                 scan=lambda: set(), one_chunk=one_chunk, select_endpoint=select,
                                 journal=journal, **kw)

    def test_a_slow_distinct_endpoint_selection_is_timed_before_promotion(self):
        t, charges, invokes = [0.0], [], []

        def select(names):
            if len(names) > 1:
                t[0] += 200.0                     # the endpoint comparison runs past the limit
            return names[-1]
        outs = [s1.ChunkOutput(dumps=[(49, "cpu", "E1"), (50, "redshift", "E2")], reached_end=True,
                               endpoints=["E1", "E2"], checkpoints=["E1", "E2"])]
        r = self._make(outs, t, select, None, charges, invokes=invokes)
        r.resume = "DD0"
        with self.assertRaises(chain.StopRun) as e:
            r.write()
        self.assertIn("after launch", str(e.exception))
        self.assertEqual((r.resume, r.final, r.lineage), ("DD0", None, []))
        self.assertEqual(len(charges), 1)

    def _crash_then_reopen(self, one_chunk):
        t, charges, invokes, saved = [0.0], [], [], []

        class Died(Exception):
            pass

        def journal(st):
            saved.append(dict(st))
            if st["final"] is not None:
                raise Died("the process dies right after the promotion is written")
        dumps = [(50, "redshift", "RD1")]
        outs = [s1.ChunkOutput(dumps=dumps, reached_end=not one_chunk, endpoints=[] if one_chunk else ["RD1"],
                               checkpoints=["RD1"])]
        r = self._make(outs, t, lambda names: names[0], journal, charges, one_chunk=one_chunk, invokes=invokes)
        r.resume = "DD0"
        with self.assertRaises(Died):
            r.write()
        last = saved[-1]
        self.assertEqual((last["resume"], last["final"], last["lineage"][-1]), ("RD1", "RD1", "RD1"))
        # every earlier journal write still had the old resume point and no final
        self.assertTrue(all(st["resume"] in (None, "DD0") and st["final"] is None for st in saved[:-1]))
        reopened = self._make([], t, lambda names: names[0], None, charges, one_chunk=one_chunk,
                              invokes=invokes, state={k: last[k] for k in ("resume", "lineage", "held",
                                                                           "evidence", "final")})
        n = len(invokes)
        self.assertEqual(reopened.write(), "RD1")
        self.assertEqual(len(invokes), n)                  # nothing relaunched
        self.assertEqual(len(charges), 1)                  # charged once, before the crash

    def test_a_crash_at_the_terminal_promotion_reopens_finished(self):
        self._crash_then_reopen(one_chunk=False)

    def test_a_crash_at_the_one_chunk_promotion_reopens_finished(self):
        self._crash_then_reopen(one_chunk=True)


class DeadlineAfterComparison(unittest.TestCase):
    def test_deadline_checked_after_the_comparison(self):
        t = [0.0]
        outs = [s1.ChunkOutput(dumps=[(40, "cpu", "DD1"), (40, "redshift", "RD1")],
                               reached_end=False, endpoint=None, checkpoints=["DD1", "RD1"])]

        def select(names):
            t[0] += 200.0                                         # a slow comparison
            return "RD1"

        def pause(why):
            raise chain.StopRun(why)
        r = s1.Segment1Runner(invoke=lambda resume, iv: outs.pop(0), verify=lambda n: True,
                              delete=lambda n: True, gate=lambda: None, pause=pause,
                              clock=lambda: t[0], tries=ft.make(lambda: t[0], 100.0), scan=lambda: set(),
                              one_chunk=True, select_endpoint=select)
        with self.assertRaises(chain.StopRun) as e:
            r.write()
        msg = str(e.exception)
        self.assertTrue("deadline" in msg or "after launch" in msg, msg)   # timed after it
        self.assertIsNone(r.final)


if __name__ == "__main__":
    unittest.main()
