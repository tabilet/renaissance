"""Deterministic unit checks using only designated development inputs."""
import json
from pathlib import Path
import unittest

import numpy as np

from experiments.m01.benchmark import detect, fixture, geometry

CFG = json.loads((Path(__file__).parents[1] / "experiments/m01/protocol.json").read_text())["detector"]


class TestM01(unittest.TestCase):
    def test_uniform_translation_is_not_a_sheet(self):
        rho = np.ones((20,)*3)
        v = np.broadcast_to([2., -1., .5], rho.shape + (3,))
        self.assertEqual(detect(rho, v, CFG), [])

    def test_uniform_density_sheet_and_bulk_translation(self):
        rho, vel, truth = fixture("sheet", 21000)
        original, = detect(rho, vel, CFG)
        shifted, = detect(rho, vel + [3., -2., 1.5], CFG)
        np.testing.assert_array_equal(original["mask"], shifted["mask"])
        np.testing.assert_allclose(original["center"], shifted["center"], atol=1e-10)
        self.assertGreater(geometry(original, truth)["iou"], .55)

    def test_same_density_and_speed_with_one_way_flow(self):
        rho, vel, _ = fixture("throughflow", 22000)
        self.assertEqual(detect(rho, vel, CFG), [])

    def test_geometry_is_invariant_to_normal_sign(self):
        truth = {"center": np.ones(3), "normal": np.array([0, 0, 1]),
                 "mask": np.ones((2,)*3, dtype=bool)}
        pred = dict(truth, normal=-truth["normal"])
        self.assertEqual(geometry(pred, truth),
                         {"iou": 1., "angle_deg": 0., "offset_cells": 0.})

    def test_rejects_mismatched_input(self):
        with self.assertRaises(ValueError):
            detect(np.zeros((3,)*3), np.zeros((4,)*3 + (3,)), CFG)
