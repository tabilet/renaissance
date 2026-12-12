import importlib.util
import json
import math
import os
import random
import re
import tempfile
import unittest
from pathlib import Path

from experiments.s08 import checks, histories, online, reader, recompute

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PLAN = json.loads((HERE/"plan.json").read_text(encoding="utf-8"))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


classify = _load("s02_classify_for_s08", ROOT/"experiments"/"s02"/"classify.py")
s06_score = _load("s06_score_for_s08", ROOT/"experiments"/"s06"/"score.py")

COLS = ("model_number", "star_age", "star_mass", "log_LH", "s05_L_intrinsic_lsun", "s05_dh1_nuc_rate_msun_yr",
        "s05_h1_central_msun", "s05_t_kh_yr", "s05_max_rel_E_err_Ldt", "s05_run_dh1_nuc_msun",
        "s05_run_dh1_mix_msun")
H0 = 0.07
TABLE = [(0.0, 0.0), (0.35, 0.7), (0.9, 0.7), (1.6, 3.5), (10.0, 4.0)]


def row(model, share, gamma, fuel, dt=0.1, tkh=1.0):
    """One synthetic history row with S02's share, gamma and fuel set exactly."""
    age = dt*model
    mass = 1.0+histories.target(TABLE, age)
    lh = share
    pc = gamma*0.1*lh/mass
    h = H0*(1-fuel)
    return {"model_number": float(model), "star_age": age, "star_mass": mass, "log_LH": math.log10(lh),
            "s05_L_intrinsic_lsun": 1.0, "s05_dh1_nuc_rate_msun_yr": -pc/online.Q, "s05_h1_central_msun": h,
            "s05_t_kh_yr": tkh, "s05_max_rel_E_err_Ldt": 1e-6, "s05_run_dh1_nuc_msun": h-H0,
            "s05_run_dh1_mix_msun": 0.0}


def branch(first, last, spec):
    """Rows first..last; spec(model) -> (share, gamma, fuel)."""
    return [row(m, *spec(m)) for m in range(first, last+1)]


def burning(m):
    return 0.95, 2.0, 0.002*m


def cool(m):
    return 0.3, 0.1, 0.0


def write(rows):
    d = Path(tempfile.mkdtemp())
    lines = ["                                         1                                         2",
             " ".join(COLS)]
    lines += [" ".join(f"{r[c]:.17e}" for c in COLS) for r in rows]
    (d/"history.data").write_text("\n".join(lines)+"\n", encoding="utf-8")
    return d/"history.data"


def grid_offline(rows):
    return {key: classify.verdict(rows, f, k)["verdict"] for key, (f, k) in
            {f"{f}/{k}": (f, k) for f, k in online.PAIRS}.items()}


# The plan's five restart fixtures, each a list of rows in the order MESA wrote them.
FIXTURES = {
    "partial_restart": branch(1, 12, burning)+branch(8, 40, burning),
    "repeated_backup": branch(1, 9, burning)+branch(6, 14, burning)+branch(3, 35, burning),
    "abandoned_branch_confirmed": branch(1, 40, burning)+branch(10, 20, cool),
    "rewind_to_duplicate_model": branch(1, 15, burning)+branch(15, 40, burning),
    "replacement_never_confirms": branch(1, 25, burning)+branch(5, 30, lambda m: (0.85, 0.5, 0.0)),
}


class DriverTables(unittest.TestCase):
    def test_tables_match_sources_and_plan_ranks(self):
        manifest, texts = histories.build()
        saved = json.loads((HERE/"inputs"/"manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, manifest)
        for role in histories.ROLES:
            self.assertEqual(histories.sha256(HERE/"inputs"/f"{role}.dat"), manifest["tables"][role]["table_sha256"])
        rates = {r: manifest["tables"][r]["mean_rate_first_100_msun_per_yr"] for r in histories.ROLES}
        self.assertAlmostEqual(rates["slow"], 0.094, delta=5e-4)       # plan histories.ranks
        self.assertAlmostEqual(rates["middle"], 0.469, delta=5e-4)
        self.assertAlmostEqual(rates["fast"], 5.83, delta=5e-3)

    def test_units_are_m20s(self):
        m17 = _load("m17_collapse_for_s08", ROOT/"experiments"/"m17"/"collapse.py")
        self.assertEqual(histories.MSUN, m17.MSUN)
        self.assertEqual(histories.YEAR, m17.YEAR)

    def test_table_reaches_history_end_and_starts_at_zero(self):
        for role in histories.ROLES:
            rows = histories.load_table(HERE/"inputs"/f"{role}.dat")
            src, _ = histories.source(role)
            inflow = json.loads(src.read_text(encoding="utf-8"))["inflow"]
            self.assertEqual(rows[0], (0.0, 0.0))
            self.assertAlmostEqual(rows[-1][0], inflow[-1]["t_since_sink"]/histories.YEAR, delta=1e-9*rows[-1][0])
            self.assertAlmostEqual(rows[-1][1], (inflow[-1]["sink_mass"]-inflow[0]["sink_mass"])/histories.MSUN,
                                   delta=1e-12*rows[-1][1])

    def test_target_is_linear_between_rows(self):
        self.assertEqual(histories.target(TABLE, 0.35), 0.7)
        self.assertAlmostEqual(histories.target(TABLE, 0.175), 0.35)
        self.assertEqual(histories.target(TABLE, 0.5), 0.7)
        self.assertEqual(histories.target(TABLE, 99.0), 4.0)


class Reader(unittest.TestCase):
    def test_fnd07_s06_reader_keeps_an_abandoned_branch(self):
        path = write(FIXTURES["abandoned_branch_confirmed"])
        old = s06_score.read_history(path)
        new = reader.read_history(path)
        self.assertEqual(max(r["model_number"] for r in old), 40)       # the bug: models 21-40 survive
        self.assertEqual([int(r["model_number"]) for r in new], list(range(1, 21)))
        self.assertEqual(classify.verdict(old, 0.8, 1.0)["verdict"], "sustained")
        self.assertNotEqual(classify.verdict(new, 0.8, 1.0)["verdict"], "sustained")

    def test_fixtures_strict_order_and_same_branch_both_methods(self):
        for name, rows in FIXTURES.items():
            with self.subTest(name):
                path = write(rows)
                kept, rewinds = reader.retained(reader.parse(path))
                self.assertTrue(rewinds)
                self.assertTrue(all(b["star_age"] > a["star_age"] and b["model_number"] > a["model_number"]
                                    for a, b in zip(kept, kept[1:])))
                self.assertEqual(kept, recompute.branch(path))
                self.assertEqual(int(kept[-1]["model_number"]), int(rows[-1]["model_number"]))

    def test_duplicate_model_takes_the_replacement_row(self):
        rows = FIXTURES["rewind_to_duplicate_model"]
        kept, rewinds = reader.retained(rows)
        self.assertEqual(rewinds[0]["to_model"], 15)
        self.assertIs(next(r for r in kept if r["model_number"] == 15), rows[15])

    def test_unordered_retained_branch_is_refused(self):
        rows = branch(1, 10, burning)
        rows[5]["star_age"] = rows[4]["star_age"]
        with self.assertRaises(ValueError):
            reader.retained(rows)

    def test_mass_across_restart_edges(self):
        for name, rows in FIXTURES.items():
            with self.subTest(name):
                kept = reader.read_history(write(rows))
                self.assertTrue(histories.mass_check(TABLE, kept)["pass"])
        rows = [dict(r) for r in FIXTURES["partial_restart"]]
        rows[14]["star_mass"] += 1e-5                    # a replacement row that lost mass
        self.assertFalse(histories.mass_check(TABLE, reader.read_history(write(rows)))["pass"])


class OnlineAgreesWithOffline(unittest.TestCase):
    def check(self, rows):
        kept = reader.retained(rows)[0]
        state, _ = online.run_stream(rows)
        off = grid_offline(kept)
        rec = recompute.recompute(kept)
        for i, (f, k) in enumerate(online.PAIRS):
            key = f"{f}/{k}"
            self.assertEqual(state.confirmed[i], off[key] == "sustained", key)
            self.assertEqual(rec[key]["verdict"], off[key], key)
        return state, off

    def test_restart_fixtures(self):
        for name, rows in FIXTURES.items():
            with self.subTest(name):
                self.check(rows)

    def test_abandoned_confirmation_does_not_count(self):
        rows = FIXTURES["abandoned_branch_confirmed"]
        stream = online.OnlineS02()
        for r in rows[:40]:
            stream.step(r)
        self.assertTrue(stream.all_confirmed())             # the abandoned branch had confirmed
        state, off = self.check(rows)
        self.assertFalse(state.all_confirmed())
        self.assertEqual(off["0.8/1.0"], "transient")

    def test_replacement_never_confirms(self):
        state, off = self.check(FIXTURES["replacement_never_confirms"])
        self.assertFalse(any(state.confirmed))              # restored state at model 4 confirmed nothing
        self.assertEqual(set(off.values()), {"transient"})

    def test_varied_tracks_without_restart(self):
        rnd = random.Random(8)
        for trial in range(200):
            spans = []
            while len(spans) < 120:
                share = rnd.choice((0.3, 0.55, 0.82, 0.95))
                gamma = rnd.choice((0.5, 1.0, 3.0))
                spans += [(share, gamma)]*rnd.randint(1, 30)
            fuel0 = rnd.choice((0.0, 2e-4))
            rows = [row(m, s, g, fuel0+5e-5*m, tkh=rnd.choice((0.5, 1.0, 4.0)) if trial % 3 == 0 else 1.0)
                    for m, (s, g) in enumerate(spans[:120], start=1)]
            with self.subTest(trial=trial):
                state, off = self.check(rows)
                _, stop_at = online.run_stream(rows)
                self.assertEqual(stop_at is not None, all(v == "sustained" for v in off.values()))


class Recompute(unittest.TestCase):
    def test_full_classification_matches_and_tags(self):
        rows = branch(1, 8, cool)+branch(9, 14, burning)+branch(15, 20, cool)+branch(21, 80, burning)
        kept = reader.retained(rows)[0]
        rec = recompute.recompute(kept)
        grid = {f"{f}/{k}": classify.verdict(kept, f, k) for f, k in online.PAIRS}
        for key, v in grid.items():
            self.assertEqual(rec[key]["verdict"], v["verdict"], key)
            if v["verdict"] == "sustained":
                self.assertEqual(rec[key]["onset_mass_msun"], v["onset_mass_msun"])
                self.assertEqual(rec[key]["confirm_mass_msun"], v["confirm_mass_msun"])
                self.assertEqual(rec[key]["qualifiers"], v["qualifiers"])
        self.assertEqual(rec["0.8/1.0"]["onset_mass_msun"], kept[20]["star_mass"])

    def test_deadline_limited_and_none(self):
        self.assertEqual(recompute.recompute(branch(1, 30, cool))["0.5/0.5"]["verdict"], "none")
        tail = branch(1, 10, cool)+branch(11, 14, burning)
        self.assertEqual(recompute.recompute(tail)["0.8/1.0"]["verdict"], "deadline-limited")
        self.assertEqual(classify.verdict(tail, 0.8, 1.0)["verdict"], "deadline-limited")

    def test_model_limited_qualifier(self):
        rows = branch(1, 40, burning)
        rows[10]["s05_max_rel_E_err_Ldt"] = 1e-2
        self.assertIn("model-limited", recompute.recompute(rows)["0.8/1.0"]["qualifiers"])
        self.assertIn("model-limited", classify.verdict(rows, 0.8, 1.0)["qualifiers"])


class HotBoundary(unittest.TestCase):
    def test_deposited_heat_integrates_to_L_on_changing_meshes(self):
        rnd = random.Random(1)
        mstar, L = 2e35, 3.7e38
        for trial in range(300):
            nz = rnd.randint(2, 2000)
            w = [rnd.random()**rnd.choice((1, 3, 8)) for _ in range(nz)]
            if trial % 5 == 0:
                w[0] = 50*sum(w[1:])                         # one outer cell holds the whole heated layer
            dm = [x/sum(w)*mstar for x in w]
            m_outer, m = [], mstar
            for d in dm:
                m_outer.append(m)
                m -= d
            heat = online.deposit(m_outer, dm, mstar, L)
            with self.subTest(trial=trial, nz=nz):
                self.assertLess(abs(sum(h*d for h, d in zip(heat, dm))/L-1), 1e-6)
                cut = 0.99*mstar
                self.assertTrue(all(h == 0 for h, mo in zip(heat, m_outer) if mo <= cut))
                self.assertTrue(all(h <= L/(0.01*mstar)*(1+1e-12) for h in heat))


class MesaInputs(unittest.TestCase):
    ALLOWED = {"save_model_filename", "mass_change", "star_mass_max_limit", "max_number_retries", "photo_interval",
               "mesh_delta_coeff", "delta_lg_star_mass_limit", "delta_lg_star_mass_hard_limit", "x_ctrl(2)",
               "x_ctrl(3)", "x_ctrl(4)", "x_ctrl(10)", "x_logical_ctrl(4)", "x_logical_ctrl(5)", "x_logical_ctrl(6)",
               "use_other_energy"}

    @staticmethod
    def keys(path):
        out = {}
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*([\w()]+)\s*=\s*(.+?)\s*$", line)
            if m:
                out[m.group(1)] = m.group(2)
        return out

    def test_no_unit_number_sign_tests(self):
        # newunit= gives negative unit numbers, so "unit < 0" means nothing (the smoke check's
        # restart found an empty LOGS/s08_state.dat because of exactly that test)
        src = (HERE/"mesa"/"run_star_extras.f90").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\w*unit\w*\s*(<|>|<=|>=|==|/=)\s*-?\d", src))

    def test_each_run_has_an_inlist_differing_from_f0_only_where_s08_says(self):
        f0 = self.keys(ROOT/"experiments"/"s06"/"mesa"/"inlist_f0")
        setup = (HERE/"mesa"/"setup.sh").read_text(encoding="utf-8")
        for run in PLAN["runs"]:
            if run == "order":
                continue
            with self.subTest(run):
                k = self.keys(HERE/"mesa"/f"inlist_{run}")
                diff = {key for key in set(f0) | set(k) if f0.get(key) != k.get(key)}
                self.assertLessEqual(diff, self.ALLOWED)
                self.assertEqual(k["max_number_retries"], "300")
                self.assertEqual(k["x_ctrl(10)"], "72d0")
                hot = run.startswith("h_")
                self.assertEqual(k["x_logical_ctrl(5)"], ".true." if hot else ".false.")
                self.assertEqual(k.get("use_other_energy"), ".true." if hot else None)
                self.assertIn(run, setup)
                if run == "h_qual":
                    self.assertEqual((k["mass_change"], k["star_mass_max_limit"], k["x_logical_ctrl(4)"]),
                                     ("4.41d-3", "100.0d0", ".false."))
                else:
                    self.assertEqual((k["x_logical_ctrl(4)"], k["x_logical_ctrl(6)"]), (".true.", ".true."))
        self.assertEqual(self.keys(HERE/"mesa"/"inlist_c_mid_mesh")["mesh_delta_coeff"], "0.5d0")
        dt = self.keys(HERE/"mesa"/"inlist_c_mid_dt")
        self.assertEqual((dt["delta_lg_star_mass_limit"], dt["delta_lg_star_mass_hard_limit"]), ("2.5d-4", "5d-4"))

    def test_extras_mirror_s02_constants_and_declare_their_columns(self):
        f90 = (HERE/"mesa"/"run_star_extras.f90").read_text(encoding="utf-8")
        c = online.C
        self.assertIn(f"q_lsun = 6d18 * 1.98847d33 / 31557600d0 / 3.828d33", f90)
        self.assertEqual((c["Q_H_erg_per_g"], c["Msun_g"], c["yr_s"], c["Lsun_erg_s"]), (6e18, 1.98847e33, 31557600.0, 3.828e33))
        self.assertIn("shares(n_share) = [0.5d0, 0.8d0, 0.9d0]", f90)
        self.assertIn("times(n_time) = [0.5d0, 1.0d0, 2.0d0]", f90)
        self.assertEqual((online.SHARES, online.TIMES), ((0.5, 0.8, 0.9), (0.5, 1.0, 2.0)))
        self.assertIn("heated_fraction = 0.01d0", f90)
        names = re.findall(r"names\((\d+)\) = '(\w+)'", f90)
        self.assertEqual([int(i) for i, _ in names], list(range(1, 26)))
        self.assertIn("how_many_extra_history_columns = 25", f90)
        s06 = (ROOT/"experiments"/"s06"/"mesa"/"run_star_extras.f90").read_text(encoding="utf-8")
        self.assertEqual([n for _, n in names[:15]], re.findall(r"names\(\d+\) = '(\w+)'", s06))


class RunChecks(unittest.TestCase):
    EXTRA = ("s08_delivered_msun", "s08_target_msun", "s08_L_acc_used_lsun", "s08_L_heat_lsun",
             "s05_L_shock_scale_lsun", "s08_pairs_mask")

    def rundir(self, ages, rewind_at=None, heat_error=0.0):
        rows = []
        state = online.OnlineS02()
        for m, age in enumerate(ages, start=1):
            r = row(m, *burning(m))
            r["star_age"] = age
            r["star_mass"] = 1.0+histories.target(TABLE, age)
            state.step(r)
            r.update(s08_delivered_msun=r["star_mass"]-1.0, s08_target_msun=histories.target(TABLE, age),
                     s08_L_acc_used_lsun=5.0, s08_L_heat_lsun=5.0*(1+heat_error), s05_L_shock_scale_lsun=5.0,
                     s08_pairs_mask=float(state.mask()))
            rows.append(r)
        if rewind_at:
            rows += [dict(r) for r in rows[rewind_at-1:]]
        d = Path(tempfile.mkdtemp())
        (d/"LOGS").mkdir()
        cols = COLS+self.EXTRA
        text = ["1 2", " ".join(cols)]+[" ".join(f"{r[c]:.17e}" for c in cols) for r in rows]
        (d/"LOGS"/"history.data").write_text("\n".join(text)+"\n", encoding="utf-8")
        (d/"inflow.dat").write_text(histories.format_table("fast", TABLE, "0"*64), encoding="utf-8")
        (d/"LOGS"/"s08_stop.txt").write_text("mesa 0 0 300 1 1 1\nmesa 0 0 300 1 1 1\n", encoding="utf-8")
        return d

    def test_steps_ending_on_edges_pass(self):
        ages = sorted({round(0.05*i, 10) for i in range(1, 60)} | {0.35, 0.9, 1.6})
        out = checks.check(self.rundir(ages, rewind_at=30))
        self.assertTrue(out["pass"], out["failures"])
        self.assertEqual(out["edges_reached"], 3)
        self.assertEqual(len(out["rewinds"]), 1)
        self.assertTrue(out["follow_through"]["agree"])

    def test_edge_crossing_and_heat_error_fail(self):
        out = checks.check(self.rundir([0.1*i for i in range(1, 30)], heat_error=2e-6))
        self.assertIn("edge_crossing", out["failures"])
        self.assertIn("heat_integral", out["failures"])
        self.assertEqual(out["edge_crossings"][0]["edge_yr"], 0.35)


class Amendment2(unittest.TestCase):
    """Plan amendment 2: the c_slow numerics trials and the read-only diagnosis."""

    def test_trials_differ_from_c_slow_only_in_their_candidates(self):
        keys = MesaInputs.keys
        base = keys(HERE/"mesa"/"inlist_c_slow")
        setup = (HERE/"mesa"/"setup.sh").read_text(encoding="utf-8")
        t1 = {"max_number_retries": "-1"}
        t2 = {**t1, "delta_lg_star_mass_limit": "2.5d-4", "delta_lg_star_mass_hard_limit": "5d-4"}
        t3 = {**t2, "use_superad_reduction": ".true.", "Pextra_factor": "2d0"}
        for name, want in (("c_slow_t1", t1), ("c_slow_t2", t2), ("c_slow_t3", t3)):
            with self.subTest(name):
                k = keys(HERE/"mesa"/f"inlist_{name}")
                diff = {key: k.get(key) for key in set(base) | set(k) if base.get(key) != k.get(key)}
                self.assertEqual(diff, {**want, "save_model_filename": f"'final_{name}.mod'",
                                        "star_mass_max_limit": "20d0", "x_logical_ctrl(6)": ".false.",
                                        "x_ctrl(10)": "24d0"})
                self.assertIn(name, setup)
        self.assertNotIn("c_slow_t1", PLAN["runs"])

    def test_amendment_2_is_recorded_after_1_and_plan_unchanged(self):
        import hashlib
        am = json.loads((HERE/"plan-amendments.json").read_text(encoding="utf-8"))
        self.assertEqual([a["number"] for a in am["amendments"]], [1, 2, 3, 4, 5])
        self.assertEqual(hashlib.sha256((HERE/"plan.json").read_bytes()).hexdigest(), am["plan_sha256"])
        a2 = am["amendments"][1]
        self.assertEqual([c[:3] for c in a2["stage_b_trials"]["candidates_in_order"]], ["T1:", "T2,", "T3,"])

    def test_diagnose_counts_retries_by_mass_and_reads_the_last_profile(self):
        from experiments.s08 import diagnose
        d = Path(tempfile.mkdtemp())
        (d/"LOGS").mkdir()
        hist = ["a b", "1 2", "", "1 2 3 4 5 6", "model_number star_age star_mass num_retries log_L log_R"]
        for m, (age, mass, ret) in enumerate([(0.1, 1.0, 0), (1, 1.4, 2), (2, 1.6, 5), (3, 2.1, 5), (4, 2.2, 9)], 1):
            hist.append(f"{m} {age} {mass} {ret} 4.0 1.5")
        (d/"LOGS"/"history.data").write_text("\n".join(hist)+"\n", encoding="utf-8")
        prof = ["model_number star_mass", "5 2.2", "", "1 2 3 4", "zone mass logT logRho"]
        prof += [f"{z} {2.2-z*0.01} {3+z*0.01} {-8+z*0.01}" for z in range(1, 120)]
        (d/"LOGS"/"profile1.data").write_text("x\n", encoding="utf-8")
        (d/"LOGS"/"profile2.data").write_text("\n".join(prof)+"\n", encoding="utf-8")
        out = diagnose.diagnose(d)
        self.assertEqual(out["last"]["num_retries"], 9)
        self.assertEqual([(b["mass_from"], b["retries"]) for b in out["retries_by_mass"]], [(1, 2), (1.5, 3), (2, 4)])
        self.assertAlmostEqual(out["last"]["L_over_LEdd_es"], 1e4/(diagnose.LEDD_PER_MSUN*2.2))
        self.assertEqual(out["profile"]["file"], "profile2.data")
        self.assertEqual([z["zone"] for z in out["profile"]["zones"]], [73, 100])
        self.assertAlmostEqual(out["profile"]["zones"][0]["logT"], 3.73)
        self.assertEqual(out["profile"]["zones_numbered_from_surface"], 119)
        self.assertIn("clues only", out["note"])

    def test_trial_runs_under_an_outside_24_hour_clock(self):
        sh = (HERE/"mesa"/"trial.sh").read_text(encoding="utf-8")
        self.assertIn('timeout -k 5m 24h "$here/launch.sh" "$run"', sh)
        self.assertTrue(os.access(HERE/"mesa"/"trial.sh", os.X_OK))

    def test_scored_runs_keep_a_cumulative_outside_clock_across_restarts(self):
        import subprocess
        fake, run = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        for name, body in (("launch.sh", "sleep 5"), ("restart.sh", "exit 0")):
            (fake/name).write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
            (fake/name).chmod(0o755)
        env = {**os.environ, "S08_SCRIPTS": str(fake), "S08_LIMIT_S": "3", "S08_BEAT_S": "1"}
        sh = str(HERE/"mesa"/"scored.sh")
        first = subprocess.run([sh, str(run), "fresh"], env=env, capture_output=True)
        self.assertEqual(first.returncode, 124)
        log = (run/"supervised.log").read_text(encoding="utf-8").splitlines()
        self.assertTrue(log[-1].startswith("supervised end ") and log[-1].endswith("exit 124"), log)
        again = subprocess.run([sh, str(run), "restart"], env=env, capture_output=True)
        self.assertEqual(again.returncode, 124)
        self.assertIn("supervised refused", (run/"supervised.log").read_text(encoding="utf-8"))
        # a session that a host interruption ended is counted up to its last beat
        run2 = Path(tempfile.mkdtemp())
        (run2/"supervised.log").write_text("supervised start 1000 mode fresh used 0 left 10 host x\n", encoding="utf-8")
        (run2/"supervised.beat").write_text("1008\n", encoding="utf-8")
        env["S08_LIMIT_S"] = "10"
        ok = subprocess.run([sh, str(run2), "restart"], env=env, capture_output=True)
        self.assertEqual(ok.returncode, 0)
        text = (run2/"supervised.log").read_text(encoding="utf-8")
        self.assertIn("supervised closed_by_beat 1008", text)
        self.assertIn("mode restart used 8 left 2", text)

    def test_energy_finds_where_the_check_fails_and_why(self):
        from experiments.s08 import energy
        d = Path(tempfile.mkdtemp())
        (d/"LOGS").mkdir()
        cols = ("model_number star_age star_mass log_dt num_retries s05_L_intrinsic_lsun "
                "s05_L_other_internal_lsun s05_run_E_err_erg s05_max_rel_E_err_Ldt")
        hist = ["a", "1", "", "1 2", cols]
        age, err, mx = 0.0, 0.0, 0.0
        for m in range(1, 41):
            dt = 1e-2 if m <= 20 else 1e-5               # the step collapses after model 20
            age += dt
            de = 1e37                                     # a constant error per step
            ldt = 1e3*3.828e33*dt*3.1556926e7
            err += de
            mx = max(mx, de/ldt) if m > 1 else 0.0
            hist.append(f"{m} {age} {1+m*0.05} {math.log10(dt)} {0 if m <= 20 else m-20} 1e3 10 {err} {mx}")
        (d/"LOGS"/"history.data").write_text("\n".join(hist)+"\n", encoding="utf-8")
        out = energy.energy(d, 0.5)
        first = out["running_max_first_over"]["0.001"]
        self.assertEqual(first["model"], 21)
        self.assertEqual(out["retries_first_reach"]["1"]["model"], 21)
        late = out["by_mass"][-1]
        self.assertAlmostEqual(late["median_abs_err_erg"]/1e37, 1.0)
        self.assertAlmostEqual(late["median_other_share_of_L"], 0.01)
        self.assertEqual(out["largest_steps"][0]["dt_yr"], 1e-5)

    def _trial_run(self, masses, stop, exit_code=0, nuc=0.0):
        d = Path(tempfile.mkdtemp())
        (d/"LOGS").mkdir()
        (d/"inflow.dat").write_text("# t_yr gain_msun\n2\n0 0\n100 100\n", encoding="utf-8")
        cols = ("model_number star_age star_mass log_dt log_R s05_max_rel_E_err_Ldt s05_h1_central_msun "
                "s05_run_dh1_nuc_msun s05_run_dh1_mix_msun s08_delivered_msun s08_wall_s s08_pairs_confirmed")
        hist = ["a", "1", "", "1 2", cols]
        for m, mass in enumerate(masses, 1):
            age = mass-1.0
            hist.append(f"{m} {age} {mass} -1 1 1e-6 {0.7*mass} {nuc*m} 0 {age} {60.0*m} 3")
        (d/"LOGS"/"history.data").write_text("\n".join(hist)+"\n", encoding="utf-8")
        (d/"LOGS"/"s08_stop.txt").write_text(stop+"\n", encoding="utf-8")
        (d/"trial.log").write_text(f"trial start x\ntrial end x exit {exit_code}\n", encoding="utf-8")
        return d

    def test_trial_gate_is_blind_to_the_classifier_and_needs_the_20_msun_stop(self):
        from experiments.s08 import trial
        ok = self._trial_run([1.0, 5.0, 12.0, 20.0], "mesa 7 0 4 1.9E+01 2.0E+01 240")
        out = trial.check(ok)
        self.assertTrue(out["gate"]["terminal"], out)
        self.assertEqual(out["central_h1"]["state"], "unevaluated")
        self.assertNotIn("pairs", json.dumps(out["gate"]))
        self.assertEqual(out["controls"]["atm_option"], "default")
        short = trial.check(self._trial_run([1.0, 5.0, 12.0], "follow_through_nine_pairs 0 0 3 1.1E+01 1.2E+01 180"))
        self.assertFalse(short["gate"]["terminal"])
        self.assertFalse(short["pass"])
        cut = trial.check(self._trial_run([1.0, 5.0, 12.0], "mesa 0 0 3 1.1E+01 1.2E+01 180", exit_code=124))
        self.assertTrue(cut["gate"]["wall_censored"])
        self.assertFalse(cut["pass"])

    def test_trial_prefix_matches_attempt_1_only_where_attempt_1_went(self):
        from experiments.s08 import trial
        a1 = self._trial_run([1.0, 5.0, 12.0], "mesa 106 3 3 1.1E+01 1.2E+01 180")
        t1 = self._trial_run([1.0, 5.0, 12.0, 20.0], "mesa 7 0 4 1.9E+01 2.0E+01 240")
        p = trial.prefix(trial.reader.retained(trial.reader.parse(t1/"LOGS"/"history.data"))[0],
                         trial.reader.retained(trial.reader.parse(a1/"LOGS"/"history.data"))[0])
        self.assertTrue(p["pass"], p)
        self.assertEqual((p["models_compared"], p["through_model"]), (3, 3))
        moved = self._trial_run([1.0, 5.0, 12.000001, 20.0], "mesa 7 0 4 1.9E+01 2.0E+01 240")
        p = trial.prefix(trial.reader.retained(trial.reader.parse(moved/"LOGS"/"history.data"))[0],
                         trial.reader.retained(trial.reader.parse(a1/"LOGS"/"history.data"))[0])
        self.assertFalse(p["pass"])


class Record(unittest.TestCase):
    """S08's run record: c_slow 'not computed', nothing else scored; amendment 5 stopped at A2."""

    def test_record_matches_the_plan_and_the_trials(self):
        import hashlib
        rec = json.loads((HERE/"record.json").read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256((HERE/"plan.json").read_bytes()).hexdigest(), rec["plan_sha256"])
        self.assertIn("'not computed by this engine'", PLAN["run_rules"]["verdicts"]["not_computed"])
        v = rec["verdicts"]
        self.assertEqual(v["c_slow"]["verdict"], "not computed by this engine")
        self.assertEqual(v["c_slow"]["at"]["model"], 4446)
        self.assertAlmostEqual(v["c_slow"]["at"]["star_mass_msun"] - 1.0, v["c_slow"]["at"]["delivered_msun"], places=3)
        not_run = " ".join(v["not_run"])
        for run in PLAN["runs"]:
            if run not in ("c_slow", "order"):
                self.assertIn(run, not_run)
        self.assertEqual([a["scored"] for a in rec["attempts"]], [True, False, False])
        numbers = [a["number"] for a in json.loads((HERE/"plan-amendments.json").read_text(encoding="utf-8"))["amendments"]]
        self.assertEqual(rec["amendments"], numbers[:len(rec["amendments"])])   # recorded under 1-5
        self.assertEqual(rec["amendments"], [1, 2, 3, 4, 5])

    def test_amendment_5_stopped_at_a2(self):
        rec = json.loads((HERE/"record.json").read_text(encoding="utf-8"))
        a = rec["amendment_5"]
        self.assertEqual(a["c_slow"]["by_status"], {"needs replay": 4, "indeterminate": 1})
        self.assertEqual(a["c_slow"]["indeterminate_event"]["attempted_model"], 4446)
        self.assertEqual(a["c_slow"]["history"]["last_model"], 4445)
        self.assertTrue(a["c_slow"]["verdict"].startswith("stop:"))
        for phrase in ("rule 9", "T4 was not considered", "no replay was run", "closed"):
            self.assertIn(phrase, a["result"])
        self.assertIn("4445", rec["verdicts"]["c_slow"]["model_note"])
        self.assertEqual(rec["attempts"][0]["last_accepted"]["model"], 4445)       # Dots, c81923f, finding 1
        self.assertEqual(rec["verdicts"]["c_slow"]["last_accepted"]["model"], 4445)
        self.assertIn("stop line", rec["verdicts"]["c_slow"]["at"]["source"])
        self.assertEqual(rec["attempts"][0]["stop_line"]["model_attempted"], 4446)


def _profile(path, rows, head=("model_number", "1")):
    """A MESA-like profile: header names/values on lines 2-3, a zone header, then rows."""
    names = list(rows[0])
    lines = ["1 2", " ".join(head[0::2]) if False else head[0], head[1], "", "1 2 3", " ".join(names)]
    lines += [" ".join(repr(float(r[n])) if n != "zone" else str(int(r[n])) for n in names) for r in rows]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def _shell(nz, M=4.0, dm=0.001, tau0=2/3, dtau=1.0, start_zone=1):
    """Zones from the surface: mass at outer faces, tau at outer faces rising by dtau a zone."""
    return [{"zone": k, "mass": M - (k-1)*dm, "tau": tau0 + (k-1)*dtau} for k in range(start_zone, nz+1)]


class Amendment5(unittest.TestCase):
    """Plan amendment 5 (deeper outer boundary) and its read-only A2 depth check."""

    def test_amendment_5_is_recorded_append_only_with_the_draft_5_text(self):
        import hashlib
        am = json.loads((HERE/"plan-amendments.json").read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256((HERE/"plan.json").read_bytes()).hexdigest(), am["plan_sha256"])
        a5 = am["amendments"][4]
        self.assertEqual((a5["number"], a5["status"]), (5, "recorded"))
        self.assertIn("'Record it' (11:50:43 UTC)", a5["approved_by"])
        self.assertIn("8cf2768, 'Ready to record'", a5["reviews"])
        draft = (HERE/"drafts"/"amendment-5.md").read_bytes()
        self.assertEqual(hashlib.sha256(draft).hexdigest(), a5["text_source_sha256"])
        self.assertIn(a5["text"].strip(), draft.decode())
        for phrase in ("200/3", "stopped early by the pace rule", "`tau_factor = 100` is the sole predeclared value",
                       "`num_retries` at the end of the window is higher than at its start"):
            self.assertIn(phrase, a5["text"])
        self.assertNotIn("## For Dots", a5["text"])

    def test_source_check_finds_every_fact_and_fails_closed(self):
        from experiments.s08 import depth
        d = Path(tempfile.mkdtemp())
        for _, rel, snippets in depth.SOURCE_FACTS:
            f = d/rel
            f.parent.mkdir(parents=True, exist_ok=True)
            with f.open("a", encoding="utf-8") as fh:
                fh.write("\n".join("      " + s.replace(" ", "  ") for s in snippets) + "\n")
        inl = d/"inlist_run"
        inl.write_text("&controls\n   mesh_delta_coeff = 1.0d0\n/\n", encoding="utf-8")
        out = depth.check_source(d, inl)
        self.assertTrue(out["ok"])
        self.assertEqual(out["tau_target"], "200/3")
        inl.write_text("&controls\n   restore_mesh_on_retry = .true.\n/\n", encoding="utf-8")
        self.assertFalse(depth.check_source(d, inl)["ok"])
        (d/"atm"/"private"/"atm_t_tau_relations.f90").write_text("tau_base = 0.4116\n", encoding="utf-8")
        self.assertFalse(depth.check_source(d)["ok"])

    def test_event_list_is_frozen_with_zones_models_and_unparsed_lines(self):
        from experiments.s08 import depth
        log = "\n".join([
            " retry:  logT > hydro_mtx_max_allowed_logT         104   56386",
            " retry:  logT > hydro_mtx_max_allowed_logT         119   56387",
            " retry:  logT > hydro_mtx_max_allowed_logT          50   56388",
            " retry: solver failed      56389",
            " retry      56390",
            "      56390   3.0  other output",
        ])
        ev, bad = depth.parse_events(log, (104, 119))
        self.assertEqual([(e["zone"], e["attempted_model"], e["parent_model"]) for e in ev],
                         [(104, 56386, 56385), (119, 56387, 56386)])
        self.assertEqual(bad, [])
        self.assertEqual(depth.event_hash(ev), depth.event_hash(depth.parse_events(log, (119, 104))[0]))
        _, bad = depth.parse_events(log + "\n retry log10(dt/yr), log10(dt), retry_factor   3  10  -6.1  1.4  0.5", (104,))
        self.assertEqual(len(bad), 1)

    def test_depth_at_faces_and_a_constant_kappa_rho_shell(self):
        from experiments.s08 import depth
        R = 1e12/depth.RSUN_CM
        nz, kr = 50, 1e-11                                     # kappa*rho = 1e-11 /cm everywhere
        rows = [{"zone": k, "radius": R*(1 - 0.001*(k-1)), "opacity": 1.0, "rho": kr} for k in range(1, nz+1)]
        taus = depth.face_taus(rows, 2/3)
        for k in (1, 10, 49):
            depth_cm = (rows[0]["radius"] - rows[k]["radius"])*depth.RSUN_CM
            self.assertAlmostEqual(taus[k], 2/3 + kr*depth_cm, places=9)
        self.assertEqual(depth.inner_face_tau(taus, 10), taus[10])
        self.assertIsNone(depth.face_taus([{"zone": 1, "radius": 1.0, "opacity": 1.0}]))   # no density

    def test_a_centre_above_the_target_whose_inner_face_crosses_it_fails(self):
        from experiments.s08 import depth
        # zone 3's centre (between faces 3 and 4) would be about 66; its inner face is 67 > 200/3
        rows = [{"zone": k, "mass": 4.0 - 0.001*(k-1), "tau": t} for k, t in enumerate([1, 30, 65, 67, 90], 1)]
        taus = depth.face_taus(rows)
        self.assertGreater(depth.inner_face_tau(taus, 3), 200/3)
        self.assertEqual(depth.bound_from_centres([1, 20, 66, 80], 3), 80)
        self.assertIsNone(depth.bound_from_centres([1, 20, 10, 80], 2))     # not monotonic

    def test_mapping_uses_exterior_mass_not_the_zone_index(self):
        from experiments.s08 import depth
        parent = _shell(400, M=4.0, dm=0.001, dtau=0.5)        # tau at inner face of k = 2/3 + 0.5 k
        child_same = _shell(200, M=4.0, dm=0.001)
        d_same = depth.mapped_depth(child_same, 100, parent, depth.face_taus(parent))
        self.assertAlmostEqual(d_same, 2/3 + 0.5*101)           # widened touch includes the next zone
        child_remeshed = _shell(200, M=4.0, dm=0.002)          # same zone count, zone 100 twice as deep
        d_re = depth.mapped_depth(child_remeshed, 100, parent, depth.face_taus(parent))
        self.assertAlmostEqual(d_re, 2/3 + 0.5*201)             # beyond the 200/3 target; index 100 would pass
        self.assertGreater(d_re, 200/3)
        self.assertIsNone(depth.mapped_depth(child_remeshed, 100, parent[:150], depth.face_taus(parent[:150])))   # reaches the centre
        self.assertLess(d_same, 200/3)

    def _run(self, events, accepted_to, profiles, photos=(1000, 2000)):
        d = Path(tempfile.mkdtemp())
        (d/"LOGS").mkdir()
        (d/"photos").mkdir()
        for p in photos:
            (d/"photos"/str(p)).write_text("", encoding="utf-8")
        (d/"photos"/"x446").write_text("", encoding="utf-8")
        (d/"run.log").write_text("\n".join(f" retry:  logT > hydro_mtx_max_allowed_logT {z:>11d} {m:>7d}"
                                           for z, m in events) + "\n", encoding="utf-8")
        hist = ["a b", "1 2", "", "1 2 3", "model_number star_age star_mass num_retries"]
        hist += [f"{m} {m*1e-3} {4.0+m*1e-9} 0" for m in range(1, accepted_to+1)]
        (d/"LOGS"/"history.data").write_text("\n".join(hist)+"\n", encoding="utf-8")
        idx = [f"{len(profiles)} models."]
        for n, (m, rows) in enumerate(sorted(profiles.items()), 1):
            _profile(d/"LOGS"/f"profile{n}.data", rows)
            idx.append(f"{m} 1 {n}")
        (d/"LOGS"/"profiles.index").write_text("\n".join(idx)+"\n", encoding="utf-8")
        return d

    def test_check_passes_needs_a_replay_or_stops(self):
        from experiments.s08 import depth
        shallow = _shell(300, dtau=0.1)                        # inner face of zone 104 at about 11
        d = self._run([(104, 1501), (119, 1502)], 1600, {1500: shallow, 1501: shallow, 1502: shallow})
        out = depth.check(d, (104, 119), mesa_dir=None)
        self.assertEqual(out["by_status"], {"pass": 2})
        self.assertTrue(out["verdict"].startswith("stop: source facts not checked"))
        d = self._run([(104, 2501), (119, 2700)], 3000, {2500: shallow})
        out = depth.check(d, (104, 119))
        self.assertEqual(out["by_status"], {"needs replay": 2})
        self.assertEqual(out["replay_would_need"]["from_photo"], 2000)       # strictly before 2500
        self.assertEqual(out["replay_would_need"]["profiles_at_models"], [2500, 2700])
        d = self._run([(104, 1501), (119, 1601)], 1600, {1500: shallow, 1501: shallow})
        out = depth.check(d, (104, 119))
        self.assertEqual(out["by_status"].get("indeterminate"), 1)         # 1601 never accepted
        self.assertIn("1 event(s) failed or indeterminate", out["verdict"])
        out = depth.check(d, (104, 119, 73))
        self.assertIn("no event for zone 73", out["verdict"])
        notau = [{"zone": r["zone"], "mass": r["mass"]} for r in shallow]
        d = self._run([(104, 1501)], 1600, {1500: notau, 1501: notau})
        out = depth.check(d, (104,))
        self.assertIn("optical depth or opacity in the parent's profile", out["events_detail"][0]["missing"])

    def test_replay_comparison_ignores_wall_time_only(self):
        from experiments.s08 import depth
        d = Path(tempfile.mkdtemp())
        head = ["a", "1", "", "1 2 3 4", "model_number star_mass num_retries s08_wall_s s08_pairs_mask"]

        def write(name, rows):
            (d/name).write_text("\n".join(head + rows) + "\n", encoding="utf-8")
        orig = [f"{m} 3.93{m} {m} {m*10}.5 0" for m in range(1, 8)]
        write("o", orig)
        write("r", [f"{m} 3.93{m} {m} {m*99}.1 0" for m in range(4, 8)])            # timing only
        self.assertTrue(depth.compare_histories(d/"o", d/"r", 4, 7)["ok"])
        write("r", [f"{m} 3.93{m} {m} 1.0 {1 if m == 6 else 0}" for m in range(4, 8)])
        res = depth.compare_histories(d/"o", d/"r", 4, 7)
        self.assertFalse(res["ok"])
        self.assertEqual(res["differing"], [{"model": 6, "columns": ["s08_pairs_mask"]}])
        self.assertNotIn("1", json.dumps(res["differing"]).replace("s08", ""))    # names, not values
        write("r", [f"{m} 3.93{m} {m} 1.0 0" for m in (4, 5, 7)])
        self.assertEqual(depth.compare_histories(d/"o", d/"r", 4, 7)["missing_models"], [6])
        self.assertFalse(depth.compare_histories(d/"o", d/"r", 5, 4)["ok"])          # empty comparison

    def test_pace_threshold_uses_saved_decimals(self):
        from experiments.s08 import depth
        self.assertLess(4.135 - 3.935, 0.2)                                           # float would stop
        self.assertFalse(depth.pace_gain_below("3.935", "4.135"))                     # exactly 0.20 continues
        self.assertTrue(depth.pace_gain_below("3.935", "4.125"))



class Grey(unittest.TestCase):
    """grey.py: Peter's 'Write the check', a rough read-only depth estimate (not A2, not a gate)."""

    def test_relation_round_trips(self):
        from experiments.s08 import grey
        self.assertAlmostEqual(grey.grey_tau(5000.0, 5000.0), 2/3)
        self.assertAlmostEqual(grey.grey_T(2/3, 5000.0), 5000.0)
        self.assertAlmostEqual(grey.grey_tau(grey.grey_T(200/3, 5500.0), 5500.0), 200/3)
        self.assertAlmostEqual(grey.grey_T(200/3, 1.0), (0.75*(200/3+2/3))**0.25)

    def test_estimate_zones_and_first_hot_zone(self):
        from experiments.s08 import grey
        teff = 5000.0
        temps = [5000, 6000, 7370, 9160, 12000, 14000, 20000]
        rows = [{"zone": k+1, "mass": 4.0-0.001*k, "logT": math.log10(t)} for k, t in enumerate(temps)]
        out = grey.estimate(rows, teff, [3, 4, 9], star_mass=4.0)
        self.assertAlmostEqual(out["zones"]["3"]["grey_tau"], 4/3*(7370/5000)**4-2/3)
        self.assertTrue(out["zones"]["3"]["above_tau_target"])
        self.assertTrue(out["zones"]["4"]["above_tau_target"])
        self.assertIn("missing", out["zones"]["9"]["status"])
        self.assertAlmostEqual(out["T_at_tau_target_K"], 5000*(0.75*(200/3+2/3))**0.25)
        self.assertEqual(out["first_zone_at_or_above_T_target"]["zone"], 6)   # 14,000 K >= about 13,300 K
        self.assertAlmostEqual(out["first_zone_at_or_above_T_target"]["exterior_mass_msun"], 0.005)
        with self.assertRaises(ValueError):
            grey.estimate(rows, 0.0, [3])

    def test_run_reads_header_teff_and_history(self):
        from experiments.s08 import grey
        with tempfile.TemporaryDirectory() as t:
            logs = Path(t)/"LOGS"
            logs.mkdir()
            (logs/"profiles.index").write_text("1 models\n4400 1 23\n", encoding="utf-8")
            prof = ["1 2 3", "model_number Teff star_mass", "4400 5200.0 3.9", "", "1 2 3", "zone mass logT"]
            prof += [f"{k} {3.9-0.01*k!r} {math.log10(5200*(1+k)):.6f}" for k in range(1, 6)]
            (logs/"profile23.data").write_text("\n".join(prof)+"\n", encoding="utf-8")
            (logs/"history.data").write_text("1 2\na b\n1 2\n\n1 2 3 4\nmodel_number star_age star_mass log_Teff\n"
                                              "4399 24.0 3.89 3.71\n4400 24.1 3.9 3.716\n", encoding="utf-8")
            out = grey.run(t, 4400, [2, 3])
            self.assertEqual(out["teff_profile_header_K"], 5200.0)
            self.assertAlmostEqual(out["teff_history_K"], 10**3.716)
            self.assertEqual(out["teff_K"], 5200.0)
            self.assertIn("not A2", out["what"])
            self.assertIn("no saved profile", grey.run(t, 4000, [2])["status"])


if __name__ == "__main__":
    unittest.main()
