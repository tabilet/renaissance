# Plan: closing S4-01 to S4-04 (draft 1, for Dots' review)

**Status:** draft, not started. Nothing below is implemented. Implementation waits for Dots'
review and Peter's decision.
**Peter's word (2026-12-12 20:47 UTC):** "Proceed with planning S4-01 through S4-04. Preserve the
original benchmarks, explicitly isolate the incremental contribution of velocity information, and
establish acceptance criteria before testing. Submit the draft plan to Dots for independent review
before implementation. Keep simulation downloads, Tier B and stellar extensions deferred."
**Sources:** `tabilet/memory-bank/stage-4-readiness.md` (S4-01 to S4-04), Dots' mid-project review
`docs/20261212-dots-review.md` (e565092), `experiments/m10/` (detector, evaluator, sealed
holdout), `experiments/m11/` (cases, comparison, paired results).

## 1. What this plan is for

Dots' review sets the STG-04 question: does adding gas motion to density, shape, tides and
context find more gas that later forms persistent, cold, self-bound cores, at a matched follow-up
budget? The M10 and M11 results cannot answer it yet, for four recorded reasons (S4-01 to S4-04).
This plan fixes those four and defines, before any new result is seen, how the velocity
increment will be measured and what counts as a gain, a confined gain or a null.

It does not touch real simulation data. S4-06 (M08 provenance) and S4-07 (independent data
qualification) stay open and still gate M16.

## 2. What is preserved, byte for byte

These archived results stay as they are and remain reproducible from their own code. Revised
code is written beside them, never over them.

| Record | sha256 | Result kept |
|---|---|---|
| `experiments/m10/holdout-protocol.json` | `9ea5b178…40f4` | 27 sealed held-out scenes, protocol as frozen |
| `experiments/m10/holdout-results.json` | `fb8c53d1…c22d` | pooled: flow 24 tp / 0 fp; density spheres 24 tp / 67 fp; tide spheres 24 tp / 68 fp |
| `experiments/m11/paired-results.json` | `cb1fc940…6f0a`¹ | fixed thresholds: nested 3 of 12 cores (9 selected), spherical 8 of 12 (24 selected); 2 both, 1 nested-only, 6 spherical-only; union 9 cores |

¹ Full hashes are in §8. The M11 equal-budget block ("8 each") is kept in the archive as
recorded but is withdrawn as a result (S4-04): its nested yield is 3 to 12 over tie orders.

**How it is kept.**
- `experiments/m10/` and `experiments/m11/` are frozen. No file there is edited, apart from a
  README note pointing to the revision.
- Revised code goes in a new directory, `experiments/s4/`, with its own tests.
- A regression test, run first, reproduces both archived result files exactly from the archived
  code at the current commit, and checks their hashes. If the archive does not reproduce today,
  that is reported before any revision is written.
- The archived M10 holdout is never scored with revised code as a headline. Revised code is
  scored once on a newly frozen holdout (§5). The archived holdout may be rerun with revised code
  only as a labelled continuity check, after the new holdout is scored.

## 3. The four fixes

Order: S4-04 (independent and smallest), then S4-02, S4-01, then S4-03, which uses the other
three. Each fix comes with a regression that fails on the archived code and passes on the
revision.

### S4-04 · M11 outcome-blind budget comparison

**Problem.** `cases.py` builds IDs as `{geometry}-{mass}k-{treatment}/{variant}`, so the late
treatment is in the ID. `compare.py` `_ranked_picks` sorts by `(-score, id)`. With budget 24 and
27 nested cases tied at score 0.0 for 15 slots, the tie order decides the nested yield (bounds 3
to 12, already computed). Renaming IDs moved it from 3 to 12; Jeans stayed at 8.

**Fix.**
1. Case IDs carry no late information: an opaque ID from the early fields only (geometry, mass,
   variant and a serial number fixed before outcomes are generated), with the treatment kept in a
   separate outcome-side column.
2. The equal-budget result is reported as bounds over every permissible tie order, which the code
   already computes, plus the exact distribution of yield over uniformly random tie orders
   (hypergeometric, no sampling). No single rank is reported when ties cross the cutoff.
3. Optional secondary key, only if declared before the rerun: an early-only quantity common to
   both methods. Proposed: none. Bounds are the primary result.

**Regressions.**
- Renaming every ID by a fixed permutation leaves every count, bound and distribution unchanged.
- Shuffling input row order leaves the report unchanged.
- A constructed tie where the ID order and the outcome are aligned must not change the
  reported yield.
- The fixed-threshold block reproduces the archived numbers exactly (nested 3, spherical 8,
  one nested-only, union 9, three extra follow-ups).

### S4-02 · validity masks and incomplete flux

**Problem.** `proper_gradient` and `_sample` use `mode="nearest"` with no mask, so invalid or
exterior samples enter gradients and strain. `_surface` keeps a face whose valid coverage is at
least 0.70 and sums only the valid points without accounting for the missing area. In the
holdout, 16 of 432 face measurements were partly sampled. A clipped box can reverse the flux
verdict.

**Fix.**
1. Gradients use normalized convolution: smooth the masked field and the mask with the same
   kernel and divide, with a minimum mask weight below which the gradient is undefined (NaN), not
   extrapolated.
2. Each face reports its sampled coverage. A face below full coverage is marked partial. A flux
   budget with any partial face is three-state: pass, fail or indeterminate. Indeterminate is not
   rescaled to look complete. The 0.70 threshold becomes the point below which a face is
   unusable, not the point above which it is trusted.
3. Indeterminate candidates are reported as unassessable, separately from true and false
   positives (§6).

**Regressions.**
- Clipped-box reversal: affine v = (−x, 1.2y, 0), box half-widths (0.3, 1.10, 0.4). With domain
  ±1.3 the box is fully sampled and passes; with domain ±1 it is clipped and must come back
  indeterminate, not fail.
- Out-of-mask invariance: replacing every velocity and density value outside the validity mask
  with random values leaves every output identical.
- A fully sampled scene gives the same result as the archived code within floating tolerance.

### S4-01 · M10 parent containment and track identity

**Problem.** `_attach_parent` tests overlap and orientation on the first-epoch masks only, so a
child that leaves its parent later is still linked. `_tracks` claims tracks greedily from each
first-epoch object, so the result depends on order and can miss a valid assignment. A detected
nesting edge is a relation between patterns, not proof that the same gas moved.

**Fix.**
1. Containment (overlap ≥ 0.18) and orientation (≥ 0.65) are checked at every epoch. A child
   that fails at any later epoch is rejected, or marked indeterminate where the failure is within
   the boundary-factor range (0.85 to 1.15).
2. Track assignment is order-invariant: the assignment that maximises total matches across all
   epochs under the displacement rule. Where two assignments are equally good, both tracks are
   labelled ambiguous rather than one being picked. Sets are small, so exact enumeration is
   enough; no new dependency.
3. Outputs and reports call a nesting edge a "pattern link". A statement that gas was transported
   needs a tracer check (advect the child's mask with the given velocity and measure the mass
   fraction that stays inside the parent). That check is included for the synthetic scenes,
   where velocity is known exactly.

**Regressions.**
- Departing child: a child whose face flux stays inward while it moves out of the parent must not
  get a parent link.
- Greedy miss: first-epoch centres 0 and 0.12, next-epoch 0.04 and −0.14, grid spacing 0.05.
  Both tracks are valid under the displacement rule; the revision finds both, the archived code
  finds one.
- Input order: permuting candidate order leaves tracks and links unchanged.
- The six archived true links, which met containment at every epoch, are still found.

### S4-03 · fair comparison that isolates velocity

**Problem.** In the archived holdout the flow detector reads density and velocity at three
epochs (t = 0, 0.35, 0.70) and uses anisotropic shape. The comparators read first-epoch density
only, in spheres. So flow's advantage (0 false positives against 67 and 68) mixes four things:
more epochs, shape, the tide proxy and velocity. It does not isolate velocity.

**Fix: an ablation ladder on identical inputs.** Every rung reads the same early epochs, the same
validity mask and the same candidate budget, and is tuned only on development scenes.

| Rung | Density | Shape | Epochs | Tide proxy | Velocity |
|---|---|---|---|---|---|
| R0 | yes | spheres | first only | no | no (archived density comparator) |
| R1 | yes | spheres | all early | no | no |
| R2 | yes | shape-aware | first only | no | no |
| R3 | yes | shape-aware | all early | no | no |
| R4 | yes | shape-aware | all early | yes | no |
| R5 | yes | shape-aware | all early | yes | yes (revised flow detector) |

- **Shape-aware density comparator (R2 to R4):** the same candidate machinery as the flow
  detector with velocity removed. It uses the density Hessian's eigenstructure in place of the
  strain tensor, the same scales (0.045, 0.075, 0.115), the same rank-1/2/3 components, the same
  nesting rule, and persistence across early density frames in place of flux. Only the
  velocity-dependent gates (contraction, inward flux, frame fit) are absent.
- **The velocity increment is R5 against R4.** R4 against R0 shows what shape, time and the tide
  proxy add without velocity. R5 against R3 is also reported.
- **Velocity nulls on R5:** velocity replaced by zero; velocity shuffled between scenes of the
  same kind; and velocity with its divergent part removed. A real increment should shrink under
  each.
- **M09 full-density control** is carried forward as a further comparator on the new holdout.
- **Sensitivity:** moving frame (fitted pattern velocity, zero, and true drift); boundary factor
  (0.85, 1.0, 1.15); scale set. Results are reported for each choice, not pooled.
- **Wording:** the tide proxy stays labelled a density-only inverse-Poisson proxy, not a
  calibrated tide. A pattern link stays a pattern link unless the tracer check passes.

**M11.** The same principle applies: the archived nested score mixes the M10 chain with the sheet
e-fold screen. After S4-04, the M11 rerun reports nested against spherical as before, and adds
one rung, nested with its velocity-dependent terms removed, so the velocity share of any M11
difference is visible. Fixed-threshold numbers stay as archived.

## 4. What stays out of scope

- No simulation downloads (Renaissance Normal_BG outputs ~491 GB), no Tier B, no stellar or MESA
  work.
- No gas and dark-matter separation, moving-boundary flux with expansion, or separate sheet,
  in-sheet and along-filament transport. Dots' review asks for these in the real-data study; the
  synthetic scenes have no dark matter. They belong to the plan after S4-07.
- The Jeans-missed case stays a hypothesis. Nothing here tests it on real data.

## 5. New holdout, frozen before testing

1. New seeds are drawn and their hash recorded before any revised code is run on them. Proposed
   size: 54 scenes (twice the archived 27), same scene kinds in the same proportion, so the
   uncertainty across scenes is smaller.
2. All tuning (comparator quantiles, the shape comparator's thresholds) uses development scenes
   only, as M10 did.
3. A protocol file fixes, before scoring: code commit, seeds hash, every rung's settings, the
   candidate budget rule, the tie treatment, the sensitivity grid, the acceptance criteria below,
   and the minimum worthwhile improvement. Its hash is committed before the first scoring run.
4. The holdout is scored once. Any bug fixed afterwards is recorded as a correction with both
   results shown, as M10's "post-holdout evaluator correction" was.

## 6. Acceptance criteria, fixed now

**A. Each fix is closed when:**
1. Every regression in §3 passes, and fails on the archived code where stated.
2. The archived M10 and M11 result files reproduce exactly from archived code (§2).
3. Relabel and reorder invariance holds for S4-01 and S4-04.
4. Out-of-mask invariance holds for S4-02.
5. Dots reviews the code changes before the new holdout is scored.

**B. Budget and counting rules for the comparison:**
- Matched budget: every rung gets the same number of follow-ups per scene, set by the R4
  comparator at its development-tuned threshold. If a rung returns fewer, it is not padded.
- Counted per rung: truth objects found, gained and lost against R4, false positives,
  unassessable (indeterminate) candidates, and tie-order bounds where ties cross the cutoff.
- Uncertainty: a scene-level bootstrap (scenes resampled with replacement, 10,000 draws, fixed
  seed) of the paired net gain, R5 minus R4.

**C. Outcome, decided by these rules and no others:**
- **Velocity increment shown:** net paired gain of R5 over R4 of at least 3 truth objects or
  10% of held-out truth objects, whichever is larger; the 95% bootstrap interval excludes zero;
  the gain survives every tie order; and it shrinks under each of the three velocity nulls.
- **Confined increment:** the same tests pass only in one predeclared subset (proposed: nested
  scenes, and sheet or filament scenes, each tested on its own), and not pooled.
- **Null:** neither of the above. The report then states the largest gain consistent with the
  data (upper end of the bootstrap interval) so the null is a bound, not a shrug.
- A change in false positives alone, with no gain in found objects, is reported but does not
  count as a velocity increment.
- Results across moving-frame and boundary choices are reported side by side. If the outcome
  class changes with any one choice, that is stated as the result.

These thresholds are proposals for Dots and Peter. Once the protocol is frozen they do not move.

## 7. Steps and checks

1. Reproduce the archived M10 and M11 files from archived code (needs SciPy; see §9).
2. S4-04: opaque IDs, bounds and tie distribution, regressions.
3. S4-02: masked gradients, three-state flux, regressions.
4. S4-01: per-epoch containment, order-invariant tracks, tracer check, regressions.
5. S4-03: shape-aware comparator, ablation ladder, velocity nulls, sensitivity grid, run on
   development scenes only.
6. Dots reviews steps 2 to 5.
7. Freeze the new holdout protocol (§5) and commit its hash.
8. Score once. Report by §6.
9. Update `stage-4-readiness.md` closure fields (fixing commit, regression per item, revised
   holdout results). S4-07 still has to be met before M16.

## 8. Full hashes

- `experiments/m10/holdout-protocol.json`:
  `9ea5b1789063a04c0bf8d09061a4b8d521676cd21857079548f3497231c040f4`
- `experiments/m10/holdout-results.json`:
  `fb8c53d163f065b88e982c9e8d879ba0155a39f8a4822388f1da5386a888c22d`
- `experiments/m11/paired-results.json`:
  `cb1fc940ee0c46e118740851e262047b9889170114b738848c80ddb2c91b6f0a`

## 9. Open points for Dots and Peter

1. **Thresholds in §6C:** is "at least 3 objects or 10%, interval excluding zero" the right
   minimum worthwhile improvement, and are the two subsets the right ones to predeclare?
2. **Holdout size:** 54 scenes, or another number?
3. **Budget anchor:** R4 (shape-aware density with tide proxy) sets the budget. Should it be R3
   instead, so the tide proxy is not favoured?
4. **Where tests run:** M10 needs SciPy, which this cloud machine lacks. Either run on yixin, or
   Peter approves installing SciPy here.
5. **Tracer check:** is an advected-mask mass fraction enough to call a link transport in the
   synthetic scenes, and what fraction counts?
