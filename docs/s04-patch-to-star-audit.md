# S04: what the project has shown, from early gas patch to first star

**Scope.** This is an audit of the project's own reports, written 2026-11-26 after S03 closed. It runs nothing new. Where a figure is arithmetic on recorded values, it says so. It maps each link from early inflow selection to emitted ionizing output, and marks each one:

- **Demonstrated:** shown by a calculation in this repository, within that calculation's stated model and controls. It is not a claim about nature.
- **Conditional:** a calculation exists, but it rests on an input that no project calculation produced: a literature seed, an imposed rate, an imposed history or an imposed equation of state.
- **Unresolved:** no calculation in this repository addresses it, or the one that does could not decide it.

A chain is only as strong as its weakest link. **The chain from gas patch to star is not demonstrated end to end:** links 8, 9 and 13 are unresolved. The stellar tracks are conditional on inputs that the gas calculations did not produce. Nothing here gives a seed abundance, a first-star count or an ionizing-source count.

## Claims table

| # | Link | What the project shows | Status | Evidence | What it rests on, or what is missing |
|---|---|---|---|---|---|
| 1 | Early patch detection | A velocity-only detector recovers prescribed sheet-feeding volumes on held-out synthetic fields | Demonstrated (synthetic) | [M01](../experiments/m01/RESULTS.md), [M03](m03-inflow-pancake.md) | Known-answer synthetic families only. No cosmological field has passed the [M05](m05-data-pilot.md) data gate (science no-go). |
| 2 | Linear gas growth in neutral H/He | Coupled baryon–CDM linear density and inflow from recombination; baryon perturbation gravity is worth keeping | Demonstrated (linear theory) | [M06](m06-linear-physics.md), [M07](m07-coupled-baseline.md), [M08](m08-gravity-sensitivity.md) | Linear regime only. [M09](m09-linear-boundaries.md) shows linear statistics are a diagnostic, not a pancake count. |
| 3 | Sheet → filament → knot nesting | On blinded synthetic scenes the flow detector assigns every contraction-axis count correctly, with higher precision and no extra true high-contrast objects | Demonstrated (synthetic) | [M10](m10-nested-patches.md) | Synthetic labels. Stage 4 items S4-01 to S4-03 ([readiness](../tabilet/memory-bank/stage-4-readiness.md)) are open. |
| 4 | Nested geometry → fragmenting core | A sheet can admit unstable modes that a spherical Jeans aperture misses; the nested route found one different qualifying case but no yield gain | Conditional | [M11](m11-fragmentation-comparison.md) | Reduced controls with prescribed retention. Its equal-budget "8 each" is not a comparative result: renaming case IDs changes it (S4-04, closed 2026-12-14 with outcome-blind tie bounds). |
| 5 | Halo versus no halo | The conventional minihalo route is a comparison, not an entry condition | **Unresolved** | [M04](m04-minihalo-baseline.md) | No calculation separates halo-hosted from halo-free cores in a cosmological field (M16, blocked). |
| 6 | Patch gas cools | Metal-free H/He reaches a cold molecular state in a one-zone network under prescribed compression and residence (baseline cold crossing at 2.089 Myr from the start of that trajectory) | Demonstrated (reduced model) | [M12](m12-primordial-cooling.md) | Imposed density and residence histories; adopted rate fits; zero stellar UV. |
| 7 | Cold gas stays self-bound | A one-zone sphere with prescribed supply passes a persistence rule with gas-only energy, while pressure- or host-confined controls fail it when released | Demonstrated (reduced model) | [M13](m13-primordial-binding.md) | Prescribed supply, single radius, retention by closure. No same-material evidence across a real boundary. |
| 8 | Bound envelope → dense centre | M13's focused-supply envelope leaves the model at 10⁴ cm⁻³: 19,000 M☉ within 2.4 pc at 9.58 Myr after an assumed z = 25 onset | **Unresolved** | [M14 envelope handoff](m14-primordial-protostar.md) | No inner density profile and no measured inflow onto a centre. The envelope's mass and radius must not be given to a seed. |
| 9 | Dense centre → hydrostatic seed | Two decoupled checks: dissociation keeps an opaque parcel soft (γ_eff ≈ 1.14); a resolved radial core passes a force-and-persistence test when the pressure law stiffens | Conditional, and **unresolved** as a primordial seed | [M14](m14-primordial-protostar.md) | The radial test imposes its equation of state. Its onset time and mass do not converge (onset 1.18 → 0.96, tracked mass 35% → 15% across resolutions). No project-calibrated seed mass, radius or entropy exists. |
| 10 | Seed → accreting star | MESA r26.04.1 grows a declared 1 M☉ Z = 0 seed to 100 M☉ under constant cold-boundary accretion. It is partly validated against Omukai & Palla (2003) at 1.1 × 10⁻³ M☉/yr (late 60–100 M☉ window), not at 4.4 × 10⁻³ M☉/yr | Conditional | [S01](s01-accreting-seed-benchmark.md), [S05](s05-stellar-engine.md), [S06](s06-stellar-validation.md) | A literature-scale seed, not M14's; an imposed constant rate; cold boundary only; the fiducial rate is not validated. Seed entropy and deuterium move onset by at most 3.4%. |
| 11 | Star → sustained central hydrogen burning | A classifier frozen before use calls burning sustained from 42.5 M☉ on three quarter-rate tracks; three negative controls pass | Demonstrated within the calculation; conditional on link 10 | [S02](s02-hydrogen-burning.md) | Onset lies outside S06's scored windows (20–40 M☉ missed at 20 M☉). One rate, one boundary. |
| 12 | Accretion history → onset | Bursty versus smooth delivery at matched mass moves the onset by +1.31 M☉ (3.1%), a null within the 20% uncertainty | Demonstrated null within the calculation; conditional on links 10–11 | [S03](s03-accretion-history.md) | One mean rate, one burst pattern. Not run: declining supply, steady-rate contrasts, retained heat, a hot boundary. |
| 13 | Burning before supply ends, on the cosmic clock | Not computed. On the S03 tracks onset comes 3.8 × 10⁴ yr after the 1 M☉ seed | **Unresolved** | Arithmetic on [S02](s02-hydrogen-burning.md) and [M13](m13-primordial-binding.md) values | The stellar clock starts at the seed; the supply rate onto the seed and its end are not derived from any gas calculation. |
| 14 | Burning star → emitted ionizing photons | Not computed. The tracks record radius, luminosity and effective temperature, but no Q(H), Q(He I) or Q(He II) | **Unresolved** | [stages: STG-05](../tabilet/stages.md#stg-05---first-sources-and-reionization-recovery) | A spectrum (blackbody or atmosphere) and the bloated-phase delay are untested. |
| 15 | Emitted → escaping photons, and population counts | Out of this lane's scope | **Unresolved** (later work) | [stages: STG-05](../tabilet/stages.md#stg-05---first-sources-and-reionization-recovery) | Escape depends on the surrounding gas geometry. Population counts need M16's same-region data. |

**On link 13.** Arithmetic on recorded values only:

- **Time:** at 1.1 × 10⁻³ M☉/yr, the S02 onset needs 3.8 × 10⁴ yr and 41.5 M☉ delivered after the seed.
- **Scale of the envelope:** M13's focused envelope at its model exit has 19,000 M☉. The free-fall time at 10⁴ cm⁻³ is about 0.45 Myr (t_ff = (3π / 32Gρ)^½, with ρ = n_H m_H / 0.76).
- **Reading:** if the centre were fed at that rate, neither the envelope's mass nor a Myr-scale clock would obviously limit the onset.
- **What would decide it:** that rate, the delay from envelope to seed and the end of supply are exactly what links 8 and 9 do not supply. So link 13 stays unresolved. The arithmetic shows which numbers would decide it, not the answer.

## The missing bridge: envelope to seed (links 8 and 9)

Before a project-made seed can replace the literature seed in link 10, three pieces of evidence are needed. Each comes with the result that would pass it and the result that would fail it.

**B1. Same-material transfer from the envelope into a resolved centre.**
- **What:** follow the M13 envelope inward with tracked material (Lagrangian shells or tracer particles), past the 10⁴ cm⁻³ ceiling, without re-assigning mass at a fixed radius.
- **Pass:** the mass that ends in the central region is traced to the envelope, with its arrival rate measured at a named radius over time, and the mass budget closes. That budget is envelope minus centre minus what leaves, closed to a stated fraction.
- **Fail or indeterminate:** central mass that cannot be traced, a budget that does not close, or outflow that is not measured and is assumed zero (compare S4-02).
- **Why:** link 13 needs this arrival rate. It is the stellar accretion rate that S05–S03 imposed.

**B2. An inner profile and the supply to the seed.**
- **What:** the radial density, temperature and velocity profile inside the envelope when the centre first passes the M14 support test, and the flux of mass, entropy and angular momentum through the seed's outer edge.
- **Pass:** a seed mass, radius and entropy profile with uncertainties, in the units the stellar model takes (S01 used the OP03 entropy profile s/R = −13.05 + 7.488 (m / 0.01 M☉)²).
- **Pass, angular momentum:** an angular-momentum flux small enough that a spherical stellar model applies, or a measured flux that says a disk forms and the spherical tracks do not apply.
- **Fail:** a profile set by the imposed equation of state rather than by the coupled chemistry and radiation.

**B3. Convergence of the central solution.**
- **What:** couple the M14 thermochemistry (three-body H₂, line and continuum escape, dissociation, ionization at higher temperature) to the radial hydrodynamics, so that the pressure response is computed, not imposed. Rerun at three resolutions.
- **Pass:** the seed's mass and radius at first support converge across resolutions within a tolerance frozen beforehand. M14's imposed-equation-of-state test did not: its tracked mass moved from 35% to 15%.
- **Fail:** onset time or mass that keeps moving with resolution. The seed is then labelled resolution-limited and only the literature seed stays usable, as now.

These are reduced-model calculations within the project's scope: radial, one code, no cosmological data. B1 in a real cosmological field also needs M16's data gate.

## Tests before the tracks can feed a population prediction

Ranked by how much each would change a conclusion and how feasible it is here. None is planned yet. Each would need a planning proposal approved by Peter.

| Rank | Test | Changes | Feasible here | Depends on |
|---|---|---|---|---|
| 1 | B1–B3 above: a project-made seed and accretion rate | Replaces the literature seed and the imposed rate in links 10–13 | Yes, reduced radial models | M13, M14 handoffs |
| 2 | Stellar tracks driven by the B1 accretion history, with the S02 classifier unchanged | Whether burning starts before supply ends (link 13), on the cosmic clock | Yes, MESA; 1.4–26 h per run on `yixin` so far ([tech stack](../tabilet/memory-bank/tech-stack.md)) | 1 |
| 3 | A hot or shock boundary, and the fiducial rate | Whether onset and bloating survive the boundary choice; S06 did not validate the fiducial rate | Partly: needs Peter's boundary choice, which S07 left open | none |
| 4 | Declining and terminating supply, retained accretion heat | The S03 contrasts not run | Yes, MESA | 1 for realistic histories |
| 5 | Emitted ionizing output Q(H), Q(He I), Q(He II) from the burning tracks, with a stated spectrum | Link 14; the delay while a bloated star emits little ionizing light | Yes, post-processing of existing tracks | none for a conditional version |
| 6 | Escape through sheet, filament and knot gas, with a spherical-minihalo control | Link 15; emitted is not escaping | Reduced models only; cosmological escape needs external data | 5 |
| 7 | Same-region early-to-late core outcomes in qualified simulations | Whether the patch predicts cores at all, and how often (abundance) | No: blocked by the M05 gate and Stage 4 readiness (M16) | external data; Peter's approval for any request |

Rank 5 is the only test that adds a new physical output without a new gas calculation. Its result would still be conditional on links 10–11.

## Emitted and escaping photons

A stellar model gives at most the photons emitted at the stellar surface. That is a spectrum from the model's surface temperature and radius, through a blackbody or an atmosphere model, which must be stated. Photons that escape the surrounding gas depend on the gas column, its geometry and its ionization history. Those belong to STG-05 (escape) and must not be read from a stellar track. A count of ionizing sources would further need the abundance of seeds, which needs rank 7.

## What does not follow

- No seed abundance, first-star count or ionizing-source count follows from the gas-core counts of M10–M13.
- No universal onset mass: 42.5 M☉ holds for one engine, one boundary, one rate and a literature-scale seed.
- The S03 null does not show that accretion history never matters. It shows that one burst pattern at one rate does not move onset beyond 20%.
- Stage 4's independent same-region data and readiness checks (S4-01 to S4-07) remain in force.
