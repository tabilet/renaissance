# M20: sweep cloud and host properties to a seed and inflow map

Status: rows 1 to 4 complete and row 5 scored: the `acting` recheck requalified `acting` within the
scope below; the sweep design ([sweep-plan.json](sweep-plan.json)), driver and scorer are frozen; all
32 sweep runs ended and are stored with hashes; the frozen score and an independent recomputation
agree. Findings are in the [M20 report](../../docs/m20-sweep-map.md).
Milestone: [milestone.md](../../tabilet/memory-bank/milestone.md), status
[status-M20.md](../../tabilet/docs/history/status-M20.md). M19's record, which this builds on:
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

### Recheck result (scored 2026-12-03)

All three runs ended at confirmed support, none at a deadline, so every check was evaluable. Scored
only through `python -m experiments.m20.checks score --runs experiments/m20/runs --write
experiments/m20/recheck-score.json`, which validated the records first (valid, no problems). The
runs are stored in [runs/](runs/) with [SHA256SUMS](runs/SHA256SUMS) and each run's log; the score is
[recheck-score.json](recheck-score.json).

| Run | N | s | End | Steps | Wall | Seed mass | Seed radius |
|---|---|---|---|---|---|---|---|
| M19 `acting_2048` (central) | 2,048 | 1 | confirmed support | M19 record | M19 record | 0.03702 M☉ | 1.955 × 10¹¹ cm |
| `acting_2048_x0` | 2,048 | 0 | confirmed support | 2,189,886 | 11.9 h | 0.03702 M☉ | 1.955 × 10¹¹ cm |
| `acting_2048_x10` | 2,048 | 10 | confirmed support | 2,189,886 | 11.9 h | 0.03702 M☉ | 1.955 × 10¹¹ cm |
| `acting_3072` | 3,072 | 1 | confirmed support | 3,683,695 | 23.9 h | 0.03722 M☉ | 1.864 × 10¹¹ cm |

- **Sensitivity: passes.** Both bound runs qualify with confirmed support; their seed mass equals the
  central run's and their radius differs by under 2 × 10⁻⁷. The H⁻ free-free scale above 10,080 K
  does not move this seed across a factor of 0 to 10. Under M19's rule (d) the bound runs are
  labelled 0% (s = 0) and 100% (s = 10) model-limited, against 94% for the central run, so that
  label tracked the out-of-range term's presence, not an effect on the seed.
- **M20 rule: 0% model-limited** for both `acting_2048` and `acting_3072`, against the 0.1 threshold.
  M19's 94% label for `acting_2048` stands unchanged beside it.
- **Convergence: passes.** N = 2,048 against 3,072: mass differs by 0.5%, radius by 4.9%, within 20%.
- **Requalified: yes.**

Claims, in the wording amendment 1 fixed: x0 and x10 are an imposed sensitivity range for one
coefficient's scale, not physical bounds on H⁻ free-free above 10,080 K. The M20 rule is a
conditional, operational waiver for this setting, reported beside M19's unchanged label; the
coefficient stays outside its supported range. The convergence pass is agreement of two
resolutions, not an established convergence order or a guarantee for every N ≥ 2,048 or every
cloud. The requalification covers this cloud's seed mass and radius only; it does not qualify
support time, thermal structure, later accretion, other clouds or halos, or S08's handoff, and
supports at most a labelled exploratory `acting` sweep under the declared approximation.

Still unresolved and carried into the sweep design: the step switch at 10,080 K, the missing
accepted-step temperature limit in the bound runs, CIA outside its fit range, and the N = 1,024
stall (and its wall-time limit, which Peter set apart).

Run record: the two bound runs ran once each without interruption. `acting_3072` was stopped by a
container restart on 2026-12-03 and resumed once from its checkpoint at 00:33 UTC (step about
2.85 million), as the plan allows for an interruption that is not a deadline; `recheck.py` checked
that the code hashes were unchanged and carried the wall time over (`resumes: 1`). The shared
folder lost the open log, so `acting_3072/run.log` starts at the resume, under a marker line. The
spare run was not used. No seed quantity was looked at before scoring.

## The sweep (rows 2 to 4)

The design is frozen in [sweep-plan.json](sweep-plan.json): 20 points at N = 2,048, one at a time
around the baseline cloud, M13's five clouds and six host settings, with a convergence subset of 4
points at N = 1,024 and 3,072 and a sensitivity subset of 2 points with H⁻ free-free scaled by 0
and 10 (32 runs plus 4 spares). Each run has a seed phase and, after a confirmed seed, an inflow
phase onto M17's 10 AU sink. Labels, in order: no seed by deadline, model-limited,
resolution-limited (subset only), seed.

Sweep amendment 1 (2026-12-04, on Peter's "yes" at 07:34 UTC) changes only where the runs go: 11 on
the cloud machine, 10 on yixin (the convergence runs, `base_acting_c10`, `base_acting_m1e7`) and 11
on Dots' machine (M13's five clouds, `n1e3_acting`, `n1e5_acting` and the sensitivity runs).
`base_control` runs beside `base` on the cloud machine so that the control comparison stays on one
machine. It was recorded before any sweep run.

Sweep amendment 2 (2026-12-04, on Peter's "yes" at 08:15 UTC), in
[sweep-amendments.json](sweep-amendments.json) because the running runs bind the plan's and driver's
hashes: yixin turned out 1.85 times slower per step than the cloud machine, so its 7 runs not yet
started (`n1e5_3072`, `base_acting_c10`, `base_acting_m1e7` and the four N = 1,024 runs) run on Dots'
machine instead. Their recorded spec still names yixin; the amendment is the record of where they ran.

Sweep amendment 3 (2026-12-04, on Peter's "Cloud and yixin" at 08:42 UTC), in the same file: Dots'
runtime could not keep a process alive between turns, so Dots' machine runs nothing. yixin adds up
to 3 one-thread runs and takes amendment 2's 7 plus `low_initial_H2`, `low_initial_and_incoming_H2`
and `turbulent_support` (attempt 2 each; attempt 1 on Dots' machine was interrupted before its
first checkpoint). The cloud machine takes Dots' other 8 after its own 11. Each result's spec keeps
the machine `sweep.RUNS` names; the amendments file records where each run actually ran.

Sweep amendment 4 (2026-12-05, on Peter's "1", Fix and resume, at 17:22 UTC), in the same file:
yixin's `base_acting_m1e7` crashed in its inflow phase when its sink took the last active shell,
because M17's `inflow_rates` fails on an empty edge set and the driver built the inflow record
before its own supply-end test. The amended driver records the rates as None at every radius in that
case and nothing else changes. A checkpoint from the earlier code identity resumes under the amended
driver as the same attempt, recorded in the result's `code_crossings`; the scorer accepts either
identity. Hashes before and after are in the amendment.

Sweep amendment 5 (2026-12-06, on Peter's yes at 09:17 UTC), in the same file: a fourth host,
Ubuntu (Peter's Intel N100, 4 cores), takes `turbulent_support`, `base_1024` and `base_acting_1024`
from yixin's queue, where they had not started. Its host check at `4a12f2b` agrees with the cloud
machine and took 30.8 ms per step alone and about 49.5 ms with three at once. It runs them at one
thread each, at most 3 at a time, from a worktree at `4a12f2b`, once yixin confirms none started
there, and returns them on `local/m20-ubuntu` with `SHA256SUMS-ubuntu`.

### The driver and scorer (row 3)

`sweep.py` runs one named run from the plan; `sweepscore.py` scores a directory of finished runs.

```bash
export OPENBLAS_NUM_THREADS=1
python -m experiments.m20.sweep list --machine cloud                 # this machine's runs
python -m experiments.m20.sweep hostcheck --out DIR                  # 2,000 baseline steps, before a machine's first run
python -m experiments.m20.sweep hostcompare experiments/m20/hostcheck/cloud DIR   # agrees with the cloud machine to 1e-9?
python -m experiments.m20.sweep run base --out /mnt/project-files/m20/sweep/base
python -m experiments.m20.sweep run base --out /mnt/project-files/m20/sweep/base --resume   # after an interruption only
python -m experiments.m20.sweepscore score --runs DIR --write experiments/m20/sweep-score.json
```

Data flow: M14's `envelopes.json` (hash-checked) gives each cloud; `run` builds M19's model with
the recheck's H⁻ free-free treatment (`collapse.py`, `opacity.py`), runs the seed phase to first
confirmed support or a deadline, saves `seed_state.npz`, places M17's 10 AU sink and runs the inflow
phase until the supply ends or a deadline. Each run directory holds `result.json`, `history.json`,
`final_state.npz`, `tracker.pkl`, `seed_state.npz` when there is a seed, `checkpoint.pkl` and
`run.log`. The scorer refuses to score (exit 2) unless `SHA256SUMS` beside the run directories
matches every file, and every result carries this plan's hash, its own name and spec, and these
code hashes.

The driver changes no physics term. It fixes, for the sweep only:

- FND-06 R1: a step whose radiation changed some shell's temperature by more than 10% is undone
  and retried at half the step, up to 40 times; `T_retries` counts the retries.
- FND-06 R2, R3: one checkpoint file, written atomically, binds the run's name, spec, plan hash and
  code hashes; a resume with any of them changed is refused, and a run that ended is not resumed.
- FND-06 R4: binding uses the halo's true potential (zero at infinity), with gas-only binding
  beside it.
- FND-05: `base_control` is compared with `base` on their shared history rows, on one machine.
- FND-04: a run with no seed by its deadline is labelled "no seed by deadline", never
  resolution-limited.

Over its first 2,000 steps at N = 2,048 the driver reproduces M19's `none_2048` trajectory with
every field identical (0.0 difference, no retries), inside the plan's 1e-9 tolerance. Progress
lines in `run.log` carry no seed mass or radius, but they show the central state as the run goes, and
the line that ends the seed phase gives its time in free-fall units, which is the map's support time
(review finding, 2026-12-09). The host check records the step time and peak memory;
the cloud machine's (20.3 ms per step, 90 MB) is in [hostcheck/cloud](hostcheck/cloud) as the
reference for the other two machines.

## Rows 4 and 5: the runs, the score and the recomputation

All 32 runs ended: 19 on the cloud machine, 10 on yixin (returned on `local/m20-sweep`, 23c5c92) and
3 on Ubuntu (returned on `local/m20-ubuntu`, 32636e1). 30 ended at confirmed support and then the
inflow stop; `turbulent_support` and `base_acting_1024` ended at the seed-phase wall limit and are
final (censored). Attempts, resumes, code crossings and each run's end are recorded in
[status-M20.md](../../tabilet/docs/history/status-M20.md) row 4.

The runs are stored in [sweep-runs/](sweep-runs/), one directory each with `result.json`,
`history.json`, `initial.npz`, `final_state.npz`, `tracker.pkl`, `seed_state.npz` when there is a
seed, and the log as `run.log`. Checkpoints are not kept. [sweep-runs/SHA256SUMS](sweep-runs/SHA256SUMS)
covers all 222 files. The returned manifests stay beside it: `SHA256SUMS-yixin` (71 files) and
`SHA256SUMS-ubuntu` (22 files, which also lists the three Ubuntu checkpoints not kept here). The
cloud runs were compared file by file with their sources under `/mnt/project-files/m20/sweep/`.

```bash
export OPENBLAS_NUM_THREADS=1
python -m experiments.m20.sweepscore score --runs experiments/m20/sweep-runs --write experiments/m20/sweep-score.json
python -m experiments.m20.relabel --runs experiments/m20/sweep-runs --score experiments/m20/sweep-score.json --write experiments/m20/relabel.json
(cd experiments/m20/sweep-runs && sha256sum -c SHA256SUMS)
```

The frozen scorer validated every record (valid, no problems) and wrote
[sweep-score.json](sweep-score.json). [relabel.py](relabel.py) recomputes every label without
importing the scorer: it reads the point lists and rules from the plan, and from each run's saved
tracker, histories and states it recomputes the seed phase's end, qualification, seed mass, radius,
central density and temperature, both model-limited fractions (through the model's own
`limitations()`), the supply end and the sink masses at 10, 100 and 1,000 years, then convergence,
sensitivity and the labels. [relabel.json](relabel.json) agrees with the frozen score on every
label, qualifier and number to a relative 1e-12 (about 2 minutes). Its tests are in
[test_relabel.py](test_relabel.py).

Scope of that agreement (Dots' review of 2026-12-09, FND-09): `relabel.py` takes the start of
support from `tracker.first_confirmed`, calls the model's own `limitations()` and bound-infalling
mass, and treats the two supply-end stops (no bound infalling shell, or all but the outermost) as
one. It therefore cannot expose an error shared with those inputs or separate FND-08's two stops.
`compare` checks that the N = 1,024 diagnostics are present without comparing their mass and
radius, and checks the saved-row ledger against the stored worst in one direction only. No wrong
label is known from these gaps; a stronger audit is carried as FND-09. The labels and recorded
artifacts are unchanged.

Reading the supply end: in 29 of the 30 inflow phases the stop was the last-shell test that sweep
amendment 4 names (the sink holds every shell but the outermost). The outermost shell, 0.75%, 1.1%
and 2.1% of the gas at N = 3,072, 2,048 and 1,024, was still bound and infalling, and its arrival is
not computed. `warmer_incoming_gas` stopped because no bound infalling shell was left. So the
reported supply end is the time the sink takes all but that shell.

Before scoring, one non-scored value was seen early: the end lines of `n1e5_x10`'s log showed its
seed's support time in free-fall units. No rule, tolerance or label changed; status row 4 records it.

