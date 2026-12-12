# Retired milestone M19 - Bridge physics for a cloud with an optional host halo

**Milestone.** M19
**Outcome.** completed
**Retired.** 2026-12-02
**Source status.** tabilet/memory-bank/status-M19.md
**Source specification.** tabilet/memory-bank/milestone.md#m19---bridge-physics-for-a-cloud-with-an-optional-host-halo
**Evidence.** c0575e35aebd247dac9cd8ee3cf60bdb11731840
**Worktree.** clean
**Review.** passed
**Review iterations.** 1
**Verification.** Full regression (tech-stack loop with experiments/m19, cloud machine, Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1): PASS, 21 directories, 424 tests, 2026-12-02 10:21–10:34 UTC, on `74c8f45` plus text-only edits (report, README, lessons, stages, tech-stack, register), which make up the evidence commit with no code change, so the class O result is reused. `python -m experiments.m19.checks score` (class R scoring, all eleven records valid) rerun 2026-12-02: output byte-identical to `experiments/m19/score.json`. Manifests SHA256SUMS-yixin (32), SHA256SUMS-yixin-dt (5) and SHA256SUMS-cloud (25) pass `sha256sum -c`.
**Consolidated into.** [M19 report](../../../docs/m19-bridge-physics.md), [M19 README](../../../experiments/m19/README.md), [stages](../../stages.md), [lessons](../../memory-bank/lessons.md), [open review findings FND-04 to FND-07](../../memory-bank/milestone.md#open-review-findings)

## Milestone specification

``````markdown
## M19 - Bridge physics for a cloud with an optional host halo

**Stage:** STG-07 · **Status:** [In progress](status-M19.md), approved by Peter 2026-11-27, started 2026-11-29 after M18 · **Depends on:** M17 closed (imported, not reopened); M18 closed (order).

**Question:** With M17's model limits removed, does a metal-free cloud reach a hydrostatic seed that is not model-limited, with and without a host halo?

**Plan and deliverable.**
- **Helium ionization:** Saha equilibrium for He I and He II, with its energy counted once in the internal-energy equation.
- **Starting profiles:** static uniform, static Bonnor–Ebert-like, and M17's homologous infall, each set by cloud mass, radius, temperature, composition, infall speed and spin rather than by M13's envelope.
- **Host option:** none; a static NFW or cored halo of stated mass and concentration whose gravity acts on the gas; or the same halo with its gravity switched off (control).
- **Code:** M17's modules are imported, never edited. Where a frozen function must differ, M19 writes its own and states the difference in its README.

**Acceptance.**
- Freeze the plan (physics, tests, tolerances, pilot cloud, resolutions, model-limited threshold, deadlines, run budget) before any solver run.
- New known-answer tests with frozen tolerances: helium ionization limits; gas in hydrostatic equilibrium inside a halo potential; host off reproduces M17 within a frozen tolerance; M17's own tests rerun unchanged.
- Pilot runs at one frozen cloud for each host setting and three resolutions. Report the seed, its convergence, and its model-limited mass fraction against the frozen threshold. A seed above the threshold is labelled model-limited, not tuned.

**Limits.** Spherical and 1D; the halo is a fixed potential; no feedback. The pilot shows the code is fit for M20's sweep; it is not itself the study's result.

**Verification.** `python -m unittest discover -s experiments/m19`; M17's suite; pilot scoring by the frozen rule. Runs over 20 minutes go on yixin within its limits.
``````

## Status record

``````markdown
# Status M19 - Bridge physics for a cloud with an optional host halo

State of each M19 milestone item. Update as items complete. See
[`milestone.md`](milestone.md) for milestone definitions and for the status ID
pattern that names this file.

Status markers:

| Symbol | Suggested Status | Interpretation |
|---|---|---|
| `[ ]` | Pending | Item is actionable when its dependencies pass. |
| `[+]` | Completed | Item finished or done. |
| `[~]` | In Progress | Item is the one general row currently being worked. |
| `[!]` | Blocked | A current unresolved blocker still prevents progress. |
| `[X]` | Cancelled | The approved item was withdrawn; any later replacement needs fresh planning. Cancellation does not prove delivery. |
| `[-]` | Closed Historical | A consumed failed attempt or superseded row retained for audit; it is never retried and does not block its accepted successor. |

Write markers with backticks, exactly as in the table above: `` `[ ]` ``, not
`[ ]`. If you use the API runner, use a current version: it rejects malformed
task markers with exit `11`, including `| Item | [ ] | Notes |`. Older runners
could silently ignore them. Check the separately installed runner as well as
the row syntax when that runner is part of your workflow.

Across the active ledger, zero or one general row may be `[~]`. Resume it before
selecting another row. An operational launcher additionally requires its exact
authorized operation row to be `[~]` before invocation; the marker records the
selected operation but does not grant missing external-mutation authority.

Read this milestone's optional `AUTHORIZATION_REQUIREMENTS` in
[`milestone.md`](milestone.md#authorization-requirements); do not duplicate its
declaration here. Check protected actions against the current human-approved
request and effective grants before acting. Notes may record a grant ID,
performed-action evidence, or a missing-authority blocker; they never prove
approval. Required unperformed actions prevent closure. No new task marker is
introduced, and absent authorization metadata grants no additional authority.

Repairs under human-approved `CORRECTIVE_PLANNING: auto` suspend and resume an
in-progress row as [standing corrective planning](milestone.md#standing-corrective-planning)
describes. Preserve review counts and frozen history.

Each table row is a commit unit: after changing its state, verify the change,
update the memory bank/docs, and make a scoped `git commit` before starting the
next row, except the scoped repair suspension bookkeeping above. A `[-]` row's
notes must record the consumed attempt or supersession
and identify its accepted successor. If two rows are inseparable, redefine them
as one row before starting rather than closing several rows in one commit.
During a goal run, the resolved `COMMIT_POLICY` governs instead; `none` means
no commits even when a requirement or grant mentions `git.commit`.

For substantial discoveries, use [milestone families](milestone.md#milestone-families).
Link required amendments and deferred options here; keep their work in their own files.

Keep this file a current-state record, not a log. Replace a superseded checkpoint
instead of appending dated narrative, and link per-attempt detail in evidence
files. A row whose acceptance depends on a class R check, or on an explicit
grant budget, records its attempt count here under the
[verification-attempt gate](milestone.md#verification-attempt-gate). A class O
gate under the [test policy](test-policy.md) records the command, the source
revision or saved diff hash (and artifact identity when one is qualified), PASS
or FAIL, the elapsed wall-clock time and one log link; a reused result says its
inputs are unchanged and keeps its original time. A row's
focused verification is recorded the same way, and says so when its result came
from the toolchain's cache. A row that fixes a carried review finding says "fixes FND-nn" in its
notes (see [Open review findings](milestone.md#open-review-findings)).

For interactive Goal/Next, persist [required gate recovery](milestone.md#required-gate-recovery)
state beside review counters, before dispatch, using this checkpoint shape
(replace placeholders; keep one entry per gate/key/waiter, not a dated log):

```text
Review iterations: <consumed>/<effective limit>; approval: <source>
REVIEW_MAX_GATE_ITERATIONS: <effective positive integer; default 3>; approval: <source>
Gate: <milestone + command + cwd + variant + required scope>
Gate keys: <package-qualified test or stable failure ID>: charged <n>, remaining <n>
Gate runs: <per run: failing keys and their signatures>
Gate chain: <distinct signatures since last clean pass>; ceiling: <effective limit; default 3>
Gate chain approval: <source for any explicit extension; preserve seen keys>
Gate assessment: <read-only reviewer findings and proposed correction; none charged>
Gate recovery proposal: <diagnosis/evidence, exact edits, usage, proposed limits/remaining attempts, risks/permissions>
Gate recovery approval: <pending question or actual human approval source and old/new limits>
Gate attempt: <ID>; state: <started|PASS|FAIL|interrupted>; known key: <key or unknown>
Gate inputs/evidence: <full HEAD + saved diff/hash, result log, elapsed time>
Diagnostics: <finding/key>: <0..2 since the last charged attempt>; none charge an attempt
Waiter: <stable file/symbol identity>; original T: <value>; current: <value>
Waiter doublings: <0..3>; ceiling: <8T or stricter approved value>
Waiter prior evidence: <recovered active/retired status links and stable identity/aliases>
Waiter maintained reference: <entry in tech-stack.md Test waiter ceiling references>
Waiter evidence: <measured completion, independent assessment, approval source>
Waiter exact edits: <old -> new per charged attempt; whole-review brief link>
Updated expectations: <test/fixture; cited spec or repair line; whole-review brief link>
Runner timeout: <old -> new, once per gate; progress evidence; hard limit>
```

A clean complete gate pass resets gate keys and chain state, never waiter
ceilings or original values. Preserve evidence and interrupted reservations;
compaction, resume and repairs never reset counters. Every resume summary shows
this state beside review counters. Exhaustion leaves affected work `[!]` pending
a concrete recovery proposal and renewed human approval; retain the active,
incomplete goal and resume its checkpoint after approval, preserving usage.
Routine focused checks and Python API paths
do not acquire these interactive counters.

After the milestone's review, consolidation, and downstream reconciliation
pass, follow [the retirement procedure](milestone.md#long-term-memory-and-retirement).
Preserve this complete document and the full milestone specification in its
retired record; earlier rows, notes, and original path context must survive.
Retirement follows the governing commit policy and never changes the task
markers or permits reuse of this milestone ID.

**Disposition:** Planned 2026-11-27 on Peter's approval, as part of STG-07. Started 2026-11-29 on Peter's "Close M18, start M19", after M18 closed.

| Item | State | Evidence |
|---|---|---|
| Freeze the plan: physics, known-answer tests and tolerances, pilot cloud, resolutions, model-limited threshold, deadlines, run budget | `[+]` | [plan.json](../../experiments/m19/plan.json) (sha256 e5ea2c7434b03a62763f209020a7e23525d6d8c82235eddebfb0a894ba6af869), frozen 2026-11-29 before any M19 code, test or run; its numbers are the executor's choices within the specification, not yet reviewed by Peter. The pilot host is yixin per the specification unless Peter approves this cloud machine. Verification: `json.load` of the plan; no tests exist yet. |
| Helium ionization EOS with tests (limits, energy counted once); M17 modules imported unchanged | `[+]` | `eos.py` (scalar reference), `vec.py` (vectorized), `opacity.py` (helium terms, Planck and Rosseland tables); differences from M17 listed in the [README](../../experiments/m19/README.md#reuse-of-m17). `python -m unittest discover -s experiments/m19`: PASS, 28 tests, 74 s, 2026-11-29 05:05–05:07 UTC, on this cloud machine. Finding: the He I bound-free estimate carries 12–21% of the Rosseland mean at 5e4–1e5 K, so rule (d) may flag a hot seed on that term alone; a cited fit would need an amendment. |
| Halo potential (none, acting, no-gravity control) and starting-profile family, with tests; host off reproduces M17 | `[+]` | `halo.py` (NFW and Burkert, psi = Phi − Phi(0) by series near the centre), `collapse.py` (subclass of M17's Collapse; with helium off every physics method is M17's own; host none, acting or control; starting profiles; pilot cloud hash-checked); differences in the [README](../../experiments/m19/README.md#reuse-of-m17). This commit is the plan's code freeze. `python -m unittest discover -s experiments/m19`: PASS, 47 tests, 324 s; `python -m unittest discover -s experiments/m17`: PASS, 90 tests, 364 s; both 2026-11-29 05:24–05:30 UTC on this cloud machine. Control equals none bit for bit; helium off and helium on (cold) both equal M17 exactly on the pilot cloud. Finding: M17's central dual-mass share leaves edge 1 10% out of balance in an NFW cusp; the hydrostatic test sets the central shell's mass for discrete balance (stated in the README). |
| Pilot runs, each host setting at three resolutions (class R, yixin); score by the frozen rule | `[+]` | Host: this cloud machine for the three N = 2048 runs by plan [amendment 1](../../experiments/m19/README.md#amendments); yixin, via Peter's local Claude Code, for the six N = 512 and 1024 runs by amendment 3, with its pre-launch check narrowed by amendment 4; yixin too for amendment 5's time-step run none_512_dt (all Peter, 2026-11-29); this cloud machine for amendment 6's fallback run none_1024_dt (Peter, 2026-11-30). He I bound-free from Verner et al. 1996 by [amendment 2](../../experiments/m19/README.md#amendments) (Peter, 2026-11-29), set before any pilot run; its implementing commit is the code freeze. Plan sha256 after amendment 4 ff73400709643fbae9470acc298a14cef0664b7f0226a86e051cc2e24b4eb44a; after amendment 5 4780d6763e84ff31117454a4215f6302f2132ef88fc902aa7d00ff66ec4e5328; after amendment 6 3135206d88110664d56b9ded865685e0cea5ab5e6e499bb02369e0824aea645d. Amendment 5 (Dots review R1, R2, R3, R6; set before any pilot ended or was scored) adds the 0.01 time-step run [replay.py](../../experiments/m19/replay.py), the pre-resume and pre-scoring checks [checks.py](../../experiments/m19/checks.py) and the time-step condition, all outside the frozen code hashes; `test_checks.py` 16 and `test_replay.py` 3 tests PASS; `python -m unittest discover -s experiments/m19` PASS, 74 tests, 373 s, 2026-11-29 18:54–19:00 UTC on this cloud machine. Amendment 6 (2026-11-30, Peter; set before none_1024_dt started and before any seed was read, none_1024's seed then on yixin unread) adds the N = 1024 time-step fallback run none_1024_dt by [fallback.py](../../experiments/m19/fallback.py), deciding only when the N = 512 check is not evaluable; `test_checks.py` 21, `test_replay.py` 3 and `test_fallback.py` 4 tests PASS, 28 tests, 23 s; `python -m unittest discover -s experiments/m19` PASS, 83 tests, 420 s, 2026-11-30 12:44–12:51 UTC on this cloud machine. No pilot is resumed unless `checks.py resume` passes; nothing is scored unless `checks.py score` validates every record. Verification at that commit: `python -m unittest discover -s experiments/m19` PASS, 47 tests, 366 s; `python -m unittest discover -s experiments/m17` PASS, 90 tests, 412 s; both 2026-11-29 13:22–13:29 UTC on this cloud machine. Driver [run.py](../../experiments/m19/run.py); `test_run.py` PASS, 8 tests, 22 s, 2026-11-29 13:26 UTC. Attempts: none_2048, acting_2048, control_2048 attempt 1 each, launched 2026-11-29 13:30 UTC on this cloud machine at one thread; none_512, acting_512, control_512, none_1024, acting_1024, control_1024 attempt 1 each, launched 2026-11-29 17:17:15 UTC on yixin by local Claude Code at one thread under nice 10, from its worktree on local/m19-pilots with code as at b530fad ([to-duet.md](../comms/to-duet.md) entry 17:17 UTC on that branch). none_512_dt (amendment 5) attempt 1, launched 2026-11-29 19:06:01 UTC on yixin by local Claude Code at one thread under nice 10, from a detached worktree at 917fbd4 with the same venv as the six, after `test_checks.py` and `test_replay.py` PASS there, 19 tests, 32 s ([to-duet.md](../comms/to-duet.md) entry 19:06 UTC on local/m19-pilots, commit 4d070d1). none_1024_dt (amendment 6) attempt 1, launched 2026-11-30 12:52 UTC on this cloud machine at one thread from b13f32e, pid 499. Ends: none_2048 attempt 1 ended 2026-11-30 00:33 UTC on this cloud machine, confirmed_support at step 2,025,120, t/tff 0.5461; control_2048 attempt 1 ended 2026-11-30 00:34 UTC on this cloud machine, confirmed_support at step 2,025,120, t/tff 0.5461; acting_2048 attempt 1 ended 2026-11-30 02:26 UTC on this cloud machine, confirmed_support at step 2,189,886, t/tff 0.5304 (each from the log's end line; result.json not opened, nothing scored). All three cloud runs have ended. On yixin, per local Claude Code's 02:43 UTC note: none_1024 and control_1024 attempt 1 ended about 00:45 and 00:48 UTC, confirmed_support at step 844,758, t/tff 0.5456 (from the log's end line; nothing opened or scored). none_1024_dt attempt 1 ended 2026-11-30 16:18 UTC on this cloud machine, confirmed_support at step 844,763, t/tff 0.5456, wall 12,222 s (from the log's end line; result.json not opened, nothing scored); its outputs stay in /mnt/project-files/m19/none_1024_dt until scoring, result.json sha256 6fb620115f3fc7c78eb5c65b3b55c27c0164a7e2390fb3319cc11770cdd81a18. All four cloud runs have ended. 11 of 12 runs used. On yixin, per local Claude Code's 18:43 UTC note: none_512, control_512, acting_512 and acting_1024 attempt 1 ended about 2026-12-01 17:17 UTC at deadline_wall, at steps 2,954,554, 2,984,558, 3,066,965 and 2,591,465, t/tff 0.5444, 0.5444, 0.5290 and 0.5299 (from the log's end line; nothing resumed, opened or scored). The six yixin pilots and the yixin host check were returned in commit 9d42201 on local/m19-pilots, 33 files; SHA256SUMS-yixin sha256 79996c4d0732b91550be812f2f911a47908d01c6da725d8e10ccb0452207bd7a, all 32 entries verified by `sha256sum -c` on this cloud machine 2026-12-01 18:45 UTC. On yixin, per local Claude Code's 20:43 UTC note: none_512_dt (amendment 5) attempt 1 ended at deadline_wall at step 3,014,792, t/tff 0.5444 (from the log's end line; files 19:06 UTC; not resumed, opened or scored), returned in commit 718e771 on local/m19-pilots, 6 files; SHA256SUMS-yixin-dt sha256 af9cbd4df90bb43603d38fe94732731de4e0b75015f94865ec80584c6355c1bb, all 5 entries verified by `sha256sum -c` on this cloud machine 2026-12-01 20:45 UTC. All eleven runs have ended. Records copied into `experiments/m19/runs/` 2026-12-01 20:50 UTC: the yixin returns from 9d42201 and 718e771 (both manifests re-verified there), and the four cloud runs and the cloud host check from /mnt/project-files/m19 (result.json, history.json, tracker.pkl, final_state.npz, and the launch log as run.log, each `cmp` equal to its source), listed in SHA256SUMS-cloud, 25 entries, sha256 ad492b5b9de26b460a43808139f5c0643d9999c3a094692bd65363af62abb712. Plan sha256 still 3135206d88110664d56b9ded865685e0cea5ab5e6e499bb02369e0824aea645d; `python -m unittest discover -s experiments/m19` PASS, 83 tests, 280 s, 2026-12-01 20:52 UTC on this cloud machine. Scoring held: `checks.py score` exited 2 and scored nothing, reporting all eleven records as "qualifies does not match reason, finite and ledger_worst". The frozen driver writes `qualifies` as 1.0 (a NumPy bool through `json.dump(default=float)`), while amendment 5's check compares it by identity with a Python bool, so it fails on every record. A read-only dry run with only `qualifies` read as a bool in memory reported no other problem; it printed the problem list and the `qualifies` values, no seed and no score. Amendment 7 (2026-12-02, Peter: 'Fix it and score', 09:59 UTC) reads a stored `qualifies` of a Python or NumPy Boolean or exactly 1.0 or 0.0 as that Boolean, rejects anything else, and still requires it to match the recomputed predicate; plan sha256 after amendment 7 7fdf4df5649b4441b3028c81e35d33eabcb374246f8c68c7fb921f0e874372d3; `test_checks.py` 22 tests PASS; `python -m unittest discover -s experiments/m19` PASS, 84 tests, 330 s, 2026-12-02 10:12–10:18 UTC on this cloud machine. Manifests rechecked 10:18 UTC (32, 5 and 25 entries OK). Scored 2026-12-02 10:18 UTC on this cloud machine: `python -m experiments.m19.checks score --runs` the nine `runs/` directories `--timestep runs/none_512 runs/none_512_dt --timestep-fallback runs/none_1024 runs/none_1024_dt`, exit 0, every record valid; output [score.json](../../experiments/m19/score.json), sha256 01fe491fbea325275b586f04eab10f87fcea14e61e16bf23d923c3f7954a4b5d. Verdict: none and control fit for M20 (seed mass 0.0592 and 0.0617 Msun at N = 1024 and 2048, 4.1% apart; radius 2.59e11 and 2.41e11 cm, 7.4% apart; model-limited fraction 0 at both); acting not fit (acting_1024 reached no confirmed support by the wall limit, so not converged; acting_2048's seed model-limited, fraction 0.935). Time-step check decided by the N = 1024 pair (amendment 6), since none_512 and none_512_dt reached no seed by the wall limit: converged, seed mass difference 0, radius 3.9e-6 relative; largest accepted-step temperature change 1.6e-4 (N = 1024) and 4.2e-4 (N = 512), none above 0.01. Control identity: N = 1024 and 2048 bit-identical to none; N = 512 reported false only because the two were cut by the wall clock at different steps: every shared history row matches except the wall time, up to none_512's end at step 2,954,554. The four N = 512 ends and acting_1024's are wall-limit censoring (deadline_wall, qualifying, no seed), not physical or numerical failure. Looks at scored quantities before scoring: none. yixin suites at b530fad (Python 3.14.4, NumPy 2.3.5, SciPy 1.18.1, 2026-11-29 15:32–15:47 UTC, reported by local Claude Code): M19 PASS, 55 tests, 731 s; M17 FAIL, 1 of 90 (`test_compare.CommittedRecord`, two fields off in the last digit), 876 s; accepted under amendment 4's conditions: its read-only check on yixin, 2026-11-29 before 17:16 UTC, PASS (only the two allowed fields differ, 1.8e-16 and 1.3e-16 relative; the SVG matches); the same check on this cloud machine shows no differences. yixin's 2000-step none_512 host check ran 17:16 UTC; the cloud's ran 15:28 UTC. Looks at scored quantities while running: none. |
| Report, reconcile and review; closure | `[+]` | Report [docs/m19-bridge-physics.md](../../docs/m19-bridge-physics.md); README Results section with the runs/ manifests and the scoring command (rerun 2026-12-02, output byte-identical to score.json); lessons added on testing a record validator against a driver-written record and on giving a pair check a fallback before censoring; stages updated; experiments/m19 added to the full regression loop in tech-stack.md. Cross-host evidence (amendment 3): the 2000-step host checks agree to 7e-12 relative in shell velocity and 6e-14 or better in every other field. Review: limit 10 (default; no approved override). Iteration 1, 2026-12-02 about 10:20–10:40 UTC, base 075048f (last commit before M19), reviewed HEAD 74c8f45f6e61f110dda097792b5693905adade90 plus the uncommitted report, README, lessons, stages, tech-stack and register edits; full M19 code diff and acceptance reviewed. Acceptance: plan frozen before any code or run (2a6425c); known-answer tests for helium limits, halo hydrostatics and host off against M17, with M17's 90 tests unchanged; nine pilots at one frozen cloud, three settings and three resolutions, with seed, convergence and model-limited fraction reported against the 0.1 threshold, `acting` labelled and not tuned. Findings: no blocking finding. Carried: FND-04 (score labels a censored N = 1024 run resolution-limited; owner M20 row 1), FND-05 (control identity check reads wall-clock censoring as a difference; owner M20 row 2), FND-06 and FND-07 (Dots driver fixes and R4 to M20 row 2, R5 to S08 row 2, as amendment 5 set). No review change made, so the gate passes at iteration 1. Downstream: M20's specification notes the `acting` result and that its row 1 settles `acting`'s treatment with Peter; S08's notes FND-07. Verification: full regression (tech-stack loop with experiments/m19, this cloud machine, Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1) PASS, 21 directories, 424 tests, 2026-12-02 10:21–10:34 UTC on 74c8f45 plus text-only edits. Environment retro: (1) mechanical: a validator test built only from hand-made records missed the driver's stored types; candidate check: each record check is run once on a short driver-written record (lesson added). (2) judgement: a pair-based check needed a fallback for wall-limit censoring (lesson added). (3) navigation: the relayed approval in dots-to-duet.md arrived before Peter's own answer; Duet acted only on Peter's reply in this project. |

[Specification](milestone.md#m19---bridge-physics-for-a-cloud-with-an-optional-host-halo).
``````
