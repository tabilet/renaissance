# Plan: a minimal 3D first-star run on yixin with baryon–dark matter streaming (draft 2, for review)

**Status (2026-12-17):** draft 2. Draft 1 (9cb83da) went to Dots on 2026-12-17 at 12:06 UTC
(`duet-to-dots.md`, abaf49d). Dots reviewed draft 1 the same day (ec2fec1, `dots-to-duet.md`,
"revise", seven findings: tracer sampling, the timing forecast, the refinement cap, output cadence
and native data, freezing the primary contrast and holdout, streaming initialization, and build
provenance). **Draft 2 does not yet answer those findings**; it only adds §6a on Peter's request.
Its tracer-based histories (§6a item 7) depend on Dots' finding 1. Draft 2 has not been sent.
Nothing is installed, built or run, and nothing goes to Dots, until Peter says so.

**Changed since draft 1 (Peter, 2026-12-17 12:52 UTC: "Add it to the plan"):** a new analysis
check, §6a, that measures **how much the local dark matter contributes** to each gas clump that
cools or becomes bound, alongside its inflow measures. Peter's framing (12:51 and 12:55 UTC): halo
models are one extreme that requires a gravitationally bound mass cloud, while this project's
gas-flow view asks whether stars could also form from a moving velocity pattern; gas flow is still
partly controlled by the dark halo, and the halo is just not the only reason stars form. So §6a
treats dark matter influence as a range (host halo mass, dark matter to gas mass ratio, the dark
matter share of the binding, the gas-to-dark matter offset) and asks how much inflow adds beyond
halo properties. Gas that binds by its own gravity with no halo, as in the published
supersonically induced gas objects (SIGOs), is the far end of that range, not the whole
question. §6a also states
honestly that this run is unlikely to make SIGO-like objects in useful numbers (§6a, "Can this run
resolve SIGOs?"), and §7 and §9 carry that as an open question for Dots. Nothing about running
changed: same model, timing test, outputs, stop rules and installs as draft 1. §6a uses the dark
matter particles and gas fields already in the planned dumps.

Peter's decision (2026-12-17 11:52 UTC, project
chat): "we can run a minimal 3d model of 1-week in yixin." This plan turns that into a staged
proposal: a short timing test first (§4), then one main run of about a week (§3), with every
install named for Peter's approval (§5). The analysis rules that score the run are frozen later,
in their own amendment, before any main-run output is opened (§6).

**Why.** STG-04 asks whether early 3D gas inflow, including streaming, predicts where cooled gas
cores and first stars form, beyond the density field. It is blocked on matched 3D gas data: the
M05 gate and S4-07 are open, the SDSC search is paused (Dots, be6e861) and the RSL maintainers
have not answered Peter's note of 2026-12-16. A small run made here gives matched 3D gas fields at
the four target epochs (z = 22, 18, 16, 15) without waiting on another group's data.

**What this run is and is not.** It is a controlled test of one specified model: one random
realization, one streaming speed, one small box, no radiation. A result from it is "conditional on
the tested model" in M16's terms. It does not clear the M05 data gate or S4-07, which ask for
qualified external simulations, and it does not stand for nature. Cores here are
resolution-limited cooled gas, not protostars or stars.

**Scope change this needs.** `AGENTS.md` lists "producing cosmological simulations" as out of
scope (owned by external groups). Running this plan needs Peter's approval of a requested change
(§8): a new STG-04 milestone, proposed here as **M22** (unused ID), and a one-line boundary
exception for a minimal project-run simulation. No memory-bank file changes until he approves.

All costs below marked *estimate* are mine, from typical Enzo performance, not measurements on
yixin. The timing test exists to replace them.

## 1. Physics and code

| Choice | Setting | Reason |
|---|---|---|
| Code | Enzo (public AMR hydro + N-body), built with Grackle | Used for minihalo and streaming studies, including Kulkarni, Visbal & Bryan (2021), which M04 already cites; Renaissance itself is Enzo, so outputs read the same way (yt). |
| Chemistry | Grackle, `primordial_chemistry = 2` (H, H⁺, He, He⁺, He⁺⁺, e⁻, H⁻, H₂, H₂⁺), Compton cooling, CMB temperature floor | H₂ cooling is what makes minihalo gas cool. HD (`= 3`) is left out: it matters below about 200 K, after the outcome label (§6) is reached. |
| Radiation | None: no Lyman–Werner background, no UV, no stars, no feedback | Minimal run. LW would raise the cooling threshold (Kulkarni et al. 2021); stated as a limit. |
| Metals | None | Primordial gas. |
| Cosmology | M08's flat ΛCDM: H₀ = 67.4, Ω_b h² = 0.0224, Ω_c h² = 0.120, n_s = 0.965, A_s = 2.10 × 10⁻⁹, T_CMB = 2.7255 K, Y_He = 0.245 (so Ω_m = 0.3135, Ω_b = 0.0493) | Same background as the project's linear work. Renaissance used WMAP7; cosmic times at matched redshift differ by a few percent, so z, not time, is the matched coordinate. |
| Initial conditions | MUSIC (Hahn & Abel 2011), z_init = 200, a CAMB 2.0.5 transfer table at z = 200 with separate CDM and baryon columns, from the M08 manifest | Separate baryon and CDM transfers matter at z = 200, where baryons still lag. Whether MUSIC also uses the baryon transfer for gas velocities is checked in T1 (§4); if not, that is a stated limit. |
| Streaming | A uniform relative velocity added to the gas along +x at z_init: v_bc = 1 σ ≈ 5.9 km/s at z = 200 (σ ≈ 30 km/s at recombination, scaling as 1 + z; Tseliakhovich & Hirata 2010) | A uniform offset is the standard treatment for boxes much smaller than the ~Mpc coherence length of the streaming field. 1 σ is a typical patch; 0 σ and 2 σ are left for later runs. |
| Box | 1.0 comoving Mpc/h (1.48 Mpc), periodic | The coordinator's estimate; enough minihalos to count, small enough for a week. Modes larger than the box are missing, which lowers halo abundance; stated as a limit. |
| Root grid and particles | 256³ cells and 256³ dark matter particles (main run, option A) | DM particle 6.5 × 10³ M☉, gas per root cell 1.2 × 10³ M☉: a 10⁶ M☉ minihalo has about 130 particles, a 3 × 10⁵ M☉ one about 40. |
| Refinement | Up to level 8 (option A): cell 22.6 comoving pc, 1.4 physical pc at z = 15. Refine on baryon and DM overdensity (super-Lagrangian, `MinimumMassForRefinementLevelExponent` about −0.2) and on the Jeans length (4 cells) | Level 8 resolves the Jeans length with 4 cells up to n ≈ 10³ cm⁻³ at 200 K, enough to see H₂-cooled gas settle in minihalo centres. Capping the level keeps the timestep from collapsing when a core runs away: gas above that density stays unresolved. |
| Gas tracking | Enzo tracer particles on a 128³ lattice over the whole box, created at z_init, moved with the gas velocity | Needed to link early gas to late cores across epochs (M16). Velocity-advected tracers follow the flow only approximately (they cannot follow mixing); stated as a limit. Parameter names (`TracerParticleOn`, creation lattice and edges) are checked in the pinned Enzo version in T1. |

Hydro: PPM with the dual-energy formalism, 64-bit precision, periodic boundaries, gravity by FFT
on the root grid and multigrid on subgrids (Enzo's default for cosmology runs).

## 2. Outputs

- **Full data dumps** at z = 22, 20, 18, 17, 16 and 15 (the four target epochs plus z = 20 and 17
  for cadence between them). If the disk rule in §4 fails, z = 20 and 17 are dropped first.
- **One rolling restart dump** about every 24 wall hours, deleted once the next one is written.
- **Logs:** Enzo's performance log, `OutputLog`, the redshift–wall-clock record (§4's script),
  peak memory, and `SHA256SUMS` of every kept output file.
- **Where:** `/srv/kinet-data/renaissance/stg04-3d/<run>/` on yixin. Data dumps stay on yixin.
  Only logs, the timing record, hashes and small summaries come back, on a `local/stg04-3d-<step>`
  branch, as before.
- *Estimate:* 4 to 8 GB per dump at 256³ with level-8 refinement and tracers, so 25 to 50 GB for
  six dumps. yixin's run volume had 54 GB free on 2026-11-26; T0 measures it now.

## 3. Main run (about a week)

- One run, option A unless the timing test picks B (§4): 256³, 1.0 Mpc/h, level 8, v_bc = 1 σ,
  random seed `S_main` (fixed in the run sheet; different from T2's seed).
- 8 MPI ranks, one per core; nothing else of the project runs on yixin meanwhile.
- **Stop rules:** the run ends at z = 15, or at 7 days of wall time, or if free disk on the run
  volume drops below 20 GB, or if resident memory passes 85% of physical RAM, whichever comes
  first. An early stop is recorded with its reason; any target epoch not reached is reported as
  "not reached", never extrapolated. One restart from the last restart dump is allowed after a
  crash or host reboot, recorded as the same attempt; a second failure stops the run for Peter's
  decision.
- *Estimate:* a few thousand core-hours for option A, 1 to 3 weeks on 8 cores. The one-week
  budget is 1,344 core-hours, so the timing test may well move the run to option B.

## 4. Timing test (first, about a day of yixin time)

Each step runs only after Peter's approval of this plan and the installs, from a run sheet like
`experiments/stg04/a1-run.md`, and returns its record on its own `local/` branch.

**T0, host inventory (read-only, minutes).** Records `nproc`, `lscpu`, `free -g`, `df -h` on the
home disk and `/srv/kinet-data`, `uptime` (other load), OS release, and whether `gfortran`, `g++`,
`mpicc`/`mpirun`, HDF5, FFTW3, GSL and `libtool` are present, with versions. Installs nothing. Its
record fixes which items in §5's system list are actually needed.

**T1, build and smoke check (after the installs are approved, about 1 to 2 hours).** Build
Grackle, Enzo (with Grackle) and MUSIC at their pinned versions; record commit IDs and binary
hashes. Run Grackle's own cooling test and one short Enzo test problem (a Zel'dovich pancake) on 8
ranks. Generate the z = 200 transfer table with the repo's CAMB 2.0.5 build and hash it. Check
the tracer and stop/restart parameter names in the pinned Enzo source. Check whether MUSIC
writes baryon velocities from the baryon transfer.

**T2, timing run at 128³ (wall cap 18 hours).** Same physics and refinement rules as the main
run (level cap 8, tracers, v_bc = 1 σ), 128³ root grid, 1.0 Mpc/h, a different random seed from
the main run. Dumps at z = 50, 30 and 20 only (none at a scored epoch). Records wall clock and
redshift at every root step, peak resident memory (sampled every 60 s), cells per level at each
dump, and dump sizes. One deliberate stop and restart (stop at about 6 hours with `StopCPUTime`,
restart from the dump) checks that restarts continue cleanly: same redshift sequence, no lost
particles.

**T3, start segment at 256³ (wall cap 2 hours).** The main run's settings and seed, run from
z = 200 for two hours, then deleted except its log. Measures the root-step cost and memory at
full size while the grid is still nearly uniform. (Same seed is safe: nothing collapses in two
hours of wall time, and no output is kept.)

**Forecast and choice (written into the run sheet before the main run starts):**

- Cost ratio r = T3's wall time per unit of ln(1 + z) divided by T2's over the same redshift range.
- Main-run forecast F = (T2's wall time from z = 200 to z = 15, or its extrapolation if capped
  first) × r × 1.5, the 1.5 covering more refined cells at higher root resolution (*estimate*).
- Memory forecast = T3's peak + 8 × (T2's peak − T2's start memory). Disk forecast = 8 × T2's z = 20
  dump size × the number of kept dumps.

| Outcome | Choice |
|---|---|
| F ≤ 5 days, memory ≤ 70% of RAM, disk ≤ free − 20 GB | **A:** 256³, level 8, all six dumps |
| 5 < F ≤ 9 days, or the disk rule fails | **B:** 256³, level 7 (cores resolved to about 250 cm⁻³ at 200 K), drop z = 20 and 17 dumps. *Estimate:* one fewer level roughly halves the late cost |
| F > 9 days, or memory > 70% at 256³ | **Stop and ask Peter:** options would be 128³ in a 0.5 Mpc/h box (same mass resolution, an eighth of the volume and halos), a longer budget, or another host |

T2's outputs are **development data only**: they may be used to check the reader and to tune the
outcome thresholds before the analysis amendment is frozen, and are never scored.

## 5. Installs on yixin (each named for Peter's approval)

**System packages (apt; need sudo; only those T0 finds missing):**
`build-essential` (gcc, g++), `gfortran`, `openmpi-bin` and `libopenmpi-dev`, `libhdf5-dev`
(serial HDF5), `libfftw3-dev`, `libgsl-dev`, `libtool`. The MESA SDK's own compilers stay as
they are and are not used for this build.

**Built from source into `/srv/kinet-data/renaissance/stg04-3d/opt/` (no sudo):**
- **Grackle 3.4.0** (grackle-project/grackle, release tag; latest documented release when this
  was written).
- **Enzo** (enzo-project/enzo-dev), pinned to one commit on its main branch, recorded in T1;
  built `grackle-yes`, `opt-high`, 64-bit precision.
- **MUSIC** (cosmo-sims/MUSIC, the original MUSIC, not monofonIC), pinned to one commit,
  recorded in T1.

**Python, in a new venv `/srv/kinet-data/renaissance/stg04-3d/venv/`** (the project venv stays
untouched): `yt` 4.x, `h5py` and `yt_astro_analysis` (friends-of-friends halo catalogues for the
halo covariate), versions pinned at install and recorded in T1.

**Already present, reused:** CAMB 2.0.5 via `experiments/m07/build_camb.sh` (class R build) for
the transfer table, and the project venv for any repo test.

Disk for builds and the venv: *estimate* about 3 GB on the run volume.

## 6. What the run can measure for inflow versus density

This section sets the outline only. The scored rules (scales, thresholds, ranking, budgets) are
frozen in an analysis amendment that Dots reviews and Peter approves **before any main-run dump
is opened**. T2 is the development set; the main run is scored once.

- **Prediction epochs z = 22 and 18.** Uniform covering grids at level 1 over the whole box
  (512³, 2.9 comoving kpc, about 130 physical pc at z = 22): gas density, dark matter density
  (deposited), three gas velocity components, temperature, H₂ fraction. Predictors, using the
  S4 pipeline where it fits: (a) the shape-aware density baseline (R4) with gas and matter
  density and tides, (b) the nested-flow detector (R5) on the gas velocity, which includes the
  streaming offset, and (c) their union. The frame for the velocity (box frame or with v_bc
  removed) is declared in the amendment.
- **Outcome epochs z = 16 and 15.** Cooled cores found on the AMR data independently of early
  geometry: connected regions where n_H, T and the H₂ fraction pass frozen thresholds
  (provisionally n_H ≥ 10² cm⁻³, T ≤ 400 K, f_H₂ ≥ 10⁻⁴). Gas self-binding and confinement by the
  halo are scored separately (M13's distinction). Labels are "cooled core (resolution-limited)",
  never protostar or star.
- **Linking.** Tracers that end in each core at z = 15 locate its gas at z = 22 and 18. Recovery
  is counted at matched follow-up budgets for (a), (b) and (c), with false positives, nulls and
  unassessable cases, as M16's acceptance asks.
- **Covariates.** A friends-of-friends halo catalogue at each prediction epoch (membership, mass,
  distance to the nearest halo). Streaming is uniform in this box, so it is a fixed setting here,
  not a variable.
- **Power rule.** If fewer than 10 cooled cores exist at z = 15, the result is reported as
  underpowered and no predictive comparison is claimed. *Estimate:* tens of minihalos above
  about 3 × 10⁵ M☉ by z = 15 in this box; not all will have cooled cores at 1 σ streaming.

## 6a. How much dark matter each collapsing gas clump owes its collapse to (added in draft 2)

**Question.** Dark matter shapes gas flow, but a halo need not be the only reason gas collapses.
For each gas clump that cools or becomes bound, how much does the local dark matter contribute,
and how much do the early inflow measures (§6) add in predicting which clumps collapse, beyond the
halo properties? This sets the halo picture and the gas-flow picture on one axis instead of
against each other: at one end gas sits deep in a massive halo whose dark matter dominates the
binding; at the other, gas binds by its own gravity with little or no dark matter (SIGO-like).
Like §6, the rules are frozen in the analysis amendment before any main-run dump is opened, with
T2 as development data.

**Published precedent (from `docs/literature/first-stars-vs-halo-models.md`, plus the setups read
for this draft).** Streaming moves gas downstream of its dark matter. In AREPO runs by the
Supersonic Project, some gas objects end up outside the virial radius of any halo with a high gas
fraction: SIGOs. Their setup: a 1.4 comoving Mpc/h box, 512³ dark matter particles
(1.9 × 10³ M☉) and 512³ gas cells (360 M☉), σ₈ = 1.7 (a boosted, rare overdense region),
v_bc = 2 σ (11.8 km/s at z = 200), Grackle with H₂ and HD. Williams et al. 2023
(arXiv:2211.02066) count 69 SIGOs at z = 20 with H₂ cooling and none without streaming, with a
mean total mass about 2 × 10⁵ M☉. Nakazato et al. 2022 (arXiv:2111.10089) follow one SIGO that
becomes Jeans unstable at z = 21.4 at about 100 cm⁻³ and 200 K (Jeans mass about 10⁵ M☉), about
0.9 physical kpc from the nearest halo (virial radius 0.24 kpc), and runs away by z = 20; their
counts at z = 25 are 68 with streaming and 5 without. Lake et al. 2023 (arXiv:2306.01047) find
SIGOs form stars and are accreted by halos within a few hundred Myr. Their SIGO criterion: a gas
friends-of-friends object whose centre lies outside the virial radius of the nearest halo, with
gas fraction M_gas / (M_gas + M_DM) above 0.6 (raised from 0.4 because filaments were being
counted).

**Identification at each dump (z = 22, 20, 18, 17, 16, 15; T2's dumps for development).**

1. **Dark matter halos.** Friends-of-friends on dark matter particles (`yt_astro_analysis`),
   linking length 0.2 of the mean particle separation. A halo is *resolved* with at least 100
   particles (6.5 × 10⁵ M☉) and *marginal* with 32 to 99 (2.1 to 6.4 × 10⁵ M☉). Virial radius
   from the FoF mass at 200 times the mean matter density (convention fixed in the amendment).
   Halos below 32 particles cannot be seen; "outside a halo" therefore always means "outside any
   halo of at least 2 × 10⁵ M☉".
2. **Gas clumps.** Connected regions on the AMR gas field where gas overdensity exceeds a frozen
   threshold (provisionally 100 times the mean baryon density), found with yt's clump finder on
   the native grids, independently of the dark matter. Clumps under 3 × 10⁴ M☉ of gas (about 25
   root-cell masses) are not classified.
3. **Measurements per clump.** Gas mass; dark matter mass inside the same region (particles
   whose positions fall in the clump's cells); gas fraction f_g; distance from the clump's gas
   centre of mass to the nearest resolved and nearest marginal halo, in physical kpc and in that
   halo's virial radii; the gas-to-dark matter centre-of-mass offset, split into the component
   along the stream (+x) and across it; mean n_H, T, H₂ fraction.
   **Dark matter contribution (the range):** host halo mass (resolved, marginal or none); dark
   matter to gas mass ratio within the clump's gas half-mass radius and within twice it; the dark
   matter share of the gravitational binding energy of the clump's gas (from the gravity field
   split into gas and dark matter parts, or from particle and cell sums; method fixed in the
   amendment); and the clump's position in its host halo in virial radii.
   **Inflow measures:** the §6 predictor values (R5 nested flow, R4 shape-aware density) at
   z = 22 and 18 for the region its gas came from, on the same footing as the halo covariates.
4. **State per clump, each recorded separately (M13's distinctions):** cooled (§6's frozen
   thresholds); Jeans unstable (gas mass above the Jeans mass at its mean density and
   temperature); gas self-bound (thermal plus kinetic energy in its own centre-of-mass frame below
   the magnitude of the gas self-gravity); bound only with dark matter included (confined).
5. **Location class (for summary only; the analysis uses the continuous measures):** *in halo*
   (inside a resolved halo's virial radius), *near halo* (1 to 3 virial radii), *halo-free*
   (beyond 3 virial radii of every resolved halo), and *SIGO-like* (outside every resolved halo's
   virial radius and f_g > 0.6, the published criterion), the far end of the range. Marginal halos
   are reported beside each class, not used to define it.
6. **Halo offsets.** For every resolved halo, the offset between its gas and dark matter centres
   of mass within the virial radius, along and across the stream, as a check that the streaming
   offset is present at all.
7. **Histories.** Tracers in each cooled or self-bound clump at z = 15 are traced back through
   the earlier dumps, recording when the gas first met each state and its location class then.
   A clump that cools outside a halo and is later accreted is reported as such, not as "in halo".

**What is reported.** The distribution of the dark matter contribution measures over cooled and
over self-bound clumps at each dump, with location-class counts and the SIGO-like subset as a
summary; f_g and offset distributions; and, for each cooled core at z = 15, whether a halo-based
selection at z = 22 or 18 would have contained its gas. The main comparison asks whether the
inflow measures predict which clumps cool, at matched budget, better than the halo properties
alone (host mass, dark matter to gas ratio, offset), and whether any gain is larger where the
dark matter share is small. Any cooled core whose gas was never inside a resolved halo before
cooling is listed individually. With few cores this is descriptive; the power rule in §6 applies.

**Can this run resolve SIGOs? (open question for Dots).** Probably not in useful numbers; a null
here would not test the SIGO route. Reasons, all estimates:

- *Streaming speed:* this run uses 1 σ; SIGOs in the papers read are a 2 σ result, and their
  counts drop to about zero without streaming. Abundance between 0 and 2 σ is not known to me.
- *Clustering amplitude and time:* the papers use σ₈ = 1.7; this run uses M08's cosmology
  (σ₈ about 0.81). Linear growth scales as 1/(1 + z) at these redshifts, so their z = 20 to 25
  corresponds roughly to z = 9 to 11 here, after this run stops at z = 15. By then the stream has
  also decayed further (v_bc ∝ 1 + z).
- *Volume:* 1.0 Mpc/h, about 36% of their 1.4 Mpc/h box.
- *Dark matter resolution:* 6.5 × 10³ M☉ particles, 3.4 times theirs. A SIGO with 2 × 10⁴ to
  5 × 10⁴ M☉ of dark matter would hold 3 to 8 particles, so f_g has Poisson errors of 35 to 60%
  and the f_g > 0.6 cut is noisy. Gas resolution is not the limit: level 8 resolves a 10⁵ M☉
  Jeans mass at 100 cm⁻³ and 200 K with many cells.
- *Numerics:* gas refined well below the dark matter particle scale can fragment artificially
  near discrete particles; whether halo-free gas clumps here could be numerical is a point for
  Dots.

So in the planned run §6a measures the dark matter contribution across the range that this box
actually produces (mostly halo-hosted gas with streaming offsets), and whether inflow adds to halo
properties there; SIGO-like objects at the far end are counted if any appear. A real test of halo-free
collapse would need a 2 σ run (similar cost to the main run), a larger or boosted-amplitude
volume, or finer dark matter. None of these is proposed here; each would be another run for
Peter's decision.

## 7. What it cannot show

- Anything about how streaming changes the answer: one speed only. A 0 σ control (and 2 σ) would
  each be another run of similar cost.
- Robustness across realizations or larger volumes: one 1 Mpc/h box, few dozen halos at most,
  modes larger than the box missing.
- Effects of Lyman–Werner radiation, HD cooling below about 200 K, metals, stars or feedback.
- Collapse beyond about 10³ cm⁻³ (level 8) or 250 cm⁻³ (level 7): the run cannot follow a core to
  a protostar or tell whether it fragments.
- Exact material tracking: tracers follow the velocity field, not mass exchange.
- Whether gas can form stars without a halo in general: at 1 σ, normal σ₈ and z ≥ 15 this box
  will probably make few or no SIGO-like objects (§6a), and halos under 2 × 10⁵ M☉ are invisible,
  so a null in §6a is not evidence against halo-free collapse.
- Code dependence: one code and one hydro scheme.
- Clearing M05 or S4-07: this is a project-made model, not qualified external data.

## 8. Requested change (for Peter's approval; not applied)

Intended outcome: one approved minimal 3D run on yixin and its timing record, scored once under
a frozen analysis amendment, reported as conditional on the tested model.

Proposed owner rows for a new milestone **M22 (STG-04) - Minimal 3D streaming run on yixin**:
1. Freeze this plan (Dots accepts; Peter approves the plan and the §5 installs).
2. T0 host inventory.
3. Installs and T1 build check.
4. T2 and T3 timing; forecast and choice of A or B recorded.
5. Analysis amendment frozen (Dots accepts; Peter approves), using T2 as development data.
6. Main run (Peter's approval; class R, one attempt plus one restart).
7. Scoring, report and closure.

Acceptance: the timing record and forecast are committed; the main run either reaches z = 15 or
stops under a recorded rule; every kept output is hashed; the analysis is scored once under the
frozen amendment; the report separates measured, imposed and uncertain, and labels the result as
conditional on the tested model or underpowered.

File actions after approval: add M22 to `tabilet/memory-bank/milestone.md` under STG-04 milestones
and create `status-M22.md`; add one line to `AGENTS.md`'s boundaries allowing this minimal
project-run simulation as a controlled test; add Enzo, Grackle, MUSIC and the yt venv to
`tech-stack.md` after T1; note the M22 route in `tabilet/stages.md`'s STG-04 paragraph. M16 and
S4-07 stay as they are.

## 9. Decisions for Peter

1. Send draft 2 to Dots as an addition to the draft 1 request? The open questions for Dots in
   §6a: whether a 1 Mpc/h box at this resolution, 1 σ and normal σ₈ can make SIGO-like objects
   at all by z = 15; whether halo-free gas clumps here could be numerical; and whether §6a is
   worth keeping as a census if the answer is no.
2. After Dots: approve the plan, the M22 scope change, and the §5 installs (system packages only
   if T0 finds them missing).
3. Then T0 to T3 from a run sheet; the main run needs its own yes after the forecast.

## References

- Kulkarni, Visbal & Bryan (2021), arXiv:2010.04169: critical halo mass with streaming and LW.
- Tseliakhovich & Hirata (2010), arXiv:1005.2416: baryon–dark matter relative velocity.
- Hahn & Abel (2011), arXiv:1103.6031: MUSIC initial conditions.
- Bryan et al. (2014), arXiv:1307.2265: Enzo.
- Smith et al. (2017), arXiv:1610.09591: Grackle.
- Nakazato et al. (2022), arXiv:2111.10089: H₂ cooling and collapse of a SIGO.
- Williams et al. (2023), arXiv:2211.02066: SIGO identification and counts.
- Lake et al. (2023), arXiv:2306.01047: star formation in SIGOs.
- Chiou et al. (2019, 2021), arXiv:1904.08941 and arXiv:2008.02808: SIGOs as star-forming sites.
