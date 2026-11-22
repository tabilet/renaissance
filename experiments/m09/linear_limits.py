"""One-point linear regime and strain flags; never count collapsed structures."""
import argparse
import json
from pathlib import Path
from math import erfc, sqrt
import numpy as np
from numpy.polynomial.legendre import leggauss

from experiments.m07.stats import DEFAULT_MASSES, mass_radius_mpc, top_hat

EPOCHS = (10, 15, 20, 30, 50, 100)
HS = (1., .25)  # c/a = ratio of normal to in-plane ellipsoid semiaxis
SEED = 942003
CHUNK = 32768


def covariance(k, delta, theta, *, R, aspect, A_s, n_s, pivot=.05,
               n_mu=24, n_phi=12):
    """Covariance of [δ, Cxx, Cyy, Czz, Cxy, Cxz, Cyz].

    C = -sym(∇_x v)/(aH), so C(k) = (khat khat) Θ(k).
    Fixed axis ellipsoid: (A,A,C), A=R aspect^(-1/3), C=R aspect^(2/3).
    Integrate both physical transfer and measurement window on common support.
    """
    mu, weights = leggauss(n_mu)
    phi = 2*np.pi*np.arange(n_phi)/n_phi
    normals = np.stack(np.broadcast_arrays(
        np.sqrt(1-mu[:,None]**2)*np.cos(phi),
        np.sqrt(1-mu[:,None]**2)*np.sin(phi),
        mu[:,None]+np.zeros(n_phi)), axis=-1).reshape(-1,3)
    nx,ny,nz = normals.T
    angular = np.stack((nx*nx, ny*ny, nz*nz, nx*ny, nx*nz, ny*nz), axis=1)
    a, b = R*aspect**(-1/3), R*aspect**(2/3)
    u = k[:,None]*np.sqrt(a*a*(1-nz*nz)+b*b*nz*nz)
    ln = np.log(k)
    dq = .5*np.r_[np.diff(ln)[0], ln[2:]-ln[:-2], np.diff(ln)[-1]]
    wk = dq*A_s*(k/pivot)**(n_s-1)
    wang = np.repeat(weights/2/n_phi,n_phi)
    w = np.sqrt(wk[:,None]*wang)*top_hat(u)
    design = np.concatenate((w[:,:,None]*delta[:,None,None],
                             w[:,:,None]*theta[:,None,None]*angular[None,:,:]),axis=-1).reshape(-1,7)
    return design.T@design


def score(cov, samples, *, seed=SEED):
    """Sample only the one-point joint Gaussian; no peaks or connected masks."""
    eigen, vec = np.linalg.eigh(cov)
    mixing = vec*np.sqrt(np.maximum(eigen,0))
    rng=np.random.default_rng(seed)
    out={key:0 for key in (
        "delta_ge_1","delta_le_minus_1","delta_abs_ge_half",
        "one_axis_only","two_axes_only","three_axes","any_axis",
        "volume_contraction","exactly_one_axis_and_volume_expands",
        "one_axis_only_below_delta_1","one_axis_only_abs_delta_below_half")}
    for start in range(0,samples,CHUNK):
        d,xx,yy,zz,xy,xz,yz=(rng.standard_normal((min(CHUNK,samples-start),7))@mixing.T).T
        ten=np.stack((xx,xy,xz,xy,yy,yz,xz,yz,zz),axis=-1).reshape(-1,3,3)
        nc=np.sum(np.linalg.eigvalsh(ten)>1,axis=-1)
        tr=xx+yy+zz
        masks=(d>=1,d<=-1,np.abs(d)>=.5,nc==1,nc==2,nc==3,nc>=1,
               tr>3,(nc==1)&(tr<3),(nc==1)&(d<1),(nc==1)&(np.abs(d)<.5))
        for key,mask in zip(out,masks,strict=True):
            out[key]+=int(np.count_nonzero(mask))
    sigma_delta=np.sqrt(cov[0,0])
    return {"samples":samples,"counts":out, "fractions":{k:v/samples for k,v in out.items()},
            "zero_count_rule_of_three_at_95pct":3/samples,
            "analytic_gaussian_delta_ge_1":erfc(1/(sqrt(2)*sigma_delta))/2 if sigma_delta else 0.,
            "sigma_delta":sigma_delta,"sigma_theta":np.sqrt(np.sum(cov[1:4,1:4]))}


def run(data, config, samples):
    k=data["k_mpc"]
    pick=(k>=1)&(k<=800)
    k=k[pick]
    omega=config["cosmology"]["ombh2"]+config["cosmology"]["omch2"]
    common=dict(A_s=config["A_s"],n_s=config["n_s"],pivot=config["pivot_mpc_inv"])
    out=[]
    for z in EPOCHS:
        zi=np.flatnonzero(data["z"]==z).item()
        db=data["delta_b"][zi,pick]
        th=data["Theta_b"][zi,pick]
        for m in DEFAULT_MASSES:
            R=mass_radius_mpc(m,omega)
            for h in HS:
                c=covariance(k,db,th,R=R,aspect=h,**common)
                dense=covariance(k,db,th,R=R,aspect=h,n_mu=48,n_phi=24,**common)
                out.append(dict(z=z,mass_msun=m,R_mpc=R,aspect=h,
                                angular_quad_relative_to_peak_cov=float(np.max(abs(c-dense))/np.max(abs(dense))),
                                **score(dense,samples)))
    return dict(k_mpc=[float(min(k)),float(max(k))],seed=SEED,
                scope="one-point band-limited Gaussian extrapolation; fixed orientation, no patch counts",
                results=out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--samples",type=int,default=262144)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    if a.samples<1:
        parser.error("--samples must be positive")
    with np.load(a.archive,allow_pickle=False) as data:
        result=run(data,json.loads(a.archive.with_suffix(".json").read_text()),a.samples)
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
