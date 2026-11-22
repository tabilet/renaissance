"""Plot M14 physical parcel and independent radial-control results."""
import argparse
import gzip
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(input_file, output_file):
    with gzip.open(input_file,"rt") as src:
        d=json.load(src)
    fig, axes=plt.subplots(2,2,figsize=(10,6.9),layout="constrained")
    fig.suptitle("M14 | Molecular cooling and a separate test of pressure support",
                 fontsize=14, fontweight="bold")
    tracks=d["thermochemistry"]
    for ax, field, yl in ((axes[0,0],"T_K","Temperature (K)"),
                           (axes[0,1],"x_H2","Molecules per H nucleus")):
        for name,label,color in (("nominal","Nominal","#163C71"),
                                 ("cie_omitted","Continuum emission off","#A34A00"),
                                 ("continuum_artificially_thin","Continuum trapping off","#168372")):
            records=tracks[name]
            ax.plot([r["n_H_cm3"] for r in records],[r[field] for r in records],
                    label=label,color=color,lw=2.2)
        ax.set(xscale="log",xlabel="H nuclei per cm³",ylabel=yl)
        ax.grid(alpha=.2)
    axes[0,0].set_title("A. Prescribed compression: temperature",loc="left",fontsize=11)
    axes[0,1].set_title("B. H₂ forms, then partly dissociates",loc="left",fontsize=11)
    axes[0,0].legend(loc="upper left",frameon=False,fontsize=8)

    tracks=d["radial_barotrope"]
    for ax, field, yl in ((axes[1,0],"central_density","Central density (code units)"),
                           (axes[1,1],"continuous_sound_crossings","Continuous acoustic crossings")):
        for name,label,color in (("stiff_branch","Stiffened branch","#163C71"),
                                 ("unstiffened","Soft branch throughout","#A34A00")):
            records=tracks[name]
            ax.plot([r["t"] for r in records],[r[field] for r in records],
                    label=label,color=color,lw=2.2)
        ax.set(xlabel="Time (code units)",ylabel=yl)
        ax.grid(alpha=.2)
    axes[1,0].set_yscale("log")
    axes[1,1].axhline(1,color=".5",ls=":")
    axes[1,0].set_title("C. Independent radial model: central density",loc="left",fontsize=11)
    axes[1,1].set_title("D. Only the stiffened run passes the dwell test",loc="left",fontsize=11)
    axes[1,0].legend(loc="upper right",frameon=False,fontsize=8)
    fig.savefig(output_file,dpi=148)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("output")
    args=p.parse_args()
    plot(args.input,args.output)
