"""Test force release, dwell, unresolved outcomes, and gas-only criteria."""

import json
import unittest

from experiments.m13.clock import age_myr
from experiments.m13.diagnostics import assess


def state(t, **overrides):
    return {"t_myr": t, "radius_pc": 5., "radial_velocity_kms": -.1, "mass_msun": 1800.,
            "n_H_cm3": 300., "T_K": 250., "x_H2":1e-3, "E_self_erg": -1e42, "t_ff_myr": 2.,
            "external_active": False, "supply_msun_per_myr": 0.,
            "cosmic_age_myr": age_myr(20)+t, **overrides}


def solution(rows, stop="completed"):
    return {"history": rows, "summary":{"status":stop}}


class RetentionTests(unittest.TestCase):
    def test_pre_release_residence_does_not_qualify(self):
        out=assess(solution([state(0,external_active=True),
                             state(.5,supply_msun_per_myr=5.),state(1.),state(1.25),state(1.75)]))
        self.assertEqual(out["first_cold_myr"],0.)
        self.assertEqual(out["unforced_window_from_myr"],1.)
        self.assertEqual(out["label"],"persistent_contracting_core")
        self.assertAlmostEqual(out["cold_bound_contracting_exposure"]["at_end_contiguous_exposure_ff"],.375)
        self.assertEqual(out["cold_bound_contracting_exposure"]["sensitivity_at_endpoint"],
                         {"0.25":True,"0.5":False,"1.0":False})
        clk=out["event_cosmic_clock"]["persisted_through_endpoint"]
        self.assertAlmostEqual(clk["elapsed_myr"],1.5)
        self.assertAlmostEqual(clk["cosmic_age_myr"],age_myr(20)+1.5)
        self.assertLess(clk["redshift"],20)
        json.dumps(out,allow_nan=False)

    def test_strict_energy_and_radial_contraction_separate(self):
        zero=assess(solution([state(0,E_self_erg=0),state(2,E_self_erg=0)]))
        self.assertFalse(zero["at_end_gas_bound"])
        self.assertIsNone(zero["first_gas_bound_myr"])
        no_contract=assess(solution([state(0,radial_velocity_kms=0.),state(2,radial_velocity_kms=0.)]))
        self.assertEqual(no_contract["label"],"unresolved_by_deadline")
        self.assertTrue(no_contract["cold_bound_exposure"]["sensitivity_at_endpoint"]["0.5"])
        self.assertFalse(no_contract["cold_bound_contracting_exposure"]["sensitivity_at_endpoint"]["0.25"])

    def test_integrate_inverse_t_ff_not_elapsed_over_endpoint_t_ff(self):
        o=assess(solution([state(0,t_ff_myr=2.),state(1,t_ff_myr=1.)]))
        window=o["cold_bound_contracting_exposure"]["unforced_windows"][0]
        self.assertAlmostEqual(window["accumulated_local_t_ff"],.75)
        x=window["threshold_crossing_myr"]["0.25"]
        self.assertAlmostEqual(.5*x+.25*x*x,.25)

    def test_transient_and_stop_categories(self):
        rows=[state(0),state(1),state(2,T_K=1000.)]
        o=assess(solution(rows,"residence_elapsed"))
        self.assertEqual(o["stop_category"],"residence_deadline")
        self.assertEqual(o["label"],"unresolved_by_deadline")
        self.assertTrue(o["cold_bound_contracting_exposure"]["reached_before_endpoint"]["0.25"])
        self.assertFalse(o["cold_bound_contracting_exposure"]["sensitivity_at_endpoint"]["0.25"])
        self.assertEqual(assess(solution(rows,"model_domain_exit"))["label"],"unresolved_model_limit")
        ext=assess(solution([state(0,external_active=True),state(2,external_active=True)],"evaluation_epoch"))
        self.assertEqual(ext["stop_category"],"redshift_deadline")
        self.assertEqual(ext["label"],"unresolved_no_unforced_window")

    def test_require_strong_unforced_dispersal_and_due_status(self):
        first=state(0,radius_pc=5.,radial_velocity_kms=.1,E_self_erg=1e40)
        modest=state(2,radius_pc=8.,radial_velocity_kms=.1,E_self_erg=1e40)
        wide=state(4,radius_pc=11.,radial_velocity_kms=.1,E_self_erg=1e40)
        self.assertEqual(assess(solution([first,modest]))["label"],"unresolved_by_deadline")
        self.assertEqual(assess(solution([first,modest,wide]))["label"],"dispersing")
        self.assertEqual(assess(solution([first,modest,wide],"model_domain_exit"))["label"],
                         "unresolved_model_limit")
        no_known=assess(solution([first,{**wide,"radius_pc":None}]))
        self.assertEqual(no_known["label"],"indeterminate_history")

    def test_duplicate_phase_stamp_not_a_physical_gap(self):
        h=[state(0),state(.3),state(.3),state(.6)]
        r=assess(solution(h))
        self.assertEqual(r["label"],"persistent_contracting_core")
        self.assertAlmostEqual(r["cold_bound_contracting_exposure"]["at_end_contiguous_exposure_ff"],.3)


    def test_interrupted_duplicate_cannot_revive_persistence(self):
        for interruption in (state(1., external_active=True), state(1., radius_pc=None)):
            r=assess(solution([state(0.),state(1.),interruption,state(1.)]))
            self.assertEqual(r["label"],"unresolved_no_unforced_window")
            exp=r["cold_bound_contracting_exposure"]
            self.assertEqual(exp["at_end_contiguous_exposure_ff"],0.)
            self.assertTrue(exp["reached_before_endpoint"]["0.25"])

    def test_same_time_radius_jump_is_not_dispersal(self):
        def outward(t,r):
            return state(t,radius_pc=r,radial_velocity_kms=1.,E_self_erg=1e40)
        self.assertIsNone(assess(solution([outward(0.,5.),outward(0.,11.)]))["dispersal_control"])
        followup=assess(solution([outward(0.,5.),outward(0.,11.),outward(.5,11.1)]))
        self.assertEqual(followup["dispersal_control"]["first_measured_myr"],.5)


if __name__ == "__main__":
    unittest.main()
