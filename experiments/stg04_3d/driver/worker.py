"""The analysis worker's ownership record (overlap step 2a; Dots' Crosswalk answers, Dec 26
16:12 and 16:25 UTC; review of Dec 26 21:59 UTC).

While Enzo runs the next chunk, the analysis of the save before it may run in a worker process
of its own. The worker writes only its try's candidates, comparison and manifest (step 1); the
parent publishes. This module is the worker's side of ownership, kept apart from Enzo's
in-flight record, so each owner has its own durable record and marker, and one parent checks
both.

The record (worker.json in the segment root) moves through these states, each written to a new
file, flushed, renamed into place and the directory flushed:

  intent    the try's key, its save, a fresh nonce, the start and the absolute deadline. No
            process has been asked for: if the parent dies here, nothing can run, and reconcile
            ends it at once.
  spawning  written just before Popen, with the time. From here a child may exist that has not
            yet exec'd, and so does not yet show the marker. Until it is bound, the record is
            resolved only after the startup window has passed (see below) with nothing marked.
  running   the child's pid, its session (= its pid: it is started as a new session's leader)
            and its start identity (field 22 of /proc/<pid>/stat).
  ended     reconciled: nothing of the worker is left; state found, reconcile time and the
            charge (reconcile time minus the original start) fixed once.
  settled   the parent has charged that figure under the key in its own durable ledger.

Only a settled record is closed: archived under workers/<key>.json (no clobber: an identical
replay is accepted, a different archive refuses), the archive and the segment directories
flushed, then worker.json removed and the segment directory flushed again. A record that is not
of its state's exact shape (fields, types, finite times, a deadline within a day of the start,
positive ids, the key's save) raises, so the caller pauses: it is never taken for no worker.

Startup containment. The child does no work until `gate()` passes, the first thing the worker
entry calls: it asks the kernel to kill it when its parent dies (PR_SET_PDEATHSIG), checks its
parent is still the controller that spawned it, then waits for the record to be running with its
own pid, start identity and nonce, at most until the startup window ends (spawning time plus
STARTUP_S). Past the window, or with any mismatch, it exits with GATE_RC and touches nothing.
So a child whose parent died before the bind can never work: either its parent's death kills
it, or it finds no bind and exits. Reconcile of an unbound spawning record waits until the
window and a margin have passed and the marker scan is empty.

Ownership. Every candidate process is pinned by a pidfd before it is examined, and is counted
only if, after the pin, it still answers a null signal through that pidfd (so the /proc reads
were of the pinned process, not a reuse of its pid): a process carrying the marker (the record's
real path and nonce), or a member of the worker's session while the session leader is gone or is
the bound worker with its start identity (Linux never reuses a pid while it names a live
process's session or group). An exited process not yet waited for owns nothing. Anything that
cannot be read or pinned is unknown ownership (None), which pauses. Signals go only through the
pinned pidfds, re-pinned and re-validated in each round; a group id is never signalled as if it
were a process. The contract on the worker: its descendants keep the environment (so the marker)
and stay in its session.

The deadline runs from the original start: the smaller of 24 hours and what is left of the run's
budget then, so a restart never grants a fresh day. `union_s` measures wall time as the union of
intervals.

Written here, run only on yixin after Peter approves the sheet that uses it."""
import ctypes
import json
import math
import os
import re
import secrets
import signal
import subprocess
import time

WORKER_ENV = "STG04_WORKER"
PARENT_ENV = "STG04_WORKER_PARENT"
RECORD_ENV = "STG04_WORKER_RECORD"
RECORD = "worker.json"
DAY_S = 24 * 3600.0
STARTUP_S = 60.0               # the child must be bound within this of the spawning time
MARGIN_S = 5.0                 # and reconcile waits this much more besides
GATE_RC = 75
_KEY = re.compile(r"process-(\d+)-(\d+)-(first|retry)\Z")
_HEX = set("0123456789abcdef")
STATES = ("intent", "spawning", "running", "ended", "settled")


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _atomic_json(path, obj):
    tmp = path + ".new"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    _fsync_dir(os.path.dirname(path) or ".")


# -- /proc ------------------------------------------------------------------------------------
def _stat(pid, proc="/proc"):
    """(state, pgid, sid, start identity) of the process, None when it has exited; raises
    OSError when it cannot be read."""
    try:
        with open(os.path.join(proc, str(pid), "stat")) as f:
            text = f.read()
    except (FileNotFoundError, ProcessLookupError):
        return None
    rest = text[text.rindex(")") + 2:].split()   # the name, field 2, may hold spaces or parens
    return rest[0], int(rest[2]), int(rest[3]), int(rest[19])


def start_identity(pid, proc="/proc"):
    """The process's start time in clock ticks since boot; None when it has exited or is a
    zombie (it runs nothing); raises OSError when it cannot be read."""
    st = _stat(pid, proc)
    if st is None or st[0] in ("Z", "X"):
        return None
    return st[3]


def _environ(pid, proc="/proc"):
    try:
        with open(os.path.join(proc, str(pid), "environ"), "rb") as f:
            return f.read().split(b"\0")
    except (FileNotFoundError, ProcessLookupError):
        return None


class _Pin:
    """A pidfd on one process, so a later signal can reach only that process."""

    def __init__(self, pid):
        self.pid = pid
        self.fd = os.pidfd_open(pid)

    def alive(self):
        try:
            signal.pidfd_send_signal(self.fd, 0)
            return True
        except ProcessLookupError:
            return False

    def send(self, sig):
        try:
            signal.pidfd_send_signal(self.fd, sig)
            return True
        except ProcessLookupError:
            return False

    def close(self):
        os.close(self.fd)


def pin(pid):
    """A pin on pid, None when it has exited; raises OSError when it cannot be pinned."""
    try:
        return _Pin(pid)
    except ProcessLookupError:
        return None


def union_s(intervals):
    """Seconds covered by the union of (start, end) intervals."""
    total, end = 0.0, None
    for a, b in sorted((float(a), float(b)) for a, b in intervals if b > a):
        if end is None or a > end:
            total += b - a
            end = b
        elif b > end:
            total += b - end
            end = b
    return total


# -- the record's shape -----------------------------------------------------------------------
def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _pos(x):
    return isinstance(x, int) and not isinstance(x, bool) and x > 0


def record_problems(rec):
    """Why a record is not of its state's exact shape; [] when it is."""
    if not isinstance(rec, dict) or not all(isinstance(k, str) for k in rec):
        return ["not a record"]
    state = rec.get("state")
    if state not in STATES:
        return ["state"]
    want = {"key", "save", "nonce", "state", "started", "deadline"}
    if state in ("spawning", "running") or state in ("ended", "settled") and rec.get("state_found") != "intent":
        want |= {"spawning_at"}
    if state == "running":
        want |= {"pid", "sid", "start_identity"}
    if state in ("ended", "settled"):
        want |= {"state_found", "reconciled", "charge_s"}
    optional = {"pid", "sid", "start_identity"} if state in ("ended", "settled") else set()
    if not want <= set(rec) or not set(rec) <= want | optional:
        return [f"fields {sorted(rec)}"]
    p = []
    m = _KEY.match(rec["key"]) if isinstance(rec["key"], str) else None
    if m is None or not (isinstance(rec["save"], int) and not isinstance(rec["save"], bool)
                         and rec["save"] == int(m.group(1))):
        p.append("key or save")
    if not (isinstance(rec["nonce"], str) and len(rec["nonce"]) == 32 and set(rec["nonce"]) <= _HEX):
        p.append("nonce")
    s, d = rec["started"], rec["deadline"]
    if not (_num(s) and _num(d) and s <= d <= s + DAY_S):
        p.append("start or deadline")
    if "spawning_at" in want and not (_num(rec["spawning_at"]) and _num(s) and rec["spawning_at"] >= s):
        p.append("spawning time")
    if "pid" in rec:
        if not (_pos(rec["pid"]) and rec.get("sid") == rec["pid"] and _pos(rec.get("start_identity"))):
            p.append("process identity")
    if state in ("ended", "settled"):
        r, c = rec["reconciled"], rec["charge_s"]
        if not (_num(r) and _num(c) and _num(s) and r >= s and c == r - s) or rec["state_found"] not in STATES[:3]:
            p.append("reconciliation")
    return p


def _pdeathsig():
    libc = ctypes.CDLL(None, use_errno=True)
    return libc.prctl(1, signal.SIGKILL, 0, 0, 0) == 0         # PR_SET_PDEATHSIG


def gate(env=None, clock=time.time, sleep=time.sleep, proc="/proc", exit=os._exit, pdeathsig=_pdeathsig):
    """The worker's first act (see the module notes). Returns when this process may work;
    otherwise exits with GATE_RC having touched nothing."""
    env = os.environ if env is None else env
    try:
        if not pdeathsig():
            exit(GATE_RC)
        parent = int(env[PARENT_ENV])
        path, marker = env[RECORD_ENV], env[WORKER_ENV]
        if os.getppid() != parent:                             # the parent died before prctl
            exit(GATE_RC)
        me, mine = os.getpid(), start_identity(os.getpid(), proc)
        window = None
        while True:
            try:
                with open(path) as f:
                    rec = json.load(f)
            except (OSError, ValueError):
                rec = None
            if rec is not None and not record_problems(rec):
                if marker != f"{os.path.realpath(path)}#{rec['nonce']}":
                    exit(GATE_RC)                              # another record's child
                if rec["state"] == "intent":
                    exit(GATE_RC)
                if window is None:
                    window = rec["spawning_at"] + STARTUP_S
                if rec["state"] == "running":
                    if rec["pid"] == me and rec["start_identity"] == mine and os.getppid() == parent:
                        return
                    exit(GATE_RC)
                if rec["state"] != "spawning":
                    exit(GATE_RC)
            elif window is None:
                exit(GATE_RC)                                  # no whole record to start under
            if clock() >= window:
                exit(GATE_RC)
            sleep(0.05)
    except Exception:
        exit(GATE_RC)


class WorkerOwner:
    """The worker's durable ownership record under `root` (see the module notes)."""

    def __init__(self, root, clock=time.time, proc="/proc", identity=start_identity, stat=_stat,
                 environ=_environ, pin=pin, popen=subprocess.Popen, grace_s=10.0, sleep=time.sleep,
                 hook=None):
        self.root, self.clock, self.proc = root, clock, proc
        self.identity, self.stat, self.environ, self.pin = identity, stat, environ, pin
        self.popen, self.grace_s, self.sleep = popen, grace_s, sleep
        self.hook = hook or (lambda point: None)
        self.path = os.path.join(root, RECORD)

    # -- the record ----------------------------------------------------------------------------
    def record(self):
        """The open record, or None. A record that is not of its state's exact shape raises."""
        if not os.path.exists(self.path):
            return None
        with open(self.path) as f:
            rec = json.load(f)
        bad = record_problems(rec)
        if bad:
            raise ValueError(f"the worker record is not whole: {'; '.join(bad)}")
        return rec

    def marker(self, rec):
        return f"{os.path.realpath(self.path)}#{rec['nonce']}"

    def _write(self, rec):
        bad = record_problems(rec)
        if bad:
            raise ValueError(f"refusing to write an incomplete worker record: {'; '.join(bad)}")
        _atomic_json(self.path, rec)
        return rec

    @staticmethod
    def deadline_s(started, budget_left_s):
        """From the original start, the smaller of a day and what was left of the budget then."""
        return float(started) + max(0.0, min(DAY_S, float(budget_left_s)))

    def begin(self, key, save, budget_left_s):
        """Write the intent before anything is spawned. Refused over an open record."""
        if os.path.exists(self.path):
            raise RuntimeError("a worker record is already open; it must be reconciled and closed first")
        now = self.clock()
        return self._write({"key": key, "save": int(save), "nonce": secrets.token_hex(16), "state": "intent",
                            "started": now, "deadline": self.deadline_s(now, budget_left_s)})

    def spawn(self, argv, cwd=None, env=None):
        """Mark the record spawning, start the worker as a new session's leader with the marker,
        and bind it. Returns the Popen object."""
        rec = self.record()
        if rec is None or rec["state"] != "intent":
            raise RuntimeError("no worker intent to spawn under")
        if self.clock() >= rec["deadline"]:
            raise RuntimeError("the worker's deadline has passed; nothing is spawned")
        rec = self._write(dict(rec, state="spawning", spawning_at=self.clock()))
        self.hook("spawning-written")
        e = dict(os.environ if env is None else env)
        e.update({WORKER_ENV: self.marker(rec), PARENT_ENV: str(os.getpid()), RECORD_ENV: self.path})
        p = self.popen(argv, cwd=cwd, env=e, start_new_session=True)
        self.hook("spawned")
        ident = self.identity(p.pid, self.proc)
        if ident is None:
            return p                           # gone already: reconciled from the marker and window
        self._write(dict(rec, state="running", pid=p.pid, sid=p.pid, start_identity=ident))
        self.hook("bound")
        return p

    # -- what may still run --------------------------------------------------------------------
    def _candidates(self, rec):
        """Pins on every process that may be the worker's, validated after pinning; None when
        that cannot be told. Each entry: (pin, why)."""
        if not os.path.isdir(self.proc):
            return None
        want = f"{WORKER_ENV}={self.marker(rec)}".encode()
        leader_ok = True
        if rec.get("pid"):
            try:
                lid = self.identity(rec["pid"], self.proc)
            except OSError:
                return None
            # the session counts while its leader is gone or is still the bound worker
            leader_ok = lid is None or lid == rec["start_identity"]
        me, found = os.getuid(), []
        try:
            names = os.listdir(self.proc)
        except OSError:
            return None

        def fail():
            for h, _ in found:
                h.close()
            return None
        for name in names:
            if not name.isdigit() or name == "1":
                continue
            pid = int(name)
            try:
                st0 = os.stat(os.path.join(self.proc, name))
            except (FileNotFoundError, ProcessLookupError):
                continue
            except OSError:
                return fail()
            if st0.st_uid != me:
                continue                       # the worker runs as this user
            try:
                h = self.pin(pid)
            except OSError:
                return fail()
            if h is None:
                continue
            try:
                st = self.stat(pid, self.proc)
                env = self.environ(pid, self.proc)
            except OSError:
                h.close()
                return fail()
            if not h.alive():                  # exited during the reads: they may be of a reuse
                h.close()
                continue
            if st is None or st[0] in ("Z", "X"):
                h.close()
                continue
            why = None
            if env is not None and want in env:
                why = "marker"
            elif rec.get("sid") and st[2] == rec["sid"] and leader_ok:
                why = "session"
            if why is None:
                h.close()
            else:
                found.append((h, why))
        return found

    def owners(self, rec=None):
        """Pids that may still run for the record ([] when none; None when unknown)."""
        rec = self.record() if rec is None else rec
        if rec is None:
            return []
        c = self._candidates(rec)
        if c is None:
            return None
        out = sorted(h.pid for h, _ in c)
        for h, _ in c:
            h.close()
        return out

    def expired(self, rec=None):
        rec = self.record() if rec is None else rec
        return rec is not None and self.clock() >= float(rec["deadline"])

    def reap(self):
        """TERM, then KILL after the grace period, through freshly pinned and validated handles
        only. Returns what is still left (None when unknown)."""
        rec = self.record()
        if rec is None:
            return []
        for sig in (signal.SIGTERM, signal.SIGKILL):
            c = self._candidates(rec)
            if c is None:
                return None
            if not c:
                return []
            self.hook("pinned")
            for h, _ in c:
                h.send(sig)
                h.close()
            waited = 0.0
            while waited < self.grace_s:
                left = self.owners(rec)
                if left is None or not left:
                    return left
                self.sleep(0.1)
                waited += 0.1
        return self.owners(rec)

    # -- resolution ----------------------------------------------------------------------------
    def reconcile(self):
        """Before any next launch, adoption, release or success: None when no record is open;
        raises chain.StopRun while the worker may still run, when that cannot be told, or while an
        unbound spawn is inside its startup window; otherwise fixes the charge once (ended) and
        returns it for the parent to debit under the key."""
        from experiments.stg04_3d.driver import chain
        rec = self.record()
        if rec is None:
            return None
        if rec["state"] in ("ended", "settled"):
            return self._charge(rec)
        if rec["state"] != "intent":
            left = self.owners(rec)
            if left is None:
                raise chain.StopRun(f"whether the analysis worker of {rec['key']} still runs cannot be told")
            if left:
                raise chain.StopRun(f"the analysis worker of {rec['key']} (processes {left}) is still running")
            if rec["state"] == "spawning" and self.clock() < rec["spawning_at"] + STARTUP_S + MARGIN_S:
                raise chain.StopRun(f"the analysis worker of {rec['key']} may still be starting")
        now = max(self.clock(), rec["started"])          # a clock behind the start charges nothing
        rec = self._write(dict(rec, state_found=rec["state"], state="ended", reconciled=now,
                               charge_s=now - rec["started"]))
        self.hook("ended")
        return self._charge(rec)

    @staticmethod
    def _charge(rec):
        return {k: rec[k] for k in ("key", "save", "state_found", "started", "reconciled", "charge_s")}

    def settle(self, key):
        """The parent has debited the reconciled charge under `key` in its own durable ledger."""
        rec = self.record()
        if rec is None or rec["key"] != key or rec["state"] not in ("ended", "settled"):
            raise RuntimeError(f"no reconciled worker record for {key} to settle")
        if rec["state"] == "ended":
            self._write(dict(rec, state="settled"))
        self.hook("settled")

    def close(self):
        """Archive a settled record (no clobber) and remove it; refuse anything else."""
        rec = self.record()
        if rec is None:
            return True
        if rec["state"] != "settled":
            return False
        left = self.owners(rec)
        if left is None or left:
            return False
        arch = os.path.join(self.root, "workers")
        if not os.path.isdir(arch):
            os.makedirs(arch)
            _fsync_dir(self.root)
        dest = os.path.join(arch, rec["key"] + ".json")
        body = json.dumps(rec, indent=1, sort_keys=True)
        if os.path.exists(dest):
            with open(dest) as f:
                if f.read() != body:
                    raise RuntimeError(f"a different archived worker record exists for {rec['key']}")
        else:
            tmp = dest + ".new"
            with open(tmp, "w") as f:
                f.write(body)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.link(tmp, dest)             # fails rather than replace an existing archive
            finally:
                os.remove(tmp)
            _fsync_dir(arch)
        self.hook("archived")
        os.remove(self.path)
        _fsync_dir(self.root)
        self.hook("removed")
        return True
