# Status M17 - Bridge the bound envelope to a hydrostatic seed

State of each M17 milestone item. Update as items complete. See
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

**Disposition:** Planned 2026-11-26 on Peter's approval of the B1–B3 plan (decisions: full endpoint to the hydrostatic seed; analytic opacity fits). Not started; execution needs a separate request.

Solver runs are class R; attempts are counted here. Proposed limit, frozen in row 1: 12 runs, at most three attempts per stage. Hosts: this machine, or `yixin` with at most three runs at two threads, `nice`, no other change; outputs under 2 GB (its disk is at 95%).

| Item | State | Evidence |
|---|---|---|
| Freeze the plan: physics, starting profiles, known-answer tests and tolerances, comparison windows, B1–B3 rules, resolutions, sink radius, deadlines, run budget; map each acceptance line to a check | `[+]` | 2026-11-26. [plan.json](../../experiments/m17/plan.json) frozen before any M17 code or run; [README](../../experiments/m17/README.md) gives the choices. Executor numbers, not reviewed by Peter: N = 256/512/1,024 log-mass grid; M14 `support` unchanged with a sonic core boundary and `min_core_radius` 0; sink 10 AU; B3 tolerance 20% between 512 and 1,024; six phase 1 runs (three resolutions, Bonnor–Ebert-like, CIA Rosseland ×0.1 and ×10) and four phase 2 runs, 12-run budget with 2 spare. Rotation exerts no force, so the rotation bracket (v_edge 0, 1, 4 km/s) is post-processing of every run, not a separate run. Verification: JSON parses; link check 0 problems. |
| EOS and analytic opacity module, with tests (Saha and dissociation limits, each opacity term against its cited formula, adiabatic-index limits) | `[+]` | 2026-11-26: `eos.py`, `opacity.py` and 33 tests pass (`unittest discover -s experiments/m17`, 1.4 s). Every citation checked from full text: Ripamonti & Abel (2004) Eq. 36, 400–7,000 K; Lee & Kim (2004) Eq. 14, Table 1; John (1988) Eqs. 3–6, Tables 2–3 (from the scan Peter supplied after ADS failed for automated requests). Findings: John's Table 1 bound-free entries are 10× his Eqs. 3–4 (the equations are used; they match his text and the Saha constant), and his Eq. 6 misses his Table 1 by up to 1.2% against a claimed 1%. H₂ Rayleigh (Dalgarno & Williams 1962) left out: not retrieved. Validity flag rule (1% share, optical depth ≥ 0.01) set before any run; see README. `experiments/m17` added to the regression loop in tech-stack now (the plan said row 3), since its tests exist; full regression 19 directories OK in 46 s. |
| Coupled Lagrangian code with known-answer tests (polytropes, Bonnor–Ebert, Larson–Penston, diffusion, energy ledger, chemistry consistency with M12 and M14) | `[+]` | 2026-11-26. `collapse.py` (coupled Lagrangian hydro, chemistry, gray FLD radiation, sink, support tracker, B1/B2 diagnostics, restart) and `vec.py` (array ports, each tested against its scalar original). Row check `python -m unittest discover -s experiments/m17`: PASS, 61 tests, 636 s, on the tree committed with this row. Full regression (tech-stack loop): PASS, 19 directories, 653 s. **Two plan amendments, approved by Peter 2026-11-26** (`plan.json` `amendments`, original text kept). (1) Bonnor–Ebert ξ = 8: the frozen limit (×100 within 3 central free-fall times from +1%) was physically impossible. An independent linear calculation gives an e-folding time of 3.145 free-fall times, and the code reproduces it at 3.11. The replacement is the eigenmode growth rate within 5%, and ×100 from +1% within 15 (measured 14.4). (2) Larson–Penston: the criteria are unchanged, but the stage moves from 10⁶ to 10¹⁰ × the starting central density. The converged result at 10⁶ is 3.34 and 2.17 c_s, and the run approaches the asymptote monotonically; at 10¹⁰ it gives 3.09 decades and 2.84 c_s. Both amendments were set after measurement and are stated so. Other findings: the first sink design let its inner edge fall through r = 0, an energy error of 2 × 10⁷ \|W\|, fixed before any run; the M12 comparison passes only with M12's own form, since M17's formation heat misses by 1.16%. **Code freeze:** this commit freezes the physics for rows 4–5 (plan `code_freeze`). Row check limit for m17 set to 20 minutes in tech-stack. No class R run made. |
| Phase 1 runs to the hydrostatic seed: three resolutions, the Bonnor–Ebert variant and the rotation bracket; score B3 | `[~]` | Started 2026-11-26. Host: yixin for any run over 20 minutes (Peter, 2026-11-26). SciPy 1.18.1 installed in `/srv/kinet-data/renaissance/venv` (system NumPy 2.3.5, Python 3.14.4; Peter approved 2026-11-27). Host qualified: m17 suite (65 tests) PASS on yixin, 1,032 s. Driver `run.py` with 4 tests; code deployed to `/srv/kinet-data/renaissance/m17/code`, hashes equal to local (collapse 7ed973ac, vec 37b0a0a5, eos 101416f9, opacity 9f50dc0d, run e19d0d95). **Class R attempt 1 of 3:** batch 1 (`base_256`, `base_512`, `base_1024`) launched 2026-11-27 08:55 UTC, `nice` 10, two threads; batch 2 follows. Looks: progress lines show time, step and the central state only. 2026-11-27 ~10:00 UTC, `base_256` running, step ≈212,500: support pass/fail inputs read from the checkpoint to diagnose a stall (no seed mass or radius read). None of 476 history rows qualified. Failing: inner Mach 1.91 (limit 0.25) and viscous fraction 0.105 (limit 0.10); force residual 0.043 passes. Inner 30 shells static and uniform near 83,000 K, so the region inside the first supersonic edge is still moving. Nothing changed; the run continues under the frozen rules. Diagnosis of the hot centre (comparison quantities only; no seed mass or radius read): **Central track (`base_256`):** the centre is in chemical equilibrium from 10¹³ cm⁻³ (x_H₂ equal to its equilibrium value), but is hotter than a free-fall parcel from about 10⁹. H₂ is gone by 10¹⁷; the centre reaches 68,000 K at 10²¹ with x_e 0.87. **M17 one-zone on M14's free-fall path:** 2,085 K and x_H₂ 0.44 at 10¹⁵, so the thermochemistry is not the cause. **Central compression rate:** 2–4× the free-fall rate at the same density (Larson–Penston theory gives about 3). **Artificial viscosity:** its work is 3–7% of the pressure work in the collapsing centre (`base_512`, `base_1024` checkpoints), falling with resolution. Conclusion: no code defect found. The hot path follows from the runaway compression of this starting state. Peter approved the remediation plan 2026-11-27: keep the frozen rules, no code change or rerun; batch 1 finishes; batch 2 runs as slots free; results reported as reduced-model-limited; any physics fix is a new milestone. 2026-11-27 ~10:40 UTC: `base_512` ended `confirmed_support` at step 355,169 (t/t_ff 0.5444); seed not yet read. `be_512` (attempt 1) crashed on its first step: `LinAlgError: singular matrix` in the radiation solve. Diagnosis: at the start every old radiation-energy gradient is exactly zero, so the flux limiter takes its diffusion value 1/3 in optically thin gas; edge couplings reach 1e69 and the V/dt term is lost to rounding (assembled row excess −1.1e-16 of the diagonal). The same near-singular system occurs on both hosts; the Bonnor–Ebert grid differs between hosts by 9e-13 (profile solve rounding), and only yixin's rounding gives a zero pivot. Reproduced locally from yixin's `initial.npz`. Effect on the other runs, from a 60-digit solve of the same system: step 1 radiation energy off by 6% (`base_512`) but aT⁴/E ≈ 4.5e18, so the gas exchange error is 0; mid-run checkpoints `base_256` (step 302,562) and `base_1024` (step 332,229) have E errors ≤ 5e-9 and gas exchange errors ≤ 1.4e-5 of cooling plus exchange. The hot-centre diagnosis stands. Peter approved plan amendment 3 on 2026-11-27: the radiation system is now solved by `collapse.diffusion_solve`, the same equations with each row's excess carried separately. Two class O tests (one using yixin's recorded grid in `fixtures/`) went red on the original code and green after. The m17 suite passed locally (67 tests, 686 s). Over 3,000 `base_512` steps the codes agree to 4e-15 in r and 4e-14 in T. New `collapse.py` hash 7f5470f1…. The five uniform-grid runs keep the original hash; `be_512` attempt 1 (consumed, Class R 1 of 3) is kept as `runs/be_512_attempt1`. Attempt 2 is queued in `/srv/kinet-data/renaissance/m17/code-v2` (`be2.sh`): after `cia_hi_512` starts and a slot frees, the suite runs on yixin, then the run starts. |
| Phase 2 sink runs: inflow rate and mass budget (B1); seed properties, entropy profile and angular-momentum check (B2) | `[ ]` | |
| Literature comparison and the conditional cosmic-clock check | `[ ]` | |
| Report, reconcile and review | `[ ]` | |

[Specification](milestone.md#m17---bridge-the-bound-envelope-to-a-hydrostatic-seed).
