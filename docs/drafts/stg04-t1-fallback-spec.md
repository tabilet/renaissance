# STG-04 T1: the §6.2 fallback, offline specification (draft for Dots, not approved)

Draft 3, 2026-12-24 (draft 1 at 13:50 UTC, draft 2 at 13:54; revised after Dots' 13:52 and 13:56 UTC reviews). Not yet an implementation specification: §3a's origin and §6's coverage numbers are open. Written at Dots' request (13:47 UTC review) after both scalar transport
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

- **R1.** Peter approves offline preparation and verification of this route (after Dots' review), not execution; caps come first (§8).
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
- Every reduction that reported φ writes `phi: "inapplicable"` and carries F and U of §3; no
  history field is filled with zeros or flags.
- The mode is an explicit enumerated value checked by equality everywhere; no path takes it as a
  boolean. Provenance binds Peter's decision, the failed stage A record, T1-F's acceptance, the
  production and witness binaries, ICs and configuration, units and code version, the floor
  parameters, the run, the cadence and the verified dumps. Production analysis refuses mixed modes.

## 3. The sampled predicate and its propagation

**Where the floor can act (native, pinned 7409c9a).** `grid::SolveHydroEquations` sets
`MinimumSupportEnergyCoefficient = 0` and calls `SetMinimumSupport` only if
`UseMinimumPressureSupport` and `level > MaximumRefinementLevel − 1`, so **only cells on the
finest allowed level (level 8 in the main run) can be floored**; on every coarser level the
coefficient is zero. There, `C = G_code / (4π) / (π γ (γ − 1)) / a_code × K × Δx_8²`, with
G_code Enzo's `GravitationalConstant` in code units, K = `MinimumPressureSupportParameter` = 16,
Δx_8 the level-8 cell width in code units, and a_code the code-unit expansion factor at the grid's
time (`CosmologyComputeExpansionFactor` returns a × (1 + InitialRedshift), so a_code is **not**
1/(1 + z)). `grid::ComputePressure` (ideal-gas branch, lines 149–158 and 229–238) forms
`p0 = max((γ − 1) ρ e, tiny_number)` and `pmin = C (γ − 1) ρ²`, and raises p0 to pmin iff
`p0 < pmin`, before the nine-species H₂ γ correction scales the pressure (lines 248–306).

**Sampled capability A.** At a dump, a leaf cell is *floor-capable* iff it is on the finest
allowed level, `UseMinimumPressureSupport` is on, ρ, e, Δx and a_code are finite and positive,
and `p0 < pmin` evaluated with the build's own types (its float, FLOAT and constant
precision, bound from the build's macros), operations and order as `ComputePressure`
(tiny_number included), checked against native values at one-ULP boundary samples. PPM, the ideal-gas equation of state and no
magnetic, cosmic-ray or other pressure terms are required, or the reader refuses. A is a
capability at the sampled state, never a witnessed activation. The witness (§4) records both the
raise in that branch and the final pressure after the H₂ correction, so the two are told apart.

**Margin M.** For a prior state with density ρ and energy e (on any level), M iff
`4 C₈ ρ ≥ e`, inclusive, with C₈ the level-8 coefficient at that state's a_code. This is a
density margin for that fixed prior energy, not a bound on the evolution. A coarser
"hypothetical" coefficient would be more conservative, but it is not the floor's coefficient; it
is listed only as a separate margin change Peter could choose (§7), with its cost in censoring.

**Two persistent histories per tracer**, both sticky and never reset:
- **F** (sampled floor capability): set at the first sample with A in the tracer's cell.
- **U** (possible unseen exposure): set at the first interval (k − 1, k] with any of: M at
  k − 1; a missing dump or a gap; a change of level across the interval; missing, invalid or
  non-finite prior ρ, e, a or identity; or, at the tracer's first sample, an origin that is not
  a **verified clean origin** (§3a). Carried with its provenance across segments, restarts,
  chunks and cadence changes; never reset.

**§3a Verified clean origin (open).** Tracers are created at the start (z = 200), but regular
samples begin at z = 30 (or z = 22). A tracer's first sample can start with U false only if the
whole interval since its creation is shown floor-free by independent, complete evidence: for
example, a per-cycle record that no grid on the finest allowed level existed before that sample
(the floor's coefficient is zero on every coarser level), or a complete production event log
(§4) with no raise. Without such evidence the prefix is unknown and every later first crossing
of that tracer is uncertain. A first observed member, a re-entry, a late detection or a resumed
chunk is never a clean origin. The assessable counts this leaves are reported before any score;
all-uncertain is a valid conservative result, but it does not qualify P1 or P2.

**First events, per tracer, for each of the two masks (E1 and cooled):**
- Already in the mask at first detection: **left-censored**, not a first crossing.
- First crossing at k: **floor-affected** if F was set before k; **uncertain** (unknown for P1
  and P2) if U was set at any interval up to k, or A at k; **clean** otherwise, and then only for
  a tracer continuously matched since its first sample.
- A clean first event stays clean if the floor acts later. Binding and retention labels are
  censored from the first sample with F, and uncertain from the first sample with U; E2 onset
  and loss likewise.
- A sampled A whose inputs are invalid is recorded as invalid (unknown), never as false.

**Cores and hosts.** At each dump a core's members are the tracers in its cells at that dump.
Each member keeps its own F and U; nothing is copied to other members or units on a split or a
merge, and a unit's record is an aggregate of its members' records at that dump. A core is
assessable for a first event only if every one of its leaf cells is checked for A at that dump
(traced or not), no leaf cell has A, and no member has F or U. §6.3's tracer gates (at least
ten, a strict majority, mass recovery within a factor of 2) do **not** bound untraced mass;
untraced and identity-missing mass are reported apart, and whether only fully evidenced clean
cores qualify, or a stated partial-coverage estimand is useful, is Peter's choice. §5.1's separate positive through another independently assessable core is
kept, and every unknown stays in its denominator.

**Hand-worked cases** (one tracer, continuously matched unless said; ρ_a = e/C₈ at that sample; a clean result needs a verified clean origin, §3a):

| Case | History | First crossing at k |
|---|---|---|
| a | verified clean origin; 0.2499 ρ_a at k − 1, level 8, not A at k | clean |
| b | 0.25 ρ_a at k − 1 (4C₈ρ = e) | uncertain |
| c | 0.2501 ρ_a at k − 1 | uncertain |
| d | A at j < k − 1, diluted to 0.01 ρ_a | floor-affected |
| e | no verified clean origin (prefix unseen) | uncertain |
| e′ | first detected at k already in the mask | left-censored |
| f | dump k − 1 missing | uncertain |
| g | level 7 at k − 1 with ρ = 0.2 e/C₈, level 8 at k | uncertain (level change), though M is false |
| g′ | the same at level 8 throughout, verified clean origin | clean |
| h | 0.26 ρ_a at k − 2, 0.1 ρ_a at k − 1, crossing at k | uncertain (U set at k − 1 persists) |
| i | split at k − 1: member tracers keep their own F, U | each member as its own history |
| j | merge at k − 1 of a core with one F member and one clean member | the F member floor-affected, the clean member clean; the merged core is not wholly clean |
| k | core with no tracers | unassessable |
| l | untraced gas in the mask after a pulse between samples | a crossing that exists but is unassessable (untraced) |
| m | verified clean origin, clean crossing at k, A at k + 2 | clean; binding and retention censored from k + 2 |

Each case, for both masks and for the retention and descendant labels, is a reducer unit test run
end to end through the reducer, the independent reference and the rebuild.

## 4. Builds and the witness

- **Production fallback binary:** ordered receives, periodic wrap, restart state, tracer velocity,
  weightless tracers, and the write-time digest patch HS-01 needs. No floor-history patch, and no
  reference to its globals, fields or diagnostics; sealed by its own SHA-256.
- **Witness binary:** the same plus `stg04-floor-witness.diff`. In the hydro call of
  `ComputePressure` only, each finest-level cell whose pressure is raised appends
  `t cycle level grid i j k active ρ e p0 pmin p_final mass` (p_final after the H₂ correction),
  with the tracers in that cell (native IDs), to a per-rank log closed by CHECK lines with counts,
  as the existing event log has. Ghost cells are logged with `active = 0` and reported apart. A
  run's log is complete only with every expected CHECK; an empty log with complete CHECKs is
  "no raises", a missing log is a failure. It changes no field: the witness run's fields equal the
  production binary's bitwise on matched ICs and parameters (Q-01's analogue).
- Production analysis refuses dumps whose mode, binary or decision provenance differ, and never
  mixes modes.

## 5. Hard stops and qualification on the fallback route

Every gate keeps its original reason and evidence; each needs Peter's approval of this mapping.

| Gate | On T1-F | Evidence |
|---|---|---|
| HS-01 write-time digests | restated | the same check with the fallback schema (no Floor_Colour, no history fields; absent-field and payload corruptions instead of φ corruptions) |
| HS-02 unchanged hydro | restated | witness on vs off against the production fallback binary, bitwise; the infrastructure patches' own changes checked by their own controls (restart, tracer velocity, weightless tracers, wrap) |
| HS-03 to HS-08, HS-11 to HS-13, HS-15, HS-17 | unchanged | as T1, on the fallback build |
| HS-09, HS-10 tracer leaf cases | restated | native leaf ownership from the witness and the reducer's fallback flags, without φ |
| HS-14 yt round trip | restated | fallback schema |
| HS-16 φ_c | **failed, kept** | the stage A record; not rerun |
| HS-18 floor physics | restated | witness: raises on active finest-level cells with the floor on; none with it off or on coarser levels; ghosts apart |
| HS-19 reducer on the pancake | restated | an unpatched pancake |
| HS-20 to HS-22 native tracer geometry | kept as native checks | ghost source, removed-child seam and right face witnessed natively (ownership and migration), plus the sampled logic on the same runs |
| HS-23 verifier, adapter, cap | restated | fallback schema with equivalent corruptions |
| Q-01 to Q-09 | inapplicable | they qualify the history patch, which is not built; their record stays |
| F-01 to F-05 | new | §6 |

## 6. Qualification of the fallback (F-01 to F-05)

**Fixtures** (each with the witness on and a dump at every witness CHECK as the reference):
- **P1, adversarial pulse:** a periodic box, no gravity, a converging flow v_x = −A sin(2πx/L)
  whose centre reaches the finest allowed level, where the floor is enabled, and passes ρ_a for a
  few substeps. Labelled as adversarial: its K and maximum level may differ from production. It is
  run as **paired histories** with sampled states indistinguishable at the plan cadence, one with
  a witnessed raise between saves (starting below 0.25 ρ_a at the last save) and one without.
  E1 and cooling need not occur in it, so deterministic **injected crossing indicators** at known
  times test the reducer's semantics.
- **P1-prod:** the same with K = 16 and the production level structure, as a separate witness.
- **P2, floor test 1's collapse** (gravity, chemistry, 8 levels): natural crossings; identity only
  through tracers.
- **P3, the pancake** (comoving): expected no raises; a complete empty log is required.

Positive controls across the fixture set: known exposed trajectories (P1, P2), known clean ones
with a verified clean origin, untraced ones; P3 is a floor-off-in-effect control with a complete
empty log. P1's paired histories are checked to be indistinguishable at the plan cadence, not
assumed. **Minimum matched coverage is open:** a numerical criterion, its denominator and its
failure handling go to Peter before any outcome is seen. If identical sampled observations hold
one exposed history, a clean verdict is wrong for one of them; if both read uncertain, the
censoring cost is the result, and it is not evidence of assessable clean cores. Schedules: the four plan start and cadence combinations mapped onto each fixture's
clock where it has one, each with its kept outputs, predeclared before any run.

- **F-01 false clean:** matched tracer histories labelled clean with a witnessed raise before
  the crossing. **Any at a plan cadence on a qualified matched history stops for Peter**; the
  margin is never widened automatically. Not evaluable where matched coverage is below the
  predeclared minimum; zero audited crossings or zero matched mass is not a pass.
- **F-02 unnecessary censoring:** uncertain or floor-affected with no witnessed raise, where
  coverage supports it; a cost, reported.
- **F-03 coverage:** total, matched and unmatched mass per fixture and time, on one denominator,
  with the minimum matched coverage predeclared.
- **F-04 activations:** repeated raises and, only where the mass-coordinate mapping supports a
  union (P1, after its conservation and periodic unwrapping are checked on the discrete grid),
  unique exposed mass.
- **F-05 rebuild:** discrete labels, keys and censor histories equal exactly between reducer,
  reference and rebuild; floats under the existing approved comparisons.

**Expected outcome, stated beforehand:** P1's paired histories are built to be a counterexample.
If the plan cadence then gives a false clean, the fallback as written stays blocked. What Peter
could choose then, each as its own decision: a stronger unknown rule (§7), a denser cadence, a
direct event-only diagnostic in the production run, or field statistics only.

## 7. Stop rules and Peter's later choices

- Any F-01 false clean at a plan cadence: stop.
- F-05 not exact, the witness changing any field, an incomplete witness log: stop.
- Any T1-F hard stop failing: stop, as in T1.
- Insufficient disk or time for the witness at the reference cadence: stop, report; nothing is
  deleted to fit.
- Separate choices Peter could make after a stop: a larger margin coefficient (hypothetical
  coarser level) with its measured censoring cost; a denser cadence; a production event log.
- If the sampled path labels any P1 exposed history clean at a plan cadence, or leaves no clean
  control assessable, the sampled-only fallback is not used; Peter chooses among the options
  above or field and core feasibility only.

## 8. Costs (to be bounded by a small benchmark first)

Estimates from Duet's machine (4 cores); each item gets a cap on wall time, ranks, memory, peak
disk and retained evidence before it runs, from a short benchmark of the witness at the reference
cadence, which can write many dumps and log lines across levels.

| Item | Estimate |
|---|---|
| Production and witness builds | about 1 hour of work, 20 minutes of build each |
| Reader modes, reducer rules and the §3 cases | about a day |
| P1 tuning and paired runs, P1-prod | about half a day |
| P2 at the reference cadence (40 cycles, 8 ranks) | about 20 minutes per run, plus the log |
| P3 | minutes |
| Rebuilds at the four plan schedules and comparisons | about an hour |
| T1-F hard stops on the fallback build | about stage A's own time |

Scientific cost: fewer assessable cores and wider uncertainty, possibly an unscored result, and
possibly a blocked fallback (§6). No cosmological leakage bound is claimed and no 1% budget is
relaxed.
