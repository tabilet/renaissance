# S03: bursty versus smooth accretion at the quarter rate

[plan.json](plan.json) was frozen on 2026-11-26, before the S02 classifier was applied to any bursty track and before the two new runs; the commit that adds it is the freeze. It fixes the pair, the matching interval, the burst statement, the onset measure, `U`, the definitional spread `D` and the verdict rule. It also maps each acceptance line of the [specification](../../tabilet/memory-bank/stellar-milestones.md#s03---test-dependence-on-the-accretion-history) to a check.

**Not blind.** The bursty baseline is S06's unscored second trial, `trial2`. Its S06 marks were printed on 2026-11-24: share 0.9 at 42.84 M☉ and fuel 10⁻³ at 43.81 M☉, against `q0`'s 42.69 and 42.91. Those differences, 0.4% and 2.1% of the onset, were known when the plan was written.

## The pair

| | Smooth | Bursty |
|---|---|---|
| Baseline | S06 `q0` | S06 `trial2` (`b0`) |
| Finer mesh (`mesh_delta_coeff` 0.5) | S06 `q_mesh` | `b_mesh` (new) |
| Timestep cap 5 yr | S06 `q_dt` | `b_dt` (new) |
| Accretion | 1.1025 × 10⁻³ M☉/yr | 3.675 × 10⁻³ for 250 yr, then 2.45 × 10⁻⁴ for 750 yr, every 1,000 yr, burst first |

The two histories deliver equal mass at every period end (1.1025 M☉ per 1,000 yr). Between period ends the bursty star leads by at most 0.643 M☉. About 37 matching times fall before onset. `trial2` differs from `q0` only in the four burst controls and the retry count (300 against 150). The same seed, extras (`30a57078…`), `run.f90`, history columns and MESA build recipe are used throughout. No burst exceeds the rates S07 cites for bloating of cold-accreting stars (about 4 × 10⁻³ M☉/yr and above): the burst is 0.92 of 4 × 10⁻³.

## Comparison

[compare.py](compare.py) uses only the standard library, the S02 classifier (unchanged since its freeze) and S06's history reader and bookkeeping:

```bash
S06=~/mesa-runs/s06 S03=~/mesa-runs/s03
python3 experiments/s03/compare.py --smooth $S06/q0 $S06/q_mesh $S06/q_dt --bursty $S06/trial2 $S03/b_mesh $S03/b_dt
```

- **Onset:** the S02 baseline onset (share 0.8, one thermal time), as a mass and an age.
- **Difference:** Δ = onset(`b0`) − onset(`q0`).
- **`U`** = max(0.2 × onset(`q0`), 3 × n). The numerical shift n is the largest onset shift of a mesh or timestep variant from its own baseline, over both histories.
- **`D`:** S02's onset-type reading of the definitional spread on `q0`, 6.4% in S02's results. S02's plan reading (120%) is reported beside it.
- **Verdict:** a difference only if |Δ| exceeds both `U` and `D` and every run qualifies. Otherwise it is a null. If either baseline has no sustained episode, the verdicts are the result.

Each run is qualified by its delivered mass (within 10⁻⁶ M☉ of its plan on every row) and S06's energy and central hydrogen checks. [test_s03.py](test_s03.py) checks the matching, the verdict rule, `U`, `D` and the summaries on invented tracks with known answers.

## New runs

Inputs are in [mesa/](mesa/): `inlist_b_mesh` and `inlist_b_dt` are S06's `inlist_trial2` with only the changes in the table. They are built with S06's [setup.sh](../s06/mesa/setup.sh) from an input directory that holds S06's `mesa/` files and these two inlists:

```bash
# on yixin, from ~/mesa-runs/s03
mkdir input && cp ~/mesa-runs/s06/input/* input/ && cp <repo>/experiments/s03/mesa/inlist_b_* input/
bash input/setup.sh $PWD/input $PWD/b_mesh b_mesh
bash input/setup.sh $PWD/input $PWD/b_dt b_dt
bash input/launch.sh $PWD/b_mesh   # and b_dt; at most three runs at once
```
