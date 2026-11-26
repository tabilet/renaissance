# Retired milestone S02 - Define and verify sustained central hydrogen burning

**Milestone.** S02
**Outcome.** completed
**Retired.** 2026-11-26
**Source status.** tabilet/memory-bank/status-S02.md
**Source specification.** tabilet/memory-bank/stellar-milestones.md#s02---define-and-verify-sustained-central-hydrogen-burning
**Evidence.** 6fcbb5bacec354e4ab0e9ad95926881a37a7597f
**Worktree.** clean
**Review.** passed
**Review iterations.** 2
**Verification.** Full regression on 2026-11-26 at `e0287da` code (the closing commits change only Markdown): 17 suites, 225 tests pass, 32 s; log SHA-256 `3db4f61fa876d9d6e5f6a3e511f16b7ac99e6ce23efedc33074c6bf6284d181b`, kept outside the repository (`~/mesa-runs/s02/regression.log`). Reused for the evidence commit, which changes only Markdown in the memory bank that no test reads. Solver runs are class R: three control runs, one attempt each, recorded in the status record. Review by the executor, not independent.
**Consolidated into.** [S02 report](../../../docs/s02-hydrogen-burning.md), [S02 README](../../../experiments/s02/README.md), [stellar milestones](../../memory-bank/stellar-milestones.md) (S03 handoff), [stages](../../stages.md), [lessons](../../memory-bank/lessons.md), [tech stack](../../memory-bank/tech-stack.md)

## Milestone specification

````markdown
## S02 - Define and verify sustained central hydrogen burning

**Stage:** STG-03 · **Status:** [Closed: sustained at 42.5 M☉ on the quarter-rate tracks; controls pass](status-S02.md), 2026-11-26

**Narrowing (approved by Peter, 2026-11-24: "1 & 2 yes").** Text of S07's 5.1, S02 part:

> Freeze the onset rule, persistence window and negative controls on the S06 tracks. Report every
> published mark (share, fuel, CN over pp, t_KH = t_acc, joining) on each track, at no extra
> run. The differences are recorded as the definitional uncertainty C4 is compared with. This
> is not a C1 result unless S07 is rescored.

Ruling with it: [S06](../docs/history/status-S06.md)'s quarter-rate tracks (`q0`, `q_mesh`, `q_dt`) are enough to open S02; the fiducial tracks are not used. The onset marks lie at 41–43 M☉, outside S06's scored windows, and every S02 result says so. S06's marks are already known, so these tracks are not blind.

**Inputs.** Use the stellar structure qualified in S06 and explicitly separate internal stellar luminosity from promptly escaping accretion-shock power. Record energy released by contraction or absorbed by expansion, nuclear power by channel, and heat carried inward by newly added material without double counting.

**Plan and deliverable.** Measure hydrogen burning in the central region, distinguish it from deuterium burning and any shell-only episode, and track the hydrogen fuel and energy balance in time. Compare pp and CNO contributions; where the model follows carbon production, account for the initial catalyst abundance and its evolution. Do not import a pre-enriched CNO abundance into the zero-metallicity baseline. Predeclare the required share of internal luminosity, a persistence window scaled to a relevant thermal-adjustment time, and sensitivity to both choices. Require sampling adequate to distinguish a transient from a sustained transition. Exercise deliberate negative controls for a hot but contracting seed, an accretion-luminous seed and transient nuclear power.

**Gate.** Hand off a reproducible classifier and its central power, luminosity and time-window evidence, plus separately tagged transient, deadline-limited and model-limited cases. A model without a central energy budget or fuel evidence can supply a proxy but cannot pass this gate.
````

## Status record

````markdown
# Status S02 - Define and verify sustained central hydrogen burning

State of each S02 milestone item. Update as items complete. See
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

**Disposition:** Closed 2026-11-26: sustained central hydrogen burning at 42.5 M☉ on the three quarter-rate tracks, outside S06's scored windows; controls pass. Opened 2026-11-24 on Peter's ruling ("1 & 2 yes"): quarter rate only, using S06's `q0`, `q_mesh` and `q_dt`. Started 2026-11-26 on Peter's "go" (start S02 after S06 closes, without asking again). [S06](../docs/history/status-S06.md)'s P1 (no seed-entropy check) was repaired before S06 closed: seed entropy and deuterium move onset by at most 3.4% at the quarter rate.

Solver runs are class R; attempts are counted here. Limit: three control runs, one attempt each (the lane's 20 runs, 10 used by S06). Load on `yixin`: at most three runs at two threads, `nice`; no other change to that host.

| Item | State | Evidence |
|---|---|---|
| Freeze the onset rule, persistence window, share and fuel thresholds, sensitivity ranges, sampling and negative controls; map each acceptance line to a check | `[+]` | [Plan](../../experiments/s02/plan.json), frozen 2026-11-26 before any track was classified or any control run; acceptance map inside. [Classifier](../../experiments/s02/classify.py); 19 tests on invented tracks pass. Not blind (S06 marks known). |
| Run the negative controls: hot contracting seed, accretion-luminous seed, transient nuclear power | `[+]` | Inputs `4372e95`. 1 attempt each, all reached their designed phase; copies hash-verified. **All pass:** baseline verdicts none, none and transient (`cC`, deuterium burning at share 0.83 for 0.09 thermal times); no pair of the grid calls any control sustained. Runs used: 3 of 3 (lane 13 of 20). [Results](../../experiments/s02/control-results.json), [record](../../experiments/s02/README.md#control-results). |
| Apply the classifier; report every published mark on each quarter-rate track and the definitional spread | `[+]` | Applied 2026-11-26 after the controls; histories match S06 hashes. **Sustained on all three:** onset 42.49–42.51 M☉ (0.04%, within one saved row of about 0.028 M☉), confirmed 89.1–89.2 M☉; deadline-limited at two thermal times. Definitional spread by the plan 7.9–59.0 M☉ (120%); onset-type marks only (added reading) 41.3–44.0 M☉ (6.4%). [Results](../../experiments/s02/results.json), [record](../../experiments/s02/README.md#quarter-rate-tracks). |
| Report, reconcile and review | `[+]` | [Report](../../docs/s02-hydrogen-burning.md). S03 handoff added to its specification. Review passed at iteration 2 (below). Regression: 17 suites, 225 tests pass, 32 s. |

Launch record:

- 2026-11-26 09:42 UTC: one progress check printed `cA`'s last row in full: 17,000 yr after the checkpoint, centre H-1 0.75299883, log L_H 1.62, L_intrinsic 3.4 × 10⁴ L☉. These are classifier inputs for a control with a known answer, and the plan was frozen first. Later checks show only model, age, mass, step and retries.

Review iteration 1 (2026-11-26, reviewed state `e0287da` plus the draft report):
- Independent NumPy recomputation of share, gamma, fuel and the window agrees with `classify.py` on every episode of all six histories (tag, start and confirmation masses to 10⁻⁹ M☉).
- `plan.json`, `classify.py` and S06's `score.py` are unchanged since the freeze (`1aa2324`); the control inputs are unchanged since `4372e95`. The track histories match S06's recorded hashes.
- Acceptance map re-read against the specification and 5.1: every line has a check (plan.json `acceptance_map`). Shell-only episodes are covered by unit tests only, with no physical control; the specification does not ask for one, and the report says so.
- P2: the report did not say that the onset lies outside S06's scored windows, which Peter's ruling requires of every S02 result. Fixed.
- P2: the quoted 0.04% numerical spread is smaller than the row spacing near onset (0.07%). Now stated as "within one saved row". Fixed, with a lesson.
- P3: "coincides with" Hosokawa & Omukai's mark reworded. The onset is the first saved row after that interpolated mark, and gamma there is about 16. Fixed.
- Reconciliation: S03's specification gets a handoff note. It names the classifier and the two spread readings, which S03 must choose between before its first run.

Review iteration 2 (2026-11-26, after the fixes): every number in the report checked against `results.json` and `control-results.json`; links resolve; no finding. The gate passed at iteration 2 of 10.

[Specification](stellar-milestones.md#s02---define-and-verify-sustained-central-hydrogen-burning).
````
