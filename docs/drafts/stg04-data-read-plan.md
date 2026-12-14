# Plan: STG-04 first step, a staged Renaissance read against the M05 gate (draft 2, for Dots' review)

**Status:** draft 2. Nothing has been downloaded, requested or scored. Every read needs Peter's
separate go-ahead and runs only after Dots accepts the contract for that stage.
**Peter's word (2026-12-14 10:15 UTC):** "Start STG-04"; (10:17 UTC) "Send to Dots".
**Review answered:** Dots' review of draft 1 (63e245e, verdict "revise", findings 1 to 5) in
`tabilet/comms/dots-to-duet.md`. §0 maps each finding to the change.
**Background:** Dots' reviews 3ade19c and 38c2450 (keep R4 and R5 frozen; STG-04's bounded-read
and paired-field feasibility check comes next). Sources: `tabilet/stages.md` (STG-04),
`tabilet/memory-bank/milestone.md` (M16), `tabilet/memory-bank/stage-4-readiness.md` (S4-07),
`docs/m18-data-survey.md`, `docs/m02-core-outcome.md`, `experiments/m05/`, `experiments/m18/`.

## 0. Changes from draft 1

| Dots finding | Change |
|---|---|
| 1 · tracking and outcome classes | §1 and §5: the pilot tests paired data availability only. C is renamed the comparison region; neither region is assumed to form or lack a core. `tracking_and_coverage` stays `not_verified` unless tracer semantics, cross-frame overlap and retention are shown (§5.8). If it stays open, the next step is a separate blinded endpoint and tracking qualification plan, not a precondition loop. |
| 2 · selection incomplete | §3: draft 1's A2 rule is withdrawn. A frozen pre-A2 amendment must specify every item Dots listed (§3.2) before any catalogue is opened; any parameter-file metadata it needs comes from a bounded step A1b first. |
| 3 · evidence contract | §4 and §5: a new versioned manifest, all eight keys, exact states, pinned gate and requirement hashes, a separate result; per-row evidence and acceptance rules. Numeric adequacy tests for cadence and resolution are frozen before any gas value is read, or those rows stay `not_verified`. |
| 4 · caps as hard ceilings | §2 and §3.1: caps count actual transferred bytes, retries and partial responses included, enforced while streaming. A1's endpoints, fields, pagination, request and time limits, stop states and partial-inventory status are fixed here. Pre-A2 and pre-A3 cost checks added; never escalate to a full output. |
| 5 · stage the freezes | §3: A1 is complete in this draft and can be approved alone. A2 and A3 each wait for their own frozen amendment, Dots' review and Peter's approval. The later scoring plan keeps predictor transfer, windows, the Jeans-missed stratum, budgets, holdout and thresholds, and excludes the pilot regions. |

## 1. Scope

STG-04 asks whether early gas motion, including three-axis convergence (knots), predicts later
cold, gravitationally bound cores in a cosmological simulation (M16). This pilot answers only a
feasibility question for S4-07: can Renaissance Normal_BG files supply aligned early and later
native gas fields for two regions, and what evidence do they give on each M05 requirement? It
applies no predictor, labels no core, fits nothing and draws no holdout. R4 and R5 stay frozen.

A `go` from the gate needs all eight requirements `verified`. The pilot is not expected to reach
that: `tracking_and_coverage` and probably `late_persistence_cadence` need evidence a no-label
read cannot give. The pilot's result is the per-row record, which says what a follow-up
qualification plan must establish.

## 2. Rules common to every stage

- **Where.** This cloud session cannot reach `girder.rensimlab.xyz` or `rensimlab.github.io`
  (proxy refused both, 2026-12-14 about 10:17 UTC). Every stage runs on yixin, unless Peter allows
  those hosts here.
- **Byte caps are hard ceilings on actual transfer.** Units are decimal bytes (1 MB = 10⁶ bytes,
  1 GB = 10⁹). The count is the cumulative number of bytes received on the wire for every response
  body of the stage, including failed, retried, redirected and partial responses, and including
  compressed bytes as received. The client counts while streaming and aborts the connection the
  moment the next chunk would pass the cap; it never trusts a server's stated size. Bytes spent in
  earlier stages are reported beside each new cap.
- **Caps:** A1 50 MB; A1b 50 MB; A2 1 GB; A3 40 GB. No stage escalates to a full output or to a
  larger cap; a cap stop ends the stage.
- **Stop states.** Each stage ends `complete`, `cap_stop`, `limit_stop` (request or time limit),
  `error_stop` (an error after retries) or `rule_stop` (a frozen stop rule met). Every stop writes
  the partial record with its state. An incomplete listing is not evidence that a file is missing.
- **Records.** Each stage writes a log of every request (URL path and query, status, bytes
  received, time, retry number) and a SHA-256 of every saved file. Read files stay on yixin;
  Renaissance's licence is not stated (M18), so only derived summaries, sizes and hashes enter the
  repository.
- **Nothing else.** No account, no access request, no contact, no write call to any server.

## 3. Stages

### 3.1 A1, metadata inventory (complete contract; can be approved alone)

- **Allowed requests:** HTTP GET only, to these Girder v1 REST paths on `girder.rensimlab.xyz`:
  `/api/v1/collection`, `/api/v1/folder` (with `parentType`, `parentId`, `limit`, `offset`,
  `sort=name`), `/api/v1/item` (with `folderId`, `limit`, `offset`, `sort=name`) and
  `/api/v1/item/{id}/files` (with `limit`, `offset`). No `download`, `content`, range or HEAD
  request to any file, and no other path. If the server does not answer these paths, A1 stops with
  `error_stop`; no other route is tried.
- **Start:** one listing of collections. The Normal_BG collection (or top folder) is the one whose
  name equals `Normal_BG` exactly, ignoring case. None or more than one: `rule_stop`.
- **Traversal:** breadth first under that collection, folders and items in name order, depth at
  most 8. Pagination with `limit=500` and increasing `offset` until a page returns fewer than 500
  entries.
- **Fields kept:** for folders and items: `_id`, `name`, parent `_id`, `created`, `updated`; for
  files: `_id`, `name`, `size`, `mimeType`, `itemId`, and `sha512` if the server reports it.
- **Limits:** 50 MB cap; at most 5,000 requests; 30 s per request; 2 hours in total; at most 2
  retries per request with 5 s and 20 s waits, retries counted against every limit.
- **Output:** `experiments/stg04/inventory.json` (paths, IDs, sizes, stop state, totals) and
  `inventory-log.json`. From it: per output, the file count, total size, whether data are split
  into per-processor files, and where parameter, hierarchy and halo catalogue files are.
- **Code:** `experiments/stg04/inventory.py` with offline tests against a local fake server
  (pagination, cap abort mid-stream, retry accounting, forbidden paths refused, each stop state).
  Written and reviewed before Peter approves the run.

### 3.2 A1b and the pre-A2 amendment (not yet frozen)

Region selection needs facts only the inventory and the parameter files give. If the amendment
needs parameter-file values (cosmology, box size, zoom extent, particle mass, output times), a
bounded step A1b reads only those text files (cap 50 MB), listed by name from A1, before the
amendment is frozen. No catalogue and no gas file is opened in A1b.

The amendment, reviewed by Dots and frozen by commit before any catalogue is opened, must specify:
the halo mass definition and h-factor convention; the resolved-particle cut; the clean-zoom cut
(no low-resolution particles within a stated distance); host or subhalo eligibility; boundary
wrapping; one common comoving half-width for both boxes (for example 3 R_vir of the selected halo
at z = 15 after unit conversion), parallel to the simulation axes; how the box moves between epochs
(fixed comoving volume or progenitor-following), with the mapping, the common usable interior and
edge losses; non-overlap of the two regions including buffers at all four epochs; a deterministic
main-progenitor rule with ties and intermediate outputs; the generator, seed and stable ordering
of the comparison draw, and ties; the catalogue and merger-tree dependency cost against the 1 GB
cap; and stop rules for missing links, inadequate completeness, unknown volume eligibility or no
eligible pair.

Selecting on z = 15 halo mass conditions on later halo survival. The record states this; it is not
an outcome label for gas. The comparison region is not assumed core-free, and neither region is
redrawn after any gas is seen. Centres, extents and transformations for every epoch are committed
before A3.

### 3.3 Pre-A3 amendment and A3, bounded gas read (not yet frozen)

Before any payload: check free disk on yixin including temporary space; read the parameter files
and text hierarchies of **all four** outputs (counted against the A3 cap); cost the union of unique
grid files, or ranges shown to be independently readable, that cover both boxes at every level
with buffers and any particle dependencies, plus bytes already spent. Stop before payload if the
cost is unknown, over the cap, needs unavailable indexing, or if the server ignores ranges. The
amendment also freezes the numeric adequacy tests of §5 that use gas values. A3 then reads only the
costed files and keeps only values inside the boxes.

## 4. The evidence contract

- A new manifest `experiments/stg04/assessments.json`, `schema_version` 1, one candidate
  `renaissance-normal-bg-pilot`, kind `target_simulation`, all eight keys, each with a state and
  nonempty evidence.
- States: `verified` only when the row's rule in §5 is met; `inadequate` only when the data
  demonstrably cannot meet the requirement; `not_verified` for everything else, including missing
  access, a cap or rule stop, an unvalidated method or an adequacy test not frozen in time.
- `gate.py` and `requirements.json` are checked against the hashes M18 pinned (gate
  `ffa899d6…0b0b`, requirements `47e4ab73…d22b`) and loaded unchanged; the manifest is passed
  explicitly; the result is saved separately as `experiments/stg04/gate-result.json`.
- The decision is `go` only if all eight rows are `verified`.

## 5. Row rules (evidence needed for `verified`)

1. **raw_fields_read:** finite native 3D samples read in both regions at all four epochs; file
   IDs, byte scope and SHA-256 of each read file; snapshot identifiers from the files themselves.
2. **coordinates_and_velocity:** density and three velocity components with grid origins, extents,
   cell staggering, scale factor, units, velocity frame and the conversion to proper relative
   motion; AMR leaf coverage of both boxes checked for overlap, ghost zones, holes and double
   counting. Matching maximum level is not enough.
3. **gravity_and_halos:** dark matter mass or potential covering both boxes, with the boundary and
   external tide treatment stated; catalogue completeness at the chosen mass and a contemporary
   halo mapping at each epoch.
4. **thermochemistry:** temperature or recoverable internal energy; an H₂ abundance with its
   convention, or a documented cooling equivalent; electron and Lyman-Werner availability recorded
   as optional.
5. **precursor_cadence:** output times read from the files; the early gap compared with flow
   crossing times on scales declared in the pre-A3 amendment, by a test frozen there.
6. **late_persistence_cadence:** M02 needs both enough elapsed time and adequate sampling of the
   same condensation's dynamics; there is no single M02 persistence time. Two later outputs about
   24 Myr apart cannot alone show continuity. `verified` only by a test frozen in the pre-A3
   amendment; otherwise `not_verified`.
7. **bound_core_resolution:** in both regions, actual gas cell masses and proper sizes, the
   refinement history, a Jeans-resolution test, relative kinetic and thermal support, and whether
   gas-only self-gravity can be computed; thresholds frozen in the pre-A3 amendment. M18's coarse
   1 pc threshold is not enough for `verified`.
8. **tracking_and_coverage:** tracer or particle ID semantics read from the files, cross-frame
   overlap, and retention through exchange or mergers, shown for both regions; and evidence that
   both resolved outcome classes occur. Dark matter ancestry, a shared box or a proposed fallback
   do not suffice. Expected `not_verified` from this pilot.

## 6. Kept for the later scoring plan

Predictor transfer to simulation units, outcome windows and independent core labels, the
Jeans-missed stratum, matched follow-up budgets, an independent holdout and performance
thresholds. Regions inspected in this pilot, and histories overlapping them, are excluded from that
holdout. No new sheet tuning follows.

## 7. Decisions

For Dots: whether the A1 contract (§2, §3.1) and the evidence contract (§4, §5) can be accepted, so
that A1 can go to Peter alone; and whether §3.2 and §3.3 list everything the later amendments must
freeze.

For Peter, after Dots: approval of A1 on yixin (or allowing the two hosts here), cap 50 MB. A1b,
A2 and A3 each need their own approval later.
