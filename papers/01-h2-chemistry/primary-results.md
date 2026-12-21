# Paper I · A small H₂ seed effect and a failed finite-change forecast

[Design](numerical-experiment.md) · [Derivation](analytical-derivation.md) · [Reproduction and data](reproducibility/README.md) · [All scores](reproducibility/primary/scores.json)

**Primary comparison completed.** Under a uniform interruption during the six-Myr hold, raising the initial molecular fraction tenfold changed first-entry status for **0.128%** of deadlines on average. Raising the initial electron fraction fourfold changed it for **4.360%**. All 54 coupled trajectories entered the cold molecular state and remained there through the end. An endpoint-only comparison at six Myr would have missed both timing effects.

The coupled local derivative passed all 12 checks. The approximation that transfers prescribed coefficients from one reference parcel to another failed the electron comparison. It predicted an effect at **99.257%** of deadlines. These findings concern imposed initial states and compression histories in M12’s reduced model. The percentages describe the specified interruption laws and equal design weights. We have no measured distribution of cloud lifetimes here.

## 1. How much time changes the decision?

For each compression compare $f_0=6\times10^{-7}$ with $6\times10^{-6}$ at each fixed electron level, or $x_0=10^{-4}$ with $4\times10^{-4}$ at each fixed seed level. Fractions are per H nucleus. The middle settings are $f_*=2\times10^{-6}$ and $x_*=2\times10^{-4}$. The cold state requires $n\ge100$ H nuclei per cm³, $T\le500$ K and $f\ge10^{-4}$ together. Temperature was the last cut in every grid cell.

The table gives the mean share of uniform deadlines for which only the high member has entered, averaged over the three fixed levels of the other variable. The reference time starts at compression onset. The deadline clock starts at ramp end. Density is in proper H nuclei per cm³ and times are in Myr.

| Final density | Ramp | Reference entry | H₂ effect | Electron effect |
| ---: | ---: | ---: | ---: | ---: |
| 120 | 0.8 | 1.66912 | 0.2291% | 8.8875% |
| 120 | 3.2 | 3.75321 | 0.2601% | 7.6467% |
| 120 | 6.4 | 6.53175 | 0.2123% | 6.2622% |
| 360 | 0.8 | 1.00692 | 0.0454% | 2.7499% |
| 360 | 3.2 | 3.10715 | 0.0211% | 0.6120% |
| 360 | 6.4 | 5.28529 | 0 | 0 |

Across 18 contrasts per axis, the higher member always entered sooner. Raw advances were 0.00150–0.02635 Myr for H₂ and 0.16339–0.54007 Myr for electrons. The longest electron advance occurred during the 6.4 Myr ramp to 360 at the lowest seed. Both members entered before the ramp ended, leaving no hold-time difference. In six seed pairs and three electron pairs both entries preceded the hold.

The **mean clipped interval** was 7,681 years for the seed and 261,583 years for electrons. For H₂ the largest single share was 0.382% at density 120, ramp 6.4 Myr and the lowest electron fraction. The conservative mean upper bound is 0.128013%. Even the largest individual share lies below the design’s 1% reporting scale. Four of six history means cleared 1% for electrons. The comparison uses different intervention sizes and does not estimate cosmological scatter.

![Intervals of changed decisions for the middle setting of the other coordinate](reproducibility/primary/windows.svg)

The figure shows the middle slice of each comparison. The H₂ panel expands the first Myr. The electron panel spans all six. Orange bars to the right edge include a predicted low member that never enters by the horizon. See [all windows](reproducibility/primary/windows.csv) and [absolute event times](reproducibility/primary/cells.csv).

## 2. What failed, and why the local test still passes

The forecast holds rates, cooling power per molecule and Compton exchange to one coupled reference history for each forcing. The [forecast record](https://github.com/tabilet/renaissance/commit/d499a033083d70b3c9bad649efdd3d473f457cad) preceded all non-reference results. The error $L$ integrates the absolute difference between predicted and observed high-minus-low labels. A no-change prediction has error $M$, the observed affected share.

| Initial variable | Coupled $M$ | Predicted signed share | Forecast $L$ | Design decision |
| --- | ---: | ---: | ---: | --- |
| H₂ | 0.1280% | 0.3972% | 0.4428% | Small average. No forecast success |
| Electrons | 4.3597% | 99.2568% | 94.8971% | Resolved effect. Transfer failed |

The electron error comes almost entirely from predicting a difference where none remained. All 18 low-electron forecasts failed to enter by the horizon. All 18 high-electron forecasts entered and subsequently reached the lower temperature limit of the model. Their first entries are known, their later occupancy is uncertain. The other 18 forecasts had the reference electron fraction. Among the 30 non-reference cells with finite predicted and coupled entries the largest absolute time error was 0.6511 Myr. Dropping the extra electron sink in the forecast gave an electron error of 94.55%, so this change alone offers little improvement.

**Example.** For the 0.8 Myr ramp to 120 with the middle seed, the coupled low- and high-electron members entered 1.1892 and 0.6538 Myr into the hold. Their disagreement lasted 0.5353 Myr. The forecast put the high entry at 0.2701 Myr and still had the low member at 643 K after six Myr. The latter actually ended at 211 K.

Equation (12) helps explain the discrepancy. At 1.5 Myr into this hold the higher-electron parcel had $f=4.69\times10^{-4}$ and $T=332$ K. The other had $f=2.63\times10^{-4}$ and $T=441$ K. The [weighted heat ledger](reproducibility/primary/target/n120-r0.8-v1.json) gives the following high-minus-low contributions in kelvin.

| Compton | H₂ abundance | Power per molecule | Total $w\Delta T$ |
| ---: | ---: | ---: | ---: |
| −0.0048 | −117.4064 | +102.6117 | −14.7995 |

The power change offset about 87% of the abundance term here. The prescribed-coefficient forecast forces this power difference to zero. This decomposition locates missing feedback. It cannot isolate a unique cause because formation, electron loss and temperature also evolve together.

**Local derivatives.** Equation (13) uses the Jacobian of the responding gas. At the same reference, $d\tau/d\ln x_0=-0.377922$ and $d\tau/d\ln f_0=-0.004606$ Myr. Across all six references and both axes, the largest upper bound on either the slope refinement difference or the tangent discrepancy was below $6.75\times10^{-6}$ Myr per log unit, below the 0.002 absolute tolerance floor. The [derivative table](reproducibility/primary/derivatives.csv) gives both step sizes. These checks support differential sensitivity near each reference. They give no guarantee for a factor of four or ten.

## 3. What survives alternative readings?

| Coupled comparison | H₂ | Electrons |
| --- | ---: | ---: |
| Early exits, first entry | 0.2302% | 7.9100% |
| Uniform exits, first entry | 0.1280% | 4.3597% |
| Late exits, first entry | 0.0258% | 0.8095% |
| Uniform exits, continuously cold for the preceding 0.25 Myr | 0.1639% | 5.1727% |

Earlier exits give the largest effects here. No coupled parcel reheated through the cut, so occupancy equaled first entry. Requiring a continuous spell moves some differences into the hold. The forecast has unknown occupancy over 90.96% of electron comparison deadline mass and 30.62% for seed comparisons. Consequently there is no precise forecast score for persistence. The primary first-entry uncertainty is below $4\times10^{-9}$ of uniform mass on each axis.

**Interaction and boundary.** Subtracting the lowest-electron seed effect from the highest-electron seed effect gave −0.382 to 0 percentage points across histories. The largest reduction was in the 6.4 Myr ramp to 120, where both high-electron seed cases entered during compression. This interaction includes timing and clipping. At the six preselected reporting times all three seeds had the same coupled occupancy within each fixed electron and history group. Of 108 groups, 80 were all eligible and 28 all ineligible. There is **no empirical bracket for the seed threshold** at those samples. The [boundary table](reproducibility/primary/boundaries.csv) gives the proposed bounds and every available label. Continuous root finding detected intervals that the point labels missed.

**Equal density exposure.** With the middle initial state at density 120, matching the 3.2 Myr ramp exposure to a shorter ramp plus hold gave 750 K versus 534 K, respectively, with molecular fractions 0.000217 and 0.000297. The constant-coefficient exposure identity alone cannot predict these coupled histories.

## 4. Verification and scope

- The [implementation and input record](https://github.com/tabilet/renaissance/commit/2d9920357f7be7096556021f681e5f4a020e09ad) precedes the forecast, [coupled targets](https://github.com/tabilet/renaissance/commit/b475ef041f45545e46b53e2f3553f084802903f5) and [score and figure](https://github.com/tabilet/renaissance/commit/d5315abb8a709b2192b4df6af336023353394c83). See [checksums](reproducibility/primary/SHA256SUMS) and [reproduction commands](reproducibility/README.md).
- Both resolutions completed 54 grid cells including six references and 48 independent local perturbations each. This gives 204 coupled trajectories across the two resolutions, excluding fixtures and development checks. The largest coupled entry-time drift was below $10^{-9}$ Myr. The largest signed-energy check residual in magnitude was below $10^{-10}$ relative and the largest scaled paired-ledger residual below $10^{-8}$. The largest sampled H⁻ lifetime to evolution-time ratio was below $6\times10^{-5}$.
- The M12 archive checks recovered the two archived entry times, short hold, transient cold case and imposed out-of-domain stop. The analytical limit, root, score and reference replay checks passed. Independently subtracting clipped crossing times and measuring interval overlap reproduced both primary means and losses. Numerical bounds describe solver comparisons under these equations. They exclude uncertainties in reaction rates and the assigned histories.
- Only the primary inner grid and local checks were run. The outer grid, pulse, molecular destruction and rate perturbation arms remain open. The manuscript question of physical prevalence requires independently prepared joint states and parcel residence data. This experiment supplies no direct validation of gravitational retention, a stellar endpoint or a UV history.

**Recommendation.** Retain the local sensitivity calculation and the small seed result within their measured range. Before expanding the grid, test whether allowing cooling power to follow the evolving temperature restores finite-change prediction. Preserve the present failure as the benchmark. Any model designed after seeing these outcomes needs a fresh comparison set.
