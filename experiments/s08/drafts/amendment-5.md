# S08 amendment 5 (draft 4, not recorded)

**Status: draft 4 for Peter, 2026-12-12. Revised after Dots' second review (`dots-to-duet.md`, 9cb5c10, six findings, "revise before recording"). Draft 2 answered Dots' first review (35b75a9); draft 3 added the stall stop at Peter's request ("Add it now", 11:30:46 UTC). Not in `plan-amendments.json`. Nothing runs until Peter approves it and it is recorded.**

Peter asked (Claude Duet, 2026-12-12 11:13 UTC) whether S08 can have a computed result, then chose "Draft amendment 5" (11:15:51 UTC), "ask Dots for a review" (11:18:11 UTC), another round of review (11:25:58 UTC) and the stall stop (11:30:46 UTC). It does not decide the paper's direction (narrow or defer), which stays Peter's.

## What this is

A new exploratory decision, taken after a recorded stop. Amendment 4 ended the previous sequence when T3 failed. This amendment would open one more, with one frozen candidate and fixed exits. It keeps on record, unchanged: `c_slow` attempt 1 ("not computed by this engine" at 3.953 M☉), T1 and T3 (both failed the trial gate), and `c_slow` attempt 2, which was never started. A later `c_slow` attempt 3 on the same slow history, after selecting a setting for numerical survival, is conditional evidence, not an independent replication. No further candidate, value or extension follows automatically from any outcome below.

## Why a deeper boundary

`c_slow` attempt 1, T1 and T3 all start retrying at 3.935 M☉. Their retry messages name zones near the surface (attempt 1: 73 and 100 of 593; T1 later: 104 and 119). These are clues, not proof of the failing layer or of its cause (amendment 3). Placing the outer boundary deeper replaces the outermost layers with MESA's atmosphere relation. Whether the implicated layers would lie outside the new boundary is what stage A2 tests. A2 cannot predict where a new model would retry, or show that hydrogen recombination caused the stall.

## Stage A2: location check

On yixin, from files, by a small script with tests. Every rule below is fixed now; anything it cannot settle is indeterminate, and an indeterminate event counts as a failure, never as missing.

1. **Event list (frozen before any depth is computed):** every line of the form `retry: … <zone> <model>` in `c_slow/run.log` naming zone 73 or 100, and in `c_slow_t1/run.log` naming zone 104 or 119. The script writes this list, with its count and hash, before evaluating anything. Every listed event must pass.
2. **Accepted parent:** first verify in MESA r26.04.1's source whether the model number printed on a retry line is the last accepted model or the one being attempted. The parent is the last accepted model before the event on the retained branch, under the history reader's rewind rule (rows after a restart point are dropped). An event on an abandoned branch, or one whose branch is unclear, is indeterminate.
3. **Mesh identity:** a zone index plus an equal number of zones does not identify a physical location. An event's zone is located only on the parent's own mesh: a saved profile at the parent model itself, or a profile written by the replay below. Its two faces are then taken in exterior mass from that mesh. Without the parent's own mesh, the event is indeterminate.
4. **Replay for the parent mesh (unscored, only where step 3 lacks it):** restart the original run from the latest saved photo at or before the parent (photos are written every 1,000 models), with profiles written at each listed parent model and nothing else changed. The replay counts only if its history rows match the original's, every column bitwise, from the photo through the last parent it covers; otherwise every event it covers is indeterminate. One replay per run, outside clock 2 h. An event with no earlier photo is indeterminate. The replay is a diagnostic of an already recorded run and changes no recorded result.
5. **Target:** first verify in r26.04.1's source the atmosphere in use, its base optical depth and how `tau_factor` scales it. Then tau_target = tau_base × 100, which for the expected base of 2/3 is 200/3 exactly.
6. **Depth at faces:** verify for each profile quantity used whether it sits at a zone centre or face and whether it is stored linear or as a logarithm. Depth is evaluated at each event zone's inner face. If the profile has an optical-depth column at faces, use it. If it has one at centres, use the next deeper centre as the bound, after checking that the column increases monotonically inward. Otherwise reconstruct: start at the actual outer face with its boundary optical depth, take κρ piecewise-linear between zone centres and constant from the outer face to the first centre and from the last centre to the inner face, and integrate |dr| inward (radius converted from R☉ to cm). Geometry must be finite and strictly ordered.
7. **Rule:** T4 is considered only if, for every listed event, the inner-face depth is strictly below tau_target. Equality, a bound that overlaps the target, missing coverage, non-finite or unordered geometry, or any indeterminate event stops A2, and S08 comes back to Peter.
8. **Tests:** a constant-κρ shell with a known integral; a remesh at an unchanged number of zones, which must not be matched by index; a zone whose centre lies above the target and whose inner face crosses it, which must fail; a centre-only column bound; a replay with one differing row, which must be rejected.

`tau_factor = 100` is the sole predeclared value. No larger value is chosen after seeing A2, and no ladder of values follows T4.

**A2 may well end indeterminate.** Profiles are saved every 200 models and photos every 1,000, so most parents will need the replay, and events without an earlier photo cannot pass. That outcome comes back to Peter.

## Stage S: the relaxed seed (separate job)

The seed's boundary is moved to the new depth in a separate MESA job, before and outside the trial, so that the supply clock and the ledger keep their meaning.

- **Job:** load `seed_1msun.mod`, `mass_change = 0`, relax the boundary to `tau_factor = 100` with MESA's star_job relaxation (exact control names, step and tolerances fixed from r26.04.1's source before the inlist is written), save `seed_1msun_tau100.mod` and record its hash. Outside clock 1 h; any failure ends here and comes back to Peter.
- **Checks on the saved seed:** total mass equal to the original seed's within 1e-10 M☉; each species' total mass equal within 1e-10 M☉; the effective boundary depth read back from the saved model, again after reloading it and again after a restart from a photo; the changes in R, L, central temperature and density reported.
- **Production start:** T4 loads the relaxed seed exactly as runs now load `seed_1msun.mod`: age 0, model 0. Before T4, a check confirms at the first production model that the retry counter, cumulative energy error, fuel baseline and episode state are all zero or empty. Tests check the first table edge, delivery against target(table, star_age), restart and clock meanings on the relaxed seed.

## Pace stop

Peter raised (2026-12-12 11:28 UTC) that yixin should not spend days only to end at "not computed" again. T1 and T3 each crawled at about 0.04 M☉ per hour for roughly the last 22 of their 24 hours. The pace stop is a decision about the cost of computing time. It is not evidence that the solver failed, and it has no measured false-stop rate on the relaxed seed or the reference.

- **Scope:** T4, `c_ref_t4` and `c_slow` attempt 3 only. It does not extend to `h_qual` or any later run; that would need its own amendment.
- **Rule:** the run is stopped if the star gains less than 0.2 M☉ over a complete window of 7,200 seconds of active run time. Exactly 0.2 M☉ does not stop it.
- **Sampling:** a baseline at the first production model; the first comparison at 7,200 active seconds; then one every 600. Active time is the supervisor's cumulative clock, which already excludes time while the run is down. A window is complete only if it has samples at both ends within 60 s of their nominal times.
- **What it reads:** only complete history rows, and only `star_mass`, `model_number` and `num_retries`. It writes no raw rows, and its decision cannot depend on classifier columns (tested by altering them).
- **Insufficient evidence, so no stop:** a partial row, a history file not belonging to the live session, a missing baseline, or an incomplete window. On a model-number rewind, samples from the abandoned branch are discarded and a fresh complete window is required; the total clock is never reset.
- **One supervisor:** the existing wrapper arbitrates natural completion, timeout and the pace stop. It checks for terminal success before acting, writes the trigger and its window (start and end times, masses, models, retry change) atomically to `pace_stop.json`, then signals MESA. The final model is recorded separately from the trigger. The wrapper's exit status is not used as evidence, because timeouts already use 124 and 137. The watchdog is bound to its live session and retired when the run exits.
- **Recorded as:** "stopped early by the pace rule", with the window. This is a distinct reason. It is not "not computed by this engine" and not "deadline-limited at 72 h".
- **Tests:** steady growth; a T1-like crawl; an isolated recovered retry inside a slow but recovering window; a stale or partial row; a counter reset; a rewind; exactly 0.2 M☉; a pace stop at the same moment as a timeout and as terminal success; identical decisions with altered classifier columns.

## Stage B: trial T4 (unscored)

- **Setting:** T1 (`max_number_retries = -1`, everything else as frozen) plus `tau_factor = 100`, from the relaxed seed. Atmosphere relation as now (confirmed in A2 step 5).
- **Run:** `c_slow_t4` on the slow table to 20 M☉ under `trial.sh`'s outside 24 h clock, with the pace stop. The online state is computed internally, the classifier stop is disabled, and classifier outputs are neither inspected nor used for selection.
- **Gate:** `trial.py`'s checks unchanged: terminal at 20 M☉ within 24 h (not "not computed", not wall-censored), finite, delivered mass to 1e-6, no edge crossings, the frozen maximum per-step energy ratio at most 1e-3, central H-1 closure where evaluable. Getting past 4.7 M☉ alone is not a pass. Separately from those checks, a pace stop is an added eligibility stop: T4 does not advance, and the reason is recorded as a pace stop, not as a failed check. `trial.py` would additionally report `tau_factor` and the relaxed seed's hash.
- **Exits:** a "not computed" stop, a pace stop, a 24 h timeout, or any failed check ends the sequence. S08 records it and comes back to Peter.

## Stage C: reference run `c_ref_t4` (only if T4 passes)

S06's `f0` (cold, 4.41 × 10⁻³ M☉/yr, to 100 M☉) rerun from the relaxed seed with the T4 setting, as a regression check, under `trial.sh`'s outside 24 h clock with the pace stop.

- **Pass:** reaches 100 M☉; `cno_over_pp`, `share_0.5` and `fuel_1e-3` all finite and each within 0.70% of f0's recorded 77.16, 80.84 and 81.51 M☉; bookkeeping passes (amendment 3).
- **Reported even on a pass:** paired differences from f0 in R, L and thermal time at 8, 10, 12, 15, 20, 25, 30 and 40 M☉ and at the three marks, using the same reference masses, S06's interpolation and matched definitions for both tracks.
- **Meaning:** a pass shows limited agreement at the fiducial rate. High-rate accuracy, equivalence of the boundaries and hot qualification stay separate questions.
- **Exits:** a missing mark, a stop below 100 M☉ (a pace stop included), a 24 h timeout, a mark outside 0.70% or failed bookkeeping ends the sequence and comes back to Peter.

## Stage D: `c_slow` attempt 3 (only if T4 and `c_ref_t4` pass)

A fresh scored `c_slow` from the relaxed seed with the T4 setting, under `scored.sh`'s cumulative 72 h clock and the pace stop.

**How the run stops.** It runs until the first applicable stop in model order: the plan's four (all-nine follow-through, history end, 72 h, numerical failure) or the pace stop. Within one step, the plan's order holds (numerical failure, then wall clock, then history end, then follow-through), and the pace stop comes last, so a plan stop already reached outranks a simultaneous pace decision. Reaching 100 M☉ does not stop `c_slow`; only `h_qual` stops at 100 M☉.

**Pair verdicts at the stop.** Each confirmed pair keeps its onset and confirmation. Every other pair is right-censored at the stop with the last accepted mass and time, under the actual reason: "unconfirmed before the supplied history ended" with episode state, thermal times and fuel at history end; "deadline-limited at 72 h"; "not computed by this engine"; or "stopped early by the pace rule". Reaching 100 M☉ never supplies an onset by itself.

**What runs next (cold feasibility).**
- **"Not computed" below 100 M☉:** nothing else runs; back to Peter (the frozen rule).
- **All-nine follow-through at any mass:** the gate is released; `h_qual` and the rest follow in the plan order.
- **Reached 100 M☉ before any stop:** the gate is released, and the rest follows once `c_slow` has stopped, whatever its later reason, a later numerical failure included.
- **72 h deadline, history end or pace stop below 100 M☉:** nothing else runs; back to Peter. This is an added conservative decision made by this amendment; the frozen plan did not specify it.
- **In every case:** `h_qual` stays mandatory before any hot history, and the result is recorded beside attempts 1 and 2 with the selected setting and every failure from this sequence.

## What results would depend on

Every result from this sequence would be conditional on the relaxed seed, the atmosphere relation and the fitting depth. That covers cold accretion (the surface state new gas takes), the hot boundary's energy normalisation and the onset clock.

- **Radius:** the extras use the outer model radius r(1) in three places: the 10 AU flag, the hot boundary's G M Ṁ / R heating, and the thermal time G M² / (R L) in the persistence clock. With a deeper boundary r(1) is the fitting radius, not the photosphere. The frozen r(1) flag is kept and labelled as the fitting radius. A consistently defined photospheric radius and its 10 AU crossing would be reported separately where MESA provides one; otherwise that comparison is marked unknown. A fitting radius below 10 AU does not show the photosphere is.
- **L(1):** keeps its definition; its value and the surface state can change.
- **h_qual:** before any `h_qual` result is interpreted, the radius that enters S06's OP03 windows (`radius_rsun` in `open-windows.json`) and its comparable counterpart under a deeper boundary are fixed in writing. If comparability is unresolved, qualification is withheld.

## For Dots

Draft 4 takes the six findings of the second review: a frozen event list, the accepted parent, mesh identity only from the parent's own mesh (with a bitwise-checked replay), and indeterminate events counted as failures (3); depths at faces with a stated convention and tests (4); the pace stop as a distinct resource stop with plan stops taking precedence, and no "not computed" label (1); stage D's run stop, pair verdicts and sequencing separated, with history end and each reason below and above 100 M☉ specified, and the watchdog's scope limited to three runs (2); "costs no possible pass" removed, C's clock, supervisor and bookkeeping exit stated, and success checked before signalling (5); sampling, rewind, supervisor and test rules (6). From the earlier findings: seed tolerances, readback and zeroed state (4), the trial.py checks kept apart from the eligibility stop (5), the same reference masses and interpolation (6), and the OP03 radius fixed before `h_qual` is interpreted (3).
