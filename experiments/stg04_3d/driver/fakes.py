"""Fake Enzo and fake reducer and reference passes, for the driver's tests (prep plan §3.5).
Each can be told to fail in the ways T2 tests for real."""
import os

import numpy as np

from experiments.stg04_3d.common.keys import DumpKey
from experiments.stg04_3d.driver import dumps


class EnzoCrash(RuntimeError):
    pass


class ProcessKilled(RuntimeError):
    pass


class FakeEnzo:
    """Writes one stand-in dump per chunk. crash_on: chunk indices (counting every chunk
    started) at which it is killed mid-chunk, leaving a partial dump."""

    def __init__(self, root, hours_per_chunk=1.0, crash_on=(), seed=0, flagged=(1, 3), corrupt_on=None):
        self.root, self.hours, self.crash_on = root, hours_per_chunk, set(crash_on)
        self.corrupt_on = dict(corrupt_on or {})     # chunk index -> injector(path)
        self.started = 0
        self.seed, self.flagged = seed, flagged

    def path(self, save):
        return os.path.join(self.root, f"dump_{save.kind}_{save.t_myr:.4f}")

    def key(self, save):
        return DumpKey(round(save.t_myr, 6), int(round(save.t_myr * 100)))

    def write(self, save, finish=True):
        rng = np.random.default_rng([self.seed, int(round(save.t_myr * 1e4))])
        grids = {0: dumps.make_grid(rng, flagged=self.flagged), 1: dumps.make_grid(rng, id0=100)}
        return dumps.write_dump(self.path(save), grids, self.key(save), finish)

    def run_chunk(self, start_save, save):
        i = self.started
        self.started += 1
        if i in self.crash_on:
            self.write(save, finish=False)          # partial output from the killed chunk
            raise EnzoCrash(f"killed in chunk {i}")
        self.write(save)
        if i in self.corrupt_on:
            self.corrupt_on[i](self.path(save))
        return self.hours


def summarize_dump(path):
    """What a fake pass records for one dump: a few totals per grid, keyed by grid."""
    import json
    with open(os.path.join(path, dumps.HIERARCHY)) as f:
        hier = json.load(f)
    out = {}
    for gid, fs in hier["grids"].items():
        d = np.load(os.path.join(path, fs["density"]))
        m = np.load(os.path.join(path, fs["dm_mass"]))
        fl = np.load(os.path.join(path, fs["tr_flag"]))
        out[f"grid{gid}"] = {"gas_mass": float(d.sum()), "dm_mass": float(m.sum()),
                             "flagged": int(fl.sum())}
    return out


class FakePass:
    """A reducer or reference pass. hours: time per dump. kill_on / stall_on: call indices at
    which it is killed or stalls (never finishes in time). disagree_on: indices at which it
    returns an altered record."""

    def __init__(self, name, hours=0.5, kill_on=(), stall_on=(), disagree_on=(), memory_gb=1.0):
        self.name, self.hours = name, hours
        self.kill_on, self.stall_on, self.disagree_on = set(kill_on), set(stall_on), set(disagree_on)
        self.calls = 0
        self.memory_gb = memory_gb

    def process(self, path):
        i = self.calls
        self.calls += 1
        if i in self.kill_on:
            raise ProcessKilled(f"{self.name} killed on call {i}")
        if i in self.stall_on:
            return None, float("inf")
        rec = summarize_dump(path)
        if i in self.disagree_on:
            first = sorted(rec)[0]
            rec[first] = dict(rec[first], gas_mass=rec[first]["gas_mass"] * 1.01)
        return rec, self.hours


def plain_delete(path):
    import shutil
    shutil.rmtree(path)


def failing_delete(path):
    """A deletion that does not complete: one file is left behind."""
    files = sorted(os.listdir(path))
    for fn in files[1:]:
        os.remove(os.path.join(path, fn))
