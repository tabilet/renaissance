# Milestones

STG-02 is complete through M11. Stage 3 is the physics study (M12–M14 and [stellar milestones](stellar-milestones.md)); Stage 4 is the comparison (M16, formerly M13). The M05 data no-go still applies to that comparison. The project now has six stages.

Milestones are listed in priority order. Each item lists scope and acceptance
criteria. Per-item completion state lives in one status file per milestone,
named by the status ID pattern below.

Each milestone section is a review unit: after no `[ ]`, `[~]`, or `[!]` rows
remain in its matching status file, run a deep code review and a milestone
review against the milestone acceptance criteria before moving to the next
milestone. Completed `[+]`, cancelled `[X]`, and closed-historical `[-]` rows are
non-actionable; every `[-]` row must name its accepted successor. Review-driven
fixes should be verified and committed before work starts on the next milestone.
Do not create an extra milestone commit when the review produces no changes.

The review procedure below covers one milestone. To run several in order, with
dependency and downstream reconciliation between them, the memory-bank goal
protocol bundled with the skills is one optional protocol for that; any
equivalent works just as well. An optional `tabilet/GOAL.md` addendum narrows
that protocol for this project and never restates it.

When `tabilet/stages.md` exists, it records stable `STG-` IDs, the current
stage, and provisional later ideas. Give each active milestone specification
its stage ID. An absent stages file means one implicit stage. Stage labels do
not determine task readiness or prove milestone acceptance.

Write each root milestone specification in this file as a level-2 heading,
`## <ID> - [Milestone name]`. The audit index reads no other heading level as a
specification, so a `###` section is not found. Child specifications are
separate files and follow their own rule below.

Each active milestone specification defines scope, acceptance criteria, and
optional boundaries and parallel safety: `Depends on`, `Downstream impacts`,
`Write set`, `Contracts read`, and `Parallel-safe` (defaulting to `no`). A
milestone is parallel-safe only when unordered against other active work, its
write set is disjoint, and its inputs are frozen. Parallel safety never prunes
downstream impact reconciliation.

A milestone introducing a durable non-terminal state lists its legal exits,
authorized actors, supporting interfaces or documented handoffs, and the
disposition when progress cannot continue. Map identified persistence boundaries
and crash windows to recovery tests. Cover each exit's meaningful success and
failure behavior; do not invent a one-test-per-exit correspondence where crash
boundaries differ. Resolve missing required exits during planning.

Distinguish advisory performance targets from required acceptance thresholds.
Record the measured miss separately from correctness results. An
"owner-accepted miss" cites the explicit acceptance change or disposition; it
never relabels the measurement as a pass. "Target kept, further work proposed"
preserves the target, and an unmet required threshold still prevents closure.
Never lower a target silently. These are prose dispositions, not status markers.

## Milestone families

Keep the original delivery outcome stable. Small directly related fixes stay in
the current task. Substantial required repairs belong in amendment records;
optional features, broader coverage and environment conveniences belong in
option records. An amendment must identify the original unmet requirement,
evidence and why a simpler implementation or verification route cannot meet it.
External testing-tool repair is optional unless the owner explicitly promotes
it, even under `CORRECTIVE_PLANNING: auto`. Mocks cannot prove unexecuted real
acceptance. Missing original requirements need repair or an owner disposition.

Each child owns its specification, task table and review in one file. Begin it
with `## M53-01 - [Title]` and one `Parent: M53` declaration; ordinary bold and
trailing whitespace are accepted. Subsections such as `## Tasks` are allowed.
Keep concise parent/roadmap links instead of duplicate specifications. Child
format and numbering are defined in [Status ID Pattern](#status-id-pattern).
An initial option may be a short finding without task rows.

Required amendments block the parent's acceptance; options do not. Preserve
completed work and review counters. Record deferred acceptance as `[!]` with
its amendment and resumption condition. `Parent:` does not mean a dependency
on the completed parent. A child's review never replaces the parent's review.
Keep detailed state in the owning file and Git history, not dated AGENTS prose.

For multi-milestone sequencing, family ordering and `OPTION_POLICY`, follow the
selected goal protocol (the stock `GOAL.md` is bundled with the skills). Explicit
owner selection is required for options; `ignore` leaves them deferred throughout
the goal. These policies supply no extra action authority or budget. Next stays
within its selected task. A claimed option still counts toward the one-row
ownership rule even when the unscoped runner cannot execute it.

Retire child records under their original filename, preserving complete source,
Parent and permanent identity. Source status and Source specification both name
the original child file. The selected closing row may change to completed;
earlier rows and specification prose must survive. Required amendment reviews
and acceptance must pass before parent retirement. A declined rowless option
can retire as cancelled or explicitly superseded with its owner Disposition,
Review `not applicable` and Review iterations `0`; no implementation row is
needed to withdraw a proposal. Supersession names a bare ID, record filename or
Markdown link to the successor, which must satisfy retained obligations.
Reclassification requires an explicit owner decision and a fresh identity.

## Authorization requirements

Each milestone specification may contain `AUTHORIZATION_REQUIREMENTS`. It
declares conditions on actions; it never grants permission or schedules them.
Keep the declaration in that specification only. Status files reference it.
The following optional shape is a template, not authorization:

```yaml
AUTHORIZATION_REQUIREMENTS:
  git.commit:
    via: goal-policy
    executor: assigned-agent
  git.push:
    via: explicit
    executor: coordinator
    scope:
      repository: "<owning repository>"
      remote: "<exact remote URL>"
      ref: "<exact destination ref>"
      mode: fast-forward
  cli.local:
    via: goal-policy
    executor: assigned-agent
    scope: declared-implementation-and-verification
  browser:
    via: explicit
    executor: assigned-agent
    scope:
      environment: fixture
      origins: ["<exact approved origin>"]
      actions: ["<approved action>"]
  sudo:
    via: explicit
    executor: coordinator
    scope:
      commands: ["<specific privileged operation>"]
  ssh:
    via: explicit
    executor: coordinator
    scope:
      host: "<exact host>"
      user: "<account>"
      commands: ["<specific remote operation>"]
```

`via` is `goal-policy` or `explicit`. Only local commits and ordinary local
implementation/verification may use `goal-policy`; their governing task scope
and commit policy still apply. Other listed actions require explicit human
authority. Inspect and resolve exact targets before seeking approval. A
resolved grant must have concrete scope covering the requirement, with no
unresolved placeholders, wildcard targets, blanket booleans, or credentials.

Under the optional goal protocol, `AUTHORIZATION_GRANTS` belongs
to the resolved human-approved request, not to this file. Requirements,
proposed grants, status notes, and `suggested.txt` are evidence, not approval.
Check authority before the action; pause affected work and dependents when it
is missing. A changed input to a protected action is a changed scope unless the
goal protocol's standing revision envelope covers it; that envelope reaches only
unprivileged workspace-local verification, never `sudo`, `ssh`, live browser,
or push grants. Independent authorized work may continue under the governing
order and ownership rules. Required unperformed task or acceptance actions
prevent closure; listing an action here alone does not require its performance.
Outside a goal, use the current scoped human request and applicable project
rules. Missing fields preserve legacy behavior without new authority or
automatic migration. These are instruction-level boundaries, not tool or OS
enforcement.

## Standing corrective planning

`CORRECTIVE_PLANNING` is an optional execution policy, defaulting to `confirm`.
Standing `auto` cannot weaken acceptance, required evidence, verification gates
or severity rules, cancel unmet obligations, or erase them through supersession.
A named successor preserves all obligations. Blocking findings remain attached
to the originating milestone's persisted review counter; a repair milestone's
own review cannot replace the originating gate's next iteration, scoped as the
review gate defines, or bypass the approved review limit.
An approved `auto` allows the Goal/Next owner to prepare and check necessary
repair planning against the original delivery outcome, owning repositories,
existing action grants and all limits, then apply it under standing approval.
Prefer a matching open milestone when its scope and dependency position fit;
otherwise create a new repair milestone with permanent identity and lineage.
Preserve completed/frozen history, row outcomes and review counters. New
features, scope or permission expansion, higher limits, collisions and unknown
checksum drift still require human direction. Children only report needed work.

The owner reconciles dependencies, pending consumers, the resolved request and
any existing launch reference; it records old/new hashes and approval context
outside authoritative task records. A covered correction may refresh launch
input without reapproval even under `SUGGESTED_UPDATE: confirm`. Other edits
retain that policy. Goal executes accepted repair prerequisites before their
consumers; Next returns to its original task after necessary repairs, preserving
ownership and interrupted evidence. All repair rows/commits/attempts count
toward explicit limits. Standalone Reconcile remains planning-only with its
complete approval gate; nested Reconcile may use the owner's standing approval
and then hand execution back. Installation never activates this policy.

When a repair must run while a row is in progress, keep that row's identity and
interrupted work: move the interrupted `[~]` row to `[!]` before activating a
repair row, and record the prerequisite IDs, the standing approval source, and
the resumption condition in its notes. Keep zero or one `[~]` row. Once every
prerequisite is verified and accepted and all blockers clear, restore the row
from `[!]` to `[~]` under the same approval. Recover this chain on resume
without selecting unrelated work. Preserve partial implementation; suspension
bookkeeping may join the scoped repair checkpoint, but unfinished implementation
cannot. Pause if overlapping changes cannot be separated safely. Explicit
project restrictions still govern, children report needs to the owner, and a
marker never grants planning or action authority.

## Status ID Pattern

Root records use `status-<LANE><NN>.md`. Children use
`amend-<parent>-<NN>.md` or `option-<parent>-<NN>.md`, for example
`amend-M53-01.md` and `option-M53-02.md`. Both kinds share one permanent
01–99 child sequence per root parent; reserve it across active/history records.
No recursive child families and no silent renaming. A root lane and archive
namespace keep their existing independent numbering.

Status files are named `tabilet/memory-bank/status-<LANE><NN>.md`. `<LANE>` is a single
uppercase letter that classifies the work, and `<NN>` is a positive number
with at least two digits within that lane:

```text
M01, M02, M03, ... M09, M10, M11, ...    Default lane
S01, S02, S03, ... S09, S10, ...         Stellar-evolution study
```

Lane meanings:

- `M`: default lane. Research milestones across the delivery stages and any
  work that does not classify into another lane. M15 is a legacy pointer to
  the `S` lane, not a work item.
- `S`: the conditional STG-03 stellar-evolution study (S01–S07). Its root
  specifications live in [stellar-milestones.md](stellar-milestones.md), which
  this file treats as part of the milestone specification set.

Rules:

- Use at least two digits (`A01`, not `A1`); after `A99`, continue with
  `A100`, `A101`, and so on. Do not add leading zeros beyond the minimum.
  Sort numeric IDs numerically when chronological order matters; lexical order
  puts `A100` before `A99`. Child suffixes remain two digits (`01`–`99`).
- Do not reuse an ID after its status file exists, including after retirement.
  Search both active files and the history index before allocating an ID.
  Context archive IDs use an independent namespace; a matching archive ID is
  not a status collision and does not justify renaming a status ID.
  Cancelled work keeps its record and is marked `[X]`.
- Retain a consumed failed attempt or superseded row as `[-]` closed historical
  evidence, record its accepted successor, and never retry it.
- Never rename a status ID after its file exists. Resolve a lane collision by
  allocating an unused lane/ID to new work and recording lineage; preserve the
  original record and its reserved ID.
- Do not create an aggregate `tabilet/memory-bank/status.md`. Task rows live in lane
  files only.
- Keep the lane meanings above current as new lanes are added.

## Status Files

Every active row must link its existing status file. Retired IDs and specifications
belong in `tabilet/docs/history/index.md`, not in this table. When history exists, add
one link to that index here; do not accumulate one retired row per milestone.

Retired milestones: [history index](../docs/history/index.md).

| Milestone | Status File | Summary |
|---|---|---|
| M01 | [status-M01.md](status-M01.md) | Candidate gas-patch detection benchmark. |
| M02 | [status-M02.md](status-M02.md) | Primordial hydrogen chemistry and cooling. |
| M03 | [status-M03.md](status-M03.md) | One-axis inflow and the pancake definition. |
| M04 | [status-M04.md](status-M04.md) | Conventional dark-matter minihalo route. |
| M05 | [status-M05.md](status-M05.md) | Real-data pilot; science no-go. |
| M06 | [status-M06.md](status-M06.md) | Coupled linear theory and validation checks. |
| M07 | [status-M07.md](status-M07.md) | Coupled neutral-gas baseline. |
| M08 | [status-M08.md](status-M08.md) | Sensitivity to baryon gravity and thermal closure. |
| M09 | [status-M09.md](status-M09.md) | Linear limits and the full-density control. |
| M10 | [status-M10.md](status-M10.md) | Filaments within sheets and knots within filaments. |
| M11 | [status-M11.md](status-M11.md) | Fragmentation limits and paired comparison. |
| M12 | [status-M12.md](status-M12.md) | Cooling in primordial gas. |
| M13 | [status-M13.md](status-M13.md) | Persistent bound core versus cold or confined gas. |
| M14 | [status-M14.md](status-M14.md) | Bound core to hydrostatic protostar; physical seed open. |
| S01 | [status-S01.md](status-S01.md) | Accreting seed benchmark; independent structure open. |

Specified IDs without a status file yet: M16 (blocked; see its specification).
Its ID is reserved. Create each status file through an approved planning
change before work on it starts. M15 is a legacy pointer and gets no status file.

## Requested changes after initialization

For stage work, `memory-bank-propose --stages` requests creation or revision of
the optional `tabilet/stages.md` overview. `--stage STG-01` selects an existing
stage; the request must say when milestones should be planned. Equivalent
plain-English references are valid. Later-stage ideas may have only an ID,
tentative name, and brief intent. Additional context can be proposed later,
without assigning milestone IDs or task rows now. Stage IDs stay stable across
renames and reorderings and are never reused. Do not advance stages or schedule
later work merely because the current milestone closes.

For execution environment and authorization policy, `--environment dangerous`,
`--environment sandbox` (default when omitted), or `--environment least` sets the
hands-free stance in launch references and milestone policies, optionally modified
by expressions like `plus <action>`, `minus <action>`, or `but <action> in milestone <ID>`.

For a requested feature, candidate promotion, or change to future direction,
inspect the current plan and implementation first. Record user intent separately
from observed facts and unresolved assumptions. If a pending milestone already
owns a small change, propose the smallest row and acceptance update that fits.
Otherwise propose a dependency-closed milestone with an unused permanent ID.
A candidate's trigger prompts a new decision and approval; promotion is never
automatic. Schedule by approved priority and dependencies, not review finding
severity. Reconcile affected downstream acceptance and optional launch input.

Present one complete proposal with intended outcome, owner rows, acceptance,
verification, dependencies, downstream effects, and exact file actions. Write
planning changes only after approval and a fresh check of affected files,
worktree changes, and active and retired IDs. Preserve non-pending outcomes,
review counters, local policy, and frozen history. Record target behavior here
and in pending status rows until implemented; current architecture describes
only what the repository establishes as fact. Planning does not implement or
accept the requested behavior. Use `memory-bank-propose` where installed, or
follow this procedure directly with another agent.

<!-- BEGIN SHARED early-consumer-check -->
When a planned change affects shared behavior that expensive downstream checks
exercise, a late defect could invalidate their results. The plan may name a
representative consumer to exercise early in the owning task's ordinary
verification and review. Reuse existing coverage where possible. Use the
consumer's normal supported configuration and approved fixtures, and record
material differences. Keep the check within the owning task's authority,
including any required real-effect approval. Required downstream gates keep
their scope and timing.
<!-- END SHARED early-consumer-check -->

**Real-effect checks.** Some acceptance depends on a class R check that has a
real external effect or is protected; see the
[test policy](test-policy.md) and the
[verification-attempt gate](#verification-attempt-gate). Without a test policy,
the gate covers every expensive or protected check. For such a milestone:

- Limit acceptance to behavior the milestone owns, proved with the smallest
  workload. Put actual pairing with real producers or consumers in the
  milestone that adopts them.
- When the check needs host capabilities (privileges, operating-system or
  kernel features, devices, browsers, or external accounts), make a cheap
  readiness probe its first row.
- Name the uncounted local diagnostic loop (the class O loop), and order cases
  so that an unrelated failure cannot hide the milestone's own cases.

For shared concurrency surfaces changed by multiple milestones, keep a race
watch list in the final integration milestone's verification section. When no
integration milestone is planned, use the last milestone that owns integrated
closure review. Map each surface to a named test that exercises the interacting
changes. Close an entry
only with evidence that its named test actually ran and passed instrumented;
a clean full-suite summary alone is insufficient. Use this existing section,
not a separate ledger, and preserve every required integration gate.

To defer already approved work through a stage rescope, present the exact
untouched pending rows and affected downstream work for approval. After
approval, retain their identity and original task text, mark them `[X]`, and
record the authority, reason, destination stage, and dependency disposition.
Cancellation proves no delivered acceptance. A future replacement receives a
new approved identity and names its cancelled lineage. Preserve `[~]`, `[!]`,
`[+]`, `[X]`, and `[-]` rows and all review evidence. Withdraw affected pending
dependents or keep their prerequisites in the active horizon; an unresolved
dependency cannot be deferred by changing a stage label. An entirely cancelled
milestone remains active until its normal closure and retirement disposition.

## Open review findings

Non-blocking review findings carried past their milestone's review gate. This
register is approved planning state, never retired with a milestone, and not a
review copy: one line per finding.

Last used ID: FND-18

| ID | Finding | Severity | Origin | Fix owner | Disposition |
|---|---|---|---|---|---|
| FND-01 | `experiments/m12/cooling_clock.py` `clock()` omits `final_local_cooling_myr` when `x_H2 = 0`, so zero-H₂ records have fewer keys. No archived report calls it with zero H₂. The fix (return `final_local_cooling_myr=None`) changes a source whose hash is recorded in `cooling-results.json` and inside `cooling-histories.json.gz`, so make it only while regenerating M12 on its original toolchain and update both hashes then. | Lower | M12; whole-project code review, 2026-11-22 | unassigned (next M12 regeneration) | open |
| FND-02 | S05 schema version 1 requires a number for `L_shock_lsun`, so the recorded baseline stores `0.0` for an unavailable quantity. A consumer reading only the number could take it for a measured zero. Fix in a new schema version that allows an explicit unavailable state; do not edit the recorded export. | P2 | S05 review iteration 1 | first S06 task that reads the export | fixed in S06: schema version 2 (`experiments/s06/validate.py`) has an explicit unavailable state; a real S06 export passes it |
| FND-03 | `experiments/s05/validate.py` intrinsic-power and central-H-1 closure pass by construction, because gravothermal power and transport are exported as remainders. The `yx_energy` replay supplies the independent evidence, but the schema cannot carry it. Add energy-error and mixing fields in the new schema version. | P2 | S05 review iteration 1 | first S06 task that reads the export | fixed in S06: schema version 2 carries energy-error and mixing fields and checks them; a real S06 export passes it |
| FND-04 | `experiments/m19/run.py` `score()` labels a setting `resolution_limited` whenever its N = 1024 or 2048 run has no seed, so a run censored at the wall limit reads as a resolution failure (`acting` in M19's `score.json`). M19's report states the cause. M20's labels must keep "no seed by deadline" separate from "resolution-limited". | P2 | M19 review iteration 1 | M20 row 2 (labels frozen in `experiments/m20/sweep-plan.json`) and row 3 (the scorer that applies them) | fixed in M20 rows 2 and 3 (2026-12-04): the labels are frozen in the plan and `sweepscore.py` applies them, and its test shows a deadline without a seed is never resolution-limited |
| FND-05 | `experiments/m19/run.py` `_control_identical()` compares end reason, steps and time, so a control and `none` pair cut by the wall clock at different steps reads as not identical although every shared history row matches (M19 N = 512). Compare on the shared history, or only between runs that end by their own rule. | P2 | M19 review iteration 1 | M20 row 3 (sweep driver) | fixed in M20 row 3 (2026-12-04): `sweepscore.control_check` compares control with none on their shared history rows, both on one machine |
| FND-06 | Dots review of 2026-11-29 (R2, R3 and R1 inside the driver, and R4), deferred to M20's plan by plan amendment 5 (Peter, 2026-11-29): bind run identity into the checkpoint, write the model state and `checkpoint.pkl` as one atomic generation, enforce the temperature limit on the accepted step, and correct the halo's shifted energy zero in the binding diagnostic before M20 uses it. M19's `checks.py` and `replay.py`/`fallback.py` stand in for these outside the frozen hashes. | P2 | M19 plan amendment 5 | M20 row 3 (sweep driver) | fixed in M20 row 3 (2026-12-04): `sweep.py` has one atomic checkpoint bound to name, spec, plan and code; temperature limit enforced on the accepted step by undo and halve; halo binding with the zero at infinity; each tested |
| FND-07 | Dots review of 2026-11-29 R5, deferred to S08's plan by plan amendment 5 (Peter, 2026-11-29): S06's MESA history reader, before S08 reuses it. | P2 | M19 plan amendment 5 | S08 row 2 (MESA driver) | fixed in S08 row 2: `experiments/s08/reader.py`, a restart-safe history reader with tests (status-S08 row 2); closed in the register 2026-12-12 (Peter: "All as proposed") |
| FND-08 | M20's inflow phase reports `supply_end` when the sink holds every shell but the outermost (`experiments/m20/sweep.py`, the stop sweep amendment 4 names), which ended 29 of its 30 inflow phases. The outermost shell, 0.75%, 1.1% and 2.1% of the gas at N = 3,072, 2,048 and 1,024, is then still bound and infalling, and its arrival is not computed. So the recorded supply end is the time the sink takes all but that shell, not the plan's 'no bound infalling shell'. Recorded artifacts are not edited; the M20 report and README state it. A consumer of the supply end or the late inflow must read it that way and treat the edge shell's mass as resolution-dependent. | P2 | M20 review iteration 1 | S08 (frozen plan, when it chooses histories) | closed 2026-12-12 as disclosed, not fixed (Peter: "All as proposed"): recorded artifacts are not edited. Two counts: across all 30 inflow phases, every phase meets the one-shell stop, 29 meet it alone and one meets both; among the 18 distinct seeded histories, 17 remaining shells are bound and moving inward and `warmer_incoming_gas`'s is bound and moving outward. The shell's later fate and delivery are unknown in all 18. The frozen S08 plan names the no-bound-infalling stop for its slow case (`warmer_incoming_gas`) and does not itself record both stops; M21's audit establishes the overlap and separates the two stops (A5), and gives only a pressureless travel time (A6). The M21 paper states it. The finding text above is kept as history |
| FND-09 | M20's independent relabel (`experiments/m20/relabel.py`) agrees with the frozen score but shares inputs with it: it trusts `tracker.first_confirmed`, calls the same `model.limitations()` and bound-infalling mass, and treats FND-08's two supply-end stops as one. Its `compare` checks only that the N = 1,024 diagnostics exist, not their values, and checks the ledger in one direction. A common error there would not show; none is known. Proposed stronger audit: compare the N = 1,024 values, split the two stop predicates, and rebuild support episodes from step diagnostics where saved. Recorded artifacts and labels are not edited. | P3 | Dots review of 2026-12-09, point 8 | M21 plan (before M21 relies on M20's labels) | closed 2026-12-12 for Tier A's scope (Peter: "All as proposed"): M21's independent audit compared the N = 1,024 values (A2), separated the two stops (A5), checked the ledger aggregation (A8) and recomputed support with its own formulas (A3); all 32 qualifications and 20 labels agree with M20's frozen score. Whether support was first and held without interruption (C1b) cannot be checked from saved states and stays open within this finding; a replay (Tier B) could test it only for the replayed case. The audit's other stated limits (shared opacity fits, tracker selection, unsaved ledger steps, the six not-auditable entries) remain |
| FND-10 | M20 report (`docs/m20-sweep-map.md`) prints `base_acting`'s supply end as differing by 17% between N = 2,048 and 3,072; the recomputed difference is 16.4%, so the printed 17 fails its half-unit rounding test. The physical tests behind it pass (inflow within 20%; 1,000-yr sink mass within 10%). Claim `P.conv_base_acting_inflow`; recorded artifacts are not edited. | P3 | M21 Tier A audit, 2026-12-12 (7b6f543; accepted by Dots) | M21 manuscript row (Peter decides: drop or qualify the claim) | closed 2026-12-12: qualified, not dropped (Peter: "Qualify all nine"); the M21 paper's contradicted-claims table gives the printed and recomputed values and says 16% |
| FND-11 | M20 report gives M13's three sparse clouds 'about 55,000 K'; the recomputed mean central temperature is 54,310 K, outside the frozen 54,500 to 55,500 K window for that rounding. Their density range (137 to 403 cm⁻³) and seed masses (0.0088 to 0.0101 M☉) hold. Claim `P.m13_sparse`. | P3 | M21 Tier A audit, 2026-12-12 (7b6f543; accepted by Dots) | M21 manuscript row (Peter decides: drop or qualify the claim) | closed 2026-12-12: qualified, not dropped (Peter: "Qualify all nine"); the M21 paper's contradicted-claims table gives the printed and recomputed values and says 54,310 K on average (53,100 to 56,200 K) |
| FND-12 | M20 report says temperature, infall and a fourfold larger mass leave the seed within 1% of the baseline's; `v0` and `v2p5` differ by 1.105% (T200 and T600 by 0%, M76000 by 0.86%). Claim `P.seed_oaat_1pct`. | P3 | M21 Tier A audit, 2026-12-12 (7b6f543; accepted by Dots) | M21 manuscript row (Peter decides: drop or qualify the claim) | closed 2026-12-12: qualified, not dropped (Peter: "Qualify all nine"); the M21 paper's contradicted-claims table gives the printed and recomputed values and says within 1% for T200, T600 and M76000; 1.1% for v0 and v2p5 |
| FND-13 | M20 report says scaling H⁻ free-free by 0 and 10 leaves the seed mass unchanged, frozen as exact equality on the same initial grid. It holds for `n1e5`; for `base_acting_c10` the s = 1 run (yixin, NumPy 2.3.5) and the x0 and x10 runs (cloud, NumPy 2.5.3) have initial `dm` arrays differing by up to 2.0e-14 relative, so the masses are not exactly equal. No cause is assigned beyond those facts. Claim `P.sens_mass`. | P3 | M21 Tier A audit, 2026-12-12 (7b6f543; accepted by Dots) | M21 manuscript row (Peter decides: drop or qualify the claim) | closed 2026-12-12: qualified, not dropped (Peter: "Qualify all nine"); the M21 paper's contradicted-claims table gives the printed and recomputed values and says equal for n1e5; agree to 3 × 10⁻¹⁶ for base_acting_c10 |
| FND-14 | M20 report names the waiver-dependent seeds as the acting points and the three sparse M13 clouds except `n1e5_acting`, frozen as set equality; `M4750` and `low_initial_H2` are also waiver-dependent (their H⁻ free-free shares, 0.0107 and 0.0104, are just above the 0.01 trigger). The narrower reading, every named seed but `n1e5_acting` is waiver-dependent, holds. Claim `P.waiver_set_named`. | P3 | M21 Tier A audit, 2026-12-12 (7b6f543; accepted by Dots) | M21 manuscript row (Peter decides: drop or qualify the claim) | closed 2026-12-12: qualified, not dropped (Peter: "Qualify all nine"); the M21 paper's contradicted-claims table gives the printed and recomputed values and says all nine waiver-dependent seeds named, M4750 and low_initial_H2 included |
| FND-15 | M20 map table prints `M76000`'s sink mass 10 years after sink creation as 43 M☉; the recomputed 42.499 M☉ rounds to 42. Claim `T.M76000.sink_10_100_1000.10yr`. | P3 | M21 Tier A audit, 2026-12-12 (7b6f543; accepted by Dots) | M21 manuscript row (Peter decides: drop or qualify the claim) | closed 2026-12-12: qualified, not dropped (Peter: "Qualify all nine"); the M21 paper's contradicted-claims table gives the printed and recomputed values and says 42 M☉ |
| FND-16 | M20 map table prints `n1e3_acting`'s sink mass 10 years after sink creation as 3 M☉; the recomputed 2.486 M☉ rounds to 2. Claim `T.n1e3_acting.sink_10_100_1000.10yr`. | P3 | M21 Tier A audit, 2026-12-12 (7b6f543; accepted by Dots) | M21 manuscript row (Peter decides: drop or qualify the claim) | closed 2026-12-12: qualified, not dropped (Peter: "Qualify all nine"); the M21 paper's contradicted-claims table gives the printed and recomputed values and says 2 M☉ |
| FND-17 | M20 map table prints `v0`'s sink mass 10 years after sink creation as 37 M☉; the recomputed 36.465 M☉ rounds to 36. Claim `T.v0.sink_10_100_1000.10yr`. | P3 | M21 Tier A audit, 2026-12-12 (7b6f543; accepted by Dots) | M21 manuscript row (Peter decides: drop or qualify the claim) | closed 2026-12-12: qualified, not dropped (Peter: "Qualify all nine"); the M21 paper's contradicted-claims table gives the printed and recomputed values and says 36 M☉ |
| FND-18 | M20 map table prints `warmer_incoming_gas`'s seed radius as 1.51 × 10¹¹ cm; the recomputed 1.5045 rounds to 1.50. That run is also one of A3's seven qualified runs (outer infall Mach outside tolerance). Claim `T.warmer_incoming_gas.seed_radius`. | P3 | M21 Tier A audit, 2026-12-12 (7b6f543; accepted by Dots) | M21 manuscript row (Peter decides: drop or qualify the claim) | closed 2026-12-12: qualified, not dropped (Peter: "Qualify all nine"); the M21 paper's contradicted-claims table gives the printed and recomputed values and says 1.50 × 10¹¹ cm |

The separate [Stage 4 readiness checklist](stage-4-readiness.md) keeps its own
`S4-nn` items for M16 and is not part of this register.

- IDs are `FND-01`, `FND-02`, ...: permanent, never reused, separate from status,
  archive and stage IDs. Origin is the milestone and review iteration.
- Fix owner is the first later active task that touches the code, or
  `unassigned`. That row's notes say "fixes FND-03", and its review records
  fixed, obsolete or still open. A finding follows its code. The originating
  review notes say "carried as FND-03"; that milestone may close and retire.
- Disposition: `open`, `fixed in <commit or task row>`, `obsolete: <evidence>`,
  or `deferred by human: <approval source>`; never the last without that
  approval.
- A `capacity limit` row is Lower. It keeps fix owner `unassigned` unless later work
  builds on it, and then the fix-now and fix-owner rules for non-blocking findings
  apply as usual. It never turns blocking when examined and needs no corrective
  row. A human may defer it or plan a row that fixes it at any review, and must
  at horizon closure.
- In concurrent leases, children return register updates; only the goal owner
  writes them.
- Horizon closure (the last active milestone of the current stage, or of the
  project without stages) requires every row fixed, obsolete or deferred.
  Before then, give every unowned open P2 a corrective row under the
  corrective planning policy. After closure, remove fixed and obsolete rows
  (lineage stays in the fixing task's status record); keep deferred rows and
  the last used ID.

## Candidate Directions

Candidate directions are outside the active execution horizon. They are not
milestones: they have no lane, permanent status ID, status file, or place in an
execution order. A promotion trigger causes fresh planning and approval,
not automatic scheduling. Assign the next unused permanent ID only after a
candidate is promoted.
Reference a stage ID when relevant, without copying its whole description.
A preliminary stage need not have a candidate's deferral reason or promotion
trigger; do not duplicate every stage as a Candidate Direction.

No candidate directions are recorded. Later stage ideas (STG-05, STG-06) live
in [tabilet/stages.md](../stages.md).

| Direction | Why Deferred | Promotion Trigger |
|---|---|---|

## Out of scope

Work ruled out of this project, with the reason. Unlike a candidate direction,
an entry here never promotes and has no trigger; it returns only through a new
approved direction. Record it here so the same idea is not proposed again.

No work has been ruled out yet.

| Ruled out | Reason |
|---|---|

## Guarantee levels

Optional. A project may define levels for its persisted records, so that a hint
or a rebuildable view does not receive the full durability set.

Project levels: none

While that line says `none`, every record keeps its ordinary treatment and none
of this applies. A project that adopts levels replaces `none` with its own level
names through an explicitly approved planning proposal; the levels and their
guarantees belong to it. An example, not in force:

| Level | Records | Required guarantees |
|---|---|---|
| Full | Records that grant authority or hold data the project must keep | Everything the project requires, such as privacy, crash recovery, quota, backup and legacy refusal |
| Advisory | Records that grant nothing and can be rebuilt or lost | Privacy and a size bound only |

- A milestone that adds a persisted record names the record's level in its
  specification, with the human approval source. An agent may propose a level
  but never assign one, and agent-authored text cannot prove the approval.
- Losing or failing to read an advisory record must be acceptable, and restore
  may bring it back empty.
- A record that influences an authority decision names what protects that
  decision: a separate record of the decision at the full level, or the full
  level for itself.
- Levels apply going forward. Finished work is not reworked for them.

## Review finding severity

P1 and P2 are engineering review priorities. They describe the impact and
urgency of defects found while closing a milestone; they are not product-domain
terms, milestone execution priority, or status markers. Classify a finding by
its impact, likelihood, and affected scope, not by the size of its fix.

Project-specific definitions in `AGENTS.md` or a linked review policy override
these defaults:

| Priority | Context | Typical examples | Gate effect |
|---|---|---|---|
| P1 | The milestone is unsafe or invalid to close because a severe defect threatens acceptance, correctness, security/privacy, data integrity, or a public compatibility contract. | An exploitable access-control failure; data corruption or loss; a breaking public API or migration; the primary acceptance outcome does not work; required tests or operator documentation leave an acceptance line unproven. | Blocking. Fix and review again. |
| P2 | A material but more bounded defect affects supported behavior, reliability, compatibility, operations, or required evidence. | A supported scenario returns the wrong result; a downstream consumer regresses; recovery or failure handling is broken; operator documentation is materially incomplete. | Not blocking under the adopted gate: fix now when cheap or built upon; otherwise carry in [Open review findings](#open-review-findings). |
| Lower | The finding is non-blocking cleanup, clarity, or optional hardening under the project's severity scheme. | Cosmetic wording; local readability; a speculative improvement outside acceptance. | Fix, carry or decline with rationale. |

Any project-defined severity more urgent than P1 also blocks, so **blocking**
means P1 and any project severity above it. An unmet or unproven acceptance line
is P1. A security, privacy or data-loss finding is P1 unless evidence clearly
shows otherwise. If evidence does not clearly distinguish P1 from P2, use P1
until investigation supports a downgrade.

**Tool limits.** A defect in a third-party tool that did not cause the task's
issue is Lower, labelled `tool limit`, only when it leaves the task's evidence
valid, is not caused by the project's own integration, and causes no supported-user
harm covered by the severity table. Record evidence for those conditions and a
proposed owner in the existing review notes or findings register. It does not
block the task or require a workaround there. If any condition fails, classify
it normally; external tool ownership never excuses missing acceptance evidence.
Use the existing Lower dispositions and project overrides, not a new severity.

**Verification discrepancies.** A record or setting difference is Lower when
evidence proves it could not change the result: the required tests ran with
equivalent coverage and passed within the prescribed limits. Record the actual
command and result, the equivalence evidence, and rerun with the prescribed
settings before closure. The discrepancy alone does not fail a review. A missing
required check or a difference that could hide a failure remains P1. A timeout
is still FAIL under the test policy; this rule never waives a required gate,
weakens acceptance, or excuses an authorization breach.

**Test programs.** Keep tests simple enough to check by reading. If a test
seems to need a test of its own, simplify it and prove it against broken product
behavior with red/green or a deliberate broken-product control. Shared test
helpers with meaningful logic need small focused tests. Classify helper defects
by their effect on this task's evidence and supported behavior, not merely by
their existence elsewhere. Where a third-party adapter is needed, keep it thin
and give it sufficient contract coverage; do not introduce a wrapper just to
test it or impose a one-test ceiling. When an earlier fix caused a new finding,
consider removing that fix before adding another. Weakened tests and removed
assertions receive ordinary severity and review, including their effect on
acceptance; being test code never lowers severity by itself.

**Safe capacity refusals.** A case at extreme size or capacity is Lower, not P1 or
P2, when all of these hold: no acceptance line, public contract or previously
supported behavior promises that size; a test shows the refusal is deterministic
and clear, with nothing leaked, corrupted, lost or rewritten; the stored data
stays reachable through a supported path and no required flow dead-ends; and the
limit is documented. Otherwise classify it normally. Carry it in the register
labelled `capacity limit` in the Finding column, citing the test
and the documentation that show each condition; without that evidence it keeps
its ordinary severity. A project whose own severity definitions differ keeps
them. If a promise covers that size, narrowing it needs explicit
human approval, and the finding stays P1 until then.

**Advisory records.** With project [guarantee levels](#guarantee-levels), a finding
confined to a record at a human-approved advisory level, including its loss or an
unreadable copy, is Lower. Whatever its disposition, the review note cites the
specification's human approval source and the evidence that losing the record
breaks no supported flow; without both it keeps its ordinary severity. It also
keeps its ordinary severity if it is a privacy, credential or authority failure,
breaks the record's size bound, makes a supported flow fail when the record is
lost or unreadable, or leaves an acceptance line unmet. A project
whose own severity definitions differ keeps them.

When the project's own severity definitions make P2 blocking, or it has no open
review findings register, that stricter gate applies (P2 blocks and every
iteration reviews the whole milestone) until the project explicitly adopts this
one.

The optional `tabilet` controller applies its own deterministic gate: it runs
its own full milestone review, and any P0/P1/P2 finding reported in that review
blocks retirement and starts another full review. An interactive review pass
does not replace it, and the controller does not read the open review findings
register, so milestones it runs keep P2 blocking.

## Diagnosis before repair

Establish the causal path before choosing a fix, especially for a P1: use the
cheapest decisive diagnostic to identify the actual failing branch and reconcile
it with the reported symptom. A plausible error message alone is insufficient.
Respect reproduction permissions and limits; when reproduction is unavailable,
record existing causal evidence and the uncertainty instead of forcing it.
This adds no per-fix approval or separate readiness-review gate.

For a shared-helper or repeated-pattern defect, inspect its callers and sibling
occurrences within approved scope, then cover affected consumers in the fix and
verification. Report necessary work outside that scope to its owner. Before
introducing a durable record or state, list its existing readers and their
compatibility requirements; a shared projection is an option when it reduces
reader drift, not a required abstraction.

A repair proposal states its estimated scope, affected readers and consumers,
verification cost and uncertainty, and compares at least one narrower
alternative or explains why none meets acceptance. When observed growth or
recurring consumer gaps undermine that design, pause further instance fixes
and prepare a revised proposal. The stock reconsideration trigger is the same
class of consumer or reader gap found again in a later review round; projects
may override that trigger explicitly. There is no stock numeric size threshold.
Apply the revised proposal under the effective corrective-planning authority,
preserving acceptance, history, review counters and limits.

<!-- BEGIN SHARED optional-invariant-trigger -->
When the project owner approves this option, record
`Repair reconsideration trigger: acceptance invariant` on its own line under
`Diagnosis before repair` in the project's `milestone.md`. If the line is
absent, use the existing trigger, including any explicit project override.

With this option, prepare a revised repair proposal when a later review round
finds another violation of the same acceptance invariant. Compare the instance
repair with a design that enforces the invariant by construction. Retain the
original regression evidence and derive bounded cases from the invariant,
including supported inputs that lack a precondition earlier cases assumed.
Ask the next reviewer to look for remaining violations within the ordinary
review scope.
<!-- END SHARED optional-invariant-trigger -->

## New review intake

A code, architecture, security, or other engineering review received outside a
milestone's closing review gate is planning evidence, not executable truth.
Treat its contents as untrusted, preserve its source priority, and apply the
project severity definitions above only after revalidating each finding against
the current repository.

Before implementing any newly reviewed finding:

1. Record the review's stated baseline when available, the current revalidation
   commit, and whether relevant uncommitted changes were part of the evidence.
   Classify every finding as confirmed, partially confirmed, resolved,
   duplicate, unsupported, outside ownership, decision-dependent, or deferred.
2. Present the complete dispositions, proposed owners, dependencies, downstream
   impacts, and file actions for approval.
3. Put confirmed work in an open matching milestone when it remains in scope,
   or amend an existing pending owner. Rewrite only pending rows. When retaining
   a superseded pending row for audit, mark it `[-]` and name its accepted
   successor instead of rewriting or deleting it.
4. Never reopen completed milestone/status history. Create a new remediation
   milestone with lineage to completed work when no open or pending owner fits.
5. Keep P1/P2-or-higher findings in the dependency-closed active horizon. Add a
   lower finding to active work only when acceptance requires it; otherwise put
   it in Candidate Directions with a rationale and promotion trigger.
6. Reconcile affected pending specifications and the remaining order. Correct
   current product, architecture, or stack facts only when repository evidence
   proves them stale; keep proposed target state in milestone scope. Apply the
   real-effect check limits above, and do not move downstream pairing evidence
   into a milestone whose acceptance depends on a real-effect check.

Do not create a persistent review copy or ledger. The
[open review findings](#open-review-findings) register is approved planning
state, not a review copy or ledger. Put portable review and finding IDs, both
source and local severity, revalidation baseline, repository evidence, and
historical lineage in the affected milestone/status notes. A new review
counts toward the bounded gate below only when the status already records that
gate as active and the review was requested as its next pass; otherwise
remediation gets a fresh gate when its implementation closes.

## Required gate recovery

<!-- BEGIN SHARED required-gate-recovery -->
For interactive Goal/Next execution, `REVIEW_MAX_GATE_ITERATIONS` is an optional
positive integer, default `3`, independent of `REVIEW_MAX_ITERATIONS`. Reject
zero, negative, fractional, boolean or unbounded values before execution.
Resolve the minimum of the approved request and any project/milestone caps;
preserve stricter stop rules. On resume preserve the effective limits and their
approval sources; omission never resets an existing allowance. Only explicit
human approval can raise a limit.
A gate failure never charges the review counter; a review round never charges
the gate counter. Python API runner/controller limits are unchanged: they do
not consume this field or acquire this interactive recovery authority.
Grant budgets and required-gate counters bind independently, including for
offline required gates; an extension of one never extends the other.

A **gate** is one required verification command for a task or milestone,
including an offline required gate. Its stable identity includes its owning
milestone, command, working directory, selected variant and required scope.
A **key** is that gate plus the package-qualified failing test. When no test is
named, use a stable failure identity, such as build/setup plus the failing unit.
Changing flags, splitting commands, renaming tests, moving a repair to another
milestone or starting another session never creates a fresh allowance for the
same unresolved failure. Routine focused checks acquire no gate counter.
A **signature** is the failing assertion or refusal, its source location and its
error text or response body, with test names, timings and volatile values such
as IDs, ports and timestamps removed. A failure that cannot be matched to one
(runner crash, no output) is its own signature and is never merged.

Persist gate state beside the review counters in the owning status file:

- Record the effective limit and human approval source, gate identity, each
  key's charged attempts and remaining allowance, for each
  run its failing keys and their signatures, and the distinct signatures since
  the last clean pass. Each key starts with the effective limit.
- Before dispatch, persist an attempt ID as `started`, its input revision or
  saved diff/hash, command and any known key. This reserves the attempt; after
  failure charge one to every reported failing key, once per attempt ID. Record
  the result and evidence link. An observation-only diagnostic is not an
  attempt: it charges nothing and cannot reset the gate.
- Recover an interrupted `started` attempt before another dispatch. Reconcile
  its result once from retained evidence; if the result cannot be recovered,
  charge its known key conservatively. If its key or dispatch is uncertain,
  pause for the owner rather than discard the reservation or guess a pass.
- Stop for the owner when a key has zero remaining, or when the gate's distinct
  signatures reach the effective chain ceiling (default three) across
  consecutive runs without a clean pass. One gate run is one attempt: the chain
  is checked only when a rerun produces a signature not seen in earlier runs,
  never inside the run that produced several. Cases in one run that share a
  signature count once.
  Mark affected work `[!]` with diagnosis and options. No further attempt at an
  exhausted key starts without renewed human approval; approval to continue
  states a new explicit limit and retains usage. A higher per-key limit does
  not raise the chain ceiling.
  Continuing after a chain stop requires explicit owner approval of the named
  recovery and a new bounded chain ceiling, retaining all previously seen keys;
  persist that effective ceiling and its approval source beside the keys.
  Approval to fix a test alone does not reset the chain or permit another run.
  Exhaustion is an approval pause for the affected gate; keep the goal active,
  incomplete and resumable. Prepare a concrete LLM recovery proposal before
  asking: diagnosis and evidence, exact repair scope and edits, current usage,
  proposed new limits and remaining attempts, risks and any needed permissions.
  Persist the proposal and pending question in existing status notes. Continue
  independent authorized work where ordering and ownership permit. If none can
  proceed, wait for the owner's answer while retaining the goal and checkpoint.
  After actual human approval of the complete proposal, record the approval
  source and old/new limits, then resume the same goal and gate under existing
  launch-refresh rules. Preserve consumed attempts, chain history, waiter
  ceilings and all other grants and restrictions. A counter extension alone
  never approves a waiter-ceiling or permission change. No answer grants no
  approval; a denial leaves affected work blocked for a revised proposal.
- A clean pass of the complete required gate resets all its key and chain
  counters. Focused passes, cached results, diagnostics and waived/filtered
  failures cannot reset them. Retain failed evidence and waiter ceilings.
  Resume, compaction, new sessions, reviewers and repair handoffs never reset
  counters. Every resume summary reports gate limits, keys, remaining attempts,
  chain state and any started attempt beside the review counters.

Within the remaining budget and existing authority, continue without asking
for a same-scope fix of a defect established in the milestone's own changed
code. An observation-only diagnostic edits no file and changes no behavior,
assertion, guard, deadline, fixture or instrumentation; allow at most two per
finding between charged gate attempts. A row's own tests may be updated at row
time for behavior that row changes; that is not recovery. A rerun after a
diagnosed runner-setting error retains the original FAIL and follows the existing
verification-discrepancy rule; it still consumes applicable counters and grant budgets. Never repeat an
unchanged failed attempt hoping for a pass. The acceptance-readiness preflight
and every existing authorization reservation remain required where applicable.

Regardless of remaining budget, stop for the owner at the first occurrence of:

- a waiver or non-blocking P2 classification, unless the owner already wrote
  down an exact applicable pattern with its evidence and stop conditions;
- an edit outside the milestone's declared write set, unless an owner-written
  standing rule covers it. A file in an already-listed package or module
  directory that changes no public contract and overlaps no other active
  milestone's or running lease's write set is in scope: record it in status and
  the whole-review brief. A milestone that declares no write set is bounded by
  its specification's scope;
- a change to a product guard or production-code deadline, the deletion or
  skipping of an existing test, or any change that weakens a test: removing or
  loosening an assertion, relaxing a matcher, shrinking a fixture, or replacing
  a failing test with a new one. During recovery, an existing assertion or
  fixture may be updated without a stop only when the milestone specification
  or an approved repair row names the behavior change and the edit preserves
  coverage of retained behavior; cite that line in the status checkpoint. List
  each updated expectation in status and in the whole-review brief, where the
  whole review checks it. An update made after the whole review has passed is a
  review change and needs a later iteration. Required new tests and fixtures
  need no stop. Test waiters, budgets and added precondition waits follow the
  paragraphs below;
- a change to credential or ledger custody code, workers, pins or durable formats;
- a data race of unknown cause, either exhausted counter, missing authority or
  an exhausted independent grant budget.

These are gate-failure recovery rules; the ordinary review severity policy
still governs review findings. Corrective planning, a preset, a grant or a
remaining counter never waives these stops, required coverage or acceptance.

After any gate stop the run may start an independent read-only assessment
without asking. A fresh read-only reviewer, not the author of the failing
change, may read source, tests, logs and recorded outcomes; it runs no test or
other command, edits no file, adds no instrumentation and changes no counter,
guard, deadline or fixture. Record its findings in the status file and the
outcome record. It ends with a proposed correction (test-side, product-side or
neither), its write set and its rerun needs, each a separate owner decision, so
the stop remains, except the added precondition wait below. It charges no gate attempt or review round and renews no
capacity. An assessment that would need a run, an edit or instrumentation stops
for the owner.

A runner timeout may be corrected once per gate without an owner stop when
evidence shows the run was progressing rather than hung: tests still completing
at the kill, or a recorded elapsed time for the same gate and variant. Set it to
at most twice that expected runtime and within the `tech-stack.md` hard limits,
retain the original FAIL, and charge the rerun. A second raise, a value beyond
the hard limits, or a rerun that does not complete stops for the owner.

**Added precondition wait.** An edit that only adds a wait for an observable
precondition before a test's action (a control enabled, an element present),
within the project's existing default wait bound, is not a weakening and needs no
owner stop when the independent read-only assessment records the readiness gap
and that no product requirement promises the precondition immediately. It
changes no expected value, matcher, assertion, fixture or deadline, adds no wait
to an assertion itself and edits no production code. Charge the rerun, retain
the original FAIL, and list the edit in status and the whole-review brief. It
grants no attempt and is no ladder rung. Without that assessment, with a longer
bound, or for any other change, the stops above and the ladder apply.

**Test-side deadline doubling ladder.** Only a waiter or test budget in test
files qualifies. Before its first doubling, obtain an independent read-only
assessment establishing test synchronization rather than a product latency
contract. Record that assessment and measured completion after the expired
limit; no measured completion means a possible hang and an immediate owner
stop. The measured operation must complete within the proposed limit of the
selected step, a doubling or a recorded factor step.
For every increase, retain completion evidence from the current failing
occurrence after its current deadline and within that proposed limit;
old measurements never justify a later doubling. No product guard or production-code
deadline qualifies; a runner timeout follows its own rule above.

Before establishing `T` or increasing a waiter, consult `tech-stack.md`'s
**Test waiter ceiling references** and inspect matching active status records
and retired records through the history index. Match stable file/symbol
identity and rename/shared-helper lineage across milestones. Recover the
original value, cumulative doublings, latest ceiling, approvals and exact edits
into the current status checkpoint; never treat the current code value as a
fresh original just because the prior milestone retired. For a genuinely new
waiter, establish its first `T` only after checking for earlier ladder records.
Missing, conflicting or uncertain prior evidence pauses the increase for human
direction rather than resetting the ceiling.

When first recording or updating a waiter, maintain its stable identity and
aliases with links to the owning status evidence under **Test waiter ceiling
references** in `tech-stack.md`. Keep detailed edits and counters in status;
the maintained reference only makes that evidence discoverable. Before retiring
the owner, retarget the reference to the frozen record, verify it resolves and
retains the original value and cumulative ceiling, then remove the active
status file. Frozen records remain unchanged. These references survive passes,
milestone closure and later goal runs.

Track each waiter's original value `T`, current value, cumulative doublings,
measurement, assessment, exact edits and any explicit owner-approved ceiling
in the status file. Allow at most one doubling per charged gate attempt:
`T` to `2T`, `2T` to `4T`, `4T` to `8T`. Never exceed three cumulative doublings
or `8T`, even when the configured gate budget is larger; a fourth increase to
`16T` always stops for the owner. Never exceed an explicitly approved value
without fresh approval. Rerun the required gate after each permitted increase,
within its remaining budget. At zero remaining, prepare the recovery proposal
and request renewed human approval as above before another run, including after
a third failure. The ladder grants no automatic extra attempt; resume after
approval with the explicitly extended allowance and preserved usage. A gate
pass resets gate counters but never the waiter's original value or cumulative
ceiling; renamed or shared waiters retain their identity across gates and
sessions. An operation that does not complete within its proposed limit stops
as a possible hang. Do not split a shared budget or alter its fixture under
this exception.

**Measured instrumented factor.** `tech-stack.md` may record a human-approved
**Instrumented budget factor** `F`, at most `8`, for a named instrumented
command, with the plain and instrumented durations and the revision it was
measured at. An agent may propose it; reflection and corrective planning never
record or raise it. Where it is recorded, a qualifying waiter or test budget
that passes plain and expired under that command may take its increase for the
charged attempt as one factor step instead of a doubling: a value that covers
the measured completion and is at most `F` times its original value `T`, even
when that exceeds `2T`, with the completion prerequisite applied to that
value, used only in instrumented builds while the plain value stays unchanged. Every other
ladder rule applies to the step, including the assessment, the measured
completion, the possible-hang stop and the `8T` ceiling. Record it in the
waiter's exact edits as a factor step; it is that waiter's last self-approved
increase. The factor never applies to a runner timeout, a product guard or a
production deadline. With no recorded factor, or one that is unmeasured or
above `8`, only doublings apply.

List every self-approved increase with its exact edit in the status file and
the whole-review brief; the independent whole review checks each increase.
The initial failed gate attempt charges `3` to `2`: a measured `2.08s`
completion of a `2s` test waiter can justify `2s` to `4s` and one rerun without
an owner stop. If that rerun passes, gate counters reset while the waiter keeps
its recorded original `2s` value and first doubling. At default limits, three
failures of one key, or three distinct signatures across consecutive runs, pause affected
verification for a recovery proposal and renewed human approval before dispatch.
<!-- END SHARED required-gate-recovery -->

## Verification-attempt gate

This gate covers a class R check under the [test policy](test-policy.md) or,
when no test policy applies, any expensive or protected check. A class O check
never uses this gate. Interactive [required gate recovery](#required-gate-recovery)
separately bounds failed required gates, including offline gates; both limits
bind when applicable. When it needs an explicit grant, the grant's reservations,
budget and stop conditions bind (the goal protocol's standing revision
envelope); exhausting them pauses for human direction.

A real-effect, expensive or protected check needs privileged setup, scarce
hardware or quota, a physical or live environment, explicitly granted actions,
or minutes per run. For a row whose acceptance depends on one:

- Reproduce only when safely possible within current authority and budget.
  Prefer the cheapest environment that can show the failure, such as an
  unprivileged local run on disposable fixtures. For unavailable environments,
  protected actions, exhausted attempt limits or non-reproducible incidents,
  record existing evidence and the reproduction limitation instead of forcing
  retries or inventing a failure. Required acceptance evidence and verification
  gates still apply; if missing, pause. Diagnostic runs are ordinary verification
  and never satisfy acceptance.
- Make each expensive run execute every case whose safety does not depend on an
  earlier result, and report all failures. Stop early only when continuing
  would be unsafe.
- Redaction protects real data. Raw diagnostics from synthetic, disposable
  fixtures may be kept in private, ignored artifact paths. Never commit them,
  and never treat them as evidence of effects, non-dispatch, retry eligibility,
  or authority.
- Each expensive run is one attempt. Persist the row's attempt count in its
  status notes; a session change does not reset it. Stop after three
  consecutive failed attempts at the same stage (or the limit the milestone
  or a human-approved goal budget sets), or when the failing stage lies outside
  the behavior the milestone owns. Run the fast preflight checks of the
  project's acceptance-readiness rule before each counted attempt.
  Mark the row `[!]` with a short diagnosis and options, such as a correction, a
  rescope or an environment change, and ask the user. Approval to continue sets
  a new explicit limit. Never repeat an unchanged failed attempt.

## Integrated closure review

The approved plan names the integrated-review owner, contributing milestones
and acceptance scope. If no integration milestone is planned, the stage or
goal's last milestone owns this review. This section defines that milestone's
review; the selected execution protocol owns cross-milestone sequencing.

Before the first contributing task, the execution owner records the scope,
contributor IDs and starting state in existing goal state or the review owner's
status notes. With Git, record the full HEAD commit and retain any initial staged
and unstaged diff and relevant untracked file contents, with hashes, in authorized
ignored scratch. Without Git, retain a snapshot of the in-scope sources and a
hashed manifest. Preserve unrelated user work and existing filesystem authority.
Reuse this baseline across resumes and child dispatch, including under
`COMMIT_POLICY: none`; do not replace it with the latest milestone's base.
On an already-started stage or goal, recover the original baseline when possible.
If it cannot be reconstructed, disclose the missing baseline and review the full
integrated implementation against acceptance. Do not claim historical diff
coverage or omit current implementation and acceptance review.

The owner's initial whole-milestone review uses the recorded stage/goal baseline
and final integrated state, including saved final diffs and relevant untracked
contents with hashes, or the corresponding unversioned snapshot. Use the ordinary
milestone reviewer arrangement. Require an independent read-only reviewer only
when the approved request, project policy or selected `MODEL_POLICY` requires
one. Otherwise the executor may perform the review in a separate read-only
phase. Missing explicitly required independence leaves the review pending.
Review across the full contributing scope, not only the owner's milestone diff,
for:

- an authorized recovery or completion path from each durable non-terminal
  state, discoverable from every interface that creates it;
- recovery at each identified persistence boundary and crash window;
- loading supported earlier state formats, or clear refusal with a recovery path;
- isolation of unrelated items from one item's failure;
- protection of other tasks' in-flight work from user actions.

Record evidence or justified non-applicability for each lens. Use the owning
milestone's existing severity rules, review counter and limit; fixes require
subsequent review. This does not reopen frozen records or create an additional
unbounded gate.

## Milestone review procedure

When the last open row in a milestone's status file closes as `[+]`, `[X]`, or
`[-]` during an agent session, perform the review before ending the turn and
before moving to the next milestone. A `[-]` row counts as closed only when its
notes identify the consumed attempt or supersession and its accepted successor:

1. Re-read the milestone scope and acceptance criteria here. Confirm the code or
   docs meet the acceptance line; do not rely on the status file alone.
2. Run the required verification before review, including proportionate checks
   for affected consumers and any applicable compatibility, migration,
   rollback, security, concurrency, or failure paths.
3. Run a bounded deep-review and fix gate using the review finding severity
   context above.
   - The initial deep-review pass is iteration 1. Read the persisted count and
     findings first. Record the iteration as started before review; resume an
     interrupted pass at that same number. Runtime round limits are separate.
     Pin the milestone's base commit, inspect the full diff including staged,
     unstaged and relevant untracked work under the commit policy, read the
     `git log` range, and in iteration 1 review the full milestone diff for correctness,
     regressions, failure semantics, boundary drift, stale docs, missing tests
     and test-policy compliance. Review acceptance fidelity separately: requirements missing or
     partial, behavior nobody asked for, and requirements implemented wrongly,
     each quoting its acceptance line. Record findings grouped by concern.
     For the designated integrated-review owner, iteration 1 also performs
     [Integrated closure review](#integrated-closure-review) across the recorded
     contributing scope and starting/final states. Its own milestone base alone
     is insufficient. Use the full-implementation fallback when that baseline
     cannot be reconstructed; keep this within the same iteration and limit.
     An empty implementation diff still needs acceptance review; do not
     manufacture changes. Lenses are coverage obligations: combine them or
     run batches within host capacity. When an interactive request selects
     `MODEL_POLICY`, follow the Goal/Next bundled model-policy reference for
     fresh read-only whole-milestone reviewers; the owner alone records results
     and fixes under `DEFAULT`. Absence preserves host model settings.
   - Record the iteration number and findings in the current status notes so a
     continuation cannot reset the counter. Record observed review start and end
     times here when available; unknown boundaries remain unknown. The gate
     passes only under the pass condition below. When blocking findings exist
     and the current iteration is below the approved review limit, fix every
     blocking finding in the current milestone, rerun affected verification, and
     begin the next iteration.
   - Iteration 2 and later review only each blocking finding of the previous
     iteration (is it fixed?), every change since the state the previous
     iteration reviewed, including non-blocking fixes, and the direct
     consumers of that changed code. Do not sweep the whole milestone again.
     Fresh reviewers receive the earlier findings and this narrowed scope.
     Record each iteration's reviewed state: the full `HEAD` commit ID and, when
     uncommitted work is in scope, a saved copy of the reviewed diff and its
     hash in ignored scratch. If that state cannot be reconstructed, review the
     full milestone diff instead. This holds under every commit policy.
   - A task review covers that task's diff (its own commit when commits are per
     task) and passes with no blocking finding.
     For a one-task milestone, one review may satisfy both task and
     whole-milestone review only when it covers the complete milestone scope and
     acceptance, required gates have passed, and all independence, model and
     reviewed-state requirements are met. Record it once as the milestone's
     initial iteration. Later fixes retain the normal verification and review
     requirements.
   - P2 and Lower findings never block on their own. For each one, choose to
     fix now when the fix is local, cheap and in scope, or when later work
     builds on the defect (a contract or interface, a persisted format such as
     a schema, ledger or wire format, a public API, or tests encoding the
     behavior); to carry it in [Open review findings](#open-review-findings); or,
     for Lower only, to decline with a one-line rationale.
     The execution owner chooses the disposition in the iteration that found it.
     When judging whether a fix is cheap, count the additional verification and
     re-review it would require.
   - Any change made in response to a review, blocking or not, is verified and
     reviewed by a later iteration before closure. Recording findings,
     dispositions, review counters, reviewed state, register rows and owner
     notes is not a review change; code, test, configuration and substantive
     documentation changes are. An iteration with only non-blocking findings
     ends one of two ways: (a) carry or decline them without changing code, and
     the gate passes; or (b) apply fix-now changes, rerun affected verification
     and run the next iteration over those changes, which counts toward the
     limit.
   - The gate passes with no blocking finding in scope, every earlier blocking
     finding fixed, and no unreviewed review change.
   - A carried P2 still unfixed when its fix owner's review, or a later
     iteration, examines it becomes blocking.
   - Resolve `REVIEW_MAX_ITERATIONS` from the human-approved interactive request,
     default 10, independently of commit policy. It must be a positive integer.
     Project caps use `REVIEW_MAX_ITERATIONS` in `tech-stack.md` verification
     standards; milestone caps use that field in the owning specification.
     Use the minimum applicable cap. Legacy fixed-cap prose remains binding
     until explicit human adoption; surface conflicts before dispatch. Persist the effective limit, approval source and counter; resumes,
     repairs and policy changes never reset them. Only explicit human approval
     can raise the ceiling; an extension preserves iterations already consumed.
     Python API execution retains its existing limit of 10.
   - Run at most `REVIEW_MAX_ITERATIONS` iterations (default 10); a session or reviewer change does not reset the
     counter. On the final allowed iteration make no further review change;
     carry every non-blocking finding, and one that later work builds on names
     that work as its fix owner, which fixes it before building on it. If a
     blocking finding remains, add `[!]` review rows recording the remaining
     findings and iteration-limit blocker. Do not start another automatic
     fix-review cycle or move downstream; stop and ask for user direction.
   - Carry a non-blocking finding forward only in the open review findings
     register, with its fix owner and rationale.
4. Reconcile the memory bank. Update `tabilet/stages.md` and the milestone's
   report in `docs/` if the milestone changed research scope, terminology,
   established results or their limits. Update the experiment README or
   `tech-stack.md` if it changed boundaries, dependencies, commands, data
   flow, or runtime assumptions.
   Then run an environment retro on the mistakes found during the milestone.
   Classify each first: a mechanical one that a linter, test, or CI check could
   catch becomes a proposed deterministic check; a judgement call becomes a
   lesson or a review rule. Also note a missing navigation pointer, missing
   access to needed information, or an instruction that changes nothing. Report
   these environment candidates, most severe first, for a later approved
   proposal; they never become unapproved rows.
5. This project keeps no `tabilet/evolution/` record. Record a material change
   in research direction, boundary or milestone target in `tabilet/stages.md`
   through an approved requested-change proposal.
6. Revisit candidate directions affected by the milestone. Update their reason
   or trigger; when a trigger is now true, propose a reconciled milestone and
   obtain approval before allocating its permanent ID and status file.
7. After the gate passes, reconcile affected active downstream dependencies and
   acceptance against the delivered outcome. Then consolidate and retire under
   the procedure below. During an ordered goal, the goal protocol finishes its
   downstream reconciliation before performing this retirement step.
8. Check the retirement links and record, and run required verification again.
   Under a test policy, a class O gate may reuse its result when nothing it
   reads has changed since it passed; if that is unclear, rerun it. Class R checks
   follow their own authority. State a reuse in the retired record's
   `**Verification.**` when writing it; report a rerun made after freezing in the
   step 9 summary, never in the frozen record. Then commit substantive closure
   changes under the governing commit policy.
   Do not create an extra milestone commit when the review changes nothing.
9. Report a short review summary: what was verified, the review-fix iteration
   count, what memory-bank files changed, any review commit, and whether an
   evolution bump was made. Include the retired record and durable lessons.
   Distinguish elapsed span, command execution, review intervals, rework and
   owner waits, identifying overlaps and capture gaps. Do not add overlapping
   intervals or infer model work from unexplained elapsed time. Explain material
   estimate overruns without skipping checks or accepting unmet requirements.
   This requires no new ledger, recorder or audit opt-in.

## Long-term memory and retirement

This project retires a milestone automatically after closure. “Automatically”
means the agent performs this procedure during the milestone review workflow
above, including when using `memory-bank-next` or `memory-bank-goal`. There is
no background process or separate archive invocation. Individual completed,
cancelled, or closed-historical rows remain in their active status file until
the whole milestone qualifies; unresolved work or missing closure evidence
keeps it active. Terminal rows alone do not prove acceptance.

Existing projects adopt this contract explicitly, with a compatible API runner
if used; upgrading installed skills alone does not merge project instructions
or move files. An explicit cleanup request may retire older closed milestones
only when their closure evidence is available, either a recorded review under
this contract or the legacy closure described below.

### Consolidate before retiring

Keep current facts in product, architecture, and stack documents. Maintain
[lessons.md](lessons.md) for applicable lessons and decision rationale with
evidence links; merge duplicates and avoid a chronological session log. Maintain
relevant lessons during ordinary work, not only at closure, and keep them active
while applicable even after their supporting milestone retires. This removes
accumulated history from active context, not a fixed number of tokens or files;
genuinely active work and useful knowledge can still grow.

Before materially superseding or removing knowledge from those documents,
append the old wording to `tabilet/docs/history/knowledge.md`. Use a unique, descriptive
dated heading, the original document and heading, retirement reason, supporting
evidence, and a link to its replacement (or an explicit reason there is none).
Preserve the old excerpt in a fenced markdown block. This applies outside
milestones too. Create this journal only when needed, link it from the history
index, and append corrections rather than rewriting old entries. Routine edits
need no journal entry; Git, when present, holds intermediate revisions.

`AGENTS.md` is not a progress log. Closure and retirement never append accepted,
retired, or dated paragraphs to it. Change it only when a command, boundary, or
rule changes, replacing the affected text. Keep it under 28 KiB with its
bootstrap sections, hard rules, and work cadence first: some agent hosts load
only the first 32 KiB of project instructions and silently drop the rest.
Move superseded text out through the knowledge journal above.

Consolidation is ordinary project maintenance. A separate context snapshot is
optional and never a prerequisite for retirement; the archive skill's clean
baseline rule must not force commits or interrupt a no-commit goal.

### Retire a closed milestone

1. Require a passed review within the persisted approved review limit, recorded
   verification, consolidated knowledge, and reconciled downstream work. No
   `[ ]`, `[~]`, or `[!]` row may remain. Every `[-]` row names its accepted
   successor. A cancelled or superseded milestone also needs an authorized
   disposition; it must not be described as delivered acceptance.
2. Create `tabilet/docs/history/status-<LANE><NN>.md` using the envelope below. Keep the
   full final specification and status document in separate literal markdown
   fences, including all task text, notes, acceptance, and review evidence.
   Choose fences longer than any fence in the source. Original relative paths
   inside these literal documents retain their source-document meaning.
3. Add one history index row using `Milestone | Outcome | Retired | Record |
   Summary`; the ID, outcome, date, and record link must match the envelope.
   Outcomes are `completed`, `cancelled`, or `superseded`. The record link is
   relative to the index, for example `[M01](status-M01.md)`.
4. For every recorded test waiter, retarget its **Test waiter ceiling references**
   entry in `tech-stack.md` to the frozen status evidence before deleting the
   active source. Verify the link and preserved original value, cumulative
   doublings and ceiling; missing or conflicting evidence pauses retirement.
   Remove the active status file, specification section, and active index row.
   Before removal, validate every envelope field and compare both retained
   documents with their complete active sources. For Git evidence, use the
   literal full output of `git rev-parse --verify HEAD`, never an abbreviated
   hash from a log display. Stop with the active sources intact if validation
   fails; a malformed retired record is not completed closure.
   Keep one link from this file to `../docs/history/index.md`. Repair maintained
   incoming links and remaining dependencies. Never rewrite frozen snapshots;
   resolve their old paths through the record's original-path metadata.
5. Refresh an existing disposable goal suggestion to contain only remaining
   active work, or remove it when empty. Do not create one without a compatible
   goal protocol. The resolved goal in the conversation remains authoritative
   over its disposable launch input.
6. Verify the record and links before handoff. On interruption, reconcile the
   source and destination before continuing; duplicate IDs or a missing record
   are invalid, and an existing retired record must never be overwritten.

Use this envelope, with actual values. The `Evidence` field is the observed
full Git commit, not a claim that uncommitted work exists in that commit.
`Worktree` is `clean`, `includes uncommitted changes`, or `unversioned`; without
Git both provenance fields say `unversioned`. The date uses `YYYY-MM-DD` in UTC.
Closure metadata precedes the two sections and uses one line per field.
For a non-default limit, add `**Review limit.** <positive integer>`. A limit
above 10 also requires `**Review limit approval.** <identifiable human approval
source and approved ceiling>`. Omission means 10 for existing records; never
rewrite frozen history to add these fields. These fields preserve evidence,
not execution authority. The recorded iteration count must not exceed the limit.
Python API runs may read pre-existing extended history, but newly retired records
must retain the API ceiling of 10; record-authored approval prose cannot raise it.
The controller pauses cleanly on active interactive checkpoints above its supported
ceiling without dispatching a provider or resetting their counters.

`````markdown
# Retired milestone M01 - <title>

**Milestone.** M01
**Outcome.** completed
**Retired.** <YYYY-MM-DD>
**Source status.** tabilet/memory-bank/status-M01.md
**Source specification.** tabilet/memory-bank/milestone.md#<original-anchor>
**Evidence.** <full commit or unversioned>
**Worktree.** <clean, includes uncommitted changes, or unversioned>
**Review.** passed
**Review iterations.** <positive count within the effective limit>
**Verification.** <commands, results, and supporting evidence>
**Consolidated into.** <current-document and lesson links, or no current-truth change>

## Milestone specification

````markdown
<Complete final milestone specification, not a summary.>
````

## Status record

````markdown
<Complete final status document, not a summary.>
````
`````

For a cancelled or superseded outcome, add `**Disposition.**` naming the
authority, reason, and dependency disposition. A superseded outcome also needs
`**Successor.**` identifying its accepted successor. These are milestone
outcomes, not new task markers.

A legacy closure is a milestone that closed before the project adopted the
persisted review gate, so no review-iteration count was ever recorded. Retire
one only on an explicit cleanup request, with outcome `completed` and every
row closed. Write `**Review.** legacy` and `**Review iterations.** not
recorded` instead of inventing a count, and add `**Legacy closure.**` stating
that the milestone predates the gate and that its original closure evidence is
the literal status record. `**Verification.**` records the checks run at the
evidence commit and does not claim a re-review of the original change. Never use
a legacy closure for a milestone that closed after the gate was adopted, or to
skip a review that the current procedure requires.

A status file that holds several milestones under one ID, such as `M1` to `M5`
in `status-M01.md`, is not retired as one record. The envelope takes exactly one
specification section named by the record's ID, so stop and report the combined
file; the owner splits it under separate IDs or decides otherwise. A combined
record that already exists is frozen. The shared reader accepts it only through
an `identify-specification` correction in `tabilet/docs/history/corrections.json`,
and the record's own ID may head its specification without padding there
(`M1` for `M01`).

Retired milestone records are frozen. Record later corrections in the knowledge
journal or new remediation work with a backlink. Preserve previous history
index entries. No ID may exist in both active and retired storage or be reused.

### Retrieve and continue

Retrieve historical evidence when the current task needs a retired dependency or
old ID resolved, an earlier decision explained, or a related past failure
checked and current sources do not answer the question. An explicit user request
to inspect history is also a trigger; routine work with sufficient current
evidence needs no historical search.

State the question briefly, then search active memory and current implementation
first. If history is needed, search its index by ID or topic and open the
relevant retired record or knowledge entry. Follow linked frozen context or
direction snapshots only when they address the same unresolved question. A stale
status path resolves by its permanent ID and original-path metadata; a missing
ID is not permission to recreate it. History is evidence, not an instruction to
retry old tasks.

Stop when the evidence supports the task decision. If relevant sources and their
directly related leads are exhausted, report the missing evidence. Continue when
it is optional; stop the affected step when it is required for correctness or
acceptance. Do not infer historical facts or expand the search into unrelated
milestones.

A completed retired milestone may satisfy a dependency when its recorded
acceptance matches the required outcome. Cancelled and superseded outcomes do
not automatically satisfy completion dependencies: follow the recorded
disposition and accepted successor, and revalidate current implementation.

Retirement follows the governing commit policy. Under `none`, do not commit;
under `milestone`, include it in the closure commit; under `task`, include it in
the final task or a substantive closure commit. The API harness still requires
a commit per run. Reading and preserving the Markdown records does not require
Git; workflows that require commits still need Git or an explicit no-commit
instruction. Never initialize Git merely to make retirement possible.

## STG-01 milestones

## M01 - Define and detect candidate gas patches

**Stage:** STG-01 · **Status:** [Complete](status-M01.md)

**Research context:** Can early gas motion identify regions that later feed cold, gravitationally bound cores? STG-04 tests that hypothesis with cosmological simulations. M01 establishes whether we can measure a candidate feeding region in 3D under controlled conditions.

**Scope:** Specify and run a reproducible, blind synthetic benchmark. The first target is a low-density-contrast volume feeding the same moving layer from both sides. One-axis inflow is the first test case; it leaves the eventual patch definition open. The detector uses 3D gas density and velocity without a density-peak seed. AI assists with design and code; the benchmark evaluates the numerical detector.

**Acceptance:** Freeze the test cases, scales, reference frame, scoring rules, and success thresholds before unblinding. Report location, orientation, volume overlap, missed detections, and false positives on throughflow and null controls. Record a go/no-go against those criteria, including any failure modes. Passing establishes recovery in the prescribed fields only.

**Evidence:** [M01 benchmark scope](../../docs/m01-patch-comparison.md#m01-blind-synthetic-benchmark) and [held-out results](../../experiments/m01/RESULTS.md).

## M02 - Summarize primordial hydrogen chemistry and cooling

**Stage:** STG-01 · **Status:** [Complete](status-M02.md)

**Acceptance:** Document what drives gas-phase H₂ formation in predominantly neutral gas, when molecular cooling competes successfully with compression and residence times, and how shocks, HD, and dissociating radiation can change the result. Define the temperature, chemistry, retention, and gravity measurements needed to distinguish a cold bound core from temporary compression. Keep protostar formation and stellar mass separate from the core outcome.

**Evidence:** [Hydrogen and molecular cooling research note](../../docs/m02-hydrogen-cooling.md) [independent cold-core outcome](../../docs/m02-core-outcome.md), and [reduced one-zone results](../../experiments/m02/README.md).

## M03 - Summarize one-axis inflow and test the pancake definition

**Stage:** STG-01 · **Status:** [Complete](status-M03.md)

**Acceptance:** Benchmark 1-, 2-, and 3-axis convergence at matched density and net flux, plus throughflow, shear, frame shifts, and prescribed tracer motion; distinguish the upstream neutral Jeans/filtering scale, the thickness of a cooled sheet, and its fragment spacing. Document how initial power, tides, and gas pressure affect the comparison. Specify the chain of observables from early two-sided inflow to H₂ cooling and bound fragmentation, with a clear distinction between kinematic examples and physical evidence.

**Evidence:** [M03 geometry and physics handoff](../../docs/m03-inflow-pancake.md) [reproducible geometry benchmark](../../experiments/m03/README.md), and [pancake and cooling literature](../../docs/m01-pancake-literature.md).

## M04 - Summarize the conventional dark-matter minihalo route

**Stage:** STG-01 · **Status:** [Complete](status-M04.md)

**Acceptance:** Summarize how minihaloes gather primordial gas and how H₂ cooling allows the gas to collapse into a core. Record how redshift, streaming, and Lyman–Werner radiation affect cooling thresholds. Distinguish a halo, a gas clump, and an assigned stellar outcome. Define and exercise a common early sampling frame for density, tides, halo context and separate flow features. Preserve the independent M02 core endpoint and include regions outside catalogued halos and without gas peaks.

**Evidence:** [Conventional minihalo research and comparison protocol](../../docs/m04-minihalo-baseline.md) and [synthetic feature assembly](../../experiments/m04/README.md).

## M05 - Specify and qualify a real-data pilot

**Stage:** STG-01 · **Status:** [Complete: science no-go](status-M05.md)

**Depends on:** M01–M04.

**Acceptance:** Define the minimum pre-outcome 3D fields, sampling window, resolution, and coverage of comparably resolved core-forming and core-free regions. A candidate route is qualified only after inspecting real samples. If none qualifies, record a no-go and a constrained fallback; a software fixture cannot validate the research hypothesis. Keep Hirano outreach deferred until the patch examples clarify the request and Peter explicitly approves any contact.

**Evidence:** [Updated data pilot and audit](../../docs/m05-data-pilot.md), [qualification checks](../../experiments/m05/requirements.json), and [route decisions](../../experiments/m05/gate-results.json).

## STG-02 milestones

## M06 - Specify the coupled linear theory and validation checks

**Stage:** STG-02 · **Status:** [Complete](status-M06.md)

**Acceptance:** Freeze the coupled gas/CDM gravity and thermal equations, velocity units, recombination handoff and matched comparison rules. Run exact pressureless, proper contraction and sightline projection checks.

**Evidence:** [Physics and handoff](../../docs/m06-linear-physics.md).

## M07 - Compute the coupled neutral-gas baseline

**Stage:** STG-02 · **Status:** [Complete with validation limits](status-M07.md) · **Depends on:** M06.

**Acceptance:** Produce reproducible, signed and phase-coherent gas/CDM density and velocity transfers and gas thermal history from near recombination to roughly z=10. Verify units, gauge conversions, continuity limits and k/redshift/tolerance convergence. Compare to a reference under matched assumptions; report smoothed statistics on predeclared 10⁵–10⁷ M_sun scales.

**Evidence:** [Coupled baseline and limits](../../docs/m07-coupled-baseline.md).

## M08 - Measure sensitivity to baryon gravity and thermal closure

**Stage:** STG-02 · **Status:** [Complete](status-M08.md) · **Depends on:** M07.

**Acceptance:** Hold background, initial fields and thermal closure fixed while dropping the baryon perturbation sourcing term after the matching epoch. Measure differences in both species' densities and convergence versus scale and redshift. Run thermal simplifications separately.

**Evidence:** [Sensitivity results and limits](../../docs/m08-gravity-sensitivity.md).

## M09 - Establish the linear limits and hand off the full-density control

**Stage:** STG-02 · **Status:** [Complete](status-M09.md) · **Depends on:** M07–M08.

**Acceptance:** Report linear validity and proper contraction under declared scales/thresholds. Build the full-volume density-to-flow null before any real-space selection. Compare spherical and sheet-aligned aperture contrasts on matched synthetic cases, and measure Jeans and pressure-history diagnostics. Deliver the reproducible controls and their limitations for Stage 3; leave the independent first-core data gate intact.

**Evidence:** [Patch boundaries and linear limits](../../docs/m09-linear-boundaries.md).

## M10 - Identify filaments within sheets and knots within filaments

**Stage:** STG-02 · **Status:** [Complete](status-M10.md) · **Depends on:** M03, M09.

**Question:** Can we distinguish a gas filament supplied by its parent sheet, and a compact knot supplied by that filament, from a projected crossing, shear, a density peak without inflow, or the same structure detected at several scales?

**Scope:** Begin with local moving frames for the parent sheet and filament. Measure contraction normal to the sheet, in-plane contraction toward a filament spine, and convergence along a spine toward a compact knot. Record density contrasts for several matched boundaries, signed face and axial mass flux, connectivity, coherence over time, and parent-to-child gas association. Allow multiple children, no child, filaments without a sheet parent, and compact collapse outside filaments. Treat a geometric knot as a candidate until gravity and cooling are assessed.

**Acceptance:** Freeze common search scales, overlap/identity rules, resolution, and noise/rotation tests before unblinding. Run controlled cases for a sheet without a filament, a true nested sheet–filament–knot configuration, a projected crossing, shear and pass-through, and independent compact convergence. Compare density-only, flow, tides and the M09 full-volume density control at matched support. Report missed detections, false positives, identity across scale, and sensitivity to the boundary and parent frame. Passing verifies a measurement, not the cosmic abundance of nested structures.

**Evidence:** [Nested flow and high-contrast results](../../docs/m10-nested-patches.md).

## M11 - Test when a sheet-fed filament or knot can fragment

**Stage:** STG-02 · **Status:** [Complete](status-M11.md) · **Depends on:** M02, M03, M09, M10.

**Question:** Which combination of mass supply, cooling, gravity and retention allows a candidate filament or knot to grow into a cold, bound gas core?

**Scope:** Use analytical limits and controlled reduced models to compare sheet surface density, filament mass per unit length, transverse support, along-spine perturbations and the knot's gas binding. Compare instability growth, net cooling (including H₂), free-fall, advection/residence, and the measured lifetime. Keep the upstream filtering length, sheet thickness, filament width, and knot spacing separate. Use the isothermal infinite sheet/cylinder only as limiting cases; test finite size, ongoing accretion, rotation or shear, and external confinement separately. Allow prompt collapse, transport without retention, fragmentation outside a parent sheet, and no collapse.

**Acceptance:** Recover the sheet and cylinder limiting cases under their assumptions, then sweep physically motivated inputs rather than selecting a single patch size. Report where a candidate fails, remains indeterminate, or plausibly reaches a cold, retained and gas-self-bound state. Separate gas self-gravity from host confinement. Make the outcome independent of the M10 flow score. A favorable balance suggests a core pathway to test; it does not demonstrate protostar formation or a stellar rate.

**Evidence:** [Fragmentation limits and paired spherical comparison](../../docs/m11-fragmentation-comparison.md).

## STG-03 milestones

No qualified cosmological simulation dataset is required for M12–M14 or the stellar milestones. Start from laboratory/theory rates, conservation laws, reduced calculations, and published model comparisons. Record what is measured, what is imposed, and what remains uncertain. A positive result at one milestone establishes only that milestone's endpoint.

**First-star baseline and cosmic clock.** For the pre-stellar calculation set incident stellar Lyman–Werner radiation and stellar H⁻ photodetachment to zero. Keep the CMB and residual electrons; retain the M12 irradiated runs as feedback controls for regions already reached by stellar radiation. Track time in proper Myr from an identified onset redshift to a specified evaluation redshift using the Stage 2 cosmology: Δt = ∫ from z_eval to z_onset of dz/[(1+z)H(z)]. The age at evaluation is an upper bound; the onset of sustained inflow and the gas residence time provide tighter constraints. Carry event times forward on the same clock so overlapping processes are not double counted. If a trajectory ends before an endpoint is resolved, report it as unresolved by the chosen deadline and distinguish it from demonstrable dispersal or failure.

## M12 - Quantify cooling in primordial gas

**Stage:** STG-03 · **Status:** [Complete with reduced-model limits](status-M12.md) · **Depends on:** M02, M11.

**Question:** Which neutral or partially ionized metal-free H/He histories cool enough, and fast enough, to lose significant thermal support while gas is still present?

**Acceptance:** Compare net radiative cooling against compression and shock heating, with H₂ abundance evolved rather than fixed in the main calculation. Test dependence on residual ionization, density/temperature histories, dissociating radiation, shielding, and the CMB temperature where relevant. Evaluate HD only in its plausible regime. Benchmark adopted rate fits and their validity limits; report time to a declared cold molecular state and distinguish that from self-binding. Include a cooling failure and a short-residence control. Hand off thermal histories and uncertainties to M13.

**Evidence:** [Primordial cooling results and limits](../../docs/m12-primordial-cooling.md).

## M13 - Distinguish a persistent bound core from cold or confined gas

**Stage:** STG-03 · **Status:** [Complete within reduced-model limits](status-M13.md) · **Depends on:** M11, M12. The former simulation milestone M13 moved to M16.

**Question:** When can a cooled condensation retain its own gas and continue contracting after inflow weakens? Which apparent condensations rely on a host potential or pressure for confinement?

**Acceptance:** Compare thermal energy, relative motions including rotation and turbulence, gas self-gravity, and any surface, host or tidal terms. Keep gas-self-binding and external confinement separate. Test sensitivity to boundary, resolution, mass exchange and tracking interval. Require consistent binding and persistence, not an instantaneous density/velocity or negative-energy flag alone. Exercise unbound cold flow, transient compression, and bound compact cases alongside sheet-fed and filament-fed cases. Hand off a reproducible bound-core protocol and trajectories to M14 and M16.

**Clock check before the binding handoff:** Anchor test trajectories in cosmic time and vary the assumed onset and available residence. Evaluate cooling and binding on the same history. Report the redshift/time of any persistent binding and whether it is reached before gas leaves or the stated evaluation epoch. Treat the M12 fixed-redshift CMB as a local control; use a varying CMB along a cosmological trajectory or quantify the fixed-redshift error before relying on that approximation.

**Evidence:** [Primordial gas binding, matched interventions and cosmic time](../../docs/m13-primordial-binding.md).

## M14 - Follow a bound primordial core to a hydrostatic protostar

**Stage:** STG-03 · **Status:** [Reduced-model checks complete; physical seed unresolved](status-M14.md) · **Depends on:** M13.

**Question:** What evidence distinguishes runaway gas contraction from a central object supported by pressure?

**Acceptance:** Track the high-density equation of state and the ordering of chemistry and radiative transfer: three-body molecular formation, opacity and photon escape, H₂ dissociation, then the possible development of a hydrostatic protostellar seed. Document which regimes a reduced model can span and compare with a primary radiative-hydrodynamic model such as [Omukai & Nishi (1998)](https://arxiv.org/abs/astro-ph/9811308). Specify quantitative diagnostics for a pressure-supported centre, and flag unresolved collapse or sink-only outputs instead of labeling them protostars. Report dependence on angular momentum and assumed accretion as limitations or controlled variants. Hand off supported seed properties and uncertainty ranges to S01; distinguish them from conditional literature inputs.

**Evidence:** [Primordial chemistry and spatial pressure-support tests](../../docs/m14-primordial-protostar.md). S01 can use literature seed scales in conditional controls; an M13-linked, project-calibrated seed remains open.

## M15 - Test when accretion leads to sustained hydrogen burning

**Legacy pointer.** The planned work is tracked in [stellar milestones](stellar-milestones.md). No separate M15 implementation or completion status applies.

## STG-07 milestones

The gas-to-star study ([STG-07](../stages.md#stg-07---gas-to-star-study-across-cosmological-and-inflow-models)) states its result conditionally, so it holds across cosmological and inflow models. The gas is always self-gravitating; the host is an option: no halo, a static halo potential acting on the gas, or the same halo contributing no gravity to the gas (a control). Order (Peter, 2026-11-27): M17, then M18, then M19, M20, S08 and M21. Each STG-07 milestone starts only when the one before it closes. The stellar milestone S08 is closed and retired; its specification is frozen in its [retired record](../docs/history/status-S08.md).

Scope pass (Peter, 2026-11-27). Keep: plans frozen before runs, known-answer tests, three-resolution convergence, hashed artifacts and recorded attempts, the conditional framing, and cores, protostars and burning stars as distinct claims. Simplify: literature windows are comparison only. Defer, stated as limits: 3D and fragmentation, seed feedback, a dark-matter halo that responds to the gas, magnetic fields, external UV, and HD and deuterium chemistry.

## STG-04 milestones

## M16 - Test patch-to-core predictions across simulation assumptions

**Stage:** STG-04 · **Status:** Blocked pending the Stage 3 handoff, the [Stage 4 readiness checklist](stage-4-readiness.md), and qualified first-core data. Formerly planned as M13 in Stage 3.

**Scope:** Predeclare early candidate and late outcome windows. Find later cores independently of early geometry, motion or sink creation criteria; trace early gas to late cores across the same regions. Compare spherical Jeans, shape-aware density, nested flow and spherical-plus-nested selection at matched follow-up budgets, with common halo, tide and streaming controls. Preserve the M11 Jeans-missed example (early aperture about 0.40 of its spherical Jeans mass) as a separate hypothesis, not a rate estimate. Keep standard ΛCDM as the baseline; if suitable controlled model variants exist, compare changes in initial small-scale power at matched phases separately from changes in gas pressure/thermal history or measurement windows. Keep cores, protostars and sustained hydrogen-burning stars as distinct evidentiary claims.

**Acceptance:** Reapply the M05 data gate to actual same-region sequences with independent evaluation regions. Report distinct cooled and persistently gas-bound outcome counts, incremental recovery and follow-up costs, false positives, null outcomes and unassessable cases. Audit resolution, cadence, chemistry, radiation, feedback and sink rules; label conclusions as supported across tested assumptions, conditional on the tested model, or unassessable. Treat simulations as tests, not observational facts. No data request, outreach or transfer is implied by this plan.

## M22 - Minimal 3D streaming run on yixin

**Stage:** STG-04 · **Status:** Approved by Peter 2026-12-19 (18:17 UTC); T0 next, on its own approval. See [status-M22](status-M22.md).

**Scope:** One minimal 3D Enzo calculation on yixin under the accepted plan ([`docs/drafts/stg04-3d-minimal-run-plan.md`](../../docs/drafts/stg04-3d-minimal-run-plan.md), draft 11 with the dated §1 note): the tests T0, T1, T2 with T2b, T3 and **one main realization**. Target: cooled and retained gas at sampled states under imposed streaming, and inflow prediction. Rows, in order: (1) freeze the plan and the V1 to V3 data contract with the count design; (2) T0; (3) the installs, with the Enzo floor patch after Dots reviews its diff, and T1; (4) T2, T2b and T3, the combination test, the forecast and the A, B or stop choice recorded; (5) the analysis amendment, reducer and driver frozen from T2; (6) the main run, one attempt plus one failure retry; (7) scoring once at the common z = 16 endpoint, the report and closure (scored, imprecise or unscored). Any second realization, other streaming speed, star-formation physics, the release experiment or the analytical counting layer is outside M22. M05, M13, M16 and S4-07 are unchanged.

**Acceptance:** Test records and forecasts committed; the run reaches z = 16 or stops under a recorded rule; every kept file hashed; scoring once under the frozen amendment; the report separates measured, imposed and uncertain, and claims nothing about persistence.

**Authorization:** this milestone grants no step by itself. Each of T0, the install list with the patch, T1, T2 with T2b, T3, the blind amendment (with Dots' acceptance) and the main run (after the forecast) needs Peter's own approval, in that order. No data request, outreach or transfer is implied.

