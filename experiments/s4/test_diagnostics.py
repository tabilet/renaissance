import unittest

import numpy as np

from experiments.s4 import diagnostics as dg


def grid(n=12):
    x = np.linspace(-1, 1, n)
    X, Y, Z = np.meshgrid(x, x, x, indexing="ij")
    return x, float(x[1] - x[0]), X, Y, Z


class Divergence(unittest.TestCase):
    def test_gradient_removed_rotation_kept(self):
        """A pure gradient is (nearly) removed; a rotation mostly stays.

        The box rotation has normal flux through the box faces, which the
        Neumann condition removes, so it is not kept exactly.
        """
        _, dx, X, Y, Z = grid()
        m = np.ones(X.shape, dtype=bool)
        grad = np.stack([X, Y, Z], axis=-1)
        rot = np.stack([-Y, X, np.zeros_like(X)], axis=-1)
        g, _ = dg.remove_divergence(grad, m, dx)
        r, _ = dg.remove_divergence(rot, m, dx)
        self.assertLess(np.linalg.norm(g)/np.linalg.norm(grad), .1)
        self.assertGreater(np.linalg.norm(r)/np.linalg.norm(rot), .85)

    def test_compressive_field_removed(self):
        _, dx, X, Y, Z = grid()
        rng = np.random.default_rng(0)
        v = np.stack([-X, -2*Y, Z], axis=-1) + .1*rng.normal(size=(*X.shape, 3))
        m = np.ones(X.shape, dtype=bool)
        m[:3, :3, :3] = False
        out, info = dg.remove_divergence(v, m, dx)
        self.assertEqual(info["cg_status"], 0)
        self.assertLess(info["residual"], 1e-8)
        self.assertLess(info["face_divergence_after"], 1e-7)
        self.assertTrue(np.array_equal(out[~m], v[~m]))

    def test_rotation_keeps_magnitude(self):
        rng = np.random.default_rng(1)
        v = rng.normal(size=(4, 5, 6, 3))
        w = dg.rotate(v, rng)
        self.assertTrue(np.allclose(np.linalg.norm(v, axis=-1), np.linalg.norm(w, axis=-1)))
        self.assertFalse(np.allclose(v, w))

    def test_derangement_and_donors(self):
        rng = np.random.default_rng(2)
        for n in (2, 3, 6):
            p = dg.derangement(n, rng)
            self.assertTrue((p != np.arange(n)).all())
        seeds = [("a", 1), ("a", 2), ("a", 3), ("b", 4), ("b", 5)]
        table = dg.donor_table(seeds, rng)
        for kind, s in seeds:
            self.assertEqual(len(table[s]), dg.REPEATS)
            self.assertNotIn(s, table[s])
            same = {x for k, x in seeds if k == kind}
            self.assertTrue(set(table[s]) <= same)

    def test_zero_inside_mask(self):
        v = np.ones((2, 3, 3, 3, 3))
        m = np.zeros((3, 3, 3), dtype=bool)
        m[1, 1, 1] = True
        z = dg.zero(v, m)
        self.assertEqual(z[:, 1, 1, 1].sum(), 0)
        self.assertEqual(z.sum(), v.sum() - 6)


if __name__ == "__main__":
    unittest.main()
