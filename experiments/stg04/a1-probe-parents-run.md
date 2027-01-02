# STG-04 A1 amendment 4 run sheet: probe of the two stopping SDSC pages, on yixin

**Approval.** Peter, 2026-12-17 10:52 UTC: "Authorize the probe". Dots accepted amendment 4 in
80c42f4 (plan and code at 4404550; acceptance recorded in the plan at 1c66b8e). Scope, plan §2,
§3.1b and §3.1d (`docs/drafts/stg04-data-read-plan.md`): HTTPS GET to `cloud.sdsc.edu` of
`/info` once, the two folder pages `/v1/AUTH_normanlab/Renaissance/Data/Normal_region/RD0068/`
and `.../Data/Normal_region1/RD0073/`, then, only after both, up to two folders nested directly
under each, as validated on its page. None is opened under a parent with more than two nested
folders, and nothing deeper is ever opened. At most seven logical pages including `/info`, 20
attempts including retries, 5,000,000 bytes read by the client in all, 600 seconds. No object
requested by name; no redirect followed. An unmarked HTML index object can still arrive within
the cap; no raw page is saved. Listing coverage stays unknown. The size check for RD0068 can
flag a gross discrepancy only: an overlapping interval (`within`) or a lower bound that
`reaches` the hosted size does not establish a match, and a small lower bound cannot rule out a
dump. Neither page can establish matched gas fields. One run. No retry, and no further read
follows from it.

**Code.** Commit `4404550`:

| File | SHA-256 |
|---|---|
| `experiments/stg04/inventory.py` | `9e2303c62139a82fd21dda22977ac2a08d923c43b032c099731d8ef7ae1de23b` |
| `experiments/stg04/inventory_sdsc_web.py` | `2dab75df9c9d4044d0832bf6651ed832564f8de97b4f964ecd389bccccdb24a0` |
| `experiments/stg04/test_inventory_sdsc_web.py` | `8d93d627762b1b0d9c003c0d53f89e5f3b339611c2b113fd96b6ec1c9b901fd9` |
| `experiments/stg04/probe_sdsc_parents.py` | `53366a49ff7f43bfd956e0e24f6587ceeb1d6ac5675e0dd48175aa33852c13c8` |
| `experiments/stg04/test_probe_sdsc_parents.py` | `5f7ba87256a0a546ef0f9f68c465d4ded3b99b4149d2322f339cff98e3bcf95a` |

## 1. Worktree and checks (offline)

From your renaissance checkout on yixin:

```bash
git fetch origin claude/s4-sheets
git worktree add --detach ../renaissance-stg04-probe 4404550
cd ../renaissance-stg04-probe
git rev-parse --short HEAD
sha256sum experiments/stg04/inventory.py experiments/stg04/inventory_sdsc_web.py experiments/stg04/test_inventory_sdsc_web.py experiments/stg04/probe_sdsc_parents.py experiments/stg04/test_probe_sdsc_parents.py
OPENBLAS_NUM_THREADS=1 ~/.venvs/renaissance/bin/python -m unittest discover -s experiments/stg04 -t .
```

Expected: `4404550`, the five hashes above, and `Ran 123 tests` then `OK` (about 5 minutes; the
tests use only local test servers). If anything differs, stop here.

## 2. Run once

```bash
OUT=/srv/kinet-data/renaissance/stg04/a1-probe-parents
test ! -e "$OUT" && mkdir -p "$OUT" && echo ready
date -u +%FT%TZ > "$OUT/../a1-probe-parents-start.txt"
~/.venvs/renaissance/bin/python -m experiments.stg04.probe_sdsc_parents --out "$OUT" > "$OUT/../a1-probe-parents-stdout.txt" 2>&1; echo "exit $?" >> "$OUT/../a1-probe-parents-stdout.txt"
date -u +%FT%TZ > "$OUT/../a1-probe-parents-end.txt"
cat "$OUT/../a1-probe-parents-stdout.txt"
(cd "$OUT" && sha256sum -c SHA256SUMS)
```

`test ! -e` must print `ready`; if it doesn't, stop. The run ends on its own within 10 minutes.
The printed line gives the state, reason, bytes and attempts, and for each parent its state,
reason, nested folder names, children read, visible total and, for RD0068, the size comparison.
A finished run is expected to end `rule_stop` with the reason "listing coverage unverified:
probe is diagnostic only" and `exit 1`; that is the intended result. A stop at the ceiling, an
HTTP error or a limit also ends `exit 1` and keeps what was read; read its reason. Any state is a
valid record. Whatever the result, don't run it again.

## 3. Return

The record holds folder and file names, printed sizes, size intervals, dates and the request log
only (no simulation data, no page content). Back in your main checkout:

```bash
git switch -c local/stg04-a1-probe-parents origin/claude/s4-sheets
mkdir -p experiments/stg04/a1-probe-parents-result
cp /srv/kinet-data/renaissance/stg04/a1-probe-parents/{inventory.json,inventory-log.json,SHA256SUMS} experiments/stg04/a1-probe-parents-result/
cat /srv/kinet-data/renaissance/stg04/a1-probe-parents-{start,end,stdout}.txt > experiments/stg04/a1-probe-parents-result/run.txt
du -h experiments/stg04/a1-probe-parents-result
git add experiments/stg04/a1-probe-parents-result
git commit -m "STG-04 A1 amendment 4: SDSC parent-page probe record from yixin"
git push -u origin local/stg04-a1-probe-parents
```

If `du` shows more than about 5 MB, push nothing and tell Duet the size. Then tell Duet the branch
is pushed; Duet checks the hashes and the record and, with your word, sends the result to Dots.
The worktree can be removed afterwards with `git worktree remove ../renaissance-stg04-probe`.
