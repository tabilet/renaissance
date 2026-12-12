#!/usr/bin/env python3
"""S08: a rough, read-only estimate of how deep the failing zones sat. Standard library only.

  python3 -m experiments.s08.grey RUN_DIR [--model 4400] [--zones 73 100]

Peter asked for it (Claude Duet, 2026-12-12, "Write the check") after amendment 5's A2 stopped.
It is not A2 and not any plan's gate: it passes or fails nothing and starts nothing.

The saved profiles have no optical depth or opacity column, so this uses the grey Eddington
relation T^4 = (3/4) Teff^4 (tau + 2/3), the relation MESA's default 'T_tau' atmosphere uses
with tau_base 2/3 (checked in depth.py's source facts). Solved for tau at a zone's centre
temperature it gives a rough depth; solved for T at tau = 200/3 (amendment 5's tau_factor 100)
it gives the temperature the deeper boundary would sit at, under the same relation. Below the
photosphere, in convective or partly ionized layers, the real depth can differ a lot, so the
numbers are a guide only. The zone numbers belong to the profile read (zone 1 at the surface).
"""
import argparse
import json
import math
from fractions import Fraction
from pathlib import Path

from experiments.s08 import reader
from experiments.s08.depth import parse_profile, profiles_index

TAU_BASE = Fraction(2, 3)
TAU_TARGET = TAU_BASE*100


def grey_tau(T, teff):
    """Grey Eddington optical depth at temperature T for effective temperature teff."""
    return 4/3*(T/teff)**4 - float(TAU_BASE)


def grey_T(tau, teff):
    """Grey Eddington temperature at optical depth tau."""
    return teff*(0.75*(float(tau) + float(TAU_BASE)))**0.25


def estimate(profile_rows, teff, zones, star_mass=None):
    """Per zone: centre T, grey tau and whether it lies above (outside) the tau = 200/3 depth;
    and the outermost zone whose centre is at least as hot as that depth's grey temperature."""
    if not (isinstance(teff, (int, float)) and math.isfinite(teff) and teff > 0):
        raise ValueError("Teff must be a positive finite number")
    t_target = grey_T(TAU_TARGET, teff)
    by_zone = {int(r["zone"]) if "zone" in r else i+1: r for i, r in enumerate(profile_rows)}
    out = {"teff_K": teff, "tau_target": f"{TAU_TARGET.numerator}/{TAU_TARGET.denominator}",
           "T_at_tau_target_K": t_target, "zones": {}}
    m_star = star_mass if star_mass is not None else (profile_rows[0].get("mass") if profile_rows else None)
    for z in zones:
        r = by_zone.get(z)
        if r is None or "logT" not in r:
            out["zones"][str(z)] = {"status": "zone or logT missing in the profile"}
            continue
        T = 10**r["logT"]
        tau = grey_tau(T, teff)
        e = {"logT": r["logT"], "T_K": T, "grey_tau": tau,
             "above_tau_target": tau < float(TAU_TARGET)}
        if m_star is not None and "mass" in r:
            e["exterior_mass_msun"] = m_star - r["mass"]
        out["zones"][str(z)] = e
    first = next((k for k in sorted(by_zone) if "logT" in by_zone[k] and 10**by_zone[k]["logT"] >= t_target), None)
    if first is None:
        out["first_zone_at_or_above_T_target"] = None
    else:
        r = by_zone[first]
        out["first_zone_at_or_above_T_target"] = {"zone": first, "logT": r["logT"],
            **({"exterior_mass_msun": m_star - r["mass"]} if m_star is not None and "mass" in r else {})}
    return out


def run(run_dir, model, zones):
    run_dir = Path(run_dir)
    idx = profiles_index(run_dir/"LOGS")
    if model not in idx or not idx[model].is_file():
        return {"model": model, "status": f"no saved profile for model {model}",
                "profiles_near": sorted(m for m in idx if abs(m-model) <= 1000)}
    head, rows = parse_profile(idx[model])
    hist = {int(r["model_number"]): r for r in reader.read_history(run_dir/"LOGS"/"history.data")}
    h = hist.get(model, {})
    teff_head = float(head["Teff"]) if "Teff" in head else None
    teff_hist = 10**h["log_Teff"] if "log_Teff" in h else None
    teff = teff_head if teff_head is not None else teff_hist
    out = {"what": "grey Eddington estimate only; not A2 and not a gate", "model": model,
           "profile": idx[model].name, "teff_profile_header_K": teff_head,
           "teff_history_K": teff_hist, "surface_zone_logT": rows[0].get("logT") if rows else None,
           "star_mass_msun": h.get("star_mass")}
    if teff is None:
        out["status"] = "no Teff in the profile header or the history row"
        return out
    out.update(estimate(rows, teff, zones, star_mass=h.get("star_mass")))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run")
    p.add_argument("--model", type=int, default=4400)
    p.add_argument("--zones", type=int, nargs="+", default=[73, 100])
    a = p.parse_args(argv)
    print(json.dumps(run(a.run, a.model, a.zones), indent=1))


if __name__ == "__main__":
    main()
