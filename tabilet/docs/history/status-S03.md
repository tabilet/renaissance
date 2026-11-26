# Retired milestone S03 - Test dependence on the accretion history

**Milestone.** S03
**Outcome.** completed
**Retired.** 2026-11-26
**Source status.** tabilet/memory-bank/status-S03.md
**Source specification.** tabilet/memory-bank/stellar-milestones.md#s03---test-dependence-on-the-accretion-history
**Evidence.** f8eebc3b517d10da48dc48ed87dcbb53f2e7c1a0
**Worktree.** clean
**Review.** passed
**Review iterations.** 2
**Verification.** Full regression on 2026-11-26 at `e614fd4` code (the closing commits change only Markdown): 18 suites, 241 tests pass, 33 s; log SHA-256 `b259de37ac28e688303cba62316faa50e06073898d525569aa4744f9d4386a65`, kept outside the repository (`~/mesa-runs/s03/regression.log`). Reused for the evidence commit, which changes only Markdown that no test reads. Solver runs are class R: two runs, one attempt each, recorded in the status record. Review by the executor, not independent.
**Consolidated into.** [S03 report](../../../docs/s03-accretion-history.md), [S03 README](../../../experiments/s03/README.md), [stellar milestones](../../memory-bank/stellar-milestones.md) (S04 handoff), [stages](../../stages.md), [lessons](../../memory-bank/lessons.md), [tech stack](../../memory-bank/tech-stack.md)

## Milestone specification

````markdown
## S03 - Test dependence on the accretion history

**Stage:** STG-03 · **Status:** [In progress](status-S03.md), started 2026-11-26

**Narrowing (approved by Peter, 2026-11-24: "1 & 2 yes", with one change).** Text of S07's 5.1, S03 part:

> Run one bursty and one smooth history at each of two mean rates within 10⁻³–10⁻² M☉/yr, with
> delivered mass matched at common times before onset, not only at the end. Freeze burst
> amplitude, spacing and the matching interval before the first run; say which bursts exceed the
> bloating rate. Choose mean rates below about 4 × 10⁻³, or test the outer-layer treatment. Report the onset-mass difference against `U` and against S02's definitional
> uncertainty. A difference below either is a short null note. State that the result holds for
> cold accretion only. Not run: declining supply, steady-rate contrasts, retained heat,
> seed sensitivity. Budget: 20 runs across S06, S02 and S03; estimated 18.

Approved change: **one mean rate, the quarter rate (1.1025 × 10⁻³ M☉/yr)**, in place of "each of two mean rates".

S02 handoff (2026-11-26): use [S02's classifier](../../experiments/s02/classify.py) unchanged. Its definitional spread is 120% of the onset by S02's plan, or 6.4% for onset-type marks only (a reading added after that plan). S03's frozen plan must say which one it compares with before its first run. At the quarter rate, two thermal times after onset are not reached by 100 M☉. The [S02 report](../../docs/s02-hydrogen-burning.md) has the details. Executor recount, not chosen by Peter: S06 used 8 runs; S02 controls 3; S03 about 4 (half of the 8 estimated for two rates); about 15 of 20.

The narrowing governs where the plan below is wider.

**Plan and deliverable.** Freeze the S02 rule before opening the comparison family. Use a small, matched set: lower and higher steady rates, declining versus steady supply, and an interrupted/bursty history paired with a smooth history of matched delivered mass by a common time. Vary the heat retained from accretion in separate paired runs; add a seed-entropy or seed-mass sensitivity after the baseline works. Use the same evaluation rules and compare both at common elapsed time and common stellar mass where reached. Report ignition time/mass only for qualified cases, with uncertainty from resolution and diagnostic choices. Separate prescribed supply termination from computed feedback. Use [Hirano et al. (2014)](https://doi.org/10.1088/0004-637X/781/2/60) as a check on the range of model behavior, not as an observational calibration or a direct match to spherical boundary conditions.

**Gate.** Show which contrasts survive reasonable diagnostic and boundary variations. Distinguish sustained burning, still evolving by the deadline, supply termination, and model-domain exit. Do not infer a universal mass, rate, or final stellar mass from these controls.
````

## Status record

````markdown
# Status S03 - Test dependence on the accretion history

State of each S03 milestone item. Update as items complete. See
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

**Disposition:** Started 2026-11-26 on Peter's `/memory-bank-next S03`, the go the executor had asked for after S02 closed. Scope is S07 5.1's S03 text at one mean rate, the quarter rate, approved 2026-11-24 ("1 & 2 yes"). The bursty baseline is S06's unscored second trial (`trial2`), frozen before it ran and identical to `q0` except the burst controls and the retry count; the smooth runs are S06's `q0`, `q_mesh` and `q_dt`. Not blind: `trial2`'s S06 marks were printed on 2026-11-24 (share 0.9 at 42.84, fuel 10⁻³ at 43.81 M☉, against `q0`'s 42.69 and 42.91).

Solver runs are class R; attempts are counted here. Limit: two runs, one attempt each (`b_mesh`, `b_dt`); the lane would then have used 15 of its 20 (executor default, not chosen by Peter). Load on `yixin`: at most three runs at two threads, `nice`; no other change to that host.

| Item | State | Evidence |
|---|---|---|
| Freeze the pairing, matching interval, burst statement, onset measure, `U`, the definitional spread and the verdict rule; map each acceptance line to a check | `[+]` | [Plan](../../experiments/s03/plan.json), frozen 2026-11-26 before the S02 classifier was applied to any bursty track and before `b_mesh` and `b_dt`. D is S02's onset-type reading (6.4%), with the 120% reading reported beside it. [compare.py](../../experiments/s03/compare.py); 16 tests on invented tracks pass. |
| Run the bursty numerical variants `b_mesh` and `b_dt` on `yixin` | `[+]` | Inputs `4d9b5bb`; built on `yixin` with inputs matching the repo by SHA-256 (history columns `6d39eb5a…`, as `trial2`); seed `bc15c08f…` in both, as `trial2`. Attempt 1 of 1 each, launched 2026-11-26 15:11:51 UTC, 2 threads, `nice` 10. **Both reached 100 M☉** (`star_mass_max_limit`): `b_mesh` 10,559 models, 89,250 yr, 43 retries, ended 20:41 UTC; `b_dt` 21,454 models, 89,241 yr, 18 retries, ended 21:19 UTC. Copies in `~/mesa-runs/s03/` match `yixin` by SHA-256: history `002f163a…` and `d1fc4be0…`. Runs used: 2 of 2 (lane 15 of 20). |
| Apply the comparison to `q0`, `q_mesh`, `q_dt`, `trial2`, `b_mesh`, `b_dt` | `[+]` | Applied 2026-11-26 after both runs ended; the S06 histories match their recorded hashes and the frozen sources are unchanged since `4d9b5bb`. **Null:** Δ = +1.31 M☉ (3.1%), below U = 8.50 M☉ (20%) and D = 6.4%. Qualified "bursty numerical shift not measured: `b_dt`", whose energy error exceeds 10⁻³ from 83.5 M☉ (before its confirmation). The delay is one burst: the first episode on `b0` starts 6 yr before `q0`'s onset age and the next burst ends it. [Results](../../experiments/s03/results.json), [record](../../experiments/s03/README.md#results). |
| Report, reconcile and review | `[+]` | [Report](../../docs/s03-accretion-history.md), a short null note as 5.1 asks. S04 handoff added to its specification. Review passed at iteration 2 (below). Regression: 18 suites, 241 tests pass, 33 s, at `e614fd4` code (later changes are Markdown only); log SHA-256 `b259de37…`, kept outside the repository (`~/mesa-runs/s03/regression.log`). |

Launch record:

- 2026-11-26 15:11 UTC: both launched. Progress checks (15:15 and 21:19 UTC) and the closing read printed only model, age, mass, step and retries; no scored quantity was looked at before the comparison.

Review iteration 1 (2026-11-26, reviewed state `e614fd4` plus the draft report; by the executor, not independent):
- Independent NumPy recomputation of share, gamma, fuel and the window gives the same onset and confirmation masses as `compare.py` on all six histories (to 10⁻⁹ M☉), and the same Δ.
- `plan.json`, `compare.py`, the S02 classifier and S06's `score.py` are unchanged since the freeze (`4d9b5bb`); the S02 classifier and `score.py` since `1aa2324`. The four S06 histories match their recorded hashes.
- Acceptance map re-read against the specification and 5.1. Every line has a check; one boundary only and no supply termination are stated as limits.
- P2: the specification reports ignition mass only for qualified cases, but the README and draft report printed `b_dt`'s onset. Removed from both; the raw output in `results.json` keeps it.
- P2: the README committed in `e614fd4` misread three information figures: the equal-time radius and luminosity gaps (the bursty star is larger at 5,000 yr), the period that ends the share 0.9 transients, and the centre H-1 gap. Each was recomputed from `results.json` and corrected.
- P3: the draft report gave the matching as within 10⁻¹² M☉; it is 2 × 10⁻¹¹ over all six runs (`q_dt`, `b_dt`). Fixed.
- Reconciliation: S04's specification gets a handoff note, `tech-stack.md` the bursty run times, `lessons.md` one lesson.

Review iteration 2 (2026-11-26, after the fixes): 21 report figures checked against `results.json` by script, all agree; links resolve; no finding. The gate passed at iteration 2 of 10.

[Specification](stellar-milestones.md#s03---test-dependence-on-the-accretion-history).
````
