import unittest
from unittest import mock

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

    def test_returned_cell_field_measured(self):
        """Dots finding 5: the check reads the returned cell field, not the
        projected face fluxes. On a non-affine field in a non-convex mask the
        face fluxes are exact while the cell field keeps some divergence, and
        the two are reported apart."""
        _, dx, X, Y, Z = grid(16)
        rng = np.random.default_rng(3)
        v = np.stack([np.sin(2*X)*Y**2, np.exp(Z)*X, np.cos(3*Y) - Z**3], axis=-1) \
            + .05*rng.normal(size=(*X.shape, 3))
        m = np.ones(X.shape, dtype=bool)
        m[:4, :4, :] = False
        m[10:, 10:, 10:] = False
        out, info = dg.remove_divergence(v, m, dx)
        self.assertTrue(info["converged"])
        self.assertLess(info["face_divergence_after"], 1e-7)
        ratio = np.linalg.norm(dg.cell_divergence(out, m, dx))/np.linalg.norm(dg.cell_divergence(v, m, dx))
        self.assertAlmostEqual(info["cell_divergence_ratio"], ratio)
        self.assertGreater(ratio, 1e-3)
        self.assertLess(ratio, 1.)

    def test_cell_divergence_of_affine_field(self):
        _, dx, X, Y, Z = grid(10)
        m = np.ones(X.shape, dtype=bool)
        div = np.zeros(X.shape)
        div[m] = dg.cell_divergence(np.stack([X, 2*Y, -Z], axis=-1), m, dx)
        self.assertTrue(np.allclose(div[1:-1, 1:-1, 1:-1], 2.))

    def test_nonconvergence_flagged(self):
        _, dx, X, Y, Z = grid(8)
        m = np.ones(X.shape, dtype=bool)
        v = np.stack([X, Y, Z], axis=-1)
        real = dg.cg
        with mock.patch.object(dg, "cg", lambda *a, **k: (real(*a, **dict(k, maxiter=1))[0], 1)):
            _, info = dg.remove_divergence(v, m, dx)
        self.assertFalse(info["converged"])
        self.assertEqual(info["cg_status"], 1)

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


class LargestRatio(unittest.TestCase):
    def test_reports_scene_epoch_and_norms(self):
        def info(r, b):
            return dict(cell_divergence_ratio=r, cell_divergence_before=b, cell_divergence_after=r*b,
                        residual=1e-9, face_divergence_after=1e-9, converged=True)
        var = [dict(kind="knot", seed=1, divergence_info=[info(.1, 5.), info(.2, 5.)]),
               dict(kind="shear", seed=2, divergence_info=[info(3.8, .01), info(.3, 2.)])]
        best = dg.largest_ratio(var)
        self.assertEqual((best["seed"], best["epoch"], best["ratio"]), (2, 0, 3.8))
        self.assertEqual((best["before_norm"], best["after_norm"]), (.01, 3.8*.01))
        self.assertEqual(dg.solve_summary(var)["at_max_ratio"], best)

    def test_amplification_flagged(self):
        def info(r):
            return dict(cell_divergence_ratio=r, cell_divergence_before=1., cell_divergence_after=r,
                        residual=1e-9, face_divergence_after=1e-9, converged=True)
        var = [dict(kind="shear", seed=3, divergence_info=[info(5.08), info(.4)])]
        s = dg.solve_summary(var)
        self.assertTrue(s["amplification"])
        self.assertEqual(s["amplified"], [dict(kind="shear", seed=3, epoch=0, ratio=5.08)])
        self.assertEqual(s["label"], "approximate projection (amendment 1, section 2)")
        var[0]["divergence_info"][0] = info(1.)
        self.assertFalse(dg.solve_summary(var)["amplification"])   # only a ratio above one


if __name__ == "__main__":
    unittest.main()
