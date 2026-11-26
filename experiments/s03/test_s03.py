"""S03 comparison tests on invented tracks and summaries with known answers. No solver output."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent/"s02"))
import compare as c  # noqa: E402
from test_s02 import track, step, USED  # noqa: E402


def history(bursty, n=4001, t_end=4000.0, offset=0.0):
    return [{"star_age": t, "star_mass": 1.0+c.planned(t, bursty)+(offset if t > 2000 else 0.0)}
            for t in (t_end*i/(n-1) for i in range(n))]


def summary(onset, verdict="sustained", qualified=True, reaches=True, marks=None, grid=None):
    marks = marks or {"share_0.8_stays": onset, "share_nuc_1.0": onset+0.4, "fuel_relative_1e-3": onset+0.4,
                      "fuel_absolute_1e-3": onset+1.5, "cno_over_pp": onset-1.2, "tkh_eq_tacc": 8.0,
                      "joining_radius_turn": 59.0}
    grid = grid or {"0.8/1.0": {"onset_mass_msun": onset}}
    return {"onset_mass_msun": onset if verdict == "sustained" else None, "onset_age_yr": onset/c.MEAN,
            "verdict": verdict, "qualified": qualified, "reaches_stop": reaches,
            "published_marks_msun": marks, "grid": grid}


def family(q0=42.5, b0=42.6, **variants):
    s = {"q0": summary(q0), "q_mesh": summary(q0+0.01), "q_dt": summary(q0-0.01),
         "b0": summary(b0), "b_mesh": summary(b0+0.02), "b_dt": summary(b0-0.02)}
    s.update(variants)
    return s


class Matching(unittest.TestCase):
    def test_planned_histories_agree_at_period_ends(self):
        for k in range(1, 40):
            self.assertAlmostEqual(c.planned(1000.0*k, True), c.planned(1000.0*k, False), places=10)
        self.assertAlmostEqual(c.planned(250.0, True)-c.planned(250.0, False), (3.675e-3-1.1025e-3)*250, places=10)

    def test_matching_passes_and_fails(self):
        for bursty in (False, True):
            self.assertTrue(c.matching(history(bursty), bursty)["pass"])
            self.assertFalse(c.matching(history(bursty, offset=1e-5), bursty)["pass"])
        self.assertFalse(c.matching(history(True), False)["pass"])      # a bursty track is not the smooth plan


class Decide(unittest.TestCase):
    def test_small_difference_is_null(self):
        d = c.decide(family())
        self.assertEqual(d["verdict"], "null")
        self.assertAlmostEqual(d["delta_msun"], 0.1)
        self.assertAlmostEqual(d["U_msun"], 0.2*42.5)                   # 3 n = 0.06 is smaller
        self.assertAlmostEqual(d["n_msun"], 0.02)
        self.assertEqual(d["qualifiers"], [])

    def test_large_difference_counts(self):
        self.assertEqual(c.decide(family(b0=55.0))["verdict"], "difference")
        self.assertEqual(c.decide(family(b0=30.0))["verdict"], "difference")

    def test_numerical_term_can_set_U(self):
        d = c.decide(family(b0=50.0, b_mesh=summary(54.0)))
        self.assertAlmostEqual(d["U_msun"], 12.0)
        self.assertEqual(d["verdict"], "null")                          # 7.5 below 3 n = 12

    def test_definitional_spread_excludes_contraction_marks(self):
        d = c.decide(family())
        self.assertAlmostEqual(d["D"]["low_msun"], 42.5-1.2)
        self.assertAlmostEqual(d["D"]["high_msun"], 42.5+1.5)
        self.assertAlmostEqual(d["D"]["fraction"], 2.7/42.5)
        self.assertAlmostEqual(d["D_plan"]["low_msun"], 8.0)
        self.assertAlmostEqual(d["D_plan"]["high_msun"], 59.0)

    def test_difference_needs_both_U_and_D(self):
        # A spread wider than U: a difference above U but inside D is a null.
        wide = summary(42.5, marks={"share_0.8_stays": 20.0, "cno_over_pp": 70.0})
        self.assertEqual(c.decide(family(b0=55.0, q0=42.5) | {"q0": wide})["verdict"], "null")

    def test_bursty_not_sustained(self):
        d = c.decide(family() | {"b0": summary(0, verdict="deadline-limited")})
        self.assertEqual(d["verdict"], "classifier_differs")
        self.assertEqual(d["b0"], "deadline-limited")

    def test_unqualified_pair_gives_no_verdict(self):
        self.assertEqual(c.decide(family() | {"b0": summary(42.6, qualified=False)})["verdict"], "unqualified")

    def test_missing_variant_is_a_qualifier(self):
        d = c.decide(family() | {"b_dt": summary(42.6, reaches=False)})
        self.assertEqual(d["qualifiers"], ["bursty numerical shift not measured: b_dt"])
        self.assertNotIn("b_dt", d["shifts_msun"])


class Summaries(unittest.TestCase):
    def test_summary_uses_the_s02_onset(self):
        rows = track(share=step(200), fuel=USED, mdot=c.MEAN)
        s = c.summarize(rows, False)
        self.assertEqual(s["verdict"], "sustained")
        self.assertAlmostEqual(s["onset_mass_msun"], 20.0+c.MEAN*200)
        self.assertAlmostEqual(s["onset_age_yr"], 200.0)
        self.assertTrue(s["matching"]["pass"])

    def test_interpolation_in_age(self):
        rows = [{"star_age": 0.0, "x": 1.0}, {"star_age": 10.0, "x": 3.0}]
        self.assertAlmostEqual(c.at_age(rows, 5.0, "x"), 2.0)
        self.assertIsNone(c.at_age(rows, 11.0, "x"))

    def test_bloating_reads_each_burst(self):
        rows = [{"star_age": t, "star_mass": 1.0+c.planned(t, True), "log_R": 1.0+(0.3 if t % 1000 < 250 and t % 1000 > 0 else 0.0)}
                for t in range(0, 3001, 10)]
        b = c.bloating(rows, 3000)
        self.assertEqual([p["period"] for p in b], [0, 1, 2])
        self.assertAlmostEqual(b[1]["R_burst_max_rsun"]/b[1]["R_start_rsun"], 10**0.3)


class Plan(unittest.TestCase):
    def test_burst_history_has_the_smooth_mean(self):
        mean = (c.B["burst_mdot_msun_yr"]*c.B["burst_duration_yr"]
                + c.B["quiet_mdot_msun_yr"]*(c.B["period_yr"]-c.B["burst_duration_yr"]))/c.B["period_yr"]
        self.assertAlmostEqual(mean, c.MEAN, places=12)

    def test_no_burst_above_the_cited_bloating_rate(self):
        self.assertLess(c.B["burst_mdot_msun_yr"], 4e-3)

    def test_burst_history_is_s06_trial2(self):
        import json
        t2 = json.loads((HERE.parent/"s06"/"plan-trial2.json").read_text(encoding="utf-8"))
        for k in ("mean_mdot_msun_yr", "burst_mdot_msun_yr", "quiet_mdot_msun_yr", "period_yr", "burst_duration_yr"):
            self.assertEqual(c.B[k], t2[k])


if __name__ == "__main__":
    unittest.main()
