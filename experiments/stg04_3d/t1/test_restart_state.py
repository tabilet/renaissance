"""Source notes §42: checks of the proposed restart fix
(enzo-patch/proposed/stg04-restart-state.diff)."""

import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DIFF = os.path.join(HERE, "..", "enzo-patch", "proposed", "stg04-restart-state.diff")


def _added(text, path):
    """The added lines of the hunks for one file."""
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else line[4:]
        elif cur == path and line.startswith("+") and not line.startswith("+++"):
            out.append(line[1:])
    return out


class RestartState(unittest.TestCase):
    def setUp(self):
        with open(DIFF) as f:
            self.text = f.read()

    def test_counter_is_read_on_every_restart(self):
        removed = [l for l in self.text.splitlines()
                   if l.startswith("-") and not l.startswith("---")]
        self.assertEqual(removed, ["-    if(CheckpointRestart == TRUE) {",
                                   "-    if(metadata_group != h5_error) {",
                                   '-      readAttribute(metadata_group, HDF5_INT, "LevelCycleCount",',
                                   "-          LevelCycleCount, TRUE);",
                                   "-    } else if(CheckpointRestart == TRUE) {",
                                   '-      ENZO_FAIL("Couldn\'t open Metadata!");',
                                   '-#define GOUTSYM ".14g"'])
        added = _added(self.text, "src/enzo/Group_ReadAllData.C")
        self.assertIn("    {", added)

    def test_missing_or_bad_counters_stop_the_restart(self):
        # Dots' 08:38 UTC review: never a silent zero on a dump without the counters
        added = "\n".join(_added(self.text, "src/enzo/Group_ReadAllData.C"))
        for piece in ("if (metadata_group == h5_error)", "if (attr == h5_error)",
                      "dims[0] == MAX_DEPTH_OF_HIERARCHY", "H5Sget_simple_extent_ndims(space) == 1",
                      "H5Tget_size(atype) == H5Tget_size(HDF5_INT)",
                      "H5Tget_sign(atype) == H5Tget_sign(HDF5_INT)", "H5Tclose(atype);",
                      "H5T_INTEGER",
                      "H5Aread(attr, HDF5_INT, LevelCycleCount) >= 0",
                      "if (LevelCycleCount[lev] < 0)"):
            self.assertIn(piece, added)

    def test_text_outputs_round_trip(self):
        added = _added(self.text, "src/enzo/macros_and_parameters.h")
        self.assertTrue(any(l.startswith('#define GOUTSYM ".17g"') for l in added))
        # The time written at the r7 dump on Duet's machine: 14 digits do not round-trip.
        t = 0.49999756822120112
        self.assertNotEqual(float("%.14g" % t), t)
        self.assertEqual(float("%.17g" % t), t)

    def test_sweep_order_depends_on_the_counter(self):
        # Enzo's SolvePPM_DE: ixyz = CycleNumber % GridRank. Restarted at cycle 164 or 656 with
        # the counter left at 0, the first step sweeps in another order.
        for cycle in (164, 656):
            self.assertNotEqual(cycle % 3, 0 % 3)


if __name__ == "__main__":
    unittest.main()
