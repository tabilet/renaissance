#!/usr/bin/env python3
"""S08 driver tables from M20's inflow histories (plan.json histories, supply_scenario).
Standard library only.

  python -m experiments.s08.histories write     # inputs/<role>.dat and inputs/manifest.json
  python -m experiments.s08.histories check     # the written tables match their sources

Each table is the imposed no-feedback supply: delivered gain (Msun) against time since sink
creation (yr), gain = (sink_mass - sink_mass at creation) / MSUN, one line per saved M20
inflow row, ending at the history's last row (end_of_forcing). Mdot is piecewise constant
between rows, so the delivered mass equals the sink's gain at every row time. Units are M20's
(M17's MSUN = 1.98847e33 g, Julian year); MESA's own Msun differs by 3e-5 relative, so the
driver and every check work in these solar masses, not in grams.
"""
import argparse
import bisect
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PLAN = json.loads((HERE/"plan.json").read_text(encoding="utf-8"))
INPUTS = HERE/"inputs"
MSUN = 1.98847e33                 # experiments/m17/collapse.py, used by M20
YEAR = 365.25*86400               # Julian year, as M17 and MESA's secyer
ROLES = ("slow", "middle", "fast", "fast_3072")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source(role):
    sel = PLAN["histories"]["selected"][role]
    return ROOT/"experiments"/"m20"/"sweep-runs"/sel["point"]/"history.json", sel


def table_rows(history):
    """(t_yr, gain_msun) per inflow row; refuses a history the driver cannot follow."""
    inflow = history["inflow"]
    t0, m0 = inflow[0]["t_since_sink"], inflow[0]["sink_mass"]
    if t0 != 0.0:
        raise ValueError("first inflow row is not at sink creation")
    # M20 writes its terminal record twice: an exact repeat of the previous row is one row.
    inflow = [r for i, r in enumerate(inflow) if i == 0 or (r["t_since_sink"], r["sink_mass"])
              != (inflow[i-1]["t_since_sink"], inflow[i-1]["sink_mass"])]
    rows = [(r["t_since_sink"]/YEAR, (r["sink_mass"]-m0)/MSUN) for r in inflow]
    for (ta, ga), (tb, gb) in zip(rows, rows[1:]):
        if not tb > ta:
            raise ValueError(f"time not strictly increasing at {tb} yr")
        if gb < ga:
            raise ValueError(f"sink mass decreases at {tb} yr")
    return rows


def mean_rate(rows, gain=100.0):
    """plan.json rate_statistic: gain / time to gain it, Msun/yr; None if never reached."""
    for (ta, ga), (tb, gb) in zip(rows, rows[1:]):
        if gb >= gain:
            t = ta+(gain-ga)*(tb-ta)/(gb-ga)
            return gain/t
    return None


def format_table(role, rows, src_sha):
    head = [f"# S08 driver table: {role} ({PLAN['histories']['selected'][role]['point']})",
            f"# source sha256 {src_sha}",
            "# columns: t_since_sink_yr delivered_gain_msun (M17 MSUN, Julian yr); Mdot piecewise constant between rows",
            str(len(rows))]
    return "\n".join(head+[f"{t:.17e} {g:.17e}" for t, g in rows])+"\n"


def load_table(path):
    """The (t_yr, gain_msun) rows of a written table, read as the MESA extras read it."""
    lines = [l for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip() and not l.lstrip().startswith("#")]
    n = int(lines[0])
    rows = [tuple(float(x) for x in l.split()) for l in lines[1:]]
    if len(rows) != n:
        raise ValueError(f"{path}: {len(rows)} rows, header says {n}")
    return rows


def target(rows, t):
    """Gain delivered by time t under piecewise-constant Mdot (linear in t between rows)."""
    ts = [r[0] for r in rows]
    if t <= ts[0]:
        return rows[0][1]
    if t >= ts[-1]:
        return rows[-1][1]
    i = bisect.bisect_right(ts, t)-1
    (ta, ga), (tb, gb) = rows[i], rows[i+1]
    return ga+(gb-ga)*(t-ta)/(tb-ta)


def mass_check(rows, hist, tol=1e-6):
    """plan checks.mass: delivered mass (star_mass - first-row mass + first-row target)
    against the table at every history row, relative to the target (floored at 1e-6 Msun)."""
    m_seed = hist[0]["star_mass"]-target(rows, hist[0]["star_age"])
    worst, where = 0.0, None
    for r in hist:
        want = target(rows, r["star_age"])
        err = abs((r["star_mass"]-m_seed)-want)/max(want, 1e-6)
        if err > worst:
            worst, where = err, r["star_age"]
    return {"seed_mass_msun": m_seed, "worst_relative": worst, "at_age_yr": where, "pass": worst <= tol}


def build():
    out = {"plan_sha256": sha256(HERE/"plan.json"), "units": "Msun = 1.98847e33 g, yr = 365.25 d", "tables": {}}
    texts = {}
    for role in ROLES:
        path, sel = source(role)
        src = sha256(path)
        if src != sel["sha256"]:
            raise ValueError(f"{role}: {path} sha256 {src} is not the plan's {sel['sha256']}")
        hist = json.loads(path.read_text(encoding="utf-8"))
        rows = table_rows(hist)
        texts[role] = format_table(role, rows, src)
        dts = [b[0]-a[0] for a, b in zip(rows, rows[1:])]
        rates = [(b[1]-a[1])/(b[0]-a[0]) for a, b in zip(rows, rows[1:])]
        out["tables"][role] = {
            "point": sel["point"], "source": str(path.relative_to(ROOT)), "source_sha256": src,
            "table": f"experiments/s08/inputs/{role}.dat",
            "table_sha256": hashlib.sha256(texts[role].encode()).hexdigest(),
            "source_rows": len(hist["inflow"]), "rows": len(rows), "end_yr": rows[-1][0], "delivered_msun": rows[-1][1],
            "mean_rate_first_100_msun_per_yr": mean_rate(rows),
            "shortest_interval_yr": min(dts), "max_interval_rate_msun_per_yr": max(rates)}
    return out, texts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("write", "check"))
    a = ap.parse_args()
    manifest, texts = build()
    if a.action == "write":
        INPUTS.mkdir(exist_ok=True)
        for role, text in texts.items():
            (INPUTS/f"{role}.dat").write_text(text, encoding="utf-8")
        (INPUTS/"manifest.json").write_text(json.dumps(manifest, indent=1)+"\n", encoding="utf-8")
        print(json.dumps(manifest, indent=1))
        return
    saved = json.loads((INPUTS/"manifest.json").read_text(encoding="utf-8"))
    bad = [r for r in ROLES if sha256(INPUTS/f"{r}.dat") != manifest["tables"][r]["table_sha256"]]
    if saved != manifest or bad:
        raise SystemExit(f"driver tables differ from their sources: {bad or 'manifest'}")
    print("driver tables match their sources")


if __name__ == "__main__":
    main()
