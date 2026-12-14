"""STG-04 step A1, amendment 2: a metadata-only inventory of the SDSC Cloud copy from its public
web listings.

Contract: docs/drafts/stg04-data-read-plan.md §3.1b (draft 9). Amendment 1 (§3.1a) stopped on
its first request (record a8f8768) with one HTTP 301 and no Location recorded. That is consistent
with Swift's staticweb middleware, which redirects an anonymous container request without a
trailing slash and, if web listings are on, answers the slash path with an HTML listing; the log
cannot show the destination or that anonymous JSON listings are closed. This amendment reads such
HTML listings instead.

Requests: HTTP GET on one HTTPS host of
  https://cloud.sdsc.edu/info                    (once, first: the cluster's listing limit)
  https://cloud.sdsc.edu/v1/AUTH_normanlab/Renaissance/Data/<folder path>/
with no query string. No object is requested by name, but staticweb serves an object stored under
the requested folder path itself, or a configured index object, in place of a listing: such
content may be received (counted against the allowance) before the client can recognize it. A
response whose type is not text/html is refused at its headers; one carrying object headers is
recorded and not used. No page content is saved, only the parsed rows. The transport is the reviewed A1 client
(inventory.Client): one shared 50,000,000-byte allowance on every byte read after TLS decryption,
deadlines on every blocking step, no redirect followed, compressed bodies only when complete.

What a page gives, from Swift's staticweb source: one backend listing with delimiter "/" and no
limit or marker (so at most the cluster's container_listing_limit rows, cut without notice); folder
rows first, then object rows, each in byte order; an object's size as Swift's human_readable()
(for example "26Mi"), so each size is known only as an exact interval of bytes; its last-modified
time without a zone. No hash.

Steps:
 1. Read the Data/ page. The candidate is the one folder named Normal_BG (ignoring case and
    punctuation); failing that, the one folder whose name starts with "normal"; otherwise
    rule_stop. Only if that first request is refused (HTTP 401, 403 or 404) is the candidate the
    path seen on a public page, Data/Normal_region1/.
 2. Read the candidate's page: RD#### folders, other folders, files.
 3. Read every RD folder's page, highest number first, starting none once 40,000,000 bytes have
    been counted. Each folder's total is an interval [sum of lower bounds, sum of upper bounds].
 4. Identify (diagnostic only unless coverage is verified, below). A folder fits a hosted output when its interval meets that output's printed size,
    widened by the print rounding (0.005) and 0.1 %, under one unit convention (GB or GiB) for all
    eight. The candidate is provisionally Normal_BG only when exactly one assignment of the eight
    hosted outputs to listed RD folders fits, with RD numbers rising as redshift falls, and every
    RD folder was read without a cut or unresolved size. Otherwise rule_stop.
 5. Read the candidate's other folders, starting none once 45,000,000 bytes have been counted.

Coverage: /info's container_listing_limit L, when the request succeeds and gives a positive
integer, is the evidence of the effective limit. A page with fewer than L rows is complete; L rows
is cut (partial, no total); more than L is inconsistent. Without L every page is "unverified":
the inventory records the visible rows, complete_inventory is false, and any unique fit is kept as
a diagnostic only, never as an identification. A row count that is a nonzero multiple of 1,000 is
noted as a warning either way. Object records are kept for the four target outputs (z = 22, 18, 16, 15), the
other folders and the top level; other RD folders keep their totals.

Usage (on yixin, after Dots' acceptance and Peter's approval):
    python -m experiments.stg04.inventory_sdsc_web --out DIR
"""
import argparse
import html
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote

from experiments.stg04 import inventory as base
from experiments.stg04.inventory import Stop

HOST = "cloud.sdsc.edu"
CONTAINER_PATH = "/v1/AUTH_normanlab/Renaissance"
ROOT = "Data/"
FALLBACK = "Data/Normal_region1/"
TOLERANCE = 0.001
PRINT_HALF_STEP = 0.005          # the site prints sizes to two decimals
IDENT_BUDGET = 40_000_000
REST_BUDGET = 45_000_000
CUT_STEP = 1000                  # a row count that is a nonzero multiple of this is noted as a warning
INFO_PATH = "/info"
OBJECT_HEADERS = ("etag", "x-object-manifest", "x-static-large-object")   # and x-object-meta-*
RSL_HOSTED = ((22.0, 109.54), (18.0, 119.46), (16.0, 128.05), (15.0, 133.78),
              (14.0, 140.57), (12.5, 153.20), (12.0, 158.26), (11.9, 159.24))
TARGET_Z = (22.0, 18.0, 16.0, 15.0)
UNITS = (("GB", 10**9), ("GiB", 2**30))
RD = re.compile(r"^RD(\d{4})/$")
SIZE = re.compile(r"^(\d+)([KMGTPEZY]i)?$")
PROVISIONAL_NOTE = ("provisional: a size match does not certify run identity, exact epochs or identical "
                    "contents; independent run provenance and output times from permitted metadata are "
                    "required before scientific use")

# -- Swift's human_readable(), copied from swift/common/utils (Apache 2.0), and its exact inverse


def human_readable(value, rnd=round):
    value = float(value)
    index = -1
    suffixes = 'KMGTPEZY'
    while value >= 1024 and index + 1 < len(suffixes):
        index += 1
        value = rnd(value / 1024)
    if index == -1:
        return '%d' % value
    return '%d%si' % (rnd(value), suffixes[index])


def _round_half_up(x):
    """Python 2's round() for nonnegative values, as an older Swift on Python 2 would print."""
    return float(math.floor(x + 0.5))


def _key(text):
    m = SIZE.match(text)
    return (-1 if not m.group(2) else "KMGTPEZY".index(m.group(2)[0]), int(m.group(1)))


def _bounds(text, rnd):
    k = _key(text)
    lo, hi = 0, 2**90
    while lo < hi:                                  # least b with key(b) >= k
        mid = (lo + hi) // 2
        if _key(human_readable(mid, rnd)) < k:
            lo = mid + 1
        else:
            hi = mid
    low = lo
    if human_readable(low, rnd) != text:
        return None
    lo, hi = low, 2**90
    while lo < hi:                                  # greatest b with key(b) <= k
        mid = (lo + hi + 1) // 2
        if _key(human_readable(mid, rnd)) > k:
            hi = mid - 1
        else:
            lo = mid
    return low, lo


def size_bounds(text):
    """The least and greatest byte counts that human_readable() prints as `text`, under Python 3's
    and Python 2's rounding (each is monotone in the byte count, so each set is one interval; the
    result covers both). None if no byte count prints as `text`."""
    if not isinstance(text, str) or not SIZE.match(text):
        return None
    got = [b for b in (_bounds(text, round), _bounds(text, _round_half_up)) if b]
    if not got:
        return None
    return min(b[0] for b in got), max(b[1] for b in got)


# -- the staticweb page

ROW = re.compile(r"<tr\b[^>]*>.*?</tr>", re.S)
SUBDIR_ROW = re.compile(r'^<tr class="item subdir">\s*<td class="colname"><a href="(?:\./)?([^"]*)">([^<]*)</a></td>\s*'
                        r'<td class="colsize">&nbsp;</td>\s*<td class="coldate">&nbsp;</td>\s*</tr>$')
OBJECT_ROW = re.compile(r'^<tr class="item(?: [^"]*)?">\s*<td class="colname"><a href="(?:\./)?([^"]*)">([^<]*)</a></td>\s*'
                        r'<td class="colsize">([^<]*)</td>\s*<td class="coldate">([^<]*)</td>\s*</tr>$')
PARENT_ROW = re.compile(r'^<tr id="parent" class="item">\s*<td class="colname"><a href="\.\./">\.\./</a></td>\s*'
                        r'<td class="colsize">&nbsp;</td>\s*<td class="coldate">&nbsp;</td>\s*</tr>$')
HEADING_ROW = re.compile(r'^<tr id="heading">\s*<th class="colname">Name</th>\s*<th class="colsize">Size</th>\s*'
                         r'<th class="coldate">Date</th>\s*</tr>$')


class PageError(Exception):
    def __init__(self, msg, rows=()):
        super().__init__(msg)
        self.rows = list(rows)       # rows validated before the error, in page order


def parse_page(text, prefix):
    """Rows of one staticweb listing page: [{'subdir': prefix+name}] then
    [{'name': prefix+name, 'size_text', 'bytes_min', 'bytes_max', 'last_modified'}].
    Raises PageError for anything that is not exactly that page."""
    if text.count('<table id="listing">') != 1 or text.count("</table>") != 1:
        raise PageError("not one listing table")
    table = text[text.index('<table id="listing">'):text.index("</table>")]
    rows = ROW.findall(table)
    inner = ROW.sub("", table[len('<table id="listing">'):])
    if inner.strip():
        raise PageError("text outside rows")
    if not rows or not HEADING_ROW.match(rows[0]):
        raise PageError("no heading row")
    rows = rows[1:]
    if rows and PARENT_ROW.match(rows[0]):
        rows = rows[1:]
    out, seen_object = [], False
    last = {"subdir": None, "name": None}
    for r in rows:
        m = SUBDIR_ROW.match(r)
        if m:
            if seen_object:
                raise PageError("folder row after an object row", out)
            href, label = unquote(m.group(1)), html.unescape(m.group(2))
            if href != label or not label.endswith("/") or "/" in label[:-1] or label in ("/", "./", "../"):
                raise PageError(f"bad folder row: {label!r}", out)
            key = (prefix + label).encode()
            if last["subdir"] is not None and key <= last["subdir"]:
                raise PageError("names not increasing", out)
            last["subdir"] = key
            out.append({"subdir": prefix + label})
            continue
        m = OBJECT_ROW.match(r)
        if m:
            seen_object = True
            href, label = unquote(m.group(1)), html.unescape(m.group(2))
            if href != label or not label or "/" in label:
                raise PageError(f"bad object row: {label!r}", out)
            key = (prefix + label).encode()
            if last["name"] is not None and key <= last["name"]:
                raise PageError("names not increasing", out)
            last["name"] = key
            b = size_bounds(m.group(3))
            out.append({"name": prefix + label, "size_text": m.group(3),
                        "bytes_min": b[0] if b else None, "bytes_max": b[1] if b else None,
                        "last_modified": html.unescape(m.group(4))})
            continue
        raise PageError("unrecognized row", out)
    return out


class WebClient(base.Client):
    """The reviewed A1 transport, reading staticweb listing pages under Data/."""

    def __init__(self, host=HOST, *, scheme="https", port=None, _test_server=False, **kw):
        if not _test_server and (scheme != "https" or host != HOST or port not in (None, 443)):
            raise ValueError("A1 (SDSC web listings) runs only over HTTPS to " + HOST)
        super().__init__(host, scheme=scheme, port=port, _test_server=True, **kw)

    listing_limit = None               # from /info; None until read
    last_object_headers = ()

    def path(self, kind, params, item_id=None):
        if kind == "info" and not params and item_id is None:
            return INFO_PATH
        if kind != "page" or item_id is not None or set(params) != {"prefix"}:
            raise Stop("rule_stop", f"request not allowed: {kind} {sorted(params)}")
        p = params["prefix"]
        if not isinstance(p, str) or not p.startswith(ROOT) or not p.endswith("/"):
            raise Stop("rule_stop", f"prefix outside {ROOT}: {p!r}")
        parts = p[:-1].split("/")
        if any(s in ("", ".", "..") for s in parts) or any(c in p for c in "?#\\") or \
                any(ord(c) < 33 or ord(c) == 127 for c in p):
            raise Stop("rule_stop", f"prefix not a plain folder path: {p!r}")
        return CONTAINER_PATH + "/" + quote(p, safe="/")

    def _check_headers(self, headers, path, entry):
        ctype = headers.get("content-type", "").split(";")[0].strip().lower()
        if path == INFO_PATH:
            if ctype != "application/json":
                entry["outcome"] = "not_json"
                raise Stop("error_stop", f"/info is not JSON ({ctype or 'no type'})")
            return
        if ctype != "text/html":
            entry["outcome"] = "not_a_listing"
            raise Stop("error_stop", f"not an HTML listing ({ctype or 'no type'}): {path}")
        signs = tuple(h for h in headers if h in OBJECT_HEADERS or h.startswith("x-object-meta-"))
        self.last_object_headers = signs
        if signs:
            entry["object_headers"] = list(signs)

    def _parse(self, headers, raw, path, entry):
        if path == INFO_PATH:
            return super()._parse(headers, raw, path, entry)
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            entry["outcome"] = "bad_text"
            raise Stop("error_stop", f"listing is not UTF-8: {path}")

    def read_limit(self, inv):
        """Read /info once for container_listing_limit. A refusal or bad document leaves the limit
        unknown; a cap, time or request stop ends the stage as usual."""
        try:
            doc, _ = self.get("info", {})
        except Stop as s:
            if s.state != "error_stop":
                raise
            inv["coverage"] = dict(verified=False, limit=None, note=f"/info not usable: {s.reason}")
            return
        sw = doc.get("swift") if isinstance(doc, dict) else None
        lim = sw.get("container_listing_limit") if isinstance(sw, dict) else None
        if isinstance(lim, int) and not isinstance(lim, bool) and lim > 0:
            self.listing_limit = lim
            inv["coverage"] = dict(verified=True, limit=lim, note="limit from /info")
        else:
            inv["coverage"] = dict(verified=False, limit=None, note="/info has no container_listing_limit")

    def page(self, prefix):
        """(state, entries, note) for one folder page. States: complete (fewer rows than the known
        limit), unverified (limit unknown), cut (rows equal the limit), inconsistent (a malformed
        page, rows beyond the limit, or object headers), with the rows validated so far."""
        self.last_object_headers = ()
        text, _ = self.get("page", {"prefix": prefix})
        if self.last_object_headers:
            return "inconsistent", [], "response carries object headers: " + ", ".join(self.last_object_headers)
        try:
            out = parse_page(text, prefix)
        except PageError as e:
            return "inconsistent", e.rows, str(e)
        warn = f"; {len(out)} rows is a multiple of {CUT_STEP}" if out and len(out) % CUT_STEP == 0 else ""
        lim = self.listing_limit
        if lim is None:
            return "unverified", out, "listing limit unknown" + warn
        if len(out) > lim:
            return "inconsistent", out, f"{len(out)} rows exceed the listing limit {lim}" + warn
        if len(out) == lim:
            return "cut", out, f"{len(out)} rows equal the listing limit {lim}" + warn
        return "complete", out, (warn[2:] or None)


def _norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _obj(e):
    return dict(name=e["name"], size_text=e["size_text"], bytes_min=e["bytes_min"],
                bytes_max=e["bytes_max"], last_modified=e["last_modified"],
                role_provisional=base.role(e["name"].rsplit("/", 1)[-1]))


def choose_candidate(client, inv):
    try:
        st, top, note = client.page(ROOT)
    except Stop as s:
        if s.state == "error_stop" and re.match(r"HTTP (401|403|404) ", s.reason):
            inv["notes"].append(f"Data/ page refused ({s.reason}); fixed candidate used")
            return FALLBACK, "fallback"
        raise
    runs = [e["subdir"] for e in top if "subdir" in e]
    inv["run_folders_seen"] = runs
    if st not in ("complete", "unverified"):
        inv["partial"].append(dict(where=ROOT, listing="run_folders", note=note))
        raise Stop("rule_stop", f"Data/ page {st}: {note}")
    by_name = [d for d in runs if _norm(d[len(ROOT):]) == "normalbg"]
    if len(by_name) == 1:
        return by_name[0], "name"
    normal = [d for d in runs if _norm(d[len(ROOT):]).startswith("normal")]
    if not by_name and len(normal) == 1:
        return normal[0], "only normal* folder"
    raise Stop("rule_stop", f"no unique candidate: {len(by_name)} named Normal_BG, {len(normal)} normal*")


def assignments(folders, unit, limit=2):
    """Order-preserving assignments of the eight hosted outputs (redshift falling) to RD folders
    (number rising) whose byte interval meets the widened printed size. Returns up to `limit`."""
    rds = sorted((f["rd"], d, f["bytes_min"], f["bytes_max"]) for d, f in folders.items())
    windows = [((s - PRINT_HALF_STEP) * unit * (1 - TOLERANCE), (s + PRINT_HALF_STEP) * unit * (1 + TOLERANCE))
               for _, s in RSL_HOSTED]
    fits = [[i for i, (_, _, lo, hi) in enumerate(rds) if lo <= w_hi and hi >= w_lo] for w_lo, w_hi in windows]
    found = []

    def walk(k, after, chosen):
        if len(found) >= limit:
            return
        if k == len(RSL_HOSTED):
            found.append([rds[i][1] for i in chosen])
            return
        for i in fits[k]:
            if i > after:
                walk(k + 1, i, chosen + [i])
    walk(0, -1, [])
    return found, [len(f) for f in fits]


def identify(folders):
    rec = dict(identified=False, provisional=None, unit=None, match=None, tolerance=TOLERANCE,
               print_half_step=PRINT_HALF_STEP, tried={})
    distinct = {}
    for unit, u in UNITS:
        found, counts = assignments(folders, u)
        rec["tried"][unit] = dict(assignments=len(found) if len(found) < 2 else "2 or more",
                                  folders_fitting_each=dict(zip((str(z) for z, _ in RSL_HOSTED), counts)))
        for a in found:
            distinct.setdefault(tuple(a), []).append(unit)
    if len(distinct) == 1:
        (match, units), = distinct.items()
        if all(rec["tried"][u]["assignments"] == 1 for u in units):
            rec.update(identified=True, provisional=True, unit="/".join(units),
                       match={str(z): d for (z, _), d in zip(RSL_HOSTED, match)}, note=PROVISIONAL_NOTE)
    return rec


def inventory(client):
    inv = dict(schema_version=1, amendment="A1 amendment 2 (SDSC Cloud web listings)", host=client.host,
               container=CONTAINER_PATH, root=ROOT, cap_bytes=client.cap,
               started_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               state="complete", reason=None, run_folders_seen=[], candidate=None,
               candidate_by=None, top_objects=[], rd_folders=[], other_folders=[], folders={},
               objects=[], identification=None, targets=None, partial=[], notes=[], coverage=None,
               size_note="sizes are intervals: the listing prints Swift human_readable() values",
               reference=dict(source="rensimlab.github.io/simulations/normal_bg.html (2026-12-14)",
                              hosted=[dict(z=z, size=s) for z, s in RSL_HOSTED]),
               transport_note=base.TRANSPORT_NOTE)
    try:
        client.read_limit(inv)
        if not inv["coverage"]["verified"]:
            inv["partial"].append(dict(where="all pages", listing="coverage",
                                       note="listing limit unknown: coverage unverified"))
        cand, by = choose_candidate(client, inv)
        inv["candidate"], inv["candidate_by"] = cand, by
        st, top, note = client.page(cand)
        if st not in ("complete", "unverified"):
            inv["partial"].append(dict(where=cand, listing="candidate", note=note))
            raise Stop("rule_stop", f"candidate page {st}: {note}")
        subdirs = [e["subdir"] for e in top if "subdir" in e]
        for e in top:
            if "name" in e:
                o = _obj(e)
                inv["top_objects"].append(o)
                if o["bytes_min"] is None:
                    inv["partial"].append(dict(where=o["name"], listing="object_size", note="size unresolved"))
        rds = sorted(((int(RD.match(d[len(cand):]).group(1)), d) for d in subdirs if RD.match(d[len(cand):])),
                     reverse=True)
        others = [d for d in subdirs if not RD.match(d[len(cand):])]
        inv["rd_folders"] = [d for _, d in rds]
        inv["other_folders"] = others
        pages = {}
        for n, d in rds:
            if client.used >= IDENT_BUDGET:
                raise Stop("rule_stop", "identification budget spent before every RD folder was read")
            st, items, note = client.page(d)
            pages[d] = items
            objs = [e for e in items if "name" in e]
            ok = st in ("complete", "unverified") and all(e["bytes_min"] is not None for e in objs) and \
                not any("subdir" in e for e in items)
            inv["folders"][d] = dict(rd=n, listing=st, objects=len(objs), subfolders=sum("subdir" in e for e in items),
                                     bytes_min=sum(e["bytes_min"] for e in objs) if ok else None,
                                     bytes_max=sum(e["bytes_max"] for e in objs) if ok else None, note=note)
            if not ok:
                inv["partial"].append(dict(where=d, listing="rd_folder",
                                           note=note or "object size unresolved or nested folder"))
        if any(f["bytes_min"] is None for f in inv["folders"].values()):
            inv["identification"] = None
            raise Stop("rule_stop", "an RD folder has no total, so the identification cannot be checked")
        ident = identify(inv["folders"])
        inv["identification"] = ident
        if not inv["coverage"]["verified"]:
            # visible rows only: a unique fit is a diagnostic, never an identification
            ident.update(diagnostic_unique_fit=ident["identified"], diagnostic_match=ident["match"],
                         identified=False, provisional=None, match=None,
                         note="coverage unverified: diagnostic among visible rows only")
            raise Stop("rule_stop", "listing coverage unverified: no identification")
        if not ident["identified"]:
            raise Stop("rule_stop", "candidate not identified as Normal_BG from the hosted sizes")
        inv["targets"] = {str(z): ident["match"][str(z)] for z in TARGET_Z}
        for d in inv["targets"].values():
            inv["objects"] += [_obj(e) for e in pages[d] if "name" in e]
        for d in others:
            if client.used >= REST_BUDGET:
                inv["partial"].append(dict(where=d, listing="folder", note="not listed: budget"))
                continue
            st, items, note = client.page(d)
            objs = [_obj(e) for e in items if "name" in e]
            inv["objects"] += objs
            ok = st == "complete" and all(o["bytes_min"] is not None for o in objs)
            inv["folders"][d] = dict(rd=None, listing=st, objects=len(objs),
                                     subfolders=sum("subdir" in e for e in items),
                                     bytes_min=sum(o["bytes_min"] for o in objs) if ok else None,
                                     bytes_max=sum(o["bytes_max"] for o in objs) if ok else None, note=note)
            if not ok:
                inv["partial"].append(dict(where=d, listing="folder", note=note or "object size unresolved"))
            if any("subdir" in e for e in items):
                inv["partial"].append(dict(where=d, listing="folder", note="subfolders not read"))
        client.check_stage()
    except Stop as s:
        inv["state"], inv["reason"] = s.state, s.reason
    except Exception as e:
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
    client = WebClient()
    inv = inventory(client)
    base.write_outputs(args.out, inv, client.log)
    print(json.dumps({k: inv[k] for k in ("state", "reason", "candidate", "complete_inventory",
                                          "bytes_counted", "attempts")}))
    return 0 if inv["state"] == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
