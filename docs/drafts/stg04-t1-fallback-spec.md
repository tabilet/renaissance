# STG-04 T1: the §6.2 fallback with a production floor log (draft for Dots, not approved)

Draft 4, 2026-12-24 (drafts 1 to 3 at 13:50, 13:54 and 13:58 UTC, sampled-only). Peter chose this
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
- **F (witnessed floor exposure):** τ, the tracer's earliest RAISED time over the run (a grid
  time at the start of a hydro call; the raise acts on the step that starts there).
- **U (gap in the evidence):** set from the first stretch (k − 1, k] in which the tracer is not
  identified at both dumps, or any dump in its history is missing or unverified. A log failure of
  any kind (§2's refusals, a stray, dropped lines not covered by a chained restart) is not a U: it
  is a hard stop for the whole run (§5).

**§3a Verified clean origin.** Tracers are created at the start (z = 200); regular samples begin
at z = 30 (or 22). The production log starts with START at cycle 0 and its first CHECK at the
initial dump, so the stretch from creation to the first regular sample is covered by the log like
any other: a tracer with no RAISED line before its first sample has a verified clean origin. A
production run that does not start at the ICs with the log on (for example, from a dump of a run
without the log) has no verified origin, and every first event in it is uncertain.

**First events, per tracer, for each of the two masks (E1 and cooled):**
- Already in the mask at its first sample: **left-censored**, not a first crossing.
- First crossing at k (outside at k − 1, inside at k): **floor-affected** if τ < t(k − 1);
  **uncertain** if t(k − 1) ≤ τ < t(k) (the order of raise and crossing within the interval is not
  known) or U set at any stretch up to k; **clean** otherwise (τ ≥ t(k) or never raised).
- A clean first event stays clean if the floor acts later. Binding and retention labels are
  censored from the first dump after τ, and uncertain from U; E2 onset and loss likewise.

**Cross-checks from the dumps (not the predicate).** At each dump the sampled capability A
(finest level, `e < C ρ` with the build's own arithmetic) is computed per leaf cell. **C1:** every
tracer in an A cell at dump k is in stretch k + 1's RAISED set (the next hydro call on that cell
starts from the dump's state). **C2:** RAISED tracers capable at neither end of their stretch are
counted (the raises a sampled-only path cannot see). C1 failing stops the run; C2 is reported.
The margin M of draft 3 is dropped.

**Cores and hosts.** At each dump a core's members are the tracers in its cells. Each member keeps
its own F and U; nothing is copied between members on a split or merge; a unit's record aggregates
its members' at that dump. A core is assessable for a first event only if every member is clean
for it and no leaf cell of the core is A at k − 1 or k. The production log does not place
untraced raised gas: each stretch's raised active mass is reported beside the cores (§6, O-3).
§6.3's tracer gates do not bound untraced mass; untraced and identity-missing mass are reported
apart. §5.1's separate positive through another assessable core is kept.

**Hand-worked cases** (reducer unit tests, end to end through reducer, reference and rebuild):

| Case | History | First crossing at k |
|---|---|---|
| a | never raised, identified at every dump | clean |
| b | τ < t(k − 1) | floor-affected |
| c | t(k − 1) ≤ τ < t(k) | uncertain |
| d | τ = t(k) (raised in the step starting at the crossing dump) | clean; retention censored from k + 1 |
| e | raised at j < k − 1 and moved far from any raised cell | floor-affected |
| e′ | in the mask at its first sample | left-censored |
| f | dump k − 1 missing or unverified | uncertain |
| g | not identified at dump k − 1 (identity missing), identified again at k | uncertain |
| h | raised only while in a ghost cell of its grid | floor-affected (hits count ghosts) |
| i | split at k − 1 | each member as its own history |
| j | merge of a core with one F member and one clean member | the F member floor-affected, the clean member clean; the core not wholly clean |
| k | core with no tracers | unassessable |
| l | untraced gas raised between samples | reported as raised active mass in that stretch, unassessable |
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
| **HS-F1 log complete** | new | §2's reader accepts every rank through the last dump; any refusal stops |
| **HS-F2 no strays** | new | zero strays in the whole run (0 in 57,398 calls of the collapse) |
| **HS-F3 C1** | new | no tracer capable at a dump and missing from the next RAISED set |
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

- **F-01 log against the witness:** on P1, P1-prod and P2 with `FloorLogCells = 1`, every FLOOR
  line's counts equal its CELL lines (the reader checks this), and C1 holds at every dump at the
  reference cadence. Measured on P2 at 5-cycle dumps: C1 held (0 misses); 3,884 of 17,576 tracers
  raised by cycle 40; C2 counted 3 stretch entries (2 distinct tracers) raised but capable at neither end of their stretch.
- **F-02 the between-save pulse:** P1's raised history must be floor-affected or uncertain at
  every plan cadence, and its pair must be clean. Any clean label on the raised history stops.
- **F-03 coverage:** total, matched and unmatched tracer mass per fixture and time, on one
  denominator, and each stretch's raised active mass against the mass of raised tracers' cells.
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
- **O-5 restart (finding and proposed fix, 2026-12-24):** restarting floor test 1's collapse from a
  dump was not bitwise, in plain Enzo as in the fallback build. The main loop's rebuild from
  level 0, just before each output, flags top-grid cells while their ghost zones still hold what
  the hydro step left; a restart sets them afresh before its own start-up rebuild, and here the
  two rebuilds made different grids (7 of 65 changed shape; root 7,964 particles instead of
  6,066). `enzo-patch/proposed/stg04-restart-regrid.diff` sets the top grid's ghost zones just
  before the loop's rebuild, as the start-up does; with it the restarted collapse equals the
  unbroken one bitwise and the log's joined stretches are equal. It changes regridding near
  top-grid edges (not the hydro update), so it joins the R2 patch set only on Dots' review and
  Peter's approval. Skipping the start-up rebuild instead crashes in the first step.
- **O-6 weightless tracers with dark matter:** with dark matter particles (the collapse with
  `CollapseTestUseParticles`, the same start with tracers removed), tracers change the gas and
  the dark matter only at rounding level (density 5e-14, positions 3e-16 after 20 cycles, at 1
  and 8 ranks), with identical time steps and particle order; without dark matter the gas is
  bitwise equal. The cause of the rounding difference is not found. Whether rounding-level
  equality is enough for "weightless" is for Dots and Peter.

## 8. Stop rules and costs

- Any of HS-F1 to HS-F3, F-01 or F-02 failing: stop. F-05 not exact: stop (O-5 decides the build).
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
