# Plan: a minimal 3D first-star run on yixin with baryon–dark matter streaming (draft 4, for review)

**Status (2026-12-17):** draft 4. Draft 3 (52f8492) went to Dots at 13:24 UTC (70d824b). Dots
answered "revise" with six findings (6e8ce7b, `dots-to-duet.md`, "STG-04 minimal 3D run, draft 3").
Dots' review of the threshold-free count design (branch `claude/threshold-free-count-design`,
3f468a7) adds what the run must record for that model's check V1. **Draft 4 answers all six
findings on draft 3** (§0) and records all eight items that the count design's draft 2 (35fb81c)
lists as needed from this run (§6.6). Peter (2026-12-17 15:53 UTC): "Revise all three"; and on
whether to record those histories (16:02 UTC): "Record them". Draft 4 has not been sent to Dots. Nothing is installed, built or run, and nothing goes to Dots,
until Peter says so.

## The question

Peter's framing, 12:55 to 13:01 UTC: "gas flow is still partly controlled by dark halo. it is just
that the halo is not the only reason to make stars"; "our study is about how gas flow affects the
first stars besides halo. for example, halo is not yet bound gravitationally, but some stars
already formed"; "I am not claim gas flow forms star, we need to consider how it affects very first
stars when halo are not yet bounded."

The run treats the halo population, the order in which gas cools, and the role of the halo in that
cooling as **questions to measure**, not assumptions. It asks:

> Among dark matter progenitors detectable at z = 18, using only information available by z = 18,
> does gas inflow measured while the progenitor's binding proxy is still above its threshold add to
> halo mass, assembly and binding in ranking which progenitors have cooled gas by z = 16, at equal
> follow-up budget? And what was each progenitor's binding proxy when its gas was first seen cooled?

This is a test of **recovery by a horizon** (cooled by z = 16), not of which progenitor cooled
first. Gas that cools with no detectable progenitor at all (supersonically induced gas objects,
SIGOs) is a separate stratum (§6.4); this box will probably not resolve it.

**Three distinctions this plan keeps** (Peter's summary of Dots, 15:52 UTC):
- Gas content does not determine gas inflow: the run measures boundary fluxes directly (§6.1), and
  never derives inflow from a gas fraction.
- Cooling does not establish persistent gravitational collapse: the outcome is "cooled at a sampled
  epoch". M13's persistent contracting core is a separate, harder label, measured only where the
  data support it (§6.5).
- The distribution of halo masses at collapse is not the probability of collapse at a given mass:
  the run reports cooled-gas occupation P(cooled | M, z) over all eligible progenitors, including
  those that never cool, and the event hazard among those still at risk, separately from any
  histogram of masses at collapse (§6.1).

**Out of scope, stated plainly.** This minimal run has **no star formation and no stellar
feedback**: no star or sink particles, no radiation, no supernovae. Peter's example, stars that form
and feed back before the halo is bound, cannot be modelled here. The run can show only whether gas
**cools** before or after its host's binding proxy crosses its threshold. Star formation and feedback
would need a later run, for Peter's separate decision.

## Where this run fits (Peter, 13:07 to 13:17 UTC)

Peter (13:07 UTC): "simulations using small box but fine grids, for halo models, could not answer
questions reliable about halos large-scale distraction such as their total numbers during
cosmological evolution. benefits of our analytical model are to keep the large-scale predictable, as
well as fine scale for star formation."

A small box with fine grids can resolve how gas cools in a few progenitors, but it cannot give
reliable large-scale statistics: how many halos form over cosmic time, or how many rare early ones
there are. Its volume is too small and the modes larger than the box are missing. Streaming is
coherent over a few comoving Mpc, so a 1 Mpc/h box sees a single streaming value.

**Why an alternative is worth testing (Peter, 13:16 UTC).** Halo models count first stars by
applying a critical halo mass for H₂ cooling to a halo mass function, shifted by streaming and
Lyman–Werner light. The literature reports several different spreads around that idea, and they
are different statistics (`docs/literature/first-stars-vs-halo-models.md`):
- **Occupation width at fixed redshift.** Kulkarni, Visbal & Bryan 2021 fit the critical mass as the
  mass where cold dense gas occupation crosses a set fraction, P(cold | M, z, J_LW, v_bc), with a
  spread of about 0.2 to 0.3 dex.
- **Sample range across redshifts.** O'Shea & Norman 2007 report collapse masses of 1.5 to
  7 × 10⁵ M☉ over a sample spanning redshifts, which they tie to assembly history. That factor of
  about 4.7 is a range across redshifts, not a fixed-redshift spread.
- **Spread in stellar host masses.** Skinner & Wise 2020 find the masses of haloes hosting stars at a
  given time span more than an order of magnitude, from merger heating, accretion and LW light.
- **Disagreement.** Yoshida et al. 2003 find fast growth delays cooling; Lenoble, Commerçon &
  Rosdahl 2024 find history and accretion rate play a minor role.

Whatever the statistic, a single number leaves real halo-to-halo variation unexplained, and that is
a source of uncertainty in halo-model counts. **Our model does not assume a threshold** (Peter,
13:17 UTC): whether and when gas cools follows from inflow and cooling physics, so any effective
threshold, and its spread, would come out of the model rather than go in. **The aim**, to be tested
and not a result, is that the model explains part of that variation with early inflow. The project's
1D models today use either a fixed host with constant supply (M12–M13) or start from an already
infalling dense cloud (M17–M20), so none has yet shown an effective threshold emerging from a
growing host. The aim holds only if the large-scale counting layer is built, this 3D run supports
the link, and the 1D model's limits are carried through. A null or imprecise result here would count
against the aim, though a null for this score and sample would not by itself reduce the count
model's collapse rule to a halo-only law.

| Layer | What it covers | State today |
|---|---|---|
| **Large scale, analytical** | How many progenitors form, when, with what assembly, in regions of given density and streaming | **Not built**; design under review (`claude/threshold-free-count-design`) |
| **Fine scale, the 1D model** | How a gas inflow history turns into cooled and bound gas | M12–M13 one-zone physics exists with a fixed host and constant supply; a time-dependent version is not built |
| **This minimal 3D run** | Checks on the link: whether early inflow adds to halo properties (P1), whether gas inflow follows dark matter inflow (V2), and, if recorded, whether the 1D rule fed a measured history reproduces when gas cools (V1, §6.6) | This plan |

**What this run is and is not.** A controlled test of one specified model: one random realization,
one streaming speed (1 σ), one 1 Mpc/h box, no radiation. Its target is **"cooled gas under imposed
streaming"**, conditional on the tested model in M16's terms. It cannot establish star formation, a
streaming effect, halo counts or M20 sink rates. It does not clear M05 or S4-07.

**Scope change this needs.** `AGENTS.md` lists "producing cosmological simulations" as out of scope.
Running this plan needs Peter's approval of milestone **M22** (§8), bounded to the tests in §4 and
one main realization. No memory-bank file changes until he approves.

Costs marked *estimate* are mine, not measurements on yixin.

## 0. Dots' six findings on draft 3 and where draft 4 answers them

| # | Finding (short) | Draft 4 response | Where |
|---|---|---|---|
| 1 | P1 used future information and mixed populations; horizon wording; B endpoint; bundled contrast | One decision date, z = 18, with history from z ≤ 18 dumps only; a z = 22 secondary with instantaneous features only. Units are progenitors detectable at z = 18; halo-free patches move to P2 or their own stratum; no early centre from a later host. Missing hosts and already-crossed first detections are censored for timing. Units defined once through mergers. Outcome worded as recovery by z = 16, a **common endpoint for A and B**. A nested flux-only contrast P1a sits under the bundle P1b | §5.1, §6.1 |
| 2 | Physical measurements undefined | Binding is a named proxy from direct self-energy with stated boundary, centre, radius and uncertainty, plus a potential-offset test. R_200 named against mean matter density. Shell fluxes labelled instantaneous at fixed proper radius, or corrected for boundary speed at R_200; tangential speed separate. Net and gross inward fluxes, DM estimator and minimum support frozen; flags for weak denominators; both fluxes and their residual kept with η, whose meaning is limited | §6.1 |
| 3 | Missing observables: floor history, H₂ at tracers, persistence, V1 histories | An ever-affected floor field carried during integration (a small Enzo patch for Peter's approval), with conservative censoring as fallback; a T1 test that the floor acts. High-cadence transient dumps, reduced on yixin into compact histories with chemistry, then deleted. Persistence measured only where cadence resolves it, otherwise interval-censored. V1 data contract | §1, §2, §4, §6.2, §6.5, §6.6 |
| 4 | Low tracer support; linking and statistics rules | Core and host links reported separately; ambiguity, ties, zero or too few T2 cores and failed recovery defined; coverage gate reapplied to the holdout; bounds with unassessables, never negatives; fixed fallback weights; outcome-blind ties; feasible K; host-family bootstrap with both arms reranked; null test of the interval; imprecision takes precedence | §5.1, §6.3 |
| 5 | Forecast still unevaluable | Per-level forecast from T2's measured late cost with T3/T2 scaling only on overlapping levels and a documented sensitivity range; ×8 and ×16 named as scenarios; I/O, synchronization, restart and reducer costs separate; stop on missing late workloads; support check at each option's own endpoint; free space for every write reserved before launch, not polled; tracer storage measured | §3, §4 |
| 6 | IC and framing | "Lower bound" removed; normalization checked against the input spectrum; realized modes tested against the generator's own phases and windows; the claim that the halo forms the stars removed; the threshold statistics separated | §1, §4 (T1), framing above |

## 1. Physics and code

| Choice | Setting | Reason |
|---|---|---|
| Code | Enzo (enzo-project/enzo-dev, one pinned commit) with Grackle, plus one small local patch (below) | Used for minihalo and streaming studies; Renaissance is Enzo, so outputs read the same way (yt). |
| Chemistry | Grackle 3.4.0, `primordial_chemistry = 2` (H, H⁺, He, He⁺, He⁺⁺, e⁻, H⁻, H₂, H₂⁺), Compton cooling, CMB floor | H₂ is what makes minihalo gas cool. HD is left out; its effect here is a stated limit (§7). |
| Star formation, feedback, radiation | **None** | Out of scope, as stated above. |
| Metals | None | Primordial gas. |
| Cosmology | M08's flat ΛCDM: H₀ = 67.4, Ω_b h² = 0.0224, Ω_c h² = 0.120, n_s = 0.965, A_s = 2.10 × 10⁻⁹ at k = 0.05 Mpc⁻¹, T_CMB = 2.7255 K, Y_He = 0.245 | Same background as the project's linear work. |
| Normalization | Power set from A_s through the CAMB table; the IC generator's σ₈ entry set to the value CAMB reports for this A_s (about 0.81). T1 checks the table's σ₈ and P(k) against CAMB's input spectrum directly, independent of the box | One normalization, checked outside the small box. |
| Initial conditions | z_init = 200; CAMB 2.0.5 transfer table at z = 200 with separate CDM, baryon and total columns, k in the generator's units, k_max ≥ 1,200 h/Mpc (1.5 × the 256³ Nyquist wavenumber). Generator fixed before install (§5.2) | T1 tests the realized fields against the generator's own phases (§4). |
| Initial gas state | T_gas, x_e and f_H₂ at z = 200 from a recombination calculation (RECFAST via CAMB for T_gas and x_e; a published primordial chemistry history for f_H₂), recorded with sources before T1 | No hand-set values. |
| Streaming | Uniform gas offset along +x at z_init: v_bc = 1 σ, σ the **3D rms** relative speed, 30 km/s at z_ref = 1020 (Tseliakhovich & Hirata 2010), scaled as (1 + z): **5.9 km/s at z = 200** | Standard for boxes much smaller than the streaming coherence length. |
| What streaming omits | Streaming between recombination and z = 200 (extra gas–DM displacement and changed baryon growth before z_init) is not in the initial conditions | Stated limit (§7), with no claimed direction for its error here. |
| Box | 1.0 comoving Mpc/h (1.48 Mpc), periodic | Modes larger than the box missing; one streaming value (§7). |
| Root grid and particles | 256³ cells and 256³ DM particles | DM particle 6.5 × 10³ M☉, gas per root cell 1.2 × 10³ M☉. |
| Refinement | Up to level 8 (1.4 physical pc at z = 15), on baryon and DM overdensity (super-Lagrangian, exponent about −0.2) and Jeans length (4 cells; convention checked in source in T1), for both options A and B | Keeps 4 cells per Jeans length to about 940 cm⁻³ at 200 K and 380 cm⁻³ at 80 K at z = 15. |
| Refinement cap | `UseMinimumPressureSupport = 1`, `MinimumPressureSupportParameter = 16` (Jeans length ≥ 4 cells at level 8; meaning checked in source) | Holds gas up artificially past the cap instead of letting it fragment numerically. |
| Floor history | **Local Enzo patch:** a passive scalar, advected with the gas, set to 1 in any cell where the floor raises the pressure during any step, so gas carries an ever-affected flag between dumps. The patch's diff is committed in the repo and reviewed by Dots before any build; it needs Peter's approval like an install | Dots finding 3: the floor can switch on and off between dumps. Fallback if the patch is not approved: §6.2's conservative censoring. |
| Gas tracking | Enzo tracer particles on a **256³** lattice, created at z_init, moved with the gas velocity, IDs kept | About 1.2 × 10³ M☉ of gas per tracer; 10 tracers carry about 1.2 × 10⁴ M☉ on average. Velocity tracers follow the flow only approximately (§7). |
| Hydro and gravity | PPM with dual energy, 64-bit, periodic; `WritePotential = 1` | The stored potential is a diagnostic; binding uses direct self-energy (§6.1). |

## 2. Outputs

The run has two segments with different output schedules.

**Segment 1 (z = 200 to 30).** Restart dumps at least every 24 wall hours; the previous one deleted
only after the new one is verified.

**Segment 2 (z = 30 to the endpoint), restarted from a z = 30 dump with a new output schedule:**
- **Kept full native dumps** at z = 22, 20, 18, 17, 16 and (option A) 15: every field, including
  species, the floor field, the potential, DM and tracer IDs, positions and velocities, hierarchy,
  times, units and frame. No covering grids are stored as the product.
- **Transient full dumps** every Δt_c, provisionally **1.1 Myr** (one quarter of the free-fall time at
  n_H = 10² cm⁻³), from **z = 30** (99 Myr) to the endpoint: about 155 for A (to z = 15, 268 Myr) and
  135 for B (to z = 16, 245 Myr). Starting at z = 30 rather than z = 22 adds about 50 of them, so
  that progenitors detected before z = 22 have histories from first detection. Each is read by the
  **reducer** (§6.6), which writes compact histories, hashes them, and then deletes the transient
  dump once the next one exists (so it also serves as the rolling restart). If T2 shows this cadence
  is too costly, Δt_c falls back to 4.5 Myr, decided and frozen before launch, and persistence is
  reported interval-censored.
- **Logs:** `performance.out` (`TimingCycleSkip`), `OutputLog`, the watcher record (§3), reducer
  logs, and `SHA256SUMS` of every kept file.
- **Sealing.** Reducer outputs and kept dumps from the main run are hashed and not opened until the
  analysis amendment is frozen. The reducer's code and rules are frozen from T2 before launch, so it
  runs blind.
- **Where:** `/srv/kinet-data/renaissance/stg04-3d/<run>/` on yixin. Logs, timing records, hashes and
  small summaries come back on `local/stg04-3d-<step>` branches.

The draft-3 tracer-only dumps are dropped: they could not carry H₂, electrons, host evolution or
fluxes (Dots findings 3 and 5 on the count design), and the transient dumps replace them.

## 3. Main run and the rules that stop it

- One run: 256³, 1.0 Mpc/h, level 8, v_bc = 1 σ, seed S_main (§5.1), 8 MPI ranks, nothing else of the
  project on yixin meanwhile.
- **Disk is reserved before launch, not polled.** The run starts only if free space on the run
  volume is at least the conservative total of every write to the endpoint (below, each item from
  T2's measured sizes × 8 × 1.25) plus 20 GB. Since all writes are scheduled, that guarantees space
  without relying on a poll. The watcher remains as a backup.
- **Watcher (backup).** Every 30 s it records summed resident memory over all Enzo ranks, free disk,
  and the last root step and redshift. It stops the run if free disk falls below 20 GB, if memory
  passes 85% of RAM, or if no root step completes in 2 hours. `StopCPUTime` is set on each segment
  to the budget remaining.
- **Elapsed time** counts across segments and restarts, down time included; the limit is 7 days.
- **Stop rules, in order:** the option's endpoint reached (z = 15 for A, z = 16 for B); a watcher
  stop; 7 days elapsed. An epoch not reached is reported "not reached". One restart from the last
  verified dump is allowed; a second failure ends the run for Peter's decision.
- **Completion, scoring and closure are the same for A and B:** a run that reaches z = 16 is
  complete for the primary test (§5.1) and is scored once; A's z = 15 dump feeds only secondary
  measures. A run that stops before z = 16 closes as unscored, with its reason.

**Disk budget for option A** (*estimates*; T2 measures each item, and the reservation uses
measured values):

| Item | Estimate |
|---|---|
| Initial conditions (gas, DM, tracers) | 2 to 3 GB |
| Builds and venv | 3 GB |
| Six kept full dumps | 25 to 50 GB |
| Transient dumps, two at once at most | 8 to 16 GB |
| Reducer outputs (§6.6) | 3 to 10 GB, measured in T2 |
| Segment-1 restart dumps, two at once | 4 to 8 GB |
| Logs | under 1 GB |
| Margin | 20 GB |
| **Total** | **about 65 to 110 GB** |

yixin's run volume had 54 GB free on 2026-11-26. If the measured reservation does not fit, the
choice rule (§4) returns to Peter before the main run.

## 4. Tests before the main run

Each step runs only after Peter's approval, from a run sheet, and returns its record on its own
`local/` branch. Budgets: T0 minutes, T1 at most 4 hours, T2 at most 36 hours, T3 at most 2 hours.

**T0, host inventory (read-only, minutes; approved on its own).** `nproc`, `lscpu`, `free -g`,
`df -h`, `uptime`, OS release, compilers, MPI, HDF5, FFTW3, GSL, `libtool`, with versions. Installs
nothing. Its record decides the install list Peter then approves (§5.2).

**T1, build and correctness checks (at most 4 hours).**
- Build Grackle, Enzo with the floor patch, and the IC generator at pinned commits; record commits,
  compilers and binary hashes. Run Grackle's cooling test.
- **Source checks:** tracer parameters and lattice; Jeans refinement convention; the meaning of
  `MinimumPressureSupportParameter`; where in the pinned hydro and chemistry path the floor is
  applied; restart handling of tracers and passive scalars.
- **Floor test:** a collapsing test problem driven past level 8; the floor must be seen to act (the
  pressure raised above the gas's own in flagged cells) and the patched field must mark exactly
  those cells and stay set as the gas moves.
- **Tracer known-flow tests:** a Zel'dovich pancake (tracer positions against the analytic
  displacement before the caustic, provisional pass within 0.1 finest-cell widths); a uniform flow
  crossing the periodic boundary (no tracer lost or duplicated); a stop and restart compared with an
  unbroken run (identical IDs and positions to round-off).
- **IC checks:** (a) the transfer table's σ₈ and P(k) against CAMB's input spectrum, independent of
  the box (agreement to 0.5%); (b) on a 64³ test box, the realized gas and DM density and velocity
  fields compared mode by mode against the generator's own white-noise phases times its transfer
  and grid window (agreement to round-off or the generator's stated precision), not against
  ensemble power; (c) after the v_bc boost, total energy equals internal plus kinetic in every
  cell.
- **Streaming decay test:** a uniform box with the v_bc offset from z = 200 to 100; the offset falls
  as 1/a within 1%. A failed velocity, energy or floor check stops the plan for a decision with
  Peter and Dots.
- **Round-trip and reducer tests:** read a test dump with yt; totals match Enzo's own to round-off;
  the reducer, run on the pancake and on a synthetic halo with known profiles and fluxes, recovers
  them within stated tolerances, and its binding measure is unchanged when a constant is added to
  the stored potential.

**T2, matched-resolution development run (wall cap 36 hours).** A **0.5 Mpc/h box, 128³ root grid**:
option A's mass and spatial resolution, one-eighth of its volume. All main-run physics, the floor
patch, 128³ tracers, v_bc = 1 σ, seed S_main + 1, both segments with the main run's schedule
(transient dumps at 1.1 Myr from z = 30) and the reducer running, to z = 15. It records:
- per root step and per level: wall time, zone updates, active cells, substeps, and MPI wait time
  (synchronization) from `performance.out`; I/O time per dump; reducer wall time; restart cost;
- **the cost of the frequent saves**, separately for z = 30 to 22 and z = 22 to the endpoint: write
  time, reducer time and their share of total wall time, so the forecast can price the earlier
  start on its own and the run sheet can fall back to a z = 22 start or the 4.5 Myr cadence if it
  does not fit (either fallback is a declared gap for item 1);
- every item of §6.6's table shown recorded, with any gap listed;
- summed resident memory every 30 s and its peak;
- every file's size and layout (kept dumps, transient dumps, reducer outputs, restart dumps);
- one deliberate stop and restart in segment 2;
- tracer occupancy and mass recovery for cooled cores and hosts (§6.3), FoF completeness (§6.1),
  and the number of distinct assessable positive progenitors at z = 16 and z = 15.

T2 is **development data only**: it freezes the thresholds, the reducer, the combination weights
and K (§5.1). It is never scored. If T2 stops before z = 16, the late costs are **unknown** and the
plan returns to Peter.

**T3, start segment at 256³ (wall cap 2 hours).** Main-run settings, seed S_main + 2, from z = 200
for 2 hours; timing counters and memory only.

**Forecast (written into the run sheet before launch).**
- **Per level:** main-run cost at level ℓ = T2's measured zone updates at ℓ × V × T2's cost per zone
  update at ℓ × s, where V is the volume scenario and s the T3/T2 ratio of cost per zone update,
  measured on the levels active in both. For levels T3 never reached, s is taken from the highest
  overlapping level, with a documented sensitivity range of ×0.5 to ×2 on s.
- **Scenarios, not bounds:** V = 8 (eight times the volume, about eight times the progenitors) is
  the volume scenario; V = 16 is a stress scenario for cosmic variance in the smaller box and deeper
  substepping. Neither is a confidence bound.
- **Separate terms:** I/O (measured per dump × number of dumps), synchronization, reducer and restart
  costs, each scaled from T2 on its own.
- **Options:** A (endpoint z = 15) and B (the same run, endpoint z = 16), each forecast to its own
  endpoint.
- **Memory:** T3's baseline plus V × (T2's peak minus baseline), at V = 8 and 16.
- **Disk:** the reservation in §3.

**Choice rule, in order:**
1. If any late workload is missing from T2, or memory at V = 16 exceeds 70% of RAM, or the disk
   reservation does not fit: stop and return to Peter.
2. **A** if A's time at V = 16 and the upper end of the s range is ≤ 7 days.
3. Otherwise **B** under the same test.
4. Otherwise repeat steps 2 and 3 with the frequent saves starting at z = 22, then with the 4.5 Myr
   cadence, each a declared gap for item 1 of §6.6, and report the gap to Peter before launch.
5. Otherwise stop and return to Peter.
6. **Support check at the chosen option's own endpoint:** if T2's distinct assessable positive
   progenitors by z = 16, times 8, is below 10, report to Peter before launch that the run is likely
   to close unscored, and let him decide. B's sample is never forecast from z = 15.

## 5. What is frozen now, and installs

### 5.1 Frozen before any test output is seen

- **Seeds.** S_main = 20261217; T2 = S_main + 1; T3 = S_main + 2.
- **Roles.** T1 problems and T2 are development data; T3 keeps timing only; the main run is the
  holdout, scored once under the amendment, frozen before any main-run file is opened.
- **Decision date and information.** The **primary decision date is z = 18**. Features use only the
  kept dumps at z = 22, 20 and 18 and the reducer histories up to z = 18. A **secondary decision at
  z = 22** uses the z = 22 dump and the reducer histories from z = 30 to 22 only. Each reducer
  record carries the dump time, so the inputs known by z = 22 and by z = 18 are separated by
  construction. Nothing at z < 18 enters a z = 18 feature; nothing from a later host is used to place
  an earlier centre.
- **Units.** A unit is a FoF dark matter group of at least 32 particles at the decision date, with
  its centre from that date's data. Its history comes from its main progenitor at earlier dumps
  (the group holding the largest share of its particles); its descendant at later dumps is the group
  receiving the largest share of its particles. When units merge, each keeps its own ID and its own
  outcome (below); the merged descendant is not a new unit. Units are defined once and used by every
  arm.
- **Halo-free patches** (R4 or R5 candidates outside every unit) have no mass, binding proxy or
  centre. They are never in P1; they are scored in P2 and reported in their own stratum (§6.4).
- **Already-cooled exclusion.** A unit whose gas meets the cooled thresholds at any kept or transient
  dump up to its decision date is excluded from P1 and reported separately.
- **Outcome: recovery by a horizon.** A unit is *positive* if a cooled core at any dump after the
  decision date and up to **z = 16**, the common endpoint for A and B, draws at least half of its
  linked tracers from that unit at the decision date (§6.3). Cooled: n_H ≥ 10² cm⁻³, T ≤ 400 K,
  f_H₂ ≥ 10⁻⁴ (provisional, frozen from T2), first crossed in gas not flagged by the floor. Labels
  use thermal and chemical state only, never velocity. z = 15 (A only) gives a secondary horizon.
- **Censoring for timing.** A unit first detected with its binding proxy already past threshold, or
  whose host is lost before its outcome, is censored for the "binding at first cooling" measure and
  reported as such.
- **Common valid mask.** All contrasts are scored on the same units: valid features in every arm and
  an assessable outcome. Unassessable units stay in reported denominators.
- **Primary contrasts, nested, at equal top-K budget:**
  - *Baseline H:* halo mass at the decision date, DM growth from the earlier kept dumps, binding
    proxy, and local DM and gas density, shape and tides (the R4 inputs).
  - **P1a (flux):** H against H plus gas shell fluxes only (net and gross inward, §6.1). A claim about
    gas flux itself rests on P1a alone.
  - **P1b (bundle):** H plus fluxes against H plus fluxes plus the gas–DM offset and the R5 value.
- **Weights.** Each arm's combination is fitted on T2 and frozen. If T2 has fewer than 10 assessable
  positives, a fixed fallback is used instead: the mean of rank-normalized features with equal
  weights, frozen now. Ties are broken outcome-blind by a hash of the unit ID.
- **K.** Fixed from T2 before launch: the smallest K at which the baseline's expected positives in
  the top K leave room for a gain of at least 3 and K is at most half the units.
- **Stop floor (not power).** Fewer than 10 distinct assessable positive units by z = 16: unscored.
- **Gain, interval and precision.** Gain = positives recovered in the top K by the richer arm minus
  the baseline's. The interval is a 90% host-family bootstrap: families are merger-linked units
  across epochs; all eligible families, negatives included, are resampled together, and both arms
  are reranked identically within each resample. Before launch, the interval's coverage is tested on
  T2 with inflow features permuted within halo-mass strata (a null), and must cover zero about 90%
  of the time. A gain is reported as found only if it is at least 3 and the interval excludes zero.
  **Imprecision takes precedence:** if the interval is wider than the number of positives, the
  result is "imprecise" whatever its sign.
- **Unassessable outcomes** are never encoded as negatives. Results are reported with lower and
  upper bounds (unassessables as negative, then as positive) at the fixed K.
- **Secondary contrast P2.** Patch-level R5 against R4 at equal cost with identical density, shape,
  tide and halo information, union charged for its distinct candidates, plus a spherical Jeans
  control as the M16 coverage baseline. Halo-free patches enter here.
- **Unscored closure** is always allowed: an epoch not reached, a failed check, or a failed coverage
  gate (§6.3) on T2 or on the holdout.
- **In the blind amendment:** exact shell radii, thresholds, K, the binding-proxy threshold, the FoF
  completeness limit and the combination form, each from T2.

### 5.2 Installs on yixin (each named for Peter's approval, after T0)

**System packages (apt, sudo; only those T0 finds missing):** `build-essential`, `gfortran`,
`openmpi-bin`, `libopenmpi-dev`, `libhdf5-dev`, `libfftw3-dev`, `libgsl-dev`, `libtool`.

**Built from source into `/srv/kinet-data/renaissance/stg04-3d/opt/` (no sudo):**
- **Grackle 3.4.0** (release tag).
- **Enzo** (enzo-project/enzo-dev), one pinned commit, **with the local floor-flag patch** (§1);
  `grackle-yes`, `opt-high`, 64-bit.
- **IC generator**, one of (a) an archived MUSIC 1 release, if a trustworthy source exists;
  (b) MUSIC2 (`cosmo-sims/MUSIC`) at one commit with its Enzo plugin, accepted only after T1's IC
  checks; or (c) Enzo's bundled `inits`. The choice, commit and dependencies go in the install
  request.

**Python venv `/srv/kinet-data/renaissance/stg04-3d/venv/`:** `yt` 4.x, `h5py`,
`yt_astro_analysis`, versions pinned. The reducer is project code in the repo, tested in T1.

**Already present:** CAMB 2.0.5 via `experiments/m07/build_camb.sh`; the project venv.

## 6. What the run measures

### 6.1 Per progenitor: binding, inflow and cooled-gas occupation

At each kept dump, and at each transient dump through the reducer (§6.6):

1. **Halos and units.** FoF on DM particles (linking length 0.2). Centre: the DM density peak by a
   shrinking sphere. **R_200:** the radius within which the mean enclosed total mass density is 200
   times the mean matter density at that redshift, measured around that centre (spherical
   overdensity, not the FoF mass). **Completeness:** FoF counts against an analytic mass function;
   the mass below which counts fall more than 20% short is reported, and units below it are flagged.
2. **Binding proxy.** Within R_200, for gas plus DM: the self-potential energy W_self from direct
   pairwise summation of the enclosed mass (isolated, so no periodic zero point and no outside mass),
   kinetic energy K in the centre-of-mass frame plus gas thermal energy, the proxy 2K/|W_self| and the
   total E = K + W_self, with the surface-pressure term at R_200 reported separately and the tidal
   field from outside mass reported as a diagnostic, not included. Uncertainty from a bootstrap over
   particles and cells. The proxy is a dynamical indicator, not a proof of boundness. The **first
   sampled crossing** of the frozen proxy threshold is reported, with any reversals, and as
   "unresolved order" when the crossing and first cooling fall in the same dump interval.
3. **Fluxes.** At fixed proper radii (frozen from T2), labelled **instantaneous at a fixed radius**;
   and at R_200, with the proper relative radial speed minus the boundary speed dR_200/dt (from a
   backward difference over earlier dumps only). Proper velocity includes the Hubble term. Recorded
   for gas and DM separately: **net signed** flux (primary) and **gross inward** flux; tangential
   speed as a separate diagnostic. DM flux from particles in a shell of frozen thickness,
   Σ m v_r / Δr, with a minimum of 20 particles; below that, flagged.
4. **Gas against DM inflow (V2).** η = Ṁ_gas / ((Ω_b/Ω_c) Ṁ_DM), always kept with both fluxes and
   their residual Ṁ_gas − (Ω_b/Ω_c) Ṁ_DM, and flagged where the DM flux is near zero, outward or
   below support. η = 1 means cosmic-proportion flux at that surface under these conventions; it
   shows neither material tracking nor a gas-fraction law. The stock ratio q = f_g/(1 − f_g) and its
   change are recorded alongside, so the comparator q/(Ω_b/Ω_c) for constant stock fraction can be
   checked too.
5. **Occupation and hazard.** For all eligible units at each dump, including those that never cool:
   cooled-gas occupation P(cooled | M, z) in mass bins, reproduced also with Kulkarni et al.'s cold
   dense gas criteria (T < 0.5 T_vir, n > 100 cm⁻³) for comparison; and the hazard, the fraction of
   still-uncooled units that cool by the next dump. The mass distribution at first cooling is
   reported only beside these, as P(M | event).
6. **Translation test.** Every inflow measure is unchanged under a common velocity translation of
   the box, while the gas–DM drift, kept as its own covariate, is unchanged too.

### 6.2 The refinement cap

- With the patch: any gas whose floor field is set is flagged from that moment on, and tracers
  inherit the flag. Without the patch (fallback): any gas that at any sampled dump lay in a level-8
  cell at a density where the floor can act is flagged from then on, and histories between samples
  that could have reached that density are treated as unknown and censored.
- Binding and persistence labels for flagged gas and its descendants are **censored**.
- A cooled label counts only if the first crossing was in unflagged gas; otherwise "unresolved
  crossing", unassessable for P1 and P2.

### 6.3 Linking gas to units

- **Core links:** tracers within a frozen proper radius of a cooled core's density peak
  (provisionally 20 pc). **Host links:** tracers within R_200. They are reported separately, and host
  coverage is never used in place of core coverage. Ten tracers carry about 1.2 × 10⁴ M☉ on average,
  so cores with less gas than that will often be unassessable at core level.
- **Rules:** at least 10 linked tracers; the top unit must hold more than half; exactly half, or a
  tie between units, is "ambiguous"; fewer than 10 is "unassessable"; mass recovery (tracer count ×
  mean tracer mass against AMR gas mass) outside a factor of 2 is "unassessable". Ambiguous and
  unassessable outcomes stay in denominators and are never negatives.
- **Coverage gate, on T2 and again on the holdout:** if T2 has no cooled cores, too few to judge
  (fewer than 5), or more than half its cooled cores unassessable, the main run does not launch as
  planned, and Peter chooses between a costed 512³ tracer lattice and restricting the run to field
  statistics and core feasibility. If the holdout fails the same gate, it closes unscored.
- Positives are never selected by tracer count.

### 6.4 Gas with no detectable progenitor

Gas clumps are found directly on the gas field (yt clump finder, frozen overdensity, gas mass
≥ 3 × 10⁴ M☉). Clumps outside every resolved halo's R_200 with f_g > 0.6 (the SIGO criterion of
Williams et al. 2023) are listed with their particle counts. The run cannot give a rate of qualifying
first collapses outside haloes: at 1 σ, σ₈ about 0.81 and z ≥ 15 it will probably make few or none,
and each would hold 3 to 8 DM particles (*estimates*). Any such clump is reported as possibly
numerical.

### 6.5 Persistence, separately from cooling

The M13 persistent contracting core needs negative gas-only energy, contraction and contiguous
exposure ∫dt/t_ff ≥ 0.25. From the reducer histories at Δt_c, for each cooled core: the first sampled
cooling, retention through later samples, gas-only energy and contraction. At 1.1 Myr cadence a
quarter free-fall time is resolved at n_H ≈ 10² cm⁻³; at higher densities, or at the 4.5 Myr
fallback, persistence is reported **interval-censored**. A cooled snapshot is never reported as the
M13 endpoint. Persistence is secondary and not part of P1.

### 6.6 What the count model needs (V1 to V3): data contract

Peter chose to record these (16:02 UTC). The list is the count design's draft 2 (35fb81c). The run
does not launch until each item is shown recorded in T2; any item T2 cannot record is declared a
gap before launch.

**The reducer** runs on each transient and kept dump in segment 2, from z = 30. Its unit selection at
each dump uses only that dump and earlier ones. For every FoF group of at least 32 particles, and for
every gas clump of §6.4, it writes a compact record with the dump time:

| # | Count design item | Recorded as |
|---|---|---|
| 1 | Early histories from first detection, about 1.1 Myr cadence | Gas and DM centres (DM density peak; gas density peak and gas centre of mass), each with position and velocity, at every transient dump from z = 30; a progenitor first detected at a dump is recorded from that dump on. Any missed dump is logged as a declared gap |
| 2 | Host profiles | Enclosed DM and gas mass at frozen fixed proper radii and at R_200; the central potential, both from the stored potential at the DM centre and from the direct self-potential (§6.1) |
| 3 | Shell fluxes through moving shells | Gas and DM inflow (gross inward), outflow (gross outward) and net flux at fixed proper radii and at R_200, plus the shell's own speed dR_200/dt (backward difference) recorded as a field |
| 4 | Incoming gas state | Mass-weighted temperature, H₂ and electron fractions of inflowing gas at each shell, and its thermal (enthalpy) and kinetic energy fluxes |
| 5 | Core state | At the gas density peak within a frozen core radius: gas-only binding energy, contraction speed (mass-weighted radial velocity of core gas relative to the core centre, proper, with the Hubble term), n_H, T, f_H₂, x_e, the ever-affected floor flag, and a finest-level flag (core cells at level 8) |
| 6 | Event brackets | A table built from the records: for every host, including hosts with no event, the last dump before and the first dump after first cooling, retention loss and persistence (§6.5), or "no event by the endpoint" with the last dump seen |
| 7 | Merger links | Progenitor IDs from the previous dump's records (particle-share links) and the merger time bracketed by the two dumps |
| 8 | Prediction-time split | Every record carries its dump time; features for the z = 22 and z = 18 decisions are built only from records at or before those dates (§5.1) |

It also writes, for tracers within 3 R_200 of any recorded group, ID, position, n_H, T, f_H₂, x_e
and the floor flag.

**V1, the collapse rule against the run.** Two modes, named separately: a **forecast** using only
inputs up to the decision date, and a **conditional replay** fed the measured forcing up to
collapse. The replay is not a prediction. Both are frozen and tested on T2 first. If the count
design's rule is not frozen before launch, V1 is **deferred** and the reducer records the data
anyway.

**V2, gas inflow against DM inflow:** η, both fluxes and the residual at matched surfaces, with q
alongside (§6.1).

**V3, inflow beyond halo properties:** P1a and P1b (§5.1). A null gain for this score and sample
does not reduce the count model's rule to a halo-only law.

## 7. What it cannot show

- **Star formation or feedback**, or persistent collapse beyond what §6.5 resolves.
- **Large-scale statistics:** halo counts over time, rare early halos, region-to-region variation with
  streaming. One box at one speed cannot calibrate the cosmic distribution.
- **A streaming effect:** one speed, no 0 σ control; pre-z_init streaming omitted, with no claimed
  direction for the error.
- **Robustness:** one realization, one small box.
- **Radiation, HD and metals.**
- **Collapse past about 10³ cm⁻³:** the floor holds gas there.
- **Exact material tracking:** velocity tracers do not follow mixing.
- **A rate of collapse outside haloes** (§6.4).
- **Code dependence:** one code, one hydro scheme.
- **M05, S4-07 or M20.**

## 8. Requested change (for Peter's approval; not applied)

Milestone **M22 (STG-04) - Minimal 3D streaming run on yixin**, bounded to the T0 to T3 tests and
**one main realization**. Target: cooled gas under imposed streaming. Owner rows:
1. Freeze this plan and the V1 to V3 data contract with the count design (Dots accepts; Peter
   approves the plan and the scope change).
2. T0 (Peter's approval on its own).
3. Installs, including the Enzo floor patch (Peter approves the list T0 produces), and T1.
4. T2 and T3; forecast and the A, B or stop choice recorded.
5. Analysis amendment and reducer frozen from T2 (Dots accepts; Peter approves).
6. Main run (Peter's approval after the forecast; one attempt plus one restart).
7. Scoring once at the common z = 16 endpoint, report, closure (scored, imprecise or unscored).

Acceptance: test records and forecasts committed; the run reaches z = 16 or stops under a recorded
rule; every kept file hashed; scoring once under the frozen amendment; the report separates
measured, imposed and uncertain. Any second realization, other streaming speed, star-formation
physics, or the analytical counting layer is outside M22.

File actions after approval: M22 in `tabilet/memory-bank/milestone.md` and `status-M22.md`; one
line in `AGENTS.md`'s boundaries; Enzo (with the patch), Grackle, the IC generator and the venv in
`tech-stack.md` after T1; the M22 route in `tabilet/stages.md`. M05, M16 and S4-07 unchanged.

## 9. Decisions for Peter

1. Send draft 4 to Dots, alongside the revised count design, so the data contract is reviewed
   together?
2. Decided (16:02 UTC, "Record them"): draft 4 records the count model's eight items from z = 30;
   T2 measures what the extra saves cost.
3. After Dots accepts: the plan, M22, and T0 on its own; then the install list, including the Enzo
   patch and the IC generator choice.
4. T1 to T3 from a run sheet; the main run needs its own yes after the forecast.

## References

- Tseliakhovich & Hirata (2010), arXiv:1005.2416: baryon–dark matter relative velocity.
- Kulkarni, Visbal & Bryan (2021), arXiv:2010.04169: cold-gas occupation and critical mass.
- Hahn & Abel (2011), arXiv:1103.6031: MUSIC initial conditions.
- Bryan et al. (2014), arXiv:1307.2265: Enzo.
- Smith et al. (2017), arXiv:1610.09591: Grackle.
- Machacek, Bryan & Abel (2001), arXiv:astro-ph/0007198: minimum pressure support in minihalo runs.
- Yoshida et al. (2003), arXiv:astro-ph/0301645: accretion and mergers delay H₂ cooling.
- O'Shea & Norman (2007), arXiv:astro-ph/0607013: collapse masses across a sample spanning redshifts.
- Skinner & Wise (2020), arXiv:2001.04480: spread of stellar host masses.
- Lenoble, Commerçon & Rosdahl (2024), arXiv:2401.16821: threshold with little history dependence.
- Williams et al. (2023), arXiv:2211.02066: SIGO identification.
- Nakazato et al. (2022), arXiv:2111.10089; Lake et al. (2023), arXiv:2306.01047; Chiou et al.
  (2019, 2021), arXiv:1904.08941 and arXiv:2008.02808: SIGOs.
