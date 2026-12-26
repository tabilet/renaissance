"""Segment2Runner with a synthetic Enzo (labelled as such) and the real adapter, journal file,
seals and scan (Dots' 14:15 UTC review: crash cuts, strict selection, identity, release)."""
import os
import shutil
import tempfile
import unittest

from experiments.stg04_3d.driver import chain, dump_seal as ds, enzo_chunk as ec
from experiments.stg04_3d.driver import sample_schedule as ss, segment2 as s2
from experiments.stg04_3d.driver.test_enzo_chunk import write_dump

B = "b" * 64
BODY = {"format": ss.FORMAT, "run": "fake", "option": "-", "combination": "-",
        "saves": [{"i": 0, "kind": "transition", "k": 0, "t_myr": "-", "z": "30"},
                  {"i": 1, "kind": "transient", "k": 1, "t_myr": "-", "z": "28.000000"},
                  {"i": 2, "kind": "transient", "k": 2, "t_myr": "-", "z": "26.000000"},
                  {"i": 3, "kind": "kept", "k": -1, "t_myr": "-", "z": "25.000000"}]}
SCHED = dict(BODY, digest=ss._digest(BODY))
IDENT = {"schedule_digest": SCHED["digest"], "binary_sha256": B, "run": "fake"}


def dump(cwd, kind, number, cycle, z, phase, reason, stop_z, t, stop_t=None, slots=None):
    p = write_dump(cwd, number, cycle, z, kind=kind, phase=phase)
    with open(p) as f:
        text = f.read()
    v = {"Stg04CheckpointReason": str(reason), "InitialTime": repr(t),
         "StopTime": repr(t if stop_t is None else stop_t), "CosmologyFinalRedshift": stop_z}
    v.update(slots or {})
    with open(p, "w") as f:
        f.write(ec.set_params(text, v))
    return p


class FakeEnzo:
    """Each plan entry says what one launch writes, in the launch's own attempt directory."""
    def __init__(self, plans):
        self.plans, self.launched = list(plans), []

    def __call__(self, argv, cwd, timeout=None, on_start=None):
        param = os.path.join(cwd, argv[argv.index("-r") + 1])
        prm = ec.read_params(param)
        self.launched.append(prm)
        z = prm["CosmologyFinalRedshift"]
        slot = next(k for k in prm if k.startswith("CosmologyOutputRedshift["))
        i = int(slot[24:-1])
        c0, t0 = int(prm["InitialCycleNumber"]), float(prm["InitialTime"])
        zf = float(z)
        T = 47.5 + (30.0 - zf) * 10.0          # the chunk's stop time, a function of its target
        tc = (t0 + T) / 2                      # a checkpoint's time, inside the chunk
        for what in self.plans.pop(0):
            if what == "sample":
                dump(cwd, "redshift", i, c0 + 4, zf, 1, 1, z, T)
            elif what == "sample-and-phase0-peer":
                dump(cwd, "redshift", i, c0 + 4, zf, 1, 1, z, T)
                dump(cwd, "data", 70 + c0, c0 + 4, zf, 0, 0, z, T)
            elif what == "stray-rd":
                dump(cwd, "redshift", 9, c0 + 3, zf + 0.5, 1, 1, z, tc)
            elif what == "checkpoint":
                dump(cwd, "data", 50 + c0, c0 + 2, zf + 0.5, 1, 3, z, tc, T, {slot: z})
            elif what == "checkpoint-higher-z":                # later, but back up in redshift
                dump(cwd, "data", 50 + c0, c0 + 2, zf + 0.8, 1, 3, z, tc, T, {slot: z})
            elif what == "checkpoint-other-stop":
                dump(cwd, "data", 50 + c0, c0 + 2, zf + 0.3, 1, 3, z, tc, T - 1.0, {slot: z})
            elif what == "checkpoint-wrong-slot":
                dump(cwd, "data", 50 + c0, c0 + 2, zf + 0.5, 1, 3, z, tc, T,
                     {f"CosmologyOutputRedshift[{i + 1}]": z})
            elif what == "phase0":
                dump(cwd, "data", 60 + c0, c0 + 1, zf + 0.7, 0, 0, z, (t0 + tc) / 2, T)
            elif what == "partial":                            # an HDF5 file with no dump
                os.makedirs(os.path.join(cwd, "DD0077"))
                open(os.path.join(cwd, "DD0077", "DD0077.cpu0000"), "w").close()
            elif what == "crash":                              # a partial dump, then Enzo dies
                os.makedirs(os.path.join(cwd, "DD0078"))
                open(os.path.join(cwd, "DD0078", "DD0078.cpu0000"), "w").close()
                raise RuntimeError("Enzo crashed mid-chunk")
            elif what == "die":                                # the driver's process dies mid-launch
                os.makedirs(os.path.join(cwd, "DD0079"))
                open(os.path.join(cwd, "DD0079", "DD0079.cpu0000"), "w").close()
                raise s2.SimulatedCrash("killed mid-launch")
            elif what == "wrong-z":
                dump(cwd, "redshift", i, c0 + 4, zf + 1e-6, 1, 1, z, T)
        return 0


def opened(root):
    for dp, dn, fn in os.walk(root):
        for x in dn + fn:
            os.chmod(os.path.join(dp, x), 0o755)


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        src = dump(os.path.join(self.root, "seg1"), "redshift", 0, 95, 30.0, 1, 1, "30", 47.5)
        self.d0 = ds.seal(self.root, src, B, ec.hashes(src))
        self.src = os.path.relpath(src, self.root)
        self.jpath = os.path.join(self.root, "segment2.json")
        self.write, self.read = s2.journal_file(self.jpath)
        self.deleted = []
        self.t = [0.0]

    def tearDown(self):
        opened(self.root)
        shutil.rmtree(self.root)

    def tick(self):
        self.t[0] += 1.0
        return self.t[0]

    def really_delete(self, p, files):
        self.deleted.append(p)
        return s2.delete_sealed(p, files)

    def runner(self, fake, verify=None, delete=None, hook=None, sched=SCHED, ident=IDENT, compare=None,
               charge=None, gate=None):
        def pause(why):
            raise chain.StopRun(why)
        return s2.Segment2Runner(
            sched, self.root,
            lambda i: s2.chunk_adapter(self.root, "/opt/enzo", 2, "", sched, i, B, execute=fake,
                                       stop_s_for=lambda k: 3000.0, clock=self.tick),
            verify or (lambda p: ec.hashes(p)),
            delete or self.really_delete,
            pause, self.tick, self.write, dict(ident), hook=hook, compare=compare,
            charge=charge or (lambda s, key: True), remaining_s=lambda: 10 ** 6, gate=gate)

    def started(self, fake, **kw):
        r = self.runner(fake, **kw)
        r.start({"path": self.src, "digest": self.d0, "cycle": 95, "time": "47.5"})
        return r

    def on_disk(self):
        out = set()
        for dp, _, fn in os.walk(self.root):
            if os.path.relpath(dp, self.root).startswith(("attempt-", "seg1")):
                for f in fn:
                    if "/" in os.path.relpath(dp, self.root) or dp.endswith(("RD0000",)):
                        out.add(os.path.relpath(os.path.join(dp, f.split(".", 1)[0]), self.root))
        return {x for x in out if "/" in x and x.split("/")[-2][:2] in ("DD", "RD")}


class Flow(Base):
    def test_three_saves_with_a_checkpoint_and_a_receipted_release(self):
        fake = FakeEnzo([["sample"], ["phase0", "checkpoint"], ["sample"], ["sample"]])
        r = self.started(fake)
        self.assertEqual(r.step(), 1)
        self.assertIsNone(r.step())
        self.assertEqual((r.resume["kind"], r.resume["i"]), ("checkpoint", 2))
        self.assertEqual(r.step(), 2)
        self.assertEqual(len(self.deleted), 1)
        self.assertEqual([x["deleted"] for x in r.released], [True])
        self.assertEqual(r.step(), 3)
        self.assertEqual([x["i"] for x in r.done], [0, 1, 2, 3])
        self.assertTrue(r.complete())
        with self.assertRaises(ValueError):
            r.step()
        slots = [sorted(k for k in p if k.startswith("CosmologyOutputRedshift[")) for p in fake.launched]
        self.assertEqual(slots, [["CosmologyOutputRedshift[1]"], ["CosmologyOutputRedshift[2]"],
                                 ["CosmologyOutputRedshift[2]"], ["CosmologyOutputRedshift[3]"]])
        fresh = self.runner(FakeEnzo([])).load(self.read())
        self.assertEqual(fresh.done, r.done)

    def test_a_failed_deletion_keeps_the_checkpoint_held(self):
        r = self.started(FakeEnzo([["sample"], ["checkpoint"], ["sample"]]), delete=lambda p, f: False)
        r.step(); r.step()
        ck = r.resume["path"]
        r.step()
        self.assertIn(ck, r.held)
        self.assertEqual([x["deleted"] for x in r.released], [False])


class Strict(Base):
    def test_nothing_moves_on_a_bad_launch(self):
        cases = {"phase-0 only": (["phase0"], None, None),
                 "a sample at the wrong redshift": (["wrong-z"], None, None),
                 "a verified phase-0 peer at the sample's cycle": (["sample-and-phase0-peer"], None, None),
                 "a redshift output off the schedule": (["stray-rd", "sample"], None, None),
                 "a checkpoint with the wrong pending slot": (["checkpoint-wrong-slot"], None, None),
                 "a failed peer": (["sample", "phase0"],
                                   lambda p: None if "DD" in os.path.basename(p) else ec.hashes(p), None)}
        for why, (plan, verify, compare) in cases.items():
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                r = self.started(FakeEnzo([plan]), verify=verify, compare=compare)
                before = dict(r.resume)
                with self.assertRaises(chain.Failure):
                    r.step()
                self.assertEqual((r.resume, [x["i"] for x in r.done], r.verified), (before, [0], {}))
                st = self.read()
                self.assertEqual((st["resume"], st["verified"], st["pending"]), (before, {}, []))
                written = self.on_disk() - {self.src}
                self.assertTrue(written, why)
                self.assertTrue(written <= set(st["held"]) | set(st["evidence"]), why)

    def test_a_late_seal_promotes_nothing(self):
        r = self.started(FakeEnzo([["sample"]]))
        r.interval_s = 5.0                                   # the checks take longer than this
        with self.assertRaises(chain.StopRun):
            r.step()
        self.assertEqual(([x["i"] for x in r.done], r.resume["path"]), ([0], self.src))
        self.assertEqual(len(self.read()["held"]), 1)

    def test_a_changed_resume_or_a_bad_launch_copy_never_starts_enzo(self):
        fake = FakeEnzo([["sample"]])
        r = self.started(fake)
        cpu = os.path.join(self.root, self.src) + ".cpu0000"
        os.chmod(cpu, 0o644)
        with open(cpu, "w") as f:
            f.write("changed")
        with self.assertRaises(chain.StopRun):
            r.step()
        self.assertEqual(fake.launched, [])
        self.tearDown()
        self.setUp()
        fake = FakeEnzo([["sample"]])
        r = self.started(fake)
        bad = dict(SCHED, saves=SCHED["saves"][:1] + [dict(SCHED["saves"][1], z="27.000000")] + SCHED["saves"][2:])

        def mixed(i):
            a = s2.chunk_adapter(self.root, "/opt/enzo", 2, "", bad, i, B, execute=fake,
                                 stop_s_for=lambda k: 3000.0, clock=self.tick)
            a.launch_check = lambda text, resume: ss.chunk_problems(SCHED, i, text)
            return a
        r.adapter_for = mixed
        with self.assertRaises(chain.Failure):
            r.step()
        self.assertEqual(fake.launched, [])


class Identity(Base):
    def test_start_and_load_refuse_what_is_not_this_run(self):
        with self.assertRaises(ValueError):                    # a stale transition time
            self.runner(FakeEnzo([])).start({"path": self.src, "digest": self.d0, "cycle": 95, "time": "47.4"})
        with self.assertRaises(ValueError):                    # another schedule in the identity
            self.runner(FakeEnzo([]), ident=dict(IDENT, schedule_digest="0" * 64)).start(
                {"path": self.src, "digest": self.d0, "cycle": 95, "time": "47.5"})
        r = self.started(FakeEnzo([["sample"]]))
        r.step()
        st = self.read()
        self.assertEqual(self.runner(FakeEnzo([])).load(st).done, r.done)
        edited = dict(SCHED["saves"][1], z="27.500000")
        bad_sched = dict(BODY, saves=[BODY["saves"][0], edited] + BODY["saves"][2:])
        bad_sched = dict(bad_sched, digest=ss._digest(bad_sched))
        cases = {"another run": (dict(st, identity=dict(IDENT, run="other")), SCHED, IDENT),
                 "a modified schedule": (st, bad_sched, IDENT),
                 "a stale resume cycle": (dict(st, resume=dict(st["resume"], cycle=98)), SCHED, IDENT),
                 "a stale resume time": (dict(st, resume=dict(st["resume"], time="50.0")), SCHED, IDENT),
                 "a foreign resume": (dict(st, resume=dict(st["resume"], path="elsewhere/RD0001/RedshiftOutput0001"),
                                           done=st["done"][:1] + [dict(st["done"][1], path="elsewhere/RD0001/RedshiftOutput0001")]),
                                      SCHED, IDENT),
                 "a wrong seal digest": (dict(st, resume=dict(st["resume"], digest="0" * 64),
                                              done=st["done"][:1] + [dict(st["done"][1], digest="0" * 64)]), SCHED, IDENT),
                 "saves out of order": (dict(st, done=[st["done"][1], st["done"][0]]), SCHED, IDENT),
                 "a field missing": ({k: v for k, v in st.items() if k != "verified"}, SCHED, IDENT),
                 "an edited earlier save time": (dict(st, done=[dict(st["done"][0], time="47.0")] + st["done"][1:]),
                                                 SCHED, IDENT),
                 "a checkpoint after every save": (dict(st, done=st["done"] + [{"i": 2}, {"i": 3}]), SCHED, IDENT)}
        for why, (state, sched, ident) in cases.items():
            with self.subTest(why):
                with self.assertRaises(ValueError):
                    self.runner(FakeEnzo([]), sched=sched, ident=ident).load(state)


class Semantics(Base):
    def test_a_sealed_but_ineligible_checkpoint_is_refused_on_reload(self):
        r = self.started(FakeEnzo([["sample"]]))
        r.step()
        st = self.read()
        save1 = st["done"][1]
        c1, t1 = save1["cycle"], float(save1["time"])
        cases = {"the wrong pending slot": {"CosmologyOutputRedshift[3]": "26.000000"},
                 "a phase-0 dump": {"CosmologyOutputRedshift[2]": "26.000000", "Stg04CheckpointPhase": "0"},
                 "its own stop elsewhere": {"CosmologyOutputRedshift[2]": "26.000000", "CosmologyFinalRedshift": "25.000000"}}
        for n, (why, extra) in enumerate(cases.items()):
            with self.subTest(why):
                p = dump(os.path.join(self.root, f"attempt-9{n}0"), "data", 40 + n, c1 + 2, 27.0, 1, 3, "26.000000",
                         t1 + 1, 99.0, extra)
                d = ds.seal(self.root, p, B, ec.hashes(p))
                prm = ec.read_params(p)
                resume = {"i": 2, "kind": "checkpoint", "path": os.path.relpath(p, self.root), "digest": d,
                          "cycle": int(prm["InitialCycleNumber"]), "time": prm["InitialTime"]}
                with self.assertRaises(ValueError):
                    self.runner(FakeEnzo([])).load(dict(st, resume=resume))
        p = dump(os.path.join(self.root, "attempt-990"), "data", 49, c1 + 2, 27.0, 1, 3, "26.000000", t1 + 1, 99.0,
                 {"CosmologyOutputRedshift[2]": "26.000000"})
        d = ds.seal(self.root, p, B, ec.hashes(p))
        prm = ec.read_params(p)
        good = {"i": 2, "kind": "checkpoint", "path": os.path.relpath(p, self.root), "digest": d,
                "cycle": int(prm["InitialCycleNumber"]), "time": prm["InitialTime"]}
        self.assertEqual(self.runner(FakeEnzo([])).load(dict(st, resume=good)).resume, good)

    def test_a_sample_earlier_than_its_source_is_refused(self):
        z = SCHED["saves"][1]["z"]
        prm = {"CosmologyCurrentRedshift": z, "CosmologyFinalRedshift": z, "InitialTime": "40.0",
               "StopTime": "40.0", "InitialCycleNumber": "99", "Stg04CheckpointPhase": "1",
               "Stg04CheckpointReason": "1"}
        path = "attempt-001/RD0001/RedshiftOutput0001"
        self.assertEqual(ss.dump_problems(SCHED, 1, prm, path, 95, "39.0"), [])
        self.assertTrue(ss.dump_problems(SCHED, 1, prm, path, 95, "47.5"))

    def test_unrecognised_output_and_a_used_up_deadline(self):
        r = self.started(FakeEnzo([["sample", "partial"]]))
        with self.assertRaises(chain.Failure):
            r.step()
        self.assertEqual([x["i"] for x in r.done], [0])
        self.assertIn("attempt-001/DD0077/DD0077", r.evidence)
        self.tearDown()
        self.setUp()
        fake = FakeEnzo([["sample"]])
        r = self.started(fake, gate=lambda: self.t.__setitem__(0, self.t[0] + 10 ** 7))
        with self.assertRaises(chain.StopRun):
            r.step()
        self.assertEqual(fake.launched, [])


class Terminal(Base):
    def test_death_after_the_last_promotion_or_after_its_charge(self):
        for point in ("promotion", "charged"):
            with self.subTest(point):
                self.tearDown()
                self.setUp()
                from experiments.stg04_3d.driver import run as R     # the production keyed ledger
                lp = os.path.join(self.root, "ledger.json")
                led = R.Ledger(lp, 168.0).charge
                count = lambda: len(R.Ledger(lp, 168.0).keys)
                fake = FakeEnzo([["sample"], ["sample"], ["sample"]])
                cut = {"n": 0}

                def hook(p):
                    if p == point:
                        cut["n"] += 1
                        if cut["n"] == 3:                   # the last save's
                            raise s2.SimulatedCrash(p)
                r = self.started(fake, hook=hook, charge=led)
                r.step(); r.step()
                with self.assertRaises(s2.SimulatedCrash):
                    r.step()
                led2 = R.Ledger(lp, 168.0).charge           # a fresh ledger instance, as a new process
                again = self.runner(fake, charge=led2).load(self.read())
                self.assertEqual([x["i"] for x in again.done], [0, 1, 2, 3])
                self.assertTrue(again.complete())           # reconciled, charged once, closed
                self.assertEqual(count(), 3)
                self.assertTrue(again.complete())
                self.assertEqual(count(), 3)


class Releases(Base):
    def _to_release(self, delete):
        fake = FakeEnzo([["sample"], ["checkpoint"], ["sample"], ["sample"]])
        r = self.started(fake, delete=delete)
        r.step(); r.step()
        return r, fake, r.resume["path"]

    def test_death_after_deleting_before_the_receipt(self):
        def delete(p, files):
            self.really_delete(p, files)
            raise s2.SimulatedCrash("after deletion")
        r, fake, ck = self._to_release(delete)
        with self.assertRaises(s2.SimulatedCrash):
            r.step()
        st = self.read()
        self.assertEqual(st["releasing"]["path"], ck)
        again = self.runner(fake).load(st)
        again.step()
        self.assertIsNone(again.releasing)
        self.assertEqual([(x["path"], x["state"], x["reconciled"]) for x in again.released], [(ck, "deleted", True)])
        self.assertNotIn(ck, again.held)

    def test_a_partial_deletion_is_kept_and_recorded(self):
        def delete(p, files):
            os.remove(os.path.join(os.path.dirname(p), files[-1]))
            raise s2.SimulatedCrash("partway")
        r, fake, ck = self._to_release(delete)
        with self.assertRaises(s2.SimulatedCrash):
            r.step()
        again = self.runner(fake).load(self.read())
        again.step()
        self.assertEqual([(x["path"], x["state"]) for x in again.released], [(ck, "partial")])
        self.assertIn(ck, again.held)
        self.assertNotIn(ck, [x["path"] for x in again.done])


class Successive(Base):
    def test_a_second_checkpoint_must_be_below_the_first_and_share_its_stop(self):
        for why, second in (("back up in redshift", "checkpoint-higher-z"),
                            ("another stop time", "checkpoint-other-stop")):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                r = self.started(FakeEnzo([["sample"], ["checkpoint"], [second]]))
                r.step(); r.step()
                first = dict(r.resume)
                with self.assertRaises(chain.Failure):
                    r.step()
                self.assertEqual(r.resume, first)

    def test_release_refusals_and_reappearance(self):
        # an adapter that cannot give the authenticated list: refused, kept held
        r = self.started(FakeEnzo([["sample"], ["checkpoint"], ["sample"]]))
        r.step(); r.step()
        ck = r.resume["path"]
        base = r.adapter_for

        class NoList:
            def __init__(self, a):
                self._a = a

            def __getattr__(self, k):
                if k == "authenticate_files":
                    raise AttributeError(k)
                return getattr(self._a, k)
        r.adapter_for = lambda i: NoList(base(i))
        r.step()
        self.assertEqual((r.released[-1]["state"], ck in r.held), ("refused", True))
        # an intent that names the resume, on reload: refused, nothing changes
        st = self.read()
        bad = dict(st, releasing={"path": st["resume"]["path"], "digest": st["resume"]["digest"],
                                  "files": ["x"]})
        again = self.runner(FakeEnzo([])).load(bad)
        again._finish_release(again.adapter_for(3))
        self.assertEqual(again.released[-1]["state"], "refused")
        self.assertEqual(again.resume, st["resume"])
        # an intent authenticated against its seal with every file still there: kept
        digest = next(x["digest"] for x in r.released if x["path"] == ck)
        names = sorted(os.path.basename(f) for f in ec.dump_files(os.path.join(self.root, ck)))
        again = self.runner(FakeEnzo([])).load(dict(st, releasing={"path": ck, "digest": digest, "files": names}))
        again._finish_release(again.adapter_for(3))
        self.assertEqual((again.released[-1]["state"], ck in again.held), ("kept", True))
        # an altered intent (no digest, or names not the seal's): refused, nothing classified
        for why, intent in (("no digest", {"path": ck, "digest": "", "files": names}),
                            ("other names", {"path": ck, "digest": digest, "files": names[:-1]})):
            with self.subTest(why):
                again = self.runner(FakeEnzo([])).load(dict(st, releasing=intent))
                again._finish_release(again.adapter_for(3))
                self.assertEqual((again.released[-1]["state"], ck in again.held), ("refused", True))

    def test_delete_sealed_refuses_an_empty_or_odd_list(self):
        p = os.path.join(self.root, self.src)
        before = sorted(os.listdir(os.path.dirname(p)))
        for files in ([], ["../x"], [".."], [os.path.basename(p), "../escape"]):     # the last mixed
            with self.assertRaises(ValueError):
                s2.delete_sealed(p, files)
        self.assertEqual(sorted(os.listdir(os.path.dirname(p))), before)           # nothing unlinked

    def test_a_released_path_that_appears_again_is_evidence(self):
        fake = FakeEnzo([["sample"], ["checkpoint"], ["sample"], ["sample"]])
        r = self.started(fake)
        r.step(); r.step()
        ck = r.resume["path"]
        r.step()
        self.assertEqual(r.released[-1]["state"], "deleted")
        dump(os.path.join(self.root, os.path.dirname(os.path.dirname(ck))), "data",
             int(ck.split("/")[-1][2:]), 1, 27.0, 1, 3, "26.000000", 1.0)        # back again
        r.step()
        self.assertIn(ck, r.evidence)

    def test_attempt_numbers_past_999(self):
        a = s2.chunk_adapter(self.root, "/opt/enzo", 2, "", SCHED, 1, B, stop_s_for=lambda k: 3000.0)
        os.makedirs(os.path.join(self.root, "attempt-999"))
        self.assertTrue(a._fresh_attempt().endswith("attempt-1000"))
        self.assertTrue(a._fresh_attempt().endswith("attempt-1001"))
        self.assertTrue(a.launched_before())


class Crashes(Base):
    """A process death at each point, then a new runner from the journal file: nothing written
    is lost from the inventory, nothing unsealed is promoted, and the run carries on."""
    def test_a_crash_at_each_point(self):
        for point in ("inventory", "verify", "seal", "promotion", "release"):
            with self.subTest(point):
                self.tearDown()
                self.setUp()
                fake = FakeEnzo([["sample"], ["checkpoint"], ["sample"], ["sample"], ["sample"]])
                cut = {"armed": False}

                def hook(p):
                    if cut["armed"] and p == point:
                        cut["armed"] = False
                        raise s2.SimulatedCrash(p)
                r = self.started(fake, hook=hook)
                r.step()                                   # save 1
                r.step()                                   # a checkpoint inside chunk 2
                cut["armed"] = True
                with self.assertRaises(s2.SimulatedCrash):
                    r.step()
                st = self.read()
                again = self.runner(fake).load(st)         # a new process
                written = self.on_disk() - {self.src}
                self.assertGreaterEqual(len(written), 2, point)
                self.assertTrue(written <= again._known() | set(st["evidence"]), point)
                promoted_unsealed = [x for x in again.done if not x.get("digest")]
                self.assertEqual(promoted_unsealed, [])
                while len(again.done) < 4:
                    again.step()                           # recovers and finishes
                self.assertEqual([x["i"] for x in again.done], [0, 1, 2, 3])
                self.assertTrue(len(again.interrupted) <= 1)


if __name__ == "__main__":
    unittest.main()
