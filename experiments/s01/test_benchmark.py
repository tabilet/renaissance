import json
from pathlib import Path
import unittest

from experiments.s01 import benchmark

PLAN=json.loads((Path(__file__).parent/"benchmark-plan.json").read_text())


def fixture():
    cases={}
    for name, factor in (("fiducial",1.),("quarter_fiducial",.25)):
        rate=PLAN["fiducial_rate_msun_per_yr"]*factor
        cases[name]=dict(mdot_msun_per_yr=rate,role=name,anchors=[
            dict(mass_msun=m,radius_rsun=benchmark.scaling(m,rate,PLAN["early_radius_scaling"]),
                 L_intrinsic_lsun=None if m<1 else m**5,
                 radius_uncertainty_dex=.01,L_intrinsic_uncertainty_dex=.02)
            for m in PLAN["early_checkpoint_mass_msun"]])
    return {"cases":cases}


class BenchmarkTests(unittest.TestCase):
    def test_external_scaling_no_fit(self):
        law=PLAN["early_radius_scaling"]
        rate=PLAN["fiducial_rate_msun_per_yr"]
        self.assertAlmostEqual(benchmark.scaling(1.,.001,law),26.)
        self.assertAlmostEqual(benchmark.scaling(2.,rate/4,law)/
                               benchmark.scaling(2.,rate,law),4**(-.41))

    def test_mass_clock_and_intrinsic_luminosity_only(self):
        a=benchmark.clocks(1.,.001,10.,100.,.01)
        self.assertEqual(a["elapsed_from_declared_seed_yr"],990.)
        self.assertEqual(a["accretion_time_M_over_Mdot_yr"],1000.)
        self.assertAlmostEqual(a["tKH_over_tacc"],a["GM_Mdot_over_R_lsun"]/100.,places=12)
        self.assertIsNone(benchmark.clocks(.3,.001,10.,None,.01)["tKH_yr"])

    def test_missing_and_wrong_data_fail(self):
        ref=fixture()
        ref["cases"]["fiducial"]["anchors"].pop()
        with self.assertRaisesRegex(ValueError,"missing pre-registered"):
            benchmark.assess(PLAN,ref)
        ref=fixture()
        ref["cases"]["quarter_fiducial"]["mdot_msun_per_yr"]*=2
        with self.assertRaisesRegex(ValueError,"rate disagrees"):
            benchmark.assess(PLAN,ref)

    def test_overprecise_claim_blocked_by_source_uncertainty(self):
        ref=fixture()
        ref["cases"]["fiducial"]["anchors"][0]["radius_uncertainty_dex"]=.08
        with self.assertRaisesRegex(ValueError,"uncertainty exceeds"):
            benchmark.assess(PLAN,ref)

    def test_holdout_transition_is_separate_and_gate_not_promoted(self):
        ref=fixture()
        ref["cases"]["quarter_fiducial"]["anchors"][-1]["radius_rsun"]*=3
        out=benchmark.assess(PLAN,ref)
        q=out["tracks"]["quarter_fiducial"]
        self.assertTrue(q["early_radius_screen_pass"])
        self.assertEqual(q["early_radius_screen"][-1]["role"],"transition_challenge")
        self.assertIn("stellar_structure_unqualified",out["gate"])


if __name__=="__main__":
    unittest.main()
