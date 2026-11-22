"""Tests of source-derived S01 reference anchors (no PDF download in tests)."""

import json
from pathlib import Path
import unittest

from experiments.s01.digitize_op03 import ANCHOR_MASSES, SOURCE_SHA256, calibrated, read


class FigureDigitizationTests(unittest.TestCase):
    def test_known_vertex_interpolation_no_extrapolation_or_vertical_choice(self):
        ax=calibrated([(0,0),(1,10),(2,20)])
        ay=calibrated([(0,30),(1,20),(2,10)])
        tracks=[(0,30,10,20,.5),(10,20,20,10,.5)]
        value,u,error=read(tracks,(ax,ay),10**.5,minimum_uncertainty_dex=.01)
        self.assertAlmostEqual(value,10**.5,places=6)
        self.assertGreater(u,.01)
        self.assertIsNone(error)
        self.assertEqual(read(tracks,(ax,ay),.5,minimum_uncertainty_dex=.01)[2],
                         "outside_plotted_vector_support_no_extrapolation")
        vertical=[(0,30,10,25,.5),(10,25,10,20,.5),(10,20,20,10,.5)]
        self.assertEqual(read(vertical,(ax,ay),10,minimum_uncertainty_dex=.01)[2],
                         "vertical_trace_ambiguous_at_requested_mass")

    def test_archived_source_roles_support_and_fig5_verification(self):
        a=json.loads(Path(__file__).with_name("reference-curves.json").read_text())
        self.assertEqual(a["reference"]["pdf_sha256"],SOURCE_SHA256)
        nominal=a["cases"]["fiducial"]
        holdout=a["cases"]["quarter_fiducial"]
        self.assertEqual(nominal["mdot_msun_per_yr"],.00441)
        self.assertEqual(holdout["mdot_msun_per_yr"],nominal["mdot_msun_per_yr"]/4)
        self.assertEqual(holdout["role"],"reserved_cross_rate_holdout")
        for k,row in a["cases"].items():
            anchors={x["mass_msun"]:x for x in row["anchors"]}
            self.assertEqual(tuple(anchors),ANCHOR_MASSES)
            self.assertIsNone(anchors[.3]["L_intrinsic_lsun"])
            self.assertIsNone(anchors[.5]["L_intrinsic_lsun"])
            self.assertGreater(anchors[1]["L_intrinsic_lsun"],0.)
            self.assertLess(a["figure5_identity_crosscheck"]["cases"][k][
                "max_absolute_fractional_difference"],.01)
        f={x["mass_msun"]:x for x in nominal["anchors"]}
        h={x["mass_msun"]:x for x in holdout["anchors"]}
        self.assertAlmostEqual(f[1]["radius_rsun"],46.34,delta=.02)
        self.assertGreater(h[4]["L_intrinsic_lsun"],50*f[4]["L_intrinsic_lsun"])


if __name__=="__main__":
    unittest.main()
