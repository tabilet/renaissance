"""Paired M11 comparison on common synthetic material and endpoint labels.

This tests recovery of a modeled cold/dense/self-bound endpoint in a
constructed catalog. Neither early predictor is used as the late label.
Counts are fixture outcomes and are not a prediction of stars or abundance.
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

JEANS_THRESHOLD = 1.
STATUS = {"qualified_core", "no_core", "indeterminate"}
METHODS = ("nested", "spherical")


def _json_value(value):
    if hasattr(value, "tolist"):
        return value.tolist()
    raise TypeError(f"unsupported result value {type(value).__name__}")


def _real_finite(value):
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    return numeric if math.isfinite(numeric) else None


def _normalize(rows):
    """Make both predictions explicit with tri-state availability."""
    seen_ids = set()
    seen_pairs = set()
    table = []
    for row in rows:
        labels = [row[k] for k in ("id", "group", "variant")]
        # Reject null or non-label values before str() turns null into "None".
        if not all(type(v) is int or isinstance(v, str) and v for v in labels):
            raise ValueError("case id, group and variant must be nonempty strings or integers")
        ident, group, variant = map(str, labels)
        if ident in seen_ids or (group, variant) in seen_pairs:
            raise ValueError("case IDs and material-group/variant pairs must be unique")
        seen_ids.add(ident)
        seen_pairs.add((group, variant))
        nest = row["early_nested"]
        sphere = row["early_spherical"]
        outcome = row["outcome"]
        status = outcome["status"]
        if status not in STATUS:
            raise ValueError(f"unknown endpoint status: {status!r}")
        raw = nest["pass"]
        if raw is not None and not isinstance(raw, bool):
            raise ValueError("nested pass must be a JSON boolean or null")
        score = _real_finite(nest.get("score"))
        ratio = _real_finite(sphere.get("jeans_mass_ratio"))
        if ratio is not None and ratio < 0.:
            raise ValueError("spherical M/M_J cannot be negative")
        predicted = {"nested": raw, "spherical": ratio >= JEANS_THRESHOLD if ratio is not None else None}
        common = all(predicted[m] is not None for m in METHODS)
        table.append({
            **row, "id": ident, "group": group, "variant": variant, "endpoint": status,
            "preferential_scores": {"nested": score, "spherical": ratio},
            "early_selected": predicted, "common_predictor_support": common,
        })
    if not table:
        raise ValueError("at least one material case required")
    return sorted(table, key=lambda r: (r["variant"] != "nominal", r["variant"], r["group"], r["id"]))


def _confusion(rows, picks):
    cohorts = {"tp": [], "fp": [], "tn": [], "fn": [], "selected_indeterminate": [],
               "unselected_indeterminate": []}
    for r in rows:
        ident = r["id"]
        selected = ident in picks
        outcome = r["endpoint"]
        if outcome == "indeterminate":
            key = "selected_indeterminate" if selected else "unselected_indeterminate"
        elif outcome == "qualified_core":
            key = "tp" if selected else "fn"
        else:
            key = "fp" if selected else "tn"
        cohorts[key].append(ident)
    counts = {k: len(v) for k, v in cohorts.items()}
    tp, fp, fn = (counts[k] for k in ("tp", "fp", "fn"))
    return {
        **counts, "selected_total_including_indeterminate": len(picks),
        "precision_among_known_outcomes": tp / (tp + fp) if tp + fp else None,
        "recall_among_known_outcomes": tp / (tp + fn) if tp + fn else None,
        "f1_among_known_outcomes": 2*tp / (2*tp + fp + fn) if 2*tp + fp + fn else None,
        "case_ids": cohorts,
    }


def _paired_sets(rows, nested, spherical):
    overlap = {}
    for status in ("qualified_core", "no_core", "indeterminate"):
        ids = {r["id"] for r in rows if r["endpoint"] == status}
        overlap[status] = {
            "both": sorted(ids & nested & spherical), "nested_only": sorted(ids & (nested - spherical)),
            "spherical_only": sorted(ids & (spherical - nested)),
            "neither": sorted(ids - (nested | spherical)),
        }
    positives = overlap["qualified_core"]
    return {"by_independent_endpoint": overlap,
            "net_additional_selected_qualified_cores_nested_minus_spherical": (
                len(positives["nested_only"]) - len(positives["spherical_only"]))}


def _ranked_picks(rows, method, budget):
    scored = [(r["preferential_scores"][method], r["id"], r["endpoint"]) for r in rows]
    if any(value is None for value, _, _ in scored):
        return None
    ordered = sorted(scored, key=lambda x: (-x[0], x[1]))
    picks = {ident for _, ident, _ in ordered[:budget]}
    at_cutoff = {}
    if 0 < budget < len(ordered):
        cutoff = ordered[budget - 1][0]
        fixed = [x for x in ordered if x[0] > cutoff]
        tied = [x for x in ordered if x[0] == cutoff]
        free = budget - len(fixed)
        if free < len(tied):
            fixed_tp = sum(status == "qualified_core" for _, _, status in fixed)
            possible_tp = sum(status == "qualified_core" for _, _, status in tied)
            # Does not assign indeterminate cases a positive label.
            at_cutoff = {
                "cutoff_score": cutoff, "tied_cases": len(tied), "available_slots": free,
                "qualified_cores_bound_over_tie_breaks_only": [
                    fixed_tp + max(0, free - (len(tied) - possible_tp)),
                    fixed_tp + min(free, possible_tp),
                ],
            }
    return picks, at_cutoff


def _shared_gate(rows):
    """Optional early feasibility screen applied identically to both methods."""
    gated = [r for r in rows if isinstance(r.get("early_shared_gate"), bool)]
    if not gated:
        return {"unavailable": "no common early-gate assessments supplied"}
    picks = {m: {r["id"] for r in gated if r["early_shared_gate"] and r["early_selected"][m]}
             for m in METHODS}
    return {"gate": "Require common predeclared early cooling/residence check for either selection.",
            "known_gate_cases": len(gated),
            "excluded_unknown_gate": sorted(r["id"] for r in rows
                                            if not isinstance(r.get("early_shared_gate"), bool)),
            "passes_gate": sum(r["early_shared_gate"] for r in gated),
            "methods": {m: _confusion(gated, picks[m]) for m in METHODS},
            "paired": _paired_sets(gated, picks["nested"], picks["spherical"])}


def _summarize(rows):
    common = [r for r in rows if r["common_predictor_support"]]
    unavailable = [r for r in rows if not r["common_predictor_support"]]
    picks = {m: {r["id"] for r in common if r["early_selected"][m]} for m in METHODS}
    nominal = {m: _confusion(common, picks[m]) for m in METHODS}
    paired = _paired_sets(common, picks["nested"], picks["spherical"])
    # A fixed early spherical threshold supplies a budget, never an endpoint.
    # Existing independent unknowns are kept in ranked candidate pools.
    budget = len(picks["spherical"])
    ranks = {m: _ranked_picks(common, m, budget) for m in METHODS}
    if all(x is not None for x in ranks.values()):
        fair = {
            "candidate_budget": budget,
            "budget_origin": "number selected with early spherical M_sphere/M_J >= 1",
            "ranking": ("Both rank the same candidates, independent of late labels. "
                        "Top-K may include early negatives; ties use case ID and retain yield bounds."),
            "methods": {m: {**_confusion(common, ranks[m][0]), "cutoff_tie": ranks[m][1]}
                        for m in METHODS},
            "paired": _paired_sets(common, ranks["nested"][0], ranks["spherical"][0]),
        }
    else:
        fair = {"candidate_budget": budget, "unavailable": "early rank score missing"}
    return {"n_material_cases": len(rows), "common_predictor_support": len(common),
            "excluded_missing_common_support": [
                {"case": r["id"], "unavailable_methods": [m for m in METHODS if r["early_selected"][m] is None],
                 "endpoint": r["endpoint"]} for r in unavailable],
            "n_known_outcomes_in_common_support": sum(r["endpoint"] != "indeterminate" for r in common),
            "n_qualified_cores_in_common_support": sum(r["endpoint"] == "qualified_core" for r in common),
            "methods_fixed_thresholds": nominal, "paired_fixed_thresholds": paired,
            "equal_budget_followup": fair, "shared_early_gate_sensitivity": _shared_gate(common)}


def _sensitivity(rows, nominal_variant):
    anchors = {r["group"]: r for r in rows if r["variant"] == nominal_variant}
    by_nuisance = {}
    for variant in sorted({r["variant"] for r in rows if r["variant"] != nominal_variant}):
        records = [r for r in rows if r["variant"] == variant]
        by_group = {r["group"]: r for r in records}
        common_groups = sorted(anchors.keys() & by_group.keys())
        pair = [(anchors[g], by_group[g]) for g in common_groups]
        toggles = {m: [] for m in METHODS}
        endpoint_transitions = []
        missing_support = []
        for baseline, varied in pair:
            group = baseline["group"]
            x, y = baseline["endpoint"], varied["endpoint"]
            if x != y:
                endpoint_transitions.append({"group": group, "nominal": x, "variant": y})
            if not (baseline["common_predictor_support"] and varied["common_predictor_support"]):
                missing_support.append(group)
                continue
            for method in METHODS:
                a, b = baseline["early_selected"][method], varied["early_selected"][method]
                if a != b:
                    toggles[method].append({"group": group, "nominal": a, "variant": b})
        matched_objects = [(a, b) for a, b in pair
                           if a["common_predictor_support"] and b["common_predictor_support"]]
        by_nuisance[variant] = {
            "common_groups": common_groups, "unmatched_variant_groups": sorted(by_group.keys() - anchors.keys()),
            "unvaried_nominal_groups": sorted(anchors.keys() - by_group.keys()),
            "paired_groups_lacking_predictor_support": missing_support,
            "known_both_endpoint_count": sum(a["endpoint"] != "indeterminate"
                                             and b["endpoint"] != "indeterminate" for a,b in matched_objects),
            "endpoint_transitions": endpoint_transitions, "early_selection_toggles": toggles,
            "nominal_on_same_material_groups": _summarize([a for a, _ in matched_objects]),
            "variant_on_same_material_groups": _summarize([b for _, b in matched_objects]),
        }
    return by_nuisance


def build_report(candidates, *, nominal_variant="nominal"):
    rows = _normalize(candidates)
    variants = sorted({r["variant"] for r in rows})
    groups = {v: [r for r in rows if r["variant"] == v] for v in variants}
    if nominal_variant not in groups:
        raise ValueError(f"native variant missing: {nominal_variant}")
    return {
        "scope": ("Constructed common candidate/material catalog with prescribed histories. "
                  "Counts are endpoint classifications for these fixtures, not star counts, "
                  "cosmic abundances, a hydrodynamic prediction, or an error-rate estimate."),
        "fixed_early_methods": {
            "nested": ("Preassigned early nested-flow/feasibility rule as recorded in each case; "
                       "different predictor features as well as geometry."),
            "spherical": "Early spherical aperture estimate M_sphere/M_J >= 1.",
        },
        "independent_endpoint": (
            "Later independently evaluated cold/dense/self-bound and persistent same-material "
            "core candidate; using no early Jeans or nested selection flags."),
        "unknown_policy": ("Indeterminate endpoints remain in early picks but do not enter "
                           "known-outcome confusion denominators. Predictor unavailable in "
                           "either method excludes the pair and is disclosed."),
        "nominal_variant": nominal_variant,
        "nominal": _summarize(groups[nominal_variant]),
        "by_variant_separate_not_pooled": {v: _summarize(g) for v, g in groups.items()},
        "nuisance_sensitivity_against_nominal": _sensitivity(rows, nominal_variant),
        "case_records": rows,
    }


def write_csv(path, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(("id", "group", "variant", "common_predictor_support", "early_nested_pass",
                      "early_nested_score", "early_spherical_jeans_mass_ratio",
                      "early_spherical_pass", "early_shared_gate",
                      "later_independent_endpoint"))
        for row in rows:
            sel = row["early_selected"]
            score = row["preferential_scores"]
            out.writerow((row["id"], row["group"], row["variant"], row["common_predictor_support"],
                          sel["nested"], score["nested"], score["spherical"], sel["spherical"],
                          row.get("early_shared_gate"), row["endpoint"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases-json", type=Path,
                        help="use a provided paired fixture JSON rather than regenerating")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    if args.cases_json:
        data = json.loads(args.cases_json.read_text())
        all_cases = data["candidates"] if isinstance(data, dict) else data
        provenance = {args.cases_json.name: hashlib.sha256(args.cases_json.read_bytes()).hexdigest()}
    else:
        from experiments.m11 import cases
        all_cases = cases.candidates()
        where = Path(__file__).resolve().parent
        provenance = {name: hashlib.sha256((where / name).read_bytes()).hexdigest()
                      for name in ("cases.py", "outcome.py", "stability.py") if (where / name).exists()}
    report = build_report(all_cases)
    report["provenance_sha256"] = {**provenance, Path(__file__).name: hashlib.sha256(
                                       Path(__file__).read_bytes()).hexdigest()}
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False, default=_json_value) + "\n",
                        encoding="utf-8")
    if args.csv:
        write_csv(args.csv, report["case_records"])


if __name__ == "__main__":
    main()
