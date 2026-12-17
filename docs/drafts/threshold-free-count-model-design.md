# Design note: a first-star count model with no preset halo threshold

**Status: draft 7, 2026-12-17, revised after Dots' review "2026-12-17 · Count design draft 6 review" (062d5d3) of draft 6 (6db0fb6), and Dots' reviews of rule-S draft 4 and plan draft 8 where they touch the shared definitions. This note owns the definitions the three drafts share (next section). Earlier reviews: ce77bee of draft 5 (0285f78), bedc7ec of draft 4 (e6b6c6b), c595df6 of draft 3 (b36b501), aad5ad3 of draft 2 (35fb81c) and 3f468a7 of draft 1 (d96417d). A design note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Literature claims come from papers opened on 2026-12-17, mostly abstracts and the sections named; this was a targeted review, not an exhaustive search, and it cannot establish priority. Statements about M13's code and recorded results were checked against [experiments/m13/dynamics.py](../../experiments/m13/dynamics.py) and [experiments/m13/diagnostics.py](../../experiments/m13/diagnostics.py) and [experiments/m13/binding-results.json](../../experiments/m13/binding-results.json) on 2026-12-17. Anything marked *inference* is mine, not a published or measured result.

**Aim (Peter, 2026-12-17).** Some estimates of primordial star formation count haloes above an adopted cooling mass. Their predictions then depend on that mass and on how the model treats variation among haloes, and crossing a cooling criterion alone does not guarantee a star. Peter's model "does not pre-assume such a threshold" (13:16 UTC): whether and when gas collapses follows from inflow and cooling, and the model should say how many first stars form at each epoch, at cosmological scales and reliably at star-forming scales (13:24 UTC). The objective Peter set for the rule-S note (cc8afb7 on `claude/rule-s-note`) makes replacing a prescribed minimum halo mass the central aim, from cosmological initial conditions through gas collapse and star formation to the later UV background. This note covers the first two links, from cosmology to gas supply and from gas to a candidate site; the rule-S note covers sites to stars. Progress is measured as that objective states: at fixed redshift, radiation field and streaming speed, the fraction of haloes reaching a specified state as a function of halo mass, with the 25%, 50% and 75% crossing masses where they exist. The effective mass scale and its spread should come out of the calculation, not go into it.

**What the first deliverable would be.** A conditional *site-event rate*: the number of pristine gas reservoirs per comoving volume and redshift interval that reach a defined state (§2), for a region of given large-scale density, streaming speed and radiation history (S-U), with no minimum halo mass prescribed for cooling. It reports the unresolved population explicitly: branches that leave the model's domain, fall below the tree's mass floor, or collapse without a halo. It is a count of sites, not of stars; a star count would also need how many stars each site forms and when (§3.4).

**Short answer.** Published work supplies dark matter accretion histories from extended Press–Schechter (EPS) theory and the three ways streaming acts. [Li, Inayoshi & Qiu (2021)](https://arxiv.org/html/2105.12637v2) already couple EPS merger trees to one-zone gas evolution through collapse; [Gurian et al. (2026)](https://arxiv.org/html/2604.26006v1) chain one-zone models from halo to protostar with halo mass as an input and discuss adding trees later. In the sample I reviewed, I did not find a model that maps a measured gas boundary-flux history onto a retained, persistent core with no halo mass threshold; that mapping is what this design would add. Three distinctions shape the design: gas content does not determine gas inflow (§1.2), cooling does not establish persistent collapse (§2.1), and the distribution of halo masses at collapse is not the probability of collapse at a given mass (§3.3).

**Division of evidence (Dots' second review, Peter's decision at 16:46 UTC).** Persistent collapse (E3) is established in the reduced model by a release test that matches M13's own (§2.2), as a separate physical diagnostic. The 3D run tests cooling (E1), retention (E2), inflow and recovery of cooled gas by z = 16 only. A persistently driven 3D host cannot show what its gas would do with all forcing removed, and samples every 1.1 Myr cannot establish uninterrupted collapse, so independent 3D validation of E3 is deferred (§4).

## Shared definitions (owned by this note)

STG-04 3D plan and the rule-S note use these definitions and cite them by label (S-E1, S-M3 and so on). From draft 6 they are settled here first; the other two drafts follow, and a change is made here before it is made there.

**S-E, events.** Each is recorded per branch (or per 3D host) with its own history, risk set and ledger.

1. **E1, first cooling:** n_H ≥ 100 cm⁻³, T ≤ 500 K and x_H₂ ≥ 10⁻⁴ (x_H₂ = n_H₂/n_H, so f_H₂ = 2x_H₂ ≥ 2 × 10⁻⁴). In 3D, the **cooled label** (n_H ≥ 100 cm⁻³, T ≤ 400 K and x_H₂ ≥ 10⁻⁴: E1's density and abundance cuts with a colder temperature cut) is a separate endpoint with its own history.
2. **E2, retention:** the E1 cuts with negative gas-only energy and contraction (M13's `cold_bound_contracting` point test); onset and each loss are recorded.
3. **E3, lasting collapse:** first success of the release test (§2.2), in the reduced model only. It is counted at the **release time** of the earliest successful candidate; the **confirmation time** (when that copy's exposure reaches 0.25) is kept separately.
4. **E4, seed:** creation of the first sink or protostar from a site. **E5, stellar birth:** the birth of one individual star. Neither is computed by this note; the rule-S note supplies them.
5. **Clocks:** release, confirmation, seed, each birth, end of growth and UV onset are separate times. A delay is always named by its two ends (for example "confirmation to seed"), and a delay measured in one case is not applied to every branch.

**S-O, gas present now versus event history.** Three different quantities, reported as separate fractions with their own curves and crossings; none stands in for another.

1. **Current occupation:** whether a host's gas meets a state's cuts at that snapshot, judged from the snapshot alone. A host whose progenitor cooled and later lost its gas is not occupied now. For a published comparison, the published sample's own thermal and density cuts are applied to the current snapshot.
2. **Cumulative ancestry:** whether the host or any progenitor has had the endpoint's first event (S-M1). This is event history, not occupation.
3. **Recent window:** whether that first event fell within a stated window before the snapshot.

**S-M, mergers.** Applied to each endpoint separately (E1, the cooled label, E2, E3, and first birth in an ancestry, S-B1), as Peter decided at 17:25 UTC:

1. **Known earlier event:** if any parent has a known earlier event for the endpoint, the descendant adds no new first event for it. The descendant can still count toward current occupation, judged from its own gas (S-O1). The continuing main progenitor (the parent holding the largest share of the descendant's dark matter), if it was at risk, is censored at the merger for that endpoint, and the merger is reported as a competing outcome.
2. **Known success outranks unknown ancestry.** A known success whose time is uncertain exhausts the endpoint for its descendants from the latest time in its feasible set (§2.2) onward; before that, the possible times are carried as assignments (§3.3).
3. **Otherwise unknown stays unknown:** if any parent's ancestry is unknown (below the mass floor, censored, lost) or its first event is unresolved, the descendant's summary status is unknown, never at risk. Within each assignment of §3.3, an unresolved parent has one feasible history, and the descendant follows S-M1, S-M2 or S-M4 under it; a parent of unknown ancestry stays unknown in every assignment.
4. **All parents known at risk:** at most one newly observed descendant event is counted, assigned to the continuing main progenitor.
5. **Unresolved order:** an event and a merger in the same tree step or between the same two saves are carried both ways, as assignments.
6. **Separate histories:** a prior E1 does not use up E2 or E3, and a prior E2 does not use up E3.

**S-B, sites and individual births.**

1. **First birth in an ancestry** is the endpoint a first-star count of ancestries uses, and only it follows S-M's first-event rule.
2. **Sites keep their IDs through mergers.** Every site (a branch's E3, in the reduced model) has an ID. A site that has reached its event but formed no star yet (a pending site) keeps its ID through any merger, so several pending sites can sit in one descendant.
3. **Each star is counted once, by its own ID.** Every individual star carries an ID and its site's ID, and enters the birth rate and the emissivity once, whichever halo holds it later.
4. **Generations are set by enrichment, not by merger order.** A star born after a merger from a site that was pending before it is a birth in the same ancestry, not a second stellar generation.
5. **Multiplicity and delays:** the number of stars per site and their birth delays (from rule-S) enter the birth rate through each site's own clock.
6. **3D core IDs are tracking IDs only.** A 3D host's labelled core carries an ID for following its gas between saves. It does not establish an E3 site, which is defined in the reduced model only (S-E3), and it does not enter rule-S's birth calculation.

**S-R, rates and denominators.**

1. **Starting roster A and complete-link subset C.** For each interval and endpoint, A is every host known to be at risk at the interval's start, fixed before any follow-up in the interval is looked at. Hosts of unknown ancestry are reported, not placed in A. C is the members of A whose follow-up to the interval's end is observed: an observed first event, an observed merger, or an observed link at the interval's end. Entrants during the interval are outside both A and C.
2. **Conditional hazard, over C:** first events among C divided by the size of C, labelled as conditional on complete follow-up, reported with the interval's duration and as the equivalent constant rate −ln(1 − h)/Δt; no rate when h = 1. Entrants count toward site counts and exposure, not toward that interval's hazard.
3. **Volumetric site-event rate:** weighted first events per comoving volume per unit time. It has no risk denominator and stays defined when every eligible host succeeds.
4. **Birth rate:** individual births (S-B3) per comoving volume per unit time, kept distinct from the site-event rate and from stellar mass formed per unit time.
5. **Losses, censoring and the cohort ledger, over A.** A member of A outside C is a loss, recorded with its reason (lost link, missed save, failed centre, domain exit, fall below the mass floor). The censoring fraction is the number of losses divided by the size of A. Competing mergers are recorded separately and are not losses. *Example:* if 10 hosts start in A and 6 are lost, the censoring fraction is 0.6 and the conditional hazard is over the 4 in C; measuring censoring over C would report no losses. The ledger, per endpoint and interval: the sizes of A and C, entrants, events, mergers (descendant used up, unknown or at risk), and losses by reason.
6. **Losses are not censored candidates.** A censored release copy says nothing about later candidates while its live branch continues; a live branch lost before later candidates could be tested leaves its follow-up unknown from the loss onward.
7. **Timing bounds are conditional** on fixed histories, weights and radiation field (§3.3). With feedback, an earlier event can change another tree's later candidates through the shared UV field, so feedback-inclusive scenarios are solved forward again for each consistent emissivity history.
8. **Empty sets:** a quantity that divides by the size of A or C is reported as unavailable when that set is empty, never as zero.

**S-U, radiation below and in the LW band** (shared by the release test, the UV field of §3.1 and rule-S's emissivity).

1. **Bands:** LW, 11.2–13.6 eV, photodissociates H₂; the continuum below it, from the H⁻ photodetachment threshold near 0.76 eV up to 11.2 eV, detaches H⁻. "LW" names the 11.2–13.6 eV band only. Where the lower continuum is included, the text says so and does not say "LW only".
2. **Source spectrum:** each source's spectrum is a named template with a stated source for its effective temperature and a stated treatment outside the template's table, normalized to the source's LW photon emission rate. The escape fraction is applied once, to the intrinsic rates.
3. **Line transfer:** Lyα lies at 10.2 eV, inside the continuum below the LW band, so light emitted between 10.2 and 11.2 eV redshifts through Lyα on its way to a distant site. Either that resonance is treated explicitly, or neglecting line transfer there is labelled an approximation and tested. The transfer of LW light through the higher Lyman-series lines is stated in the same way.
4. **Two shutdowns:** a source's own emission ends on its local clock (S-E5); a distant site keeps receiving that light later, delayed by travel and redshift. The two times are kept separate.

**S-F, the aperture's frames and flags** (the starting state, §2.3).

1. **Centre:** gas centre of mass within r_a = 20 pc proper, iterated from the dark matter density peak until it moves less than 1% of r_a, at most 20 times; a host that does not converge is flagged and treated as unknown coverage at that save, and its dark-matter-peak record is still saved.
2. **Internal motions** (the homologous fit v_r = a r, the spin J and the residual dispersion) are measured in the gas bulk frame within r_a, with the bulk velocity removed once, at every save including first detection.
3. **Boundary flux** is measured relative to the moving centre, whose velocity is a backward difference of its position. At first detection there is none, so supply for the interval ending at the first save is unavailable and flagged, and measured supply starts with the first interval bounded by two saves.
4. **Mapping:** edge speed v = a r_a, with (4/3)⟨v_r⟩ as a check; σ² = 2K_res/(3M) after removing the bulk, homologous and solid-body motion (through the gas inertia tensor); the energy closure is reported. If the model's radial plus rotational energy exceeds the measured kinetic energy, no real σ closes it, and that sensitivity is flagged infeasible.
5. **Separate flags:** present at the run's first save; left-censored for E1; left-censored for the cooled label; left-censored for E2; centre failed; no backward centre velocity. Presence at the first save and left censoring can overlap.

## Changes from draft 6, by Dots' sixth-review finding

1. **Starting roster and complete follow-up (S-R1, S-R2, S-R5, S-R8, §3.3).** Each interval now has a starting roster A, every host known at risk at its start and fixed before follow-up, and its complete-link subset C. The conditional hazard is over C; losses and the censoring fraction are over A, with reasons, and competing mergers are recorded separately. Entrants are outside both. A quantity whose denominator is empty is reported as unavailable.
2. **Timing bounds (S-M2, S-M3).** Dots confirmed them resolved. S-M2 now points to §3.3 for the assignments, and S-M3 says that the unresolved summary status is unknown while each assignment carries its own feasible history.
3. **Mapping (§2.3).** Dots confirmed it resolved. §2.3 now uses the fixed aperture of S-F1 (r_a = 20 pc proper), not the old proposed core-link radius; core membership is a separate selection. References are to plan draft 8.
4. **Events and births (S-E1, S-O, S-B6).** The 400 K cooled label keeps E1's density and abundance cuts. Current cold-gas occupation is now defined apart from cumulative ancestry and a recent window (S-O). 3D core IDs are tracking IDs only: they do not establish E3 sites or enter rule-S's birth calculation.
5. **Radiation below the LW band (S-U, §§2.2, 2.4, 3.1).** From Dots' rule-S draft 4 review, since the field is shared: the bands are named, the continuum below 11.2 eV is not called "LW", Lyα at 10.2 eV is treated or its neglect labelled and tested, the source spectrum is a named template normalized to LW photon number with escape applied once, and local shutdown is kept apart from delayed background light.

Draft 6's changes (shared definitions created, conditional timing bounds, denominators, mapping flags) are recorded in 6db0fb6. Earlier changes are recorded in commits 0285f78 (draft 5), e6b6c6b (draft 4), b36b501 (draft 3) and 35fb81c (draft 2).

## 1. Large scale: what existing work provides

### 1.1 Dark matter accretion histories

- **EPS.** [Lacey & Cole 1993](https://ui.adsabs.harvard.edu/abs/1993MNRAS.262..627L/abstract) give merger rates, conditional mass functions and formation times; in [paper II](https://arxiv.org/abs/astro-ph/9402069) the mass function fits N-body haloes typically to under 30% over a 1,000-fold mass range.
- **Mean histories.** [Neistein, van den Bosch & Dekel 2006](https://ar5iv.labs.arxiv.org/html/astro-ph/0605045): dM/dω = −√(2/π) M / √(S(M/q) − S(M)) with q = 2.2, for the mean main progenitor only. [Correa et al. 2015](https://www.arxiv.org/abs/1409.5228v2): M(z) = M₀(1+z)^{a f(M₀)} e^{−f(M₀) z}.
- **Distributions.** [Parkinson, Cole & Helly 2008](https://arxiv.org/abs/0708.1382v3) calibrate an EPS tree algorithm to Millennium conditional mass functions; [Jiang & van den Bosch 2014](https://ar5iv.arxiv.org/html/1311.5225) find it matches the median accretion history and its scatter best, testing 10¹¹–10¹⁵ h⁻¹ M☉ at low redshift, where N-body benchmarks differ by 0.1–0.2 dex.
- **Environment.** [Barkana & Loeb 2004](https://arxiv.org/abs/astro-ph/0310338) show large region-to-region variation in early halo counts and that small periodic boxes undercount by up to an order of magnitude at z = 20.

*Inference:* none of the tree tests I read reach 10⁵–10⁶ M☉ at z = 20–30 (§5).

### 1.2 Streaming, and why gas content is not gas inflow

- [Fialkov et al. 2012](https://arxiv.org/pdf/1110.2111): streaming lowers halo abundance, lowers each halo's gas and raises the cooling mass, fitted as V_cool² = V_cool,0² + (α v_bc)² (V_cool,0 = 3.7 km/s, α = 4.0). The fit rests on seven data points at nonzero streaming plus comparisons without streaming, not on seven independent haloes. 68% of star formation at z = 20 lies in 35% of the volume. Their treatment of density and velocity as independent changes a probability distribution by up to about 4% at z = 60; that is not a bound on count error.
- [Naoz, Yoshida & Gnedin 2013](https://arxiv.org/pdf/1207.5515) fit the gas fraction with a characteristic mass M_c that rises with streaming (about 1.7 × 10⁴ M☉ with none to about 3 × 10⁶ M☉ at 3.4σ near z ≈ 15, rounded). These are content fits at an epoch, not inflow efficiencies.

**The ledger.** With f_g = M_g/M_tot and q = f_g/(1 − f_g) = M_g/M_DM, a branch that follows the fit at every instant has dM_g/dt = q dM_DM/dt + M_DM dq/dt, for this two-component stock. That is *net growth*, not gross inflow: the same net growth allows different inflow, outflow and recycling, and neither stock relation below predicts gross inward flux. So the large-scale layer must state:

- whether tree masses are total or dark-matter-only, the aperture (halo or core), and that comparisons use matched moving surfaces;
- smooth accretion and mergers separately, with finite mass differences across mergers rather than a derivative, and outflow and recycling where they occur;
- two distinct hypotheses. The **cosmic flux null** is Ṁ_g = (Ω_b/Ω_c) Ṁ_DM, so η = Ṁ_gas / ((Ω_b/Ω_c) Ṁ_DM) = 1. The **constant-stock comparator** is net growth with constant q, so the ratio is q/(Ω_b/Ω_c); it coincides with the null only if q is cosmic. When q changes, the M_DM dq/dt term is kept;
- the gas flux modelled as a conditional distribution given assembly, environment and streaming, not one fit, keeping both fluxes, any lag, and the residuals even where a ratio is undefined;
- streaming counted once: if the supplied gas history already carries streaming's suppression, the collapse rule adds no further suppression for the same effect.

### 1.3 Models that already couple histories to gas evolution

- **Li, Inayoshi & Qiu 2021** ([§§II–III](https://arxiv.org/html/2105.12637v2)): EPS trees (GALFORM algorithm, 10⁴ trees, floor 10⁵ M☉) with merger heating split into thermal and turbulent energy, LW summed from nearby sources, and streaming as an effective pressure, driving a three-stage one-zone gas model (hydrostatic, isothermal, free fall) with a primordial network. Collapse is the loss of a hydrostatic isothermal solution in the halo potential. This is the EPS-coupled precedent, for quasar-host progenitors.
- **Gurian et al. 2026** ([arXiv 2604.26006](https://arxiv.org/html/2604.26006v1)): chains a one-zone halo-scale chemistry model to cloud and disk models. Halo mass and redshift are inputs, and integration with merger trees is discussed as future work; Kulkarni et al.'s critical mass sets a lower bound at half its value, collapse timing uses a Rees–Ostriker delay of 1–10 free-fall times, and streaming is neglected.
- **Hazlett et al. 2025** ([arXiv 2510.11629, §III.2.1](https://arxiv.org/html/2510.11629v1)): extends Visbal et al.'s model, calibrated to the AEOS and Renaissance simulations. Pop III forms above a modified Kulkarni et al. critical mass (M_z=20 multiplied by 2.25 and the redshift slope reduced by 0.8), with a log-normal scatter of 0.4 dex assigned at halo formation; at a merger the descendant inherits the scatter of a randomly selected parent. They use v_bc = 0 and AEOS's LW background, and modified the fit because the unmodified threshold with scatter gave too many low-mass Pop III haloes against AEOS. A useful comparator for how a threshold model is calibrated to a star-resolving simulation.
- **Other first-star models** decide collapse with a critical mass or a cooling-time ratio: [Feathers et al. 2023](https://arxiv.org/pdf/2306.07371) (EPS trees with Kulkarni et al.'s critical mass; a 0.15 dex log-normal scatter appears in a scatter experiment, §4.2, not in the fiducial model), [Mebane et al. 2018](https://ar5iv.arxiv.org/html/1710.02528), [A-SLOTH](https://export.arxiv.org/abs/2206.00223), [Visbal et al. 2020](https://arxiv.org/abs/2001.11118), [Zeus21 with Pop III](https://arxiv.org/abs/2407.18294v2). [Nebrin, Giri & Mellema 2023](https://arxiv.org/pdf/2303.08024) derive a critical mass from cooling time against η free-fall times; they motivate Rule B (§2.5), which is my hypothesis, not their result.
- **Critical-mass occupation.** [Kulkarni, Visbal & Bryan 2021](https://arxiv.org/pdf/2010.04169) measure the fraction of haloes holding gas with T < 0.5 T_vir and n > 100 cm⁻³ as a function of mass, z, J_LW and v_bc; the 25–75% crossing spread is about 0.2–0.3 dex.
- **Gas without haloes.** [Lake et al. 2021](https://arxiv.org/html/2104.11226v3) model SIGO abundance analytically (mean about 0.5 per Mpc³ above 10⁵ M☉ at z = 20, scaled to small-box counts), and [Lake et al. 2023](https://arxiv.org/pdf/2208.05987) report simulated counts. What I did not find is a rate of qualifying first collapses outside haloes.

**What remains distinct (narrowed).** In this sample, no model maps a measured gas boundary-flux history onto a retained, persistent core with separately recorded cooling, retention and persistence, and no preset halo mass. That is a statement about what I did not find, not a claim of absence or priority.

## 2. Small scale: the collapse rule

### 2.1 Events, recorded separately

Cooling does not establish persistent collapse. Each branch records E1 (first cooling), E2 (retention) and E3 (lasting collapse, the default site event) in order and independently, as S-E defines them, each with its own history through mergers (S-M). E4 (seed) and E5 (stellar birth) are not computed for any branch (M17–M20 cover E4 only for imposed clouds; S08 computed no onset).

### 2.2 The release test (E3)

This subsection is written to stand alone, because other work starts from it.

**What M13 does (checked in code).** M13's one-zone sphere carries radius R, radial speed v, mass M, temperature T, x_e, x_H₂ and the scale factor, with spin angular momentum J and a turbulent term fixed at the start, so rotational and turbulent kinetic energy follow R. It has two separate switches. After `release_myr`, `flags(t)` marks external forcing inactive and both the surface pressure and the host frequency are set to zero, so the harmonic host force −(3/5)Mω²R and the pressure force −4πR²P vanish; the host is not frozen, it is removed. After `supply_stop_myr` the supply rate is zero, which removes mass growth, the momentum-mixing term, the heat and chemistry carried in, and the incoming energy. LW photodissociation and H⁻ photodetachment are off (`k_LW_thin_s = 0`, `k_Hminus_detach_s = 0`). In diagnostics, a sample counts only when `_unforced` holds (external forcing inactive and zero supply), and exposure accumulates over contiguous unforced intervals in which the `cold_bound_contracting` test holds. An unforced window therefore starts at the first unforced sample where that test holds, which can be well after the switch-off.

**The test.** At a candidate time t_r, copy the branch's state and integrate the copy with:

- **switched off:** the host's gravitational force, external pressure, mass supply and the momentum and energy that supply carries, and any imposed support (such as a streaming effective pressure);
- **kept:** the gas state at t_r (R, v, M, T, x_e, x_H₂) with its existing internal motions (J and the turbulent term), and the gas's own gravity, cooling and chemistry;
- **radiation:** for the irradiated test, the incident intensity and spectrum in the LW band and below it (S-U1) are held at their values at t_r. The H₂ photodissociation rate is the optically thin rate at that intensity times a self-shielding factor that evolves with the copy's own H₂ column and temperature; the H⁻ photodetachment rate is held at its value at t_r. The chemistry evolves. This is a labelled irradiated experiment. For the regression against M13, both rates are zero, as in M13;
- **clock:** the scale factor and proper-time clock keep running in the copy, so the CMB temperature and any redshift-dependent rates evolve as in the branch;
- **frozen host profile:** stored at t_r for bookkeeping only (for example, to report what the external term would have been), never applied as a force.

Rule A's growing NFW host is therefore switched off at release, matching M13's removal of its harmonic host.

**Outcomes for one release.** Exposure ∫dt/t_ff starts from zero at t_r.

- **Success:** exposure reaches 0.25 with the cold cuts, negative gas-only energy and contraction held throughout.
- **Failure:** any of those lapses first.
- **Censored (unresolved):** the copy leaves the model's domain (about 10–4,000 K, n_H ≤ 10⁴ cm⁻³) or reaches the branch's evaluation deadline before success or failure. A censored copy says nothing about later candidates, and the live branch, which keeps its supply and host, continues.
- **Horizon.** After release the mass is fixed, so while contraction holds the density rises and t_ff falls. *Inference:* success or failure is then decided within 0.25 t_ff(t_r) of proper time, because free-fall time falls as the fixed mass contracts, which sets the integration horizon (f · t_ff(t_r) for the sensitivity exposures f = 0.5 and 1).

**First uninterrupted success, not persistence to an endpoint.** M13 reports both: `first_unforced_persistent_threshold` (the earliest time exposure reaches 0.25 in an unforced window) and the label `persistent_contracting_core` (the window still connected at the run's endpoint). E3 is the first; persistence to a later endpoint is a separate, labelled sensitivity, run by continuing the successful copy to a stated endpoint.

**Candidates and the first-event time.**

- **Grid:** every saved Rule A state from the first sample at which E2 holds (inclusive), at a fixed proper-time spacing Δt_c (proposed 0.05 Myr, under half a quarter free-fall time at 10⁴ cm⁻³), at which E2 still holds. The scan continues past failed and censored candidates and stops at the first known success, at the live branch's own domain exit, or at the evaluation deadline.
- **Candidates are independent.** Each copy is a separate counterfactual, so outcomes along the grid need not be ordered: censored at t1, failed at t2 and successful at t3 leaves t1 a possible first success. Every censored candidate before the first known success stays unresolved, whatever comes between.
- **Timestamp:** E3 is counted once, at the release time of the earliest successful candidate. The confirmation time (when that copy reaches 0.25) is kept separately.
- **The feasible set.** For each branch, the first E3 time lies in the set of its unresolved candidates before the first known success, plus that success. With a known success the event is certain and only its date is uncertain; with none, the branch has the unresolved candidates plus "no E3 by the deadline". E3 is known only when that set has one member. A censored copy is not a loss: the live branch continues and later candidates are still tested. If the live branch itself is lost (leaves the domain, falls below the floor, loses its link) before later candidates can be tested, its follow-up is unknown from the loss onward (S-R6).
- **Convergence:** on a validation subset, repeat with Δt_c/2 and Δt_c/4; the first-success time must change by less than a tolerance frozen beforehand (proposed: Δt_c).

**The timing-uncertainty budget.** Four sources are reported separately, per branch and in aggregate, because they have different remedies:

1. **Grid resolution:** the spacing Δt_c, controlled by the convergence check.
2. **Unresolved candidates:** the feasible set above, reduced only by widening the domain or the deadline.
3. **Order of an event and a merger** that fall in the same tree step or between the same two saves (§3.2).
4. **Sampling of 3D brackets** for E1 and E2 (§4); E3 has none, since it is not measured in 3D.

How these enter the counts, hazards and rates is in §3.2 and §3.3.

**Controls.**

- **M13 regression (mechanics only).** With both radiation rates zero, copies are released at M13's own switch times and exposure is counted as M13 counts it, from the first unforced sample at which `cold_bound_contracting` holds. The test must reproduce M13's recorded outcomes in `binding-results.json`: `filament_supply` (supply stops at 4.0 Myr, already cold, bound and contracting; exposure 0.25 at 4.92 Myr elapsed, about 0.92 Myr after the cutoff; the run later leaves the domain at 9.58 Myr); `sheet_later_deadline` (supply stops at 8.0 Myr, the window opens at 11.41 Myr and reaches 0.25 at 12.48 Myr); `filament_larger_boundary` (window from 10.54 Myr, 0.25 at 11.63 Myr); and no crossing for `pressure_released`, `host_released`, `sheet_supply` (its 12 Myr deadline comes at exposure 0.14), `filament_warm_supply` and the 1 Myr cuts. M13's convention differs from the E3 protocol, which releases only where E2 holds and counts exposure from t_r, so the regression checks the switches and the clock, not E3 itself.
- **Static confining host:** a copy released from supply and imposed support but with the host force kept (fixed at t_r). Labelled as a separate control, never as E3.
- **Open-system measure:** tracking the same gas under continued supply, its exchange, confinement and contraction. A separate diagnostic, never a substitute for E3.

**What it shows.** The test asks whether the reduced model's gas, at that moment, would go on collapsing on its own. It tests the reduced calculation's counterfactual, not persistence in 3D. Releasing a reduced state taken from a 3D host tests that reduced calculation, not the 3D gas. A matched intervention in 3D (removing supply in a restarted simulation) would need its own design and Peter's approval; it is not proposed here.

### 2.3 Initial conditions before cooling

A prediction needs a state before E1 for every unit, including units that never cool; otherwise only coolers enter and the denominators of §3.3 fail.

**The aperture.** Rule A's sphere is initialized in a host-centred aperture of fixed proper radius r_a, centred on the same point and bounded by the same surface as the supply record, so the initial state and the supply that follows are measured consistently. r_a is fixed at 20 pc proper (S-F1) and is one of the frozen flux radii. It is an aperture, not a core: which gas belongs to a labelled core is a separate selection. The centre is frozen before any test output is seen: the host's gas centre of mass within r_a, iterated, as plan draft 8 (3ccd674) records it, with the dark matter density peak as a sensitivity. **Seed, convergence and failure, frozen (S-F1; plan draft 8, §6.6 item 5):** the iteration starts from the host's dark matter density peak and repeats until the centre moves less than 1% of r_a, at most 20 times, with the convergence flag and iteration count saved; a host that does not converge is flagged and treated as unknown coverage at that save, and its dark-matter-peak record is still saved. **The aperture moves with its centre:** the centre's velocity is a backward difference of its proper position from the previous save (the gas bulk velocity within r_a as a sensitivity; none at first detection, flagged), and velocities and fluxes at the aperture surface are taken relative to it. Supply for the interval ending at the first save is therefore unavailable and flagged; measured supply starts with the first interval bounded by two saves (S-F3).

**The initial state, mapped to M13's variables.** M13's sphere is uniform and homologous: its radial kinetic energy is (3/10)Mv² with v the edge speed, its spin J = 0.4MRv_rot with rotational energy J²/(0.8MR²), and its turbulence (3/2)Mσ² with σ a one-dimensional dispersion. The measured aperture is neither uniform nor homologous, so the mapping is stated. All internal motions below are measured in the gas bulk frame within r_a, with the bulk velocity removed once, at every save including first detection (S-F2):

- R = r_a; M = gas mass within r_a; T, x_e and x_H₂ mass-weighted.
- **Edge speed v, frozen:** fit the mass-weighted radial velocity profile relative to the centre (proper, with the Hubble term), after removing the bulk velocity, as v_r = a r within r_a, and set v = a r_a, as M13's radial kinetic energy (3/10)Mv² assumes homologous flow. For uniform homologous flow the mass-weighted mean radial speed is 3/4 of the edge speed, so v = (4/3)⟨v_r⟩ is reported beside the fit as a check.
- **Spin J:** the gas angular momentum about the centre after removing the bulk velocity.
- **Turbulence σ:** from the residual kinetic energy after removing, in order, the bulk velocity, the fitted homologous radial flow a r and solid-body rotation with the angular velocity that carries the measured J through the gas's own inertia tensor: σ² = 2K_res/(3M).
- **Energy closure.** The measured bulk-removed kinetic energy is compared with M13's (3/10)Mv² + J²/(0.8MR²) + (3/2)Mσ², and the measured gas-only self-gravitational and thermal energies with M13's uniform-sphere values. The fractional residuals are reported for every unit, with a tolerance frozen before scoring; units beyond it are flagged, and a sensitivity sets σ so the kinetic energy closes. If the model's radial plus rotational energy already exceeds the measured kinetic energy, no real σ closes it, and that sensitivity is flagged infeasible for the unit (S-F4).

**For tree branches (the model).** Each branch starts at the first tree time when its main progenitor exceeds the mass floor, or at the region's start redshift if it is already above. Its initial state is an *imposed rule*, stated and varied: gas mass within r_a from the §1.2 ledger and an assumed gas profile; T from the mean intergalactic temperature compressed adiabatically to the aperture's mean density; x_e and x_H₂ from the residual values of a recombination calculation at that redshift; v from the profile's infall or zero; J from a spin-parameter distribution; the turbulent term imposed. Sensitivity to the start time and floor is reported.

**For 3D units (V0 and V1).** Every host from first detection, and every unit in the plan's decision-unit lists at z = 22 and z = 18, gets the aperture record at every save, whether or not it ever cools (plan draft 8, §6.6 item 5). A unit already meeting E1, the cooled label or E2 at first detection is left-censored for that event: it is counted, but its timing is not forecast. Presence at the run's first save and left censoring are separate flags and can overlap (S-F5). In **forecast** mode, Rule A starts from the unit's first-detection aperture state, is driven by the measured supply through the aperture surface up to the decision date, and after it by the model's own supply prediction from the host's state at the decision date (conditional tree growth with the ledger). Events Rule A places before the decision date are historical, not forecasts, even though the integration started earlier; only events after the decision date are scored as predictions. In **conditional replay**, the measured supply drives it to the end. Each unit's outcome is one of three: event observed, no event observed with complete coverage to the endpoint, or unknown coverage (lost links, missed saves, a failed centre); the last is never counted as no event.

**V0, the initialization check.** Compare the tree rule's initial states with the measured first-detection aperture states, matched on the same halo mass definition, mass floor, cadence, streaming speed and selection. First detection is the first save at which a host's friends-of-friends group has at least 32 dark matter particles and lies above the completeness limit, as plan draft 8 defines it, and the tree's mass floor uses the same selection; earlier, smaller groups are recorded but flagged. Two groups are kept apart: hosts already present at the run's first save (whose first detection is not their formation) and hosts left-censored for E1 or E2. Compare joint distributions of the initial-state variables, not only their marginals, and the fraction of units with missing or flagged records, against thresholds fixed before any score is seen. This tests the imposed rule before any event is compared.

### 2.4 Rule A: the one-zone integration

M12 cooling and M13 binding, driven by the branch's history, are the reference. M17–M20 start from an imposed cloud at n_H = 10⁴ cm⁻³ and are too costly per history (M19 and M20 ran against a 48-hour wall limit; M20's plan budgeted about 143 single-core hours for 11 runs). Needed in [experiments/m13/dynamics.py](../../experiments/m13/dynamics.py):

1. A tabulated time-dependent supply (gas rate, temperature, speed, x_H₂, x_e), in place of one constant rate with a stop.
2. A host whose NFW mass and concentration follow the branch, in place of a fixed harmonic well, with the **time-dependent work** of a deepening potential booked explicitly; incoming kinetic energy alone does not close that ledger.
3. Radiation in the LW band and below it (S-U), now off in M13, through M12's photodissociation and detachment terms.
4. Streaming only as far as the supplied history does not already carry it (§1.2), plus any imposed extra support, stated as imposed.
5. Initialization from §2.3.
6. Censoring outside the domain, reported as censored, not as no event.
7. The release test of §2.2, run from saved states on its candidate grid, with one switch that removes the host force, pressure, supply and imposed support together.
8. A known-answer test: the new supply path set to M13's constant cases reproduces M13's recorded results, including its release controls.

### 2.5 Rule B: a surrogate, as a hypothesis

A timescale comparison (cooling time against accretion heating, work from the deepening potential, and free fall), motivated by Nebrin et al. It must predict E1 to E3 or explicitly defer E2 and E3. It is accepted only where it matches Rule A, including Rule A's release outcomes, on held-out histories, scored for timing error, false and missed events, and censoring. Neither rule's speed has been measured.

### 2.6 The clock

The draft 1 claim that the time after M13's endpoint changes the collapse time "by at most a few percent" stays withdrawn. Free-fall times are about 4.46 Myr at n_H = 100 cm⁻³ and 0.446 Myr at 10⁴. A site clock ends, by definition, at its selected event: for E3, the earliest successful release time (§2.2). A stellar clock would need a delay distribution and a probability of no star, which this project has not computed. Results should be tested for sensitivity to the redshift-bin width; *estimate:* Δz = 1 at z = 20 is about 13 Myr in the matter-dominated limit.

## 3. The link: from branches to a site-event rate

### 3.1 Construction

For each region of a few comoving Mpc, with large-scale overdensity δ_L and one streaming speed v_bc:

1. Draw trees conditioned on δ_L, with **regional abundance and tree weights** stated, including how streaming changes halo abundance at fixed environment. The mass floor is a resolution limit; results must not depend on it.
2. Initialize each branch (§2.3) and build its gas supply from the ledger in §1.2, with the null model and its alternatives.
3. Run the rule; record E1 to E3 and censoring per branch.
4. Count first E3 events per redshift interval, weight, and average over δ_L and v_bc.
5. Iterate the radiation field in the LW band and below it (S-U) to self-consistency from a **causal emissivity history** per site: luminosity from a named spectral template normalized to the LW photon rate, delay, lifetime and escape (applied once, to intrinsic rates) over time, with each source's local shutdown kept apart from the later arrival of its light (S-U2, S-U4), and Lyα transfer treated or its neglect labelled and tested (S-U3). These are imposed literature inputs, since the project has computed no star. Hirano et al. 2015's mass scaling (264 M☉ with Ṁ_vir^0.7, [eqs. 9–12](https://arxiv.org/pdf/1501.01630)) applies to the H₂ branch only and gives a mass, not an emissivity history. Sources outside the model's domain (atomic-cooling hosts, collapse outside haloes, censored branches) are missing from this field. With fixed other emission and transfer, missing sources only lower it; in the coupled loop, missing early light can also let later sources form that would have been suppressed, so the computed field is not a lower bound. Missing emissivity histories are varied and the loop is solved forward again, including where the resolved field is zero (S-R7).

### 3.2 Branch bookkeeping

Each endpoint (E1, E2, E3, and in 3D the cooled label) keeps its own event history, risk set and ledger (S-E, S-M6).

- **Risk set:** for a given endpoint, a branch is at risk of a *first* event while pristine, with no event for that endpoint in it or any progenitor, and no enrichment. Eligibility ends at that event.
- **Mergers:** S-M1 to S-M6, as Peter decided at 17:25 UTC.
- **Sites and births:** S-B1 to S-B5. This note counts sites; first birth in an ancestry and individual births enter only when rule-S supplies them.
- **Cohort ledger:** S-R5, over each interval's starting roster A, per endpoint.
- **Unresolved first events:** a branch with more than one member in its feasible set (§2.2) is carried into the counts as §3.3 describes, with its risk-set status and its descendants' status following each feasible time (S-M2).
- **Sites:** unique site IDs, mass and comoving volume weights, censored branches kept and reported, and convergence with the tree's time step.
- **The 3D run's own outcomes** (P1's recovery of cooled tracers by z = 16) are a separate outcome with their own rules in the plan, not a first-event count.

### 3.3 The statistic

A histogram of halo masses at first event estimates P(M | event); it is not the probability of an event at a given mass. Restricting a snapshot to hosts still at risk would discard the very successes being counted, so the denominators differ by quantity:

- **Current occupation** (S-O1), P(state now | M, z, J, v), over *all* hosts meeting the comparison sample's definition, including those with earlier events and those with none, judged from each host's gas at that snapshot. To compare with Kulkarni et al., apply their thermal and density cuts to the current snapshot, then compare the 25%, 50% and 75% crossings. The fractions with an event anywhere in the ancestry and within a recent window (S-O2, S-O3) are reported beside it as separate curves, never in its place.
- **Conditional first-event hazard (S-R1, S-R2):** per interval, first events among the complete-link subset C of the interval's starting roster A, divided by the size of C, labelled conditional on complete follow-up, and reported with the interval's duration and as an equivalent constant rate; no rate when every member has an event. Losses and the censoring fraction are over A (S-R5), so a roster that loses most of its hosts shows it. Entrants during the interval count toward the site count and exposure, not toward that interval's hazard. An empty A or C makes the quantity that divides by it unavailable (S-R8).
- **The volumetric site-event rate** of §3.1 (S-R3): weighted first events per comoving volume per unit time, with explicit exposure and volume weights. It has no risk denominator and stays defined when every eligible host succeeds. A per-interval probability, a hazard rate and a volumetric rate are reported as different quantities. A birth rate (S-R4) needs rule-S's inputs and is not part of the first deliverable.

**Carrying unresolved first-event times: conditional timing bounds (S-R7).** For fixed histories, weights and radiation field, and with independent assignment constraints, linked tree components (branches joined by mergers) do not affect one another, so:

- **Counts per interval** are bounded exactly by enumerating, within each component, every assignment of its branches' first-event times to their feasible sets, together with both orders of every unresolved event and merger (S-M5), that keeps ancestry consistent (a used-up descendant cannot have a later first event; a censored main stays censored), and adding the per-component minima and maxima. These are **conditional timing bounds**. A component whose enumeration exceeds a size frozen beforehand is sampled instead; if any component is sampled, the combined result is labelled sampled, and the numbers of components enumerated and sampled, and of assignments drawn, are reported.
- **Hazards and rates** have C (and the censoring fraction has A) in the denominator, which moves with the same assignments, so they are reported as the range over sampled consistent assignments, labelled as a scenario range, not a bound. The volumetric rate has no such denominator but is reported the same way for consistency.
- **With feedback,** disconnected trees are coupled through the shared UV field (§3.1): changing one tree's event time can change another tree's later candidates. Feedback-inclusive scenarios are therefore solved forward through the coupled model again for each consistent emissivity history, and the conditional bounds above do not apply to them.
- **The all-early and all-late histories** (every unresolved branch at its earliest or latest feasible time) are labelled sensitivities. They are not per-interval bounds: an assignment that places a candidate inside a middle interval can exceed both in that interval.

The literature check's "factor of about 5" (O'Shea & Norman 2007, 1.5–7 × 10⁵ M☉, a ratio of 4.67) is a sample range across redshifts, not scatter at fixed redshift, and is compared as such.

### 3.4 From sites to stars

A site rate cannot establish star counts without multiplicity and delay (M11; Hirano, Sakai & Umeda 2026 find large halo-to-halo differences). That step stays out of the first deliverable.

## 4. What the 3D run tests, what it must record, and the checks

**Scope.** The 3D run tests E1 and E2 where they are observable, the gas ledger, the initialization rule (V0), and whether inflow predicts recovery of cooled gas by z = 16 (P1, a test of recovery by a horizon, not of ordering). It does not validate E3, which rests on the release test of §2.2. Independent 3D validation of E3 is deferred.

**Cadence.** The 3D plan's draft 8 (3ccd674 on `claude/stg04-3d-minimal`) saves every 1.1 Myr from z = 30, with a fallback that keeps every fourth point (4.4 Myr) of the same grid; under a z = 22 start its secondary z = 22 decision is deferred. A quarter free-fall time is about 1.115, 0.353 and 0.112 Myr at n_H = 100, 10³ and 10⁴ cm⁻³. Even at 100 cm⁻³ one interval cannot establish continuity: two passing samples can hide a break, and a whole event can fall between two failing ones. So the run's records are *sampled states*. Detected changes are bracketed between saves, and four kinds of missing information are kept apart: left censoring (a state already present at first detection), losses (a host dropped by linking or leaving the region), possible missed events (an event that could fit between samples) and right censoring (no event by the endpoint). At 4.4 Myr one interval spans about four quarter free-fall times at 100 cm⁻³, so the E1 and E2 brackets widen and more events may be missed; if the plan falls back to a sparser schedule or a later start, which of the checks below remain possible is re-evaluated before launch.

**Outputs the run must record.** Plan draft 8's §6.6 records draft 3's list (items 1–8: early histories, host profiles with work terms, moving-shell fluxes, flux-weighted incoming gas, per-core state with a common aperture, event brackets for E1, the cooled label and E2, links through mergers and splits, and the prediction-time split) and draft 4's additions:

1. **Aperture records before cooling.** For every host from first detection, and every decision unit at z = 22 and z = 18, at every save whether or not it ever cools: the §2.3 initial-state quantities (gas mass, mass-weighted T, x_H₂, x_e, n_H, radial velocity relative to the centre, angular momentum after removing bulk motion, residual dispersion, and the gas-only thermal, kinetic and self-gravitational energies with the external term), with the dark-matter-peak record as a sensitivity. Recorded in plan draft 8.
2. **Aperture as a flux surface,** around the same centre. Recorded in plan draft 8.
3. **Left-censoring flags** at first detection for E1 and E2. Recorded in plan draft 8.
4. **Both masks:** x_H₂ ≥ 10⁻⁴ (f_H₂ ≥ 2 × 10⁻⁴) at 500 K for E1 and at 400 K for the cooled label.

Draft 5 asks for what §2.3 and §3.2 now need; plan draft 8 records items 5 to 7:

5. **For the mapping:** ⟨v_r⟩, the fitted slope a, the gas inertia tensor about the centre, the residual kinetic energy after removing bulk, homologous and solid-body motion with the energy closure of that split, and the centre's convergence flag, iteration count and velocity.
6. **For the merger rule:** per endpoint (E1, the cooled label and E2 in 3D), the merger brackets and progenitor shares that decide the continuing main progenitor, and the cohort ledger, which plan draft 8 builds from the reducer's records and again from its reference record.
7. **Replay before deletion.** Main-run transient dumps hold unique inputs. They are deleted only after the replay from compact files has passed against native outputs at every dump, not a one-in-ten sample (Dots' review of plan draft 6, finding 1: a brief crossing in an omitted dump changes the answer), or under a written waiver from Peter that names the deletion of unique inputs explicitly. Plan draft 8 does this with a native reference pass, a separate program that recomputes the outcome-bearing quantities from every dump before it can be deleted. Until then, V1's sufficiency is recorded as unverified.

Draft 6 asks for what the shared definitions add:

8. **Flags and cohorts:** the separate S-F5 flags at every unit's first detection (present at the run's first save, left-censored for E1, the cooled label and E2, centre failed, no backward centre velocity); internal motions fitted in the gas bulk frame at first detection too (S-F2); and, per endpoint and interval, the starting roster A frozen at the interval's start, its complete-link subset C, losses with reasons, competing mergers, entrants and unknown-ancestry hosts kept apart in the cohort ledger (S-R1, S-R5), with a quantity over an empty set reported as unavailable (S-R8).
9. **Cores through mergers:** labelled-core IDs kept through host mergers, as tracking IDs only (S-B6); they follow gas, and do not establish E3 sites or enter rule-S's birth calculation.

Draft 7 adds:

10. **Current occupation at every save** (S-O1): for every host, whether its gas now meets the E1 cuts, the cooled label's cuts, and the published comparison's own thermal and density cuts, kept apart from its event history.

**Checks.**

- **V0, initialization.** The tree rule's initial states against measured first-detection aperture states, matched as §2.3 states, with the energy-closure residuals.
- **V1, rule against measured events, E1 and E2 only.** Feed each unit's reduced history into the frozen rule, starting from its pre-E1 aperture state, and compare predicted E1 and E2 with the bracketed measured ones, under the four kinds of missing information. Noncoolers are included as units with no event by the endpoint, and units with unknown coverage are counted as unknown, not as no event. Events before the decision date are historical. Forecast and conditional replay are labelled separately (§2.3). Freeze the rule and test on development data (T2) first. If the outputs above are infeasible within the run's budget, defer V1 explicitly rather than run without them.
- **V2, the gas ledger.** η at matched surfaces tests the cosmic flux null (η = 1). The constant-stock comparator q/(Ω_b/Ω_c) is tested as a separate hypothesis. Both at one streaming speed, with residuals kept where a ratio is undefined.
- **V3, the plan's P1.** Whether inflow adds to halo properties in predicting recovery of cooled gas by z = 16. A null gain for that score and sample does not reduce Rule B to a halo-only law.

*Inference:* one 1 Mpc/h box at 1σ streaming gives one point in v_bc, few events under the plan's floor of 10 assessable hosts, and no starlight. It can test the rule's mechanics for E1 and E2 and the initialization rule but cannot calibrate the cosmic distribution.

## 5. Open problems and limits

1. **High-redshift tree calibration (Dots, suspected).** It may dominate the count uncertainty; that is a hypothesis to test. Validate abundance, formation times, conditional progenitor distributions and growth scatter against independent high-redshift trees, vary the tree prescription and resolution, and carry the differences into the counts.
2. **We lack a calibrated conditional inflow distribution for this application.** The ledger of §1.2 states assumptions; the 3D run tests them at one streaming speed.
3. **E3 rests on the reduced model.** The release test checks the one-zone calculation's counterfactual, not persistence in 3D; independent validation is deferred, and a matched 3D intervention would need separate design and approval (§2.2).
4. **The tree initialization is imposed.** V0 tests it at one streaming speed and in one box (§2.3).
5. **Sampled 3D states** cannot establish continuity at any density the saves resolve poorly (§4).
6. **Streaming in a spherical rule** enters only through the supplied history and stated imposed terms.
7. **Collapse outside haloes** is outside a tree-based layer; SIGO abundances exist, a first-collapse rate outside haloes does not (in this sample), so it is reported as unresolved.
8. **No atomic cooling** in M12–M13: such branches are censored, so the model covers the earliest minihalo era.
9. **Radiative feedback, in the LW band and below it, needs an emissivity history**, which this project has not computed; any choice is imposed, and neglecting Lyα transfer below the LW band is an approximation to test (S-U3). Missing sources do not make the computed field a lower bound once feedback is on (§3.1).
10. **It may find little.** Lenoble et al. 2024 find assembly history and accretion rate play a minor role; counts that track a halo model's would be a valid result.
11. **Cost** of Rules A and B per history, including the release scan and the enumeration of unresolved first-event times, is unmeasured. If many branches have unresolved candidates, the counts may be reported only as wide bounds; widening the domain or the deadline is the remedy, and its cost is unknown.
12. **Scope.** Any build is new milestone work for Peter's approval.

## Sources

Opened 2026-12-17; abstracts and the sections named. Papers cited only through the [literature check](../literature/first-stars-vs-halo-models.md) (O'Shea & Norman 2007, Lenoble et al. 2024, Hirano, Sakai & Umeda 2026) were not reopened.

- [Lacey & Cole 1993](https://ui.adsabs.harvard.edu/abs/1993MNRAS.262..627L/abstract) and [paper II](https://arxiv.org/abs/astro-ph/9402069), EPS merger rates and their N-body test
- [Barkana & Loeb 2004](https://arxiv.org/abs/astro-ph/0310338), large-scale fluctuations in early halo counts
- [Neistein, van den Bosch & Dekel 2006](https://ar5iv.labs.arxiv.org/html/astro-ph/0605045), mean main-progenitor history
- [Parkinson, Cole & Helly 2008](https://arxiv.org/abs/0708.1382v3), merger tree algorithm
- [Fialkov et al. 2012](https://arxiv.org/pdf/1110.2111), semi-analytic first stars with streaming
- [Naoz, Yoshida & Gnedin 2013](https://arxiv.org/pdf/1207.5515), gas fraction with streaming
- [Jiang & van den Bosch 2014](https://ar5iv.arxiv.org/html/1311.5225), tests of merger tree algorithms
- [Correa et al. 2015](https://www.arxiv.org/abs/1409.5228v2), analytic accretion history
- [Hirano et al. 2015](https://arxiv.org/pdf/1501.01630), 1,540 clouds, stellar mass against infall rate
- [Mebane, Mirocha & Furlanetto 2018](https://ar5iv.arxiv.org/html/1710.02528), Pop III with smooth growth and self-consistent LW
- [Visbal et al. 2020](https://arxiv.org/abs/2001.11118), semi-analytic first stars on N-body trees
- [Kulkarni, Visbal & Bryan 2021](https://arxiv.org/pdf/2010.04169), critical-mass occupation and its spread
- [Li, Inayoshi & Qiu 2021](https://arxiv.org/html/2105.12637v2), EPS trees coupled to one-zone gas collapse
- [Lake et al. 2021](https://arxiv.org/html/2104.11226v3), analytic SIGO abundance
- [Hartwig et al. 2022, A-SLOTH](https://export.arxiv.org/abs/2206.00223), public semi-analytic code
- [Lake et al. 2023](https://arxiv.org/pdf/2208.05987), SIGO evolution
- [Feathers et al. 2023](https://arxiv.org/pdf/2306.07371), first-star model with EPS merger histories
- [Nebrin, Giri & Mellema 2023](https://arxiv.org/pdf/2303.08024), critical mass from cooling against free fall
- [Zeus21 with Pop III, 2024](https://arxiv.org/abs/2407.18294v2), analytic 21-cm model with streaming
- [Hazlett et al. 2025](https://arxiv.org/html/2510.11629v1), semi-analytic Pop III model calibrated with AEOS and Renaissance
- [Gurian et al. 2026](https://arxiv.org/html/2604.26006v1), analytical Pop III model from halo to protostar
