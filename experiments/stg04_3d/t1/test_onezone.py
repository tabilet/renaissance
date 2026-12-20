"""The one-zone Grackle code (t1/onezone.py; step 0's run sheet and the table-free cooling check)
on synthetic driver output: nothing here runs Grackle."""
import math
import os
import stat
import sys
import tempfile
import unittest

import numpy as np

from experiments.stg04_3d.inputs import h2_history as h2
from experiments.stg04_3d.t1 import onezone as O


def history():
    z = np.expm1(np.linspace(math.log1p(1500), math.log1p(10), 1000))
    return h2.History(z=z, x_e=2e-4 * np.ones_like(z), T_gas=2.7255 * (1 + z) * 0.5)


def out_of(**cols):
    n = len(next(iter(cols.values())))
    base = {c: np.zeros(n) for c in O.COLUMNS}
    base.update({k: np.asarray(v, float) for k, v in cols.items()})
    return base


class Tables(unittest.TestCase):
    def test_m12_fixtures_are_the_archived_ramps(self):
        for name, ramp in O.FIXTURES.items():
            fx = O.m12_fixture(name)
            self.assertEqual(fx["ramp_myr"], ramp)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.json.gz")
            with open(O.M12_ARCHIVE, "rb") as f, open(p, "wb") as g:
                g.write(f.read() + b"x")
            with self.assertRaises(ValueError):
                O.m12_fixture("baseline", p)

    def test_the_mean_history_grid(self):
        rows, judged = O.mean_rows(history())
        self.assertEqual(len(rows), 376)
        self.assertEqual(judged, {150.0: 58, 100.0: 139, 60.0: 240, 30.0: 376})
        for z, i in judged.items():
            self.assertAlmostEqual(rows[i - 1][2], z, places=9)
        t = [r[0] for r in rows]
        self.assertTrue(all(b > a for a, b in zip(t, t[1:])))
        rows2, j2 = O.mean_rows(history(), sub=2)
        self.assertEqual(len(rows2), 752)
        self.assertEqual(j2[30.0], 752)
        self.assertAlmostEqual(rows2[-1][0] / rows[-1][0], 1.0, places=9)
        bg = h2.Background()
        self.assertAlmostEqual(rows[-1][1], float(bg.n_H(30.0)))
        self.assertTrue(all(r[3] == -1.0 and r[4] == 0.0 for r in rows))
        rp, _ = O.mean_rows(history(), rates=True, prescribed=True)
        self.assertGreater(rp[0][3], 0)
        self.assertGreater(rp[0][4], 0)

    def test_the_compression_grid(self):
        for name, ramp in O.FIXTURES.items():
            for sub in (1, 2, 4):
                rows, j = O.compression_rows(name, sub=sub)
                self.assertEqual(len(rows), j["hold_end"])
                self.assertAlmostEqual(rows[j["ramp_end"] - 1][0] / O.MYR, ramp, places=9)
                self.assertAlmostEqual(rows[j["ramp_plus_1"] - 1][0] / O.MYR, ramp + 1, places=9)
                self.assertEqual(rows[j["ramp_end"] - 1][1], O.N_END)
                self.assertTrue(all(r[2] == O.Z_FIXTURE for r in rows))
        rows, j = O.compression_rows("baseline", prescribed=True)
        self.assertTrue(all(r[3] > 0 for r in rows))

    def test_the_parameters_are_the_runs(self):
        t = O.params_text(O.mean_start(history(), O.SEED))
        for k, v in (("HydrogenFractionByMass", "0.755"), ("primordial_chemistry", "2"),
                     ("UVbackground", "0"), ("metal_cooling", "0"), ("h2_on_dust", "0")):
            self.assertIn(f"grackle.{k} {v}\n", t)
        self.assertIn("driver.rate_conversion 1", t)
        start = O.compression_start(out_of(x_HII=[1, 2e-4], x_HM=[0, 1e-12], x_H2=[0, 3e-6],
                                           x_H2II=[0, 1e-14]))
        self.assertEqual((start["nH"], start["T"], start["x_H2"]), (3.0, 300.0, 3e-6))


class Observable(unittest.TestCase):
    def cool(self, e, ton, toff):
        u = O.UNITS["time"]
        return O.h2_line_cooling(out_of(e_code=[e / O.VELOCITY_UNITS ** 2], tcool_on_code=[ton / u],
                                        tcool_off_code=[toff / u]))

    def test_sign_and_guard(self):
        r = self.cool(1.0, -1.0, -2.0)                  # net cooling, H2 adds to it
        self.assertTrue(r["resolved"][0])
        self.assertAlmostEqual(r["L"][0], 0.5)
        self.assertAlmostEqual(r["t_h2"][0], 2.0)
        r = self.cool(1.0, 2.0, 1.0)                    # net heating, less with H2 cooling
        self.assertTrue(r["resolved"][0])
        self.assertAlmostEqual(r["L"][0], 0.5)
        self.assertFalse(self.cool(1.0, -2.0, -1.0)["resolved"][0])      # the wrong sign
        self.assertFalse(self.cool(1.0, -1.0, -1.0 * (1 + 1e-12))["resolved"][0])  # lost
        for bad in ((0.0, -1.0, -2.0), (1.0, 0.0, -2.0), (1.0, float("nan"), -2.0)):
            self.assertFalse(self.cool(*bad)["resolved"][0], bad)


class Labels(unittest.TestCase):
    def test_entries_and_endpoint(self):
        x = [1e-6] * 5
        never = O.labels(out_of(T=[300, 350, 390, 300, 200], x_H2=x), 0, 4)
        self.assertTrue(never["start_cold"])
        self.assertFalse(never["T_entry"])
        back = O.labels(out_of(T=[300, 500, 900, 450, 380], x_H2=[1e-6, 1e-5, 9e-5, 1e-4, 2e-4]), 0, 4)
        self.assertTrue(back["T_entry"] and back["x_entry"] and back["cooled"])
        exact = O.labels(out_of(T=[300] * 3, x_H2=[5e-5, 1e-4, 1e-4]), 0, 2)
        self.assertTrue(exact["x_entry"])
        start_mol = O.labels(out_of(T=[300] * 3, x_H2=[2e-4] * 3), 0, 2)
        self.assertTrue(start_mol["start_molecular"])
        self.assertFalse(start_mol["x_entry"])


def arm(x=1e-5, t=1e10, resolved=True, conv=True, cooled=None):
    v = {"z30": {"x_H2": x, "T": 20.0, "x_e": 2e-4, "t_H2": t, "resolved": resolved}}
    a = {"values": v, "converged": conv}
    if cooled is not None:
        a["labels"] = {"cooled": cooled, "T_entry": False, "x_entry": False}
    return a


class Rule(unittest.TestCase):
    def arms(self, **over):
        a = {(s, r): arm() for s in O.SEEDS for r in (False, True)}
        a.update(over)
        return a

    def test_nothing_material(self):
        r = O.compare(self.arms())
        self.assertFalse(r["to_peter"])

    def test_exactly_one_and_a_half_is_not_material_and_above_is(self):
        k = (O.SEED, True)
        self.assertFalse(O.compare(self.arms(**{str(k): None}) if False else
                                   {**self.arms(), k: arm(x=1.5e-5)})["material"])
        r = O.compare({**self.arms(), k: arm(x=1.5000001e-5)})
        self.assertTrue(r["material"] and r["to_peter"])
        r = O.compare({**self.arms(), k: arm(t=1.6e10)})
        self.assertEqual(r["material"][0]["quantity"], "t_H2")

    def test_unresolved_never_negative(self):
        for bad in (arm(x=0.0), arm(x=float("nan")), arm(resolved=False), arm(conv=False)):
            r = O.compare({**self.arms(), (O.SEED, False): bad})
            self.assertTrue(r["unresolved"] and r["to_peter"])

    def test_a_label_change_is_material(self):
        a = {k: arm(cooled=True) for k in self.arms()}
        a[(O.SEEDS[0], False)] = arm(cooled=False)
        self.assertEqual(O.compare(a)["material"][0]["label"], "cooled")

    def test_convergence(self):
        def run(x, lab=None, res=True):
            return {"values": {"p": {"x_H2": x, "T": 10.0, "x_e": 1e-4, "t_H2": 5.0, "resolved": res}},
                    "labels": lab}
        self.assertTrue(O.converged([run(1.1), run(1.0005), run(1.0)]))
        self.assertFalse(O.converged([run(1.1), run(1.002), run(1.0)]))
        self.assertFalse(O.converged([run(1.0, {"a": 1}), run(1.0), run(1.0)]))
        self.assertFalse(O.converged([run(1.0, res=False), run(1.0), run(1.0)]))


class Controls(unittest.TestCase):
    def k27_runs(self, k=1e-2, n=1000, bad=None):
        on = []
        for s in (1, 2, 4):
            t = np.linspace(0, 3 / k, n * s + 1)
            on.append(out_of(t_s=t, x_HM=1e-8 * np.exp(-k * t), x_e=1e-12 + 1e-8 * (1 - np.exp(-k * t))))
        t = np.linspace(0, 3 / k, n + 1)
        off = out_of(t_s=t, x_HM=1e-8 * np.ones_like(t))
        form = out_of(t_s=t, x_HM=1e-15 * t / t[-1], x_e=(1e-8 + 1e-12) * np.ones_like(t))
        return on, off, form

    def test_k27(self):
        on, off, form = self.k27_runs()
        self.assertTrue(O.control_k27(on, off, form, 1e-2)["verdict"])
        self.assertFalse(O.control_k27(on, off, form, 1.1e-2)["verdict"])     # another rate
        off2 = dict(off, x_HM=off["x_HM"] * np.linspace(1, 0.99, len(off["x_HM"])))
        self.assertIsNone(O.control_k27(on, off2, form, 1e-2)["verdict"])     # other losses
        form2 = dict(form, x_e=form["x_e"] * 0.5)
        self.assertIsNone(O.control_k27(on, off, form2, 1e-2)["verdict"])     # weak witness

    def k28(self, S=2e-6, D=1e-9, factor=(1, 2), honoured=True):
        def run(k):
            h = S / (D + k)
            return out_of(x_H2II=[0.0, h], S=[S, S], D=[D, D], x_HI=[1, 1], x_HII=[1e-4, 1e-4],
                          x_HM=[0, 1e-25], x_H2=[1e-6, 1e-6], x_e=[1e-4, 1e-4])
        zero = run(0.0)
        planted = {f: run(f * D if honoured else 0.0) for f in factor}
        return zero, planted

    def test_k28(self):
        zero, planted = self.k28()
        self.assertTrue(O.control_k28(zero, planted)["verdict"])
        zero, ignored = self.k28(honoured=False)                 # ignored or not converted
        self.assertFalse(O.control_k28(zero, ignored)["verdict"])
        zero, planted = self.k28()
        planted[1]["x_HII"] = np.array([1e-4, 1.1e-4])
        self.assertIn("drifted", O.control_k28(zero, planted)["why"])
        zero, planted = self.k28(S=1e-30)
        self.assertIn("floor", O.control_k28(zero, planted)["why"])

    def test_work(self):
        n = np.array([3.0, 30.0, 300.0])
        e = 1e-4 * (n / 3.0) ** (2 / 3)
        mu = 1.0 / O.X / (1 + 0.0811)            # neutral H and He per H nucleus
        T = (O.GAMMA - 1) * mu * O.M_H * e * O.VELOCITY_UNITS ** 2 / O.K_B
        out = out_of(nH=n, e_code=e, T=T, x_HI=[1] * 3, x_HeI=[(1 - O.X) / O.X / 4] * 3,
                     x_H2=[1e-6] * 3)
        out["x_HeI"] = np.full(3, 0.0811)
        r = O.control_work(out)
        self.assertTrue(r["verdict"])
        self.assertTrue(r["eos_consistency"])
        out2 = dict(out, e_code=e * np.array([1, 1, 1.001]))
        self.assertFalse(O.control_work(out2)["verdict"])


class Listing(unittest.TestCase):
    TEXT = ("Initializing\nGrackle run-time parameters:\n"
            "use_grackle                       = 1\n"
            "primordial_chemistry              = 2\n"
            "HydrogenFractionByMass            = 0.755\n"
            "grackle_data_file                 = (null)\n"
            "UVbackground                      = 0\n"
            "metal_cooling                     = 0\n\nnext\n")

    def test_listing_table_and_enzo(self):
        L = O.parameter_listing(self.TEXT)
        self.assertEqual(L["HydrogenFractionByMass"], "0.755")
        self.assertTrue(O.no_table_read(self.TEXT, L)["verdict"])
        self.assertFalse(O.no_table_read(self.TEXT + "Reading Cloudy Cooling dataset.\n", L)["verdict"])
        self.assertTrue(O.same_parameters(L, dict(L))["verdict"])
        self.assertFalse(O.same_parameters(L, dict(L, HydrogenFractionByMass="0.76"))["verdict"])
        with self.assertRaises(ValueError):
            O.parameter_listing("no listing")


class Check(unittest.TestCase):
    def runs(self, cooling=True):
        out = []
        for sub in (1, 2, 4):
            rows, j = O.compression_rows("baseline", sub=sub)
            t = np.array([0.0] + [r[0] for r in rows])
            n = np.array([3.0] + [r[1] for r in rows])
            tc = -50.0 * O.MYR / O.UNITS["time"]                     # constant code cooling time
            e = 1e-3 * (n / 3.0) ** (2 / 3)
            tr = j["ramp_end"]
            hold = (t - t[tr]) / O.UNITS["time"]
            if cooling:
                e = np.where(np.arange(len(t)) >= tr, e[tr] * np.exp(hold / tc), e)
            x = np.where(np.arange(len(t)) >= tr, 1e-4, 1e-6)
            ton = np.full(len(t), tc)
            toff = np.full(len(t), 2 * tc)
            T = 300 * e / e[0]
            out.append(out_of(t_s=t, nH=n, e_code=e, tcool_on_code=ton, tcool_off_code=toff,
                              x_H2=x, T=T))
        return out, j

    def test_the_check_passes_and_each_part_can_fail(self):
        cool, j = self.runs()
        nocool, _ = self.runs(cooling=False)
        L = O.parameter_listing(Listing.TEXT)
        r = O.grackle_check(cool, nocool[-1], L, dict(L), Listing.TEXT, j)
        self.assertTrue(r["verdict"], r)
        r = O.grackle_check(cool, nocool[-1], L, dict(L, use_grackle="0"), Listing.TEXT, j)
        self.assertFalse(r["same_parameters_as_enzo"])
        r = O.grackle_check(cool, cool[-1], L, dict(L), Listing.TEXT, j)
        self.assertFalse(r["cooling_matters"])
        flat = [dict(c, x_H2=np.full(len(c["x_H2"]), 1e-6)) for c in cool]
        self.assertFalse(O.grackle_check(flat, nocool[-1], L, dict(L), Listing.TEXT, j)["h2_forms"])
        off = [dict(c, tcool_on_code=c["tcool_on_code"] * 2) for c in cool]
        self.assertFalse(O.grackle_check(off, nocool[-1], L, dict(L), Listing.TEXT, j)["energy_budget"])


FAKE = r'''#!/usr/bin/env python3
import sys
p, t, o = sys.argv[1:4]
cols = "row t_s z nH T_target T x_HI x_HII x_HM x_H2 x_H2II x_e x_HeI x_HeII x_HeIII e_code tcool_on_code tcool_off_code S D"
rows = [l.split() for l in open(t) if l.strip()]
with open(o, "w") as f:
    f.write(cols + "\n")
    for i, r in enumerate([["0", "3", "30", "-1"]] + [x[:4] for x in rows]):
        f.write(" ".join([str(i), r[0], r[2], r[1], r[3], "300"] + ["1e-6"] * 14) + "\n")
print("Grackle run-time parameters:")
print("use_grackle                       = 1")
sys.exit(int(open(p).read().count("grackle.fail")))
'''


class Driver(unittest.TestCase):
    def test_run_driver_writes_runs_and_parses(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            exe = os.path.join(d, "fake")
            with open(exe, "w") as f:
                f.write(FAKE)
            os.chmod(exe, os.stat(exe).st_mode | stat.S_IEXEC)

            def execute(argv, cwd, log, timeout):
                with open(log, "w") as f:
                    r = subprocess.run([sys.executable, *argv], cwd=cwd, stdout=f, timeout=timeout)
                return {"returncode": r.returncode, "timed_out": False}
            rows, _ = O.compression_rows("rapid_compression")
            out, text, listing = O.run_driver("a", d, O.compression_start(out_of(
                x_HII=[1e-4], x_HM=[0], x_H2=[1e-6], x_H2II=[0])), rows[:3], execute, exe)
            self.assertEqual(len(out["t_s"]), 4)
            self.assertEqual(listing["use_grackle"], "1")
            with self.assertRaises(RuntimeError):
                O.run_driver("b", d, O.compression_start(out_of(x_HII=[1e-4], x_HM=[0], x_H2=[1e-6],
                                                                x_H2II=[0])),
                             rows[:3], execute, exe, grackle={"fail": "1"})


class Wiring(unittest.TestCase):
    def test_stage_a_runs_the_check_and_step_0_and_survives_no_camb(self):
        from unittest import mock
        from experiments.stg04_3d.t1 import run as runmod, stages
        args = mock.Mock(camb_path="/nowhere")
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out):
            check, s0 = stages.onezone_runs(args, out)
            self.assertFalse(check["verdict"])
            self.assertFalse(s0["measured"])
        with tempfile.TemporaryDirectory() as out, mock.patch.object(runmod, "OUT", out), \
                mock.patch.object(stages, "import_camb", lambda p: "camb"), \
                mock.patch.object(h2, "camb_history", lambda c: history()), \
                mock.patch.object(runmod, "cap") as cap, \
                mock.patch.object(O, "run_grackle_check", lambda *a: {"verdict": True, "args": a}), \
                mock.patch.object(O, "step0", lambda *a: {"measured": True, "args": a}):
            cap.return_value.bounded.side_effect = lambda label, fn, *a: fn(*a)
            check, s0 = stages.onezone_runs(args, out)
            self.assertTrue(check["verdict"])
            self.assertTrue(check["args"][-1].endswith(os.path.join("ic_64", "patched-r8", "enzo.log")))
            self.assertTrue(s0["measured"])


if __name__ == "__main__":
    unittest.main()
