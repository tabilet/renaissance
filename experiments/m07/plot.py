"""Regenerate the M07 two-panel aperture diagnostic from stats JSON."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def figure(report, output):
    rows = report["redshifts"]
    z = np.array([r["z"] for r in rows])
    block = [next(b for b in r["scales"] if b["mass_msun"] == 1e6) for r in rows]
    fig, ax = plt.subplots(1, 2, figsize=(9, 4.15), layout="constrained", sharey=True)
    fig.suptitle("Primordial gas catches up with cold dark matter", x=.57, fontweight="bold")
    for axis, prefix, title in zip(ax, ("delta", "Theta"),
                                   ("Density contrast", "Normalized peculiar convergence")):
        for species, color, label, style in (("b", "#146a64", "Baryons (gas)", "-"),
                                              ("c", "#92461e", "Cold dark matter", "--")):
            data = np.array([b["sigma"][f"{prefix}_{species}"] for b in block])
            axis.plot(1+z, data, color=color, ls=style, lw=2.15, label=label)
        axis.axhline(1., color="#52535a", lw=1, ls=":")
        axis.set(xscale="log", yscale="log", xlim=(1+z.max(), 1+z.min()),
                 title=title, xlabel="Redshift  z")
        ticks = [10, 20, 50, 100, 200, 500, 1100]
        axis.set_xticks([1+v for v in ticks], [str(v) for v in ticks])
        axis.grid(alpha=.2)
    ax[0].set_ylabel("Short-mode RMS on a 1,000,000 solar mass aperture")
    ax[0].legend(loc="lower right", fontsize=8, frameon=False)
    fig.savefig(output, dpi=175)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    figure(json.loads(args.report.read_text()), args.output)
