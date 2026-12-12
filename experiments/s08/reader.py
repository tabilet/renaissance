"""S08's restart-safe MESA history reader (plan.json history_reader; fixes FND-07).
Standard library only.

S06's reader keeps the last row written for each model number and sorts by model number, so
the rows of an abandoned branch beyond the restart point survive a restart. MESA appends to
LOGS/history.data after a restart from a photo, so the file holds every branch in the order
written. Here a row whose model number is not above the last retained row's is a rewind: every
retained row with that model number or above is dropped, and the new row starts the
replacement branch. The retained branch must then have strictly increasing model number and age.
"""
from pathlib import Path


def parse(path):
    """Every complete data row of a MESA history file, in file order."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    head = next(i for i, l in enumerate(lines) if l.split()[:1] == ["model_number"])
    names = lines[head].split()
    return [dict(zip(names, map(float, l.split()))) for l in lines[head+1:] if len(l.split()) == len(names)]


def retained(rows):
    """(kept rows, rewinds): the branch MESA continued, and one record per rewind."""
    kept, rewinds = [], []
    for r in rows:
        m = int(r["model_number"])
        if kept and m <= int(kept[-1]["model_number"]):
            cut = next(i for i, k in enumerate(kept) if int(k["model_number"]) >= m)
            rewinds.append({"to_model": m, "from_model": int(kept[-1]["model_number"]),
                            "dropped_rows": len(kept)-cut, "age_yr": r["star_age"]})
            del kept[cut:]
        kept.append(r)
    for a, b in zip(kept, kept[1:]):
        if not (b["model_number"] > a["model_number"] and b["star_age"] > a["star_age"]):
            raise ValueError(f"retained branch not strictly increasing at model {int(b['model_number'])}")
    return kept, rewinds


def read_history(path):
    """The retained rows of a history file; raises if none or if the branch is not ordered."""
    kept, _ = retained(parse(path))
    if not kept:
        raise ValueError(f"no rows in {path}")
    return kept
