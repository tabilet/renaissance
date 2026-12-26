"""chain.Driver's stand-in cases replayed through the one Segment2Runner (Dots' design answer of
Dec 25, option A: chain.Driver is the behavioural oracle). Every test of driver/test_driver.py is
mapped to the runner test that carries it, or to the reason it does not apply to the runner;
the run-level cases (the one run retry from the last verified save, a second failure, the
drain's failure rule, a fresh process resuming) are replayed here through run_segment2's
advance() and finish(). Synthetic dumps and passes, labelled as such."""
import os
import unittest

from experiments.stg04_3d.driver import chain, segment2 as s2
from experiments.stg04_3d.driver import test_driver
from experiments.stg04_3d.driver import test_processing as TP
from experiments.stg04_3d.driver.test_processing import Pass
from experiments.stg04_3d.driver.test_segment2 import FakeEnzo

P, RV, S2, RT = "test_processing", "test_run_and_verify", "test_segment2", "test_chain_replay"

# chain.Driver case -> (where the runner carries it, how)
MAP = {
    "NormalRun.test_endpoint_and_files":
        (RT, "Replay.test_normal_run_releases_every_transient_and_keeps_the_rest"),
    "NormalRun.test_records_agree_in_both_stores":
        (P, "Processing.test_order_and_drain; every pair re-authenticated both ways on reload"),
    "SlowAndKilledPasses.test_slow_reducer_enzo_waits_nothing_deleted_early":
        ("deferred", "the supervised overlap of processing with the next chunk is a later increment; "
                     "sequentially, chunk j waits for saves through j - 2 (Processing.test_order_and_drain) "
                     "and only processed saves are released (Retention)"),
    "SlowAndKilledPasses.test_reducer_killed_mid_dump":
        (RT, "Replay.test_a_killed_pass_is_retried_and_counts_no_failure"),
    "SlowAndKilledPasses.test_reference_killed_and_stalled":
        (RT, "Replay.test_a_killed_pass_is_retried_and_counts_no_failure (killed); a stall is the "
             "deferred overlap's timeout, and a pass that dies is DurableChecks.test_a_death_inside_a_pass_is_an_interrupted_try"),
    "SlowAndKilledPasses.test_disagreement_holds_the_dump_and_keeps_evidence":
        (P, "Processing.test_a_disagreement_is_retried_once_from_the_dump; DurableChecks.test_a_rejected_pair_is_kept"),
    "SlowAndKilledPasses.test_persistent_disagreement_is_a_failure":
        (RT, "Replay.test_a_second_miss_is_the_run_s_one_failure_then_fresh_tries"),
    "SlowAndKilledPasses.test_reference_memory_counts_in_the_watcher":
        ("n/a", "watcher.stop_reason is shared code, tested in test_driver; the runner's memory gate is "
                "the sealed memory plan (T3.test_memory_gate_stops_before_launch)"),
    "EnzoFailures.test_killed_mid_chunk_resumes_from_last_verified":
        (RT, "Replay.test_an_enzo_crash_is_retried_from_the_last_verified_save"),
    "EnzoFailures.test_second_failure_ends_the_run":
        (RT, "Replay.test_a_second_failure_ends_the_run_also_after_a_restart"),
    "EnzoFailures.test_deletion_that_does_not_complete_starts_no_chunk":
        (P, "Retention.test_no_space_rise_and_a_failing_delete_stay_stopped: by Dots' 11:16 UTC review a "
            "failed release is a lasting stop, not a failure to retry, and no chunk starts"),
    "Corruption.test_each_injection_fails_verification":
        (RV, "Verify.test_schema_failures and the Enzo-format verifier tests (the real verifier)"),
    "Corruption.test_bit_flip_and_swap_still_read_and_restart":
        (RV, "Verify.test_restart_check_failures_keep_evidence"),
    "Corruption.test_read_back_mode_cannot_catch_write_corruption":
        (RV, "Verify.test_fletcher32_required_in_that_mode; T3.test_write_check_is_explicit"),
    "Corruption.test_each_injection_pauses_the_driver_in_a_run":
        (RT, "Replay.test_a_dump_that_fails_verification_is_retried_from_the_last_verified_save"),
    "Duplicates.test_identical_is_unchanged_different_keeps_both":
        ("shared", "store.RecordStore is the runner's own store; tested in test_driver"),
    "Duplicates.test_divergent_reprocessing_in_a_run":
        (P, "DurableChecks.test_repeated_cuts_for_one_name_keep_every_copy; a differing second record is "
            "set aside, never overwritten"),
    "InterruptedCommit.test_each_crash_point_recovers_with_evidence":
        ("shared", "store.RecordStore crash points; tested in test_driver"),
    "InterruptedCommit.test_interrupted_commit_in_a_run_deletes_nothing_early":
        (P, "Processing.test_a_crash_inside_processing_resumes_without_a_second_record; Retention releases "
            "only saves in the authenticated prefix"),
    "Gates.test_no_t2_evidence_and_no_waiver_holds_transients":
        (RV, "AnalysisWiring.test_the_run_gate"),
    "Gates.test_evidence_must_be_affirmative": ("shared", "gates.deletion_allowed; tested in test_driver"),
    "Gates.test_waiver_must_name_deletion_and_v1_and_never_enables_p1":
        ("shared", "gates.Waiver; tested in test_driver"),
    "Gates.test_t2_retention_policy_is_its_own": (RV, "AnalysisWiring.test_the_run_gate"),
    "Gates.test_retained_and_check_dumps_never_deleted":
        (P, "Retention.test_retained_kinds_are_never_released_whatever_the_gate_says"),
    "Gates.test_competing_disk_use_pauses_for_peter":
        (RV, "Segment2Wiring gate on measured free space (test_refusals_before_any_launch)"),
    "Gates.test_launch_gate_is_wired": (RV, "Segment2Wiring.test_refusals_before_any_launch"),
    "Gates.test_launch_gate_adds_the_stop_reserve": ("shared", "gates.launch_need; tested in test_driver"),
    "Gates.test_segment1_needs_an_explicit_stop_plan": ("segment 1", "test_segment1"),
    "Gates.test_segment1_writer_is_gated_after_launch": ("segment 1", "test_segment1"),
    "Gates.test_segment1_retry_is_gated_again": ("segment 1", "test_segment1"),
    "Gates.test_segment1_gate_for_each_adapter_chunk": ("segment 1", "test_segment1"),
    "Gates.test_launch_gate_covers_every_transient_when_the_gate_holds":
        ("deferred", "the production reservation for processing outputs is a later increment"),
    "Gates.test_reservations_include_check_dumps_records_and_digests":
        ("deferred", "the production reservation for processing outputs is a later increment"),
    "Gates.test_write_gate": ("shared", "gates.write_gate; tested in test_driver"),
    "DeletionConfirmed.test_unlinked_file_held_open_is_not_confirmed":
        (P, "Retention.test_logical_size_is_not_allocation; a release is confirmed only by freed allocation"),
    "DeletionConfirmed.test_delayed_release_is_confirmed_on_the_retry_without_double_credit":
        (P, "Retention.test_a_cut_after_the_measurement_before_the_receipt_uses_the_same_baseline"),
    "DeletionConfirmed.test_competing_use_during_deletion_is_not_confirmed":
        (P, "Retention.test_no_space_rise_and_a_failing_delete_stay_stopped"),
    "DeletionConfirmed.test_deletion_io_error_is_a_failed_check":
        (P, "Retention.test_no_space_rise_and_a_failing_delete_stay_stopped"),
    "DeletionConfirmed.test_confirmation_rule": (P, "Retention.test_a_confirmed_receipt_without_its_proof_stops_the_run"),
    "FailureRule.test_transition_verification_failure_is_retried_from_segment_1":
        ("segment 1", "the transition is verified and sealed by segment 1 (test_segment1); segment 2 refuses "
                      "a transition that does not authenticate (Identity.test_start_and_load_refuse_what_is_not_this_run)"),
    "FailureRule.test_persistent_transition_failure_ends_the_run": ("segment 1", "test_segment1"),
    "FailureRule.test_drain_failure_once_and_persistently":
        (RT, "Replay.test_the_drain_s_failure_rule"),
    "FailureRule.test_read_back_mismatch_is_a_failed_check":
        (P, "DurableChecks.test_a_failed_publication_is_reported_as_such_and_never_counts"),
    "FailureRule.test_retry_never_overwrites_the_failed_dump":
        (RT, "Replay.test_an_enzo_crash_is_retried_from_the_last_verified_save (the partial stays evidence)"),
    "FailureRule.test_recovered_keys_are_replayed":
        (P, "Processing.test_a_crash_inside_processing_resumes_without_a_second_record"),
    "FailureRule.test_names_carry_exact_time_and_cycle": (S2, "the journal's saves carry their cycle and time"),
    "FailureRule.test_unknown_digest_mode_is_refused": (RV, "T3.test_write_check_is_explicit"),
    "FailureRule.test_wrong_shape_with_a_matching_digest_fails_step_2": (RV, "Verify.test_schema_failures"),
    "Resume.test_fresh_process_resumes_one_verified_chain":
        (RT, "Replay.test_a_fresh_process_resumes_after_a_journaled_failure"),
    "Resume.test_store_round_trip_is_lossless_for_real_records":
        (RV, "AnalysisWiring.test_tuple_key_products_survive_the_journal_intact_and_released"),
    "Clock.test_seven_days": (RV, "Ledger.test_persists; Segment2Wiring budget refusals"),
    "Clock.test_each_chunk_gets_the_remaining_budget": (RV, "Segment2Bounds.test_a_shorter_cap_bounds_the_attempt_and_promotion"),
    "Clock.test_segment_1_failed_work_and_pauses_count": (RV, "Ledger.test_persists (one ledger for both segments)"),
    "Clock.test_exact_168_hours_is_inside": ("shared", "the ledger's budget comparison; tested in test_driver"),
    "Clock.test_endpoint_reached_with_the_drain_unfinished":
        (P, "Processing.test_order_and_drain: complete() is false until the drain"),
    "Clock.test_second_failure_ranks_before_7_days":
        (RT, "Replay.test_a_second_failure_ends_the_run_also_after_a_restart"),
    "Clock.test_watcher_samples_every_30_s_during_chunks": ("shared", "watcher; tested in test_driver"),
    "Clock.test_watcher_stop_mid_chunk_is_a_failure":
        (RT, "Replay.test_an_enzo_crash_is_retried_from_the_last_verified_save (a stopped launch is a chunk failure)"),
    "Clock.test_watcher_rules": ("shared", "watcher; tested in test_driver"),
}


class Mapping(unittest.TestCase):
    def test_every_chain_case_is_mapped_to_a_runner_test_or_a_reason(self):
        loader = unittest.TestLoader()
        cases = set()
        for name in dir(test_driver):
            obj = getattr(test_driver, name)
            if isinstance(obj, type) and issubclass(obj, unittest.TestCase):
                cases |= {f"{name}.{t}" for t in loader.getTestCaseNames(obj)}
        cases = {c for c in cases if not c.startswith("Base.")}
        self.assertEqual(sorted(cases - set(MAP)), [])
        self.assertEqual(sorted(set(MAP) - cases), [])

    def test_each_named_runner_test_exists(self):
        import importlib
        for case, (where, how) in MAP.items():
            if where not in (P, RV, S2, RT):
                continue
            mod = importlib.import_module(f"experiments.stg04_3d.driver.{where}")
            import re
            m = re.match(r"([A-Za-z0-9_]+)\.(test_[A-Za-z0-9_]+)", how)
            if not m:
                continue
            first, cls, meth = m.group(0), m.group(1), m.group(2)
            with self.subTest(case):
                self.assertTrue(hasattr(getattr(mod, cls, None), meth), first)


class Replay(TP.Retention):
    """chain.Driver's run-level cases through the runner's advance() and finish()."""
    for _n in [n for n in dir(TP.Retention) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def go(self, r, limit=12):
        for _ in range(limit):
            if len(r.done) >= len(r.sched["saves"]):
                break
            r.advance()
        r.finish()
        return r

    def test_normal_run_releases_every_transient_and_keeps_the_rest(self):
        r = self.go(self.run_with())
        self.assertTrue(r.complete())
        self.assertEqual(r.failures, [])
        self.assertEqual([x["i"] for x in r.processed], [0, 1, 2, 3])
        self.assertEqual([k for k, x in enumerate(r.done) if (x.get("released") or {}).get("state") == "deleted"], [1, 2])
        for k in (0, 3):
            self.assertTrue(os.path.exists(os.path.join(self.root, r.done[k]["path"])))

    def test_a_killed_pass_is_retried_and_counts_no_failure(self):
        r = self.started_with(FakeEnzo([["sample"]] * 3), self.processor(red=Pass(fail={1})))
        r.retention, r.free_bytes = (lambda i, kind: (False, "held")), self.free
        self.go(r)
        self.assertEqual(r.failures, [])
        self.assertEqual([t["state"] for t in r.checks["1"]["tries"]], ["failed", "passed"])

    def test_a_second_miss_is_the_run_s_one_failure_then_fresh_tries(self):
        r = self.started_with(FakeEnzo([["sample"]] * 3), self.processor(ref=Pass(fail={0, 1})))
        r.retention, r.free_bytes = (lambda i, kind: (False, "held")), self.free
        self.go(r)
        self.assertEqual(len(r.failures), 1)
        self.assertIn("save 0", r.failures[0]["why"])
        tries = r.checks["0"]["tries"]
        self.assertEqual([(t["state"], t["run"]) for t in tries], [("failed", 0), ("failed", 0), ("passed", 1)])
        self.assertEqual(len({t["key"] for t in tries}), 3)            # every try its own key
        self.assertTrue(r.checks["0"]["retried"])                     # the first verdict kept
        self.assertTrue(r.complete())

    def test_an_enzo_crash_is_retried_from_the_last_verified_save(self):
        r = self.started_with(FakeEnzo([["sample"], ["crash"], ["sample"], ["sample"]]), self.processor())
        r.retention, r.free_bytes = (lambda i, kind: (False, "held")), self.free
        self.go(r)
        self.assertEqual(len(r.failures), 1)
        self.assertIn("crashed", r.failures[0]["why"])
        self.assertTrue(any("DD0078" in x for x in r.evidence))      # the partial dump, kept
        kept = next(x for x in r.evidence if "DD0078" in x)
        self.assertTrue(os.path.isdir(os.path.dirname(os.path.join(self.root, kept))))   # never overwritten
        self.assertTrue(r.complete())

    def test_a_dump_that_fails_verification_is_retried_from_the_last_verified_save(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        bad = {"n": 0}

        def verify(p):
            if "attempt-002" in p and bad["n"] < 2:                   # both checks of one launch fail
                bad["n"] += 1
                return None
            return ec.hashes(p)
        r = self.started_with(FakeEnzo([["sample"]] * 4), self.processor(), verify=verify)
        r.retention, r.free_bytes = (lambda i, kind: (False, "held")), self.free
        self.go(r)
        self.assertEqual(len(r.failures), 1)
        self.assertIn("failed verification", r.failures[0]["why"])
        self.assertTrue(r.complete())

    def test_a_second_failure_ends_the_run_also_after_a_restart(self):
        r = self.started_with(FakeEnzo([["sample"], ["crash"]]), self.processor())
        r.retention, r.free_bytes = (lambda i, kind: (False, "held")), self.free
        r.advance()
        r.advance()                                                    # the first failure, journaled
        self.assertEqual(len(self.read()["failures"]), 1)
        r2 = self.proc_runner(FakeEnzo([["crash"]]), self.processor()).load(self.read())
        r2.retention, r2.free_bytes = r.retention, self.free
        with self.assertRaises(s2.Terminal) as e:
            r2.advance()
        self.assertIn("second failure", str(e.exception))
        with self.assertRaises(s2.Terminal):                           # and it stays the end
            self.proc_runner(FakeEnzo([["sample"]]), self.processor()).load(self.read()).advance()

    def test_a_fresh_process_resumes_after_a_journaled_failure(self):
        r = self.started_with(FakeEnzo([["sample"], ["crash"]]), self.processor())
        r.retention, r.free_bytes = (lambda i, kind: (False, "held")), self.free
        r.advance()
        r.advance()
        r2 = self.proc_runner(FakeEnzo([["sample"], ["sample"]]), self.processor()).load(self.read())
        r2.retention, r2.free_bytes = r.retention, self.free
        self.go(r2)
        self.assertEqual(len(r2.failures), 1)
        self.assertEqual([x["i"] for x in r2.done], [0, 1, 2, 3])
        self.assertTrue(r2.complete())

    def test_the_drain_s_failure_rule(self):
        for fails, ends in (({2}, False), ({2, 3, 4, 5}, True)):
            with self.subTest(fails=fails):
                self.tearDown()
                self.setUp()
                r = self.started_with(FakeEnzo([["sample"]] * 3), self.processor(ref=Pass(fail=fails)))
                r.retention, r.free_bytes = (lambda i, kind: (False, "held")), self.free
                for _ in range(3):
                    r.advance()
                if ends:
                    with self.assertRaises(s2.Terminal):
                        r.finish()
                    self.assertEqual(len(r.failures), 2)
                else:
                    r.finish()
                    self.assertEqual(r.failures, [])
                    self.assertTrue(r.complete())

    def test_a_changed_sealed_dump_is_not_retried(self):
        r = self.started_with(FakeEnzo([["sample"]] * 3), self.processor())
        r.retention, r.free_bytes = (lambda i, kind: (False, "held")), self.free
        r.advance()
        r.advance()                                                    # saves 0, 1 and 2; save 0 processed
        p = os.path.join(self.root, r.done[1]["path"])
        os.chmod(p, 0o644)
        with open(p, "a") as f:
            f.write("# changed\n")
        with self.assertRaises(s2.Terminal):
            r.advance()                                                # save 1's dump no longer matches its seal
        self.assertEqual(r.failures, [])


if __name__ == "__main__":
    unittest.main()
