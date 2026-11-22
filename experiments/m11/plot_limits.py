"""Visualize the analytic finite-span versus fixed sphere control."""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from experiments.m11.aperture_limits import benchmark


def draw(output):
    span = np.linspace(.6,16,200)
    hvals=(.025,.05,.1)
    colors=("#48637c","#17766b","#a65434")
    fig,ax=plt.subplots(1,2,figsize=(8.8,4.),layout="constrained")
    fig.suptitle("A fixed sphere misses the sheet’s coherence length",fontweight="bold")
    for h,c in zip(hvals,colors,strict=True):
        vals=[benchmark(h,L) for L in span]
        mass=[row["gas_mass_to_Jeans_mass_at_spherical_mean_density"] for row in vals]
        counts=[row["allowed_unstable_mode_count"] for row in vals]
        ax[0].plot(span,mass,color=c,lw=2,label=f"Half-thickness {h:g} × Jeans wavelength")
        ax[1].plot(span,counts,color=c,lw=2,drawstyle="steps-mid")
    ax[0].set(ylim=(0,1.05),title="Fixed spherical aperture",ylabel="Enclosed gas mass / Jeans mass")
    ax[0].axhline(1.,color="#444",ls=":",lw=1)
    ax[0].legend(loc="upper right",bbox_to_anchor=(1.,.89),frameon=False,fontsize=8)
    ax[1].set(ylim=(0,10.2),title="Thin-sheet instability",ylabel="Number of allowed unstable wavelengths")
    for a in ax:
        a.set_xlabel("Coherent span / in-slab Jeans wavelength")
        a.grid(alpha=.18)
    fig.savefig(output,dpi=175)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    draw(p.parse_args().output)
