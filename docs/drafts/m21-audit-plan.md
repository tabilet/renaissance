# M21: independent audit of M20's map (draft plan)

Draft 2, 2026-12-12. Answers all seven findings of Dots' review of draft 1 (0cb4a69); the
"Changes from draft 1" section maps each finding to the change. Nothing here is frozen, recorded or
run; M21's status rows are unchanged. Once approved, the rules below go into M21's frozen plan
(`experiments/m21/plan.json`) and its claim list (`experiments/m21/claims.json`) before any audit
value is computed.

## Why

The narrowed paper rests on M20's map alone. M20's relabel agrees with the frozen scorer but shares
its inputs (FND-09): it trusts `tracker.first_confirmed`, calls the model's own `limitations()` and
bound-infalling mass, treats FND-08's two inflow stops as one, checks only that the N = 1,024 values
exist, and checks the ledger in one direction. M21's specification says its plan settles FND-09
before relying on M20's labels. Dots' S08 closure review (c81923f) puts this audit first.

## Denominators

Kept separate everywhere: 20 grid entries; 19 seeded grid entries; 32 runs; 30 inflow phases
across those runs (every run that reached confirmed support).

## Claims and what the audit can say about each

Each claim is split into components. Each component gets one verdict (rules under "Pass rules").

| ID | Component | Source | Tier A can say |
|---|---|---|---|
| C1a | M20 recorded 19 confirmations under its support rule, and 1 censored grid entry (`turbulent_support`, wall deadline) | tracker, seed state, result | audited or not, conditional on the tracker's chosen shells, edges and time |
| C1b | Support held without interruption for one sound crossing, and the recorded confirmation was the first | per-step data (not saved) | **not auditable from saved data**; only Tier B could, and only for a replayed case |
| C2 | Seed mass 0.00883 to 0.06526 Msun (7.39-fold), radius 1.5 to 2.4e11 cm | seed state at the tracker's index | inherits C1a's condition |
| C3 | Sink mass at 1,000 yr 95.38 to 36,308 Msun (381-fold) | inflow history | audited or not |
| C4a | One shell remained outside the sink at the end of all 19 seeded entries (and of all 30 inflow phases), moving inward in 18 and outward in 1 | final state, k-change rows | audited or not |
| C4b | Recorded termination 19 kyr to 4.7 Myr after sink creation; 98.8 to 99.0% of the gas in the sink | inflow history, final state | audited or not |
| C4c | Whether each remaining shell is bound, under M20's definition and under named alternatives | final state | audited, or assumption-sensitive |
| C5a | 9 of 19 seeds are waiver-dependent: M19-rule limited fraction > 0.1 and M20-rule fraction <= 0.1 | seed state, rules | inherits C1a's condition; shares the opacity fits |
| C5b | The frozen scaling test passes: s = 0 and s = 10 seed mass and radius each within 10% of s = 1, at `n1e5` and `base_acting_c10` | 6 runs | audited or not |
| C5c | "Unchanged" (the report's word for C5b's result) | 6 runs | a separate equality test with its own floor |
| C6 | N = 3,072 vs 2,048 seed mass and radius within 20% at 4 points (largest 5.1%); N = 1,024 values as recorded; `base_acting_1024` censored; early inflow outside 20% at 3 of 4 at 10 yr; 1,000-yr masses within 10% at all 4 | 11 runs | audited or not |
| C7 | `base_control` equals `base` | 2 runs | audited or not, on a stated field set and row coverage |
| C8 | Figure 4 rate ranks | inflow histories | ranks with intervals, under the frozen definition below |
| C9 | The outline's named comparisons (a deeper halo or a cooler, sparser M13 cloud gives a lighter, cooler seed; the halo slows early inflow at the baseline) and the `base_control` duplication | map | audited or not |

Until Tier B is done, the paper's wording for C1 is "M20 recorded 19 confirmations under its
support rule", followed by what the checks cover.

## Independence contract

- `experiments/m21/audit.py` imports nothing from `experiments/` except one disclosed exception
  (next bullet). It reads `.npz` with NumPy and `.json` with the standard library.
- **Exception, A4 only:** the opacity fits. `experiments/m20/opacity.py` imports
  `experiments.m17` (`eos`, `opacity`, `vec`) and `experiments.m19` (`eos`, `opacity`). A4 calls
  those fits through a separate module, `audit_opacity.py`, which records the SHA-256 of each
  imported file and refuses to run if any differs from commit 4a12f2b5. A4 therefore audits the
  bookkeeping (which shells, which terms, which weights, which threshold), conditional on the fits
  and the saved states. It cannot validate the fits.
- **Tracker pickle:** decoded by a data-only unpickler that maps every `experiments.*` class to an
  inert record and refuses any other non-builtin class. The decoded object must match a fixed
  schema (`c`, `tracked`, `edges`, `window`, `continuous`, `start`, `old`, `first_confirmed`, with
  the `first_confirmed` keys listed in the plan); anything else is a failure.
- No check can detect an error in the time integration that produced the saved states, or recompute
  the energy ledger at unsaved steps. The report says so.

## Tier A: read-only checks on the committed artifacts

All 32 runs are in `experiments/m20/sweep-runs/` (222 files under `SHA256SUMS`). Tier A runs here
in the cloud, without SciPy, in minutes. Nothing runs on yixin.

- **A1 Integrity.** The exact manifest path set (222 paths, no extra or missing files); every hash;
  the plan hash; the run-to-spec mapping against the plan's point lists; each run's code identity
  equal to one of the two identities amendment 4 allows (current or prior), with any change
  recorded in `code_crossings` and consistent with the resume records.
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
  strictly > 0. Each recomputed value is also compared with the tracker's recorded value.
- **A4 Limitation bookkeeping (C5a to C5c).** Per tracked shell, rules (a) to (d) under M19's rule
  and the M20 waiver. Reported separately: each term's largest opacity share (against its 0.01
  trigger) and the seed's mass-weighted limited fraction under each rule (against 0.1). C5b by the
  frozen 10% test on s = 0 and s = 10 each; C5c by an equality test.
- **A5 Stop inventory (C4a, C4c).** Per inflow phase: active shell count, an empty-grid flag
  (k = N) distinct from k = N - 1, residual gas mass, signed outer shell-centre velocity, binding
  energy, and two Boolean columns, P1 (k >= N - 1) and P2 (bound-infalling mass = 0, with strict
  E < 0 and v < 0), plus a both-true cell. No exclusive cause is assigned from the driver's
  short-circuit order. Times reported separately: first recorded one-shell occupancy (the driver
  saves a row whenever k changes, so this is exact to the row), first observed zero bound-infalling
  mass in the budget rows (sparse between k changes, so "first observed", not "first"), and the
  final-state recomputation. No continuous "ever" claim.
  - **Binding convention.** First reproduce M20's definition at shell centres: kinetic plus thermal
    plus radiation energy per gram, minus G m_c / r_c with m_c the mean of the two edge masses, plus
    the acting halo's potential with its zero at infinity. The shifted ledger potential is kept
    separate. Then three named thermal alternatives, frozen before any sign is seen: (i)
    translational energy only, (ii) translational plus 1 kT per H2 molecule (rotation), (iii) twice
    the reproduced thermal term. Report the energy interval over the four and its margin from zero.
    An interval spanning zero is "assumption-sensitive", not a contradiction of M20.
- **A6 Arrival estimate for the remaining shell, a scale only (C4b context).** A pressureless test
  particle starting at the outer shell's final centre radius and signed velocity, under a fixed
  enclosed mass (sink plus every inner shell) and, when it acts, the stated halo, integrated to
  10 AU. For outward motion, the trip to turnaround and back is included only if that orbit has a
  finite turning point; otherwise the result is "no finite return in this model". Reported: the
  remaining travel time, and separately the time since sink creation it would imply. This orbital
  energy is not A5's thermal binding. No corrected supply end, and no bound on the true delay,
  follows. Tested on an inward case, an outward case that returns, and an escaping case, against
  the closed-form radial Kepler orbit.
- **A7 Sink series (C3, C6).** The sink creation record (time, mass, shells) against the first inflow
  row; nondecreasing k and sink mass; each sink-mass gain between consecutive rows equal to the sum
  of the newly absorbed shells' masses. The saved radial rates (`mdot`, an instantaneous flux at
  fixed radii, null where no interior edge remains) are not compared with the sink's gain, because
  they measure different things; interval mean rates are computed separately; radial flux is
  recomputed only where a matching full state exists. Duplicate terminal rows: kept for the
  integrity check, collapsed for interpolation when identical, a failure when they conflict. Sink
  mass at 10, 100 and 1,000 yr by linear interpolation, with the bracketing rows' values beside it.
- **A8 Ledger.** `seed_ledger_worst` equals the maximum over the seed rows; `ledger_worst` equals the
  maximum over the union of seed and inflow rows; both under 1e-2. This checks saved values and
  their aggregation only.
- **A9 Control (C7).** Field set: every seed and inflow history field except `wall`; row coverage:
  every step present in either run, with unmatched rows listed; plus the seed record and inflow
  result. Bitwise equality is claimed only if every compared field matches exactly on every row.
- **A10 Every number (C2 to C9).** `claims.json` lists each printed number and statement in the
  outline and the M20 report with its source field, computation and rounding interval, frozen
  before computing. A10 first rebuilds qualification, the ordered labels, the waiver flag and the
  inflow qualifiers from raw values, then compares with the published score. Intermediate checks
  that the saved files cannot support are marked unavailable, never passed.

### Figure 4 definition (C8), frozen here

- Quantity: time for the sink to gain 100 Msun above its creation mass (creation masses are not
  negligible; `base` starts at 3.4 Msun).
- Origin: sink creation. First crossing by linear interpolation between the bracketing rows, after
  collapsing identical duplicate rows.
- Mean rate: 100 Msun divided by that time; its bracket from the bracketing rows' times.
- Ranks: from the interpolated rates; entries whose brackets overlap are tied, and each entry
  carries a rank interval.

## Pass rules and verdicts (to freeze before computing)

- Discrete fields (indices, counts, reasons, flags, hashes, paths): exact.
- Continuous fields: |a - b| <= floor + 1e-9 |b|, with named floors: mass 1e15 g, radius 1 cm,
  time 1e-3 s, specific energy 1 erg/g, fractions and opacity shares 1e-12, rates 1e10 g/s. A3's
  comparison with the tracker uses 1% relative instead.
- Missing or non-finite values: that component is "not auditable", never passed.
- Printed claims: the recomputed value must lie in the printed value's rounding interval (half a
  unit in the last printed digit, in the printed unit).
- Thresholds are applied to unrounded recomputed values first. A threshold crossing is
  "contradicted" for that component, whatever the agreement with the tracker. A value on the
  correct side that differs from the tracker by more than 1% is "audited with a qualifier:
  diagnostic not reproduced within 1%". That is a failure to reproduce, not a disproof.
- Components carry their own verdicts. A claim's summary verdict uses the precedence contradicted,
  then not auditable, then audited with a qualifier, then audited, and always lists its components.
- No recorded artifact, label or score is edited. A contradiction becomes a new FND entry; the
  claim is dropped or qualified in the paper on Peter's decision.

## Tier B: deferred

Tier A cannot establish C1b. Following Dots, Tier B is deferred until Tier A is back, and then at
most one original-host case is considered, only if validating support over time would materially
change the paper. Before any replay, a separate frozen amendment states the selection, host and
toolchain, deterministic fields, cross-host tolerances, cost cap and lead-in, and reconstructs
window selection, resets, radius spread and accumulated crossings from every accepted step,
including exclusion of earlier qualifying windows if "first" is to be claimed. A replay supports
only its own case. Nothing runs on yixin without Peter's go, and exact commands come with that
amendment.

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
   both and the empty grid; the three A6 orbits; a crafted pickle the decoder must refuse), then
   `audit.json` and an audit section in the M21 report. Tier C runs beside it.
3. FND-09's disposition from that result; Tier B only through its own amendment.
4. Then row 2 (the supply clock, which uses A5 and A6), row 3's remaining number checks and the
   manuscript.

## Changes from draft 1

1. A7 no longer compares radial flux with sink gain; it checks creation, monotonicity and
   absorbed-shell mass, handles duplicate rows, and Figure 4's definition is frozen (C8).
2. C1 is split; C1b is "not auditable from saved data" without Tier B, and C2 and C5a inherit
   C1a's condition. A2 checks the saved window fields; A3 uses the tracker's fixed shells and
   edges, the full requirement list and the halo. Tier B is deferred with its preconditions.
3. A5 reports both predicates as Boolean columns with a both-true cell, the empty-grid case and
   separate first-occupancy, first-observed and final-state times; C4 is split; denominators are
   stated.
4. A5's binding convention and thermal alternatives, and A6's orbit, outward rule and tests, are
   specified.
5. The tracker decoder, the disclosed opacity exception with pinned hashes, both amendment 4 code
   identities, and the ledger aggregation are explicit.
6. Pass rules, absolute floors, missing-value handling, rounding intervals, threshold-first
   ordering and verdict precedence are defined; C5 and C6 are split as the frozen rules state them;
   C7's field set and row coverage are fixed.
7. A10 works from a frozen claim list including the named comparisons and Figure 4; Tier C's
   raw-file subset is reserved.

## One thing already visible

Not an audit result: `warmer_incoming_gas`'s saved final budget records zero bound-infalling mass
and the outer shell (1.1% of the gas) as bound and outflowing, and a quick read of its final state
shows k = N - 1 with that shell moving outward at about 26 m/s. A5 will check k, velocity and
binding from the arrays. If confirmed, the outline should say "one shell remained in all 19
entries, moving inward in 18 and outward in one", adding "bound" only as far as A5 supports.
