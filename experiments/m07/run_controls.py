"""Re-run nominal, cadence-only, and tighter-accuracy CAMB controls."""
import argparse
from pathlib import Path

import numpy as np

from experiments.m07.run_baseline import EXACT_Z, compute, grid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="Destination for temporary control archives")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    k, z = grid(800, 18, 96)
    runs = [
        ("nominal", k, z, {}),
        ("cadence", k, z, dict(boost=1.15, tol_boost=1.25, hierarchy_boost=1.1)),
        ("tighter", k[::3], np.array(EXACT_Z),
         dict(boost=1.25, tol_boost=1.6, hierarchy_boost=1.2)),
    ]
    for name, modes, redshifts, numerics in runs:
        np.savez_compressed(args.out / f"{name}.npz", **compute(modes, redshifts, **numerics))


if __name__ == "__main__":
    main()
