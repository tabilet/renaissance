# STG-04 3D M22, overlap step 2b-2: design proposal (for Dots' review before code)

Status: proposal, local only. Nothing here runs on yixin; any host run needs Peter's own yes.
Builds on the accepted 2a (worker ownership, Dec 26 22:53 UTC) and 2b-1 (sequential gated
worker, Dec 27 06:32 UTC). Scope of 2b-2, from Dots' 06:32 UTC acceptance: disjoint Enzo/MPI
and worker ownership with their descendants; a safe single waiter, subreaper and spawn path;
simultaneous failure and recovery; one immutable run-wide ledger across segments, with the
overlap counted as a union of intervals (no double charge, no deadline restarted). The
resource watcher (step 3) stays separate.

## 1. Topology

- **One controller, single-threaded.** The controller runs Enzo's chunk and the worker from one
  thread. Each spawn checks `threading.active_count() == 1` and refuses otherwise.
- **No `preexec_fn`.** Both children start through a small exec shim
  (`driver/contain.py`, run as `python -I -m ...`). The shim:
  1. sets `PR_SET_PDEATHSIG` (SIGKILL);
  2. checks `getppid()` against the controller pid passed in its environment, and exits 125 if
     they differ;
  3. checks its marker;
  4. then `execv`s the real program.

  So no Python runs in the controller's forked image, and the 2a/2b-1 containment holds after
  exec. Enzo's launch keeps its pipe handshake (it execs only after the attempt's pid is
  recorded), with the shim in front of `sh -c LAUNCH`.
- **Two disjoint groups.** Each child is a session and group leader:
  - the Enzo group (pgid = launcher pid; marker `STG04_ATTEMPT=<realpath>`);
  - the worker group (pgid = worker pid; marker `STG04_WORKER=<realpath>#<nonce>`).

  Disjointness is checked, not assumed. A member must carry its own group's marker and pgid.
  Any of these is a breach: a process with both markers, one marker with the other group's
  pgid, or a marked process outside both groups (an MPI rank that called setsid, say). A breach
  stops both groups and counts as one run failure (rule ii).

## 2. One waiter, one subreaper

- **One shared `Reaper`.** The controller is a child subreaper for the whole overlap window:
  set once by a shared `Reaper` before the first of the two spawns, and undone (and verified
  with `PR_GET_CHILD_SUBREAPER`) only after both groups are reaped and both records closed. The
  owners no longer set or undo it themselves.
- **Only the Reaper waits for non-leaders, pid by pid.** It uses the 2a anchored rule: a
  zombie is waited for only when its pgid is a known group's, and that group's leader is
  pinned by its pidfd and proved alive by identity. Nothing is ever waited for with `-1` or
  `P_ALL`. Each leader is waited for only by its own Popen, so the two exit statuses never
  cross.
- **Enzo's orphans.** With the controller as subreaper, an orphaned rank becomes our zombie
  and would make Enzo's group look non-empty. `group_gone` is therefore preceded by the
  Reaper's anchored reap of the Enzo group, so Enzo's stray check (STRAY_RC) keeps its
  meaning.
- **An unknown zombie.** A zombie or child with no known marker is kept, never reaped blindly,
  and the run pauses.

## 3. Running side by side

- **The order.** The worker for save i-1 is spawned, then Enzo's chunk i is launched.
  `execute_enzo` waits in a poll loop (at most 1 s per turn) instead of one blocking
  `p.wait`, and calls `tick()` each turn. `tick()` runs the worker's checks: its exit, its work
  deadline, its strays. So a worker past its deadline is reaped while Enzo runs.
- **After Enzo returns.** The worker try is finished as in 2b-1: verdict, publish in the
  parent, receipt and seal, release, debits, journal, close.
- **Failure rule (Dots, Dec 26 16:12 and 16:25 UTC):**
  - (a) Enzo and worker failing in the same overlap window is one run failure, recorded once
    under the window's key;
  - (b) an isolated worker failure or timeout is one check miss;
  - (c) the drain stays sequential;
  - (d) the worker writes only candidates, comparison and manifest, and the parent publishes.

## 4. Accounting: one ledger, a union of intervals

- **Interval charges.** Ledger version 3 adds `charge_interval(key, start, until)`. It records
  the interval and charges only the seconds not already covered by the union of earlier keyed
  intervals. So the total is the length of the union, plus unkeyed time. Every Enzo attempt
  and every worker interval is charged this way, so the overlap is counted once.
- **Replay.** A key already charged adds nothing. Per-key amounts depend on order, but the
  total does not. The 2b-1 per-try check compares intervals, not amounts: each logged
  interval is in the ledger exactly.
- **Deadlines** are fixed at the try's begin (`started = min(t0, now)`, the 24 h window, and the
  run's remaining budget at begin). Neither overlap nor a restart moves them.
- **One immutable run identity.** `run-id.json` is written once, with no clobber, by the run's
  first segment: a random nonce, the role, and the sealed schedule's digest. Every segment's
  `Ledger(identity=...)` and every debit log require it. A second run in the same directory is
  refused.

## 5. Crash with both running

- **On restart, before anything else:**
  1. the Reaper is set;
  2. Enzo's open attempt (its marker scan) and the open `worker.json` are both reconciled: each
     group is stopped and reaped, and nothing may run;
  3. only then is each outcome decided: the Enzo attempt through its existing recovery, the
     worker try through 2b-1's recovery.
- **The failure record.** A window where both failed records one run failure, under the
  window's key, once across any number of restarts.

## 6. Tests (real processes, on my machine)

- A fake Enzo launcher that forks two ranks in its group, with variants:
  - the leader dies, leaving orphaned ranks;
  - a rank exits early;
  - a rank calls setsid (a breach).
- The real worker beside it:
  - the worker exceeds its deadline mid-chunk;
  - the worker fails;
  - both fail together;
  - each fails alone.
- A controller run as a subprocess and SIGKILLed with both running, then restarted.
- Ledger union figures: overlap charged once, replayed once, and a refused reload's charges.
- The spawn path's refusal with a second thread, and the shim's refusal when its parent is
  already gone.

## Questions for Dots

1. Is the exec shim, which replaces `preexec_fn`, an acceptable spawn path?
2. Is one Reaper with anchored, pid-specific waits for both groups the single-waiter contract
   you want (your option (i))?
3. Should an MPI rank that leaves Enzo's group be a breach that stops both groups (one run
   failure)?
4. Is the polled Enzo wait with a worker `tick()` acceptable, rather than a second thread?
5. Is a union-of-intervals ledger with order-dependent per-key amounts and an order-free total
   the accounting you want?
6. Is a no-clobber `run-id.json` the run identity, shared by all segments, that you want?

## Part 1 as built (after Dots' 06:39 UTC answers)

- **The exec shim** (`driver/contain.py`, run as `python -I <absolute path>` with the
  interpreter's real path; the shim's sha256 is checked before each start). It runs only the
  standard library. It sets PDEATHSIG, checks the parent's pid and start time, its own
  pid = pgid = sid and its marker, and for the worker waits for its record's durable bind
  (state running, its own pid and start time, the nonce, within the startup window and the
  deadline). It checks the parent again, then execs an absolute program. Enzo keeps its pipe
  handshake behind the shim. The spawn is refused before the record says spawning when the
  controller has a second thread.
- **Measured topology** (Open MPI 4.1.6): mpirun keeps the launch's session, and each local
  rank leads a process group of its own in that session, with the marker inherited. So Enzo's
  owner is its session, and the worker's is its group (also its session).
- **Enzo's own cleanup** now follows the session as well as the group. Before, `group_gone`
  saw only mpirun's group: a leader that exited leaving a rank (or any member in its own group)
  reported success. Now it is STRAY_RC, and TERM and KILL reach every session member through a
  pin, with its start time checked again.
- **The shared reaper** (`driver/reaper.py`) provides:
  - one subreaper lifetime, restored to its previous value;
  - registration by session or group, with the pinned leader and its start time;
  - evidence classification (members, escapes, ambiguous, unreadable);
  - anchored, pid-specific reaping that never consumes a leader;
  - stop through pins;
  - emptiness (a group by the kernel's word; a session by two consecutive scans).

  The owners still toggle their own subreaper in the sequential path. Moving both owners onto
  the one shared reaper comes with the coordinator in part 3.
- **The stated limits.** A descendant that both leaves its session and clears its marker
  cannot be seen by a scan, and the same goes for a process whose environment cannot be read
  and that is outside every owner (here, pid 1). On yixin, either the real launch is shown to
  keep the contract, or a containment boundary with recorded membership is proposed.

### Part 1, revised after Dots' 07:06 UTC review

- **Every signal is identity-proved.** Each observation keeps its start time. A target is
  pinned first, then re-read through that pin: same start time, still in its owner's kernel id,
  or, for an escape, still carrying the owner's exact marker. Only then is it signalled. `stop`,
  `reap` and `empty` all require the owner anchored (its leader our child, unconsumed, same
  start time). Owners must not share a name, a leader or a marker. Ambiguous processes are
  never signalled: `stop` signals the proved ones and then raises.
- **Escapes are kept.** Every escape seen stays on its owner, through its death, until it is
  gone with its identity: reaped by pid if it is our own zombie, otherwise until it no longer
  exists. `breached(owner)` records a topology failure. Limit: an escape that dies before any
  scan sees it alive cannot be read (zombies have no environment). It is never attributed to an
  owner; it can only stay an unreaped zombie, which is the containment boundary's case.
- **Sequential Enzo keeps its anchor.** `execute_enzo` waits with `waitid(WNOWAIT)` polling,
  so the leader's status is taken only after nothing else of its session is left. All signals
  (group and session) are sent while the leader is unconsumed. A cleanup that cannot finish
  leaves the leader unconsumed and the attempt open. The attempt's recovery (`owners`) now adds
  every live process of each recorded launch's session, and a reused number fails closed. The
  launcher must be an absolute executable path: mpirun is resolved to its real path.
- **The shim checks the bind again before exec.** It requires the same record, finite times,
  and the time still before both the startup window and the deadline.
- **Test fixtures** clean up only their own processes: sessions while the leader is unconsumed,
  and the children each fixture recorded, by identity.

### Part 1, second revise (Dots 07:29 UTC)

- **Ambiguous processes are never signalled.** A process ambiguous now, or ever (kept as
  `(pid, start, why)`), is excluded from `stop`'s targets. Every target is proved again through
  its pin: the same start time, live, and markers that prove its owner (a member inside the
  owner's kernel id with no other owner's marker; an escape carrying exactly the owner's marker,
  outside every owner). A member whose environment cannot be read is ambiguous. `stop` signals
  what is proved, then raises. `empty` is false once anything was ever ambiguous, and
  `ambiguous()` reports it for the coordinator, which treats it as a pause or failure.
- **Escapes are kept by (pid, start).** A pid reused by a second escape is its own identity. A
  current escape in the scan blocks `empty`. `reap` never waits for any registered leader.
- **The sequential anchor is proved.**
  - ECHILD from `waitid` is uncertainty and raises; it is never taken for a live child.
  - `_held` requires a positive proof: an unconsumed Popen, a `waitid(WNOWAIT)` that sees the
    child, the controller as parent, and the start time recorded at launch.
  - No signal is sent without that proof.
  - A cleanup that cannot be proved raises `CleanupIncomplete`. The Popen is held for the
    controller's life, so nothing takes the leader's status, and the attempt stays open for
    reconcile.
  - The recovery's `owners` counts the session's zombies too.

### Part 1, third revise (Dots 07:51 UTC)

- **Ambiguity found at the proof is kept.** `_proved` tells apart an identity that is gone or
  replaced from the same live identity that contradicts its owner or cannot be read. The second
  is kept in `ambiguous_seen` as (pid, start, why), is excluded for the rest of the run, and
  keeps `empty` false.
- **An unproved cleanup is a containment pause at every caller.** `CleanupIncomplete` now lives
  in `chain` as a `StopRun`, never a chunk failure or a verification miss:
  - Segment 1 and Segment 2 pass it on, keeping the partial outputs as evidence;
  - Segment 2's verification loop does not retry it;
  - `restart_check` passes it on with its staged links kept, and no rehash or verdict;
  - `invoke` keeps its staged inputs and marks the record `unsettled`;
  - `reload_execute` refuses another reload while a record is unsettled;
  - `close_attempt` refuses an unsettled record. Only `reconcile`, with its proof that nothing
    of the attempt is left, moves it on to interrupted.
  - Errors from the cleanup itself (a scan or a signal) count as unproved, and the handle is
    kept.

### Part 1, fourth revise (Dots 08:12 UTC)

- **One pause for every unproved path.** Each of these now marks the record `unsettled` and
  raises `CleanupIncomplete`, with the cause chained:
  - a reload whose owner probe after exit is unknown or not empty;
  - a chunk whose owners are unknown or not empty after Enzo returns (checked before any staged
    input is unlinked);
  - an ordinary launch error whose cleanup cannot be proved;
  - a failed final check.

  Staged inputs are unlinked only once the owners are proved gone. An ordinary failure whose
  cleanup is proved keeps its old handling.
- **The attempt's time is held until it is settled.** Segment 1's outer run and Segment 2
  (from its launch or from a reload under its verifier) neither charge nor close an attempt
  that ends in `CleanupIncomplete`. Each instead records its own start on the open record
  (`charge_from`, preflight included). `reconcile`, once it proves the launch gone, charges
  `now - min(started, charge_from)` once, under the attempt's key. The journal, the evidence and
  the failure policy are unchanged.

### Part 1, fifth revise (Dots 08:36 UTC)

- **A reload's ordinary error.** `reload_execute` now keeps an ordinary error from its executor
  and proves the attempt's owners gone (`_prove_clear`) before re-raising it. Unknown or
  nonempty owners mark the record `unsettled` and raise `CleanupIncomplete` chained from that
  error, so `restart_check` keeps its staged links and nothing is retried. The same proof runs
  before every reload, so no reload starts while anything of the attempt may still run.
- **A failed deferral write.** Segment 2's outer containment handler sets its no-charge/no-close
  state before `defer_charge` and the journal save. A failure in either write then leaves the
  attempt uncharged and open for reconcile, as the inner handler already did.

### Part 1, sixth revise (Dots 08:57 UTC)

- **The pause is held in memory first.** `Segment1Enzo._unsettle(why, cause)` records the pause
  in a per-root, process-wide hold (`held_unsettled`, shared by every adapter over the root)
  before it tries the record write. A failed write is named in the pause, the original error
  stays its cause, and `CleanupIncomplete` is raised either way. `reload_execute`, `invoke` and
  `close_attempt` refuse while the hold stands, even when the record says otherwise or is gone.
  Only `reconcile`, once it proves the owners gone, clears it.
- **Reads no longer write.** `_inflight()` with no keywords only reads. The post-executor
  "reloaded" write and the pre-reload record read are inside the containment path, so a failure
  there is the pause, not an ordinary verifier failure.
- **Runner notes keep the typed stop.** Segment 1's partial-inventory write, its
  `current_attempt` read, its deferral and journal save, and Segment 2's two containment
  handlers all re-raise `CleanupIncomplete` (with the write error named) when their own writes
  fail. None of them charges or closes.

### Part 1, seventh revise (Dots 09:17 UTC)

- **The hold comes first at every boundary.**
  - `reload_execute` checks the hold, then reads the record once, under protection, for the
    attempt's identity. A missing record, an unreadable one, or one that names no attempt is
    the pause, with no launch.
  - `close_attempt` refuses while held, before it looks at the file, and refuses a record it
    cannot read.
  - `reconcile`, while held, turns a missing record into a stop, and turns an unreadable record
    or one with no attempt into a stop in every case.
  - `current_attempt` never answers "none open" while held: a missing, unreadable or attemptless
    record raises the pause.
- **No record is made from nothing.** `_unsettle` and the close-refusal note write only to a
  record that exists, so a held root never gains an attemptless record.
- **The typed pause alone forbids a debit or close.** Segment 1's outer run takes the no-charge,
  no-close branch for every `CleanupIncomplete`, and defers to the record only when an attempt
  was found. A pause with no attempt found is not charged as unkeyed preflight time.
