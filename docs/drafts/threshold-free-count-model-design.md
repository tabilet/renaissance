# Design note: a first-star count model with no preset halo threshold

**Status: draft 4, 2026-12-17, revised after Dots' review "2026-12-17 · Count design draft 3 review" (c595df6) of draft 3 (b36b501). Earlier reviews: aad5ad3 of draft 2 (35fb81c) and 3f468a7 of draft 1 (d96417d). A design note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Literature claims come from papers opened on 2026-12-17, mostly abstracts and the sections named; this was a targeted review, not an exhaustive search, and it cannot establish priority. Statements about M13's code were checked against [experiments/m13/dynamics.py](../../experiments/m13/dynamics.py) and [experiments/m13/diagnostics.py](../../experiments/m13/diagnostics.py) on 2026-12-17. Anything marked *inference* is mine, not a published or measured result.

**Aim (Peter, 2026-12-17).** Some estimates of primordial star formation count haloes above an adopted cooling mass. Their predictions then depend on that mass and on how the model treats variation among haloes, and crossing a cooling criterion alone does not guarantee a star. Peter's model "does not pre-assume such a threshold" (13:16 UTC): whether and when gas collapses follows from inflow and cooling, and the model should say how many first stars form at each epoch, at cosmological scales and reliably at star-forming scales (13:24 UTC).

**What the first deliverable would be.** A conditional *site-event rate*: the number of pristine gas reservoirs per comoving volume and redshift interval that reach a defined state (§2), for a region of given large-scale density, streaming speed and LW history, with no minimum halo mass prescribed for cooling. It reports the unresolved population explicitly: branches that leave the model's domain, fall below the tree's mass floor, or collapse without a halo. It is a count of sites, not of stars; a star count would also need how many stars each site forms and when (§3.4).

**Short answer.** Published work supplies dark matter accretion histories from extended Press–Schechter (EPS) theory and the three ways streaming acts. [Li, Inayoshi & Qiu (2021)](https://arxiv.org/html/2105.12637v2) already couple EPS merger trees to one-zone gas evolution through collapse; [Gurian et al. (2026)](https://arxiv.org/html/2604.26006v1) chain one-zone models from halo to protostar with halo mass as an input and discuss adding trees later. In the sample I reviewed, I did not find a model that maps a measured gas boundary-flux history onto a retained, persistent core with no halo mass threshold; that mapping is what this design would add. Three distinctions shape the design: gas content does not determine gas inflow (§1.2), cooling does not establish persistent collapse (§2.1), and the distribution of halo masses at collapse is not the probability of collapse at a given mass (§3.3).

**Division of evidence (Dots' second review, Peter's decision at 16:46 UTC).** Persistent collapse (E3) is established in the reduced model by a release test that matches M13's own (§2.2), as a separate physical diagnostic. The 3D run tests cooling (E1), retention (E2), inflow and recovery of cooled gas by z = 16 only. A persistently driven 3D host cannot show what its gas would do with all forcing removed, and samples every 1.1 Myr cannot establish uninterrupted collapse, so independent 3D validation of E3 is deferred (§4).

## Changes from draft 3, by Dots' third-review finding

1. **Release physics (§2.2).** Draft 3 froze the host potential at release, which leaves its force acting. M13 removes it: after `release_myr` both the external pressure and the host frequency are zero. The release test now switches off the host force, external pressure, mass supply with its momentum and energy, and imposed support, and keeps the gas state with its existing internal motions. The frozen host profile is kept for bookkeeping only. A static confining host becomes a separately labelled control. LW is held at its release value in the irradiated test and kept at zero in the M13 regression.
2. **First-event time (§2.2, §3.2).** Candidates start at the first E2 sample, on a stated grid with a stopping horizon, checked against finer grids. Incomplete integrations are censored. A success after an earlier censored candidate is an upper bound on first success, and the uncertainty is carried through the risk sets and descendants. First uninterrupted success at the threshold is kept apart from persistence to a later endpoint, as M13 itself does. In a mixed merger, any known earlier event rules out a new first event.
3. **Initial conditions before cooling (§2.3, new).** Every branch, and every 3D forecast unit including those that never cool, is initialized before E1 from early data alone, in a host-centred aperture that is also a flux surface. For tree branches the initial state is an imposed rule, checked against measured 3D states (V0).
4. **Record contract (§4).** References updated to plan draft 5 (cfe449f) and its draft 6 revision. Both cuts use x_H₂ ≥ 10⁻⁴ (f_H₂ ≥ 2 × 10⁻⁴), at 500 K for E1 and 400 K for the cooled label. P1 is described as recovery by z = 16, not ordering. A host-centred aperture record for every unit from first detection is added. The T2 replay and the plan's deletion rule are reconciled: without a replay, V1 sufficiency is recorded as unverified and unique inputs are not deleted without Peter's explicit waiver.
5. **Literature (§1.3).** Hazlett et al.'s section, factors and merger inheritance are stated as Dots confirmed; no other change.

Earlier changes are recorded in commits b36b501 (draft 3) and 35fb81c (draft 2).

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

Cooling does not establish persistent collapse. Each branch records, in order and independently:

- **E1, first cooling:** M13's cold cuts: n_H ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴ (x_H₂ = n_H₂/n_H, so f_H₂ = 2x_H₂ ≥ 2 × 10⁻⁴).
- **E2, retention:** the cold cuts with negative gas-only energy and contraction (M13's `cold_bound_contracting` point test), with the onset and any loss recorded.
- **E3, persistence:** first success of the release test of §2.2. E3 is the default site event.
- **E4, seed** and **E5, stellar onset:** not computed for any branch (M17–M20 cover E4 only for imposed clouds; S08 computed no onset).

### 2.2 The release test (E3)

This subsection is written to stand alone, because other work starts from it.

**What M13 does (checked in code).** M13's one-zone sphere carries radius R, radial speed v, mass M, temperature T, x_e, x_H₂ and the scale factor, with spin angular momentum J and a turbulent term fixed at the start, so rotational and turbulent kinetic energy follow R. It has two separate switches. After `release_myr`, `flags(t)` marks external forcing inactive and both the surface pressure and the host frequency are set to zero, so the harmonic host force −(3/5)Mω²R and the pressure force −4πR²P vanish; the host is not frozen, it is removed. After `supply_stop_myr` the supply rate is zero, which removes mass growth, the momentum-mixing term, the heat and chemistry carried in, and the incoming energy. LW photodissociation is off (`k_LW_thin_s = 0`). In diagnostics, a sample counts only when `_unforced` holds (external forcing inactive and zero supply), and exposure accumulates over contiguous unforced intervals in which the `cold_bound_contracting` test holds.

**The test.** At a candidate time t_r, copy the branch's state and integrate the copy with:

- **switched off:** the host's gravitational force, external pressure, mass supply and the momentum and energy that supply carries, and any imposed support (such as a streaming effective pressure);
- **kept:** the gas state at t_r (R, v, M, T, x_e, x_H₂) with its existing internal motions (J and the turbulent term), and the gas's own gravity, cooling and chemistry;
- **LW:** held at its value at t_r while the chemistry evolves, for the irradiated test. For the regression against M13, LW is zero, as in M13;
- **frozen host profile:** stored at t_r for bookkeeping only (for example, to report what the external term would have been), never applied as a force.

Rule A's growing NFW host is therefore switched off at release, matching M13's removal of its harmonic host.

**Outcomes for one release.** Exposure ∫dt/t_ff starts from zero at t_r.

- **Success:** exposure reaches 0.25 with the cold cuts, negative gas-only energy and contraction held throughout.
- **Failure:** any of those lapses first.
- **Censored:** the copy leaves the model's domain (about 10–4,000 K, n_H ≤ 10⁴ cm⁻³) or reaches the branch's evaluation deadline before success or failure.
- **Horizon.** After release the mass is fixed, so while contraction holds the density rises and t_ff falls. *Inference:* success or failure is then decided within 0.25 t_ff(t_r) of proper time, which sets the integration horizon (f · t_ff(t_r) for the sensitivity exposures f = 0.5 and 1).

**First uninterrupted success, not persistence to an endpoint.** M13 reports both: `first_unforced_persistent_threshold` (the earliest time exposure reaches 0.25 in an unforced window) and the label `persistent_contracting_core` (the window still connected at the run's endpoint). E3 is the first; persistence to a later endpoint is a separate, labelled sensitivity, run by continuing the successful copy to a stated endpoint.

**Candidates and the first-event time.**

- **Grid:** every saved Rule A state from the first sample at which E2 holds (inclusive), at a fixed proper-time spacing Δt_c (proposed 0.05 Myr, under half a quarter free-fall time at 10⁴ cm⁻³), at which E2 still holds. Scanning stops at the first success, at domain exit, or at the evaluation deadline.
- **Timestamp:** E3 is counted once, at the release time of the earliest successful candidate. The confirmation time (when that copy reaches 0.25) is kept separately.
- **Convergence:** on a validation subset, repeat with Δt_c/2 and Δt_c/4; the first-success time must change by less than a tolerance frozen beforehand (proposed: Δt_c).
- **Censored earlier candidates:** if a candidate before the first success was censored, it might have succeeded, so the first-success time is only bracketed: between the earliest censored candidate after the last failure and the successful one. The successful time is an upper bound. The branch's at-risk status over that bracket is uncertain, and the uncertainty is carried into the risk sets and descendants (§3.2) and reported as bounds.

**Controls.**

- **M13 regression:** with LW zero and M13's constant supply cases, the test reproduces M13's recorded release outcomes (the `pressure_released` and `host_released` pairs and the supply-then-release cases).
- **Static confining host:** a copy released from supply and imposed support but with the host force kept (fixed at t_r). Labelled as a separate control, never as E3.
- **Open-system measure:** tracking the same gas under continued supply, its exchange, confinement and contraction. A separate diagnostic, never a substitute for E3.

**What it shows.** The test asks whether the reduced model's gas, at that moment, would go on collapsing on its own. It tests the reduced calculation's counterfactual, not persistence in 3D. Releasing a reduced state taken from a 3D host tests that reduced calculation, not the 3D gas. A matched intervention in 3D (removing supply in a restarted simulation) would need its own design and Peter's approval; it is not proposed here.

### 2.3 Initial conditions before cooling

A prediction needs a state before E1 for every unit, including units that never cool; otherwise only coolers enter and the denominators of §3.3 fail.

**The aperture.** Rule A's sphere is initialized in a host-centred aperture of fixed proper radius r_a, centred on the same point and bounded by the same surface as the supply record, so the initial state and the supply that follows are measured consistently. r_a is one of the frozen flux radii (proposed: the plan's 20 pc core-link radius, added to the flux radii if it is not already one). The centre is frozen before any test output is seen (proposed: the host's gas centre of mass within r_a, iterated; the dark matter peak as a sensitivity).

**The initial state.** R = r_a; M = gas mass within r_a; v = mass-weighted radial velocity relative to the centre (proper, with the Hubble term); T, x_e and x_H₂ mass-weighted; J from the gas angular momentum about the centre after removing bulk motion; the turbulent term from the remaining velocity dispersion.

**For tree branches (the model).** Each branch starts at the first tree time when its main progenitor exceeds the mass floor, or at the region's start redshift if it is already above. Its initial state is an *imposed rule*, stated and varied: gas mass within r_a from the §1.2 ledger and an assumed gas profile; T from the mean intergalactic temperature compressed adiabatically to the aperture's mean density; x_e and x_H₂ from the residual values of a recombination calculation at that redshift; v from the profile's infall or zero; J from a spin-parameter distribution; the turbulent term imposed. Sensitivity to the start time and floor is reported.

**For 3D units (V0 and V1).** Every host from first detection, and every unit in the plan's decision-unit lists at z = 22 and z = 18, gets the aperture record at every save, whether or not it ever cools. A unit already meeting E1 or E2 at first detection is left-censored for that event: it is counted, but its timing is not forecast. In **forecast** mode, Rule A starts from the unit's first-detection aperture state, is driven by the measured supply up to the decision date, and after it by the model's own supply prediction from the host's state at the decision date (conditional tree growth with the ledger). In **conditional replay**, the measured supply drives it to the end.

**V0, the initialization check.** At matched host mass and redshift, compare the tree rule's initial states with the measured first-detection aperture states. This tests the imposed rule before any event is compared.

### 2.4 Rule A: the one-zone integration

M12 cooling and M13 binding, driven by the branch's history, are the reference. M17–M20 start from an imposed cloud at n_H = 10⁴ cm⁻³ and are too costly per history (M19 and M20 ran against a 48-hour wall limit; M20's plan budgeted about 143 single-core hours for 11 runs). Needed in [experiments/m13/dynamics.py](../../experiments/m13/dynamics.py):

1. A tabulated time-dependent supply (gas rate, temperature, speed, x_H₂, x_e), in place of one constant rate with a stop.
2. A host whose NFW mass and concentration follow the branch, in place of a fixed harmonic well, with the **time-dependent work** of a deepening potential booked explicitly; incoming kinetic energy alone does not close that ledger.
3. LW light, now off in M13, through M12's photodissociation and detachment terms.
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
5. Iterate J_LW(z) to self-consistency from a **causal emissivity history** per site: LW luminosity, delay, spectrum, lifetime and escape over time. These are imposed literature inputs, since the project has computed no star. Hirano et al. 2015's mass scaling (264 M☉ with Ṁ_vir^0.7, [eqs. 9–12](https://arxiv.org/pdf/1501.01630)) applies to the H₂ branch only and gives a mass, not an emissivity history.

### 3.2 Branch bookkeeping

- **Risk set:** a branch is at risk of a *first* event while pristine, with no event in any progenitor and no enrichment. Eligibility for a first event ends at that event.
- **Mergers:** if any progenitor has a known earlier event, the descendant is used up and cannot have a new first event. Otherwise, if any progenitor's ancestry is unknown (below the mass floor or censored) or its first event is only bracketed (§2.2), the descendant's status is unknown or possibly used up, never pristine. Only a descendant whose progenitors are all known to be at risk is at risk.
- **Bracketed first events:** a branch whose first success is bracketed (§2.2) enters the hazard and rate with bounds: once with the event at the bracket's start and once at its end, with the risk sets and descendants in between carried both ways.
- **Sites:** unique site IDs, mass and comoving volume weights, censored branches kept and reported, and convergence with the tree's time step.

### 3.3 The statistic

A histogram of halo masses at first event estimates P(M | event); it is not the probability of an event at a given mass. Restricting a snapshot to hosts still at risk would discard the very successes being counted, so the denominators differ by quantity:

- **Occupation**, P(event state | M, z, J, v), over *all* hosts meeting the comparison sample's definition, including those with earlier events and those with none. To compare with Kulkarni et al., reproduce their thermal and density criteria first, then compare the 25%, 50% and 75% crossings.
- **First-event hazard:** per interval, the number of first events divided by the risk set at the start of that interval.
- **The site-event rate** of §3.1, with explicit exposure time and comoving volume weights. A per-interval probability and a rate per unit time are reported as different quantities.

The literature check's "factor of about 5" (O'Shea & Norman 2007, 1.5–7 × 10⁵ M☉, a ratio of 4.67) is a sample range across redshifts, not scatter at fixed redshift, and is compared as such.

### 3.4 From sites to stars

A site rate cannot establish star counts without multiplicity and delay (M11; Hirano, Sakai & Umeda 2026 find large halo-to-halo differences). That step stays out of the first deliverable.

## 4. What the 3D run tests, what it must record, and the checks

**Scope.** The 3D run tests E1 and E2 where they are observable, the gas ledger, the initialization rule (V0), and whether inflow predicts recovery of cooled gas by z = 16 (P1, a test of recovery by a horizon, not of ordering). It does not validate E3, which rests on the release test of §2.2. Independent 3D validation of E3 is deferred.

**Cadence.** The 3D plan's draft 5 (cfe449f) saves every 1.1 Myr from z = 30; its draft 6, in revision, corrects the fallback schedule, restart safeguards and null test. A quarter free-fall time is about 1.115, 0.353 and 0.112 Myr at n_H = 100, 10³ and 10⁴ cm⁻³. Even at 100 cm⁻³ one interval cannot establish continuity: two passing samples can hide a break, and a whole event can fall between two failing ones. So the run's records are *sampled states*. Detected changes are bracketed between saves, and four kinds of missing information are kept apart: left censoring (a state already present at first detection), losses (a host dropped by linking or leaving the region), possible missed events (an event that could fit between samples) and right censoring (no event by the endpoint). If the plan falls back to a sparser schedule or a later start, which of the checks below remain possible is re-evaluated before launch.

**Outputs the run must record.** Plan draft 5's §6.6 already records draft 3's list (items 1–8: early histories, host profiles with work terms, moving-shell fluxes, flux-weighted incoming gas, per-core state with a common aperture around each core, event brackets for E1, the cooled label and E2, links through mergers and splits, and the prediction-time split). Draft 4 adds or corrects:

1. **Host-centred aperture records before cooling.** For every host from first detection, and every decision unit at z = 22 and z = 18, at every save whether or not it ever cools: the §2.3 initial-state quantities (gas mass, mass-weighted T, x_H₂, x_e, n_H, radial velocity relative to the centre, angular momentum after removing bulk motion, residual dispersion, and the gas-only thermal, kinetic and self-gravitational energies with the external term). Draft 5's common aperture is defined only around cores, which exist only after E1.
2. **Aperture as a flux surface.** The aperture radius r_a is one of the frozen flux radii, around the same centre as the flux records, so supply into the aperture is measured at the same surface.
3. **Left-censoring flags** at first detection for E1 and E2.
4. **Both masks,** as in draft 5: x_H₂ ≥ 10⁻⁴ (f_H₂ ≥ 2 × 10⁻⁴) at 500 K for E1 and at 400 K for the cooled label.
5. **Replay before deletion.** Draft 5 runs a T2 replay from compact files only if the rule is frozen, and otherwise defers V1 while the reducer records the data and transient dumps are deleted. Rule A is not built, so the replay cannot run yet. Until it has run, V1's sufficiency is recorded as unverified, and main-run transient dumps, which hold unique inputs, are not deleted without Peter's explicit waiver.

**Checks.**

- **V0, initialization.** The tree rule's initial states against measured first-detection aperture states (§2.3).
- **V1, rule against measured events, E1 and E2 only.** Feed each unit's reduced history into the frozen rule, starting from its pre-E1 aperture state, and compare predicted E1 and E2 with the bracketed measured ones, under the four kinds of missing information. Noncoolers are included as units with no event by the endpoint. Forecast and conditional replay are labelled separately (§2.3). Freeze the rule and test on development data (T2) first. If the outputs above are infeasible within the run's budget, defer V1 explicitly rather than run without them.
- **V2, the gas ledger.** η at matched surfaces tests the cosmic flux null (η = 1). The constant-stock comparator q/(Ω_b/Ω_c) is tested as a separate hypothesis. Both at one streaming speed, with residuals kept where a ratio is undefined.
- **V3, the plan's P1.** Whether inflow adds to halo properties in predicting recovery of cooled gas by z = 16. A null gain for that score and sample does not reduce Rule B to a halo-only law.

*Inference:* one 1 Mpc/h box at 1σ streaming gives one point in v_bc, few events under the plan's floor of 10 assessable hosts, and no LW light. It can test the rule's mechanics for E1 and E2 and the initialization rule but cannot calibrate the cosmic distribution.

## 5. Open problems and limits

1. **High-redshift tree calibration (Dots, suspected).** It may dominate the count uncertainty; that is a hypothesis to test. Validate abundance, formation times, conditional progenitor distributions and growth scatter against independent high-redshift trees, vary the tree prescription and resolution, and carry the differences into the counts.
2. **We lack a calibrated conditional inflow distribution for this application.** The ledger of §1.2 states assumptions; the 3D run tests them at one streaming speed.
3. **E3 rests on the reduced model.** The release test checks the one-zone calculation's counterfactual, not persistence in 3D; independent validation is deferred, and a matched 3D intervention would need separate design and approval (§2.2).
4. **The tree initialization is imposed.** V0 tests it at one streaming speed and in one box (§2.3).
5. **Sampled 3D states** cannot establish continuity at any density the saves resolve poorly (§4).
6. **Streaming in a spherical rule** enters only through the supplied history and stated imposed terms.
7. **Collapse outside haloes** is outside a tree-based layer; SIGO abundances exist, a first-collapse rate outside haloes does not (in this sample), so it is reported as unresolved.
8. **No atomic cooling** in M12–M13: such branches are censored, so the model covers the earliest minihalo era.
9. **LW feedback needs an emissivity history**, which this project has not computed; any choice is imposed.
10. **It may find little.** Lenoble et al. 2024 find assembly history and accretion rate play a minor role; counts that track a halo model's would be a valid result.
11. **Cost** of Rules A and B per history, including the release scan, is unmeasured.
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
