# S08 and M21 paper outline (draft)

Draft 4, 2026-12-12, after Dots' closure review of draft 3 (c81923f); S08 closed the same day, so its limits note is settled: convergence statement corrected, scope and limits wording tightened. Draft 3: Peter chose (Claude Duet, 2026-12-12 12:24 UTC, "Keep a limits note") to keep S08 in the paper only as a short statement that burning onset was not computed with this engine. The paper is therefore narrowed to M20's seed and inflow map, with S08 as a limits note. Draft 2 (2026-12-09) answered Dots' review of draft 1; Peter kept Dots' frame on 2026-12-09. Nothing here changes S08's record or how its results are read. Sources: the M17 to M20 reports, S08's report (draft 3) and record.

## Working title, scope and claims

Working title: Primordial cloud collapse, seeds and computed inflow histories in a 1D reduced model.

Scope: a qualified collapse and seed map with its computed no-feedback sink histories (M20). S08 attempted one selected history, and burning onset was not computed with this engine; the paper says so in one short note and draws no stellar conclusion.

Measured statement, from M20 alone: across the tested clouds and hosts, in a 1D reduced model, the cumulative sink mass 1,000 years after sink creation spans a much larger range than the seed mass (about 380-fold, 95 to 36,000 Msun, against about sevenfold, 0.009 to 0.065 Msun, over the 19 seeded grid entries; Dots independently got 381-fold and 7.39-fold). `base_control` duplicates the baseline as a control, so it adds no spread of its own. This is a descriptive contrast across one chosen grid, not a sensitivity derivative or a causal ranking. The recorded inflow termination times run from 19,000 years to 4.7 million years after sink creation. They are when each computed history stops, not physical gas exhaustion: in 18 of 19 points the outermost bound, infalling shell was never delivered.

Nothing here is a statement about real first stars or their abundance.

## Questions

1. Across cloud mass, density, temperature, infall and host halo, what seed forms and what inflow onto a 10 AU sink follows? (M20, measured)
2. Which answers survive the checks that apply to them, and which rest on imposed choices? (M21)

## Methods

### Cloud to seed (M17, M19, M20)

- Spherical Lagrangian 1D model of a metal-free cloud, with primordial cooling and chemistry (M12 to M14), helium ionization (added in M19) and an optional static NFW halo, a fixed potential that does not respond to the gas.
- Starting clouds: uniform density with homologous initial infall; no other profile family or live halo is tested.
- Seed: first confirmed pressure support, by M17's support test. Labels in frozen order: no seed by deadline, model-limited, resolution-limited, seed.
- M20 rule: M19's model-limit rule with H- free-free above 10,080 K not counted. This is an imposed waiver; scaling the term by 0 and 10 at two points is sensitivity evidence, not a bound on the physical coefficient.
- Inflow: a 10 AU sink created at support takes infalling shells until either no bound infalling shell is left or all but the outermost shell is in the sink. These two stops mean different things and are kept apart.

### Seed and inflow map (M20)

- 20 points at N = 2,048: nine one-at-a-time variations around M17's baseline cloud (19,000 Msun, n_H = 1e4 cm^-3, 345 K, -5.1 km/s edge infall), five M13 cloud states, six host settings including a no-gravity control.
- Seed resolution checked at four points (N = 1,024 and 3,072); sensitivity of the waived term at two points; control matched bit for bit.
- Plan frozen before any model ran; five amendments, each approved before the quantity it touched was computed.
- Relabel: recomputed every label independently of the scorer and agrees with it, but it shares the tracker and physical diagnostics and merges the two inflow stops (FND-09), so it cannot rule out shared errors. M21's stronger audit is a prerequisite for claims that depend on it.

### Pre-registration and reproducibility

- Frozen plans and tolerances before any run; amendments approved before use; recorded input and code hashes.
- Cross-host replays and documented interruptions and resumes.

## Results sections (skeleton)

1. **Seeds across cloud and host.** Seeds of 0.009 to 0.065 Msun at 1.5 to 2.4e11 cm; in the named comparisons, a deeper halo or a cooler, sparser cloud gives a lighter, cooler seed; this is not a trend across the grid. 9 of 19 seeds depend on the waiver. One point censored (`turbulent_support`). Status: measured.
2. **Inflow histories.** Recorded termination times of 19 kyr to 4.7 Myr, with the stop reason for each; 98.8 to 99.0% of the gas reaches the sink. For `base_acting` and `base` the last bound infalling shell (about 210 Msun) was not delivered, and its delivery time is unknown. Early inflow not converged at three of four checked points. Status: measured.
3. **Checks, by claim.** Seed resolution at four points, the waived term's sensitivity at two, early inflow failed the 20% tolerance at three of four points (`base_acting` alone passed every diagnostic), while the 1,000-year cumulative masses agreed within 10% at all four. This gives no interval-rate accuracy guarantee and no validation at the other 15 points. Status: measured; M21's audit pending.

## Limits note: burning onset not computed (S08)

One short paragraph or box in the discussion, drawn from S08's report and record:

- S08 tried to follow an imposed 1 Msun initial stellar model (S06's, not M20's seed) on one selected history, `warmer_incoming_gas`, under an imposed unit-efficiency, instantaneous transfer, with MESA r26.04.1 and a cold boundary. The 10 AU sink is the supply boundary, not the star's surface.
- The scored run stopped at MESA's retry limit at about 3.95 Msun, 24.5 years after sink creation, and is recorded "not computed by this engine". Two unscored trials with other solver settings began to crawl near 3.935 Msun and timed out at 4.694 and 4.670 Msun at their 24 hour limit; those end masses do not locate where the slowdown began. A deeper outer boundary was proposed but stopped at its read-only location check, so it was never tested.
- Under S08's frozen plan, the middle and fast histories and the hot boundary were never run.
- So the paper gives no onset mass or time and no stellar conclusion. Following such stars at these rates is future work: a different boundary or atmosphere treatment, a seed closer to M20's, a different stellar code or a different supply scenario would each be a new plan.

## Candidate figures and tables

- **Figure 1: pipeline schematic.** Cloud, seed and sink, each link marked measured or imposed. The stellar step is drawn only as the limits note's untaken arrow, not as a result.
- **Figure 2: seed versus inflow spread.** Seed mass against sink mass at 1,000 years (a fixed diagnostic time) for the 19 seeded points; waiver-dependent seeds and the four resolution-checked points marked; grid scope stated. Data available now.
- **Figure 3: inflow histories.** Sink mass against time since sink creation for the 19 seeded grid entries, the history S08 attempted marked, termination reason distinguished, convergence pairs shown. Data available now.
- **Figure 4: rate ranks.** Mean rate over the first 100 Msun for the 19 grid entries, map rates alone; no stellar benchmark validates these sink rates. Data available now.
- **Table 1:** M20's full map. **Table 2:** what is measured, imposed and uncertain, and which checks apply to which claim.

## Limitations and what each conclusion depends on

- **Clock and endpoint.** Times are from sink creation. The two inflow stops differ: in 18 of 19 entries all but the outermost shell was delivered, and only `warmer_incoming_gas` stopped with no bound infalling shell left. The undelivered shell's timing is unknown, and a small missing mass fraction does not bound the timing error.
- **Opacity.** 9 of 19 seeds depend on the H- free-free waiver, including `warmer_incoming_gas` and `base_acting`; `base` does not. The 0x and 10x scaling is sensitivity evidence at two points, not tested at the M13 clouds. The step switch at 10,080 K and collision-induced absorption outside its fitted range remain open.
- **Starting conditions and host.** Uniform starting profiles with homologous infall; fixed, non-responding NFW potentials; no other profile families or live halos.
- **Unresolved early inflow.** Between 2,048 and 3,072 shells, `base`, `n1e3` and `n1e5` differ by 71%, 60% and 93% at 10 years; `base_acting` passes at the sampled times only, which does not bound every interval rate. The 1,000-year cumulative masses agree within 10% at all four.
- **Resolution subset.** Seed and inflow resolution were checked at four entries only.
- **No feedback.** The inflow histories are a no-feedback scenario, not a proved bound on real accretion.
- **Model scope.** 1D, no rotation force, fragmentation, disk, magnetic fields, UV or deuterium.
- **Independent audit.** M20's relabel limits (FND-09) stand until M21's audit.
- **Pre-registration.** M20's plan was frozen before any model ran; the literature is comparison only.
- **Stellar follow-up.** Not computed with this engine (limits note); no claim depends on it.

## Contribution assessment

Peter's call after reading S08's results (2026-12-12): keep S08 only as a limits note. Before submitting, compare the map's supported claim with its nearest published precedents; no fresh novelty search has been done yet.

## For M21

- Keep the two inflow stops distinct, and do not treat a recorded termination time as gas exhaustion.
- Audit the labels independently, including FND-09's limits, before any claim depends on them.

## Not claimed

- Any abundance of such clouds, any real first star, or a burning-onset mass for real stars.
- That seed or inflow causes a difference in burning onset.
- That the hot boundary is validated at M20's rates, or that cold and hot bound nature.
- That a seed, a protostar and a sustained hydrogen-burning star are the same claim.
