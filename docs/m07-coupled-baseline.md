# M07: Coupled linear evolution of neutral primordial gas and cold dark matter

**Question.** At first-star mass scales, how do the linear density and peculiar inflow of primordial gas evolve from recombination to the early dark ages, relative to cold dark matter (CDM)? This establishes the full-gravity reference for M08. The treatment near recombination includes radiation and ionization; "neutral gas" here describes the post-recombination gas, not the entire integration.

## Model and measurements

We evolve adiabatic scalar perturbations in spatially flat ΛCDM, with both baryon and CDM perturbations sourcing gravity. The background gas temperature and residual electron abundance determine Compton coupling to the CMB. The perturbed temperature enters gas pressure; the CDM has no such pressure. Late astrophysical photoheating, a coherent streaming background, cooling and collapse are outside this linear reference. The baryon and CDM transfers share the same unit primordial curvature perturbation, so we can construct both densities and velocities using the same phases in a 3D realization.

The convention is that positive Θ is convergence of the **peculiar** velocity. With k in Mpc⁻¹ and the physical Hubble rate H in km s⁻¹ Mpc⁻¹, $\Theta=-\theta/(aH)$ and $\mathbf{v}(\mathbf{k})=iaH\mathbf{k}\Theta/k^2$. Peculiar convergence does not by itself imply proper contraction: the proper strain contains $H I$ in addition to the peculiar gradient. See [M06 for the equations](m06-linear-physics.md).

Newtonian-gauge continuity for pressureless matter is $d\delta/d\ln a=\Theta+3d\phi/d\ln a$. The common metric contribution cancels in the baryon-minus-CDM difference in the nonrelativistic matter-continuity convention. Validate this relation rather than equating the individual density derivative with convergence near horizon scales. CAMB's synchronous CDM-rest density is distinct from Newtonian density; its built-in Newtonian velocity outputs supply both species' velocity divergences. Thermal or ionization contrasts also transform by their respective background logarithmic slopes if exported into Newtonian gauge.

The aperture statistic is the linear RMS computed with a spherical top hat $W(kR)$ and primordial curvature spectrum $\mathcal P_{\mathcal R}=A_s(k/k_*)^{n_s-1}$:
$$
\sigma_X^2(R,z)=\int d\ln k\; \mathcal P_{\mathcal R}(k) W(kR)^2 T_X(k,z)^2.
$$
Covariances use signed products $T_X T_Y$. We report a predeclared range of total Lagrangian masses, $10^5,10^6,10^7\,M_\odot$, with $R=(3M/4\pi\bar\rho_{m,0})^{1/3}$. The window defines the measured statistic. The physical gas response and its scale dependence are already included in the transfer; the aperture is not an additional gas pressure model or a fitted clump size.

## Solver and reference comparison

The baseline is [CAMB 2.0.5](https://github.com/cmbant/CAMB/tree/2.0.5), with Recfast recombination and both thermal perturbation switches enabled. The Planck-like flat background uses H₀ = 67.4 km s⁻¹ Mpc⁻¹, Ω_b h² = 0.0224, Ω_c h² = 0.120, T_CMB,0 = 2.7255 K, and helium mass fraction 0.245. For this controlled benchmark all three effective neutrino species are massless (N_eff = 3.044); this is not an exact reproduction of the Planck likelihood baseline. A_s = 2.10 × 10⁻⁹ and n_s = 0.965 at k_* = 0.05 Mpc⁻¹. Cosmic reionization is disabled by design. See [Planck 2018 results VI](https://arxiv.org/abs/1807.06209) for the observational reference and the [CAMB background and evolution API](https://camb.readthedocs.io/en/latest/results.html) for the numerics.

[CLASS v3.3.4](https://github.com/lesgourg/class_public/releases/tag/v3.3.4) reproduces late low-k species ratios with its perturbed-recombination switch on, on six common modes from k ≈ 0.0503 to 10.40 Mpc⁻¹. At z = 10–400 the largest absolute discrepancy in the tested δ_b/δ_c or Θ_i/δ_c ratios is about 4 × 10⁻⁵. The largest baryon-convergence ratio discrepancy rises to 0.033 near z = 1100, even with Recfast selected in both codes. The CLASS run with this switch enabled fails at higher k in the chosen configuration. The auxiliary run with the switch **off in both** agrees at k ≈ 33–329 Mpc⁻¹ to approximately 1.2 × 10⁻⁴ in those ratios, but it does not validate the production thermal closure at those wavenumbers. Independent first-star-scale temperature validation remains limited. These are two Boltzmann codes' linear results, separate from nonlinear hydrodynamics.

## Results

The representative aperture has 10⁶ M☉ in total Lagrangian mass and a comoving radius of 18.2 kpc. The table and figure show the contribution to its RMS from k ≥ 1 Mpc⁻¹. This deliberately conservative lower bound is well inside the horizon over the interval. The full sampled range is also reported in the data, including the longer modes excluded by this diagnostic; the short-mode restriction is particularly important for baryons near recombination.

| z | Gas density RMS | CDM density RMS | Gas convergence RMS | CDM convergence RMS |
|---:|---:|---:|---:|---:|
| 1100 | 4.744e-05 | 0.01382 | 0.0003947 | 0.01022 |
| 200 | 0.02881 | 0.0565 | 0.04501 | 0.05093 |
| 100 | 0.07519 | 0.1066 | 0.09528 | 0.1003 |
| 20 | 0.4474 | 0.4868 | 0.4736 | 0.4791 |
| 10 | 0.8788 | 0.922 | 0.9069 | 0.913 |

![Baryon and cold dark matter density RMS and normalized convergence RMS versus redshift for short modes on a 10⁶ solar mass aperture](../experiments/m07/aperture-evolution.png)

At z = 100, gas density RMS is about 71% of the CDM value, while its convergence RMS is about 95%. These are RMS amplitudes of a smoothed contrast or a signed velocity gradient, not fractions of converging regions or ratios of particle speeds. For the smallest aperture (10⁵ M☉) at z = 10, the linear gas density RMS is 0.99 in the selected band and 1.03 over the full sampled band; CDM exceeds unity in both. This supports examining the timing and geometry of inflow, rather than assuming that high density alone identifies sites. The density contrast can subsequently grow to order unity on the smallest apertures; late linear predictions are controls, not reliable estimates of collapsed structures.

The homogeneous gas cools from roughly 3,001 K at z = 1100 to 168 K at z = 100 and 9.31 K at z = 20; at z = 20 the CMB is still about 57.2 K. This difference follows from gas cooling faster than the radiation as residual Compton coupling weakens. These temperatures describe the mean gas before astrophysical heating, rather than shocked or halo gas.

## Numerical checks and scope

The production run contains 214 wavenumbers from 0.001 to 800 Mpc⁻¹ and 162 redshifts from 1100 to 10. Relative continuity agrees to about 10⁻⁴ in post-drag modes k ≥ 1 Mpc⁻¹, using the maximum transfer magnitude at each redshift as scale. Exported relative velocity agrees independently with the difference of Newtonian velocity transfers to about 3.4 × 10⁻⁵ in the same type of normalization. The density and velocity outputs of patched and stock CAMB agree to about 1.2 × 10⁻⁷ at matched precision and sample points. The patch exposes existing thermal variables; it leaves the dynamics unchanged. The normalization integral independently reproduces CAMB's standard σ₈ to 0.013%.

On the shared k = 1–800 Mpc⁻¹ band and 20 common epochs, changes in grid and solver settings shift individual density or convergence RMS by at most 0.26% across the three apertures. Removing modes above 400 Mpc⁻¹ changes the individual RMS by at most 0.21% in the tested band. The smaller relative convergence signal is more tail-sensitive: its RMS shifts by up to 7.6% on that upper-band cut. This cutoff test does not bound modes above the exported maximum. By z ≤ 200, the largest same-channel, row-scaled transfer difference is about 1.6 × 10⁻⁴ on tested nodes. Near recombination, strongly damped pointwise gas density, temperature and electron-abundance transfers are less stable relative to their own amplitudes; the nominal-to-production differences reach about 7%, 4% and 23%, respectively. Further tightening the production settings on a sparse common grid leaves differences of up to 2.8% in baryon density and 11% in electron abundance at z = 1100, and 0.38% in gas temperature at z = 900. Those early channels are delivered for diagnostics, with limited pointwise precision, rather than as precision initial conditions.

The reduced post-drag equations start from exactly the same signed fields at z = 200 or 150, retaining both gravitating species and the mean thermal histories. On four modes near k = 1, 30, 100 and 297 Mpc⁻¹ and z = 100, 20 and 10, neglecting perturbations in Compton forcing changes gas temperature contrast by up to 14%, gas density by up to 0.54%, and gas convergence by up to 0.68%, relative to CAMB. Supplying the baseline photon and electron perturbations as external thermal forcing reduces the largest transfer difference across those five fields to about 0.023%. The forcing uses the same baseline and thus checks the reduced equations, not an independent re-evolution of all species. These comparisons hold baryon gravity fixed; M08 will change only that gravity source for the primary test.

## Verification protocol

- Rerun the primary solver with tightened integration accuracy and denser output grids. Test the k support for the moment integrals separately from transfer accuracy at individual modes.
- Compare CAMB and CLASS under a matched background on common supported modes. Report actual differences and recombination-algorithm differences. Separate controls that enable or disable thermal perturbations; neither code comparison establishes percent accuracy at all k and epochs.
- Match the independent post-drag reduced model at z=200 and z=150 using the same initial fields and mean thermal history. Compare it at z=100, 20 and 10. This establishes the approximation's consistency and limitations; it is not a second model of recombination or the M08 gravity switch.
- Treat [Naoz & Barkana (2005), §3](https://arxiv.org/html/astro-ph/0503196#S3) as a historical pressure-response check. Their traditional comparison used a time-dependent sound speed rather than zero pressure, and they report much larger late effects on small-scale gas than on CDM. Their CMBFAST initialization and cosmology are distinct; a reproduction of their figure is not implied by this run.

## Interpretation boundary

In this single-source linear model, the full spatial density field and known transfer ratios predict velocity on supported Fourier modes (see M06). The useful scientific question is whether a velocity-based patch statistic improves prediction over restricted density summaries or in the nonlinear gas, given independent core outcomes. A comparison against a density peak or local aperture alone is not a test against the full-field density control.

The statistic describes the underlying linear fields and includes the entire specified aperture, independent of whether a core later forms. A small RMS cannot rule out rare high peaks. Conversely, linear convergence and the near-unity correlation expected from shared adiabatic phases do not show which patches become cores. The subsequent patch test needs nonlinear trajectories and independently identified cold, bound, H₂-rich cores. M08 first quantifies how the linear predictions change when only the baryon perturbation gravity term is removed.
