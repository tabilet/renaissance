import unittest

import numpy as np

from geometry import RHO_M, affine, aperture, build_report, evaluate, pancake_field, strain


class GeometryTests(unittest.TestCase):
    def test_equal_volumes_and_mass_convention(self):
        for mass in (1e5, 1e6, 1e7):
            for flattening in (1., .25):
                self.assertAlmostEqual((4*np.pi/3*RHO_M*np.prod(aperture(mass,flattening)))/mass,1.)

    def test_exact_center_proper_and_peculiar(self):
        for axis in range(3):
            np.testing.assert_allclose(strain(lambda r: pancake_field(r,face_axis=axis)),
                                       [-1,1,1],atol=1e-8)
            np.testing.assert_allclose(strain(lambda r: pancake_field(r,face_axis=axis,peculiar=True)),
                                       [-2,0,0],atol=1e-8)

    def test_fixed_and_translating_throughflow(self):
        axes = aperture(1e6,.25)
        bulk = np.array([0,0,2*axes[2]])
        field = lambda x: affine(x,np.zeros((3,3)),bulk)
        fixed = evaluate(axes,field,order=10)
        translated = evaluate(axes,field,order=10,pattern_velocity=bulk)
        for result in [fixed,translated]:
            self.assertFalse(result["two_sided_cap_inflow"])
            self.assertAlmostEqual(result["inward_net_per_background_mass_H"],0.)
        self.assertAlmostEqual(fixed["inward_high_cap_per_background_mass_H"],-.54)
        self.assertAlmostEqual(fixed["inward_low_cap_per_background_mass_H"],.54)
        self.assertAlmostEqual(translated["inward_high_cap_per_background_mass_H"],0.)
        self.assertAlmostEqual(translated["inward_low_cap_per_background_mass_H"],0.)

    def test_control_trace_and_shape(self):
        axes = aperture(1e6,.25)
        for grad in [-np.eye(3)/3, np.diag([0,0,-1.])]:
            v = evaluate(axes,lambda x:affine(x,grad),order=10)
            self.assertAlmostEqual(v["inward_net_per_background_mass_H"],1.)
            self.assertTrue(v["two_sided_cap_inflow"])
            self.assertAlmostEqual(v["mean_density_over_background"],1.)
        self.assertNotEqual(strain(lambda x:affine(x,-np.eye(3)/3)).tolist(),
                            strain(lambda x:affine(x,np.diag([0,0,-1.]))).tolist())

    def test_matched_scales_and_quadrature(self):
        results = build_report(32)
        reference = build_report(44)
        for actual, target in zip(results["scales"],reference["scales"]):
            a = actual["shapes"]
            m = [a[n]["proper"]["mean_density_over_background"] for n in
                 ("oblate_aligned","sphere","oblate_misaligned")]
            self.assertGreater(m[0],m[1])
            self.assertGreater(m[1],m[2])
            self.assertTrue(a["oblate_aligned"]["proper"]["two_sided_cap_inflow"])
            self.assertFalse(a["oblate_misaligned"]["proper"]["two_sided_cap_inflow"])
            for shape, payload in a.items():
                self.assertLess(payload["proper"]["inward_net_per_background_mass_H"],0)
                for scene in ("proper","peculiar_only"):
                    for metric in ("mean_density_over_background",
                                   "inward_high_cap_per_background_mass_H",
                                   "inward_net_per_background_mass_H"):
                        self.assertAlmostEqual(payload[scene][metric],
                            target["shapes"][shape][scene][metric],delta=5e-5)
        self.assertFalse(results["scales"][-1]["shapes"]["sphere"]["proper"]["two_sided_cap_inflow"])


if __name__=="__main__":
    unittest.main()
