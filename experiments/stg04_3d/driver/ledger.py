"""The run's time ledger, version 3: a union of immutable keyed intervals (STG-04 step 2b-2,
part 2; Dots, Dec 27 06:39 UTC answer 5 and 09:39 UTC review).

- **One coordinate, never backwards.** Time is the ledger's own coordinate: within a boot, the
  wall time at the boot's anchor plus the CLOCK_BOOTTIME elapsed since it (suspension counts, so
  a suspended host consumes budget and never restores it). The anchor (boot id, wall time,
  boot time) is persisted on the first use in each boot. A new boot anchors at the later of its
  wall time and the last accepted time; a wall time behind the last accepted time across a boot
  cannot be mapped and pauses (ValueError). Within a boot, wall-clock adjustments do not move
  the coordinate at all.
- **Immutable keyed intervals.** `begin` persists an interval's identity (key, owner, start)
  and its cap before the owner's work starts; `settle` fixes its end once. The same key with
  another owner, start or end is a conflict. A replayed begin or settle with the same identity
  returns what was stored, never a larger cap or a fresh end.
- **The total is the union.** `used_s` is the length of the union of all intervals, the open
  ones clipped to now, recomputed whole on every read; charge order cannot change it.
- **One controller.** A Ledger takes an exclusive, nonblocking lock on `<path>.lock` (opened
  close-on-exec, its holder's pid, start time and boot written in it) for its whole life, and
  every call checks it is still the process that took it, so a second controller, or a forked
  child, cannot debit or admit anything (Dots, 09:57 UTC, item 2).
- **Across a boot, only a trusted mapping.** A new boot over an existing ledger is anchored only
  when `trusted_wall` vouches for the wall time (and it is not behind the last accepted time);
  without it the ledger refuses, because `wall >= last_seen` alone cannot show that all the
  downtime is counted (item 3).
- **No migration.** A ledger of an earlier version is refused: there is no authenticated
  pre-overlap baseline to import, so a run directory from before the manifest is started fresh.
"""
import fcntl
import json
import math
import os
import stat
import time
import weakref

_LIVE = weakref.WeakSet()       # every Ledger of this process: a forked child drops their locks


def _after_fork_in_child():
    for led in list(_LIVE):
        led._drop_inherited()


os.register_at_fork(after_in_child=_after_fork_in_child)

VERSION = 3
DAY_S = 86400.0
FIELDS = {"version", "run", "budget_s", "anchor", "last_seen", "intervals", "used_s"}
IV_FIELDS = {"owner", "start", "cap_s", "deadline", "end"}


class LedgerError(ValueError):
    """The ledger cannot be trusted or the request conflicts with it: the caller pauses."""


def _boot_id():
    with open("/proc/sys/kernel/random/boot_id") as f:
        return f.read().strip()


def _boottime():
    return time.clock_gettime(time.CLOCK_BOOTTIME)


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def union_s(spans):
    """The length of the union of [start, end] spans; independent of their order."""
    total, cur = 0.0, None
    for a, b in sorted(spans):
        if cur is None or a > cur[1]:
            if cur is not None:
                total += cur[1] - cur[0]
            cur = [a, b]
        else:
            cur[1] = max(cur[1], b)
    if cur is not None:
        total += cur[1] - cur[0]
    return total


def project(anchor, boot_id=_boot_id, boottime=_boottime):
    """A read-only reading of the ledger's coordinate from its anchor, for a child process: the
    anchor's wall time plus the CLOCK_BOOTTIME elapsed since it. Another boot, a malformed
    anchor or a boot clock behind the anchor is a LedgerError (the child refuses to work); it
    never falls back to wall time and never writes anything."""
    if not (isinstance(anchor, dict) and set(anchor) == {"boot", "wall0", "boot0"}
            and isinstance(anchor["boot"], str) and anchor["boot"] and _num(anchor["wall0"])
            and _num(anchor["boot0"])):
        raise LedgerError("no valid clock anchor")
    if boot_id() != anchor["boot"]:
        raise LedgerError("another boot than the anchor's: the time cannot be mapped")
    b = boottime()
    if not _num(b) or b < anchor["boot0"]:
        raise LedgerError("the boot clock is behind the anchor")
    return anchor["wall0"] + (b - anchor["boot0"])


class Ledger:
    def __init__(self, path, budget_s, run, wall=time.time, boottime=_boottime, boot_id=_boot_id,
                 trusted_wall=None):
        if not (_num(budget_s) and budget_s > 0):
            raise LedgerError("the budget must be a finite, positive number of seconds")
        if not (isinstance(run, dict) and run.get("nonce") and run.get("role")):
            raise LedgerError("the ledger needs the run manifest's nonce and role")
        self.path = os.path.realpath(path)       # bound to the canonical run directory
        self.budget_s, self.run = float(budget_s), {"nonce": run["nonce"], "role": run["role"]}
        self.wall, self.boottime, self.boot_id, self.trusted_wall = wall, boottime, boot_id, trusted_wall
        self._lock()
        if os.path.exists(path):
            try:
                self.st = self._load()
            except BaseException:
                self.close()
                raise
        else:
            self.st = {"version": VERSION, "run": dict(self.run), "budget_s": self.budget_s,
                       "anchor": None, "last_seen": None, "intervals": {}, "used_s": 0.0}

    # -- the one controller ---------------------------------------------------------------
    def _lock(self):
        self.lock_path = self.path + ".lock"
        fd = os.open(self.lock_path, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            os.close(fd)
            raise LedgerError(f"another controller holds the ledger ({self._holder()})") from e
        self.lock_fd, self.lock_pid = fd, os.getpid()
        st = os.fstat(fd)
        self.lock_id = (st.st_dev, st.st_ino)
        _LIVE.add(self)
        try:
            with open(f"/proc/{self.lock_pid}/stat") as f:
                start = f.read().rsplit(")", 1)[1].split()[19]
        except OSError:
            start = None
        os.ftruncate(fd, 0)
        os.pwrite(fd, json.dumps({"pid": self.lock_pid, "start": start, "boot": self.boot_id()}).encode(), 0)
        os.fsync(fd)

    def _holder(self):
        try:
            with open(self.lock_path) as f:
                return f.read().strip() or "unknown"
        except OSError:
            return "unknown"

    def _owned(self):
        """Before every protected effect: this process took the lock, and the lock file at the
        path is still the very inode it locked (a removed or replaced lock file would let a second
        controller lock another inode; the lock file is never unlinked during a run)."""
        if self.lock_fd is None or os.getpid() != self.lock_pid:
            raise LedgerError("this process does not hold the ledger's lock (closed, or a forked child)")
        try:
            held, here = os.fstat(self.lock_fd), os.lstat(self.lock_path)
        except OSError as e:
            raise LedgerError(f"the ledger's lock file cannot be checked: {e}") from e
        if not (stat.S_ISREG(here.st_mode) and (here.st_dev, here.st_ino) == self.lock_id
                and (held.st_dev, held.st_ino) == self.lock_id):
            raise LedgerError("the ledger's lock file was removed or replaced: another controller "
                              "could hold it now")

    def _drop_inherited(self):
        """In a forked child: close the inherited descriptor without unlocking (the lock belongs to
        the parent, which keeps it); the child's instance can do nothing after."""
        fd, self.lock_fd = getattr(self, "lock_fd", None), None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def close(self):
        """Releases the lock (a controller's end); the instance can do nothing after."""
        if getattr(self, "lock_fd", None) is None:
            return
        if os.getpid() != self.lock_pid:         # never unlock a lock this process did not take
            self._drop_inherited()
            return
        fcntl.flock(self.lock_fd, fcntl.LOCK_UN)
        os.close(self.lock_fd)
        self.lock_fd = None

    # -- the file -------------------------------------------------------------------------
    def _load(self):
        try:
            with open(self.path) as f:
                st = json.load(f)
        except (OSError, ValueError) as e:
            raise LedgerError(f"the ledger cannot be read: {e}") from e
        bad = self._problems(st)
        if bad:
            raise LedgerError("the ledger does not hold: " + "; ".join(bad))
        return st

    def _problems(self, st):
        if not isinstance(st, dict) or "version" not in st:
            return ["not a version-3 ledger (an earlier ledger is not migrated)"]
        if st.get("version") != VERSION:
            return [f"version {st.get('version')!r}, not {VERSION} (an earlier ledger is not migrated)"]
        if set(st) != FIELDS:
            return ["its fields"]
        p = []
        if st["run"] != self.run:
            p.append("another run's manifest")
        if st["budget_s"] != self.budget_s:
            p.append("another budget")
        a = st["anchor"]
        if a is not None and not (isinstance(a, dict) and set(a) == {"boot", "wall0", "boot0"}
                                  and isinstance(a["boot"], str) and _num(a["wall0"]) and _num(a["boot0"])):
            p.append("its clock anchor")
        seen = st["last_seen"]
        if seen is not None and not _num(seen):
            p.append("its last accepted time")
        ivs = st["intervals"]
        if not isinstance(ivs, dict):
            return p + ["its intervals"]
        for k, iv in ivs.items():
            if not (isinstance(k, str) and k and isinstance(iv, dict) and set(iv) == IV_FIELDS
                    and isinstance(iv["owner"], str) and iv["owner"]
                    and all(_num(iv[f]) for f in ("start", "cap_s", "deadline"))
                    and 0 <= iv["cap_s"] <= DAY_S and iv["deadline"] == iv["start"] + iv["cap_s"]
                    and (iv["end"] is None or (_num(iv["end"]) and iv["end"] >= iv["start"]))
                    and (seen is not None and iv["start"] <= seen
                         and (iv["end"] is None or iv["end"] <= seen))):
                p.append(f"interval {k!r}")
        if not p and (ivs and (a is None or seen is None)):
            p.append("intervals with no clock")
        if not p:
            want = self._used(st, seen)
            if not (_num(st["used_s"]) and abs(st["used_s"] - want) <= 1e-6 * max(1.0, want)):
                p.append("its total is not the union of its intervals")
        return p

    @staticmethod
    def _used(st, now):
        if now is None:
            return 0.0
        return union_s([(iv["start"], now if iv["end"] is None else iv["end"])
                        for iv in st["intervals"].values()])

    def _write(self, st):
        bad = self._problems(st)
        if bad:                                  # never write what would not load
            raise LedgerError("refused to write a ledger that does not hold: " + "; ".join(bad))
        self._owned()
        tmp = self.path + ".new"
        with open(tmp, "w") as f:
            json.dump(st, f, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)
        d = os.open(os.path.dirname(os.path.abspath(self.path)), os.O_RDONLY)
        try:
            os.fsync(d)
        finally:
            os.close(d)
        self.st = st

    def check(self):
        """The file and this process agree, checked whole; LedgerError otherwise."""
        self._owned()
        if not os.path.exists(self.path):
            if self.st["intervals"] or self.st["anchor"] is not None:
                raise LedgerError("the ledger is gone")
            return
        if self._load() != json.loads(json.dumps(self.st, sort_keys=True)):
            raise LedgerError("the ledger on disk is not this run's ledger as written")

    # -- the coordinate -------------------------------------------------------------------
    def _now(self, st):
        """The ledger's time, never behind the last accepted time; anchors a new boot."""
        boot, b, w = self.boot_id(), self.boottime(), self.wall()
        if not (_num(b) and _num(w) and isinstance(boot, str) and boot):
            raise LedgerError("the clocks gave no finite time")
        a, seen = st["anchor"], st["last_seen"]
        if a is not None and a["boot"] == boot:
            if b < a["boot0"]:
                raise LedgerError("the boot clock ran backwards within one boot")
            now = a["wall0"] + (b - a["boot0"])
        else:                                    # a new boot (or the first use): anchor it
            if a is not None:                    # a boot after the ledger's: only a trusted mapping
                tw = self.trusted_wall() if self.trusted_wall is not None else None
                if tw is None or not _num(tw):
                    raise LedgerError("a new boot since the ledger's last time, and no trusted wall "
                                      "time: the downtime cannot be shown to be counted")
                w = tw
            if seen is not None and w < seen:
                raise LedgerError(f"the wall clock ({w:.3f}) is behind the last accepted time "
                                  f"({seen:.3f}) across a boot: the time cannot be mapped")
            st["anchor"] = {"boot": boot, "wall0": w, "boot0": b}
            now = w
        if seen is not None and now < seen:      # never within a boot; kept as a guard
            raise LedgerError("the ledger's time would move backwards")
        st["last_seen"] = now
        return now

    def now(self):
        """The current coordinate, accepted durably (the high-water mark moves only forward)."""
        self.check()
        st = json.loads(json.dumps(self.st))
        t = self._now(st)
        st["used_s"] = self._used(st, t)
        self._write(st)
        return t

    # -- intervals ------------------------------------------------------------------------
    def begin(self, key, owner, cap_s=DAY_S, deadline=None, start=None, after=None):
        """Open interval `key` for `owner` at now, durably, before its work starts; returns it
        ({owner, start, cap_s, deadline, end}). Its cap is the least of cap_s, the budget left
        at now (open siblings counted to now) and the absolute deadline given. A replayed
        begin with the same key and owner returns the stored interval unchanged; another owner
        is a conflict, and so is a replay whose `start` (the start the caller recorded) is not
        the stored one. With `after`, the interval starts where that settled interval ended (a
        preflight that becomes its attempt: one boundary, no gap and no overlap)."""
        if not (isinstance(key, str) and key and isinstance(owner, str) and owner):
            raise LedgerError("an interval needs a key and an owner")
        if not (_num(cap_s) and 0 <= cap_s <= DAY_S):
            raise LedgerError(f"a cap must be between 0 and {DAY_S:g} s")
        if deadline is not None and not _num(deadline):
            raise LedgerError("the absolute deadline must be finite")
        self.check()
        st = json.loads(json.dumps(self.st))
        iv = st["intervals"].get(key)
        if iv is not None:
            if iv["owner"] != owner:
                raise LedgerError(f"interval {key!r} belongs to {iv['owner']!r}, not {owner!r}")
            if start is not None and start != iv["start"]:
                raise LedgerError(f"interval {key!r} began at {iv['start']!r}, not {start!r}")
            if after is not None:
                prev = st["intervals"].get(after)
                if prev is None or prev["end"] != iv["start"]:
                    raise LedgerError(f"interval {key!r} does not start where {after!r} ended")
            if iv["end"] is None:                # an open interval: its constraints cannot change
                tighter = min(iv["start"] + float(cap_s),
                              deadline if deadline is not None else math.inf)
                if tighter < iv["deadline"]:
                    raise LedgerError(f"interval {key!r} began with a deadline of {iv['deadline']!r}; "
                                      f"a replay asking for {tighter!r} conflicts with it")
            self.now()                           # the clock still moves forward on a replay
            return dict(self.st["intervals"][key])   # a settled one: its receipt, nothing more
        if start is not None:
            raise LedgerError(f"interval {key!r} was never begun, so it has no recorded start")
        t = self._now(st)
        s0 = t
        if after is not None:
            prev = st["intervals"].get(after)
            if prev is None or prev["end"] is None:
                raise LedgerError(f"interval {after!r} is not settled, so nothing can start at its end")
            s0 = prev["end"]
            # the predecessor's fixed deadline carries over: a handoff never restarts the cap
            deadline = prev["deadline"] if deadline is None else min(deadline, prev["deadline"])
        st["intervals"][key] = {"owner": owner, "start": s0, "cap_s": 0.0, "deadline": s0, "end": None}
        left = self.budget_s - self._used(st, t)     # this interval's own span to now counted
        cap = max(0.0, min(float(cap_s), (t + left) - s0,
                           (deadline - s0) if deadline is not None else math.inf))
        st["intervals"][key].update(cap_s=cap, deadline=s0 + cap)
        st["used_s"] = self._used(st, t)
        self._write(st)
        return dict(st["intervals"][key])

    def settle(self, key, owner, end=None):
        """Fix interval `key`'s end, once: `end` is a time already accepted, or None for now.
        Returns (interval, True) when this call settled it, (interval, False) when it was
        settled before with the same end (a replay). A different end, an end before the start
        or after the last accepted time, or another owner is a conflict."""
        self.check()
        st = json.loads(json.dumps(self.st))
        iv = st["intervals"].get(key)
        if iv is None:
            raise LedgerError(f"interval {key!r} was never begun")
        if iv["owner"] != owner:
            raise LedgerError(f"interval {key!r} belongs to {iv['owner']!r}, not {owner!r}")
        if iv["end"] is not None:
            if end is None or end != iv["end"]:
                raise LedgerError(f"interval {key!r} was settled at {iv['end']!r}; a new end is a conflict")
            return dict(iv), False
        t = self._now(st)
        e = t if end is None else end
        if not (_num(e) and iv["start"] <= e <= t):
            raise LedgerError(f"interval {key!r}: the end {e!r} is outside its start and now")
        iv["end"] = e
        st["used_s"] = self._used(st, t)
        self._write(st)
        return dict(iv), True

    def interval(self, key):
        """The stored interval, or None: recovery reuses its end instead of choosing a new one."""
        self.check()
        iv = self.st["intervals"].get(key)
        return None if iv is None else dict(iv)

    def used_s(self):
        """The union's length to now, open intervals included."""
        self.check()
        st = json.loads(json.dumps(self.st))
        t = self._now(st)
        st["used_s"] = self._used(st, t)
        self._write(st)
        return st["used_s"]

    def remaining_s(self):
        return self.budget_s - self.used_s()

    def left_for(self, key):
        """Seconds left to interval `key`'s own fixed deadline, or to the budget, whichever is
        nearer (never negative)."""
        self.check()
        st = json.loads(json.dumps(self.st))
        iv = st["intervals"].get(key)
        if iv is None:
            raise LedgerError(f"interval {key!r} was never begun")
        t = self._now(st)
        st["used_s"] = self._used(st, t)
        self._write(st)
        if iv["end"] is not None:                # a settled interval gives nothing more
            return 0.0
        return max(0.0, min(iv["deadline"] - t, self.budget_s - st["used_s"]))

    def intervals(self):
        """Every interval, read only ({key: interval}), for a caller's audit of its own keys."""
        self.check()
        return {k: dict(v) for k, v in self.st["intervals"].items()}

    def projection(self):
        """The current boot's anchor ({boot, wall0, boot0}), read only, for a child's clock
        (project): the controller alone accepts and persists time (Dots, Dec 30 19:20 UTC, item 3).
        The anchor is fixed for the boot, so a child computing from it agrees with this ledger."""
        self.check()
        a = self.st.get("anchor")
        if a is None or a["boot"] != self.boot_id():
            self.now()                           # anchors this boot (the controller's own act)
            a = self.st["anchor"]
        return dict(a)

    def peek(self):
        """The current coordinate, read only: this boot's anchor projected with this ledger's own
        boot clock, never below the last accepted time; nothing is written (Dots, Jan 2 11:34
        UTC). With no anchor for this boot it is a LedgerError: only now() anchors a boot."""
        self.check()
        a = self.st.get("anchor")
        if a is None or a["boot"] != self.boot_id():
            raise LedgerError("no clock anchor for this boot to read the time from")
        t = project(a, self.boot_id, self.boottime)
        seen = self.st.get("last_seen")
        return t if seen is None else max(t, seen)

    def admit(self, key, owner):
        """The launch gate: the open interval of this key and owner, with time left, or a
        LedgerError before any process effect. A settled key is never admitted again."""
        self.check()
        iv = self.st["intervals"].get(key)
        if iv is None or iv["owner"] != owner:
            raise LedgerError(f"no open interval {key!r} of {owner!r} to launch under")
        if iv["end"] is not None:
            raise LedgerError(f"interval {key!r} is settled; nothing more runs under it")
        left = self.left_for(key)
        if left <= 0:
            raise LedgerError(f"interval {key!r} has no time left")
        return left
