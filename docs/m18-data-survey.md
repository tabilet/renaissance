# M18: public simulation datasets against the M05 data gate

**Question.** Which public cosmological simulation datasets, if any, could meet M05's data gate for M16 (Stage 4 readiness item S4-07), and what is the smallest sample read that would test each?

**Answer.** None qualifies, and none could from documentation alone: M05's gate needs real files read (`raw_fields_read`), which this survey does not do. S4-07 stays open. Seven routes have no requirement that their documentation rules out: six public Renaissance simulations and THESAN-ZOOM, whose data are not released yet. The smallest test of the best public route is a bounded read of four Renaissance outputs of one region, about 490 GB in full, which needs Peter's decision.

Method, search log, manifest and reproduction are in the [experiment README](../experiments/m18/README.md). Every statement here is what a page showed on 2026-11-29, not something measured.

## What was done

- **Protocol first.** [protocol.json](../experiments/m18/protocol.json) was committed before any search. It fixes 10 web queries, a rule that pages are opened only from search results or same-domain documentation links, limits (two extra searches per candidate, 60 page reads), an inclusion rule, an evidence rule and the thresholds at which documentation alone makes a requirement `inadequate`.
- **Gate unchanged.** M05's eight requirements and `gate.py` are hash-checked and imported as they are; the decision is the gate's.
- **Reading.** 16 searches and 34 page reads. No page refused the read and no bot check appeared. Nothing was downloaded, no access was requested, no account was made and no one was contacted.
- **Candidates.** M05's seven, Peter's lead (CAMELS), and six more Renaissance runs found on its own pages: 14 in all. Lumina and the Enzo/MUSIC rerun inputs were not returned by their two extra searches each, so M05's 2026-11-21 assessments are carried forward and labelled as such.

## Ranked routes

Ranked by the frozen rule: fewest `inadequate` checks, then release status, then name. The order among the Renaissance runs is only the name tie-break.

| Rank | Route | Release | Ruled out by its documentation |
|---|---|---|---|
| 1–6 | Renaissance Normal_BG, Normal_BG1, Rarepeak, Rarepeak_LWB, Void, Void_BG1 | public | nothing |
| 7 | THESAN-ZOOM | forthcoming | nothing |
| 8 | CAMELS | public | core resolution |
| 9 | Hirano, Sakai & Umeda (2026) | not shown | coverage |
| 10 | Renaissance Rarepeak_LW | public | precursor and later cadence |

- **Renaissance** ([rensimlab.github.io](https://rensimlab.github.io/sim_details.html)). Seven runs share one comoving (40 Mpc)³ volume, with regions chosen at z = 6 from an N-body run (overdense, mean, underdense), not by where stars formed, so core-free gas is covered at the same resolution. Hosted outputs at z ≥ 10 number 1 to 8 per run, each 100–160 GB, downloadable over HTTP without an account; most other outputs are listed as "request data". The finest cell is 19 comoving pc, 0.76 pc proper at z = 24 but 1.2 pc at z = 15, so loitering clouds of about 1 pc are resolved only at the highest redshifts. The pages give no field list, chemistry network, gas mass resolution, tracer IDs or licence.
- **THESAN-ZOOM** ([data page](https://thesan-project.com/thesan-zoom/data.html)). 189 snapshots every 10 Myr from z = 16, gas cells down to 142 M☉ and H₂ chemistry, under CC BY 4.0, but the data "will be made publicly available in the near future". Its zooms are haloes chosen at z = 3 by mass, not by first-core outcome. Nothing before z = 16 is saved.
- **CAMELS** (Peter's lead, [docs](https://camels.readthedocs.io/en/latest/data_access.html)). Public, with five snapshots at z ≥ 10, but each gas element is about 1.3 × 10⁷ M☉/h, four orders of magnitude above a first core, and no H₂ field is listed.
- **Hirano et al. (2026)** ([paper](https://arxiv.org/html/2602.20690v1)). Fine resolution (4.5 M☉ gas particles) and 201 outputs every 10⁴ yr, but only after the cloud passes 10⁶ cm⁻³, in 20 haloes chosen because they form first stars. That sample cannot supply core-free controls.
- **Rarepeak_LW** has one hosted output at z ≥ 10.

Excluded hits, with reasons in the [search log](../experiments/m18/search-log.json): three Pop III simulation papers whose data are not shown to be public or are on request only (Zhu & Gao 2026; Hicks et al. 2024; Fisk et al. 2025, whose final snapshots are "available upon request"), AGORA and FIRE-2 (no outputs or chemistry for primordial gas at z ≥ 10), and three unrelated Zenodo records. The later-benchmark, reader-fixture and rerun-input entries from M05 keep their M05 decisions.

## Proposed minimal sample reads

For Peter's decision only. Nothing has been requested or downloaded, and each read would need his explicit approval.

- **Renaissance Normal_BG, one region in four outputs.** First the ascii Rockstar catalogues (about 500 MB for the whole run) to pick one minihalo region and an equally resolved region without a cold core. Then a bounded read, like M05's Enzo prefix, of the hierarchy and the grid files covering those regions at z = 22 and 18 (precursors) and 16 and 15 (later). The four outputs are 109.5, 119.5, 128.1 and 133.8 GB in full (about 491 GB); per-file sizes are not shown. Host girder.rensimlab.xyz; licence not stated. Normal_BG is proposed over Rarepeak_LWB because its region is of mean density and it has the most hosted outputs at z ≥ 10 (eight, against seven). Rarepeak_LWB's equivalent is z = 24, 20, 18.5 and 16.5 (about 502 GB). The read would first settle what the pages leave open: the stored fields and chemistry, the gas mass at the finest level, and whether particle or tracer IDs link gas across outputs.
- **THESAN-ZOOM.** No read is possible until release. Then the same four-output test on one zoom's snapshots around its first Pop III formation; sizes are not stated; CC BY 4.0.

## Limits

- **Documented, not read:** every statement above. A field the pages do not list may still be stored, and a listed one may not be usable.
- **Thresholds imposed:** the `inadequate` thresholds (for example, gas elements above 10³ M☉ or a finest cell coarser than 1 pc proper) are the protocol's, frozen before the search.
- **Not covered:** data on request only, unpublished runs, and sites the frozen searches did not return.

S4-07 reopens when a route's real files are read and pass all eight requirements. Peter decides whether any sample read, access request or contact goes ahead.
