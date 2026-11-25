#!/usr/bin/env python3
"""Score S06 runs by the frozen plan.json. Standard library only.

  score.py marks RUN_DIR                      onset marks of one run
  score.py converge Q|F BASE MESH DT          shifts, pass and the U second term
  score.py op03 CASE RUN_DIR [--reserved]     windows; the fiducial late window is
                                              computed only with --reserved
A mark is the first bracketed crossing. No extrapolation: a target outside the
track is missing, and a missing anchor fails its window.
"""
import argparse
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE/"plan.json").read_text(encoding="utf-8"))
REF = json.loads((HERE.parent/"s01"/"reference-curves.json").read_text(encoding="utf-8"))
MARK_MIN_MSUN = 20.0
U_MARKS = ("cno_over_pp", "share_0.5", "share_0.9", "share_1.0", "fuel_1e-3")


def read_history(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    head = next(i for i, l in enumerate(lines) if l.split()[:1] == ["model_number"])
    names = lines[head].split()
    rows = [dict(zip(names, map(float, l.split()))) for l in lines[head+1:]
            if len(l.split()) == len(names)]
    if not rows:
        raise ValueError(f"no rows in {path}")
    # A retried or restarted model number replaces the earlier row.
    last = {}
    for r in rows:
        last[int(r["model_number"])] = r
    return [last[k] for k in sorted(last)]


def margins(rows):
    h0 = rows[0]["s05_h1_central_msun"]
    share = lambda r: r["s05_L_nuclear_net_lsun"]/r["s05_L_intrinsic_lsun"]
    return {
        "cno_over_pp": lambda r: r["cno"]-r["pp"],            # both log10 Lsun
        "share_0.5": lambda r: share(r)-0.5,
        "share_0.9": lambda r: share(r)-0.9,
        "share_1.0": lambda r: share(r)-1.0,
        "fuel_1e-3": lambda r: (h0-r["s05_h1_central_msun"])/h0-1e-3}


def marks(rows):
    use = [r for r in rows if r["star_mass"] >= MARK_MIN_MSUN]
    out = {}
    for name, f in margins(rows).items():
        out[name] = None
        for a, b in zip(use, use[1:]):
            fa, fb = f(a), f(b)
            if fa < 0 <= fb:
                w = -fa/(fb-fa)
                out[name] = a["star_mass"]+w*(b["star_mass"]-a["star_mass"])
                break
    m = min(use, key=lambda r: r["s05_R_core"], default=None)
    out["radius_min"] = {"mass_msun": m["star_mass"], "radius_rsun": m["s05_R_core"]} if m else None
    return out


def converge(base, mesh, dt):
    """Return the shifts of each U mark and the U second term as a mass fraction."""
    shifts, ok = {}, True
    for name in U_MARKS:
        shifts[name] = {}
        for label, test in (("mesh", mesh), ("dt", dt)):
            a, b = base[name], test[name]
            s = None if a is None or b is None else abs(b-a)/a
            shifts[name][label] = s
            ok = ok and s is not None
    found = [s for d in shifts.values() for s in d.values() if s is not None]
    largest = max(found, default=None)
    return {"shifts": shifts, "largest_shift": largest, "all_marks_reached": ok,
            "pass": bool(ok and largest <= 1/15),
            "u_second_term_fraction": 3*largest if ok else None}


def sensitivity(base, runs, finals, limit, stop):
    """Shift of every U mark from `base` for each run, under plan-sensitivity.json."""
    out, ok = {}, True
    for name, m in runs.items():
        d = {k: None if base[k] is None or m[k] is None else abs(m[k]-base[k])/base[k]
             for k in U_MARKS}
        good = finals[name] >= stop and all(v is not None and v <= limit for v in d.values())
        out[name] = {"shifts": d, "marks_msun": m, "final_mass_msun": finals[name], "pass": good}
        ok = ok and good
    return {"limit": limit, "runs": out, "pass": bool(runs) and ok}


def interp(rows, mass, column):
    """log10(column) at mass, linear in mass between bracketing rows, else None."""
    for a, b in zip(rows, rows[1:]):
        if a["star_mass"] <= mass <= b["star_mass"] and b["star_mass"] > a["star_mass"]:
            w = (mass-a["star_mass"])/(b["star_mass"]-a["star_mass"])
            return (1-w)*math.log10(a[column])+w*math.log10(b[column])
    return None


def op03(rows, case, reserved=False):
    """The fiducial late window stays closed unless `reserved` is set."""
    spec = PLAN["op03_comparison"]
    tol, result = spec["tolerance_dex"], {}
    for window, (lo, hi) in spec["domain_windows_msun"].items():
        if window == "late" and case == "fiducial" and not reserved:
            result[window] = {"status": "reserved, not opened"}
            continue
        items = []
        for anchor in REF["cases"][case]["anchors"]:
            if not lo <= anchor["mass_msun"] <= hi:
                continue
            for key, col in (("radius_rsun", "s05_R_core"), ("L_intrinsic_lsun", "s05_L_intrinsic_lsun")):
                if anchor[key] is None:
                    continue
                v = interp(rows, anchor["mass_msun"], col)
                d = None if v is None else v-math.log10(anchor[key])
                items.append({"mass_msun": anchor["mass_msun"], "quantity": key, "dex": d,
                              "pass": d is not None and abs(d) <= tol})
        result[window] = {"pass": bool(items) and all(i["pass"] for i in items), "anchors": items}
    return result


def bookkeeping(rows):
    """Plan checks: energy per step, and observed central H-1 change against MESA's
    own nuclear and mixing terms (not the exported remainder)."""
    lim = PLAN["bookkeeping_checks"]
    e = max(r["s05_max_rel_E_err_Ldt"] for r in rows)
    h0 = rows[0]["s05_h1_central_msun"]
    n0, m0 = rows[0]["s05_run_dh1_nuc_msun"], rows[0]["s05_run_dh1_mix_msun"]
    worst = 0.0
    for r in rows:
        nuc, mix = r["s05_run_dh1_nuc_msun"]-n0, r["s05_run_dh1_mix_msun"]-m0
        if abs(nuc) > 1e-9:
            worst = max(worst, abs((r["s05_h1_central_msun"]-h0)-(nuc+mix))/abs(nuc))
    return {"limits": {"energy": lim["energy"], "central_h1": lim["central_h1"]},
            "max_rel_energy_error": e, "energy_pass": e <= 1e-3,
            "worst_h1_residual_over_nuclear": worst, "central_h1_pass": worst <= 1e-3}


def planned_mass(t, plan):
    """Mass delivered by time t: burst first in each period."""
    period, on = plan["period_yr"], plan["burst_duration_yr"]
    k, phase = divmod(t, period)
    b = k*on+min(phase, on)
    return plan["burst_mdot_msun_yr"]*b+plan["quiet_mdot_msun_yr"]*(t-b)


def trial(rows, plan):
    last, m, b = rows[-1], marks(rows), bookkeeping(rows)
    diff = last["star_mass"]-rows[0]["star_mass"]-(planned_mass(last["star_age"], plan)
                                                   - planned_mass(rows[0]["star_age"], plan))
    checks = {"reaches": last["star_mass"] >= plan["stop_mass_msun"],
              "past_onset": m["share_0.9"] is not None and m["fuel_1e-3"] is not None,
              "energy": b["energy_pass"], "central_h1": b["central_h1_pass"],
              "delivered_mass": abs(diff) <= 1e-6}
    return {"checks": checks, "pass": all(checks.values()), "final_mass_msun": last["star_mass"],
            "final_age_yr": last["star_age"], "retries": last["num_retries"], "marks": m,
            "max_rel_energy_error": b["max_rel_energy_error"], "delivered_minus_planned_msun": diff}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("marks"); s.add_argument("run", type=Path)
    s = sub.add_parser("converge"); s.add_argument("runs", type=Path, nargs=3, metavar=("BASE", "MESH", "DT"))
    s = sub.add_parser("op03"); s.add_argument("case", choices=list(REF["cases"])); s.add_argument("run", type=Path)
    s.add_argument("--reserved", action="store_true")
    s = sub.add_parser("sensitivity"); s.add_argument("base", type=Path)
    s.add_argument("runs", type=Path, nargs=2, metavar=("ENTROPY", "DEUT"))
    s = sub.add_parser("trial"); s.add_argument("plan", type=Path); s.add_argument("run", type=Path)
    a = ap.parse_args()
    load = lambda p: read_history(p/"LOGS"/"history.data")
    if a.cmd == "trial":
        p = a.run/"LOGS"/"history.data"
        out = trial(read_history(p if p.exists() else a.run/"history.data"),
                    json.loads(a.plan.read_text(encoding="utf-8")))
    elif a.cmd == "sensitivity":
        rows = {p.name: load(p) for p in a.runs}
        out = sensitivity(marks(load(a.base)), {n: marks(r) for n, r in rows.items()},
                          {n: r[-1]["star_mass"] for n, r in rows.items()}, 0.20, 100.0)
    elif a.cmd == "marks":
        rows = load(a.run); out = {"marks": marks(rows), "bookkeeping": bookkeeping(rows)}
    elif a.cmd == "converge":
        out = converge(*(marks(load(p)) for p in a.runs))
    else:
        out = op03(load(a.run), a.case, a.reserved)
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
