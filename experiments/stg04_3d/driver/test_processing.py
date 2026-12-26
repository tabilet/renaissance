"""The analysis step after each segment-2 save inside the one runner (Dots' design answer of
Dec 25, option A), with chain.Driver's stand-in rules as the oracle: order (every save through
j - 2 processed before chunk j), the drain, the one check retry with the first pair kept as
evidence, a second miss as a run failure, durable commits re-authenticated after a restart,
damaged or unbound records replayed from the dump, and crash cuts inside processing. Synthetic
Enzo dumps and synthetic passes, labelled as such."""
import json
import os

from experiments.stg04_3d.driver import chain, enzo_chunk as ec, processing as pr, segment2 as s2
from experiments.stg04_3d.driver.test_segment2 import Base, FakeEnzo, IDENT, SCHED


class Pass:
    """A synthetic pass: one record per save from the dump's parameters, its history bound in
    through the previous record. disagree / fail: call numbers that return an altered record or
    raise. crash_on: a call number at which the process dies (after the reducer's commit)."""

    def __init__(self, disagree=(), fail=(), drop=()):
        self.calls, self.disagree, self.fail, self.drop = 0, set(disagree), set(fail), set(drop)

    def __call__(self, snap, prev):
        n = self.calls
        self.calls += 1
        if n in self.fail:
            raise RuntimeError(f"killed on call {n}")
        rec = {"save": {"z": float(snap["CosmologyCurrentRedshift"]), "cycle": int(snap["InitialCycleNumber"]),
                        "prev_cycle": -1 if prev is None else prev["save"]["cycle"]},
               "gas": {"mass": 1.0}}
        if n in self.disagree:
            rec["gas"] = {"mass": 1.01}
        if n in self.drop:
            del rec["gas"]
        return rec


class Processing(Base):
    def processor(self, red=None, ref=None, run_digest="r" * 64):
        self.red, self.ref = red or Pass(), ref or Pass()
        return pr.PairProcessor(os.path.join(self.root, "records"), {"reducer": self.red, "reference": self.ref},
                                ec.read_params, run_digest, {"reducer": "c" * 64, "reference": "d" * 64},
                                products=lambda p: {"save", "gas"})

    def proc_runner(self, fake, proc, **kw):
        r = self.runner(fake, **kw)
        r.processor = proc
        return r

    def started_with(self, fake, proc, **kw):
        r = self.proc_runner(fake, proc, **kw)
        r.start({"path": self.src, "digest": self.d0, "cycle": 95, "time": "47.5"})
        return r

    def watched(self, plans):
        """A FakeEnzo that records how many saves were processed at each launch."""
        fake = FakeEnzo(plans)
        seen = []

        def ex(argv, cwd, timeout=None, on_start=None):
            seen.append(len(self.r.processed))
            return fake(argv, cwd, timeout, on_start)
        return ex, seen

    def test_order_and_drain(self):
        ex, seen = self.watched([["sample"], ["sample"], ["sample"]])
        self.r = self.started_with(ex, self.processor())
        for _ in range(3):
            self.r.step()
        self.assertEqual(seen, [0, 1, 2])           # chunk j only after saves through j - 2
        self.assertEqual(len(self.r.processed), 2)
        self.assertFalse(self.r.complete())          # not complete before the drain
        self.r.drain()
        self.assertEqual([x["i"] for x in self.r.processed], [0, 1, 2, 3])
        self.assertTrue(self.r.complete())
        for e, d in zip(self.r.processed, self.r.done):
            self.assertEqual(e["seal"], d["digest"])
        env = json.load(open(os.path.join(self.root, "records", "reducer", "save0002.json")))
        self.assertIn("__dict__", env)                # the store's lossless form
        again = self.proc_runner(FakeEnzo([]), self.processor()).load(self.read())
        self.assertEqual(again.processed, self.r.processed)     # every pair re-authenticated
        self.assertEqual(self.red.calls, 0)                       # and nothing recomputed

    def test_a_disagreement_is_retried_once_from_the_dump(self):
        ex, seen = self.watched([["sample"], ["sample"], ["sample"]])
        self.r = self.started_with(ex, self.processor(red=Pass(disagree={0})))
        for _ in range(3):
            self.r.step()
        self.assertEqual(len(self.r.processed), 2)
        self.assertEqual(self.red.calls, 3)          # save 0 twice, then save 1

    def test_a_second_miss_is_a_run_failure_and_the_next_chunk_waits(self):
        ex, seen = self.watched([["sample"], ["sample"], ["sample"]])
        self.r = self.started_with(ex, self.processor(ref=Pass(fail={0, 1})))
        self.r.step()
        with self.assertRaises(chain.Failure) as e:
            self.r.step()                             # chunk 2 needs save 0 processed
        self.assertIn("save 0", str(e.exception))
        self.assertEqual(seen, [0])                   # chunk 2 never launched
        self.assertEqual(self.r.processed, [])
        ev = os.listdir(os.path.join(self.root, "records", "reducer", "evidence"))
        self.assertEqual(sorted(ev), [])             # the reducer's record never reached the store
        self.assertEqual(len(self.r.done), 2)

    def test_missing_products_fail(self):
        self.r = self.started_with(FakeEnzo([["sample"]]), self.processor(red=Pass(drop={0, 1})))
        self.r.step()
        with self.assertRaises(chain.Failure) as e:
            self.r.drain()
        self.assertIn("lacks", str(e.exception))

    def test_a_crash_inside_processing_resumes_without_a_second_record(self):
        ex, seen = self.watched([["sample"], ["sample"], ["sample"]])
        self.r = self.started_with(ex, self.processor())
        self.r.step()
        self.r.step()
        st = self.r.processor.stores["reference"]

        def die(point):                               # the process dies with the reference
            if point == "after_rename":               # record renamed but not yet hashed
                raise s2.SimulatedCrash(point)
        st._maybe_crash = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        r2 = self.proc_runner(ex, self.processor()).load(self.read())
        self.r = r2
        self.r.step()
        self.r.drain()
        self.assertEqual([x["i"] for x in self.r.processed], [0, 1, 2, 3])
        ev = os.listdir(os.path.join(self.root, "records", "reference", "evidence"))
        self.assertTrue(any(x.startswith("save0001") for x in ev))   # the half commit, kept

    def test_damaged_or_rebound_records_are_replayed_from_the_dump(self):
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor())
        self.r.step()
        self.r.step()
        self.r.drain()
        good = [dict(x) for x in self.r.processed]
        # save 0's reducer record replaced by a self-consistent one (its hash file rewritten)
        d = os.path.join(self.root, "records", "reducer")
        env = pr.PairProcessor.__new__(pr.PairProcessor)
        from experiments.stg04_3d.driver.store import RecordStore, decode
        store = RecordStore(d)
        e0 = store.read("save0000")
        e0["record"]["gas"]["mass"] = 2.0
        os.remove(os.path.join(d, "save0000.json"))
        os.remove(os.path.join(d, "save0000.sha256"))
        store.commit("save0000", e0)
        r2 = self.proc_runner(FakeEnzo([]), self.processor()).load(self.read())
        self.assertEqual(r2.processed, [])            # save 0 fails, and every later pair with it
        ev = os.listdir(os.path.join(d, "evidence"))
        self.assertTrue(any(x.startswith("save0000.unverified") for x in ev))
        self.assertTrue(any(x.startswith("save0002.unverified") for x in ev))
        r2.drain()
        self.assertEqual(r2.processed, good)          # the same records, made again from the dumps
        # a pair checked against another run's identity is refused
        other = self.processor(run_digest="s" * 64)
        self.assertTrue(other.check(good[0], os.path.join(self.root, self.r.done[0]["path"]), None))

    def test_a_journal_with_pairs_needs_a_processor(self):
        self.r = self.started_with(FakeEnzo([["sample"]]), self.processor())
        self.r.step()
        self.r.drain()
        with self.assertRaises(ValueError):
            self.runner(FakeEnzo([])).load(self.read())
