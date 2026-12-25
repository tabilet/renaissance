"""Check qualification records offline against the expectations in qualify.EXPECT (Dots'
10:01 UTC review, item 3): prints each record's problems and the fields it lacks."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qualify import gate, EXPECT
d = sys.argv[1]
bad = 0
for name in EXPECT:
    p = os.path.join(d, f"{name}.json")
    if not os.path.exists(p):
        print(f"{name}: no record"); continue
    rec = json.load(open(p))
    problems, absent = gate(rec)
    bad += bool(problems)
    print(f"{name}: {'ok' if not problems else 'PROBLEMS'}"
          + (f" {problems}" if problems else "") + (f"; absent: {sorted(set(absent))}" if absent else ""))
sys.exit(1 if bad else 0)
