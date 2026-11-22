"""Plot paired release and deadline interventions from archived M13 histories."""
import argparse
import gzip
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(input_file, output_file):
    with gzip.open(input_file, "rt") as src:
        records = json.load(src)
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.8), layout="constrained")
    fig.suptitle("M13 | Cold gas, confinement, and time to bind", fontsize=16, fontweight="bold")
    colors = ("#163C71", "#A34A00")
    for col, (field, yl, threshold) in enumerate((
        ("radius_pc", "Proper radius (pc)", None),
        ("gas_binding_ratio", "Positive energy / |gas gravity|", 1.),
    )):
        ax = axes[0,col]
        for name, label, color in zip(("pressure_kept","pressure_released"),
                                      ("Pressure held","Pressure switched off"), colors):
            history = records[name]
            ax.plot([a["t_myr"] for a in history], [a[field] for a in history],
                    lw=2.3, color=color, label=label)
        if threshold:
            ax.axhline(threshold, color=".5", ls=":")
        ax.axvline(2., color=".5", ls="--")
        ax.set(xlabel="Time since modeled onset (Myr)", ylabel=yl)
        ax.grid(alpha=.18)
    axes[0,0].set_title("A. External pressure can hold unbound gas", loc="left", fontsize=11)
    axes[0,0].legend(frameon=False, loc="upper left")
    axes[0,1].set_title("B. Both runs have positive gas-only energy", loc="left", fontsize=11)

    for ax, field, yl, threshold in zip(axes[1], ("n_H_cm3","gas_binding_ratio"),
                                        ("Hydrogen nuclei (cm⁻³)","Positive energy / |gas gravity|"),
                                        (100.,1.)):
        for name, label, color in zip(("sheet_later_deadline","sheet_cut"),
                                      ("Supply through 8 Myr","Supply cut at 1 Myr"), colors):
            history = records[name]
            ax.plot([a["t_myr"] for a in history], [a[field] for a in history],
                    lw=2.3, color=color, label=label)
        ax.axhline(threshold, color=".5", ls=":")
        ax.axvline(12., color=".5", ls="--")
        ax.set(xlabel="Time since modeled onset (Myr)", ylabel=yl)
        ax.grid(alpha=.18)
    axes[1,0].set_title("C. The same supply needs sufficient time", loc="left", fontsize=11)
    axes[1,1].set_title("D. Continued supply changes gas-only binding", loc="left", fontsize=11)
    axes[1,0].legend(frameon=False, loc="upper left")
    axes[1,1].text(12.1, .92, "Early deadline", color=".35", fontsize=8)
    fig.savefig(output_file, dpi=152)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("output")
    args = parser.parse_args()
    plot(args.input,args.output)
