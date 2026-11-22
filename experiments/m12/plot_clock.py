"""Plot the independent fixed-chemistry cooling-clock trajectory."""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from experiments.m12.cooling_clock import clock


def draw(output):
    fig, ax = plt.subplots(figsize=(7.3, 4.3), layout="constrained")
    end = np.linspace(999., 200., 160)
    n, x = 300., 5e-4
    rows = [clock(n,x,1000.,t) for t in end]
    real = [r["trajectory_to_target_myr"] for r in rows]
    frozen = [r["frozen_initial_rate_to_target_myr"] for r in rows]
    ax.plot(real, end, label="Cooling rate changes with temperature", color="#17766b", lw=2.5)
    ax.plot(frozen, end, label="Cooling rate held at its initial value", color="#a65434", lw=2, ls="--")
    ax.hlines(500., 0., 2.0, color="#606364", lw=1, ls=":", label="500 K comparison threshold")
    ax.set(xlim=(0,2), ylim=(185,1010), xlabel="Time since 1,000 K (Myr)", ylabel="Gas temperature (K)",
           title="The last part of molecular cooling takes longer")
    ax.legend(loc="upper right", frameon=False, fontsize=8)
    ax.text(.97,.62,"Fixed density: 300 H nuclei/cm³\nFixed H₂ abundance: 0.0005 per H nucleus",
            transform=ax.transAxes, ha="right", va="top", fontsize=8)
    ax.grid(alpha=.18)
    fig.savefig(output,dpi=175)
    plt.close(fig)


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("output",type=Path)
    draw(a.parse_args().output)
