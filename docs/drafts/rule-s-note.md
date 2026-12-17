# Rule-S: from collapse sites to stars and their UV light, in place of a halo-mass threshold

**Status: draft 3, 2026-12-17. A note for Peter's reading: not a plan, not a milestone and not a result.** Draft 1 was af3cc28 and draft 2 b62b5f5. This draft answers Dots' review of draft 2 (40f62ef) and is organized around the objective Peter set out through Dots (cc8afb7). Nothing was computed for it. Rule-S is a proposed *assumption* that turns counted collapse sites into stars and UV light. Under the [AGENTS.md](../../AGENTS.md) rule that cores, protostars and sustained hydrogen-burning stars stay distinct claims, every rule-S output is conditional on it. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision.

**What it sits on.** The count design note, draft 5 (`docs/drafts/threshold-free-count-model-design.md` at 0285f78 on `claude/threshold-free-count-design`, the frozen reference, first committed as 7c2eb9b; it answers Dots' draft-4 review bedc7ec), and the STG-04 3D run plan, draft 7 (`docs/drafts/stg04-3d-minimal-run-plan.md` at 56abf34 on `claude/stg04-3d-minimal`, whose text is that of 28654b8, first committed as d4872bc; it answers Dots' draft-6 review 4088524). All three drafts were revised together after Peter's 17:25 UTC decisions. §7 says where they meet.

**Labels.** *Result* means a number this repository computed, with the report named. *Imported* means a published input the project would take as given. *Fitted* means a number rule-S would calibrate. *Assumption* means a choice rule-S makes that no calculation here supports. *Proposal* means a choice this note puts forward for a later decision. *Inference* means my reasoning, not a published or measured result. Literature claims come from the repository's own reports ([literature check](../literature/first-stars-vs-halo-models.md), [M21](../m21-supply-clock.md), the design note) unless a source is listed as opened today; Dots' checks of primary sources in 40f62ef are cited as such.

## Short answer

- **The objective.** Replace a prescribed minimum halo mass for star formation with a prediction from the physical history of the gas. Starting from a large-scale cosmological model, predict where and when gas forms stars, how much stellar mass forms, and how the first stars build a UV background that changes later generations (§0).
- **The test of success.** At fixed redshift, radiation field and streaming velocity, the fraction of haloes hosting a stated gas or stellar state, as a function of halo mass, should show an effective mass scale and spread that come *out* of the calculation, and that match held-out simulations at least as well as a conventional threshold model does (§1).
- **Where rule-S sits.** The count model carries cosmology to a candidate site (E3, persistent collapse by release test). Rule-S carries a site to stars and stars to emissivity. The UV background then needs escape, propagation and feedback into later collapse, which closes the loop (§0, §4).
- **The central open question.** The link from E3 to the protostar's supply is only partly built: the project carried M13 end states into imposed spherical clouds (M17, M20), but not the gas's structure, its continuing supply or the delay from E3 to a seed for any branch of a tree. Rule-S makes this link its first research question, not an assumed step (§3).
- **What changed from draft 2.** The objective now leads; the long-term framework and the first H₂ implementation are separate (§0.2); the emergent-threshold test is defined (§1); the timeline separates release, confirmation, seed, birth, end of growth and UV onset (§2); Dots' merger rule and censoring corrections are carried through (§2.4); stellar lifetimes come from Schaerer 2002 Tables 4 and 5 (§4.2); the M13 timing is corrected to 0.92 Myr after cutoff (§2.3); scope statements are narrowed (§5).

## 0. The objective and how the pieces divide the work

### 0.1 Four links from cosmology to the UV background

1. **From cosmology to gas supply** (count model). Follow correlated dark matter and baryon fields, halo assembly, gas inflow, compression, and thermal and chemical histories. Halo mass helps set the potential and stays a comparison variable. The 3D run (plan draft 7) tests whether inflow geometry adds predictive information beyond density, tides and halo properties at equal follow-up cost.
2. **From gas to a candidate site** (count model, Rule A). Cooling (E1), retention (E2) and persistent collapse (E3) are judged separately. E3 is a reduced-model release experiment (design note §2.2). Its first success defines a candidate site. **The first deliverable stays the site-event rate.**
3. **From sites to stars** (rule-S, §3 and §4). The probability and delay of forming stars, the supply that reaches protostars, the stellar mass distribution and the feedback that ends growth. Three outputs stay distinct throughout: site events per comoving volume and redshift interval; stellar births per unit time; and stellar mass formed per unit time.
4. **From stars to the later UV background** (rule-S for emissivity, a radiation step for the rest, §4.3). Stellar masses, ages and composition give emissivity. Escape and propagation give the radiation that later gas sees, and that radiation feeds back into later cooling and collapse. Lyman–Werner (LW) suppression of H₂ is kept distinct from ionizing radiation and photoheating. An imposed background can test one part of this chain, the response of collapse to a given field. Predicting the background needs the loop closed causally.

### 0.2 The long-term framework against the first implementation

The **framework** aims to span cloud sizes and epochs. The **first implementation** covers pristine, H₂-cooled gas inside the reduced model's domain: M12's chemistry, M13's one-zone dynamics up to n_H = 10⁴ cm⁻³, LW as the only radiation, no metals. Four places where later physics must enter, each reported as a missing population until it does:

| Entry point | What enters | What the first implementation does instead | What it must report |
|---|---|---|---|
| Atomic cooling | Lyα cooling in haloes above about 10⁴ K virial temperature | censors such branches (design note §5 item 8) | censored fraction per interval, and its effect on J_LW |
| Enrichment | metals from the first supernovae | censors descendants of a host once its first star's lifetime ends (§4.4, proposal) | censored fraction, and that the rule has no metal transport |
| Later stellar populations | Pop II and enriched star formation | none | their absence from the emissivity |
| Radiation transport | escape, shadowing, ionizing photons, photoheating | a uniform LW field with a declared escape fraction and an optically thin horizon (§4.3) | sensitivity to escape and horizon |

The redshift reach and the range of cloud masses the first implementation covers are left to the tests in §1 and §4.4. This note claims neither.

## 1. Testing whether an effective threshold emerges

**The measurement.** At fixed z, J_LW and v_bc, measure the fraction of haloes hosting a stated state as a function of halo mass. Do this separately for each state: E1 (cold gas), E2, E3, a stellar birth under rule-S, and a stellar mass above a stated value. Where the fraction crosses 25%, 50% and 75%, report those three masses and how they evolve with z, J_LW and v_bc. **The effective mass scale and its spread should come out of the calculation.** A state whose fraction never crosses a level is a result too: it says that state is not ordered by halo mass in that bin.

**The comparisons**, fixed before scoring:
- matched simulations, using their own definitions reproduced first: Kulkarni, Visbal & Bryan 2021's cold-gas occupation with their thermal and density cuts (design note §3.3), and Pop III hosts in AEOS and Renaissance through Hazlett et al. 2025;
- a conventional threshold model on the same held-out data: Kulkarni et al.'s fit, and Hazlett et al.'s modified version with its 0.4 dex scatter;
- the split between training and held-out data, the score and the margin that counts as better, all frozen first, as AGENTS.md requires.

**What counts as progress.** The emergent crossings agree with matched simulations within their scatter, and do so at least as well as the threshold model on held-out data, without the threshold model's per-simulation recalibration. A separate claim, tested in the 3D run, is that an inflow predictor adds information beyond halo mass.

**What would count against it.** The crossings match only after tuning that plays the role a threshold played; or the threshold model predicts held-out occupation better.

**Kept apart.**
- **Resolution limits are not physical eligibility.** A halo below the tree's mass resolution, or a branch outside the reduced model's validity, is *unresolved*, not *ineligible*, and is reported as such.
- **Populations excluded by halo selection** are reported: gas that collapses near haloes or before a halo is bound, including supersonically induced gas objects (Chiou et al. 2019, 2021; Lake et al. 2021, 2023).
- **Occupation is not conversion.** Host statistics and occupation cannot estimate P(star | E3) (Dots, 40f62ef item 1); §2.5 says what can.

## 2. The event timeline, and S1: a site is the first E3 by release test

### 2.1 Six times, kept separate

For each branch rule-S records six times, because each has a different source and uncertainty:

1. **Release time**: the candidate time at which supply and external forces are switched off (design note §2.2).
2. **Confirmation time**: when the released gas has accumulated ∫dt/t_ff ≥ 0.25 while cold, bound and contracting. The E3 event is dated at the release time of the first success; confirmation comes later.
3. **Seed formation**: when a pressure-supported seed forms at the centre (M17–M20's support test).
4. **Stellar birth**: when rule-S counts a star. *Proposal:* the seed time, since the project has no protostar-to-star criterion (M14, S08).
5. **End of growth**: when supply ends or feedback stops accretion (S2).
6. **UV onset**: when the star's ionizing and LW output begins at the tabulated rates (S4), which may lag birth if the accreting star is swollen.

S2 starts at the seed. It cannot supply the delay from E3 to the seed; §3 treats that delay as part of the open link. The design note's timing budget (draft 5, §2.2) has four sources for E3 itself: grid spacing, unresolved candidates, event and merger order, and 3D sampling for E1 and E2. Rule-S adds two more, reported separately: the E3-to-seed delay (§3.1) and the gap from birth to UV onset (§4.2).

### 2.2 The rule

**Rule.** A branch becomes a candidate site at its first E3 event (design note draft 5, §2.2): the gas meets M13's cold cuts (n_H ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴), has negative gas-only energy and contracts continuously for ∫dt/t_ff ≥ 0.25 after supply and every external force are switched off. E1 and E2 alone do not count.

**How M13 runs the release** [checked in the code]. In [dynamics.py](../../experiments/m13/dynamics.py) the external surface pressure and host force act only while `t < release_myr` (line 138) and supply only while `t < supply_stop_myr` (line 139). [diagnostics.py](../../experiments/m13/diagnostics.py) (`_unforced`, lines 63–64) counts a row toward persistence only when `external_active` is false and supply is zero. The design note releases a copy of the branch's state at each candidate time (draft 5, §2.2); the switches after release are the same as M13's. The match is one of mechanics, for matched physics **with LW at zero** (Dots, 40f62ef item 1). It is not an identity of conventions: M13 counts exposure from the first unforced sample at which its cold, bound, contracting test holds, which can come well after the switch-off (11.41 Myr against an 8.0 Myr cutoff in `sheet_later_deadline`), while E3 releases only where E2 holds and counts from the release time. So the M13 regression checks the switches and the clock, not E3 itself (design note draft 5, §2.2). A release under a fixed incident LW intensity, with self-shielding and chemistry evolving and the clock running, is a separate, labelled irradiated experiment, and the regression stays at zero LW.

### 2.3 Regression timing, corrected

Draft 2 said the focused-supply case crossed persistence "about 4.92 Myr after cutoff". That was wrong. In M13's saved results ([binding-results.json](../../experiments/m13/binding-results.json), case `filament_supply`, read today), supply stops at 4.0 Myr and the unforced window opens at 4.0 Myr. The 0.25 t_ff criterion is reached at 4.918 Myr elapsed, **0.92 Myr after cutoff**; 0.5 t_ff at 5.764 Myr and 1.0 t_ff at 7.210 Myr. The window ends at 9.583 Myr, where M13 leaves its domain at n_H = 10⁴ cm⁻³ [result]. The [M13 report](../m13-primordial-binding.md) says "After cutoff it crossed the persistence criterion at about 4.92 Myr", which reads both ways; the saved values settle it. Design note draft 5 (§2.2) now uses the same values for its regression.

### 2.4 First events, censoring and mergers

S1 uses the design note's first-event rules as draft 5 states them (§2.2 for candidates, §3.2 for bookkeeping, §3.3 for counts), which carry the corrections from the draft-4 review (bedc7ec items 1 and 2), applied to each endpoint separately:

- **Candidates are independent.** A failed release at a later time does not clear an earlier censored candidate. With censored, failed and successful copies at t₁, t₂, t₃, the first success can still be t₁. Every unresolved earlier candidate is kept, including when no later success exists. After a success the event is certain even if its date is not.
- **Bounds.** All-early and all-late assignments are sensitivities, not per-bin bounds. A per-bin bound is taken over feasible assignments with consistent ancestry and denominators; otherwise the result is reported as scenarios.
- **A copy leaving its domain** does not stop the live branch.
- **Mergers** (the rule Peter chose): a previously cooled halo merging into a larger one contributes no new first cooling. Its descendant can count toward occupation. Cooling, retention and persistent collapse each keep their own event history. If a cooled minor joins an uncooled main, the descendant may be occupied but adds zero first events, the main is censored at the merger for that endpoint, and the competing merger is reported separately. Prior E1 alone does not settle E2 or E3. Known prior success takes precedence over unknown ancestry; otherwise unknown stays unknown. With all parents known to be at risk, at most one newly observed descendant event is counted, assigned to the continuing main, declared as the progenitor holding the largest share of the descendant's dark matter (design note draft 5 §3.2; plan draft 7 §6.1). Unresolved event and merger order is bracketed. A cohort ledger keeps starting hosts, losses and mergers.
- **For stars**, *proposal:* the same rule applies to stellar birth as a further endpoint, after E1, E2 and E3 (the 3D run applies it to E1, its cooled label and E2, plan draft 7 §6.1). A site that has already formed a star contributes no new first birth when it merges; whether the merged gas forms a second generation is outside the first implementation and is reported as a missing population.

### 2.5 From site to star: the assumption and how it could be tested

**Assumption.** Each E3 site forms at least one star, with probability p_star, after a delay t_d from E3 to the seed. The default proposal is p_star = 1. The delay is not assumed; §3 says where it would come from. No calculation here shows that an E3 core makes a star (M14).

**How P(star | E3) could be tested** (Dots, 40f62ef item 1). A star in a simulation whose gas never passed E3 tests for missed channels. E3 without a star tests conversion only with complete follow-up and a stated delay. Both need paired histories: the same gas followed through a matched release and through star formation in a star-resolving calculation. **This test is deferred** until such paired histories and a matched intervention exist. The planned 3D run cannot provide them, because it has no star formation and defers E3 (plan draft 7, scope; design note draft 5, §4).

**Falsified if**, once that test exists, a substantial fraction of matched E3 gas forms no star within the stated delay, or stars form from gas that fails E3; then p_star becomes a second fitted number, or E3 is the wrong site criterion.

## 3. The central research question: from E3 to the protostar's supply

### 3.1 What is built and what is missing

The project has already carried M13 end states into the protostellar calculations, so the link is partly built, not absent as draft 2 said:

- **M17** started from M13's focused-supply end state (19,000 M☉ within 2.40 pc, 345 K, edge speed −5.14 km/s, z 23.794) spread as a uniform homologous sphere, with a Bonnor–Ebert-like sphere as a sensitivity. The sink formed 0.243 Myr after that state [result, [M17](../m17-envelope-to-seed.md)].
- **M20** ran that cloud as its baseline and added five matched envelope alternatives from M14 ([envelopes.json](../../experiments/m14/envelopes.json)). Four had met persistence before their M13 endpoint and all four formed seeds; `turbulent_support` had not, and reached no seed by its 48-hour wall limit, which is censored, not a failure [result, [M20](../m20-sweep-map.md), [M21](../m21-supply-clock.md)]. Five states are not evidence of a pattern.

What is missing, as research questions in order:

1. **E3 confirmation to M13's domain end.** M13 carries the released gas from confirmation to n_H = 10⁴ cm⁻³; in the focused case that took 4.67 Myr after confirmation [result, §2.3]. For a branch of a tree this step needs the successful release copy run on to the domain end. Design note draft 5 already runs a successful copy on to a stated endpoint as its persistence sensitivity (§2.2); rule-S would need that run for every site, and its cost is not in §5 item 11 there.
2. **Domain end to seed.** M13 is one-zone, so M17 and M20 *impose* the radial profile and velocity field. Which imposed choices control the seed time and the supply is untested. In the one chained case, E3 confirmation to sink formation took about 4.9 Myr (4.67 + 0.243) [inference from two results]. That is a large fraction of a redshift bin, about 13 Myr for Δz = 1 at z = 20 [inference: dt/dz = 1.5 t/(1 + z) in matter domination, with t ≈ 180 Myr], so the delay cannot be dropped.
3. **Supply after release.** M17 and M20 follow an isolated cloud. A branch's own supply, switched off for the release test, continues in reality. Whether the protostar's supply is set by the released core or by the continuing inflow is open.
4. **Seed to star.** M20's supply is measured through a 10 AU sink, a supply boundary, not a star. How that mass moves through disk storage, losses and accretion onto the star is not specified; Kimura et al. 2021 find early accretion onto the star an order of magnitude below the supply to the disk [from M21's discussion].
5. **The stop.** A simulation's termination condition is not a predictive UV shutdown law (Dots, 40f62ef item 2).

### 3.2 S2: three ways to close the link, none tested

**Rule.** The star grows from the seed on the supply until supply ends or feedback stops it. Growth is driven by one of:

- **S2a, lookup on the M20 grid.** Map a branch's E3 end state onto the grid's cloud mass, density, temperature, infall speed and host. The grid has 18 distinct seeded points (19 seeded entries, with `base_control` identical to `base`) [result, M21]. A sparse grid does not guarantee interpolation in five dimensions. *Validation, proposal:* hold out distinct clouds together with their duplicates, require each prediction to lie inside the grid's support, and test the sink curve separately from the E3-to-cloud mapping.
- **S2b, an imported scaling.** Hirano et al. 2015's stellar mass against cloud-scale infall rate, restricted to the H₂ branch. It replaces the feedback-limited mass on its calibrated branch and gives no growth clock, so it cannot date UV onset or end of growth.
- **S2c, a new reduced closure.** A one-zone or self-similar accretion model driven by the E3 state. New physics, which needs validation independent of the data used to build it.

**What it rests on.**
- **Seed** [result, M20/M21]: 18 distinct seeds of 0.0088–0.065 M☉; whether each was the first uninterrupted confirmation is not auditable from saved states (M21's C1b); 9 of the 19 seeded entries depend on the H⁻ free-free waiver.
- **Supply** [result, no feedback]: computed histories stop 18.6 kyr (`n1e5`) to 4.75 Myr (`warmer_incoming_gas`) after sink creation, with one outermost shell still outside the sink in all 18, so these are when each history ends, not when the gas runs out. Mean rates over the first 100 M☉ gained are 0.093–10.4 M☉/yr; sink masses at 1,000 years are 95–36,308 M☉. One sink, no disk, no feedback, uniform starting clouds.
- **Feedback stop** [imported]: Hosokawa et al. 2011 (disk evaporated at 43 M☉, about 0.1 Myr after protostar formation); Hirano et al. 2014 (growth stopped once the rate falls below 10⁻⁴ M☉/yr); Sugimura et al. 2023 (about 10⁵ yr of growth). Each uses its own criterion. *Assumption:* whichever is imported is a modelling choice, not a shutdown law.

**Mass transfer, proposal.** S2 tracks three reservoirs: mass through the sink boundary, mass held in a disk, and mass on the star, with a declared loss term. The first implementation would set disk storage by an imported ratio of stellar to supply rate; it is labelled assumed until a calculation supports it.

**Test.** (a) With feedback off, S2a reproduces M21's sink masses at held-out grid points within the support. (b) With feedback on, the final-mass against infall-rate relation is compared with Hirano et al. 2014 and 2015 at matched surfaces; [Hirano et al. 2014](https://arxiv.org/pdf/1308.4456) supports the quoted association (Dots' check). (c) The E3-to-seed delay is compared with M17's 0.243 Myr when the S2 map is applied to the M13 focused state.
**Falsified if** masses at matched infall rates fall outside the published spread, or show no correlation with infall rate. A mismatch tests the supply map and the stop together; it cannot isolate the stop law.

**What would answer the central question.** A calculation that starts at E3 end states from many branches, keeps their own continuing supply, and carries them to a seed and a sink history. This is new milestone work; this note only names it.

## 4. From stars to emissivity and the UV background

### 4.1 S3: fragmentation, the one fitted number

**Rule** [proposed for fitting]. A disk may split S2's total mass among N stars. One parameter, f_frag, sets the multiplicity; the system total stays as S2 gives it, which avoids deducting feedback twice.

**How one parameter makes integer stars and normalized shares**, proposal: N = 1 + Poisson(f_frag), and the N mass shares are drawn from a symmetric Dirichlet distribution with concentration 1, which is a declared assumption and is not fitted. **Survival epoch:** N counts stars surviving at the end of S2's growth. *Approximation:* feedback is computed for the total as if from one star while mass is partitioned (Dots, 40f62ef item 3).

**What it rests on.** [Sugimura et al. 2023](https://arxiv.org/abs/2307.15108) support the quoted trends (total stellar mass rising with cloud-scale accretion, individual masses lowered by sharing) for three clouds (Dots' check). [Greif et al. 2012](https://arxiv.org/abs/1202.5552) report survival through the end of their simulation only. Prole et al. 2022 find more sinks starve the most massive while the total holds with resolution [from M21]. Early-protostar counts cannot validate final multiplicity without matched ages, resolution, mergers and feedback.

**Test.** Fit f_frag on one set of simulations and score held-out *joint* predictions, multiplicity together with the largest-star fraction, on another, with the rule frozen first. A constant f_frag can still give inflow-dependent outcomes through S2's total.
**Falsified if** the held-out joint predictions fail; Hirano, Sakai & Umeda 2026 report halo-to-halo scatter that rejects a single universal Pop III IMF per halo, so a constant may fail. The fallback, f_frag as a function of S2's rate, adds fitted numbers and must say so.

### 4.2 S4: lifetimes and photon output from published metal-free models

**Rule.** Each star's lifetime and time-averaged photon rates come from Schaerer 2002, by initial mass.

**What it rests on** [imported, checked today against the arXiv text of [Schaerer 2002](https://arxiv.org/abs/astro-ph/0110697), Tables 3–5]:
- **Table 3** gives zero-age main-sequence properties only. Draft 2 used it; draft 3 does not use it for emission.
- **Table 4**, "Time averaged properties calculated from Pop III tracks with no mass loss": lifetime and time-averaged Q(H), Q(He⁰), Q(He⁺) and an H₂-dissociating rate, for 5–500 M☉ (no lifetime is given in its 1,000 M☉ row). Lifetimes include 1.90 Myr at 500 M☉, 2.52 Myr at 120 M☉, 6.46 Myr at 25 M☉, 20.2 Myr at 9 M☉ and 61.9 Myr at 5 M☉.
- **Table 5**, the same quantities from tracks with strong mass loss, 80–1,000 M☉: for example 2.43 Myr at 1,000 M☉ and 3.72 Myr at 80 M☉.
- The lifetime columns carry no unit in the extracted text; years follows from the Table 6 caption, which gives lifetimes in years [inference]. Dots pointed to these tables (40f62ef item 4).

**Choices.** *Assumption:* Table 4 (no mass loss) by default, with Table 5 as a labelled sensitivity above 80 M☉. **Out-of-table masses are flagged**, not extrapolated silently: below 5 M☉ and above 500 M☉ for Table 4. Time-averaged rates are used with the lifetime, so the star's output is a box of that length starting at UV onset.

**Spectra.** Photon totals are not enough for feedback. The H₂ dissociation rate needs the LW-band intensity, and H⁻ photodetachment needs the spectrum at lower energies, which LW photon totals do not give (Dots, 40f62ef item 4). *Proposal:* take each star's spectral shape from Schaerer's effective temperature as a declared approximation, labelled assumed, and report how both reaction rates change with that choice.

**Accreting phase.** [Hosokawa, Yorke & Omukai 2010](https://arxiv.org/abs/1005.2827) support the quoted swelling, to 30–400 R☉ with low effective temperature and low UV output, and find that above several 10⁻³ M☉/yr the protostar does not contract to the ZAMS (Dots' check; mostly non-primordial). M20's no-feedback rates are far above that. A partial accreting track cannot validate integrated photon rates. *Assumption:* UV onset is the end of S2 growth, when accretion has stopped; the error this introduces is sized in the test below.

**Test.** (a) Compare the tables with S-lane output where both exist (S02's quarter-rate track). (b) Size the gap between birth and UV onset against the redshift bin and against the lifetime.
**Falsified if** the accreting phase is comparable to the lifetime or the bin for the masses S2 predicts; then S4 needs accreting-star emission, which the project does not have.

### 4.3 S5: from emissivity to the field later gas sees, and back into collapse

**The chain**, each step labelled:
1. **Emissivity** per comoving volume from S2–S4's stars, with their birth times, UV onsets and lifetimes [rule-S].
2. **Escape** from the host, a declared escape fraction per band [assumption, sensitivity reported].
3. **Propagation**: geometric dilution, redshifting across the LW band, and the horizon set by the Lyman-series lines, applied to causal source histories so that later gas only sees light emitted earlier inside its horizon [imported treatment, to be chosen; proposal].
4. **Intensity** J_LW(z) and its spectrum, iterated with the counts until self-consistent.
5. **Both reaction rates**, H₂ photodissociation and H⁻ photodetachment, from that spectrum, fed into Rule A through M12's terms [M12 result for the terms; shielding assumed].

**What it rests on** [result, [M12](../m12-primordial-cooling.md)]. In a matched pair an unshielded LW rate of 3 × 10⁻¹³ s⁻¹ removes the thermal pass, and 1 or 30 pc shielding columns recover it; those lengths bracket an assumption, not a critical field.

**LW is kept apart from ionizing radiation and photoheating.** The first implementation includes LW only. Ionizing photons and photoheating enter through radiation transport (§0.2) and are reported as missing.

**Test.** (a) With an imposed J_LW, Rule A's occupation crossing should move with J_LW as Kulkarni et al. 2021 find; [their](https://arxiv.org/pdf/2010.04169) −5.7 slope in (1+z) holds at J21 = 30 and zero streaming (Dots' check), so the comparison is made there first. (b) The iteration converges and is insensitive to time step.
**Falsified if** the shift with J_LW disagrees with simulations beyond their scatter. Such a discrepancy tests several assumptions together, M12's shielding, the spectrum and the escape fraction among them; convergence tests only the numerics.

### 4.4 Missing emitters, censoring and where the count stops

- **Censoring denominator**, proposal: the risk set at the start of each interval, including branches later censored, as design note §3.2 defines it.
- **Stopping criterion**, proposal: the claimed count stops at the first redshift interval where the censored fraction exceeds a value fixed before scoring (proposed 0.5).
- **Enrichment source**, proposal: the end of each rule-S star's life (S4 lifetime after UV onset) marks when its host could become enriched. With no metal transport, descendants of that host are censored from then on, a declared conservative rule.
- **Missing-background sensitivity.** Atomic-cooling haloes are censored, but they emit. [MEGATRON](https://arxiv.org/pdf/2510.06853) finds Pop III formation moving into 10⁷–10⁸ M☉ atomic-cooling haloes by z ≈ 20 as LW builds (Dots' check). So the computed J_LW is a lower bound on the field surviving branches see, and the missing emitters bias that history. *Proposal:* repeat the loop with J_LW raised by stated factors and report how counts and crossings move.
- A complete count to z ≈ 15 is not supported (Dots, 40f62ef item 5); the reach is whatever the stopping criterion gives.

## 5. Why replace the threshold, and why rule-S

### 5.1 What the reviewed halo models leave open

The halo models in the reviewed sample count first stars by applying a critical halo mass for H₂ cooling to a halo population ([literature check](../literature/first-stars-vs-halo-models.md)). They place the first stars at about z = 25–30 in minihaloes of 10⁵ to a few × 10⁶ M☉, with thresholds taken from 3D simulations of real-shaped haloes. What that sample leaves open:

1. **The threshold has a measured spread, reported as different statistics.** Kulkarni et al. 2021's 25–75% occupation crossing spans about 0.2–0.3 dex; O'Shea & Norman 2007's collapse masses of 1.5–7 × 10⁵ M☉ are a sample range across redshifts, not a spread at fixed redshift; Skinner & Wise 2020 find host masses at a given time spanning more than an order of magnitude.
2. **Whether the spread follows how gas arrives is disputed.** Yoshida et al. 2003 and O'Shea & Norman 2007 tie it to assembly history; Lenoble, Commerçon & Rosdahl 2024 find history and accretion rate play a minor role.
3. **The threshold is calibrated together with a star rule.** Hazlett et al. 2025 ([§3.2.1](https://arxiv.org/html/2510.11629v1#S3.SS2.SSS1)) rescale Kulkarni et al.'s fit and add 0.4 dex scatter to match AEOS.
4. **Small boxes cannot give large-scale counts** (Barkana & Loeb 2004), and the extended Press–Schechter tree tests read so far do not reach 10⁵–10⁶ M☉ at z = 20–30 [inference, design note §1.1].
5. **Gas can collapse where a halo catalogue does not look** (Chiou et al. 2019, 2021; Lake et al. 2021, 2023).

Observationally, as of the literature check of 2026-12-17: no confirmed Pop III star (Venditti et al. 2026), weak 21-cm limits near z = 20 (Bevins et al. 2022), and HERA's heating limit at z = 10.4. These test averaged quantities and test rule-S weakly.

### 5.2 Rule-S against the alternatives

| Star rule | Preset halo mass threshold? | What it reuses | Fitted numbers | Main weakness |
|---|---|---|---|---|
| Threshold plus fixed efficiency | yes | none | efficiency, and in practice the threshold | reintroduces what the count model removes |
| Fixed mass or sampled IMF per site | no | E3 sites | IMF parameters | ignores supply |
| Hirano et al. 2015 mass from infall (S2b alone) | no | site state, if mapped | none | H₂ branch only; no growth clock |
| **Rule-S** | **no** | E3 sites, M13–M20 chain, M12 LW terms | **f_frag** | E3-to-supply link only partly built; no accreting-star emission |

Rule-S is favoured for three reasons:

1. **No preset halo mass threshold.** The site comes from inflow and cooling, the mass from the supply, and feedback acts through chemistry, so any effective threshold is an output that §1 can test.
2. **It reuses the project's chain**, M12 to M21, within its reduced-model scope.
3. **One fitted number, with the rest declared.** The stop criterion, the stellar tables, the spectrum, the escape fraction and p_star are imported or assumed and labelled. Each step has a test, but a discrepancy at the end may test several steps together, so the tests locate problems only as far as §1–§4 say.

What rule-S would add is a star rule attached to threshold-free, release-tested sites. Li, Inayoshi & Qiu 2021, Gurian et al. 2026, Hazlett et al. 2025, Hirano et al. 2015 and Hirano, Sakai & Umeda 2026 already do parts of this. That is a statement about the sample reviewed, not a priority claim.

## 6. What is assumption and what is result

| Element | Status | Source |
|---|---|---|
| E3 definition and release test | result (reduced model); tree-branch test designed, not built | M13; design note draft 5 §2.2 |
| Focused case: E3 0.92 Myr after cutoff, domain end 4.67 Myr later | result | M13 binding-results.json |
| M13 end state to sink, 0.243 Myr, one case | result, imposed profile | M17 |
| E3 confirmation to sink, about 4.9 Myr, one case | inference from two results | §3.1 |
| p_star = 1 | assumption | this note |
| Seeds 0.0088–0.065 M☉ | result; first confirmation unverified | M20/M21 |
| Supply histories, no feedback | result for 18 distinct imposed clouds (19 seeded entries) | M20/M21 |
| Map from a branch's E3 state to its supply | missing; partly built for M13 end states | §3 |
| Feedback stop | imported, a modelling choice | Hosokawa 2011, Hirano 2014, Sugimura 2023 |
| Disk storage and losses | assumption | §3.2 |
| f_frag; Dirichlet shares | fitted; assumed | §4.1 |
| Lifetimes and time-averaged photon rates | imported | Schaerer 2002, Tables 4 and 5 |
| Spectral shape | assumption | §4.2 |
| Escape fraction, propagation treatment | assumption; to be chosen | §4.3 |
| LW chemistry | result (reduced model), shielding assumed | M12 |
| Ionizing radiation, photoheating, metals, Pop II | outside the first implementation | §0.2 |

## 7. Fit with the other drafts

All three drafts were revised together after Peter's 17:25 UTC decisions. I checked this note against design note draft 5 at 0285f78, the frozen reference, and plan draft 7 at 56abf34. 0285f78 differs from e42c1ba, which draft 3 was first written against, only in §2.3's initialization details (edge-speed fit and turbulence split), which this note does not use.

- **Count design note, draft 5.** No conflict found. Its aim paragraph takes the objective from cc8afb7 and leaves sites to stars to this note; its progress measure is the occupation crossing of §1 here. This note uses its release test with LW at zero for regression and its irradiated test as a separate experiment (§2.2 there), its first-event rules, timing budget and merger rule (§2.2, §3.2, §3.3), the site-event rate as the first deliverable, and atomic-cooling censoring (§5 item 8). Additions rule-S would need there, for Peter's decision and not requested now: §3.4 would name rule-S's three outputs as a second deliverable; §3.1 step 5, which now takes an imposed literature emissivity (including Hirano et al. 2015's mass scaling), would take it from S2–S4 and §4.3 here; and §5 item 11's cost would include running each successful release copy on to the domain end (§3.1 here).
- **3D plan, draft 7.** No conflict found. The run has no star formation, feedback or radiation, so it tests no rule-S step; it tests E1, its cooled label, E2 and inflow prediction, which feed link 1 and the 3D question of §1. Its §6.1 applies the same merger rule per endpoint, and its §6.6 data contract supplies the starting states the design note maps onto Rule A (§2.3 there). No change to the plan is requested.
- **Distinctions kept:** gas content is not inflow; cooling is not persistent collapse; the mass distribution at collapse is not the collapse probability at a mass; site events, stellar births and stellar mass formed are separate outputs.

## 8. Open items

Dots' draft-2 findings (40f62ef), with where each is answered:

1. S1 and the clock: LW-zero equivalence (§2.2); M13 timing (§2.3); censoring and mergers (§2.4); separate times (§2.1); S2 cannot give the E3-to-seed delay (§2.1, §3.1); P(star | E3) test deferred (§2.5).
2. S2: 18 distinct points corrected (§3.2, §6); interpolation, hold-out and support (§3.2); S2b gives no clock (§3.2); S2c validation (§3.2); termination is not a shutdown law (§3.1, §3.2); mass transfer (§3.2).
3. S3: integer multiplicity, shares and survival epoch (§4.1); approximation stated (§4.1); joint held-out test (§4.1).
4. S4 and S5: Tables 4 and 5 (§4.2); out-of-table masses (§4.2); spectra and both reaction rates (§4.2, §4.3); escape, dilution, redshifting and causal histories (§4.3); joint discrepancy versus numerics (§4.3).
5. Scope: "no preset halo mass threshold" and sample-limited novelty (§5); universal statements, independent falsification and input swapping removed (§5.2); censoring denominator, stopping criterion, enrichment source and missing-background sensitivity (§4.4); z ≈ 15 claim dropped (§4.4); observational status dated (§5.1); 3D reference updated, now to draft 7 (§7).

Still open after this draft:

1. The E3-to-supply link (§3.1 items 1–5) and the calculation that would answer it.
2. Which feedback stop to import.
3. Disk storage and loss assumptions.
4. The spectral shape, escape fraction and propagation treatment.
5. Whether f_frag can be constant.
6. The censoring threshold for the stopping criterion.
7. The cost of running release copies to the domain end, and of S2 with feedback.
8. Any build is new milestone work for Peter's approval.

## Sources

Opened today (2026-12-17): M13 [dynamics.py](../../experiments/m13/dynamics.py), [diagnostics.py](../../experiments/m13/diagnostics.py) and [binding-results.json](../../experiments/m13/binding-results.json) (`filament_supply`); M14 [envelopes.json](../../experiments/m14/envelopes.json); [M17](../m17-envelope-to-seed.md), [M20](../m20-sweep-map.md) and [M21](../m21-supply-clock.md) reports; [Schaerer 2002](https://arxiv.org/abs/astro-ph/0110697) Tables 3–5, read through text extraction of the arXiv full text; [Hosokawa, Yorke & Omukai 2010](https://arxiv.org/abs/1005.2827) (abstract).

Checked by Dots against primary sources (40f62ef): Hirano et al. 2014, Sugimura et al. 2023, Greif et al. 2012, Schaerer 2002 Tables 4 and 5, Hosokawa et al. 2010, Kulkarni et al. 2021, MEGATRON (Storck et al. 2025).

Taken from the repository's reports without reopening the papers: [literature check](../literature/first-stars-vs-halo-models.md) (Yoshida et al. 2003, O'Shea & Norman 2007, Skinner & Wise 2020, Chiou et al. 2019 and 2021, Lenoble et al. 2024, Hirano, Sakai & Umeda 2026, Bevins et al. 2022, HERA 2023, Venditti et al. 2026); M21 and its [precedents.json](../../experiments/m21/precedents.json) (Omukai & Nishi 1998, Yoshida et al. 2006 and 2008, Hosokawa et al. 2011, Prole et al. 2022, Kimura et al. 2021); the count design note drafts 4 and 5 (Barkana & Loeb 2004, Lake et al. 2021 and 2023, Li, Inayoshi & Qiu 2021, Gurian et al. 2026, Hazlett et al. 2025, Hirano et al. 2015); [M12](../m12-primordial-cooling.md), [M13](../m13-primordial-binding.md), [M14](../m14-primordial-protostar.md), [S02](../s02-hydrogen-burning.md), [S08](../s08-burning-onset.md), [stages](../../tabilet/stages.md); design note draft 5 (0285f78) and 3D plan draft 7 (56abf34), read today; Dots' reviews 40f62ef, cc8afb7, bedc7ec and 4088524.
