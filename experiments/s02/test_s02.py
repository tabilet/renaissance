"""S02 classifier tests on invented tracks with known answers. No solver output."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classify as c  # noqa: E402

Q = c.C["Q_H_erg_per_g"]*c.C["Msun_g"]/c.C["yr_s"]/c.C["Lsun_erg_s"]
H0 = 0.0753


def track(n=401, t_end=1000.0, share=lambda t: 1.0, gamma=lambda t: 3.0, fuel=lambda t: 0.0,
          tkh=100.0, mdot=0.01, energy=1e-6, log_r=lambda t: 0.0):
    rows = []
    for i in range(n):
        t = t_end*i/(n-1)
        m, lint = 20.0+mdot*t, 1e5
        lh = share(t)*lint
        pc = gamma(t)*c.C["central_region_msun"]*lh/m
        h = H0*(1-fuel(t))
        rows.append({"model_number": i, "star_age": t, "star_mass": m, "log_LH": math.log10(lh) if lh > 0 else -99.0,
                     "s05_L_intrinsic_lsun": lint, "s05_L_nuclear_net_lsun": lh, "s05_dh1_nuc_rate_msun_yr": -pc/Q,
                     "s05_h1_central_msun": h, "s05_t_kh_yr": tkh, "center_h1": 0.753*(1-fuel(t)),
                     "cno": math.log10(lh)-0.1 if lh > 0 else -99.0, "pp": 4.9,
                     "log_abs_mdot": math.log10(mdot) if mdot > 0 else -99.0, "log_R": log_r(t), "s05_R_core": 1.0,
                     "s05_max_rel_E_err_Ldt": energy, "s05_run_dh1_nuc_msun": h-H0, "s05_run_dh1_mix_msun": 0.0})
    return rows


def step(t0, t1=math.inf, value=1.0):
    return lambda t: value if t0 <= t < t1 else 0.0


USED = lambda t: 0.01 if t > 0 else 0.0     # fuel counts from the first row


def ramp(t0, rate):
    return lambda t: max(0.0, (t-t0)*rate)


class Verdicts(unittest.TestCase):
    def test_sustained_onset_and_confirmation(self):
        rows = track(share=step(200), fuel=ramp(200, 2e-3/800))
        v = c.verdict(rows, 0.8, 1.0)
        self.assertEqual(v["verdict"], "sustained")
        self.assertAlmostEqual(v["onset_mass_msun"], 22.0)          # t = 200
        self.assertAlmostEqual(v["confirm_mass_msun"], 26.0)        # fuel reaches 1e-3 at t = 600
        self.assertEqual(v["qualifiers"], [])

    def test_persistence_before_fuel_needs_both(self):
        # Fuel is met at once; the window of one thermal time (100 yr) then decides.
        rows = track(share=step(200), fuel=USED)
        v = c.verdict(rows, 0.8, 1.0)
        # Rows are 2.5 yr (0.025 Msun) apart; a summed window may close one row late.
        self.assertAlmostEqual(v["confirm_mass_msun"], 23.0, delta=0.026)        # t = 300
        self.assertAlmostEqual(c.verdict(rows, 0.8, 2.0)["confirm_mass_msun"], 24.0, delta=0.026)

    def test_transient_then_none_left(self):
        rows = track(share=step(200, 250), fuel=USED)
        v = c.verdict(rows, 0.8, 1.0)
        self.assertEqual(v["verdict"], "transient")
        self.assertEqual([e["tag"] for e in v["episodes"]], ["transient"])

    def test_transient_then_sustained(self):
        rows = track(share=lambda t: 1.0 if 100 <= t < 140 or t >= 300 else 0.0, fuel=USED)
        v = c.verdict(rows, 0.8, 1.0)
        self.assertEqual([e["tag"] for e in v["episodes"]], ["transient", "sustained"])
        self.assertAlmostEqual(v["onset_mass_msun"], 23.0)

    def test_deadline_limited(self):
        rows = track(share=step(950), fuel=USED)
        self.assertEqual(c.verdict(rows, 0.8, 1.0)["verdict"], "deadline-limited")

    def test_shell_only_is_none(self):
        rows = track(share=step(200), gamma=lambda t: 0.1, fuel=ramp(200, 1e-5))
        self.assertEqual(c.verdict(rows, 0.8, 1.0)["verdict"], "none")

    def test_deuterium_like_power_is_not_sustained(self):
        # High share and central power, but fuel used stays near X_D / 2.
        rows = track(share=step(100), fuel=lambda t: min(1.5e-5, t*1e-7))
        self.assertEqual(c.verdict(rows, 0.8, 1.0)["verdict"], "deadline-limited")

    def test_missing_column_is_model_limited(self):
        rows = [{k: v for k, v in r.items() if k != "s05_dh1_nuc_rate_msun_yr"} for r in track()]
        v = c.verdict(rows, 0.8, 1.0)
        self.assertEqual(v["verdict"], "model-limited")
        self.assertEqual(v["missing_columns"], ["s05_dh1_nuc_rate_msun_yr"])

    def test_bookkeeping_failure_qualifies(self):
        rows = track(share=step(200), fuel=USED, energy=2e-3)
        self.assertEqual(c.verdict(rows, 0.8, 1.0)["qualifiers"], ["model-limited"])

    def test_sparse_sampling_qualifies(self):
        rows = track(n=11, share=step(200), fuel=USED)
        v = c.verdict(rows, 0.8, 1.0)
        self.assertEqual(v["verdict"], "sustained")
        self.assertIn("sampling-limited", v["qualifiers"])

    def test_share_threshold_and_grid(self):
        rows = track(share=lambda t: 0.85, fuel=USED)
        out = c.classify(rows)
        self.assertEqual(out["grid"]["0.9/1.0"]["verdict"], "none")
        self.assertEqual(out["grid"]["0.8/1.0"]["verdict"], "sustained")
        self.assertEqual(out["baseline"]["verdict"], "sustained")
        self.assertEqual(len(out["grid"]), 9)

    def test_gamma_counts_central_power_per_mass(self):
        ev = c.evidence(track(gamma=lambda t: 2.5))
        self.assertAlmostEqual(ev[10]["gamma"], 2.5)


class PublishedMarks(unittest.TestCase):
    def test_bracketed_crossing_is_interpolated(self):
        rows = track(share=lambda t: t/1000)                 # share 0.8 at t = 800, M = 28
        self.assertAlmostEqual(c.published(rows)["share_0.8_stays"], 28.0)

    def test_stays_skips_a_crossing_that_falls_back(self):
        rows = track(share=lambda t: 0.9 if 100 <= t < 200 or t >= 500 else 0.5)
        self.assertAlmostEqual(c.published(rows)["share_0.8_stays"], 25.0, places=1)

    def test_fuel_marks_relative_and_absolute(self):
        rows = track(fuel=ramp(0, 2e-6))                     # relative 1e-3 at t = 500
        p = c.published(rows)
        self.assertAlmostEqual(p["fuel_relative_1e-3"], 25.0, places=6)
        self.assertAlmostEqual(p["fuel_absolute_1e-3"], 20.0+0.01*1000*(0.001/0.753)/2e-3, places=6)

    def test_tkh_mark_needs_accretion(self):
        self.assertIsNone(c.published(track(mdot=0.0, tkh=10.0))["tkh_eq_tacc"])
        # t_acc = M / Mdot = 2000 + t; t_KH = 2500 falls to it at t = 500.
        self.assertAlmostEqual(c.published(track(tkh=2500.0))["tkh_eq_tacc"], 25.0)

    def test_joining_is_the_radius_turn(self):
        p = c.published(track(tkh=2500.0, log_r=lambda t: abs(t-700)/1000))
        self.assertAlmostEqual(p["joining_radius_turn"], 27.0)
        p = c.published(track(tkh=2500.0, log_r=lambda t: -t/1000))
        self.assertIsNone(p["joining_radius_turn"])


class Plan(unittest.TestCase):
    def test_baseline_is_in_the_grid(self):
        s = c.R["sensitivity"]
        self.assertIn(c.R["share_min"], s["share_min"])
        self.assertIn(c.R["thermal_times"], s["thermal_times"])

    def test_controls_have_known_answers(self):
        for k in ("A_hot_contracting", "B_accretion_luminous", "C_deuterium_transient"):
            self.assertIn("not sustained", c.PLAN["negative_controls"][k]["known_answer"])


if __name__ == "__main__":
    unittest.main()
