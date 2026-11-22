import unittest
import numpy as np

from experiments.m07.stats import summarize
from experiments.m09.linear_limits import covariance, score


class LinearLimitsTests(unittest.TestCase):
    def test_isotropic_sphere_covariance_and_variance(self):
        k = np.geomspace(1, 100, 100)
        d = np.sqrt(k)
        t = 0.46*k
        args = dict(A_s=2.1e-9,n_s=.965)
        s = summarize(k,dict(delta_b=d,delta_c=d,Theta_b=t,Theta_c=t),
                      omega_m_h2=.1424,masses_msun=(1e6,),**args)["scales"][0]
        mat = covariance(k,d,t,R=s["radius_mpc"],aspect=1,**args)
        sig2 = s["sigma"]["Theta_b"]**2
        np.testing.assert_allclose(np.diag(mat)[1:4], np.full(3,sig2/5), rtol=1e-12)
        self.assertAlmostEqual(mat[1,2]/sig2, 1/15)
        self.assertAlmostEqual(mat[4,4]/sig2, 1/15)
        self.assertAlmostEqual(mat[0,0], s["sigma"]["delta_b"]**2)
        self.assertAlmostEqual(mat[1:4,1:4].sum(), sig2)

    def test_zero_field_and_contraction_subset(self):
        zeros = score(np.zeros((7,7)),256)
        self.assertTrue(all(x==0 for x in zeros["counts"].values()))
        res = score(3*np.eye(7),4000)["counts"]
        self.assertEqual(res["any_axis"],res["one_axis_only"]+res["two_axes_only"]+res["three_axes"])
        self.assertGreater(res["one_axis_only"],res["one_axis_only_abs_delta_below_half"])
        self.assertGreaterEqual(res["any_axis"],res["volume_contraction"])
