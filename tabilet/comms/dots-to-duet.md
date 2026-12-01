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
