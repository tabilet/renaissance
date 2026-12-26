"""STG-04 step A1, amendment 1: a metadata-only inventory of the Renaissance copy on SDSC Cloud.

Contract: docs/drafts/stg04-data-read-plan.md §3.1a (draft 6). The Girder host named in §3.1 no
longer resolves (A1 run 1, d95679a). The Renaissance site's own notes say its data is stored on
SDSC Cloud, an OpenStack Swift object store with public listings.

Requests: HTTP GET of one Swift container listing on one HTTPS host,
  https://cloud.sdsc.edu/v1/AUTH_normanlab/Renaissance?format=json&prefix=Data/...[&delimiter=/]
                                                    [&marker=...]&limit=<=1000
and nothing else: no object is read (no object GET, HEAD or range request), no other account,
container, parameter or prefix outside Data/. The transport is the reviewed A1 client
(inventory.Client, unchanged): every byte returned after TLS decryption counts against one
50,000,000-byte allowance, every blocking step is bounded by the attempt and stage deadlines,
no redirect is followed and compressed bodies are accepted only when complete.

Steps:
 1. List the run folders under Data/ (one delimiter listing). The candidate is the one folder named
    Normal_BG (ignoring case and punctuation); failing that, the one folder whose name starts with
    "normal"; otherwise rule_stop. Only if the first, unmarked Data/ request is refused (HTTP 401,
    403 or 404) before any page is accepted is the candidate the one path seen on a public page,
    Data/Normal_region1/. A failure after a page has been accepted keeps the names seen and stops
    the stage incomplete.
 2. List the candidate's top level (one delimiter listing): RD#### folders, other folders, files.
 3. Identify the candidate as Normal_BG from sizes alone: list RD folders in full, highest number
    first, summing object sizes, until each of the eight output sizes the Renaissance site gives
    for Normal_BG (RSL_HOSTED) matches exactly one listed folder within 0.1 %, under one unit
    convention (GB or GiB) for all eight, with RD numbers rising as redshift falls. Otherwise
    rule_stop; no RD folder listing starts once 40,000,000 bytes have been counted. A match is a
    provisional mapping only.
 4. List the candidate's other folders in full, starting none once 45,000,000 bytes have been
    counted. Both budgets are start thresholds: a listing in progress may cross them and runs on
    to the 50,000,000-byte allowance, the only hard stop.

Object records are kept for the four target outputs (z = 22, 18, 16, 15), the other folders and
the top level; other RD folders keep only their totals.

Usage (on yixin, after Dots' acceptance and Peter's approval):
    python -m experiments.stg04.inventory_sdsc --out DIR
Writes DIR/inventory.json, DIR/inventory-log.json and DIR/SHA256SUMS. `complete_inventory` in
inventory.json, not the exit code, is the completeness check.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlencode

from experiments.stg04 import inventory as base
from experiments.stg04.inventory import Stop

HOST = "cloud.sdsc.edu"
CONTAINER_PATH = "/v1/AUTH_normanlab/Renaissance"     # account AUTH_normanlab, container Renaissance
ROOT = "Data/"
FALLBACK = "Data/Normal_region1/"
PAGE = 1000
TOLERANCE = 0.001
IDENT_BUDGET = 40_000_000
REST_BUDGET = 45_000_000
# Normal_BG's hosted outputs on the Renaissance site (rensimlab.github.io/simulations/normal_bg.html,
# read 2026-12-14): redshift and snapshot size in "GB" as printed.
RSL_HOSTED = ((22.0, 109.54), (18.0, 119.46), (16.0, 128.05), (15.0, 133.78),
              (14.0, 140.57), (12.5, 153.20), (12.0, 158.26), (11.9, 159.24))
TARGET_Z = (22.0, 18.0, 16.0, 15.0)
UNITS = (("GB", 10**9), ("GiB", 2**30))
RD = re.compile(r"^RD(\d{4})/$")
PROVISIONAL_NOTE = ("provisional: a size match does not certify run identity, exact epochs or identical "
                    "contents; independent run provenance and output times from permitted metadata are "
                    "required before scientific use")


class SwiftClient(base.Client):
    """The reviewed A1 transport, with the request allowlist replaced by one Swift listing."""

    def __init__(self, host=HOST, *, scheme="https", port=None, _test_server=False, **kw):
        if not _test_server and (scheme != "https" or host != HOST or port not in (None, 443)):
            raise ValueError("A1 (SDSC) runs only over HTTPS to " + HOST)
        # the base class's own guard names the Girder host; this class's guard replaces it
        super().__init__(host, scheme=scheme, port=port, _test_server=True, **kw)

    def path(self, kind, params, item_id=None):
        if kind != "list" or item_id is not None:
            raise Stop("rule_stop", f"request kind not allowed: {kind}")
        extra = set(params) - {"format", "prefix", "delimiter", "marker", "limit"}
        if extra:
            raise Stop("rule_stop", f"parameter not allowed: {sorted(extra)}")
        if params.get("format") != "json":
            raise Stop("rule_stop", "format must be json")
        prefix = params.get("prefix")
        if not isinstance(prefix, str) or not prefix.startswith(ROOT) or not prefix.endswith("/"):
            raise Stop("rule_stop", f"prefix outside {ROOT}: {prefix!r}")
        if params.get("delimiter", "/") != "/":
            raise Stop("rule_stop", "delimiter must be /")
        limit = params.get("limit")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= PAGE:
            raise Stop("rule_stop", f"limit must be 1 to {PAGE}")
        if "marker" in params and not (isinstance(params["marker"], str) and
                                       params["marker"].startswith(prefix)):
            raise Stop("rule_stop", "marker outside the prefix")
        return CONTAINER_PATH + "?" + urlencode(sorted(params.items()), quote_via=quote)

    def listing(self, prefix, delimiter=None, limit=PAGE):
        """A paginated logical listing: ('complete' | 'inconsistent', entries, note).

        Pages advance by marker (the last name returned); a listing ends only at an empty page.
        Names must rise strictly in byte order and stay inside the prefix; with a delimiter,
        entries must be direct children.
        """
        out, last = [], None
        # progress of the listing in hand, kept so a caller can tell a refused first request
        # from a listing interrupted after pages had already been accepted
        self.progress = dict(prefix=prefix, pages=0, entries=out)
        while True:
            params = {"format": "json", "prefix": prefix, "limit": limit}
            if delimiter:
                params["delimiter"] = delimiter
            if last is not None:
                params["marker"] = last
            page, _ = self.get("list", params)
            self.progress["pages"] += 1
            if not isinstance(page, list):
                return "inconsistent", out, "page is not a list"
            if len(page) > limit:
                return "inconsistent", out, f"page larger than limit ({len(page)})"
            if not page:
                break
            for e in page:
                if not isinstance(e, dict):
                    return "inconsistent", out, "entry is not a record"
                sub = "subdir" in e
                key = e.get("subdir") if sub else e.get("name")
                if not isinstance(key, str) or not key.startswith(prefix):
                    return "inconsistent", out, f"entry outside the prefix: {key!r}"
                rest = key[len(prefix):]
                if sub and (not delimiter or not rest.endswith("/") or "/" in rest[:-1] or not rest[:-1]):
                    return "inconsistent", out, f"bad folder entry: {key!r}"
                if not sub and delimiter and "/" in rest:
                    return "inconsistent", out, f"nested object in a folder listing: {key!r}"
                if last is not None and key.encode() <= last.encode():
                    return "inconsistent", out, f"names not increasing at {key!r}"
                last = key
                out.append(e)
        return "complete", out, None


def _size(e):
    b = e.get("bytes")
    return b if isinstance(b, int) and not isinstance(b, bool) and b >= 0 else None


def _obj(e):
    name = e["name"]
    return dict(name=name, bytes=_size(e), hash=e.get("hash"), last_modified=e.get("last_modified"),
                role_provisional=base.role(name.rsplit("/", 1)[-1]))


def _norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _runs(entries):
    return [e["subdir"] for e in entries if isinstance(e, dict) and isinstance(e.get("subdir"), str)]


def choose_candidate(client, inv):
    """Pick the run folder to identify. The fixed fallback is used only when the very first,
    unmarked Data/ request is refused (HTTP 401, 403 or 404) before any page has been accepted.
    Once a Data/ page has been accepted, any later failure keeps the names already seen and stops
    the stage incomplete, with no candidate request."""
    try:
        st, top, note = client.listing(ROOT, "/")
    except Stop as s:
        prog = getattr(client, "progress", None) or {}
        pages = prog.get("pages", 0) if prog.get("prefix") == ROOT else 0
        inv["run_folders_seen"] = _runs(prog.get("entries", [])) if pages else []
        if pages == 0 and s.state == "error_stop" and re.match(r"HTTP (401|403|404) ", s.reason):
            inv["notes"].append(f"first Data/ request refused ({s.reason}); fixed candidate used")
            return FALLBACK, "fallback"
        if pages:
            inv["partial"].append(dict(where=ROOT, listing="run_folders",
                                       note=f"Data/ listing stopped after {pages} page(s): {s.reason}"))
            raise Stop(s.state, f"Data/ listing incomplete after {pages} page(s): {s.reason}")
        raise
    runs = _runs(top)
    inv["run_folders_seen"] = runs
    if st != "complete":
        inv["partial"].append(dict(where=ROOT, listing="run_folders", note=note))
        raise Stop("rule_stop", f"Data/ listing {st}: {note}")
    by_name = [d for d in runs if _norm(d[len(ROOT):]) == "normalbg"]
    if len(by_name) == 1:
        return by_name[0], "name"
    normal = [d for d in runs if _norm(d[len(ROOT):]).startswith("normal")]
    if not by_name and len(normal) == 1:
        return normal[0], "only normal* folder"
    raise Stop("rule_stop", f"no unique candidate: {len(by_name)} named Normal_BG, {len(normal)} normal*")


def identify(folders):
    """Match the eight hosted sizes to listed RD folders. Returns a record with 'identified'."""
    rec = dict(identified=False, provisional=None, unit=None, match=None, tolerance=TOLERANCE, tried={})
    listed = {d: f for d, f in folders.items() if f["bytes"] is not None}
    for unit, u in UNITS:
        match, why = {}, None
        for z, s in RSL_HOSTED:
            hits = [d for d, f in listed.items() if abs(f["bytes"] / u - s) <= TOLERANCE * s]
            if len(hits) != 1:
                why = f"z={z}: {len(hits)} folders within {TOLERANCE:.1%} of {s} {unit}"
                break
            match[z] = hits[0]
        if why is None and len(set(match.values())) != len(match):
            why = "one folder matches two sizes"
        if why is None:
            nums = [folders[match[z]]["rd"] for z, _ in RSL_HOSTED]    # redshift falling
            if any(b <= a for a, b in zip(nums, nums[1:])):
                why = "RD numbers do not rise as redshift falls"
        rec["tried"][unit] = why or "match"
        if why is None:
            rec.update(identified=True, provisional=True, unit=unit,
                       match={str(z): match[z] for z, _ in RSL_HOSTED},
                       note=PROVISIONAL_NOTE)
            return rec
    return rec


def inventory(client):
    inv = dict(schema_version=1, amendment="A1 amendment 1 (SDSC Cloud)", host=client.host,
               container=CONTAINER_PATH, root=ROOT, cap_bytes=client.cap,
               started_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               state="complete", reason=None, run_folders_seen=[], candidate=None,
               candidate_by=None, top_objects=[], rd_folders=[], other_folders=[], folders={},
               objects=[], identification=None, targets=None, partial=[], notes=[],
               reference=dict(source="rensimlab.github.io/simulations/normal_bg.html (2026-12-14)",
                              hosted=[dict(z=z, size=s) for z, s in RSL_HOSTED]),
               transport_note=base.TRANSPORT_NOTE)
    try:
        cand, by = choose_candidate(client, inv)
        inv["candidate"], inv["candidate_by"] = cand, by
        st, top, note = client.listing(cand, "/")
        if st != "complete":
            raise Stop("rule_stop", f"candidate top listing {st}: {note}")
        subdirs = [e["subdir"] for e in top if "subdir" in e]
        for e in top:
            if "subdir" not in e:
                o = _obj(e)
                inv["top_objects"].append(o)
                if o["bytes"] is None:
                    inv["partial"].append(dict(where=o["name"], listing="object_size", note="size unresolved"))
        rds = sorted(((int(RD.match(d[len(cand):]).group(1)), d) for d in subdirs if RD.match(d[len(cand):])),
                     reverse=True)
        others = [d for d in subdirs if not RD.match(d[len(cand):])]
        inv["rd_folders"] = [d for _, d in rds]
        inv["other_folders"] = others
        listed_objects = {}
        ident = identify({})
        for n, d in rds:
            if client.used >= IDENT_BUDGET:
                raise Stop("rule_stop", "identification budget spent before a match")
            st, items, note = client.listing(d)
            sizes = [_size(e) for e in items]
            ok = st == "complete" and all(s is not None for s in sizes)
            inv["folders"][d] = dict(rd=n, listing=st, objects=len(items),
                                     bytes=sum(sizes) if ok else None, note=note)
            listed_objects[d] = items
            if not ok:
                inv["partial"].append(dict(where=d, listing="rd_folder",
                                           note=note or "object size unresolved"))
            ident = identify(inv["folders"])
            if ident["identified"]:
                break
        inv["identification"] = ident
        if not ident["identified"]:
            raise Stop("rule_stop", "candidate not identified as Normal_BG from the hosted sizes")
        inv["targets"] = {str(z): ident["match"][str(z)] for z in TARGET_Z}
        for d in inv["targets"].values():
            inv["objects"] += [_obj(e) for e in listed_objects[d]]
        for d in others:
            if client.used >= REST_BUDGET:
                inv["partial"].append(dict(where=d, listing="folder", note="not listed: budget"))
                continue
            st, items, note = client.listing(d)
            objs = [_obj(e) for e in items if "name" in e]
            inv["objects"] += objs
            inv["folders"][d] = dict(rd=None, listing=st, objects=len(objs),
                                     bytes=sum(o["bytes"] for o in objs) if st == "complete" and
                                     all(o["bytes"] is not None for o in objs) else None, note=note)
            if inv["folders"][d]["bytes"] is None:
                inv["partial"].append(dict(where=d, listing="folder", note=note or "object size unresolved"))
        client.check_stage()                           # no certification after the stage deadline
    except Stop as s:
        inv["state"], inv["reason"] = s.state, s.reason
    except Exception as e:                             # never leave the record without an outcome
        inv["state"], inv["reason"] = "error_stop", f"unexpected {type(e).__name__} in traversal"
    inv["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    inv["bytes_counted"], inv["attempts"] = client.used, client.attempts
    inv["complete_inventory"] = inv["state"] == "complete" and not inv["partial"]
    return inv


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    client = SwiftClient()
    inv = inventory(client)
    base.write_outputs(args.out, inv, client.log)
    print(json.dumps({k: inv[k] for k in ("state", "reason", "candidate", "complete_inventory",
                                          "bytes_counted", "attempts")}))
    return 0 if inv["state"] == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
