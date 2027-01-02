"""Seed manifests for the sheet plan (§3.1), written and hashed before a set is opened.

Usage: manifest.py SPACE INDEX PER_KIND  -> experiments/s4/sheets/manifests/SPACE-INDEX.json
Refuses if any seed is in the S4 holdout, the archived m10 holdout, tuning
set 0 (the S4 fit), tuning set 4 (diagnosis) or another sheet manifest.
"""
import hashlib, json, sys
from pathlib import Path

from experiments.s4 import methods as me

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE/"manifests"


def excluded():
    seeds = set()
    for f in [ROOT/"experiments/m10/holdout-seeds.json", *sorted((ROOT/"experiments/s4/holdout-runs").glob("*/holdout-seeds.json"))]:
        for xs in json.loads(f.read_text()).values():
            seeds.update(int(x) for x in xs)
    for idx in (0, 4):
        seeds.update(s for _, s in me.scene_seeds("tuning", idx, 30))
    return seeds


def main(space, index, per_kind, out=OUT):
    pairs = me.scene_seeds(space, index, per_kind)
    taken = excluded()
    for f in sorted(out.glob("*.json")):
        if f.name != f"{space}-{index}.json":
            taken.update(s for _, s in json.loads(f.read_text())["scenes"])
    clash = [s for _, s in pairs if s in taken]
    if clash or len({s for _, s in pairs}) != len(pairs):
        raise SystemExit(f"refused: {len(clash)} excluded or duplicate seeds")
    body = dict(space=space, index=index, per_kind=per_kind, scenes=[[k, int(s)] for k, s in pairs])
    text = json.dumps(body, indent=1) + "\n"
    path = out/f"{space}-{index}.json"
    path.write_text(text)
    print(path.name, hashlib.sha256(text.encode()).hexdigest(), len(pairs))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
