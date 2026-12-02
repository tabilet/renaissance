# M20: sweep cloud and host properties to a seed and inflow map

Status: row 1 (the `acting` recheck) in progress; the sweep design is frozen after it is scored.
Milestone: [milestone.md](../../tabilet/memory-bank/milestone.md), status
[status-M20.md](../../tabilet/memory-bank/status-M20.md). M19's record, which this builds on:
[report](../../docs/m19-bridge-physics.md), [README](../m19/README.md).

## Row 1: the `acting` recheck

M19 found `acting` not fit for the sweep: its N = 2,048 seed is 94% model-limited because the H⁻
free-free fit, valid only to 10,080 K, carries 1.0–1.8% of a mean in the seed, and its N = 1,024
run reached no support by the 48-hour wall limit. Peter asked (2026-12-02) for the high-temperature
treatment to be fixed and documented first, its sensitivity checked and `acting` requalified with
a resolution check, keeping M19's record and rule. The plan,
[recheck-plan.json](recheck-plan.json), was frozen before any recheck code or run, on his approval
("Freeze and run it", 10:43 UTC); its sha256 is in the status file.

- **Treatment (imposed):** above 10,080 K the H⁻ free-free term is s times M19's continued fit,
  with s = 1 central and 0 and 10 as bounds. The plan gives the physical basis: the term is
  proportional to n(H) n_e, which the model computes, so only the per-pair coefficient is
  uncertain, and no published value above 10,080 K was found.
- **Runs (cloud machine):** `acting_2048_x0`, `acting_2048_x10` (48 h limit) and `acting_3072`
  at s = 1 (72 h limit). M19's `acting_2048` is the central run, reused because M20's code at
  s = 1 reproduces it (tests below).
- **Rule:** if both bounds move the seed's mass and radius by at most 10%, H⁻ free-free above
  10,080 K stops counting under rule (d); `acting` is requalified at N ≥ 2,048 if, in addition,
  N = 3,072 agrees with 2,048 within 20% and both seeds are at most 10% model-limited.
- **The N = 1,024 stall** is read from M19's saved records only and reported separately.

Code: [opacity.py](opacity.py) (the scaled term), [collapse.py](collapse.py) (M19's Collapse with
the scale; only `opacities()` and `limitations()` differ) and [recheck.py](recheck.py) (driver and
scoring). M17 and M19 code is imported, never edited. The driver's loop is M19's `run.run`; its
checkpoint is one atomically written file that binds the run's name, spec and plan hash, and a run
that ended at a plan deadline is never resumed.

```bash
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s experiments/m20
python -m experiments.m20.recheck run acting_2048_x0 --out /mnt/project-files/m20/acting_2048_x0
python -m experiments.m20.recheck run acting_2048_x10 --out /mnt/project-files/m20/acting_2048_x10
python -m experiments.m20.recheck run acting_3072 --out /mnt/project-files/m20/acting_3072
python -m experiments.m20.recheck score --runs /mnt/project-files/m20 --write experiments/m20/recheck-score.json
```

Tests ([test_recheck.py](test_recheck.py)) check that at s = 1 the opacities, Rosseland columns,
means and labels equal M19's bit for bit on both sides of 10,080 K; that a 40-step `acting` run
matches M19's `run.run` bit for bit; that M20's code reproduces M19's recorded `acting_2048` seed
labels from its saved final state; that the bounds change only the term above 10,080 K, by the
right factor; the resume and refusal paths; and the scoring rule on synthetic records. They are
code checks, not physical evidence.
