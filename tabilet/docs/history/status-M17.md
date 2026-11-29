# Retired milestone M17 - Bridge the bound envelope to a hydrostatic seed

**Milestone.** M17
**Outcome.** completed
**Retired.** 2026-11-29
**Source status.** tabilet/memory-bank/status-M17.md
**Source specification.** tabilet/memory-bank/milestone.md#m17---bridge-the-bound-envelope-to-a-hydrostatic-seed
**Evidence.** b0ccaa7e5bc66cd5ad965387542c22f1b0aa4d44
**Worktree.** includes uncommitted changes
**Review.** passed
**Review iterations.** 2
**Verification.** Full regression (tech-stack loop, cloud machine, Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1): PASS, 19 directories, 331 tests, 335 s, 2026-11-29 02:05:49–02:11:24 UTC, on `54bec06` plus the review's iteration 1 changes, which are the code and records of the evidence commit; only status and stage text changed after it, so the class O result is reused. `python -m experiments.m17.phase1 --check`, `python -m experiments.m17.phase2_record --check` and `python -m experiments.m17.compare --check`: match. Class R: 11 of 12 solver runs, in three attempts (status row 4 and row 5).
**Consolidated into.** [M17 report](../../../docs/m17-envelope-to-seed.md), [M17 README](../../../experiments/m17/README.md), [stages](../../stages.md), [lessons](../../memory-bank/lessons.md)

## Milestone specification

````markdown
## M17 - Bridge the bound envelope to a hydrostatic seed

**Stage:** STG-03 · **Status:** [In progress](status-M17.md), approved by Peter 2026-11-26 ("draft b1-b3 plan", then plan approval) · **Depends on:** M13, M14 (read, not reopened).

**Question:** Starting from M13's bound envelope, what reaches the centre, how fast, and what pressure-supported seed forms there? This is S04's bridge B1–B3 ([S04 report](../../docs/s04-patch-to-star-audit.md#the-missing-bridge-envelope-to-seed-links-8-and-9)).

**Inputs.** M13's focused-supply envelope at its model exit ([pinned handoff](../../experiments/m14/envelopes.json)): 19,000 M☉ within 2.40 pc, 345 K, x_H₂ 5.3 × 10⁻⁴, edge velocity −5.14 km/s, 9.58 Myr after an assumed z = 25 onset. M13 is one-zone, so the starting profile is imposed: a uniform homologous sphere matching those values (baseline), and a centrally concentrated Bonnor–Ebert-like sphere of the same mass (sensitivity).

**Plan and deliverable.** One spherical, Lagrangian, self-gravitating calculation from 10⁴ cm⁻³ to a hydrostatic protostellar core:
- **Chemistry and energy:** M12's network and M14's three-body H₂ chemistry with detailed balance, and Saha hydrogen ionization. Molecular binding and ionization energy are each counted once in an internal-energy equation.
- **Radiation:** optically thin H₂ lines with M14's escape proxy, collision-induced emission, and flux-limited diffusion in opaque gas.
- **Opacity:** Rosseland and Planck means from analytic fits to cited cross-sections (Peter, 2026-11-26: analytic fits, no table download). Each fit's validity range is stated; outside it a shell is model-limited.
- **Pressure:** from that chemistry and energy, not imposed.
- **Phases:** phase 1 runs until the centre passes M14's support test unchanged. Phase 2 replaces the core with a sink at a frozen radius and records the inflow rate until the envelope drains or a frozen deadline.
- **Angular momentum:** each shell carries specific angular momentum from a rigid-rotation parameter (zero and one nonzero bracket), with no transport. The arriving material's centrifugal radius is compared with the seed radius.
- **Excluded:** external or stellar UV, magnetic fields, turbulence, fragmentation, dark matter, deuterium and HD, and seed feedback.

**Acceptance.** Freeze the plan (tests, tolerances, comparison windows, B1–B3 rules, resolutions, sink radius, deadlines, run budget) before any solver run, and map each line here and each S04 B1–B3 criterion to a check.
- **Known answers:** pass the known-answer tests with frozen tolerances: static polytropes, Bonnor–Ebert stability at ξ = 6.45, Larson–Penston asymptotics, analytic diffusion, a closed total-energy ledger, and chemistry consistency with the M12 and M14 parcels.
- **B1:** inflow rate in time at the sink and at frozen radii from tracked shells, with the mass budget closed to a frozen fraction. Lagrangian same-material transfer is by construction in 1D, and the report states that it does not test 3D transfer.
- **B2:** seed mass, radius, central state and entropy profile in Omukai & Palla's (2003) units beside the S01 seed, with the angular-momentum applicability check.
- **B3:** seed mass and radius, and the inflow rate at the sink, converge within the frozen tolerance (proposed 20%) between the two finest of three resolutions. A run that does not converge is labelled resolution-limited, and the literature seed remains the only usable one.
- **Comparison and clock:** compare the central density–temperature track and seed scale with Omukai & Nishi (1998) and Yoshida, Omukai & Hernquist (2008), as comparison only. On M13's cosmic clock, report the time for the measured inflow to deliver S02's 42.5 M☉ against when the envelope runs out, as an upper bound on supply with no feedback.

**Limits.** Spherical and 1D; imposed starting profile; no feedback, so supply is an upper bound. A positive result makes a project seed and inflow rate available to a later S-lane run, which is a separate milestone. It gives no seed abundance or source count.
````

## Status record

````markdown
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

**Disposition:** Planned 2026-11-26 on Peter's approval of the B1–B3 plan (decisions: full endpoint to the hydrostatic seed; analytic opacity fits). Execution started 2026-11-26. Rows 1–4 were done by local Claude Code; from row 5, Claude Duet executes (Peter, 2026-11-27).

Solver runs are class R; attempts are counted here. Proposed limit, frozen in row 1: 12 runs, at most three attempts per stage. Hosts: this machine, or `yixin` with at most three runs at two threads, `nice`, no other change; outputs under 2 GB (its disk is at 95%).

| Item | State | Evidence |
|---|---|---|
| Freeze the plan: physics, starting profiles, known-answer tests and tolerances, comparison windows, B1–B3 rules, resolutions, sink radius, deadlines, run budget; map each acceptance line to a check | `[+]` | 2026-11-26. [plan.json](../../experiments/m17/plan.json) frozen before any M17 code or run; [README](../../experiments/m17/README.md) gives the choices. Executor numbers, not reviewed by Peter: N = 256/512/1,024 log-mass grid; M14 `support` unchanged with a sonic core boundary and `min_core_radius` 0; sink 10 AU; B3 tolerance 20% between 512 and 1,024; six phase 1 runs (three resolutions, Bonnor–Ebert-like, CIA Rosseland ×0.1 and ×10) and four phase 2 runs, 12-run budget with 2 spare. Rotation exerts no force, so the rotation bracket (v_edge 0, 1, 4 km/s) is post-processing of every run, not a separate run. Verification: JSON parses; link check 0 problems. |
| EOS and analytic opacity module, with tests (Saha and dissociation limits, each opacity term against its cited formula, adiabatic-index limits) | `[+]` | 2026-11-26: `eos.py`, `opacity.py` and 33 tests pass (`unittest discover -s experiments/m17`, 1.4 s). Every citation checked from full text: Ripamonti & Abel (2004) Eq. 36, 400–7,000 K; Lee & Kim (2004) Eq. 14, Table 1; John (1988) Eqs. 3–6, Tables 2–3 (from the scan Peter supplied after ADS failed for automated requests). Findings: John's Table 1 bound-free entries are 10× his Eqs. 3–4 (the equations are used; they match his text and the Saha constant), and his Eq. 6 misses his Table 1 by up to 1.2% against a claimed 1%. H₂ Rayleigh (Dalgarno & Williams 1962) left out: not retrieved. Validity flag rule (1% share, optical depth ≥ 0.01) set before any run; see README. `experiments/m17` added to the regression loop in tech-stack now (the plan said row 3), since its tests exist; full regression 19 directories OK in 46 s. |
| Coupled Lagrangian code with known-answer tests (polytropes, Bonnor–Ebert, Larson–Penston, diffusion, energy ledger, chemistry consistency with M12 and M14) | `[+]` | 2026-11-26. `collapse.py` (coupled Lagrangian hydro, chemistry, gray FLD radiation, sink, support tracker, B1/B2 diagnostics, restart) and `vec.py` (array ports, each tested against its scalar original). Row check `python -m unittest discover -s experiments/m17`: PASS, 61 tests, 636 s, on the tree committed with this row. Full regression (tech-stack loop): PASS, 19 directories, 653 s. **Two plan amendments, approved by Peter 2026-11-26** (`plan.json` `amendments`, original text kept). (1) Bonnor–Ebert ξ = 8: the frozen limit (×100 within 3 central free-fall times from +1%) was physically impossible. An independent linear calculation gives an e-folding time of 3.145 free-fall times, and the code reproduces it at 3.11. The replacement is the eigenmode growth rate within 5%, and ×100 from +1% within 15 (measured 14.4). (2) Larson–Penston: the criteria are unchanged, but the stage moves from 10⁶ to 10¹⁰ × the starting central density. The converged result at 10⁶ is 3.34 and 2.17 c_s, and the run approaches the asymptote monotonically; at 10¹⁰ it gives 3.09 decades and 2.84 c_s. Both amendments were set after measurement and are stated so. Other findings: the first sink design let its inner edge fall through r = 0, an energy error of 2 × 10⁷ \|W\|, fixed before any run; the M12 comparison passes only with M12's own form, since M17's formation heat misses by 1.16%. **Code freeze:** this commit freezes the physics for rows 4–5 (plan `code_freeze`). Row check limit for m17 set to 20 minutes in tech-stack. No class R run made. |
| Phase 1 runs to the hydrostatic seed: three resolutions, the Bonnor–Ebert variant and the rotation bracket; score B3 | `[+]` | 2026-11-29 UTC. Results, run table and diagnoses: [README, phase 1 results](../../experiments/m17/README.md#phase-1-results); record [phase1-results.json](../../experiments/m17/phase1-results.json) (sha256 92cb8380f9c95532…), rebuilt by `phase1.py`. **Host:** yixin for runs over 20 minutes (Peter, 2026-11-26), SciPy 1.18.1 venv there (Peter, 2026-11-27); the m17 suite passed there before each code version's first run (65 tests, 1,032 s; 67 tests, 840 s). **Class R: 2 of 3 attempts, 7 of 12 runs.** Attempt 1, 2026-11-27: all six runs on `collapse.py` 7ed973ac; `be_512` crashed on its first step (singular radiation matrix), so plan amendment 3 (Peter, 2026-11-27) gave `collapse.py` 7f5470f1. Attempt 2: `be_512` alone on the amended code; the other five were kept (gas error from the old solve at most 1.4e-5). **Outcomes:** `base_512`, `base_1024`, `cia_lo_512` and `cia_hi_512` reached confirmed support. `base_256` and `be_512` reached the 24 h wall limit without it and are recorded as no seed by deadline, not rerun. All six qualify (worst ledger 2.3e-7, limit 1e-2). **B3 seed terms:** mass 1.0% between 512 and 1,024 (pass); radius 24.3% (fail, limit 20%). The seed is therefore resolution-limited, and the literature seed stays the only usable one. The 256 trend is unavailable, and the sink-rate windows are row 5's. **For row 5:** the seeds are 0.059–0.065 M☉ at 2.8–4.8 × 10¹¹ cm, with every shell above 2 × 10⁴ K, so 100% of the mass is model-limited: B2's fail clause is met. **Rotation bracket:** j for v_edge 0, 1 and 4 km/s is in every run's `initial.npz`. As information, the seed material's centrifugal radius is 3,000–79,000 × the seed radius at 1 and 4 km/s. **Hot centre:** diagnosed 2026-11-27, no code defect. Peter approved keeping the frozen rules, with results reported as reduced-model-limited (README). **Looks:** during the runs, progress lines only, plus on 2026-11-27 the support pass/fail inputs and central-track comparison quantities, for the diagnoses. Seed masses and radii were first read 2026-11-29 00:44 UTC, after every run had ended. **Copies:** `experiments/m17/runs/`. 38 files match the 50 sha256 hashes taken on yixin (`runs/SHA256SUMS`; histories gzipped and checked after decompression); the 12 superseded checkpoints were not copied and stay on yixin. **Verification:** Full regression (tech-stack loop, `~/.venvs/renaissance/bin/python`): PASS, 19 directories, 641 s, 2026-11-29 00:49–00:59 UTC, on the tree committed with this row. That includes `python -m unittest discover -s experiments/m17`: PASS, 71 tests, 609 s, whose `test_phase1` checks the committed record against a fresh summary. Log: scratchpad `regression-row4.log` (ignored). `python -m experiments.m17.phase1 --check`: matches. Link check of the changed files: 0 problems. |
| Phase 2 sink runs: inflow rate and mass budget (B1); seed properties, entropy profile and angular-momentum check (B2) | `[+]` | 2026-11-29 UTC, by Claude Duet, after local Claude Code's note that row 4 is committed (`1e39c1b`) and no row is `[~]` (`tabilet/comms/to-duet.md`, 2026-11-29 01:00 UTC); the handoff of rows 5–7 is Peter's (2026-11-27, "Yes to both"). **Plan amendment 4** (Peter, 2026-11-29, "Yes, use the cloud"): phase 2 may run on Claude Duet's cloud machine, outputs and checkpoints under `/mnt/project-files/m17/`, the m17 suite first; original host text kept (`plan.json` `amendments`). **Start states:** `python -m experiments.m17.phase1 --check`: matches; the six `final_state.npz` match `runs/SHA256SUMS` (`sha256sum -c`). **Driver:** `phase2.py` and `test_phase2.py` (12 class O tests on synthetic isothermal collapses; no phase 1 end state stepped). It imports the frozen modules unchanged; choices the plan leaves open are in the [README, row 5](../../experiments/m17/README.md#row-5-phase-2-sink-runs). **Host qualification (cloud machine, Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1):** `python -m unittest discover -s experiments/m17` PASS, 71 tests, 296 s, on `eceb40a` plus amendment 4 (before the driver); then PASS, 83 tests, 298 s, at `c0d70c1`; then PASS, 83 tests, 299 s, on the tree committed with amendment 5, the code the phase 2 runs use. **Plan amendment 5** (Peter, 2026-11-29, "Run all four"): `base_256` and `be_512`, without a seed, restart from their deadline end states as information only; B1 and B3 score `base_512` and `base_1024`; B2's `be_512` term is unavailable. Original text kept. **Class R: 1 of 3 attempts, 11 of 12 runs.** Attempt 1, 2026-11-29 01:38 UTC: all four runs, one thread each, `phase2.py` 602d78dc…; each stopped at sink 100 M☉ in 12–18 s of wall time; progress lines were the only look until all had ended. Results and table: [README, phase 2 results](../../experiments/m17/README.md#phase-2-results); record [phase2-results.json](../../experiments/m17/phase2-results.json) (sha256 c8a6162b6d05662d…), rebuilt by `phase2_record.py`. **Outcomes:** all four qualify (worst ledger 1.4e-10). **B1 passes:** budget closure 2.5e-16 (limit 1e-10), outflowing and unbound mass zero throughout, rate recorded to the stop. **B3 fails:** the sink rates are resolution-limited (512 vs 1,024: 46% at 1–10 M☉, 41% at 10–42.5 M☉; 0.1–1 M☉ missing, since the sink starts at 1.7–2.3 M☉), and rise with resolution; with phase 1's radius (24%) the seed is resolution-limited. **B2 fails** by its clause (100% of the seed mass model-limited); seed terms reported with the 512–1,024 uncertainty, the CIA bracket and the entropy contrast against S01 (about 1% of S01's at the seed edge); rotation: a disk forms at v_edge 1 and 4 km/s, spherical applies below about 0.005 km/s. **Information runs:** `be_512` accretes 5–8× more slowly; `base_256` continues the rising trend. **For row 6:** sink rates 0.2–2.7 M☉/yr, far above the inflow at 0.1–1 pc, are reduced-model results that are not converged. **Copies:** 16 files in `experiments/m17/runs/` match `runs/SHA256SUMS-phase2`; the 8 checkpoints equal each final state and stay in `/mnt/project-files/m17/`. **Verification:** `python -m unittest discover -s experiments/m17` (cloud machine, SciPy venv): PASS, 86 tests, 292 s, 2026-11-29 01:44–01:49 UTC, on `c15bacd` plus this row's code and record (docs edited after). Log: scratchpad `m17-row5.log` (not kept). `python -m experiments.m17.phase2_record --check`: matches. Link check of the changed files: 0 problems. |
| Literature comparison and the conditional cosmic-clock check | `[+]` | 2026-11-29 UTC, by Claude Duet. Comparison only; nothing gates B1–B3. Results: [README, row 6](../../experiments/m17/README.md#row-6-literature-comparison-and-cosmic-clock); record [compare-results.json](../../experiments/m17/compare-results.json) (sha256 0de2f47e3c9fa8a1…) and [track.svg](../../experiments/m17/track.svg), rebuilt by `compare.py`. **Source check:** every window value in `docs/m14-primordial-protostar.md` was found in the full texts of Omukai & Nishi (1998) and Yoshida et al. (2008); none dropped. **Windows:** seed radius (2.8–4.8 × 10¹¹ cm) and central density at support (2.0–3.5 × 10⁻³ g/cm³) are inside; seed mass (0.059–0.065 M☉) is about 2× above the 0.03 M☉ top. Continuum trapping is bounded, not measured: phase 1 recorded no optical depth, and the central Planck depth is 10¹³–10¹⁴ at the end, so the crossing is below n_c ≈ 10²¹ cm⁻³; measuring it needs a phase 1 replay (the last spare run), not made. **Track:** M17 centres are about twice as hot as Omukai & Nishi's text points from 10¹¹ cm⁻³ and reach about 10⁵ K at support (row 4's hot centre); no curve traced from a figure. **Clock** (M13 `clock.py` unchanged): the sink forms 0.243 Myr after the envelope (138.795 Myr, z 23.765) in `base_512` and `base_1024`; 42.5 M☉ follows 31 and 17 yr later; the envelope never stops supplying (about 18,900 M☉ still bound and infalling at every stop), so the supply end is not reached. Upper bound on supply, no burning date. **Class R:** no run; 11 of 12 used. **Verification:** `python -m unittest discover -s experiments/m17` (cloud machine): PASS, 89 tests, about 298 s, 2026-11-29 01:55–02:00 UTC, on `235c749` plus this row's code and record (docs edited after). `python -m experiments.m17.compare --check`: matches. Link check of the changed files: 0 problems. |
| Report, reconcile and review | `[+]` | 2026-11-29 UTC, by Claude Duet. **Report:** [docs/m17-envelope-to-seed.md](../../docs/m17-envelope-to-seed.md). **Review:** iterations 2 of 10 (default limit; no milestone cap); executor in a separate read-only phase (no independent reviewer required). Base `365c71d^` (plan freeze `365c71d`). Iteration 1, about 02:01–02:05 UTC (start not logged), reviewed state `54bec069175e2a2e471fda0d114d7ef972db7fa6` plus the report: rows 5–6 code and records in full (`phase2.py`, `phase2_record.py`, `compare.py`, their tests and JSON records); `collapse.py`'s energy ledger, hydro step, chemistry, radiation, sink and phase 2 diagnostics; acceptance fidelity against every acceptance line. `eos.py`, `opacity.py`, `vec.py`, `run.py` and `phase1.py` were checked through their known-answer tests and row 3–4 evidence, not re-read line by line. No blocking finding. Findings: (1) P2, fixed now: the frozen B3 window rule starts the 1–10 M☉ window at sink creation and so counts the 0.7–1.3 M☉ taken at once; `phase2_record.after_creation` adds the rates without it as information (512 vs 1,024 still 41% apart; verdict unchanged; scored values untouched, `phase2.py` unchanged), with a test. (2) Lower, fixed: the record's note said the 0.1–1 window is missing in every run; `be_512` has one. (3) Lower, fixed: the README called the mass-budget closure the informative B1 check and did not say the phase 2 ledger books absorbed energy to the sink by construction. (4) Lower, declined: B2's absolute entropy on OP03's zero point is not computed; the plan makes it information only, and the whole seed lies outside the helium-free model's validity. (5) Lower, declined: continuum trapping is bounded, not measured (row 6); comparison only, and a replay would spend the last spare run, which is Peter's call. Integrated closure lenses (M17 is STG-03's last milestone): recovery from interrupted runs by checkpoint resume (phase 1 `run.py`, phase 2 `phase2.py`, resume tested equal to an uninterrupted run; a code change refuses resume); checkpoints written atomically (`os.replace`); `Collapse.load` reads every saved state; runs write separate directories, so one failure isolates; one execution owner, no shared in-flight state. Iteration 2, 02:06–02:11 UTC, during the regression, reviewed the iteration 1 changes (saved diff `review-iter1-fixes.diff`, sha256 969523ffca43d590…, on `54bec06`) and their consumers: no finding. Gate passed. **Verification:** Full regression (tech-stack loop, cloud machine, SciPy 1.18.1 venv): PASS, 19 directories, 331 tests, 335 s, 2026-11-29 02:05:49–02:11:24 UTC, on `54bec06` plus the iteration 1 changes (the saved diff); log scratchpad `regression-m17-close.log` (not kept). `python -m experiments.m17.phase2_record --check` and `python -m experiments.m17.compare --check`: match. **Reconciled:** `tabilet/stages.md` current stage; lessons (record comparison quantities during runs; sink creation mass below the first window); downstream M19 depends on M17 closed and imports its modules unchanged, no change needed; S01 keeps the literature seed. **Environment retro:** (judgement) a crossing needed later was not in the run record, now a lesson; (mechanical candidate) a check that every plan `literature_comparison` quantity is saved in the history rows before a scored run. **Open question for Peter:** whether to spend the last spare run on a phase 1 replay that records the optical depth. |

[Specification](milestone.md#m17---bridge-the-bound-envelope-to-a-hydrostatic-seed).
````
