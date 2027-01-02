# STG-04 A1 amendment 2 run sheet: diagnostic SDSC web listing of Normal_BG folders, on yixin

**Approval.** Peter, 2026-12-14 21:55 UTC: "Authorize the listing". Dots accepted amendment 2 in
f8d8608 (plan and code at cd9d727). Scope, plan §2 and §3.1b
(`docs/drafts/stg04-data-read-plan.md`): HTTPS GET to `cloud.sdsc.edu` of `/info` once and of
folder pages under `/v1/AUTH_normanlab/Renaissance/Data/` only; no object requested by name; no
redirect followed. 50,000,000 bytes read by the client (the only hard stop; the 40 MB threshold
only stops new RD pages from starting), at most 5,000 attempts, 30 s per attempt, 2 h for the
stage. An HTML object without object headers can still be received in full within that
allowance; no raw page is saved. Identification is diagnostic only. One run. No retry, and no
A1b, catalogue or gas read follows from it.

**Code.** Commit `cd9d727`:

| File | SHA-256 |
|---|---|
| `experiments/stg04/inventory.py` | `9e2303c62139a82fd21dda22977ac2a08d923c43b032c099731d8ef7ae1de23b` |
| `experiments/stg04/inventory_sdsc_web.py` | `d960a35a88593153661d600e940b682b2beb449336a4829320df734100ae40b8` |
| `experiments/stg04/test_inventory_sdsc_web.py` | `1888c896f914fd3f74f23c8c15cd2beaa2ad3d5955b580a788a34eee824e174b` |

## 1. Worktree and checks (offline)

From your renaissance checkout on yixin:

```bash
git fetch origin claude/s4-sheets
git worktree add --detach ../renaissance-stg04-web cd9d727
cd ../renaissance-stg04-web
git rev-parse --short HEAD
sha256sum experiments/stg04/inventory.py experiments/stg04/inventory_sdsc_web.py experiments/stg04/test_inventory_sdsc_web.py
OPENBLAS_NUM_THREADS=1 ~/.venvs/renaissance/bin/python -m unittest discover -s experiments/stg04 -t .
```

Expected: `cd9d727`, the three hashes above, and `Ran 102 tests` then `OK` (about 4 minutes; the
tests use only local test servers). If anything differs, stop here.

## 2. Run once

```bash
OUT=/srv/kinet-data/renaissance/stg04/a1-sdsc-web
test ! -e "$OUT" && mkdir -p "$OUT" && echo ready
date -u +%FT%TZ > "$OUT/../a1-sdsc-web-start.txt"
~/.venvs/renaissance/bin/python -m experiments.stg04.inventory_sdsc_web --out "$OUT" > "$OUT/../a1-sdsc-web-stdout.txt" 2>&1; echo "exit $?" >> "$OUT/../a1-sdsc-web-stdout.txt"
date -u +%FT%TZ > "$OUT/../a1-sdsc-web-end.txt"
cat "$OUT/../a1-sdsc-web-stdout.txt"
(cd "$OUT" && sha256sum -c SHA256SUMS)
```

`test ! -e` must print `ready`; if it doesn't, stop. The run ends on its own within 2 hours. The
printed line gives the state, reason, candidate folder, `complete_inventory`, bytes and attempts.
A finished diagnostic is expected to end `rule_stop` with the reason "listing coverage unverified:
identification is diagnostic only" and `exit 1`; that is the intended result. Any other state or
reason is still a valid record. Whatever the result, don't run it again.

## 3. Return

The record holds folder and file names, printed sizes, size intervals, dates and the request log
only (no simulation data, no page content). Back in your main checkout:

```bash
git switch -c local/stg04-a1-sdsc-web origin/claude/s4-sheets
mkdir -p experiments/stg04/a1-sdsc-web-result
cp /srv/kinet-data/renaissance/stg04/a1-sdsc-web/{inventory.json,inventory-log.json,SHA256SUMS} experiments/stg04/a1-sdsc-web-result/
cat /srv/kinet-data/renaissance/stg04/a1-sdsc-web-{start,end,stdout}.txt > experiments/stg04/a1-sdsc-web-result/run.txt
du -h experiments/stg04/a1-sdsc-web-result
git add experiments/stg04/a1-sdsc-web-result
git commit -m "STG-04 A1 amendment 2: SDSC web listing record from yixin"
git push -u origin local/stg04-a1-sdsc-web
```

If `du` shows more than about 20 MB, push nothing and tell Duet the size. Then tell Duet the branch
is pushed; Duet checks the hashes and the record and sends the result to Dots. The worktree can be
removed afterwards with `git worktree remove ../renaissance-stg04-web`.
