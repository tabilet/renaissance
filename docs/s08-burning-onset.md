# S08: Hydrogen-burning onset on computed inflow histories

**Status: draft for review, 2026-12-12.**

**Question.** On M20's computed inflow histories, when does sustained central hydrogen burning start?

**Answer: not computed by this engine.** S08 gives no onset mass or time for any history. On the slowest selected history, M20's `warmer_incoming_gas` (a mean 0.094 M☉/yr over the sink's first 100 M☉), the star with the cold boundary ended "not computed" at 3.953 M☉, 24.5 years after sink creation, when MESA hit its retry limit. Under the frozen plan a cold-feasibility failure stops every other run, so the middle and fast histories, the convergence and sensitivity pairs and the hot-boundary qualification were never run. Two unscored numerical trials agreed by Peter (amendments 2 to 4) carried the same history only to 4.69 and 4.67 M☉ before their 24-hour limits, with time steps about 60 times shorter than before the stall. This is a statement about this engine and setup at these rates. It says nothing about when such stars start burning hydrogen, which the literature puts far above 100 M☉ at rates like these.

Reproduction steps, hashes and every frozen choice are in the [experiment README](../experiments/s08/README.md), the [plan](../experiments/s08/plan.json) (sha256 0016fdec…) and its [amendments](../experiments/s08/plan-amendments.json). The run record is [record.json](../experiments/s08/record.json). Results here are measured by S08's code on yixin unless marked imposed or literature.

## What was set up

- **Engine:** MESA r26.04.1 with S06's controls and S06's `run_star_extras.f90`, extended for tabulated inflow, a hot boundary and S08's stops. The seed is S05's 1 M☉ model, as in S06.
- **Supply (imposed):** the star gains each later gain of M20's 10 AU sink with unit efficiency and no delay, starting from 1 M☉ at sink creation. M20 supplies the mass history only, with no feedback, so every history is an upper bound on supply.
- **Histories:** three of M20's 19 seeded points, chosen by their mean rate over the sink's first 100 M☉ before any S08 outcome: `warmer_incoming_gas` (slow, 0.094 M☉/yr), `base_acting` (middle, 0.469) and `base` (fast, 5.83), plus `base` at N = 3,072. These rates are 16 to 4,000 times S06's fiducial 4.41 × 10⁻³ M☉/yr, so every history lies outside every window S06 validated.
- **Boundaries:** cold (accreted gas takes the surface state) on every history; hot (G M Ṁ / R deposited in the outer 1% of the mass) only after one qualification run, `h_qual`, at S06's fiducial rate.
- **Verdict rules (frozen):** S02's sustained-burning criterion, unchanged. A solver stall, nonconvergence or the retry limit is recorded as "not computed by this engine" at the last accepted mass and time, and is not retuned. `c_slow` runs first; if it ends "not computed" before 100 M☉, nothing else runs and the result goes back to Peter.

## Runs

| Run | Scored | Code | End | Last accepted model | Age after sink creation (yr) | Mass (M☉) | Retries |
|---|---|---|---|---|---|---|---|
| `c_slow` attempt 1 | yes | 6d46bae | retry limit, "not computed" | 4,446 | 24.478 | 3.9530 | 301 of 300 |
| T1 (`c_slow_t1`) | no | 7ef2a35 | 24 h outside clock (exit 124) | 80,725 | 30.19 | 4.694 | 7,752 |
| T3 (`c_slow_t3`) | no | 7648bfd | 24 h outside clock (exit 124) | 81,488 | 30.00 | 4.670 | 7,787 |

- **`c_slow` attempt 1** passed S08's run checks: delivered mass matched the history to 6.8 × 10⁻¹⁴, no step crossed a row edge, and the online and offline classifiers agreed. No sensitivity pair had confirmed an episode, so all nine are right-censored at the numerical stop.
- **Trials (amendment 2):** T1 turns off MESA's run-total retry stop and nothing else. It matched attempt 1 exactly through model 4,445. T3 adds smaller mass steps (2.5 × 10⁻⁴, hard 5 × 10⁻⁴) and MESA's implicit MLT++ (`use_superad_reduction`, `Pextra_factor` 2). T2 was skipped by amendment 4 once T1's steps were seen to be set by solver failures, not by the mass-step limit. Both trials passed the mass, finiteness and edge checks and failed the trial gate: neither reached 20 M☉, and both failed the per-step energy check (0.0284 and 0.0171 against 10⁻³). Central H-1 was never above the closure check's floor.
- **Not run:** `c_mid`, `c_fast`, `c_fast3072`, `c_mid_mesh`, `c_mid_dt` and `h_qual` (cold-feasibility gate); `h_slow`, `h_mid` and `h_fast` (need `h_qual`); `c_ref` and `c_slow` attempt 2 (need a passing trial). No spare was used.

Because nothing beyond `c_slow` ran, S06's onset uncertainty U and the N = 3,072 inflow-resolution shift are unavailable, and the hot boundary is not qualified. S08 reports the cold boundary only, as the specification allows.

## Where the solver fails

The read-only diagnosis (amendment 2, stage A) and the trials' logs give clues to the failure, not proof of its cause.

- **Where:** all 300 of attempt 1's retries fall between 3.5 and 3.95 M☉, after 1,500 retry-free models. Both trials start retrying at 3.935 M☉.
- **What:** attempt 1's last retries are Newton iterates outside MESA's temperature limits, in zones 73 and 100 of 593 (counted from the surface), which sat at log T 3.87 and 3.96 in the last saved profile at model 4,400. T1's retries later are log T above the solver's allowed maximum in cells 104 and 119. The star is far below the Eddington limit (L / L_Edd,es = 0.0029).
- **Cost:** past 3.95 M☉, T1's steps shrank from about 5.5 × 10⁻³ to about 8.8 × 10⁻⁵ yr per model, and it gained about 0.04 M☉ an hour on yixin. At that pace 20 M☉ would take about 16 days, so a longer clock or faster host would not have rescued the trial. T3's envelope controls left the stall's place and pace unchanged.

## Energy check

Peter chose a read-only check before recording the result ([energy.py](../experiments/s08/energy.py), 0e52d2d, run on yixin 2026-12-12). It compares each step's energy error with the star's light over that step.

- The ratio first passes 10⁻⁴ and 10⁻³ within 20 models of the first retry, at 3.935 M☉, in both trials.
- The error per step grows smoothly with mass, from about 10³⁴ erg at 1 M☉ to 3 × 10³⁵ at 3.5 M☉ and 5 × 10³⁵ at 4.5 M☉, with no jump at the stall.
- The light per step falls about 500-fold in the stall, from about 7 × 10⁴¹ erg to about 1.3 × 10³⁹, and to about 2 × 10³⁷ at the worst steps (about 5 × 10⁻⁷ yr).

So the energy failure follows from the tiny steps rather than marking a new error, and nothing points at the mass-delivery code. The cold runs deposit no heat. Summed over the stall, the error is roughly 10⁻⁴ of the light given off (an estimate, not computed by `energy.py`). The plan's check is per step and stays as frozen; no result is rescored. A per-step ratio is a weak test once the solver forces tiny steps, which a later plan could address.

## What this does and does not show

- **Shown:** this engine, with S06's controls, S05's 1 M☉ seed and the cold boundary, cannot follow M20's slowest selected history past about 4.7 M☉ in a practical time. The two tried changes (no retry cap; smaller mass steps with MLT++) did not move the stall.
- **Not shown:** anything about real protostars at these rates, about the hot boundary, or about the faster histories.
- **Not tried (no decision taken):** other routes would each need a new plan decision by Peter. Examples are a different outer boundary or atmosphere treatment, a seed closer to M20's, a different stellar code, or a different supply scenario. None is recommended here.
- **Literature (comparison only):** at 3 × 10⁻² M☉/yr, onset is reported near 200 M☉; at 0.1 to 0.3 M☉/yr, none by 10³ M☉ (`docs/literature/notes/burning_onset_criteria.md`). S08's slow history, at a mean 0.094 M☉/yr, sits at the low end of that second range.

## Limits

1D, no rotation, no feedback on the inflow, the imposed no-feedback supply, a 1 M☉ seed instead of M20's 0.009 to 0.065 M☉ seeds, no deuterium, one engine and one host. M20's early inflow is not converged at N = 2,048 (M20 report). Protostars and sustained hydrogen-burning stars stay distinct claims; S08 reaches neither verdict.
