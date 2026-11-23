# Reproducing M12

See the [primordial cooling note](../../docs/m12-primordial-cooling.md). Run from the repository root with Python 3, NumPy and SciPy. Matplotlib is needed only for the figure.

```sh
export OPENBLAS_NUM_THREADS=1
python -m experiments.m12.cooling_clock --out /tmp/m12-cooling-clock.json
python -m experiments.m12.plot_clock /tmp/m12-cooling-clock.png
python -m experiments.m12.run --out /tmp/cooling-results.json --csv /tmp/cooling-cases.csv \
  --histories /tmp/cooling-histories.json.gz
python -m unittest discover -s experiments/m12
```

- The fixed-chemistry clock holds the H₂ abundance and density constant, excludes background-dominated temperatures, and integrates the adopted M02 emissivity by quadrature. It is an independent numerical cross-check of that cooling law.
- The evolving cases hold all unrelated inputs fixed within each designated pair, and test density history, residence, residual ionization, heat impulses and radiation. Physical rate coefficients are in cgs; densities are proper hydrogen nuclei per cm³. Fixed radiation rates are inputs, not estimates for a particular halo or spectrum.
- Use the signed energy ledger to distinguish losses and gains. A radiative cooling time does not subtract compression heating. State times separately for entering and remaining in the thermal screen. Domain exits are indeterminate, not classified as physical heating or cooling failures.
- These calculations model thermodynamics and trace chemistry of prescribed gas parcels. A cold molecular state supplies inputs for the later gas-binding test; it is not a self-gravitating core label.

Archived summary and histories: `cooling-results.json`, `cooling-cases.csv` and `cooling-histories.json.gz`. The summary records the history file hash; keep the same basename when comparing exact output bytes.

**Known clock limitation (review of 2026-11-22; archived source unchanged).** `cooling_clock.clock` omits `final_local_cooling_myr` when `x_H2 = 0`, so the zero-H₂ record has fewer keys than the others. The archived reports never call the clock with zero H₂, so no recorded value is affected. The source is left as recorded in `cooling-results.json` and the history archive. Fix it (return `final_local_cooling_myr=None`) when M12 is next regenerated on its original toolchain; tracked as FND-01 in the [open review findings](../../tabilet/memory-bank/milestone.md#open-review-findings).
