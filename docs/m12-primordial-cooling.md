# M12: Can primordial gas cool while it is still in a patch?

**Question.** How do compression, molecular abundance, radiation and the available residence time determine whether metal-free hydrogen/helium gas reaches a cold molecular state? The aim is to hand temperature and chemical histories, uncertainties and failure cases to M13. A cold parcel may still be diffuse, unbound, externally confined or about to leave the patch.

## What is solved and what is prescribed

M12 extends [M02's one-zone control](../experiments/m02/README.md) by varying the density and heating histories, residual ionization and exposure to radiation. Evolve the electron fraction and molecular abundance rather than holding them fixed in the main runs. Use n_H for the number of hydrogen nuclei per **proper** cm³ and x_H₂ for molecules per hydrogen nucleus. Use a common chemical and thermal initial state except where it is the explicitly varied control. Density, residence, compression and pulse heating are assigned inputs: the model does not solve the momentum equation, follow a Lagrangian parcel in a simulation, or predict its lifetime.

Measure the competition between compression work, explicit heat injection, H₂ line cooling, and exchange with the radiation background. Test cooling while the gas is still compressing separately from cooling after it settles at a prescribed density. The declared cold molecular screen is a comparison diagnostic, not a universal star-formation or collapse threshold. Report entry into that screen and the final state; a crossing which does not persist until the end is different from a parcel that remains cold.

### Molecular and radiative controls

- Residual electrons help form H₂ through H⁻ and are depleted by recombination. Test initially electron-poor and mildly ionized cases. A reduced network's results depend on its adopted chemical rates and collision partners. [Galli & Palla (1998)](https://arxiv.org/abs/astro-ph/9803315) and [Glover & Abel (2008)](https://arxiv.org/abs/0803.1768) provide rate and uncertainty references.
- Separate H₂ photodissociation from H⁻ photodetachment. Do not map both to one radiation amplitude without an assumed spectrum. If using local shielding, construct N_H₂ = x_H₂ n_H L with a declared proper length L. The real columns can depend on direction, velocity and radiative transfer. Bracket the optically thin case instead of taking a chosen shielding length as fact. [Wolcott-Green, Haiman & Bryan (2011)](https://arxiv.org/abs/1106.3523)
- Test molecular radiative exchange around the CMB temperature separately from Compton temperature exchange with residual electrons. A net molecular loss that vanishes at equilibrium does not mean an automatic temperature clamp. HD can matter in sufficiently ionized gas given the right history; without suitable chemistry and rate inputs a reduced H₂ model cannot adjudicate the HD-dominated channel. [Glover & Abel (2008)](https://arxiv.org/abs/0803.1768)

The implemented trace network treats H⁻ in steady state. Radiative attachment makes H⁻ at rate k_att n_H x_HI x_e per hydrogen nucleus. Its fraction reaching H₂ is the associative detachment rate divided by the sum of associative detachment, mutual neutralization and photodetachment rates. H₂ is also lost at k_LW f_sh x_H₂. The electron fraction evolves with effective case-B recombination and mutual neutralization. Case B is a declared closure, not something established by the assumed shielding column. H₂ lines use atomic H as the explicit collision partner and an interpolation to the LTE rate, not an indefinitely density-proportional cooling coefficient.

The CMB terms use signed net molecular exchange, approximated by subtracting the same-state emissivity at T_CMB, and a separate residual-electron Compton term. [Grackle documents the emissivity-subtraction convention](https://grackle.readthedocs.io/en/latest/Parameters.html); it is an equilibrium surrogate, not line-by-line transfer. The integration carries a signed heat ledger (compression plus shock input minus H₂ and Compton exchange). The allowed reduced-model interval is approximately 10–4,000 K, n_H ≤ 10⁴ cm⁻³ and trace ionization/molecular fractions, with explicit column guards. Strong shocks, atomic or ionization cooling, three-body formation, continuum opacity and high-density collapse require an expanded model. Heating impulses prescribe energy only; they do not solve a shock jump or its chemistry.

The optional HD calculation is a static, fixed-abundance sensitivity based on [Lipovka et al. (2005)](https://arxiv.org/abs/astro-ph/0503682). Its allowed example must be explicitly prepared by an ionized history and remain in the cool, low-density, weak-CMB range. It is not included in the main integration. In one illustration at 150 K with an assigned HD/H₂ ratio 10⁻²·⁴, the HD line power is 3.85 times the adopted H₂ line power. The illustration demonstrates why the prior ionization and actual HD abundance matter; it does not establish HD dominance in the neutral baseline.

## An independent cooling-clock check

In an optically thin, isochoric limit with fixed chemistry and no heating, the time to cool from T₀ to T₁ is the integral of the heat capacity per H nucleus divided by the temperature-dependent cooling rate. This [quadrature control](../experiments/m12/cooling-clock.json) uses the M02 H₂–H rate with a harmonic transition to LTE. It excludes trajectories near the CMB, and it neither evolves the H₂ abundance nor estimates binding.

For n_H = 300 cm⁻³ and x_H₂ = 5 × 10⁻⁴, the local cooling time at 1,000 K is 0.087 Myr. But cooling to 500 K takes 0.162 Myr, to 300 K takes 0.653 Myr, and to 200 K takes 1.90 Myr. Freezing the initial rate would predict only 0.070 Myr to reach 200 K. The H₂ loss weakens as the gas cools. This is why an instantaneous cooling time cannot substitute for a trajectory and residence check. The independent quadrature checks integration of an adopted law, not the accuracy of its coefficients.

![Fixed-density cooling with the changing H₂ loss rate, compared with freezing the initial rate](../experiments/m12/cooling-clock.png)

## Results

The thermal screen requires n_H ≥ 100 cm⁻³, T ≤ 500 K and x_H₂ ≥ 10⁻⁴ (molecules per hydrogen nucleus). These are declared benchmark values rather than a universal physical threshold. Across the 21 prescribed numerical cases, 14 pass at their assigned end, one passes transiently and then fails, five complete without a crossing, and one strong shock leaves the model range and is indeterminate.

| Case | Final T (K) | Final H₂ abundance per H nucleus | Thermal screen |
|---|---:|---:|---|
| End at the same compression ramp, no hold | 612.8 | 4.23 × 10⁻⁴ | Never enters |
| Hold for 0.25 Myr after compression | 396.3 | 4.89 × 10⁻⁴ | Passes at end |
| Hold for 6 Myr after compression | 129.8 | 6.25 × 10⁻⁴ | Passes at end |
| Clean colder-supply radiation control, LW off | 136.4 | 5.37 × 10⁻⁴ | Passes at end |
| Same supply, optically thin LW loss 3 × 10⁻¹³ s⁻¹ | 523.8 | 3.26 × 10⁻⁶ | Never enters |
| Same incident LW rate, assumed 1 proper pc shielding column | 140.5 | 4.68 × 10⁻⁴ | Passes at end |
| Same incident LW rate, assumed 30 proper pc shielding column | 136.9 | 5.29 × 10⁻⁴ | Passes at end |

**Compression is not cooling.** The baseline's 2 Myr density ramp is fixed at 3 to 300 H nuclei/cm³. The mid-ramp radiative time is 4.04 Myr versus a log-density compression time of 0.65 Myr; radiation removes only about 16% of the instantaneous compression work there. Near the end it removes about 1.86 times that work. The continuous first cold crossing is at 2.089 Myr, about 0.089 Myr after compression stops, given the assigned residence. An imposed late +1,100 K pulse at 7.9 Myr lifts the same baseline out of the screen; it ends at 563.5 K after already being cold. An out-of-domain shock has no endpoint classification.

**Chemical and radiative history changes the trajectory.** In its matched colder-supply case, no initial electrons leave the H₂ seed unchanged and gas ends near 1,100 K; this model has no alternate ionization path. Lowering residual ionization by tenfold in the baseline raises its final temperature to 180.2 K. Starting the mildly ionized model at x_e = 0.02 lowers it to 107.5 K, within this reduced network only. Strong unshielded LW dissociation eliminates the thermal pass in its matched pair; two prescribed self-shielding columns recover it in this example. Those lengths bracket a model assumption, not inferred patch scales or a critical radiation field. At fixed z = 55, the radiation terms give 157.9 K versus 129.7 K when disabled, with T_CMB = 152.6 K. No clamp is applied.

**Verification.** With no radiation exchange the monatomic compression trajectory follows T ∝ n_H²ᐟ³. In an isochoric fixed-chemistry control the evolving integrator matches independent temperature quadrature within 6 × 10⁻⁵ fractionally on the three measured crossings. Changing numerical tolerances and snapshot spacing does not change any reported thermal class. Those tests check energy bookkeeping and numerical stability under the selected cooling law. They do not establish rate accuracy outside the fit or substitute for a chemistry/radiative-hydrodynamics benchmark.

## Handoff and boundaries

Carry forward the recorded temperatures, molecular fractions, time spent cold, compression work and radiation/heating histories to M13. Distinguish radiative cooling failure from unassessable physics outside the range of the reduced treatment. A higher terminal density, lower temperature, or higher H₂ abundance is evidence about that model parcel only. M13 tests gas self-binding, mass exchange and external confinement; M14 and M15 address protostars and sustained fusion. The M16 simulation comparison has its own data and [readiness gates](../tabilet/memory-bank/stage-4-readiness.md).
