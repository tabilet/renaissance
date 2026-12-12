# STG-03 stellar milestones: S01–S07

**Status:** [S01 reference benchmark reconstructed; independent stellar structure unresolved](status-S01.md). The implementation order is **S01 → S05 → S07 → S06 → S02 → S03 → S04**. S05 delivered and replayed a declared accreting pilot, and is closed and retired ([history](../docs/history/index.md)). [S07](../docs/history/status-S07.md) decided whether the lane adds a result prior studies do not establish: go, narrowly, on C4 alone (bursty versus smooth accretion at matched delivered mass), under executor defaults of 20 runs and no hot boundary that Peter has not chosen. Its proposed narrowing of S06, S02 and S03 is in [Part 5 of the claims table](../../docs/literature/s-lane-claims-table.md#part-5-downstream-proposal-2026-11-24-unapplied); its S06, S02 and S03 parts are applied below, S03 at one mean rate. [S06](../docs/history/status-S06.md), S05's scientific validation gate, is closed and retired: partly validated at the quarter rate, not at the fiducial rate; seed entropy and deuterium move onset by at most 3.4%. [S02](../docs/history/status-S02.md) is closed and retired: sustained central hydrogen burning at 42.5 M☉ on the quarter-rate tracks, by a rule frozen before use, with three negative controls passing. [S03](../docs/history/status-S03.md) is closed and retired: C4 is a null at the quarter rate on the cold boundary (bursty onset +1.31 M☉, 3.1%, inside `U` and the definitional spread). [S04](../docs/history/status-S04.md) is closed and retired: the chain from gas patch to star is conditional on a literature seed and an imposed rate, with the envelope-to-seed bridge unresolved ([report](../../docs/s04-patch-to-star-audit.md)). M15 is a legacy pointer, not a second work item.

**Scientific boundary.** The question is what happens *if a metal-free hydrostatic seed exists*. M14 tested mechanisms but did not produce a calibrated seed, a stellar accretion history, or a mapping from an M13 patch to a star. Keep three distinct masses and histories: the resolved parent gas patch, the central seed, and the evolving star. Record an elapsed stellar-model clock from its assumed seed time; do not infer a cosmic formation redshift.

## S01 - Benchmark the accreting seed

**Inputs.** Start with the nonrotating, spherical, metal-free fiducial model of [Omukai & Palla (2003), §§2–3.1](https://arxiv.org/pdf/astro-ph/0302345): a 0.01-solar-mass model seed and constant accretion of 4.41 × 10⁻³ solar masses per year. Reconstruct the adopted seed entropy profile, composition and opacity choices, shock/outer boundary, and their definitions of core versus photosphere. These are matching assumptions, not universal primordial values. The smaller [Omukai & Nishi (1998)](https://arxiv.org/abs/astro-ph/9811308) seed is a distinct model example for later sensitivity, not a substitute for the fiducial starting state.

**Plan and deliverable.** Inventory the reference figures/tables and identify covered variables and uncertainties. Record which curves are digitized, which inputs are reconstructed, and which values are unavailable. Compare radius and internal luminosity versus stellar mass and the order of expansion and contraction phases; include central temperature if the paper reports it. Check mass and energy bookkeeping, photospheric versus core radius definitions, and numerical sensitivity. Freeze comparison intervals and tolerances based on figure resolution and input uncertainty before tuning; reserve a second reported accretion case or transition as a holdout. Deliver a reproduction note, model inputs, source-labeled curves and residuals.

**Gate.** Distinguish a reproducible stellar-structure benchmark from a reduced approximation that only matches the qualitative ordering. A traced or fitted radius curve is a reference input, not independent validation. If the reference lacks sufficient boundary or interior information, mark that comparison unresolved and qualify a different reference before using the model for ignition claims.

## S08 - Hydrogen-burning onset on computed inflow histories

**Stage:** STG-07 · **Status:** [Closed](status-S08.md) 2026-12-12 on Peter's decision (burning onset not computed by this engine), plan [frozen](../../experiments/s08/plan.json) 2026-12-09; approved by Peter 2026-11-27, after M18 · **Depends on:** M20 (inflow histories); S02, S06 (closed, read). Row 2 fixes [FND-07](milestone.md#open-review-findings) before reusing S06's history reader. Its plan reads M20's supply end as [FND-08](milestone.md#open-review-findings) says, and M20's early inflow (the first decades after sink creation) as not converged at N = 2,048 ([M20 report](../../docs/m20-sweep-map.md)).

**Question:** On M20's computed inflow histories, when does sustained central hydrogen burning start?

**Plan.** MESA driven by a frozen set of representative M20 histories, including the fiducial rate; cold and hot accretion boundaries; S02's burning criterion unchanged; validation against S06's windows at the fiducial rate (S04's ranks 2–4).

**Acceptance.**
- Freeze the plan (histories, boundaries, classifier, validation windows, uncertainty, run budget) before any run.
- Onset mass and time per history with S06's uncertainty, from runs with recorded attempts and hashes.
- The hot boundary is unproven here: if it cannot be qualified, record that and report the cold boundary only.

**Limits.** No feedback on the inflow; onset is conditional on M20's histories. Keep protostars and sustained hydrogen-burning stars distinct.

**Verification.** The S lane's driver tests; scoring by S02's frozen rule; independent recomputation from saved histories. Runs go on yixin within its limits.
