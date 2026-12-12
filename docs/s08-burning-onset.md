# S08: Hydrogen-burning onset on computed inflow histories

**Status: final (draft 4), 2026-12-12; S08 closed by Peter the same day with no T4 amendment. Applies Dots' closure review of draft 3 (c81923f). Dots re-checked and accepted the two corrections in the STG-07 stage review (c591d23). Draft 3 added amendment 5, which stopped at its read-only location check; draft 2 answered Dots' review of draft 1.**

**Question.** On M20's computed inflow histories, when does sustained central hydrogen burning start?

**Answer: not computed by this engine.** S08 gives no onset mass or time for any history. The sole scored attempt, cold `c_slow` on M20's `warmer_incoming_gas` history (a mean 0.094 M☉/yr over the sink's first 100 M☉), stopped at MESA's retry limit; its stop line, written for attempted model 4,446, gives 3.953 M☉ and 24.478 yr after sink creation, and its last accepted model is 4,445. Its verdict is "not computed by this engine." None of the nine classifier pairs had confirmed by that stop. The other nine nominal runs were never started, because the frozen plan stops every other run when this cold-feasibility run fails before 100 M☉; that includes the hot-boundary qualification. Two unscored feasibility trials agreed by Peter (amendments 2 to 4) began to crawl near 3.935 M☉ and timed out short of their 20 M☉ target, at 4.694 and 4.670 M☉ after 24 hours; they do not extend the scored track. A later trial with a deeper outer boundary (amendment 5) stopped at its read-only location check, so no run was started under it. This is a statement about this calculation with these settings, not about when such stars start burning hydrogen.

Reproduction steps, hashes and every frozen choice are in the [experiment README](../experiments/s08/README.md), the [plan](../experiments/s08/plan.json) (sha256 0016fdec…) and its [amendments](../experiments/s08/plan-amendments.json). The run record is [record.json](../experiments/s08/record.json). Results here are measured by S08's code on yixin unless marked imposed or literature.

## What was set up

- **Engine:** MESA r26.04.1 with S06's controls and S06's `run_star_extras.f90`, extended for tabulated inflow, a hot boundary and S08's stops. The seed is S05's 1 M☉ model, as in S06.
- **Supply (imposed):** the star gains each later gain of M20's 10 AU sink with unit efficiency and no delay, starting from 1 M☉ at sink creation. M20 supplies the mass history only, with no feedback, so every history is an upper bound on supply.
- **Histories:** three purposefully selected M20 points, chosen by their mean rate over the sink's first 100 M☉ before any S08 outcome: `warmer_incoming_gas` (slow, 0.094 M☉/yr), `base_acting` (middle, 0.469) and `base` (fast, 5.83), plus `base` at N = 3,072. These means are about 21, 106 and 1,322 times S06's fiducial 4.41 × 10⁻³ M☉/yr; M20's rates over the first 100 M☉ span 0.07 to 19 M☉/yr, 16 to 4,000 times it. Every history lies outside every window S06 validated. The slow point's seed depends on M20's opacity waiver, and it has no resolution pair of its own.
- **Boundaries:** cold (accreted gas takes the surface state; MESA's accretion energy term still applies) on every history; hot (G M Ṁ / R deposited in the outer 1% of the mass) only after one qualification run, `h_qual`, at S06's fiducial rate.
- **Verdict rules (frozen):** S02's sustained-burning criterion, unchanged. A solver stall, nonconvergence or the retry limit is recorded as "not computed by this engine" at the last accepted mass and time, and is not retuned. `c_slow` runs first; if it ends "not computed" before 100 M☉, nothing else runs and the result goes back to Peter.

## Runs

| Run | Scored | Code | End | Model at end | Age after sink creation (yr) | Mass (M☉) | Retries |
|---|---|---|---|---|---|---|---|
| `c_slow` attempt 1 | yes | 6d46bae | retry limit, "not computed" | 4,446 (attempted; last accepted 4,445) | 24.478 (stop line) | 3.9530 (stop line) | 301 of 300 |
| T1 (`c_slow_t1`) | no | 7ef2a35 | 24 h outside clock (exit 124) | 80,725 | 30.19 | 4.694 | 7,752 |
| T3 (`c_slow_t3`) | no | 7648bfd | 24 h outside clock (exit 124) | 81,488 | 30.00 | 4.670 | 7,787 |

- **Model numbers:** for `c_slow`, 4,446 is the model on the stop line, the one MESA was attempting when it gave up; its retained history ends at model 4,445. The stop line's age and mass were written after that failed attempt, and row 4,445's age and mass were not read for this report. For the trials, the model is the last one reached at the clock.
- **`c_slow` attempt 1** passed S08's run checks: delivered mass matched the history to 6.8 × 10⁻¹⁴, no step crossed a row edge, and the online and offline classifiers agreed. No sensitivity pair had confirmed an episode, so all nine are right-censored at the numerical stop. That describes the accepted models only; it sets no lower limit on ignition.
- **Trials (amendment 2):** T1 turns off MESA's run-total retry stop and nothing else. It matched attempt 1 exactly through model 4,445. T3 adds smaller mass steps (2.5 × 10⁻⁴, hard 5 × 10⁻⁴), `use_superad_reduction` (MESA's implicit MLT++) and `Pextra_factor` 2. Whether the reduction was active was not checked. T2 was skipped by amendment 4 once T1's steps were seen to be set by solver failures, not by the mass-step limit. Both trials passed the mass, finiteness and edge checks and failed the trial gate: neither reached 20 M☉, and each failed the frozen maximum per-step energy ratio (0.0284 and 0.0171 against 10⁻³). Central H-1 closure was unevaluated: the cumulative nuclear H-1 change never passed the check's 10⁻⁹ M☉ floor.
- **Not run:** `c_mid`, `c_fast`, `c_fast3072`, `c_mid_mesh`, `c_mid_dt` and `h_qual` (cold-feasibility gate); `h_slow`, `h_mid` and `h_fast` (need `h_qual`); `c_ref` and `c_slow` attempt 2 (need a passing trial). No spare was used. Unrun histories count as unrun, not as negative results.

The specification's onset masses, times and uncertainty are not delivered. With one numerical-stop verdict and zero onsets, S06's uncertainty U and the N = 3,072 inflow-resolution shift are unavailable. The hot boundary is blocked and unassessed: `h_qual` did not run, so it neither passed nor failed. S08 reports the cold boundary only, as the specification allows. The plan's fiducial reference, S06's existing `f0` track classified through S08's reader, needs no new stellar run but was not done; it is deferred, because with no S08 onset there is nothing to compare it with, and it needs a read-only pass over `f0`'s history on yixin.

## Where the solver fails

The read-only diagnosis (amendment 2, stage A) and the trials' logs give clues to the failure, not proof of its cause.

- **Where:** in attempt 1's retained history, all 300 retries counted there fall between 3.5 and 3.95 M☉, after about 1,500 retry-free models; the stop line records 301. Both trials start retrying at 3.935 M☉.
- **What:** attempt 1's last retries are Newton iterates outside MESA's temperature limits, in zones 73 and 100 of 593 (counted from the surface), where the same zone indices had log T 3.87 and 3.96 in the last saved profile, at model 4,400. No correspondence between those indices and the cells of the later retries was established. T1's later retries are log T above the solver's allowed maximum in cells 104 and 119. The global electron-scattering Eddington ratio is 0.0029.
- **Cost:** past 3.95 M☉, T1's steps shrank from about 5.5 × 10⁻³ to about 8.8 × 10⁻⁵ yr per model, and it gained about 0.04 M☉ an hour on yixin. If that pace persisted, the remaining 15.3 M☉ to 20 M☉ would take about 383 hours, so the 24 h target was out of reach. A longer clock or faster host could change progress, but the energy ratio already exceeded would still fail the same trial. With the T3 settings enabled, retries began near the same mass and progress after 24 hours was similar.

## Energy check

Peter chose a read-only check before recording the result ([energy.py](../experiments/s08/energy.py), 0e52d2d, run on yixin 2026-12-12). It compares each step's energy error with the star's light over that step.

- **Observed:** in both trials the ratio first passes 10⁻⁴ and 10⁻³ within 20 models of the first retry, at 3.935 M☉. In 0.25 M☉ bins, the median absolute error per step rises smoothly with mass, from about 10³⁴ erg at 1 M☉ to 3 × 10³⁵ at 3.5 M☉ and 5 × 10³⁵ at 4.5 M☉. The typical light per step falls about 500-fold in the stall, from about 7 × 10⁴¹ erg to about 1.3 × 10³⁹, and is about 2 × 10³⁷ erg at the worst steps (about 5 × 10⁻⁷ yr). T3 crossed 10⁻² much earlier (model 5,242 at 3.95 M☉) than T1 (model 72,063 at 4.65 M☉), though its final maximum is lower.
- **Reading:** the observed rise is consistent with much smaller radiated energy per step. At the extreme scales, 5 × 10³⁵ / 2 × 10³⁷ ≈ 0.025, similar in size to the trials' maxima, though these are illustrative scales from different summaries. Smooth medians cannot exclude individual excursions, and they do not establish the solver's cause. The mass-delivery and edge checks constrain the imposed mass history; the cold runs deposit no imposed heat, but MESA's accretion energy term remains, and these data do not isolate every energy source.

The plan's check is the maximum per-step ratio and stays as frozen; no result is rescored. In this regime that check is sensitive to the time step, which a later plan could address.

## Amendment 5: a deeper boundary, stopped at its location check

Peter asked whether S08 could still give a computed result. Amendment 5 (recorded 2026-12-12 after four Dots reviews) proposed one trial value, MESA's `tau_factor = 100`, which moves the outer boundary to an optical depth of 200/3. A read-only check (stage A2) came first: every retry event in attempt 1 (zones 73 and 100) and in T1 (zones 104 and 119) had to lie strictly outside the new boundary, and any event it could not place would stop the sequence.

- **Facts checked in MESA r26.04.1's source:** the model number on a retry line is the model being attempted; the zone index belongs to that attempt's new grid, because MESA regrids once per step and does not restore the old grid on a retry; optical depth is defined at each zone's outer face; the default atmosphere's base depth is 2/3.
- **Result** ([depth.py](../experiments/s08/depth.py), run by Peter on yixin, 40 tests passing there): attempt 1 has five listed events (two in zone 73, three in zone 100). Four would need a replay, because the saved profiles hold neither optical depth nor opacity. The fifth, in zone 100 at model 4,446, cannot be placed at all: its zone index belongs to that attempted model's new grid, MESA never accepted the model, so there is no accepted grid to map back to model 4,445, and the permitted replay cannot supply an accepted original grid for this event. Under the amendment's rule, one such event stops A2; the rule alone settles it. No depth was measured for this event. T1 would also have needed a replay of about 80,000 models, which by estimate exceeds the 2 h the amendment allowed.
- **What follows:** T4, its relaxed seed, the reference rerun and `c_slow` attempt 3 were not run, and no replay was run. The sequence is closed, and no other boundary depth follows from it. This says nothing about whether a deeper boundary would help; it was not tested.

## What this does and does not show

- **Shown:** the scored cold calculation on the slow history stopped at MESA's retry limit, at 3.953 M☉ by its stop line (attempted model 4,446; last accepted 4,445). In unscored trials with the tested settings (no retry cap; smaller mass steps with T3's envelope controls enabled), the calculation did not get past about 4.7 M☉ in 24 hours.
- **Not shown:** anything about real protostars at these rates, about the hot boundary, about the middle and fast histories, about boundary dependence or about any onset trend.
- **Not tried (no decision taken):** other routes would each need a new plan decision by Peter. Examples are a different outer boundary or atmosphere treatment (amendment 5's single value stopped before any run), a seed closer to M20's, a different stellar code, or a different supply scenario. None is recommended or ranked here.
- **Literature (comparison only):** at a constant 3 × 10⁻² M☉/yr, onset is reported near 200 M☉; at constant 0.1 to 0.3 M☉/yr, none by 10³ M☉ (`docs/literature/notes/burning_onset_criteria.md`). S08's slow history, at a mean 0.094 M☉/yr, sits just below that second range. Constant-rate results cannot locate onset on a varying history like this one.

## In the paper

Peter chose (2026-12-12, "Keep a limits note") to keep S08 in the paper only as a short statement that burning onset was not computed with this engine ([outline, draft 3](drafts/s08-m21-paper-outline.md)).

## Limits

1D, no rotation, no feedback on the inflow, the imposed no-feedback supply with instantaneous transfer onto the chosen 1 M☉ seed instead of M20's 0.009 to 0.065 M☉ seeds, no deuterium, one engine and one host. M20's early inflow is not converged at N = 2,048 (M20 report). Protostars and sustained hydrogen-burning stars stay distinct claims; S08 reaches neither verdict.
