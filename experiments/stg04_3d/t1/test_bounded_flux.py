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
                     "float c = 0.5*(a + b), m2 = 2*((fabs(a) < fabs(b)) ? a : b);",
                     "s = (fabs(c) < fabs(m2)) ? c : m2;",
                     "float nu = fabs(m[i])/d[u];",
                     "float pf = pu + ((m[i] >= 0) ? 0.5 : -0.5)*(1 - nu)*s;",
                     "f[i] = m[i]*dx[i]*pf;",
                     "if (nfloorcol == 1 && FloorHistoryBoundedColour)"):
            self.assertIn(line, text)
        self.assertIn("FloorHistoryBoundedColour        = 0;", text)     # off unless asked for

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


if __name__ == "__main__":
    unittest.main()
