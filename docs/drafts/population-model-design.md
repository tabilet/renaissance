# Design note: an analytical population model from cosmological initial conditions, by two routes to gas reservoirs

**Status: draft 1, 2026-12-18. A design note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. The only numbers taken from this repository are read from recorded files, named where they are used ([M07's aperture statistics](../../experiments/m07/aperture_stats.json) and [report](../m07-coupled-baseline.md)); a few lines of arithmetic on them are marked as such. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Literature claims come from papers opened on 2026-12-18 (abstracts and the parts named) or from the drafts this note sits on; papers cited for a standard method without being opened are marked so in Sources.

**What it sits on.** The count design note, draft 7 (`docs/drafts/threshold-free-count-model-design.md` at e0f3414 on `claude/threshold-free-count-design`), owns every definition the drafts share: events and clocks (S-E1 to S-E5), gas present now versus event history (S-O1 to S-O3), mergers (S-M1 to S-M6), sites and individual births (S-B1 to S-B6), rates and denominators (S-R1 to S-R8), radiation below and in the LW band (S-U1 to S-U4) and the aperture's frames and flags (S-F1 to S-F5). This note cites them by label and changes none of them. The rule-S note is at draft 5 (`docs/drafts/rule-s-note.md`, text 2b56996, references 54ae62c, on `claude/rule-s-note`) and the STG-04 3D plan at draft 11 (`docs/drafts/stg04-3d-minimal-run-plan.md` at 077e7f3 on `claude/stg04-3d-minimal`). Two other pieces of work started at the same time as this note: a general form of rule-S, and a first set of validation targets split into calibration data and independent tests. This note defines the interfaces both can plug into (§2, §6) and fixes neither.

**Aim (Peter, 2026-12-18).** "Can we predict the formation of stars and the subsequent evolution of the Universe directly from cosmological initial conditions and the physical evolution of baryonic gas, without imposing an empirical minimum halo mass for star formation?" Rule-S, written as P(t★, M★, N★ | H_gas) for a gas reservoir's physical history H_gas, is the connection between small-scale physics and that objective. Peter asked for this piece to start from gas density, velocity and inflow statistics, to take the halo-conditioned route first, and to lay out a gas-field route that uses the same rule-S, so that differences arising from how reservoirs are found and evolved can be isolated.

**Labels**, as in the rule-S note. *Result*: a number this repository computed, with the report named. *Imported*: a published input taken as given. *Fitted*: a number the model would calibrate. *Assumption*: a choice no calculation here supports. *Proposal*: a choice put forward for a later decision. *Inference*: my reasoning, not a published or measured result.

## Short answer

- **Gas statistics first (§1).** M07's coupled linear fields already give the gas density, peculiar convergence and temperature at first-star scales, with shared phases. They also show a constraint the model must respect: in linear theory, at the same point and scale, gas convergence is almost perfectly correlated with gas density (correlation 0.999997 for a 10⁶ M☉ aperture at z = 20), so local convergence alone adds almost nothing. Whatever the velocity field contributes has to come from four other places, kept apart throughout: the shape of the deformation tensor, the profile around a point (which sets the inflow history), the large-scale streaming velocity (not in M07's fields), and nonlinear and thermal evolution. *Inference.*
- **One record, one rule (§2).** Both routes turn whatever they identify into the same gas history record, built on the count design's aperture and supply definitions. Rule-S reads only that record, never the route that made it. A route-blind check enforces this.
- **Route A, halo-conditioned (§3).** Regions of given large-scale density and streaming speed, merger trees, a gas ledger per branch, rule-S per branch, then sums over sites and stars to the site-event rate, birth rate, stellar mass formed per unit volume and time, and emissivity per band, with the radiation field solved forward. It extends the count design's site-event rate down the chain; the first deliverable stays that rate. A fast analytic tier is proposed for scans, accepted only where it matches the tree tier.
- **Route B, gas-field (§4).** Reservoirs are found in the gas's own displacement field, as regions whose gas completes collapse along all three axes, with streaming displacing gas from dark matter. Each reservoir's supply comes from the infall of its own Lagrangian gas profile, and its gravitational environment from the dark matter actually in that region, which may not be a halo. Two implementations: an excursion-set count, and a peak-patch style catalogue on realized fields.
- **Comparison (§5).** Everything except identification and history construction is held fixed. On a shared realization, reservoirs are matched in Lagrangian space; the difference in site events splits into an identification term (events only one route finds) and a history term (matched objects whose records differ), and a swap of record blocks attributes the history term to supply, environment or initial state.
- **Calibration is kept apart from testing (§6).** Every uncertain component and the level of evidence that would calibrate it are listed, so that the validation-targets work can designate data without one component's calibration absorbing another's error.

## 0. What this note adds, and what it leaves alone

The count design note carries cosmology to a candidate site (E3, by release test) for tree branches, and its first deliverable is a site-event rate. The rule-S note carries a site to stars and to emissivity. This note:

1. puts the statistics of the gas fields underneath both (§1);
2. defines the record through which any route hands a reservoir to rule-S (§2);
3. extends the halo-conditioned route from sites through rule-S to the population quantities Peter's framework lists: cosmic star formation, emissivity, and the inputs the UV background and reionization step will need (§3);
4. adds the gas-field route with the same rule-S (§4) and designs the comparison (§5);
5. lists, for each level of Peter's validation table, which output this model provides and which uncertain components it depends on (§6).

It leaves alone every shared definition, the release test as the definition of a site (S-E3), the count design's statement that a site count is not a star count, and the 3D plan, which it asks for nothing.

## 1. Gas density, velocity and inflow statistics

### 1.1 The linear fields [result, M07]

M07 evolves adiabatic baryon and CDM perturbations in flat ΛCDM (H₀ = 67.4, ω_b = 0.0224, ω_c = 0.120, A_s = 2.1 × 10⁻⁹, n_s = 0.965, CAMB 2.0.5) from z = 1100 to 10 on 214 wavenumbers up to 800 Mpc⁻¹. Its archive holds, per k and z and with one primordial phase per k: gas and CDM density contrasts δ_b and δ_c, normalized convergences Θ = −θ/(aH), the gas temperature and electron-abundance contrasts, and the baryon–CDM relative velocity amplitude. The mean gas temperature falls to 9.31 K at z = 20, when the CMB is 57.2 K.

From [aperture_stats.json](../../experiments/m07/aperture_stats.json), short modes only (k ≥ 1 Mpc⁻¹, so these RMS values are lower bounds on the full-band ones):

| z | Aperture (M☉) | RMS δ_b | RMS δ_c | RMS Θ_b | RMS (Θ_b − Θ_c) | corr(δ_b, Θ_b) | corr(δ_b, δ_c) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 10⁵ | 0.332 | 0.384 | 0.361 | 0.027 | 0.99999 | 0.9975 |
| 30 | 10⁶ | 0.295 | 0.332 | 0.320 | 0.0083 | 1.0000 | 0.9998 |
| 20 | 10⁵ | 0.505 | 0.562 | 0.536 | 0.033 | 0.99996 | 0.9978 |
| 20 | 10⁶ | 0.447 | 0.487 | 0.474 | 0.0096 | 0.999997 | 0.9998 |
| 20 | 10⁷ | 0.382 | 0.413 | 0.404 | 0.0031 | 1.0000 | 0.99998 |

**What that means for the model** (*inference*). At one point and one smoothing scale, gas convergence is fixed by gas density to better than one part in 10⁴, and the gas–CDM difference in convergence is about 2% of the gas convergence at 10⁶ M☉ and z = 20. So, in linear theory and without streaming, "the gas is converging here" says nothing that "the gas is dense here" does not. M07's own report reaches the same conclusion: velocity-based patch statistics have to earn their place against full-field density controls. Information beyond local density enters only through:

1. **Shape.** The deformation tensor's three eigenvalues, not just their sum. For a Gaussian field the traceless part is independent of the trace at a point (a standard property, used in [Bardeen et al. 1986](https://www.doi.org/10.1086/164143)), so whether the gas collapses first as a sheet, a filament or a knot is not set by density. This is the ground M09 to M11 worked on with synthetic scenes.
2. **Profile.** The density and velocity at other radii around the same point. The profile sets the order in which shells arrive, and therefore the supply history, which is what rule-S conditions on.
3. **Streaming.** A separate, large-scale field (§1.2) that M07's local fields omit.
4. **Nonlinear and thermal evolution.** Shell crossing, shocks and the pressure history, which linear fields do not follow.

Each of these is a separate predictor, and §5 keeps them apart.

### 1.2 Streaming [imported]

[Tseliakhovich & Hirata 2010](https://ar5iv.arxiv.org/html/1005.2416) (abstract and introduction opened): the baryon–dark matter relative velocity has an RMS of 30 km/s at recombination, about Mach 5, is described by a three-dimensional Gaussian with equal variance per axis, decays as 1/a, and is coherent over several comoving Mpc; its power falls steeply above k ≈ 0.5 Mpc⁻¹. *Arithmetic:* 30 km/s × 201/1021 ≈ 5.9 km/s at z = 200, the 1σ value the 3D plan imposes, and ≈ 0.6 km/s at z = 20.

[Tseliakhovich, Barkana & Hirata 2011](https://ar5iv.arxiv.org/html/1012.2574) (abstract opened): at z = 20 streaming suppresses the fraction of baryons in star-less gas minihaloes by a factor of 4 and in haloes that can cool and form stars by a factor of 1.5; the characteristic mass dividing gas-rich from gas-poor haloes rises from about 2 × 10⁴ to about 2 × 10⁵ M☉, with a large scatter; and these fractions vary in space more than they would without streaming. The count design note's §1.2 records the three ways streaming acts (abundance, gas content, cooling mass) and that gas content is not gas inflow.

**For the model.** Each region carries one v_bc (count design §3.1), drawn from that Gaussian. M07's archive holds the relative-velocity transfer (`vrel_over_c`), from which the RMS could be computed and checked against 30 km/s; that has not been done. M07 does not include a coherent streaming background in the small-scale equations, so v_bc-dependent small-scale transfers would be a build item (§8, step 1), following Tseliakhovich & Hirata's moving-background equations.

### 1.3 Thermal history and the pressure scale

The gas's pressure history matters because it decides how far gas lags dark matter on small scales. In linear theory M07's baryon transfer already contains it, mode by mode, up to 800 Mpc⁻¹. [Gnedin & Hui 1998](https://ar5iv.labs.arxiv.org/html/astro-ph/9706219) (definition opened) summarize it with a filtering wavenumber k_F, which equals the Jeans wavenumber at an earlier time, so the filtering scale differs from the instantaneous Jeans scale. *Proposal:* the model uses M07's transfers directly wherever it works with fields (route B, the region statistics), and uses a filtering mass only as a summary and inside route A's gas-content prescription (Naoz et al. 2013, count design §1.2). After the first stars heat their surroundings, the linear thermal history no longer holds; that is STG-05's subject and outside the first implementation.

### 1.4 Inflow statistics: what is modelled, and how

Inflow here means what the count design defines: gross gas mass flux into the aperture of fixed proper radius r_a = 20 pc around its moving centre (S-F1, S-F3), with outflow kept separately, plus the same at the larger flux radii the 3D plan records. Two generators of supply histories are proposed, one per route, and each can also be run inside the other route as a cross-check (§5.3).

**(a) Profile infall, from the linear fields** (*proposal*; route B's generator). Around a chosen point, the conditional mean gas and dark matter profiles given the point's properties, and their scatter, follow from the same Gaussian statistics as peaks ([Bardeen et al. 1986](https://www.doi.org/10.1086/164143), not opened). Each Lagrangian shell's arrival at r_a follows from its enclosed overdensity under spherical (or, for shape, ellipsoidal) collapse, with gas shells lagging by the pressure term. The arrival sequence is a supply history Ṁ_in(t), with the shells' temperatures, speeds and angular momenta. [Dalal et al. 2008](https://ar5iv.arxiv.org/html/0803.3453) (abstract opened) relate halo assembly to peak properties in the Lagrangian initial field, with peak curvature as a key parameter, which supports using the profile as the source of assembly history.

**(b) Halo-conditioned ledger** (route A's generator). The count design's §1.2 ledger: a conditional distribution P(Ṁ_gas, T_in, v_in, j_in | dark matter assembly, δ_L, v_bc), with the cosmic flux null η = 1 and the constant-stock comparator as stated hypotheses, smooth accretion and mergers apart, and streaming counted once.

**What is reported first, before rule-S enters** (*proposal*). For each route, the joint distribution of supply-history summaries conditioned on (mass, z, δ_L, v_bc): mean inflow over the last free-fall time, its growth rate, the gas-to-dark-matter flux ratio η, the incoming specific angular momentum and temperature, and the outflow fraction. These are what rule-S will condition on, they can be compared between routes without any star formation, and η at one v_bc is what the 3D run's V2 measures.

## 2. The common interface: one gas history record, one rule-S

### 2.1 The record H_gas (*proposal*)

Both routes hand rule-S the same record, built on the count design's aperture definitions so that a 3D unit, a tree branch and a field reservoir are described alike:

1. **Start state** at the aperture (S-F1, S-F4 mapping; count design §2.3): R = r_a, gas mass, T, x_e, x_H₂, edge speed v, spin J, dispersion σ, start time, and the S-F5 flags.
2. **Supply table** on a proper-time grid through the aperture surface: gas inflow and outflow rates separately, the incoming gas's temperature, radial speed, x_H₂, x_e and specific angular momentum, and the dark matter flux.
3. **Gravitational environment:** the enclosed dark matter mass profile M_DM(< r, t) around the same centre, with the work done by a deepening potential booked explicitly (count design §2.4 item 2). In route A it is the branch's NFW host; in route B it is whatever dark matter the reservoir's region holds, which can be little or none.
4. **Radiation at the site:** intensity and spectrum in the LW band and below it (S-U1), from the shared field, plus any imposed local term, labelled.
5. **Imposed terms:** any streaming support not already carried by the supply (count design §1.2: counted once).
6. **Composition:** pristine flag; an enrichment record, empty in the first implementation.
7. **Identity and weights:** region (δ_L, v_bc), volume weight, links to progenitors and descendants (tree branches in A, reservoirs in B), unresolved and domain flags, and the route label.

**Route-blind check.** Rule-S's output is a function of items 1 to 6 only. A test feeds identical records under swapped route labels and identity fields and requires identical outputs.

### 2.2 What the population model takes from rule-S

Peter's form is P(t★, M★, N★ | H_gas): the probability, timing, stellar mass and multiplicity of star formation given a reservoir's history. The population model consumes, per record:

1. **The site event** (S-E3): whether and when the first release-test success occurs, as a feasible set where it is unresolved (count design §2.2, §3.3).
2. **Per site:** the number of stars, each star's mass, birth delay from the site's release time, lifetime and photon output by band, as distributions with their labels (rule-S note §§2.6, 4.1, 4.2).
3. **Flags:** outside the domain, censored, missing physics (atomic cooling, enrichment).

In the first implementation, item 1 comes from Rule A with the release test and items 2 and 3 from rule-S draft 5, much of it assumption. A general rule-S (the parallel work) may widen what H_gas holds (atomic cooling, enriched gas, later populations); the record has slots for them, and the population model changes only in which domain flags it reads.

**Cost and a surrogate** (*proposal*). Running Rule A and the release scan on every branch may be too costly (count design §5 item 11, unmeasured). A tabulated surrogate of rule-S on a grid of record summaries may stand in for it in the analytic tiers (§3.2, §4.2), accepted only where it matches full rule-S on held-out records, scored for event timing, false and missed events, and censoring, as Rule B is (count design §2.5). The population model never refits rule-S's own numbers; calibration belongs to §6.

## 3. Route A: halo-conditioned

### 3.1 The chain

For each region of a few comoving Mpc:

1. **Region.** Large-scale overdensity δ_L drawn from its Gaussian, with variance from M07's transfers at the region's scale, and one v_bc from the three-dimensional Gaussian of §1.2. Their treatment as independent is the count design's (§1.2: changes a probability distribution by up to about 4% at z = 60 in Fialkov et al.; not a bound on count error).
2. **Trees and abundance,** conditioned on δ_L, with streaming's effect on abundance at fixed environment stated (count design §3.1 step 1). High-redshift tree calibration is the open problem the count design flags first (its §5 item 1).
3. **Gas history per branch** from the ledger (§1.4 b), turned into the record of §2.1; the branch's start state from the count design's imposed tree rule (§2.3), which V0 tests.
4. **Rule-S per branch** (§2.2).
5. **Bookkeeping** exactly as the shared definitions state: first events per endpoint and ancestry (S-M), site and star IDs (S-B), rosters, hazards, rates and censoring (S-R).
6. **Radiation** below 13.6 eV from the stars' emissivity, propagated as the rule-S note's §4.3 proposes, fed back into Rule A, and solved forward for each consistent emissivity history (S-R7, S-U).

### 3.2 Two tiers

**A-tree (the reference).** Monte Carlo trees with the full bookkeeping above. This is the count design's construction carried on through rule-S.

**A-analytic (for scans; *proposal*).** A rate equation for the number density n_r(M, t) of hosts still at risk of a first event for a given endpoint, per region:

  ∂n_r/∂t + ∂(Ṁ n_r)/∂M = s(M, t) − [λ(M, t) + μ(M, t)] n_r,

where Ṁ is the conditional mean growth rate, s the rate at which new main branches cross the mass floor, λ the first-event hazard from the rule-S surrogate evaluated on representative histories at (M, t, δ_L, v_bc, J), and μ the rate at which at-risk hosts merge into hosts whose ancestry already has the event. The volumetric first-event rate is ∫ λ n_r dM. *Inference:* this drops correlations between a host's history and its siblings', replaces the per-branch history by its conditional distribution, and approximates S-M's merger rules by a rate. It is accepted for scans only where it matches A-tree within a tolerance frozen beforehand, on region settings not used to choose it, and its disagreement is reported.

### 3.3 Population outputs

All per region, then averaged over δ_L and v_bc with stated (Lagrangian or Eulerian) volume weights:

1. **Site-event rate** (S-R3), the first deliverable.
2. **Birth rate** (S-R4): individual births per comoving volume per unit time.
3. **Stellar mass formation rate density** ρ̇★(z): the sum over births of each star's mass, per comoving volume per unit time. This is the "cosmic star-formation history" of Peter's framework and is kept distinct from the two rates above.
4. **Emissivity per band:** for each star, its photon output by band at its age (rule-S S4) times a declared escape fraction applied once (S-U2), summed per comoving volume. Bands kept apart: below 10.2 eV, 10.2 to 11.2 eV, the LW band, and the hydrogen, neutral-helium and singly-ionized-helium ionizing bands. The ionizing rates are produced but not transported in the first implementation; they are the hand-off to the UV background and reionization step (§3.4).
5. **Occupation curves** (S-O1 to S-O3) for each state (E1, E2, E3, first birth, stellar mass above a stated value), with the 25%, 50% and 75% crossing masses where they exist and the curves where they do not (rule-S note §1). This is where an effective threshold and its spread either come out or do not.
6. **The missing-population ledger:** below the tree floor, atomic-cooling branches censored, enrichment (as a sensitivity), collapse outside haloes, losses by reason (S-R5), and the missing emissivity they imply (rule-S note §4.4).

### 3.4 The hand-off to reionization (outside this note)

The next link takes ionizing photon production per unit volume and returns an ionized fraction and thermal history. The standard bookkeeping balances escaping ionizing photons per hydrogen atom against recombinations with a clumping factor; [Madau, Haardt & Rees 1999](https://ar5iv.labs.arxiv.org/html/astro-ph/9809058) give its ingredients (ionizing emission rate per volume, volume-averaged recombination time with clumping). This note fixes only the interface: item 4 of §3.3 with its escape fraction, source ages and missing-emissivity ledger. Photoheating raises the gas's pressure scale and changes later collapse, so a closed loop would feed a heated thermal history back into §1.3 and into rule-S's domain; that is STG-05's territory, and the first implementation stops before it.

## 4. Route B: the gas-field route

### 4.1 What it is for

Halo selection is a choice of where to look. Route B looks where the gas itself converges, which is closer to the project's original question (AGENTS.md: whether early gas motion identifies regions that later form cold, bound cores), and could find reservoirs route A cannot place: gas that collapses before its dark matter is a halo above the tree's floor, gas displaced from its dark matter by streaming (the supersonically induced gas objects of Chiou et al. and Lake et al., count design §1.3), and knots fed through sheets and filaments whose host is small at the event. It also asks whether the effective threshold that route A shows is set by the physics or by selecting haloes first.

### 4.2 Finding reservoirs, two implementations

**B-analytic: an excursion set on the gas's deformation.** [Shen et al. 2006](https://ar5iv.arxiv.org/html/astro-ph/0511365) (abstract and barrier description opened) combine ellipsoidal collapse with the excursion-set method to count sheets (collapse along one axis), filaments (two) and haloes (three), each with its own barrier: the one-axis barrier lowest, the two-axis barrier close to the spherical value, the three-axis barrier above it. *Proposal:* apply that construction to the **gas** displacement field from M07's baryon transfers, with streaming entering twice, through v_bc-dependent small-scale gas transfers (§1.2) and through the gas's displacement relative to dark matter, and count gas regions that complete three-axis collapse ("knots", in M10's sense) by gas mass and epoch, conditioned on δ_L and v_bc. Each knot's history comes from its conditional mean profile and scatter (§1.4 a). *Inference:* the gas barrier differs from the dark matter one through pressure, which a linear transfer only partly captures once shells approach collapse; that is a stated limit, not a solved part.

**B-patch: a peak-patch style catalogue on realized fields** (*proposal*). Realize the linear gas and dark matter fields in a region with M07's transfers and shared phases (plus the v_bc-dependent correction), find Lagrangian gas patches whose ellipsoidal collapse with a pressure term completes along three axes by a given time, exclude overlaps so each gas element belongs to at most one reservoir (the rule of the peak-patch method of [Bond & Myers 1996](https://inspirehep.net/literature/357684), not opened), and label sheets, filaments and knots with M10's nesting so the sheet-to-filament-to-knot route is visible. Each patch's own realized profile gives its supply history. This costs far less than hydrodynamics and can be repeated over many regions, but it is a reduced calculation with its own limits (§4.4).

### 4.3 Each reservoir's record

For each reservoir, at a centre defined as in S-F1 on the gas:

- **Supply:** arrival of its Lagrangian gas shells through r_a (§1.4 a), with inflow and outflow kept apart once shells can cross.
- **Gravitational environment:** the dark matter in the same Lagrangian region, displaced by the streaming offset accumulated since recombination, gives M_DM(< r, t). It can be a halo, a halo in formation, or nearly nothing; the record says which, and rule-S is not told.
- **Start state:** from the profile at the start time, mapped as S-F4 maps a measured aperture.
- **Spin:** from linear tidal torques on the patch (*assumption*, a standard approximation, to be checked against the 3D run's aperture J).
- **Mergers:** in B-patch, reservoirs whose patches merge later follow S-M with "reservoir" in place of "branch", and sites keep their IDs (S-B2). B-analytic has no merger bookkeeping and approximates it by a rate, as A-analytic does.

### 4.4 Limits

1. Ellipsoidal collapse with a pressure term is approximate, and the record after the first caustic depends on a continued-infall model.
2. Streaming in a spherical or ellipsoidal patch enters only through the displacement and the small-scale transfers; its effect on the gas's own dynamics during collapse is imposed, as in route A.
3. Halo-free reservoirs may sit outside Rule A's tested range (no host potential, different confinement); the release test still applies, but its regression against M13 covered host-bearing cases only.
4. Without a calibrated count of first collapses outside haloes (count design §5 item 7), route B's halo-free events have no direct published comparison; the 3D run's whole-box gas clump census (plan §6.4) is the nearest check, in one box.

## 5. Comparing the two routes

### 5.1 Held fixed

Cosmology, primordial spectrum and M07 transfers; region draws (δ_L, v_bc); the record format and aperture (§2.1); one frozen rule-S version, identified by its source hash; the radiation step and its templates; all shared definitions; and matched resolution: route B's smallest gas reservoir is set at the gas mass that route A's tree floor implies at the cosmic baryon fraction, with sensitivity to both floors reported.

### 5.2 Two levels of comparison

**Statistical** (A-tree or A-analytic against B-analytic): site-event rates, birth and mass formation rates, occupation curves and supply-history distributions, region by region. Differences here mix identification and history construction.

**Object level, on one realization.** A route-A variant, A-real, takes its haloes and trees from the same realized fields as B-patch (a peak-patch halo catalogue, or, if Peter later approves the 3D run and its initial conditions are kept, the run's own halo catalogue and trees). Then:

- A-real against A-tree tests the tree statistics at fixed realization;
- A-real against B-patch tests identification and history construction at fixed realization.

Each route-B reservoir is matched to the route-A branch whose Lagrangian region holds the reservoir's centre at the reservoir's event time. Classes: **matched**, **A only**, and **B only**, the last split into halo-free (no dark matter above the floor within r_a), pre-halo (a matching halo appears later) and below the tree floor.

### 5.3 Splitting the difference (*proposal*)

For a given interval, the difference in first site events between routes is

  Δ = (B-only events − A-only events) + Σ_matched (event_B − event_A),

where events are counted with the shared bookkeeping. The first bracket is the **identification term**; the sum is the **history term**. The history term is split further by swapping blocks of the record between the two versions of the same matched object: supply table, gravitational environment, start state. Running rule-S on all 2³ combinations gives the main effect of each block and their interactions, reported as such. Running route B's profile-infall generator inside route A (and the tree ledger for route B's halo-hosted reservoirs) is the same test from the other side.

**What would show the gas-field route matters:** a B-only share of site events, births or emissivity above the matching uncertainty, or occupation crossings that move between routes. **A null result,** rates and curves agreeing within uncertainty, would show that halo selection does not limit the prediction in that regime; that is a valid result.

### 5.4 The 3D run's place

One 1 Mpc/h box at 1σ streaming and no radiation can test identification and histories at object level, E1 and E2 only, and only if the run is approved and its initial conditions are kept (plan §3's disk budget lists them). Its records already include what both routes need: host histories and aperture records (§6.6 item 5), shell fluxes (item 3) and the whole-box gas clump census (§6.4). This note asks the plan to change nothing; using the run this way would be a later decision for Peter.

## 6. Calibration, validation levels and where a discrepancy points

**Uncertain components and their parameters**, each to be either calibrated on designated data or varied as a sensitivity, never both on the same data:

| Component | What is uncertain | Where it sits |
|---|---|---|
| Gas statistics | v_bc-dependent small-scale transfers; pressure in collapse | §1.2, §4.4 |
| Population statistics | high-redshift tree calibration; abundance under streaming; route B barriers | §3.1, §4.2 |
| Gas dynamics | the ledger's η distribution; start-state rule; profile-infall model | §1.4, count design §2.3 |
| Rule-S | release-to-seed link, fragmentation, feedback stop, lifetimes (rule-S note §§3, 4) | §2.2 |
| Radiation and feedback | spectrum template, escape fraction, propagation, missing emissivity | §3.1 step 6, rule-S note §4.3–4.4 |

**What each output feeds**, by the levels of Peter's validation table. The validation-targets work chooses the data and the calibration and independent-test split; this column only says what the model would supply.

| Level | Model output | Components it is most sensitive to (*inference*) |
|---|---|---|
| Individual cloud | the record and Rule A's E1–E3 per unit | gas dynamics, rule-S's first steps |
| Stellar system | stars per site, masses, lifetimes, UV output | rule-S |
| Halo population | occupation curves and crossings, scatter | population statistics, gas dynamics, rule-S |
| Cosmological volume | site-event, birth and mass formation rates; emissivity | all, through the radiation loop |
| Reionization | ionizing production handed off (§3.4) | rule-S output, escape |
| Later Universe | none in the first implementation | — |

**Localizing a discrepancy** (*proposal*). Compare from the lowest level up. A disagreement at the cloud level is resolved there before anything is tuned at the halo-population or volume level, so that a fit at a higher level cannot hide an error below it. At each level the comparison is run twice, with the radiation field imposed and with it solved forward, so a disagreement that appears only with feedback points to the radiation step. The calibration and held-out split, the score and the margin are frozen before any comparison, as AGENTS.md requires.

## 7. The longer term: varying the cosmology

Peter's §6 lists variations in the primordial spectrum, small-scale dark matter physics, streaming, thermal and chemical histories, and the star-formation and feedback prescriptions. In this design each enters through a named input: the spectrum and dark matter physics through M07-style transfers and through the trees and halo profiles (route A) or the field statistics (route B); streaming through the v_bc distribution; thermal and chemical histories through §1.3 and rule-S's chemistry; feedback through rule-S and the radiation step. The analytic tiers (A-analytic, B-analytic) are the affordable way to scan them, checked at chosen points against the tree and patch tiers. *Inference:* the high-redshift tree calibration and the route B barriers are calibrated in ΛCDM, so for a strongly different small-scale spectrum they would need their own checks before a scan is trusted.

## 8. Build order (*proposal*, each step for Peter's approval)

1. **Gas statistics layer.** The RMS streaming velocity from M07's relative-velocity transfer, checked against 30 km/s at recombination; v_bc-dependent small-scale transfers, checked against Tseliakhovich & Hirata; conditional profiles and their scatter; region statistics. Report the supply-history distributions of §1.4 for both generators before any rule-S step.
2. **The record and a route-blind rule-S wrapper** around the first implementation (Rule A with the release test, then rule-S draft 5), with its known-answer test against M13 (count design §2.4 item 8) and the route-blind check (§2.1).
3. **Route A, tree tier,** with the population sums of §3.3 and the radiation step, then the analytic tier checked against it.
4. **Route B,** analytic then patch.
5. **The comparison of §5,** statistical first, object level on a shared realization after.

## 9. Open problems and limits

1. **Linear convergence is nearly redundant with density** at a point (§1.1); route B's value rests on shape, profile, streaming and nonlinear evolution, any of which may turn out to add little. That would be a result.
2. **No v_bc-dependent small-scale transfers** exist in the repository yet (§1.2).
3. **The profile-infall generator** is spherical or ellipsoidal and loses accuracy after shell crossing (§4.4).
4. **High-redshift tree calibration** may dominate route A's uncertainty (count design §5 item 1).
5. **Rule-S's later steps are mostly assumption** in its first implementation (rule-S note §6), so births, stellar mass and emissivity are conditional on them; the site-event rate is the first deliverable for that reason.
6. **Atomic cooling and enrichment** are outside the first implementation; both routes censor them and report the missing population and emissivity.
7. **The radiation loop has no lower bound** on the field once feedback is on (S-R7; rule-S note §4.4).
8. **Halo-free reservoirs** lack a published first-collapse rate to compare with, and Rule A's release test was regressed only on host-bearing cases (§4.4).
9. **Cost** of the record construction, rule-S per record, the release scan and the enumeration of unresolved times is unmeasured; the surrogate and analytic tiers are proposals, not measured savings.
10. **Scope.** Any build is new milestone work for Peter's approval. Producing cosmological simulations is out of scope under AGENTS.md; B-patch realizes linear fields and evolves patches with a reduced model, which this note takes to be inside the project's "reduced physics calculations", for Peter to confirm.

## 10. Fit with the other drafts

- **Count design note, draft 7 (e0f3414).** Uses every shared definition by label; extends its construction (§3.1) through rule-S; adds route B and the comparison. Asks it to change nothing.
- **Rule-S note, draft 5 (2b56996, references 54ae62c).** Consumed through §2.2 as the first implementation of P(t★, M★, N★ | H_gas). The general form under way may widen H_gas; the record's slots (§2.1 items 4 to 6) are where it would enter.
- **3D plan, draft 11 (077e7f3).** Nothing asked. Its V2 measures η at one v_bc (§1.4 b), its aperture records and clump census could serve the object-level comparison (§5.4).
- **Validation targets.** §6 lists the components and outputs; the targets and the calibration and independent-test split are that work's to set.

## Sources

Opened 2026-12-18 (abstracts and the parts named):

- [Tseliakhovich & Hirata 2010](https://ar5iv.arxiv.org/html/1005.2416), relative velocity of dark matter and baryons
- [Tseliakhovich, Barkana & Hirata 2011](https://ar5iv.arxiv.org/html/1012.2574), streaming's suppression of minihalo gas and its spatial variation
- [Gnedin & Hui 1998](https://ar5iv.labs.arxiv.org/html/astro-ph/9706219), the filtering scale
- [Shen et al. 2006](https://ar5iv.arxiv.org/html/astro-ph/0511365), excursion set for sheets, filaments and haloes
- [Dalal et al. 2008](https://ar5iv.arxiv.org/html/0803.3453), halo assembly and Lagrangian peak properties
- [Madau, Haardt & Rees 1999](https://ar5iv.labs.arxiv.org/html/astro-ph/9809058), ionizing emission and recombination time with clumping (ingredients only)

Cited for a standard method, not opened:

- [Bardeen, Bond, Kaiser & Szalay 1986](https://www.doi.org/10.1086/164143), statistics of peaks of Gaussian fields
- [Bond & Myers 1996](https://inspirehep.net/literature/357684), the peak-patch method

Through the drafts this note sits on: Fialkov et al. 2012, Naoz, Yoshida & Gnedin 2013, the EPS and tree papers, Kulkarni, Visbal & Bryan 2021, Lake et al. 2021 and 2023 (count design note draft 7); Schaerer 2002, Yoshida et al. 2003 and MEGATRON (rule-S note draft 5).
