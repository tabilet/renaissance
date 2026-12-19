"""The forecast against hand calculations on synthetic timing records, and the choice rule
on constructed cases that exercise every branch (prep plan §3.11)."""
import math
import unittest

from experiments.stg04_3d.forecast import choice, forecast as fc


def records():
    t2 = fc.T2Record(zone_updates={0: 1e9, 4: 2e8, 8: 5e7}, compute_s={0: 1e4, 4: 4e3, 8: 2e3},
                     mpi_wait_s={0: 1e3, 4: 4e2, 8: 8e2}, bytes_per_dump=1e9, bandwidth=5e8,
                     chunk_overhead_s=30.0, verify_s_per_dump=20.0,
                     reducer_s={"fof": 10.0, "fluxes": 20.0}, reference_s={"fof": 12.0, "fluxes": 18.0},
                     enzo_s_per_chunk=200.0, hosts_elements=((1e5, 1e3), (1e6, 1e4), (1e7, 1e5)),
                     self_energy_s_per_nlogn=1e-6, mock_s=2.0, pilot_pair_s=0.5,
                     memory_gb={"per_level": 1.0, "particles": 0.5, "reducer": 0.25, "reference": 0.25})
    t3 = fc.T3Record(compute_per_zone={0: 2e-5, 4: 3e-5}, mpi_fraction={0: 0.2, 4: 0.05},
                     baseline_memory_gb=4.0)
    return t2, t3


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
        out = fc.forecast(t2, t3, "B", "i", V)
        n = fc.counts("B", "i")
        hydro = {0: 1e9 * V * 1e-5 * 2.0, 4: 2e8 * V * 2e-5 * 1.5, 8: 5e7 * V * 4e-5 * 1.5}
        self.assertAlmostEqual(out["terms"]["hydro"], sum(hydro.values()))
        sync = 0.2 * hydro[0] + 0.1 * hydro[4] + 0.4 * hydro[8]     # larger of T2's and T3's
        self.assertAlmostEqual(out["terms"]["sync"], sync)
        self.assertAlmostEqual(out["terms"]["io"], 1e9 * V / 5e8 * n["dumps"])
        self.assertAlmostEqual(out["terms"]["chunks"], 30 * V * n["chunks"])
        self.assertAlmostEqual(out["terms"]["verification"], 20 * V * n["dumps"])
        per_dump = (30 + 30) * V
        self.assertAlmostEqual(out["terms"]["stall"], max(0, per_dump - 200 * V) * n["dumps"])
        self.assertAlmostEqual(out["terms"]["drain"], per_dump)
        self.assertAlmostEqual(out["days"], sum(out["terms"].values()) / 86400)

    def test_counts_per_combination(self):
        self.assertEqual(fc.counts("B", "i")["transient"], 132)
        self.assertEqual(fc.counts("A", "iv")["transient"], 26)
        self.assertEqual(fc.counts("A", "i")["chunks"], 153 + 6)

    def test_mass_to_element_rule_and_stress_host(self):
        t2, t3 = records()
        A, alpha = fc.mass_to_element(t2.hosts_elements)
        self.assertAlmostEqual(alpha, 1.0)
        self.assertAlmostEqual(A, 1e-2)
        a = fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=1e8)
        b = fc.forecast(t2, t3, "B", "i", 8, largest_host_mass=1e8, stress_host=True)
        N = 1e-2 * 1e8
        self.assertAlmostEqual(a["terms"]["drain"], 60 * 8 + 2 * 1e-6 * N * math.log(N))
        self.assertGreater(b["terms"]["drain"], a["terms"]["drain"])

    def test_memory_and_mock_study(self):
        t2, t3 = records()
        self.assertAlmostEqual(fc.memory(t2, t3, 16, 2.0), 4 + 16 * 1.5 + 16 * 0.5 + 2)
        self.assertAlmostEqual(fc.mock_study_seconds(t2, 6000, 12000), 2 * 6000 + 0.5 * 12000)


def cand(comb, opt, **kw):
    base = dict(coverage_ok=True, feasible_k=True, mock_study_ok=True, histories_ok=True, disk_ok=True,
                memory_v16_gb=10.0, days_v16_s_high=5.0)
    base.update(kw)
    return choice.Candidate(comb, opt, **base)


class Choice(unittest.TestCase):
    def all_(self, over=None):
        out = {k: cand(*k) for k in choice.ORDER}
        for k, kw in (over or {}).items():
            out[k] = cand(*k, **kw)
        return out

    def test_t2_not_reaching_16_returns_to_peter(self):
        d = choice.choose(16.5, self.all_(), 64, 5)
        self.assertEqual(d.action, "return to Peter")

    def test_plan_choice_launches(self):
        d = choice.choose(15.0, self.all_(), 64, 5)
        self.assertEqual((d.action, d.candidate), ("launch", ("i", "A")))

    def test_a_needs_t2_at_15(self):
        d = choice.choose(16.0, self.all_(), 64, 5)
        self.assertEqual(d.candidate, ("i", "B"))

    def test_each_filter_drops_a_candidate(self):
        for kw in ({"coverage_ok": False}, {"feasible_k": False}, {"mock_study_ok": False},
                   {"histories_ok": False}, {"disk_ok": False}, {"memory_v16_gb": 45.0},
                   {"days_v16_s_high": 7.5}):
            d = choice.choose(15.0, self.all_({("i", "A"): kw}), 64, 5)
            self.assertEqual(d.candidate, ("i", "B"), kw)

    def test_memory_limit_is_70_percent(self):
        d = choice.choose(15.0, self.all_({("i", "A"): {"memory_v16_gb": 44.8}}), 64, 5)
        self.assertEqual(d.candidate, ("i", "A"))

    def test_fallback_combination_needs_peters_yes(self):
        slow = {"days_v16_s_high": 9.0}
        d = choice.choose(15.0, self.all_({("i", "A"): slow, ("i", "B"): slow}), 64, 5)
        self.assertEqual((d.action, d.candidate), ("launch on Peter's yes", ("ii", "A")))
        self.assertIn("histories before z = 22", d.notes[0])

    def test_no_candidate(self):
        slow = {k: {"days_v16_s_high": 9.0} for k in choice.ORDER}
        d = choice.choose(15.0, self.all_(slow), 64, 5)
        self.assertEqual(d.action, "return to Peter")
        self.assertIn("deferred", d.notes[-1])

    def test_support_check(self):
        d = choice.choose(15.0, self.all_(), 64, 1)
        self.assertEqual(d.action, "launch on Peter's yes")
        self.assertIn("support check", d.notes[0])
        self.assertEqual(choice.choose(15.0, self.all_(), 64, 2).action, "launch")   # 16 >= 10


if __name__ == "__main__":
    unittest.main()
