"""Check mask records offline (Dots' 10:46 UTC review, item 4). New records (mask2_*) are
rechecked from their keyed lists and census by mask_qual.check, and a new qualification needs
all six named cases; the older six (mask_*) are reported as legacy summaries. Exit status is
non-zero for an empty directory, a missing case or any failure."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mask_qual import check, NAMES
d = sys.argv[1]
bad = 0
for name in NAMES:
    p = os.path.join(d, f"mask2_{name}.json")
    if not os.path.exists(p):
        print(f"{name}: FAIL no record"); bad += 1; continue
    with open(p) as f:
        pr = check(json.load(f))
    bad += bool(pr)
    print(f"{name}: {'ok' if not pr else 'FAIL ' + str(pr)}")
for p in sorted(glob.glob(os.path.join(d, "mask_*.json"))):
    print(f"{os.path.basename(p)}: legacy summary (accepted in its scope; not a census-checked qualification)")
sys.exit(1 if bad else 0)
