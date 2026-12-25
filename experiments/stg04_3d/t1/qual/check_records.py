"""Check qualification records offline (Dots' 10:01 and 10:46 UTC reviews). A record with the
new bindings is checked by strict_gate, recomputed from its own inventories; an older record is
reported as legacy scope by the summary gate and is never eligible for raw deletion. A missing
record, or any strict failure, makes the exit status non-zero."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qualify import gate, strict_gate, EXPECT
d = sys.argv[1]
names = sys.argv[2:] or list(EXPECT)
bad = 0
for name in names:
    p = os.path.join(d, f"{name}.json")
    if not os.path.exists(p):
        print(f"{name}: FAIL no record"); bad += 1; continue
    with open(p) as f:
        rec = json.load(f)
    if rec.get("pair") != name:
        print(f"{name}: FAIL the file holds the record of {rec.get('pair')!r}"); bad += 1; continue
    if rec.get("format") == 3:
        pr = strict_gate(rec, d)
        bad += bool(pr)
        print(f"{name}: {'strict ok' if not pr else 'FAIL ' + str(pr)}")
    else:
        pr, absent = gate(rec)
        bad += bool(pr)
        print(f"{name}: {'accepted earlier format (summary checks only; not eligible for deletion)' if not pr else 'FAIL ' + str(pr)}"
              f"; absent: {sorted(set(absent))}")
sys.exit(1 if bad else 0)
