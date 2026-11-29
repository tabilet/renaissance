"""The phase 2 driver on synthetic models: sink creation, the B1 closures, the stop rules,
resume, start-state checks, the B3 window rates and the B2 rotation verdicts. Code
checks only (class O); no phase 1 end state is stepped here."""
import gzip
import hashlib
import json
import os
import tempfile
import unittest
from math import pi, sqrt
from unittest import mock

import numpy as np

from experiments.m17 import collapse as cl, phase2 as P2

G = cl.G


def isothermal_cloud(N=96, M=cl.MSUN, R=1e17, cs=1e4):
    m = cl.mass_grid(N, M, 1e-4*M)
    r = R*(m/M)**(1/3)
    model = cl.Collapse(r, np.zeros(N+1), np.diff(m),
                        physics=cl.Physics(eos="isothermal", sound_speed=cs, chemistry=False,
                                           radiation=False, lines=False))
    tff = sqrt(3*pi/(32*G*M/(cl.VOL*R**3)))
    return model, r, tff


def collapsed(frac=.9):
    model, r, tff = isothermal_cloud()
    W0 = model.energy()["gravitational"]
    M0 = float(np.sum(model.dm))
    while model.t < frac*tff:
        model.step()
    return model, M0, W0, r, tff


class Quiet:
    def write(self, s):
        pass

    def flush(self):
        pass


META = dict(run="synthetic", code={"collapse.py": "x"})


class Evolve(unittest.TestCase):
    def test_closures_ledger_and_records(self):
        model, M0, W0, r, tff = collapsed()
        with tempfile.TemporaryDirectory() as d, mock.patch.object(P2, "STOP_AFTER", .25*tff):
            res = P2.evolve(model, d, M0=M0, W0=W0, meta=META, sink_radius=.02*r[-1], history_every=50,
                            log=Quiet())
            self.assertEqual(res["reason"], "time_1myr")
            self.assertTrue(os.path.exists(os.path.join(d, "history.json.gz")))
            with open(os.path.join(d, "result.json")) as fh:
                self.assertEqual(json.load(fh)["reason"], "time_1myr")
            with gzip.open(os.path.join(d, "history.json.gz"), "rt") as fh:
                rows = json.load(fh)
        self.assertGreater(len(rows), 10)
        for row in rows:
            self.assertLessEqual(row["budget"]["closure"], 1e-10)
            self.assertEqual(len(row["mdot"]), len(P2.RADII))
        self.assertGreater(res["creation"]["shells"], 0)
        self.assertGreater(len(res["absorbed"]), res["creation"]["shells"]+10)
        b1 = res["b1"]
        self.assertLessEqual(b1["budget_worst"], 1e-10)
        self.assertTrue(b1["budget_within_limit"] and b1["sink_integral_within_limit"])
        self.assertLess(b1["sink_integral_relative"], 1e-12)          # by construction (README)
        self.assertLess(res["ledger_worst"], 1e-6)
        self.assertTrue(res["qualification"]["qualifies"], res["qualification"])
        masses = [a[2] for a in res["absorbed"]]
        self.assertTrue(all(b > a for a, b in zip(masses, masses[1:])))

    def test_budget_parts_sum_to_initial_mass(self):
        model, M0, W0, r, tff = collapsed()
        model.create_sink(.02*r[-1])
        b = P2.budget(model, M0)
        self.assertLessEqual(b["closure"], 1e-12)
        self.assertGreater(b["bound_infalling"], 0.)
        model.v = np.abs(model.v)+1e9                                 # everything flies apart
        b = P2.budget(model, M0)
        self.assertEqual(b["bound_infalling"], 0.)
        self.assertGreater(b["unbound"], 0.)
        self.assertLessEqual(b["closure"], 1e-12)

    def test_stop_rules(self):
        model, M0, W0, r, tff = collapsed()
        model.create_sink(.02*r[-1])
        t = model.t
        self.assertIsNone(P2.stop_reason(model, t, 0, 0.))
        self.assertEqual(P2.stop_reason(model, t-1.1e6*cl.YEAR, 0, 0.), "time_1myr")
        self.assertEqual(P2.stop_reason(model, t, P2.MAX_STEPS, 0.), "steps")
        self.assertEqual(P2.stop_reason(model, t, 0, P2.WALL_SECONDS), "wall")
        sink = model.sink_mass
        model.sink_mass = 100*cl.MSUN
        self.assertEqual(P2.stop_reason(model, t, 0, 0.), "sink_mass_100")
        model.sink_mass = sink
        model.v = np.abs(model.v)+1e9
        self.assertEqual(P2.stop_reason(model, t, 0, 0.), "no_bound_infall")

    def test_resume_matches_an_uninterrupted_run(self):
        a, M0, W0, r, tff = collapsed()
        with tempfile.TemporaryDirectory() as d0:
            a.save(os.path.join(d0, "a.npz"))
            b = cl.Collapse.load(os.path.join(d0, "a.npz"))
        kw = dict(M0=M0, W0=W0, meta=META, sink_radius=.02*r[-1], history_every=20, log=Quiet())
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            whole = P2.evolve(a, d1, max_steps=120, **kw)
            P2.evolve(b, d2, max_steps=60, **kw)
            again = P2.evolve(None, d2, max_steps=120, resume=True, **kw)
            s1 = cl.Collapse.load(os.path.join(d1, "final_state.npz"))
            s2 = cl.Collapse.load(os.path.join(d2, "final_state.npz"))
        self.assertEqual(again["resumes"], 1)
        self.assertEqual(whole["steps"], again["steps"])
        self.assertTrue(np.array_equal(s1.r, s2.r))
        self.assertEqual(s1.sink_mass, s2.sink_mass)
        self.assertEqual(whole["absorbed"], again["absorbed"])


class Start(unittest.TestCase):
    def fake_base(self, d, name, seed):
        run_dir = os.path.join(d, "runs", name)
        os.makedirs(run_dir)
        model, r, tff = isothermal_cloud(N=16)
        model.save(os.path.join(run_dir, "final_state.npz"))
        np.savez(os.path.join(run_dir, "initial.npz"), r=r, v=np.zeros(r.size), dm=model.dm)
        with open(os.path.join(run_dir, "result.json"), "w") as fh:
            json.dump(dict(seed=seed, reason="deadline_wall"), fh)
        lines = []
        for f in ("final_state.npz", "initial.npz"):
            with open(os.path.join(run_dir, f), "rb") as fh:
                lines.append(f"{hashlib.sha256(fh.read()).hexdigest()}  runs/{name}/{f}\n")
        with open(os.path.join(d, "runs", "SHA256SUMS"), "w") as fh:
            fh.writelines(lines)
        return run_dir

    def test_hash_mismatch_raises(self):
        with tempfile.TemporaryDirectory() as d:
            run_dir = self.fake_base(d, "base_512", dict(mass_msun=.06, radius_cm=3e11))
            self.assertEqual(len(P2.verify_start("base_512", d)), 2)
            with open(os.path.join(run_dir, "initial.npz"), "ab") as fh:
                fh.write(b"x")
            with self.assertRaises(ValueError):
                P2.verify_start("base_512", d)

    def test_seedless_start_is_information_only(self):
        # Plan amendment 5: a run without confirmed support restarts as information only.
        self.assertEqual(P2.SEEDLESS_START, "information_only")
        self.assertEqual(P2.SCORED, ("base_512", "base_1024"))
        with tempfile.TemporaryDirectory() as d:
            self.fake_base(d, "be_512", None)
            with mock.patch.object(P2, "SEEDLESS_START", None), self.assertRaises(SystemExit) as e:
                P2.start("be_512", os.path.join(d, "out"), base=d)
            self.assertIn("no confirmed support", str(e.exception))

    def test_only_plan_runs(self):
        self.assertEqual(P2.RUNS, ("base_256", "base_512", "base_1024", "be_512"))
        with self.assertRaises(SystemExit):
            P2.start("cia_lo_512", "unused")

    def test_initial_gravity_matches_a_fresh_model(self):
        model, r, tff = isothermal_cloud(N=32)
        initial = dict(r=r, v=np.zeros(r.size), dm=model.dm)
        self.assertEqual(P2.initial_gravity(initial), model.energy()["gravitational"])

    def test_committed_start_states_and_amended_code(self):
        for name in P2.RUNS:
            self.assertEqual(len(P2.verify_start(name)), 2, name)
        self.assertTrue(P2.code_hashes()["collapse.py"].startswith(P2.AMENDED_COLLAPSE))


class Scoring(unittest.TestCase):
    def test_window_rates_of_a_steady_sink(self):
        rate = 2e-3                                                   # Msun/yr
        t = np.linspace(0., 1.5e4, 3001)*cl.YEAR
        m = (.05+rate*t/cl.YEAR)*cl.MSUN
        absorbed = [(i, ti, mi) for i, (ti, mi) in enumerate(zip(t, m))]
        w = P2.window_rates(absorbed)
        self.assertAlmostEqual(w["0.1-1"]/rate, 1., delta=1e-9)
        self.assertAlmostEqual(w["1-10"]/rate, 1., delta=1e-9)
        self.assertIsNone(w["10-42.5"])                              # never reached: missing

    def test_rotation_verdicts_scale_as_v_squared(self):
        N = 20
        dm = np.full(N, cl.MSUN)
        r = np.linspace(0, 1e17, N+1)
        j1 = cl.specific_angular_momentum(r, None, 1e5/r[-1])
        initial = {"dm": dm, "j_0kms": 0*j1, "j_1kms": j1, "j_4kms": 4*j1}
        absorbed = [(i, float(i), (i+1)*cl.MSUN) for i in range(N)]
        m_edge = np.r_[0., np.cumsum(dm)]
        k = 5                                                         # shells 0..4 reach the horizon
        mc = .5*(m_edge[:k]+m_edge[1:k+1])
        rc1 = float(np.max(j1[:k]**2/(G*mc)))
        out = P2.rotation_verdicts(absorbed, initial, seed_radius_cm=rc1*2, horizon_msun=5.)
        self.assertEqual(out["shells"], 5)
        self.assertEqual(out["0"]["verdict"], "spherical applies")
        self.assertEqual(out["1"]["verdict"], "spherical applies")
        self.assertEqual(out["4"]["verdict"], "a disk forms; spherical tracks do not apply")
        self.assertAlmostEqual(out["4"]["over_seed_radius"], 8., delta=1e-9)
        self.assertAlmostEqual(out["largest_v_edge_kms_spherical"], sqrt(2), delta=1e-9)

    def test_score(self):
        b1 = dict(budget_within_limit=True, sink_integral_within_limit=True, rate_recorded_to_stop=True)
        yr = cl.YEAR

        def res(name, rate):
            t = np.linspace(0, 3e5, 3001)*yr
            return dict(run=name, b1=b1, absorbed=[(i, ti, (.05+rate*ti/yr)*cl.MSUN) for i, ti in enumerate(t)])
        s = P2.score([res("base_256", 1.5e-4), res("base_512", 1e-4), res("base_1024", 1.1e-4)])
        self.assertTrue(s["b1"]["passes"])
        w = s["b3_sink_windows"]["1-10"]
        self.assertAlmostEqual(w["relative_difference_512_1024"], 1/11, delta=1e-6)
        self.assertTrue(w["within_tolerance"])
        self.assertAlmostEqual(w["relative_difference_256_512"], .5, delta=1e-6)
        self.assertTrue(s["sink_rate_resolution_limited"])           # 10-42.5 is missing
        bad = dict(b1, budget_within_limit=False)
        s = P2.score([dict(res("base_512", 1e-4), b1=bad), res("base_1024", 1e-4)])
        self.assertFalse(s["b1"]["passes"])
        s = P2.score([dict(res("base_512", 1e-4), qualification=dict(qualifies=False)), res("base_1024", 1e-4)])
        self.assertFalse(s["b1"]["passes"])                           # an unqualified run is not scored
        self.assertIsNone(s["b3_sink_windows"]["1-10"]["values"]["base_512"])


if __name__ == "__main__":
    unittest.main()
