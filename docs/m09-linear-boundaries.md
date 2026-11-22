# M09: Patch boundaries, one-axis turnaround, and the limits of linear theory

**Research question.** Can a velocity-based sheet criterion identify candidate regions whose density contrast looks modest through a spherical aperture? This milestone tests the measurement and its controls. Estimating the abundance of distinct primordial pancakes and their bound core outcomes requires the independent simulation gate in Stage 3.

## 1. Measure both aperture shapes

For any window, record the volume-normalized contrast Δ = ⟨ρ/ρ̄ − 1⟩ within that window. A sheet occupying only a fraction of a sphere can be strongly nonlinear across its thickness while the spherical mean remains modest. Use fixed spheres and oblate ellipsoids with equal volumes for the first comparison. If the sphere radius is R and the ellipsoid normal-to-in-plane axis ratio is q, its semiaxes are (R q⁻¹/³, R q⁻¹/³, R q²/³). Equal volume gives the same background mass, not necessarily the same actual mass. Shape-dependent overlap and the trials incurred by choosing orientation from the data matter; keep a fixed-orientation control in random fields and validate adaptive choices on independent volumes.

An order-unity contrast is a warning about perturbation theory in that aperture, not a collapse label or a density veto for a flow candidate. The aperture mean can hide small-scale nonlinear structure, and peculiar-flow measures cannot establish binding.

In an exact, pre-crossing pressureless planar fixture at z = 2, the same sheet yields these volume-averaged contrasts in equal-background-mass apertures:

| Aperture mass (solar masses) | Sphere | Aligned oblate | Misaligned oblate |
|---:|---:|---:|---:|
| 10⁵ | 1.81 | 1.96 | 1.62 |
| 10⁶ | 1.45 | 1.85 | 1.14 |
| 10⁷ | 0.92 | 1.54 | 0.59 |

At 10⁷ solar masses the aligned oblate aperture registers inward flux through both opposed caps. The sphere registers outward cap flux, and all apertures have outward **total** boundary flux. This single fixture demonstrates a geometric miss at a given scale, not a greater count of distinct objects. Uniform throughflow fails the two-sided test in the fixed pattern frame and has zero flux in its translating frame. Affine compact and one-axis controls have equal net inflow; the eigenspectrum separates them.

![Density contrast and two-sided flux for the same pressureless sheet across matched apertures](../experiments/m09/aperture-comparison.png)

## 2. Keep three kinematic and physical outcomes separate

Write the proper velocity strain as G = H I + sym(∇ₓv)/a, with physical peculiar velocity v and comoving derivative ∇ₓ. One negative principal rate measures compression along one axis; two negative rates are filament-like; three are compact. Negative tr(G) means overall volume contraction. These are instantaneous, local kinematic measurements. Pattern-frame inward mass flux on **both** faces normal to a putative sheet provides a separate check; uniform drift or simple shear can confound a one-eigenvalue classification. Subtract bulk translation, retain the Hubble term for the physical boundary-flow check, and track the material in later simulations to test retention. Common positive and negative fluxes are not equivalent to bound accretion.

The [Zel’dovich planar example](https://www.giss.nasa.gov/staff/mway/cluster/zeldovich.pdf) in [M06](m06-linear-physics.md) has a chosen shell-crossing epoch z = 1. At z = 2 the principal proper rates are (−1,+1,+1) in Hubble units, so the normal direction contracts while the volume still expands (trace +1). After crossing, the collisionless caustic and hydrodynamic gas need different descriptions. A gas sheet can shock, disperse, or remain pressure-supported before any cold and bound core forms.

### Linear statistics are a diagnostic, not a pancake count

Using the M07 full-gravity signed gas transfers on k = 1–800 Mpc⁻¹, integrate the one-point covariance of density and all six components of the symmetric peculiar compression C = −sym(∇ₓv)/(aH). In Fourier space Cᵢⱼ = k̂ᵢ k̂ⱼ Θ. A proper contracting axis requires an eigenvalue of C greater than **1**, while volume contraction requires tr(C)>3. Compare spherical and fixed-orientation oblate q = 0.25 apertures across the three declared mass scales. The Monte Carlo samples the local Gaussian distribution of a smoothed point; there are no connected objects, oriented search, two-face coherence, or lifetimes in these probabilities.

For 10⁶ solar masses at z = 20, the spherical density RMS is 0.447. At z = 10 it reaches 0.879; the Gaussian extrapolation then puts roughly 13% of points below δ=−1, an impossible physical density. In that deliberately extrapolated z = 10 distribution the same sphere gives about 12.8% of points above δ=1, 7.0% with exactly one contracting axis, and 0.04% with shrinking volume. About 1.6% of all points have one contracting axis while δ<1. The fixed oblate aperture has about 5.6% one-axis points in this particular control, not more than the sphere. The illustrative overlap and reversal make the key distinction: a shape can recover a missed sheet in a known configuration, without a general theorem that it returns more candidates. Near-unity results are warning flags about extrapolation and carry no physical abundance claim. At earlier redshifts, finite zero counts in the sample constrain only these Gaussian tail probabilities.

### Give the density benchmark all the information available in linear theory

Under the M07 single-source adiabatic assumption, full 3D total matter density and the transfer functions determine gas convergence for supported Fourier modes, via T_Θb/T_δm. Apply the ratio before extracting patches, weighting them, or masking the field; the nonlocal Fourier operation and spatial selection do not generally commute. A point density or spherical average discards direction and other modes, so it is a weaker benchmark. Linear velocity does not supply independent information relative to the full density field in this model. A real comparison should measure gains first over practical density summaries and then against the full-volume control, host tides, and other declared baselines.

In two 48³ periodic-box realizations at z = 10, 20 and 100, the full operator recovers the gas convergence, physical peculiar velocity and proper strain to floating-point precision on represented modes (6.28–250.30 Mpc⁻¹ within the M07 support). A best local scalar fit to matter density has a 1.6–3.5% RMS error in total convergence and 66–67% in one line-of-sight component. In the mask-first control, the error inside the retained volume is about 5.4%; evaluating the full-volume predictor first avoids it. These comparisons illustrate loss of spatial information, not evidence of independent velocity physics in the linear model.

## 3. Use pressure to motivate scales, not to define a sphere or an outcome

An instantaneous Jeans diagnostic compares gas pressure and self-gravity on a wavelength at the mean density, using a declared sound speed convention. The transfer function remembers earlier thermal conditions and baryon–CDM catch-up, so the current Jeans wavelength is not a substitute for the history-dependent response. [Gnedin & Hui](https://arxiv.org/abs/astro-ph/9706219) derive a linear filtering scale from this history. An operational post-match pressure test keeps the actual earlier transfers, switches one term at a time and labels its scale by the selected matching epoch.

With c_s² = 5 k_B T_b/(3 μ m_p) for neutral atomic H/He and the total mean matter density in the Jeans balance, the instantaneous comoving wavelength is 21.9, 18.6, 9.59 and 7.01 kpc at z = 200, 100, 20 and 10. Report λ_J = 2π/k_J, not 1/k_J. At z = 20, this is 457 proper pc. In the matched evolution, switching off only the gas pressure acceleration after z = 200 (keeping both gravity sources and all initial fields) reveals an accumulated pressure effect: at k = 296.6 Mpc⁻¹ and z = 20 the gas density transfer is 23.8% lower with pressure retained. The pressure-free case still has a gas-to-CDM density transfer ratio of 0.886, because pre-match baryon lag remains in its initial conditions. The fitted post-match response depends on the matching epoch and is not the full historical filtering scale.

Always distinguish the upstream sampling window, the measured dense layer thickness normal to the sheet, and the in-plane fragment spacing of a cooled layer. Only the upstream linear response is measured here. Stage 3 needs lifetime, pressure and cooling, independent H₂-rich self-bound core labels, mass/tracer overlap and model comparisons on independent simulation regions. Count each coherent object once across axes and scales, retain nulls, and report results for compact, filamentary and sheet-like candidates. The Stage 1 real-data gate stays in force: these tests validate controls, not cosmological event rates.
