# STG-04 3D comparison: rule, function and test table

Started in phases A1 and A2 (Dots, a0f8f7a, item 1). Each row maps one rule of the
accepted plan (`docs/drafts/stg04-3d-minimal-run-plan.md`, draft 11) to the code that
carries it and the test that checks it. Rows marked "later" belong to phases A3 to A7.
Test names are in `<module>.<Class>.<test>` form under `experiments/stg04_3d/`.

## Clock and save grid (§3, segment 2)

| Rule | Function | Test |
|---|---|---|
| Ages at z = 30, 22, 18, 16, 15 (Planck-like cosmology with radiation) | `common/clock.py: age_myr` | `common.test_common.Clock.test_plan_ages` |
| Elapsed from z = 30: 169.3 Myr to z = 15, 145.9 Myr to z = 16 (a0f8f7a item 3) | `age_myr` | `test_elapsed_segment_two` |
| Integrator agrees with the matter-plus-Lambda closed form | `age_myr_matter_lambda` | `test_integrator_matches_closed_form_without_radiation` |
| 1.1 Myr and 4.4 Myr grids; transient saves 153/102/38/26 (A), 132/81/33/21 (B) | `common/grid.py: schedule` | `test_counts_on_the_plan_grid` |
| Transient points on the grid, strictly before the endpoint | `schedule` | `test_transient_points_are_on_the_grid_before_the_endpoint` |
| Kept dumps are distinct extra saves; coincident saves refused | `check_distinct` | `test_kept_saves_are_distinct_extra_saves`, `test_coincident_saves_are_refused` |
| Fallback grids keep every kept save | `schedule` | `test_fallbacks_are_subsets_and_keep_every_kept_save` |
| Dump keys order by (time, cycle); unit hash is stable | `common/keys.py` | `test_order_and_hash` |

## T0 inventory (§6, read-only)

| Rule | Function | Test |
|---|---|---|
| Only allow-listed, read-only programs; no shell; no install or write words | `t0/inventory.py: plan, run` | `t0.test_inventory.*` (never runs a command) |

## P1 (§5.1, frozen)

| Rule | Function | Test |
|---|---|---|
| Core status: strict majority, exactly half ambiguous, unassigned tracers counted | `analysis/p1.py: core_status` | `test_p1.*.test_strict_majority`, `test_exactly_half_is_ambiguous`, `test_unassigned_tracers_count_in_the_denominator`, `test_fewer_than_ten` |
| Outcome order: positive, unknown through a core, unknown if lost, negative | `unit_outcomes` | `test_order`, `test_lost_is_unknown_never_negative`, `test_positive_outranks_unknown` |
| Eligibility: not cooled, not left-censored, at least 3 samples, valid features | `eligible`, `exclusion_reasons` | `test_each_condition` |
| Fitted weights; equal-weight rank fallback below 10 positives | `fit_arm`, `fallback_model` | `test_fallback_below_ten_positives` |
| Top K with hash tie-break; unknowns stay in the ranking | `top_k` | `test_ties_by_hash_and_unknowns_stay` |
| Gains G0, GL, GU | `gains` | `test_bounds_and_cancellation`, `test_hand_case` |
| K rule: min(K, E_pos) − E_hits ≥ 3, K ≤ N/2 | `choose_k` | `test_no_feasible_k` (two) |
| Families as unions of links; strata merged below 5 | `families_from_links`, `strata` | `test_union`, `test_strata_merge_small` |
| Permutations: 10,000 draws, unevaluable below 1,000 distinct, p = (1 + count)/(1 + draws) | `permutation_test`, `n_distinct_permutations` | `test_distinct_permutations`, `test_unevaluable_below_1000`, `test_ties_counted_in_p` |
| Found iff GL ≥ 3 and p ≤ 0.05; fixed sequence P1a then P1b | `permutation_test`, `evaluate_holdout` | `test_found_needs_gl_3_and_p`, `test_statuses_in_order` |
| Bootstrap: 2,000, discard below 2K, unstable above 5% | `bootstrap_interval` | `test_bootstrap_discards` |
| Imprecise when the G0 interval is wider than the positives | `is_imprecise` | `test_imprecise_when_interval_wider_than_positives` |
| Stop floor 10, too few families below 20 | `evaluate_holdout` | `test_statuses_in_order` |

## Mock-study calibration (§5.1)

| Rule | Function | Test |
|---|---|---|
| c(n) = k − 2: 66 at 1,000, 17 at 200; quoted tails | `analysis/binom.py: cutoff` | `test_calibration.*.test_c_of_n`, `test_tails_quoted_in_the_plan` |
| A grid value is usable at 100 of 200 pairs (99 is not), recheck included | `GridValue.usable` | `test_99_unusable_100_usable`, `test_99_makes_the_cell_uncalibrated`, `test_joint_recheck_uses_the_same_rule` |
| No usable grid value gives uncalibrated | `choose` | `test_no_usable_grid_value` |
| Smallest reaching value; fallback to greatest mean, smallest on ties | `choose` | `test_smallest_reaching_value`, `test_fallback_greatest_mean_smallest_on_ties`, `test_unusable_value_never_chosen` |
| (c) needs both increments separately; total room is not enough | `cell_c` | `test_p1a_reaching_cannot_carry_p1b`, `test_p1b_reaching_cannot_carry_p1a`, `test_total_room_alone_is_not_enough` |
| Dependent cells: (b) uncalibrated makes (c) uncalibrated; "not reached" carries | `cell_c` | `test_b_uncalibrated_makes_c_uncalibrated`, `test_b_not_reached_carries_into_c` |
| Infeasible above 20%, exactly 20% is not | `Cell.infeasible` | `test_exactly_20_percent_is_not_infeasible`, `test_above_20_percent_is_infeasible`, `test_k3_cannot_hold_plus_6` |
| **49563f1 case: K = 4, zero baseline; (b) holds +3, neither (c) size holds both; P1b descriptive, P1a still assessed** | `p1b_calibration`, `p1a_calibration` | `test_regression_49563f1_k4_zero_baseline` |
| P1b needs a feasible size in each of (b) and (c) | `p1b_calibration` | `test_no_feasible_b`, `test_regression_49563f1_k4_zero_baseline` |
| Infeasible (b) vetoes above c(n), adds nothing within it | `p1b_calibration` | `test_infeasible_b_vetoes_above_cutoff`, `test_infeasible_b_within_cutoff_adds_nothing` |
| Missing required coverage fails | `p1b_calibration` | `test_missing_required_coverage` |
| n = 199 fails, 200 passes, per (scenario, feasible size) | `p1b_calibration` | `test_n_199_against_200_per_feasible_size` |
| Per-size false claims in (b) and coverage in (b), (c) | `p1b_calibration` | `test_false_claims_in_b_at_a_feasible_size`, `test_coverage_failure_at_one_feasible_size`, `test_all_passing` |
| Coverage 90 ± 3 points; more than 10% unstable fails | `coverage_ok` | `test_band_and_unstable` |
| P1a: at most 66 of 1,000 false claims in (a) and (d), or (a) alone if (d) uncalibrated | `p1a_calibration` | `test_false_claims_66_of_1000`, `test_d_uncalibrated_rests_p1a_on_a_alone` |
| Evaluability at least 80%; infeasible cells left out of coverage | `p1a_calibration` | `test_evaluability_80_percent`, `test_infeasible_cell_left_out_of_coverage` |

## Mock generator and orchestration (§5.1)

| Rule | Function | Test |
|---|---|---|
| Pilot, recheck, scored, target and test streams never share draws | `analysis/mockstudy.py: stream` | `test_mockstudy.TestStreams.*` |
| Whole pre-exclusion families resampled; eligibility applied inside the mock | `mockgen._families`, `mockgen.draw` | `test_whole_families_resampled`, `test_eligibility_applied_inside_the_mock` |
| Fewer than 20 families: small-T2 law | `mockgen._small_law` | `test_small_t2_law_below_20_families` |
| B⊥ independent of F's residual; (d) sets B_F to zero | `mockgen.draw` | `test_bperp_independent_of_f_residual`, `test_scenario_d_sets_bf_to_zero` |
| Effects enter the positive logit only; constant-unknown mode | `mockgen.draw` | `test_effects_enter_positive_logit_only`, `test_constant_unknown_mode` |
| Targets conditioned on size (2K) only; holdouts below the stop floor or with few families are kept | `fresh_holdouts` | `test_discards_only_below_2k`, `test_returns_none_when_target_unreachable` |
| Uncalibrated cells draw no scored mocks; end-to-end verdicts | `calibrate`, `run_cell`, `summarize` | `test_calibrate_*`, `test_scored_cell_a_and_verdict`, `test_scored_mock_reproducible` |

## Family-effect refit (prep plan §5 item 3, a0f8f7a item 5)

| Rule | Function | Test |
|---|---|---|
| Laplace agrees with 80-point Gauss–Hermite: within 0.5% at s ≤ 0.8, 1% at s = 1.5 (measured 0.004%, 0.13%, 0.56%) | `analysis/refit.py: laplace_loglik, quadrature_loglik` | `test_refit.*.test_agree_for_one_random_effect`, `test_quadrature_order_converged` |
| Zero variance reduces to fixed effects; boundary at S_MIN | `fit` | `test_zero_variance_reduces_to_fixed_effects`, `test_zero_variance_boundary` |
| Identifiable contrasts: a common shift cancels | `laplace_loglik` | `test_common_shift_cancels` |
| Parameter recovery; sparse unknowns; separation flagged | `fit` | `test_recovers_parameters`, `test_sparse_unknowns`, `test_separation_is_flagged_and_finite` |

## Later phases

| Rule | Phase |
|---|---|
| Reference independence: transitive dependency check, shared code limited to the HDF5 reader, hand-derived fixtures and one-sided planted errors on both paths (a0f8f7a item 2) | A5 |
| Failure injection: stalled or killed reference pass, disagreement, interrupted writes around durable commit and restart (a0f8f7a item 4) | A4, A5 |
| Adapter, digest, cadence and resource behaviour | T1, T2 (real runs, need approval) |
