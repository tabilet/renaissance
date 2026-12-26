"""Offline tests for the A1 inventory client against a local fake Girder server."""
import gzip
import json
import socket
import tempfile
import threading
import time
import unittest
import unittest.mock
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from experiments.stg04 import inventory as inv


class Fake:
    """A small Girder tree; tests override pieces through hooks."""

    def __init__(self, server_limit=1000):
        self.server_limit = server_limit
        self.collections = [{"_id": "c0", "name": "Other"}, {"_id": "c1", "name": "Normal_BG"}]
        self.folders = {("collection", "c1"): [{"_id": "f1", "name": "RD0020"}, {"_id": "f2", "name": "halos"}],
                        ("collection", "c0"): [{"_id": "fx", "name": "secret"}]}
        self.items = {"f1": [{"_id": f"i{k}", "name": f"RD0020.cpu{k:04d}"} for k in range(7)] +
                            [{"_id": "ih", "name": "RD0020.hierarchy"}, {"_id": "ip", "name": "RD0020"}],
                      "f2": [{"_id": "ic", "name": "halos_RD0020.0.bin.ascii"}]}
        self.sizes = {}
        self.total_header = True
        self.hook = None             # hook(path, q) -> response tuple or None
        self.requests = []
        self.sent = 0                # bytes the server wrote, headers included

    def files(self, item):
        return [{"_id": "F" + item, "name": item + ".dat", "size": self.sizes.get(item, 1000),
                 "mimeType": "application/octet-stream", "itemId": item}]

    def page(self, entries, q):
        limit = min(int(q.get("limit", ["50"])[0]), self.server_limit)
        offset = int(q.get("offset", ["0"])[0])
        hdr = {"Girder-Total-Count": str(len(entries))} if self.total_header else {}
        return 200, hdr, json.dumps(entries[offset:offset + limit]).encode(), "length"

    def respond(self, path, q):
        self.requests.append((path, q))
        if self.hook:
            r = self.hook(path, q)
            if r is not None:
                return r
        if path == "/api/v1/collection":
            return self.page(self.collections, q)
        if path == "/api/v1/folder":
            return self.page(self.folders.get((q["parentType"][0], q["parentId"][0]), []), q)
        if path == "/api/v1/item":
            return self.page(self.items.get(q["folderId"][0], []), q)
        if path.startswith("/api/v1/item/") and path.endswith("/files"):
            return self.page(self.files(path.split("/")[4]), q)
        return 404, {}, b'{"message":"no"}', "length"


def serve(fake):
    class Counting:
        def __init__(self, w):
            self.w = w

        def write(self, b):
            fake.sent += len(b)
            return self.w.write(b)

        def __getattr__(self, k):
            return getattr(self.w, k)

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def setup(self):
            super().setup()
            self.wfile = Counting(self.wfile)

        def log_message(self, *a):
            pass

        def do_GET(self):
            u = urlsplit(self.path)
            status, hdr, body, mode = fake.respond(u.path, parse_qs(u.query))
            self.send_response(status)
            for k, v in hdr.items():
                self.send_header(k, v)
            if mode == "chunked":
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                for i in range(0, len(body), 100):
                    part = body[i:i + 100]
                    self.wfile.write(b"%x\r\n" % len(part) + part + b"\r\n")
                self.wfile.write(b"0\r\n\r\n")
            elif mode == "close":         # no length: the body ends when the server closes
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True
            elif mode == "cut":           # announce the full length, send half, drop
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body[:len(body)//2])
                self.wfile.flush()
                self.close_connection = True
                self.connection.shutdown(2)
            else:
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class Base(unittest.TestCase):
    def setUp(self):
        self.fake = Fake()
        self.srv = serve(self.fake)
        self.sleeps = []

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def client(self, **kw):
        kw.setdefault("waits", (0.01, 0.02))
        return inv.Client("127.0.0.1", scheme="http", port=self.srv.server_address[1], _test_server=True,
                          sleep=self.sleeps.append, **kw)


class TestContract(Base):
    def test_production_guard(self):
        for kw in (dict(host="example.org"), dict(scheme="http"), dict(port=8080)):
            with self.assertRaises(ValueError):
                inv.Client(**kw)
        inv.Client()          # the fixed HTTPS host is accepted (no request is made)

    def test_forbidden_paths_and_params(self):
        c = self.client()
        with self.assertRaises(inv.Stop):
            c.path("download", {})
        with self.assertRaises(inv.Stop):
            c.path("folder", {"text": "x"})
        with self.assertRaises(inv.Stop):          # undiscovered item
            c.path("item_files", {}, item_id="i0")

    def test_complete_inventory_and_scope(self):
        c = self.client()
        r = inv.inventory(c)
        self.assertEqual(r["state"], "complete")
        self.assertTrue(r["complete_inventory"])
        self.assertEqual(len(r["files"]), 10)
        self.assertNotIn("fx", [f["_id"] for f in r["folders"]])
        self.assertFalse(any("c0" in json.dumps(q) for _, q in self.fake.requests))
        roles = {f["name"]: f["role_provisional"] for f in r["files"]}
        self.assertEqual(roles["ic.dat"], "unknown")       # roles come from file names only
        self.assertEqual(inv.role("RD0020.cpu0003"), "enzo_grid_cpu")
        self.assertEqual(inv.role("RD0020"), "enzo_parameter")
        self.assertEqual(r["bytes_counted"], sum(e["bytes"] for e in c.log))
        self.assertEqual(r["bytes_counted"], self.fake.sent)      # every byte the server wrote
        visited = {f["_id"]: f["visited"] for f in r["folders"]}
        self.assertEqual(visited, {"f1": True, "f2": True})
        for path, _ in self.fake.requests:
            self.assertRegex(path, r"^/api/v1/(collection|folder|item|item/[^/]+/files)$")

    def test_target_not_unique(self):
        self.fake.collections.append({"_id": "c2", "name": "normal_bg"})
        r = inv.inventory(self.client())
        self.assertEqual(r["state"], "rule_stop")
        self.fake.collections = [{"_id": "c0", "name": "Other"}]
        r = inv.inventory(self.client())
        self.assertEqual(r["state"], "rule_stop")
        self.assertEqual(r["collections_seen"], ["Other"])


class TestPagination(Base):
    def test_short_pages_are_not_final(self):
        self.fake.server_limit = 3          # server silently caps pages below the requested 500
        self.fake.total_header = False
        r = inv.inventory(self.client())
        self.assertTrue(r["complete_inventory"])
        self.assertEqual(len([i for i in r["items"] if i["folder_id"] == "f1"]), 9)

    def test_repeated_ids_partial(self):
        def hook(path, q):
            if path == "/api/v1/item" and q["folderId"] == ["f1"]:
                return 200, {}, json.dumps([{"_id": "i0", "name": "a"}]).encode(), "length"
        self.fake.hook = hook
        r = inv.inventory(self.client())
        self.assertFalse(r["complete_inventory"])
        self.assertTrue(any(p["listing"] == "items" and "repeated" in p["note"] for p in r["partial"]))

    def test_total_mismatch_partial(self):
        def hook(path, q):
            if path == "/api/v1/item" and q["folderId"] == ["f2"]:
                off = int(q["offset"][0])
                body = [] if off else [{"_id": "ic", "name": "x"}]
                return 200, {"Girder-Total-Count": "2"}, json.dumps(body).encode(), "length"
        self.fake.hook = hook
        r = inv.inventory(self.client())
        self.assertFalse(r["complete_inventory"])

    def test_depth_limit_marks_unvisited(self):
        self.fake.folders[("folder", "f1")] = [{"_id": "g1", "name": "deeper"}]
        r = inv.inventory(self.client(), max_depth=1)
        self.assertFalse(r["complete_inventory"])
        self.assertTrue(any(p["listing"] == "unvisited" for p in r["partial"]))
        self.assertFalse(next(f for f in r["folders"] if f["_id"] == "g1")["visited"])
        self.assertFalse(any(q.get("parentId") == ["g1"] for _, q in self.fake.requests))

    def test_unresolved_size_partial(self):
        self.fake.sizes["ih"] = None
        r = inv.inventory(self.client())
        self.assertFalse(r["complete_inventory"])
        self.assertEqual(r["state"], "complete")

    def test_boolean_size_unresolved(self):
        self.fake.sizes["ih"] = True
        r = inv.inventory(self.client())
        self.assertFalse(r["complete_inventory"])
        self.assertIsNone(next(f for f in r["files"] if f["itemId"] == "ih")["size"])


class TestBytes(Base):
    def test_oversized_final_chunk(self):
        c = self.client()
        r0 = inv.inventory(c)
        need = r0["bytes_counted"]
        c2 = self.client(cap=need - 37)          # the last body is larger than what is left
        r = inv.inventory(c2)
        self.assertEqual(r["state"], "cap_stop")
        self.assertEqual(r["bytes_counted"], need - 37)

    def test_exact_cap_known_length_completes(self):
        need = inv.inventory(self.client())["bytes_counted"]
        r = inv.inventory(self.client(cap=need))
        self.assertEqual(r["state"], "complete")

    def test_unknown_length_stops_without_probing(self):
        base = self.fake.respond

        def close(path, q):
            s, h, b, _ = Fake.page(self.fake, self.fake.collections, q)
            return s, h, b, "close"
        self.fake.hook = lambda p, q: close(p, q) if p == "/api/v1/collection" else None
        c = self.client()
        inv.inventory(c)
        first = c.log[0]["bytes"]
        self.fake.sent = 0
        r = inv.inventory(self.client(cap=first))        # the whole response, but its end is unseen
        self.assertEqual(r["state"], "cap_stop")
        self.assertEqual(r["bytes_counted"], first)

    def test_chunked_completes(self):
        def chunked(path, q):
            s, h, b, _ = Fake.page(self.fake, self.fake.collections, q)
            return s, h, b, "chunked"
        self.fake.hook = lambda p, q: chunked(p, q) if p == "/api/v1/collection" else None
        r = inv.inventory(self.client())
        self.assertTrue(r["complete_inventory"])
        self.assertEqual(r["bytes_counted"], self.fake.sent)

    def test_compressed_bytes_counted_encoded(self):
        def gz(path, q):
            if path == "/api/v1/collection":
                s, h, b, m = self.fake.page(self.fake.collections, q)
                return s, dict(h, **{"Content-Encoding": "gzip"}), gzip.compress(b), m
        self.fake.hook = gz
        c = self.client()
        r = inv.inventory(c)
        self.assertEqual(r["state"], "complete")
        self.assertEqual(r["bytes_counted"], self.fake.sent)             # encoded bytes on the wire
        self.assertEqual(c.log[0]["outcome"], "ok")

    def test_partial_then_retry_share_counter(self):
        calls = {"n": 0}

        def cut(path, q):
            if path == "/api/v1/collection" and calls["n"] == 0:
                calls["n"] += 1
                s, h, b, _ = self.fake.page(self.fake.collections, q)
                return s, h, b, "cut"
        self.fake.hook = cut
        c = self.client()
        r = inv.inventory(c)
        self.assertEqual(r["state"], "complete")
        self.assertEqual(c.log[0]["attempt"], 0)
        self.assertEqual(c.log[1]["attempt"], 1)
        self.assertGreater(c.log[0]["bytes"], 0)
        self.assertEqual(r["bytes_counted"], sum(e["bytes"] for e in c.log))
        self.assertEqual(r["bytes_counted"], self.fake.sent)
        self.assertEqual(self.sleeps, [0.01])

    def test_error_bodies_counted_and_retries_exhausted(self):
        self.fake.hook = lambda p, q: (503, {}, b"x"*123, "length")
        c = self.client()
        r = inv.inventory(c)
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual(c.attempts, 3)
        self.assertEqual(r["bytes_counted"], sum(e["bytes"] for e in c.log))
        self.assertTrue(all(e["outcome"] == "server_error" for e in c.log))

    def test_redirect_not_followed(self):
        self.fake.hook = lambda p, q: (302, {"Location": "https://elsewhere.example/"}, b"", "length")
        c = self.client()
        r = inv.inventory(c)
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual(len(self.fake.requests), 1)

    def test_request_and_time_limits(self):
        r = inv.inventory(self.client(max_requests=3))
        self.assertEqual(r["state"], "limit_stop")
        t = iter(range(0, 10**6, 1000))
        r = inv.inventory(self.client(clock=lambda: float(next(t)), total_time=2500))
        self.assertEqual(r["state"], "limit_stop")


    def test_outputs_and_sidecar(self):
        import hashlib
        c = self.client()
        r = inv.inventory(c)
        with tempfile.TemporaryDirectory() as d:
            inv.write_outputs(d, r, c.log)
            for line in (Path(d)/"SHA256SUMS").read_text().splitlines():
                h, name = line.split("  ")
                self.assertEqual(hashlib.sha256((Path(d)/name).read_bytes()).hexdigest(), h)


HEAD = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"


class Raw:
    """A scripted server: script(conn, path, n) writes raw bytes for the n-th request."""

    def __init__(self, script):
        self.script, self.n, self.sent = script, 0, 0
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(8)
        self.port = self.sock.getsockname()[1]
        threading.Thread(target=self.loop, daemon=True).start()

    def send(self, conn, b):
        self.sent += len(b)
        conn.sendall(b)

    def loop(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            req = b""
            while b"\r\n\r\n" not in req:
                d = conn.recv(4096)
                if not d:
                    break
                req += d
            path = req.split(b" ")[1].decode() if req else ""
            n, self.n = self.n, self.n + 1
            try:
                self.script(self, conn, path, n)
            except OSError:
                pass
            finally:
                conn.close()

    def close(self):
        self.sock.close()


class TestRaw(unittest.TestCase):
    """Dots' failure cases: interrupted transfers, deadlines and incomplete compressed bodies."""

    def run_raw(self, script, **kw):
        self.raw = Raw(script)
        self.addCleanup(self.raw.close)
        self.sleeps = []
        kw.setdefault("waits", (0.01, 0.02))
        kw.setdefault("sleep", self.sleeps.append)
        c = inv.Client("127.0.0.1", scheme="http", port=self.raw.port, _test_server=True, **kw)
        return c, inv.inventory(c)

    def counted(self, c, r):
        self.assertEqual(r["bytes_counted"], sum(e["bytes"] for e in c.log))
        self.assertEqual(r["bytes_counted"], c.used)

    def test_drop_after_complete_chunk(self):
        def s(srv, conn, path, n):
            srv.send(conn, HEAD + b"Transfer-Encoding: chunked\r\n\r\n" + b"9\r\n[{\"_id\":1\r\n")
        c, r = self.run_raw(s)
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual([e["outcome"] for e in c.log], ["truncated"] * 3)
        self.counted(c, r)
        self.assertEqual(r["bytes_counted"], self.raw.sent)
        self.assertFalse(r["complete_inventory"])

    def test_drop_within_chunk(self):
        def s(srv, conn, path, n):
            srv.send(conn, HEAD + b"Transfer-Encoding: chunked\r\n\r\n" + b"40\r\n[{\"_id\":")
        c, r = self.run_raw(s)
        self.assertEqual([e["outcome"] for e in c.log], ["truncated"] * 3)
        self.counted(c, r)
        self.assertEqual(r["bytes_counted"], self.raw.sent)

    def test_allowance_exhausted_during_retry(self):
        part = HEAD + b"Content-Length: 500\r\n\r\n" + b"[" + b" " * 99
        def s(srv, conn, path, n):
            srv.send(conn, part)
        c, r = self.run_raw(s, cap=len(part) + 40)
        self.assertEqual(r["state"], "cap_stop")
        self.assertEqual(r["bytes_counted"], len(part) + 40)
        self.counted(c, r)
        self.assertEqual([e["bytes"] for e in c.log], [len(part), 40])

    def test_slow_response_bounded_by_attempt_timeout(self):
        def s(srv, conn, path, n):
            time.sleep(1.0)
        t0 = time.monotonic()
        c, r = self.run_raw(s, timeout=0.2)
        self.assertLess(time.monotonic() - t0, 1.5)
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual([e["outcome"] for e in c.log], ["timeout"] * 3)

    def test_slow_response_bounded_by_stage_deadline(self):
        def s(srv, conn, path, n):
            time.sleep(1.5)
        t0 = time.monotonic()
        c, r = self.run_raw(s, timeout=30, total_time=0.3)
        self.assertLess(time.monotonic() - t0, 1.0)
        self.assertEqual(r["state"], "limit_stop")
        self.assertEqual(c.log[-1]["outcome"], "limit_stop")

    def test_final_page_crossing_deadline_not_accepted(self):
        now = [0.0]
        body = json.dumps([{"_id": "c1", "name": "Normal_BG"}]).encode()
        def s(srv, conn, path, n):
            now[0] = 2.0                      # the stage deadline passes while this response arrives
            srv.send(conn, HEAD + b"Girder-Total-Count: 1\r\nContent-Length: %d\r\n\r\n" % len(body) + body)
        c, r = self.run_raw(s, clock=lambda: now[0], total_time=1)
        self.assertEqual(r["state"], "limit_stop")
        self.assertEqual(c.log[0]["outcome"], "limit_stop")
        self.assertIsNone(r["collection"])
        self.assertFalse(r["complete_inventory"])

    @staticmethod
    def tiny_tree(srv, conn, path, n):
        """Normal_BG with no folders: collection page, then empty pages (offset-aware)."""
        col = json.dumps([{"_id": "c1", "name": "Normal_BG"}]).encode()
        body = col if path.startswith("/api/v1/collection") and "offset=0" in path else b"[]"
        srv.send(conn, HEAD + b"Content-Length: %d\r\n\r\n" % len(body) + body)

    def slow_decode(self, now, slow_calls):
        """Advance the shared clock to 2 s inside _decode of the listed folder-page decodes."""
        orig, seen = inv.Client._decode, {"n": 0}

        def decode(client, headers, body, path, entry):
            if path.startswith("/api/v1/folder"):
                seen["n"] += 1
                if seen["n"] in slow_calls:
                    now[0] += 2.0
            return orig(client, headers, body, path, entry)
        return unittest.mock.patch.object(inv.Client, "_decode", decode)

    def test_stage_expiry_during_final_decode(self):
        now = [0.0]
        with self.slow_decode(now, {1}):
            c, r = self.run_raw(self.tiny_tree, clock=lambda: now[0], total_time=1, timeout=30)
        self.assertEqual(r["state"], "limit_stop")
        self.assertFalse(r["complete_inventory"])
        self.assertEqual(c.log[-1]["outcome"], "limit_stop")
        self.assertNotIn("ok", [e["outcome"] for e in c.log if e["path"].startswith("/api/v1/folder")])
        self.counted(c, r)

    def test_attempt_expiry_during_final_decode(self):
        now = [0.0]
        with self.slow_decode(now, {1}):
            c, r = self.run_raw(self.tiny_tree, clock=lambda: now[0], total_time=60, timeout=1, waits=())
        self.assertEqual(r["state"], "error_stop")          # attempt timeout, no retries left
        self.assertFalse(r["complete_inventory"])
        self.assertEqual(c.log[-1]["outcome"], "timeout")
        self.counted(c, r)

    def test_attempt_expiry_during_decode_then_retry_succeeds(self):
        now = [0.0]
        with self.slow_decode(now, {1}):
            c, r = self.run_raw(self.tiny_tree, clock=lambda: now[0], total_time=60, timeout=1)
        self.assertEqual([e["outcome"] for e in c.log], ["ok", "ok", "timeout", "ok"])
        self.assertTrue(r["complete_inventory"])
        self.counted(c, r)

    def test_stage_check_before_certifying(self):
        now = [0.0]
        orig = inv.Client.listing

        def listing(client, *a, **k):
            out = orig(client, *a, **k)
            if a[0] == "folder":
                now[0] = 2.0                             # expiry after the last page was accepted
            return out
        with unittest.mock.patch.object(inv.Client, "listing", listing):
            c, r = self.run_raw(self.tiny_tree, clock=lambda: now[0], total_time=1)
        self.assertEqual(r["state"], "limit_stop")
        self.assertFalse(r["complete_inventory"])

    def test_tiny_tree_completes(self):
        c, r = self.run_raw(self.tiny_tree)
        self.assertTrue(r["complete_inventory"])

    def test_backoff_longer_than_time_left(self):
        now = [0.0]
        def sleep(t):
            self.sleeps.append(t)
            now[0] += t
        def s(srv, conn, path, n):
            srv.send(conn, b"HTTP/1.1 503 Busy\r\nContent-Length: 0\r\n\r\n")
        c, r = self.run_raw(s, clock=lambda: now[0], total_time=10, waits=(5, 20), sleep=sleep)
        self.assertEqual(r["state"], "limit_stop")
        self.assertEqual(self.sleeps, [5])             # the 20 s wait would pass the deadline: not slept
        self.assertEqual(c.attempts, 2)

    def gz_script(self, mangle, only_items=False):
        good = Fake()
        def s(srv, conn, path, n):
            path_, _, query = path.partition("?")
            q = {k: [v] for k, v in (kv.split("=", 1) for kv in query.split("&") if kv)}
            status, hdr, body, _ = good.respond(path_, q)
            extra = b""
            if not only_items or (path_ == "/api/v1/item" and q.get("folderId") == ["f2"]):
                body = mangle(gzip.compress(body))
                extra = b"Content-Encoding: gzip\r\n"
            h = b"".join(b"%s: %s\r\n" % (k.encode(), v.encode()) for k, v in hdr.items())
            srv.send(conn, HEAD + h + extra + b"Content-Length: %d\r\n\r\n" % len(body) + body)
        return s

    def test_truncated_gzip_retried_then_stops(self):
        c, r = self.run_raw(self.gz_script(lambda b: b[:-5]))
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual([e["outcome"] for e in c.log], ["decode_truncated"] * 3)
        self.assertEqual(r["collections_seen"], [])
        self.counted(c, r)

    def test_truncated_empty_page_never_certifies(self):
        c, r = self.run_raw(self.gz_script(lambda b: b[:-5], only_items=True))
        self.assertEqual(r["state"], "error_stop")
        self.assertFalse(r["complete_inventory"])
        self.assertIn("decode_truncated", [e["outcome"] for e in c.log])

    def test_invalid_gzip(self):
        c, r = self.run_raw(self.gz_script(lambda b: b"not gzip at all"))
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual(c.log[-1]["outcome"], "decode_error")
        self.counted(c, r)

    def test_trailing_data_after_gzip(self):
        c, r = self.run_raw(self.gz_script(lambda b: b + b"xx"))
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual(c.log[-1]["outcome"], "decode_trailing_data")

    def test_gzip_complete_accepted(self):
        c, r = self.run_raw(self.gz_script(lambda b: b))
        self.assertTrue(r["complete_inventory"])
        self.assertEqual(r["bytes_counted"], self.raw.sent)


if __name__ == "__main__":
    unittest.main()
