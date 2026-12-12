# S4 readiness plan: pre-run amendment 1 (approved)

**Status:** approved. Accepted by Dots (080eafa, 2026-12-12) for the 54-scene development
calibration and precision runs; approved by Peter on 2026-12-12 at 23:36 UTC ("Approve
amendment 1"). It changes the
accepted plan (`docs/drafts/s4-readiness-plan.md`, draft 4, sha256 in
`experiments/s4/plan-freeze.json`) before any calibration, precision run or holdout. No
calibration, precision or holdout result exists that it could favour; the development tuning
results are in-sample.

**Origin:** Dots' code review of c880930 (0358e25), finding 2, which prefers this option
for continuous scores.

## 1. Cross-scene ranking on raw scores

**Plan text (§4.1, §6.2).** Each method's candidates are ranked across scenes on a
frozen percentile transform from development scenes.

**Problem.** The transform is the development empirical CDF, a step function. Two
unseen scores in the same development bin, or both above the development maximum, map
to the same percentile. With one slot and one matchable proposal among them, the
percentile ranking leaves recovery bounds of [0, 1] where the raw scores order the two
candidates. This would add ties in every new scene, bootstrap draw and calibration
replicate that the scores themselves do not have.

**Amendment.**
- Each method ranks its candidates across scenes by its raw score (s₄ for R4, s₅ for
  R5, the noisy score s₄ + ε for the calibration copies A and B).
- The empirical development quantile stays as frozen for the operating point q
  (maximizing development F1) and therefore for B.
- Ties are exact equalities of raw scores and keep the §6.2 treatment (bounds over
  every legal choice with fresh matching).
- With the velocity block disabled, R5's raw score equals R4's, so the §4.1 exact
  identity is unchanged.

## 2. Disclosed changes and labels, recorded here

- **Sphere controls R0 and R1** (accepted by Dots in 0358e25 as a disclosed change) rank across scenes by aperture mean density contrast
  instead of the archived within-scene percentile, which saturates at 1.0. M10's
  radii, local maxima, within-scene threshold and cap are kept. The archived ranking's
  cutoff tie on development scenes is reported beside the revised one
  (`experiments/s4/dev/dev-report.json`, `archived_rank_ranking`). Archived results stay
  as recorded.
- **Divergence-removed diagnostic (§5.2)** is labelled an approximate cell-centred
  projection, as Dots' finding 5 suggests: the face fluxes are projected exactly
  (residual below 1e-8), and the divergence of the cell field actually scored,
  reconstructed from that field, is reported separately (`cell_divergence_ratio`)
  with any nonconverged solve listed. It does not gate calibration.

## 3. Not amendments

These bring the code into line with the accepted plan and need no change to it:
the deduplication rank is the largest-magnitude eigenvalue with its own per-scale
moments (finding 1); R2 is built from the first epoch alone, eligibility included
(finding 4); an all-epoch parent link needs both tracks at every epoch (finding 6);
calibration attempts are bound to their configuration (finding 3).

## 4. Follow-ups from Dots' acceptance (080eafa), not blocking the development run

- Run calibration, precision and `summarize` with `--draws 2000` given explicitly, in a fresh
  output directory, so that `summarize` cannot pair attempts with different draws.
- Before relying on an output directory holding several attempts, `summarize` should also check
  each row's attempt id and require the same draws in both attempts.
- The next diagnostic report keeps the seed, epoch and both norms at the largest returned-cell
  divergence ratio (3.79 on development scenes), to tell a small denominator from a large residual.
