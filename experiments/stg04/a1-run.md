# STG-04 A1 run sheet: Normal_BG metadata inventory on yixin

**Approval.** Peter, 2026-12-14 11:13 UTC: "Authorize the listing". Dots accepted A1 in 61cd8f8
(client at fac0f6b). Scope: the Normal_BG metadata listing only, under plan §2 and §3.1
(`docs/drafts/stg04-data-read-plan.md`): 50,000,000 bytes read by the client, at most 5,000
attempts, 30 s per attempt, 2 h for the stage. One run. A1b, A2 and A3 are not approved.

**Code.** Commit `e2025d8` (the client is unchanged since fac0f6b):

| File | SHA-256 |
|---|---|
| `experiments/stg04/inventory.py` | `2a98e18050650af7bb113f87d1e260de94539d2fc30193d3827488f00c277a6e` |
| `experiments/stg04/test_inventory.py` | `f8f29d0efaad14b3dd8fbe075d979cb28d9c6594749714d9d432c254478f709d` |

## 1. Worktree and checks (offline)

From your renaissance checkout on yixin:

```bash
git fetch origin claude/s4-sheets
git worktree add --detach ../renaissance-stg04-a1 e2025d8
cd ../renaissance-stg04-a1
git rev-parse HEAD
sha256sum experiments/stg04/inventory.py experiments/stg04/test_inventory.py
OPENBLAS_NUM_THREADS=1 ~/.venvs/renaissance/bin/python -m unittest discover -s experiments/stg04 -t .
```

Expected: `e2025d8d57570734831c987b41c0f946a7f6199c`, the two hashes above, and `Ran 37 tests` then
`OK`. The tests use only a local test server. If anything differs, stop here.

## 2. Run once

```bash
OUT=/srv/kinet-data/renaissance/stg04/a1
test ! -e "$OUT" && mkdir -p "$OUT" && echo ready
date -u +%FT%TZ > "$OUT/../a1-start.txt"
~/.venvs/renaissance/bin/python -m experiments.stg04.inventory --out "$OUT" > "$OUT/../a1-stdout.txt" 2>&1; echo "exit $?" >> "$OUT/../a1-stdout.txt"
date -u +%FT%TZ > "$OUT/../a1-end.txt"
cat "$OUT/../a1-stdout.txt"
(cd "$OUT" && sha256sum -c SHA256SUMS)
```

`test ! -e` must print `ready` (a fresh directory); if it doesn't, stop. The run ends on its own
within 2 hours. The last line of the output gives the stop state and `complete_inventory`. Exit 1
only means the state was not `complete`. Whatever the state, don't run it again: the record of a
stopped run is still the result.

## 3. Return

The record holds file names, IDs, sizes and timestamps only (no simulation data). Back in your
main checkout:

```bash
git switch -c local/stg04-a1 origin/claude/s4-sheets
mkdir -p experiments/stg04/a1-result
cp /srv/kinet-data/renaissance/stg04/a1/{inventory.json,inventory-log.json,SHA256SUMS} experiments/stg04/a1-result/
cat /srv/kinet-data/renaissance/stg04/a1-{start,end,stdout}.txt > experiments/stg04/a1-result/run.txt
du -h experiments/stg04/a1-result
git add experiments/stg04/a1-result/inventory.json experiments/stg04/a1-result/inventory-log.json experiments/stg04/a1-result/SHA256SUMS experiments/stg04/a1-result/run.txt
git commit -m "STG-04 A1: Normal_BG metadata inventory from yixin"
git push -u origin local/stg04-a1
```

If `du` shows more than about 20 MB, push nothing and tell Duet the size. Then tell Duet the branch
is pushed; Duet checks the hashes and the record and sends the result to Dots. The worktree can be
removed afterwards with `git worktree remove ../renaissance-stg04-a1`.
