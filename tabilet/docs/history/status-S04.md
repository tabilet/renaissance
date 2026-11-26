# Retired milestone S04 - Audit the patch-to-star evidence and handoff

**Milestone.** S04
**Outcome.** completed
**Retired.** 2026-11-26
**Source status.** tabilet/memory-bank/status-S04.md
**Source specification.** tabilet/memory-bank/stellar-milestones.md#s04---audit-the-patch-to-star-evidence-and-handoff
**Evidence.** 8735f0bfe0f09d96a34fcf5b118623202a4f1ff2
**Worktree.** clean
**Review.** passed
**Review iterations.** 2
**Verification.** No code or data changed in S04 (`git diff e614fd4` touches no `.py` or `.json` file). The S03 full regression applies unchanged: 18 suites, 241 tests pass, 33 s, at `e614fd4` code; log SHA-256 `b259de37ac28e688303cba62316faa50e06073898d525569aa4744f9d4386a65`, kept outside the repository (`~/mesa-runs/s03/regression.log`). No solver run. Review by the executor, not independent.
**Consolidated into.** [S04 report](../../../docs/s04-patch-to-star-audit.md), [stellar milestones](../../memory-bank/stellar-milestones.md), [stages](../../stages.md)

## Milestone specification

````markdown
## S04 - Audit the patch-to-star evidence and handoff

**Stage:** STG-03 · **Status:** [In progress](status-S04.md), started 2026-11-26

S03 handoff (2026-11-26): C4, the one result S07 found prior studies do not establish, is a null at the quarter rate on the cold boundary. Bursty accretion at matched delivered mass moves the S02 onset by +1.31 M☉ (3.1%), inside `U` (20%) and the definitional spread (6.4%); the [S03 report](../../docs/s03-accretion-history.md) has the limits. Sustained burning on these tracks is conditional on the cold boundary, the declared 1 M☉ seed and a prescribed supply that never ends before 100 M☉.

**Plan and deliverable.** Map each link from early inflow selection to cold bound gas, hydrostatic seed, sustained burning and eventual ionizing output. Mark each as demonstrated in a specified calculation, conditional on an input, or unresolved. Specify the missing M13–M14 evidence: same-material transfer from envelope into the resolved centre, an inner profile and mass/entropy/angular-momentum supply to the seed, and convergence of the resulting central solution. Distinguish a modeled stellar spectrum or emitted ionizing photons from photons that escape the surrounding gas; the escape and population conversion belong to later work.

**Gate.** Deliver a usable claims table and list of tests needed to turn conditional stellar tracks into population predictions. An unresolved bridge stays explicit; no seed abundance or ionizing-source count follows from the gas-core count. Stage 4's independent same-region data and readiness checks remain in force.
````

## Status record

````markdown
# Status S04 - Audit the patch-to-star evidence and handoff

State of each S04 milestone item. Update as items complete. See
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

**Disposition:** Started 2026-11-26 on Peter's `/memory-bank-next S04`, after S03 closed. An audit of existing reports and records: no solver run, no data request, no new calculation beyond arithmetic on recorded values, each labelled.

| Item | State | Evidence |
|---|---|---|
| Build the claims table: each link from early inflow selection to emitted ionizing output, labelled demonstrated, conditional or unresolved, with its evidence | `[+]` | [Claims table](../../docs/s04-patch-to-star-audit.md#claims-table): 15 links. Demonstrated within stated models: 1–3, 6, 7, 11 and the S03 null (12). Conditional: 4, 9 (as a mechanism), 10. Unresolved: 5, 8, 9 (as a primordial seed), 13, 14, 15 (5 and 15 relabelled at review). Each entry was checked against its source report. |
| Specify the missing M13–M14 bridge evidence and the tests needed to turn conditional stellar tracks into population predictions | `[+]` | [Bridge B1–B3](../../docs/s04-patch-to-star-audit.md#the-missing-bridge-envelope-to-seed-links-8-and-9) (same-material transfer, inner profile and supply, convergence), each with pass and fail results; [seven ranked tests](../../docs/s04-patch-to-star-audit.md#tests-before-the-tracks-can-feed-a-population-prediction), none planned; emitted and escaping photons kept apart. |
| Report, reconcile and review | `[+]` | [Report](../../docs/s04-patch-to-star-audit.md). Stage overview updated. Review passed at iteration 2 (below). No code or data changed in S04; the S03 regression (18 suites, 241 tests pass, `e614fd4` code, log `b259de37…`) still applies, since `git diff e614fd4 HEAD` touches no `.py` or `.json` file. No new lesson: the review findings are wording, covered by the existing acceptance-map lesson. |

Review iteration 1 (2026-11-26, reviewed state `0f53594`; by the executor, not independent):
- Acceptance re-read against the specification. Each link from inflow selection to ionizing output is mapped (15), the three M13–M14 evidence items are specified with pass and fail results (B1–B3), emitted and escaping photons are kept apart, and the gate's test list is given. It states that no seed abundance or source count follows and that Stage 4 checks remain in force.
- Each table entry checked against its source report. One overstatement was fixed before commit: M11's equal-budget result is not "withdrawn"; S4-04, still open, says why it is not a comparative result.
- P2: links 5 and 15 carried labels outside the specification's three ("Comparison only", "Not addressed"). Relabelled unresolved.
- P3: "No link … is demonstrated end to end" was unclear; now "the chain … is not demonstrated end to end: links 8, 9 and 13 are unresolved".
- Reconciliation: `tabilet/stages.md` gets the S04 result. STG-05's emitted-output direction already names S04 as its handoff; the report's rank 5 says only a conditional version is possible now.

Review iteration 2 (2026-11-26, after the fixes): report re-read in full against M01–M14 and S01–S06; links resolve; no finding. The gate passed at iteration 2 of 10.

[Specification](stellar-milestones.md#s04---audit-the-patch-to-star-evidence-and-handoff).
````
