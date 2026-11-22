"""Analytic opposing-face flow control in the local sheet and spine frame."""
import argparse
import json
from pathlib import Path
import numpy as np

from experiments.m10.continuity_control import SCENARIOS


def sheet_frame(normal, spine):
    normal = np.array(normal,dtype=float)
    n_norm = np.linalg.norm(normal)
    if n_norm == 0:
        raise ValueError("sheet normal must be nonzero")
    normal /= n_norm
    tangent = np.asarray(spine,float)-normal*np.dot(spine,normal)
    t_norm = np.linalg.norm(tangent)
    if t_norm < 1e-10:
        raise ValueError("spine must have a nonzero in-plane projection")
    tangent /= t_norm
    return np.stack((normal,np.cross(tangent,normal),tangent),axis=1)


def opposing_face_flux(physical_gradient, normal, spine, halfwidths, *,
                       density=1., origin_velocity=(0,0,0), pattern_velocity=(0,0,0)):
    """Return inward flux per face area for a translating, fixed-shape box.

    Uniform density and affine proper velocity make the mean face velocity
    its face-center value. Output pairs are minus-facing then plus-facing.
    The gradient must already include expansion and use the same units.
    """
    frame=sheet_frame(normal,spine)
    widths=np.asarray(halfwidths,float)
    if np.any(widths<=0) or widths.shape!=(3,) or density<=0:
        raise ValueError("halfwidth and density must be strictly positive")
    velocity=np.asarray(origin_velocity)-np.asarray(pattern_velocity)
    G=np.asarray(physical_gradient,float)
    ans={}
    for i,name in enumerate(("sheet_normal","in_sheet_cross_spine","along_spine")):
        axis=frame[:,i]
        vals=[float(-density*s*np.dot(velocity+G@(s*axis*widths[i]),axis))
              for s in (-1,1)]
        ans[name]={"inward_flux_per_area":vals,"two_sided_inflow":bool(min(vals)>1e-12)}
    return ans


def report():
    n,t=(1.,0.,0.),(0.,0.,1.)
    widths=(.2,.3,.5)
    cases={}
    for key,b in SCENARIOS.items():
        G=np.diag(1-np.asarray(b))
        cases[key]=opposing_face_flux(G,n,t,widths)
    cases["bulk_throughflow_along_spine"]=opposing_face_flux(
        np.zeros((3,3)),n,t,widths,origin_velocity=(0,0,1))
    return {"scope":"unit-density affine controls in H-time units, not self-gravitating gas",
            "halfwidths":widths,"cases":cases}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    a.out.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
