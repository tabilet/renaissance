# Milestones

STG-02 is complete through M11. Stage 3 begins with the planned physics study (M12); the M05 data no-go still applies to the later comparison (M13). The project retains five stages.

## STG-01 milestones

### M01 - Define and detect candidate gas patches

**Stage:** STG-01 · **Status:** [Complete](status-M01.md)

**Research context:** Can early gas motion identify regions that later feed cold, gravitationally bound cores? STG-03 tests that hypothesis with cosmological simulations. M01 establishes whether we can measure a candidate feeding region in 3D under controlled conditions.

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

### M12 - Derive the physical pathway from primordial gas to a star

**Stage:** STG-03 · **Status:** Planned · **Depends on:** M02, M11. **Data:** No qualified cosmological dataset required.

**Question:** Under what conditions can predominantly neutral, metal-free H/He gas form an accreting protostar and then a hydrogen-burning star? Where do our diagnostics stop being able to distinguish those outcomes?

**Scope:** Build on M02's H₂ chemistry and independent cold-core endpoint. Trace compression and net cooling, retention and gas binding, high-density chemistry and opacity, the dissociation of H₂ and subsequent formation of a hydrostatic protostellar seed. Treat accretion, angular momentum, radiation/feedback and the onset of sustained hydrogen fusion as subsequent evolution. Compare sheet-, filament- and minihalo-fed histories under shared physical criteria; geometry alone does not establish the outcome. Use analytical balances, published rate and opacity inputs, and simplified models where their assumptions apply.

**Acceptance:** Produce an evidence map and a reproducible set of limiting estimates or reduced trajectories with uncertainties and failure cases. Specify what each stage can actually demonstrate: transient cold gas, persistent bound core, hydrostatic protostar, or sustained hydrogen burning. Record which claims follow from physical balances and which depend on detailed radiative hydrodynamics or stellar-evolution models. Treat gas-core and sink-particle labels as distinct evidence. Use [Omukai & Nishi (1998)](https://arxiv.org/abs/astro-ph/9811308) and [Omukai & Palla (2003)](https://arxiv.org/abs/astro-ph/0302345) as primary model examples, not observational ground truth.

### M13 - Test patch-to-core predictions across simulation assumptions

**Stage:** STG-03 · **Status:** Blocked pending M12 and qualified first-core data.

**Scope:** Predeclare early candidate and late outcome windows. Detect late cores independently of the early geometry scores, trace gas association over time, and compare sheets, filaments, knots and other pathways with the same independent core labels. Audit resolution, cadence, gas chemistry and radiative inputs, sampling/selection, and whether sink criteria already use convergence. Prefer controlled variants or independent simulation suites where genuinely comparable; different suites alone do not isolate a cause. No additional data request or outreach is implied by this milestone.

**Acceptance:** Reapply the M05 qualification gate to actual same-region output sequences, including nondetections and unresolved or ambiguous cases. Use independent regions for evaluation. Label each result as supported across tested assumptions, conditional on the tested model, or unassessable. State explicitly what is unresolved if resolution, radiation/chemistry/feedback variants, or independent gas-only core labels are missing. Report 0, 1 or multiple cores and failure/indeterminate rates. A simulation result tests a prediction under specified assumptions; it is not direct evidence that stars formed this way in nature.
