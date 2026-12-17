# Design note: a first-star count model with no preset halo threshold

**Status: draft 3, 2026-12-17, revised after Dots' review "2026-12-17 · Count design, draft 2 review" (aad5ad3) of draft 2 (35fb81c), which followed Dots' review (3f468a7) of draft 1 (d96417d). A design note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Literature claims come from papers opened on 2026-12-17, mostly abstracts and the sections named; this was a targeted review, not an exhaustive search, and it cannot establish priority. Anything marked *inference* is mine, not a published or measured result.

**Aim (Peter, 2026-12-17).** Some estimates of primordial star formation count haloes above an adopted cooling mass. Their predictions then depend on that mass and on how the model treats variation among haloes, and crossing a cooling criterion alone does not guarantee a star. Peter's model "does not pre-assume such a threshold" (13:16 UTC): whether and when gas collapses follows from inflow and cooling, and the model should say how many first stars form at each epoch, at cosmological scales and reliably at star-forming scales (13:24 UTC).

**What the first deliverable would be.** A conditional *site-event rate*: the number of pristine gas reservoirs per comoving volume and redshift interval that reach a defined state (§2), for a region of given large-scale density, streaming speed and LW history, with no minimum halo mass prescribed for cooling. It reports the unresolved population explicitly: branches that leave the model's domain, fall below the tree's mass floor, or collapse without a halo. It is a count of sites, not of stars; a star count would also need how many stars each site forms and when (§3.4).

**Short answer.** Published work supplies dark matter accretion histories from extended Press–Schechter (EPS) theory and the three ways streaming acts. [Li, Inayoshi & Qiu (2021)](https://arxiv.org/html/2105.12637v2) already couple EPS merger trees to one-zone gas evolution through collapse; [Gurian et al. (2026)](https://arxiv.org/html/2604.26006v1) chain one-zone models from halo to protostar with halo mass as an input and discuss adding trees later. In the sample I reviewed, I did not find a model that maps a measured gas boundary-flux history onto a retained, persistent core with no halo mass threshold; that mapping is what this design would add. Three distinctions shape the design: gas content does not determine gas inflow (§1.2), cooling does not establish persistent collapse (§2.1), and the distribution of halo masses at collapse is not the probability of collapse at a given mass (§3.3).

**Division of evidence (Dots' second review, Peter's decision at 16:46 UTC).** Persistent collapse (E3) is established in the reduced model by M13's release experiment, a separate physical diagnostic. The 3D run tests cooling (E1), retention (E2) and inflow prediction only. A persistently driven 3D host cannot show what its gas would do with supply switched off, and samples every 1.1 Myr cannot establish uninterrupted collapse, so independent 3D validation of E3 is deferred (§2.1, §4).

## Changes from draft 2, by Dots' second-review finding

1. **The counted event.** E3 is defined by a frozen release protocol, not by an open-system criterion; an open-system measure may be kept only as a separate diagnostic; the 3D run validates E1 and E2 where observable and defers E3 (§2.1, §4).
2. **Cadence and data contract.** The 1.1 Myr saves are treated as a survey cadence that brackets changes, not as evidence of continuity; censoring kinds are separated; the 3D plan's P1 masks (400 K, f_H₂) and this note's E1 cuts (500 K, x_H₂) are both to be saved, with the conversion stated; further reduced-file contents and a T2 replay from reduced files alone are required (§4).
3. **Ledger shorthand.** Unity in η is the cosmic flux null; q/(Ω_b/Ω_c) is a different hypothesis unless q is cosmic; the derivative term, finite differences at mergers and matched moving surfaces are stated (§1.2, §4).
4. **Count denominator.** Occupation uses all hosts in the comparison sample, including those with earlier events; the hazard uses the risk set at the start of each interval; unknown ancestry is kept through mergers; per-interval probabilities and rates are separated (§3.2, §3.3).
5. **Literature.** EPS coupling attributed to Li et al. in the short answer; Gurian et al.'s tree integration described as future work; Fialkov et al.'s data points described correctly; Hazlett et al. 2025 added; §5's universal absence claim replaced; the opening qualified as in the revised M21 motivation (§1.3, §5).
6. **Tree calibration.** Its dominance in the error budget is stated as a hypothesis (§5).

Draft 2's changes from draft 1 (event ladder, mass ledger, narrowed novelty, occupation against P(M | event), the 3D outputs and tree calibration as an open problem) are recorded in commit 35fb81c.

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
- **Hazlett et al. 2025** ([arXiv 2510.11629, §3.2.1](https://arxiv.org/html/2510.11629v1)): extends Visbal et al.'s model, calibrated to the AEOS and Renaissance simulations. Pop III forms above a modified Kulkarni et al. critical mass (M_z=20 multiplied by 2.25 and the redshift slope reduced by 0.8), with a log-normal scatter of 0.4 dex assigned at halo formation and inherited through mergers, v_bc = 0 and AEOS's LW background. They modified the fit because the unmodified threshold with scatter gave too many low-mass Pop III haloes against AEOS. A useful comparator for how a threshold model is calibrated to a star-resolving simulation. (Dots pointed to §III.2.2; the Pop III critical mass is in §3.2.1 of the version I opened.)
- **Other first-star models** decide collapse with a critical mass or a cooling-time ratio: [Feathers et al. 2023](https://arxiv.org/pdf/2306.07371) (EPS trees with Kulkarni et al.'s critical mass; a 0.15 dex log-normal scatter appears in a scatter experiment, §4.2, not in the fiducial model), [Mebane et al. 2018](https://ar5iv.arxiv.org/html/1710.02528), [A-SLOTH](https://export.arxiv.org/abs/2206.00223), [Visbal et al. 2020](https://arxiv.org/abs/2001.11118), [Zeus21 with Pop III](https://arxiv.org/abs/2407.18294v2). [Nebrin, Giri & Mellema 2023](https://arxiv.org/pdf/2303.08024) derive a critical mass from cooling time against η free-fall times; they motivate Rule B (§2.3), which is my hypothesis, not their result.
- **Critical-mass occupation.** [Kulkarni, Visbal & Bryan 2021](https://arxiv.org/pdf/2010.04169) measure the fraction of haloes holding gas with T < 0.5 T_vir and n > 100 cm⁻³ as a function of mass, z, J_LW and v_bc; the 25–75% crossing spread is about 0.2–0.3 dex.
- **Gas without haloes.** [Lake et al. 2021](https://arxiv.org/html/2104.11226v3) model SIGO abundance analytically (mean about 0.5 per Mpc³ above 10⁵ M☉ at z = 20, scaled to small-box counts), and [Lake et al. 2023](https://arxiv.org/pdf/2208.05987) report simulated counts. What I did not find is a rate of qualifying first collapses outside haloes.

**What remains distinct (narrowed).** In this sample, no model maps a measured gas boundary-flux history onto a retained, persistent core with separately recorded cooling, retention and persistence, and no preset halo mass. That is a statement about what I did not find, not a claim of absence or priority.

## 2. Small scale: the collapse rule

### 2.1 Events, recorded separately

Cooling does not establish persistent collapse. Each branch records, in order and independently:

- **E1, first cooling:** M13's cold cuts (n_H ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴).
- **E2, retention:** negative gas-only energy and contraction while cold, with the onset and any loss of retention recorded.
- **E3, persistence, by release experiment.** M13's persistent contracting core, which in [experiments/m13/diagnostics.py](../../experiments/m13/diagnostics.py) requires the cold cuts, negative gas-only energy, contraction, and contiguous exposure ∫dt/t_ff ≥ 0.25 *with external support and supply off*. A continuously supplied branch cannot inherit this label, so E3 is tested by releasing a copy of the branch's state, as M13's own controls do. The protocol is frozen before any count is made:
  - **Candidate times:** every time after E2 at which the branch still meets E2, on a fixed grid in the branch's own time (proposed: each Rule A output step).
  - **What is switched off:** the tabulated supply and all external forcing (host growth work, streaming support and any imposed terms); the host potential is frozen at its value at release; LW light stays at its value at release.
  - **Exposure:** the ∫dt/t_ff interval starts from zero at release.
  - **Outcomes:** a release succeeds when exposure reaches 0.25 with the cold cuts, negative gas-only energy and contraction held throughout; it fails if any lapses first; a release that leaves the model's domain is censored, not failed.
  - **Timestamp:** E3 is counted once, at the earliest candidate time whose release succeeds. The confirmation time (when that release reaches 0.25) is kept separately.

  This tests the reduced calculation's counterfactual. A persistently driven 3D host cannot show it, and releasing a reduced state taken from a 3D host tests that reduced calculation, not persistence in 3D. An **open-system measure** (tracking the same gas, its exchange with the surroundings, confinement and contraction under continued supply) may be kept as a separate diagnostic, never as a substitute for E3. A matched intervention in 3D (switching supply off in a restarted simulation) would need its own design and Peter's approval; it is not proposed here. E3 is the default site event.
- **E4, seed** and **E5, stellar onset:** not computed for any branch (M17–M20 cover E4 only for imposed clouds; S08 computed no onset).

M13's existing controls stay as regression tests. M13's 0.25, 0.5 and 1 free-fall exposures are carried as sensitivity.

### 2.2 Rule A: the one-zone integration

M12 cooling and M13 binding, driven by the branch's history, are the reference. M17–M20 start from an imposed cloud at n_H = 10⁴ cm⁻³ and are too costly per history (M19 and M20 ran against a 48-hour wall limit; M20's plan budgeted about 143 single-core hours for 11 runs). Needed in [experiments/m13/dynamics.py](../../experiments/m13/dynamics.py):

1. A tabulated time-dependent supply (gas rate, temperature, speed, x_H₂, x_e), in place of one constant rate with a stop.
2. A host whose NFW mass and concentration follow the branch, in place of a fixed harmonic well, with the **time-dependent work** of a deepening potential booked explicitly; incoming kinetic energy alone does not close that ledger.
3. LW light, now off in M13, through M12's photodissociation and detachment terms.
4. Streaming only as far as the supplied history does not already carry it (§1.2), plus any imposed extra support, stated as imposed.
5. Censoring outside the domain (about 10–4,000 K, n_H ≤ 10⁴ cm⁻³, no atomic cooling), reported as censored, not as no event.
6. The release step of §2.1, run from saved states at each candidate time.
7. A known-answer test: the new supply path set to M13's constant cases reproduces M13's recorded results, including its release controls.

### 2.3 Rule B: a surrogate, as a hypothesis

A timescale comparison (cooling time against accretion heating, work from the deepening potential, and free fall), motivated by Nebrin et al. It must predict E1 to E3 or explicitly defer E2 and E3. It is accepted only where it matches Rule A, including Rule A's release outcomes, on held-out histories, scored for timing error, false and missed events, and censoring. Neither rule's speed has been measured.

### 2.4 The clock

The draft 1 claim that the time after M13's endpoint changes the collapse time "by at most a few percent" stays withdrawn. Free-fall scales (about 4.46 Myr at n_H = 100 cm⁻³ and 0.446 Myr at 10⁴) do not bound a supported or disrupted trajectory, and M20's supply times start at sink creation, after the interval in question. A site clock ends, by definition, at its selected event: for E3, the earliest successful release time (§2.1). A stellar clock would need a delay distribution and a probability of no star, which this project has not computed. Results should be tested for sensitivity to the redshift-bin width; *estimate:* Δz = 1 at z = 20 is about 13 Myr in the matter-dominated limit.

## 3. The link: from branches to a site-event rate

### 3.1 Construction

For each region of a few comoving Mpc, with large-scale overdensity δ_L and one streaming speed v_bc:

1. Draw trees conditioned on δ_L, with **regional abundance and tree weights** stated, including how streaming changes halo abundance at fixed environment. The mass floor is a resolution limit; results must not depend on it.
2. Build each branch's gas supply from the ledger in §1.2, with the null model and its alternatives.
3. Run the rule; record E1 to E3 and censoring per branch.
4. Count first E3 events per redshift interval, weight, and average over δ_L and v_bc.
5. Iterate J_LW(z) to self-consistency from a **causal emissivity history** per site: LW luminosity, delay, spectrum, lifetime and escape over time. These are imposed literature inputs, since the project has computed no star. Hirano et al. 2015's mass scaling (264 M☉ with Ṁ_vir^0.7, [eqs. 9–12](https://arxiv.org/pdf/1501.01630)) applies to the H₂ branch only and gives a mass, not an emissivity history.

### 3.2 Branch bookkeeping

- **Risk set:** a branch is at risk of a *first* event while pristine, with no event in any progenitor and no enrichment. Eligibility for a first event ends at that event.
- **Mergers:** a descendant inherits the at-risk, used-up or unknown status of its progenitors. Unknown ancestry (a progenitor below the mass floor or censored) is kept as unknown, not treated as pristine. A first event on a newly named branch must not recount a progenitor's site.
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

**Scope.** The 3D run tests E1 and E2 where they are observable, and whether inflow predicts which hosts cool first. It does not validate E3: that rests on the release experiment of §2.1, as a separate physical diagnostic. Independent 3D validation of E3 is deferred.

**Cadence.** The 3D plan's draft 4 saves every 1.1 Myr from z = 30. A quarter free-fall time is about 1.115, 0.353 and 0.112 Myr at n_H = 100, 10³ and 10⁴ cm⁻³ (Dots' figures). Even at 100 cm⁻³, one interval cannot establish continuity: two passing samples can hide a break, and a whole event can fall between two failing ones. So the run's records are treated as *sampled states*. Detected changes are bracketed between dumps, and four kinds of censoring are kept apart: left censoring (a state already present at first detection), losses (a host dropped by linking or leaving the region), possible missed events (an event that could fit between samples) and right censoring (no event by the endpoint). Any persistence claim from the 3D data would need local substep histories or accumulated exposure with reset and transition flags, tested against finer sampling; none is proposed. If the plan falls back to 4.5 Myr saves or a z = 22 start, which of the tests below remain possible is re-evaluated before launch.

**Outputs the run must record.** The eight items of draft 2, which plan draft 4's §6.6 already records (8dd7e30), with these additions and corrections:

1. **Early histories** of gas and host centres, positions and velocities, from first detection at each save, with declared gaps.
2. **Host profiles:** dark matter and gas enclosed mass at fixed proper radii and at R₂₀₀, *and* consistently referenced profiles or work terms from which the time-dependent work of a deepening potential can be computed. The central potential alone does not fix that work.
3. **Moving-shell fluxes**, gas and dark matter separately: inward, outward and net, with the shell's own speed, so gross inflow, net growth, η and the constant-stock comparator can all be formed at matched surfaces.
4. **Incoming gas at those shells:** mass-flux-weighted composition (T, H₂ and electron fractions), momentum and energy fluxes.
5. **Core state, per core:** a core ID and lineage, gas mass, radius, bulk motion, energy components (thermal, kinetic, gas self-gravity and the external term), contraction speed, density, T, H₂ and electron fractions, and pressure-floor and finest-level flags, enough to reconstruct the one-zone initial state in a common aperture.
6. **Both event masks:** the plan's P1 mask (400 K, f_H₂) and this note's E1 cuts (500 K, x_H₂ ≥ 10⁻⁴), with the conversion between f_H₂ and x_H₂ stated, so the two contracts align.
7. **Transition brackets** for E1 and E2 for every tracked host, including hosts with no event, with the onset and any loss of retention.
8. **Merger links** (progenitor IDs and bracketed merger times) and a **prediction-time split**: which records are known by z = 22 and z = 18.

**Before unique data are deleted,** a T2 replay must run the frozen rule using only the reduced files, to show they suffice.

**Checks.**

- **V1, rule against measured events, E1 and E2 only.** Feed each host's reduced history into the frozen rule and compare predicted E1 and E2 with the bracketed measured ones, under the censoring kinds above. Using only inputs known by prediction time makes it a prediction; using later measured forcing makes it a *conditional replay*, labelled as such. Freeze the rule and test on development data (T2) first. If the outputs above are infeasible within the run's budget, defer V1 explicitly rather than run without them.
- **V2, the gas ledger.** η at matched surfaces tests the cosmic flux null (η = 1). The constant-stock comparator q/(Ω_b/Ω_c) is tested as a separate hypothesis. Both at one streaming speed, with residuals kept where a ratio is undefined.
- **V3, the plan's P1.** A narrower ranking test of whether inflow predicts which hosts cool first. A null gain for that score and sample does not reduce Rule B to a halo-only law.

*Inference:* one 1 Mpc/h box at 1σ streaming gives one point in v_bc, few events under the plan's floor of 10 assessable hosts, and no LW light. It can test the rule's mechanics for E1 and E2 but cannot calibrate the cosmic distribution.

## 5. Open problems and limits

1. **High-redshift tree calibration (Dots, suspected).** It may dominate the count uncertainty; that is a hypothesis to test. Validate abundance, formation times, conditional progenitor distributions and growth scatter against independent high-redshift trees, vary the tree prescription and resolution, and carry the differences into the counts.
2. **We lack a calibrated conditional inflow distribution for this application.** The ledger of §1.2 states assumptions; the 3D run tests them at one streaming speed.
3. **E3 rests on the reduced model.** The release experiment tests the one-zone calculation's counterfactual, not persistence in 3D; independent validation is deferred, and a matched 3D intervention would need separate design and approval (§2.1).
4. **Sampled 3D states** cannot establish continuity at any density the saves resolve poorly (§4).
5. **Streaming in a spherical rule** enters only through the supplied history and stated imposed terms.
6. **Collapse outside haloes** is outside a tree-based layer; SIGO abundances exist, a first-collapse rate outside haloes does not (in this sample), so it is reported as unresolved.
7. **No atomic cooling** in M12–M13: such branches are censored, so the model covers the earliest minihalo era.
8. **LW feedback needs an emissivity history**, which this project has not computed; any choice is imposed.
9. **It may find little.** Lenoble et al. 2024 find assembly history and accretion rate play a minor role; counts that track a halo model's would be a valid result.
10. **Cost** of Rules A and B per history, including the release step, is unmeasured.
11. **Scope.** Any build is new milestone work for Peter's approval.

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
