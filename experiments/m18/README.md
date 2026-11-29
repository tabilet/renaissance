# M18: public simulation datasets against the M05 data gate

[protocol.json](protocol.json) was frozen on 2026-11-29, before any search; the commit that adds it is the freeze. It fixes the sources to search, the inclusion rule, the evidence rule and its thresholds, the ranking, the form of the minimal sample read and the search-log format. M05's [requirements](../m05/requirements.json) and [decision rule](../m05/gate.py) are used unchanged; the protocol records their SHA-256 hashes.

The survey is read-only: public pages, documentation and file listings. No data file is downloaded, no access is requested, no account is made and no one is contacted. Each of those needs Peter's explicit approval and is outside M18.

The [report](../../docs/m18-data-survey.md) and the closed record are in row 3 of [status-M18](../../tabilet/docs/history/status-M18.md).

## Reproduction

From the repository root:

    python -m experiments.m18.survey --check     # recompute the decision and ranking; fail if survey-results.json differs
    python -m unittest discover -s experiments/m18

`survey.py` checks M05's `gate.py` and `requirements.json` against the hashes in the protocol, loads the gate by path, applies `gate.qualify` to [assessments.json](assessments.json) and ranks the target routes by the protocol's rule. The tests check the gate's hashes and that a changed gate is refused, that every candidate has all eight checks with an address and access date (or M05's carried evidence, labelled), that no documentation check verifies `raw_fields_read`, the ranking rule, and the search log's format and limits.

## Data flow

1. [search-log.json](search-log.json): the 10 frozen searches, 6 extra searches (at most two per candidate) and 34 page reads, all on 2026-11-29, each with its outcome and, for an excluded hit, the reason. No page refused the read and no bot check appeared.
2. [assessments.json](assessments.json): 14 candidates in M05's schema, written from the pages read. `release` and `access` are extra fields that the gate ignores. Lumina and the Enzo/MUSIC inputs were not returned by their two extra searches, so M05's evidence of 2026-11-21 is carried forward and labelled; the yt sample-data table came back empty, so the M05 fixture's listing is not confirmed and its file read is carried forward.
3. [survey-results.json](survey-results.json): the gate's decision (no route qualifies), the ranking and the shortlist.

## Survey result

No route qualifies. A documentation survey cannot verify `raw_fields_read`, so S4-07 stays open, as the specification expected.

| Route | Release | Inadequate by the protocol |
|---|---|---|
| Renaissance Normal_BG, Normal_BG1, Rarepeak, Rarepeak_LWB, Void, Void_BG1 | public HTTP, no account to download, licence not stated | none |
| THESAN-ZOOM | forthcoming, CC BY 4.0 | none |
| CAMELS (Peter's lead) | public (Globus, HTTP), licence not stated | bound_core_resolution: about 1.3e7 Msun/h per gas element |
| Hirano et al. 2026 | not shown in the part read | tracking_and_coverage: 20 haloes chosen because they form first stars |
| Renaissance Rarepeak_LW | public HTTP | precursor and late cadence: one hosted output at z >= 10 |

Every Renaissance check other than the cadence ones is `not_verified`: the pages state no field list, no chemistry network, no gas mass resolution and no tracer IDs. Their 19 comoving pc finest cell is 0.76 pc proper at z = 24 but 1.2 pc at z = 15, so it passes the frozen 1 pc threshold only at the highest redshifts. Hosted outputs are 100–160 GB each. Excluded hits and their reasons are in the search log: three Pop III simulation papers with no public release shown or data only on request (Zhu & Gao 2026, Hicks et al. 2024, Fisk et al. 2025), AGORA and FIRE-2 (no outputs or chemistry for z >= 10 primordial gas), and three unrelated Zenodo records.
