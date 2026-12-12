# M20: A seed and inflow map across cloud and host properties

**Question.** Across cloud mass, density, temperature and infall, and across host settings (no halo, halo mass and concentration, and the no-gravity control), what seed forms, what inflow onto it follows over time, and when does the supply end?

**Answer, within a 1D reduced model.** Every point that ran to a result forms a seed, and every seed's mass is a few hundredths of a solar mass or less. In 19 of the 20 points the cloud reaches a hydrostatic seed of 0.009 to 0.065 M☉ and 1.5 to 2.4 × 10¹¹ cm. None of these seeds is model-limited, and resolution does not limit any of them. The remaining point, M13's `turbulent_support` cloud, reached no seed by its 48-hour wall limit. That point is censored, not shown to form no seed. After the seed forms, a 10 AU sink takes all but the cloud's outermost shell in this model. That is 98.8 to 99.0% of the gas, delivered in 19,000 years to 4.7 million years. Without feedback, these are upper bounds on delivery. Settings change the seed far less than they change the inflow. Seed mass varies about sevenfold, and the sink mass at 1,000 years varies about 380-fold. Nine seeds count as not model-limited only through M20's imposed waiver for H⁻ free-free above 10,080 K. M19's rule alone would label them model-limited. Seed mass and radius agree between N = 2,048 and 3,072 within 5.1% at all four checked points. The early inflow does not: the sink mass 10 years after sink creation differs by 60 to 93% at three of the four.

Reproduction steps, amendments, hashes and every frozen choice are in the [experiment README](../experiments/m20/README.md). Results here are measured by M20's code unless marked imposed or literature.

## What was computed

M19's spherical Lagrangian model was used with helium ionization and an optional static NFW halo. M20 added the recheck's treatment of H⁻ free-free above 10,080 K at s = 1. M17 and M19 modules were imported unchanged. Each run has two phases.

- **Seed phase:** the run goes from the starting cloud to first confirmed support, using M17's support test unchanged. Its deadlines are 3 initial free-fall times, 10⁷ steps, or 48 hours of wall time (72 hours at N = 3,072).
- **Inflow phase:** M17's 10 AU sink is created at confirmed support, and the sink mass and mass budget are saved every 1,000 steps. The phase stops when no bound infalling shell is left, or the sink holds every shell but the outermost (sweep amendment 4). The other stops are 3 free-fall times after sink creation, 10⁷ steps, or 24 hours of wall time. The sink mass is not capped.

The plan, [sweep-plan.json](../experiments/m20/sweep-plan.json), was frozen on 2026-12-04, before any sweep code ran a model. It froze the points, the labels and their order, the convergence and sensitivity subsets, and the tolerances. Five amendments, each approved by Peter before the quantity it touched was computed, are in [sweep-amendments.json](../experiments/m20/sweep-amendments.json). Four change only which machine ran which run. Amendment 4 fixes a crash when the sink takes every shell but the outermost.

- **Points (imposed):** there are 20 points at N = 2,048.
  - Nine vary one input at a time around M17's baseline cloud of 19,000 M☉ at n_H = 10⁴ cm⁻³, 345 K and −5.1 km/s edge infall. The inputs are density, temperature, infall and mass.
  - Five are M13's cloud states, which vary several inputs together.
  - Six are host settings: the pilot halo (10⁶ M☉, c = 2) acting on three clouds, c = 10 and 10⁷ M☉ halos on the baseline cloud, and the no-gravity control.
  - Rotation is not swept, although the milestone's question names it. The model has no centrifugal force, so spin is only diagnostic, and the plan does not run M13's `rotational_support` state. A cored halo is not run either: it holds 0.2% of the gas mass inside the baseline cloud.
- **Labels (frozen order):** no seed by deadline, then model-limited (M20-rule fraction above 0.1), then resolution-limited (convergence points only), then seed.
  - The M20 rule is M19's rule (d) with H⁻ free-free above 10,080 K not counted. The recheck tested this waiver at one cloud, and the sweep extends it as an imposed rule.
  - M19's fraction is reported beside every seed. A point that passes only under the waiver is marked "waiver-dependent".
- **Subsets:**
  - Convergence: N = 1,024 and 3,072 for `base`, `base_acting`, `n1e3` and `n1e5`. Seed mass and radius must agree within 20% between 3,072 and 2,048. The sink mass at 10, 100 and 1,000 years and the supply end are reported as an inflow qualifier under the same tolerance.
  - Sensitivity: H⁻ free-free above 10,080 K scaled by 0 and 10 at `n1e5` and `base_acting_c10`, within 10%.

Row 1, the `acting` recheck, ran first and requalified the halo-acting setting for the baseline cloud's seed mass and radius only ([recheck result](../experiments/m20/README.md#recheck-result-scored-2026-12-03)).

## Runs and score

All 32 runs ran: 19 on this project's cloud machine, 10 on yixin and 3 on Ubuntu. 30 ended at confirmed support and then at the inflow stop. Two ended at the seed-phase wall limit: `turbulent_support` (N = 2,048) and `base_acting_1024`. A deadline end is final under the plan, so neither was resumed or rerun, and none of the 4 spares was used. No run failed. All 32 qualify by the energy ledger, whose worst value is below 3 × 10⁻¹⁰ against a limit of 10⁻². The cloud machine restarted four times. Each affected run was resumed from its own checkpoint as the same attempt, which the plan allows for an interruption that is not a deadline. Seven yixin runs crossed amendment 4's code change, as that amendment allows.

The frozen scorer validated every record first: file hashes, plan hash, run identity and code identity. It found no problem, and its result is [sweep-score.json](../experiments/m20/sweep-score.json). `relabel.py` then recomputed every label without importing the scorer. It worked from each run's saved tracker, histories and states: the end reason, qualification, seed, both model-limited fractions, supply end and sink masses. Its result, [relabel.json](../experiments/m20/relabel.json), agrees with the frozen score on every label, qualifier and number, to a relative 10⁻¹². That agreement has a limited scope (Dots' review of 2026-12-09, carried as FND-09). `relabel.py` takes the start of support from the saved tracker, calls the model's own `limitations()` and bound-infalling mass, and treats the two supply-end stops as one, so it cannot expose an error shared with those inputs or tell FND-08's two stops apart. Its comparison checks that the N = 1,024 diagnostics exist without comparing their values, and checks the ledger in one direction only. No wrong label is known from these gaps.

## The map

The table lists every point, with no selection. The "Support" column is in units of the cloud's own initial free-fall time. The sink columns are the sink mass at 10, 100 and 1,000 years after sink creation. The supply end is the time from sink creation to the inflow stop. Central densities are 5.2 to 11 × 10⁻³ g cm⁻³. Densities, budgets and full histories are in the score and each run's `history.json`.

| Point | Label | Seed mass (M☉) | Seed radius (10¹¹ cm) | Central T (K) | M19 fraction | Support (t_ff) | Sink at 10 / 100 / 1,000 yr (M☉) | Supply end (kyr) |
|---|---|---|---|---|---|---|---|---|
| `base` | seed | 0.0617 | 2.41 | 143,700 | 0 | 0.546 | 48 / 1,517 / 5,383 | 78 |
| `n1e3` | seed | 0.0584 | 2.37 | 136,800 | 0 | 0.447 | 21 / 281 / 1,703 | 306 |
| `n1e5` | seed | 0.0653 | 2.44 | 152,400 | 0 | 0.641 | 112 / 5,002 / 10,524 | 19 |
| `T200` | seed | 0.0617 | 2.41 | 143,800 | 0 | 0.546 | 48 / 1,714 / 5,998 | 54 |
| `T600` | seed | 0.0617 | 2.41 | 143,500 | 0 | 0.546 | 47 / 1,415 / 5,087 | 102 |
| `v0` | seed | 0.0610 | 2.40 | 142,800 | 0 | 0.999 | 37 / 392 / 1,959 | 299 |
| `v2p5` | seed | 0.0610 | 2.37 | 145,100 | 0 | 0.716 | 45 / 909 / 3,603 | 137 |
| `M4750` | seed, waiver-dependent | 0.0506 | 2.22 | 126,400 | 0.40 | 0.427 | 5 / 56 / 480 | 114 |
| `M76000` | seed | 0.0612 | 2.41 | 142,300 | 0 | 0.659 | 43 / 2,249 / 36,308 | 48 |
| `low_initial_H2` | seed, waiver-dependent | 0.0517 | 2.26 | 126,600 | 0.20 | 0.644 | 6 / 73 / 724 | 460 |
| `low_initial_and_incoming_H2` | seed, waiver-dependent | 0.0101 | 1.62 | 56,200 | 1.00 | 0.775 | 2 / 15 / 111 | 2,241 |
| `turbulent_support` | no seed by deadline | | | | | | | |
| `warmer_incoming_gas` | seed, waiver-dependent | 0.0088 | 1.51 | 53,600 | 1.00 | 0.844 | 2 / 14 / 95 | 4,746 |
| `no_incoming_coherent_speed` | seed, waiver-dependent | 0.0093 | 1.67 | 53,100 | 1.00 | 0.808 | 2 / 13 / 95 | 4,613 |
| `base_acting` | seed, waiver-dependent | 0.0370 | 1.96 | 110,500 | 0.94 | 0.530 | 4 / 43 / 661 | 77 |
| `base_acting_c10` | seed, waiver-dependent | 0.0125 | 1.82 | 59,700 | 1.00 | 0.450 | 2 / 18 / 142 | 88 |
| `base_acting_m1e7` | seed, waiver-dependent | 0.0225 | 1.71 | 92,000 | 0.98 | 0.513 | 3 / 28 / 310 | 78 |
| `base_control` | seed | 0.0617 | 2.41 | 143,700 | 0 | 0.546 | 48 / 1,517 / 5,383 | 78 |
| `n1e3_acting` | seed, waiver-dependent | 0.0164 | 2.12 | 62,900 | 0.96 | 0.414 | 3 / 22 / 201 | 285 |
| `n1e5_acting` | seed | 0.0540 | 2.29 | 130,800 | 0 | 0.634 | 10 / 169 / 8,466 | 19 |

Every seed's M20-rule fraction is 0. Every point outside the convergence subset carries the qualifier "resolution checked on the subset only". `base`, `n1e3` and `n1e5` also carry "inflow not converged".

What the map shows, within this model:

- **The seed barely moves with the one-at-a-time inputs.** Temperature, infall and a fourfold larger mass leave the seed within 1% of the baseline's 0.062 M☉. A hundredfold range in density moves it by −5% to +6%. The smaller 4,750 M☉ cloud gives a seed 18% lighter.
- **A deeper halo or a cooler, sparser M13 cloud gives a lighter, cooler seed.**
  - The halo seeds range from 0.012 to 0.054 M☉. Across the five acting points, seed mass falls steadily as the halo mass inside the cloud rises from 1.9% to 51% of the gas. Their central temperatures fall from 131,000 to 60,000 K, against 144,000 K for the baseline without a halo.
  - Three of M13's clouds (n_H 137 to 403 cm⁻³) give the lightest seeds, 0.009 to 0.010 M☉ at about 55,000 K.
  - Every one of these seeds except `n1e5_acting`'s is waiver-dependent, because the H⁻ free-free fit is used above its range in their cooler centres. They are seeds under the M20 rule and model-limited under M19's.
- **The inflow varies much more than the seed.**
  - The sink mass at 1,000 years ranges from 95 M☉ for the sparse M13 clouds to 36,000 M☉ for the 76,000 M☉ cloud.
  - The supply end ranges from 19,000 years for the densest clouds to 4.7 million years for the sparsest. That is 0.11 to 1.3 of each cloud's own initial free-fall time, and longest for the static and slowly infalling clouds.
  - At the baseline cloud the pilot halo slows the early inflow, to 43 against 1,517 M☉ at 100 years. It leaves the supply end nearly unchanged, at 77 against 78 kyr.
- **The sink takes almost all the gas.** In 18 of the 19 seeded points, the stop came when the sink held every shell but the outermost. That shell holds 1.0–1.2% of the gas at N = 2,048 and was still bound and infalling. `warmer_incoming_gas` stopped because no bound infalling shell was left, with that outer shell moving outward. In every case 98.8 to 99.0% of the gas ended in the sink. With no feedback from the seed, both the delivered mass and its rate are upper bounds.

## Checks

- **Convergence (subset):** seed mass and radius agree between N = 3,072 and 2,048 at all four points:
  - `base`: mass 3.0%, radius 2.6%
  - `base_acting`: 0.5% and 4.7%
  - `n1e3`: 2.5% and 3.2%
  - `n1e5`: 5.1% and 0.2%

  N = 1,024 differs from 2,048 by 4 to 7% where it has a seed. `base_acting_1024` reached no support by its wall limit, as M19's `acting_1024` did. So at that point only the 2,048 and 3,072 pair is compared, and the 1,024 value is not reported.

  The inflow converges at `base_acting`: its sink masses at 10, 100 and 1,000 years differ by 1 to 2% between N = 2,048 and 3,072, and its supply end by 17%. It does not converge at `base`, `n1e3` and `n1e5`. Their sink masses at N = 2,048 and 3,072 are 47.5 and 81.1 M☉, 21.4 and 34.2 M☉, and 112.1 and 216.9 M☉ at 10 years (differences of 71%, 60% and 93%), and differ by 29%, 34% and 10% at 100 years. At 1,000 years they differ by 4%, 9% and 1%, and the supply ends by 11 to 18%. These are cumulative masses at three sampled times. They do not bound the rate over any interval, the timing of a burst, or anything a later model computes from the rate, such as a stellar onset. The map's 1,000-year sink masses are descriptive values at N = 2,048, and seed-resolution agreement is shown only at the four checked points.
- **Sensitivity:** passes at both points. At `n1e5` and `base_acting_c10`, H⁻ free-free above 10,080 K scaled by 0 and 10 leaves the seed mass unchanged and moves the radius by under 6 × 10⁻⁶. At `base_acting_c10` the seed is 100% model-limited under M19's rule, so the term's presence, not its size, decides M19's label there. This extends the recheck's finding to a second cloud and a second halo.
- **Control (FND-05):** `base_control` matches `base` exactly on all 2,042 shared seed history rows, on one machine, and gives the same seed and inflow.
- **Censored points:** `turbulent_support` starts at n_H = 44 cm⁻³ and 115 K with slight outward motion. At the wall limit it had run 1.32 of its 3 free-fall times in 7.7 million steps and reached a central density of 1.6 × 10²¹ cm⁻³ at 36,500 K, with no failed step. It is "no seed by deadline": censored, not evidence of no seed. `base_acting_1024` stalled near 4.8 × 10²¹ cm⁻³ and 126,000 K, close to the seed's central state, as M19's `acting_1024` did. Both keep the plan's open item, the N = 1,024 stall, unresolved.

## Deviations and record

- **Machine interruptions:** the cloud machine restarted on 2026-12-04, 12-05, 12-07 and 12-08. Each running run was resumed from its own checkpoint as the same attempt. Each result records its resumes, and the wall clock is carried over.
- **Amendment 4 crash:** seven yixin runs started before amendment 4 and hit the crash it fixes when the sink took every shell but the outermost. They resumed under the amended driver as the same attempt, and each result records the crossing in `code_crossings`. Three cloud runs were in their seed phase when the shared code was amended. They were stopped and resumed from a worktree at the amended commit, so code and recorded hashes agree. The status file records that resume.
- **A scored-adjacent value seen early:** while checking that `n1e5_x10` had ended, the last lines of its log showed its seed's support time in free-fall units before scoring. It is not a scored quantity, and the frozen rules, tolerances and labels were not changed. Later end checks read only the lines that name the phase reasons.
- **Hosts:** Dots' machine ran nothing (amendment 3). Its three interrupted first attempts produced no output and count as attempt 1 of `low_initial_H2`, `low_initial_and_incoming_H2` and `turbulent_support`. The other three hosts' 2,000-step checks agree with the cloud machine within the 10⁻⁹ tolerance; yixin's worst field difference was 4 × 10⁻¹¹.

## Limits and handoff

- **Measured:** the seeds, their model-limited fractions under both rules, the inflow histories and supply ends, the convergence and sensitivity checks, and the control. All are within the 1D reduced model and conditional on the imposed starting clouds and halos.
- **Imposed:** the starting profiles (uniform density, homologous infall) and the one-at-a-time axis values; the halo as a fixed potential that does not respond to the gas; the M20 rule's waiver, which the recheck tested at one cloud and which is extended here as a rule; and no feedback, fragmentation, disk, rotation force, deuterium, HD, magnetic fields or UV.
- **Uncertain:**
  - The waiver-dependent seeds, 9 of 19, whose cool centres use the H⁻ free-free fit outside its range. Sensitivity at two points says the term does not move the seed, but it was not tested at the M13 clouds.
  - The early inflow, which is not converged.
  - The censored `turbulent_support` point.
  - The N = 1,024 stall of the halo-acting setting.
  - The step switch at 10,080 K, and collision-induced absorption outside its 400–7,000 K fit range.
- **Not claimed:** any abundance of such clouds, any star, or any statement about protostellar evolution past the seed. The map is conditional on its inputs, as the plan states.

For S08, M20 provides 19 computed inflow histories onto a 10 AU sink, each with a seed and a supply end, under one frozen code identity. The early decades of each history carry the convergence qualifier above, and every history is an upper bound because there is no feedback. S08 chooses its representative histories in its own frozen plan.
