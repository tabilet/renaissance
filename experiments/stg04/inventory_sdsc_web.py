"""STG-04 step A1, amendments 2 and 3: a metadata-only inventory of the SDSC Cloud copy from its
public web listings.

Contract: docs/drafts/stg04-data-read-plan.md §3.1b and §3.1c (draft 13). Amendment 2's run
(record db2d0a0) stopped at the candidate step: the Data/ page has two folders whose names start
"normal" (Normal_region/ and Normal_region1/) and none named Normal_BG. Amendment 3 reads both. Amendment 1 (§3.1a) stopped on
its first request (record a8f8768) with one HTTP 301 and no Location recorded. That is consistent
with Swift's staticweb middleware, which redirects an anonymous container request without a
trailing slash and, if web listings are on, answers the slash path with an HTML listing; the log
cannot show the destination or that anonymous JSON listings are closed. This amendment reads such
HTML listings instead.

Requests: HTTP GET on one HTTPS host of
  https://cloud.sdsc.edu/info                    (once, first: the advertised listing limit)
  https://cloud.sdsc.edu/v1/AUTH_normanlab/Renaissance/Data/<folder path>/
with no query string. No object is requested by name, but staticweb serves an object stored under
the requested folder path itself, or a configured index object, in place of a listing: such
content may be received (counted against the allowance) before the client can recognize it. A
response whose type is not text/html stops the stage at its headers; one carrying object headers
is ended at its headers (logged "object_headers", no further body read) and its page counts as
inconsistent. An HTML response without those headers is read in full (up to the remaining
allowance) even if it then fails to parse. No page content is saved, only the parsed rows. The transport is the reviewed A1 client
(inventory.Client): one shared 50,000,000-byte allowance on every byte read after TLS decryption,
deadlines on every blocking step, no redirect followed, compressed bodies only when complete.

What a page gives, from Swift's staticweb source: one backend listing with delimiter "/" and no
limit or marker (so at most the cluster's container_listing_limit rows, cut without notice); folder
rows first, then object rows, each in byte order; an object's size as Swift's human_readable()
(for example "26Mi"), so each size is known only as an exact interval of bytes; its last-modified
time without a zone. No hash.

Steps:
 1. Read the Data/ page. The candidates are the one folder named Normal_BG (ignoring case and
    punctuation); failing that, every folder whose name starts with "normal", if there are one
    or two; otherwise rule_stop. Only if that first request is refused (HTTP 401, 403 or 404) is
    the candidate the path seen on a public page, Data/Normal_region1/.
 2. For each candidate in page order: read its page (RD#### folders, other folders, files), then
    every RD folder's page, highest number first. The 40,000,000-byte start threshold is shared
    equally: a candidate starts no page once its own pages have counted 40,000,000 / n bytes
    (n candidates). Each folder's total is an interval [sum of lower bounds, sum of upper bounds].
    A cut or inconsistent page, an unresolved size or a spent share stops that candidate only
    (state "stopped" with its reason) at once, without reading its lower RD folders (draft 12);
    the next candidate is still read. A page already started can end past the share.
 3. Propose an identification for each candidate (diagnostic only, below). A folder fits a hosted output when its interval meets that output's printed size,
    widened by the print rounding (0.005) and 0.1 %, under one unit convention (GB or GiB) for all
    eight. A candidate has a unique fit only when exactly one assignment of the eight hosted
    outputs to its RD folders fits, with RD numbers rising as redshift falls, and every RD folder
    was read without a cut or unresolved size.
 4. Stop (rule_stop): no page can be shown to be exhaustive, so each fit is recorded only as
    diagnostic_unique_fit, diagnostic_match and diagnostic_targets (the proposed mapping), with
    identified false, no targets and complete_inventory false. diagnostic_fits lists the
    candidates with a unique fit; two such candidates are noted. Every RD folder's row count and
    interval is kept. candidate_outcomes gives one line for every chosen folder (a unique fit, no
    fit, no unique fit, stopped, interrupted or not read), so a fit in one folder is always
    reported beside the other folder's result.
 5. A stage-wide stop under §2 (an HTTP error, a non-HTML page, the ceiling) still ends the stage.
    The candidate being read is then recorded "interrupted", with that reason and no
    identification, and any candidate not yet started "not_read" (draft 12).
 6. Every RD page record keeps its subfolder names (as validated on that page; no child page is
    requested), the names of objects with unresolved sizes (first 50, with the count) and a
    "blocking" list of causes (page cut or inconsistent, nested folders, unresolved sizes),
    separate from the coverage note; the stopping reason and the partial entry name them
    (draft 13).

Coverage: /info's container_listing_limit is recorded as the advertised limit L. It is what the
proxy publishes, not evidence that a page is exhaustive (the backend may apply a lower limit).
A page with more than L rows is inconsistent, exactly L rows is cut (partial, no total), and any
other page is "unverified": its rows are recorded and used only for the diagnostic. Without L
every page is "unverified". A row count that is a nonzero multiple of 1,000 adds a warning note.
Object records are kept for the top level only.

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
IDENT_BUDGET = 40_000_000        # start threshold for candidate and RD pages, shared equally
MAX_CANDIDATES = 2               # normal* folders read when none is named Normal_BG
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

    listing_limit = None               # advertised by /info; None until read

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
        signs = [h for h in headers if h in OBJECT_HEADERS or h.startswith("x-object-meta-")]
        if signs:
            entry["object_headers"] = signs
            raise base.Refused("object_headers", "response carries object headers: " + ", ".join(signs))

    def _parse(self, headers, raw, path, entry):
        if path == INFO_PATH:
            return super()._parse(headers, raw, path, entry)
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            entry["outcome"] = "bad_text"
            raise Stop("error_stop", f"listing is not UTF-8: {path}")

    def read_limit(self, inv):
        """Read /info once for the advertised container_listing_limit. A refusal or bad document
        leaves it unknown; a cap, time or request stop ends the stage as usual. Coverage is never
        verified in this amendment: nothing shows that a page holds every row."""
        try:
            doc, _ = self.get("info", {})
        except Stop as s:
            if s.state != "error_stop":
                raise
            inv["coverage"] = dict(verified=False, advertised_limit=None, note=f"/info not usable: {s.reason}")
            return
        sw = doc.get("swift") if isinstance(doc, dict) else None
        lim = sw.get("container_listing_limit") if isinstance(sw, dict) else None
        if isinstance(lim, int) and not isinstance(lim, bool) and lim > 0:
            self.listing_limit = lim
            inv["coverage"] = dict(verified=False, advertised_limit=lim,
                                   note="advertised by /info; not evidence that a page is exhaustive")
        else:
            inv["coverage"] = dict(verified=False, advertised_limit=None, note="/info has no container_listing_limit")

    def page(self, prefix):
        """(state, entries, note) for one folder page. States: unverified (fewer rows than the
        advertised limit, or no limit known: rows usable only for the diagnostic), cut (rows
        equal the limit), inconsistent (a malformed page, rows beyond the limit, or a response
        ended at its object headers), with the rows validated so far."""
        text, _ = self.get("page", {"prefix": prefix})
        if isinstance(text, base.Refused):
            return "inconsistent", [], text.note
        try:
            out = parse_page(text, prefix)
        except PageError as e:
            return "inconsistent", e.rows, str(e)
        warn = f"; {len(out)} rows is a multiple of {CUT_STEP}" if out and len(out) % CUT_STEP == 0 else ""
        lim = self.listing_limit
        if lim is None:
            return "unverified", out, "listing limit unknown" + warn
        if len(out) > lim:
            return "inconsistent", out, f"{len(out)} rows exceed the advertised limit {lim}" + warn
        if len(out) == lim:
            return "cut", out, f"{len(out)} rows equal the advertised limit {lim}" + warn
        return "unverified", out, f"below the advertised limit {lim}" + warn


def _norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _obj(e):
    return dict(name=e["name"], size_text=e["size_text"], bytes_min=e["bytes_min"],
                bytes_max=e["bytes_max"], last_modified=e["last_modified"],
                role_provisional=base.role(e["name"].rsplit("/", 1)[-1]))


def choose_candidates(client, inv):
    """The folders to read, and why: the one folder named Normal_BG; failing that, every folder
    whose name starts with "normal", if there are 1 to MAX_CANDIDATES; otherwise rule_stop."""
    try:
        st, top, note = client.page(ROOT)
    except Stop as s:
        if s.state == "error_stop" and re.match(r"HTTP (401|403|404) ", s.reason):
            inv["notes"].append(f"Data/ page refused ({s.reason}); fixed candidate used")
            return [FALLBACK], "fallback"
        raise
    runs = [e["subdir"] for e in top if "subdir" in e]
    inv["run_folders_seen"] = runs
    if st != "unverified":
        inv["partial"].append(dict(where=ROOT, listing="run_folders", note=note))
        raise Stop("rule_stop", f"Data/ page {st}: {note}")
    by_name = [d for d in runs if _norm(d[len(ROOT):]) == "normalbg"]
    if len(by_name) == 1:
        return by_name, "name"
    normal = [d for d in runs if _norm(d[len(ROOT):]).startswith("normal")]
    if not by_name and 1 <= len(normal) <= MAX_CANDIDATES:
        return normal, "normal* folders" if len(normal) > 1 else "only normal* folder"
    raise Stop("rule_stop", f"no candidate set: {len(by_name)} named Normal_BG, {len(normal)} normal* "
                            f"(at most {MAX_CANDIDATES} are read)")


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


MAX_NAMES = 50                   # unresolved object names kept per RD folder (the count is always kept)


def blocking_causes(st, note, subs, unresolved):
    """Why an RD page gives no usable total, each cause on its own and apart from the coverage
    note (draft 13): a cut or inconsistent page, nested folders (named), unresolved sizes."""
    out = []
    if st != "unverified":
        out.append(f"page {st}: {note}")
    if subs:
        out.append(f"{len(subs)} nested folder{'s' if len(subs) > 1 else ''}: " + ", ".join(subs))
    if unresolved:
        out.append(f"{len(unresolved)} object size{'s' if len(unresolved) > 1 else ''} unresolved")
    return out


class _CandidateStop(Exception):
    """Ends the reading of one candidate; the next candidate is still read."""


def read_candidate(client, inv, cand, share):
    """Read one candidate's page and every RD page (highest first), starting none once `share`
    bytes have been counted since this candidate began; then the diagnostic fit."""
    c = dict(path=cand, state="reading", reason=None, outcome=None, top_objects=[], rd_folders=[], other_folders=[],
             folders={}, identification=None, bytes_start=client.used, budget_share=share)
    inv["candidates"].append(c)
    try:
        st, top, note = client.page(cand)
        if st != "unverified":
            inv["partial"].append(dict(where=cand, listing="candidate", note=note))
            raise _CandidateStop(f"candidate page {st}: {note}")
        subdirs = [e["subdir"] for e in top if "subdir" in e]
        for e in top:
            if "name" in e:
                o = _obj(e)
                c["top_objects"].append(o)
                if o["bytes_min"] is None:
                    inv["partial"].append(dict(where=o["name"], listing="object_size", note="size unresolved"))
        rds = sorted(((int(RD.match(d[len(cand):]).group(1)), d) for d in subdirs if RD.match(d[len(cand):])),
                     reverse=True)
        c["rd_folders"] = [d for _, d in rds]
        c["other_folders"] = [d for d in subdirs if not RD.match(d[len(cand):])]
        for n, d in rds:
            if client.used - c["bytes_start"] >= share:
                raise _CandidateStop("budget share spent before every RD folder was read")
            st, items, note = client.page(d)
            objs = [e for e in items if "name" in e]
            subs = [e["subdir"] for e in items if "subdir" in e]       # names validated on this page
            unresolved = [e["name"] for e in objs if e["bytes_min"] is None]
            blocking = blocking_causes(st, note, subs, unresolved)
            ok = not blocking
            c["folders"][d] = dict(rd=n, listing=st, objects=len(objs), subfolders=len(subs),
                                   subfolder_names=subs, unresolved_objects=unresolved[:MAX_NAMES],
                                   unresolved_count=len(unresolved), blocking=blocking,
                                   bytes_min=sum(e["bytes_min"] for e in objs) if ok else None,
                                   bytes_max=sum(e["bytes_max"] for e in objs) if ok else None, note=note)
            if not ok:
                inv["partial"].append(dict(where=d, listing="rd_folder", blocking=blocking, note=note))
                # a fit is already impossible; stop here so no later page can cost the other folder
                raise _CandidateStop(f"an RD folder has no total ({d}: {'; '.join(blocking)}), so no "
                                     "identification can be proposed; lower RD folders not read")
        ident = identify(c["folders"])
        # visible rows only: a unique fit is a proposed mapping for review, never an identification
        m = ident["match"]
        ident.update(diagnostic_unique_fit=ident["identified"], diagnostic_match=m,
                     diagnostic_targets={str(z): m[str(z)] for z in TARGET_Z} if m else None,
                     identified=False, provisional=None, match=None,
                     note="coverage unverified: diagnostic among visible rows only")
        c["identification"] = ident
        c["state"] = "diagnostic"
    except _CandidateStop as e:
        c["state"], c["reason"] = "stopped", str(e)
    except Stop as e:
        # a stage-wide stop (§2) part-way through: this folder's comparison did not happen
        c["state"], c["reason"], c["identification"] = "interrupted", f"stage stopped: {e.state}: {e.reason}", None
        raise
    finally:
        c["bytes_counted"] = client.used - c.pop("bytes_start")


def outcome(c):
    """One line per candidate, so a fit in one folder is always reported beside the other's result."""
    if c["state"] != "diagnostic":
        return f'{c["state"]}: {c["reason"]}'
    i = c["identification"]
    if i["diagnostic_unique_fit"]:
        return "diagnostic unique fit (proposed mapping only, not an identification)"
    counts = {u: t["assignments"] for u, t in i["tried"].items()}
    if all(n == 0 for n in counts.values()):
        return "no fit"
    return "no unique fit: assignments " + ", ".join(f"{u} {n}" for u, n in counts.items())


def close_candidates(inv):
    """Every chosen folder gets an entry and an outcome, including those a stage stop left unread."""
    seen = {c["path"] for c in inv["candidates"]}
    for p in inv["candidate_paths"]:
        if p not in seen:
            inv["candidates"].append(dict(path=p, state="not_read", outcome=None, top_objects=[], rd_folders=[],
                                          other_folders=[], folders={}, identification=None, budget_share=None,
                                          bytes_counted=0, reason="stage stopped before this folder was read"))
    for c in inv["candidates"]:
        if c["state"] == "reading":          # left by an unexpected error
            c["state"], c["reason"], c["identification"] = "interrupted", f"stage stopped: {inv['state']}", None
        c["outcome"] = outcome(c)
    inv["candidate_outcomes"] = {c["path"]: c["outcome"] for c in inv["candidates"]}
    inv["diagnostic_fits"] = [c["path"] for c in inv["candidates"]
                              if c["state"] == "diagnostic" and c["identification"]["diagnostic_unique_fit"]]
    if len(inv["diagnostic_fits"]) > 1:
        inv["notes"].append("more than one candidate has a unique diagnostic fit")


def inventory(client):
    inv = dict(schema_version=2, amendment="A1 amendment 3 (SDSC Cloud web listings, normal* folders)",
               host=client.host, container=CONTAINER_PATH, root=ROOT, cap_bytes=client.cap,
               started_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               state="complete", reason=None, run_folders_seen=[], candidate_paths=[], candidate_by=None,
               candidates=[], candidate_outcomes={}, diagnostic_fits=[], targets=None, partial=[], notes=[], coverage=None,
               size_note="sizes are intervals: the listing prints Swift human_readable() values",
               reference=dict(source="rensimlab.github.io/simulations/normal_bg.html (2026-12-14)",
                              hosted=[dict(z=z, size=s) for z, s in RSL_HOSTED]),
               transport_note=base.TRANSPORT_NOTE)
    try:
        client.read_limit(inv)
        inv["partial"].append(dict(where="all pages", listing="coverage",
                                   note="no page is shown to be exhaustive: coverage unverified"))
        cands, by = choose_candidates(client, inv)
        inv["candidate_paths"], inv["candidate_by"] = cands, by
        share = IDENT_BUDGET // len(cands)
        for cand in cands:
            read_candidate(client, inv, cand, share)
        client.check_stage()
        raise Stop("rule_stop", "listing coverage unverified: identification is diagnostic only")
    except Stop as s:
        inv["state"], inv["reason"] = s.state, s.reason
    except Exception as e:
        inv["state"], inv["reason"] = "error_stop", f"unexpected {type(e).__name__} in traversal"
    close_candidates(inv)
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
    summary = {k: inv[k] for k in ("state", "reason", "candidate_paths", "complete_inventory",
                                   "bytes_counted", "attempts")}
    summary["candidates"] = [dict(path=c["path"], state=c["state"], outcome=c["outcome"],
                                  rd_folders=len(c["rd_folders"]), rd_pages_read=len(c["folders"]))
                             for c in inv["candidates"]]
    print(json.dumps(summary))
    return 0 if inv["state"] == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
