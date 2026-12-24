# STG-04 T1: the §6.2 fallback with a production floor log (draft for Dots, not approved)

Draft 5, 2026-12-24 (drafts 1 to 3 at 13:50, 13:54 and 13:58 UTC, sampled-only; draft 4 at 15:42 UTC; this one after Dots' 15:45 UTC review: §2b, §3, §5, §6 revised). Peter chose this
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

## 2. Data contract (readers)

- `readers/floor.Floor` gains an explicit **FALLBACK** mode beside PATCHED (UNPATCHED stays
  refused). FALLBACK requires the approved decision's identity (Peter's message and the T1-F record
  SHA-256), the fallback binary's SHA-256, the run, the cadence, and a **complete floor log** read
  by `t1/floorlog.read_floor_log` (below). `phi_c` must be `None`; any number is an error.
- `readers/enzo.Mode` gains `floor="fallback"`: chemistry, inventory and identity checks unchanged;
  the `Floor_Colour` field must be **absent**; `FloorLog = 1` and `FloorLogCells = 0` must be in
  every dump's parameters (production); either missing means a wrong run.
- Every reduction that reported φ writes `phi: "inapplicable"` and carries F and U (§3).
- The mode is an enumerated value checked by equality; provenance binds Peter's decision, the
  failed stage A record, T1-F's acceptance, the binary, ICs, configuration, the floor parameters,
  the run, the cadence, the verified dumps and the log files' SHA-256 per rank. No mixed modes.

**The log** (one file per rank, `floor_log.<rank>.txt`, appended):

| Line | When | Fields |
|---|---|---|
| START | each start, new or restarted, every rank | t, cycle |
| FLOOR | each PPM call on a grid where the floor raised some cell | t, dx, raised cells (ghosts included), raised active cells, their mass, tracer hits, strays, CELL lines |
| CELL | witness only (`FloorLogCells = 1`), one per raised cell | t, x, y, z, active, ρ, p unfloored, p floored |
| RAISED | before each dump: every tracer raised since the last dump on this rank | id, its earliest raise time |
| CHECK | each dump, every rank, lines or none | t, cycle, FLOOR, RAISED and CELL counts |

"Raised" is the floored pressure above the same `ComputePressure` with coefficient 0, so the H₂
γ correction applies to both alike. A tracer hit is a tracer whose position lies in a raised cell
of its grid at that call, ghost zones included (between the particle push and the next rebuild a
tracer can sit just outside its grid's active region); a tracer of the grid outside it altogether
is a **stray**. The reader refuses a missing rank, a line before the first START, a count that
does not match its CHECK, a FLOOR at or after its CHECK's time or before the previous one, a
RAISED id out of order or repeated, a RAISED time with no FLOOR line that counts tracers, tracer
hits without RAISED lines, CELL lines cut short or inconsistent, ranks with different CHECK
sequences, CHECKs that do not match the dumps one for one, FLOOR lines before the first dump,
and any non-finite value. A later START must name a CHECK of the segment before it (the restart
dump); what that segment wrote after that CHECK is dropped and counted. (`t1/test_floorlog.py`,
16 cases.)

## 2b. Log revision 2 (proposed design after Dots' 15:45 UTC review; not yet code)

This replaces §2's log once Dots accepts the design. Every item answers a point of the review.

**Eligible calls and their keys (review item 2).** `grid::SolveHydroEquations` sets two globals
before its solver call: the level and the level's cycle count. An *eligible call* is a call of
`SolvePPM_DE` with `UseMinimumPressureSupport` on and `level > MaximumRefinementLevel − 1`; every
other hydro call is *ineligible* and only counted. Every eligible call writes one CALL line,
raised cells or none, with its key: rank, a per-rank call counter (strictly increasing), level,
the level's cycle count, the grid's left edge and dimensions (17 digits), the grid's time and
dtFixed, and the hierarchy's grid number on that level. Before any access the call checks rank
3, the dimensions against the field sizes, positive finite cell widths and dt, finite positive
density and energy in every active cell, and the return of **both** `ComputePressure` calls; the
build refuses `EOSType` other than the ideal gas, `HydroMethod` other than PPM, cosmic rays,
magnetic fields and any other pressure term (the second call is read-only only on that path).
An independent counter in `EvolveLevel` counts eligible and ineligible hydro calls per level;
each CHECK carries both counts and the log's CALL count, and they must agree.

**Two predicates per cell (review item 1).** In each eligible call, per cell: *branch*, the
ideal-gas branch's own test replicated with the build's types and order (p0 = max((γ − 1) ρ e,
tiny) < pmin = C (γ − 1) ρ², before the H₂ correction), and *final*, the floored pressure above
the unfloored one after it. The CALL line counts cells with branch only, final only and both,
active and ghost apart. The censor uses the **union** (branch or final), and any cell with one
but not the other is also listed (its key, the two pressures and the branch inputs) so that
rounding cases are seen, not assumed. The dump test (C1) becomes an audit: each mismatch is
reported with its cause (cell removed or changed before its next call, rounding at equality),
never waived, and it is not a hard stop.

**Ownership at every eligible call (review item 2).** Each eligible call counts this grid's
tracers: in an active cell, in a ghost cell only, outside the grid (stray). Hits are kept in
two classes: **active** (the tracer's cell is active and raised) and **ghost-only** (its cell is
a raised ghost cell), each with its own earliest time per ID (RAISED_A and RAISED_G lines before
each dump). Ghost-only is potential exposure: the tracer's history counts it as uncertain, never
as clean and never as exact active exposure. **Unresolved ownership:** before each finest-level
substep, every rank checks the tracers it holds on coarser grids against the finest-level grid
geometry (the hierarchy is replicated on every rank); each tracer inside a finest-level grid's
active region but held by a coarser grid gets an UNRESOLVED line (ID, time) and is uncertain
from then on (U). A stray on any eligible call, raised or not, is a hard stop.

**Duplicate-ID check (review item 3).** Per CALL, distinct tracer IDs hit ≤ hit count, and per
stretch the RAISED IDs ≤ total hits; the patch writes both totals and the reader checks them.

**Provenance and seals (review item 3).** START carries the restart dump's name and the SHA-256
of every file the run read at start-up (computed by the root rank, broadcast, written by every
rank); a new run's START is at cycle 0 and is followed by the IC CHECK. CHECK is written before
the dump, so each dump is followed by a SEAL line written after `Group_WriteAllData` returns,
with the dump's name and per-file sizes; the reader accepts a stretch only when both its CHECK
and its SEAL are present and match the dump on disk. The reader requires: the first START at
cycle 0, strictly increasing (cycle, time) keys with only a restart's own CHECK repeated, the
same START and CHECK history on every rank, the expected rank set from the run's configuration,
every required dump present and finite, and a final SEAL. Discarded tails count every line type.
A read-only probe (yt, the verifier) never writes to the log: the log is written only by the
Enzo binary, and the reader opens it read-only.

**Masses (review item 4).** FLOOR mass is renamed *raised-mass exposure* (summed over calls,
repeats included) and reported apart from unique mass, which the production log does not
measure. Untraced raised gas is not bounded by the log, so the all-gas core estimand stays
**unknown** for any core whose cells were in a raised region's neighbourhood; only the tracer
estimand can be clean (§3).

**Caps (review item 5).** Before each append, the patch checks the rank's cumulative bytes, the
map's size and the file system's free space against configured limits; if a limit would be
crossed it writes a CAP line and stops the run at once (nothing thinned or deleted).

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
  time at the start of a hydro call; the raise acts on the step that starts there). With §2b,
  τ_G, its earliest ghost-only hit, is kept apart.
- **U (gap in the evidence):** set from the first stretch (k − 1, k] in which the tracer is not
  identified at both dumps, has an UNRESOLVED line (§2b), or has a ghost-only hit (from τ_G).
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
counted (the raises a sampled-only path cannot see). C1 failing stops the run; C2 is reported.
The margin M of draft 3 is dropped.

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
Raised-mass exposure (summed over calls) and unique mass are reported apart. §6.3's tracer gates
do not bound untraced mass; untraced and identity-missing mass are reported apart. §5.1's
separate positive through another independently assessable core is kept.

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
| g | not identified at dump k − 1 (identity missing), identified again at k | uncertain |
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
| **HS-F1 log complete** | new | §2b's reader accepts every rank through the final SEAL, and the independent call counts agree; any refusal stops |
| **HS-F2 no strays** | new | zero strays at every eligible call, raised or not (draft 4's logger: 0 in 57,398 raised calls of the collapse) |
| **HS-F3 predicates** | new | branch and final flags listed wherever they differ, each with a stated cause; C1 at dumps reported as an audit |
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

- **F-01 log against an independent oracle:** a separate witness build (not the logger checking
  itself) writes, at every eligible call, a census of every tracer in the call's grid with its
  owner, cell, class (active, ghost, outside) and the branch and final flags of its cell, from
  its own code path; on P1, P1-prod and P2 the logger's earliest active and ghost-only times per
  ID must equal the census's exactly, across rank migration, periodic wrap, removed-child seams,
  overlaps, coarse/fine boundaries and zero-raise calls. The dump audit (C1) is reported with
  causes. Measured so far on P2 at 5-cycle dumps (draft 4's logger): C1 0 misses; 3,884 of 17,576
  tracers raised by cycle 40; 3 stretch entries (2 distinct tracers) raised but capable at neither
  end of their stretch.
- **F-02 the between-save pulse:** for each tested cadence, injected crossings are scheduled
  after the raise and inside the raise's interval; P1's raised history must then be
  floor-affected or uncertain, a crossing scheduled before the raise must stay clean, and the
  paired history without a raise must be clean (true negative). Any clean label on a raised
  history stops.
- **F-03 coverage:** total, matched and unmatched tracer mass per fixture and time, on fixed
  denominators declared before scoring, with an explicit non-vacuity test (enough assessed
  crossings and matched mass), and raised-mass exposure reported apart from unique mass.
  **The minimum matched coverage (O-1) is predeclared before any outcome**; zero audited crossings
  or zero matched mass is not a pass.
- **F-04 rebuild:** discrete labels, keys and censor histories equal exactly between reducer,
  reference and rebuild; floats under the existing approved comparisons.
- **F-05 restart:** a run stopped after a dump and restarted from an earlier dump gives a log the
  reader joins, with the crashed lines dropped and counted, and the restarted stretches equal to
  the unbroken run's. Measured: without O-5's fix the join works (54,092 lines dropped) but the
  stretches after the restart differ, because the run does; with it, they are equal (59,477
  lines dropped) and the next dump is bitwise equal.

## 7. Open items for Peter (each a separate decision, after Dots' review)

- **O-1 minimum matched coverage:** the number, its denominator and its failure handling, before
  any outcome is seen. Suggested starting point to argue about: matched tracers carry at least the
  §6.3 gates' share in every assessed core, and runs below it report all first events in the core
  as unassessable.
- **O-2 caps:** log size per rank and in total, from a benchmark at production scale; on reaching
  the cap the run stops at the next dump (nothing is thinned or deleted).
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
  Still to do before the fix is put to Peter: 1, 2 and 8 ranks with the exact right face and
  multi-period wrap, more than one chunk, a cosmological fixture with the production refinement
  criteria and floor, and failure injection for the fail-closed paths.
- **O-6 weightless tracers with dark matter (cause found):** with dark matter particles (the
  collapse with `CollapseTestUseParticles`, one sealed start with the tracers removed for the
  other arm), tracers changed the gas and the dark matter at rounding level only (density
  4.7e-14, dark matter positions 3.3e-16 after 20 cycles, at 1 and 8 ranks), with identical time
  steps. The first difference is in the gravitational potential after one step. A trace of every
  particle deposit shows why: on the refined grids, after the start-up rebuild's particle moves,
  the dark matter positions are the same set in both arms (equal order-independent hash) but in
  a different order in memory, so the cloud-in-cell deposit adds the same masses in another
  order. Zero-mass tracers add exactly nothing; skipping tracer-only grids changes nothing. With
  a test switch that puts each grid's particles in ID order before every deposit
  (`SortParticlesByNumber`), the two arms are bitwise equal at every dump over 20 cycles at 1 and
  8 ranks. Options for Peter after Dots: accept the rounding-level difference with a bound
  declared now, or adopt an ordered deposit (a change to the native summation order, qualified
  like O-5). In this problem dark matter and tracer IDs overlap; identity is (type, ID).

## 8. Stop rules and costs

- Any of HS-F1 to HS-F3, F-01 or F-02 failing: stop. F-05 not exact: stop (O-5 decides the build).
- Caps (O-2) are enforced before each append, counting crash tails, the tracer map's memory, the
  file system's free space and every rank's cumulative bytes.
- Insufficient disk or time for the log at the cap: stop and report; nothing is deleted to fit.
- If the log route fails its qualification, Peter chooses among a denser cadence, field and core
  feasibility only, or ending the fallback.

| Item | Estimate (Duet's machine, 4 cores) |
|---|---|
| Floor log patch and reader | done (this draft) |
| Reducer rules and the §3 cases | about a day |
| P1 tuning and paired runs, P1-prod | about half a day |
| P2 (40 cycles, 8 ranks) | about 9 minutes per run; log 4.7 MB without CELL lines |
| P3 | seconds |
| Rebuilds at the four plan schedules and comparisons | about an hour |
| T1-F hard stops on the fallback build | about stage A's own time |

Each item gets a cap on wall time, ranks, memory, peak disk and retained evidence before it runs.
