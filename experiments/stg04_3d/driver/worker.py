"""The analysis worker's ownership record (overlap step 2a; Dots' Crosswalk answers, Dec 26
16:12 and 16:25 UTC).

While Enzo runs the next chunk, the analysis of the save before it may run in a worker process
of its own. The worker writes only its try's candidates, comparison and manifest (step 1); the
parent publishes. This module is the worker's side of ownership, kept apart from Enzo's
in-flight record so that each owner has its own durable record and marker, and one parent
checks both:

- `begin` writes the intent (the try's key, the save, its start time and its deadline) to
  worker.json in the segment root, flushed, renamed into place and the directory flushed,
  before anything is spawned. A second `begin` over an open record is refused.
- `spawn` starts the worker as the leader of a new session (so its group is its own), with the
  marker STG04_WORKER=<record's real path> in its environment, then binds its pid, process
  group and process-start identity (the start time in /proc/<pid>/stat) into the record. A
  death between the intent and the bind leaves a record with no pid; the marker still finds the
  child.
- `owners` lists what may still run for the record: the bound pid while its start identity is
  unchanged (a reused pid is not the worker), its group, and every process carrying the
  marker. None when that cannot be told (no /proc, one of this user's processes unreadable, or
  a bound pid whose identity cannot be read): unknown ownership pauses.
- `deadline_s` runs from the original start: the smaller of 24 hours and what is left of the
  run's budget at that start, so a restart never grants a fresh day.
- `reap` terminates the group and every marked process (TERM, then KILL after a grace period).
- `close` removes the record only when nothing is left (`owners` == []); otherwise, or when
  that cannot be told, the record stays and the close is refused.
- `reconcile`, before any next launch, adoption, release or success: None when no record is
  open; raises chain.StopRun while the worker may still run or when that cannot be told;
  otherwise marks it ended in place and returns what to charge under its key.

`union_s` measures wall time as the union of intervals, so an Enzo chunk and a worker running at
the same time are charged once for the time they overlap.

Written here, run only on yixin after Peter approves the sheet that uses it."""
import json
import os
import signal
import subprocess
import time

WORKER_ENV = "STG04_WORKER"
RECORD = "worker.json"
DAY_S = 24 * 3600.0


def _atomic_json(path, obj):
    tmp = path + ".new"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    fd = os.open(os.path.dirname(path) or ".", os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def start_identity(pid, proc="/proc"):
    """The process's start time in clock ticks since boot (field 22 of /proc/<pid>/stat); None
    when it has exited; raises OSError when it cannot be read."""
    try:
        with open(os.path.join(proc, str(pid), "stat")) as f:
            text = f.read()
    except (FileNotFoundError, ProcessLookupError):
        return None
    # the command name, field 2, is in parentheses and may hold spaces or parentheses
    rest = text[text.rindex(")") + 2:].split()
    if rest[0] in ("Z", "X"):                  # exited, not yet waited for: runs nothing
        return None
    return int(rest[19])                       # field 22 is the 20th after the name


def marked(marker, proc="/proc", env=WORKER_ENV):
    """Pids of live processes whose environment carries this marker; None when the processes
    cannot all be listed (no /proc, or one of this user's processes unreadable)."""
    if not os.path.isdir(proc):
        return None
    want = f"{env}={marker}".encode()
    me, found = os.getuid(), []
    for name in os.listdir(proc):
        if not name.isdigit() or name == "1":
            continue
        try:
            st = os.stat(os.path.join(proc, name))
        except (FileNotFoundError, ProcessLookupError):
            continue
        except OSError:
            return None
        try:
            with open(os.path.join(proc, name, "environ"), "rb") as f:
                envs = f.read().split(b"\0")
        except (FileNotFoundError, ProcessLookupError):
            continue
        except PermissionError:
            if st.st_uid == me:
                return None
            continue
        except OSError:
            return None
        if want in envs:
            try:
                if start_identity(int(name), proc) is None:
                    continue                   # exited, not yet waited for
            except (OSError, ValueError, IndexError):
                return None
            found.append(int(name))
    return found


def _group_alive(pgid, proc="/proc"):
    """Some process of the group still runs (an exited one not yet waited for does not count).
    Without /proc, any member answering a signal counts."""
    if not pgid:
        return False
    if not os.path.isdir(proc):
        try:
            os.killpg(pgid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
    for name in os.listdir(proc):
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc, name, "stat")) as f:
                rest = f.read()
        except OSError:
            continue
        rest = rest[rest.rindex(")") + 2:].split()
        if rest[0] not in ("Z", "X") and int(rest[2]) == int(pgid):
            return True
    return False


def union_s(intervals):
    """Seconds covered by the union of (start, end) intervals; open ends are not allowed."""
    total, end = 0.0, None
    for a, b in sorted((float(a), float(b)) for a, b in intervals if b > a):
        if end is None or a > end:
            total += b - a
            end = b
        elif b > end:
            total += b - end
            end = b
    return total


class WorkerOwner:
    """The worker's durable ownership record under `root` (see the module notes)."""

    def __init__(self, root, clock=time.time, proc="/proc", marked=marked, identity=start_identity,
                 group_alive=_group_alive, popen=subprocess.Popen, grace_s=10.0, sleep=time.sleep):
        self.root, self.clock, self.proc = root, clock, proc
        self.marked, self.identity, self.group_alive = marked, identity, group_alive
        self.popen, self.grace_s, self.sleep = popen, grace_s, sleep
        self.path = os.path.join(root, RECORD)
        self.marker = os.path.realpath(self.path)

    # -- the record ----------------------------------------------------------------------------
    def record(self):
        """The open record, or None. A record that cannot be read is not None: it raises, so
        the caller pauses rather than taking it for no worker."""
        if not os.path.exists(self.path):
            return None
        with open(self.path) as f:
            rec = json.load(f)
        if not isinstance(rec, dict) or not isinstance(rec.get("key"), str):
            raise ValueError("the worker record is not a record")
        return rec

    def _update(self, **kw):
        rec = self.record()
        rec.update(kw)
        _atomic_json(self.path, rec)
        return rec

    @staticmethod
    def deadline_s(started, budget_left_s):
        """The worker's absolute deadline: from its original start, the smaller of a day and
        what was left of the run's budget then."""
        return float(started) + max(0.0, min(DAY_S, float(budget_left_s)))

    def begin(self, key, save, budget_left_s):
        """Write the intent before anything is spawned. Refused over an open record."""
        if os.path.exists(self.path):
            raise RuntimeError("a worker record is already open; it must be reconciled and closed first")
        now = self.clock()
        rec = {"key": key, "save": int(save), "state": "intent", "started": now,
               "deadline": self.deadline_s(now, budget_left_s), "pid": None, "pgid": None,
               "start_identity": None}
        _atomic_json(self.path, rec)
        return rec

    def spawn(self, argv, cwd=None, env=None):
        """Start the worker under the open intent, in its own session, with the marker; bind
        its pid, group and start identity. Returns the Popen object."""
        rec = self.record()
        if rec is None or rec["state"] != "intent":
            raise RuntimeError("no worker intent to spawn under")
        e = dict(os.environ if env is None else env)
        e[WORKER_ENV] = self.marker
        p = self.popen(argv, cwd=cwd, env=e, start_new_session=True)
        try:
            ident = self.identity(p.pid, self.proc)
        except OSError:
            ident = None
        self._update(state="running", pid=p.pid, pgid=p.pid, start_identity=ident)
        return p

    # -- what may still run --------------------------------------------------------------------
    def owners(self, rec=None):
        rec = self.record() if rec is None else rec
        if rec is None:
            return []
        found = self.marked(self.marker, self.proc)
        if found is None:
            return None
        live = set(found)
        pid = rec.get("pid")
        if pid:
            try:
                ident = self.identity(pid, self.proc)
            except OSError:
                return None                    # a bound pid we cannot identify: uncertain
            want = rec.get("start_identity")
            if ident is not None and want is not None and ident == want:
                live.add(pid)                  # an unbound identity trusts only the marker
            if self._ours(rec, live) and self.group_alive(rec.get("pgid"), self.proc):
                live.add(rec.get("pgid"))
        return sorted(live)

    def _ours(self, rec, live):
        """The recorded group is still the worker's: its leader is the bound worker, or a
        marked process is in it (a pgid reused by another session is never signalled)."""
        pg = rec.get("pgid")
        if not pg:
            return False
        if pg in live:
            return True
        for q in live:
            try:
                if os.getpgid(q) == pg:
                    return True
            except (ProcessLookupError, PermissionError, OSError):
                continue
        return False

    def expired(self, rec=None):
        rec = self.record() if rec is None else rec
        return rec is not None and self.clock() >= float(rec["deadline"])

    def reap(self):
        """Terminate the worker's group and every marked process; KILL what outlives the
        grace period. Returns what is still left (None when that cannot be told)."""
        rec = self.record()
        if rec is None:
            return []
        for sig in (signal.SIGTERM, signal.SIGKILL):
            left = self.owners(rec)
            if left is None or not left:
                return left
            pg = rec.get("pgid")
            if pg and pg in left and self.group_alive(pg, self.proc):
                try:
                    os.killpg(pg, sig)
                except (ProcessLookupError, PermissionError):
                    pass
            for q in left:
                try:
                    os.kill(q, sig)
                except (ProcessLookupError, PermissionError):
                    pass
            waited = 0.0
            while waited < self.grace_s:
                left = self.owners(rec)
                if left is None or not left:
                    return left
                self.sleep(0.1)
                waited += 0.1
        return self.owners(rec)

    def close(self):
        """Remove the record when nothing of the worker is left; otherwise keep it and refuse.
        The closed record is kept beside the try's own files as worker.json."""
        rec = self.record()
        if rec is None:
            return True
        left = self.owners(rec)
        if left is None or left:
            self._update(close_refused=self.clock(), close_owners=left)
            return False
        if rec["state"] not in ("ended",):
            rec["state"] = "closed"
        os.makedirs(os.path.join(self.root, "workers"), exist_ok=True)
        _atomic_json(os.path.join(self.root, "workers", rec["key"] + ".json"), rec)
        os.remove(self.path)
        return True

    def reconcile(self):
        """Before any next launch, adoption, release or success (see the module notes)."""
        from experiments.stg04_3d.driver import chain
        rec = self.record()
        if rec is None:
            return None
        left = self.owners(rec)
        if left is None:
            raise chain.StopRun(f"whether the analysis worker of {rec['key']} still runs cannot be told")
        if left:
            raise chain.StopRun(f"the analysis worker of {rec['key']} (processes {left}) is still running")
        if rec["state"] != "ended":
            now = self.clock()
            rec = self._update(state_found=rec["state"], state="ended", reconciled=now,
                               charge_s=max(0.0, now - float(rec["started"])))
        return {k: rec[k] for k in ("key", "save", "state_found", "started", "reconciled", "charge_s")}
