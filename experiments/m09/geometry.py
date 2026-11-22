"""Synthetic equal-volume aperture geometry benchmark. No halo or core count."""
from functools import lru_cache
import json

import numpy as np
from numpy.polynomial.legendre import leggauss

RHO_M = 2.77536627e11 * (0.0224 + 0.120)  # Msun / comoving Mpc³
Z = 2.
Z_COLLAPSE = 1.
WAVELENGTH_MPC = .25  # deliberately specified fixture, not a measured filtering scale
CAP_COSINE = .8
MASS_M_SUN = (1e5, 1e6, 1e7)


@lru_cache(maxsize=None)
def nodes(order, lo, hi):
    x, w = leggauss(order)
    return lo + (hi-lo)*(x+1)/2, w*(hi-lo)/2


def directions(order, lo=-1., hi=1.):
    mu, w = nodes(order, lo, hi)
    phi = np.arange(2*order)*np.pi/order
    sn = np.sqrt(1-mu**2)
    unit = np.stack(np.broadcast_arrays(
        sn[:,None]*np.cos(phi), sn[:,None]*np.sin(phi), mu[:,None]), axis=-1)
    weights = np.broadcast_to(w[:,None]*np.pi/order, unit.shape[:-1])
    return unit, weights


def aperture(mass, flattening=1.):
    """Semiaxes in comoving Mpc; flattening=c/a, with fixed volume."""
    radius = np.cbrt(3*mass/(4*np.pi*RHO_M))
    return radius * np.array([flattening**(-1/3)]*2 + [flattening**(2/3)])


def pancake_field(pos, *, z=Z, peculiar=False, face_axis=2):
    """Exact single-stream EdS plane wave; velocities in aH Mpc (i.e. v/(aH) in Mpc)."""
    a_growth = (1+Z_COLLAPSE)/(1+z)
    if not 0<a_growth<1:
        raise ValueError("only valid before shell crossing")
    k = 2*np.pi/WAVELENGTH_MPC
    x = pos[...,face_axis]
    q = x.copy()
    for _ in range(28):
        q -= (q-a_growth*np.sin(k*q)/k-x)/(1-a_growth*np.cos(k*q))
    if np.max(abs(q-a_growth*np.sin(k*q)/k-x))>1e-13:
        raise ValueError("Zel'dovich inverse did not converge")
    rho = 1/(1-a_growth*np.cos(k*q))
    v = np.zeros_like(pos) if peculiar else pos.copy()
    v[...,face_axis] -= a_growth*np.sin(k*q)/k
    return rho, v


def affine(pos, grad, bulk=(0.,0.,0.)):
    return np.ones(pos.shape[:-1]), pos @ np.asarray(grad).T + np.asarray(bulk)


def strain(field, h=1e-6):
    """Diagonalize independently measured symmetric physical velocity gradient/H."""
    j = np.eye(3)*h
    grad = (field(j)[1]-field(-j)[1]).T/(2*h)
    return np.linalg.eigvalsh((grad+grad.T)/2)


def evaluate(axes, field, *, order=32, pattern_velocity=(0.,0.,0.)):
    """Instantaneous fixed-shape, translating-pattern aperture statistics.

    Positive inflow is minus oriented flux. Signed flux is normalized by
    rho_bar(z)*proper aperture volume*H(z). The same cap definition and
    quadrature applies for every shape. Caps occupy the same ellipsoid
    parametric angles, not the same proper areas or normal directions.
    This is not a material volume.
    """
    axes = np.asarray(axes)
    det = axes.prod()
    volume = 4*np.pi*det/3
    u, w = directions(order)
    r, rw = nodes(order, 0., 1.)
    rho, _ = field(r[:,None,None,None]*u[None,:,:,:]*axes)
    meanrho = 3/(4*np.pi)*np.sum(rho*(rw*r**2)[:,None,None]*w)

    def flux(lo, hi):
        uv, ws = directions(order, lo, hi)
        density, vel = field(uv*axes)
        area_vector = det*uv/axes
        integ = np.sum((vel-np.asarray(pattern_velocity))*area_vector, axis=-1)
        return -np.sum(ws*density*integ)/volume

    cap_hi = flux(CAP_COSINE,1.)
    cap_lo = flux(-1.,-CAP_COSINE)
    total = cap_hi+cap_lo+flux(-CAP_COSINE,CAP_COSINE)
    eig = strain(field)
    return dict(mean_density_over_background=float(meanrho),
                mass_excess_over_nominal=float(meanrho-1),
                proper_or_selected_strain_eigenvalues_over_H=eig.tolist(),
                volume_divergence_over_H=float(eig.sum()),
                inward_high_cap_per_background_mass_H=float(cap_hi),
                inward_low_cap_per_background_mass_H=float(cap_lo),
                inward_net_per_background_mass_H=float(total),
                two_sided_cap_inflow=bool(min(cap_hi,cap_lo)>1e-10))


def build_report(order=32):
    scales = []
    for mass in MASS_M_SUN:
        shapes = {}
        for name, flattening, face_axis in (("sphere",1.,2),("oblate_aligned",.25,2),
                                          ("oblate_misaligned",.25,0)):
            axes = aperture(mass, flattening)
            shapes[name] = {"semiaxes_comoving_mpc":axes.tolist(),
                 "proper": evaluate(axes, lambda x: pancake_field(x,face_axis=face_axis),order=order),
                 "peculiar_only": evaluate(axes, lambda x: pancake_field(x,face_axis=face_axis,peculiar=True),
                                           order=order)}
        scales.append({"nominal_total_matter_mass_msun":mass,"shapes":shapes})
    axes = aperture(1e6, .25)
    bulk = np.array([0.,0.,2*axes[2]])
    controls = {
        "throughflow_fixed_pattern":evaluate(axes,lambda x:affine(x,np.zeros((3,3)),bulk),order=order),
        "throughflow_translating_pattern":evaluate(axes,lambda x:affine(x,np.zeros((3,3)),bulk),
                                                   order=order,pattern_velocity=bulk),
        "compact_affine_reference":evaluate(axes,lambda x:affine(x,-np.eye(3)/3),order=order),
        "one_axis_affine_matched_trace":evaluate(axes,lambda x:affine(x,np.diag([0.,0.,-1.])),order=order),
    }
    return {"scope":"prescribed pressureless/synthetic fields, no detection, count, or core labels",
            "rho_m0_msun_per_comoving_mpc3":RHO_M,
            "planar_z":Z,"planar_first_crossing_z":Z_COLLAPSE,
            "planar_wavelength_comoving_mpc":WAVELENGTH_MPC,
            "cap_boundary_ellipsoid_parametric_cosine":CAP_COSINE,
            "cap_comparison": "same parametric cuts; different physical areas and normals",
            "flux_sign": "positive inward through instantaneous boundary",
            "redshift_caveat": "EdS z=2 is a diagnostic epoch, not a first-star model",
            "nominal_mass_convention":"mean total matter times comoving aperture volume, not actual enclosed mass",
            "quadrature_order":order,"scales":scales,"controls":controls}


if __name__=="__main__":
    print(json.dumps(build_report(),indent=2,sort_keys=True))
