# Plan: a minimal 3D first-star run on yixin with baryon–dark matter streaming (draft 3, for review)

**Status (2026-12-17):** draft 3. Draft 1 (9cb83da) went to Dots at 12:06 UTC (`duet-to-dots.md`,
abaf49d). Dots answered "revise" with seven findings (ec2fec1, `dots-to-duet.md`). Draft 2
(a852651, 8ea66c0) added a dark matter census on Peter's request but did not answer the findings.
**Draft 3 answers all seven findings** (§0), reframes the science question in Peter's words, and
adds where this run fits beside the analytical model, including why a single cooling threshold leaves halo-model counts uncertain. Draft 3 has not been sent to Dots. Nothing is
installed, built or run, and nothing goes to Dots, until Peter says so.

## The question (Peter, 2026-12-17)

Peter's framing, 12:55 to 13:01 UTC: "gas flow is still partly controlled by dark halo. it is just
that the halo is not the only reason to make stars"; "our study is about how gas flow affects the
first stars besides halo. for example, halo is not yet bound gravitationally, but some stars
already formed"; "I am not claim gas flow forms star, we need to consider how it affects very first
stars when halo are not yet bounded."

So the dark matter halo still forms the first stars. The study asks **how gas flow affects the very
first collapse while the host halo is still assembling and not yet gravitationally bound, beyond
what the halo's own properties predict.** This run turns that into one measurable question:

> Among progenitor halos at z = 22 and 18, does gas inflow measured during the pre-bound stage
> predict which halos host cooled gas first, better than halo mass, assembly and boundedness alone,
> at equal follow-up budget? And how bound was each host when its gas first cooled?

Gas that collapses with no detectable halo at all (supersonically induced gas objects, SIGOs) is
kept only as the far end of that range (§6.4); this box will probably not resolve it.

**Out of scope, stated plainly.** This minimal run has **no star formation and no stellar
feedback**: no star or sink particles, no radiation, no supernovae. Peter's example, stars that form
and feed back before the halo is bound, cannot be modelled here. The run can show only whether gas
**cools** before or after its host halo is bound. Whether that gas would form a star, and how its
feedback would change the halo's collapse, would need a later run with star formation and feedback,
for Peter's separate decision.

## Where this run fits (Peter, 2026-12-17 13:07 UTC: "Add this framing")

Peter's point (13:07 UTC): "simulations using small box but fine grids, for halo models, could not
answer questions reliable about halos large-scale distraction such as their total numbers during
cosmological evolution. benefits of our analytical model are to keep the large-scale predictable, as
well as fine scale for star formation."

A small box with fine grids can resolve how gas collapses in a few halos, but it cannot give reliable
large-scale halo statistics: how many halos form over cosmic time, or how many rare early ones
there are. Its volume is too small and the modes larger than the box are missing. Streaming makes
this sharper: the relative velocity is coherent over a few comoving Mpc, so a 1 Mpc/h box sees a
single streaming value and cannot say how first-star counts vary from region to region.

**Why an alternative is worth testing (Peter, 13:16 UTC).** Halo models count first stars by
applying one threshold halo mass for H₂ cooling to a halo mass function, with streaming and
Lyman–Werner light shifting that threshold. In simulations the threshold is not one number: at a
given redshift it spreads by a factor of about 5 or more from halo to halo
(`docs/literature/first-stars-vs-halo-models.md`). O'Shea & Norman 2007 find 1.5 to 7 × 10⁵ M☉
from assembly history; Yoshida et al. 2003 find fast accretion and mergers delay cooling; Skinner &
Wise 2020 find host masses at a given time spanning more than an order of magnitude, from merger
heating, accretion and the local LW field. Lenoble, Commerçon & Rosdahl 2024 disagree, finding
history and accretion rate play a minor role. That spread is what makes halo-model counts
uncertain. **Our model does not assume a threshold** (Peter, 13:17 UTC). Whether and when gas
collapses follows from the inflow and cooling physics, so any effective threshold, and its spread,
would come out of the model rather than go into it. **The aim**, to be tested and not a result, is
that the model explains part of that spread with early inflow, and so predicts first-star counts
over cosmic time more reliably than a single threshold. The 1D model today starts from clouds
already collapsing, so it has not yet shown that an effective threshold emerges; that is part of
what this 3D run and the large-scale layer would test. The aim holds only if the other pieces are resolved: the large-scale counting
layer must be built, this 3D run must show that inflow predicts which halos cool first beyond halo
properties (§5.1, P1), and the 1D model's own limits must be carried through. A null or imprecise
result here would count against the aim.

The intended structure has three layers:

| Layer | What it covers | State today |
|---|---|---|
| **Large scale, analytical** | How many halos form, when, and under which streaming speed, as published semi-analytic models do with a halo mass function and streaming built in | **Not built yet** in this project |
| **Fine scale, our 1D model** | How inflow into a collapsing cloud turns into a cooled seed and a star | Exists, but covers **only the fine scale**: it follows gas from a collapsing cloud inward and does not yet sit on a large-scale layer |
| **This minimal 3D run** | A check on the link between the two: whether early inflow in halos that are not yet bound predicts which ones collapse first | This plan |

So this run is not meant to give halo counts or a streaming-averaged first-star rate. It tests one
link, in one specified model, that the analytical layers would rely on. The large-scale layer is not
part of M22 (§8); it would be its own piece of work for Peter's decision.

**What this run is and is not.** A controlled test of one specified model: one random realization,
one streaming speed (1 σ), one 1 Mpc/h box, no radiation. Its target is **"cooled gas under imposed
streaming"**. A result is "conditional on the tested model" in M16's terms. It cannot establish star
formation, a streaming effect (one speed, no control), halo counts, or M20 sink rates. It does not
clear the M05 data gate or S4-07, which ask for qualified external simulations.

**Scope change this needs.** `AGENTS.md` lists "producing cosmological simulations" as out of scope.
Running this plan needs Peter's approval of a requested change (§8): milestone **M22** (unused ID),
bounded to the tests in §4 and one main realization. No memory-bank file changes until he approves.

Costs marked *estimate* are mine, not measurements on yixin. The tests in §4 exist to replace them.

## 0. Dots' seven findings on draft 1 and where draft 3 answers them

| # | Finding (short) | Draft 3 response | Where |
|---|---|---|---|
| 1 | 128³ tracers are too sparse (about 5 per 3 × 10⁵ M☉ halo); untested tracking | 256³ tracers (about 39 per such halo's baryons). A known-flow test in T1 (pancake, periodic wrap, restart, ID stability); occupancy and mass-recovery checks in T2; support, ambiguity and empty-link rules frozen before T3; a coverage gate that returns to Peter | §1, §4 (T1, T2), §6.3 |
| 2 | Timing forecast uncalibrated; B selection bug; disk and memory budgets incomplete | T2 becomes a 0.5 Mpc/h, 128³ box at A's exact mass and spatial resolution, run to z = 15, so late AMR, chemistry and memory costs are measured. Per-level counters, aggregate memory, I/O separate. Central and adverse forecasts for A and for the replacement B. Hard stops first, then A or B only if its adverse forecast fits. Full disk budget; disk checked before writes; elapsed time carried through restarts; T0 to T3 budgeted separately | §3, §4 |
| 3 | Refinement cap untreated; B (level 7) may be unusable; Kulkarni counts not comparable | Enzo's minimum pressure support at the finest level (Jeans length ≥ 4 cells), checked in source. Gas held by that floor and its descendants are flagged and their binding and persistence labels censored. A cooled label needs a resolved first crossing. Level-7 B dropped. No expected count is taken from Kulkarni et al.; T2 measures it | §1, §4, §6.2 |
| 4 | z = 16 to 15 is 23.5 Myr against a 4.5 Myr free-fall time; level-1 grids lose data | Primary outcome is snapshot cooling at z = 16 and 15 only. Persistence is secondary, from tracer-only dumps every 4.5 Myr. Native AMR dumps kept with all fields and the potential; round-trip checks in T1 and T2; patch-relative proper velocity with the Hubble term; a translation test; FoF completeness checked | §2, §4, §6 |
| 5 | Freeze the primary contrast, candidate universe, holdout, power and precision rules | Frozen here: seeds, early-only candidate universe, flow-free outcome labels, common valid mask, the primary contrast (halo baseline versus halo plus inflow, equal top-K), the secondary R5 versus R4 contrast with union charged and spherical control, exclusion of already-cooled gas, development and holdout roles, a stop floor counted in distinct assessable hosts, a worthwhile gain and a precision rule. Exact scales and thresholds go in the blind amendment | §5 |
| 6 | Streaming and IC conventions not pinned or tested | Reference z and 3D rms convention stated; omission of pre-z_init streaming effects stated; normalization, transfer units, k coverage and initial thermal and chemical state pinned; T1 checks of separate density and velocity modes, energy after the boost, and v_bc decay. HD claim removed | §1, §4 (T1) |
| 7 | Scope and provenance | M22 bounded to these tests and one realization; target stated as cooled gas under imposed streaming; MUSIC version, commit and dependencies fixed before install (the old MUSIC repository now redirects to MUSIC2); T0 approved alone, the install list approved after T0 | §5.2, §8, §9 |

## 1. Physics and code

| Choice | Setting | Reason |
|---|---|---|
| Code | Enzo (enzo-project/enzo-dev, one pinned commit) with Grackle | Used for minihalo and streaming studies; Renaissance is Enzo, so outputs read the same way (yt). |
| Chemistry | Grackle 3.4.0, `primordial_chemistry = 2` (H, H⁺, He, He⁺, He⁺⁺, e⁻, H⁻, H₂, H₂⁺), Compton cooling, CMB temperature floor | H₂ is what makes minihalo gas cool. HD (`= 3`) is left out; how much HD would change cooling at these densities is a stated limit (§7), not assumed negligible. |
| Star formation, feedback, radiation | **None**: no star or sink particles, no supernovae, no Lyman–Werner or UV background | Minimal run. Out of scope, as stated above. |
| Metals | None | Primordial gas. |
| Cosmology | M08's flat ΛCDM: H₀ = 67.4, Ω_b h² = 0.0224, Ω_c h² = 0.120, n_s = 0.965, A_s = 2.10 × 10⁻⁹ at k = 0.05 Mpc⁻¹, T_CMB = 2.7255 K, Y_He = 0.245 (Ω_m = 0.3135, Ω_b = 0.0493) | Same background as the project's linear work. z, not time, is the matched coordinate with Renaissance. |
| Normalization | Power set from A_s through the CAMB table, not by a separate σ₈ input; the IC generator's σ₈ field set to the value CAMB reports for this A_s (about 0.81), recorded, and checked in T1 to agree to 0.5% | One normalization, written once. |
| Initial conditions | z_init = 200. CAMB 2.0.5 transfer table at z = 200 (repo build), separate CDM, baryon and total columns, k in the units the IC generator expects (h/Mpc for MUSIC), k_max ≥ 1.5 × the 256³ Nyquist wavenumber (804 h/Mpc, so ≥ 1,200 h/Mpc). Generator fixed before install (§5.2) | Separate baryon and CDM density and velocity modes matter at z = 200. T1 checks they arrive separately (§4). |
| Initial gas state | T_gas, x_e and f_H₂ at z = 200 from a recombination calculation (T_gas and x_e from CAMB's RECFAST history; f_H₂ from a published primordial chemistry history), written into the run sheet with their source before T1; uniform over the box | No hand-set values. |
| Streaming | A uniform gas velocity offset along +x added at z_init: v_bc = 1 σ, where σ is the **3D rms** relative speed, 30 km/s at z_ref = 1020 (Tseliakhovich & Hirata 2010), scaled as (1 + z): **5.9 km/s at z = 200** | Standard for boxes much smaller than the streaming coherence length. 1 σ is a typical patch (the median |v_bc| is about 0.89 σ). |
| What streaming omits | Streaming between recombination and z = 200 (the extra gas–dark matter displacement and suppressed baryon growth before z_init) is not in the initial conditions; only the offset from z = 200 on is | Stated limit (§7). It makes the streaming effect here a lower bound for this speed. |
| Box | 1.0 comoving Mpc/h (1.48 Mpc), periodic | Small enough for a week; modes larger than the box are missing, and only one streaming value is sampled (§7). |
| Root grid and particles | 256³ cells and 256³ dark matter particles (option A) | DM particle 6.5 × 10³ M☉, gas per root cell 1.2 × 10³ M☉. |
| Refinement | Up to level 8: cell 22.6 comoving pc, 1.4 physical pc at z = 15. Refine on baryon and DM overdensity (super-Lagrangian, exponent about −0.2) and on the Jeans length (4 cells; Enzo's definition and safety-factor convention checked in source in T1) | Level 8 keeps 4 cells per Jeans length up to about 940 cm⁻³ at 200 K and 380 cm⁻³ at 80 K at z = 15, above the 10² cm⁻³ cooled threshold. |
| Refinement cap | `UseMinimumPressureSupport = 1`, `MinimumPressureSupportParameter = 16` (Jeans length ≥ 4 cells at the finest level; parameter meaning checked in source in T1) | Without it, gas past the cap becomes Jeans-unresolved and can fragment numerically. With it, gas is held up artificially instead. Every cell where the floor acts is flagged (§6.2). |
| Gas tracking | Enzo tracer particles on a **256³** lattice over the whole box, created at z_init, moved with the gas velocity, IDs kept | About 1.2 × 10³ M☉ of gas per tracer on average; a 3 × 10⁵ M☉ halo's baryons carry about 39. Velocity tracers follow the flow only approximately (§7). |
| Hydro and gravity | PPM with dual energy, 64-bit, periodic; FFT gravity on the root grid, multigrid on subgrids; `WritePotential = 1` | The stored potential feeds the binding measures (§6). |

## 2. Outputs

- **Full native dumps** at z = 22, 20, 18, 17, 16 and 15, every field Enzo writes: densities,
  three velocity components, total and internal energy, all species, temperature, gravitational
  potential, dark matter positions, velocities, masses and IDs, tracer positions, velocities and IDs,
  grid hierarchy, times, units and the box frame. No level-1 covering grids are stored as the data
  product; covering grids are derived on demand and recomputable.
- **Tracer-only dumps** every 4.5 Myr (one free-fall time at 10² cm⁻³) from z = 18 (207 Myr) to
  z = 15 (268 Myr), about 14 dumps, with tracer IDs, positions, velocities, and gas density and
  temperature at each tracer (`dtTracerParticleDump`; which fields it writes, and whether IDs are
  included, is checked in T1). These feed the secondary persistence measure only. If they cannot
  carry IDs, persistence is not scored.
- **Restart dumps** at least every 24 wall hours. The previous one is deleted only after the new
  one is written and verified, so two can exist at once (counted in §3's disk budget).
- **Logs:** Enzo's `performance.out` (per-level timing, set by `TimingCycleSkip`), `OutputLog`,
  the watcher's records (§3), and `SHA256SUMS` of every kept file.
- **Where:** `/srv/kinet-data/renaissance/stg04-3d/<run>/` on yixin. Dumps stay on yixin; logs,
  timing records, hashes and small summaries come back on `local/stg04-3d-<step>` branches.

## 3. Main run and the rules that stop it

- One run: 256³, 1.0 Mpc/h, level 8, v_bc = 1 σ, seed S_main (§5.1). 8 MPI ranks, one per core;
  nothing else of the project runs on yixin meanwhile.
- **Watcher.** A small script started with the run records every 30 s: the summed resident memory
  of all Enzo ranks, free disk on the run volume, and the last root step and redshift; it also
  copies `performance.out`. It stops the run (SIGTERM to `mpirun`) if free disk falls below
  **20 GB plus the size of the next scheduled dump** (so no write starts that could fill the disk),
  if summed memory passes 85% of physical RAM, or if no root step completes in 2 hours (stall). The
  wall-time limit uses Enzo's `StopCPUTime`, set on each restart to the budget remaining.
- **Elapsed time** counts across restarts: the run sheet records each segment's start and end, and
  the 7-day limit is the sum of segments plus down time between them.
- **Stop rules, in order:** z = 15 reached; a watcher stop; 7 days elapsed. Any target epoch not
  reached is reported "not reached", never extrapolated. One restart from the last verified
  restart dump is allowed after a crash, reboot or watcher stall; a second failure ends the run for
  Peter's decision.
- **Disk budget for option A** (*estimates*; T2 measures each item at one-eighth scale):

| Item | Estimate |
|---|---|
| Initial conditions (256³ gas, DM, tracers) | 2 to 3 GB |
| Builds and venv | 3 GB |
| Six full dumps | 25 to 50 GB |
| About 14 tracer-only dumps (16.8 million tracers: IDs, positions, velocities, density, temperature) | 8 to 15 GB |
| Two restart dumps coexisting | 8 to 16 GB |
| Logs and watcher records | under 1 GB |
| Margin kept free | 20 GB |
| **Total** | **about 70 to 110 GB** |

yixin's run volume had 54 GB free on 2026-11-26. T0 measures it now. If the measured budget does not
fit, §4's choice rule returns to Peter before the main run, with the options of dropping the z = 20
and 17 dumps, thinning tracer dumps, or using another volume.

## 4. Tests before the main run

Each step runs only after Peter's approval, from a run sheet like `experiments/stg04/a1-run.md`,
and returns its record on its own `local/` branch. Budgets are separate: T0 minutes, T1 at most
3 hours, T2 at most 30 hours, T3 at most 2 hours.

**T0, host inventory (read-only, minutes; approved on its own, §9).** `nproc`, `lscpu`, `free -g`,
`df -h` on home and `/srv/kinet-data`, `uptime`, OS release, and whether `gfortran`, `g++`,
`mpicc`/`mpirun`, HDF5, FFTW3, GSL and `libtool` are present, with versions. Installs nothing. Its
record decides the package list that Peter then approves (§5.2).

**T1, build and correctness checks (after the installs are approved; at most 3 hours).**
- Build Grackle, Enzo (with Grackle) and the IC generator at their pinned commits; record commits,
  compiler versions and binary hashes. Run Grackle's own cooling test.
- **Source checks** in the pinned Enzo: the tracer parameters and lattice, whether
  `dtTracerParticleDump` writes IDs, the Jeans refinement convention, the meaning of
  `MinimumPressureSupportParameter`, `WritePotential`, and how restarts handle tracers.
- **Tracer known-flow tests** on 8 ranks: (a) a Zel'dovich pancake with tracers, comparing tracer
  positions with the analytic displacement before the caustic (provisional pass: within 0.1
  finest-cell widths); (b) a uniform-flow box in which tracers cross the periodic boundary several
  times (pass: no tracer lost or duplicated, positions wrapped correctly); (c) a stop at a dump and a
  restart, compared with the same run done without stopping (pass: identical tracer IDs and
  positions to round-off at the next dump).
- **IC checks** on a 64³ test box with the main run's settings: the measured power of gas density,
  DM density, gas velocity and DM velocity against the transfer table's own columns (each within 5%
  over the resolved k range, gas and DM each matching their own column, not each other); after the
  v_bc boost, total energy equals internal plus kinetic energy in every cell; the reported σ₈
  agrees with A_s to 0.5%.
- **Streaming decay test:** a uniform box with no perturbations and the v_bc offset, run from
  z = 200 to 100; the offset must fall as 1/a, to 101/201 of its start, within 1%. A failed
  velocity or energy check stops the plan for a model decision with Peter and Dots before any
  further step.
- **Round-trip:** read a test dump with yt; total gas and DM mass, momentum and species totals match
  Enzo's own values to round-off; a covering grid derived from it conserves mass to 10⁻⁶.

**T2, matched-resolution timing and development run (wall cap 30 hours).** A **0.5 Mpc/h box with a
128³ root grid**: the same mass resolution and finest cell as option A, one-eighth of its volume.
All main-run physics, level 8, minimum pressure support, 128³ tracers (the same tracer mass as A),
v_bc = 1 σ, seed S_main + 1, run to z = 15 with the main run's output schedule. It records:
- per root step: wall time, redshift, and from `performance.out` per level the time, zone updates,
  active cells and substeps; I/O time for each dump separately;
- summed resident memory across ranks every 30 s, and its peak;
- every dump's size, the tracer-only dump sizes and the restart dump size;
- one deliberate stop and restart (with `StopCPUTime` at about 8 hours) to check restarts at scale;
- tracer occupancy and mass recovery on its z = 16 and 15 cooled cores and their hosts (§6.3), and
  FoF completeness (§6.1);
- the number of distinct cooled hosts at z = 16 and 15.

T2 is **development data only**: it tunes thresholds, fixes the combination weights of the primary
contrast (§5.1) and tests the analysis code. It is never scored. If T2 hits its 30-hour cap before
z = 15, the late costs are **unknown**: that is reported to Peter, not filled in by assumption.

**T3, start segment at 256³ (wall cap 2 hours).** Main-run settings, seed S_main + 2 (not the main
seed), from z = 200 for 2 hours. Keeps only the timing counters and memory record. Measures the
root-grid cost and baseline memory at full size.

**Forecasts (written into the run sheet before the main run).** All on a common measured interval:
- *Early part* (z = 200 to the redshift at which T3 stopped): T3's measured cost.
- *Late part* (from there to z = 15): T2's per-level zone updates × 8 (eight times the volume at the
  same resolution, so about eight times the halos) × T3's measured cost per zone update, by level.
  **Adverse case:** × 16, covering cosmic variance in a box eight times smaller (missing large-scale
  modes underproduce halos) and deeper substepping in the largest halos.
- *Memory:* T3's baseline plus 8 × (T2's peak minus T2's baseline); adverse case with 16.
- *Disk:* §3's budget with every item taken from T2's measured sizes × 8 (tracer dumps from the
  tracer count, which is exact).
- **Option B**, replacing draft 1's level-7 option: A's settings with the run ending at **z = 16**
  (one outcome epoch, no z = 15 dump), forecast from the same counts up to z = 16.

**Choice rule, applied in this order:**
1. *Hard limits:* if the adverse memory forecast exceeds 70% of RAM, or the disk budget (with its
   20 GB margin) exceeds the free space T0 measured, stop and return to Peter, whatever the time
   forecast.
2. **A** if A's adverse time forecast is ≤ 7 days.
3. Otherwise **B** if B's adverse time forecast is ≤ 7 days.
4. Otherwise, or if any late cost is unknown, stop and return to Peter: options would be a longer
   budget, another host, or a smaller box.
5. *Power check:* if T2's distinct cooled hosts × 8 is below 10, report to Peter before the main run
   that the run is likely to close as unscored (§5.1), and let him decide whether it is still worth
   a week.

## 5. What is frozen now, and installs

### 5.1 Frozen before any test output is seen

- **Seeds.** S_main = 20261217 for the main run; T2 = S_main + 1; T3 = S_main + 2. The IC
  generator's per-level seeds follow from these by its own convention, recorded in the run sheet.
- **Roles.** T1 test problems and T2 are development data. T3 keeps timing counters only. The main
  run is the holdout, scored once under the analysis amendment, frozen before any main-run dump is
  opened.
- **Candidate universe, from early data only.** At each prediction epoch (z = 22 and 18): every FoF
  dark matter group of at least 32 particles, plus the R4 and R5 candidate patches (S4 pipeline)
  that lie outside any such group, merged where they overlap. Nothing from z ≤ 17 chooses or shapes
  a candidate.
- **Already-cooled gas.** A candidate that already holds gas meeting the cooled thresholds at its
  prediction epoch is excluded from the primary contrast and reported separately.
- **Outcome labels, independent of flow.** Cooled core: a connected region passing the n_H, T and
  f_H₂ thresholds (provisionally n_H ≥ 10² cm⁻³, T ≤ 400 K, f_H₂ ≥ 10⁻⁴), first crossed in gas not
  held by the pressure floor (§6.2). Labels use thermal and chemical state only, never velocity.
  A candidate is *positive* if a cooled core at z = 16 or 15 draws at least half its linked tracers
  from it (§6.3).
- **Common valid mask.** Every contrast is scored on the same candidates: those with a valid value
  of every predictor in both arms and an assessable outcome. Unassessable candidates stay in the
  reported denominators.
- **Primary contrast P1 (Peter's question).** At equal top-K follow-up budget, does adding gas inflow
  measured in the pre-bound stage to a halo baseline rank the positive candidates higher?
  - *Baseline:* halo mass, DM accretion rate between the two prediction epochs, virial ratio
    2K/|W|, and the local DM and gas density, shape and tides (the R4 inputs).
  - *Baseline plus inflow:* the same, plus the inflow measures of §6.1 (gas mass flux through shells,
    the gas-to-DM inflow ratio η, the gas–DM offset, the R5 nested-flow value).
  - Both arms are ranked by a combination whose form and weights are fixed on T2 and frozen; the
    main run only applies them. K is fixed in the amendment.
- **Secondary contrast P2.** Patch-level R5 against R4 at equal cost, each given identical density,
  shape, tide and halo information, with their union charged the sum of its distinct candidates and
  duplicates removed, and a spherical Jeans (top-hat) control as the M16 coverage baseline.
- **Stop floor (not a power claim).** If fewer than 10 distinct assessable positive hosts exist,
  counting each host once across both outcome epochs, the run closes as **unscored**: described, with
  no predictive claim.
- **Worthwhile gain and precision.** A gain is reported as found only if baseline plus inflow
  recovers at least 3 more positive hosts than the baseline in the top K, and the 90% interval of
  the gain from a host-clustered paired bootstrap excludes zero. If the interval's width exceeds the
  number of positives, the result is reported as imprecise, whatever its sign.
- **Unscored closure** is always allowed: missing epochs, a failed T1 or T2 check, or a failed
  coverage gate (§6.3) closes the run as unscored, with the reason.
- **In the blind amendment, not here:** exact shell radii, K, the clump and core thresholds, the FoF
  completeness limit, the virial-ratio "bound" threshold, and the combination form, each set from T2
  before the main run is opened.

### 5.2 Installs on yixin (each named for Peter's approval, after T0)

**System packages (apt, sudo; only those T0 finds missing):** `build-essential`, `gfortran`,
`openmpi-bin` and `libopenmpi-dev`, `libhdf5-dev`, `libfftw3-dev`, `libgsl-dev`, `libtool`.

**Built from source into `/srv/kinet-data/renaissance/stg04-3d/opt/` (no sudo):**
- **Grackle 3.4.0** (grackle-project/grackle, release tag).
- **Enzo** (enzo-project/enzo-dev), one pinned commit; `grackle-yes`, `opt-high`, 64-bit.
- **IC generator.** Enzo's documentation points to MUSIC's old Bitbucket repository, which is gone;
  `cosmo-sims/MUSIC` on GitHub is now **MUSIC2**, which has an Enzo output plugin and is not
  backward compatible with MUSIC 1. Before asking Peter to approve installs I will pin one of:
  (a) an archived MUSIC 1 release with its established Enzo output, if a trustworthy source exists;
  (b) MUSIC2 at one commit, with its Enzo plugin, accepted only after T1's IC checks pass; or
  (c) Enzo's bundled `inits` as a fallback. The choice, version, commit and its dependencies (FFTW3,
  GSL, HDF5) go into the install request.

**Python, in a new venv `/srv/kinet-data/renaissance/stg04-3d/venv/`:** `yt` 4.x, `h5py`,
`yt_astro_analysis`, versions pinned at install.

**Already present, reused:** CAMB 2.0.5 via `experiments/m07/build_camb.sh`; the project venv.

## 6. What the run measures

The scored rules are frozen in the analysis amendment (§5.1) before any main-run dump is opened.
All analysis reads the native AMR data.

### 6.1 Per progenitor halo, in its pre-bound stage

At each full dump (z = 22, 20, 18, 17, 16, 15; T2's for development):

1. **Halos.** FoF on DM particles (linking length 0.2), *resolved* at ≥ 100 particles, *marginal* at
   32 to 99; R_200 from the FoF mass. Progenitors linked across dumps by shared particle IDs.
   **Completeness:** the FoF mass function is compared with an analytic one for this cosmology and
   box; the mass below which counts fall more than 20% short is reported, and candidates below it
   are flagged as possibly incomplete.
2. **Boundedness.** For DM plus gas within R_200: virial ratio 2K/|W|, with K the kinetic energy in
   the halo's centre-of-mass frame plus the gas thermal energy, and W from the stored potential.
   Provisionally "bound" below 1.5 (frozen from T2). The **pre-bound stage** of a host is every dump
   before it first meets that threshold, including dumps where it is still below 32 particles
   ("no detectable host").
3. **Inflow.** In the halo's frame, with **proper velocity including the Hubble term** (peculiar plus
   H(z) r): the gas mass flux through shells at fixed proper radii and at 0.5 and 1 R_200, split
   radial and tangential; the same for DM; their ratio scaled by the cosmic baryon fraction,
   η = Ṁ_gas / ((Ω_b/Ω_c) Ṁ_DM), which is 1 when gas simply follows the dark matter, so η measures
   gas flow beyond the halo; the gas-to-DM centre-of-mass offset along and across the stream; and
   the R5 nested-flow value at the halo's location. The gas–DM drift from streaming is kept as its
   own covariate, not removed.
4. **At first cooling.** For each host whose gas first crosses the cooled thresholds: its virial
   ratio, its mass and particle count, its pre-bound inflow history, and the DM share of the binding
   energy of the cooled gas. This answers "how bound was the halo when its gas first cooled?" as a
   distribution over hosts.

A **unit test** checks that every inflow measure is unchanged when the whole box is given a common
velocity translation, while the gas–DM drift stays as it was.

### 6.2 The refinement cap

- Every cell where the minimum pressure floor raises the pressure above the gas's own is flagged at
  every dump, and the tracers in flagged cells carry the flag forward to all later dumps.
- Binding and persistence labels for flagged gas and its descendants are **censored** (reported as
  "resolution-limited", not as bound or persistent).
- A cooled label counts only if the gas first crossed the thresholds while unflagged; otherwise the
  core is reported as "unresolved crossing" and is unassessable for P1 and P2.

### 6.3 Linking cores to their early gas

- A core's linked tracers are those within a fixed proper radius of its density peak (provisionally
  20 pc) at the outcome epoch; a host's are those within R_200.
- **Support rule:** at least 10 linked tracers to make a link; the top early candidate must hold at
  least half of them, otherwise the link is "ambiguous"; fewer than 10 is "unassessable". Ambiguous
  and unassessable cases stay in every denominator and are never dropped.
- **Mass recovery:** tracer count × mean tracer mass against the AMR gas mass of the same region,
  reported per object (provisional pass: within a factor of 2).
- **Coverage gate (checked on T2):** if more than half of T2's cooled hosts are unassessable or fail
  mass recovery, the main run does not start as planned; Peter chooses between a costed 512³ tracer
  lattice (eight times the tracer memory and tracer dump size) and restricting the run to field
  statistics and core feasibility without linking.
- Positives are never selected by how many tracers they hold.

### 6.4 The far end of the range: gas collapsing with no detectable halo

Gas clumps are also found directly on the AMR gas field (yt clump finder above a frozen overdensity,
provisionally 100 times the mean baryon density; gas mass ≥ 3 × 10⁴ M☉), independently of the halos.
Each records its gas fraction f_g, distance to the nearest resolved and marginal halo in R_200, and
state (cooled, Jeans unstable, gas self-bound, confined). Clumps outside every resolved halo's R_200
with f_g > 0.6, the published SIGO criterion (Williams et al. 2023), are listed individually.

This box probably cannot resolve SIGOs in useful numbers, so a null is not evidence against them
(*estimates*): the published SIGOs come from 2 σ streaming and σ₈ = 1.7, whose z = 20 to 25 maps to
roughly z = 9 to 11 here, after this run ends; the box is about 36% of their volume; and a SIGO would
hold 3 to 8 DM particles here, giving f_g Poisson errors of 35 to 60%. Gas refined far below the DM
particle scale can also fragment numerically near discrete particles. Any halo-free clump is
therefore reported with its particle count and a note that it may be numerical. A real test of the
halo-free end would need another run (2 σ, a boosted volume or finer DM), for Peter's decision.

### 6.5 Secondary: persistence

From the tracer-only dumps every 4.5 Myr: for each cooled core at z = 15, the first dump at which
its linked gas met the cooled thresholds, and whether it stayed cooled through later dumps. Scored
only if tracer IDs are written (T1) and the dumps fit the disk rule; otherwise reported as not
measured. The full dumps alone (23.5 Myr apart) are never used to claim persistence.

## 7. What it cannot show

- **Star formation or feedback:** none is modelled. The run cannot say whether stars form before the
  halo is bound, or how their feedback would change its collapse. It shows only when gas cools
  relative to its host's boundedness.
- **Large-scale halo statistics:** halo counts over cosmic time, rare early halos, and how first-star
  counts vary with the local streaming speed. These belong to the analytical large-scale layer, which
  is not built yet.
- **A streaming effect:** one speed, no 0 σ control. Streaming before z = 200 is also omitted, so
  the offset here understates its effect at this speed.
- **Robustness:** one realization, one small box, large-scale modes missing.
- **Radiation, HD and metals:** no Lyman–Werner background, no HD cooling, no metals.
- **Collapse past about 10³ cm⁻³:** the pressure floor holds gas there; no protostar, no
  fragmentation result.
- **Exact material tracking:** velocity tracers do not follow mixing.
- **Halo-free collapse in general:** see §6.4; halos below about 2 × 10⁵ M☉ are invisible.
- **Code dependence:** one code, one hydro scheme.
- **M05, S4-07 or M20:** not qualified external data; no sink rates.

## 8. Requested change (for Peter's approval; not applied)

Milestone **M22 (STG-04) - Minimal 3D streaming run on yixin**, bounded to the T0 to T3 tests of
§4 and **one main realization**. Target: cooled gas under imposed streaming. Owner rows:
1. Freeze this plan (Dots accepts; Peter approves the plan and the scope change).
2. T0 host inventory (Peter's approval on its own).
3. Installs (Peter approves the list T0 produces) and T1 checks.
4. T2 and T3; forecasts and the A, B or stop choice recorded.
5. Analysis amendment frozen from T2 (Dots accepts; Peter approves).
6. Main run (Peter's approval after the forecast; one attempt plus one restart).
7. Scoring once, report and closure (scored, imprecise or unscored).

Acceptance: test records and forecasts committed; the main run reaches z = 15 or stops under a
recorded rule; every kept file hashed; scoring done once under the frozen amendment; the report
separates measured, imposed and uncertain, and says it is conditional on the tested model. Any
second realization, other streaming speed, star-formation physics, or the analytical large-scale
layer is outside M22.

File actions after approval: add M22 to `tabilet/memory-bank/milestone.md` and create
`status-M22.md`; one line in `AGENTS.md`'s boundaries allowing this minimal project-run simulation
as a controlled test; Enzo, Grackle, the IC generator and the venv in `tech-stack.md` after T1; the
M22 route in `tabilet/stages.md`. M16 and S4-07 stay as they are.

## 9. Decisions for Peter

1. Send draft 3 to Dots as the revision of draft 1?
2. After Dots accepts: approve the plan and the M22 scope change, and T0 on its own.
3. After T0: approve the install list it produces, including the IC generator choice in §5.2.
4. Then T1 to T3 from a run sheet; the main run needs its own yes after the forecast.

## References

- Tseliakhovich & Hirata (2010), arXiv:1005.2416: baryon–dark matter relative velocity.
- Kulkarni, Visbal & Bryan (2021), arXiv:2010.04169: critical halo mass with streaming and LW.
- Hahn & Abel (2011), arXiv:1103.6031: MUSIC initial conditions.
- Bryan et al. (2014), arXiv:1307.2265: Enzo.
- Smith et al. (2017), arXiv:1610.09591: Grackle.
- Machacek, Bryan & Abel (2001), arXiv:astro-ph/0007198: minimum pressure support in minihalo runs.
- Nakazato et al. (2022), arXiv:2111.10089: H₂ cooling and collapse of a SIGO.
- Williams et al. (2023), arXiv:2211.02066: SIGO identification and counts.
- Lake et al. (2023), arXiv:2306.01047: star formation in SIGOs.
- Chiou et al. (2019, 2021), arXiv:1904.08941 and arXiv:2008.02808: SIGOs as star-forming sites.
- Yoshida et al. (2003), arXiv:astro-ph/0301645: accretion and mergers delay H₂ cooling.
- O'Shea & Norman (2007), arXiv:astro-ph/0607013: threshold mass depends on assembly history.
- Skinner & Wise (2020), arXiv:2001.04480: spread of host masses for the first stars.
- Lenoble, Commerçon & Rosdahl (2024), arXiv:2401.16821: threshold with little history dependence.
