"""The multi-rank CPU-time regression (source notes §25, §26) on synthetic logs and dumps: the
decision logs bound to the root's trace, the per-rank dump inventory, the reload leg, and the
judge wired to them."""
import copy
import math
import os
import tempfile
import unittest
from unittest import mock

import numpy as np

from experiments.stg04_3d.t1 import collect, evaluate as E, problems, run as runmod, stages
from experiments.stg04_3d.t1 import roundtrip as rt

RANKS = 8
SKEW = 2.0
STOP = 20.0


def decisions(cpus, stop=STOP, skew=SKEW, broadcast=True):
    """Each rank's own predicate from its skewed clock, and the decision applied (the root's with
    the broadcast, its own without)."""
    out = {r: [] for r in range(RANKS)}
    for k, (cpu, last) in enumerate(cpus):
        root_own = E.cpu_predicate(cpu, last, stop)
        for r in range(RANKS):
            c = cpu if r == 0 else cpu + (skew if r % 2 else -skew)
            own = E.cpu_predicate(c, last, stop)
            out[r].append({"cycle": k, "own": own, "decided": root_own if broadcast else own,
                           "cpu": c, "last": last, "stop": stop})
    return out


CPUS = [(0.0, 0.0)] + [(0.5 * k, 0.5) for k in range(1, 41)]     # stops at cycle 40 (20 s)


def trace_for(dec, stopped=True):
    return {"cycles": [{"cycle": k, "cpu": x["cpu"], "last": x["last"], "stop": x["stop"],
                        "fired": bool(x["decided"])} for k, x in enumerate(dec[0])],
            "stopped_on_cpu": stopped}


def logged_for(dec):
    root = dec[0]
    dd = [x["cycle"] for x in root if x["decided"]]
    return [("DD0000", 0)] + [(f"DD{i + 1:04d}", c) for i, c in enumerate(dd)]


def judge(dec, logged=None, trace=None):
    return E.cpu_dump_split(dec, logged_for(dec) if logged is None else logged, RANKS,
                            trace_for(dec) if trace is None else trace, STOP)


class Judge(unittest.TestCase):
    def test_the_broadcast_run_passes_through_real_splits(self):
        r = judge(decisions(CPUS))
        self.assertTrue(r["verdict"], r)
        self.assertGreater(r["split_root_writes"], 0)
        self.assertGreater(r["split_root_does_not"], 0)
        self.assertEqual(r["decided_cycles"], [39, 40])
        self.assertEqual(r["stopping_cycle"], 40)

    def test_without_the_broadcast_the_ranks_disagree(self):
        r = judge(decisions(CPUS, broadcast=False))
        self.assertFalse(r["verdict"])
        self.assertIn("another decision", r["why"])

    def test_no_real_split_is_inconclusive(self):
        r = judge(decisions(CPUS, skew=0.0))
        self.assertFalse(r["verdict"])
        self.assertIn("inconclusive", r["why"])

    def test_dumps_must_match_the_decisions(self):
        dec = decisions(CPUS)
        logged = logged_for(dec)
        self.assertFalse(judge(dec, logged[:-1])["verdict"])
        self.assertFalse(judge(dec, logged + [("DD0009", 40)])["verdict"])
        self.assertFalse(judge(dec, logged + [("DD0009", 41)])["verdict"])

    def test_a_missing_rank_or_call_fails(self):
        dec = decisions(CPUS)
        del dec[5]
        self.assertIn("missing", judge(dec, logged_for(decisions(CPUS)),
                                       trace_for(decisions(CPUS)))["why"])
        dec = decisions(CPUS)
        dec[3] = dec[3][:-1]
        self.assertIn("rank 3 logged", judge(dec, trace=trace_for(decisions(CPUS)))["why"])

    def test_synchronized_gaps_and_truncation_fail(self):
        full = decisions(CPUS)
        gap = {r: rows[:20] + rows[21:] for r, rows in copy.deepcopy(full).items()}
        self.assertFalse(judge(gap, logged_for(full), trace_for(full))["verdict"])
        gap_trace = trace_for(gap)       # a trace that lost the same call cannot be renumbered
        self.assertIn("numbered", judge(gap, logged_for(full), gap_trace)["why"])
        short = {r: rows[:-5] for r, rows in copy.deepcopy(full).items()}
        self.assertIn("logged", judge(short, logged_for(full), trace_for(full))["why"])
        r = judge(short, logged_for(short), trace_for(short))
        self.assertFalse(r["verdict"])
        self.assertIn("stop", r["why"])

    def test_a_stop_not_at_the_last_call_fails(self):
        over = decisions(CPUS + [(20.5, 0.5)])        # a call after the CPU time was spent
        self.assertIn("not at the last call", judge(over)["why"])
        self.assertIn("did not stop", judge(decisions(CPUS), trace=trace_for(decisions(CPUS),
                                                                            stopped=False))["why"])

    def test_malformed_rows_fail(self):
        cases = [("own", 2, "not 0 or 1"), ("decided", -1, "not 0 or 1"),
                 ("cpu", math.nan, "not finite"), ("last", math.inf, "not finite"),
                 ("last", -0.5, "negative"), ("stop", 21.0, "StopCPUTime")]
        for key, value, why in cases:
            dec = decisions(CPUS)
            dec[4][12][key] = value
            self.assertIn(why, judge(dec, logged_for(decisions(CPUS)),
                                     trace_for(decisions(CPUS)))["why"], key)

    def test_the_clock_and_own_result_must_follow_the_log(self):
        dec = decisions(CPUS)
        dec[2][15]["cpu"] += 0.1
        self.assertIn("does not advance", judge(dec)["why"])
        dec = decisions(CPUS)
        dec[3][36]["own"] = 1 - dec[3][36]["own"]
        self.assertIn("does not follow", judge(dec)["why"])

    def test_the_root_log_is_bound_to_its_trace(self):
        dec = decisions(CPUS)
        tr = trace_for(dec)
        tr["cycles"][10]["cpu"] *= 1.01
        self.assertIn("trace differ", judge(dec, trace=tr)["why"])
        tr = trace_for(dec)
        tr["cycles"][39]["fired"] = False
        self.assertIn("witness", judge(dec, trace=tr)["why"])
        for bad in (21.0, math.nan):
            tr = trace_for(dec)
            tr["cycles"][7]["stop"] = bad
            self.assertIn("trace has StopCPUTime", judge(dec, trace=tr)["why"])
        dec = decisions(CPUS)
        for r in dec:
            for x in dec[r]:
                x["decided"] = 0
        self.assertIn("root's own", judge(dec, [("DD0000", 0)], trace_for(dec))["why"])


def write_decisions(d, dec):
    for r, rows in dec.items():
        with open(os.path.join(d, f"t1cpu.{r:04d}.txt"), "w") as f:
            for x in rows:
                f.write(f"CPUDUMP {x['cycle']} {x['own']} {x['decided']} {x['cpu']!r} "
                        f"{x['last']!r} {x['stop']!r}\n")


def write_log(path, dec, stopped=True):
    """The root's -d lines (stdout) and top-of-cycle lines (stderr) as one log."""
    with open(path, "w") as f:
        for k, x in enumerate(dec[0]):
            if k:
                f.write(f"TopGrid dt = 1e-3     time = {k}    cycle = {k - 1}    z = {100 - k}\n")
            f.write(f"CPUTime-output: Frac = {1 - x['last'] / x['stop']:f}, Current = "
                    f"{x['cpu'] + 0.3:g} ({x['cpu']:g}), Stop = {x['stop']:g}, Last = {x['last']:g}\n")
            if x["decided"]:
                f.write("CPUtime-based output!\n")
        if stopped:
            f.write("Stopping on CPU time limit.\n")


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
            return self.groups[k]


FIELDS = rt.CORE_FIELDS + ("GasEnergy",)
PARTICLES = rt.CORE_PARTICLES + ("particle_type",)
SCHEMA = {"fields": tuple(sorted(FIELDS)), "particles": tuple(sorted(PARTICLES))}


def grid_group(n_particles=0, first_id=0, fields=FIELDS, shape=(14, 14, 14), drop=()):
    g = {f: np.ones(shape) for f in fields}
    if n_particles:
        g["particle_index"] = np.arange(first_id, first_id + n_particles)
        g["particle_type"] = np.ones(n_particles, int)
        g["particle_mass"] = np.full(n_particles, 1e-3)
        for a in "xyz":
            g[f"particle_position_{a}"] = np.full(n_particles, 0.25)
            g[f"particle_velocity_{a}"] = np.zeros(n_particles)
    for k in drop:
        del g[k]
    return g


def write_dump(d, name, cycle, ranks=RANKS, skip_rank=None, group=None, file_stem=None,
               ids=None, header_cycle=None):
    """A dump with one root tile per rank: the hierarchy and each rank's file and group, two
    particles a grid. `group(r)` may replace a rank's group; `file_stem` the files' stem."""
    os.makedirs(os.path.join(d, name), exist_ok=True)
    p = os.path.join(d, name, name)
    with open(p, "w") as f:
        f.write(f"InitialCycleNumber = {cycle if header_cycle is None else header_cycle}\n")
    blocks = []
    stem = file_stem or name
    for r in range(ranks):
        gid = r + 1 if ids is None else ids[r]
        fname = f"{stem}.cpu{r:04d}"
        blocks.append("\n".join([f"Grid = {gid}", f"Task = {r}", "GridDimension = 14 14 14",
                                 "GridStartIndex = 3 3 3", "GridEndIndex = 10 10 10",
                                 f"GridLeftEdge = {0.5 * (r % 2)} {0.5 * (r // 2 % 2)} {0.5 * (r // 4)}",
                                 "GridRightEdge = 1 1 1", f"BaryonFileName = ./{name}/{fname}",
                                 "NumberOfParticles = 2"]))
        if r != skip_rank:
            grp = group(r) if group else None
            grp = grid_group(2, 2 * r) if grp is None else grp
            FakeH5.files[os.path.join(d, name, fname)] = {f"Grid{gid:08d}": grp}
    with open(p + ".hierarchy", "w") as f:
        f.write("\n\n".join(blocks) + "\n")
    return p


class Inventory(unittest.TestCase):
    def check(self, **kw):
        with tempfile.TemporaryDirectory() as d:
            ranks = kw.pop("ranks", RANKS)
            cycle = kw.pop("cycle", 40)
            return rt.dump_inventory(write_dump(d, "DD0002", 40, **kw), FakeH5, ranks, SCHEMA,
                                     cycle=cycle)

    def test_a_complete_dump_passes(self):
        r = self.check()
        self.assertTrue(r["verdict"], r)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rt.grid_datasets(write_dump(d, "DD0000", 0), FakeH5), SCHEMA)

    def test_the_header_cycle_and_every_particle_dataset_are_required(self):
        self.assertIn("parameter file says cycle 41", self.check(header_cycle=41)["why"])
        for k in ("particle_velocity_y", "particle_mass", "particle_type"):
            r = self.check(group=lambda r: grid_group(2, 2 * r, drop=(k,)) if r == 3 else None)
            self.assertFalse(r["verdict"], k)
            self.assertIn("grid 4", r["bad"][0])
        floaty = grid_group(2, 6)
        floaty["particle_index"] = floaty["particle_index"].astype(float)
        self.assertFalse(self.check(group=lambda r: floaty if r == 3 else None)["verdict"])
        two_d = grid_group(2, 6)
        two_d["particle_mass"] = two_d["particle_mass"].reshape(2, 1)
        self.assertFalse(self.check(group=lambda r: two_d if r == 3 else None)["verdict"])

    def test_missing_and_incomplete_parts_fail(self):
        self.assertIn("grid 7", self.check(skip_rank=6)["bad"][0])
        self.assertEqual(self.check(ranks=RANKS + 1)["ranks_missing"], [8])
        empty = self.check(group=lambda r: {} if r == 3 else None)
        self.assertIn("grid 4", empty["bad"][0])
        self.assertFalse(self.check(file_stem="DD0001")["verdict"])
        self.assertFalse(self.check(ids=[1, 2, 3, 3, 5, 6, 7, 8])["verdict"])
        self.assertFalse(self.check(group=lambda r: grid_group(2, 0) if r == 5 else None)["verdict"])
        self.assertFalse(self.check(group=lambda r: grid_group(2, 2 * r, shape=(8, 8, 9))
                                    if r == 1 else None)["verdict"])
        bad = grid_group(2, 2)
        bad["Density"][5, 5, 5] = math.nan
        self.assertFalse(self.check(group=lambda r: bad if r == 1 else None)["verdict"])
        self.assertFalse(self.check(group=lambda r: grid_group(1, 2 * r) if r == 2 else None)["verdict"])

    def test_a_schema_without_the_core_fields_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_dump(d, "DD0002", 40)
            self.assertFalse(rt.dump_inventory(p, FakeH5, RANKS, {"fields": ("Density",),
                                                                  "particles": PARTICLES})["verdict"])
            self.assertFalse(rt.dump_inventory(p, FakeH5, RANKS, {"fields": FIELDS, "particles":
                                                                  ("particle_index",)})["verdict"])


class Wired(unittest.TestCase):
    def run_dirs(self, out, dec, reload_cycles=None, reload_group=None, stopped_on_cycle=True,
                 source=None, reload_header=None, finished=None, reload_finished=None,
                 base_header=None, duplicate=False):
        d = runmod.run_dir("cpu_dump_split", "diag", 8)
        rd = runmod.run_dir("cpu_dump_split", "diag", 8, "-reload")
        os.makedirs(d)
        os.makedirs(rd)
        write_decisions(d, dec)
        write_log(os.path.join(d, "enzo.log"), dec)
        paths = []
        with open(os.path.join(d, "OutputLog"), "w") as log:
            for name, c in logged_for(dec):
                paths.append(write_dump(d, name, c, header_cycle=(base_header or {}).get(name)))
                log.write(f"DATASET WRITTEN ./{name}/{name} {c:8d} 0.5 0 1\n")
            if duplicate:
                log.write(f"DATASET WRITTEN ./{name}/{name} {c:8d} 0.5 0 1\n")
        last = logged_for(dec)[-1][1]
        with open(os.path.join(d, "RunFinished"), "w") as f:
            f.write(f"Finished on cycle {last if finished is None else finished}\n")
        with open(os.path.join(rd, "RunFinished"), "w") as f:
            f.write(f"Finished on cycle {last + 2 if reload_finished is None else reload_finished}\n")
        with open(os.path.join(rd, "enzo.log"), "w") as f:
            f.write("Stopping on top grid cycle limit.\n" if stopped_on_cycle else "\n")
        with open(os.path.join(rd, "OutputLog"), "w") as log:
            for i, c in enumerate(reload_cycles or [last + 2]):
                name = f"DD{3 + i:04d}"
                write_dump(rd, name, c, group=reload_group, header_cycle=reload_header)
                log.write(f"DATASET WRITTEN ./{name}/{name} {c:8d} 0.6 0 1\n")
        ok = {"returncode": 0, "timed_out": False}
        return [{"problem": "cpu_dump_split", "build": "diag", "ranks": 8, "tag": "", "run": ok},
                {"problem": "cpu_dump_split", "build": "diag", "ranks": 8, "tag": "-reload",
                 "run": ok, "reload_cycle": last,
                 "resumed_from": paths[-1] if source is None else paths[source]}]

    def judged(self, **kw):
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out), \
                mock.patch.object(problems, "enzo_params",
                                  lambda *a, **k: {"StopCPUTime": "20"}):
            return stages.judge_cpu_split(self.run_dirs(out, decisions(CPUS), **kw), h5py=FakeH5)

    def test_the_judge_reads_logs_dumps_and_the_reload(self):
        r = self.judged()
        self.assertTrue(r["verdict"], r)
        self.assertTrue(r["reload"]["ok"] and r["inventory_ok"] and r["stopped_on_cpu"])
        self.assertEqual(r["schema"], SCHEMA)
        self.assertEqual(r["finished_cycle"], 40)

    def test_a_reload_that_is_short_long_empty_or_from_another_dump_fails(self):
        c = CPUS.__len__() - 1
        for kw in ({"reload_cycles": [c + 1]}, {"reload_cycles": [c + 2, c + 3]},
                   {"reload_group": lambda r: {} if r == 0 else None},
                   {"stopped_on_cycle": False}, {"source": -2}, {"reload_header": c + 5},
                   {"reload_finished": c + 3},
                   {"reload_group": lambda r: grid_group(2, 2 * r, drop=("particle_mass",))
                    if r == 6 else None}):
            r = self.judged(**kw)
            self.assertFalse(r["verdict"], kw)
            self.assertFalse(r["reload"]["ok"], kw)

    def test_the_base_leg_is_bound_to_its_own_files(self):
        self.assertFalse(self.judged(finished=39)["verdict"])
        r = self.judged(base_header={"DD0001": 37})
        self.assertFalse(r["verdict"])
        self.assertIn("DD0001", r["inventory"])
        self.assertIn("twice", self.judged(duplicate=True)["why"])

    def test_the_run_is_debugged_and_its_record_names_the_patches(self):
        self.assertIn("cpu_dump_split", problems.ENZO_DEBUG)
        self.assertIn("-d", " ".join(map(str, runmod.run_commands("cpu_dump_split", "diag", 8))))
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out), \
                mock.patch.object(runmod, "cap") as cap, \
                mock.patch.object(stages, "run_stage", lambda *a: {"stage": "A"}), \
                mock.patch.object(runmod, "preflight_check", lambda s, c: {"ok": True, "problems": []}), \
                mock.patch.object(runmod, "camb_record_check", lambda p, c: []), \
                mock.patch.object(runmod, "mpi_witness", lambda s, r: None):
            cap.return_value.remaining_s.return_value = 100
            cap.return_value.bounded.side_effect = lambda what, fn, *a, **k: fn(*a, **k)
            with mock.patch.object(stages, "binding", lambda: {"b": 1}):
                runmod.write_attempt({"b": 1}, {"x_h2": None, "camb_path": None,
                                                "camb_sha256": None})
                with mock.patch("sys.stdout"):
                    runmod.main(["stageA", "--execute"])
            import json
            with open(os.path.join(out, "record-stageA.json")) as f:
                rec = json.load(f)
        self.assertEqual(rec["patch_sha256"],
                         {os.path.basename(runmod.PATCH): runmod.PATCH_SHA256,
                          os.path.basename(runmod.DIAG_PATCH): runmod.DIAG_SHA256,
                          os.path.basename(runmod.ORDER_PATCH): runmod.ORDER_SHA256})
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
