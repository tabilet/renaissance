"""Tests that the number check passes on the draft and catches planted errors."""

import copy
import unittest
from unittest import mock

from experiments.m21 import check_numbers as cn
from experiments.m21 import report


def draft():
    with open(cn.DRAFT) as f:
        return f.read()


class CheckNumbers(unittest.TestCase):
    def test_draft_passes(self):
        r = cn.check()
        self.assertEqual(r["problems"], [])
        self.assertGreater(r["table1_values"], 150)
        self.assertGreater(r["counts"]["source"], 250)
        self.assertGreater(r["claims"], 15)

    def planted(self, old, new):
        text = draft()
        self.assertIn(old, text)
        return cn.check(text.replace(old, new, 1))["problems"]

    def test_wrong_prose_value(self):
        self.assertTrue(self.planted("spans 381-fold", "spans 380-fold"))

    def test_wrong_range_end(self):
        self.assertTrue(self.planted("seeds are 0.0088 to", "seeds are 0.0089 to"))

    def test_wrong_table_cell(self):
        self.assertTrue(self.planted("47.5 / 1,517 / 5,383 | 78.2", "47.5 / 1,517 / 5,393 | 78.2"))

    def test_table_cell_rounded_to_hundreds(self):
        # Dots' finding: 5,383 printed as 5,400 used to pass as "rounded to the hundred".
        self.assertTrue(self.planted("47.5 / 1,517 / 5,383 | 78.2", "47.5 / 1,517 / 5,400 | 78.2"))

    def test_missing_sink_value(self):
        self.assertTrue(self.planted("47.5 / 1,517 / 5,383 | 78.2", "47.5 / 1,517 | 78.2"))

    def test_wrong_cell_count(self):
        self.assertTrue(self.planted("| 78.2 | all but outer shell |\n| `T200`",
                                     "| 78.2 | all but outer shell | |\n| `T200`"))

    def test_wrong_count(self):
        self.assertTrue(self.planted("but 9 of the 19 seeded", "but 8 of the 19 seeded"))

    def test_wrong_spelled_count(self):
        self.assertTrue(self.planted("in all five pairs", "in all six pairs"))

    def test_unchecked_spelled_counts(self):
        problems = self.planted("## Limitations", "## Limitations\n\nThirteen more, eighteen, and one.")
        for w in ("thirteen", "eighteen", "one"):
            self.assertTrue(any(f"'{w}' is not checked" in p for p in problems), w)

    def test_swapped_run_name(self):
        # Dots' finding: a run name swapped outside a checked snippet went unnoticed.
        self.assertTrue(self.planted("36,308 M☉ (`M76000`)", "36,308 M☉ (`n1e5`)"))

    def test_swapped_run_name_in_halo_pair(self):
        self.assertTrue(self.planted("`n1e3` 0.058 M☉", "`n1e5` 0.058 M☉"))

    def test_broken_bound(self):
        self.assertTrue(self.planted("within 5.1% at", "within 5.0% at"))

    def test_unchecked_number(self):
        problems = self.planted("## Limitations", "## Limitations\n\nAbout 42 more clouds.")
        self.assertTrue(any("'42' is not checked" in p for p in problems))

    def test_unknown_code_span(self):
        problems = self.planted("## Limitations", "## Limitations\n\nSee `fake_run`.")
        self.assertTrue(any("`fake_run`" in p for p in problems))

    def test_broken_link(self):
        self.assertTrue(self.planted("(../experiments/m21/plan.json)", "(../experiments/m21/plan2.json)"))

    def with_sources(self, change):
        """Problems when the draft is checked against sources altered in memory by `change`."""
        real = cn.sources()
        altered = copy.deepcopy(real)
        change(altered)
        with mock.patch.object(cn, "sources", return_value=altered):
            return cn.check()["problems"]

    def test_s08_record_disagrees_with_plan(self):
        # Dots' draft 2 finding 1: S08's history was a literal compared with itself.
        def change(s):
            s["S8"]["verdicts"]["c_slow"]["history"] = "base_acting (middle, rank 7)"
        self.assertTrue(any("S08's plan" in p for p in self.with_sources(change)))

    def test_report_rejects_mismatched_s08_record(self):
        real = report.load

        def fake(path):
            data = real(path)
            if path.endswith("s08/record.json"):
                data = copy.deepcopy(data)
                data["verdicts"]["c_slow"]["history"] = "base (fast, rank 16)"
            return data
        with mock.patch.object(report, "load", side_effect=fake):
            with self.assertRaises(ValueError):
                report.s08_history()

    def test_figure3_dash_removed(self):
        # Dots' draft 2 finding 2: removing only this dash used to pass.
        def change(s):
            s["fig3"] = s["fig3"].replace(' stroke-dasharray="5,3"><title>warmer_incoming_gas',
                                          '><title>warmer_incoming_gas')
        self.assertTrue(any("dashes" in p for p in self.with_sources(change)))

    def test_figure4_flag_removed(self):
        def change(s):
            s["fig4"] = s["fig4"].replace("warmer_incoming_gas (2; 1-2)", "warmer_incoming_gas (2)")
        self.assertTrue(any("Figure 4" in p for p in self.with_sources(change)))

    def test_figure1_star_link_solid(self):
        # The stellar step must stay an untaken dashed arrow.
        def change(s):
            i = s["fig1"].index('<g id="link-sink-star">')
            s["fig1"] = s["fig1"][:i] + s["fig1"][i:].replace(' stroke="#888888" stroke-dasharray="6,4"', ' stroke="black"', 1)
        self.assertTrue(any("dashed grey" in p for p in self.with_sources(change)))

    def test_figure1_seed_range_changed(self):
        def change(s):
            s["fig1"] = s["fig1"].replace("0.0088 to 0.065 Msun", "0.0090 to 0.065 Msun")
        self.assertTrue(any("seed range" in p for p in self.with_sources(change)))

    def test_figure1_link_status_changed(self):
        def change(s):
            s["fig1"] = s["fig1"].replace(">inflow: measured<", ">inflow: imposed<")
        self.assertTrue(any("measured, imposed or untaken" in p for p in self.with_sources(change)))

    def test_figure1_stray_number(self):
        def change(s):
            s["fig1"] = s["fig1"].replace(">no onset mass or time<", ">no onset before 3 Myr<")
        self.assertTrue(any("every number in Figure 1" in p for p in self.with_sources(change)))

    def test_qualified_value_wrong(self):
        # The paper's qualified 10-yr mass for M76000 must still round from the recomputed value.
        self.assertTrue(self.planted("| 42.499 M☉ | 42 M☉ | FND-15 |", "| 42.499 M☉ | 43 M☉ | FND-15 |"))

    def altered_record(self, change):
        real = cn.sources

        def fake():
            s = real()
            s = dict(s, PR=copy.deepcopy(s["PR"]))
            change(s["PR"]["sources"])
            return s
        with mock.patch.object(cn, "sources", fake):
            return cn.check()["problems"]

    def test_published_value_differs_from_record(self):
        def change(src):
            src["ON98"]["facts"]["core_msun"]["value"] = 6e-3
        problems = self.altered_record(change)
        self.assertTrue(any("published value" in p for p in problems), problems)

    def test_record_value_not_in_its_quote(self):
        def change(src):
            src["S23"]["facts"]["infall_high"]["as_quoted"] = "6.2e-3"
        problems = self.altered_record(change)
        self.assertTrue(any("in the words it is recorded from" in p for p in problems), problems)

    def test_survey_quote_not_in_survey(self):
        def change(src):
            src["H11"]["quotes"][0]["text"] += " and kept growing"
        problems = self.altered_record(change)
        self.assertTrue(any("appears in it verbatim" in p for p in problems), problems)

    def test_survey_paraphrase_labelled_as_quote(self):
        def change(src):
            src["H11"]["quotes"][3]["survey_form"] = "quote"
        problems = self.altered_record(change)
        self.assertTrue(any("inside quotation marks" in p for p in problems), problems)

    def test_quoted_passage_altered(self):
        problems = self.planted("an order of magnitude smaller", "two orders of magnitude smaller")
        self.assertTrue(any("quoted in the comparison" in p for p in problems), problems)

    def test_reference_doi_changed(self):
        problems = self.planted("([doi](https://doi.org/10.1093/mnras/stab3697)",
                                "([doi](https://doi.org/10.1093/mnras/stab3698)")
        self.assertTrue(any("links its recorded DOI" in p for p in problems), problems)

    def test_letter_page_changed_in_record(self):
        # Dots' 2026-12-17 finding 5: a changed letter page must fail, not be skipped.
        def change(src):
            src["SBL11"]["facts"]["page"]["value"] = "L2"
        problems = self.altered_record(change)
        self.assertTrue(any("letter page" in p or "are in its ref" in p for p in problems), problems)

    def test_letter_page_changed_in_draft(self):
        self.assertTrue(self.planted("2011, ApJ 730, L1 ([doi]", "2011, ApJ 730, L2 ([doi]"))

    def test_stray_letter_page(self):
        # L1 is allowed only where its reference ends.
        problems = self.planted("characteristic Pop III stellar masses\". Where",
                                "characteristic Pop III stellar masses\" (L1). Where")
        self.assertTrue(any("unknown identifier L1" in p for p in problems), problems)

    def test_quote_altered_in_3d_section(self):
        # The quote check now covers the 1D-to-3D section as well as the comparison.
        problems = self.planted("but would not assign M20's clouds an epoch.",
                                "but would not assign M20's clouds \"a fixed epoch\".")
        self.assertTrue(any("quoted in the comparison" in p for p in problems), problems)

    def test_greif_share_changed_in_draft(self):
        # Dots' second M21 1D-to-3D review, finding 6: the unquoted "about half" must be bound.
        problems = self.planted("about half the secondary protostars migrate",
                                "nearly all the secondary protostars migrate")
        self.assertTrue(any("Greif et al. (2012)" in p for p in problems), problems)

    def test_finding_id_swapped(self):
        # Dots' draft 2 finding 3: FND-10 relabelled FND-11 used to pass.
        self.assertTrue(self.planted("16% | [FND-10]", "16% | [FND-11]"))

    def test_prose_finding_id_swapped(self):
        self.assertTrue(self.planted("about 2 × 10⁻¹⁴ (FND-13)", "about 2 × 10⁻¹⁴ (FND-14)"))

    def test_closed_finding_reopened_in_register(self):
        # The paper says FND-09 is closed for Tier A's scope; a register row still open must fail.
        real = cn.sources

        def fake():
            s = real()
            reg = dict(s["register"])
            reg["FND-09"] = reg["FND-09"].split("| closed 2026-12-12")[0] + "| open |"
            return dict(s, register=reg)
        with mock.patch.object(cn, "sources", fake):
            problems = cn.check()["problems"]
        self.assertTrue(any("FND-09 is not bound" in p for p in problems), problems)

    def test_rounding_rule(self):
        self.assertTrue(cn.half_unit("53,100", 53141.8, 100))
        self.assertFalse(cn.half_unit("53,100", 53141.8))
        self.assertFalse(cn.half_unit("5,400", 5383.0))
        self.assertFalse(cn.half_unit("0.022", 0.02251))
        self.assertTrue(cn.half_unit("5 × 10⁻⁶", 5.16e-6))
        self.assertFalse(cn.half_unit("2.44 × 10¹¹", 2.4451e11))


if __name__ == "__main__":
    unittest.main()
