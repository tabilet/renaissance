# Retired milestone M18 - Survey public simulation datasets against the M05 data gate

**Milestone.** M18
**Outcome.** completed
**Retired.** 2026-11-29
**Source status.** tabilet/memory-bank/status-M18.md
**Source specification.** tabilet/memory-bank/milestone.md#m18---survey-public-simulation-datasets-against-the-m05-data-gate
**Evidence.** 9d15f68
**Worktree.** includes uncommitted changes
**Review.** passed
**Review iterations.** 1
**Verification.** Full regression (tech-stack loop, cloud machine, Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1): PASS, 20 directories, 340 tests, 2026-11-29 02:25:11–02:30:52 UTC, on `e1c6bd4` plus the row 3 edits that make up the evidence commit; only status, stage, lesson and README text changed after it, so the class O result is reused. `python -m experiments.m18.survey --check`: matches. No class R checks.
**Consolidated into.** [M18 report](../../../docs/m18-data-survey.md), [M18 README](../../../experiments/m18/README.md), [stages](../../stages.md), [Stage 4 readiness](../../memory-bank/stage-4-readiness.md), [lessons](../../memory-bank/lessons.md)

## Milestone specification

````markdown
## M18 - Survey public simulation datasets against the M05 data gate

**Stage:** STG-04 · **Status:** [Planned](status-M18.md), approved by Peter 2026-11-27 · **Depends on:** M05 (read, not reopened). Runs after M17 closes.

**Question:** Which public cosmological simulation datasets, if any, could meet M05's data gate for M16 (Stage 4 readiness item S4-07: same-region early and late gas outputs, cadence, native fields, gas tracking, and independent cooled and bound labels), and what is the smallest sample read that would test each?

**Plan and deliverable.**
- **Protocol first:** freeze the sources to search, the inclusion rule, the evidence rule (full documentation, never abstracts; anything not shown is "not verified") and the search-log format before searching.
- **Gate unchanged:** M05's eight requirements (`experiments/m05/requirements.json`) and decision rule (`experiments/m05/gate.py`) are imported unchanged. The manifest uses M05's schema in `experiments/m18/assessments.json`.
- **Candidates:** re-check M05's candidates (Renaissance Rarepeak_LWB, THESAN-ZOOM release status, Hirano et al. 2026), assess leads Peter supplies (so far CAMELS, Flatiron Institute, reported by Claude Duet on 2026-11-27; each lead is verified from its own documentation), and add new ones found by the frozen search.
- **Report:** `docs/m18-data-survey.md` with a ranked shortlist, or a no-go with reopening conditions, and for each shortlisted route the proposed minimal sample read (files, size, host, licence) for Peter's decision.

**Acceptance.**
- Every candidate is assessed on all eight requirements with cited evidence and access dates; the search log is complete.
- M05's gate and requirements are unchanged; the decision comes from `gate.py`.
- A documentation survey cannot pass `raw_fields_read`, so no route is qualified and S4-07 stays open. The report says so.
- No data transferred and no one contacted.

**Limits and authority.** Reading public web pages, documentation and directory or file listings is in scope. Downloading data files, requesting access, creating accounts or contacting authors each needs Peter's explicit approval and is not part of this milestone. A site that refuses automated reads is recorded as unreachable; bot challenges are not worked around.

**Verification.** `python -m unittest discover -s experiments/m18` (manifest schema and gate decisions); a link check of the report.
````

## Status at retirement

````markdown
# Status M18 - Survey public simulation datasets against the M05 data gate

State of each M18 milestone item. Update as items complete. See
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

**Disposition:** Planned 2026-11-27 on Peter's approval. Read-only: public pages, documentation and file listings only; no data transfer, access request, account or contact without Peter's explicit approval. Runs after M17 closes; execution needs a separate request. Started 2026-11-29 after M17 closed, under Peter's approved order (M17, then M18, then STG-07). Completed and closed 2026-11-29 on Peter's word.

| Item | State | Evidence |
|---|---|---|
| Freeze the survey protocol: sources, inclusion rule, evidence rule, search-log format; M05 requirements and `gate.py` used unchanged | `[+]` | Frozen 2026-11-29 before any search in [protocol.json](../../experiments/m18/protocol.json): sources (M05's candidates, Peter's leads, 10 frozen web queries), navigation from search results only, limits (10 searches, 2 extra per candidate, 60 page reads), inclusion rule, evidence rule with documentation-only thresholds for `inadequate`, ranking and shortlist, minimal-sample-read form and search-log entry. Gate hashes recorded and checked against the files: `gate.py` ffa899d6…, `requirements.json` 47e4ab73…. Verification: JSON parses; hashes match (sha256sum). |
| Survey: manifest in M05's schema with cited evidence and access dates, search log, gate decision from `gate.py`, tests | `[+]` | 2026-11-29: 10 frozen and 6 extra searches, 34 page reads, no refusal or bot check ([search-log.json](../../experiments/m18/search-log.json)). 14 candidates in [assessments.json](../../experiments/m18/assessments.json): M05's 7 (Lumina and Enzo/MUSIC carried forward, not returned by their searches; yt fixture listing not confirmed), CAMELS (Peter's lead), six more Renaissance runs. Decision from M05's `gate.py`, unchanged and hash-checked: no route qualifies ([survey-results.json](../../experiments/m18/survey-results.json)). Shortlist (no inadequate check): six Renaissance runs (public) and THESAN-ZOOM (forthcoming); CAMELS, Hirano 2026 and Rarepeak_LW each have an inadequate check. Verification (class O): `python -m unittest discover -s experiments/m18` PASS, 9 tests, under 1 s, 02:23 UTC; `python -m experiments.m18.survey --check` matches; `experiments/m05` PASS (unchanged). No data downloaded, no access requested, no account, no contact. |
| Report, reconcile and review: shortlist or no-go with the proposed minimal sample read per route; S4-07 pointer; stages sentence; closure | `[+]` | Report [docs/m18-data-survey.md](../../docs/m18-data-survey.md): no route qualifies; ranked routes; proposed minimal reads (Renaissance Normal_BG at z = 22, 18, 16, 15, about 491 GB in full, after its ~500 MB ascii catalogues; THESAN-ZOOM after release), for Peter's decision only. S4-07 pointer added in [stage-4-readiness.md](stage-4-readiness.md); stages sentence added. Review iteration 1 of 10 (2026-11-29, about 02:24 UTC): acceptance checked item by item; one finding fixed (the search log did not say why the six extra Renaissance runs meet the inclusion rule's H2 condition; note added); one P2 finding: Lumina and the Enzo/MUSIC inputs carry M05's 2026-11-21 evidence because the frozen searches did not return their pages; disposition: kept as labelled carried evidence, re-checked when the gate is next reopened, which Peter accepted by closing. Full regression (class O): PASS, 20 directories, 340 tests, 02:25:11–02:30:52 UTC, source e1c6bd4 plus this row's edits; `python -m experiments.m18.survey --check` matches; report links checked. Closed on Peter's word, 2026-11-29 04:43 UTC: "Close M18, start M19", with S4-07 left open. Review iterations 1 of 10. Environment retro: the page reader returns about the first 40,000 characters of a long paper verbatim, so data-availability statements at the end were missed for three papers (lesson added). |

[Specification](milestone.md#m18---survey-public-simulation-datasets-against-the-m05-data-gate).
````
