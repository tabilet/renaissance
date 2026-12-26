"""Fake Enzo and fake reducer and reference passes, for the driver's tests (prep plan §3.5).
Each can be told to fail in the ways T2 tests for real."""
import os
import shutil

import numpy as np

from experiments.stg04_3d.common.keys import DumpKey
from experiments.stg04_3d.driver import dumps


class EnzoCrash(RuntimeError):
    def __init__(self, msg, hours=0.0):
        super().__init__(msg)
        self.hours = hours                      # work done before the crash, still elapsed


class WatcherStop(RuntimeError):
    def __init__(self, reason, hours):
        super().__init__(reason)
        self.reason, self.hours = reason, hours


class ProcessKilled(RuntimeError):
    pass


class DriverDied(RuntimeError):
    """The driver's own process dies (host reboot, kill): nothing is cleaned up."""


class FakeEnzo:
    """Writes one stand-in dump per chunk. crash_on: chunk indices (counting every chunk
    started) at which it is killed mid-chunk, leaving a partial dump. die_on: chunk indices at
    which the driver's process dies mid-chunk. A chunk is given the remaining time budget
    (StopCPUTime) and a monitor called every 30 s of its run; a chunk longer than the budget
    stops at the budget without writing its dump."""

    def __init__(self, root, hours_per_chunk=1.0, crash_on=(), seed=0, flagged=(1, 3), corrupt_on=None,
                 die_on=(), hours_for=None):
        self.root, self.hours, self.crash_on = root, hours_per_chunk, set(crash_on)
        self.corrupt_on = dict(corrupt_on or {})     # chunk index -> injector(path)
        self.die_on = set(die_on)
        self.hours_for = hours_for                   # optional: chunk index -> hours
        self.started = 0
        self.seed, self.flagged = seed, flagged

    def key(self, save):
        return DumpKey(save.t_myr, int(round(save.t_myr * 100)))

    def path(self, save):
        k = self.key(save)
        return os.path.join(self.root, f"dump_{save.kind}_t{k.time!r}_c{k.cycle}")

    def write(self, save, finish=True):
        rng = np.random.default_rng([self.seed, int(round(save.t_myr * 1e4))])
        grids = {0: dumps.make_grid(rng, flagged=self.flagged), 1: dumps.make_grid(rng, id0=100)}
        return dumps.write_dump(self.path(save), grids, self.key(save), finish)

    def run_chunk(self, start_save, save, monitor=None, budget_h=float("inf")):
        i = self.started
        self.started += 1
        hours = self.hours_for(i) if self.hours_for else self.hours
        run_h = min(hours, budget_h)
        t = 0.0
        while monitor is not None and t + 30.0 <= run_h * 3600:
            t += 30.0
            why = monitor(t)
            if why:
                self.write(save, finish=False)
                raise WatcherStop(why, t / 3600)
        if i in self.die_on:
            self.write(save, finish=False)
            raise DriverDied(f"driver process died in chunk {i}")
        if i in self.crash_on:
            self.write(save, finish=False)          # partial output from the killed chunk
            raise EnzoCrash(f"killed in chunk {i}", hours=0.5 * run_h)
        if hours > budget_h:
            return run_h, False                     # StopCPUTime reached: no dump
        self.write(save)
        if i in self.corrupt_on:
            self.corrupt_on[i](self.path(save))
        return run_h, True


class FakeDisk:
    """One volume, measured rather than credited: free space is the capacity less the bytes
    actually under root (scaled so that one stand-in dump is about gb_per_dump GB), less space
    held by unlinked files still open, less other users. Hooks: hold_open(path) keeps a
    deleted path's space in use until close_all(); delay(path, n) releases it only after n more
    observations; compete(gb) is another process taking space."""

    def __init__(self, root, capacity_gb=1000.0, gb_per_byte=None):
        # root: one directory or a list; the fake volume holds the dumps (run directory and
        # evidence). The drivers' small JSON records are left out: scaled by the dump
        # calibration they would weigh as much as a dump, an artefact of the stand-in.
        self.roots = [root] if isinstance(root, str) else list(root)
        self.capacity_gb = capacity_gb
        self.gb_per_byte = gb_per_byte
        self.others_gb = 0.0
        self.open_gb = 0.0
        self.delayed = []                         # [gb, observations left]
        self.hold, self.delay_n = set(), {}
        self.on_delete = None                     # optional callable(path), e.g. compete

    def _bytes(self, path):
        if os.path.isfile(path):
            return os.path.getsize(path)
        total = 0
        for d, _, fs in os.walk(path):
            total += sum(os.path.getsize(os.path.join(d, f)) for f in fs)
        return total

    def scale(self, nbytes):
        if self.gb_per_byte is None:
            raise RuntimeError("calibrate first")
        return nbytes * self.gb_per_byte

    def calibrate(self, dump_path, gb_per_dump):
        self.gb_per_byte = gb_per_dump / self._bytes(dump_path)

    def allocated_gb(self, path):
        return self.scale(self._bytes(path)) if os.path.exists(path) else 0.0

    def free_gb(self):
        for d in self.delayed:
            d[1] -= 1
        released = [d for d in self.delayed if d[1] <= 0]
        self.delayed = [d for d in self.delayed if d[1] > 0]
        del released
        used = sum(self.scale(self._bytes(r)) for r in self.roots if os.path.exists(r))
        pending = sum(d[0] for d in self.delayed)
        return self.capacity_gb - used - self.others_gb - self.open_gb - pending

    def hold_open(self, path):
        self.hold.add(path)

    def delay(self, path, n):
        self.delay_n[path] = n

    def compete(self, gb):
        self.others_gb += gb

    def delete(self, path):
        gb = self.allocated_gb(path)
        shutil.rmtree(path)
        if path in self.hold:
            self.open_gb += gb
        elif path in self.delay_n:
            self.delayed.append([gb, self.delay_n.pop(path)])
        if self.on_delete:
            self.on_delete(path)

    def close_all(self):
        self.open_gb = 0.0

    @classmethod
    def for_stand_in(cls, root, capacity_gb=1000.0, gb_per_dump=1.0):
        """Calibrated so that one FakeEnzo dump is gb_per_dump GB."""
        import tempfile
        from experiments.stg04_3d.common.grid import Save
        d = tempfile.mkdtemp()
        try:
            p = FakeEnzo(d).write(Save(1.0, "transient", 1))
            disk = cls(root, capacity_gb)
            disk.calibrate(p, gb_per_dump)
        finally:
            shutil.rmtree(d)
        return disk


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


def io_error_delete(path):
    raise OSError(5, "Input/output error", path)
