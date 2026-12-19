"""The segment-1 runner (Dots' seventh and eighth reviews): gated before every invocation."""
import unittest

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import segment1 as s1


class Volume:
    """Measured free space: capacity less the files on it."""
    def __init__(self, capacity, size=10.0):
        self.capacity, self.size, self.files, self.others = capacity, size, set(), 0.0

    def free(self):
        return self.capacity - self.size * len(self.files) - self.others


class Fake:
    def __init__(self, vol, chunks=3, need=25.0, cpu_per_chunk=2, crash_at=(), bad=(),
                 undeletable=(), hours=(20.0,)):
        self.vol, self.chunks, self.need = vol, chunks, need
        self.cpu, self.crash_at, self.bad, self.undeletable = cpu_per_chunk, set(crash_at), set(bad), set(undeletable)
        self.calls, self.gates, self.t, self.hours = [], 0, 0.0, hours
        self.done = 0

    def invoke(self, resume):
        k = len(self.calls)
        self.calls.append(resume)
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
        if end:
            self.vol.files.add("transition")
            out.append((10 * k + self.cpu, "final", "transition"))
        return s1.ChunkOutput(out, end)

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
                                 lambda: self.t)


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

        def invoke(resume):
            out = real(resume)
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
        f.vol.others += 70.0               # the partial file and others now hold the space
        with self.assertRaises(chain.StopRun):
            r.write()                      # the driver's retry: gated, nothing invoked
        self.assertEqual(len(f.calls), 2)
        f.vol.others -= 70.0
        self.assertEqual(r.write(), "transition")
        self.assertEqual(f.calls[2], "DD0_1")

    def test_unverified_newest_is_not_resumed_from(self):
        f = Fake(Volume(100.0), bad={"DD1_1"})
        r = f.runner()
        r.write()
        self.assertEqual(f.calls[2], "DD1_0")
        f2 = Fake(Volume(100.0), bad={"DD0_0", "DD0_1"})
        with self.assertRaises(chain.Failure):
            f2.runner().write()

    def test_late_checkpoint_pauses(self):
        f = Fake(Volume(100.0), hours=(20.0, 25.0))
        r = f.runner()
        with self.assertRaises(chain.StopRun) as e:
            r.write()
        self.assertIn("over the 24 h limit", str(e.exception))
        self.assertEqual(len(f.calls), 2)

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

            def invoke(resume):
                return s1.ChunkOutput([(0, "final", "t0")], True)

            def gate():
                seen["gates"] += 1
                holder["d"].segment1_gate()

            runner = s1.Segment1Runner(invoke, lambda n: True, lambda n: True, gate,
                                       lambda why: holder["d"].pause_for_peter(why), lambda: 0.0)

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


if __name__ == "__main__":
    unittest.main()
