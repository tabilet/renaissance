"""M21 report numbers and figures, from saved results only.

Reads experiments/m21/audit.json (Tier A's recomputed values), audit-a4.json (the A4 output Peter
ran on yixin), each M20 run's history.json and S08's record.json. Writes report-numbers.json and
three SVG figures next to this file. Runs no model and imports nothing from experiments/.

    python3 -m experiments.m21.report
"""

import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RUNS = os.path.join(ROOT, "experiments", "m20", "sweep-runs")
MSUN = 1.98847e33   # g; the value M20 uses (checked against the recorded sink masses below)
YR = 3.15576e7      # s, Julian year

GRID = ["base", "T200", "T600", "v0", "v2p5", "M4750", "M76000", "n1e3", "n1e5",
        "low_initial_H2", "low_initial_and_incoming_H2", "warmer_incoming_gas",
        "no_incoming_coherent_speed", "turbulent_support",
        "base_acting", "n1e3_acting", "n1e5_acting", "base_acting_c10", "base_acting_m1e7",
        "base_control"]
GROUP = {**{p: "one at a time" for p in GRID[:9]},
         **{p: "M13 cloud" for p in GRID[9:14]},
         **{p: "host" for p in GRID[14:]}}
CONV = ["base", "base_acting", "n1e3", "n1e5"]


def load(path):
    with open(os.path.join(ROOT, path)) as f:
        return json.load(f)


def rng(values):
    return [min(values), max(values)]


def s08_history():
    """The history S08 attempted: the slow history its frozen plan selected, which must agree
    with the history its record gives for the scored c_slow attempt."""
    plan = load("experiments/s08/plan.json")
    rec = load("experiments/s08/record.json")
    h = plan["histories"]["selected"]["slow"]["point"]
    scored = [t["run"].split()[0] for t in rec["attempts"] if t["scored"]]
    if rec["verdicts"]["c_slow"]["history"].split()[0] != h or scored != ["c_slow"]:
        raise ValueError(f"S08 plan history {h!r} disagrees with its record "
                         f"({rec['verdicts']['c_slow']['history']!r}, scored {scored})")
    return h


def numbers():
    a = load("experiments/m21/audit.json")
    a4 = load("experiments/m21/audit-a4.json")["runs"]
    s08 = load("experiments/s08/record.json")
    labels = a["qualification"]["labels"]
    seeded = [p for p in GRID if labels[p]["label"] != "no seed by deadline"]
    rows = {}
    for p in GRID:
        lab = labels[p]
        row = dict(group=GROUP[p], label=lab["label"], qualifiers=lab["qualifiers"])
        if p in seeded:
            a2, a5, a6, a7 = a["A2"][p], a["A5"][p], a["A6"][p], a["A7"][p]
            q = a["qualification"]["runs"][p]
            t_ff = q["limits"]["t_ff_s"]
            row.update(
                seed_msun=a2["mass_msun"], seed_radius_1e11cm=a2["radius_cm"] / 1e11,
                T_c=a2["T_c"], support_s=a2["support_time_s"], support_tff=a2["support_time_s"] / t_ff,
                m19_fraction=a4[p]["m19_fraction"], m20_fraction=a4[p]["m20_fraction"],
                sink_msun={y: a7["at_yr"][y]["msun"] for y in ("10", "100", "1000")},
                supply_end_kyr=a7["supply_end_s"] / YR / 1e3,
                final_sink_msun=a7["final_sink_msun"],
                stop="both" if a5["both"] else ("all but the outermost shell" if a5["P1"] else
                                                 "no bound infalling shell"),
                outer_fraction=a5["residual_fraction"], outer_class=a5["outer"]["recorded_class"],
                outer_arrival_estimate_kyr=(a6.get("since_creation_s") / YR / 1e3
                                            if a6.get("since_creation_s") is not None else None),
                outer_arrival_outcome=a6.get("outcome"),
                outer_travel_kyr=(a6.get("travel_s") / YR / 1e3
                                  if a6.get("travel_s") is not None else None),
                creation_msun=a7["creation_mass_check"]["saved"] / MSUN,
                rate_time_yr=a["figure4"]["ranked"][p]["time_s"] / YR,
                rate_100msun_per_yr=a["figure4"]["ranked"][p]["rate_msun_per_yr"],
                rate_rank=a["figure4"]["ranked"][p]["display_rank"],
                rate_rank_interval=a["figure4"]["ranked"][p]["rank_interval"])
            row["waiver_dependent"] = "waiver-dependent" in " ".join(lab["qualifiers"])
        rows[p] = row
    s = {p: rows[p] for p in seeded}
    distinct = [p for p in seeded if p != "base_control"]
    m = rng([s[p]["seed_msun"] for p in distinct])
    k = rng([s[p]["sink_msun"]["1000"] for p in distinct])
    conv = {}
    for p in CONV:
        c = a["convergence"][p]
        conv[p] = dict(seed_mass=c["mass_3072_vs_2048"], seed_radius=c["radius_3072_vs_2048"],
                       sink_10yr=c["sink_10yr"][2], sink_100yr=c["sink_100yr"][2],
                       sink_1000yr=c["sink_1000yr"][2], supply_end=c["supply_end"][2])
    c_slow = s08["verdicts"]["c_slow"]["at"]
    s08h = s08_history()
    w = s[s08h]
    summary = dict(
        grid_entries=len(GRID), seeded=len(seeded), censored=[p for p in GRID if p not in seeded],
        seed_msun=m, seed_fold=m[1] / m[0],
        seed_radius_1e11cm=rng([s[p]["seed_radius_1e11cm"] for p in distinct]),
        T_c=rng([s[p]["T_c"] for p in distinct]),
        support_tff=rng([s[p]["support_tff"] for p in distinct]),
        sink_1000yr_msun=k, sink_1000yr_fold=k[1] / k[0],
        supply_end_kyr=rng([s[p]["supply_end_kyr"] for p in distinct]),
        delivered_percent=rng([100 * (1 - s[p]["outer_fraction"]) for p in distinct]),
        stop_counts={x: sum(1 for p in distinct if s[p]["stop"] == x)
                     for x in ("all but the outermost shell", "both", "no bound infalling shell")},
        waiver_dependent=sorted(p for p in distinct if s[p]["waiver_dependent"]),
        outer_arrival_estimate_kyr=rng([s[p]["outer_arrival_estimate_kyr"] for p in distinct]),
        outer_travel_kyr=rng([s[p]["outer_travel_kyr"] for p in distinct]),
        outer_arrival_over_supply_end=rng([s[p]["outer_arrival_estimate_kyr"] / s[p]["supply_end_kyr"]
                                           for p in distinct]),
        rate_100msun_per_yr=rng([s[p]["rate_100msun_per_yr"] for p in distinct]),
        base_control_equals_base=all(s["base"][x] == s["base_control"][x]
                                     for x in ("seed_msun", "seed_radius_1e11cm", "supply_end_kyr")),
        convergence=conv,
        s08=dict(history=s08h, verdict=s08["verdicts"]["c_slow"]["verdict"],
                 stop_age_yr=c_slow["age_yr_since_sink_creation"],
                 stop_star_msun=c_slow["star_mass_msun"],
                 supply_end_kyr=w["supply_end_kyr"],
                 stop_over_supply_end=c_slow["age_yr_since_sink_creation"] / (w["supply_end_kyr"] * 1e3)),
        verdicts=a["A10"]["summary"]["verdicts"])
    return dict(source="experiments/m21/report.py", grid=rows, summary=summary)


# --- figures: plain SVG, no plotting library --------------------------------------------------

W, H, L, R, T, B = 640, 420, 70, 20, 30, 50
COL = {"one at a time": "#3b6ea8", "M13 cloud": "#c0612b", "host": "#3d8c5a"}


def _log_axis(lo, hi):
    a, b = math.floor(math.log10(lo)), math.ceil(math.log10(hi))
    return a, b


def _svg(body, title, w=W, h=H):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="11">'
            f'<rect width="{w}" height="{h}" fill="white"/>'
            f'<text x="{w/2}" y="18" text-anchor="middle" font-size="13">{title}</text>'
            + body + "</svg>\n")


def _axes(xa, xb, ya, yb, xlabel, ylabel, xlog=True, ylog=True):
    def X(v):
        f = (math.log10(v) - xa) / (xb - xa) if xlog else (v - xa) / (xb - xa)
        return L + f * (W - L - R)

    def Y(v):
        f = (math.log10(v) - ya) / (yb - ya) if ylog else (v - ya) / (yb - ya)
        return H - B - f * (H - T - B)
    out = [f'<rect x="{L}" y="{T}" width="{W-L-R}" height="{H-T-B}" fill="none" stroke="black"/>']
    for e in range(xa, xb + 1):
        v = 10 ** e if xlog else e
        out.append(f'<line x1="{X(v):.1f}" y1="{H-B}" x2="{X(v):.1f}" y2="{H-B+4}" stroke="black"/>'
                   f'<text x="{X(v):.1f}" y="{H-B+16}" text-anchor="middle">'
                   + (f"1e{e}" if xlog else f"{e}") + "</text>")
    for e in range(ya, yb + 1):
        v = 10 ** e if ylog else e
        out.append(f'<line x1="{L-4}" y1="{Y(v):.1f}" x2="{L}" y2="{Y(v):.1f}" stroke="black"/>'
                   f'<text x="{L-6}" y="{Y(v)+4:.1f}" text-anchor="end">'
                   + (f"1e{e}" if ylog else f"{e}") + "</text>")
    out.append(f'<text x="{(L+W-R)/2}" y="{H-12}" text-anchor="middle">{xlabel}</text>'
               f'<text transform="translate(16,{(T+H-B)/2}) rotate(-90)" text-anchor="middle">{ylabel}</text>')
    return X, Y, out


def _legend(extra=(), x0=L, y0=T):
    out, y = [], y0 + 14
    for g, c in COL.items():
        out.append(f'<circle cx="{x0+12}" cy="{y-4}" r="4" fill="{c}"/><text x="{x0+20}" y="{y}">{g}</text>')
        y += 14
    for text in extra:
        out.append(f'<text x="{x0+8}" y="{y}">{text}</text>')
        y += 14
    return out


# Figure 1: the imposed values (grid size, resolution, sink radius) are quoted from M20's frozen
# sweep plan; the ranges are read from the saved summary. check_numbers.py checks every line.
FIG1_N, FIG1_SINK_AU = "2,048", "10"


def fig1(n):
    s = n["summary"]
    lo, hi = s["supply_end_kyr"]
    boxes = [
        ("cloud", "Cloud (imposed)", False,
         ["1D metal-free gas with", "primordial cooling and", "chemistry; uniform start,",
          "homologous velocities,", "optional static NFW halo", f"{s['grid_entries']} grid points, N = {FIG1_N}"]),
        ("seed", "Seed (measured)", False,
         ["pressure support at the", "tracker-selected state",
          f"{s['seeded']} of {s['grid_entries']} entries",
          f"{s['seed_msun'][0]:.2g} to {s['seed_msun'][1]:.2g} Msun"]),
        ("sink", "Sink (inflow measured)", False,
         [f"{FIG1_SINK_AU} AU supply boundary,", "not a star's surface;",
          f"history stops {lo:.3g} kyr", f"to {hi / 1e3:.3g} Myr after creation;",
          "outermost shell's arrival", "unknown"]),
        ("star", "Star (not computed)", True,
         ["burning onset", "not computed (S08)", "no onset mass or time"]),
    ]
    links = [
        ("cloud-seed", False, ["collapse: measured", "opacity waiver: imposed"]),
        ("seed-sink", False, ["sink at support: imposed", "inflow: measured"]),
        ("sink-star", True, ["untaken", "S08's one scored", "attempt stopped"]),
    ]
    bw, gap, x0, y0, bh = 176, 140, 20, 50, 150
    w, h = x0 * 2 + 4 * bw + 3 * gap, 300
    out = ['<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
           '<path d="M0,0 L8,4 L0,8 z" fill="context-stroke"/></marker></defs>']
    for i, (key, head, untaken, lines) in enumerate(boxes):
        x = x0 + i * (bw + gap)
        style = ' stroke="#888888" stroke-dasharray="6,4"' if untaken else ' stroke="black"'
        body = "".join(f'<text x="{x + 8}" y="{y0 + 40 + 15 * k}">{t}</text>' for k, t in enumerate(lines))
        out.append(f'<g id="box-{key}"><title>{key}</title>'
                   f'<rect x="{x}" y="{y0}" width="{bw}" height="{bh}" fill="none"{style}/>'
                   f'<text x="{x + 8}" y="{y0 + 20}" font-weight="bold">{head}</text>{body}</g>')
    for i, (key, untaken, lines) in enumerate(links):
        xa = x0 + (i + 1) * bw + i * gap + 4
        xb = xa + gap - 8
        y = y0 + bh / 2
        style = ' stroke="#888888" stroke-dasharray="6,4"' if untaken else ' stroke="black"'
        body = "".join(f'<text x="{(xa + xb) / 2}" y="{y + 22 + 13 * k}" text-anchor="middle" '
                       f'font-size="10">{t}</text>' for k, t in enumerate(lines))
        out.append(f'<g id="link-{key}"><title>{key}</title>'
                   f'<line x1="{xa}" y1="{y}" x2="{xb}" y2="{y}" stroke-width="1.6"{style} '
                   f'marker-end="url(#a)"/>{body}</g>')
    out.append(f'<text x="{x0}" y="{h - 40}">Solid: computed links. Dashed grey: the stellar step, '
               f'not taken; no result.</text>'
               f'<text x="{x0}" y="{h - 22}">Measured: computed by M20 and recomputed by M21. '
               f'Imposed: chosen in the frozen plans.</text>')
    return _svg("".join(out), "Figure 1. From an imposed cloud to measured seed and sink inflow; the stellar step not taken", w, h)


def fig2(n):
    s = {p: r for p, r in n["grid"].items() if "seed_msun" in r and p != "base_control"}
    X, Y, out = _axes(-3, 0, 1, 5, "seed mass (Msun)", "sink mass 1,000 yr after sink creation (Msun)")
    for p, r in s.items():
        x, y = X(r["seed_msun"]), Y(r["sink_msun"]["1000"])
        fill = COL[r["group"]] if not r["waiver_dependent"] else "white"
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{fill}" stroke="{COL[r["group"]]}" '
                   f'stroke-width="1.6"><title>{p}</title></circle>')
        if p in CONV:
            out.append(f'<rect x="{x-7:.1f}" y="{y-7:.1f}" width="14" height="14" fill="none" stroke="black"/>')
    out += _legend(["open marker: waiver-dependent seed", "square: resolution-checked point"])
    return _svg("".join(out), "Figure 2. Seed mass and sink mass at 1,000 yr (18 distinct seeded points)")


def fig3(n):
    s08h = n["summary"]["s08"]["history"]
    X, Y, out = _axes(0, 7, -1, 5, "time since sink creation (yr)", "sink mass (Msun)")
    for p, r in n["grid"].items():
        if "seed_msun" not in r or p == "base_control":
            continue
        with open(os.path.join(RUNS, p, "history.json")) as f:
            rows = json.load(f)["inflow"]
        pts = [(q["t_since_sink"] / YR, q["sink_mass"] / MSUN) for q in rows
               if q["t_since_sink"] > 0 and q["sink_mass"] > 0]
        pts = [(t, mm) for t, mm in pts if t >= 1 and mm >= 0.1]
        if not pts:
            continue
        step = max(1, len(pts) // 200)
        pts = pts[::step] + [pts[-1]]
        d = " ".join(f"{X(t):.1f},{Y(mm):.1f}" for t, mm in pts)
        dash = ' stroke-dasharray="5,3"' if r["stop"] == "both" else ""
        width = "2.4" if p == s08h else "1.1"
        out.append(f'<polyline points="{d}" fill="none" stroke="{COL[r["group"]]}" stroke-width="{width}"'
                   f'{dash}><title>{p}</title></polyline>')
    for p in CONV:
        with open(os.path.join(RUNS, p + "_3072", "history.json")) as f:
            rows = json.load(f)["inflow"]
        pts = [(q["t_since_sink"] / YR, q["sink_mass"] / MSUN) for q in rows
               if q["t_since_sink"] / YR >= 1 and q["sink_mass"] / MSUN >= 0.1]
        step = max(1, len(pts) // 200)
        pts = pts[::step] + [pts[-1]]
        d = " ".join(f"{X(t):.1f},{Y(mm):.1f}" for t, mm in pts)
        out.append(f'<polyline points="{d}" fill="none" stroke="#000000" stroke-width="0.9" '
                   f'stroke-dasharray="1.5,2"><title>{p}_3072</title></polyline>')
    both = [p for p, r in n["grid"].items() if r.get("stop") == "both"]
    out += _legend([f"thick: {s08h} (the history S08 attempted)",
                    f"dashed: met both stops ({', '.join(both)})",
                    "dotted black: N = 3,072 reruns of base, base_acting, n1e3, n1e5"])
    return _svg("".join(out), "Figure 3. Sink mass against time since sink creation (18 distinct seeded points and 4 convergence reruns)")


def fig4(n):
    s = sorted(((r["rate_100msun_per_yr"], p, r) for p, r in n["grid"].items() if "seed_msun" in r),
               key=lambda x: x[0])
    X, Y, out = _axes(-2, 2, 0, len(s) + 1, "mean rate over the first 100 Msun (Msun/yr)", "", ylog=False)
    out = [o for o in out if "rotate(-90)" not in o and 'text-anchor="end"' not in o]
    for i, (rate, p, r) in enumerate(s, start=1):
        lo, hi = r["rate_rank_interval"]
        flag = f"; {lo}-{hi}" if hi > lo else ""
        y = H - B - i * (H - T - B) / (len(s) + 1)
        out.append(f'<line x1="{X(10**-2):.1f}" y1="{y:.1f}" x2="{X(rate):.1f}" y2="{y:.1f}" '
                   f'stroke="{COL[r["group"]]}" stroke-width="5"/>'
                   f'<text x="{X(rate)+4:.1f}" y="{y+4:.1f}">{p} ({r["rate_rank"].replace(" (tie)", "")}{flag})</text>')
    out += _legend(["(rank; = marks the tie;", "then any rank interval", "wider than one place)"],
                   x0=W - R - 170, y0=H - B - 100)
    return _svg("".join(out), "Figure 4. Mean inflow rate over the first 100 Msun gained, slowest first (19 entries)")


def main():
    n = numbers()
    with open(os.path.join(HERE, "report-numbers.json"), "w") as f:
        json.dump(n, f, indent=1)
    for name, fn in (("fig1-pipeline.svg", fig1), ("fig2-seed-vs-inflow.svg", fig2), ("fig3-inflow-histories.svg", fig3),
                     ("fig4-rate-ranks.svg", fig4)):
        with open(os.path.join(HERE, name), "w") as f:
            f.write(fn(n))
    print(json.dumps(n["summary"], indent=1))


if __name__ == "__main__":
    main()
