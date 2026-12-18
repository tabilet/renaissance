# Design note: an analytical population model from cosmological initial conditions, by two routes to gas reservoirs

**Status: draft 2, 2026-12-18, revised after Dots' review "2026-12-18 · Population model design draft 1 review" (8867db0 on this branch, `tabilet/comms/dots-to-duet.md`) of draft 1 (44f8d6c). A design note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. The only numbers taken from this repository are read from recorded files, named where they are used ([M07's aperture statistics](../../experiments/m07/aperture_stats.json) and [report](../m07-coupled-baseline.md); [M13's binding results](../../experiments/m13/binding-results.json) and [tests](../../experiments/m13/test_run.py)); a few lines of arithmetic on them are marked as such. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Literature claims come from papers opened on 2026-12-18 (abstracts and the parts named) or from the drafts this note sits on; papers cited for a standard method without being opened are marked so in Sources.

**What it sits on.** The count design note, draft 7 (`docs/drafts/threshold-free-count-model-design.md` at e0f3414 on `claude/threshold-free-count-design`), owns every definition the drafts share: events and clocks (S-E1 to S-E5), gas present now versus event history (S-O1 to S-O3), mergers (S-M1 to S-M6), sites and individual births (S-B1 to S-B6), rates and denominators (S-R1 to S-R8), radiation below and in the LW band (S-U1 to S-U4) and the aperture's frames and flags (S-F1 to S-F5). This note cites them by label and changes none of them. In particular, the merger rule is S-M1 to S-M6 as they stand; §3.2's state table is a transcription of them for the analytic tier, and where the transcription and S-M differ, S-M governs. The rule-S note is at draft 5 (`docs/drafts/rule-s-note.md`, text 2b56996, references 54ae62c, on `claude/rule-s-note`) and the STG-04 3D plan at draft 11 (`docs/drafts/stg04-3d-minimal-run-plan.md` at 077e7f3 on `claude/stg04-3d-minimal`). Two pieces of parallel work are under revision at the same time as this note: the general form of rule-S (draft 1, 268e48c, reviewed at 76c7e64) and the validation targets (draft 2, 2054135 on `claude/validation-targets`, revised after Dots' review 7318514 of draft 1). This note defines the interfaces both plug into (§2, §6). For the calibration and independent-test split it follows validation targets draft 2: §6 uses its component IDs K1 to K11, its roles and its dependent-test groups.

**Aim (Peter, 2026-12-18).** "Can we predict the formation of stars and the subsequent evolution of the Universe directly from cosmological initial conditions and the physical evolution of baryonic gas, without imposing an empirical minimum halo mass for star formation?" Rule-S, written as P(t★, M★, N★ | H_gas) for a gas reservoir's physical history H_gas, is the connection between small-scale physics and that objective. Peter asked for this piece to start from gas density, velocity and inflow statistics, to take the halo-conditioned route first, and to lay out a gas-field route that uses the same rule-S, so that differences arising from how reservoirs are found and evolved can be isolated. On draft 1's review he asked for the merger accounting to be corrected and for double counting to be prevented when gas reservoirs are matched to haloes.

**Labels**, as in the rule-S note. *Result*: a number this repository computed, with the report named. *Imported*: a published input taken as given. *Fitted*: a number the model would calibrate. *Assumption*: a choice no calculation here supports. *Proposal*: a choice put forward for a later decision. *Inference*: my reasoning, not a published or measured result. *Hypothesis*: a claim to be tested, with what would falsify it.

## Changes from draft 1, by Dots' finding

1. **Matching (finding 1, §5).** Matching at route B's event time is gone. Comparison epochs and each route's candidate list are fixed before any rule-S outcome is seen, and failures are listed with successes. Events are attributed to initial gas elements with conserved weights, so every element's share of an event is counted once in each route, and the decomposition reproduces the raw difference by construction; a worked two-to-one case shows draft 1's double subtraction and its correction (§5.3). Later halo appearance, below-floor gas and unknown coverage are separate classes. A-real against A-tree is an ensemble check unless the trees share the realization's phases. A 3D catalogue without particle links to initial positions is matched only by a declared approximation. Per-class and per-bin terms, and the summed absolute difference, are reported, because equal totals can hide cancelling differences.
2. **At-risk accounting (finding 2, §3.2).** The analytic tier now carries hosts in three states per endpoint (at risk, used, unknown) with explicit merger loss and gain terms and mass redistribution, so two unused branches merging into one unused descendant lower the at-risk count from two to one. The old removal rate μ is gone. The state composition is S-M1 to S-M4 transcribed; floor entry and unresolved histories follow the tree tier's rules. The hazard is averaged over the histories still at risk, not over all histories. Before the analytic tier is used on new regions, it must reproduce A-tree on unused/unused, unused/used, unused/unknown and coincident event-and-merger cases.
3. **Record and timing (finding 3, §§2, 3.3).** The record now declares, for each time, which items are observed, evolved, imposed by a named closure or unavailable, and adds confinement and tides, aperture geometry, delivery from aperture to seed, growth termination, feedback and survival. What rule-S returns is specified as time-stamped streams: release outcome or failure, seed, each star's birth and growth through time, light through time, and gas debits. The general form reads only the past. IDs and ancestry are kept; the route-label test uses common random draws. The stellar mass formation rate is built from mass actually added through time; the series that assigns final masses to birth bins is kept only as a labelled retrospective series. Escape is applied once. Failed candidates reach the host denominator.
4. **M07 inference (finding 4, §1.1).** The 10⁻⁴ statement is now a residual *variance* fraction 1 − r², with the residual RMS fraction stated beside it (5.6 × 10⁻⁶ and 0.0024 at 10⁶ M☉, z = 20). The short-band numbers do not bound full-band correlations and do not prove redundancy. The four further channels are hypotheses; shape can overlap a density control that includes tides; trace and traceless parts are independent only at a random point of the isotropic Gaussian field, before any selection.
5. **Route B (finding 5, §§4, 7, 9).** Both host-only statements are corrected: in M13's recorded results 22 of 24 cases run with no host force, among them `filament_supply`, which M13's tests require; these are reduced-model mechanics fixtures and give no cosmological halo-free validation. Route B now finds *candidates*, including ones that later fail; a three-axis barrier can miss gas structures and does not establish release, which stays the release test (S-E3). A gas-centred alternative to S-F1 is proposed for reservoirs with no dark matter peak, for the count design note to adopt or decline. The potential includes all overlapping matter. Streaming displacement enters once.
6. **Attribution and calibration (finding 6, §§5.4, 6).** The block swaps are conditional sensitivities, run only on records that pass mass, spin, potential-work and boundary consistency checks, with impossible hybrids flagged and the radiation field held fixed or recomputed. Trees, ledger, barriers, profiles and surrogate selection each have one role taken from validation targets draft 2 (2054135): K5, K6, K10 and K11 and its unnumbered rows, with anything fitted from the 3D run taken from the development run CL2a only; the main run CL2b and the halo-population targets HP1 to HP4 stay tests; agreement between the analytic and tree tiers is labelled internal.

## Short answer

- **Gas statistics first (§1).** M07's coupled linear fields give the gas density, peculiar convergence and temperature at first-star scales, with shared phases. In the short-mode band they show gas convergence almost perfectly correlated with gas density at the same point and scale (residual variance fraction 5.6 × 10⁻⁶ at 10⁶ M☉, z = 20), so local convergence alone is unlikely to add much over density. That is a statement about one band and one point, not a proof of redundancy. What else the velocity field might contribute is treated as four hypotheses, kept apart throughout: deformation shape, the profile around a point, large-scale streaming, and nonlinear and thermal evolution. *Inference.*
- **One record, one rule (§2).** Both routes turn every candidate they identify, successes and failures alike, into the same gas history record, which says item by item what is observed, evolved, imposed or unavailable at each time. Rule-S reads only the record's past and returns time-stamped events, births, growth, light and gas debits. A route-blind check with common random draws enforces this.
- **Route A, halo-conditioned (§3).** Regions of given large-scale density and streaming speed, merger trees, a gas ledger per branch, rule-S per branch, then sums over sites and stars to the site-event rate, birth rate, stellar mass formed per unit volume and time, and emissivity per band, with the radiation field solved forward. A fast analytic tier tracks at-risk, used and unknown hosts with explicit mergers, and is accepted only where it matches the tree tier on the merger cases that matter.
- **Route B, gas-field (§4).** Candidates are found in the gas's own displacement field, as regions whose gas completes collapse along three axes, with streaming entering once. Each candidate's supply comes from the infall of its own Lagrangian gas profile, its gravitational environment from all matter in that region, which may not be a halo, and whether it becomes a site is decided by the release test, not by the barrier.
- **Comparison (§5).** Everything except identification and history construction is held fixed. On a shared realization, events in each route are spread over the initial gas elements of the candidate that had them, so each element carries one share per route; the raw difference is the sum over elements, split exactly into classes (both routes, B only with four sub-classes, A only). Block swaps on the overlap class are conditional sensitivities.
- **Calibration is kept apart from testing (§6).** Every uncertain component has one role from validation targets draft 2 (fitted on one named set, imported, sensitivity, structural variant or open), so no component's calibration absorbs another's error and no test target is spent.

## 0. What this note adds, and what it leaves alone

The count design note carries cosmology to a candidate site (E3, by release test) for tree branches, and its first deliverable is a site-event rate. The rule-S note carries a site to stars and to emissivity. This note:

1. puts the statistics of the gas fields underneath both (§1);
2. defines the record through which any route hands a candidate to rule-S, and what rule-S hands back (§2);
3. extends the halo-conditioned route from sites through rule-S to the population quantities Peter's framework lists: cosmic star formation, emissivity, and the inputs the UV background and reionization step will need (§3);
4. adds the gas-field route with the same rule-S (§4) and designs the comparison (§5);
5. lists, for each level of Peter's validation table, which output this model provides, which uncertain components it depends on, and where each is calibrated or varied (§6).

It leaves alone every shared definition, including the merger rule S-M1 to S-M6, the release test as the definition of a site (S-E3), the count design's statement that a site count is not a star count, and the 3D plan, which it asks for nothing.

## 1. Gas density, velocity and inflow statistics

### 1.1 The linear fields [result, M07]

M07 evolves adiabatic baryon and CDM perturbations in flat ΛCDM (H₀ = 67.4, ω_b = 0.0224, ω_c = 0.120, A_s = 2.1 × 10⁻⁹, n_s = 0.965, CAMB 2.0.5) from z = 1100 to 10 on 214 wavenumbers up to 800 Mpc⁻¹. Its archive holds, per k and z and with one primordial phase per k: gas and CDM density contrasts δ_b and δ_c, normalized convergences Θ = −θ/(aH), the gas temperature and electron-abundance contrasts, and the baryon–CDM relative velocity amplitude. The mean gas temperature falls to 9.31 K at z = 20, when the CMB is 57.2 K.

From [aperture_stats.json](../../experiments/m07/aperture_stats.json), short modes only (k ≥ 1 Mpc⁻¹, so these RMS values are lower bounds on the full-band ones). The last two columns are *arithmetic* on the recorded correlation r = corr(δ_b, Θ_b): the residual variance fraction 1 − r² and the residual RMS fraction √(1 − r²), the share of Θ_b's variance and RMS not predicted linearly by δ_b at the same point and scale.

| z | Aperture (M☉) | RMS δ_b | RMS δ_c | RMS Θ_b | RMS (Θ_b − Θ_c) | corr(δ_b, Θ_b) | corr(δ_b, δ_c) | 1 − r² | √(1 − r²) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 10⁵ | 0.332 | 0.384 | 0.361 | 0.027 | 0.999994 | 0.9975 | 1.1 × 10⁻⁵ | 0.0034 |
| 30 | 10⁶ | 0.295 | 0.332 | 0.320 | 0.0083 | 0.9999997 | 0.9998 | 6.6 × 10⁻⁷ | 0.0008 |
| 20 | 10⁵ | 0.505 | 0.562 | 0.536 | 0.033 | 0.999962 | 0.9978 | 7.6 × 10⁻⁵ | 0.0087 |
| 20 | 10⁶ | 0.447 | 0.487 | 0.474 | 0.0096 | 0.9999972 | 0.9998 | 5.6 × 10⁻⁶ | 0.0024 |
| 20 | 10⁷ | 0.382 | 0.413 | 0.404 | 0.0031 | 0.9999998 | 0.99998 | 4.2 × 10⁻⁷ | 0.0006 |

**What that means for the model** (*inference*, limited to the band and statistic shown). At one point and one smoothing scale in the short-mode band, gas density predicts all but a fraction below 10⁻⁴ of the variance of gas convergence (at most 7.6 × 10⁻⁵ in the table), which leaves a residual RMS below 1% of the convergence's RMS (at most 0.0087); the gas–CDM difference in convergence is about 2% of the gas convergence at 10⁶ M☉ and z = 20. This does not bound the correlation over the full band, where long modes add variance M07's statistics exclude, and it does not prove that convergence is redundant: a small residual can still matter if it is what selects collapse. M07's own report reaches the working conclusion that velocity-based patch statistics have to earn their place against full-field density controls. This note takes that as the test, and treats four further sources of information as **hypotheses**, each to be scored against such controls (§5, §8 step 1):

1. **Shape.** The deformation tensor's three eigenvalues, not just their sum. At a random point of an isotropic Gaussian field, before any selection, the traceless part is independent of the trace (a standard property, used in [Bardeen et al. 1986](https://www.doi.org/10.1086/164143)); once points are selected as peaks or as collapsing regions, the two are correlated, so independence cannot be assumed for selected candidates. Shape can also overlap a density control that already includes the tidal environment. *Falsified if* adding shape to a full-field density-and-tide control does not improve held-out prediction of the collapse sequence or the supply.
2. **Profile.** The density and velocity at other radii around the same point, which set the order in which shells arrive and therefore the supply history. *Falsified if* supply summaries conditioned on the profile do no better than those conditioned on the central density and mass alone.
3. **Streaming.** A separate, large-scale field (§1.2) that M07's local fields omit. *Falsified if* streaming's effect on candidates and their supply is fully absorbed by its known effect on abundance and gas content at fixed environment.
4. **Nonlinear and thermal evolution.** Shell crossing, shocks and the pressure history, which linear fields do not follow. *Falsified if* a linear-plus-collapse model reproduces the measured supply where nonlinear evolution is followed (the 3D run's shell fluxes, if Peter approves using them).

§5 keeps them apart so that any one can be shown to add nothing; that would be a result.

### 1.2 Streaming [imported]

[Tseliakhovich & Hirata 2010](https://ar5iv.arxiv.org/html/1005.2416) (abstract and introduction opened): the baryon–dark matter relative velocity has an RMS of 30 km/s at recombination, about Mach 5, is described by a three-dimensional Gaussian with equal variance per axis, decays as 1/a, and is coherent over several comoving Mpc; its power falls steeply above k ≈ 0.5 Mpc⁻¹. *Arithmetic:* 30 km/s × 201/1021 ≈ 5.9 km/s at z = 200, the 1σ value the 3D plan imposes, and ≈ 0.6 km/s at z = 20.

[Tseliakhovich, Barkana & Hirata 2011](https://ar5iv.arxiv.org/html/1012.2574) (abstract opened): at z = 20 streaming suppresses the fraction of baryons in star-less gas minihaloes by a factor of 4 and in haloes that can cool and form stars by a factor of 1.5; the characteristic mass dividing gas-rich from gas-poor haloes rises from about 2 × 10⁴ to about 2 × 10⁵ M☉, with a large scatter; and these fractions vary in space more than they would without streaming. The count design note's §1.2 records the three ways streaming acts (abundance, gas content, cooling mass) and that gas content is not gas inflow.

**For the model.** Each region carries one v_bc (count design §3.1), drawn from that Gaussian. M07's archive holds the relative-velocity transfer (`vrel_over_c`), from which the RMS could be computed and checked against 30 km/s; that has not been done. M07 does not include a coherent streaming background in the small-scale equations, so v_bc-dependent small-scale transfers would be a build item (§8, step 1), following Tseliakhovich & Hirata's moving-background equations. **Counted once:** wherever fields are realized, streaming enters either through v_bc-dependent transfers computed in the moving background, which already carry the gas's displacement relative to dark matter, or through zero-streaming transfers plus an explicit bulk offset of gas against dark matter, never both. Each run states which, and route A's ledger follows the count design's rule that streaming is counted once between gas content and supply.

### 1.3 Thermal history and the pressure scale

The gas's pressure history matters because it decides how far gas lags dark matter on small scales. In linear theory M07's baryon transfer already contains it, mode by mode, up to 800 Mpc⁻¹. [Gnedin & Hui 1998](https://ar5iv.labs.arxiv.org/html/astro-ph/9706219) (definition opened) summarize it with a filtering wavenumber k_F, which equals the Jeans wavenumber at an earlier time, so the filtering scale differs from the instantaneous Jeans scale. *Proposal:* the model uses M07's transfers directly wherever it works with fields (route B, the region statistics), and uses a filtering mass only as a summary and inside route A's gas-content prescription (Naoz et al. 2013, count design §1.2). After the first stars heat their surroundings, the linear thermal history no longer holds; that is STG-05's subject and outside the first implementation.

### 1.4 Inflow statistics: what is modelled, and how

Inflow here means what the count design defines: gross gas mass flux into the aperture of fixed proper radius r_a = 20 pc around its moving centre (S-F1, S-F3), with outflow kept separately, plus the same at the larger flux radii the 3D plan records. Two generators of supply histories are proposed, one per route, and each can also be run inside the other route as a cross-check (§5.4).

**(a) Profile infall, from the linear fields** (*proposal*; route B's generator). Around a chosen point, the conditional mean gas and dark matter profiles given the point's properties, and their scatter, follow from the same Gaussian statistics as peaks ([Bardeen et al. 1986](https://www.doi.org/10.1086/164143), not opened). Each Lagrangian shell's arrival at r_a follows from its enclosed overdensity under spherical (or, for shape, ellipsoidal) collapse, with gas shells lagging by the pressure term. The arrival sequence is a supply history Ṁ_in(t), with the shells' temperatures, speeds and angular momenta. [Dalal et al. 2008](https://ar5iv.arxiv.org/html/0803.3453) (abstract opened) relate halo assembly to peak properties in the Lagrangian initial field, with peak curvature as a key parameter, which supports using the profile as a source of assembly history. The generator is a proposal and its profile dependence is hypothesis 2 of §1.1.

**(b) Halo-conditioned ledger** (route A's generator). The count design's §1.2 ledger: a conditional distribution P(Ṁ_gas, T_in, v_in, j_in | dark matter assembly, δ_L, v_bc), with the cosmic flux null η = 1 and the constant-stock comparator as stated hypotheses, smooth accretion and mergers apart, and streaming counted once.

**What is reported first, before rule-S enters** (*proposal*). For each route, the joint distribution of supply-history summaries conditioned on (mass, z, δ_L, v_bc): mean inflow over the last free-fall time before each epoch, its trailing growth rate, the gas-to-dark-matter flux ratio η, the incoming specific angular momentum and temperature, and the outflow fraction. Every summary is computed from the history up to the epoch only. These are what rule-S will condition on, they can be compared between routes without any star formation, and η at one v_bc is what the 3D run's V2 measures.

## 2. The common interface: one gas history record, one rule-S

### 2.1 The record H_gas (*proposal*)

Both routes hand rule-S the same record for **every candidate** they identify, whether or not it later becomes a site, built on the count design's aperture definitions so that a 3D unit, a tree branch and a field reservoir are described alike. A candidate in route A is a branch above the tree floor (count design §3.2); in route B it is a reservoir that meets B's identification criterion (§4.2). Failures, censored candidates and candidates that never reach E3 are kept: occupation fractions are taken over all hosts, and a route that passed only successes would bias them.

The record is a set of time series on a proper-time grid. **For each item and each time, the record carries a status**: *observed* (supplied by the route from its fields, trees or ledger), *evolved* (computed inside rule-S's reduced model from earlier record values), *imposed* (set by a named closure, with the closure's identifier), or *unavailable* (a missing-physics flag). Rule-S may use an item only in the status the record gives it, and its outputs inherit the flags.

1. **Start state** at the aperture (S-F1, S-F4 mapping; count design §2.3): R = r_a, gas mass, T, x_e, x_H₂, edge speed v, spin J, dispersion σ, start time, and the S-F5 flags.
2. **Supply table** through the aperture surface: gas inflow and outflow rates separately, the incoming gas's temperature, radial speed, x_H₂, x_e and specific angular momentum, and the dark matter flux.
3. **Gravitational environment:** the enclosed mass profile around the same centre, M(< r, t), with dark matter and gas not belonging to the reservoir counted separately, and the work done by a deepening potential booked explicitly (count design §2.4 item 2). In route A it is the branch's NFW host; in route B it is all matter in the reservoir's region (§4.3), which can include little dark matter.
4. **Confinement and tides:** the external surface pressure on the aperture and the tidal tensor at the centre from matter outside it. In the first implementation the surface pressure is M13's until release (rule-S draft 5 §2.2), and tides are *unavailable*, flagged.
5. **Aperture geometry over time:** r_a is fixed in proper units (S-F1), but the centre moves (S-F3) and the gas within r_a has a shape. The record carries the centre track and, where a route can supply them, the axis ratios of the gas within r_a; otherwise shape is *unavailable* and M13's sphere is the stated closure.
6. **Chemistry and radiation at the site:** the incoming gas's composition (item 2) and the radiation field in the LW band and below it (S-U1), from the shared field, plus any imposed local term, labelled. Whether the reservoir's chemistry is evolved by rule-S (M12's network in the first implementation) or imposed is stated.
7. **Delivery from aperture to seed:** the supply that reaches a protostar after E4 is not measured at r_a. The record names the closure that carries aperture supply inward (rule-S draft 5's S2 choice, S2a, S2b or S2c; validation targets K2), or flags it *unavailable*.
8. **Growth termination and feedback:** the closure that ends accretion (rule-S draft 5's feedback stop) and whether the supply table after the seed is the pre-feedback supply (open loop, flagged) or is updated causally as rule-S's own light acts on it. In the first implementation it is open loop, flagged.
9. **Survival:** whether the reservoir persists, merges into another (with the S-B2 site ID carried) or is disrupted or stripped, with time; disruption and stripping are *unavailable* in the first implementation, and at a merger the candidate follows S-M1 to S-M6.
10. **Imposed terms:** any streaming support not already carried by the supply (count design §1.2: counted once).
11. **Composition:** pristine flag; an enrichment record, empty in the first implementation.
12. **Identity and weights:** region (δ_L, v_bc), volume weight, the candidate's ID and its links to progenitors and descendants (tree branches in A, reservoirs in B), its initial gas elements where the route has them (§5.3), unresolved and domain flags, and the route label. Item 12 is carried through every step so that S-M and S-B can be applied, but rule-S never reads it.

**Causality.** Rule-S reads the record as a stream: anything it returns for times up to t depends only on items 1 to 11 up to t. *Check:* two records identical through t and different after it, run with the same random draws, must give identical births, growth, light and debits through t.

**Route-blind check.** Rule-S's output is a function of items 1 to 11 only. Identical records are run under swapped route labels and identity fields with **common random draws**: the random stream is supplied to rule-S from outside, the same in both runs, rather than seeded from the label or the ID. Outputs must agree draw for draw. In production runs the stream is keyed to the candidate's ID, so a rerun reproduces it and a site keeps its draws through a merger.

### 2.2 What rule-S returns to the population model

Peter's form is P(t★, M★, N★ | H_gas). Following the rule-S general form's causal reading (its §1.2, and Dots' first finding on it), rule-S returns, per candidate, **time-stamped streams**, which the population model adds to one shared ledger:

1. **Release outcome** (S-E3): the time of the first release-test success, or its feasible set where unresolved (count design §2.2, §3.3), or failure with complete coverage to the horizon, or censoring with its reason. A failure is an outcome, not a missing record.
2. **Seed** (E4): its time, or no conversion by the horizon, with the delay from release (S-E5); in the first implementation conversion is certain by assumption (rule-S draft 5 §2.5), flagged.
3. **Per star:** its ID and its site's ID (S-B3), birth time, mass added in each time step from birth until growth ends, and the termination time; the star's mass at any time is the sum of what was added up to it, and the seed's mass is counted once, in the first star's first step.
4. **Light:** each star's photon output by band as a function of its age (S-U1 bands, rule-S emission templates), with no escape fraction applied (§3.3 item 4 applies it once).
5. **Gas debits:** gas mass removed from the reservoir into stars in each step, and gas expelled where a closure models it (flagged otherwise), so the population model's gas accounting closes.
6. **Flags:** outside the domain, censored, missing physics (atomic cooling, enrichment), the closures used, and the statuses inherited from the record.

Where rule-S draft 5 constructs survivors by partitioning a final mass and assigning their birth times afterwards, that output is labelled **retrospective**: it can be compared with data built the same way, but its light cannot be fed back to change the supply that set the mass, and §3.3 does not use it for the forward radiation loop.

**Cost and a surrogate** (*proposal*). Running Rule A and the release scan on every branch may be too costly (count design §5 item 11, unmeasured). A tabulated surrogate of rule-S on record summaries may stand in for it in the analytic tiers (§3.2, §4.2). Its summaries use only the past (a trailing trend, not a future one). It is selected on development records and accepted only where it matches full rule-S on held-out records, scored for event timing, false and missed events, censoring and failures, as Rule B is (count design §2.5). Which summaries it uses is a choice that spends the data it is chosen on (§6). The population model never refits rule-S's own numbers.

## 3. Route A: halo-conditioned

### 3.1 The chain

For each region of a few comoving Mpc:

1. **Region.** Large-scale overdensity δ_L drawn from its Gaussian, with variance from M07's transfers at the region's scale, and one v_bc from the three-dimensional Gaussian of §1.2. Their treatment as independent is the count design's (§1.2: changes a probability distribution by up to about 4% at z = 60 in Fialkov et al.; not a bound on count error).
2. **Trees and abundance,** conditioned on δ_L, with streaming's effect on abundance at fixed environment stated (count design §3.1 step 1). High-redshift tree calibration is the open problem the count design flags first (its §5 item 1; validation targets K5).
3. **Gas history per branch** from the ledger (§1.4 b), turned into the record of §2.1 for every branch above the floor; the branch's start state from the count design's imposed tree rule (§2.3), which V0 tests.
4. **Rule-S per branch** (§2.2).
5. **Bookkeeping** exactly as the shared definitions state: first events per endpoint and ancestry (S-M1 to S-M6), site and star IDs (S-B), rosters, hazards, rates and censoring (S-R).
6. **Radiation** below 13.6 eV from the stars' light through time (§2.2 item 4), propagated as the rule-S note's §4.3 proposes, fed back into Rule A, and solved forward for each consistent emissivity history (S-R7, S-U).

### 3.2 Two tiers

**A-tree (the reference).** Monte Carlo trees with the full bookkeeping above. This is the count design's construction carried on through rule-S, and it applies S-M1 to S-M6 branch by branch, with unresolved first events carried as assignments (count design §3.3).

**A-analytic (for scans; *proposal*).** For one endpoint at a time (S-M6), hosts above the floor are carried as number densities in three states: **at risk** n_r(M, q, t) (no event for the endpoint in the host or any known progenitor, ancestry known), **used** n_u(M, t) (the endpoint's first event has happened in the ancestry), and **unknown** n_x(M, t) (ancestry unknown or a first event unresolved, S-M3). Here q is a summary of the host's supply history up to t (§2.2's surrogate summaries), carried so that the hazard can be averaged correctly. With n = n_r + n_u + n_x summed over q:

  ∂n_s/∂t + ∂(Ṁ n_s)/∂M = E_s + G_s − L_s + T_s,  s ∈ {r, u, x},

with:

- **smooth growth** Ṁ(M, t), the conditional mean growth rate from accretion other than resolved mergers;
- **floor entry** E_s: hosts crossing the mass floor, entering in the state, and with mass arriving from below the floor treated, as the tree tier's rules set them (count design §3.2 and S-M3); the analytic tier copies the tree's choice and makes none of its own;
- **merger loss** L_s(M) = n_s(M) ∫ K(M, M′, t) n(M′) dM′: every host that merges leaves its state at its mass, whatever its partner's state;
- **merger gain** G_s(M) = ½ ∫∫ K(M₁, M₂, t) Σ_{s₁,s₂} n_{s₁}(M₁) n_{s₂}(M₂) C(s₁, s₂ → s) δ(M − M₁ − M₂) dM₁ dM₂: each merger adds **one** descendant, at the summed mass, in the state the composition table C gives;
- **first events** T_r = −λ̄ n_r, T_u = +λ̄ n_r (summed over q), T_x = 0, with λ̄ the endpoint hazard below; unresolved first events go to x, as below.

K(M₁, M₂, t) is the merger rate kernel taken from the same tree statistics. *Assumption, to be tested:* at fixed masses and region, the merger rate does not depend on the endpoint state; this drops the correlation between a host's history and its partners'.

**The composition table C** is S-M1 to S-M4 transcribed, for the descendant's summary state:

| Parents | Descendant | Rule | Also recorded |
|---|---|---|---|
| at risk + at risk | at risk | S-M4: at most one later event, assigned to the continuing main progenitor | — |
| at risk + used | used | S-M1: no new first event | the main progenitor, if it was the at-risk parent, censored at the merger as a competing outcome |
| used + used | used | S-M1 | — |
| used + unknown | used | S-M2: known success outranks unknown ancestry | — |
| at risk + unknown | unknown | S-M3 | — |
| unknown + unknown | unknown | S-M3 | — |

A known success whose time is uncertain, and an event and a merger in the same step (S-M5), cannot be enumerated as assignments in a density equation. The analytic tier puts such hosts in the unknown state from the start of the feasible set, and reports, beside its central estimate, two closures that move them all to the earliest and all to the latest feasible time. These are *approximate* bounds, labelled so, and are not the conditional timing bounds of S-R, which only the tree tier gives.

**What the bookkeeping now does.** Two at-risk hosts merging remove two from n_r (two loss terms) and add one (one gain term), so the at-risk count drops by one and the mass moves to M₁ + M₂; draft 1's equation, with mass advection and a removal rate μ, kept the count at two. *Invariants*, checked in every run: the total host count changes only by floor entry and by −1 per merger; the total mass Σ_s ∫ M n_s dM changes only by smooth growth and floor entry; n_r is never negative; the used count falls only when two used hosts merge into one.

**The hazard.** λ̄(M, q, t) is the endpoint hazard averaged over the histories of hosts **still at risk** at t, not over all histories at that mass: hosts whose histories favoured an early event have already left n_r, so the survivors' histories are a depleted sample. The q coordinate carries that depletion directly (each q-cell loses hosts at its own rate); where q is too coarse to carry it, the histories are reweighted by their survival probability exp(−∫λ dt′) up to t, and the choice is stated. The volumetric first-event rate is ∫∫ λ̄ n_r dq dM.

**Acceptance.** *Inference:* the analytic tier replaces per-branch histories by their conditional distribution and drops sibling correlations. It is accepted for scans only where it matches A-tree within tolerances frozen beforehand, and only after it has passed these cases against A-tree, in this order:

1. **unused + unused** mergers: at-risk count and later event count;
2. **unused + used**: descendant used, main progenitor censored, competing-outcome rate;
3. **unused + unknown** and **used + unknown**: unknown and used respectively;
4. **coincident event and merger** in one step (S-M5), where the tree carries both orders and the analytic tier its approximate bounds;
5. the invariants above, and the site-event rate, on region settings not used to choose the tier or its tolerances.

Agreement between the tiers is **internal**: it shows the analytic tier reproduces the tree tier, not that either agrees with nature (§6). The disagreement is reported with every scan.

### 3.3 Population outputs

All per region, then averaged over δ_L and v_bc with stated (Lagrangian or Eulerian) volume weights:

1. **Site-event rate** (S-R3), the first deliverable.
2. **Birth rate** (S-R4): individual births per comoving volume per unit time, from the birth times in §2.2 item 3.
3. **Stellar mass formation rate density** ρ̇★(z): the stellar mass **actually added** per comoving volume per unit time, the sum over stars of the mass each gained in that interval (§2.2 item 3), with seed mass counted once. This is the "cosmic star-formation history" of Peter's framework and is distinct from the two rates above. A second series, which assigns each star's final mass to its birth bin, is reported only as a labelled **retrospective** series, for comparison with published histories built that way; the two differ wherever growth lasts longer than a bin.
4. **Emissivity per band:** for each star, its photon output by band at its age (§2.2 item 4), summed per comoving volume, times a declared escape fraction per band, applied **once**, here and nowhere else (S-U2; LW and ionizing escape kept apart, as Dots' review of the validation targets asks). Bands kept apart: below 10.2 eV, 10.2 to 11.2 eV, the LW band, and the hydrogen, neutral-helium and singly-ionized-helium ionizing bands. The ionizing rates are produced but not transported in the first implementation; they are the hand-off to the UV background and reionization step (§3.4). Only the forward light of §2.2 item 4 feeds the radiation loop.
5. **Occupation curves** (S-O1 to S-O3) for each state (E1, E2, E3, first birth, stellar mass above a stated value), over **all hosts** in the roster, including hosts with no candidate site and hosts whose candidates failed, with eligibility and unknown-coverage bounds per S-R; the 25%, 50% and 75% crossing masses where they exist, flagged where they are missing or multiple, and the curves themselves (rule-S note §1).
6. **The missing-population ledger:** below the tree floor, atomic-cooling branches censored, enrichment (as a sensitivity), collapse outside haloes, losses by reason (S-R5), and the missing emissivity they imply (rule-S note §4.4).

### 3.4 The hand-off to reionization (outside this note)

The next link takes ionizing photon production per unit volume and returns an ionized fraction and thermal history. The standard bookkeeping balances escaping ionizing photons per hydrogen atom against recombinations with a clumping factor; [Madau, Haardt & Rees 1999](https://ar5iv.labs.arxiv.org/html/astro-ph/9809058) give its ingredients (ionizing emission rate per volume, volume-averaged recombination time with clumping). This note fixes only the interface: item 4 of §3.3 with its escape fraction, source ages and missing-emissivity ledger. Photoheating raises the gas's pressure scale and changes later collapse, so a closed loop would feed a heated thermal history back into §1.3 and into rule-S's domain; that is STG-05's territory, and the first implementation stops before it.

## 4. Route B: the gas-field route

### 4.1 What it is for

Halo selection is a choice of where to look. Route B looks where the gas itself converges, which is closer to the project's original question (AGENTS.md: whether early gas motion identifies regions that later form cold, bound cores), and could find candidates route A cannot place: gas that collapses before its dark matter is a halo above the tree's floor, gas displaced from its dark matter by streaming (the supersonically induced gas objects of Chiou et al. and Lake et al., count design §1.3), and knots fed through sheets and filaments whose host is small at the event. It also asks whether the effective threshold that route A shows is set by the physics or by selecting haloes first.

### 4.2 Finding candidates, two implementations

Route B's identification produces **candidates**. Whether a candidate becomes a site is decided by the release test on its record (S-E3), exactly as in route A; completing collapse along three axes does not establish release, and candidates that fail it stay in the list (§2.1). A three-axis criterion can also miss gas structures that cool and bind without completing it (gas cooling in a sheet or a filament segment); the census of one-axis and two-axis structures (below) is kept so those can be examined, and what the criterion misses is a stated limit (§4.4).

**B-analytic: an excursion set on the gas's deformation.** [Shen et al. 2006](https://ar5iv.arxiv.org/html/astro-ph/0511365) (abstract and barrier description opened) combine ellipsoidal collapse with the excursion-set method to count sheets (collapse along one axis), filaments (two) and haloes (three), each with its own barrier: the one-axis barrier lowest, the two-axis barrier close to the spherical value, the three-axis barrier above it. *Proposal:* apply that construction to the **gas** displacement field from M07's baryon transfers, with streaming entering once (§1.2), and count gas regions that complete three-axis collapse ("knots", in M10's sense) by gas mass and epoch, conditioned on δ_L and v_bc, together with the one-axis and two-axis counts. Each knot's history comes from its conditional mean profile and scatter (§1.4 a). *Inference:* the gas barrier differs from the dark matter one through pressure, which a linear transfer only partly captures once shells approach collapse; that is a stated limit, not a solved part.

**B-patch: a peak-patch style catalogue on realized fields** (*proposal*). Realize the linear gas and dark matter fields in a region with M07's transfers and shared phases (streaming entering once), find Lagrangian gas patches whose ellipsoidal collapse with a pressure term completes along three axes by a given time, exclude overlaps so each gas element belongs to at most one candidate at each epoch (the rule of the peak-patch method of [Bond & Myers 1996](https://inspirehep.net/literature/357684), not opened), and label sheets, filaments and knots with M10's nesting so the sheet-to-filament-to-knot route is visible. Each patch's own realized profile gives its supply history, and its initial gas elements are kept for matching (§5.3). This costs far less than hydrodynamics and can be repeated over many regions, but it is a reduced calculation with its own limits (§4.4). Whether it falls inside the project's "reduced physics calculations" is for Peter to confirm (§9 item 11).

### 4.3 Each candidate's record

- **Centre.** S-F1 iterates the gas centre of mass within r_a starting from the host's dark matter density peak, and a route-B candidate may have no dark matter peak. This note cannot change S-F1. *Proposal, for the count design note to adopt or decline:* where no dark matter peak lies within r_a of the gas density peak, start the same iteration from the gas density peak (same 1%-of-r_a convergence, at most 20 iterations, same failure rule), and flag the record "gas-centred". Until the count design note decides, route B's gas-centred records are flagged and reported separately.
- **Supply:** arrival of the candidate's Lagrangian gas shells through r_a (§1.4 a), with inflow and outflow kept apart once shells can cross.
- **Gravitational environment:** all matter overlapping the candidate's region enters the potential: the dark matter in that Lagrangian region, displaced by the streaming offset once (§1.2), the candidate's own gas, and gas outside the candidate that overlaps the region (background gas, or gas of neighbouring candidates), counted separately in item 3 of §2.1. It can be a halo, a halo in formation, or little dark matter; the record says which, and rule-S is not told.
- **Confinement and tides:** the surface pressure from surrounding gas and the tidal tensor from the realized field (B-patch) or the conditional mean tide (B-analytic), as item 4 of §2.1.
- **Start state:** from the profile at the start time, mapped as S-F4 maps a measured aperture.
- **Spin:** from linear tidal torques on the patch (*assumption*, a standard approximation, to be checked against the 3D run's aperture J).
- **Mergers:** in B-patch, candidates whose patches merge later follow S-M1 to S-M6 with "reservoir" in place of "branch", and sites keep their IDs (S-B2). B-analytic has no merger bookkeeping and carries states as A-analytic does (§3.2), with the same acceptance cases against B-patch.

### 4.4 Limits

1. Ellipsoidal collapse with a pressure term is approximate, and the record after the first caustic depends on a continued-infall model.
2. Streaming in a spherical or ellipsoidal patch enters only through the displacement and the small-scale transfers; its effect on the gas's own dynamics during collapse is imposed, as in route A.
3. The three-axis criterion can miss reservoirs that cool without completing it (§4.2), and is not a release criterion.
4. **Rule A's evidence for candidates without a host.** In M13's recorded results ([binding-results.json](../../experiments/m13/binding-results.json)), 22 of the 24 cases run with host_omega_myr_inv = 0, that is, with no host force; only `host_kept` and `host_released` have one. Among the zero-host cases is `filament_supply` (a focused supply proxy with the same added mass as `sheet_supply` over 4 Myr, then release), which [M13's tests](../../experiments/m13/test_run.py) require: they assert no host force or surface pressure in it, the label `unresolved_model_limit`, and that the modelled persistent criterion holds through the last valid time. Draft 1's statement that Rule A's regression covered host-bearing cases only was wrong. These cases are reduced-model mechanics fixtures, and `filament_supply` is one that any route-B use of Rule A must keep passing; they are not cosmological reservoirs found outside haloes, and they give **no cosmological halo-free validation**.
5. Without a calibrated count of first collapses outside haloes (count design §5 item 7), route B's halo-free events have no direct published comparison; the 3D run's whole-box gas clump census (plan §6.4) is the nearest check, in one box, if Peter later approves that use.

## 5. Comparing the two routes

### 5.1 Held fixed

Cosmology, primordial spectrum and M07 transfers; region draws (δ_L, v_bc); the record format and aperture (§2.1); one frozen rule-S version, identified by its source hash, with the same random-stream rule; the radiation step and its templates; all shared definitions; and matched resolution: route B's smallest gas candidate is set at the gas mass that route A's tree floor implies at the cosmic baryon fraction, with sensitivity to both floors reported.

### 5.2 Two levels of comparison

**Statistical** (A-tree or A-analytic against B-analytic): site-event rates, birth and mass formation rates, occupation curves and supply-history distributions, region by region and mass bin by mass bin. Differences here mix identification and history construction.

**Object level, on one realization.** A route-A variant, A-real, takes its haloes and trees from the same realized fields as B-patch (a peak-patch halo catalogue, or, if Peter later approves the 3D run and its initial conditions are kept, the run's own halo catalogue and trees). Then:

- **A-real against A-tree is an ensemble check**, comparing distributions over many regions, unless A-tree's trees are drawn conditioned on the same realization's phases, in which case it can be compared region by region; which one is run is stated.
- **A-real against B-patch** tests identification and history construction at fixed realization, as §5.3 sets out.

### 5.3 Splitting the difference without double counting (*proposal*)

**Fixed before outcomes.** Before any rule-S output is computed: the comparison epochs t₀ < t₁ < … and the intervals between them; each route's candidate list at each epoch, from identification alone (route A: branches above the floor and their roster status, S-R1; route B: candidates meeting §4.2's criterion), including candidates that will fail; the eligibility of each candidate for each endpoint at each epoch (S-R1, S-M); each candidate's initial gas elements; the class definitions below; and the tolerances. None of these may be revised after outcomes are seen.

**Gas elements.** The realization's initial gas is divided into elements i of mass m_i (cells of the realized field). At epoch t_j, each element belongs to at most one route-A candidate, c_A(i, t_j), and at most one route-B candidate, c_B(i, t_j). In B-patch this is the overlap exclusion. In A-real it is the Lagrangian region of each halo's particles at t_j, its gas assigned at the cosmic baryon fraction, with overlaps (an element claimed by two haloes) resolved by assigning it to the more massive halo, a frozen rule. When the catalogue has no particle links to initial positions, as a single 3D halo catalogue need not, element membership is replaced by a **declared approximation** (for example the Eulerian volume overlap of apertures at t_j), and every result from it is labelled approximate.

**Conserved event weights.** For endpoint e and interval I_j = (t_j, t_{j+1}], let k_X(c) be the number of first events route X counts for candidate c in I_j under the shared bookkeeping (S-M, S-R): 0 or 1 for a first event, or its value in each assignment where the event is unresolved. Each event is spread over the candidate's elements in proportion to mass, giving each element a share

  ε_X(i) = k_X(c_X(i, t_j)) · m_i / M_X(c_X(i, t_j)),  with ε_X(i) = 0 if element i is in no route-X candidate,

where M_X(c) = Σ_{i ∈ c} m_i. Each event's shares sum to one, so each route's event total is E_X = Σ_i ε_X(i), and the raw difference is exactly

  Δ = E_B − E_A = Σ_i [ε_B(i) − ε_A(i)].

**Classes.** Every element is put in exactly one class at t_j, frozen as above, and Δ is the sum of the class terms Δ_k = Σ_{i ∈ k} [ε_B(i) − ε_A(i)]:

1. **Both:** in a candidate of each route. Δ_both is the **history term**: the same gas, identified by both routes, given different outcomes.
2. **B only, later halo appearance:** in a route-B candidate and in no route-A candidate at t_j, but in a route-A candidate above the floor at a later epoch within the horizon.
3. **B only, below floor:** in a route-B candidate and in a route-A halo below the tree floor at t_j.
4. **B only, unknown coverage:** in a route-B candidate where route A's coverage is unknown at t_j (a branch censored, lost or with a failed centre, S-F5, S-R5).
5. **B only, no halo within the horizon:** in a route-B candidate and in none of classes 2 to 4.
6. **A only:** in a route-A candidate and in no route-B candidate.

Classes 3 and 4 are assigned before class 2, so an element below the floor or in unknown coverage at t_j stays in that class even if a halo claims it later. Classes 2 to 6 together are the **identification term**. Because the classes partition the elements, Δ = Σ_k Δ_k holds exactly, with nothing counted twice; the computation checks it to rounding. Where events are unresolved, Δ and every Δ_k are computed in each assignment and reported as bounds, as S-R does for counts.

**A worked two-to-one case.** One route-A halo a holds elements of total gas mass 2m. Route B finds two candidates b₁ and b₂ inside it, each with mass m, together covering the same elements. In I_j, route A counts one event for a (S-M4: at most one), and route B counts one event for each of b₁ and b₂. The raw difference is Δ = 2 − 1 = +1.
*Draft 1's rule* matched each B candidate to the A branch whose Lagrangian region held its centre, so both were matched to a: the identification term was 0 and the history term Σ_matched (event_B − event_A) = (1 − 1) + (1 − 1) = 0. The decomposition gave 0, not +1, because a's one event was subtracted twice.
*This draft:* every element of a has ε_A = 1 · m_i/2m; elements of b₁ have ε_B = m_i/m, and likewise b₂. All elements are in class 1, so Δ_both = Σ (m_i/m − m_i/2m) = 2m/m − 2m/2m = 2 − 1 = +1 = Δ. Had b₂ failed release, Δ_both = 1 − 1 = 0, also equal to the raw difference, and the failure is visible because b₂ is in the candidate list with k_B = 0.

**Reporting against cancellation.** Equal totals can hide differences that cancel between classes, mass bins or regions. So the report gives every Δ_k by mass bin, epoch and region, the per-class event totals of each route, and the cancellation measure Σ_i |ε_B(i) − ε_A(i)|, which is zero only if the routes agree element by element.

**What would show the gas-field route matters:** a B-only share (classes 2 to 5) of site events, births or emissivity above the matching uncertainty, an element-level disagreement in class 1 beyond tolerance, or occupation crossings that move between routes. **A null result,** agreement within tolerance in every class and bin, would show that halo selection does not limit the prediction in that regime; that is a valid result.

### 5.4 Block swaps as conditional sensitivities (*proposal*)

On class 1, pairs (a, b) whose overlap holds at least a frozen fraction of the gas of both (pairs below it are reported as not swappable, with their share of Δ_both) can be used to ask how sensitive the outcome is to each part of the record. The supply table, gravitational environment and start state are swapped between the two versions, and rule-S is run on all 2³ combinations. The results are **conditional sensitivities**: the change in outcome when one block is replaced with the others held at a given route's values. They are not a decomposition of Δ_both into causes, because the blocks are not independent.

A hybrid record is used only if it passes consistency checks frozen in advance: **mass** (the start-state gas mass plus the integrated net supply equals the gas mass the environment block implies, within tolerance), **spin** (the start-state J is consistent with the angular momentum the supply delivers), **potential work** (the work booked for a deepening potential matches the swapped M(< r, t)), and **boundary** (the aperture centre and surface used by the supply and by the environment are the same). Hybrids that fail are flagged **impossible**, excluded, and counted. The radiation field is either held fixed at one frozen field for all eight runs, stated, or recomputed through the loop for each hybrid, stated; the two are not mixed. Running route B's profile-infall generator inside route A, and the tree ledger for route B's halo-hosted candidates, is the same question asked from the other side, under the same checks.

### 5.5 The 3D run's place

One 1 Mpc/h box at 1σ streaming and no radiation can test identification and histories at object level, E1 and E2 only, and only if the run is approved and its initial conditions and particle IDs are kept (plan §3's disk budget lists the initial conditions). Its records already include what both routes need: host histories and aperture records (§6.6 item 5), shell fluxes (item 3) and the whole-box gas clump census (§6.4). This note asks the plan to change nothing; using the run this way would be a later decision for Peter, and would use the development run (CL2a) and the main run (CL2b) only in the roles §6 gives them.

## 6. Calibration, validation levels and where a discrepancy points

**Roles follow validation targets draft 2** (2054135, `docs/drafts/cosmological-validation-targets.md` on `claude/validation-targets`). That note gives every component one role: **fitted** on one named calibration set, **imported** from a named source (which then cannot test it), **sensitivity**, **structural variant** or **open** (not fitted until it has a role); picking the value or variant that best matches a test target is fitting and is not allowed. It gives every target a role: C (calibration), T (test), D (dependent test, shown but not credited, because it reuses an input's or a calibration source's fit, data or method), I (input) or R (reference); and it groups targets that share observations or a simulation, each group counting as one confirmation. The 3D plan's runs are two rows there: **CL2a**, the development run (a different seed), C for K6, K10, the start-state rule and the profile-infall model only; and **CL2b**, the main run, T for its specified endpoints. This section copies the roles it gives this note's components and adds nothing to them. Where this note uses a component that the targets note has no row for, it says so below; under that note's rule for new components, the row is added there before anything is fitted.

| Component in this note | Targets note row | Role there | Calibration set or source | Then cannot test it |
|---|---|---|---|---|
| High-redshift merger trees, abundance and the merger kernel K of §3.2 (A-tree, A-real, A-analytic) | K5 | Open: dark-matter-only trees at 10⁵–10⁶ M☉ and z = 15–30, not yet chosen | To be chosen, independent of the HP1–HP4 and CV1 boxes unless only their dark matter is used, flagged | Those trees |
| Abundance under streaming (§3.1 step 2) | unnumbered | Imported, with sensitivity | Tseliakhovich, Barkana & Hirata 2011, or another source this note names | That source |
| v_bc-dependent small-scale gas transfers (§1.2) | unnumbered | Listed there as imported from M07 | M07 | — |
| Gas-supply ledger, the η distribution (§1.4 b) | K6 | Hypotheses tested by V2; any fitted parameter fitted on the development run only | CL2a | CL2b keeps its specified endpoints |
| Start-state rule (count design §2.3) | unnumbered | Imposed and varied; any adjustment from CL2a only; V0 on the main run is a test | CL2a | CL2b |
| Profile-infall model (§1.4 a) | unnumbered | Structural variant, checked on CL2a only | CL2a | CL2b |
| Route B barriers and pressure term (§4.2) | K11 | Imported in form from Shen et al. 2006, with sensitivity; the gas barrier's difference is a stated limit; any fitted barrier parameter stays open until a calibration set is named, never a T or D target | Shen et al. 2006 | — |
| Record summaries used by rule-S and by its surrogate (§2.2) | K10 | Fitted on development records only, then scored on held-out records against a version given more of the history | CL2a and the reduced model's development histories | None of the targets note's T or D targets may enter the selection |
| Release test and E3 (S-E3) | unnumbered; CL3 | Fixed definition; M13's recorded outcomes, `filament_supply` among them, are a known-answer regression | CL3 (R), not evidence | — |
| Partition: fragmentation (§2.2 item 3) | K1 | Fitted, conditional on the ratio of total to seed mass, on ST1 only if Sugimura et al. 2023 give compatible per-system data; otherwise open, run as a sensitivity | ST1 | ST1 |
| Delivery from aperture to seed, growth (§2.1 item 7) | K2 | Structural variant S2a, S2b or S2c; under S2b Hirano et al. 2015's scaling is imported | Under S2b: CL4 (I), ST4 (I) | CL4, ST4; ST2b becomes dependent |
| Growth termination (§2.1 item 8) | unnumbered | First implementation: imported as rule-S draft 5 §3.2 names it; general form: structural variant | That source | That source |
| Release-to-seed delay (§2.2 item 2) | unnumbered | Sensitivity, not predicted in the first implementation | — | — |
| LW and sub-LW escape (§3.3 item 4) | K3 | Sensitivity, applied once | — | — |
| Ionizing escape (§3.3 item 4) | K8 | General form only, *proposal*: fitted on LU2 if Peter admits it; otherwise LU2 is a test | LU2 | LU2 |
| Missing emissivity (§3.3 item 6) | K4 | Sensitivity, stated shapes and amplitudes | — | — |
| Matching rules, class definitions, swap overlap fraction, tolerances (§5) | none needed | Not fitted; frozen with the comparison before any outcome | — | — |
| Surrogate's own tabulation, analytic tiers' tolerances (§2.2, §3.2) | none yet | Not fitted to any target; accepted only against the full model on held-out records (internal). If either acquires a fitted parameter, it needs a row there first | — | — |

**Two points for the targets note** (*inference*, not changes to it). First, it lists the v_bc-dependent small-scale transfers as imported from M07, but M07 has no coherent streaming background in its small-scale equations (§1.2), so this note treats them as a build item computed from Tseliakhovich & Hirata's moving-background equations; either way they are not fitted. Second, its K10 is the general form's summary selection; this note reads it as covering the surrogate's choice of summaries too, since both are chosen on the same development records, and asks that note to confirm or give the surrogate its own row.

**Which targets this note's outputs meet, and how they count.** All halo-population targets are tests, and none calibrates (the targets note's rule 3). Under its groups: HP1 (current occupation, S-O1) and HP2 (first qualification, the halo mass at a first E1) are independent tests, compared only with their own counterparts (§3.3 item 5 gives the occupation curve; the mass distribution at first E1 comes from the same first-event bookkeeping, S-M and S-R); HP3 belongs to group SW with CV1a (one simulation, one confirmation); HP4 belongs to group AEOS with CV1b (one confirmation). CL2b is a test of initialization and the ledger for its specified endpoints. The first score of any T or D target is kept, and a score that prompts a revision turns later comparisons with that target into diagnostics.

**Internal checks are not tests.** Agreement between A-analytic and A-tree, between B-analytic and B-patch, and between A-real and A-tree shows that one reduced model reproduces another. It is labelled internal and never reported as agreement with nature. No component of this note is fitted on CL2b, on HP1 to HP4 or on any other T or D target; a target used to choose between variants is reported as spent.

**What each output feeds**, by the levels of Peter's validation table:

| Level | Model output | Components it is most sensitive to (*inference*) |
|---|---|---|
| Individual cloud | the record and Rule A's E1–E3 per candidate | ledger, start state, rule-S's first steps |
| Stellar system | stars per site, masses, growth, light through time | rule-S closures (K1, K2, termination) |
| Halo population | occupation curves and crossings over all hosts, scatter | trees (K5), ledger (K6), start state, rule-S (K1, K2) |
| Cosmological volume | site-event, birth and mass formation rates; emissivity | all, through the radiation loop |
| Reionization | ionizing production handed off (§3.4) | rule-S output, ionizing escape (K8, general form only) |
| Later Universe | none in the first implementation | — |

**Localizing a discrepancy** (*proposal*). Compare from the lowest level up. The first level at which a comparison fails suggests where to look, but does not by itself assign the cause: one component is varied at a time, with the others held at their calibrated or stated values, before a cause is named. A disagreement at the cloud level is resolved there before anything is tuned at the halo-population or volume level, so that a fit at a higher level cannot hide an error below it. At each level the comparison is run twice, with the radiation field imposed and with it solved forward, so a disagreement that appears only with feedback points to the radiation step. The calibration and held-out split, the score, the margin and an inconclusive outcome are frozen before any comparison, as AGENTS.md requires; the first score stays visible, and a result that prompts a revision is reported as a diagnostic until it is tested on fresh data.

## 7. The longer term: varying the cosmology

Peter's §6 lists variations in the primordial spectrum, small-scale dark matter physics, streaming, thermal and chemical histories, and the star-formation and feedback prescriptions. In this design each enters through a named input: the spectrum and dark matter physics through M07-style transfers and through the trees and halo profiles (route A) or the field statistics (route B); streaming through the v_bc distribution, entering once; thermal and chemical histories through §1.3 and rule-S's chemistry; feedback through rule-S and the radiation step. The analytic tiers (A-analytic, B-analytic) are the affordable way to scan them, checked at chosen points against the tree and patch tiers. *Inference:* the high-redshift tree calibration, the merger kernel and the route B barriers are calibrated or varied in ΛCDM, so for a strongly different small-scale spectrum they would need their own checks before a scan is trusted; Rule A's mechanics fixtures (§4.4 item 4) are not evidence for halo-free collapse in any cosmology.

## 8. Build order (*proposal*, each step for Peter's approval)

1. **Gas statistics layer.** The RMS streaming velocity from M07's relative-velocity transfer, checked against 30 km/s at recombination; v_bc-dependent small-scale transfers, checked against Tseliakhovich & Hirata; conditional profiles and their scatter; region statistics; the four hypotheses of §1.1 scored against full-field density controls on development regions. Report the supply-history distributions of §1.4 for both generators before any rule-S step.
2. **The record and a route-blind rule-S wrapper** around the first implementation (Rule A with the release test, then rule-S draft 5), with item statuses, the causality check and the route-blind check with common draws (§2.1); its known-answer test against M13 (count design §2.4 item 8), keeping M13's required fixtures, `filament_supply` among them, passing.
3. **Route A, tree tier,** with the population sums of §3.3 and the radiation step; then the analytic tier, passing §3.2's acceptance cases against the tree tier before any scan on new regions.
4. **Route B,** analytic then patch, with the candidate list including failures and the gas-centred flag where it applies.
5. **The comparison of §5,** statistical first, object level on a shared realization after, with epochs, candidates, eligibility, classes and tolerances frozen first.

## 9. Open problems and limits

1. **Linear convergence is nearly determined by density** at a point in the short-mode band (§1.1); route B's value rests on the four hypotheses of §1.1, any of which may turn out to add little. That would be a result.
2. **No v_bc-dependent small-scale transfers** exist in the repository yet (§1.2).
3. **The profile-infall generator** is spherical or ellipsoidal and loses accuracy after shell crossing (§4.4).
4. **High-redshift tree calibration** may dominate route A's uncertainty (count design §5 item 1; K5), and the analytic tier adds the state-blind merger kernel assumption (§3.2).
5. **Rule-S's later steps are mostly assumption** in its first implementation (rule-S note §6), and its survivor birth times are retrospective (§2.2), so births, stellar mass and emissivity are conditional on them; the site-event rate is the first deliverable for that reason.
6. **Atomic cooling and enrichment** are outside the first implementation; both routes censor them and report the missing population and emissivity.
7. **The radiation loop has no lower bound** on the field once feedback is on (S-R7; rule-S note §4.4).
8. **Candidates without a host** have no published first-collapse rate to compare with; Rule A's zero-host cases in M13 are mechanics fixtures, not cosmological validation (§4.4 item 4); and S-F1 has no rule for a centre with no dark matter peak until the count design note decides on §4.3's proposal.
9. **Element matching needs particle links.** Object-level comparison with a catalogue that lacks links to initial positions uses a declared approximation and is labelled so (§5.3).
10. **Cost** of the record construction, rule-S per record, the release scan and the enumeration of unresolved times is unmeasured; the surrogate and analytic tiers are proposals, not measured savings.
11. **Scope.** Any build is new milestone work for Peter's approval. Producing cosmological simulations is out of scope under AGENTS.md; B-patch realizes linear fields and evolves patches with a reduced model, which this note takes to be inside the project's "reduced physics calculations", for Peter to confirm.

## 10. Fit with the other drafts

- **Count design note, draft 7 (e0f3414).** Uses every shared definition by label, including S-M1 to S-M6 unchanged; §3.2's composition table transcribes S-M1 to S-M4 and defers to them. Asks one thing, as a proposal for it to accept or decline: a gas-centred start for S-F1's iteration when no dark matter peak exists (§4.3). Asks nothing else.
- **Rule-S note, draft 5 (2b56996, references 54ae62c).** Consumed through §2.2 as the first implementation of P(t★, M★, N★ | H_gas); its survivor birth times are labelled retrospective.
- **Rule-S general form, draft 1 (268e48c) and its review (76c7e64).** §2's record statuses, candidate list including failures, causal streams and common draws are the interface that review asks both routes to supply; the general form owns the law itself.
- **3D plan, draft 11 (077e7f3).** Nothing asked. Its V2 measures η at one v_bc (§1.4 b); its aperture records, shell fluxes and clump census could serve §5 and §6 in the roles stated there, if Peter approves.
- **Validation targets, draft 2 (2054135).** §6 copies its roles for K1 to K6, K8, K10, K11 and its unnumbered rows, uses CL2a and CL2b as it defines them and counts tests by its groups; it raises two points for that note (§6) and changes nothing in it.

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

Repository records read for this draft: M07's [aperture_stats.json](../../experiments/m07/aperture_stats.json) (correlations at z = 20 and 30); M13's [binding-results.json](../../experiments/m13/binding-results.json) (host_omega_myr_inv per case) and [test_run.py](../../experiments/m13/test_run.py) (the `filament_supply` assertions).

Through the drafts this note sits on: Fialkov et al. 2012, Naoz, Yoshida & Gnedin 2013, the EPS and tree papers, Kulkarni, Visbal & Bryan 2021, Lake et al. 2021 and 2023 (count design note draft 7); Schaerer 2002, Yoshida et al. 2003 and MEGATRON (rule-S note draft 5).
