import unittest

import numpy as np

from scenes import DEVELOPMENT_SEEDS, create_scene, dev_scenes


class SceneContracts(unittest.TestCase):
    def test_typed_array_contract(self):
        for scene in dev_scenes(24):
            self.assertEqual(scene["positions"].shape, (24,))
            self.assertEqual(scene["velocity"].shape, (3,24,24,24,3))
            self.assertEqual(scene["density_frames"].shape,(3,24,24,24))
            self.assertTrue(np.all(np.diff(scene["times"])>0))
            self.assertTrue(np.all(scene["density_frames"]>0))
            np.testing.assert_array_equal(scene["density_frames"][0],scene["density"])
            self.assertTrue(np.all(np.isfinite(scene["velocity"])))
            for obj in scene["truth"]["objects"]:
                self.assertTrue(obj["detect"])
                self.assertGreater(np.count_nonzero(obj["mask"]),0)

    def test_nested_parent_masks(self):
        sheet, filament, knot = create_scene("nested",7100,40)["truth"]["objects"]
        self.assertEqual([x["axis_count"] for x in (sheet,filament,knot)],[1,2,3])
        self.assertEqual(filament["parent_id"],sheet["id"])
        self.assertEqual(knot["parent_id"],filament["id"])
        self.assertTrue(np.all(~knot["mask"]|filament["mask"]))
        self.assertTrue(np.all(~filament["mask"]|sheet["mask"]))
        np.testing.assert_allclose(np.array(sheet["orientation"]).T@sheet["orientation"],np.eye(3),atol=1e-12)

    def test_crossing_is_projected_only(self):
        a,b = create_scene("disconnected_crossing",7102,40)["truth"]["objects"]
        self.assertEqual([a["axis_count"],b["axis_count"]],[2,2])
        self.assertFalse(np.any(a["mask"]&b["mask"]))
        self.assertTrue(np.any(np.any(a["mask"],axis=2)&np.any(b["mask"],axis=2)))

    def test_negative_and_transient_truth(self):
        for kind in ("shear","throughflow","density_peak","transient"):
            scene = create_scene(kind,DEVELOPMENT_SEEDS[kind],24)
            self.assertEqual(scene["truth"]["objects"],[])
            self.assertTrue(scene["truth"]["excluded"])
        scene = create_scene("transient",DEVELOPMENT_SEEDS["transient"],24)
        v = scene["velocity"]-scene["pattern_velocity"]
        self.assertGreater(np.max(abs(v[0])), 5*np.max(abs(v[-1])))

    def test_seed_stability(self):
        a,b,c = [create_scene("knot",seed,24) for seed in (7106,7106,9999)]
        np.testing.assert_array_equal(a["velocity"],b["velocity"])
        np.testing.assert_array_equal(a["truth"]["objects"][0]["mask"],b["truth"]["objects"][0]["mask"])
        self.assertFalse(np.array_equal(a["velocity"],c["velocity"]))


if __name__=="__main__":
    unittest.main()
