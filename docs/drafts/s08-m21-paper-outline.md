# S08 and M21 paper outline (draft)

Draft 2, 2026-12-09, revised after Dots' review of draft 1 (`dots-to-duet.md`, 2026-12-09 19:59 UTC). Prepared during S08's runs, as Dots suggested and Peter asked. The central claim is provisional. Nothing here changes S08's frozen plan, its run choices, thresholds or how its results are read. Sources: the M17 to M20 reports, the S02, S05 and S06 reports, and S08's frozen plan.

## Working title, scope and claims

Working title: Primordial cloud collapse and conditional hydrogen-burning onset under computed inflow histories.

Scope (Dots' frame, kept by Peter on 2026-12-09): a conditional study of selected stellar responses to computed no-feedback sink histories, alongside a separately qualified collapse and seed map. The two parts are reported separately, and the map does not depend on any S08 outcome.

Measured statement, from M20 alone: across the tested clouds and hosts, in a 1D reduced model, the cumulative sink mass 1,000 years after sink creation spans a much larger range than the seed mass (about 380-fold, 95 to 36,000 Msun, against about sevenfold, 0.009 to 0.065 Msun). This is a descriptive contrast across one chosen grid, not a sensitivity derivative or a causal ranking. The recorded inflow termination times run from 19,000 years to 4.7 million years after sink creation. They are when each computed history stops, not physical gas exhaustion: in 18 of 19 points the outermost bound, infalling shell was never delivered.

Pending question, for S08: on three purposefully selected histories, under an imposed unit-efficiency, zero-delay transfer onto S06's 1 Msun stellar seed, is a sustained hydrogen-burning episode confirmed before each supplied history ends, and if so at what mass and time?

S08 does not evolve M20's own seeds, so it cannot compare how seed and inflow affect burning onset, and it does not show a continuous physical evolution from those seeds to burning. Nothing here is a statement about real first stars or their abundance.

## Questions

1. Across cloud mass, density, temperature, infall and host halo, what seed forms and what inflow onto a 10 AU sink follows? (M20, measured)
2. On three purposefully selected histories spanning different rate ranks, is sustained central hydrogen burning confirmed before each history ends, with a cold boundary and, if it qualifies, a hot one? (S08, pending)
3. Which answers survive the checks that apply to them, and which rest on imposed choices? (S08 closure and M21)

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

### Supply scenario (S08, imposed)

- Computed no-feedback supply histories under an imposed unit-efficiency, zero-delay transfer: star mass = 1 Msun + the sink's gain since sink creation. Mdot is piecewise constant between saved rows, and timesteps end at each row edge.
- The 1 Msun star is S06's seed, with an imposed thermal state and age, not M20's seed. The sink's content at creation is not delivered. A shared clock from sink creation does not reconstruct the stellar seed's missing formation history.
- Storage in a disk and later release, which the scenario excludes, could reorder the histories by rate.
- Three histories selected by mean rate over the sink's first 100 Msun: ranks 2, 7 and 16 of 19 (slow `warmer_incoming_gas` 0.094 Msun/yr, middle `base_acting` 0.47, fast `base` 5.8), plus the fast history at N = 3,072 as a resolution twin. No distribution or prediction for the other 16 follows.

### Stellar engine (S05, S06, S08)

- MESA r26.04.1, Z = 0, no deuterium, S06's controls.
- Cold boundary: accreted gas takes the surface state, and accretion luminosity is radiated away. S06 did not validate this boundary at its fiducial rate.
- Hot boundary: G M Mdot / R deposited as heat, uniform per gram, in the outer 1% of the mass. One chosen implementation, to be qualified once at a constant 4.41e-3 Msun/yr from the 1 Msun seed against S06's OP03 swelling and contraction windows. A pass covers only those windows, that rate and that seed, not S08's rates (16 to 4,000 times higher).
- Runs: six cold (three histories, the resolution twin, mesh and timestep controls), one hot qualification, three hot histories only if qualified.

### Burning classifier (S02, unchanged)

- A row qualifies when L_H / L_intrinsic >= 0.8 and central burning per unit mass is at least the star's average. An episode is sustained after one global thermal time with central fuel use >= 1e-3.
- All four components (share, central ratio, fuel, persistence) are reported beside each verdict. On the hot boundary the deposited heat is part of L_intrinsic, so a failed share cut is not by itself absence of central burning.
- Nine sensitivity pairs (share 0.5, 0.8, 0.9 by 0.5, 1, 2 thermal times).
- For scale only: at a quarter of S06's fiducial rate, S02 found onset at 42.5 Msun, confirmed at 89 Msun.

### Pre-registration and reproducibility

- Frozen plans and tolerances before any run; amendments approved before use; recorded input and code hashes.
- S08's online burning state is checked against an offline recomputation from a restart-safe history reader. This is a consistency check; how independent the final verdict recomputation is will be stated at closure from the evidence.
- Cross-host replays and documented interruptions and resumes.

## Results sections (skeleton)

1. **Seeds across cloud and host.** Seeds of 0.009 to 0.065 Msun at 1.5 to 2.4e11 cm; a deeper halo or a cooler, sparser cloud gives a lighter, cooler seed. 9 of 19 seeds depend on the waiver. One point censored (`turbulent_support`). Status: measured.
2. **Inflow histories.** Recorded termination times of 19 kyr to 4.7 Myr, with the stop reason for each; 98.8 to 99.0% of the gas reaches the sink. For the middle and fast histories the last bound infalling shell (about 210 Msun) was not delivered, and its delivery time is unknown. Early inflow not converged at three of four checked points. Status: measured.
3. **Burning on the selected histories.** For each run: onset and confirmation mass and time from sink creation if confirmed; otherwise "no sustained episode confirmed before the supplied history ended", "wall-clock censored" or "not computed by this engine", with the component state at the stop. A margin against the history's end is reported only for a confirmed onset. Status: pending S08.
4. **Hot boundary.** Whether the implementation qualifies at its one benchmark; hot tracks only if it does. Status: pending S08.
5. **Checks, by claim.** U applies at the middle history's onset (its numerical term unavailable if a needed onset is missing). The inflow-resolution shift applies to the fast history. Neither is an error bar for the other tracks, and U excludes seed, transfer, boundary and model-domain uncertainty. Status: pending S08.

## Candidate figures and tables

- **Figure 1: pipeline schematic.** Cloud, seed, sink, supply scenario, stellar engine, classifier, each link marked measured or imposed. The M20 seed to MESA seed step is drawn as an imposed replacement, not a physical arrow.
- **Figure 2: seed versus inflow spread.** Seed mass against sink mass at 1,000 years (a fixed diagnostic time) for the 19 seeded points; waiver-dependent seeds and the four resolution-checked points marked; grid scope stated. Data available now.
- **Figure 3: inflow histories.** Sink mass against time since sink creation for all 19, the three selected highlighted, termination reason distinguished, convergence pairs shown. Data available now.
- **Figure 4: rate ranks.** Mean rate over the first 100 Msun for the 19 points, with the selections and S06's actual validation windows; the failed fiducial cold case is not drawn as a validated rate. Data available now.
- **Figure 5: stellar tracks.** Star mass against time from sink creation for each S08 run, with onset and confirmation marked where confirmed, and the stop reason otherwise. Pending.
- **Figure 6: burning components.** Share and central ratio along each track with their thresholds, and fuel and persistence beside them. Pending.
- **Figure 7: radius against supply radius.** R_star / 10 AU along each track. Crossing 10 AU marks a limitation of the scenario; staying below it does not validate the transfer. Pending.
- **Figure 8: hot qualification.** Radius and luminosity against OP03's windows. Pending.
- **Table 1:** M20's full map. **Table 2:** every planned S08 attempt and its outcome: confirmed, history ended unconfirmed, wall-clock censored, not computed, and hot runs not made if qualification fails. **Table 3:** what is measured, imposed and uncertain, and which checks apply to which claim.

## Limitations and what each conclusion depends on

- **Clock and endpoint.** Times are from sink creation. The two inflow stops differ: no bound infalling shell left (slow history only) against all but the outermost shell delivered (middle and fast). The undelivered shell's timing is unknown, and a small missing mass fraction does not bound the timing error.
- **Opacity.** 9 of 19 seeds depend on the H- free-free waiver, including the slow and middle histories' seeds; the fast history's seed does not. The 0x and 10x scaling is sensitivity evidence at two points, not tested at the M13 clouds. The step switch at 10,080 K and collision-induced absorption outside its fitted range remain open.
- **Starting conditions and host.** Uniform starting profiles with homologous infall; fixed, non-responding NFW potentials; no other profile families or live halos.
- **Unresolved early inflow.** The fast history's inflow is 60 to 93% apart at 10 years at three points; the middle history converges at the sampled times only, which does not bound every interval rate.
- **Selection and check scope.** Three purposefully selected histories; seed resolution checked at four points; U at one history; inflow resolution at one.
- **Imposed transfer.** Unit efficiency, zero delay, no storage and release.
- **Stellar seed.** S06's 1 Msun star with an imposed initial thermal state and age, not M20's 0.009 to 0.065 Msun seeds; the sink's initial content is not delivered.
- **No feedback.** A scenario, not a proved pointwise bound on real accretion, onset time or a feedback-coupled evolution.
- **Boundary treatment.** Cold radiates all accretion luminosity; hot is one implementation qualified (if at all) at one benchmark. No cold and hot pair brackets nature.
- **Engine domain.** Every S08 history lies outside every window S06 validated; every onset is labelled outside the validated domain.
- **Classifier.** A global thermal time; on the hot boundary the heat enters the share's denominator.
- **Model scope.** 1D, no rotation force, fragmentation, disk, magnetic fields, UV or deuterium.
- **Independent audit.** M20's relabel limits (FND-09) stand until M21's audit.
- **Not blind.** M20's rates and the literature's expectation (bloated protostars, onset far above 100 Msun at these rates) were known when S08 was planned; the literature is comparison only.

## Contribution assessment at S08 closure

Dots' three questions, answered from all of S08's scored results:

1. What new result survives the checks that apply to it?
2. Which conclusions depend on the opacity waiver, unresolved inflow, the imposed transfer, the stellar seed or the boundary treatment?
3. Are the outcomes confirmed burning, informative limits, or mainly engine limitations?

Go, narrow or defer is an editorial choice made after reading all results, not a set of pass criteria. Confirmed onsets alone do not make a contribution, and a justified null need not rule out a paper. Before deciding, compare the specific supported claim with its nearest published precedents; no fresh novelty search has been done yet.

## For M21

- Define the common time origin, and onset and confirmation times, for every track.
- Report a margin against the supplied history's end only for a confirmed onset; keep right-censoring or an unresolved interval otherwise, and never substitute the last computed time for an unobserved onset.
- Keep the two inflow stops distinct, and do not treat a recorded termination time as gas exhaustion.
- Audit the labels and verdicts independently, including FND-09's limits, before any claim depends on them.

## Not claimed

- Any abundance of such clouds, any real first star, or a burning-onset mass for real stars.
- That seed or inflow causes a difference in burning onset.
- That the hot boundary is validated at M20's rates, or that cold and hot bound nature.
- That a seed, a protostar and a sustained hydrogen-burning star are the same claim.
