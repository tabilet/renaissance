# M04: shared-aperture baseline diagnostics (synthetic)

Run from the repository root with Python 3 and NumPy:

    python -B experiments/m04/baselines.py
    python -B experiments/m04/baselines.py --json experiments/m04/result.json
    python -B -m unittest discover -s experiments/m04

The fixture is an outcome-free exercise in measuring comparable features.
It does not use M01 holdout labels or its fitted detector. It reads the
unchanged M03 array diagnostic for the flow feature family only.

## Fixed geometry and features

All scenarios use the same 32³ periodic grid, side 2π, dimensionless
normalizations, and identical two predeclared cubical apertures. Both are
six cells wide, one straddles a periodic boundary, and their locations
never depend on a peak, catalogue, flow or future label. Each aperture
yields the following four separately named blocks.

- **Density:** central eight-cell bracket of overdensity and gradient,
  aperture mean and RMS contrast, separately for gas and total matter.
- **Tide:** aperture-averaged potential Hessian, trace, and eigenvalues
  (both full and traceless). For dimensionless Poisson equation (total matter only)
  `∇²φ = δ − mean(δ)`, transform the **full periodic field** before cutting
  apertures: `Hᵢⱼ(k) = (kᵢ kⱼ / |k|²) δ(k)` for nonzero modes. The density
  zero mode is removed; real nontrivial even-grid Nyquist-plane power is
  rejected to avoid ambiguous mixed derivatives. An aperture eigenvalue
  here describes the averaged tensor, not the average cell eigenvalue.
- **Catalogue:** nearest-halo mass and distance under the minimum-image
  convention, plus separate `catalogue_present` and `nearest_halo_exists` flags.
  The empty synthetic catalogue is known empty; an unavailable catalogue
  yields unknown halo presence. An entry can be anywhere in the box; nearest is not the same as membership or
  an enclosed halo; no finder is performed by this fixture.
- **Flow:** signed net and gross inward/outward mass flux and array-based
  principal strains from M03. The density input for mass flux is `1+δ_gas`.
  These apertures are fixed, not moving halo-boundary surfaces.

## Contrasts and numerical controls

At the central aperture:

| Prescribed case | Center density geometry | Catalogued halo | Net inward flux | Contracting axes |
|:---|:---|:---:|---:|---:|
| Sheet at density ridge | Stationary plane ridge, not isolated 3D peak | No | 3.702 | 1 |
| Sheet on density gradient | Nonzero gradient, no center peak | No | 2.900 | 1 |
| Same density gradient, velocity off | Exactly same density and tide as row above | No | 0 | 0 |
| Flat gas, same matter tide as ridge, sheet velocity | Strictly uniform gas; matter still has a ridge | No | 2.900 | 1 |
| Three-axis density peak, velocity off | Isolated center maximum of the underlying field | Yes, at center | 0 | 0 |

The sheet rows have identical prescribed velocities and recovered local
strain spectra; their differently weighted boundary densities yield different
mass flux. The switched-off middle control has precisely equal density,
tide and catalogue features and different flow. The flat-gas case retains
the ridge’s nonzero total matter tide (aperture trace 0.357), while gas
density contrast and gradient are strictly zero. Its flux uses gas density,
not total matter. The static halo label is
assigned by the fixture, not obtained from dynamics.

Independent analytic Hessians for both a diagonal wave with off-diagonal
components and a sum of Cartesian modes agree to below 2e−15 in this run;
Poisson's trace check and a 0.10-unit cross-boundary halo-distance check also
pass. JSON regeneration is compared within floating-point tolerance.

Density, tide, flow and catalogue are independently prescribed for these
plumbing checks, not a self-consistent cosmological time slice satisfying
a growth model. There are no target/outcome columns, train/test splits,
precision/recall scores, or statements of predictive skill. The example
shows why a fixed aperture can be measured even where a catalogue or peak
finder would not propose it. It does not demonstrate that the patch later
forms cold gas, a halo or a star.
