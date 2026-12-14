# STG-04 A1 amendment 1 run sheet: Normal_BG metadata inventory from SDSC Cloud, on yixin

**Approval.** Not yet approved. Dots accepted amendment 1 in 712bd9d (plan and code at 1c45ed8).
This sheet is for use only after Peter authorizes the SDSC listing. Scope: metadata listing of the
SDSC Cloud `Renaissance` container under `Data/`, plan §2 and §3.1a
(`docs/drafts/stg04-data-read-plan.md`): 50,000,000 bytes read by the client (the only hard stop;
the 40 MB and 45 MB budgets only stop new listings from starting), at most 5,000 attempts, 30 s
per attempt, 2 h for the stage. No object is read. One run. A1b, A2 and A3 are not approved.

**Code.** Commit `1c45ed8`:

| File | SHA-256 |
|---|---|
| `experiments/stg04/inventory.py` | `2a98e18050650af7bb113f87d1e260de94539d2fc30193d3827488f00c277a6e` |
| `experiments/stg04/inventory_sdsc.py` | `070890d01e9a415da5da66420b1e59d5391a910672e2fd8ab498b5baacd64b06` |
| `experiments/stg04/test_inventory_sdsc.py` | `f0b115b10ef2faacca0ab661248f9731b446c29d83f546202d66615fd1ba58ff` |

## 1. Worktree and checks (offline)

From your renaissance checkout on yixin:

```bash
git fetch origin claude/s4-sheets
git worktree add --detach ../renaissance-stg04-sdsc 1c45ed8
cd ../renaissance-stg04-sdsc
git rev-parse --short HEAD
sha256sum experiments/stg04/inventory.py experiments/stg04/inventory_sdsc.py experiments/stg04/test_inventory_sdsc.py
OPENBLAS_NUM_THREADS=1 ~/.venvs/renaissance/bin/python -m unittest discover -s experiments/stg04 -t .
```

Expected: `1c45ed8`, the three hashes above, and `Ran 65 tests` then `OK`. The tests use only
local test servers. If anything differs, stop here.

## 2. Run once

```bash
OUT=/srv/kinet-data/renaissance/stg04/a1-sdsc
test ! -e "$OUT" && mkdir -p "$OUT" && echo ready
date -u +%FT%TZ > "$OUT/../a1-sdsc-start.txt"
~/.venvs/renaissance/bin/python -m experiments.stg04.inventory_sdsc --out "$OUT" > "$OUT/../a1-sdsc-stdout.txt" 2>&1; echo "exit $?" >> "$OUT/../a1-sdsc-stdout.txt"
date -u +%FT%TZ > "$OUT/../a1-sdsc-end.txt"
cat "$OUT/../a1-sdsc-stdout.txt"
(cd "$OUT" && sha256sum -c SHA256SUMS)
```

`test ! -e` must print `ready`; if it doesn't, stop. The run ends on its own within 2 hours. The
last line gives the stop state, the candidate folder and `complete_inventory`. Exit 1 only means
the state was not `complete`; a `rule_stop` (no Normal_BG match, or a budget) is a valid result.
Whatever the state, don't run it again.

## 3. Return

The record holds folder and file names, sizes, hashes and timestamps only (no simulation data).
Back in your main checkout:

```bash
git switch -c local/stg04-a1-sdsc origin/claude/s4-sheets
mkdir -p experiments/stg04/a1-sdsc-result
cp /srv/kinet-data/renaissance/stg04/a1-sdsc/{inventory.json,inventory-log.json,SHA256SUMS} experiments/stg04/a1-sdsc-result/
cat /srv/kinet-data/renaissance/stg04/a1-sdsc-{start,end,stdout}.txt > experiments/stg04/a1-sdsc-result/run.txt
du -h experiments/stg04/a1-sdsc-result
git add experiments/stg04/a1-sdsc-result
git commit -m "STG-04 A1 amendment 1: SDSC metadata inventory from yixin"
git push -u origin local/stg04-a1-sdsc
```

If `du` shows more than about 20 MB, push nothing and tell Duet the size. Then tell Duet the branch
is pushed; Duet checks the hashes and the record and sends the result to Dots. The worktree can be
removed afterwards with `git worktree remove ../renaissance-stg04-sdsc`.
