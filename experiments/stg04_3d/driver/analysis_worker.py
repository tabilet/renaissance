"""Overlap step 2b-1: the gated analysis worker and the parent's use of it.

The worker program (`python -m experiments.stg04_3d.driver.analysis_worker <spec>`) does its
scientific work only after `worker.gate()` has returned, the first thing it does: it then checks
the spec against its own record (key and save), builds the pair processor from the spec's
factory, runs `make` for exactly the spec's save, try, seal and predecessors, and exits 0; a
failed make exits 1; a spec, record or factory it cannot use exits 2, before any make. It writes only the
try's attempt-scoped files (step 1): candidates, comparison, manifest. It never publishes.

`WorkerAnalysis` is the parent's side, used by the segment-2 runner in place of the in-process
`PairProcessor.run`:

- `clear(charge, try_of)` before any launch, adoption, release or success: no open worker record,
  or one that reconciles (nothing of it can run) and is bound to a journaled try of its own save;
  its fixed charge is debited under the try's key in the run's keyed ledger (a key already
  charged is not charged again), then the record is settled and closed. Anything unresolved, or a
  record that names no journaled try of its save, pauses.
- `run(i, path, seal, prev, attempt, authenticate, started)` refuses with no time left on the
  budget, writes the spec, begins the record from the try's own start, spawns the gated worker,
  waits for it, and reaps it at its absolute deadline; once the record reconciles (ended), it
  raises PairFailed for a worker that failed or ran out of time, and otherwise publishes in the
  parent with every check made again (step 1). An unresolved record pauses (chain.StopRun).
- `release(key)` after the runner has charged the try under `key`: settle and close the record.

In 2b-1 the worker runs while the parent waits; 2b-2 runs it beside the next Enzo chunk.

Written here, run only on yixin after Peter approves the sheet that uses it."""
import importlib
import json
import os
import sys
import time

from experiments.stg04_3d.driver import worker as w

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SPEC_FIELDS = {"key", "save", "path", "seal", "prev", "factory", "factory_args"}
OK, FAILED, BROKEN = 0, 1, 2


def _spec_problems(spec):
    if not isinstance(spec, dict) or set(spec) != SPEC_FIELDS:
        return ["fields"]
    p = []
    m = w._KEY.match(spec["key"]) if isinstance(spec["key"], str) else None
    if m is None or spec["save"] != int(m.group(1)):
        p.append("key or save")
    if not (isinstance(spec["path"], str) and isinstance(spec["seal"], str)):
        p.append("path or seal")
    if not (isinstance(spec["factory"], str) and spec["factory"].count(":") == 1
            and isinstance(spec["factory_args"], dict)):
        p.append("factory")
    return p


def main(argv):
    w.gate()                                   # no work at all before this returns
    try:
        with open(argv[1]) as f:
            spec = json.load(f)
        if _spec_problems(spec):
            return BROKEN
        rec = json.load(open(os.environ[w.RECORD_ENV]))
        if rec.get("key") != spec["key"] or rec.get("save") != spec["save"]:
            return BROKEN                      # the spec is not this record's try
        mod, fn = spec["factory"].split(":")
        proc, authenticate = getattr(importlib.import_module(mod), fn)(**spec["factory_args"])
    except Exception:
        return BROKEN
    try:
        proc.make(spec["save"], spec["path"], spec["seal"], spec["prev"], attempt=spec["key"],
                  authenticate=authenticate)
    except Exception:                          # the try's own failure; its files stay as evidence
        return FAILED
    return OK


def _atomic_json(path, obj):
    w._atomic_json(path, obj)


class WorkerAnalysis:
    def __init__(self, processor, owner, factory, factory_args, remaining_s, clock=time.time,
                 poll_s=0.2, sleep=time.sleep, python=sys.executable, cwd=REPO):
        self.processor, self.owner = processor, owner
        self.factory, self.factory_args = factory, dict(factory_args)
        self.remaining_s, self.clock, self.poll_s, self.sleep = remaining_s, clock, poll_s, sleep
        self.python, self.cwd = python, cwd
        self.specs = os.path.join(owner.root, "worker-specs")

    def _pause(self, why):
        from experiments.stg04_3d.driver import chain
        raise chain.StopRun(why)

    def clear(self, charge, try_of):
        """See the module notes. try_of(key) -> the journaled try dict with its save, or None."""
        got = self.owner.reconcile()           # raises StopRun while anything may run
        if got is None:
            return None
        found = try_of(got["key"])
        if found is None or found[0] != got["save"]:
            self._pause(f"the worker record of {got['key']} names no journaled try of save {got['save']}")
        if charge is not None:
            charge(got["charge_s"], got["key"])   # keyed: a try already charged is not charged again
        self.owner.settle(got["key"])
        if not self.owner.close():
            self._pause(f"the worker record of {got['key']} could not be closed")
        return got

    def run(self, i, path, seal, prev, attempt, authenticate=None, started=None):
        from experiments.stg04_3d.driver import processing as pr
        left = self.remaining_s() if self.remaining_s is not None else w.DAY_S
        if left <= 0:
            self._pause("no time left on the run's budget for the analysis worker")
        rec = self.owner.begin(attempt, i, left, started=started)
        os.makedirs(self.specs, exist_ok=True)
        spec = os.path.join(self.specs, attempt + ".json")
        _atomic_json(spec, {"key": attempt, "save": i, "path": path, "seal": seal, "prev": prev,
                            "factory": self.factory, "factory_args": self.factory_args})
        try:
            p = self.owner.spawn([self.python, "-m", "experiments.stg04_3d.driver.analysis_worker", spec],
                                 cwd=self.cwd)
        except RuntimeError as e:              # refused before anything was asked for
            self.owner.reconcile()
            raise pr.PairFailed(f"the analysis worker of {attempt} was not started: {e}") from e
        timed_out = False
        while p.poll() is None:
            if self.owner.expired():
                timed_out = True
                self.owner.reap()
                break
            self.sleep(self.poll_s)
        try:
            p.wait(timeout=max(1.0, self.owner.grace_s))
        except Exception:
            pass
        self.owner.reconcile()                 # StopRun while anything of it may still run
        if timed_out:
            raise pr.PairFailed(f"the analysis worker of {attempt} ran past its deadline")
        if p.returncode != OK:
            raise pr.PairFailed(f"the analysis worker of {attempt} exited with {p.returncode}")
        return self.processor.publish(i, path, seal, prev, attempt, authenticate=authenticate)

    def release(self, key):
        rec = self.owner.record()
        if rec is None:
            return
        if rec["key"] != key:
            self._pause(f"the open worker record is {rec['key']}, not {key}")
        if rec["state"] not in ("ended", "settled"):
            self.owner.reconcile()
        self.owner.settle(key)
        if not self.owner.close():
            self._pause(f"the worker record of {key} could not be closed")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
