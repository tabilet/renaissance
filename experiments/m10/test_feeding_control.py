import unittest
import numpy as np
from experiments.m10.feeding_control import opposing_face_flux, report


class FeedingControlTest(unittest.TestCase):
    def test_nested_channels_are_distinct(self):
        out=list(report()["cases"].values())
        for state,nexpected in zip(out[:3],(1,2,3),strict=True):
            self.assertEqual(sum(v["two_sided_inflow"] for v in state.values()),nexpected)
        self.assertFalse(out[0]["in_sheet_cross_spine"]["two_sided_inflow"])
        self.assertFalse(out[-1]["along_spine"]["two_sided_inflow"])

    def test_rotation_and_pattern_translation(self):
        n,t=np.array([1.,0,0]),np.array([0,0,1.])
        G=np.diag([-.5,-.25,-.1])
        U=np.array([.4,-.5,.7])
        Q,_=np.linalg.qr(np.random.default_rng(71).normal(size=(3,3)))
        out=opposing_face_flux(G,n,t,[.2,.3,.5])
        rot=opposing_face_flux(Q@G@Q.T,Q@n,Q@t,[.2,.3,.5],
                               origin_velocity=Q@U,pattern_velocity=Q@U)
        for key in out:
            np.testing.assert_allclose(out[key]["inward_flux_per_area"],
                                       rot[key]["inward_flux_per_area"],atol=1e-12)
