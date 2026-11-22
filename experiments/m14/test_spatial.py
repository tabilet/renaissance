"""Analytic pressure operator checks and matched dynamical controls."""
from dataclasses import replace
from math import pi

import numpy as np
import unittest

from experiments.m14.spatial import Config, VOL, eos, evolve, initial, radial_accelerations, support


class SpatialTest(unittest.TestCase):
    def test_pressure_law_matches_below_knee_and_correct_derivative(self):
        c=Config()
        d=np.geomspace(1e-2, c.rho_stiff,100)
        for a,b in zip(eos(d,c),eos(d,replace(c,stiffening=False))):
            np.testing.assert_array_equal(a,b)
        d=np.array([.1,1.,9.5,10.,11.,13.,20.,100.])
        p,cs2=eos(d,c)
        numerical=(eos(d*(1+1e-5),c)[0]-eos(d*(1-1e-5),c)[0])/(2e-5*d)
        np.testing.assert_allclose(numerical,cs2,rtol=1e-8)
        self.assertAlmostEqual(cs2[-1]*d[-1]/p[-1],c.gamma_stiff,places=13)

    def test_uniform_sphere_exact_pressure_support_operator_converges(self):
        errors=[]
        for n in (64,128,256):
            r=np.linspace(0.,1.,n+1)
            rho=.6
            dm=VOL*np.diff(r**3)*rho
            m=np.r_[0.,np.cumsum(dm)]
            dual=.5*(dm+np.r_[dm[1:],0.])
            centers=.5*(r[:-1]+r[1:])
            Pext=1.
            P=Pext+(2*pi/3)*rho**2*(1-centers**2)
            thermal,gravity,_=radial_accelerations(r,m,dual,P,np.zeros_like(P),Pext)
            middle=(r[1:]>.15)&(r[1:]<.85)
            errors.append(np.max(np.abs(thermal[middle]+gravity[middle])/np.abs(gravity[middle])))
        self.assertLess(errors[-1],3e-4)
        self.assertGreater(min(a/b for a,b in zip(errors,errors[1:])),3.)

    def test_same_initial_cloud_before_pressure_laws_differ(self):
        a=initial(Config(n_shells=96))
        b=initial(Config(n_shells=96,stiffening=False))
        for x,y in zip(a,b):
            np.testing.assert_array_equal(x,y)

    def test_fixed_mass_support_and_matched_soft_collapse(self):
        c=Config(n_shells=96)
        stiff=evolve(c)
        soft=evolve(replace(c,stiffening=False),keep_profiles=False)
        sta=stiff["summary"]
        d=sta["first_supported_candidate"]
        self.assertTrue(sta["support_candidate_confirmed"])
        self.assertFalse(soft["summary"]["support_candidate_confirmed"])
        self.assertEqual(soft["summary"]["status"],"density_limit_unresolved")
        snap=stiff["snapshots"]
        common=[r for r in snap if d["window_start"] <= r["t"] <= d["time"]]
        self.assertGreater(len(common),4)
        self.assertTrue(all(r["tracked_inner_shells"]==d["tracked_inner_shells"]
                            and r["tracked_inner_mass"]==d["tracked_inner_mass"] for r in common))
        self.assertTrue(all(r["core_shells"]>=d["tracked_inner_shells"] for r in common))
        self.assertGreaterEqual(d["accumulated_sound_crossings"],1.)
        self.assertLess(d["window_diagnostics"]["max_inner_viscous_fraction_rms"],.01)
        self.assertGreater(d["window_diagnostics"]["min_outer_infall_mach"],1.)
        self.assertLess(sta["first_supported_candidate"]["tracked_inner_mass"]/sta["total_mass"],.5)

    def test_density_cap_is_localized_even_in_last_scheduled_step(self):
        c=Config(stiffening=False,n_shells=96,t_end=.680,snapshot_count=2,density_limit=10.001)
        r=evolve(c)
        s=r["summary"]
        self.assertEqual(s["status"],"density_limit_unresolved")
        lo,hi=s["density_limit_bracket"]
        self.assertEqual(s["t_final"],lo)
        self.assertLess(lo,hi)
        self.assertLess(hi,c.t_end)
        self.assertLess(hi-lo,1e-12)
        self.assertAlmostEqual(s["highest_density"],c.density_limit,places=9)
        self.assertLessEqual(max(max(a["rho"]) for a in r["snapshots"]),c.density_limit)

    def test_final_extrema_and_short_scheduled_step(self):
        c=Config(stiffening=False,n_shells=96,t_end=.679,snapshot_count=2)
        r=evolve(c)
        self.assertEqual(r["summary"]["status"],"completed")
        self.assertEqual(r["summary"]["highest_density"],max(r["snapshots"][-1]["rho"]))
        a=evolve(replace(c,t_end=1e-14,snapshot_count=3))
        self.assertEqual(a["summary"]["status"],"completed")
        self.assertEqual(a["summary"]["t_final"],1e-14)
        self.assertEqual(len(a["snapshots"]),3)

    def test_support_withdrawn_if_fixed_mass_or_physical_force_gate_fails(self):
        r=np.linspace(0.,.5,65)
        n=len(r)-1
        rho=np.r_[np.full(16,20.),np.ones(n-16)]
        dm=VOL*np.diff(r**3)*rho
        va=np.zeros(n+1)
        va[17:]=-.2
        cs=np.ones(n)
        ones=np.ones(n)
        c=Config()
        self.assertTrue(support(r,va,dm,rho,cs,ones,-ones,np.zeros(n),c)["qualifies"])
        self.assertFalse(support(r,va,dm,rho,cs,ones,-ones,.4*ones,c)["qualifies"])
        self.assertFalse(support(r,va,dm,rho,cs,0*ones,-ones,ones,c)["qualifies"])
        reduced=rho.copy()
        reduced[15]=1.
        self.assertTrue(support(r,va,dm,reduced,cs,ones,-ones,np.zeros(n),c)["qualifies"])
        self.assertFalse(support(r,va,dm,reduced,cs,ones,-ones,np.zeros(n),c,
                                 fixed_inner_shells=16,fixed_test_edges=11)["qualifies"])

    def test_step_limit_keeps_unresolved_status(self):
        a=evolve(Config(n_shells=48,max_steps=2),keep_profiles=False)
        self.assertFalse(a["summary"]["support_candidate_confirmed"])
        self.assertEqual(a["summary"]["status"],"step_limit_unresolved")


if __name__=="__main__":
    unittest.main()
