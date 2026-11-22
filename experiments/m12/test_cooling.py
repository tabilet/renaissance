"""Analytic limits and reference checks for reduced M12 thermochemistry."""
from dataclasses import replace
import unittest

from experiments.m02.onezone import CV_H, MYR, integrate
from experiments.m12.cooling import (Config, TCMB0, hd_diagnostic, evolve,
                                     reaction_coefficients, shielding, state_rates)


class CoolingTest(unittest.TestCase):
    def test_m02_overlap_when_new_physics_disabled(self):
        a = evolve(Config(cmb=False, mutual_neutralization=False))["summary"]
        b = integrate(2., True, 1000, hold_myr=6.)
        for key in ("T_K", "x_H2", "x_e"):
            self.assertAlmostEqual(a[key]/b[key], 1., places=6)

    def test_adiabatic_and_analytic_case_b_decay(self):
        c = Config(cooling=False, n_end_cm3=30.)
        a = evolve(c)["summary"]
        self.assertTrue(a["valid"])
        self.assertAlmostEqual(a["T_K"]/(c.T_initial_K*10**(2/3)), 1., places=8)
        self.assertLess(a["energy_relative_residual"], 1e-10)
        b = replace(c, n_end_cm3=c.n_start_cm3, mutual_neutralization=False)
        e = evolve(b)["summary"]
        alpha = reaction_coefficients(b.T_initial_K)["recombine"]
        xe = b.xe_initial/(1.+alpha*b.n_start_cm3*b.xe_initial*MYR*(b.ramp_myr+b.hold_myr))
        self.assertAlmostEqual(e["x_e"]/xe, 1., places=7)

    def test_exact_thermal_jump_ledger(self):
        c = Config(cooling=False, n_end_cm3=3., shock_delta_T_K=250., shock_at_myr=1.2)
        d = evolve(c)
        a,b = [q for q in d["history"] if q["t_myr"] == 1.2]
        self.assertEqual((a["phase"], b["phase"]), ("pre_shock", "post_shock"))
        self.assertEqual(b["T_K"]-a["T_K"], 250.)
        self.assertEqual(d["summary"]["shock_erg_per_H"], CV_H*250.)
        self.assertLess(d["summary"]["energy_relative_residual"], 1e-12)

    def test_cmb_balance_and_no_artificial_floor(self):
        c = Config(z=55.)
        tb = TCMB0*(1+c.z)
        for dT in (-40.,0.,40.):
            rates = state_rates(c, tb+dT, .001, 5e-4, 300., 0.)
            net = rates["H2_net_erg_s_per_H"]+rates["Compton_net_erg_s_per_H"]
            if dT == 0.:
                self.assertEqual(net, 0.)
            else:
                self.assertGreater(net*dT, 0.)
        d = evolve(replace(c, T_initial_K=tb-10., n_start_cm3=300., n_end_cm3=300.,
                           hold_myr=1., xH2_initial=5e-4))
        self.assertGreater(d["summary"]["T_K"], tb-10.)
        self.assertLess(d["summary"]["T_K"], tb)
        self.assertLess(d["summary"]["radiated_erg_per_H"], 0.)
        self.assertLess(d["summary"]["energy_relative_residual"], 1e-8)

    def test_detachment_and_LW_shielding_are_separate(self):
        c = Config(k_LW_thin_s=1e-11,k_Hminus_detach_s=1e-8)
        rate = state_rates(c, 550., 2e-4, .0005, 300., 0.)
        s = state_rates(replace(c, shield_length_pc=1.), 550., 2e-4, .0005, 300., 0.)
        no_detach = state_rates(replace(c, k_Hminus_detach_s=0), 550., 2e-4, .0005, 300., 0.)
        self.assertEqual(shielding(0.,550.), 1.)
        self.assertGreater(rate["H2_photodestruction_per_s"], s["H2_photodestruction_per_s"])
        self.assertEqual(rate["H2_formation_per_s"], s["H2_formation_per_s"])
        self.assertGreater(no_detach["H2_formation_per_s"], rate["H2_formation_per_s"])
        self.assertEqual(no_detach["H2_photodestruction_per_s"], rate["H2_photodestruction_per_s"])

    def test_time_to_proxy_and_separate_exit(self):
        a = evolve(Config())["summary"]
        b = evolve(Config(hold_myr=0.))["summary"]
        c = evolve(Config(cooling=False))["summary"]
        self.assertTrue(a["valid"] and b["valid"])
        self.assertGreater(a["cold_cross_myr"], 2.)
        self.assertIsNone(b["cold_cross_myr"])
        self.assertEqual(c["status"], "model_domain_exit")
        self.assertAlmostEqual(c["T_K"], 4000.)

    def test_hd_qualifies_only_as_a_static_regime_check(self):
        self.assertFalse(hd_diagnostic(150.,300.,5e-4,28.,prepared_ionized_history=False)["applicable"])
        self.assertFalse(hd_diagnostic(90.,300.,5e-4,28.,prepared_ionized_history=True)["applicable"])
        self.assertFalse(hd_diagnostic(150.,300.,5e-4,57.,prepared_ionized_history=True)["applicable"])
        a = hd_diagnostic(150.,300.,5e-4,28.,prepared_ionized_history=True)
        self.assertTrue(a["applicable"])
        self.assertGreater(a["HD_over_H2_power"], 1.)


if __name__ == "__main__":
    unittest.main()
