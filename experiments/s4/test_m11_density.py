import os
import unittest
from pathlib import Path

import numpy as np

from experiments.s4 import m11_density as md


def link(state, parent=None, candidates=()):
    return dict(state=state, parent=parent, score=None, candidates=list(candidates))


TRACKS = {0: dict(axis_count=1), 1: dict(axis_count=2), 2: dict(axis_count=3), 3: dict(axis_count=2)}


class Chains(unittest.TestCase):
    def test_linked_chain_present(self):
        links = {2: link("linked", 1), 1: link("linked", 0), 0: link("none")}
        found, state = md.chains(TRACKS, links)
        self.assertEqual(state, "present")
        self.assertEqual(found, [[0, 1, 2]])

    def test_missing_sheet_link_absent(self):
        links = {2: link("linked", 1), 1: link("none"), 0: link("none")}
        self.assertEqual(md.chains(TRACKS, links), ([], "absent"))

    def test_tie_between_complete_parents_is_present(self):
        """Two knots each enclosed equally by two filaments that both link to
        the sheet (the nested development scene): a chain under every choice."""
        tracks = {**TRACKS, 4: dict(axis_count=3)}
        links = {2: link("ambiguous", candidates=[1, 3]), 4: link("ambiguous", candidates=[1, 3]),
                 1: link("linked", 0), 3: link("linked", 0), 0: link("none")}
        found, state = md.chains(tracks, links)
        self.assertEqual(state, "present")
        self.assertEqual(found, [[0, [1, 3], 2], [0, [1, 3], 4]])

    def test_open_link_is_indeterminate(self):
        """A tie where only one choice completes the chain, or an undecided
        link, leaves it undecided."""
        links = {2: link("ambiguous", candidates=[1, 3]), 1: link("linked", 0), 3: link("none"),
                 0: link("none")}
        self.assertEqual(md.chains(TRACKS, links), ([], "indeterminate"))
        links[1] = link("indeterminate", candidates=[0])
        links[2] = link("linked", 1)
        self.assertEqual(md.chains(TRACKS, links), ([], "indeterminate"))
        links[1] = link("linked", 0)
        links[2] = link("indeterminate", candidates=[1])
        self.assertEqual(md.chains(TRACKS, links), ([], "indeterminate"))

    def test_open_link_that_cannot_complete_is_absent(self):
        links = {2: link("indeterminate", candidates=[3]), 3: link("none"), 1: link("linked", 0),
                 0: link("none")}
        self.assertEqual(md.chains(TRACKS, links), ([], "absent"))


class Linkable(unittest.TestCase):
    def test_only_eligible_with_points(self):
        p = np.linspace(0, 1, 4)
        mask = np.zeros((4, 4, 4), dtype=bool)
        mask[1, 2, 3] = True
        member = dict(center=np.zeros(3), axes=np.eye(3), halfwidths=np.ones(3), mask=mask)
        cands = [dict(state="eligible", axis_count=2, members=[member, None]),
                 dict(state="ineligible", axis_count=1, members=[member, member])]
        out = md.linkable(cands, p)
        self.assertEqual(list(out), [0])
        self.assertIsNone(out[0]["members"][1])
        self.assertTrue(np.allclose(out[0]["members"][0]["points"], [[p[1], p[2], p[3]]]))


@unittest.skipUnless(os.environ.get("S4_SLOW"), "set S4_SLOW=1 for the M11 velocity-free arm")
class Arm(unittest.TestCase):
    def test_readout_reads_no_velocity(self):
        from experiments.s4 import methods as me
        fit = me.Fit.from_json((Path(md.__file__).with_name("dev")/"fit.json").read_text())
        a = md.density_readout("nested", fit.standard)
        self.assertIn(a["chain_state"], ("present", "absent", "indeterminate"))
        self.assertEqual(a["parent_edges"], [])


if __name__ == "__main__":
    unittest.main()
