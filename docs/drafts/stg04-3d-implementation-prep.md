# STG-04 minimal 3D comparison: implementation preparation (draft 5)

**Status.** Draft 5, 2026-12-18. Draft 1 was written for Peter on his agenda's item 3 ("Prepare the
accepted STG-04 3D comparison", 00:13 UTC; "Start all four", 00:22 UTC) and reviewed by Dots
(a0f8f7a, revise). Draft 2 folded in that review and recorded phases A1 and A2, which Peter
authorised at 01:51 UTC; Dots reviewed it with the code (28354b6, revise). Draft 3 recorded the
corrections that review asked for; Dots reviewed it (eded28a, revise) and gave a numerical case in
which the fit could drop a real family effect. Draft 4 recorded the fix; Dots passed it (396161f,
revise) and found one remaining decision error, which draft 5 corrects (§3.9). The frozen P1a flux
features stay as §5.1 has them. **Accepted by Dots on 2026-12-19 (f159c71)**, with evaluability kept
non-rescuable by the conditional generator. Acceptance covers preparation only: every step on
yixin, every install and every download still waits for the approvals in §6.

**What this is.** A plan for building and checking everything the accepted run plan needs before
its first step on yixin: the code, the inputs, the configurations, the analysis scripts and the
checks, in order, with what each is verified by before any run.

**What this is not.** It changes nothing in the accepted plan
(`docs/drafts/stg04-3d-minimal-run-plan.md`, draft 11, accepted by Dots in 49563f1), its §5.1, the
count design note's draft 7 or the rule-S note's draft 5. Where this document and the plan differ,
the plan holds, and the difference is a defect here. Section references (§n) are to the accepted
plan. Nothing has been installed, downloaded or run for this document.

**Scope gate.** `AGENTS.md` keeps "producing cosmological simulations" out of scope until M22 is
approved (§8). Phase A below writes and tests project code on synthetic data only and produces no
simulation; it needs only Peter's go-ahead to start. Every step on yixin, every install and every
upstream download waits for the approvals named in §6 of this document.

## 1. What "prepared" means

The comparison is prepared when:

1. every component in §3 exists in the repository, with unit tests on synthetic fixtures whose
   answers are known, and those tests pass;
2. a **traceability table** maps every rule in the accepted plan that code must carry (§2 to §6 and
   §5.1) to the function that carries it and the test that checks it, and Dots has reviewed the table;
3. the Enzo patch (floor scalar, sticky tracer flag and, if chosen, the write-time digest) exists as
   a diff against one pinned commit, and Dots has reviewed it;
4. a run sheet exists for T0, T1, T2, T2b, T3 and the main run, each naming its inputs, commands,
   budget, outputs, return branch and the approval it waits for;
5. the open implementation choices in §5 are settled by Peter (and Dots where marked), without
   changing the plan.

Only then is the T0 request put to Peter. T0 itself is approved on its own (§4 of the plan).

## 2. Where the code lives

- `experiments/stg04_3d/`, a Python package, tested with
  `python -m unittest discover -s experiments/stg04_3d`, as the repository's other experiments are
  (`tech-stack.md`). Subpackages:
  - `common/`: cosmology clock t(z), units, the output grid, keys (dump time, cycle), hashing;
  - `inputs/`: transfer table, initial gas state, streaming boost, tracer lattice, seeds;
  - `params/`: the Enzo parameter-file generator and its templates;
  - `driver/`: the chunk driver, gates, verification, deletion, duplicates and the watcher;
  - `reducer/`: the per-dump reducer (§6.1 to §6.6);
  - `reference/`: the native reference pass, kept in its own subpackage with no imports from
    `reducer/` (§2: "sharing no code with it beyond the HDF5 reader");
  - `rebuild/`: rebuilding every outcome, feature, transition, bracket, ledger entry, replay input
    and P2 input from either record set, and the two-way comparison;
  - `analysis/`: P1 (eligibility to closure), the mock study, P2, V0 to V3;
  - `forecast/`: §4's forecast, the combination subsampling and the choice rule;
  - `t0/`: the read-only host inventory.
- `experiments/stg04_3d/enzo-patch/`: the patch as a diff, with a README naming the pinned commit.
- `experiments/stg04_3d/runsheets/`: one run sheet per step.
- `experiments/stg04_3d/README.md`: reproduction notes, as `AGENTS.md` asks.

Records from yixin come back on `local/stg04-3d-<step>` branches (§2), never on this branch.

## 3. Components

Each entry names the plan sections it carries, what it needs, how it is checked locally before any
run, and the run step that checks it for real.

### 3.1 Common pieces

- **Cosmology clock.** t(z) and z(t) for §1's cosmology (radiation included), used for the 1.1 Myr
  grid. *Local check:* against the closed form for matter plus Λ (radiation off) to 10⁻¹⁰, and
  the ages at the plan's redshifts. Draft 1 called about 268 and 245 Myr the time from z = 30; those
  are the ages at z = 15 and 16. The age at z = 30 is 98.9 Myr, so segment 2 lasts 169.3 Myr to
  z = 15 and 145.9 Myr to z = 16 (Dots, a0f8f7a item 3). Written in A1.
- **Output grid (§2).** t_k = t(z = 30) + k Δt_c, Δt_c = 1.1 Myr, to the endpoint; kept dumps at
  z = 22, 20, 18, 17, 16 and (A) 15 off the grid; fallbacks: the z = 22 start keeps grid points at or
  after t(z = 22), the 4.4 Myr cadence keeps k divisible by 4. *Local check:* transient saves
  (grid points after the transition dump and strictly before the endpoint) number 153, 102, 38 and
  26 for combinations (i) to (iv) under option A, and 132, 81, 33 and 21 under B; each fallback is a
  subset of the base grid; kept dumps and the endpoint are distinct extra saves (closest to a grid
  point: 0.078 Myr), present in every combination; no other times. Written in A1.
- **Keys and hashes.** Every record keyed by (dump time, cycle); SHA-256 helpers; the sealing
  manifest (§2, "Sealing").

### 3.2 Inputs and initial conditions (§1, §4 T1 IC checks)

- **Transfer table.** A script that runs CAMB 2.0.5 (the M07 build, `experiments/m07/build_camb.sh`)
  at z = 200 with §1's parameters and writes CDM, baryon and total columns, k in the generator's
  units, k_max ≥ 1,200 h/Mpc, and records σ₈ for this A_s. *Check, when run:* T1's IC check (a), σ₈
  and P(k) against CAMB's input spectrum to 0.5%, written now as a test that reads the table.
- **Initial gas state.** T_gas and x_e at z = 200 from RECFAST via CAMB, x_H₂ from one published
  primordial chemistry history (source to be chosen, §5 item 4), written with sources before T1.
- **Streaming.** v_bc = 30 km/s × (1 + 200)/(1 + 1020) = 5.9 km/s along +x; the boost adds this to
  the gas velocity and updates total energy. *Local check:* the formula, and total energy equals
  internal plus kinetic after the boost on a synthetic field (T1's check (c) in code form).
- **IC generator configuration.** For the generator chosen in the install request (§5.2 and §5
  item 5 here): a config template for 256³ at 1.0 Mpc/h, 128³ at 0.5 Mpc/h (T2), 64³ for T1's mode
  check, with the seeds of §5.1 (S_main = 20261217, T2 = S_main + 1, T3 = S_main + 2) and the tracer
  lattice. *Check, when run:* T1's IC check (b), realized fields mode by mode against the
  generator's own white-noise phases, transfer and grid window; the comparison script is written
  and tested locally on a synthetic field built from known phases.

### 3.3 Enzo parameter files (§1, §2, §4)

- A generator that writes every parameter file from one configuration, with variants for T1's test
  problems, T2 (0.5 Mpc/h, 128³), T2b (its dense window), T3, and the main run under each of the
  combinations (i) to (iv) and options A and B; segment 1 (restart dumps at least every 24 wall
  hours) and segment 2's chunks (§2).
- Settings carried: Grackle with `primordial_chemistry = 2`, Compton cooling and the CMB floor;
  refinement to level 8 on overdensity and Jeans length (4 cells);
  `UseMinimumPressureSupport = 1`, `MinimumPressureSupportParameter = 16`; PPM with dual energy,
  64-bit; `WritePotential = 1`; tracers; `TimingCycleSkip`; `StopCPUTime` per chunk.
- *Local check:* the variants differ from the main run only where the plan says (box, root grid,
  seed, schedule, endpoint); a golden-file test for each variant.
- *Not knowable until the source is read:* exact parameter names for tracers, the floor's meaning,
  the Jeans convention, restart-and-stop, any pause mechanism (T1's source checks, §4). Each is a
  named placeholder in the templates, filled from the source reading (phase B) and confirmed in T1.

### 3.4 The Enzo patch (§1, §2, §4 T1)

- **Part (a), floor scalar:** a conserved mass-fraction field φ, advected and refined like a species,
  set to 1 in any cell where the floor raises the pressure, at the point in the step where the floor
  is applied.
- **Part (b), sticky tracer flag:** set on tracers in such cells, kept through restarts, refinement
  and MPI boundaries.
- **Part (c), write-time digest (only if chosen over Fletcher32):** a digest of each dataset's
  in-memory buffer written to a sidecar before the data reach the file system (§2, verification
  step 3).
- *Prepared now:* the diff against one pinned commit, written from a read of that commit's source
  (phase B); the nine floor-patch test problems of T1 as parameter files; the scripts that judge each
  test against its stated expectation, including the shear-layer **leakage** per crossing time
  (test 4, where φ_c is frozen) and the **missed affected mass** of test 9 against the 1% acceptance
  limit. *Local check:* the judging scripts on synthetic outputs that pass and that fail each test.
- *Approval:* Dots reviews the diff; Peter approves it with the install list (§8 row 3). The patch
  is not built into the main run unless tests 1 to 8 pass and test 9's missed mass is at most 1%
  (§4); otherwise the fallback censoring of §6.2 is used, and the reducer carries that branch too.

### 3.5 Driver, verification and watcher (§2, §3)

- **Driver.** The chunk chain from the z = 30 transition dump to the endpoint, each chunk to the next
  grid time or kept redshift; the four gates before each chunk; the final drain; retained files never
  deleted; the deletion gate (T2's full-cadence check and replay passed, or Peter's written waiver
  naming deletion of unique transient dumps; P1 scored only if T2's full-cadence check passed);
  the one pause-and-retry rule, one failure retry from the last verified dump, a second failure
  ending the run; duplicate keys (identical: no change; different: pause, keep both, rebuild one
  chain); the seven-day elapsed clock across segments, chunks, restarts, pauses and the drain.
- **Disk gates.** Launch: every scheduled write at T2's measured sizes × 8 × 1.25, space reserved
  for every retained file, plus 20 GB. Before each write: the next write, plus space still reserved,
  plus 20 GB. A write never starts without space.
- **Verification.** Hierarchy and log completeness; every expected dataset with its shape and type
  (gas fields, species, φ, potential; DM; tracers with the sticky flag); every payload read in full
  against its write-time digest, then the file's SHA-256; the dump loads as a restart and stops
  before its first step, with particle counts, the DM and tracer ID sets and the set of flagged
  tracer IDs matching. The weaker read-back mode exists only as a recorded fallback on Peter's
  decision.
- **Watcher.** Every 30 s: summed resident memory of Enzo and reducer processes, free disk, last root
  step and redshift; stops at free disk below 20 GB, memory above 85% of RAM, or two hours without a
  root step.
- **Corruption injector.** Makes T2's injected faults on copies: a missing dataset, a truncated file,
  overwritten payload bytes, a single flipped bit that still reads and restarts, and two tracers'
  sticky flags swapped.
- *Local check, on a fake Enzo and a fake reducer* (small Python stand-ins that write synthetic
  dumps on the same grid): every driver and failure case T2 runs for real (§4): a slow reducer (Enzo
  waits, nothing deleted early), a reducer killed mid-dump, Enzo killed mid-chunk, a deletion that
  does not complete, duplicates identical and altered, each injected fault failing verification and
  pausing the driver, the exemptions of the deletion gate, the disk gates refusing a write that
  cannot finish, and the elapsed clock and stop rules in order. Restart-load verification is stubbed
  locally and tested for real in T1 and T2.
- *Further failure injections* (Dots, a0f8f7a item 4), on the same fakes: a stalled reference pass
  and a killed one; a disagreement between the reducer and the reference record; writes interrupted
  just before, during and just after the durable commit, each followed by a restart. Each case
  checks that nothing is deleted early, that the evidence of the failure is retained, that the
  memory watcher counts the reference job with Enzo and the reducer, and that a digest failure never
  falls back to the weaker read-back mode by itself (only Peter's recorded decision does). These
  tests check the driver's logic only; the adapters, the digest mechanism, the save cadence and the
  real resource use are established only by T1 and T2.

### 3.6 Reducer (§6.1 to §6.6)

Written against plain NumPy arrays, with a thin adapter that reads Enzo dumps through yt and h5py;
the algorithms are tested locally without the adapter (see §5 item 1).

| Part | Carries | Local fixture with a known answer |
|---|---|---|
| Halos | FoF (b = 0.2, at least 32 particles), shrinking-sphere DM centre, R_200 by spherical overdensity, completeness against an analytic mass function | Poisson-sampled NFW and uniform halos; a mass function test from a synthetic catalogue |
| Binding | Isolated self-energy W_self with §6.1's softening and the cube self-energy −0.941 G m²/Δx; direct summation below the tree limit, Barnes–Hut above; K, E, 2K/\|W_self\|, surface term; bootstrap | Uniform sphere (−3GM²/5R), Plummer sphere; tree against direct summation to 0.5%; invariance under a constant added to the stored potential |
| Fluxes | Ṁ_in, Ṁ_out, Ṁ_net at fixed radii, at R_200 with v_s by backward difference, at the aperture surface moving with its centre; 20-particle support; flags | Uniform radial inflow (Ṁ = 4πr²ρv); a static field with a moving surface; translation of the whole box changes no inflow measure (§6.1 item 6) |
| V2 | η, both fluxes, the residual, q, flags | Gas and DM inflow in cosmic proportion gives η = 1 |
| Incoming state | T, species, momentum and energy fluxes weighted by inward mass flux in the surface's frame | A two-stream shell with known weights |
| Potential and work | Φ(r) from the isolated self-potential within the largest radius, zero at infinity; ∫ρ ∂Φ/∂t dV and the potential-energy flux | Point mass and uniform sphere; a deepening potential with known work |
| Apertures | S-F1 to S-F5: the iterated centre (1% of r_a, at most 20 iterations, flags), bulk frame, homologous fit, J, inertia tensor, K_res, gas-only energies, external term, flags; the DM-peak sensitivity case; the S-F4 mapping and its infeasible flag | Rotating, contracting uniform sphere with known a, J and K_res; a non-converging centre |
| Masks and cores | E1 and the cooled label (cuts inclusive, x_H₂ = ρ_H₂/(2Xρ)); cores as connected regions; core energies, external term, contraction speed, floor and finest-level flags; the common 20 pc aperture; E2 onset and loss | Synthetic grids with known components; T1's linking case (a), one E1 component with two 400 K regions |
| Links | Host links with DM shares and merger brackets; core links by tracer share, splits and merges (tracking IDs only, S-B6) | Synthetic merger and split sequences |
| Units and tracers | Unit assignment at z = 22 and z = 18 (smallest r/R_200 on overlap); tracer records; memberships; compressed per-particle group IDs; decision-unit lists with exclusion reasons | Overlapping spheres; T1's linking case (b), three units with no strict majority |
| Ledger and histories | S-R1, S-R2, S-R5, S-R8, S-M1 to S-M6, S-O1 to S-O3, S-R3; brackets with the four kinds of missing information (§6.5) | Hand-built histories for each rule, including empty rosters reported as unavailable, a success outranking unknown ancestry, unresolved order carried both ways |
| §6.4 clumps | Whole-box gas clumps (gas mass ≥ 3 × 10⁴ M☉), outside every R_200 with f_g > 0.6, tracers recorded | A synthetic gas clump away from halos |

The clump finder is yt's (§6.4). Its frozen overdensity and the exact shell radii are left to the
amendment (§5.1, "In the blind amendment"); the code takes them as configuration.

### 3.7 Native reference pass (§2)

- Recomputes items 1 to 8 of §2's list from the native fields with its own code: FoF, centres,
  R_200, links; baseline H inputs and its own self-energy and tree; fluxes and supply; potential and
  work; apertures; masks, cores, member tracers and core links; P1b and P2 inputs; tracer records and
  unit assignments.
- **Independence** (Dots, a0f8f7a item 2: an import scan is weaker than §2). A test walks the
  transitive dependency trees of `reducer/` and `reference/` and fails if they share any project
  module other than the HDF5 reader. Units, the clock, keys, geometry and mask helpers are not
  shared: `reference/` carries its own copies written from the plan, because a shared helper would
  carry one mistake into both paths. Where the plan's numbers allow, the reference uses a different
  algorithm: for example a grid-linked FoF where the reducer uses a KD-tree, and a separately written
  tree for the self-energy. Both are written by the same author, so a shared misreading of the plan
  is not excluded; the mitigations are the every-dump comparison, T2's native check on one dump in
  ten by separate yt scripts (§4), the traceability table, and Dots' review of both against the plan.
- *Local check:* fixtures whose answers are derived by hand, not by either code, run through both
  paths and compared to those answers. Then one-sided errors are planted in each path in turn (a
  wrong unit factor, a shifted centre, an off-by-one mask cut, a dropped key) and each must be caught
  by the comparison.

### 3.8 Rebuild and comparison (§2, §4 T2 full-cadence check)

- **Comparator.** Matches the reducer's records and the reference record on keys in both directions
  (a key on one side only is a failure) and compares values within tolerances frozen from T2.
- **Two rebuilds**, one from the compact files alone and one from the reference records alone, of
  every outcome, P1 feature (H, fluxes, offset and R5), first transition (E1, the cooled label, E2
  onset and loss), bracket, history, uncertainty flag, the cohort ledger, every replay input, and
  P2's candidate lists, patch scores, Jeans control and union costs, at full cadence; then the two
  are compared. A P1 input that fails leaves P1 unscorable; a P2 input that fails marks P2 deferred
  without touching P1.
- **Separate user.** The run sheet makes the reference rebuild run as a user that cannot read the
  reducer's output directory, and records the permission check.
- *Local check:* a synthetic run of 30 dumps, reduced and referenced by both codes, rebuilt both
  ways and compared; then each kind of planted disagreement (a missing key, a drifted value, a
  transition on one side only) detected.

### 3.9 P1 analysis and the mock study (§5.1)

This part needs no Enzo output to be written and tested, and it is where an error would cost the
most, so it comes first among the analysis pieces.

- **Pipeline.** Eligibility (cumulative ancestry, left censoring, at least 3 samples, valid
  features); the pre-crossing flux summary with sample count and longest gap; the outcome rule in its
  order (positive; unknown by a core; unknown if lost before the outcome; negative); ranking and
  locked top K with unknowns not refilled; censoring for timing; baseline H, P1a and P1b; weights
  fitted on T2, or the equal-weight rank fallback below 10 assessable positives; hash tie-breaks;
  the K rule and its failures; the stop floor; G₀, G_L and G_U; families, signatures and mass strata;
  the whole-family permutation test with residualizing fits, 10,000 draws, "unevaluable" below 1,000
  distinct permutations, p = (1 + count) / (1 + draws) with ties counted, found only if G_L ≥ 3 and
  p ≤ 0.05; the fixed sequence P1a then P1b; the bootstrap interval with discards; imprecision
  first; unscored closures.
- **Mock study.** Pre-exclusion families with H and the eligibility record drawn together; jitter;
  the small-T2 family law; the multinomial outcome model with a family effect; B = B_H + B_F + B_⊥
  with B_⊥ independent of F given H, jointly, and u_F, u_⊥ independent of u_out; scenarios (a) to
  (d); the pilot grid (12 values × 200 pairs × 500 holdouts), usability at 100 of 200, the choice,
  the fallback (greatest mean, smallest on ties), "target not reached", uncalibrated, dependent
  cells, the joint recheck of (c), the infeasible fraction above 20%, feasible sizes; scored mocks;
  evaluability at least 80%; P1b's three counts per feasible size; false claims (at most 66 of
  1,000 for P1a; c(n) = k − 2 for P1b); coverage with fresh draws conditioned only on 2K units,
  discards above 5% unstable; the conditional generator fallback.
- **Tests Dots asked to keep as implementation tests** (49563f1), each its own unit test:
  1. 99 usable pilot pairs of 200 make the grid value unusable; 100 make it usable; the same rule
     for (c)'s joint recheck;
  2. each increment checked on its own: in (c), a P1a increment that reaches its target cannot
     carry a P1b increment that does not, and the reverse;
  3. an infeasible (b) cell: a false-claim count above c(n) vetoes P1b's calibration; a count within
     c(n) adds nothing; it never supplies coverage, so (b) with no feasible size leaves P1b
     descriptive.
- **The 49563f1 case as a named test** (Dots, a0f8f7a item 1): at K = 4 with zero baseline
  recoveries, (b) can hold +3 but neither (c) size can hold both increments; with every feasible (b)
  check passing, P1b stays descriptive and P1a stays independently assessable. An empty (c) loop
  that passes would fail this test, which the empty-(b) test alone would miss.
- **Further assertions from the same review:** missing required coverage fails; n = 199 fails and
  200 passes at each feasible size of each scenario; exactly 20% infeasible is not infeasible and
  above 20% is; no usable grid value gives uncalibrated; dependent cells; pilot, recheck, scored,
  target and test draws come from separate streams; targets are conditioned on size only, so
  holdouts below the stop floor or with few families are kept.
- **Further boundary tests:** c(1,000) = 66 and c(200) = 17 from the exact binomial tail;
  K = 3 with a +6 target is infeasible; a holdout below 2K units is unscored; fewer than 20 families
  gives "too few families"; fewer than 10 positives gives the stop floor; a G₀ interval wider than
  the positive count gives "imprecise" over a found test; unknowns in both top K cancel in G_L and
  G_U; an unresolved crossing makes its units unknown, never negative.
- **Timing.** The pipeline records its time per scored mock and per pilot pair, so T2 can price the
  study for the forecast (§4).
- **Corrections after Dots' review of the code** (28354b6):
  1. *Fit to generator.* One conversion (`mockgen.outcome_law`) from the fitted law to the
     generator's: P1's outcome codes (−1, 1, 0) are converted to the fit's (0, 1, 2) and anything
     else is refused, so an unknown can never be read as a negative; intercepts absorb the mean of H,
     because the generator centres H; zero variance gives loading 0, never a missing value; sparse
     and constant fits keep their constant unknown probability; a non-finite law is an error. The
     real study's laws are built only by `mockgen.t2_laws`, which requires the EPS merger rate, the
     measured between-family spread and the effect directions; the synthetic defaults are for tests
     and cannot reach that path.
  2. *Fitting method.* See §5 item 3.
  3. *Final decisions.* Imprecision is decided before the gate: a P1a claim needs a found test and
     a G₀ interval no wider than the number of positives, and P1b is opened only behind a P1a claim,
     with its own imprecision rule. The raw test results are kept as diagnostics. The mock counts
     use final claims. An empty development set gives "no feasible K" without failing. The real T2
     entry point (`p1.freeze_t2`) makes P1 descriptive below 10 assessable positives, separately from
     the mocks' fallback weights. The conditional generator is marked pending
     (`p1.conditional_generator_test`), so until it is written a failed permutation calibration
     leaves P1 descriptive.
  4. *Records.* A (c) grid that reached only its fallback stays "target not reached" even if the
     recheck reaches both targets, and both stages are recorded. Every pilot pair keeps its G₀,
     G_L and G_U means and spreads, its discard fraction, its time and, if unusable, why. Each scored
     mock draws one set of target holdouts shared by P1a and P1b. Infeasible cells keep their
     diagnostics and stay out of power and coverage.
  5. *Pending wiring.* The traceability table now lists what still waits for real inputs: the
     reducer-to-universe wiring, the pre-crossing flux summaries, the sealed top-K record, and the
     T2-fitted laws.
- **Corrections after Dots' review of draft 3** (eded28a):
  1. *Family effect on two scales.* The family effect is now a standard normal z with one scale
     per contrast, a_pos and a_unk. The old form (s, l) could call s = 0.005 with l = 200 the
     variance boundary although the unknown contrast's family effect has a standard deviation of 1;
     Dots' figures for that case (E[p] = 0.36006, E[p²] = 0.16771 against E[p]² = 0.12964) are a
     named test. The boundary now needs both scales below 0.01, or no penalized likelihood gain over
     a converged fixed-effects fit. A small positive scale with a material unknown scale, and an
     effect on the unknown contrast alone, are kept (named regressions).
  2. *Order checks.* The order-15 against order-30 refits now compare both scales, b_pos and b_unk,
     and probabilities on every row at z = −1, 0 and 1, for multinomial and binary fits. The
     likelihood gain is reported as penalized; the separation check is on observed categories at
     z = 0.
  3. *Absent classes.* A constant fit with no negatives (or no positives, or no unknowns without a
     constant unknown probability) is "unusable" and never divides by zero; the frozen 0.25 of total
     variance, used when T2 cannot estimate the between-family variance (§5.1), is passed
     explicitly and flagged.
  4. *Descriptive stop.* `calibration.main_run_modes` keeps it: a failed calibration without a
     passed conditional generator leaves P1 descriptive, and P1b is claimable only behind a
     claimable P1a.
- **Correction after Dots' review of draft 4** (396161f): the conditional generator may replace
  only a failed permutation test, that is, a calibration that failed on false claims alone. A
  failure of interval coverage or evaluability, alone or with false claims, leaves P1
  descriptive whether or not the generator passed (`calibration.rescuable_by_generator`). Draft 4's
  test expected a coverage failure to be rescued; it now expects the descriptive stop, and new tests
  cover coverage-only, evaluability-only, combined and permutation-only failures, the T2 floor,
  and the match between these rules and the reasons `p1a_calibration` writes. P1b still needs its
  own calibration and, at run time, an actual P1a claim. The generator itself is still pending, so
  no current run is affected.
- *Status:* written in A2 (`analysis/`); all the tests above are named tests and pass (§4.1).

### 3.10 P2, V0 to V3

- **P2 (§5.1).** Reuses the R4 and R5 detectors already in `experiments/s4/` by import, without
  changing them; adds the spherical Jeans control and the union's distinct-candidate cost. Claimed
  only if T2's isolated comparison reproduced its inputs.
- **V0 and V2.** Built from the aperture and flux records (§6.6).
- **V1.** A replay harness with both modes (forecast and conditional replay) and an interface for the
  count design's collapse rule. The rule is not frozen yet, so V1 stays deferred until it is; the
  reducer records its inputs regardless (§6.6). The harness's own tests use a toy rule.
- **V3.** P1a and P1b, from §3.9.

### 3.11 Forecast and choice (§4)

- Each term of §4's forecast, scaled on its own and summed: hydro and gravity per level with s and
  its ×0.5 to ×2 range, synchronization, the patch's cost, I/O, chunk restarts, verification,
  reference pass, mock study, reducer per component with the mass-to-element rule and the stress
  case, memory at V = 8 and 16.
- The four start and cadence combinations: T2's records subsampled to each combination's grid plus
  the kept dumps, and everything sampling-dependent rebuilt from them with §3.8's rebuild code.
- The choice rule, in order, with every exit that returns to Peter.
- *Local check:* on synthetic timing records, each term against a hand calculation; the choice rule
  on constructed cases that exercise every branch.

### 3.12 T0 inventory

A read-only script that prints `nproc`, `lscpu`, `free -g`, `df -h`, `uptime`, the OS release,
compilers, MPI, HDF5, FFTW3, GSL and `libtool` with versions, and writes nothing outside its own
record. *Local check:* it runs nothing that changes the host, verified by a test that lists the
commands it would call.

### 3.13 Run sheets

One per step (T0, T1, T2, T2b, T3, main), each with: inputs and their hashes, the exact commands,
the wall budget (T0 minutes, T1 6 h, T2 36 h, T2b 8 h, T3 2 h, main 7 days), cores (N_mpi and N_red
fixed from T2 for the main run), outputs and their location under
`/srv/kinet-data/renaissance/stg04-3d/<run>/`, what comes back on which `local/` branch, the checks
that pass or stop the step, and the approval it waits for.

## 4. Order of work

| Phase | Work | Needs | Ends with |
|---|---|---|---|
| A1 | Common pieces, output grid, T0 script and run sheet | Peter's go-ahead | Tests pass |
| A2 | P1 analysis and mock study, with Dots' cases (49563f1, a0f8f7a); family-effect fit | A1 | Tests pass, timed on synthetic data |
| A3 | Driver, verification logic, watcher, corruption injector on fake Enzo | A1 | Every T2 driver and failure case passes on fakes |
| A4 | Reducer and reference pass algorithms on synthetic fixtures | A1 | Fixture tests pass; dependency-independence and planted-error tests pass |
| A5 | Rebuild and comparison; P2 wiring to S4; V1 harness with a toy rule | A2, A4 | Planted disagreements detected |
| A6 | Forecast and choice rule; parameter-file generator; input scripts | A1, A5 | Golden files and hand cases agree |
| A7 | Traceability table (started in A1 and A2) | A1 to A6 | Dots reviews it |
| B | Download the pinned Enzo, Grackle and IC generator sources (hash-checked, read only); answer T1's source questions as far as reading can; write the patch diff; fill the template placeholders | Peter's yes to download | Patch diff and source notes; Dots reviews the diff |
| C | M22 scope change (§8) and T0 request | Peter | T0 approved |
| D | T0 on yixin; install list from its record | T0 approval | Peter approves installs and the patch |
| E | T1: builds, source checks, digest test, floor-patch tests 1 to 9 (φ_c frozen at test 4), tracer known-flow tests, IC checks, streaming decay, round-trip and reducer tests; the yt and h5py adapters tested on real dumps | Install approval | T1 record on `local/stg04-3d-t1` |
| F | T2, T2b, T3; full-cadence check; replay gate (if the rule is frozen); mock study; forecast; choice | Peter's approval per step | Amendment drafted |
| G | Blind amendment (Dots accepts, Peter approves); main-run approval | F | Main run |

Phases A1 to A7 can run in this container without installs, with NumPy only (§5 item 1). Phase B
is the first step that touches anything outside the repository.

### 4.1 Progress

A1 and A2 are written in `experiments/stg04_3d/` and tested with NumPy only: 136 tests pass with
`python3 -m unittest discover -s experiments/stg04_3d -t .`, in about 30 seconds (99 in draft 2,
23 more in draft 3, 8 more in draft 4 and 6 more in draft 5, for the corrections of §3.9).
`experiments/stg04_3d/TRACEABILITY.md` maps each rule they carry to its function and test, and
lists the rules left to later phases. The mock study's sizes are the plan's values as defaults;
the tests run them shrunk. The 12-value coefficient grid is a placeholder until the amendment.

**After Dots' acceptance (2026-12-19).** Peter authorised phases A3 to A7 at 00:35 UTC. They are
written in the same folder, still with NumPy only: 262 tests ran and 261 passed (the other, S4's
detectors for P2, needs SciPy and is skipped here; an earlier note said 262 passed, which Dots
rightly questioned). This progress note changes nothing above.
- **A3** (`driver/`): the chunk driver with its four conditions, the pause-and-retry rule, one
  failure retry, the stop rules and the final drain; disk and deletion gates with Peter's waiver;
  verification in four steps on a stand-in dump format with write-time digests; the corruption
  injector; a durable record store that recovers from interrupted commits; the watcher. Every T2
  driver and failure case of plan §4 and every injection of §3.5 is a test on fakes.
- **A4** (`reducer/`, `reference/`, `readers/`, `fixtures/`): the reducer and the reference pass,
  each with its own constants and code (different algorithms for FoF, R_200, the tree and the
  connected regions), checked against hand-derived fixtures, against each other on a synthetic
  snapshot, and with planted one-sided errors in each. A test walks both transitive dependency
  trees and finds only the HDF5 reader shared (§3.7).
- **A5** (`rebuild/`, `analysis/p2.py`, `analysis/replay.py`): one rebuild code run on either
  record set, compared both ways at every dump, with planted disagreements detected; P2's Jeans
  control and union cost, with S4 imported unchanged; V1's harness with a toy rule.
- **A6** (`forecast/`, `params/`, `inputs/`, `t1/`): the forecast term by term against hand
  calculations and the choice rule on every branch; parameter files with golden files and named
  placeholders; streaming, transfer-table and IC-mode checks; T1's judging scripts.
- **A7**: `TRACEABILITY.md` now covers A1 to A6 and lists the stand-ins and what waits for phase B,
  real runs or T2: the real HDF5 reader and adapters, the patch diff and the filled placeholders,
  yt's clump finder, restart-load verification against Enzo, S4 in P2, the conditional generator,
  real input wiring, T2-fitted laws and tolerances, the coefficient grid, V1's rule and the run
  sheets for T1 to the main run.

**After Dots' review of A3 to A7 (0054989, revise; 2026-12-19).** Every source-independent
finding is corrected, each with regression tests, and nothing Enzo-specific or real-data
dependent was started. `TRACEABILITY.md` maps each correction to its function and test and marks
each test isolated or integrated. In a clean worktree: "Ran 349 tests ... OK (skipped=1)", so 348
pass and S4's test is skipped. P1's prefix universe and the sealed top-K record are now tested on
synthetic records too. The definitions chosen where the plan is silent are listed in
`TRACEABILITY.md` for review. This note changes nothing above.

**After Dots' second review of A3 to A7 (b31a858, revise; 2026-12-19).** The four remaining
problems and the smaller findings are corrected, each with regression tests, again without
anything Enzo-specific or real-data dependent: records are checked for completeness against
expectations read from the native dumps, with each missing field's reason checked against the
record; a recorded stop holds on restart and every processed record is audited; links need a
strict majority, ancestry covers every progenitor and the hazard keeps below-floor hosts out of
the risk set; the work term is the interior integral, and every surface and aperture carries the
full schema in both paths. The 14 definitions are revised as Dots decided, in `TRACEABILITY.md`.
In a clean worktree: "Ran 400 tests ... OK (skipped=1)", so 399 pass and S4's test is skipped.
This note changes nothing above.

**After Dots' third review of A3 to A7 (acf95f1, revise; 2026-12-19).** Dots accepted all 14
definitions in principle. The seven implementation findings are corrected on synthetic inputs,
each with regression tests: the cooled-core masks are reconciled with the native cell totals and
tracer flags, core links follow §6.6 item 7, the ledger enumerates merger orders under uncertain
success times, follow-up short of the horizon is incomplete rather than negative, eligibility
counts jointly valid samples, a restart in the middle of a repair still repairs, T1 acceptance
needs test 9's pass flag, B is forecast without A, and the radial bins include their outer
edges. In a clean worktree: "Ran 419 tests ... OK (skipped=1)", so 418 pass and S4's test is
skipped. This note changes nothing above.

**After Dots' fourth review of A3 to A7 (22ffe5d, revise; 2026-12-19).** Three earlier findings
are resolved and both stated limits accepted for this phase. The five remaining findings are
corrected on synthetic inputs, each with regression tests: an uncertain parent's success time is
shared by all its descendants, core members must be native tracers with records, a core track
broken by a missed dump is censored rather than lost, the lost fraction excludes units already
positive, and the DM-centred aperture is rebuilt from the retained DM centres. In a clean
worktree: "Ran 425 tests ... OK (skipped=1)", so 424 pass and S4's test is skipped. This note
changes nothing above.

**After Dots' fifth review of A3 to A7 (d9cf915, revise; 2026-12-19).** Three more findings are
resolved. The two remaining ones are corrected on synthetic inputs, each with a regression test:
a later core merger no longer erases a measured onset, and a shared parent's uncertain success
time now applies to every descendant it feeds. In a clean worktree: "Ran 427 tests ... OK
(skipped=1)", so 426 pass and S4's test is skipped. This note changes nothing above.

**After Dots' sixth review of A3 to A7 (09ce5f0, accepted; 2026-12-19).** Dots confirmed both
remaining findings resolved and found no blocker for the synthetic A3 to A7 work. Two limits stand:
the hazard evidence comes from small constructed histories, because the 30-dump fixture has an
empty risk roster, and Definition 1 (the downward crossing of the binding proxy) stays provisional
until Peter approves the §5.1 wording before scoring. Dots traced the code by hand and did not
rerun the suite; the last clean-worktree run (2f9f5f9) was "Ran 427 tests ... OK (skipped=1)".
The review authorizes no install, download or run. Phase A is complete; phase B waits for Peter's
yes (§6 item 2). This note changes nothing above.

**Phase B, source reading (Peter's yes, 2026-12-19).** The pinned sources were downloaded for
reading only, hash-recorded, and not built: Enzo `main` at `7409c9a`, Grackle 3.4.0 and MUSIC v2
at `e66441e`. `docs/drafts/stg04-3d-source-notes.md` answers T1's source questions as far as
reading goes, gives the choices (Enzo `main`, MUSIC v2 with `inits` as fallback) and lists what
they add to the install request. The patch diff is in `experiments/stg04_3d/enzo-patch/`, not yet
reviewed. `params/generator.enzo_file` writes the parameter files with the source's names; the
templates and their golden files are unchanged. Nothing went to yixin. This note changes nothing
above.

**After Dots' review of phase B (b3ca2cb, revise; 2026-12-19).** The patch now corrects the floor
scalar's own fluxes at coarse–fine faces, checks tracers before transport and at output too, and
keeps exact zeros. The generated parameters are corrected, the initial gas state has Enzo's
input conventions and keeps the files incomplete until sourced, and chunk budgets have one time
origin. Peter chose to keep the Jeans factor at 4; the plan note on μ is proposed in the source
notes §8 and is not in the plan. Nothing was built, installed or run. This note changes nothing
above.

**After Dots' second review of phase B (5521021, revise; 2026-12-19).** Writing a dump no longer
changes a tracer flag, and file-directed output is off; the generator accepts only sourced T,
x_e and x_H₂ and converts them itself; judges for the shared-face and output-independence T1
cases are added. Dots found the μ note's draft satisfactory; it is still not in the plan. Nothing
was built, installed or run. This note changes nothing above.

**After Dots' third review of phase B (2acd7d6, revise; 2026-12-19).** Tracers are now judged at
their moved positions within the step and on their leaf grids before each scheduled dump;
wall-time restart dumps and file-directed output are refused with the patch on, and segment 1
stops every 24 wall hours through StopCPUTime. The crossing and shared-face judges now need
independent evidence. Nothing was built, installed or run. This note changes nothing above.

**After Dots' fourth review of phase B (0e0ce31, revise; 2026-12-19).** Moved tracers are now
decided only on the synchronized leaf grid that holds them, across ranks, before any regridding;
the dumps a StopCPUTime stop writes are modelled, reserved and resumed from, and segment 1's
stop leaves a margin filled from measured cycle times. Both have synthetic tests. Nothing was
built, installed or run. This note changes nothing above.

**After Dots' fifth review of phase B (98dd68a, revise; 2026-12-19).** The leaf lookup now
wraps tracer positions across the periodic boundary as Enzo's particle transfer does, and a
tracer with no root grid is an error. Segment 1's stop is budgeted phase by phase to a verified
checkpoint within 24 hours, labelled a hard bound or a measured allowance, and the space check
counts the dumps retained at a stop. Nothing was built, installed or run. This note changes
nothing above.

**After Dots' sixth review of phase B (734ac40, revise; 2026-12-19).** The periodic fix and the
phased budget are accepted in scope. The stops' extra dumps are now reserved at the frozen
T2-scaled dump size and added to the launch and write gates with the retained reserves and the
20 GB floor. Nothing was built, installed or run. This note changes nothing above.

**After Dots' seventh review of phase B (de3ad3e, revise; 2026-12-19).** The driver now needs
an explicit segment-1 stop plan and checks space before every segment-1 write and retry, so a
drop in free space after launch pauses the run before any file is opened. Nothing was built,
installed or run. This note changes nothing above.

**Dots accepted phase B (eighth review, 5ff9349; 2026-12-19)** at e30dfe0: the floor patch diff
against Enzo 7409c9a, the source notes, the parameter templates and the driver gates, statically.
§6 item 3 is done for the patch and the traceability table. What the acceptance leaves for later:
the multi-chunk segment-1 adapter calls `segment1_gate` before every live invocation and retry and
accounts for retained files; the run sheets for T1, T2, T2b, T3 and the main run (§1 item 4); the
compiled tracer tests and measured phase timing in T0 and T1. It is not permission to build,
install or run, not a plan change, and not approval of the μ note (source notes §8), which waits
for Peter. Accepted plan draft 11 unchanged.

**Run sheets and the segment-1 runner (Peter's "Write them", 2026-12-19 17:07 UTC).** Run sheets
for T1, T2, T2b, T3 and the main run are in `experiments/stg04_3d/runsheets/`, beside T0's, each
with the fields of §3.13 and a list of what is still to write before it goes to Peter (chiefly
the T1 runner, the command-line run script and the Enzo chunk adapter); `test_runsheets` checks
the fields, the plan's budgets and that every named function exists or is listed as still to
write. `driver/segment1.Segment1Runner` runs segment 1 as StopCPUTime chunks, calling the
driver's `segment1_gate` before every invocation and retry. Repository work only; nothing was
built, installed or run. This note changes nothing above.

**After Dots' review of the run sheets (c1bbee2, revise; 2026-12-19).** The segment-1 runner now
takes the verified dump at z = 30 as the transition dump whatever Enzo calls it, keeps dumps that
fail their check twice and a crashed chunk's partial files as evidence, and charges every attempt
once to the run's elapsed-time ledger, shortening each chunk's interval to the time left. T3's
two hours and T2b's eight hours are limits for the stop budget rather than StopCPUTime itself,
T2b's stop dumps are reserved, and the sheets name T1's selected binary. Repository work only.
This note changes nothing above.

**After Dots' second review of the run sheets (4ef16cd, revise; 2026-12-19).** The segment-1
runner records a chunk's outputs, and a crashed chunk's partial files, before any hook that can
stop the run, treats a verifier that raises as a failed check, recovers cut-short bookkeeping as
evidence, and charges each whole attempt once, gate and cleanup included. T3 uses a one-chunk
mode that never starts a second chunk. Repository work only. This note changes nothing above.

**After Dots' third review of the run sheets (4973737, revise; 2026-12-19).** When the runner
cannot list an earlier attempt's files, it now pauses before launching anything and keeps the
marker until a listing succeeds. Repository work only. This note changes nothing above.

**Dots accepted the run sheets and the segment-1 runner (fourth review, 317aaa6; 2026-12-19)** at
75645d4, in their declared preparation scope. Still outstanding before each sheet goes to Peter:
the real entry points (`t1/run.py`, `driver/run.py`), the Enzo chunk adapter with its endpoint
handoff, fresh attempt directories and journal reload, its restart tests, and the compiled checks
in T1. No build, install, run or plan change is authorized by this acceptance.

**T1 prerequisites (Peter, 2026-12-19 18:54 UTC, "Write them"; repository work only).** Written and
tested here on stand-ins, nothing built, installed or run:
- `enzo-patch/stg04-t1-diagnostics.diff`, the T1-only diagnostic build on top of the floor patch
  (source notes §15): the clipping counters at the three zero bounds, a second passive scalar for
  the origin and pulse colours, start boxes for φ and that colour, and a floor pulse window;
- `t1/problems.py`, the problem types and every key from the pinned source; `t1/collect.py`, the
  yt adapter; `t1/evaluate.py`, the judging glue; `t1/run.py` and `t1/stages.py`, the runner, with
  the sources fetched by commit and checked against their archive hashes before any build, three
  Enzo builds, MUSIC and Grackle, stage A and stage B;
- `inputs/ic_pipeline.py`: CAMB's table, sigma_8, T_gas and x_e at z = 200, MUSIC's
  configuration, the streaming boost in Enzo's velocity unit, and MUSIC's stored noise;
- `driver/enzo_chunk.py`, the segment-1 Enzo adapter (fresh attempts, linked restarts, the
  endpoint by its own redshift, the journal and its reload); `driver/enzo_verify.py`, the
  real-dump verifier; `driver/run.py`, which runs T3 and refuses T2, T2b and the main run until
  the snapshot reader and the segment-2 adapter exist.
Still open before the T1 request: the φ_c freeze rule, IC check
(b), Grackle's cooling test data, and T1 steps 6 and 7 (run sheet t1.md). This note changes
nothing above.

## 5. Choices to settle before or during phase A (none changes the plan)

1. **Local test dependencies.** **Settled (Peter, 2026-12-19 18:01 UTC): NumPy only here; yt and h5py tested on yixin in T1.** NumPy is present here; SciPy, h5py and yt are not. Recommendation:
   write every algorithm against NumPy arrays so phase A's tests need nothing installed, and test the
   yt and h5py adapters only on yixin in T1, inside the venv Peter approves. The alternative, a
   pinned local venv for development, is an install and needs his yes.
2. **SciPy in yixin's venv.** **Settled (Peter, 2026-12-19 18:01 UTC): a pinned SciPy goes in the install request after T0, approved with that list.** §5.2's venv lists yt, h5py and yt_astro_analysis. A KD-tree FoF and the
   fits in the mock study are simpler and faster with SciPy. Recommendation: name a pinned SciPy in
   the install request that follows T0, for Peter's approval with the rest; without it, the code
   uses its own NumPy implementations, which are slower and priced by T2.
3. **How the mock study's outcome model is fitted.** **Settled (Peter, 2026-12-19 18:01 UTC): order-15 adaptive Gauss–Hermite for every fit, frozen in the blind amendment.** §5.1 names a multinomial logit with a family
   random effect fitted on T2, but not the fitting method. Draft 2 proposed Laplace with a switch to
   quadrature above s = 1.5; Dots found that the switch did not exist in the code and that a
   likelihood difference at fixed coefficients does not bound the bias in fitted values (28354b6
   item 2). Draft 3 uses **adaptive Gauss–Hermite quadrature of order 15 for every fit**, with no
   switch; Laplace remains only as a diagnostic. In `analysis/refit.py`:
   - *Identifiability.* Negative is the reference outcome, so a shift common to all three outcomes
     cancels. The family effect is z ~ N(0, 1) per family with a free scale on each contrast,
     a_pos and a_unk (draft 4; a single variance with a loading could hide a material effect on the
     unknown contrast). The sign of z is fixed by reporting a_pos ≥ 0.
   - *Inner mode.* Newton's method per family, at most 100 steps of at most 5 each; a mode that does
     not converge makes that evaluation fail.
   - *Failure against boundary.* A random-effects fit that does not converge is retried with the
     stronger ridge and flagged; it is never replaced silently by the fixed-effects fit. A converged
     fit is the variance boundary only if both scales are below 0.01, or its penalized
     log-likelihood gain over a converged fixed-effects fit is not positive: the fixed-effects fit
     is then used, flagged, with both scales 0.
   - *Sparse categories.* With fewer than 5 unknowns, the unknown probability is a constant and the
     positive-against-negative contrast is a binary fit with the same family effect.
   - *Separation and convergence.* A ridge of 0.01 on the slopes, raised to 1 on separation or
     failure; separation is flagged when a fixed coefficient exceeds 15 in magnitude or a fitted
     probability of an observed category at z = 0 falls below 10⁻⁸; BFGS stops at a gradient below 10⁻⁴ or after 400 iterations; if both ridges fail,
     the constant model is used and flagged.
   - *Check.* Order 15 agrees with plain 150-point Gauss–Hermite to 10⁻³ in log-likelihood for a
     positive scale up to 2.5 on these fixtures. Both fitted scales, b_pos, b_unk and the predicted
     probabilities at z = −1, 0 and 1 agree between orders 15 and 30 for multinomial and binary
     fits, with scales 0.8 and 2.0 and family sizes of 1 + Poisson(1.5) and 1 + Poisson(6). A fit
     takes about half a second for 300 families.
   Recommendation: freeze this method and order in the blind amendment. SciPy is not needed.
4. **Source of the initial x_H₂ history.** §1 asks for "a published primordial chemistry history".
   One source is chosen and cited before T1. *Open (2026-12-19):* Galli & Palla (1998, A&A 335,
   403) give the H₂ history only as figures, for Ω₀ = 1 and Ω_b h² ≈ 0.0165, so a source at the
   plan's cosmology is still to be found. *Searched (2026-12-19, 19:10 UTC):* none of these gives
   x_H₂ at z = 200 as a number: Galli & Palla 2013 (ARA&A 51, 163; WMAP7) and Coppola et al. 2011
   (ApJS 193, 7; WMAP5) give the history as figures and only the z ≈ 10 freeze-out in text
   (6 × 10⁻⁷ and 5.76 × 10⁻⁷); Galli & Palla 1998 gives z = 1; a 2025 A&A paper at Planck 2018
   gives figures only. The choice goes to Peter: a value read from a published figure, or the
   history recomputed with a published network on CAMB's x_e and T, checked against those
   freeze-out values, which would change §1's wording.
   **Read from the figure (Peter, 2026-12-19 19:36 UTC: "proceed by reading the graph, but
   meanwhile, also plan a re-computation").** Galli & Palla 2013, Figure 2 (arXiv:1211.3319v1
   p. 15), H₂ at 1 + z = 201: log₁₀(n_H₂/n_b) = −9.36 and −9.51 in two readings, ±0.2 dex;
   per H nucleus (×1.081 for Y = 0.245, their eq. 18 counting nuclei) **x_H₂ = 4 × 10⁻¹⁰,
   range 2.5–6.3 × 10⁻¹⁰**, at WMAP7, not corrected to the plan's cosmology. The same axis
   reading gives 6.2 × 10⁻⁷ at 1 + z = 10 against the text's 6.3 × 10⁻⁷. Recorded in
   `inputs/x_h2_source.py` and passed as `--x-h2`. This is a value from a published history, so
   §1's wording stands. The recomputation is planned separately
   (`stg04-3d-xh2-recompute-plan.md`) and changes nothing until Peter approves it. Its code is
   written (Peter, 19:59 UTC, "Write the code"; `inputs/h2_history.py`), not run with CAMB; on a
   stand-in history it shows that Galli & Palla 1998's network with their equilibrium-level
   (LTE) H₂⁺ photodissociation rate overshoots the figure at z = 200 by about 500 times, and that
   dropping the CMB photo-rates, as Grackle does, gives about ten times more H₂ by z = 30 (plan
   §2a). Which H₂⁺ treatment the figure itself uses is not established; it is not called an LTE
   result (Dots ebd2125, item 7). The recomputed values are exploratory until both validations
   pass.
5. **IC generator and Enzo commit.** **Settled (Peter, 2026-12-19 18:01 UTC): MUSIC v2 e66441e and Enzo 7409c9a, from phase B.** §5.2 leaves the generator ((a) archived MUSIC 1, (b) MUSIC2 at one
   commit, (c) Enzo's `inits`) and the Enzo commit to the install request. Both are chosen in phase B
   from reading the sources, with the reasons.
6. **Write-time digest mechanism.** A buffer digest patch or Fletcher32 (§2). Both are prepared in
   phase B; T1 decides, with Fletcher32 the default (Peter, 2026-12-19).
7. **Commit messages.** `AGENTS.md` says commit messages carry no AI co-author or attribution lines.
   Earlier commits on this branch carried one; from this document on, none do.
8. **Ledger and population histories** (Dots, a0f8f7a). Any calibration of the ledger is done on
   development T2 only; CL2's main run stays held out; expanded population histories stay outside
   the frozen comparison.

## 6. Approvals, in the order they are needed

1. Peter: start phase A (code and tests in the repository, no runs on yixin, no installs).
2. Peter: download the pinned upstream sources for reading (phase B). No build, no install.
3. Dots: review the traceability table and the patch diff.
4. Peter: M22 scope change (§8) and T0 (approved on its own).
5. Peter: the install list from T0, with the patch.
6. Peter: T1, T2 with T2b, T3, each from its run sheet.
7. Dots accepts and Peter approves the blind amendment; Peter approves the main run after the
   forecast.

Nothing in this document is sent to Dots until Peter says so.

## 7. Verified before any run

Before the T0 request goes to Peter:
- every phase A test passes, run with `python -m unittest discover -s experiments/stg04_3d`;
- Dots' cases (§3.9), including the 49563f1 regression case, are present as named tests and pass;
- the reducer and the reference pass share no project code except the HDF5 reader, checked on
  their transitive dependency trees, and planted one-sided errors in each are caught;
- the failure injections of §3.5 pass on the fakes;
- the fake-Enzo driver tests cover every T2 driver and failure case of §4;
- the traceability table has no plan rule without a function and a test, and Dots has reviewed it;
- the T0 script calls only read-only commands.

Before T1: the patch diff reviewed by Dots and approved by Peter; pinned commits and source hashes
recorded; the install list approved; the T1 run sheet names each test and its pass rule from §4.

Before T2: T1's acceptance results recorded, including the patch decision, φ_c, the digest
mechanism (or Peter's decision on the read-back mode), the IC checks and the adapters on real
dumps; the T2 run sheet carries the driver and failure tests and the full-cadence check.

Before the main run: everything §4 and §6.6 require, under the choice rule and the amendment. This
document adds no condition of its own there.
