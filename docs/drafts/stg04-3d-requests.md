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
