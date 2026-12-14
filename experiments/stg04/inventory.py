"""STG-04 step A1: a metadata-only inventory of Renaissance Normal_BG on Girder.

Contract: docs/drafts/stg04-data-read-plan.md §3.1 (draft 3). Only HTTP GET to four Girder v1
list paths on one HTTPS host; no file content, no download, range or HEAD request; no redirect is
followed. Every encoded response-body byte read by this client, before any decompression,
including error bodies, partial bodies and retries, counts against one shared allowance
(50,000,000 bytes); each read asks for at most the remaining allowance, and the client stops at
exhaustion without probing for another byte. Response headers, TLS and chunk framing are not
counted, and transport buffers below this client may hold bytes it never reads.

Run (yixin only, after Peter's approval):  python -m experiments.stg04.inventory --out DIR
Writes DIR/inventory.json and DIR/inventory-log.json. Nothing else is written or sent.
"""
import argparse
import http.client
import json
import re
import socket
import sys
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

HOST = "girder.rensimlab.xyz"
TARGET = "normal_bg"            # unique collection name, compared case-insensitively
CAP = 50_000_000                # encoded response-body bytes
MAX_REQUESTS = 5000             # attempts, retries included
REQUEST_TIMEOUT = 30.           # seconds per attempt
TOTAL_TIME = 2*3600.            # seconds for the whole run
RETRY_WAITS = (5., 20.)         # at most two retries per request
PAGE = 500
MAX_DEPTH = 8                   # folders deeper than this are recorded but not listed
CHUNK = 65536
MAX_DECODED = 200_000_000       # refuse a compressed body that inflates past this

PATHS = {
    "collection": ("/api/v1/collection", {"limit", "offset", "sort"}),
    "folder": ("/api/v1/folder", {"parentType", "parentId", "limit", "offset", "sort"}),
    "item": ("/api/v1/item", {"folderId", "limit", "offset", "sort"}),
    "item_files": ("/api/v1/item/{id}/files", {"limit", "offset", "sort"}),
}
RETRYABLE = (ConnectionError, socket.timeout, TimeoutError, http.client.IncompleteRead,
             http.client.RemoteDisconnected, http.client.BadStatusLine)
TRANSPORT_NOTE = ("Counted: encoded response-body bytes read by this client, before decompression, "
                  "including error, partial and retried bodies. Not counted: response headers, TLS "
                  "records and chunk framing; socket, TLS and reader buffers may hold bytes beyond "
                  "the count that the client never reads.")

ROLES = (
    ("enzo_parameter", re.compile(r"^(DD|RD|RS|DS|ED)\d{4}$")),
    ("enzo_hierarchy", re.compile(r"\.hierarchy$")),
    ("enzo_boundary", re.compile(r"\.boundary(\.hdf)?$")),
    ("enzo_grid_cpu", re.compile(r"\.cpu\d+$")),
    ("enzo_other", re.compile(r"\.(harrays|memorymap|configure)$")),
    ("halo_catalogue", re.compile(r"(^halos_.*|^out_\d+\.list$|\.ascii$)", re.I)),
    ("merger_tree", re.compile(r"tree", re.I)),
)


class Stop(Exception):
    def __init__(self, state, reason):
        super().__init__(f"{state}: {reason}")
        self.state, self.reason = state, reason


class Retry(Exception):
    pass


def role(name):
    for r, rx in ROLES:
        if rx.search(name):
            return r
    return "unknown"


class Client:
    """GET-only Girder list client with one shared byte allowance."""

    def __init__(self, host=HOST, *, scheme="https", port=None, cap=CAP, max_requests=MAX_REQUESTS,
                 timeout=REQUEST_TIMEOUT, total_time=TOTAL_TIME, waits=RETRY_WAITS, chunk=CHUNK,
                 clock=time.monotonic, sleep=time.sleep, _test_server=False):
        if not _test_server and (scheme != "https" or host != HOST or port not in (None, 443)):
            raise ValueError("A1 runs only over HTTPS to " + HOST)
        self.host, self.scheme, self.port = host, scheme, port
        self.cap, self.used = cap, 0
        self.max_requests, self.attempts = max_requests, 0
        self.timeout, self.waits, self.chunk = timeout, tuple(waits), chunk
        self.clock, self.sleep = clock, sleep
        self.deadline = clock() + total_time
        self.items = set()            # item IDs discovered in scope
        self.log = []

    # -- request construction: only the allowlisted paths and parameters
    def path(self, kind, params, item_id=None):
        if kind not in PATHS:
            raise Stop("rule_stop", f"path kind not allowed: {kind}")
        base, allowed = PATHS[kind]
        extra = set(params) - allowed
        if extra:
            raise Stop("rule_stop", f"parameter not allowed for {kind}: {sorted(extra)}")
        if kind == "item_files":
            if item_id not in self.items:
                raise Stop("rule_stop", "item ID not discovered in scope")
            base = base.format(id=item_id)
        return base + ("?" + urlencode(sorted(params.items())) if params else "")

    def _conn(self):
        cls = http.client.HTTPSConnection if self.scheme == "https" else http.client.HTTPConnection
        return cls(self.host, self.port, timeout=self.timeout)

    def _attempt(self, path, n):
        if self.attempts >= self.max_requests:
            raise Stop("limit_stop", "request limit reached")
        now = self.clock()
        if now >= self.deadline:
            raise Stop("limit_stop", "time limit reached")
        if self.used >= self.cap:
            raise Stop("cap_stop", "byte allowance exhausted")
        self.attempts += 1
        entry = dict(path=path, attempt=n, status=None, bytes=0, t=round(now, 3), outcome=None)
        self.log.append(entry)
        conn = self._conn()
        try:
            try:
                conn.request("GET", path, headers={"Accept": "application/json",
                                                   "Accept-Encoding": "identity",
                                                   "User-Agent": "stg04-inventory/1"})
                resp = conn.getresponse()
            except RETRYABLE + (OSError,) as e:
                entry["outcome"] = f"connect:{type(e).__name__}"
                raise Retry() from e
            entry["status"] = resp.status
            body = bytearray()
            limit_t = now + self.timeout
            try:
                while True:
                    remaining = self.cap - self.used
                    if remaining <= 0:
                        if resp.isclosed():         # known length fully read: complete
                            break
                        entry["outcome"] = "cap_stop"
                        raise Stop("cap_stop", f"byte allowance exhausted during {path}")
                    data = resp.read(min(self.chunk, remaining))
                    if not data:
                        # read(amt) returns b"" on a premature close; a known length left
                        # unread means a truncated body, retried like a dropped connection.
                        if resp.length:
                            raise http.client.IncompleteRead(bytes(body), resp.length)
                        break
                    self.used += len(data)
                    entry["bytes"] += len(data)
                    body += data
                    if self.clock() > limit_t:
                        entry["outcome"] = "timeout"
                        raise Retry()
            except RETRYABLE + (OSError,) as e:
                entry["outcome"] = f"body:{type(e).__name__}"
                raise Retry() from e
            if 300 <= resp.status < 400:
                entry["outcome"] = "redirect"
                raise Stop("error_stop", f"redirect ({resp.status}) not followed: {path}")
            if resp.status == 429 or resp.status >= 500:
                entry["outcome"] = "server_error"
                raise Retry()
            if resp.status != 200:
                entry["outcome"] = "client_error"
                raise Stop("error_stop", f"HTTP {resp.status} for {path}")
            enc = (resp.getheader("Content-Encoding") or "identity").lower()
            raw = bytes(body)
            if enc in ("gzip", "x-gzip", "deflate"):
                d = zlib.decompressobj(zlib.MAX_WBITS | 32 if enc != "deflate" else zlib.MAX_WBITS)
                raw = d.decompress(raw, MAX_DECODED)
                if d.unconsumed_tail:
                    entry["outcome"] = "decoded_too_large"
                    raise Stop("error_stop", f"decoded body too large: {path}")
            elif enc != "identity":
                entry["outcome"] = "unknown_encoding"
                raise Stop("error_stop", f"unsupported Content-Encoding {enc}: {path}")
            try:
                doc = json.loads(raw)
            except ValueError:
                entry["outcome"] = "bad_json"
                raise Stop("error_stop", f"response is not JSON: {path}")
            entry["outcome"] = "ok"
            total = resp.getheader("Girder-Total-Count")
            return doc, (int(total) if total is not None and total.strip().isdigit() else None)
        finally:
            conn.close()

    def get(self, kind, params, item_id=None):
        path = self.path(kind, params, item_id)
        for n in range(len(self.waits) + 1):
            try:
                return self._attempt(path, n)
            except Retry:
                if n == len(self.waits):
                    raise Stop("error_stop", f"retries exhausted for {path}")
                self.sleep(self.waits[n])

    def listing(self, kind, params, item_id=None, limit=PAGE):
        """A paginated logical listing: ('complete' | 'inconsistent', entries, note)."""
        out, seen, offset, total = [], set(), 0, None
        while True:
            page, t = self.get(kind, dict(params, limit=limit, offset=offset, sort="name"), item_id)
            if not isinstance(page, list) or not all(isinstance(e, dict) and "_id" in e for e in page):
                return "inconsistent", out, "page is not a list of records"
            if t is not None:
                if total is not None and t != total:
                    return "inconsistent", out, f"total count changed {total} -> {t}"
                total = t
            if len(page) > limit:
                return "inconsistent", out, f"page larger than limit ({len(page)})"
            if not page:
                break
            for e in page:
                if e["_id"] in seen:
                    return "inconsistent", out, f"repeated ID at offset {offset}"
                seen.add(e["_id"])
            out += page
            offset += len(page)
            if total is not None and offset >= total:
                break
        if total is not None and offset != total:
            return "inconsistent", out, f"{offset} entries against total {total}"
        return "complete", out, None


def _keep(e, keys):
    return {k: e.get(k) for k in keys}


def inventory(client, target=TARGET, max_depth=MAX_DEPTH):
    inv = dict(schema_version=1, host=client.host, target=target, cap_bytes=client.cap,
               started_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               state="complete", reason=None, collection=None, collections_seen=[],
               folders=[], items=[], files=[], partial=[], transport_note=TRANSPORT_NOTE)
    try:
        st, cols, note = client.listing("collection", {})
        inv["collections_seen"] = sorted(c.get("name", "") for c in cols)
        if st != "complete":
            raise Stop("rule_stop", f"collection listing {st}: {note}")
        match = [c for c in cols if str(c.get("name", "")).lower() == target]
        if len(match) != 1:
            raise Stop("rule_stop", f"{len(match)} collections named {target}")
        root = match[0]
        inv["collection"] = _keep(root, ("_id", "name", "created", "updated"))
        queue = [("collection", root["_id"], root["name"], 0)]
        while queue:
            ptype, pid, ppath, depth = queue.pop(0)
            st, subs, note = client.listing("folder", {"parentType": ptype, "parentId": pid})
            if st != "complete":
                inv["partial"].append(dict(where=ppath, listing="folders", note=note))
            for f in subs:
                rec = dict(_keep(f, ("_id", "name", "created", "updated")), parent_id=pid,
                           path=f"{ppath}/{f.get('name')}", depth=depth + 1, visited=False)
                inv["folders"].append(rec)
                if st != "complete":
                    continue
                if depth + 1 > max_depth:
                    inv["partial"].append(dict(where=rec["path"], listing="unvisited", note="depth limit"))
                    continue
                rec["visited"] = True
                queue.append(("folder", f["_id"], rec["path"], depth + 1))
            if ptype == "collection":
                continue
            st, items, note = client.listing("item", {"folderId": pid})
            if st != "complete":
                inv["partial"].append(dict(where=ppath, listing="items", note=note))
            for it in items:
                client.items.add(it["_id"])
                irec = dict(_keep(it, ("_id", "name", "created", "updated")), folder_id=pid,
                            path=f"{ppath}/{it.get('name')}", files_listing=None)
                inv["items"].append(irec)
                if st != "complete":
                    irec["files_listing"] = "not_listed"
                    continue
                fst, files, fnote = client.listing("item_files", {}, item_id=it["_id"])
                irec["files_listing"] = fst
                if fst != "complete":
                    inv["partial"].append(dict(where=irec["path"], listing="files", note=fnote))
                for fl in files:
                    size = fl.get("size")
                    frec = dict(_keep(fl, ("_id", "name", "size", "mimeType", "itemId", "sha512")),
                                path=f"{irec['path']}/{fl.get('name')}", role_provisional=role(str(fl.get("name", ""))))
                    if not isinstance(size, int) or size < 0:
                        frec["size"] = None
                        inv["partial"].append(dict(where=frec["path"], listing="file_size", note="size unresolved"))
                    inv["files"].append(frec)
    except Stop as s:
        inv["state"], inv["reason"] = s.state, s.reason
    inv["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    inv["bytes_counted"], inv["attempts"] = client.used, client.attempts
    inv["complete_inventory"] = inv["state"] == "complete" and not inv["partial"]
    inv["summary"] = summary(inv)
    return inv


def summary(inv):
    """Per top-level folder: files, known bytes, unresolved sizes, provisional roles."""
    out = {}
    for f in inv["files"]:
        parts = f["path"].split("/")
        top = parts[1] if len(parts) > 2 else "(root)"
        s = out.setdefault(top, dict(files=0, known_bytes=0, unresolved_sizes=0, roles_provisional={}))
        s["files"] += 1
        if f["size"] is None:
            s["unresolved_sizes"] += 1
        else:
            s["known_bytes"] += f["size"]
        s["roles_provisional"][f["role_provisional"]] = s["roles_provisional"].get(f["role_provisional"], 0) + 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    client = Client()
    inv = inventory(client)
    (args.out/"inventory.json").write_text(json.dumps(inv, indent=1) + "\n")
    (args.out/"inventory-log.json").write_text(json.dumps(client.log, indent=1) + "\n")
    print(json.dumps({k: inv[k] for k in ("state", "reason", "complete_inventory", "bytes_counted", "attempts")}))
    return 0 if inv["state"] == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
