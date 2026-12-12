# M21: independent audit of M20's map (draft plan)

Draft 1, 2026-12-12. Written for Peter and Dots to review. Nothing here is frozen, recorded or
run; M21's status rows are unchanged. Once approved, the audit rules below go into M21's frozen
plan (`experiments/m21/plan.json`) before any audit value is computed.

## Why

The narrowed paper rests on M20's map alone. M20's relabel agrees with the frozen scorer, but it
shares the scorer's inputs (FND-09): it trusts `tracker.first_confirmed`, calls the model's own
`limitations()` and bound-infalling mass, treats FND-08's two inflow stops as one, checks only that
the N = 1,024 values exist, and checks the ledger in one direction. M21's specification says its
plan settles FND-09 before relying on M20's labels. Dots' S08 closure review (c81923f) puts this
audit first.

## What the paper relies on

Each claim gets one audit verdict. These are the outline's (draft 4) map claims.

| ID | Claim | Source |
|---|---|---|
| C1 | 19 grid entries form a seed; `turbulent_support` is censored, not seedless | labels |
| C2 | Seed mass 0.00883 to 0.06526 Msun (7.39-fold), radius 1.5 to 2.4e11 cm | seed state, tracker |
| C3 | Sink mass at 1,000 yr 95.38 to 36,308 Msun (381-fold) | inflow history |
| C4 | Termination 19 kyr to 4.7 Myr; 98.8 to 99.0% delivered; 18 one-shell stops and 1 other | final state, history |
| C5 | 9 of 19 seeds are waiver-dependent; the H- free-free scaling leaves 2 seeds unchanged | limitation rule |
| C6 | Seed within 5.1% at 4 points; early inflow fails at 3 of 4; 1,000-yr masses within 10% | convergence runs |
| C7 | `base_control` matches `base` | control |

## What "independent" means here

- New code, `experiments/m21/audit.py`, that imports nothing from `experiments/` (no `Collapse`,
  `SupportTracker`, `spatial.support`, `limitations()`, `specific_energy()`, `sweepscore` or
  `relabel`). It reads the saved arrays with NumPy, the JSON files, and the tracker pickle as plain
  data.
- It computes pressure, forces, energies and the stop predicates with its own formulas, written
  from the plan text and the M14/M17/M19 reports rather than from their code.
- It still shares two things, and the report will say so: the opacity fit functions (A4 calls
  them; it reapplies the rule but cannot test the fits) and the saved states themselves (it
  cannot detect an error in the time integration that produced them).
- It needs no SciPy, so it runs here in the cloud in minutes. Nothing runs on yixin for Tier A.

## Tier A: read-only checks on the committed artifacts

All 32 runs are in `experiments/m20/sweep-runs/` (222 files under `SHA256SUMS`).

- **A1 Integrity.** Hashes of all 222 files, the plan hash and the code hashes against commit
  4a12f2b5, by a short separate routine.
- **A2 Seed identity.** Seed mass and radius from `seed_state.npz` arrays at the tracker's
  recorded shell index (`m_edge`, `r`), and the state's time against the recorded support time.
  Covers C2 and the N = 1,024 values (FND-09's one-directional `compare`).
- **A3 Support at confirmation.** For the tracked inner shells of each seed state, recompute with
  own code the thermal-pressure and gravity forces, their rms residual, the inner Mach number, the
  outer infall Mach number and the inward flux. Compare each with M14's thresholds (residual 0.28,
  inner Mach 0.25, viscous fraction 0.10, outer infall Mach 0.05) and with the tracker's recorded
  values, and report the margin. Limit: this checks the state at confirmation, not that support
  held for the whole window (about one sound crossing, roughly 0.6 days at `base`). Only Tier B can
  check the window.
- **A4 Model-limited fractions.** Reapply M19's rules (a) to (d) and the M20 waiver per tracked
  shell, from the written rules. Report, for each seed, both fractions and the largest share any
  counted out-of-range term carries under each rule, so the distance from the 0.1 threshold is
  visible. Covers C5.
- **A5 Both stop predicates, kept apart.** For every inflow phase, from the final state and from
  the saved `k` and budget columns: when "all but the outermost shell in the sink" first held, and
  whether "no bound infalling shell" ever held; the outer shell's mass fraction, velocity and
  binding sign, with the binding computed under a range of thermal-energy assumptions so only a
  robust sign counts. Covers C4 and FND-08.
- **A6 Undelivered shell, as a scale only.** A pressureless radial-infall estimate of when the
  outermost shell would reach the sink. Reported as an estimate that sizes the gap between the
  recorded termination and that shell's delivery, never as a result or a corrected supply end.
- **A7 Sink series.** Sink mass never decreases; the saved budget closes on every row; the saved
  rate matches the change between rows; the 10, 100 and 1,000 yr masses by linear interpolation and
  by the bracketing rows, so the sampling bracket is visible. Covers C3 and C6.
- **A8 Ledger, both directions.** The stored worst equals the maximum over every saved row of both
  phases, and stays under 1e-2.
- **A9 Censored and control runs.** The deadline values of `turbulent_support` and
  `base_acting_1024`; `base_control` against `base` on every shared row (C7).
- **A10 Every map number.** Regenerate the M20 report's table and every number in the outline from
  the raw files, and diff against the text. This is also the first piece of M21's row 3.

## Tolerances and verdicts (to freeze before computing)

- Values read directly (indices, counts, reasons, hashes): exact.
- Values recomputed by a different formula from the same arrays: relative 1e-9.
- A3 forces and Mach numbers: each recomputed value on the same side of its threshold as the
  tracker's; agreement with the tracker within 1% relative, else reported as a difference.
- A5 binding: counted only when the sign holds across the thermal-energy range.
- Each claim gets one verdict: **audited**, **audited with a stated qualifier**, **not auditable
  from saved data** (with the reason), or **contradicted**.
- No recorded artifact, label or score is edited. A contradiction becomes a new FND entry, and the
  claim is dropped from the paper or qualified, on Peter's decision.

## Tier B: replay of the support window (optional, yixin, needs your go)

The saved files cannot rebuild a support episode: the history keeps one row every 1,000 steps,
the tracker keeps only its first confirmation and last test, and checkpoints were not kept. The
only way to check the window is to replay a seed phase with a hook that saves full states through
the confirmation window, then apply A3 to each saved state.

- Bitwise only on the run's original host and toolchain. Four grid entries ran on yixin and
  qualify (`base_acting_m1e7`, `low_initial_H2`, and for example `low_initial_and_incoming_H2`, waiver-dependent, 35.9 h; `base_acting_c10`,
  34.2 h). Cloud-run entries such as `base` or `warmer_incoming_gas` would be cross-host replays,
  compared with the saved rows within a tolerance rather than bit for bit.
- Cost: each replay is its full seed phase, 10 to 66 hours as recorded; up to four in parallel on
  yixin.
- I suggest deciding on Tier B after Tier A, and only for claims Tier A leaves "not auditable".
  Exact commands will come then.

## Tier C: a second pair of eyes

Dots recomputes a few of the A10 numbers from the raw files with its own code, as it already did
for the 381-fold and 7.39-fold contrast.

## Where it sits in M21

1. Row 1, "Freeze the claims and the paper outline": the claims table above, outline draft 4 and
   this audit's rules go into `experiments/m21/plan.json`, frozen.
2. Row 3's audit part, Tier A: `audit.py`, its known-answer tests (a synthetic hydrostatic core
   that must pass A3 and a perturbed one that must fail; synthetic shell sets for each stop
   predicate), then `audit.json` and an audit section in the M21 report.
3. FND-09's disposition from that result; Tier B only if you approve it.
4. Then row 2 (the supply clock, which needs A5 and A6), row 3's remaining number checks, and the
   manuscript.

## One thing already visible

A quick look while writing this, not yet an audit result: `warmer_incoming_gas` also ended with
every shell but the outermost in the sink. Its outermost shell (1.1% of the gas) is recorded as
bound and moving outward at about 26 m/s. So "no bound infalling shell left" was true at that
moment, but that gas is bound and was never delivered either, and a rough pressureless estimate
puts its return millions of years later. If A5 confirms this, the outline's "in 18 of 19 points
the outermost bound, infalling shell was never delivered" should read that the outermost shell was
undelivered in all 19, infalling in 18 and moving outward in one.
