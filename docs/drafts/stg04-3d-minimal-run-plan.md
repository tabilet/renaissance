# Plan: a minimal 3D first-star run on yixin with baryon–dark matter streaming (draft 11, for review)

**Status (2026-12-18):** draft 11. Draft 10 (7f4fb72) went to Dots at 23:49 UTC on 2026-12-17
(5f6bc50). Dots confirmed both calibration fixes resolved and answered "revise" on one remaining
case (ddb691d, `dots-to-duet.md`, "STG-04 minimal 3D plan draft 10 review"): P1b could pass
calibration when no feasible effect size exists to test it. Peter (00:06 UTC): "Start draft 11".
The count design note's draft 7 (e0f3414) and the rule-S note's draft 5 (2b56996) are accepted and
unchanged; the shared definitions (events and clocks S-E, occupation S-O, mergers S-M, sites and
births S-B, rates S-R, radiation S-U, the aperture's frames and flags S-F) are the note's, cited by
label. **Draft 11 closes that case** (§0) with Dots' wording: P1b's calibration needs at least one
feasible size in each of (b) and (c), every required check passing at each, and otherwise P1b is
descriptive while P1a stays independently assessable. It also defines a feasible size, applies the
100-of-200 usability rule to (c)'s joint recheck, keeps infeasible cells' false claims as
diagnostics that can veto but never substitute for coverage, and treats total room over H as a
capacity check only. It keeps the split: the run tests cooling, retention and inflow prediction at
sampled states, and claims no persistent collapse, seeds or births. Nothing is installed, built or
run, and nothing goes to Dots, until Peter says so.

**Record (2026-12-19).** Accepted as draft 11 (sha256 354af8d07b4bc5e9…). One change since, with
Peter's approval at 18:01 UTC: the note on the Jeans factor at the end of §1, in Dots' wording
(source notes §8). No setting, rule or threshold changed.

## The question

Peter's framing, 12:55 to 13:01 UTC: "gas flow is still partly controlled by dark halo. it is just
that the halo is not the only reason to make stars"; "our study is about how gas flow affects the
first stars besides halo. for example, halo is not yet bound gravitationally, but some stars
already formed"; "I am not claim gas flow forms star, we need to consider how it affects very first
stars when halo are not yet bounded."

The run treats the halo population, the order in which gas cools, and the role of the halo in that
cooling as **questions to measure**, not assumptions. It asks:

> Among dark matter progenitors detectable at z = 18, using only information available by z = 18,
> does gas inflow measured before the progenitor's binding proxy first crosses its threshold add to
> halo mass, assembly and binding in ranking which progenitors have cooled gas at a sampled dump by
> z = 16, at equal follow-up budget? And what was each progenitor's binding proxy when its gas was
> first seen cooled?

This is a test of **recovery by a horizon** (cooled gas seen by z = 16), not of which progenitor
cooled first. Gas that cools with no detectable progenitor at all (supersonically induced gas
objects, SIGOs) is a separate stratum (§6.4); this box will probably not resolve it.

**What the run tests, and what it does not (Dots, draft 4 review; Peter, 16:43 UTC).**
- **Tests:** *cooling* at sampled dumps (event E1 and the cooled label, §5.1), *retention* at sampled
  dumps (event E2, its onset and loss), and *inflow prediction* (P1, V2).
- **Does not test:** *persistent, uninterrupted collapse* (M13's E3). E3 requires negative gas-only
  energy, contraction and ∫dt/t_ff ≥ 0.25 *with supply and external forcing off*. A cosmological run
  keeps both on, so it cannot observe that counterfactual, and dumps 1.1 Myr apart cannot show that
  nothing happened between them. E3 is tested by **M13's release experiment**, a separate model
  diagnostic outside this run; independent validation of E3 is **deferred**. This run never labels a
  core persistent.
- **States, not continuity.** Every event here is a property of sampled states: "first seen cooled
  at this dump", "seen retained at these dumps". A cooled or retained state between dumps that no
  dump caught has no bracket, so a host with no event is reported as **"no event observed"** over its
  observed coverage, never as "did not cool".

**Three distinctions this plan keeps** (Peter's summary of Dots, 15:52 UTC):
- Gas content does not determine gas inflow: the run measures boundary fluxes directly (§6.1), and
  never derives inflow from a gas fraction.
- Cooling does not establish persistent gravitational collapse: the outcome is "cooled at a sampled
  dump"; persistence is not measured here (above).
- The distribution of halo masses at collapse is not the probability of collapse at a given mass:
  the run reports current cooled-gas occupation, cumulative cooling history and the hazard among
  hosts still at risk as separate quantities, each with its own denominator, separately from any
  histogram of masses at first cooling (§6.1).

**Out of scope, stated plainly.** This minimal run has **no star formation and no stellar
feedback**: no star or sink particles, no radiation, no supernovae. Peter's example, stars that form
and feed back before the halo is bound, cannot be modelled here. The run can show only whether gas
**cools**, and is retained, before or after its host's binding proxy crosses its threshold. Star
formation and feedback would need a later run, for Peter's separate decision.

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
a source of uncertainty in halo-model counts. **Replacing the prescribed halo-mass threshold is
the project's central aim** (Peter, 17:25 UTC; Dots' rule-S review, cc8afb7): to connect
cosmological initial conditions through gas collapse to the first stars, and to test whether an
effective threshold emerges. This run contributes only pieces of that test: current cooled-gas
occupation, cooling history and hazard by host mass (§6.1), the initialization check V0, the collapse rule's E1 and E2 (V1),
and inflow prediction (P1). It says nothing about persistent collapse or protostellar growth.
**Our model does not assume a threshold** (Peter,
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
| **Fine scale, the 1D model** | How a gas inflow history turns into cooled and retained gas; persistence by M13's release experiment | M12–M13 one-zone physics exists with a fixed host and constant supply; a time-dependent version is not built |
| **This minimal 3D run** | Checks on the link at sampled states: whether early inflow adds to halo properties (P1), whether gas inflow follows dark matter inflow (V2), and whether the 1D rule fed a measured history reproduces when gas is first seen cooled and retained (V1, E1 and E2 only, §6.6) | This plan |

**What this run is and is not.** A controlled test of one specified model: one random realization,
one streaming speed (1 σ), one 1 Mpc/h box, no radiation. Its target is **"cooled gas under imposed
streaming"**, conditional on the tested model in M16's terms. It cannot establish star formation,
persistent collapse, a streaming effect, halo counts or M20 sink rates. It does not clear M05 or
S4-07.

**Scope change this needs.** `AGENTS.md` lists "producing cosmological simulations" as out of scope.
Running this plan needs Peter's approval of milestone **M22** (§8), bounded to the tests in §4 and
one main realization. No memory-bank file changes until he approves.

Costs marked *estimate* are mine, not measurements on yixin.

## 0. Dots' findings on draft 10 and where draft 11 answers them

Earlier answers stand unless changed here (draft 9 findings: table in 7f4fb72, §0; draft 8
findings: c17f6a5; draft 7 findings: 3ccd674; draft 6 findings: 56abf34; draft 5 findings:
143a289; draft 4 findings: cfe449f; draft 3 findings: 8dd7e30). Dots confirmed findings 2 and 3
resolved; their requests for clarity are answered here too.

| # | Finding (short) | Draft 11 response | Where |
|---|---|---|---|
| 1 | A missing calibration case: (b) can hold +3 while neither size of (c) holds both increments, so "at every feasible size" can pass an empty set, and an uncalibrated (b) can remove (c); use the suggested wording; record false claims from infeasible cells as diagnostics and say whether they can veto, never substituting for coverage; apply 100 usable of 200 to the joint recheck, marking (c) uncalibrated if it is unusable | Dots' wording is adopted verbatim: **P1b calibration requires at least one feasible size in each of (b) and (c), and all required checks must pass at every feasible size in each; if either scenario has no feasible size, or a required coverage estimate is unavailable, P1b is descriptive only; P1a remains independently assessable.** A **feasible size** is defined (cell calibrated or "target not reached", neither uncalibrated nor infeasible), and the required checks are listed. Infeasible (b) cells' P1b false claims are **diagnostics** against c(n): above c(n) they **veto** P1b's calibration; they never substitute for coverage. The joint recheck uses the **100-of-200** rule, and (c) is uncalibrated at that size if it fails | §5.1 |
| 2 | Resolved; treat total room over H as a necessary capacity check only, since the intermediate arm decides the split; keep achieved increments and the target-miss flag even when infeasibility excludes power and coverage | Both stated in the joint recheck and the infeasible-cell rule | §5.1 |
| 3 | Resolved: cutoff 17 at 200 and 66 at 1,000, opportunity counts, joint independence in (d), loss before outcome as unknown | No change | §5.1 |

## 1. Physics and code

| Choice | Setting | Reason |
|---|---|---|
| Code | Enzo (enzo-project/enzo-dev, one pinned commit) with Grackle, plus one small local patch (below) | Used for minihalo and streaming studies; Renaissance is Enzo, so outputs read the same way (yt). |
| Chemistry | Grackle 3.4.0, `primordial_chemistry = 2` (H, H⁺, He, He⁺, He⁺⁺, e⁻, H⁻, H₂, H₂⁺), Compton cooling, CMB floor | H₂ is what makes minihalo gas cool. HD is left out; its effect here is a stated limit (§7). |
| H₂ convention | **x_H₂ = n_H₂ / n_H**, H₂ molecules per hydrogen nucleus (at most 0.5), as in M13's diagnostics and the count design's E1. From Grackle's fields: x_H₂ = ρ_H₂ / (2 X ρ), with X the hydrogen mass fraction Grackle uses (checked in T1 against Y_He = 0.245). **Conversion:** draft 4's f_H₂, the fraction of hydrogen mass in H₂, is f_H₂ = ρ_H₂ / (X ρ) = 2 x_H₂, so draft 4's cut f_H₂ ≥ 10⁻⁴ was x_H₂ ≥ 5 × 10⁻⁵. Drafts 5 and 6 use x_H₂ ≥ 10⁻⁴ (f_H₂ ≥ 2 × 10⁻⁴) in both masks, so they differ only in temperature | Draft 4 used "f_H₂" without a convention, a factor of 2. |
| Star formation, feedback, radiation | **None** | Out of scope, as stated above. |
| Metals | None | Primordial gas. |
| Cosmology | M08's flat ΛCDM: H₀ = 67.4, Ω_b h² = 0.0224, Ω_c h² = 0.120, n_s = 0.965, A_s = 2.10 × 10⁻⁹ at k = 0.05 Mpc⁻¹, T_CMB = 2.7255 K, Y_He = 0.245 | Same background as the project's linear work. |
| Normalization | Power set from A_s through the CAMB table; the IC generator's σ₈ entry set to the value CAMB reports for this A_s (about 0.81). T1 checks the table's σ₈ and P(k) against CAMB's input spectrum directly, independent of the box | One normalization, checked outside the small box. |
| Initial conditions | z_init = 200; CAMB 2.0.5 transfer table at z = 200 with separate CDM, baryon and total columns, k in the generator's units, k_max ≥ 1,200 h/Mpc (1.5 × the 256³ Nyquist wavenumber). Generator fixed before install (§5.2) | T1 tests the realized fields against the generator's own phases (§4). |
| Initial gas state | T_gas, x_e and x_H₂ at z = 200 from a recombination calculation (RECFAST via CAMB for T_gas and x_e; a published primordial chemistry history for x_H₂), recorded with sources before T1 | No hand-set values. |
| Streaming | Uniform gas offset along +x at z_init: v_bc = 1 σ, σ the **3D rms** relative speed, 30 km/s at z_ref = 1020 (Tseliakhovich & Hirata 2010), scaled as (1 + z): **5.9 km/s at z = 200** | Standard for boxes much smaller than the streaming coherence length. |
| What streaming omits | Streaming between recombination and z = 200 (extra gas–DM displacement and changed baryon growth before z_init) is not in the initial conditions | Stated limit (§7), with no claimed direction for its error here. |
| Box | 1.0 comoving Mpc/h (1.48 Mpc), periodic | Modes larger than the box missing; one streaming value (§7). |
| Root grid and particles | 256³ cells and 256³ DM particles | DM particle 6.5 × 10³ M☉, gas per root cell 1.2 × 10³ M☉. |
| Refinement | Up to level 8 (1.4 physical pc at z = 15), on baryon and DM overdensity (super-Lagrangian, exponent about −0.2) and Jeans length (4 cells; convention checked in source in T1), for both options A and B | Keeps 4 cells per Jeans length to about 940 cm⁻³ at 200 K and 380 cm⁻³ at 80 K at z = 15. |
| Refinement cap | `UseMinimumPressureSupport = 1`, `MinimumPressureSupportParameter = 16` (Jeans length ≥ 4 cells at level 8; meaning checked in source) | Stops resolution at level 8 by adding artificial pressure, instead of letting gas fragment numerically. It does not set a maximum density: gas can still compress there, unresolved (§6.2). |
| Floor history | **Local Enzo patch, two parts.** (a) A conserved scalar φ, a **mass fraction** advected and refined like a species: in any cell where the floor raises the pressure during a step, φ is set to 1 at the point in the step where the floor is applied (located in source in T1). Mixing makes φ fractional; gas counts as floor-affected where φ ≥ φ_c, with φ_c provisionally 10⁻³ and frozen from T1's leakage and mixing tests. (b) A **sticky tracer flag**, set inside the same step for any tracer in a cell where the floor acted or φ ≥ φ_c, so a short pulse on traced gas is not lost. A pulse in untraced gas can mix below φ_c; T1 measures that missed mass, and the patch is used only if it is at most 1% of the floored mass (§4). The diff is committed in the repo and reviewed by Dots before any build; it needs Peter's approval like an install | Dots findings 3 (draft 3) and 2 (draft 4). Fallback if the patch is not approved or fails T1: §6.2's conservative censoring. |
| Gas tracking | Enzo tracer particles on a **256³** lattice, created at z_init, moved with the gas velocity, IDs kept | About 1.2 × 10³ M☉ of gas per tracer; 10 tracers carry about 1.2 × 10⁴ M☉ on average. Velocity tracers follow the flow only approximately (§7). |
| Hydro and gravity | PPM with dual energy, 64-bit, periodic; `WritePotential = 1` | The stored potential is a diagnostic; binding uses an isolated self-energy (§6.1). |

**Note on the Jeans factor (added 2026-12-19, Peter's approval at 18:01 UTC; wording only, no
setting changed).** Factor 4 refers to Enzo's Jeans length. For neutral atomic gas with
X = 0.755, μ ≈ 1.225. At equal T, gas density and γ, Enzo's length is 1.43 times the neutral
value. At the trigger boundary the neutral length spans about 2.80 cells. Mass criteria can
refine sooner. T1 will check the actual resolution against local composition.

## 2. Outputs

The run has two segments with different output schedules.

**Segment 1 (z = 200 to 30).** Restart dumps at least every 24 wall hours; the previous one deleted
only after the new one passes the checks below. In both segments, **no restart file is deleted until
a verified successor exists**.

**Segment 2 (z = 30 to the endpoint)** starts from a z = 30 dump with a new output schedule. That
start is a **scheduled restart**, not a failure retry (§3).
- **Kept full native dumps** at z = 22, 20, 18, 17, 16 and (option A) 15: every field, including
  species, φ, the potential, DM and tracer IDs, positions, velocities and tracer flags, hierarchy,
  times, units and frame.
- **Transient full dumps on one fixed grid**, t_k = t(z = 30) + k Δt_c for k = 0, 1, 2, …, with
  Δt_c = **1.1 Myr** (about a quarter of the free-fall time at n_H = 10² cm⁻³), to the endpoint: about
  155 for A (to z = 15, 268 Myr) and 135 for B (to z = 16, 245 Myr). Kept dumps are extra outputs at
  their redshifts, off the grid. Each transient dump is read by the **reducer** (§6.6) and then
  deleted under the rules below. Fallbacks are chosen before launch by §4's combination test, never
  during the run, and use the same grid: a **z = 22 start** keeps the grid points at or after
  t(z = 22), and the **4.4 Myr cadence** keeps every fourth point (k divisible by 4). The kept dumps
  at their exact redshifts are retained under every fallback. No other times are used.
- **Chunked execution, for backpressure.** Segment 2 runs as a chain of Enzo runs, each from the last
  verified dump to the next grid time or kept redshift, whichever comes first. The **first chunk**
  starts from the z = 30 transition dump. The **last chunk** ends at the option's endpoint, a kept
  dump off the grid. The transition dump and the kept dumps are **retained files**: verified,
  reduced and reference-passed like the others, and never deleted by the driver. With transient dump
  k just written, the driver starts the next chunk only when all of these hold:
  1. dump k passes the verification below;
  2. the previous transient dump, k − 1, has been reduced **and** reference-passed (below), the two
     records compared and agreeing, and every output written, flushed, hashed and read back;
  3. dump k − 1 has been **deleted, and the deletion confirmed** (its files gone and free space up by
     their size), unless the deletion gate below holds it, in which case its space is counted as used;
  4. free space covers the next write, from T2's measured sizes × 8 × 1.25, plus the space still
     reserved for retained files not yet written, plus 20 GB.
  For the first transient dump after the transition dump, conditions 2 and 3 have nothing to apply
  to and are met. The reducer and the reference pass work on dump k while the next chunk runs. After
  the endpoint, the **final drain** reduces, reference-passes and (under the gate) deletes the last
  transient dumps. So at most two transient dumps exist at any moment, unless the gate holds them,
  and no write starts without space for it. Chunk restarts are scheduled, not failures; T1 shows a
  restarted run matches an unbroken one, and T2 measures the overhead per chunk. If the overhead is
  too costly, a pause mechanism found in the pinned source in T1 (for example a stop-file check) may
  replace chunking, under the same gates.
- **Native reference pass.** A second program, written apart from the reducer and sharing no code
  with it beyond the HDF5 reader, runs on every transient and kept dump, in T2 and in the main run,
  before the dump can be deleted. From the native fields it recomputes, with its own code, **every
  quantity that a score, history, uncertainty flag or replay uses**, for every host, unit, core and
  clump:
  1. *Halos and links:* FoF membership per particle, DM centres, R_200, main progenitors and
     descendants with DM particle shares, and merger brackets;
  2. *Baseline H:* the binding proxy within R_200 (its own isolated self-energy, by direct summation
     below the tree limit and its own tree above it, with §6.1's softening), K, E, the surface term,
     DM growth, local DM and gas density, shape and tides (the R4 inputs);
  3. *Fluxes and supply:* gas and DM Ṁ_in, Ṁ_out and Ṁ_net at every fixed radius, at R_200 and at
     the aperture surface, with v_s and its flags; the incoming gas's composition (T, every species
     fraction), its radial and tangential momentum fluxes relative to the surface, and its energy fluxes
     (kinetic, enthalpy, potential), all weighted by the inward mass flux (§6.6 items 3 and 4);
  4. *Host potential and work:* Φ(r) at the fixed radii with item 2's reference, and the work terms
     (§6.6 item 2);
  5. *Apertures:* every aperture record quantity (§6.6 item 5);
  6. *Cores and events:* both masks and each tracer's mask state; E1 and labelled cores, member
     tracer IDs and core links; each core's gas-only energies, external term and contraction speed
     (E2's inputs); floor flags;
  7. *P1b and P2:* the gas–DM offset and the R5 value; the §6.4 clumps; and P2's inputs in full:
     the complete R4 and R5 candidate lists, each patch's R4 and R5 scores, the spherical Jeans
     control's candidates and scores, and the union's distinct candidates with their cost;
  8. *Tracers and units:* the tracer records and each tracer's unit at z = 22 and z = 18.
  It keeps these as the **reference record**, enough on its own to rebuild every outcome, feature,
  first transition, bracket, history and flag at full cadence, and to drive V1's replay. At every
  dump the reducer's records and the reference record are matched on their keys **in both
  directions** (a host, unit, core or tracer present on one side and missing on the other is a
  failure) and their values compared within tolerances frozen from T2; a failure is a failed check
  (§3), and the dump is held.
- **Deletion gate for unique files.** A main-run transient dump holds unique inputs. It is deleted
  only when (a) its verification passed and its reducer and reference records agree, and (b) T2
  has passed the full-cadence check and the replay gate (§4), or Peter has given a **written waiver
  that names deletion of the main run's unique transient dumps** and states that V1's data
  sufficiency is unverified. Without (b), transient dumps are kept, and the launch disk gate must
  cover all of them, which it is not expected to (§3). A waiver can defer V1 only: **P1 is scored
  only if T2's full-cadence check has passed**, whatever is waived.
- **Verification of a dump**, before it is used as a restart or another dump is deleted:
  1. every grid file the hierarchy lists exists, and Enzo's log records the output as finished;
  2. every expected dataset is present in every grid with the expected shape and type: density,
     energies, velocities, every species, φ and the potential for gas; positions, velocities, masses,
     types and IDs for DM; and the same plus the sticky flag for tracers;
  3. every payload is read in full and checked against its **write-time digest**, a digest of each
     dataset taken as it is written, before the data reach the file system, by the mechanism T1
     accepts: a digest of Enzo's in-memory buffer written to a sidecar by a small patch reviewed with
     the floor patch, or HDF5's Fletcher32 checksum filter on chunked datasets. A mismatch fails the
     dump. The file's SHA-256 is then recorded for later copies. If T1 finds no working write-time
     mechanism, the only option is the **weaker read-back mode**: hashes taken after the write,
     which cannot catch corruption during the write, so T2's write-corruption test cannot pass as
     specified and is recorded as not passable. The run goes on in that mode only on Peter's
     decision before T2;
  4. the dump **loads as a restart**: Enzo reads it in full and stops before its first step, and the
     loaded particle count, the sets of DM and tracer IDs, and the **set of flagged tracer IDs** match
     the dump's own.
- **Duplicates.** Records are keyed by (dump time, cycle). If a dump with an existing key is
  reduced again (as after a crash and resume) and its records are **identical**, nothing changes: a
  retry is idempotent. If they **differ**, the driver pauses, keeps both sets, and logs the
  divergence. The run resumes from the last verified dump in one chain, and every downstream record
  (links, brackets, backward differences, the cohort ledger) is rebuilt from that chain alone; the
  other set is kept aside, never mixed in. A divergence counts as a failed check (§3). The same holds
  for reference records.
- **Logs:** `performance.out` (`TimingCycleSkip`), `OutputLog`, the driver and watcher records (§3),
  reducer and reference logs, the write-time digests, and `SHA256SUMS` of every kept file.
- **Sealing.** Reducer outputs, reference records and kept dumps from the main run are hashed and not opened until the
  analysis amendment is frozen. The reducer's code and rules are frozen from T2 before launch, so it
  runs blind.
- **Where:** `/srv/kinet-data/renaissance/stg04-3d/<run>/` on yixin. Logs, timing records, hashes and
  small summaries come back on `local/stg04-3d-<step>` branches.

## 3. Main run and the rules that stop it

- One run: 256³, 1.0 Mpc/h, level 8, v_bc = 1 σ, seed S_main (§5.1). Enzo on N_mpi ranks and the
  reducer on N_red cores, with N_mpi + N_red no more than the physical cores T0 finds, both fixed from
  T2 before launch. Nothing else of the project on yixin meanwhile.
- **Disk.** An initial check is not a reservation, so there are two gates. **Before launch:** free
  space must cover every scheduled write to the chosen option's endpoint (each item from T2's
  measured sizes × 8 × 1.25, below), with space **reserved** for every retained file (kept dumps, the
transition dump, reducer and reference records, any T2 check dump still held) for the whole run,
plus 20 GB; if not, return to Peter. **Before each write:** the
  driver's gate (§2). If another process takes space, the driver pauses rather than start a write it
  cannot finish, and tells Peter.
- **Watcher (backup).** Every 30 s it records summed resident memory over all Enzo and reducer
  processes, free disk, and the last root step and redshift. It stops the run if free disk falls
  below 20 GB, if memory passes 85% of RAM, or if no root step completes in 2 hours. `StopCPUTime` is
  set on each chunk to the budget remaining.
- **Elapsed time** counts across segments, chunks and restarts, down time, driver pauses and the final
  drain included;
  the limit is 7 days.
- **Checks, pauses and failures, one rule.** Any failed check (a dump's verification, a reducer
  output, a deletion not confirmed, a duplicate that diverges) **pauses** the driver, which keeps
  every file involved and retries that check once. Checks include a reference record that disagrees
  with the reducer's and a write-time digest that does not match. If it passes, the run goes on. If it fails again,
  or Enzo crashes, or the watcher stops the run, that is a **failure**. One failure retry from the last
  verified dump is allowed; a second failure ends the run for Peter's decision. Scheduled restarts
  (the z = 30 transition and chunk boundaries) are never failures.
- **Stop rules, in order:** the option's endpoint reached (z = 15 for A, z = 16 for B); a second
  failure; 7 days elapsed. An epoch not reached is reported "not reached". After the endpoint, the
  reducer finishes the remaining dumps (the final drain), within the 7 days.
- **Completion, scoring and closure are the same for A and B:** a run that reaches z = 16 is
  complete for the primary test (§5.1) and is scored once; A's z = 15 dump feeds only secondary
  measures. A run that stops before z = 16 closes as unscored, with its reason.

**Disk budget for option A** (*estimates*; T2 measures each item, and the gates use measured values):

| Item | Estimate |
|---|---|
| Initial conditions (gas, DM, tracers) | 2 to 3 GB |
| Builds and venv | 3 GB |
| Six kept full dumps | 25 to 50 GB |
| Transient dumps, two at once at most | 8 to 16 GB |
| Reducer outputs, including aperture records, per-dump DM group membership and tracer records (§6.6) | 6 to 22 GB, measured in T2 |
| Native reference records and write-time digests | 5 to 18 GB, measured in T2 |
| Segment-1 restart dumps, two at once | 4 to 8 GB |
| Logs | under 1 GB |
| Margin | 20 GB |
| **Total** | **about 73 to 140 GB** |

**T2's own disk budget** (*estimates*, at one-eighth of the main run's volume): six kept dumps 3 to
7 GB; about 14 transient dumps kept native to check the reference pass (one in ten) 7 to 14 GB, held
until the check and the replay pass (§4); its z = 30 transition dump, kept for T2b, 1 to 2 GB;
reducer outputs 1 to 3 GB; reference records 1 to 2 GB; T2b's own transient dumps, two at once, 1 to 2 GB; margin 10 GB; **about
24 to 40 GB**, all of it free before T2 starts. Any of T2's check dumps still held at launch count against the main
run's disk gate.

yixin's run volume had 54 GB free on 2026-11-26. If the measured total does not fit, the choice rule
(§4) returns to Peter before the main run.

## 4. Tests before the main run

Each step runs only after Peter's approval, from a run sheet, and returns its record on its own
`local/` branch. Budgets: T0 minutes, T1 at most 6 hours, T2 at most 36 hours, T2b at most 8 hours,
T3 at most 2 hours.

**T0, host inventory (read-only, minutes; approved on its own).** `nproc`, `lscpu`, `free -g`,
`df -h`, `uptime`, OS release, compilers, MPI, HDF5, FFTW3, GSL, `libtool`, with versions. Installs
nothing. Its record decides the install list Peter then approves (§5.2).

**T1, build and correctness checks (at most 6 hours).**
- Build Grackle, Enzo with the floor patch, an unpatched Enzo at the same commit, and the IC
  generator at pinned commits; record commits, compilers and binary hashes. Run Grackle's cooling
  test.
- **Source checks:** tracer parameters and lattice; Jeans refinement convention; the meaning of
  `MinimumPressureSupportParameter`; where in the step the floor is applied, which fixes where the
  patch sets φ and the tracer flag; how passive scalars are advected, refined and derefined; restart
  handling of tracers, tracer attributes and scalars; how a restart can be loaded in full and stopped
  before its first step; Grackle's hydrogen mass fraction; any mechanism for pausing a run between
  outputs; Enzo's HDF5 write path, where a digest of each dataset's in-memory buffer can be taken,
  and whether HDF5's Fletcher32 checksum filter can be enabled on its datasets.
- **Write-time digest test:** on a test dump, the chosen mechanism's digests match a clean read; a
  single bit flipped in a copy of one payload, which still reads, is detected. If neither mechanism
  works, the plan stops for Peter's decision (§2).
- **Floor-patch tests, in this order**, each against the stated expectation:
  1. *Floor acts:* a collapsing test problem driven past level 8; the pressure is raised above the
     gas's own in some cells, and φ = 1 and the tracer flag are set there.
  2. *No-floor control:* with the floor off, φ stays 0 and no tracer is flagged.
  3. *Unchanged hydrodynamics:* patched and unpatched builds give the same density, velocity and
     energy fields on the test problem, to round-off.
  4. *Mixing and leakage:* a shear layer between flagged and unflagged gas with the floor off;
     φ's total mass is conserved to round-off, and the mass with φ ≥ φ_c that came from unflagged gas
     (leakage) is measured per crossing time. **φ_c is frozen here**, before any pulse test.
  5. *Refinement and derefinement:* flagged gas moved through refinement boundaries and derefined;
     φ's mass conserved, flags kept.
  6. *MPI boundaries:* the same problem on 1 and 8 ranks gives the same φ and flags.
  7. *Restart:* stop and restart compared with an unbroken run; φ and flags identical.
  8. *Short pulse on traced gas:* the floor acts for a few steps between two outputs and then stops;
     at the next output the tracers in that gas are still flagged.
  9. *Short pulse on untraced gas:* the same in cells holding no tracer, followed by mixing. The
     **missed affected mass** is the floored mass that, at the next output, has φ < φ_c and no flagged
     tracer. It is reported beside the leakage.
  **Acceptance:** the patch is used only if tests 1 to 8 pass and the missed affected mass in test 9
  is at most **1%** of the floored mass. Otherwise the run uses §6.2's fallback censoring, and the
  patch is not built into the main run. The 1% limit describes **test 9's fixture only**; it is not a
  bound on missed mass in the main run, which is not measured (§7).
  **Cost:** the patched build's cost per step against the unpatched build is timed on the test
  problem here and measured again in T2; it enters the forecast.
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
- **Round-trip and reducer tests:** read a test dump with yt; totals match Enzo's own to round-off.
  The reducer, run on the pancake and on synthetic halos with known profiles, fluxes, potential and
  self-energy, recovers them within stated tolerances; its binding measure is unchanged when a
  constant is added to the stored potential; the tree self-energy matches direct summation to 0.5%.
  Two synthetic **linking cases**: (a) an E1 component in which only part of the gas passes 400 K,
  split into two separate 400 K regions; each region must be its own labelled core with its own
  member tracers (§6.3); (b) a labelled core whose tracers come from three units with no strict
  majority; the core must be "ambiguous" and exactly the units §5.1 names must become unknown.

**T2, matched-resolution development run (wall cap 36 hours).** A **0.5 Mpc/h box, 128³ root grid**:
option A's mass and spatial resolution, one-eighth of its volume. All main-run physics, the floor
patch (if accepted), 128³ tracers, v_bc = 1 σ, seed S_main + 1, both segments with the main run's
schedule (chunks and transient dumps on the 1.1 Myr grid from z = 30), the driver and the reducer on
their own cores, to z = 15. Its z = 30 transition dump is kept. It records:
- per root step and per level: wall time, zone updates, active cells, substeps, and MPI wait time
  (synchronization) from `performance.out`; per dump: write time and bytes; per chunk: restart
  overhead; per dump: reducer wall time split into FoF, clump finding, self-energy (with each host's
  element count and mass), fluxes, aperture records and tracer records, and reducer peak memory split
  the same way; per dump: the reference pass's wall time and peak memory, split the same way, and the
  verification's time (full read, digest check, restart load); Enzo memory per level and for particles; and any time Enzo waited for the reducer.
  Each interval is timestamped once, so no cost is counted twice;
- **the cost of the frequent saves**, separately for z = 30 to 22 and z = 22 to the endpoint;
- every item of §6.6's table shown recorded, with any gap listed;
- summed resident memory every 30 s and its peak, for Enzo and the reducer separately;
- every file's size and layout (kept dumps, transient dumps, reducer outputs, restart dumps);
- **driver and failure tests:** a reducer slowed artificially (Enzo waits, nothing deleted early); a
  reducer killed mid-dump (driver pauses, dump kept); Enzo killed mid-chunk (resume from the last
  verified dump, records consistent); a deletion that does not complete (no new chunk starts); a
  duplicated dump key with identical records (no change) and with altered records (pause, both
  kept, chain rebuilt); and **injected corruption** in copies of transient dumps: a missing dataset,
  a truncated file, overwritten bytes inside a payload, a **single bit flipped** in a float payload
  so that the file still reads and restarts, and the sticky flags of two tracers **swapped**, so the
  flagged count is unchanged. Each must fail verification and pause the driver. The deletion gate's
  exemptions are tested too: the driver never deletes a kept, transition or check dump;
- **full-cadence check:** at **every** transient and kept dump, the reducer's records and the
  reference record are matched on keys in both directions and compared, within tolerances frozen
  beforehand. Then, for the **full cohort** (every host, unit and core, coolers and noncoolers),
  every outcome, P1 feature (H, fluxes, offset and R5), first transition (E1, the cooled label, E2
  onset and loss), bracket, history, uncertainty flag, the cohort ledger and every replay input
  (aperture states, supply, incoming composition, momentum and energy fluxes, potential and work
  terms), and P2's candidate lists, patch scores, Jeans control and union costs, is rebuilt
  **from the compact files alone** and **from the reference records alone**, at full cadence, and
  compared. The reference rebuild runs as a separate user to which the reducer's output directory is
  **unreadable**, which shows that it needs nothing from the reducer. A transition, feature or key
  that one side has and the other lacks is a failure. To check the reference itself, one transient
  dump in ten is also kept native and the reference quantities are recomputed from it by separate yt
  scripts; that checks the reference at those dumps only. A failure is a gap, declared before
  launch. A failure in a P1 input leaves P1 unscorable. A failure in a P2 input marks **P2
  deferred**, with no P2 claim, and does not touch P1, whose check stands on its own inputs;
- **replay gate:** if the count design's rule is frozen, it is replayed (V1, both modes) from the
  compact files alone and from the reference records alone, at full cadence, and the two are
  compared. T2's check dumps are kept until this has passed. If the rule is not frozen by the main
  run's launch, the main run launches only with **Peter's written waiver that names deletion of the
  main run's unique transient dumps** and states that V1's data sufficiency is unverified; the
  reference records are still kept, so the replay can run on them later. Without the waiver, main-run
  transient dumps cannot be deleted (§2);
- tracer occupancy and mass recovery for labelled cores and hosts (§6.3), FoF completeness (§6.1),
  and the number of distinct assessable positive units by z = 16 and by z = 15.

**T2b, dense sampling window (wall cap 8 hours).** From T2's last kept or transition dump before its
first sampled E1 event (the z = 30 transition dump if E1 comes before z = 22), rerun about 10 Myr
past that event with dumps every **0.275 Myr** (a quarter of Δt_c, on a grid that contains T2's 1.1 Myr
points), reduced the same way. Downsampled to 1.1 Myr, it shows how often the 1.1 Myr record misses an
E1 or E2 transition or a reset that the 0.275 Myr record sees. That miss rate is **relative to the
0.275 Myr window**, which can miss briefer changes itself, and it does not make the 1.1 Myr record
continuous. At 10³ cm⁻³ a quarter free-fall time is 0.353 Myr, so even this window only bounds misses
near that density. If T2 has no E1 event by z = 16, T2b is not run and the miss rate is reported "not
measured".

T2 and T2b are **development data only**: they freeze the thresholds, the reducer, the combination
weights and K (§5.1). They are never scored. If T2 stops before z = 16, the late costs are
**unknown** and the plan returns to Peter.

**T3, start segment at 256³ (wall cap 2 hours).** Main-run settings, seed S_main + 2, from z = 200
for 2 hours; timing counters, MPI wait and memory only.

**Forecast (written into the run sheet before launch).** Each term is scaled on its own and then
summed:
- **Hydro and gravity per level:** main-run cost at level ℓ = T2's zone updates at ℓ × V × T2's
  compute cost per zone update at ℓ × s, where V is the volume scenario and s the T3/T2 ratio of
  compute cost per zone update on the levels active in both. For levels T3 never reached, s is taken
  from the highest overlapping level, with a sensitivity range of ×0.5 to ×2.
- **Synchronization:** T2's MPI wait per level as a fraction of compute at that level, scaled with
  compute; on overlapping levels, the larger of T2's and T3's fractions.
- **Floor patch:** the hydro terms use T2's patched build; T1's patched-to-unpatched cost ratio is
  reported beside them.
- **I/O:** bytes per dump × V ÷ bandwidth measured in T2, × the number of dumps of each kind, the
  kept dumps at their exact redshifts included.
- **Chunk restarts:** T2's overhead per chunk, scaled with dump size, × the number of chunks, the
  chunk boundaries at kept redshifts included.
- **Verification:** per dump, T2's time for the full read, digest check and restart load, scaled
  with dump size, × every dump; it is on the critical path, since the next chunk waits for it.
- **Native reference pass:** now as large as the reducer, so priced the same way, part by part,
  from T2's measured time and memory: FoF, membership, tracers and apertures with particles and
  hosts; masks and cores with the cells at levels ≥ 5; fluxes, incoming state and the potential with
  the hosts × their shell contents; its own self-energies by the mass-to-element rule below, at the
  most massive expected host and twice that; all × V. It runs beside Enzo, so it adds wall time only
  as stall, counted with the reducer's; its memory is counted with Enzo's and the reducer's.
- **Mock study:** its measured times per scored mock and per pilot pair on T2 (below), × their
  numbers, before launch.
- **Reducer, per component:** FoF, tracer records and aperture records scale with particle and host
  count (× V); clump finding with the cells at levels ≥ 5 (× V); fluxes with the number of hosts × the
  cells and particles in their shells (× V); self-energy per host from a **mass-to-element rule**: a
  power law of element count within R_200 against host mass, fitted on T2 and frozen, applied to the
  most massive host expected in the full box at each dump (the mass with one expected host in V times
  T2's volume, from the analytic mass function, and at twice that mass as a stress case), costed at
  the tree method's N log N above the tree limit. The reducer runs beside Enzo, so it adds wall time
  only as **backpressure stall**, max(0, reducer and reference time per dump − Enzo time per chunk)
  summed over dumps, plus the **final drain** after the endpoint.
- **Memory:** Enzo: T3's baseline plus V × (T2's per-level and particle parts); reducer and
  reference pass: their measured parts, particle- and cell-proportional ones × V and the largest host's from its forecast element
  count. Both are counted together, at V = 8 and 16.
- **Scenarios, not bounds:** V = 8 (eight times the volume) is the volume scenario; V = 16 is a
  stress scenario for cosmic variance in the smaller box and deeper substepping. Neither is a
  confidence bound.
- **Options:** A (endpoint z = 15) can be forecast only if T2 reached z = 15; B (endpoint z = 16)
  only if T2 reached z = 16. Neither is extrapolated past T2's last dump. Missing z = 16 to 15
  removes only A.

**Start and cadence combinations.** Four, all on the one grid of §2: (i) z = 30 start at 1.1 Myr, the
plan; (ii) z = 22 start at 1.1 Myr; (iii) z = 30 start at 4.4 Myr; (iv) z = 22 start at 4.4 Myr. For
each, T2's reducer records are **subsampled to that combination's grid points, plus the kept dumps
at their exact redshifts**, and everything that
depends on sampling is rebuilt from the retained records alone: host and core links, main
progenitors and descendants (from the per-dump group membership), backward differences, flux
windows, labels, event brackets, coverage (§6.3), K (§5.1), the fitted weights, and V1 feasibility
(§6.6). A slower cadence sees fewer events, so each combination has its **own outcome definition**,
frozen with it; outcomes are never compared across combinations. Under (ii) and (iv), no unit has
samples before z = 22, so the **secondary z = 22 decision is deferred**; the primary z = 18 decision
remains if its minimum samples are met. Each combination's forecast is computed as above, with its
own counts of dumps, chunks, verifications and reference passes.

**Choice rule, in order:**
1. If T2 did not reach z = 16, return to Peter.
2. Form the candidates: each combination (i) to (iv) with each option, A or B, that T2 can forecast.
   A candidate stays only if its subsampled T2 evaluation passes coverage, gives a feasible K,
   passes the mock study (§5.1) and records every required history, and if its own disk total passes §3's launch gate and its own
   memory at V = 16 is at most 70% of RAM.
3. Take the first remaining candidate in the order (i)A, (i)B, (ii)A, (ii)B, (iii)A, (iii)B, (iv)A,
   (iv)B whose forecast at V = 16 and the upper end of the s range is ≤ 7 days.
4. Any choice other than (i) is reported to Peter before launch, with what it gives up ((ii) and
   (iv): histories before z = 22 and the secondary decision; (iii) and (iv): events visible only at
   1.1 Myr), and launches only on his yes.
5. If no candidate remains: stop for Peter, or launch with the affected claim (V1, or P1 itself)
   **explicitly deferred**, on his decision.
6. **Support check, the same for A and B:** if T2's distinct assessable positive units by **z = 16**,
   times 8, is below 10, report to Peter before launch that the run is likely to close unscored, and
   let him decide.

## 5. What is frozen now, and installs

### 5.1 Frozen before any test output is seen

- **Seeds.** S_main = 20261217; T2 = S_main + 1; T3 = S_main + 2.
- **Roles.** T1 problems, T2 and T2b are development data; T3 keeps timing only; the main run is the
  holdout, scored once under the amendment, frozen before any main-run file is opened.
- **Masks, both saved separately at every dump:**
  - **E1 (M13's cold cuts; the count design's S-E1):** n_H ≥ 10² cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴.
  - **Cooled label (the P1 outcome; S-E1):** n_H ≥ 10² cm⁻³, T ≤ 400 K and x_H₂ ≥ 10⁻⁴: E1's density
    and abundance cuts with a colder temperature cut. Every labelled cell is therefore in E1. It is a
    separate endpoint with its own history.
  - Both use x_H₂ = n_H₂/n_H (§1; x_H₂ ≥ 10⁻⁴ is f_H₂ ≥ 2 × 10⁻⁴ in draft 4's terms), cuts inclusive,
    and only thermal and chemical state, never velocity. A crossing counts only if it is first seen
    in gas not floor-affected (§6.2).
  - A **labelled core** is a connected region of label-masked gas. An E1 component holding two
    separate 400 K regions holds two labelled cores (§6.3).
- **Retention, E2 (S-E2):** an E1 core whose gas-only energy is negative and whose gas contracts (§6.6, item
  5), at a sampled dump. Onset and loss are both recorded. E2 is secondary and not part of P1.
- **Decision dates and information.** The **primary decision date is z = 18**. Features use only
  data at **z ≥ 18**: the kept dumps at z = 22, 20 and 18 and the reducer records from z = 30 to 18.
  The **secondary decision at z = 22** is **historical** in the same way: the z = 22 kept dump and the
  reducer records from z = 30 to 22, with the same feature definitions; it is deferred under a
  z = 22 start (§4). Every record carries its dump time and cycle, so the inputs known at each date
  are separated by construction. Nothing from a later dump places an earlier centre.
- **Units.** A unit is a FoF dark matter group of at least 32 particles at the decision date, with
  its centre from that date's data. Its history comes from its main progenitor at earlier dumps
  (the group holding the largest share of its particles), rebuilt from the reducer's per-dump group
  membership; its descendant at later dumps is the group receiving the largest share of its
  particles. When units merge, each keeps its own ID and its own outcome; the merged descendant is not
  a new unit. Units are defined once and used by every arm. P1's outcome is **tracer recovery**, unit
  by unit, a separate outcome from the first-event counts of §6.1, so the merger rule (S-M) does not
  change it.
- **Unit assignment of tracers at the decision date.** A tracer belongs to the unit within whose
  R_200 it lies; where R_200 spheres overlap, to the unit with the smallest r/R_200; outside every
  R_200, to no unit. This table is saved for z = 22 and z = 18 (§6.6).
- **Two universes.** **P1's universe** is the units at the decision date that pass the eligibility
  below. **P2's universe** is the patches of §6.4 and the R4 and R5 candidates, scored on their own
  with their own K, bounds and test. A halo-free patch is never in P1.
- **P1 eligibility, one rule for every arm**, using only information at the decision date:
  - not already cooled, by cumulative ancestry (S-O2): no sampled dump up to the decision date shows
    the cooled label in the gas of the unit or any of its progenitors, whether or not that gas is
    still cold (such units are reported separately);
  - not left-censored: the unit's binding proxy was below threshold at its first detection;
  - at least **3 sampled dumps** (provisional, frozen from T2) with valid fluxes before the earlier of
    its first sampled proxy crossing and the decision date;
  - valid baseline features at the decision date.
  A unit failing any condition is out of P1 for every arm and is counted in the reported
  denominators.
- **Pre-crossing flux summary.** The primary flux features use only samples before the unit's
  **first sampled proxy crossing** (or up to the decision date, if it has not crossed). Later
  reversals (the proxy rising back above threshold) do not reopen the window. Missing dumps inside
  the window are skipped, not filled; the summary is the time-weighted mean over the samples present,
  with the number of samples and the longest gap kept as features in every arm, baseline included.
- **Outcome: recovery by a horizon.** Over the dumps after the decision date and up to **z = 16**,
  the common endpoint for A and B, each labelled core's member tracers (§6.3) are counted by their
  unit at the decision date. For each unit:
  - **positive** if some assessable labelled core draws a strict majority (more than half) of its
    linked tracers from that unit;
  - otherwise **unknown** if some labelled core in that window is ambiguous, unassessable, or an
    "unresolved crossing" (§6.2), and draws at least one linked tracer from that unit, or, having no
    linked tracers, lies within that unit's descendant's R_200;
  - otherwise **unknown** if the unit's host is **lost before the outcome**: its record ends before
    the horizon, for any of S-R5's reasons (lost link, missed dump, failed centre, leaving the tracked
    region, falling below the mass floor);
  - otherwise **negative**.
  z = 15 (A only) gives a secondary horizon by the same rule.
- **Ranking and the locked top K.** Each arm ranks every unit in P1's universe from decision-date
  information only. Its top K is locked before any outcome is read. A unit whose outcome turns out
  unknown stays in the top K; its slot is not refilled.
- **Censoring for timing.** A unit left-censored (above) or whose host is lost before its outcome is
  censored for the "binding at first cooling" measure and reported as such. Units lost before their
  outcome are counted over the decision-date universe, not dropped from it: the fraction lost is
  reported beside the result, and a lost unit's outcome is unknown (§5.1 bounds).
- **Primary contrasts, nested, at equal top-K budget:**
  - *Baseline H:* halo mass at the decision date; DM growth of the main progenitor from the reducer
    records over the 22 Myr before the decision date (20 grid steps; provisional, frozen from T2), or
    since first detection if shorter, with the span kept; binding proxy; local DM and gas density,
    shape and tides (the R4 inputs); and the flux window's sample count and longest gap. Growth never
    uses an earlier kept dump, so z = 22 and z = 18 use the same definition.
  - **P1a (flux):** H against H plus the pre-crossing gas shell fluxes only (net and gross inward,
    §6.1). A claim about gas flux itself rests on P1a alone.
  - **P1b (bundle):** H plus fluxes against H plus fluxes plus the gas–DM offset and the R5 value.
    P1b has its own test (below); no claim rests on P1b without it.
- **Weights.** Each arm's combination is fitted on T2 and frozen. If T2 has fewer than 10 assessable
  positives, a fixed fallback is used instead: the mean of rank-normalized features with equal
  weights, frozen now. Ties are broken outcome-blind by a hash of the unit ID.
- **K, by a feasibility rule on T2.** Using T2's positive fraction and the baseline's hits at each
  K/N, projected to the holdout's expected unit count (T2's × 8): K is the smallest value with
  **min(K, expected positives) − expected baseline hits ≥ 3** and K at most half the units.
  - *No feasible K:* report to Peter before launch; without his decision, P1 is reported
    descriptively, with no gain claim.
  - *Small holdout:* if the holdout's P1 universe has fewer than 2K units, P1 is unscored.
- **Stop floor (not power).** Fewer than 10 distinct assessable positive units by z = 16: unscored.
- **Gain and its bounds.**
  - *Known gain* G₀ = known positives in the richer arm's top K minus known positives in the
    baseline's top K.
  - *Lower bound* G_L = G₀ − (unknown units in the baseline's top K only); *upper bound* G_U = G₀ +
    (unknown units in the richer arm's top K only). Unknown units in both top K cancel.
- **Families and signatures.** A **family** is the set of units in P1's universe joined by merger
  links at any dump from first detection to z = 16. Its **signature** is its number of units and the
  mass stratum of each at the decision date, in mass order. **Mass strata:** quartiles of P1's
  universe at the decision date, frozen from T2; a stratum with fewer than 5 units is merged with its
  neighbour.
- **Which claim is primary.** **P1a is the primary claim.** P1b is tested only if P1a's gain is
  found, at the same 5% level (a fixed sequence), so the chance of any false gain claim across the
  two stays at the nominal 5%. Without a found P1a, P1b is reported descriptively.
- **The test: a whole-family permutation null on the holdout**, for P1a, and then P1b as above.
  - *What moves:* the features the richer arm adds (P1a: the flux features; P1b: the offset and R5
    value), first residualized on that arm's other features by a linear fit frozen on T2. A family's
    residual vectors move **together** to a family with the **same signature**, member to member in
    mass order, and the fitted parts are added back. A family with no partner of its signature stays
    in place. Weights stay frozen; only the ranking is recomputed.
  - Residualizing and matching signatures make the families more nearly exchangeable but do not
    establish it; the **mock study** below decides whether this test may be used.
  - *Draws:* 10,000 random permutations. If the signatures allow fewer than 1,000 distinct
    permutations, the test is **"unevaluable"**, with no gain claim.
  - *p-value:* p = (1 + the number of draws with G_L at least the observed G_L) ÷ (1 + the number of
    draws), ties counted. Unknowns stay with their units, so each draw has its own G_L.
  - *Decision:* a gain is **found** only if G_L ≥ 3 **and** p ≤ 0.05.
- **Interval, for precision.** A 90% percentile interval for G₀, G_L and G_U from **2,000 family
  bootstrap resamples** of the holdout's P1 universe: whole families, negatives and unknowns
  included, both arms reranked with frozen weights at the same K. A resample whose P1 universe has
  fewer than 2K units is discarded and counted; if more than 5% are discarded, no interval is
  reported ("unstable"). The interval's target is the **expected gain at this K** in the population
  the families come from; it is not a test.
  - *Too few families:* fewer than 20 families in the holdout's P1 universe: no interval, "too few
    families", unscored for a gain claim.
  - *Target, for checking:* the expected gain at that holdout's own development fit and K, held
    fixed; the mock study checks each interval against this conditional target.
- **Mock study on T2, before launch.** It decides whether the test and the interval may be used.
  It screens for false claims and poor coverage under these generators; it does not prove that
  families are exchangeable in the real box.
  - *Units and eligibility, drawn together, before exclusion:* each mock resamples whole
    **pre-exclusion families** of T2: the units at the decision date **before** P1's eligibility is
    applied, joined by merger links as in "Families and signatures". Each unit carries its baseline
    features H **and** its eligibility record (sample count, left-censoring, already cooled, valid
    features), resampled together, so eligibility keeps its dependence on H. The frozen eligibility
    rule is then applied inside the mock, and P1's universe and its families are formed from what
    passes, as on the holdout. (Families formed on P1's universe alone would hold only eligible units
    and could not reproduce exclusion.) Continuous features get a frozen jitter (10% of each feature's
    T2 spread) so resamples are not exact copies.
  - *Family law when T2 is small:* with fewer than 20 pre-exclusion families in T2, family sizes are
    1 + Poisson(λ), λ the expected number of mergers per unit from first detection to z = 16 from the
    extended Press–Schechter merger rate over T2's mass range, frozen now; units within a family
    draw H and the eligibility record together from T2's unit distribution with a shared family
    offset whose variance is T2's between-family variance, or 0.25 of the total variance if T2 cannot
    estimate it. The study is flagged.
  - *Outcomes:* a **multinomial logit** for positive, unknown and negative, linear in H, with a
    family random effect u_out, fitted on T2. If T2 has fewer than 5 unknowns, the unknown probability
    is T2's unknown fraction, constant, and the logit is binary for the rest. The effect terms below
    enter the positive-against-negative logit only.
  - *Added features, frozen separately under each null:* fluxes F are drawn given H with their own
    family random effect u_F; the offset and R5 value B are drawn as **B = B_H + B_F + B_⊥**, where
    B_H is the part predicted by H, B_F the part predicted by F given H (both fitted on T2), and B_⊥
    an independent residual with its own family random effect u_⊥. **B_⊥ is independent of F given
    H, jointly:** its unit-level residual draws and its family effect u_⊥ are drawn independently of
    F's residual draws and of u_F. The effect term for P1b uses **B_⊥ only**, so it carries no
    information that F carries. In every scenario u_F and u_⊥ are also drawn **independently of
    u_out**, so a family-level correlation cannot carry a signal through the added features; any
    signal comes only through the effect terms. These laws, their
    fitted coefficients and their family-effect variances are frozen in the blind amendment, one set
    per scenario.
  - *Scenarios:* (a) **global null:** no effect terms; (b) **P1a true, P1b null:** an effect on F
    only; (c) **both true:** effects on F and on B_⊥; (d) **P1a null, P1b true:** an effect on B_⊥
    only, with B_F set to zero; together with the joint independence of B_⊥ and F given H above (both
    the residual draws and the family effects), given H the outcome is independent of F, so **P1a is
    a genuine null** there and no mediated signal reaches F. (b) and (c) at two effect sizes, (a) and
    (d) at one (d at the larger size): 1,000 scored mocks per cell, at most 6,000 in all, with
    independent seeds; an uncalibrated cell (below) draws none.
  - *Effect sizes, set by pilot draws and frozen before any scored mock:* the targets are set on
    each contrast's **own increment** in the expected **known gain G₀**: for P1a, H plus F against
    H; for P1b, H plus F plus B against H plus F. The smaller target is **+3** and the larger **+6**,
    per contrast. No total over H is inferred from the targets; it is recorded from the pilots.
    - *Pilot pairs:* drawn with seeds kept apart from the scored mocks, on a frozen grid of 12
      coefficient values from 0 upward, 200 pilot pairs per value, each run through the development
      fit and K selection, with its increment estimated from 500 fresh holdouts at that pair's fit
      and K. A pilot pair is **usable** if a feasible K exists by the K rule and its increment could
      be estimated; a grid value is usable if at least 100 of its 200 pairs are. The increment is
      averaged over usable pairs only, and every count is recorded.
    - *Choice:* the chosen coefficient is the smallest usable grid value whose mean pilot increment
      reaches the target; the cell is **calibrated**.
    - *Fallback, frozen now:* if usable grid values exist but none reaches the target, the
      coefficient is the usable grid value with the **greatest achieved mean increment**, the
      smallest coefficient on ties. The cell is marked **"target not reached"**, with its achieved
      increment; its scored mocks are drawn with that coefficient and count for false claims and
      evaluability, and its power and coverage are reported as at the achieved size, not the
      target.
    - *No usable pilot:* if no grid value is usable (for example, no feasible K in most pilot pairs),
      the cell is **uncalibrated**: no scored mocks are drawn for it, and it is reported as such.
    - *Dependent cells, marked explicitly:* (c) takes P1a's coefficient from (b) at the same size and
      searches P1b's with it held, so if (b) is uncalibrated at a size, (c) is too, and P1b has no
      opportunities at that size. If (d) is uncalibrated, P1a's false-claim check rests on (a) alone
      and is marked so. A "target not reached" (b) carries its mark into (c).
    - *Rechecking (c) jointly:* at (c)'s chosen coefficients, a fresh set of 200 pilot pairs
      records **both** achieved increments, since adding B can change P1a's gain, and the **joint
      feasibility**, the fraction of pairs whose most possible gain over H at K, min(K, expected
      positives) minus the baseline arm's expected hits, holds both targets together. The same
      usability rule applies: if fewer than 100 of these 200 pairs are usable, (c) is
      **uncalibrated** at that size. (c) is marked "target not reached" if either achieved increment
      falls short of its target. The total room over H is a **necessary capacity check only**: the
      intermediate arm (H plus F) decides how the gain splits between the two increments, so each
      increment is judged on its own achieved value.
    - *Infeasible fraction:* per cell, the pilot pairs whose K cannot hold the target (the most the
      richer arm can gain, min(K, expected positives) minus the comparison arm's expected hits, is
      below it, as whenever K = 3 and the target is +6), or in (c) cannot hold both. A cell with more
      than 20% of its usable pairs infeasible is marked **infeasible**: it keeps its scored mocks for
      false claims and evaluability and is left out of power and coverage, and its achieved
      increments and any "target not reached" mark are still kept and reported.
    - *Feasible size:* a scenario's size is **feasible** when its cell is calibrated or "target not
      reached", and neither uncalibrated nor infeasible.
    - *Recorded per cell:* the status (calibrated, target not reached, uncalibrated, infeasible), the
      chosen coefficients, the usable count, and the achieved mean and spread of the increment in
      G₀, G_L and G_U. The coefficients are frozen, and only then are the scored mocks drawn; nothing
      is searched on a scored mock.
  - *Each scored mock* is an independent pair: a development set the size of T2 and a holdout of
    T2's size × 8, both drawn from pre-exclusion families. The whole frozen pipeline is rerun:
    eligibility, weight fitting (or the fixed fallback), K selection, missingness, the decision rule,
    the permutation test, the fixed sequence and the bootstrap.
  - *Evaluability:* a mock is **evaluable for P1a** when the pipeline reaches a decision for P1a: it
    is not unscored, "unevaluable", "too few families" or below the stop floor. The fraction evaluable
    is reported per scenario and must be **at least 80%** in each, so a pipeline that is mostly
    unscored fails calibration rather than passing it. Power (the fraction with a found gain) is
    reported for each contrast that is true in a scenario.
  - *P1b's opportunities, separately per feasible size:* P1b is tested only after P1a is found, so
    for each scenario and each feasible size the study reports three counts: the mocks **reaching
    the gate** (P1a found), the mocks **tested** (P1b's permutation test produced a p-value), and
    the mocks with a **stable** P1b interval. n is the number tested. The required checks at a
    feasible size are: n at least 200; the false-claim check (in (b)); and the coverage check, over
    the tested mocks with stable intervals (in (b) and (c)). **P1b calibration requires at least one
    feasible size in each of (b) and (c), and all required checks must pass at every feasible size
    in each. If either scenario has no feasible size, or a required coverage estimate is
    unavailable, P1b is descriptive only. P1a remains independently assessable.** If a required check fails at any feasible size, P1b's
    calibration is likewise "not demonstrated" and P1b is reported descriptively on the main run,
    whatever P1a shows.
    - *Infeasible cells:* P1b's false claims in an infeasible (b) cell are recorded as
      **diagnostics**, against the same c(n). A count above c(n) there **vetoes** P1b's
      calibration, since P1b is null in (b) whatever P1a's size; a count within c(n) does not
      count toward calibration, and an infeasible cell never substitutes for missing coverage.
  - *False claims:* P1a found in at most **66 of 1,000** mocks in each of (a) and (d), the two
    scenarios where P1a is null, counted over all mocks, evaluable or not. P1b's false claims are
    counted in (b), where it is null, separately at each feasible size, over the n mocks that tested
    it: at most **c(n) = k − 2**, where k is the smallest integer with P(X ≥ k) ≤ 0.01 for X
    distributed as Binomial(n, 0.05). This is a **project cutoff**, one count stricter than that 1%
    rule. At n = 1,000, k = 68 (P(X ≥ 67) = 0.0106, P(X ≥ 68) = 0.0074), so c = 66, the same limit as
    P1a's; at n = 200, k = 19, so c = 17.
  - *Coverage, separately for G₀, G_L and G_U:* for each evaluable mock with a stable interval,
    whether each 90% interval covers **its own conditional target**: the expected G₀, G_L or G_U
    (G_L and G_U under the generator's missingness), with that mock's development fit and K held
    fixed, computed **after the fit** from 2,000 fresh holdouts drawn from the generator. The fresh draws
    are conditioned on **the size restriction only**: a fresh holdout whose P1 universe has fewer
    than 2K units at that mock's K is discarded and redrawn until 2,000 are accepted, and the
    discarded fraction is recorded. No other condition for scoring a claim (the stop floor, "too few
    families", an unevaluable permutation, the decision rule) is applied to fresh draws, so each
    target is the expected value given a holdout of at least 2K units; those other conditions decide
    only whether the scored mock's own claim is made. A mock whose discarded fraction exceeds 5%
    counts as unstable. Coverage must be 90% ± 3 points in each scenario and each feasible size, for
    each of the three quantities. Unstable intervals are counted and reported, and a scenario with
    more than 10% unstable fails.
  - *Draws and cost, estimate:* per scored mock, 10,000 permutations for each contrast tested (one or
    two), 2,000 bootstrap resamples and 2,000 target holdouts, so up to about 2.4 × 10⁴ rerankings,
    about 1.4 × 10⁸ over 6,000 mocks; pilot pairs add 12 values × 200 pairs × 5 cells × 500 holdouts,
    about 6 × 10⁶. At an estimated 10⁻⁴ s per reranking of a few hundred units that is about 4
    core-hours, plus the fits, which are not yet timed. All of this is an *estimate* until T2 measures
    the time per mock and per pilot pair; the forecast carries the measured figures.
  - *If the permutation test fails:* a **conditional generator** (null datasets drawn from the fitted
    clustered model for the added features given the baseline and the family) replaces it, and is
    checked on **1,000 fresh mocks per scenario** with new seeds, never the mocks that showed the
    failure, with the pilot coefficients kept. If both fail, or the interval fails coverage, P1 is
    reported descriptively, with no gain claim, and Peter is told before launch.
  - *Too few positives:* if T2 has fewer than 10 assessable positives, no generator is trusted: P1 is
    descriptive, reported to Peter before launch.
- **Imprecision takes precedence:** if the interval for G₀ is wider than the number of positives,
  the result is "imprecise" whatever the test says.
- **Secondary contrast P2.** Patch-level R5 against R4 at equal cost with identical density, shape,
  tide and halo information, union charged for its distinct candidates, plus a spherical Jeans
  control as the M16 coverage baseline, in P2's own universe. P2 is claimed only if T2's isolated
  comparison reproduced its candidate lists, patch scores, Jeans control and union costs (§4);
  otherwise it is **deferred**. P1 does not depend on P2's check.
- **Unscored closure** is always allowed: an epoch not reached, a failed check, or a failed coverage
  gate (§6.3) on T2 or on the holdout.
- **In the blind amendment:** exact shell radii, thresholds, K, the binding-proxy threshold, φ_c, the
  minimum sample count, the growth span, the mass strata, the residualizing fits, the mock generator,
  its jitter, family law, per-scenario feature laws, pilot-set coefficients and each pilot cell's
  status, the reference-record tolerances, the write-time digest mechanism, the FoF
  completeness limit, the tree limit and opening angle, the compact-file tolerances and the
  combination form, each from T1, T2 or T2b.

### 5.2 Installs on yixin (each named for Peter's approval, after T0)

**System packages (apt, sudo; only those T0 finds missing):** `build-essential`, `gfortran`,
`openmpi-bin`, `libopenmpi-dev`, `libhdf5-dev`, `libfftw3-dev`, `libgsl-dev`, `libtool`.

**Built from source into `/srv/kinet-data/renaissance/stg04-3d/opt/` (no sudo):**
- **Grackle 3.4.0** (release tag).
- **Enzo** (enzo-project/enzo-dev), one pinned commit, built twice: **with the local floor patch**
  (§1) for the runs, and unpatched for T1's comparison; `grackle-yes`, `opt-high`, 64-bit.
- **IC generator**, one of (a) an archived MUSIC 1 release, if a trustworthy source exists;
  (b) MUSIC2 (`cosmo-sims/MUSIC`) at one commit with its Enzo plugin, accepted only after T1's IC
  checks; or (c) Enzo's bundled `inits`. The choice, commit and dependencies go in the install
  request.

**Python venv `/srv/kinet-data/renaissance/stg04-3d/venv/`:** `yt` 4.x, `h5py`,
`yt_astro_analysis`, versions pinned. The reducer and the driver are project code in the repo,
tested in T1 and T2.

**Already present:** CAMB 2.0.5 via `experiments/m07/build_camb.sh`; the project venv.

## 6. What the run measures

### 6.1 Per progenitor: binding, inflow and cooled-gas occupation

At each kept dump, and at each transient dump through the reducer (§6.6):

1. **Halos and units.** FoF on DM particles (linking length 0.2). Centre: the DM density peak by a
   shrinking sphere. **R_200:** the radius within which the mean enclosed total mass density is 200
   times the mean matter density at that redshift, measured around that centre (spherical
   overdensity, not the FoF mass). **Completeness:** FoF counts against an analytic mass function;
   the mass below which counts fall more than 20% short is reported, and units below it are flagged.
2. **Binding proxy.** Within R_200, for gas plus DM: the **isolated self-potential energy** W_self of
   the enclosed mass (no periodic zero point, no outside mass), kinetic energy K in the
   centre-of-mass frame plus gas thermal energy, the proxy 2K/|W_self| and the total E = K + W_self,
   with the surface-pressure term at R_200 reported separately and the tidal field from outside mass
   as a diagnostic, not included.
   - *Softening, frozen:* each gas cell and DM particle is a point mass; a pair is softened with a
     Plummer length equal to the larger of the two elements' widths (a cell's own width; for a
     particle, the width of the finest cell containing it); each gas cell adds its own uniform-cube
     self-energy, −0.941 G m²/Δx. The same convention is used for gas-only energies (§6.6, item 5).
   - *Method:* direct pairwise summation up to a frozen element count (provisionally 2 × 10⁴), and a
     Barnes–Hut tree above it, with its opening angle frozen so that W_self agrees with direct
     summation to 0.5% on T1's synthetic halo and on T2's largest hosts.
   - Uncertainty from a bootstrap over particles and cells. The proxy is a dynamical indicator, not a
     proof of boundness. The **first sampled crossing** of the frozen threshold is reported, with
     any reversals, and as "unresolved order" when the crossing and first cooling fall in the same
     dump interval.
3. **Fluxes.** Sign convention, frozen: the proper radial velocity v_r (including the Hubble term) is
   **positive outward**. Rates are reported as **inflow rate** Ṁ_in = Σ over inward-moving mass of
   m |v_r − v_s| / Δr, **outflow rate** Ṁ_out likewise for outward-moving mass, and **net inflow**
   Ṁ_net = Ṁ_in − Ṁ_out, positive when mass enters; v_s is the surface's own speed. At fixed proper
   radii around the DM centre (frozen from T2), v_s = 0, labelled **instantaneous at a fixed
   radius**. At the aperture radius r_a = 20 pc around the aperture's own centre (§6.6 item 5), the
   surface moves with that centre, so velocities are taken relative to the centre's velocity. At R_200, v_s =
   dR_200/dt by a backward difference over the main progenitor's R_200 at the previous dump. Where no
   valid backward difference exists (a first detection, or a merger where no progenitor holds more
   than half the particles), the R_200 flux is **not reported** at that dump and is flagged; the
   fixed-radius fluxes still are. Recorded for gas and DM separately, with tangential speed as a
   separate diagnostic. Minimum support: 20 DM particles in the shell; below that, flagged.
4. **Gas against DM inflow (V2).** η = Ṁ_gas / ((Ω_b/Ω_c) Ṁ_DM), always kept with both fluxes and
   their residual Ṁ_gas − (Ω_b/Ω_c) Ṁ_DM, and flagged where the DM flux is near zero, outward or
   below support. Gas and DM use **the same surfaces, shell thickness, dump times and
   backward-difference stencil**. η = 1 means cosmic-proportion flux at that surface under these
   conventions; it shows neither material tracking nor a gas-fraction law. The stock ratio
   q = f_g/(1 − f_g) and its change are recorded alongside, so the comparator q/(Ω_b/Ω_c) for
   constant stock fraction can be checked too.
5. **Occupation, event history and hazard, with separate denominators.**
   - *Three fractions, never standing in for one another (S-O1 to S-O3),* per endpoint (E1, the
     cooled label, E2), at each dump, over **all eligible hosts** in a mass bin, coolers and
     noncoolers alike, each with its own curve and crossing:
     - *Current occupation (S-O1):* the host's gas meets the state's cuts at that dump, judged from
       that dump alone. A host whose progenitor cooled and later lost its gas is not occupied now; a
       descendant of a cooled parent counts only if its own gas meets the cuts (S-M1). For the
       comparison with Kulkarni et al., their cold dense gas cuts (T < 0.5 T_vir, n > 100 cm⁻³) are
       applied to the current dump in the same way.
     - *Cumulative ancestry (S-O2):* the host or any progenitor has had the endpoint's first event.
       This is event history, not occupation.
     - *Recent window (S-O3):* that first event fell within a stated window before the dump (frozen
       from T2: provisionally the last 10 grid steps, 11 Myr).
   - *Hazard, per endpoint,* for E1, the cooled label and E2 separately, as the count design's
     **S-R1, S-R2, S-R5, S-R8 and S-M1 to S-M6** (Peter's merger rule, 17:25 UTC):
     - *Starting roster A and complete-link subset C (S-R1):* for each interval, A is every host
       known to be at risk at its start, **fixed before any follow-up in the interval is looked
       at**. Hosts of unknown ancestry (first detected already above the mass floor, with an
       unresolved parent, censored or lost) are reported, not placed in A. C is the members of A
       whose follow-up to the interval's end is observed: an observed first event, an observed merger
       or an observed link at the interval's end. Entrants during the interval are outside both.
     - *Conditional hazard, over C (S-R2):* first events among C divided by the size of C, labelled
       as conditional on complete follow-up. Entrants count toward site counts and exposure, not
       toward that interval's hazard.
     - *Losses and censoring, over A (S-R5):* a member of A outside C is a **loss**, recorded with its
       reason (lost link, missed dump, failed centre, leaving the tracked region, fall below the mass
       floor). The censoring fraction is the number of losses divided by the size of A. Competing
       mergers are recorded separately and are not losses. The cohort ledger, per endpoint and
       interval: the sizes of A and C, entrants, events, mergers (descendant used up, unknown or at
       risk), and losses by reason (§6.6).
     - *Empty sets (S-R8):* a quantity that divides by the size of A or C is reported as unavailable
       when that set is empty, never as zero.
     - *Mergers (S-M1 to S-M4):* a parent with a known earlier event for the endpoint means the
       descendant adds no new first event, though it can count toward current occupation, judged from
       its own gas (S-O1); the continuing main progenitor (largest DM share), if at risk, is censored
       at the merger, with the merger reported as a competing outcome. A known success outranks
       unknown ancestry (S-M2); where its time is uncertain, it exhausts the endpoint for its
       descendants from the latest time in its feasible set onward, and before that the possible
       times are carried as assignments. Otherwise a descendant with a parent of unknown ancestry or
       an unresolved first event has the summary status unknown and is never at risk (S-M3); within
       each assignment, an unresolved parent has one feasible history and the descendant follows S-M1,
       S-M2 or S-M4 under it, while a parent of unknown ancestry stays unknown in every assignment.
       With all parents known at risk, at most one newly observed event is counted, assigned to the
       continuing main (S-M4).
     - *Unresolved order (S-M5):* an event and a merger between the same two dumps are carried both
       ways, as assignments.
     - *Separate histories (S-M6):* a prior E1 does not use up E2, and each endpoint keeps its own
       record.
     - h is reported per interval **with its duration Δt**, and as the **equivalent constant hazard
       rate** −ln(1 − h)/Δt per Myr; no rate when h = 1 or C is empty.
   - *Volumetric site-event rate (S-R3):* first events per comoving volume per unit time, for each
     endpoint, with no risk denominator, so it stays defined when every eligible host succeeds.
   - The mass distribution at first sampled cooling is reported only beside these, as P(M | event).
6. **Translation test.** Every inflow measure is unchanged under a common velocity translation of
   the box, while the gas–DM drift, kept as its own covariate, is unchanged too.

### 6.2 The refinement cap

The floor stops resolution at level 8. It does not set a maximum density: gas can compress further
in unresolved cells, so densities there are reported with the floor flag and not interpreted.
- With the patch: gas with φ ≥ φ_c, and every tracer whose sticky flag is set, is floor-affected
  from then on. Floored gas that mixed below φ_c without a tracer is missed; T1's missed-mass
  measure is reported beside every result that depends on the flag. That measure describes T1's
  test fixture; the main run's missed mass is not measured (§7). A core is floor-affected if any of its linked tracers is flagged or its cells have
  φ ≥ φ_c.
- Without the patch (fallback, if it is not approved or fails T1's acceptance): any gas that at a sampled dump lay in a level-8 cell at a density
  where the floor can act is flagged from then on. A first crossing of either mask is **censored as
  uncertain** if the gas could have reached such a density since its previous sample (its density at
  that sample was within a factor of 4, frozen from T2, of the floor-acting density), as well as when
  it is seen flagged.
- Binding and retention labels for floor-affected gas and its descendants are **censored**.
- A cooled label or E1 event counts only if first seen in gas not floor-affected; otherwise
  "unresolved crossing", unknown for P1 and P2.

### 6.3 Linking gas to units

- **Core links, by membership only:** a labelled core's linked tracers are the tracers in its cells
  (its **members**) at that dump; the 20 pc aperture is not used for links. Each tracer's unit is its
  assignment at the decision date (§5.1). **Host links:** tracers within R_200. They are reported
  separately, and host coverage is never used in place of core coverage. Ten tracers carry about
  1.2 × 10⁴ M☉ on average, so cores with less gas than that will often be unassessable at core level.
- **Partial cooling:** where only part of an E1 component passes 400 K, each connected 400 K region
  is its own labelled core with its own members; the rest of the component is not labelled.
- **Rules:** at least 10 linked tracers; the top unit must hold a **strict majority** (more than half),
  the same rule as §5.1; exactly half, or a tie between units, is "ambiguous"; fewer than 10 is
  "unassessable"; mass recovery (tracer count × mean tracer mass against AMR gas mass) outside a
  factor of 2 is "unassessable". Which units then become unknown is fixed by §5.1's outcome rule:
  every unit that supplies a linked tracer to such a core (or, for a core with none, whose
  descendant contains it), unless that unit is positive through another core. Unknowns stay in
  denominators and are never negatives.
- **Coverage gate, on T2 and again on the holdout:** the gate fails if there are no labelled cores,
  fewer than 5, or more than half of them **ambiguous or unassessable**. On T2, the main run does not
  launch as planned, and Peter chooses between a costed 512³ tracer lattice and restricting the run to
  field statistics and core feasibility. On the holdout, the run closes unscored.
- Positives are never selected by tracer count.

### 6.4 Gas with no detectable progenitor

Gas clumps are found directly on the gas field across the **whole box** (yt clump finder, frozen
overdensity, gas mass ≥ 3 × 10⁴ M☉), at every dump through the reducer, whatever their distance from
a halo. Clumps outside every resolved halo's R_200 with f_g > 0.6 (the SIGO criterion of Williams et
al. 2023) are listed with their particle counts and their tracers recorded (§6.6). The run cannot
give a rate of qualifying first collapses outside haloes: at 1 σ, σ₈ about 0.81 and z ≥ 15 it will
probably make few or none, and each would hold 3 to 8 DM particles (*estimates*). Any such clump is
reported as possibly numerical, and is in P2's universe, never P1's.

### 6.5 Sampled states, censoring and why persistence is not measured

- **What is reported:** for each core and host, the sampled dumps at which it is first seen in E1,
  first seen labelled, first seen retained (E2 onset), and first seen no longer retained (E2 loss),
  each as a bracket between the last dump without and the first dump with the state.
- **Four kinds of missing information, kept apart** (as in the count design's §4):
  - *Left censoring:* a state already present at a host's first detection, or at z = 30, has no
    lower bracket.
  - *Losses:* a host dropped by linking (no descendant holds a strict majority of its particles), a
    missed dump, a failed centre, leaving the tracked region or falling below the mass floor; its
    record ends at the last dump seen, with the reason. A loss from an interval's starting roster A
    counts in that interval's censoring fraction over A (S-R5, §6.1), never as a non-event.
  - *Possible missed events:* a state entered and left between two dumps has no bracket, and a missed
    or failed dump leaves the interval across it unknown; a bracket spanning such a gap is widened,
    never interpolated. T2b's miss rate, relative to its 0.275 Myr window, says how often this happens near n_H ≈ 10² cm⁻³.
  - *Right censoring:* a host with no state change by the endpoint, or by its loss, is reported as
    "no event observed" over its observed coverage (first and last dump seen, gaps listed), never as
    "did not cool".
- **Not measured:** persistence. At 1.1 Myr the dumps only just match a quarter free-fall time at
  10² cm⁻³ (1.115 Myr) and are three times coarser at 10³ cm⁻³ (0.353 Myr), so they cannot show
  uninterrupted exposure. More basically, E3 is defined with supply and forcing off, which a
  cosmological run never does. **E3 is M13's release experiment**, a separate model diagnostic;
  independent validation of E3 is deferred. No core here is called persistent, and a retained state
  is never reported as the M13 endpoint.

### 6.6 What the count model needs (V1 to V3): data contract

Peter chose to record these (16:02 UTC). The list is the count design's draft 2 (35fb81c), revised
with Dots' reviews of drafts 4 to 6 and matched to the count design's drafts 3 and 4 (b36b501 and
e6b6c6b, §4): E1 and E2 are bracketed here, E3 is not. The run does not launch until each item is
shown recorded in T2 and rebuilt, at full cadence, from the compact files and from the reference
records, coolers and noncoolers alike, and the replay gate (§4) is passed or waived by Peter; any
item that fails is declared a gap before launch.

**The reducer** runs on each transient and kept dump in segment 2, from z = 30, on its own cores. Its
unit selection at each dump uses only that dump and earlier ones. The count design's draft 3 (b36b501, §4)
asks for the same eight items with additions (both masks with the conversion, per-core state with
the external term and a common aperture, work terms, and a replay from reduced files); the table
below includes them. For every FoF group of at least 32 particles, and for every gas clump of §6.4, it writes a compact
record keyed by dump time and cycle:

| # | Count design item | Recorded as |
|---|---|---|
| 1 | Early histories from first detection, about 1.1 Myr cadence | Gas and DM centres (DM density peak; gas density peak and gas centre of mass), each with position and velocity, at every transient dump from z = 30; a progenitor first detected at a dump is recorded from that dump on, with "first detection" flagged. Missed dumps listed as unknown intervals |
| 2 | Host profiles | Enclosed DM and gas mass at the frozen fixed proper radii and at R_200; the **potential profile** Φ(r) at those radii from the isolated self-potential of the mass within the largest fixed radius, zero at infinity, so the same reference holds at every dump; and the **work terms** within each fixed radius: the gas-weighted potential change ∫ρ_gas ∂Φ/∂t dV between consecutive dumps (same reference, same gas), and the potential-energy flux through each surface (item 4), from which the time-dependent work of a deepening potential is computed. The stored Enzo potential at the DM centre alongside, as a diagnostic |
| 3 | Shell fluxes through moving shells | Gas and DM Ṁ_in, Ṁ_out and Ṁ_net at the fixed radii and at R_200 (§6.1), plus the surface speed v_s and a flag where it is undefined; and at the aperture surface r_a around the aperture's own centre (item 5), moving with that centre, so the aperture's initial state and its later supply share one surface |
| 4 | Incoming gas state and energy | At each surface, **weighted by the inward mass flux in the surface's frame**: T, x_H₂, x_e and the other Grackle species fractions; radial and tangential momentum flux relative to the surface; and kinetic (in the surface frame), thermal enthalpy and potential energy fluxes, the last with item 2's reference |
| 5 | Aperture record and core state | **Aperture record, for every host from first detection and every decision unit at z = 22 and z = 18, at every dump, with or without E1** (the count design's §2.3 initial state): in the **aperture**, a sphere of fixed proper radius r_a = 20 pc (frozen) centred as the count design's **S-F1**: the gas centre of mass within r_a, iterated from the DM density peak until it moves less than 1% of r_a, at most 20 times, with the convergence flag and iteration count saved; a host that does not converge is flagged and treated as **unknown coverage** at that dump, and its DM-peak record is still saved. **Internal motions (S-F2):** the bulk velocity within r_a is removed once, and the homologous fit v_r = a r, the spin J and the residual dispersion are measured in that gas bulk frame, at every dump **including first detection**. **Boundary flux (S-F3):** measured relative to the moving centre, whose velocity is a backward difference of its proper position from the previous dump; at first detection there is none, so supply for the interval ending at the first save is unavailable and flagged, and measured supply starts with the first interval bounded by two saves. Recorded: gas mass, centre and bulk velocity, n_H, T, x_H₂, x_e (mass-weighted and at the peak), the mass-weighted radial velocity ⟨v_r⟩ in the bulk frame (proper, with the Hubble term), the slope a of the mass-weighted fit v_r = a r, the gas angular momentum J, the gas inertia tensor about the centre, the residual kinetic energy K_res after removing the bulk, homologous and solid-body motion (through the inertia tensor), gas-only thermal, kinetic and self-gravitational energies, the external term (the gas's potential energy in the field of all other mass, item 2's reference), and the floor and finest-level flags; so the **S-F4** mapping (edge speed a r_a with (4/3)⟨v_r⟩ as a check, σ² = 2K_res/(3M), energy closure, and the infeasible flag when the model's radial plus rotational energy exceeds the measured kinetic energy) can be computed. The aperture's sphere is also a **flux surface** (item 3), around the same centre, so supply into it is measured at the same surface. The same record is repeated around the DM density peak as a sensitivity case, and the same quantities within each other fixed radius. This is the **pre-cooling state** for every host, including those that never cool. **Separate flags (S-F5):** present at the run's first save; left-censored for E1; left-censored for the cooled label; left-censored for E2; centre failed; no backward centre velocity. Presence at the first save and left censoring can overlap. **Core state, for every core:** Cores are all connected regions of E1-masked gas (yt clump finder within the E1 mask), so a host can have several. For each: an ID and lineage (item 7), gas mass, radius (mass-weighted and half-mass), centre and bulk velocity, n_H, T, x_H₂, x_e (mass-weighted and at the peak), whether it also carries the cooled label, gas-only thermal, kinetic and self-gravitational energies separately (softening as §6.1), the **external term** (the core gas's potential energy in the field of all other mass, with item 2's reference), contraction speed (mass-weighted radial velocity of core gas relative to the core centre, proper, with the Hubble term), the floor-affected flag, and a finest-level flag (any core cell at level 8). The same quantities are also recorded in a **common aperture**, a fixed proper radius (20 pc, the same radius as the host aperture) around the core's density peak, so the one-zone model's initial state can be rebuilt the same way for every core |
| 6 | Event brackets | Built from the records, per core and per host, including hosts with none: brackets for E1, the cooled label, E2 onset and E2 loss, with each of the four kinds of missing information marked (§6.5). No E3 bracket |
| 7 | Links through mergers and splits | Host links: progenitor IDs and each one's DM particle share from the previous dump, with the merger bracketed by the two dumps; for each endpoint, the merger brackets and whether each progenitor was used up, unknown or at risk, which feed the cohort ledger. Core links: a core inherits the ID of the previous core holding the most of its tracers; when one core splits, the largest share keeps the ID and the others get new IDs that record their parent; when cores merge, the merged core records every parent. **Core IDs are tracking IDs only (S-B6):** a labelled core's ID follows its gas between dumps; it does not establish an E3 site, which is defined in the reduced model only (S-E3), and it does not enter rule-S's birth calculation. No star or sink forms in this run, so seeds and individual births (S-E4, S-E5, S-B1 to S-B5) are not recorded |
| 8 | Prediction-time split | Every record carries its dump time and cycle; features for the z = 22 and z = 18 decisions are built only from records at those dates or earlier (§5.1) |

To rebuild outcomes after transient dumps are deleted, it also keeps:
- **tracer records:** for tracers within 3 R_200 of any recorded group, within any recorded clump, or
  within any host's aperture (or its DM-peak sensitivity sphere) or 20 pc of any core, wherever that is: ID, position, n_H,
  T, x_H₂, x_e, φ and the sticky flag;
- **memberships and link IDs:** each core's and each labelled core's member tracer IDs at each dump,
  which are the link IDs of §6.3;
- **unit assignments:** each tracer's unit at z = 22 and z = 18 (§5.1);
- **DM linkage:** each dump's FoF group membership as a per-particle group ID (compressed), so units,
  main progenitors and descendants can be recomputed;
- **decision units:** the list of P1-eligible units at z = 22 and z = 18, with the reason for each
  exclusion;
- **cohort ledger:** for each endpoint and interval, §6.1's ledger (S-R5): the starting roster A,
  the complete-link subset C, entrants, events, mergers and losses by reason, with each host's ID in
  A and its fate, so the censoring fraction over A can be recomputed; built from the reducer's
  records and again from the reference record (§2).

**V1, the collapse rule against the run, for E1 and E2 only.** Two modes, named separately: a
**forecast**, which starts every unit, cooler or not, from its aperture record at first detection
(item 5), is driven by the measured supply through the aperture surface up to the decision date,
and after it by the model's own supply prediction from the host's state at that date; and a
**conditional replay**, driven by the measured supply to the end. A unit already meeting E1 or E2 at
first detection is counted but left-censored for that event, and its timing is not forecast.
Noncoolers enter as units with no event observed by the endpoint. The replay is not a prediction.
Both are frozen and tested on T2 first, and compared with measured brackets under the four kinds of
missing information (§6.5). E3 is not tested here; the count model's E3 rests on M13's release
experiment. **One gate** with the count design: unique data (the main run's transient dumps) are
deleted only after T2's full-cadence check and replay have passed, or under Peter's written waiver
that names deletion of those unique files and states that V1's data sufficiency is unverified
(§2, §4). The reference records are kept either way, so V1 can still run on them. Without a frozen rule, V1 on the main run is deferred and
the reducer records the data anyway.

**V0, the initialization check (the count design's §2.3):** the run supplies every host's aperture
record from first detection. **Matched selection:** a host's first detection is the first dump at
which its FoF group has at least 32 DM particles and lies above the completeness limit (§6.1), the
same selection the tree's mass floor is to use; earlier, smaller groups are recorded but flagged.
The comparison is at matched host mass and redshift, with already-present and left-censored hosts
kept apart (S-F5). **Mapping to M13's variables:** as the count design's **S-F4**, from item 5's
records. The centre, frames and flux are item 5's (S-F1 to S-F3).

**V2, gas inflow against DM inflow:** η, both fluxes and the residual at matched surfaces and times,
with q alongside (§6.1).

**V3, inflow beyond halo properties:** P1a and P1b (§5.1). A null gain for this score and sample
does not reduce the count model's rule to a halo-only law.

## 7. What it cannot show

- **Star formation or feedback.**
- **Persistent, uninterrupted collapse (E3):** a driven run cannot switch supply and forcing off, and
  sampled dumps cannot show continuity (§6.5). That test is M13's release experiment.
- **States between dumps:** results are about sampled states; T2b's miss rate is the only measure of
  what is missed.
- **Large-scale statistics:** halo counts over time, rare early halos, region-to-region variation with
  streaming. One box at one speed cannot calibrate the cosmic distribution.
- **A streaming effect:** one speed, no 0 σ control; pre-z_init streaming omitted, with no claimed
  direction for the error.
- **Robustness:** one realization, one small box.
- **Radiation, HD and metals:** no light in the LW band (11.2–13.6 eV) or in the continuum below
  it (from the H⁻ photodetachment threshold near 0.76 eV to 11.2 eV) is included (S-U1), so the run
  shows neither H₂ photodissociation nor H⁻ photodetachment. Where the count design or rule-S adds
  such light, its bands, spectra and line transfer follow S-U1 to S-U4, not this run.
- **Missed floor-affected mass in the main run:** T1's 1% limit describes its test fixture only.
- **Structure smaller than level 8 resolves:** the floor stops resolution there, at densities of a few
  10² to about 10³ cm⁻³ depending on temperature; gas can be denser, unresolved.
- **Exact material tracking:** velocity tracers do not follow mixing.
- **A rate of collapse outside haloes** (§6.4).
- **Code dependence:** one code, one hydro scheme.
- **M05, S4-07 or M20.**

## 8. Requested change (for Peter's approval; not applied)

Milestone **M22 (STG-04) - Minimal 3D streaming run on yixin**, bounded to the T0 to T3 tests (with
T2b) and **one main realization**. Target: cooled and retained gas at sampled states under imposed
streaming, and inflow prediction. Owner rows:
1. Freeze this plan and the V1 to V3 data contract with the count design (Dots accepts; Peter
   approves the plan and the scope change).
2. T0 (Peter's approval on its own).
3. Installs, including the Enzo floor patch after Dots reviews its diff (Peter approves the list T0
   produces), and T1.
4. T2, T2b and T3; the combination test, forecast and the A, B or stop choice recorded.
5. Analysis amendment, reducer and driver frozen from T2 (Dots accepts; Peter approves).
6. Main run (Peter's approval after the forecast; one attempt plus one failure retry).
7. Scoring once at the common z = 16 endpoint, report, closure (scored, imprecise or unscored).

Acceptance: test records and forecasts committed; the run reaches z = 16 or stops under a recorded
rule; every kept file hashed; scoring once under the frozen amendment; the report separates
measured, imposed and uncertain, and claims nothing about persistence. Any second realization, other
streaming speed, star-formation physics, the release experiment, or the analytical counting layer is
outside M22.

File actions after approval: M22 in `tabilet/memory-bank/milestone.md` and `status-M22.md`; one
line in `AGENTS.md`'s boundaries; Enzo (with the patch), Grackle, the IC generator and the venv in
`tech-stack.md` after T1; the M22 route in `tabilet/stages.md`. M05, M13, M16 and S4-07 unchanged.

## 9. Decisions for Peter

1. Send draft 11 to Dots? The count design's draft 7 and the rule-S note's draft 5 are accepted
   and stay as they are.
2. Decided (16:02 UTC, "Record them"): the run records the count model's items from z = 30; T2
   measures what the extra saves cost, and the combination test decides any fallback, which comes
   back to Peter before launch.
3. Decided (16:43 to 16:46 UTC): the run tests cooling, retention and inflow prediction at sampled
   states and makes no persistence claim; M13's release experiment is the separate diagnostic.
   Decided (17:25 UTC): the count design's merger rule (§6.1).
4. Later, only if needed: a written waiver to launch before the count design's rule is frozen and
   replayed on T2, which names deletion of the main run's unique transient dumps (§2, §4); and, if T1
   finds no write-time digest, whether to go on in the weaker read-back mode (§2). No waiver can
   make P1 scorable without T2's full-cadence check.
5. After Dots accepts: the plan, M22, and T0 on its own; then the install list, including the Enzo
   patch and the IC generator choice.
6. T1 to T3 from a run sheet; the main run needs its own yes after the forecast.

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
- Barnes & Hut (1986), Nature 324, 446: tree method for gravitational sums.
