# Milestones

STG-02 is complete through M11. Stage 3 is the physics study (M12–M15); Stage 4 is the comparison (M16, formerly M13). The M05 data no-go still applies to that comparison. The project now has six stages.

## STG-01 milestones

### M01 - Define and detect candidate gas patches

**Stage:** STG-01 · **Status:** [Complete](status-M01.md)

**Research context:** Can early gas motion identify regions that later feed cold, gravitationally bound cores? STG-04 tests that hypothesis with cosmological simulations. M01 establishes whether we can measure a candidate feeding region in 3D under controlled conditions.

**Scope:** Specify and run a reproducible, blind synthetic benchmark. The first target is a low-density-contrast volume feeding the same moving layer from both sides. One-axis inflow is the first test case; it leaves the eventual patch definition open. The detector uses 3D gas density and velocity without a density-peak seed. AI assists with design and code; the benchmark evaluates the numerical detector.

**Acceptance:** Freeze the test cases, scales, reference frame, scoring rules, and success thresholds before unblinding. Report location, orientation, volume overlap, missed detections, and false positives on throughflow and null controls. Record a go/no-go against those criteria, including any failure modes. Passing establishes recovery in the prescribed fields only.

**Evidence:** [M01 benchmark scope](../../docs/m01-patch-comparison.md#m01-blind-synthetic-benchmark) and [held-out results](../../experiments/m01/RESULTS.md).

### M02 - Summarize primordial hydrogen chemistry and cooling

**Stage:** STG-01 · **Status:** [Complete](status-M02.md)

**Acceptance:** Document what drives gas-phase H₂ formation in predominantly neutral gas, when molecular cooling competes successfully with compression and residence times, and how shocks, HD, and dissociating radiation can change the result. Define the temperature, chemistry, retention, and gravity measurements needed to distinguish a cold bound core from temporary compression. Keep protostar formation and stellar mass separate from the core outcome.

**Evidence:** [Hydrogen and molecular cooling research note](../../docs/m02-hydrogen-cooling.md) [independent cold-core outcome](../../docs/m02-core-outcome.md), and [reduced one-zone results](../../experiments/m02/README.md).

### M03 - Summarize one-axis inflow and test the pancake definition

**Stage:** STG-01 · **Status:** [Complete](status-M03.md)

**Acceptance:** Benchmark 1-, 2-, and 3-axis convergence at matched density and net flux, plus throughflow, shear, frame shifts, and prescribed tracer motion; distinguish the upstream neutral Jeans/filtering scale, the thickness of a cooled sheet, and its fragment spacing. Document how initial power, tides, and gas pressure affect the comparison. Specify the chain of observables from early two-sided inflow to H₂ cooling and bound fragmentation, with a clear distinction between kinematic examples and physical evidence.

**Evidence:** [M03 geometry and physics handoff](../../docs/m03-inflow-pancake.md) [reproducible geometry benchmark](../../experiments/m03/README.md), and [pancake and cooling literature](../../docs/m01-pancake-literature.md).

### M04 - Summarize the conventional dark-matter minihalo route

**Stage:** STG-01 · **Status:** [Complete](status-M04.md)

**Acceptance:** Summarize how minihaloes gather primordial gas and how H₂ cooling allows the gas to collapse into a core. Record how redshift, streaming, and Lyman–Werner radiation affect cooling thresholds. Distinguish a halo, a gas clump, and an assigned stellar outcome. Define and exercise a common early sampling frame for density, tides, halo context and separate flow features. Preserve the independent M02 core endpoint and include regions outside catalogued halos and without gas peaks.

**Evidence:** [Conventional minihalo research and comparison protocol](../../docs/m04-minihalo-baseline.md) and [synthetic feature assembly](../../experiments/m04/README.md).

### M05 - Specify and qualify a real-data pilot

**Stage:** STG-01 · **Status:** [Complete: science no-go](status-M05.md)

**Depends on:** M01–M04.

**Acceptance:** Define the minimum pre-outcome 3D fields, sampling window, resolution, and coverage of comparably resolved core-forming and core-free regions. A candidate route is qualified only after inspecting real samples. If none qualifies, record a no-go and a constrained fallback; a software fixture cannot validate the research hypothesis. Keep Hirano outreach deferred until the patch examples clarify the request and Peter explicitly approves any contact.

**Evidence:** [Updated data pilot and audit](../../docs/m05-data-pilot.md), [qualification checks](../../experiments/m05/requirements.json), and [route decisions](../../experiments/m05/gate-results.json).

## STG-02 milestones

### M06 - Specify the coupled linear theory and validation checks

**Stage:** STG-02 · **Status:** [Complete](status-M06.md)

**Acceptance:** Freeze the coupled gas/CDM gravity and thermal equations, velocity units, recombination handoff and matched comparison rules. Run exact pressureless, proper contraction and sightline projection checks.

**Evidence:** [Physics and handoff](../../docs/m06-linear-physics.md).

### M07 - Compute the coupled neutral-gas baseline

**Stage:** STG-02 · **Status:** [Complete with validation limits](status-M07.md) · **Depends on:** M06.

**Acceptance:** Produce reproducible, signed and phase-coherent gas/CDM density and velocity transfers and gas thermal history from near recombination to roughly z=10. Verify units, gauge conversions, continuity limits and k/redshift/tolerance convergence. Compare to a reference under matched assumptions; report smoothed statistics on predeclared 10⁵–10⁷ M_sun scales.

**Evidence:** [Coupled baseline and limits](../../docs/m07-coupled-baseline.md).

### M08 - Measure sensitivity to baryon gravity and thermal closure

**Stage:** STG-02 · **Status:** [Complete](status-M08.md) · **Depends on:** M07.

**Acceptance:** Hold background, initial fields and thermal closure fixed while dropping the baryon perturbation sourcing term after the matching epoch. Measure differences in both species' densities and convergence versus scale and redshift. Run thermal simplifications separately.

**Evidence:** [Sensitivity results and limits](../../docs/m08-gravity-sensitivity.md).

### M09 - Establish the linear limits and hand off the full-density control

**Stage:** STG-02 · **Status:** [Complete](status-M09.md) · **Depends on:** M07–M08.

**Acceptance:** Report linear validity and proper contraction under declared scales/thresholds. Build the full-volume density-to-flow null before any real-space selection. Compare spherical and sheet-aligned aperture contrasts on matched synthetic cases, and measure Jeans and pressure-history diagnostics. Deliver the reproducible controls and their limitations for Stage 3; leave the independent first-core data gate intact.

**Evidence:** [Patch boundaries and linear limits](../../docs/m09-linear-boundaries.md).

### M10 - Identify filaments within sheets and knots within filaments

**Stage:** STG-02 · **Status:** [Complete](status-M10.md) · **Depends on:** M03, M09.

**Question:** Can we distinguish a gas filament supplied by its parent sheet, and a compact knot supplied by that filament, from a projected crossing, shear, a density peak without inflow, or the same structure detected at several scales?

**Scope:** Begin with local moving frames for the parent sheet and filament. Measure contraction normal to the sheet, in-plane contraction toward a filament spine, and convergence along a spine toward a compact knot. Record density contrasts for several matched boundaries, signed face and axial mass flux, connectivity, coherence over time, and parent-to-child gas association. Allow multiple children, no child, filaments without a sheet parent, and compact collapse outside filaments. Treat a geometric knot as a candidate until gravity and cooling are assessed.

**Acceptance:** Freeze common search scales, overlap/identity rules, resolution, and noise/rotation tests before unblinding. Run controlled cases for a sheet without a filament, a true nested sheet–filament–knot configuration, a projected crossing, shear and pass-through, and independent compact convergence. Compare density-only, flow, tides and the M09 full-volume density control at matched support. Report missed detections, false positives, identity across scale, and sensitivity to the boundary and parent frame. Passing verifies a measurement, not the cosmic abundance of nested structures.

**Evidence:** [Nested flow and high-contrast results](../../docs/m10-nested-patches.md).

### M11 - Test when a sheet-fed filament or knot can fragment

**Stage:** STG-02 · **Status:** [Complete](status-M11.md) · **Depends on:** M02, M03, M09, M10.

**Question:** Which combination of mass supply, cooling, gravity and retention allows a candidate filament or knot to grow into a cold, bound gas core?

**Scope:** Use analytical limits and controlled reduced models to compare sheet surface density, filament mass per unit length, transverse support, along-spine perturbations and the knot's gas binding. Compare instability growth, net cooling (including H₂), free-fall, advection/residence, and the measured lifetime. Keep the upstream filtering length, sheet thickness, filament width, and knot spacing separate. Use the isothermal infinite sheet/cylinder only as limiting cases; test finite size, ongoing accretion, rotation or shear, and external confinement separately. Allow prompt collapse, transport without retention, fragmentation outside a parent sheet, and no collapse.

**Acceptance:** Recover the sheet and cylinder limiting cases under their assumptions, then sweep physically motivated inputs rather than selecting a single patch size. Report where a candidate fails, remains indeterminate, or plausibly reaches a cold, retained and gas-self-bound state. Separate gas self-gravity from host confinement. Make the outcome independent of the M10 flow score. A favorable balance suggests a core pathway to test; it does not demonstrate protostar formation or a stellar rate.

**Evidence:** [Fragmentation limits and paired spherical comparison](../../docs/m11-fragmentation-comparison.md).

## STG-03 milestones

No qualified cosmological simulation dataset is required for M12–M15. Start from laboratory/theory rates, conservation laws, reduced calculations, and published model comparisons. Record what is measured, what is imposed, and what remains uncertain. A positive result at one milestone establishes only that milestone's endpoint.

**First-star baseline and cosmic clock.** For the pre-stellar calculation set incident stellar Lyman–Werner radiation and stellar H⁻ photodetachment to zero. Keep the CMB and residual electrons; retain the M12 irradiated runs as feedback controls for regions already reached by stellar radiation. Track time in proper Myr from an identified onset redshift to a specified evaluation redshift using the Stage 2 cosmology: Δt = ∫ from z_eval to z_onset of dz/[(1+z)H(z)]. The age at evaluation is an upper bound; the onset of sustained inflow and the gas residence time provide tighter constraints. Carry event times forward on the same clock so overlapping processes are not double counted. If a trajectory ends before an endpoint is resolved, report it as unresolved by the chosen deadline and distinguish it from demonstrable dispersal or failure.

### M12 - Quantify cooling in primordial gas

**Stage:** STG-03 · **Status:** [Complete with reduced-model limits](status-M12.md) · **Depends on:** M02, M11.

**Question:** Which neutral or partially ionized metal-free H/He histories cool enough, and fast enough, to lose significant thermal support while gas is still present?

**Acceptance:** Compare net radiative cooling against compression and shock heating, with H₂ abundance evolved rather than fixed in the main calculation. Test dependence on residual ionization, density/temperature histories, dissociating radiation, shielding, and the CMB temperature where relevant. Evaluate HD only in its plausible regime. Benchmark adopted rate fits and their validity limits; report time to a declared cold molecular state and distinguish that from self-binding. Include a cooling failure and a short-residence control. Hand off thermal histories and uncertainties to M13.

**Evidence:** [Primordial cooling results and limits](../../docs/m12-primordial-cooling.md).

### M13 - Distinguish a persistent bound core from cold or confined gas

**Stage:** STG-03 · **Status:** [Complete within reduced-model limits](status-M13.md) · **Depends on:** M11, M12. The former simulation milestone M13 moved to M16.

**Question:** When can a cooled condensation retain its own gas and continue contracting after inflow weakens? Which apparent condensations rely on a host potential or pressure for confinement?

**Acceptance:** Compare thermal energy, relative motions including rotation and turbulence, gas self-gravity, and any surface, host or tidal terms. Keep gas-self-binding and external confinement separate. Test sensitivity to boundary, resolution, mass exchange and tracking interval. Require consistent binding and persistence, not an instantaneous density/velocity or negative-energy flag alone. Exercise unbound cold flow, transient compression, and bound compact cases alongside sheet-fed and filament-fed cases. Hand off a reproducible bound-core protocol and trajectories to M14 and M16.

**Clock check before the binding handoff:** Anchor test trajectories in cosmic time and vary the assumed onset and available residence. Evaluate cooling and binding on the same history. Report the redshift/time of any persistent binding and whether it is reached before gas leaves or the stated evaluation epoch. Treat the M12 fixed-redshift CMB as a local control; use a varying CMB along a cosmological trajectory or quantify the fixed-redshift error before relying on that approximation.

**Evidence:** [Primordial gas binding, matched interventions and cosmic time](../../docs/m13-primordial-binding.md).

### M14 - Follow a bound primordial core to a hydrostatic protostar

**Stage:** STG-03 · **Status:** [Reduced-model checks complete; physical seed unresolved](status-M14.md) · **Depends on:** M13.

**Question:** What evidence distinguishes runaway gas contraction from a central object supported by pressure?

**Acceptance:** Track the high-density equation of state and the ordering of chemistry and radiative transfer: three-body molecular formation, opacity and photon escape, H₂ dissociation, then the possible development of a hydrostatic protostellar seed. Document which regimes a reduced model can span and compare with a primary radiative-hydrodynamic model such as [Omukai & Nishi (1998)](https://arxiv.org/abs/astro-ph/9811308). Specify quantitative diagnostics for a pressure-supported centre, and flag unresolved collapse or sink-only outputs instead of labeling them protostars. Report dependence on angular momentum and assumed accretion as limitations or controlled variants. Hand off seed properties and uncertainty ranges to M15.

**Evidence:** [Primordial chemistry and spatial pressure-support tests](../../docs/m14-primordial-protostar.md). M15 can use literature seed scales in conditional controls; an M13-linked, project-calibrated seed remains open.

### M15 - Test when accretion leads to sustained hydrogen burning

**Stage:** STG-03 · **Status:** Planned · **Depends on:** M14.

**Question:** Under which accretion and thermal histories does a primordial protostar reach sustained central hydrogen fusion, and what can limit growth before it does?

**Acceptance:** Compare accretion and thermal-adjustment time scales using declared histories and appropriate metal-free stellar-structure references such as [Omukai & Palla (2003)](https://arxiv.org/abs/astro-ph/0302345). Distinguish luminosity powered by accretion or contraction, transient nuclear burning, and sustained hydrogen burning supported by the stellar structure/energy budget. State limitations from feedback and stellar microphysics. Deliver the final evidence map from cold gas to a star, including ambiguous outcomes. A model's star label does not turn a gas-core count into a measured stellar abundance.

## STG-04 milestones

### M16 - Test patch-to-core predictions across simulation assumptions

**Stage:** STG-04 · **Status:** Blocked pending the Stage 3 handoff, the [Stage 4 readiness checklist](stage-4-readiness.md), and qualified first-core data. Formerly planned as M13 in Stage 3.

**Scope:** Predeclare early candidate and late outcome windows. Find later cores independently of early geometry, motion or sink creation criteria; trace early gas to late cores across the same regions. Compare spherical Jeans, shape-aware density, nested flow and spherical-plus-nested selection at matched follow-up budgets, with common halo, tide and streaming controls. Preserve the M11 Jeans-missed example (early aperture about 0.40 of its spherical Jeans mass) as a separate hypothesis, not a rate estimate. Keep standard ΛCDM as the baseline; if suitable controlled model variants exist, compare changes in initial small-scale power at matched phases separately from changes in gas pressure/thermal history or measurement windows. Keep cores, protostars and sustained hydrogen-burning stars as distinct evidentiary claims.

**Acceptance:** Reapply the M05 data gate to actual same-region sequences with independent evaluation regions. Report distinct cooled and persistently gas-bound outcome counts, incremental recovery and follow-up costs, false positives, null outcomes and unassessable cases. Audit resolution, cadence, chemistry, radiation, feedback and sink rules; label conclusions as supported across tested assumptions, conditional on the tested model, or unassessable. Treat simulations as tests, not observational facts. No data request, outreach or transfer is implied by this plan.
