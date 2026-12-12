import copy
import json
import random
import unittest
from fractions import Fraction

from experiments.m11 import compare as archived
from experiments.s4 import m11_budget as m


def records():
    return json.loads(m.ARCHIVE.read_text())["case_records"]


def nominal(rows):
    return [r for r in rows if r["variant"] == "nominal"]


def invariants(rows):
    """Everything S4-04 reports for the nominal variant."""
    early, outcome = m.split(rows)
    early = [r for r in early if r["variant"] == "nominal"]
    fixed, _ = m.fixed_threshold(early, outcome)
    return fixed, m.equal_budget(early, outcome)


class OpaqueIds(unittest.TestCase):
    def test_ids_carry_no_late_treatment(self):
        early, outcome = m.split(records())
        for row in early:
            self.assertRegex(row["id"], r"^c[0-9a-f]{12}$")
            text = json.dumps(row)
            for word in ("retained", "short_hold", "hot_or_supported", "qualified", "no_core"):
                self.assertNotIn(word, text)
        self.assertEqual(len(outcome), len(early))

    def test_ranking_reads_only_early_columns(self):
        early, outcome = m.split(nominal(records()))
        for row in outcome.values():
            row["endpoint"] = "poison"
        fixed, tied, free = m.budget_selection(early, "nested", 24)
        self.assertEqual((len(fixed), len(tied), free), (9, 27, 15))


class FixedThresholds(unittest.TestCase):
    def test_reproduces_archive(self):
        fixed, _ = invariants(records())
        self.assertEqual(fixed["nested"], {"selected": 9, "qualified_cores": 3})
        self.assertEqual(fixed["spherical"], {"selected": 24, "qualified_cores": 8})
        self.assertEqual(fixed["overlap_qualified_cores"],
                         {"both": 2, "nested_only": 1, "spherical_only": 6, "union": 9})
        self.assertEqual(fixed["qualified_cores_in_support"], 12)


class EqualBudget(unittest.TestCase):
    def test_bounds_and_distribution(self):
        _, eq = invariants(records())
        self.assertEqual(eq["budget"], 24)
        nested = eq["methods"]["nested"]
        self.assertEqual(nested["qualified_cores_bounds"], [3, 12])
        self.assertEqual((nested["tied_at_cutoff"], nested["free_slots"]), (27, 15))
        self.assertFalse(nested["single_rank_reported"])
        dist = {int(k): Fraction(v) for k, v in nested["distribution"].items()}
        self.assertEqual(sum(dist.values()), 1)
        self.assertEqual(Fraction(nested["mean"]), 3 + Fraction(15 * 9, 27))
        self.assertEqual(eq["methods"]["spherical"]["qualified_cores_bounds"], [8, 8])

    def test_hypergeometric_small_case(self):
        d = m.hypergeometric(4, 2, 2)
        self.assertEqual(d, {0: Fraction(1, 6), 1: Fraction(2, 3), 2: Fraction(1, 6)})


class Invariance(unittest.TestCase):
    def test_id_permutation_and_row_shuffle(self):
        base = invariants(records())
        rng = random.Random(4)
        for _ in range(3):
            rows = records()
            ids = [r["id"] for r in rows]
            rng.shuffle(ids)
            for r, new in zip(rows, ids):
                r["id"] = new  # archived IDs permuted; S4 never reads them for ranking
            self.assertEqual(invariants(rows), base)
            rng.shuffle(rows)
            self.assertEqual(invariants(rows), base)

    def test_tie_aligned_with_outcome(self):
        """Archived code sorts ties by ID; IDs ordered to favour cores change its yield."""
        rows = nominal(records())
        base = invariants(rows)
        aligned = copy.deepcopy(rows)
        for r in aligned:
            first = r["outcome"]["status"] == "qualified_core"
            r["id"] = ("a-" if first else "z-") + r["id"]
        self.assertEqual(invariants(aligned), base)
        normalized = archived._normalize(aligned)
        common = [r for r in normalized if r["common_predictor_support"]]
        _, cut = archived._ranked_picks(common, "nested", 24)
        picks, _ = archived._ranked_picks(common, "nested", 24)
        cores = sum(r["endpoint"] == "qualified_core" for r in common if r["id"] in picks)
        self.assertEqual(cores, 12)  # the archive's reported yield follows the IDs
        reverse = copy.deepcopy(rows)
        for r in reverse:
            first = r["outcome"]["status"] != "qualified_core"
            r["id"] = ("a-" if first else "z-") + r["id"]
        normalized = archived._normalize(reverse)
        common = [r for r in normalized if r["common_predictor_support"]]
        picks, _ = archived._ranked_picks(common, "nested", 24)
        self.assertEqual(sum(r["endpoint"] == "qualified_core" for r in common if r["id"] in picks), 3)


if __name__ == "__main__":
    unittest.main()
