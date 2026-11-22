"""Numerical and energy-convention fixtures for M14, not stellar evidence."""

from dataclasses import replace
import json
import unittest

from scipy.constants import electron_volt

from experiments.m14.thermo import (
    CIE_RHO0, E_DISS_ERG, LINE_RHO0, MASS_PER_H, Config, DISS_K,
    _eq_match_temperature, _radiation, chemical_rates, equilibrium_H2,
    forward_coefficient, partition, run, slab_escape, thermal_energy_over_kb,
)


class HighDensityThermo(unittest.TestCase):
    def test_primary_forward_rate_and_detailed_balance(self):
        self.assertAlmostEqual(forward_coefficient(1000.)/1e-32,1.6994231781,places=9)
        for n,T in ((1e8,1000.),(1e14,1800.),(1e18,3000.)):
            x=equilibrium_H2(n,T)
            self.assertGreater(x,0.)
            self.assertLess(x,.5)
            form,diss=chemical_rates(n,T,x)
            self.assertAlmostEqual(form/diss,1.,places=8)

    def test_molecular_binding_and_energy_preserving_handoff(self):
        self.assertAlmostEqual(E_DISS_ERG/electron_volt/1e7,4.48,places=12)
        n,T=2e14,1820.
        x=equilibrium_H2(n,T)+.001
        before=thermal_energy_over_kb(T,x)-DISS_K*x
        later_T=_eq_match_temperature(n,T,x)
        later_x=equilibrium_H2(n,later_T)
        after=thermal_energy_over_kb(later_T,later_x)-DISS_K*later_x
        self.assertAlmostEqual(before,after,places=7)
        self.assertGreater(partition(1800.)[2],0.)

    def test_line_and_continuum_proxies_are_bounded(self):
        c=Config()
        self.assertEqual(slab_escape(0.),1.)
        self.assertAlmostEqual(slab_escape(1e8),1e-8,places=14)
        lower=_radiation(c,.5*LINE_RHO0,1200.,.45)
        upper=_radiation(c,100*LINE_RHO0,1200.,.45)
        self.assertEqual(lower[3],1.)
        self.assertAlmostEqual(upper[3],100**(-.45),places=12)
        thick=_radiation(c,5*CIE_RHO0,2200.,.46)
        self.assertGreater(thick[5],1.)
        self.assertLess(thick[6],.02)
        low_molecules=_radiation(c,CIE_RHO0,2200.,.1)
        self.assertEqual(low_molecules[1],0.)
        self.assertGreater(low_molecules[-1],0.)

    def test_dust_free_atomic_adiabat(self):
        c=Config(n_start_cm3=1e8,n_end_cm3=2e8,T_initial_K=500.,xH2_initial=0.,
                 line_cooling=False,cie_cooling=False,rate_multiplier=0.,samples=41)
        out=run(c)
        self.assertEqual(out["summary"]["status"],"reached_requested_density")
        t=out["history"][-1]
        self.assertAlmostEqual(t["T_K"]/(500.*2**(2/3)),1.,places=9)
        self.assertAlmostEqual(t["gamma_eff"],5/3,delta=2e-7)
        self.assertAlmostEqual(t["path_gamma_rhs"],5/3,places=12)
        self.assertEqual(t["chemical_to_thermal_net_erg_per_H"],0.)
        self.assertLess(out["summary"]["max_thermal_energy_ledger_relative_residual"],1e-9)

    def test_bounded_kinetic_equilibrium_and_successful_ledger(self):
        out=run(Config(samples=101))
        ans=out["summary"]
        self.assertTrue(ans["density_prescribed"])
        self.assertFalse(ans["hydrostatic_seed_evaluated"])
        self.assertEqual(ans["status"],"reached_requested_density")
        first,last=out["history"][0],out["history"][-1]
        self.assertEqual((first["chemistry_closure"],last["chemistry_closure"]),
                         ("kinetic","equilibrium"))
        self.assertGreater(last["x_H2"],.2)
        self.assertLess(last["latent_net_erg_per_H_dlnn"],0.)
        self.assertLess(ans["max_thermal_energy_ledger_relative_residual"],1e-7)
        self.assertLess(abs(ans["equilibrium_handoff"]["total_energy_jump_erg_per_H"]),1e-24)
        self.assertGreater(ans["equilibrium_handoff"]["kinetic_chemical_relaxation_per_log_density"],999.)
        json.dumps(out,allow_nan=False)

    def test_domain_limits_are_distinct_from_seed(self):
        runhot=run(Config(n_end_cm3=1e12,T_initial_K=2000.,xH2_initial=0.,
                          rate_multiplier=0.,line_cooling=False,cie_cooling=False,samples=21))
        self.assertEqual(runhot["summary"]["status"],"domain_exit")
        self.assertEqual(runhot["summary"]["reason"],"temperature_above_neutral_rate_domain")
        self.assertAlmostEqual(runhot["summary"]["T_final_K"],6000.)
        with self.assertRaises(ValueError):
            run(replace(Config(),n_end_cm3=1e22))


if __name__ == "__main__":
    unittest.main()
