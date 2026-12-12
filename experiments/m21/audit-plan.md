# M21: independent audit of M20's map (draft plan)

Draft 4, 2026-12-12. Applies Dots' draft 3 review (ec27112), which left one freeze blocker in A7;
draft 3 answered Dots' second review (045736c) and draft 2 the seven findings on draft 1 (0cb4a69).
"Changes from draft 3" and "Changes from draft 2" at the end map each finding. Nothing
here is frozen, recorded or run; M21's status rows are unchanged. Once approved, the rules below go
into M21's frozen plan (`experiments/m21/plan.json`) together with its claim list
(`experiments/m21/claims.json`) before any audit value is computed.

## Why

The narrowed paper rests on M20's map alone. M20's relabel agrees with the frozen scorer but shares
its inputs (FND-09): it trusts `tracker.first_confirmed`, calls the model's own `limitations()` and
bound-infalling mass, treats FND-08's two inflow stops as one, checks only that the N = 1,024 values
exist, and checks the ledger in one direction. M21's specification says its plan settles FND-09
before relying on M20's labels. Dots' S08 closure review (c81923f) puts this audit first.

## Denominators

Kept separate everywhere: 20 grid entries; 19 seeded grid entries; 32 runs; 30 inflow phases
across those runs (every run that reached confirmed support); 12 convergence runs (4 points at
N = 1,024, 2,048 and 3,072: 11 seeded plus the censored `base_acting_1024`).

## Claims and what the audit can say about each

Each claim is split into components. Each component gets one verdict (rules under "Pass rules").

| ID | Component | Source | Tier A can say |
|---|---|---|---|
| C1a | M20 recorded 19 confirmations under its support rule, and 1 censored grid entry (`turbulent_support`, wall deadline) | tracker, seed state, result | audited or not, conditional on the tracker's chosen shells, edges and time |
| C1b | Support held without interruption for one sound crossing, and the recorded confirmation was the first | per-step data (not saved) | **not auditable from saved data**; only Tier B could, and only for a replayed case |
| C2 | Seed mass 0.00883 to 0.06526 Msun (7.39-fold), radius 1.5 to 2.4e11 cm | seed state at the tracker's index | inherits C1a's condition |
| C3 | Sink mass at 1,000 yr 95.38 to 36,308 Msun (381-fold) | inflow history | audited or not |
| C4a | For the 19 seeded grid entries: one shell remained outside the sink at the end of each, moving inward in 18 and outward in 1. The 30 inflow phases are tabulated separately. Zero velocity counts as stationary, a third class | final state, k-change rows | audited or not |
| C4b | Recorded termination 19 kyr to 4.7 Myr after sink creation; 98.8 to 99.0% of the gas in the sink | inflow history, final state | audited or not |
| C4c | Whether each remaining shell is bound, under M20's definition (baseline) and under three prescribed sensitivities | final state | audited, or audited with a qualifier |
| C5a | 9 of 19 seeds are waiver-dependent: M19-rule limited fraction > 0.1 and M20-rule fraction <= 0.1 | seed state, rules | inherits C1a's condition; shares the opacity fits |
| C5b | The frozen scaling test passes: s = 0 and s = 10 seed mass and radius each within 10% of s = 1, at `n1e5` and `base_acting_c10` | 6 runs | audited or not |
| C5c | The report's stronger wording: seed mass unchanged (same tracked shell index on the same initial grid, so equal tracked mass, tested exactly), and radius shifted by less than 6e-6 relative (tested as that strict bound) | 6 runs | two separate components, each audited or not |
| C6 | Over the 12 convergence runs: primary check, N = 3,072 vs 2,048 seed mass and radius within 20% at 4 points (largest 5.1%), early inflow outside 20% at 3 of 4 at 10 yr, 1,000-yr masses within 10% at all 4; separately, the N = 1,024 values as recorded, and `base_acting_1024` censored | 12 runs | audited or not, primary and N = 1,024 parts apart |
| C7 | `base_control` equals `base` | 2 runs | audited or not, on the field set and row rule in A9 |
| C8 | Figure 4 rate ranks | inflow histories | interpolated rates with rank intervals, under the definition below |
| C9 | The outline's named comparisons (a deeper halo or a cooler, sparser M13 cloud gives a lighter, cooler seed; the halo slows early inflow at the baseline) and the `base_control` duplication, each with its run pairs and comparison times listed in `claims.json` | map | audited or not |

Until Tier B is done, the paper's wording for C1 is "M20 recorded 19 confirmations under its
support rule", followed by what the checks cover. The qualifier stays wherever the tracker chose
the measured object (C2, C5a and A3).

## Independence contract

- `experiments/m21/audit.py` imports nothing from `experiments/` except one disclosed exception
  (next bullet). It reads `.npz` with NumPy and `.json` with the standard library. A3 does not use
  the A4 helper.
- **Exception, A4 only:** the opacity fits, through a separate module `audit_opacity.py`. Its
  recorded dependency set is every module the fits execute, including the lazy imports:
  `experiments/m20/opacity.py`, `experiments/m19/{opacity,eos,vec}.py`,
  `experiments/m17/{opacity,eos,vec}.py` and `experiments/m14/thermo.py`. It records the SHA-256
  of each, refuses to run if any differs from commit 4a12f2b5, and after the run checks
  `sys.modules` so an unlisted `experiments` module that was imported is a failure. A4 audits the
  bookkeeping (which shells, which terms, which weights, which threshold), conditional on the fits
  and the saved states; it cannot validate the fits. These modules import SciPy, so A4 needs SciPy
  1.18.1 (the version `tech-stack.md` pins). Installing it here needs Peter's yes; otherwise A4
  runs on yixin, whose venv has it.
- **Tracker pickle:** decoded by a data-only unpickler. A scan of the 32 committed pickles' class
  references only (no values read) shows exactly two project classes,
  `experiments.m17.collapse.SupportTracker` and `experiments.m14.spatial.Config`, and builtin
  containers and scalars. The decoder maps those two to inert records, refuses any other class
  explicitly, and checks a fixed schema (`c`, `tracked`, `edges`, `window`, `continuous`, `start`,
  `old`, `first_confirmed`, with the `first_confirmed` keys listed in the plan). Tests: a valid inert
  record decodes; a pickle naming another class is refused.
- No check can detect an error in the time integration that produced the saved states, or recompute
  the energy ledger at unsaved steps. The report says so.

## Tier A: read-only checks on the committed artifacts

All 32 runs are in `experiments/m20/sweep-runs/` (222 files under `SHA256SUMS`). Everything except
A4 runs here in the cloud without SciPy, in minutes. Nothing runs on yixin unless A4 is placed
there.

- **A1 Integrity.** The exact manifest path set (222 paths, no extra or missing files); every hash;
  the plan hash; the run-to-spec mapping against the plan's point lists; each run's code identity
  equal to one of the two identities amendment 4 allows (current or prior), with any change
  recorded in `code_crossings` and consistent with the resume records. A failure here blocks every
  physical verdict that depends on that file ("not auditable: blocked by A1").
- **A2 Recorded classification (C1a, C2, C6).** From the decoded tracker and the seed state: the
  state's time equals `first_confirmed.time`; `window_start` precedes it;
  `accumulated_sound_crossings >= 1`; the saved window extrema satisfy the 0.20 radius-spread rule
  and contain the confirmed tracked radius; shell and edge counts are in range; seed mass and radius
  from `m_edge` and `r` at the tracked index; the N = 1,024 values compared, not just their
  presence; the deadline values of the two censored runs against their limits. All conditional on
  the tracker's choices.
- **A3 Instantaneous support at confirmation (C1a).** With the tracked shell count and test edges
  fixed from the tracker (never re-chosen), and the core rim found separately from the instantaneous
  density threshold, recompute with own formulas: thermal-pressure, gravity (enclosed gas plus the
  halo when it acts) and viscous accelerations; the force residual rms; viscous rms; inner maximum
  Mach number; sound-crossing time; and over the rim band (1.2 to 2 rim radii) the median outer
  infall Mach number and the median inward flux. Requirements, applied to unrounded values: shell
  count rules (at least 8 tracked shells, tracked <= core <= N - 4), at least 4 test edges, at least
  2 rim edges, residual <= 0.28, viscous <= 0.10, inner Mach <= 0.25, outer Mach >= 0.05, inward flux
  strictly > 0.
  - **Reproduction diagnostic.** Compared only for the tracker's stored derived quantities with
    named counterparts (`inner_force_residual_rms`, `inner_viscous_fraction_rms`, `inner_max_mach`,
    `outer_infall_mach`, `outer_inward_flux`, `sound_crossing_time`, `core_radius`, `core_mass`,
    `tracked_inner_radius`, `tracked_inner_mass`; counts `core_shells`, `tracked_inner_shells`,
    `test_edges` exact), never acceleration arrays the tracker did not store. Agreement:
    |recomputed - recorded| <= max(0.01 |recorded|, field floor), with floors 1e-12 for the
    dimensionless residual, viscous fraction and Mach numbers (so a recorded zero, such as
    `inner_viscous_fraction_rms` = 0 at `base`, needs a recomputed value <= 1e-12), 1e-3 s, 1 cm,
    1e15 g and 1 g/s for the others.
  - **Outcomes.** Same threshold decision and within tolerance: audited. Same decision but outside
    tolerance: the decision is "audited with a qualifier" and the reproduction check itself is
    recorded as failed. Opposite decision: that recorded decision is contradicted. A sign change in
    a strict predicate (inward flux > 0) changes the decision even when inside tolerance.
- **A4 Limitation bookkeeping (C5a to C5c).** Per tracked shell, rules (a) to (d) under M19's rule
  and the M20 waiver. Reported separately: each term's largest opacity share (against its 0.01
  trigger) and the seed's mass-weighted limited fraction under each rule (against 0.1). C5b by the
  frozen 10% test on s = 0 and s = 10 each. C5c as its two separate components above.
- **A5 Stop inventory (C4a, C4c).** Per inflow phase: active shell count, an empty-grid flag
  (k = N) distinct from k = N - 1, residual gas mass, signed outer shell-centre velocity (inward,
  outward or stationary at exactly zero), binding energy, and two Boolean columns, P1 (k >= N - 1)
  and P2 (bound-infalling mass = 0, with strict E < 0 and v < 0), plus a both-true cell. No
  exclusive cause is assigned from the driver's short-circuit order. Times reported separately:
  first recorded one-shell occupancy (the driver saves a row whenever k changes, so this is exact to
  the row), first observed zero bound-infalling mass in the budget rows (sparse between k changes,
  so "first observed", not "first"), and the final-state recomputation. No continuous "ever" claim.
  - **Baseline.** Reproduce M20's definition at shell centres: kinetic plus thermal plus radiation
    energy per gram, minus G m_c / r_c with m_c the mean of the two edge masses, plus the acting
    halo's potential with its zero at infinity. The shifted ledger potential is kept separate. The
    baseline sign is compared with the saved final budget's classification.
  - **Prescribed sensitivities, frozen before any sign is seen.** Kinetic, radiation, composition,
    mass geometry and halo potential stay fixed; only the thermal term changes: (i) translation only,
    (3/2) kT times the free translating particles per gram from the saved composition (H, H+, H2
    counted once per molecule, He, He+, He2+, H-, electrons); (ii) (i) plus kT times H2 molecules
    per gram (a limiting rotational approximation); (iii) twice the baseline thermal term (an
    arbitrary stress factor). They give no physical confidence interval.
  - **Margin.** For an interval of one sign, the distance from zero to its nearest endpoint; zero if
    any endpoint touches or crosses zero.
  - **Verdicts.** Baseline sign reproduced and every variant the same sign: audited. Baseline sign
    reproduced but the interval touches or crosses zero: audited with a qualifier
    ("assumption-sensitive"), with the baseline decision shown. Baseline sign not reproduced:
    contradicted, if the inputs were valid.
- **A6 Arrival estimate for the remaining shell, a scale only (C4b context).** A pressureless test
  particle starting at the outer shell's final centre radius and signed velocity, under a fixed
  enclosed mass (sink plus every inner shell) and, when it acts, the stated halo, integrated to
  10 AU. For outward motion, the trip to turnaround and back is included only if that orbit has a
  finite turning point; otherwise the result is "no finite return in this model". An orbit too near
  escape for the integrator to resolve is reported as "numerically unresolved", separately.
  Reported: the remaining travel time, and separately the time since sink creation it would imply.
  This orbital energy is not A5's thermal binding. No corrected supply end, and no bound on the true
  delay, follows. Tests: inward, outward-returning and escaping cases against the closed-form radial
  Kepler orbit (no halo), and one acting-halo case checked by halving the step until the arrival
  time changes by less than 1e-6 relative and the orbital energy is conserved to 1e-8.
- **A7 Sink series (C3, C6).** The sink creation record (time, mass, shells) against the first inflow
  row; nondecreasing k and sink mass; the shell indices absorbed in each interval (from the k
  change). Two mass comparisons, neither of which subtracts large totals:
  - **Per interval:** the saved ending sink mass against S = `math.fsum` of the saved starting sink
    mass and the masses of the shells newly absorbed in that interval.
  - **Cumulative:** each saved sink mass against S = `math.fsum` of the creation mass and every
    shell absorbed since creation.
  - **Allowance.** M20 adds shells one at a time (`sink_mass += dm[j]` in the inherited M17
    `_absorb` loop), so in each comparison let n be its number of additions, u = 2^-53 and
    gamma_n = n u / (1 - n u). The saved value passes if its absolute difference from S is at most
    (gamma_n + 4u) S, in grams, for normal finite binary64 masses; with n = 0 it must equal S
    exactly. This rule is fixed now, before any result is seen.
  The saved radial rates (`mdot`, an instantaneous flux at fixed radii, null
  where no interior edge remains) are not compared with the sink's gain; interval mean rates are
  computed separately; radial flux is recomputed only where a matching full state exists.
  - **Duplicate rows.** Rows with equal step and physical time are compared on every field except
    `wall`; both originals are kept for the integrity check; matching duplicates are collapsed for
    interpolation; a duplicate that differs in any field other than `wall` is a failure.
  - Sink mass at 10, 100 and 1,000 yr by linear interpolation, with the bracketing rows' values
    beside it.
- **A8 Ledger.** `seed_ledger_worst` equals the maximum over the seed rows; `ledger_worst` equals the
  maximum over the union of seed and inflow rows; both <= 1e-2, M20's qualification rule. This
  checks saved values and their aggregation only.
- **A9 Control (C7).** Timing and identity fields are excluded: `wall` in every history row, and in
  the result `seed_wall_s`, `wall_s` inside the inflow result, `resumes`, `host` (the control's
  setting differs by design), `run`, `spec`, `commit`, `code_crossings` and any limit field. Compared:
  every other history field on every row, the seed record, and the inflow result's physical fields
  (reason, creation, steps, `t_since_sink_s`, `sink_mass_msun`, `supply_end_s`, final budget,
  ledger). A full equality claim needs identical ordered row keys (phase, step, physical time) with
  identical multiplicities in both runs, and exact equality of every compared value (Python float
  equality on the decoded JSON values, which for finite numbers equals equal stored bits except
  for the sign of zero; "bitwise" is claimed only if the IEEE bit patterns are also compared and
  equal). If row coverage differs, agreement on the shared rows is reported separately and is not a
  full equality claim. Fixtures: a pair differing only in `wall` and `wall_s` (equal), a duplicate
  terminal row differing only in `wall` (collapsed), and a pair with one missing row (not full
  equality).
- **A10 Every number (C2 to C9).** `claims.json`, frozen with the plan, lists each printed number and
  statement in the outline and the M20 report with its source field, computation, run pairs and
  comparison times (for C9), and rounding rule. A10 first rebuilds qualification, the ordered
  labels, the waiver flag and the inflow qualifiers from raw values, then compares with the
  published score. Intermediate checks the saved files cannot support are marked unavailable, never
  passed. A Tier C value at an extremum checks that value; whether it is the extremum needs A's full
  population.

### Figure 4 definition (C8), frozen here

- Quantity: time from sink creation for the sink to gain 100 Msun above its creation mass (creation
  masses are not negligible; `base` starts at 3.4 Msun). This matches S08's rate statistic.
- First crossing, an exact hit on a saved row included, by linear interpolation between the
  bracketing rows after collapsing matching duplicates. An entry that never gains 100 Msun is listed
  separately as a non-crosser and not ranked.
- Mean rate: 100 Msun divided by that time. Its bracket inverts the bracketing rows' times in reverse
  order: [100 / t_hi, 100 / t_lo]; if t_lo = 0 the upper rate is open-ended. The brackets describe
  output sampling only.
- Ranks, slowest first, over the N ranked entries, with rate brackets [L_i, U_i]: best rank
  1 + count(U_j < L_i), worst rank N - count(L_j > U_i). These are conservative possible positions,
  not ties; overlap is not treated as a tie. An exact tie is reserved for equal interpolated rates.
  `base_control` is ranked and marked as the duplicate of `base`.
- Figure 4 plots the interpolated rates and flags entries whose rank interval is wider than one
  place.

## Pass rules and verdicts (to freeze before computing)

- Discrete fields (indices, counts, reasons, flags, hashes, paths): exact.
- Continuous fields compared directly: |a - b| <= floor + 1e-9 |b|, with floors in cgs after unit
  conversion: mass 1e15 g, radius 1 cm, time 1e-3 s, velocity 1e-6 cm/s, density 1e-30 g/cm3,
  temperature 1e-6 K, specific energy 1 erg/g, rates 1e10 g/s, dimensionless quantities (fractions,
  opacity shares, Mach numbers, residuals) 1e-12. A3's reproduction diagnostic and A7's
  accumulation allowance use their own rules above.
- Expected nulls (an unavailable radial flux, a censored seed, a 1,024 value that M20 does not
  report) are recorded as expected and are not failures. Missing required evidence or a non-finite
  value makes that component "not auditable", never passed.
- "Contradicted" needs valid counterevidence: inputs that passed A1 and a comparison or decision
  that fails under these rules.
- Printed claims: a rounded estimate must contain the recomputed value within half a unit of its last
  printed digit, in the printed unit; a bound ("under 6e-6", "within 10%") is tested as the stated
  inequality, and `claims.json` lists each endpoint as inclusive or exclusive. A verdict on a
  literal printed number and a verdict on the physical threshold behind it are reported separately
  and can differ.
- Thresholds are applied to unrounded recomputed values first.
- Components carry their own verdicts. For components with valid inputs, a claim's summary verdict
  uses the precedence contradicted, then not auditable, then audited with a qualifier, then audited,
  and always lists its components.
- No recorded artifact, label or score is edited. A contradiction becomes a new FND entry; the
  claim is dropped or qualified in the paper on Peter's decision.

## Tier B: deferred

Tier A cannot establish C1b. Tier B is deferred until Tier A is back, and then at most one
original-host case is considered, only if validating support over time would materially change the
paper. Before any replay, a separate frozen amendment states the selection, host and toolchain,
deterministic fields, cross-host tolerances, cost cap and lead-in, and reconstructs window
selection, resets, radius spread and accumulated crossings from every accepted step, including
exclusion of earlier qualifying windows if "first" is to be claimed. A replay supports only its own
case. Nothing runs on yixin without Peter's go, and exact commands come with that amendment.

## Tier C: Dots' raw-file subset, reserved now

Dots' earlier 381-fold and 7.39-fold figures used the score summaries, so they do not count as a
raw-file check. Reserved before Tier A's results are opened, for Dots to compute with its own code
from the raw files and record before any diff:

1. `M76000` sink mass at 1,000 yr (the upper extremum of C3).
2. `warmer_incoming_gas` seed mass (the lower extremum of C2) and its final outer shell: k, signed
   centre velocity, and binding under M20's definition.
3. The `n1e5` convergence pair: seed mass and radius at N = 2,048 and 3,072.

## Where it sits in M21

1. Row 1, "Freeze the claims and the paper outline": this plan's rules, the claim components and
   `claims.json` go into `experiments/m21/plan.json`, frozen; outline draft 4 is the outline.
2. Row 3's audit part, Tier A: `audit.py`, `audit_opacity.py` and known-answer tests (a synthetic
   hydrostatic core that passes A3 and a perturbed one that fails; synthetic shell sets for P1, P2,
   both and the empty grid; the A6 orbits; the decoder's valid and refused inputs; the A9 timing
   and missing-row fixtures), then `audit.json` and an audit section in the M21 report. Tier C runs
   beside it.
3. FND-09's disposition from that result; Tier B only through its own amendment.
4. Then row 2 (the supply clock, which uses A5 and A6), row 3's remaining number checks and the
   manuscript.

## Changes from draft 3

1. **A7 accumulation allowance (Dots' draft 3 review, finding 1).** The fixed 4 x 2^-52 allowance
   did not grow with the number of additions, so a correctly accumulated history over thousands of
   shells could have been flagged. A7 now compares each saved sink mass directly with an `fsum`
   reference, per interval and cumulatively, with the allowance (gamma_n + 4u) S that Dots
   specified, n being the number of additions in that comparison, and exact equality when n = 0.
   The shell-index and monotonicity checks stay. Of Dots' two options this is the primary one; the
   alternative (an ordered binary64 sum compared exactly) is not used.
2. Nothing else changed. Dots found the rest of draft 3 resolved, including the SciPy pin for A4,
   whose placement (cloud install or yixin) stays Peter's choice at run time.

## Changes from draft 2

1. **Timing metadata (finding 1).** A7 compares duplicates on every field except `wall`; A9 lists
   the excluded timing and identity fields (including the inflow result's `wall_s`), requires
   identical ordered row keys and multiplicities for full equality, defines exact and bitwise
   equality, and adds timing-only and missing-row fixtures.
2. **Tolerance and verdict contract (finding 2).** A3's diagnostic applies to named stored
   quantities with max(1%, floor) and a zero convention; outcomes separate the decision from the
   reproduction check; strict-predicate sign changes count. Floors added for velocity, density,
   temperature and dimensionless quantities; A7 has a floating-point subtraction allowance and an
   `fsum` cumulative check; C5c splits exact tracked-mass equality from the 6e-6 radius bound; A8 is
   <= 1e-2; expected nulls, A1 blocking, "contradicted" and the rounding and bound rules are defined.
3. **Figure 4 ranks (finding 3).** First crossing including an exact hit, inverted time bounds,
   open-ended upper rate at t_lo = 0, non-crossers listed apart, best and worst rank formulas,
   exact ties only for equal values, control marked, unresolved ordering flagged.
4. **Denominators (finding 4).** C6 covers 12 runs (11 seeded plus censored `base_acting_1024`),
   primary and N = 1,024 parts apart; C4a's 18 and 1 belong to the 19 grid entries, the 30 phases
   are tabulated separately, and zero velocity is its own class.
5. **A5 and A6 conventions (finding 5).** Baseline plus three prescribed sensitivities defined
   exactly, margin defined, verdict mapping stated; A6 adds an acting-halo step-refinement and
   energy check and a "numerically unresolved" outcome.
6. **Decoder and dependency boundary (finding 6).** The dependency set lists the executed
   transitive and lazy imports and is checked against `sys.modules`; the decoder's class set comes
   from a scan of class references in the real pickles; valid and refused inputs are tested; A3 is
   kept apart from the A4 helper. The dependency scan also showed that A4 needs SciPy 1.18.1, which
   draft 2 missed.
7. **Draft 1 dispositions.** The C1 qualifier is kept wherever the tracker chooses the measured
   object; `claims.json` is frozen with the plan and holds C9's run pairs and comparison times; an
   extremal Tier C value checks only its value.

## One thing already visible

Not an audit result: `warmer_incoming_gas`'s saved final budget records zero bound-infalling mass
and the outer shell (1.1% of the gas) as bound and outflowing, and a quick read of its final state
shows k = N - 1 with that shell moving outward at about 26 m/s. A5 will check k, velocity and
binding from the arrays. If confirmed, the outline should say "one shell remained in all 19
entries, moving inward in 18 and outward in one", adding "bound" only as far as A5 supports.
