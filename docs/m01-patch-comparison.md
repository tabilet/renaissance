# Stage 1 Patch Comparison and Data Feasibility

This protocol preserves the combined research discussion that led to [the Stage 1 milestone split](../tabilet/memory-bank/milestone.md). M01 owns early patch detection; M02–M05 own chemistry, the pancake comparison, the halo baseline, and data feasibility.

## M01 blind synthetic benchmark

**Question.** Can a reproducible numerical detector locate and delineate a 3D gas-feeding volume around a hidden layer in nearly uniform gas? This is measurement development for the research project. ChatGPT can help design, implement, and review the benchmark; the executable detector is the object under test.

- **Inputs:** Gridded gas density, three velocity components, and declared coordinates, units, and time convention. Build the first benchmark in a specified non-expanding frame; treatment of cosmic expansion belongs to later cosmological applications.
- **Fixture and controls:** Prescribe a finite region on both sides of a common moving layer. Include pure throughflow and a null field, vary center, orientation and bulk motion, and keep the truth masks and geometry separate from detector inputs. Report tests with zero, one, or several weak gas density peaks as separate cases or sensitivity checks. A single frame tests instantaneous geometry; persistence or trajectory-based recovery requires multiple early frames and should be labeled separately.
- **Protocol:** Specify geometry, scoring tolerance and search scales before examining held-out outputs. Use development cases to choose parameters and fresh held-out cases to measure performance. Generate candidates without density-peak seeds or truth coordinates. Record the predicted region and layer normal, and score center displacement, unsigned normal-angle error, intersection-over-union of feeding volumes, missed detections and false positives. Record parameters and seeds for reproducibility.
- **Handoff:** A pass qualifies this detector for further patch comparisons, not a claim about physical collapse. M02 supplies chemistry and core diagnostics; M03 compares sheet-first and other inflow geometries; M04 supplies the conventional halo baseline; M05 checks data feasibility. STG-04 measures whether early flow improves prediction of cold bound cores against density and halo baselines with matched tidal and streaming controls where available.

**Status:** The [held-out benchmark](../experiments/m01/RESULTS.md) passed its synthetic recovery gate. The earlier analytic flux calculations remain separate sign/convention checks.

## Hypothesis and unit of comparison

Does the 3D motion of predominantly neutral primordial gas help identify the patches that will supply later cold, self-gravitating cores? The patch is the proposed physical object and its definition remains open. Density maxima at a declared smoothing scale are measured as an attribute, not required as seeds for the velocity methods. Record the number of baryonic peaks and distinguish them from dark matter peaks and later host haloes.

Use a common sampling frame, such as an outcome-blind multiscale grid in each zoom region, that includes locations with and without known haloes. Restrict halo-centered comparisons to a separate diagnostic when the accessible data require it. Generate candidates before inspecting outcomes, and evaluate all methods on the same early regions, scales, and lead times. Compare coverage and false positives as well as successful matches; report split and merged patches and patches that yield zero, one, or multiple cores.

## Candidate definitions

1. **Boundary inflow.** Score net inward mass flux through closed apertures of fixed proper size about moving centers, with positive sign for inward flux. Measure gas velocity relative to the aperture boundary, accounting for Hubble expansion, and distinguish net flux from simultaneous inflow and outflow. Test persistence if the early output cadence permits it.
2. **Contraction along multiple axes.** Use eigenvalues of the symmetric gas velocity gradient at a common smoothing scale. Compare one-axis and multi-axis compression at matched divergence. Test whether connected converging cells form coherent candidate regions. State whether each diagnostic uses peculiar gradients or proper gradients (the latter include Hubble expansion).
3. **Short-window trajectory basin.** Integrate gas tracers, or paths in the resolved velocity field, over a fixed early interval. Group material with a shared destination or that contracts together. End the feature window at the prediction time. Neither later cores nor future star-particle positions enter this definition.

## First patch examples

- Nearly uniform gas with coherent three-axis convergence: candidate accumulation even without a gas density peak at the chosen scale.
- One-axis compression: match the net inward flux to the three-axis case and check whether the gradient and trajectories distinguish sheet formation.
- Uniform through-flow: equal inward and outward flux across a stationary volume; zero flux across a volume translating with the gas.
- One feeding region containing multiple weak peaks: vary whether the trajectories approach a common destination or separate destinations. Allow either geometry to be detected, without using a subsequent core to set the boundary.

These are prescribed kinematic cases, not self-consistent cosmological solutions or proof of collapse. Use a neutral-gas Jeans reference and a filtering-scale sensitivity case based on the thermal history. Declare the aperture and smoothing conventions, time window, and scales before comparing against any outcomes.

## Molecular cooling and the sheet-first route

The early patch is predominantly neutral H/He. Residual electrons catalyze gas-phase H₂ through the H⁻ channel. Retained compression can raise the density enough for H₂ line cooling to offset compressional and shock heating. Record gas density, temperature or internal energy, H₂ abundance, and, where available, electron abundance and radiative cooling and heating rates. Compare the cooling time with gas residence, compression, and dynamical times as diagnostics, with no universal threshold assumed. Classify outcomes as transient passage, a retained sheet or filament, or one or more cold, self-gravitating cores.

A Zel’dovich pancake is a roughly two-dimensional sheet produced by collapse first along one principal axis. This is a pressureless gravitational picture. Gas can shock when streams meet and may form a cooling sheet; to produce stars it must subsequently condense into bound three-dimensional cores. Keep a sheet-first route and direct compact convergence as competing, potentially overlapping pathways. Initial power and tidal geometry help set which flows converge at each scale; gas pressure, chemistry, and subsequent cooling help determine what fragments.

Use the neutral-gas Jeans length and the thermal-history filtering scale to motivate the upstream search range before inspecting outcomes. Measure the sheet thickness and the in-plane spacing of bound fragments separately. The cooled sheet’s sound speed and gas surface density affect its in-plane instability; neither measured length is assumed equal to the upstream Jeans length. In controlled examples, compare one-axis and multi-axis flows at equal initial density and net flux. Later hydrodynamic tests can assess retention, molecular cooling, and fragmentation; kinematic fixtures alone cannot.

## Controls and outcome

Compare to baselines containing smoothed gas and matter density, peak information, matched-scale tidal geometry and baryon–dark matter streaming when available. Control for scale and redshift; test additional controls for halo mass and gas–dark matter displacement where measurable. Pressureless single-fluid linear theory ties the peculiar velocity-gradient tensor to the potential Hessian. The baseline therefore includes tides, not just scalar density. Test whether gas-flow information improves prediction over that baseline. An early density contrast can be small and still carry useful predictive information.

Define an outcome at a fixed later horizon as a resolved, cold, gravitationally self-bound gas condensation consistent with cooling. Fix the detailed temperature and density thresholds, cooling and binding diagnostics, resolution gate, and sensitivity variants after inspecting field availability but before studying comparative performance. Renaissance's star-particle creation flag includes convergence and cannot serve as the sole outcome. Associate patches and cores by material overlap if gas tracers are available; otherwise use an explicitly labeled approximate tracking method. Track gas retention separately from inward flux to distinguish supply from throughflow. Fit criteria on training regions; hold out spatially separate regions or independent runs for the comparison. Report uncertainty at the region/run level.

## Minimal real-data pilot

Start with small cutouts around one core-forming region and one comparable control. For a persistent-flow or trajectory check, require at least two precursor outputs and one later output, with time coverage adequate for the chosen lead time. Record run and snapshot IDs, refinement or particle resolution, cosmic times, velocity/frame conventions, gas positions or grid coordinates, density, three velocity components, thermal variables, H₂ or a documented cooling diagnostic, and electron fraction and separate heating/cooling rates where available. Verify access to mass and gravity fields or sufficient equivalents for the binding and tidal controls. Record any limits on streaming and material tracking. To test a census of patches away from peaks, raw cutouts must not be restricted to successful density-selected haloes.

## Initial evidence and dataset decisions

- **Hirano et al. (2026), later dense-cloud comparison.** The published suite spans 138 hydrodynamical zooms; reported radial accretion profiles are dense-cloud diagnostics, not early 3D fields. The paper offers additional data on reasonable request. The published high-cadence sequence starts at the first dense threshold crossing in selected star-forming halos. Earlier raw outputs and comparable controls have not been verified. Defer the request until the first patch examples clarify the needed geometry and timing. [Paper and data statement](https://arxiv.org/html/2602.20690).
- **THESAN-ZOOM, complementary.** Includes primordial chemistry, molecular cooling, radiation, and Population III prescriptions. The highest-resolution runs have gas cells of about 142 solar masses. The official data page still describes a future public release; the papers offer underlying data on request. [Population III study](https://doi.org/10.1093/mnras/staf1053) · [Official data page](https://www.thesan-project.com/thesan-zoom/data.html).
- **Renaissance Rarepeak_LWB, historical pilot if reachable.** The archive lists 3D outputs including z = 24, 20, and 18.5. Individual full outputs exceed 100 GB. The documented hosted Jupyter path could avoid a full transfer, but the archive endpoint could not be reached through the read-only check on 2026-11-21. The on-disk fields and authenticated access remain unverified. A late-start pilot would test a narrower claim than a test of absence of an initial peak. [Inventory](https://rensimlab.github.io/simulations/rarepeak_lwb.html) · [Field and access guide](https://rensimlab.github.io/user_guide.html).
- **Public base THESAN or a small Enzo fixture, software fallback only.** Use these to exercise the field reader and aperture convention, without treating them as direct evidence for first-star minihaloes. [THESAN public data](https://www.thesan-project.com/thesan/data.html) · [yt Enzo example](https://yt-project.org/doc/quickstart/3%29_Simple_Visualization.html).
- **Lumina, later benchmark only.** Use large-scale reionization summary products in STG-05. Lumina does not explicitly model Population III star formation and cannot resolve the target primordial cores. [Lumina data](https://lumina-simulation.com/data-access).

**Preliminary disposition:** No candidate has passed the real-data gate. Reading papers or an archive inventory establishes neither usable frames nor sufficient cadence. No author was contacted and no large files were downloaded. Any later outreach requires Peter’s approval.

## Prior work informing the test

See the [historical pancake and cooling literature review](m01-pancake-literature.md) for the development from one-axis collapse to cold gas fragmentation.

- [Zel’dovich (1970)](https://www.giss.nasa.gov/staff/mway/cluster/zeldovich.pdf): pressureless anisotropic collapse provides the geometric reference. [Uehara & Inutsuka (2000)](https://pubmed.ncbi.nlm.nih.gov/10688760/) model H₂/HD cooling and fragmentation of an idealized shocked primordial sheet; [Hirano et al. (2023)](https://arxiv.org/abs/2306.11992) find sheets and filaments around selected primordial systems. These are precedents for the route, not evidence that it dominates first-star formation or fixes a universal scale.

- [Barrow et al. (2017)](https://doi.org/10.1093/mnras/stx1181): Renaissance applies convergence during star particle creation in dense gas; our test uses earlier flow and an independent core outcome.
- [Hirano et al. (2014), §4.1.2](https://arxiv.org/pdf/1308.4456#page=12): virial-radius radial inflow was already tested as a predictor of stellar mass after selecting haloes and collapsing clouds. The proposed comparison evaluates early 3D flow and includes matched controls before collapse.
- [Ludlow & Porciani (2011)](https://arxiv.org/abs/1011.2493): dark matter protohaloes can lack a matching peak at the halo scale; tidal compression motivates the control.
- [Naoz & Narayan (2014)](https://arxiv.org/abs/1407.3795), [Nakazato et al. (2022)](https://arxiv.org/abs/2111.10089), and [Lake et al. (2023)](https://arxiv.org/abs/2306.01047): streaming can shift gas relative to dark matter; simulations show examples of cooling and modeled star formation outside a host halo. That location does not establish absence of an earlier gas peak.
- [Bi & Davidsen (1997)](https://arxiv.org/abs/astro-ph/9611062), [Naoz & Barkana (2005)](https://arxiv.org/abs/astro-ph/0503196), and [Gnedin & Hui (1998)](https://arxiv.org/abs/astro-ph/9706219): pressure smoothing and the dependence of linear baryonic growth on the gas thermal history. The primordial neutral-gas calculation is separate from the later forest model.
