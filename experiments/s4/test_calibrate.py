"""Attempt-bound resume (Dots finding 3): nothing from another configuration is reused."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from experiments.s4 import calibrate as cb
from experiments.s4 import methods as me
from experiments.s4.test_methods import write_attempts


def tiny_fit():
    return me.Fit(standard={}, feature_mu=[], feature_sd=[], r2_mu=[], r2_sd=[], velocity_mu=[],
                  velocity_sd=[], weights={}, velocity_weights={}, q={}, dev_scores={},
                  mean_selections={"R4": 1.}, report={})


def cal_rows(n):
    base = dict(two_sided=False, positive=False, harm=False, subset_claim=False,
                changed_recovery=True, changed_selection=True)
    return [dict(base, index=i) for i in range(n)]


def pre_rows(n):
    sub = dict(half_width=1., N_S=6)
    return [dict(index=i, half_width=4., n_truth=48, flagged_share=0., subsets=dict(S1=sub, S2=sub))
            for i in range(n)]


def fake_job(kind, index, size, sigma, draws):
    return dict(index=index, size=size, sigma=sigma, draws=draws)


class Attempts(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.fit = tiny_fit()
        (Path(self.out)/"fit.json").write_text(self.fit.to_json())
        self.code = cb.code_digest()
        self.write_sigma(.3)

    def write_sigma(self, sigma, **over):
        cb._dump(Path(self.out)/"sigma-54.json",
                 dict(dict(fit_digest=self.fit.digest(), code_digest=self.code, size=54, sigma=sigma), **over))

    def run_cal(self, count, draws=10):
        a = SimpleNamespace(out_dir=self.out, size=54, draws=draws, workers=1, progress=1000)
        with mock.patch.object(cb, "_job", fake_job):
            cb._run(a, "calibration", count)
        cfg = cb.attempt_config("calibration", self.out, 54, draws, self.fit, self.code)
        return cb.attempt_dir(self.out, cfg)

    def test_changed_sigma_starts_new_attempt(self):
        first = self.run_cal(5)
        self.write_sigma(.4)
        second = self.run_cal(3)
        self.assertNotEqual(first, second)
        self.assertEqual(len(cb.read_rows(first/"rows.jsonl")), 5)
        rows = cb.read_rows(second/"rows.jsonl")
        self.assertEqual([r["sigma"] for r in rows], [.4]*3)

    def test_resume_adds_only_missing(self):
        d = self.run_cal(4)
        d2 = self.run_cal(7)
        self.assertEqual(d, d2)
        self.assertEqual(sorted(r["index"] for r in cb.read_rows(d/"rows.jsonl")), list(range(7)))

    def test_changed_draws_starts_new_attempt(self):
        self.assertNotEqual(self.run_cal(2, draws=10), self.run_cal(2, draws=20))

    def test_sigma_from_another_fit_or_code_refused(self):
        for over in (dict(fit_digest="0"*64), dict(code_digest="0"*64), dict(size=108)):
            self.write_sigma(.3, **over)
            with self.assertRaises(cb.ConfigError):
                self.run_cal(1)

    def test_interrupted_write_is_repaired(self):
        d = self.run_cal(3)
        with open(d/"rows.jsonl", "a") as fh:
            fh.write('{"index": 3, "sig')
        d = self.run_cal(5)
        rows = cb.read_rows(d/"rows.jsonl")
        self.assertEqual(sorted(r["index"] for r in rows), list(range(5)))

    def test_duplicate_index_refused(self):
        d = self.run_cal(2)
        line = (d/"rows.jsonl").read_text().splitlines()[0]
        with open(d/"rows.jsonl", "a") as fh:
            fh.write(line + "\n")
        with self.assertRaises(cb.ConfigError):
            self.run_cal(3)

    def test_tampered_config_refused(self):
        d = self.run_cal(1)
        cfg = json.loads((d/"config.json").read_text())
        cfg["draws"] = 99
        (d/"config.json").write_text(json.dumps(cfg))
        with self.assertRaises(cb.ConfigError):
            self.run_cal(2)

    def test_records_cache_keyed_by_code(self):
        a = cb.Records(self.out, self.fit, "a"*64).dir
        b = cb.Records(self.out, self.fit, "b"*64).dir
        self.assertNotEqual(a, b)


class Summarize(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.fit = tiny_fit()
        (Path(self.out)/"fit.json").write_text(self.fit.to_json())

    def test_missing_index_is_incomplete(self):
        cal = [r for r in cal_rows(1001) if r["index"] != 17]
        write_attempts(self.out, self.fit, cal, pre_rows(200))
        res = cb.summarize(self.out, 54)
        self.assertFalse(res["attempts"]["calibration"]["complete"])
        self.assertEqual(res["attempts"]["calibration"]["first_missing"], [17])
        self.assertFalse(res["calibration"]["passed"])
        self.assertTrue(res["holdout_size"].startswith("not decided"))

    def test_duplicate_index_refused(self):
        write_attempts(self.out, self.fit, cal_rows(1000) + cal_rows(1), pre_rows(200))
        with self.assertRaises(cb.ConfigError):
            cb.summarize(self.out, 54)

    def test_changed_sigma_file_orphans_old_attempt(self):
        write_attempts(self.out, self.fit, cal_rows(1000), pre_rows(200))
        cb._dump(Path(self.out)/"sigma-54.json", dict(fit_digest=self.fit.digest(),
                                                      code_digest=cb.code_digest(), size=54, sigma=.5))
        res = cb.summarize(self.out, 54)
        self.assertEqual(res["attempts"]["calibration"]["status"], "no matching attempt")
        self.assertNotIn("calibration", res)

    def test_complete_passes(self):
        write_attempts(self.out, self.fit, cal_rows(1000), pre_rows(200))
        res = cb.summarize(self.out, 54)
        self.assertTrue(res["calibration"]["passed"])
        self.assertEqual(res["holdout_size"], 54)

    def test_two_draws_need_a_choice(self):
        write_attempts(self.out, self.fit, cal_rows(1000), pre_rows(200), draws=2000)
        write_attempts(self.out, self.fit, cal_rows(1000), pre_rows(200), draws=1000)
        res = cb.summarize(self.out, 54)
        self.assertTrue(res["attempts"]["calibration"]["status"].startswith("more than one"))
        self.assertEqual(cb.summarize(self.out, 54, draws=2000)["holdout_size"], 54)


    def test_unequal_draws_refused(self):
        # Dots, 080eafa: calibration and precision must use the same draws.
        write_attempts(self.out, self.fit, cal_rows(1000), pre_rows(200), draws=2000, pre_draws=1000)
        with self.assertRaises(cb.ConfigError):
            cb.summarize(self.out, 54)

    def test_row_from_another_attempt_refused(self):
        cal = cal_rows(1000)
        cal[5]["attempt"] = "0123456789abcdef"
        write_attempts(self.out, self.fit, cal, pre_rows(200))
        with self.assertRaises(cb.ConfigError):
            cb.summarize(self.out, 54)

    def test_row_with_other_draws_refused(self):
        pre = pre_rows(200)
        pre[7]["draws"] = 1000
        write_attempts(self.out, self.fit, cal_rows(1000), pre)
        with self.assertRaises(cb.ConfigError):
            cb.summarize(self.out, 54)

    def test_config_not_matching_its_directory_refused(self):
        write_attempts(self.out, self.fit, cal_rows(1000), pre_rows(200))
        cfg_path = next((Path(self.out)/"attempts").glob("calibration-*/config.json"))
        cfg = json.loads(cfg_path.read_text())
        cfg["per_kind"] = 7
        cfg_path.write_text(json.dumps(cfg))
        with self.assertRaises(cb.ConfigError):
            cb.summarize(self.out, 54)


class Environment(unittest.TestCase):
    def test_mismatch_refused_without_override(self):
        with mock.patch.object(cb, "env_problems", return_value=["numpy 9.9, locked 2.3.5"]):
            self.assertEqual(cb.main(["summarize", "--out-dir", tempfile.mkdtemp()]), 2)

    def test_workers_must_be_positive(self):
        with self.assertRaises(SystemExit):
            cb.main(["calibrate", "--out-dir", "x", "--workers", "0"])

    def test_locked_environment_here(self):
        self.assertEqual(cb.env_problems(), [])


if __name__ == "__main__":
    unittest.main()
