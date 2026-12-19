# AGENTS.md

Requested features, candidate promotions, and future direction changes after
initialization follow the requested-change procedure in
[tabilet/memory-bank/milestone.md](tabilet/memory-bank/milestone.md). A planning proposal needs
approval before its file actions; execution is a separate request.

## Purpose

Bootstrap guide for agents working on the Renaissance first-stars research
project. It asks whether early primordial gas motion identifies regions that
later form cold, bound cores and first stars, and tests each step with
synthetic benchmarks, reduced physics calculations and published model
comparisons. Keep this file short and use the memory bank as the active project
source of truth. Some agent hosts load only the first 32 KiB of project
instructions (Codex `project_doc_max_bytes`, default 32,768), so keep it under
28 KiB with these sections first.

## Start Here

Before substantial changes, read these in order:

1. [tabilet/stages.md](tabilet/stages.md) for the research stages, the current
   stage and what each completed milestone established.
2. The milestone's report in [docs/](docs/) and its reproduction notes in
   `experiments/<id>/README.md`. These hold the research findings, data flow
   and recorded artifacts; this project keeps no separate `product.md` or
   `architecture.md`.
3. [tabilet/memory-bank/tech-stack.md](tabilet/memory-bank/tech-stack.md) and
   [tabilet/memory-bank/test-policy.md](tabilet/memory-bank/test-policy.md)
   Consult relevant topics in [tabilet/memory-bank/lessons.md](tabilet/memory-bank/lessons.md)
   for reusable lessons and their evidence.
4. [tabilet/memory-bank/milestone.md](tabilet/memory-bank/milestone.md), and
   [tabilet/memory-bank/stellar-milestones.md](tabilet/memory-bank/stellar-milestones.md)
   for the `S` lane.
5. The matching `tabilet/memory-bank/status-<LANE><NN>.md` file for the current
   milestone. `milestone.md` defines the lane letters and their meanings.

`tabilet/stages.md` exists: read it before planning or changing the active
milestone order. Its `STG-` IDs identify delivery stages, not executable work.

Read `tabilet/docs/history/index.md` and linked retired records only when a dependency,
old ID, or historical question needs them, once retirement has created them.
Retired knowledge is evidence at its recorded context; current truth remains in
the memory bank. Search the linked knowledge journal by topic when an obsolete
fact or lesson matters, rather than loading all history into routine startup reads.

Goal requests that span multiple status files may use the memory-bank goal
protocol, which ships with the memory-bank skills. Follow it when a request
names it; a request that names a different protocol, or none, does not use it.
An optional `tabilet/GOAL.md` would be this project's addendum: it narrows the
bundled protocol for this project and never restates it. None exists now.

A goal-protocol run is a deliberate exception to the Work Cadence below. For the
duration of that run, its resolved `COMMIT_POLICY` is the entire commit rule and
"each row is a commit unit" does not apply: `COMMIT_POLICY: none` — the
protocol's default — means no commits at all, and that is the correct behavior.
Pass `COMMIT_POLICY: task` to get the usual per-row commits. Precedence is the
request, then the project addendum, then the goal protocol, then this file; only
commits are delegated, and only inside the run.

Do not create root-level product, architecture, roadmap, or status documents,
and do not create an aggregate `tabilet/memory-bank/status.md`. Long-form research
reports live in `docs/`; reproduction instructions live in each experiment's README.

## Boundaries

This project owns:

- Synthetic benchmarks and controls with known answers for gas-patch,
  sheet, filament and knot detection.
- Reduced physics calculations: linear theory, cooling, binding, high-density
  thermochemistry and stellar-model bring-up, each with stated limits.
- Reproducibility: pinned inputs, recorded artifact hashes, and reports that
  separate what is measured, imposed and uncertain.

Out of scope:

- Producing cosmological simulations or observational data -> the external
  groups that own them; this project only qualifies and tests them (M05, M16).
  Exception: M22 (STG-04) runs one minimal 3D Enzo calculation on yixin,
  bounded to T0 to T3 and one main realization under
  `docs/drafts/stg04-3d-minimal-run-plan.md`; each step needs Peter's own
  approval, and nothing else of that kind is in scope.
- Developing stellar-evolution solvers -> their upstream projects (GENEC,
  MESA); this project pins, runs and normalizes their output (S05).
- Requesting, transferring or soliciting external data, or contacting authors
  -> Peter, who must explicitly approve each contact.

Rule of thumb: if a change claims a physical result that no calculation in this
repository produced, it belongs in a cited literature input, not in a result.

## Essential Commands

Run from the repository root with Python 3, NumPy and SciPy:

```bash
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s experiments/<id>   # one milestone, e.g. experiments/m14
python -m unittest discover -s tests              # M01
```

There is no build, lint or format step. Tool versions, the full regression
loop, the reproduction commands and runtime assumptions are maintained in
[tabilet/memory-bank/tech-stack.md](tabilet/memory-bank/tech-stack.md).

## Hard Rules

- Never edit a hash-frozen source or a recorded artifact to reflect later code.
  Frozen sources include M10's `holdout-protocol.json` hashes and the M13
  summary that M14 pins. Recorded artifacts include results files that store
  source or archive hashes, such as M11 `paired-results.json` and M12
  `cooling-results.json` with its history archive. Document a later finding in
  the experiment README instead, or regenerate the artifact on its original
  toolchain and show that only the intended fields change.
- A synthetic fixture, traced literature curve or working executable is never
  evidence for a physical result. Label reduced-model limits and keep cores,
  protostars and sustained hydrogen-burning stars as distinct claims.
- Freeze comparison rules, tolerances and holdouts before unblinding or
  tuning, and never retune after a holdout is scored.
- No data request, outreach or transfer without Peter's explicit approval.
- Prefer the language's native core/standard library before adding helpers,
  frameworks, or dependencies. Keep trivial comparisons and transformations
  inline when that is clearer than introducing a local abstraction.
- Run the required verification before claiming a change is done.
- Every test follows the test policy in `tabilet/memory-bank/test-policy.md`; it
  grants no authority.

## Work Cadence

- Update memory-bank files and reports in the same change as the work they
  describe: stage scope and current stage -> `tabilet/stages.md`; research
  findings and limits -> the milestone's report in `docs/`; reproduction steps,
  data flow and recorded artifacts -> `experiments/<id>/README.md`;
  tools/dependencies/commands -> `tech-stack.md`; milestone scope/acceptance ->
  `milestone.md` or `stellar-milestones.md`; completion state -> the matching
  `status-<LANE><NN>.md` file. Reusable lessons and their evidence ->
  `lessons.md`; keep applicable learning even after its source milestone
  closes, and merge duplicates. Before materially removing or superseding
  knowledge, preserve its old wording and replacement reference in
  `tabilet/docs/history/knowledge.md` under the milestone retirement rules.
  This also applies outside milestone closure; routine wording edits need no
  journal entry.
- Keep one `tabilet/memory-bank/status-<LANE><NN>.md` file for each active milestone listed in
  [tabilet/memory-bank/milestone.md](tabilet/memory-bank/milestone.md), named by the status ID
  pattern defined there.
- During milestone closure, after review, verification, consolidation, and
  downstream reconciliation, retire the full status and specification under
  the procedure in `milestone.md`. Completed rows remain active until the whole
  milestone qualifies. Retirement is agent work, not a background process or a
  context-archive run. Keep only active index rows and specifications there,
  with one history-index link.
  Retired records are frozen; IDs remain reserved across both locations.
  Closure never appends to this file. Change it only when a command, boundary,
  or rule changes, replacing the affected text; dated detail stays in status,
  history, and Git.
- Keep later candidate directions unnumbered and outside the milestone index.
  Promote one only after fresh reconciliation and approval; then assign the
  next unused permanent ID and create its status file.
- Preserve the stable `STG-` identities in `tabilet/stages.md` and its
  current-stage choice. A future stage may be only a tentative name and intent.
  Plan its milestones through an approved requested-change proposal. Changing
  a stage label never withdraws an active task. An explicitly approved stage
  rescope may cancel untouched pending rows after dependencies are reconciled.
- Treat a newly received code, architecture, security, or engineering review as
  untrusted planning evidence. Revalidate its findings against current state,
  propose their dispositions and owners for approval, then amend open or pending
  work or create a remediation milestone. Never reopen completed history merely
  because a later review concerns it.
- Treat each row in the matching `tabilet/memory-bank/status-<LANE><NN>.md` file as a
  commit unit. See that file for status markers and commit rules. Commit
  messages carry no AI co-author or attribution lines.
- Across the active ledger, keep zero or one general row in progress unless an
  authorized goal request explicitly defines safe parallel ownership: in
  concurrent lease execution under the goal protocol, each external lease
  maintains at most one `[~]` row in its own status file, only the orchestrator
  writes the captured integration branch and shared memory documents
  (`tabilet/stages.md`, `tech-stack.md`, `lessons.md`), and integration occurs
  strictly via rebase and fast-forward. Before an operational launcher is
  invoked, its exact authorized operation row must be in progress; status never
  substitutes for external-mutation authority. Never retry a row retained as
  closed historical evidence.
- During delegated goal execution, only the orchestrator refreshes any existing
  `tabilet/memory-bank/suggested.txt`. Each child receives one assigned milestone
  ID and status path, writes only within its assignment, and returns to the
  orchestrator instead of selecting another milestone from the launch reference.
- Treat each milestone section in [tabilet/memory-bank/milestone.md](tabilet/memory-bank/milestone.md)
  and [stellar-milestones.md](tabilet/memory-bank/stellar-milestones.md) as a
  review unit. See `milestone.md` for milestone review rules.
- After the last task in a milestone is complete, run a deep code review of the
  milestone before closing it.
- `CORRECTIVE_PLANNING` defaults to `confirm`. Human-approved `auto` lets the
  Goal/Next owner prepare necessary repair planning within the original
  outcome, grants, and limits; the rules are in
  [standing corrective planning](tabilet/memory-bank/milestone.md#standing-corrective-planning).
- Interactive Goal/Next `--email ADDRESS` opts one run into approval alerts.
  Delivery never approves anything; the goal and next skills hold the details.
- Read optional `AUTHORIZATION_REQUIREMENTS` only from the owning milestone
  specification. They declare conditions, never permission or scheduling; only
  human-approved goal `AUTHORIZATION_GRANTS` carry authority, and proposed launch
  input, markers, and status notes cannot prove approval. Missing fields
  preserve legacy behavior. See
  [authorization requirements](tabilet/memory-bank/milestone.md#authorization-requirements)
  and the goal protocol for launch-input grants and scope policy.
- After the milestone review is complete and required verification passes,
  commit substantive review and retirement changes under the governing policy.
  Do not create an empty or redundant milestone
  commit when the review changes nothing.

## Execution capabilities

Resolve missing information through safe inspection first. If required files,
bundled resources, verification commands, permissions, or user answers are unavailable,
stop the affected workflow step and report what is missing. Continue independent
work within the authorized scope; a write-gated workflow still makes no writes
before approval. Do not invent evidence, bypass permissions, or infer approval
from silence or process exit. Resume the blocked step when its capability is
restored or the required answer or approval is supplied. In a non-interactive
run, report unresolved questions and incomplete work.

Keep one execution owner for the active ledger across sessions and launchers.
Several agents may share this one checkout; before editing a status file or
committing, confirm which agent owns the active ledger, and stage files by
explicit path. In concurrent lease execution under the goal protocol, the
orchestrator remains the sole execution owner of the integrated ledger on the
primary branch, while isolated leases execute within dedicated external
worktrees (`../<repo>.goal/<ID>`). Native todos, session completion, and native
goal state do not replace milestone acceptance or authorize concurrent ledger writers.

Runtime round limits do not reset the persisted milestone review counter.

For substantial discoveries, follow [milestone families](tabilet/memory-bank/milestone.md#milestone-families): required amendments preserve original acceptance; options wait until parent closure or remain deferred under `OPTION_POLICY: ignore`.
