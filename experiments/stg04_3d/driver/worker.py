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

Startup containment. Between fork and exec (Popen's preexec hook) the child asks the kernel to
kill it when its controller dies (PR_SET_PDEATHSIG) and never execs if the controller is already
gone; the controller is the reaper of its workers' orphans (PR_SET_CHILD_SUBREAPER). The child
then does no work until `gate()` passes, the first act of the worker entry: the same death
signal, the controller still its parent, its marker this record's, and the record running with
its own pid and start identity, all checked against min(the startup window, the absolute
deadline) immediately before it returns. Past that, or on any mismatch, it exits with GATE_RC
having touched nothing. The controller refuses a late bind (at or after that time) as authority:
it kills the child through a pidfd, waits for it, and leaves the record spawning.

Ownership. The bound leader is pinned first and its start identity proved; it anchors the
classification while it holds its pid (a zombie included). Every candidate is pinned by a pidfd
before its /proc reads and counted only if it still answers a null signal afterwards: a process
with the marker (the record's real path and nonce), or a member of the worker's group or session
while the anchor is pinned and alive for the whole classification. With the leader gone,
marker-free members are ambiguous: unknown, never signalled. When another process holds the
leader's pid, the old group and session are provably empty (Linux never reuses a pid that names
a live group or session). An empty scan is accepted only with the kernel's atomic word that the
worker's group is empty (a null killpg), since one /proc listing cannot see a child forked after
it. The worker's contract: its descendants stay in its group and keep the environment. Unknown
ownership (None) pauses. Signals go only through freshly pinned pidfds, re-pinned and
re-validated in each round; no bare pid or group is ever signalled.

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
import sys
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


def is_subreaper():
    """Whether this process is a child subreaper now (PR_GET_CHILD_SUBREAPER)."""
    libc = ctypes.CDLL(None, use_errno=True)
    v = ctypes.c_int(0)
    if libc.prctl(37, ctypes.byref(v), 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "PR_GET_CHILD_SUBREAPER")
    return bool(v.value)


def _subreaper(on=True):
    """Make this controller the reaper of its orphaned descendants (PR_SET_CHILD_SUBREAPER), so a
    worker's descendants whose parent exits stay below the controller instead of passing to init.
    It is process-wide: every orphan below the controller comes to it, Enzo's too (open for 2b-2)."""
    libc = ctypes.CDLL(None, use_errno=True)
    return libc.prctl(36, 1 if on else 0, 0, 0, 0) == 0


def _reap_own_zombies(pgid, held, skip=(), proc="/proc"):
    """Wait for this process's own exited children in the worker's group, so a dead member that
    reparented here is not taken for a live one. Called only with the group authenticated: `held`
    is the pinned, identity-proved leader's liveness, checked after each zombie's group is read
    and before it is waited for; while the leader holds its pid, a process in that group is the
    worker's (Dots, Dec 26 22:36 UTC item 3b). A zombie's group cannot change, and our child's pid
    cannot be reused before we wait for it. `skip` (the leader, which its Popen waits for) is
    never waited for, and nothing outside the authenticated group is touched."""
    me = os.getpid()
    try:
        names = os.listdir(proc)
    except OSError:
        return
    for name in names:
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc, name, "stat")) as f:
                text = f.read()
        except OSError:
            continue
        rest = text[text.rindex(")") + 2:].split()
        if rest[0] == "Z" and int(rest[1]) == me and int(rest[2]) == pgid and int(name) not in skip:
            if not held():
                return                         # the group is no longer provably the worker's
            try:
                os.waitpid(int(name), os.WNOHANG)
            except ChildProcessError:
                pass


def _group_empty(pgid, _probe=os.killpg):
    """The kernel's atomic word that no process is in the group (a zombie still counts). A null
    signal: nothing is delivered."""
    try:
        _probe(pgid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    return False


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
    want = {"key", "save", "nonce", "state", "started", "deadline", "bind", "anchor"}
    origin = rec.get("state_found") if state in ("ended", "settled") else state
    if origin in ("spawning", "running"):
        want |= {"spawning_at"}
    if origin == "running":                    # bound: its identity is part of the record
        want |= {"pid", "sid", "start_identity"}
    if state in ("ended", "settled"):
        want |= {"state_found", "reconciled", "charge_s"}
    if set(rec) != want:
        return [f"fields {sorted(rec)}"]
    p = []
    m = _KEY.match(rec["key"]) if isinstance(rec["key"], str) else None
    if m is None or not (isinstance(rec["save"], int) and not isinstance(rec["save"], bool)
                         and rec["save"] == int(m.group(1))):
        p.append("key or save")
    if not (isinstance(rec["nonce"], str) and len(rec["nonce"]) == 32 and set(rec["nonce"]) <= _HEX):
        p.append("nonce")
    if not (isinstance(rec["bind"], dict) and all(isinstance(k, str) for k in rec["bind"])):
        p.append("binding")
    s, d = rec["started"], rec["deadline"]
    if not (_num(s) and _num(d) and s <= d <= s + DAY_S):
        p.append("start or deadline")
    if anchor_problems(rec["anchor"]):
        p.append("clock anchor")
    if "spawning_at" in want and not (_num(rec["spawning_at"]) and _num(s) and rec["spawning_at"] >= s):
        p.append("spawning time")
    if "pid" in rec:
        if not (_pos(rec["pid"]) and _pos(rec["sid"]) and rec["sid"] == rec["pid"] and _pos(rec["start_identity"])):
            p.append("process identity")
    if state in ("ended", "settled"):
        r, c = rec["reconciled"], rec["charge_s"]
        if not (_num(r) and _num(c) and _num(s) and r >= s and c == r - s) or rec["state_found"] not in STATES[:3] \
                or ("spawning_at" in rec and _num(rec["spawning_at"]) and r < rec["spawning_at"]):
            p.append("reconciliation")
    return p


def anchor_problems(a):
    """Whether a record's clock anchor (the run ledger's {boot, wall0, boot0}) is of its exact
    shape; [] when it is. A missing or malformed anchor is never replaced by a guess (W2b-2)."""
    if not (isinstance(a, dict) and set(a) == {"boot", "wall0", "boot0"} and isinstance(a["boot"], str)
            and a["boot"] and _num(a["wall0"]) and _num(a["boot0"])):
        return ["anchor"]
    return []


def real_anchor():
    """An anchor for wall time on this boot (owners outside a run's ledger: unit tests)."""
    from experiments.stg04_3d.driver import ledger as lg
    return {"boot": lg._boot_id(), "wall0": time.time(), "boot0": lg._boottime()}


SHIM = os.path.join(os.path.dirname(os.path.realpath(__file__)), "contain.py")


def _sha256(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


SHIM_SHA256 = _sha256(SHIM)
REQUIRE_SINGLE_THREAD = True   # the parent-death signal follows the forking thread; tests that
                               # drive a launch from a helper thread set this, and only they


def shim_argv(role, marker, argv, env):
    """The command that starts `argv` through the exec shim (driver/contain.py), by absolute,
    verified paths, from a single-threaded controller; the shim's parent checks go into `env`.
    Raises RuntimeError, before anything is started, when any of that does not hold."""
    import threading
    if REQUIRE_SINGLE_THREAD and threading.active_count() != 1:
        raise RuntimeError("the controller must be single-threaded when it starts a child")
    python = os.path.realpath(sys.executable)
    if not (os.path.isabs(argv[0]) and os.access(python, os.X_OK) and os.path.isfile(SHIM)
            and _sha256(SHIM) == SHIM_SHA256):
        raise RuntimeError("the exec shim, its interpreter or the program is not the verified one")
    me = os.getpid()
    env.update({"STG04_PARENT_PID": str(me), "STG04_PARENT_START": str(start_identity(me))})
    return [python, "-I", SHIM, role, marker, "--"] + list(argv)


def _pdeathsig():
    libc = ctypes.CDLL(None, use_errno=True)
    return libc.prctl(1, signal.SIGKILL, 0, 0, 0) == 0         # PR_SET_PDEATHSIG


def gate(env=None, clock=None, sleep=time.sleep, proc="/proc", exit=os._exit, pdeathsig=_pdeathsig,
         project=None):
    """The worker's first act (see the module notes). Returns when this process may work;
    otherwise exits with GATE_RC having touched nothing. Its time is the run ledger's coordinate,
    read only from the record's anchor (`project`), never wall time (W2b-2); another boot, a
    malformed anchor or a boot clock behind it exits. `clock` replaces the projection in unit
    tests of the gate alone."""
    env = os.environ if env is None else env
    try:
        box = None
        if clock is None:
            from experiments.stg04_3d.driver import ledger as lg
            project = project or lg.project
            box = {}

            def clock():
                return project(box["anchor"])     # a LedgerError exits below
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
                if box is not None:
                    if box.setdefault("anchor", rec["anchor"]) != rec["anchor"]:
                        exit(GATE_RC)                          # its anchor changed under it
                if rec["state"] == "intent":
                    exit(GATE_RC)
                if window is None:
                    window = rec["spawning_at"] + STARTUP_S
                if rec["state"] == "running":
                    if rec["pid"] == me and rec["start_identity"] == mine and os.getppid() == parent \
                            and clock() < min(window, rec["deadline"]):
                        return                         # bound in time: may work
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


class SpawnRefused(RuntimeError):
    """The spawn was refused before its spawning record was written: no process was asked for."""


class WorkerOwner:
    """The worker's durable ownership record under `root` (see the module notes)."""

    def __init__(self, root, clock=time.time, proc="/proc", identity=start_identity, stat=_stat,
                 environ=_environ, pin=pin, popen=subprocess.Popen, grace_s=10.0, sleep=time.sleep,
                 hook=None, listdir=os.listdir, group_empty=None, anchor=None):
        self.root, self.clock, self.proc = root, clock, proc
        self.anchor = anchor or real_anchor       # () -> the clock anchor a new record carries
        self.identity, self.stat, self.environ, self.pin = identity, stat, environ, pin
        self.listdir = listdir
        self.group_empty = group_empty or _group_empty
        self.subreaper = lambda on=True: _subreaper(on)
        self.monotonic = time.monotonic
        self.reap_zombies = lambda n, held, skip: _reap_own_zombies(n, held, skip, self.proc)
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

    def begin(self, key, save, budget_left_s=None, started=None, bind=None, deadline=None, anchor=None):
        """Write the intent before anything is spawned. Refused over an open record. `started`:
        the try's own start, when the parent began the try earlier (its charge and deadline then
        run from there); never later than now. `deadline` and `anchor`: the try's ledger interval's
        fixed deadline and the ledger's clock anchor, taken exactly (W2b-2); without them the
        deadline runs from the start on the budget left and the anchor is the owner's."""
        if os.path.exists(self.path):
            raise RuntimeError("a worker record is already open; it must be reconciled and closed first")
        now = self.clock()
        if deadline is not None:
            if started is None or float(started) > now:
                raise RuntimeError("a fixed deadline needs the try's own start, already passed")
            t0, d = float(started), float(deadline)
        else:
            t0 = now if started is None else min(float(started), now)
            d = self.deadline_s(t0, budget_left_s)
        return self._write({"key": key, "save": int(save), "nonce": secrets.token_hex(16), "state": "intent",
                            "started": t0, "deadline": d, "bind": dict(bind or {}),
                            "anchor": dict(anchor if anchor is not None else self.anchor())})

    def spawn(self, argv, cwd=None, env=None, boundary=None, work_end=None, final_clock=None):
        """Mark the record spawning, start the worker as a new session's (and group's) leader with
        the marker, and bind it. Returns the Popen object. Call it from the controller's main
        thread: the parent-death signal follows the thread that forked. Every refusal before the
        spawning record is written is a SpawnRefused (no process was asked for); `boundary()`, the
        caller's last check (its deadline and the ledger's admission), runs after all preparation,
        before that record, and again after it, immediately before Popen (W2b-2; Dots, Dec 31 00:28
        UTC, item 2, and Jan 2 09:28 UTC, item 2): a refusal the second time is a StopRun."""
        try:
            rec = self.record()
        except (OSError, ValueError) as e:
            raise SpawnRefused(f"the worker record cannot be read ({e}); nothing is spawned") from e
        if rec is None or rec["state"] != "intent":
            raise SpawnRefused("no worker intent to spawn under")
        if self.clock() >= rec["deadline"]:
            raise SpawnRefused("the worker's deadline has passed; nothing is spawned")
        if not self.subreaper():
            raise SpawnRefused("the controller cannot become its workers' reaper; nothing is spawned")
        self._reaping = True                   # undone when the record closes (2b-1: no Enzo beside it)
        from experiments.stg04_3d.driver import launch_env as le
        parent = os.getpid()
        marks = {WORKER_ENV: self.marker(rec), PARENT_ENV: str(parent), RECORD_ENV: self.path}
        if env is None:                        # the bound launch environment, never this process's own
            if not le._BOUND and "STG04_SHIM_HOLD" in os.environ:   # a unit test's hold point only
                marks["STG04_SHIM_HOLD"] = os.environ["STG04_SHIM_HOLD"]
            e = le.for_launch(marks)
        else:                                  # a caller's own: refused when it is not the bound one
            if le._BOUND and le.problems(env, le._BOUND):
                raise SpawnRefused("the worker's environment is not the run's bound environment")
            e = dict(env, **marks)
        # no preexec_fn: the child starts through the exec shim, which sets the parent-death
        # signal, checks the controller's pid and start time, its own session and marker, and
        # waits for this record's bind before it execs the worker (Dots, Dec 27 06:39 UTC, item 1);
        # its paths and the single thread are checked before the record says spawning
        try:
            cmd = shim_argv("worker", self.marker(rec), argv, e)
        except Exception as x:
            raise SpawnRefused(f"the worker's launch could not be prepared ({x}); nothing is spawned") from x
        if boundary is not None:
            try:
                boundary()
            except Exception as x:
                raise SpawnRefused(f"refused at the spawn's boundary: {x}") from x
        rec = self._write(dict(rec, state="spawning", spawning_at=self.clock()))
        self.hook("spawning-written")
        try:
            # the final admission after the durable write, immediately before Popen: the exact key
            # and the work time left, again, and the absolute deadline; a refusal here keeps the
            # spawning record and pauses, resolved by reconciliation (Dots, Jan 2 09:28 UTC, item 2)
            if boundary is not None:
                boundary()
            # the last reading before Popen, against the earlier of the caller's work cutoff and
            # the absolute deadline (Dots, Jan 2 09:58 and 11:34 UTC)
            limit = rec["deadline"] if work_end is None else min(float(work_end), rec["deadline"])
            if (final_clock or self.clock)() >= limit:
                raise RuntimeError("the worker's work cutoff or deadline passed after its spawning record")
            return self._launch(rec, cmd, cwd, e)
        except Exception as x:
            # from here a process may exist: never "not launched"; the record stands for its
            # ownership, and the caller pauses (W2b-2; Dots, 00:28 UTC, item 2)
            from experiments.stg04_3d.driver import chain
            if isinstance(x, chain.StopRun):
                raise
            raise chain.StopRun(f"the worker's spawn failed after its spawning record ({x}): its "
                                "ownership is resolved from the record") from x

    def _launch(self, rec, cmd, cwd, e):
        p = self.popen(cmd, cwd=cwd, env=e, start_new_session=True)
        self._child = p
        self.hook("spawned")
        st = self.stat(p.pid, self.proc)
        late = self.clock() >= self.authority_ends(rec)
        if st is None or st[0] in ("Z", "X") or late:
            if late:                           # a late bind is no authority to work: stop it
                h = self.pin(p.pid)
                if h is not None:
                    h.send(signal.SIGKILL)
                    h.close()
            try:                               # collected (it never passed the gate); bounded
                p.wait(timeout=max(0.0, min(self.grace_s, rec["deadline"] - self.clock())))
            except subprocess.TimeoutExpired:
                pass                           # left to the scan
            return p                           # left spawning: resolved by the scan and window
        self._write(dict(rec, state="running", pid=p.pid, sid=p.pid, start_identity=st[3]))
        self.hook("bound")
        return p

    @staticmethod
    def authority_ends(rec):
        """The end of the window in which a bind gives authority to work: the startup window or
        the absolute deadline, whichever comes first."""
        return min(rec["spawning_at"] + STARTUP_S, rec["deadline"])

    # -- what may still run --------------------------------------------------------------------
    def _anchor(self, rec):
        """The bound leader: ("live", pin) while the process at its pid has its start identity
        (a zombie included: it still holds the pid, so its session and group); ("reused", None)
        when another process holds the pid, which proves the old session and group are empty;
        ("gone", None) when nothing holds it; ("unbound", None) with no pid. Raises OSError when
        that cannot be told."""
        n = rec.get("pid")
        if not n:
            return "unbound", None
        h = self.pin(n)
        if h is None:
            return "gone", None
        try:
            st = self.stat(n, self.proc)
        except OSError:
            h.close()
            raise
        if not h.alive() or st is None:
            h.close()
            return "gone", None
        if st[3] == rec["start_identity"]:
            return "live", h
        h.close()
        return "reused", None

    def _candidates(self, rec):
        """Pins on every process that is the worker's, each validated after pinning; None when
        that cannot be told. Each entry: (pin, why). Marker-free members of the worker's group or
        session count only while the bound leader is pinned and identity-proved for the whole
        classification; with the leader gone they are ambiguous, so unknown. An empty result is
        accepted only with the kernel's atomic word that the worker's group is empty."""
        if not os.path.isdir(self.proc):
            return None
        want = f"{WORKER_ENV}={self.marker(rec)}".encode()
        n = rec.get("pid")
        try:
            anchor, lead = self._anchor(rec)
        except OSError:
            return None
        if anchor == "live":
            self.reap_zombies(n, lead.alive, skip=(n,))   # only inside the authenticated group
        me, found = os.getuid(), []
        held = [lead]                          # each handle is closed exactly once

        def release():
            if held[0] is not None:
                held[0].close()
                held[0] = None

        def fail():
            for h, _ in found:
                h.close()
            found.clear()
            release()
            return None
        try:
            names = self.listdir(self.proc)
        except OSError:
            return fail()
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
            elif n and (st[1] == n or st[2] == n) and anchor != "reused":
                if anchor == "live" and lead.alive():
                    why = "group"              # the leader holds n throughout: n is the worker's
                else:
                    h.close()
                    return fail()              # the leader is gone: not provably the worker's
            if why is None:
                h.close()
            else:
                found.append((h, why))
        if lead is not None:
            still = lead.alive()
            if not still and any(w_ == "group" for _, w_ in found):
                return fail()                  # the anchor died during the classification
            if not found and still:
                self.reap_zombies(n, lead.alive, skip=(n,))   # members that died meanwhile
                self._wait_leader(n, lead)     # an exited leader is waited for last, not counted
            release()
        if not found and n and anchor != "reused" and not self.group_empty(n):
            return None                        # something in the group was not seen
        return found

    def _wait_leader(self, n, lead):
        """The identity-proved leader has exited: wait for it if it is ours to wait for. Through its
        Popen when this controller spawned it; directly when it is an orphan that reparented to
        this controller (its subreaper). Its pin is held, so the pid is still the leader's."""
        child = getattr(self, "_child", None)
        if child is not None and child.pid == n:
            child.poll()
            return
        if self.proc != "/proc":
            return
        try:
            with open(os.path.join(self.proc, str(n), "stat")) as f:
                text = f.read()
        except OSError:
            return
        rest = text[text.rindex(")") + 2:].split()
        if rest[0] == "Z" and int(rest[1]) == os.getpid() and lead.alive():
            try:
                os.waitpid(n, os.WNOHANG)
            except ChildProcessError:
                pass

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

    def reap(self, deadline=None):
        """TERM, then KILL after the grace period, through freshly pinned and validated handles
        only; each wait is bounded by the grace period in real elapsed time and by `deadline`
        (the try's absolute deadline). Returns what is still left (None when unknown)."""
        rec = self.record()
        if rec is None:
            return []
        if deadline is None:
            deadline = rec["deadline"]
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
            t0 = self.monotonic()
            while True:                        # real elapsed, and never past the deadline
                left = self.owners(rec)
                if left == []:
                    return left
                room = min(self.grace_s - (self.monotonic() - t0), deadline - self.clock())
                if room <= 0:
                    break
                self.sleep(min(0.1, room))
            if not self.clock() < deadline:
                return self.owners(rec)        # out of time: the record stays, unresolved or not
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
        now = max(self.clock(), rec["started"], rec.get("spawning_at", rec["started"]))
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
            self.hook("linked")
        # the archive's entry is made durable on every route, a replay included, before the
        # open record goes (Dots, Dec 26 22:17 UTC item 3)
        _fsync_dir(arch)
        _fsync_dir(self.root)
        self.hook("archived")
        os.remove(self.path)
        _fsync_dir(self.root)
        self.hook("removed")
        if getattr(self, "_reaping", False):
            self.subreaper(False)              # orphans below the controller go to init again
            if self.subreaper is not None and self.proc == "/proc" and is_subreaper():
                raise RuntimeError("the controller could not stop being its workers' reaper")
            self._reaping = False
        return True
