"""Step 7's parsing and judge on synthetic Enzo logs: the -d CheckForOutput lines and the top-of-
cycle lines (each stream in order, the two interleaved as a redirected stdout and stderr mix
them), OutputLog and each dump's redshift, Evtime; the replay against the logged dumps."""
import os
import tempfile
import unittest
from unittest import mock

from experiments.stg04_3d.t1 import collect, evaluate as E, problems, run as runmod, stages


def cpu_line(cpu, last, stop):
    return (f"CPUTime-output: Frac = {1 - last / stop:f}, Current = {cpu + 0.3:g} ({cpu:g}), "
            f"Stop = {stop:f}, Last = {last:g}\n")


def top_line(cycle, z):
    return f"TopGrid dt = 1.000000e-03     time = 0.5    cycle = {cycle}    z = {z:.6f}\n"


def write_log(path, cpus, zs, stop, stopped=True):
    """cpus: [(cpu, last)] for cycles 1..n; zs: redshift before each cycle 1..n."""
    out = [cpu_line(0.0, 0.0, stop)]
    for k, (c, l) in enumerate(cpus):
        out.append(cpu_line(c, l, stop))
    tops = [top_line(k, z) for k, z in enumerate(zs)]
    # stderr's lines arrive ahead of stdout's buffered ones
    text = "".join(tops) + "debug noise\n" + "".join(out)
    if stopped:
        text += "Stopping on CPU time limit.\n"
    with open(path, "w") as f:
        f.write(text)


def fake_dumps(d, dumps):
    """dumps: [(name, cycle, redshift)] in the order written."""
    with open(os.path.join(d, "OutputLog"), "w") as log:
        for name, cycle, z in dumps:
            os.makedirs(os.path.join(d, name), exist_ok=True)
            with open(os.path.join(d, name, name), "w") as f:
                f.write(f"InitialCycleNumber = {cycle}\nCosmologyCurrentRedshift = {z!r}\n")
            log.write(f"DATASET WRITTEN ./{name}/{name} {cycle:8d} 0.5 0 1\n")


class Parse(unittest.TestCase):
    def test_cycles_redshifts_and_stop(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "enzo.log")
            write_log(p, [(1.0, 1.0), (2.0, 1.0)], [200.0, 199.5], 10.0)
            tr = collect.enzo_cycles(p)
            self.assertEqual([c["cycle"] for c in tr["cycles"]], [0, 1, 2])
            self.assertEqual(tr["cycles"][2]["cpu"], 2.0)
            self.assertEqual(tr["z_before"], {1: 200.0, 2: 199.5})
            self.assertTrue(tr["stopped_on_cpu"])
            with open(p, "w") as f:
                f.write("no debug lines\n")
            with self.assertRaises(ValueError):
                collect.enzo_cycles(p)

    def test_param_value_and_evtime(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x")
            with open(p, "w") as f:
                f.write("A = 1\nCosmologyCurrentRedshift = 198.5\nA = 2\n")
            self.assertEqual(collect.param_value(p, "A"), "2")
            with self.assertRaises(ValueError):
                collect.param_value(p, "B")
            self.assertEqual(collect.evtime(d), [])
            with open(os.path.join(d, "Evtime"), "w") as f:
                f.write("       1   1.0e-01   2.0e-02   1.5e-01\n")
            self.assertEqual(collect.evtime(d)[0]["rebuild_s"], 0.02)


def trace(cpus, zs=None, stopped=True):
    cyc = [{"cycle": 0, "cpu": 0.0, "last": 0.0}] + [
        {"cycle": k + 1, "cpu": c, "last": l} for k, (c, l) in enumerate(cpus)]
    return {"cycles": cyc, "z_before": zs or {}, "stopped_on_cpu": stopped}


class Model(unittest.TestCase):
    STOP = [(float(k), 1.0) for k in range(1, 11)]       # CPUTime k after cycle k, Last 1

    def test_stop_case_passes(self):
        r = E.dump_model(trace(self.STOP), [("DD0000", 0, 200.0), ("DD0001", 9, 150.0),
                                            ("DD0002", 10, 149.0)], 10.0)
        self.assertTrue(r["verdict"], r)
        self.assertEqual(r["predicted_dd"], [9, 10])

    def test_a_missing_near_limit_dump_or_a_late_stop_fails(self):
        r = E.dump_model(trace(self.STOP), [("DD0001", 10, 149.0)], 10.0)
        self.assertFalse(r["verdict"])
        self.assertEqual(r["wrong"], [9])
        longer = self.STOP + [(11.0, 1.0)]
        r = E.dump_model(trace(longer), [("DD0001", 9, 1.0), ("DD0002", 10, 1.0)], 10.0)
        self.assertFalse(r["verdict"])
        self.assertIn("stopping", r["why"])
        r = E.dump_model(trace(self.STOP, stopped=False),
                         [("DD0001", 9, 1.0), ("DD0002", 10, 1.0)], 10.0)
        self.assertFalse(r["verdict"])

    def test_a_cycle_at_the_threshold_is_undecided_not_failed(self):
        # cycle 8: 8 + 2 * 1 = 10 is not above StopCPUTime, but within the printed precision
        r = E.dump_model(trace(self.STOP), [("DD0001", 8, 1.0), ("DD0002", 9, 1.0),
                                            ("DD0003", 10, 1.0)], 10.0)
        self.assertTrue(r["verdict"], r)
        self.assertEqual(r["undecided"], [8])

    def test_the_stop_case_needs_a_dump_before_the_stop(self):
        one = [(5.0, 5.0), (11.0, 6.0)]        # the first cycle already meets the rule
        r = E.dump_model(trace(one), [("DD0001", 1, 1.0), ("DD0002", 2, 1.0)], 10.0)
        self.assertTrue(r["verdict"])
        r = E.dump_model(trace([(11.0, 11.0)]), [("DD0001", 1, 1.0)], 10.0)
        self.assertFalse(r["verdict"])
        self.assertIn("did not produce", r["why"])

    def test_coincident_case(self):
        tr = trace([(0.002, 0.002)], zs={1: 200.0})
        logged = [("DD0000", 0, 200.0), ("DD0001", 1, 198.0), ("RD0000", 1, 198.0)]
        r = E.dump_model(tr, logged, 1e-3, targets=[199.99], case="coincident")
        self.assertTrue(r["verdict"], r)
        # a redshift dump a cycle late, or with no target, fails
        late = trace([(0.0004, 0.0002), (0.002, 0.0016)], zs={1: 200.0, 2: 199.9})
        r = E.dump_model(late, [("DD0001", 2, 199.8), ("RD0000", 2, 199.8)], 1e-3,
                         targets=[199.99], case="coincident")
        self.assertFalse(r["verdict"])
        self.assertIn("first cycle past", r["why"])
        r = E.dump_model(tr, logged, 1e-3, targets=[], case="coincident")
        self.assertFalse(r["verdict"])
        # and the coincident case needs the redshift dump on the stopping cycle
        r = E.dump_model(tr, logged[:2], 1e-3, targets=[199.99], case="coincident")
        self.assertFalse(r["verdict"])


class Wired(unittest.TestCase):
    def test_judge_dump_model_reads_the_run_directory(self):
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out):
            d = runmod.run_dir("dump_model_coincident", "patched", 1)
            os.makedirs(d)
            write_log(os.path.join(d, "enzo.log"), [(0.002, 0.002)], [200.0], 1e-3)
            fake_dumps(d, [("DD0000", 0, 200.0), ("DD0001", 1, 198.0), ("RD0000", 1, 198.0)])
            with open(os.path.join(d, "Evtime"), "w") as f:
                f.write("       1   1.0e-03   2.0e-04   9.0e-03\n")
            runs = [{"problem": "dump_model_coincident", "build": "patched", "ranks": 1, "tag": "",
                     "run": {"returncode": 0, "timed_out": False, "wall_s": 3.5}}]
            r = stages.judge_dump_model("dump_model_coincident", "coincident", runs)
            self.assertTrue(r["verdict"], r)
            self.assertAlmostEqual(r["phases"]["write_cycle_extra_max_s"], 9e-3 - 1.2e-3)
            self.assertEqual(r["phases"]["run_wall_s"], 3.5)

    def test_problems_and_commands(self):
        self.assertEqual(runmod.run_commands("dump_model_stop", "patched", 1)[-2:], ["-d", "t1.enzo"])
        self.assertNotIn("-d", runmod.run_commands("streaming_decay", "patched", 1))
        s = problems.enzo_params("dump_model_stop", "patched")
        self.assertFalse(any(k.startswith("CosmologyOutputRedshift[") for k in s))
        c = problems.enzo_params("dump_model_coincident", "patched")
        self.assertEqual(c["CosmologyOutputRedshift[0]"], "199.99")
        self.assertEqual(float(c["StopCPUTime"]), 1e-3)


if __name__ == "__main__":
    unittest.main()
