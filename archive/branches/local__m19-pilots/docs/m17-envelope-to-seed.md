# M17: From the bound envelope to a hydrostatic seed

**Question.** Starting from M13's bound envelope, what reaches the centre, how fast, and what pressure-supported seed forms there? This is S04's bridge B1–B3 ([S04 report](s04-patch-to-star-audit.md#the-missing-bridge-envelope-to-seed-links-8-and-9)).

**Answer, within a 1D reduced model.** A seed forms, but it is not a usable project seed. Phase 1 reaches confirmed pressure support at about 0.06 M☉ and 3–5 × 10¹¹ cm, with its centre near 10⁵ K. Every seed shell is hotter than the model's validity limit for omitted helium ionization, so the whole seed is model-limited, and its radius is not converged. Phase 2 then delivers mass onto a 10 AU sink at 0.2–2.7 M☉/yr, rates that rise with resolution and are not converged either. B1 passes. B2 and B3 fail by their frozen rules. The literature seed stays the only usable one, and S-lane tracks remain conditional on it and on an imposed rate.

Reproduction steps, run tables, hashes and every frozen choice are in the [experiment README](../experiments/m17/README.md). Results here are measured by M17's code unless marked imposed or literature.

## What was computed

One spherical Lagrangian calculation, frozen in [plan.json](../experiments/m17/plan.json) before any M17 code or run:

- **Imposed:** the starting profile. M13 is one-zone, so the envelope (19,000 M☉ within 2.40 pc, 345 K, edge speed −5.14 km/s, cosmic age 138.552 Myr, z 23.794) is spread as a uniform homologous sphere (baseline) or a centrally concentrated Bonnor–Ebert-like sphere of the same mass (sensitivity).
- **Computed:** hydrodynamics with self-gravity; M12's network with M14's three-body H₂ chemistry and Saha hydrogen ionization, binding and ionization energies counted once; optically thin H₂ lines with M14's escape proxy, collision-induced emission, and gray flux-limited diffusion; Rosseland and Planck means from analytic fits, with a shell outside a fit's validity flagged model-limited.
- **Phases:** phase 1 runs until M14's support test passes unchanged; phase 2 replaces the centre with a 10 AU sink and records the inflow until a stop (sink 100 M☉, 1 Myr, no bound infall, or a step or wall limit).
- **Rotation:** carried as rigid-rotation specific angular momentum with no force, so v_edge = 0, 1 and 4 km/s are post-processing of every run.
- **Excluded:** helium ionization, UV, magnetic fields, turbulence, fragmentation, dark matter, deuterium and HD, and seed feedback.

The code passed its known-answer tests before any scored run: static polytropes, Bonnor–Ebert stability at ξ = 6.45, Larson–Penston asymptotics, analytic diffusion, a closed energy ledger, and chemistry consistency with M12 and M14. Two frozen test limits were physically unreachable and were amended with Peter's approval after measurement (README, known-answer tests). A third amendment fixed a singular radiation matrix that crashed one run; two more set the phase 2 host and the role of runs without a seed.

Runs: six in phase 1 (N = 256, 512 and 1,024 shells; Bonnor–Ebert-like; collision-induced Rosseland opacity ×0.1 and ×10), four in phase 2. Eleven of the twelve budgeted runs were used, in three attempts.

## Phase 1: a hot, model-limited seed

Four runs reached confirmed support at t ≈ 0.54 initial free-fall times: seed mass 0.059–0.065 M☉, radius 2.8–4.8 × 10¹¹ cm, central density 2.0–3.5 × 10⁻³ g/cm³ and central temperature 86,000–127,000 K. `base_256` and `be_512` reached the 24-hour wall limit without it and are recorded as no seed by deadline.

The centre is hot from early on. Compared with the values Omukai & Nishi (1998) state in their text, the M17 centre is about twice as hot from 10¹¹ to 3 × 10¹⁶ cm⁻³ and reaches about 10⁵ K by support, against their 3 × 10⁴ K at 10²² cm⁻³. The row 4 diagnosis found no code defect: M17's own one-zone thermochemistry on M14's free-fall path stays cool, and the hot path follows from the centre compressing 2–4 times faster than free fall, close to the Larson–Penston value. Peter approved keeping the frozen rules and reporting the results as reduced-model-limited.

## Phase 2: inflow onto the sink

All four runs stopped at a 100 M☉ sink, 31–532 years after sink creation, and all qualify (worst energy ledger 1.4 × 10⁻¹⁰).

| Run | Role | Sink at creation | Rate, 1–10 M☉ | Rate, 10–42.5 M☉ | Years to 42.5 M☉ |
|---|---|---|---|---|---|
| `base_512` | scored | 1.70 M☉ | 0.95 M☉/yr | 1.61 M☉/yr | 30.7 |
| `base_1024` | scored | 2.31 M☉ | 1.76 M☉/yr | 2.73 M☉/yr | 17.0 |
| `base_256` | information | 2.00 M☉ | 0.67 M☉/yr | 0.86 M☉/yr | 52.3 |
| `be_512` | information | 0.77 M☉ | 0.20 M☉/yr | 0.20 M☉/yr | 218.2 |

These rates are far above the inflow at 0.1–1 pc in the same runs (about 0.03 M☉/yr uniform, 0.11 M☉/yr Bonnor–Ebert-like). The sink is emptying a dense inner region built during phase 1, not a steady envelope inflow. About 18,900 M☉ is still bound and infalling at every stop; no outflowing or unbound mass appears.

## B1–B3 by the frozen rules

- **B1 passes.** The mass budget (sink, bound infalling, bound outflowing, unbound) closes to 2.5 × 10⁻¹⁶ of the initial mass at every saved step (limit 10⁻¹⁰), and the sink rate is recorded to the stop. In a 1D Lagrangian code same-material transfer holds by construction; this does not test 3D transfer.
- **B2 fails.** More than half of the seed mass is model-limited: all of it, in both scored runs. The seed terms are still reported, as the plan asks: mass 0.0598 and 0.0592 M☉, radius 3.5 and 2.8 × 10¹¹ cm, with 512-to-1,024 differences of 1.0% in mass, 24% in radius and 3.8% in edge entropy. The entropy contrast s(m)/R − s(0)/R at the seed edge is about 1% of S01's 7.488 (m / 0.01 M☉)²; the EOS differs, so this compares shapes only. For the material reaching the sink up to 42.5 M☉, the centrifugal radius exceeds the seed radius by 3.6–4.4 × 10⁴ at v_edge = 1 km/s and 5.7–7.0 × 10⁵ at 4 km/s: a disk forms, and spherical tracks do not apply unless v_edge is below about 0.005 km/s.
- **B3 fails.** Seed mass converges (1.0%, tolerance 20%), seed radius does not (24%). The sink rate differs by 46% and 41% between 512 and 1,024 shells in the two windows it reaches, and the 0.1–1 M☉ window is missing because the sink starts above 1 M☉. The frozen window rule also counts the mass the sink takes at creation; without it the 1–10 M☉ rates are 0.89 and 1.50 M☉/yr, still 41% apart. The seed and the sink rate are labelled resolution-limited.

## Comparison and clock

Comparison only, never a gate. The literature values recorded in M14's report were re-checked against the full texts of Omukai & Nishi (1998) and Yoshida, Omukai & Hernquist (2008), and none was dropped.

- **Seed radius** (2.8–4.8 × 10¹¹ cm) and **central density at support** (2–3.5 × 10⁻³ g/cm³) fall inside their windows around 5 × 10¹¹ cm and 10⁻² g/cm³.
- **Seed mass** (about 0.06 M☉) is about twice the window's top of 0.03 M☉, and 6–12 times the 0.005–0.01 M☉ literature cores. A hotter centre needs more mass for support, which is consistent with this, but no run here isolates that cause.
- **Continuum trapping** is bounded, not measured. Phase 1 recorded no optical depth; the central Planck depth is 10¹³–10¹⁴ at the end of phase 1, so the crossing came below n_c ≈ 10²¹ cm⁻³. Measuring it would need a phase 1 replay that records the depth.

On M13's cosmic clock (`experiments/m13/clock.py`, unchanged), the sink forms 0.243 Myr after the envelope, at 138.795 Myr and z 23.765, in both scored runs, and S02's 42.5 M☉ is delivered 17–31 years later. The envelope never stops supplying within the runs. With spherical infall and no feedback, this is an upper bound on supply; it does not date the start of hydrogen burning, which needs a stellar model driven by the rate.

## Limits and handoff

- **Measured:** the phase 1 seeds and centres, the phase 2 inflow and mass budget, the rotation verdicts, and the clock times, all within M17's 1D reduced model.
- **Imposed:** the starting profile, the 10 AU sink, the rigid-rotation j with no transport, and the exclusions above.
- **Uncertain:** the seed radius and the sink rate are not converged, and the whole seed lies outside the helium-free model's validity. The delivery times shorten as resolution rises.

For S01 and the S lane, M17 supplies no usable project seed or inflow rate: the stellar tracks stay conditional on the literature seed and an imposed rate. The next steps are already planned in STG-07: [M19](../tabilet/memory-bank/milestone.md#m19---bridge-physics-for-a-cloud-with-an-optional-host-halo) adds helium ionization and a host-halo option to remove the model limit, M20 sweeps cloud and host properties, and S08 drives the stellar model with the computed inflow. A 3D calculation would be needed to test transfer, rotation transport and fragmentation, which a spherical model cannot.
