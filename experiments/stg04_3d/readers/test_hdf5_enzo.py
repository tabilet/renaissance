"""The pinned Enzo's tracer-flag layout (Dots b3ca2cb item 4): type 3, attribute 0 written as
creation_time, flagged at >= 0.5 with -99999 unflagged; exact flagged ID sets compared."""
import unittest

import numpy as np

from experiments.stg04_3d.readers import hdf5


class EnzoTracerFlags(unittest.TestCase):
    def test_type_and_threshold(self):
        ids, flags = hdf5.enzo_tracer_flags([1, 3, 3, 3, 4], [10, 11, 12, 13, 14],
                                            [1.0, 1.0, -99999.0, 0.49, 1.0])
        self.assertEqual(ids.tolist(), [11, 12, 13])
        self.assertEqual(flags.tolist(), [True, False, False])
        self.assertEqual(hdf5.ENZO_FLAG_DATASET, "creation_time")

    def test_flagged_sets_across_grids_and_a_restart(self):
        before = [([3, 3], [1, 2], [1.0, -99999.0]), ([3, 1], [3, 4], [1.0, 1.0])]
        after = [([3], [3], [1.0]), ([3, 3], [2, 1], [-99999.0, 1.0])]   # regridded, same flags
        self.assertEqual(hdf5.flagged_ids(before), {1, 3})
        self.assertEqual(hdf5.flagged_ids(after), hdf5.flagged_ids(before))
        lost = [([3, 3, 3], [1, 2, 3], [1.0, -99999.0, -99999.0])]
        self.assertNotEqual(hdf5.flagged_ids(lost), hdf5.flagged_ids(before))

    def test_duplicates_and_mismatched_lengths_refused(self):
        with self.assertRaises(ValueError):
            hdf5.flagged_ids([([3], [1], [1.0]), ([3], [1], [1.0])])
        with self.assertRaises(ValueError):
            hdf5.enzo_tracer_flags(np.array([3, 3]), np.array([1]), np.array([1.0, 1.0]))
