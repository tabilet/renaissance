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
                                products=lambda p, s=None: {"save", "gas"})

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


class Ledger:
    """Like run.Ledger.charge: a key is charged once; a repeated key is refused."""

    def __init__(self):
        self.keys, self.calls = {}, []

    def __call__(self, seconds, key):
        self.calls.append(key)
        if key in self.keys:
            return False
        self.keys[key] = seconds
        return True


def die_at(point, times=1):
    left = [times]

    def hook(p):
        if p == point and left[0] > 0:
            left[0] -= 1
            raise s2.SimulatedCrash(p)
    return hook


class DurableChecks(Processing):
    """Dots, Dec 26 09:57 UTC: durable tries and charges, kept rejections, live seals, byte digests."""

    def test_a_restart_after_the_first_miss_runs_only_the_retry(self):
        led = Ledger()
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor(ref=Pass(fail={0})),
                                   charge=led, hook=die_at("processed"))
        self.r.step()
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()                                   # dies just after the first miss is journaled
        self.r = self.proc_runner(FakeEnzo([["sample"]]), self.processor(ref=Pass(fail={0})), charge=led).load(self.read())
        with self.assertRaises(chain.Failure):
            self.r.step()                                   # the retry misses too: terminal
        self.assertEqual(self.ref.calls, 1)                 # this runner ran only the retry
        self.assertEqual(sorted(k for k in led.keys if k.startswith("process")), ["process-0-1-first", "process-0-2-retry"])
        self.assertEqual(len([k for k in led.calls if k.startswith("process")]), 2)   # each asked once
        self.r = self.proc_runner(FakeEnzo([]), self.processor(), charge=led).load(self.read())
        with self.assertRaises(chain.Failure):
            self.r.step()                                   # a terminal failure stays terminal
        self.assertEqual((self.red.calls, self.ref.calls), (0, 0))
        self.assertEqual(self.read()["checks"]["0"]["terminal"].count("killed"), 2)

    def test_a_death_between_charge_and_journal_adopts_the_committed_pair(self):
        led = Ledger()
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor(), charge=led,
                                   hook=die_at("process-charged"))
        self.r.step()
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        self.r = self.proc_runner(FakeEnzo([["sample"]]), self.processor(), charge=led).load(self.read())
        self.r.step()
        self.assertEqual(self.red.calls, 0)                 # save 0's committed pair adopted, not recomputed
        self.assertEqual([t["state"] for t in self.read()["checks"]["0"]["tries"]], ["passed"])
        self.assertEqual(led.calls.count("process-0-1-first"), 2)          # asked twice,
        self.assertEqual(len([k for k in led.keys if k == "process-0-1-first"]), 1)   # charged once

    def test_a_death_inside_a_pass_is_an_interrupted_try(self):
        class Dies(Pass):
            def __call__(self, snap, prev):
                if self.calls == 0:
                    self.calls += 1
                    raise s2.SimulatedCrash("inside the reducer")
                return super().__call__(snap, prev)
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor(red=Dies()))
        self.r.step()
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        self.r = self.proc_runner(FakeEnzo([["sample"]]), self.processor()).load(self.read())
        self.r.step()
        self.assertEqual([t["state"] for t in self.read()["checks"]["0"]["tries"]], ["interrupted", "passed"])

    def test_a_rejected_pair_is_kept(self):
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor(red=Pass(disagree={0, 1})))
        self.r.step()
        with self.assertRaises(chain.Failure):
            self.r.step()
        att = os.path.join(self.root, "records", "attempts")
        for a in ("process-0-1-first", "process-0-2-retry"):
            self.assertEqual(sorted(os.listdir(os.path.join(att, a))), ["comparison.json", "reducer.json", "reference.json"])
            v = json.load(open(os.path.join(att, a, "comparison.json")))
            self.assertIn("disagree", json.dumps(v))
        red = json.load(open(os.path.join(att, "process-0-1-first", "reducer.json")))
        self.assertIn("1.01", json.dumps(red))              # the rejected record itself

    def test_repeated_cuts_for_one_name_keep_every_copy(self):
        from experiments.stg04_3d.driver.store import RecordStore
        st = RecordStore(os.path.join(self.root, "cuts"))
        for n in range(3):
            with open(os.path.join(st.root, "save0001.tmp"), "w") as f:
                f.write(f"cut {n}")
            st.recover()
        texts = sorted(open(os.path.join(st.root, "evidence", f)).read() for f in os.listdir(os.path.join(st.root, "evidence")))
        self.assertEqual(texts, ["cut 0", "cut 1", "cut 2"])

    def test_a_changed_dump_is_not_read_and_stops_the_run(self):
        for change in ("edit", "extra file"):
            with self.subTest(change):
                self.tearDown()
                self.setUp()
                ex, seen = self.watched([["sample"], ["sample"]])
                self.r = self.started_with(ex, self.processor())
                self.r.step()
                p = os.path.join(self.root, self.r.done[0]["path"])
                if change == "edit":
                    os.chmod(p, 0o644)
                    with open(p, "a") as f:
                        f.write("# changed\n")
                else:
                    open(os.path.join(os.path.dirname(p), os.path.basename(p) + ".extra"), "w").close()
                with self.assertRaises(chain.Failure) as e:
                    self.r.step()
                self.assertIn("seal", str(e.exception))
                self.assertEqual(seen, [0])                    # chunk 2 never launched
                self.assertEqual((self.red.calls, self.ref.calls), (0, 0))
                self.assertFalse(os.listdir(os.path.join(self.root, "records", "reducer", "evidence")))
                self.assertFalse(os.path.exists(os.path.join(self.root, "records", "reducer", "save0000.json")))

    def test_a_reformatted_record_is_not_the_journaled_one(self):
        import hashlib
        self.r = self.started_with(FakeEnzo([["sample"]]), self.processor())
        self.r.step()
        self.r.drain()
        d = os.path.join(self.root, "records", "reducer")
        raw = json.load(open(os.path.join(d, "save0000.json")))
        text = json.dumps(raw, indent=2)                    # the same content, other bytes
        with open(os.path.join(d, "save0000.json"), "w") as f:
            f.write(text)
        with open(os.path.join(d, "save0000.sha256"), "w") as f:
            f.write(hashlib.sha256(text.encode()).hexdigest())
        r2 = self.proc_runner(FakeEnzo([]), self.processor()).load(self.read())
        self.assertEqual(r2.processed, [])                  # set aside and replayed

    def test_a_source_change_is_charged_under_its_key_also_after_a_restart(self):
        led = Ledger()
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor(), charge=led,
                                   hook=die_at("process-charged"))
        self.r.step()
        p = os.path.join(self.root, self.r.done[0]["path"])
        os.chmod(p, 0o644)
        with open(p, "a") as f:
            f.write("# changed\n")
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()                                   # dies after the charge, before the terminal
        self.assertIn("process-0-1-first", led.keys)
        self.assertGreater(led.keys["process-0-1-first"], 0.0)
        with self.assertRaises(ValueError) as e:            # a restart refuses the changed save outright
            self.proc_runner(FakeEnzo([]), self.processor(), charge=led).load(self.read())
        self.assertIn("changed since it was sealed", str(e.exception))
        self.assertEqual(led.calls.count("process-0-1-first"), 2)      # asked again by the refused load,
        self.assertEqual([k for k in led.keys if k.startswith("process")], ["process-0-1-first"])  # charged once
        # without the cut: the terminal outcome is journaled after its charge
        self.tearDown()
        self.setUp()
        led = Ledger()
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor(), charge=led)
        self.r.step()
        p = os.path.join(self.root, self.r.done[0]["path"])
        os.chmod(p, 0o644)
        with open(p, "a") as f:
            f.write("# changed\n")
        with self.assertRaises(chain.Failure):
            self.r.step()
        self.assertGreater(led.keys["process-0-1-first"], 0.0)
        t = self.read()["checks"]["0"]
        self.assertEqual([x["state"] for x in t["tries"]], ["source changed"])
        self.assertTrue(t["terminal"])

    def test_a_predecessor_changed_while_running_is_replayed(self):
        import hashlib
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"], ["sample"]]), self.processor())
        self.r.step()
        self.r.step()                                       # save 0 processed
        d = os.path.join(self.root, "records", "reducer")
        text = json.dumps(json.load(open(os.path.join(d, "save0000.json"))), indent=1)
        with open(os.path.join(d, "save0000.json"), "w") as f:
            f.write(text)
        with open(os.path.join(d, "save0000.sha256"), "w") as f:
            f.write(hashlib.sha256(text.encode()).hexdigest())
        calls = self.red.calls
        self.r.step()                                       # needs save 1, whose predecessor changed
        self.assertEqual([x["i"] for x in self.r.processed], [0, 1])
        self.assertEqual(self.red.calls - calls, 2)         # save 0 made again, then save 1
        self.assertTrue(any(f.startswith("save0000.unverified") for f in os.listdir(os.path.join(d, "evidence"))))
        self.assertEqual(self.r.processor.check(self.r.processed[0], os.path.join(self.root, self.r.done[0]["path"]), None), [])

    def test_an_interrupted_replay_keeps_its_temporary_and_the_next_try_is_its_own(self):
        import hashlib
        self.r = self.started_with(FakeEnzo([["sample"]]), self.processor())
        self.r.step()
        self.r.drain()
        d = os.path.join(self.root, "records", "reducer")
        os.chmod(os.path.join(d, "save0000.json"), 0o644)
        with open(os.path.join(d, "save0000.json"), "a") as f:
            f.write(" ")                                    # a damaged, previously good record
        proc = self.processor()

        def cut(what):
            if what == "reference":
                raise s2.SimulatedCrash("while writing the reference candidate")
        proc._cut = cut
        r2 = self.proc_runner(FakeEnzo([]), proc).load(self.read())
        with self.assertRaises(s2.SimulatedCrash):
            r2.drain()
        r3 = self.proc_runner(FakeEnzo([]), self.processor()).load(self.read())
        r3.drain()
        self.assertEqual([x["i"] for x in r3.processed], [0, 1])
        att = os.path.join(self.root, "records", "attempts")
        self.assertEqual(sorted(os.listdir(att)), ["process-0-1-first", "process-0-2-retry", "process-0-3-retry",
                                                   "process-1-1-first", "process-1-2-retry"])
        self.assertEqual(sorted(os.listdir(os.path.join(att, "process-0-2-retry"))),
                         ["reducer.json", "reference.json.tmp"])               # the cut try, kept as it was
        cmp3 = json.load(open(os.path.join(att, "process-0-3-retry", "comparison.json")))
        self.assertIn("process-0-3-retry", json.dumps(cmp3))
        tries = self.read()["checks"]["0"]["tries"]
        self.assertEqual([(t["key"], t["state"]) for t in tries],
                         [("process-0-1-first", "passed"), ("process-0-2-retry", "interrupted"),
                          ("process-0-3-retry", "passed")])

    def test_a_short_write_is_completed_and_the_digest_is_of_the_retained_bytes(self):
        import hashlib
        from unittest import mock
        real = os.write
        with mock.patch.object(pr, "_write", lambda fd, b: real(fd, bytes(b[:7]))):
            self.r = self.started_with(FakeEnzo([["sample"]]), self.processor())
            self.r.step()
            self.r.drain()
        att = os.path.join(self.root, "records", "attempts", "process-0-1-first")
        cmp = json.load(open(os.path.join(att, "comparison.json")))
        for k, v in cmp["__dict__"]["candidates"]["__dict__"].items():
            v = v["__dict__"]
            with open(os.path.join(self.root, "records", v["path"]), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), v["sha256"])
            self.assertEqual(v["retained"], "complete")

    def test_a_failed_publication_is_reported_as_such_and_never_counts(self):
        import hashlib
        from unittest import mock
        real = os.link

        def link(a, b):
            if b.endswith("reference.json"):
                raise OSError("no space left")
            return real(a, b)
        with mock.patch.object(pr, "_link", link):
            self.r = self.started_with(FakeEnzo([["sample"]]), self.processor())
            self.r.step()
            with self.assertRaises(chain.Failure):
                self.r.drain()                              # both tries fail to keep their evidence
        self.assertEqual(self.r.processed, [])
        att = os.path.join(self.root, "records", "attempts", "process-0-1-first")
        self.assertEqual(sorted(os.listdir(att)), ["comparison.json", "reducer.json", "reference.json.tmp"])
        cand = json.load(open(os.path.join(att, "comparison.json")))["__dict__"]["candidates"]["__dict__"]
        ref, red = cand["reference"]["__dict__"], cand["reducer"]["__dict__"]
        self.assertEqual((ref["path"], ref["retained"]), (None, "not published"))
        with open(os.path.join(self.root, "records", red["path"]), "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), red["sha256"])
        self.assertEqual([t["state"] for t in self.read()["checks"]["0"]["tries"]], ["failed", "failed"])

    def test_a_cut_before_the_charge_then_a_changed_seal_still_charges_once(self):
        led = Ledger()
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor(), charge=led,
                                   hook=die_at("process-started"))
        self.r.step()
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()                                   # dies with the try journaled as started
        p = os.path.join(self.root, self.r.done[0]["path"])
        os.chmod(p, 0o644)
        with open(p, "a") as f:
            f.write("# changed\n")
        for _ in range(2):
            with self.assertRaises(ValueError):
                self.proc_runner(FakeEnzo([]), self.processor(), charge=led).load(self.read())
        self.assertEqual(led.calls.count("process-0-1-first"), 2)
        self.assertEqual(list(k for k in led.keys if k.startswith("process")), ["process-0-1-first"])
        self.assertGreater(led.keys["process-0-1-first"], 0.0)
        self.assertEqual((self.red.calls, self.ref.calls), (0, 0))


class Retention(Processing):
    """Condition 3 in the one runner: a processed transient is released under the deletion gate
    with an intent, an authenticated deletion and a receipt with a fresh free-space observation;
    retained saves never; a lost pair after release is terminal."""

    def setUp(self):
        super().setUp()
        self.freed = [0]

    def free(self):
        return 10 ** 11 + self.freed[0]

    def delete(self, p, files):
        d = os.path.dirname(p)
        self.freed[0] += sum(os.lstat(os.path.join(d, f)).st_blocks * 512 for f in files
                             if os.path.lexists(os.path.join(d, f)))           # what the volume gets back
        return s2.delete_sealed(p, files)

    def run_with(self, plans=(["sample"], ["sample"], ["sample"]), allow=lambda i, kind: (kind == "transient", kind),
                 free=None, **kw):
        r = self.started_with(FakeEnzo(list(plans)), self.processor(), delete=self.delete, **kw)
        r.retention, r.free_bytes = allow, free or self.free
        return r

    def again(self, **kw):
        r = self.proc_runner(FakeEnzo([["sample"], ["sample"]]), self.processor(), delete=self.delete, **kw)
        r.retention, r.free_bytes = (lambda i, kind: (kind == "transient", kind)), self.free
        return r.load(self.read())

    def test_processed_transients_are_released_with_a_receipt_and_retained_saves_never(self):
        r = self.run_with()
        for _ in range(3):
            r.step()
        self.assertEqual(r.done[1]["released"]["state"], "deleted")
        self.assertTrue(r.done[1]["released"]["confirmed"])
        self.assertFalse(os.path.exists(os.path.join(self.root, r.done[1]["path"])))
        self.assertNotIn("released", r.done[2])            # not yet processed
        r.drain()
        self.assertEqual(r.done[2]["released"]["state"], "deleted")
        for k in (0, 3):                                  # the transition and the kept save stay
            self.assertNotIn("released", r.done[k])
            self.assertTrue(os.path.exists(os.path.join(self.root, r.done[k]["path"])))
        self.assertTrue(r.complete())
        back = self.again()                               # released saves reload from their seals
        self.assertEqual([x["i"] for x in back.processed], [0, 1, 2, 3])
        self.assertEqual(self.red.calls, 0)

    def test_a_lost_pair_after_release_is_terminal(self):
        r = self.run_with()
        for _ in range(3):
            r.step()
        os.remove(os.path.join(self.root, "records", "reducer", "save0001.json"))
        with self.assertRaises(ValueError) as e:
            self.again()
        self.assertIn("lost after its dump was deleted", str(e.exception))

    def test_the_gate_can_hold_everything(self):
        r = self.run_with(allow=lambda i, kind: (False, "deletion gate holds"))
        for _ in range(3):
            r.step()
        r.drain()
        self.assertTrue(all("released" not in x for x in r.done))
        self.assertTrue(all(os.path.exists(os.path.join(self.root, x["path"])) for x in r.done))

    def test_an_unconfirmed_deletion_stops_the_run(self):
        r = self.run_with(free=lambda: 10 ** 11)          # free space never rises
        r.step()
        r.step()
        with self.assertRaises(chain.StopRun) as e:
            r.step()
        self.assertIn("not confirmed", str(e.exception))
        self.assertFalse(self.read()["done"][1]["released"]["confirmed"])

    def test_a_death_between_intent_and_deletion_is_finished_from_the_volume(self):
        r = self.run_with(hook=die_at("release-save"))
        r.step()
        r.step()
        with self.assertRaises(s2.SimulatedCrash):
            r.step()                                      # the intent is journaled, nothing deleted
        self.assertTrue(self.read()["releasing"])
        back = self.again()
        back.step()                                       # reconciled as kept, then released again
        self.assertEqual(back.done[1]["released"]["state"], "deleted")
        states = [x["state"] for x in back.released if x.get("save") == 1]
        self.assertEqual(states, ["kept", "deleted"])

    def test_a_pair_that_no_longer_holds_is_not_released(self):
        r = self.run_with()
        r.step()
        r.step()
        orig, broken = r.processor.check, []
        r.retention = lambda i, kind: (broken.append(i) is None, "transient")     # the gate allows, and

        def once(e, p, prev):                             # the pair fails its re-check once
            if e["i"] in broken:
                broken.remove(e["i"])
                return ["changed"]
            return orig(e, p, prev)
        r.processor.check = once
        r.step()                                          # remade, then released before the next chunk
        self.assertEqual(len(r.processed), 2)
        ev = os.listdir(os.path.join(self.root, "records", "reducer", "evidence"))
        self.assertTrue([f for f in ev if f.startswith("save0001.unverified")])
        self.assertTrue(r.done[1]["released"]["confirmed"])

    def test_a_prefix_that_will_not_hold_stops_before_the_next_chunk(self):
        ex, seen = self.watched([["sample"], ["sample"], ["sample"]])
        r = self.started_with(ex, self.processor(), delete=self.delete)
        self.r = r
        r.retention, r.free_bytes = (lambda i, kind: (kind == "transient", kind)), self.free
        r.step()
        r.step()
        r._prefix_problems = lambda k: 1                  # save 1's pair never holds
        with self.assertRaises(chain.StopRun):
            r.step()
        self.assertEqual(len(seen), 2)                    # chunk 3 never launched
        self.assertNotIn("released", r.done[1])

    def test_an_eligible_save_owed_a_release_blocks_completion(self):
        r = self.run_with(allow=lambda i, kind: (False, "held"))
        for _ in range(3):
            r.step()
        r.drain()
        self.assertTrue(r.complete())                     # held by the gate: nothing owed
        r.retention = lambda i, kind: (kind == "transient", kind)
        self.assertFalse(r.complete())                    # now allowed and not released: owed
        r.drain()                                         # the drain releases what is owed
        self.assertTrue(r.complete())
        self.assertEqual([x["save"] for x in r.released], [1, 2])

    def test_an_unmatched_pending_intent_is_a_lasting_stop(self):
        r = self.run_with()
        r.step()
        st = self.read()
        st["releasing"] = {"save": -1, "path": st["done"][0]["path"], "digest": st["done"][0]["digest"],
                           "files": [], "alloc_bytes": 1, "before_bytes": 1}
        self.write(st)
        for _ in range(2):
            back = self.again()
            with self.assertRaises(chain.StopRun):
                back.step()
            self.assertFalse(back.complete())
        self.assertTrue(os.path.exists(os.path.join(self.root, st["done"][0]["path"])))

    def test_a_confirmed_receipt_without_its_proof_stops_the_run(self):
        for why, edit in (("bare flags", lambda rec: {"state": "deleted", "confirmed": True}),
                          ("too little space", lambda rec: dict(rec, after_bytes=rec["before_bytes"] + 1)),
                          ("names left", lambda rec: dict(rec, left=["x"]))):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                r = self.run_with()
                for _ in range(3):
                    r.step()
                st = self.read()
                st["done"][1]["released"] = edit(st["done"][1]["released"])
                self.write(st)
                back = self.again()
                with self.assertRaises(chain.StopRun) as e:
                    back.drain()
                self.assertIn("condition 3", str(e.exception))
                self.assertFalse(back.complete())

    # Dots, Dec 26 11:16 UTC: cuts inside the deletion, a lasting stop, released records, allocation
    def cut_delete(self, how):
        def delete(p, files):
            d = os.path.dirname(p)
            if how == "one":
                self.freed[0] += os.lstat(os.path.join(d, files[0])).st_blocks * 512
                os.chmod(d, 0o755)
                os.unlink(os.path.join(d, files[0]))
            else:
                self.delete(p, files)
            raise s2.SimulatedCrash(f"after {how} unlink")
        return delete

    def test_a_cut_after_one_unlink_is_partial_and_stays_stopped(self):
        r = self.run_with()
        r.step()
        r.step()
        r.delete = self.cut_delete("one")
        with self.assertRaises(s2.SimulatedCrash):
            r.step()
        self.assertTrue(self.read()["releasing"])
        back = self.again()                               # the live seal no longer holds: not asked
        with self.assertRaises(chain.StopRun) as e:
            back.step()
        self.assertIn("partial", str(e.exception))
        left = self.read()["done"][1]["released"]["left"]
        self.assertTrue(left)                             # the rest kept as it was
        for f in left:
            self.assertTrue(os.path.exists(os.path.join(self.root, os.path.dirname(self.read()["done"][1]["path"]), f)))
        for _ in range(2):                                # every later invocation stays stopped
            again = self.again()
            with self.assertRaises(chain.StopRun):
                again.step()
            with self.assertRaises(chain.StopRun):
                again.drain()
            self.assertFalse(again.complete())

    def test_a_cut_after_every_unlink_is_finished_as_deleted(self):
        r = self.run_with()
        r.step()
        r.step()
        r.delete = self.cut_delete("all")
        with self.assertRaises(s2.SimulatedCrash):
            r.step()
        back = self.again()
        back.step()
        rec = back.done[1]["released"]
        self.assertEqual((rec["state"], rec["confirmed"]), ("deleted", True))
        self.assertIsNone(rec["attempted"])               # reconciled from the volume

    def test_no_space_rise_and_a_failing_delete_stay_stopped(self):
        for why, kw in (("no rise", {"free": lambda: 10 ** 11}), ("delete fails", {})):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                r = self.run_with(**kw)
                if why == "delete fails":
                    r.delete = lambda p, files: False     # every name left in place
                r.step()
                r.step()
                with self.assertRaises(chain.StopRun):
                    r.step()
                back = self.again()
                if why == "no rise":
                    back.free_bytes = lambda: 10 ** 11
                with self.assertRaises(chain.StopRun) as e:
                    back.step()
                self.assertIn("condition 3", str(e.exception))
                self.assertFalse(back.complete())

    def test_a_record_damaged_after_its_release_fails_without_replay(self):
        r = self.run_with()
        for _ in range(3):
            r.step()                                      # save 1 released
        os.remove(os.path.join(self.root, "records", "reducer", "save0001.json"))
        with self.assertRaises(chain.Failure) as e:
            r.drain()                                     # save 2 needs save 1's record
        self.assertIn("lost after its dump was deleted", str(e.exception))
        ev = os.listdir(os.path.join(self.root, "records", "reducer", "evidence"))
        self.assertFalse([f for f in ev if "unverified" in f])     # nothing set aside, nothing replayed

    def test_logical_size_is_not_allocation(self):
        def logical(p, files):
            d = os.path.dirname(p)
            self.freed[0] += sum(os.lstat(os.path.join(d, f)).st_size for f in files)   # less than allocated
            return s2.delete_sealed(p, files)
        r = self.run_with()
        r.delete = logical
        r.step()
        r.step()
        with self.assertRaises(chain.StopRun):
            r.step()
        rec = self.read()["done"][1]["released"]
        self.assertFalse(rec["confirmed"])
        self.assertGreater(rec["alloc_bytes"], self.read()["released"][-1]["after_bytes"] - rec["before_bytes"])

    def test_retained_kinds_are_never_released_whatever_the_gate_says(self):
        r = self.run_with(allow=lambda i, kind: (True, "everything"))
        for _ in range(3):
            r.step()
        r.drain()
        for k in (0, 3):
            self.assertNotIn("released", r.done[k])
            self.assertTrue(os.path.exists(os.path.join(self.root, r.done[k]["path"])))
        self.assertEqual([x["save"] for x in r.released], [1, 2])

    def test_a_cut_after_the_measurement_before_the_receipt_uses_the_same_baseline(self):
        r = self.run_with(hook=die_at("release-measured"))
        r.step()
        r.step()
        with self.assertRaises(s2.SimulatedCrash):
            r.step()
        before = self.read()["releasing"]["before_bytes"]
        back = self.again()
        back.step()
        rec = back.done[1]["released"]
        self.assertEqual((rec["state"], rec["confirmed"], rec["before_bytes"]), ("deleted", True, before))


class AdoptionEvidence(Processing):
    """Dots, Dec 26 12:33 UTC, item 4: a committed pair is adopted only on the journaled try's own
    comparison, authenticated against both stored records' bytes."""

    def committed(self):
        os.makedirs(self.root, exist_ok=True)
        path = os.path.join(self.root, self.src)
        proc = self.processor()
        entry = proc.run(0, path, "s" * 64, None, attempt="process-0-1-first", authenticate=lambda: [])
        return proc, path, entry

    def test_the_journaled_try_is_adopted(self):
        proc, path, entry = self.committed()
        self.assertEqual(proc.adopt(0, path, "s" * 64, None, "process-0-1-first"), entry)

    def test_an_older_try_s_comparison_never_stands_for_a_later_try(self):
        proc, path, entry = self.committed()
        # a later try that committed the same records but lost its comparison before the journal
        self.assertIsNone(proc.adopt(0, path, "s" * 64, None, "process-0-2-retry"))
        # one whose comparison is another try's, copied in
        d = os.path.join(proc.attempts, "process-0-10-retry")
        os.makedirs(d)
        for f in ("comparison.json", "reducer.json", "reference.json"):
            with open(os.path.join(proc.attempts, "process-0-1-first", f), "rb") as a, open(os.path.join(d, f), "wb") as b:
                b.write(a.read())
        self.assertIsNone(proc.adopt(0, path, "s" * 64, None, "process-0-10-retry"))
        self.assertEqual(proc.adopt(0, path, "s" * 64, None, "process-0-1-first"), entry)   # still the first's

    def test_a_damaged_or_disagreeing_comparison_is_not_evidence(self):
        from experiments.stg04_3d.driver.store import _canon, decode
        proc, path, _ = self.committed()
        f = os.path.join(proc.attempts, "process-0-1-first", "comparison.json")
        good = open(f, "rb").read()
        cmp = decode(json.loads(good))
        for why, edit in (("disagreed", lambda c: dict(c, agree_before_commit=False)),
                          ("another candidate", lambda c: dict(c, candidates=dict(c["candidates"], reducer=dict(
                              c["candidates"]["reducer"], sha256="0" * 64)))),
                          ("not published", lambda c: dict(c, candidates=dict(c["candidates"], reference=dict(
                              c["candidates"]["reference"], retained="not published")))),
                          ("another save", lambda c: dict(c, save=1))):
            with self.subTest(why):
                os.chmod(f, 0o644)
                with open(f, "w") as h:
                    h.write(_canon(edit(cmp)))
                self.assertIsNone(proc.adopt(0, path, "s" * 64, None, "process-0-1-first"))
        os.chmod(f, 0o644)
        with open(f, "wb") as h:
            h.write(good + b" ")                              # not canonical
        self.assertIsNone(proc.adopt(0, path, "s" * 64, None, "process-0-1-first"))
        with open(f, "wb") as h:
            h.write(good)
        cand = os.path.join(proc.attempts, "process-0-1-first", "reducer.json")
        os.chmod(cand, 0o644)
        with open(cand, "ab") as h:
            h.write(b" ")                                     # the kept candidate's bytes changed
        self.assertIsNone(proc.adopt(0, path, "s" * 64, None, "process-0-1-first"))


class Publication(Processing):
    """Dots, Dec 26 16:12 UTC, item (d): the worker's part writes only attempt-scoped candidates,
    the diagnostic comparison and a completion manifest; only the parent's part authenticates,
    compares again, commits both stores and publishes."""
    for _n in [n for n in dir(Processing) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def setUp(self):
        super().setUp()
        self.path = os.path.join(self.root, self.src)
        self.proc = self.processor()

    def tree(self):
        out = set()
        for dp, _, fn in os.walk(os.path.join(self.root, "records")):
            out |= {os.path.relpath(os.path.join(dp, f), self.root) for f in fn}
        return out

    def made(self, key="process-0-1-first"):
        return self.proc.make(0, self.path, "s" * 64, None, attempt=key, authenticate=lambda: [])

    def test_the_worker_part_writes_only_its_own_try(self):
        before = self.tree()
        m = self.made()
        new = self.tree() - before
        self.assertEqual(sorted(new), sorted(f"records/attempts/process-0-1-first/{x}.json"
                                             for x in ("reducer", "reference", "comparison", "manifest")))
        self.assertFalse(self.proc.stores["reducer"].exists("save0000"))
        self.assertTrue(m["complete"])
        entry = self.proc.publish(0, self.path, "s" * 64, None, "process-0-1-first", authenticate=lambda: [])
        self.assertEqual(self.proc.check(entry, self.path, None), [])

    def test_publication_refuses_what_is_not_the_try_s_own(self):
        import shutil
        from experiments.stg04_3d.driver.store import _canon, decode
        self.made()
        att = os.path.join(self.proc.attempts, "process-0-1-first")
        pub = lambda key="process-0-1-first", seal="s" * 64, auth=lambda: []: self.proc.publish(  # noqa: E731
            0, self.path, seal, None, key, authenticate=auth)
        with self.assertRaises(pr.PairFailed):
            pub(key="process-0-2-retry")                   # no manifest of its own
        shutil.copytree(att, os.path.join(self.proc.attempts, "process-0-9-retry"))
        with self.assertRaises(pr.PairFailed):
            pub(key="process-0-9-retry")                   # a copied manifest names another try
        with self.assertRaises(pr.PairFailed):
            pub(seal="t" * 64)                             # another seal
        with self.assertRaises(pr.SourceChanged):
            pub(auth=lambda: ["the dump changed"])         # the parent authenticates again
        m = decode(json.load(open(os.path.join(att, "manifest.json"))))
        cand = os.path.join(att, "reducer.json")
        env = decode(json.load(open(cand)))
        env["record"]["gas"]["mass"] = 2.0                 # a disagreeing candidate, re-hashed
        data = _canon(env).encode()
        for f in (cand, os.path.join(att, "manifest.json")):
            os.chmod(f, 0o644)
        with open(cand, "wb") as h:
            h.write(data)
        import hashlib
        m["candidates"]["reducer"]["sha256"] = hashlib.sha256(data).hexdigest()
        with open(os.path.join(att, "manifest.json"), "w") as h:
            h.write(_canon(m))
        with self.assertRaises(pr.PairFailed) as e:
            pub()                                          # the parent compares again itself
        self.assertIn("disagree", str(e.exception))
        self.assertFalse(self.proc.stores["reducer"].exists("save0000"))

    def test_a_finished_worker_whose_parent_died_is_published_only_by_the_parent(self):
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor())
        self.r.step()
        real = self.r.processor.publish

        def die(*a, **k):
            raise s2.SimulatedCrash("the parent died after the worker finished")
        self.r.processor.publish = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        self.r.processor.publish = real
        st = self.read()["checks"]["0"]["tries"]
        self.assertEqual([t["state"] for t in st], ["started"])
        again = self.proc_runner(FakeEnzo([["sample"]]), self.processor()).load(self.read())
        again.step()
        self.assertEqual(again.checks["0"]["tries"][0]["state"], "passed")
        self.assertEqual(self.red.calls, 0)                # the new process made nothing again

    def test_a_stale_manifest_of_another_try_is_never_adopted(self):
        import shutil
        self.made("process-0-7-first")                     # a late worker of some other try
        shutil.copytree(os.path.join(self.proc.attempts, "process-0-7-first"),
                        os.path.join(self.proc.attempts, "process-0-1-first"))
        self.assertIsNone(self.proc.adopt(0, self.path, "s" * 64, None, "process-0-1-first",
                                          authenticate=lambda: []))
        self.assertFalse(self.proc.stores["reducer"].exists("save0000"))


class PublicationChecks(Publication):
    """Dots, Dec 26 16:49 UTC: the parent makes the inventory from the dump itself, a malformed
    worker artifact is a clean refusal through the runner's accounted path, and a changed source
    or predecessor keeps its own meaning on the adoption path."""
    for _n in [n for n in dir(Publication) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def forge(self, edit_record, edit_inventory):
        """Change both candidates and the manifest consistently, with every hash made afresh."""
        import hashlib
        from experiments.stg04_3d.driver.store import _canon, decode, encode
        att = os.path.join(self.proc.attempts, "process-0-1-first")
        mf = os.path.join(att, "manifest.json")
        m = decode(json.load(open(mf)))
        inv = edit_inventory(decode(m["products"]))
        enc = encode(inv)
        m["products"] = enc
        psha = hashlib.sha256(json.dumps(enc, sort_keys=True).encode()).hexdigest()
        for k in pr.PASSES:
            f = os.path.join(att, k + ".json")
            env = decode(json.load(open(f)))
            edit_record(env["record"])
            env["identity"]["products_sha256"] = psha
            data = _canon(env).encode()
            os.chmod(f, 0o644)
            with open(f, "wb") as h:
                h.write(data)
            m["candidates"][k]["sha256"] = hashlib.sha256(data).hexdigest()
        os.chmod(mf, 0o644)
        with open(mf, "w") as h:
            h.write(_canon(m))

    def test_a_common_omission_with_fresh_hashes_is_refused(self):
        self.made()
        self.forge(lambda rec: rec.pop("gas"), lambda inv: dict(inv, keys=[k for k in inv["keys"] if k != "gas"]))
        with self.assertRaises(pr.PairFailed) as e:
            self.proc.publish(0, self.path, "s" * 64, None, "process-0-1-first", authenticate=lambda: [])
        self.assertIn("another inventory", str(e.exception))
        self.assertFalse(self.proc.stores["reducer"].exists("save0000"))

    def test_a_changed_source_or_predecessor_keeps_its_meaning_on_adoption(self):
        self.made()
        with self.assertRaises(pr.SourceChanged):
            self.proc.adopt(0, self.path, "s" * 64, None, "process-0-1-first",
                            authenticate=lambda: ["changed after the reload"])
        entry = self.proc.publish(0, self.path, "s" * 64, None, "process-0-1-first", authenticate=lambda: [])
        p1 = os.path.join(self.root, self.src)
        self.proc.make(1, p1, "u" * 64, entry, attempt="process-1-1-first", authenticate=lambda: [])
        other = dict(entry, reducer="0" * 64)               # the prefix moved before publication
        with self.assertRaises(pr.PredecessorChanged):
            self.proc.adopt(1, p1, "u" * 64, other, "process-1-1-first", authenticate=lambda: [])

    def worker_done_parent_dead(self, led):
        self.r = self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor(), charge=led)
        self.r.step()
        real = self.r.processor.publish

        def die(*a, **k):
            raise s2.SimulatedCrash("the parent died after the worker finished")
        self.r.processor.publish = die
        with self.assertRaises(s2.SimulatedCrash):
            self.r.step()
        self.r.processor.publish = real
        return os.path.join(self.root, "records", "attempts", "process-0-1-first")

    def test_a_malformed_finished_try_is_an_accounted_interruption_through_the_runner(self):
        from experiments.stg04_3d.driver.store import _canon, decode
        cases = {
            "candidate entry not a mapping": lambda m, att: m["candidates"].__setitem__("reducer", 1),
            "no inventory": lambda m, att: m.pop("products"),
            "candidate envelope not a record": None,
        }
        for why, edit in cases.items():
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                led = Ledger()
                att = self.worker_done_parent_dead(led)
                if edit is None:
                    f = os.path.join(att, "reducer.json")
                    os.chmod(f, 0o644)
                    with open(f, "w") as h:
                        h.write(_canon({"identity": 1, "record": [1]}))
                else:
                    mf = os.path.join(att, "manifest.json")
                    m = decode(json.load(open(mf)))
                    edit(m, att)
                    os.chmod(mf, 0o644)
                    with open(mf, "w") as h:
                        h.write(_canon(m))
                again = self.proc_runner(FakeEnzo([["sample"]]), self.processor(), charge=led).load(self.read())
                again.step()
                tries = again.checks["0"]["tries"]
                self.assertEqual([t["state"] for t in tries], ["interrupted", "passed"])
                self.assertIn("process-0-1-first", led.keys)               # the old try charged
                self.assertEqual(led.calls.count("process-0-1-first"), 1)
                env = again.processor.stores["reducer"].read("save0000")
                self.assertEqual(env["identity"]["save"], 0)               # published by the new try
                cand = decode(json.load(open(os.path.join(os.path.dirname(att), tries[1]["key"], "reducer.json"))))
                self.assertEqual(env, cand)

    def test_a_source_changed_after_a_reload_before_publication_is_terminal(self):
        led = Ledger()
        self.worker_done_parent_dead(led)
        again = self.proc_runner(FakeEnzo([["sample"]]), self.processor(), charge=led).load(self.read())
        p = os.path.join(self.root, self.src)              # changed after the reload, before publication
        os.chmod(p, 0o644)
        with open(p, "a") as f:
            f.write("# changed\n")
        with self.assertRaises(s2.Terminal):
            again.step()
        st = self.read()["checks"]["0"]
        self.assertEqual(st["tries"][0]["state"], "source changed")
        self.assertTrue(st["final"])
        self.assertEqual(led.calls.count("process-0-1-first"), 1)
        self.assertFalse(again.processor.stores["reducer"].exists("save0000"))

    def test_a_mixed_key_manifest_is_an_accounted_interruption_through_the_runner(self):
        """Dots, Dec 26 17:13 UTC: a canonical manifest with mixed-type keys once raised TypeError
        in sorted(m), outside adoption's guard."""
        from experiments.stg04_3d.driver.store import _canon
        for bad in ({"save": 0, 1: "unexpected"}, [1, 2], {"save": {"x": [1]}}, "text", None):
            with self.subTest(bad=repr(bad)):
                self.assertTrue(pr.manifest_problems(bad))
        self.assertTrue(pr.manifest_problems({"save": 0, 1: "unexpected"}))
        led = Ledger()
        att = self.worker_done_parent_dead(led)
        mf = os.path.join(att, "manifest.json")
        os.chmod(mf, 0o644)
        try:
            text = _canon({"save": 0, 1: "unexpected"})
        except TypeError:                                   # hand-written canonical form
            text = '{"1":"unexpected","save":0}'
        with open(mf, "w") as h:
            h.write(text)
        self.assertIsNone(self.proc._manifest(0, "process-0-1-first"))
        again = self.proc_runner(FakeEnzo([["sample"]]), self.processor(), charge=led).load(self.read())
        again.step()
        tries = again.checks["0"]["tries"]
        self.assertEqual([t["state"] for t in tries], ["interrupted", "passed"])
        self.assertEqual(led.calls.count("process-0-1-first"), 1)
        env = again.processor.stores["reducer"].read("save0000")
        self.assertEqual(env["identity"]["save"], 0)
