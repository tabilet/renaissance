"""Source notes §42: checks of the proposed tracer-velocity change
(enzo-patch/proposed/stg04-tracer-velocity.diff), against Dots' 08:38 and 09:14 UTC reviews."""

import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DIFF = os.path.join(HERE, "..", "enzo-patch", "proposed", "stg04-tracer-velocity.diff")


class TracerVelocity(unittest.TestCase):
    def setUp(self):
        with open(DIFF) as f:
            self.text = f.read()

    def test_call_site_unchanged(self):
        # sampled at Enzo's own call site, every substep, not before the substep loop
        self.assertNotIn("+++ b/src/enzo/EvolveLevel.C", self.text)
        self.assertIn("+    if (Grid->TracerParticleSetVelocity(TRUE) == FAIL)", self.text)

    def test_checked_not_trusted(self):
        for piece in ("if (HydroMethod != PPM_DirectEuler)", "if (OldTime != Time)",
                      "if (Vel1Num + dim >= NumberOfBaryonFields || FieldType[Vel1Num+dim] != Velocity1 + dim)",
                      "if (fabs(CellWidth[dim][0] - CellSize) > 1e-12*CellSize)",
                      "if (!(isfinite(x) && x >= half && x <= edge))",
                      "VelocityFields, GridRank, 0) == FAIL)",
                      "if (!isfinite(ParticleVelocity[dim][n]))",
                      "particles on a grid with no gas fields"):
            self.assertIn(piece, self.text)


if __name__ == "__main__":
    unittest.main()
