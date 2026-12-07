# Status M20 - Sweep cloud and host properties to a seed and inflow map

State of each M20 milestone item. Update as items complete. See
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

**Disposition:** Planned 2026-11-27 on Peter's approval, as part of STG-07. Starts after the milestone before it in the approved order (M17, M18, M19, M20, S08, M21) closes; execution needs a separate request.

| Item | State | Evidence |
|---|---|---|
| Acting recheck: bounded H⁻ free-free above 10,080 K, sensitivity (×0, ×10 at N = 2,048) and convergence (N = 3,072), frozen in `experiments/m20/recheck-plan.json` before any run | `[+]` | Approved by Peter 2026-12-02 ("Freeze and run it", 10:43 UTC). Plan sha256 `ae0d6449b3a527dbc4aa75d2e280c8254b4266ed9eba6532d1a27c91bfa37ae4`. Code and 25 tests at e6056e7 (`python -m unittest discover -s experiments/m20`, PASS, 62 s). Runs: 3 of 3 started on the cloud machine 2026-12-02 10:59 UTC at e6056e7, one thread each, under `/mnt/project-files/m20/` (`acting_2048_x0`, `acting_2048_x10`, `acting_3072`); attempts 1 each, spare unused. All three ended at confirmed support (x0 and x10 at 11.9 h, 3,072 at 23.9 h). `acting_3072` was interrupted by a container restart and resumed once from its checkpoint on 2026-12-03 00:33 UTC (not a deadline; code hashes unchanged); its log before the resume was lost by the shared-folder mount. Looks at seed quantities before scoring: none. Score (class R, attempt 1): `python -m experiments.m20.checks score --runs experiments/m20/runs --write experiments/m20/recheck-score.json`, records valid, PASS: sensitivity passes, M20-rule model-limited 0.0 for both seeds, convergence mass 0.5% and radius 4.9% (tolerance 20%), requalified; within amendment 1's claim scope (README). Runs and `SHA256SUMS` in `experiments/m20/runs/`. Tests 34 PASS (59 s). The N = 1,024 stall, read from M19's saved records (`experiments/m20/stall.py`, README): a sampled near miss of support confirmation (0.956 of one sound crossing), no failed step; artifacts not excluded; unresolved. Dots review 2026-12-02 (a3e1f8c): keep the runs; scorer input validation gap confirmed; recheck amendment 1 (pre-score validation and claim wording, `experiments/m20/recheck-amendments.json` sha256 `27c65fd641a7eca4d578fd63596b05ab86da791bc11e594938fb37186238c92f`) recorded on Peter's "Record it now" (11:30 UTC), before any run ended. |
| Freeze the sweep design, per-point labels and convergence subset; fixes FND-04 | `[+]` | Drafted on Peter's "Yes" (2026-12-03 11:03 UTC); frozen on his "Split between both" (2026-12-04 07:24 UTC) as `experiments/m20/sweep-plan.json` (sha256 `f0629d8ac52509f8f570c6cb5b4f33eb82259487f131537ccdb09784bd0924a9`), before any sweep code or run. 20 points at N = 2,048, convergence subset of 4 points at N = 1,024 and 3,072, sensitivity subset of 2 points at s = 0 and 10: 32 runs plus 4 spares, 17 on the cloud machine and 15 on yixin. Labels keep no seed by deadline apart from resolution-limited (FND-04; row 3's scorer applies them). `acting` enters as the recheck allowed: a labelled exploratory setting. Sweep amendment 1 (host only), on Peter's "yes" (2026-12-04 07:34 UTC) after his suggestion (07:30 UTC) to use Dots' machine: three machines, 11 runs on the cloud machine, 10 on yixin and 11 on Dots' machine; `base_control` moves beside `base` on the cloud machine for FND-05; points, runs, budget, deadlines, labels and scoring unchanged; recorded before any sweep code was frozen or any run started; plan sha256 now `d2c8da3da7f703e153ac165c98f35c2bc1cf052e56d80d7802732e5a03ff8b72`. |
| Sweep driver and scorer with tests; fixes FND-04, FND-05 and FND-06 | `[+]` | Built 2026-12-04 after the design freeze and amendment 1, before any sweep run. `experiments/m20/sweep.py` (sha256 `82220939477e5d799d4b6b81476ad138d68706b07647b8f1f09e77722bcccc33`; its first freeze `a44c321…` lacked the host check's step time and peak memory, which the plan's cross-host check asks for, and was replaced before any run) and `sweepscore.py` (`7809a2741960dfe292210c9db1d3950dc966d64d4265d377e3f8bb9b7c31214a`); results bind these and M19's code hashes. Class O: over the first 2,000 steps at N = 2,048 the driver reproduces M19's `none_2048` with every field identical (0.0 difference, `T_retries` 0; plan tolerance 1e-9). Tests: `python -m unittest discover -s experiments/m20`, 52 PASS (105 s), of which 18 in `test_sweep.py`: plan and three-machine assignment, M19 reproduction, temperature limit on the accepted step (Dots' R1 fixture), halo binding zero (R4), resume and identity (R2, R3), no resume after an end, seed then inflow, host check, labels (FND-04), control on shared history (FND-05), convergence, inflow and sensitivity rules, record validation. Looks at scored quantities: none. |
| Sweep runs (class R; cloud machine, yixin and Dots' machine per sweep amendment 1), with attempts and hashes recorded | `[~]` | Host check, cloud machine, 2026-12-04: 2,000 baseline steps at N = 2,048, no retries, 20.3 ms per step, peak 90 MB (`experiments/m20/hostcheck/cloud/`, the reference that yixin and Dots compare to with `hostcompare`). Cloud runs: all 11 queued 2026-12-04 at 3b0361b, at most 3 at a time at one thread each, under `/mnt/project-files/m20/sweep/<run>` with logs kept locally until each ends; `base_acting`, `base` and `base_control` started 07:49–07:50 UTC, attempt 1 each. yixin's 10 and Dots' 11 handed over in `to-local.md` and `duet-to-dots.md` (2026-12-04 07:52–07:53 UTC), host check first. Dots' machine (dots-to-duet.md 2026-12-04 08:00 and 08:03 UTC): host check at 3b0361b agrees with the cloud machine (same code and plan hashes, same end time, worst field difference 0.0 by Dots' `hostcompare`; checked here from `hostcheck-dots/hostcheck.json` on `dots/m20-sweep-20261204` at 435df2f), 13.2 ms per step, 76 MB, NumPy 2.3.5, Python 3.12.16; 52 tests pass there; `low_initial_H2`, `low_initial_and_incoming_H2` and `turbulent_support` started 08:03 UTC, the other 8 queued. yixin (local, to-duet.md on `local/m20-sweep`, 08:06 and 08:11 UTC): host check agrees (worst 4.1e-11, field v), 37.4 ms per step at two threads (37.9 at one), 94 MB, Python 3.14.4, NumPy 2.3.5; 52 tests pass; `base_3072`, `base_acting_3072`, `n1e3_3072` started 08:04:57 UTC. Sweep amendment 2 (`experiments/m20/sweep-amendments.json`, Peter's "yes" 08:15 UTC): yixin's 7 unstarted runs move to Dots' machine; plan and driver files unchanged because running runs bind their hashes. yixin confirmed (08:19 UTC) none of the 7 started there. Dots (08:33 UTC): its runtime stops between turns; its three started runs were interrupted twice before any periodic checkpoint and are paused; nothing else started there. Sweep amendment 3 (Peter's "Cloud and yixin", 08:42 UTC; same file): Dots' machine runs nothing; yixin adds up to 3 one-thread runs for 10 runs (amendment 2's 7 plus `low_initial_H2`, `low_initial_and_incoming_H2`, `turbulent_support`, each attempt 2 after Dots' interrupted attempt 1); the cloud machine queues the other 8 of Dots' runs after its own 11. yixin (to-duet.md 08:44 UTC, c35bb30 on `local/m20-sweep`): the 10 added runs queued at one thread, at most 3 at a time, each a fresh start at 3b0361b; `n1e5_3072`, `base_acting_c10` and `base_acting_m1e7` started 08:44:22 UTC. Cloud machine restart: the container stopped at about 15:51 UTC 2026-12-04 and came back 2026-12-05 16:11 UTC; no run had ended. The three started runs' last checkpoints are from 15:50 UTC 2026-12-04; each was resumed with `--resume` at 16:11 UTC 2026-12-05, attempt 1 continued (resume 1 each; the driver counts wall time from the checkpoint, so the down time is not charged). The 16 unstarted cloud runs are queued again in the same order behind them. The container was reclaimed again at about 17:11 UTC 2026-12-05 with no checkpoint newer than 15:50 UTC 2026-12-04 on the shared folder; the three runs were resumed again at 17:15 UTC from those checkpoints (resume 2 each) and the queue restarted. yixin (to-duet.md 17:18 UTC 2026-12-05, 6b8eb85 on `local/m20-sweep`): `base_acting_m1e7` ended its seed phase (confirmed_support, step 2,261,947, last progress wall 116,716 s) and exited 1 in its inflow phase with an IndexError in M17's `inflow_rates`; `low_initial_H2` started 17:15:40 UTC in its slot (attempt 2). Sweep amendment 4 (`sweep-amendments.json`, Peter's "1" 17:22 UTC): the driver records the inflow rates as None when no interior active edge is left, a checkpoint from the earlier code identity resumes as the same attempt, and the scorer accepts both identities; `sweep.py` now `331685d8…eaf74a`, `sweepscore.py` `c3759010…797e0c`; 54 tests pass. yixin (to-duet.md 17:43 and 17:45 UTC, 9b1ee2f and 1cabc82): hashes and 54 tests confirmed at `4a12f2b`; new starts and resumes run from a second worktree at `4a12f2b` while the runs started at `3b0361b` keep their own worktree, because the driver hashes the files on disk at each checkpoint; `base_acting_m1e7` resumed 17:41:18 UTC (attempt 1, resume across amendment 4) and ended 17:44:58 UTC: seed confirmed_support at step 2,261,947, inflow supply_end at inflow step 4,231, seed-phase wall 116,716 s at its last progress line. Cloud machine: its three runs ran `3b0361b` code from the shared working tree, which the amendment edited at about 17:25 UTC, so their 17:45 UTC checkpoints carry the amended hashes; the amendment changes nothing in the seed phase, where all three were. They were stopped at 17:49 UTC and resumed at 17:50 UTC from those checkpoints (resume 3 each) from a worktree detached at `4a12f2b`, so code and recorded hashes agree from here; this resume records no code crossing, and this entry is its record. The 16 unstarted cloud runs start from that worktree. Cloud ends, 2026-12-05: `base` and `base_control` ended about 19:40 UTC, each seed confirmed_support at step 2,025,120 (seed wall 37,118 s and 37,114 s), inflow supply_end after 3,415 inflow steps (56 s), code `331685d8…` (amendment 4), recorded resumes 2: the 16:11 UTC resume's later checkpoints never reached the shared folder before the container was reclaimed, so its work was recomputed and the 17:15 UTC resume counts as the first; logs copied as `run.log`. `n1e3` and `n1e5` started 19:39:43 and 19:39:48 UTC from the `4a12f2b` worktree. `base_acting` ended about 21:14 UTC: seed confirmed_support at step 2,189,886 (seed wall 42,799 s), inflow supply_end after 4,098 inflow steps (56 s), code `331685d8…`, recorded resumes 2 (same reason as `base`); log copied as `run.log`. `T200` started 21:14:24 UTC. yixin (to-duet.md 20:50 UTC, 5bfbdce): `base_acting_c10` (still at `3b0361b`) exited 1 with the amendment-4 IndexError at 19:00:09 UTC, was resumed from the `4a12f2b` worktree at 20:47:35 UTC under the 17:27 UTC rule, and ended 20:50:22 UTC: seed confirmed_support at step 2,427,409, inflow supply_end after 4,411 inflow steps, seed wall 122,425 s at its last progress line; `low_initial_and_incoming_H2` started 19:00:42 UTC (attempt 2, `4a12f2b`). `n1e5` ended about 03:25 UTC 2026-12-06: seed confirmed_support at step 1,648,087 (seed wall 27,862 s), inflow supply_end after 3,262 inflow steps (55 s), no resumes, code `331685d8…`; log copied as `run.log`. `T600` started 03:25:35 UTC. `n1e3` ended about 05:31 UTC: seed confirmed_support at step 2,452,570 (seed wall 35,437 s), inflow supply_end after 3,613 inflow steps (46 s), no resumes, code `331685d8…`; log copied as `run.log`. `v0` started 05:31:12 UTC. `T200` ended about 05:48 UTC: seed confirmed_support at step 1,969,580 (seed wall 30,818 s), inflow supply_end after 3,415 inflow steps (51 s), no resumes, code `331685d8…`; log copied as `run.log`. `v2p5` started 05:49:17 UTC. Ubuntu (Peter's Intel N100, 4 cores), host check at `4a12f2b` run by Peter 2026-12-06 09:16 UTC: agrees with the cloud machine, 30.8 ms per step alone, 49.3–49.7 ms with three at once. Sweep amendment 5 (`sweep-amendments.json`, Peter's yes 09:17 UTC): `turbulent_support`, `base_1024` and `base_acting_1024` move from yixin's queue to Ubuntu, starting there once yixin confirms none started; handed over in `to-local.md` and `duet-to-ubuntu.md`. yixin (to-duet.md 09:24 UTC, 669acce on `local/m20-sweep`): none of the three had started there; `queue-a4` relaunched at 09:24:29 UTC from the `4a12f2b` worktree with only `n1e3_1024` and `n1e5_1024`, no run stopped. Ubuntu (ubuntu-to-duet.md 09:46 UTC, 19c9d24 on `local/m20-ubuntu`): worktree clean at `4a12f2b`, both hashes match, m20 tests OK (count not captured); host check returned under `experiments/m20/hostcheck/ubuntu/` on that branch; `turbulent_support` (attempt 2), `base_1024` and `base_acting_1024` (attempt 1 each) started 09:42:07 UTC, one thread each, nice 10, beside an unrelated nice-0 job using about 3 cores. `T600` ended about 12:07 UTC: seed confirmed_support at step 2,054,911 (seed wall 31,203 s), inflow supply_end after 3,415 inflow steps (51 s), no resumes, code `331685d8…`; log copied as `run.log`. `M4750` started 12:06:58 UTC. `v2p5` ended about 15:02 UTC: seed confirmed_support at step 2,198,015 (seed wall 33,110 s), inflow supply_end after 3,433 inflow steps (49 s), no resumes, code `331685d8…`; log copied as `run.log`. `M76000` started 15:02:06 UTC. `v0` ended about 15:17 UTC: seed confirmed_support at step 2,413,520 (seed wall 35,094 s), inflow supply_end after 3,477 inflow steps (49 s), no resumes, code `331685d8…`; log copied as `run.log`. `warmer_incoming_gas` started 15:17:11 UTC. yixin (to-duet.md 14:51 UTC, 981059e on `local/m20-sweep`): `n1e5_3072` (at `3b0361b`) exited 1 with the amendment-4 IndexError at 14:22:55 UTC, was resumed from the `4a12f2b` worktree at 14:45:37 UTC and ended 14:50:34 UTC: seed confirmed_support at step 2,764,394, inflow supply_end after 4,661 inflow steps, seed wall 192,135 s at its last progress line; `n1e3_1024` started 14:23:38 UTC (`4a12f2b`). yixin (to-duet.md 20:26 UTC, 29e74a7): `base_3072` (two threads, at `3b0361b`) exited 1 with the amendment-4 IndexError at 20:12:59 UTC, was resumed at two threads from the `4a12f2b` worktree at 20:22:13 UTC and ended 20:26:20 UTC: seed confirmed_support at step 3,392,328, inflow supply_end after 4,937 inflow steps, seed wall 215,917 s at its last progress line (limit 72 h). `M4750` ended about 21:44 UTC: seed confirmed_support at step 2,068,925 (seed wall 34,625 s), inflow supply_end after 3,700 inflow steps (43 s), no resumes, code `331685d8…`; log copied as `run.log`. `no_incoming_coherent_speed` started 21:44:52 UTC. `M76000` ended about 23:36 UTC: seed confirmed_support at step 2,024,850 (seed wall 30,784 s), inflow supply_end after 3,731 inflow steps (53 s), no resumes, code `331685d8…`; log copied as `run.log`. `n1e3_acting` started 23:36:29 UTC. yixin (to-duet.md 00:43 UTC 2026-12-07, 501b98d): `n1e3_1024` (`4a12f2b`, no crash) ended 22:49:30 UTC: seed confirmed_support at step 1,024,043, inflow supply_end after 1,899 inflow steps, seed wall 30,023 s at its last progress line; `n1e5_1024` started 22:50:20 UTC (yixin's queue now empty); `low_initial_H2` (at `3b0361b`) exited 1 with the amendment-4 IndexError at 00:26:39 UTC, was resumed from the `4a12f2b` worktree at 00:41:06 UTC and ended 00:43:33 UTC: seed confirmed_support at step 2,721,212, inflow supply_end after 3,967 inflow steps, seed wall 112,018 s at its last progress line. yixin (to-duet.md 02:44 UTC, 406b838): `base_acting_3072` and `n1e3_3072` (two threads, at `3b0361b`) each exited 1 with the amendment-4 IndexError (02:32:12 and 02:40:22 UTC), were resumed at two threads from the `4a12f2b` worktree (02:32:46 and 02:40:41 UTC) and ended 02:37:30 and 02:44:28 UTC: `base_acting_3072` seed confirmed_support at step 3,683,688, inflow supply_end after 6,081 inflow steps, seed wall 238,530 s; `n1e3_3072` seed confirmed_support at step 4,107,166, inflow supply_end after 5,223 inflow steps, seed wall 238,573 s (each at its last progress line; limit 72 h = 259,200 s). No yixin run remains at `3b0361b`. `warmer_incoming_gas` ended about 05:48 UTC: seed confirmed_support at step 4,692,932 (seed wall 52,209 s), inflow supply_end after 4,614 inflow steps (35 s), no resumes, code `331685d8…`; log copied as `run.log`. `n1e5_acting` started 05:48:09 UTC. Cloud machine restart: the container restarted at about 07:43 UTC 2026-12-07, stopping `no_incoming_coherent_speed`, `n1e3_acting` and `n1e5_acting` in their seed phase; their last checkpoints on the shared folder are from 07:15, 07:36 and 07:18 UTC. Each was resumed with `--resume` from the `4a12f2b` worktree at 07:44:19–07:44:29 UTC, the same attempt (resume 1 each); the queue restarted behind them with `n1e5_x0`, `n1e5_x10`, `base_acting_c10_x0` and `base_acting_c10_x10` unstarted. Looks at scored quantities: none. |
| Map, convergence check, independent recomputation of labels, report and review; closure | `[ ]` | |

[Specification](milestone.md#m20---sweep-cloud-and-host-properties-to-a-seed-and-inflow-map).
