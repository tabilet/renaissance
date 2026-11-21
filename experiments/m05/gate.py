"""Apply the M05 qualification rules to an explicit, human-audited manifest."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATES = {"verified", "not_verified", "inadequate"}
KINDS = {"target_simulation", "reader_fixture", "later_benchmark", "rerun_inputs"}


def qualify(requirements, candidates):
    ids = set(requirements)
    seen = set()
    results = []
    for source in candidates:
        name, kind, checks = source["id"], source["kind"], source["checks"]
        if not name or name in seen or kind not in KINDS or set(checks) != ids:
            raise ValueError(f"Invalid or incomplete source assessment: {name}")
        seen.add(name)
        failures = {}
        for key in requirements:
            check = checks[key]
            if check.get("state") not in STATES or not isinstance(check.get("evidence"), str) or not check["evidence"].strip():
                raise ValueError(f"Missing state or evidence: {name}/{key}")
            if check["state"] != "verified":
                failures[key] = check["state"]
        eligible = kind == "target_simulation"
        results.append({"id": name, "kind": kind,
                        "eligible_for_science_gate": eligible,
                        "assessments_passed": len(ids)-len(failures), "unmet": failures,
                        "decision": "go" if eligible and not failures else "no_go"})
    return {"any_science_route_qualified": any(r["decision"] == "go" for r in results),
            "candidates": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requirements", type=Path, default=ROOT/"requirements.json")
    parser.add_argument("--assessments", type=Path, default=ROOT/"assessments.json")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    req = json.loads(args.requirements.read_text())["requirements"]
    assessments = json.loads(args.assessments.read_text())["candidates"]
    if not assessments:
        raise ValueError("No source assessments supplied")
    payload = json.dumps(qualify(req, assessments), indent=2) + "\n"
    if args.out:
        args.out.write_text(payload)
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()
