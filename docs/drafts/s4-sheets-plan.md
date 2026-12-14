# S4 sheets: why sheets come out weak, and a plan (draft 4)

Status: draft 4, accepted by Dots on 2026-12-14 (04aeeb1), after reviews of
draft 2 (08b8dbf) and draft 3 (6cb5eff). Recorded with Dots' one editorial
fix (§3.1 holdout row) and implementation checks (§3.4).
Peter chose the goal on 2026-12-14 ("Shape-aware score"). Peter opened set 5
on 2026-12-14 ("Open set 5").

Outcome (2026-12-14): closed with no R5s adopted. On set 5 no candidate met
§3.3 (V2 recovered 26 sheet_only against the required 27; results in
experiments/s4/sheets/runs/set5-choice.json, 660f6ed). Dots confirmed the stop
(3ade19c). Set 6 stays unopened; the §3.4 calibration and the holdout were not
reached. R4 and R5 stay as frozen. Tuning sets 4 and 5 are development-only and
cannot validate any revision.

Scope: development scenes only. The S4 holdout (54 scenes) is spent and is
not used here, neither for tuning nor as evidence. The archived 27 scenes are
not used either. Every number below comes from `experiments/s4/sheets/`
(scripts and their saved output), on tuning-space seeds: set 0 for the flow
coverage check (no fitting involved) and set 4 (270 scenes, 30 per kind,
unused by any earlier S4 step) for the R5 check. Fit and settings are the
frozen S4 ones (`dev/fit.json`), unchanged.

## 1. Finding A: undecided sheet flux is consistent with a domain-edge effect

The revised flow (S4-02) leaves a sheet's flux undecided when any face of its
flux box is not fully observed.

- Every missing face sample, located by epoch (`missing_samples.txt`), lies
  outside the grid; none is inside the grid but masked:
  - flow, tuning set 0: the 3 undecided sheets of 16 (sheet_only 100001002,
    100001007; nested 100000007) miss 1 to 13 points, on in-plane faces, in 1
    or 2 of 3 epochs; the 13 passing sheets miss none;
  - shared pipeline, tuning set 4: 10 sheet-matched one-axis candidates in 9
    scenes (of 82 candidates) lack flux_net; each misses 1 to 23 points per
    affected epoch (some epochs are complete), on in-plane faces, and one also on a face across the sheet.
- Detected in-plane half-widths are 0.59 to 0.81. The nominal ones are about
  0.44 to 0.57 (0.52 and 0.48 times sizes 0.91 to 1.09), with centres up to
  ±0.16 in a domain of [-1, 1].
- A box reach alone does not decide it: a passing nested sheet reaches 1.057.

S4-02 behaves as designed: outflow past the edge is unknown. The suspected
cause is the sheets' size relative to the domain plus the detector's
wider-than-nominal extent. Clipping the box is not an option (the archived
reversal defect).

## 2. Finding B: R5's sheet losses are consistent with budget competition

Tuning set 4, frozen budget rule (B = 250 for 270 scenes):

| | R4 | R5 |
|---|---|---|
| All objects recovered | 150 | 191 |
| Wasted follow-ups (budget minus recovered) | 100 | 59 |
| sheet_only recovered | 24 | 8 |
| nested recovered | 46 | 85 |
| knot recovered | 23 | 30 |
| disconnected_crossing recovered | 28 | 40 |

- Selected candidates with no qualifying overlap, before duplicate handling,
  fall from 84 to 27.
- sheet_only recovery falls by 16. Separately, 14 best-overlap sheet_only
  candidates selected by R4 are dropped by R5; 13 of those have a measured
  flux_net. The two counts measure different things.
- Median velocity features (flux_net / contraction) of specific candidate
  groups: false one-axis 0.00 / 0.00; sheet-matched one-axis 0.63 / 0.98;
  filament-matched two-axis 1.35 / 1.03; knot-matched three-axis 3.00 / 0.81. flux_net is the signed face flux divided by centre density
  times box volume, averaged over member epochs. These medians compare
  different shapes and imposed compression rates. They support an axis-count
  hypothesis without isolating it, and they do not establish a general score
  ordering.

What is observed is a shift in selections: under R5, fewer candidates
without a qualifying overlap and fewer sheets are selected, and more knots,
filaments and crossing tracks. The working hypothesis is budget competition:
at a fixed budget, the velocity block raises other true objects above sheets.

Exploratory probe (same set 4, not evidence): flux_net divided by axis count,
re-standardised, gives 199 overall and 15 sheet_only.

## 3. Plan: a shape-aware velocity score (Peter's choice)

The new score is a separate rung, R5s, beside the frozen R5. The original
benchmarks, the frozen S4 fit, S4-02's incomplete-flux rule and the closed S4
results stay as they are.

### 3.1 Seed sets and sizes (fixed now)

| Set | Space and index | Size | Use |
|---|---|---|---|
| Diagnosis | tuning 4 | 270 (30 per kind) | this plan only; never for fitting or selection |
| Fit and select | tuning 5 | 270 (30 per kind) | fit each candidate once, choose one |
| Veto | tuning 6 | 270 (30 per kind) | one look, hard stop on failure |
| Precision | precision space, an index not used before (named in its manifest) | 270 (30 per kind) | size and false-pass check before the draw |
| Holdout | a new set under a new hash commitment | 270 (30 per kind) | one draw, one score |

Seed manifests (kind, seed) are written and hashed before each set is
opened. Every set excludes the S4 holdout seeds, the archived 27 scenes and
every set above.

### 3.2 Candidates (fixed now)

All three keep the three velocity features, the frozen R4 part of the score,
the missing-feature flag and the neutral (zero) standardised contribution of a
missing feature. The axis count is the candidate's own density-derived
`axis_count`, never truth.

- **V1, flux per compressed axis.** flux_net / axis_count; only its mean and
  standard deviation are refitted on set 5 (finite values pooled over all
  eligible candidates), as in the probe. Contraction and frame speed keep the
  frozen moments. Frozen velocity weights.
- **V2, standardised within axis count.** For each axis count 1, 2, 3, the
  mean and standard deviation of each velocity feature on set 5, finite
  values only. An empty group, or a standard deviation that is zero or not
  finite, falls back to the pooled set-5 moments. Frozen velocity weights.
- **V3, V1 with retuned weights.** V1's moments, and the three velocity
  weights from the existing deterministic search (`methods.tune_velocity`:
  32 settings, seed 4405, objective the worst-tie total recovery at the
  set-5 budget, ties to the lower index).

Every parameter is fitted once on set 5, locked, and carried unchanged to
set 6, the precision check and the holdout. Implementation stops, rather than
falling back, if a pooled moment is not finite or a pooled standard deviation
is zero.

### 3.3 Choice on set 5 and veto on set 6

Budget: B = round(frozen mean R4 selections per scene × scenes), as in S4.
All counts use worst-case tie bounds.

A candidate qualifies when, jointly:
1. its total recovery (lower tie bound) is at least frozen R5's (upper);
2. its sheet_only recovery (lower) is above frozen R5's (upper);
3. its sheet_only recovery rate is at least R4's minus 2/30 (lower against
   upper), compared as exact counts (with 30 sheet_only scenes: at least R4's
   count minus 2).

Among qualifiers, take the highest total (lower bound); ties go to V1, then
V2, then V3. If none qualifies, stop and report. On set 6 the chosen
candidate must meet the same three conditions; if it fails, stop and report,
with no second round.

### 3.4 Precision and boundary check (before the draw)

The size is fixed at 270 (30 per kind). There is no adaptive redraw and no
size search. The thresholds are Dots' (6cb5eff).

**Precision set.** A precision-space set of 270, frozen as an empirical scene
distribution, with the chosen R5s frozen. Every resample draws complete paired
scenes within kind, 30 per kind with replacement, and redoes global selection
at the frozen R4 budget. All contrasts use worst-case tie bounds.

**Width.** The full 95% G4 interval width (sheet_only rate, R5s minus R4),
U - L, must be at most 4/30 (13.3 percentage points), both on the unmodified
precision set and as the median over the unshifted outer resamples below.
All other widths are reported.

**Boundary (false-pass) check, G4 only.**
1. Reference: estimate mu, the mean worst-tie sheet_only rate difference
   (R5s minus R4) after global reselection, from an independent reference
   stream of N_ref resamples. Use a one-sided 99% Hoeffding lower confidence
   bound on mu for rates in [-1, 1] with error at most 0.005, which needs
   N_ref of at least 368,414 (2 * sqrt(ln(100) / (2 N_ref)) <= 0.005).
2. Outer samples: 1,000 independent outer samples. For each, compute its own
   10,000-draw paired interval with fresh seeds and global reselection.
3. Null centring: shift the contrast to the boundary by subtracting mu and
   adding -2/30 to the interval endpoints. A boundary pass is L shifted >= -2/30,
   that is L >= mu_lower (equality counts as a pass, as G4 is written >=).
4. Requirement: the one-sided 95% exact (Clopper-Pearson) upper confidence
   limit on the boundary pass rate is at most 0.05. This is an operational
   ceiling, with 2.5% nominal lower-tail error. G1 to G3 are not required in
   this count.
5. Streams, the reference count, the outer count and the quantile convention
   are fixed in the manifest before the precision set is opened.
6. Implementation checks (Dots, 04aeeb1): each inner bootstrap resamples its
   own outer sample; the unshifted L is compared directly to mu_lower,
   equality passing; with 1,000 outer trials the 5% ceiling is met at 38 or
   fewer G4 passes (binomial CDF at p = 0.05: 0.04335 at 38, 0.05981 at 39).

**What it establishes.** Conditional coverage under a location shift of the
statistic on this benchmark only. It cannot establish calibration for unseen
rare losses. The sparse-loss example in Dots' review (paired sheet
differences of -1 with probability 2/30, else 0; with probability
(28/30)^30 = 12.62% no losses and a [0, 0] interval) is reported with the
result as a known limit of the percentile rule at 30 per kind. Claims are
limited to the tested benchmark; general boundary control would need a
separate redesign.

**Outcome.** Precision changes claim status only, never the size. If the
width or boundary check fails, is degenerate (for example
a zero-width interval on the precision set) or is not run, the holdout is a
screen only: no adoption claim.

**Cost.** The outer loop is 10 million paired draws, each a global
reselection on about 750 candidates; one draw took 3.3 ms on one core here
(set 4 records), so about 9 core-hours, plus about 20 minutes for the
reference stream. It counts as a long run and starts only with Peter's
go-ahead, in the cloud or on yixin.

### 3.5 Holdout gates (frozen before the draw)

Interval: within-kind paired percentile bootstrap, 95%, 10,000 draws, one
seed shared by every comparison, the same as S4. In each draw, selection is
redone globally at the budget, and sheet_only is counted under that global
selection. Worst-case tie bounds for every contrast, including the point
gates. All gates must pass jointly.

- **G1, gain over R4:** R5s minus R4 overall, lower bound above 0.
- **G2, overall kept:** R5s total at least frozen R5's (point, worst tie).
- **G3, sheets improved:** R5s sheet_only above frozen R5's (point, worst
  tie).
- **G4, sheets within tolerance of R4:** R5s minus R4 sheet_only recovery
  rate, lower bound at least -2/30.

Wording gate, not an adoption gate:
- **G5, sheets preserved:** R5s minus R4 sheet_only, observed, at least 0
  (worst tie). Only if G5 also passes is the result described as "sheet
  recovery preserved"; otherwise it is "within tolerance", with the observed
  loss stated.

Reported with the verdict, without gates:
- R5s minus R5 paired intervals, overall and sheet_only. A demonstrated sheet
  improvement over R5 is claimed only if the sheet_only lower bound is above
  0; otherwise G3 is a safeguard on the observed benchmark only.
- Nested sheets reported by identity, separately, so knot and filament gains
  cannot hide sheet losses.

Also required, each blocking adoption if it fails: positive spend at the
same frozen R4 budget for every rung and contrast; flagged share at most 10%
at the worst tie; R5s with zero velocity weights identical to R4; R4
velocity invariance; and the original archive checks. A failure to establish
the margin is reported as inconclusive, not as a negative result.

### 3.6 Domain edges

- A versioned paired fixture with a fixed larger domain at unchanged grid
  spacing and physical scales, sharing the interior fields with the original
  scene, so the same sheets sit farther from the edge.
- Actual face support checked over all epochs on both versions.
- The original fixture stays alongside; both are kept out of fitting and
  selection, and the larger-domain results are a comparison only.
- No clipping, and no change to S4-02.

### 3.7 Detector sheet extent

A short look, on development scenes, at where the detected widths (0.59 to
0.81 against nominal 0.44 to 0.57) come from; reported, no change this round.

### 3.8 Runs

Sets 5 and 6 run in the cloud (about 5 minutes per 270 scenes). The
precision and boundary check is a long run (§3.4) and needs Peter's
go-ahead. The holdout runs on yixin only, with Peter's
separate go-ahead.

Not in scope: MESA, simulation downloads, Tier B, stellar work.

## 4. Question for Peter

- Open set 5 (fit the three candidates and choose one, then the set-6 veto)?
