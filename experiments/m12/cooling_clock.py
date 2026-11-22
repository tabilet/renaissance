"""Independent isochoric, frozen-chemistry cooling clock for M12.

Uses M02's H2–H thin loss plus harmonic interpolation to LTE. No chemistry,
heating, shock, radiation background, or gravity. Restrict the comparison to
T_end >= 3 T_CMB (chosen applicability filter, not a physical threshold).
"""
import argparse
import json
from pathlib import Path

from scipy.integrate import quad
from experiments.m02.onezone import CV_H, MYR, h2_power_per_molecule


def clock(n_H, x_H2, T_start, T_end, *, z=20., x_e=2e-4):
    if not (n_H > 0. and 0. <= x_e < 1. and 0. <= x_H2 < .5 and
            0. <= z and 3*2.7255*(1+z) <= T_end < T_start <= 10000. and
            1-x_e-2*x_H2 > 0):
        raise ValueError("outside declared clock domain")
    n_HI = n_H*(1-x_e-2*x_H2)
    def rate(T):
        return x_H2*h2_power_per_molecule(T,n_HI)
    if x_H2 == 0:
        return dict(initial_local_cooling_myr=None, trajectory_to_target_myr=None,
                    frozen_initial_rate_to_target_myr=None)
    residence,_ = quad(lambda T: CV_H/rate(T)/MYR,T_end,T_start,
                       epsabs=1e-11,epsrel=1e-10)
    return dict(initial_local_cooling_myr=CV_H*T_start/rate(T_start)/MYR,
                final_local_cooling_myr=CV_H*T_end/rate(T_end)/MYR,
                trajectory_to_target_myr=residence,
                frozen_initial_rate_to_target_myr=CV_H*(T_start-T_end)/rate(T_start)/MYR)


def report():
    records=[]
    for n in (30.,300.,3000.):
        for x in (.0001,.0005):
            for T_end in (500.,300.,200.):
                records.append(dict(n_H_cm3=n,x_H2=x,T_start_K=1000.,T_end_K=T_end,z=20,
                                    **clock(n,x,1000.,T_end)))
    return {"scope":"fixed chemistry and density, optically thin, no heating; independent quadrature of energy loss",
            "cooling_law":"M02 Galli–Palla atomic-H collider with harmonic interpolation to LTE",
            "records":records}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    a.out.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
