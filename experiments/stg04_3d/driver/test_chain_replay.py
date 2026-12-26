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

P, RV, S2, RT, S1, D = ("test_processing", "test_run_and_verify", "test_segment2", "test_chain_replay",
                        "test_segment1", "test_driver")

# chain.Driver case -> (kind, [module:Class.test ...], note). Kinds (Dots, 14:03 UTC, item 2):
#   replayed    the runner test does what the chain case does, through the runner
#   runner rule the runner keeps a different, reviewed rule, which its test shows
#   partial     runner tests carry part of the case; the note says what remains and where
#   shared      the very module the runner uses, tested by the chain case itself
#   deferred    the supervised overlap or the processing-output reservation (later increments)
#   segment 1   segment 1's runner, tested in test_segment1
# Every named test is checked to exist.
MAP = {
    "NormalRun.test_endpoint_and_files":
        ("replayed", [f"{RT}:Replay.test_normal_run_releases_every_transient_and_keeps_the_rest"], ""),
    "NormalRun.test_records_agree_in_both_stores":
        ("replayed", [f"{P}:Processing.test_order_and_drain"], "every pair re-authenticated both ways on reload"),
    "SlowAndKilledPasses.test_slow_reducer_enzo_waits_nothing_deleted_early":
        ("partial", [f"{P}:Processing.test_order_and_drain",
                     f"{P}:Retention.test_processed_transients_are_released_with_a_receipt_and_retained_saves_never"],
         "sequentially chunk j waits for saves through j - 2 and only processed saves are released; "
         "a slow pass beside a running chunk, and its stall accounting, are the deferred overlap"),
    "SlowAndKilledPasses.test_reducer_killed_mid_dump":
        ("replayed", [f"{RT}:Replay.test_a_killed_pass_is_retried_and_counts_no_failure",
                      f"{P}:DurableChecks.test_a_death_inside_a_pass_is_an_interrupted_try"],
         "the killed-pass replay runs with the reducer and with the reference"),
    "SlowAndKilledPasses.test_reference_killed_and_stalled":
        ("partial", [f"{RT}:Replay.test_a_killed_pass_is_retried_and_counts_no_failure"],
         "the killed reference is replayed (its subtest ref); a stalled pass needs the deferred overlap's timeout"),
    "SlowAndKilledPasses.test_disagreement_holds_the_dump_and_keeps_evidence":
        ("replayed", [f"{P}:Processing.test_a_disagreement_is_retried_once_from_the_dump",
                      f"{P}:DurableChecks.test_a_rejected_pair_is_kept"], ""),
    "SlowAndKilledPasses.test_persistent_disagreement_is_a_failure":
        ("replayed", [f"{RT}:Replay.test_a_second_miss_is_the_run_s_one_failure_then_fresh_tries"], ""),
    "SlowAndKilledPasses.test_reference_memory_counts_in_the_watcher":
        ("deferred", [], "the live combined Enzo, reducer and reference memory accounting is the supervised "
                         "overlap's; watcher.stop_reason itself is shared code, and the sealed memory plan "
                         "only gates each launch"),
    "EnzoFailures.test_killed_mid_chunk_resumes_from_last_verified":
        ("replayed", [f"{RT}:Replay.test_an_enzo_crash_is_retried_from_the_last_verified_save"], ""),
    "EnzoFailures.test_second_failure_ends_the_run":
        ("replayed", [f"{RT}:Replay.test_a_second_failure_ends_the_run_also_after_a_restart",
                      f"{RT}:Replay.test_a_cut_failed_launch_counts_once_and_a_third_launch_is_never_made",
                      f"{RT}:Replay.test_a_true_cut_after_either_failure_is_journaled_is_settled_once"], ""),
    "EnzoFailures.test_deletion_that_does_not_complete_starts_no_chunk":
        ("runner rule", [f"{P}:Retention.test_no_space_rise_and_a_failing_delete_stay_stopped"],
         "by Dots' 11:16 UTC review a release that does not complete is a lasting stop, not a failure to "
         "retry (chain.Driver ends in a second failure); no chunk starts either way"),
    "Corruption.test_each_injection_fails_verification":
        ("partial", [f"{RV}:Verify.test_schema_failures", f"{RV}:Verify.test_restart_check_failures_keep_evidence"],
         "chain's stand-in injectors act on its fake dump format; the runner's real verifier is tested on "
         "Enzo-format dumps against the frozen schema and the restart check"),
    "Corruption.test_bit_flip_and_swap_still_read_and_restart":
        ("partial", [f"{RV}:Verify.test_restart_check_failures_keep_evidence"],
         "the stand-in's read-and-restart of a corrupted dump; the real path compares the reloaded state"),
    "Corruption.test_read_back_mode_cannot_catch_write_corruption":
        ("partial", [f"{RV}:Verify.test_fletcher32_required_in_that_mode", f"{RV}:T3.test_write_check_is_explicit"],
         "the write-time check is required and explicit; read-back only needs Peter's separate approval"),
    "Corruption.test_each_injection_pauses_the_driver_in_a_run":
        ("replayed", [f"{RT}:Replay.test_a_dump_that_fails_verification_is_retried_from_the_last_verified_save"],
         "one failing dump; the injectors themselves are the verifier's cases above"),
    "Duplicates.test_identical_is_unchanged_different_keeps_both":
        ("shared", [f"{D}:Duplicates.test_identical_is_unchanged_different_keeps_both"], "store.RecordStore"),
    "Duplicates.test_divergent_reprocessing_in_a_run":
        ("replayed", [f"{P}:DurableChecks.test_repeated_cuts_for_one_name_keep_every_copy"],
         "a differing second record is set aside, never overwritten"),
    "InterruptedCommit.test_each_crash_point_recovers_with_evidence":
        ("shared", [f"{D}:InterruptedCommit.test_each_crash_point_recovers_with_evidence"], "store.RecordStore"),
    "InterruptedCommit.test_interrupted_commit_in_a_run_deletes_nothing_early":
        ("replayed", [f"{P}:Processing.test_a_crash_inside_processing_resumes_without_a_second_record",
                      f"{P}:Retention.test_a_pair_that_no_longer_holds_is_not_released"], ""),
    "Gates.test_no_t2_evidence_and_no_waiver_holds_transients":
        ("replayed", [f"{RV}:AnalysisWiring.test_the_run_gate"], ""),
    "Gates.test_evidence_must_be_affirmative":
        ("shared", [f"{D}:Gates.test_evidence_must_be_affirmative"], "gates.deletion_allowed"),
    "Gates.test_waiver_must_name_deletion_and_v1_and_never_enables_p1":
        ("shared", [f"{D}:Gates.test_waiver_must_name_deletion_and_v1_and_never_enables_p1"], "gates.Waiver"),
    "Gates.test_t2_retention_policy_is_its_own": ("replayed", [f"{RV}:AnalysisWiring.test_the_run_gate"], ""),
    "Gates.test_retained_and_check_dumps_never_deleted":
        ("replayed", [f"{P}:Retention.test_retained_kinds_are_never_released_whatever_the_gate_says"], ""),
    "Gates.test_competing_disk_use_pauses_for_peter":
        ("partial", [f"{RV}:Segment2Wiring.test_refusals_before_any_launch",
                     f"{S1}:Segment1.test_space_lost_between_chunks_pauses_before_the_next_invocation"],
         "segment 2 measures free space before every launch and pauses; space taken during a chunk, between "
         "writes, is the deferred reservation's"),
    "Gates.test_launch_gate_is_wired": ("replayed", [f"{RV}:Segment2Wiring.test_refusals_before_any_launch"], ""),
    "Gates.test_launch_gate_adds_the_stop_reserve":
        ("shared", [f"{D}:Gates.test_launch_gate_adds_the_stop_reserve"], "gates.launch_need"),
    "Gates.test_segment1_needs_an_explicit_stop_plan": ("segment 1", [], ""),
    "Gates.test_segment1_writer_is_gated_after_launch": ("segment 1", [], ""),
    "Gates.test_segment1_retry_is_gated_again": ("segment 1", [], ""),
    "Gates.test_segment1_gate_for_each_adapter_chunk": ("segment 1", [], ""),
    "Gates.test_launch_gate_covers_every_transient_when_the_gate_holds":
        ("deferred", [], "the production reservation for processing outputs"),
    "Gates.test_reservations_include_check_dumps_records_and_digests":
        ("deferred", [], "the production reservation for processing outputs"),
    "Gates.test_write_gate": ("shared", [f"{D}:Gates.test_write_gate"], "gates.write_gate"),
    "DeletionConfirmed.test_unlinked_file_held_open_is_not_confirmed":
        ("replayed", [f"{P}:Retention.test_logical_size_is_not_allocation"],
         "a release is confirmed only by freed allocation"),
    "DeletionConfirmed.test_delayed_release_is_confirmed_on_the_retry_without_double_credit":
        ("replayed", [f"{P}:Retention.test_a_cut_after_the_measurement_before_the_receipt_uses_the_same_baseline"], ""),
    "DeletionConfirmed.test_competing_use_during_deletion_is_not_confirmed":
        ("runner rule", [f"{P}:Retention.test_no_space_rise_and_a_failing_delete_stay_stopped"],
         "not confirmed, and then a lasting stop"),
    "DeletionConfirmed.test_deletion_io_error_is_a_failed_check":
        ("runner rule", [f"{P}:Retention.test_no_space_rise_and_a_failing_delete_stay_stopped"],
         "a lasting stop, not a failed check to retry"),
    "DeletionConfirmed.test_confirmation_rule":
        ("replayed", [f"{P}:Retention.test_a_confirmed_receipt_without_its_proof_stops_the_run"], ""),
    "FailureRule.test_transition_verification_failure_is_retried_from_segment_1":
        ("segment 1", [f"{S2}:Identity.test_start_and_load_refuse_what_is_not_this_run"],
         "segment 2 refuses a transition that does not authenticate; the run-wide retry history across the "
         "segment 1 to 2 transition is for the full-chain integration"),
    "FailureRule.test_persistent_transition_failure_ends_the_run": ("segment 1", [], ""),
    "FailureRule.test_drain_failure_once_and_persistently":
        ("replayed", [f"{RT}:Replay.test_the_drain_s_failure_rule"], ""),
    "FailureRule.test_read_back_mismatch_is_a_failed_check":
        ("replayed", [f"{P}:DurableChecks.test_a_failed_publication_is_reported_as_such_and_never_counts"], ""),
    "FailureRule.test_retry_never_overwrites_the_failed_dump":
        ("replayed", [f"{RT}:Replay.test_an_enzo_crash_is_retried_from_the_last_verified_save"],
         "the partial dump stays as evidence"),
    "FailureRule.test_recovered_keys_are_replayed":
        ("replayed", [f"{P}:Processing.test_a_crash_inside_processing_resumes_without_a_second_record"], ""),
    "FailureRule.test_names_carry_exact_time_and_cycle":
        ("partial", [f"{S2}:Flow.test_three_saves_with_a_checkpoint_and_a_receipted_release"],
         "the runner names dumps by Enzo's own files and journals each save's exact cycle and time; there "
         "are no stand-in names"),
    "FailureRule.test_unknown_digest_mode_is_refused": ("replayed", [f"{RV}:T3.test_write_check_is_explicit"], ""),
    "FailureRule.test_wrong_shape_with_a_matching_digest_fails_step_2":
        ("partial", [f"{RV}:Verify.test_schema_failures"], "the real verifier's schema checks"),
    "Resume.test_fresh_process_resumes_one_verified_chain":
        ("replayed", [f"{RT}:Replay.test_a_killed_driver_resumes_one_verified_chain",
                      f"{RT}:Replay.test_a_fresh_process_resumes_after_a_journaled_failure"], ""),
    "Resume.test_store_round_trip_is_lossless_for_real_records":
        ("replayed", [f"{RV}:AnalysisWiring.test_tuple_key_products_survive_the_journal_intact_and_released"], ""),
    "Clock.test_seven_days": ("partial", [f"{RV}:Ledger.test_persists"], "the run's ledger and its budget"),
    "Clock.test_each_chunk_gets_the_remaining_budget":
        ("replayed", [f"{RV}:Segment2Bounds.test_a_shorter_cap_bounds_the_attempt_and_promotion"], ""),
    "Clock.test_segment_1_failed_work_and_pauses_count":
        ("partial", [f"{RV}:Ledger.test_persists"], "one ledger for both segments"),
    "Clock.test_exact_168_hours_is_inside": ("shared", [f"{D}:Clock.test_exact_168_hours_is_inside"], "the clock"),
    "Clock.test_endpoint_reached_with_the_drain_unfinished":
        ("replayed", [f"{P}:Processing.test_order_and_drain"], "complete() is false until the drain"),
    "Clock.test_second_failure_ranks_before_7_days":
        ("partial", [f"{RT}:Replay.test_a_second_failure_ends_the_run_also_after_a_restart"],
         "the second failure ends the run; its ranking against the budget is the ledger's"),
    "Clock.test_watcher_samples_every_30_s_during_chunks":
        ("deferred", [], "integrated sampling during chunks is the supervised overlap's"),
    "Clock.test_watcher_stop_mid_chunk_is_a_failure":
        ("deferred", [], "a watcher stop injected mid-chunk is the supervised overlap's; a crashed launch is "
                         "Replay.test_an_enzo_crash_is_retried_from_the_last_verified_save"),
    "Clock.test_watcher_rules": ("shared", [f"{D}:Clock.test_watcher_rules"], "watcher.stop_reason"),
}
KINDS = ("replayed", "runner rule", "partial", "shared", "deferred", "segment 1")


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

    def test_every_named_test_exists_and_each_kind_is_supported(self):
        import importlib
        for case, (kind, ids, note) in MAP.items():
            with self.subTest(case):
                self.assertIn(kind, KINDS)
                if kind in ("replayed", "runner rule", "partial", "shared"):
                    self.assertTrue(ids, "a claim of coverage names its tests")
                if kind in ("partial", "deferred", "runner rule"):
                    self.assertTrue(note, "what remains, or the rule kept, is said")
                for ref in ids:
                    mod, _, rest = ref.partition(":")
                    cls, _, meth = rest.partition(".")
                    m = importlib.import_module(f"experiments.stg04_3d.driver.{mod}")
                    self.assertTrue(meth.startswith("test_") and callable(getattr(getattr(m, cls, None), meth, None)), ref)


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
        for side in ("red", "ref"):                        # the reducer, then the reference
            with self.subTest(side):
                self.tearDown()
                self.setUp()
                r = self.started_with(FakeEnzo([["sample"]] * 3), self.processor(**{side: Pass(fail={1})}))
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

    # Dots, 14:03 UTC, item 1: a failed launch is counted once and durably, across any cut
    def nth(self, point, n):
        seen = [0]

        def hook(p):
            if p == point:
                seen[0] += 1
                if seen[0] == n:
                    raise s2.SimulatedCrash(p)
        return hook

    def held(self, r):
        r.retention, r.free_bytes = (lambda i, kind: (False, "held")), self.free
        return r

    def reload(self, plans):
        fake = FakeEnzo(plans)
        return self.held(self.proc_runner(fake, self.processor()).load(self.read())), fake

    CUTS = (("killed inside the launch", ["die"], None, 0),
            ("before classification", ["partial"], "inventory", 2),
            ("after the failure is journaled", ["crash"], "failure-journaled", 1),
            ("after the charge, before the close", ["crash"], "charged", 2))

    def test_a_cut_failed_launch_counts_once_and_a_third_launch_is_never_made(self):
        for why, plan, point, n in self.CUTS:
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                r = self.held(self.started_with(FakeEnzo([["sample"], plan]), self.processor(),
                                                hook=self.nth(point, n) if point else None))
                r.advance()
                with self.assertRaises(s2.SimulatedCrash):
                    r.advance()
                r2, _ = self.reload([["crash"]])          # the second failing launch
                with self.assertRaises(s2.Terminal):
                    r2.advance()
                f = self.read()["failures"]
                self.assertEqual(len(f), 2, f)
                self.assertEqual(len({x["attempt"] for x in f}), 2)   # one per launch, never twice
                r3, fake = self.reload([["sample"]])
                with self.assertRaises(s2.Terminal):
                    r3.advance()
                self.assertEqual(fake.launched, [])        # no third launch

    def test_a_cut_failed_launch_then_a_good_run_has_one_failure(self):
        for why, plan, point, n in self.CUTS:
            with self.subTest(why):
                self.tearDown()
                self.setUp()
                r = self.held(self.started_with(FakeEnzo([["sample"], plan]), self.processor(),
                                                hook=self.nth(point, n) if point else None))
                r.advance()
                with self.assertRaises(s2.SimulatedCrash):
                    r.advance()
                for _ in range(2):                         # recovery may run more than once
                    self.reload([])[0].complete()
                r2, _ = self.reload([["sample"], ["sample"]])
                self.go(r2)
                self.assertEqual(len(r2.failures), 1)
                self.assertTrue(r2.complete())

    def test_a_true_cut_after_either_failure_is_journaled_is_settled_once(self):
        from experiments.stg04_3d.driver.test_processing import Ledger
        for which, plans, n in (("first", [["sample"], ["crash"]], 1),
                                ("second", [["sample"], ["crash"], ["crash"]], 2)):
            with self.subTest(which):
                self.tearDown()
                self.setUp()
                led = Ledger()
                r = self.held(self.started_with(FakeEnzo(plans), self.processor(), charge=led,
                                                hook=self.nth("failure-journaled", n)))
                r.advance()
                if which == "second":
                    r.advance()                            # the first failure, settled normally
                with self.assertRaises(s2.SimulatedCrash):
                    r.advance()
                f = self.read()["failures"]
                self.assertEqual(len(f), n)
                cut = f[-1]["attempt"]
                self.assertEqual(r.adapter_for(len(r.done)).current_attempt(), cut)   # left open
                self.assertNotIn(cut, led.keys)                                       # and uncharged

                def reload(p):
                    fake = FakeEnzo(p)
                    x = self.held(self.proc_runner(fake, self.processor(), charge=led).load(self.read()))
                    return x, fake
                r2, fake2 = reload([["crash"]] if which == "first" else [["sample"]])
                with self.assertRaises(s2.Terminal):
                    r2.advance()
                self.assertEqual(led.calls.count(cut), 1)                  # charged once, on recovery
                self.assertIsNone(r2.adapter_for(len(r2.done)).current_attempt())
                f = self.read()["failures"]
                self.assertEqual(len(f), 2)
                self.assertEqual(len({x["attempt"] for x in f}), 2)
                self.assertEqual(len(fake2.launched), 1 if which == "first" else 0)
                r3, fake3 = reload([["sample"]])
                with self.assertRaises(s2.Terminal):
                    r3.advance()
                with self.assertRaises(s2.Terminal):
                    r3.finish()
                self.assertEqual(fake3.launched, [])                       # no third launch
                self.assertEqual(led.calls.count(cut), 1)
                self.assertFalse(r3.complete())                            # never a success

    def test_an_unsettled_last_launch_keeps_the_verdict_and_its_marker(self):
        r = self.held(self.started_with(FakeEnzo([["sample"], ["crash"], ["crash"]]), self.processor(),
                                        hook=self.nth("failure-journaled", 2)))
        r.advance()
        r.advance()
        with self.assertRaises(s2.SimulatedCrash):
            r.advance()
        r2, fake = self.reload([["sample"]])
        real = r2.adapter_for

        def busy(i):
            a = real(i)

            def reconcile():
                raise chain.StopRun("Enzo from that attempt may still be running")
            a.reconcile = reconcile
            return a
        r2.adapter_for = busy
        with self.assertRaises(s2.Terminal) as e:
            r2.advance()
        self.assertIn("second failure", str(e.exception))
        self.assertIn("not yet settled", str(e.exception))
        self.assertIsNotNone(real(len(r2.done)).current_attempt())       # the marker kept
        self.assertEqual(len(self.read()["failures"]), 2)
        self.assertEqual(fake.launched, [])

    def test_a_close_that_does_not_confirm_launches_nothing(self):
        """Dots, 14:46 UTC: reconcile succeeds, then close_attempt refuses (its processes may still
        run): the marker stays, nothing launches, the charge is made once under its key, and on the
        terminal path the second-failure verdict carries the unsettled reason."""
        from experiments.stg04_3d.driver.test_processing import Ledger
        for which, plans, n in (("retry path", [["sample"], ["crash"]], 1),
                                ("terminal path", [["sample"], ["crash"], ["crash"]], 2)):
            with self.subTest(which):
                self.tearDown()
                self.setUp()
                led = Ledger()
                r = self.held(self.started_with(FakeEnzo(plans), self.processor(), charge=led,
                                                hook=self.nth("failure-journaled", n)))
                for _ in range(n):
                    r.advance()
                with self.assertRaises(s2.SimulatedCrash):
                    r.advance()
                cut = self.read()["failures"][-1]["attempt"]

                def reload(p, refuse):
                    fake = FakeEnzo(p)
                    x = self.held(self.proc_runner(fake, self.processor(), charge=led).load(self.read()))
                    if refuse:
                        real = x.adapter_for

                        def stuck(i):
                            a = real(i)
                            a.close_attempt = lambda: False      # the marker is kept
                            return a
                        x.adapter_for = stuck
                    return x, fake
                r2, fake2 = reload([["sample"], ["sample"]], refuse=True)
                if which == "retry path":
                    with self.assertRaises(chain.StopRun) as e:
                        r2.advance()
                    self.assertIn("could not be closed", str(e.exception))
                else:
                    with self.assertRaises(s2.Terminal) as e:
                        r2.advance()
                    self.assertIn("not yet settled", str(e.exception))
                self.assertEqual(fake2.launched, [])                         # no launch over it
                self.assertEqual(r2.adapter_for(len(r2.done)).current_attempt(), cut)
                self.assertIn(cut, led.keys)                                 # charged, once
                self.assertEqual(len(self.read()["failures"]), n)
                r3, fake3 = reload([["sample"], ["sample"]], refuse=False)   # the close now confirms
                if which == "retry path":
                    self.go(r3)
                    self.assertEqual(len(r3.failures), 1)
                    self.assertTrue(r3.complete())
                else:
                    with self.assertRaises(s2.Terminal) as e:
                        r3.advance()
                    self.assertNotIn("not yet settled", str(e.exception))
                    self.assertEqual(fake3.launched, [])
                    self.assertIsNone(r3.adapter_for(len(r3.done)).current_attempt())
                self.assertEqual(len([k for k in led.keys if k == cut]), 1)

    def test_a_cut_after_a_promotion_is_no_failure(self):
        r = self.held(self.started_with(FakeEnzo([["sample"], ["sample"]]), self.processor(),
                                        hook=self.nth("promotion", 2)))
        r.advance()
        with self.assertRaises(s2.SimulatedCrash):
            r.advance()
        r2, _ = self.reload([["sample"]])
        self.go(r2)
        self.assertEqual(r2.failures, [])
        self.assertTrue(r2.complete())

    def test_a_killed_driver_resumes_one_verified_chain(self):
        """chain.Driver's Resume case: the active driver is killed inside a launch; a fresh
        process resumes from the last verified save with one failure."""
        r = self.held(self.started_with(FakeEnzo([["sample"], ["die"]]), self.processor()))
        r.advance()
        with self.assertRaises(s2.SimulatedCrash):
            r.advance()
        r2, _ = self.reload([["sample"], ["sample"]])
        self.go(r2)
        self.assertEqual(len(r2.failures), 1)
        self.assertIn("interrupted launch", r2.failures[0]["why"])
        self.assertEqual([x["i"] for x in r2.done], [0, 1, 2, 3])
        self.assertTrue(any("DD0079" in x for x in r2.evidence))
        self.assertTrue(r2.complete())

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
