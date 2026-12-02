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
python -m experiments.m20.checks score --runs /mnt/project-files/m20 --write experiments/m20/recheck-score.json   # amendment 1
```

Tests ([test_recheck.py](test_recheck.py)) check that at s = 1 the opacities, Rosseland columns,
means and labels equal M19's bit for bit on both sides of 10,080 K; that a 40-step `acting` run
matches M19's `run.run` bit for bit; that M20's code reproduces M19's recorded `acting_2048` seed
labels from its saved final state; that the bounds change only the term above 10,080 K, by the
right factor; the resume and refusal paths; and the scoring rule on synthetic records. They are
code checks, not physical evidence.

### Amendment 1: validation before scoring

Recorded 2026-12-02 on Peter's "Record it now" (11:30 UTC), before any recheck run ended, from the
Dots review of 2026-12-02 ([dots-to-duet.md](../../tabilet/comms/dots-to-duet.md), a3e1f8c). It is in
[recheck-amendments.json](recheck-amendments.json), since the plan file's hash is bound into the
running runs. Scoring goes through [checks.py](checks.py), which refuses to score when any record
fails: a strictly read `qualifies` that must equal the recomputed predicate, consistent reasons and
seeds, files matching a `SHA256SUMS` written beside the run directories when the runs end, seeds
and model-limited labels recomputed exactly from the saved state and tracker, and M19's
`acting_2048` verified and required to qualify. It also fixes the claim wording: the bounds are an
imposed stress test, a pass waives rule (d) only conditionally beside M19's label, N = 2,048 against
3,072 is agreement of two resolutions, and a deadline end is censored. Tests:
[test_checks.py](test_checks.py).

### The `acting_1024` stall (from M19's saved records)

`python -m experiments.m20.stall` reads M19's `acting_1024` and `acting_2048` history, result and
tracker files; no run is involved. Measured from those records:

- `acting_1024` reached the same central state as `acting_2048` (log n_c ≈ 21.6, T_c ≈ 1.1–1.2 ×
  10⁵ K) after 7.7 hours of wall time, with no failed step.
- The support test then qualified in two windows. The first lasted 0.65 days of model time and
  reached 0.956 of the one sound-crossing time that confirmation needs before it broke, at step
  907,000; the second reached 0.577. After step 1,000,000 (10.9 hours) it never qualified again in
  the remaining 37 hours.
- At the end the test's core is 1.7 × 10¹² cm across 463 shells, and its inner Mach number is 0.56
  against the 0.25 limit, so the inner gas was still moving too fast to count as supported.
- `acting_2048` confirmed in its only window.

So the sampled record shows a near miss of the support confirmation with no failed step. That
does not exclude time-step, resolution or support-detector artifacts, and similar central values
do not show the same spatial state (Dots review, 2026-12-02). The records do not show which test
ended the first window, and 0.956 is the largest sampled value, not necessarily the true maximum:
the history keeps a row every 1,000 steps and the tracker keeps only its last test. Since `acting` confirmation sits near that margin, `acting_3072`
may also end without a seed, which would leave the recheck's convergence check not evaluable and
the outcome censored, not evidence of no seed. The
stall stays unresolved, as the plan says; this note proposes no change.
