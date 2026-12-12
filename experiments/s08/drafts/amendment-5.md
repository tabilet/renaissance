# S08 amendment 5 (draft, not recorded)

**Status: draft for Peter and Dots, 2026-12-12. Not in `plan-amendments.json`. Nothing runs until Peter approves it and it is recorded.**

Peter asked (Claude Duet, 2026-12-12 11:13 UTC) whether S08 can have a computed result, then chose "Draft amendment 5" (11:15:51 UTC). This draft is that trial. It does not decide the paper's direction (narrow or defer), which stays open.

## Why

- `c_slow` attempt 1, T1 and T3 all start retrying at 3.935 M☉. Attempt 1's last retries were Newton iterates outside MESA's temperature limits in zones 73 and 100 of 593, counted from the surface, at log T 3.87 and 3.96 in the profile at model 4,400. T1's later retries were log T above the solver's maximum in cells 104 and 119. These are clues, not proof (amendment 3).
- Those cells sit in cool layers close to the surface, near hydrogen recombination temperatures. A common treatment for stalls there is to place the model's outer boundary deeper, at a larger optical depth, so the outermost layers are replaced by the atmosphere relation. Retry and mass-step changes (T1, T3's mass steps) did not move the stall, and T3's envelope controls did not either, though whether MLT++ was active was not checked.
- Amendment 2's budget allows up to three unscored trials and one reference run. T1 and T3 used two trials, so T4 fits the remaining slot. Amendment 3 bars a further candidate after a failure without a new decision by Peter; this amendment would be that decision.

## Stage A2: read-only check (no run)

On yixin, from saved profiles only:

1. For attempt 1's last profile (model 4,400) and T1's last saved profile, report the optical depth, temperature, density and mass coordinate of the retrying cells (73 and 100; 104 and 119), and the optical depth of MESA's current outer boundary.
2. If the profiles carry no optical-depth column, compute it from the saved opacity and density by integrating inward from the boundary, and say so.

Rule, fixed now: T4 runs only if every listed cell lies at an optical depth below 67 (2/3 × 100), so that T4's boundary would sit beneath it. Otherwise T4 is not run, and S08 comes back to Peter. A small script for this would be added with tests; it reads files only.

## Stage B: trial T4 (unscored)

- **Setting:** T1 (`max_number_retries = -1`, everything else as frozen) plus `tau_factor = 100`, the outer boundary at 100 times MESA's default optical depth of 2/3. The atmosphere relation stays MESA's default (`T_tau`, Eddington). The seed's boundary is moved to the new depth gradually at the start (MESA's star_job tau-factor relaxation), before any mass is added. The exact control names and their behaviour in r26.04.1 are to be checked in MESA's source before the inlist is written.
- **Run:** `c_slow_t4` on the slow table from the same 1 M☉ seed to 20 M☉, with the follow-through stop off and the outside 24 h clock (`trial.sh`). No classifier output is computed or looked at.
- **Gate:** `trial.py` unchanged: reaches 20 M☉ with no "not computed" stop and not wall-censored, finite, mass to 1e-6, no edge crossings, energy at most 1e-3 per step (the frozen maximum ratio), central H-1 closure where evaluable. `trial.py` would also report `tau_factor` from `inlist_run`.
- **Expected cost:** one 24 h slot on yixin. Before the stall, attempt 1 ran about one model a second with steps of 0.01 to 0.03 yr; if T4's steps stayed near that size, 20 M☉ would take hours, not days. That is an estimate.

## Stage C: reference run `c_ref_t4` (only if T4 passes)

A deeper boundary changes the model's outer layers, so the reference rule of amendment 2 applies: rerun S06's `f0` (cold, 4.41 × 10⁻³ M☉/yr, to 100 M☉) with the T4 setting. Pass if `cno_over_pp`, `share_0.5` and `fuel_1e-3` move from f0's recorded masses (77.16, 80.84, 81.51 M☉) by at most 0.70%, and the run reaches 100 M☉ with finite marks and bookkeeping (amendment 3).

## Stage D: `c_slow` attempt 3 (only if T4 and `c_ref_t4` pass)

A fresh scored `c_slow` from the seed with the T4 setting, under `scored.sh`'s cumulative 72 h clock, with the cold-feasibility gate as frozen. If it passes, `h_qual` and the rest follow in the plan's order with the same setting, and every S08 result is stated as conditional on the deeper boundary. If it ends "not computed" before 100 M☉, nothing else runs, and it comes back to Peter with no further candidate.

## What stays and what this would mean

- **Unchanged:** attempt 1's verdict ("not computed by this engine", recorded, not rescored), T1 and T3 records, histories, boundaries' definitions, classifier, verdict wording, follow-through, the 72 h clock, checks, uncertainty, hosts and the trial gate.
- **Conditional results:** a deeper boundary replaces the outermost layers with an atmosphere relation, so the boundary radius is not the photosphere. S06's luminosity convention (`s05_L_intrinsic`) is unaffected; the radius flag against 10 AU would use the boundary radius, which should be stated.
- **Honest odds (judgement, not measured):** about even that T4 gets past 4.7 M☉; lower, perhaps one in four, that `c_slow` then runs cleanly to 100 M☉ and the slow history reaches an onset within its supply and the 72 h clock. Onset on this history may lie well above 100 M☉.
- **Report:** if T4 is not run or fails, the S08 report adds one line on it and keeps its verdict.

## For Dots

Most useful to check: whether the stage A2 rule is the right test of whether a deeper boundary can matter; whether `tau_factor = 100` is a reasonable single value or the order should name more than one; whether the reference rule is enough for a boundary change; and what S08's results would then be conditional on.
