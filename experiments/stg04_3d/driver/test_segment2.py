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
        for what in self.plans.pop(0):
            if what == "sample":
                dump(cwd, "redshift", i, c0 + 4, zf, 1, 1, z, t0 + 4)
            elif what == "sample-and-phase0-peer":
                dump(cwd, "redshift", i, c0 + 4, zf, 1, 1, z, t0 + 4)
                dump(cwd, "data", 70 + c0, c0 + 4, zf, 0, 0, z, t0 + 4)
            elif what == "stray-rd":
                dump(cwd, "redshift", 9, c0 + 3, zf + 0.5, 1, 1, z, t0 + 3)
            elif what == "checkpoint":
                dump(cwd, "data", 50 + c0, c0 + 2, zf + 0.5, 1, 3, z, t0 + 2, 99.0, {slot: z})
            elif what == "checkpoint-wrong-slot":
                dump(cwd, "data", 50 + c0, c0 + 2, zf + 0.5, 1, 3, z, t0 + 2, 99.0,
                     {f"CosmologyOutputRedshift[{i + 1}]": z})
            elif what == "phase0":
                dump(cwd, "data", 60 + c0, c0 + 1, zf + 0.7, 0, 0, z, t0 + 1, 99.0)
            elif what == "wrong-z":
                dump(cwd, "redshift", i, c0 + 4, zf + 1e-6, 1, 1, z, t0 + 4)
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

    def runner(self, fake, verify=None, delete=None, hook=None, sched=SCHED, ident=IDENT, compare=None):
        def pause(why):
            raise chain.StopRun(why)
        return s2.Segment2Runner(
            sched, self.root,
            lambda i: s2.chunk_adapter(self.root, "/opt/enzo", 2, "", sched, i, B, execute=fake,
                                       stop_s_for=lambda k: 3000.0, clock=self.tick),
            verify or (lambda p: ec.hashes(p)),
            delete or (lambda p: self.deleted.append(p) or True),
            pause, self.tick, self.write, dict(ident), hook=hook, compare=compare,
            charge=lambda s, key: True, remaining_s=lambda: 10 ** 6)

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
        slots = [sorted(k for k in p if k.startswith("CosmologyOutputRedshift[")) for p in fake.launched]
        self.assertEqual(slots, [["CosmologyOutputRedshift[1]"], ["CosmologyOutputRedshift[2]"],
                                 ["CosmologyOutputRedshift[2]"], ["CosmologyOutputRedshift[3]"]])
        fresh = self.runner(FakeEnzo([])).load(self.read())
        self.assertEqual(fresh.done, r.done)

    def test_a_failed_deletion_keeps_the_checkpoint_held(self):
        r = self.started(FakeEnzo([["sample"], ["checkpoint"], ["sample"]]), delete=lambda p: False)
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
                 "a field missing": ({k: v for k, v in st.items() if k != "verified"}, SCHED, IDENT)}
        for why, (state, sched, ident) in cases.items():
            with self.subTest(why):
                with self.assertRaises(ValueError):
                    self.runner(FakeEnzo([]), sched=sched, ident=ident).load(state)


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
