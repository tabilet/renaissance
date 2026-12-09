# S08 and M21 paper outline (draft)

Draft as of 2026-12-09, for Dots' review. Prepared during S08's runs, as Dots suggested and Peter asked. The main claim is provisional. Nothing here changes S08's frozen plan, its run choices, thresholds or how its results are read. Sources: the M17 to M20 reports, the S02, S05 and S06 reports, and S08's frozen plan.

## Working title and provisional claim

Working titles:

- From primordial cloud to first hydrogen burning: inflow, not the seed, sets the path (1D reduced models)
- How host and cloud conditions shape the supply onto a first protostar, and what it means for burning onset

Provisional claim, from M20: in a 1D reduced model, cloud and host conditions change the inflow onto a young protostar far more than they change the seed it forms from. Across 19 seeded points the seed mass varies about sevenfold (0.009 to 0.065 Msun). The sink mass 1,000 years after sink creation varies about 380-fold (95 to 36,000 Msun), and the supply lasts from 19,000 years to 4.7 million years. S08 then asks what three of those histories imply for when sustained central hydrogen burning starts, under a stated no-feedback supply scenario.

This claim stays provisional until S08's go, narrow or defer assessment. It is not a statement about real first stars or their abundance.

## Questions the paper answers

1. Across cloud mass, density, temperature, infall and host halo, what seed forms and what inflow follows? (M20, measured)
2. On representative computed inflow histories, when does sustained central hydrogen burning start, with a cold and, if qualified, a hot boundary? (S08, pending)
3. Which of those answers survive the numerical, resolution and sensitivity checks, and which rest on imposed choices? (S08 closure and M21)

## Methods

### Cloud to seed (M17, M19, M20)

- Spherical Lagrangian 1D model of a metal-free cloud, with primordial cooling and chemistry (M12 to M14), helium ionization (added in M19) and an optional static NFW halo.
- Seed: first confirmed pressure support, by M17's support test. Labels in frozen order: no seed by deadline, model-limited, resolution-limited, seed.
- M20 rule: M19's model-limit rule with H- free-free above 10,080 K not counted (an imposed waiver, tested at two points by sensitivity).
- Inflow: a 10 AU sink created at support; the sink takes infalling shells until none is bound and infalling, or all but the outermost shell is in the sink.

### Seed and inflow map (M20)

- 20 points at N = 2,048: nine one-at-a-time variations around M17's baseline cloud (19,000 Msun, n_H = 1e4 cm^-3, 345 K, -5.1 km/s edge infall), five M13 cloud states, six host settings including a no-gravity control.
- Convergence subset at N = 1,024 and 3,072; sensitivity subset scaling the waived term by 0 and 10; control matched bit for bit.
- Plan frozen before any model ran; five amendments, each approved before the quantity it touched was computed; an independent relabel agrees with the frozen score.

### Supply scenario (S08, imposed)

- Star mass = 1 Msun + the sink's gain since sink creation, with unit efficiency and no delay. Mdot is piecewise constant between saved rows, and timesteps end at each row edge.
- The 1 Msun star is S06's seed, not M20's seed. The sink's content at creation is not delivered.
- Three histories chosen by mean rate over the sink's first 100 Msun: slow (warmer_incoming_gas, 0.094 Msun/yr), middle (base_acting, 0.47), fast (base, 5.8). The fast history at N = 3,072 tests inflow resolution.

### Stellar engine (S05, S06, S08)

- MESA r26.04.1, Z = 0, no deuterium, S06's controls.
- Cold boundary: accreted gas takes the surface state, and accretion luminosity is radiated away.
- Hot boundary: G M Mdot / R deposited as heat, uniform per gram, in the outer 1% of the mass. It is one chosen implementation, qualified once at a constant 4.41e-3 Msun/yr against S06's OP03 windows.
- Runs: six cold (three histories, the resolution twin, mesh and timestep controls), one hot qualification, three hot histories only if qualified.

### Burning classifier (S02, unchanged)

- A row qualifies when L_H / L_intrinsic >= 0.8 and central burning per unit mass is at least the star's average. An episode is sustained after one thermal time with central fuel use >= 1e-3.
- Nine sensitivity pairs (share 0.5, 0.8, 0.9 by 0.5, 1, 2 thermal times). Components reported beside the verdict, so central burning below the share cut is distinguished from no central burning.
- At the quarter rate, S02 found onset at 42.5 Msun, confirmed at 89 Msun.

### Pre-registration and reproducibility

- Frozen plans and tolerances before any run; amendments approved before use; recorded input and code hashes.
- Independent recomputation: M20's relabel, and S08's offline recomputation of the online burning state from a restart-safe history reader.
- Cross-host replays (cloud machine, yixin, Ubuntu) and documented interruptions and resumes.

## Results sections (skeleton)

1. **Seeds across cloud and host.** M20's map: seeds of 0.009 to 0.065 Msun at 1.5 to 2.4e11 cm. A deeper halo or a cooler, sparser cloud gives a lighter, cooler seed. One point censored (turbulent_support). Status: measured.
2. **Inflow histories.** Supply ends of 19 kyr to 4.7 Myr; 98.8 to 99.0% of the gas reaches the sink; the inflow varies far more than the seed. Status: measured, early inflow not converged at three of four checked points.
3. **Burning onset on the selected histories.** Mass and elapsed time at episode start and confirmation, or the reason none was confirmed (history end, wall clock, not computed). Status: pending S08.
4. **Hot boundary.** Whether the implementation qualifies, and if so the hot tracks. Status: pending S08.
5. **Uncertainty.** U at the middle history's onset, and the inflow-resolution shift between fast and its N = 3,072 twin, reported separately. Status: pending S08.

## Candidate figures and tables

- **Figure 1: pipeline schematic.** Cloud, seed, sink, supply scenario, stellar engine, classifier, with each link marked measured or imposed.
- **Figure 2: seed versus inflow spread.** Seed mass against sink mass at 1,000 years for the 19 seeded points, waiver-dependent seeds marked. Data available now.
- **Figure 3: inflow histories.** Sink mass against time since sink creation for all 19, the three selected highlighted, convergence pairs shown. Data available now.
- **Figure 4: rate ranks.** Mean rate over the first 100 Msun for the 19 points, with the selections and S06's validated rates for scale. Data available now.
- **Figure 5: stellar tracks.** Star mass against elapsed time for each S08 run, with episode start and confirmation marked. Pending.
- **Figure 6: burning components.** Share and central burning ratio along each track, with the thresholds. Pending.
- **Figure 7: radius against supply radius.** R_star / 10 AU along each track, flagging any interval where the star fills its own supply radius. Pending.
- **Figure 8: hot qualification.** Radius and luminosity against OP03's windows. Pending.
- **Table 1:** M20's full map. **Table 2:** S08 run outcomes and stop reasons. **Table 3:** what is measured, imposed and uncertain.

## Limitations and what each conclusion depends on

This is the dependency list for the go, narrow or defer assessment.

- **Opacity waiver.** 9 of the 19 seeds pass only under the waiver, including the slow and middle histories' seeds. The fast history's seed does not depend on it. Sensitivity was tested at two points, not at the M13 clouds.
- **Unresolved inflow.** The fast history's early inflow is not converged (60 to 93% apart at 10 years at three points). The middle history converges at the sampled times only, which does not bound every interval rate. Any onset sensitive to early rates inherits this.
- **Imposed sink-to-star transfer.** Unit efficiency, no delay, no disk storage and release. Storage could reorder the histories by rate.
- **Seed choice.** S06's 1 Msun star instead of M20's 0.009 to 0.065 Msun seeds; the sink's content at creation is not delivered.
- **Boundary treatment.** Cold radiates all accretion luminosity. Hot is one implementation, qualified at one constant rate only; S08's rates are 16 to 4,000 times that rate.
- **No feedback.** Every history is an upper bound on supply.
- **Engine domain.** S06 did not validate the cold boundary at its fiducial rate, and every S08 history lies outside every window S06 validated. Every onset is labelled outside the validated domain.
- **Thermal time.** The global Kelvin-Helmholtz time may not measure core relaxation in a bloated envelope.
- **Model scope.** 1D, no rotation force, fragmentation, disk, magnetic fields, UV or deuterium.
- **Not blind.** M20's rates and the literature's expectation (bloated protostars, burning onset far above 100 Msun at these rates) were known when S08 was planned; the literature is comparison only.

## Go, narrow or defer at S08 closure

Dots' three questions, to answer from S08's scored results:

1. What new result survives the numerical and sensitivity checks?
2. Which conclusions depend on the opacity waiver, unresolved inflow, the imposed transfer, the seed choice or the boundary treatment?
3. Do we have confirmed burning outcomes, informative limits, or mainly engine limitations?

Possible shapes, for discussion and not set as criteria:

- **Go:** confirmed onsets on the selected histories that survive U and the inflow-resolution check, with the dependency list above stated.
- **Narrow:** a paper on the seed and inflow map plus informative limits, for example no onset before a history ends, or results on the cold boundary only.
- **Defer:** mostly runs not computed by the engine, or results that turn on the unconverged early inflow.

## For M21

- Distinguish where a supplied history ends from physical gas exhaustion. M20 has two stops: no bound infalling shell left (only the slow history ended this way) and all but the outermost shell in the sink, with about 210 Msun still bound and infalling (the middle and fast histories).
- Verify the clocks independently: time since sink creation, the star's age, and the wall clock across restarts.
- Verify the claims independently, including the scope limits of M20's relabel (it shares some inputs with the scorer).

## Not claimed

- Any abundance of such clouds, any real first star, or a burning-onset mass for real stars.
- That the hot boundary is validated at M20's rates.
- That a protostar, a sustained hydrogen-burning star and a seed are the same claim.
