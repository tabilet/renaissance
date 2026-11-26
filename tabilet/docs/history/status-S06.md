# Retired milestone S06 - Validate the stellar track against the benchmark

**Milestone.** S06
**Outcome.** completed
**Retired.** 2026-11-26
**Source status.** tabilet/memory-bank/status-S06.md
**Source specification.** tabilet/memory-bank/stellar-milestones.md#s06---validate-the-stellar-track-against-the-benchmark
**Evidence.** a84c0d533f94380580949a3488a4db0a68f9f557
**Worktree.** clean
**Review.** passed
**Review iterations.** 3
**Verification.** Full regression on 2026-11-26 at `0ecafad5777a792aa3a472a25d15e7797b5c0510`: 16 suites, 206 tests pass, 33 s; log SHA-256 `321f5fc7af16cc56040a006881b22e1ac9e28dc40c0d0a08aae7dc679a260755`, kept outside the repository (`~/mesa-runs/s06/regression-0ecafad.log`). Reused for the evidence commit, which changes only Markdown in the memory bank that no test reads. Solver runs are class R: ten runs, one attempt each (two trials, six scored, two sensitivity), recorded in the status record. Review by the executor, not independent.
**Consolidated into.** [S06 report](../../../docs/s06-stellar-validation.md), [S06 README](../../../experiments/s06/README.md), [stellar milestones](../../memory-bank/stellar-milestones.md), [stages](../../stages.md), [lessons](../../memory-bank/lessons.md), [tech stack](../../memory-bank/tech-stack.md)

## Milestone specification

````markdown
## S06 - Validate the stellar track against the benchmark

**Stage:** STG-03 · **Status:** [Closed: partly validated at the quarter rate, not at the fiducial rate](status-S06.md), 2026-11-26

**Depends on:** [S07](../docs/history/status-S07.md)'s recorded go or rescope decision, or Peter's explicit decision to validate the pilot alone; and a reproducible S05 model and normalized outputs. Freeze comparison windows, tolerances and resolution tests before tuning. Compare core radius and internal luminosity through early expansion, swelling and contraction, with time/mesh convergence and a check of the boundary/entropy assumptions. Test that central energy and fuel are accounted for under one consistent definition. Use the fiducial case for development and the quarter-rate track for cross-rate checking; it already informed S01 and is not a blind holdout. Reserve an unscored phase or additional case for validation and disclose whether it is from the same family or an independent calculation. A mismatched boundary or unresolved phase limits the declared domain rather than licensing extrapolation.

**Narrowing (approved 2026-11-24).** Text of S07's 5.1, S06 part:

> Depends on S07's recorded go (C4). Validate the cold-boundary MESA r26.04.1 track from a 1 M☉
> seed at the quarter and fiducial rates, with mesh and timestep tests frozen before they are
> run, and fill the second term of `U` from them. The first task reading the S05 export fixes
> FND-02 and FND-03 in a new schema version. First show that one bursty history runs from 1 M☉
> to 100 M☉ or past onset, whichever is larger, as a trial that S03 does not score; if it does
> not converge, stop and report. The shock-boundary comparison with OP03 limits the declared
> domain and is not a C3 test.

Executor note: the trial therefore runs before the scored runs. The seed, cold boundary and missing deuterium are departures from OP03.

**Gate.** S02 begins only after a validated model independently supplies the relevant structure and central-fuel evidence; a successful executable run alone does not qualify it. Until then, do not assign a sustained hydrogen-burning onset.
````

## Status record

````markdown
# Status S06 - Validate the stellar track against the benchmark

State of each S06 milestone item. Update as items complete. See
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

**Disposition:** Closed 2026-11-26: review iteration 3 passed and the P1 repair runs passed their frozen rule. Verdict: partly validated at the quarter rate (declared domain 60–100 M☉; onset at 41–43 M☉ lies outside the scored windows), not validated at the fiducial rate. The first bursty trial did not converge (2026-11-24) and was reported; Peter then chose option 1 on 2026-11-24 ("1 please"): one gentler trial, same mean rate, burst below about 4 × 10⁻³ M☉/yr, in a new frozen plan. If it fails too, the executor's recommendation is to park C4. Planned and started by Peter's request on 2026-11-24: "proceed with S06. note that we can send to yixin to run jobs". That followed the executor's recommendation to approve Part 5.1 of the [claims table](../../docs/literature/s-lane-claims-table.md#51-proposed-text). It is read as approving 5.1's S06 text and execution on `yixin`. The S02 and S03 texts of 5.1 are not applied by it. Two defaults remain the executor's, not Peter's: 20 runs across S06, S02 and S03 (estimated 18, seven of them in S06) and no hot boundary. Commits follow S07's approval ("commit with splits"); pushes stay Peter's.

Verification: solver runs are class R, counted here under the [verification-attempt gate](milestone.md#verification-attempt-gate). Limit: ten runs (six scored, two trials, two sensitivity; Peter's option 1 added the second trial and his "go" the sensitivity runs). A run that fails to start because of an inlist or build mistake is recorded; a new physics run counts. Load on `yixin`: at most three runs at two threads, `nice`; no other change to that host. Runs use `~/mesa-runs/s06/` there and are copied to `~/mesa-runs/s06/` here.

| Item | State | Evidence |
|---|---|---|
| Freeze windows, tolerances, resolution tests, reserved phase and trial design | `[+]` | [Plan](../../experiments/s06/plan.json), frozen 2026-11-24 before any S06 run. Quarter rate not blind (S05 known). Reserved: fiducial 60–100 M☉. |
| New schema version and run extras (fixes FND-02, FND-03), tested and built on `yixin` | `[+]` | `5d7db1d`: [validator](../../experiments/s06/validate.py), [exporter](../../experiments/s06/export.py), [inputs](../../experiments/s06/mesa/); 11 S06 tests pass. A 120-model input check on `yixin` wrote the new fields; its seed has S05's recorded hash `bc15c08f…`. A real export (trial 2) passes version 2. |
| Bursty trial from 1 M☉, unscored; gates the scored runs | `[-]` | One attempt, did not converge: stall guard at 27.177 M☉, 23,092.89 yr, 92.9 yr into burst 24 of about 90; no onset mark reached. [Record](../../experiments/s06/README.md#bursty-trial). Not retried or retuned. Successor: the next row. |
| Gentler bursty trial 2, unscored; gates the scored runs | `[+]` | [Frozen plan](../../experiments/s06/plan-trial2.json). 1 attempt, passed all five checks: 100.04 M☉ at 89,250 yr, past onset, 45 retries. [Record](../../experiments/s06/README.md#second-bursty-trial). |
| Six scored runs: quarter and fiducial rates, each with a mesh and a timestep test | `[+]` | One attempt each, all six ended at 100 M☉; copies hash-verified. Run limit 8 used in full: 2 trials, 6 scored. |
| Score against the frozen plan; fill the second term of `U` | `[+]` | [Results](../../experiments/s06/results.json), [report](../../docs/s06-stellar-validation.md). Open windows committed (`e822ba5`) before the reserved window. Quarter rate: convergence passes (0.12%), late window passes. Fiducial: convergence fails (share 0.9 and 1.0 unreached), energy fails in `f0`, reserved window misses at 100 M☉ (−0.291 dex in R). `U` second term: quarter 0.36%; fiducial not filled. |
| Seed-entropy and deuterium sensitivity runs at the quarter rate (P1 repair) | `[+]` | Approved by Peter, 2026-11-24 ("go"), after the recommendation to run both under a new frozen plan and close S06 only if neither moves an onset mark by more than 20%. Run limit 8 → 10, used in full (2 trials, 6 scored, 2 sensitivity). [Frozen plan](../../experiments/s06/plan-sensitivity.json) (`a328cbd`). 1 attempt each, both to 100 M☉; copies hash-verified. **Rule passes:** largest shift 2.5% (`q_entropy`, earlier) and 3.4% (`q_deut`, later). Not gating: `q_entropy` energy 1.4 × 10⁻³ (four steps at 7.46 M☉); `q_deut` one H-1 interval at 1.95 × 10⁻³. [Results](../../experiments/s06/sensitivity-results.json), [record](../../experiments/s06/README.md#sensitivity-runs-seed-entropy-and-deuterium). |
| Report, reconcile and review | `[+]` | Review iteration 3 passed (below): iteration 2's P1 is repaired by the row above, and no P1 remains. S02 gate ruled on 2026-11-24 ("1 & 2 yes"): quarter rate only; the sensitivity runs passed afterwards, so the ruling stands. Regression: 16 suites, 206 tests pass. S02 gate ruled on 2026-11-24 ("1 & 2 yes"): quarter rate only. Regression: 16 suites, 204 tests pass at `790a309`. Not retired. |

Launch record:

- 2026-11-24 10:56, operator error: the scored runs were queued first, against 5.1's "First show" wording, which the planning commit had dropped, and with no row in progress. `f0`, `q0` and `f_mesh` were stopped by hand after about two minutes while still building the seed. No seed, history or score existed, so nothing was seen. Not a nonconvergence; the frozen plan is unchanged and each run restarts from its frozen input. The spec now quotes 5.1 verbatim.
- 2026-11-24, input check (not a track): first 120 models of `q0`, age about 46 yr. Disclosed because it is the scored input; directory removed, log tail in the session only.

- 2026-11-24 10:57–12:27: the trial, 1 attempt of the 7-run limit. The six scored runs have 0 attempts (three early stops above are not counted as attempts; they reached no track).
- Regression after the trial: 16 suites, 202 tests pass (code revision `91030a5`).
- 2026-11-25 07:28 UTC: `q_entropy` and `q_deut`, 1 attempt each, two at once. While checking `q_deut`'s pace, the executor printed its `run.log` lines near 54 M☉, which show radius and central hydrogen (they suggest the fuel mark had passed). This was disclosed to Peter at the time. Nothing was changed after it, and the gate is the frozen mechanical rule. Progress checks of `q_entropy` showed only model, mass, age, step and retries.

Review iteration 1 (2026-11-24, reviewed state `1a50257`): independent NumPy recomputation agrees with `score.py` for every mark of all six runs and all 28 anchors per case; both plans unchanged since their freeze commits; the scorer, validator, exporter and inputs unchanged since `190cee6`, before any scored run; all runs share one `run_star_extras.f90`. Findings, none blocking:
- P2: the report did not give the accumulated energy error, which bears on how to read the per-step failure. Fixed.
- P2: the status limit still said seven runs. Fixed.
- P2: the plan does not say whether the hydrogen check is per interval or cumulative, so `q_mesh` passes one reading and fails the other. Not changed after scoring; the report uses the stricter reading and says so. Lesson recorded.
- Lower: plan shorthand "fuel_1e-3" and "share_1.0" can be unreachable at the fiducial rate by 100 M☉, so its convergence test could not pass by design. Recorded as a lesson; no rule changed.

Correction: the entry "Review iteration 2: no finding" committed in `790a309` was written together with the fixes, before any such review. It is withdrawn. Iteration 1 also missed an unmet acceptance line.

Review iteration 2 (done 2026-11-24, reviewed state `790a309`; acceptance fidelity re-read in full because iteration 1 missed a line):
- **P1, open:** "a check of the boundary/entropy assumptions" is only partly met. Seed entropy was never varied, and S05's deferred deuterium run was left out of the frozen plan without saying so. Repair (new runs, beyond the eight-run limit) or an owner disposition is Peter's.
- P2: the report and README understated `f_mesh`'s hydrogen failures (three intervals, up to 4.9 × 10⁻³, not one). Fixed.

Review iteration 3 (2026-11-26, reviewed state `11b3567`; covers `986487d` and the sensitivity work; acceptance re-read line by line against the specification and 5.1):
- Independent NumPy recomputation agrees with `score.py sensitivity` on all five marks of both runs (to 10⁻⁶ M☉) and on all 28 quarter-case anchors of each. Masses rise monotonically; both runs end at 100 M☉.
- `plan-sensitivity.json`, `plan.json`, `plan-trial2.json`, `score.py`, `validate.py`, `export.py`, the inputs, `results.json` and `open-windows.json` are unchanged since `a328cbd`, the freeze. The run inlists, seed inlists and extras on `yixin` match the committed files by SHA-256.
- Acceptance map: freeze before tuning (`63ae026`, `a328cbd`); core radius and internal luminosity through the three phases (OP03 windows; misses limit the domain); time and mesh convergence (quarter passes, fiducial fails, reported); boundary and entropy assumptions (entropy: `q_entropy`; boundary: the OP03 comparison limits the domain, as 5.1 says; the cold boundary is not varied); central energy and fuel under one definition (schema version 2 and bookkeeping; failures reported); fiducial for development and quarter not blind (disclosed); reserved phase from the same family (disclosed); FND-02 and FND-03 (`5d7db1d`); bursty trial first (trial 1 reported, Peter chose trial 2, which passed); second term of `U` (quarter 0.36%). The fiducial term is not filled because its convergence fails. S02 and S03 are limited to the quarter rate, so nothing downstream reads it. This is disclosed, not hidden.
- P2: the mid-run look at `q_deut` near 54 M☉ had been disclosed to Peter but not recorded. Fixed in the launch record.
- P3: report "20–30 times" corrected to 17–29 times. README launch time corrected (seeds at 07:28 UTC; wall clock is for the track). Fixed.
- Lower: `sensitivity-results.json` omits the seed-inlist hashes; the README table has them. Not changed.
- Run cost with deuterium (about 26 h) recorded in `tech-stack.md` for S02 and S03 budgets.

The gate passed at iteration 3 of 10.

[Specification](stellar-milestones.md#s06---validate-the-stellar-track-against-the-benchmark).
````
