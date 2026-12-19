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
