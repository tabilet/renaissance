"""Parameter files: golden files for each variant, variants differing from the main run only
where the plan says, chunk files from the schedule, and placeholders refused until filled."""
import os
import unittest

from experiments.stg04_3d.params import generator as g

GOLDEN = os.path.join(os.path.dirname(__file__), "golden")


class Golden(unittest.TestCase):
    def test_segment1_golden_files(self):
        for name, cfg in g.VARIANTS.items():
            with open(os.path.join(GOLDEN, f"{name}.segment1.enzo")) as f:
                self.assertEqual(g.render(g.segment1(cfg)), f.read(), name)

    def test_chunk_golden_files(self):
        cs = g.chunks(g.MAIN)
        for fn, p in (("main.iA.chunk001.enzo", cs[0]), ("main.iA.last.enzo", cs[-1])):
            with open(os.path.join(GOLDEN, fn)) as f:
                self.assertEqual(g.render(p), f.read(), fn)

    def test_variants_differ_only_where_the_plan_says(self):
        main = g.segment1(g.MAIN)
        for name, cfg in g.VARIANTS.items():
            other = g.segment1(cfg)
            diff = {k for k in main if main[k] != other.get(k)} | (set(other) - set(main))
            self.assertLessEqual(diff, g.VARIANT_KEYS, name)
        self.assertEqual(g.VARIANTS["T2"].seed, g.S_MAIN + 1)
        self.assertEqual(g.VARIANTS["T3"].seed, g.S_MAIN + 2)
        self.assertEqual(g.segment1(g.VARIANTS["T2"])["TopGridDimensions"], "128 128 128")

    def test_main_run_settings(self):
        p = g.segment1(g.MAIN)
        for k, v in {"primordial_chemistry": "2", "MaximumRefinementLevel": "8",
                     "RefineByJeansLengthSafetyFactor": "4", "UseMinimumPressureSupport": "1",
                     "MinimumPressureSupportParameter": "16", "DualEnergyFormalism": "1",
                     "WritePotential": "1", "cmb_temperature_floor": "1"}.items():
            self.assertEqual(p[k], v, k)

    def test_one_chunk_per_save(self):
        self.assertEqual(len(g.chunks(g.MAIN)), 153 + 6)
        self.assertEqual(len(g.chunks(g.VARIANTS["main"].__class__("m", option="B", combination="iv"))), 21 + 5)

    def test_placeholders_refused_until_filled(self):
        p = g.segment1(g.MAIN)
        with self.assertRaises(ValueError):
            g.render(p, require_complete=True)
        filled = g.fill(p, {n: "x" for n in g.PLACEHOLDERS})
        g.render(filled, require_complete=True)


if __name__ == "__main__":
    unittest.main()
