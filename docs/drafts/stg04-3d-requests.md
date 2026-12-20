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
