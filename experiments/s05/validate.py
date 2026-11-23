"""Fail-closed contract for normalized *reported* S05 stellar-run outputs.

Run `python -m experiments.s05.validate normalized.json`. A passing payload
is internally consistent, not authenticated and not an ignition verdict.
Thermal and composition rates are net local mass-averaged shell quantities.
Evidence from a synthetic fixture is never promoted to reported engine output.

Snapshots, interval budgets and fixed Lagrangian region interfaces use years
and baryonic (not gravitational) solar masses; rates are signed. Power terms
in physical luminosity units satisfy L_intrinsic = nuclear_net + gravothermal
+ other_internal; L_shock is *not* in that identity. "Other internal" must be
described by provenance, including any deposited accretion heat and losses;
a thermalized part of the shock is not the escaping shock luminosity.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

MSUN_G = 1.98847e33
LSUN_ERG_S = 3.828e33
MASS_RTOL = 1e-6
FRACTION_ATOL = 1e-6
POWER_RTOL = 0.02
POWER_ATOL_LSUN = 1e-8
BUDGET_RTOL = 0.01
BUDGET_ATOL_MSUN = 1e-10  # accreted-mass budget only
# Central H-1 budget floor relative to the central H-1 mass being differenced.
# A fixed floor would exceed the whole pre-ignition burning budget; this one
# only absorbs rounding of full-precision exported profiles.
H1_BUDGET_ATOL_REL = 1e-12
# Rate extrema must bracket the mean and endpoints up to rounding of the
# rates themselves; an absolute slack would swamp pre-ignition burning rates.
RATE_RTOL = 1e-9
ID_HASHES = ("engine_sha256", "model_sha256", "config_sha256",
             "rate_data_sha256", "mesh_controls_sha256", "native_output_sha256")
PROVENANCE_TEXT = ("run_id", "engine_name", "engine_version", "engine_revision",
                   "network", "rates", "mesh_controls", "boundary_conditions",
                   "initial_model", "output_extraction", "power_definitions",
                   "h1_budget_method")
POWERS = ("L_intrinsic_lsun", "L_shock_lsun", "L_gravothermal_lsun",
          "L_nuclear_net_lsun", "L_other_internal_lsun")


class Invalid(ValueError):
    """Contract violation; no partial run evidence is returned."""


def check(condition, where, why):
    if not condition:
        raise Invalid(f"{where}: {why}")


def mapping(value, where):
    check(isinstance(value, dict), where, "expected object")
    return value


def sequence(value, where, nmin=1):
    check(isinstance(value, list) and len(value) >= nmin, where,
          f"expected list with at least {nmin} entries")
    return value


def number(obj, key, where, lo=None, strict=False):
    value = obj.get(key)
    try:
        finite = not isinstance(value, bool) and isinstance(value, (float, int)) and math.isfinite(value)
    except OverflowError:
        finite = False
    path = f"{where}.{key}"
    check(finite, path, "expected finite number")
    if lo is not None:
        check((value > lo) if strict else (value >= lo), path,
              f"expected {'>' if strict else '≥'} {lo}")
    return float(value)


def close_with_terms(residual, scale, rtol, atol, where):
    check(math.isfinite(residual) and math.isfinite(scale)
          and abs(residual) <= atol + rtol * scale, where,
          f"unclosed residual {residual:.6g}; allowed {atol + rtol*scale:.6g}")


def state(obj, where):
    obj = mapping(obj, where)
    return (number(obj, "time_yr", where, 0),
            number(obj, "mass_msun", where, 0, True))


def _validate(payload):
    p = mapping(payload, "run")
    check(type(p.get("schema_version")) is int and p["schema_version"] == 1,
          "schema_version", "expected integer 1")
    kind = p.get("artifact_kind")
    check(kind in ("engine_output", "synthetic_fixture"), "artifact_kind",
          "expected engine_output or synthetic_fixture")
    prov = mapping(p.get("provenance"), "provenance")
    for field in PROVENANCE_TEXT:
        val = prov.get(field)
        check(isinstance(val, str) and val.strip().lower() not in {
            "", "unknown", "none", "n/a", "unavailable", "placeholder", "tbd", "na",
        }, f"provenance.{field}", "required, useful nonempty identity or definition")
    for field in ID_HASHES:
        val = prov.get(field)
        check(isinstance(val, str) and re.fullmatch(r"[0-9a-f]{64}", val)
              and val != "0" * 64, f"provenance.{field}",
              "expected a nonzero lowercase SHA-256 digest")
    start, end = (state(p.get(which), which) for which in ("initial", "final"))
    cm = number(p, "central_region_mass_msun", "run", 0, True)
    check(cm < min(start[1], end[1]), "central_region_mass_msun",
          "fixed central mass must be interior to the star")
    max_gap = number(p, "maximum_snapshot_gap_yr", "run", 0, True)
    snaps = sequence(p.get("snapshots"), "snapshots", 3)
    ints = sequence(p.get("intervals"), "intervals", 2)
    check(len(ints) == len(snaps)-1, "intervals", "must cover every adjacent snapshot once")
    states = []
    for i, s in enumerate(snaps):
        w = f"snapshots[{i}]"
        t, m = state(s, w)
        if states:
            dt = t - states[-1]["t"]
            check(0 < dt <= max_gap, w, "time must strictly increase within declared cadence")
            check(m >= states[-1]["m"], w, "mass must be nondecreasing (accretion-only contract)")
        check(cm < m, w, "fixed central mass is not interior")
        mdot = number(s, "mdot_msun_yr", w, 0)
        r = number(s, "radius_rsun", w, 0, True)
        li, lsh, lg, ln, lo = [number(s, k, w, 0 if k in POWERS[:2] else None)
                              for k in POWERS]
        close_with_terms(li-lg-ln-lo, max(abs(li), abs(lg)+abs(ln)+abs(lo)),
                         POWER_RTOL, POWER_ATOL_LSUN, w+".intrinsic_power")
        profile = sequence(s.get("profile"), w+".profile", 3)
        old_m = old_r = 0.0
        hydrogen, net_dh = [], []
        nucl_erg_s_scaled = 0.0
        matched_boundary = False
        for j, shell in enumerate(profile):
            sw = f"{w}.profile[{j}]"
            shell = mapping(shell, sw)
            sm = number(shell, "m_outer_msun", sw, old_m, True)
            sr = number(shell, "radius_outer_rsun", sw, old_r, True)
            number(shell, "rho_g_cm3", sw, 0, True)
            number(shell, "temperature_K", sw, 0, True)
            x = mapping(shell.get("mass_fractions"), sw+".mass_fractions")
            check("h1" in x and len(x) >= 2 and all(isinstance(n, str) and
                  re.fullmatch(r"[a-z]{1,2}[1-9][0-9]*", n) for n in x), sw,
                  "expected canonical isotope labels (e.g. h1, he4) including h1")
            x = {k: number(x, k, sw+".mass_fractions", 0) for k in x}
            check(max(x.values()) <= 1 and abs(sum(x.values())-1) <= FRACTION_ATOL,
                  sw+".mass_fractions", "fractions outside [0,1] or do not sum to 1")
            dx = number(shell, "dx_h1_dt_nuclear_per_yr", sw)
            eps = number(shell, "epsilon_nuclear_net_erg_g_s", sw)
            dm = sm-old_m
            nucl_erg_s_scaled += eps*dm
            # Boundary exact at JSON precision; do not interpolate cell chemistry.
            if sm <= cm:
                hydrogen.append(dm*x["h1"])
                net_dh.append(dm*dx)
                if sm == cm:
                    matched_boundary = True
            old_m, old_r = sm, sr
        check(matched_boundary, w+".profile", "must have shell edge exactly at fixed central mass")
        check(math.isclose(old_m, m, rel_tol=MASS_RTOL), w+".profile",
              "outermost mass does not match snapshot mass")
        check(math.isclose(old_r, r, rel_tol=MASS_RTOL), w+".profile",
              "outermost radius does not match stellar (not shock/photosphere) radius")
        pnl = nucl_erg_s_scaled * (MSUN_G / LSUN_ERG_S)
        close_with_terms(pnl-ln, max(abs(pnl),abs(ln)), POWER_RTOL,
                         POWER_ATOL_LSUN, w+".profile_nuclear_power")
        hydrogen, net_dh = math.fsum(hydrogen), math.fsum(net_dh)
        check(math.isfinite(hydrogen) and math.isfinite(net_dh), w, "nonfinite central integrals")
        states.append(dict(t=t, m=m, mdot=mdot, h=hydrogen, dh=net_dh))
    for name, endpoint, ob in (("initial", start, states[0]), ("final", end, states[-1])):
        check(endpoint[0] == ob["t"] and math.isclose(endpoint[1], ob["m"],
              rel_tol=MASS_RTOL), name, "endpoint does not match snapshot age and mass")

    budgets = []
    for i, (interval, a, b) in enumerate(zip(ints, states, states[1:])):
        w = f"intervals[{i}]"
        d = mapping(interval, w)
        times = [number(d, k, w, 0) for k in ("start_time_yr", "end_time_yr")]
        check(times == [a["t"], b["t"]], w, "must join the exact adjacent snapshot ages")
        dm = number(d, "accreted_mass_msun", w, 0)
        dw = b["m"] - a["m"]
        close_with_terms(dw-dm, max(dw,dm), BUDGET_RTOL, BUDGET_ATOL_MSUN, w+".mass_budget")
        nuclear = number(d, "central_h1_nuclear_change_msun", w)
        transport = number(d, "central_h1_transport_change_msun", w)
        observed = b["h"] - a["h"]
        close_with_terms(observed-nuclear-transport,
                         max(abs(observed), abs(nuclear)+abs(transport)), BUDGET_RTOL,
                         H1_BUDGET_ATOL_REL*max(a["h"], b["h"]), w+".central_h1_budget")
        # Stage S05 may use time-varying rates. Demand independently exported
        # step extrema; endpoint trapezoids would silently assume an interpolation.
        dt = b["t"] - a["t"]
        for prefix, observed_rate, endpoints, minlim in (
            ("mdot_msun_yr", dm/dt, (a["mdot"], b["mdot"]), 0),
            ("central_h1_nuclear_rate_msun_yr", nuclear/dt, (a["dh"], b["dh"]), None),
        ):
            rate_min = number(d, prefix+"_min", w, minlim)
            rate_max = number(d, prefix+"_max", w, rate_min)
            for val in (observed_rate, *endpoints):
                slack = RATE_RTOL*max(abs(rate_min), abs(rate_max), abs(val))
                check(math.isfinite(val) and rate_min-slack <= val <= rate_max+slack, w,
                      f"{prefix} interval extrema do not bracket integral mean and endpoints")
        budgets.append(dict(start_time_yr=a["t"], end_time_yr=b["t"],
                            mean_nuclear_h1_destruction_msun_per_yr=-nuclear/dt,
                            central_h1_nuclear_change_msun=nuclear,
                            central_h1_transport_change_msun=transport,
                            accreted_mass_msun=dm))
    return {"artifact_kind": kind, "pass": True,
            "status": "synthetic_fixture_contract_pass" if kind == "synthetic_fixture"
                      else "reported_engine_output_contract_pass",
            "authenticity_verified": False, "ignition_assessed": False,
            "snapshot_count": len(states), "interval_count": len(budgets),
            "maximum_observed_gap_yr": max(b["t"]-a["t"] for a,b in zip(states,states[1:])),
            "central_region_mass_msun": cm,
            "central_snapshots": [
                dict(time_yr=s["t"], central_h1_msun=s["h"],
                     nuclear_h1_destruction_msun_per_yr=-s["dh"]) for s in states
            ],
            "central_intervals": budgets}


def validate(payload):
    """Check internally coherent reported data; never certify origin or ignition."""
    try:
        return _validate(payload)
    except (Invalid, OverflowError, ArithmeticError) as exc:
        return {"pass": False, "status": "unqualified", "authenticity_verified": False,
                "ignition_assessed": False, "errors": [str(exc)]}


def _no_dupes(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise Invalid(f"JSON contains duplicated key: {k}")
        result[k] = v
    return result


# Unreadable, malformed, duplicated-key or pathologically nested input.
LOAD_ERRORS = (OSError, ValueError, UnicodeError, RecursionError)


def load_json(path):
    """Strict UTF-8 JSON read shared by the validate and receipt commands."""
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_no_dupes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        result = validate(load_json(args.input))
    except LOAD_ERRORS as exc:
        result = {"pass": False, "status": "unqualified", "errors": [str(exc)]}
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
