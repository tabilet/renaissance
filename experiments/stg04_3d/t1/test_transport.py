"""Checks of the transport control's exact scoring (t1/transport.py)."""

import unittest

import numpy as np

from experiments.stg04_3d.t1 import transport as T


class SlabFraction(unittest.TestCase):
    def test_exact_overlaps(self):
        lo = np.array([0.0, 0.25, 0.5, 0.75]); hi = lo + 0.25
        self.assertTrue(np.allclose(T.slab_fraction(lo, hi, 0.3, 0.6, 0.0, 1.0),
                                    [0.0, 0.8, 0.4, 0.0], rtol=0, atol=1e-15))
        # wraps across the right face
        f = T.slab_fraction(lo, hi, 0.9, 1.15, 0.0, 1.0)
        self.assertTrue(np.allclose(f, [0.6, 0.0, 0.0, 0.4]))
        # a slab shifted by whole periods is the same slab
        self.assertTrue(np.allclose(T.slab_fraction(lo, hi, 3.3, 3.6, 0.0, 1.0),
                                    T.slab_fraction(lo, hi, 0.3, 0.6, 0.0, 1.0)))
        with self.assertRaises(ValueError):
            T.slab_fraction(lo, hi, 0.0, 1.0, 0.0, 1.0)

    def test_score_of_the_exact_answer(self):
        # cells of a 1-D row, 32 across a unit box; the "numerical" phi is the exact one
        n = 32; x = (np.arange(n) + 0.5) / n
        spec = {"axis": 0, "slab": (0.254, 0.504), "rho_in": 2.0, "rho_out": 1.0,
                "velocity": 1.0, "left": 0.0, "width": 1.0}
        leaf = {"x": x, "y": x*0, "z": x*0, "volume": np.full(n, (1/n)**3)}
        ex = T.exact_cells(leaf, 0.37, spec)
        leaf.update({"phi": ex["phi"], "mass": ex["marked"] + ex["unmarked"]})
        r = T.score({"time": 0.37, "leaf": leaf}, spec, (1e-4, 1e-2), 1.0)
        for row in r["rows"]:
            self.assertEqual((row["over"], row["miss"]), (0.0, 0.0))
            self.assertGreater(row["baseline"], 0.0)       # partly covered edge cells
        self.assertAlmostEqual(r["M"] / (r["U"] + r["M"]), 0.25*2 / (0.25*2 + 0.75), places=12)
        with self.assertRaises(ValueError):
            T.score({"time": 0.0, "leaf": leaf}, spec, (1e-4,), 1.0)
        self.assertEqual(r["marked_rel"], 0.0)
        self.assertTrue(r["phi_in_bounds"])
        # a box the cells do not tile is refused
        with self.assertRaises(ValueError):
            T.score({"time": 0.37, "leaf": leaf}, dict(spec, box=(1.0, 1.0, 1.0)), (1e-4,), 1.0)


if __name__ == "__main__":
    unittest.main()
