"""Read saved 1D states only. Run from the repository root, with Python 3 and NumPy.

python docs/drafts/cloud-profiles/profiles.py --out /tmp/cloud-profiles
No simulation modules or checkpoint pickles are loaded.
"""
import argparse
import csv
import io
import json
from pathlib import Path

import numpy as np

RUNS = Path("experiments/m20/sweep-runs")
NAMES = """base T200 T600 v0 v2p5 M4750 M76000 n1e3 n1e5 low_initial_H2 low_initial_and_incoming_H2 warmer_incoming_gas no_incoming_coherent_speed base_acting n1e3_acting n1e5_acting base_acting_c10 base_acting_m1e7""".split()
PC, AU = 3.0856775814913673e18, 1.495978707e13
YEAR, SUN = 31557600., 1.98847e33
PER_H = 1.67262192595e-24 * (1 + 4 * 0.083)
RADII = (10 * AU, 100 * AU, 1000 * AU, 0.1 * PC, PC)
FIELDS = ("nH_cm3", "T_K", "vr_kms", "net_in_Msun_yr")


def read(n):
    folder = RUNS / n
    history = json.loads((folder / "history.json").read_text())
    with np.load(folder / "initial.npz", allow_pickle=False) as a, \
            np.load(folder / "seed_state.npz", allow_pickle=False) as b:
        return dict(a), dict(b), history


def edges(z, temperature):
    """Interior edges only. Temperature is an edge diagnostic, not cell energy."""
    r, v, dm = z["r"], z["v"], z["dm"]
    if not (len(r) == len(v) == len(dm) + 1 == 2049 and r[0] == 0
            and np.all(np.diff(r) > 0) and np.all(dm > 0)):
        raise ValueError("unexpected shell geometry")
    a, b = r[:-1], r[1:]
    rho = dm / ((4 * np.pi / 3) * (b - a) * (a*a + a*b + b*b))
    t = np.broadcast_to(temperature, dm.shape)
    mid = r[1:-1]
    u = v[1:-1]
    d = (rho[:-1] + rho[1:]) / 2
    rate = -4 * np.pi * mid**2 * d * u * YEAR / SUN
    y = np.column_stack((d / PER_H, (t[:-1] + t[1:]) / 2, u / 1e5, rate))
    if not np.isfinite(y).all() or np.any(y[:, :2] <= 0):
        raise ValueError("invalid state")
    return mid, y, rho / PER_H


def at(r, y, radius):
    if not r[0] <= radius <= r[-1]:
        return [None] * y.shape[1]
    return [np.interp(np.log(radius), np.log(r), col) for col in y.T]


def compute(reader=read):
    ic = [["setup", "Mgas_Msun", "R_pc", "nH_cm3", "T_K", "v_edge_kms", "H2_per_H",
           "e_per_H", "NFW_M200_Msun", "c", "seed_time_yr", "seed_central_nH_cm3"]]
    sample = [["setup", "state", "r_pc", *FIELDS]]
    post = [["setup", "target_yr", "actual_yr", "net_10AU", "net_100AU", "net_1000AU",
             "net_0.1pc", "net_1pc"]]
    full = {}
    for n in NAMES:
        a, b, h = reader(n)
        start, end = h["seed"][0], h["seed"][-1]
        meta = json.loads(str(b["meta"]))
        halo = meta["host"]["halo"]
        if (meta["k"] or meta["sink_mass"] or start["t"] != 0 or meta["t"] != end["t"]
                or h["inflow"][0]["t"] != end["t"] or h["inflow"][0]["t_since_sink"] != 0):
            raise ValueError(n + " phase mismatch")
        np.testing.assert_array_equal(a["dm"], b["dm"])
        np.testing.assert_allclose(a["v"], a["v"][-1] * a["r"] / a["r"][-1], atol=1e-8)
        initial = edges(a, start["T_c"])
        seed = edges(b, b["T"])
        np.testing.assert_allclose(initial[2], start["n_c"], rtol=1e-7)
        np.testing.assert_allclose([seed[2][0], b["T"][0]], [end["n_c"], end["T_c"]], rtol=1e-8)
        np.testing.assert_allclose(initial[1][:, 3], -3 * a["dm"].sum() * a["v"][-1]
                                   / a["r"][-1] * (initial[0] / a["r"][-1])**3 * YEAR / SUN,
                                   rtol=1e-7)
        ic.append([n, a["dm"].sum()/SUN, a["r"][-1]/PC, start["n_c"], start["T_c"],
                   a["v"][-1]/1e5, start["x2_c"], start["xe_c"],
                   halo["m200"]/SUN if halo else None, halo["concentration"] if halo else None,
                   meta["t"]/YEAR, seed[2][0]])
        for state, (r, y, _) in (("initial", initial), ("seed", seed)):
            full[n, state] = r, y
            for radius in (*RADII, 0.01*PC, 0.3*PC):
                sample.append([n, state, radius/PC, *at(r, y, radius)])
        for target in (0, 100, 1000):
            row = next(x for x in h["inflow"] if x["t_since_sink"] >= target*YEAR)
            vals = [row["mdot"][f"{radius:.6e}"] for radius in RADII]
            rates = [v*YEAR/SUN if v is not None else None for v in vals]
            post.append([n, target, row["t_since_sink"]/YEAR, *rates])
            if target == 0:
                for radius, rate in zip(RADII, rates):
                    if rate is not None:
                        np.testing.assert_allclose(at(*seed[:2], radius)[-1], rate, rtol=1e-8)
    return ic, sample, post, full


def table(rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    for row in rows:
        writer.writerow([format(x, ".9g") if isinstance(x, (float, np.floating)) else x
                         for x in row])
    return out.getvalue()

def stages(reader=read):
    """First saved central samples, without interpolating or reconstructing a full state."""
    rows = [["setup", "target_nH_cm3", "status", "lower_yr", "lower_nH", "sample_yr",
             "sample_nH", "T_K", "H2_per_H", "e_per_H"]]
    for n in NAMES:
        h = reader(n)[2]["seed"]
        for target in (100, 1000, 10000, 100000, 1000000):
            if h[0]["n_c"] > target * (1 + 1.e-10):
                rows.append([n, target, "already above"] + [None] * 7)
                continue
            j = next(i for i, row in enumerate(h)
                     if row["n_c"] >= target * (1 - 1.e-10))
            x = h[j]
            prev = [h[j-1]["t"]/YEAR, h[j-1]["n_c"]] if j else [None, None]
            rows.append([n, target, "bracket" if j else "initial", *prev,
                         x["t"]/YEAR, x["n_c"], x["T_c"], x["x2_c"], x["xe_c"]])
    return rows


def figure(full):
    """Portable four-panel SVG. Keep extrema of each screen interval."""
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="752" viewBox="0 0 1060 752">',
           '<title>Gas profiles for a uniform cloud with and without initial infall</title>',
           '<rect width="1060" height="752" fill="white"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#173149">']

    def label(x, y, text, size=14, anchor="start", bold="normal"):
        svg.append(f'<text x="{x}" y="{y}" font-weight="{bold}" font-size="{size}" '
                   f'text-anchor="{anchor}">{text}</text>')

    def line(x, y, x2, y2, color="#dce4e9", width=1, dash="none"):
        svg.append(f'<path d="M{x},{y} L{x2},{y2}" stroke="{color}" stroke-width="{width}" '
                   f'stroke-dasharray="{dash}"/>')

    label(35, 38, "One cloud, two starting velocities", 25, bold="bold")
    label(35, 64, "19,000 solar masses  ·  no halo potential  ·  radius in physical parsecs", 16)
    series = [("base", "initial", "#64748b", "6 4", "Initial infall, start"),
              ("base", "seed", "#006e79", "none", "Initial infall, seed"),
              ("v0", "seed", "#bc4d19", "9 3", "Static start, seed")]
    for x, (_, _, color, dash, name) in zip((40, 360, 690), series):
        line(x, 95, x+38, 95, color, 3, dash)
        label(x+48, 100, name, 15)
    panels = [("Hydrogen nuclei  [log₁₀(n_H / cm⁻³)]", 1, 14, [2, 5, 8, 11, 14]),
              ("Temperature  [K]", 0, 2500, [0, 500, 1000, 1500, 2000, 2500]),
              ("Radial velocity  [km/s]", -45, 3, [-40, -30, -20, -10, 0]),
              ("Net inward flux  [solar masses/yr]", -0.5, 12, [0, 3, 6, 9, 12])]
    for j, (title, lo, hi, ticks) in enumerate(panels):
        left, top = 74 + 515*(j % 2), 159 + 286*(j//2)
        width, height = 417, 203
        label(left, top-15, title, 16, bold="bold")
        for tick in ticks:
            y = top + height*(hi-tick)/(hi-lo)
            line(left, y, left+width, y)
            label(left-9, y+5, str(tick), anchor="end")
        for k in range(-4, 1):
            x = left + width*(k+4)/4.5
            line(x, top, x, top+height)
            label(x, top+height+21, f"{10**k:g}", anchor="middle")
        for n, stage, color, dash, _ in series:
            r, values = full[n, stage]
            use = r >= 1.e-4*PC
            x = width*(np.log10(r[use]/PC)+4)/4.5
            y = values[use, j]
            if j == 0:
                y = np.log10(y)
            if y.min() < lo or y.max() > hi or x.max() > width:
                raise ValueError("profile outside plot limits")
            indices = []
            for group in np.split(np.arange(len(x)), np.flatnonzero(np.diff(x.astype(int)))+1):
                indices.extend([group[0], group[-1], group[y[group].argmin()], group[y[group].argmax()]])
            pts = " ".join(f"{left+x[i]:.2f},{top+height*(hi-y[i])/(hi-lo):.2f}"
                           for i in sorted(set(indices)))
            svg.append(f'<polyline points="{pts}" fill="none" stroke="{color}" '
                       f'stroke-width="2.5" stroke-linejoin="round" stroke-dasharray="{dash}"/>')
    label(530, 696, "Physical radius [pc]  ·  logarithmic axis", 15, "middle", "bold")
    label(530, 728, "Curves stop at sampled edges. Each seed curve uses its own saved support state.", 14, "middle")
    return "\n".join(svg + ["</g>", "</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    ic, sample, post, full = compute()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("initial", ic), ("profiles", sample), ("inflow", post),
                       ("central", stages())):
        (args.out / (name + ".csv")).write_bytes(table(rows).encode())
    (args.out / "profiles.svg").write_bytes(figure(full).encode())
    # Full-resolution derived edge data are optional local products, outside the note.
    with (args.out / "all-edges.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(sample[0])
        for (n, state), (r, y) in full.items():
            writer.writerows((n, state, radius/PC, *row) for radius, row in zip(r, y))


if __name__ == "__main__":
    main()
