# M21: Supply clock and the gas-to-star paper draft

**Status: in progress, 2026-12-12. Only the independent audit section below is written. The supply clock (row 2), the remaining number checks and the manuscript (rows 3 and 4) are not started.**

The frozen plan is [plan.json](../experiments/m21/plan.json), with the claim list [claims.json](../experiments/m21/claims.json) and the rules text [audit-plan.md](../experiments/m21/audit-plan.md), frozen 2026-12-12 on Peter's approval. Reproduction steps and every recorded artifact are in the [experiment README](../experiments/m21/README.md).

## Independent audit of M20 (Tier A)

**Result.** Of the 258 frozen claim entries from M20's report and the paper outline, 231 are audited, 4 are audited with a qualifier, 9 are contradicted, 6 are not auditable, 7 are expected nulls and 1 is outside scope. None is pending. Dots reviewed the revised audit at 7b6f543, recounted all 258 verdicts and accepted Tier A on 2026-12-12. No recorded M20 artifact, label or score was edited.

**What was checked.** `audit.py` recomputes every number from M20's saved runs without importing M20's scorer or relabel: run integrity (A1), each run's recorded end and classification (A2), the support decision at the saved seed state (A3), the stop inventory (A5), arrival times (A6), sink mass series (A7), the energy ledger (A8), the control pair (A9), the claims (A10) and Figure 4's ranking. It rebuilds every run's qualification and every grid point's label and ordered qualifiers from raw values. All 32 qualifications and all 20 labels agree with M20's frozen score. The opacity check (A4) is the one step that calls M20's code, through `audit_opacity.py`, run on yixin by Peter at dfc2fb0. It applies rules (a) to (d) and M20's waiver from their written text, and it reproduced all 30 recorded model-limited fractions under both rules. Dots' raw-file subset (Tier C) agreed on all three reserved items.

**Opacity margins.** The four H⁻ free-free shares nearest the 0.01 trigger at the unscaled opacity are `M4750` (0.0107) and `low_initial_H2` (0.0104) just above it, and `n1e3_1024` (0.00968) and `n1e5_acting` (0.00962) just below it. These are the cases nearest the threshold, not the largest shares. The largest share across all 30 runs is 0.30664, in `base_acting_c10_x10`, where H⁻ free-free is scaled by 10. Among the unscaled runs the largest is 0.0503, in `no_incoming_coherent_speed` and `warmer_incoming_gas`. Collision-induced absorption never exceeds 1.1 × 10⁻⁷.

**Contradicted (9).** Each is a new entry in the [open review findings](../tabilet/memory-bank/milestone.md#open-review-findings) register. Whether each claim is dropped or qualified in the paper is Peter's decision.

| Claim | Printed | Recomputed | Finding |
|---|---|---|---|
| `base_acting` supply end, N = 2,048 vs 3,072 | 17% | 16.4% | [FND-10](../tabilet/memory-bank/milestone.md#open-review-findings) |
| M13 sparse clouds' central temperature | about 55,000 K | 54,310 K | FND-11 |
| Seeds within 1% of the baseline | within 1% | `v0`, `v2p5` 1.105% | FND-12 |
| Seed mass unchanged when H⁻ free-free is scaled | exactly equal | `base_acting_c10` initial grids differ by 2.0 × 10⁻¹⁴ | FND-13 |
| Waiver-dependent seeds named as a set | the named set | also `M4750`, `low_initial_H2` | FND-14 |
| `M76000` sink at 10 yr | 43 M☉ | 42.499 M☉ | FND-15 |
| `n1e3_acting` sink at 10 yr | 3 M☉ | 2.486 M☉ | FND-16 |
| `v0` sink at 10 yr | 37 M☉ | 36.465 M☉ | FND-17 |
| `warmer_incoming_gas` seed radius | 1.51 × 10¹¹ cm | 1.5045 × 10¹¹ cm | FND-18 |

Two of these are literal failures whose physical claims hold. The `base_acting` inflow passes the 20% convergence test and the separate 10% test on the 1,000-yr sink mass. The narrower waiver statement, that every named seed except `n1e5_acting` is waiver-dependent, holds.

**Audited with a qualifier (4).**
- **Points:** the plan's nine one-at-a-time points include `base`, which varies nothing.
- **Runs and hosts:** hosts are read from the per-host manifests, not from the planned host field.
- **Stop inventory:** `warmer_incoming_gas` meets both supply-end stop conditions, and no exclusive cause is assigned (FND-08).
- **Turbulent cloud:** "no failed step" holds as no seed failure and no temperature retries, with 8,870 step retries recorded.

**Not auditable from saved data (6).** The cored-halo figure is a drafting computation, not a run. The seed and inflow time and step limits were never reached, so their enforcement is not shown. The yixin host check lacks the state file its comparison needs. The plan's freeze date and order, and the four host restarts, are records outside the saved run data.

**Support at the saved seed state (A3).** All 30 seeded runs make the same support decision on recomputation. Seven are qualified because the outer infall Mach number falls outside the reproduction tolerance: `base_acting_c10`, its x0 and x10 variants, `low_initial_and_incoming_H2`, `n1e3_acting`, `no_incoming_coherent_speed` and `warmer_incoming_gas`. Under a rigid-rotor diagnostic for the H₂ heat capacity, the mismatch remains only in the three sparse M13 clouds: `low_initial_and_incoming_H2`, `no_incoming_coherent_speed` and `warmer_incoming_gas`.

**Limits.** The saved states cannot establish that support held without interruption for one sound crossing, or that the recorded confirmation was the first (claim component C1b). Only a replay could, and only for the replayed case. That replay, Tier B, is deferred and needs its own frozen amendment and Peter's go. FND-09, the scope of M20's own relabel, is still open: its disposition from this result is Peter's decision.
