# Reproduce the dense-residence study

[Interpretation](../residence-results.md) · [Inputs](residence/scenarios.json) · [Solver](residence.py) · [Checks](check_residence.py)

The [initial scenario file](https://github.com/tabilet/renaissance/commit/5a905798c21a349df8fc2d87a1fb16d048de6fb5) preceded the calculations. We added the fast extension after seeing the censoring and the last refinement after seeing the discrepancies. These are exploratory calculations. The published primary and prospective scores remain unchanged.

Use the [Paper I environment](README.md) from the repository root. Choose two unused output directories. The complete solver uses up to four Python workers. The clock reweighting reads the existing validation entries from the repository. The optional fourth command-line argument of the score step can specify an alternate copy of that input directory.

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
p=papers/01-h2-chemistry/reproducibility
python3 -B "$p/residence.py" run base
python3 -B "$p/residence.py" score base
python3 -B "$p/residence.py" extend fast
python3 -B "$p/residence.py" rescore fast
python3 -B "$p/residence.py" refine fast
python3 -B "$p/check_residence.py" base fast
```

From the archived [residence folder](residence/) run `sha256sum -c SHA256SUMS` to verify the inputs and data products. The run and extend phases use exclusive writes. Use a fresh folder for any repeat.

## Numerical scope

- The density coordinate is log(n/n₀). Use DOP853 at relative tolerances 2 × 10⁻⁹ and 2 × 10⁻¹⁰ with maximum steps 0.08 and 0.04 in this coordinate. The earlier fixed-redshift validation used time and Radau. Integrate the background separately and interpolate redshift in log density. Confirm the elapsed time by integrating the inverse expansion rate. The density forcing and external interruption are identical within each pair.
- Reuse M12 rate expressions with the changing CMB temperature in the molecular subtraction and Compton term. Check both against M12 at three temperatures and three redshifts. Use the temperature derivative at fixed collider density. Split the coupled path at the 300 K branch. For each update, tabulate the preceding path on either side of its own branch crossings with at least 160 or 320 subintervals per unit log density.
- First compute the coupled central reference and the temperature-only approximation. Apply (19) once for the forecast and again for the diagnostic. Evolve the comparison state with live rates. There is no fit to the other states. Event partitions use temperature and molecular cut roots and the exact density threshold. Compare spell counts and times at the two resolutions. Independently integrate the weighted heat budget with six-point Gauss quadrature on each accepted segment. The summary maximum temperature is sampled, not an exact extremum.
- The base set has 18 blocks, each with nine initial states, at two resolutions. The extension repeats six fast blocks to the higher density. A third calculation of the wide fast cases uses relative tolerance 2 × 10⁻¹¹, maximum log step 0.008, 1,280 subintervals per unit log density for coefficients and 30,001 samples for the dense temperature minimum. The checker compares all spell endpoints and independently evaluates the survival difference and cadence probabilities. Numerical agreement cannot resolve missing physical processes or guarantee detection of an arbitrarily short tangency.

## Data dictionary

Each JSON filename gives the starting profile, starting redshift, compression multiplier and resolution (1 is finer). Cell keys are zero-based electron/seed indices. Profile arrays in the input file list initial density, temperature, electron grid and H₂ grid. The state order at 6 and 100 H nuclei per cm³ is temperature, electron fraction and molecular fraction. Both fractions are per H nucleus. Times are Myr since the assigned start. Density is in proper H nuclei per cm³. A missing entry time is right-censored.

- [Base states](residence/base/states.csv) and [extension states](residence/fast/states.csv) give the fine result and event drift. The reference at index 1/1 is included for replay, excluded from the pair endpoints.
- [Base windows](residence/base/windows.csv) and [extension windows](residence/fast/windows.csv) give one row per pair and exit rate. U is dimensionless. The physical window is clipped at the density horizon. Censored counts how many of the two coupled trajectories have yet to enter. Tail is the probability of no exit by the horizon. Hit integrates only exits through the horizon. Upper adds the tail when a coupled outcome is unresolved. Capped assigns a decision at the horizon to every survivor, which is a different question. L1 and L2 are the absolute signed-contrast losses integrated over exits through the horizon.
- [Base by speed](residence/base/by_speed.csv) and [extension by speed](residence/fast/by_speed.csv) give the main breakdown. Summary files also average speeds equally for convenience. Speeds, epochs and chemical levels carry no population weights. For the original 16 histories, the archived category uses their actual ramp shapes, thresholds and first entries from [entries.csv](validation/entries.csv).
- [Cadence](residence/base/cadence.csv) uses only closed nonempty windows. [Refined minima](residence/fast/minima.csv) are sampled between 100 and 10,000 H nuclei per cm³. See also [extension cadence](residence/fast/cadence.csv).
