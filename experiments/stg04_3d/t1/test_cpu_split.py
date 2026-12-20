"""The multi-rank CPU-time regression (source notes §25) on synthetic logs and dumps: the
decision logs, the per-rank dump inventory, the reload leg, and the judge wired to them."""
import os
import tempfile
import unittest
from unittest import mock

from experiments.stg04_3d.t1 import collect, evaluate as E, problems, run as runmod, stages
from experiments.stg04_3d.t1 import roundtrip as rt

RANKS = 8
SKEW = 2.0


def decisions(cpus, stop=20.0, skew=SKEW, broadcast=True):
    """Each rank's own predicate from its skewed clock, and the decision applied (the root's with
    the broadcast, its own without)."""
    out = {r: [] for r in range(RANKS)}
    for k, (cpu, last) in enumerate(cpus):
        root_own = int(cpu + 2 * last > stop)
        for r in range(RANKS):
            c = cpu if r == 0 else cpu + (skew if r % 2 else -skew)
            own = int(c + 2 * last > stop)
            out[r].append({"cycle": k, "own": own, "decided": root_own if broadcast else own,
                           "cpu": c, "last": last, "stop": stop})
    return out


CPUS = [(0.0, 0.0)] + [(0.5 * k, 0.5) for k in range(1, 41)]     # stops at cycle 40 (20 s)


def logged_for(dec):
    root = dec[0]
    dd = [x["cycle"] for x in root if x["decided"]]
    return [("DD0000", 0)] + [(f"DD{i + 1:04d}", c) for i, c in enumerate(dd)]


class Judge(unittest.TestCase):
    def test_the_broadcast_run_passes_through_real_splits(self):
        dec = decisions(CPUS)
        r = E.cpu_dump_split(dec, logged_for(dec), RANKS)
        self.assertTrue(r["verdict"], r)
        self.assertGreater(r["split_root_writes"], 0)
        self.assertGreater(r["split_root_does_not"], 0)
        self.assertEqual(r["decided_cycles"], [39, 40])

    def test_without_the_broadcast_the_ranks_disagree(self):
        dec = decisions(CPUS, broadcast=False)
        r = E.cpu_dump_split(dec, logged_for(dec), RANKS)
        self.assertFalse(r["verdict"])
        self.assertIn("other decisions", r["why"])

    def test_no_real_split_fails(self):
        dec = decisions(CPUS, skew=0.0)
        r = E.cpu_dump_split(dec, logged_for(dec), RANKS)
        self.assertFalse(r["verdict"])
        self.assertIn("did not split", r["why"])

    def test_dumps_must_match_the_decisions(self):
        dec = decisions(CPUS)
        logged = logged_for(dec)
        self.assertFalse(E.cpu_dump_split(dec, logged[:-1], RANKS)["verdict"])
        self.assertFalse(E.cpu_dump_split(dec, logged + [("DD0009", 40)], RANKS)["verdict"])

    def test_a_missing_rank_or_call_fails(self):
        dec = decisions(CPUS)
        del dec[5]
        self.assertIn("missing", E.cpu_dump_split(dec, logged_for(decisions(CPUS)), RANKS)["why"])
        dec = decisions(CPUS)
        dec[3] = dec[3][:-1]
        self.assertFalse(E.cpu_dump_split(dec, logged_for(dec), RANKS)["verdict"])
        dec = decisions(CPUS)
        for x in dec[0]:
            x["decided"] = 0
        for r in range(1, RANKS):
            for x, y in zip(dec[r], dec[0]):
                x["decided"] = 0
        self.assertIn("root's own", E.cpu_dump_split(dec, [("DD0000", 0)], RANKS)["why"])


def write_decisions(d, dec):
    for r, rows in dec.items():
        with open(os.path.join(d, f"t1cpu.{r:04d}.txt"), "w") as f:
            for x in rows:
                f.write(f"CPUDUMP {x['cycle']} {x['own']} {x['decided']} {x['cpu']!r} "
                        f"{x['last']!r} {x['stop']!r}\n")


class FakeH5:
    files = {}

    class File:
        def __init__(self, path, mode="r"):
            if path not in FakeH5.files:
                raise OSError(path)
            self.groups = FakeH5.files[path]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def __getitem__(self, k):
            if k not in self.groups:
                raise KeyError(k)
            return k


def write_dump(d, name, cycle, ranks=RANKS, skip_rank=None):
    """A dump with one root tile per rank: the hierarchy and each rank's file and group."""
    os.makedirs(os.path.join(d, name), exist_ok=True)
    p = os.path.join(d, name, name)
    with open(p, "w") as f:
        f.write(f"InitialCycleNumber = {cycle}\n")
    blocks = []
    for r in range(ranks):
        gid = r + 1
        fname = f"{name}.cpu{r:04d}"
        blocks.append("\n".join([f"Grid = {gid}", f"Task = {r}", "GridDimension = 14 14 14",
                                 "GridStartIndex = 3 3 3", "GridEndIndex = 10 10 10",
                                 f"GridLeftEdge = {0.5 * (r % 2)} {0.5 * (r // 2 % 2)} {0.5 * (r // 4)}",
                                 "GridRightEdge = 1 1 1", f"BaryonFileName = ./{name}/{fname}",
                                 "NumberOfParticles = 0"]))
        if r != skip_rank:
            FakeH5.files[os.path.join(d, name, fname)] = {f"Grid{gid:08d}"}
    with open(p + ".hierarchy", "w") as f:
        f.write("\n\n".join(blocks) + "\n")
    return p


class Inventory(unittest.TestCase):
    def test_every_rank_part_is_found_or_missed(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_dump(d, "DD0001", 39)
            self.assertTrue(rt.dump_inventory(p, FakeH5, RANKS)["verdict"])
            q = write_dump(d, "DD0002", 40, skip_rank=6)
            r = rt.dump_inventory(q, FakeH5, RANKS)
            self.assertFalse(r["verdict"])
            self.assertIn("grid 7", r["bad"][0])
            self.assertEqual(rt.dump_inventory(p, FakeH5, RANKS + 1)["ranks_missing"], [8])


class Wired(unittest.TestCase):
    def run_dirs(self, out, dec, reload_to=None):
        d = runmod.run_dir("cpu_dump_split", "diag", 8)
        rd = runmod.run_dir("cpu_dump_split", "diag", 8, "-reload")
        os.makedirs(d)
        os.makedirs(rd)
        write_decisions(d, dec)
        with open(os.path.join(d, "enzo.log"), "w") as f:
            f.write("Stopping on CPU time limit.\n")
        with open(os.path.join(d, "OutputLog"), "w") as log:
            for name, c in logged_for(dec):
                write_dump(d, name, c)
                log.write(f"DATASET WRITTEN ./{name}/{name} {c:8d} 0.5 0 1\n")
        last = logged_for(dec)[-1][1]
        with open(os.path.join(rd, "OutputLog"), "w") as log:
            c = last + 2 if reload_to is None else reload_to
            write_dump(rd, "DD0003", c)
            log.write(f"DATASET WRITTEN ./DD0003/DD0003 {c:8d} 0.6 0 1\n")
        ok = {"returncode": 0, "timed_out": False}
        return [{"problem": "cpu_dump_split", "build": "diag", "ranks": 8, "tag": "", "run": ok},
                {"problem": "cpu_dump_split", "build": "diag", "ranks": 8, "tag": "-reload",
                 "run": ok, "reload_cycle": last}]

    def test_the_judge_reads_logs_dumps_and_the_reload(self):
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out):
            runs = self.run_dirs(out, decisions(CPUS))
            r = stages.judge_cpu_split(runs, h5py=FakeH5)
            self.assertTrue(r["verdict"], r)
            self.assertTrue(r["reload"]["ok"] and r["inventory_ok"] and r["stopped_on_cpu"])

    def test_a_short_reload_fails(self):
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out):
            runs = self.run_dirs(out, decisions(CPUS), reload_to=41)
            r = stages.judge_cpu_split(runs, h5py=FakeH5)
            self.assertFalse(r["verdict"])
            self.assertFalse(r["reload"]["ok"])

    def test_the_reload_leg_is_planned_and_run_from_the_last_dump(self):
        runs = [x for x in runmod.plan_runs("A") if x[0] == "cpu_dump_split"]
        self.assertEqual([(x[3], x[5]) for x in runs], [("", None), ("-reload", "reload")])
        self.assertEqual(problems.TIMEOUT_S["cpu_dump_split"], 900)
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out):
            d = runmod.run_dir("cpu_dump_split", "diag", 8)
            os.makedirs(d)
            with open(os.path.join(d, "OutputLog"), "w") as log:
                write_dump(d, "DD0002", 40)
                log.write("DATASET WRITTEN ./DD0002/DD0002       40 0.5 0 1\n")
            seen = {}

            def execute(argv, cwd, log, timeout):
                seen.update(argv=argv, timeout=timeout)
                return {"returncode": 0, "timed_out": False}
            with mock.patch.object(runmod, "execute", execute):
                rec = stages.run_one("cpu_dump_split", "diag", 8, "-reload", None, "reload",
                                     None, out)
            self.assertEqual(rec["reload_cycle"], 40)
            self.assertEqual(seen["timeout"], 900)
            resumed = seen["argv"][-1]
            self.assertEqual(collect.param_value(resumed, "StopCycle"), "42")
            self.assertEqual(collect.param_value(resumed, "StopCPUTime"), "3600")

    def test_decision_logs_parse(self):
        with tempfile.TemporaryDirectory() as d:
            write_decisions(d, decisions(CPUS))
            rows = collect.cpu_decisions(d, RANKS)
            self.assertEqual(len(rows), RANKS)
            self.assertEqual(rows[1][0]["cycle"], 0)
            with open(os.path.join(d, "t1cpu.0003.txt"), "a") as f:
                f.write("CPUDUMP 1 2\n")
            with self.assertRaises(ValueError):
                collect.cpu_decisions(d, RANKS)
            write_decisions(d, decisions(CPUS))
            os.remove(os.path.join(d, "t1cpu.0005.txt"))
            with self.assertRaises(OSError):
                collect.cpu_decisions(d, RANKS)


if __name__ == "__main__":
    unittest.main()
