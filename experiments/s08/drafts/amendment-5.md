# S08 amendment 5 (draft 3, not recorded)

**Status: draft 3 for Peter, 2026-12-12. Draft 2 was revised after Dots' review of draft 1 (`dots-to-duet.md`, 35b75a9, seven findings). Draft 3 adds only the stall stop (section "Stall stop" and the stage exits that cite it), at Peter's request ("Add it now", 11:30:46 UTC). Not in `plan-amendments.json`. Nothing runs until Peter approves it and it is recorded.**

Peter asked (Claude Duet, 2026-12-12 11:13 UTC) whether S08 can have a computed result, then chose "Draft amendment 5" (11:15:51 UTC) and "ask Dots for a review" (11:18:11 UTC). It does not decide the paper's direction (narrow or defer), which stays Peter's.

## What this is

A new exploratory decision, taken after a recorded stop. Amendment 4 ended the previous sequence when T3 failed. This amendment would open one more, with one frozen candidate and fixed exits. It keeps on record, unchanged: `c_slow` attempt 1 ("not computed by this engine" at 3.953 M☉), T1 and T3 (both failed the trial gate), and `c_slow` attempt 2, which was never started. A later `c_slow` attempt 3 on the same slow history, after selecting a setting for numerical survival, is conditional evidence, not an independent replication. No further candidate, value or extension follows automatically from any outcome below.

## Why a deeper boundary

`c_slow` attempt 1, T1 and T3 all start retrying at 3.935 M☉. Their retry messages name zones near the surface (attempt 1: 73 and 100 of 593; T1 later: 104 and 119). These are clues, not proof of the failing layer or of its cause (amendment 3). Placing the outer boundary deeper replaces the outermost layers with MESA's atmosphere relation. Whether the implicated layers would lie outside the new boundary is what stage A2 tests. A2 cannot predict where a new model would retry, or show that hydrogen recombination caused the stall.

## Stage A2: read-only location check (no run)

On yixin, from files only. A small script with tests would do this.

1. **Each retry event:** from `run.log`, record each implicated retry's model number, zone, mesh size (number of zones) and age, where the log gives them.
2. **Matching profile:** for each event, use the closest preceding accepted profile whose mesh demonstrably corresponds (same number of zones, or a mapping in enclosed or exterior mass). Report the model gap. Bracket the location in exterior mass with adjacent profiles where possible. A match resting only on a reused zone index is indeterminate.
3. **Optical depth:** first verify in MESA r26.04.1's source the atmosphere in use, its base optical depth and how `tau_factor` scales it, and the profile's optical-depth convention. The boundary target is then tau_target = tau_base × 100; for the expected base of 2/3 that is 200/3, exactly. If the profiles carry an optical-depth column, use it. Otherwise reconstruct tau(r) = tau_boundary + ∫ κρ |dr| from the boundary inward, with the profile's radius (converted from R☉ to cm), opacity (cm²/g) and density (g/cm³), cells ordered from the surface inward, and the trapezoid rule over cell centres. If any input is missing, the result is indeterminate.
4. **Rule (fixed now):** for each of the four implicated locations, take the deepest plausible edge of its bracket. T4 is considered only if every one of those edges lies strictly above the target (tau < tau_target). If any location is indeterminate, or a bracket straddles the target, or any lies deeper, A2 stops and S08 comes back to Peter.

`tau_factor = 100` is the sole predeclared value. No larger value is chosen after seeing A2, and no ladder of values follows T4.

## Stage S: the relaxed seed (separate job)

The seed's boundary is moved to the new depth in a separate MESA job, before and outside the trial, so that the supply clock and the ledger keep their meaning.

- **Job:** load `seed_1msun.mod`, `mass_change = 0`, relax the boundary to `tau_factor = 100` with MESA's star_job relaxation (exact control names, step and tolerances to be fixed from r26.04.1's source before the inlist is written), save `seed_1msun_tau100.mod` and record its hash. Limit: 1 h outside clock; any failure ends here and comes back to Peter.
- **Checks on the saved seed, written by the job:** the effective boundary depth read from the model (not only the inlist value), zero mass added, the same mass and composition as the original seed, and the changes in R, L, central temperature and density.
- **Production start:** T4 loads the relaxed seed exactly as runs now load `seed_1msun.mod`: age 0, model 0, cumulative energy error 0. Delivery, the first table edge, restarts and both outside clocks therefore start at the first production model, and the relaxation's steps stay out of the energy maximum, fuel baseline, retry counters and episode state. Tests would check the first table edge, delivery against target(table, star_age), restart and clock meanings on the relaxed seed before T4.

## Stall stop (applies to stages B, C and D)

Peter raised (2026-12-12 11:28 UTC) that yixin should not spend days only to end at "not computed" again. T1 and T3 each crawled at about 0.04 M☉ per wall hour for roughly the last 22 of their 24 hours, after attempt 1 had grown at about 2.5 M☉ per hour up to 3.95 M☉. This section, fixed now and not tuned afterwards, ends such a run early.

- **Watchdog:** a small process launched by `trial.sh` and `scored.sh` beside MESA. Every 10 minutes of wall time it reads the newest history row and logs wall time, `star_mass`, `model_number` and `num_retries`. It reads nothing else: no classifier output, no episode state.
- **Window:** the trailing 2 hours of running wall time, evaluated from the second hour after launch onwards. For a scored run with restarts it uses the same cumulative running clock as `scored.sh`'s 72 h limit, so time while the run is down does not count.
- **Pace rule:** the star gained less than 0.2 M☉ over the window (an average under 0.1 M☉ per hour). That is about 2.5 times the stall pace seen in T1 and T3 and about 25 times below attempt 1's pace before its stall.
- **Why this costs no possible pass in B and C:** T4 needs 19 M☉ in 24 h (0.8 M☉ per hour on average) and `c_ref_t4` needs 99 M☉ in 24 h, so a run under 0.1 M☉ per hour for 2 hours cannot be on course to pass.
- **Stage D needs solver distress too:** in the scored run the pace rule fires only if `num_retries` also rose during the window. A run that is slow without retries is left to the 72 h clock, so a merely slow run is still recorded "deadline-limited at 72 h", not "not computed".
- **Action:** the watchdog stops MESA the way `trial.sh` stops a timeout (signal, grace period, then kill), and writes `stall.json` with the window's start and end wall times, masses, models and retry counts. The run's last accepted model, age and mass are taken from the history as for any other stop.
- **Tests before T4:** the watchdog is tested on synthetic histories (steady growth, a T1-like stall, slow growth without retries, a restart gap) and on a short dry run that stops on a tightened threshold.

## Stage B: trial T4 (unscored)

- **Setting:** T1 (`max_number_retries = -1`, everything else as frozen) plus `tau_factor = 100`, from the relaxed seed. Atmosphere relation as now (to be confirmed in A2 step 3).
- **Run:** `c_slow_t4` on the slow table to 20 M☉ under `trial.sh`'s outside 24 h clock. The online state is computed internally, the classifier stop is disabled, and classifier outputs are neither inspected nor used for selection.
- **Gate:** `trial.py`'s gate unchanged: terminal at 20 M☉ within 24 h (not "not computed", not wall-censored), finite, delivered mass to 1e-6, no edge crossings, the frozen maximum per-step energy ratio at most 1e-3, central H-1 closure where evaluable. Getting past 4.7 M☉ alone is not a pass. `trial.py` would additionally report `tau_factor` and the relaxed seed's hash; that changes reporting only.
- **Exits:** a "not computed" stop, a stall stop, a 24 h timeout, or any failed check ends the sequence. A stall stop fails the gate like a timeout. S08 records it and comes back to Peter.

## Stage C: reference run `c_ref_t4` (only if T4 passes)

S06's `f0` (cold, 4.41 × 10⁻³ M☉/yr, to 100 M☉) rerun from the relaxed seed with the T4 setting, as a regression check.

- **Pass:** reaches 100 M☉; `cno_over_pp`, `share_0.5` and `fuel_1e-3` all finite and each within 0.70% of f0's recorded 77.16, 80.84 and 81.51 M☉; bookkeeping passes (amendment 3).
- **Reported even on a pass:** paired differences from f0 in R, L and thermal time at fixed masses (8, 10, 12, 15, 20, 25, 30, 40 M☉ and at the three marks), with matched definitions.
- **Meaning:** a pass shows limited agreement at the fiducial rate. High-rate accuracy, equivalence of the boundaries and hot qualification stay separate questions.
- **Exits:** a missing mark, a stop below 100 M☉ (a stall stop included), a timeout or a mark outside 0.70% ends the sequence and comes back to Peter.

## Stage D: `c_slow` attempt 3 (only if T4 and `c_ref_t4` pass)

A fresh scored `c_slow` from the relaxed seed with the T4 setting, under `scored.sh`'s cumulative 72 h clock. Disposition by its frozen verdict:

- **"Not computed" below 100 M☉:** cold feasibility fails; nothing else runs; back to Peter. A stall stop (pace rule with rising retries) is recorded under this verdict, as a solver stall, which the frozen verdict already names, with `stall.json` cited as its evidence.
- **72 h deadline below 100 M☉:** recorded "deadline-limited at 72 h", distinct from "not computed"; cold feasibility is not established; nothing else runs; back to Peter.
- **Reaches 100 M☉, or a follow-through stop (all nine pairs confirmed) at any mass:** cold feasibility passes; `h_qual` and the rest follow in the plan order with the same setting. `h_qual` stays mandatory before any hot history.
- **Any verdict:** recorded beside attempts 1 and 2, with the selected setting and every failure from this sequence.

## What results would depend on

Every result from this sequence would be conditional on the relaxed seed, the atmosphere relation and the fitting depth. That covers cold accretion (the surface state new gas takes), the hot boundary's energy normalisation and the onset clock.

- **Radius:** the extras use the outer model radius r(1) in three places: the 10 AU flag, the hot boundary's G M Ṁ / R heating, and the thermal time G M² / (R L) in the persistence clock. With a deeper boundary r(1) is the fitting radius, not the photosphere. The frozen r(1) flag is kept and labelled as the fitting radius. A consistently defined photospheric radius and its 10 AU crossing would be reported separately where MESA provides one; otherwise that comparison is marked unknown. A fitting radius below 10 AU does not show the photosphere is.
- **L(1):** keeps its definition; its value and the surface state can change.
- **h_qual:** before interpreting it, identify which radius enters S06's OP03 windows (`radius_rsun` in `open-windows.json`) and check that it is comparable with a deeper boundary.

## For Dots

Draft 2 takes all seven of Dots' findings: event-to-profile matching and an indeterminate branch (1); the exact target, strict inequality and a specified reconstruction, with 100 as the only value (2); the radius dependence and labelling (3); a separate relaxation job that keeps the clock and the ledger (4); the corrected blindness wording and the unchanged gate (5); the reference as a regression check with paired R, L and thermal-time differences (6); a declared new exploratory decision with exits for every outcome, and no odds (7).

Draft 3 adds the stall stop. Most useful to check: whether a stall stop in stage D can honestly be recorded as "not computed by this engine" under the frozen verdict's "solver stall", or needs its own label; whether the retry condition is enough to keep a merely slow run out of that verdict; and whether 0.2 M☉ in 2 hours is set well.
