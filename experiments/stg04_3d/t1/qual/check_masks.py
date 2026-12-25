"""Check mask records offline (Dots' 10:01 UTC review, item 4): verdict, equal multisets, one
level-0 field hash per rank, and which binding fields an older record lacks."""
import glob, json, os, sys
bad = 0
for p in sorted(glob.glob(os.path.join(sys.argv[1], "mask_*.json"))):
    r = json.load(open(p))
    probs, absent = list(r.get("problems", [])), []
    if not (r.get("field", {}).get("equal") and r.get("flag", {}).get("equal")):
        probs.append("hash multisets differ")
    if r.get("field", {}).get("unbroken", {}).get("entries") != r["ranks"]:
        probs.append("field hashes are not one per rank")
    for k, why in (("expected", "expected counts and basis"), ("malformed", None)):
        if k not in r and why:
            absent.append(why)
    if "time" not in r.get("stop_dump", {}):
        absent.append("the stop dump's own time (the record keeps only the restart's first hash time)")
    if "keyed" not in r.get("field", {}):
        absent.append("per-grid keyed lists (multiset digests only)")
    bad += bool(probs)
    print(f"{os.path.basename(p)}: {'ok' if not probs else probs}" + (f"; absent: {absent}" if absent else ""))
sys.exit(1 if bad else 0)
