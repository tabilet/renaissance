# M06: Coupled linear baryon and CDM baseline

**Question.** How do neutral gas density and peculiar velocity evolve relative to cold dark matter (CDM), and over what scales and epochs does dropping baryon perturbation gravity change the answer? The primary calculation includes both species. This milestone specifies the equations, inputs and verification fixtures; the cosmological calculation is M07.

## 1. Coordinates and gravity

Use proper time t, scale factor a = 1/(1+z), comoving position x in Mpc and comoving wavevector k in Mpc⁻¹. The velocity v is the physical peculiar velocity, in km/s. Use Fourier synthesis with exp(+ik·x), H = ȧ/a, and velocity divergence θᵢ = ∇ₓ·vᵢ. Define positive normalized convergence Θᵢ = −θᵢ/(aH). Work in the Newtonian/subhorizon regime for these fluid equations; a relativistic initialization must specify the transfer gauge explicitly. Use overdensities δᵢ = (ρᵢ−ρ̄ᵢ)/ρ̄ᵢ.

```text
δ̇ᵢ = −θᵢ/a
∇ₓ²Φ = 4πG a²(ρ̄_c δ_c + ρ̄_b δ_b)

S = 4πG(ρ̄_c δ_c + ρ̄_b δ_b)
δ̈_c + 2H δ̇_c = S
δ̈_b + 2H δ̇_b = S − (k/a)² [k_B T̄_b/(μ m_p)] (δ_b + δ_T)
```

Here the neutral H/He gas has fixed mean molecular weight μ, and δ_T is its fractional gas temperature perturbation. The pressure formula follows from δp_b/p̄_b = δ_b + δ_T. Use consistent length units for k, H and the thermal speed. For an implementation in N = ln a, Θᵢ = δᵢ′ and the second derivative equations divide by H², with friction coefficient 2 + d ln H/dN. The gravity term is (3/2)(Ω_c(a)δ_c + Ω_b(a)δ_b). In an irrotational flow, for k ≠ 0,

```text
vᵢ(k) = +i aH k Θᵢ(k)/k²
Gᵢ(x) = H I + sym(∇ₓvᵢ)/a
```

G is the proper strain tensor of the total physical velocity. Negative eigenvalues mark contraction along individual axes. A negative trace marks instantaneous local volume contraction. Those are distinct tests; both are kinematic. Bulk velocities and the k=0 density/velocity conventions must be specified separately. Near horizon scales or recombination, use the solver's gauge-specific continuity equations rather than assuming Θ = δ′ exactly.

For the future controlled test, retain the physical background (including baryon density in H), initial conditions and thermal closure. Set only the **perturbed** baryon source ρ̄_b δ_b to zero after the chosen matching epoch. Compare transfer differences and integrated observables using the same k support and window. Equal in-phase δ_b and δ_c give a baryon share of about 16% of the CDM-plus-baryon source for the [Planck baseline](https://arxiv.org/abs/1807.06209). Pressure suppression can lower that share, while cancellations can make per-mode relative ratios ill-conditioned. The instantaneous share and the accumulated growth error answer different questions. A replacement source ρ̄_m δ_c would be a different approximation.

## 2. Primordial gas thermal closure

Use a recombination-aware history for the residual electron fraction x_e and CMB temperature T̄_γ ∝ a⁻¹. An ideal monatomic gas with residual Compton exchange has

```text
T̄̇_b = −2H T̄_b + Γ̄_C (T̄_γ − T̄_b)
Γ̄_C = (8 σ_T a_R T̄_γ⁴ / 3m_e c) × x̄_e/(1 + f_He + x̄_e)
```

Here x_e and f_He are number ratios to hydrogen nuclei, and a_R is the radiation constant. When Compton exchange fades, the mean temperature approaches a⁻². For the subhorizon, fixed-composition gas pressure model, linearizing the temperature equation gives, with R_T = T̄_γ/T̄_b:

```text
δ̇_T = (2/3)δ̇_b + Γ̄_C [R_T(δ_Tγ − δ_T) + (R_T−1)δ_Γ]
```

δ_Tγ and δ_Γ are fractional perturbations of the photon temperature and the Compton coefficient, respectively. In the local coefficient model, δ_Γ = 4δ_Tγ + [(1+f_He)/(1+f_He+x̄_e)]δ_xe, where δ_xe is the fractional perturbation of x_e. This isolates the thermal closure and its neutral-composition approximation. Import photon/electron perturbations consistently where they matter; label holding them fixed as a reduced closure and compare it separately. Mechanical drag and metric/radiation perturbations are needed near recombination and are handled by the Boltzmann initialization/baseline. Cooling in nonlinear H₂-rich cores and the later photoionized regime belong to separate models. See [Naoz & Barkana (2005)](https://arxiv.org/html/astro-ph/0503196) for the thermal perturbation treatment and a reference comparison. The [Fang, Bi, Xiang & Börner (1993) filter](https://articles.adsabs.harvard.edu/pdf/1993ApJ...413..477F) supplies a historical constant comoving pressure-scale limit; the neutral-gas thermal history here can have a time-dependent response.

## 3. M07 data contract

- Generate signed, phase-coherent transfers of δ_b, δ_c, Θ_b, Θ_c and δ_T from the **same** adiabatic primordial amplitude, with T̄_b and x̄_e; retain photon and electron perturbations needed by the selected closure. Record normalization, source velocity convention, gauge, cosmology, solver/version, switches, and k and redshift grids.
- Use one consistently documented gauge for species comparisons and a gauge that provides both nontrivial velocity transfers for export. The synchronous CDM-rest convention sets its CDM velocity to zero by gauge choice. For the Newtonian reduction, declare and test a post-drag matching epoch and its sensitivity. Do not substitute a fit to density power for a signed velocity transfer. Compare the pressure response to a published case under matched assumptions before interpreting the modern run.
- Sample near recombination to roughly z=10 in the solver, and report subhorizon/linear validity with the reduced calculation. For a total mass M use R = [3M/(4πρ̄_m,0)]^(1/3); the initial M = 10⁵–10⁷ M_sun reporting range is an aperture convention, not a selected clump scale. Use a common window and check k-range convergence of both density and velocity integrals, including higher moments when used. Report effects that exceed numerical and model comparisons rather than setting a physical cutoff from this reporting range.
- The relative baryon–CDM velocity is a derived linear transfer. A coherent streaming background modifies small-scale evolution beyond the single-mode, isotropic baseline; model that as a labeled sensitivity, rather than confounding the gravity toggle.

## 4. Acceptance fixtures

1. **EdS dust.** For the common pressureless mode the two species follow a and a⁻³/². For a compensated constant perturbation with weighted total density contrast zero and no peculiar velocities, both species' overdensities remain constant. Apply the same source implementation to both tests to catch sign or density-weight errors.
2. **Pre-crossing EdS plane wave.** The exact map x = q − A sin(kq)/k with A = 2/(1+z) gives λ_normal/H = (1−2A)/(1−A) at the center. At z=20, 3, 2 it gives 17/19, 0, −1. Both transverse eigenvalues are +H in the 3D embedding, so trace/H is normal/H + 2 and volume turnaround is at z=5/3. The nominal shell crossing at z=1 is a fixture choice, with no prediction about galaxy formation at z=3. See [Enzo's plane-wave test](https://enzo.readthedocs.io/en/latest/testproblems/index.html#amrzeldovichpancake) for an eventual hydrodynamic comparison. No Enzo run is required here.
3. **Projection null.** At fixed k_parallel = 1, two independent unit-variance amplitudes X,Y at |k|=1,2 contribute D = X + Y to the sightline density and E = X + Y/4 to normalized line convergence in the pressureless growing mode. Regression on D has slope 5/8, correlation 5/√34 and residual variance 9/32. Full 3D modes predict E exactly in this model. [Bi & Davidsen (1997), §2.2](https://arxiv.org/html/astro-ph/9611062#S2.SS2) gives the historical correlated sightline construction. In a common gauge and for one linear adiabatic source, predict each supported Θ_b mode from δ_m via the transfer ratio before real-space masking or sampling. The ratio varies across unresolved transverse modes, so a local or sightline density control can leave a residual even in linear theory. Near-zero transfers or absent modes require explicit handling.

These are exact or synthetic operator checks. Later observed contraction fractions or nonlinear core outcomes require their own tests, including independent H₂-cooled core labels from Stage 1.
