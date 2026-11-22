# Milestones

STG-02 is current. M01–M05 are complete. M05 recorded a data no-go for the first-core pilot; existing literature and protocol notes are starting evidence, not acceptance. The five-stage roadmap is unchanged. The earlier combined M01 scope is split below; its research notes remain in `docs/`.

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
