# Plan: STG-04 first step, a bounded Renaissance read against the M05 gate (draft 1, for Dots' review)

**Status:** draft 1. Nothing has been downloaded, requested or scored. Every read below needs
Peter's separate go-ahead, and runs only after Dots accepts this plan.
**Peter's word (2026-12-14 10:15 UTC):** "Start STG-04"
**Background:** Dots' reviews 3ade19c and 38c2450 (keep R4 and R5 frozen; next is STG-04's
bounded-read and paired-field feasibility check; report outcomes by geometry beside the
equal-budget total once independent later labels exist). Sources: `tabilet/stages.md` (STG-04),
`tabilet/memory-bank/milestone.md` (M16), `tabilet/memory-bank/stage-4-readiness.md` (S4-07),
`docs/m18-data-survey.md`, `experiments/m05/` (requirements, `gate.py`, the Enzo prefix read).

## 1. The question, and what this step can and cannot answer

STG-04 asks whether early gas motion, including three-axis convergence (knots), predicts which
regions later hold cold, gravitationally bound cores in a cosmological simulation, compared with
spherical Jeans and shape-aware density selection at matched follow-up budgets (M16).

This step answers only the gate question S4-07: can real Renaissance files supply same-region early
and later gas fields with the eight M05 requirements? It applies no predictor, labels no core and
computes no recovery. If the gate fails, STG-04 stays blocked and the report says which
requirement failed and why. If it passes, a separate plan (predictor transfer, outcome labels,
windows, budgets, holdout) goes to Dots before anything is scored.

## 2. What is fixed before any read

- R4 and R5 stay frozen (S4 fit, digest in `experiments/s4/holdout.py`). Nothing here fits,
  tunes or reselects them. Their synthetic standardisation moments are not assumed to transfer to
  simulation units; that question belongs to the later plan.
- M05's eight requirements and `gate.py` are used unchanged (hash-checked as M18 did).
- The route is M18's rank 1: Renaissance Normal_BG, outputs at z = 22 and 18 (precursors) and
  z = 16 and 15 (later). Approximate cosmic times, assuming the WMAP7 parameters usually quoted for
  Renaissance (Ωm 0.266, ΩΛ 0.734, h 0.71; to be replaced by the values in the parameter files):
  161, 215, 254 and 278 Myr, so gaps of about 54, 39 and 24 Myr.
- Region choice uses dark matter halo catalogues only (§3 step A2), so it cannot select on gas
  outcomes. Both regions are fixed in a committed file before any gas file is opened.

## 3. Steps

**A0. Where the read runs.** This cloud session cannot reach `girder.rensimlab.xyz` or
`rensimlab.github.io` (proxy refused both, 2026-12-14 about 10:20 UTC). So every step below runs on
yixin, as the S4 holdout did, unless Peter allows those hosts here. Each step has its own byte cap
and stops when the cap is reached.

**A1. Metadata inventory (cap 50 MB).** List, through the Girder REST API, the folders, items and
file names and sizes for Normal_BG's hosted outputs at z ≥ 10 and its halo catalogues. No file
contents. Output: `experiments/stg04/inventory.json` with sizes per file, whether each output is
split into per-processor files, and where the hierarchy and parameter files are. This replaces
M18's "per-file sizes are not shown" with numbers before any larger read is approved.

**A2. Halo catalogues and region choice (cap 1 GB).** Download the ascii Rockstar catalogues for
the four outputs (M18: about 500 MB for the whole run). Apply a region rule frozen in this plan
before the download, using dark matter only:

- Region H: the most massive halo at z = 15 whose virial mass is between 10⁵ and 10⁶ M☉, tracked
  back through the catalogue's descendant links to z = 22, within the finest-resolution zone.
- Region C: a control of equal comoving volume in the same zone, centred on a z = 15 halo in the
  same mass range chosen by a fixed seeded draw among those not overlapping H.
- Box: a cube of 3 virial radii of the z = 15 halo, followed in comoving coordinates to each
  earlier output.

The mass range, box factor and seed are frozen with the plan. If no halo in range exists, the step
stops and reports, with no fallback range chosen after looking.

**A3. Bounded gas read (cap 40 GB in total).** For each of the four outputs: the parameter file and
the text hierarchy first; then only the grid files whose extents overlap the two boxes, at every
refinement level. A reader like M05's Enzo prefix reader opens HDF5 members individually and
records shapes, field names and units, and reads values only inside the boxes. If the hierarchy
shows that the overlapping grids exceed the cap, the step stops and reports the size needed.

**A4. Gate evaluation.** For each requirement, record pass, fail or unassessable with the evidence
read, then run `gate.py`:

| Requirement | What the read checks |
|---|---|
| raw_fields_read | snapshot IDs, shapes, provenance (URLs, sizes, SHA-256 of what was read) |
| coordinates_and_velocity | density and three velocity components, units, comoving convention |
| gravity_and_halos | dark matter density or particles in the boxes; the A2 catalogues |
| thermochemistry | temperature or energy; H₂ fraction or an equivalent cooling field |
| precursor_cadence | z = 22 and 18 both cover both boxes at the same refinement |
| late_persistence_cadence | z = 16 and 15 the same; the 24 Myr gap set against M02's persistence time |
| bound_core_resolution | finest-level gas cell mass and size inside H; M18 expects about 1.2 pc proper at z = 15, against clouds of about 1 pc, so this may fail |
| tracking_and_coverage | particle or tracer IDs that link gas between outputs, or a fallback that can be validated; H and C at matched resolution |

The paired-field part Dots named is the check that the same comoving boxes are covered at the same
finest level in all four outputs, so that early and later fields can be compared region by region.

## 4. What this step does not do

No predictor is applied, no core is labelled, nothing is fitted or scored, and no holdout is drawn.
No account is made, no access is requested and no one is contacted. Nothing beyond each step's cap
is downloaded. Read files stay on yixin and are not redistributed; Renaissance's licence is not
stated (M18), so only derived summaries and hashes enter the repository.

## 5. Expected weak points, stated before reading

- **Resolution.** About 1.2 pc proper at z = 15 may be too coarse for M02's bound-core test; the
  gate may fail on bound_core_resolution for the later outputs.
- **Tracking.** Enzo outputs usually carry no gas tracer IDs; linking may need a validated fallback
  (dark matter particles or Lagrangian flux budgets), which this step can only describe, not
  validate.
- **Chemistry.** Whether an H₂ field is stored is unknown.

Any of these failing is a result, recorded as such; the plan does not switch route after looking.

## 6. Decisions

For Dots: whether the steps, caps, region rule and gate mapping are sound, and whether anything
must be frozen in addition before A1.

For Peter, after Dots: approval of A1 to A3 on yixin (or allowing the two hosts here), each with its
cap. Disk space on yixin for up to about 41 GB is assumed and unchecked.
