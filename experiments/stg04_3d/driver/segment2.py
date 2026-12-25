"""Segment 2: one chunk per sealed save, from z = 30 to the endpoint (plan section 2; Dots'
reviews of the schedule, the seals, the two-sample witness and the 14:15 UTC runner review).

The runner's journal is one record, written atomically after every change and bound to the run's
identity (the sealed schedule's digest, the build, the run's name):
  done      the saves made so far, in order: [{i, path, digest, cycle, time}], save 0 being the
            transition dump segment 1 sealed (checked at start: phase 1, reason 1, z = 30);
  resume    where the next launch starts: the last save, or a sealed phase-1 checkpoint written
            inside the current chunk, with its digest, cycle and time;
  pending   dumps a launch wrote that are not yet verified; verified: {path: hashes} verified
            but not yet promoted; held: dumps kept and never resumed from; evidence: dumps that
            failed or were left unclassified by a crash; released: deletion receipts;
  interrupted  attempts a crash left open, reconciled and charged once.
Before each launch the runner reconciles an attempt a crash left open (charged once under its
id), lists every dump on the volume and keeps any it did not know as evidence (pending ones too;
verified-but-unpromoted ones as held), then runs the gate (space and memory), sets one absolute
deadline from the time left, checks the resume's seal and its metadata live, and launches chunk
next_index through chunk_adapter (permitted edits only; chunk_problems and staging_problems on the
very copy Enzo reads, before it starts). The launch's inventory is journaled before the attempt
is closed. Every dump is verified (one retry). Selection is strict: a redshift output other than
slot i's sample is refused; a sample must pass dump_problems, and every dump at its cycle must be
phase 1 and equal to it under the comparator, with nothing after it; without a sample, exactly
one DD checkpoint (phase 1, reason 2 or 3) at the last cycle, with only slot i pending at save
i's redshift, its stop at save i, its time and redshift strictly between the resume's and the
save's, and every same-cycle peer phase 1 and equal. The chosen dump is sealed from the
verifier's hashes; the wall and deadline checks follow; one journal write promotes; only then is
the obsolete checkpoint of the same chunk deleted, after its seal is authenticated again, with
a receipt (a failed deletion keeps it held). Saves are never released here. All wall time,
verification and sealing included, is charged once per attempt, before the attempt is closed."""
from dataclasses import dataclass, field
import os

from experiments.stg04_3d.driver import chain, enzo_chunk as ec, enzo_output as eo
from experiments.stg04_3d.driver import sample_schedule as ss

STATE = ("identity", "done", "resume", "pending", "verified", "held", "evidence", "released",
         "interrupted")
Z30_TOL = 1e-9


class SimulatedCrash(BaseException):
    """Raised only by a test's hook: the process dies there, with no cleanup."""


@dataclass
class Segment2Runner:
    sched: dict
    root: str                  # the run root every path is relative to
    adapter_for: object        # (i) -> chunk_adapter for chunk i
    verify: object             # abs path -> {file: sha256} when it verifies, else None
    delete: object             # abs path -> True when the deletion is confirmed
    pause: object              # (why) -> raises chain.StopRun
    clock: object
    journal: object            # (state) -> None, atomic and durable
    identity: dict             # {"schedule_digest", "binary_sha256", "run"}
    cfg: object = None         # the generator's run config; None only for a fixture schedule
    gate: object = None        # () -> None or raises chain.StopRun (space and memory)
    charge: object = None      # (seconds, key) -> False when that key was already charged
    remaining_s: object = None  # () -> seconds left on the run's ledger
    compare: object = None     # (abs a, abs b) -> [differences]; full state
    interval_s: float = eo.DAY_S
    hook: object = None        # (point) -> None; tests only
    done: list = field(default_factory=list)
    resume: dict = None
    pending: list = field(default_factory=list)
    verified: dict = field(default_factory=dict)
    held: list = field(default_factory=list)
    evidence: list = field(default_factory=list)
    released: list = field(default_factory=list)
    interrupted: list = field(default_factory=list)

    # -- bookkeeping ----------------------------------------------------------------------
    def _schedule_problems(self):
        body = {k: v for k, v in self.sched.items() if k != "digest"}
        p = [] if ss._digest(body) == self.sched.get("digest") else ["the schedule's digest does not match"]
        if self.cfg is not None:
            p += ss.check_sealed(self.sched, self.cfg)
        if self.identity.get("schedule_digest") != self.sched.get("digest"):
            p.append("the run identity names another schedule")
        return p

    def _state(self):
        return {"identity": dict(self.identity), "done": [dict(x) for x in self.done],
                "resume": dict(self.resume) if self.resume else None, "pending": list(self.pending),
                "verified": {k: dict(v) for k, v in self.verified.items()}, "held": list(self.held),
                "evidence": list(self.evidence), "released": [dict(x) for x in self.released],
                "interrupted": [dict(x) for x in self.interrupted]}

    def _save(self):
        self.journal(self._state())

    def _hook(self, point):
        if self.hook is not None:
            self.hook(point)

    def _abs(self, rel):
        return os.path.join(self.root, rel)

    def _rel(self, p):
        return os.path.relpath(p, self.root)

    def _known(self):
        return ({x["path"] for x in self.done} | set(self.pending) | set(self.verified) | set(self.held)
                | set(self.evidence) | {x["path"] for x in self.released if x.get("deleted")}
                | ({self.resume["path"]} if self.resume else set()))

    # -- start and reload -----------------------------------------------------------------
    def start(self, transition):
        """Save 0: the transition dump segment 1 sealed ({path, digest, cycle, time})."""
        if self.done:
            raise ValueError("segment 2 has already started")
        bad = self._schedule_problems()
        a = self.adapter_for(1)
        bad += a.check_seal(self._abs(transition["path"]), transition.get("digest"))
        prm = ec.read_params(self._abs(transition["path"])) if not bad else {}
        z = ss._float(prm.get("CosmologyCurrentRedshift"))
        if not bad and not (prm.get("Stg04CheckpointPhase", "").strip() == "1"
                            and prm.get("Stg04CheckpointReason", "").strip() == "1"
                            and z is not None and abs(z - 30.0) <= Z30_TOL
                            and prm.get("InitialCycleNumber") == str(transition.get("cycle"))
                            and prm.get("InitialTime") == transition.get("time")):
            bad.append("the transition dump is not the sealed phase-1 z = 30 redshift stop it is said to be")
        if bad:
            raise ValueError("segment 2 cannot start: " + "; ".join(bad))
        t = {k: transition[k] for k in ("path", "digest", "cycle", "time")}
        self.done = [dict(t, i=0)]
        self.resume = dict(t, i=0, kind="save")
        self._save()

    def load(self, state):
        """Restore a journaled state, refusing one that is not this run's or not coherent."""
        missing = [k for k in STATE if k not in state]
        if missing:
            raise ValueError(f"segment-2 journal lacks {missing}")
        if state["identity"] != self.identity:
            raise ValueError("the journal is another run's (identity)")
        bad = self._schedule_problems()
        done, resume = state["done"], state["resume"]
        if not done or [x["i"] for x in done] != list(range(len(done))):
            bad.append("the saves done are not 0, 1, 2, ... in order")
        cycles = [x.get("cycle") for x in done]
        if any(not isinstance(c, int) for c in cycles) or any(b <= a for a, b in zip(cycles, cycles[1:])):
            bad.append("the saves' cycles do not increase")
        if not resume:
            bad.append("no resume point")
        elif resume.get("kind") == "save":
            if {k: resume.get(k) for k in ("i", "path", "digest", "cycle", "time")} != done[-1]:
                bad.append("the resume is not the last save")
        elif resume.get("kind") == "checkpoint":
            if resume.get("i") != len(done) or not isinstance(resume.get("cycle"), int) \
                    or resume["cycle"] <= done[-1]["cycle"]:
                bad.append("the resume checkpoint is not inside the next chunk")
        else:
            bad.append("the resume has no kind")
        if not bad:
            a = self.adapter_for(min(len(done), len(self.sched["saves"]) - 1))
            bad += a.check_seal(self._abs(resume["path"]), resume["digest"])
            for x in done:
                bad += [f"save {x['i']}: {p}" for p in a.check_seal(self._abs(x["path"]), x["digest"])] \
                    if x["path"] != resume["path"] else []
            if not bad:
                prm = ec.read_params(self._abs(resume["path"]))
                if prm.get("InitialCycleNumber") != str(resume["cycle"]) or prm.get("InitialTime") != resume["time"]:
                    bad.append("the resume's cycle or time is not its sealed dump's")
        if bad:
            raise ValueError("the segment-2 journal cannot be resumed: " + "; ".join(bad))
        self.done = [dict(x) for x in done]
        self.resume = dict(resume)
        self.pending = list(state["pending"])
        self.verified = {k: dict(v) for k, v in state["verified"].items()}
        for k in ("held", "evidence"):
            setattr(self, k, list(state[k]))
        self.released = [dict(x) for x in state["released"]]
        self.interrupted = [dict(x) for x in state["interrupted"]]
        return self

    # -- one launch ------------------------------------------------------------------------
    def _recover(self, a):
        found = a.reconcile()
        if found:
            if found["attempt"] not in [x.get("attempt") for x in self.interrupted]:
                self.interrupted.append(found)
            self._save()
            if self.charge is not None:
                self.charge(found["charge_s"], found["attempt"])
        # an earlier process's unfinished classification, and anything on the volume it never
        # recorded: kept, never promoted
        self.evidence += [x for x in self.pending if x not in self.evidence]
        self.pending = []
        self.held += [x for x in self.verified if x not in self.held]
        self.verified = {}
        known = self._known()
        self.evidence += sorted(self._rel(p) for p in a.scan() if self._rel(p) not in known)
        self._save()
        if found:
            a.close_attempt()

    def step(self):
        """One launch. Returns the save index completed, or None when only a checkpoint moved."""
        i = ss.next_index(self.sched, [x["i"] for x in self.done])
        a = self.adapter_for(i)
        self._recover(a)
        bad = self._schedule_problems()
        if bad:
            self.pause("segment 2: " + "; ".join(bad))
        t0 = self.clock()
        left = self.remaining_s() if self.remaining_s is not None else self.interval_s
        if left <= 0:
            self.pause("no time left on the run's budget for another segment-2 chunk")
        if self.gate is not None:
            self.gate()
        deadline = t0 + min(left, self.interval_s)
        r = self.resume
        src = self._abs(r["path"])
        bad = a.check_seal(src, r["digest"])
        if not bad:
            prm = ec.read_params(src)
            if prm.get("InitialCycleNumber") != str(r["cycle"]) or prm.get("InitialTime") != r["time"]:
                bad = ["its cycle or time is not the journal's"]
        if bad:
            self.pause(f"segment-2 resume {r['path']} does not match its seal: {'; '.join(bad)}")
        key = None
        crashed = False
        try:
            try:
                out = a.invoke(src, max(0.0, deadline - self.clock()))
            except Exception as e:
                key = a.current_attempt()
                known = self._known()
                self.evidence += sorted(self._rel(p) for p in a.scan() if self._rel(p) not in known)
                self._save()
                raise chain.Failure(f"segment-2 chunk {i} failed: {e}") from e
            key = a.current_attempt()
            self.pending = [self._rel(p) for _, _, p in out.dumps]
            self._save()                                  # the inventory, before anything else
            self._hook("inventory")
            failed = []
            for rel in list(self.pending):
                h = None
                for _ in range(2):
                    try:
                        h = self.verify(self._abs(rel))
                    except chain.StopRun:
                        raise
                    except Exception:
                        h = None
                    if h:
                        break
                self.pending.remove(rel)
                if h:
                    self.verified[rel] = dict(h)
                else:
                    self.evidence.append(rel)
                    failed.append(rel)
                self._save()
                self._hook("verify")
            if failed:          # a failed peer: nothing this launch wrote is promoted
                raise chain.Failure(f"segment-2 chunk {i}: {failed} failed verification")
            new = self._select(i, r)
            x = new["path"]
            try:
                new["digest"] = a.seal(self._abs(x), self.verified[x])
            except Exception as e:
                self.verified.pop(x, None)
                self.evidence.append(x)
                self._hold_verified()
                raise chain.Failure(f"segment-2 dump {x} could not be sealed ({e})") from e
            self._hook("seal")
            if self.clock() > deadline or not eo.checkpoint_in_time(self.clock() - t0, self.interval_s):
                self._hold_verified()
                self.pause(f"segment-2 chunk {i}: the time ran out while its dumps were checked and sealed")
            old = self.resume
            self.resume = dict(new)
            if new["kind"] == "save":
                self.done.append({k: new[k] for k in ("i", "path", "digest", "cycle", "time")})
            self.held += [y for y in self.verified if y != x and y not in self.held]
            if new["kind"] == "checkpoint":
                self.held.append(x)
            self.verified = {}
            self._save()                                  # the single promotion point
            self._hook("promotion")
            if old.get("kind") == "checkpoint" and old["path"] in self.held:
                self._release(a, old)
            return i if new["kind"] == "save" else None
        except SimulatedCrash:
            crashed = True
            raise
        except chain.Failure:
            self._hold_verified()
            raise
        finally:
            if not crashed:
                if self.charge is not None and key is not None:
                    self.charge(self.clock() - t0, key)
                a.close_attempt()

    def _hold_verified(self):
        self.held += [y for y in self.verified if y not in self.held]
        self.verified = {}
        self._save()

    def _release(self, a, old):
        """Delete the chunk's obsolete checkpoint after promotion, if its seal still
        authenticates; record a receipt either way. A failed deletion keeps it held."""
        bad = a.check_seal(self._abs(old["path"]), old["digest"])
        ok = False
        if not bad:
            self._hook("release")
            try:
                ok = bool(self.delete(self._abs(old["path"])))
            except Exception:
                ok = False
        self.released.append({"path": old["path"], "digest": old["digest"], "deleted": ok,
                              "problems": bad, "at": self.clock()})
        if ok:
            self.held.remove(old["path"])
        self._save()

    # -- selection ---------------------------------------------------------------------------
    def _select(self, i, r):
        z = float(self.sched["saves"][i]["z"])
        prms = {x: ec.read_params(self._abs(x)) for x in self.verified}
        cyc = {x: int(p.get("InitialCycleNumber", "-1")) if p.get("InitialCycleNumber", "").isdigit() else -1
               for x, p in prms.items()}
        if self.pending or not self.verified:
            raise chain.Failure(f"segment-2 chunk {i}: a dump failed verification or none was written")
        d, n = ss.sample_name(i)
        rds = [x for x in self.verified if x.split("/")[-2].startswith("RD")]
        stray = [x for x in rds if x.split("/")[-2:] != [d, n]]
        if stray:
            raise chain.Failure(f"segment-2 chunk {i} wrote redshift outputs off the schedule: {stray}")
        last = max(cyc.values())

        def peers_ok(x):
            for y in self.verified:
                if y != x and cyc[y] == cyc[x]:
                    if prms[y].get("Stg04CheckpointPhase", "").strip() != "1":
                        return f"{y} at the same cycle is not phase 1"
                    if self.compare is None:
                        return f"{y} at the same cycle and no comparator"
                    diffs = self.compare(self._abs(x), self._abs(y))
                    if diffs:
                        return f"{y} at the same cycle differs: {diffs[:2]}"
            return None
        if rds:
            x = rds[0]
            bad = ss.dump_problems(self.sched, i, prms[x], x, r["cycle"])
            if cyc[x] != last:
                bad.append("a dump was written after the sample")
            p = peers_ok(x)
            if p:
                bad.append(p)
            if bad:
                raise chain.Failure(f"segment-2 sample {x}: {'; '.join(bad)}")
            return {"i": i, "kind": "save", "path": x, "cycle": cyc[x], "time": prms[x]["InitialTime"]}
        at_last = [x for x in self.verified if cyc[x] == last and x.split("/")[-2].startswith("DD")
                   and prms[x].get("Stg04CheckpointPhase", "").strip() == "1"]
        if not at_last:
            raise chain.Failure(f"segment-2 chunk {i} left no phase-1 checkpoint at its last cycle")
        x = sorted(at_last)[0]
        p, bad = prms[x], []
        if p.get("Stg04CheckpointReason", "").strip() not in ("2", "3"):
            bad.append("not a cycle or CPU-time stop")
        if ss._float(p.get("CosmologyFinalRedshift")) != z:
            bad.append("its stop is not save i's")
        slots = {k: v for k, v in p.items() if ss._SLOT.match(k)}
        if set(slots) != {f"CosmologyOutputRedshift[{i}]"} or ss._float(slots.get(f"CosmologyOutputRedshift[{i}]")) != z:
            bad.append(f"its pending slots {slots} are not slot {i} at save {i}")
        t, tr = ss._float(p.get("InitialTime")), ss._float(r["time"])
        zc = ss._float(p.get("CosmologyCurrentRedshift"))
        zr = ss._float(ec.read_params(self._abs(r["path"])).get("CosmologyCurrentRedshift"))
        if t is None or tr is None or not t > tr:
            bad.append("its time does not follow the resume's")
        if zc is None or zr is None or not (z < zc < zr):
            bad.append("its redshift is not between the resume's and save i's")
        if cyc[x] <= r["cycle"]:
            bad.append("its cycle does not follow the resume's")
        q = peers_ok(x)
        if q:
            bad.append(q)
        if bad:
            raise chain.Failure(f"segment-2 checkpoint {x}: {'; '.join(bad)}")
        return {"i": i, "kind": "checkpoint", "path": x, "cycle": cyc[x], "time": p["InitialTime"]}


def chunk_adapter(root, binary, ranks, enzo_text, sched, i, binary_sha256, execute=None,
                  stop_s_for=None, clock=None, deadline=None):
    """The real adapter for chunk i: sealed restarts only, the chunk's permitted edits only (its
    stop, its slot, periodic dumps off), and chunk_problems plus staging_problems on the copy Enzo
    will read, before it starts."""
    z = sched["saves"][i]["z"]
    edits = {"CosmologyFinalRedshift": z, f"CosmologyOutputRedshift[{i}]": z,
             "CycleSkipDataDump": "1000000000", "dtDataDump": "0"}

    def check(text, resume):
        return (ss.chunk_problems(sched, i, text)
                + ss.staging_problems(sched, i, os.path.basename(os.path.dirname(resume)),
                                      os.path.basename(resume), text))
    kw = {k: v for k, v in (("execute", execute), ("stop_s_for", stop_s_for), ("clock", clock),
                            ("deadline", deadline)) if v is not None}
    # segment 2 only restarts: the first-chunk text is never launched, it only carries the stop
    enzo_text = enzo_text or f"StopCPUTime = {eo.STOP_PLACEHOLDER}\n"
    return ec.Segment1Enzo(root, binary, ranks, enzo_text, None, final_z=float(z), require_seal=True,
                           binary_sha256=binary_sha256, restart_edits=lambda r: dict(edits),
                           launch_check=check, **kw)


def journal_file(path):
    """An atomic, durable journal writer and its reader for Segment2Runner."""
    import json
    from experiments.stg04_3d.driver import dump_seal

    def write(state):
        tmp = path + ".new"
        with open(tmp, "w") as f:
            json.dump(state, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        dump_seal._fsync_dir(os.path.dirname(path) or ".")

    def read():
        with open(path) as f:
            return json.load(f)
    return write, read
