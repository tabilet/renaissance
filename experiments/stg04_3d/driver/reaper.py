"""The controller's one reaper for Enzo and the analysis worker side by side (overlap step 2b-2,
part 1; Dots' design answers of Dec 27 06:39 UTC, items 2 and 3).

Topology, as measured on Open MPI 4.1.6 (`mpirun -np 2` started as a session leader): mpirun
keeps the session it was started in, and puts each local rank in a process group of its own,
inside that session. So Enzo's processes are its session (sid = the launcher's pid), not its
group; the analysis worker is its own session and group (pid = pgid = sid). Each owner is
registered here by the kernel id that holds all its processes (Enzo: the session; worker: the
group, which is also its session), its leader (pinned by a pidfd, with its start time), and its
exact marker (STG04_ATTEMPT=<attempt> or STG04_WORKER=<record>#<nonce>).

What the reaper guarantees:

- one subreaper lifetime for both owners: set on open, and restored to what it was before (not
  simply cleared) on close, which is refused while an owner is still registered;
- one waiter: it waits only for zombies that are its own children, by pid, never with -1 or
  P_ALL, and only while the zombie's owner is anchored: its leader not yet consumed (alive, or a
  zombie whose status nobody has taken), its pin and start time still proving it. A leader is
  waited for only by its owner (its Popen), after its members are reaped. Children of the
  controller that belong to no owner, marked or not, keep their wait status: they are never
  waited for or signalled;
- classification by evidence (`scan`): a member is in its owner's kernel id; a process with an
  owner's exact marker outside that owner is an escape; a process with two run markers, or
  inside one owner with another's marker, or a child of the controller outside every owner
  whose environment cannot be read, is ambiguous; a zombie's environment cannot be read, so
  zombies are classified by kernel ids alone. Other processes outside every owner whose
  environment cannot be read (here: pid 1) are listed as unreadable, the same stated limit as
  a cleared marker. An escape is pinned and may be stopped; an
  ambiguous process is never signalled, and the run pauses;
- emptiness: a worker group is empty by the kernel's atomic word (a null killpg); a session has
  no such word, so it is empty only after every member found was killed and two consecutive
  scans, the second after the first, find none. A process created after a listing has a parent
  that was alive during it, so it was found; the residual is /proc's listing order across pid
  wrap-around, stated, not hidden.

What it cannot see: a descendant that both left its session and cleared its marker. That is
outside the contract the real launch keeps (Enzo and mpirun do not call setsid or clear their
environment, measured here); if the contract cannot be shown on yixin's own launch, the
fallback is a containment boundary with recorded membership (a cgroup scope), proposed, not
assumed."""
import os
import signal
import time

from experiments.stg04_3d.driver import worker as w

RUN_MARKERS = (b"STG04_ATTEMPT=", b"STG04_WORKER=")


class Ambiguous(Exception):
    """A process whose owner cannot be proved: nothing is signalled, and the run pauses."""


def _status(pid, proc="/proc"):
    """(state, ppid, pgid, sid, start) of a process, None when it is gone."""
    try:
        with open(os.path.join(proc, str(pid), "stat")) as f:
            text = f.read()
    except (FileNotFoundError, ProcessLookupError):
        return None
    rest = text[text.rindex(")") + 2:].split()
    return rest[0], int(rest[1]), int(rest[2]), int(rest[3]), int(rest[19])


def session_members(sid, proc="/proc"):
    """[(pid, state, start)] of every process in session sid; None when /proc cannot be listed."""
    try:
        names = [n for n in os.listdir(proc) if n.isdigit()]
    except OSError:
        return None
    out = []
    for n in names:
        st = _status(int(n), proc)
        if st is not None and st[3] == sid:
            out.append((int(n), st[0], st[4]))
    return out


def stop_session(sid, sig=signal.SIGKILL, proc="/proc"):
    """Signal every live process of session sid, each through its own pin with its start time
    checked again, so a reused pid is never signalled. Returns the pids signalled."""
    got = session_members(sid, proc) or []
    sent = []
    for pid, state, start in got:
        if state in ("Z", "X"):
            continue
        h = w.pin(pid)
        if h is None:
            continue
        st = _status(pid, proc)
        if st is not None and st[4] == start and st[3] == sid:
            h.send(sig)
            sent.append(pid)
        h.close()
    return sent


def session_gone(sid, scans=2, proc="/proc", skip=()):
    """No process of session sid (but `skip`) in `scans` consecutive listings. While any process
    holds the session, the kernel keeps its number from reuse; once none does, a new process
    with that number fails this closed (it looks like a member)."""
    for _ in range(scans):
        got = session_members(sid, proc)
        if got is None or [p for p, _, _ in got if p not in skip]:
            return False
    return True


class Owner:
    def __init__(self, name, kind, leader, marker, pin, start):
        self.name, self.kind, self.leader, self.marker = name, kind, leader, marker
        self.pin, self.start = pin, start

    @property
    def id(self):
        return self.leader                     # the leader's pid is the session or group id

    def holds(self, st):
        return st is not None and (st[3] if self.kind == "session" else st[2]) == self.id


class Scan:
    def __init__(self):
        self.members = {}                      # owner -> [(pid, state)]
        self.escaped = []                      # (pid, owner, start)
        self.ambiguous = []                    # (pid, why)
        self.unreadable = []                   # pids outside every owner whose environment cannot be read


class Reaper:
    def __init__(self, proc="/proc", subreaper=None, is_subreaper=None, sleep=time.sleep):
        self.proc, self.sleep = proc, sleep
        self._set = subreaper or w._subreaper
        self._get = is_subreaper or w.is_subreaper
        self.owners, self.prev, self.open_ = {}, None, False

    # -- one lifetime ------------------------------------------------------------------------
    def open(self):
        if self.open_:
            return self
        self.prev = bool(self._get())
        if not self._set(True) or not self._get():
            raise RuntimeError("the controller cannot become its children's reaper")
        self.open_ = True
        return self

    def close(self):
        if self.owners:
            raise RuntimeError(f"owners {sorted(self.owners)} are still registered")
        if not self.open_:
            return
        self._set(self.prev)
        if bool(self._get()) != self.prev:
            raise RuntimeError("the subreaper setting was not restored")
        self.open_ = False

    def register(self, name, kind, leader, marker):
        """An owner by its leader's pid: kind "session" (Enzo) or "group" (the worker)."""
        if kind not in ("session", "group") or name in self.owners:
            raise ValueError("an owner is registered once, as a session or a group")
        if not self.open_:
            raise RuntimeError("register owners only while the reaper is open")
        st = _status(leader, self.proc)
        if st is None or st[0] in ("Z", "X") or st[1] != os.getpid():
            raise RuntimeError(f"{name}'s leader {leader} is not a live child of this controller")
        if (kind == "session" and st[3] != leader) or (kind == "group" and not (st[2] == st[3] == leader)):
            raise RuntimeError(f"{name}'s leader {leader} does not lead its {kind}")
        p = w.pin(leader)
        if p is None:
            raise RuntimeError(f"{name}'s leader {leader} exited before it was pinned")
        o = Owner(name, kind, leader, marker.encode() if isinstance(marker, str) else marker, p, st[4])
        self.owners[name] = o
        return o

    def unregister(self, name):
        o = self.owners.pop(name)
        o.pin.close()

    # -- evidence --------------------------------------------------------------------------
    def anchored(self, o):
        """The owner's leader still holds its pid: alive, or a zombie not yet consumed, with its
        pin and start time. While it does, its session or group id cannot be reused."""
        st = _status(o.leader, self.proc)
        return st is not None and st[4] == o.start and st[1] == os.getpid()

    def scan(self):
        """Every process, classified by evidence (see the module notes). None when /proc
        cannot be listed."""
        try:
            names = [n for n in os.listdir(self.proc) if n.isdigit()]
        except OSError:
            return None
        out = Scan()
        for o in self.owners.values():
            out.members[o.name] = []
        marks = {o.marker: o for o in self.owners.values()}
        for n in names:
            pid = int(n)
            st = _status(pid, self.proc)
            if st is None:
                continue
            inside = [o for o in self.owners.values() if o.holds(st)]
            for o in inside:
                out.members[o.name].append((pid, st[0]))
            if st[0] in ("Z", "X"):
                continue                       # no environment to read: kernel ids alone
            try:
                env = w._environ(pid, self.proc)
            except OSError:                    # its environment cannot be read
                if not inside and st[1] == os.getpid():
                    out.ambiguous.append((pid, "a child of this controller whose marker cannot be read"))
                elif not inside:
                    out.unreadable.append(pid)  # not ours by any kernel id; the stated limit
                continue
            if env is None:
                continue
            mine = [x for x in env if x.startswith(RUN_MARKERS)]
            known = [marks[x] for x in mine if x in marks]
            if not (inside or known):
                continue                       # another run's or nobody's: not ours to judge
            if len(mine) > 1:
                out.ambiguous.append((pid, "it carries more than one run marker"))
            elif inside and mine and (not known or known[0] not in inside):
                out.ambiguous.append((pid, "it is inside one owner and carries another's marker"))
            elif known and not inside:
                out.escaped.append((pid, known[0].name, st[4]))
        return out

    # -- one waiter ------------------------------------------------------------------------
    def reap(self, name):
        """Wait, pid by pid, for this owner's zombies that are this controller's children,
        except its leader, while the owner is anchored. Returns how many were waited for."""
        o, me, n = self.owners[name], os.getpid(), 0
        try:
            names = [x for x in os.listdir(self.proc) if x.isdigit()]
        except OSError:
            return 0
        for x in names:
            pid = int(x)
            if pid == o.leader:
                continue
            st = _status(pid, self.proc)
            if st is None or st[0] != "Z" or st[1] != me or not o.holds(st):
                continue
            if not self.anchored(o):
                return n                       # the owner is no longer provably this one
            try:
                os.waitpid(pid, os.WNOHANG)
                n += 1
            except ChildProcessError:
                pass
        return n

    def stop(self, name, sig=signal.SIGKILL):
        """Signal every live member of the owner, each through its own pin, and every escape of
        it; refuses (Ambiguous) when anything is ambiguous, signalling nothing."""
        s = self.scan()
        if s is None:
            raise Ambiguous("the processes cannot all be listed")
        if s.ambiguous:
            raise Ambiguous("; ".join(f"process {p}: {why}" for p, why in s.ambiguous))
        targets = [(p, None) for p, state in s.members[name] if state not in ("Z", "X")]
        targets += [(p, start) for p, owner, start in s.escaped if owner == name]
        for p, start in targets:
            h = w.pin(p)
            if h is None:
                continue
            st = _status(p, self.proc)
            if st is not None and (start is None or st[4] == start):
                h.send(sig)
            h.close()
        return [p for p, _ in targets]

    def empty(self, name, scans=2):
        """No member but the leader, and no escape. A group: the kernel's atomic word once the
        leader is excluded by the scan; a session: two consecutive scans after the stop."""
        o = self.owners[name]
        seen = 0
        while seen < scans:
            s = self.scan()
            if s is None or s.ambiguous:
                return False
            left = [p for p, _ in s.members[name] if p != o.leader]
            left += [p for p, owner, _ in s.escaped if owner == name]
            if left:
                return False
            seen += 1
        if o.kind == "group" and _status(o.leader, self.proc) is None and not w._group_empty(o.id):
            return False                       # the leader consumed: the kernel's word for the group
        return True
