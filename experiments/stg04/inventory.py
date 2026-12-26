"""STG-04 step A1: a metadata-only inventory of Renaissance Normal_BG on Girder.

Contract: docs/drafts/stg04-data-read-plan.md §3.1 (draft 4). Only HTTP GET to four Girder v1
list paths on one HTTPS host; no file content, no download, range or HEAD request; no redirect is
followed. Every byte this client reads from a connection after TLS decryption (status line,
headers, chunk framing and body, before decompression), including partial and retried responses,
counts against one shared allowance of 50,000,000 bytes; each receive asks for at most the
remaining allowance, and the client stops at exhaustion without reading another byte. Every
blocking step (name lookup, connect, handshake, send, each receive) is bounded by the earlier of
the attempt and stage deadlines, which are checked again after decoding and parsing, immediately
before a page is accepted, before a retry wait, and (stage) before the inventory is certified. TCP and TLS overhead is not counted.

Run (yixin only, after Peter's approval):  python -m experiments.stg04.inventory --out DIR
Writes DIR/inventory.json, DIR/inventory-log.json and DIR/SHA256SUMS. Nothing else is written or
sent. `complete_inventory` in inventory.json, not the exit code, is the completeness check.
"""
import argparse
import hashlib
import json
import re
import socket
import ssl
import sys
import threading
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

HOST = "girder.rensimlab.xyz"
TARGET = "normal_bg"            # unique collection name, compared case-insensitively
CAP = 50_000_000                # bytes read from connections, see TRANSPORT_NOTE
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
TRANSPORT_NOTE = ("Counted: every byte this client reads from each connection after TLS decryption "
                  "(status line, headers, chunk framing and body, before any decompression), "
                  "including error, partial and retried responses, on one counter. Each receive asks "
                  "for at most the remaining allowance; once an error or redirect is recognized there "
                  "are no further body reads. Not counted: TCP and TLS overhead; kernel and "
                  "TLS buffers may hold bytes that the client never reads.")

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


class Refused(Exception):
    """Raised by a subclass's _check_headers to end a 200 response at its headers, with no further
    body read and without stopping the stage: the attempt is logged with `outcome` and get()
    returns this object in place of a document. Bytes already received stay charged."""

    def __init__(self, outcome, note):
        super().__init__(note)
        self.outcome, self.note = outcome, note


class _Truncated(Exception):
    pass


class _Timeout(Exception):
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

    # -- transport: a minimal HTTP/1.1 GET over one socket per attempt, so that every byte read
    #    from the connection is counted at the point it is received.
    def _remaining_time(self, attempt_deadline):
        now = self.clock()
        if now >= self.deadline:
            raise Stop("limit_stop", "time limit reached")
        left = min(attempt_deadline, self.deadline) - now
        if left <= 0:
            raise _Timeout()
        return left

    def _resolve(self, left):
        box = {}

        def run():
            try:
                box["r"] = socket.getaddrinfo(self.host, self.port or (443 if self.scheme == "https" else 80),
                                              type=socket.SOCK_STREAM)
            except OSError as e:
                box["e"] = e
        t = threading.Thread(target=run, daemon=True)
        t.start()
        t.join(left)
        if t.is_alive():
            raise _Timeout()
        if "e" in box:
            raise box["e"]
        return box["r"][0][4]

    def _connect(self, attempt_deadline):
        addr = self._resolve(self._remaining_time(attempt_deadline))
        sock = socket.create_connection(addr[:2], timeout=self._remaining_time(attempt_deadline))
        if self.scheme == "https":
            ctx = ssl.create_default_context()
            sock = ctx.wrap_socket(sock, server_hostname=self.host, do_handshake_on_connect=False)
            sock.settimeout(self._remaining_time(attempt_deadline))
            sock.do_handshake()
        return sock

    def _recv(self, sock, entry, attempt_deadline, want):
        """Receive at most `want` bytes, never more than the remaining allowance; count them."""
        remaining = self.cap - self.used
        if remaining <= 0:
            raise Stop("cap_stop", "byte allowance exhausted")
        sock.settimeout(self._remaining_time(attempt_deadline))
        data = sock.recv(min(want, remaining, self.chunk))
        self.used += len(data)
        entry["bytes"] += len(data)
        return data

    def _exchange(self, path, entry, attempt_deadline):
        sock = self._connect(attempt_deadline)
        try:
            sock.settimeout(self._remaining_time(attempt_deadline))
            port = "" if self.port in (None, 443, 80) else f":{self.port}"
            sock.sendall((f"GET {path} HTTP/1.1\r\nHost: {self.host}{port}\r\n"
                          "Accept: application/json\r\nAccept-Encoding: identity\r\n"
                          "User-Agent: stg04-inventory/2\r\nConnection: close\r\n\r\n").encode("ascii"))
            buf = bytearray()
            pos = 0

            def need(n):
                # ensure n unread bytes in buf after pos; a closed connection is a truncated response
                while len(buf) - pos < n:
                    data = self._recv(sock, entry, attempt_deadline, n - (len(buf) - pos))
                    if not data:
                        raise _Truncated()
                    buf.extend(data)

            def line(limit):
                nonlocal pos
                while True:
                    i = buf.find(b"\r\n", pos)
                    if i >= 0:
                        out = bytes(buf[pos:i])
                        pos = i + 2
                        return out
                    if len(buf) - pos > limit:
                        raise Stop("error_stop", f"header or chunk line too long: {path}")
                    data = self._recv(sock, entry, attempt_deadline, 4096)
                    if not data:
                        raise _Truncated()
                    buf.extend(data)

            status_line = line(8192).decode("latin-1")
            parts = status_line.split(" ", 2)
            if len(parts) < 2 or not parts[0].startswith("HTTP/1.") or not parts[1].isdigit():
                raise Stop("error_stop", f"bad status line: {path}")
            status = int(parts[1])
            entry["status"] = status
            headers = {}
            while True:
                h = line(8192)
                if not h:
                    break
                if len(headers) > 100 or b":" not in h:
                    raise Stop("error_stop", f"bad response headers: {path}")
                k, v = h.decode("latin-1").split(":", 1)
                headers[k.strip().lower()] = v.strip()
            if 300 <= status < 400:
                entry["outcome"] = "redirect"
                raise Stop("error_stop", f"redirect ({status}) not followed: {path}")
            if status == 429 or status >= 500:
                entry["outcome"] = "server_error"
                raise Retry()
            if status != 200:
                entry["outcome"] = "client_error"
                raise Stop("error_stop", f"HTTP {status} for {path}")
            self._check_headers(headers, path, entry)  # before any further body read
            body = bytearray()
            te = headers.get("transfer-encoding", "").lower()
            if te and te != "chunked":
                raise Stop("error_stop", f"unsupported Transfer-Encoding {te}: {path}")
            if te == "chunked":
                while True:
                    size_line = line(1024).split(b";")[0].strip()
                    try:
                        size = int(size_line, 16)
                    except ValueError:
                        raise Stop("error_stop", f"bad chunk size: {path}")
                    if size == 0:
                        while line(8192):        # trailers end with an empty line
                            pass
                        break
                    need(size + 2)
                    body += buf[pos:pos + size]
                    if bytes(buf[pos + size:pos + size + 2]) != b"\r\n":
                        raise Stop("error_stop", f"bad chunk framing: {path}")
                    pos += size + 2
            elif "content-length" in headers:
                if not headers["content-length"].isdigit():
                    raise Stop("error_stop", f"bad Content-Length: {path}")
                n = int(headers["content-length"])
                need(n)
                body += buf[pos:pos + n]
                pos += n
            else:                                       # delimited by close
                body += buf[pos:]
                pos = len(buf)
                while True:
                    data = self._recv(sock, entry, attempt_deadline, self.chunk)
                    if not data:
                        break
                    body += data
            return headers, bytes(body)
        finally:
            sock.close()

    def _decode(self, headers, body, path, entry):
        enc = headers.get("content-encoding", "identity").lower()
        if enc == "identity":
            return body
        if enc not in ("gzip", "x-gzip", "deflate"):
            entry["outcome"] = "unknown_encoding"
            raise Stop("error_stop", f"unsupported Content-Encoding {enc}: {path}")
        d = zlib.decompressobj(zlib.MAX_WBITS | 16 if enc != "deflate" else zlib.MAX_WBITS)
        try:
            raw = d.decompress(body, MAX_DECODED)
        except zlib.error:
            entry["outcome"] = "decode_error"
            raise Stop("error_stop", f"invalid {enc} body: {path}")
        if d.unconsumed_tail:
            entry["outcome"] = "decoded_too_large"
            raise Stop("error_stop", f"decoded body too large: {path}")
        if not d.eof:
            entry["outcome"] = "decode_truncated"
            raise Retry()
        if d.unused_data:
            entry["outcome"] = "decode_trailing_data"
            raise Stop("error_stop", f"data after the {enc} stream: {path}")
        return raw

    def _check_headers(self, headers, path, entry):
        """Called for a 200 response once its headers are read and before any further body read;
        a subclass may refuse the response here (raise Stop to stop the stage, or Refused to end
        only this response). Bytes already received stay charged. A no-op here."""

    def _parse(self, headers, raw, path, entry):
        """Turn a decoded 200 body into a document (JSON here; a subclass may read another
        format). Runs before the final deadline check, so its time is bounded like decoding."""
        try:
            return json.loads(raw)
        except ValueError:
            entry["outcome"] = "bad_json"
            raise Stop("error_stop", f"response is not JSON: {path}")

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
        attempt_deadline = now + self.timeout
        try:
            headers, body = self._exchange(path, entry, attempt_deadline)
            self._remaining_time(attempt_deadline)     # deadlines checked after the last receive
            raw = self._decode(headers, body, path, entry)
            doc = self._parse(headers, raw, path, entry)
            total = headers.get("girder-total-count")
            total = int(total) if total is not None and total.strip().isdigit() else None
            self._remaining_time(attempt_deadline)     # and again after all local processing,
                                                       # immediately before the page is accepted
        except Stop as s:
            entry["outcome"] = entry["outcome"] or s.state
            raise
        except Refused as r:                           # ended at its headers (subclasses only)
            entry["outcome"] = r.outcome
            return r, None
        except Retry:
            raise
        except _Truncated:
            entry["outcome"] = "truncated"
            raise Retry()
        except (_Timeout, socket.timeout, TimeoutError):
            if self.clock() >= self.deadline:
                entry["outcome"] = "limit_stop"
                raise Stop("limit_stop", "time limit reached")
            entry["outcome"] = "timeout"
            raise Retry()
        except (ConnectionError, ssl.SSLError, OSError) as e:
            entry["outcome"] = f"connection:{type(e).__name__}"
            raise Retry()
        except Exception as e:                        # anything unforeseen is a logged stop
            entry["outcome"] = f"unexpected:{type(e).__name__}"
            raise Stop("error_stop", f"unexpected {type(e).__name__} for {path}")
        entry["outcome"] = "ok"
        return doc, total

    def check_stage(self):
        """Raise limit_stop if the stage deadline has passed."""
        if self.clock() >= self.deadline:
            raise Stop("limit_stop", "time limit reached")

    def get(self, kind, params, item_id=None):
        path = self.path(kind, params, item_id)
        for n in range(len(self.waits) + 1):
            try:
                return self._attempt(path, n)
            except Retry:
                if n == len(self.waits):
                    raise Stop("error_stop", f"retries exhausted for {path}")
                if self.clock() + self.waits[n] >= self.deadline:
                    raise Stop("limit_stop", "time limit reached before retry")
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
        folder_rec = {}
        while queue:
            ptype, pid, ppath, depth = queue.pop(0)
            if ptype == "folder":
                folder_rec[pid]["visited"] = True        # traversal of this folder begins
            st, subs, note = client.listing("folder", {"parentType": ptype, "parentId": pid})
            if st != "complete":
                inv["partial"].append(dict(where=ppath, listing="folders", note=note))
            for f in subs:
                rec = dict(_keep(f, ("_id", "name", "created", "updated")), parent_id=pid,
                           path=f"{ppath}/{f.get('name')}", depth=depth + 1, visited=False)
                folder_rec[f["_id"]] = rec
                inv["folders"].append(rec)
                if st != "complete":
                    continue
                if depth + 1 > max_depth:
                    inv["partial"].append(dict(where=rec["path"], listing="unvisited", note="depth limit"))
                    continue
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
                    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
                        frec["size"] = None
                        inv["partial"].append(dict(where=frec["path"], listing="file_size", note="size unresolved"))
                    inv["files"].append(frec)
        client.check_stage()                           # no certification after the stage deadline
    except Stop as s:
        inv["state"], inv["reason"] = s.state, s.reason
    except Exception as e:                             # never leave the record without an outcome
        inv["state"], inv["reason"] = "error_stop", f"unexpected {type(e).__name__} in traversal"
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


def write_outputs(out, inv, log):
    """Write the record, the attempt log and a SHA256SUMS sidecar (sha256sum -c format)."""
    sums = []
    for name, obj in (("inventory.json", inv), ("inventory-log.json", log)):
        data = (json.dumps(obj, indent=1) + "\n").encode()
        (Path(out)/name).write_bytes(data)
        sums.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
    (Path(out)/"SHA256SUMS").write_text("".join(sums))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    client = Client()
    inv = inventory(client)
    write_outputs(args.out, inv, client.log)
    print(json.dumps({k: inv[k] for k in ("state", "reason", "complete_inventory", "bytes_counted", "attempts")}))
    return 0 if inv["state"] == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
