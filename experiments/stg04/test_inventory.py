"""Offline tests for the A1 inventory client against a local fake Girder server."""
import gzip
import json
import threading
import unittest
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
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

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
        self.assertFalse(any(q.get("parentId") == ["g1"] for _, q in self.fake.requests))

    def test_unresolved_size_partial(self):
        self.fake.sizes["ih"] = None
        r = inv.inventory(self.client())
        self.assertFalse(r["complete_inventory"])
        self.assertEqual(r["state"], "complete")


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

        def chunked(path, q):
            s, h, b, _ = Fake.page(self.fake, self.fake.collections, q)
            return s, h, b, "chunked"
        self.fake.hook = lambda p, q: chunked(p, q) if p == "/api/v1/collection" else None
        body_len = len(json.dumps(self.fake.collections).encode())
        r = inv.inventory(self.client(cap=body_len))     # exactly the body: completion unknowable
        self.assertEqual(r["state"], "cap_stop")
        self.assertEqual(r["bytes_counted"], body_len)

    def test_compressed_bytes_counted_encoded(self):
        def gz(path, q):
            if path == "/api/v1/collection":
                s, h, b, m = self.fake.page(self.fake.collections, q)
                return s, dict(h, **{"Content-Encoding": "gzip"}), gzip.compress(b), m
        self.fake.hook = gz
        c = self.client()
        r = inv.inventory(c)
        self.assertEqual(r["state"], "complete")
        first = c.log[0]
        self.assertEqual(first["bytes"], len(gzip.compress(json.dumps(self.fake.collections[:500]).encode())))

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
        self.assertEqual(self.sleeps, [0.01])

    def test_error_bodies_counted_and_retries_exhausted(self):
        self.fake.hook = lambda p, q: (503, {}, b"x"*123, "length")
        c = self.client()
        r = inv.inventory(c)
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual(c.attempts, 3)
        self.assertEqual(r["bytes_counted"], 3*123)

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


if __name__ == "__main__":
    unittest.main()
