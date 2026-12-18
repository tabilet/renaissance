# Rule-S as a general physical prescription: P(t★, M★, N★ | gas history)

**Status: draft 1, 2026-12-18. A note for Peter's reading: not a plan, not a milestone and not a result.** It answers Peter's agenda of 2026-12-18 00:13 UTC ("Renaissance — From primordial gas to cosmological observables"), section 3 and the first of its immediate efforts. The rule-S note, draft 5 (`docs/drafts/rule-s-note.md` at 54ae62c on this branch, accepted by Dots in b1fbc31), **stays the accepted record of the first implementation**; this document generalizes it and changes none of it. Nothing was computed, installed or run for this document. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Under the [AGENTS.md](../../AGENTS.md) rule that cores, protostars and sustained hydrogen-burning stars stay distinct claims, every rule-S output is conditional on rule-S.

**What it sits on.** The count design note, draft 7 (`docs/drafts/threshold-free-count-model-design.md` at e0f3414 on `claude/threshold-free-count-design`, accepted in ed57b80), whose Shared definitions section this document cites by label and does not change: events and clocks (S-E), occupation versus event history (S-O), mergers (S-M), sites and individual births (S-B), rates and denominators (S-R), radiation below and in the LW band (S-U) and the aperture's frames (S-F). Section numbers "draft 5 §…" refer to the accepted rule-S note.

**Labels.** *Result*: computed in this repository, report named. *Imported*: a published input taken as given. *Fitted*: calibrated by rule-S. *Assumption*: a choice no calculation here supports. *Proposal*: put forward for a later decision. *Inference*: my reasoning.

## Short answer

- **What Rule-S is, in general.** For one gas reservoir with physical history H up to time t, Rule-S gives the probability distribution of when its stars are born, how massive they are and how many there are: P(t★, M★, N★ | H). It is a conditional law for a marked point process of births, not a yes-or-no threshold (§1).
- **What the history contains.** Five groups, after Peter's list: gas mass, density and geometry; 3D inflow and angular momentum; temperature and chemistry; gravitational environment; radiation and enrichment history. Which summaries of H the law actually needs is a hypothesis to test, not a choice to make now (§2).
- **How it is built.** Four parts, each with its own test: whether and when a reservoir starts to form stars (conversion), how much mass reaches stars (growth), how it is split among stars (partition), and what the stars emit (emission, attached to each star). Accepted draft 5 is this law restricted to pristine, H₂-cooled gas (§3).
- **Where it applies.** The first implementation covers pristine gas cooled by H₂ inside the reduced model's domain. Atomic cooling, enriched gas and later populations change identifiable parts of the law, and each extension is named with what it would need (§4).
- **What the halo threshold becomes.** Averaging the law over the gas histories found in haloes of mass M_h gives an occupation curve. Its 50% mass is the effective threshold, and its width splits into a part from differences between gas histories at fixed halo mass and a part from the law's own randomness. A conventional threshold is the special case in which the law depends on H only through M_h, as a step (§5).
- **Uncertainty and evidence.** Parameter, structural, sampling and radiation-field uncertainties are kept apart and propagated as ensembles. Each part is calibrated only on designated data and then tested at the other scales in Peter's table, so that errors in different parts cannot quietly cancel (§6, §7).

## 1. The prescription

### 1.1 The object

Take one **reservoir** r: a body of gas that rule-S treats as a unit. In the first implementation a reservoir is a reduced-model site, a branch's first E3 event by release test (S-E3), with an ID that survives mergers (S-B2). Its **history** H_r(≤ t) is the record of its physical state and surroundings up to time t (§2).

Rule-S assigns to r a random set of births

  B_r = {(t_k, M_k) : k = 1, …, N_r},

with N_r ≥ 0. Peter's P(t★, M★, N★ | H_gas) is the law of B_r given the history. Its useful summaries are:
- **conversion:** P(N_r ≥ 1 by time t | H), the probability that the reservoir has formed its first star by t;
- **first birth time** t★,1 and the delay from the reservoir's own start (release, S-E5) to it;
- **total stellar mass** M★ = Σ M_k at the end of growth, and its split;
- **multiplicity** N★ = N_r, counted as survivors at the end of growth (draft 5 §4.1);
- **each birth time** t_k, which enters the birth rate through the reservoir's own clock (S-B5, S-R4).

The joint law matters, not only the marginals: feedback depends on when stars of a given mass are born, so mass and timing must come from the same draw.

### 1.2 Causality

The law is conditional on the history **up to each time**, not on the whole history at once. The supply that reaches a protostar after its seed forms is part of H, and that supply is itself changed by the protostar's feedback and by light from other sources. So Rule-S is written as a set of rates and maps that read H causally:

1. a **conversion hazard** λ_c(t | H_≤t): the probability per unit time that the reservoir forms its seed (E4, S-E4), given that it has not yet;
2. a **growth map** from the supply history after the seed, H_[t_s, t], to the stellar mass accreted and to the time growth ends;
3. a **partition law** from the grown mass and the reservoir's state to N and the individual masses and birth times;
4. **emission** attached to each star by its mass and composition.

Integrated over the history, these give P(t★, M★, N★ | H). Because H includes the radiation field from other reservoirs, Rule-S sits inside the loop: timing bounds hold only for a fixed field, and with feedback every scenario is solved forward again for each consistent emissivity history (S-R7).

### 1.3 Stochastic and deterministic parts

Some of the law's spread is physical randomness given H (for example how a disk fragments), and some is ignorance about H (for example the profile a one-zone model does not carry). The two are kept apart, because only the first belongs in the prediction: the second is model uncertainty (§6). In the first implementation, conversion and growth are deterministic given the reduced-model state, and the only drawn quantities are the partition's N₀ and shares (draft 5 §4.1); p_star is set to 1 by assumption (draft 5 §2.5).

## 2. The gas history H_gas

### 2.1 Five groups of variables

| Group (Peter's list) | Variables | First implementation carries | 3D run measures (plan draft 9) | Missing now |
|---|---|---|---|---|
| Gas mass, density and geometry | reservoir mass M, radius R, density n_H, profile and shape | M, R, n_H in M13's one-zone sphere; profile imposed in M17 and M20 | aperture mass and density within r_a = 20 pc (S-F1) | profile, shape and substructure in the reduced model |
| 3D inflow and angular momentum | supply rate Ṁ_in(t), edge speed, spin J, anisotropy of inflow | supply rate and J in M13; edge speed from the aperture fit (S-F4) | boundary flux relative to the moving centre (S-F3), J and residual dispersion (S-F2) | direction and filamentary geometry of inflow in the reduced model |
| Temperature and chemistry | T, x_e, x_H₂, later HD, metals, dust | M12's primordial network; HD only as a fixed-ratio sensitivity, excluded from evolved runs [result, M12] | temperature, density and x_H₂ for E1, the cooled label and E2 (S-E1, S-E2) | evolved HD; metals; dust |
| Gravitational environment | host potential and force, surface pressure, tides, streaming v_bc | M13's host force and surface pressure until release (draft 5 §2.2) | host potential, tides and v_bc per run | tides in the reduced model |
| Radiation and enrichment history | J in the LW band and below it (S-U1), later ionizing radiation; metallicity Z(t) | LW band and the continuum below it, uniform field, causal (draft 5 §4.3); Z = 0, enrichment as a censoring sensitivity | none (no radiation in the run) | ionizing radiation, photoheating, metal transport |

### 2.2 Which summaries the law needs: a hypothesis

A law that depends on the full history cannot be calibrated. *Proposal:* Rule-S is written in terms of a small set of summaries s(H), and the claim that these suffice is a **hypothesis**, tested the way the design note treats its surrogate (Rule B, design note §2.5): fit on development data, then score held-out predictions against a version given more of the history. Candidate summaries, one or two per group:

- **mass and density:** reservoir mass and its ratio to the local Jeans or Bonnor–Ebert mass at release;
- **inflow:** supply rate at release and its trend over the following free-fall time;
- **angular momentum:** a spin parameter, J relative to the value that would support the reservoir;
- **thermal and chemical:** temperature and x_H₂ at release, and the cooling time over the free-fall time;
- **environment:** v_bc and the host's binding;
- **radiation and enrichment:** J_LW and the detachment rate at release; Z at release.

**Falsified if** held-out predictions improve materially when a variable outside s(H) is added; then that variable joins s(H), and the number of fitted parameters says so.

### 2.3 Where the history comes from

Peter's agenda names two ways to produce H, and Rule-S must be the same law in both:
- **A, halo-conditioned:** halo assembly histories, gas evolved along each branch in the reduced model (the count design note's route);
- **B, gas-field:** reservoirs found directly in the evolving baryon density and velocity fields and followed as gas.

With the same Rule-S applied to both, any difference in the predicted births comes from how reservoirs are identified and evolved, not from the star rule. *Proposal:* define a reservoir in B by the same release test (S-E3), applied to gas concentrations rather than to halo branches, so the site criterion is shared. Populations excluded by halo selection (draft 5 §1) are then measured in B rather than reported as unmeasured.

## 3. The four parts, from the first implementation to the general law

Each part is stated as: what it outputs, how it depends on H, its first-implementation form (accepted draft 5), its general form, and its main uncertainty.

### 3.1 Conversion: whether and when a reservoir starts to form stars

- **Output.** The conversion hazard λ_c(t | H), equivalently p_star(H) and the delay from release to seed.
- **First implementation.** The reservoir is the first E3 success by release test with LW at zero for regression (draft 5 §2.2). p_star = 1 [assumption]. Release to seed is not predicted; in the one chained example it is about 5.83 Myr, illustrative and conditional on M13's release and M17's imposed sphere (draft 5 §2.6), and it is not applied to every branch (S-E5).
- **General form.** The release test keeps its structure: switch off supply and external forces and ask whether the gas stays cold, bound and contracting for ∫dt/t_ff ≥ 0.25. What changes between regimes is the meaning of "cold". *Proposal:* replace E1's fixed cuts (n_H ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴, S-E1), which are specific to H₂ cooling, by a regime-specific condition: the gas is in the cooling regime of its coolant (cooling time shorter than free-fall time at its density) and below a temperature set by that coolant. For H₂ this reproduces S-E1 in spirit, though S-E1 itself stays the definition for the first implementation. The delay from release to seed is then the time the released gas takes to reach the seed criterion, computed by the same reduced model carried past its present domain end (draft 5 §3.1 items 1–2).
- **Main uncertainty.** Whether E3 gas forms a star at all (P(star | E3), deferred until paired histories exist, draft 5 §2.5), and the profile the one-zone model does not carry.

### 3.2 Growth: how much mass reaches stars

- **Output.** The total stellar mass at the end of growth and the time growth ends.
- **First implementation.** Three routes, none tested: lookup on the M20 grid (S2a), Hirano et al. 2015's mass against infall rate on the H₂ branch (S2b), or a new reduced closure (S2c); a disk ledger dM_disk/dt = Ṁ_in − Ṁ_* − Ṁ_loss with a finite drain tolerance; an imported feedback stop (draft 5 §3.2).
- **General form.** M★ = ∫ Ṁ_* dt from seed to stop, with Ṁ_in read from H after the seed, and a **stop law** set by the radiation the growing system makes and receives. The stop is a function of the accreting star's own output (local, S-U4) and of the reservoir's state, not a fixed mass. For gas that cools further (HD, metals, dust) the supply rate at a given density falls, roughly with the sound speed cubed [inference, from the standard scaling Ṁ ~ c_s³/G], which is one route by which the law's mass scale moves with composition.
- **Main uncertainty.** The supply after release (draft 5 §3.1 item 3) and the stop law; a mismatch at the end tests both together.

### 3.3 Partition: how the mass is split among stars

- **Output.** N and the individual masses, with each survivor's birth time.
- **First implementation.** N₀ = 1 + Poisson(f_frag), Dirichlet shares, a floor at the site's seed mass with one-pass, mass-conserving redistribution and a fallback to the largest share; f_frag proposed for fitting; births are those of end-of-growth survivors (draft 5 §4.1). Dots checked the sampled table (b1fbc31 item 2) and noted that the post-floor test must be conditioned on the ratio of total mass to seed mass and run across several ratios, since at a ratio of 1.5 the floor forces one star and cannot discriminate.
- **General form.** f_frag becomes a function of the reservoir's summaries, f_frag(s(H)), and the share law may change with composition. Cooling by metals or dust at high density is expected to raise fragmentation and lower typical masses [inference; the literature value of the critical metallicity is to be imported and checked, not assumed here]. The law's output then moves continuously from the few massive stars of pristine gas toward an initial mass function for enriched gas.
- **Main uncertainty.** Final multiplicity is not well measured even in simulations (draft 5 §4.1, What it rests on), and Hirano, Sakai & Umeda 2026 report halo-to-halo scatter that a single law per halo may not capture.

### 3.4 Emission, attached to each star

- **Output.** Lifetime and time-resolved output in the LW band and below it (S-U1), later ionizing photons, and the end of each star's life (its own shutdown, S-U4), and its metal yield once enrichment is followed.
- **First implementation.** Schaerer 2002 Tables 4 and 5 for lifetimes and time-averaged rates, a blackbody template at Table 3's zero-age effective temperature normalized to the LW photon rate, escape applied once to intrinsic rates, a constant emission box as a labelled approximation (draft 5 §4.2, S-U2).
- **General form.** Tables indexed by mass and metallicity, with time-resolved rather than time-averaged output where feedback timing matters. Not part of P(t★, M★, N★ | H) itself, but carried by every star so that the population and radiation steps can use it.

## 4. Where it applies: cloud scales, epochs and regimes

### 4.1 The first implementation's domain

Pristine gas cooled by H₂, inside the reduced model's domain: M12's chemistry and M13's one-zone dynamics up to n_H = 10⁴ cm⁻³, radiation in the LW band and below it, no metals (draft 5 §0.2). In cloud scale, the one chained example is M13's focused end state, 19,000 M☉ within 2.40 pc at 345 K [result, M13's end state as carried into [M17](../m17-envelope-to-seed.md)]; reservoirs are the gas that passes the release test in that model, from its starting states to that domain end. In epoch, the claimed count stops where the censoring fraction over the roster A exceeds a value fixed before scoring (S-R5; draft 5 §4.4), a reporting convention, not a completeness claim. No redshift reach is claimed in advance.

### 4.2 Regimes, and which part of the law each changes

| Regime | What changes in H | Parts of the law that change | What the project has | Status |
|---|---|---|---|---|
| Pristine, H₂ cooling (first implementation) | — | — | M12–M21 chain; draft 5 | accepted design, unbuilt |
| Pristine, H₂ under a strong LW or detachment field, or high streaming | radiation and environment groups; collapse delayed to larger reservoirs | conversion (later, larger releases); growth (higher supply) | irradiated release test as a separate experiment (design note §2.2) | designed, not run |
| Pristine, HD cooling (gas that was once ionized) | chemistry; colder floor | conversion cuts; growth (lower supply); partition | HD as a fixed-ratio sensitivity only [M12] | missing |
| Atomic cooling (virial temperatures above about 10⁴ K) | chemistry and mass groups | conversion: a new "cold" criterion; growth: much higher supply | none; such branches are censored (design note §5 item 8) | missing; emits, so it enters the missing-emissivity sensitivity (draft 5 §4.4) |
| Enriched gas | Z(t) and dust | conversion (metal-line cooling); partition (more fragments); emission (Z > 0 tables) | none; enrichment only as a censoring sensitivity | missing |
| Later populations, continuous star formation | reservoirs that keep forming stars over many free-fall times | the point process becomes a birth intensity per unit gas mass and time; generations set by enrichment (S-B4) | none | outside the first implementation |
| Photoheated or ionized gas (reionization era) | radiation group: ionizing field, heating | conversion suppressed below a filtering scale; growth | none; ionizing radiation not propagated (S-U1) | missing |

### 4.3 What stays the same across regimes

Three things are meant to hold in every regime, because they are what makes the prescription one law rather than a list of recipes:
1. **The release test's structure** (switch off supply and external forces; ask whether the gas stays cold, bound and contracting), with the coolant-specific meaning of "cold" (§3.1).
2. **The causal conditioning** of §1.2 and the accounting rules: reservoirs and stars keep IDs (S-B2, S-B3), generations are set by enrichment (S-B4), and every delay is named by its two ends (S-E5).
3. **The separation of outputs:** site events, individual births, first births in ancestries and stellar mass formed (S-R3, S-R4, S-B1).

**Falsified as one law if** a regime can be fitted only by changing the release test's structure itself, not its coolant-specific inputs; then Rule-S is a family of regime rules, and the document must say where they join.

## 5. How an effective halo-mass threshold and its scatter come out

### 5.1 From the law to an occupation curve

For haloes of mass M_h at fixed redshift z, LW intensity J and streaming v_bc, the predicted fraction holding a state is the law averaged over the gas histories those haloes contain:

  f(M_h) = E_H[ P(state | H) | M_h, z, J, v_bc ].

The state is one of the three S-O quantities, kept apart: current occupation at the snapshot (S-O1), cumulative ancestry of a first event (S-O2), or a first event in a recent window (S-O3). For births, "state" is first birth in an ancestry (S-B1). The **effective threshold** M₅₀ is where f crosses 0.5, with the 25% and 75% crossings and the full curve reported, and absent or multiple crossings reported as such (draft 5 §1). Where current occupation is unknown for some hosts (after UV onset, or when the state leaves the model's domain), Dots' bound applies: with Y current positives and U unknowns among N hosts, the fraction lies between Y/N and (Y + U)/N, and a crossing not supported by both ends is flagged (b1fbc31 item 1).

### 5.2 Where the scatter comes from

The width of the curve has two sources, separable by the law of total variance [inference, standard]:

  Var(outcome | M_h) = E_H[ Var(outcome | H) | M_h ] + Var_H( E[outcome | H] | M_h ).

- The **first term** is the law's own randomness given the history (§1.3).
- The **second term** is how much gas histories differ between haloes of the same mass: assembly, inflow and angular momentum, environment.

Both are measurable in the model: the first by drawing the law repeatedly for fixed histories, the second by evaluating its mean across the histories at fixed M_h. Their sum is compared with the published width, for example Kulkarni et al. 2021's 25–75% span of about 0.2–0.3 dex (draft 5 §5.1, from the repository's literature check).

### 5.3 What the conventional threshold is in this language

A threshold model is the special case P(state | H) = Θ(M_h − M_crit(z, J, v_bc)), with any scatter added by hand. Rule-S makes three predictions the threshold cannot:
1. **The threshold moves with J and v_bc** through conversion and growth, without refitting per simulation; the comparison is made first where Kulkarni et al.'s fit holds (draft 5 §4.3).
2. **The width is a prediction**, split as in §5.2.
3. **At fixed M_h, the outcome still depends on the gas history.** Whether inflow adds predictive information beyond halo mass is the 3D run's question (the plan's P1, design note §4 item V3); a positive answer there is direct evidence against the threshold's premise.

**Falsified if** the averaged law matches published occupation only after tuning that plays the threshold's role, or if a threshold model predicts held-out occupation better (draft 5 §1).

## 6. Uncertainties, kept apart and propagated

| Kind | Examples | How it is carried |
|---|---|---|
| Parameter | f_frag (fitted); t_drain, escape fraction, drain tolerance (assumed) | ensembles over stated ranges; fitted values only from designated calibration data |
| Structural | one-zone versus resolved profile; S2a, S2b or S2c; feedback stop law; blackbody versus model atmospheres; Lyα screening versus line transfer | each alternative run as a labelled variant; disagreement between variants reported, not averaged away |
| Sampling and timing | the design note's timing budget (§2.2 there); release to seed; first birth to UV onset | carried as assignments and scenario ranges (design note §3.3); delays named by their ends (S-E5) |
| Radiation-field conditioning | every timing bound holds for a fixed field | solved forward again for each consistent emissivity history, including missing-emissivity histories (S-R7; draft 5 §4.4) |
| Missing populations | atomic cooling, enriched gas, later populations | reported as missing, with their emissivity varied in the loop (draft 5 §4.4) |

The law's predictions are reported as distributions with these sources separate, so that a disagreement with evidence can be traced to one kind before anything is changed.

## 7. Calibration, independent tests and tracing a disagreement

### 7.1 Which scale tests which part

Following Peter's table, each scale tests specific parts of the law:

| Scale | Quantities | Parts tested | Comparison, first candidates |
|---|---|---|---|
| Individual cloud | cooling, collapse time, retention, accretion | conversion; growth's supply | M12–M21 [results]; published single-cloud simulations with matched starting states |
| Stellar system | stellar mass, multiplicity, lifetime, UV output | growth's stop; partition; emission | Hirano et al. 2014, 2015; Sugimura et al. 2023; Schaerer 2002 (draft 5 §3.2, §4.1, §4.2) |
| Halo population | occupation, effective cooling mass, scatter | the averaged law (§5) | Kulkarni et al. 2021 at their snapshot cuts; AEOS and Renaissance through Hazlett et al. 2025, on data not used to calibrate Hazlett's fit |
| Cosmological volume | star-formation rate density, UV emissivity | the law with the population model | to be set by the validation-targets work |
| Reionization | ionized fraction, optical depth, thermal history | emission and the radiation step | to be set by the validation-targets work |
| Later Universe | galaxy statistics, Lyα forest transmission | regimes outside the first implementation | outside the first implementation |

### 7.2 Calibration kept apart from testing

*Proposal*, following Peter's section 5: each fitted or tuned quantity is assigned, before any comparison, to one designated calibration set at one scale; every other comparison is an independent test. In the first implementation only f_frag is fitted, on multiplicity and largest-share data at the stellar-system scale, conditioned on the ratio of total mass to seed mass (§3.3). Occupation and cosmological quantities are then tests, never calibration. The designated sets come from the validation-targets work now starting; this document asks only that each Rule-S parameter be listed there with its one calibration set.

### 7.3 Tracing a disagreement

When a prediction disagrees with evidence, the order of questions is:
1. **Is the comparison like for like?** Same definitions (S-O for occupation), same selection, same epoch and field.
2. **Does the disagreement survive the structural variants of §6?** If one variant removes it, the structural choice is the suspect.
3. **Which scale first shows it?** A disagreement already present at the individual-cloud scale points to conversion or growth; one that first appears at the halo-population scale with cloud-scale tests passing points to the gas histories (the population model) rather than to Rule-S; one that first appears in emissivity points to partition, emission or the radiation step.
4. **Only then change a part**, recalibrate it on its designated set, and rerun every independent test.

## 8. What this document asks of the others

- **Count design note, draft 7 (accepted).** Nothing. This document uses its shared definitions as they stand.
- **Analytical population model (starting now).** It supplies H for each reservoir, by route A first, with the summaries of §2.2 where it can; it receives births, masses, IDs and emission per star (S-B3).
- **Validation targets (starting now).** A designated calibration set for each Rule-S parameter (§7.2), and independent targets at each scale of §7.1.
- **STG-04 3D comparison (plan draft 9).** No rule-S step is tested there; its P1 result bears on §5.3 item 3.

## 9. Open questions for Peter

1. Whether the regime-specific release test of §3.1 is the right way to keep one law across cooling regimes, or whether each regime should have its own site criterion.
2. Whether the summaries of §2.2 are the right starting set for the sufficiency test.
3. Which extension to plan first after the H₂ implementation: the irradiated and high-streaming H₂ case, HD, atomic cooling or enriched gas. The irradiated case reuses the most of what exists (§4.2).
4. Whether route B (gas-field reservoirs) should share the release test as its reservoir criterion (§2.3).

## Sources

Opened today (2026-12-18): accepted rule-S note draft 5 (54ae62c) and Dots' review b1fbc31; count design note draft 7 (e0f3414) and Dots' review ed57b80; [M12 report](../m12-primordial-cooling.md) and [cooling.py](../../experiments/m12/cooling.py) for the HD treatment; Peter's agenda of 00:13 UTC as relayed. All literature is cited as it appears in draft 5, with draft 5's qualifications on what was checked against primary sources.
