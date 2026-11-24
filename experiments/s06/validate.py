"""S06 schema version 2: the S05 contract plus an explicit unavailable shock
power (FND-02) and independent energy and mixing evidence (FND-03).

Version 1 stays as it is. A version 2 payload is checked for its additions here
and then, as a version 1 payload, by `experiments.s05.validate`. A pass is not
authenticated and is not an ignition verdict.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path

from experiments.s05 import validate as v1

H1_RTOL = 1e-3          # plan.json bookkeeping_checks.central_h1
H1_FLOOR_MSUN = 1e-9
ENERGY_LIMIT = 1e-3     # plan.json bookkeeping_checks.energy
SHOCK_STATES = ("unavailable_no_shock_model", "modelled")


def _check(cond, where, why):
    if not cond:
        raise v1.Invalid(f"{where}: {why}")


def to_v1(payload):
    """The same payload as version 1 expects. Drops nothing version 1 reads."""
    p = copy.deepcopy(payload)
    p["schema_version"] = 1
    for s in p["snapshots"]:
        if s["L_shock_lsun"] is None:
            s["L_shock_lsun"] = 0.0
    return p


def _validate(payload):
    p = v1.mapping(payload, "run")
    _check(type(p.get("schema_version")) is int and p["schema_version"] == 2,
           "schema_version", "expected integer 2")
    max_energy = 0.0
    for i, s in enumerate(v1.sequence(p.get("snapshots"), "snapshots", 3)):
        w = f"snapshots[{i}]"
        s = v1.mapping(s, w)
        status = s.get("L_shock_status")
        _check(status in SHOCK_STATES, w+".L_shock_status",
               f"expected one of {SHOCK_STATES}")
        if status == "modelled":
            v1.number(s, "L_shock_lsun", w, 0)
        else:
            _check(s.get("L_shock_lsun", 0) is None, w+".L_shock_lsun",
                   "an unavailable shock power must be null, not a number")
        e = v1.number(s, "max_rel_energy_error", w, 0)
        max_energy = max(max_energy, e)
        v1.number(s, "run_energy_error_erg", w)
        v1.number(s, "run_h1_nuclear_msun", w)
        v1.number(s, "run_h1_mixing_msun", w)
    for i, d in enumerate(v1.sequence(p.get("intervals"), "intervals", 2)):
        w = f"intervals[{i}]"
        d = v1.mapping(d, w)
        nuc = v1.number(d, "central_h1_nuclear_change_msun", w)
        tr = v1.number(d, "central_h1_transport_change_msun", w)
        mix = v1.number(d, "central_h1_mixing_change_msun", w)
        if abs(nuc) > H1_FLOOR_MSUN:
            _check(abs(tr-mix) <= H1_RTOL*abs(nuc), w+".central_h1_mixing",
                   f"transport and MESA's mixing term differ by {tr-mix:.3e} Msun")
    _check(max_energy <= ENERGY_LIMIT, "max_rel_energy_error",
           f"{max_energy:.3e} exceeds {ENERGY_LIMIT:g}")
    out = v1._validate(to_v1(p))
    out["schema_version"] = 2
    out["status"] = out["status"].replace("contract_pass", "v2_contract_pass")
    out["max_rel_energy_error"] = max_energy
    return out


def validate(payload):
    try:
        return _validate(payload)
    except (v1.Invalid, OverflowError, ArithmeticError, KeyError) as exc:
        return {"pass": False, "status": "unqualified", "authenticity_verified": False,
                "ignition_assessed": False, "errors": [str(exc)]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    a = ap.parse_args()
    try:
        result = validate(v1.load_json(a.input))
    except v1.LOAD_ERRORS as exc:
        result = {"pass": False, "status": "unqualified", "errors": [str(exc)]}
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
