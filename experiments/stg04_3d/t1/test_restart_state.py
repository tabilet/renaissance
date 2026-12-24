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
                                   '-#define GOUTSYM ".14g"'])
        self.assertIn("    {", _added(self.text, "src/enzo/Group_ReadAllData.C"))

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
