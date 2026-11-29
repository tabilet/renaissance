"""M18 row 2: apply M05's gate, unchanged, to the survey manifest, and rank the routes.

    python -m experiments.m18.survey            # write survey-results.json
    python -m experiments.m18.survey --check    # recompute; fail if the committed file differs

The gate and its requirements are loaded from experiments/m05 by path and checked against
the hashes frozen in protocol.json before use. The ranking and shortlist follow the
protocol's ranking rule; they never change the gate's decision.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RESULTS = os.path.join(HERE, "survey-results.json")
RELEASE_ORDER = {"released": 0, "forthcoming": 1, "not_stated": 2}


def load_json(name, base=HERE):
    with open(os.path.join(base, name)) as fh:
        return json.load(fh)


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def gate(protocol):
    """M05's gate module and requirements, after checking both against the frozen hashes."""
    g = protocol["gate"]
    for key in ("requirements", "decision_rule"):
        path = os.path.join(ROOT, g[key])
        if sha256(path) != g[key+"_sha256"]:
            raise ValueError(f"{g[key]} differs from the hash frozen in protocol.json")
    spec = importlib.util.spec_from_file_location("m05_gate", os.path.join(ROOT, g["decision_rule"]))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with open(os.path.join(ROOT, g["requirements"])) as fh:
        return module, json.load(fh)["requirements"]


def rank(manifest, decision):
    """Protocol ranking: target_simulation only, fewest inadequate checks, then release status, then id."""
    by_id = {c["id"]: c for c in manifest["candidates"]}
    rows = []
    for r in decision["candidates"]:
        if r["kind"] != "target_simulation":
            continue
        c = by_id[r["id"]]
        inadequate = sorted(k for k, v in r["unmet"].items() if v == "inadequate")
        rows.append(dict(id=r["id"], inadequate=inadequate, not_verified=sorted(k for k, v in r["unmet"].items() if v == "not_verified"),
                         release=c["release"], access=c["access"], source=c["source"]))
    rows.sort(key=lambda r: (len(r["inadequate"]), RELEASE_ORDER[r["release"]], r["id"]))
    return rows


def check_log(protocol, log):
    """The search log follows the frozen entry format and stays inside the frozen limits."""
    fields = set(protocol["search_log"]["entry"])
    outcomes = set(protocol["search_log"]["entry"]["outcome"].split(" | "))
    queries = protocol["sources"][2]["queries"]
    for i, e in enumerate(log, 1):
        if set(e) != fields or e["seq"] != i or e["action"] not in ("search", "read") or e["outcome"] not in outcomes:
            raise ValueError(f"search-log entry {i} does not follow the protocol")
    searches = [e["query_or_page"] for e in log if e["action"] == "search"]
    if searches[:len(queries)] != queries:
        raise ValueError("the frozen queries are not the first searches, in order")
    lim = protocol["limits"]
    extra = [e for e in log if e["action"] == "search"][len(queries):]
    per = {}
    for e in extra:
        if not e["candidates"]:
            raise ValueError(f"extra search {e['seq']} names no candidate")
        for c in e["candidates"]:
            per[c] = per.get(c, 0)+1
    reads = sum(e["action"] == "read" for e in log)
    if any(n > lim["extra_searches_per_candidate"] for n in per.values()) or reads > lim["page_reads"]:
        raise ValueError("search or read limit exceeded")
    extra = len(extra)
    return dict(frozen_searches=len(queries), extra_searches=extra, page_reads=reads)


def summarize(base=HERE):
    protocol = load_json("protocol.json", base)
    manifest = load_json("assessments.json", base)
    module, requirements = gate(protocol)
    decision = module.qualify(requirements, manifest["candidates"])
    ranking = rank(manifest, decision)
    shortlist = [r["id"] for r in ranking if not r["inadequate"]]
    return dict(decision=decision, ranking=ranking, shortlist=shortlist,
                log=check_log(protocol, load_json("search-log.json", base)),
                gate=dict(requirements_sha256=protocol["gate"]["requirements_sha256"],
                          decision_rule_sha256=protocol["gate"]["decision_rule_sha256"]),
                s4_07="open: a documentation survey cannot verify raw_fields_read, so no route qualifies")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="recompute and compare with the committed file")
    a = ap.parse_args(argv)
    text = json.dumps(summarize(), indent=1, sort_keys=True)+"\n"
    if a.check:
        with open(RESULTS) as fh:
            same = fh.read() == text
        print("survey-results.json matches" if same else "survey-results.json differs")
        sys.exit(0 if same else 1)
    with open(RESULTS, "w") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
