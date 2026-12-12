import unittest

import numpy as np

from experiments.m10 import detect as archived
from experiments.s4 import masked as mk
from experiments.s4.archive import compare

# Affine box of plan §3 S4-02: v = (-x, 1.2y, 0), density 1, half-widths
# 0.3 (x), 1.10 (y), 0.4 (z). Ordered as eigh orders the strain: x, z, y.
BASIS = np.eye(3)[:, [0, 2, 1]]
WIDTHS = np.array([.3, .4, 1.10])
EIG = np.array([-1., 0., 1.2])


def box_fields(half, dx=.05):
    n = int(round(2*half/dx)) + 1
    p = np.linspace(-half, half, n)
    x, y, z = np.meshgrid(p, p, p, indexing="ij")
    v = np.stack([-x, 1.2*y, 0*z], axis=-1)
    return p, p[1] - p[0], np.ones_like(x), v


def revised(half, m=None):
    p, dx, rho, v = box_fields(half)
    m = np.ones(rho.shape, dtype=bool) if m is None else m
    face = mk.surface(rho, v, m, p, dx, np.zeros(3), BASIS, WIDTHS, np.zeros(3), 0.)
    return mk.flux_verdict(face, EIG, WIDTHS, 1, 1.), face


def archived_pass(half):
    p, dx, rho, v = box_fields(half)
    cfg = archived.Config()
    face = archived._surface(rho, v, p, dx, np.zeros(3), BASIS, WIDTHS, np.zeros(3), 0., cfg)
    return archived._passes_flux(*face, EIG, WIDTHS, 1, 1., cfg)


class Box(unittest.TestCase):
    def test_full_domain_fails_in_both(self):
        self.assertFalse(archived_pass(1.3))
        verdict, face = revised(1.3)
        self.assertEqual(verdict, mk.FAIL)
        self.assertAlmostEqual(face["outward"].sum()/face["inward"].sum(), 1.2, places=9)

    def test_clipped_domain_is_indeterminate(self):
        self.assertTrue(archived_pass(1.0))  # the archived defect
        verdict, face = revised(1.0)
        self.assertEqual(verdict, mk.INDETERMINATE)
        self.assertTrue(np.all(face["coverage"][2] == 0))


class OneActiveAxis(unittest.TestCase):
    """count = 1; the gates other than flux are not involved; vary tangential coverage."""

    def test_tangential_coverage(self):
        p, dx, rho, v = box_fields(1.3)
        self.assertEqual(revised(1.3)[0], mk.FAIL)
        for cut in (1.02, 1.08):  # remove part of the +y face from support
            mm = np.ones(rho.shape, dtype=bool)
            mm[np.ix_(np.abs(p) <= .2, p > cut, np.ones(len(p), bool))] = False
            verdict, face = revised(1.3, mm)
            self.assertEqual(verdict, mk.INDETERMINATE)
            self.assertLess(face["coverage"][2, 1], 1.)
            self.assertEqual(face["coverage"][0, 0], 1.)

    def test_complete_active_face_below_floor_is_fail(self):
        p, dx, rho, v = box_fields(1.3)
        v = v.copy()
        v[..., 0] *= -1  # x faces now diverge: a definite fail even with y face missing
        m = np.ones(rho.shape, dtype=bool)
        m[:, p > 1.05, :] = False
        face = mk.surface(rho, v, m, p, dx, np.zeros(3), BASIS, WIDTHS, np.zeros(3), 0.)
        self.assertEqual(mk.flux_verdict(face, EIG, WIDTHS, 1, 1.), mk.FAIL)


class Hole(unittest.TestCase):
    def test_hole_in_face(self):
        p, dx, rho, v = box_fields(1.3)
        m = np.ones(rho.shape, dtype=bool)
        i = int(np.argmin(np.abs(p - .3)))
        j = int(np.argmin(np.abs(p)))
        m[i, j, j] = False
        verdict, face = revised(1.3, m)
        self.assertEqual(verdict, mk.INDETERMINATE)
        self.assertLess(face["coverage"][0, 1], 1.)


def random_scene(seed, n=28):
    rng = np.random.default_rng(seed)
    p = np.linspace(-1, 1, n)
    dx = p[1] - p[0]
    x, y, z = np.meshgrid(p, p, p, indexing="ij")
    rho = 1 + .3*np.exp(-(x**2 + 2*y**2 + 3*z**2)/.2)
    v = np.stack([-x + .1*np.sin(3*y), -.5*y + .1*z, .2*z*x], axis=-1)
    valid = (x**2 + y**2 + z**2) < .85
    valid &= rng.random(valid.shape) > .03  # scattered holes
    return p, dx, rho, v, valid


class ExteriorInvariance(unittest.TestCase):
    def outputs(self, p, dx, rho, v, valid):
        m = mk.support(rho, v, valid=valid, positive=(rho,))
        J, ok = mk.velocity_gradient(v, m, dx, .12)
        s, _ = mk.masked_smooth(rho, m, 2.)
        pts = np.random.default_rng(1).uniform(-.8, .8, (200, 3))
        sv, okv = mk.sample(v, m, pts, p, dx)
        face = mk.surface(rho, v, m, p, dx, np.array([.05, 0, 0]), np.eye(3),
                          np.array([.2, .25, .3]), np.zeros(3), 0.)
        verdict = mk.flux_verdict(face, np.array([-1., -.5, .2]), np.array([.2, .25, .3]), 2, 1.)
        return [m, J, ok, s, sv, okv, face["signed"], face["coverage"], verdict]

    def test_exterior_values_never_reach_outputs(self):
        p, dx, rho, v, valid = random_scene(0)
        base = self.outputs(p, dx, rho, v, valid)
        self.assertGreater(base[2].sum(), 100)
        rng = np.random.default_rng(9)
        out = ~valid
        for fill in ("random", np.nan, np.inf, -np.inf):
            r, w = rho.copy(), v.copy()
            if fill == "random":
                r[out] = rng.uniform(.1, 1e6, out.sum())
                w[out] = rng.normal(0, 1e6, (out.sum(), 3))
            else:
                r[out] = fill
                w[out] = fill
            got = self.outputs(p, dx, r, w, valid)
            for a, b in zip(base, got):
                if isinstance(a, str):
                    self.assertEqual(a, b)
                else:
                    self.assertTrue(np.array_equal(a, b, equal_nan=True), fill)


class InteriorControl(unittest.TestCase):
    """Far from any invalid cell, the masked operators reproduce the archived ones."""

    def test_gradient_samples_and_flux(self):
        p, dx, rho, v, _ = random_scene(3, n=40)
        m = np.ones(rho.shape, dtype=bool)
        for scale in (.045, .075, .115):
            J, ok = mk.velocity_gradient(v, m, dx, scale)
            ref = archived.proper_gradient(v, dx, scale)
            r = int(np.ceil(4*scale/dx)) + 1
            core = (slice(r, -r),)*3
            diffs, _ = compare(ref[core].tolist(), J[core].tolist())
            self.assertEqual(diffs, [])
            self.assertTrue(ok[core].all())
        pts = np.random.default_rng(2).uniform(-.9, .9, (300, 3))
        got, valid = mk.sample(v, m, pts, p, dx)
        self.assertTrue(valid.all())
        self.assertTrue(np.array_equal(got, archived._sample(v, pts, p, dx)))
        args = (np.array([.05, -.1, 0]), np.eye(3), np.array([.25, .3, .2]), np.zeros(3), 0.)
        face = mk.surface(rho, v, m, p, dx, *args)
        ref = archived._surface(rho, v, p, dx, *args, archived.Config())
        for key, a in zip(("signed", "inward", "outward"), ref):
            self.assertEqual(compare(a.tolist(), face[key].tolist())[0], [])

    def test_edge_is_undefined_not_extrapolated(self):
        p, dx, rho, v, _ = random_scene(3, n=40)
        _, ok = mk.velocity_gradient(v, np.ones(rho.shape, dtype=bool), dx, .115)
        self.assertFalse(ok[0].any() or ok[-1].any())
        self.assertTrue(ok[20, 20, 20])


if __name__ == "__main__":
    unittest.main()
