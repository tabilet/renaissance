# S02: sustained central hydrogen burning on the quarter-rate tracks

[plan.json](plan.json) was frozen on 2026-11-26, before the classifier was applied to any track and before any control run; the commit that adds it is the freeze. It fixes the onset rule, the persistence window, the thresholds and their sensitivity grid, the sampling rule, the published marks and three negative controls. It also maps each acceptance line of the [specification](../../tabilet/memory-bank/stellar-milestones.md#s02---define-and-verify-sustained-central-hydrogen-burning) to a check. The tracks are S06's `q0`, `q_mesh` and `q_dt` (quarter rate, cold boundary). They are not blind: S06's onset marks were known.

## Classifier

[classify.py](classify.py) uses only the standard library and the S06 history reader:

```bash
python3 experiments/s02/classify.py ~/mesa-runs/s06/q0
```

On each saved row:

- **share** is L_H / L_intrinsic.
- **gamma** is hydrogen-burning power per unit mass in the central 0.1 M☉, divided by the star's average.
- **fuel** is the fraction of central H-1 used since the first row.

An episode is a run of rows with share ≥ 0.8 and gamma ≥ 1. It is sustained once it has lasted one thermal time (∫ dt / t_KH) and fuel ≥ 10⁻³. Otherwise it is transient, or deadline-limited if it lasts to the end of the track. A missing column gives model-limited, a proxy only. A sustained episode is also qualified model-limited when S06's bookkeeping checks fail before confirmation, and sampling-limited when its rows are too few or too far apart. Nine share and window pairs are reported beside the baseline.

The published marks are computed at all masses, with S06's 20 M☉-floored marks printed beside them. They are share 0.8 and stays (Hosokawa & Omukai 2009b), L_nuc = L (Ohkubo et al. 2009), two fuel marks (Sharda et al. 2025; Nandal et al. 2025), CNO over pp, t_KH = t_acc, and a radius-turning proxy for joining.

[test_s02.py](test_s02.py) checks the rule on invented tracks with known answers: sustained, transient, deadline-limited, shell-only, deuterium-like, missing columns, a bookkeeping failure and sparse sampling.

## Negative controls

Inputs are in [mesa/](mesa/). They use S06's `run.f90`, `run_star_extras.f90` (`30a57078…`) and seed inlists unchanged. [setup.sh](mesa/setup.sh) is S06's recipe with two additions. It can start from a saved model (`start.mod`), and it appends `center h2` and `center he3` to the history. Each control inlist differs from S06's `inlist_q0` only as the plan says:

- **`cA`, hot contracting.** Starts from `q0`'s 16 M☉ checkpoint (`5b990679…`) with no accretion. It stops when centre H-1 reaches 0.7529247, which is 10⁻⁴ of 0.753 below the checkpoint's 0.7530000.
- **`cB`, accretion-luminous.** Starts from S06's seed and accretes at 10⁻² M☉/yr to 10 M☉.
- **`cC`, deuterium transient.** Starts from S06's deuterium seed with no accretion. It stops at 5 × 10⁶ yr.

```bash
# on yixin, from ~/mesa-runs/s02
bash input/setup.sh ~/mesa-runs/s06/input $PWD/input $PWD/cA cA ~/mesa-runs/s06/q0/LOGS/checkpoint_16msun.mod
bash input/setup.sh ~/mesa-runs/s06/input $PWD/input $PWD/cB cB inlist_seed
bash input/setup.sh ~/mesa-runs/s06/input $PWD/input $PWD/cC cC inlist_seed_deut
bash input/launch.sh $PWD/cA   # and cB, cC; at most three at once
```

## Control results

Each control was one attempt on `yixin`, launched 2026-11-26 09:40 UTC, and each reached its designed phase. The copies in `~/mesa-runs/s02/<run>/` match `yixin` by SHA-256. The start models are those the plan names: `cA` `5b990679…`, `cB` `bc15c08f…` (S06's seed), `cC` `8280ebd8…` (the same deuterium seed as S06's `q_deut`). Full hashes and verdicts are in [control-results.json](control-results.json).

| Control | Stop | Rows | Baseline verdict | Grid (9 pairs) | What it exercised |
|---|---|---|---|---|---|
| `cA` hot contracting | centre H-1 limit, 43,000 yr after the checkpoint | 316 | none | none at all 9 | hydrogen power never above 5.2% of L; 9.7 × 10⁻⁵ of central H-1 used |
| `cB` accretion-luminous | 10 M☉ at 900 yr | 2,125 | none | none at all 9 | GM Ṁ / R up to 954 L_intrinsic and the accretion term up to 10.6 L_intrinsic; no hydrogen power |
| `cC` deuterium | 5 × 10⁶ yr | 788 | transient | transient at share 0.5 and 0.8, none at 0.9 | centre D from 3 × 10⁻⁵ to 10⁻¹⁷; share up to 0.83 |

**All three pass:** none is called sustained at any of the nine pairs. No published mark fires on any control, because "share 0.8 and stays" needs the share to stay above 0.8 to the end of the track.

In `cC` the share is at or above 0.8 from 65,400 to 93,700 yr. That is 8 saved rows and 0.09 of a thermal time (t_KH ≈ 3.3 × 10⁵ yr). It used 2.0 × 10⁻⁵ of the central H-1, so both the window and the fuel threshold reject it. Those rows are about 4,000 yr apart, which would fail the sampling rule for a sustained episode. This one ends well short of a thermal time, so its tag does not depend on that.
