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
