# M03: equal-inflow geometry and frame controls

Run from the repository root with Python 3 and NumPy:

    python -B experiments/m03/geometry.py
    python -B experiments/m03/geometry.py --json experiments/m03/result.json
    python -B -m unittest discover -s experiments/m03

This is an instantaneous, synthetic kinematic test. Density, expansion, and
velocity histories are **not** evolved dynamically. All quantities are
dimensionless; there is no physical aperture calibration, radiation, gas
thermodynamics, or gravity. M03 does not change M01's detector.

## Setup and sign convention

Give the diagnostic a uniform Cartesian mesh containing `N³` physical
cells and one layer of ghost cells on each side, with cell-centered density
and three velocity components. Compute surface-relative signed inward flux
as the negative of the outward mass flux. Each face sample uses centered
interpolation of density and the normal velocity, multiplies by face-cell area,
and contributes to the signed net, gross inward, and gross outward fluxes.
Gross signs are split before face or aperture summation.

Subtract any provided surface translation from the gas velocity before the
flux calculation. A constant translation has zero gradient, so the velocity
Jacobian can be calculated directly from the gas field. Use centered
differences along all three axes, symmetrize the Jacobian to exclude rigid
rotation, and compute its three ordered principal strain rates in each cell.
Negative rates indicate instantaneous contraction along the corresponding
eigenaxes. The `1e−10` contraction tolerance identifies exact zeros in
these synthetic dimensionless fields; it is not a threshold for real data.

For the exact flux control, the cube width is 3 and density is 2. With
`v = A x` and constant density the divergence theorem gives
`F_in = −rho × cube_volume × trace(A)`. The diagnostic is not passed
`A`, trace, axes, or scenario labels. Analytic truth enters only the fixture
generator and validation assertions.

## Archived outcomes

| Prescribed flow | Signed net inward flux | Numerical principal strains | Contracting axes |
|:---|---:|:---|---:|
| Sheet-like strain | 162 | −3, 0, 0 | 1 |
| Filament-like strain | 162 | −1.5, −1.5, 0 | 2 |
| Compact strain | 162 | −1, −1, −1 | 3 |
| Uniform throughflow, fixed cube | 0 | 0, 0, 0 | 0 |
| Uniform throughflow, cube translating with gas | 0 | 0, 0, 0 | 0 |
| Simple shear | 0 | −1, 0, +1 | 1, with balancing expansion |

Aligned and rotated contracting fields give the same net flux and eigenvalue
spectra, and the rotated sheet's unique contracting axis is recovered
up to sign. Compact strain is isotropic, so an axis rotation does not change
it. The axis-aligned **cube's gross fluxes need not be rotation invariant**:
for instance, rotated sheet strain has approximately 169.98 inward and 7.98
outward, leaving the same net 162. The fixed throughflow has 31.5 inward and
31.5 outward; both values vanish when the cube translates with the flow. A
common translation added to a contracting gas field and its boundary leaves
net and gross flux unchanged. These checks do not model a deforming aperture.

A separate `u_x = −x³` stencil fixture gives relative flux errors of 4.69%,
1.17%, and 0.293% at 8, 16, and 32 cells per axis, respectively. The factor
of four decline for each doubling is the expected second-order convergence
of face interpolation on this fixture. It does not establish accuracy near
shocks or refinement boundaries.

## Finite-time tracer check

Integrate the same six initially isotropic tracers for 1.2 dimensionless time
units using RK4 and trilinear sampling of each supplied steady velocity array.
Ordered principal RMS stretches, measured from the centered tracer covariance,
are (0.02732, 1, 1) for the rotated sheet, (0.16530, 0.16530, 1) for the rotated
filament, and (0.30119, 0.30119, 0.30119) for compact strain. Their product in
each case matches the analytic volume ratio exp(−3 × 1.2) ≈ 0.02732, the
determinant of the affine flow map. The tracing routine receives none of those
analytic stretches. Uniform throughflow preserves tracer shape while the
final fixed-aperture count is 5/6 versus 6/6 with the translating aperture.
This is final occupancy, not a general residence-time metric. Persistence of
the steady input flow is imposed, not predicted.

**Interpretation.** Equal net inward flux (or equal divergence) cannot tell
these contraction geometries apart. Principal strains can distinguish the
prescribed patterns at one instant; a negative eigenvalue alone is not
evidence of persistent collapse, as the shear control demonstrates. Physical
sheets, filaments, and bound cores cannot be identified from these tests
alone. No physical residence times, future cold-gas labels, or astrophysical
classification scores are reported. The JSON archives input
settings, exact references, and numerical measurements; archived floats are
tested within tolerance rather than requiring bitwise equality across NumPy
versions.
