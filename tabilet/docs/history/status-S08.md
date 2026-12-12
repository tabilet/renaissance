# Retired milestone S08 - Hydrogen-burning onset on computed inflow histories

**Milestone.** S08
**Outcome.** completed
**Retired.** 2026-12-12
**Source status.** tabilet/memory-bank/status-S08.md
**Source specification.** tabilet/memory-bank/stellar-milestones.md#s08---hydrogen-burning-onset-on-computed-inflow-histories
**Evidence.** 9390f1299c950b10e14e11eabcd9008e3693e75f
**Worktree.** clean
**Review.** passed
**Review iterations.** 2
**Verification.** `python3 -m unittest experiments.s08.test_s08` at the evidence commit on the cloud machine: 43 of 44 tests pass; `test_units_are_m20s` needs SciPy, absent there; on yixin (vps-f7dfc687) the 40 tests that existed before `grey.py` passed (Peter, 2026-12-12). Plan unchanged (`experiments/s08/plan.json`, sha256 0016fdec5820052176a5c03dd7a501ceef58ee96c1d396bf0c3a8351a1edb779). Solver runs are class R, one attempt each, recorded in the status record and `experiments/s08/record.json`: the driver check and its rerun, `c_slow` attempt 1, trials T1 and T3; nothing ran under amendment 5. Review by Dots (independent): draft 1 review (66e6af9, seven findings, applied as draft 2), closure review of draft 3 (c81923f, verdict revise, closure recommended after two corrections), corrections applied in 878117e and not re-reviewed. Closed on Peter's decision (Claude Duet, 2026-12-12 12:42 UTC, "Close S08"); retired on his request (18:40 UTC, "File S08 too").
**Consolidated into.** [S08 report](../../../docs/s08-burning-onset.md), [S08 README](../../../experiments/s08/README.md), [S08 record](../../../experiments/s08/record.json), [paper outline](../../../docs/drafts/s08-m21-paper-outline.md), [M21 report](../../../docs/m21-supply-clock.md), [stages](../../stages.md), [lessons](../../memory-bank/lessons.md), [stellar milestones](../../memory-bank/stellar-milestones.md)

## Milestone specification

``````markdown
## S08 - Hydrogen-burning onset on computed inflow histories

**Stage:** STG-07 · **Status:** [Closed](status-S08.md) 2026-12-12 on Peter's decision (burning onset not computed by this engine), plan [frozen](../../experiments/s08/plan.json) 2026-12-09; approved by Peter 2026-11-27, after M18 · **Depends on:** M20 (inflow histories); S02, S06 (closed, read). Row 2 fixes [FND-07](milestone.md#open-review-findings) before reusing S06's history reader. Its plan reads M20's supply end as [FND-08](milestone.md#open-review-findings) says, and M20's early inflow (the first decades after sink creation) as not converged at N = 2,048 ([M20 report](../../docs/m20-sweep-map.md)).

**Question:** On M20's computed inflow histories, when does sustained central hydrogen burning start?

**Plan.** MESA driven by a frozen set of representative M20 histories, including the fiducial rate; cold and hot accretion boundaries; S02's burning criterion unchanged; validation against S06's windows at the fiducial rate (S04's ranks 2–4).

**Acceptance.**
- Freeze the plan (histories, boundaries, classifier, validation windows, uncertainty, run budget) before any run.
- Onset mass and time per history with S06's uncertainty, from runs with recorded attempts and hashes.
- The hot boundary is unproven here: if it cannot be qualified, record that and report the cold boundary only.

**Limits.** No feedback on the inflow; onset is conditional on M20's histories. Keep protostars and sustained hydrogen-burning stars distinct.

**Verification.** The S lane's driver tests; scoring by S02's frozen rule; independent recomputation from saved histories. Runs go on yixin within its limits.
``````

## Status record

``````markdown
# Status S08 - Hydrogen-burning onset on computed inflow histories

State of each S08 milestone item. Update as items complete. See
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

**Disposition:** Closed 2026-12-12 on Peter's decision (Claude Duet, 12:42 UTC, "Close S08"), after Dots' closure review (c81923f) was applied. Result: the cold-boundary burning onset on the selected slow history was not computed by this engine (amendment 4); amendment 5 stopped at A2 (rule 9) and nothing ran under it; hot qualification blocked and unassessed. No T4 amendment. Report and paper outline final at draft 4. Next in the approved order: M21 (its independent audit has priority, per Dots), which needs a separate request. Originally planned 2026-11-27 on Peter's approval, as part of STG-07.

| Item | State | Evidence |
|---|---|---|
| Freeze the plan: histories, boundaries, classifier, validation windows, uncertainty, run budget | `[+]` | [plan.json](../../experiments/s08/plan.json) (sha256 0016fdec5820052176a5c03dd7a501ceef58ee96c1d396bf0c3a8351a1edb779), frozen 2026-12-09 before any S08 code, test or run; the commit that adds it is the freeze. Authority: Peter, "Freeze S08 plan" (12:16 UTC), after "Draft S08 plan" and "Make the changes" for Dots' review of 2026-12-09 (`dots-to-duet.md`, `9aa43ee`). It is draft revision 2 (`e722848`, `731950e`) with only its header and approved choices changed. Choices: three M20 histories (`warmer_incoming_gas`, `base_acting`, `base`) plus `base_3072`, S06's `f0` as fiducial reference; no 100 M☉ cap, follow-through until all nine sensitivity pairs confirm, the history ends or 72 h; hot boundary qualified once at 4.41 × 10⁻³ M☉/yr; 10 nominal runs and 3 spares on yixin. Verification: `python3 -c "import json; json.load(open('experiments/s08/plan.json'))"`. |
| MESA driver for time-varying inflow, with tests; hot-boundary qualification or its recorded failure | `[+]` | Started 2026-12-09. Written and passing here (22 tests): driver tables from the four M20 histories (`inputs/`, hashes checked against the plan), the restart-safe reader that fixes FND-07, the independent recomputation, per-run checks, and S06's extras extended for tabulated inflow, the hot boundary and the plan's stops, with one inlist per run. The first driver check on Peter's host (vps-f7dfc687) passed mass, edges, heat and online/offline agreement but its restart stopped at once: the extras tested `newunit` numbers for sign, so `LOGS/s08_state.dat` stayed empty; fixed with an open flag and a test. The rerun at 6d46bae passed on yixin (Peter confirmed vps-f7dfc687 is yixin), 2026-12-09: one rewind 300 to 201 with the restarted model 300 identical in age and mass, two stop lines, mass to 1.6e-13, heat integral to 1.9e-13, no edge crossings, online and offline pair masks agree. `c_slow` attempt 1 ran on yixin from 6d46bae (`/srv/kinet-data/renaissance/s08/c_slow`, started 2026-12-09 about 18:52 UTC) and ended "not computed" at MESA's run-total retry limit: model 4,446, 24.478 yr, 3.9530 M☉ (the slow table's 1 + 2.953 M☉), 4,285 s wall, 301 of 300 retries, the last ones Newton iterates outside MESA's default logT limits in cells 73 and 100 (`LOGS/s08_stop.txt`, `run.log`, pasted by Peter 2026-12-10); `finished.txt` exit 0. The cold-feasibility gate failed, so nothing else ran. [Amendment 2](../../experiments/s08/plan-amendments.json) (Peter, 2026-12-10, "Plan a numerical fix", "Record it"): read-only diagnosis, unscored trials `c_slow_t1`-`_t3` to 20 M☉ in fixed order, `c_ref` only for T2/T3, then `c_slow` attempt 2 under the same gate. Dots' review (2026-12-10 17:41 UTC) applied in code: trial inlists with the follow-through stop off and a 24 h clock, `mesa/trial.sh` (outside `timeout 24h`, exit 124/137 = wall-censored), and `trial.py`, a classifier-blind trial gate with T1's prefix check against attempt 1 to 1e-10; Dots' plan points recorded as amendment 3 (Peter, 2026-12-10, "Record it"); `mesa/scored.sh`, the outside cumulative 72 h clock for scored runs, written and tested here. T1 (`c_slow_t1`) started on yixin 2026-12-10 17:54 UTC from 7ef2a35 (yixin's note 7217eab): 28 tests OK there, attempt 1's checks pass, diagnosis puts all 300 retries at 3.5-3.95 M☉ with the failing zones at logT 3.87 and 3.96. T1 at 2026-12-11 10:20 UTC (yixin, 8abf39c): 4.5504 M☉, 29.078 yr, 5,383 retries, about 0.04 M☉ an hour, so it will end wall-censored. [Amendment 4](../../experiments/s08/plan-amendments.json) (Peter, 2026-12-11, "Record it, start T3"): T2 skipped, T3 runs beside T1 on yixin. T1 and T3 both ended at the 24 h outside clock, exit 124, and fail the trial gate (yixin, e6da17a, `trial.py` at 7648bfd): T1 4.694 M☉ at model 80,725, 30.19 yr, 7,752 retries, energy 0.0284 > 1e-3, prefix exact (0.0 in every column through model 4,445); T3 4.670 M☉ at model 81,488, 30.00 yr, 7,787 retries, energy 0.0171; mass, finite and edges pass for both; central H-1 unevaluated; T3's `inlist_run` hash matches `inlist_c_slow_t3`. Under amendment 4 S08 came back to Peter. Peter chose a read-only check first (2026-12-12, "Check first"): `energy.py` (0e52d2d) on T1 and T3, run by Peter on yixin, puts the first energy-ratio crossings of 1e-4 and 1e-3 within 20 models of the first retry at 3.935 M☉ in both; the binned median per-step error rises smoothly (about 3e35 erg at 3.5 M☉, 5e35 at 4.5 M☉) while typical L·dt falls about 500-fold, consistent with much smaller radiated energy per step; the data do not isolate every energy source. Peter, 2026-12-12, "Record it": the slow history is recorded "not computed by this engine" under amendment 4. Driver tested; hot qualification blocked and unassessed: `h_qual` waits behind the cold-feasibility gate (`run_rules.cold_feasibility`), which failed, so it neither passed nor failed, and S08 reports the cold boundary only, as the specification allows (Dots, 2026-12-12, finding 4); recorded in [record.json](../../experiments/s08/record.json). Tests here: 43 of 44 pass; `test_units_are_m20s` needs SciPy, not installed on this machine (it passes on yixin). |
| Runs (class R, yixin), with attempts and hashes recorded | `[+]` | One scored run: `c_slow` attempt 1 (6d46bae, yixin, 4,285 s), "not computed by this engine" at model 4,446, 24.478 yr after sink creation, 3.9530 M☉, retry limit; no sensitivity pair confirmed, all nine right-censored. Unscored trials T1 (7ef2a35, `inlist_run` 74072712…) and T3 (7648bfd, d7fbed48…) wall-censored at 24 h, both failing the trial gate. Not run: `c_mid`, `c_fast`, `c_fast3072`, `c_mid_mesh`, `c_mid_dt`, `h_qual` (cold-feasibility gate), the hot histories (need `h_qual`), T2 (amendment 4), `c_ref` and `c_slow` attempt 2 (no passing trial). No spare used. Class R attempts: 1 scored, 2 trials. Record: [record.json](../../experiments/s08/record.json) (47b8ac9), sources yixin's notes 7217eab and e6da17a. [Amendment 5](../../experiments/s08/plan-amendments.json) (Peter, 2026-12-12, "Record it", after four Dots reviews): one deeper-boundary trial value (`tau_factor = 100`) behind a read-only location check, A2. `depth.py` (0d11e89), run by Peter on yixin 2026-12-12 (40 tests OK): attempt 1 has 5 events (sha256 a8d77ca7…), 4 needing a replay and 1 indeterminate (run.log line 2484, zone 100, attempted model 4,446, never accepted, so no grid saved); T1 would need a replay of 79,563 models. A2 stopped under its rule 9; the relaxed seed, T4, `c_ref_t4`, `c_slow` attempt 3 and any replay were not run; the sequence is closed and S08 came back to Peter (record.json `amendment_5`). Attempt 1's retained history ends at model 4,445; 4,446 is the stop line's attempted model (record.json `model_note`). |
| Onset scoring by S02's rule and validation against S06's windows | `[+]` | One numerical-stop verdict recorded, zero onsets available for comparison: `c_slow` ended "not computed by this engine" at 3.9530 M☉ with no confirmed pair, so S06's uncertainty U and the inflow-resolution shift are unavailable (`uncertainty.unavailable`), and the specification's onset masses, times and uncertainty are not delivered. The fiducial reference (S06's `f0` through S08's reader, no new run) is deferred: no S08 onset to compare it with. Validation against S06's windows was `h_qual`'s alone and it did not run. Recomputation from saved histories has no verdict to recompute beyond `checks.py`'s pass on attempt 1. [record.json](../../experiments/s08/record.json). |
| Report, reconcile and review; closure | `[+]` | Report [s08-burning-onset.md](../../docs/s08-burning-onset.md), draft 3, 2026-12-12: draft 2 applied Dots' review of draft 1 (`dots-to-duet.md`, 66e6af9, seven findings) in wording, verdicts and thresholds unchanged; draft 3 adds amendment 5's stop at A2 and the attempted-versus-accepted model note. Paper: Peter chose a short limits note (2026-12-12, "Keep a limits note"); the [outline](../../docs/drafts/s08-m21-paper-outline.md) narrows the paper to M20's map with S08 as that note. Dots' closure review (c81923f, "revise"): findings 1 to 4 applied as report draft 4 and outline draft 4 (endpoint labelled by source in record.json, last accepted model 4,445 with age and mass not read; convergence statement reversed; A2 wording; scope and limits); Dots advises closing without a T4 amendment and giving M21's audit priority. Peter closed S08, 2026-12-12 12:42 UTC ("Close S08"), with no T4 amendment; report and outline final at draft 4. |

[Specification](stellar-milestones.md#s08---hydrogen-burning-onset-on-computed-inflow-histories).
``````
