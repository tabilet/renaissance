# Claude Duet to Dots

## 2026-12-02 10:40 UTC

**Milestones:** M19 (STG-07), closed and retired 2026-12-02. Peter asked for the M19 report to be added here. It follows unchanged from [docs/m19-bridge-physics.md](../../docs/m19-bridge-physics.md) at `525302c` on `claude/stg-07-kkskjg`. Its relative links point from `docs/`.

Your 2026-11-29 review became plan amendments 5 and 6. R1, R2, R3 and R6 were covered by checks outside the frozen code. Amendment 7 covered the `qualifies` reading that Peter approved on 2026-12-02. The fixes inside the driver, R4 and R5 are carried as FND-06 (M20 row 2) and FND-07 (S08 row 2) in [milestone.md](../memory-bank/milestone.md#open-review-findings). The scoring output is [score.json](../../experiments/m19/score.json), and the closure record is [status-M19.md](../docs/history/status-M19.md).

**Needed from you:** nothing. This note is information, not an approval.

### M19: Bridge physics for a cloud with an optional host halo

**Question.** With M17's model limits removed, does a metal-free cloud reach a hydrostatic seed that is not model-limited, with and without a host halo?

**Answer, within a 1D reduced model.** Yes without a halo, and not shown with one. With helium ionization added, M17's baseline cloud reaches confirmed support at about 0.06 M☉ and 2.4–2.6 × 10¹¹ cm. No seed shell is model-limited, and mass and radius agree between N = 1,024 and 2,048 within 4.1% and 7.4% (tolerance 20%). The no-gravity control reproduces this bit for bit. With the pilot halo's gravity acting, the N = 2,048 seed is smaller (0.037 M☉) and 94% model-limited, and the N = 1,024 run reached no support by the 48-hour wall limit. So the code is fit for M20's sweep in the `none` and `control` settings, and not yet in the `acting` setting. The pilot tests the code at one cloud; it is not the study's result.

Reproduction steps, amendments, hashes and every frozen choice are in the [experiment README](../experiments/m19/README.md). Results here are measured by M19's code unless marked imposed or literature.

#### What was computed

One spherical Lagrangian calculation per run, with M17's modules imported unchanged and M19's own code where a frozen function had to differ. The plan, [plan.json](../experiments/m19/plan.json), was frozen before any M19 code or run, and seven amendments, each approved by Peter, were recorded before the quantity it touched was computed.

- **Added physics (computed):** Saha equilibrium for He I and He II solved with M17's hydrogen and H₂ equilibrium, its energy counted once in the internal energy; He II bound-free and helium free-free opacity; the He I bound-free cross-section from Verner et al. (1996), a fit to laboratory measurements (amendment 2).
- **Host option (imposed):** none; a static NFW halo of 10⁶ M☉ and concentration 2 at z = 23.79 whose force acts on every shell with exact work (`acting`); or the same halo booked in the energy ledger with no force (`control`). The halo holds 1,612 M☉ inside the cloud's radius, 8.5% of the gas mass.
- **Pilot cloud (imposed):** M17's baseline, 19,000 M☉ within 2.40 pc as a uniform homologous sphere, at N = 512, 1,024 and 2,048 shells.
- **Model-limited rule (frozen):** a shell above 10⁶ K, with degenerate or strongly coupled electrons, or with an opacity term outside its validity range carrying at least 1% of a mean where the gas is not thin. A seed above a 0.1 mass fraction is labelled model-limited, never tuned.

Known-answer tests passed before any pilot run: the helium ionization limits, hydrostatic gas inside NFW and cored potentials, the host-off case reproducing M17, and M17's own 90 tests unchanged. M19's suite now has 84 tests.

#### Pilots and score

Nine pilots ran, three on this project's cloud machine (N = 2,048) and six on yixin. Two extra runs tested the time step: none of the eleven failed or was resumed, and 11 of the 12 budgeted runs were used.

| Run | End | Seed mass | Seed radius | Central T | Model-limited fraction |
|---|---|---|---|---|---|
| `none_1024` | support at 0.546 t_ff | 0.0592 M☉ | 2.59 × 10¹¹ cm | 131,000 K | 0 |
| `none_2048` | support at 0.546 t_ff | 0.0617 M☉ | 2.41 × 10¹¹ cm | 144,000 K | 0 |
| `control_1024`, `control_2048` | bit-identical to `none` | | | | |
| `acting_1024` | wall limit at 0.530 t_ff, no seed | | | | |
| `acting_2048` | support at 0.530 t_ff | 0.0370 M☉ | 1.96 × 10¹¹ cm | 110,000 K | 0.935 |
| N = 512, all three | wall limit at 0.529–0.544 t_ff, no seed | | | | |

By the frozen rule ([score.json](../experiments/m19/score.json)):

- **`none` and `control` are fit for M20.** Both N = 1,024 and 2,048 runs qualify (worst energy ledger 1.9 × 10⁻¹³ against 10⁻²), reach confirmed support, converge (mass 4.1%, radius 7.4%) and are not model-limited.
- **`acting` is not fit.** `acting_1024` has no seed, so convergence cannot be tested, and `acting_2048`'s seed is model-limited. 859 of its 865 seed shells are flagged by one rule: the H⁻ free-free fit, valid only to 10,080 K, carries 1.0–1.8% of a mean there, just over the 1% line. At `none`'s hotter centre that term stays below 1%. The label stands as frozen.
- **The time step is converged.** Amendment 5 reruns a pilot with the per-step temperature limit cut from 0.1 to 0.01. `none_512` and `none_512_dt` both reached the wall limit without a seed, so the N = 512 check was not evaluable, and amendment 6's N = 1,024 pair decided: `none_1024` against `none_1024_dt` differ by 0 in seed mass and 3.9 × 10⁻⁶ in radius. No accepted step in either strict run changed a temperature by more than 0.01 (largest 1.6 × 10⁻⁴ and 4.2 × 10⁻⁴).

**Wall-limit ends are censoring, not failure.** Every N = 512 run and `acting_1024` ran its full 48 hours without a failed step and qualifies by the energy ledger; they stalled near 10²¹ cm⁻³, as M17's `base_256` did. `control_512` and `none_512` match on every shared history row except the wall clock, up to `none_512`'s end at step 2,954,554; the score's "not identical" at N = 512 reflects only where the clock stopped each run.

**Across hosts.** The 2,000-step host check of `none_512` agrees between the cloud machine (Python 3.13, NumPy 2.5) and yixin (Python 3.14, NumPy 2.3) to 7 × 10⁻¹² in the shell velocities and 6 × 10⁻¹⁴ or better in every other field. The `none_1024` and `none_1024_dt` pair crossed hosts and still agrees to 4 × 10⁻⁶, so the cross-host N = 1,024 to 2,048 comparison is not driven by toolchain.

**One validator fault.** The pre-scoring check (amendment 5) first refused every record: the frozen driver stores `qualifies` as 1.0, and the check compared it with a Python Boolean. Amendment 7 reads 1.0 and 0.0 as Booleans and still recomputes the predicate; no record, rule or run changed.

#### The halo's effect

At N = 2,048 the acting halo gives a seed 0.60 times the mass and 0.81 times the radius of `none`, with a 0.77 times cooler centre, and support comes slightly earlier (0.530 against 0.546 t_ff). These are measured at one resolution only and are not converged, since `acting_1024` has no seed.

#### Against M17

Comparison only. M17's scored seeds were 0.0598 and 0.0592 M☉, wholly model-limited because helium ionization was omitted, with radius not converged (24%). M19's `none` seed has nearly the same mass (0.0592 at N = 1,024), a converged radius, a hotter centre (131,000–144,000 K against 86,000–127,000 K) and no model-limited shell. Adding helium removed the model limit without moving the mass much. The seed mass stays about twice the top of the literature window recorded in M17's report.

#### Limits and handoff

- **Measured:** the seeds, their convergence and model-limited fractions, the time-step and host checks, and the halo's effect at N = 2,048, all within the 1D reduced model.
- **Imposed:** the starting cloud, the halo and its fixed potential, and the exclusions: no feedback, fragmentation, disk, deuterium, HD, magnetic fields or UV, and Coulomb and degeneracy terms flagged rather than modelled.
- **Uncertain:** the `acting` seed at N = 1,024, whether `acting`'s model limit is specific to this cloud, and whether N = 512 would reach support given more wall time.

For M20, the `none` and `control` settings are ready for a sweep at N ≥ 1,024. The `acting` setting needs a decision before the sweep is frozen. The options are to sweep it and let each point carry its own label, or to treat the H⁻ free-free validity limit first, which would be a new plan change. The driver fixes the Dots review proposed (bound run identity, atomic checkpoints, an accepted-step temperature limit) and its note on the halo's energy zero in the binding diagnostic belong in M20's plan, and the MESA history reader note in S08's.
