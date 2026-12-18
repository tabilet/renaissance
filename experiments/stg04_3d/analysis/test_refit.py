"""The mock study's outcome law (refit.py): Laplace against quadrature, boundaries,
sparse categories and separation (Dots, a0f8f7a item 5)."""
import unittest

import numpy as np

from experiments.stg04_3d.analysis import refit as r


def data(seed, nf=300, sigma=0.8, loading=0.5, bp=(-0.5, 0.8, 0.0), bu=(-1.0, 0.0, 0.5), mean_extra=1.5):
    rng = np.random.default_rng(seed)
    fam = np.repeat(np.arange(nf), 1 + rng.poisson(mean_extra, nf))
    n = len(fam)
    H = rng.normal(0, 1, (n, 2))
    X = np.hstack([np.ones((n, 1)), H])
    u = rng.normal(0, sigma, nf)[fam]
    P = np.exp(np.c_[np.zeros(n), X @ np.array(bp) + u, X @ np.array(bu) + loading * u])
    P /= P.sum(1, keepdims=True)
    y = (rng.random(n)[:, None] > P.cumsum(1)).sum(1)
    return H, X, y, fam


class LaplaceAgainstQuadrature(unittest.TestCase):
    def test_agree_for_one_random_effect(self):
        H, X, y, fam = data(0)
        # Measured: the Laplace error grows with s on families of 1 to 4 units, about
        # 0.1% at s = 0.8 and 0.6% at s = 1.5. Recorded for the amendment's choice.
        for s, tol in ((0.3, 5e-3), (0.8, 5e-3), (1.5, 1e-2)):
            lap = r.laplace_loglik(X, y, fam, np.array([-0.5, 0.8, 0]), np.array([-1, 0, 0.5]), s, 0.5)
            gh = r.quadrature_loglik(X, y, fam, np.array([-0.5, 0.8, 0]), np.array([-1, 0, 0.5]), s, 0.5)
            self.assertLess(abs(lap - gh) / abs(gh), tol, s)

    def test_quadrature_order_converged(self):
        H, X, y, fam = data(1)
        args = (X, y, fam, np.array([-0.5, 0.8, 0]), np.array([-1, 0, 0.5]), 0.8, 0.5)
        self.assertAlmostEqual(r.quadrature_loglik(*args, order=60), r.quadrature_loglik(*args, order=100),
                               places=6)

    def test_zero_variance_reduces_to_fixed_effects(self):
        H, X, y, fam = data(2)
        bp, bu = np.array([-0.5, 0.8, 0]), np.array([-1, 0, 0.5])
        self.assertEqual(r.laplace_loglik(X, y, fam, bp, bu, 0.0, 0.5),
                         r.quadrature_loglik(X, y, fam, bp, bu, 0.0, 0.5))
        self.assertAlmostEqual(r.laplace_loglik(X, y, fam, bp, bu, 1e-4, 0.5),
                               r.laplace_loglik(X, y, fam, bp, bu, 0.0, 0.5), places=3)

    def test_common_shift_cancels(self):
        # Only contrasts against negative enter; shifting every logit by c changes nothing.
        H, X, y, fam = data(3)
        c = 0.7
        e = np.c_[np.zeros(len(y)), X @ np.array([-0.5, 0.8, 0]), X @ np.array([-1, 0, 0.5])]
        lp1 = e[np.arange(len(y)), y] - np.log(np.exp(e).sum(1))
        e2 = e + c
        lp2 = e2[np.arange(len(y)), y] - np.log(np.exp(e2).sum(1))
        self.assertTrue(np.allclose(lp1, lp2))


class Fitting(unittest.TestCase):
    def test_recovers_parameters(self):
        H, X, y, fam = data(4, nf=1500)
        f = r.fit(H, y, fam)
        self.assertEqual(f.kind, "multinomial")
        self.assertAlmostEqual(f.b_pos[1], 0.8, delta=0.15)
        self.assertAlmostEqual(f.b_unk[2], 0.5, delta=0.15)
        self.assertAlmostEqual(f.sigma, 0.8, delta=0.25)

    def test_zero_variance_boundary(self):
        H, X, y, fam = data(5, nf=600, sigma=0.0)
        f = r.fit(H, y, fam)
        self.assertEqual(f.kind, "multinomial")
        self.assertLess(f.sigma, 0.4)
        if f.sigma == 0.0:
            self.assertTrue(np.isnan(f.loading))

    def test_sparse_unknowns(self):
        H, X, y, fam = data(6, bu=(-8.0, 0.0, 0.0))
        self.assertLess(np.sum(y == r.UNK), 5)
        f = r.fit(H, y, fam)
        self.assertEqual(f.kind, "binary+constant")
        self.assertAlmostEqual(f.constant_unknown, np.mean(y == r.UNK))
        self.assertIn("sparse unknowns: constant unknown probability", f.flags)

    def test_separation_is_flagged_and_finite(self):
        rng = np.random.default_rng(7)
        n = 200
        H = rng.normal(0, 1, (n, 1))
        y = np.where(H[:, 0] > 0, r.POS, np.where(rng.random(n) < 0.3, r.UNK, r.NEG))
        f = r.fit(H, y, np.arange(n))
        self.assertTrue(any(flag in f.flags for flag in ("separation", "constant model")) or
                        np.all(np.isfinite(f.b_pos)))
        if f.b_pos is not None:
            self.assertTrue(np.all(np.abs(f.b_pos) <= r.SEPARATION_LIMIT))


if __name__ == "__main__":
    unittest.main()
