"""Synthetic EdS regressions; no thermochemistry, fitted transfers or simulations."""
import json

import numpy as np


def eds_modes(a, f_b=0.15):
    """Rows: δ, dδ/dln a (=Θ), d²δ/dln a²; columns: baryons, CDM."""
    f_c = 1 - f_b
    for label, power, vector in (
        ("growing", 1.0, (1, 1)),
        ("decaying", -1.5, (1, 1)),
        ("compensated_constant", 0.0, (f_c, -f_b)),
        ("compensated_relative_velocity", -0.5, (f_c, -f_b)),
    ):
        yield label, a**power * np.outer([1.0, power, power**2], vector)


def eds_ode_residuals():
    """Use finite differences on the exact δ, independent of analytic derivatives."""
    f_b = 0.15
    fractions = (f_b, 1-f_b)
    a = 0.3
    h = 2e-4
    def values(a):
        return {name: rows for name, rows in eds_modes(a, f_b)}
    before, center, after = (values(a*np.exp(d)) for d in (-h, 0, h))
    out = {}
    for name, (delta, theta, _) in center.items():
        left, right = before[name][0], after[name][0]
        d1 = (right-left)/(2*h)
        d2 = (right+left-2*delta)/h**2
        grav = 1.5 * (delta @ fractions)
        source = max(1.0, np.max(np.abs(delta)))
        out[name] = {
            "continuity_residual": float(np.max(np.abs(d1-theta))/source),
            "euler_residual": float(np.max(np.abs(d2 + 0.5*d1 - grav))/source),
            "weighted_total_delta": float(delta@fractions),
        }
    return out


def pancake(z, z_c=1.0, hq=1e-5):
    """Dimensionless proper strain (gradient/H), at q=0, before crossing."""
    A = (1+z_c)/(1+z)
    if not 0 <= A < 1:
        raise ValueError("requires pre-shell-crossing solution")
    q = np.array([-hq, hq])
    a = 1/(1+z)
    x = q-A*np.sin(q)
    r = a*x
    v_pec_over_H = -a*A*np.sin(q)
    normal = np.diff(r + v_pec_over_H)[0]/np.diff(r)[0]
    peculiar_normal = np.diff(v_pec_over_H)[0]/np.diff(r)[0]
    return {"peculiar_axial_over_H": float(peculiar_normal),
            "proper_axial_over_H": float(normal),
            "proper_divergence_over_H": float(normal + 2),
            "exact_axial_over_H": (1-2*A)/(1-A)}


def sightline():
    """Same k_parallel, different k_perp; enumerate independent ±1 amplitudes."""
    amplitudes = np.array([[x,y] for x in [-1,1] for y in [-1,1]])
    # A rectangular periodic box puts modes at (2,0,0) and (2,2*sqrt(3),0),
    # with magnitudes 2 and 4 and identical longitudinal k=2.
    n = 16
    z = np.arange(n)*2*np.pi/n
    kz = np.fft.fftfreq(n, 1/n)[...,None,None]
    kx = np.sqrt(3)*np.fft.fftfreq(n, 1/n)[None,:,None]
    ky = np.fft.fftfreq(n, 1/n)[None,None,:]
    k2 = kz**2+kx**2+ky**2
    ratio = np.divide(kz**2, k2, out=np.zeros_like(k2), where=k2>0)
    errors, d, eta = [], [], []
    for x,y in amplitudes:
        base = x*np.cos(2*z[:,None,None])
        second = y*np.cos(2*z[:,None,None]+2*z[None,:,None])
        density = (base+second) + np.zeros((1,1,n))
        expected = base+second/4
        estimate = np.fft.ifftn(np.fft.fftn(density)*ratio).real
        errors.append(float(np.max(np.abs(estimate-expected))))
        # Extract cosine amplitudes at fixed transverse position (0,0).
        d.append(np.fft.fft(density[:,0,0])[2].real * 2/n)
        eta.append(np.fft.fft(estimate[:,0,0])[2].real * 2/n)
    d, eta = np.asarray(d), np.asarray(eta)
    slope = (d @ eta)/(d @ d)
    return {"projected_slope": slope, "projected_correlation": np.corrcoef(d,eta)[0,1],
            "projected_residual_variance": np.mean((eta-slope*d)**2),
            "full_volume_fft_max_error": max(errors)}


if __name__ == "__main__":
    print(json.dumps({"eds": eds_ode_residuals(), "pancake": {str(z): pancake(z)
          for z in (20, 3, 2, 5/3, 1.5)}, "sightline": sightline()}, indent=2, sort_keys=True))
