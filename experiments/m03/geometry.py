"""Dimensionless 3D kinematic controls; diagnostics consume gridded fields."""
import argparse
import json
from pathlib import Path

import numpy as np

ATOL = 1e-10


def rotation(azimuth, tilt):
    cz, sz = np.cos(azimuth), np.sin(azimuth)
    cy, sy = np.cos(tilt), np.sin(tilt)
    return np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]]) @ np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])


def coordinates(n, radius):
    """n physical cells and one ghost cell on either side of each axis."""
    if n < 3 or radius <= 0:
        raise ValueError("Require at least 3 cells and positive radius.")
    spacing = 2 * radius / n
    x = (np.arange(n+2) - 0.5) * spacing - radius
    return np.stack(np.meshgrid(x, x, x, indexing="ij"), axis=-1), spacing


def diagnostic(density, velocity, spacing, surface_velocity=(0.0, 0.0, 0.0)):
    """Midpoint face quadrature and central differences; no fixture metadata."""
    if density.ndim != 3 or min(density.shape) < 5 or velocity.shape != (*density.shape, 3):
        raise ValueError("Expected ghost-padded 3D density and 3-component velocity.")
    if not np.isfinite(spacing) or spacing <= 0:
        raise ValueError("Expected finite positive spacing.")
    if np.any(density < 0) or not np.isfinite(density).all() or not np.isfinite(velocity).all():
        raise ValueError("Expected finite fields and nonnegative density.")
    surface_velocity = np.asarray(surface_velocity)
    if surface_velocity.shape != (3,) or not np.isfinite(surface_velocity).all():
        raise ValueError("Expected a finite translation vector.")
    face_fluxes = []
    positive = negative = 0.0
    for axis in range(3):
        for inner, ghost, sign in ((1, 0, -1), (-2, -1, 1)):
            i = [slice(1, -1)] * 3
            j = i.copy()
            i[axis], j[axis] = inner, ghost
            i, j = tuple(i), tuple(j)
            rho_face = (density[i]+density[j])/2
            v_face = (velocity[i][..., axis]+velocity[j][..., axis])/2
            sample = -sign * rho_face * (v_face - surface_velocity[axis]) * spacing**2
            face_fluxes.append(float(sample.sum()))
            positive += float(np.maximum(sample, 0).sum())
            negative += float(-np.minimum(sample, 0).sum())
    gradients = []
    for axis in range(3):
        i = [slice(1,-1)] * 3
        j = i.copy()
        i[axis], j[axis] = slice(2, None), slice(None, -2)
        gradients.append((velocity[tuple(i)]-velocity[tuple(j)])/(2*spacing))
    jac = np.stack(gradients, axis=-1)  # derivative column j: d v_i / d x_j
    strain = (jac + np.swapaxes(jac, -2, -1))/2
    eig = np.linalg.eigvalsh(strain)
    return {
        "net_inward_flux": float(sum(face_fluxes)),
        "gross_inward_flux": positive,
        "gross_outward_flux": negative,
        "inward_signed_faces_xmin_xmax_ymin_ymax_zmin_zmax": face_fluxes,
        "mean_divergence": float(np.trace(jac, axis1=-2, axis2=-1).mean()),
        "mean_ordered_strain_eigenvalues": eig.mean(axis=(0,1,2)).tolist(),
        "min_ordered_strain_eigenvalues": eig.min(axis=(0,1,2)).tolist(),
        "max_ordered_strain_eigenvalues": eig.max(axis=(0,1,2)).tolist(),
        "mean_3d_strain": strain.mean(axis=(0,1,2)).tolist(),
        "contracting_axes_min": int((eig < -ATOL).sum(axis=-1).min()),
        "contracting_axes_max": int((eig < -ATOL).sum(axis=-1).max()),
    }


def affine_case(label, A, n=16, radius=1.5, rho=2.0, translation=None, frame=None):
    translation = np.zeros(3) if translation is None else np.asarray(translation)
    frame = np.zeros(3) if frame is None else np.asarray(frame)
    xyz, dx = coordinates(n, radius)
    v = np.einsum("ij,...j->...i", A, xyz) + translation
    measured = diagnostic(np.full(xyz.shape[:-1], rho), v, dx, frame)
    expected = -rho * (2*radius)**3 * np.trace(A)
    expected_eig = np.linalg.eigvalsh((A+A.T)/2)
    np.testing.assert_allclose(measured["net_inward_flux"], expected, atol=ATOL, rtol=0)
    for key in ("min_ordered_strain_eigenvalues", "max_ordered_strain_eigenvalues"):
        np.testing.assert_allclose(measured[key], expected_eig, atol=ATOL, rtol=0)
    if measured["gross_inward_flux"] or measured["gross_outward_flux"]:
        np.testing.assert_allclose(measured["gross_inward_flux"]-measured["gross_outward_flux"],
                                   measured["net_inward_flux"], atol=ATOL, rtol=0)
    return {"label": label, "cells_per_axis": n, "analytic_net_inward_flux": float(expected),
            "analytic_strain_eigenvalues": expected_eig.tolist(), "measured": measured}


def curved_case(n, radius=1.5, rho=2.0):
    """Independent nonlinear stencil check; only x faces flow, u_x=-x^3."""
    xyz, dx = coordinates(n, radius)
    v = np.zeros_like(xyz)
    v[...,0] = -xyz[...,0]**3
    measured = diagnostic(np.full(xyz.shape[:-1], rho), v, dx)
    expected = 2*rho*(2*radius)**2*radius**3
    return {"cells_per_axis": n, "analytic_net_inward_flux": expected,
            "measured_net_inward_flux": measured["net_inward_flux"],
            "relative_flux_error": abs(measured["net_inward_flux"]/expected - 1)}


def sample_velocity(velocity, points, origin, dx):
    """Trilinear interpolation within the sampled grid; no analytic velocity."""
    q = (points-origin)/dx
    i = np.floor(q).astype(int)
    if (i < 0).any() or (i+1 >= np.array(velocity.shape[:3])).any():
        raise ValueError("Tracer left the sampled velocity grid.")
    f = q-i
    out = np.zeros_like(points)
    for a in (0,1):
        for b in (0,1):
            for c in (0,1):
                w = (f[:,0] if a else 1-f[:,0]) * (f[:,1] if b else 1-f[:,1])
                w *= f[:,2] if c else 1-f[:,2]
                out += w[:,None] * velocity[i[:,0]+a,i[:,1]+b,i[:,2]+c]
    return out


def track_tracers(velocity, initial, origin, dx, time, steps):
    state = initial.copy()
    dt = time/steps
    for _ in range(steps):
        a = sample_velocity(velocity, state, origin, dx)
        b = sample_velocity(velocity, state+dt*a/2, origin, dx)
        c = sample_velocity(velocity, state+dt*b/2, origin, dx)
        d = sample_velocity(velocity, state+dt*c, origin, dx)
        state += dt*(a+2*b+2*c+d)/6
    return state


def trajectory_controls():
    """Same isotropic cloud in prescribed, time-independent velocity arrays."""
    time, steps = 1.2, 120
    xyz, dx = coordinates(16, 2.5)
    origin = xyz[0,0,0]
    initial = np.concatenate((0.5*np.eye(3), -0.5*np.eye(3)))
    initial_rms = np.linalg.norm(initial[0])/np.sqrt(3)
    out = []

    def advance(A, B, label):
        v = np.einsum("ij,...j->...i", A, xyz)+B
        end = track_tracers(v, initial, origin, dx, time, steps)
        centred = end-end.mean(axis=0)
        stretch = np.sqrt(np.linalg.eigvalsh(centred.T@centred/len(end)))/initial_rms
        np.testing.assert_allclose(stretch, np.exp(np.linalg.eigvalsh(A)*time), rtol=1e-7)
        out.append({"label":label,"principal_RMS_stretch":stretch.tolist(),
                    "RMS_volume_ratio":float(stretch.prod()),
                    "fixed_aperture_count":int((np.abs(end)<=1.5).all(axis=1).sum()),
                    "translating_aperture_count":int((np.abs(end-B*time)<=1.5).all(axis=1).sum())})

    R = rotation(.57,.91)
    for label, eigenvalues in (("rotated_sheet", [-3.,0.,0.]),
                               ("rotated_filament", [-1.5,-1.5,0.]),
                               ("compact", [-1.,-1.,-1.])):
        advance(R@np.diag(eigenvalues)@R.T, np.zeros(3), label)
        np.testing.assert_allclose(out[-1]["RMS_volume_ratio"], np.exp(-3*time), rtol=1e-7)
    advance(np.zeros((3,3)), np.array([1.,-0.5,.25]), "uniform_throughflow")
    assert out[-1]["fixed_aperture_count"] == 5 and out[-1]["translating_aperture_count"] == 6
    return {"duration":time,"steps":steps,"tracer_count":len(initial),"controls":out}


def experiment():
    zero = np.zeros((3,3))
    B = np.array([1.0, -0.5, 0.25])
    examples = []
    for angles in ((0,0), (0.57,0.91)):
        R = rotation(*angles)
        for label, eigenvalues in (("sheet", [-3., 0., 0.]),
                                   ("filament", [-1.5, -1.5, 0.]),
                                   ("compact", [-1., -1., -1.])):
            A = R @ np.diag(eigenvalues) @ R.T
            result = affine_case(f"{label}_{'rotated' if any(angles) else 'aligned'}", A)
            assert result["measured"]["contracting_axes_min"] == {"sheet":1,"filament":2,"compact":3}[label]
            assert result["measured"]["contracting_axes_min"] == result["measured"]["contracting_axes_max"]
            if label == "sheet" and any(angles):
                # Unique contracting eigenaxis: sign independent, not a vector direction assertion.
                _, e = np.linalg.eigh(result["measured"]["mean_3d_strain"])
                np.testing.assert_allclose(abs(e[:,0] @ R[:,0]), 1, atol=ATOL, rtol=0)
            examples.append(result)
    fixed = affine_case("uniform_throughflow_fixed_surface", zero, translation=B)
    translating = affine_case("uniform_throughflow_translating_surface", zero, translation=B, frame=B)
    for key in ("gross_inward_flux", "gross_outward_flux"):
        np.testing.assert_allclose(fixed["measured"][key], 2*3**2*np.abs(B).sum(), atol=ATOL, rtol=0)
        np.testing.assert_allclose(translating["measured"][key], 0, atol=ATOL, rtol=0)
    bulk = affine_case("compact_plus_gas_and_surface_translation", -np.eye(3), translation=B, frame=B)
    for key in ("net_inward_flux", "gross_inward_flux", "gross_outward_flux"):
        np.testing.assert_allclose(bulk["measured"][key], examples[2]["measured"][key], atol=ATOL, rtol=0)
    shear = affine_case("simple_shear", np.array([[0,2.,0],[0,0,0],[0,0,0]]))
    assert shear["measured"]["gross_inward_flux"] > 0
    curved = [curved_case(n) for n in (8,16,32)]
    for lo, hi in zip(curved, curved[1:]):
        np.testing.assert_allclose(lo["relative_flux_error"]/hi["relative_flux_error"], 4,
                                   atol=ATOL, rtol=0)
    return {"setup":{"density":2.0,"cube_half_width":1.5,"matched_trace":-3.0,
                     "rotated_angles_rad":[.57,.91],"dimensionless":True},
            "affine":examples+[fixed,translating,bulk,shear],
            "nonlinear_flux_convergence":curved,"prescribed_tracer_check":trajectory_controls()}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json", type=Path)
    args = p.parse_args()
    content = json.dumps(experiment(), indent=2, allow_nan=False) + "\n"
    if args.json:
        args.json.write_text(content)
    else:
        print(content, end="")
