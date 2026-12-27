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
        self.escapes = set()                   # (pid, start): every escape ever observed, kept

    @property
    def id(self):
        return self.leader                     # the leader's pid is the session or group id

    def holds(self, st):
        return st is not None and (st[3] if self.kind == "session" else st[2]) == self.id


class Scan:
    def __init__(self):
        self.members = {}                      # owner -> [(pid, state, start)]
        self.escaped = []                      # (pid, owner, start)
        self.ambiguous = []                    # (pid, why)
        self.unreadable = []                   # pids outside every owner whose environment cannot be read


class Reaper:
    def __init__(self, proc="/proc", subreaper=None, is_subreaper=None, sleep=time.sleep, status=None,
                 environ=None):
        self.proc, self.sleep = proc, sleep
        self._set = subreaper or w._subreaper
        self._get = is_subreaper or w.is_subreaper
        self.status = status or (lambda pid: _status(pid, self.proc))
        self.environ = environ or (lambda pid: w._environ(pid, self.proc))
        self.owners, self.prev, self.open_ = {}, None, False
        self.ambiguous_seen = set()            # (pid, start, why): kept; the run pauses on any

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
        """An owner by its leader's pid: kind "session" (Enzo) or "group" (the worker). Owners
        are disjoint: no two share a name, a leader or a marker."""
        marker = marker.encode() if isinstance(marker, str) else marker
        if kind not in ("session", "group") or name in self.owners or not marker.startswith(RUN_MARKERS):
            raise ValueError("an owner is registered once, as a session or a group, with a run marker")
        if any(o.leader == leader or o.marker == marker for o in self.owners.values()):
            raise ValueError("owners must not share a leader or a marker")
        if not self.open_:
            raise RuntimeError("register owners only while the reaper is open")
        p = w.pin(leader)
        if p is None:
            raise RuntimeError(f"{name}'s leader {leader} exited before it was pinned")
        st = self.status(leader)                # read after the pin: the pinned process's own
        if st is None or st[0] in ("Z", "X") or st[1] != os.getpid():
            p.close()
            raise RuntimeError(f"{name}'s leader {leader} is not a live child of this controller")
        if (kind == "session" and st[3] != leader) or (kind == "group" and not (st[2] == st[3] == leader)):
            p.close()
            raise RuntimeError(f"{name}'s leader {leader} does not lead its {kind}")
        o = Owner(name, kind, leader, marker, p, st[4])
        self.owners[name] = o
        return o

    def unregister(self, name):
        o = self.owners.pop(name)
        o.pin.close()

    # -- evidence --------------------------------------------------------------------------
    def anchored(self, o):
        """The owner's leader still holds its pid: our child, alive or a zombie whose status
        nobody has taken, with its start time. While it does, its session or group number
        cannot be reused, so membership by that number is this owner's."""
        st = self.status(o.leader)
        return st is not None and st[4] == o.start and st[1] == os.getpid()

    def scan(self):
        """Every process, classified by evidence (see the module notes), each observation with
        its start time. None when /proc cannot be listed. Escapes found are kept on the owner
        for as long as it is registered."""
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
            st = self.status(pid)
            if st is None:
                continue
            inside = [o for o in self.owners.values() if o.holds(st)]
            for o in inside:
                out.members[o.name].append((pid, st[0], st[4]))
            if st[0] in ("Z", "X"):
                continue                       # no environment to read: kernel ids alone
            try:
                env = self.environ(pid)
            except OSError:                    # its environment cannot be read
                if inside or st[1] == os.getpid():
                    out.ambiguous.append((pid, "an owner's member, or a child of this controller, "
                                               "whose marker cannot be read"))
                    self.ambiguous_seen.add((pid, st[4], "unreadable"))
                else:
                    out.unreadable.append(pid)  # not ours by any kernel id; the stated limit
                continue
            if env is None:
                continue
            mine = [x for x in env if x.startswith(RUN_MARKERS)]
            known = [marks[x] for x in mine if x in marks]
            if not (inside or known):
                continue                       # another run's or nobody's: not ours to judge
            why = self._marker_problem(st, mine, inside)
            if why:
                out.ambiguous.append((pid, why))
                self.ambiguous_seen.add((pid, st[4], why))
            elif known and not inside:
                out.escaped.append((pid, known[0].name, st[4]))
                known[0].escapes.add((pid, st[4]))
        out.ambiguous_pids = {p for p, _ in out.ambiguous}
        return out

    def _marker_problem(self, st, mine, inside):
        """Why a process's run markers do not prove one owner, or None."""
        marks = {o.marker: o for o in self.owners.values()}
        known = [marks[x] for x in mine if x in marks]
        if len(mine) > 1:
            return "it carries more than one run marker"
        if inside and mine and (not known or known[0] not in inside):
            return "it is inside one owner and carries another's marker"
        if len(inside) > 1:
            return "it is inside more than one owner"
        return None

    def ambiguous(self):
        """Whether any process was ever found whose owner could not be proved: the run pauses
        (and, for the coordinator, fails) even after it is gone."""
        return bool(self.ambiguous_seen)

    def breached(self, name):
        """Whether any process of this owner was ever seen outside it: a topology failure,
        never an ordinary completion."""
        return bool(self.owners[name].escapes)

    def _same(self, pid, start):
        st = self.status(pid)
        return st if st is not None and st[4] == start else None

    # -- one waiter ------------------------------------------------------------------------
    def reap(self, name):
        """Wait, pid by pid, for this owner's zombies that are this controller's own children,
        never any registered leader, while the owner is anchored: its members by kernel id, and
        its escapes by the identity they were seen with. Returns how many were waited for."""
        o, me, n = self.owners[name], os.getpid(), 0
        leaders = {x.leader for x in self.owners.values()}
        s = self.scan()
        if s is None:
            return 0
        cands = [(p, start) for p, state, start in s.members[name] if state == "Z"]
        cands += sorted(o.escapes)
        for p, start in cands:
            if p in leaders:
                continue
            if not self.anchored(o):
                return n                       # the owner is no longer provably this one
            st = self._same(p, start)
            if st is None or st[0] != "Z" or st[1] != me:
                continue                       # not our own zombie with that identity
            if (p, start) not in o.escapes and not o.holds(st):
                continue
            try:
                os.waitpid(p, os.WNOHANG)
                n += 1
            except ChildProcessError:
                pass
        return n

    def _proved(self, o, p, start, escape):
        """Read through the pin just taken: (st, None) when it is the same process (start
        time), live, and still proves this owner (a member inside its kernel id with no other
        owner's marker, an escape with exactly this owner's marker); (None, None) when that
        identity is gone or replaced; (None, why) when the same live identity contradicts it or
        cannot be read, which is an ambiguity, kept for the run (Dots, Dec 27 07:51 UTC)."""
        st = self._same(p, start)
        if st is None or st[0] in ("Z", "X"):
            return None, None
        try:
            env = self.environ(p)
        except OSError:
            env = None
        if env is None:
            return None, "its environment cannot be read at the proof"
        mine = [x for x in env if x.startswith(RUN_MARKERS)]
        inside = [x for x in self.owners.values() if x.holds(st)]
        why = self._marker_problem(st, mine, inside)
        if why:
            return None, why + " (at the proof)"
        if escape:
            if mine == [o.marker] and not inside:
                return st, None
            return None, "an escape no longer carries exactly its owner's marker (at the proof)"
        if inside == [o]:
            return st, None
        return None, "a member no longer inside its owner (at the proof)"

    def stop(self, name, sig=signal.SIGKILL):
        """Signal every proved live member of the anchored owner and every proved escape of it.
        Each is pinned first and proved again through that pin (`_proved`); anything ambiguous,
        now or before, is never signalled. The proved ones are signalled, and then Ambiguous is
        raised if anything was not proved."""
        o = self.owners[name]
        if not self.anchored(o):
            raise Ambiguous(f"{name}'s leader no longer anchors it: nothing is signalled")
        s = self.scan()
        if s is None:
            raise Ambiguous("the processes cannot all be listed")
        bad = {(p, start) for p, start, _ in self.ambiguous_seen}
        targets = [(p, start, False) for p, state, start in s.members[name] if state not in ("Z", "X")]
        targets += [(p, start, True) for p, start in sorted(o.escapes)]
        sent, refused = [], []
        for p, start, escape in targets:
            if (p, start) in bad or p in s.ambiguous_pids:
                refused.append(p)
                continue
            h = w.pin(p)
            if h is None:
                continue
            try:
                st, why = self._proved(o, p, start, escape)
                if st is None:
                    if why is not None:        # the same live identity, contradicted: kept
                        self.ambiguous_seen.add((p, start, why))
                        refused.append(p)
                    continue
                if h.send(sig):
                    sent.append(p)
            finally:
                h.close()
        if refused or s.ambiguous:
            raise Ambiguous(f"not proved, so not signalled: {sorted(set(refused) | s.ambiguous_pids)}; "
                            f"signalled: {sent}")
        return sent

    def empty(self, name, scans=2):
        """Nothing of the anchored owner left but its leader: no member and no current escape in
        `scans` consecutive listings, no escape ever seen still present with its identity, and
        nothing ever found ambiguous."""
        o = self.owners[name]
        for _ in range(scans):
            if not self.anchored(o) or self.ambiguous_seen:
                return False
            s = self.scan()
            if s is None or s.ambiguous:
                return False
            if [p for p, _, _ in s.members[name] if p != o.leader]:
                return False
            if [p for p, owner, _ in s.escaped if owner == name]:
                return False
            if [p for p, start in o.escapes if self._same(p, start) is not None]:
                return False
        return True
