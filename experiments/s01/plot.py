"""Plot figure tracings, an independent radius scaling, and derived clocks."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(results,out):
    d=json.loads(Path(results).read_text())["tracks"]
    fig,ax=plt.subplots(2,1,figsize=(8.3,7.0),layout="constrained")
    fig.suptitle("S01 | Published accreting seed benchmark",fontweight="bold",fontsize=15)
    for key,label,color in (("fiducial","Fiducial","#163C71"),
                            ("quarter_fiducial","Quarter rate (holdout)","#9E520B")):
        rec=d[key]
        tab=rec["closure_from_figures"]
        m=[row["mass_msun"] for row in tab]; r=[row["radius_rsun"] for row in tab]
        ax[0].plot(m,r,marker="o",ms=3.6,color=color,lw=1.4,label=label+" figure")
        p=rec["early_radius_screen"]
        ax[0].plot([x["mass_msun"] for x in p],[x["predicted_early_radius_rsun"] for x in p],
                   color=color,ls="--",lw=1.6,label=label+" early scaling")
        z=[x for x in tab if x["tKH_over_tacc"] is not None]
        ax[1].plot([x["mass_msun"] for x in z],[x["tKH_over_tacc"] for x in z],
                   marker="o",ms=3.5,color=color,lw=1.7,label=label)
    ax[0].set(xscale="log",yscale="log",ylabel="Stellar core radius (solar radii)")
    ax[0].legend(frameon=False,fontsize=8,ncol=2)
    ax[1].axhline(1.,color=".45",ls=":",lw=1.1)
    ax[1].set(xscale="log",yscale="log",ylabel="Thermal time / accretion time",
              xlabel="Stellar mass (solar masses)")
    ax[1].legend(frameon=False,fontsize=8)
    for part in ax: part.grid(alpha=.22)
    fig.savefig(out,dpi=145)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("results")
    p.add_argument("output")
    a=p.parse_args()
    plot(a.results,a.output)
