# S08: hydrogen-burning onset on computed inflow histories

[plan.json](plan.json) was frozen on 2026-12-09, before any S08 code, test or run; the commit
that adds it is the freeze (authority in the file). It fixes the histories, the sink-to-star supply
scenario, the cold and hot boundaries and the hot qualification, S02's classifier unchanged, the
stop rules and verdicts, the uncertainty terms, the checks and the run budget. It was drafted,
reviewed by Dots on 2026-12-09 (`tabilet/comms/dots-to-duet.md`, commit `9aa43ee`) and revised
before the freeze; its `review` field maps each review point to the part that answers it.

Amendment 1 ([plan-amendments.json](plan-amendments.json), Peter 2026-12-09): all runs on yixin,
at most 4 at once at 2 threads each; nothing else changes.

Amendment 2 ([plan-amendments.json](plan-amendments.json), Peter 2026-12-10): a numerical fix
after `c_slow` attempt 1 ended "not computed" at MESA's run-total retry limit (300) at
3.953 M☉, 24.48 yr, model 4,446 by its stop line (last accepted model 4,445), after 71 min. Attempt 1 stays on record. Stage A diagnoses it
read-only (`diagnose.py`); stage B runs unscored trials on the slow table to 20 M☉ in a fixed
order (`c_slow_t1`: retry cap off; `_t2`: plus halved mass steps; `_t3`: plus MESA's implicit
MLT++ and `Pextra_factor = 2`), the first to pass becoming every S08 run's setting; stage C reruns
S06's `f0` as `c_ref` only for T2 or T3; stage D is `c_slow` attempt 2 under the same gate.

Status: row 1 (plan) complete. Row 2 (the driver) is in progress: the code and its tests below
are written and pass here, and the yixin build and driver check passed on 2026-12-09 at 6d46bae (after a
restart-state fix). `c_slow` attempt 1 ran on yixin from 6d46bae (2026-12-09, about 18:52 UTC)
and ended "not computed" before 100 M☉; amendment 2's trials come next, and `h_qual` waits on
`c_slow` attempt 2's gate.

## Driver (row 2)

Data flow: M20 `sweep-runs/<point>/history.json` → `histories.py` → `inputs/<role>.dat` (one
per selected history, hashes in `inputs/manifest.json`) → copied as `inflow.dat` into a MESA run
directory by `mesa/setup.sh` → `mesa/run_star_extras.f90` drives the accretion → `LOGS/history.data`
→ `reader.py` (retained branch) → `checks.py` (driver checks) and row 4's scoring.

| File | Role |
|---|---|
| `histories.py` | Driver tables: delivered gain (Msun) against time since sink creation (yr), one row per M20 inflow row; checks each source's plan hash; `write` and `check` |
| `inputs/` | The four tables (`slow`, `middle`, `fast`, `fast_3072`) and their manifest |
| `reader.py` | Restart-safe history reader (FND-07): a rewind drops the abandoned rows; the retained branch must increase strictly in model number and age |
| `online.py` | Python mirror of the extras' follow-through stop and hot-boundary deposition, for tests |
| `recompute.py` | Independent nine-pair S02 verdicts (no import of `classify.py`, S06's `score.py` or S08's reader); finds the retained branch by a backward scan |
| `checks.py` | Per-run driver checks: mass to 1e-6 at every row, no step across a table edge, heating integral to 1e-6, online against offline follow-through, recorded stops |
| `mesa/run_star_extras.f90` | S06's extras copied and extended (header lists every change) |
| `mesa/inlist_<run>` | One per plan run; each differs from S06's `inlist_f0` only in the keys `test_s08.py` allows |
| `mesa/setup.sh`, `launch.sh`, `restart.sh` | Build a run directory, start a fresh attempt, continue after a host interruption; `attempts.log` and `LOGS/s08_stop.txt` record every attempt |
| `mesa/trial.sh`, `scored.sh` | Outside clocks (amendment 3): a trial under 24 h; a scored run, fresh or restarted, under the cumulative 72 h, with `supervised.log` and a beat file |
| `mesa/smoke.sh` | Driver check on yixin (not a plan run): `h_fast` inputs stopped at model 300, restarted from the photo before the last |

Tables (`inputs/manifest.json`): mean rate over the first 100 M☉ 0.0936, 0.469, 5.83 and 8.43
M☉/yr for slow, middle, fast and fast_3072, matching the plan's ranks; the supplied histories end
at 4,746, 76.9, 78.2 and 86.9 kyr after delivering 18,789, 18,789, 18,787 and 18,853 M☉.
M20 writes each terminal inflow record twice; the exact repeat is read as one row.

Choices made in the driver, within the frozen plan:
- Units are M20's (M17's MSUN = 1.98847e33 g, Julian year). MESA's own Msun differs by 3e-5
  relative, so the table's numbers are delivered as MESA solar masses and every mass check is in
  solar masses, not grams.
- Each step's Mdot is the table slope of the interval it starts in; `dt_next` is cut to end the
  step on the next row edge, and a remainder under two steps is split into two equal steps.
- The stall guard counts a step as stalled when it is shorter than min(1e-3 yr, 1e-3 of the
  step the mass-change limit allows). S06's fixed 1e-3 yr would stop the fast histories, where
  the mass-change limit alone sets steps near 1e-4 yr while the star is small. 200 consecutive
  stalled models end the run as not computed.
- `max_number_retries = 300` (plan run_rules), `star_mass_max_limit = 1e6` for the history runs
  (no mass cap; `h_qual` keeps 100), `photo_interval = 1000` (S06: 5000) to lose less work on a
  host interruption. S06's export, 16 M☉ checkpoint and burst history are not carried over.
- Run state per accepted model goes to `LOGS/s08_state.dat`; a restart resumes the retained
  branch's state from it, and the 72 h wall clock continues from its last line, abandoned work
  included.
- The online follow-through stop is a trigger only. Verdicts are scored offline from the retained
  rows, and `checks.py` compares the run's final online mask with `recompute.py`.
- On the hot boundary the deposited heat is added to `s05_L_other_internal_lsun`, so it is counted
  once inside L_intrinsic and not as gravothermal power.

Verification here: `python -m unittest discover -s experiments/s08` (22 tests) and
`python -m experiments.s08.histories check`. The Fortran is compiled and exercised only on yixin.

yixin steps for row 2, in order (outputs under `/srv/kinet-data/renaissance/s08/`, amendment 1):

```bash
export OPENBLAS_NUM_THREADS=1
mkdir -p /srv/kinet-data/renaissance/s08
python3 -m unittest discover -s experiments/s08
python3 -m experiments.s08.histories check
experiments/s08/mesa/smoke.sh /srv/kinet-data/renaissance/s08/smoke
python3 -m experiments.s08.checks /srv/kinet-data/renaissance/s08/smoke --smoke
```

Then, once the driver check passes, the plan order: `c_slow` first (cold feasibility), then
`h_qual`, each built with `setup.sh RUN_NAME /srv/kinet-data/renaissance/s08/RUN_NAME` and
started with `launch.sh` under `nohup`. From `c_slow` attempt 2 on (amendment 3), every scored run
starts with `setsid nohup mesa/scored.sh RUN_DIR fresh > /dev/null 2>&1 < /dev/null &` and, after
a host interruption only, continues with `scored.sh RUN_DIR restart [PHOTO]`, which counts the
time already used.

## Amendment 2 steps on yixin

Read-only first, on attempt 1's files, then the first trial (each later trial only if the one
before fails, as the amendment says). Outputs stay under `/srv/kinet-data/renaissance/s08/`.

```bash
export OPENBLAS_NUM_THREADS=1
P=/srv/kinet-data/renaissance/venv/bin/python
S=/srv/kinet-data/renaissance/s08
$P -m unittest experiments.s08.test_s08
$P -m experiments.s08.diagnose $S/c_slow
$P -m experiments.s08.checks $S/c_slow
experiments/s08/mesa/setup.sh c_slow_t1 $S/c_slow_t1
nohup experiments/s08/mesa/trial.sh $S/c_slow_t1 > /dev/null 2>&1 &
```

When it has stopped (`tail -2 $S/c_slow_t1/trial.log` shows a `trial end` line):

```bash
$P -m experiments.s08.trial $S/c_slow_t1 --prefix $S/c_slow
```

Changes from Dots' review (2026-12-10 17:41 UTC, `tabilet/comms/dots-to-duet.md`), recorded as
amendment 3 (Peter, 2026-12-10, "Record it"):

- The trial inlists turn the follow-through stop off (`x_logical_ctrl(6) = .false.`), so the
  online classifier cannot end a trial before 20 M☉, and set the extras' wall limit to 24 h.
- `mesa/trial.sh` runs `launch.sh` under `timeout 24h`, an outside clock that also stops a stalled
  solve (the extras' clock is read only after accepted steps). Exit 124 or 137 in `trial.log`
  means wall-censored, which is kept apart from an engine failure.
- `trial.py`, not `checks.py`, decides a trial. It reads no classifier column. It passes a trial
  that ended at MESA's 20 M☉ stop, was not wall-censored, has finite values, delivered mass to
  1e-6 with no edge crossing, and S06's energy check; central H-1 closure is checked where the
  nuclear term exceeds 1e-9 M☉ and reported "unevaluated" otherwise. With `--prefix`, T1 must
  also reproduce attempt 1's retained models (age, mass, step, radius, central T and H-1 where
  saved) to 1e-10 relative; that is what lets T1 skip `c_ref`.
- `diagnose.py` labels the profile's model and mass and says its clues are not proof.

If T1 was started from commit 3047488 with `launch.sh`, its classifier stop was on and its clock
was 72 h: keep its directory, record its `s08_stop.txt`, and rerun it from this commit in a new
directory such as `$S/c_slow_t1b`.

Amendment 4 (Peter, 2026-12-11, "Record it, start T3"): T2 is skipped and T3 starts beside T1,
since T1's steps shrank about 60 times past 3.95 M☉ (solver failures in the outer layers, not host
speed). T3's steps, from the same worktree at this commit:

```bash
experiments/s08/mesa/setup.sh c_slow_t3 $S/c_slow_t3
setsid nohup experiments/s08/mesa/trial.sh $S/c_slow_t3 > /dev/null 2>&1 < /dev/null &
# when $S/c_slow_t3/trial.log shows `trial end`:
$P -m experiments.s08.trial $S/c_slow_t3
```

`trial.py` lists the atmosphere and envelope controls a run used under `controls`.

After T1 and T3 both ended at their 24 h limits near 4.7 M☉ with the energy check failing
(yixin, 2026-12-12), Peter chose a read-only check of where the energy error starts before S08's
cold run is recorded (2026-12-12, "Check first"). `energy.py` reads a run's history only:

```bash
$P -m experiments.s08.energy $S/c_slow_t1 > $S/c_slow_t1/energy.json
$P -m experiments.s08.energy $S/c_slow_t3 > $S/c_slow_t3/energy.json
```

The cold boundary deposits no heat (`x_logical_ctrl(5) = .false.`); the accretion term in L is
MESA's own `eps_mdot`. The check tells an error that grows from a ratio that grows because L dt
shrinks with the step.

Amendment 5 (Peter, 2026-12-12, "Record it", after four Dots reviews) tries one deeper outer
boundary, `tau_factor = 100`, behind a read-only location check (A2). `depth.py` does that check
from files only: `source` confirms in the MESA tree the facts A2 rests on, and `check` freezes each
run's retry events and reports, for each, its inner-face optical depth against 200/3 where saved
profiles locate it, or what a replay would need. A replay is a MESA run and waits for Peter.

```bash
mkdir -p $S/a2
$P -m experiments.s08.depth source --mesa-dir $HOME/mesa/mesa-26.04.1 --inlist $S/c_slow_t1/inlist_run > $S/a2/source.json
$P -m experiments.s08.depth check $S/c_slow --zones 73 100 --mesa-dir $HOME/mesa/mesa-26.04.1 > $S/a2/c_slow.json
$P -m experiments.s08.depth check $S/c_slow_t1 --zones 104 119 --mesa-dir $HOME/mesa/mesa-26.04.1 > $S/a2/c_slow_t1.json
```

Result (Peter, yixin, 2026-12-12): A2 stopped. One attempt 1 event (zone 100, attempted model 4,446) was
never accepted, so it cannot be placed; T1 would need a replay of 79,563 models. Nothing else under
amendment 5 ran ([record.json](record.json) `amendment_5`).

`grey.py` (Peter, 2026-12-12, "Write the check") is a rough read-only estimate, not A2 and not a
gate: from the saved surface temperature and the profile at model 4,400, the grey Eddington
relation gives each failing zone's approximate optical depth and the temperature a boundary at
200/3 would sit at.

```bash
$P -m experiments.s08.grey $S/c_slow --model 4400 --zones 73 100 > $S/a2/grey.json
```

Amendment 3 also fixes the later stages: under T2, `c_mid_dt` keeps half of the new mass-step
limits; T3's report states the atmosphere and whether the reduction was active, and its results
are conditional on it; `c_ref` must reach 100 M☉ with finite marks and bookkeeping; and `c_slow`
attempt 2 waits for an outside supervisor holding each scored run to 72 h across restarts. After a
scored failure no further candidate runs without Peter's decision.
