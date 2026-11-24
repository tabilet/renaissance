# STG-03 stellar milestones: S01–S07

**Status:** [S01 reference benchmark reconstructed; independent stellar structure unresolved](status-S01.md). The implementation order is **S01 → S05 → S07 → S06 → S02 → S03 → S04**. S05 delivered and replayed a declared accreting pilot, and is closed and retired ([history](../docs/history/index.md)). [S07](status-S07.md) decided whether the lane adds a result prior studies do not establish: go, narrowly, on C4 alone (bursty versus smooth accretion at matched delivered mass), under executor defaults of 20 runs and no hot boundary that Peter has not chosen. Its proposed narrowing of S06, S02 and S03 is in [Part 5 of the claims table](../../docs/literature/s-lane-claims-table.md#part-5-downstream-proposal-2026-11-24-unapplied) and is not applied. S06 is S05's scientific validation gate and has not started. S02–S04 remain unstarted. M15 is a legacy pointer, not a second work item.

**Scientific boundary.** The question is what happens *if a metal-free hydrostatic seed exists*. M14 tested mechanisms but did not produce a calibrated seed, a stellar accretion history, or a mapping from an M13 patch to a star. Keep three distinct masses and histories: the resolved parent gas patch, the central seed, and the evolving star. Record an elapsed stellar-model clock from its assumed seed time; do not infer a cosmic formation redshift.

## S01 - Benchmark the accreting seed

**Inputs.** Start with the nonrotating, spherical, metal-free fiducial model of [Omukai & Palla (2003), §§2–3.1](https://arxiv.org/pdf/astro-ph/0302345): a 0.01-solar-mass model seed and constant accretion of 4.41 × 10⁻³ solar masses per year. Reconstruct the adopted seed entropy profile, composition and opacity choices, shock/outer boundary, and their definitions of core versus photosphere. These are matching assumptions, not universal primordial values. The smaller [Omukai & Nishi (1998)](https://arxiv.org/abs/astro-ph/9811308) seed is a distinct model example for later sensitivity, not a substitute for the fiducial starting state.

**Plan and deliverable.** Inventory the reference figures/tables and identify covered variables and uncertainties. Record which curves are digitized, which inputs are reconstructed, and which values are unavailable. Compare radius and internal luminosity versus stellar mass and the order of expansion and contraction phases; include central temperature if the paper reports it. Check mass and energy bookkeeping, photospheric versus core radius definitions, and numerical sensitivity. Freeze comparison intervals and tolerances based on figure resolution and input uncertainty before tuning; reserve a second reported accretion case or transition as a holdout. Deliver a reproduction note, model inputs, source-labeled curves and residuals.

**Gate.** Distinguish a reproducible stellar-structure benchmark from a reduced approximation that only matches the qualitative ordering. A traced or fitted radius curve is a reference input, not independent validation. If the reference lacks sufficient boundary or interior information, mark that comparison unresolved and qualify a different reference before using the model for ignition claims.

## S07 - Decide whether the stellar lane adds a new result

**Stage:** STG-03 · **Status:** [Completed](status-S07.md), 2026-11-24: go on C4 alone

**Depends on:** S05 ([retired pilot](../docs/history/status-S05.md)) and the [gap audit](../../docs/literature/s-lane-gap-audit.md) with its notes. S01 is read, not changed; its open row does not block S07. S07 does not depend on S06. **Downstream impacts:** S06, S02, S03, S01's open row, FND-02 and FND-03. A future M17 (references) would consume this bibliography; S07 does not depend on it. **Write set:** `docs/literature/s-lane-claims-table.md`, `status-S07.md`, and ordinary closure records. **Contracts read:** the S01 and S05 reports and the literature audit and notes. **Parallel-safe:** no.

**Question.** Does the lane add at least one result prior studies do not establish, using the engine S05 ran (MESA r26.04.1, cold boundary, 1 M☉ seed)?

**Deliverable.** `docs/literature/s-lane-claims-table.md` holds:

- the frozen rules;
- a search log: service, query, date, hits and exclusions;
- one row per relevant prior study: question answered, accretion range and history, boundary and heat treatment, burning criterion, central fuel accounting, composition, solver, lineage, reading depth and citation status;
- for each prior result: every supporting paper, independence, single-source flag, and disagreements with values;
- full citations: authors, year, title, journal, volume/page, DOI and arXiv ID. Mark a field "none" only after checking it does not exist;
- one decision per candidate, naming the rule that decided it.

**Corroboration.** A prior result is established only with at least two papers from different codes and non-overlapping groups. One paper or group is single-source, a weaker exclusion: testing it may be the contribution if a difference can be attributed to a named cause. A decisive row needs a verified citation and a full-text reading. Absence claims state the search's limits.

**Candidates and uninteresting outcomes.** `U` is the minimum interesting change in onset mass: the larger of 20% of that mass (Peter's choice, 2026-11-23) and three times the numerical shift from S06's frozen tests. S07 freezes the 20% and this formula. The S06 term does not exist until S06 runs, and is filled in before any track is scored against `U`; S07 scores no track. `U` is applied only to tracks unseen at the freeze, never to the S05 pilot or its replays.

| Candidate (audit gap; owner) | Uninteresting if |
|---|---|
| C1: published onset criteria disagree on the same track; nuclear-only fuel-budget definition (1, 7; S02) | A prior study already makes this comparison on an accreting Z = 0 track; criteria used by at least two independent groups differ by less than `U`; or only a single-source criterion separates. The radius minimum alone cannot carry C1. A fuel-budget onset that matches CN takeover within uncertainty is a methods note. |
| C2: onset sensitivity to self-made carbon through the 3-alpha rate (3; S02) | A prior study varies the rate in such a track; or the rate uncertainty verified from primary nuclear-data papers moves onset by less than `U`, unless that bound improves a published one. |
| C3: independent-code test of the 4 × 10⁻³ M☉/yr critical rate (10; S06) | An independent shock-retaining calculation already tests it; or a difference cannot be separated from the seed, opacity and boundary changes. A cold-boundary run does not test it. |
| C4: bursty versus smooth accretion at matched delivered mass, 10⁻³–10⁻² M☉/yr (2; S03) | A controlled matched-mass test at these rates exists; or the effect is below `U` or the definitional uncertainty. Such a null is a short note. |
| C5: burning onset versus supply end on a cosmic clock (8; S03) | The supply is prescribed or feedback-limited, so a 10⁴–10⁵ yr offset is trivially simultaneous. It needs a project supply history from the unresolved M13→M14 bridge. |

Other audit gaps are context. Adding a candidate after the freeze needs Peter's approval.

**Tests.** G1 (new): no prior study establishes the result after the logged search; a single-source prior passes only as a declared, attributable test of that source. G2 (measurable): the currently specified S06/S02/S03 work can measure it on an available engine within Peter's run budget, and no declared departure blocks attribution. G3 (interesting): its uninteresting outcomes were frozen and a reportable outcome remains.

**Decision.**

- **Go:** at least one candidate passes G1–G3. Propose downstream work for those candidates only.
- **Rescope:** none passes all three, but one passes G1 and G3 and fails G2 for a named, bounded cause that an approved lane change could remove. A C1 methods result on static Z = 0 controls qualifies. Propose the smallest change.
- **No-go:** neither applies. Recommend parking S02–S03, using published tracks as conditional inputs, and moving effort to M13→M14 or M16's data path.
- **Not scored:** a required search, reading or verification is incomplete for a candidate that could change the outcome. Mark the row `[!]`; this is not a no-go.

**Boundaries.** No solver run, dataset or code download, data request, outreach, burning-onset claim or publication decision. No scope change to another milestone without separate approval. No edit to frozen records or recorded results. Literature lookups need Peter's named authority and send only bibliographic queries; any ADS credential is supplied by Peter and never recorded.

**Acceptance.** The rules, seed papers, queries, the 20% fraction, the formula for `U` and the run budget are committed before the search. The search covers forward citations of OP03 and each candidate's nearest priors, plus topic searches. Every row supporting a decision meets the corroboration and citation rules; the audit's 18 open citation problems are resolved or marked non-decisive. The 3-alpha uncertainty near 10⁸ K comes from primary papers, or C2 is not scored. A separate read-only pass rechecks every decisive and single-source row, recomputes each decision and tries to find a counterexample. Local links resolve, and the full regression in `tech-stack.md` passes at closure. Go, rescope and no-go are all valid closures; not scored is not.

## S06 - Validate the stellar track against the benchmark

**Depends on:** S07's recorded go or rescope decision, or Peter's explicit decision to validate the pilot alone; and a reproducible S05 model and normalized outputs. Freeze comparison windows, tolerances and resolution tests before tuning. Compare core radius and internal luminosity through early expansion, swelling and contraction, with time/mesh convergence and a check of the boundary/entropy assumptions. Test that central energy and fuel are accounted for under one consistent definition. Use the fiducial case for development and the quarter-rate track for cross-rate checking; it already informed S01 and is not a blind holdout. Reserve an unscored phase or additional case for validation and disclose whether it is from the same family or an independent calculation. A mismatched boundary or unresolved phase limits the declared domain rather than licensing extrapolation.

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
