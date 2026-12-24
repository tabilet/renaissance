# STG-04 T1: the §6.2 fallback, offline specification (draft for Dots, not approved)

Draft 1, 2026-12-24. Written at Dots' request (13:47 UTC review) after both scalar transport
schemes failed floor test 4's transport control (source notes §42). **Nothing here is approved.**
Peter chooses the route; this draft is what he would be choosing. No threshold, budget, accepted
plan text, build, run sheet or host state changes with it. The failed HS-16 record and the
transport calibration stay on record as they are; the 1% budgets are untouched; stage B of T1
stays blocked.

## 1. The route (plan §4 and §6.2)

The plan allows the main run without the floor-history patch if the patch fails T1, with
conservative censoring from sampled states. Today `t1/stages.stage_a_gates` puts HS-16 (φ_c) among
the hard stops, so a failed HS-16 stops for Peter before the fallback is ever reached, and the
production readers refuse the unpatched mode. The fallback therefore needs its own approved route:

- **R1.** Peter approves the fallback route and this specification (after Dots' review).
- **R2.** A separate stage, *T1-F*, is defined beside T1's stages A and B. It runs on the
  **fallback build**: ordered receives, periodic wrap, restart state, tracer velocity, weightless
  tracers, and a witness-only diagnostic build (§4). No floor-history patch. Enzo's physical
  pressure floor (`UseMinimumPressureSupport = 1`, parameter 16) is unchanged.
- **R3.** T1-F's record names the failed stage A record it follows (its SHA-256), says HS-16
  failed and why, and records φ and φ_c as **inapplicable** (never zero, never a number).
  No φ_c is frozen and no stage B record exists. Nothing promotes T1-F to T2 automatically.
- **R4.** T1-F's own hard stops (§5) pass, its qualification (§6) passes, and Peter approves its
  results, before any T2 run sheet uses the fallback.

## 2. Data contract (readers)

- `readers/floor.Floor` gains an explicit **FALLBACK** mode beside PATCHED (UNPATCHED stays
  refused). FALLBACK requires: the approved decision's identity (Peter's message and the T1-F record
  SHA-256), the fallback binary's SHA-256, the run, and the cadence combination (§4 of the plan).
  `phi_c` must be `None`; any number is an error.
- `readers/enzo.Mode` gains `floor="fallback"` for production: MultiSpecies 2, the chemistry,
  inventory and identity checks unchanged; the `Floor_Colour` field must be **absent** (its presence
  means a wrong binary). In PATCHED mode a missing colour still fails.
- Every reduction that reported φ writes `phi: "inapplicable"` and carries the fallback flags of §3.

## 3. The sampled predicate and its propagation

**Floor-capable cell.** Enzo applies the floor in `grid::ComputePressure` as
`if (pressure < min_pressure) pressure = min_pressure`, with
`min_pressure = C (γ − 1) ρ²` and, from `grid::SetMinimumSupport`,
`C = G / (4π) / (π γ (γ − 1)) / a × MinimumPressureSupportParameter × Δx²` (code units, Δx the
cell's own width, a the expansion factor at the step). In specific internal energy e (the
pressure's own branch: e from GasEnergy with the dual-energy formalism, otherwise from
TotalEnergy minus kinetic), the floor acts iff **e < C ρ**, strictly. A sampled cell is
*floor-capable* (A) iff e < C ρ at that dump with that cell's Δx and the dump's a. Equality is not
floor-capable, matching Enzo. The floor acts at every level, not only level 8; level 8 is where it
is meant to act. A is evaluated on every leaf cell and reported by level.

**Margin.** The plan's "within a factor of 4 of the floor-acting density" is **4 C ρ ≥ e**,
inclusive (M). After a level change, or across a gap, the conservative coefficient is used:
C* = the largest C among the levels the gas occupied at the two samples, at the earlier sample's a
(C grows with Δx² and with 1/a, and a larger C makes the floor act at lower density). The factor 4
is the plan's provisional value, to be frozen from T2; this draft does not change it.

**Units of gas.** A tracer carries history between samples. An untraced cell carries none: gas
in it at sample k has no identity at k − 1. Possible exposure is never inferred clean for gas
without identity.

**Rules, per tracer, from sample k − 1 to k** (F is the sticky floor-affected flag):

1. F_k = F_{k−1} or A_k (seen floor-capable now).
2. Possible exposure in (k − 1, k] (X_k) if: A_{k−1} or M_{k−1} (with C*), or sample k − 1 is
   missing (gap: the last sample before the gap is used, and any missing dump makes X true), or the
   tracer has no sample before k (first detection), or its cell changed level and either level
   gives M under C*.
3. A first crossing of the E1 mask or the cooled mask at k is:
   **floor-affected** if F_{k−1}; **uncertain (unknown for P1 and P2)** if X_k or A_k;
   **clean** otherwise.
4. Binding and retention labels for gas with F set, and for every descendant unit holding such
   gas, are censored from that sample on.
5. A clean first crossing stays clean if the floor acts later; later labels (binding, retention,
   E2) follow rule 4.
6. Units: a core's or host's flags are the OR over its linked tracers; a merger's unit takes the
   OR of its progenitors; a split gives each part the parent's flags. A unit with no linked
   tracers is **unassessable**, never clean.
7. §5.1's separate positive through another assessable core is kept.

**Hand-worked cases** (ρ_a = e/C*, the floor-acting density; gas crosses the mask at k):

| Case | At k − 1 | At k | First crossing at k |
|---|---|---|---|
| a | ρ = 0.2499 ρ_a, not A | not A | clean |
| b | ρ = 0.25 ρ_a (4Cρ = e) | not A | uncertain |
| c | ρ = 0.2501 ρ_a | not A | uncertain |
| d | flagged at j < k − 1, diluted to 0.01 ρ_a | not A | floor-affected |
| e | no sample (first detection at k) | not A | uncertain |
| f | dump k − 1 missing, 0.2 ρ_a at k − 2 | not A | uncertain (gap) |
| g | level 7 at k − 1 with ρ = 0.2 e/C(8); level 8 at k | not A | uncertain: with C(8) alone 4Cρ = 0.8 e (would read clean), but C* = C(7) = 4 C(8) gives 4C*ρ = 3.2 e ≥ e |
| h | split: parent X true | parts not A | both parts uncertain |
| i | merge: one progenitor F, one clean | merged unit | floor-affected |
| j | core with no tracers | any | unassessable |
| k | untraced gas, brief pulse between samples starting below 0.25 ρ_a | not A | no record: untraced gas gives no crossing; a tracer passing through that cell would read clean (the false clean §6 must measure) |
| l | clean crossing at k, A at k + 2 | | crossing clean; binding and retention censored from k + 2 |

Each case is a reducer unit test with this expected output, run end to end through the reducer,
the independent reference and the rebuild.

## 4. The witness (diagnostic only)

A small diagnostic patch, `stg04-floor-witness.diff`, built only into a witness binary of the
fallback build: in the hydro solver's call of `ComputePressure` (not the time-step calls), each
cell where the floor raises the pressure appends `FLOOR t level grid i j k ρ e C mass` to a
per-rank log, with CHECK lines and counts as the existing event log has, and the tracers in that
cell at that substep. It changes no field. The sampled path never reads it. Equivalence: the
witness binary's fields equal the fallback binary's bitwise (as Q-01 does for the diagnostic
build today).

## 5. T1-F hard stops

Rerun unchanged on the fallback build: HS-01, HS-03 to HS-15, HS-17, HS-19, HS-23. Restated:

- HS-02 becomes *the fallback build's hydrodynamics equal Enzo with the same infrastructure
  patches and no floor patch*, bitwise (floor test 3's runs).
- HS-16 stays **failed** in the stage A record; T1-F does not rerun or replace it.
- HS-18 becomes *the floor acted on valid finest-level cells*, judged from the witness log.
- HS-20 to HS-22 become the same three tracer cases judged on the reducer's fallback flags
  instead of the patch's decision record.

## 6. Qualification of the fallback (F-01 to F-05)

Fixtures, each with the witness on and a dump at every witness CHECK (the reference cadence):

- **P1, a short pulse:** a periodic box, uniform ρ and T, no gravity, a converging velocity
  v_x = −A sin(2πx/L), MinimumPressureSupportParameter set so that the central gas passes ρ_a for a
  few substeps and returns. A and the parameter are tuned once so that the pulse **starts below
  0.25 ρ_a at the last sample before it and ends before the next**, then frozen. Its gas is
  1-D Lagrangian, so mass coordinates give an exact identity map; tracers on a lattice.
- **P2, floor test 1's collapse** (gravity, 8 levels): identity only through tracers; untraced
  mass reported as unmatched, never as clean.
- **P3, the pancake** (comoving): the floor should not act; any witness line is reported.

For each fixture and each cadence (every reference sample, and every 2nd, 4th, 8th and 16th, plus
the four plan combinations mapped onto a fixture clock where it has one), the sampled path is
rebuilt from the retained dumps alone and compared with the witness on the same history:

- **F-01 false clean:** mass and first crossings labelled clean whose history holds a witnessed
  floor event before the crossing. Reported per cadence. **Any at the plan's cadence stops for
  Peter.** At sparser cadences it is reported, not a pass or fail.
- **F-02 unnecessary censoring:** mass and crossings labelled uncertain or floor-affected with no
  witnessed event. Reported per cadence; no threshold.
- **F-03 unmatched coverage:** mass with no trustworthy identity map, reported apart.
- **F-04 repeated activations against unique exposed mass**, reported apart.
- **F-05 rebuild:** reducer, independent reference and rebuild agree exactly on every case of §3
  and every fixture.

The §6.3 coverage gate stays separate: report the original denominator and what remains
assessable. Fewer than five labelled cores, or over half ambiguous or unassessable, at T2 still
goes to Peter (a costed denser tracer lattice, or field and core feasibility only). Holdout
failure closes unscored. Replay and retention gates unchanged.

## 7. Stop rules for Peter

- Any F-01 false clean at the plan's cadence: stop; the margin is not widened quietly.
- F-05 not exact, or the witness changing any field: stop.
- Any T1-F hard stop failing: stop, as in T1.
- The sampled path cannot be shown to bound exposure on P1 at any cadence: stop, and the fallback
  is not used.

## 8. Costs (estimates, Duet's machine, 4 cores; yixin roughly 2 to 3 times faster per run)

| Item | Estimate |
|---|---|
| Witness patch and fallback builds | about 1 hour of work, 20 minutes of build each |
| Reader modes and reducer rules with the §3 cases | about half a day |
| P1 tuning (once) and runs at the reference cadence | about 2 hours |
| P2 at the reference cadence (40 cycles, 8 ranks) | about 20 minutes per run |
| P3 | about 1 minute |
| Rebuilds at five cadences, comparisons | under an hour |
| T1-F hard stops rerun on the fallback build | about T1 stage A's own time (local rehearsal so far: about 1.5 hours of runs) |

Scientific cost: fewer assessable cores and wider uncertainty, possibly an unscored result.
