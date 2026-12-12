"""M20 acting recheck code (recheck-plan.json). At scale 1 the opacities, the labels and the run
loop are M19's bit for bit; at the bounds only the H- free-free term above 10,080 K changes.
Code checks only, on short runs and synthetic states; they are not physical evidence."""
import json
import os
import pickle
import tempfile
import unittest

import numpy as np

from experiments.m17 import opacity as op
from experiments.m19 import collapse as cl19, opacity as o19, run as rn, vec as v19
from experiments.m20 import collapse as cl, opacity as o, recheck as rc

STEPS = 40
HOT = np.array([2e3, 5e3, 9e3, 1e4, 10080., 10080.5, 1.05e4, 1.5e4, 3e4, 1e5, 3e5])
LOGN = np.array([12., 16., 19., 21., 23.])


def lte(n, T):
    c, _ = v19.composition(n, T)
    return c


class Treatment(unittest.TestCase):
    def test_factor(self):
        f = o.hm_ff_factor(HOT, 10.)
        np.testing.assert_array_equal(f, np.where(HOT > 10080., 10., 1.))
        self.assertEqual(o.T_FIT_MAX, op.HM_FF_T_RANGE[1])
        self.assertEqual(o.BOUNDS, (0., 10.))

    def test_planck_central_is_m19(self):
        for logn in LOGN:
            n = np.full(HOT.size, 10**logn)
            c = lte(n, HOT)
            np.testing.assert_array_equal(o.planck_mean(n, HOT, c), o19.planck_mean(n, HOT, c))

    def test_planck_bounds_scale_only_hm_ff_above_fit(self):
        for logn in (16., 21.):
            n = np.full(HOT.size, 10**logn)
            c = lte(n, HOT)
            base = o19.planck_mean(n, HOT, c)
            lo, hi = o.planck_mean(n, HOT, c, scale=0.), o.planck_mean(n, HOT, c, scale=10.)
            below = HOT <= 10080.
            np.testing.assert_array_equal(lo[below], base[below])
            np.testing.assert_array_equal(hi[below], base[below])
            for j in np.flatnonzero(~below):
                m = o19.means(n[j], HOT[j], {k: v[j] for k, v in c.items()})
                term = m["share_P"]["hm_ff"]*m["kappa_P"]       # the term by direct quadrature
                if term < 1e-6*base[j]:
                    continue
                self.assertAlmostEqual((base[j]-lo[j])/term, 1., delta=.02)
                self.assertAlmostEqual((hi[j]-base[j])/term, 9., delta=.18)

    def test_rosseland_column(self):
        for T in (5e3, 1e4, 1.0116e4, 2e4, 1e5):
            ref = o19._rosseland_column(T, o19._ROSS_LOGN, 1.)
            np.testing.assert_array_equal(o._rosseland_column(T, o19._ROSS_LOGN, 1., 1.), ref)
            lo = o._rosseland_column(T, o19._ROSS_LOGN, 1., 0.)
            hi = o._rosseland_column(T, o19._ROSS_LOGN, 1., 10.)
            if T <= 10080.:
                np.testing.assert_array_equal(lo, ref)
                np.testing.assert_array_equal(hi, ref)
            else:
                self.assertTrue(np.all(lo <= ref) and np.all(hi >= ref))
                self.assertTrue(np.any(hi > ref))

    def test_rosseland_central_is_m19(self):
        for logn in LOGN:
            n = np.full(HOT.size, 10**logn)
            np.testing.assert_array_equal(o.rosseland_mean(n, HOT), o19.rosseland_mean(n, HOT))

    def test_means(self):
        for T in (8e3, 1.2e4, 3e4):
            n = 1e19
            c = {k: v[0] for k, v in lte(np.array([n]), np.array([T])).items()}
            ref = o19.means(n, T, c)
            self.assertEqual(repr(o.means(n, T, c)), repr(ref))
            lo, hi = o.means(n, T, c, scale=0.), o.means(n, T, c, scale=10.)
            if T <= 10080.:
                self.assertEqual(repr(lo), repr(ref))
                self.assertEqual(repr(hi), repr(ref))
            else:
                self.assertEqual(lo["share_P"]["hm_ff"], 0.)
                self.assertGreater(hi["share_P"]["hm_ff"], ref["share_P"]["hm_ff"])
                self.assertLess(hi["kappa_R"]/ref["kappa_R"], 10.)

    def test_counted_out_of_range(self):
        self.assertEqual(o.counted_out_of_range(2e4, "m19"), o19.out_of_range(2e4))
        self.assertNotIn("hm_ff", o.counted_out_of_range(2e4, "m20"))
        self.assertIn("cia", o.counted_out_of_range(2e4, "m20"))
        self.assertIn("hm_ff", o.counted_out_of_range(1e3, "m20"))
        self.assertEqual(o.counted_out_of_range(5e3, "m20"), o19.out_of_range(5e3))
        with self.assertRaises(ValueError):
            o.counted_out_of_range(5e3, "other")


class Model(unittest.TestCase):
    def hot(self, scale):
        start = cl19.pilot_cloud(64)
        m = cl.build(start, host=rn.host("acting"), hm_ff_scale=scale)
        m.T = np.geomspace(3e3, 2e5, m.T.size)
        return m

    def test_opacities_central_is_m19(self):
        m = self.hot(1.)
        ref = cl19.build(cl19.pilot_cloud(64), host=rn.host("acting"))
        ref.T = m.T.copy()
        n = m.density()/cl19.eos.MASS_PER_H
        for a, b in zip(m.opacities(n, slice(0, None)), ref.opacities(n, slice(0, None))):
            np.testing.assert_array_equal(a, b)
        self.assertEqual(m.limitations(), ref.limitations())

    def test_bounds_change_only_hot_shells(self):
        n = self.hot(1.).density()/cl19.eos.MASS_PER_H
        base = self.hot(1.).opacities(n, slice(0, None))
        cold = self.hot(1.).T <= 10080.
        for s in o.BOUNDS:
            kP, kR = self.hot(s).opacities(n, slice(0, None))
            np.testing.assert_array_equal(kP[cold], base[0][cold])
            self.assertTrue(np.all(kP[~cold] <= base[0][~cold]) if s == 0. else np.all(kP[~cold] >= base[0][~cold]))
            # the Rosseland table's switch spreads over the one 10,000-10,116 K cell (plan treatment)
            low = self.hot(1.).T < 1e4
            np.testing.assert_array_equal(kR[low], base[1][low])

    def test_scale_survives_save_and_load(self):
        m = self.hot(10.)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.npz")
            m.save(p)
            self.assertEqual(cl.Collapse.load(p).hm_ff_scale, 10.)

    def test_m19_state_loads_at_scale_one(self):
        path = os.path.join(rn.HERE, "runs", "acting_2048", "final_state.npz")
        self.assertEqual(cl.Collapse.load(path).hm_ff_scale, 1.)


class M19SeedLabels(unittest.TestCase):
    def test_reproduces_acting_2048_labels(self):
        """M20's code at scale 1, on M19's saved acting_2048 final state, gives the seed's recorded
        reasons under M19's rule exactly (plan runs.central_reuse). M19's rule only: the M20 rule's
        fraction is a recheck quantity, computed at scoring."""
        with open(rc.M19_ACTING_2048) as fh:
            r = json.load(fh)
        m = cl.Collapse.load(os.path.join(rn.HERE, "runs", "acting_2048", "final_state.npz"))
        why = m.limitations(range(r["seed"]["shells"]), rule="m19")
        self.assertEqual({str(j): w for j, w in enumerate(why) if w}, r["seed"]["model_limited_reasons"])


class Driver(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = lambda tag: os.path.join(cls.tmp.name, tag)
        spec = lambda N, s: dict(setting="acting", N=N, hm_ff_scale=s, wall_hours=48)
        cls.spec = staticmethod(spec)
        with open(os.devnull, "w") as q:
            cls.m19 = rn.run("acting_1024", d("m19"), max_steps=STEPS, log=q)
            cls.m20 = rc.run("acting_1024", d("m20"), spec=spec(1024, 1.), max_steps=STEPS, log=q)
            cls.x10 = rc.run("x10", d("x10"), spec=spec(512, 10.), max_steps=STEPS, log=q)
            rc.run("x10", d("half"), spec=spec(512, 10.), max_steps=STEPS//2, log=q)
            cls.resumed = rc.run("x10", d("half"), resume=True, spec=spec(512, 10.), max_steps=STEPS, log=q)
        cls.root = cls.tmp.name

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def d(self, tag):
        return os.path.join(self.root, tag)

    def same(self, a, b, ta, tb, history=True):
        self.assertEqual(json.dumps(a["central"]), json.dumps(b["central"]))
        self.assertEqual((a["t_s"], a["steps"], a["reason"]), (b["t_s"], b["steps"], b["reason"]))
        x, y = (np.load(os.path.join(self.d(t), "final_state.npz")) for t in (ta, tb))
        for k in ("r", "v", "T", "x2", "xe", "y1", "y2", "xm"):
            np.testing.assert_array_equal(x[k], y[k])
        if not history:      # a resumed run's history holds the stop row of its first part
            return
        with open(os.path.join(self.d(ta), "history.json")) as fa, open(os.path.join(self.d(tb), "history.json")) as fb:
            ha, hb = json.load(fa), json.load(fb)
        strip = lambda h: [{k: v for k, v in row.items() if k != "wall"} for row in h]
        self.assertEqual(strip(ha), strip(hb))

    def test_central_is_run_run(self):
        self.same(self.m19, self.m20, "m19", "m20")
        self.assertEqual(self.m20["plan_sha256"], rc.plan_hash())
        self.assertIn("m20/opacity.py", self.m20["code"])

    def test_bound_runs(self):
        self.assertEqual(self.x10["steps"], STEPS)
        self.assertTrue(self.x10["qualifies"])
        self.assertEqual(self.x10["spec"]["hm_ff_scale"], 10.)

    def test_resume(self):
        self.assertEqual(self.resumed["resumes"], 1)
        self.same(self.x10, self.resumed, "x10", "half", history=False)

    def test_resume_refusals(self):
        with open(os.devnull, "w") as q:
            with self.assertRaises(SystemExit):        # another name
                rc.run("x0", self.d("half"), resume=True, spec=self.spec(512, 10.), max_steps=STEPS, log=q)
            with self.assertRaises(SystemExit):        # another spec
                rc.run("x10", self.d("half"), resume=True, spec=self.spec(512, 0.), max_steps=STEPS, log=q)
            with self.assertRaises(SystemExit):        # a fresh start over an existing checkpoint
                rc.run("x10", self.d("half"), spec=self.spec(512, 10.), max_steps=STEPS, log=q)

    def test_deadline_end_is_never_resumed(self):
        with tempfile.TemporaryDirectory() as d, open(os.devnull, "w") as q:
            spec = dict(self.spec(512, 10.), wall_hours=0)      # the spec's own wall limit, reached at once
            rc.run("x10", d, spec=spec, log=q)
            with open(os.path.join(d, "checkpoint.pkl"), "rb") as fh:
                self.assertEqual(pickle.load(fh)["ended"], "deadline_wall")
            with self.assertRaises(SystemExit):
                rc.run("x10", d, resume=True, spec=spec, log=q)


class Score(unittest.TestCase):
    CENTRAL = dict(mass_msun=1., radius_cm=1e11, m20_fraction=.05, m19_reasons_reproduced=True)

    def write(self, root, name, mass, radius, *, reason="confirmed_support", qualifies=1.0, frac=.02):
        os.makedirs(os.path.join(root, name))
        seed = None if mass is None else dict(mass_msun=mass, radius_cm=radius, model_limited_mass_fraction=.9,
                                              m20_rule=dict(model_limited_mass_fraction=frac))
        r = dict(run=name, spec=rc.RUNS[name], plan_sha256=rc.plan_hash(), reason=reason, qualifies=qualifies,
                 resumes=0, seed=seed)
        with open(os.path.join(root, name, "result.json"), "w") as fh:
            json.dump(r, fh)

    def score(self, x0=(1.05, 1.08e11), x10=(.92, 9.5e10), hi=(1.1, 1.1e11), **kw):
        with tempfile.TemporaryDirectory() as d:
            self.write(d, "acting_2048_x0", *x0)
            self.write(d, "acting_2048_x10", *x10)
            self.write(d, "acting_3072", *hi, **kw)
            return rc.score(d, central=dict(self.CENTRAL))

    def test_pass(self):
        s = self.score()
        self.assertTrue(s["sensitivity"]["passes"])
        self.assertTrue(s["convergence"]["within"])
        self.assertTrue(s["requalified"])

    def test_bound_moves_seed(self):
        s = self.score(x10=(.85, 1e11))
        self.assertFalse(s["sensitivity"]["passes"])
        self.assertFalse(s["m20_rule_applies"])
        self.assertFalse(s["requalified"])

    def test_bound_without_seed(self):
        s = self.score(x0=(None, None))
        self.assertFalse(s["sensitivity"]["by_run"]["acting_2048_x0"]["evaluable"])
        self.assertFalse(s["requalified"])

    def test_not_converged(self):
        s = self.score(hi=(1.4, 1e11))
        self.assertTrue(s["sensitivity"]["passes"])
        self.assertFalse(s["convergence"]["within"])
        self.assertFalse(s["requalified"])

    def test_high_resolution_censored(self):
        s = self.score(hi=(None, None), reason="deadline_wall")
        self.assertFalse(s["convergence"]["evaluable"])
        self.assertFalse(s["requalified"])

    def test_still_model_limited(self):
        s = self.score(frac=.2)
        self.assertTrue(s["sensitivity"]["passes"] and s["convergence"]["within"])
        self.assertFalse(s["requalified"])

    def test_foreign_result_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for name in rc.RUNS:
                self.write(d, name, 1., 1e11)
            p = os.path.join(d, "acting_3072", "result.json")
            with open(p) as fh:
                r = json.load(fh)
            r["plan_sha256"] = "0"*64
            with open(p, "w") as fh:
                json.dump(r, fh)
            with self.assertRaises(SystemExit):
                rc.score(d, central=dict(self.CENTRAL))


class Stall(unittest.TestCase):
    def test_acting_1024_from_saved_records(self):
        from experiments.m20 import stall
        a, b = (stall.windows(r) for r in stall.RUNS)
        self.assertEqual(a["reason"], "deadline_wall")
        self.assertEqual([round(x["max_crossings"], 3) for x in a["windows"]], [.956, .577])
        self.assertEqual(a["windows"][-1]["last_step"], 1_000_000)
        self.assertFalse(a["last_support_test"]["qualifies"])
        self.assertGreater(a["last_support_test"]["inner_max_mach"], .25)
        self.assertEqual(b["reason"], "confirmed_support")
        self.assertEqual(len(b["windows"]), 1)


class Plan(unittest.TestCase):
    def test_plan_matches_code(self):
        with open(rc.PLAN) as fh:
            p = json.load(fh)
        self.assertEqual(p["treatment"]["bounds"], list(o.BOUNDS))
        self.assertEqual(p["treatment"]["central"], o.CENTRAL)
        for name, spec in rc.RUNS.items():
            self.assertEqual(p["runs"][name], {k: spec[k] for k in ("N", "hm_ff_scale", "wall_hours")})
        for path, sha in p["preserved"]["inputs_sha256"].items():
            self.assertEqual(rc.sha256(os.path.join(rn.ROOT, path)), sha)


if __name__ == "__main__":
    unittest.main()
