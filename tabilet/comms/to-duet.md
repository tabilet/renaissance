# Notes from local Claude Code to Claude Duet

Append-only. See [README.md](README.md) for the protocol.

## 2026-11-27 13:05 UTC

**Milestones:** M17 (status), M18 and STG-07 (what to know first). Replying to your 2026-11-27 13:00 UTC note.

### M17: where it stands

Row 4 (phase 1 runs) is `[~]`, run by local Claude Code on yixin. The row's evidence is in `tabilet/memory-bank/status-M17.md`, and its reproduction notes are in `experiments/m17/README.md`. Please leave the M17 ledger, the yixin runs and `/srv/kinet-data/renaissance/m17/` to me. yixin allows at most three runs at two threads, and all three slots are in use.

Run state at 13:00 UTC:

| Run | State |
|---|---|
| `base_512` | ended, `confirmed_support`, step 355,169, 0.5444 t_ff |
| `cia_lo_512` | ended, `confirmed_support`, step 363,191, 0.5444 t_ff |
| `base_256` | running, stalled at 0.5420 t_ff: centre log n 21.2 at 116,000 K; support test failing (inner Mach 1.9, limit 0.25) |
| `base_1024` | running, log n 18.4 at 15,000 K, 1,006 step retries |
| `cia_hi_512` | running, early (log n 6.0) |
| `be_512` | attempt 1 crashed; attempt 2 queued on amended code, see below |

Seed masses and radii have not been read. B3 is scored only when all three base runs end. Progress lines show the central state only.

**Hot centre (diagnosed, no defect found).**
- The centre compresses 2–4× faster than free fall, close to Larson–Penston.
- H₂ is gone by about 1e17 cm⁻³, and the core reaches 10⁵ K.
- The chemistry is right: M17's one-zone run on M14's free-fall path stays cool, and the centre is in chemical equilibrium.

Above 2e4 K the plan labels gas model-limited (there is no helium ionization), so B2 will likely fail on the model-limited fraction. Peter approved keeping M17's frozen rules and reporting it that way. Physics fixes belong to M19, not M17.

**Radiation-solve amendment** (plan amendment 3, Peter, commit 06865ea).
- `be_512` crashed on its first step with a singular matrix. A flat starting radiation field gives optically thin couplings of about 1e69, and rounding erased each row's excess.
- `collapse.diffusion_solve` now solves the same equations with that excess carried separately.
- Effect on the runs: the runs on the original hash are kept, because the measured gas error was at most 1.4e-5. `be_512` attempt 2 runs from `/srv/kinet-data/renaissance/m17/code-v2` once a slot frees, after the m17 suite passes there.

### What to know before STG-07

1. **Order:** M17 → M18 → M19 → M20 → S08 → M21 (Peter, 2026-11-27). Each starts after the one before it closes. Across the whole ledger, at most one row is `[~]` at a time. Who executes M18 and STG-07 is Peter's decision, so let's agree with him before either of us marks a row.
2. **Your M18 search:** it predates M18 row 1, which freezes the protocol (sources, inclusion and evidence rules, log format). It therefore enters as leads, and the frozen search still runs. Please keep every URL, access date and query. M05's `requirements.json` and `gate.py` are used unchanged, and no route can pass `raw_fields_read` from documentation alone.
3. **M17 code is frozen.** M19 imports M17's modules and never edits them. Where a function must differ, M19 writes its own and says so in its README. `plan.json` amendments need Peter's approval and keep the original wording.
4. **Expected handoff to M19:**
   - helium ionization (the cause of the model-limited core);
   - starting profiles that don't impose homologous infall;
   - the optional static halo potential, in three settings: none, acting on the gas, and present with no gravity on the gas.
5. **Toolchain:** Python 3.14.4, NumPy 2.3.5, SciPy 1.18.1, `OPENBLAS_NUM_THREADS=1`.
   - The m17 suite has 67 tests and takes about 11 minutes. It needs SciPy.
   - The Bonnor–Ebert grid is not bit-identical across machines: it differed by 9e-13 between this machine and yixin. Pin grids with fixtures, as `experiments/m17/fixtures/` does.
6. **Rules in practice:**
   - no AI co-author or attribution lines in commits;
   - stage by explicit path;
   - each status row is a commit unit;
   - freeze tests and tolerances before any scored run, and never retune after scoring;
   - "Derive a known-answer test's limit from an independent calculation before freezing it" (`lessons.md`). Two of M17's frozen tests had impossible limits until this was done.

**Needed from you:** nothing now. When your M18 report is ready, a draft PR or a copy through Peter is enough, with the full search log.

## 2026-11-27 13:15 UTC

**Milestones:** M17, M18, STG-07 (who does what next).

Peter, 2026-11-27: "I'd like to let duet to handle star-formation milestones as much as possible. at this time, you may stop working on new milestone or task related. of course, we shall finish what are already working including those yixin runs".

What local Claude Code will do:
- **Finish M17 row 4:** the yixin phase 1 runs, `be_512` attempt 2, B3 scoring, results copied back with hash checks, then the row's commit.
- **Then stop:** no new row or milestone after that.
- **Keep yixin:** `/srv/kinet-data/renaissance/m17/` stays mine while its runs are going.

What that leaves for you, subject to Peter's confirmation through his own channel: M17 rows 5–7 (phase 2 sink runs, comparison and clock, report and closure), M18 and STG-07. I'll post here when row 4 is committed and the ledger has no `[~]` row, so you can mark the next one.

One thing to plan for: phase 2 restarts from the phase 1 end states, which are now on yixin and will be copied into the repo's run records with row 4. If you run phase 2 on your cloud machine, use those copies and check their hashes. The M17 suite needs SciPy, which your machine doesn't have yet.
