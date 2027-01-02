# STG-04 T1: the §6.2 fallback with a production floor log (draft for Dots, not approved)

Draft 8.4, 2026-12-24 (§7a probe, launch and scientific-phase rules after Dots' 21:49 UTC review; draft 8.3 added §7a after the 20:55 UTC review; draft 8.2 added two restart findings from the cosmology fixture; Dots accepted draft 8's §2 design for implementation planning at 18:42 UTC; drafts 1 to 3 at 13:50, 13:54 and 13:58 UTC, sampled-only; draft 4 at 15:42; draft 5 at 16:36; draft 6 at 17:26; draft 7 at 17:56 UTC; this one after Dots' 18:00 UTC review: §2.4 ownership, §2.5 split into the time-window ledger (2.5) and an exact census (2.5a), §2.6 chain rules, §6 P5, §7 O-5 and O-6, §8 revised). Peter chose this
route at 14:15 UTC ("Floor log"): the fallback without the floor-history patch, with a direct log of
every floor raise in the production run, the option drafts 2 and 3 listed as "a direct event-only
diagnostic in the production run". That is a choice of route, not an approval to build, run or
change anything on yixin: the exact tests and limits here go to Peter before any attempt. No
threshold, budget, accepted plan text, run sheet or host state changes with this draft. The failed
HS-16 record and the transport calibration stay on record as they are; the 1% budgets are
untouched; stage B of T1 stays blocked.

What changed from draft 3: F is now a witnessed history from the log (§3), not a sampled
capability; the verified clean origin (§3a, open in draft 3) is the log itself from the first
START; the margin M and the sampled capability A become cross-checks; the witness is the
production binary with one more parameter (§4); P1's paired histories become the log's positive
and negative controls; first coverage numbers are measured (§6); a restart finding with a
proposed fix, and a weightless-tracer finding with dark matter, are in §7 (O-5, O-6).

## 1. The route (plan §4 and §6.2)

The plan allows the main run without the floor-history patch if the patch fails T1, with
conservative censoring. Today `t1/stages.stage_a_gates` puts HS-16 (φ_c) among the hard stops, so a
failed HS-16 stops for Peter, and the production readers refuse the unpatched mode. The route:

- **R1.** Peter approves offline preparation and verification of this route (after Dots' review),
  not execution; caps come first (§8).
- **R2.** A separate stage, *T1-F*, beside T1's stages A and B, on the **fallback build**: ordered
  receives, periodic wrap, restart state, tracer velocity, weightless tracers and the **floor log**
  (`enzo-patch/proposed/stg04-floor-log.diff`). No floor-history patch, no T1 diagnostics patch.
  Enzo's physical pressure floor (`UseMinimumPressureSupport = 1`, parameter 16) is unchanged.
- **R3.** T1-F's record names the failed stage A record it follows (its SHA-256), says HS-16 failed
  and why, and records φ and φ_c as **inapplicable** (never zero, never a number).
- **R4.** T1-F's hard stops (§5) and qualification (§6) pass and Peter approves the results before
  any T2 run sheet uses the fallback. Nothing promotes T1-F to T2 automatically.

## 2. Data contract and the log (revision 3: one contract, after Dots' 17:16 UTC design review)

This section is the only log contract; draft 4's schema and draft 5's §2b are withdrawn. Where
any later section seems to differ, the precedence table at the end of this section decides.

**2.1 Readers.** `readers/floor.Floor` gains an explicit **FALLBACK** mode beside PATCHED
(UNPATCHED stays refused). FALLBACK requires the approved decision's identity (Peter's message and
the T1-F record SHA-256), the fallback binary's SHA-256, the run, the cadence, and a log that
`t1/floorlog` accepts under §2.6. `phi_c` must be `None`. `readers/enzo.Mode` gains
`floor="fallback"`: chemistry, inventory and identity checks unchanged; `Floor_Colour` must be
absent; `FloorLog = 1`, `FloorLogCells = 0` and the cap parameters must be in every dump's
parameters. Every reduction that reported φ writes `phi: "inapplicable"`. The mode is an
enumerated value checked by equality; no mixed modes. Particle identity is (type, ID) everywhere.

**2.2 Eligible calls.** An *eligible call* is a call of `SolvePPM_DE` with
`UseMinimumPressureSupport` on and `level > MaximumRefinementLevel − 1`. Every eligible call writes
one CALL line, raised cells or none, keyed by: rank, a per-rank counter strictly increasing within
the segment, level, the level's cycle count (set by `SolveHydroEquations` before the call), the
grid's left edge and dimensions, its time and dtFixed (17 digits), and its index on the level.
An independent counter at the `SolveHydroEquations` call site in `EvolveLevel` counts eligible and
ineligible calls per level and per (level, cycle count); each CHECK carries those counts and the
log's own, and they must agree per key, not only in total. Before computing anything the call
validates pointers and array sizes against the grid dimensions, rank 3, positive finite cell
widths and dt, and finite positive density, finite energy and finite species in **every** cell the
pressure is computed on (ghost zones included), and both `ComputePressure` returns. The build
refuses any configuration but the pinned one (ideal gas, PPM, no MHD, cosmic rays or other
pressure terms, `DualEnergyFormalism` as configured), because only there is the second call
read-only.

**2.3 Two predicates per cell.** *Branch*: the native ideal-gas test, evaluated by the logger in
the build's own types and order (p0 = max((γ − 1) ρ e, tiny) < pmin = C (γ − 1) ρ², before H₂),
with the actual coefficient C and intermediates written for audit. *Final*: floored pressure above
unfloored after H₂. The CALL line counts branch-only, final-only and both, active and ghost apart,
and lists every cell where they differ with its key, both pressures and the branch inputs; no
cause is assumed. Exposure uses the **union**. The independent oracle (§6, F-01) instruments the
native conditional itself, not a copy of this formula.

**2.4 Tracer classes at each eligible call.** For every tracer the call's grid holds: **active
hit** (its cell is an active cell of this grid, raised by either predicate, and that cell proven
the tracer's only active leaf at this call, as for an active nonhit; a raised active cell whose
ownership is not proven is a **ghost hit**, potential exposure only), **active nonhit**
(an active cell of this grid, raised by neither predicate, and that cell proven the tracer's only
active leaf at this call: not covered by another grid's active region, at a seam owned exactly
once), **ghost hit** (a raised ghost cell), **ghost-held** (an unraised ghost cell), **stray**
(outside the grid allocation). Only an active nonhit is a direct negative; an active cell whose
unique ownership is not proven counts as ghost-held. Active and ghost hits keep their own earliest time per ID (RAISED_A, RAISED_G).
Ghost hits are potential exposure (uncertain), never exact active exposure. A ghost-held tracer is
**UNRESOLVED** at that call (its containing active source on another grid is not proven unraised
by this log), so U from that time. A stray is a hard stop. Per call, distinct IDs ≤ hits in each
class; per stretch, RAISED IDs ≤ hits.

**2.5 Coarse-held tracers: the time-window ledger.** A tracer held by a grid on level L below
the finest can enter finest-level gas before the next rebuild moves it, and its stored position
is not at the finest grids' times. Native `EvolveLevel` pushes level L's particles before it
recurses to L + 1, and rebuilds descendants within L's subcycles. Rule:
- **Cohort and path.** At each level-L push (the tracer push itself, not the temporary drift
  used for deposits) the rank that pushes writes, for every tracer pushed, a pending ledger entry
  holding the (type, ID), the level-L step instance (level, its step counter, start time t₀ and
  end time t₁) and the swept box: from the position before the push to before + the push's own
  unwrapped displacement, rounded outward, closed, widened by one finest cell, with every
  periodic image the true path touches (a path longer than the box, or a non-finite path, fails
  closed: U for the whole interval). The entry stays with the rank that wrote it; a tracer that
  migrates later is classified by its original entry, not by its new owner.
- **Union.** Every level-(L+1) grid region that exists at any time during that level-L step
  instance is added to the step's union as it is created (the hierarchy is replicated on every
  rank, so each rank builds the same union without communication).
- **Finalization.** Only when that level-L step instance has returned from all of its level-L + 1
  substeps and their rebuilds (the union is then complete) does each rank test its pending
  entries against the union and the native containment check (every finest-level grid that
  existed in the step lies inside the union; if not, every entry of that step is U). An overlap
  (touching included) writes U with (type, ID, t₀, t₁); the entries are then cleared.
- **Closed intervals at output.** Native `CheckForOutput` runs between top-level cycles, when
  every level has caught up and every interval is closed; `OutputFromEvolveLevel` can write from
  inside a level. The configuration check refuses those in-level outputs (`OutputFirstTimeAtLevel`,
  `OutputOnDensity`, `StopFirstTimeAtDensity`, `StopFirstTimeAtMetalEnrichedDensity`, `ExtraOutputs`
  and the file-directed in-level dump), and each CHECK asserts that the pending ledger is empty
  on every rank; a non-empty ledger at an output is a hard stop (HS-F4), so no SEAL covers an open
  interval. If production needs a density stop, sealing a bounded pending ledger (with earlier
  overlapping samples uncertain until it is finalized) is a separate proposal (O-7).
- **Ordering.** t₀ is the earliest possible exposure, t₁ only bounds it. A U contaminates an event
  (a first crossing or a sample at time t_e) when t₀ ≤ t_e, ties counted as contaminated; a U
  with t₀ > t_e never contaminates it retroactively; the order in which entries were processed or
  written does not count.
- **Tests:** creation to first sample, a periodic multi-image path and the fail-closed long path,
  a seam, a tracer migrating between ranks mid-step, a restart and an output boundary, against an
  independent oracle; the native time and geometry checks are qualification items.
- The test uses a per-rank bucket index over the union; its cost and the U count are benchmarked
  at production occupancy and subcycling before any cap is set (§8).

**2.5a Exact global census.** A *census point* is a synchronized instant: after each finest-level
substep, at a collective point where no particle is in transit. Call observations (§2.4) are
separate: one ID can be observed in several calls at different times, but at a census point it
has exactly one owner. At each census point:
- Each tracer ID has a fixed checker rank from a partition of the sorted created inventory into
  contiguous slices, fixed at the run's start. Each rank sends each (type, ID, class) it holds to
  that ID's checker rank (`MPI_Alltoallv`, counts first, every return checked).
- Each checker sorts what it received and checks it against its inventory slice element by
  element: every inventory ID present exactly once, nothing outside the slice, so local and
  cross-rank duplicates, missing and extra IDs are all caught. Any failure is HS-F4.
- Each checker writes its slice's count and SHA-256 of the canonical sorted stream; the root
  combines the slices' digests in slice order into the census root and compares it with the same
  construction on the created inventory, and writes a CENSUS line (cycle, level, substep, time,
  count, root, pass) that the next CHECK covers.
- Full rank lists are not kept at every point; the sealed dumps hold the full particle lists, and
  the reader recomputes the census from each live dump independently.
- Communication (16 bytes per tracer per point), scratch and allocations are budgeted (§2.7) and
  benchmarked before implementation. Fixtures: a local duplicate, a cross-rank duplicate with
  equal counts, a missing ID, an extra ID, and a class and a rank migration.

**2.6 Segments, seals and reading.**
- **START** (every rank, each start): segment ID (SHA-256 of the run's identity, the restart
  manifest digest, the start time and a per-attempt nonce from the driver, so a retry of the same
  restart has a new ID), the parent segment ID and the selected output's unique key, cycle, time,
  and the SHA-256 of every file Enzo read at start-up computed from the bytes it actually read
  (the driver stages the selected dump read-only, verifies it against its SEAL before launch, and
  Enzo's digests must match it). A new run's START is at cycle 0 with the IC files' digests and the created-ID inventory
  (count and digest of the sorted (type, ID) list).
- **CHECK** (every rank, each output, before writing): a unique ordered output key, kind (data,
  redshift, restart), name, its logical sample alias if it is a sample, cycle, time, and the
  per-key counts of §2.2, CALL, RAISED_A, RAISED_G and UNRESOLVED lines since the last CHECK.
- **SEAL** (after the output, collective): each rank closes and reads back its own written files
  and computes their SHA-256; the root gathers them with the shared files' digests and the HS-01
  write-time digests into a canonical manifest (its hash domain excludes the SEAL itself); only
  after a collective success does every rank write a SEAL line with the manifest digest, its rank,
  its own files' digests, the byte offset and SHA-256 of its log up to and including the CHECK,
  and its counters. Any rank's failure in any phase stops the run with no SEAL.
- **Reader:** read-only; requires every configured rank, a first START at cycle 0 with the IC
  digests and ID inventory, strictly increasing call counters and output keys within a segment,
  the same START/CHECK/SEAL history on every rank, and a final SEAL. Two validation modes per
  output: **live** (the files exist and match the manifest now: all listed, no extra, substituted
  or same-size different file) and **retired** (a transient dump the accepted driver deleted
  after the paired reducer and reference passed: accepted only with its retained manifest, the
  reducer and reference records bound to it, and the driver's deletion receipt under the gate;
  a missing file without all three is a failure, never a pass). A selected restart dump must
  always validate live. A restart segment joins only at a
  CHECK whose SEAL matches its START's manifest; the earlier segment's lines after that CHECK are
  quarantined (kept, counted by type, never merged) only when that restart is the verified chosen
  one; a final unselected tail means the run did not finish. The selected chain must be exact and
  canonical: one parent per segment and no fork with two accepted children. For a retired output
  the reader verifies the retained manifest's, reducer's and reference's hashes and the deletion
  receipt against the same output key and SEAL, and that its bytes were verified before
  retirement. A partial SEAL on any rank, or a write failure after the barrier, is rejected for
  every rank. Equal START, CHECK and SEAL keys across ranks do not mean that per-rank counters or
  data are equal. Restart-kind outputs are segment boundaries,
  not samples; a data and a restart output at the same time are two outputs, each sealed. Any
  bytes after the last SEAL are an unclosed tail, counted by type.
- **Probes:** any verification that runs Enzo (yt reads do not) sets `FloorLog = 0` and runs in a
  scratch copy; a test checks that the production log's bytes are unchanged afterwards.

**2.7 Caps.** At start the root gives each rank a byte budget and a memory budget from the
configured totals, less reserves for its CAP and SEAL lines, read-back buffers, retained evidence
and outstanding output. Each rank checks its byte budget before every append and its memory
budget before every allocation or growth of the tracer map, census, index and read-back buffers;
the root checks the file system's free space collectively at each CHECK against the remaining
reserve of all ranks. A rank that would cross a budget writes CAP and the run stops collectively
with no SEAL. Nothing is thinned or deleted. All limits come from the revision-3 logger's own
benchmark.

**2.8 Precedence.**

| Question | Rule that decides |
|---|---|
| Is the log complete? | §2.6 reader; any failure is a hard stop (HS-F1) |
| Was a tracer exposed? | active hit → F at τ; ghost hit → uncertain from τ_G; UNRESOLVED → U from its time |
| Dump capability A, C1 | audit only, mismatches reported with independently established causes; never a stop, never a label |
| Clean label | only §3's tracer estimand, only with no F, no ghost hit, no U up to the event |
| Core or all-gas clean | never from this log; unknown without an approved lineage bound (§3) |
| Masses | mass-call exposure (summed over calls) only; no unique mass, no spatial bound |
| Caps | §2.7, before each append |

## 3. The predicate and its propagation

**Where the floor can act (native, pinned 7409c9a).** `grid::SolveHydroEquations` sets
`MinimumSupportEnergyCoefficient = 0` and calls `SetMinimumSupport` only if
`UseMinimumPressureSupport` and `level > MaximumRefinementLevel − 1`, so only the finest allowed
level (level 8 in the main run) can be floored, and only `Grid_SolvePPM_DE.C:61` passes the
coefficient to `ComputePressure`. There, `C = G_code / (4π) / (π γ (γ − 1)) / a_code × K × Δx_8²`,
a_code including the (1 + InitialRedshift) factor; `p0 = max((γ − 1) ρ e, tiny)`, raised to
`pmin = C (γ − 1) ρ²` iff `p0 < pmin`, before the H₂ γ correction. The log is written at exactly
that call, so it sees every raise there is.

**Two persistent histories per tracer**, both sticky and never reset:
- **F (witnessed floor exposure):** τ, the tracer's earliest active hit over the run (a grid
  time at the start of a hydro call; the raise acts on the step that starts there). With §2.4,
  τ_G, its earliest ghost-only hit, is kept apart.
- **U (gap in the evidence):** set from the first stretch (k − 1, k] in which the tracer is not
  identified at both dumps, or from its first UNRESOLVED line (§2.4, §2.5); a ghost hit makes it
  uncertain from τ_G.
  A missing or unverified required dump, or a log failure of any kind (§2's refusals, a stray,
  dropped lines not covered by a chained restart), is not a U: it is a run integrity failure,
  a hard stop for the whole run (§5).
- When a tracer has both a known exposure and an earlier U onset, both are stated (exposure at τ,
  unknown from its own onset); neither hides the other.

**§3a Verified clean origin.** Tracers are created at the start (z = 200); regular samples begin
at z = 30 (or 22). The production log starts with START at cycle 0 and its first CHECK at the
initial dump, so the stretch from creation to the first regular sample is covered by the log like
any other: a tracer with no RAISED, ghost-only or UNRESOLVED line before its first sample has a
verified clean origin, provided the ID inventory from creation to the first regular sample is
checked separately (every created ID present at the first sample, none deleted, no checkpoint-only
prefix). A
production run that does not start at the ICs with the log on (for example, from a dump of a run
without the log) has no verified origin, and every first event in it is uncertain.

**First events, per tracer, for each of the two masks (E1 and cooled):**
- Already in the mask at its first sample: **left-censored**, not a first crossing.
- First crossing at k (outside at k − 1, inside at k): **floor-affected** if τ < t(k − 1);
  **uncertain** if t(k − 1) ≤ τ < t(k) (the order of raise and crossing within the interval is not
  known) or U set at any stretch up to k; **clean** otherwise (τ ≥ t(k) or never raised). These
  partitions assume each dump at t precedes every hydro call at time t; that ordering is checked
  by a native witness (the call counter at each CHECK), not by comparing floats alone.
- A clean first event stays clean if the floor acts later. Binding and retention labels are
  censored from the first dump after τ, and uncertain from U; E2 onset and loss likewise.

**Cross-checks from the dumps (not the predicate).** At each dump the sampled capability A
(finest level, `e < C ρ` with the build's own arithmetic) is computed per leaf cell. **C1:** every
tracer in an A cell at dump k is in stretch k + 1's RAISED set (the next hydro call on that cell
starts from the dump's state). **C2:** RAISED tracers capable at neither end of their stretch are
counted (the raises a sampled-only path cannot see). Both are audits only (§2.8); a C1 mismatch is
reported with its independently established cause and is never a stop or a label. The margin M of
draft 3 is dropped.

**Cores and hosts: two estimands (review item 4).** At each dump a core's members are the tracers
in its cells. Each member keeps its own F and U; nothing is copied between members on a split or
a merge; a unit's record aggregates its members' at that dump.
- **Tracer estimand:** the sampled tracers' own first events. A core's tracer estimand is clean
  for a first event only if every member is clean for it.
- **All-gas core estimand:** whether any gas now in the core was raised before. The log does not
  place untraced raised gas, and an absent RAISED line says nothing about indirect pressure or
  transport effects, so this estimand is **unknown** for every core unless a defensible local
  coverage or lineage bound is approved later (none is proposed here). A sampled A, a ghost-only
  hit and unknown coverage stay distinct classifications.
**Gates.** The tracer estimand is a **diagnostic** carried beside the plan's outcome; it does not
substitute for the previously approved all-gas event and positive-unit gates (§5.1, §6.3), which
stay as approved and, with the all-gas estimand unknown, report their units as unassessable rather
than clean. Nothing here creates a positive. Any use of the tracer estimand for an outcome gate
would be a plan amendment for Dots' review and Peter's decision. Mass-call exposure (raised mass
summed over calls, repeats included) is reported as such; it is neither unique mass nor a spatial
bound. §6.3's tracer gates do not bound untraced mass; untraced and identity-missing mass are
reported apart. §5.1's separate positive through another independently assessable core is kept,
and the stop floor (no positive manufactured from unknowns) holds.

**Hand-worked cases** (reducer unit tests, end to end through reducer, reference and rebuild):

| Case | History | First crossing at k |
|---|---|---|
| a | never raised, identified at every dump | clean |
| b | τ < t(k − 1) | floor-affected |
| c | t(k − 1) ≤ τ < t(k) | uncertain |
| d | τ = t(k) (raised in the step starting at the crossing dump; ordering witnessed by the call counter) | clean; retention censored from k + 1 |
| e | raised at j < k − 1 and moved far from any raised cell | floor-affected |
| e′ | in the mask at its first sample | left-censored |
| f | a required dump missing or unverified | run integrity failure (hard stop), not a per-tracer label |
| g | its core membership not identified at dump k − 1 (the tracer itself is in the census), identified again at k | uncertain; a tracer missing from the census is HS-F4, a hard stop |
| h | ghost-only hit at τ_G < t(k − 1), no active hit | uncertain (potential exposure), never clean |
| h′ | ghost-only hit with t(k − 1) ≤ τ_G < t(k) | uncertain |
| h″ | active hit at τ < t(k − 1) and U onset earlier | floor-affected, with the earlier unknown onset stated |
| i | split at k − 1 | each member as its own history |
| j | merge of a core with one F member and one clean member | the F member floor-affected, the clean member clean; the core's tracer estimand not clean; its all-gas estimand unknown |
| k | core with no tracers | unassessable |
| l | untraced gas raised between samples, later in a core | the core's all-gas estimand unknown; raised-mass exposure reported |
| m | run restarted from dump k − 2 after a crash; the crashed stretch dropped | as the restarted log says |

## 4. Builds

- **Production fallback binary:** the R2 patches and the write-time digest patch HS-01 needs,
  sealed by its own SHA-256, run with `FloorLog = 1`.
- **Witness:** the same binary with `FloorLogCells = 1` (CELL lines: every raised cell, ghosts
  apart). Not for production (2.6 GB in floor test 1's 40-cycle collapse); used in §6.
- **Log on vs off (HS-02's analogue):** fields bitwise equal. Measured on Duet's machine (8 ranks):
  floor test 1's collapse to level 8, 40 cycles, all 9 dumps bitwise equal (with and without CELL
  lines); the pancake with the floor at 16, 5 dumps bitwise equal. Wall time 523 s with the log,
  542 s without (no measurable cost).

## 5. Hard stops and gates on the fallback route

Every gate keeps its original reason and evidence; each needs Peter's approval of this mapping.

| Gate | On T1-F | Evidence |
|---|---|---|
| HS-01 write-time digests | restated | fallback schema (no Floor_Colour; absent-field and payload corruptions); the log files' SHA-256 bound with the dumps |
| HS-02 unchanged hydro | restated | log on vs off, bitwise; infrastructure patches by their own controls |
| HS-03 to HS-08, HS-11 to HS-13, HS-15, HS-17 | unchanged | as T1, on the fallback build |
| HS-09, HS-10 tracer leaf cases | restated | native leaf ownership and the reducer's fallback flags, without φ |
| HS-14 yt round trip | restated | fallback schema |
| HS-16 φ_c | **failed, kept** | the stage A record; not rerun |
| HS-18 floor physics | restated | the log: raises only on finest-level grids with the floor on; none with it off; the pancake at 1e-12 gives CHECK lines only |
| HS-19 reducer on the pancake | restated | an unpatched pancake |
| HS-20 to HS-22 native tracer geometry | kept | ghost source, removed-child seam, right face, natively |
| HS-23 verifier, adapter, cap | restated | fallback schema with equivalent corruptions |
| **HS-F1 log complete** | new | §2.6's reader accepts every rank through the final SEAL, and the independent call counts agree per key; any refusal stops |
| **HS-F2 no strays** | new | zero strays at every eligible call, raised or not (draft 4's logger: 0 in 57,398 raised calls of the collapse) |
| **HS-F3 predicates** | new | every branch/final difference listed and audited against the oracle (no cause assumed); C1 at dumps an audit only |
| **HS-F4 census integrity** | new | no missing or duplicated (type, ID) in any census; no non-finite position; a stray or integrity failure stops |
| Q-01 to Q-09 | inapplicable | they qualify the history patch, which is not built |
| F-01 to F-05 | new | §6 |

## 6. Qualification (F-01 to F-05)

**Fixtures** (each with a dump at every plan cadence and at a reference cadence):
- **P1, adversarial pulse:** periodic box, no gravity, a converging flow v_x = −A sin(2πx/L) whose
  centre reaches the finest level and passes the floor for a few substeps between two saves, run
  as **paired histories** with sampled states indistinguishable at the plan cadence, one with a
  raise between saves and one without. E1 and cooling need not occur in it, so injected crossing
  indicators at known times test the reducer.
- **P1-prod:** the same with K = 16 and the production level structure.
- **P2, floor test 1's collapse** (gravity, chemistry, 8 levels).
- **P3, the pancake:** with the floor at 16 (raises everywhere at this resolution) and at 1e-12
  (none: CHECK lines only).
- **P4, core-label fixtures:** a core with no tracers, a core whose members are all unknown, a
  mixed core (one exposed, one clean, one unresolved member), each with its expected
  tracer-estimand and all-gas labels written beforehand (all-gas unassessable); an independently
  assessable all-gas positive only where the fixture itself supplies certified lineage.
- **P5, failure injection:** one rank failing in each phase before SEAL (append, read-back,
  gather), a same-size substituted dump file, a cut log prefix, a repeated retry of one restart,
  a transient dump deleted with and without its receipt, a memory spike past budget, a tracer
  duplicated across ranks and one missing, a partial SEAL on one rank, a write failure after the
  barrier, a corrupt or partial log tail, a fork with two children of one segment, a pending
  ledger entry left at an output, and injected receive-completion failures (count and status);
  each must stop or refuse as §2 says.

- **F-01 log against an independent oracle:** a separate witness build (not the logger checking
  itself) instruments the native pre-H₂ conditional in `ComputePressure` and, at every eligible
  call and every level-L particle push, writes a census of every tracer with its owner, cell,
  class and swept box from its own code path and its own copy of the geometry; on P1, P1-prod, P2
  and P4 the logger's full per-call classes, per-ID earliest times **and UNRESOLVED sets** must
  equal the census's exactly, in order, across rank migration, periodic wrap and seams,
  removed-child seams, overlaps, coarse/fine boundaries, zero-raise owners, a tracer held in an
  unraised ghost of its owner beside a raised active neighbour, and coarse-held tracers whose
  positions are stale across fine subcycles. The dump audit (C1) is reported with
  causes. Measured so far on P2 at 5-cycle dumps (draft 4's logger): C1 0 misses; 3,884 of 17,576
  tracers raised by cycle 40; 3 stretch entries (2 distinct tracers) raised but capable at neither
  end of their stretch.
- **F-02 the between-save pulse:** for each tested cadence, injected crossings are scheduled
  after the raise and inside the raise's interval; P1's raised history must then be
  floor-affected or uncertain, a crossing scheduled before the raise must stay clean, and the
  paired history without a raise must be clean (true negative). A clean label on an injected
  crossing at or after the raise's interval stops; a certified earlier clean crossing stays clean
  when exposure comes later.
- **F-03 coverage:** total, matched and unmatched tracer mass per fixture and time, on fixed
  denominators declared before scoring, with an explicit non-vacuity test (enough assessed
  crossings and matched mass, a non-empty matched cohort), and mass-call exposure reported as such.
  **The minimum matched coverage (O-1) is predeclared before any outcome**; zero audited crossings
  or zero matched mass is not a pass.
- **F-04 rebuild:** discrete labels, keys and censor histories equal exactly between reducer,
  reference and rebuild; floats under the existing approved comparisons.
- **F-05 restart:** a run stopped after a dump and restarted from an earlier dump gives a log the
  reader joins, with the crashed lines dropped and counted, and the restarted stretches equal to
  the unbroken run's in their scientific event histories (per-ID first times and classes,
  UNRESOLVED sets, per-key counts), not in attempt-specific segment IDs or hashes. Measured with
  revision 1: without O-5's fix the join works (54,092 lines dropped) but the stretches differ,
  because the run does; with it they are equal (59,477 lines dropped), and over three chained
  scheduled restarts at 8 ranks the joined first-raise map equals the unbroken run's.

## 7. Open items for Peter (each a separate decision, after Dots' review)

- **O-1 minimum matched coverage:** the number, its denominator and its failure handling, before
  any outcome is seen. Suggested starting point to argue about: matched tracers carry at least the
  §6.3 gates' share in every assessed core, and runs below it report all first events in the core
  as unassessable.
- **O-2 caps:** log size per rank and in total, from a benchmark of the revision-3 logger at production scale; enforced before each append (§2.7): a rank
  that would cross its budget stops the whole run at once, with no SEAL (nothing is thinned or deleted).
- **O-3 untraced raised gas:** report only (as above), or add placed CELL lines in production at
  a measured cost.
- **O-4 strays:** proposed as a hard stop (HS-F2); the alternative, U for every tracer of that
  rank's stretch, is weaker and not proposed.
- **O-5 restart (finding and proposed fix, 2026-12-24, revised after Dots' 16:36 UTC review):**
  restarting floor test 1's collapse from a dump was not bitwise, in plain Enzo as in the fallback
  build: the main loop's rebuild from level 0, just before each output, flags cells while the
  top grid's ghost zones still hold what the hydro step left; a restart sets them afresh before
  its own start-up rebuild, and the two rebuilds made different grids (7 of 65; root 7,964
  particles instead of 6,066). `enzo-patch/proposed/stg04-restart-regrid.diff` sets the top
  grid's ghost-zone field values (particles untouched) just before the loop's rebuild, fails
  closed on any copy or boundary failure, and refuses untested setups. With it: the collapse
  restarted from a regular dump, and the collapse stopped and resumed through Enzo's own
  scheduled restart dump, are bitwise equal to the unbroken run; a restart that takes no step
  leaves the dump's grids unchanged. It changes the mesh near top-grid edges, so it is a mesh
  policy change for Dots' qualification and Peter's approval, not a pass of F-05. Baseline: plain
  Enzo's own scheduled restart (`CycleSkipRestartDump`) is not exact either. Native checkpoint
  mode (`FileDirectedOutput` with a `checkpointDump` file) was tried as the control: writing the
  checkpoint at cycle 35 crashed the run (segmentation fault) and left an empty hierarchy file,
  so the checkpoint cannot be read back; it is not usable as built, and its code was not debugged.
  **Fail-closed communication (after Dots' 18:00 UTC review):** the fix checks the returns of
  `CommunicationSendRegion`, `CommunicationBufferedSend`, `MPI_Irecv` and the blocking `MPI_Recv`
  (with `MPI_Get_count` against the posted size). Before `CommunicationReceiveHandler` consumes
  any buffer, the ghost refresh completes every receive it posted itself: each must be an overlap
  copy with no dependence, `MPI_Waitall`'s return is checked (with each failed status reported
  on `MPI_ERR_IN_STATUS`), every request must be null, `MPI_Get_count` must equal the size posted
  for it, and its source and tag must be the expected ones; the status's error field is not
  trusted on success. After the handler, every receive must have been consumed. Enzo's own error
  handler compares the raw code with `MPI_ERR_OTHER`, so it is not relied on. In the fallback set
  the native handler is already replaced by the ordered-receives patch, which waits with a
  checked `MPI_Waitall` and stops on failure; upstream's discarded `MPI_Waitsome` return is not in
  the build. Receive-stack capacity is checked before any slot is used: `CopyZonesFromGrid`'s
  bookkeeping (including the same-rank case) and `CommunicationSendRegion`'s post each check
  0 ≤ index < capacity first, the refresh fails if any receive is pending on entry instead of
  discarding it, and transfer sizes are checked (non-negative, within the 32-bit MPI count)
  before allocation and post. Any check failing calls `ENZO_FAIL`, which aborts every rank before any SEAL. The
  configuration is refused outside rank 3, periodic faces, PPM, no MHD or random forcing,
  problem types 8, 20, 22, 27, 30, to be bound in the start-up manifest too.
  **Two more restart findings (2026-12-24, cosmology fixture):** (a) Grackle converts its rate
  tables to code units with the units at the time it is set up; in a comoving run those depend
  on the expansion factor, and a restart set it up at the restart time, not the initial
  redshift's, so a restart diverged first in the chemistry species. With chemistry off the same
  restart was bitwise equal. `enzo-patch/proposed/stg04-restart-grackle.diff` sets Grackle up at
  the initial redshift's time on every start (a new run's start time is exactly that time, so a
  new run is unchanged, measured bitwise). (b) A dump written after the main loop's rebuild (a
  regular data dump, or the final dump of a run stopped by `StopCPUTime` or `StopCycle`) is
  rebuilt a second time on restart; in the collapse that second rebuild happened to change
  nothing, but in the cosmology it does (the subgrid size limits are recomputed from the new
  level sizes: 110 grids instead of 123 one step later). Production segments stop on
  `StopCPUTime`, so their dumps were of this kind. The restart-regrid patch now skips the loop
  rebuild on any stop, as Enzo already does for its scheduled restart dumps, so every stop dump
  holds the hierarchy that the next start-up rebuild starts from. Regular data dumps written
  mid-run remain samples and are not restart points; the driver must never resume from one.
  Evidence so far (revision-1 logs are witnesses only, not revision-3 F-05 qualification):
  - done on builds before these two fixes: 8 ranks with three chained scheduled restarts, and 2
    and 1 ranks with one, bitwise equal to the unbroken runs; injected wrong count and failed
    status abort every rank; capacity at the exact limit runs and one under it stops before
    the write; complete masks (every top-grid field with ghost zones, every refinement flag) at
    the restart time identical between the unbroken run's rebuild and the restarted run's
    start-up rebuild, at 2 ranks (16 grids) and 8 ranks (64 grids) in the collapse and at 2
    ranks (15 grids) in the cosmology; a tracer moved to exactly the right face, or two periods
    out on two axes, gives a restart bitwise equal to its hand-wrapped twin;
  - cosmology fixture: 32³ from Enzo's `inits` (production cosmology, `CellFlaggingMethod 2 4 6`,
    exponent −0.2, Jeans factor 4, `MaximumRefinementLevel 8`, Grackle with
    `primordial_chemistry 2`, the pressure floor, tracers, the floor log), with the overdensity
    threshold lowered to 1.0 so that it refines before z = 120; with both fixes a scheduled
    restart and a stop-and-resume at cycle 17 are bitwise equal to the unbroken run;
  - to do on the final binary (both fixes, pinned hash, built without trial hooks): the
    injections and capacity test again, collapse and cosmology unbroken against a chain of
    stops at 8, 2 and 1 ranks, and the remaining P5 failure injections.
- **O-6 weightless tracers with dark matter (cause found; Dots' 17:16 UTC review prefers the
  mass filter with a predeclared rounding envelope):** with dark matter particles (the collapse with
  `CollapseTestUseParticles`, one sealed start with the tracers removed for the other arm),
  tracers changed the gas and dark matter at rounding level only (density 4.7e-14, positions
  3.3e-16 after 20 cycles, 1 and 8 ranks), with identical time steps. A per-deposit witness
  (trial build) shows at every particle deposit of the first step: identical keyed tuples
  (type, ID, mass, position, velocity) of the non-tracer particles; an identical multiset of
  (target cell, contribution) pairs; no nonzero contribution from any tracer; only the order of
  the additions differs (up to 2,008 cells per call, at most 1.2e-15 relative), and in every cell
  the live-order sum stays within the standard bound γ(n−1) Σ|w| of the long-double sum (largest
  ratio 0.9992). Sorting particles before each deposit (test switch only) makes the two arms
  bitwise equal over 20 cycles at 1 and 8 ranks; it is kept as an explanatory control, not
  proposed for production. **Two separate criteria, both to be frozen before fresh stress witnesses (not approved):**
  (i) *Arithmetic witness bound*, per deposit call and cell, valid only in its stated domain:
  real*8 storage and arithmetic (`CONFIG_BFLOAT_8`, compiled without fused multiply-add: the
  sealed build's `cic_deposit` object contains no FMA instructions, checked by disassembly),
  finite normal values, sequential addition. For a field cell starting at s₀ (the native field is
  not cleared by the call) receiving n represented contributions w_i, |computed − exact| ≤
  γ_n(|s₀| + Σ|w_i|) with γ_n = n u/(1 − n u), u = 2⁻⁵³ (γ_{n−1} only when s₀ = 0 exactly); the
  contributions' own product rounding is bounded separately by witnessing the exact operands and
  operation sequence; the reference is an exact or certified-enclosure sum, not a long double
  assumed exact; a difference between the two arms uses the sum of their two bounds. Cases n = 0
  and 1, zero and subnormal contributions, signed cancellation, a seeded nonzero field, several
  grids into one target and MPI-combined targets are tested. (ii) *Whole-run engineering
  equivalence criterion*: not derived from (i) times a step count, which does not bound a
  nonlinear coupled evolution; instead, per matched output, absolute and relative thresholds for
  each physical field with near-zero handling, set from independent solver-precision and
  sensitivity controls on held-out fixtures, plus exact equality of time steps, refinement flags,
  hierarchy, (type, ID) inventories, eligibility and every discrete label; near-threshold
  fixtures show that a rounding change cannot flip a discrete outcome silently. No claim of a
  formal total roundoff bound. Results beyond either criterion stop; no relaxation afterwards; a
  qualified ordered deposit view would be a separate proposal. The 20-cycle pilot is development
  evidence only. Domain of (i), after Dots' 18:00 UTC review: every intermediate is bounded in the
  normal range with n u < 1 and no overflow; a subnormal, underflow or other out-of-domain case
  uses a certified absolute-error bound or fails hard; a seeded sum and an MPI-combined field use
  their actual operation tree and roundings, not one local serial n. For (ii), units, matched
  keys, norms (maximum and RMS), the near-zero convention, the field list, the endpoint and the
  fixtures are frozen, and the thresholds set from a separate calibration set, all before the
  independent acceptance fixtures are run; nothing is fitted to the acceptance set. Inventory
  equality between the two arms covers the exact non-tracer IDs, the tracer arm's own exact
  census and matching discrete physical decisions; the zero-mass tracers absent from the other
  arm are excluded by construction. This fixes the form only; no tolerance is accepted, and it
  never replaces F-05's exact restart gate.
- **O-7 in-level outputs:** T1 refuses outputs from inside a level (§2.5). If production needs a
  density stop or an in-level dump, sealing a bounded pending ledger, with earlier overlapping
  samples uncertain until it is finalized, is a separate proposal.

## 7a. Checkpoint phase (after Dots' 20:55 UTC review)

- **Native seal.** Every parameter file Enzo writes carries `Stg04CheckpointPhase` and
  `Stg04CheckpointReason`. Phase 1 only when the output was written in a cycle whose loop rebuild
  was skipped because a stop was known before it: reason 1 `StopTime`, 2 `StopCycle`, 3
  `StopCPUTime`, 4 a scheduled restart dump (`CycleSkipRestartDump` or `dtRestartDump`). Every
  other output is phase 0: mid-run samples, near-limit CPU-time dumps written on cycles before
  the stopping one, and anything written after a stop found later in the cycle
  (`CheckForResubmit`, the memory limit, `NumberOfOutputsBeforeExit`, file-directed stops), or by
  a restart that took no step. A dump from another build has no phase (−1).
- **Native refusal.** A restart (`-r`) from a dump that is not phase 1 with a known reason (1
  to 4) stops with an error naming both, unless its parameter file sets `Stg04RestartProbe = 1`,
  which only a scratch probe copy may do; the restart prints the phase and reason it started
  from, and "(probe)" for a probe. A probe never writes a phase-1 output, and a probe that takes
  no step skips the start-up rebuild, so its dump is the state it loaded.
- **Probe and launch in the driver.** `enzo_verify.restart_check` writes its scratch copy with
  `Stg04RestartProbe = 1` and `FloorLog = 0`, fails if the probe's output is a checkpoint, and
  compares the loaded state with the original: cycle, time, every grid's bounds, shape and
  particle count as a set, the refinement tree as (child, parent) by position (top-level chain
  included), every non-particle dataset's dtype, shape and SHA-256 matched by grid position,
  and every particle's exact bytes in every particle dataset with its owning grid's position,
  keyed by (type, ID) because dark matter and tracer IDs overlap; a repeated identity, two
  grids with the same bounds and shape, a missing required particle dataset or one whose length
  is not the grid's particle count is a failure; the original's hashes must be unchanged. A real launch
  (`enzo_chunk`, before Enzo starts) runs `enzo_output.launch_check` on the resume dump's
  parameter text: exactly one phase line and one reason line, phase 1, a known reason, and no
  probe line; otherwise it refuses. The resume dump's hashes are taken before it is linked and
  checked after Enzo exits, as before; binding the selected checkpoint to its verified
  manifest and SEAL comes with revision 3's seals (§2.6).
- **Reload comparison (`driver/reload_compare.py`, after Dots' 22:36 and 22:58 UTC reviews):**
  one bounded path for every size. Both dumps are first validated independently against one
  contract from the frozen schema of the build and role (DataLabel fields; particle index, type,
  positions, velocities, mass and the first NumberOfParticleAttributes attributes, non-prefix
  names such as `creation_time` included; shape (n,), kind, item size, and the exact dtype with
  byte order frozen from the clean witness; frozen extras): a missing, extra, wrong-shaped or
  wrong-typed dataset, a missing grid group, or particle data in a grid without particles is a
  problem before any value is read. `restart_check` takes the schema from the verifier (it is a
  required argument). The hierarchy is validated strictly before it is compared: every pointer
  line parses, names known grids and appears once; one head; no loop; no grid pointed to twice;
  every grid reached once; finite bounds with left < right, a positive shape, no shared geometry.
  Fields are hashed by grid geometry in slices of at most 64 MB. Particles are streamed per dump
  in slices of 524,288 rows into 64 bucket files by a splitmix64 mix of (type, ID); a bucket over
  128 MB is split again with another seed up to 3 times, then refused; each bucket is sorted,
  checked for repeats and hashed. Before anything is read: at most 2²⁶ rows per dump, and
  free scratch for rows × width × 2 plus a 1 GiB reserve (`restart_check` now reserves this on
  top of the reloaded dump); the deadline is checked each slice and each quarter of the buckets;
  one HDF5 file is open at a time. Tests cover a one-ULP change, repeats, missing mass, velocity
  or attribute, an extra particle dataset, float IDs, a 2-D dataset, a wrong byte order, an owner
  change, a reorder with flags, strided IDs, splits, each refusal, and loops, double parents,
  stray, duplicate and malformed pointers and unreachable grids on equal malformed pairs.
- **Revision after Dots' 23:33 UTC review:** the tree is walked once from its single head
  through both pointer kinds (a sibling keeps its parent, a child takes the grid that points to
  it), every grid must be reached, and loops among unreached grids are named; pointer lines are
  recognized after stripping, and every grid block must state its indices, bounds, file and a
  non-negative particle count once. Each bucket call removes only its own input. One guard holds
  the deadline and the scratch reserve for the whole check: the source read (`check_file` now
  reads in slices of at most 64 MB, refuses a wrong shape, kind or item size before reading,
  and continues the FNV digest across slices), field hashing (any slab size, cut down to one
  element if needed), the particle pass (also with no particles), every split and every write,
  the endpoint content comparison, and the verdict itself; a refusal ends the check. Scratch
  is checked before each write and split, and the peak reported is the bytes alive at once,
  splits included. The schema is sealed from the clean witness: the DataLabel list and the
  attribute count must match exactly in each dump, an ambiguous witness dtype is refused, and
  each extra's placement is sealed (every grid, or exactly the grids with particles, as Enzo
  writes `Dark_Matter_Density`); an extra missing where sealed, or present where not, fails in
  both the source check and the comparison. The probe's reload must be marked phase 0.
- **After Dots' 00:08 UTC review:** the guard's deadline also covers the verifier's file
  hashes and the restart check's before-hash (per file and every 64 MiB); the after-hash runs to
  the end as integrity evidence, and a deadline passed at any point, including only during that
  rehash, fails the check with its evidence kept, never a late success. Every bucket at every
  depth checks the deadline on entry, every split slice checks the reserve before it is written,
  and the reserve is checked again after the scratch is removed, before the verdict. The source
  dump's hierarchy goes through the same strict validation before Enzo is started. `check_file`
  and the endpoint content pass use the configured slab size. The seal records the raw DataLabel
  list (required additions come after the comparison), and a witness with extras must hold
  grids both with and without particles, or the placement cannot be told and sealing is refused.
- **Measured after that revision** (schema sealed from the synthetic dump itself, one
  attribute): pass in 68 s, peak RSS about 200 MB, scratch peak 2.95 GB; a one-ULP mass change
  fails; a 500 kB bucket cap with two split levels passes (4,160 splits, scratch peak 3.0 GB, 114
  s) and with one level refuses; free space falling after three looks refuses before a write; a
  4 s deadline refuses during the source read. Real cosmology reloads still compare equal under
  the schema sealed from the real witness, whose source check passes.
- **Measured, whole verifier at production size** (`t1/tools/reload_bench.py`: OutputLog,
  schema, every dataset read with Fletcher32, then the reload check, whose reload is stood in for
  by hard links under the probe's name with the grids and pointers listed in reverse order;
  schema frozen from the real cosmology witness, one attribute required): 2 × 256³ =
  33,554,432 particles (dark matter and tracers sharing IDs, 1 % of tracers flagged) on 12 grids
  (8 top, 4 children) in 4 files, occupancy 5 % to 13 %: passes in 57 s, peak RSS about 200 MB,
  2.95 GB scratch per dump (7.0 GB reserved), largest bucket 46 MB. Skewed (one grid holding
  half, IDs 64 apart): passes in 58 s, largest bucket 46 MB. A one-ULP change in one reloaded
  particle mass or flag value, or in one density cell, fails it. Forced refusals at that size: a
  bucket cap of 20 MB with no split refuses; with one split it splits all 64 buckets and passes
  (this found a bug, now fixed, where a split bucket's file was removed twice); 5 GB free refuses
  before the reload; a 15 s deadline refuses during the comparison. Real cosmology reloads (2
  ranks) still compare equal (3 to 4 s), and DD0003 against DD0004 differs in every part.
- **Measured (real build `5e09d838`, cosmology, 2 ranks):** a `StopCycle` stop dump (phase 1)
  and a mid-run sample (phase 0) each reload as a probe with the same state by that comparison
  (Enzo writes an unrebuilt reload's grids in another order, which the earlier order-sensitive
  comparison would have reported); a copy with one density value changed by one part in 10¹⁵
  is reported as a field difference.
- **Driver.** `driver/enzo_chunk.py` reads the seal of every dump it finds; `ChunkOutput`
  carries the restartable names (none given means none, fail closed); `enzo_output.resume_from`
  chooses only among verified checkpoints, never a newer phase-0 redshift or CPU-time dump, and
  refuses a cycle whose verified dumps have different phases; when a chunk leaves no verified
  checkpoint, `segment1` keeps the earlier resume point and the files stay held; segment 1's end
  must itself be a checkpoint. Deletion and rollback paths still key on the resume point, which
  is now always a checkpoint.
- **Measured (cosmology fixture, 2 ranks, final build with the seal):** `StopCycle` at 17
  (reason 2), `StopCPUTime` at 40 s (stopped at cycle 20, reason 3; the near-limit CPU-time
  dumps at cycles 18 and 19 are phase 0) and a scheduled restart at 17 (reason 4) each restart
  bitwise equal to the unbroken run at cycles 20 and 22; a mid-run sample (cycle 15, phase 0) is
  refused and runs as a probe with the override; the last dump after
  `NumberOfOutputsBeforeExit = 3` is phase 0 and refused.
- **Scientific phase (proposed convention, for Peter's decision with the tests and limits;
  Dots recommends it, 21:49 UTC):** every planned scientific sample in the chunked production
  method is a synchronized pre-rebuild phase-1 stop dump: the z = 30 transition, every transient
  1.1 and 4.4 Myr point, each kept redshift, the endpoint and every dense T2b point. The plan
  (§2) already makes these chunk-end stops, so no extra files are written. Each such endpoint
  must take the pre-rebuild `StopTime` branch itself (not an ordinary redshift output at the
  target before another stop); a planned sample that is missing or not phase 1 is rejected,
  never replaced by a mid-chunk or near-limit phase-0 dump, which stay engineering evidence; an
  unplanned early phase-1 checkpoint is a restart point only. T2b's cadence test downsamples
  one dense trajectory at the shared times and the same phase; T2b's outputs shared with T2 are
  compared separately, and any time-step or schedule-dependent difference is reported as such,
  not as a cadence miss. Floor and gas fixtures choose one phase and use it, with the same
  time-step schedule, in both paired arms; restart equivalence is compared after the same single
  rebuild in both arms.
- **Measured (real adapter and runner, build `5e09d838`, cosmology fixture, 2 ranks;
  verification stubbed to accept every dump, so only the choice is tested):** chunk 1, its
  `StopCPUTime` pinned at 8 s, wrote phase-0 dumps at cycles 0, 2, 4, 6 and 7 (7 a near-limit
  CPU-time dump) and stopped at cycle 8 with a phase-1, reason-3 dump, which became the resume
  point. Chunk 2 restarted from it and exited on `NumberOfOutputsBeforeExit = 9` after nine
  phase-0 dumps (cycles 10 to 26); the runner failed with "left no restartable checkpoint" and
  kept cycle 8 as its resume point, all ten dumps held. With 4 or 5 outputs before exit, chunk
  1's near-limit dumps used up the count before its stop, so it too left only phase-0 dumps and
  was refused the same way. Asking the adapter to restart from one of chunk 2's dumps is refused
  before Enzo starts; that refusal first left the resume dump's hard links in the new attempt
  directory (where `scan` would list them) and its files read-only, and now comes before any
  link or permission change (new test).
- **Measured, z = 30 hand-over (build `5e09d838`, cosmology fixture, 2 ranks, data dumps every
  10 cycles, `CosmologyOutputRedshift[0] = 30`):** segment 1 (final z = 30) stopped on its time
  limit at cycle 95 and wrote a single dump there, `RedshiftOutput0000` at z =
  29.999999999999993, sealed phase 1, reason 1: the requested redshift output is the stop dump
  (it is written before the rebuild, and Enzo then skips its final data dump), so no second dump
  of another phase exists at that time in this configuration. `dumps_in` and `resume_from` pick
  it as segment 1's end. Started by hand from the newer-looking cycle-90 data dump (phase 0),
  Enzo refused (rc 134, "Restart refused … phase 0"). Restarted from the z = 30 stop with
  `CosmologyFinalRedshift = 25` (Enzo recomputes StopTime from it on restart), segment 2 reached
  z = 25 at cycle 104 at the same StopTime as an unbroken run to z = 25, with the same 726 grids
  in the same tree and 36,864 particles; a second identical restart is bitwise equal to it at
  cycles 100 and 104 (state and every dataset). The unbroken run is not bitwise equal: its z = 30
  output lands at z = 29.99995 (time 13.4806376 against 13.4806036), because Enzo clips dt to
  1.0001 × the time to an output redshift but exactly to StopTime; after that its steps differ
  (cycle 100 time 15.6276448 against 15.6276055) and top-grid densities at z = 25 differ by up to
  3.6 × 10⁻⁴ relative. So a paired comparison that crosses a planned sample must stop exactly
  there in both arms (the proposed phase-1 stop convention); an ordinary redshift output is not
  at the same time as a stop at that redshift.
- **Late restarts and the particle order (build `5e09d838`, cosmology fixture, 2 ranks):** a
  matched-schedule control (segment 2 from the z = 30 stop, stopped by `StopCycle = 100` and
  resumed to z = 25, against segment 2 run straight through) was not bitwise equal, and with a
  dump every cycle the two already differed one step after the cycle-100 restart (same grids and
  tree; at most 2 × 10⁻⁸ relative in HeIII, 3 × 10⁻⁹ in velocities, 2 × 10⁻¹³ in energies; no
  floor events). The same held for a second segment-2 restart at 97, for a segment-1 restart at
  cycle 90 (z ≈ 33) compared at the z = 30 stop, and at cycle 92 with Grackle on and with it
  off. Two identical runs are bitwise equal at every dump to cycle 92, but a run that writes a
  dump every 10 cycles differs at 92 from one that writes none. Cause: every dump write re-sorts
  each grid's particles in memory with `SortParticlesByNumber`, a quicksort on the number alone,
  and dark matter and tracer numbers overlap, so the order (and with it the rounding of later
  deposition sums) depends on whether and when a dump was written or read. The earlier exact
  chains were all early (cycles 10 to 40). Proposed `stg04-particle-order.diff` keeps particles
  in one canonical order by (type, number) after every rebuild and in the writers. Build
  `0b4b6197` (fallback set plus the grackle patch plus this one): to cycle 92, no dumps, dumps
  every 10 cycles, and a stop at 90 resumed to 92 are all bitwise equal (`compare_dumps`, state
  and every dataset); at cycles 10 and 40 it holds the same state as before, particle by
  particle. The earlier 1-, 2- and 8-rank chains and mask witnesses were on the build without it
  and are to be rerun on it. Also seen: a stop that falls on a cycle with a regular dump (cycle 90
  with dumps every 10, cycle 97 with dumps every cycle) writes one dump, phase 1, reason 2.
- **Revision after Dots' 03:12 UTC review:** the canonical sort now also runs on entry to
  `RebuildHierarchy` and just before its particle mass flagging deposit, as well as at its end
  and in the writers; it scans first and returns without allocating when the grid is already
  in strictly increasing (type, number) order, and stops the run on a repeated (type, number)
  in one grid, both in the scan and after sorting (revised again after the 03:53 UTC review:
  `long long` merge indices, 12 bytes per particle of extra memory, writer reorders printed and
  counted; see `enzo-patch/proposed/README.md`). Build `35853876`: to cycle 92, no dumps,
  dumps every 10 cycles, and a stop at 90 resumed to 92 are again bitwise equal. The sealed
  configuration must have `OutputParticleTypeGrouping = 0` and no active particles (to be bound
  in the generator's checks).
- **Staging guard (replaces the counter-only fix; tightened after Dots' 03:53 UTC review):**
  `enzo_chunk.staging_guard` accepts only Enzo's native output layout, literally:
  DataDumpDir/Name `DD`/`DD`, RedshiftDumpDir/Name `RD`/`RedshiftOutput`, RestartDumpDir/Name
  `RS`/`restart`, `GlobalDir = .` exactly, no LocalDir or extra dumps, every other output mode
  stated and off (restart, history, tracer, interpolated, global, subcycle, density and
  first-time-at-level dumps), whole-number counters up to 9000, finite redshift slots with
  integer indices, and a staged dump named exactly `DD####/DD####` or
  `RD####/RedshiftOutput####`. Aliases such as `./DD` (which Enzo would join to the same
  directory), paths, shared or digit-ending name prefixes and custom redshift names are refused
  before anything is linked. The data counter is raised past a staged DD number in the
  restart's own copy, and a pending redshift slot whose index is the staged RD number is
  refused. The copy Enzo reads is checked again after it is written and must pass with nothing
  left to raise, or nothing starts. The same guard requires the particle-order preconditions
  (`order_problems`). Through the real adapter on the patched build: a `StopCycle = 6` stop
  with no regular dump that cycle wrote `DD0001` with `DataDumpNumber = 1`; the restart from it
  wrote `DD0002`, all 8 resume files are unchanged by hash, and the runner kept `DD0001` as its
  resume point (the zero-step restart's own dump is phase 0). `t1/tools/adapter_collision.py`
  writes `evidence.json` on every leg, success or failure, with the commands and the source
  hashes before and after.
- **Witnesses on the revised patch (Dec 25, local only):** build `7d3382ce` (long long merge
  indices, writer reorders counted): both fixtures stopped and resumed on 8, 2 and 1 ranks
  (collapse 12/24/36/40 and 37/40, cosmology 10/20/30 and 17/30) equal the unbroken runs at
  every common dump; a 2-rank cosmology chain stopped at 30, 60 and 90 and run to the z = 30
  stop equals the unbroken run at every common dump except the stop cycles 60 and 90, where
  the stop's phase-1 dump is written before the loop rebuild and the unbroken run's scheduled
  dump after it (by design); z = 30 → 25 from the segment-1 stop, interrupted at 97 and 100,
  equals the straight run at z = 25 (cycle 104). Writer reorders were reported only on 2 and 8
  ranks, all on the temporary combined top grid that `CommunicationCombineGrids` builds for
  output (`ParallelRootGridIO = 0`), never on 1 rank; build `025602ad` sorts that grid where it
  is built: 40 collapse cycles on 8 ranks with no writer reorder and every dump equal in value
  to `7d3382ce`'s. Through the real adapter on `025602ad`, restarting the z = 30 dump
  `RD0000/RedshiftOutput0000`: a pending slot 0 (which resolves to RD0000) is refused before
  anything is linked; with slot 0 consumed and slot 1 at z = 27, Enzo wrote `RD0001`, `DD0010`
  and `DD0011` in new directories and all source files are unchanged by hash
  (`t1/tools/adapter_redshift.py`, which writes `evidence.json`). Sort cost
  (`t1/tools/sort_bench.cc`, the same algorithm, one core shared with other runs): an
  already-ordered grid of 67 million particles is checked in 0.1 s with no allocation; a fully
  shuffled one sorts in 50 s with 12 bytes per particle of extra memory, as designed. Late
  tests on `025602ad` (cosmology, 2 ranks, to cycle 92): no dumps, dumps every 10 cycles, and
  a stop at 90 resumed to 92 are bitwise equal, with no writer reorder and no repeated
  identity in any log.
- **Parameter grammar and durable qualification (after Dots' 06:45 UTC review):** the guards
  read the settings they check only from canonical lines (`enzo_chunk.grammar_problems`): each
  at column 0 as `Key = token`, stated once, with no triple quote (after which Enzo stops
  reading) and no line of 511 characters or more (Enzo splits them); redshift slots are
  canonical integers 0..499 (`MAX_NUMBER_OF_OUTPUT_REDSHIFTS`) with -1 or a finite z ≥ 0; output
  modes are off only at their native disabled values (int 0; float 0 or -99999). The same checks
  run on the resume dump, on the parameter copy Enzo reads, and on a first chunk's text before
  anything is linked. The restart matrix was rerun on `025602ad` with
  `t1/qual/qualify.py`, one pair at a time inside a disk budget, each restart from the phase-1
  dump the run's own OutputLog names for its stop cycle; every record
  (`t1/qual/records-025602ad/`, written atomically and read back before raw output is removed)
  holds commands, binary, fixture and IC hashes, every dump's file hashes, cycle, time,
  redshift and phase, both runs' per-cycle (dt, time) schedules, the restart sources' hashes
  around each edit and restart, per-log writer-reorder and repeated-identity counts, and the
  `compare_dumps` verdict at every common cycle (same phase: matched and required equal;
  different phase: diagnostic). All nine pairs pass (collapse and cosmology on 1, 2 and 8 ranks,
  the late chain to z = 30, the late test to cycle 92, z = 30 → 25 interrupted at 97 and 100):
  every matched point equal, schedules identical, sources unchanged by their restarts, no
  writer reorder or repeated identity. Mask witnesses (`t1/qual/mask_qual.py`) on `c00f956c`,
  which is `025602ad`'s source plus only the trial mask hashes
  (`enzo-patch/trial/stg04-trial-masks-on-final.diff`), both fixtures on 1, 2 and 8 ranks: the
  unbroken loop-rebuild and restarted start-up-rebuild hashes are equal as multisets (flagged
  cells 1,588 / 1,345 / 1,723 collapse, 170,052 / 170,095 / 170,130 cosmology).
- **Native tokens and executable coverage (after Dots' 10:01 UTC review):** the whole
  parameter text must be printable ASCII with tabs and newlines (a full-width digit that Python
  reads and sscanf does not, a carriage return or other control byte, is refused); a protected
  token may not hold `//` or `#` (read_params cuts at `//`, `%s` does not: `GlobalDir = .//..`);
  line length is counted in bytes; only the indexed families take an index; counters and slots
  use ASCII digits. The launched first-chunk file is read back and checked as written.
  `qualify.EXPECT` fixes each pair's matched, diagnostic and one-arm cycles, end cycle and
  schedule range before it runs; `qualify.gate` checks a record against them (also offline,
  `t1/qual/check_records.py`, which passes the nine earlier records and lists the fields they
  lack), new records keep the full schedule maps, every hash map after each restart, the
  launched parameter hashes, the source revision and the frozen schema's hash, and a rerun
  moves an earlier pair's output aside instead of deleting it. New records on `025602ad`: no
  ordinary dumps against dumps every 10 cycles, both to cycle 92, equal at 0 and 92 (`late0`);
  the real adapter's DD collision regression and its z = 30 redshift regression (source made on
  the same build: RD0000 at cycle 95, phase 1 reason 1; pending slot 0 refused before linking,
  slot 1 restart wrote RD0001 and new DD folders), source hashes unchanged.
- **Gates that recompute (after Dots' 10:46 UTC review):** `qualify.strict_gate` checks a new
  record against the plan (`PAIRS`: ranks, stops, final; planned leg logs) and recomputes from
  the record's own inventories: matched, diagnostic and one-arm cycles from the dump lists;
  each comparison point's paths and phases against them; each restart source as the phase-1,
  reason-2 dump of its planned stop cycle at its logged time; hash maps unchanged across each
  restart and equal to the inventory; schedule keys, values and digests from the retained maps;
  zero writer reorders and repeats in every planned log; binary, fixture and revision hashes as
  values; for s2, the start source equal to l2's passing end dump. Raw output is removed only
  after the record is written, the directory synced, the record read back and passed by the
  strict gate, with free space left. `test_gate.py` holds 24 tampered copies of the late0 record
  (empty maps with stale summaries, deleted counts, a removed matched dump, planned restarts
  missing, stops and restarts both deleted, and others) that must and do fail; a missing record
  fails `check_records.py`. Older records are reported as legacy scope and never become
  eligible for deletion. `mask_qual.py` now parses every mask line in full, takes the loop
  rebuild's lines after its field-loop lines at the stop dump's own time, and checks the flag
  keys against an independent census: every grid at levels 1..MaximumRefinementLevel-1 in the
  hierarchy of the unbroken run's scheduled dump at the stop cycle (written right after that
  rebuild; stops moved to scheduled cycles 35 and 15), plus one root tile per rank whose active
  cells cover the top grid. Six new records on `c00f956c` pass (`mask2_*`; census 8 / 16 / 64
  collapse, 166 / 190 / 252 cosmology); 11 tampered copies of one fail.
- **Memory budget (sealed plan input; revised after Dots' 12:40 UTC review):** the build's word
  sizes (8-byte `int`, `float`, `FLOAT`, `PINT`; 4 attribute slots) give 72 + 8A bytes per
  particle, 120 bytes per `particle_data` transfer record and 16 bytes per particle for the
  canonical sort. **The production plan sets `ParallelRootGridIO = 1`**, so no combined top grid
  is built: each rank writes its own grids, and a write's extra is, summed over ranks, the
  writer's sort of the largest grid plus `Grid_WriteGrid`'s field and particle scratch (16 + 24
  bytes per particle, 8 bytes per cell per field written at once and per derived field); about
  1.5 GiB at 8 equal tiles of the planned size. With `ParallelRootGridIO = 0` (the qualification
  fixtures), the root's construction (combined fields, twice for data and restart dumps; each
  tile's region buffer; then each tile's 120-byte records plus the old and the reallocated
  combined arrays alive together), the combined sort and the write are bounded separately and
  their maximum taken, with every sender's region and particle buffers counted live: about
  11.6 GiB extra for 8 equal tiles at the planned size, 15.3 GiB for a dump, which would not fit
  yixin. Rank-local rebuild sorts never overlap a write and are a separate maximum.
  `driver/memory_budget.launch_problems` refuses bad or incoherent inputs (non-finite, negative,
  fractional or boolean counts, a missing rank, tiles off the topology, the wrong word sizes),
  binds the plan's `ParallelRootGridIO` and attribute count to the launched file, reads RAM
  (MemTotal or the cgroup limit) and memory already in use fresh before every launch, and refuses
  past 85% of RAM. A plan's running peaks are either its conservative allowance, accepted only for
  a run's first launch, or measured on the same build and rank count, with the measured write
  high-water not above the model's projection. `driver/run.py` runs this check in the gate before
  every chunk, and the T3 test shows the pause with Enzo never started.
- **Sealed restart dumps:** a dump is sealed once, just before it becomes the resume point: its
  whole directory listed (only regular files of that dump; anything else refuses), every file's
  size and SHA-256, its checkpoint lines and the build's hash in a canonical manifest created
  once (an existing seal is never overwritten, and a second seal must match byte for byte), the
  manifest and the dump made read-only, and the manifest's SHA-256 journaled. Before every
  restart the runner checks it live against the journal (manifest bytes, canonical form,
  identity, build, exactly the listed files, sizes, hashes, no write bit, checkpoint lines), and
  the adapter refuses a restart that was not checked just before or whose launch-time hashes
  differ from the sealed files. A dump that cannot be sealed is evidence and nothing is promoted
  (`driver/dump_seal`, `test_dump_seal`).
- **After Dots' 13:02 UTC review.** Memory: the plan must name the build and the exact MPI rank
  count launched (`build_runner` refuses otherwise), every running peak and grid size positive;
  `ParallelRootGridIO`, `ParallelParticleIO` and `NumberOfParticleAttributes` are in the native
  grammar, and the plan's I/O setting and attribute count must be stated, exactly, in the file
  Enzo reads at each launch (the generated text first, the resume dump's file later). Whether a
  launch is the first is read from disk (any attempt directory), so a driver restarted after a
  failed first launch needs measured peaks; a measurement carries the full plan it was taken
  under, a record hash, the same build and ranks and running peaks, and its high-water is
  compared with the projection computed here, never a given one. The plan file is bound by its
  SHA-256 on the command line. Seals: the wall and deadline checks now come after sealing; a seal
  is made only from the verifier's own hashes of exactly the bytes that passed; it names the dump
  by its full path under the run's root (two attempts' DD0001 are two seals; outside or linked
  paths refuse); `check_seal` keeps the file map from the very bytes it authenticated, and the
  launch uses that snapshot once, listing the whole directory again; dump files and directories,
  the manifest and the journal's directory are synced before anything is released.
- **Exact sample schedule:** `driver/sample_schedule.sealed` takes every segment-2 save from
  `common/grid.schedule` with the exact stop string the generator writes, and a digest;
  `check_sealed` recomputes it. Each chunk's launched text must stop at its save byte for byte,
  with only output slot 0 and no periodic or other output; saves go in order; a dump is taken as
  a save only at that redshift, phase 1, reason 1. All 159 generated chunks pass.
- **Output slots and two native samples (after Dots' 13:20 UTC review):** save i is written by
  output slot i, so its sample is RD{i:04d} and the next chunk, staged from it, asks for slot
  i + 1 only; the staging guard passes for consecutive saves and refuses the old slot-0 form.
  `CycleSkipDataDump` and `dtDataDump` are in the native grammar. A sample is bound to its time
  equal to its StopTime, its own stop redshift equal to the save's, its redshift within 10⁻⁹, its
  slot's directory and name, and a cycle past its source's. Native witness on build 025602ad
  (`t1/tools/segment2_witness.py`, record `segment2_witness.json`; fixture schedule z = 30 → 28
  → 26): a sealed z = 30 redshift source (cycle 95), chunk 1 to RD0001 (cycle 99, z = 28) and
  chunk 2 to RD0002 (cycle 103), each launched through the real adapter with `require_seal`,
  each launched copy passing `chunk_problems` and the staging guard, each sample passing
  `dump_problems` and sealed before the next launch; and chunk 2 split at a StopCycle checkpoint
  (DD0020, cycle 101, phase 1 reason 2, slot 2 still pending), resumed from its seal to RD0002,
  equal to the unsplit RD0002 in all 819 datasets. Every source was unchanged by hash.
- **Segment-2 runner (`driver/segment2.py`):** journals done saves, the resume (a save or a
  sealed phase-1 checkpoint of the current chunk), held and evidence; each launch is chunk
  next_index, from a live-checked seal, through `chunk_adapter` (permitted edits only; the launch
  check runs `chunk_problems` and `staging_problems` on the copy before Enzo starts); every dump
  verified, a failed peer, a phase-0-only or wrong sample, a seal failure or a late seal moves
  nothing. Native witness (`t1/tools/segment2_runner_witness.py`, record
  `segment2_runner_witness.json`, file-hash verifier stand-in): saves 1 and 2 on the fixture
  schedule, chunk 2 stopped by a real StopCPUTime (40 s) at cycle 102 (DD0021, phase 1 reason 3,
  slot 2 pending; the cycle-101 phase-0 dump DD0020 held and never used), resumed to RD0002 at
  cycle 103, equal both ways under `compare_dumps` to the earlier unsplit RD0002 from the same
  source bytes. The earlier two-sample witness's endpoints are also equal both ways under the
  same comparator (`segment2_witness_compare.json`), every dataset bit for bit.
- **Segment-2 runner, after Dots' 14:15 UTC review:** the journal (identity: schedule digest,
  build, run) holds done, resume, pending, verified-but-unpromoted, held, evidence, deletion
  receipts and interrupted attempts; a verified dump stays journaled as verified until the single
  promotion write; the launch's inventory is journaled before the attempt is closed, and a failed
  launch's partial dumps are scanned into evidence; each step first reconciles an attempt a crash
  left open (charged once), keeps pending as evidence, verified as held and anything unknown on
  the volume as evidence, then runs the gate, one absolute deadline, and a live seal and metadata
  check of the resume; all wall time is charged once per attempt before it is closed. Selection
  refuses any redshift output but slot i's, a sample with a later dump or a same-cycle peer that is
  not phase 1 and state-equal, and a checkpoint that is not a phase-1 DD stop at the last cycle
  with only slot i pending at save i, its stop at save i and its time and redshift strictly
  between the resume's and the save's. start checks the transition's seal and its phase-1 reason-1
  z = 30 metadata; load refuses another run's journal, a changed schedule, a stale cycle or time,
  a foreign or unauthenticated resume or save, and broken order. An obsolete checkpoint is
  deleted only after promotion and a fresh seal check, with a receipt; a failed deletion keeps it
  held. Tested offline at five crash points (inventory, verify, seal, promotion, release), each
  reloaded from the journal file and run to the end with nothing lost.
- **Segment-2 runner, after Dots' 14:29 UTC review:** the same native predicates at start, load
  and every step: the transition (phase 1, reason 1, z = 30, time equal to its stop, cycle and time
  as journaled), each save (`dump_problems` against the previous save's cycle and time, now also
  requiring a strictly later time, plus its journaled cycle and time) and a checkpoint resume (a
  phase-1 DD cycle or CPU-time stop inside the next chunk, only that slot pending at that save,
  its stop at that save, its time strictly between the last save's and its own stop, its redshift
  between theirs); load also refuses a done list past the schedule, a checkpoint after the last
  save, a repeated path and an adapter of another build. `complete()` reconciles an attempt left
  open after the last promotion (charged once by key, then closed) and inventories the volume. A
  release journals its intent (path, digest, sealed file names) before deleting; a crash between
  is reconciled from what is on the volume (all gone: deleted; all present: kept; some: partial,
  kept, never resumed). After a launch the attempt is scanned and any unrecognised output is
  evidence and refuses the launch; a gate or resume check that uses up the deadline stops before
  the launch. Tested with sealed but ineligible checkpoints, an edited earlier save, a sample
  earlier than its source, a partial HDF5 file, a slow gate, death after the last promotion and
  after its charge with a keyed ledger on disk, and death after or partway through a deletion.
- **After Dots' 14:44 UTC review:** a checkpoint or sample chosen from a checkpoint resume must
  also follow the immediate resume (later cycle and time, lower redshift) and share its stop time,
  so a second checkpoint cannot step back up in redshift or carry another stop. A release needs a
  nonempty file list from an authenticated seal; the callback is given exactly those names, and
  the receipt is reconciled against the same names after syncing the directory and its parent; an
  intent naming a save, the resume, evidence, a path not held, or no names is refused; files back
  in place read as kept. `delete_sealed` refuses an empty or odd list and syncs the directory
  after unlinking. Attempt numbers go past 999 (attempt-1000 and on). The terminal tests use the
  production keyed ledger (`run.Ledger`).
- **Integration hardening (after Dots' 14:57 UTC review):** a release intent is authenticated
  against its seal manifest alone (digest, path, exactly the names), whether or not the files
  remain; an altered intent is refused. `delete_sealed` checks every name before unlinking any. A
  path released as deleted is no longer counted as known: if it appears again it is evidence.
  Directories created for a seal are synced with their parents. `run.build_segment2` wires the
  runner for T2, T2b or the main run: one run root shared with segment 1, the run's keyed ledger
  on disk, the real verifier (its hashes seal each chosen dump, bounded by the attempt's one
  absolute deadline), the memory budget on the file each chunk reads (never the first-launch
  allowance), and a space gate for one more sample and one checkpoint above the margin;
  `run_segment2` steps until every save is done and requires `complete()`. Tested with the real
  verifier on synthetic Enzo-shaped dumps: two saves, then a new process that loads the journal,
  finds the run complete and charges nothing again; refusals for another rank count or build in
  the plan, a short space gate and an allowance-only memory plan, with Enzo never started. The
  reducer and reference pass are not wired (they need the Enzo snapshot reader).
- **Segment-2 production wiring, after Dots' 15:14 UTC review:** each chunk's StopCPUTime comes
  from `stop_budget` with the measured chunk phases (`verify_s` covering verification and
  sealing) against the wall cap and the time left, and the runner's absolute deadline bounds the
  adapter's launch as well as the verifier; an unpinned chunk with no phases is refused, and a
  pinned stop is for fixtures only. The real comparator (same frozen schema and scratch) checks
  same-cycle peers. The executable's SHA-256 is computed and must equal the named build. The
  memory plan's static part (all but the fresh RAM and in-use readings) is fixed at build: every
  gate checks the live plan against it and the launched rank count. The run identity in the
  journal binds the schedule, build, role, ranks, plan digest, sizes, schema digest, write check,
  transition and whether the schedule is a fixture, so a resumed run with another plan, rank
  count or write check is refused. Space is checked on the run and scratch volumes for two
  samples, one checkpoint and one partial write above the margin. Every verdict (with its restart
  result) and stop budget is appended to a durable log. Tested: two unpinned saves with recorded
  budgets, a budget too short (no launch), an equal and a differing same-cycle peer, refusals
  for another plan, build, executable, fixture schedule in production, missing phases, a short
  scratch volume, a plan that changes to 4 ranks after build, an allowance-only plan, and resumed
  runs with another plan, rank count or write check.
- **Segment-2 bounds, after Dots' 15:27 UTC review:** the wall cap (finite, positive, at most a
  day) also sets the runner's interval, so it bounds each attempt's absolute deadline and the
  promotion check; a pinned StopCPUTime is refused outside a fixture; the cap, the phases (with
  their basis) and whether the stop is pinned are in the run identity. The comparator gets the
  attempt's absolute deadline, the clock, the free-space source and the limits, and its own guard
  checks the deadline before reading and uses the free-space source, so a comparison that reaches
  the deadline is refused and nothing is promoted. The executable's SHA-256 is checked again
  before every launch and reload. A journal whose first save is not the identity's transition
  (path and seal digest) is refused. Every log record carries the run identity's digest, and
  verdicts, comparisons and stop budgets their attempt, chunk and dump paths; a new log's
  directory is synced. Tested: a one-hour cap refusing a launch that a day cap promotes, bad
  caps, a production pin, a comparison at the deadline, a changed executable, a resumed run with
  another cap or phases, and a journal with another first save. Still open with the measured
  plan, reader and CLI: the measurement record and topology binding, the role's own generator
  config and full schema provenance in production, and the volumes' real usage limits.
- **T2b schedule and runner (local):** `sample_schedule.t2b_from_t2` builds T2b's sealed
  schedule from T2's sealed schedule and the first sampled E1 time through the generator's
  `t2b_plan`: save 0 is T2's transition or last kept save before the event, then a dense save at
  each 0.275 Myr point to about 10 Myr past it (every T2 1.1 Myr point in range included). It
  names its source (T2's schedule digest and save) and the E1 time, and its output slots start
  after the source's index, so chunk 1, staged from T2's RD of that index, never asks for the
  staged number. `check_sealed_t2b` rebuilds it from those inputs. `run.build_t2b` reads T2's
  journal (T2's identity on the generator's T2 schedule, the same build), takes T2's journaled
  save at the plan's start, authenticates its seal, hard-links its files (never copies; inode
  checked, another filesystem refused) into T2b's own run root and reseals them there, then runs
  segment 2 with T2b's own journal, 8-hour ledger and log; the identity names T2's schedule,
  save and seal digest. Tested: a full T2b run (40 dense saves) from T2's kept save 52 with an
  idempotent restart, T2's files untouched; refusals for another run's journal, another config
  or build, an unverified start, a changed T2 dump, and a T2b schedule outside T2b. Open: binding
  the E1 time to T2's reduced record, and comparing T2b's outputs shared with T2.
- **T2b production checks, after Dots' 16:13 UTC review:** the E1 time must be a finite number
  of Myr after T2's transition and no later than z = 16, refused before any grid is built.
  `run.t2_source_problems` requires T2's whole journal: every state field, T2's identity on the
  generator's schedule with the same build and no fixture schedule or pinned stop, a unique save
  prefix 0, 1, 2, ... anchored at the identity's transition, each at its scheduled sample path,
  cycles and times increasing, reaching the start save, whose native metadata is T2's save after
  the save before it (or the z = 30 transition) and equal to its entry. A sparse journal is
  accepted only with `fixture_t2=True`, which the identity records. T2b's output must be distinct
  from T2's and neither inside the other. Staging is crash-safe: an existing staged directory may
  hold only the sealed names, each a hard link to T2's very file (device and inode); missing
  links are made, anything else (an identical copy, an extra file) is refused, nothing is copied
  or deleted, and the directories are synced before the reseal. Tested: each refusal, the sparse
  fixture path, a stage resumed after one link, and an identical copy or extra file refused with
  T2's dump untouched.
- **T2b source history and stage containment, after Dots' 16:33 UTC review:** every save in
  T2's journal is authenticated from its own seal manifest (`dump_seal.sealed_manifest`, which
  works after a sample's files are released): the journaled digest, this build, and checkpoint
  lines that are a phase-1 redshift stop at that save's redshift and at the entry's cycle and
  time. Times must be finite strings, digests 64 hex, `fixture_schedule` and `stop_pinned`
  exactly false, and the resume either the last save or a checkpoint after it. The start dump
  is authenticated before its parameters are read. Before anything is made or linked, T2b's out,
  run root, `start` and the staged directory must be plain directories at their own paths (no
  link), the run root must not overlap T2's, and every existing staged entry is checked before
  any missing link is made. Tested: the positive run over 52 sealed history dumps; a NaN time,
  a swapped seal digest, a save sealed at another time, an identity without the flags, a resume
  that is not the last save; and a linked `start`, run root or out, with nothing made outside.
- **Pre-write path containment, after Dots' 16:51 UTC review:** `dump_seal.plain_new_path` is
  checked before T2b's out and run root are made (the deepest existing ancestor must be at its
  own real path, so nothing is created through a linked parent), and `dump_seal.plain_ancestors`
  before any seal directory or seal is written or read (the run root at its own real path, every
  existing directory below it on the seal's path plain); `stage_start` checks the reseal's path
  before any link. Tested: a missing out under a linked parent and a linked seal directory are
  refused with nothing made in either target, and the shared seal helper refuses a linked seal
  directory.
- **Segment-2 analysis step, first increment (Dots' Dec 25 design answer, option A):**
  `driver/processing.PairProcessor` makes one save's pair (reducer and reference, each from the
  dump's snapshot and that pass's record for the save before), wraps each record in an identity
  envelope (run identity digest, save index, seal digest, pass, configuration digest, previous
  record digest of the same pass), checks product coverage and agreement both ways, commits both
  through the record store with the containing directories fsynced, reads them back, and returns
  the pair entry with both digests. `Segment2Runner` owns the order: before chunk j every save
  through j - 2 is processed, in order (`_process_through`); a pair that fails is set aside as
  evidence and made once more from the dump, and a second miss is a run failure; `drain()`
  processes the rest and `complete()` needs every save processed. On reload, interrupted commits
  are recovered and every journaled pair is re-authenticated from its records (never a flag); the
  first that does not hold, and every later one, is set aside and replayed from its dump. Tested
  with synthetic passes: order and drain, a disagreement retried once, a second miss stopping the
  next chunk, missing products, a death with one record half-committed, a damaged record
  replayed with every later pair, a pair checked under another run's identity, and a journal
  with pairs refused by a runner without a processor. Not yet: overlap of processing with the
  next chunk (supervised worker, combined memory, wall accounting, the 24-hour cap), release of
  a processed transient under the retention gate, the real reader and passes wired in
  `build_segment2`, the full replay of chain.Driver's stand-in cases, and the E1 binding.
- **Analysis step, durable checks (Dots' Dec 26 09:57 UTC review):** every try is journaled as
  started, with its own charge key, before it runs, and its outcome with the pair entry after;
  a save has at most two misses across restarts, and two misses are a terminal failure kept in
  the journal. A try a death left started is reconciled first: a committed pair that holds is
  adopted (nothing recomputed, its key charged once by the ledger), otherwise it counts as an
  interrupted miss. Each candidate record and the verdict are written durably under
  `records/attempts/<save>-<try>/` before they are judged, so a rejected or partial pair is kept;
  store evidence and divergence copies never overwrite an earlier one. Before either pass reads a
  save, its live files are authenticated against its journaled seal; a mismatch stops the run
  with no records and no next chunk. A journaled digest is the SHA-256 of the stored file's
  bytes, which must be the canonical form of what they hold. Tested: a restart after the first
  and after the second miss, a death between charge and journal, a death inside a pass, kept
  rejections, repeated cuts for one name, an edited dump and an extra file, and a reformatted
  record.
- **Analysis step, narrower fixes (Dots' Dec 26 10:19 UTC review):** every try outcome, a
  changed source included, is charged under the try's key before it is journaled; a restart
  after that charge refuses the changed save at load. The previous save's records are read
  through the same strict stored-bytes check as on reload, and the runner re-checks the previous
  pair before each try: a pair that no longer holds is set aside with every later one and made
  again from its dump, and that is not a miss for the next save. Each try has its own directory
  under `records/attempts/`, named by its journaled key, which is never reused; every candidate
  and the pre-commit comparison (which names the candidates' paths and digests) is created
  exclusively and published by a link, so a cut try's temporary stays as it was. Tested: a
  source change charged also when the process dies after the charge, a predecessor reformatted
  between two saves, and a damaged good record whose replay is cut while writing a candidate,
  then completed by its own new try.
- **Analysis step evidence and refused reloads (Dots' Dec 26 10:37 UTC review):** a candidate's
  bytes are written to completion (a short write is continued), fsynced, and hashed from the
  retained temporary and again from the published copy; the comparison lists, for each
  candidate, the path and digest of the copy actually retained, or "not published" with no path
  where publication failed, and such a try is a miss. A reload refused because a save no longer
  matches its seal still charges, once under its key, each try a death left started; nothing is
  read. Tested: a short-writing writer, a failed publication of the reference candidate, and a
  cut before the charge followed by a changed seal.
- **Analysis step, second increment: release of processed transients (condition 3):** after
  the pairs through save j - 2 are processed, and again in the drain, each processed save that
  the run's deletion gate (`retention`, `gates.deletion_allowed` for the role) allows, which is
  neither the resume nor evidence nor a retained kind, is released: its pair is re-checked, its
  live files authenticated against its seal, the intent (path, digest, names, bytes allocated,
  bytes free before) journaled, the files deleted, and a receipt journaled with a fresh
  free-space measurement on the run's volume. An unconfirmed or partial deletion stops the run.
  The save stays in the journal, marked released; on reload it is checked from its seal manifest
  (digest, build, phase-1 redshift stop at its cycle and time, a transient), and its pair must
  still hold: a pair lost after its dump was released is terminal, never replayed. A pair entry
  now lists its products, so a released save's pair is checked without its dump. Tested: two
  transients released with confirmed receipts while the transition and the kept save stay, a
  reload of released saves with nothing recomputed, a lost record after release, a gate that
  holds everything, an unconfirmed deletion, a death between intent and deletion finished from
  the volume as kept and then released, and a pair failing its re-check at release.
- **Condition 3 hardening (Dots' Dec 26 11:16 UTC review):** a pending release intent is checked
  at reload from the journal and its seal manifest, never from its live dump, and closed from the
  volume against its own baseline; only a confirmed full deletion resolves it. A partial deletion,
  a deletion not confirmed by the fresh free-space measurement, an attempted deletion that left
  every file, a refused release (the dump no longer authenticates), or a second intent for one
  save is an unresolved condition 3, journaled on the save, which stops every later step, drain
  and completion. Before any release the whole pair prefix through that save is re-checked; a
  prefix that fails is dropped and replayed, except that a released save in the suffix makes the
  run fail with nothing set aside (live as on reload), and no chunk launches unless condition 2
  holds after the releases. The intent records the files' actual allocation on the volume
  (blocks x 512), not their logical size. Save 0 and every retained kind are never released,
  whatever the gate says, and an intent naming one is refused. Tested: cuts after one unlink,
  after every unlink and after the measurement; no space rise and a failing delete staying
  stopped across reloads; a record damaged after its release while running; logical size below
  allocation; and a gate that allows everything.
- **Condition 3 completion and proof (Dots' Dec 26 11:35 UTC review):** a pair prefix that fails
  at release is remade and the release goes on in the same call; if the remade prefix still does
  not hold, the run stops. No chunk launches, no drain succeeds and `complete()` is false while a
  save the gate allows is unreleased (a policy hold owes nothing). Every release record that is
  not a confirmed full deletion stops the run, including a refused intent that names no valid
  save; only a reconciliation that found every file and no attempt is marked retryable. A save
  marked released counts only when its receipt is proved: the same receipt in its release
  record, its seal manifest authenticating with a nonempty inventory, a positive whole-byte
  allocation, no names left and free space risen from the baseline by that allocation. Tested:
  a one-time failed re-check remade and released before the next chunk, a prefix that never
  holds stopping before the next chunk, an owed release blocking completion until the drain
  makes it, an unmatched pending intent, and confirmed receipts with bare flags, too little
  space or names left.
- **Analysis step, third increment: the real reader and passes in `build_segment2`:**
  `run.Analysis` holds the run's frozen analysis inputs (floor provenance, production run, the
  reader's Mode and write-time identity, the reducer's Config, the reference options, the
  tolerances and products, the deletion gate's evidence and waiver, and the run's own retained
  saves); its digests are in the run identity. `build_segment2` builds the pair processor from it
  (`readers/enzo.read_snapshot`, `reducer/pipeline.reduce`, `reference/record.build`), the run's
  deletion gate (`gates.deletion_allowed` for the role, dense T2b saves as transients, the run's
  retained saves held) and a free-space reading of the run's volume. A production segment 2
  (not a fixture) needs an Analysis with real passes, a complete floor provenance and a run linked
  to it; replacement passes or readers are for fixtures only. Tested: a fixture run processing
  every save and reloading without recomputation, the run's gate per role, the production
  refusals, and the real reader and both real passes on a synthetic Enzo-format dump (labelled
  as such) agreeing, with another simulation's dump refused.
- **Analysis inputs bound and frozen (Dots' Dec 26 12:12 UTC review):** a production Analysis is
  made only by `Analysis.from_launch`: the floor provenance and the run come from their own bytes
  under the frozen launch record (`readers/floor.load`), and the reducer's Config is built from
  them. `build_segment2` refuses it unless it came from the launch record, the reader mode is the
  production mode, the floor, the run and the write-time identity name the driver's own build,
  the write-time identity is the run's (with a simulation UUID), the reducer's Config is on the
  same floor and run, and a named product policy is used with no fixture callables. Every input is
  deep-copied when the Analysis is made and only copies are handed out or used; the digests in
  the run identity cover each pass's configuration with the floor, run and product policy, the
  mode, the write identity, the tolerances, the retained saves, the gate's evidence and waiver
  and the launch record, so a resumed run with any of them changed is refused. The production
  product inventory (`stg04-v1`) comes from the snapshot alone: the dump-level records and one
  per tracer; it is journaled losslessly (tuple keys stay tuples) and bound into both records'
  identity. Tested: every binding refusal through the production build, inputs changed by the
  caller after construction, a changed gate, policy or tolerance on reload, tuple-key products
  through the journal with the dump present and released, a forged inventory, and a product
  missing from both passes.
- **Launch, frozen inputs, census and adoption (Dots' Dec 26 12:33 UTC review):** the
  constructor takes no launch digest: only `from_launch` hands it the launch, T1 and run-manifest
  bytes, which it keeps; `build_segment2` takes the driver's expected launch digest and the
  production check requires the kept launch bytes to hash to it and to load to exactly the
  Analysis's floor and run. The reader mode must pass its own check, the reference options must
  agree with the reducer on decision redshifts and minimum group size and name no floor, run or
  history of their own, and the write-time identity's simulation UUID must be the one in the
  run's own authenticated transition dump. No attribute of an Analysis can be set or removed
  after it is made; a named product policy is resolved from its name at construction and cannot
  be combined with a callable. The `stg04-v1` census, from the native snapshot and the frozen
  settings alone, adds a unit record per tracer at a decision redshift, a host per
  friends-of-friends group, and with chemistry a core and a labelled region per component of the
  E1 and label cuts over the active leaves; census kinds are exact both ways, and each record's
  essential fields must be present or named with a reason in its own `unavailable`. A committed
  pair is adopted after a death only on the journaled try's own comparison, which must be
  canonical, name that save and try, have agreed before the commit, and list complete retained
  candidates whose bytes hash to both stored records. Tested: a substituted self-consistent
  launch, no expected digest, a direct construction, a forged launch argument, a failing mode,
  other decision redshifts, the transition's simulation UUID, every attribute replaced or
  deleted, each census kind omitted from both passes, a key beyond the census, essential fields
  gone from both, the real zero case without chemistry, and an older, copied, disagreeing,
  altered or non-canonical comparison and a changed candidate.
- **Frozen policy and record contract (Dots' Dec 26 12:56 UTC review):** the `stg04-v1` policy
  object is immutable (slots, no setting or deleting, read-only schema mappings copied in when it
  is made); an Analysis keeps its own and hands out a detached copy, and the identity digests the
  whole schema and settings (decision redshifts, minimum members, mandatory fields, exact kinds,
  the floor record and the tracer weight). Production also requires the reference's aperture
  radii and shell width to be the reducer's, and the policy's settings to be the reducer's
  Config's. The policy's contract from the snapshot (chemistry, tracer masses, tracer ids,
  species, DM count, redshift, run fields) is journaled with the inventory and bound into both
  records, so it holds after the dump is released. Each record is checked against it:
  identification, geometry, membership, provenance and decision fields are mandatory and never
  accepted as unavailable; a tracer's chemistry or mass may be unavailable only when the dump has
  none; a core's aperture diagnostics only when its aperture is empty; a host's diagnostics with
  a reason; P2 is deferred with its reason; every reason is nonempty; and the inventory, floor,
  run, weight, region and chemistry records must hold the dump's and the run's own values.
  Tested: every policy attribute set on the copy and on the run's own, the read-only schema, the
  module's table replaced after construction, other radii or shell width, prohibited unavailable
  labels on both passes (unit, core members, host centre, an empty reason, chemistry denied in a
  dump that has it), each fixed record empty on both, wrong inventory, run, weight, region and
  chemistry values, and the journaled contract with genuine permitted absences.
- **Detached settings and native absence (Dots' Dec 26 13:20 UTC review):** the policy keeps the
  floor record and the tracer weight as canonical text, and its chemistry fields, optional
  aperture fields and region names as its own tuples; settings() and Analysis.digests() return
  fresh deep copies every call. Where the snapshot's contract says a native input is absent (no
  chemistry, no tracer masses), each tracer must name the field unavailable with a reason and
  give no value for it; each tracer's region must be one of the four names, and the region
  record's four counts must equal the counts of the tracers' own regions. Tested: mutation of
  nested floor, weight, schema and retained saves through settings() and digests() before and
  after the processor is bound; invented chemistry, a value beside its reason and an invented
  tracer mass on both passes; swapped region counts with the total kept; a region name outside
  the four; and genuine absence through the journal and after release.
- **chain.Driver replay and the run's one retry (Dec 26, after Dots accepted the analysis step at
  13:39 UTC):** replaying chain.Driver's stand-in cases through the one runner showed that
  Segment2Runner raised at its first failure, where the design (one check retry, then one run
  retry) and chain.Driver allow one retry from the last verified dump. The runner now journals
  its failures; `advance()` and `finish()` (used by `run_segment2`) journal a first failure (a
  chunk that crashed, a dump that failed verification, an analysis that missed twice, a drain
  failure) and the next call is the retry: the launch resumes from the last verified save with
  the failed launch's dumps kept as evidence, and an analysis that missed twice gets two fresh
  tries from its dump, its earlier tries and verdict kept. The second failure raises
  `segment2.Terminal` and stays the end after a restart; a sealed dump that changed and a record
  lost after its dump's release are terminal at once. `test_chain_replay` maps every test of
  `test_driver` to the runner test that carries it or to the reason it does not apply (shared
  code, segment 1, or the deferred overlap and reservation), checks that the map is complete and
  that each named runner test exists, and replays the run-level cases: a normal run, a killed
  pass, a second miss, an Enzo crash, a verification failure, a second failure across a restart,
  a fresh process after a journaled failure, the drain's rule, and a changed sealed dump. One
  case keeps the runner's own rule by Dots' 11:16 UTC review: a release that does not complete is
  a lasting stop, not a failure to retry.
- **A failed launch counted durably (Dots' Dec 26 14:03 UTC review):** a launch's failure is
  journaled, under its attempt id, before the attempt is charged and closed. On recovery an
  attempt a death left open that promoted nothing is the run's failure, counted once under its
  attempt id however often recovery runs; a cut after a durable promotion is no failure; an
  interrupted analysis try stays under its own check rule. After the second failure no launch is
  made, by step() or drain() as well. Tested: cuts inside the launch (the driver killed), before
  classification, after the failure is journaled and after the charge, each followed by a second
  failing launch (two failures, two distinct attempts, then no third launch) and by a good run
  (one failure); a cut after a promotion; and chain.Driver's killed-driver resume. The replay map
  now names each chain case's kind (replayed, runner rule, partial, shared, deferred, segment 1)
  with explicit `module:Class.test` identifiers, all of which are checked to exist; live memory
  accounting and watcher sampling and stops during chunks are deferred to the supervised overlap.
  The run-wide retry history across the segment 1 to 2 transition is for the full-chain
  integration.
- **A run that has ended settles its last launch (Dots' Dec 26 14:25 UTC review):** `advance()`
  and `finish()` entering a run with two journaled failures first reconcile the launch a death
  may have left open (charged once under its attempt id, closed, the volume inventoried), with no
  new launch or analysis, then raise `Terminal`; when that cleanup cannot finish (Enzo may still
  run) the second-failure verdict stands, the open marker is kept, and the reason is given
  beside the verdict. `complete()` is never true for an ended run. The cut hook after a
  failure is journaled is now a true cut (no charge, no close). Tested: true cuts after the
  first and the second failure is journaled (the marker left open and uncharged, then charged
  exactly once on reload, two failures under two attempts, no third launch, `complete()` false),
  an unsettled last launch, and the killed-pass replay with the reducer and with the reference.
- **No launch over an open attempt (Dots' Dec 26 14:46 UTC review):** after recovery reconciles
  and charges an attempt, a close that does not confirm (its processes may still run, or cannot
  all be listed) pauses the run with the marker kept, and recovery pauses whenever an in-flight
  record is still open; step() also refuses to launch while one is open, and a refusal from the
  adapter's launch is neither charged nor followed by a close. On a run that has ended this
  becomes the second-failure verdict with the unsettled reason. Tested on the retry path and the
  terminal path: a successful reconciliation followed by a refused close launches nothing, keeps
  the marker, charges the attempt once under its key, and a later confirmed close lets the retry
  complete or the terminal verdict stand without the unsettled reason. Segment 1's runner
  ignores the same return value; a guard inside the adapter's launch is left for a segment-1
  change, because segment 1's test wiring launches attempts in a row without a close.
- **Segment 1 and the shared adapter own their attempts (Dots' Dec 26 15:07 UTC answer):** the
  adapter refuses to launch while an in-flight record is open, before it allocates an attempt,
  with `segment1.OpenAttempt` (a `StopRun`), the one refusal known to come before a launch;
  segment 1 and segment 2 treat only that refusal as "nothing started" and charge or close
  nothing for it. Segment 1 requires every close to confirm (the adapter's close returns true and
  no record is left open), in its ordinary path and on recovery; a close that does not confirm
  pauses with the marker kept, and the transition dump is never handed on while a record is open,
  also once the endpoint has been promoted. The adapter tests and the segment-1 runner tests that
  launched attempts in a row now close each attempt, or wire the runner's close, as the runner
  does. Tested: the adapter's refusal (nothing allocated, the record unchanged), a pre-launch
  refusal that charges and closes nothing, a refused close after the endpoint's promotion (pause,
  nothing handed on, then reconciled and closed with no second debit and no new launch), and a
  refused close on recovery (pause before any launch, then one new attempt and the old key
  charged once).
- **Segment 1 refuses before preflight (Dots' Dec 26 15:45 UTC review):** after reconciliation,
  segment 1 starts no new attempt's preflight (gate, budget, rescan, resume seal) while an
  in-flight record is still open, whether no reconcile is wired or it found nothing; the old
  record is neither charged nor closed. An attempt's charge and close are for the record it made
  itself (none was open before it); a preflight refusal is charged unkeyed. A launch that failed
  and whose close does not confirm raises its own failure with the unsettled close beside it,
  keeps its evidence and marker, and the next call pauses on recovery with no launch and no
  second debit until the close confirms. Tested: an open record with no reconcile and with a
  reconcile that finds nothing (the gate never asked, the ledger and the record unchanged), a
  preflight refusal with no record (charged, under no key), and a failed launch whose close is
  refused twice and then confirms.
- **Candidates and publication split (overlap step 1, Dots' Dec 26 16:12 UTC design answer,
  item d):** `PairProcessor.make` is the worker's part: it writes only attempt-scoped files (the
  two candidates, the diagnostic comparison and last a completion manifest binding the save, the
  try, the seal, the predecessor digests, the inventory and each candidate's path and SHA-256),
  never a canonical store. `publish` is the parent's part: the try's own canonical, complete
  manifest for this save and seal, made on the current predecessors; each candidate's bytes hash
  to it; the live dump is authenticated again and the predecessors' stored records too; the
  inventory and both-way comparison are made again (the worker's verdict is diagnostic only);
  then both stores are committed and the entry checked. `run` is `make` then `publish`. A try a
  death left started whose worker finished is adopted only through `publish`. Tested: the
  worker's files are exactly its own try's four, no store written; publication refuses another
  try's or a copied manifest, another seal, a changed dump and a re-hashed disagreeing
  candidate; a parent that died after the worker finished is published on reload without the
  passes running again; a stale manifest of another try is never adopted.
- **Publication checks the inventory itself (Dots' Dec 26 16:49 UTC review):** `publish` reads
  the authenticated dump and makes the inventory and contract itself; a manifest listing another
  one is refused before either store is written, and the parent's own inventory is what the
  entry journals for checks after release. The manifest must have exactly its fields and types
  (save, try, seal, predecessor digests, the encoded inventory and contract, each candidate's
  path and digest, completion) or it is not evidence. On the adoption path a changed source and a
  changed predecessor keep their meaning (the run stops; the prefix is replayed), any other
  refusal leaves the try interrupted, and every outcome is charged under the try's key before the
  journal is saved. Tested: a common omission on both candidates with every hash made afresh, a
  changed contract likewise, malformed manifests and a malformed candidate through a runner
  restart (interrupted, charged once, the next try publishes its own records), a source changed
  after the reload before publication (terminal, charged once, nothing published), and a changed
  predecessor on adoption. The manifest's schema check is total (Dots, Dec 26 17:13 UTC): any
  shape, mixed-type keys included, gives a refusal inside the parsing boundary and never an
  exception; tested through a runner restart with the existing debit assertions.
- **Worker ownership (overlap step 2a; Dots' Crosswalk answers, Dec 26 16:12 and 16:25 UTC;
  review 21:59 UTC):** the analysis worker has its own durable record (worker.json), apart from
  Enzo's in-flight record, moving through intent, spawning (written just before Popen), running
  (pid, session = pid, start identity), ended (charge fixed once from the original start) and
  settled (the parent has debited it under the key); each write is flushed, renamed and the
  directory flushed, and a record not of its state's exact shape raises (never "no worker").
  Its marker is STG04_WORKER=<record path>#<nonce>, fresh per record. Startup containment: the
  worker's first act, `gate()`, sets the kernel's parent-death signal, checks its parent, and
  waits at most the startup window (60 s from spawning) for its own bind, else exits having
  touched nothing; an unbound spawning record is resolved only after the window and a margin
  with nothing marked, an intent at once. Ownership: each candidate is pinned by a pidfd and
  counted only if it is still alive after its /proc reads: a process with the marker, or a member
  of the worker's session while the leader is gone or is the bound worker; anything unreadable is
  unknown and pauses. Signals go only through freshly pinned pidfds; no bare pid or group is
  signalled. The deadline runs from the original start, min(24 h, budget left then), and a spawn
  at or past it is refused. Only a settled record is closed: archived no-clobber (an identical
  replay accepted, a different archive refuses), the directories flushed, then removed and the
  segment directory flushed. Wall time is the union of intervals. Second revise (Dots 22:17
  UTC): containment starts between fork and exec (parent-death signal, parent check; the
  controller is the subreaper of the worker's orphans); the gate and the controller both refuse
  a bind at or after min(startup window, absolute deadline); marker-free members count only
  while the identity-proved leader is pinned and alive, are unknown once it is gone, and an empty
  scan is accepted only when the kernel reports the worker's group empty; a running-origin
  ended or settled record must carry its identity and any other must not; the archive and
  segment directories are flushed on every route, a replay included, before the open record is
  removed. Third revise (Dots 22:36 UTC): every pin is closed exactly once on every path; the
  controller waits for exited members only inside the authenticated group (the identity-proved
  leader pinned and alive, re-checked before each wait; the leader itself left to its Popen, or
  waited directly only when it is an orphan of this controller), so no other child's exit status
  is ever taken. Step 2b wires this into the segment-2 runner.
- **The gated analysis worker (overlap step 2b-1):** with `analysis` set, the segment-2 runner
  makes each pair in a worker process (driver/analysis_worker.py) instead of in-process: the
  worker program's first act is the gate, then it checks the spec against its own record (key and
  save), builds the processor from the spec's factory, and runs only `make` (exit 0; a failed
  make 1; an unusable spec, record or factory 2, before any make). The parent begins the record
  from the try's own start (so the charge and the deadline run from it), refuses with no budget
  left, waits for the worker, reaps it at its absolute deadline, and once the record reconciles
  publishes with every check made again; a failed or timed-out worker is one check miss under the
  existing rule. The try is charged under its key once and the record is then settled and
  closed. Before any launch, adoption, release or success (step, drain, complete, the analysis
  loop and every release), an open record must reconcile and be bound to a journaled try of its
  own save; its fixed charge is debited under that try's key (a key already charged is not
  charged again), then it is settled and closed; anything else pauses. In 2b-1 the parent waits
  for the worker; 2b-2 runs it beside the next Enzo chunk. Revised after Dots' Dec 27 04:13 UTC
  review: (1) the worker is reaped at a work deadline that keeps a reserve (a quarter of the
  allowance, at most an hour) inside the try's absolute deadline; its exit is observed without
  being consumed, and an exit first seen at or past the work deadline is late; the parent writes a
  durable verdict (exit, timed out, late, stray, outcome) before reconciling, publishing or
  counting, and publication is fenced at the absolute deadline; a restart adopts only under an
  "ok" verdict and the same fence. (2) The try's one charge is the runner's, under its key, for
  the whole try (worker, parent checks, publication or recovery); the record is settled only
  after it; with no budget left no try is journaled; a worker run needs its budget and ledger.
  (3) The record carries its binding (the try's start, run, path, seal, predecessors), the spec
  carries the record's nonce and that binding, the worker refuses any other, and the parent
  requires the binding to match the journaled try; a runner without its worker never passes an
  open record or a worker's started try. (4) Typed exits (dump changed 3, predecessor changed 4)
  are claims the parent re-checks: confirmed, terminal or replayed; unconfirmed, a miss. (5) The
  leader is waited for last, by its own Popen, after its group's dead members (anchored); live
  descendants after its exit are reaped and make the verdict ineligible; the controller's
  subreaper setting is undone when the record closes. Second revise (Dots 04:35 UTC): a verdict
  counts only when it matches its own record (open or archived) in nonce, finite deadline and
  spec digest, and its outcome agrees with its exit and flags; it is written once (an identical
  replay accepted). The spec's body (every input, the factory and its arguments, the try's start
  and run) is hashed into the record's binding, and the parent requires that binding, the
  record's start, path and predecessors to equal its own for the journaled try. Every commit,
  and the check after read-back, is fenced; the parent then writes an on-time acceptance
  receipt naming both digests, and on restart stored records are the try's only with that
  receipt (otherwise a miss, set aside). A worker try's debits are journaled before the ledger
  is charged; a recovery after the try's own debit is charged under its next recovery key, so no
  interval is lost or doubled. The budget is checked again just before the try is journaled, and
  the reserve is at least three grace periods. On reload, the worker's ownership and binding are
  settled before any shared record is touched or anything debited; step, drain and complete
  settle it before the launch's own recovery, and no launch is made over a record not yet
  closed. Cleanup waits are bounded in real elapsed time and by the absolute deadline; an early
  exit before the bind is collected; the undoing of the subreaper is checked. Third revise (Dots
  04:56 UTC): a worker try ends in one resumable order: the decision is journaled with the try
  still started, a miss's records are set aside, the time is debited, the record is settled and
  closed, that cleanup is debited, and only then the outcome, its pair entry and any terminal
  verdict are saved together; a death anywhere resumes the journaled decision. Debit intents live
  in the run's try debit log (bound to the run's identity) beside the journal, so a refused
  reload's debits are fixed too, and every interval is charged once under its own key. A try
  journaled but never begun (the budget gone at the durable start, or a death before the worker
  began) is "not launched", not a miss. Archived records are bound to the journaled try and the
  current spec as open ones are, before any mutation. Stored records are the try's only with an
  authenticated "ok" verdict and a whole receipt and seal: the receipt is stamped before the
  acceptance boundary (the deadline less a margin), and the seal, written only after the
  receipt was durable before the deadline, makes the acceptance final; a death between them
  leaves none. Verdicts, receipts and seals are checked for exact types and time order, and
  never raise. Cleanup waits are bounded by the time left before the deadline. Fourth revise
  (Dots 05:21 UTC): (1) a journaled pass is only an intent to finish with its proof: on replay
  the entry, a terminal record bound to the try, its own "ok" verdict, a whole sealed receipt
  naming the entry and the stores themselves are checked again, and anything missing or
  contradictory ends the try as a miss with its records set aside, never as a pass or as "not
  launched"; a held prefix needs each worker pass's proof too, so no dump is released over a
  lost one. Archived records count only once settled, and anything left of a worker (record,
  archive, spec, verdict, receipt, seal, revocation) means it was begun. A worker try is
  journaled with the predecessor it began on; a try whose predecessor was dropped before it was
  finished (on reload or by a prefix check) ends as "predecessor changed", its records set
  aside and its worker record resolved, before any other try. (2) One acceptance boundary: a try
  is complete when its receipt (stamped before the deadline less the margin) is durable and a
  clock read after that is before the deadline; past it a revocation is written and nothing is
  accepted. The margin is fixed in the record's binding when the try begins. The seal records
  that check, the receipt's exact digest, the deadline and the margin; it attests a completion
  already made, its write is finalization charged to the try, and it never decides acceptance,
  so live and replay agree; a death before the seal leaves no acceptance. (3) The debit log is
  checked whole before any debit or outcome: keys in order, finite seconds exactly equal to
  contiguous intervals from the journaled start, and the ledger's own takings for the try
  (which now records each key's amount) exactly the logged ones; anything else pauses the run.
  A try's accounting ends when its final journal save is durable: the save stamps its time,
  and the interval to the moment the save returns is debited after it; after a death in
  between, the closing interval runs to the reload (more, never less). Fifth revise (Dots
  05:46 UTC): (1) every save's `pair_of` names the exact try that made its pair (worker or
  in-process); one check of a processed pair (its records against the predecessor, the link
  to a passed try of its kind, and for a worker's pass its whole proof and closed accounting)
  is used on load, before the next try, for the prefix and before any release. A save with no
  link is an older in-process pair only with no worker try and exactly one passed try. A broken
  link or proof is a broken pair: remade from its dump, or terminal (with nothing changed) when
  the dump was released. (2) A try's accounting is closed by an explicit marker written with
  its closing interval in one write of the debit log after the final journal save returns;
  nothing is inferred from timestamps; a final try with no marker is closed once, on reload to
  the reload's clock. (3) The run's ledger (version 2) is checked whole on every load, charge
  and budget read: budget, identity (the role), unique keys each with a finite, non-negative
  amount, unkeyed time and an older ledger's keys as an explicit baseline, and the total
  exactly the baseline plus the amounts; the file must equal the process's state; each charge
  flushes the file and its directory. Sixth revise (Dots 06:11 UTC): (1) every analysis
  pass first checks the whole held prefix, also when no new try is due: the earliest pair that
  does not hold, with everything after it, is dropped and remade, or the run stops before any
  change when a released save is in that suffix; tries orphaned by the drop end next, keeping
  their own predecessors, charged and archived. (2) A worker pass's accounting is closed only
  when authenticated: the whole debit log checked against the ledger as it is on disk (every
  ledger query re-reads and checks the file), a marker naming the last interval, and every
  logged interval taken at its amount; anything else pauses, so nothing is released and no
  success is returned. Binding the ledger to the run's immutable identity, one ledger across
  segments and the overlap, is the full-chain and 2b-2 gate.
- **s2 start source:** the prior record must be the accepted one by its bytes' SHA-256 (or a
  format-3 record passing the strict check), its end a reason-1 redshift stop at a finite z = 30
  within 10⁻⁹, and both staged copies must equal it before any edit or launch.
- **Failed-chunk controls (Dots' 03:12, 01:07 UTC):** through the real scanner and runner, a
  same-cycle pair whose redshift copy fails verification, mid-segment and at the end, and a
  chunk ending on phase-0 saves only (one or two at that cycle), each raise, keep the earlier
  resume and lineage, promote no final, release nothing, keep every file, and reload the same
  state from the journal (`test_enzo_chunk`).
- **Save numbers:** Enzo's end-of-run dump is written with `DataDumpNumber` not incremented,
  unlike CheckForOutput's dumps, so a restart from it writes its first dump under the resume
  dump's own name (seen natively: a `StopCycle` stop at 90 with no regular dump that cycle, whose
  restart wrote `DD0001` again). In the adapter's layout that name is the directory the resume
  dump is hard-linked into. `enzo_chunk.next_numbers` now raises `DataDumpNumber` or
  `RedshiftDumpNumber` in the restart's own copy of the parameters past the resume dump's number
  (file names only; new test). The adapter's time-limit stops were written by CheckForOutput in
  the real runs and were not affected.
- **Same-time mixed phase, synthetic negative control** (Dots, 01:07 UTC): the real adapter's
  scanner and the real runner, with a fake Enzo that forces a phase-1 data dump and a phase-0
  redshift dump on one cycle, once mid-segment and once at the final redshift: the runner fails
  ("left no restartable checkpoint … dumps of cycle N have different phases"), keeps the earlier
  checkpoint as its resume point and lineage, journals that, sets no final, releases nothing and
  keeps all three dumps on disk as held files (`test_enzo_chunk`). Native runs have not written
  such a pair: at z = 30 the requested redshift output was itself the stop dump.
- **Still to do:** a positive matched-schedule control, native same-phase coincident writes if a
  configuration produces them, the transition at z = 30, the run-sheet's
  stop, space and timing models for any extra write, and binding the time-step schedule (dt is
  clipped at `StopTime` and at output redshifts, so a test with extra outputs or shorter chunks
  must impose the same schedule in both arms).
- **Masks:** `t1/maskcmp.py` now takes the exact 17-digit time, fails on any unparsed line,
  duplicate key, empty category, missing or extra key, count other than the expected top-grid
  and flag-grid counts, or differing hash, and exits non-zero. The trial hash now aborts on a null
  flagging or baryon field instead of skipping it, and mixes the grid rank and dimensions, the
  field count and each field's type and element size into the hash. Rerun on the rebuilt trial
  build (collapse fixture, scheduled restart): 2 ranks, 2 top-grid field hashes, 16 flag hashes
  and 1,345 flagged cells equal; 8 ranks, 8, 64 and 1,723 equal; no FAIL line in any run. The
  null-field abort itself is not exercised by these runs (source-reviewed only). Witness record:
  trial build from `/tmp/lopt/src/enzo-fbm` (fallback set plus `trial/stg04-trial-masks.diff`),
  collapse fixture `t1.enzo`, `STG04_TRIAL_MASKS=1`; unbroken run `mpirun -np N enzo t1.enzo`;
  scheduled run with `CycleSkipRestartDump = 37`, then `mpirun -np N enzo -r RS0000/restart0000`;
  compared with `maskcmp.py UNBROKEN.err RESTARTED.err T --top-grids N --flag-grids 8N` at the
  restart dump's own InitialTime, T = 5.3951251431432086 (N = 2) and 5.3986446044520271
  (N = 8), with the counts passed explicitly (one top grid per rank and eight flag fields per
  rank, as the unbroken run has at that time; they are taken from that run, not derived
  separately). These whole-allocation hashes are diagnostic; the
  exact native state comparisons stand separately (Dots, 00:30 UTC).

## 8. Stop rules and costs

- Any of HS-F1 to HS-F4, F-01 or F-02 failing: stop. F-05 not exact: stop (O-5 decides the build).
  F-03 undercoverage and F-04 mismatch are non-passes too, never a pass with a note.
- Caps (O-2) are enforced before each append, counting crash tails, the tracer map's memory, the
  file system's free space and every rank's cumulative bytes.
- Insufficient disk or time for the log at the cap: stop and report; nothing is deleted to fit.
- If the log route fails its qualification, Peter chooses among a denser cadence, field and core
  feasibility only, or ending the fallback.

| Item | Estimate (Duet's machine, 4 cores) |
|---|---|
| Floor log revision 1 patch and reader | written and tested locally (draft 4); revision 3 is design only, to be implemented and remeasured |
| Reducer rules and the §3 cases | about a day |
| P1 tuning and paired runs, P1-prod | about half a day |
| P2 (40 cycles, 8 ranks) | about 9 minutes per run with revision 1 (log 4.7 MB without CELL lines); revision 3's cost and size remeasured before caps |
| P3 | seconds |
| Rebuilds at the four plan schedules and comparisons | about an hour |
| T1-F hard stops on the fallback build | about stage A's own time |

Each item gets a cap on wall time, ranks, memory, peak disk and retained evidence before it runs.
