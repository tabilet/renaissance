"""Tests of M12 output scoring independent from the ODE solver."""

import unittest

from experiments.m12.run import classify, convergence, downward_threshold


def row(t, temp, density=300., x=.001):
    return {"t_myr": t, "T_K": temp, "n_H_cm3": density, "x_H2": x, "x_e": 1e-4}


class ColdProxy(unittest.TestCase):
    def test_proxy_intersection_of_conditions(self):
        h = [row(0, 600, density=200., x=0.),
             row(1, 400, density=250., x=.000125)]
        tags = classify(h)
        self.assertEqual(tags["classification"], "cold_at_residence_end")
        self.assertAlmostEqual(tags["first_cross_myr"], .8)
        self.assertAlmostEqual(tags["total_cold_time_myr"], .2)

    def test_shock_pre_post_sample_preserves_transient(self):
        h = [row(0, 600), row(1, 400), row(2, 300), row(2, 700), row(3, 550)]
        tags = classify(h)
        self.assertEqual(tags["classification"], "transient_cold")
        self.assertEqual(tags["first_cross_myr"], .5)
        self.assertEqual(tags["cold_intervals_myr"], [[.5, 2.]])
        self.assertEqual(downward_threshold(h, 500), .5)

    def test_zero_dwell_at_boundary_is_detectable(self):
        tags = classify([row(1, 500., density=100., x=.0001)])
        self.assertEqual(tags["classification"], "cold_at_residence_end")
        self.assertEqual(tags["total_cold_time_myr"], 0.)

    def test_indeterminate_never_maps_to_no_cold_state(self):
        h = [row(0, 600), row(1, 400)]
        self.assertEqual(classify(h, usable=False)["classification"], "indeterminate")
        self.assertEqual(classify([row(0, 700), row(1, 550)])["classification"], "no_cold_state")

    def test_solver_resolution_comparison_both_state_and_first_passage(self):
        a, b = [row(0, 600), row(1, 400)], [row(0, 600), row(1, 350)]
        result = convergence({"thermal_tag": classify(a), "final": a[-1]},
                             {"thermal_tag": classify(b), "final": b[-1]})
        self.assertTrue(result["same_classification"])
        self.assertAlmostEqual(result["absolute_first_cross_change_myr"], .1)
        self.assertAlmostEqual(result["final_relative_changes"]["T_K"], .125)


if __name__ == "__main__":
    unittest.main()
