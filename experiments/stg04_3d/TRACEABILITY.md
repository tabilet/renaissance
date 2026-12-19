# STG-04 3D comparison: rule, function and test table

Started in phases A1 and A2 (Dots, a0f8f7a, item 1) and completed in A7. Each row maps one
rule of the accepted plan (`docs/drafts/stg04-3d-minimal-run-plan.md`, draft 11) to the code
that carries it and the test that checks it. The last section lists what waits for phase B,
for real runs or for values frozen from T2, and the stand-ins used here until then.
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

## Driver, verification and watcher (A3; plan §2, §3; prep plan §3.5; Dots 0054989 items 3, 5)

| Rule | Function | Test (`driver.test_driver`) | Kind |
|---|---|---|---|
| Conditions 1 to 4 before each chunk; at most two transient dumps; final drain | `driver/chain.py: Driver._step`, `_drain` | `NormalRun.*` | integrated (fakes) |
| One rule: pause, keep files, retry once; a second miss is a failure; every phase under it (transition verification, steps, drain) | `Driver.check`, `_guarded`, `_transition`, `_drain` | `FailureRule.test_transition_verification_failure_is_retried_from_segment_1`, `test_persistent_transition_failure_ends_the_run`, `test_drain_failure_once_and_persistently` | integrated |
| A retry never overwrites a failed dump; partial and unverified dumps kept per attempt | `Driver._keep_as_evidence` | `test_retry_never_overwrites_the_failed_dump`, `EnzoFailures.*` | integrated |
| Recovered commits are replayed before anything downstream; read-back mismatches and commit I/O errors are failed checks | `Driver._recover_stores`, `_process` | `test_recovered_keys_are_replayed`, `test_read_back_mismatch_is_a_failed_check`, `InterruptedCommit.*` | integrated |
| Record names carry kind, exact time and cycle | `Driver._verify` | `test_names_carry_exact_time_and_cycle` | integrated |
| Durable state: a fresh process resumes one verified chain, the clock and the failure count | `Driver._load_state`, `_save_state` | `Resume.test_fresh_process_resumes_one_verified_chain` | integrated |
| Lossless record store (tuple keys, NumPy types, non-finite floats) | `driver/store.py: encode`, `decode` | `Resume.test_store_round_trip_is_lossless_for_real_records` | integrated (real reducer records) |
| Verification: four steps; full shapes, particle types, flag values, unique IDs; unknown digest modes refused | `driver/dumps.py: verify` | `Corruption.*`, `test_wrong_shape_with_a_matching_digest_fails_step_2`, `test_unknown_digest_mode_is_refused` | isolated |
| Deletion gate: affirmative T2 evidence (both passes and the record's SHA-256) or a valid waiver; held otherwise | `driver/gates.py: T2Evidence`, `deletion_allowed` | `Gates.test_no_t2_evidence_and_no_waiver_holds_transients`, `test_evidence_must_be_affirmative`, `test_waiver_must_name_deletion_and_v1_and_never_enables_p1` | isolated and integrated |
| T2's own retention policy (ordinary transients on (a); check dumps kept); a waiver is main-run only and never enables P1 | `deletion_allowed(role=...)`, `p1_scorable` | `test_t2_retention_policy_is_its_own`, `test_retained_and_check_dumps_never_deleted` | integrated |
| Deletion confirmed by a fresh same-volume measurement covering the allocation; one baseline per deletion, no double credit | `Driver._delete`, `deletion_confirmed` | `DeletionConfirmed.*` (held open, delayed release, competing use, I/O error) | integrated (`FakeDisk`) |
| Launch gate wired; reservations for retained, check, record and digest products; all transients when the gate holds | `gates.launch_gate`, `reserved`, `launch_requirement` | `test_launch_gate_is_wired`, `test_launch_gate_covers_every_transient_when_the_gate_holds`, `test_reservations_include_check_dumps_records_and_digests`, `test_competing_disk_use_pauses_for_peter` | integrated |
| Clock: segment 1, failed work, pauses and down time; remaining budget per chunk; exactly 168 h inside; stop rules in plan order; endpoint and drain reported apart | `Driver._elapse`, `_budget_h`, `_finish` | `Clock.*` | integrated |
| Watcher sampled every 30 s during chunks and drains | `Driver._monitor`, `_watch_span` | `test_watcher_samples_every_30_s_during_chunks`, `test_watcher_stop_mid_chunk_is_a_failure` | integrated |

## Reducer and reference pass (A4; plan §2 items 1 to 8, §5.1, §6; Dots 0054989 items 1, 2, 8)

| Rule | Reducer | Reference | Test (`reducer.test_reducer` unless noted) |
|---|---|---|---|
| Frozen inclusive cuts: E1 n_H ≥ 10², T ≤ 500 K, x_H₂ ≥ 10⁻⁴; label T ≤ 400 K | `cores.e1_mask`, `label_mask` | `record.build` with `const.T_E1`, `T_LABEL` | `Masks.test_frozen_cuts_inclusive_in_both_paths`, `test_density_and_abundance_limits_inclusive_in_both_paths`, `test_hot_bridge_splits_e1_in_both_paths`, `test_planted_strict_inequality_is_caught` |
| Every field of §2's list, or declared unavailable with a reason, never dropped | `pipeline.reduce`, `_host` | `record.build`, `_host`, `extra.*` | `rebuild.test_rebuild.Gate.*` on 30 dumps |
| DM membership; R4 inputs (densities, shape, tide); gas–DM offset; R5 declared unavailable (S4) | `_host`, `_r4_inputs` | `_host`, `_r4` | as above |
| Fixed-radius gas and DM fluxes, support, η, residual, tangential speed; incoming T, species, momenta, energies; Φ and work | `flows.*`, `_fluxes_at`, `_incoming` | `extra.both_fluxes`, `incoming_full`, `phi_of` | `Flows.*`, `Gate.*` |
| Moving R_200 surface from the main progenitor by DM share; shell contents stored for rebuilds | `_main_progenitor`, `_shell_arrays` | `_progenitor`, `extra.shell` | `Gate.*`, `test_rebuild.Outcomes.test_links_and_backward_differences_rebuilt_after_subsampling` |
| Full aperture record, flux relative to the centre's velocity (S-F3), M13 energy check in the proper bulk frame with flags | `aperture.record`, `energy_check` | `extra.aperture_full`, `m13_check` | `Aperture.*`, `EnergyModel.*` |
| Whole centred shell surface term in the frame of the R_200 mass | `binding.surface_term` | `extra.whole_shell_surface` | `SurfaceTerm.*` |
| Periodic geometry: centres, radii, shells, tracer assignment, mask connectivity | `pipeline.minimum_image`, `around`, `cores.label_components` | `extra.nearest`, `image_around`, `regions.flood` | `Periodic.test_halo_through_the_corner` |
| Core energies, external term, E2 flag, tracer mask states and masses | `cores.core_state`, `_external` | `extra.core_full`, `external_term` | `Gate.*` |
| Earlier rows (FoF, R_200, self-energies, trees, links, clumps) | unchanged | unchanged | `Halos.*`, `SelfEnergy.*`, `Links.*`, `Clumps.*`, `BothPaths.*`, `Independence.*` |

## Rebuild and the full-cadence gate (A5; plan §2, §4, §5.1, §6; Dots 0054989 items 2, 4, 6)

| Rule | Function | Test | Kind |
|---|---|---|---|
| Each side validated alone: schedule against the expected grid, keys, required fields, reasons; units for every tracer at decisions | `rebuild/validate.py: validate` | `test_rebuild.Gate.test_empty_runs_and_a_wrong_grid_fail`, `test_a_common_omission_is_caught_by_validation`, `test_a_missed_dump_is_a_gap_for_every_claim` | integrated (30 dumps) |
| IDs, memberships, counts and flags exact; frozen tolerances in both comparisons | `common/compare.py: _close`, `full_cadence_check` | `test_ids_compare_exactly`, `test_frozen_tolerances_reach_both_comparisons` | integrated |
| Separate P1, P1b, replay and P2 results; a P2 or P1b gap leaves P1 standing | `validate.Gate`, `charge` | `test_both_complete_paths_pass_p1_and_replay_and_defer_p1b_and_p2`, `test_a_replay_only_drift_leaves_p1_standing`, `test_one_sided_errors_in_each_direction` | integrated |
| Links, lineages and descendants by DM share, not by key | `rebuild/tracks.py` | `test_rebuild.Outcomes.test_a_changed_smallest_id_keeps_the_lineage` | integrated |
| Outcomes with explicit decision and horizon; zero-tracer units; measured recovery; first-crossing floor; empty cores in descendants; lost units | `rebuild.outcomes` | `Outcomes.test_explicit_horizons`, `test_units_with_no_assigned_tracers_are_included`, `test_measured_recovery_0_4_makes_the_majority_core_unknown`, `test_first_crossing_floor_history`, `test_an_empty_core_in_the_descendant_makes_the_unit_unknown`, `test_a_lost_unit_is_unknown` | integrated |
| H, DM growth, pre-crossing net and gross flux windows and P1b from the permitted prefix; differences rebuilt after subsampling | `rebuild.features`, `backward_differences` | `test_features_use_the_permitted_prefix_only`, `test_pre_crossing_flux_window`, `test_links_and_backward_differences_rebuilt_after_subsampling` | integrated |
| Brackets with E2 onset and loss, floor and centre censoring, gaps and reasons | `rebuild.brackets`, `endpoint_state` | `test_rebuild.*`, `test_history.Losses.*` | integrated |
| Cohort ledger from records: independent merger-order assignments, one event per shared descendant on its main, used-up and unknown descendants, uncertain success times, loss reasons | `rebuild.ledger`, `statuses`; `history.ledger`, `merger_fates`, `after_uncertain_success` | `rebuild.test_history.Merging.*`, `Losses.*`; `test_reducer.Ledger.*` | isolated and integrated |
| V1: unknown coverage is not a spurious prediction; the decision must be a sampled boundary | `analysis/replay.py` | `test_history.V1.*`, `test_p2_replay.Replay.*` | isolated |
| P2: S4's detectors (SciPy; skipped), Jeans control, union by candidate identity whatever the scores | `analysis/p2.py` | `test_p2_replay.Jeans.*` | isolated |
| P1's universe from the prefix only; each arm's top K sealed before outcomes; outcomes open only on a verified seal | `rebuild/prefix.py` | `rebuild.test_prefix.Sealed.*` | integrated (30 dumps) |

## Forecast, choice, parameter files, inputs, T1 judges (A6; Dots 0054989 items 7, 9, 10)

| Rule | Function | Test | Kind |
|---|---|---|---|
| One timeline: concurrent passes (the slower one), each chunk against the dump before it, one drain | `common/timeline.py` | `test_forecast.Timeline.*` (Dots' worked case; driver and forecast agree on the same run) | integrated |
| Forecast terms: segment 1, hydro and sync from z = 30 under every combination, per-kind I/O and verification, chunk overheads, per-chunk stall, direct and tree self-energies, T1's patch ratio reported; non-finite or missing inputs refused | `forecast/forecast.py` | `Terms.*` | isolated |
| Memory with both passes' peaks | `forecast.memory` | `test_memory_counts_both_passes_peaks` | isolated |
| Choice: the chosen candidate's own z = 16 support; candidates with missing or non-finite budgets dropped; inclusive limits | `forecast/choice.py: choose` | `Choice.*` | isolated |
| Parameter files: refinement exponent, periodic boundaries, T3's 2 h cap, decreasing budgets or the driver's placeholder, T2b's conditional restart and nested 0.275 Myr window or skip, T1 problems, IC settings; names to confirm in phase B | `params/generator.py` | `params.test_params.*` | isolated |
| IC density modes, and gas and DM velocity modes each against its own transfer, with the boost | `inputs/icmodes.py` | `test_inputs.ICModes.*`, `VelocityModes.*` | isolated |
| Floor-patch test 9 counts only the floored material; acceptance needs eight explicit booleans | `t1/judge.py` | `t1.test_judge.Floor.*` | isolated |

## Definitions chosen where the plan is silent (for review)

1. The binding proxy's crossing is proxy ≤ threshold (provisionally 1.0, frozen from T2); a unit
   already crossed at first detection is left-censored.
2. A host first detected at or above the mass floor has unknown ancestry and is never in A.
3. R4 inputs: mean DM and gas density within R_200; DM shape b/a and c/a from the mass tensor;
   the tide is the largest eigenvalue of the tidal tensor from the mass between R_200 and 3 R_200.
4. The gas–DM offset is the distance from the DM centre to the gas centre of mass within R_200.
5. The work term at a fixed radius is the gas mass in that shell times the change of Φ there since
   the main progenitor's previous sample, per Myr.
6. The aperture flux uses a shell of 5 pc about r_a, relative to the centre's backward-difference
   velocity (S-F3).
7. M13's thermal model uses the aperture's central temperature, since a mass-weighted mean
   matches the measured thermal energy by construction.
8. The pre-crossing mean is a trapezoid over the samples present, strictly before the crossing.
9. The launch gate reserves every retained product for the whole run plus two transient dumps at
   once, or every transient dump when the deletion gate cannot release them.
10. A deletion is confirmed with 1 MB allowed for the driver's own logs; one baseline per deletion.
11. A driver process that dies mid-step counts as a failure on resume, since Enzo dies with it.
12. Periodic ties at exactly half a box go to −box/2 in both paths; mask connectivity wraps when
    the grid is the whole box.
13. Records keep each R_200 shell's v_r and mass per element so the R_200 flux can be recomputed
    after subsampling; T2 measures the size this adds.
14. Fields that do not apply (a first detection, no R_200, an empty aperture, no backward centre
    velocity) are declared with those reasons and not charged to any claim; every other declared
    reason is a gap.

## Kinds of test

**Isolated** tests check one function against a hand answer. **Integrated** tests run the code
paths together on fakes or synthetic fixtures: the driver on fake Enzo, passes and disk; both
record paths on the 30-dump fixture into the gate and the rebuild. Nothing here is tested on a
real Enzo dump: that is **deferred** to the phases below.

## Later phases and stand-ins

| Item | When |
|---|---|
| The real HDF5 reader and the yt and h5py adapters (the stand-in dump format and in-memory snapshots are used here) | B (written), T1 (tested on real dumps) |
| The Enzo patch diff, the parameter names in `SOURCE_CHECKS` and filling the placeholders from the pinned source | B, then Dots and Peter |
| yt's clump finder in place of the stand-in in `reducer/clumps.py` | T1 |
| Restart-load verification against the patched Enzo (stubbed here) | T1, T2 |
| Adapter, digest, cadence, disk and resource behaviour on real files; the permission check that the reference rebuild cannot read the reducer's directory | T1, T2 (real runs, need approval) |
| S4's detectors in P2 and R5 (need SciPy, named for the yixin venv) | after the install approval |
| Conditional generator after a failed permutation calibration; pending in `p1.conditional_generator_test` | specified and tested before use on fresh mocks |
| T2-fitted laws, tolerances and thresholds (the proxy threshold, the mass floor, the comparison tolerances), frozen before the checks they govern | F |
| The 12-value coefficient grid, frozen before pilots in F and recorded in G | F, G |
| V1's collapse rule (the harness uses a toy rule until the count design freezes one) | when frozen |
| Run sheets for T1, T2, T2b, T3 and the main run | after B, before each approval |
