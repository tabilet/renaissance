"""Compare the same prescribed sheet using three equal-volume boundaries."""
import argparse
import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

SHAPES = (("sphere", "Sphere", "#48637c"), ("oblate_aligned", "Aligned oblate", "#17766b"),
          ("oblate_misaligned", "Misaligned oblate", "#a65434"))


def draw(data, out):
    x = np.arange(len(data["scales"]))
    fig, ax = plt.subplots(1, 2, figsize=(9.1, 4.1), layout="constrained")
    fig.suptitle("One sheet, three ways to draw its boundary", fontweight="bold")
    for j, (key, name, color) in enumerate(SHAPES):
        results = [s["shapes"][key]["proper"] for s in data["scales"]]
        coord = x+.23*(j-1)
        ax[0].bar(coord, [r["mass_excess_over_nominal"] for r in results],
                  width=.22, label=name, color=color)
        caps = [min(r["inward_high_cap_per_background_mass_H"],
                    r["inward_low_cap_per_background_mass_H"]) for r in results]
        ax[1].bar(coord, caps, width=.22, color=color)
    for a in ax:
        a.set_xticks(x, ["100,000", "1 million", "10 million"])
        a.set_xlabel("Nominal aperture mass (solar masses)")
        a.grid(axis="y",alpha=.18,zorder=0)
    ax[0].set_title("Mean density contrast")
    ax[0].axhline(1.,color="#444",ls=":",lw=1)
    ax[0].set_ylim(0,2.65)
    ax[0].legend(loc="upper right",fontsize=8, ncols=3,frameon=False)
    ax[1].set_title("Weaker of the two cap fluxes")
    ax[1].set_ylabel("Inward flux / (background mass × H)")
    ax[1].axhline(0., color="#444",lw=.8)
    ax[1].text(.97,.93,"Positive: both caps feed the layer",transform=ax[1].transAxes,
               ha="right",va="top",fontsize=8)
    fig.savefig(out,dpi=175)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    draw(json.loads(args.report.read_text()),args.output)
