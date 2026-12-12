# Status M21 - Supply clock and the gas-to-star paper draft

State of each M21 milestone item. Update as items complete. See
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

**Disposition:** Closed 2026-12-12 on Peter's decision (Claude Duet, 18:32 UTC, "Skip Tier B, close M21"), after Dots accepted the paper draft and its later revisions (last 9f2a65f). Result: the supply side is measured and independently audited; burning onset was not computed (S08), so the gas-to-star question stays open; C1b is unverified and Tier B was not run. Submission, preprints and contact with journals or co-authors remain Peter's decisions. Originally planned 2026-11-27 on Peter's approval, as part of STG-07.

| Item | State | Evidence |
|---|---|---|
| Freeze the claims and the paper outline | `[+]` | Frozen 2026-12-12 on Peter's approval ("Freeze it", 13:19 UTC) after Dots' "ready to freeze" (b9ef84d): [`experiments/m21/plan.json`](../../experiments/m21/plan.json), [`claims.json`](../../experiments/m21/claims.json) and the rules text [`audit-plan.md`](../../experiments/m21/audit-plan.md); outline draft 4 pinned by hash. Sets the audit that FND-09's disposition waits on; FND-09 stays open until Tier A. No audit value computed. |
| Supply clock from M20 and S08 artifacts | `[+]` | Done 2026-12-12 from saved results only (Peter: "Write the M21 report"): [`experiments/m21/report.py`](../../experiments/m21/report.py) reads Tier A's recomputed values, M20's histories and S08's record; [`report-numbers.json`](../../experiments/m21/report-numbers.json). Supply end 18.6 kyr to 4.75 Myr after sink creation; each of the 18 distinct points leaves one shell outside, whose later fate and delivery are unknown (FND-08); burning onset not computed for any point (S08), so the clock comparison cannot be made. |
| Independent recomputation of every reported number | `[+]` | Tier A closed 2026-12-12: Dots reviewed the revision at 7b6f543, recounted all 258 verdicts and accepted it (all seven earlier findings resolved). [`experiments/m21/audit.json`](../../experiments/m21/audit.json), with the revised A4 output Peter ran on yixin at dfc2fb0 (all 30 recorded fractions reproduced); 84 tests pass (44 audit, 5 report, 35 number check). Of 258 entries: 231 audited, 4 audited with a qualifier, 9 contradicted, 6 not auditable, 7 expected nulls, 1 outside scope, none pending; all 32 qualifications and 20 labels agree with M20's frozen score. The nine contradictions are FND-10 to FND-18; the audit section, with A3's seven qualified runs and the C1b limit, is in [`docs/m21-supply-clock.md`](../../docs/m21-supply-clock.md). Number check of the draft done 2026-12-12 (Peter: "Write the number check"): [`experiments/m21/check_numbers.py`](../../experiments/m21/check_numbers.py) checks all 171 Table 1 values and all 386 other tokens (numbers, counts, run names) with 301 checks against saved results, 36 against frozen plan text and 53 definitional, plus 21 claims and all 17 relative links; PASS. Draft 2 (revised after Dots' review at cb3ca0a) tightened the check: per-column Table 1 rounding, run names and "one" covered, sources bound per claim. Draft 3 (after Dots' draft 2 review at 4cb566d): S08's history read from its plan and record, figure elements matched by name, finding IDs bound to the register; Dots accepted draft 3 at cc13674, having caught all six targeted errors in altered copies (did not rerun the suite). FND-09 closed for Tier A's scope on Peter's decision the same day ("All as proposed"): the audit compared the N = 1,024 values, separated the two stops, checked the ledger and rebuilt every label and qualification; C1b stays open for Tier B. FND-07 (fixed in S08 row 2) and FND-08 (disclosed, not fixed) closed in the register on the same decision; FND-01 stays with M12. The number check now requires the register to say FND-09 is closed. Tier B skipped on Peter's decision the same day ("Skip Tier B, close M21", 18:32 UTC): no replay was planned or run, and C1b (support first and uninterrupted) stays unverified, as the paper's claims table and audit limits state. Row closed. |
| Manuscript draft and scripted figures in `docs/`, claims table and limits | `[+]` | Draft 1 written 2026-12-12: [`docs/m21-supply-clock.md`](../../docs/m21-supply-clock.md), with Tables 1 and 2, limits, not-claimed list and the audit section; Figures 2 to 4 scripted as SVG by `report.py`; Figure 1 (schematic) not drawn in draft 1. Draft 2 the same day after Dots' review of draft 1 (cb3ca0a, revise, five findings): delivery unknown in all 18 histories, Figure 4 rank intervals and Figure 3 convergence reruns, provenance bound per claim, a stricter number check, and qualified halo, resolution and stellar wording; no new runs. Every number and link checked by `check_numbers.py` (row 3). Draft 3 the same day after Dots' draft 2 review (4cb566d, revise, three checker and wording findings; no new runs). Dots accepted draft 3 the same day (cc13674, "draft accepted", no new blocker). Figure 1 drawn the same day (Peter: "Draw Figure 1"): [`experiments/m21/fig1-pipeline.svg`](../../experiments/m21/fig1-pipeline.svg), scripted by `report.py`, each box and link checked by name in `check_numbers.py`; 76 tests pass. Dots accepted Figure 1 the same day (2c732cb, "figure accepted", no blocking findings); its optional title wording was taken. FND-10 to FND-18 qualified, none dropped, on Peter's decision the same day ("Qualify all nine"): the contradicted-claims table gives the printed, recomputed and qualified values, each checked, and the nine register rows are closed. Comparison with published work added the same day (Peter: "Start the comparison"): seven papers, each published number recorded with its source words in [`experiments/m21/precedents.json`](../../experiments/m21/precedents.json) and checked by `check_numbers.py`; M20's seeds are close in scale to published first cores, its early sink inflow is 10 to 1,100 times faster than published rates for stated reasons (no feedback, disk or fragmentation; uniform starting clouds), and the burning-onset question stays open. Not a full novelty search. Dots confirmed all nine qualifications and asked for a revision of the comparison the same day (fd5ba98, revise, four findings): no upper bound claimed from the survey, rates compared at their different surfaces, the four differences marked as unmeasured inference with each paper's own stopping criterion, protostellar cores and first central burning distinguished from sustained burning, and the precedent limited to variation among clouds. Revised the same day (900a2a6); Dots has not reviewed the revision. The paper's FND-09 wording updated after Peter's decision the same day. Dots' combined review the same day (3bc862a, revise) confirmed the FND-07, FND-08 and FND-09 dispositions and asked for three changes: the disk sentence and FND-08's two counts (30 inflow phases against 18 distinct histories), C1a rather than C1b for the recorded support in the comparison, and narrower Sugimura and Hosokawa attributions. Made the same day from saved results and sources already read (Hosokawa's continuing contraction, which Dots cites from the full text, is not used). Dots accepted those fixes the same day (9f2a65f, "accepted", no new blocker; Peter pasted the verdict 18:30 UTC). All four acceptance items for the draft are met and reviewed: manuscript in `docs/`, scripted figures, claims table and limits. Tier B stays Peter's decision. |
| Review, reconcile and closure | `[+]` | 2026-12-12 UTC, by Claude Duet, on Peter's "Skip Tier B, close M21" (18:32 UTC). **Review:** iterations 2 of 10 (default limit; no milestone cap); executor in a separate read-only phase (no independent reviewer required; Dots had reviewed every deliverable). M21 base `b9ef84db774b3ecd4f02299402a48e3701a4330b` (Dots' ready-to-freeze commit, just before the freeze `4e290d2`; plan drafts before it were planning only). Iteration 1, about 18:33 to 18:34 UTC, reviewed `eb2c69a3e46b4da800b4b3e6e00285ba4a180c90`, the full M21 diff (24 files). Acceptance: claims and outline frozen at `4e290d2` before any audit code (`e064824`); supply clock from M20 and S08 saved artifacts only (`report.py`); every reported number recomputed by Tier A (258 entries; 6 not auditable and C1b stated as limits) and checked by `check_numbers.py`; manuscript, scripted figures, claims table and limits in `docs/m21-supply-clock.md`. Findings: (1) P2, stale docs: the paper still listed Tier B as an open decision and deferred; fixed now. (2) Lower, stale docs: the README gave the report's acceptance as draft 3 only; fixed now. (3) Lower, acceptance fidelity: the link check covers relative links and binds DOI and arXiv links to recorded IDs, but external links were not fetched (the proxy blocks Crossref and arXiv's API); declined, stated here. No blocking finding. Integrated closure review (M21 is STG-07's last milestone): STG-07 baseline recovered as M17's base `06c01110b54d62942c789f4b588ea7e951c14a76` (526 files, 75 code files since then). Recovery from non-terminal states: M20's sweep resumes from one atomic checkpoint bound to run identity (FND-06, tested); S08's MESA runs resume through the restart-safe reader (FND-07, tested) and the outside clocks record censored exits (124 or 137). Persistence boundaries: M20 writes `checkpoint.pkl` via a temporary file and `os.replace`; M21 writes only derived JSON and SVG, regenerated by `report.py`. Earlier formats: S05's schema 1 export is read under schema 2 with an explicit unavailable state (FND-02); M21 reads M20's and S08's frozen records without rewriting them. Isolation: each M20 and S08 run has its own directory and hash list; M21's audit records per-run verdicts. In-flight protection: not applicable, no shared queue or service; class R runs happen only on yixin by Peter. This lens rests on the earlier milestones' recorded reviews and tests plus inspection, not on a fresh line-by-line review of all STG-07 code. Iteration 2, about 18:34 to 18:35 UTC, reviewed the two fixes and the number-check line they made obsolete (saved diff, sha256 d0cd057f462acce3d4a8137c411b1611f188accf8d30536fcce84d0b5a99b010, in the task notes): both correct, no new finding. Gate passed. **Verification:** `python3 -m unittest discover -s experiments/m21`: 84 tests OK; `python3 -m experiments.m21.check_numbers`: all numbers and links check (41 claims, 20 finding IDs, 20 relative links); `python3 -m experiments.m21.report` regenerates the figures unchanged. Full regression: not runnable here (SciPy absent, not installed by rule); the class O result from M20's closure (481 tests, PASS) is reused, because nothing it reads has changed since (only `experiments/m20/README.md`, which no test reads). **Reconciled:** paper, README, [stages](../stages.md) (STG-07 outcome), [lessons](lessons.md) (number checks that cannot fail), register FND-07 to FND-09 (earlier rows). Downstream: no milestone depends on M21. Candidate directions: none recorded. **Environment retro (candidates, not rows), most severe first:** (a) mechanical: status and register prose drifted from the paper ("17 of 18"); a check of memory-bank counts against `report-numbers.json` would catch it. (b) access: Crossref and arXiv's API are blocked here and page reads return short excerpts, so literature checks rest on the survey and abstracts; Dots read full texts. (c) the cloud machine lacks SciPy, so full regression runs only on yixin. (d) navigation: S08 is closed but not retired, so the active index still lists it. |

[Specification](milestone.md#m21---supply-clock-and-the-gas-to-star-paper-draft).
