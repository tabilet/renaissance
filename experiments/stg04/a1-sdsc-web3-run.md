# STG-04 A1 amendment 3 run sheet: diagnostic SDSC web listing of both normal* folders, on yixin

**Approval.** Peter, 2026-12-15 01:06 UTC: "Authorize the listing". Dots accepted amendment 3 in
daab97f (plan and code at ba4e2fd; acceptance recorded in the plan at 097d893). Scope, plan §2,
§3.1b and §3.1c (`docs/drafts/stg04-data-read-plan.md`): HTTPS GET to `cloud.sdsc.edu` of
`/info` once and of folder pages under `/v1/AUTH_normanlab/Renaissance/Data/` only: the `Data/`
page, then for each of the one or two `normal*` folders (expected `Normal_region/` and
`Normal_region1/`) its page and its `RD####` pages. No object requested by name; no redirect
followed; `RarePeak/` and the `Void*` folders are not opened. 20,000,000 bytes per folder as a
page-start share; 50,000,000 bytes read by the client in all (the only hard stop), at most 5,000
attempts, 30 s per attempt, 2 h for the stage. An HTML object without object headers can still
be received in full within that allowance; no raw page is saved. Any size match is a proposed
mapping among visible rows only, reported beside the other folder's outcome. One run. No retry,
and no A1b, catalogue or gas read follows from it.

**Code.** Commit `ba4e2fd`:

| File | SHA-256 |
|---|---|
| `experiments/stg04/inventory.py` | `9e2303c62139a82fd21dda22977ac2a08d923c43b032c099731d8ef7ae1de23b` |
| `experiments/stg04/inventory_sdsc_web.py` | `00511082a8728dda2187e4bfaa03f9e98991db6a4b5b0b06f041bcf7040815b2` |
| `experiments/stg04/test_inventory_sdsc_web.py` | `3362f9753dc9cd708a21d033e2fc4a8e64177464f875aef1d35af530de9bbc2b` |

## 1. Worktree and checks (offline)

From your renaissance checkout on yixin:

```bash
git fetch origin claude/s4-sheets
git worktree add --detach ../renaissance-stg04-web3 ba4e2fd
cd ../renaissance-stg04-web3
git rev-parse --short HEAD
sha256sum experiments/stg04/inventory.py experiments/stg04/inventory_sdsc_web.py experiments/stg04/test_inventory_sdsc_web.py
OPENBLAS_NUM_THREADS=1 ~/.venvs/renaissance/bin/python -m unittest discover -s experiments/stg04 -t .
```

Expected: `ba4e2fd`, the three hashes above, and `Ran 110 tests` then `OK` (about 4 minutes; the
tests use only local test servers). If anything differs, stop here.

## 2. Run once

```bash
OUT=/srv/kinet-data/renaissance/stg04/a1-sdsc-web3
test ! -e "$OUT" && mkdir -p "$OUT" && echo ready
date -u +%FT%TZ > "$OUT/../a1-sdsc-web3-start.txt"
~/.venvs/renaissance/bin/python -m experiments.stg04.inventory_sdsc_web --out "$OUT" > "$OUT/../a1-sdsc-web3-stdout.txt" 2>&1; echo "exit $?" >> "$OUT/../a1-sdsc-web3-stdout.txt"
date -u +%FT%TZ > "$OUT/../a1-sdsc-web3-end.txt"
cat "$OUT/../a1-sdsc-web3-stdout.txt"
(cd "$OUT" && sha256sum -c SHA256SUMS)
```

`test ! -e` must print `ready`; if it doesn't, stop. The run ends on its own within 2 hours. The
printed line gives the state, reason, candidate folders, `complete_inventory`, bytes, attempts,
and for each folder its state, outcome, RD folder count and RD pages read. A finished run is
expected to end `rule_stop` with the reason "listing coverage unverified: identification is
diagnostic only" and `exit 1`; that is the intended result. A folder may end `stopped` (a cut or
unusable page, or its share spent) and the run still be complete. Any other state or reason is
still a valid record. Whatever the result, don't run it again.

## 3. Return

The record holds folder and file names, printed sizes, size intervals, dates and the request log
only (no simulation data, no page content). Back in your main checkout:

```bash
git switch -c local/stg04-a1-sdsc-web3 origin/claude/s4-sheets
mkdir -p experiments/stg04/a1-sdsc-web3-result
cp /srv/kinet-data/renaissance/stg04/a1-sdsc-web3/{inventory.json,inventory-log.json,SHA256SUMS} experiments/stg04/a1-sdsc-web3-result/
cat /srv/kinet-data/renaissance/stg04/a1-sdsc-web3-{start,end,stdout}.txt > experiments/stg04/a1-sdsc-web3-result/run.txt
du -h experiments/stg04/a1-sdsc-web3-result
git add experiments/stg04/a1-sdsc-web3-result
git commit -m "STG-04 A1 amendment 3: SDSC web listing record from yixin"
git push -u origin local/stg04-a1-sdsc-web3
```

If `du` shows more than about 20 MB, push nothing and tell Duet the size. Then tell Duet the branch
is pushed; Duet checks the hashes and the record and sends the result to Dots. The worktree can be
removed afterwards with `git worktree remove ../renaissance-stg04-web3`.
