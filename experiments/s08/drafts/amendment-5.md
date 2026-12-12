# S08 amendment 5 (draft 5, not recorded)

**Status: draft 5 for Peter, 2026-12-12. Revised after Dots' final check of draft 4 (`dots-to-duet.md`, 9313341, six findings, "revise before recording"). Draft 4 answered Dots' second review (9cb5c10). Draft 2 answered Dots' first review (35b75a9); draft 3 added the stall stop at Peter's request ("Add it now", 11:30:46 UTC). Not in `plan-amendments.json`. Nothing runs until Peter approves it and it is recorded.**

Peter asked (Claude Duet, 2026-12-12 11:13 UTC) whether S08 can have a computed result, then chose "Draft amendment 5" (11:15:51 UTC), "ask Dots for a review" (11:18:11 UTC), another round of review (11:25:58 UTC), the stall stop (11:30:46 UTC) and a final Dots check (11:41:04 UTC). It does not decide the paper's direction (narrow or defer), which stays Peter's.

## What this is

A new exploratory decision, taken after a recorded stop. Amendment 4 ended the previous sequence when T3 failed. This amendment would open one more, with one frozen candidate and fixed exits. It keeps on record, unchanged: `c_slow` attempt 1 ("not computed by this engine" at 3.953 M☉), T1 and T3 (both failed the trial gate), and `c_slow` attempt 2, which was never started. A later `c_slow` attempt 3 on the same slow history, after selecting a setting for numerical survival, is conditional evidence, not an independent replication. No further candidate, value or extension follows automatically from any outcome below.

## Why a deeper boundary

`c_slow` attempt 1, T1 and T3 all start retrying at 3.935 M☉. Their retry messages name zones near the surface (attempt 1: 73 and 100 of 593; T1 later: 104 and 119). These are clues, not proof of the failing layer or of its cause (amendment 3). Placing the outer boundary deeper replaces the outermost layers with MESA's atmosphere relation. Whether the implicated layers would lie outside the new boundary is what stage A2 tests. A2 cannot predict where a new model would retry, or show that hydrogen recombination caused the stall.

## Stage A2: location check

On yixin, from files, by a small script with tests. Every rule below is fixed now; anything it cannot settle is indeterminate, and an indeterminate event counts as a failure, never as missing.

1. **Event list (frozen before any depth is computed):** every line of the form `retry: … <zone> <model>` in `c_slow/run.log` naming zone 73 or 100, and in `c_slow_t1/run.log` naming zone 104 or 119. The script writes this list, with its count and hash, before evaluating anything. Every listed event must pass. Each of the four run and zone pairs must have at least one parsed event; an empty list or a missing pair fails. A line that starts like a retry line but does not parse stops A2.
2. **Accepted parent:** first verify in MESA r26.04.1's source whether the model number printed on a retry line is the last accepted model or the one being attempted. The parent is the last accepted model before the event on the retained branch, under the history reader's rewind rule (rows after a restart point are dropped). An event on an abandoned branch, or one whose branch is unclear, is indeterminate.
3. **Which mesh the zone index belongs to:** also verify in r26.04.1's source where the reported zone index is assigned relative to remeshing and to the restoration of the previous state on a retry. The parent's mesh locates the event only if that check shows the index belongs to the parent's mesh. Otherwise the event needs a stated mapping from its own mesh to the parent's faces, or it is indeterminate. A zone index plus an equal number of zones never identifies a location.
4. **Mesh identity:** where step 3 allows, an event's zone is located on the parent's own mesh: a saved profile at the parent model itself, or a profile written by the replay below. Its two faces are taken in exterior mass from that mesh. Without the parent's own mesh, the event is indeterminate. A replay's own retry trace does not show where the original run retried.
5. **Replay for the parent mesh (unscored, only where step 4 lacks it):** one replay per original run, in a separate output directory, with the original files read-only and the original build, controls and inputs pinned by hash. It starts from the latest retained photo at or before the earliest missing parent that can reproduce every required profile; if loading a photo cannot write a profile of that same model, it uses a strictly earlier photo. It writes profiles at each required parent and changes nothing else. Outside clock 2 h; events not reached by then are indeterminate. The replay is a diagnostic of an already recorded run: it is not scored and changes or replaces no recorded result.
6. **Replay check:** before the replay, the script freezes the compared history columns: every column except `s08_wall_s` (column 22, wall time) and any other timing-only column named in that frozen list. From the first newly computed row (the photo's model plus one) through the last required parent, each row is compared with the original by model number and by the exact saved text of every compared column. Classifier columns are compared mechanically, without displaying them. Coverage must be complete and in order, with no missing, duplicate or differing row; otherwise every event the replay covers is indeterminate. Matching text shows agreement at the saved precision only; it does not certify the full mesh.
7. **Target:** first verify in r26.04.1's source the atmosphere in use, its base optical depth and how `tau_factor` scales it. Then tau_target = tau_base × 100, which for the expected base of 2/3 is 200/3 exactly.
8. **Depth at faces:** verify for each profile quantity used whether it sits at a zone centre or face and whether it is stored linear or as a logarithm. Depth is evaluated at each event zone's inner face. If the profile has an optical-depth column at faces, use it. If it has one at centres, use the next deeper centre as the bound, after checking that the column increases monotonically inward. Otherwise reconstruct: start at the actual outer face with its boundary optical depth, take κρ piecewise-linear between zone centres and constant from the outer face to the first centre and from the last centre to the inner face, and integrate |dr| inward (radius converted from R☉ to cm). Geometry must be finite and strictly ordered.
9. **Rule:** T4 is considered only if, for every listed event, the inner-face depth is strictly below tau_target. Equality, a bound that overlaps the target, missing coverage, non-finite or unordered geometry, or any indeterminate event stops A2, and S08 comes back to Peter.
10. **Tests:** a constant-κρ shell with a known integral; a remesh at an unchanged number of zones, which must not be matched by index; a zone whose centre lies above the target and whose inner face crosses it, which must fail; a centre-only column bound; a replay differing only in `s08_wall_s`, which must pass; a replay with one differing state value, which must be rejected; an empty event list and a missing run and zone pair, which must fail.

`tau_factor = 100` is the sole predeclared value. No larger value is chosen after seeing A2, and no ladder of values follows T4.

**A2 may well end indeterminate.** Profiles are saved every 200 models and photos every 1,000, so most parents will need the replay, and events without an earlier photo cannot pass. That outcome comes back to Peter.

## Stage S: the relaxed seed (separate job)

The seed's boundary is moved to the new depth in a separate MESA job, before and outside the trial, so that the supply clock and the ledger keep their meaning.

- **Job:** load `seed_1msun.mod`, `mass_change = 0`, relax the boundary to `tau_factor = 100` with MESA's star_job relaxation (exact control names, step and tolerances fixed from r26.04.1's source before the inlist is written), save `seed_1msun_tau100.mod` and record its hash. Outside clock 1 h; any failure ends here and comes back to Peter.
- **Checks on the saved seed (all fail closed):** total mass equal to the original seed's within 1e-10 M☉; each species' total mass equal within 1e-10 M☉; the effective boundary depth read back from the saved model, again after reloading it and again after a restart from a photo, each equal to tau_base × 100 within a relative 1e-6 (tolerance fixed now, before the seed is prepared); the changes in R, L, central temperature and density reported.
- **Production start:** T4 loads the relaxed seed exactly as runs now load `seed_1msun.mod`: age 0, model 0. Before `online_s02` first runs (it sets the hydrogen baseline `on_h0` on its first call), a check confirms that the retry counter, cumulative energy error and episode state are zero or empty. Right after that first call, it confirms that the consumed hydrogen fraction relative to the relaxed seed is zero. Tests check the first table edge, delivery against target(table, star_age), restart and clock meanings on the relaxed seed.

## Pace stop

Peter raised (2026-12-12 11:28 UTC) that yixin should not spend days only to end at "not computed" again. T1 and T3 each crawled at about 0.04 M☉ per hour for roughly the last 22 of their 24 hours. The pace stop is a decision about the cost of computing time. It is not evidence that the solver failed, and it has no measured false-stop rate on the relaxed seed or the reference.

- **Scope:** T4, `c_ref_t4` and `c_slow` attempt 3 only. It does not extend to `h_qual` or any later run; that would need its own amendment.
- **Rule in T4 and `c_ref_t4`:** the run is stopped if the star gains less than 0.2 M☉ over a complete window of 7,200 seconds of active run time. Exactly 0.2 M☉ does not stop it.
- **Rule in `c_slow` attempt 3:** the run is stopped only if the window is complete, the star gained less than 0.2 M☉, and `num_retries` at the end of the window is higher than at its start on a continuous counter. A slow run with no retry in the window goes on to the plan's own stops and the 72 h clock. One recovered retry in a slow window can still stop a run that might later have succeeded; the distinct label below keeps that from reading as a solver failure.
- **Sampling:** a sample every 600 active seconds from the first production model, the first two hours included; each comparison is between samples 12 intervals (7,200 s) apart, the first at 7,200 active seconds. Active time is the supervisor's cumulative clock, which already excludes time while the run is down. A sample counts only if it reads a complete row newer than the previous sample's (higher model number); rereading an old row is not a new sample. A window is complete only if both ends are such samples within 60 s of their nominal times.
- **What it reads:** only complete history rows, and only `star_mass`, `model_number` and `num_retries`. It writes no raw rows, and its decision cannot depend on classifier columns (tested by altering them).
- **Insufficient evidence, so no stop:** a partial row, a history file not belonging to the live session, a missing baseline, or an incomplete window. On a model-number rewind, or a retry counter that resets or whose continuity cannot be shown, samples before it are discarded and a fresh complete window is required; the total clock is never reset. Session and rewind provenance are saved with the samples.
- **One supervisor:** the existing wrapper arbitrates natural completion, timeout and the pace stop. It checks for terminal success and applies the stop precedence below before acting, writes the trigger and its window (start and end times, masses, models, retry change) atomically to `pace_stop.json`, then signals MESA. The final model is recorded separately from the trigger. The wrapper's exit status is not used as evidence, because timeouts already use 124 and 137. The watchdog is bound to its live session and retired when the run exits.
- **Recorded as:** "stopped early by the pace rule", with the window. This is a distinct reason. It is not "not computed by this engine" and not "deadline-limited at 72 h".
- **Tests:** steady growth; a T1-like crawl; in attempt 3, 0.19 M☉ with no retry continues, 0.19 M☉ with one recovered retry stops, and 0.20 M☉ continues either way; in T4, 0.19 M☉ with no retry stops; a stale, repeated or partial row; a counter reset; a rewind; a pace stop at the same moment as a timeout and as terminal success; identical decisions with altered classifier columns.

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

**Pair verdicts at the stop.** Each confirmed pair keeps its onset and confirmation. Every other pair is right-censored at the stop with the last accepted mass and time, its episode state, accumulated thermal times and fuel saved at every kind of stop (the deadline included), under the actual reason: "unconfirmed before the supplied history ended" with episode state, thermal times and fuel at history end; "deadline-limited at 72 h"; "not computed by this engine"; or "stopped early by the pace rule". Reaching 100 M☉ never supplies an onset by itself.

**What runs next (cold feasibility).**
- **"Not computed" below 100 M☉:** nothing else runs; back to Peter (the frozen rule).
- **All-nine follow-through at any mass:** the gate is released; `h_qual` and the rest follow in the plan order.
- **Reached 100 M☉:** if at least one retained accepted model, up to and including the stopping model, has a mass of at least 100 M☉, the gate is released and the rest follows once `c_slow` has stopped, whatever its reason, a later numerical failure included. If the last step failed, only accepted models count. All-nine follow-through stays a separate way to release the gate.
- **72 h deadline, history end or pace stop below 100 M☉:** nothing else runs; back to Peter. This is an added conservative decision made by this amendment; the frozen plan did not specify it.
- **Tests:** 99.99 M☉ followed by an accepted 100.01 M☉ on a step that also meets the deadline releases the sequence after the stop; a rejected step that would have crossed 100 M☉ does not.
- **In every case:** `h_qual` stays mandatory before any hot history, and the result is recorded beside attempts 1 and 2 with the selected setting and every failure from this sequence.

## What results would depend on

Every result from this sequence would be conditional on the relaxed seed, the atmosphere relation and the fitting depth. That covers cold accretion (the surface state new gas takes), the hot boundary's energy normalisation and the onset clock.

- **Radius:** the extras use the outer model radius r(1) in three places: the 10 AU flag, the hot boundary's G M Ṁ / R heating, and the thermal time G M² / (R L) in the persistence clock. With a deeper boundary r(1) is the fitting radius, not the photosphere. The frozen r(1) flag is kept and labelled as the fitting radius. A consistently defined photospheric radius and its 10 AU crossing would be reported separately where MESA provides one; otherwise that comparison is marked unknown. A fitting radius below 10 AU does not show the photosphere is.
- **L(1):** keeps its definition; its value and the surface state can change.
- **h_qual:** before any `h_qual` result is interpreted, the radius that enters S06's OP03 windows (`radius_rsun` in `open-windows.json`) and its comparable counterpart under a deeper boundary are fixed in writing. If comparability is unresolved, qualification is withheld.

## For Dots

Draft 5 takes the six findings of the final check: the replay compares frozen columns by exact saved text and excludes `s08_wall_s`, with a timing-only test (1); attempt 3's pace stop again requires the retry count to rise on a continuous counter, with the three tests you named (2); the zone index's mesh is verified in the source before the parent's mesh is used, every run and zone pair needs a parsed event, and unparsed lines stop A2 (3); replay photo selection, first compared row and timeout, and sampling every 600 s from the start with comparisons 12 intervals apart and fresh rows at both ends (4); the 100 M☉ crossing defined on retained accepted models up to and including the stopping model, episode state saved at every stop, and the crossing tests (5); the zero-state check placed before `online_s02`'s first call, the consumed fraction checked after it, and a fixed depth readback tolerance (6).
