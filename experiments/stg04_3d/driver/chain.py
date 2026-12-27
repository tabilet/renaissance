"""The segment-2 chunk driver (plan sections 2 and 3), written against the stand-ins in
fakes.py so that every T2 driver and failure case can be run here. On yixin the same logic
drives Enzo, the reducer and the reference pass through thin adapters (phase E).

A step, with dump j-1 the last verified dump of the one chain:
  condition 2: dump j-2 processed by both passes, committed and agreeing (replayed now if a
  recovery or a retry left it unprocessed); condition 3: dump j-2 deleted and the deletion
  confirmed by a fresh measurement, unless it is retained or the deletion gate holds it;
  condition 4: measured space for the next write and every reservation; then the chunk to
  save j runs while dump j-1 is processed, then dump j is verified (condition 1).

One rule for checks (plan section 3): a failed check pauses the driver, keeps every file
involved and retries the check once; a second miss, an Enzo crash or a watcher stop is a
failure. Every phase is under that rule: the transition dump's verification, every step and
the final drain. One failure retry from the last verified dump is allowed; a second failure
ends the run. A failed or partial dump is moved to its attempt's own evidence directory
before the retry, never overwritten.

Stop rules, in order: endpoint reached; second failure; 7 days elapsed. The clock counts
segment 1, every chunk including failed work, verification, pauses, replays, down time and
the final drain, and is kept on disk so a fresh driver process resumes it. The endpoint and
the final drain's completion are reported separately.
"""
import json
import os
import shutil
from dataclasses import dataclass, field

from experiments.stg04_3d.common import timeline
from experiments.stg04_3d.common.compare import compare
from experiments.stg04_3d.driver import dumps, gates, watcher
from experiments.stg04_3d.driver.fakes import EnzoCrash, ProcessKilled, WatcherStop
from experiments.stg04_3d.driver.store import Divergence, Interrupted, ReadBackMismatch, RecordStore

MAX_DAYS = 7.0
PROCESS_TIMEOUT_H = 24.0          # a pass that has not finished by then counts as failed
STATE = "driver_state.json"
TERMINAL = ("second failure", "7 days elapsed", "a processed record was lost after its dump was deleted")


def grid_products(path):
    """The default per-dump products: one record per grid the native hierarchy lists."""
    with open(os.path.join(path, dumps.HIERARCHY)) as f:
        return {f"grid{g}" for g in json.load(f)["grids"]}


class CheckFailed(RuntimeError):
    pass


class Failure(RuntimeError):
    def __init__(self, msg, hours=0.0):
        super().__init__(msg)
        self.hours = hours            # work lost in the failure, elapsed after it is counted


class StopRun(RuntimeError):
    pass


class CleanupIncomplete(StopRun):
    """A launch could not be proved gone (overlap step 2b-2, part 1): its leader is left
    unconsumed and its attempt open, so nothing advances and the next start reconciles it
    first. A containment pause, never a scientific failure or verification miss: every caller
    passes it on unchanged."""


@dataclass
class Config:
    role: str = "main"                # "main", "T2" or "T2b": whose retention policy applies
    mode: str = dumps.MODE_WRITE_TIME
    evidence: gates.T2Evidence = None  # main run: affirmative T2 evidence, else transients held
    waiver: gates.Waiver = None
    sizes: gates.Sizes = gates.Sizes(1.0, 1.0)
    stops: gates.StopPlan = None      # segment 1's StopCPUTime stops (gates.stop_reserve);
                                      # required: gates.NO_STOPS for a run without them
    ram_gb: float = 64.0
    verify_hours: float = 0.1
    pause_hours: float = 0.05         # each pause before its retry
    segment1_hours: float = 0.0       # elapsed in segment 1 before the transition dump; 0 when
                                      # the segment-1 runner charges each attempt itself
    max_days: float = MAX_DAYS
    tolerances: dict = None
    check_times: tuple = ()           # T2: transient dumps kept native for the reference check
    products: object = None           # dump path -> the record keys each pass must produce
    product_check: object = None      # (dump path, record) -> problems; the real run passes the
                                      # per-dump consistency checks (rebuild/validate.check_dump)


@dataclass
class Result:
    status: str                       # the first stop rule that applies, in plan order
    events: list = field(default_factory=list)
    failures: int = 0
    elapsed_h: float = 0.0
    deleted: list = field(default_factory=list)
    held: list = field(default_factory=list)
    retained: list = field(default_factory=list)
    not_reached: list = field(default_factory=list)
    max_transient_on_disk: int = 0
    stall_h: float = 0.0
    endpoint_reached: bool = False
    drain_complete: bool = False
    p1_scorable: bool = None          # main run: only on T2's full-cadence pass, never a waiver
    v1_deferred: bool = False


class Driver:
    def __init__(self, saves, workdir, enzo, reducer, reference, cfg=None, delete=None,
                 loader=dumps.restart_load, memory_probe=None, disk=None, downtime_h=0.0):
        self.saves, self.workdir = list(saves), workdir
        self.enzo, self.reducer, self.reference = enzo, reducer, reference
        self.cfg = cfg or Config()
        if self.cfg.role not in gates.ROLES:
            raise ValueError(f"unknown role {self.cfg.role!r}")
        if self.cfg.role != "main" and self.cfg.waiver is not None:
            raise ValueError("a waiver applies only to the main run")
        self.disk = disk
        self._delete_fn = delete or (disk.delete if disk is not None else shutil.rmtree)
        self.loader = loader
        self.memory_probe = memory_probe
        os.makedirs(workdir, exist_ok=True)
        self.store_red = RecordStore(os.path.join(workdir, "reducer"))
        self.store_ref = RecordStore(os.path.join(workdir, "reference"))
        self.evidence = os.path.join(workdir, "evidence")
        os.makedirs(self.evidence, exist_ok=True)
        self.res = Result("running")
        self.paused_for_peter = None
        self.out_of_time = False
        self.recovered = set()            # processed dumps whose records recovery set aside
        self._load_state(downtime_h)

    # ------------------------------------------------------------ durable state
    def _state_path(self):
        return os.path.join(self.workdir, STATE)

    def _load_state(self, downtime_h):
        p = self._state_path()
        if os.path.exists(p):
            with open(p) as f:
                st = json.load(f)
            self.chain = st["chain"]                 # indices of verified saves, one chain
            self.processed = set(st["processed"])    # indices processed by both and agreeing
            self.deleted_idx = st["deleted"]
            self.held_idx = st["held"]
            self.attempt = st["attempt"]
            self.res.failures = st["failures"]
            self.res.elapsed_h = st["elapsed_h"] + downtime_h
            self.res.stall_h = st["stall_h"]
            self.res.events = [tuple(e) for e in st["events"]]
            self.res.endpoint_reached = st["endpoint_reached"]
            self.res.drain_complete = st["drain_complete"]
            self.names = {int(k): v for k, v in st["names"].items()}
            self.pending_del = st["pending_del"]
            self.stopped = st.get("stopped")
            self.repairs = set(st.get("repairs", []))
            self.resumed = True
            if st.get("in_progress") and not self.stopped:
                # the last process died mid-step: Enzo with it, so this is a failure, and a
                # second one stops the run before any work (Dots, b31a858 item 2)
                self.log("resumed after the driver process died", downtime_h)
                self.res.failures += 1
                if self.res.failures >= 2:
                    self.stopped = "second failure"
            if not self.stopped and self.res.elapsed_h > self._limit_h():
                self.stopped = "7 days elapsed"
            self.attempt += 1
            self.log("resumed from the last verified dump", self.chain[-1] if self.chain else None)
        else:
            self.chain, self.processed, self.deleted_idx, self.held_idx = [], set(), [], []
            self.attempt, self.names, self.resumed = 0, {}, False
            self.pending_del = {}
            self.stopped = None
            self.repairs = set()
            self.res.elapsed_h = self.cfg.segment1_hours
        self._save_state(in_progress=True)

    def _save_state(self, in_progress=True):
        st = {"chain": self.chain, "processed": sorted(self.processed), "deleted": self.deleted_idx,
              "held": self.held_idx, "attempt": self.attempt, "failures": self.res.failures,
              "elapsed_h": self.res.elapsed_h, "stall_h": self.res.stall_h,
              "events": [list(map(_plain, e)) for e in self.res.events],
              "endpoint_reached": self.res.endpoint_reached, "drain_complete": self.res.drain_complete,
              "names": {str(k): v for k, v in self.names.items()}, "pending_del": self.pending_del,
              "stopped": self.stopped, "repairs": sorted(self.repairs), "in_progress": in_progress}
        tmp = self._state_path() + ".tmp"
        with open(tmp, "w") as f:
            json.dump(st, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self._state_path())

    # ----------------------------------------------------------------- utilities
    def log(self, *e):
        self.res.events.append(e)

    def _limit_h(self):
        return 24 * self.cfg.max_days

    def _elapse(self, h):
        self.res.elapsed_h += h
        self._save_state()
        if self.res.elapsed_h > self._limit_h():          # exactly 168 h is still inside
            self.out_of_time = True
            self._stop("7 days elapsed")

    def _stop(self, reason):
        """A terminal stop, persisted so a fresh process enforces it before any work."""
        self.stopped = reason
        self._save_state()
        raise StopRun(reason)

    def _budget_h(self):
        return max(0.0, self._limit_h() - self.res.elapsed_h)

    def check(self, name, fn):
        """One rule: pause, keep files, retry the check once; a second miss is a failure."""
        try:
            fn()
            return
        except CheckFailed as e:
            self.log("pause", name, str(e))
        self._elapse(self.cfg.pause_hours)
        try:
            fn()
            self.log("resume", name)
        except CheckFailed as e:
            raise Failure(f"{name}: {e}")

    def path(self, i):
        return self.enzo.path(self.saves[i])

    def _kind(self, i):
        s = self.saves[i]
        return "check" if s.kind == "transient" and s.t_myr in self.cfg.check_times else s.kind

    def _on_disk_transients(self):
        return sum(1 for i, s in enumerate(self.saves) if s.kind == "transient" and os.path.exists(self.path(i)))

    def _free_gb(self):
        if self.disk is None:
            return shutil.disk_usage(self.workdir).free / 1e9
        return self.disk.free_gb()

    def _allocated_gb(self, path):
        if self.disk is not None:
            return self.disk.allocated_gb(path)
        total = 0
        for d, _, fs in os.walk(path):
            for f in fs:
                st = os.stat(os.path.join(d, f))
                total += getattr(st, "st_blocks", 0) * 512 or st.st_size
        return total / 1e9

    def _deletion_permitted(self):
        return gates.deletion_permitted(self.cfg.role, self.cfg.evidence, self.cfg.waiver)

    def _attempt_dir(self):
        d = os.path.join(self.evidence, f"attempt-{self.attempt}")
        os.makedirs(d, exist_ok=True)
        return d

    def _keep_as_evidence(self, i, why):
        """Move an unverified or failed dump aside so the retry cannot overwrite it."""
        p = self.path(i)
        if os.path.exists(p):
            dst = os.path.join(self._attempt_dir(), os.path.basename(p) + "." + why)
            shutil.move(p, dst)
            self.log("kept as evidence", self.saves[i].t_myr, why, dst)

    # --------------------------------------------------------------- the checks
    def _verify(self, i):
        path = self.path(i)

        def run():
            v = dumps.verify(path, self.cfg.mode, self.loader)
            if not v.ok:
                raise CheckFailed(f"verification step {v.step}: {v.reason}")
        self._elapse(self.cfg.verify_hours)
        self.check(f"verify {self.saves[i].kind} {self.saves[i].t_myr:.3f}", run)
        with open(os.path.join(path, dumps.HIERARCHY)) as f:
            h = json.load(f)
        # record names carry the kind, the exact time and the cycle (Dots, 0054989 item 5)
        self.names[i] = f"{self.saves[i].kind}_t{float(h['time'])!r}_c{int(h['cycle'])}"
        self.chain.append(i)
        self._save_state()

    def _process(self, i):
        """Reducer and reference on one dump, committed durably, compared both ways, and each
        checked for every product the native dump calls for before the dump counts as
        processed (Dots, b31a858 item 1). Returns the hours the processing took over every
        attempt, failed ones included (the slower pass each time); a failure carries them."""
        path, name = self.path(i), self.names[i]
        hours = [0.0, 0.0]
        spent = [0.0]
        want = (self.cfg.products or grid_products)(path)

        def one(k, p, store):
            try:
                rec, h = p.process(path)
            except ProcessKilled as e:
                raise CheckFailed(str(e))
            if rec is None or h > PROCESS_TIMEOUT_H:
                hours[k] = PROCESS_TIMEOUT_H
                raise CheckFailed(f"{p.name} did not finish")
            hours[k] = h
            try:
                store.commit(name, rec)
            except Interrupted as e:
                redo = store.recover()
                self.log("commit interrupted", p.name, str(e), sorted(redo))
                raise CheckFailed(f"{p.name} commit interrupted at {e}")
            except ReadBackMismatch:
                redo = store.recover()
                self.log("read-back mismatch", p.name, name, sorted(redo))
                raise CheckFailed(f"{p.name} record did not read back to its hash")
            except Divergence:
                self.log("divergence", p.name, name)
                raise CheckFailed(f"{p.name} record differs from the stored one; both kept")
            except OSError as e:
                raise CheckFailed(f"{p.name} commit I/O error: {e}")

        def run():
            hours[0] = hours[1] = 0.0
            try:
                one(0, self.reducer, self.store_red)
                one(1, self.reference, self.store_ref)
            finally:
                spent[0] += timeline.processing_hours(*hours)
            a, b = self.store_red.read(name), self.store_ref.read(name)
            for side, rec in (("reducer", a), ("reference", b)):
                missing = sorted(want - set(rec))
                if missing:
                    raise CheckFailed(f"{side} record for {name} lacks {missing[:3]}")
                if self.cfg.product_check is not None:
                    bad = list(self.cfg.product_check(path, rec))
                    if bad:
                        raise CheckFailed(f"{side} record for {name}: {bad[0]}")
            c = compare(a, b, tolerances=self.cfg.tolerances)
            if not c.agree:
                raise CheckFailed(f"reducer and reference disagree on {name}")

        def retry():
            # a disagreement is retried once by recomputing both records from the dump; the
            # first pair goes to evidence
            for store in (self.store_red, self.store_ref):
                if store.exists(name):
                    for ext in (".json", ".sha256"):
                        src = os.path.join(store.root, name + ext)
                        if os.path.exists(src):
                            shutil.move(src, os.path.join(store.root, "evidence",
                                                          f"{name}.attempt{self.attempt}{ext}"))
            run()

        first = [True]

        def attempt():
            if first[0]:
                first[0] = False
                run()
            else:
                retry()
        try:
            self.check(f"process {name}", attempt)
        except Failure as e:
            # a disagreeing pair goes to evidence, so the retry recomputes from the dump; a
            # lone stored record stays, so a different recomputation is caught as divergence
            if self.store_red.exists(name) and self.store_ref.exists(name) and not compare(
                    self.store_red.read(name), self.store_ref.read(name), tolerances=self.cfg.tolerances).agree:
                for store in (self.store_red, self.store_ref):
                    for ext in (".json", ".sha256"):
                        src = os.path.join(store.root, name + ext)
                        if os.path.exists(src):
                            shutil.move(src, os.path.join(store.root, "evidence",
                                                          f"{name}.failed{self.attempt}{ext}"))
            raise Failure(str(e), spent[0])
        self.processed.add(i)
        self._save_state()
        return spent[0]

    def _delete(self, i):
        """Condition 3: deleted, and the deletion confirmed by a fresh measurement on the same
        volume covering the files' allocation; otherwise held."""
        ok, why = gates.deletion_allowed(self._kind(i), i in self.chain, i in self.processed,
                                         self.cfg.role, self.cfg.evidence, self.cfg.waiver)
        if not ok:
            if self._kind(i) == "transient" and i not in self.held_idx:
                self.held_idx.append(i)
                self.log("held", self.saves[i].t_myr, why)
                self._save_state()
            return
        path = self.path(i)
        # the baseline and allocation are taken once, before the first deletion attempt, and
        # kept on disk: a retry, even from a fresh process, observes against the same
        # baseline and never credits the space twice
        pend = self.pending_del.get(str(i))
        if pend is None:
            pend = {"alloc": self._allocated_gb(path), "before": self._free_gb()}
            self.pending_del[str(i)] = pend
            self._save_state()

        def run():
            if os.path.exists(path):
                try:
                    self._delete_fn(path)
                except OSError as e:
                    raise CheckFailed(f"deletion I/O error: {e}")
            after = self._free_gb()              # a fresh observation, same baseline, no credit
            if not gates.deletion_confirmed(os.path.exists(path), pend["before"], after, pend["alloc"]):
                raise CheckFailed(f"deletion of {os.path.basename(path)} not confirmed: free "
                                  f"{after - pend['before']:.3f} GB up, {pend['alloc']:.3f} GB allocated")
        self.check(f"delete {self.saves[i].t_myr:.3f}", run)
        del self.pending_del[str(i)]
        self.deleted_idx.append(i)
        self.log("deleted", self.saves[i].t_myr)
        self._save_state()

    def _reserved_unwritten(self, j):
        """Every later product, and dump j-1's records and digests while they are still
        unwritten: they are written during chunk j (Dots, b31a858 item 2)."""
        out = gates.reserved(self.saves, j + 1, self.cfg.sizes, self._deletion_permitted(),
                             self.cfg.check_times)
        out += gates.stop_reserve(self.cfg.sizes, self.cfg.stops, self._deletion_permitted())
        if j >= 1 and j - 1 not in self.processed:
            out += self.cfg.sizes.records + self.cfg.sizes.digests
        return out

    def _next_write_gb(self, j):
        sz = self.cfg.sizes
        dump = sz.retained if self._kind(j) in gates.RETAINED_KINDS else sz.transient
        return dump + sz.records + sz.digests

    def _space(self, j):
        def run():
            free = self._free_gb()
            ok, need = gates.write_gate(self._next_write_gb(j), self._reserved_unwritten(j), free)
            if not ok:
                raise CheckFailed(f"need {need:.1f} GB, free {free:.1f} GB")
        try:
            self.check(f"space for save {j}", run)
        except Failure as e:
            self.paused_for_peter = str(e)
            raise StopRun(f"paused for Peter: {e}")

    def _monitor(self, t_s):
        """Called every 30 s during work: the watcher's three rules."""
        if self.memory_probe is None:
            return None
        s = self.memory_probe(self, t_s)
        return watcher.stop_reason(s, self.cfg.ram_gb)

    def _watch_span(self, hours):
        """Sample the watcher through work that has no Enzo chunk (the drain, replays)."""
        t = 0.0
        while self.memory_probe is not None and t + watcher.INTERVAL_S <= hours * 3600:
            t += watcher.INTERVAL_S
            why = self._monitor(t)
            if why:
                self.log("watcher", why)
                raise Failure(f"watcher: {why}", t / 3600)

    # ------------------------------------------------------------------- the run
    def _write(self, j):
        """Run the chunk to save j from save j-1 with the remaining budget as StopCPUTime and
        the watcher sampling. A crash or watcher stop keeps the partial output as evidence."""
        try:
            h, wrote = self.enzo.run_chunk(self.saves[j - 1], self.saves[j], monitor=self._monitor,
                                           budget_h=self._budget_h())
        except EnzoCrash as e:
            self._keep_as_evidence(j, "partial")
            raise Failure(f"Enzo: {e}", e.hours)
        except WatcherStop as e:
            self._keep_as_evidence(j, "partial")
            self.log("watcher", e.reason)
            raise Failure(f"watcher: {e.reason}", e.hours)
        if not wrote:                                 # StopCPUTime: the budget ran out
            self._keep_as_evidence(j, "partial")
            self._elapse(h)
            self.out_of_time = True
            self._stop("7 days elapsed")
        self.res.max_transient_on_disk = max(self.res.max_transient_on_disk, self._on_disk_transients())
        return h

    def _guarded(self, step, retry):
        """Run one phase under the failure rule: on a failure, count it, stop at the second,
        otherwise prepare the retry from the last verified dump and report False."""
        try:
            step()
            return True
        except Failure as e:
            # counted before its lost work is added to the clock, so a second failure that
            # also crosses 7 days reports by the plan's order: second failure first
            self.res.failures += 1
            self.log("failure", str(e))
            self._save_state()
            if self.res.failures >= 2:
                self.res.elapsed_h += e.hours        # still counted, but the order holds
                self._stop("second failure")
            self._elapse(e.hours)
            self.attempt += 1
            retry()
            self._recover_stores()
            self.log("retry from last verified dump",
                     self.saves[self.chain[-1]].t_myr if self.chain else "segment 1")
            self._save_state()
            return False

    def _recover_stores(self):
        """Interrupted commits: their dumps are marked unprocessed and replayed (condition 2
        for the newest; the resume audit for any older one) before anything downstream."""
        by_name = {v: k for k, v in self.names.items()}
        for store in (self.store_red, self.store_ref):
            for name in sorted(store.recover()):
                i = by_name.get(name)
                self.log("recovered", os.path.basename(store.root), name)
                if i is not None:
                    if i in self.processed:
                        self.recovered.add(i)
                    self.processed.discard(i)
                    self.log("replay", self.saves[i].t_myr)

    def pause_for_peter(self, why):
        """Pause the run for Peter's decision, for a caller outside the driver's own checks
        (the segment-1 runner)."""
        self.paused_for_peter = why
        raise StopRun(f"paused for Peter: {why}")

    def segment1_gate(self):
        """The write gate for one segment-1 invocation. Here segment 1 is one writer call,
        gated in _transition; the real segment-1 adapter, which runs several StopCPUTime
        chunks, calls this before each chunk and each retry (a run-sheet requirement)."""
        self._space(0)

    def _transition(self):
        if self.chain:
            return

        def step():
            if not os.path.exists(self.path(0)):
                # the write gate before every segment-1 invocation and retry, on measured free
                # space (files still held count as used, never as freed), with the stops'
                # reserve at the frozen size (Dots' seventh review)
                self.segment1_gate()
                self.enzo.write(self.saves[0])         # segment 1's output
            self._verify(0)

        while not self._guarded(step, lambda: self._keep_as_evidence(0, "failed")):
            pass

    def _step(self, j):
        def step():
            if j >= 2:
                if j - 2 not in self.processed:      # condition 2, replayed if needed
                    h = self._process(j - 2)
                    self._watch_span(h)
                    self._elapse(h)
                if self.saves[j - 2].kind == "transient" and j - 2 not in self.deleted_idx:
                    self._delete(j - 2)              # condition 3
            self._space(j)                           # condition 4
            h_chunk = self._write(j)
            self._elapse(h_chunk)                    # charged at once: a later failure keeps it
            try:
                h_proc = self._process(j - 1) if j - 1 not in self.processed else 0.0
            except Failure as e:
                # a failed pass that ran past the chunk: the watcher samples that overrun too,
                # and the overrun is charged once, with the failure (Dots, acf95f1 item 6)
                over = timeline.stall_hours(h_chunk, e.hours)
                self._watch_span(over)
                raise Failure(str(e), over)
            stall = timeline.stall_hours(h_chunk, h_proc)
            if stall:
                # Enzo waits on processing beyond the chunk: the watcher still samples
                self._watch_span(stall)
                self.log("enzo waited", stall)
                self.res.stall_h += stall
                self._elapse(stall)
            self._verify(j)                          # condition 1

        def retry():
            if j not in self.chain:
                self._keep_as_evidence(j, "failed")
        return self._guarded(step, retry)

    def _drain(self):
        last = len(self.saves) - 1

        def step():
            for i in (last - 1, last):
                if i >= 0 and i not in self.processed:
                    h = self._process(i)
                    self._watch_span(h)
                    self._elapse(h)
            if last >= 1 and self.saves[last - 1].kind == "transient" and last - 1 not in self.deleted_idx:
                self._delete(last - 1)
            self.res.drain_complete = True
            self._save_state()
        while not self._guarded(step, lambda: None):
            pass

    def run(self):
        try:
            self._run()
        except StopRun as e:
            self.log("stop", str(e))
        self._finish()
        return self.res

    def _audit(self):
        """On resume, every processed dump's two records are checked against the state's own
        list: present, hashed and agreeing. A lost or corrupt one is replayed from its native
        dump before anything else, or, if that dump is gone, the run stops (Dots, b31a858
        item 2). The list comes from the state, so records whose files both vanished are
        found too."""
        older = {i for i in self.recovered if not self.chain or i < self.chain[-1] - 1}
        # what must be processed is derived from the verified chain as well (condition 2 holds
        # for every dump up to j-2), and pending repairs are on disk, so a restart in the middle
        # of a repair cannot forget it (Dots, acf95f1 item 4)
        required = set(self.chain[:-2]) if len(self.chain) > 2 else set()
        if self.res.endpoint_reached and self.res.drain_complete:
            required = set(self.chain)
        for i in sorted(self.processed | older | required | self.repairs):
            name = self.names.get(i)
            ok = i in self.processed and name is not None and self.store_red.verify(name) \
                and self.store_ref.verify(name)
            if ok:
                ok = compare(self.store_red.read(name), self.store_ref.read(name),
                             tolerances=self.cfg.tolerances).agree
            if ok:
                continue
            self.repairs.add(i)
            self.processed.discard(i)
            self._save_state()
            self.log("audit: record lost or corrupt", name)
            if not os.path.exists(self.path(i)):
                self._stop(TERMINAL[2])
            for store in (self.store_red, self.store_ref):
                for ext in (".json", ".sha256"):
                    src = os.path.join(store.root, name + ext)
                    if os.path.exists(src):
                        shutil.move(src, os.path.join(store.root, "evidence", f"{name}.audit{self.attempt}{ext}"))
            self._save_state()

            def replay(i=i):
                h = self._process(i)
                self._watch_span(h)
                self._elapse(h)
            while i not in self.processed and not self._guarded(replay, lambda: None):
                pass
            self.repairs.discard(i)
            self._save_state()

    def _run(self):
        if self.saves[0].kind != "transition":
            raise ValueError("segment 2 starts from the transition dump")
        if self.stopped:
            # a terminal stop recorded by an earlier process holds: no new work
            if self.stopped == "7 days elapsed":
                self.out_of_time = True
            self.log("resumed into a stop", self.stopped)
            self._save_state()
            raise StopRun(self.stopped)
        if self.resumed:
            # a dump written after the last verified one is unverified: kept aside, not reused
            for i in range(len(self.saves)):
                if i not in self.chain:
                    self._keep_as_evidence(i, "unverified")
            self._recover_stores()
            self._audit()
        if not isinstance(self.cfg.stops, gates.StopPlan):
            self.paused_for_peter = "no segment-1 stop plan (gates.NO_STOPS for none)"
            raise StopRun(f"paused for Peter: {self.paused_for_peter}")
        if not self.chain:
            # the launch gate is checked whenever nothing is verified yet, resumed or not
            ok, need = gates.launch_gate(self.saves, self.cfg.sizes, self._free_gb(),
                                         self._deletion_permitted(), self.cfg.check_times,
                                         self.cfg.stops)
            self.log("launch gate", ok, need)
            if not ok:
                self.paused_for_peter = f"launch gate: need {need:.1f} GB"
                raise StopRun(self.paused_for_peter)
        self._transition()
        while self.chain[-1] < len(self.saves) - 1:
            self._step(self.chain[-1] + 1)
        self.res.endpoint_reached = True
        self._save_state()
        try:
            self._drain()
        except StopRun as e:
            self.log("final drain stopped", str(e))
            raise

    def _finish(self):
        r = self.res
        if r.endpoint_reached:
            r.status = "endpoint reached"
        elif r.failures >= 2:
            r.status = "second failure"
        elif self.stopped == TERMINAL[2]:
            r.status = TERMINAL[2]
        elif self.out_of_time or r.elapsed_h > self._limit_h():
            r.status = "7 days elapsed"
        elif self.paused_for_peter:
            r.status = f"paused for Peter: {self.paused_for_peter}"
        r.deleted = [self.saves[i] for i in self.deleted_idx]
        r.held = [self.saves[i] for i in self.held_idx if i not in self.deleted_idx]
        r.retained = [self.saves[i] for i in self.chain if self._kind(i) in gates.RETAINED_KINDS]
        verified = {self.saves[i].t_myr for i in self.chain}
        r.not_reached = [s.z for s in self.saves if s.kind == "kept" and s.t_myr not in verified]
        if self.cfg.role == "main":
            r.p1_scorable = gates.p1_scorable(self.cfg.evidence)
            r.v1_deferred = not (isinstance(self.cfg.evidence, gates.T2Evidence) and self.cfg.evidence.both) \
                and self.cfg.waiver is not None and self.cfg.waiver.valid
        self._save_state(in_progress=False)


def _plain(x):
    return x if isinstance(x, (str, int, float, bool)) or x is None else str(x)
