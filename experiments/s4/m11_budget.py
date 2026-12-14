"""S4-04: outcome-blind M11 budget comparison.

Archived defect: the case ID carried the late treatment and score ties were
broken by ID, so with 27 nested cases tied at 0.0 for 15 slots the tie order
set the yield (3 to 12 cores).

Revision:
1. Each case gets an opaque ID made from its early fields and a serial number.
   The late treatment and endpoint move to a separate outcome table.
2. Ranking reads only the early table. Outcomes are joined after selection
   and never enter a sort key; there is no secondary key at all.
3. Where a tie crosses the budget cutoff, no single selection is reported:
   the yield is given as bounds and as the exact hypergeometric distribution
   under a uniform choice of the tied cases (each case is its own outcome, so
   two selections cannot compete for one outcome).
"""
import argparse
import hashlib
import json
import math
from collections import Counter
from fractions import Fraction
from pathlib import Path

from experiments.m11.compare import JEANS_THRESHOLD, _real_finite

METHODS = ("nested", "spherical")
ARCHIVE = Path(__file__).resolve().parents[1] / "m11" / "paired-results.json"
QUALIFIED = "qualified_core"


def _early_fields(record):
    """The early, outcome-free inputs of one case, as stored by the archive."""
    nested = record["early_nested"]
    sphere = record["early_spherical"]
    return {
        "variant": record["variant"],
        "geometry_case": record["geometry_case"],
        "aperture_mass_msun": sphere.get("aperture_mass_msun"),
        "aperture_radius_pc": sphere.get("aperture_radius_pc"),
        "nested_pass": nested.get("pass"),
        "nested_score": _real_finite(nested.get("score")),
        "spherical_jeans_mass_ratio": _real_finite(sphere.get("jeans_mass_ratio")),
        "early_shared_gate": record.get("early_shared_gate"),
    }


def split(records):
    """Return (early table, outcome table), joined only by an opaque ID.

    The ID is a hash of the case's early fields and a serial number counting
    cases with identical early fields. Neither table's row order is used.
    """
    early, outcome = [], {}
    serial = Counter()
    for record in records:
        fields = _early_fields(record)
        key = json.dumps(fields, sort_keys=True)
        serial[key] += 1
        ident = "c" + hashlib.sha256(f"{key}#{serial[key]}".encode()).hexdigest()[:12]
        if ident in outcome:
            raise ValueError("opaque ID collision")
        early.append({"id": ident, **fields})
        outcome[ident] = {"endpoint": record["outcome"]["status"],
                          "archived_id": record["id"], "group": record["group"],
                          "late_inputs": record.get("later_parcel_inputs")}
    return early, outcome


def _score(row, method):
    return row["nested_score"] if method == "nested" else row["spherical_jeans_mass_ratio"]


def _fixed_pick(row, method):
    if method == "nested":
        return row["nested_pass"]
    ratio = row["spherical_jeans_mass_ratio"]
    return None if ratio is None else ratio >= JEANS_THRESHOLD


def common_support(early):
    return [r for r in early if all(_fixed_pick(r, m) is not None for m in METHODS)]


def fixed_threshold(early, outcome):
    """Fixed-threshold selections; deterministic, so exact sets are reported."""
    rows = common_support(early)
    picks = {m: {r["id"] for r in rows if _fixed_pick(r, m)} for m in METHODS}
    cores = {r["id"] for r in rows if outcome[r["id"]]["endpoint"] == QUALIFIED}
    result = {m: {"selected": len(picks[m]), "qualified_cores": len(picks[m] & cores)}
              for m in METHODS}
    a, b = picks["nested"] & cores, picks["spherical"] & cores
    result["overlap_qualified_cores"] = {"both": len(a & b), "nested_only": len(a - b),
                                         "spherical_only": len(b - a), "union": len(a | b)}
    result["qualified_cores_in_support"] = len(cores)
    return result, picks


def hypergeometric(population, successes, draws):
    """Exact P(k successes) for a uniform draw without replacement."""
    total = math.comb(population, draws)
    return {k: Fraction(math.comb(successes, k) * math.comb(population - successes, draws - k), total)
            for k in range(max(0, draws - (population - successes)), min(draws, successes) + 1)}


def budget_selection(early, method, budget):
    """Top-`budget` by the method's early score, with no tie-break key.

    Returns (fixed IDs above the cutoff, tied IDs at the cutoff, free slots).
    When the tie does not cross the cutoff, tied is empty.
    """
    scored = [(_score(r, method), r["id"]) for r in early]
    if any(s is None for s, _ in scored):
        raise ValueError(f"{method}: an early score is missing")
    if budget <= 0:
        return set(), set(), 0
    if budget >= len(scored):
        return {i for _, i in scored}, set(), 0
    values = sorted((s for s, _ in scored), reverse=True)
    cutoff = values[budget - 1]
    fixed = {i for s, i in scored if s > cutoff}
    tied = {i for s, i in scored if s == cutoff}
    free = budget - len(fixed)
    if free == len(tied):
        return fixed | tied, set(), 0
    return fixed, tied, free


def yield_summary(fixed, tied, free, outcome):
    """Core yield over tie choices: bounds and the exact distribution."""
    fixed_cores = sum(outcome[i]["endpoint"] == QUALIFIED for i in fixed)
    tied_cores = sum(outcome[i]["endpoint"] == QUALIFIED for i in tied)
    if not tied:
        return {"selected_fixed": len(fixed), "tied_at_cutoff": 0, "free_slots": 0,
                "qualified_cores_bounds": [fixed_cores, fixed_cores],
                "distribution": {str(fixed_cores): "1"}}
    dist = hypergeometric(len(tied), tied_cores, free)
    return {"selected_fixed": len(fixed), "tied_at_cutoff": len(tied), "free_slots": free,
            "qualified_cores_bounds": [fixed_cores + min(dist), fixed_cores + max(dist)],
            "distribution": {str(fixed_cores + k): str(p) for k, p in sorted(dist.items())},
            "mean": str(fixed_cores + sum(k * p for k, p in dist.items())),
            "single_rank_reported": False}


def equal_budget(early, outcome):
    """Same budget for both methods: the spherical fixed-threshold count."""
    rows = common_support(early)
    _, picks = fixed_threshold(early, outcome)
    budget = len(picks["spherical"])
    out = {"budget": budget, "budget_origin": "spherical M/M_J >= 1 selection count",
           "methods": {}}
    dists = {}
    for m in METHODS:
        fixed, tied, free = budget_selection(rows, m, budget)
        out["methods"][m] = yield_summary(fixed, tied, free, outcome)
        dists[m] = {int(k): Fraction(v) for k, v in out["methods"][m]["distribution"].items()}
    # Independent tie choices per method: net-yield distribution and bounds.
    net = Counter()
    for a, pa in dists["nested"].items():
        for b, pb in dists["spherical"].items():
            net[a - b] += pa * pb
    out["net_cores_nested_minus_spherical"] = {
        "bounds": [min(net), max(net)],
        "distribution": {str(k): str(v) for k, v in sorted(net.items())}}
    return out


def report(records):
    early, outcome = split(records)
    variants = sorted({r["variant"] for r in early})
    by_variant = {}
    for v in variants:
        rows = [r for r in early if r["variant"] == v]
        fixed, _ = fixed_threshold(rows, outcome)
        by_variant[v] = {"fixed_thresholds": fixed, "equal_budget": equal_budget(rows, outcome)}
    return {
        "scope": "Revised M11 budget comparison (S4-04) on the archived case records.",
        "ranking": "early fields only; outcomes joined after selection; no secondary tie key",
        "ties": ("bounds and the exact hypergeometric distribution under a uniform choice of "
                 "tied cases; no single rank is reported when a tie crosses the cutoff"),
        "nominal": by_variant["nominal"], "by_variant": by_variant,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, default=ARCHIVE)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    data = json.loads(a.archive.read_text())
    result = report(data["case_records"])
    result["input_sha256"] = hashlib.sha256(a.archive.read_bytes()).hexdigest()
    with a.out.open("x", encoding="utf-8") as h:
        h.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
