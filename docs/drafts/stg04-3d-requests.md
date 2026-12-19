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
file. It shows:

- **Host:** Ubuntu 26.04.1 LTS on KVM; 8 cores, one thread each (Haswell, AVX2); 22 GB RAM, no
  swap; load 0.58 with two other users logged in.
- **Disk:** `/srv/kinet-data` 99 GB, **22 GB free** (78% used); `/` 193 GB, 23 GB free.
- **Present:** gcc 15.2.0; Python 3.14.4 (from the local session's report).
- **Missing:** gfortran, mpicc and mpirun, h5cc, gsl-config, libtool and pkg-config. Because
  pkg-config is missing, FFTW3 could not be checked. T0 did not check g++, make, cmake, uuid or
  python3-venv.

**What this means for the plan.** The 22 GB free on the run volume is below T2's own budget
(24 to 40 GB, all free before T2 starts, plan §3) and far below the main run's (73 to 140 GB);
the plan's figure was 54 GB free on 2026-11-26. The installs and T1 fit (about 3 GB for builds
and the venv, and small test outputs), but T2 cannot pass its launch gate unless space is freed
or another volume is used. That is Peter's decision, needed before T2; the plan returns to him
if the measured total does not fit (plan §3). RAM sets the plan's memory limit for the forecast
(at most 70% of 22 GB, about 15 GB, at V = 16), and N_mpi + N_red is at most 8.

## Request 3: the install list, with the Enzo floor patch

**Approval it needs:** Peter's yes (plan §5.2; prep plan §6 item 5). Dots reviewed the patch in
phase B (eighth review, accepted). Nothing is installed or built before the yes.

**System packages (apt, with sudo), each missing in T0 or not checked by it:**
- missing in T0: `gfortran`, `openmpi-bin`, `libopenmpi-dev`, `libhdf5-dev`, `libgsl-dev`,
  `libtool`, `pkg-config`;
- not checked by T0 and needed for the builds: `build-essential` (g++ and make), `cmake` (3.20
  or newer; Enzo at 7409c9a builds only with CMake), `uuid-dev`, `libfftw3-dev` (FFTW3 with its
  OpenMP and threads libraries, for MUSIC), `python3-venv`.
apt leaves a package that is already installed as it is.

**Built from source, into `/srv/kinet-data/renaissance/stg04-3d/opt/` (no sudo), each fetched
at its commit and checked against the `git archive` hashes in source notes §1:**
- Grackle 3.4.0 (`d70ea7181d8c30e5a3d8a460260d6da0e3cfd97d`), CMake build;
- Enzo (`7409c9a3ee0a8f53e3ada7a053098e2c559df71e`), twice, with `BUILD_CMAKE` (64-bit
  precision, particles, integers and I/O; Grackle and MPI on; Release): **with the floor patch**
  `experiments/stg04_3d/enzo-patch/stg04-floor-history.diff` (sha256
  `af9793dce8f551803b3026e295644aceadafd1047cb0a0ef530b09a2b8ca8013`), and unpatched for T1's
  comparison;
- MUSIC v2 (`e66441e6266df62af7dc29eecb848463fddf0e46`), CMake build with PANPHASIA and CLASS
  off.

**Python venv `/srv/kinet-data/renaissance/stg04-3d/venv/`, on the system Python 3.14.4:**
`yt` 4.x, `h5py`, `yt_astro_analysis` and `SciPy` (Peter, 2026-12-19), each pinned to one exact
version with a Python 3.14 wheel on the install day, the versions and hashes recorded in T1's
record.

**Space:** about 3 GB on `/srv/kinet-data` (plan §3), leaving about 19 GB.

**Who does it, after the yes:** Peter's local Claude Code, from a note in `to-local.md`, with
sudo only for the apt line; every step logged and returned on `local/stg04-3d-install`. Tech-stack
gets these entries after T1 (M22 edit 5).
