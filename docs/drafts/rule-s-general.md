# Rule-S as a general physical prescription: P(t★, M★, N★ | gas history)

**Status: draft 3, 2026-12-18. A note for Peter's reading: not a plan, not a milestone and not a result.** It answers Peter's agenda of 2026-12-18 00:13 UTC ("Renaissance — From primordial gas to cosmological observables"), section 3 and the first of its immediate efforts, and Dots' review of draft 1 (76c7e64, verdict revise). Its calibration section (§7.1, §7.2) follows the validation targets note, draft 2 (2054135). Draft 3 adds Peter's reading of Hazlett et al. 2026 (2026-12-18, 22:25 UTC): model H as the baseline and a three-way comparison (§5.5, §5.6). Draft 2 (7dc32de) was not sent to Dots. The rule-S note, draft 5 (`docs/drafts/rule-s-note.md` at 54ae62c on this branch, accepted by Dots in b1fbc31), **stays the accepted record of the first implementation**; this document generalizes it and changes none of it. Nothing was computed, installed or run for this document. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Under the [AGENTS.md](../../AGENTS.md) rule that cores, protostars and sustained hydrogen-burning stars stay distinct claims, every rule-S output is conditional on rule-S.

**What it sits on.**
- The count design note, draft 7 (`docs/drafts/threshold-free-count-model-design.md` at e0f3414 on `claude/threshold-free-count-design`, accepted in ed57b80). Its Shared definitions section is cited by label and not changed: events and clocks (S-E), occupation versus event history (S-O), mergers (S-M), sites and individual births (S-B), rates and denominators (S-R), radiation (S-U) and the aperture's frames (S-F).
- The STG-04 3D plan, draft 11 (`docs/drafts/stg04-3d-minimal-run-plan.md` at 077e7f3 on `claude/stg04-3d-minimal`; its statistical protocol accepted in Dots' review 49563f1).
- The population model design note, draft 1 (44f8d6c on `claude/population-model-design`, under revision), for the gas-history record H_gas (its §2.1).
- The cosmological validation targets, draft 2 (`docs/drafts/cosmological-validation-targets.md` at 2054135 on `claude/validation-targets`, answering Dots' review 7318514). **It is the reference for which data calibrate and which test.** Target and calibration IDs here (K1 to K11, CL, ST, HP, CV, RE, LU, and the groups H, SW, AEOS, IH, F and UV-HST) are its draft 2 IDs, and no Rule-S quantity is fitted to a target it holds back.

"Draft 5 §…" refers to the accepted rule-S note.

**Labels.** *Result*: computed in this repository, report named. *Imported*: a published input taken as given. *Fitted*: calibrated by rule-S. *Assumption*: a choice no calculation here supports. *Proposal*: put forward for a later decision. *Inference*: my reasoning. *Hypothesis*: a claim to be tested, stated with what would falsify it.

## Changes from draft 1, by Dots' finding (76c7e64)

1. **Future information (confirmed).** §1.2 now defines the law as a forward process: seed and each birth, accretion, and light that updates with each star's age, all read from the history up to that time, with survival and final mass accounted for afterwards and the seed mass counted once. §1.4 adds a no-anticipation test. §2.2 replaces "the trend over the following free-fall time" with a trailing trend, a forecast from the past or an update as supply arrives. §3.3 labels draft 5's partition of a terminal mass as a retrospective construction, kept for the first implementation with its limits stated.
2. **Width (confirmed).** §5 averages over all hosts, including those with no sites, takes the host indicator once for each S-O definition with its eligibility and unknown bounds, and holds M_h, z, J and v_bc fixed in both variance terms. It no longer compares the variance split with a dex width: for a binary state the two terms sum to f(1 − f), which is 0.25 at f = 0.5 however steep the curve. The width is log₁₀(M₇₅/M₂₅) from the predicted curve; broadening is studied with controlled curves; widths are not added. An environment-dependent threshold with scatter is a baseline, with the held-out gain over it fixed in advance.
3. **Event definitions (confirmed).** §3.1 specifies conversion by a horizon, the probability of no conversion, censoring and a conditional delay distribution that allows a point mass. It states that draft 5 also assigns survivor birth times, that p_star = 1 is an assumption and that release to seed is not built. §3.5 keeps E3, E4, births and stellar mass growth separate, with persistent IDs and the S-B rules through mergers.
4. **Common input (confirmed).** §2.3 requires both routes to pass candidates, including failed releases, so that occupation has its denominator. §2.4 lists for each field whether it is observed, evolved or unavailable at each time, names the missing confinement, shape and post-seed delivery and their closures, proposes a centre where S-F1 has no dark matter peak, and lists what goes back to the shared ledger. Route labels stay out of the physics; summaries are tested against richer histories on independent families, and a summary selected on a test spends that test.
5. **Calibration (confirmed).** §7.2 now follows the targets note: it names what is input, what calibrates and what is only partly independent, scopes the ban on cosmological fitting to the first implementation, leaves K7 and K8 to be resolved with the targets note, forbids selecting laws on the main 3D run's held-out endpoints or on the halo-population curves, cites plan draft 11, and states that P1 tests incremental prediction on its own horizon. §7.1 and §7.2 use the targets note draft 2's IDs, roles and groups (2054135), and list the components this draft adds that need a row there before anything is fitted.
6. **Cross-regime test (suspected).** §3.1 keeps the release structure as a hypothesis, says that net cooling time below free-fall time is not equivalent to S-E1, keeps S-E1 as the H₂ baseline, and requires heating, coolant transitions, mixed cases and temperature cuts to be defined before any test. §4.3 predeclares where the structure must transfer and compares variants on held-out histories with common inputs and tolerances. The trends in §3.2 and §3.3 are labelled predictions to test.

## Changes from draft 2 (7dc32de, not sent to Dots)

Peter's reading of Hazlett et al. 2026 (2026-12-18, 22:25 UTC), checked against the journal page, is folded in:
1. §5.5 names Hazlett et al. 2026's calibrated threshold (model H) as the scattered, environment-dependent baseline Rule-S must beat, imported as published.
2. §5.6 sets up Peter's three-way comparison on the same halo histories, J_LW and v_bc: model H, Rule-S without explicit 3D inflow (S0) and Rule-S with it (S1). It is scored first on when and where Pop III formation begins, on held-out data, then carried forward with the same stellar and radiation assumptions to the UV background.
3. §5.6 states that AEOS cannot test model H, proposes Renaissance's Pop III hosts or a common AEOS split, keeps v_bc = 0 first and streaming as a separate test, and leaves the split to the validation targets note.
4. §7.2, §8 and §9 list what the targets thread and Peter need to settle.

## Short answer

- **What Rule-S is, in general.** For one gas reservoir with history H up to time t, Rule-S gives the probability of when its stars are born, how massive they are and how many there are: P(t★, M★, N★ | H). It is a forward process: at each time it reads only the history so far, so births and light up to t cannot depend on what happens after t (§1).
- **What the history contains.** Five groups, after Peter's list: gas mass, density and geometry; 3D inflow and angular momentum; temperature and chemistry; gravitational environment; radiation and enrichment history. For each, the document says what is observed, evolved or unavailable at each time. Which summaries the law needs is a hypothesis to test (§2).
- **How it is built.** A conversion hazard for the seed, then forward growth with births of further stars as they happen, light that changes with each star's age, and survival and mass accounting at the end. Draft 5 is this law restricted to pristine, H₂-cooled gas, with a retrospective partition kept as an approximation (§3).
- **Where it applies.** The first implementation covers pristine gas cooled by H₂ inside the reduced model's domain. Whether the release test keeps one structure across cooling regimes is a hypothesis with a test fixed in advance (§3.1, §4).
- **What the halo threshold becomes.** Averaging over all hosts of a given mass, including those with no sites, gives an occupation curve for each S-O definition. Its 50% mass is the effective threshold and log₁₀(M₇₅/M₂₅) is its width, both with uncertainty and with missing or multiple crossings reported. Sources of broadening are studied by comparing controlled curves, not by adding variances. The baseline to beat is Hazlett et al. 2026's calibrated threshold, in a three-way comparison with Rule-S without and with explicit 3D inflow (§5).
- **Uncertainty and evidence.** Uncertainties are kept apart and propagated as ensembles. Calibration follows the targets note's split; partly dependent comparisons are named as such (§6, §7).

## 1. The prescription

### 1.1 The object

Take one **reservoir** r: a body of gas that Rule-S treats as a unit. In the first implementation a reservoir is a reduced-model site, a branch's first E3 event by release test (S-E3), with an ID that survives mergers (S-B2). Its **history** H_r(≤ t) is the record of its physical state and surroundings up to time t (§2).

Rule-S assigns to r a random set of births

  B_r = {(t_k, m_k(t)) : k = 1, …, N_r(t)},

with each star's mass m_k(t) growing from its seed mass at birth time t_k. Peter's P(t★, M★, N★ | H_gas) is the law of B_r given the history. Its summaries are:
- **conversion:** whether the reservoir has formed its first seed (E4, S-E4) by time t, with the probability of no conversion within a stated horizon (§3.1);
- **delays,** each named by its two ends (S-E5): release to seed, seed to each birth, each birth to end of growth, birth to UV onset;
- **stellar masses and total mass** at the end of growth, after survival;
- **multiplicity** at the end of growth, counted as survivors (draft 5 §4.1), with each star counted once by its own ID (S-B3);
- **each birth time,** entering the birth rate through the reservoir's own clock (S-B5, S-R4).

The joint law matters, not only the marginals: feedback depends on when stars of a given mass shine, so mass, timing and light come from the same draw.

### 1.2 A forward process

The law reads the history **up to each time**. Supply after the seed is part of H, and that supply is changed by the protostars' own light and by light from other sources. So Rule-S is a forward update of a state

  X(t) = (gas reservoir state; for each star k: ID, birth time t_k, mass m_k(t), age, accretion rate),

advanced in small steps, each step reading only H(≤ t) and X(t):

1. **Seed.** Before the first seed, a conversion hazard λ_c(t | H(≤ t)) gives the probability per unit time of the first seed (§3.1). The seed's mass m_seed enters the stellar ledger once, at its birth, and is removed from the gas at the same time.
2. **Accretion.** Each step, the supply through the aperture enters the reservoir; the reservoir passes mass to the stars by a stated closure (for example draft 5's disk ledger, dM_disk/dt = Ṁ_in − Σ_k ṁ_k − Ṁ_loss). Each star's ṁ_k depends on the present state and supply, never on a later one.
3. **New births.** Further stars are born as forward events, with a hazard that depends on the present reservoir state (for example the disk's mass and stability), each with its own ID, birth time and seed mass taken from the reservoir.
4. **Light.** Each star's output in the LW band and below it (S-U1), and later ionizing output, is updated from its present mass and age. That light acts within the step on the reservoir's own supply (the local shutdown, S-U4) and enters the shared field for other sites with the light-travel delay.
5. **Survival and end of growth.** Mergers of stars, ejection and the end of each star's accretion are recorded as they happen. The mass ledger closes at the end of growth: the seeds plus all accreted mass equal the surviving stars' mass plus the mass in stars that merged into others (counted once, in the survivor) plus gas lost, within a stated tolerance.

The law P(t★, M★, N★ | H) is what this process produces. With feedback in the loop, timing holds only for a fixed field, and every feedback scenario is solved forward again for each consistent emissivity history (S-R7).

### 1.3 Stochastic and deterministic parts

Some of the law's spread is physical randomness given H (for example whether a disk fragments in a given step), and some is ignorance about H (for example the profile a one-zone model does not carry). The two are kept apart, because only the first belongs in the prediction; the second is model uncertainty (§6). In the first implementation, conversion and growth are deterministic given the reduced-model state, p_star = 1 by assumption (draft 5 §2.5), and the only drawn quantities are the partition's N₀ and shares (draft 5 §4.1).

### 1.4 The no-anticipation test (*proposal*)

Take two histories H and H′ that are identical through time t and differ after it, and run Rule-S on both with the same random draws. **Required:** the seeds, births, masses and light through t agree exactly. The test is run at several t, including times during growth, and for each feedback scenario. A Rule-S that fails it is using future information. Draft 5's retrospective partition fails it by construction during growth (§3.3), which is why that partition is labelled an approximation.

## 2. The gas history H_gas

### 2.1 Five groups of variables

| Group (Peter's list) | Variables | First implementation carries | 3D run measures (plan draft 11) | Missing now |
|---|---|---|---|---|
| Gas mass, density and geometry | reservoir mass M, radius R, density n_H, profile, shape, confinement | M, R, n_H in M13's one-zone sphere; M13's surface pressure until release; profile imposed in M17 and M20 | aperture mass and density within r_a = 20 pc (S-F1) | profile, shape and confinement after release in the reduced model |
| 3D inflow and angular momentum | supply rate Ṁ_in(t), edge speed, spin J, anisotropy, delivery after the seed | supply rate and J in M13; edge speed from the aperture fit (S-F4) | boundary flux relative to the moving centre (S-F3), J and residual dispersion (S-F2) | direction and filamentary geometry of inflow; delivery to the star after the seed |
| Temperature and chemistry | T, x_e, x_H₂, later HD, metals, dust | M12's primordial network; HD only as a fixed-ratio sensitivity, excluded from evolved runs [result, M12] | temperature, density and x_H₂ for E1, the cooled label and E2 (S-E1, S-E2) | evolved HD; metals; dust |
| Gravitational environment | host potential and force, tides, streaming v_bc | M13's host force until release (draft 5 §2.2) | host potential, tides and v_bc per run | tides in the reduced model |
| Radiation and enrichment history | field in the LW band and below it (S-U1), later ionizing radiation; metallicity Z(t) | LW band and the continuum below it, uniform field, causal (draft 5 §4.3); Z = 0, enrichment as a censoring sensitivity | none (no radiation in the run) | ionizing radiation, photoheating, metal transport |

### 2.2 Which summaries the law needs: a hypothesis

A law that depends on the full history cannot be calibrated. *Hypothesis:* Rule-S can be written in terms of a small set of summaries s(H(≤ t)), each computable from the history up to the time it is used. Candidates, one or two per group:

- **mass and density:** reservoir mass and its ratio to the local Jeans or Bonnor–Ebert mass at the time of use;
- **inflow:** the present supply rate and its **trailing** trend over the previous free-fall time, with a flag when less than one free-fall time of history exists. Where a forward-looking quantity is wanted, it is a **forecast from the available past**, labelled as such, or it is replaced by updating the state as supply arrives (§1.2 step 2);
- **angular momentum:** a spin parameter, J relative to the value that would support the reservoir;
- **thermal and chemical:** temperature and x_H₂, and the cooling time over the free-fall time;
- **environment:** v_bc and the host's binding;
- **radiation and enrichment:** J_LW, the detachment rate and Z, at the time of use.

**Test.** Fit on development histories, then score held-out predictions against a version given richer histories, on **independent families** of histories (different boxes, seeds or tree sets) from those used to fit or choose. **A summary chosen by looking at a test spends that test:** the test then becomes development data and a fresh one is needed. **Falsified if** held-out predictions improve materially when a variable outside s(H) is added; then that variable joins s(H), and the count of fitted parameters says so.

### 2.3 Candidates, routes and what stays out of the physics

Peter's agenda names two ways to produce H, and Rule-S must be the same law in both:
- **A, halo-conditioned:** halo assembly histories, with gas evolved along each branch in the reduced model (the count design note's route);
- **B, gas-field:** reservoirs found directly in the evolving baryon density and velocity fields and followed as gas.

**Both routes pass candidates, not sites.** E3 selects sites only after the fact, by the release test. Occupation needs every host in its denominator, including hosts whose gas never passes the release test and those with failed releases. So each route passes Rule-S every candidate reservoir it tracks, with the release test's outcome (success, failure, unresolved) as part of Rule-S's output, not as an input filter. In route A a candidate is a branch's aperture from first detection (S-F1); in route B, *proposal*, it is a gas concentration found by a criterion fixed before any test, followed from first detection, with the release test applied to it exactly as in route A.

**Lineage for counting only.** Progenitor and descendant links, persistent IDs and the S-M rules (S-M1 to S-M6) are used to count and to assign events through mergers. The route label, and any field that names the route, is not an input to Rule-S's physics. The population note's route-blind check (its §2.1: identical records under swapped route labels must give identical outputs) is adopted here.

### 2.4 Field status at each time, and what returns to the ledger

For each item of the population note's record H_gas (its §2.1), the table says whether Rule-S treats it as **observed** (read from the route's data), **evolved** (computed by the reduced model from earlier state) or **unavailable** (flagged, with the closure used in its place).

| Item | Before release | Release to seed | After the seed |
|---|---|---|---|
| Start state at the aperture (S-F1, S-F4) | observed at first detection | — | — |
| Supply table through the aperture | observed | observed | observed at the aperture; delivery from the aperture to the stars is **unavailable**: closure is draft 5's disk ledger or an imported scaling (S2a to S2c) |
| Reservoir mass, temperature, chemistry | evolved (Rule A) | evolved, past Rule A's present domain end only once built (draft 5 §3.1) | evolved by the growth closure |
| Confinement (surface pressure, host force) | evolved (M13's terms) | **unavailable** after release: the release test switches them off by construction; the closure is the switched-off case | unavailable; closure as before |
| Shape and profile | **unavailable**: one-zone; closure is the imposed profile (M17, M20), with alternatives as structural variants (§6) | unavailable; same closure | unavailable |
| Gravitational environment | observed | observed | observed |
| Radiation at the site | from the shared field, causal (S-R7) | same | same, plus the reservoir's own stars (local, S-U4) |
| Composition | observed (pristine flag) | same | same; enrichment censors (draft 5 §0.2) |

**A centre when S-F1 has no dark matter peak** (*proposal*). S-F1 seeds the centre iteration at the host's dark matter density peak. In route B a reservoir may sit in little or no dark matter. There the iteration starts from the candidate's gas density maximum, with the same convergence rule (centre moves less than 1% of r_a, at most 20 iterations), and the record is flagged as gas-seeded. Before use, the two seeds are compared on 3D hosts where both exist.

**What Rule-S returns to the shared ledger,** per candidate: the release test's outcome and time, or a feasible set where unresolved (design note §3.3); the seed time, or no seed within the horizon, or censored; each star's ID, birth time, mass history, survival or merger and end-of-growth mass; light by band against time; gas returned to the reservoir or lost; and the flags for outside the domain, censored and missing physics.

## 3. The parts of the law, from the first implementation to the general form

### 3.1 Conversion: whether and when the first seed forms

- **Output.** For a candidate entering at its release time t_rel (S-E5), with a horizon τ fixed before any test:
  - the probability of no seed by t_rel + τ;
  - the conditional distribution of the delay from release to seed, given that a seed forms within τ. It may be a point mass where the law is deterministic, as in the first implementation;
  - censoring when the candidate leaves the model's domain, is enriched, merges as a competing outcome (S-M1), or the radiation field invalidates its state before τ.
- **First implementation.** The candidate is the first E3 success by release test, with LW at zero for regression (draft 5 §2.2). p_star = 1 [assumption]. **Release to seed is not built:** in the one chained example it is about 5.83 Myr, conditional on M13's release and M17's imposed sphere (draft 5 §2.6), and it is not applied to every branch (S-E5). Draft 5 also assigns survivor birth times (draft 5 §4.1), retrospectively (§3.3).
- **General form, a hypothesis.** The release test keeps its structure: switch off supply and external forces, then ask whether the gas stays cold, bound and contracting for ∫dt/t_ff ≥ 0.25. What may differ between regimes is the meaning of "cold". *Hypothesis:* one structure serves all regimes, with a coolant-specific cold condition. **This is not a replacement of S-E1.** A net cooling time shorter than the free-fall time is not equivalent to S-E1's cuts (n_H ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴). S-E1 stays the definition for the H₂ baseline, and any general condition must reproduce the H₂ baseline's outcomes on the same histories before it is used elsewhere. Before any test, the following are defined and frozen:
  - net cooling including heating (radiative, compressional, photoheating);
  - how a coolant transition is handled within one release (for example H₂ to HD);
  - mixed cases (partly enriched, partly irradiated gas);
  - the temperature cut for each coolant.
- **Main uncertainty.** Whether E3 gas forms a star at all (P(star | E3), deferred until paired histories exist, draft 5 §2.5), and the profile the one-zone model does not carry.

### 3.2 Growth: mass reaching stars, step by step

- **Output.** Each star's mass history to the end of its growth.
- **First implementation.** Three routes, none tested: lookup on the M20 grid (S2a), Hirano et al. 2015's mass against infall rate on the H₂ branch (S2b) or a new reduced closure (S2c); a disk ledger with a finite drain tolerance; an imported feedback stop (draft 5 §3.2). S2a and S2b give a final total mass from the supply rate, not a mass history; they enter the forward process only as a closure for the end-of-growth total (§3.3).
- **General form.** The step-by-step accretion of §1.2: the supply at the aperture, a delivery closure from aperture to stars, and a stop that comes from the stars' own present light acting on the present supply (local, S-U4), not from a fixed mass.
- **Prediction to test, not a result.** For gas that cools further (HD, metals, dust), supply at a given density falls roughly with the sound speed cubed [inference, from the standard scaling Ṁ ~ c_s³/G], which would lower typical masses.
- **Main uncertainty.** The delivery after release (draft 5 §3.1 item 3) and the stop law; a mismatch at the end tests both together.

### 3.3 Births of further stars, and draft 5's partition

- **General form.** New stars are born as forward events with a hazard set by the present reservoir state (§1.2 step 3), each taking its seed mass from the reservoir at its birth. Their masses grow by §3.2, and mergers among them are recorded as they happen. Multiplicity and masses at the end of growth come out of this; they are not drawn from a terminal total.
- **First implementation: a retrospective construction.** Draft 5 draws N₀ = 1 + Poisson(f_frag) and Dirichlet shares of the end-of-growth total, applies a floor at the seed mass with one mass-conserving pass and a fallback to the largest share, and assigns survivors' birth times (draft 5 §4.1). That partitions a terminal mass and assigns earlier births after the fact. **It cannot let those stars' light alter the supply that set the total,** and it fails the no-anticipation test during growth (§1.4). It stays the first implementation's rule because the forward closure for births does not exist yet, with two limits stated:
  - the growth stop acts on the system's total, not on individual stars;
  - the individual stars' light enters the shared field only from their assigned birth times, and no step uses it to change the same reservoir's supply before the end of growth.
- **Dots' conditions on testing the partition (b1fbc31 item 2):** condition the test on the ratio of total mass to seed mass and use several ratios, since at a ratio of 1.5 the floor forces one star; a failure could come from the share law as well as from f_frag.
- **Prediction to test, not a result.** Cooling by metals or dust at high density is expected to raise fragmentation and lower typical masses [inference]. No critical metallicity is assumed here; one is imported only with its source checked.
- **Main uncertainty.** Final multiplicity is not well measured even in simulations (draft 5 §4.1), and Hirano, Sakai & Umeda 2026 report halo-to-halo scatter that a single law per halo may not capture.

### 3.4 Emission, attached to each star

- **Output.** Lifetime and output by band against age (S-U1), the star's own shutdown (S-U4) and, once enrichment is followed, its metal yield.
- **First implementation.** Schaerer 2002 Tables 4 and 5 for lifetimes and time-averaged rates, a blackbody template at Table 3's zero-age effective temperature normalized to the LW photon rate, escape applied once to intrinsic rates, a constant emission box as a labelled approximation (draft 5 §4.2, S-U2).
- **General form.** Output updated with each star's present mass and age (§1.2 step 4), from tables indexed by mass, age and metallicity. Time-resolved output replaces time-averaged output where feedback timing matters.

### 3.5 Event definitions stay separate

E3 (release), E4 (seed), each birth and stellar mass growth are separate events with separate clocks (S-E5). Every candidate, site and star keeps its ID through mergers, under S-M1 to S-M6 and S-B1 to S-B6. First birth in an ancestry stays the only birth endpoint under the first-event rule (S-B1).

## 4. Where it applies: cloud scales, epochs and regimes

### 4.1 The first implementation's domain

Pristine gas cooled by H₂, inside the reduced model's domain: M12's chemistry and M13's one-zone dynamics up to n_H = 10⁴ cm⁻³, radiation in the LW band and below it, no metals (draft 5 §0.2). In cloud scale, the one chained example is M13's focused end state, 19,000 M☉ within 2.40 pc at 345 K [result, M13's end state as carried into [M17](../m17-envelope-to-seed.md)]. In epoch, the claimed count stops where the censoring fraction over roster A exceeds a value fixed before scoring (S-R5; draft 5 §4.4), a reporting convention, not a completeness claim. No redshift reach is claimed in advance.

### 4.2 Regimes, and which part of the law each changes

| Regime | What changes in H | Parts of the law that change | What the project has | Status |
|---|---|---|---|---|
| Pristine, H₂ cooling (first implementation) | — | — | M12–M21 chain; draft 5 | accepted design, unbuilt |
| Pristine, H₂ under a strong LW or detachment field, or high streaming | radiation and environment | conversion (later, larger releases); growth (higher supply) | irradiated release test as a separate experiment (design note §2.2) | designed, not run |
| Pristine, HD cooling (gas that was once ionized) | chemistry; colder floor | conversion's cold condition; growth; births | HD as a fixed-ratio sensitivity only [M12] | missing |
| Atomic cooling (virial temperatures above about 10⁴ K) | chemistry and mass | conversion's cold condition; growth: much higher supply | none; such branches are censored (design note §5 item 8) | missing; enters the missing-emissivity sensitivity (draft 5 §4.4) |
| Enriched gas | Z(t) and dust | conversion; births; emission (Z > 0 tables) | none; enrichment only as a censoring sensitivity | missing |
| Later populations, continuous star formation | reservoirs that keep forming stars over many free-fall times | the birth hazard of §1.2 step 3 becomes the main term; generations set by enrichment (S-B4) | none | outside the first implementation |
| Photoheated or ionized gas (reionization era) | ionizing field, heating | conversion suppressed below a filtering scale; growth | none; ionizing radiation not propagated (S-U1) | missing |

### 4.3 The cross-regime hypothesis and its test (*proposal*)

The forward structure of §1.2 and the accounting rules (persistent IDs, S-B4, S-E5, the separate outputs of S-R3, S-R4 and S-B1) hold in every regime by construction. Whether the **release test's structure** also transfers is the hypothesis of §3.1. Its test is fixed before it is run:

1. **Where it must transfer.** Declared in advance: for example from H₂ to HD-cooled pristine gas and to H₂ under strong LW, the two regimes nearest the first implementation.
2. **Variants.** The fixed structure with coolant-specific inputs, against a variant whose structure may change per regime (for example a different exposure threshold), with no other difference.
3. **Common inputs and tolerances.** The same held-out histories, supply, chemistry and radiation for both variants, and an agreement tolerance fixed in advance.
4. **Reading the result.** The fixed structure is rejected only if the variant does materially better on the held-out histories under common inputs. **One poor fit cannot separate the release structure from errors in supply or chemistry,** so a single failure leads to checking those first (§7.3), not to rejecting the structure.

## 5. How an effective halo-mass threshold and its width come out

### 5.1 The occupation curve, over all hosts

The unit is the **host**, not the site. For haloes of mass M_h at fixed z, J and v_bc, the predicted fraction holding a state is

  f_X(M_h) = E[ I_X(host) | M_h, z, J, v_bc ],

averaged over **all** hosts in that bin, including hosts with no candidate that passed the release test, and over the joint histories of all the host's candidates and of its ancestry. I_X is the host indicator, taken **once per host** for each S-O definition:
- **S-O1, current occupation,** judged from the host's present gas, with the published sample's own cuts in any published comparison (for HP1, the paper's cell mask);
- **S-O2, cumulative ancestry:** the host or any progenitor has had the first event;
- **S-O3, recent window:** that first event fell within a stated window.

For births, the state is first birth in an ancestry (S-B1). Each definition carries its own eligibility (which hosts are in the denominator at that z) and its own unknowns: with Y positives and U unknowns among N eligible hosts, f_X lies between Y/N and (Y + U)/N, and a crossing not supported at both ends is flagged (b1fbc31 item 1). An empty bin gives "unavailable", never zero (S-R8).

### 5.2 Threshold and width, from the curve

- **Effective threshold** M₅₀: where f_X crosses 0.5.
- **Width:** log₁₀(M₇₅/M₂₅), from the 25% and 75% crossings of the same predicted curve.
- Both are reported with their uncertainty from the ensembles of §6, and with absent or multiple crossings reported as such, never forced to a single value.
- Any comparison with a published width (for example Kulkarni, Visbal & Bryan 2021's 25–75% span, HP1) uses matched cuts, the same S-O definition, the same z and the same treatment of J and v_bc.

### 5.3 What the variance split says, and what it does not

At fixed M_h, z, J and v_bc, the law of total variance splits the variance of the host indicator into two terms [inference, standard]:

  Var(I_X | ·) = E_H[ Var(I_X | H, ·) ] + Var_H( E[I_X | H, ·] ),

the first from the law's own randomness given the history, the second from differences between gas histories, **with M_h, z, J and v_bc held fixed in both**. For a binary state the two terms always sum to f(1 − f), which is 0.25 at f = 0.5 however steep the curve is. **So the split describes the scatter of outcomes at one mass, not the curve's width in mass,** and it is not compared with a dex width.

### 5.4 Studying broadening with controlled curves

How each source broadens the curve is studied by computing curves under controlled changes and comparing their log₁₀(M₇₅/M₂₅):
- the full law against the law with its randomness given H replaced by its mean (deterministic given H);
- the curve at fixed J and v_bc against the curve pooled over the J and v_bc distribution;
- the curve over all histories against curves within bins of a gas summary from §2.2 (for example spin or supply).

Widths from different sources are **not added**, in quadrature or otherwise, because the curve's width is not a sum of independent spreads.

### 5.5 Baselines, and what would count against Rule-S

Rule-S is compared with two baselines:
1. a fixed threshold, M_crit(z), as a step;
2. **Hazlett et al. 2026's calibrated threshold** (model H, §5.6), the environment-dependent threshold with scatter that Rule-S has to beat. It is imported as published, never refitted to a T or D target here, and scored only on data independent of its calibration.

Rule-S's claim is a **held-out gain over model H**, with the score and the size of gain that would count fixed before scoring (§5.6). Whether inflow adds prediction beyond halo properties is also the 3D run's P1 question, on its own horizon and endpoint (plan draft 11; design note §4 item V3). P1 is evidence on that narrower question, not a test of the occupation curve.

**Falsified if** Rule-S fails to beat model H by the preset margin on held-out data, or matches it only after tuning that plays the threshold's role.

### 5.6 The three-way comparison with Hazlett et al. 2026 (*proposal*, from Peter's reading of 2026-12-18)

**The baseline, as published.** Hazlett, Mead, Visbal, Bryan, Mac Low, Kulkarni, Andersson, Brauer & Wise 2026, ApJ 1009, 3 ([doi 10.3847/1538-4357/ae9a78](https://iopscience.iop.org/article/10.3847/1538-4357/ae9a78)), a semi-analytic model from Pop III stars to early galaxies, calibrated with AEOS and Renaissance. It is the published version of the arXiv preprint 2510.11629, which draft 5 and the targets note cite as Hazlett et al. 2025 [inference: same title and authors; I read the journal page and the arXiv abstract page today]. From the journal page, §3.2.1 and Figure 1:
- the critical mass is Kulkarni et al. 2021's fit (their Eq. 1), with H₂ self-shielding and dependence on J_LW and v_bc;
- the normalization at z = 20 is multiplied by 2.25 and the slope α is reduced by 0.8, which flattens the redshift dependence;
- the scatter is log-normal with σ = 0.4 dex in log₁₀(M_crit/M☉), assigned when a halo forms and kept by its descendants; at a merger the descendant takes the value of one randomly chosen progenitor;
- v_bc = 0, chosen to match AEOS; the authors note this is not typical;
- J_LW is set to AEOS's LW background (their §2.1.1);
- without the modification, the scatter produces too many low-mass Pop III hosts, because many more haloes lie just below the threshold than above it; their §4 adds that the unmodified threshold gives about three times AEOS's Pop III haloes at z > 17.

**What this means for Rule-S** [inference]. The 0.4 dex is part of model H's prescription, set together with the normalization and slope to match AEOS. It is not a measurement of scatter from cloud physics. So model H's scatter is a fitted number, and Rule-S's width (§5.2) is compared with AEOS's occupation, never with the 0.4 dex.

**Calibration, from the journal page.** The authors calibrate the Pop III part (the threshold's normalization, slope and scatter, and the Pop III stellar mass distribution) **only on AEOS**. They use Renaissance for Pop II parts: the starburst mass in haloes above 4 × 10⁶ M☉ and the steady star formation efficiency f_II. Pop II's delay time and the starburst mass in smaller haloes also come from AEOS.

**Three models on the same histories.**

| Model | When and where Pop III formation begins | Uses 3D inflow |
|---|---|---|
| H | Hazlett et al. 2026's threshold, as above, with its own scatter draws inherited through mergers, several realizations | no |
| S0 | Rule-S with the gas history limited to what the halo history implies: Rule A driven by the supply the tree implies, without aperture-measured inflow, spin, dispersion or anisotropy (S-F2, S-F3) | no |
| S1 | Rule-S with the explicit 3D inflow record at the aperture: supply table, J and residual dispersion (S-F2, S-F3) | yes |

All three use the same halo histories, the same J_LW history and the same v_bc. Model H is imported as published, with no refit. S0 and S1 differ only in the inflow record. Any Rule-S quantity that is fitted is fitted on development data only (§7.2).

**Stage 1: when and where Pop III formation begins.** On held-out data, for each host:
- whether its ancestry has a first Pop III formation by each z, defined to match the comparison simulation's own definition ("halo hosting first Pop III formation" for AEOS's sample), as cumulative ancestry (S-O2) and first birth in an ancestry (S-B1);
- when: the redshift of that first formation;
- where: which haloes form first, their mass at that time, and their environment.

From these: the count of first hosts against z, the host-mass distribution at first formation, M₅₀ and log₁₀(M₇₅/M₂₅) from the predicted curves (§5.2), and a per-host score of the first-formation time. The score, the margin that counts as a gain, and the inconclusive outcome are fixed before scoring.

**Stage 2: the UV background.** Each model's first-formation events are carried forward with **the same stellar and radiation assumptions**: one shared star rule for mass, multiplicity and emission, one escape treatment and one propagation (S-U1 to S-U4), and each model is solved forward again with its own field (S-R7). Scored: J_LW(z), and later ionizing emissivity, against the reionization and emissivity targets the targets note assigns. The question is whether a Stage 1 gain survives at the background level, that is, whether the three models' backgrounds differ by more than the spread from the shared stellar and radiation uncertainties (§6). Pop II is held fixed and identical across models, so that differences come from Pop III onset alone.

**Held-out data.** Model H was fitted to AEOS, so **AEOS cannot test model H**. Two ways to score fairly:
1. **Renaissance's Pop III hosts**, which none of the three was fitted to: model H calibrated its Pop III part on AEOS only, and Rule-S fits nothing on occupation. Renaissance was used for model H's Pop II parts, so Stage 2 holds Pop II fixed and does not count Renaissance's Pop II as a test of model H. A matched Renaissance target needs access to its snapshots, which only Peter can approve (targets note §8 item 4).
2. **A common split of AEOS:** refit model H's three numbers (normalization, slope change, scatter) on a development part by the authors' procedure, labelled as our refit, fit any free Rule-S quantity on the same part, and score all three on the rest. A model tuned on AEOS is never counted as confirming itself on AEOS.

The split is set with the validation targets thread, whose note owns it (§7.2).

**Streaming.** All three run at v_bc = 0 first, matching AEOS and model H's calibration. Streaming above zero is a separate test, in which model H's streaming dependence is only Kulkarni et al.'s, never recalibrated.

**What the outcome would show.**
- **S0 or S1 beats H by the preset margin:** an effective halo-mass scale can come out of gas history without an imposed threshold.
- **S1 beats S0:** explicit 3D inflow is what improves the prediction.
- **S0 matches S1:** the gain, if any, comes from gas history that the halo already sets.
- **No Rule-S model beats H:** counts against Rule-S as stated in §5.5.

**What S1 needs** [inference]. S1 needs the aperture inflow record for every scored host, so only a 3D simulation's own data can supply it: the STG-04 run, or AEOS or Renaissance outputs if their particle or grid data can be read at the aperture. Trees alone carry S0's information, not S1's. Which data can feed S1 is open (§9).

## 6. Uncertainties, kept apart and propagated

| Kind | Examples | How it is carried |
|---|---|---|
| Parameter | f_frag (fitted); t_drain, escape fraction per band, drain tolerance, horizon τ (assumed) | ensembles over stated ranges; fitted values only from the calibration data the targets note designates |
| Structural | one-zone versus resolved profile; S2a, S2b or S2c; delivery closure; feedback stop law; retrospective partition versus forward births; blackbody versus model atmospheres; Lyα screening versus line transfer; release structure per regime | each alternative run as a labelled variant; disagreement between variants reported, not averaged away |
| Sampling and timing | the design note's timing budget (its §2.2); release to seed; first birth to UV onset | carried as assignments and scenario ranges (design note §3.3); delays named by their ends (S-E5) |
| Radiation-field conditioning | every timing result holds for a fixed field | solved forward again for each consistent emissivity history, including missing-emissivity histories (S-R7; draft 5 §4.4) |
| Missing populations | atomic cooling, enriched gas, later populations | reported as missing, with their emissivity varied in the loop (draft 5 §4.4) |

Predictions are reported as distributions with these sources separate, so that a disagreement can be traced to one kind before anything is changed.

## 7. Calibration, independent tests and tracing a disagreement

### 7.1 Which scale tests which part

IDs and roles are those of the validation targets note, draft 2 (2054135): C calibration, T independent test, D dependent test (shown, not credited), I input, R reported only.

| Scale | Quantities | Parts tested | Targets and their roles (under S2b) |
|---|---|---|---|
| Individual cloud | cooling, collapse time, retention, accretion | conversion; delivery and growth | CL1 (T), CL2b (T, its specified endpoints), CL5 (T); CL2a (C for K6 and K10 only); CL3 (R, a regression); CL4 (I) |
| Stellar system | stellar mass, multiplicity, lifetime, UV output | growth's stop; births; emission | ST2a (T), ST5 (T, one-sided, general form); ST1 (C for K1, conditional); ST2b (D); ST3 (R); ST4 and ST6 (I) |
| Halo population | occupation, effective threshold, width | the averaged law (§5) | HP1, HP2 (T to 2σ_rms streaming, R above), HP3, HP4 (all T) |
| Cosmological volume | star formation rate density, UV emissivity | the law with the population model | CV1a, CV1b, CV3, CV5 (T); CV4b (D); CV2, CV4a, CV6 (R) |
| Reionization | ionized fraction, optical depth, thermal history | emission and the radiation step | RE1 to RE5 (T); RE6 (a bound) |
| Later Universe | galaxy statistics, Lyα forest | regimes outside the first implementation | LU3, LU4 (T); LU1a (C for K7, a proposal); LU1b (D); LU2 (C for K8, a proposal) |

Rows that share observations or a simulation count once (targets note §3.7): **H** (CL4, ST2b, ST4), **SW** (ST3, HP3, CV1a), **AEOS** (HP4, CV1b), **IH** (RE1 to RE3), **F** (RE4, LU3, LU4, with forest assumptions shared with LU2 flagged) and **UV-HST** (LU1a, LU1b, CV4b). Under S2b the 20 T rows form 14 independent groups.

### 7.2 Each Rule-S component's role, from the targets note

The targets note owns the split (its §2); this section records what Rule-S takes from it. Draft 1's claim that every remaining comparison is independent is withdrawn. Picking a value or variant that best matches a T or D target is fitting and is not allowed.

| Component (this note) | Targets note ID and role | Calibrated on | Then cannot test it |
|---|---|---|---|
| f_frag, draft 5's partition (§3.3) | K1, fitted, conditional on the ratio of total to seed mass | ST1, only if Sugimura et al. 2023 give per-system multiplicity, largest share, epoch and a compatible total and seed definition; otherwise open and run as a sensitivity | ST1 |
| Share law, fragment floor, fallback (§3.3) | declared assumptions | — | — |
| Release test and E3; p_star; release to seed (§3.1) | fixed definition; sensitivity; sensitivity (the 5.83 Myr example is illustrative) | — | — |
| Growth closure S2a, S2b or S2c (§3.2) | K2, structural variant; under S2b Hirano et al. 2015 imported, with Hirano et al. 2014 in group H | S2b: CL4, ST4 (I) | CL4, ST4; ST2b dependent |
| Disk drain time and tolerance (§3.2, §6) | sensitivity | — | — |
| Feedback stop (§3.2) | first implementation: imported as draft 5 §3.2 names it; general form: structural variant | draft 5 §3.2's source | that source |
| Lifetimes and photon rates; template; transfer; emission box (§3.4, §6) | imported (ST6); structural variant; structural variant; labelled approximation | ST6 | ST6 |
| LW and sub-LW escape (§6) | K3, sensitivity, applied once (S-U2), separate from ionizing escape | — | — |
| Missing emissivity (§6) | K4, sensitivity | — | — |
| Coolant (§3.1) | H₂ with S-E1 fixed in the first implementation; the general form's cooling physics and critical metallicity imported, not fitted | to be named | that source |
| Summary selection s(H) (§2.2) | K10, fitted on development records only | CL2a and the reduced model's development histories | no T or D target may enter the selection |
| Route B barriers, if the shared candidate criterion uses them (§2.3) | K11, imported in form (Shen et al. 2006) with sensitivity; open if ever fitted | — | — |
| Enriched star formation efficiency (general form) | K7, *proposal*, needs Peter's approval, with its fixed inputs declared | LU1a | LU1a; LU1b and CV4b dependent |
| Ionizing escape (general form) | K8, *proposal*, needs Peter's approval, with its fixed inputs declared | LU2 | LU2 |
| X-ray heating (general form) | K9, open | none; RE6 is a bound | — |

**Scope of cosmological calibration.** In the first implementation no occupation curve, crossing mass, host count or cosmological-volume, reionization or later-Universe datum calibrates anything. In the general form, K7 and K8 are the only proposed exceptions, each at its own scale and never on occupation. If Peter admits them, this exclusion applies to the first implementation only; if he declines them, LU1a and LU2 become tests. CV5 is then the held-out test of K7.

**Components this draft adds, which need a row in the targets note before anything is fitted** (targets note §2.3, "New components"): the forward birth hazard (§1.2 step 3, §3.3), the delivery closure from aperture to stars (§3.2, §2.4), the horizon τ (§3.1, assumed and frozen before any test), the gas-seeded centre (§2.4), and the three-way comparison's models S0 and S1 and its split (§5.6). Model H is imported: its Pop III part was calibrated on AEOS, so HP4, CV1b and any other AEOS target cannot test it, and it is never refitted to a T or D target (§5.6). Until each has a row, it is run only as a sensitivity or structural variant, never fitted.

**Held back from selection.** No law, closure or summary is selected on CL2b or on HP1 to HP4. Anything fitted from the 3D run uses CL2a only. Plan draft 11's P1 tests incremental prediction on its own horizon and endpoint (§5.5).

**The targets note governs.** Where a later draft of it differs from this section, this section is updated to match, and nothing is fitted to a target it holds back.

### 7.3 Tracing a disagreement

When a prediction disagrees with evidence, the order of questions is:
1. **Is the comparison like for like?** Same definitions (S-O for occupation), same selection and cuts, same epoch and field, and the same uncertainty and censoring treatment.
2. **Does it survive the structural variants of §6?** If one variant removes it, that structural choice is the first suspect.
3. **Which scale first shows it?** This suggests where to look, not the cause. A disagreement at the individual-cloud scale points first to conversion or delivery. One that first appears at the halo-population scale, with cloud-scale tests passing, points first to the gas histories. One that first appears in emissivity points first to births, emission or the radiation step.
4. **Isolate one part at a time** with the others held at their calibrated forms, before assigning cause.
5. **Only then change a part,** recalibrate it on its designated data, and rerun every independent test. A test whose result shaped the change is reported afterwards as a diagnostic, and a fresh test is needed (targets review 7318514 item 6).

## 8. What this document asks of the others

- **Count design note, draft 7 (accepted).** Nothing; its shared definitions are used as they stand.
- **Population model.** Pass every candidate, including failed releases (§2.3); fill the record's items with their status at each time (§2.4); add confinement, shape and post-seed delivery to the record or flag them unavailable with the closure named; keep lineage for counting and route labels out of the physics. It receives what §2.4 lists.
- **Validation targets.** Rows, before any fit, for the components this draft adds (§7.2): the forward birth hazard, the delivery closure, the horizon τ, the gas-seeded centre and the models of §5.6; and Peter's decision on K7 and K8. For the three-way comparison of §5.6: model H's row (imported, AEOS-calibrated); the held-out split, either Renaissance Pop III hosts or a common AEOS split; and which reionization and emissivity targets score Stage 2.
- **STG-04 3D (plan draft 11 and the preparation plan).** No Rule-S step is tested there. Its P1 result bears on §5.5, on its own horizon. Its hosts, where both a dark matter peak and a gas maximum exist, can test the gas-seeded centre of §2.4.

## 9. Open questions for Peter

1. Whether to keep draft 5's retrospective partition for the first implementation, with the limits in §3.3, or to require a forward birth closure before any build.
2. Which regimes the cross-regime test of §4.3 must cover first. The strong-LW and high-streaming H₂ case reuses the most of what exists.
3. Whether route B should share the release test as its candidate criterion (§2.3).
4. The horizon τ for conversion (§3.1), to be fixed before any test.
5. For the three-way comparison (§5.6): whether to request access to Renaissance's snapshots for a held-out Pop III target, or to use a common split of AEOS with model H refitted on its development part.
6. Which data can supply S1's 3D inflow record for the scored hosts: the STG-04 run alone, or AEOS or Renaissance outputs read at the aperture.

## Sources

Opened today (2026-12-18): accepted rule-S note draft 5 (54ae62c) and Dots' review b1fbc31; Dots' review of this note's draft 1 (76c7e64); count design note draft 7 (e0f3414), its S-F1 centre rule, and Dots' review ed57b80; STG-04 plan draft 11 (077e7f3) and Dots' review 49563f1; population model design note draft 1 (44f8d6c), §2.1 and §2.2; validation targets draft 1 (7f34208), Dots' review 7318514 and draft 2 (2054135), §§1–3, 3.7 and 7; [M12 report](../m12-primordial-cooling.md) and [cooling.py](../../experiments/m12/cooling.py) for the HD treatment; Peter's agenda of 00:13 UTC as relayed; Hazlett et al. 2026's [journal page](https://iopscience.iop.org/article/10.3847/1538-4357/ae9a78), §§3.2.1, 4 and its calibration statements, and the [arXiv abstract page](https://arxiv.org/abs/2510.11629), read 2026-12-18; Peter's reading of that paper (22:25 UTC) and the coordinator's check of it, as relayed. Literature is cited as it appears in draft 5 and the targets note, with their qualifications on what was checked against primary sources.
