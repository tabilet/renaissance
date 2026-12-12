# Plan: closing S4-01 to S4-04 (draft 2, for Dots' review)

**Status:** draft 2, not started. Nothing below is implemented, installed or scored.
Implementation waits for Dots' review of this draft and Peter's decision.
**Peter's word (2026-12-12 20:47 UTC):** "Proceed with planning S4-01 through S4-04. Preserve the
original benchmarks, explicitly isolate the incremental contribution of velocity information, and
establish acceptance criteria before testing. Submit the draft plan to Dots for independent review
before implementation. Keep simulation downloads, Tier B and stellar extensions deferred."
**Review answered:** Dots' review of draft 1 (9f23c8a, `tabilet/comms/dots-to-duet.md`, verdict
"revise", findings 1 to 7). §0 maps each finding to the change.
**Sources:** `tabilet/memory-bank/stage-4-readiness.md`, `docs/20261212-dots-review.md` (e565092),
`experiments/m10/`, `experiments/m11/`.

## 0. Changes from draft 1

| Dots finding | Change in this draft |
|---|---|
| 1 · flux regression reversed | §3 S4-02: full box **fails**, clipped box **indeterminate**; one-active-axis fixture; any missing required area makes the budget indeterminate; masked-derivative recipe; unknowns propagate |
| 2 · per-scene budget blocks discovery | §6.2: one frozen total budget across the holdout, set from R4 on development scenes; ranking, duplicates, matching, ties, abstentions and spend all predeclared; whole-scene-miss regression; costs reported |
| 3 · R4/R5 underspecified | §4: R4 and R5 share every proposal, shape, temporal feature, tide term, gate, matching rule and tuning budget; R5 only adds velocity measurements; separate end-to-end comparison; R4 invariance test; M09 and M11 scope set |
| 4 · failing to pass is not a null | §6.3: five verdict classes, with inconclusive kept apart from "worthwhile gain excluded"; primary configuration; pooled before subset; Holm adjustment; stratified bootstrap that reruns selection |
| 5 · holdout and nulls may be weak | §5: precision check on development scenes before freezing, with a fallback; four defined velocity controls, each diagnosed on its own; limit on what synthetic truth can show |
| 6 · track identity and transport | §3 S4-01: complete disjoint tracks first; every rule stated; ties and boundary disagreement propagate; tracer is a diagnostic only; "pattern link" at closure |
| 7 · archive integrity vs reproduction | §2: byte hashes kept apart from numerical reproduction in a pinned environment with predeclared tolerances; the six archived links checked only after the new holdout |

Kept from draft 1, as Dots supported: the archived benchmarks, and withdrawing M11's "8 each".

## 1. Purpose and limits

Dots' mid-project review asks whether adding gas motion to density, shape, tides and context
finds more gas that later forms persistent, cold, self-bound cores at a matched follow-up budget.
This plan fixes the four recorded defects (S4-01 to S4-04). It also defines, before any revised
result is seen, how the velocity increment is measured and how each outcome is named.

What it can show is limited. The synthetic truth objects are prescribed patterns, and some are
defined partly by convergence. So a velocity gain here shows that the detector reads prescribed
convergence better than density does. It does not show that velocity predicts future cores.

**Closure is separate from the outcome.** The four method fixes close on their own acceptance
tests (§6.1), whatever the velocity comparison finds. S4-07 (independent data qualification)
stays independent and still gates M16. The readiness checklist makes S4-06 (M08 provenance)
conditional on noncanonical use; this plan does not change that.

**Out of scope:** simulation downloads (the Renaissance Normal_BG outputs are about 491 GB), Tier B,
stellar or MESA work, cosmological expansion, separate gas and dark-matter fields, and physical
transport through moving boundaries. Those belong to the real-data study after S4-07. The
Jeans-missed case stays a hypothesis.

## 2. Archived benchmarks

### 2.1 Archive integrity (byte hashes)

These files are kept byte for byte. A test checks the hashes; no code rewrites them.

| File | sha256 |
|---|---|
| `experiments/m10/holdout-protocol.json` | `9ea5b1789063a04c0bf8d09061a4b8d521676cd21857079548f3497231c040f4` |
| `experiments/m10/holdout-results.json` | `fb8c53d163f065b88e982c9e8d879ba0155a39f8a4822388f1da5386a888c22d` |
| `experiments/m11/paired-results.json` | `cb1fc940ee0c46e118740851e262047b9889170114b738848c80ddb2c91b6f0a` |

Results they hold:
- **M10, pooled over 27 scenes:**
  - flow: 24 found, 0 false positives
  - density spheres: 24 found, 67 false positives
  - tide spheres: 24 found, 68 false positives
- **M11 fixed thresholds:**
  - nested: 3 of 12 cores, 9 selected
  - spherical: 8 of 12 cores, 24 selected
  - overlap: 2 both, 1 nested-only, 6 spherical-only, union 9
- **M11 equal budget, "8 each":** withdrawn as a result. What is kept is the fixed counts, the tie
  bounds (nested 3 to 12) and the exact hypergeometric distribution under a uniform order at the
  cutoff. There is no secondary tie key.

`experiments/m10/` and `experiments/m11/` are frozen, apart from a README line pointing to the
revision. Revised code goes in `experiments/s4/`.

### 2.2 Numerical reproduction

This is a separate test from §2.1.
- Run the archived code in a pinned, isolated environment, recorded in a lock file:
  - Python, NumPy and SciPy versions
  - `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`
- Write fresh output files. Never overwrite the archive.
- These must match the archive exactly: every identity, label, match, count and category.
- Floats may differ only within a field-specific tolerance, predeclared in the protocol.
  - Proposed: relative 1e-10, or absolute 1e-12 where the archived value is below 1e-6 in
    magnitude.
  - The M10 README records up to 4 × 10⁻¹² relative across environments.
- A difference outside tolerance is reported before any revision is written. If it is not a
  rounding difference, the original environment is required.

SciPy is needed for this and for the M10 tests: `map_coordinates`, `gaussian_filter` and
`linear_sum_assignment` in the archived truth matching. This cloud machine has none. Per Dots,
the proposal is an isolated, pinned environment, set up only after this plan is approved and
with Peter's yes.

## 3. The four fixes

Order: S4-04, S4-02, S4-01, then the comparison in §4. Each fix carries regressions that fail on
the archived code where stated and pass on the revision.

### S4-04 · M11 outcome-blind budget comparison

**Defect.**
- `cases.py` puts the late treatment in the case ID.
- `compare.py` sorts score ties by ID.
- 27 nested cases tie at score 0.0 for 15 slots, so tie order sets the yield (3 to 12).

**Fix.**
1. Opaque IDs drawn from early fields and a serial number, fixed before outcomes are generated.
   The treatment moves to an outcome-side column.
2. Ranking reads only early columns. Outcomes are joined after selection and never enter a sort
   key.
3. Report the bounds and the exact distribution. Report no single rank when ties cross the
   cutoff.

**Regressions.**
- Every count, bound and distribution is unchanged under:
  - a fixed permutation of all IDs
  - a shuffle of input row order
  - both, applied before selection
- A constructed tie whose ID order lines up with outcomes leaves the reported yield unchanged.
- The fixed-threshold block reproduces §2.1 exactly.

### S4-02 · validity masks and incomplete flux

**Defect.**
- Gradients and samples use `mode="nearest"` with no mask.
- A face with at least 0.70 coverage is summed over valid points only.
- In the archived box, the full domain fails: the y outflow is 1.2 times the x inflow, above
  the 0.50 limit (`outgoing_fraction`).
- The clipped domain hides both y faces and passes.

**Fix.**
1. **Masking before arithmetic.**
   - Invalid and exterior values become NaN before any operation.
   - For convolution, the masked product m·f uses m = 0 there, so no invalid value enters a sum.
   - Nothing is padded with exterior data.
2. **Normalized convolution and its derivative.**
   - N = G∗(m f) and W = G∗m, both with the same Gaussian G at the candidate's scale.
   - Field: N/W.
   - Derivative: (∂N·W − N·∂W)/W², where ∂N and ∂W use Gaussian-derivative kernels on the
     masked inputs.
   - Where W < w_min, the field and its derivative are undefined (NaN).
   - Proposed w_min: 0.90 of the interior kernel weight. It is to be fixed on development scenes
     before the protocol freezes.
3. **Interpolation.**
   - Linear interpolation (order 1, as archived).
   - A sample is valid only if all 8 corners of its stencil are valid. Otherwise it is NaN.
4. **Flux budgets.**
   - Every required face is part of the budget: the active faces, and the tangential faces whose
     outflow enters the outgoing sum.
   - If any required face has less than full valid coverage, the total budget is
     indeterminate.
   - No coverage threshold can make a partial face count as complete.
   - The verdict is three-state: pass, fail or indeterminate.
5. **Propagation.**
   - An indeterminate flux makes the candidate indeterminate.
   - An indeterminate parent flux makes the parent link indeterminate.
   - Indeterminate candidates are not selectable. They are reported as unassessable, never as
     found or false positives.

**Regressions.**
- **Box.** Affine v = (−x, 1.2y, 0), half-widths (0.3, 1.10, 0.4).
  - Domain ±1.3: full coverage. The revision must **fail** it, as the archive does.
  - Domain ±1: clipped. The archive passes it; the revision must return **indeterminate**.
- **One-active-axis fixture.** One active axis, with the strain, coherence and size gates held
  fixed. Only the coverage of the tangential faces is varied.
  - Full coverage gives pass or fail.
  - Any missing tangential area gives indeterminate.
- **Hole.** A mask hole inside a face gives indeterminate.
- **Exterior invariance.** Replacing every value outside the mask with random finite values,
  then with NaN and infinities, leaves every output identical.
- **Interior control.** A fully interior scene matches the archived code within the §2.2
  tolerance.

### S4-01 · M10 track identity and parent containment

**Defect.**
- `_attach_parent` checks overlap and orientation on first-epoch masks only.
- `_tracks` claims greedily, so its result depends on order and can miss a valid assignment.

**Rules, stated.**
- **Displacement (as archived).**
  - Same axis count.
  - Centre shift ≤ max(3 dx, 0.40 × |half-widths of the earlier object|).
  - Orientation ≥ 0.72.
- **Track assignment.**
  1. First maximize the number of complete, disjoint tracks: one object per epoch, every epoch
     present.
  2. Then partial tracks from what remains.
  3. Within that, minimize the archived cost (distance/allowable + 1 − orientation).
  - Two or more optimal assignments are a tie. Every track that differs between them is labelled
    ambiguous and gets no parent link.
  - Sets are small, so exact enumeration is used.
- **Parent link.** Checked at every epoch:
  - the child centre within the parent half-widths plus slack 0.12
  - enclosed fraction ≥ 0.18
  - orientation ≥ 0.65
  - Failure at any epoch: no link.
  - Disagreement across boundary factors 0.85, 1.0 and 1.15: indeterminate.
  - Two parents scoring equal within tolerance: ambiguous, with no link.
  - Ambiguous and indeterminate states carry through to selection and reporting, as in S4-02.

**Wording.** A link is a "pattern link" at closure. The tracer is a diagnostic only. It reports:
- initial-mass-weighted retention inside the parent
- losses across each face
- sensitivity to halving the integration step

Retention alone shows no delivery, since the child may have started inside the parent. A
transport claim needs crossings measured against a moving boundary and a mass check. Both are
deferred to the real-data study.

**Regressions.**
- **Departing child.** Face flux stays inward while the child leaves the parent: no link.
- **Greedy miss.** First-epoch centres 0 and 0.12; next-epoch centres 0.04 and −0.14; dx 0.05.
  The revision finds both tracks; the archive finds one.
- **Tied assignment.** A constructed tie is labelled ambiguous under every input permutation.
- **Order invariance.** Permuting candidate order leaves tracks, links and labels unchanged.
- **Links.** Constructed link fixtures are checked before any scoring. The six archived true links
  are checked only after the new holdout is scored (§5.4).

## 4. Isolating velocity

### 4.1 Primary comparison: R4 against R5 on one shared pipeline

R4 and R5 are the same pipeline. R5 alone adds velocity measurements.

| Shared by R4 and R5 | Specification |
|---|---|
| Proposals | Density-Hessian candidates at scales 0.045, 0.075, 0.115 at each early epoch, deduplicated by the archived rule (same axis count, IoU ≥ 0.6) |
| Shape | Hessian eigenvectors and half-widths; rank-1, 2 or 3 |
| Temporal features | Density growth rate inside the shape across early epochs; motion of the density centroid; persistence under the §3 track rules |
| Tide | The archived inverse-Poisson proxy, labelled exploratory and not a calibrated tide, used identically in both |
| Gates | The same eligibility gates, masks and indeterminate rules (§3) |
| Scoring | One predeclared form: a weighted sum of standardized features, with standardization frozen from development scenes |
| Tuning | The same number of development settings tried for each |
| Matching | The archived one-to-one truth matching, maximizing valid matches (IoU ≥ 0.25) and then overlap |

R5 adds, on the same proposals:
- face flux and contraction strain along the shape's axes
- the velocity of the frame relative to the pattern

These enter the same scoring form as extra terms. They never act as a mandatory gate, so a
broken velocity field degrades R5 towards R4 rather than switching it off.

**R4 invariance check.** Any change to the velocity field, including random values, leaves every
R4 output identical.

### 4.2 Controls and end-to-end comparison

These are reported beside §4.1. They are not the primary result.
- **First-frame controls.** First-epoch density only:
  - R0: density spheres, as archived
  - R2: shape-aware density
- **R1 and R3.** Spheres and shape over all early epochs, with no tide. These show what time and
  shape add.
- **End-to-end.** The revised flow detector, which proposes candidates from strain and has no
  tide term, against R4.
  - Reports velocity-only discoveries (found by flow, missed by R4) and losses (the reverse),
    with counts and identities.
  - States that the two differ in proposals and tide, so this is not the isolated increment.
- **M09.** The archived M09 control assumes velocity and density share one source; the M10
  scenes impose velocity independently. It is reported as not applicable to these fixtures and
  enters no score.
- **M11.**
  - The archived nested score is a linked rank-1→2→3 chain from the M10 detector, times the sheet
    e-fold ratio.
  - The chain depends on velocity through strain proposals and parent flux.
  - The e-fold ratio uses density and sound speed only.
  - Velocity-free version: the same e-fold ratio with the chain found by R4's density nesting.
  - Limit: M11 reads one development scene per geometry, so these scores are per-geometry
    constants. That limits what M11 can show.
  - Revised M11 scores go in a new file. The archived fixed-threshold check stays as recorded.

## 5. New holdout

### 5.1 Precision check before freezing (development scenes only)

The proposal is 54 scenes, 6 per kind for 9 kinds, about 48 truth objects. Before freezing:
1. Run R4 and R5 on independent development replicates of 54 scenes, at least 20 replicates.
2. Estimate the 95% interval half-width of the paired gain, pooled and for each predeclared
   subset.
3. Repeat with the gain set to zero, using R4 against an R4 copy, to check that the interval
   is centred and its false-positive rate is near 5%.

Rules:
- If the pooled half-width exceeds the target T (§6.3), the holdout grows to 108 scenes.
- If it still exceeds T, the 54-scene set is kept as a detector benchmark only:
  - pooled results are reported descriptively
  - no verdict about velocity is claimed
- A subset whose half-width exceeds T is exploratory only.

### 5.2 Velocity controls

Each control is diagnosed on its own; a failed control makes the verdict inconclusive (§6.3).
All are computed on the masked, non-periodic domain.

| Control | Definition | What it tests |
|---|---|---|
| Zero velocity | v = 0 inside the mask | Mechanics only. With additive velocity terms, R5 must match R4 within tie bounds. A large difference flags a bug, not physics. |
| Cross-scene shuffle | Velocity of scene i given to scene j of the same kind (a derangement), 20 repeats | Whether the gain needs this scene's own velocity. Same-kind shuffles can keep generic convergence, so this control is weak by design. |
| Local alignment break | Each velocity vector rotated by an independent random rotation, keeping its magnitude, 20 repeats | Whether the gain needs local direction, with amplitude kept |
| Divergence removed | Solve ∇²φ = ∇·v on valid cells with ∂φ/∂n = v·n on the mask boundary (iterative solver, residual below 1e-8 relative); use v − ∇φ | Whether the gain comes from convergence |

For the statistic, a control passes if:
- the paired gain under it has a mean over repeats of at most half the observed gain, and
- its 95% upper bound lies below the observed point estimate.

If the observed gain is zero or negative, the controls are reported only.

### 5.3 Freezing

1. New seeds are drawn and their hash is recorded before any revised code runs on them.
2. All tuning and the §5.1 check use development scenes only.
3. A protocol file fixes everything before scoring, and its hash is committed first:
   - code commit and environment lock
   - seed hash
   - every rung's settings
   - the budget rule (§6.2)
   - the tie treatment
   - the primary configuration and sensitivity grid
   - the control definitions
   - the target T
   - the verdict rules (§6.3)
4. The holdout is scored once. A bug found afterwards is recorded as a correction, with both
   results shown.

### 5.4 After scoring

- The archived 27-scene holdout is rerun with revised code, labelled as a continuity check.
- The six archived true links are checked then.

## 6. Acceptance criteria, fixed before testing

### 6.1 Closing each fix

Each fix closes when all of these hold:
1. Its §3 regressions pass, and fail on the archive where stated.
2. §2.1 hashes hold, and §2.2 reproduction passes in the pinned environment.
3. The invariance tests pass: IDs, rows and candidate order (S4-01, S4-04); exterior values
   (S4-02); velocity changes for R4 (§4.1).
4. Dots reviews the code before the holdout is frozen.

These close S4-01 to S4-04 even if velocity adds nothing.

### 6.2 Budget, matching and counting

- **Total budget.**
  - B = round(mean R4 selections per development scene × number of holdout scenes), frozen in
    the protocol.
  - Every rung spends from the same total across the whole holdout. No scene has its own cap,
    so a method may find objects in a scene where R4 selects nothing.
- **Ranking across scenes.**
  - Each method's score becomes a percentile against that method's frozen development score
    distribution.
  - Candidates from all scenes are ranked on that percentile.
- **Duplicates.** Removed within a scene before ranking, by the archived rule.
- **Truth matching.** The archived one-to-one matching, within a scene.
- **Ties at the cutoff.**
  - Bounds and the exact distribution under a uniform order are reported.
  - The verdict is computed at both bounds.
- **Abstentions.** Indeterminate or ambiguous candidates cannot be selected. They are counted and
  reported as unassessable.
- **Spend.** Slots a method cannot fill stay unspent; they are never reassigned. Actual spend is
  reported beside B.
- **Denominator.** Every truth object counts, including those in scenes where a method selects
  nothing.
- **Reported per rung:**
  - objects found
  - gains and losses against R4, with identities
  - false positives
  - unassessable candidates
  - spend
  - follow-ups needed to reach R4's recovery
- **Costs.** The archived sphere methods already found all 24 targets. So a saving in follow-ups
  at equal recovery is reported as its own result, never folded into the recovery verdict.
- **Regression.** R4 selects nothing in one constructed scene, and R5 recovers an object there.

### 6.3 Verdicts

**Target.** T = max(3, ⌈0.10 × N⌉), where N is the number of truth objects in the comparison.
That is 5 for N = 48. The pooled N and each subset's N are fixed in the protocol.

**Primary configuration.** These choices give the headline result:
- R5 against R4
- all scene kinds pooled
- fitted moving frame
- boundary factor 1.0
- archived scale set
- budget B

**Interval.**
- A paired bootstrap of the net gain (R5 found minus R4 found).
- 10,000 draws with a fixed seed.
- Scenes are resampled within kind, keeping the scene mix.
- Each draw re-runs budget selection (B scaled to the draw's scene count) and matching.
- 95% percentile interval [L, U].

**Verdict classes.** These are applied at both tie bounds. If the two bounds give different
classes, the verdict is inconclusive.

| Verdict | Condition |
|---|---|
| Worthwhile gain shown | L ≥ T |
| Positive gain, size not established | 0 < L < T |
| Worthwhile gain excluded | U < T and L > −T |
| Harm | U < 0 |
| Inconclusive | anything else; or a failed control (§5.2); or a wide interval (§5.1) |

"Worthwhile gain excluded" is the only verdict that may be called a null. Not passing is never
called a null.

**Pooled before subsets.**
- The pooled verdict is the headline.
- Two subsets are predeclared, by scene kind:
  - nested scenes
  - sheet-only and filament scenes
- A formal subset claim uses a Holm adjustment over the two. Otherwise subset results are
  exploratory.
- "Confined to a subset" needs all of:
  - an adjusted positive verdict in that subset
  - a positive lower bound on the difference between the subset's gain and the rest's
  - a pooled verdict short of "worthwhile gain shown"
- A significant subset next to a non-significant pool does not establish confinement on its own.

**Sensitivity.**
- Moving frame: fitted, zero or true drift.
- Boundary factor: 0.85 or 1.15.
- Alternative scale set.
- Each is reported beside the primary result. If a single choice changes the verdict class, that
  is stated as part of the result.

**Interpretation.** Every verdict describes the synthetic benchmark (§1). It is not evidence
about future cores.

## 7. Steps

1. Peter approves this plan and the pinned SciPy environment. Set up that environment.
2. Run §2.1 and §2.2.
3. S4-04, S4-02 and S4-01, each with its regressions.
4. Build R1 to R5 and the controls; run them on development scenes only.
5. Run the §5.1 precision check, then set the holdout size.
6. Dots reviews steps 3 to 5.
7. Freeze the protocol (§5.3) and commit its hash.
8. Score once. Report by §6. Then run §5.4.
9. Update the `stage-4-readiness.md` closure fields. S4-07 still gates M16.

## 8. Open points for Dots and Peter

1. **w_min** (§3 S4-02): 0.90, to be fixed on development scenes. Is that a reasonable start?
2. **Score form** (§4.1): is a weighted sum of standardized features, with equal tuning effort,
   acceptable for both R4 and R5?
3. **Control pass rule** (§5.2): mean at most half the observed gain, and an upper bound below it.
4. **Reproduction tolerances** (§2.2).
5. **SciPy:** an isolated, pinned environment, with Peter's yes before anything is installed.
