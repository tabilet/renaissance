# STG-04 3D: the M22 scope change and the T0 request, for Peter

**Status (2026-12-19):** written at Peter's "Write them up" (18:12 UTC). Neither is applied or
run. Each needs its own yes, in this order: T0 runs only after the M22 scope change (plan §4, §8;
prep plan §6 items 4 and 5).

## Request 1: the M22 scope change

**Approved by Peter 2026-12-19 18:17 UTC ("Approve M22"); edits 1 to 4 applied.** Edit 5 waits
for T1.

**What it does.** Adds milestone M22 (STG-04), "Minimal 3D streaming run on yixin", bounded to the
tests T0, T1, T2 with T2b, T3 and one main realization, as the accepted plan's §8 states
(`docs/drafts/stg04-3d-minimal-run-plan.md`, sha256 2a592f29…). Today `AGENTS.md` keeps
"producing cosmological simulations" out of scope; M22 is the one bounded exception.

**What it does not do.** It approves no step of M22: T0, the installs with the floor patch, T1,
T2 with T2b, T3, the blind amendment and the main run each still need Peter's own yes, in that
order. Any second realization, other streaming speed, star-formation physics, the release
experiment or the analytical counting layer stays outside M22. M05, M13, M16 and S4-07 are
unchanged.

**The edits, applied only after the yes:**
1. `AGENTS.md`, Boundaries, a line under "Out of scope" after the simulations bullet:
   > Exception: M22 (STG-04) runs one minimal 3D Enzo calculation on yixin, bounded to T0 to T3
   > and one main realization under `docs/drafts/stg04-3d-minimal-run-plan.md`; each step needs
   > Peter's own approval, and nothing else of that kind is in scope.
2. `tabilet/memory-bank/milestone.md`, under "STG-04 milestones", an M22 entry with the plan's
   seven owner rows (§8) and its acceptance: test records and forecasts committed; the run reaches
   z = 16 or stops under a recorded rule; every kept file hashed; scored once under the frozen
   amendment; the report separates measured, imposed and uncertain and claims nothing about
   persistence.
3. `tabilet/memory-bank/status-M22.md`, new, with the rows' status: row 1 (plan frozen) done,
   with Dots' acceptances and Peter's approvals to date; the others pending.
4. `tabilet/stages.md`, STG-04, one paragraph on the M22 route beside M16.
5. Later, after T1 only: Enzo with the patch, Grackle, MUSIC and the venv in `tech-stack.md`.

## Request 2: T0, host inventory on yixin

**Approved by Peter 2026-12-19 18:22 UTC ("Approve T0") and run once at `b2f45f0`; the record is
below.**

**What it does.** Lists yixin's cores, memory, disk, load, operating system, compilers, MPI, HDF5,
FFTW3, GSL and libtool, with versions, so that the install list can be written (plan §5.2). It
installs nothing and changes nothing on the host.

**How it runs.** On Peter's yes, a note to his local Claude Code in `tabilet/comms/to-local.md`
asks it to run, from the repository root on yixin at a named commit:

`mkdir -p /srv/kinet-data/renaissance/stg04-3d/t0 && python3 -m experiments.stg04_3d.t0.inventory /srv/kinet-data/renaissance/stg04-3d/t0/record.json`

The script runs 14 fixed commands without a shell (`nproc`, `lscpu`, `free -g`, `df -h`,
`uptime`, `cat /etc/os-release`, and version queries of gcc, gfortran, mpicc, mpirun, h5cc,
pkg-config for fftw3, gsl-config and libtool), records each one's output or "missing", and writes
only that directory and its record. `t0/test_inventory.py` checks the command list.

- **Budget:** minutes. **Cores:** none reserved.
- **Returns on:** `local/stg04-3d-t0`, with `record.json` and its SHA-256.
- **Checks:** every listed command is in the record; nothing outside `t0/` changed.
- **Next:** the record decides the install list (plan §5.2, with the pinned SciPy Peter approved),
  which comes to Peter with the floor patch for its own yes.

**Ready, as prep plan §7 asks before this request:** the full suite passes in a clean worktree
(489 tests, one skipped for SciPy, at 75645d4); Dots accepted the traceability table, the patch
diff (phase B), and the run sheets in preparation scope; T0's script calls only read-only
commands. Still open, but needed only before T1: the source of the initial H₂ fraction, the T1
runner, the yixin run script and the Enzo chunk adapter.

## T0's record (2026-12-19)

T0 ran once on yixin at `b2f45f0`, Peter's local Claude Code reporting exit 0 at 18:28 UTC. The
record is `experiments/stg04_3d/t0/record-yixin.json` on `local/stg04-3d-t0` (daddf95), SHA-256
`9d84dcb706ccc4960e8ba5c71121c258f429726068c7776e03dc380b5441400d`, checked here against the
file. Figures are as the tools print them (`df -h` and `free -g` use binary units):

- **Host:** Ubuntu 26.04.1 LTS, a KVM guest; 8 visible vCPUs, one thread each (Haswell, AVX2),
  a scheduling ceiling rather than proof of 8 dedicated physical cores; about 22 GiB RAM, about
  18 GiB available at the snapshot, no swap; load 0.58 with two other users logged in.
- **Disk:** `/srv/kinet-data` 99 GiB with about **22 GiB available** (about 23.6 decimal GB);
  `/` 193 GiB with about 23 GiB available.
- **Present:** gcc 15.2.0; Python 3.14.4 (from the local session's report).
- **Missing:** gfortran, mpicc and mpirun, h5cc, gsl-config, libtool and pkg-config. Because
  pkg-config is missing, FFTW3 could not be checked. T0 did not check g++, make, cmake, uuid,
  python3-venv, git or the CAMB 2.0.5 build.

**What this means for the plan.** About 22 GiB available on the run volume is below even the
low end of T2's own estimate (24 to 40 GB, all free before T2 starts, plan §3), and below the
main run's estimate (73 to 140 GB); the plan's figure was 54 GB on 2026-11-26. The 99 GiB volume
may be too small for the main run's measured requirement even when empty. These are estimates:
the gates use T2's measured bytes, retained files and the reserve, not these figures. The
installs and T1 should fit, but the 3 GB setup figure is also an estimate, so peak build, wheel
cache and scratch space and T1's outputs are checked on their own filesystems before each step.
More space, or another volume, is Peter's decision, needed before T2 (plan §3 returns to him if
the measured total does not fit). Memory: the plan's limit is 70% of total RAM, about 15.4 GiB,
at the V = 16 stress scenario, separate from the watcher's 85% stop; N_mpi + N_red is at most 8.

## Request 3: the install list (dependencies only; the builds are in T1)

**Approval it needs:** Peter's yes (plan §5.2; prep plan §6 item 5). Dots reviewed the floor
patch in phase B (eighth review, accepted). Nothing is installed before the yes. Compiling
Grackle, both Enzo binaries and MUSIC is **not** part of this request: it is T1's first step,
under T1's own approval and inside its six-hour cap, as plan §4 and the patch README say.

**System packages (apt, with sudo), each missing in T0 or not checked by it:**
- missing in T0: `gfortran`, `openmpi-bin`, `libopenmpi-dev`, `libhdf5-dev`, `libgsl-dev`,
  `libtool`, `pkg-config`;
- not checked by T0 and needed for the builds: `build-essential` (g++ and make), `cmake` (3.20
  or newer; Enzo at 7409c9a builds only with CMake), `uuid-dev`, `libfftw3-dev` (serial FFTW3
  with its OpenMP and threads libraries, for MUSIC; no FFTW MPI libraries), `python3-venv`.
apt leaves a package that is already installed as it is. No HYPRE, embedded Python, TIRPC or
Tipsy dependency is needed for the options below.

**Python venv `/srv/kinet-data/renaissance/stg04-3d/venv/`, on the system Python 3.14.4,
locked:** `experiments/stg04_3d/venv/requirements-yixin.lock`, resolved here without installing
for CPython 3.14 on Linux x86-64, wheels only: yt 4.4.4, yt_astro_analysis 1.1.4, h5py 3.16.0
and SciPy 1.18.1 with their 19 dependencies (NumPy 2.5.5 among them), 23 packages each pinned
with its wheel's SHA-256. Installed with `pip install --require-hashes --only-binary=:all:
--no-deps -r requirements-yixin.lock`; a missing wheel or a hash mismatch stops the install, with
no source build. A resolved stack is not a working import; T1 imports each package and reads a
real HDF5 file.

**Who does it, after the yes:** Peter's local Claude Code, from a note in `to-local.md`, with
sudo only for the apt line; it records each package's installed version, the venv's
`pip freeze`, the space used on each filesystem, and returns on `local/stg04-3d-install`.

**What T1 then builds (for its own approval, recorded in its sheet):** in separate clean build
trees, from sources fetched by commit and checked against the `git archive` hashes in source notes
§1, after checking that git and the CAMB 2.0.5 build (`experiments/m07/build_camb.sh`) are present:
- Grackle 3.4.0 (`d70ea71`) with `params/generator.GRACKLE_CMAKE` (double precision, no OpenMP,
  installed with its CMake package into `/srv/kinet-data/renaissance/stg04-3d/opt/grackle`);
- Enzo (`7409c9a`) twice, with `params/generator.BUILD_CMAKE`: `-DENZO_PRECISION=64
  -DENZO_PARTICLES=64 -DENZO_INTEGERS=64 -DENZO_IO_PRECISION=64 -DENZO_USE_GRACKLE=ON
  -DENZO_USE_MPI=ON -DENZO_TRANSFER=OFF -DCMAKE_BUILD_TYPE=Release
  -DGrackle_DIR=/srv/kinet-data/renaissance/stg04-3d/opt/grackle/lib/cmake/Grackle`, HDF5
  required; once with the floor patch (sha256 `af9793dc…`) and once unpatched;
- MUSIC v2 (`e66441e`) with `params/generator.MUSIC_CMAKE` (`-DENABLE_PANPHASIA=OFF
  -DENABLE_CLASS=OFF -DENABLE_MPI=OFF -DCMAKE_BUILD_TYPE=Release`, serial FFTW).
T1 records the resolved dependencies, the actual flags (`CMakeCache.txt`), the binaries' hashes
and the build time against its cap. None of this yet shows that the compilers and libraries
link on yixin; T1 does.

## Request 4: T1, builds and correctness checks on yixin (status and what it waits for)

**Status (2026-12-20):** written at Peter's "Write it up" (12:28 UTC); revised for Dots' review
of 12:31 UTC. This is a status write-up, not the request to run T1 and not authority to run
anything: the run sheet (`experiments/stg04_3d/runsheets/t1.md`) still lists work to write
first, and three decisions below are Peter's. Nothing has been built or run for T1, and nothing
was done on yixin for this write-up.

**What T1 does once approved** (plan §4, run sheet steps 0 to 7). From the repository root on
yixin, Peter's local Claude Code runs `python -m experiments.stg04_3d.t1.run` with `build
--camb-path <the M07 CAMB 2.0.5 build> --x-h2 4e-10`, then
`stageA --camb-path <the M07 CAMB 2.0.5 build> --x-h2 4e-10`, then `stageB` with the same two
arguments, `--phi-c <the value stage A froze>` and `--stage-a-sha256 <the digest stage A
printed>`, each with `--execute`, inside one six-hour cap kept on disk. A successful build writes
an attempt manifest that both stages are bound to:
- fetches Enzo `7409c9a`, Grackle 3.4.0 `d70ea71` and MUSIC `e66441e` by commit and checks each
  against source notes §1, then builds Grackle, MUSIC and Enzo three times (unpatched, patched,
  and the test-only diagnostic build);
- runs stage A's 32 runs (the floor-patch tests 1 to 7, the tracer, restart, dump-model and
  multi-rank checkpoint tests, the IC checks with CAMB and MUSIC, the streaming decay, the write
  check, the yt round trip, and the reducer's tests with its two linking cases), up to 8 MPI
  ranks;
- freezes φ_c from stage A's leakage table, then runs stage B's floor tests 8 and 9 and the patch
  decision;
- writes only under `/srv/kinet-data/renaissance/stg04-3d/` and returns its records, each with
  its SHA-256, on `local/stg04-3d-t1`. T2, any clean-up, any further install and any transfer
  are outside it.

**What changed since the installs were approved (19 December).** The floor patch is now sha256
`16c606c188b1b53f672ff940198f13390e4c58240272c55f4f5cc0572e73154f`; the installs named
`af9793dc…`. The change is the CPU-time checkpoint fix (source notes §25 to §27): the main
processor decides when a time-based checkpoint is written and broadcasts it, so the processors
cannot split over writing one. Dots accepted it on 2026-12-20 at 12:20 UTC as source review
only; the 8-processor test that would catch the split runs in T1, and an inconclusive result
there (no real split) does not qualify the patch for production. Peter's yes on T1 would cover
this version of the patch, and the T1 record names both diff digests. The unpatched fallback
build of plan §6.2 does not carry the fix.

**Decisions for Peter before T1 can be requested:**
1. *Grackle's cooling test* (plan §4: "Run Grackle's cooling test"). **Peter chose the
   table-free check as plan §4's test, 2026-12-20 12:42 UTC ("Table-free check"); nothing is
   downloaded. Its numerical pass limits are frozen when it is written, for Dots' review.**
   Grackle's shipped examples
   read the Cloudy table `CloudyData_UVB=HM2012.h5` from the `grackle_data_files` submodule,
   which was not fetched. With `primordial_chemistry = 2`, `metal_cooling = 0` and
   `UVbackground = 0`, Grackle 3.4.0 loads no table (its chemistry and UV initializers skip or
   return before opening one, as Dots read them). Either:
   - **a table-free check (suggested, Dots agrees if Peter approves it as plan §4's test):**
     one-zone Grackle in the run's own setting with no data file, at frozen density,
     temperature, H/He composition, electron fraction, scale factor and units; H₂ must form
     under a specified compression; an H₂-cooling state must match a reference or an
     energy-loss check, converged in timestep, and differ from the same inputs with radiative
     cooling off; a small Enzo call must show the same linked library and settings; and the run
     must record that no table was opened. It qualifies this cooling path only, not Grackle in
     every setting or the early CMB history; or
   - **the shipped example:** fetch `grackle_data_files` at the commit Grackle 3.4.0 pins, its
     size and hash recorded before use, and run the example as shipped; it tests Grackle with
     metal cooling and a UV background, which the run does not use.
2. *The x_H₂ step 0 design and its decision rule* (`docs/drafts/stg04-3d-xh2-recompute-plan.md`
   §2 and §3). **Peter approved the design and the rule on 2026-12-20 at 17:06 UTC ("Approve
   the design"); the frozen run sheet is `experiments/stg04_3d/runsheets/t1-xh2-step0.md`, and
   running it is asked for with the T1 request.** Step 0 is one-zone Grackle from z = 200 to 30 with the start value × 0.1, 1 and
   10, each with the CMB photo-rates off and on, on the mean and the compressed histories, with
   prescribed and coupled temperature. Its rule (a ratio above 1.5 at z = 150, 100, 60 or 30 or
   at a named compression stage, or a change in cooled status or cut crossing, counts as
   material; material or unresolved results come back to Peter and are not interpreted) was
   accepted by Dots as a screening rule and needs Peter's approval. Peter's yes here would be to
   the design: the histories, stages, time window, both rate and unit controls, the rule and
   the convergence checks are then frozen in a step 0 run sheet, and running step 0 is asked
   for with the T1 request. Until then the run uses `--x-h2 4e-10`, read from Galli & Palla
   2013 Figure 2.
3. *The rule for φ_c.* The plan freezes φ_c (provisionally 10⁻³) from test 4's leakage table
   before any pulse test, but names no rule. A rule from leakage to threshold, with its
   tie-break and what happens if no candidate qualifies, is for Dots and Peter, frozen before
   stage A runs, applied to test 4 and its value recorded before stage B.
   **Rule approved by Peter on 2026-12-20 at 17:37 UTC with a budget of 0.01 per crossing
   ("Approve with 1%"), after Dots accepted it as a proposal at 17:20 UTC; written into
   `t1/evaluate.phi_c_rule` and `t1/stages.stage_b_gate` (source notes §28):**
   - *Fixture and clock.* Test 4 is `mixing_leakage` (floor off, diagnostic build, 8 ranks): the
     ramped Kelvin-Helmholtz shear in a 1 × 0.75 × 0.5 box, velocity jump ΔU = 1.0 along x, the
     inner stream marked φ = 1. One crossing is t_cross = L_x / ΔU = 1.0 / 1.0 = 1.0 code time
     (the streamwise box length over the configured jump, not a sound-crossing time). The
     elapsed crossings are N = (t_final − t_baseline) / t_cross, from the verified cycle-0
     baseline to the verified last dump (StopTime 3.0, so N = 3 if the leg ends where it
     should).
   - *Measure.* For each grid value c ∈ {10⁻⁴, 3 × 10⁻⁴, 10⁻³, 3 × 10⁻³, 10⁻²}
     (`t1/evaluate.PHI_C_GRID`), on the final leaf cells: the numerator Σ m (1 − φ) over cells
     with φ ≥ c, the denominator U = Σ m (1 − φ) over all leaf cells, and the endpoint leakage
     fraction ℓ(c) = numerator / U / N. This is an average endpoint leakage per crossing, not a
     flux or a rate that holds at all times. The record keeps the numerator, U, both times, N and
     the raw fraction numerator / U.
   - *Eligibility, checked before any score.* The leg verified at its baseline and its end; N
     finite and positive; U finite and positive; every leaf cell's mass finite and positive and
     0 ≤ φ ≤ 1 on the baseline and final states as written, without clipping; test 4's
     conservation and clipping check passed; and U at the end within 1% of U at the baseline.
     If any fails, test 4 is unusable.
   - *Choose.* φ_c is the smallest grid value with ℓ ≤ the budget, inclusive (ℓ exactly at the
     budget passes). Proposed budget: 0.01 per crossing; the budget is Peter's choice. The
     smallest, because raising c cannot increase the leakage and cannot reduce test 9's missed
     affected mass on the same fixture. The budget is a T1 censoring budget for this fixture,
     not a bound on bias or on leakage in the main run, and it is not the same quantity as
     test 9's 1% of affected mass, which has another denominator. Extra censoring can fall
     unevenly on different gas. The rule uses φ alone; a combined φ-and-tracer censoring figure
     may be reported beside it and is never used to choose.
   - *No candidate, or test 4 unusable.* T1 stops for Peter before stage B, with the reason
     saved; no interpolation, no default, and no use of the provisional 10⁻³ in its place.
   - *Record and binding.* Stage A records every ℓ, its inputs and the chosen value; stage B
     runs only with `--phi-c` equal to the value in the stage A record of the same attempt,
     build and inputs, and no stage B result may reselect it. Test 9 is a one-time
     qualification, never a tuning pass. The stage A tracer diagnostics keep the provisional
     10⁻³ only where they do not decide a test meant to use the frozen threshold.
   - *Tests here, when written:* exactly at the budget, no passing value, a zero denominator,
     invalid fields, a nonzero baseline time, a stale or mismatched stage A record.
   This needs code here (the clock, the normalized fraction, eligibility, the rule and stage B's
   binding to stage A's record), listed below.

**Repository work still to write before the T1 request** (each sent to Dots under Peter's
16:03 UTC rule):
- *Stop gates in the runner.* Today `t1/run.main` can end with exit 0 after a build command
  fails, and stage B checks only the diagnostic build's agreement and the pulse inputs, not
  stage A's verdicts. Each step must stop, with its evidence kept, unless the previous step's
  required results passed: the builds and linked binaries before stage A; plan §4's required
  stage A verdicts (including the linking controls, the real-dump checks and the multi-rank
  checkpoint and reload) before stage B.
- the compiled tracer cases for a ghost-zone source, a removed child grid at the periodic seam
  and the right face (source notes §23 item 2);
- the reducer on the pancake, which needs the Enzo snapshot reader listed on T2's sheet: either
  that reader is written now, or this one test moves to T2, which would change plan §4's T1 list
  and so needs Peter's yes;
- T1 steps for the integrity, time and space checks of the verifier, the chunk adapter and the
  cap on real dumps;
- the Grackle check chosen in decision 1 and its one-zone driver, shared with step 0
  (`runsheets/t1-xh2-step0.md`, accepted by Dots at 17:16 UTC);
- the φ_c rule in code (written 2026-12-20, source notes §28, for Dots' review).

**Then the T1 request itself**, for Peter's yes, would be frozen and runnable as written: the
commit; every command in full with its inputs (the CAMB path, `--x-h2`, the φ_c rule); the patch
and diagnostic diff digests; the CAMB 2.0.5 run inside the IC checks (CAMB runs need Peter's own
yes, which the T1 yes would give); step 0 if approved; the paths written; the 6-hour cap with
an estimate that the whole request fits it, up to 8 cores, and the free space measured on each
filesystem before each step (the 22 GiB seen at T0 is context, not a go-ahead); each stop gate;
which failures stop for Peter and which take plan §6.2's fallback, as exclusive cases. Hard
stops for Peter, checked first: a build that does not link, a failed physical check (velocity,
energy or floor physics), no working digest mechanism, or a failed or inconclusive multi-rank
checkpoint test (which never makes the unpatched CPU-time path safe or authorizes it). Only once
none of those occurred does the patch's qualification decide: if any of floor tests 1 to 8 fails
its qualification criterion or test 9's missed affected mass is above 1% of the floored mass,
plan §6.2's fallback applies. And that T2 is not approved by it.

## Request 5: T1, the frozen request to build and run the correctness checks on yixin

**Approval it needs:** Peter's yes (plan §4; prep plan §6 item 6). This is the request Request 4
said would follow. Every item there is written and reviewed by Dots: the stop gates (HS-01 to
HS-23, Q-01 to Q-09), the compiled tracer cases HS-20 to HS-22, the CAMB live witness, the reader
and HS-19, the real-dump checks HS-23, the table-free Grackle check and step 0, and the φ_c rule.
The launch procedure (the preflight, the CAMB step, the durable records, the space floor and the
frozen values) is in source notes §38, revised for Dots' 2026-12-22 20:23 UTC review. Nothing has
been built or run for T1, and nothing was done on yixin for this write-up.

**Reviewed commit:** `ab23caad7d2f7386d5d8a07d59c4e127f5350af6` (all of `experiments/`). The code is run at this commit, named
again in Peter's approval and in the note to his local Claude Code; every step checks it
(`--commit ab23caad7d2f7386d5d8a07d59c4e127f5350af6`), and a later commit may change only files outside `experiments/`.

**What Peter's yes would cover, and nothing else:**
- adding one package to the approved venv, **setuptools 84.2.1**, a wheel pinned by its SHA-256
  `ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2`
  (`experiments/stg04_3d/venv/requirements-camb-build.lock`, digest
  `029e898ef7994799ff7a9e0f25c1e09beab264c80f87f79bd94c28ebbd0adc5c`), needed because CAMB's
  build imports it; the main lock `requirements-yixin.lock` (digest
  `e18d7691ad043892db933431a145e685626067d0eb70f67ded09576a6c854cfb`) is unchanged;
- building CAMB 2.0.5 on yixin with the pinned M07 script `experiments/m07/build_camb.sh`
  (it fetches CAMB 2.0.5 and forutils `6741ac4f` and checks both tarballs' SHA-256);
- fetching Enzo `7409c9a`, Grackle 3.4.0 `d70ea71` and MUSIC `e66441e` by commit, checked against
  source notes §1, and building Grackle, MUSIC, the one-zone driver and Enzo three times
  (unpatched; with the floor patch; and the test-only diagnostic build);
- every CAMB run inside stage A (IC check (c), the Grackle check and step 0);
- step 0 of the x_H₂ recompute plan (`runsheets/t1-xh2-step0.md`, design approved 2026-12-20
  17:06 UTC), run inside stage A;
- stage A's runs and, only if stage A's outcome is `stage_b`, stage B's floor tests 8 and 9, up to
  8 MPI ranks;
- this version of the floor patch, sha256
  `16c606c188b1b53f672ff940198f13390e4c58240272c55f4f5cc0572e73154f` (the installs named
  `af9793dc…`; the change is the CPU-time checkpoint fix of source notes §25 to §27), and the
  test-only diagnostic diff, sha256
  `ede3fe2b04ac04a5961ed3dcd98f2a8f9465e8d469d1b34a170bc934afe33e38`, never used in a run build;
- pushing the named result files below, and nothing else, to the branch `local/stg04-3d-t1`.
It does not approve T2, any further install, any clean-up or deletion, any extension or retry
past the cap, a CPU-time run with the unpatched binary, or anything leaving yixin beyond those
files.

**Who runs it:** Peter's local Claude Code on yixin, from a note in `tabilet/comms/to-local.md`,
from the repository root of a clean checkout whose code equals the reviewed commit, with the
approved venv's python. Each command runs only after the one before it exited 0. Steps hold the
attempt lock, so two never run at once.

**The commands, in order, as written:**
```
PY=/srv/kinet-data/renaissance/stg04-3d/venv/bin/python
CAMB=/srv/kinet-data/renaissance/stg04-3d/opt/camb/CAMB-2.0.5
C=ab23caad7d2f7386d5d8a07d59c4e127f5350af6
$PY -m experiments.stg04_3d.t1.run plan
$PY -m experiments.stg04_3d.t1.run camb --commit $C --execute
$PY -m experiments.stg04_3d.t1.run build --commit $C --camb-path $CAMB --x-h2 4e-10 --execute
$PY -m experiments.stg04_3d.t1.run stageA --commit $C --camb-path $CAMB --x-h2 4e-10 --step0 --execute
$PY -m experiments.stg04_3d.t1.run stageB --commit $C --camb-path $CAMB --x-h2 4e-10 \
    --phi-c <the phi_c stageA printed> --stage-a-sha256 <the digest stageA printed> --execute
```
- `plan` prints every command and changes nothing.
- `camb` refuses, before changing anything, an existing `opt/camb`, another setuptools version
  already in the venv, or a build directory outside the approved root. It installs the wheel
  with `--no-cache-dir --require-hashes --only-binary=:all: --no-deps`, runs the M07 script, and
  records the venv's package list before and after, `pip check`, the installed version, both
  lock digests, `camb/camblib.so`'s SHA-256 and the tree digest. Both commands share 30 minutes.
- `build` and both stages run only if `record-camb.json` is complete for the same commit and the
  same cap, and the CAMB library and tree are still those bytes. `camb` fails unless the venv's
  full package list, read before and after, differs only by setuptools 84.2.1. `build` retires any earlier attempt manifest,
  fetches and verifies the sources, builds, hashes each binary, checks that only the diagnostic
  build carries the diagnostic names, and only then publishes the attempt manifest.
- `stageA` prints its record's path and digest, its outcome and the chosen φ_c, and exits **0**
  only for `stage_b`, **3** for a stop for Peter (or any incomplete or unexpected result) and
  **4** for plan §6.2's fallback. Stage B is run
  only after an exit of 0, with the printed φ_c and digest; its gate checks both against the
  stored record. Stage B exits 0 when the patch is accepted, 4 for the fallback, 3 for a stop.
- `--x-h2 4e-10` is the initial x_H₂ at z = 200, read from Galli & Palla 2013 Figure 2; step 0
  checks how much it matters and reports, without changing it.

**A six-hour bounded attempt.** One cap, kept on disk from the `camb` step's start, covers every
step, check and pause. Six hours is the launch cutoff: nothing new starts after it, checked again immediately before
each launch and before each heavy in-process copy or digest. Stopping what
is running then takes at most 2 × 60 s plus 10 s per command (SIGTERM, SIGKILL, reaping), and the
record is written after that. The estimate (source notes §38) is **about 3.1 to 7.4 hours**, from the
dump layout and grid sizes, since nothing has been timed; there is a real chance that T1 stops at
the cap before stage B. At the cap nothing new starts, the running command's whole process group gets
SIGTERM and then SIGKILL, each with a bounded wait, the step's record is written with
`cap_reached`, and T1 stops for Peter. A command that runs past its own limit fails whatever its
exit status. Every descendant seen while a command runs, in its process group or not, is stopped
with it, and one that cannot be shown stopped stops T1. In-process native code (HDF5, NumPy,
CAMB) is stopped only when the call returns, so no exact bound is claimed there. There is no
extension and no automatic retry; running again needs his new yes.

**Records at every stop.** Each step's record (`record-<step>.json`) is written atomically before
anything else in the step (with the cap's start and deadline), and after every command, run,
judged part and stage B leg, and on any exit: a stop by the cap,
the space floor, a failed command or check, or an interrupt keeps what was done, marked
incomplete, with the cause. An incomplete stage is never marked complete; earlier records and
logs are kept beside the new ones.

**Space.** Writes go only under `/srv/kinet-data/renaissance/stg04-3d/` (`venv`, `opt/camb`,
`opt/build`, `opt/grackle`, `src`, `t1`) and the temporary directory. Before each step the
preflight measures each destination's own filesystem and stops if any is short of what the step
writes there plus a 2 GB floor (in GB of 10⁹ bytes: `camb` about 1.7, `build` 7.2, `stageA` 13.7,
`stageB` 7, spread over the destinations as source notes §38 gives). Every command also runs under
that floor on every destination it may write (`out`, `opt`, `src`, the venv, the temporary
directory and its own directory): it does not start, is stopped, and fails on completion, if
free space there falls below 2 GB, sampled every 5 s.
Inside stage A, HS-23 measures against its own allocation (`RESERVE_BYTES` 4,655,677,440,
`REST_OF_T1_BYTES` 6,000,000,000, `LEG_BYTES` 775,946,240). These are estimates with a factor 2
margin, not measurements. Kept on `/srv/kinet-data` through stage A: about 22.1 GB with the floor,
against `22G` (GiB, rounded) seen there on Dec 19, a margin of roughly 1 to 2 GB that the
preflight checks afresh. Nothing is cleaned up.

**Frozen values that are estimates.** `CHUNK_PHASES` (60, 30, 10, 30 and 120 s), basis
"estimated", set only the unbroken `chunk_64` leg's stop, 1275 s of Enzo CPU time inside 1800 s,
recorded as an estimated allowance, never a hard bound or a measurement; T1 records the measured
phases for T2. `SEAM_T_OFF` = 0.004 is a pinned staging estimate for HS-21, judged only on the
witnesses in the record. Neither is retuned after a run.

**Preflight before every step (run sheet step 0).** The reviewed commit and a clean tree; the
step's tools on the path; the CAMB layout; the approved venv with all 23 locked packages at their
versions; NumPy, SciPy, h5py, yt and yt_astro_analysis import; space as above, measured first;
then h5py writes a Fletcher32 dataset to a new file of its own, reads it back equal, and removes
only that file. A failure stops the step before it starts anything, with its record kept.

**What stops for Peter (exit 3, or a nonzero exit of `camb` or `build`).** Any of these ends T1
for a decision with Peter and Dots, and nothing after it runs:
- the commit check, the preflight, the CAMB build, a source check, a build or a link fails, or a
  required binary is missing; the cap runs out; the space floor stops a command;
- any of HS-01 to HS-23 is not exactly true: among them the write-time digest check (no working
  digest mechanism), the unchanged hydrodynamics, the IC checks, the tracer flows and leaf
  cases, the dump model, the multi-rank CPU-time checkpoint and reload (a failed or inconclusive
  result never makes the unpatched CPU-time path safe or authorizes it), the yt round trip, the
  reducer's tests and HS-19, φ_c frozen by the approved rule (no qualifying value, or an unusable
  test 4, stops here), the Grackle check, floor test 1's floor physics, and HS-23;
- in stage B, a pulse leg whose evidence is not complete (no or a malformed event log, no valid
  floor event in the window on either leg, no exposed tracer on the traced leg, a tracer missing, zero floored mass, a non-finite or absent
  fraction or verdict), or the floor acting outside the pulse window on either leg;
- a failed velocity, energy or floor-physics check.

**What takes plan §6.2's fallback instead (exit 4).** Only once none of the stops occurred: if any
of Q-01 to Q-09 fails (the diagnostic build's match and floor tests 1, 2 and 4 to 7), or in stage B,
with complete evidence, floor test 8 fails or test 9's missed affected mass is above 1% of the
floored mass. The patch is then not used in the main run and §6.2's fallback censoring applies.
The two lists are exclusive. A fallback authorizes nothing further: not T2, and not a CPU-time
run with the unpatched binary, which lacks the CPU-time fix.

**What comes back, and nothing else.** On `local/stg04-3d-t1`, with a `SHA256SUMS` file over them
and a reply in `to-duet.md`: `record-camb.json`, `record-build.json`, `record-stageA.json`,
`record-stageB.json` (those that exist), any `record-<step>-preflight.json` and
`record-<step>.prior-*.json`, the command logs `camb-*.log`, `fetch-*.log` and `build-*.log`, and
the `CMakeCache.txt` of each Grackle, Enzo and MUSIC build. The records carry each run's verdicts,
paths, digests and measured times, not the data. No dump, run directory, Enzo run log, IC file or
other file leaves yixin; if one is needed to read a result, I ask Peter first. I check every
digest before reading a result.

**What stays open after T1, for its record and T2** (none of these blocks T1): the live
`camblib.so` path and digest; measured phase times and resources; MPI rank ownership as seen;
the actual removal cycle in HS-21; interrupted-process evidence; and the native checks that only
real dumps can give (dark matter, refinement and chemistry in a production-mode dump), which T2's
sheet carries.

## Request 6: T1, second attempt after the Grackle configure fix

**Approval it needs:** Peter's yes, as for Request 5. T1's first attempt (Peter's yes at
2026-12-22 22:17 UTC) stopped in `build` at the first Enzo configure: Enzo's own
`FindGrackle.cmake` reads `GRACKLE_ROOT`, not the `Grackle_DIR` the frozen command passed (source
notes §39). Running again needs his new yes, and so does clearing the paths the first attempt
left.

**Reviewed commit:** `f9ed2b7773f298b2c7b504a734a3346403b6de6a` (all of `experiments/`), named again in Peter's approval and the
note; every step checks it (`--commit f9ed2b7773f298b2c7b504a734a3346403b6de6a`).

**What changes from Request 5, and nothing else:**
- the Enzo build option `-DGRACKLE_ROOT=/srv/kinet-data/renaissance/stg04-3d/opt/grackle` (added
  to the three Enzo configures; `Grackle_DIR` stays for the one-zone driver);
- after each Enzo configure, the build stops unless the cache names T1's own Grackle library and
  headers under `opt/grackle`;
- after the rest of the preflight passes, `build`, `stageA` and `stageB` launch two MPI ranks of
  `/bin/true` through the same guarded command path (cap, space floor, process tracking, bounded
  shutdown), with a 120 s limit and the log `t1/mpi-witness-<step>.log`, and stop unless that
  exits 0 (`mpirun --version` printed a missing help-file error in the first attempt). It shows
  only that `mpirun` launches; repairing MPI is not part of this request;
- first, the first attempt's directories are moved aside, deleting nothing, by the runner's own
  checked step (no other T1 process, the lock free, real directories on one filesystem, the
  destination absent; one rename each, each recorded in `archive-attempt-1.json`; any surprise
  stops it with nothing retried or undone). It and every executing step hold one stable lock,
  `t1-steps.lock` under the root and outside the moved folders, for their whole run, so neither
  can start while the other runs, and no step starts after an archive that did not complete:
  ```
  $PY -m experiments.stg04_3d.t1.run archive --archive-name attempt-1 --commit $C --execute
  ```
  It moves `t1`, `opt`, `src` and `t1-launch` into `attempt-1/`. The venv stays as it is (it holds
  setuptools 84.2.1 already, which the `camb` step accepts). Then `plan`, `camb`, `build`, `stageA`
  and `stageB` follow as in Request 5;
- the records come back in `experiments/stg04_3d/t1/record-yixin-attempt2/` on a new branch
  `local/stg04-3d-t1-attempt2`. Exactly these may return: `archive-attempt-1.json`; the step
  records `record-camb.json`, `record-build.json`, `record-stageA.json`, `record-stageB.json`
  (those that exist), any `record-*-preflight.json` and `record-*.prior-*.json`; the logs
  `camb-*.log`, `fetch-*.log`, `build-*.log` and `mpi-witness-*.log`; each Grackle, Enzo and MUSIC
  build's `CMakeCache.txt`; the `df -B1` readings of `/srv/kinet-data`, `/` and `/tmp` before and
  after; the process-table check; each step's output transcript and exit status; and a
  `SHA256SUMS` over them. No dump, run directory, Enzo run log, IC file or other file.
Everything else is Request 5 as Dots accepted it at 21:21 UTC: the commands in order with the new
commit, a fresh six-hour launch cutoff from the new `camb` step (estimate 3.1 to 7.4 hours, so it
may stop before stage B), the CAMB rebuild and setuptools wheel, step 0, stage B only after stage
A exits 0 with `stage_b`, the space floor and preflight, the stops and the fallback, the named
return files and nothing else leaving yixin, no retry, no clean-up beyond the move above, and no
T2. CAMB is rebuilt because its record must belong to the same commit and cap.

## Request 7: T1, third attempt after the second attempt's build faults

**Status:** accepted by Dots at 2026-12-23 01:45 UTC (review of `e25a1c8`, all 54 returned
hashes verified); awaiting Peter's yes. Dots' conditions: confirm the one-zone cache names T1's
static library and header from the real build, re-check space and old-run visibility before each
step, keep both archives, and stop on any failure.

**Approval it needs:** Peter's yes, as for Requests 5 and 6. The second attempt (Peter's yes at
2026-12-23 01:09 UTC) stopped in `build` at the one-zone driver's configure; the Grackle fix
worked and all three Enzo builds and MUSIC compiled (source notes §40). Running again, and
archiving the second attempt, needs his new yes.

**Reviewed commit:** `e25a1c8ac011174acbbba8a6da491bbfd0099459` (all of `experiments/`), named again in Peter's approval and the
note; every step checks it (`--commit e25a1c8ac011174acbbba8a6da491bbfd0099459`).

**What changes from Request 6, and nothing else:**
- the one-zone driver links T1's Grackle from `GRACKLE_ROOT` directly instead of through
  Grackle's CMake package, which fails on CMake 4.2.3, and it is built right after Grackle,
  before the Enzo builds; `Grackle_DIR` is no longer passed anywhere;
- the runner finds each Enzo binary in its worktree, `opt/src/enzo-<build>/bin/enzo`;
- the archive step names the stopped attempt's launch directory:
  ```
  $PY -m experiments.stg04_3d.t1.run archive --archive-name attempt-2 --launch-dir t1-launch-attempt2 --commit $C --execute
  ```
  It moves `t1`, `opt`, `src` and `t1-launch-attempt2` into `attempt-2/`, deleting nothing, with
  every check of Request 6. `attempt-1/` stays as it is, and the venv is unchanged;
- the saved outputs go in a new `t1-launch-attempt3/`, and the records come back in
  `experiments/stg04_3d/t1/record-yixin-attempt3/` on a new branch `local/stg04-3d-t1-attempt3`,
  with the same named files as Request 6, `archive-attempt-2.json` in place of
  `archive-attempt-1.json`, and the one-zone build's `CMakeCache.txt` added.
Everything else is Request 6 as Dots accepted it at 23:33 UTC: the order of commands, the
conditions after `archive`, a fresh six-hour launch cutoff from the new `camb` step (estimate 3.1
to 7.4 hours; `camb` and `build` took about 15 minutes in the second attempt), the MPI witness,
the stops and the fallback, nothing else leaving yixin, no retry, no clean-up beyond the archive,
and no T2.
