# S4: closing S4-01 to S4-04

Implements the accepted readiness plan, [`docs/drafts/s4-readiness-plan.md`](../../docs/drafts/s4-readiness-plan.md)
(draft 4, frozen in `plan-freeze.json`), with pre-run amendment 1
([`docs/drafts/s4-amendment-1.md`](../../docs/drafts/s4-amendment-1.md): raw-score ranking across
scenes, the revised sphere-control ranking and the divergence label), accepted by Dots
(080eafa) and approved by Peter on 2026-12-12. The fits and checks run on development scenes; the new 54-scene holdout was
drawn, frozen and scored once on 2026-12-13 (see Holdout below). The archived M10 and M11 files are
untouched. S4-01 to S4-04 were closed on 2026-12-14 after Dots' review.

## Modules

| File | Plan | What it does |
|---|---|---|
| `archive.py` | §2.1, §2.2 | Archive hashes, and a fresh rerun of the M10 evaluation and M11 comparison against the archive within `tolerances.json` |
| `m11_budget.py` | S4-04 | Outcome-blind M11 budget comparison: opaque IDs, ranking on early fields only, exact tie bounds and the hypergeometric distribution. Output: `m11-budget.json` |
| `m11_density.py` | §4.2 | M11's velocity-free arm: the chain and sheet presence from the density-only pipeline with S4-01 parent rules and no flux, the sheet e-fold recomputed per case. Output: `m11-density-arm.json` |
| `masked.py` | S4-02 | Validity masks, masked smoothing and derivatives (W ≥ 0.90), 8-corner sampling, complete-face flux and the three-state verdict |
| `tracks.py` | S4-01 | Exact, order-invariant track assignment with ties marked ambiguous; parent links at every epoch and boundary factors 0.85, 1, 1.15 |
| `flow.py` | S4-01, S4-02 | The revised flow detector on those operators (end-to-end comparison only) |
| `pipeline.py` | §4.1 | Shared velocity-free stages (proposals, deduplication, tracking, eligibility, features, frozen list) and R5's velocity block |
| `scoring.py` | §6.2, §6.3 | One global budget, exact tie bounds with fresh matching, the within-kind paired bootstrap, subset tests with Holm, verdict rows |
| `methods.py` | §4.1, §4.2, §6.2 | Development seed spaces, scene records, the development fit of R2 to R5 (R2 from the first epoch alone), controls R0, R1 (revised ranking) and flow, identity and invariance checks, guaranteed and possible identities under cutoff ties |
| `diagnostics.py` | §5.2 | Zero velocity, shuffle, rotation and divergence removal (an approximate cell-centred projection; the divergence of the returned cell field is reported) |
| `calibrate.py` | §5.1 | Command line for the fit, sigma, calibration, precision, diagnostics and summary; attempts bound to their configuration |
| `holdout.py` | §5.3, §6 | The new holdout: seed draw, protocol file, and scoring once (primary verdict, subsets, §6.2 rung report, sensitivity grid, §5.2 diagnostics, checks) |

Interpretations made while implementing are written at the top of `pipeline.py`, `methods.py` and
`diagnostics.py` for Dots' code review.

## Environment

The pinned environment is in `env-lock.json`: Python 3.13, NumPy 2.3.5, SciPy 1.17.0 from PyPI,
one BLAS thread per process. `calibrate.py` sets the thread variables itself if they are unset.

```sh
python3 -m venv ~/s4env
~/s4env/bin/python -m pip install numpy==2.3.5 scipy==1.17.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
```

## Tests

From the repository root:

```sh
~/s4env/bin/python -m unittest experiments.s4.test_archive experiments.s4.test_m11_budget \
  experiments.s4.test_masked experiments.s4.test_tracks experiments.s4.test_flow \
  experiments.s4.test_pipeline experiments.s4.test_scoring experiments.s4.test_methods \
  experiments.s4.test_diagnostics experiments.s4.test_calibrate experiments.s4.test_m11_density \
  experiments.s4.test_holdout
S4_REPRODUCE=1 ~/s4env/bin/python -m unittest experiments.s4.test_archive   # §2.2, about a minute
S4_SLOW=1 ~/s4env/bin/python -m unittest experiments.s4.test_flow           # every scene kind
```

## Development seeds

`seed = base + set × 10,000 + kind index × 1,000 + j`, with bases 100,000,000 (tuning),
200,000,000 (calibration), 300,000,000 (precision) and 400,000,000 (sigma). These cannot meet the
archived development seeds (7100 to 7108) or the archived holdout seeds (above 1,000,000,000);
`test_methods` checks this. A set of 108 scenes contains the 54-scene set with the same index.

## Development results (committed in `dev/`)

- `dev/fit.json`: the frozen development fit (54 tuning scenes). Its SHA-256 digest names the
  record cache and is written into every calibration and precision row.
- `dev/dev-report.json`: the fit report, the exact R4/R5 identity check, R4 invariance under
  random, NaN and infinite velocity, and every rung at the development budget.
- `dev/sigma-54.json`: the null noise SD, fixed on the sigma set so that about 10% of R4's
  selections change between the two noisy copies.
- `dev/diagnostics-dev.json`: §5.2 diagnostics on the tuning scenes (in-sample, not a result).

`m11-density-arm.json` (beside this README) is the M11 velocity-free arm, made from `dev/fit.json`.

## Calibration and precision (§5.1)

Each run is an attempt bound to its configuration: the code digest, the fit, the size, the
budget, sigma and the sigma file, the draws, the seed space, the interval method and the limits.
A changed configuration starts a new directory under `<out>/attempts/` and never appends to an old
one; old attempts stay. A resume reuses only an identical configuration, cuts a half-written last
line, and refuses duplicate rows. `summarize` reads only the attempt that matches the current fit,
code and sigma file and needs every index 0 to N−1. The commands refuse to run when Python is not
3.13 or NumPy and SciPy differ from the lock (`--allow-env-mismatch` overrides and is recorded).

On yixin, from a clean checkout of the reviewed commit:

```sh
git clone <repo> ~/renaissance-s4 && cd ~/renaissance-s4 && git checkout <commit>
git status --short                      # must print nothing
~/s4env/bin/python -c "import sys, numpy, scipy; print(sys.version, numpy.__version__, scipy.__version__)"
# expect 3.13.x, 2.3.5, 1.17.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
~/s4env/bin/python -m unittest experiments.s4.test_calibrate experiments.s4.test_scoring
OUT=~/s4-calibration-$(git rev-parse --short HEAD)    # a fresh directory for this commit
mkdir "$OUT" && cp experiments/s4/dev/fit.json experiments/s4/dev/sigma-54.json "$OUT"/
W=16    # at most the free cores, and at most free memory / 1 GB
~/s4env/bin/python -m experiments.s4.calibrate calibrate --out-dir "$OUT" --size 54 --draws 2000 --workers $W
~/s4env/bin/python -m experiments.s4.calibrate precision --out-dir "$OUT" --size 54 --draws 2000 --workers $W
~/s4env/bin/python -m experiments.s4.calibrate summarize --out-dir "$OUT" --size 54 --draws 2000
```

If a run stops, the same command in the same directory resumes it; reuse that directory only for
an identical resume. One calibration replicate or precision set costs about one CPU-minute (54
scenes processed, then 2,000 bootstrap draws), so 1,000 replicates and 200 sets are about 20
CPU-hours in all. `summarize` writes `summary-54.json`, appends it to `summaries.jsonl`, and states
the next step: the holdout size, a repeat at 108 scenes (`sigma`, `calibrate` and `precision` with
`--size 108`), or benchmark only. A failed calibration is revised on development scenes and rerun,
and every attempt stays recorded.

The 54-scene run at d5da4eb passed (yixin, e6019c7). Its summary is kept byte for byte in
`dev/summary-54-d5da4eb.json` (SHA-256 2c665b05…f26), because a later source change alters the
code digest that `summarize` matches attempts by. Dots accepted step 6 in 9425c12: 54 scenes,
budget 50.

## Holdout (§5.3, §6)

Nothing below has been run on holdout seeds. Each step waits for Peter.

Accepted by Dots in a6a66bf (2026-12-13): code digest
`dd4d0fadfeb62bcf7a2603b77abf49f97b73c3feb9fe2bf79750b36b8563cd24` (2547c73). The calibrated
digest of d5da4eb stays recorded separately. Run each step only on Peter's word, from one
designated checkout on yixin:

```sh
# 0. The designated checkout and its environment
cd ~/renaissance-s4 && git fetch origin claude/s4-readiness-plan
git checkout --detach origin/claude/s4-readiness-plan && git status --short   # must print nothing
P=~/s4env/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
$P -c "from experiments.s4 import calibrate as c; print(c.code_digest())"
#   must print dd4d0fadfeb62bcf7a2603b77abf49f97b73c3feb9fe2bf79750b36b8563cd24
$P -m unittest experiments.s4.test_holdout experiments.s4.test_scoring experiments.s4.test_calibrate
git switch -c s4-holdout          # local branch for the three commits below

# 1. Draw once, then record the seed file's hash at once (plan §5.3 step 1)
D=~/s4-holdout                    # outside the repository; the seed file stays here until scoring
$P -m experiments.s4.holdout draw --out-dir $D      # prints the SHA-256
H=$(sha256sum $D/holdout-seeds.json | cut -c1-64)   # must equal the printed hash
echo "$(date -u +%FT%TZ) holdout-seeds.json sha256 $H" >> experiments/s4/holdout-seed-hash.txt
git add experiments/s4/holdout-seed-hash.txt && git commit -m "Record the S4 holdout seed-file hash"
git push origin HEAD:claude/s4-readiness-plan

# 2. Freeze the protocol (counts truth objects with the archived M10 code only)
$P -m experiments.s4.holdout protocol --seeds $D/holdout-seeds.json --out experiments/s4/holdout-protocol.json \
   --reviewed-digest dd4d0fadfeb62bcf7a2603b77abf49f97b73c3feb9fe2bf79750b36b8563cd24
PH=$(sha256sum experiments/s4/holdout-protocol.json | cut -c1-64)
git add experiments/s4/holdout-protocol.json && git commit -m "Freeze the S4 holdout protocol (sha256 $PH)"
git push origin HEAD:claude/s4-readiness-plan

# 3. Score once (writes experiments/s4/holdout-runs/<first 16 hex digits of the protocol hash>/)
$P -m experiments.s4.holdout score --protocol experiments/s4/holdout-protocol.json \
   --seeds $D/holdout-seeds.json --workers 7
#   if it stops, the same command in the same checkout resumes it

# 4. Publish the result with the seed file and the log
R=experiments/s4/holdout-runs/${PH:0:16}
cp $D/holdout-seeds.json $R/
git add $R/holdout-result.json $R/starts.jsonl $R/binding.json $R/holdout-seeds.json \
        $R/reproduction/reproduction-report.json
git commit -m "S4 holdout result" && git push origin HEAD:claude/s4-readiness-plan
```

`score` refuses unless the protocol is a holdout protocol, committed and unchanged; the seed file
is holdout seeds in the reserved range; the code digest equals both the protocol's and the reviewed
driver's; `dev/fit.json`, `dev/standard-alt-scales.json` and the seed file match it; and the live
environment matches the protocol's saved lock, Python, numpy, scipy and the three thread settings.
All of that is checked before any scene is generated. The thread settings are read as they were at launch, before NumPy or `calibrate.py` (which fills in missing values) is imported, so start scoring with `python -m experiments.s4.holdout`. Only one scoring process may run per protocol: `score` takes a nonblocking lock (`<directory>.lock`) before checking for a completed result and holds it until the result is published by an atomic link, so a second launch stops at once and an interrupted run can resume; a failed Git history query is a refusal. Run the real score from one designated checkout (on yixin), since Git history covers only the refs present there. The scoring directory is fixed by the
protocol's hash and bound to it (`binding.json`): its start log, its cache (`records-<hash>/`) and
any resume belong to that protocol and draw count. It refuses when a result for that protocol
exists there or is committed on any branch. A stopped run resumes from its cached scene records;
every start is logged in `starts.jsonl`; the result is written once. The §2.2 reproduction runs
in a fresh staging directory and is promoted to `reproduction/` only with its report; an
interrupted attempt is moved aside as `reproduction-incomplete-*`, never reused. Scoring also runs
the identity check and the R4 velocity-invariance check on every holdout scene.

The primary interval uses 10,000 draws (seed 5201). The same paired resamples serve the
sensitivity grid (frame at rest, true drift frame, boundary factors 0.85 and 1.15, the alternative
scale set 0.06, 0.095, 0.15), each with the full verdict order and read as descriptive unless its
row is 3 or 4, and the §5.2 diagnostics. Each diagnostic (zero, approximate projection, shuffle,
rotation) is reported pooled and for each subset and its complement, from the pooled selections,
with repeats averaged inside each draw; its fraction of the observed gain is undefined where the
observed tie interval of that group does not lie above zero. Amplification by the approximate
projection (a returned-cell divergence ratio above one) is flagged. The alternative scale set
needs its own stage-2 standardization, fitted on the development tuning scenes:
`$P -m experiments.s4.holdout alt-standard --out experiments/s4/dev/standard-alt-scales.json`.

Per rung, the result gives found objects, gains and losses with identities, follow-ups yielding no
additional matched truth object (spend minus found; includes duplicate-suppressed selections), the
evaluator's false positives after the duplicate rule (as in development F1), unassessable
candidates by category (marked inapplicable where a category cannot arise, as for the spheres),
R5's flagged candidates and the follow-ups needed to reach R4's recovery.

`--dry-run` runs `protocol` and `score` on one development seed set only (precision set 0 by
default), into a directory of your choice outside `holdout-runs`, without the git checks and with
`--draws` if given. It refuses a holdout protocol or seed file, and the holdout score refuses a
dry-run protocol or seed file. Its output is labelled a development dry run. Only a dry run may
pass `--allow-env-mismatch`.

## Continuity check (plan §5.4)

`continuity.py` reruns the archived 27-scene M10 holdout with the revised code, with the archived seeds and
detector settings and the frozen fit, nothing retuned. It is a continuity check, separate from archive
reproduction (`archive.py`) and from the 54-scene holdout. It reports revised flow against archived flow per
scene, rungs R0 to R5 and flow at the §6.2 budget for 27 scenes, each archived true link traced by epoch and
boundary factor, extra links, and the identity and R4 invariance checks.

```sh
python -m experiments.s4.continuity --out experiments/s4/continuity/continuity-result.json --workers 4
```
