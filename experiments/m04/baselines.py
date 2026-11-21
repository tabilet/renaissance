"""M04 outcome-blind synthetic feature assembly, dimensionless periodic box."""
import argparse
import importlib.util
import json
from pathlib import Path
import numpy as np


def load_flow_diagnostic():
    src = Path(__file__).resolve().parents[1] / "m03" / "geometry.py"
    spec = importlib.util.spec_from_file_location("m03_geometry", src)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.diagnostic


def tidal_tensor(delta, dx):
    """Potential Hessian for ∇²φ=δ; axes ij on trailing dimensions."""
    if delta.ndim != 3 or not np.isfinite(dx) or dx <= 0 or not np.isfinite(delta).all():
        raise ValueError("Expected finite 3D contrast and positive spacing.")
    modes = [2*np.pi*np.fft.fftfreq(n, d=dx) for n in delta.shape]
    K = np.stack(np.meshgrid(*modes, indexing="ij"), axis=-1)
    k2 = np.einsum("...i,...i->...", K, K)
    # Real fields can have ambiguous off-diagonal derivatives on even Nyquist
    # planes. The caller must low-pass this power or use an odd mesh.
    dh = np.fft.fftn(delta-delta.mean())
    for axis, n in enumerate(delta.shape):
        if n % 2 == 0 and np.max(np.abs(np.take(dh, n//2, axis=axis))) > 1e-10*max(1, np.max(np.abs(dh))):
            raise ValueError("Nyquist-plane power: filter or use an odd mesh.")
    inverse = np.divide(1.0, k2, out=np.zeros_like(k2), where=k2>0)
    tensor = np.empty((*delta.shape, 3, 3))
    for i in range(3):
        for j in range(i,3):
            tensor[...,i,j] = tensor[...,j,i] = np.fft.ifftn(K[...,i]*K[...,j]*inverse*dh).real
    return tensor


def nearest_halo(catalogue, center, box_size):
    if catalogue is None:
        return {"catalogue_present": False, "nearest_halo_exists": None,
                "nearest_halo_distance": None, "nearest_halo_mass": None}
    if not catalogue:
        return {"catalogue_present": True, "nearest_halo_exists": False,
                "nearest_halo_distance": None, "nearest_halo_mass": None}
    offsets = np.array([row["position"] for row in catalogue])-center
    offsets -= box_size*np.rint(offsets/box_size)
    r = np.linalg.norm(offsets,axis=1)
    i = int(np.argmin(r))
    return {"catalogue_present":True, "nearest_halo_exists":True,
            "nearest_halo_distance":float(r[i]),
            "nearest_halo_mass":float(catalogue[i]["mass"])}


def density_features(core, dx):
    inner = np.array([core.shape[0]//2-1,core.shape[0]//2])
    center_delta = float(core[np.ix_(inner,inner,inner)].mean())
    # Mean of four central brackets across vertex in each dimension.
    grads = []
    for axis in range(3):
        lower, upper = [inner]*3, [inner]*3
        lower[axis], upper[axis] = inner[:1], inner[1:]
        grads.append(float((core[np.ix_(*upper)].mean()-core[np.ix_(*lower)].mean())/dx))
    return {"center_bracket_contrast":center_delta,
            "aperture_mean_contrast":float(core.mean()),
            "aperture_rms_contrast":float(np.sqrt(np.mean(core**2))),
            "center_contrast_gradient":grads}


def aperture_features(gas_delta, matter_delta, velocity, tensor, dx, candidate, catalogue, flow_diagnostic):
    """Candidate indices identify predeclared grid vertices, irrespective of fields."""
    n = gas_delta.shape[0]
    vertex, half = tuple(candidate["vertex"]), candidate["half_cells"]
    ix = [(np.arange(i-half-1, i+half+1)%n) for i in vertex]
    select = np.ix_(*ix)
    cut = gas_delta[select]
    active = (slice(1,-1),)*3
    gas = density_features(cut[active], dx)
    matter = density_features(matter_delta[select][active], dx)
    tide = tensor[select][active].mean(axis=(0,1,2))
    trace = np.trace(tide)
    flow = flow_diagnostic(1+cut, velocity[select], dx)
    np.testing.assert_allclose(trace, matter["aperture_mean_contrast"]-matter_delta.mean(), atol=1e-11)
    return {
        "density":{"gas":gas,"total_matter":matter},
        "tide":{"mean_hessian":tide.tolist(),
                "mean_hessian_trace":float(trace),
                "mean_hessian_eigenvalues":np.linalg.eigvalsh(tide).tolist(),
                "traceless_hessian_eigenvalues":np.linalg.eigvalsh(tide-trace*np.eye(3)/3).tolist()},
        "halo":nearest_halo(catalogue, dx*np.array(vertex), dx*n),
        "flow":{"net_inward":flow["net_inward_flux"],
                "gross_inward":flow["gross_inward_flux"],
                "gross_outward":flow["gross_outward_flux"],
                "strain_eigenvalues":flow["mean_ordered_strain_eigenvalues"],
                "contracting_axes_range":[flow["contracting_axes_min"],flow["contracting_axes_max"]]}
    }


def experiment():
    n, size = 32, 2*np.pi
    dx = size/n
    x = (np.arange(n)+0.5)*dx
    xyz = np.stack(np.meshgrid(x,x,x,indexing="ij"),axis=-1)
    candidates = [{"vertex":[16,16,16],"half_cells":3},
                  {"vertex":[0,16,16],"half_cells":3}]
    pos = np.array(candidates[0]["vertex"])*dx
    d = xyz-pos
    q = np.array([1.,1.,0.])
    phase = np.einsum("...i,i->...",d,q)
    wave_hessian = np.outer(q,q)/(q@q)
    peak_terms = .2*np.cos(d)
    zero = np.zeros_like(xyz)
    v_sheet = -np.sin(phase)[...,None]*q
    halo = [{"position":pos.tolist(),"mass":100.},
            {"position":[size-.1,np.pi,np.pi],"mass":20.}]
    ridge_delta = .4*np.cos(phase)
    slope_delta = .4*np.sin(phase)
    ridge_true = ridge_delta[...,None,None]*wave_hessian
    slope_true = slope_delta[...,None,None]*wave_hessian
    peak_delta = peak_terms.sum(axis=-1)
    scenarios = (
        ("sheet_at_density_ridge", ridge_delta, ridge_delta, ridge_true, v_sheet, []),
        ("sheet_on_density_gradient", slope_delta, slope_delta, slope_true, v_sheet, []),
        ("same_density_gradient_flow_off", slope_delta, slope_delta, slope_true, zero, []),
        ("flat_gas_nonzero_matter_tide_sheet", np.zeros_like(ridge_delta), ridge_delta, ridge_true, v_sheet, []),
        ("three_axis_density_peak_catalogue_halo_flow_off", peak_delta, peak_delta,
         np.einsum("...i,ij->...ij",peak_terms,np.eye(3)), zero, halo),
    )
    diagnose = load_flow_diagnostic()
    results = {}
    for label, gas, matter, truth, v, cat in scenarios:
        tide = tidal_tensor(matter,dx)
        np.testing.assert_allclose(tide,truth,atol=1e-11,rtol=0)
        rec = [aperture_features(gas,matter,v,tide,dx,c,cat,diagnose) for c in candidates]
        results[label] = {"max_abs_analytic_hessian_error":float(np.max(np.abs(tide-truth))),
                          "apertures":rec}
    ridge, gradient, off, flat, peak = [row["apertures"][0] for row in results.values()]
    np.testing.assert_allclose(ridge["density"]["gas"]["center_contrast_gradient"], 0, atol=1e-11)
    assert np.linalg.norm(gradient["density"]["gas"]["center_contrast_gradient"]) > .5
    for key in ("density","tide","halo"):
        assert gradient[key] == off[key]
    np.testing.assert_allclose(ridge["flow"]["strain_eigenvalues"],
                               gradient["flow"]["strain_eigenvalues"],atol=1e-11)
    assert gradient["flow"]["net_inward"] > 0 and gradient["flow"]["contracting_axes_range"] == [1,1]
    assert off["flow"]["net_inward"] == peak["flow"]["net_inward"] == 0
    assert flat["tide"] == ridge["tide"] and flat["density"]["total_matter"] == ridge["density"]["total_matter"]
    assert flat["density"]["gas"]["aperture_rms_contrast"] == 0 and flat["flow"]["net_inward"] > 0
    assert not np.isclose(flat["flow"]["net_inward"],ridge["flow"]["net_inward"])
    assert peak["halo"]["nearest_halo_exists"] and not gradient["halo"]["nearest_halo_exists"]
    wrap = next(reversed(results.values()))["apertures"][1]["halo"]
    np.testing.assert_allclose(wrap["nearest_halo_distance"],.1,atol=1e-11)
    assert wrap["nearest_halo_mass"] == 20
    return {"grid":{"periodic":True,"cells_per_axis":n,"box_length":size,
                    "contrast_mean_subtracted_for_poisson":True,"dimensionless":True},
            "shared_apertures":candidates,"scenarios":results}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json", type=Path)
    args = p.parse_args()
    content = json.dumps(experiment(), indent=2, allow_nan=False) + "\n"
    if args.json:
        args.json.write_text(content)
    else:
        print(content, end="")
