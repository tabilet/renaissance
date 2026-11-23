# STG-03 stellar milestones: S01–S06

**Status:** [S01 reference benchmark reconstructed; independent stellar structure unresolved](status-S01.md). The implementation order is **S01 → S05 → S06 → S02 → S03 → S04**. S05 delivered and replayed a declared accreting pilot, and is closed and retired ([history](../docs/history/index.md)). S06 is its scientific validation gate and has not started. S02–S04 remain unstarted. M15 is a legacy pointer, not a second work item.

**Scientific boundary.** The question is what happens *if a metal-free hydrostatic seed exists*. M14 tested mechanisms but did not produce a calibrated seed, a stellar accretion history, or a mapping from an M13 patch to a star. Keep three distinct masses and histories: the resolved parent gas patch, the central seed, and the evolving star. Record an elapsed stellar-model clock from its assumed seed time; do not infer a cosmic formation redshift.

## S01 - Benchmark the accreting seed

**Inputs.** Start with the nonrotating, spherical, metal-free fiducial model of [Omukai & Palla (2003), §§2–3.1](https://arxiv.org/pdf/astro-ph/0302345): a 0.01-solar-mass model seed and constant accretion of 4.41 × 10⁻³ solar masses per year. Reconstruct the adopted seed entropy profile, composition and opacity choices, shock/outer boundary, and their definitions of core versus photosphere. These are matching assumptions, not universal primordial values. The smaller [Omukai & Nishi (1998)](https://arxiv.org/abs/astro-ph/9811308) seed is a distinct model example for later sensitivity, not a substitute for the fiducial starting state.

**Plan and deliverable.** Inventory the reference figures/tables and identify covered variables and uncertainties. Record which curves are digitized, which inputs are reconstructed, and which values are unavailable. Compare radius and internal luminosity versus stellar mass and the order of expansion and contraction phases; include central temperature if the paper reports it. Check mass and energy bookkeeping, photospheric versus core radius definitions, and numerical sensitivity. Freeze comparison intervals and tolerances based on figure resolution and input uncertainty before tuning; reserve a second reported accretion case or transition as a holdout. Deliver a reproduction note, model inputs, source-labeled curves and residuals.

**Gate.** Distinguish a reproducible stellar-structure benchmark from a reduced approximation that only matches the qualitative ordering. A traced or fitted radius curve is a reference input, not independent validation. If the reference lacks sufficient boundary or interior information, mark that comparison unresolved and qualify a different reference before using the model for ignition claims.

## S05 - Run an accreting metal-free stellar model

**Depends on:** S01 reference targets. This milestone produces the first independently run stellar model and its diagnostic output; no literature trace or fitted radius curve can satisfy it.

**Setup.** Pin the solver, compiler/runtime and actual tables or reaction network, with run inputs and initial model saved. Record metal-free isotope composition, the seed mass and entropy profile or their stated departures from the reference, and how the mass, enthalpy and radiation pass the accretion boundary. Establish which output corresponds to the hydrostatic core radius and which, if available, is the precursor photosphere. Treat a different seed or cold disk boundary as a pilot, not as a matched spherical reference.

**Deliverable and gate.** Produce a reproducible growing-star run with time, accreted mass, core radius, intrinsic luminosity, signed gravothermal and nuclear contributions, and escaping shock power kept separate. Output nuclear-only net H-1 destruction and abundances in a declared central enclosed-mass region; abundance differences that include mixing or fresh fuel are insufficient. Verify basic mass, luminosity and fuel bookkeeping. A working solver or a converter with synthetic data is a prerequisite, not a passed S05 stellar run. Record inaccessible diagnostics, nonconvergence or domain exits explicitly.

## S06 - Validate the stellar track against the benchmark

**Depends on:** A reproducible S05 model and normalized outputs. Freeze comparison windows, tolerances and resolution tests before tuning. Compare core radius and internal luminosity through early expansion, swelling and contraction, with time/mesh convergence and a check of the boundary/entropy assumptions. Test that central energy and fuel are accounted for under one consistent definition. Use the fiducial case for development and the quarter-rate track for cross-rate checking; it already informed S01 and is not a blind holdout. Reserve an unscored phase or additional case for validation and disclose whether it is from the same family or an independent calculation. A mismatched boundary or unresolved phase limits the declared domain rather than licensing extrapolation.

**Gate.** S02 begins only after a validated model independently supplies the relevant structure and central-fuel evidence; a successful executable run alone does not qualify it. Until then, do not assign a sustained hydrogen-burning onset.

## S02 - Define and verify sustained central hydrogen burning

**Inputs.** Use the stellar structure qualified in S06 and explicitly separate internal stellar luminosity from promptly escaping accretion-shock power. Record energy released by contraction or absorbed by expansion, nuclear power by channel, and heat carried inward by newly added material without double counting.

**Plan and deliverable.** Measure hydrogen burning in the central region, distinguish it from deuterium burning and any shell-only episode, and track the hydrogen fuel and energy balance in time. Compare pp and CNO contributions; where the model follows carbon production, account for the initial catalyst abundance and its evolution. Do not import a pre-enriched CNO abundance into the zero-metallicity baseline. Predeclare the required share of internal luminosity, a persistence window scaled to a relevant thermal-adjustment time, and sensitivity to both choices. Require sampling adequate to distinguish a transient from a sustained transition. Exercise deliberate negative controls for a hot but contracting seed, an accretion-luminous seed and transient nuclear power.

**Gate.** Hand off a reproducible classifier and its central power, luminosity and time-window evidence, plus separately tagged transient, deadline-limited and model-limited cases. A model without a central energy budget or fuel evidence can supply a proxy but cannot pass this gate.

## S03 - Test dependence on the accretion history

**Plan and deliverable.** Freeze the S02 rule before opening the comparison family. Use a small, matched set: lower and higher steady rates, declining versus steady supply, and an interrupted/bursty history paired with a smooth history of matched delivered mass by a common time. Vary the heat retained from accretion in separate paired runs; add a seed-entropy or seed-mass sensitivity after the baseline works. Use the same evaluation rules and compare both at common elapsed time and common stellar mass where reached. Report ignition time/mass only for qualified cases, with uncertainty from resolution and diagnostic choices. Separate prescribed supply termination from computed feedback. Use [Hirano et al. (2014)](https://doi.org/10.1088/0004-637X/781/2/60) as a check on the range of model behavior, not as an observational calibration or a direct match to spherical boundary conditions.

**Gate.** Show which contrasts survive reasonable diagnostic and boundary variations. Distinguish sustained burning, still evolving by the deadline, supply termination, and model-domain exit. Do not infer a universal mass, rate, or final stellar mass from these controls.

## S04 - Audit the patch-to-star evidence and handoff

**Plan and deliverable.** Map each link from early inflow selection to cold bound gas, hydrostatic seed, sustained burning and eventual ionizing output. Mark each as demonstrated in a specified calculation, conditional on an input, or unresolved. Specify the missing M13–M14 evidence: same-material transfer from envelope into the resolved centre, an inner profile and mass/entropy/angular-momentum supply to the seed, and convergence of the resulting central solution. Distinguish a modeled stellar spectrum or emitted ionizing photons from photons that escape the surrounding gas; the escape and population conversion belong to later work.

**Gate.** Deliver a usable claims table and list of tests needed to turn conditional stellar tracks into population predictions. An unresolved bridge stays explicit; no seed abundance or ionizing-source count follows from the gas-core count. Stage 4's independent same-region data and readiness checks remain in force.
