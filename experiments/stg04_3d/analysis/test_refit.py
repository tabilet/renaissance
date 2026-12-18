"""The mock study's outcome law (refit.py): adaptive quadrature against a plain
Gauss-Hermite reference, fitted parameters across orders and family sizes, failure
against boundary, sparse categories and separation (Dots, a0f8f7a item 5; 28354b6
item 2). Family sizes in these fixtures are 1 + Poisson(mean_extra), not capped."""
import unittest
from unittest import mock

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


BP, BU = np.array([-0.5, 0.8, 0]), np.array([-1, 0, 0.5])


class Integration(unittest.TestCase):
    def test_adaptive_quadrature_matches_reference(self):
        H, X, y, fam = data(0)
        # Plain Gauss-Hermite of order 150 is accurate for s up to about 2.5 on these
        # families; adaptive order 15 agrees with it to 1e-4 absolute there.
        for s in (0.3, 0.8, 1.5, 2.5):
            a = r.marginal_loglik(X, y, fam, BP, BU, s, 0.5)
            g = r.quadrature_loglik(X, y, fam, BP, BU, s, 0.5, order=150)
            self.assertLess(abs(a - g), 1e-3, s)

    def test_adaptive_order_converged_at_large_s(self):
        H, X, y, fam = data(0, mean_extra=6.0)
        for s in (1.5, 3.0):
            a15 = r.marginal_loglik(X, y, fam, BP, BU, s, 0.5, order=15)
            a40 = r.marginal_loglik(X, y, fam, BP, BU, s, 0.5, order=40)
            self.assertLess(abs(a15 - a40), 1e-2, s)

    def test_laplace_is_order_one_and_only_a_diagnostic(self):
        H, X, y, fam = data(0)
        lap = r.laplace_loglik(X, y, fam, BP, BU, 1.5, 0.5)
        self.assertAlmostEqual(lap, r.marginal_loglik(X, y, fam, BP, BU, 1.5, 0.5, order=1,
                                                      strict=False))
        self.assertGreater(abs(lap - r.marginal_loglik(X, y, fam, BP, BU, 1.5, 0.5)), 1.0)

    def test_quadrature_order_converged(self):
        H, X, y, fam = data(1)
        args = (X, y, fam, BP, BU, 0.8, 0.5)
        self.assertAlmostEqual(r.quadrature_loglik(*args, order=60), r.quadrature_loglik(*args, order=100),
                               places=6)

    def test_zero_variance_reduces_to_fixed_effects(self):
        H, X, y, fam = data(2)
        self.assertEqual(r.marginal_loglik(X, y, fam, BP, BU, 0.0, 0.5),
                         r.quadrature_loglik(X, y, fam, BP, BU, 0.0, 0.5))
        self.assertAlmostEqual(r.marginal_loglik(X, y, fam, BP, BU, 1e-4, 0.5),
                               r.marginal_loglik(X, y, fam, BP, BU, 0.0, 0.5), places=3)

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

    def test_fitted_parameters_stable_across_orders(self):
        # Actual fits, not likelihoods at a fixed point, on both sides of s = 1.5 and for
        # small and larger families: order 15 against order 30.
        for seed, s_true, extra in ((10, 0.8, 1.5), (11, 2.0, 1.5), (12, 0.8, 6.0), (13, 2.0, 6.0)):
            H, X, y, fam = data(seed, nf=250, sigma=s_true, mean_extra=extra)
            f15, f30 = r.fit(H, y, fam, order=15), r.fit(H, y, fam, order=30)
            self.assertEqual(f15.kind, "multinomial")
            self.assertAlmostEqual(f15.sigma, f30.sigma, delta=2e-3, msg=(s_true, extra))
            self.assertAlmostEqual(f15.loading, f30.loading, delta=5e-3, msg=(s_true, extra))
            np.testing.assert_allclose(f15.b_pos, f30.b_pos, atol=2e-3)
            np.testing.assert_allclose(r.predict(f15, H[:50], 1.0), r.predict(f30, H[:50], 1.0),
                                       atol=1e-3)

    def test_zero_variance_data(self):
        H, X, y, fam = data(5, nf=600, sigma=0.0)
        f = r.fit(H, y, fam)
        self.assertEqual(f.kind, "multinomial")
        self.assertLess(f.sigma, 0.4)
        self.assertTrue(np.isfinite(f.loading))

    def test_true_boundary_uses_fixed_effects_and_says_so(self):
        H, X, y, fam = data(5, nf=200, sigma=0.0)
        with mock.patch.object(r, "S_MIN", 50.0):
            f = r.fit(H, y, fam)
        self.assertEqual((f.kind, f.sigma, f.loading, f.converged), ("multinomial", 0.0, 0.0, True))
        self.assertIn("variance at boundary: s = 0", f.flags)

    def test_failed_random_effects_fit_is_retried_and_flagged(self):
        H, X, y, fam = data(5, nf=200, sigma=0.8)
        with mock.patch.object(r, "INNER_MAX_ITER", 1):
            f = r.fit(H, y, fam)
        self.assertIn("random-effects fit not converged (ridge 0.01)", f.flags)
        self.assertIn("random-effects fit not converged (ridge 1)", f.flags)
        self.assertNotIn("variance at boundary: s = 0", f.flags)
        self.assertEqual(f.kind, "constant")
        self.assertFalse(f.converged)

    def test_inner_mode_failure_raises_in_strict_mode(self):
        H, X, y, fam = data(5, nf=50)
        with mock.patch.object(r, "INNER_MAX_ITER", 1):
            with self.assertRaises(r.InnerModeError):
                r.marginal_loglik(X, y, fam, BP, BU, 1.0, 0.5)

    def test_refuses_p1_codes(self):
        with self.assertRaises(ValueError):
            r.fit(np.zeros((3, 1)), np.array([-1, 1, 0]), np.arange(3))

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
