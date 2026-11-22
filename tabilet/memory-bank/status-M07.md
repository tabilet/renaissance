# Status M07 - Compute the coupled neutral-gas baseline

| Item | State | Evidence |
|---|---|---|
| Export common-phase density, velocity and thermal transfers | [x] | [Archive and inputs](../../experiments/m07/README.md), CAMB 2.0.5; 214 modes and 162 epochs; full baryon/CDM gravity. |
| Verify normalization, gauge, signs and post-drag continuity | [x] | [Transfer checks](../../experiments/m07/checks.json), [σ₈ verification](../../experiments/m07/camb_normalization.json). |
| Check grid, integration and finite support | [x] | Sub-percent individual aperture RMS comparisons; weaker precision for strongly damped pointwise gas channels near recombination and relative convergence on high-k support changes. See the [scientific report](../../docs/m07-coupled-baseline.md). |
| Compare with an independent solver and a reduced model | [x] | [Matched CLASS ratios](../../experiments/m07/reference-camb.json) and [post-drag comparison](../../experiments/m07/reduced-results.json). Independent thermal-on validation limited to common low k; high-k comparison is thermal-off in both codes. |
| Compute predeclared 10⁵–10⁷ solar mass aperture statistics | [x] | [Full and restricted support, both species](../../experiments/m07/aperture_stats.json), [figure](../../experiments/m07/aperture-evolution.png). |

The M07 baseline is complete for the M08 post-drag comparison. The near-recombination pointwise thermal data remain diagnostic. M08 gravity toggle and Stage 3 first-core data remain outside this milestone.
