"""Analytic and array-level controls for the paired gravity switch."""
import json
from pathlib import Path
import unittest

import numpy as np
from scipy.integrate import solve_ivp

from experiments.m08.gravity import CASES, Model, derivative

HERE = Path(__file__).resolve().parent
BASELINE = HERE.parent / "m07" / "baseline.npz"
ARCHIVE = HERE / "transfers.npz"
FB = .0224 / (.0224+.120)
FC = 1-FB


def analytic_source_only(x, d0, v0, f):
    """EdS pressureless mode driven by an active fraction f."""
    m1 = (-.5 + np.sqrt(.25 + 6*f))/2
    m2 = (-.5 - np.sqrt(.25 + 6*f))/2
    amp1 = (v0-m2*d0)/(m1-m2)
    amp2 = d0-amp1
    y1, y2 = amp1*np.exp(m1*x), amp2*np.exp(m2*x)
    return y1+y2, m1*y1+m2*y2


def eds(initial, lam, *, fb=FB):
    x = np.log([2., 10.])
    def rhs(_time, state):
        return derivative(state, friction=.5, gravity_coeff=1.5,
                          weight_b=fb, weight_c=1-fb, baryon_multiplier=lam,
                          pressure_coeff=0., heat_coeff=0.,
                          heat_ratio=0., forcing=0.)
    ans = solve_ivp(rhs, (0, x[-1]), initial, t_eval=x, method="DOP853",
                    rtol=1e-12, atol=1e-13)
    if not ans.success:
        raise AssertionError(ans.message)
    return x, ans.y


class GravityTest(unittest.TestCase):
    def test_eds_growing_mode_switch(self):
        initial = [1., 1., 1., 1., 0.]
        x, full = eds(initial, 1.)
        _, switched = eds(initial, 0.)
        growing = np.exp(x)
        np.testing.assert_allclose(full[:4], np.broadcast_to(growing, (4, 2)),
                                   rtol=2e-12)
        D, V = analytic_source_only(x, 1., 1., FC)
        np.testing.assert_allclose(switched[:4], [D, D, V, V], rtol=2e-12)
        np.testing.assert_allclose(D/growing, [.96594101, .83139450], rtol=1e-8)
        np.testing.assert_allclose(V/growing, [.88963523, .75010562], rtol=1e-8)
        # Independent toy-fraction control, distinct from the M07 cosmology.
        _, toy = eds(initial, 0., fb=.157125799)
        np.testing.assert_allclose(toy[0]/growing, [.96597914, .83157273], rtol=1e-8)
        np.testing.assert_allclose(toy[2]/growing, [.88975794, .75036192], rtol=1e-8)

    def test_eds_compensated_mode(self):
        # Full gravity gives zero source, and all compensated modes stay still.
        # Removing baryons changes the source, so the active CDM amplitude
        # evolves from a zero initial derivative. The offset is constant.
        initial = [1., -FB/FC, 0., 0., 0.]
        x, full = eds(initial, 1.)
        np.testing.assert_allclose(full, np.tile(np.array(initial)[:, None], (1, 2)), atol=1e-13)
        _, switched = eds(initial, 0.)
        D, V = analytic_source_only(x, initial[1], 0., FC)
        np.testing.assert_allclose(switched[:4], [D+initial[0]-initial[1], D, V, V], rtol=2e-12)

    def test_unsorted_grids_rejected_without_assert(self):
        if not BASELINE.is_file():
            self.skipTest("M07 archive absent")
        cosmology = json.loads(BASELINE.with_suffix(".json").read_text())["cosmology"]
        with np.load(BASELINE) as archive:
            arrays = {name: archive[name] for name in archive.files}
        arrays["z"] = arrays["z"][::-1]
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            Model(arrays, cosmology)

    def test_initial_rhs_only_changes_one_source(self):
        if not BASELINE.is_file():
            self.skipTest("M07 archive absent")
        cosmology = json.loads(BASELINE.with_suffix(".json").read_text())["cosmology"]
        with np.load(BASELINE) as archive:
            model = Model(archive, cosmology)
        for match in (150., 200.):
            x = -np.log1p(match)
            initial = model.reference[:, model.z == match, :][:, 0]
            full = model.rhs(x, initial, gravity=1., driven=True)
            switched = model.rhs(x, initial, gravity=0., driven=True)
            closure = model.rhs(x, initial, gravity=1., driven=False)
            expected = 1.5 * (1e5/(299792458*np.exp(model.log_H(x))))**2 * np.exp(-3*x)
            expected *= model.wb*initial[0]
            np.testing.assert_allclose((full-switched)[2:4],
                                       np.broadcast_to(expected, full[2:4].shape),
                                       rtol=1e-11, atol=1e-11)
            np.testing.assert_array_equal((full-switched)[[0, 1, 4]], 0.)
            np.testing.assert_array_equal((full-closure)[:4], 0.)

    def test_export_matches_exact_initial_state_and_is_finite(self):
        if not ARCHIVE.is_file():
            self.skipTest("M08 archive absent")
        with np.load(ARCHIVE) as arrays:
            z = arrays["z"]
            for i, match in enumerate(arrays["z_match"]):
                j = np.flatnonzero(z == match).item()
                for field in ("delta_b", "delta_c", "Theta_b", "Theta_c", "delta_T"):
                    for case in CASES:
                        b = arrays[f"{case}_{field}"][i]
                        self.assertTrue(np.all(np.isnan(b[j+1:])))
                        self.assertTrue(np.all(np.isfinite(b[:j+1])))
                        np.testing.assert_array_equal(b[j], arrays[f"reference_{field}"][i, j])
            info = json.loads(ARCHIVE.with_suffix(".json").read_text())
            peaks = info["tolerance_repeat_peak_error_over_tight_channel_row_peak"]
            self.assertLess(max(v for match in peaks.values() for case in match.values()
                                for v in case.values()), 1e-4)


if __name__ == "__main__":
    unittest.main()
