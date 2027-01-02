"""STG-04 step A1, amendment 4: a probe of only the two SDSC listing pages where amendment 3's
run stopped, and the folders nested directly under them.

Contract: docs/drafts/stg04-data-read-plan.md §3.1d (draft 14). Amendment 3's run (record
605add9) stopped each normal* folder at an RD folder holding one nested folder, whose name the
draft-12 record did not keep: Data/Normal_region/RD0068/ and Data/Normal_region1/RD0073/. Dots'
review (a2b68b2) matched Normal_region's RD names to the published Normal_BG sequence and
Normal_region1's to Normal_BG1 (suspected); under that hypothesis RD0068 is the hosted Normal_BG
snapshot at z = 12.5 (153.20 GiB on the RSL table, whose generator divides by powers of 1024),
and RD0073 is Normal_BG1's unhosted z = 12.0 output, for which no size is published.

Steps (all requests through the reviewed client and the amendment-2 page parser):
 1. /info once, for the advertised container_listing_limit (as amendment 2).
 2. The two parent pages, in the order above. Each records its direct objects, nested folder
    names, unresolved sizes and blocking causes, as draft 13 records an RD page. A page that is
    cut, inconsistent or ends at object headers stops that parent; the other is still read.
 3. Only then, for each parent read with 1 to MAX_CHILDREN nested folders, each nested folder's
    page, in page order. A folder found below a nested folder is named and never opened. A
    parent with more than MAX_CHILDREN nested folders has its names recorded and none opened.
 4. Per parent, a visible total: the parent's direct objects plus each opened child's objects,
    as an interval. Any blocking cause leaves only a lower bound (the resolved sizes seen).
    For RD0068 the total is compared with the hosted z = 12.5 size under both GB and GiB, as a
    diagnostic only; RD0073 has no published size and gets no comparison.
 5. A stage-wide stop under §2 (an HTTP error, a non-HTML page, the byte ceiling, the request or
    time limit) ends the probe, keeping what was read; pages not yet read are recorded not_read.
    Otherwise the probe ends rule_stop ("listing coverage unverified: probe is diagnostic only").

Requests: at most 1 + 2 + 2 * MAX_CHILDREN = 7. Byte ceiling CAP (5,000,000), shared. Only the
two parent paths and child paths validated on their pages are allowed; nothing is saved but
parsed rows, and no object is read.

Usage (on yixin, only after Dots' review and Peter's approval):
    python -m experiments.stg04.probe_sdsc_parents --out DIR
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from experiments.stg04 import inventory as base
from experiments.stg04 import inventory_sdsc_web as web
from experiments.stg04.inventory import Stop

PARENTS = ("Data/Normal_region/RD0068/", "Data/Normal_region1/RD0073/")
MAX_CHILDREN = 2                  # nested folders opened per parent; more: names only
CAP = 5_000_000                   # bytes read from connections, the whole probe
MAX_REQUESTS = 20                 # attempts, retries included
TOTAL_TIME = 600.                 # seconds for the whole probe
TOP_OBJECTS = 20                  # largest objects kept per page (names and printed sizes)
REFERENCE = {"Data/Normal_region/RD0068/": dict(run="Normal_BG", z=12.5, size=153.20)}
REFERENCE_NOTE = ("hypothesis from Dots' review a2b68b2 (suspected): Normal_region matches the Normal_BG "
                  "RD sequence; RSL sizes are GiB per the site's generator; diagnostic only")


class ProbeClient(web.WebClient):
    """The amendment-2 client, allowed only the two parent pages and child pages named on them."""

    def __init__(self, *a, **kw):
        kw.setdefault("cap", CAP)
        kw.setdefault("max_requests", MAX_REQUESTS)
        kw.setdefault("total_time", TOTAL_TIME)
        super().__init__(*a, **kw)
        self.allowed = set(PARENTS)

    def allow_child(self, parent, child):
        if parent not in PARENTS or not child.startswith(parent) or child.count("/") != parent.count("/") + 1:
            raise Stop("rule_stop", f"child not directly under a parent: {child!r}")
        self.allowed.add(child)

    def path(self, kind, params, item_id=None):
        p = super().path(kind, params, item_id)
        if kind == "page" and params["prefix"] not in self.allowed:
            raise Stop("rule_stop", f"page not in the probe's allowlist: {params['prefix']!r}")
        return p


def read_page(client, prefix):
    """One page's record, as draft 13 records an RD page, plus its largest objects."""
    st, items, note = client.page(prefix)
    objs = [e for e in items if "name" in e]
    subs = [e["subdir"] for e in items if "subdir" in e]
    unresolved = [e["name"] for e in objs if e["bytes_min"] is None]
    blocking = web.blocking_causes(st, note, subs, unresolved)
    sized = [e for e in objs if e["bytes_min"] is not None]
    top = sorted(sized, key=lambda e: (-e["bytes_max"], e["name"]))[:TOP_OBJECTS]
    return dict(path=prefix, listing=st, note=note, objects=len(objs), subfolders=len(subs),
                subfolder_names=subs, unresolved_objects=unresolved[:web.MAX_NAMES],
                unresolved_count=len(unresolved), blocking=blocking,
                resolved_min=sum(e["bytes_min"] for e in sized), resolved_max=sum(e["bytes_max"] for e in sized),
                top_objects=[dict(name=e["name"], size_text=e["size_text"], bytes_min=e["bytes_min"],
                                  bytes_max=e["bytes_max"]) for e in top])


def compare(total, ref):
    """Diagnostic comparison of a visible total with a hosted size, per unit."""
    out = {}
    for unit, mult in web.UNITS:
        lo = (ref["size"] - web.PRINT_HALF_STEP) * mult * (1 - web.TOLERANCE)
        hi = (ref["size"] + web.PRINT_HALF_STEP) * mult * (1 + web.TOLERANCE)
        if total["exact"]:
            v = "within" if total["bytes_max"] >= lo and total["bytes_min"] <= hi else \
                ("below" if total["bytes_max"] < lo else "above")
        else:                                    # a lower bound only
            v = "above" if total["bytes_min"] > hi else ("reaches" if total["bytes_min"] >= lo else "undetermined")
        out[unit] = v
    return out


def summarize(p):
    """The parent's visible total. Exact only if the parent was read with no unresolved size, every
    nested folder on it was opened, and no opened child has a blocking cause."""
    pg = p["page"]
    kids = list(p["children"].values())
    pages = [pg] + [c for c in kids if c]
    blocked = (p["state"] != "read" or pg["unresolved_count"] > 0
               or len(kids) != pg["subfolders"] or any(c is None for c in kids)
               or any(c["blocking"] for c in kids if c))
    total = dict(exact=not blocked, bytes_min=sum(pg["resolved_min"] for pg in pages),
                 bytes_max=sum(pg["resolved_max"] for pg in pages))
    if blocked:
        total["note"] = "lower bound only: a page was not read, or a page has a blocking cause"
    p["visible_total"] = total
    ref = REFERENCE.get(p["path"])
    p["comparison"] = dict(reference=ref, note=REFERENCE_NOTE, by_unit=compare(total, ref)) if ref else None


def probe(client):
    rec = dict(schema_version=1, amendment="A1 amendment 4 (probe of two SDSC parent pages)",
               host=client.host, container=web.CONTAINER_PATH, cap_bytes=client.cap,
               started_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               state="complete", reason=None, parents=[], partial=[], notes=[], coverage=None,
               size_note="sizes are intervals: the listing prints Swift human_readable() values",
               transport_note=base.TRANSPORT_NOTE)
    entries = {p: dict(path=p, state="not_read", reason="probe stopped before this page", page=None, children={})
               for p in PARENTS}
    rec["parents"] = list(entries.values())
    try:
        client.read_limit(rec)
        rec["partial"].append(dict(where="all pages", listing="coverage",
                                   note="no page is shown to be exhaustive: coverage unverified"))
        for p in PARENTS:
            e = entries[p]
            e["state"], e["reason"] = "reading", None
            e["page"] = pg = read_page(client, p)
            non_nested = [b for b in pg["blocking"] if "nested folder" not in b]
            if pg["listing"] != "unverified":
                e["state"], e["reason"] = "stopped", "parent page " + "; ".join(non_nested)
                rec["partial"].append(dict(where=p, listing="parent", blocking=pg["blocking"], note=pg["note"]))
                continue
            e["state"] = "read"
            if not pg["subfolder_names"]:
                rec["notes"].append(f"{p}: no nested folder on the page now")
            elif len(pg["subfolder_names"]) > MAX_CHILDREN:
                e["reason"] = f"{len(pg['subfolder_names'])} nested folders, more than {MAX_CHILDREN}: names only"
                rec["partial"].append(dict(where=p, listing="parent", blocking=pg["blocking"], note=e["reason"]))
            else:
                for s in pg["subfolder_names"]:
                    client.allow_child(p, s)
                    e["children"][s] = None          # not read until its page comes back
        for p in PARENTS:
            for s in entries[p]["children"]:
                c = entries[p]["children"][s] = read_page(client, s)
                if c["blocking"]:
                    rec["partial"].append(dict(where=s, listing="child", blocking=c["blocking"], note=c["note"]))
        client.check_stage()
        raise Stop("rule_stop", "listing coverage unverified: probe is diagnostic only")
    except Stop as s:
        rec["state"], rec["reason"] = s.state, s.reason
    except Exception as ex:
        rec["state"], rec["reason"] = "error_stop", f"unexpected {type(ex).__name__} in probe"
    for e in rec["parents"]:
        if e["state"] == "reading":
            e["state"], e["reason"], e["page"] = "interrupted", f"probe stopped: {rec['state']}: {rec['reason']}", None
        if e["state"] == "read" and any(v is None for v in e["children"].values()):
            e["reason"] = "child page not read: probe stopped"
        if e["page"] is not None:
            summarize(e)
        else:
            e["visible_total"], e["comparison"] = None, None
    rec["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rec["bytes_counted"], rec["attempts"] = client.used, client.attempts
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    client = ProbeClient()
    rec = probe(client)
    base.write_outputs(args.out, rec, client.log)
    summary = {k: rec[k] for k in ("state", "reason", "bytes_counted", "attempts")}
    summary["parents"] = [dict(path=e["path"], state=e["state"], reason=e["reason"],
                               nested=e["page"]["subfolder_names"] if e["page"] else None,
                               children_read=sum(v is not None for v in e["children"].values()),
                               visible_total=e["visible_total"],
                               comparison=e["comparison"]["by_unit"] if e["comparison"] else None)
                          for e in rec["parents"]]
    print(json.dumps(summary))
    return 0 if rec["state"] == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
