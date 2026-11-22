"""Analytic and matched force/feeding controls for M13."""
from dataclasses import replace
from math import acos, pi, sqrt
import unittest

import numpy as np
from scipy.integrate import solve_ivp

from experiments.m13.clock import DEFAULT_CLOCK
from experiments.m13.dynamics import (Config, ERG_UNITS, G_UNITS, INERTIA_FRAC,
    KB, PC_CM, evolve, forces, thermal_self_energies)


class DynamicsTest(unittest.TestCase):
    def test_pressureless_force_matches_uniform_free_fall(self):
        mass, R0 = 6000., 8.
        # T=0 is an analytic force test only; outside thermochemistry.
        def dust(_t, y):
            R, v = y
            e = thermal_self_energies(mass,R,v,0.,0.,0.)
            f = forces(mass,R,e,0.,0.)
            return [v,f["gravity"]/(INERTIA_FRAC*mass)]
        def half_radius(_t, y):
            return y[0]-R0/2
        half_radius.terminal = True
        half_radius.direction = -1
        tff = pi/2*sqrt(R0**3/(2*G_UNITS*mass))
        ans = solve_ivp(dust,(0.,tff),[R0,0.],events=half_radius,rtol=2e-11,atol=1e-12)
        x=.5
        exact_t=2*tff/pi*(acos(sqrt(x))+sqrt(x*(1-x)))
        self.assertAlmostEqual(ans.t_events[0][0]/exact_t,1.,places=9)
        for R,v in ans.y.T:
            self.assertAlmostEqual(v*v/(2*G_UNITS*mass)+1/R0,1/R,places=9)

    def test_conserved_gas_energy_without_external_terms_or_cooling(self):
        c = Config(duration_myr=3.,cooling=False,
                   sigma_turb_kms=.3,rotation_edge_kms=1.,radial_velocity_kms=-.8)
        r = evolve(c)
        self.assertEqual(r["summary"]["status"],"completed")
        self.assertLess(r["summary"]["max_energy_relative_residual"],1e-7)
        first,last = r["history"][0],r["history"][-1]
        self.assertEqual(first["mass_msun"],last["mass_msun"])
        for key in ("T_K","K_rot_erg","K_turb_erg"):
            self.assertAlmostEqual(last[key]*last["radius_pc"]**2/
                                   (first[key]*first["radius_pc"]**2),1.,places=8)

    def test_exact_release_from_external_force_balance(self):
        c = Config(mass_msun=2800.,radius_pc=6.,T_initial_K=210.,radial_velocity_kms=0.,
                   duration_myr=4.,cooling=False)
        m,R=c.mass_msun,c.radius_pc
        en=thermal_self_energies(m,R,0.,c.T_initial_K,0.,0.)
        f=forces(m,R,en,0.,0.)
        outward=f["support"]+f["gravity"]
        self.assertGreater(outward,0.)
        p=outward/(4*pi*R**2)*ERG_UNITS/(PC_CM**3*KB)
        w=sqrt(outward/(INERTIA_FRAC*m*R))
        for external in (dict(external_pressure_over_kB_K_cm3=p),dict(host_omega_myr_inv=w)):
            xr=replace(c,**external)
            kept=evolve(xr)
            released=evolve(replace(xr,release_myr=2.))
            self.assertAlmostEqual(kept["history"][-1]["radius_pc"],R,places=9)
            at=[s for s in released["history"] if s["t_myr"]==2.]
            self.assertEqual(len(at),1)
            self.assertFalse(at[0]["external_active"])
            self.assertAlmostEqual(at[0]["radius_pc"],R,places=9)
            self.assertGreater(released["history"][-1]["radius_pc"],R)
            self.assertGreater(at[0]["gas_binding_ratio"],1.)
            self.assertLess(released["summary"]["max_energy_relative_residual"],1e-7)

    def test_accretion_mass_and_energy_with_matched_cut(self):
        c=Config(duration_myr=4.,cooling=False,sigma_turb_kms=.3,rotation_edge_kms=1.,
                 accretion_msun_per_myr=400.,incoming_T_K=160.,incoming_radial_kms=-1.,
                 supply_stop_myr=2.)
        cut=evolve(c)
        full=evolve(replace(c,supply_stop_myr=None))
        edge=[q for q in cut["history"] if q["t_myr"]==2.]
        self.assertEqual(len(edge),1)
        self.assertEqual(edge[0]["supply_msun_per_myr"],0.)
        self.assertAlmostEqual(edge[0]["mass_msun"],c.mass_msun+800.,places=7)
        self.assertAlmostEqual(cut["summary"]["final_mass_msun"],c.mass_msun+800.,places=7)
        self.assertAlmostEqual(full["summary"]["final_mass_msun"],c.mass_msun+1600.,places=7)
        for key in ("radius_pc","radial_velocity_kms", "gas_binding_ratio"):
            # Arrays have an exact common state at t=2 even though only
            # the cut branch starts recording the zero-inflow phase there.
            if key in edge[0]:
                same=[r for r in full["history"] if r["t_myr"]==2.][0]
                self.assertAlmostEqual(same[key],edge[0][key],places=8)
        self.assertLess(max(cut["summary"]["max_energy_relative_residual"],
                            full["summary"]["max_energy_relative_residual"]),1e-7)

    def test_cosmological_epoch_and_cmb(self):
        c=Config(duration_myr=10.,z_start=40.,z_floor=39.)
        a=evolve(c)
        zf=a["history"][-1]["z"]
        self.assertEqual(a["summary"]["status"],"evaluation_epoch")
        self.assertAlmostEqual(zf,39.,places=9)
        self.assertAlmostEqual(a["summary"]["elapsed_myr"],DEFAULT_CLOCK.elapsed_myr(40.,39.),places=9)
        self.assertLess(a["history"][-1]["Tcmb_K"],a["history"][0]["Tcmb_K"])
        fixed=evolve(replace(c,fixed_cmb=True))
        self.assertEqual(fixed["history"][0]["Tcmb_K"],fixed["history"][-1]["Tcmb_K"])

    def test_no_stellar_uv_and_domain_exit(self):
        # Strong confinement rapidly exceeds the M12 density domain.
        a=evolve(Config(external_pressure_over_kB_K_cm3=3e4,release_myr=5.))
        self.assertEqual(a["summary"]["status"],"model_domain_exit")
        self.assertEqual(a["summary"]["reason"],"density_upper_boundary")
        self.assertAlmostEqual(a["history"][-1]["n_H_cm3"],1e4,places=6)
        self.assertTrue(np.all(np.diff([s["t_myr"] for s in a["history"]])>0))
        stopped=evolve(Config(residence_myr=.2))
        self.assertEqual(stopped["summary"]["status"],"residence_elapsed")
        self.assertEqual(stopped["summary"]["elapsed_myr"],.2)


if __name__=="__main__":
    unittest.main()
