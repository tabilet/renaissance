# Retired milestone S05 - Run an accreting metal-free stellar model

**Milestone.** S05
**Outcome.** completed
**Retired.** 2026-11-23
**Source status.** tabilet/memory-bank/status-S05.md
**Source specification.** tabilet/memory-bank/stellar-milestones.md#s05---run-an-accreting-metal-free-stellar-model
**Evidence.** 291b8b5540ebf249465fec9c7f757959f106b359
**Worktree.** clean
**Review.** passed
**Review iterations.** 3
**Verification.** Full regression on 2026-11-23: 15 suites, 184 tests pass (Python 3.14.4, NumPy 2.3.5, SciPy 1.18.1). `python3 -B -m unittest discover -s experiments/s05`: 17 pass. `validate.py` and `receipt.py` pass on the saved baseline; the exporter reproduces it byte for byte; `encheck.py` reproduces the recorded figures.
**Consolidated into.** [S05 report](../../../docs/s05-stellar-engine.md), [S05 README](../../../experiments/s05/README.md), [lessons](../../memory-bank/lessons.md), [tech stack](../../memory-bank/tech-stack.md), [open findings FND-02 and FND-03](../../memory-bank/milestone.md#open-review-findings), [stages](../../stages.md)

## Milestone specification

````markdown
## S05 - Run an accreting metal-free stellar model

**Depends on:** S01 reference targets. This milestone produces the first independently run stellar model and its diagnostic output; no literature trace or fitted radius curve can satisfy it.

**Setup.** Pin the solver, compiler/runtime and actual tables or reaction network, with run inputs and initial model saved. Record metal-free isotope composition, the seed mass and entropy profile or their stated departures from the reference, and how the mass, enthalpy and radiation pass the accretion boundary. Establish which output corresponds to the hydrostatic core radius and which, if available, is the precursor photosphere. Treat a different seed or cold disk boundary as a pilot, not as a matched spherical reference.

**Deliverable and gate.** Produce a reproducible growing-star run with time, accreted mass, core radius, intrinsic luminosity, signed gravothermal and nuclear contributions, and escaping shock power kept separate. Output nuclear-only net H-1 destruction and abundances in a declared central enclosed-mass region; abundance differences that include mixing or fresh fuel are insufficient. Verify basic mass, luminosity and fuel bookkeeping. A working solver or a converter with synthetic data is a prerequisite, not a passed S05 stellar run. Record inaccessible diagnostics, nonconvergence or domain exits explicitly.
````

## Status record

````markdown
# Status S05 - Run an accreting metal-free stellar model

State of each S05 milestone item. Update as items complete. See
[`milestone.md`](milestone.md) for milestone definitions and for the status ID
pattern that names this file.

Status markers:

| Symbol | Suggested Status | Interpretation |
|---|---|---|
| `[ ]` | Pending | Item is actionable when its dependencies pass. |
| `[+]` | Completed | Item finished or done. |
| `[~]` | In Progress | Item is the one general row currently being worked. |
| `[!]` | Blocked | A current unresolved blocker still prevents progress. |
| `[X]` | Cancelled | The approved item was withdrawn; any later replacement needs fresh planning. Cancellation does not prove delivery. |
| `[-]` | Closed Historical | A consumed failed attempt or superseded row retained for audit; it is never retried and does not block its accepted successor. |

Write markers with backticks, exactly as in the table above: `` `[ ]` ``, not
`[ ]`. If you use the API runner, use a current version: it rejects malformed
task markers with exit `11`, including `| Item | [ ] | Notes |`. Older runners
could silently ignore them. Check the separately installed runner as well as
the row syntax when that runner is part of your workflow.

Across the active ledger, zero or one general row may be `[~]`. Resume it before
selecting another row. An operational launcher additionally requires its exact
authorized operation row to be `[~]` before invocation; the marker records the
selected operation but does not grant missing external-mutation authority.

Read this milestone's optional `AUTHORIZATION_REQUIREMENTS` in
[`milestone.md`](milestone.md#authorization-requirements); do not duplicate its
declaration here. Check protected actions against the current human-approved
request and effective grants before acting. Notes may record a grant ID,
performed-action evidence, or a missing-authority blocker; they never prove
approval. Required unperformed actions prevent closure. No new task marker is
introduced, and absent authorization metadata grants no additional authority.

Repairs under human-approved `CORRECTIVE_PLANNING: auto` suspend and resume an
in-progress row as [standing corrective planning](milestone.md#standing-corrective-planning)
describes. Preserve review counts and frozen history.

Each table row is a commit unit: after changing its state, verify the change,
update the memory bank/docs, and make a scoped `git commit` before starting the
next row, except the scoped repair suspension bookkeeping above. A `[-]` row's
notes must record the consumed attempt or supersession
and identify its accepted successor. If two rows are inseparable, redefine them
as one row before starting rather than closing several rows in one commit.
During a goal run, the resolved `COMMIT_POLICY` governs instead; `none` means
no commits even when a requirement or grant mentions `git.commit`.

For substantial discoveries, use [milestone families](milestone.md#milestone-families).
Link required amendments and deferred options here; keep their work in their own files.

Keep this file a current-state record, not a log. Replace a superseded checkpoint
instead of appending dated narrative, and link per-attempt detail in evidence
files. A row whose acceptance depends on a class R check, or on an explicit
grant budget, records its attempt count here under the
[verification-attempt gate](milestone.md#verification-attempt-gate). A class O
gate under the [test policy](test-policy.md) records the command, the source
revision or saved diff hash (and artifact identity when one is qualified), PASS
or FAIL, the elapsed wall-clock time and one log link; a reused result says its
inputs are unchanged and keeps its original time. A row's
focused verification is recorded the same way, and says so when its result came
from the toolchain's cache. A row that fixes a carried review finding says "fixes FND-nn" in its
notes (see [Open review findings](milestone.md#open-review-findings)).

For interactive Goal/Next, persist [required gate recovery](milestone.md#required-gate-recovery)
state beside review counters, before dispatch, using this checkpoint shape
(replace placeholders; keep one entry per gate/key/waiter, not a dated log):

```text
Review iterations: <consumed>/<effective limit>; approval: <source>
REVIEW_MAX_GATE_ITERATIONS: <effective positive integer; default 3>; approval: <source>
Gate: <milestone + command + cwd + variant + required scope>
Gate keys: <package-qualified test or stable failure ID>: charged <n>, remaining <n>
Gate runs: <per run: failing keys and their signatures>
Gate chain: <distinct signatures since last clean pass>; ceiling: <effective limit; default 3>
Gate chain approval: <source for any explicit extension; preserve seen keys>
Gate assessment: <read-only reviewer findings and proposed correction; none charged>
Gate recovery proposal: <diagnosis/evidence, exact edits, usage, proposed limits/remaining attempts, risks/permissions>
Gate recovery approval: <pending question or actual human approval source and old/new limits>
Gate attempt: <ID>; state: <started|PASS|FAIL|interrupted>; known key: <key or unknown>
Gate inputs/evidence: <full HEAD + saved diff/hash, result log, elapsed time>
Diagnostics: <finding/key>: <0..2 since the last charged attempt>; none charge an attempt
Waiter: <stable file/symbol identity>; original T: <value>; current: <value>
Waiter doublings: <0..3>; ceiling: <8T or stricter approved value>
Waiter prior evidence: <recovered active/retired status links and stable identity/aliases>
Waiter maintained reference: <entry in tech-stack.md Test waiter ceiling references>
Waiter evidence: <measured completion, independent assessment, approval source>
Waiter exact edits: <old -> new per charged attempt; whole-review brief link>
Updated expectations: <test/fixture; cited spec or repair line; whole-review brief link>
Runner timeout: <old -> new, once per gate; progress evidence; hard limit>
```

A clean complete gate pass resets gate keys and chain state, never waiter
ceilings or original values. Preserve evidence and interrupted reservations;
compaction, resume and repairs never reset counters. Every resume summary shows
this state beside review counters. Exhaustion leaves affected work `[!]` pending
a concrete recovery proposal and renewed human approval; retain the active,
incomplete goal and resume its checkpoint after approval, preserving usage.
Routine focused checks and Python API paths
do not acquire these interactive counters.

After the milestone's review, consolidation, and downstream reconciliation
pass, follow [the retirement procedure](milestone.md#long-term-memory-and-retirement).
Preserve this complete document and the full milestone specification in its
retired record; earlier rows, notes, and original path context must survive.
Retirement follows the governing commit policy and never changes the task
markers or permits reuse of this milestone ID.

**Disposition:** Completed as a declared pilot; review passed. MESA r26.04.1 Z = 0 pure H + He accreting baseline (`1 → 100 Msun`), same-host and cross-machine replays, normalized export validation (commit `88d918b`), and post-hoc mesh/timestep sensitivity checks are complete; bulky outputs live outside Git under `~/mesa-runs/s05/`. S06 scope is unchanged and may now be specified for work through an approved proposal; S02–S04 remain unstarted. A D-on (`h2 = he3 = 3e-5`) companion variant is not an S05 requirement and is deferred to S06/S02.

| Item | State | Evidence |
|---|---|---|
| Check viable stellar code and test a real calculation | `[+]` | Pinned public GENEC source built and completed solar and zero-metallicity fixed-mass controls. Explicitly not used as a proxy for an accreting protostar. |
| Check MESA path to a growing calculation | `[+]` | MESA r26.04.1 + MESASDK `x86_64-linux-26.6.1` built on local Linux (N100) and `yixin`; shipped `accreted_material_j` smoke test passed (`20.0 → 25.00 Msun`, 452 models, 0 retries). |
| Define and exercise output/provenance checks | `[+]` | Separate luminosity terms, fixed-`0.1 Msun` central H-1 nuclear/transport accounting, native artifact hashes; synthetic unit tests pass 14/14 at commit `88d918b`. |
| Deliver and independently replay a qualifying accreting run | `[+]` | Baseline (`~/mesa-runs/s05/pop3_baseline_cox`: pure H+He `X=0.753, Y=0.247, Z=0`, `MLT_option='Cox'`, `alpha=2.0`, `pp_and_cno_extras.net`, `1 Msun` pre-MS seed, `Mdot=1.1025e-3 Msun/yr`, `OMP_NUM_THREADS=2`) ran cleanly to the declared `100 Msun` cap (`5,554` models, `7` retries; swelling `31.13 Rsun @ 8.60 Msun`, `CNO>pp @ 41.50 Msun`, `L_nuc/L_intr = 0.5/0.9/1.0 @ 42.22/42.77/43.08 Msun`, post-KH `R_min = 3.395 Rsun @ 58.74 Msun`). Same-host replay (`pop3_replay_cox`) matched all 5 native SHA-256 digests; cross-machine `yixin` replay (`yixin/yx_baseline`) matched `seed_1msun.mod`, `checkpoint_16msun.mod`, `final_baseline.mod`, `s05_export.dat`, and `LOGS/history.data` from line 4 onward (line 3 is run date). Export (`~/mesa-runs/s05/saved-baseline/`) passed `validate.py` and `receipt.py` at commit `88d918b` (`119` snapshots). Post-hoc sensitivity checks (`yixin/yx_meshonly`, `yx_dtcap10`, `yx_dtcap5`; not frozen in advance, not convergence proofs) and preserved failed/stopped runs (`pop3_accretion` TDC stall, `pop3_refined_cox` factor-2 `dt` collapse, `yixin/yx_timeonly`) are documented in [docs/s05-stellar-engine.md](../../docs/s05-stellar-engine.md). `validate.py`'s intrinsic-power and central-H-1 checks pass by construction; the diagnostics-only replay `yixin/yx_energy` (byte-identical native outputs) adds independent evidence: MESA's energy error is at most `3.3e-5` of `L dt` in any step, and central H-1 change equals the nuclear plus mixing terms to `6.4e-10 Msun`. |

## Review

Review iterations: 3/10; approval: Peter requested the deep review and closure preparation on 2026-11-23. Executor review in a separate pass; no independent reviewer was used. Base: the parent of `25d5601` (first S05 commit); iteration 1 reviewed the whole S05 implementation at `79ca83f`: `validate.py`, `receipt.py`, their tests, the GENEC smoke script and its test, the report, and (outside Git) the MESA source and exporter. The contents of the stored GENEC zip were checked only by its test. Start and end times were not recorded.

- **Iteration 1 (blocking, fixed):** the gate line "Verify basic mass, luminosity and fuel bookkeeping" rested on two validator checks that pass by construction. Fixed by the `yx_energy` replay and the disclosure in the report (evidence committed in `79ca83f`).
- **Iteration 1 (P2, fixed):** the run inputs, exporter and analysis scripts existed only outside Git. Added under `experiments/s05/mesa/`, with exporter tests and four deliberate-breakage controls that each fail.
- **Iteration 1 (P2, carried):** `L_shock_lsun` placeholder, as FND-02; schema cannot carry the independent closure evidence, as FND-03.
- **Iteration 1 (Lower, disclosed in the report):** two provenance hash names cover less than they suggest; the exporter clamps negative abundance noise and has a no-op normalization branch; `POWER_RTOL` is 2%.
- **Iteration 2** (the review changes only; reviewed as uncommitted work on `79ca83f`)**:** one P2, fixed: some figures in the report came from one-off commands, so `encheck.py` now prints them all. Two Lower record errors, fixed: the review base commit above, and this note's outcome had been written before the pass.
- **Iteration 3** (the iteration 2 fixes)**:** no finding.

Checks: `python3 -B -m unittest discover -s experiments/s05`: 17 tests pass. Full regression on 2026-11-23 at `cf9320f`, Python 3.14.4 with NumPy 2.3.5 and SciPy 1.18.1 (`~/.venvs/renaissance`): 15 suites, 184 tests, all pass, 38 s. An earlier run on the system Python failed only where SciPy was missing. `encheck.py` reproduces the recorded energy, central H-1 and energy-per-hydrogen figures. The exporter reproduces the saved `normalized-output.json` byte for byte. `validate.py` and `receipt.py` pass on it.

Peter approved closing and retiring S05 on 2026-11-23, after the full regression.

[Bring-up report and next steps](../../docs/s05-stellar-engine.md).
````
