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

## Family-effect refit (prep plan §5 item 3; Dots a0f8f7a item 5, 28354b6 item 2, eded28a items 1 and 2)

| Rule | Function | Test |
|---|---|---|
| Adaptive Gauss–Hermite (order 15) for every fit, no switch; agrees with plain order-150 GH to 1e-3 for s ≤ 2.5 | `analysis/refit.py: marginal_loglik` | `test_refit.Integration.test_adaptive_quadrature_matches_reference` |
| Order converged at large s and larger families (15 against 40) | `marginal_loglik` | `test_adaptive_order_converged_at_large_s` |
| Family effect z ~ N(0, 1) with two scales a_pos, a_unk; an unknown-only effect is representable | `marginal_loglik`, `fit` | `test_unknown_only_family_effect` |
| Dots' counterexample: a_pos = 0.005, a_unk = 1 gives E[p] = 0.36006, E[p²] = 0.16771 against E[p]² = 0.12964 | `predict` | `test_dots_counterexample_dependence_is_material` |
| Boundary only when both scales are below S_MIN or the penalized gain is not positive; a small positive scale with a material unknown scale is kept | `fit` | `test_small_positive_scale_keeps_a_material_unknown_effect`, `test_boundary_needs_both_scales_small` |
| Both scales, b_pos and b_unk, and probabilities on every row at z = −1, 0, 1 agree between orders 15 and 30, for multinomial and binary fits, scales 0.8 and 2.0, family sizes 1 + Poisson(1.5) and 1 + Poisson(6) | `fit`, `predict` | `test_fitted_parameters_stable_across_orders`, `test_binary_fit_stable_across_orders` |
| Laplace is order 1 and only a diagnostic | `laplace_loglik` | `test_laplace_is_order_one_and_only_a_diagnostic` |
| Inner mode convergence checked; unconverged mode is a failure | `family_modes` | `test_inner_mode_failure_raises_in_strict_mode` |
| A failed random-effects fit is retried and flagged, never replaced by the fixed-effects fit | `fit` | `test_failed_random_effects_fit_is_retried_and_flagged` |
| A true variance boundary uses the fixed-effects fit, flagged, loading 0 | `fit` | `test_true_boundary_uses_fixed_effects_and_says_so`, `test_zero_variance_data` |
| Zero variance reduces to fixed effects; a common shift cancels | `marginal_loglik` | `test_zero_variance_reduces_to_fixed_effects`, `test_common_shift_cancels` |
| Parameter recovery; sparse unknowns; separation flagged; P1 codes refused | `fit` | `test_recovers_parameters`, `test_sparse_unknowns`, `test_separation_is_flagged_and_finite`, `test_refuses_p1_codes` |

## Fit to generator (Dots 28354b6 item 1)

| Rule | Function | Test |
|---|---|---|
| P1 codes (−1, 1, 0) converted to refit's (0, 1, 2); anything else refused | `mockgen.encode_outcome` | `test_mockstudy.TestOutcomeLaw.test_codes`, `test_unknowns_are_not_read_as_negatives` |
| One conversion: intercepts absorb H's mean; s = 0 gives loading 0; sparse and constant fits keep the constant unknown | `mockgen.outcome_law` | `test_multinomial_at_nonzero_means`, `test_zero_variance_has_finite_loading`, `test_sparse_and_constant_fits` |
| An absent class the law needs (no negatives, no positives, no unknowns without a constant) is "unusable", never a division by zero | `outcome_law`, `UnusableLaw` | `test_absent_reference_class_is_unusable` |
| Non-finite laws fail; the two family scales pass through | `outcome_law` | `test_nonfinite_values_fail`, `test_scales_pass_through` |
| The frozen 0.25-of-total-variance fallback for an unestimable between-family variance is passed explicitly and flagged | `t2_laws` | `test_t2_between_variance_fallback_is_explicit_and_flagged` |
| Real-T2 laws need the EPS merger rate, measured between-family variance and effect directions; no synthetic fallback on that path | `mockgen.t2_laws`, `mockgen.draw` | `test_t2_laws_need_every_value`, `test_no_synthetic_fallbacks_on_the_t2_path` |

## Final decisions and records (Dots 28354b6 items 3 and 4)

| Rule | Function | Test |
|---|---|---|
| Imprecision decided before the gate: a wide P1a interval blocks the claim and P1b; raw test kept | `p1.evaluate_holdout` | `test_p1.FinalDecisions.test_wide_interval_blocks_the_claim_and_the_gate` |
| P1b's own imprecision blocks its claim | `evaluate_holdout` | `test_p1b_imprecision_blocks_its_claim` |
| Mock counts use final claims; raw counts kept as diagnostics | `mockstudy.summarize` | `test_mockstudy.TestEndToEnd.test_summary_counts_final_claims_not_raw_tests` |
| All units excluded in development: no feasible K, no crash | `p1.freeze`, `stratum_cuts` | `test_all_excluded_development` |
| Real T2 below 10 assessable positives: descriptive, separate from the mocks' fallback | `p1.freeze_t2` | `test_t2_entry_below_ten_positives_is_descriptive` |
| (c) grid fallback stays "target not reached" after a reaching recheck; both stages in the marks | `calibration.cell_c` | `test_calibration.BothStagesKept.test_fallback_mark_survives_a_reaching_recheck` |
| Every pilot pair's record kept: G0, G_L, G_U means and spreads, discard fraction, time, reason if unusable | `mockstudy.pilot_pair`, `Calibration` | `test_calibrate_path_with_lowered_usable_minimum` |
| One set of target holdouts per mock, shared by P1a and P1b | `mockstudy.scored_mock` | `test_shared_targets_for_both_contrasts` |
| A failed calibration without a passed conditional generator leaves P1 descriptive; P1b claimable only behind a claimable P1a; below T2's floor everything is descriptive | `calibration.main_run_modes` | `test_calibration.MainRunModes.test_failed_calibration_without_a_working_fallback_is_descriptive`, `test_t2_floor_overrides_everything` |
| The generator may replace only a failed permutation test (false claims); failed coverage, evaluability or a combined failure is never rescued (Dots 396161f item 1) | `rescuable_by_generator`, `main_run_modes` | `test_coverage_failure_is_not_rescued_by_the_generator`, `test_evaluability_failure_is_not_rescued`, `test_combined_failure_is_not_rescued`, `test_permutation_only_failure_is_eligible`, `test_reasons_match_p1a_calibration` |

## Later phases

| Rule | Phase |
|---|---|
| Reference independence: transitive dependency check, shared code limited to the HDF5 reader, hand-derived fixtures and one-sided planted errors on both paths (a0f8f7a item 2) | A5 |
| Failure injection: stalled or killed reference pass, disagreement, interrupted writes around durable commit and restart (a0f8f7a item 4) | A4, A5 |
| Adapter, digest, cadence and resource behaviour | T1, T2 (real runs, need approval) |
| Conditional generator after a failed permutation calibration (fresh seeds, pilot coefficients kept); marked pending in `p1.conditional_generator_test` | F (after T2) |
| Real input wiring: reducer records to P1's universe, pre-crossing flux summaries with sample count and longest gap, the sealed top-K record; the caller treats `UnusableLaw` as P1 descriptive | A5 |
| T2-fitted laws: feature laws, per-scenario directions, EPS merger rate, measured between-family spread; built only through `mockgen.t2_laws` | F |
| The 12-value coefficient grid, frozen in the amendment | G |
