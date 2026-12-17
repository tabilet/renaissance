# Design note: a first-star count model with no preset halo threshold

**Status: draft 2, 2026-12-17, revised after Dots' review "2026-12-17 · First-star count design review" (3f468a7) of draft 1 (d96417d). A design note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Literature claims come from papers opened on 2026-12-17, mostly abstracts and the sections named; this was a targeted review, not an exhaustive search. Anything marked *inference* is mine, not a published or measured result.

**Aim (Peter, 2026-12-17).** Halo models count first stars by applying one threshold halo mass for H₂ cooling to a halo mass function. Peter's model "does not pre-assume such a threshold" (13:16 UTC): whether and when gas collapses follows from inflow and cooling, and the model should say how many first stars form at each epoch, at cosmological scales and reliably at star-forming scales (13:24 UTC).

**What the first deliverable would be.** A conditional *site-event rate*: the number of pristine gas reservoirs per comoving volume and redshift interval that reach a defined state (§2), for a region of given large-scale density, streaming speed and LW history, with no minimum halo mass prescribed for cooling. It reports the unresolved population explicitly: branches that leave the model's domain, fall below the tree's mass floor, or collapse without a halo. It is a count of sites, not of stars; a star count would also need how many stars each site forms and when (§3.4).

**Short answer.** Published work supplies dark matter accretion histories from extended Press–Schechter (EPS) theory and the three ways streaming acts. It also already couples EPS histories to one-zone gas evolution through collapse (Li, Inayoshi & Qiu 2021; Gurian et al. 2026). In the sample I reviewed, I did not find a model that maps a measured gas boundary-flux history onto a retained, persistent core with no halo mass threshold; that mapping is what this design would add, and it is a narrower claim than draft 1 made. Three distinctions shape the design: gas content does not determine gas inflow (§1.2), cooling does not establish persistent collapse (§2.1), and the distribution of halo masses at collapse is not the probability of collapse at a given mass (§3.3).

## Changes from draft 1, by Dots' finding

1. **Endpoint and clock.** "Collapse" is now a ladder of separately recorded events, with persistence tested in a release experiment or a new, separately checked open-system criterion; Rule B must report or explicitly defer retention and persistence; the "at most a few percent" inference is withdrawn (§2).
2. **Gas content, boundary flux and net growth.** The gas-fraction-times-dark-matter rule is replaced by a stated mass ledger with cosmic-ratio tracking as the null; streaming counted once; time-dependent work from a growing potential booked explicitly (§1.2, §2.2).
3. **Literature gap narrowed.** Li et al. 2021, Gurian et al. 2026 and Lake et al. 2021 added; the corrections to Feathers, Fialkov, Naoz, Nebrin and Hirano made (§1, §3.1).
4. **Statistic and merger accounting.** Occupation P(event | M, z, J, v) over all eligible hosts, including negatives, is separated from P(M | event) and from the hazard; branch bookkeeping defined (§3).
5. **V1 outputs.** The 3D outputs V1 needs are listed (§4); V1 is a conditional replay unless it uses only inputs known by prediction time; V3 no longer claims a null reduces Rule B to a halo-only law.
6. **High-redshift calibration (suspected).** Tree calibration is now listed as the likely dominant count uncertainty, with the validation it needs (§5).

## 1. Large scale: what existing work provides

### 1.1 Dark matter accretion histories

- **EPS.** [Lacey & Cole 1993](https://ui.adsabs.harvard.edu/abs/1993MNRAS.262..627L/abstract) give merger rates, conditional mass functions and formation times; in [paper II](https://arxiv.org/abs/astro-ph/9402069) the mass function fits N-body haloes typically to under 30% over a 1,000-fold mass range.
- **Mean histories.** [Neistein, van den Bosch & Dekel 2006](https://ar5iv.labs.arxiv.org/html/astro-ph/0605045): dM/dω = −√(2/π) M / √(S(M/q) − S(M)) with q = 2.2, for the mean main progenitor only. [Correa et al. 2015](https://www.arxiv.org/abs/1409.5228v2): M(z) = M₀(1+z)^{a f(M₀)} e^{−f(M₀) z}.
- **Distributions.** [Parkinson, Cole & Helly 2008](https://arxiv.org/abs/0708.1382v3) calibrate an EPS tree algorithm to Millennium conditional mass functions; [Jiang & van den Bosch 2014](https://ar5iv.arxiv.org/html/1311.5225) find it matches the median accretion history and its scatter best, testing 10¹¹–10¹⁵ h⁻¹ M☉ at low redshift, where N-body benchmarks differ by 0.1–0.2 dex.
- **Environment.** [Barkana & Loeb 2004](https://arxiv.org/abs/astro-ph/0310338) show large region-to-region variation in early halo counts and that small periodic boxes undercount by up to an order of magnitude at z = 20.

*Inference:* none of the tree tests I read reach 10⁵–10⁶ M☉ at z = 20–30 (§5).

### 1.2 Streaming, and why gas content is not gas inflow

- [Fialkov et al. 2012](https://arxiv.org/pdf/1110.2111): streaming lowers halo abundance, lowers each halo's gas and raises the cooling mass, fitted as V_cool² = V_cool,0² + (α v_bc)² (V_cool,0 = 3.7 km/s, α = 4.0, from seven simulated haloes); 68% of star formation at z = 20 lies in 35% of the volume. Their treatment of density and velocity as independent changes a probability distribution by up to about 4% at z = 60; that is not a bound on count error.
- [Naoz, Yoshida & Gnedin 2013](https://arxiv.org/pdf/1207.5515) fit the gas fraction with a characteristic mass M_c that rises with streaming (about 1.7 × 10⁴ M☉ with none to about 3 × 10⁶ M☉ at 3.4σ near z ≈ 15, rounded). These are content fits at an epoch, not inflow efficiencies.

**The ledger (Dots, finding 2).** With f_g = M_g/M_tot and q = f_g/(1 − f_g) = M_g/M_DM, a branch that follows the fit at every instant has dM_g/dt = q dM_DM/dt + M_DM dq/dt. That is *net growth*, not gross inflow: the same net growth allows different inflow, outflow and recycling. So the large-scale layer must state:

- whether tree masses are total or dark-matter-only, and the aperture (halo or core) and how a moving boundary is treated;
- smooth accretion and mergers separately, and outflow and recycling where they occur;
- a **null model**: gas tracks dark matter at the cosmic ratio, Ṁ_g = (Ω_b/Ω_c) Ṁ_DM. The 3D run's η = Ṁ_gas / ((Ω_b/Ω_c) Ṁ_DM) = 1 tests this null only at matched surfaces and conventions; for a constant stock fraction and net growth the comparator is q/(Ω_b/Ω_c) instead;
- the gas flux modelled as a conditional distribution given assembly, environment and streaming, not one fit, keeping both fluxes, any lag, and the residual even where the denominator fails;
- streaming counted once: if the supplied gas history already carries streaming's suppression, the collapse rule adds no further suppression for the same effect.

### 1.3 Models that already couple histories to gas evolution

- **Li, Inayoshi & Qiu 2021** ([arXiv 2105.12637, §§II–III](https://arxiv.org/html/2105.12637v2)): EPS trees (GALFORM algorithm, 10⁴ trees, floor 10⁵ M☉) with merger heating split into thermal and turbulent energy, LW summed from nearby sources, and streaming as an effective pressure, driving a three-stage one-zone gas model (hydrostatic, isothermal, free fall) with a primordial network. Collapse is the loss of a hydrostatic isothermal solution in the halo potential. This already does much of what draft 1 called missing, for quasar-host progenitors.
- **Gurian et al. 2026** ([arXiv 2604.26006](https://arxiv.org/html/2604.26006v1)): chains a one-zone halo-scale chemistry model to cloud and disk models. Halo mass and redshift are inputs (no trees yet), Kulkarni et al.'s critical mass sets a lower bound at half its value, collapse timing uses a Rees–Ostriker delay of 1–10 free-fall times, and streaming is neglected.
- **Other first-star models** decide collapse with a critical mass or a cooling-time ratio: [Feathers et al. 2023](https://arxiv.org/pdf/2306.07371) (EPS trees with Kulkarni et al.'s critical mass; a 0.15 dex log-normal scatter appears in a scatter experiment, §4.2, not in the fiducial model), [Mebane et al. 2018](https://ar5iv.arxiv.org/html/1710.02528), [A-SLOTH](https://export.arxiv.org/abs/2206.00223), [Visbal et al. 2020](https://arxiv.org/abs/2001.11118), [Zeus21 with Pop III](https://arxiv.org/abs/2407.18294v2). [Nebrin, Giri & Mellema 2023](https://arxiv.org/pdf/2303.08024) derive a critical mass from cooling time against η free-fall times; they motivate Rule B (§2.3), which is my hypothesis, not their result.
- **Critical-mass occupation.** [Kulkarni, Visbal & Bryan 2021](https://arxiv.org/pdf/2010.04169) measure the fraction of haloes holding gas with T < 0.5 T_vir and n > 100 cm⁻³ as a function of mass, z, J_LW and v_bc; the 25–75% crossing spread is about 0.2–0.3 dex.
- **Gas without haloes.** [Lake et al. 2021](https://arxiv.org/html/2104.11226v3) model SIGO abundance analytically (mean about 0.5 per Mpc³ above 10⁵ M☉ at z = 20, scaled to small-box counts), and [Lake et al. 2023](https://arxiv.org/pdf/2208.05987) report simulated counts. What I did not find is a rate of qualifying first collapses outside haloes.

**What remains distinct (narrowed).** In this sample, no model maps a measured gas boundary-flux history onto a retained, persistent core with separately recorded cooling, retention and persistence, and no preset halo mass. That is a statement about what I did not find, not a claim of absence or priority.

## 2. Small scale: the collapse rule

### 2.1 Events, recorded separately

Cooling does not establish persistent collapse. Each branch records, in order and independently:

- **E1, first cooling:** M13's cold cuts (n_H ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴).
- **E2, retention:** negative gas-only energy and contraction while cold.
- **E3, persistence:** M13's persistent contracting core, which in [experiments/m13/diagnostics.py](../../experiments/m13/diagnostics.py) requires the cold cuts, negative gas-only energy, contraction, and contiguous exposure ∫dt/t_ff ≥ 0.25 *with external support and supply off*. A continuously supplied branch cannot inherit this label. Two routes: (a) a **release experiment**, as M13's own controls do: at a candidate time, copy the state, switch supply and external forcing off, and test persistence; or (b) a new **open-system criterion**, separately checked against (a). E3 is the default site event.
- **E4, seed** and **E5, stellar onset:** not computed for any branch (M17–M20 cover E4 only for imposed clouds; S08 computed no onset).

M13's existing controls stay as regression tests. M13's 0.25, 0.5 and 1 free-fall exposures are carried as sensitivity.

### 2.2 Rule A: the one-zone integration

M12 cooling and M13 binding, driven by the branch's history, are the reference. M17–M20 start from an imposed cloud at n_H = 10⁴ cm⁻³ and are too costly per history (M19 and M20 ran against a 48-hour wall limit; M20's plan budgeted about 143 single-core hours for 11 runs). Needed in [experiments/m13/dynamics.py](../../experiments/m13/dynamics.py):

1. A tabulated time-dependent supply (gas rate, temperature, speed, x_H₂, x_e), in place of one constant rate with a stop.
2. A host whose NFW mass and concentration follow the branch, in place of a fixed harmonic well, with the **time-dependent work** of a deepening potential booked explicitly; incoming kinetic energy alone does not close that ledger.
3. LW light, now off in M13, through M12's photodissociation and detachment terms.
4. Streaming only as far as the supplied history does not already carry it (§1.2), plus any imposed extra support, stated as imposed.
5. Censoring outside the domain (about 10–4,000 K, n_H ≤ 10⁴ cm⁻³, no atomic cooling), reported as censored, not as no event.
6. A known-answer test: the new supply path set to M13's constant cases reproduces M13's recorded results.

### 2.3 Rule B: a surrogate, as a hypothesis

A timescale comparison (cooling time against accretion heating, work from the deepening potential, and free fall), motivated by Nebrin et al. It must predict E1 to E3 or explicitly defer E2 and E3. It is accepted only where it matches Rule A on held-out histories, scored for timing error, false and missed events, and censoring. Neither rule's speed has been measured.

### 2.4 The clock

The draft 1 claim that the time after M13's endpoint changes the collapse time "by at most a few percent" is withdrawn. Free-fall scales (about 4.46 Myr at n_H = 100 cm⁻³ and 0.446 Myr at 10⁴, Dots' figures) do not bound a supported or disrupted trajectory, and M20's supply times start at sink creation, after the interval in question. A site clock ends, by definition, at its selected event (E3 by default). A stellar clock would need a delay distribution and a probability of no star, which this project has not computed. Results should be tested for sensitivity to the redshift-bin width; *estimate:* Δz = 1 at z = 20 is about 13 Myr in the matter-dominated limit.

## 3. The link: from branches to a site-event rate

### 3.1 Construction

For each region of a few comoving Mpc, with large-scale overdensity δ_L and one streaming speed v_bc:

1. Draw trees conditioned on δ_L, with **regional abundance and tree weights** stated, including how streaming changes halo abundance at fixed environment. The mass floor is a resolution limit; results must not depend on it.
2. Build each branch's gas supply from the ledger in §1.2, with the null model and its alternatives.
3. Run the rule; record E1 to E3 and censoring per branch.
4. Count E3 events per redshift interval, weight, and average over δ_L and v_bc.
5. Iterate J_LW(z) to self-consistency from a **causal emissivity history** per site: LW luminosity, delay, spectrum, lifetime and escape over time. These are imposed literature inputs, since the project has computed no star. Hirano et al. 2015's mass scaling (264 M☉ with Ṁ_vir^0.7, [eqs. 9–12](https://arxiv.org/pdf/1501.01630)) applies to the H₂ branch only and gives a mass, not an emissivity history.

### 3.2 Branch bookkeeping

- **Eligibility:** a branch is eligible while pristine, with no event in any progenitor and no enrichment.
- **Mergers:** a descendant inherits the at-risk or used-up status of its progenitors. A first event on a newly named branch must not recount a progenitor's site.
- **Sites:** unique site IDs, mass and volume weights, censored branches kept and reported, and convergence with the tree's time step.

### 3.3 The statistic

A histogram of halo masses at first event estimates P(M | event); it is not the probability of an event at a given mass. Three quantities are reported separately:

- **Occupation**, P(event state | M, z, J, v), over *all* eligible hosts, including those with no event. To compare with Kulkarni et al., reproduce their thermal and density criteria first, then compare the 25%, 50% and 75% crossings.
- **Hazard:** the event rate among hosts still at risk.
- **The site-event rate** of §3.1.

The literature check's "factor of about 5" (O'Shea & Norman 2007, 1.5–7 × 10⁵ M☉, a ratio of 4.67) is a sample range across redshifts, not scatter at fixed redshift, and is compared as such.

### 3.4 From sites to stars

A site rate cannot establish star counts without multiplicity and delay (M11; Hirano, Sakai & Umeda 2026 find large halo-to-halo differences). That step stays out of the first deliverable.

## 4. What the 3D run must record, and the checks

Dots' priority: coordinate these outputs with the 3D plan before any main run, so the run does not finish without what this model needs. Draft 3's tracer-only records hold density and temperature only, with no H₂, electron fraction, host evolution or fluxes between full dumps, so they cannot locate an E3 event.

**Outputs V1 needs** (proposed for the plan's own review):

1. **Compact histories from early on.** Tracked gas centres and host centres from first detection, with positions and velocities, at a cadence that resolves the shortest exposure of interest (a quarter free-fall time at 100 cm⁻³ is about 1.1 Myr, against draft 3's 4.5 Myr tracer cadence), or else declared interval censoring.
2. **Host profiles:** dark matter and gas enclosed mass at fixed proper radii and at R₂₀₀, and the central potential, so time-dependent work can be computed.
3. **Moving-shell fluxes**, gas and dark matter separately: inward, outward and net, with the boundary's own motion recorded, so gross inflow, net growth, η and the q comparator can all be formed.
4. **Incoming thermochemistry and energy** at those shells: mass-weighted T, x_H₂, x_e, and thermal and kinetic energy fluxes.
5. **Core state:** gas-only binding energy, contraction speed, density, T, x_H₂, x_e, and pressure-floor and refinement-cap flags.
6. **Independent transition brackets:** for every tracked host, the records bracketing E1, E2 and E3, including hosts with no event.
7. **Merger links:** progenitor IDs and merger times, so branch inheritance can be replayed.
8. **A prediction-time split:** which inputs are known by the prediction epochs (z = 22 and 18) and which come later.

**Checks.**

- **V1, rule against measured events.** Feed each host's history into the frozen rule and compare E1 to E3 with the bracketed measured events. Using only inputs known by prediction time makes it a prediction; using later measured forcing makes it a *conditional replay*, labelled as such. Freeze the rule and test on development data (T2) first. If the outputs above are infeasible within the run's budget, defer V1 explicitly rather than run without them.
- **V2, the gas ledger.** η and q/(Ω_b/Ω_c) at matched surfaces test the null of §1.2, at one streaming speed.
- **V3, the plan's P1.** A narrower ranking test. A null gain for that score and sample does not reduce Rule B to a halo-only law.

*Inference:* one 1 Mpc/h box at 1σ streaming gives one point in v_bc, few events under the plan's floor of 10 assessable hosts, and no LW light. It can test the rule's mechanics but cannot calibrate the cosmic distribution.

## 5. Open problems and limits

1. **High-redshift tree calibration (Dots, suspected) likely dominates the count uncertainty.** Validate abundance, formation times, conditional progenitor distributions and growth scatter against independent high-redshift trees, vary the tree prescription and resolution, and carry the differences into the counts.
2. **No published theory of gas inflow statistics.** The ledger of §1.2 states assumptions; the 3D run tests them at one streaming speed.
3. **The persistence criterion under supply** has no checked open-system form yet (§2.1).
4. **Streaming in a spherical rule** enters only through the supplied history and stated imposed terms.
5. **Collapse outside haloes** is outside a tree-based layer; SIGO abundances exist, a first-collapse rate outside haloes does not (in this sample), so it is reported as unresolved.
6. **No atomic cooling** in M12–M13: such branches are censored, so the model covers the earliest minihalo era.
7. **LW feedback needs an emissivity history**, which this project has not computed; any choice is imposed.
8. **It may find little.** Lenoble et al. 2024 find assembly history and accretion rate play a minor role; counts that track a halo model's would be a valid result.
9. **Cost** of Rules A and B per history is unmeasured.
10. **Scope.** Any build is new milestone work for Peter's approval.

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
- [Gurian et al. 2026](https://arxiv.org/html/2604.26006v1), analytical Pop III model from halo to protostar
