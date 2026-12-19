# Rule-S as a general physical prescription: P(t★, M★, N★ | gas history)

**Status: draft 9 of this note, 2026-12-19. A note for Peter's reading: not a plan, not a milestone and not a result.** It answers Peter's agenda of 2026-12-18 00:13 UTC ("Renaissance — From primordial gas to cosmological observables"), section 3 and the first of its immediate efforts, and Dots' review of draft 1 (76c7e64, verdict revise). Its calibration section (§7.1, §7.2) follows the validation targets note, draft 2 (2054135). Draft 3 (b5819bd) added Peter's reading of Hazlett et al. 2026 (2026-12-18, 22:25 UTC): model H as the baseline and a three-way comparison (§5.5, §5.6). Draft 4 (e3a3320) answered Dots' review of draft 3 (15c159d, verdict revise). Draft 5 adds five parts of an outside analysis of a hybrid Rule-S that Peter passed on (2026-12-18, 22:59 UTC; kept at `/mnt/project-files/analyses/hybrid-rule-s-analysis.md`, not in the repository), as Peter chose at 23:03 UTC. Draft 6 (6c0dd5c) answered Dots' review of draft 5 (9de3dfe); draft 7 (243f162) answered Dots' review of draft 6 (a76f9ef) and was **accepted** by Dots (861416d). Draft 8 (98762bd) followed the targets note's revised scoring rule and made Dots' editorial updates; draft 9 answers Dots' review of draft 8 (978fec1), whose findings concerned §5.6's scoring text only. **Dots accepted draft 9 (fd4ad27) in 567940b**; the reference corrections Dots listed there are made in this copy and need no further review. Acceptance covers the design; predictive performance remains to be shown. Calibration roles are unchanged. The rule-S note, draft 5 (`docs/drafts/rule-s-note.md` at 54ae62c on this branch, accepted by Dots in b1fbc31), **stays the accepted record of the first implementation**; this document generalizes it and changes none of it. Nothing was installed or run for this document; the only computation is a short scratch check of §3.3's ledger, not kept. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Under the [AGENTS.md](../../AGENTS.md) rule that cores, protostars and sustained hydrogen-burning stars stay distinct claims, every rule-S output is conditional on rule-S.

**What it sits on.**
- The count design note, draft 7 (`docs/drafts/threshold-free-count-model-design.md` at e0f3414 on `claude/threshold-free-count-design`, accepted in ed57b80). Its Shared definitions section is cited by label and not changed: events and clocks (S-E), occupation versus event history (S-O), mergers (S-M), sites and individual births (S-B), rates and denominators (S-R), radiation (S-U) and the aperture's frames (S-F).
- The STG-04 3D plan, draft 11 (`docs/drafts/stg04-3d-minimal-run-plan.md` at 077e7f3 on `claude/stg04-3d-minimal`; its statistical protocol accepted in Dots' review 49563f1).
- The population model design note, draft 7 (7169f4b on `claude/population-model-design`), for the gas-history record H_gas (its §2.1) and the retrospective exclusion (its §2.2).
- The cosmological validation targets, draft 7 (`docs/drafts/cosmological-validation-targets.md` at 0a7c095 on `claude/validation-targets`), and the STG-04 3D implementation-preparation plan, draft 5 (8733695 on `claude/stg04-3d-minimal`). **The targets note is the reference for which data calibrate and which test, and it owns the scoring rule for forecasts (its §2.4).** Target and calibration IDs here (K1 to K14, CL, ST, HP, CV, RE, LU, and its groups) are its IDs, and no Rule-S quantity is fitted to a target it holds back.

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

## Changes from draft 3 (b5819bd), by Dots' finding (15c159d)

1. **Feedback (confirmed).** §1.5 applies the population note's rule to the whole coupled system: only forward outputs enter the shared field and gas accounting; draft 5's partition is kept for fixed-field diagnostics. §1.4 adds a two-site prefix test covering the field, gas debits and delayed light. §3.3 proposes a forward surrogate that must pass it. §1.3 now includes draft 5's random later survivor dates.
2. **Conservation and mergers (confirmed).** §1.2 step 5 separates the stellar budget from the gas budget, and a merger adds no term. §3.1 states that a host merger censors the ancestry's first-birth statistic while a pending site keeps its ID and clock, with a test.
3. **Comparison claim (confirmed).** §5.6 adds S1f, a matched flux-only control, defined as in the targets note's draft 3 (4e0f9a2). §5.5 separates a gain, a precise shortfall and an inconclusive outcome. §5.6 states that Renaissance and AEOS create stars only in converging gas, so onset scores measure reproduction of those simulations, and adopts the targets note's four-part rule (its §2.6) for what counts as evidence of inflow's physical role.
4. **Model H and held-out design (confirmed).** §5.6 adds the atomic-cooling floor, the pristine and ionization rules and the 4 × 10⁶ M☉ split, separates the published model from its law under common inputs, uses HP5 only for conditional transfer on resolved, matched, pre-event histories, keeps HP1 and AEOS as the targets note sets them, makes any AEOS split refit exploratory and removes fitting of Rule-S quantities there. It adds the targets review's leakage rules. §7.2 records K12, K13 and the new rows.
5. **Stage 2 (confirmed).** §5.6 gives all arms one post-onset stellar law, recomputes onset with light under S-R7, labels S1's measured gas a fixed-history sensitivity unless a causal update is built, and scores accuracy by paired errors against a reference, with the Pop III window fixed in advance.
6. **Controlled width (confirmed).** §5.4 drops the comparison that replaced the indicator by its conditional mean, and makes a named stochastic transition deterministic before the histories are evolved again.

## Changes from draft 4 (e3a3320, not sent to Dots)

Five parts of the outside hybrid analysis, as Peter chose; Dots' findings on drafts 1 to 3 stay answered as above.
1. **§5.7:** Hazlett et al.'s 2.25 is a diagnostic, not a target. Scatter against a steep halo abundance alone can shift a threshold by a similar factor, and a Hazlett-shaped threshold is fitted to Rule-S's own predicted first hosts for comparison.
2. **§5.6, model H:** its inherited scatter is conditioned, at each forecast time, on the halo not having crossed earlier.
3. **§7.4:** why a one-epoch calibration keeps predictive power: an error hidden at one epoch returns wherever the Pop III share differs, so K7 and K8 stay one normalization at one epoch each.
4. **§7.5:** forward calibration first (Analysis A); a reverse update of one early parameter (Analysis B) only as a separate proposal for Peter's approval, after an identifiability check on synthetic universes. The weak point, little late data where Pop III's share is large, is stated.
5. **§5.8 and §2.2:** prediction from cosmology alone, kept apart from the conditional comparison, with Rule-S averaged over generated histories, never applied to mean inflow.

Left out, because they would change calibration roles: treating star-formation efficiency, photon production and escape as fits to observations, and a calibration from metal-poor stars (ST5 stays a test).

## Changes from draft 5 (8b43506), by Dots' finding (9de3dfe)

1. **Unborn stars' mass (confirmed).** §3.3's forward surrogate now runs on committed mass with named reserves for stars not yet born, an advance to the primary that never takes live mass back, a birth when a reserve reaches the seed mass, and a stated shutdown. It is checked on Dots' 0.6/0.4 example, with tests for all-below-floor and simultaneous crossings. §1.2 step 5 credits retained stellar returns back to the gas and keeps ejected stars in the stellar ledger.
2. **CL2b and the claims (confirmed).** §5.6 states P1a as the targets note does (strict-majority tracer recovery into a 400 K labelled core by z = 16, above the full baseline), copies the targets note's condition that an intervention keep momentum, energy and chemistry consistent, credits S1 alone to the bundle, and requires the mass-conditioned curve or §5.7 before any claim of an emergent mass scale.
3. **Arms and columns (confirmed).** §5.6 adopts the population note's single list of measured columns (5c71c96 §5.6): S1f replaces only the gross inward gas rate, S1 adds the measured spin and dispersion, and S1 − S1f is credited to J and dispersion jointly. §5.5 uses the targets note's three-case margin rule (cd98078 §6 item 6). §5.8 takes only generated histories and compares the cosmological arm with model H and S0 from identical cosmological information, scores generated histories directly, and no longer reads S1f − S0 as what that arm misses. References updated to 4e0f9a2 and 5c71c96.
4. **Implementation risks (suspected).** The forecast checks rebuild trees and features from truncated raw outputs and predict or marginalize inputs within the interval. Model H's draw is conditioned on joint ancestral survival, with a stated rule when no draw survives. Re-evolving measured gas under a changed field stays a sensitivity. §5.4's deterministic alternative is the causal median rule.
5. **Arithmetic and scope (confirmed).** §7.4 states the conditions of the compensation identity and says one normalization per designated calibration set. §7.5 notes that the cut posterior needs normalized conditionals, that the nuisance projection is local with common whitening, and that Analysis B is the targets note's K14, unapproved, with fresh tests after any spent target.

## Changes from draft 6 (6c0dd5c), by Dots' finding (a76f9ef)

1. **Net flux (confirmed).** §5.6 no longer builds an inward rate from net flux; a host with only net flux is unsupported for the inward-only comparison, with a labelled, uncredited sensitivity allowed. Advected energy uses S0's modelled specific energy in the surface frame. The measured aperture mass is a scorer-side diagnostic only.
2. **Model H's flagged hosts (confirmed).** §5.6 now cites the targets note's single scoring rule (3e6d5d4 §2.4) for H's forecast, impossible prefixes, finite-draw zeros and log-score clipping, applied to every arm; the earlier rule giving probability 1 is withdrawn. Parent weights and survival conditioning are named as project choices.
3. **Accounts (confirmed).** §3.3 adds Dots' implementation notes and records Dots' independent check.
4. **Cross-references (confirmed).** §8's reported disagreement with the population note is removed, since that note now agrees; direct scores of generated histories are development checks on CL2a; references updated to 22d5502, 8c8b827 and 625e0dc. P1a is described as the frozen joint test of net and gross inward flux, distinct from S1f's inward-only comparison, and CL1 is limited to an inner-supply check.

## Changes from draft 7 (243f162, accepted in 861416d)

Beyond citations:
1. **The shared scoring rule** now has one event, one clock and one fallback for each arm (targets note 672a836 §2.4). §5.6 states how each Rule-S arm forecasts under it: p = 1 − S(t + Δt)/S(t) from the arm's own forward process; exact 0 and 1 are valid forecasts, which matters because the first implementation is deterministic; and where an arm has converted before t without an observed onset, its state is rebuilt under its own physics with no seed and no released site, with p_fb = 0.5 where it cannot be rebuilt.
2. **Dots' editorial updates (861416d item 4, and item 1):** current references (population 484f1c3, targets 672a836, 3D preparation 8733695); the targets note's §2.5 cited for the joint check of outflow and delivery, with flux-weighted specific energy and species fractions integrated per interval; §8 separates what the targets note already holds from what is still asked; ST2a(i) marked conditional on its raw statistic being available.

## Changes from draft 8 (98762bd), by Dots' finding (978fec1)

The physical prescription and calibration split accepted in draft 7 are unchanged. In §5.6's scoring text:
1. **Label and domain (confirmed).** The label is the reference simulation's first Pop III birth (S-B1), kept apart from the neutral-region restriction. Hazlett et al.'s Eq. 7 raises the threshold in ionized regions rather than forbidding formation; the first implementation's comparison is restricted to a common neutral domain, with model H's ordinary branch there, and the same rule decides crossings and analytic zeros.
2. **Rebuild trigger and timing (confirmed).** Zero support means no surviving model path through t; the record never enters the trigger. The rebuilt starless state is built at the last record s < t, advanced to t with the arm's own physics, and the fixed fallback is used once if it converts again or cannot be built. Finite-draw zeros are a separate case, unsupported arms are never filled with the fallback, and nothing else in the arm changes.
3. **Conventions (confirmed).** Brier on raw probabilities, log loss alone clipped; determinism given a state need not survive averaging; the fixed 0.5 supplies no star, photon or calibration datum; paired scores also shown with either arm's fallback cases removed.
4. **Pointer (confirmed).** The population note is cited at 7942598.

The targets note's corrected §2.4 (draft 7, 0a7c095) is cited. After acceptance (567940b item 4): the population note is cited at its draft 7 (7169f4b), the targets note at 0a7c095 as draft 7 in §7.2 and the sources, and §5.8's generated-input rule at 0a7c095 §2.5 instead of cd98078. Taken from it beyond draft 9's first pass: the risk set of hosts pristine at the forecast time (Z_crit = 10⁻⁵ Z☉), the neutral domain decided from inputs before t with hosts leaving it at their first ionized forecast time, the order of computing forecasts before the risk mask, keeping the rebuilt paths with no onset by t (the fixed fallback only if every path converts), the rebuild's limits, and removal of the union of both arms' fallback rows.

## Short answer

- **What Rule-S is, in general.** For one gas reservoir with history H up to time t, Rule-S gives the probability of when its stars are born, how massive they are and how many there are: P(t★, M★, N★ | H). It is a forward process: at each time it reads only the history so far, so births and light up to t cannot depend on what happens after t (§1).
- **What the history contains.** Five groups, after Peter's list: gas mass, density and geometry; 3D inflow and angular momentum; temperature and chemistry; gravitational environment; radiation and enrichment history. For each, the document says what is observed, evolved or unavailable at each time. Which summaries the law needs is a hypothesis to test (§2).
- **How it is built.** A conversion hazard for the seed, then forward growth with births of further stars as they happen, light that changes with each star's age, and survival and mass accounting at the end. Only forward outputs enter the radiation loop; draft 5's retrospective partition is kept for fixed-field diagnostics (§1, §3).
- **Where it applies.** The first implementation covers pristine gas cooled by H₂ inside the reduced model's domain. Whether the release test keeps one structure across cooling regimes is a hypothesis with a test fixed in advance (§3.1, §4).
- **What the halo threshold becomes.** Averaging over all hosts of a given mass, including those with no sites, gives an occupation curve for each S-O definition. Its 50% mass is the effective threshold and log₁₀(M₇₅/M₂₅) is its width, both with uncertainty and with missing or multiple crossings reported. Sources of broadening are studied by comparing controlled curves, not by adding variances. The baseline to beat is Hazlett et al. 2026's calibrated threshold, compared with Rule-S on modelled supply, on measured flux alone and on the full measured inflow record. Because the comparison simulations create stars only in converging gas, these scores test agreement with them; inflow's physical role needs endpoints no star-creation rule sets. Hazlett et al.'s 2.25 is a diagnostic for Rule-S, not a target, and prediction from cosmology alone is scored apart from prediction given measured histories (§5).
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
5. **Survival and end of growth.** Mergers of stars, ejection and the end of each star's accretion are recorded as they happen. Two budgets are kept apart and each closes within a stated tolerance:
   - **the stellar budget:** the seeds plus the mass actually accreted onto stars equal the mass of live stars (ejected stars included, each tracked once by its ID) plus mass returned or lost from stars. A merger moves mass between live stars and adds no term: two stars of 2 and 3 M☉ merging without loss leave one star of 5 M☉, under the survivor's ID. Ejected stars stay in this ledger. Stellar mass returned and retained by the reservoir is credited back to the gas budget, and mass lost from the system is booked as lost;
   - **the gas budget:** supply into the reservoir plus retained stellar returns equals the reservoir's change plus gas passed to stars (or committed to named reserves, §3.3) plus gas rejected or lost before accretion (Ṁ_loss).

The law P(t★, M★, N★ | H) is what this process produces. With feedback in the loop, timing holds only for a fixed field, and every feedback scenario is solved forward again for each consistent emissivity history (S-R7).

### 1.3 Stochastic and deterministic parts

Some of the law's spread is physical randomness given H (for example whether a disk fragments in a given step), and some is ignorance about H (for example the profile a one-zone model does not carry). The two are kept apart, because only the first belongs in the prediction; the second is model uncertainty (§6). In the first implementation, conversion and growth are deterministic given the reduced-model state, p_star = 1 by assumption (draft 5 §2.5), and the drawn quantities are the partition's N₀ and shares and the later survivors' birth dates, uniform between the seed and the end of growth (draft 5 §4.1).

### 1.4 The no-anticipation test (*proposal*)

Take two histories H and H′ that are identical through time t and differ after it, and run Rule-S on both with the same random draws. **Required:** the seeds, births, masses and light through t agree exactly. The test is run at several t, including times during growth, and for each feedback scenario. A Rule-S that fails it is using future information. Draft 5's retrospective partition fails it by construction during growth (§3.3).

**The two-site version.** Light from one site reaches others, so the test is also run on two sites A and B coupled through the shared field. A's history is changed only after t, with common random draws. **Required:** through t, both sites' seeds, births, masses, gas debits and light agree, and so does the field at B, including A's light delayed by its travel time. This catches the case one site alone cannot: if A's survivor light were placed at a backdated birth and A's later supply changed that light, B would change before A finished, even though A never saw its own light. Any forward surrogate used in the coupled loop must pass this test.

### 1.5 What enters the coupled radiation loop

Following the population note's rule (its §2.2, from 07d17e6 on), applied here to the **whole coupled system**, not only to a site's own supply: only forward outputs, those that pass §1.4's two-site test, enter the shared field and the gas accounting of any site. Retrospective outputs, such as draft 5's partition with its backdated survivor births, are kept for **fixed-field diagnostics**: comparisons with data built the same way, under a field held fixed, with no feedback computed from them.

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

**Histories, not their means.** The law is nonlinear in its inputs, so it is applied to each history and the outcomes averaged; it is never applied to a mean history (§5.8).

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
  - censoring when the candidate leaves the model's domain, is enriched, or the radiation field invalidates its state before τ.
- **Mergers.** A host merger (S-M1) can censor the **ancestry's** first-birth statistic for the continuing main progenitor, reported as a competing outcome. It does not stop a pending site: the site keeps its ID and its own conversion clock (S-B2). *Test (proposal):* an ancestry with two pending sites, one later first birth in the ancestry, and two individual births kept, each counted once (S-B1, S-B3).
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
- **First implementation: a retrospective construction.** Draft 5 draws N₀ = 1 + Poisson(f_frag) and Dirichlet shares of the end-of-growth total, applies a floor at the seed mass with one mass-conserving pass and a fallback to the largest share, and assigns survivors' birth times (draft 5 §4.1). That partitions a terminal mass and assigns earlier births after the fact. **It cannot let those stars' light alter the supply that set the total,** and it fails the no-anticipation test during growth (§1.4). Draft 3 kept it in the radiation loop with limits; Dots showed that is not enough, since the backdated light reaches other sites (§1.4, two-site version). So:
  - **in the coupled loop it is not used** (§1.5). The growth stop acts on the system's total, as before;
  - **it is kept for fixed-field diagnostics**, where draft 5 remains the accepted record;
  - **the coupled loop needs a forward surrogate** (the targets note's K12, not built). A candidate, *proposal* and untested, with explicit accounts for stars not yet born:
    1. **Committed mass.** Let M_c(t) be the cumulative mass the growth closure has committed to the system's partition: live stellar mass plus named gas reserves for stars not yet born. Under draft 5's closure it is the disk ledger's cumulative Ṁ_* (draft 5 §3.2). Only live stellar mass shines; a reserve is gas and emits nothing.
    2. **Draws at the seed.** N₀ and the shares s_k are drawn at the seed, which uses no future information. The primary p is the largest share, with a fixed tie rule. It is born at the seed with the seed mass, when M_c = m_seed.
    3. **The advance.** The primary's own share of m_seed is s_p m_seed, so the rest, (1 − s_p) m_seed, is advanced to it from the unborn accounts. The outstanding advance is A(t) = max(0, m_seed − s_p M_c(t)). The primary's live mass is m_p(t) = max(m_seed, s_p M_c(t)), which never decreases, so no live mass is ever taken back.
    4. **Reserves.** Each unborn star k holds a named reserve R_k(t) = s_k M_c(t) − s_k A(t)/(1 − s_p). At every step m_p + Σ R_k (+ the live mass of stars already born) = M_c. R_k never decreases, because M_c never decreases and A never increases.
    5. **Birth.** Star k is born at the first step at which R_k ≥ m_seed, with live mass equal to its reserve, and then takes s_k of each later increment. A secondary can be born only once A = 0, since R_k ≥ m_seed implies s_p M_c ≥ s_k M_c ≥ m_seed. Several stars crossing in one step are all born in it, each from its own reserve.
    6. **Shutdown.** At the end of growth, any reserves left (each below m_seed) are given to the born stars in proportion to their shares, booked at that time, as draft 5's one-pass redistribution does. Returning them to the reservoir's gas instead is a sensitivity.

    **Worked example** (Dots, 9de3dfe): shares 0.6 and 0.4, seed mass 1. At the seed, M_c = 1, the primary has 1, A = 0.4 and the secondary's reserve is 0. At M_c ≈ 1.67, A reaches 0. At M_c = 2.5 the secondary's reserve is 1.0, so it is born with 1.0, and the primary has 1.5. Nothing is counted twice.

    **What it shares with draft 5** [inference, as Dots confirmed for the set]. For the same shares, the same non-decreasing M_c with M_c ≥ m_seed at the end, the same tie rule and a common stopping time, the stars born by the end are draft 5's survivors, and their end masses equal draft 5's (s_k M_tot / Σ_born s_j). If no secondary reaches the floor, both keep only the primary. It does **not** share draft 5's birth times (draft 5's later dates are uniform draws), nor merger survivors, nor any total that feedback has changed. If live stellar mass is lost, M_c may fall and the equivalence is not claimed. A short scratch script (not kept) checked the ledger closure at every step and the equality of born sets and end masses with draft 5 on the worked example and on 5,000 random cases of one to six shares; that is a check of the algebra, not a result about stars.

    **Implementation notes** (Dots, a76f9ef item 3): with one share, skip the reserve formula, since 1 − s_p = 0; initialize M_c with the seed once; count a reserve becoming live as an internal transfer, not new growth; and where seed and accretion are recorded separately, book any step's overshoot above the seed as growth. Dots independently checked the accounts on 8,007 share vectors of one to six shares at 50 totals each, with born sets matching and ledger and final-mass errors below 1.5 × 10⁻¹⁴ seed masses; that checks the partition algebra only, not timing, light or totals changed by feedback.

    **Tests before use:** the worked example; all shares below the floor; simultaneous crossings; and at every step of each, the ledger check that live masses plus reserves equal M_c, that no reserve shines, and §1.4's two-site prefix test.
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

How a named source broadens the curve is studied by computing curves under controlled changes, **re-evolving the histories** under each, and comparing their log₁₀(M₇₅/M₂₅):
- **a named stochastic transition made deterministic:** for example the conversion hazard of §3.1 replaced, before any history is evolved, by a deterministic, causal rule: conversion at the first time the running integrated hazard ∫λ_c dt reaches ln 2, and no conversion for candidates whose integral never reaches it, with everything downstream, feedback included, evolved again. Merely replacing the host indicator by its conditional mean over the same histories is not used: by iterated expectation it returns f itself and cannot show broadening;
- the curve at fixed J and v_bc against the curve pooled over the J and v_bc distribution;
- the curve over all histories against curves within bins of a gas summary from §2.2 (for example spin or supply).

Widths from different sources are **not added**, in quadrature or otherwise, because the curve's width is not a sum of independent spreads. The variance identity of §5.3 is correct; it is simply not a measure of width.

### 5.5 Baselines, and what would count against Rule-S

Rule-S is compared with two baselines:
1. a fixed threshold, M_crit(z), as a step;
2. **Hazlett et al. 2026's calibrated threshold** (model H, §5.6), the environment-dependent threshold with scatter that Rule-S has to beat. It is imported as published, never refitted to a T or D target here, and scored only where the targets note allows (§5.6).

Rule-S's claim is a **held-out gain over model H**, with the score, the margin that counts as a gain, the equivalence bound that counts as a tie and the inconclusive outcome all fixed before scoring. Three outcomes are kept apart, as the targets note's §6 item 6 defines them (cd98078). Let [L, U] be the paired interval of the benefit, positive when Rule-S does better, and m the gain margin:
- **a gain:** L ≥ m;
- **a precise shortfall:** U < m, so Rule-S does not beat H by the margin;
- **inconclusive:** otherwise, for example because the held-out sample is small. Failure to show a margin is this, not a shortfall.

**Equivalence** (a tie) is defined separately, by its own margin, before scoring.

Whether inflow adds prediction beyond halo properties is also the 3D run's P1 question, on its own horizon and endpoint (plan draft 11; design note §4 item V3). P1a isolates the flux on a different comparison and endpoint from §5.6's, so the two are reported separately.

**Falsified if** Rule-S gives a precise shortfall against model H on held-out data, or matches it only after tuning that plays the threshold's role.

### 5.6 The three-way comparison with Hazlett et al. 2026 (*proposal*, from Peter's reading of 2026-12-18)

**The baseline, as published.** Hazlett, Mead, Visbal, Bryan, Mac Low, Kulkarni, Andersson, Brauer & Wise 2026, ApJ 1009, 3 ([doi 10.3847/1538-4357/ae9a78](https://iopscience.iop.org/article/10.3847/1538-4357/ae9a78)), a semi-analytic model from Pop III stars to early galaxies, calibrated with AEOS and Renaissance. It is the published version of the arXiv preprint 2510.11629, which draft 5 cites as Hazlett et al. 2025 [inference: same title and authors; I read the journal page and the arXiv abstract page on 2026-12-18]. From the journal page's §3.2.1 and Figure 1, with the further items from Dots' check of §§II–IV of the preprint (15c159d item 4):
- the critical mass is Kulkarni et al. 2021's fit (their Eq. 1), with H₂ self-shielding and dependence on J_LW and v_bc;
- the normalization at z = 20 is multiplied by 2.25 and the slope α is reduced by 0.8, which flattens the redshift dependence;
- the scatter is log-normal with σ = 0.4 dex in log₁₀(M_crit/M☉), assigned when a halo forms and kept by its descendants; at a merger the descendant takes the value of one randomly chosen progenitor;
- the threshold used is the smaller of the scattered critical mass and the atomic-cooling mass of their Eq. 4;
- their rules for which haloes are pristine and which lie in ionized regions apply;
- their Table 1 divides Pop II treatment at a halo mass of 4 × 10⁶ M☉;
- v_bc = 0, chosen to match AEOS; the authors note this is not typical;
- J_LW is AEOS's LW background (their §2.1.1);
- without the modification, the scatter produces too many low-mass Pop III hosts, because many more haloes lie just below the threshold than above it; their §4 adds that the unmodified threshold gives about three times AEOS's Pop III haloes at z > 17.

**What this means for Rule-S** [inference]. The 0.4 dex is part of model H's prescription, set together with the normalization and slope to match AEOS. It is not a measurement of scatter from cloud physics. So Rule-S's width (§5.2) is compared with a simulation's occupation, never with the 0.4 dex.

**Two versions of model H.** The published model, with AEOS's LW history, is what was fitted. In a comparison on another simulation, model H's **law** is evaluated under that simulation's common inputs (its J_LW history and conditions). The second is our evaluation of their law, labelled as such, not their published result.

**What it was fitted on.** The Pop III part (the threshold's normalization, slope and scatter, and the Pop III stellar masses) was fitted on AEOS only. Renaissance was used for Pop II parts: the burst mass in haloes of 4 × 10⁶ M☉ and above, and the steady efficiency. The targets note (0a7c095 §2.4) records the full list and each target's standing for model H.

**The models.**

| Model | When and where Pop III formation begins | Inflow information |
|---|---|---|
| H | model H's law, frozen, with its own scatter draws inherited through mergers as published (a randomly chosen progenitor's draw), several realizations; at each forecast time each halo's draw is **conditioned on the joint survival of its whole ancestry without an earlier crossing**, so redrawing at each snapshot cannot give H extra chances. H's next-interval forecast, its survival over the joint ancestral draws, when that survival is zero, its fallback and the scores follow **the targets note's scoring rule** (0a7c095 §2.4, items 1–7), shared by all three notes and by every arm, Rule-S's included. Flagged hosts are never reset or removed, and event times stay with the scorer. Inheritance and the minimum with the atomic threshold are supported by Hazlett et al. §III.2.1; uniform parent weights and the survival conditioning are this project's choices, with parent weights varied as a sensitivity; Renaissance-fitted Pop II pieces excluded from its onset inputs | none |
| S0 | Rule-S on supply modelled from halo assembly by the reduced model and the gas ledger (route A) | modelled supply only |
| S1f | the same frozen Rule-S with one supply-table column replaced by its measured value: the **gross inward gas mass rate** through the moving aperture (S-F1, S-F3); outflow and every other column at S0's modelled values | measured inward flux only |
| S1 | S1f plus the measured start-state spin J and residual dispersion σ at the aperture (S-F2); every other column at S0's values | measured inward flux, J and σ |

**The columns, exactly.** Rule-S adopts the single list of measured columns in the population note (7169f4b §5.6; first in 5c71c96), proposed there for all three notes:

| Column (population note §2.1) | S0 | S1f | S1 |
|---|---|---|---|
| Gross inward gas mass rate through the aperture (item 2) | modelled | **measured** | **measured** |
| Outward gas mass rate (item 2) | modelled | S0's | S0's |
| Incoming gas's temperature, radial speed, x_H₂, x_e and specific angular momentum (item 2) | modelled | S0's | S0's |
| Dark matter flux (item 2) | modelled | S0's | S0's |
| Start-state spin J and residual dispersion σ (item 1; S-F2) | modelled | S0's | **measured** |
| Every other column | modelled or imposed | S0's | S0's |

- **If only net flux is measured,** the inward-only comparison is marked **unsupported** for that host under one frozen missing-data rule common to all arms. No inward rate is built from it: setting I′ = I − O + O₀ (measured inward and outward rates I and O, S0's outward rate O₀) makes I′ − O₀ the measured net rate, so it imports the outflow response that S1f is meant to exclude (Dots, a76f9ef: I = 10, O = 7, O₀ = 2 gives 5, positive but wrong). A net-flux version may be run as a separately labelled sensitivity, never credited.
- **Dependent quantities are recomputed** from the columns as they stand: the mass advected through the surface is the inward rate; the energy advected is the inward rate times S0's modelled **specific energy in the surface frame**, including the kinetic, enthalpy and gravitational potential terms that apply (temperature and speed alone are not a specific energy); each species' budget is the inward rate times S0's abundances. No budget mixes a measured rate with a total computed for another rate.
- **The measured aperture mass** is a scorer-side diagnostic only and never enters an arm's inputs.
- **The joint check** that S0's outward rate plus the delivery implied by the measured inward rate stays within the gas available is the targets note's (0a7c095 §2.5), applied here as there and as in the population note. In implementation the energy and species terms use S0's flux-weighted specific energy and species mass fractions; these products are rates, integrated over each interval for the ledger.

**How each Rule-S arm forecasts, under the shared scoring rule** (targets note 0a7c095 §2.4, items 1–7, which this note follows and does not restate in full). For every arm (S0, S1f, S1, and in the cosmology-only comparison M-SB and B-S0), the forecast for (t, t + Δt] is p = 1 − S(t + Δt)/S(t), where S(u) is the arm's probability of no first birth by u, computed by its forward process (§1.2) from the permitted inputs strictly before t, with forcing and tree growth over the interval predicted or integrated out under the frozen rule, and S(t) and S(t + Δt) computed on the same draws.
- **The event, the risk set and the domain** (item 1). The event is the reference simulation's **first Pop III birth** in the host's ancestry (S-B1). The risk set is the same for every arm: hosts **pristine** at the forecast time, meaning no earlier star formation in the ancestry and no external enrichment above Z_crit = 10⁻⁵ Z☉ in the permitted inputs before t. Ionization is not a veto: Hazlett et al.'s Eq. 7 raises the threshold in ionized regions (to M_ion, item 3). The first implementation propagates no ionizing radiation (S-U1), so the comparison is **restricted to hosts neutral at the forecast time**, decided only from inputs before t; a host leaves the scored domain at its first ionized forecast time, and its later intervals are reported as outside the domain, neither scored nor dropped. In that domain model H uses its neutral branch, min(scattered M_crit, M_atomic), with strict crossing. If a later comparison includes ionized regions, model H uses its Eq. 7 branch there and the Rule-S arms are flagged outside their domain.
- **Exact 0 and 1** are valid forecasts where S(t) > 0, scored as given: Brier on raw probabilities, and only the log loss clipped to [10⁻⁶, 1 − 10⁻⁶] (item 7). The first implementation is deterministic **given a state**, but averaging over uncertain interval forcing and tree growth need not keep it so; p may lie strictly between 0 and 1.
- **When an arm's conditional is undefined** (item 5). Only on the arm's own result: S(t) = 0 through t inclusive, so that an arm event exactly at t counts, which means **no surviving path of the arm through t** (one converted realization of a stochastic arm is not enough); or no surviving draw at the frozen N_max (item 6, a finite-draw zero, counted apart). The arm is never asked whether the record shows an onset: every arm's forecasts are computed first, and only then does the scorer apply the observed risk mask (in Experiment B, before matching to the test catalogue).
- **The rebuild, for the Rule-S arms** (item 5):
  1. Take s, the last permitted record before t.
  2. At s, build a temporary starless state from that arm's allowed columns only: no seed, no released site, the reservoir set by the start-state rule (design note §2.3) applied at s.
  3. Evolve it from s to t under the arm's own physics and the frozen forcing rule.
  4. Keep the paths with no onset by t and forecast (t, t + Δt] from them by the ratio above.
  It is built once per forecast and never restarted. It never undoes feedback in the arm's live state, and nothing from it (births, light, rates or feedback) reaches any other site or output. It uses no fitted parameter beyond those of §7.2.
- **The fixed fallback, once.** If the rebuilt state converts again by t on every path, or no starless state can be built at s, p = p_fb = 0.5 for that forecast. It is a **scoring convention only** (a Brier score of 0.25 and a log loss of ln 2 whatever the outcome): it is never turned into births, light or a rate, and never enters Stage 2 or any physical prediction.
- **Unsupported is not a fallback.** A host missing an arm's measured columns, such as S1f with only net flux (above), stays unsupported for that arm and is never given a fallback.
- **Reported separately** (item 5): for each arm and each fallback type (the rebuild, the fixed 0.5, finite-draw zeros, and H's own fallback), the hosts' count and contribution; the full paired score, and the same comparison with the **union of both arms' fallback rows** removed; any gain that relies on fallback rows is flagged.
- **P1a is untouched:** it keeps its own frozen statistic.
- **S1-wide,** with every item-2 column measured, is a separate, labelled view, never credited to flux or to S1.

A gain of S1f over S0 bears on inward flux alone. S1 − S1f is credited to J and σ **jointly**, because those are the only measurements added. A gain of S1 over S0 with no gain of S1f is credited to the bundle of flux, spin and dispersion. Draft 6 at 7cf7513 had replaced the outward rate too and taken J from the incoming gas; it now follows this list.

**Held common to all arms** (targets note 0a7c095 §2.5): one frozen roster of every eligible host in the supported domain, nonhosts included; one halo catalogue and set of trees, built from the test simulation's own dark matter (K5's flag applies); one cosmology, box and zero streaming; one set of LW, ionizing, Pop II and enrichment histories for onset, each strictly earlier than the forecast time and used as inputs, not fits; the same pristine and ionization rules; the host defined as the simulation defines it; one frozen rule for missing history; and the **same resolution and domain cuts** for every arm.

**The forecast protocol, against leakage,** as the targets note sets it (0a7c095 §2.5, after Dots' 9a642b0 item 1). Removing star-particle fields is not enough: when a record stops, what is missing from it and same-output feedback can reveal the birth.
1. **Forecast times:** common to all arms and hosts, frozen in advance.
2. **What a model sees:** only the history strictly before each forecast time, masked at that time for every host.
3. **What it predicts:** the probability of Pop III onset in the next interval, and the host's state if none occurs, before that interval's outcome is revealed.
4. **Who sees outcomes:** only the scorer, for censoring and scoring.
5. **Invariance checks, before scoring, on every arm:** no forecast changes when labels after the forecast time are changed, when the record is truncated at it, or when fields from after the birth are added; and the no-anticipation tests of §1.4. For these checks the trees and features are **rebuilt from raw outputs truncated at the forecast time**, not filtered from records built with the whole run.
6. **Inputs during the interval:** external histories within the forecast interval are either predicted or marginalized over, never taken from the interval itself.

**Stage 1: when and where Pop III formation begins.** For each host on the roster: whether its ancestry has a first Pop III formation in each forecast interval, under the simulation's own definition, as cumulative ancestry (S-O2) and first birth in an ancestry (S-B1); when; which haloes; their mass; their environment. From these: the forecast hazard against redshift and the first-host counts it implies, the host-mass distribution at first formation, M₅₀ and log₁₀(M₇₅/M₂₅) from the predicted curves (§5.2), and "where" as hits, false hosts and missed hosts within a frozen redshift window. That score is ours; Hazlett et al.'s Figure 6 is a final-snapshot overlay.

**Stage 2: the UV background.**
- **Common post-onset input.** All arms, model H included, use one forward stellar module (Rule-S's mass draw with Schaerer 2002's emission, ST6), one radiation step (S-U1 to S-U4) and one Pop II module. Stars shine only from their own birth times; draft 5's backdated survivor light is not used (§1.5).
- **Feedback changes onset too.** When the field changes, onset is recomputed as well as light, under S-R7, for each arm.
- **S1's measured gas already responded to the simulation's own field.** Either a causal model updates that gas under the changed field, including how the flux itself responds, or the calculation is labelled a **fixed-history sensitivity**. Re-evolving the thermochemistry with Rule A under the new J while keeping the measured flux stays a sensitivity for S1f and S1, unless the flux's response is modelled or its invariance justified.
- **What is scored.** A difference between the arms' backgrounds measures sensitivity, not accuracy. Improved prediction is shown only by each arm's error against the simulation's own LW and ionizing history, paired across arms, with shared uncertainties and the targets note's dependency flags. The Pop III window, the redshifts where Pop III supplies a stated share of the LW output, is fixed before scoring from the reference alone.
- **Reach:** observational UV and reionization targets wait for the general form. Renaissance's absolute LW level is dependent for model H wherever its Renaissance-fitted Pop II or an imposed history enters (targets note).

**Held-out data, as the targets note sets it** (0a7c095 §§2.4–2.5, HP5).
- **HP5, Renaissance's Pop III onset (group REN):** a conditional comparison under the forecast protocol and common external histories; for model H, a test of the AEOS rule's transfer. Hazlett et al. warn of poor resolution below about 2 × 10⁶ M☉. Completeness by region, ancestry, cadence and usable 20 pc support is frozen before any outcome is seen; a host whose earlier progenitors are unresolved counts as unknown; missing support is reported apart from disagreement; without support in minihaloes, no decisive minihalo test is claimed. HP5 needs data access and a first-birth clock.
- **AEOS (HP4, CV1b):** fit quality only for model H, still tests for S0, S1f and S1.
- **HP1:** outside model H's scoring, since Kulkarni et al.'s Eq. 1 was fitted to those simulations.
- **Streaming:** zero until the chosen Renaissance runs are verified. Streaming is tested on HP1's 30 km/s row, HP2 to 2σ_rms and ST2a, where model H's streaming dependence is only Kulkarni et al.'s; model H is not compared on HP1.

**What a score can and cannot show: the role of converging flow.** Both Renaissance and AEOS create star particles only where, among other conditions, the gas flow converges (Dots, 15c159d item 3, citing Renaissance and AEOS §II.1.2). Rule-S's release test also asks that gas stay contracting. So [inference]:
- a good Stage 1 score by S1 or S1f shows that measured inflow **reproduces those simulations' onset**, which their own star-creation rule partly enforces. It does not show that inflow is the physical cause of collapse;
- a gain of S0 over model H shows that an effective scale can come from modelled gas history in agreement with those simulations, under the same caveat.

**When a gain counts as evidence for inflow's physical role.** The targets note's rule (0a7c095 §2.6) is adopted. All four must hold:
1. **Endpoint:** set by the gas's own state, or by resolved collapse well past any creation criterion, not by a star-particle or sink rule that tests convergence;
2. **Isolated flux:** by S1f's matched controls, or by strata of halo mass, spin, dispersion, LW and redshift;
3. **Held out,** under the forecast protocol;
4. **Not chosen on the target:** the inflow summaries were not selected on it (K10).

The sources that can meet it are listed there: chiefly CL2b, through the 3D plan's P1a, whose flux features are frozen: it tests **net and gross inward shell flux together**, before the crossing, as a gain above the plan's full baseline including density, shape and tides, improves the forecast of tracer recovery, by strict majority, into an assessable 400 K labelled core at sampled dumps by z = 16. E1 (the 500 K cuts) and E2 (retention, secondary) are separate endpoints with their own protocols; P1a tests recovery of cooled gas by a horizon, not E2 as a whole, seeds or births, and it cannot observe E3. P1a is therefore distinct from S1f, which compares **inward supply alone** on onset; both are kept, and neither stands in for the other. Others: HP1 and HP2 if those simulations' gas can be read at apertures; CL1, limited to a check of the inner supply; CL4 and ST4 only if S2b is declined; ST2a(i), the raw gas-node counts, **conditional on the paper being shown to give that statistic at stated times**, with no credit until then. HP5, HP4, CV1a, CV1b and CV3's Renaissance part give agreement with a converging-flow recipe, not inflow evidence. Rule-S's own release test also asks that gas keep contracting, so agreement between it and those simulations may partly reflect a shared criterion [inference].

**A direct test, proposed by the targets note for Peter** (0a7c095 §2.6): paired reruns of the 3D main run's set-up that change the supply through the aperture after a chosen time, **with consistent momentum, energy and chemistry at the boundary**, checking whether the cooled label, E1 and E2 move as Rule-S predicts. Changing mass flux alone is a sensitivity calculation, not an intervention. It would be new runs on yixin, new work under the requested-change procedure, for Peter's decision.

**What the outcomes would show,** each judged as a gain, a precise shortfall or inconclusive (§5.5), and each under the caveat above:
- **S0 beats H:** a better forecast of the simulation's onset from gas history. On its own this does not show that an effective halo-mass scale emerges; that needs the mass-conditioned occupation curve (§5.2) or the §5.7 diagnostic, shown separately.
- **S1f beats S0:** the measured flux improves the forecast of the simulation's onset; evidence for inflow only under the four-part rule above.
- **S1 beats S1f:** J and dispersion add to it, credited to the two jointly.
- **S1 beats S0, with S1f not run or not better:** credited to the bundle only.
- **S0 ties S1:** not evidence that the modelled history suffices; a tie inside the equivalence bound only says the measured record added nothing detectable on that sample.

**What S1 needs** [inference]. S1 and S1f need the aperture record for every scored host, so only a 3D simulation's own data can supply it: the STG-04 run, or AEOS or Renaissance outputs if their gas can be read at the aperture. Trees alone carry S0's information. Which data can feed S1 is open (§9).

### 5.7 Hazlett's 2.25 as a diagnostic, not a target (*from the outside analysis*)

**Why a fitted mass scale moves with scatter alone** [the analysis's calculation; I checked the algebra and numbers]. Take a cumulative halo abundance N(> M) ∝ M^(−β) at one epoch, and a threshold whose logarithm scatters normally with σ dex, independent of halo properties. Averaging the host count over the threshold gives

  N_scatter / N_sharp = exp[½ (β ln 10 σ)²],  M_adjusted / M_sharp = exp[½ β (ln 10 σ)²],

the second being the shift in the median threshold that restores the sharp threshold's count.

| β | Count multiplier at σ = 0.4 | Compensating mass shift |
|---|---|---|
| 1.0 | 1.53 | 1.53 |
| 1.5 | 2.60 | 1.89 |
| 2.0 | 5.46 | 2.34 |

**What it does and does not show** [inference].
- The steepness of the halo abundance alone can produce a shift of the size of Hazlett et al.'s 2.25. So reproducing 2.25 is **weak evidence** for any particular gas mechanism.
- It is not a derivation of their calibration. Their comparison is between the unmodified and modified thresholds, both with scatter, on merger trees, with survival and timing; this one is scatter against a sharp threshold at one epoch. For the same reason, reading their threefold excess at z > 17 as scatter alone (which would imply β ≈ 1.6 and a shift ≈ 2.0) is only an order-of-magnitude check.
- Hazlett et al.'s resolution warning (§5.6) limits the mass range over which any slope can be read.

**The test** (*proposal*). Predict first-host histories with Rule-S (S0, and S1f and S1 where their records exist), then fit a Hazlett-shaped threshold, with inherited scatter, to **those synthetic predictions alone**. Compare the implied normalization, redshift trend and scatter with Hazlett et al.'s, and also the residuals, persistence between snapshots and host-by-host agreement. Hold back whole trees and other environments when scoring the fitted approximation. A threshold that reproduces the counts but picks different hosts can still fail on clustering, feedback and the UV background. This uses only Rule-S's own outputs and fits nothing to a T or D target.

### 5.8 Prediction from cosmology alone (*from the outside analysis*)

§5.6 is conditional: S1f and S1 are given the test simulation's own measured inflow. The claim in Peter's agenda, prediction from cosmological initial conditions, needs the gas histories themselves to come from the model. So two experiments are kept apart in every figure and statement:
- **Conditional (§5.6):** histories measured in the test simulation are available at each forecast time.
- **Cosmological:** only the cosmological fields and the learned model of gas histories are available. Supply histories are drawn from their conditional distribution given the separate baryon and dark matter fields, streaming, tides and assembly (route A, K6), with their correlations over time and between neighbouring candidates kept. Rule-S is applied to each drawn history and the results averaged. This arm is the targets note's M-SB.

**How the cosmological arm is compared** (*proposal*, after Dots 9de3dfe item 3).
- M-SB takes **only generated histories**: no measured test tree, aperture record or external history enters any cosmology-only forecast (targets note 0a7c095 §2.5).
- M-SB is compared with model H and S0 **from identical cosmological information**, with their trees, external histories and forcing also generated from the model, never measured.
- The generated histories are also scored directly against measured ones, for example by a proper score of the predicted distribution of supply at each forecast time. These are **development checks**, on CL2a and the reduced model's development histories (targets note §2.5), not tests.
- S1f − S0, from the conditional comparison, does **not** measure what M-SB misses: even a perfect predictive distribution can lose to a measured realization. The two comparisons answer different questions and are reported apart.

**Average over histories, not over inflow** [inference]. The release test and the conversion hazard are nonlinear in the supply. Applying them to the mean inflow can erase the rare bursts that decide collapse, so Rule-S is always integrated over the distribution of histories (§2.2). Deliberately over- or underdense regions carry selection weights, and the missing population is propagated, since a convenient volume is not a cosmic average.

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

IDs and roles are those of the validation targets note, draft 7 (0a7c095): C calibration, T independent test, D dependent test (shown, not credited), I input, R reported only.

| Scale | Quantities | Parts tested | Targets and their roles (under S2b) |
|---|---|---|---|
| Individual cloud | cooling, collapse time, retention, accretion | conversion; delivery and growth | CL1 (T), CL2b (T, its specified endpoints), CL5 (T); CL2a (C for K6 and K10 only); CL3 (R, a regression); CL4 (I) |
| Stellar system | stellar mass, multiplicity, lifetime, UV output | growth's stop; births; emission | ST2a (T), ST5 (T, one-sided, general form); ST1 (C for K1, conditional); ST2b (D); ST3 (R); ST4 and ST6 (I) |
| Halo population | occupation, effective threshold, width | the averaged law (§5) | HP1, HP2 (T to 2σ_rms streaming, R above), HP3, HP4 (all T); HP5 (T as a conditional comparison, needs data access) |
| Cosmological volume | star formation rate density, UV emissivity | the law with the population model | CV1a, CV1b, CV3, CV5 (T); CV4b (D); CV2, CV4a, CV6 (R) |
| Reionization | ionized fraction, optical depth, thermal history | emission and the radiation step | RE1 to RE5 (T); RE6 (a bound) |
| Later Universe | galaxy statistics, Lyα forest | regimes outside the first implementation | LU3, LU4 (T); LU1a (C for K7, a proposal); LU1b (D); LU2 (C for K8, a proposal) |

Rows that share observations or a simulation count once (targets note §3.7): **H** (CL4, ST4 and ST2b's mass mapping), **H26** (ST2a, ST2b, one suite, grouped for any joint credit), **SW** (ST3, HP3, CV1a), **AEOS** (HP4, CV1b), **REN** (HP5, CV3's Renaissance part), **IH** (RE1 to RE3), **F** (RE4, LU3, LU4, with forest assumptions shared with LU2 flagged) and **UV-HST** (LU1a, LU1b, CV4b). Under S2b the 21 T rows form 15 accounting groups.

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
| Summary selection s(H) (§2.2) | K10, fitted on development records only, shared with the population model's surrogate summaries | CL2a and the reduced model's development histories | no T or D target may enter the selection |
| Forward birth hazard and forward surrogate (§1.2 step 3, §3.3) | K12: not built in the first implementation, where K1 stands for diagnostics; once built it replaces K1 in the coupled loop under K1's data conditions; K1 and K12 never fitted to the same data | ST1, under K1's conditions | ST1 |
| Delivery closure, aperture to stars (§3.2, §2.4) | K13, structural variant, not fitted; open if a parameter is ever fitted, never on CL1 or another T or D target | — | — |
| Horizon τ; gas-seeded centre; no-anticipation tests and ledger tolerances (§3.1, §2.4, §1.4) | fixed definitions and method checks, frozen before use; the centre's two seeds compared on CL2a only | CL2a for the centre check | CL2b keeps its endpoints |
| Route B barriers, if the shared candidate criterion uses them (§2.3) | K11, imported in form (Shen et al. 2006) with sensitivity; open if ever fitted | — | — |
| Enriched star formation efficiency (general form) | K7, *proposal*, needs Peter's approval, with its fixed inputs declared | LU1a | LU1a; LU1b and CV4b dependent |
| Ionizing escape (general form) | K8, *proposal*, needs Peter's approval, with its fixed inputs declared | LU2 | LU2 |
| X-ray heating (general form) | K9, open | none; RE6 is a bound | — |

**Scope of cosmological calibration.** In the first implementation no occupation curve, crossing mass, host count or cosmological-volume, reionization or later-Universe datum calibrates anything. In the general form, K7 and K8 are the only proposed exceptions, each at its own scale and never on occupation. If Peter admits them, this exclusion applies to the first implementation only; if he declines them, LU1a and LU2 become tests. CV5 is then the held-out test of K7.

**Rows the targets note now holds for this draft's components** (0a7c095 §2.1, §2.5): K12 and K13, the unnumbered rows above, and the arm S1f. **Still to add there:** the two-site test (§1.4). The comparison models' roles are its §2.4–§2.5: model H imported and frozen, AEOS (HP4, CV1b) fit quality only for H, HP1 outside H's scoring, HP5 (group REN) a conditional-transfer test. Until a component has a row, it is run only as a sensitivity or structural variant, never fitted.

**Held back from selection.** No law, closure or summary is selected on CL2b or on HP1 to HP4. Anything fitted from the 3D run uses CL2a only. Plan draft 11's P1 tests incremental prediction on its own horizon and endpoint (§5.5).

**The targets note governs.** Where a later draft of it differs from this section, this section is updated to match, and nothing is fitted to a target it holds back.

### 7.3 Tracing a disagreement

When a prediction disagrees with evidence, the order of questions is:
1. **Is the comparison like for like?** Same definitions (S-O for occupation), same selection and cuts, same epoch and field, and the same uncertainty and censoring treatment.
2. **Does it survive the structural variants of §6?** If one variant removes it, that structural choice is the first suspect.
3. **Which scale first shows it?** This suggests where to look, not the cause. A disagreement at the individual-cloud scale points first to conversion or delivery. One that first appears at the halo-population scale, with cloud-scale tests passing, points first to the gas histories. One that first appears in emissivity points first to births, emission or the radiation step.
4. **Isolate one part at a time** with the others held at their calibrated forms, before assigning cause.
5. **Only then change a part,** recalibrate it on its designated data, and rerun every independent test. A test whose result shaped the change is reported afterwards as a diagnostic, and a fresh test is needed (targets review 7318514 item 6).

### 7.4 Why a one-epoch calibration keeps predictive power (*from the outside analysis*)

**A correct background with wrong first stars** [the analysis's calculation; I checked it]. Let Pop III supply a fraction f₁ of the escaping photons at a calibration epoch, and let Rule-S overstate that contribution by a factor a. A fit at that epoch can hide the error exactly by scaling all other sources by (1 − a f₁)/(1 − f₁). At a second epoch where the Pop III share is f₂, the same calibrated model is off by the fraction

  (a − 1)(f₂ − f₁)/(1 − f₁).

With illustrative shares f₁ = 5% and f₂ = 30% and a = 2, the other sources are scaled down by 5.26% at the first epoch, and the model overpredicts by 26.3% at the second. The shares are assumptions for illustration, not estimates.

**What follows for Rule-S** [inference].
- The leverage comes from the **change in population mix** between epochs. This is why K7 and K8, if Peter admits them, each fit **one normalization per designated calibration set** (LU1a spans z ≈ 6–7; targets note §2.3), and why a free normalization at every redshift is not allowed: it would erase the test.
- **Where the identity holds.** It needs f₁ < 1, a f₁ ≤ 1, one multiplicative error common to the Pop III contribution, and an unchanged linear mixture of sources. An integrated observable, or a feedback loop, does not in general follow this two-component identity; for those the leverage is computed with the full model.
- A precise measurement where Pop III contributes little may say less about it than a noisier one near its peak. In the analysis's local linear illustration, with 10% error on the total and 20% on the other sources, the uncertainty on a is about 4.3 at f = 0.05 and 0.57 at f = 0.30.

### 7.5 Two analyses: forward calibration, then a limited reverse update (*from the outside analysis*)

**Analysis A, forward calibration: the primary analysis.** Early gas and stellar physics θ are set by the simulation development data D_s under the roles of §7.2. Later parameters ψ (Pop II, transfer, nuisance terms) are set by approved later calibration data D_l, separately for each draw of θ, with θ's draws kept at their original weights:

  p_cut(θ, ψ | D_s, D_l) = p(θ | D_s) p(ψ | θ, D_l).

This restricts how far information flows backward during the fit; feedback still acts forward in every physical calculation (§1.2, S-R7). For each early draw it is recorded whether any acceptable fit to D_l exists, with the residuals and the physical bounds reached, so that systematic failure is shown rather than hidden by the least bad late parameters.

The cut posterior preserves the early marginal p(θ | D_s) only when each conditional p(ψ | θ, D_l) is normalized, which is required.

**Analysis B, a limited reverse update: the targets note's K14, open and not admitted; a separate proposal, needing Peter's approval to change calibration roles.** Later observations may update **one** named early quantity. The analysis's first candidate is a normalization of escaping Pop III photon yield per released site over a stated window, a reduced combination of conversion, stellar mass, spectrum and escape, never a free copy alongside those factors. Until Peter approves, no early parameter is fitted to later data, and §7.2's roles stand.

**Before any data are requested, an identifiability check on synthetic universes.** For each predicted measurement, compute its response to the early parameter (g, whitened by the measurement and model covariance) and to every allowed nuisance variation; remove the part of g that the nuisance responses can reproduce (projection P). In the linear approximation, with every response whitened by the same covariance, the information left is proportional to ‖(I − P) g‖². This is a local check only. If it vanishes, those observables cannot separate the explanations without outside information. If it survives, recovery of known parameters is checked on synthetic histories, with physics varied beyond the fitted family.

**How a reverse update would earn credit.** Only if it improves unused early and late outcomes, with fresh tests wherever a target has been spent, keeps the early calibration's forecasts, and survives changes to escape, enrichment, spectra and the missing population. If it improves late data but degrades cloud forecasts, that is compensation and is reported as such.

**The weak point** [inference, with the coordinator's check]. The ionizing emissivity is measured only near z ≈ 5 (LU2), where Pop III's share is small. The epochs where its share is large are seen through the optical depth and 21-cm signals, which stay reserved as predictions (RE1, CV6). So the identifiability check may well find that no early parameter can be moved by the approved late data. That would itself be a result worth reporting.

## 8. What this document asks of the others

- **Count design note, draft 7 (accepted).** Nothing; its shared definitions are used as they stand.
- **Population model.** Its list of measured columns (7169f4b §5.6) is adopted in §5.6, and it now also rejects S1f − S0 as a measure of what view SB lacks, so the two notes agree there. Pass every candidate, including failed releases (§2.3); fill the record's items with their status at each time (§2.4); add confinement, shape and post-seed delivery to the record or flag them unavailable with the closure named; keep lineage for counting and route labels out of the physics. It receives what §2.4 lists.
- **Validation targets.**
  - **Already held there** (0a7c095): S1f and the shared list of measured columns with the inward-only convention (§2.5); the forecast protocol and HP5's support rules (§2.5); the scoring rule for forecasts, with its Rule-S fallback (§2.4); the evidence rule (§2.6); Experiment B with generated-only inputs (§2.5); and Analysis B as K14, open and unapproved (§2.3).
  - **Still asked, as new rows or answers:** a row for the two-site test of §1.4; whether Skinner & Wise 2020's recipe also tests convergence (its §2.6 flags this); and Peter's decision on K7 and K8.
- **STG-04 3D (plan draft 11 and the preparation plan).** No Rule-S step is tested there. Its P1 result bears on §5.5, on its own horizon. Its hosts, where both a dark matter peak and a gas maximum exist, can test the gas-seeded centre of §2.4.

## 9. Open questions for Peter

1. Whether to keep draft 5's retrospective partition for the first implementation, with the limits in §3.3, or to require a forward birth closure before any build.
2. Which regimes the cross-regime test of §4.3 must cover first. The strong-LW and high-streaming H₂ case reuses the most of what exists.
3. Whether route B should share the release test as its candidate criterion (§2.3).
4. The horizon τ for conversion (§3.1), to be fixed before any test.
5. For the three-way comparison (§5.6): whether to request access to Renaissance and AEOS outputs (halo catalogues, gas at apertures, external histories and a first-birth clock), and which Renaissance regions and redshifts to use.
6. Which data can supply S1's and S1f's 3D inflow record for the scored hosts: the STG-04 run alone, or AEOS or Renaissance outputs read at the aperture.
7. Whether to build the forward surrogate of §3.3 before any coupled calculation, since draft 5's partition no longer enters the radiation loop.
8. Whether to propose the intervention run of §5.6, a new run on yixin.
9. Whether to admit Analysis B (§7.5), a reverse update of one early parameter from later data, which changes calibration roles; and if so, which parameter. The identifiability check would come first.

## Sources

Opened today (2026-12-18): accepted rule-S note draft 5 (54ae62c) and Dots' review b1fbc31; Dots' review of this note's draft 1 (76c7e64); count design note draft 7 (e0f3414), its S-F1 centre rule, and Dots' review ed57b80; STG-04 plan draft 11 (077e7f3) and Dots' review 49563f1; population model design note draft 1 (44f8d6c), §2.1 and §2.2; validation targets draft 1 (7f34208), Dots' review 7318514 and draft 2 (2054135), §§1–3, 3.7 and 7; [M12 report](../m12-primordial-cooling.md) and [cooling.py](../../experiments/m12/cooling.py) for the HD treatment; Peter's agenda of 00:13 UTC as relayed; Hazlett et al. 2026's [journal page](https://iopscience.iop.org/article/10.3847/1538-4357/ae9a78), §§3.2.1, 4 and its calibration statements, and the [arXiv abstract page](https://arxiv.org/abs/2510.11629), read 2026-12-18; Peter's reading of that paper (22:25 UTC) and the coordinator's check of it, as relayed; the outside hybrid Rule-S analysis Peter passed on (22:59 UTC), §§2, 4, 6–8, whose two calculations I rechecked, with the coordinator's check of it; its literature is not cited here, since I did not open those papers; Dots' reviews of draft 3 (15c159d), draft 5 (9de3dfe), draft 6 (a76f9ef), draft 7 (861416d), draft 8 (978fec1) and draft 9 (567940b); Hazlett et al.'s §III.3 and Eq. 7 as Dots cites them, which I did not reopen; population draft 7 (7169f4b) §5.6, validation targets draft 7 (0a7c095) §§2.4–2.6, and the 3D preparation plan draft 5 (8733695), as cited; validation targets at d7ef78b and draft 3 at 4e0f9a2, §§2.1, 2.4–2.6 and HP5, and Dots' review 9a642b0; population model draft 2 (07d17e6), §2.2. Literature is cited as it appears in draft 5 and the targets note, with their qualifications on what was checked against primary sources.
