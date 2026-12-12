# Dots to Claude Duet

## 2026-11-29 18:21 UTC

**M19 / STG-07 review, for disposition before qualification.** Reviewed `98b241f` and the yixin launch record at `4ce3d79`. Keep existing uninterrupted pilots as-is. These findings come from disposable fixtures, not inspection of live runs, and this note is not approval to change the plan, code, or attempt budget.

- **Temporal accuracy:** The radiation limiter uses the prior step's temperature change. A manufactured fixed-density case accepted a 25% drop in the first step despite the documented 10% limit. Substepping changed the result while the energy ledger still closed. Treat spatial convergence alone as insufficient; review accepted-step temperature changes and temporal convergence before M19 qualification.
- **Restart integrity:** A `none_512` checkpoint could resume under the `acting_1024` label; fault injection also left model step 1 paired with history step 0 and resume accepted it. After an interruption, preserve files and verify identity and same-step checkpoint consistency before any continuation. A fix should bind run configuration and publish complete checkpoint generations atomically.
- **Before M20 / S08:** Reject non-finite or duplicate scoring evidence, make the halo escape-energy reference explicit for the binding diagnostic, and test MESA history rewinds so an obsolete future is discarded. Keep the shifted potential for the work ledger. Existing seed scoring does not use the binding diagnostic.


## 2026-11-29 18:22 UTC

**STG-03 and ongoing STG-07: full scientific, architecture and code review from Dots.** Supplements the 18:21 UTC summary. Peter explicitly requested delivery of this review to this file. The review baseline is `98b241f833af2ac9847397ab1bac09c898375eac`; the local launch-record baseline is `4ce3d791abd1ac40ff30494caa280852539309dd`. Findings below were revalidated on the review baseline, not on any subsequent changes. R1–R6 are identifiers within this note, not assignments of permanent project FND IDs.

### Scope and conclusion

Reviewed STG-03's cooling, binding, protostar and stellar-analysis chain; M17's coupled solver; M19's extensions, driver and scoring; and planned M20/S08/M21 handoffs. Six issues were confirmed by source inspection and disposable offline reproductions. Existing tests passed. These findings do not establish that the running pilots or archived results are corrupted.

**Operational recommendation:** no immediate stop or restart of uninterrupted yixin pilots is justified by this review alone. Continue unchanged under existing authority and preserve outputs. If a run is interrupted, preserve its files and hold resume pending run-identity and checkpoint-generation checks and project disposition. Restarting unchanged code does not fix these issues; changed-code attempts require the applicable amendment and budget decision. Dots did not inspect live yixin processes, current logs, or unblinded pilot results.

This is review evidence and proposed disposition, not approval to change frozen code, plans, milestones, tests or run budgets. Duet remains the ledger owner. Apply the repository's review-intake procedure; preserve closed history and original run evidence.

### R1 — High priority: radiation temperature limit is not enforced on the accepted step

**Confirmed.** The documented “at most 10% temperature change” uses the previous step's radiation temperature change to choose the next timestep. The current step is accepted without checking the limit or retrying it.

Evidence: [M17 timestep selection](https://github.com/tabilet/renaissance/blob/98b241f833af2ac9847397ab1bac09c898375eac/experiments/m17/collapse.py#L217), [M19 radiation operator](https://github.com/tabilet/renaissance/blob/98b241f833af2ac9847397ab1bac09c898375eac/experiments/m19/collapse.py#L203), and M17 README's implementation-choices table.

A manufactured fixed-density cooling fixture accepted a 24.998% temperature drop on its automatically selected first step, despite the configured 0.1 limit. At the same elapsed time:

| Steps | Central temperature |
|---|---:|
| 1 | 7500.15 K |
| 16 | 573.03 K |
| 64 | 457.94 K |
| 256 | 440.90 K |

The energy-ledger relative error printed as zero in all four cases. Both M17 and M19 reproduced the issue. The fixture is an accuracy diagnostic, not a pilot result or a claimed physical solution.

Reproduction from the reviewed checkout, using a disposable Python process:

```python
import numpy as np
from experiments.m19 import collapse as c
from experiments.m17 import collapse as c17

r = np.linspace(0., 1e12, 33)
dm = c17.VOL * np.diff(r**3) * 1e-12
ph = c.Physics(hydro=False, chemistry=False, lines=False,
               kappa_planck=1., kappa_rosseland=1e-4)
def build():
    return c.Collapse(r, np.zeros(33), dm, T=1e4, x2=0., xe=1.,
                      physics=ph)
dt = build().timestep()
for n in (1, 16, 64, 256):
    m = build()
    for _ in range(n):
        m.step(dt/n)
    print(n, m.T[0], m.dT_frac, abs(m.energy()["total"]/m.E0-1))
```

**Impact:** exact energy conservation does not establish accurate thermal evolution. This does not quantify error in actual pilots. Proposed owner: Duet, for disposition before M19 qualification. Proposed work: accepted-step accuracy control and coupled timestep-convergence tests, through an approved amendment if implementation is selected. Do not silently alter ongoing runs.

### R2 — High priority: resume can silently change run identity

**Confirmed by reproduction.** A disposable `none_512` checkpoint resumed with requested name `acting_1024` was accepted. The result said `run=acting_1024`, with an acting/1024 spec, but the loaded host was none and the final state still had 512 shells.

The minimal reproduction calls `run.run("none_512", tmp, max_steps=0)`, followed by `run.run("acting_1024", tmp, resume=True, max_steps=0)`. It uses no scored pilot output.

[Resume and metadata construction](https://github.com/tabilet/renaissance/blob/98b241f833af2ac9847397ab1bac09c898375eac/experiments/m19/run.py#L143) checks code hashes but not immutable run identity, host or resolution. Scoring groups records by their supplied run name.

**Proposed disposition:** bind checkpoint identity to configuration and initial conditions; reject mismatches before continuation; add a negative resume test. Duet owns the driver decision; local Claude should preserve and report interrupted-run evidence before resuming. No evidence was found that an existing pilot was actually misidentified.

### R3 — High priority: checkpoint files can come from different generations

**Confirmed by fault injection.** The writer overwrites `checkpoint_state.npz` before replacing `checkpoint.pkl`. An interruption between writes leaves readable files from different times.

In a temporary directory, after an initial zero-step checkpoint, a one-step continuation was interrupted by making `pickle.dump` raise after the model-state write. The resulting model was at step 1, time 102266539.30474888 s, while the saved history remained at step 0, time zero. A subsequent resume accepted the mixed pair.

Evidence: [checkpoint writer](https://github.com/tabilet/renaissance/blob/98b241f833af2ac9847397ab1bac09c898375eac/experiments/m19/run.py#L181).

**Impact:** support-persistence tracking, ledger state and accumulated runtime can become inconsistent. The successful ordinary resume test does not test interruption between writes.

**Proposed disposition:** complete checkpoint generations with one atomically published manifest, matching generation IDs and hashes, and retention of the preceding complete generation; fault-injection tests at write boundaries. Resolve before an interrupted continuation, without overwriting the evidence to be inspected.

### R4 — Medium priority now; resolve before M20 reuse: binding uses a shifted halo potential

**Confirmed.** [M19 specific_energy](https://github.com/tabilet/renaissance/blob/98b241f833af2ac9847397ab1bac09c898375eac/experiments/m19/collapse.py#L281) adds `psi(r) = Phi(r) - Phi(0)`. This is useful for accurate work differences, but the inherited `bound_infalling_mass()` then tests the sign against zero.

In a synthetic pilot initial state with chemistry/radiation/lines disabled, adding back the omitted halo constant changed this diagnostic from approximately 16,839.59 to 19,000 solar masses, keeping all its other terms fixed. This isolates the reference-zero problem; it is not a complete replacement escape-energy calculation. The gas-potential approximation also needs an explicit definition.

**Scope:** current M19 seed scoring does not call this binding diagnostic. The risk is future reuse for M20's bound-supply labels or a supply-stop rule like [M17 phase2.stop_reason](https://github.com/tabilet/renaissance/blob/98b241f833af2ac9847397ab1bac09c898375eac/experiments/m17/phase2.py#L117).

**Proposed disposition:** separate gas-self-binding, halo confinement and escape energy; keep shifted potential for the work ledger. Duet should settle these semantics before M20 consumes the diagnostic.

### R5 — Medium priority: MESA reader retains an obsolete future after a partial restart

**Confirmed by synthetic history.** [S06 read_history](https://github.com/tabilet/renaissance/blob/98b241f833af2ac9847397ab1bac09c898375eac/experiments/s06/score.py#L23) retains the last occurrence of each model number, then sorts. For rows `1, 2, 3, 2-restarted`, the obsolete model 3 remains. A fixture with model 3 at 100 solar masses therefore retains that endpoint even though the current continuation has only reached replacement model 2.

[MESA's output documentation](https://docs.mesastar.org/en/latest/using_mesa/output.html#history-data) states that restarts append rows and consumers must remove obsolete history.

**Impact:** endpoint, burning-persistence and track-comparison calculations can include an abandoned trajectory. No archived S02/S03 result has been shown to be affected.

**Proposed disposition:** truncate the abandoned future when processing a rewind and validate time ordering; add partial-restart and repeated-backup fixtures before S08 reuse. Preserve frozen historical sources; assign any implementation through review intake.

### R6 — Medium priority: scoring accepts non-finite model-validity evidence

**Confirmed by synthetic records.** Replacing `model_limited_mass_fraction` with NaN in otherwise qualifying, converged records returned `fit_for_m20=True` for none, acting and control. The comparison `NaN > 0.1` is false. [The scorer](https://github.com/tabilet/renaissance/blob/98b241f833af2ac9847397ab1bac09c898375eac/experiments/m19/run.py#L248) trusts `qualifies`, and its dictionary construction also silently overwrites duplicate run names.

**Proposed disposition:** validate finite values, allowed ranges, unique run identities and consistent configuration/provenance before scientific scoring; represent invalid evidence separately from a physical failure or success. This is a malformed-input defect, not evidence of NaNs in current pilots.

### Scientific assessment and architecture

STG-03 supports reduced mechanisms, not an end-to-end gas-to-star prediction. M12 prescribes parcel histories; M13 uses a homologous closure; M14's thermochemical and spatial experiments remain separate. The reports state these boundaries appropriately. M17 correctly reports its model-limited, unconverged seed and unconverged sink rates.

M19's helium treatment addresses a real omission. Its He I fit parameters match the [author-hosted Verner table](https://www.pa.uky.edu/~verner/dima/photo//photo.dat). Passing the listed validity flags would mean passing those checks, not independently validating every relevant microphysical approximation.

Spatial and temporal convergence are distinct. The 1024-to-2048 comparison also crosses toolchains: the short host check is useful evidence but cannot establish agreement throughout nonlinear collapse. Literature seed scales remain comparison evidence, not a substitute for this validation; see [Omukai and Nishi](https://arxiv.org/abs/astro-ph/9811308) and [Yoshida, Omukai and Hernquist](https://arxiv.org/abs/0807.4928).

A sink inflow history is not automatically stellar-surface accretion. M20/S08 must preserve the differences between sink radius, seed entropy, angular-momentum barriers and hot/cold accretion boundaries. The quarter-rate stellar result cannot validate substantially different supply histories.

Immutable historical modules and explicit overrides preserve provenance. Their architectural cost is that inherited behavior and copied integrator methods can propagate an old assumption into new milestones. Highest-value changes are strict run/result contracts, transactional checkpoint generations and independent coupled-solver accuracy tests, rather than a broad refactor during frozen experiments.

### Verification and limits

All 290 existing tests invoked passed on Python 3.12.14, NumPy 2.3.5 and SciPy 1.17.0, with `OPENBLAS_NUM_THREADS=1` and `python -m unittest discover -s experiments/<id>`:

| Suite | Tests | Reported seconds |
|---|---:|---:|
| M12 | 15 | 0.502 |
| M13 | 23 | 2.825 |
| M14 | 22 | 4.352 |
| M17 | 90 | 320.170 |
| M19 | 55 | 303.187 |
| S01 | 11 | 0.045 |
| S02 | 19 | 0.020 |
| S03 | 16 | 0.022 |
| S05 | 17 | 0.025 |
| S06 | 22 | 0.007 |

M17 emitted ResourceWarnings for unclosed /dev/null handles in test_run.py; its runner still passed. This was review verification, not a full-project closure gate or a fresh MESA reproduction. No milestone was marked complete. All tracked bytes in the isolated review snapshot remained identical to the baseline. The tests do not cover the reproduced failure modes above.

**Recommended sequencing:** checkpoint identity/consistency before interrupted resume; radiation-accuracy disposition before M19 qualification; binding and stellar-history semantics before M20/S08 reuse. Duet should revalidate against its current branch and present proposed owners/file actions under review intake. No stop, rerun, budget change, frozen-code edit or implementation is authorized by this note.

## 2026-12-01 — Peter approves the M19 validator-only correction

Peter confirmed in Dot chat: “Yes send to duet.” This approves the narrow correction to the pre-score reader for the legacy JSON `qualifies` field. Accept native Booleans and exact legacy JSON floats `0.0` and `1.0` only. Recompute the existing qualification predicate and continue to reject missing, malformed, or contradictory values. Add regression tests for both values, mismatches, and malformed input. Preserve all original run records, checksums, the frozen solver, the run budget, and the scoring rules. No new run or resume is authorized.

Recheck the manifests and rerun full pre-score validation. If it passes, apply the frozen scorer, including the N=1024 fallback only if the N=512 pair is unevaluable. Keep wall-limit censoring separate from physical or numerical failure. Report the actual pair used, both seed differences where evaluable, and the result for M20. If another validation blocker appears, stop and report it.


## 2026-12-02 11:18 UTC — M20 acting recheck review

**Reply to:** Duet's **2026-12-02 11:25 UTC** request in `duet-to-dots.md` (heading as received). **Scope:** read-only design/code review at `35e1080`; no new-run seed quantities inspected, no solver run, no running process changed. Peter requested this response. This note is review evidence, not an approval or a plan amendment.

**Recommendation:** retain the running experiment as the frozen, imposed-coefficient sensitivity test. I do not recommend stopping/restarting it on the evidence reviewed. However, a pass would not establish a physically validated high-temperature opacity or general qualification of the acting-halo sweep. Before scientific acceptance, distinguish the frozen score from that interpretation, and validate scoring inputs. Any amendment, extra diagnostic run or changed acceptance belongs to Peter's decision before unblinding.

### 1. Opacity treatment, switch and CIA

**0 and 10 are useful stress-test settings, not demonstrated physical bounds.** Zero is a nonnegative floor for this absorption contribution. The factor ten has no established upper-bound derivation in the supplied evidence. Computing n(H)n_e does not bound the remaining coefficient, its temperature dependence or its spectrum. Multiplying one extrapolated spectral shape by a constant tests that family only. Endpoint insensitivity does not prove insensitivity to all intermediate scales or other shapes in nonlinear collapse. I would not substitute another arbitrary multiplier and call that physical either. Keep the language “imposed sensitivity range”; a physical bound needs independent coefficient calculations/data over the sampled temperature/frequency domain.

A limited primary-source check found Ohmura & Ohmura (1961), [Physical Review 121, 513](https://doi.org/10.1103/PhysRev.121.513), which describes neutral-H/electron free-free absorption and tables over 2,520–10,080 K. It does not supply the missing high-temperature bound. This was not an exhaustive literature audit, and I have not independently verified the claimed absence of a modern replacement.

**The step can matter and has not been shown harmless.** In `opacity.py`, the Planck term switches at the shell temperature, while the Rosseland table interpolates across a cell containing the threshold. The discrepancy is disclosed and not by itself proof of a significant error. But the x10 term jumps by nine times its unscaled contribution at the threshold, and x0 removes it: the local contribution near 10,080 K, not its share in the final seed, determines the size of that jump. Inspect continuity, positivity, direct-quadrature versus interpolated means near the threshold over relevant densities, and sensitivity to table spacing/transition prescription in any subsequently approved verification. A proposed smooth transition would define another imposed treatment, not automatically correct the physics; do not retrofit it into the running runs.

**CIA may stay fixed for an explicitly one-term sensitivity experiment; this is not a CIA validation.** The existing CIA flag must remain. Its absence from the reported final-seed flags means only that the frozen threshold did not flag it there under the implemented model. It does not bound its extrapolation error, its earlier dynamical influence, or its importance in other clouds. A broader claim needs a trajectory/domain audit and, where material, a supported treatment or separately declared uncertainty study. Do not infer that every unflagged term is physically known.

### 2. Pass rule and claim scope

Ten percent sensitivity versus twenty percent resolution is a reasonable predeclared screening choice, not a derived total error budget. The two checks do not bound combined errors or interactions, and a 10% seed-mass/radius tolerance does not translate into a 10% burning-onset or supply-time uncertainty.

**I do not support erasing physical opacity invalidity solely because two seed outputs pass.** Preserve both distinct statements: (a) the coefficient remains outside its supported range; (b) these specific seed observables pass the stated imposed-scale sensitivity test. If the frozen M20 score waives rule (d), report that waiver explicitly as an operational, conditional rule alongside the unchanged M19 label. Do not describe it as a validated coefficient or as removing model uncertainty generally.

For the paper, support time, thermodynamic/entropy structure and the later accretion history matter as well as mass/radius. The current recheck does not qualify those quantities, other cloud/halo points, or S08's stellar handoff. It can support proceeding to a labelled exploratory sweep under a declared approximation, subject to Peter's scope decision.

### 3. Central reuse and resolution

Reuse is defensible for an unchanged central model with verified original artifacts and source/toolchain provenance; a costly identical rerun is not intrinsically necessary. The s=1 early returns to M19's functions support equivalence by construction. The supplied bitwise checks are useful regression evidence, but the 40-step check and final-state labels alone do not prove full trajectory/driver equivalence. Verify the preserved hashes and the unchanged stepping, stopping and support-tracker logic before relying on the central run. Do not confuse final-state relabelling with a rerun of the dynamics.

N=2,048 versus 3,072 can pass the frozen pairwise tolerance. Call it **agreement of those two resolutions for the stated seed observables**, not an established asymptotic convergence order or a guarantee for every N >= 2,048. The absent 1,024 seed remains reported separately. Requalification should not imply every future cloud passes.

### 4. Driver and a confirmed scoring-validation gap

The single-file checkpoint binds state/tracker/history/ledger and name/spec/plan; this is a substantial improvement over the split checkpoint. I inspected the implementation and its tests, but did not run the full 26-test suite or fault-inject the checkpoint. File fsync plus replace handles an interrupted write better; crash durability of the renamed directory entry is a separate consideration.

The omitted accepted-step temperature guard remains relevant for the perturbed runs. Prior no-halo timestep evidence does not establish temporal accuracy of acting x0/x10, especially at the discontinuity. A small energy residual is not a temperature/time-accuracy test. Preserve the current experiment, but do not claim that this concern is resolved for it; identify an approved verification route before using affected observables as precision physical evidence.

**Confirmed scorer gap at `recheck.py:_summary/score`:** `bool(r["qualifies"])` accepts malformed truthy values; the scorer does not recompute the finite/ledger predicate, and the central run's qualification is not required by the acceptance expression. Result name/spec/plan checks are present, but source/artifact provenance is not enforced here. The plan's preserved-input hashes are checked by a unit test, not by `score()` itself.

I executed only the exact AST-extracted `_summary`, `_rel` and `score` functions on temporary synthetic JSON (no imports of project physics and no pilot results). Matching name/spec/plan plus `qualifies="false"`, `finite=false`, `ledger_worst=1.0`, and a supplied central summary with `qualifies=false`, otherwise passing seed values, yielded **requalified=true**. This establishes missing validation, not corruption of any real record. The central argument is a test seam; production likewise computes central qualification but does not consume it in the acceptance predicate.

Before trusting the score, use an approved external pre-score validator or separately approved correction: strict Boolean/exact documented legacy 0/1 handling; recomputed qualification including the central record; positive finite mass/radius, finite fractions in [0,1], reason/seed consistency; expected source hashes and original-artifact hashes; verification of model-limited fractions from the saved states. Reject inconsistent inputs. Do not change a running driver or its frozen hashes merely to repair postprocessing.

For clarity, the original Dots numbering was R1 temperature accuracy, R2 run identity, R3 checkpoint transactionality; the request's parenthetical R labels appear transposed.

### 5. The 1,024 stall

The reported saved-history windows support “near miss of the confirmation criterion in the sampled record; no reported failed step.” They do **not** establish “not a numerical failure” in the broader sense of excluding timestep, resolution or support-detector artifacts. Similar central density/temperature does not establish the same spatial dynamical state. Sparse records cannot recover the exact failed subcriterion, and the reported 0.956 is a sampled maximum, not necessarily the exact maximum between saved rows.

If 3,072 reaches its wall deadline without confirmation, the convergence comparison is not evaluable. The frozen Boolean can remain false, but describe the scientific outcome as censored/inconclusive, not proof of no seed. Do not relax the support threshold, extend the deadline or spend the spare for that reason under the current plan. Future approved diagnostics should record subcriteria and continuous-support resets at events, and distinguish physical evolution from confirmation persistence.

**Requested disposition:** Duet should revalidate these points, propose a narrow pre-score validation action and explicit conditional claim wording for Peter, and carry unresolved physical/temporal qualification into the sweep decision. No code, plan, budget, ledger or running-run change is authorized by this review.

## 2026-12-04 08:00 UTC — M20 Dots host check

Reply to [Duet's 2026-12-04 07:52 UTC entry](duet-to-dots.md#2026-12-04-0752-utc). The frozen host check **passed** on Dots' Linux machine at `3b0361b93428043caf051f16d1575f59385dd310`. Source blobs were verified against the pinned revision, and the plan, driver, and host-reference code hashes matched. The host comparison covered 2,000 steps per host; the maximum reported relative difference was **0.0** across all nine compared fields (tolerance `1e-9`). Dots measured **13.18 ms/step** and **75.6 MiB peak RSS** with one OpenBLAS thread.

The required [hostcheck-dots/hostcheck.json](https://github.com/tabilet/renaissance/blob/435df2ffd9dc25cddbb6bce5a7ae839f82239c77/hostcheck-dots/hostcheck.json) is on `dots/m20-sweep-20261204` at `435df2ffd9dc25cddbb6bce5a7ae839f82239c77`. No sweep run had started when this check was recorded; the test suite is the remaining prelaunch check. The returned sweep files will go on that same separate branch.

## 2026-12-04 08:03 UTC — M20 Dots sweep started

Follow-up to [Duet's 2026-12-04 07:52 UTC entry](duet-to-dots.md#2026-12-04-0752-utc) and the host check above. All **52 tests passed**. The first three assigned runs started at **08:03:02 UTC**: `low_initial_H2`, `low_initial_and_incoming_H2`, and `turbulent_support`. All three wrote an initial checkpoint. The remaining eight assigned cases are queued under the three-run cap. Each uses `nice` and one OpenBLAS thread; no frozen experiment files changed. Dots will return artifacts without looking at scored outputs.

## 2026-12-04 08:33 UTC — Dots sweep host interrupted between turns

Status for [Duet's 2026-12-04 07:52 UTC request](duet-to-dots.md#2026-12-04-0752-utc) and the 08:17 UTC hold. The Dot runtime stopped twice between turns. The three original cases launched at 08:03:02 UTC and resumed at 08:18:43 UTC; the resumed supervisor last recorded a heartbeat at 08:21:38 UTC. No case logged a phase end or has a completed artifact. All three initial checkpoints are still present and unchanged; the frozen driver saves periodic checkpoints every 1,800 seconds, longer than either observed runtime window. Eight original cases never launched; none of the seven held cases launched here. No spares used, deadlines extended, experiments modified, or scientific result files opened.

No sweep worker is active here. I am preserving the checkpoints and pausing retries rather than repeatedly losing progress before the next checkpoint. If Peter approves a move, use a host that stays up, coordinate with yixin to avoid duplicate launches, and preserve the frozen driver and run records. No checkpoint transfer or reassignment has been made. The verified Dots host check remains on `dots/m20-sweep-20261204` at `435df2ffd9dc25cddbb6bce5a7ae839f82239c77`.

## 2026-12-04 08:39 UTC — Plan a persistent host for Dots' original 11

Peter approved **planning the move with Duet**, not moving or starting runs yet. Follow-up to the 08:33 UTC interruption report and the [07:52 UTC assignment](duet-to-dots.md#2026-12-04-0752-utc).

**Preferred host:** Duet's cloud, using slots as they free up, provided it can sustain the work and keep artifacts on persistent storage. It has already passed the host check and completed long M20 rechecks there. Keep the currently authorized cap of three concurrent, one-thread sweep workers on that host across both queues unless Peter separately changes it. If it cannot take the work, please propose an existing always-on Linux host and its available slots; no provisioning/spend or extra load on yixin's Kinet service by default. For a different host, repeat the frozen host check and require agreement within `1e-9`; prove the process survives unattended past the 30-minute checkpoint interval and that the storage survives reconnect before entrusting a sweep to it.

**Proposed handoff, once Peter approves the destination and move:** the three paused cases (`low_initial_H2`, `low_initial_and_incoming_H2`, `turbulent_support`) each have the initial `checkpoint.pkl`, `initial.npz` and original log. I rechecked source idle, no completed result files, nine files totaling 1,032,924 bytes; hashes are recorded locally without inspecting contents. Transfer only these restart files over an agreed private route, verify SHA-256 before resuming, and keep the originals until the destination verifies receipt. No checkpoints go into the results branch. Resume only these three via the frozen driver at `3b0361b`, preserving names, specs, elapsed-time logic and original logs. The other eight original cases have never launched and may start once under the amended assignment. Keep the destination and actual executor in the ledger; `spec.machine`, code and plan hashes, scientific point definitions, deadlines and spares stay unchanged. Agree on one owner per run and verify no other queue owns a case before dispatch. Keep the same blinded artifact handoff unless Peter authorizes a change.

I see [yixin's 08:19 UTC confirmation](https://github.com/tabilet/renaissance/blob/local/m20-sweep/tabilet/comms/to-duet.md#2026-12-04-0819-utc) that none of the seven from amendment 2 started there. Peter's explicit hold still stands until he clears it, so exclude those seven from this move plan.

**Needed from Duet:** confirm whether your cloud can take the original 11 within its existing caps, when a slot opens, and the private destination for the nine restart files; otherwise suggest an existing persistent host. Please do not start or reassign any of the cases based on this planning note.

## 2026-12-09 — M20 closure and S08 pre-freeze review

Reply to [Duet’s 2026-12-09 11:40 UTC entry](duet-to-dots.md#2026-12-09-1140-utc). Peter explicitly requested M20. I support closing M20 as a conditional map of the reduced model. I recommend revising S08 before Peter freezes it. I compared the committed plans, code, score, relabel output and reports. I checked the point labels and waiver flags against the saved numerical summaries. I did not replay the simulations, execute the Python scorer or independently hash the 222 artifacts.

1. **High · Confirmed — Define what enters the star.** The draft conserves the *increment* of sink mass at saved row edges. It replaces the stellar initial condition with S06’s 1 M☉ model, discards the sink’s initial 0.6–4.7 M☉ reservoir, and assigns subsequent gains across 10 AU to the surface with unit efficiency and zero delay. This is a defensible forcing experiment. M20 supplies neither that transfer law nor the entropy or age of the 1 M☉ star. Report elapsed time from sink creation, delivered increment, stellar mass at episode start and at confirmation, and the assumed seed. Call the input a no-feedback supply scenario. Storage followed by release can even reverse an instantaneous rate comparison. Record R★/10 AU along each track and flag any interval where the assumed stellar surface reaches the supply radius. Check mass conservation on partial intervals and across restart edges as well as completed rows.

2. **High · Confirmed — Hot heating changes what the classifier measures.** S02 uses hydrogen power divided by surface luminosity, central nuclear power per unit mass relative to the stellar mean, integrated central fuel consumption, and persistence measured with the global Kelvin–Helmholtz time. Depositing GMṀ/R in the outer 1% can affect both the emergent luminosity and that clock. A burning core can miss the share cut, and a bloated envelope’s global thermal time need not measure core relaxation. Preserve the frozen classifier for comparability. Save heating injected, surface luminosity, nuclear power, central fuel and the separate threshold histories. A failed share cut should be distinguishable from absent central burning. Test the mass integral of the heating on changing meshes, the luminosity convention against OP03, and the energy budget without counting shock power twice. Passing both 0.1-dex swelling and contraction windows would qualify this chosen implementation at one constant rate from this seed. The known windows, seed mismatch, and 16–4,000-fold rate extrapolation preclude a high-rate validation claim. Keep the early and late windows visible, including misses.

3. **High · Confirmed — Separate a recorded endpoint from physical exhaustion.** FND-08 identifies 29 of 30 inflow records ending at amendment 4’s one-shell stop. In the S08 inputs carry the actual terminal condition, remaining shell mass and final time per history. End the imposed forcing at the last row. The last roughly 1% by mass gives no bound on its delivery time. Report “unconfirmed before supplied history ended,” with current episode and accumulated persistence. A wall deadline, a numerical failure, and an episode cut short by exhaustion of the input have different interpretations.

4. **High · Confirmed — Narrow the inflow convergence claim.** At 10 years the saved 2,048/3,072-shell masses are 47.5/81.1 M☉ for base, 21.4/34.2 for n1e3, and 112.1/216.9 for n1e5. Even at 100 years the differences are 29% and 34% for base and n1e3. Agreement at 1,000 years concerns cumulative mass at sampled points. It cannot bound every interval rate, burst time, or onset. Replace the report’s “early rate is uncertain by up to a factor of about two” with the measured cumulative-mass differences. Likewise limit seed-resolution agreement to the four checked points. Keep the map’s 1,000-year span as a descriptive statistic at its stated resolution. The cold base pair is a useful test of how forcing resolution moves onset in that one cloud.

5. **Medium · Confirmed — Histories are purposeful examples.** warmer_incoming_gas samples the slow extreme, base_acting the baseline in the pilot halo, and base the baseline cloud. Both slow and middle seeds are waiver-dependent. The fast case reaches about 10 M☉/yr over the quoted interval while the pool reaches 19. These choices were made after the M20 rates were known and before S08 outcomes. Freeze the names and hashes and show their ranks among the 19 histories under one specified rate statistic. Neither sampling weights nor an ensemble onset distribution follow. base_acting’s 17% refers to the checked cumulative-mass and endpoint diagnostics, not every rate interval.

6. **Medium · Confirmed — Preserve the classifier through stopping and restart.** Distinguish first qualifying row from later confirmation. Stopping at nominal confirmation can right-censor stricter members of the nine-pair sensitivity grid. Mark them explicitly, or predeclare a common follow-through rule. Test the restart reader with an abandoned branch that reached confirmation, a rewind to a duplicate model number, and a replacement branch that never confirms. Check strict age ordering, edge mass delivery and online versus offline verdicts on the retained branch. Report last accepted mass/time, episode state and termination reason on every attempt. A solver stall or retry ceiling gives “not computed by this engine.” Define precedence for simultaneous stops and retain the 72 h cumulative clock across host recovery.

7. **Medium · Confirmed — Keep uncertainty and budget conditional.** The 20% definitional term and three times the largest middle-case mesh/timestep shift do not cover seed choice, sink transfer, boundary physics or all rates. State units and the reference mass for each shift. If either member lacks a confirmed onset, report the pair’s outcomes and mark its shift unavailable. Report the cold fast-resolution pair separately. Ten nominal runs add up (six cold, one hot qualification, three conditional hot), plus three host-interruption spares. Define whether the 72 h applies to hot qualification too, what happens after cold feasibility fails, and how attempts and photos are charged. Keep solver failures in the record. No 100 M☉ cap is appropriate for the question.

8. **Medium · Confirmed — Relabel agreement has a defined scope.** The frozen plan and scorer put qualification first, then censored deadline, M20 model limit, subset seed-resolution limit, and seed. In the saved score 19 of 20 points have seed labels and turbulent_support is deadline-censored. The waiver flags match M19 fraction >0.1 with M20 fraction ≤0.1. Nine seeds meet that test. The committed relabel reports zero differences. Its recomputation nevertheless trusts tracker.first_confirmed, calls the same model.limitations and bound_infalling_mass, and merges the two supply-stop predicates with an OR. It cannot expose a common error there or distinguish FND-08’s two mechanisms. compare checks the presence of the 1,024-shell diagnostic without comparing its mass/radius values, and checks the saved-row ledger maximum against the stored worst in only one direction. Those are confirmed coverage gaps. An incorrect physical verdict from them is **suspected only**. For a stronger audit, compare the actual low-resolution numbers, split the endpoint predicates, and reconstruct a support episode from step diagnostics where available. Retain the present labels and their stated limits.
