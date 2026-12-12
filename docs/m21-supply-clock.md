# M21: Supply clock and the gas-to-star paper draft

**Status: draft 3, 2026-12-12, revised after Dots' reviews of draft 1 (cb3ca0a) and draft 2 (4cb566d), and accepted by Dots the same day (cc13674). Measured values are recomputed by M21's Tier A audit from M20's saved runs; imposed values are quoted from the frozen plans; S08's values are as S08's record states them. `check_numbers.py` ties every number and run name here to one of these sources, binds each finding ID to its finding and checks every relative link. Figure 1 was drawn after that acceptance and accepted by Dots separately (2c732cb), and FND-10 to FND-18 were then qualified on Peter's decision. The comparison with published work was then added on Peter's request; Dots confirmed the nine qualifications and asked for a revision of the comparison (fd5ba98). FND-09, the scope of M20's own relabel, was then closed for Tier A's scope on Peter's decision. Dots' combined review (3bc862a) found the earlier concerns addressed, accepted that closure and asked for further wording changes, which this version makes; Dots accepted them (9f2a65f) with no new blocker. Not yet done: Peter's decision on Tier B. Nothing here is submitted or shared outside the project.**

**Question.** For each cloud and host, does sustained hydrogen burning start before the supply ends, and what conditional result follows for any model that delivers such clouds?

**Answer, within a 1D reduced model.** The question cannot be answered with these results, because burning onset was not computed for any cloud. What the supply side gives is measured. In 19 of the 20 grid entries, including the duplicate control `base_control`, M20's support test recorded support at the tracker-selected state; whether that support was the first and held without interruption is not auditable from saved states (C1b). The 18 distinct seeds are 0.0088 to 0.065 M☉. A 10 AU sink, a supply boundary rather than a star, then took all but the outermost shell, 98.8 to 99.0% of the gas, in computed histories that stop 18.6 kyr to 4.75 Myr after sink creation. These stop times are when each computed history ends, not when the gas runs out: in all 18 distinct histories one shell stays outside the sink, and its later fate and delivery time are unknown. S08's one scored attempt to follow a star on one of these histories (`warmer_incoming_gas`) stopped numerically with no burning confirmed, which sets no bound on ignition; its stop line records 3.95 M☉ at 24.5 years after sink creation, while that history's supply runs to 4.75 Myr. So no conditional result about burning onset follows. What does follow concerns supply: across this grid, the sink mass 1,000 years after sink creation spans 381-fold while the seed mass spans 7.4-fold. That is a descriptive contrast over one chosen grid, not a sensitivity or a causal ranking. Nothing here is a statement about real first stars or their abundance.

The frozen plan is [plan.json](../experiments/m21/plan.json), with the claim list [claims.json](../experiments/m21/claims.json) and the rules text [audit-plan.md](../experiments/m21/audit-plan.md), frozen 2026-12-12 on Peter's approval; the frozen outline is [draft 4](drafts/s08-m21-paper-outline.md). Measured numbers come from [report.py](../experiments/m21/report.py), which reads Tier A's recomputed values in [audit.json](../experiments/m21/audit.json), the A4 output, M20's saved histories and S08's [record](../experiments/s08/record.json), runs no model and writes [report-numbers.json](../experiments/m21/report-numbers.json) and the figures. Imposed values, such as the grid, the sink, the opacity rule and the tolerances, are quoted from M20's frozen [sweep plan](../experiments/m20/sweep-plan.json) and M21's frozen plan and claims; S08's values are quoted from its record and plan. [check_numbers.py](../experiments/m21/check_numbers.py) ties each number to its source. Where a number differs from M20's report, the recomputed value is used and the difference is a finding (FND-10 to FND-18). Reproduction steps are in the [experiment README](../experiments/m21/README.md). Results are measured by M20's code and recomputed by M21's audit unless marked imposed or estimate.

## What was computed

- **Model (M17, M19, M20):** a spherical Lagrangian 1D model of a metal-free cloud with primordial cooling and chemistry, helium ionization and an optional static NFW halo, a fixed potential that does not respond to the gas. Starting clouds are uniform, with homologous radial velocities: inward in most, static in `v0`, and outward at the edge in `turbulent_support`.
- **Seed:** pressure support recorded at the tracker-selected state, by M17's support test. Labels in frozen order: no seed by deadline, model-limited, resolution-limited, seed. Whether the recorded support was the first and held for one sound crossing is not auditable from saved states (C1b).
- **Model limit (imposed):** M19's opacity rule with H⁻ free-free above 10,080 K not counted. A seed that passes only under this waiver is marked waiver-dependent.
- **Inflow:** a 10 AU sink created at the recorded support takes infalling shells; it is a supply boundary, not a star's surface. The computed history stops when no bound infalling shell is left, or when all but the outermost shell is in the sink. These two stop predicates mean different things and are kept apart here, and neither says when the last shell would arrive.
- **Grid (imposed):** 20 points at N = 2,048: nine one-at-a-time entries around M17's baseline cloud (19,000 M☉, n_H = 10⁴ cm⁻³, 345 K, −5.1 km/s edge infall), counting the unchanged baseline `base` itself; five M13 cloud states; six host settings, including the duplicate `base_control`. Four points are rerun at N = 1,024 and 3,072, and the waived term is scaled by 0 and 10 at two, `n1e5` and `base_acting_c10`.
- **Pre-registration:** M20's plan was frozen before any model ran, with five amendments each approved before the quantity it touched; M21's audit plan and claims were frozen before any audit code ran.

## The supply clock

The clock starts at sink creation, at the recorded support. Supply end is the recorded stop of the computed history.

- **Supply end:** 18.6 kyr (`n1e5`) to 4.75 Myr (`warmer_incoming_gas`) after sink creation over the 18 distinct seeded points. Their seeds formed 0.414 to 0.999 of each cloud's initial free-fall time after the start.
- **What stopped it:** all 18 stopped with all but the outermost shell in the sink, leaving 1.04 to 1.17% of the gas outside. In 17 that shell was bound and moving inward. In `warmer_incoming_gas` it was bound and moving outward, so that history also met the other stop, with no bound infalling shell left, and no single cause of its stop is assigned. In all 18 the shell's later fate and delivery time are unknown (FND-08). Across all 30 inflow phases, reruns included, every phase met the one-shell stop, and one also met the other.
- **A scale for the missing shell (estimate):** a pressureless test particle starting from that shell's final position and velocity, under the fixed enclosed mass and halo, would need a further 14.6 kyr to 5.98 Myr to reach the sink, which is 33 kyr to 10.7 Myr after sink creation and 1.5 to 2.3 times the recorded supply end. The largest is `warmer_incoming_gas`, whose outward shell turns around and falls back in this model. This is a scale only: it ignores pressure, is not a corrected supply end, does not establish arrival and does not bound the true delay.
- **Burning onset:** not computed for any point (S08). The one scored attempt, on `warmer_incoming_gas`, stopped with no burning confirmed; its stop line records 24.478 years after sink creation, about 5 × 10⁻⁶ of that history's supply time. A numerical stop sets no bound on ignition. No onset time is available to set against any supply end, so the clock comparison the question asks for cannot be made.

## Results

### Seeds across cloud and host

Every point that ran to a result recorded support at its tracker-selected state. Over the 18 distinct seeded points (19 grid entries, with `base_control` identical to `base`), seed masses are 0.0088 to 0.065 M☉, 7.4-fold, at radii of 1.50 to 2.44 × 10¹¹ cm and central temperatures of 53,100 to 152,400 K. The one remaining point, `turbulent_support`, reached no seed by its 48-hour wall limit; it is censored, not shown to form no seed. No seed is model-limited under the M20 rule and none is resolution-limited, but 9 of the 19 seeded entries are waiver-dependent: M19's rule alone would label them model-limited. They are the four halo-acting points other than `n1e5_acting`, the three sparse M13 clouds, `M4750` and `low_initial_H2`.

In the named comparisons, a halo acting on the cloud, or a deeper or more concentrated one, gives a lighter and cooler seed in all five pairs: `base` 0.062 M☉ at 143,700 K to `base_acting` 0.037 M☉ at 110,500 K; from `base_acting`, raising the halo mass alone to 10⁷ M☉ gives 0.022 M☉ at 92,000 K, and raising the concentration alone to c = 10 gives 0.012 M☉ at 59,700 K; `n1e3` 0.058 M☉ at 136,800 K to `n1e3_acting` 0.016 M☉ at 62,900 K; and `n1e5` 0.065 M☉ at 152,400 K to `n1e5_acting` 0.054 M☉ at 130,800 K. The three sparse M13 clouds give the lightest seeds, 0.0088 to 0.0101 M☉, at central temperatures of 53,100 to 56,200 K. These are comparisons along chosen lines, conditional on the tracker-selected support states, not a trend fitted across the grid.

### Inflow histories

The sink mass 1,000 years after sink creation runs from 95 M☉ (`warmer_incoming_gas` and `no_incoming_coherent_speed`) to 36,308 M☉ (`M76000`), 381-fold. This is a descriptive contrast across one chosen grid, not a sensitivity or a causal ranking. The mean rate over the first 100 M☉ gained, 100 M☉ divided by the interpolated time for the sink to gain 100 M☉ above its creation mass (3.37 M☉ at `base`), runs from 0.093 to 10.4 M☉/yr (Figure 4). The sampling leaves ranks 1 and 2 unresolved, between `no_incoming_coherent_speed` and `warmer_incoming_gas`, and ranks 15 to 18, among `T600`, `base`, `base_control` and `T200`; `base` and `base_control` tie exactly. A halo acting on the baseline cloud slows its early inflow: `base_acting`'s sink holds 43 M☉ at 100 years against `base`'s 1,517 M☉, 35-fold less, although both supply ends are 77 to 78 kyr. The 100-year mass shifts by 29% at `base` and 1.0% at `base_acting` between N = 2,048 and 3,072, so the contrast's size is not converged, though it is far larger than either shift. Without feedback, these histories are a no-feedback scenario, not a proved upper bound on real accretion.

### Checks, by claim

- **Seed resolution, at four points:** seed mass and radius agree between N = 2,048 and 3,072 within 5.1% at `base`, `base_acting`, `n1e3` and `n1e5`.
- **Early inflow, at the same four:** the sink mass 10 years after sink creation differs by 71%, 60% and 93% at `base`, `n1e3` and `n1e5`, failing the 20% tolerance; `base_acting` differs by 1.7%. The 1,000-year masses agree within 10% at all four (0.8 to 9.3%), and the supply ends within 20% (11 to 18%). None of this checks interval rates, and the other 15 points have no resolution pair.
- **The waived term:** scaling H⁻ free-free above 10,080 K by 0 and 10 at `n1e5` and `base_acting_c10` is sensitivity evidence at two points, not a bound on the physical coefficient. The seed masses there are equal exactly for `n1e5`, and agree to 3 × 10⁻¹⁶ relative for `base_acting_c10`, whose runs started from initial grids that differ by about 2 × 10⁻¹⁴ (FND-13).
- **Labels and numbers:** M21's audit rebuilt every run's qualification and every point's label from raw values without M20's scorer, and all agree; see the audit section below. Seed support is conditional on the tracker's chosen shells, edges and time.

## Figures and tables

All figures are drawn by [report.py](../experiments/m21/report.py) from saved values. Colours mark the one-at-a-time points, M13's clouds and the host settings.

- **[Figure 1](../experiments/m21/fig1-pipeline.svg):** the pipeline: the cloud and its 20-point grid are imposed; the seed and the inflow into the 10 AU sink are measured, while the sink's creation at support and the opacity waiver are imposed. The stellar step is drawn only as an untaken dashed arrow, because burning onset was not computed (S08).
- **[Figure 2](../experiments/m21/fig2-seed-vs-inflow.svg):** seed mass against sink mass at 1,000 years for the 18 distinct seeded points; open markers are waiver-dependent seeds, squares the four resolution-checked points.
- **[Figure 3](../experiments/m21/fig3-inflow-histories.svg):** sink mass against time since sink creation, with `warmer_incoming_gas`, the history S08 attempted, drawn thick and dashed for its two stops, and the N = 3,072 reruns of the four convergence points dotted; the relative changes between the two resolutions are under Checks, by claim.
- **[Figure 4](../experiments/m21/fig4-rate-ranks.svg):** mean rate over the first 100 M☉ gained for the 19 seeded entries, slowest first, with each rank, the exact tie, and the rank interval wherever it is wider than one place (1 to 2, and 15 to 18). No stellar benchmark validates these sink rates.

**Table 1. The map.** Every grid point, with no selection. Support is in units of the cloud's own initial free-fall time; sink masses are at 10, 100 and 1,000 years after sink creation; supply end is from sink creation to the recorded stop; central temperatures are rounded to the nearest 100 K.

| Point | Group | Label | Seed mass (M☉) | Seed radius (10¹¹ cm) | Central T (K) | M19 fraction | Support (t_ff) | Sink at 10 / 100 / 1,000 yr (M☉) | Supply end (kyr) | Stop |
|---|---|---|---|---|---|---|---|---|---|---|
| `base` | one at a time | seed | 0.0617 | 2.41 | 143,700 | 0.00 | 0.546 | 47.5 / 1,517 / 5,383 | 78.2 | all but outer shell |
| `T200` | one at a time | seed | 0.0617 | 2.41 | 143,800 | 0.00 | 0.546 | 47.7 / 1,714 / 5,998 | 54.4 | all but outer shell |
| `T600` | one at a time | seed | 0.0617 | 2.41 | 143,500 | 0.00 | 0.546 | 47.2 / 1,415 / 5,087 | 102.4 | all but outer shell |
| `v0` | one at a time | seed | 0.0610 | 2.40 | 142,800 | 0.00 | 0.999 | 36.5 / 392 / 1,959 | 299.0 | all but outer shell |
| `v2p5` | one at a time | seed | 0.0610 | 2.37 | 145,100 | 0.00 | 0.716 | 45.4 / 909 / 3,603 | 136.6 | all but outer shell |
| `M4750` | one at a time | seed, waiver-dependent | 0.0506 | 2.22 | 126,400 | 0.40 | 0.427 | 5.2 / 56 / 480 | 113.6 | all but outer shell |
| `M76000` | one at a time | seed | 0.0612 | 2.41 | 142,300 | 0.00 | 0.659 | 42.5 / 2,249 / 36,308 | 48.2 | all but outer shell |
| `n1e3` | one at a time | seed | 0.0584 | 2.37 | 136,800 | 0.00 | 0.447 | 21.4 / 281 / 1,703 | 306.1 | all but outer shell |
| `n1e5` | one at a time | seed | 0.0653 | 2.44 | 152,400 | 0.00 | 0.641 | 112.1 / 5,002 / 10,524 | 18.6 | all but outer shell |
| `low_initial_H2` | M13 cloud | seed, waiver-dependent | 0.0517 | 2.26 | 126,600 | 0.20 | 0.644 | 6.2 / 73 / 724 | 460.0 | all but outer shell |
| `low_initial_and_incoming_H2` | M13 cloud | seed, waiver-dependent | 0.0101 | 1.62 | 56,200 | 1.00 | 0.775 | 1.9 / 15 / 111 | 2,241.4 | all but outer shell |
| `warmer_incoming_gas` | M13 cloud | seed, waiver-dependent | 0.0088 | 1.50 | 53,600 | 1.00 | 0.844 | 1.8 / 14 / 95 | 4,746.0 | both stops |
| `no_incoming_coherent_speed` | M13 cloud | seed, waiver-dependent | 0.0093 | 1.67 | 53,100 | 1.00 | 0.808 | 1.8 / 13 / 95 | 4,613.0 | all but outer shell |
| `turbulent_support` | M13 cloud | no seed by deadline (censored at the 48 h wall limit) | | | | | | | | |
| `base_acting` | host | seed, waiver-dependent | 0.0370 | 1.96 | 110,500 | 0.94 | 0.530 | 4.0 / 43 / 661 | 76.9 | all but outer shell |
| `n1e3_acting` | host | seed, waiver-dependent | 0.0164 | 2.12 | 62,900 | 0.96 | 0.414 | 2.5 / 22 / 201 | 285.0 | all but outer shell |
| `n1e5_acting` | host | seed | 0.0540 | 2.29 | 130,800 | 0.00 | 0.634 | 9.8 / 169 / 8,466 | 19.1 | all but outer shell |
| `base_acting_c10` | host | seed, waiver-dependent | 0.0125 | 1.82 | 59,700 | 1.00 | 0.450 | 2.1 / 18 / 142 | 87.7 | all but outer shell |
| `base_acting_m1e7` | host | seed, waiver-dependent | 0.0225 | 1.71 | 92,000 | 0.98 | 0.513 | 3.0 / 28 / 310 | 77.6 | all but outer shell |
| `base_control` | host | seed | 0.0617 | 2.41 | 143,700 | 0.00 | 0.546 | 47.5 / 1,517 / 5,383 | 78.2 | all but outer shell |

**Table 2. What is measured, imposed and uncertain.**

| Claim | Status | Checks that apply |
|---|---|---|
| Seed mass, radius and central temperature at each point | measured | audit recomputation; resolution at 4 points only; conditional on the tracker's choices |
| No seed is model-limited | imposed rule | depends on the H⁻ free-free waiver for 9 of 19; sensitivity at 2 points |
| Support held for one sound crossing and was first confirmed | uncertain | not auditable from saved states (C1b); Tier B deferred |
| Sink masses at 10, 100 and 1,000 years | measured, no feedback | 10-year values unconverged at 3 of 4 checked points; 1,000-year within 10% at all 4 |
| Supply end | measured stop of the computed history | not gas exhaustion; the last shell's fate and delivery are unknown in all 18 (FND-08) |
| Outer-shell arrival | estimate | a pressureless scale only; no arrival shown, no bound |
| Rate ranks | measured | ranks 1 to 2 and 15 to 18 unresolved by the sampling; one exact tie |
| The grid, the waiver, unit-efficiency 10 AU sink | imposed | none; choices of the plan |
| Burning onset | not computed | S08 stopped at MESA's retry limit; no result and no bound on ignition |

## Limits note: burning onset not computed (S08)

S08 tried to follow an imposed 1 M☉ starting star (S06's model, not M20's seed) on one selected history, `warmer_incoming_gas`, with unit-efficiency instantaneous transfer of what the 10 AU sink gained after creation (the gas already in the sink at creation was not added), MESA r26.04.1 and a cold boundary. The 10 AU sink is the supply boundary, not the star's surface. The scored run stopped at MESA's retry limit and is recorded "not computed by this engine". Its stop line records 3.953 M☉ at 24.478 years after sink creation; these may be the values of the model MESA was attempting, not of the last accepted model, whose age and mass were not read. Two unscored trials with other solver settings slowed near 3.935 M☉ and timed out at 4.694 and 4.67 M☉ after 24 hours. A deeper outer boundary was stopped at its read-only location check and never tested. Under S08's frozen plan, the middle and fast histories and the hot boundary were never run. A numerical stop sets no bound on ignition. So this paper gives no onset mass or time and no stellar conclusion. Following such stars at these rates would need a new plan: a different boundary or atmosphere treatment, a seed closer to M20's, another stellar code or another supply scenario.

## Comparison with published work

**Scope.** This sets the map beside its nearest published work. It draws on the project's [survey of Pop III accretion histories](literature/notes/simulation_accretion_histories.md), whose metadata were checked against arXiv and Crossref in November 2026, and on the arXiv abstracts of the cited papers, re-read on 2026-12-12. Each published number below is recorded with the words it came from in [precedents.json](../experiments/m21/precedents.json), which marks where those words are the survey's paraphrase rather than the paper's own. This is not a full novelty search. Most of the cited work comes from one group of authors, so agreement among those papers is not independent confirmation. Sentences marked inference are this paper's reasoning, not the cited papers' findings, and none of the differences named below has been measured in M20.

- **Seeds and published protostellar cores:** M20's seeds, 0.0088 to 0.065 M☉, are close in scale to published primordial protostellar cores: the hydrostatic core of about 5 × 10⁻³ M☉ in the 1D collapse of [Omukai & Nishi (1998)](https://doi.org/10.1086/306395) and the protostar of about one percent of a solar mass in the cosmological simulation of [Yoshida et al. (2008)](https://doi.org/10.1126/science.1160259). Most of M20's are larger: the heaviest is 13 times the first and 6.5 times the second. The definitions differ: M20's seed is recorded support at the tracker-selected state (C1a), not a core identified by either paper's criterion, so this checks scale, not value. Whether this was the first uninterrupted confirmation remains unverified (C1b).
- **Early inflow, measured at different surfaces:** M20's mean rates over the first 100 M☉ gained through the 10 AU sink boundary, 0.093 to 10.4 M☉/yr, exceed the cloud-scale infall rates of the three clouds of [Sugimura et al. (2023)](https://doi.org/10.3847/1538-4357/ad02fc), 7.6 × 10⁻⁴ to 5.2 × 10⁻³ M☉/yr as the survey records them from the paper's full text. Those are measured at the cloud's edge, not at a 10 AU boundary, and evaluated at a specified collapse stage, whereas M20 averages over a 100 M☉ gain, so the comparison shows scale, not a like-for-like difference. Omukai & Nishi estimate the rate onto the core as 3.7 × 10⁻² M☉/yr scaled by the core mass in solar masses to the power −0.37. Inference: carried to 100 M☉, which the paper does not do, that estimate takes about 1.1 × 10⁴ years from zero mass, a mean of about 9 × 10⁻³ M☉/yr; M20's slowest mean is about 10 times that and its fastest about 1,100 times. The project's survey gives no upper bound on published rates, so this paper does not claim that M20 lies outside a published range.
- **Sink masses and final stellar masses, as scale only:** the sink masses 1,000 years after sink creation, 95 to 36,308 M☉, are a no-feedback supply into a boundary, not stellar masses. For scale, all 18 exceed the 43 M☉ star of [Hosokawa et al. (2011)](https://doi.org/10.1126/science.1207433), which took about 0.1 Myr to grow, and 9 exceed the approximate top of the 10 to 1,000 M☉ range in [Hirano et al. (2014)](https://doi.org/10.1088/0004-637X/781/2/60).
- **Differences that may matter (inference):** four differences between M20 and the published runs may matter, and their separate effects on M20 are not measured.
  - *Feedback.* In the published runs radiation from the star limits later growth, each by its own criterion: in Hosokawa et al. (2011) ultraviolet light evaporates the disk at 43 M☉, about 0.1 Myr after the protostar forms; Hirano et al. (2014) assume growth halted by feedback once the rate falls below 10⁻⁴ M☉/yr and stop there; Sugimura et al. (2023) follow growth for about 10⁵ years until feedback suppresses it. Its absence does not by itself explain M20's early rates, and M20's supply ends come from its own two stop predicates, not from feedback.
  - *A disk.* M20 routes absorbed gas into one sink without resolving a disk. [Kimura et al. (2021)](https://doi.org/10.3847/1538-4357/abe866) find early on that "the accretion rate onto the star is an order of magnitude smaller than the mass supply rate onto the disk". That suggests a disk would lower the rate onto a star below the rate into M20's sink, but it gives no correction for M20. Hosokawa et al. (2011) measure their rate through a sink cell of about 10 AU, as the survey records from the full text, a size similar to M20's boundary; how gas crosses that boundary and reaches the star still differs.
  - *Fragmentation.* M20 has one sink. In their own runs, [Prole et al. (2022)](https://doi.org/10.1093/mnras/stab3697) find that more sinks starve the most massive one while the total mass in sinks stays the same with resolution, and that many sink studies "have overestimated the masses of primordial stars". Applied to M20 this suggests the inflow could be shared among several stars, but it gives no correction for any one.
  - *The starting clouds.* M20's clouds start uniform with homologous radial velocities; Omukai & Nishi start from hydrostatic clouds and find a collapse close to the Larson–Penston solution. Whether uniform starts raise M20's early rates is not tested here. Within the grid, `v0`, started at rest, holds 392 M☉ at 100 years against `base`'s 1,517 M☉, but that pair changes only the starting velocity at the same uniform density, so it cannot isolate uniformity, and `base`'s 100-year mass is not converged (Checks, by claim).
- **Supply ends are not comparable:** M20's recorded stops, 18.6 kyr to 4.75 Myr, overlap published growth times, about 0.1 Myr in Hosokawa et al. (2011) and about 10⁵ years in Sugimura et al. (2023). They mean something else: each published time ends at that paper's feedback or stopping criterion, while M20's end where the computed history stops, with no feedback and one shell still outside.
- **Variation among clouds is not new:** Hirano et al. (2014) already report that "The accretion rates differ significantly among the primordial gas clouds which largely determine the final stellar masses." So variation in supply among clouds is not new. Whether the paired statistic, M21's 381-fold spread in sink mass against a 7.4-fold spread in seed mass, has been measured before is not assessed here, and in a 1D model without feedback its size does not carry over to stars.
- **The question stays open:** in Hosokawa et al. (2011), central hydrogen burning first begins at 35 M☉, before growth ends at 43 M☉; that is first central burning, which does not establish S08's sustained-burning criterion. The order of two events does not depend on where a clock starts. What the survey did not find is a paper that defines the gas supply independently of feedback-limited accretion and compares burning onset with it on a cosmic clock, which would also need each cloud placed at an epoch. This paper does not make that comparison either, because burning onset was not computed (S08). What it adds is the measured supply side and its audit.

**References for this section.**

- Hirano, S., Hosokawa, T., Yoshida, N., Umeda, H., Omukai, K., Chiaki, G. & Yorke, H. W. 2014, ApJ 781, 60 ([doi](https://doi.org/10.1088/0004-637X/781/2/60), [arXiv](https://arxiv.org/abs/1308.4456)).
- Hosokawa, T., Omukai, K., Yoshida, N. & Yorke, H. W. 2011, Science 334, 1250 ([doi](https://doi.org/10.1126/science.1207433), [arXiv](https://arxiv.org/abs/1111.3649)).
- Kimura, K., Hosokawa, T. & Sugimura, K. 2021, ApJ 911, 52 ([doi](https://doi.org/10.3847/1538-4357/abe866), [arXiv](https://arxiv.org/abs/2012.01452)).
- Omukai, K. & Nishi, R. 1998, ApJ 508, 141 ([doi](https://doi.org/10.1086/306395), [arXiv](https://arxiv.org/abs/astro-ph/9811308)).
- Prole, L. R., Clark, P. C., Klessen, R. S. & Glover, S. C. O. 2022, MNRAS 510, 4019 ([doi](https://doi.org/10.1093/mnras/stab3697), [arXiv](https://arxiv.org/abs/2112.10800)).
- Sugimura, K., Matsumoto, T., Hosokawa, T., Hirano, S. & Omukai, K. 2023, ApJ 959, 17 ([doi](https://doi.org/10.3847/1538-4357/ad02fc), [arXiv](https://arxiv.org/abs/2307.15108)).
- Yoshida, N., Omukai, K. & Hernquist, L. 2008, Science 321, 669 ([doi](https://doi.org/10.1126/science.1160259), [arXiv](https://arxiv.org/abs/0807.4928)).

## Limitations

- **Clock and endpoint:** times are from sink creation. In all 18 distinct points the last shell's fate and delivery are unknown, and a small missing mass fraction does not bound the timing error.
- **Opacity:** 9 of 19 seeds depend on the H⁻ free-free waiver. The 0 and 10 scaling is tested at two points, not at the M13 clouds. The step at 10,080 K and collision-induced absorption outside its fitted range remain open. The H⁻ free-free shares nearest the 0.01 trigger are `M4750` and `low_initial_H2` just above it and `n1e3_1024` and `n1e5_acting` just below.
- **Starting conditions and host:** uniform starting clouds with homologous radial velocities, and fixed NFW potentials that do not respond to the gas.
- **Resolution:** checked at four points; early inflow is not converged at three of them.
- **Support over time:** the saved states cannot show that support held without interruption for one sound crossing or that the recorded confirmation was the first.
- **No feedback, and model scope:** 1D, with no rotation force, fragmentation, disk, magnetic fields, external UV or deuterium chemistry.
- **Stellar follow-up:** not computed; no claim here depends on it.
- **Precedents:** the comparison with published work draws on the project's November 2026 survey and on abstracts re-read on 2026-12-12; it is not a full novelty search, and most of the cited work comes from one group.

## Not claimed

- Any abundance of such clouds, any real first star, or a burning-onset mass or time for real stars.
- That seed or inflow causes a difference in burning onset.
- That a seed, a protostar and a sustained hydrogen-burning star are the same thing.
- That a recorded supply end is when the gas runs out.
- That recorded support was the first, or held without interruption (C1b).
- That the hot boundary is validated at M20's rates, or that cold and hot boundary results would bracket the stellar outcome; the hot boundary was never run.
- That S08's numerical stop bounds ignition in mass or time.

## Open decisions

This is Peter's and is not settled by this draft.

- **Tier B:** whether to replay one case to check support over time, which needs its own frozen amendment.

## Independent audit of M20 (Tier A)

**Result.** Of the 258 frozen claim entries from M20's report and the paper outline, 231 are audited, 4 are audited with a qualifier, 9 are contradicted, 6 are not auditable, 7 are expected nulls and 1 is outside scope. None is pending. Dots reviewed the revised audit at 7b6f543, recounted all 258 verdicts and accepted Tier A on 2026-12-12. No recorded M20 artifact, label or score was edited.

**What was checked.** `audit.py` recomputes the audited quantities from M20's saved runs without importing M20's scorer or relabel: run integrity (A1), each run's recorded end and classification (A2), the support decision at the saved seed state (A3), the stop inventory (A5), arrival times (A6), sink mass series (A7), the energy ledger (A8), the control pair (A9), the claims (A10) and Figure 4's ranking. It rebuilds every run's qualification and every grid point's label and ordered qualifiers from raw values. All 32 qualifications and all 20 labels agree with M20's frozen score, with no disagreement in any run. The opacity check (A4) is the one step that calls M20's code, through `audit_opacity.py`, run on yixin by Peter at dfc2fb0. It applies rules (a) to (d) and M20's waiver from their written text, and it reproduced all 30 recorded model-limited fractions under both rules. Dots' raw-file subset (Tier C) agreed on all three reserved items.

**Opacity margins.** The four H⁻ free-free shares nearest the 0.01 trigger at the unscaled opacity are `M4750` (0.0107) and `low_initial_H2` (0.0104) just above it, and `n1e3_1024` (0.00968) and `n1e5_acting` (0.00962) just below it. These are the cases nearest the threshold, not the largest shares. The largest share across all 30 runs is 0.30664, in `base_acting_c10_x10`, where H⁻ free-free is scaled by 10. Among the unscaled runs the largest is in `no_incoming_coherent_speed`, with `warmer_incoming_gas` just below it; both round to 0.0503. Collision-induced absorption never exceeds 1.1 × 10⁻⁷.

**Contradicted (9).** Each is an entry in the [open review findings](../tabilet/memory-bank/milestone.md#open-review-findings) register. Peter decided on 2026-12-12 to qualify all nine and drop none; the fourth column gives what the paper says, and this draft uses those values.

| Claim | Printed | Recomputed | Paper says | Finding |
|---|---|---|---|---|
| `base_acting` supply end, N = 2,048 vs 3,072 | 17% | 16.4% | 16% | [FND-10](../tabilet/memory-bank/milestone.md#open-review-findings) |
| M13 sparse clouds' central temperature | about 55,000 K | 54,310 K | 54,310 K on average (53,100 to 56,200 K) | FND-11 |
| Seeds within 1% of the baseline (`T200`, `T600`, `v0`, `v2p5`, `M76000`) | within 1% | `v0`, `v2p5` 1.105% | within 1% for `T200`, `T600` and `M76000`; 1.1% for `v0` and `v2p5` | FND-12 |
| Seed mass unchanged when H⁻ free-free is scaled | exactly equal | `base_acting_c10` initial grids differ by 2.0 × 10⁻¹⁴ | equal for `n1e5`; agree to 3 × 10⁻¹⁶ for `base_acting_c10` | FND-13 |
| Waiver-dependent seeds named as a set | the named set | also `M4750`, `low_initial_H2` | all nine named, `M4750` and `low_initial_H2` included | FND-14 |
| `M76000` sink at 10 yr | 43 M☉ | 42.499 M☉ | 42 M☉ | FND-15 |
| `n1e3_acting` sink at 10 yr | 3 M☉ | 2.486 M☉ | 2 M☉ | FND-16 |
| `v0` sink at 10 yr | 37 M☉ | 36.465 M☉ | 36 M☉ | FND-17 |
| `warmer_incoming_gas` seed radius | 1.51 × 10¹¹ cm | 1.5045 × 10¹¹ cm | 1.50 × 10¹¹ cm | FND-18 |

Two of these are literal failures whose physical claims hold. The `base_acting` inflow passes the 20% convergence test and the separate 10% test on the 1,000-yr sink mass. The narrower waiver statement, that every named seed except `n1e5_acting` is waiver-dependent, holds.

**Audited with a qualifier (4).**
- **Points:** the plan's nine one-at-a-time points include `base`, which varies nothing.
- **Runs and hosts:** hosts are read from the per-host manifests, not from the planned host field.
- **Stop inventory:** `warmer_incoming_gas` meets both supply-end stop conditions, and no exclusive cause is assigned (FND-08).
- **Turbulent cloud:** "no failed step" holds as no seed failure and no temperature retries, with 8,870 step retries recorded.

**Not auditable from saved data (6).** The cored-halo figure is a drafting computation, not a run. The seed and inflow time and step limits were never reached, so their enforcement is not shown. The yixin host check lacks the state file its comparison needs. The plan's freeze date and order, and the four host restarts, are records outside the saved run data.

**Support at the saved seed state (A3).** All 30 seeded runs make the same support decision on recomputation. Seven are qualified because the outer infall Mach number falls outside the reproduction tolerance: `base_acting_c10`, its x0 and x10 variants, `low_initial_and_incoming_H2`, `n1e3_acting`, `no_incoming_coherent_speed` and `warmer_incoming_gas`. Under a rigid-rotor diagnostic for the H₂ heat capacity, the mismatch remains only in the three sparse M13 clouds: `low_initial_and_incoming_H2`, `no_incoming_coherent_speed` and `warmer_incoming_gas`.

**Limits.** The saved states cannot establish that support held without interruption for one sound crossing, or that the recorded confirmation was the first (claim component C1b). Only a replay could, and only for the replayed case. That replay, Tier B, is deferred and needs its own frozen amendment and Peter's go. FND-09, the scope of M20's own relabel, was closed for Tier A's scope on Peter's decision: this audit compared the saved diagnostics' values (A2), separated the supply-end stops (A5), checked the ledger (A8) and rebuilt every qualification and label without M20's scorer. Within FND-09, C1b stays open, and a replay could test it only for the replayed case; the audit's other stated limits remain.
