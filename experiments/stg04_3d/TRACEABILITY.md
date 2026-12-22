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
| A terminal stop (second failure, 7 days, a lost record whose dump is gone) is persisted and enforced before any work; one failure plus a driver death starts no chunk; the launch gate is checked whenever nothing is verified, resumed or not (Dots b31a858 item 2) | `Driver._stop`, `_load_state`, `_run` | `driver.test_round2.Stops.*` | integrated |
| On resume every processed dump's two records are audited from the state's own list (present, hashed, agreeing); a lost or corrupt one is replayed from its native dump, or the run stops if that dump is gone | `Driver._audit`, `RecordStore.verify` | `driver.test_round2.Audit.*` | integrated |
| A dump counts as processed only when both records hold every product the native dump calls for | `Driver._process`, `grid_products` (the real run plugs in the per-dump schema) | `driver.test_round2.Products.*` | integrated (fakes) |
| Dump j-1's unwritten records and digests reserved while j is written; a deletion confirmed only by its full allocation, no absolute allowance | `Driver._reserved_unwritten`, `gates.deletion_confirmed` | `driver.test_round2.Space.*` | isolated and integrated |
| Lossless record store (tuple keys, NumPy types, non-finite floats) | `driver/store.py: encode`, `decode` | `Resume.test_store_round_trip_is_lossless_for_real_records` | integrated (real reducer records) |
| Verification: four steps; full shapes, particle types, flag values, unique IDs; unknown digest modes refused | `driver/dumps.py: verify` | `Corruption.*`, `test_wrong_shape_with_a_matching_digest_fails_step_2`, `test_unknown_digest_mode_is_refused` | isolated |
| Deletion gate: affirmative T2 evidence (both passes and the record's SHA-256) or a valid waiver; held otherwise | `driver/gates.py: T2Evidence`, `deletion_allowed` | `Gates.test_no_t2_evidence_and_no_waiver_holds_transients`, `test_evidence_must_be_affirmative`, `test_waiver_must_name_deletion_and_v1_and_never_enables_p1` | isolated and integrated |
| T2's own retention policy (ordinary transients on (a); check dumps kept); a waiver is main-run only and never enables P1 | `deletion_allowed(role=...)`, `p1_scorable` | `test_t2_retention_policy_is_its_own`, `test_retained_and_check_dumps_never_deleted` | integrated |
| Deletion confirmed by a fresh same-volume measurement covering the allocation; one baseline per deletion, no double credit | `Driver._delete`, `deletion_confirmed` | `DeletionConfirmed.*` (held open, delayed release, competing use, I/O error) | integrated (`FakeDisk`) |
| Launch gate wired; reservations for retained, check, record and digest products; all transients when the gate holds | `gates.launch_gate`, `reserved`, `launch_requirement` | `test_launch_gate_is_wired`, `test_launch_gate_covers_every_transient_when_the_gate_holds`, `test_reservations_include_check_dumps_records_and_digests`, `test_competing_disk_use_pauses_for_peter` | integrated |
| Clock: segment 1, failed work, pauses and down time; remaining budget per chunk; exactly 168 h inside; stop rules in plan order; endpoint and drain reported apart | `Driver._elapse`, `_budget_h`, `_finish` | `Clock.*` | integrated |
| A chunk's hours charged as soon as it ends, so a processing failure after it keeps them; failed passes and retries charged once, beyond the chunk's overlap (Dots b31a858 item 6) | `Driver._step`, `_process` | `driver.test_round2.Clock.test_a_3_h_chunk_then_a_persistent_disagreement_charges_the_chunk`, `test_failed_processing_beyond_the_chunk_is_charged_once` | integrated |
| Watcher sampled every 30 s during chunks, drains, replays and processing stalls beyond a chunk | `Driver._monitor`, `_watch_span` | `test_watcher_samples_every_30_s_during_chunks`, `test_watcher_stop_mid_chunk_is_a_failure`, `driver.test_round2.Clock.test_the_watcher_samples_through_a_processing_stall` | integrated |

## Reducer and reference pass (A4; plan §2 items 1 to 8, §5.1, §6; Dots 0054989 items 1, 2, 8)

| Rule | Reducer | Reference | Test (`reducer.test_reducer` unless noted) |
|---|---|---|---|
| Frozen inclusive cuts: E1 n_H ≥ 10², T ≤ 500 K, x_H₂ ≥ 10⁻⁴; label T ≤ 400 K | `cores.e1_mask`, `label_mask` | `record.build` with `const.T_E1`, `T_LABEL` | `Masks.test_frozen_cuts_inclusive_in_both_paths`, `test_density_and_abundance_limits_inclusive_in_both_paths`, `test_hot_bridge_splits_e1_in_both_paths`, `test_planted_strict_inequality_is_caught` |
| The fields of the record schema in `rebuild/validate.py: SCHEMA` (§2's list as implemented here), each present or declared unavailable with a reason the validator checks against the record's own condition; an explicit inventory record per dump | `pipeline.reduce`, `_host`, `_inventory` | `record.build`, `_host`, `extra.*`, `surf.*` | `rebuild.test_rebuild.Gate.*`, `rebuild.test_round2.Completeness.*` on 30 dumps |
| DM membership; R4 inputs (densities, shape, tide); gas–DM offset; R5 declared unavailable (S4) | `_host`, `_r4_inputs` | `_host`, `_r4` | as above |
| One surface record at every surface (the fixed radii, R_200, the aperture and its DM-centred sensitivity): gas and DM fluxes, support, η, residual, tangential speed; incoming T, all nine species, radial and tangential momentum, kinetic, enthalpy and potential energy; enclosed gas and DM mass; raw shell contents with the shell width (Dots b31a858 item 5) | `surfaces.surface`, `shell_contents`, `enclosed` | `surf.record`, `contents`, `mass_within` | `test_surfaces.Schemas.*`, `Gate.*` |
| Work within each fixed radius: the interior gas in both potentials, from binned profiles whose edges include the fixed radii | `surfaces.profile`, `work` | `surf.binned`, `interior_work` | `test_surfaces.InteriorWork.*` (2 units, ΔΦ = −3, work −6 in both paths and the rebuild) |
| Moving R_200 surface from the main progenitor by DM share; work and the moving aperture's supply rebuilt from stored profiles and shell contents after subsampling | `_main_progenitor` | `_progenitor` | `test_surfaces.Rebuilt.*`, `test_rebuild.Outcomes.test_links_and_backward_differences_rebuilt_after_subsampling` |
| Full aperture record with its DM flux and external energy, flux relative to the centre's velocity (S-F3); aperture quantities within each fixed radius; a common 20 pc aperture around each core's peak; a failed centre is unknown coverage, not a pass | `aperture.record`, `_aperture_fields`, `_aperture_external` | `extra.aperture_full`, `record._ap` | `test_surfaces.Schemas.*`, `Aperture.*` |
| M13's closure (e0f3414 §2.3): primary kinetic residual K − (bulk + spin + K_res), thermal at the mass-weighted T, peak T and the closing σ² as sensitivities, flags | `aperture.energy_check` | `extra.m13_check` | `test_surfaces.Closure.*`, `EnergyModel.*` |
| Whole centred shell surface term in the frame of the R_200 mass | `binding.surface_term` | `extra.whole_shell_surface` | `SurfaceTerm.*` |
| Periodic geometry: centres, radii, shells, tracer assignment, mask connectivity | `pipeline.minimum_image`, `around`, `cores.label_components` | `extra.nearest`, `image_around`, `regions.flood` | `Periodic.test_halo_through_the_corner` |
| Core energies, external term, E2 flag; tracer mask states, masses, positions and cell state; masks from the uniform grid only, every other quantity over all cells, fine AMR cells included | `cores.core_state`, `_external` | `extra.core_full`, `external_term` | `Gate.*`, `test_surfaces.Schemas.*` |
| Earlier rows (FoF, R_200, self-energies, trees, links, clumps) | unchanged | unchanged | `Halos.*`, `SelfEnergy.*`, `Links.*`, `Clumps.*`, `BothPaths.*`, `Independence.*` |

## Rebuild and the full-cadence gate (A5; plan §2, §4, §5.1, §6; Dots 0054989 items 2, 4, 6)

| Rule | Function | Test | Kind |
|---|---|---|---|
| Each side validated alone against expectations read from the native dumps: schedule with decision and horizon dumps, each dump's inventory (tracers, species, cell and particle counts, zero populations explicit), a tracer record for every expected tracer, units at decisions, the P2 row; each declared reason justified per field by the record's condition (Dots b31a858 item 1) | `rebuild/validate.py: expectations`, `validate`, `_justified` | `test_rebuild.Gate.*`, `test_round2.Completeness.*` | integrated (30 dumps) |
| IDs, memberships, counts and flags exact; frozen tolerances in both comparisons | `common/compare.py: _close`, `full_cadence_check` | `test_ids_compare_exactly`, `test_frozen_tolerances_reach_both_comparisons` | integrated |
| Separate P1, P1b, replay and P2 results; a P2 or P1b gap leaves P1 standing; a key on one side only is charged to its kind's claim (a P2 row to P2); "replay" is the completeness of V1's inputs, the V1 pass itself later | `validate.Gate`, `charge` | `test_both_complete_paths_pass_p1_and_replay_and_defer_p1b_and_p2`, `test_a_replay_only_drift_leaves_p1_standing`, `test_one_sided_errors_in_each_direction`, `test_round2.Completeness.test_a_p2_row_missing_on_one_side_is_charged_to_p2_only` | integrated |
| The gate needs the mass floor and compares the complete rebuild: outcomes, features, eligibility, decision-lineage and every host track's brackets with E2 loss brackets, core tracks, backward differences and the ledger for each endpoint | `rebuild.rebuild`, `core_tracks`, `full_cadence_check` | `test_round2.Completeness.test_the_gate_needs_the_complete_rebuild_and_ledger`, `test_a_ledger_difference_fails_p1` | integrated |
| Links, lineages and descendants by DM share, not by key; complete follow-up needs a strict majority and stops at a missed dump, a failed centre or the floor; ancestry keeps every progenitor's share (Dots b31a858 item 3) | `rebuild/tracks.py: Tracks.forward`, `ancestors` | `test_rebuild.Outcomes.test_a_changed_smallest_id_keeps_the_lineage`, `test_round2.Links.*` | isolated and integrated |
| Outcomes with explicit decision and horizon; zero-tracer units; measured recovery; first-crossing floor; empty cores in descendants; lost units | `rebuild.outcomes` | `Outcomes.test_explicit_horizons`, `test_units_with_no_assigned_tracers_are_included`, `test_measured_recovery_0_4_makes_the_majority_core_unknown`, `test_first_crossing_floor_history`, `test_an_empty_core_in_the_descendant_makes_the_unit_unknown`, `test_a_lost_unit_is_unknown` | integrated |
| H, DM growth from the reducer history's DM mass (never an earlier kept dump), valid pre-crossing samples counted apart with exclusions reported, finite inputs required, P1b from the permitted prefix; S-O2 over every ancestor; differences rebuilt after subsampling | `rebuild.features`, `eligibility`, `_ancestry_cooled`, `backward_differences` | `test_features_use_the_permitted_prefix_only`, `test_pre_crossing_flux_window`, `test_links_and_backward_differences_rebuilt_after_subsampling`, `test_round2.Links.*` | integrated |
| Brackets with E2 onset and loss, floor and centre censoring, gaps and reasons | `rebuild.brackets`, `endpoint_state` | `test_rebuild.*`, `test_history.Losses.*` | integrated |
| Cohort ledger from records on synthetic histories: A is at risk and at or above the floor (below-floor history counts); an interval across a missed dump loses A; independent merger-order assignments; one event per shared descendant on its main; uncertain success times carried through their assignments; confirmed events exclude unresolved ones; floored entrants add no event; each observed site counted once (Dots b31a858 item 4) | `rebuild.ledger`, `statuses`; `history.ledger`, `merger_fates`, `after_uncertain_success` | `rebuild.test_history.*`, `test_round2.Hazard.*`; `test_reducer.Ledger.*` | isolated and integrated (synthetic histories; the 30-dump fixture's hosts are first seen above the floor, so its A is empty) |
| V1: unknown coverage is not a spurious prediction; the decision must be a sampled boundary | `analysis/replay.py` | `test_history.V1.*`, `test_p2_replay.Replay.*` | isolated |
| P2: S4's detectors (SciPy; skipped), Jeans control, union by candidate identity whatever the scores | `analysis/p2.py` | `test_p2_replay.Jeans.*` | isolated |
| P1's universe from the prefix only; each arm's top K sealed before outcomes; HFB disabled without R5; outcomes open only on a verified seal whose recomputed features and roster match | `rebuild/prefix.py` | `rebuild.test_prefix.Sealed.*`, `test_round2.Links.test_a_missing_r5_disables_hfb`, `test_opening_outcomes_rechecks_the_sealed_features_and_roster` | integrated (30 dumps) |

## Forecast, choice, parameter files, inputs, T1 judges (A6; Dots 0054989 items 7, 9, 10)

| Rule | Function | Test | Kind |
|---|---|---|---|
| One timeline: concurrent passes (the slower one), each chunk against the dump before it, one drain | `common/timeline.py` | `test_forecast.Timeline.*` (Dots' worked case; driver and forecast agree on the same run) | integrated |
| Forecast terms: segment 1, hydro and sync from z = 30 under every combination with each option's own zone updates to its endpoint, per-kind I/O and verification, chunk overheads, per-chunk stall, direct and tree self-energies at the paths' shared tree limit, T1's patch ratio reported; selection needs the measured host cost and memory inputs; non-finite, missing or negative inputs and budgets refused (Dots b31a858 item 6) | `forecast/forecast.py`, `ready_for_selection`; `params.generator.chunks` | `Terms.*`, `test_the_zone_updates_are_the_options_own`, `test_selection_needs_measured_host_inputs_and_the_shared_tree_limit` | isolated |
| Memory with both passes' peaks | `forecast.memory` | `test_memory_counts_both_passes_peaks` | isolated |
| Choice: the chosen candidate's own z = 16 support; candidates with missing or non-finite budgets dropped; inclusive limits | `forecast/choice.py: choose` | `Choice.*` | isolated |
| Parameter files: refinement exponent, periodic boundaries, T3's 2 h cap, decreasing budgets or the driver's placeholder, T2b's conditional restart and nested 0.275 Myr window or skip, T1 problems, IC settings; names to confirm in phase B | `params/generator.py` | `params.test_params.*` | isolated |
| IC density modes, and gas and DM velocity modes each against its own transfer, with the boost; power in a mode expected to be zero fails (Dots b31a858 item 7) | `inputs/icmodes.py` | `test_inputs.ICModes.*`, `VelocityModes.*`, `test_power_in_a_forbidden_mode_fails` | isolated |
| Floor-patch test 9 counts only the floored material, and only once the pulse colour's total is recovered; acceptance needs eight explicit booleans | `t1/judge.py: colour_recovered`, `missed_affected_mass` | `t1.test_judge.Floor.*` | isolated |

## Third review (Dots acf95f1): corrections and their tests

| Finding | Rule | Function | Test |
|---|---|---|---|
| 1 | Each mask's native cell total (read with the frozen cuts stated a third time) equals the sum over its components, zero and tracerless components included; each tracer's mask flags match unique memberships; each unit's host exists; dump and inventory redshifts and kept flags match the native dump. The same per-dump check is the product check a real adapter must pass before a dump counts as processed | `rebuild/validate.py: mask_cells`, `check_dump`; `driver/chain.py: Config.product_check` | `rebuild.test_round2.Completeness.test_removing_every_labelled_region_after_z18_fails`, `test_a_tracerless_component_still_counts_its_cells`, `test_a_unit_on_a_missing_host_and_a_wrong_redshift_or_kept_flag_fail`; `driver.test_round2.Products.test_a_failed_consistency_check_holds_the_dump` |
| 1 | Core links by §6.6 item 7: the ID goes to the child holding the largest share of the parent's tracers, other children get new IDs recording their parent, a merged core records every parent; per-track first-seen and loss brackets for presence, the cooled label and E2 | `rebuild.core_tracks`, `_onset_and_loss` | `rebuild.test_round2.CoreTracks.*` |
| 2 | Under each uncertain success time, the S-M5 orders it leaves unresolved are enumerated too (three histories in Dots' case); ancestry across a missed dump is unresolved, out of the next A; prior success from every progenitor of a descendant, any share | `history.ledger`; `rebuild.statuses`, `ledger` | `rebuild.test_round2.Hazard.test_an_uncertain_success_time_is_carried_through_its_assignments`, `test_unresolved_ancestry_after_a_gap_stays_out_of_the_next_a`, `test_a_used_up_minority_parent_still_uses_the_descendant_up` |
| 3 | Eligibility counts the dumps valid at every radius at once (per-radius counts kept as diagnostics); follow-up that does not reach the horizon is incomplete, never negative; the scoring path needs the mass floor | `rebuild.features`, `eligibility`, `outcomes`; `prefix.open_outcomes` | `rebuild.test_round2.Samples.*` |
| 4 | Dumps that must be processed are derived from the verified chain, and pending repairs are kept on disk, so a restart in the middle of a repair still repairs before any downstream work | `Driver._audit`, `_load_state` | `driver.test_round2.AuditRestart.*` |
| 5 | The patch is accepted only with test 9's own pass flag (which carries the colour recovery) as well as its fraction | `t1/judge.py: patch_accepted` | `t1.test_judge.Floor.test_9_needs_the_total_colour_recovered` |
| 6 | B is forecast with A absent when T2 stopped at z = 16, its compute normalized to its own measured span; A only if T2 reached z = 15; negative days or memory drop a candidate; a failed pass that runs past its chunk is sampled by the watcher and charged once | `forecast.T2Record.reached`, `_validate`, `s_factors`; `choice.choose`; `Driver._step` | `test_forecast.Terms.test_b_alone_when_t2_stopped_at_z16`, `test_negative_days_or_memory_are_refused_in_the_choice`; `driver.test_round2.Overrun.*` |
| 7 | The DM-centred aperture's surface moves with the DM centre's backward velocity from the main progenitor; fixed shells keep raw contents; radial bins are (lower, upper], so gas exactly at a fixed radius is inside it and gas at 0.2 kpc stays in the profile, alike in both paths and the rebuild | `pipeline._host`, `record._host`; `surfaces.profile`, `surf.binned` | `reducer.test_surfaces.Schemas.test_the_dm_centred_sensitivity_and_core_apertures_and_tracer_state`, `InteriorWork.test_gas_exactly_at_each_fixed_radius_is_inside_it` |

## Fourth review (Dots 22ffe5d): corrections and their tests

| Finding | Rule | Function | Test (`rebuild.test_round2` unless noted) |
|---|---|---|---|
| 1 | An uncertain parent's success time is one choice for every descendant it feeds in the interval (S-M3); the S-M5 orders it leaves open are expanded under it | `rebuild.ledger`; `history.ledger`, `_pairs` | `Hazard.test_one_uncertain_parent_feeding_two_descendants_has_one_success_time` (five histories), `test_an_uncertain_success_time_is_carried_through_its_assignments`; the independent-merger test in `test_history` |
| 2 | Every core and labelled member must be a native tracer with its own tracer record, on each side and in the per-dump check; the real adapter's product check is mandatory when it is written | `validate.check_dump` | `Completeness.test_an_unknown_member_in_a_labelled_component_fails` |
| 3 | A core track whose identity breaks at a missed dump is censored there, never a loss; a track with no parent first seen after a verified dump without it has a bracketed onset; an observed end is a loss | `rebuild.core_tracks` | `CoreTrackEdges.*` |
| 4 | §5.1's lost-before-outcome fraction excludes units already positive; incomplete horizon coverage is reported apart | `rebuild.outcomes`, `rebuild` (`coverage.horizon_covered`) | `Samples.test_follow_up_that_stops_before_the_horizon_is_never_negative` |
| 5 | The DM-centred aperture's velocity and supply are rebuilt from the retained DM centres and its own stored shell, whatever the gas centre did | `rebuild.backward_differences` | `DMSensitivity.*` |
| — | The 30-dump fixture's risk roster is empty in every interval, by design (both hosts first seen above the floor); the hazard is exercised on synthetic histories | — | `Hazard.test_the_30_dump_fixture_has_an_empty_risk_roster` |

## Fifth review (Dots d9cf915): corrections and their tests

| Finding | Rule | Function | Test (`rebuild.test_round2`) |
|---|---|---|---|
| 1 | A core track's parents at birth are kept apart from later merger links (`merged_from`, with the merger's time), so a later merger cannot turn a measured onset into a left-censored one | `rebuild.core_tracks` | `CoreTrackEdges.test_a_later_merger_keeps_the_measured_onsets`, `CoreTracks.test_a_merger_records_every_parent` |
| 2 | The parents with an uncertain success time are found once per interval (unseen at the start and feeding some descendant that shows the endpoint); the same choice then applies to every descendant they feed, with or without the endpoint; with no such descendant the ancestry stays unknown | `rebuild.ledger` | `Hazard.test_a_shared_parent_choice_reaches_a_descendant_without_the_endpoint` (three histories), `test_one_uncertain_parent_feeding_two_descendants_has_one_success_time` (five) |

## Sixth review (Dots 09ce5f0): accepted

Both findings left by the fifth review are confirmed resolved, and no blocker remains for the
synthetic A3 to A7 work. Open limits: the hazard tests use constructed histories only, and
Definition 1 below is provisional until Peter approves the §5.1 wording before scoring.

## Phase B: source reading (accepted by Dots, eighth review 5ff9349, 2026-12-19)

| Item | Where | Test |
|---|---|---|
| Pinned sources and hashes; answers to T1's source questions | `docs/drafts/stg04-3d-source-notes.md` | read only; confirmed in T1 |
| Floor patch, parts (a) to (c), against Enzo `7409c9a` | `enzo-patch/stg04-floor-history.diff` | applies cleanly; built and tested only in T1 |
| Enzo parameter names from the pinned source | `params/generator.enzo_file`, `source_values` | `params/test_params.SourceNames` (isolated) |
| Dots b3ca2cb 1–3: floor mass across coarse–fine faces, exposures checked before transport and before output, exact zero kept | `enzo-patch/stg04-floor-history.diff` | built and tested only in T1 (source notes §7 lists the T1 tests) |
| Dots b3ca2cb 4: mass exponents per method, no TracerParticleCreation line, one attribute in both builds, flags read as type 3 and creation_time ≥ 0.5 | `params/generator.enzo_file`, `readers/hdf5.enzo_tracer_flags`, `flagged_ids` | `SourceNames.test_review_corrections`, `readers/test_hdf5_enzo` (isolated) |
| Dots b3ca2cb 6: T, x_e and x_H₂ in Enzo's input conventions; files incomplete until sourced | `inputs/gas_state.py`, `@INITIAL_GAS_STATE@` | `inputs/test_inputs.GasState`, `SourceNames.test_driver_keys_are_comments_and_placeholders_left_are_only_the_open_ones` (isolated) |
| Dots b3ca2cb 7: one time origin per chunk; a write check required | `params/generator.enzo_file` | `SourceNames.test_two_chunks_share_no_time_origin`, `test_review_corrections` (isolated) |
| Dots 5521021 1: writing never changes a flag; decisions at owned cells before transport; no file-directed dumps | `enzo-patch/stg04-floor-history.diff`, `params/generator.source_values` | T1, judged by `t1/judge.crossing_flags` (third revision); `SourceNames.test_file_directed_output_is_off`, `t1/test_judge.ReviewCases` (isolated) |
| Dots 5521021 2: only {T, x_e, x_h2}, finite, converted in the generator; hydrogen budget | `params/generator.gas_settings`, `inputs/gas_state.enzo_settings` | `SourceNames.test_gas_state_cannot_bypass_the_check`, `GasState.test_refuses_unphysical_inputs` (isolated) |
| Dots 5521021 3: exposed parent faces, three-level shared face | T1 | `t1/judge.shared_face_conservation`, `t1/test_judge.ReviewCases` (isolated) |
| Dots 2acd7d6 1: decisions at moved positions in the step and on leaf grids before output; unsynchronized output paths refused; 24-hour stops by StopCPUTime | `enzo-patch/stg04-floor-history.diff`, `params/generator.enzo_file` | T1, judged by `t1/judge.crossing_flags`; `ReviewCases.test_crossing_flags_need_the_expected_set`, `SourceNames.test_plan_values` (isolated) |
| Dots 2acd7d6 2: shared-face evidence required, clipping cumulative, unverified without it | `t1/judge.shared_face_conservation` | `ReviewCases.test_shared_face_refuses_missing_evidence` (isolated) |
| Dots 2acd7d6 3: gas-state conversion with the serialized cosmology | `params/generator.gas_settings` | `SourceNames.test_gas_state_cannot_bypass_the_check` (isolated) |
| Dots 0e0ce31 1: moved tracers decided on the synchronized leaf across ranks, never from covered or ghost cells | `enzo-patch/stg04-floor-history.diff`, model `t1/tracer_leaf.py` | `t1/test_tracer_leaf` (isolated); C code in T1 |
| Dots 0e0ce31 2: dumps a StopCPUTime stop writes, reserved, resumed from, with segment 1's stop margin | `driver/enzo_output.py`, `params/generator.enzo_file` (reserve and margin superseded in the next rows) | `driver/test_enzo_output`, `SourceNames.test_plan_values` (isolated); real build in T1 |
| Dots 0e0ce31 3: clipping counted as stored ρφ increases at cell updates and clamps; face bounds apart | `docs/drafts/stg04-3d-source-notes.md` §11 | T1 diagnostic |
| Dots 0e0ce31 4: x_H₂ round trip | `params/test_params.SourceNames` | `test_gas_state_cannot_bypass_the_check` (isolated) |
| Dots fifth review 1: periodic wrap before the leaf lookup; unresolved root lookup is an error | `enzo-patch/stg04-floor-history.diff`, `t1/tracer_leaf.wrap` | `t1/test_tracer_leaf` seam cases (isolated); C code in T1 |
| Dots fifth review 2: phased 24-hour budget to a verified checkpoint, bound or allowance; space for the generation retained at a stop | `driver/enzo_output.stop_budget`, `simulate_chunk`, `checkpoint_in_time`, `max_targets_in_window` (space superseded in the next row) | `driver/test_enzo_output` (isolated); real phases in T0 and T1 |
| Dots sixth review 3: stop reserve at the frozen T2-scaled size, composed with the retained reserves and the 20 GB floor, no double count of the held generation | `driver/gates.StopPlan`, `stop_reserve`, `launch_requirement`, `driver/chain.Config.stops` | `StopDumps.test_stop_reserve_uses_frozen_sizes_and_fails_closed`, `test_driver.test_launch_gate_adds_the_stop_reserve` (isolated) |
| Segment 1 as StopCPUTime chunks, gated before every invocation and retry, resumed from the newest verified dump, older generations deleted only when confirmed, late checkpoints paused | `driver/segment1.Segment1Runner`, `chain.Driver.pause_for_peter` | `driver/test_segment1` (isolated) |
| Dots run-sheet review 1–3: the z = 30 end is the verified dump at the physical endpoint, whatever its kind; dumps failing their check twice and a crashed chunk's partial files kept as evidence; every attempt charged once to the outer ledger, each interval shortened to the time left | `driver/segment1.Segment1Runner` | `test_segment1`: `test_cpu_dump_at_the_physical_endpoint_is_the_transition`, `test_an_earlier_checkpoint_is_never_the_end`, `test_failed_newest_is_evidence_and_the_continuation_resumes_before_it`, `test_every_attempt_is_charged_to_the_outer_budget` (isolated) |
| Dots second run-sheet review 2–4: outputs recorded (journaled) before any stopping hook; a raising verifier is a failed check; a failed scan or cut-short bookkeeping recovered as evidence; one charge per whole attempt, gate and cleanup included; T3's one-chunk mode | `driver/segment1.Segment1Runner` (`journal`, `pending`, `rescan`, `one_chunk`) | `test_segment1`: `test_a_crash_that_crosses_the_cap_keeps_its_partial_file`, `test_a_verifier_that_raises_has_failed_that_check`, `test_outputs_are_journaled_before_verification`, `test_bookkeeping_cut_short_is_recovered_as_evidence`, `test_a_failed_scan_is_retried_before_the_next_invocation`, `test_gate_and_cleanup_time_are_charged`, `test_one_chunk_mode_never_starts_a_second_chunk` (isolated) |
| Prep plan §5 choices 1, 2, 3 and 5 settled, and the μ note added to plan §1 (Peter, 2026-12-19 18:01 UTC; plan sha256 now 2a592f29…) | `docs/drafts/stg04-3d-implementation-prep.md` §5, plan §1 | records only |
| Run sheets and segment-1 runner accepted in preparation scope (Dots, fourth run-sheet review 317aaa6) | `runsheets/`, `driver/segment1.py` | as above |
| Dots third run-sheet review 1: a failed recovery listing launches nothing; the marker is kept until a listing succeeds | `driver/segment1.Segment1Runner._recover` | `test_segment1.test_sustained_listing_failure_launches_nothing_more` (isolated) |
| Dots run-sheet review 4: fixed wall caps are stop-budget limits, not StopCPUTime (T3 2 h, T2b 8 h); T2b's stop reserved; T1's selected binary | `params/generator.enzo_file` (`WallCapS`), `t2b_plan`, `driver/enzo_output.fill_segment1_stop`, `runsheets/t2b.md`, `t3.md` | `StopDumps.test_fill_segment1_stop`, `SourceNames.test_plan_values`, `test_runsheets` (isolated) |
| Dots seventh review 2: explicit stop plan required; write gate before every segment-1 invocation and retry on measured free space | `driver/chain.Driver._transition`, `segment1_gate`, `gates.NO_STOPS` | `test_driver.test_segment1_needs_an_explicit_stop_plan`, `test_segment1_writer_is_gated_after_launch`, `test_segment1_retry_is_gated_again`, `test_segment1_gate_for_each_adapter_chunk` (isolated) |

## T1 prerequisites (Peter, 2026-12-19 18:54 UTC; not yet reviewed)

| Item | Where | Test |
|---|---|---|
| T1 diagnostic build: clipping counters, T1Colour, start boxes, pulse window, `.t1diag` | `enzo-patch/stg04-t1-diagnostics.diff` | applies on the floor patch; `t1/test_problems.Runner.test_patch_hashes_match`; built and tested only in T1 (`diag_equivalence` first) |
| T1 problem types and keys from the pinned source; each build only its own keys; stage B needs φ_c and the window | `t1/problems.py`, `params/generator.T1_PROBLEMS` | `t1/test_problems.Problems` (isolated) |
| Sources fetched by commit and checked against their archive hashes before any build; three Enzo builds, MUSIC, Grackle; nothing without --execute | `t1/run.py` | `t1/test_problems.Runner` (isolated) |
| Dumps to judge inputs: leaf cells by child mask, tracers on their finest cell, the floor's raised cells, conservation with the clipping record, leakage table, flags kept, derefinement, ranks and restart identity, pulses, pancake, seam, streaming, IC energy | `t1/collect.py` (yt, on yixin), `t1/evaluate.py`, `t1/stages.py` | `t1/test_evaluate` (isolated, synthetic dumps) |
| IC pipeline: CAMB table, σ₈, T and x_e at z = 200; MUSIC configuration; boost in Enzo's velocity unit, once; stored noise | `inputs/ic_pipeline.py` | `inputs/test_ic_pipeline` (isolated, stand-ins) |
| Segment-1 Enzo adapter: fresh attempts, linked restarts with the original untouched, endpoint by its own redshift, scan, journal and reload | `driver/enzo_chunk.py` | `driver/test_enzo_chunk` (integrated with `Segment1Runner`, stand-in Enzo); real dumps in T1 or at T2's start |
| Real-dump verification: OutputLog, full read with Fletcher32, digest sidecar, Enzo's own load | `driver/enzo_verify.py` | `driver/test_run_and_verify.Verify` (stand-in h5py); write check test on a real dump in T1 |
| T3 end to end; T2, T2b and the main run refused until segment 2 is wired | `driver/run.py` | `driver/test_run_and_verify.T3`, `Ledger` (integrated, stand-ins) |
| Initial x_H₂ at z = 200 from a published history (§1): Galli & Palla 2013 Fig. 2, per H nucleus, with its reading range (Peter, 19:36 UTC) | `inputs/x_h2_source.py` → `--x-h2` | `inputs/test_x_h2_source` (isolated) |
| Dots 739e160 1: full schema, explicit write check, no-step reload compared, hashes, scratch space and kept evidence | `driver/enzo_verify.py`, `driver/run.py` | `driver/test_run_and_verify.Verify`, `T3` (stand-in h5py and Enzo); real dumps in T1's write check test |
| Dots 739e160 2: coincident endpoints compared and chosen; exact OutputLog paths; restart inputs unchanged | `driver/enzo_chunk.py`, `driver/segment1.py`, `driver/enzo_verify.compare_dumps` | `driver/test_enzo_chunk.Adapter`, `Verify.test_coincident_dumps_compared`, `test_output_log_exact_path` |
| Dots 739e160 3: attempt journaled before start, liveness, reconcile and downtime charged, every artifact scanned, wall timeouts, T1's single cap | `driver/enzo_chunk.py`, `driver/segment1.py`, `t1/run.Cap` | `driver/test_enzo_chunk` (`test_reconcile`, `test_interrupted_attempt_charged_and_rescanned`, `test_execute_enzo_wall_timeout`), `t1/test_problems.Runner` (cap tests) |
| Dots 739e160 4: event-log judges for tests 1 and 8, matched samples, per-tracer seam, KH equivalence | `enzo-patch/stg04-t1-diagnostics.diff`, `t1/evaluate.py`, `t1/stages.py`, `t1/problems.py` | `t1/test_evaluate`, `t1/test_problems` |
| Dots 739e160 5: unequal grids, planted two-rank clamp, raw and clip-adjusted conservation apart | `t1/problems.py`, `t1/evaluate.clamp_counters`, `t1/evaluate.conservation` | `t1/test_evaluate.Mixing`, `t1/test_problems` |
| H₂ recomputation code (Peter, 19:59 UTC), not run with CAMB | `inputs/h2_history.py` | `inputs/test_h2_history` (stand-in history) |

## Definitions chosen where the plan is silent (Dots b31a858 decisions)

1. The binding proxy's crossing is downward, proxy ≤ threshold (provisionally 1.0, frozen from
   T2); a unit already crossed at its first sample is left-censored, so an eligible unit's first
   value is above the threshold. §5.1's line 591 ("below threshold at its first detection") reads
   against line 599's upward reversal; this convention is the clarification, to be recorded in
   the plan's record before scoring. *Accepted, provisional.*
2. A host first detected at or above the mass floor has unknown ancestry and is never in A; a host
   first seen below the floor is tracked, at risk, and enters A only at or above the floor
   (equality included); a later drop below the floor is a loss. *Revised.*
3. R4 inputs, labelled as the specified halo summaries: mean DM and gas density within R_200; DM
   shape b/a and c/a from the mass tensor; the tide as the largest eigenvalue of the tidal tensor
   from the mass between R_200 and 3 R_200. *Accepted.*
4. The gas–DM offset is the distance from the DM centre to the gas centre of mass within R_200.
   *Accepted.*
5. The work within a fixed radius R is the sum over the gas inside R of m [Φ_now(r) − Φ_prev(r)]
   per Myr, both potentials the isolated spherical ones of the stored profiles (plan §6.6 item 2).
   The rebuild evaluates the same sum on the binned profile, whose edges include the fixed radii.
   *Revised.*
6. The aperture flux uses a shell of 5 pc about r_a, relative to the centre's backward-difference
   velocity (S-F3); the shell width and contents are stored. T2 checks the 5 pc shell's resolution
   and motion frame. *Accepted with that check.*
7. M13's primary closure (e0f3414 lines 184–188) uses the mass-weighted temperature and subtracts
   K_res with the bulk and spin terms; the peak temperature and the closing σ² are sensitivities.
   *Revised.*
8. The pre-crossing mean is a trapezoid over the valid samples present, strictly before the first
   crossing; gaps stay explicit and a later reversal never reopens the window. *Accepted.*
9. The launch gate reserves every retained product for the whole run plus the two-transient peak
   when the deletion gate releases transients, or every transient otherwise. *Accepted.*
10. A deletion is confirmed only when free space rises by the files' full allocation, measured
    afresh against one stored baseline per deletion; no absolute allowance. *Revised.*
11. A driver process that dies mid-step counts once as a failure on resume; the stop it causes, or
    any terminal stop, is recorded and enforced before any work. *Accepted with that fix.*
12. Periodic ties at exactly half a box go to −box/2 in both paths; mask connectivity wraps when
    the grid is the whole box. *Accepted.*
13. Records keep each surface's raw shell contents and width, and each host's binned profile, so
    fluxes, work and the moving aperture's supply can be rebuilt after subsampling; T2 measures
    the size this adds. *Accepted.*
14. A declared reason is accepted only for the fields it can apply to and only where the record
    shows its condition: no R_200 (R_200 not finite), a first detection (backward differences with
    no previous host holding more than half the particles), an empty aperture (its cell count is
    zero), no backward centre velocity (no previous converged centre); a failed aperture centre is
    unknown coverage, recorded apart. Every other reason, and SciPy's deferrals, are gaps charged
    to their claims. *Revised.*

## Kinds of test

**Isolated** tests check one function against a hand answer. **Integrated** tests run the code
paths together on fakes or synthetic fixtures: the driver on fake Enzo, passes and disk; both
record paths on the 30-dump fixture into the gate and the rebuild. Coverage is what the tests
show, not more: the record schema is the one implemented here, recovery and the ledger are
exercised on synthetic records and histories, and nothing is tested on a real Enzo dump: that is
**deferred** to the phases below.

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
| Run sheets for T1, T2, T2b, T3 and the main run | written after phase B (`runsheets/`, checked by `test_runsheets`); each sheet lists what is still to write before it goes to Peter |

## Paper II collection before T2 (Dots' handoff of 2026-12-21 21:07 UTC; specification at e6313cc)

| Rule | Reducer | Reference | Validator and tests |
|---|---|---|---|
| Floor provenance: patched mode, T1's frozen φ_c read from the bytes of the completed stage B record with the patch accepted, bound to that record's SHA-256, its attempt and attempt-manifest digest, its input identity, its build binding and the accepted patched binary; no default anywhere (Config, aperture, cores, reference functions refuse a missing φ_c); the unpatched fallback refused until its record mode is written | `readers/floor.from_t1_bytes`, `require`, `Config.floor`, record ("floor", 0) | `build(snap, floor, run)`, record ("floor", 0) | `readers/floor.Launch`, `load`: both inputs accepted only under the frozen launch record's digests; `validate.expectations(snaps, launch, t1_bytes, run_bytes)` re-reads them, `_floor_and_mass`; `test_collection.Threshold.*`, `Provenance.*`, `RoundTrip.*` |
| Production run: its own id, binary and ICs, linked to the T1 record's SHA-256 and attempt, its binary the one T1 accepted; every dump carries the identity of the run that wrote it, checked against the run in both paths and at the gate | `readers/floor.Run`, `require_run`, record ("run", 0) | same check, record ("run", 0) | `_floor_and_mass`; `test_collection.Run.*` |
| Section 6.3's represented weight: initial gas mass over tracers seeded, a run constant (record ("weight", 0)), its saved types checked before equality (no boolean, an integer count, Msun); recovery is members × weight over a finite positive AMR gas mass; the native particle mass is a transport check only (equal to the native value, finite, not null or boolean, for a native ID); the dump's tracer count is the seeded count | `Run.weight` | inline | `rebuild.mass_recovery`, `_floor_and_mass`; `Mass.*` |
| Per-tracer φ (P1), floor-affected (φ ≥ φ_c inclusive or the sticky flag; P1) and level (the Paper II claim `paper2`, which never fails P1, P1b, replay or P2), from the tracer's cell; the validator recomputes the decision from the saved fields | `reduce` tracer rows | `build` tracer rows | `Threshold.test_phi_level_and_affected_in_both_paths`, `Provenance.test_omitted_phi_fails_p1_omitted_level_only_paper2`, `test_a_wrong_affected_decision_fails` |
| Frozen cuts on tracer rows at the boundaries | `reduce` | `build` | `Boundaries.*` |
| Active AMR leaves: a dump holds every cell of every grid, covered parents included (root grid first, then factor-of-two children); masks, face-connected components (positive face area across levels and the periodic seam, never an edge or corner alone), tracer states, gas and aperture sums and gravity inputs use active leaves only; each tracer row carries a stable locator (depth, i, j, k) | `reducer/leaves.Leaves` (bottom-up locators, face-centre lookups); tracer state from the adapter's leaf index | `reference/amr.Hierarchy` (top-down descent from the root, pairwise face test); each tracer's leaf found from its position | `validate.native_leaves`, `native_leaf_of`, `native_components`, `native_tracers` (a third, brute-force reading): mask totals on active leaves, each tracer row's leaf, state, φ, level, flags and the tracer partition of each mask; `reducer/test_leaves.*` |
| Fixtures: host A's centre refined four levels around a root vertex (`analytic.refine_at_vertex`, children inherit the parent's state and an eighth of its mass); tracer cells from `analytic.deepest_cell` | | | `test_leaves.Sums.*` (volume and mass conserved) |
| Saved geometry checked apart from the paths (Dots' review of 859f9ee): both readers refuse a root grid that is incomplete or out of C order; the reference also refuses children that do not fill eight distinct octants at a quarter of the parent's width, and finds points by exact half-open descent (no shift); the native reading recomputes each tracer's locator and identifies every component, tracerless ones included, by key, active-cell count, mass and cell membership (each record's `cells`: `readers/floor.cells_digest`, a versioned SHA-256 of the sorted canonical locators of its active cells, each reader deriving the locators itself) | `Leaves` root check | `Hierarchy` root and octant checks, `find` | `_native_rows`, `native_component_ids`; `test_leaves.FaceOwnership.*` (exact dyadic face and the neighbouring floats; duplicate, omitted or misordered cells), `SavedGeometry.*` (a shared wrong locator fails replay; a shared split of a tracerless component fails P1; a shared exchange of equal-mass non-minimum cells between two tracerless components, same keys, counts and masses, fails P1 on membership alone) |
| The native reading is a bounded oracle, not the whole-dump gate: today it reads the synthetic fixtures only, and it cannot read a whole T2 dump (the 128³ root grid alone, 2,097,152 cells, is over its cap). It checks sizes (200,000 cells, 5,000 masked cells) and its three work terms (refined × all cells, tracers × all cells, masked cells squared; 5 × 10⁷ each) before reading. A dump it will not read is recorded as refused with the reason, and the gate reports P1, replay and paper2 as uncovered (never passed). A scalable independent whole-dump check is a precondition before launch (open), as are timing and storage measurements | | | `oracle_work`, `oracle_refusal`, `Gate.uncovered`, `Gate.status`; `SavedGeometry.test_a_dump_too_large_for_the_oracle_is_uncovered_not_passed`, `test_the_oracle_refuses_unbounded_inputs` |
| Cutouts (not implemented; rule for any later route): keep the original periodic grid's period and locators; never join a cutout's own edges periodically; carry a verified halo or mark the boundary incomplete. A cutout can check the tracer rows (leaf, locator, state, φ, level, flags) of tracers whose leaf lies inside it, and the membership of components wholly inside its interior; it cannot check components that reach its boundary, mask totals or the tracer partition of the whole dump | | | open |
| Test bounds (fixture-only, not science tolerances): the populated aperture's cell count and mass equal those of the native active leaves within r_a of the saved centre; the binned work equals an independent calculation of the same discretization (relative 1e-9) and differs from the per-element work by no more than a bound for this formula: between the two profiles' shell radii the potential difference is −G(A / max(x, 10⁻³⁰) + B), monotone, so each bin's departure from its value at the mean radius is largest at the bin's ends, the shell radii inside it or the floor; the bound is each bin's mass times that departure, over the full first interval | | | `test_surfaces` |
| Plan §6.6's regional coverage, a Paper II flag kept apart from the full tracer roster (which stays complete and P1): each tracer row's `region` ("in", "unknown", "outside_partial" or "out") and `region_terms` (within 3 R_200 of a group; within a host's 20 pc aperture or its DM-peak sphere, the latter about the stand-in's group centre in place of the native DM density peak; within 20 pc of a core's density peak, now saved as `peak`, a provisional reading until the core-neighbourhood convention is frozen); "unknown" where it meets no term but lies within 21 r_a of a host whose aperture centre did not converge or was not computed (each of at most 20 iterates moves at most r_a); the union counted once; §6.4 clumps are not recorded by the stand-in, so the result is a named partial union and a miss is "outside_partial", never "out" (which needs every term recorded); a ("region", 0) record with the constants, `union`, `provisional` and counts; Paper II only: it never controls M22 retention, rows kept or P1 eligibility | `pipeline.COVERAGE`, `_coverage` | `record.coverage` (host by host) | `validate._coverage` recomputes each row from the record's saved centres, R_200, aperture flags, peaks and position (paper2); `_native_positions` checks each saved position against the native dump's (replay), so a shared position moved within one leaf across a coverage edge fails; a missing flag is a gap, never "out"; `test_roster.Coverage.*` (both paths and the validator agree; two terms counted once; missing flag; shared wrong flag; a hostless entrant in coverage by the core term) |
| Coverage audit, first spells and raw transitions (test 4; Dots' reviews of 727a583 and 260eb88): each dump matched to its expectation by time and cycle, every key present, none repeated, times strictly increasing; a row qualifies only at a save whose native inventory is present and holds the ID (an absent inventory is "no native inventory", a gap; a verified empty one is not); density valid only when finite and nonnegative (zero valid); the audit counts any save in coverage, invalid density included; an observed entry carries an incomplete-prefix flag when an earlier save is a gap that could hide a dense sighting in coverage (outside partial coverage included), and the uninterrupted-prefix subset excludes those; a left-censored entry is never reopened; every ID's history over every save (prefix kept), each save one of in (finite n_H), invalid density, unknown coverage, outside partial coverage, outside coverage, missing save, lost link, not present, corrupt row, every status but "in" a gap; the audit (any save in coverage) is not the denominator; the first dense sighting's entry is observed only when the save before is in coverage below the cut, else left-censored and out of the denominator; the first spell's exit is measured only when a run of dense in-coverage saves is followed directly by an in-coverage save below the cut, and any gap first leaves it unresolved with that reason even if later saves are dense again; raw transitions between in-coverage saves are listed apart, with the gaps between them; raw density only, floor censoring applied later | | | `rebuild/roster.roster`, `first_spell`, `transitions`; `test_roster.Roster.*` (warm entrant; observed entry and exit; already dense at first sighting; leaving while dense; dense, gap, dense, low; missing or NaN density; distinct statuses; corrupt copies; reordered expectations of equal length refused) |
| Integrity (test 4): follow tracer ID, never row order, cell or rank; rows reordered (rank transfer) give byte-identical records; periodic wrapping changes no key, flag, cell, locator, region or membership; a refined leaf changes the tracer's cell and locator but not its history; a restart from records read back from the store gives byte-identical records and the same roster; repeated tracer IDs refused by both paths and by the gate (native inventory); a row omitted by both fails; a sticky flag that clears on one ID fails P1 (swapped flags), in the records and in the native copy, the native flags read straight from the dump and audited whether or not that dump's reduction exists, a dump with no native flags unknown, never cleared; any geometry status but "checked" (absent, unknown, refused, no root grid) is uncovered | `reduce` refuses repeated IDs | `build` refuses repeated IDs | `validate.validate` (sticky flags by ID, both copies), `check_dump`; `test_roster.Integrity.*` |
| Open (native): the dump's own run identity read from the dump or a write-time record bound to it (the stand-in's fixtures set `Snapshot.run`); the first save's roster identity against the seeding; the IC gas mass behind the normalization | | | open |
