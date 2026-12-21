# Paper I · Testing thermal feedback on new compression histories

**The one-update forecast passed the electron comparison on 16 previously untested histories.** Raising the initial electron fraction changed the first-cooling decision for 2.9451% of uniform deadlines. The forecast gave 2.9575%. Its error in locating the affected intervals was 0.03158% of deadline mass. The initial H₂ effect stayed small at 0.0781%.

This is a prospective test of [the approximation](thermal-feedback.md) against the coupled M12 equations. The model requires one reference trajectory for each forcing history. Both calculations share the reduced chemistry and cooling law. The test measures transfer across initial chemistry on new histories. It supplies no independent validation of the rates or of actual halo lifetimes.

## What was held back?

The [protocol, driver and inputs](https://github.com/tabilet/renaissance/commit/db661fe7d363c9368b7881b75420969b8da6f8f0) were committed before prediction. The reference and both forecast passes for [150](https://github.com/tabilet/renaissance/commit/ff9ab2594ed7f1d7bf5df720f0d13717bc33e577) and [420](https://github.com/tabilet/renaissance/commit/ffe981f85b5c9bf00be19dcb3ec31c8ba495190a) H nuclei per cm³ were committed and verified before computing the coupled targets for [150](https://github.com/tabilet/renaissance/commit/494f175743108ad8216ddf95b906f89aa9102594) and [420](https://github.com/tabilet/renaissance/commit/8c71c7ca5e8fde263e37b4eb324a7de9f7a56813). No model coefficients or score thresholds changed.

The [design](reproducibility/validation.md) crossed two densities, two durations and four compression shapes. All runs started at 6 H nuclei per cm³ and 180 K with a fixed redshift of 20. Each history contributed one reference and eight unseen target states at each of two resolutions. The 128 targets per resolution form 48 matched comparisons per axis. These share states and are equally weighted design contrasts.

Compare electrons per H nucleus from 0.0001 to 0.0004 at fixed seed, or H₂ molecules per H nucleus from 0.0000006 to 0.000006 at fixed electron fraction. First cooling requires density at least 100 H nuclei per cm³, temperature at most 500 K and H₂ fraction at least 0.0001 together. Every target entered by the end. A delay changes the first-entry decision only if the common deadline falls between the entries.

## Did the model find the right time intervals?

The deadline is uniform over the six Myr after compression. The affected share M measures the fraction of deadlines for which the two coupled members disagree. The loss L measures where their predicted and actual high-minus-low labels differ. It penalizes a reversed direction twice. Thus matching the average alone cannot earn a pass.

| Vary only | Coupled M | Forecast signed share | One-update L | Decision |
| --- | ---: | ---: | ---: | --- |
| Electrons | 2.94511% | 2.95749% | 0.03158% | Passed |
| Initial H₂ | 0.07807% | 0.08406% | 0.01923% | Below the effect threshold |

Ten of 16 electron history means cleared 1%. The one-update forecast reduced loss by 98.93% relative to predicting no change. It cleared both the 25% improvement requirement and the 1% absolute loss limit, including the numerical uncertainty envelope. For the seed, even the largest individual affected share was only 0.294%. The design gives no predictive credit for effects below the reporting threshold.

![Coupled and predicted shares for every history](reproducibility/validation/validation.svg)

The panels have different scales. Each bar averages three matched pairs. For the 4.7 Myr ramp to 150, moving most of the compression to the first half eliminated the electron difference during the hold. Moving it to the second half yielded a 5.58% difference. A zero here allows distinct first entries during compression.

| Shape | Coupled electron share | Electron loss | Coupled seed share | Seed loss |
| --- | ---: | ---: | ---: | ---: |
| Steady | 3.5556% | 0.0318% | 0.0981% | 0.0224% |
| Early | 1.6638% | 0.0277% | 0.0399% | 0.0137% |
| Late | 3.7781% | 0.0340% | 0.1115% | 0.0242% |
| Pause | 2.7830% | 0.0328% | 0.0627% | 0.0166% |

The largest electron interval error occurred for the paused 1.4 Myr ramp to 420 at the lowest seed. The coupled pair differed from 17.11 to 135.28 thousand years into the hold. The forecast placed it at 17.24 to 141.79 thousand years. Most of the error came from the later boundary. [All interval endpoints](reproducibility/validation/intervals.csv) are in Myr.

## Did a second update help?

The second update was reserved for a convergence check. All 128 target times were finite. The following errors include entries during the ramp and exclude the reference.

| Diagnostic | One update | Two updates |
| --- | ---: | ---: |
| Mean absolute entry error | 1,090 yr | 80 yr |
| Largest absolute entry error | 6,503 yr | 278 yr |
| Electron interval loss | 0.03158% | 0.00199% |
| Seed interval loss | 0.01923% | 0.00135% |

Mean errors fell at both resolutions. At fine resolution the second update improved 117 cases, worsened eight and tied three. In all three ties, density was the final cut. Both forecasts and the coupled calculation shared that exact density crossing. The largest change between forecast passes was 6,595 years. This supports aggregate improvement, with no proof that further iteration will converge for every trajectory.

## Numerical checks and interpretation

The original model and both update formulas were unchanged. The driver splits at the new compression knots and the 300 K chemistry switch. Across targets and corrected predictions, first entries shifted by less than 2.5 × 10⁻⁹ Myr between resolutions. The largest target heat residual was below 1.6 × 10⁻¹⁰ and the largest prediction balance residual below 2.8 × 10⁻¹⁰. An independent calculation of signed interval overlap from saved event times agreed with every score envelope. Numerical agreement at this precision does not measure physical uncertainty.

**Recommendation.** Keep one update as the tested prediction for this domain and two as the diagnostic. The next scientific uncertainty is how often real gas has the assumed starting chemistry and actually leaves during the identified windows. That requires independent joint initial states and measured residence histories. The present result cannot establish a halo fraction, gravitational retention or star formation.

[Reproduction](reproducibility/validation.md) · [Entry times](reproducibility/validation/entries.csv) · [Scores and envelopes](reproducibility/validation/scores.json) · [Checksums](reproducibility/validation/SHA256SUMS)
