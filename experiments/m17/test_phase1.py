"""The phase 1 record: hash checks, the qualification rule, the rotation numbers, and
the committed phase1-results.json against a fresh summary. Code checks only."""
import gzip
import hashlib
import json
import os
import tempfile
import unittest
from types import SimpleNamespace

import numpy as np

from experiments.m17 import collapse as cl, phase1 as P


def good_state(N=8):
    eq = np.r_[np.ones(N//2, bool), np.zeros(N-N//2, bool)]
    s = SimpleNamespace(**{a: np.ones(N) for a in cl.Collapse._ARRAYS})
    s.r = np.linspace(0., 1., N+1)
    s.m_edge = np.linspace(0., 1., N+1)
    s.dual = np.ones(N+1)
    s.v = np.zeros(N+1)
    s.equilibrium = eq
    s.saha_forced = np.zeros(N, bool)
    s.y = np.where(eq, 1., np.nan)
    s.sink_mass = 0.
    return s


class Qualification(unittest.TestCase):
    def test_rule(self):
        ok = dict(ledger_worst=1e-7)
        s = good_state()
        dm = s.dm.copy()
        self.assertTrue(P.qualify(ok, s, dm)["qualifies"])          # NaN warm start on kinetic shells only
        self.assertFalse(P.qualify(dict(ledger_worst=2e-2), s, dm)["qualifies"])
        for name, spoil in (("T", lambda t: t.T.__setitem__(2, np.nan)),
                            ("y", lambda t: t.y.__setitem__(0, np.nan)),          # an equilibrium shell
                            ("r", lambda t: t.r.__setitem__(3, t.r[5])),           # crossed shells
                            ("dm", lambda t: t.dm.__setitem__(1, 2.))):
            t = good_state()
            spoil(t)
            q = P.qualify(ok, t, dm)
            self.assertFalse(q["qualifies"], name)
        t = good_state()
        t.sink_mass = 1.
        self.assertFalse(P.qualify(ok, t, dm)["qualifies"])


class Rotation(unittest.TestCase):
    def test_thin_shell_limit_of_a_uniform_sphere(self):
        # uniform sphere, rigid rotation: a thin shell at r has j = (2/3) Omega r^2 and
        # m = M (r/R)^3, so j^2 / (G m) = (4/9) Omega^2 R^3 r / (G M)
        M, R, N, k = 1e37, 1e19, 4000, 2000
        r = np.linspace(0., R, N+1)
        dm = M*np.diff(r**3)/R**3
        initial = dict(dm=dm)
        for v in (0., 1., 4.):
            initial[f"j_{v:g}kms"] = cl.specific_angular_momentum(r, None, v*1e5/R)
        rk = .5*(r[k-1]+r[k])
        expect = 4/9*(4e5/R)**2*R**3*rk/(cl.G*M)
        out = P.rotation(dict(shells=k, radius_cm=expect/16.), initial)
        self.assertEqual(out["0"]["max_centrifugal_radius_cm"], 0.)
        self.assertAlmostEqual(out["4"]["max_centrifugal_radius_cm"]/expect, 1., delta=1e-3)
        self.assertAlmostEqual(out["1"]["max_centrifugal_radius_cm"]*16/out["4"]["max_centrifugal_radius_cm"], 1.,
                               delta=1e-12)
        self.assertAlmostEqual(out["v_edge_kms_at_seed_radius"], 1., delta=2e-3)


class Verify(unittest.TestCase):
    def test_hashes(self):
        with tempfile.TemporaryDirectory() as base:
            os.makedirs(os.path.join(base, "runs", "a"))
            plain, hist = b"plain", b'[{"t": 0}]'
            with open(os.path.join(base, "runs", "a", "x.txt"), "wb") as fh:
                fh.write(plain)
            with gzip.open(os.path.join(base, "runs", "a", "history.json.gz"), "wb") as fh:
                fh.write(hist)
            sums = os.path.join(base, "runs", "SHA256SUMS")
            with open(sums, "w") as fh:
                for data, path in ((plain, "runs/a/x.txt"), (hist, "runs/a/history.json"), (b"", "runs/a/gone")):
                    fh.write(f"{hashlib.sha256(data).hexdigest()}  {path}\n")
            self.assertEqual(P.verify(base), {"runs/a/x.txt": "ok", "runs/a/history.json": "ok",
                                              "runs/a/gone": "not copied"})
            with open(os.path.join(base, "runs", "a", "x.txt"), "wb") as fh:
                fh.write(b"changed")
            with self.assertRaises(ValueError):
                P.verify(base)


class CommittedRecord(unittest.TestCase):
    def test_phase1_results_match_the_run_records(self):
        with open(P.RESULTS) as fh:
            committed = json.load(fh)
        self.assertEqual(json.loads(json.dumps(P.summarize())), committed)


if __name__ == "__main__":
    unittest.main()
