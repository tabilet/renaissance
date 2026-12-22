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


HE = (1 - O.X) / (4 * O.X)


def state(n, **cols):
    """A balanced, valid synthetic output of n rows: neutral atomic gas with the given columns;
    x_HI and x_e are set so hydrogen and charge balance."""
    base = {c: np.zeros(n) for c in O.COLUMNS}
    base.update(row=np.arange(n), t_s=np.arange(n) * 1.0, nH=np.ones(n), T_target=-np.ones(n),
                T=np.full(n, 300.0), e_code=np.full(n, 1e-3), x_HeI=np.full(n, HE),
                tcool_on_code=np.full(n, -1.0), tcool_off_code=np.full(n, -2.0))
    base.update({k: np.asarray(v, float) * np.ones(n) for k, v in cols.items()})
    if "T_pre" not in cols:
        base["T_pre"] = base["T"].copy()
    base["x_HI"] = 1 - base["x_HII"] - base["x_HM"] - 2 * base["x_H2"] - 2 * base["x_H2II"]
    base["x_e"] = base["x_HII"] - base["x_HM"] + base["x_H2II"] + base["x_HeII"] + 2 * base["x_HeIII"]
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
        st = state(2, x_HII=[1e-4, 2e-4], x_HM=[0, 1e-12], x_H2=[0, 3e-6], x_H2II=[0, 1e-14])
        st["x_HeII"] = np.array([0, 1e-9])
        st["x_HeI"] = HE - st["x_HeII"]
        st["x_e"] = st["x_e"] + st["x_HeII"]
        start = O.compression_start(st)
        self.assertEqual((start["nH"], start["T"], start["x_H2"], start["x_HeII"]), (3.0, 300.0, 3e-6, 1e-9))
        self.assertIn("init.x_HeII 1e-09", O.params_text(start))
        # the inherited state is audited: hydrogen, helium and charge (Dots 19:00 UTC, item 4)
        for col, d in (("x_HI", 1e-5), ("x_HeI", 1e-5), ("x_e", 1e-9)):
            bad = {k: v.copy() for k, v in st.items()}
            bad[col][-1] += d
            with self.subTest(col), self.assertRaises(ValueError):
                O.compression_start(bad)

    def test_the_output_grid_and_values_are_checked(self):
        rows = [(1.0, 2.0, 30.0, -1.0, 0, 0), (2.0, 2.0, 30.0, 250.0, 0, 0)]
        init = {"nH": 1.0, "z": 30.0, "T": 300.0}
        out = state(3, nH=[1, 2, 2], z=30.0, T_target=[300, -1, 250], T=[300, 280, 250])
        O.check_grid(out, rows, init)
        self.assertEqual(O.invalid_values(out), [])
        for col, v in (("t_s", [0, 1, 2.5]), ("nH", [1, 2, 3]), ("z", [30, 30, 29]), ("T_target", [300, -1, 260])):
            with self.subTest(col), self.assertRaises(ValueError):
                O.check_grid(dict(out, **{col: np.array(v, float)}), rows, init)
        with self.assertRaises(ValueError):
            O.check_grid({k: v[:2] for k, v in out.items()}, rows, init)
        cases = {"T": [300, np.nan, 250], "e_code": [1e-3, 0, 1e-3], "x_H2": [0, -1e-9, 0],
                 "T_pre": [300, 280, 251]}
        for col, v in cases.items():
            bad = dict(out, **{col: np.array(v, float)})
            with self.subTest(col):
                self.assertTrue(O.invalid_values(bad))
        self.assertTrue(O.invalid_values(dict(out, x_e=out["x_e"] + 1e-3)))     # charge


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
        # prescribed runs keep the x_H2 labels only (Dots 19:00 UTC, item 3)
        p = O.labels(out_of(T=[300, 500, 380], x_H2=[5e-5, 9e-5, 2e-4]), 0, 2, prescribed=True)
        self.assertEqual(p, {"start_molecular": False, "x_entry": True})
        with self.assertRaises(ValueError):          # NaN T no longer reads as a downward entry
            O.labels(out_of(T=[300, 500, float("nan")], x_H2=x[:3]), 0, 2)

    def test_judged_items(self):
        out = state(5, x_H2=[1e-6, 2e-6, 3e-6, 5e-5, 2e-4], T=[300, 500, 450, 350, 300])
        it = O.judged_item(out, {"ramp_end": 2, "hold_end": 4}, {"ramp_end": 1e-4, "hold_end": 1e-4}, False)
        v = it["values"]["ramp_end"]
        self.assertEqual((v["x_e_camb"], v["T_pre"]), (1e-4, 450.0))
        self.assertAlmostEqual(v["tcool_on_s"], -O.UNITS["time"])
        self.assertTrue(it["labels"]["cooled"] and it["labels"]["T_entry"])
        bad = O.judged_item(dict(out, T=out["T"] * np.nan), {"hold_end": 4}, {"hold_end": 1}, False)
        self.assertTrue(bad["invalid"])
        self.assertIsNone(bad["labels"])
        self.assertFalse(O.converged([bad, it, it]))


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

    def test_the_decision_is_the_finest_steps_and_refinement_sensitive(self):
        def steps(xs):
            return {"steps": [{"values": arm(x=x)["values"], "labels": None, "invalid": []} for x in xs],
                    "converged": True}
        base = {(s, r): steps([1e-5] * 3) for s in O.SEEDS for r in (False, True)}
        d = O.decide(base)
        self.assertFalse(d["decision"]["to_peter"])
        self.assertEqual(sorted(d["by_step"]), ["1", "2", "4"])
        coarse = {**base, (O.SEED, True): steps([2e-5, 1e-5, 1e-5])}    # only the base step
        self.assertFalse(O.decide(coarse)["decision"]["to_peter"])
        self.assertTrue(O.decide(coarse)["by_step"]["1"]["material"])
        fine = {**base, (O.SEED, True): steps([1e-5, 1e-5, 1.6e-5])}    # only the quarter
        d = O.decide(fine)
        self.assertTrue(d["decision"]["material"])
        self.assertTrue(any("half and quarter" in u.get("why", "") for u in d["decision"]["unresolved"]))
        both = {**base, (O.SEED, True): steps([1e-5, 1.6e-5, 1.6e-5])}
        d = O.decide(both)
        self.assertTrue(d["decision"]["material"])
        self.assertFalse(d["decision"]["unresolved"])
        self.assertTrue(d["decision"]["ratios"])

    def test_a_threshold_crossing_between_half_and_quarter_is_unresolved(self):
        # Dots' regression fixture (20:16 UTC): both arms drift about 0.05%, the paired ratio
        # is 1.49910 at the half step and 1.50060 at the quarter
        def steps(xs):
            return {"steps": [{"values": arm(x=x)["values"], "labels": None, "invalid": []} for x in xs],
                    "converged": True}
        a = {(s, r): steps([1e-5] * 3) for s in O.SEEDS for r in (False, True)}
        a[(O.SEED, False)] = steps([1.0005e-5, 1.0005e-5, 1.0e-5])
        a[(O.SEED, True)] = steps([1.49985e-5, 1.49985e-5, 1.5006e-5])
        d = O.decide(a)
        half = [r["ratio"] for r in d["by_step"]["2"]["ratios"] if r["comparison"] == "rates at seed 4e-10"
                and r["quantity"] == "x_H2"]
        self.assertAlmostEqual(half[0], 1.49910045, places=7)
        self.assertTrue(d["decision"]["material"])
        self.assertTrue(any("half and quarter" in u.get("why", "") for u in d["decision"]["unresolved"]))

    def test_prescribed_x_entry_changes_are_material(self):
        a = {k: dict(arm(), labels={"start_molecular": False, "x_entry": False}) for k in
             [(s, r) for s in O.SEEDS for r in (False, True)]}
        a[(O.SEEDS[2], True)] = dict(arm(), labels={"start_molecular": False, "x_entry": True})
        self.assertEqual(O.compare(a)["material"][0]["label"], "x_entry")
        a[(O.SEEDS[2], True)] = dict(arm(), invalid=["T not finite"])
        self.assertTrue(O.compare(a)["unresolved"])

    def test_convergence(self):
        def run(x, lab=None, res=True, **v):
            vals = {"x_H2": x, "T": 10.0, "T_pre": 10.0, "x_e": 1e-4, "x_e_camb": 1e-4, "tcool_on_s": -5.0,
                    "tcool_off_s": -6.0, "L_H2": 0.2, "t_H2": 5.0, "resolved": res}
            vals.update(v)
            return {"values": {"p": vals}, "labels": lab}
        self.assertTrue(O.converged([run(1.1), run(1.0005), run(1.0)]))
        self.assertFalse(O.converged([run(1.1), run(1.002), run(1.0)]))
        # strictly less than 0.1%: exactly at the limit does not pass (Dots 20:16 UTC, item 3)
        self.assertEqual(O.CONVERGED_RTOL * 1000.0, 1.0)            # an exactly representable limit
        self.assertFalse(O.converged([run(1000.0), run(1001.0), run(1000.0)]))
        self.assertFalse(O.converged([run(1000.0), run(999.0), run(1000.0)]))
        self.assertTrue(O.converged([run(1000.0), run(1000.999), run(1000.0)]))
        for f in ("T_pre", "tcool_on_s", "tcool_off_s", "x_e_camb", "L_H2"):     # every recorded value
            with self.subTest(f):
                self.assertFalse(O.converged([run(1.0), run(1.0, **{f: 1.01 * run(1.0)["values"]["p"][f]}), run(1.0)]))
        # an unresolved L_H2 and t_H2 are compared by their flag only
        self.assertTrue(O.converged([run(1.0, res=False, L_H2=float("nan"), t_H2=float("nan"))] * 3))
        self.assertFalse(O.converged([run(1.0, {"a": 1}), run(1.0), run(1.0)]))
        self.assertFalse(O.converged([run(1.0, res=False), run(1.0), run(1.0)]))


class Controls(unittest.TestCase):
    def k27_runs(self, k=1e-2, n=1000):
        on, off, form = [], [], []
        for s in (1, 2, 4):
            t = np.linspace(0, 3 / k, n * s + 1)
            on.append(out_of(t_s=t, x_HM=1e-8 * np.exp(-k * t), x_e=1e-12 + 1e-8 * (1 - np.exp(-k * t))))
            off.append(out_of(t_s=t, x_HM=1e-8 * np.ones_like(t), x_e=1e-12 * np.ones_like(t)))
            form.append(out_of(t_s=t, x_HM=1e-15 * t / t[-1], x_e=(1e-8 + 1e-12) * np.ones_like(t)))
        return on, off, form

    def test_k27(self):
        on, off, form = self.k27_runs()
        r = O.control_k27(on, off, form, 1e-2)
        self.assertTrue(r["verdict"], r)
        self.assertFalse(O.control_k27(on, off, form, 1.1e-2)["verdict"])     # another rate
        off2 = list(off)
        off2[2] = dict(off[2], x_HM=off[2]["x_HM"] * np.linspace(1, 0.99, len(off[2]["x_HM"])))
        self.assertIsNone(O.control_k27(on, off2, form, 1e-2)["verdict"])     # other losses, any grid
        form2 = list(form)
        form2[1] = dict(form[1], x_e=form[1]["x_e"] * 0.5)
        self.assertIsNone(O.control_k27(on, off, form2, 1e-2)["verdict"])     # weak witness, any grid
        on2 = list(on)
        on2[2] = dict(on[2], x_e=on[2]["x_e"] * 1.1)                         # electrons above the bath
        self.assertIsNone(O.control_k27(on2, off, form, 1e-2)["verdict"])
        form3 = list(form)
        form3[0] = dict(form[0], x_HM=np.where(np.arange(len(form[0]["x_HM"])) == 3, 1e-10, form[0]["x_HM"]))
        self.assertIsNone(O.control_k27(on, off, form3, 1e-2)["verdict"])     # the maximum, not the end
        on3 = list(on)
        on3[1] = dict(on[1], x_e=np.where(np.arange(len(on[1]["x_e"])) == 5, np.nan, on[1]["x_e"]))
        self.assertFalse(O.control_k27(on3, off, form, 1e-2)["verdict"])     # finite inputs

    S, D, NH = 2e-6, 1e-9, 0.5

    def k28_run(self, k_used, steps=1):
        h = self.S / (self.D + k_used) / (2 * self.NH)
        n = steps + 1
        return out_of(x_H2II=[0.0] + [h] * steps, S=[self.S] * n, D=[self.D] + [self.D + k_used] * steps,
                      k28_code=[0.0] + [k_used] * steps,
                      nH=[self.NH] * n, x_HI=[1] * n, x_HII=[1e-4] * n, x_HM=[0] + [1e-25] * steps,
                      x_H2=[1e-6] * n, x_e=[1e-4] * n)

    def grid(self, steps=1, used=lambda f: f):
        return (self.k28_run(0.0, steps), {f: self.k28_run(used(f) * self.D, steps) for f in (1, 2)})

    def negatives(self):
        return {"ignored": self.grid(used=lambda f: 0.0),
                "unconverted": self.grid(used=lambda f: f / O.UNITS["time"])}

    def test_k28_absolute_and_negatives(self):
        grids = [self.grid(s) for s in (1, 2, 4)]
        r = O.control_k28(grids, self.negatives())
        self.assertTrue(r["verdict"], r)
        self.assertEqual(set(r["negatives"]), {"ignored", "unconverted"})
        # every output off by the same factor: the ratios hold, the absolute check does not
        scaled = []
        for zero, planted in grids:
            z2 = dict(zero, x_H2II=zero["x_H2II"] * 2)
            scaled.append((z2, {f: dict(o, x_H2II=o["x_H2II"] * 2) for f, o in planted.items()}))
        self.assertFalse(O.control_k28(scaled, self.negatives())["verdict"])
        # a negative that passes fails the control; a missing negative too
        neg = self.negatives()
        neg["ignored"] = self.grid()
        self.assertIn("not rejected", O.control_k28(grids, neg)["why"])
        self.assertFalse(O.control_k28(grids, {"ignored": self.negatives()["ignored"]})["verdict"])
        # a negative must fail on k28's wiring or response, not on unusable inputs (Dots 20:16 UTC)
        r = O.control_k28(grids, self.negatives())
        self.assertEqual({n: v for n, v in r["negatives"].items()} and
                         {n: O.k28_arm(*self.negatives()[n], {1: self.D, 2: 2 * self.D})["failure"]
                          for n in ("ignored", "unconverted")}, {"ignored": "wiring", "unconverted": "wiring"})
        neg = self.negatives()
        z, pl = neg["ignored"]
        neg["ignored"] = (dict(z, S=np.array([np.nan, np.nan])), pl)
        self.assertIn("not rejected", O.control_k28(grids, neg)["why"])
        # the applied k28 is the driver's record, not D's change: a response failure with the
        # right rate applied is named as such
        zero, planted = self.grid()
        planted[2] = dict(planted[2], x_H2II=planted[2]["x_H2II"] * 1.05)
        self.assertEqual(O.k28_arm(zero, planted, {1: self.D, 2: 2 * self.D})["failure"], "response")
        # the k28 the driver used must be the planted one
        bad = [self.grid(1, used=lambda f: f * 1.01)] + grids[1:]
        self.assertFalse(O.control_k28(bad, self.negatives())["verdict"])
        zero, planted = self.grid()
        planted[1]["x_HII"] = np.array([1e-4, 1.1e-4])
        self.assertIn("drifted", O.control_k28([(zero, planted)] + grids[1:], self.negatives())["why"])
        zero, planted = self.grid()
        zero["D"] = np.array([np.nan, np.nan])
        self.assertFalse(O.control_k28([(zero, planted)] + grids[1:], self.negatives())["verdict"])

    def test_work(self):
        outs, temps = [], []
        for k in (3, 5, 9):
            n = np.linspace(3.0, 300.0, k)
            e = 1e-4 * (n / 3.0) ** (2 / 3)
            T = 300 * (n / 3.0) ** (2 / 3)
            outs.append(state(k, nH=n, e_code=e, T=T))
            temps.append(T * (1 + 1e-12))
        r = O.control_work(outs, temps)
        self.assertTrue(r["verdict"], r)
        bad = list(outs)
        bad[1] = dict(outs[1], e_code=outs[1]["e_code"] * np.r_[np.ones(4), 1.001])
        self.assertFalse(O.control_work(bad, temps)["verdict"])
        t2 = list(temps)
        t2[2] = temps[2] * (1 + 1e-9)
        r = O.control_work(outs, t2)
        self.assertFalse(r["verdict"])
        self.assertEqual(r["eos_consistency"], [True, True, False])
        self.assertFalse(O.control_work(outs, temps[:2])["verdict"])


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
            out.append(state(len(t), t_s=t, nH=n, e_code=e, tcool_on_code=tc, tcool_off_code=2 * tc,
                             x_H2=x, T=300 * e / e[0]))
        return out, j

    def logs(self, enzo):
        L = dict(enzo)
        logs = {f"baseline-{s}": (Listing.TEXT, L) for s in (1, 2, 4)}
        logs["mean-1"] = (Listing.TEXT, L)
        logs["nocool"] = (Listing.TEXT, dict(L, with_radiative_cooling="0"))
        return logs

    def test_the_check_passes_and_each_part_can_fail(self):
        cool, j = self.runs()
        nocool, _ = self.runs(cooling=False)
        E = O.parameter_listing(Listing.TEXT)
        E["with_radiative_cooling"] = "1"
        r = O.grackle_check(cool, nocool[-1], self.logs(E), E, j)
        self.assertTrue(r["verdict"], r)
        self.assertLess(r["integrals"]["quarter"]["measured_code"], 0)
        self.assertLess(r["integrals"]["quarter"]["predicted_code"], 0)
        self.assertEqual(set(r["integrals"]), {"half", "quarter"})
        logs = self.logs(E)
        logs["baseline-2"] = (Listing.TEXT, dict(E, use_grackle="0"))
        self.assertFalse(O.grackle_check(cool, nocool[-1], logs, E, j)["same_parameters_as_enzo"])
        logs = self.logs(E)
        logs["nocool"] = (Listing.TEXT, dict(E))                    # cooling not actually off
        self.assertFalse(O.grackle_check(cool, nocool[-1], logs, E, j)["same_parameters_as_enzo"])
        logs = self.logs(E)
        logs["mean-1"] = (Listing.TEXT + "Reading Cloudy Cooling dataset.\n", E)   # any run's log
        self.assertFalse(O.grackle_check(cool, nocool[-1], logs, E, j)["no_table"])
        self.assertFalse(O.grackle_check(cool, cool[-1], self.logs(E), E, j)["cooling_matters"])
        flat = [dict(c, x_H2=np.full(len(c["x_H2"]), 1e-6)) for c in cool]
        self.assertFalse(O.grackle_check(flat, nocool[-1], self.logs(E), E, j)["h2_forms"])
        off = [dict(c, tcool_on_code=c["tcool_on_code"] * 2) for c in cool]
        self.assertFalse(O.grackle_check(off, nocool[-1], self.logs(E), E, j)["energy_budget"])
        nan = list(cool)
        nan[2] = dict(cool[2], tcool_on_code=np.where(np.arange(len(cool[2]["t_s"])) == len(cool[2]["t_s"]) - 2,
                                                      np.nan, cool[2]["tcool_on_code"]))
        r = O.grackle_check(nan, nocool[-1], self.logs(E), E, j)
        self.assertFalse(r["finite_cooling_samples"])
        self.assertFalse(r["verdict"])


FAKE = r'''#!/usr/bin/env python3
import sys
X = 0.755
if sys.argv[2] == "--temperature":
    p, _, o, res = sys.argv[1:5]
    rows = [l.split() for l in open(o)][1:]
    open(res, "w").write("".join(f"{r[0]} {r[6]}\n" for r in rows))
    sys.exit(0)
p, t, o = sys.argv[1:4]
init = dict(l.split()[:2] for l in open(p) if l.startswith("init."))
cols = "row t_s z nH T_target T_pre T x_HI x_HII x_HM x_H2 x_H2II x_e x_HeI x_HeII x_HeIII e_code tcool_on_code tcool_off_code S D k27_code k28_code"
rows = [l.split() for l in open(t) if l.strip()]
he = (1 - X) / (4 * X)
with open(o, "w") as f:
    f.write(cols + "\n")
    for i, r in enumerate([["0", init["init.nH"], init["init.z"], init["init.T"]]] + [x[:4] for x in rows]):
        tt = r[3]
        T = tt if float(tt) > 0 else "300"
        sp = [repr(1 - 2e-6), "0", "0", "1e-6", "0", "0", repr(he), "0", "0"]
        f.write(" ".join([str(i), r[0], r[2], r[1], tt, T, T] + sp + ["1e-3", "-1", "-2", "nan", "nan", "0", "0"]) + "\n")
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
            start = O.compression_start(state(1, x_HII=1e-4, x_H2=1e-6))
            out, text, listing = O.run_driver("a", d, start, rows[:3], execute, exe)
            self.assertEqual(len(out["t_s"]), 4)
            self.assertEqual(listing["use_grackle"], "1")
            self.assertEqual(O.invalid_values(out), [])
            T = O.recompute_T("a", d, execute, exe)
            self.assertTrue(np.array_equal(T, out["T"]))
            with self.assertRaises(RuntimeError):
                O.run_driver("b", d, start, rows[:3], execute, exe, grackle={"fail": "1"})
            with self.assertRaises(ValueError):
                O.require_parameters("a", listing, dict(listing, use_grackle="0"))
            O.require_parameters("a", dict(listing, with_radiative_cooling="0"),
                                 dict(listing, with_radiative_cooling="1"), {"with_radiative_cooling": "0"})


class Step0(unittest.TestCase):
    def test_off_by_default_and_written_apart(self):
        r = O.step0(history(), "/nowhere", None, None, "/nowhere/enzo.log")
        self.assertTrue(r["skipped"] and not r["measured"])
        with tempfile.TemporaryDirectory() as d:
            r = O.step0(history(), d, None, None, os.path.join(d, "missing.log"), requested=True)
            self.assertFalse(r["measured"])
            self.assertIn("not measured", r["why"])
            import hashlib
            with open(r["record"], "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), r["record_sha256"])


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
                mock.patch.object(stages, "camb_witness", lambda m, a: {"tree_sha256": "t"}), \
                mock.patch.object(h2, "camb_history", lambda c: history()), \
                mock.patch.object(runmod, "cap") as cap, \
                mock.patch.object(O, "run_grackle_check", lambda *a: {"verdict": True, "args": a}), \
                mock.patch.object(O, "step0", lambda *a: {"measured": True, "args": a}):
            cap.return_value.bounded.side_effect = lambda label, fn, *a: fn(*a)
            check, s0 = stages.onezone_runs(args, out)
            self.assertTrue(check["verdict"])
            self.assertIs(s0["args"][-1], False)          # step 0 is off unless asked for
            args.step0 = True
            import shutil
            shutil.rmtree(os.path.join(out, "onezone"))
            _, s0 = stages.onezone_runs(args, out)
            self.assertIs(s0["args"][-1], True)
            self.assertTrue(s0["args"][-2].endswith("enzo.log"))
            self.assertTrue(check["args"][-1].endswith(os.path.join("ic_64", "patched-r8", "enzo.log")))
            self.assertTrue(s0["measured"])
            self.assertEqual(check["camb"], {"tree_sha256": "t"})
            self.assertEqual(s0["camb"], {"tree_sha256": "t"})


if __name__ == "__main__":
    unittest.main()
