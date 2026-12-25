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


def dump(cwd, kind, number, cycle, z, phase, reason, stop_z, t=None, stop_t=None):
    p = write_dump(cwd, number, cycle, z, kind=kind, phase=phase)
    t = cycle * 0.5 if t is None else t
    with open(p) as f:
        text = f.read()
    with open(p, "w") as f:
        f.write(ec.set_params(text, {"Stg04CheckpointReason": str(reason), "InitialTime": repr(t),
                                     "StopTime": repr(t if stop_t is None else stop_t),
                                     "CosmologyFinalRedshift": stop_z}))
    return p


class FakeEnzo:
    """Synthetic Enzo (labelled as such): each plan entry says what one launch writes."""
    def __init__(self, plans):
        self.plans, self.launched = list(plans), []

    def __call__(self, argv, cwd, timeout=None, on_start=None):
        param = os.path.join(cwd, argv[argv.index("-r") + 1])
        prm = ec.read_params(param)
        self.launched.append(prm)
        z = prm["CosmologyFinalRedshift"]
        i = next(int(k[24:-1]) for k in prm if k.startswith("CosmologyOutputRedshift["))
        c0 = int(prm["InitialCycleNumber"])
        for what in self.plans.pop(0):
            if what == "sample":
                dump(cwd, "redshift", i, c0 + 4, float(z), 1, 1, z)
            elif what == "checkpoint":
                dump(cwd, "data", 50 + c0, c0 + 2, float(z) + 1, 1, 3, z, stop_t=99.0)
            elif what == "phase0":
                dump(cwd, "data", 60 + c0, c0 + 1, float(z) + 1.5, 0, 0, z, stop_t=99.0)
            elif what == "wrong-z":
                dump(cwd, "redshift", i, c0 + 4, float(z) + 1e-6, 1, 1, z)
        return 0


class Runner(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        src = dump(os.path.join(self.root, "seg1"), "redshift", 0, 95, 30.0, 1, 1, "30")
        self.d0 = ds.seal(self.root, src, B, ec.hashes(src))
        self.src = os.path.relpath(src, self.root)
        self.journal = []

    def tearDown(self):
        for dp, dn, fn in os.walk(self.root):
            for x in dn + fn:
                os.chmod(os.path.join(dp, x), 0o755)
        shutil.rmtree(self.root)

    def runner(self, fake, verify=None, clock=None, deleted=None):
        t = [0.0]

        def tick():
            t[0] += 1.0
            return t[0]

        def pause(why):
            raise chain.StopRun(why)
        r = s2.Segment2Runner(
            SCHED, self.root,
            lambda i: s2.chunk_adapter(self.root, "/opt/enzo", 2, "", SCHED, i, B, execute=fake,
                                       stop_s_for=lambda k: 3000.0),
            verify or (lambda p: ec.hashes(p)),
            lambda p: (deleted.append(p) if deleted is not None else None) or True,
            pause, clock or tick, lambda st: self.journal.append(st))
        r.start({"path": self.src, "digest": self.d0, "cycle": 95, "time": "47.5"})
        return r

    def test_three_saves_with_a_checkpoint_inside_one(self):
        fake = FakeEnzo([["sample"], ["checkpoint"], ["sample"], ["sample"]])
        deleted = []
        r = self.runner(fake, deleted=deleted)
        self.assertEqual(r.step(), 1)
        self.assertIsNone(r.step())                         # chunk 2 stopped on CPU time
        self.assertEqual((r.resume["kind"], r.resume["i"]), ("checkpoint", 2))
        self.assertEqual(r.step(), 2)                        # resumed, still slot 2
        self.assertEqual(len(deleted), 1)                    # the chunk's checkpoint released
        self.assertEqual(r.step(), 3)
        self.assertEqual([x["i"] for x in r.done], [0, 1, 2, 3])
        self.assertEqual([x["path"].split("/")[-1] for x in r.done[1:]],
                         ["RedshiftOutput0001", "RedshiftOutput0002", "RedshiftOutput0003"])
        slots = [sorted(k for k in p if k.startswith("CosmologyOutputRedshift[")) for p in fake.launched]
        self.assertEqual(slots, [["CosmologyOutputRedshift[1]"], ["CosmologyOutputRedshift[2]"],
                                 ["CosmologyOutputRedshift[2]"], ["CosmologyOutputRedshift[3]"]])
        with self.assertRaises(ValueError):
            r.step()                                         # every save done
        fresh = s2.load(self.journal[-1], self.runner(FakeEnzo([])))
        self.assertEqual(fresh.done, r.done)

    def test_nothing_moves_on_a_bad_launch(self):
        for why, plan, verify in (("phase-0 only", ["phase0"], None),
                                  ("a sample at the wrong redshift", ["wrong-z"], None),
                                  ("a failed peer", ["sample", "phase0"],
                                   lambda p: None if "DD" in os.path.basename(p) else ec.hashes(p))):
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                r = self.runner(FakeEnzo([plan]), verify=verify)
                before = dict(r.resume)
                with self.assertRaises(chain.Failure):
                    r.step()
                self.assertEqual((r.resume, [x["i"] for x in r.done]), (before, [0]))
                self.assertEqual(self.journal[-1]["resume"], before)

    def test_a_late_seal_promotes_nothing(self):
        t = [0.0]

        def clock():
            t[0] += 100000.0                                 # each look costs more than a day
            return t[0]
        r = self.runner(FakeEnzo([["sample"]]), clock=clock)
        with self.assertRaises(chain.StopRun):
            r.step()
        self.assertEqual([x["i"] for x in r.done], [0])
        self.assertEqual(r.resume["path"], self.src)

    def test_a_changed_resume_or_a_bad_launch_copy_never_starts_enzo(self):
        fake = FakeEnzo([["sample"]])
        r = self.runner(fake)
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
        r = self.runner(fake)
        # an adapter whose edits would stop at 27: the launch check on the copy refuses it
        bad = dict(SCHED, saves=SCHED["saves"][:1] + [dict(SCHED["saves"][1], z="27.000000")] + SCHED["saves"][2:])
        orig = s2.chunk_adapter

        def mixed(i):
            a = orig(self.root, "/opt/enzo", 2, "", bad, i, B, execute=fake, stop_s_for=lambda k: 3000.0)
            a.launch_check = lambda text, resume: ss.chunk_problems(SCHED, i, text)
            return a
        r.adapter_for = mixed
        with self.assertRaises(chain.Failure):
            r.step()
        self.assertEqual(fake.launched, [])


if __name__ == "__main__":
    unittest.main()
