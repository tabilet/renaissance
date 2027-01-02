"""Offline tests for A1 amendment 1 (SDSC Cloud listing) against a local fake Swift server."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from experiments.stg04 import inventory_sdsc as sd

GB = 10**9


class Swift:
    """A fake public Swift container: objects {name: bytes}, listings as Swift answers them."""

    def __init__(self):
        self.objects = {}
        self.server_limit = 10000
        self.refuse_root = None          # e.g. 403 for the Data/ listing
        self.hook = None                 # hook(q) -> (status, body) or None
        self.requests = []
        self.sent = 0

    def add_run(self, run, sizes, files_per_rd=3, unit=GB):
        """sizes: {rd_number: size in unit}; each RD folder gets files_per_rd objects."""
        for n, s in sizes.items():
            total = round(s * unit)
            part = total // files_per_rd
            for k in range(files_per_rd):
                b = part if k < files_per_rd - 1 else total - part * (files_per_rd - 1)
                self.objects[f"Data/{run}/RD{n:04d}/RD{n:04d}.cpu{k:04d}"] = b
            self.objects[f"Data/{run}/RD{n:04d}/RD{n:04d}.hierarchy"] = 0
        self.objects[f"Data/{run}/MergerTree/tree_0_0_0.dat"] = 1234
        self.objects[f"Data/{run}/star_count.txt"] = 3000

    def listing(self, q):
        prefix = q.get("prefix", [""])[0]
        delim = q.get("delimiter", [None])[0]
        marker = q.get("marker", [None])[0]
        limit = min(int(q["limit"][0]), self.server_limit)
        out, seen = [], set()
        for name in sorted(self.objects, key=lambda s: s.encode()):
            if not name.startswith(prefix):
                continue
            key, entry = name, {"name": name, "bytes": self.objects[name], "hash": "h", "last_modified": "t",
                                "content_type": "application/octet-stream"}
            if delim:
                rest = name[len(prefix):]
                if delim in rest:
                    key = prefix + rest.split(delim)[0] + delim
                    entry = {"subdir": key}
            if marker is not None and key.encode() <= marker.encode():
                continue
            if key in seen:
                continue
            seen.add(key)
            out.append(entry)
            if len(out) == limit:
                break
        return out

    def respond(self, path, q):
        self.requests.append((path, q))
        if self.hook:
            r = self.hook(q)
            if r is not None:
                return r
        if path != sd.CONTAINER_PATH:
            return 404, b"no"
        if self.refuse_root and q.get("prefix") == ["Data/"]:
            return self.refuse_root, b"denied"
        return 200, json.dumps(self.listing(q)).encode()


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
            status, body = fake.respond(u.path, parse_qs(u.query))
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


# eight hosted outputs at RD numbers rising as redshift falls, plus earlier and in-between outputs
HOSTED_RD = {22.0: 20, 18.0: 28, 16.0: 34, 15.0: 37, 14.0: 41, 12.5: 50, 12.0: 55, 11.9: 56}


def normal_bg_sizes(unit_scale=1.0, skew=None):
    sizes = {HOSTED_RD[z]: s * unit_scale for z, s in sd.RSL_HOSTED}
    for n in range(3, 78):
        sizes.setdefault(n, 50 + n)               # non-hosted outputs, never within 0.1 % of a hosted size
    if skew:
        sizes.update(skew)
    return sizes


class Base(unittest.TestCase):
    def setUp(self):
        self.fake = Swift()
        self.srv = serve(self.fake)
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def client(self, **kw):
        kw.setdefault("waits", (0.01, 0.02))
        kw.setdefault("sleep", lambda t: None)
        return sd.SwiftClient("127.0.0.1", scheme="http", port=self.srv.server_address[1], _test_server=True, **kw)

    def run_inv(self, **kw):
        c = self.client(**kw)
        r = sd.inventory(c)
        self.assertEqual(r["bytes_counted"], sum(e["bytes"] for e in c.log))
        return c, r


class TestRequests(Base):
    def test_production_guard(self):
        for kw in (dict(host="girder.rensimlab.xyz"), dict(scheme="http"), dict(port=8443)):
            with self.assertRaises(ValueError):
                sd.SwiftClient(**kw)
        sd.SwiftClient()                                   # no request is made

    def test_allowlist(self):
        c = self.client()
        bad = [("download", {"format": "json", "prefix": "Data/", "limit": 10}),
               ("list", {"format": "xml", "prefix": "Data/", "limit": 10}),
               ("list", {"format": "json", "prefix": "Other/", "limit": 10}),
               ("list", {"format": "json", "prefix": "Data", "limit": 10}),
               ("list", {"format": "json", "prefix": "Data/", "limit": 1001}),
               ("list", {"format": "json", "prefix": "Data/", "limit": True}),
               ("list", {"format": "json", "prefix": "Data/", "limit": 10, "delimiter": "_"}),
               ("list", {"format": "json", "prefix": "Data/", "limit": 10, "end_marker": "x"}),
               ("list", {"format": "json", "prefix": "Data/a/", "limit": 10, "marker": "Data/b"})]
        for kind, p in bad:
            with self.assertRaises(sd.Stop, msg=str(p)):
                c.path(kind, p)
        p = c.path("list", {"format": "json", "prefix": "Data/Normal_region1/", "limit": 10, "delimiter": "/"})
        self.assertEqual(p, sd.CONTAINER_PATH + "?delimiter=%2F&format=json&limit=10&prefix=Data%2FNormal_region1%2F")

    def test_only_container_listings_requested(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.run_inv()
        for path, q in self.fake.requests:
            self.assertEqual(path, sd.CONTAINER_PATH)
            self.assertEqual(q["format"], ["json"])
            self.assertTrue(q["prefix"][0].startswith("Data/"))


class TestIdentification(Base):
    def test_identified_and_complete(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.add_run("Rarepeak_LWB", {30: 200.0})
        c, r = self.run_inv()
        self.assertEqual(r["state"], "complete", r["reason"])
        self.assertTrue(r["complete_inventory"])
        self.assertEqual(r["candidate"], "Data/Normal_region1/")
        self.assertEqual(r["candidate_by"], "only normal* folder")
        self.assertEqual(r["identification"]["unit"], "GB")
        self.assertTrue(r["identification"]["provisional"])
        self.assertIn("independent run provenance", r["identification"]["note"])
        self.assertEqual(r["targets"], {"22.0": "Data/Normal_region1/RD0020/", "18.0": "Data/Normal_region1/RD0028/",
                                        "16.0": "Data/Normal_region1/RD0034/", "15.0": "Data/Normal_region1/RD0037/"})
        listed = {d for d, f in r["folders"].items() if f["rd"] is not None}
        self.assertEqual(min(int(d[-5:-1]) for d in listed), 20)      # stops at the z = 22 match
        self.assertFalse(any("RD0019" in q["prefix"][0] for _, q in self.fake.requests))
        self.assertFalse(any("Rarepeak" in q["prefix"][0] for _, q in self.fake.requests))
        names = {o["name"] for o in r["objects"]}
        self.assertIn("Data/Normal_region1/RD0037/RD0037.cpu0000", names)
        self.assertNotIn("Data/Normal_region1/RD0041/RD0041.cpu0000", names)   # non-target: totals only
        self.assertIn("Data/Normal_region1/MergerTree/tree_0_0_0.dat", names)
        self.assertEqual(r["bytes_counted"], self.fake.sent)

    def test_gib_convention(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes(), unit=2**30)
        c, r = self.run_inv()
        self.assertEqual(r["identification"]["unit"], "GiB")
        self.assertTrue(r["complete_inventory"])

    def test_named_normal_bg_preferred(self):
        self.fake.add_run("Normal_region1", {5: 1.0})
        self.fake.add_run("normal-BG", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertEqual((r["candidate"], r["candidate_by"]), ("Data/normal-BG/", "name"))
        self.assertTrue(r["complete_inventory"])

    def test_two_normal_folders_stop(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.add_run("Normal_region2", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertEqual(len(r["run_folders_seen"]), 2)
        self.assertEqual(len(self.fake.requests), 2)      # the Data/ listing and its empty end page

    def test_root_refused_uses_fixed_candidate(self):
        self.fake.refuse_root = 403
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertEqual(r["candidate_by"], "fallback")
        self.assertTrue(r["complete_inventory"])

    def test_first_request_refused_only(self):
        self.fake.refuse_root = 404
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv()
        roots = [q for _, q in self.fake.requests if q["prefix"] == ["Data/"]]
        self.assertEqual(len(roots), 1)
        self.assertNotIn("marker", roots[0])
        self.assertEqual(r["candidate_by"], "fallback")
        self.assertEqual(r["run_folders_seen"], [])

    def interrupted_root(self, status):
        """Dots' case (3ba91e4): the first Data/ page names Normal_BG; the next marker page fails."""
        self.fake.server_limit = 2
        self.fake.add_run("Normal_BG", {5: 1.0})
        self.fake.add_run("Normal_other", {5: 1.0})
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.hook = lambda q: (status, b"denied") if q.get("prefix") == ["Data/"] and "marker" in q else None
        c, r = self.run_inv()
        self.assertEqual(r["run_folders_seen"], ["Data/Normal_BG/", "Data/Normal_other/"])
        self.assertIsNone(r["candidate"])
        self.assertIsNone(r["candidate_by"])
        self.assertFalse(r["complete_inventory"])
        self.assertTrue(any(x["where"] == "Data/" for x in r["partial"]))
        self.assertIn("incomplete after 1 page", r["reason"])
        self.assertEqual({q["prefix"][0] for _, q in self.fake.requests}, {"Data/"})   # no candidate request
        self.assertNotIn("fixed candidate", " ".join(r["notes"]))
        return r

    def test_refusal_after_a_root_page_keeps_names_and_stops(self):
        for status in (401, 403, 404):
            with self.subTest(status=status):
                self.fake.objects.clear()
                self.fake.requests.clear()
                r = self.interrupted_root(status)
                self.assertEqual(r["state"], "error_stop")

    def test_server_error_after_a_root_page_keeps_names_and_stops(self):
        r = self.interrupted_root(503)
        self.assertEqual(r["state"], "error_stop")
        self.assertIn("retries exhausted", r["reason"])

    def test_root_server_error_stops(self):
        self.fake.refuse_root = 503
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertEqual(r["state"], "error_stop")

    def test_not_normal_bg(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes(skew={HOSTED_RD[16.0]: 125.0}))
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("not identified", r["reason"])
        self.assertFalse(r["complete_inventory"])
        self.assertIsNone(r["targets"])
        self.assertEqual(r["objects"], [])
        self.assertIn("z=16.0", r["identification"]["tried"]["GB"])
        self.assertEqual(len([f for f in r["folders"].values() if f["rd"]]), 75)    # all listed, none matched

    def test_mixed_units_not_identified(self):
        sizes = normal_bg_sizes(skew={HOSTED_RD[11.9]: 159.24 * 2**30 / GB})   # one folder in GiB
        self.fake.add_run("Normal_region1", sizes)
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")

    def test_ambiguous_match(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes(skew={57: 159.25}))    # within 0.1 % of 159.24
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("2 folders", r["identification"]["tried"]["GB"])

    def test_order_violation(self):
        s = normal_bg_sizes()
        s[HOSTED_RD[18.0]], s[HOSTED_RD[16.0]] = s[HOSTED_RD[16.0]], s[HOSTED_RD[18.0]]
        self.fake.add_run("Normal_region1", s)
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("RD numbers", r["identification"]["tried"]["GB"])

    def test_identification_budget(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes(skew={HOSTED_RD[22.0]: 1.0}), files_per_rd=60)
        sd_budget = sd.IDENT_BUDGET
        try:
            sd.IDENT_BUDGET = 60_000
            c, r = self.run_inv(cap=10**9)
        finally:
            sd.IDENT_BUDGET = sd_budget
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("budget", r["reason"])
        self.assertGreaterEqual(r["bytes_counted"], 60_000)

    def test_rest_budget_partial(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        saved = sd.REST_BUDGET
        try:
            sd.REST_BUDGET = 0
            c, r = self.run_inv()
        finally:
            sd.REST_BUDGET = saved
        self.assertEqual(r["state"], "complete")
        self.assertFalse(r["complete_inventory"])
        self.assertTrue(any(p["note"] == "not listed: budget" for p in r["partial"]))

    def test_unresolved_size_blocks_match(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        orig = self.fake.listing

        def bad(q):
            out = orig(q)
            for e in out:
                if e.get("name", "").endswith("RD0034.cpu0001"):
                    e["bytes"] = True
            return out
        self.fake.listing = bad
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIsNone(r["folders"]["Data/Normal_region1/RD0034/"]["bytes"])

    def test_cap_stop(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv(cap=5000)
        self.assertEqual(r["state"], "cap_stop")
        self.assertEqual(r["bytes_counted"], 5000)


class TestPagination(Base):
    def test_short_pages_not_final(self):
        self.fake.server_limit = 2
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertTrue(r["complete_inventory"])

    def test_marker_progression(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c = self.client()
        st, out, _ = c.listing("Data/Normal_region1/RD0020/", limit=2)
        self.assertEqual(st, "complete")
        self.assertEqual(len(out), 4)
        markers = [q.get("marker", [None])[0] for _, q in self.fake.requests]
        self.assertEqual(markers, [None, "Data/Normal_region1/RD0020/RD0020.cpu0001",
                                   "Data/Normal_region1/RD0020/RD0020.hierarchy"])

    def page_hook(self, page):
        def hook(q):
            if q.get("prefix") == ["Data/Normal_region1/RD0077/"] and "marker" not in q:
                return 200, json.dumps(page).encode()
        return hook

    def check_inconsistent(self, page, word):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.hook = self.page_hook(page)
        c = self.client()
        st, out, note = c.listing("Data/Normal_region1/RD0077/")
        self.assertEqual(st, "inconsistent")
        self.assertIn(word, note)

    def test_names_not_increasing(self):
        p = "Data/Normal_region1/RD0077/"
        self.check_inconsistent([{"name": p + "b", "bytes": 1}, {"name": p + "a", "bytes": 1}], "increasing")

    def test_repeated_name(self):
        p = "Data/Normal_region1/RD0077/"
        self.check_inconsistent([{"name": p + "a", "bytes": 1}, {"name": p + "a", "bytes": 1}], "increasing")

    def test_outside_prefix(self):
        self.check_inconsistent([{"name": "Data/Other/x", "bytes": 1}], "outside")

    def test_not_a_list(self):
        self.check_inconsistent({"name": "x"}, "not a list")

    def test_folder_entry_without_delimiter(self):
        self.check_inconsistent([{"subdir": "Data/Normal_region1/RD0077/x/"}], "bad folder")

    def test_inconsistent_rd_listing_is_partial_and_blocks_match(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        p = "Data/Normal_region1/RD0056/"
        self.fake.hook = lambda q: (200, json.dumps([{"name": p + "b", "bytes": 1}, {"name": p + "a", "bytes": 1}]).encode()) \
            if q.get("prefix") == [p] else None
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertTrue(any(x["where"] == p for x in r["partial"]))


if __name__ == "__main__":
    unittest.main()
