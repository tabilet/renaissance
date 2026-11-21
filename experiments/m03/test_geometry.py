"""Tests for diagnostics operating on otherwise-unlabeled field arrays."""
import json
from pathlib import Path
import unittest

import numpy as np

from geometry import coordinates, diagnostic, experiment


def close_tree(actual, expected):
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(close_tree(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(close_tree(a, e) for a, e in zip(actual, expected))
    if isinstance(expected, float):
        return bool(np.isclose(actual, expected, rtol=1e-9, atol=1e-10))
    return actual == expected


class GeometryTest(unittest.TestCase):
    def test_archive_regenerates(self):
        archive = json.loads(Path(__file__).with_name("result.json").read_text())
        self.assertTrue(close_tree(experiment(), archive))

    def test_pure_rigid_rotation_has_zero_strain(self):
        xyz, dx = coordinates(12, 1.5)
        v = np.cross([0.0, 0.0, 1.0], xyz)
        observed = diagnostic(np.ones(xyz.shape[:-1]), v, dx)
        self.assertAlmostEqual(observed["net_inward_flux"], 0)
        self.assertGreater(observed["gross_inward_flux"], 0)
        np.testing.assert_allclose(observed["mean_ordered_strain_eigenvalues"], 0, atol=1e-12)

    def test_invalid_inputs(self):
        xyz, dx = coordinates(4, 1)
        rho = np.ones(xyz.shape[:-1])
        for args in ((-rho, xyz, dx), (rho, xyz, 0), (rho, xyz[..., :2], dx)):
            with self.assertRaises(ValueError):
                diagnostic(*args)


if __name__ == "__main__":
    unittest.main()
