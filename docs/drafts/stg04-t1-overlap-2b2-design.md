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

## Part 2 build plan (after Dots' 09:36 UTC acceptance of part 1)

Scope: Dots' answers 5 and 6 (06:39 UTC) and the 09:36 UTC carry-forward. The polling
coordinator, dual failure and crash recovery are part 3. No cap changes.

### A. The run manifest (`driver/run_id.py`, new)

- **Where and when.** `out/run-id.json` is published by `build_runner` and `build_segment2`
  before their first side effect (before the ledger, the journal or `segment1/` are made).
  Publication is no-clobber: write `run-id.json.<nonce>.new`, fsync, `os.link` to
  `run-id.json` (which fails if it exists), unlink the temporary name, fsync the directory.
- **Content.** `{version: 1, nonce: 32 random hex, plan: {...}, plan_sha256}`, where `plan` is
  the canonical common run plan, known before Segment 1 starts:
  - the role, and the approved budget, wall cap, retention and stop policy;
  - the build's SHA-256 and the rank count;
  - the initial source: the IC files' digests (Segment 1), or T2's schedule, config and
    start-save seal for T2b;
  - the static memory plan's digest;
  - the physical and analysis configuration's digest, which includes the schedule generator's
    config. That is the predeclared successor contract: Segment 2 regenerates its schedule from
    it and refuses a schedule that differs.
  Transition and save seals are not in the manifest. They are chained to it: every journal
  entry and seal record carries the nonce.
- **Reuse.** A later build reads the manifest, checks its fields and digest, and refuses a plan
  that differs. It never rewrites the manifest. If run artifacts exist (ledger, journal,
  `segment1/`, attempt or worker records) and the manifest does not, the build refuses. If the
  first publication was cut (only a temporary file is left and no artifact exists), the
  temporary file is removed and a fresh manifest is published.
- **Everywhere.** The ledger, both segment journals, the in-flight attempt record, `worker.json`,
  the try debit log and every window record carry `run: nonce`, and each is refused when the
  nonce differs.

### B. Ledger version 3: a union of immutable intervals (in `run.py`)

- **State.** `{version: 3, run, budget_s, baseline_s, baseline_keys, intervals: {key: {start,
  end, owner}}, open: {key: {start, owner, cap_s, deadline}}, last_seen, used_s}`.
- **`begin(key, start, owner, cap_s)`.**
  - It persists an open interval before the owner's work starts. Its cap is the minimum of the
    per-try 24 h, the run's remaining budget at begin (live open siblings counted up to now),
    and any absolute global deadline.
  - It returns the absolute deadline. A repeated begin returns the stored cap and deadline,
    never a larger one.
- **`charge_interval(key, start, end, owner)`.**
  - It records an immutable interval and closes the open one of the same key, whose start must
    match.
  - The same key with the same endpoints and owner is a no-op that returns False. The same key
    with different endpoints is a conflict (ValueError, which the callers turn into a pause).
- **The total.** `used_s = baseline_s + |union of intervals|`. It is recomputed on every load
  and check, and never depends on charge order. Unkeyed time (a refused preflight) becomes a
  keyed interval of its own (`preflight/<n>`), so nothing is counted beside the union.
- **Remaining.** `remaining_s(now) = budget_s − baseline_s − |union of closed intervals and open
  intervals clipped to now|`.
- **One clock.** Wall time (`time.time`) throughout. The ledger refuses:
  - nonfinite or reversed intervals;
  - a `now` earlier than `last_seen` by more than 1 s (clock regression). The run pauses
    rather than guessing.

  A crash gap is charged as before, from the attempt's start to the reconcile time. Across a
  reboot the wall clock is the only basis, and a backward jump pauses.
- **Migration.** A v2 ledger with this role's identity and no open state becomes `baseline_s =
  used_s` and `baseline_keys = keys + legacy_keys`, because v2 never overlapped. A charge
  under a baseline key returns False. Nothing is inferred about overlap. A v2 ledger with
  another identity is refused.
- **Validation.** Each logged debit in 2b-1's try debit log must appear in the ledger as the
  same interval (key, start, end), not as an amount.

### C. Reconcile binds the hold to an authenticated identity (the 09:36 UTC carry-forward)

- **Validation.** The in-flight record must carry `run == nonce`, and its `attempt` must be
  `realpath(root)/attempt-NNN`: an existing directory, matching the record's own `started` and
  its `attempt.json` nonce. An empty, relative, outside or mismatched attempt is a stop, never
  a proof of absence.
- **Settlement before release.** `reconcile` takes the ledger's `charge_interval` (and the
  window record, in part 3). After the owners are proved gone it settles the interval
  `[min(started, charge_from), now]` under the attempt's key, and only then clears the hold
  and marks the record interrupted. If that write fails, the hold stays and the run stops.

### D. Tests (mine, on my machine)

- **Manifest:**
  - a wrong nonce on each record kind;
  - the same role with a different schedule, build or config;
  - a missing manifest with existing artifacts;
  - a conflicting second publication (two writers race on `link`);
  - an interrupted first publication;
  - a cross-segment restart reusing the manifest;
  - no regeneration on any path.
- **Ledger:**
  - reversed charge order;
  - adjacent, equal, nested and disjoint intervals;
  - a replayed key with the same interval, and with a different one;
  - a partial two-owner cut;
  - spent budget with no ended interval;
  - restart, and a clock jump backwards;
  - the total against an independent union;
  - v2 migration;
  - a cap that never grows on resume.
- **Reconcile:**
  - a malformed but parseable record (an empty or relative attempt, another root, a wrong
    nonce);
  - the wrong attempt identity;
  - a settlement write that fails between proof and release (the hold stays, nothing charged
    twice).

### Questions for Dots

1. Is the canonical plan above (with the schedule generator's config as the predeclared
   successor contract for Segment 1) the binding you want?
2. Should refused preflight time become its own keyed interval in the union, as above, rather
   than a separate unkeyed sum?
3. Is a 1 s tolerance for clock regression, followed by a pause, acceptable?

### Part 2 build plan, revised (Dots 09:39 UTC)

**B. Ledger v3, built in isolation** (`driver/ledger.py`, `driver/test_ledger.py`; not wired yet)

- **Coordinate.** Within a boot, time is the anchor's wall time plus the `CLOCK_BOOTTIME`
  elapsed since the anchor, so a suspension consumes budget. The anchor (boot id, wall time,
  boot time) is persisted on the first use in each boot, and wall-clock adjustments within a
  boot move nothing. A new boot anchors at its wall time, which must not be behind the last
  accepted time; otherwise the ledger refuses (a pause). There is no tolerance window. A forward
  leap across a reboot is consumed. Every read persists the high-water mark (`last_seen`), and
  no interval endpoint is ever rewritten.
- **`begin(key, owner, cap_s, deadline, start=, after=)`.**
  - The interval is persisted before the work starts.
  - A replay must name the same owner and, when the caller recorded it, the same start, or it
    is a conflict. It returns the stored interval: never a larger cap, never a new start.
  - The cap is computed after the interval itself is counted: the least of `cap_s` (at most
    the frozen 24 h), the budget left on the live union (open siblings clipped to now), and the
    absolute deadline. An expired budget or deadline gives a cap of 0.
  - `after=` starts the interval at a settled predecessor's end (preflight to attempt at one
    boundary), and a replay checks that boundary.
- **`settle(key, owner, end=None)`.** It fixes the end once. A replay with the same end returns
  `(interval, False)`. Any other end, another owner, or an end outside `[start, now]` is a
  conflict. `interval(key)` gives the stored end, so recovery reuses it rather than choosing a
  new `now`. `left_for(key)` checks the live union and the interval's own deadline at every
  launch, poll and settlement.
- **The total.** `used_s` is the union of all intervals (open ones clipped to now), recomputed
  whole on every load, read and write, and refused if the stored figure differs.
- **Migration: refused.** A version-1 or version-2 ledger is not loaded. No authenticated
  pre-overlap baseline exists to import (nothing of T2 or the main run has run), so a run
  directory without a manifest starts fresh. An explicit historical import would be a
  separate, reviewed tool.

**A. Manifest (next, with your answer 1)**

- **Plan.** The plan also binds:
  - the schedule generator's implementation digest (its module's SHA-256) next to its config
    and every input it reads;
  - the full launch: binary, launcher (`mpirun` real path and digest), shim digest, the
    environment keys the launch passes, the physical and analysis configuration, the ranks, the
    limits and the policies.
- **Segment 2's binding.** Before any Segment 2 effect, the generated schedule's digest and the
  exact authenticated transition seal are persisted together in one record chained to the
  nonce. Regeneration is checked against that record.
- **Reuse.** The manifest is checked against the caller's independently derived plan, field by
  field, and not only against its own digest.
- **A losing publisher** (its `link` fails) leaves the other publisher's temporary file alone.
  It removes only its own temporary file, then reads and validates the winner's manifest
  (fsynced) before it goes on.
- **Artifacts.** The check for existing artifacts covers both segments, `segment1/`, both
  journals, `inflight.json`, every `attempt-*`, `worker.json`, `try-debits.json`, window
  records, the ledger and the segment-2 log.

**C. Exactly-once settlement (with the ledger, once the manifest is in)**

- **The settlement identity.** It is the original durably registered one: the run's nonce, the
  attempt key, the owner, and the interval's start as the ledger recorded it at `begin`. The
  in-flight record stores these at launch, and reconcile accepts a record only when all four
  match the ledger's open interval and `attempt` is `realpath(root)/attempt-NNN` with its own
  `attempt.json` naming the same nonce and start.
- **Order of settlement.**
  1. Persist the chosen end on the in-flight record (the intent). A recovery that finds an
     intent reuses it.
  2. Call `settle(key, owner, end)` once. A replay is `False`, with the same interval.
  3. Persist the receipt (the settled interval) and the interrupted state, and read them back.
  4. Release the hold.

  A cut at any boundary resumes at the first step not shown done, with the same end. Each
  boundary has a failure test.

### Ledger v3, revised (Dots 09:57 UTC)

- **A settled interval never runs again.** `left_for` gives 0 for a settled key. The new
  launch gate `admit(key, owner)` refuses a settled, unknown, foreign or exhausted key before
  any process effect. A replayed begin still returns the receipt.
- **Caps.** A loaded cap above 24 h is refused. A replay that asks for a smaller cap or an
  earlier deadline gets the smaller one in what is returned, and the stored interval is not
  rewritten. A handoff (`after=`) carries the predecessor's fixed deadline, so the preflight's
  24 h from its own start bounds the attempt too.
- **One controller.**
  - Each Ledger holds an exclusive, nonblocking `flock` on `<path>.lock` for its life. The lock
    file is opened close-on-exec, and its holder's pid, start time and boot are written in it.
  - Every call checks that the process still holds the lock, so a second controller is refused
    at construction (the holder is named), a closed controller does nothing, and a forked child
    is refused.
  - Refusing a missing ledger when run artifacts exist is the manifest's gate (part 2 A), before
    any live use.
- **Across a boot, only a trusted mapping.** A new boot over an existing ledger is anchored only
  when a `trusted_wall` source vouches for the wall time, and that time is not behind the last
  accepted time. Without such a source the ledger refuses. Which source on yixin can vouch
  (for example the time daemon's synchronized state) is a question for Peter before any live
  use. Until then, a reboot pauses the run.
- **A real oracle.** The random test now uses integer clocks and counts the unit cells covered
  by any interval: no ledger code is involved. It closes every open interval in both orders
  and compares the ledger's endpoints and total. A failed directory flush after the rename
  leaves the running instance refusing (memory and file disagree). A new controller then reads
  the renamed file and replays the same interval. The C end-intent and receipt boundaries are
  tested at wiring.

### Ledger v3, second revise (Dots 10:11 UTC)

- **No advisory replay.** A replay that asks for a tighter cap or an earlier deadline on an
  open interval is refused, and the one ceiling stays the original. A settled interval's replay
  returns its receipt only, and `admit` still refuses it.
- **The lock is the inode, checked.**
  - The ledger's path is canonical (realpath), and the lock file is never unlinked during a
    run.
  - Before every protected effect, `_owned` checks that `fstat(fd)` and `lstat(path)` are the
    same regular file the instance locked. A removed or replaced lock file stops the holder,
    even though a second controller can then lock a new inode.
  - In a forked child (`os.register_at_fork`), each instance closes its inherited descriptor
    without `LOCK_UN`, so the parent keeps its lock. `close()` in a child does the same.
  - The descriptor is close-on-exec.
- **The contender fixture** finds the checkout from its own `__file__`.
- **Reboots.** A reboot pauses the run until a separately verified time source is chosen (Dots
  agreed: a synchronized-state flag alone does not prove an accuracy bound).

### Part 2 A in isolation: the run lock and the manifest (`driver/run_id.py`)

- **`RunLock(out)`.**
  - The lock is `realpath(out)/run.lock`. It is created (`O_EXCL`, `O_NOFOLLOW`) only in a
    directory with no run records and no manifest. Where either exists and the lock is absent,
    the lock is refused and none is made.
  - An existing lock is opened `O_NOFOLLOW`, so a link refuses. A directory or a fifo refuses
    too: the file must be regular before anything is written to it.
  - It takes an exclusive nonblocking `flock`, kept until `close()` (cleanup included); the file
    is never unlinked. Its first write keeps the lock's own token, made once with the lock.
    Where a manifest exists, a lock without its token is refused.
  - `check()`, before every protected effect, requires that this pid holds the lock and that
    the path is still the same regular inode. A forked child drops its copy without unlocking,
    and the descriptor is close-on-exec.
- **`bind(lock, plan)`.**
  - The plan has exactly the agreed fields (role, budget, wall cap, build, ranks, launcher and
    its digest, shim digest, environment keys, initial source, memory plan, configuration,
    generator, policies) and is plain finite JSON.
  - With no manifest and no run records, it publishes one: a temporary file named with its own
    nonce, fsync, `link`, unlink of its own temporary file, directory fsync. The manifest
    records the lock's token and inode.
  - A loser of the link removes only its own temporary file and validates the winner.
  - An existing manifest must be a regular file (not a link), must hold (fields, a hex nonce,
    the plan digest), must name this lock's token and inode, and must bind the caller's plan
    field by field. A differing field is named. It is never rewritten.
  - Run records without a manifest are refused, never adopted.
- **The limit, stated.** A lock file removed and made again on a reused inode number with the
  token copied in cannot be told apart. The code never removes the lock, and an empty or
  tokenless lock made again is refused.

### Part 2 A in isolation, revised (Dots 10:40 UTC)

- **Durable on every bind.** Every successful `bind` makes the manifest durable before it
  returns, whether the bind published the manifest or reused it. It opens the exact regular
  file (`O_NOFOLLOW`), fsyncs it, fsyncs the directory, reads it back unchanged and rechecks
  the lock. A failed flush refuses the bind. The `linked` test point now sits between the link
  and the flush.
- **The plan's values.**
  - **Role** is one of T3, T2, T2b and main.
  - **Budget** is positive, finite, and at most the approved week.
  - **Wall cap** is positive, finite, and at most a day.
  - **Ranks** is a positive integer (not a bool or a float).
  - **Five fields are SHA-256 digests:** the build, the shim, the memory plan, the
    configuration and the generator.
  - **Launcher** is `{path: absolute, sha256}`.
  - **Environment keys** are a list of distinct names.
  - **Initial source and policies** are nonempty mappings.
  - **The manifest's own fields are typed strictly:** version, nonce, plan digest, and the
    lock's token, device and inode.
- **The lock's token is never rewritten.**
  - It is the file's first line (32 hex digits and a newline), written once when the lock is
    made.
  - Each controller rewrites only the holder's line after it (truncate to 33 bytes, then
    write), so a cut there cannot lose the token.
  - The manifest now records the token, the device and the inode.

## Part 2 wiring plan: W1, the lock and the manifest in the builders (after Dots' 10:54 UTC acceptance of A)

The wiring is in three steps, each reviewed on its own:
- **W1:** the lock and the manifest in the builders;
- **W2:** ledger v3 in place of v2, with the runners' clock as the ledger's coordinate and every
  charge an interval;
- **W3:** C, exactly-once settlement.

### W1 proposal

- **Order in every builder.** First `RunLock(out)`, then `bind(lock, plan)`, and only then any
  directory, ledger, journal, log or staging. `build_t2b` takes the lock and binds before it
  makes `out/segment1` or stages T2's save. The admitted controller keeps `run = (lock,
  manifest)` in its context until its cleanup ends.
- **The run check.** `run.check()` runs before every protected effect: a ledger operation, a
  launch, a journal write. It checks the lock, then reads the manifest back through a
  descriptor whose device and inode must equal the ones bound.
- **One plan per role directory, derived by each builder from frozen inputs.**
  - `role`, and `budget_s = BUDGET_H[role] × 3600` exactly.
  - `wall_cap_s`: T3 uses `eo.wall_cap_s(enzo_text)`. Segment-2 roles use the approved one day;
    a cap below a day is accepted only for a fixture, and the plan says so.
  - `binary_sha256`, `ranks`, the launcher (`mpirun`'s real path and its SHA-256) and the shim's
    SHA-256.
  - `environment` replaces `env_keys`. It is the exact sanitized launch environment: allow-listed
    names and their values (`PATH`, `HOME`, `LANG`, `LC_ALL`, `TMPDIR`, `LD_LIBRARY_PATH`,
    `OMP_NUM_THREADS`, and the prefixes `OMPI_`, `PMIX_`, `HDF5_`, `UCX_`). `execute_enzo` and
    the worker spawn pass only this environment plus the driver's own `STG04_` markers, and
    each launch refuses if its environment differs from the bound one.
  - `initial_source`:
    - T3: the IC files' digests;
    - T2 and main: the same IC digests, as a new required argument of `build_segment2`, so the
      segment-1 run of that role binds the same plan;
    - T2b: T2's schedule digest, T2's start-save seal digest and T2's run nonce.
  - `memory_plan_sha256`: the static plan's digest.
  - `config_sha256`: segment-2 roles use the generator's role config; T3 uses its Enzo text,
    write check, schema and sizes.
  - `generator_sha256`: the SHA-256 of `params/generator.py` and `driver/sample_schedule.py`.
  - `policies`: exact per role (retention, stop plan, write check, the read-back approval digest).
- **Segment bindings, chained and not in the manifest.** Before its first effect, Segment 2
  writes `segment2-binding.json` once, holding the nonce, the schedule digest and the exact
  transition seal digest. On reuse it is checked against the builder's own values, and the
  segment-2 journal identity carries the nonce.
- **What this means for T2 and main.** They have no segment-1 builder yet, and their transition
  lives in `out/segment1`. So `build_segment2` for T2 and main runs only under a manifest that a
  segment-1 builder of that role published, which keeps them unrunnable (fail closed) until
  that builder exists. Tests publish the manifest through the same `open_run(out, plan)` the
  segment-1 builder will use.
- **Schema totality.** An unhashable role, an oversized number or any other malformed value
  gives a typed `RunIdError`, never an incidental exception.

### Questions for Dots

1. Is this per-role plan, with the ICs as T2's and main's initial source and the transition in a
   chained segment-2 binding, the right split?
2. Is the allow-listed sanitized environment acceptable as the bound launch environment?

### W1 as built (after Dots' 10:57 UTC design acceptance)

- **`run.Run`.**
  - **Admission order.** A fixture may never open a directory under `ROOT`, and a production run
    must live under it. The order is: `RunLock`, then `bind` (create only where the role's
    builder may), then the run's own `home/` and `tmp/`, then the bound launch environment.
  - **The run check.** `check()` runs the lock check, then reads the manifest back through
    `O_NOFOLLOW` and requires the device and inode it bound and the same content; a failure is
    a `StopRun`.
  - **`guard(fn)`** wraps every protected effect: each launch and reload (the executor), each
    journal write (promotion, release, debit intent), each ledger charge, each deletion, the
    seal, the attempt close and reconcile (segment 1), and T2b's staging.
  - **`bind_segment`** writes the chained successor record. `close_run(ctx)` releases the lock at
    the controller's end; the production `main` closes it after its record is written.
- **T3 (`build_runner`).**
  - The plan is derived first: the exact budget, the wall cap from the Enzo text, the IC digests
    (required unless `fixture=True`), the static memory plan, and a config of the Enzo text
    digest, write check, schema, sizes, CPU dumps, phases and read-back approval. The policies
    are `one_chunk` with no deletes.
  - The run is admitted before `segment1/` or the ledger exist, and the adapter writes the run
    nonce into the in-flight record. `reconcile` refuses a record without the run's nonce.
- **T2 and main (`build_segment2`).**
  - Production requires `ic_digests` and the one-day cap, and binds an existing manifest only
    (`create=False`), so it stays refused until their segment-1 builder exists.
  - A fixture may publish beside the records it made before (its stand-in for segment 1). The
    plan marks it (`fixture`, `fixture_adopted` with the names, recorded once), and only T2 and
    main fixtures may do so.
  - Before any segment-2 effect, `segment2-binding.json` is bound, holding the schedule digest,
    the exact transition, the cap, whether the stop is pinned, the phases and T2b's source. The
    journal identity carries `run_nonce`.
- **T2b (`build_t2b`).**
  - T2's manifest is only read (its role must be T2; a fixture T2 may lack one), and its nonce
    goes into T2b's initial source.
  - T2b's run is admitted (created: its first segment) before `segment1/` is made, and T2's save
    is staged only under it, through the guarded stage step. T2b never adopts records.
- **Every artifact counts.** Every entry of the run directory other than the lock, the manifest
  and a manifest publisher's temporary file is a run record for the refusals.
- **The launch environment (`driver/launch_env.py`).**
  - **Fixed values:** `LANG` and `LC_ALL` are `C.UTF-8`, `OMP_NUM_THREADS` is 1, and
    `PYTHONNOUSERSITE` and `PYTHONDONTWRITEBYTECODE` are set.
  - **Paths:** `PATH` holds the verified launcher's and interpreter's directories, then
    `/usr/bin:/bin`. `PYTHONPATH` is this checkout. `HOME` and `TMPDIR` are the run's own
    directories. `LD_LIBRARY_PATH` is set only to approved absolute directories, and MPI
    settings only as approved exact `OMPI_MCA_` names and values.
  - **No ambient variable passes.** `execute_enzo` and the worker spawn use the bound
    environment plus the controller's markers, under an exact list of marker names. A test's
    shim hold point passes only when no run is bound. A caller-supplied worker environment
    other than the bound one is refused.
- **The plan's schema** now has `interpreter` (path and digest), `entrypoints` (the shim,
  worker, analysis worker and processing modules' digests) and `environment` (names and
  values) in place of `env_keys`.
- **Production stays closed.** `PRODUCTION_OPEN = False`: `main` refuses to execute until W2, W3,
  part 3 and step 3 are accepted.

### W1 revised (Dots 11:29 UTC)

1. **Production closed at the builders.** `build_runner`, `build_segment2` (and so `build_t2b`)
   and `Run` refuse a non-fixture build while `PRODUCTION_OPEN` is false. The refusal comes
   after every validation and before any effect, so the production host is not touched, and
   the dry run and fixtures still work. A production build must also name its approved
   launcher.
2. **One admitted run per process, with its own environment and executables.**
   - `Run` refuses while another run is admitted in this process.
   - At admission it binds the launch environment and the launcher path (`_mpirun_path` then
     returns the bound path and never searches `PATH`). At close it clears both, so an admitted
     launch never falls back to the default.
   - `check()` also requires that the bound environment and launcher are the run's own.
   - `launch_check()` runs before every launch and reload. It hashes again the launcher, the
     interpreter (which must also be this process's), the shim, the entrypoints and the build:
     always for a production run, and for a fixture when the build is a real file. Segment 2
     runs it inside `rehash`, within the attempt's cap.
   - T3 compares an explicit `binary_sha256` with the actual file.
3. **Guards at the real callers.**
   - **Segment 2:** the attempt's `invoke` checks the run before its directory or any staging,
     and `close_attempt`, `reconcile`, `defer_charge` and `seal` are guarded. So are the
     verifier (before its restart staging), every log line, the journal writes, the ledger
     charge, the deletion and every processor method (`Guarded`).
   - **T3:** the verifier and `defer_charge` are guarded too.
   - **The check itself.** A lock that no longer holds becomes a `StopRun`. `restart_check`
     passes a `StopRun` up with its links kept, never as a failed check. `check()` also reads
     back every bound successor record by the same file identity.
   - **A failed log line.** When the stop-budget line cannot be written after a launch that
     raised (a containment pause), the pause stands.
4. **T2b's source is one run.** T2's manifest (role T2, this build), its
   `segment2-binding.json` (chained to that manifest, on T2's schedule) and its journal
   (`run_nonce`) must agree before anything is staged. A sparse fixture T2 journal is refused
   outside a fixture T2b, and `build_segment2` no longer takes an existing run.

## W1 second revise (Dots, Dec 27 11:52 UTC)

1. **Starting files and the build, at launch.** Before staging, the first chunk requires `ic_dir`'s
   regular files to be exactly the run's bound inventory, and refuses links; after staging it hashes
   the staged files against the inventory and removes them on a mismatch. Either is a `StopRun`
   with nothing launched. Both builders bind and launch the build by its real path. A launch guard
   takes the time spent hashing out of the attempt's timeout, and raises `Failure` with no launch
   when nothing is left.
2. **A run stop is never a failed chunk.** Segment 1 and segment 2 pass `StopRun` up unchanged from
   invoke and seal, keeping partials and evidence best-effort, and journal no failure for it. The
   compare paths and the CLI's final record are guarded.
3. **T2b's source, fully bound.** `build_t2b` builds an immutable `_T2bSource` (T2's nonce, manifest
   and binding digests, schedule, transition, seal digest) only after checking role, build, journal
   nonce, schedule, transition (binding against journal), ranks and memory plan, and, for a
   production T2b, that T2 is no fixture. `build_segment2` refuses a T2b without that source object.

Tests: an IC added or replaced after admission; the build given by a relative link; hashing time
shortening the timeout; a real step with a changed build and a valid manifest (a `StopRun`, no
failure journaled); the same nonce and schedule with another transition or ranks; a fixture T2 under
a production T2b; `build_segment2` called with `build_t2b`'s own arguments but no, or a forged, source.

## W1 third revise (Dots, Dec 30 18:23 UTC)

1. **One controlled T2b path.** `build_segment2` refuses T2b outright. `build_t2b` passes only T2's
   directory, T2's generator config and the E1 time to the private `_segment2`, which refuses any
   schedule, transition, staging step or source for T2b. `_t2_source` reads and authenticates T2's
   records there (no effects); the source record is made inside it and never accepted from a caller.
   After admission `_stage_t2b` stages T2's save and checks the staged copy against the retained
   source (both seals authenticate, same file names and hashes, same dump name, cycle and time), a
   `StopRun` otherwise.
2. **T2's configuration and identity, bound at publication.** T2's segment-2 binding now carries the
   canonical config (whose digest is the manifest's `config_sha256`) and `identity_sha256`, the digest
   of the journal identity, computed before the binding is written. T2b requires: the config's digest
   equals the manifest's, its generator config equals `repr(T2's config)`, the manifest's generator
   code digest equals this checkout's, the journal identity's digest equals the bound one, and the
   journal's schema, write check, sizes, analysis, cap, phases and stop equal the bound config and
   binding; T2b's own write check and schema equal T2's; the start save authenticates in T2's root.
3. **Provenance before admission, on the real source.** For T2b, `write_provenance_problems` runs on
   T2's authenticated start save in T2's root, before admission and before any staging.
4. **IC I/O is a run stop.** Listing, linking and hashing the starting files moved into
   `_stage_ics`; any `OSError` there removes the links made so far and raises `StopRun` before launch.

Tests: a real `_T2bSource` with fake digests, a substituted staging step and a caller's schedule, all
refused with nothing staged; a staged copy that is not T2's save; the same nonce and schedule with
another config, no config, a consistently forged schema or analysis, another identity, other phases,
T2b's write check or schema, or other generator code; a production-shaped T2 whose provenance check
runs on T2's start save before the (closed) production gate; a removed, half-linked or unlistable
starting-file directory, each a `StopRun` with nothing launched or left staged.

## W1 fourth revise (Dots, Dec 30 18:51 UTC)

1. **Only a complete production T2.** A production T2b now also requires T2's exact production
   policies (`segments` both, `retention` T2, `fixture` false, nothing else), a manifest whose
   initial source is only a nonempty bound IC inventory, an analysis step in both the bound config
   and the journal identity, the generator config, and a production schedule and stop (journal and
   binding unpinned, no source). An internally consistent T2 with no ICs and no analysis is refused.
2. **Provenance tested for real.** The production-shaped T2 fixture is now complete: its start save
   carries a sealed `MetaDataSimulationUUID`, its config and identity carry production analysis
   digests, its manifest binds ICs. The real `write_provenance_problems` runs unmocked: the matching
   UUID passes every check and reaches the closed production gate with nothing staged; another or
   no UUID is refused before staging.
3. **Mixed staging.** A `StopRun` inside IC staging (such as a later link) now takes the same cleanup
   as an I/O error; a link that cannot be removed is named in the stop instead of being swallowed.

## W2 proposal: ledger v3 in the builders (after Dots' 19:14 UTC acceptance of W1)

Scope: replace the amount ledger (`run.Ledger`, v2) with `driver/ledger.py` (v3) in `_build_t3` and
`_segment2`, make its coordinate the runners' clock, and turn every charge into a keyed interval.
Exactly-once settlement (intent, settle, receipt, release, `admit` at every launch) stays W3; W2
keeps today's settlement points and only changes what they write. Production stays closed.

- **One ledger per run, bound to it.** `ledger.Ledger(out/ledger.json, budget_s=plan["budget_s"],
  run=run.nonce)`, made only after admission, every call behind `run.check()`. A v1/v2 file is
  refused (v3's rule). `run.Ledger` is removed from the builders; its tests move to the v3 API.
- **One clock.** The runners, adapters, verifier and comparator get `clock = ledger.now`. A
  production builder refuses a caller `clock`; a fixture may inject the ledger's `wall`,
  `boottime` and `boot_id` (and then its runner clock is still `ledger.now`), so every deadline,
  stop budget and interval endpoint is in one coordinate.
- **Keys allocated before the work.** Each runner try gets a key before its preflight, persisted
  in the runner's own journal first: segment 1 `s1/try-<n>`, segment 2 `s2/<i>/try-<n>` (n is the
  journaled invocation count). The adapter writes that key into the attempt's in-flight record, so
  reconcile settles the same key. `begin(key, owner=run.nonce, cap_s=interval, deadline=None,
  start=t0)` returns the cap; the attempt deadline becomes `start + cap` (replacing `t0 +
  remaining_s()`), so overlap with an open worker interval shortens it.
- **Charges become settlements.** Every `charge(seconds, key)` site becomes `settle(key, owner,
  end)`:
  - segment 1 `_charge` and segment 2's `finally` charge: `settle(key, end=clock())`;
  - a deferred (contained) attempt: no settle; the open interval keeps its start (this replaces
    `defer_charge`'s `charge_from`), and reconcile settles it at its proof time;
  - recovery's `found["charge_s"]`: `settle(found key, end=the reconcile proof time)`;
  - analysis in-process tries: `begin` at `t["t0"]` (persisted before the try), `settle` at its end;
  - worker tries: each debit-log part `(key, start, until)` is `begin(part, start=start)` then
    `settle(part, end=until)`; replay checks `interval(part) == (start, until)` instead of amounts;
  - an unkeyed preflight refusal becomes its own key `s1/try-<n>/preflight`.
- **The 2b-1 checks by interval.** `charged(k)` and `charged_under(prefix)` become `interval(k)` and
  the keys under a prefix; `_try_debits` and `_check_worker_closed` compare each logged interval
  with the ledger's `(start, end)` exactly. The union makes an attempt and a worker interval that
  overlap cost once; `remaining_s` and the stop budget use it.
- **Replays.** A replayed settle with the same end is `False` and changes nothing; another end is a
  `LedgerError`, which the runners turn into `StopRun` (never a chunk failure). A key that a crash
  left open is settled only by reconcile (W2: at reconcile's time; W3 adds the receipt order).

Tests (offline, real builders, fake ledger clock):
- T3 and segment 2 runs end to end on v3: every key's interval equals the journaled start and end,
  `used_s` equals the union, and a v2 ledger file in `out` is refused before any effect;
- an attempt overlapping an open worker interval: the overlap counted once, and the attempt's
  deadline shortened by the worker's open time;
- a contained attempt: its interval stays open with its original start, reconcile settles it once,
  and a second reconcile is a no-op;
- a crash between a settle and its journal save: the replay settles nothing new;
- a settle with another end, a foreign owner, or a clock regression: `StopRun`, nothing journaled as
  a failure;
- production builders still refuse; a production `clock` argument is refused.

Questions for Dots:
1. Keys from the runner's journaled invocation count (above), or from the adapter's attempt name
   (only known once the attempt directory exists, after preflight)?
2. Should W2 already call `admit(key, owner)` at each launch, or leave every launch gate to W3?

## W2 proposal, revised (Dots, Dec 30 19:20 UTC)

This replaces the W2 proposal above where they differ. The v3 semantics are unchanged: no
backdating, no fresh caps after work starts, no migration. Production stays closed.

### 1. The ledger's real API
- `ledger.Ledger(out/ledger.json, plan["budget_s"], run={"nonce": run.nonce, "role": role})`, made
  after admission; `Run.close()` closes it, and every builder exception path closes both.
- Owner of every interval: `f"{role}:{run.nonce}"`.
- `begin(key, owner, cap_s)` is called before the work, with no `start`; the returned interval
  (`start`, `cap_s`, `deadline`) is copied into the runner's journal and is the try's only bound.
  `interval(key)` is read as a dictionary (owner, start, cap, deadline, end).
- **Worker tries: one interval for the whole try.** The parent begins the worker try's key before
  the worker record's intent and settles it once, at the try's close. The 2b-1 debit log stays as
  evidence and no longer charges: its parts must be contiguous from the interval's start, each
  `until` no later than the ledger's last accepted time, and the closing part's `until` equal to
  the interval's end. The open interval is the pending part. A logged part with no ledger interval
  behind it, or outside it, pauses (it cannot be reconstructed by a normal begin).

### 2. A reserved, monotone try sequence
- Each runner journal gets `tries: {next: n, open: {key, state, start, deadline}}`. One try is:
  1. `reserved`: `next` incremented and the key (`s1/try-<n>`, `s2/<i>/try-<n>`) journaled, before
     anything else;
  2. `begun`: `begin(key)` then the returned start and deadline journaled;
  3. preflight, then the adapter writes the key into the attempt's in-flight record (`owned`);
  4. `admit(key, owner)` immediately before each launch (section 4);
  5. settled at today's settlement points (W3 adds the receipt order).
  One interval covers preflight and launch, so there is one cap and no gap or overlap.
- **Recovery by state:**
  - reserved, and the ledger has no interval: no work ran; the reservation is voided and the next
    try takes `n + 1`;
  - reserved, and the ledger has the interval (a cut between begin and the journal copy): its
    stored start and deadline are copied in, then treated as begun;
  - begun, with no in-flight record naming the key: nothing was launched, so it is settled at the
    reconcile time;
  - owned: settled only after reconcile proves the launch gone; a settled interval's stored end is
    reused, never a newly observed time;
  - an in-flight record naming a key the journal does not hold: a pause, never a new try.
- The attempt deadline is the interval's `deadline`; `segment1.py`'s `remaining_s() - (clock() -
  t0)` and every other fresh cap after work starts are removed in favour of `left_for(key)`.

### 3. One controller clock, read-only projections for children
- The controller's clock is `ledger.now` (it accepts and persists time). Nothing else writes it.
- `ledger.projection()` (new, read-only) gives `{boot, wall0, boot0}`, the current anchor. The
  worker record carries it, and the child's gate computes `wall0 + (BOOTTIME - boot0)` after
  checking that the boot id is the same; another boot, a missing anchor or a backward BOOTTIME
  exits with `GATE_RC`. The record's deadline is in the ledger coordinate, never wall time.
- Reload and verifier children only receive durations (timeouts) computed by the controller.
- Ledger I/O happens inside the open interval, so its time is counted; measured cost is for live
  qualification.

### 4. `admit` at every launch now
- `admit(key, owner)` is called immediately before each Segment 1 and Segment 2 launch, each reload
  under the same open key, and each worker spawn; its remaining bound caps that launch's timeout.
- A v2 ledger, a foreign owner, a missing record, an expired or settled key, or any `LedgerError`
  is a `StopRun` before any workload effect: evidence is kept, and no scientific retry is used.

### Tests
- T3 and segment 2 end to end on v3 through the real `Ledger` methods (no permissive fake): each
  key's journaled start and deadline equal the ledger's, `used_s` is the union;
- a zero-launch preflight (refused before launch) settles once and costs its preflight only;
- cuts after reservation, after begin, after the journal copy and after the in-flight write, each
  recovered to the state above, with no double count and no second cap;
- a synthetic open worker interval overlapping an attempt: counted once, and the attempt's cap
  is what `begin` gave;
- a same-boot wall-clock jump forward and backward (the coordinate does not move), the child gate
  and the controller agreeing on the deadline, and a new boot without a trusted wall refused;
- `admit` refusing a settled, foreign or expired key before any process; a v2 ledger refused
  before any effect; the ledger lock released on builder exceptions and on teardown.

## W2a as built: segment 1 on ledger v3 (after Dots' 19:24 UTC acceptance of the revised W2 design)

W2 is built in two halves, each reviewed on its own: W2a, segment 1 (every role's segment-1
runner, the T3 builder and T1's chunk checks); W2b, segment 2, the worker and the in-process
analysis tries. Until W2b, `_segment2` still uses the amount ledger; production stays closed.

- **`driver/tries.py` (new).** `Tries(ledger, owner, prefix, state, save)`: `reserve` (the sequence
  advances and the key is journaled before anything else), `begin(cap)` (the ledger's begin, no
  `start`; its returned start and deadline journaled), `left`, `admit`, `settle`, and `recover(record
  key, record)` with the states of the revised design: reserved with no interval is voided;
  reserved with an interval is copied in; begun with no record is settled (never launched); a
  record naming the open try is `owned` (the caller settles it after reconcile's proof); a record
  naming a try the journal has already settled reuses its stored end; a record with no key, another
  key, an unknown key, another owner, a journaled start or deadline other than the ledger's, or a
  malformed sequence is a `StopRun`. Every `LedgerError` becomes a `StopRun`.
- **`ledger.projection()` and `ledger.project(anchor)` (new).** The controller's current anchor,
  read only, and a child's reading from it (`wall0 + BOOTTIME - boot0`); another boot, a bad
  anchor or a boot clock behind it is a `LedgerError`. The worker gate's use of it is W2b.
- **Segment 1.** `Segment1Runner` takes `tries` (and `bind_try`) in place of `charge`,
  `remaining_s`, `keyed_charge` and `defer_charge`. Each loop reserves and begins one try before
  its preflight; the attempt deadline is the interval's; `_attempt` uses `left()` and admits before
  `invoke`; the legacy `remaining_s() - (clock() - t0)` is gone. Every outcome but a containment
  pause settles the try once (a refusal before launch included); a containment pause leaves it
  open. `_reconcile` reconciles the actual in-flight record first, then `recover`s against it. The
  journal carries `tries`; the adapter writes `try` into each in-flight record and reconcile
  returns it.
- **The T3 builder.** `run_ledger` makes the v3 ledger after admission (run = {nonce, role}, the
  manifest's budget), closed with the run by `Run.close`; a production run refuses any clock but
  the host's, a fixture's clock drives both ledger clocks. The runner, adapter and verifier clock
  is `ledger.now`. Every launch and reload goes through `admitted`, which caps its timeout by
  `admit`.
- **T1's chunk checks** (`t1/real_dump.py`): the same runner wiring, one ledger per driver process
  (closed before its reopen), the interrupted leg dying before its settle; `reopened_once` now
  checks that the record and the journal name the same open try, the reopen adds no key, that try
  is settled once with its own start and an end inside the reopen, and a second reopen changes no
  interval.

Tests: `test_tries.py` (sequence, admit refusals, a synthetic overlap counted once, every recovery
state, the projection under a same-boot wall jump both ways, a child on another boot, a new boot
with no trusted wall); `test_run_wiring.T3Ledger` (each try one journaled interval named by its
attempt record, the manifest's run and budget, the ledger's lock released with the run, a
version-2 ledger refused before any effect, the lock released when the builder fails, a
production clock refused); every segment-1 test moved to real ledgers (`fixture_tries.make`), the
recovery tests rewritten as cuts after the in-flight record, after a settle and after a journaled
final; T1's interrupted, wrong-key, wrong-time and non-durable cases rewritten on v3.

Also: `test_run_wiring`'s `load_tests` listed only four classes, so the production-shaped T2b
tests you accepted at 19:14 UTC were not collected by discovery until now. They are now, and pass.

## W2a revise (Dots, Dec 30 20:10 UTC)

1. **A durable launch intent, and an audit of the ledger.** Tries gain a third state, `owned`
   (`own()`), journaled immediately before the adapter's first process effect (after `admit`).
   `audit()` runs before every `reserve` and `recover`: every ledger key under the prefix must be
   this owner's, a try of the sequence, numbered below the journal's counter, and settled unless it
   is the journal's open try; a begun or owned try must have its interval. So a removed or
   rolled-back journal (its counter behind the ledger), an orphan open interval, a foreign key or a
   key outside the sequence is a pause, and no old interval is reused. `recover` now pauses on an
   owned try with no record (unknown, never "never launched"); a record written before the owned
   marker is still owned. `_checked` validates each state's exact fields, the open key as the
   counter's last under the prefix, and an ordered finite start and deadline.
2. **Every clock read is the run's, and typed.** `run_clock(run, ledger)` checks the run's identity
   and reads `ledger.now`; any identity, ledger, clock or persistence refusal is a `LedgerStop` (a
   `StopRun`), and every ledger refusal in `Tries` is one too. The runner treats a `LedgerStop` like
   containment: nothing settled or closed, notes kept, never a chunk failure, and the verifier's
   `_check` passes it up without a retry. `launch_gate` replaces `admitted` + `guard(launch=True)`
   for T3: the run and its executables are hashed first, then `admit` gives the live bound in the
   ledger's coordinate (hashing time and any suspension counted), and an expired bound is a
   `StopRun` with no launch; no monotonic subtraction remains on this path.
3. **The proof before the settle, the settle before the close.** The runner calls `prove_gone`
   (the adapter's new read-only `proved_gone`: no hold, a readable record not unsettled, no owner
   left) before settling an attempt that has a record; without the proof the try stays open and
   the record stays, and the later reconcile settles it at its own proof time. Only then is the
   record closed. A settled try's replay on recovery adds nothing to `charged_s`.
- **Diagnostics.** Reconcile's `ran_s` and `down_s` now compare file times with the wall clock from
  the record's `started_wall`, as wall diagnostics only; `charge_s` is a diagnostic in the run's
  clock; neither is a budget endpoint.

Tests: the T3 builder after a cut before any record (settled as never launched, the next try
launches), after an owned marker with the record gone (a pause, the interval left open, no launch),
with the journal removed or rolled back over an open interval (a pause, no reuse, no launch), with
the ledger's clock or the run's identity refused during a launch (a pause, nothing settled, no
retry), and with hashing that uses up the try's bound (no launch); `test_tries.Ownership` (owned
with and without a record, the record before the marker, each audit refusal, each state's
fields); a verifier raising `LedgerStop` (no retry, nothing settled); and a normal-path proof
refusal whose try stays open until a later recovery proves the launch gone, then a replay that
adds nothing.

## W2a second revise (Dots, Dec 30 20:35 UTC)

1. **Ownership at the normal settlement and on load.** An owned try settles in the same turn
   only on its own record proved gone: `proved_gone(try_key)` now requires a readable record
   that is this run's (its nonce), names that try, is not unsettled and has no owner left; a
   missing record is no proof. With no record, the only positive proof that nothing launched is
   the adapter's typed refusal before it allocates (`OpenAttempt`); anything else pauses with the
   interval open. (A runner wired with no record-keeping adapter at all, as in the pure runner unit
   tests, has no records to check; every builder wires one.) `load_state` checks the journal's
   sequence under the runner's own prefix, and `audit` checks the open entry's number and the
   owner of its interval.
2. **Every Tries call under the run's identity.** `Tries(..., guard=run.check)` checks the run
   before every ledger call and every journal write; a refusal, and any failed journal write, is
   a `LedgerStop`, so the runner keeps containment and settles or closes nothing more.
- **T1 stays separate.** `t1/real_dump.chunk_checks` uses the v3 keys and the same runner wiring,
  but keeps its own wall clock for the runner, adapter and verifier and its own timed executor,
  not `run_clock` or `launch_gate`. It is not claimed to have one-clock or launch-gate parity;
  that is a small follow-up to wire and test before any live T1 chunk qualification.

Tests: a real T3 turn whose in-flight record is removed, or rewritten to name another try,
after the launch and before the settle (a pause, the interval open); a manifest replaced during
the proof (no debit, no close, the interval open); a journaled owned try of another prefix
refused on load; and `test_tries.Guarded` (a refused identity stops every call with no ledger
change; a failed journal write after a settle is a `LedgerStop`, and recovery reuses the stored end).

## W2b-1 as built: segment 2's chunks and in-process analysis on ledger v3 (after Dots' 20:58 UTC acceptance of W2a)

W2b is split in two: W2b-1 (this), segment 2's chunks and its in-process analysis tries, with the
`_segment2` builder on v3; W2b-2, the analysis worker (one interval per worker try, the 2b-1 debit
log as evidence inside it, and the worker gate's read-only clock). Until W2b-2 a v3 runner refuses
an analysis worker before anything else in `step` ("not on the run's version-3 ledger yet"), the
builders wire none, and the amount-ledger path stays only for runners built without `tries` (unit
fixtures and the worker's tests); W2b-2 removes it and `run.Ledger`. Production stays closed.

- **The builder.** `_segment2` makes `run_ledger` after admission and staging, uses `run_clock` as the
  one clock, `Tries(..., "s2", guard=run.check)` for chunks and `Named(..., "a2", guard=run.check)`
  for in-process analysis tries, and `launch_gate` for every launch and reload (replacing `rehash`
  and the monotonic deadline arithmetic). `tries` is journaled in `segment2.json`; a journal whose
  try sequence does not match the runner's ledger, or whose sequence is not under "s2", is refused.
- **A chunk.** Reserved and begun before its preflight (gate, resume checks, the open-record and
  worker-record checks); the deadline is the interval's; a preflight refusal settles the try (no
  launch); then `admit` caps the launch's interval and `own` journals the intent. `OpenAttempt`
  settles (the adapter's typed proof of no launch); containment leaves the try open (no
  `defer_charge` on v3); a `LedgerStop` settles and closes nothing; any other end goes through
  `_settle_chunk`: an owned try settles only when its record exists and `proved_gone(try)` holds,
  else it pauses with the interval open (a Failure keeps both messages), and the record is closed
  only after the settle. `_recover` reconciles the record first, then `tries.recover`, then settles
  an owned try proved gone.
- **In-process analysis tries.** A try is journaled with `ledger: "reserved"` and no `t0`, then
  `Named.begin` opens `a2/<key>` and its start is journaled as `t0` (`ledger: "begun"`), before any
  work; its end settles the interval once. On reload: a reserved try with no interval never began
  and is dropped (no miss); a started try's interval is settled (its stored end reused if settled),
  then adopted as before; a refused reload settles started tries the same way. `Named.audit` on load
  refuses any `a2/` interval the journal does not hold, or holds open when the journal does not.

Tests (`test_run_wiring.Segment2Ledger`, real builder and ledger): each chunk one journaled try named
by its attempt record; a version-2 ledger refused before any effect; an owned chunk whose record is
lost before its settle (a pause, the interval open); a preflight refusal settled with no launch; a
worker refused on v3; each in-process try one interval from its journaled start; a cut after and
before an analysis try's begin, each settled once (or dropped) on reload; an `a2/` interval the
journal does not hold refused on load.

## W2b-1 revise (after Dots' 21:43 UTC review)

1. **The in-process try's own bound.** Before anything is journaled, `Named.left()` (the run's
   budget now) must be positive, or the step pauses with `segment2.AnalysisBudget` (a typed
   StopRun): no try, no processor call, no miss. The try's start *and fixed deadline* are journaled
   from the ledger's interval; one that began with no time is settled and journaled `paused`. The
   processor's `run` takes a `fence` (checked before any work, before the commits, after each commit
   and before the result is returned) and the runner checks it again before accepting the pair; a
   reconciled try's uncommitted pair is published only under the same fence. A fence refusal sets
   the try's committed records aside, settles its interval, and journals `paused` with its evidence
   (deadline and the time seen): never a miss, never a pair, never a release; the next try is still
   "first". The processor is synchronous and cannot be preempted: this detects an overrun at its
   effect points, with each commit begun inside the deadline; a hard timeout is the worker's (W2b-2).
   No production claim.
2. **Both-way audit.** `_audit_named_checks` runs on `start` (a missing journal), on `load` and on
   the refused-reload route before any debit, with `tries.audit()` on start and load: keys canonical
   for their save and unique; a reserved try started with no start or outcome, its interval absent
   (never begun) or present (a cut before its start was journaled); a begun try with its interval,
   this owner's, at its journaled start and deadline, settled unless the try is still started; then
   `Named.audit` (no interval the journal does not explain). A new try never begins over an interval
   already in the ledger for its key, and its reservation, start and outcome writes are LedgerStop
   on failure, as for the chunk tries.
3. **Recovery order.** `_recover` authenticates the actual record against the journal's open try and
   the ledger (`tries.recover`) before anything is recorded from it. `launch_gate` marks a refusal at
   the launch boundary (the run's hashes, or `admit`) as not launched; the adapter writes that onto
   its in-flight record (a failed write is the containment pause), and `reconcile` reports it only
   with the record's own evidence that nothing started (no pid, no reload pids). Such a record counts
   no scientific failure on reopen; a genuinely interrupted launch still counts once under its
   attempt. `_settle_chunk` pauses (or keeps the Failure, with both messages) when the record does
   not close, so no completed step leaves its record open.

Tests (`Segment2Ledger`, real builder and ledger): an exhausted real budget (no try, no processor
call); an analysis clock past the deadline (paused, nothing accepted or stored, then a fresh "first"
try); a cut before publication with the restart past the deadline (paused, not published); a
deleted or rolled-back journal over this run's ledger; duplicate, renamed, foreign-save and
phase-less keys, changed start and deadline, and a dropped try; a new try over an interval already
there; a failed reservation write (LedgerStop); a refused reload over an inconsistent try (no debit);
a clock refusal and hashing that uses up the try at the launch boundary (no failure on reopen, one
launch); a record naming another try (no failure, no launch); a record that does not close.

## W2b-1 second revise (after Dots' 22:11 UTC review)

1. **An in-process try's outcome is decided before its interval is settled.** On the normal path a
   pass or a failure is journaled as the try's `pending` decision (a pass with its pair and the
   in-bound time its acceptance was seen, from the fence) before the settle, so a cut between the
   settle and the outcome is finished as decided, with no new work; a budget pause journals its
   `pending` disposition first, then sets the records aside and settles, so a cut there keeps the
   pause. Recovery of a started try (`_recover_named`): decided → finished as decided (a pass only
   if its committed pair is still exactly the accepted one, read without publishing); undecided,
   interval still open and inside its fixed deadline → the try goes on under its own interval
   (publication allowed, under the fence), is decided, then settled, so the publication's time is
   inside the interval; undecided and settled, or past the deadline → no proof of an in-bound
   acceptance, so nothing is published or accepted under it: a budget pause, its records retained
   as evidence, and a fresh try (still "first"). The audit admits `pending` only on a started,
   begun try, and a pending pass only with its pair and an acceptance time before the deadline.
2. **A typed refusal after a launch.** A LedgerStop at the end of a chunk's turn (from verification,
   the clock, the run's identity, or the try's settle), or an unproved end that pauses, is written
   onto the attempt's own in-flight record (`controller_pause`), which stays, with the try's
   interval, until reconcile proves the launch gone. A reopen counts no scientific miss for such a
   record; the try is settled once after the proof; a record with no such mark (a cut) still counts
   once under its attempt. Where the mark cannot be written, the pause stands and says so, and a
   reopen then sees what a cut leaves (the limit of a record that cannot be written).
3. **T2b's ledger first.** `_segment2` validates the destination's v3 ledger right after admission,
   before T2b's save is staged and before the segment's binding is published.

Tests: recovery inside the bound with a publication that takes time (settled after it, save 0 not
made again); a pair committed before a cut past the deadline (paused, retained as evidence, a fresh
"first" try); a settled interval with unpublished candidates (nothing published under it); a cut
after the settle (the decided pass finished, nothing made again); a cut while an overrun pair is
set aside (the pause kept); a clock refusal in verification and an identity refusal after a launch,
authority restored, reopened (no failure, one settled interval each, a second launch); T2b over a
version-2 or unreadable destination ledger (nothing staged, the binding untouched).

## W2b-1 third revise (after Dots' 22:40 UTC review)

1. **A pause mark belongs to its own attempt.** The adapter remembers the attempt it opened;
   `note_pause(why, try_key)` writes only onto a readable record that is this run's, names that try
   and that attempt, and refuses anything else, leaving the record as it is (the pause then says so,
   and the reopen refuses the record naming another try before recording anything). The mark is
   `{why, run, try, attempt}`, and `reconcile` reports a pause only when it names the record's own
   run, try and attempt, or when the record carries the adapter's own containment mark (an unproved
   cleanup, whose outcome is unknown). The containment branch and a refused close now mark the
   record too. An unmarked interrupted launch still counts once; journaled failures stay failures.
2. **A decision is checked against the actual interval.** Every pending decision is checked field by
   field on load: only on a started, begun try; its time finite (not a boolean), at or after the
   interval's start and not after a recorded end; a pass with its pair, no reason and a time before
   the deadline; other outcomes with no pair (and a reason, but for an interruption); a pause with
   its reason and evidence. Anything else is a typed refusal before any recovery or new work.
3. **Source and predecessor changes are decided before the settle**, as every outcome now is, and
   finished as decided: a source change stays terminal, a predecessor change still replays.

Tests: a record retagged to another try (left unmarked, reopen refuses it, no failure); a
containment pause after a launch whose owners are later gone (no failure, a second launch); a
refused close of a paused, unpromoted attempt (no failure across two reopens); eight malformed or
out-of-interval decisions (each refused, no new work; the decision as written finishes as a pass);
a source change cut after its settle with the bytes restored (still terminal); a predecessor change
cut after its settle with the record restored (save 0 still replayed).

## W2b-1 fourth revise (after Dots' 23:05 UTC review)

1. **A replay owed is journaled.** A decided predecessor change sets the save's check `replay` in
   the same write as its outcome (normal path and recovery); `_drop_from` clears it in the same
   write as the prefix drop. `_process_through` finishes any owed replay first (after the prefix
   check), so a cut between the outcome and the drop still replays, even with the predecessor's
   bytes restored.
2. **Every typed pause after a launch is marked before its settle.** `_settle_chunk` marks the
   attempt's record for any StopRun ending an owned try before settling it (the ordinary
   post-launch deadline pause included), as for a LedgerStop, an unproved end, containment and a
   refused close. `_note_pause` also writes the disposition into the journal's interrupted list
   under that attempt and try, so a failed record write keeps independent evidence; a record that
   is not this adapter's attempt of the try (or cannot be read) is refused and left as it is. A
   present pause mark that does not name its record's run, try and attempt is now a refusal (the
   outcome unknown), never ignored. Where neither the record nor the journal can be written, the
   pause says so, and a reopen sees only what a cut leaves: no knowledge is claimed then. An
   unmarked interrupted launch still counts once; journaled failures stay failures.

Tests: a cut before the prefix drop on the normal and the recovery path (save 0 replayed); the
ordinary post-launch deadline pause cut at its close (no miss); a newly refused close of that
paused, unpromoted attempt (no miss); a record mark that cannot be written, kept by the journal (no
miss); a present mismatched mark (refused, no failure, no launch); an unmarked interrupted launch
(one failure across reopens).

## W2b-1 accepted (Dots, 23:28 UTC), with the pre-live hardening done

Dots accepted W2b-1 in its offline scope. The two small items asked before any live use are done:
a present pause mark is judged by key presence (a JSON null mark is malformed, a refusal), and the
journal's disposition counts only as a nonempty reason under exactly that attempt and try (tests:
a null mark refused with no failure; a journal reason under another try, or an empty one, counts as
nothing, so the unmarked cut counts once). The limit stays explicit: an unmarked cut is an
operational interruption under the retry rule, not proof that the simulation itself failed; a
controller that reports it could persist neither pause record leaves an unknown disposition that
must be reconciled before any live resume is authorized.

## W2b-2 plan: the analysis worker on ledger v3 (after Dots' 23:28 UTC acceptance of W2b-1)

This applies the accepted W2 design (19:24 UTC) to the worker. Nothing here changes the core
ledger, W2a or W2b-1. Production stays closed.

1. **One interval per worker try, begun before the record's intent.** A worker try is journaled
   reserved (as an in-process try is), then `Named.begin("a2/<key>")`, its start and fixed
   deadline journaled, and only then the worker record's intent. Before anything is journaled the
   run's budget must leave more than the worker's reserve (`can_start(named.left())`), else a
   typed budget pause; after the begin, an interval whose own allowance does not exceed the
   reserve is settled and journaled paused (no record, no miss). The audit's both-way rules cover
   worker tries too (the reserved/begun phases, start, deadline, owner, settled end for an outcome).
2. **The record's deadline is the interval's.** `WorkerOwner.begin(..., deadline=iv["deadline"])`
   replaces `deadline_s(started, budget_left)`; the owner's and `WorkerAnalysis`'s clock is the
   runner's one clock (`run_clock`, the ledger's `now`). The record carries the ledger's anchor
   (`ledger.projection()`: boot, wall0, boot0) in a new required field, checked for shape. `admit`
   gates each worker spawn under the open key; its bound caps the spawn.
3. **The child's gate reads the projection, never wall time.** `worker.gate` computes its now as
   `ledger.project(rec["anchor"])`; another boot, a malformed anchor or a boot clock behind the
   anchor exits with GATE_RC, and the startup window and the deadline are compared in that same
   coordinate.
4. **The debit log is evidence, not a charge.** Its parts stay as written (contiguous from the
   try's start), and nothing is charged from them. Checks: every part inside the interval (from its
   start, each `until` at most the ledger's last accepted time); a log closed only with the interval
   settled at exactly the closing part's `until`; an open log only with an open interval. The close
   writes the closing part with its marker first, then settles the interval at that `until`; a cut
   between them settles at the logged `until` on reload (a stored endpoint, not a new reading). A
   logged part with no interval, a settled interval with an open log, or a mismatch pauses.
5. **The legacy amount path goes after the worker tests are ported:** `Segment2Runner` without
   tries and named, `run.Ledger` and the amount-ledger tests, in a second commit (W2b-2b), so each
   step can be reviewed on its own.
6. **Tests.** The worker tests (61, with real child processes) move to a real v3 ledger on the
   real boot (real boot id and BOOTTIME, wall time), with a test-controlled forward offset on the
   parent's boot clock where they now advance a fake clock, so the child's projection is the real
   one. New cases: the interval begun before the intent; the record's deadline and anchor equal the
   interval's and the ledger's; the gate refusing another boot, a malformed anchor and a boot clock
   behind the anchor; a parent wall-clock jump that does not move the child's deadline; the close
   endpoint equal to the settle; each cut in the try's finish recovered with one interval; a budget
   too small for the reserve (no record, no miss); each log/interval mismatch pausing.

Questions: (a) is a required anchor field in the worker record (refusing a record without one)
right, given no live worker record exists anywhere yet? (b) is the 2b-1 debit log still wanted as
evidence at all, or should the worker try carry only its interval and the record's own times?

## W2b-2 as built: the analysis worker on ledger v3 (after Dots' 23:36 UTC acceptance of the plan)

Sequential only: the parent still waits for its worker, as in 2b-1, until independent
worker/Enzo control and real timeout tests pass. Nothing changes in the core ledger, W2a or
W2b-1's accepted paths. Production stays closed; the builders still wire no worker.

- **The try's interval first.** A worker try is journaled reserved with its interval's owner and the
  ledger's clock anchor (`ledger_interval: {owner, anchor}`), then `Named.begin` with the bare
  process key (Named adds "a2/"), its start and fixed deadline journaled (`ledger_interval.deadline`
  too), and only then the worker record's intent. Before the reservation the run's budget must
  leave more than the worker's reserve; after the begin, the interval's own allowance must, or the
  try is settled and journaled paused (no record, no miss; the next try is still "first").
- **The record and the spec carry the interval exactly.** `WorkerOwner.begin(..., deadline=,
  anchor=)` takes the interval's deadline and the journaled anchor; the record's anchor is a new
  required field (a missing or malformed one is not a record). `ledger_interval` is in the spec's
  body and in the record's binding, so the spec digest, verdict, receipt and seal chain all name it;
  `binding_problems` requires the binding, the record's deadline and anchor, and the journal's to be
  the same, on clear, reload, recovery and proof. The worker program refuses a spec whose interval
  is not its record's. The margin and the work end come from the interval's own allowance.
- **The child reads the projection.** `worker.gate` and the exec shim (standard library only)
  compute their now from the record's anchor (`ledger.project`, re-implemented in `contain.py`):
  another boot, a malformed anchor, a boot clock behind it, or an anchor that changes under them
  exits; the startup window and the deadline are compared in that coordinate.
- **Refusals before any process are typed.** The reserve gone before the spawn, the spawn's own
  refusal (deadline, reaper, environment) and the ledger's `admit` at the spawn boundary write a
  "refused" verdict and are `NotLaunched` (a pause, never a miss); a LedgerStop from `admit` passes
  on as itself, and a reopen finishes the try as "not launched" with its interval closed and
  settled. "Not launched" and "paused" tries do not make the next try a "retry".
- **The closing transaction**, in this order: the decision journaled while the interval is open;
  records set aside on a miss; an evidence part to now; `release` (owners proved gone, settled,
  archived, closed); an accepted clock reading as the closing part with its marker; the interval
  settled exactly there; then the journaled outcome (with any replay owed, as in W2b-1). On reload:
  a closed log over an open interval is settled at the logged endpoint only with the try's decision
  and only if the ledger had already accepted that time; an open log over a settled interval, a
  settled interval with no decision, another endpoint, a part past the ledger's last accepted time,
  a part with no interval or a start that is not the interval's pauses. The debit log charges
  nothing; the outcome's own save comes after the settle, by the order above, and is not counted.
- **Limits stated.** A refused reload leaves a worker try's interval open (its record may need
  reconcile first), so its time keeps counting against the budget. A log part lost before the close
  cannot be told from a cut before it was written; the interval is the account, and the log is
  evidence of the endpoint only. The legacy amount path stays for the runners built without tries
  until W2b-2b, after this is accepted.

Tests: the 55 worker test cases run unchanged against the legacy runner and again on a real v3
ledger on the real boot (`V3` mixin: real boot id, CLOCK_BOOTTIME and wall time, the runner, adapter,
owner and parent on the ledger's clock; where a test advances time, only the parent's boot clock
moves, a parent-only artificial advance), with v3 versions of the 11 cases that counted the amount
ledger's charges. New (`WorkerOnLedger`, `Gate`): the interval begun before the intent and bound
into the record, spec and verdict; a child computing the parent's coordinate with no advance; a
parent wall-clock jump that moves no deadline; cuts after the reservation, the begin, the intent
and the bind; a ledger refusal at the spawn and a spawn's own refusal (no miss, no retry used); an
altered anchor in the record or the journal (refused, nothing settled); a worker and a chunk
overlapping, counted once; the gate refusing another boot and a boot clock behind the anchor; a
record without a whole anchor; the shim's projection. The real timeout is the existing slow-worker
case, on a 40 s interval.

## W2b-2 revise (after Dots' 00:28 UTC review)

1. **A reserve pause after the begin goes through the worker's own close.** A worker try whose
   interval leaves no room for the reserve is decided `paused` in the worker's decision shape, with
   no record, then its log is closed and its interval settled at that endpoint and the outcome
   journaled, as every worker try ends; the audit admits a worker decision of "paused". A cut in
   the pause and a new runner after it both finish it with no worker effect, no miss and no retry.
2. **Admission at the real spawn boundary, typed both sides of it.** `WorkerOwner.spawn(boundary=)`
   runs the caller's last check (the work end and the ledger's `admit`) after all preparation,
   immediately before the spawning record and Popen; every refusal before that record is a
   `SpawnRefused` (no process asked for), and only that is a "refused" verdict (NotLaunched, or the
   ledger's own LedgerStop passed on). Anything after the spawning record is a StopRun with the
   record kept for ownership and a "paused" verdict, never a no-launch claim; recovery finishes it,
   once reconcile has proved the worker gone, as "paused" (outcome unknown, no miss).
3. **A lost record is never a gone worker.** Where a worker was begun (any record, spec, verdict or
   receipt), recovery with no whole record is a pause, not a miss; `_finish_worker_try` closes and
   settles only with an authenticated terminal record (open and reconciled, or archived settled),
   and the closed-log/open-interval transient also requires the archived settled record and no open
   one. Missing or corrupt proof keeps the interval open and the evidence in place.
4. **Audits before recovery effects.** On load, the try sequence, the journal's analysis tries
   (worker tries included) and the whole debit log are audited before `_load_guard` reconciles or
   closes anything: every log try and close marker a journaled worker try's with its interval, and
   each try's parts against that interval. Before a new spawn, the try's journaled anchor must be the
   ledger's now (same boot); otherwise the try is paused and no worker started.

Tests: a reserve pause, cut in it and completed, each reopened by a new runner; a slow preparation
refused at the boundary with no Popen; a clock refusal after the Popen (a "paused" verdict, the
record kept, then finished as paused once its child is gone); a lost record after the spawn, after a
decision and unreadable (nothing settled, archived or launched); an orphan log key, an orphan close
and a changed interval with the record open (refused before any archive); an anchor that is no
longer the ledger's (no worker started).

## W2b-2 revise 2 (after Dots' Jan 2 09:28 UTC review)

1. **The close validated against the ownership as found, read-only, before any recovery effect.**
   `load` now runs `_audit_worker_closes(state)` after the journal and debit-log audits and before
   `_load_guard` (so before any reconcile, archive, publication or settle). For every journaled
   worker try with an interval: a settled interval needs the log's parts, closed by its marker,
   ending exactly at that endpoint, and this is checked even when the whole log or that try's key is
   absent; a closed log over an open interval is accepted only as the one transient, by
   `_closed_open_problems`: the decision journaled before it (the try still started, with its
   pending decision) and, where anything of a worker was begun, its archived record settled, whole
   and bound to the journaled try (`AnalysisWorker.archived_of`, the archive alone) with no open
   record. A no-worker pause (nothing begun) needs no archive. The same read-only check runs in
   `_finish_worker_try` before the release, so a live process never archives over a premature close.
2. **The final admission after the durable write.** `WorkerOwner.spawn` calls `boundary()` a second
   time after the spawning record is written and synced and its hook has run, immediately before
   Popen, and checks the absolute deadline there too. A refusal then keeps the spawning record, is a
   StopRun (a "paused" verdict, no miss), and is resolved by reconciliation on recovery.

Tests: the premature close (decision pending, first part logged, record open, the close marker set
to that part) refused at load with no reconcile, record change, archive, settle or launch; a settled
earlier worker interval whose key, or whole log, is missing while a second worker is open, refused
the same way; the genuine post-archive close cut still settling at its logged endpoint; and the
clock moved at `spawning-written` past the work cutoff inside the deadline, and separately past the
absolute deadline: no Popen, a "paused" verdict, the spawning record kept, no miss, and a fresh
runner finishing the try as paused and running the next. Each new test was checked to fail with its
fix removed.

## W2b-2 revise 3 (after Dots' Jan 2 09:58 UTC review)

1. **The admission's own time checked against the work cutoff.** The spawn boundary in
   `WorkerAnalysis.run` reads the clock again after `admit()` (which writes the ledger) and refuses
   unless that reading is still before the work cutoff, not only the absolute deadline. After the
   spawning record this refusal is a StopRun: the record kept, a "paused" verdict, no miss.
2. **The closing part marked explicitly.** On the version-3 ledger the part written with the close
   marker carries `"final": true`, and no other part may. `_try_debits` refuses a close whose marker
   does not name a final last part, a close on the first part (a normal finish always writes a
   pre-release part and then the closing one), and a final part with no close marker. So a marker
   moved onto any pre-release part, the first or one added by a replay after repeated cuts, stops
   the load before any settle. Legacy logs keep their shape (no `final` field allowed there).

Tests: the second admission for the key, after the real admission, moves the clock into the reserve:
no Popen, the spawning record kept, a "paused" verdict, no miss, and a fresh runner finishing it as
paused; a cut at `released` with the marker set on the first part, and after two replays on the last
pre-release part: refused with nothing settled and the archive unchanged; the untouched cut at
`released` with a 30 s cleanup: settled once at a final part that covers the cleanup. Each new test
fails with its fix removed.
