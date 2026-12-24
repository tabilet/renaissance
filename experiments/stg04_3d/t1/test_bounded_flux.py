"""Source notes §42: a property check of the proposed bounded floor-scalar flux
(enzo-patch/proposed/stg04-floor-bounded-flux.diff, `FloorHistoryBoundedFlux`), on a Python
replica of its one-dimensional update: with the floor scalar's flux equal to the mass flux times
an upwind face value of phi (monotonized central slope), phi stays within [0, 1] whenever no
cell sends out more than its own mass in a sweep, and the scalar's mass is conserved."""
import os
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DIFF = os.path.join(HERE, "..", "enzo-patch", "proposed", "stg04-floor-bounded-flux.diff")


class SendsTooMuch(ValueError):
    pass


def check_donors(d, c, m, i1, i2):
    """The patch's fail-closed checks for faces i1..i2: finite positive density, finite scalar
    and flux, and no donor sending out more than its own mass in the sweep."""
    if not (np.all(np.isfinite(d)) and np.all(d > 0) and np.all(np.isfinite(c))
            and np.all(np.isfinite(m[i1:i2 + 1]))):
        raise SendsTooMuch("non-finite or non-positive input")
    for u in range(i1 - 1, i2 + 1):
        out = (m[u + 1] if u + 1 <= i2 and m[u + 1] > 0 else 0.0) + \
              (-m[u] if u >= i1 and m[u] < 0 else 0.0)
        if out > d[u]:
            raise SendsTooMuch(f"cell {u} sends out {out} of {d[u]}")


def face_phi(d, c, m):
    """The patch's face values: face i lies between cells i-1 and i."""
    n = len(d)
    pf = np.zeros(n + 1)
    phi = c / d
    for i in range(2, n - 1):
        u = i - 1 if m[i] >= 0 else i
        a, b = phi[u] - phi[u - 1], phi[u + 1] - phi[u]
        s = 0.0
        if a * b > 0:
            cc, m2 = 0.5 * (a + b), 2 * (a if abs(a) < abs(b) else b)
            s = cc if abs(cc) < abs(m2) else m2
        nu = min(abs(m[i]) / d[u], 1.0)
        pf[i] = phi[u] + (0.5 if m[i] >= 0 else -0.5) * (1 - nu) * s
    return pf


class BoundedFlux(unittest.TestCase):
    def test_the_replica_matches_the_patch(self):
        with open(DIFF) as f:
            text = f.read()
        for line in ("int u = (m[i] >= 0) ? i - 1 : i;",
                     "if (out > d[u])",
                     "if (FieldType[colnum[nc]] == FloorColour)",
                     "lo = fmax(lo, 0.0);",
                     "float c = 0.5*(a + b), m2 = 2*((fabs(a) < fabs(b)) ? a : b);",
                     "s = (fabs(c) < fabs(m2)) ? c : m2;",
                     "float nu = fabs(m[i])/d[u];",
                     "float pf = pu + ((m[i] >= 0) ? 0.5 : -0.5)*(1 - nu)*s;",
                     "f[i] = m[i]*dx[i]*pf;",
                     "if (FloorHistoryBoundedColour)"):
            self.assertIn(line, text)
        self.assertIn("FloorHistoryBoundedColour        = 0;", text)     # off unless asked for

    def test_prolongation_checks_every_state(self):
        # Dots' 07:47 UTC review: each parent, neighbour and child density checked before
        # dividing, finite ratios and outputs, the tolerance counted, no silent fallback
        with open(DIFF) as f:
            text = f.read()
        for line in ("if (!(FloorHistoryGoodDensity(pd[P]) && isfinite(pc[P])))",
                     "if (!(FloorHistoryGoodDensity(pd[nb[d][e]]) && isfinite(pc[nb[d][e]])))",
                     "if (!FloorHistoryGoodDensity(r))     /* each child, not only their sum */",
                     "if (!(isfinite(pm) && isfinite(pp) && isfinite(phiP)))",
                     "if (over > FloorHistoryProlongPhiTolerance)",
                     "if (over > 0) alpha = 0;",
                     "if (!isfinite(fc[f]))",
                     "if (GridRank != 3 || AccelerationHack == TRUE)"):
            self.assertIn(line, text)
        self.assertNotIn("AccelerationHack != TRUE)", text)

    def test_bounded_and_conservative(self):
        rng = np.random.default_rng(20261224)
        used = 0
        for trial in range(6000):
            n = 12
            d = np.exp(rng.normal(0, 0.7, n))
            phi = np.clip(rng.random(n) * 1.4 - 0.2, 0, 1)
            if trial % 3 == 0:
                phi = (np.arange(n) > n // 2).astype(float)
            c = phi * d
            u = rng.normal(0, 1, n + 1)
            m = u / np.max(np.abs(u)) * np.maximum(np.r_[d[0], d], np.r_[d, d[-1]]) * rng.uniform(0.1, 2.0)
            out = np.maximum(m[1:], 0) + np.maximum(-m[:-1], 0)
            if np.any(out > 0.9 * d):
                continue
            used += 1
            pf = face_phi(d, c, m)
            m[:3] = m[-3:] = 0.0                    # closed ends: the interior's mass is kept
            dn = d + m[:-1] - m[1:]
            cn = c + m[:-1] * pf[:-1] - m[1:] * pf[1:]
            ph = cn[3:-3] / dn[3:-3]
            self.assertTrue(np.all(ph >= -1e-14) and np.all(ph <= 1 + 1e-14), trial)
            self.assertAlmostEqual(cn.sum(), c.sum(), places=12)
        self.assertGreater(used, 500)

    def test_dots_counterexample_is_refused(self):
        """Dots, 05:41 UTC, item 2: density 1 and phi 1, 0.2 coming in with phi 0 and 1.1 going
        out: the net density 0.1 is positive, but the cell sends out more than its mass."""
        d = np.ones(9)
        c = np.r_[np.zeros(4), np.ones(5)]
        m = np.zeros(10)
        m[4], m[5] = 0.2, 1.1                       # into cell 4 from the left, out on the right
        self.assertAlmostEqual(d[4] + m[4] - m[5], 0.1)
        with self.assertRaises(SendsTooMuch):
            check_donors(d, c, m, 2, 7)

    def test_adversarial_cases(self):
        """Two-sided outflow, compensated inflow, near-zero density beside a contrast of 1e6,
        exact 0 and 1 states, both orientations: bounded whenever the checks pass, and the checks
        refuse every state they should."""
        rng = np.random.default_rng(5)
        refused = passed = 0
        for trial in range(20000):
            n = 12
            kind = trial % 5
            d = np.exp(rng.normal(0, 0.7, n))
            if kind == 1:
                d[rng.integers(3, n - 3)] *= 1e-6               # a near-empty cell
            phi = rng.choice([0.0, 1.0], n) if kind == 2 else np.clip(rng.random(n) * 1.4 - 0.2, 0, 1)
            c = phi * d
            m = rng.normal(0, 1, n + 1) * np.maximum(np.r_[d[0], d], np.r_[d, d[-1]]) * rng.uniform(0.05, 1.5)
            if kind == 3:                                       # two-sided outflow from one cell
                u = rng.integers(4, n - 4)
                m[u], m[u + 1] = -abs(m[u]), abs(m[u + 1])
            if kind == 4:                                       # inflow compensating an outflow
                u = rng.integers(4, n - 4)
                m[u], m[u + 1] = abs(m[u]) + d[u], abs(m[u]) + d[u] * 0.99
            if trial % 2:
                d, c, m = d[::-1].copy(), c[::-1].copy(), -m[::-1].copy()
            m[:3] = m[-3:] = 0.0
            try:
                check_donors(d, c, m, 3, n - 3)
            except SendsTooMuch:
                refused += 1
                continue
            passed += 1
            pf = face_phi(d, c, m)
            dn = d + m[:-1] - m[1:]
            cn = c + m[:-1] * pf[:-1] - m[1:] * pf[1:]
            ph = cn[3:-3] / dn[3:-3]
            self.assertTrue(np.all(dn[3:-3] > 0), trial)
            self.assertTrue(np.all(ph >= -1e-12) and np.all(ph <= 1 + 1e-12), (trial, ph.min(), ph.max()))
        self.assertGreater(refused, 1000)
        self.assertGreater(passed, 1000)


if __name__ == "__main__":
    unittest.main()
