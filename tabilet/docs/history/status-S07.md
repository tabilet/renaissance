# Retired milestone S07 - Decide whether the stellar lane adds a new result

**Milestone.** S07
**Outcome.** completed
**Retired.** 2026-11-24
**Source status.** tabilet/memory-bank/status-S07.md
**Source specification.** tabilet/memory-bank/stellar-milestones.md#s07---decide-whether-the-stellar-lane-adds-a-new-result
**Evidence.** 1f1079903101fd9744679d32948f6426b5b5322a
**Worktree.** clean
**Review.** passed
**Review iterations.** 2
**Verification.** Full regression on 2026-11-24 at `10cda34cbfe78c551fc35521256cd240556f080d`: 15 suites, 184 tests pass, 32 s; log SHA-256 `d9b98d8299c02d7f65d82ffb7c61797ce2d75dbf5a9387fcfd32cb68a22a06a8`, kept outside the repository. Reused for the evidence commit, which changes only Markdown in the memory bank and stages that no test reads. Local links resolve. Counterexample pass by the executor, not independent.
**Consolidated into.** [claims table](../../../docs/literature/s-lane-claims-table.md), [stellar milestones](../../memory-bank/stellar-milestones.md), [stages](../../stages.md), [lessons](../../memory-bank/lessons.md)

## Milestone specification

````markdown
## S07 - Decide whether the stellar lane adds a new result

**Stage:** STG-03 · **Status:** [Completed](status-S07.md), 2026-11-24: go on C4 alone

**Depends on:** S05 ([retired pilot](../docs/history/status-S05.md)) and the [gap audit](../../docs/literature/s-lane-gap-audit.md) with its notes. S01 is read, not changed; its open row does not block S07. S07 does not depend on S06. **Downstream impacts:** S06, S02, S03, S01's open row, FND-02 and FND-03. A future M17 (references) would consume this bibliography; S07 does not depend on it. **Write set:** `docs/literature/s-lane-claims-table.md`, `status-S07.md`, and ordinary closure records. **Contracts read:** the S01 and S05 reports and the literature audit and notes. **Parallel-safe:** no.

**Question.** Does the lane add at least one result prior studies do not establish, using the engine S05 ran (MESA r26.04.1, cold boundary, 1 M☉ seed)?

**Deliverable.** `docs/literature/s-lane-claims-table.md` holds:

- the frozen rules;
- a search log: service, query, date, hits and exclusions;
- one row per relevant prior study: question answered, accretion range and history, boundary and heat treatment, burning criterion, central fuel accounting, composition, solver, lineage, reading depth and citation status;
- for each prior result: every supporting paper, independence, single-source flag, and disagreements with values;
- full citations: authors, year, title, journal, volume/page, DOI and arXiv ID. Mark a field "none" only after checking it does not exist;
- one decision per candidate, naming the rule that decided it.

**Corroboration.** A prior result is established only with at least two papers from different codes and non-overlapping groups. One paper or group is single-source, a weaker exclusion: testing it may be the contribution if a difference can be attributed to a named cause. A decisive row needs a verified citation and a full-text reading. Absence claims state the search's limits.

**Candidates and uninteresting outcomes.** `U` is the minimum interesting change in onset mass: the larger of 20% of that mass (Peter's choice, 2026-11-23) and three times the numerical shift from S06's frozen tests. S07 freezes the 20% and this formula. The S06 term does not exist until S06 runs, and is filled in before any track is scored against `U`; S07 scores no track. `U` is applied only to tracks unseen at the freeze, never to the S05 pilot or its replays.

| Candidate (audit gap; owner) | Uninteresting if |
|---|---|
| C1: published onset criteria disagree on the same track; nuclear-only fuel-budget definition (1, 7; S02) | A prior study already makes this comparison on an accreting Z = 0 track; criteria used by at least two independent groups differ by less than `U`; or only a single-source criterion separates. The radius minimum alone cannot carry C1. A fuel-budget onset that matches CN takeover within uncertainty is a methods note. |
| C2: onset sensitivity to self-made carbon through the 3-alpha rate (3; S02) | A prior study varies the rate in such a track; or the rate uncertainty verified from primary nuclear-data papers moves onset by less than `U`, unless that bound improves a published one. |
| C3: independent-code test of the 4 × 10⁻³ M☉/yr critical rate (10; S06) | An independent shock-retaining calculation already tests it; or a difference cannot be separated from the seed, opacity and boundary changes. A cold-boundary run does not test it. |
| C4: bursty versus smooth accretion at matched delivered mass, 10⁻³–10⁻² M☉/yr (2; S03) | A controlled matched-mass test at these rates exists; or the effect is below `U` or the definitional uncertainty. Such a null is a short note. |
| C5: burning onset versus supply end on a cosmic clock (8; S03) | The supply is prescribed or feedback-limited, so a 10⁴–10⁵ yr offset is trivially simultaneous. It needs a project supply history from the unresolved M13→M14 bridge. |

Other audit gaps are context. Adding a candidate after the freeze needs Peter's approval.

**Tests.** G1 (new): no prior study establishes the result after the logged search; a single-source prior passes only as a declared, attributable test of that source. G2 (measurable): the currently specified S06/S02/S03 work can measure it on an available engine within Peter's run budget, and no declared departure blocks attribution. G3 (interesting): its uninteresting outcomes were frozen and a reportable outcome remains.

**Decision.**

- **Go:** at least one candidate passes G1–G3. Propose downstream work for those candidates only.
- **Rescope:** none passes all three, but one passes G1 and G3 and fails G2 for a named, bounded cause that an approved lane change could remove. A C1 methods result on static Z = 0 controls qualifies. Propose the smallest change.
- **No-go:** neither applies. Recommend parking S02–S03, using published tracks as conditional inputs, and moving effort to M13→M14 or M16's data path.
- **Not scored:** a required search, reading or verification is incomplete for a candidate that could change the outcome. Mark the row `[!]`; this is not a no-go.

**Boundaries.** No solver run, dataset or code download, data request, outreach, burning-onset claim or publication decision. No scope change to another milestone without separate approval. No edit to frozen records or recorded results. Literature lookups need Peter's named authority and send only bibliographic queries; any ADS credential is supplied by Peter and never recorded.

**Acceptance.** The rules, seed papers, queries, the 20% fraction, the formula for `U` and the run budget are committed before the search. The search covers forward citations of OP03 and each candidate's nearest priors, plus topic searches. Every row supporting a decision meets the corroboration and citation rules; the audit's 18 open citation problems are resolved or marked non-decisive. The 3-alpha uncertainty near 10⁸ K comes from primary papers, or C2 is not scored. A separate read-only pass rechecks every decisive and single-source row, recomputes each decision and tries to find a counterexample. Local links resolve, and the full regression in `tech-stack.md` passes at closure. Go, rescope and no-go are all valid closures; not scored is not.
````

## Status record

````markdown
# Status S07 - Decide whether the stellar lane adds a new result

State of each S07 milestone item. Update as items complete. See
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

**Disposition:** Completed on 2026-11-24; execution requested by Peter on 2026-11-23. Scored on 2026-11-24: go on C4 alone, under executor defaults (20 runs, no hot boundary) Peter has not chosen. All rows are done, the milestone review passed and the full regression passes. No other milestone's scope is changed: the downstream text in Part 5 of the claims table stays unapplied until Peter approves it. A check against the specification on 2026-11-24, before the review and not counted as an iteration, found three gaps, fixed in 4.3–4.6 of the claims table: columns missing for non-C4 studies, no per-result support table, and one trial run left out of the estimate (18 of 20).

| Item | State | Evidence |
|---|---|---|
| Freeze the rules, seed papers, queries and `U` | `[+]` | [Claims table, Part 1](../../docs/literature/s-lane-claims-table.md#part-1-frozen-rules-2026-11-23): 20% fraction and formula for `U`, what was already known, seed papers, queries and scoring rules. The run budget (20 runs per candidate) and no hot boundary are executor defaults offered to Peter, who has not chosen them. The freeze commit is the one that adds the claims table, before any search. |
| Run and log the literature search | `[+]` | [Claims table, Part 2](../../docs/literature/s-lane-claims-table.md#part-2-search-log-2026-11-23): 13 topic queries, forward citations for nine seeds and follow-ups; 1,241 unique hits, titles read for all and 54 abstracts read outside the 48 papers obtained. Rule 1.8's full abstract screen and exclusion counts were not met (amendment 1), and Peter approved a narrower screen in a stated order on 2026-11-24 (amendment 3). Lookups on public services were approved by Peter on 2026-11-23 for this milestone. The ADS check was made through SciXplorer on 2026-11-24 (3.7). |
| Verify citations and read decisive papers | `[+]` | [Claims table, Part 3](../../docs/literature/s-lane-claims-table.md#part-3-citations-depth-and-findings-2026-11-23-and-24): decisive citations verified and the 18 audit problems dispositioned (3.2). Amendments 4–18 record Peter's evidence rules and answers. Read to D3 for C1, C2 and C4 are the papers so marked in 3.1; five papers of 3.8 stay partly read (amendment 17). Amendment 6 read the saved S05 pilot (no solver run). Closing readings on 2026-11-24 added the remaining C4 priors, Herrington 2023 and the low-temperature 3-alpha calculations, and withdrew one claimed support for C1 (Haemmerlé 2019, 3.8). |
| Score the claims table and decide | `[+]` | [Claims table, Part 4](../../docs/literature/s-lane-claims-table.md#part-4-scores-and-decision-2026-11-24): **go, on C4 alone**, narrowly; C4's G3 rule asks only that an effect of `U` is not excluded, and a null is likely. C1 does not pass G3 on usable evidence, C2 fails G3, C3 and C5 fail G2. The counterexample pass (4.5) was made by the executor, not independently. |
| Prepare downstream proposal text, unapplied | `[+]` | [Claims table, Part 5](../../docs/literature/s-lane-claims-table.md#part-5-downstream-proposal-2026-11-24-unapplied): S06, S02 and S03 narrowed to C4, the rest parked; S01's open row and FND-02/FND-03 as owner questions. Nothing is applied. |

## Milestone review

Review iterations: 1/10 started 2026-11-24 02:45 PST; approval: default.
Base `235e3618b8256235378eb42d69ab48f4d11844f5`. Executor's review; no independent reviewer was required. P1 is an unmet or unproven acceptance line.

Iteration 1: reviewed `55de6cd9eca206332ae21ae7a60bc91c5efa0ebf`, whole milestone diff and each acceptance line. Findings, all fixed:

- P1, reading: "a decisive row needs … a full-text reading". C2's 3-alpha papers were at D0–D2. Ogata 2009, Nguyen 2012, Ishikawa 2013, Akahori 2015, Kibédi 2020, Luo 2024 and Rana 2024, and Ekström 2010's stellar part, are now read to the depth 3.1 states; Haemmerlé 2018a is D3.
- P1, citations: Ogata 2009's arXiv ID (0905.0007) was recorded as not found, and Rana 2024's DOI as not found. Both exist and are verified.
- P1, scoring: C2's text said Ogata's 10⁸ K ratio was unread. It is 1.5 × 10⁶, above the factor near 10⁴ `U` needs, so C2's G3 failure depends on not using Ogata (amendments 4, 9; contradicted by three groups). Result unchanged; using it would add C2 and leave the lane go.
- P1, search log: the 2026-11-24 lookups were missing from Part 2; counts added from the saved files.
- P2: Haemmerlé 2018a's 10⁻² track was overstated. The outer-layer treatment decides its fate, now a condition on C4's rates (4.3, 5.1).
- Lower: Rana's 3.30(26) meV was called the executor's arithmetic; stale 3.3 and 3.6 wording; 4.4's "None decides a gate".

Iteration 2: reviewed `10cda34cbfe78c551fc35521256cd240556f080d`, the changes since iteration 1 and their consumers, against the papers' text, the saved search files and recomputed arithmetic. No blocking finding. One Lower, declined: Haemmerlé 2018a states the 10⁻² run's seed inconsistently (2 M☉ in its 3.1, 10 M☉ implied in its 4.1), so a seed difference could contribute; the wording follows the paper's own attribution and only 10⁻³ is relied on. The gate passes.

Environment retro: (1) citation fields were recorded as "not found" after one lookup by title; a lesson is added. (2) The local-link check is a scratch script; a committed one could replace it (candidate only, not a row).

Full regression, class O, after the fixes: same command at `10cda34`, worktree clean: PASS, 15 suites, 184 tests, 32 s; log SHA-256 `d9b98d8299c02d7f65d82ffb7c61797ce2d75dbf5a9387fcfd32cb68a22a06a8`, kept outside the repository. Local links resolve (0 problems).

Full regression, class O, before review: the loop in [tech stack](tech-stack.md) with `OPENBLAS_NUM_THREADS=1` and `~/.venvs/renaissance/bin/python`, at `55de6cd`, worktree clean: PASS, 15 suites, 184 tests, 34 s; log SHA-256 `d0def50562af643a710bfbfcc28f136ff92002c7d3b0b026e371033b2677b4a8`, kept outside the repository. Peter confirmed the Ramen race test closed first.

[Specification](stellar-milestones.md#s07---decide-whether-the-stellar-lane-adds-a-new-result).
````
