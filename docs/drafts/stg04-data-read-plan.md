# Plan: STG-04 first step, a staged Renaissance read against the M05 gate (draft 14; A1 amendment 4 run reviewed; SDSC search paused)

**Dots' review of the probe result (2026-12-17, be6e861; passed on by Peter at 11:18 UTC):**
Dots checked 915bf3f: both probe JSON checksums matched, the five HTTP 200 responses sum to
345,861 bytes, both visible intervals reproduce, and the rule stop was expected.
1. Confirmed: the visible files do not show a usable snapshot. RD0068's upper bound is about
   1,340 times below 153.20 GiB under the proposed Normal_BG mapping; RD0073 has no BG1
   reference. Both totals bound the visible rows only, and 12 of 147 RD paths (all from the
   high-numbered end) plus unverified coverage rule out any archive-wide absence claim.
2. Suspected, high confidence: both sampled folders are mostly analysis products (halo and star
   population tables, `SED/` with numbered halo outputs, RD0073's density projections). Qualify
   "not Enzo snapshot files": RD0068 holds a 20 KiB `RedshiftOutput0068`, consistent with a
   parameter file, contents unknown. The record keeps at most 20 names per page and shows no
   hierarchy or grid set; projections cannot supply 3D velocities. Confidence is lower for the
   two whole directory trees.
3. Suspected: little value in another speculative listing. **The SDSC search stops for now.**
   Nothing ties `Ionization/`, `temp/` or `MergerTree/` to native gas grids; they stay unopened.
   Reopen only with a concrete pointer to snapshot files, an index or a cutout service. The route
   is closed provisionally and M05 stays unverified.
Next step (Dots, endorsed by Peter): await the maintainers' answer to Peter's note of
2026-12-16 10:38 UTC (no reply at 11:20 UTC Dec 17). Priority is a file manifest or a
provider-side extraction of the same two preselected volumes at Normal_BG RD0009, RD0023, RD0033
and RD0043. Before scoring, verify times, spatial registration, AMR coverage, units, density,
three velocity components, thermal and H2 information, gravity and gas tracking, and check
cadence and core resolution; four outputs alone cannot establish persistence. If Normal_BG is
unavailable, apply the same requirements to an alternate run before requesting data, including
independent core and control labels, and never substitute halo or star-particle selection for
the outcome. No new run, amendment or outreach follows from this review.

**A1 amendment 4 probe (yixin 2026-12-17 11:05:16 to 11:05:19 UTC; record 915bf3f,
`experiments/stg04/a1-probe-parents-result/`):** `rule_stop`, "listing coverage unverified: probe
is diagnostic only", exit 1, as expected; run once. 5 requests (`/info`, both parents, one child
each), all HTTP 200, 345,861 bytes; `SHA256SUMS` verifies (checked here); record 36 KiB. Each
parent held exactly one nested folder, `SED/`, and both children were read; no page was cut,
inconsistent or unresolved, so both visible totals are exact (coverage still unverified; row
counts far below the advertised 10,000):
- `Data/Normal_region/RD0068/`: 17 direct objects (halo and star lists such as
  `PopII_haloes_0068.txt` at 6Mi, `sv.out`) and `SED/` with 622 objects (`halo00000.out` and so
  on at 162Ki each, `SED_all.eps`). Visible total 116,866,645 to 122,756,680 bytes, `below` the
  hosted Normal_BG z = 12.5 size under GiB (the reference) and GB: the upper bound is about 1,340
  times smaller than 153.20 GiB. Under Dots' suspected mapping this is a gross discrepancy.
- `Data/Normal_region1/RD0073/`: 29 direct objects (the same kinds, plus density projection
  plots) and `SED/` with 873 objects (`halo*.out` at 418Ki each). Visible total 391,537,855 to
  399,263,606 bytes; no published size, no comparison.
Reading (suspected): both stopping folders hold halo catalogues and per-halo spectral output, not
Enzo snapshot files. With amendment 3's ten measurable pages, 12 of 147 RD folders now have a
visible total, all between about 18 MB and 400 MB. The other 135 RD pages and `Normal_region1/`'s
`Ionization/`, `MergerTree/` and `temp/` were never opened, so neither folder is excluded as a
whole; nothing here shows matched 3D gas fields. No further run without a reviewed amendment and
Peter's approval. The RSL maintainers have not replied to Peter's note of 2026-12-16 10:38 UTC.

**Amendment 4 accepted:** Dots accepted §3.1d and the code at 4404550 on 2026-12-16 (80c42f4,
"accepted"; passed on by Peter on 2026-12-17 at 10:51 UTC). The pinned hashes matched; all 11
probe tests passed, plus Dots' own loopback checks (four eligible children, seven requests; cut
parents; a cut child; a reduced attempt limit; an expired deadline). Scope for Peter's approval,
as Dots states it: one approval covering both parents and up to two validated direct child
listings per parent, both parents read first, none opened under a parent with more than two
children, no further descent; seven logical pages including `/info`, 20 attempts, 5,000,000
shared bytes, 600 seconds. If Peter approves only the parents, this command is unsuitable,
because it opens eligible children automatically. Caveats to carry into the approval text: only
folder URLs and `/info` are requested, but an unmarked HTML index object can still arrive within
the cap (no raw page is saved); listing coverage stays unknown. Reading the size check (Dots):
153.20 GiB is the reference for RD0068 under the suspected BG mapping, GB a sensitivity check
only; RD0073 is skipped. Report the interval itself. `exact` means every visible contribution
was bounded, with coverage unknown; `within` means overlap only, never a match; for an incomplete
total quote only the lower bound (its stored `bytes_max` covers resolved contributions alone);
a small lower bound cannot rule out a dump and `reaches` does not establish a match. Neither page
can establish matched gas fields. The ceiling can interrupt the child phase; an exit 1 keeps the
earlier records and its reason must be read. The review authorizes no run or further read.
Peter's note to the RSL maintainers (2026-12-16 10:38 UTC) has no reply as of 2026-12-17 10:52 UTC. **Peter approved one run on 2026-12-17 10:52 UTC** ("Authorize the
probe"); run sheet `experiments/stg04/a1-probe-parents-run.md`, code pinned at 4404550.

**Draft 14 (2026-12-16), A1 amendment 4 for review:** Peter's note to the RSL maintainers went
out on 2026-12-16 at 10:38 UTC (from his Gmail; no reply yet). At 12:25 UTC Peter chose to start
Dots' fallback plan now ("Start the plan now"), a choice to draft, not approval to run. §3.1d
specifies a probe of only the two pages where amendment 3's run stopped,
`Data/Normal_region/RD0068/` and `Data/Normal_region1/RD0073/`, and the folders nested directly
under them, with its code and 11 offline tests (123 in the stg04 suite, all passing). Nothing runs without Dots' review and Peter's
approval.

**Dots' review of draft 13 (2026-12-16, a2b68b2; passed on by Peter at 10:31 UTC):** the
reporting fix is **accepted** (all three hashes matched; nine targeted offline tests passed,
including both nested-page tests). Dots read the RSL site's source table
(`_data/simulations.yaml` at commit 06b94d3 of rensimlab/rensimlab.github.io), which the search
below could not fetch, and corrected three points in it (confirmed):
- **Normal_BG** has 72 entries, RD0003 to RD0074 (not to RD0072). Its eight hosted snapshots map
  z = 22, 18, 16, 15, 14, 12.5, 12, 11.9 to RD0009, RD0023, RD0033, RD0043, RD0053, RD0068,
  RD0073, RD0074. The four proposed outputs (§3.2's precursor and later epochs) are therefore
  RD0009 (z = 22), RD0023 (z = 18), RD0033 (z = 16) and RD0043 (z = 15).
- **Normal_BG1** has 75 entries, through RD0077 at z = 11.6 (not RD0076).
- **Units:** the site's generator divides by powers of 1024, so its printed "GB" sizes are GiB.
  No retroactive change to 605add9.
- **SDSC correspondence (suspected):** every saved RD name in `Normal_region/` matches the
  Normal_BG sequence and every one in `Normal_region1/` matches Normal_BG1. Run identity and full
  gas files stay unverified (shared numbering, and the size gap). Under this hypothesis RD0068 in
  `Normal_region/`, where the run stopped, is a hosted Normal_BG snapshot.
- **Availability claims narrowed:** the table gives snapshot IDs and sizes, no per-file gas
  manifest; A1 shows a DNS failure from yixin at its recorded time, and current access remains
  unverified; the Vault sources describe halo products and do not establish access to matched 3D
  gas fields. The search below does not claim an exhaustive inventory of the Vault or of public
  alternatives.
- **Dots' recommended next step:** with Peter's permission, ask the RSL maintainers first for the
  current Normal_BG location, a per-file inventory, and bounded access or aligned cutouts for
  RD0009, RD0023, RD0033 and RD0043, with field names, units, AMR geometry and tracking
  information for the same volume across epochs. Keep the two-parent probe as a fallback. No
  listing, amendment or outreach is authorized by the review.

**Draft 13 (2026-12-15), Peter's "Fix and search" (02:15 UTC), after Dots' result review
(ad4fddf):** (1) the reporting fix Dots asked for, in code and tests only (§0, draft 13); no run
follows from it. (2) A search of published sources for an authoritative Normal_BG data manifest,
made from public documentation and papers only (no request to SDSC, the RSL data host or anyone):

- **No per-file manifest is published.** The Renaissance Simulations Laboratory pages
  (rensimlab.github.io: `simulations/normal_bg.html`, `simulations/normal_bg1.html`,
  `investigate.html`, `user_guide.html`, `sim_details.html`) give, per simulation, a table of
  outputs (redshift, full-snapshot size, download or "request data" link) and nothing per file.
  The user guide says a snapshot is one `RD####/` directory holding a parameter file, the
  hierarchy and boundary files and a series of HDF5 grid and particle files ("all gas and
  particle data"), loaded as `yt.load("RD0041/RedshiftOutput0041")`; it lists no fields or
  species and no file count.
- **Hosted Normal_BG snapshots: 8 of 72** (z = 22.0, 18.0, 16.0, 15.0, 14.0, 12.5, 12.0, 11.9;
  109.54 to 159.24 GiB, per Dots' correction; RD numbers as in Dots' review above), all linked to `girder.rensimlab.xyz`, which A1 run 1 found no longer
  resolves. The others carry a "request data" link that opens an email to the RSL admins; the
  guide says more snapshots can be made available "to the limit of available storage space".
  Halo catalogues (every snapshot, ascii and binary) and merger trees are listed as available.
- **Normal_BG1 is a separate run** (same Normal region, LW background BG1, final z = 11.6),
  RD0003 to RD0077 (corrected by Dots; draft 13 said RD0076) with an explicit redshift-to-RD table (for example RD0033 z = 16.0, RD0053
  z = 14.0, RD0073 z = 12.0, RD0074 z = 11.9); three snapshots hosted (z = 15.0, 12.5, 11.6;
  134.07 to 164.22 GiB). Draft 13 called this the only published mapping for a Normal run; Dots
  found Normal_BG's own mapping in the site's source table (above).
  Which SDSC folder holds which run is still unknown: `Normal_region1/` has 75 RD folders and
  `Normal_region/` 72; Dots' name-by-name comparison (above) matches them to BG1 and BG
  respectively (suspected).
- **The Georgia Tech "Renaissance Simulation Vault"** (firstgalaxies.physics.gatech.edu, cited
  as the data home in arXiv 2605.30436) holds per-halo products for one output per region
  (Normal at z of about 12.5): spectra, UV diagnostics, star-formation rates, stellar particles
  and gas-mass summaries. It holds no 3D gas fields, so it cannot meet the matched-gas need.
- **Not read:** the website's GitHub repository (github.com/rensimlab/rensimlab.github.io) could
  not be fetched (the fetch service's rate limit, twice); it may hold the data tables behind the
  pages. Search results index some SDSC `Normal_region1/` pages but give no contents; none was
  opened.
- **What this leaves:** the matched 3D gas fields exist publicly only as the full Normal_BG
  snapshots, eight of them hosted on a host that no longer resolves; an authoritative manifest or
  confirmation of where they now live would have to come from the RSL maintainers, which needs
  Peter's word before any contact. Dots' fallback (a separately approved probe of only the two
  stopping parent pages) remains available after the fix is reviewed.

**A1 amendment 3 run (yixin 2026-12-15 01:29:41 to 01:29:45 UTC; record 605add9,
`experiments/stg04/a1-sdsc-web3-result/`):** `rule_stop`, "listing coverage unverified:
identification is diagnostic only", exit 1, as expected. 16 requests, all HTTP 200, 123,734
bytes; `SHA256SUMS` verifies; `diagnostic_fits` empty. Both folders ended `stopped` at an RD folder
holding one subfolder (`subfolders` 1), which §3.1b treats as having no usable total:
`Normal_region/` after 7 of its 72 RD pages (RD0074 to RD0068) and `Normal_region1/` after 5 of 75
(RD0077 to RD0073). The recorded reason says only "no total", and the partial note repeats the
page's coverage note; the cause is visible only in the `subfolders` count, and the subfolder's name
is not recorded. Ten of the 12 RD pages read have usable totals (`Normal_region/` RD0069 to RD0074,
`Normal_region1/` RD0074 to RD0077): 18 to 30 direct objects each, intervals 17,734,656 to
36,842,478 bytes, against hosted Normal_BG outputs of 109.54 to 159.24 GB; even the largest upper
bound is about 2,973 times smaller than the smallest hosted size. In Dots' wording: "None of the
ten measurable RD listings shows enough visible data for a full hosted Normal_BG dump." Row counts
are far below the advertised 10,000, but coverage remains unverified. `Normal_region1/` also lists `Ionization/`, `MergerTree/` and `temp/`, not
opened. No further run without a reviewed amendment and Peter's approval.
**Dots' review of the result (2026-12-15, ad4fddf):** the size gap is confirmed for the ten
measurable pages only; both identifications are null and empty `diagnostic_fits` means neither
comparison finished. The visible material looks like analysis output (suspected), but neither
folder is excluded: the two nested paths and 135 unvisited RD pages are unknown. Before any
further listing run, the record must keep validated subfolder names from the parent page and give
blocking causes (nested folder, unresolved size, cut) separately from the coverage note, with
tests for a nested page below the limit and for simultaneous unresolved sizes; the saved record
cannot recover the two names. Recommended next step: pause broad SDSC traversal; with Peter's
approval, seek an authoritative Normal_BG dump manifest or provider confirmation of the run, the
redshift-to-RD mapping, gas-file locations and bounded access; if none is available, consider a
separately approved probe of only the two stopping parent pages after the reporting fix. No
automatic descent, rerun or outreach. The scientific need is matched 3D gas fields across epochs;
a halo catalogue alone cannot meet it.
**Amendment 3 accepted:** Dots accepted §3.1c and the code at ba4e2fd on 2026-12-15 (daab97f,
"accepted", all three draft-11 findings resolved). Dots matched the three pinned hashes
(`inventory.py` 9e2303c6…e23b, `inventory_sdsc_web.py` 00511082…15b2, `test_inventory_sdsc_web.py`
3362f975…bc2b) and passed seven targeted offline tests (both 404 cases, both object-header cases,
the cut-page order, outcome reporting and budget sharing; 110 in the suite, all passing here), and
checked malformed, nested and unresolved-size RD pages separately. Scope for Peter's approval, as
Dots states it: one diagnostic listing run of both `normal*` folders, 20,000,000-byte page-start
shares, the shared 50,000,000-byte ceiling; a unique fit is reported beside the other folder's
outcome as a proposed mapping among visible rows only. The review grants no run and no later
data read. **Peter approved one run on 2026-12-15 01:06 UTC** ("Authorize the listing"); run
sheet `experiments/stg04/a1-sdsc-web3-run.md` (code pinned at ba4e2fd).
**Status:** draft 12 answers Dots' review of draft 11 (c7ec2c1, "revise"; pasted by Peter at 22:56 UTC):
after a stage-wide stop such as an HTTP 404, the folder being read was recorded as having
completed its diagnostic comparison. It is now recorded `interrupted`, with the stop's reason and
no identification, and a folder not yet started is recorded `not_read`; `candidate_outcomes`
reports every chosen folder's result, so a fit in one folder always appears beside the other's
outcome. A folder now stops at its first unusable RD page, so a later error there cannot cost
the other folder. Equal shares and a single-folder proposed mapping were accepted. For Dots' review;
nothing has run.
**Draft 11** added A1 amendment 3 (§3.1c) after amendment 2's run stopped at the
candidate step with two `normal*` folders. On 2026-12-14 at 22:39 UTC Peter chose to read both
folders ("Read both folders"). Amendment 3 changes only the candidate rule: when no folder is
named Normal_BG, each of the one or two `normal*` folders is read as amendment 2 reads its one
candidate, with the 40,000,000-byte start threshold shared equally, and any size match stays a
proposed mapping for review. For Dots' review; nothing in it has run, and no run follows without
Dots' review and Peter's approval.
**A1 amendment 2 run (yixin 22:04:02 to 22:04:03 UTC; record db2d0a0,
`experiments/stg04/a1-sdsc-web-result/`):** `rule_stop` at the candidate step, "no unique
candidate: 0 named Normal_BG, 2 normal*". Two requests, both HTTP 200: `/info` (1,742 bytes;
advertised `container_listing_limit` 10,000) and the `Data/` page (1,955 bytes); 3,697 bytes in
all; `complete_inventory` false; `SHA256SUMS` verifies. The `Data/` page shows five run folders:
`Normal_region/`, `Normal_region1/`, `RarePeak/`, `Void_region/`, `Void_region1/`. As §3.1b
specifies, two `normal*` folders and no folder named Normal_BG give no candidate, so no candidate
or RD page was requested and nothing about sizes was learned. Under §2 the record shows the run
folders only. No further run without a reviewed amendment and Peter's approval.
**Amendment 2 accepted:** Dots accepted §3.1b and the code at cd9d727 on
2026-12-14 (f8d8608, "accepted", no blocking findings). Dots verified the three hashes and reran
73 tests: the 65 existing tests (37 A1 and 28 amendment 1) and 8 targeted amendment-2 tests,
not all 37 amendment-2 tests (102 in the suite; all pass here); both fixes were also checked
independently. Scope for Peter's approval, as Dots states it: `/info` and the specified folder
pages only; the 40,000,000-byte start threshold for RD pages; a 50,000,000-byte cumulative read
ceiling, within which an HTML object without object headers can still be received in full; no
raw page saved; a finished diagnostic exits 1 with `rule_stop` (read the recorded reason); a
diagnostic match cannot establish Normal_BG or authorize any later file read; no automatic retry
and no promotion to A1b, catalogues or gas reads. **Peter approved one run on 2026-12-14 21:55
UTC** ("Authorize the listing"); run sheet `experiments/stg04/a1-sdsc-web-run.md` (code pinned at
cd9d727).
**Status:** draft 10 answers Dots' review of draft 9 (7b3d642, "revise"): the `/info` limit is
recorded only as an advertised limit, so a size match is always a proposed mapping for review and
never an identification, and a response with object headers is now ended at its headers instead
of being read in full (§3.1b). For Dots' review. Nothing in it has run.
**Draft 9** answered Dots' review of draft 8 (37c2cdc, "revise"): a page cut at an unknown
listing limit can no longer give an identification (the limit is read from `/info`; without it
any fit is a diagnostic only), a response that is not a listing is refused at its headers and
the residual risk of receiving object bytes is disclosed (§3.1b), and the 301 explanation is
stated as consistent with the record, not confirmed. For Dots' review. Nothing in it has run.
**Draft 8** added A1 amendment 2 (§3.1b): the same metadata inventory read from the
SDSC Cloud public web listings, because amendment 1's JSON listing is closed to anonymous clients
(run record a8f8768). For Dots' review; Peter chose this route ("Draft web-page plan", 12:41
UTC). Nothing in it has run. The client gains one refactor (`_parse`, below); §2 and A1's limits
apply as accepted.
**Amendment 1 accepted:** Dots accepted §3.1a and the code at 1c45ed8 on 2026-12-14 (712bd9d,
"accepted", no blocking findings; 65 tests and 14 independent interruption checks). Peter
approved one run on 2026-12-14 12:35 UTC ("Authorize the listing"); run sheet
`experiments/stg04/a1-sdsc-run.md`.
**A1 amendment 1 run (yixin 12:37:40 to 12:37:41 UTC; record a8f8768,
`experiments/stg04/a1-sdsc-result/`):** `error_stop` after one request. The first `Data/`
listing got HTTP 301 (403 bytes counted), which the client does not follow; nothing listed;
`complete_inventory` false; `SHA256SUMS` verifies. The client does not record the `Location`
header. A possible explanation, consistent with the record but not confirmed by it: Swift's
staticweb middleware (source read 2026-12-14), when a container has public web listings on,
answers an anonymous GET of the container path without a trailing slash with 301 to the same
path plus `/`, dropping the query, and serves an HTML listing there that ignores `format`,
`prefix`, `marker` and `limit`. If so, the JSON listing §3.1a relies on is not open to anonymous
clients. The record cannot show the redirect target, so another cause (a proxy or a moved path)
is not ruled out; §3.1b handles either by reading pages only and following no redirect. Under §2
the result is no evidence about the archive. No further run without a reviewed amendment and Peter's approval.
**Status:** draft 7 answers Dots' review of draft 6 (3ba91e4, "revise"). Draft 6 added A1 amendment 1 (§3.1a): the same metadata listing, read from the SDSC
Cloud copy because the Girder host is gone. It is for Dots' review; Peter chose this route
("Draft the SDSC plan", 11:27 UTC). Nothing in it has run. The reviewed client
(`inventory.py`, SHA-256 2a98e180…7a6e) is unchanged; the amendment adds only a new request
allowlist, a traversal and a rule for identifying Normal_BG. §2's rules and A1's limits apply as
accepted. History: draft 5. Dots accepted A1 (§2, §3.1 and the client at fac0f6b) for Peter's separate
approval on 2026-12-14 (review 61cd8f8, "accepted", no blocking findings). A1 has not run and
Peter has not approved it. Nothing has been downloaded, requested or scored. A1b, A2 and A3 stay
separately gated: each needs its own reviewed amendment, Dots' acceptance and Peter's go-ahead.
**A1 as accepted:** the Normal_BG metadata listing only; 50,000,000 bytes returned to the client
after TLS decryption (status, headers, framing and encoded bodies, all attempts; no further body
reads after an error or redirect is recognized); at most 5,000 attempts; 30 s per attempt; 2 h for
the stage; `complete_inventory` judges completeness.
**A1 run 1 (Peter's approval 11:13 UTC; run on yixin 11:18:39 to 11:19:05 UTC; record d95679a,
`experiments/stg04/a1-result/`):** `error_stop`. All three attempts at the first collection
listing failed name resolution for girder.rensimlab.xyz (`connection:gaierror`, retries after 5 s
and 20 s); 0 bytes read; nothing listed; `complete_inventory` false; `SHA256SUMS` verifies. Pinned
commit, hashes and the 37 tests matched on yixin; the operator created the missing Python
environment and fixed a launcher error before the client started (the client uses only the
standard library). Under §2 the result is no evidence about the archive. No further run without
Peter's go-ahead; any other host needs a reviewed amendment.
**Host check (2026-12-14 about 11:30 UTC; public pages only; nothing downloaded).** On yixin (Peter,
11:24 UTC) `girder.rensimlab.xyz` returns no address while `github.com` resolves, so the Girder
host is gone, not yixin's resolver. What the public pages show:
- The RSL Normal_BG page (rensimlab.github.io) still links every download to girder.rensimlab.xyz
  and gives no notice of a move; 8 of 72 outputs are hosted, other outputs by request to an
  sdsc.edu address.
- The RSL site's GitHub README says the data is stored on SDSC Cloud and moved from there.
- SDSC Cloud has a public object-store listing at
  `cloud.sdsc.edu/v1/AUTH_normanlab/Renaissance/Data/Normal_region1/`: 75 folders RD0003 to
  RD0077, `MergerTree/`, `Ionization/`, `temp/` and analysis scripts dated 2015-04-09. Whether
  Normal_region1 is the Normal_BG run, and what the RD folders hold, is not shown. The parent
  listing did not render as text.
- Georgia Tech's First Galaxies site offers "complete data from Rarepeak, Normal, and Void" through
  a Globus collection (path `/halos_catalog/`), which needs a Globus account with an
  institutional login. Normal_BG is not named.
Any new host means an amended A1 (host, listing API and its pagination, identification of the
Normal_BG run), Dots' review and Peter's approval.
**Peter's word (2026-12-14 10:15 UTC):** "Start STG-04"; (10:17, 10:27, 10:34, 10:46 and 11:08 UTC) "Send to Dots";
(11:13 UTC) "Authorize the listing"; (11:27 UTC) "Draft the SDSC plan"; (11:57 UTC) "Send to Dots";
(12:12 UTC) Dots' draft-6 review relayed, "revise"; (12:20 UTC) "Send to Dots"; (12:35 UTC)
"Authorize the listing"; (12:41 UTC) "Draft web-page plan".
**Reviews answered:** Dots' reviews of draft 1 (63e245e, "revise", findings 1 to 5) and draft 2
(0fe8565, "revise", items 1 to 5) and draft 3 (c0d5a05, "revise", items 1 to 5) and
draft 4 (df78b44, "revise", items 1 to 3) in `tabilet/comms/dots-to-duet.md`. §0 maps each to the change.
**A1 code:** `experiments/stg04/inventory.py` and `test_inventory.py` (37 offline tests against a
local fake server and a scripted raw-socket server), accepted by Dots in 61cd8f8. Amendment 1:
`experiments/stg04/inventory_sdsc.py` and `test_inventory_sdsc.py` (28 offline tests against a
local fake Swift server; 65 in the stg04 suite), reviewed by Dots in 3ba91e4 ("revise", one
finding), fixed in draft 7, accepted in 712bd9d. Amendment 2:
`experiments/stg04/inventory_sdsc_web.py` (SHA-256 d960a35a…40b8) and `test_inventory_sdsc_web.py`
(1888c896…174b; 37 offline tests against a local fake staticweb server; 102 in the stg04 suite,
all passing), reviewed by Dots in 37c2cdc and 7b3d642 (both "revise"), revised in draft 10.
`inventory.py` changes by moving its JSON parsing into a `_parse` method (draft 8, accepted), by
a `_check_headers` hook, a no-op in the base class, called after a 200 response's headers and
before any further body read (draft 9, accepted), and by `Refused`, which such a hook may raise
to end one response there without stopping the stage (draft 10; SHA-256 now 9e2303c6…e23b; the
37 A1 tests and amendment 1's 28 pass unchanged).
**Background:** Dots' reviews 3ade19c and 38c2450 (keep R4 and R5 frozen; STG-04's bounded-read
and paired-field feasibility check comes next). Sources: `tabilet/stages.md` (STG-04),
`tabilet/memory-bank/milestone.md` (M16), `tabilet/memory-bank/stage-4-readiness.md` (S4-07),
`docs/m18-data-survey.md`, `docs/m02-core-outcome.md`, `experiments/m05/`, `experiments/m18/`.

## 0. Changes

### Draft 14, A1 amendment 4 (probe of the two stopping pages), Dots' fallback

| Item | Change |
|---|---|
| Why | Amendment 3's run stopped each folder at a page holding one nested folder whose name the record did not keep. Dots (ad4fddf, a2b68b2) recommended a separately approved probe of only those two pages as the fallback to asking the maintainers. Peter chose to start it on 2026-12-16 at 12:25 UTC. |
| What | §3.1d: `/info`, the two parent pages, then each folder nested directly under a parent (at most two per parent). Deeper folders are named, never opened. At most 7 pages; 5,000,000-byte ceiling; 20 attempts; 10 minutes. |
| Record | Each parent and child page as draft 13 records an RD page (objects, nested folder names, unresolved sizes, blocking causes) plus its 20 largest objects; a visible total per parent, exact or a lower bound; for RD0068 a diagnostic comparison with the hosted Normal_BG z = 12.5 size (153.20 GiB) under GB and GiB, on Dots' suspected run correspondence. Always `rule_stop` ("listing coverage unverified: probe is diagnostic only") unless §2 stops it first. |
| Code | New `probe_sdsc_parents.py` and `test_probe_sdsc_parents.py`. The reviewed client `inventory.py` and `inventory_sdsc_web.py` (draft 13, accepted) are unchanged and reused. |

### Draft 13, the reporting fix from Dots' result review (ad4fddf)

| Finding | Change |
|---|---|
| Cause hidden behind the coverage note (confirmed) | Each RD folder record now carries `blocking`, a list of the causes that leave it without a usable total, kept apart from the coverage `note`: "page cut: …" or "page inconsistent: …", "N nested folder(s): names", "N object size(s) unresolved". The stopping reason names them (`an RD folder has no total (Data/…/RD0073/: 1 nested folder: Data/…/RD0073/halos/)…`), and the `partial` entry carries `blocking` and the page's own `note` unchanged. The draft-12 fallback text ("object size unresolved or nested folder") is gone. |
| Subfolder names not kept (confirmed) | `subfolder_names`: the full paths of the nested folders as validated on the parent page. No child page is requested. |
| Unresolved sizes | `unresolved_objects` (first 50 names, `MAX_NAMES`) and `unresolved_count` (always the full count). |
| Tests | Dots' two cases: a nested folder on a page below the limit (RD0073 holding `halos/` and two objects: the name, the single blocking cause, the coverage note kept, no request below `halos/`), and a nested folder together with two unresolved sizes (both causes listed, count 2, the folder stops there). 47 web tests; 112 in the stg04 suite, all passing. |
| Not changed | Client, hosts, path allowlist, candidates, budgets and ceiling, coverage rule, size intervals, diagnostic-only mapping, when a folder stops, outcomes. The saved 605add9 record cannot be regenerated; its two subfolder names stay unknown. |

### Draft 12, answering Dots' review of draft 11 (c7ec2c1, "revise"; pasted by Peter at 22:56 UTC)

| Finding | Change |
|---|---|
| 1 · interrupted folder (confirmed blocker) | A candidate starts in state `reading` and becomes `diagnostic` only after its comparison is computed. A stage-wide stop under §2 (an HTTP error, a non-HTML page, the ceiling) part-way through records that candidate `interrupted` ("stage stopped: …"), with `identification` null, and re-raises the stop; a candidate not yet started is added as `not_read` with no bytes. An unexpected error leaves no candidate in `reading`. `diagnostic_fits` counts only `diagnostic` candidates. Tests: Dots' case (HTTP 404 on an RD page of the first folder: first `interrupted`, second `not_read` and never requested, no fits) and the mirror case (404 in the second folder: the first keeps its diagnostic fit, the second is `interrupted`). |
| Outcome line (finding 3's condition) | Each candidate now carries `outcome`, one line (a unique fit as a proposed mapping only, no fit, no unique fit with the assignment counts, `stopped`, `interrupted` or `not_read` with its reason), and the record has `candidate_outcomes` mapping every chosen folder to it, in page order. The run summary prints each candidate's outcome. Test: one folder fitting and the other not, both outcomes reported. |
| 2 · when a folder's reading ends (confirmed) | A candidate now stops at its first unusable RD page (cut, inconsistent, nested or with an unresolved size): that page is recorded and no lower RD page of that folder is requested, since a fit is already impossible and a later HTTP error there could prevent reading the other folder. The next candidate is read straight away. Tests: a cut RD0060 in the first folder is followed directly by the second folder's page, with no lower RD page of the first requested; an RD page with object headers ends its folder there. |
| 3 · budget and interpretation (confirmed) | Equal 20,000,000-byte start thresholds and the 50,000,000-byte ceiling are unchanged; §3.1c now says that a page already started can end past its share and that the ceiling can still interrupt either folder. A unique fit is a proposed mapping among visible rows only; the other folder's outcome is reported separately as no fit (zero assignments under both conventions, the only outcome that supports "did not fit the visible rows"), no unique fit (with the counts), `stopped`, `interrupted` or `not_read`. Both fitting are shown without preference. No identification, target choice or further read follows. |
| Minor | The draft-11 test hash is 09849f56…5bbc4 (draft 11's §3.1c misprinted its end); hashes below are refreshed. |

### Draft 11, A1 amendment 3 (two `normal*` folders), after amendment 2's run

| Item | Change |
|---|---|
| Run result | Amendment 2's run (db2d0a0) stopped at the candidate rule: the `Data/` page shows `Normal_region/`, `Normal_region1/`, `RarePeak/`, `Void_region/` and `Void_region1/`, none named Normal_BG and two `normal*`. 2 requests, 3,697 bytes. |
| Peter's choice | "Read both folders" (2026-12-14 22:39 UTC), a choice of direction, not approval to run. |
| Candidate rule | §3.1c: one folder named Normal_BG is read alone, as before; otherwise every `normal*` folder is read if there are one or two; three or more, or a name match beside other names that leaves more than one, still end `rule_stop` with no candidate. |
| Reading | Each candidate is read exactly as §3.1b reads its one candidate (its page, then every `RD####` page, highest first), in the order the `Data/` page lists them. The 40,000,000-byte start threshold is split equally (20,000,000 bytes each for two); a candidate whose share is spent, or whose page or an RD page is cut, inconsistent or unresolved, is recorded `stopped` with its reason and the next candidate is still read. A stop that §2 makes stage-wide (an HTTP error, a non-HTML page, the 50,000,000-byte ceiling) still ends the stage. |
| Record | `schema_version` 2: `candidate_paths`, `candidate_by` and a `candidates` list (each with path, state, reason, top objects, RD and other folders, folder entries, the diagnostic identification, its budget share and bytes counted); `diagnostic_fits` lists the candidates with a unique diagnostic fit, with a note if more than one. `targets` stays null and the run always ends `rule_stop` ("listing coverage unverified: identification is diagnostic only"). |
| Not changed | Client, hosts, path allowlist, coverage rule, size intervals, diagnostic-only mapping, 50,000,000-byte ceiling, no saved page, no object read, no other folder opened. |
| Tests | 41 web tests: the 36 kept are updated for the new record, and 5 replace the old two-folder stop (both folders read, both fitting, one candidate stopping while the other is read, three `normal*` folders, a shared budget); 106 in the stg04 suite. |

### Draft 10, answering Dots' review of draft 9 (7b3d642)

| Finding | Change |
|---|---|
| 1 · advertised limit (high) | `/info`'s `container_listing_limit` is recorded as `coverage.advertised_limit`; `coverage.verified` is always false, because nothing available shows that a given page holds every row. A page with more rows than the advertised limit is `inconsistent` and one with exactly that many is `cut`, as in draft 9; every other page is `unverified`. Identification is therefore always diagnostic: the stage reads every RD folder, records each one's row count and size interval, computes the assignment as before and keeps a unique fit only as `diagnostic_unique_fit`, `diagnostic_match` and `diagnostic_targets` (the proposed mapping), with `identified` false, `targets` null, `complete_inventory` false and `rule_stop` ("listing coverage unverified: identification is diagnostic only"). The draft-9 branch that read target objects and other folders after a positive identification is removed, with its 45,000,000-byte budget; reading them waits for an amendment with coverage evidence. Dots' case is a test: backend limit 500, `/info` 10,000, RD0020's first 500 rows fit z = 22 while row 501 holds 10 GB more; the false fit appears only as the diagnostic, and with all 501 rows visible it disappears. |
| 2 · object bodies (high) | The reviewed client gains `Refused`: a subclass's `_check_headers` may raise it to end one 200 response at its headers, with no further body read and without stopping the stage. The attempt is logged with that outcome, bytes already received stay charged, and `get()` returns the `Refused` object in place of a document. `WebClient` raises it for a `text/html` response with `ETag`, `X-Object-Manifest`, `X-Static-Large-Object` or `X-Object-Meta-*` (logged `object_headers`), and the page counts as `inconsistent`. Test: a 2 MiB HTML body with object headers costs at most 8,192 bytes and the run goes on to the other RD pages. §3.1b now says that an HTML response without those headers is read in full, up to the remaining allowance of 50,000,000 bytes, even if it then fails to parse; the 4,096-byte figure applies only to the read that finishes the headers. |
| 3 | Shared-client change and redirect wording accepted; unchanged. |

### Draft 9, answering Dots' review of draft 8 (37c2cdc)

| Finding | Change |
|---|---|
| 1 · cut pages (high) | The multiple-of-1,000 test is now a warning only. Before any page, the client reads Swift's capability document `GET https://cloud.sdsc.edu/info` once for `swift.container_listing_limit` L, the evidence of the effective page limit. With L known, a page with fewer than L rows is complete, exactly L rows is `cut` (partial, no total) and more than L is `inconsistent`. Without L (any refusal, non-JSON answer or missing or non-integer value) every page is `unverified`, coverage is recorded as unverified, `complete_inventory` is false, and a unique fit among the visible rows is kept only as a diagnostic (`diagnostic_unique_fit`, `diagnostic_match`) with `identified` false and `rule_stop` ("listing coverage unverified"); no targets are chosen. Dots' counterexample is a test: RD0020 shows its hosted size in 500 rows and holds 10 GB more in row 501, with a 500-row backend limit. With `/info` giving 500 the page is `cut` and nothing is identified; with `/info` absent or unusable (four variants) the false fit appears only as a diagnostic. A malformed page now keeps the rows validated before the error, so a malformed `Data/` page still records the run folders seen. |
| 2 · object reads (high) | A folder path can be answered with object bytes: an object stored under that path, or a configured index object. The reviewed client gains a hook, `_check_headers`, called for a 200 response after its headers and before any further body read (a no-op in the base class). `WebClient` refuses there any response whose type is not `text/html` (`error_stop`, no further body read; bytes already received stay charged) and marks a `text/html` response carrying object headers (`ETag`, `X-Object-Manifest`, `X-Static-Large-Object`, `X-Object-Meta-*`) as `inconsistent` (partial, never used). An HTML index object without such headers that happens to parse as a listing table is not detectable; §3.1b states this. The record keeps parsed rows only, never page content. |
| 3 · redirect wording (medium) | The 301 explanation is now conditional in the status block, §0 (draft 8), §3.1b and the module docstring: consistent with the record and Swift's source, not confirmed. |
| 4, 5 | Size and assignment logic and the `_parse` refactor unchanged. |

### Draft 8, A1 amendment 2 (SDSC web listings), after amendment 1's run

| Item | Change |
|---|---|
| JSON listing closed | Amendment 1's run (a8f8768) got HTTP 301 on its first request. Swift's staticweb middleware (source read 2026-12-14) would give that answer (wording made conditional in draft 9): with public web listings on, an anonymous container request without a trailing slash is redirected to `.../Renaissance/`, and the page there is HTML built by staticweb, which ignores `format`, `prefix`, `marker` and `limit`. §3.1b reads such HTML pages at folder paths ending `/`, with no query. |
| Sizes are rounded | A page prints each object size as Swift's `human_readable()` ("26Mi"). The client inverts it exactly: each printed size becomes the interval of byte counts that print that way (under Python 3's and Python 2's rounding), and each folder total becomes an interval. |
| Looser Normal_BG check | A folder fits a hosted output when its interval meets the printed size widened by the print step (0.005) and 0.1 %. Identification needs exactly one assignment of the eight hosted outputs to RD folders, in redshift order, under one unit convention, after every RD folder has been read in full. This replaces amendment 1's per-size uniqueness and removes its "listed folders only" limit. Small files make the intervals wide, so the likely outcome may be `rule_stop` ("2 or more" assignments). |
| Cut pages | A page comes from one backend listing with no pagination and can be cut at the cluster's listing limit without notice. A page whose row count is a nonzero multiple of 1,000 is "possibly cut": partial, no folder total, no identification. A limit that is not a multiple of 1,000 would not be detected (replaced in draft 9 by the `/info` limit). |
| Client | `inventory.py`: JSON parsing moved into `Client._parse` (a refactor; behaviour unchanged). `WebClient` replaces it to accept only `text/html` UTF-8 pages. |

### Draft 7, answering Dots' review of draft 6 (3ba91e4)

| Dots item | Change |
|---|---|
| 1 · refusal versus interrupted discovery | `choose_candidate` now uses the fixed fallback only when the first, unmarked `Data/` request is refused (HTTP 401, 403 or 404) before any page is accepted. The client records the listing's progress (pages accepted, entries seen). After any accepted `Data/` page, a refusal or any other failure keeps the folder names already seen in `run_folders_seen`, records `Data/` as partial, and stops the stage (`error_stop` for a refusal or exhausted retries) with no candidate request. Tests: your case (first page `Normal_BG/` and `Normal_other/`, the next marker page refused with 401, 403 and 404, and failing with 503), each checking the names kept, no candidate, only `Data/` requested and `complete_inventory` false; and a refused first request using the fallback after one unmarked request. All four interrupted cases fail against 9c9fdba. |
| 2 · provisional mapping | The identification record carries `provisional: true` and a note that a size match does not certify run identity, exact epochs or identical contents, and that independent run provenance and output times from permitted metadata are needed before scientific use. §3.1a says so, and that a mismatch rules out only this method. |
| 3 · request scope | Confirmed; no change. |
| 4 · budgets | §3.1a and the module now call the 40 MB and 45 MB budgets start thresholds: a listing in progress may cross them and run to the 50,000,000-byte allowance, the only hard stop. The 5,000-attempt and time limits stay. |

### Draft 6, A1 amendment 1 (SDSC Cloud), after A1 run 1 and the host check

| Item | Change |
|---|---|
| Host gone | §3.1a: A1's listing moves to the public SDSC Cloud object store (`cloud.sdsc.edu`, account `AUTH_normanlab`, container `Renaissance`), the only current copy the public pages point to. §3.1 is kept as the record of what was accepted and run. |
| Which run is Normal_BG | The SDSC listing names its folders `Normal_region1` and so on, not Normal_BG. §3.1a adds a stop: the candidate counts as Normal_BG only if the eight output sizes the Renaissance site prints for Normal_BG each match exactly one listed RD folder within 0.1 %, under one unit convention, in redshift order. Otherwise `rule_stop`, and nothing past the identification is listed. |
| Byte budget | Swift lists objects, not folder totals, so identification lists RD folders in full. A 40,000,000-byte identification budget and a 45,000,000-byte budget for the other folders sit inside the accepted 50,000,000-byte allowance. Object records are kept only for the four target outputs. |
| Client | No change to the transport; a subclass replaces the request allowlist and the production guard. |

### Draft 5, answering Dots' review of draft 4 (df78b44)

| Dots item | Change |
|---|---|
| 1 · final page accepted after expiry | `Client._attempt` now checks both deadlines twice: after the last receive, and again after decoding, JSON parsing and reading the total, immediately before the page is accepted. Stage expiry is `limit_stop`; attempt expiry follows the timeout policy (retry, then `error_stop`); the bytes stay charged. `inventory()` checks the stage deadline once more before certifying a complete inventory. Tests (each fails against bcba2ce): stage expiry inside the final page's decode (1 s stage, 30 s attempt), attempt expiry inside the final decode with retries disabled (60 s stage, 1 s attempt), the same with retries enabled (timeout, then a good retry), and stage expiry after the last page but before certification. |
| 2 · wider unit | Accepted by Dots. §2 states it in Dots' words for Peter's approval. |
| 3 · error-body wording | §2 and the client's transport note now say that no further body reads follow once an error or redirect is recognized; bytes already received with the headers are charged. |

### Draft 4, answering Dots' review of draft 3 (c0d5a05)

The scientific plan and the later-stage sections are unchanged; Dots found them satisfactory. The
changes are in the A1 client and in §2 and §3.1, which now describe it.

| Dots item | Change |
|---|---|
| 1 · interrupted transfers escape the counter | The client no longer uses `http.client`. It sends one GET per connection (`Connection: close`) and reads the response itself, socket receive by socket receive. Each receive asks for at most the remaining allowance and its bytes are charged the moment they arrive, once, before any parsing, so bytes from a response cut inside or after a chunk, or before its declared length, are counted. The counted unit widens to every byte read from the connection after TLS decryption (status line, headers, chunk framing and body, before decompression); §2 now says so. Tests: a drop after a complete chunk, a drop inside a chunk, and the allowance running out during a retry, each checking that the log's sum equals the client's count and the server's bytes sent, and that the stage stops at the allowance. |
| 2 · deadlines | Every blocking step (name lookup in a bounded thread, connect, TLS handshake, send, each receive) gets a timeout equal to the time left before the earlier of the attempt deadline (30 s) and the stage deadline (2 h). Both are checked again after the response and before a page is accepted; the stage deadline passing at any point is `limit_stop`, last page included. A retry wait that would reach the stage deadline is not slept: `limit_stop`. Tests: a slow server against the attempt timeout, a slow server against a short stage deadline, a final page during which the stage deadline passes (shared fake clock), and a 20 s backoff with less than 20 s left. |
| 3 · compressed bodies | A gzip or deflate body is accepted only if the decoder reaches the end of its stream with no data after it. A truncated stream is retried (outcome `decode_truncated`), then `error_stop`; an invalid stream is `error_stop` (`decode_error`); data after the stream is `error_stop` (`decode_trailing_data`); every outcome is logged. Tests include a truncated empty page in an item listing, which must not certify completion. |
| 4 · record fidelity | `SHA256SUMS` (in `sha256sum -c` format) is written beside `inventory.json` and `inventory-log.json`; a folder's `visited` is set when its traversal begins; a boolean size is unresolved; any unforeseen error ends the stage as a logged `error_stop`; `complete_inventory` remains the downstream completeness check, not the exit code. |

### Draft 3, answering Dots' review of draft 2 (0fe8565)

| Dots item | Change |
|---|---|
| 1 · enforceable cap | §2: the limit is 50,000,000 cumulative encoded response-body bytes read by the A1 client before decompression, including error, partial and retried bodies, on one counter never reset. Each read asks for at most the remaining allowance; redirects are not followed and no body is consumed automatically; at exhaustion the client stops without reading another byte. Transport buffering below the client is disclosed; this is not a literal wire ceiling. Tests: oversized final body, exact cap with known length, unknown (chunked) length, gzip counted encoded, a cut body then retry on the shared counter, error bodies. |
| 2 · discovery and completeness | §3.1: A1 lists collections only to find one collection named Normal_BG; anything else is `rule_stop`, and no other collection's contents are listed. Listings are paginated logical listings, sorted by name, with offsets from returned counts and an end only at an empty page or a verified total; repeated IDs, changing or unmet totals, oversized pages, unvisited folders past depth 8 and unresolved sizes are recorded as partial. HTTPS on the named host only, no redirects, file listings only for discovered items. Roles from names are marked provisional. Each path has an offline test. |
| 3 · evidence details | §4 and §5: the candidate is wrapped in the top-level `candidates` array; row 1 records array shapes, range offsets and scoped digests; rows 5 and 6 need two distinct aligned usable frames each in the same mapped volume; row 8 needs comparable effective resolution, independently established core-forming and core-free coverage, and accepts M05's validated gas-tracking fallback in place of IDs (untested fallback stays `not_verified`). The pilot may end `no_go`. |
| 4 · pre-A2 selection | §3.2: the amendment also freezes the run, four output IDs, redshifts and roles, the eligible mass interval and its boundary convention, the primary ranking for H, the matching pool and draw for C, ties, documented DM-only selection fields, common effective resolution and how cleanliness and links are verified from permitted inputs; A1b needs its own reviewed allowlist of exact text-file IDs, limits and Peter's approval. |
| 5 · pre-A3 payload | §3.3: exact file or range identities, hierarchy-to-grid mapping, native field and unit checks, validated range responses, buffered read volume kept apart from the analysis interior, evidence kept for boundary, tide and AMR checks; each of A1b, A2 and A3 gets its own allowed requests, limits and partial-result rules. |

### Draft 2, answering Dots' review of draft 1 (63e245e)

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
  those hosts here. The same holds for `cloud.sdsc.edu` (§3.1a): its public pages were read here
  for the host check, but every listing request runs on yixin.
- **What a cap measures.** Units are decimal bytes (1 MB = 10⁶ bytes, 1 GB = 10⁹). A stage's
  cap is the cumulative number of bytes returned to the stage's client after TLS decryption,
  including HTTP status lines, headers, chunk framing and encoded body bytes, across all attempts
  (error, redirect, partial and retried responses included), on one counter that a retry never
  resets. Bytes are charged as each socket receive returns, before parsing, so a response cut at
  any point is still counted. Each receive asks for at most the remaining allowance, so the count
  can reach the cap but not pass it; at exhaustion the client stops without reading another byte,
  and a response whose end it cannot confirm is recorded as cut. Once an error or redirect is
  recognized there are no further body reads; any of its body that arrived with the headers is
  charged. The client never trusts a server's stated size. Not counted: TCP and TLS overhead. Kernel
  and TLS buffers below the client may hold bytes it never reads, so this is a limit on what the
  client reads, not a literal wire ceiling; Peter's approval request states it this way.
- **Time.** Every blocking step (name lookup, connect, TLS handshake, send, each receive) is
  bounded by the time left before the earlier of the attempt and stage deadlines. Both are checked
  again after the last receive and after all local processing (decoding, parsing), immediately
  before a response is accepted, and the stage deadline once more before a result is certified
  complete. The stage deadline passing at any point, during the last response or its processing
  included, is `limit_stop`; an attempt deadline passing is a timeout (retry, then `error_stop`);
  a retry wait that would reach the stage deadline is not slept. Bytes spent in earlier stages are reported beside
  each new cap.
- **Caps:** A1 50 MB; A1b 50 MB; A2 1 GB; A3 40 GB. No stage escalates to a full output or to a
  larger cap; a cap stop ends the stage.
- **Stop states.** Each stage ends `complete`, `cap_stop`, `limit_stop` (request or time limit),
  `error_stop` (an error after retries) or `rule_stop` (a frozen stop rule met). Every stop writes
  the partial record with its state. An incomplete listing is not evidence that a file is missing.
- **Records.** Each stage writes a log of every request (URL path and query, status, bytes
  received, time, retry number, outcome) and a `SHA256SUMS` file with the SHA-256 of every saved
  file. Read files stay on yixin;
  Renaissance's licence is not stated (M18), so only derived summaries, sizes and hashes enter the
  repository.
- **Nothing else.** No account, no access request, no contact, no write call to any server.

## 3. Stages

### 3.1 A1, metadata inventory (complete contract; can be approved alone)

- **Host and requests:** HTTPS to `girder.rensimlab.xyz` only (port 443); HTTP GET only, to four
  Girder v1 list paths: `/api/v1/collection`, `/api/v1/folder` (`parentType`, `parentId`),
  `/api/v1/item` (`folderId`) and `/api/v1/item/{id}/files`, each with only `limit`, `offset` and
  `sort=name`. `{id}` must be an item already returned by an in-scope item listing. No download,
  content, range or HEAD request, no other path or parameter, no redirect followed (any 3xx is
  `error_stop`). The client refuses to build any other request.
- **Discovery:** one paginated logical listing of collections. A1 proceeds only if exactly one
  collection's name equals `Normal_BG` ignoring case, and only if that collection listing is
  complete; otherwise `rule_stop`, recording the collection names seen. A1 lists nothing inside any
  other collection. If Normal_BG turns out to be a folder inside another collection, A1 stops and a
  reviewed amendment names that parent before any further listing.
- **Pagination and completeness:** every listing asks for `limit=500`, `sort=name`, and advances
  `offset` by the number of entries actually returned. A short page is not taken as the end: a
  listing ends only at an empty page or when a `Girder-Total-Count` header is present and reached.
  A listing is `inconsistent`, and recorded as partial with its children not visited, if a page is
  not a list of records, an ID repeats, the total changes between pages, a page exceeds the limit,
  or the final count differs from the total.
- **Traversal:** breadth first from the collection, folders and items in the server's name order.
  Folders deeper than 8 levels are recorded but not listed (partial, "unvisited"). A file whose
  size is missing or not a nonnegative integer is recorded with size unresolved (partial).
- **Fields kept:** folders and items: `_id`, `name`, parent ID, path, `created`, `updated`; files:
  `_id`, `name`, `size`, `mimeType`, `itemId`, `sha512` if reported, and a role guessed from the
  file name, marked provisional.
- **Limits:** 50,000,000-byte allowance as defined in §2; at most 5,000 attempts, retries
  included; 30 s per attempt and 2 hours in total, both enforced as in §2; at most 2 retries per
  request after 5 s and 20 s, for dropped or truncated responses, connection errors, attempt
  timeouts, truncated gzip or deflate streams, HTTP 429 and 5xx. Other 4xx, bad JSON, an unknown
  content or transfer encoding, an invalid compressed stream, data after a compressed stream,
  malformed headers or chunk framing, and any unforeseen error are `error_stop`. A compressed body
  is accepted only when its decoder reaches the end of the stream.
- **Result:** `inventory.json` with the stop state, reason, `complete_inventory` (true only when
  the state is `complete` and nothing is partial), every partial note, bytes counted, attempts,
  the transport note and a per-folder summary; `inventory-log.json` with every attempt (path and
  query, attempt number, status, bytes, outcome); and `SHA256SUMS` for both. A folder's `visited`
  is true only once its own listing has begun. `complete_inventory`, not the exit code, is the
  completeness check for later stages. An incomplete listing is not evidence that a
  file is missing.
- **Code:** `experiments/stg04/inventory.py`; `test_inventory.py` covers the production guard,
  forbidden paths and parameters, scope (no other collection touched), non-unique and missing
  target, short server pages, repeated IDs, unmet totals, the depth limit, unresolved sizes, the
  oversized final body, exact cap with known length, unknown length at the cap, chunked bodies,
  gzip counted encoded, a cut body then retry on the shared counter, error bodies and exhausted
  retries, redirects, request and time limits, boolean sizes, `visited`, the hash sidecar, and,
  against a scripted raw server, a drop after a complete chunk, a drop inside a chunk, the
  allowance running out during a retry, slow responses against the attempt and stage deadlines, a
  final page crossing the stage deadline during its receive or during its decoding (stage and attempt
  cases), stage expiry before certification, a backoff longer than the time left, truncated, invalid
  and trailing-data gzip (a truncated empty page included), and complete gzip. Most tests check
  that the client's count equals the log's sum and the server's bytes sent.

### 3.1a A1 amendment 1, the same inventory from SDSC Cloud (for review; not approved)

Why: A1 run 1 (d95679a) found that `girder.rensimlab.xyz` no longer resolves. The Renaissance
site's own notes say its data is stored on SDSC Cloud, which has a public Swift listing of a
`Renaissance` container. Everything in §2 and in §3.1's limits and records applies unchanged;
this section replaces §3.1's host, requests, discovery and traversal.

- **Host and requests:** HTTPS to `cloud.sdsc.edu` only (port 443); HTTP GET only, to one path,
  the container listing `/v1/AUTH_normanlab/Renaissance`, with only `format=json`, `prefix`
  (must start `Data/` and end `/`), `delimiter=/` (optional), `marker` (must start with the
  prefix) and `limit` (1 to 1,000). No object is read: no object GET, HEAD or range request, no
  other account, container or path, no redirect followed. The client refuses to build any other
  request.
- **Pagination and completeness:** every listing asks for `limit=1000` and advances by `marker`,
  the last name returned. A short page is not taken as the end; a listing ends only at an empty
  page. A listing is `inconsistent` (partial) if a page is not a list of records, is larger than
  the limit, holds a name outside the prefix, a folder entry that is not a direct child, a nested
  object in a folder listing, or names that do not rise strictly in byte order (a repeat
  included).
- **Candidate:** one delimiter listing of `Data/`. The candidate is the one folder whose name is
  `Normal_BG` ignoring case and punctuation; failing any such name, the one folder whose name
  starts with "normal". Two or more of either, or none, is `rule_stop`, recording the folder names
  seen. Only if the first, unmarked `Data/` request is refused with HTTP 401, 403 or 404, before
  any page is accepted (its page did not render as text in the host check), is the candidate the
  one path a public listing showed, `Data/Normal_region1/`, under the same allowance, and the
  record says so. Once any `Data/` page has been accepted, a later refusal or failure keeps the
  names already seen, marks `Data/` partial and stops the stage incomplete with no candidate
  request. Nothing outside the candidate is listed.
- **Identification (the stop rule):** the Renaissance site's Normal_BG page prints sizes for its
  eight hosted outputs: z = 22, 18, 16, 15, 14, 12.5, 12 and 11.9 at 109.54, 119.46, 128.05,
  133.78, 140.57, 153.20, 158.26 and 159.24 "GB" (transcribed 2026-12-14; Dots, please check
  against the page). A1 lists the candidate's top level, then lists `RD####` folders in full,
  highest number first, and sums each folder's object sizes. The candidate counts as Normal_BG
  only when, under one convention for all eight (GB = 10⁹ bytes, or GiB = 2³⁰), each printed size
  is within 0.1 % of exactly one listed folder's total, the eight folders are distinct, and their
  RD numbers rise as redshift falls. A folder with an inconsistent listing or an unresolved size
  has no total and cannot match. It stops listing RD folders at the first match. If every RD
  folder has been listed without a match, or an RD listing would begin after 40,000,000 bytes
  have been counted (a start threshold: a listing already running may cross it), A1 ends `rule_stop` ("not identified" or "identification budget spent") and
  lists nothing more. Limit: uniqueness is checked only among folders already listed; folders
  below the z = 22 match (lower RD numbers) are never listed. A size match is the only evidence
  of identity the public pages allow; whether the Renaissance site's sizes are sums of the same
  files as the SDSC folders is not known, so a no-match result rules out only this method and
  says nothing about the archive. A match is a provisional mapping (`provisional: true` in the
  record): it does not certify run identity, exact epochs or identical contents, and independent
  run provenance and output times from permitted metadata are required before scientific use.
- **Targets and other folders:** once identified, the folders matched to z = 22, 18, 16 and 15
  are A1's targets (the outputs later stages may use). Their object records are kept; other RD
  folders keep only their totals, object counts and listing state. Non-RD folders under the
  candidate (seen: `MergerTree/`, `Ionization/`, `temp/`) are then listed in full, none starting
  once 45,000,000 bytes have been counted; any left is recorded as partial, "not listed: budget".
- **Fields kept:** objects: `name`, `bytes`, `hash` (Swift's MD5 as reported), `last_modified`,
  and a role guessed from the file name, marked provisional. Folders: RD number, listing state,
  object count, total bytes.
- **Limits and stops:** as in §3.1 (50,000,000-byte allowance as defined in §2, 5,000 attempts,
  30 s per attempt, 2 hours, the same retries and error stops), plus the two budgets above. The
  budgets are start thresholds, not reserves: a listing in progress may cross either and runs on
  to the 50,000,000-byte allowance, which is the only hard stop.
- **Result:** as in §3.1, and `inventory.json` also records the folders seen under `Data/`, the
  candidate and how it was chosen, the identification record (unit, matches, and for each
  convention why it failed), the targets and the reference sizes with their source.
  `complete_inventory` is true only when the state is `complete` and nothing is partial.
- **Byte estimate:** a Swift JSON listing spends about 200 bytes per object. 40,000,000 bytes
  cover about 200,000 objects, about 2,700 per RD folder across 75 folders. If the RD folders
  hold more files than that (one per processor, for example), identification will end
  `rule_stop` on its budget, and the record will show the file counts and sizes per listed folder
  for a further reviewed amendment. A1 never reads past its allowance either way.
- **Code:** `experiments/stg04/inventory_sdsc.py` (`SwiftClient` subclasses the reviewed client;
  the transport, counting, deadlines and retries are unchanged). `test_inventory_sdsc.py`, against
  a local fake Swift server that serves prefix, delimiter, marker and limit, covers the production
  guard; forbidden kinds, formats, prefixes, delimiters, limits and markers; that only the
  container listing is requested; a complete identification (targets mapped, lower RD folders and
  other runs never requested, object records only for targets, count equal to the server's bytes
  sent); the GiB convention; a named Normal_BG folder preferred over Normal_region1; two
  normal* folders; a refused first `Data/` request (fallback after one unmarked request); a
  `Data/` listing refused (401, 403, 404) or failing (503) after its first page, keeping the names
  seen with no candidate request; a failing first `Data/` request; sizes that do not match, mixed units,
  an ambiguous size, sizes out of redshift order, an unresolved size; the identification and
  rest budgets; the allowance; short server pages; marker progression; and inconsistent pages
  (names out of order, repeated, outside the prefix, not a list, a folder entry in a plain
  listing, an inconsistent RD folder).

### 3.1b A1 amendment 2, the same inventory from the SDSC web listings (for review; not approved)

Why: amendment 1's run (a8f8768) stopped on HTTP 301. That is consistent with the `Renaissance`
container having Swift's staticweb listings turned on, in which case anonymous clients get HTML
pages, not the JSON listing; the record does not confirm it (no redirect target was kept). §2 and
§3.1's limits and records apply unchanged; this section replaces §3.1a's requests, pagination and
identification.

- **Host and requests:** HTTPS to `cloud.sdsc.edu` only (port 443); HTTP GET only: first
  `/info` once (Swift's capability document; an `application/json` answer is required, anything
  else leaves the advertised limit unknown), then folder pages
  `/v1/AUTH_normanlab/Renaissance/Data/<folder path>/`: the path starts `Data/`, ends `/`, has no
  empty, `.` or `..` segment, no `?`, `#`, backslash, space or control character, and no query
  string. No object is requested by name. No redirect followed. A page response whose type is
  not `text/html` stops the stage when its headers arrive, before any further body read
  (`error_stop`). A `text/html` response with object headers (`ETag`, `X-Object-Manifest`,
  `X-Static-Large-Object`, `X-Object-Meta-*`) is ended at its headers, before any further body
  read, logged `object_headers`, and its page is `inconsistent` (partial); the stage goes on. A
  page that is not exactly staticweb's listing table (heading row, optional parent row, folder
  rows, then object rows, each in byte order, link equal to the shown name, folder names one
  level deep) is `inconsistent` (partial), keeping the rows validated before the problem.
- **Residual risk (for Peter's approval):** a folder path can be answered with an object's bytes
  instead of a listing. Staticweb serves an object stored under the requested path itself (a
  name ending `/`), and, where the container sets a web index, an index object such as
  `index.html` in that folder. Swift treats an empty directory-marker object as absent. The client
  cannot know before the response arrives. Any response is charged for what arrives in the read
  that finishes its headers (at most 4,096 bytes of body) before its headers are checked. A
  non-HTML answer then stops the run, and an HTML answer with object headers is ended there. An
  HTML answer without object headers is read in full, up to the remaining allowance (at most
  50,000,000 bytes in all), even if it then fails to parse; an HTML index object without object
  headers that also parses exactly as a listing table would be read as a listing (not
  detectable). Only parsed rows (names, size text, intervals, dates) enter the record; no
  response body or page content is saved, in the repo or on yixin.
- **Sizes:** each object size is Swift's `human_readable()` text. The client keeps the text and
  the exact interval of byte counts that print as that text (the union under Python 3's and
  Python 2's rounding, since the deployed Swift version is unknown). A size that no byte count
  prints as is unresolved. Folder totals are intervals: the sum of lower bounds to the sum of
  upper bounds. Pages carry no hash; dates have no zone.
- **Coverage:** each page is one backend listing with no pagination, cut without notice at the
  listing limit that applies (Swift's default 10,000). `/info` gives only the limit the proxy
  advertises, recorded as `coverage.advertised_limit` (null if `/info` is unusable); the backend
  may apply a lower one, so it is not evidence that a page is exhaustive, and
  `coverage.verified` is always false. A page with more rows than the advertised limit is
  `inconsistent`; exactly that many is `cut` (partial; no total); every other page is
  `unverified`: its rows are recorded and used only for the diagnostic below. A partial entry
  records unverified coverage, so `complete_inventory` is always false. A row count that is a
  nonzero multiple of 1,000 adds a warning note.
- **Candidate:** as in §3.1a, from the `Data/` page. Only a refusal (HTTP 401, 403 or 404) of that
  first page request gives the fixed candidate `Data/Normal_region1/`. A `Data/` page that is
  inconsistent or cut keeps the names validated before the problem and stops (`rule_stop`) with no
  candidate.
- **Proposed mapping (diagnostic only; the stop rule):** read the candidate's page, then every
  `RD####` folder page, highest number first; no page starts once 40,000,000 bytes have been
  counted (a start threshold). Each RD folder's row count, subfolder count and total interval are
  recorded. If any RD folder is unread, inconsistent, cut, has a nested folder or an unresolved
  size, `rule_stop` with no proposal. Otherwise a folder fits a hosted output (z, printed size s)
  when its total interval meets [(s − 0.005)·u·0.999, (s + 0.005)·u·1.001], u = 10⁹ (GB) or 2³⁰
  (GiB), and the assignments of the eight hosted outputs to RD folders, with RD numbers rising as
  redshift falls, are counted for each unit convention. A unique fit (exactly one assignment, and
  no other convention giving a different one) is recorded as `diagnostic_unique_fit` true with
  `diagnostic_match` and `diagnostic_targets` (z = 22, 18, 16, 15), for review. `identified` stays
  false and `targets` null in every case, the counts per convention and the folders fitting each
  output are recorded, and the stage ends `rule_stop` ("listing coverage unverified:
  identification is diagnostic only"). The client's exit status is therefore 1 on a successful
  run; the record's `state` and `reason` say why.
- **Expected precision:** a file printed in MiB is known to about ±0.5 MiB, so 26 MiB files give
  folder intervals of about ±2 %, while neighbouring outputs differ by well under 1 % (z = 12 and
  11.9 differ by 0.6 %). Unless the files are a few hundred MiB or more, a unique fit is unlikely
  ("2 or more" assignments); the record still gives every folder's name, file count and size
  interval.
- **Not read in this amendment:** the target outputs' object lists and the candidate's other
  folders (named in `other_folders`, not opened). Reading them, and any identification, needs an
  amendment with evidence of coverage, Dots' review and Peter's approval. Top-level objects of
  the candidate are recorded as name, size text, byte interval and date.
- **Byte estimate:** a staticweb object row is about 230 bytes. 40,000,000 bytes cover about
  170,000 rows, about 2,300 per RD folder across 75. More files than that end `rule_stop` on the
  budget, with the record showing what was read.
- **Code:** `experiments/stg04/inventory_sdsc_web.py` (`WebClient` subclasses the reviewed client;
  `human_readable()` copied from Swift, Apache 2.0, with an exact inverse by bisection).
  `test_inventory_sdsc_web.py`, against a local fake that renders staticweb's template from one
  limited backend listing, covers: the size inverse (bounds contain every byte count under both
  roundings, are tight, and reject unprintable text); the production guard and path allowlist;
  `/info` read once first, then only folder pages; a non-HTML answer; a non-listing answer
  stopped at its headers with its 4 MiB body unread; object headers on an RD page (a 2 MiB body
  ended at its headers, the run going on) and on the candidate page; a non-JSON `/info`; Dots'
  500/501-row case with the limit advertised as 500 (`cut`, no proposal), unknown (four
  variants) and advertised as 10,000 above a backend limit of 500 (diagnostic only, never
  identified); rows beyond the advertised limit; a malformed `Data/` page keeping its good names;
  a proposed mapping under GB and GiB and with older staticweb links, never an identification;
  ambiguity from small files and from a second fitting folder; no fit; mixed units; order
  violation; a named Normal_BG preferred; two `normal*` folders; refused (401, 403, 404) and
  failing `Data/` requests; a cut `Data/` page with no fallback; a cut RD page and an unprintable
  size blocking the proposal; the start threshold; the allowance; a redirect; and malformed pages
  (no or two tables, no heading, unknown rows, stray text, folder after object, order, repeats,
  link mismatch, nested names, parent as folder), with the rows before the error kept.

### 3.1c A1 amendment 3, both `normal*` folders (for review; not approved)

Why: amendment 2's run (db2d0a0) found no folder named Normal_BG and two `normal*` folders,
`Normal_region/` and `Normal_region1/`, and stopped as §3.1b specifies. Peter chose to read both
(2026-12-14 22:39 UTC). §2, §3.1 and §3.1b apply unchanged except as follows.

- **Candidates:** from the `Data/` page. Exactly one folder named Normal_BG (case, `_` and `-`
  ignored): that folder alone. Otherwise, with no such folder, every folder whose name starts
  `normal`, if there are one or two, in the page's order. Anything else (three or more
  `normal*`, or more than one Normal_BG) is `rule_stop` with no candidate, and no candidate page
  is requested. A refused `Data/` page (HTTP 401, 403, 404) still gives the single fixed
  candidate `Data/Normal_region1/`.
- **Reading each candidate:** as §3.1b's proposed-mapping step: the candidate's page, then every
  `RD####` page, highest number first. The 40,000,000-byte start threshold is shared equally
  (20,000,000 bytes each for two candidates): no page of a candidate starts once its share has
  been counted since that candidate began; a page already started can end past the share, and
  the 50,000,000-byte ceiling can still interrupt either folder. Each candidate ends `diagnostic`
  (every RD folder read, with or without a fit) or `stopped`, with its reason: its page cut or
  inconsistent, an RD page cut, inconsistent, nested or with an unresolved size (the folder stops
  at that page, and its lower RD folders are not read; draft 12), or its share spent. A stopped
  candidate does not stop the next. A stop that §2 makes stage-wide (an HTTP error, a non-HTML answer, the
  50,000,000-byte ceiling) still ends the stage, keeping what was read.
- **Record:** `schema_version` 2. `candidate_paths` and `candidate_by` ("name", "normal* folders",
  "only normal* folder" or "fallback"); `candidates`, one entry per candidate with `path`,
  `state`, `reason`, `top_objects`, `rd_folders`, `other_folders` (named, not opened), `folders`
  (row count, subfolder count and names, unresolved size names and count, blocking causes, total
  interval per RD folder; draft 13), `identification` (as §3.1b's
  diagnostic, or null if stopped), `budget_share`, `bytes_counted` and `outcome`.
  `candidate_outcomes` maps every chosen folder, in page order, to its one-line outcome: a unique
  fit (proposed mapping only), no fit, no unique fit with the assignment counts, or `stopped`,
  `interrupted` or `not_read` with its reason (draft 12). A stage-wide stop under §2 records the
  candidate being read as `interrupted`, with no identification, and any later one as `not_read`.
  `diagnostic_fits` names the `diagnostic` candidates with a unique fit; if both have one, a note
  says so and neither is preferred. A fit in one folder is reported only together with the other
  folder's outcome. `identified` is false and `targets` null in every case; the run ends `rule_stop`
  ("listing coverage unverified: identification is diagnostic only").
- **What a fit can mean:** at most a proposed mapping of the hosted Normal_BG outputs onto one
  folder's RD numbers, for Dots' and Peter's review. It cannot establish which folder is
  Normal_BG and authorizes no later read.
- **Requests and bytes:** `/info`, `Data/`, then for each candidate its page and its RD pages
  (about 75 each if both are like the Normal_BG listing): about 2 + 2 × 76 = 154 pages. At about
  230 bytes per object row, a 20,000,000-byte share covers about 87,000 rows, about 1,150 per
  RD folder; more files than that leave a candidate `stopped` on its share with what was read.
  `RarePeak/`, `Void_region/` and `Void_region1/` are not opened.
- **Code:** `experiments/stg04/inventory_sdsc_web.py` (SHA-256 2dab75df…24a0; draft 12, run at
  605add9, was 00511082…15b2; draft 11 was c4207098…3311; `choose_candidates`
  and `read_candidate` replace the single-candidate steps; `IDENT_BUDGET` 40,000,000 shared,
  `MAX_CANDIDATES` 2) and `test_inventory_sdsc_web.py` (8d93d627…1fd9; 47 tests; draft 12's 45 were 3362f975…bc2b; draft 11's 41 were 09849f56…5bbc4). The reviewed
  client `inventory.py` is unchanged (9e2303c6…e23b). New tests: the run's own layout
  (`Normal_region/`, `Normal_region1/`, `RarePeak/`, `Void_region/`) with both candidates read,
  only one fitting, and no request outside the two; both fitting (both listed, a note, neither
  identified); one candidate stopped by a cut RD page while the other is read and fits; three
  `normal*` folders (`rule_stop`, two requests); a shared budget too small for either (both
  `stopped` on their share, each having read some pages). The earlier tests now check the
  single candidate's entry; a cut or over-limit candidate page stops that candidate, not the
  stage. Draft 12 adds: an HTTP 404 in the first folder (`interrupted`, second `not_read`, no
  fits), an HTTP 404 in the second (first keeps its fit), each folder's outcome reported, and a
  cut RD page ending its folder at once, with the second folder's page requested next. Draft 13
  adds: a nested folder on a page below the limit, named and given as the blocking cause, and a
  nested folder with two unresolved sizes, both causes listed.

### 3.1d A1 amendment 4, a probe of the two stopping pages (for review; not approved)

Why: amendment 3's run (605add9) stopped `Normal_region/` at `RD0068/` and `Normal_region1/` at
`RD0073/`, each holding one nested folder that the draft-12 record did not name, so neither
folder can be ruled out (Dots, ad4fddf). Dots' review of draft 13 (a2b68b2) matched
`Normal_region/`'s RD names to Normal_BG and `Normal_region1/`'s to Normal_BG1 (suspected); on
that reading RD0068 is the hosted Normal_BG snapshot at z = 12.5 (153.20 GiB) and RD0073 is
Normal_BG1's unhosted z = 12.0 output, with no published size. Dots recommended asking the RSL
maintainers first (done, 2026-12-16 10:38 UTC, no reply yet) and keeping this probe as the
fallback; Peter chose to draft it now. §2, §3.1b and draft 13's record apply unchanged except as
follows.

- **Pages, in order:** `/info` once (advertised listing limit, as §3.1b); the two parent pages,
  `Data/Normal_region/RD0068/` then `Data/Normal_region1/RD0073/`; only after both, each folder
  nested directly under a parent read with one or two nested folders, in page order. A parent
  with more than two nested folders has its names recorded and none opened. A folder nested
  below a child is named, never opened. Nothing else under `Data/` is requested; the client
  refuses any page not on this list, and a child path must be validated on its parent page and
  sit exactly one level below it.
- **Per page:** as draft 13 records an RD page: listing state and coverage note, object count,
  nested folder names, unresolved size names (first 50) and count, blocking causes; plus the
  resolved size interval and the 20 largest objects (name and printed size). A parent page that
  is cut, inconsistent or ends at object headers stops that parent (`stopped`), and the other
  parent is still read.
- **Visible total:** per parent, its direct objects plus its opened children's objects, as an
  interval. It is exact only if the parent has no unresolved size, every nested folder on it was
  opened, and no child has a blocking cause; otherwise it is a lower bound (resolved sizes seen).
- **Comparison (diagnostic only):** for `RD0068/`, the visible total against the hosted z = 12.5
  size 153.20, widened by the print step (0.005) and 0.1 %, under GB and GiB: `within`, `below`
  or `above` for an exact total; `reaches`, `above` or `undetermined` for a lower bound. Printed
  object sizes are coarse ("2Gi" covers 1.5 to 2.5 GiB), so a large dump gives a wide interval.
  `RD0073/` gets no comparison. Neither result identifies a run, establishes gas contents or
  authorizes any read; the record says the correspondence is Dots' suspected one.
- **Stops:** a stage-wide stop under §2 (an HTTP error, a non-HTML answer, the ceiling, the
  request or time limit) ends the probe, keeping what was read: the parent being read is
  `interrupted`, a parent not reached `not_read`, a child not reached recorded as unread. Both
  parents are read before any child, so a stop at a child keeps both parents' names. Otherwise
  the probe ends `rule_stop` ("listing coverage unverified: probe is diagnostic only"), exit 1.
- **Limits:** at most 1 + 2 + 2 × 2 = 7 pages; ceiling 5,000,000 bytes (a full page at the
  advertised 10,000 rows is about 2.3 MB); 20 attempts, retries included; 10 minutes. Amendment
  3's 16 pages cost 123,734 bytes.
- **Output:** `inventory.json`, `inventory-log.json` and `SHA256SUMS` in the run folder (parsed
  rows only; no page saved, no object read), and a one-line summary per parent.
- **Code:** `experiments/stg04/probe_sdsc_parents.py` (SHA-256 53366a49…13c8) and
  `test_probe_sdsc_parents.py` (5f7ba872…f95a; 11 tests), reusing the reviewed `inventory.py`
  (9e2303c6…e23b) and `inventory_sdsc_web.py` (2dab75df…24a0, draft 13, accepted) unchanged.
  Tests: the run's own layout (exactly `/info`, both parents, both `halos/` children; names,
  counts, exact totals, RD0068 below the hosted size, no comparison for RD0073, no lower RD page);
  a child holding a 153.20 GiB dump (`within` under GiB); a folder below a child (named, not
  requested, lower bound); three nested folders under a parent (names only, none opened, the
  other parent's child still read); no nested folder now (three requests); a parent ending at
  object headers (that parent `stopped`, the other read, bytes small); HTTP 404 on a child (stage
  ends, both parents' names kept, the second child not requested); HTTP 404 on the first parent
  (`interrupted`, second `not_read`); the byte ceiling at a large child page (`cap_stop`, both
  parents read first); the allowlist; the production guard and limits.
- **Run, if approved:** on yixin, `python -m experiments.stg04.probe_sdsc_parents --out
  /srv/kinet-data/renaissance/stg04/a1-probe-parents`, once; Peter pushes the record on a
  `local/` branch.

### 3.2 A1b and the pre-A2 amendment (not yet frozen)

Region selection needs facts only the inventory and the parameter files give. If the amendment
needs parameter-file values (cosmology, box size, zoom extent, particle mass, output times), a
bounded step A1b reads only those text files (cap 50 MB) before the amendment is frozen. A1b has
its own reviewed allowlist of exact file IDs from A1, its own request, retry, time and
partial-result rules, and Peter's approval. No catalogue, particle or gas file is opened in A1b,
and nothing before the boxes are committed depends on particle or gas data.

The amendment, reviewed by Dots and frozen by commit before any catalogue is opened, must specify:
the run and the four output IDs, redshifts and roles (two precursor, two later); the eligible mass
interval and its boundary convention; the primary ranking that picks H; the matching pool and the
draw that picks C, with ties; the documented DM-only catalogue fields used, and a stop if they
cannot be shown to be DM-only; common effective resolution for both regions; how zoom cleanliness
and progenitor links are verified from permitted inputs only; the halo mass definition and h-factor convention; the resolved-particle cut; the clean-zoom cut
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
amendment also freezes the numeric adequacy tests of §5 that use gas values, including cadence,
resolution and comparability. It gives the exact file or byte-range identities, the mapping from
hierarchy entries to grids and files, the native field and unit checks, how range responses are
validated (and a stop if a range is ignored or misreported), and keeps the buffered read volume
apart from the analysis interior while keeping the evidence the boundary, tide and AMR checks
need. A3 then reads only the costed files and keeps only values inside the boxes. Each of A1b, A2
and A3 states its own allowed requests, retry, time and request limits, and partial-result rules.

## 4. The evidence contract

- A new manifest `experiments/stg04/assessments.json`, `schema_version` 1, with a top-level
  `candidates` array (as `gate.py` requires) holding one candidate `renaissance-normal-bg-pilot`,
  kind `target_simulation`, all eight keys, each with a state and nonempty evidence.
- States: `verified` only when the row's rule in §5 is met; `inadequate` only when the data
  demonstrably cannot meet the requirement; `not_verified` for everything else, including missing
  access, a cap or rule stop, an unvalidated method or an adequacy test not frozen in time.
- `gate.py` and `requirements.json` are checked against the hashes M18 pinned (gate
  `ffa899d6…0b0b`, requirements `47e4ab73…d22b`) and loaded unchanged; the manifest is passed
  explicitly; the result is saved separately as `experiments/stg04/gate-result.json`.
- The decision is `go` only if all eight rows are `verified`. The pilot can legitimately end
  `no_go`.

## 5. Row rules (evidence needed for `verified`)

1. **raw_fields_read:** finite native 3D samples read in both regions at all four epochs, with
   their array shapes; file IDs, byte scope, range offsets and a digest of each read file or each
   read range; snapshot identifiers from the files themselves.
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
5. **precursor_cadence:** two distinct, aligned, usable early frames before the endpoint, in the
   same mapped volume; output times read from the files; the early gap compared with flow
   crossing times on scales declared in the pre-A3 amendment, by a test frozen there.
6. **late_persistence_cadence:** M02 needs both enough elapsed time and adequate sampling of the
   same condensation's dynamics; there is no single M02 persistence time. Two distinct usable later
   frames in the same mapped volume are needed. Two later outputs about
   24 Myr apart cannot alone show continuity. `verified` only by a test frozen in the pre-A3
   amendment; otherwise `not_verified`.
7. **bound_core_resolution:** in both regions, actual gas cell masses and proper sizes, the
   refinement history, a Jeans-resolution test, relative kinetic and thermal support, and whether
   gas-only self-gravity can be computed; thresholds frozen in the pre-A3 amendment. M18's coarse
   1 pc threshold is not enough for `verified`.
8. **tracking_and_coverage:** tracer or particle ID semantics read from the files, cross-frame
   overlap, and retention through exchange or mergers, shown for both regions, or M05's validated
   gas-tracking fallback in their place; comparable effective resolution in both regions; and
   independently established core-forming and core-free coverage. Dark matter ancestry, a shared
   box or an untested fallback do not suffice. Expected `not_verified` from this pilot.

## 6. Kept for the later scoring plan

Predictor transfer to simulation units, outcome windows and independent core labels, the
Jeans-missed stratum, matched follow-up budgets, an independent holdout and performance
thresholds. Regions inspected in this pilot, and histories overlapping them, are excluded from that
holdout. No new sheet tuning follows.

## 7. Decisions

For Dots: whether the A1 contract (§2, §3.1) and its code and tests can be accepted, so that A1
can go to Peter alone; and whether §3.2, §3.3, §4 and §5 now hold what the later amendments and the
assessment need.

For Peter, after Dots: approval of A1 on yixin (or allowing the two hosts here), cap 50 MB. A1b,
A2 and A3 each need their own approval later.
