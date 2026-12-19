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

## Driver, verification and watcher (A3; plan §2, §3; prep plan §3.5)

| Rule | Function | Test |
|---|---|---|
| Conditions 1 to 4 before each chunk; at most two transient dumps on disk; final drain | `driver/chain.py: Driver` | `driver.test_driver.NormalRun.*` |
| One rule: a failed check pauses, keeps files, retries once; a second miss is a failure | `Driver.check` | every `pauses(...)` assertion |
| One failure retry from the last verified dump; a second failure ends the run | `Driver._run` | `EnzoFailures.test_killed_mid_chunk_resumes_from_last_verified`, `test_second_failure_ends_the_run` |
| Slow reducer: Enzo waits, nothing deleted early | `Driver._run` | `SlowAndKilledPasses.test_slow_reducer_enzo_waits_nothing_deleted_early` |
| Reducer killed, reference killed or stalled; disagreement held and kept as evidence | `Driver._process` | `test_reducer_killed_mid_dump`, `test_reference_killed_and_stalled`, `test_disagreement_holds_the_dump_and_keeps_evidence`, `test_persistent_disagreement_is_a_failure` |
| A deletion that does not complete starts no chunk | `Driver._delete` | `test_deletion_that_does_not_complete_starts_no_chunk` |
| Verification in four steps; each injected corruption fails it and pauses the driver | `driver/dumps.py: verify`, injectors | `Corruption.*` |
| The weaker read-back mode cannot catch write corruption; no automatic downgrade | `verify` | `test_read_back_mode_cannot_catch_write_corruption`, `test_each_injection_pauses_the_driver_in_a_run` |
| Duplicates: identical changes nothing; different pauses and keeps both | `driver/store.py: RecordStore.commit` | `Duplicates.*` |
| Interrupted writes around the durable commit: recovered, evidence kept, nothing deleted early | `RecordStore.recover`, `Driver._process` | `InterruptedCommit.*` |
| Deletion gate: T2 checks or Peter's valid waiver; retained and check dumps never deleted | `driver/gates.py: deletion_allowed` | `Gates.test_no_t2_pass_and_no_waiver_holds_transients`, `test_waiver_must_name_deletion_and_v1`, `test_retained_and_check_dumps_never_deleted` |
| Launch and per-write disk gates; no space pauses for Peter | `launch_gate`, `write_gate` | `test_launch_gate`, `test_write_gate`, `test_no_space_pauses_for_peter` |
| Watcher: free disk, memory with the reference job, two hours without a root step; 7 days | `driver/watcher.py`, `Driver._elapse` | `Clock.*`, `test_reference_memory_counts_in_the_watcher` |

## Reducer and reference pass (A4; plan §2, §6; prep plan §3.6, §3.7)

| Rule | Reducer | Reference | Test (both paths unless noted) |
|---|---|---|---|
| FoF b = 0.2, at least 32 members, periodic | `halos.fof` (cell list, union-find) | `groups.fof_bfs` (sweep, BFS) | `test_reducer.Halos.test_fof_both_paths_and_periodic_wrap` |
| Shrinking-sphere DM centre | `halos.shrinking_sphere` | `groups.peak` | `test_shrinking_sphere_finds_the_dense_centre` |
| R_200 by spherical overdensity (2^(1/3) Rs for a 400 rho_mean sphere) | `halos.r200` | `groups.r200_bisect` | `test_r200_of_a_uniform_sphere_both_paths` |
| Completeness: the mass below which counts fall 20% short | `halos.completeness_limit` | (reducer only) | `test_completeness` |
| Isolated self-energy, pair softening by the larger width, cube term −0.941 G m²/Δx | `binding.self_energy_direct` | `energy.direct` | `SelfEnergy.test_uniform_sphere_both_paths`, `test_plummer_both_paths`, `test_single_cube_cell`, `test_pair_softened_by_the_larger_width` |
| Trees match direct summation to 0.5% | `binding.self_energy_tree` | `energy.tree` | `test_trees_match_direct_to_half_a_percent` |
| Binding unchanged by a constant added to the stored potential; bootstrap | `binding.binding` | (reducer only) | `test_binding_ignores_a_constant_added_to_the_stored_potential`, `test_bootstrap_error` |
| Fluxes, sign convention, Hubble term, moving surface | `flows.shell_flux` | `gasflow.fluxes` | `Flows.test_uniform_radial_inflow_both_paths`, `test_moving_surface` |
| V2: eta = 1 at cosmic proportion; residual | `flows.surface_fluxes` | (reducer only) | `test_cosmic_proportion_gives_eta_one` |
| Translation changes no inflow measure | `pipeline.reduce` | | `test_translation_changes_no_inflow_measure` |
| Incoming state weighted by inward mass flux | `flows.incoming_state` | `gasflow.incoming` | `test_two_stream_incoming_weights` |
| Potential profile, zero at infinity; work of a deepening potential | `flows.potential_profile`, `work_term` | `gasflow.phi_at` | `test_potential_profiles`, `test_deepening_potential_work` |
| Aperture S-F1 to S-F5 and the S-F4 mapping | `aperture.*` | `gasflow.ap_centre`, `ap_quantities` | `Aperture.*` |
| E1 and labelled cores; linking case (a) | `cores.*` | `regions.*` | `Masks.test_linking_case_a_two_cold_regions_in_one_component`, `test_label_components_against_flood_fill`, `test_x_h2_conversion` |
| Linking case (b): no strict majority, exactly those units unknown | `analysis/p1.py` | | `test_linking_case_b_three_units_no_majority` |
| Host and core links; unit assignment | `links.*` | `record.build` (units) | `Links.*` |
| Clumps and SIGO selection (stand-in for yt's finder) | `clumps.*` | — | `Clumps.test_sigo_outside_halos` |
| The two paths agree on every key and field; planted one-sided errors caught | `pipeline.reduce` | `record.build` | `BothPaths.*` |
| Transitive dependency check: only the HDF5 reader shared | | | `Independence.test_no_shared_project_code_but_the_reader` |

## Rebuild, P2 and V1 (A5; plan §2, §4, §5.1, §6.6; prep plan §3.8, §3.10)

| Rule | Function | Test |
|---|---|---|
| Brackets, occupation, ledger rebuilt from records (S-R1 to S-R8, S-M1 to S-M6, S-O1 to S-O3, S-R3) | `rebuild/history.py` | `test_reducer.Ledger.*` |
| One rebuild from either record set; both ways at every dump; rebuilds compared | `rebuild/rebuild.py: full_cadence_check` | `test_rebuild.FullCadence.test_both_ways_agree`, `test_rebuild_content` |
| Planted missing key, drifted value and one-sided transition detected | `full_cadence_check` | `test_planted_missing_key`, `test_planted_drifted_value`, `test_planted_transition_on_one_side_only` |
| The reference rebuild needs nothing from the reducer's records | `rebuild` | `test_rebuild_from_reference_alone_needs_no_reducer_records` |
| Subsampling to a combination's grid | `subsample` | `test_subsampled_combination_sees_a_wider_bracket` |
| P2: S4's detectors unchanged (needs SciPy: skipped here), Jeans control, union cost | `analysis/p2.py` | `test_p2_replay.Jeans.*` |
| V1: forecast and conditional replay, left-censored, noncoolers, comparison with brackets | `analysis/replay.py` | `test_p2_replay.Replay.*` |

## Forecast, choice, parameter files, inputs, T1 judges (A6; plan §1, §4; prep plan §3.2 to §3.4, §3.11)

| Rule | Function | Test |
|---|---|---|
| s per level, x0.5 to x2 on extrapolated levels only | `forecast/forecast.py: s_factors` | `test_forecast.Terms.test_s_per_level_and_extrapolation` |
| Each forecast term against a hand calculation | `forecast` | `test_hand_calculation`, `test_counts_per_combination` |
| Mass-to-element rule and the stress host; memory at V; mock-study time | `mass_to_element`, `memory`, `mock_study_seconds` | `test_mass_to_element_rule_and_stress_host`, `test_memory_and_mock_study` |
| Choice rule, every branch and exit to Peter | `forecast/choice.py: choose` | `test_forecast.Choice.*` |
| Parameter files: golden files, variants only where allowed, one chunk per save, placeholders refused | `params/generator.py` | `params.test_params.*` |
| v_bc = 5.9 km/s at z = 200; total energy after the boost | `inputs/streaming.py` | `test_inputs.Streaming.*` |
| sigma_8 and P(k) to 0.5%, k_max | `inputs/transfer.py` | `test_inputs.Transfer.*` |
| IC fields mode by mode against known phases | `inputs/icmodes.py` | `test_inputs.ICModes.*` |
| Floor-patch tests 1 to 9, acceptance at 1% missed mass; pancake, periodic crossing, streaming decay | `t1/judge.py` | `t1.test_judge.*` |

## Later phases and stand-ins

| Item | When |
|---|---|
| The real HDF5 reader and the yt and h5py adapters (the stand-in dump format and in-memory snapshots are used here) | B (written), T1 (tested on real dumps) |
| The Enzo patch diff and filling the parameter-file placeholders from the pinned source | B, then Dots and Peter |
| yt's clump finder in place of the stand-in in `reducer/clumps.py` | T1 |
| Restart-load verification against the patched Enzo (stubbed here) | T1, T2 |
| Adapter, digest, cadence and resource behaviour | T1, T2 (real runs, need approval) |
| S4's detectors in P2 (need SciPy, named for the yixin venv) | after the install approval |
| Conditional generator after a failed permutation calibration; marked pending in `p1.conditional_generator_test` | F (after T2) |
| Real input wiring: reducer records to P1's universe, pre-crossing flux summaries, the sealed top-K record; the caller treats `UnusableLaw` as P1 descriptive | before T2 |
| T2-fitted laws, tolerances and thresholds; built only through `mockgen.t2_laws` | F |
| The 12-value coefficient grid, frozen in the amendment | G |
| V1's collapse rule (the harness uses a toy rule until the count design freezes one) | when frozen |
| Run sheets for T1, T2, T2b, T3 and the main run | after B, before each approval |
