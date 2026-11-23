"""Verify a reported run's saved artifacts against the normalized S05 record.

A match provides local byte-level provenance; it neither authenticates the
producer nor replaces independent reproduction or the S06 science gate.
"""
import argparse
import hashlib
import json
from pathlib import Path

from experiments.s05.validate import ID_HASHES, LOAD_ERRORS, load_json, validate


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def check_artifacts(record, *, root, manifest):
    contract=validate(record)
    if not contract["pass"]:
        return {"status":"invalid_output_contract","pass":False,"contract":contract}
    if contract["artifact_kind"]!="engine_output":
        return {"status":"synthetic_fixture_ineligible","pass":False,"contract":contract}
    if not isinstance(manifest,dict) or set(manifest)!=set(ID_HASHES):
        return {"status":"incomplete_artifact_manifest","pass":False,"contract":contract}
    base=Path(root).resolve()
    evidence={}
    used=set()
    for key in ID_HASHES:
        name=manifest[key]
        if not isinstance(name,str) or not name or Path(name).is_absolute():
            return {"status":"invalid_artifact_path","pass":False,"artifact":key}
        path=(base/name).resolve()
        if not path.is_relative_to(base) or not path.is_file():
            return {"status":"missing_or_outside_artifact","pass":False,"artifact":key}
        if path in used:
            return {"status":"artifact_path_reused","pass":False,"artifact":key}
        used.add(path)
        try:
            sha=digest(path)
        except OSError:
            return {"status":"unreadable_artifact","pass":False,"artifact":key}
        expected=record["provenance"][key]
        if sha!=expected:
            return {"status":"artifact_hash_mismatch","pass":False,"artifact":key}
        evidence[key]=sha
    return {"status":"reported_engine_artifacts_match","pass":True,"artifacts":evidence,
            "independent_reproduction_verified":False,"ignition_assessed":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path,help="Normalized reported output")
    p.add_argument("manifest",type=Path,help="JSON mapping each provenance hash key to a saved file path")
    p.add_argument("--artifact-root",type=Path,required=True)
    a=p.parse_args()
    try:
        record,manifest=load_json(a.output),load_json(a.manifest)
    except LOAD_ERRORS as exc:
        result={"status":"unreadable_input","pass":False,"errors":[str(exc)]}
    else:
        result=check_artifacts(record,root=a.artifact_root,manifest=manifest)
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result["pass"] else 1


if __name__=="__main__":
    raise SystemExit(main())
