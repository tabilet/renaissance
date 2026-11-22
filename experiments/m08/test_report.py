"""Deterministic checks of signed branches and aperture reporting."""

import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from experiments.m08.report import (PAIR_NAMES, SOURCE_FIELDS, build_report,
                                    compare_fields, convergence, write_csv)

PARAMS = {"omega_m_h2": .1424, "A_s": 2.1e-9, "n_s": .965}


def make_archive():
    k = np.array([1., 10., 30., 300., 600., 800.])
    z = np.array([10., 20., 150., 200.])
    shape = (2, len(z), len(k))
    dataset = {"k_mpc": k, "z": z, "z_match": z[-2:]}
    for branch in {b for pair in PAIR_NAMES.values() for b in pair}:
        for i, field in enumerate(SOURCE_FIELDS):
            a = np.zeros(shape)
            a[:, :, :] = (i + 1) * np.arange(1, len(k) + 1)
            if branch == "no_baryon":
                a[0, :2] *= .8
                a[1, :3] *= .7
            if branch == "closure_only":
                a[:, :2] *= .95
            a[0, -1] = np.nan
            dataset[f"{branch}_{field}"] = a
    return dataset


class TestMatchedReport(unittest.TestCase):
    def test_branch_ratios_and_sensitivity(self):
        report = build_report(make_archive(), report_z=[10., 20., 150., 200.], **PARAMS)
        early = report["matching_cases"][1]
        self.assertEqual(early["z_match"], 200)
        r = early["redshifts"][0]["comparisons"]["baryon_gravity"]
        f = r["apertures"][0]["fields"]["delta_b"]
        self.assertAlmostEqual(f["sigma_change_percent"], -30)
        self.assertAlmostEqual(f["difference_sigma_percent_of_reference"], 30)
        self.assertEqual(early["redshifts"][-1]["z"], 200)
        self.assertTrue(early["redshifts"][-1]["at_match"])
        self.assertAlmostEqual(r["pointwise"]["delta_b"]["samples"][0][
            "transfer_fractional_change_percent"], -30)
        self.assertEqual(report["initial_max_abs_transfer_differences"]["200.0"][
            "baryon_gravity"]["delta_b"], 0)
        sensitivity = report["matching_sensitivity"][0]["redshifts"]
        self.assertEqual([s["z"] for s in sensitivity], [10., 20.])
        self.assertAlmostEqual(sensitivity[0]["comparisons"]["baryon_gravity"][0][
            "sigma_change_difference_pp"]["delta_b"], -10)
        json.dumps(report, allow_nan=False)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "apertures.csv"
            write_csv(path, report)
            self.assertIn("difference_sigma_percent_of_reference", path.read_text().splitlines()[0])
            self.assertIn("200.0,10.0,False,baryon_gravity,100000.0", path.read_text())

    def test_reference_zeros_and_sign_reversal(self):
        k = np.array([1., 10., 40.])
        a = {f: np.array([1., 0., -1.]) for f in SOURCE_FIELDS}
        b = {f: np.array([-1., 1., -0.5]) for f in SOURCE_FIELDS}
        result = compare_fields(k, b, a, stat_args=PARAMS, sample_indices=[0, 1, 2])
        pointwise = result["pointwise"]["delta_b"]
        self.assertEqual(pointwise["sign_reversal_count"], 1)
        self.assertEqual(pointwise["excluded_reference_count"], 1)
        self.assertEqual(pointwise["samples"][0]["transfer_fractional_change_percent"], -200)
        self.assertIsNone(pointwise["samples"][1]["transfer_fractional_change_percent"])
        self.assertEqual(pointwise["samples"][1]["signed_transfer_change"], 1.)
        self.assertEqual(pointwise["samples"][2]["transfer_fractional_change_percent"], -50)
        self.assertIsNone(result["apertures"][0]["fields"]["Theta_b_minus_Theta_c"][
            "difference_sigma_percent_of_reference"])

    def test_convergence_keeps_support_and_paired_branch_denominator(self):
        tight, loose = make_archive(), make_archive()
        loose["no_baryon_delta_b"][:, 0] *= 1.01
        result = convergence(tight, nominal=loose, report_z=[10., 20.], **PARAMS)
        self.assertEqual(result["alternative_k_support_and_samples"]["half_grid"],
                         [1., 800., 4])
        changes = result["max_absolute_change_of_paired_response_in_percentage_points"]
        self.assertAlmostEqual(changes["loose_ode_tolerance"]["baryon_gravity"][
            "delta_b"]["absolute_change_pp"], .8)
        self.assertAlmostEqual(changes["half_grid"]["baryon_gravity"]["delta_b"][
            "absolute_change_pp"], 0)
        loose["k_mpc"] = loose["k_mpc"] + .01
        with self.assertRaisesRegex(ValueError, "identical coordinates"):
            convergence(tight, nominal=loose, report_z=[10.], **PARAMS)

    def test_bad_epoch_and_partial_nans_rejected(self):
        with self.assertRaisesRegex(ValueError, "exact output"):
            build_report(make_archive(), report_z=[12.], **PARAMS)
        data = make_archive()
        data["full_delta_b"][0, 0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "active z"):
            build_report(data, report_z=[10.], **PARAMS)


if __name__ == "__main__":
    unittest.main()
