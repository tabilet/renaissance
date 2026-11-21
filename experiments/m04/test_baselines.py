import json
from pathlib import Path
import unittest

import numpy as np
from baselines import experiment, nearest_halo, tidal_tensor


def close_tree(a, b):
    if isinstance(b, dict):
        return a.keys() == b.keys() and all(close_tree(a[k], v) for k, v in b.items())
    if isinstance(b, list):
        return len(a) == len(b) and all(close_tree(x,y) for x,y in zip(a,b))
    return bool(np.isclose(a,b,atol=1e-10,rtol=1e-9)) if type(b) is float else a == b


class M04Test(unittest.TestCase):
    def test_archive_and_shared_aperture_count(self):
        actual = experiment()
        archive = json.loads(Path(__file__).with_name("result.json").read_text())
        self.assertTrue(close_tree(actual, archive))
        for scenario in actual["scenarios"].values():
            self.assertEqual(len(scenario["apertures"]), len(actual["shared_apertures"]))
            for row in scenario["apertures"]:
                self.assertEqual(set(row), {"density", "tide", "halo", "flow"})

    def test_poisson_zero_mode_and_nyquist_guard(self):
        self.assertFalse(np.any(tidal_tensor(np.ones((9,9,9))*0.3,0.1)))
        alias = (-1.0)**np.arange(8)
        with self.assertRaisesRegex(ValueError, "Nyquist"):
            tidal_tensor(alias[:,None,None]*np.ones((8,8,8)), 0.1)

    def test_catalogue_missing_not_evidence_of_no_halo(self):
        self.assertEqual(nearest_halo(None, [0,0,0], 1)["nearest_halo_exists"], None)
        self.assertIs(nearest_halo([], [0,0,0], 1)["nearest_halo_exists"], False)
        nearest = nearest_halo([{"position":[0.97,0,0], "mass":8}], [0.02,0,0], 1)
        self.assertAlmostEqual(nearest["nearest_halo_distance"], .05)
        self.assertEqual(nearest["nearest_halo_mass"], 8)


if __name__ == "__main__":
    unittest.main()
