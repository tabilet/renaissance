"""M10 detector tests. All data are synthetic and disclosed development seeds."""
import unittest

import numpy as np

from experiments.m10.detect import Config, _surface, detect, proper_gradient
from experiments.m10.scenes import DEVELOPMENT_SEEDS, create_scene


def scene(kind):
    return create_scene(kind, DEVELOPMENT_SEEDS[kind])


class DetectorTest(unittest.TestCase):
    def test_proper_gradient_adds_hubble_only_to_diagonal(self):
        axis = np.linspace(-1., 1., 51)
        x = np.stack(np.meshgrid(axis, axis, axis, indexing="ij"), axis=-1)
        A = np.array([[-2., .45, 0.], [.1, -1.2, .2], [0., 0., -.3]])
        velocity = x@A.T+np.array([.2,.3,.5])
        grad = proper_gradient(velocity, axis[1]-axis[0], .08, hubble=.7)[25,25,25]
        np.testing.assert_allclose(grad, A+.7*np.eye(3), atol=.002)

    def test_surface_affine_mass_flux_and_translation(self):
        axis = np.linspace(-1., 1., 41)
        x = np.stack(np.meshgrid(axis, axis, axis, indexing="ij"), axis=-1)
        drift = np.array([.2,.3,.5])
        widths = np.array([.4,.2,.3])
        rho = np.full(x.shape[:-1], 2.)
        velocity = -x+drift
        signed, inward, outward = _surface(rho, velocity, axis, axis[1]-axis[0],
                                          np.zeros(3), np.eye(3), widths, drift, 0., Config())
        predicted = np.full((3,2), 8*np.prod(widths))
        np.testing.assert_allclose(signed, predicted, atol=1e-14)
        np.testing.assert_allclose(inward, predicted, atol=1e-14)
        np.testing.assert_allclose(outward, 0., atol=1e-14)

    def test_disclosed_nested_parent_uses_added_axis(self):
        observed = scene("nested")
        # Detection may only use the supplied arrays, never the object truth or
        # analytically provided drift. Remove them entirely before running.
        del observed["truth"], observed["pattern_velocity"]
        found = {o["axis_count"]: o for o in detect(observed)}
        self.assertEqual(set(found), {1,2,3})
        self.assertIsNone(found[1]["parent_id"])
        for count in (2, 3):
            obj = found[count]
            self.assertEqual(obj["parent_id"], found[count-1]["id"])
            self.assertEqual(obj["parent_added_axis"], count-1)
            self.assertEqual(obj["persistence"], len(observed["times"]))
            minimum = np.array([b["minimum_added_axis_flux"] for b in obj["parent_flux_bounds"]])
            self.assertTrue(np.all(obj["face_flux_parent"][:, count-1, :] >= minimum[:,None]))

    def test_crossing_and_kinematic_nulls(self):
        crossing = detect(scene("disconnected_crossing"))
        self.assertEqual(len(crossing), 2)
        self.assertTrue(all(o["axis_count"] == 2 and o["parent_id"] is None for o in crossing))
        for kind in ("throughflow", "shear", "density_peak", "transient"):
            self.assertFalse(detect(scene(kind)), kind)


if __name__ == "__main__":
    unittest.main()
