# M08: How much does primordial gas contribute to linear gravity?

**Question.** How far does the predicted growth of neutral gas and cold dark matter (CDM) change if we keep baryons in the background expansion but omit their *perturbed* density from the common gravitational source? This is a post-recombination approximation test. It leaves the initial fields, background expansion, gas pressure and thermal forcing in place.

## Matched experiment

Use the signed, phase-coherent [M07 CAMB transfers](m07-coupled-baseline.md) to initialize density, peculiar velocity divergence and gas temperature at z = 200, then repeat the experiment with a later start at z = 150. Both starts use their own unmodified M07 initial conditions. The published M07 transfer still contains the history of baryon gravity before each match.

Let N = ln a, and let Θ = −∇·v/(aH), where the gradient uses comoving coordinates and v is the physical peculiar velocity. In the post-drag, subhorizon approximation, δ′ = Θ and the pair share the source per Hubble time squared:

```text
S = (3/2) [ Ω_c(a) δ_c + λ_b Ω_b(a) δ_b ]
Θ_c′ = S − (2 + d ln H/dN) Θ_c
Θ_b′ = S − (2 + d ln H/dN) Θ_b
          − [k² k_B T_b/(a² H² μ m_p)] (δ_b + δ_T)
```

The baseline takes λ_b = 1; the counterfactual takes λ_b = 0. The coefficient Ω_b(a) is the physical baryon density divided by the redshift-dependent critical density. Neither changing H nor replacing the missing contribution with additional CDM is part of this comparison. Fixed neutral H/He composition sets μ. Both branches retain the M07 background temperature and ionization and the same photon/electron perturbations as prescribed external forcing of the gas temperature equation. This last step isolates the source effect within the reduced model. It does not predict how radiation or recombination would respond to a different history of gravity.

At the instant of matching, the density and flow are exactly the same. Switching off baryon gravity changes the derivative of Θ by the same amount for both components, −(3/2) Ω_b(a) δ_b, and initially leaves δ′ unchanged. The relative flow Θ_b − Θ_c changes later through the pressure term and the trajectories that produced it, rather than from a direct difference of gravity accelerations. This is why the instantaneous baryon share of the source and the accumulated difference in growth are distinct. For equal in-phase density contrasts the share would be 15.7%; thermal suppression can lower the instantaneous share, and a later match leaves less time for the difference to accumulate. In the M07 states the share at k = 100 Mpc⁻¹ is 8.6% at z = 200, 11.4% at z = 100 and 14.3% at z = 20. On k = 800 Mpc⁻¹ it is 2.9%, 2.8% and 5.1% at those epochs. These are transfers at specific modes, not aperture-averaged fractions.

The separate thermal comparison retains λ_b = 1 in both models and turns off only the *inhomogeneous* photon and electron terms in the Compton forcing. It keeps the evolution of δ_T, the mean Compton coupling and gas pressure. This is not a pressureless gas model and is not the same approximation as changing the baryon source. See [Naoz & Barkana (2005), §3](https://arxiv.org/html/astro-ph/0503196#S3) for the physical distinction between time-dependent mean sound speed and evolving temperature perturbations. The present closure comparison is more narrowly defined than their historical comparison.

## Measurements and numerical checks

Report common-support top-hat statistics for 10⁵, 10⁶ and 10⁷ solar masses in total Lagrangian mass, using the same k = 1–800 Mpc⁻¹ as in M07, and follow individual signed modes as a separate check. The transfer functions are signed responses to the same primordial mode; the aperture results summarize RMS amplitudes. Percentages for different models compare the same observable and window. A lower Θ RMS means a smaller amplitude of signed compression/expansion after removing Hubble flow. It does not count patches that flow inward, measure bulk speed or establish proper contraction.

Validation includes comparison of the complete-source reduced replay with the M07 Boltzmann transfer, sensitivity to solver tolerances and matching epoch, and a pressureless Einstein–de Sitter fixture. The fixture independently predicts the combined growing and decaying mode after a matched switch; it is a code check, not a forecast for primordial gas.

## Results

For a 10⁶ solar mass aperture (18.2 comoving kpc) and a switch at z = 200, the table gives the change in linear RMS amplitude, as a percentage of the full-source model:

| Redshift | Gas density | CDM density | Gas convergence | CDM convergence |
|---:|---:|---:|---:|---:|
| 100 | −2.78% | −1.96% | −7.54% | −7.17% |
| 20 | −13.56% | −12.51% | −20.34% | −20.17% |
| 10 | −18.20% | −17.40% | −25.12% | −25.01% |

![Gravity-only effect on density and convergence RMS with two matching epochs](../experiments/m08/gravity-impact.png)

The result persists across 10⁵–10⁷ solar masses. At z = 20 the earlier switch reduces gas density by 13.50–13.58% and gas convergence by 20.17–20.39% over these apertures. With a later z = 150 match, the 10⁶ solar mass losses at z = 20 are 12.09% in gas density and 19.06% in gas convergence. Individual very short modes respond less: at z = 20 with the z = 200 start, the gas density and convergence changes at k = 800 Mpc⁻¹ are −5.84% and −7.97%, compared with −13.49% and −20.14% at k = 100 Mpc⁻¹. Small-scale baryons contribute less to the common gravitational source.

The effect on gas and CDM convergence is similar, so their **ratio** can conceal a large change in both absolute amplitudes. At z = 20 and 10⁶ solar masses, the gas-to-CDM convergence RMS ratio remains approximately 0.99 in both runs, while each convergence RMS falls about 20%. Thus matching the gas-to-CDM ratio alone does not validate a no-baryon-gravity approximation.

The thermal-only comparison changes individual aperture density and convergence RMS by at most 0.066% over the tested grid. At individual modes it can change the thermal contrast much more: removing external perturbations increases the gas-temperature transfer by about 28% at k = 800 Mpc⁻¹ and z = 100 for the z = 200 match. The smaller, cancellation-sensitive RMS of Θ_b − Θ_c shifts by up to 1.6% when this forcing is removed. These findings quantify this single thermal simplification on the matched interval; gas pressure and the evolving mean temperature were retained throughout.

The matched complete-source reduced replay agrees with M07 CAMB to 0.016% for the individual aperture RMS measures on the sampled comparison grid. Tightening the ODE tolerance from 2 × 10⁻⁸ to 2 × 10⁻¹⁰ yields a maximum row-scaled transfer difference below 2 × 10⁻⁶ over all five evolved fields and both starts. The archive preserves exact equality at the selected match and uses NaN for snapshots that precede each match. On the aperture response itself, the tolerance repeat changes the gravity result by at most 0.00015 percentage points. Keeping alternate native k nodes changes individual gravity responses by at most 0.00020 percentage points, and cutting the upper octave changes them by at most 0.033 percentage points. The relative-convergence RMS is more sensitive (up to 0.38 percentage points for the latter cut). These checks distinguish numerical changes from the much larger gravity sensitivity.

## Scope

This experiment applies to the sampled post-drag neutral gas and linear modes. It tests one gravity approximation on a matched post-recombination evolution, not a cosmology that has lacked baryon gravity since the beginning. At late enough times the linear RMS on the smallest apertures becomes of order unity. The resulting numbers quantify the model difference, not the nonlinear collapse fraction or abundance of primordial sources. M09 will use the complete-source baseline to build the linear density-to-flow control before any patch selection.
