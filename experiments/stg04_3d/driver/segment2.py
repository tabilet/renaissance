"""Segment 2: one chunk per sealed save, from z = 30 to the endpoint (plan section 2; Dots'
reviews of the schedule, the seals and the two-sample witness).

The runner holds the sealed schedule (sample_schedule.sealed, rechecked against the generator at
the start) and journals, as one record written atomically after every change:
  done      the saves made so far, in order: [{i, path, digest, cycle, time}], save 0 being the
            transition dump that segment 1 sealed;
  resume    where the next launch starts: the last done save, or a sealed phase-1 CPU-time or
            cycle checkpoint written inside the current chunk, with its digest and cycle;
  held      checkpoints still on the volume; evidence: files that failed or were never classified.
Each launch is chunk i = next_index(done): the resume's seal is checked live just before; the
adapter for chunk i sets only that chunk's stop, slot and periodic dumps off on the copy, and
its launch_check runs chunk_problems and staging_problems on the very copy Enzo will read, before
Enzo starts. Afterwards every dump is verified (one retry); a verified RD{i:04d} that passes
dump_problems against the resume's cycle is sealed from the verifier's hashes and becomes save
i; otherwise a verified phase-1 checkpoint of this chunk (reason 2 or 3) is sealed and becomes
the resume, the chunk not yet done. A phase-0 dump, an intermediate dump, a failed peer or any
problem is evidence and moves nothing. The wall and deadline checks come after sealing; the
single journal write is the promotion; only then is an earlier checkpoint of the same chunk
released (a save is never released here: the reducer and its own gate decide that)."""
from dataclasses import dataclass, field
import os

from experiments.stg04_3d.driver import chain, enzo_chunk as ec, enzo_output as eo
from experiments.stg04_3d.driver import sample_schedule as ss

STATE = ("done", "resume", "held", "evidence", "pending")


@dataclass
class Segment2Runner:
    sched: dict
    root: str                  # the run root every path is relative to
    adapter_for: object        # (i) -> adapter with invoke/check_seal/seal for chunk i
    verify: object             # path -> {file: sha256} when it verifies, else None (one retry here)
    delete: object             # path -> True when the deletion is confirmed
    pause: object              # (why) -> raises chain.StopRun
    clock: object
    journal: object            # (state) -> None, atomic
    deadline: object = None    # () -> absolute clock deadline or None
    interval_s: float = eo.DAY_S
    done: list = field(default_factory=list)
    resume: dict = None
    held: list = field(default_factory=list)
    evidence: list = field(default_factory=list)
    pending: list = field(default_factory=list)

    def start(self, transition):
        """Save 0: the transition dump segment 1 sealed ({path, digest, cycle, time})."""
        if self.done:
            raise ValueError("segment 2 has already started")
        self.done = [dict(transition, i=0)]
        self.resume = dict(transition, i=0, kind="save")
        self._save()

    def _save(self):
        self.journal({"done": [dict(x) for x in self.done], "resume": dict(self.resume) if self.resume else None,
                      "held": list(self.held), "evidence": list(self.evidence),
                      "pending": list(self.pending)})

    def _abs(self, rel):
        return os.path.join(self.root, rel)

    def _rel(self, p):
        return os.path.relpath(p, self.root)

    def step(self):
        """One launch. Returns the save index completed, or None when only a checkpoint moved."""
        if self.pending:                           # an earlier step was cut short: evidence
            self.evidence += self.pending
            self.pending = []
            self._save()
        i = ss.next_index(self.sched, [x["i"] for x in self.done])
        r = self.resume
        a = self.adapter_for(i)
        src = self._abs(r["path"])
        bad = a.check_seal(src, r["digest"])
        if bad:
            self.pause(f"segment-2 resume {r['path']} does not match its seal: {'; '.join(bad)}")
        launch = self.clock()
        try:
            out = a.invoke(src, self.interval_s)
        except Exception as e:
            raise chain.Failure(f"segment-2 chunk {i} failed: {e}") from e
        finally:
            a.close_attempt()
        self.pending = [self._rel(p) for _, _, p in out.dumps]
        self._save()
        verified = {}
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
            if h:
                verified[rel] = h
            else:
                self.evidence.append(rel)
            self.pending.remove(rel)
            self._save()
        if len(verified) != len(out.dumps):
            # a failed peer: nothing written by this launch is promoted (all are kept)
            self.held += [x for x in verified if x not in self.held]
            self._save()
            raise chain.Failure(f"segment-2 chunk {i}: a dump failed verification; nothing promoted")
        d, n = ss.sample_name(i)
        samples = [x for x in verified if x.split("/")[-2:] == [d, n]]
        prms = {x: ec.read_params(self._abs(x)) for x in verified}
        new = None
        if samples:
            if len(samples) != 1:
                raise chain.Failure(f"segment-2 chunk {i} wrote {len(samples)} samples")
            x = samples[0]
            bad = ss.dump_problems(self.sched, i, prms[x], x, r["cycle"])
            if bad:
                self.evidence.append(x)
                self._save()
                raise chain.Failure(f"segment-2 sample {x}: {'; '.join(bad)}")
            new = {"i": i, "kind": "save", "path": x}
        else:
            cks = [x for x in verified if prms[x].get("Stg04CheckpointPhase", "").strip() == "1"
                   and prms[x].get("Stg04CheckpointReason", "").strip() in ("2", "3")
                   and int(prms[x].get("InitialCycleNumber", "-1")) > r["cycle"]]
            if len(cks) != 1:
                self.held += [x for x in verified if x not in self.held]
                self._save()
                raise chain.Failure(f"segment-2 chunk {i} left no single phase-1 checkpoint "
                                    f"({len(cks)}); the earlier resume is kept")
            new = {"i": i, "kind": "checkpoint", "path": cks[0]}
        x = new["path"]
        try:
            new["digest"] = a.seal(self._abs(x), verified[x])
        except Exception as e:
            self.evidence.append(x)
            self._save()
            raise chain.Failure(f"segment-2 dump {x} could not be sealed ({e})") from e
        new["cycle"] = int(prms[x]["InitialCycleNumber"])
        new["time"] = prms[x].get("InitialTime")
        others = [y for y in verified if y != x]
        if not eo.checkpoint_in_time(self.clock() - launch, self.interval_s) or (
                self.deadline is not None and self.deadline() is not None and self.clock() > self.deadline()):
            self.held += [y for y in verified if y not in self.held]
            self._save()
            self.pause(f"segment-2 chunk {i}: the time ran out while its dumps were checked and sealed")
        old = self.resume
        self.resume = dict(new)
        if new["kind"] == "save":
            self.done.append({k: new[k] for k in ("i", "path", "digest", "cycle", "time")})
        self.held += [y for y in others if y not in self.held]   # kept, never a resume
        if new["kind"] == "checkpoint":
            self.held.append(x)
        self._save()                                  # the single promotion point
        if old.get("kind") == "checkpoint" and old["path"] in self.held:
            if self.delete(self._abs(old["path"])):
                self.held.remove(old["path"])
                self._save()
        return i if new["kind"] == "save" else None


def load(root_journal_state, runner):
    for k in STATE:
        if k not in root_journal_state:
            raise ValueError(f"segment-2 journal lacks {k}")
    runner.done = [dict(x) for x in root_journal_state["done"]]
    runner.resume = dict(root_journal_state["resume"]) if root_journal_state["resume"] else None
    for k in ("held", "evidence", "pending"):
        setattr(runner, k, list(root_journal_state[k]))
    return runner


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
