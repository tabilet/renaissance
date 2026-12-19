"""The segment-2 chunk driver (plan sections 2 and 3), written against the stand-ins in
fakes.py so that every T2 driver and failure case can be run here. On yixin the same logic
drives Enzo, the reducer and the reference pass through thin adapters (phase E).

Order of a step, with dump j-1 just written and verified:
  conditions 2 and 3 for the transient dump before it (processed, agreeing, deleted and
  confirmed unless the deletion gate holds it), condition 4 (space for the next write), then
  the chunk to save j runs while dump j-1 is processed, then dump j is verified (condition 1).
Any failed check pauses the driver, keeps every file involved and retries that check once;
a second failure of the check, an Enzo crash or a watcher stop is a failure. One failure
retry from the last verified dump is allowed; a second failure ends the run. Stop rules, in
order: endpoint reached, second failure, 7 days elapsed.
"""
import os
import shutil
from dataclasses import dataclass, field

from experiments.stg04_3d.common.compare import compare
from experiments.stg04_3d.driver import dumps, gates, watcher
from experiments.stg04_3d.driver.fakes import EnzoCrash, ProcessKilled
from experiments.stg04_3d.driver.store import Divergence, Interrupted, RecordStore

MAX_DAYS = 7.0
PROCESS_TIMEOUT_H = 24.0          # a pass that has not finished by then counts as failed


class CheckFailed(RuntimeError):
    pass


class Failure(RuntimeError):
    pass


class StopRun(RuntimeError):
    pass


@dataclass
class Config:
    mode: str = dumps.MODE_WRITE_TIME
    t2_full_cadence_passed: bool = True
    replay_passed: bool = True
    waiver: gates.Waiver = None
    dump_gb: float = 1.0
    retained_gb: float = 1.0
    free_gb: float = 1000.0
    ram_gb: float = 64.0
    verify_hours: float = 0.1
    max_days: float = MAX_DAYS
    tolerances: dict = None
    check_times: tuple = ()           # T2: transient dumps kept native for the reference check


@dataclass
class Result:
    status: str                       # "endpoint reached", "second failure", "7 days elapsed", ...
    events: list = field(default_factory=list)
    failures: int = 0
    elapsed_h: float = 0.0
    deleted: list = field(default_factory=list)
    held: list = field(default_factory=list)
    retained: list = field(default_factory=list)
    not_reached: list = field(default_factory=list)
    max_transient_on_disk: int = 0
    stall_h: float = 0.0


class Driver:
    def __init__(self, saves, workdir, enzo, reducer, reference, cfg=None, delete=None,
                 loader=dumps.restart_load, memory_probe=None):
        self.saves, self.workdir = list(saves), workdir
        self.enzo, self.reducer, self.reference = enzo, reducer, reference
        self.cfg = cfg or Config()
        self.delete = delete or (lambda p: shutil.rmtree(p))
        self.loader = loader
        self.memory_probe = memory_probe
        self.store_red = RecordStore(os.path.join(workdir, "reducer"))
        self.store_ref = RecordStore(os.path.join(workdir, "reference"))
        self.evidence = os.path.join(workdir, "evidence")
        os.makedirs(self.evidence, exist_ok=True)
        self.res = Result("running")
        self.free_gb = self.cfg.free_gb
        self.on_disk = {}                 # path -> (save, gb)
        self.state = {}                   # path -> {"verified", "processed", "agree"}

    # ----------------------------------------------------------------- utilities
    def log(self, *e):
        self.res.events.append(e)

    def _elapse(self, h):
        self.res.elapsed_h += h
        if self.res.elapsed_h > 24 * self.cfg.max_days:
            raise StopRun("7 days elapsed")

    def check(self, name, fn):
        """One rule: pause, keep files, retry the check once; a second miss is a failure."""
        try:
            fn()
            return
        except CheckFailed as e:
            self.log("pause", name, str(e))
        try:
            fn()
            self.log("resume", name)
        except CheckFailed as e:
            raise Failure(f"{name}: {e}")

    def _transients(self):
        return sum(1 for s, _ in self.on_disk.values() if s.kind == "transient")

    def _reserved_unwritten(self, j):
        return sum(self.cfg.retained_gb for s in self.saves[j:] if s.kind in gates.RETAINED_KINDS)

    # --------------------------------------------------------------- the checks
    def _verify(self, save):
        path = self.enzo.path(save)

        def run():
            v = dumps.verify(path, self.cfg.mode, self.loader)
            if not v.ok:
                raise CheckFailed(f"verification step {v.step}: {v.reason}")
            self.state[path]["verified"] = True
        self._elapse(self.cfg.verify_hours)
        self.check(f"verify {save.kind} {save.t_myr:.3f}", run)

    def _process(self, save):
        """Reducer and reference on one dump, committed durably, then compared both ways.
        Returns the hours the slower pass took."""
        path = self.enzo.path(save)
        name = f"{save.kind}_{save.t_myr:.4f}"
        hours = [0.0]

        def one(p, store):
            try:
                rec, h = p.process(path)
            except ProcessKilled as e:
                raise CheckFailed(str(e))
            if rec is None or h > PROCESS_TIMEOUT_H:
                raise CheckFailed(f"{p.name} did not finish")
            try:
                store.commit(name, rec)
            except Interrupted as e:
                redo = store.recover()
                self.log("commit interrupted", p.name, str(e), sorted(redo))
                raise CheckFailed(f"{p.name} commit interrupted at {e}")
            except Divergence:
                self.log("divergence", p.name, name)
                raise CheckFailed(f"{p.name} record differs from the stored one; both kept")
            hours[0] = max(hours[0], h)

        def run():
            # always rerun both passes: a repeat with identical records changes nothing,
            # a repeat with different records is a divergence (both kept)
            one(self.reducer, self.store_red)
            one(self.reference, self.store_ref)
            c = compare(self.store_red.read(name), self.store_ref.read(name),
                        tolerances=self.cfg.tolerances)
            if not c.agree:
                raise CheckFailed(f"reducer and reference disagree on {name}")
            self.state[path]["processed"] = True
            self.state[path]["agree"] = True

        def retry_disagreement():
            # a disagreement is retried once by recomputing both records from the dump;
            # the first pair is kept as evidence
            if self.store_red.exists(name) and self.store_ref.exists(name):
                c = compare(self.store_red.read(name), self.store_ref.read(name),
                            tolerances=self.cfg.tolerances)
                if not c.agree:
                    for store in (self.store_red, self.store_ref):
                        for ext in (".json", ".sha256"):
                            src = os.path.join(store.root, name + ext)
                            if os.path.exists(src):
                                shutil.move(src, os.path.join(store.root, "evidence", name + ext))
            run()

        first = [True]

        def attempt():
            if first[0]:
                first[0] = False
                run()
            else:
                retry_disagreement()
        self.check(f"process {name}", attempt)
        return hours[0]

    def _kind(self, save):
        return "check" if save.kind == "transient" and save.t_myr in self.cfg.check_times else save.kind

    def _delete(self, save):
        path = self.enzo.path(save)
        st = self.state[path]
        ok, why = gates.deletion_allowed(self._kind(save), st.get("verified", False), st.get("agree", False),
                                         self.cfg.t2_full_cadence_passed, self.cfg.replay_passed,
                                         self.cfg.waiver)
        if not ok:
            if save.kind == "transient":
                self.res.held.append(save)
                self.log("held", save.t_myr, why)
            return
        gb = self.on_disk[path][1]

        def run():
            if os.path.exists(path):
                self.delete(path)
            if os.path.exists(path):
                raise CheckFailed(f"deletion of {path} not confirmed")
        self.check(f"delete {save.t_myr:.3f}", run)
        del self.on_disk[path]
        self.free_gb += gb
        self.res.deleted.append(save)
        self.log("deleted", save.t_myr)

    def _space(self, j):
        def run():
            ok, need = gates.write_gate(self.cfg.dump_gb, self._reserved_unwritten(j), self.free_gb)
            if not ok:
                raise CheckFailed(f"need {need:.1f} GB, free {self.free_gb:.1f} GB")
        try:
            self.check(f"space for save {j}", run)
        except Failure as e:
            raise StopRun(f"paused for Peter: {e}")

    def _watch(self):
        if self.memory_probe is None:
            return
        s = self.memory_probe(self)
        why = watcher.stop_reason(s, self.cfg.ram_gb)
        if why:
            self.log("watcher", why)
            raise Failure(f"watcher: {why}")

    # ------------------------------------------------------------------- the run
    def _write(self, j):
        """Run the chunk to save j from save j-1; on a crash, keep the partial output as
        evidence and raise Failure."""
        save = self.saves[j]
        path = self.enzo.path(save)
        try:
            h = self.enzo.run_chunk(self.saves[j - 1], save)
        except EnzoCrash as e:
            if os.path.exists(path):
                shutil.move(path, os.path.join(self.evidence, os.path.basename(path) + ".partial"))
            raise Failure(f"Enzo: {e}")
        if path not in self.on_disk:
            gb = self.cfg.retained_gb if save.kind in gates.RETAINED_KINDS else self.cfg.dump_gb
            self.on_disk[path] = (save, gb)
            self.free_gb -= gb
        self.state[path] = {}
        self.res.max_transient_on_disk = max(self.res.max_transient_on_disk, self._transients())
        return h

    def run(self):
        try:
            self._run()
        except StopRun as e:
            self.res.status = str(e)
        reached = {s.t_myr for s in self.saves if self.enzo.path(s) in self.state
                   and self.state[self.enzo.path(s)].get("verified")}
        self.res.not_reached = [s.z for s in self.saves if s.kind == "kept" and s.t_myr not in reached]
        self.res.retained = [s for s, _ in self.on_disk.values() if self._kind(s) in gates.RETAINED_KINDS]
        return self.res

    def _run(self):
        t0 = self.saves[0]
        if t0.kind != "transition":
            raise ValueError("segment 2 starts from the transition dump")
        p0 = self.enzo.path(t0)
        self.enzo.write(t0)                        # written by segment 1
        self.on_disk[p0] = (t0, self.cfg.retained_gb)
        self.state[p0] = {}
        self._verify(t0)
        j = 1
        pending = t0                               # dump processed during the next chunk
        prev_transient = None
        while j < len(self.saves):
            try:
                # conditions 2 and 3 for the transient before the last written dump
                if prev_transient is not None:
                    pt = self.enzo.path(prev_transient)
                    if not self.state[pt].get("agree"):
                        raise Failure("previous transient not processed")
                    self._delete(prev_transient)
                    prev_transient = None
                self._space(j)                     # condition 4
                self._watch()
                h_chunk = self._write(j)
                h_proc = self._process(pending)
                stall = max(0.0, h_proc - h_chunk)
                if stall:
                    self.log("enzo waited", stall)
                    self.res.stall_h += stall
                self._elapse(h_chunk + stall)
                self._verify(self.saves[j])        # condition 1 for the new dump
            except Failure as e:
                self.res.failures += 1
                self.log("failure", str(e))
                if self.res.failures >= 2:
                    raise StopRun("second failure")
                for store in (self.store_red, self.store_ref):
                    for name in store.recover():
                        self.log("recovered", store.root, name)
                # resume from the last verified dump: redo save j
                self.log("retry from last verified dump", self.saves[j - 1].t_myr)
                continue
            if pending.kind == "transient":
                prev_transient = pending
            pending = self.saves[j]
            j += 1
        # final drain: the endpoint dump and the last transients
        h = self._process(pending)
        self._elapse(h)
        if prev_transient is not None:
            self._delete(prev_transient)
        self.res.status = "endpoint reached"
