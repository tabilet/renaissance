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

## Results

Applied on 2026-11-26 after both new runs ended; output in [results.json](results.json). The four S06 histories match S06's recorded hashes (`q0` `4dd957d2`, `q_mesh` `1de9fa55`, `q_dt` `2f40aa97`, `trial2` `07498ab0`). `plan.json`, `compare.py`, the S02 classifier and S06's `score.py` are unchanged since the freeze (`4d9b5bb`).

**Runs.** `b_mesh` and `b_dt` were one attempt each on `yixin`, launched 15:11 UTC and both stopped at 100 M☉ (`star_mass_max_limit`). `b_mesh` ran 10,559 models with 43 retries; `b_dt` ran 21,454 models with 18 retries. Both rebuilt the seed with hash `bc15c08f…`, as `trial2`. Copies in `~/mesa-runs/s03/` match `yixin` by SHA-256; history hashes start `002f163a` (`b_mesh`) and `d1fc4be0` (`b_dt`).

| Run | Delivered mass, worst row (M☉) | Largest energy error / L dt | Qualified | Onset (M☉) | Onset age (yr) | Confirmed (M☉) |
|---|---|---|---|---|---|---|
| `q0` | 1.2 × 10⁻¹³ | 3.3 × 10⁻⁵ | yes | 42.509 | 37,650 | 89.12 |
| `q_mesh` | 2.0 × 10⁻¹³ | 1.2 × 10⁻⁴ | yes | 42.491 | 37,633 | 89.10 |
| `q_dt` | 1.8 × 10⁻¹¹ | 1.2 × 10⁻⁵ | yes | 42.492 | 37,635 | 89.23 |
| `b0` (`trial2`) | 3.2 × 10⁻¹³ | 1.2 × 10⁻⁶ | yes | 43.814 | 38,253 | 88.45 |
| `b_mesh` | 6.4 × 10⁻¹³ | 3.1 × 10⁻⁵ | yes | 43.814 | 38,251 | 88.42 |
| `b_dt` | 1.3 × 10⁻¹¹ | 2.5 × 10⁻² | **no** (energy, from 83.5 M☉) | not reported | not reported | not reported |

**Verdict: null, qualified "bursty numerical shift not measured: `b_dt`".**

- Δ = onset(`b0`) − onset(`q0`) = **+1.31 M☉ (3.1%)**, +603 yr.
- U = 8.50 M☉ (20%; 3 n = 0.054 M☉ from n = 0.018 M☉, the `q_mesh` shift). Without `b_dt`, n uses `q_mesh`, `q_dt` and `b_mesh`; the `b_mesh` shift is 0.0004 M☉.
- D = 41.33–44.04 M☉, 6.4%; D_plan 7.94–59.01 M☉, 120%.
- Δ lies below both `U` and `D`.

`b_dt`'s per-step energy error first exceeds 10⁻³ at model 18,249, 83.5 M☉. That is after its onset but before its confirmation at 88.0 M☉, so the plan's bookkeeping rule disqualifies the run. The specification reports onset only for qualified cases, so its onset is not reported here; `compare.py`'s raw output in results.json still prints it.

**Where the 1.31 M☉ comes from.** On `b0` the share first reaches 0.8 at 37,643 yr, 643 yr into a quiet phase. That is 6 yr before `q0`'s onset age and at 42.81 M☉, since the bursty star leads in mass inside each period. The next burst begins at 38,000 yr and pulls the share to 0.79 by 38,028 yr. That ends the episode as a transient (no tolerance, as S02 froze it). The share recovers to 0.8 at the end of that burst (38,253 yr), and the sustained episode starts there. The delay is the length of one burst, and the mass difference is mostly the mass delivered in that burst. The share's minimum during each burst rises from 0.29 (period 37) to 0.71, 0.87 and 0.88 (periods 38–40).

This reading is the executor's, after the verdict, and does not change it.

**Other figures (information, not verdict).**

- Grid onsets on `b0` (`q0`):
  - share 0.5: 42.73 (41.99) M☉;
  - share 0.8: 43.81 (42.51) M☉;
  - share 0.9: 48.22 (42.71) M☉, +5.5 M☉ or 13%. That is above `D` but below `U`. Every burst through period 42 pulls the share below 0.9, so there are five transients first, and the sustained episode starts at the end of period 42's burst (42,252 yr).
- Every pair at two thermal times is deadline-limited on both tracks.
- Published marks `b0` − `q0` (M☉):

  | share 0.8 stays | L_nuc = L | fuel relative | fuel absolute | CNO over pp | t_KH = t_acc | radius turn |
  |---|---|---|---|---|---|---|
  | +1.32 | −0.01 | +0.90 | +0.88 | +0.38 | −0.37 | −0.68 |

- At equal times, every 5,000 yr at a period end, where the masses are equal:
  - At 5,000 yr (6.5 M☉) the bursty star is 18% larger, has 41% more L_intrinsic and a log T_c 0.06 dex lower.
  - From 10,000 yr on it is 1–5% smaller and has 6–31% less L_intrinsic, the gap shrinking with mass.
  - Its log T_c is lower by at most 0.03 dex, and by 0.003 dex or less from 40,000 yr.
  - Centre H-1 agrees within 5 × 10⁻⁵ at every such time.
- Bursts: up to period 5 (6.5 M☉) the largest radius in a burst is within 0.5% of the radius at the period's start. From period 6 (7.6 M☉) it is 1.2–1.9 times that radius: the largest ratio is 1.9 at 7.6 M☉ (54 R☉), and it is 1.3 near onset (4.8 R☉). The run never stalls near the Eddington limit, as S06's first trial did.
