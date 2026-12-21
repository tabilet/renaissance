# Prospective validation on new compression histories

[Model](../thermal-feedback.md) · [Inputs](validation/inputs.json) · [Driver](validate_histories.py)

## Scope and independence

Test the **one-update** model of equation (19) at revision [e2d67da](https://github.com/tabilet/renaissance/tree/e2d67dacea9b9180cb0fe3a5f6f8bebf15791d03). No rates, initial fractions, thresholds, model updates or deadlines will be fitted. Independence here means new forcing histories with coupled targets kept back until after the forecasts are committed. Both use the same M12 physics. This cannot establish validity against a different network or astrophysical data.

For each history allow exactly one reference chemistry at each resolution. Compute the thermal response followed by one update, then a second update as a convergence diagnostic. A history-specific coupled reference is required. Neither method predicts an entirely new history without that reference. The reference is excluded from the eight target states.

## New histories

Cross final proper H densities of 150 and 420 cm⁻³ with ramps of 1.4 and 4.7 Myr and all four shapes below. Start from 6 cm⁻³ and 180 K at fixed redshift 20. Interpolate **log density** linearly through the knots. The first number is fractional ramp time and the second is the fraction of the total log-density increase. Add endpoints (0,0) and (1,1). Hold at the final density for six Myr. All rates and other initial conditions follow the [primary design](../numerical-experiment.md).

| Shape | Interior knots | Purpose |
| --- | --- | --- |
| steady | none | New endpoint and time combinations at constant compression rate |
| early | (0.5,0.8) | Faster early compression |
| late | (0.5,0.2) | Faster late compression |
| pause | (0.3,0.7), (0.7,0.7) | Interrupted compression and renewed heating |

The balanced grid has no assigned cosmological frequencies. The 420 endpoint extends above the old maximum 360. Even the adiabatic endpoint 180 × 70^(2/3) K stays below 4,000 K. For each of 16 histories use the same 3 × 3 chemistry grid. This gives 16 reference states and 128 non-reference targets at each of two resolutions. There are no new radiation, shock or reaction-rate interventions.

## Decisions fixed before prediction

Use the primary joint cuts, continuous first entry and uniform interruption during the hold. For each axis, compare high minus low at each fixed level of the other axis. Each history carries weight 1/16 and each of its three contrasts weight 1/3. The 48 contrasts on each axis share cells. Treat them as a finite grid, with no sampling error bars. Report the four shapes separately as diagnostics.

Let M be the mean absolute paired change in entry labels over hold times and L the mean absolute difference between predicted and actual changes. A wrong direction costs twice the mass of a missed interval. Use the existing resolution envelopes and [decision order](../numerical-experiment.md). Require M ≥ 1% and at least two history means ≥ 1% for a resolved effect. For a resolved effect require L ≤ 1% and L ≤ 0.75 M, including uncertainty. Report a small average, localized result or inconclusive result under the original rules. No predictive credit for a subthreshold effect. A second update cannot change this verdict.

Check whether the second update reduces mean absolute error of **unclipped** first-entry time at both resolutions across the 128 non-reference states. Report how often it helps, the largest error and largest change, plus interval loss by axis. Report missing times separately. A decrease in both mean errors with full coverage is evidence of aggregate improvement only. No mathematical convergence claim follows from two updates.

Split all integrations at changes in compression and relevant 300 K rate-law switches. Keep the same two Radau settings, signed heat and rate checks, domain checks, reference replay, 10⁻⁵ Myr event agreement and 5 × 10⁻⁹ Myr root half-width. A failed numerical check or domain exit stops the affected comparison for review. Never drop an inconvenient history, adjust the model or substitute another update.

## Reproduction and order

Use the [primary environment](README.md) from the repository root. Choose an unused output directory. The published folder is named validation under reproducibility.

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
v=papers/01-h2-chemistry/reproducibility/validate_histories.py
python3 -B "$v" prepare validation
# Commit protocol, code and inputs.
python3 -B "$v" predict validation
# Commit all forecast files and their index before targets.
python3 -B "$v" target validation
python3 -B "$v" score validation
```

Preparation checks the original limits and a prior steady history only. The driver verifies input and file digests on phase transitions. Block names encode shape, density, ramp and resolution. Times are in Myr from ramp start. The prediction block contains the reference as anchor and both update counts. The target block contains the eight paired states. The entries table joins the two resolutions, with 1 the finer setting. In the score file x denotes electrons and f denotes H₂. The suffix on a contrast key gives the fixed multiplier of the other variable. Consult the ordered histories in inputs.json when reading the summary arrays.
