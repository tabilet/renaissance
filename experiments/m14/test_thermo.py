"""Numerical and energy-convention fixtures for M14, not stellar evidence."""

from dataclasses import replace
import json
import unittest
from unittest.mock import patch

from experiments.m14 import thermo

from scipy.constants import electron_volt

from experiments.m14.thermo import (
    CIE_RHO0, E_DISS_ERG, LINE_RHO0, MASS_PER_H, Config, DISS_K,
    _cie_margin, _eq_match_temperature, _radiation, _saha_fractions,
    chemical_rates, equilibrium_H2, equilibrium_constant, forward_coefficient,
    partition, run, slab_escape, thermal_energy_over_kb,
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

    def test_molecular_limit_preserves_nonnegative_saha_atoms_and_balance(self):
        for T,n in ((300.01,1e14),(400.,1e18),(500.,1e18)):
            _,_,atom,x=_saha_fractions(n,T)
            self.assertGreater(atom,0.)
            self.assertGreaterEqual(x,0.)
            self.assertLessEqual(x,.5)
            self.assertAlmostEqual(atom+2*x,1.,places=14)
            form,diss=chemical_rates(n,T,x,atomic_fraction=atom)
            self.assertGreater(diss,0.)
            self.assertAlmostEqual(form/diss,1.,places=12)

    def test_CIE_gate_stops_at_continuous_composition_boundary(self):
        T=3200.
        n=.2/equilibrium_constant(T)
        c=Config(n_start_cm3=n,n_end_cm3=1.1*n,T_initial_K=T,xH2_initial=.25001,
                 collapse_time_ff=.1,continuum_trapping=False,rate_multiplier=1e-6,samples=21)
        self.assertAlmostEqual(_cie_margin(c,n,T,.25+1e-8),2e-8)
        self.assertAlmostEqual(_cie_margin(c,n,T,.25-1e-8),-2e-8)
        self.assertEqual(_cie_margin(c,n,T,.25),0.)
        result=run(c)
        self.assertEqual(result["summary"]["reason"],"CIE_composition_uncalibrated_and_may_matter")
        self.assertGreater(result["summary"]["n_end_reached_cm3"],n)
        self.assertAlmostEqual(result["history"][-1]["x_H2"],.25,places=10)

    def test_invalid_CIE_handoff_returns_last_valid_unmatched_state(self):
        T=3200.
        n=.99/equilibrium_constant(T)
        c=Config(n_start_cm3=n,n_end_cm3=1.2*n,T_initial_K=T,xH2_initial=.25001,
                 collapse_time_ff=.1,continuum_trapping=False,samples=17)
        out=run(c)
        self.assertEqual(out["summary"]["status"],"domain_exit")
        self.assertEqual(out["summary"]["reason"],"equilibrium_handoff_enters_uncalibrated_CIE_composition")
        self.assertIsNone(out["summary"]["equilibrium_handoff"])
        self.assertEqual(len(out["history"]),1)
        self.assertEqual(out["history"][0]["x_H2"],c.xH2_initial)
        self.assertEqual(out["summary"]["elapsed_yr"],0.)
        invalid=run(replace(c,xH2_initial=.249))
        self.assertEqual(invalid["summary"]["reason"],"CIE_composition_uncalibrated_and_may_matter")
        self.assertEqual(len(invalid["history"]),1)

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

    def test_dense_output_undershoot_below_zero_is_clamped_like_overshoot(self):
        real=thermo.solve_ivp
        def undershooting(*args,**kwargs):
            ans=real(*args,**kwargs)
            sol=ans.sol
            def shifted(t):
                values=sol(t)
                values[1]-=1e-13  # well inside the 2e-11 solver tolerance
                return values
            ans.sol=shifted
            return ans
        c=Config(xH2_initial=0.,samples=21)
        with patch.object(thermo,"solve_ivp",undershooting):
            out=run(c)
        self.assertEqual(out["history"][0]["x_H2"],0.)
        self.assertTrue(all(0.<=r["x_H2"]<=.5 for r in out["history"]))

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
