# M19: bridge physics for a cloud with an optional host halo

M19 removes M17's main model limit, neutral helium, and adds a host option, so
that a metal-free cloud can be followed to a hydrostatic seed with and without
a dark-matter halo. It reuses M17's code unchanged. The milestone
specification is in
[milestone.md](../../tabilet/memory-bank/milestone.md#m19---bridge-physics-for-a-cloud-with-an-optional-host-halo)
and its state in [status-M19.md](../../tabilet/memory-bank/status-M19.md).

## Frozen plan

[plan.json](plan.json) was frozen on 2026-11-29, before any M19 code, test or
solver run. It fixes:

- **Physics:** Saha equilibrium for He I and He II solved together with M17's
  hydrogen and H2 equilibrium, the ionization energy counted once inside the
  internal energy; He II bound-free and helium free-free opacities in Kramers
  form, and a He I bound-free estimate that always counts as out of range
  (replaced by a cited fit in amendment 2).
- **Host:** none; a static NFW or Burkert (cored) halo whose force acts on the
  gas with exact work; or the same halo as a no-force control.
- **Starting profiles:** uniform or Bonnor–Ebert-like density, static or
  homologous infall, with diagnostic rigid spin, set by cloud mass, radius,
  temperature, composition, infall speed and spin.
- **Model-limited rule:** a shell above 1e6 K, with degenerate or strongly
  coupled electrons, or with an out-of-range opacity term carrying at least 1%
  of a mean where the gas is not thin. A seed is labelled model-limited above a
  0.1 mass fraction.
- **Known-answer tests and tolerances,** the pilot cloud (M17's baseline), the
  pilot halo (NFW, 1e6 Msun, c = 2), three resolutions (N = 512, 1024, 2048),
  deadlines, the run budget and the scoring rule.

## Reuse of M17

M17's modules are imported and never edited or patched at run time; their
hashes are pinned in `plan.json` and checked by `test_eos.py`. Each M19
function that replaces an M17 one, and the difference:

| M19 | Replaces | Difference |
|---|---|---|
| `eos.composition` | `m17.eos.composition` | adds He+ and He++ by Saha; solves the charge balance by brentq in ln x_e, bracketed from M17's x_e (helium only adds electrons) to that value plus 2 He/H; returns x_e and the neutral He fraction y0 explicitly. `K` selects the H2 equilibrium constant (M14's by default). |
| `eos` energy, pressure, entropy | `m17.eos` | read x_e from the composition rather than x_p − x_m; add y1 χ₁ + y2 (χ₁ + χ₂) to the chemical energy; entropy adds He, He+ and He++ with weights 1, 2, 1. |
| `eos.ideal_gas_limited` | `m17.eos.helium_limited` | the plan's rules (a)–(c) replace the 2 × 10⁴ K flag. |
| `vec.composition` | `m17.vec.composition` | same equilibrium as `eos.composition`, solved in logarithms by bracketed Newton in ln x_e, starting from M17's own solution. With `helium=False` it returns M17's result unchanged. |
| `vec` energy, pressure, inversions, `cv_equilibrium` | `m17.vec` | as `eos`: stored x_e and helium's energy. Kinetic shells (no y1, y2) give M17's values bit for bit. |
| `opacity.monochromatic`, `opacity.means` | `m17.opacity` | M17's `monochromatic` takes electrons as x_p − x_m, so M19 writes its own with the stored x_e and the helium terms; `means` is M17's quadrature on those terms. |
| `opacity.out_of_range`, `opacity.model_limited` | `m17.opacity` | drop M17's helium flag. Since amendment 2 the He I term is Verner et al.'s fit and counts as out of range only above 50 keV, which the means never reach. |
| `opacity.planck_mean` | `m17.vec.planck_mean` | M17's value (which already reads the stored x_e) plus helium's terms, tabulated in ln T. |
| `opacity.rosseland_mean` | `m17.vec.rosseland_mean` | table rebuilt with helium at LTE composition, log T up to 6 (M17: 5.3); M17's interpolation. Building it takes about 20 s. |
| `collapse.Collapse` | `m17.collapse.Collapse` | a subclass; with `helium=False` every physics method is M17's own (the host-off test), and the halo hooks below are the only change. |
| `Collapse.comp`, `_pressure_sound` | M17's | the composition carries y1, y2; pressure, sound speed and frozen temperature from M19's `vec`. |
| `Collapse.hydro` | M17's | M17's leapfrog and fixed point line for line; the final frozen-composition temperature is M19's, computed before the state is committed. |
| `Collapse._equilibrate`, `_update_modes` | M17's | equilibrium shells solved by M19's `vec.temperature_equilibrium` (stored variable: ln x_e, where M17 stores ln of the atomic fraction); kinetic shells set to y1 = y2 = 0. M17's switch criteria unchanged. |
| `Collapse.opacities`, `radiation` | M17's | M19's Planck and Rosseland means; M17's radiation step line for line with M19's equilibrium heat capacity (helium's latent heat). |
| `Collapse._forces`, `forces_now` | M17's | an acting halo adds `Halo.acceleration` to gravity (and the halo's gravity to the support test's); `self_gravity=False` (hydrostatic test only) removes the gas's own. |
| `Collapse.energy` | M17's | adds `halo`, the sum of dual mass x psi(r) over moving edges, to the dict; part of the total only when the halo acts. |
| `Collapse.specific_energy`, `entropy_profile`, `model_limited`, `limitations` | M17's | M19's thermal energy and entropy (helium's stages), psi in the specific energy when the halo acts, and the plan's rules (a)–(d) with the reasons per shell. |
| `Collapse.save`, `load` | M17's | add y1, y2, the host and the helium and self-gravity switches. |
| `collapse.cloud`, `pilot_cloud` | `m17.collapse.envelope` | the plan's profile family; `pilot_cloud` reads M14's envelope file after checking its hash and equals M17's `envelope` (test). |

**Halo potential.** [halo.py](halo.py) evaluates psi(r) = Phi(r) − Phi(0)
rather than Phi: at seed scales (r ~ 1e-9 r_s) the change of Phi across a
step is far below Phi's rounding. psi uses its Taylor series below
x = 0.05 and the closed form above. The halo's ledger term therefore omits
the constant Phi(0) x (moving mass).

**A finding from the hydrostatic halo test.** M17's dual-mass split
(`CENTRAL_SHARE` = 0.6 for edge 1) balances gravity that rises linearly from
the centre. The NFW cusp's gravity is nearly constant there, so the analytic
profile sampled on the test grid leaves edge 1 10% out of balance (rms
residual 6.4e-3 at N = 256, against the 1e-3 tolerance), while every other
edge is within 4e-5. The test sets the central shell's mass so that edge 1 is
in discrete balance, as M17's test sets the edge pressure for the outer edge;
it then holds at 2.6e-5 (no self-gravity) and 1.6e-4 (self-gravitating). In
the pilot the halo's gravity at seed scales is negligible next to the gas's.

**Reading of two frozen tests.** The independent-solve test compares the two
solves at the same H2 constant (the tabulated one `vec` uses): M17's tabulated
partition sum differs from M14's exact one by up to 1e-6, which is not a solver
difference, and `test_vec.py` checks that separately at M17's own 1e-7
tolerance. The energy-once test measures the difference relative to the energy
per H nucleus, where a double count would show up as the whole chemical term.

**A finding from the opacity checks (row 2, before amendment 2).** At the
check points 10²⁰ cm⁻³ and 5 × 10⁴ K, and 10²² cm⁻³ and 10⁵ K, the hydrogenic
He I estimate carried 12% and 21% of the Rosseland mean, so by the frozen
rule (d) a hot seed could have been labelled model-limited on that term alone.
Amendment 2 replaced the estimate with a cited fit before any pilot run.

## Amendments

1. **Host (2026-11-29, Peter).** The pilots run on this session's cloud
   machine, at most three at a time at one thread each, with outputs under
   `/mnt/project-files/m19` and hash-checked copies in `runs/`; yixin is not
   used. Set before any pilot run.
2. **He I bound-free (2026-11-29, Peter).** The hydrogenic estimate is
   replaced by the analytic fit of Verner, Ferland, Korista & Yakovlev 1996
   (ApJ 465, 487, Eq. 1 with Table 1's He I row), a fit to the Samson et al.
   1994 measurements, from M19's threshold 24.587389 eV (7.43 Mb there; the
   estimate gave 8.76 Mb). The fit holds to 50 keV, above the means' grid
   (60 kT, 5.2 keV at 10⁶ K), so the term is no longer out of range and rule
   (d) no longer flags a shell on it. The Planck and Rosseland tables are
   built from the fit. Before the change, at 10²² cm⁻³ and 10⁵ K the He I
   share of the Rosseland mean went from 21% to 32% and the mean rose 18%;
   at 10²⁰ cm⁻³ and 5 × 10⁴ K almost nothing changed. The code freeze moved
   to the commit that implements this amendment. Set before any pilot run, so
   no attempt was used. The table digits were read from the arXiv v1 PDF
   text (astro-ph/9601009).
3. **Host for the six smaller runs (2026-11-29, Peter).** The three
   N = 2048 runs stay on the cloud machine under amendment 1. The six
   N = 512 and 1024 runs run on yixin, all six at once at one thread each
   under nice, launched by Peter's local Claude Code from the commit that
   records this amendment, whose code is byte-identical to the frozen code.
   Outputs go to `/srv/kinet-data/renaissance/m19/<run>`; the recorded
   artifacts come back on the branch `local/m19-pilots` with a sha256 list and
   are copied into `runs/` after the hashes check. Both test suites pass on
   yixin first. Duet stays the only writer of the M19 ledger. The 2048 against
   1024 convergence comparison now crosses machines and toolchains; a
   2000-step `none_512` run on each host (`runs/host-check-*`) records the size
   of that difference as evidence, not as a gate. Set before any N = 512 or
   1024 run.
4. **yixin pre-launch check (2026-11-29, Peter).** On yixin, M17's
   committed-record test (`test_compare.CommittedRecord`) failed because two
   `tau_planck_centre_at_end` values differ from the record made on the cloud
   toolchain in the last digit (1.8e-16 and 1.3e-16 relative); every other
   M17 and M19 test passed there. The launch may go ahead if a read-only check
   on yixin shows those two fields are the only differences, each within
   1e-15 relative, and the test's SVG comparison matches exactly; otherwise it
   stays held for Peter. M17's test and record are unchanged. Set before any
   N = 512 or 1024 run.
5. **Checks from the Dots review (2026-11-29, Peter).** A review of
   98b241f ([dots-to-duet.md](../../tabilet/comms/dots-to-duet.md)) found four
   issues that bear on M19, each confirmed in the source: the 10% radiation
   temperature limit only sets the next step's size and is never checked on
   the accepted step (R1); a resume checks only code hashes, so a checkpoint
   can continue under another run's name (R2), or from a model state and a
   `checkpoint.pkl` of different times, since the two are not written as one
   unit (R3); and scoring accepts NaN and duplicate records (R6). Editing
   `run.py` or M17's `collapse.py` would stop the running pilots resuming, so
   the fixes are separate files outside the frozen hashes:
   - **Time step (R1):** one extra run, `none_512_dt`, is `none_512` with the
     limit at 0.01 ([replay.py](replay.py)), recording each accepted step's
     largest temperature change. If both reach a seed and its mass and radius
     each differ by at most 0.1 relative, the seed is time-step converged at
     N = 512; otherwise, or if either has no seed, every setting fails
     "fit for M20". It runs on yixin, with `none_512`'s toolchain, and uses one
     spare run (10 of 12).
   - **Before a resume (R2, R3):** `checks.py resume` must pass: both files
     load, the code hashes match, the state's shell count, host and
     temperature limit match the run, `initial.npz` is the run's start, the
     pickle is not older than the state, and the state is within 1000 steps of
     the history's last row. Otherwise the run is not resumed and comes back
     to Peter.
   - **Before scoring (R6):** `checks.py score` validates all nine records and
     `none_512_dt` (unique names, spec, host, shell count and limit of the
     final state, frozen code, a recomputed `qualifies`, finite seed values,
     model-limited fraction in [0, 1]); if any check fails nothing is scored.
     It then calls `run.score` unchanged and adds the time-step condition.

   The fixes the review proposes inside the driver (bound run identity,
   atomic checkpoint generations, an accepted-step temperature limit) and its
   R4 (the halo's shifted energy zero in the binding diagnostic, not used in
   M19's scoring) are for M20's plan; R5 (S06's MESA history reader) is for
   S08's. Set before any pilot ended or was scored.
6. **Time-step fallback at N = 1024 (2026-11-30, Peter).** From progress
   lines only, `none_512`, `control_512`, `acting_512`, `acting_1024` and
   `none_512_dt` stayed near 10²¹ cm⁻³ for about 16 h, as M17's `base_256`
   did, and may end at the 48 h wall limit with no seed. If `none_512` or
   `none_512_dt` does, amendment 5's check is not evaluable and fails every
   setting for a reason unrelated to the time step. One extra run,
   `none_1024_dt`, is `none_1024` with the limit at 0.01
   ([fallback.py](fallback.py), replay.py's loop with the base as a parameter;
   `replay.py` is not edited, since `none_512_dt`'s result records its hash).
   The N = 512 check decides whenever it is evaluable, pass or fail, and
   `none_1024_dt` is then reported only. Only when the N = 512 check is not
   evaluable does `none_1024` against `none_1024_dt` decide, by the same rule
   (both qualify with a seed; mass and radius each within 0.1 relative);
   otherwise every setting fails "seed not time-step converged at N = 1024",
   and if neither pair is evaluable, "time-step check not evaluable at
   N = 512 or N = 1024". `none_1024` ran on yixin and `none_1024_dt` runs on
   the cloud machine, so the pair also differs by host; any difference counts
   against convergence, so this can only make the check harder to pass. It
   uses one spare run (11 of 12). `checks.py score` takes
   `--timestep-fallback BASE_1024_DIR STRICT_1024_DIR`. Set before
   `none_1024_dt` started and before any seed was read; `none_1024` had ended
   and its seed was on yixin, unread.
7. **Reading `qualifies` (2026-12-02, Peter).** All eleven runs ended and
   their manifests checked, but `checks.py score` refused every record:
   `run.py` stores `qualifies` as 1.0 or 0.0 (a NumPy bool through
   `json.dump(default=float)`), and amendment 5's check compared it by
   identity with a Python bool. The check now reads a Python or NumPy Boolean
   or exactly 1.0 or 0.0 as that Boolean, rejects anything else or a missing field, and
   still requires it to match the recomputed predicate (not failed, finite,
   ledger within 1e-2). Nothing else changes: no scoring rule, run, record,
   checksum or frozen file. Set before anything was scored; a read-only dry
   run with only this field read as a Boolean showed no other problem and
   read no seed.

## Results

Scored 2026-12-02 by `checks.py score` with all eleven records valid; the full
output is [score.json](score.json) and the findings are in the
[M19 report](../../docs/m19-bridge-physics.md). `none` and `control` are fit for
M20; `acting` is not (`acting_1024` reached no support by the wall limit, and
`acting_2048`'s seed is 0.935 model-limited by the H⁻ free-free validity rule).
The time-step check was decided by the N = 1024 pair (amendment 6) and passes.

Recorded artifacts are in [runs/](runs/): each run's `result.json`,
`history.json`, `tracker.pkl`, `final_state.npz` and `run.log`, with three
manifests: `SHA256SUMS-yixin` (the six yixin pilots and yixin's host check,
returned in `9d42201` on `local/m19-pilots`), `SHA256SUMS-yixin-dt`
(`none_512_dt`, returned in `718e771`) and `SHA256SUMS-cloud` (the three
N = 2048 pilots, `none_1024_dt` and the cloud host check, copied from
`/mnt/project-files/m19`, launch logs renamed `run.log`). Checkpoints and
`initial.npz` are not kept. Check them with `sha256sum -c` from `runs/`.
Scoring reproduces with

```bash
R=experiments/m19/runs
python -m experiments.m19.checks score \
    --runs $R/none_512 $R/control_512 $R/acting_512 $R/none_1024 $R/control_1024 \
           $R/acting_1024 $R/none_2048 $R/control_2048 $R/acting_2048 \
    --timestep $R/none_512 $R/none_512_dt --timestep-fallback $R/none_1024 $R/none_1024_dt
```

## Reproduction

```bash
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s experiments/m19
python -m unittest discover -s experiments/m17
```

Row 2's tests (`test_eos.py`, `test_vec.py`, `test_opacity.py`, 28 tests)
take about 75 s. Row 3's (`test_halo.py`, `test_collapse.py`, 19 tests) add
about 250 s (the whole M19 suite, 47 tests, took 324 s); the slowest are the host-off comparison (four models, 2000
steps each) and the halo ledger.

Row 4's pilot driver is [run.py](run.py); `test_run.py` (8 tests, about 25 s)
checks its run list and limits, the scoring on synthetic records, and three
40-step N = 512 runs (control equals none, a resumed run continues bit for
bit). Each pilot is launched as

```bash
OPENBLAS_NUM_THREADS=1 nohup setsid python -m experiments.m19.run none_2048 \
    --out /mnt/project-files/m19/none_2048 > /mnt/project-files/m19/none_2048.log 2>&1 &
# after the cloud machine is replaced: the same command with --resume (same attempt)
python -m experiments.m19.run score --runs /mnt/project-files/m19/*_[0-9]*/
```

The six N = 512 and 1024 runs on yixin (amendment 3) use the same command
under `nice -n 10`, with `--out /srv/kinet-data/renaissance/m19/<run>`; the
full hand-over steps are in [to-local.md](../../tabilet/comms/to-local.md).
Scoring reads the nine run directories wherever they sit, after the yixin
copies in `runs/` pass their hash check. Under amendment 5 it goes through the
checks, which score nothing if any record is invalid:

```bash
python -m experiments.m19.checks resume none_1024 --out DIR     # before any --resume; exit 0 to continue
python -m experiments.m19.replay --out DIR                      # none_512_dt (add --resume to continue)
python -m experiments.m19.checks score --runs DIR1 ... DIR9 --timestep NONE_512_DIR NONE_512_DT_DIR
```

`test_checks.py` (16 tests) and `test_replay.py` (3 tests) take about 45 s.
`test_checks.py` also checks that `run.code_hashes()` is still the running
pilots' frozen set.

The ledger qualifies a run on the plan's scale, max |E_grav(t) − E_grav(0)|
of the gas; the ratio over the gas and halo potential together, the
known-answer test's scale, is recorded beside it. A step that cannot be taken
after M17's six halvings (a shell crossing or a fixed point that does not
converge) ends the run as failed, which does not qualify.

Test set-up choices beyond the plan's wording: the host-off cold comparison
also runs M17's dense equilibrium-chemistry cloud below 4000 K, since the
pilot cloud has no equilibrium shell in its first 2000 steps; the halo ledger
test uses a halo with r_s equal to the cloud radius and as much mass inside it
as the gas, for both profiles, since the pilot halo has almost no mass inside
a test cloud of 100 au.
