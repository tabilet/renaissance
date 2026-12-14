# Plan: closing S4-01 to S4-04 (draft 4, for Dots' review)

**Status:** draft 4, accepted by Dots (a2167d0, 2026-12-12), with the editorial points below
applied. Not started: nothing is implemented, installed or scored. Implementation still waits for
Peter's decision on the plan and on the isolated SciPy environment.
Implementation waits for Dots' review of this draft and Peter's decision.
**Peter's word (2026-12-12 20:47 UTC):** "Proceed with planning S4-01 through S4-04. Preserve the
original benchmarks, explicitly isolate the incremental contribution of velocity information, and
establish acceptance criteria before testing. Submit the draft plan to Dots for independent review
before implementation. Keep simulation downloads, Tier B and stellar extensions deferred."
**Reviews answered:** Dots' review of draft 1 (9f23c8a, verdict "revise", findings F1 to F7) and
of draft 2 (cb88cf6, verdict "revise", points D1 to D7) and of draft 3 (78e7d1a, verdict
"revise", points E1 to E5), all in `tabilet/comms/dots-to-duet.md`.
§0 maps each to the change.
**Sources:** `tabilet/memory-bank/stage-4-readiness.md`, `docs/20261212-dots-review.md` (e565092),
`experiments/m10/`, `experiments/m11/`.

## 0. Changes

### Draft 4, answering Dots' review of draft 3 (78e7d1a)

| Dots point | Change in this draft |
|---|---|
| E1 · identity vs independent tie bounds | §4.1 and §5.1: identity checks couple tie choices within each draw and compare each method's own bounds for equality. Independent extrema stay for the scientific comparison only (§6.2). A one-slot, two-tied-proposals regression is added. |
| E2 · subset wording and ties | §6.3: the stated test is now called "larger gain in S". "Confined to S" additionally needs a bound that excludes meaningful gain in the complement. For formal tests, g_S and Δ are each minimized over permissible joint tie selections in every draw. The subset precision fallback overrides any formal pass. |
| E3 · executable order | §4.1: the common steps are reordered: proposals, a preliminary single-epoch density rank for deduplication, velocity-free tracking of every deduplicated proposal, all-epoch eligibility, then features and s₄. The flag limit uses the maximum flagged share over legal R5 cutoff choices, and zero spend is unassessable. |
| E4 · calibrate what is used | §5.1: calibration is repeated at 108 scenes, with its own budget and target, if 108 is chosen. Each replicate checks that the perturbations change selections and sometimes recovery. Subset tests get their own calibration, or stay exploratory. If no nondegenerate check passes, results are benchmark-only. |
| E5 · resolved, one pin | §3 S4-01: the cost tolerance is applied against the optimum only after every discrete objective, including total partial length, agrees. |

### Draft 3, answering Dots' review of draft 2 (cb88cf6)

| Dots point | Change in this draft |
|---|---|
| D1 · an identical R4 copy cannot calibrate | §5.1: R4 against itself stays a software identity check only. Calibration uses a nondegenerate null of two exchangeable noisy score vectors, rerunning the full budget and matching. The calibrated events, replicate counts and Monte Carlo error are named. The half-width summary that drives 54 → 108 is named. T is recomputed at 108. Benchmark-only status takes precedence. |
| D2 · verdicts overlap | §6.3: sign and practical size are reported separately, with one exclusive order of verdicts. Subsets are compared by gain per truth object from the same pooled selections. The one-sided tests that feed Holm are defined. |
| D3 · missing velocity can bias the density comparison | §4.1: common eligibility comes from density and a fixed coverage mask. Missing velocity features get a neutral, flagged contribution and never remove an R4 candidate. Deduplication is frozen by a common density rank before velocity scoring. Detector and evaluator duplicate rules are told apart. An exact identity test disables the velocity block, and physical zero velocity is treated separately. §5.2: the velocity controls become diagnostics with defined uncertainty, not gates. |
| D4 · 0 × NaN is NaN | §3 S4-02: finite supported values go into a zero-filled array before filtering, with zero exterior weights. The affine box is run explicitly with one active axis. |
| D5 · budget operating point and ties | §6.2: R4's development operating point and headroom are frozen before B exists. Tie bounds come from worst and best matching within each resample, with fresh one-to-one matching. The hypergeometric shortcut stays with M11 only. Repeated scene copies are kept distinct. |
| D6 · M11 wording | §4.2: only the chain indicator is constant by geometry. The velocity-free arm reuses each case's own sheet inputs. |
| D7 · resolved items, to pin | §3 S4-01: the parent-score tolerance and partial-track tie objective are pinned. §2.2: tolerances apply to continuous fields only, are locked before reproduction, and discrete outcomes must match exactly. |

### Draft 2, answering Dots' review of draft 1 (9f23c8a)

| Dots finding | Change in draft 2 |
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
- Discrete outcomes must match the archive exactly: every identity, label, match, count, category
  and boolean.
- Continuous fields only may differ, within tolerances locked in a committed file before the
  reproduction runs:
  - relative 1e-10, or absolute 1e-12 where the archived value is below 1e-6 in magnitude
  - the M10 README records up to 4 × 10⁻¹² relative across environments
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
   - The support mask m is 1 where a value is valid and finite, and 0 elsewhere (invalid,
     exterior, NaN or infinite).
   - The convolution input is a zero-filled array into which only supported values are copied:
     f̃ = f where m = 1, and exactly 0 elsewhere. It is selected, not multiplied (0 × NaN is NaN).
   - The weight input is m itself, so exterior weights are zero.
   - Filters see only f̃ and m. Nothing is padded with exterior data. Filter boundaries use zero
     fill (`mode="constant", cval=0`).
   - Invalid outputs are written as NaN after filtering.
2. **Normalized convolution and its derivative.**
   - N = G∗f̃ and W = G∗m, both with the same Gaussian G at the candidate's scale.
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
- **One-active-axis box.** The same affine box, run with one active axis (count = 1) and the
  strain, coherence and size gates held fixed, so the flux budget alone decides. Only the
  coverage of the tangential faces is varied.
  - Full coverage: fail (y outflow 1.2 times the x inflow, above 0.50).
  - Any missing tangential area: indeterminate.
- **Hole.** A mask hole inside a face gives indeterminate.
- **Exterior invariance.** Replacing every value outside the mask with random finite values,
  then with NaN, then with ±infinity, leaves every output identical. This is the test that
  0 × NaN cannot leak in.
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
  2. Then, from what remains, maximize the number of partial tracks that start at the first
     epoch, and then their total length in epochs.
  3. Within that, minimize the total archived cost (distance/allowable + 1 − orientation), summed
     over every link in every track.
  - Ties are decided in that order. Only assignments that match the optimum on every discrete
    objective (complete-track count, partial-track count and total partial length) are compared
    on cost. Among those, an assignment whose total cost is within 1e-9 (absolute) of the
    optimal cost is tied with it. Every track that differs between tied assignments is labelled
    ambiguous and gets no parent link.
  - Sets are small, so exact enumeration is used.
- **Parent link.** Checked at every epoch:
  - the child centre within the parent half-widths plus slack 0.12
  - enclosed fraction ≥ 0.18
  - orientation ≥ 0.65
  - Failure at any epoch: no link.
  - Disagreement across boundary factors 0.85, 1.0 and 1.15: indeterminate.
  - Parent score: the archived enclosed fraction × share, as the minimum over epochs. Two
    parents whose scores differ by at most 1e-9 (absolute) are tied: ambiguous, with no link.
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

R4 and R5 are the same pipeline up to and including a frozen candidate list. R5 alone adds a
velocity block to the score.

**Shared stages, in executable order.** Each stage runs once per scene, reads no velocity, and
its output is used by both methods. The candidate list it produces is independent of velocity,
which the R4 invariance check (below) tests.

1. **Proposals.** Density-Hessian candidates at scales 0.045, 0.075 and 0.115, at each early
   epoch separately, using the §3 S4-02 masked derivatives.
2. **Preliminary deduplication, per epoch.**
   - Order by a single-epoch density rank: the largest-magnitude Hessian eigenvalue at the
     candidate's own scale, standardized per scale on development scenes. Ties go by scale,
     then centre.
   - Merge by the detector's rule: same axis count, orientation ≥ 0.72 and mask IoU ≥ 0.23.
   - This is distinct from the evaluator's duplicate rule (same axis count, IoU ≥ 0.60), which
     is applied identically to both methods' selections at scoring, as archived.
3. **Tracking.** Every deduplicated proposal from every early epoch enters the §3 S4-01 track
   assignment. Those rules use centres, half-widths and orientations only, so tracking reads no
   velocity. A candidate is a track, identified by its first-epoch member; ambiguous tracks are
   kept and labelled for reporting, and are never selectable (§6.2).
4. **All-epoch eligibility.** A track is eligible when:
   - its shape lies inside the validity mask at every early epoch, under the §3 S4-02 support
     rules, and
   - its density features are defined (W ≥ w_min) at every epoch.
   - Nothing about velocity enters eligibility. The physical flow detector keeps its three-state
     flux verdict (§3 S4-02), but that verdict is used only in the end-to-end comparison (§4.2).
5. **Features and the base score.** On eligible tracks only, compute:
   - Shape: Hessian eigenvectors and half-widths; rank 1, 2 or 3.
   - Temporal: density growth rate inside the shape across early epochs, motion of the density
     centroid, and persistence along the track.
   - Tide: the archived inverse-Poisson proxy, labelled exploratory and not a calibrated tide.
   - The R4 base score s₄ (below).
6. **Freeze.** The eligible tracks, their features and s₄ are written to a frozen candidate list
   before any velocity feature is computed.

For M11's velocity-free arm, "R4's nesting" means the §3 S4-01 parent rules (containment and
orientation at every epoch) applied to these tracks, with no flux term.

**Scores.**
- R4 base score: s₄ = Σ wⱼ zⱼ over the density, shape, temporal and tide features. Each zⱼ is
  standardized with a mean and SD frozen from development scenes.
- R5 score: s₅ = s₄ + Σ vₖ uₖ, adding a velocity block that is computed on the same frozen
  candidate list:
  - face flux and contraction strain along the shape's axes
  - velocity of the frame relative to the pattern
- **Missing velocity features.** Where a velocity feature cannot be measured (incomplete
  coverage, undefined weight):
  - its uₖ is set to 0, which is the neutral contribution after standardization;
  - the candidate is flagged.
  - A candidate is never removed from R5, or from R4, because velocity is missing.
  - The flagged share is the maximum, over every legal choice of R5's tied candidates at the
    cutoff, of flagged selections divided by selections. If it exceeds 10%, the pooled
    comparison is declared unassessable (§6.3, "failed checks"). So a tie choice cannot decide
    assessability. The share is reported in every case.
  - A method that spends nothing (zero selections) makes the comparison unassessable.
- **Ranking transform.** One cross-scene transform, frozen from development scenes, maps each
  method's score to a percentile.
  - With the velocity block disabled, R5 uses R4's transform. So R5 then reproduces R4 exactly.
  - With the block enabled, R5 uses its own development transform.
- **Tuning.** R4's weights wⱼ are tuned on development scenes first and then frozen. R5 tunes
  only the velocity weights vₖ, with the same number of development settings tried. So R5
  cannot reach a better density weighting than R4.
- **Matching.** The archived one-to-one truth matching (maximize valid matches at IoU ≥ 0.25,
  then overlap), within a scene.

**Checks.**
- **R4 invariance.** Any change to the velocity field, including random values, NaN and
  infinities, leaves every R4 output identical.
- **Exact identity.** R5 with the velocity block disabled (vₖ = 0, R4's transform) is checked
  against R4 with tie choices coupled, not with the independent extrema of §6.2:
  - the two must give identical scores, identical tie groups at the cutoff, and identical
    selections and matches for the same tie choice;
  - each method's own recovery bounds over tie choices must be equal.
  - The same coupled check applies to the §5.1 software identity check.
- **Physical zero velocity** (v = 0 in the field) is not an identity test. After standardization
  it gives uₖ = −mean/SD, and frame residuals may stay nonzero. It is reported as a diagnostic
  in §5.2 only.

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
  - The e-fold ratio does not use velocity. Its inputs are per case: a mass-dependent surface
    density, the sheet dimensions, the residence time and the seed fraction.
  - Only the chain indicator is constant by geometry, because M11 reads one development scene
    per geometry.
  - Velocity-free arm: each case keeps its own sheet inputs. The chain indicator, and whether a
    sheet is present, are taken from the density-only detection (R4's nesting) on the same
    development scene. The e-fold ratio is then recomputed for each case.
  - Revised M11 scores go in a new file. The archived fixed-threshold check stays as recorded.

## 5. New holdout

### 5.1 Calibration and precision before freezing (development scenes only)

The proposal is 54 scenes, 6 per kind for 9 kinds, about 48 truth objects.

**Software identity check.** R4 against an identical copy of R4, with tie choices coupled
within each draw (§4.1, exact identity):
- for each allowed tie choice, both copies give the same selections and matches, so the paired
  difference is exactly zero;
- the two copies' own recovery bounds are equal.

This checks that the pipeline is deterministic. It is not a calibration, and it is not compared
with the independent tie extrema of §6.2. Those extrema can differ from zero even for identical
methods. For example, with one slot, two tied proposals and one matchable truth object, each copy
has bounds [0, 1], and the independent extrema of the difference are [−1, 1].

**Regression.** That one-slot case is a test: coupled identity gives exactly zero, and the §6.2
independent extrema give [−1, 1].

**Calibration with a nondegenerate null.**
1. On shared development proposals, form two exchangeable score vectors:
   - s_A = s₄ + ε_A and s_B = s₄ + ε_B
   - ε_A and ε_B are independent Gaussian noise with the same SD σ.
   - σ is fixed on one development set so that about 10% of R4's selections at budget B change
     between A and B.
2. Each null replicate draws a new set of 54 development scenes and new noise. It reruns the full
   procedure: budget B, cross-scene ranking, tie bounds, matching and the within-kind bootstrap
   (2,000 draws per replicate).
3. 1,000 null replicates. For a rate near 5%, the Monte Carlo standard error is about 0.7
   percentage points.
   - Each replicate records whether the noise changed any selection, and whether matched
     recovery differs between A and B. A recovery change means A's matched yield differs from
     B's; a shift that A and B share relative to the original R4 does not count.
   - Every calibration attempt is recorded, including failed ones and each change of σ or of
     the interval method.
   - The null counts as nondegenerate only if every replicate changes at least one selection and
     at least 20% of replicates change matched recovery. If not, σ is raised on development
     scenes and calibration rerun.
4. Calibrated events, with the acceptable rates:
   - the two-sided 95% interval excludes zero: rate at most 7%
   - a verdict of "positive gain" or "worthwhile gain" (§6.3, L > 0): rate at most 4%, against
     a nominal 2.5%
   - "harm" (U < 0): rate at most 4%
5. If the procedure fails calibration, the interval method is revised on development scenes
   (for example, a wider percentile or a studentized interval) and calibration is rerun. This
   happens before freezing, never after.
6. **Subset tests** are calibrated in the same replicates: the rate of a formal "larger gain in
   S" claim (§6.3) for either subset, after Holm, must be at most 4%. If it is higher, subset
   results are exploratory only.
7. **Size actually used.** If the precision rule below selects 108 scenes, steps 1 to 6 are
   repeated at 108, with that size's budget B and target T, before freezing.
8. If no nondegenerate calibration passes at the size used, results are benchmark-only (§6.3,
   row 0).

**Precision and holdout size.**
1. Run R4 and R5 on at least 200 independent development sets of 54 scenes.
2. The deciding summary is the median, over sets, of the pooled 95% interval half-width,
   (U − L)/2.
3. If that median exceeds T(54) = 5, repeat at 108 scenes (12 per kind) with
   T(108) = max(3, ⌈0.10 × N₁₀₈⌉), about 10 for N₁₀₈ ≈ 96.
4. If the median at 108 still exceeds T(108), the holdout is a detector benchmark only:
   - this status takes precedence over every §6.3 verdict
   - pooled results are reported descriptively, and no verdict about velocity is claimed
5. A subset whose median half-width exceeds its own T is exploratory only.

### 5.2 Velocity diagnostics

These are diagnostics, not gates. None of them changes a §6.3 verdict. Each is reported with
its own paired gain and interval, and with what it can and cannot show. All are computed on the
masked, non-periodic domain, on the frozen candidate list of §4.1.

| Diagnostic | Definition | What it can show | What it cannot show |
|---|---|---|---|
| Physical zero velocity | v = 0 inside the mask | How R5 behaves when every velocity feature reads zero motion | It is not an identity test (§4.1) |
| Cross-scene shuffle | Velocity of scene i given to scene j of the same kind (a derangement), 20 repeats | Whether the gain needs this scene's own velocity | Same-kind velocity can still carry generic convergence, so a retained gain does not disprove a velocity increment |
| Local alignment break | Each velocity vector rotated by an independent random rotation, keeping its magnitude, 20 repeats | Whether the gain needs local direction, with amplitude kept | |
| Divergence removed | Solve ∇²φ = ∇·v on valid cells with ∂φ/∂n = v·n on the mask boundary (iterative, residual below 1e-8 relative); use v − ∇φ | Whether the gain comes from convergence | A divergence-free field can keep informative shear |

**Uncertainty.**
- Deterministic diagnostics (zero, divergence removed) use the §6.3 bootstrap unchanged.
- Repeated ones (shuffle, rotation) average the paired gain over the 20 repeats inside each
  bootstrap draw.

**Reading them.**
- Each diagnostic's gain is reported as a fraction of the observed gain.
- "At most half the observed gain" is a descriptive marker, not a pass rule.
- Where a diagnostic keeps most of the gain, the report says so in narrow terms. For example:
  "the gain is not attributable to local direction alone".
- When the pooled gain is zero or negative, diagnostics are reported for any subset that shows
  a gain, and are labelled exploratory.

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
   - the calibration settings and the diagnostic definitions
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
   (S4-02); velocity changes for R4, and the exact R4/R5 identity (§4.1).
4. Dots reviews the code before the holdout is frozen.

These close S4-01 to S4-04 even if velocity adds nothing.

### 6.2 Budget, matching and counting

- **R4's operating point**, fixed before B exists:
  - On development scenes, R4 selects candidates whose percentile exceeds a threshold q.
  - q is chosen to maximize development F1 (ties favour the higher threshold, as for the
    archived baselines), and then frozen.
  - Development headroom is reported: eligible candidates per scene against selections per
    scene. If the eligible pool is less than twice the selections, so that reranking could not
    change much, the plan says so before freezing.
- **Total budget.**
  - B = round(mean R4 selections per development scene at q × number of holdout scenes), frozen
    in the protocol.
  - Every rung spends from the same total across the whole holdout. No scene has its own cap,
    so a method may find objects in a scene where R4 selects nothing.
- **Ranking across scenes.** Each method's candidates from all scenes are ranked together on its
  frozen percentile transform (§4.1).
- **Duplicates.** Removed within a scene before ranking (§4.1, step 3). The evaluator's rule is
  applied to selections as archived.
- **Truth matching.** The archived one-to-one matching, within a scene, run fresh for every
  selection being scored.
- **Ties at the cutoff (M10 and the new holdout).**
  - Within each bootstrap draw, the candidates tied at the cutoff can be chosen in more than one
    way, and two tied detections can compete for one truth object.
  - So each method's best and worst recovery over all allowed choices is found with fresh
    one-to-one matching for each choice. This is done exactly, as a constrained matching problem;
    it is not a hypergeometric count.
  - The net-gain bounds in that draw are (worst R5 − best R4) and (best R5 − worst R4). These
    independent extrema are for the scientific comparison only. Identity checks couple the tie
    choices instead (§4.1, §5.1).
  - The hypergeometric shortcut is used only in M11, where each case is its own outcome and two
    selections cannot compete.
- **Repeated scenes in a bootstrap draw.** Each copy of a scene gets its own draw index. Its
  candidates and truth objects are treated as separate from other copies, for budget, matching
  and counting.
- **Abstentions.** Candidates that are ineligible, ambiguous (S4-01) or indeterminate cannot be
  selected. They are counted and reported as unassessable. R5's flagged candidates (missing
  velocity, §4.1) stay selectable and are counted separately.
- **Spend.** Slots a method cannot fill stay unspent; they are never reassigned. Actual spend is
  reported beside B.
- **Denominator.** Every truth object counts, including those in scenes where a method selects
  nothing.
- **Reported per rung:**
  - objects found
  - gains and losses against R4, with identities
  - false positives
  - unassessable and flagged candidates
  - spend
  - follow-ups needed to reach R4's recovery
- **Costs.** The archived sphere methods already found all 24 targets. So a saving in follow-ups
  at equal recovery is reported as its own result, never folded into the recovery verdict.
- **Regression.** R4 selects nothing in one constructed scene, and R5 recovers an object there.

### 6.3 Verdicts

**Target.** T = max(3, ⌈0.10 × N⌉), where N is the number of truth objects in the comparison.
That is 5 for N = 48, and about 10 at 108 scenes. The pooled N and each subset's N are fixed in
the protocol.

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
- The interval method is the one that passed §5.1 calibration. The default is a 95% percentile
  interval [L, U].
- With ties, L is taken from the lower tie bound in each draw and U from the upper. So the
  interval covers every allowed tie choice.

**Sign and size, reported separately.**
- Sign: positive if L > 0, negative if U < 0, otherwise not established.
- Size: compared with T, through where L and U fall.

**Verdict: the first row that applies, in this order.**

| Order | Verdict | Condition |
|---|---|---|
| 0 | Benchmark only | §5.1 precision rule triggered, or no nondegenerate calibration passed at the size used (§5.1 step 8) |
| 1 | Failed checks | Any identity, invariance or reproduction check failed; more than 10% of R5's selections flagged at the worst legal tie choice; or either method spent nothing (§4.1) |
| 2 | Harm | U < 0 |
| 3 | Worthwhile gain | L ≥ T |
| 4 | Positive gain below or uncertain against the target | 0 < L < T. Sub-label "below target" when U < T as well |
| 5 | No worthwhile gain, near zero | L ≤ 0 ≤ U, with L > −T and U < T |
| 6 | Inconclusive | Anything else, for example L ≤ 0 and U ≥ T, or L ≤ −T and U ≥ 0 |

Each interval falls in exactly one row. For example, with T = 5:
- [1, 3] is row 4, "positive, below target"
- [−4, −1] is row 2, harm
- [−2, 4] is row 5
- [−1, 7] is row 6

Only row 5 may be called a null, and only in those words.

**Regression.** Two constructed paths must land in rows 0 and 1, never in row 5: a run where no
nondegenerate calibration passes, and a run where one method spends nothing.

**Pooled before subsets.**
- The pooled verdict is the headline.
- Two subsets are predeclared by scene kind, with membership frozen in the protocol:
  - S1: nested scenes
  - S2: sheet-only and filament scenes
- Gains are compared per truth object, because each subset and its complement C differ in size:
  - g_S = (subset net gain)/N_S
  - g_C = (complement net gain)/N_C
  - contrast Δ = g_S − g_C
  - All are computed from the same pooled selections in each bootstrap draw. The subset is
    never rerun on its own budget.
- **Ties in the subset tests.** One tied slot can fall in S or in C. Either choice gives the same
  pooled recovery but reverses which group gains. So pooled extrema cannot decide a subset test.
  - In each draw, g_S and Δ are each minimized, separately, over every permissible joint tie
    selection of both methods, with fresh matching.
  - The lower-tail tests use those minima, so they are conservative.
- **Formal test for "larger gain in S".** For each subset, two one-sided bootstrap p-values on
  the tie-minimized values:
  - p_gain = share of draws with min g_S ≤ 0
  - p_Δ = share of draws with min Δ ≤ 0
  - Each subset's test value is max(p_gain, p_Δ), which is an intersection-union test.
  - Holm's procedure is applied over the two subsets at family level 0.025 (one-sided).
  - Passing supports only "larger gain in S than in the rest, and a positive gain in S". It does
    not say the rest gains nothing.
- **"Confined to S"** is reserved for a stronger result, which needs all of:
  - "larger gain in S" passes formally;
  - the complement excludes a gain of T_C or larger: U_C < T_C, where U_C is the upper 95% bound of
    the complement's net gain, maximized over tie selections, and T_C = max(3, ⌈0.10 × N_C⌉);
  - the pooled verdict is row 4, 5 or 6, not row 3;
  - neither the pooled verdict nor S's own verdict falls in rows 0 to 2.
  - A confinement report says that the complement excludes a gain of T_C or larger, and that
    smaller gains in the complement remain possible.
- **Precedence.** If S fails the §5.1 precision rule or the subset calibration, its results are
  exploratory, and that overrides any formal pass.
- Without a formal pass, subset results are exploratory. That includes a positive subset when
  the pooled gain is zero or negative.

**Sensitivity.**
- Moving frame: fitted, zero or true drift.
- Boundary factor: 0.85 or 1.15.
- Alternative scale set.
- Each is reported beside the primary result. If a single choice changes the verdict row, that
  is stated as part of the result.

**Interpretation.** Every verdict describes the synthetic benchmark (§1). It is not evidence
about future cores.

## 7. Steps

1. Peter approves this plan and the pinned SciPy environment. Set up that environment.
2. Run §2.1 and §2.2.
3. S4-04, S4-02 and S4-01, each with its regressions.
4. Build R1 to R5 and the diagnostics; run them on development scenes only.
5. Run the §5.1 identity check, calibration and precision check, then set the holdout size.
6. Dots reviews steps 3 to 5.
7. Freeze the protocol (§5.3) and commit its hash.
8. Score once. Report by §6. Then run §5.4.
9. Update the `stage-4-readiness.md` closure fields. S4-07 still gates M16.

## 8. Open points for Dots and Peter

1. **w_min** (§3 S4-02): 0.90, to be fixed on development scenes.
2. **Calibration settings** (§5.1): about 10% of selections changed by the noise; 1,000
   replicates; acceptable rates of 7% (two-sided) and 4% (one-sided and subsets); at least 20% of
   replicates changing matched recovery.
3. **Flag limit** (§4.1): more than 10% of R5's selections with missing velocity, at the
   worst legal tie choice, makes the comparison unassessable.
4. **Tie tolerance** (§3 S4-01): 1e-9 absolute, against the optimum, for track costs (after the
   discrete objectives agree) and parent scores.
5. **SciPy:** an isolated, pinned environment, with Peter's yes before anything is installed.
