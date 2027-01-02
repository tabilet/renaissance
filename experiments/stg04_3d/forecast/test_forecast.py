"""The forecast against hand calculations on synthetic timing records, and the choice rule
on constructed cases that exercise every branch (prep plan §3.11)."""
import math
import unittest

from experiments.stg04_3d.common import timeline
from experiments.stg04_3d.forecast import choice, forecast as fc


def records():
    t2 = fc.T2Record(zone_updates={"A": {0: 1e9, 4: 2e8, 8: 5e7}, "B": {0: 1e9, 4: 2e8, 8: 5e7}}, compute_s={0: 1e4, 4: 4e3, 8: 2e3},
                     mpi_wait_s={0: 1e3, 4: 4e2, 8: 8e2}, seg1_zone_updates={0: 3e8, 4: 1e7},
                     bytes_per_dump={"transition": 2e9, "transient": 1e9, "kept": 2e9}, bandwidth=5e8,
                     chunk_overhead_s=30.0,
                     verify_s_per_dump={"transition": 40.0, "transient": 20.0, "kept": 40.0},
                     reducer_s={"fof": 10.0, "fluxes": 20.0}, reference_s={"fof": 12.0, "fluxes": 22.0},
                     hosts_elements=((1e5, 1e3), (1e6, 1e4), (1e7, 1e5)), tree_limit=fc.TREE_LIMIT,
                     direct_s_per_pair=1e-8, tree_s_per_nlogn=1e-6, mock_s=2.0, pilot_pair_s=0.5,
                     memory_gb={"per_level": 1.0, "particles": 0.5, "reducer": 0.25, "reference": 0.25},
                     gb_per_element=1e-6)
    t3 = fc.T3Record(compute_per_zone={0: 2e-5, 4: 3e-5}, mpi_fraction={0: 0.2, 4: 0.05},
                     baseline_memory_gb=4.0)
    return t2, t3


class Timeline(unittest.TestCase):
    def test_dots_worked_case(self):
        # three dumps, two 3 s chunks, both passes 5 s each: 2 x (5 - 3) + 5 = 9 s beyond chunks
        proc = timeline.processing_hours(5.0, 5.0)
        total, stall, drain = timeline.segment2_hours([3.0, 3.0], [proc] * 3)
        self.assertEqual((stall, drain, total - 6.0), (4.0, 5.0, 9.0))

    def test_driver_and_forecast_price_the_same_run(self):
        # the fake driver's elapsed time and the timeline's total agree on the same inputs
        import os, tempfile, shutil
        from experiments.stg04_3d.driver import chain, fakes, gates, test_driver as td
        tmp = tempfile.mkdtemp()
        try:
            disk = fakes.FakeDisk.for_stand_in([os.path.join(tmp, "run")])
            d = chain.Driver(td.saves(), os.path.join(tmp, "w"), fakes.FakeEnzo(os.path.join(tmp, "run"), 3.0),
                             fakes.FakePass("r", hours=5.0), fakes.FakePass("f", hours=4.0),
                             td.cfg(verify_hours=0.25), disk=disk)
            r = d.run()
        finally:
            shutil.rmtree(tmp)
        n = len(td.saves())
        total, stall, drain = timeline.segment2_hours([3.0] * (n - 1), [5.0] * n, 0.25)
        self.assertAlmostEqual(r.elapsed_h, total)
        self.assertAlmostEqual(r.stall_h, stall)

    def test_rejects_bad_times(self):
        with self.assertRaises(ValueError):
            timeline.segment2_hours([1.0], [1.0, float("nan")])
        with self.assertRaises(ValueError):
            timeline.segment2_hours([1.0, 1.0], [1.0, 1.0])


class Terms(unittest.TestCase):
    def test_s_per_level_and_extrapolation(self):
        t2, t3 = records()
        s, pz = fc.s_factors(t2, t3)
        self.assertAlmostEqual(s[0], 2e-5 / 1e-5)
        self.assertAlmostEqual(s[4], 3e-5 / 2e-5)
        self.assertAlmostEqual(s[8], s[4])                       # from the highest overlap
        s2, _ = fc.s_factors(t2, t3, 2.0)
        self.assertAlmostEqual(s2[8], 2 * s[4])
        self.assertAlmostEqual(s2[0], s[0])                      # range applies to extrapolation only

    def test_hand_calculation(self):
        t2, t3 = records()
        V = 8
        out = fc.forecast(t2, t3, "B", "i", V, largest_host_mass=100.0, t1_patch_ratio=1.03)
        n = fc.counts("B", "i")
        hydro = {0: 1e9 * V * 1e-5 * 2.0, 4: 2e8 * V * 2e-5 * 1.5, 8: 5e7 * V * 4e-5 * 1.5}
        self.assertAlmostEqual(out["terms"]["hydro"], sum(hydro.values()))
        sync = 0.2 * hydro[0] + 0.1 * hydro[4] + 0.4 * hydro[8]     # larger of T2's and T3's
        self.assertAlmostEqual(out["terms"]["sync"], sync)
        seg1 = 3e8 * V * 1e-5 * 2.0 + 1e7 * V * 2e-5 * 1.5
        self.assertAlmostEqual(out["terms"]["segment1"], seg1 + 0.2 * 3e8 * V * 1e-5 * 2.0 + 0.1 * 1e7 * V * 2e-5 * 1.5)
        io = 1e9 * V / 5e8 * n["transient"] + 2e9 * V / 5e8 * (n["kept"] + 1)   # per kind
        self.assertAlmostEqual(out["terms"]["io"], io)
        self.assertAlmostEqual(out["terms"]["chunks"], 30 * V * n["chunks"])
        self.assertAlmostEqual(out["terms"]["verification"], 20 * V * n["transient"] + 40 * V * (n["kept"] + 1))
        # concurrent passes: the slower one, 34 x V, not the sum
        self.assertAlmostEqual(out["processing_s_per_dump"]["driver"], 34 * V)
        self.assertAlmostEqual(out["terms"]["drain"], 34 * V)        # once
        self.assertEqual(out["patch_ratio_t1"], 1.03)
        self.assertAlmostEqual(out["days"], sum(out["terms"].values()) / 86400)

    def test_stall_uses_each_chunks_own_overlap(self):
        # a short chunk (a kept save just after a grid point) stalls even when long ones do not
        t2, t3 = records()
        t2.reducer_s = {"fof": 3000.0, "fluxes": 0.0}
        t2.reference_s = {"fof": 0.0, "fluxes": 0.0}
        out = fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0)
        sv = fc.grid.schedule("B", "i")
        span = sv[-1].t_myr - sv[0].t_myr
        enzo = out["terms"]["hydro"] + out["terms"]["sync"]
        io = {k: t2.bytes_per_dump[k] * 8 / t2.bandwidth for k in fc.KINDS}
        expect = sum(max(0.0, 3000.0 * 8 - (enzo * (b.t_myr - a.t_myr) / span + 30 * 8 + io[b.kind]))
                     for a, b in zip(sv[:-1], sv[1:]))
        self.assertAlmostEqual(out["terms"]["stall"], expect)

    def test_a_z22_start_still_evolves_from_z30(self):
        t2, t3 = records()
        a = fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0)
        b = fc.forecast(t2, t3, "B", "ii", 8, largest_host_mass=100.0, t1_patch_ratio=1.0)
        self.assertEqual(a["terms"]["hydro"], b["terms"]["hydro"])
        self.assertEqual(a["terms"]["segment1"], b["terms"]["segment1"])
        self.assertLess(b["counts"]["dumps"], a["counts"]["dumps"])

    def test_counts_per_combination(self):
        self.assertEqual(fc.counts("B", "i")["transient"], 132)
        self.assertEqual(fc.counts("A", "iv")["transient"], 26)
        self.assertEqual(fc.counts("A", "i")["chunks"], 153 + 6)

    def test_direct_below_and_tree_above_the_limit(self):
        t2, _ = records()
        self.assertAlmostEqual(fc.self_energy_s(t2, 1000), 1e-8 * 1000 * 999 / 2)
        self.assertAlmostEqual(fc.self_energy_s(t2, 20000), 1e-8 * 20000 * 19999 / 2)
        self.assertAlmostEqual(fc.self_energy_s(t2, 20001), 1e-6 * 20001 * math.log(20001))

    def test_mass_to_element_rule_and_stress_host(self):
        t2, t3 = records()
        A, alpha = fc.mass_to_element(t2.hosts_elements)
        self.assertAlmostEqual(alpha, 1.0)
        self.assertAlmostEqual(A, 1e-2)
        a = fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=1e8, t1_patch_ratio=1.0)
        b = fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=1e8, stress_host=True, t1_patch_ratio=1.0)
        N = 1e-2 * 1e8
        self.assertAlmostEqual(a["terms"]["drain"], 34 * 8 + 1e-6 * N * math.log(N))
        self.assertGreater(b["terms"]["drain"], a["terms"]["drain"])

    def test_missing_or_nonfinite_inputs_are_refused(self):
        t2, t3 = records()
        with self.assertRaises(ValueError):
            fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=100.0)   # no patch ratio
        for field, bad in (("bandwidth", float("nan")), ("bytes_per_dump", {"transient": 1e9}),
                           ("mpi_wait_s", {0: 1e3, 4: 4e2}), ("reducer_s", {"fof": float("inf"), "fluxes": 1.0})):
            t2, t3 = records()
            setattr(t2, field, bad)
            with self.assertRaises(ValueError, msg=field):
                fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0)

    def test_memory_counts_both_passes_peaks(self):
        t2, t3 = records()
        # Enzo 4 + 16 x 1.5; each pass 16 x 0.25 plus its own copy of a 1e6-element host (1 GB)
        self.assertAlmostEqual(fc.memory(t2, t3, 16, 1e6), 4 + 24 + 2 * (4 + 1))
        t2.memory_gb = {"per_level": 1.0}
        with self.assertRaises(ValueError):
            fc.memory(t2, t3, 16)

    def test_the_zone_updates_are_the_options_own(self):
        # Dots, b31a858 item 6: a cost spike between z = 16 and 15 changes A alone. T2 runs to
        # z = 15, so its compute grows with the spike and the cost per zone update holds.
        t2, t3 = records()
        a, b = (fc.forecast(t2, t3, o, "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0) for o in ("A", "B"))
        t2.zone_updates["A"] = {0: 2e9, 4: 2e8, 8: 5e7}
        t2.compute_s = {0: 2e4, 4: 4e3, 8: 2e3}
        a2, b2 = (fc.forecast(t2, t3, o, "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0) for o in ("A", "B"))
        self.assertAlmostEqual(a2["terms"]["hydro"] - a["terms"]["hydro"], 1e9 * 8 * 1e-5 * 2.0)
        self.assertAlmostEqual(b2["terms"]["hydro"], b["terms"]["hydro"])

    def test_selection_needs_measured_host_inputs_and_the_shared_tree_limit(self):
        from experiments.stg04_3d.reducer import binding
        import inspect
        from experiments.stg04_3d.reference import energy
        self.assertEqual(fc.TREE_LIMIT, binding.TREE_LIMIT)
        self.assertEqual(fc.TREE_LIMIT, inspect.signature(energy.self_energy).parameters["limit"].default)
        for field, bad in (("tree_limit", 2000), ("hosts_elements", ()), ("direct_s_per_pair", 0.0),
                           ("gb_per_element", 0.0), ("memory_gb", {})):
            t2, t3 = records()
            setattr(t2, field, bad)
            with self.assertRaises(ValueError, msg=field):
                fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0)
        t2, t3 = records()
        with self.assertRaises(ValueError):
            fc.forecast(t2, t3, "B", "i", 8, t1_patch_ratio=1.0)        # no largest host
        with self.assertRaises(ValueError):
            fc.memory(t2, t3, 16, 0.0)                                    # no measured host size
        del t2.zone_updates["A"]                 # T2 says it reached A but has no A updates
        with self.assertRaises(ValueError):
            fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0)

    def test_b_alone_when_t2_stopped_at_z16(self):
        # plan section 4: missing z = 16 to 15 removes only A (Dots, acf95f1 item 6)
        t2, t3 = records()
        full = fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0)
        del t2.zone_updates["A"]
        t2.reached = "B"
        t2.compute_s = {0: 1e4 * 0.9, 4: 4e3 * 0.9, 8: 2e3 * 0.9}      # measured over its own span
        t2.zone_updates["B"] = {0: 0.9e9, 4: 1.8e8, 8: 4.5e7}
        b = fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0)
        self.assertAlmostEqual(b["terms"]["hydro"], 0.9 * full["terms"]["hydro"])
        with self.assertRaises(ValueError):
            fc.forecast(t2, t3, "A", "i", 8, largest_host_mass=100.0, t1_patch_ratio=1.0)

    def test_negative_days_or_memory_are_refused_in_the_choice(self):
        for kw in ({"days_v16_s_high": -1.0}, {"memory_v16_gb": -5.0}):
            d = choice.choose(15.0, {("i", "A"): cand("i", "A", **kw)}, ram_gb=64.0)
            self.assertIsNone(d.candidate, kw)
            self.assertTrue(any("negative" in n for n in d.notes), d.notes)

    def test_mock_study(self):
        t2, _ = records()
        self.assertAlmostEqual(fc.mock_study_seconds(t2, 6000, 12000), 2 * 6000 + 0.5 * 12000)


def cand(comb, opt, **kw):
    base = dict(coverage_ok=True, feasible_k=True, mock_study_ok=True, histories_ok=True, disk_ok=True,
                memory_v16_gb=10.0, days_v16_s_high=5.0, positives_z16=5)
    base.update(kw)
    return choice.Candidate(comb, opt, **base)


class Choice(unittest.TestCase):
    def all_(self, over=None):
        out = {k: cand(*k) for k in choice.ORDER}
        for k, kw in (over or {}).items():
            out[k] = cand(*k, **kw)
        return out

    def test_t2_not_reaching_16_returns_to_peter(self):
        d = choice.choose(16.5, self.all_(), 64)
        self.assertEqual(d.action, "return to Peter")

    def test_plan_choice_launches(self):
        d = choice.choose(15.0, self.all_(), 64)
        self.assertEqual((d.action, d.candidate), ("launch", ("i", "A")))

    def test_a_needs_t2_at_15(self):
        d = choice.choose(16.0, self.all_(), 64)
        self.assertEqual(d.candidate, ("i", "B"))

    def test_each_filter_drops_a_candidate(self):
        for kw in ({"coverage_ok": False}, {"feasible_k": False}, {"mock_study_ok": False},
                   {"histories_ok": False}, {"disk_ok": False}, {"memory_v16_gb": 45.0},
                   {"days_v16_s_high": 7.5}):
            d = choice.choose(15.0, self.all_({("i", "A"): kw}), 64)
            self.assertEqual(d.candidate, ("i", "B"), kw)

    def test_memory_limit_is_70_percent(self):
        d = choice.choose(15.0, self.all_({("i", "A"): {"memory_v16_gb": 44.8}}), 64)
        self.assertEqual(d.candidate, ("i", "A"))

    def test_fallback_combination_needs_peters_yes(self):
        slow = {"days_v16_s_high": 9.0}
        d = choice.choose(15.0, self.all_({("i", "A"): slow, ("i", "B"): slow}), 64)
        self.assertEqual((d.action, d.candidate), ("launch on Peter's yes", ("ii", "A")))
        self.assertIn("histories before z = 22", d.notes[0])

    def test_no_candidate(self):
        slow = {k: {"days_v16_s_high": 9.0} for k in choice.ORDER}
        d = choice.choose(15.0, self.all_(slow), 64)
        self.assertEqual(d.action, "return to Peter")
        self.assertIn("deferred", d.notes[-1])

    def test_support_check_uses_the_chosen_candidates_own_count(self):
        d = choice.choose(15.0, self.all_({("i", "A"): {"positives_z16": 1}}), 64)
        self.assertEqual((d.action, d.candidate), ("launch on Peter's yes", ("i", "A")))
        self.assertIn("support check for (i)A", d.notes[0])
        # another candidate's poor support does not touch the chosen one
        d = choice.choose(15.0, self.all_({("iv", "B"): {"positives_z16": 0}}), 64)
        self.assertEqual((d.action, d.candidate), ("launch", ("i", "A")))
        self.assertEqual(choice.choose(15.0, self.all_({("i", "A"): {"positives_z16": 2}}), 64).action,
                         "launch")                           # 16 >= 10

    def test_missing_or_nonfinite_budgets_drop_the_candidate(self):
        for kw in ({"days_v16_s_high": float("nan")}, {"days_v16_s_high": None},
                   {"memory_v16_gb": float("inf")}, {"positives_z16": None}, {"coverage_ok": 1}):
            d = choice.choose(15.0, self.all_({("i", "A"): kw}), 64)
            self.assertEqual(d.candidate, ("i", "B"), kw)
        with self.assertRaises(ValueError):
            choice.choose(15.0, self.all_(), float("nan"))

    def test_inclusive_limits(self):
        d = choice.choose(15.0, self.all_({("i", "A"): {"days_v16_s_high": 7.0, "memory_v16_gb": 0.7 * 64}}), 64)
        self.assertEqual(d.candidate, ("i", "A"))


if __name__ == "__main__":
    unittest.main()
