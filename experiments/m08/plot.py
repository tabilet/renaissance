"""Plot the gravity-only aperture impact at both matching epochs."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from experiments.m07.stats import FIELDS, summarize


def aperture_ratio(data, q, omega_m, A_s, n_s, pivot, mass):
    valid = data["z"] <= data["z_match"][q]
    z = data["z"][valid]
    summary = {}
    for case in ("full", "no_baryon"):
        values = [summarize(data["k_mpc"], {f: data[f"{case}_{f}"][q, i]
                                          for f in FIELDS},
                            omega_m_h2=omega_m, A_s=A_s, n_s=n_s,
                            pivot_mpc=pivot, masses_msun=(mass,))["scales"][0]["sigma"]
                  for i in np.flatnonzero(valid)]
        summary[case] = {f: np.array([row[f] for row in values]) for f in FIELDS}
    return z, {f: 100*(summary["no_baryon"][f]/summary["full"][f]-1) for f in FIELDS}


def figure(data, manifest, output):
    cosmos = manifest["cosmology"]
    fig, axes = plt.subplots(1, 2, figsize=(9.1, 4.2), layout="constrained", sharey=True)
    fig.suptitle("Removing gas perturbations from gravity slows both fluids", fontweight="bold")
    for q, z_match in enumerate(data["z_match"]):
        z, ratios = aperture_ratio(data, q, cosmos["ombh2"]+cosmos["omch2"],
                                   manifest["A_s"], manifest["n_s"],
                                   manifest["pivot_mpc_inv"], 1e6)
        for ax, field_type, title in zip(axes, ("delta", "Theta"),
                                        ("Density contrast", "Peculiar-flow convergence")):
            style = "-" if z_match == 200 else "--"
            for s, color, label in (("b", "#146a64", "Gas"), ("c", "#92461e", "CDM")):
                ax.plot(1+z, ratios[f"{field_type}_{s}"], lw=2, color=color, ls=style,
                        label=f"{label}, start z={z_match:.0f}")
            ax.set(xscale="log", xlim=(201, 11), xlabel="Redshift  z", title=title)
            ticks = [10, 20, 50, 100, 200]
            ax.set_xticks([1+v for v in ticks], [str(v) for v in ticks])
            ax.axhline(0., color="#52535a", lw=0.8)
            ax.grid(alpha=.18)
    axes[0].set_ylabel("RMS change without baryon gravity (%)")
    axes[1].legend(loc="lower left", fontsize=8, frameon=False)
    fig.savefig(output, dpi=175)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    with np.load(args.archive, allow_pickle=False) as data:
        figure(data, json.loads(args.manifest.read_text()), args.output)
