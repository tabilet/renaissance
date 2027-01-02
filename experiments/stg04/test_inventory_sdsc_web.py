"""Offline tests for A1 amendment 2 (SDSC staticweb listings) against a local fake staticweb server.

The fake renders pages with the HTML template of Swift's staticweb _listing() and Swift's
human_readable(), from one backend listing with delimiter "/" and a listing limit (no pagination).
"""
import html
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlsplit

from experiments.stg04 import inventory_sdsc_web as w

GB = 10**9
MiB = 2**20


class StaticWeb:
    def __init__(self):
        self.objects = {}                 # name -> bytes
        self.listing_limit = 10000        # the cluster's container listing limit
        self.old_hrefs = False            # older staticweb: href without "./" and dots unescaped
        self.refuse = {}                  # prefix -> status
        self.hook = None                  # hook(prefix) -> (status, ctype, body[, headers]) or None
        self.info = "auto"                # /info document: "auto" (the listing limit), None (404) or a value
        self.requests = []
        self.sent = 0

    def add_run(self, run, sizes, unit=GB, file_bytes=500 * MiB):
        """sizes: {rd: size in unit}; files of about file_bytes each, the last one taking the rest."""
        for n, s in sizes.items():
            total = round(s * unit)
            k, rest = 0, total
            while rest > 0:
                b = min(file_bytes, rest)
                self.objects[f"Data/{run}/RD{n:04d}/RD{n:04d}.cpu{k:04d}"] = b
                rest -= b
                k += 1
            self.objects[f"Data/{run}/RD{n:04d}/RD{n:04d}.hierarchy"] = 0
        self.objects[f"Data/{run}/MergerTree/tree_0_0_0.dat"] = 1234
        self.objects[f"Data/{run}/star_count.txt"] = 3000

    def backend(self, prefix):
        out, seen = [], set()
        for name in sorted(self.objects, key=lambda s: s.encode()):
            if not name.startswith(prefix):
                continue
            rest = name[len(prefix):]
            if "/" in rest:
                key = prefix + rest.split("/")[0] + "/"
                entry = {"subdir": key}
            else:
                key = name
                entry = {"name": name, "bytes": self.objects[name], "content_type": "application/octet-stream",
                         "last_modified": "2015-04-09T12:00:00.000000", "hash": "h"}
            if key in seen:
                continue
            seen.add(key)
            out.append(entry)
            if len(out) == self.listing_limit:
                break
        return out

    def render(self, prefix, listing):
        label = w.CONTAINER_PATH + "/" + prefix
        body = ('<!DOCTYPE html>\n<html>\n <head>\n  <title>Listing of %s</title>\n'
                '  <style type="text/css">\n   h1 {font-size: 1em; font-weight: bold;}\n  </style>\n'
                ' </head>\n <body>\n  <h1 id="title">Listing of %s</h1>\n  <table id="listing">\n'
                '   <tr id="heading">\n    <th class="colname">Name</th>\n    <th class="colsize">Size</th>\n'
                '    <th class="coldate">Date</th>\n   </tr>\n' % (html.escape(label), html.escape(label)))
        body += ('   <tr id="parent" class="item">\n    <td class="colname"><a href="../">../</a></td>\n'
                 '    <td class="colsize">&nbsp;</td>\n    <td class="coldate">&nbsp;</td>\n   </tr>\n')

        def href(n):
            return quote(n) if self.old_hrefs else "./" + quote(n).replace(".", "%2E")
        for item in listing:
            if "subdir" in item:
                sub = item["subdir"][len(prefix):]
                body += ('   <tr class="item subdir">\n    <td class="colname"><a href="%s">%s</a></td>\n'
                         '    <td class="colsize">&nbsp;</td>\n    <td class="coldate">&nbsp;</td>\n   </tr>\n'
                         % (href(sub), html.escape(sub)))
        for item in listing:
            if "name" in item:
                n = item["name"][len(prefix):]
                body += ('   <tr class="item type-application type-octet-stream">\n'
                         '    <td class="colname"><a href="%s">%s</a></td>\n    <td class="colsize">%s</td>\n'
                         '    <td class="coldate">%s</td>\n   </tr>\n'
                         % (href(n), html.escape(n), w.human_readable(item["bytes"]),
                            item["last_modified"].split(".")[0].replace("T", " ")))
        return body + '  </table>\n </body>\n</html>\n'

    def respond(self, path):
        self.requests.append(path)
        if path == w.INFO_PATH:
            if self.info is None:
                return 404, "text/html", b"<html>Not Found</html>"
            doc = {"swift": {"container_listing_limit": self.listing_limit}} if self.info == "auto" else self.info
            return 200, "application/json; charset=utf-8", json.dumps(doc).encode()
        if not path.startswith(w.CONTAINER_PATH + "/") or not path.endswith("/"):
            return 404, "text/plain", b"not here"
        prefix = unquote(path[len(w.CONTAINER_PATH) + 1:])
        if self.hook:
            r = self.hook(prefix)
            if r is not None:
                return r
        if prefix in self.refuse:
            return self.refuse[prefix], "text/html", b"<html>refused</html>"
        listing = self.backend(prefix)
        if not listing:
            return 404, "text/html", b"<html>Not Found</html>"
        return 200, "text/html; charset=UTF-8", self.render(prefix, listing).encode()


def serve(fake):
    class Counting:
        def __init__(self, w_):
            self.w = w_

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
            status, ctype, body, *extra = fake.respond(u.path if not u.query else u.path + "?" + u.query)
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            for k, v in (extra[0] if extra else {}).items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):   # the client ended the response early
                pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


HOSTED_RD = {22.0: 20, 18.0: 28, 16.0: 34, 15.0: 37, 14.0: 41, 12.5: 50, 12.0: 55, 11.9: 56}


def one(r):
    """The record of a run with exactly one candidate folder."""
    assert len(r["candidates"]) == 1, [c["path"] for c in r["candidates"]]
    return r["candidates"][0]


def normal_bg_sizes(skew=None):
    sizes = {HOSTED_RD[z]: s for z, s in w.RSL_HOSTED}
    for n in range(3, 78):
        sizes.setdefault(n, 30 + n * 0.37)          # 31 to 58.5: far from every hosted size
    if skew:
        sizes.update(skew)
    return sizes


class Base(unittest.TestCase):
    def setUp(self):
        self.fake = StaticWeb()
        self.srv = serve(self.fake)
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def client(self, **kw):
        kw.setdefault("waits", (0.01, 0.02))
        kw.setdefault("sleep", lambda t: None)
        return w.WebClient("127.0.0.1", scheme="http", port=self.srv.server_address[1], _test_server=True, **kw)

    def run_inv(self, **kw):
        c = self.client(**kw)
        r = w.inventory(c)
        self.assertEqual(r["bytes_counted"], sum(e["bytes"] for e in c.log))
        self.assertEqual(self.fake.requests[:1], [w.INFO_PATH])            # /info once, first
        for p in self.fake.requests[1:]:              # then only folder pages, never an object or a query
            self.assertTrue(p.startswith(w.CONTAINER_PATH + "/Data/") and p.endswith("/") and "?" not in p, p)
        return c, r


class TestSizes(unittest.TestCase):
    def test_bounds_cover_every_byte_count(self):
        import random
        rng = random.Random(4)
        for b in [0, 1, 1023, 1024, 1535, 1536, 2**20 - 512, 2**30, 5 * 2**40] + \
                 [rng.randrange(0, 2**45) for _ in range(5000)]:
            lo, hi = w.size_bounds(w.human_readable(b))
            self.assertLessEqual(lo, b)
            self.assertLessEqual(b, hi)
            lo2, hi2 = w.size_bounds(w.human_readable(b, w._round_half_up))
            self.assertLessEqual(lo2, b)
            self.assertLessEqual(b, hi2)

    def test_bounds_are_tight(self):
        self.assertEqual(w.size_bounds("1Ki"), (1024, 1535))
        lo, hi = w.size_bounds("26Mi")
        self.assertEqual(w.human_readable(lo), "26Mi")
        self.assertEqual(w.human_readable(hi), "26Mi")
        self.assertNotEqual(w.human_readable(lo - 1), "26Mi")
        self.assertNotEqual(w.human_readable(hi + 1), "26Mi")

    def test_unprintable(self):
        for t in ("1024", "1023 Ki", "1.5Gi", "", "26M", None, "-1"):
            self.assertIsNone(w.size_bounds(t), t)


class TestRequests(Base):
    def test_production_guard(self):
        for kw in (dict(host="girder.rensimlab.xyz"), dict(scheme="http"), dict(port=8443)):
            with self.assertRaises(ValueError):
                w.WebClient(**kw)
        w.WebClient()

    def test_allowlist(self):
        c = self.client()
        bad = [("list", {"prefix": "Data/"}), ("page", {"prefix": "Data/", "format": "json"}),
               ("page", {"prefix": "Other/"}), ("page", {"prefix": "Data"}), ("page", {"prefix": "Data/x"}),
               ("page", {"prefix": "Data/../"}), ("page", {"prefix": "Data//"}), ("page", {"prefix": "Data/./"}),
               ("page", {"prefix": "Data/a?b/"}), ("page", {"prefix": "Data/a#/"}), ("page", {"prefix": "Data/a b/"}),
               ("page", {"prefix": "Data/a\\b/"}), ("page", {"prefix": 5})]
        for kind, p in bad:
            with self.assertRaises(w.Stop, msg=str(p)):
                c.path(kind, p)
        self.assertEqual(c.path("page", {"prefix": "Data/Normal_region1/RD0020/"}),
                         w.CONTAINER_PATH + "/Data/Normal_region1/RD0020/")

    def test_not_html_stops(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.hook = lambda p: (200, "application/json", b"[]") if p == "Data/" else None
        c, r = self.run_inv()
        self.assertEqual(r["state"], "error_stop")
        self.assertIn("not an HTML listing", r["reason"])
        self.assertEqual(len(c.log), 2)

    def test_non_listing_refused_at_headers(self):
        # an object or index file served for a folder path: refused before its body is read
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        big = b"\0" * (4 * MiB)
        self.fake.hook = lambda p: (200, "application/octet-stream", big) \
            if p == "Data/Normal_region1/RD0020/" else None
        c, r = self.run_inv()
        self.assertEqual(r["state"], "error_stop")
        self.assertIn("not an HTML listing", r["reason"])
        self.assertEqual(c.log[-1]["outcome"], "not_a_listing")
        self.assertLessEqual(c.log[-1]["bytes"], 8192)          # headers read in 4,096-byte reads; body unread
        self.assertNotIn("Data/Normal_region1/RD0020/", one(r)["folders"])

    def test_object_headers_mark_page_unusable(self):
        # an HTML index object served in place of a listing: ended at its headers, never used
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        orig = self.fake.render

        def hook(p):
            if p == "Data/Normal_region1/RD0020/":
                body = orig(p, self.fake.backend(p)).encode() + b"<!-- " + b"x" * (2 * MiB) + b" -->"
                return 200, "text/html", body, {"Etag": "0123", "X-Object-Meta-Note": "x"}
        self.fake.hook = hook
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        f = one(r)["folders"]["Data/Normal_region1/RD0020/"]
        self.assertEqual(f["listing"], "inconsistent")
        self.assertIn("object headers", f["note"])
        self.assertIsNone(f["bytes_min"])
        self.assertIsNone(one(r)["identification"])
        marked = [e for e in c.log if "object_headers" in e]
        self.assertEqual(len(marked), 1)
        self.assertEqual(sorted(marked[0]["object_headers"]), ["etag", "x-object-meta-note"])
        self.assertEqual(marked[0]["outcome"], "object_headers")
        self.assertLessEqual(marked[0]["bytes"], 8192)        # the 2 MiB body is never read
        self.assertEqual(sum(e["outcome"] == "ok" for e in c.log), len(c.log) - 1)
        # the candidate stops at that page: no lower RD page is requested (draft 12)
        self.assertEqual(one(r)["state"], "stopped")
        self.assertIn("RD0020", one(r)["reason"])
        self.assertEqual(list(one(r)["folders"])[-1], "Data/Normal_region1/RD0020/")
        self.assertEqual(len(one(r)["folders"]), sum(int(d[-5:-1]) >= 20 for d in one(r)["rd_folders"]))
        lower = [p for p in self.fake.requests if "/RD00" in p and int(p.rstrip("/")[-4:]) < 20]
        self.assertEqual(lower, [])

    def test_object_headers_on_candidate_stop(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        orig = self.fake.render
        self.fake.hook = lambda p: (200, "text/html", orig(p, self.fake.backend(p)).encode(), {"Etag": "1"}) \
            if p == "Data/Normal_region1/" else None
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertEqual(one(r)["state"], "stopped")
        self.assertIn("candidate page inconsistent", one(r)["reason"])
        self.assertEqual(one(r)["rd_folders"], [])
        self.assertEqual(c.log[-1]["outcome"], "object_headers")

    def test_info_must_be_json(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        orig = self.fake.respond

        def respond(path):
            r = orig(path)
            return (200, "text/html", b"<html>info</html>") if path == w.INFO_PATH else r
        self.fake.respond = respond
        c, r = self.run_inv()
        self.assertFalse(r["coverage"]["verified"])
        self.assertIn("not JSON", r["coverage"]["note"])
        self.assertFalse(one(r)["identification"]["identified"])


class TestIdentification(Base):
    def test_proposed_mapping_is_diagnostic(self):
        # every page fits under the advertised limit, but nothing shows a page is exhaustive
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.add_run("Rarepeak_LWB", {30: 200.0})
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("diagnostic only", r["reason"])
        self.assertFalse(r["complete_inventory"])
        self.assertEqual((r["candidate_paths"], r["candidate_by"]), (["Data/Normal_region1/"], "only normal* folder"))
        self.assertEqual(r["coverage"]["advertised_limit"], 10000)
        self.assertFalse(r["coverage"]["verified"])
        ident = one(r)["identification"]
        self.assertFalse(ident["identified"])
        self.assertIsNone(ident["match"])
        self.assertTrue(ident["diagnostic_unique_fit"])
        self.assertIn("GB", ident["unit"])
        self.assertEqual(ident["diagnostic_targets"],
                         {"22.0": "Data/Normal_region1/RD0020/", "18.0": "Data/Normal_region1/RD0028/",
                          "16.0": "Data/Normal_region1/RD0034/", "15.0": "Data/Normal_region1/RD0037/"})
        self.assertIsNone(r["targets"])
        self.assertEqual(len([f for f in one(r)["folders"].values() if f["rd"]]), 75)     # every RD folder read
        self.assertTrue(all(f["listing"] == "unverified" for f in one(r)["folders"].values()))
        f = one(r)["folders"]["Data/Normal_region1/RD0020/"]
        true = round(109.54 * GB)
        self.assertLessEqual(f["bytes_min"], true)
        self.assertLessEqual(true, f["bytes_max"])
        self.assertEqual(one(r)["other_folders"], ["Data/Normal_region1/MergerTree/"])
        self.assertFalse(any("MergerTree" in p or "Rarepeak" in p for p in self.fake.requests))
        self.assertEqual(r["bytes_counted"], self.fake.sent)

    def test_gib_convention(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes(), unit=2**30)
        c, r = self.run_inv()
        self.assertTrue(one(r)["identification"]["diagnostic_unique_fit"], r["reason"])
        self.assertIn("GiB", one(r)["identification"]["unit"])

    def test_older_staticweb_hrefs(self):
        self.fake.old_hrefs = True
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertTrue(one(r)["identification"]["diagnostic_unique_fit"], r["reason"])

    def test_small_files_are_ambiguous(self):
        # 26 MiB files print with about 2 % uncertainty each, so z = 12 and z = 11.9 (0.6 % apart)
        # cannot be told from their neighbours
        sizes = normal_bg_sizes(skew={57: 159.9, 54: 157.6})
        self.fake.add_run("Normal_region1", sizes, file_bytes=26 * MiB + 400_000)
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertFalse(one(r)["identification"]["diagnostic_unique_fit"])
        self.assertIsNone(one(r)["identification"]["diagnostic_targets"])
        self.assertEqual(one(r)["identification"]["tried"]["GB"]["assignments"], "2 or more")
        self.assertIsNone(r["targets"])

    def test_named_normal_bg_preferred(self):
        self.fake.add_run("Normal_region1", {5: 1.0})
        self.fake.add_run("normal-BG", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertEqual((r["candidate_paths"], r["candidate_by"]), (["Data/normal-BG/"], "name"))
        self.assertTrue(one(r)["identification"]["diagnostic_unique_fit"])

    def test_two_normal_folders_both_read(self):
        # the layout amendment 2's run found: Normal_region/ and Normal_region1/, no Normal_BG
        self.fake.add_run("Normal_region", normal_bg_sizes(skew={HOSTED_RD[16.0]: 125.0}))
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.add_run("RarePeak", {30: 200.0})
        self.fake.add_run("Void_region", {30: 20.0})
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("diagnostic only", r["reason"])
        self.assertFalse(r["complete_inventory"])
        self.assertIsNone(r["targets"])
        self.assertEqual((r["candidate_paths"], r["candidate_by"]),
                         (["Data/Normal_region/", "Data/Normal_region1/"], "normal* folders"))
        a, b = r["candidates"]
        self.assertEqual((a["state"], b["state"]), ("diagnostic", "diagnostic"))
        self.assertEqual((len(a["folders"]), len(b["folders"])), (75, 75))
        self.assertEqual(a["budget_share"], w.IDENT_BUDGET // 2)
        self.assertFalse(a["identification"]["diagnostic_unique_fit"])
        self.assertTrue(b["identification"]["diagnostic_unique_fit"])
        self.assertFalse(b["identification"]["identified"])
        self.assertEqual(b["identification"]["diagnostic_targets"]["22.0"], "Data/Normal_region1/RD0020/")
        self.assertEqual(r["diagnostic_fits"], ["Data/Normal_region1/"])
        self.assertEqual(a["bytes_counted"] + b["bytes_counted"] + c.log[0]["bytes"] + c.log[1]["bytes"],
                         r["bytes_counted"])
        self.assertFalse(any("RarePeak" in p or "Void" in p for p in self.fake.requests))

    def test_both_normal_folders_fit_noted(self):
        self.fake.add_run("Normal_region", normal_bg_sizes())
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertEqual(r["diagnostic_fits"], ["Data/Normal_region/", "Data/Normal_region1/"])
        self.assertIn("more than one candidate has a unique diagnostic fit", r["notes"])
        self.assertTrue(all(not x["identification"]["identified"] for x in r["candidates"]))

    def test_one_candidate_stopping_does_not_stop_the_other(self):
        self.fake.listing_limit = 1000
        self.fake.add_run("Normal_region", normal_bg_sizes())
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        for k in range(999):                          # Normal_region/RD0060 is cut at 1,000 rows
            self.fake.objects[f"Data/Normal_region/RD0060/RD0060.part{k:04d}"] = 1
        c, r = self.run_inv()
        a, b = r["candidates"]
        self.assertEqual(a["state"], "stopped")
        self.assertIn("no total", a["reason"])
        self.assertIsNone(a["identification"])
        self.assertEqual(a["folders"]["Data/Normal_region/RD0060/"]["listing"], "cut")
        self.assertEqual(b["state"], "diagnostic")
        self.assertTrue(b["identification"]["diagnostic_unique_fit"])
        self.assertTrue(any("/Data/Normal_region1/RD" in p for p in self.fake.requests))
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("diagnostic only", r["reason"])

    def test_404_in_first_folder_interrupts_it(self):
        # Dots' draft-11 finding: an HTTP 404 stops the stage, and the folder being read must not
        # be recorded as having completed its comparison; the second folder is reported not read
        self.fake.add_run("Normal_region", normal_bg_sizes())
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.refuse = {"Data/Normal_region/RD0050/": 404}
        c, r = self.run_inv()
        self.assertEqual(r["state"], "error_stop")
        self.assertIn("404", r["reason"])
        a, b = r["candidates"]
        self.assertEqual(a["state"], "interrupted")
        self.assertIn("404", a["reason"])
        self.assertIsNone(a["identification"])
        self.assertTrue(a["outcome"].startswith("interrupted: stage stopped: error_stop"))
        self.assertEqual((b["path"], b["state"]), ("Data/Normal_region1/", "not_read"))
        self.assertEqual(b["bytes_counted"], 0)
        self.assertEqual(r["diagnostic_fits"], [])
        self.assertEqual(set(r["candidate_outcomes"]), {"Data/Normal_region/", "Data/Normal_region1/"})
        self.assertFalse(any("/Data/Normal_region1/" in p for p in self.fake.requests))
        self.assertFalse(r["complete_inventory"])

    def test_404_in_second_folder_keeps_first_result(self):
        self.fake.add_run("Normal_region", normal_bg_sizes())
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.refuse = {"Data/Normal_region1/RD0050/": 404}
        c, r = self.run_inv()
        self.assertEqual(r["state"], "error_stop")
        a, b = r["candidates"]
        self.assertEqual(a["state"], "diagnostic")
        self.assertTrue(a["identification"]["diagnostic_unique_fit"])
        self.assertFalse(a["identification"]["identified"])
        self.assertEqual(b["state"], "interrupted")
        self.assertIsNone(b["identification"])
        self.assertEqual(r["diagnostic_fits"], ["Data/Normal_region/"])
        self.assertIsNone(r["targets"])

    def test_outcome_reported_for_each_folder(self):
        # a fit in one folder is always reported beside the other folder's result
        self.fake.add_run("Normal_region", normal_bg_sizes(skew={HOSTED_RD[16.0]: 125.0}))
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv()
        o = r["candidate_outcomes"]
        self.assertEqual(list(o), ["Data/Normal_region/", "Data/Normal_region1/"])
        self.assertTrue(o["Data/Normal_region/"] == "no fit" or o["Data/Normal_region/"].startswith("no unique fit"))
        self.assertTrue(o["Data/Normal_region1/"].startswith("diagnostic unique fit (proposed mapping only"))
        self.assertEqual([x["outcome"] for x in r["candidates"]], list(o.values()))

    def test_unusable_rd_page_ends_that_folder_first(self):
        # Dots' draft-11 finding 2: after the first unusable RD page, the folder's lower RD pages
        # are not requested, and the next folder is read straight away
        self.fake.listing_limit = 1000
        self.fake.add_run("Normal_region", normal_bg_sizes())
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        for k in range(999):
            self.fake.objects[f"Data/Normal_region/RD0060/RD0060.part{k:04d}"] = 1
        c, r = self.run_inv()
        a, b = r["candidates"]
        self.assertEqual(list(a["folders"])[-1], "Data/Normal_region/RD0060/")
        reqs = [p.split("/Renaissance/", 1)[-1] for p in self.fake.requests[2:]]
        i = reqs.index("Data/Normal_region/RD0060/")
        self.assertEqual(reqs[i + 1], "Data/Normal_region1/")
        self.assertFalse(any(p.startswith("Data/Normal_region/RD") and int(p[-5:-1]) < 60 for p in reqs))
        self.assertEqual(b["state"], "diagnostic")

    def test_three_normal_folders_stop(self):
        for n in ("Normal_a", "Normal_b", "Normal_c"):
            self.fake.add_run(n, {5: 1.0})
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("3 normal*", r["reason"])
        self.assertEqual(r["candidates"], [])
        self.assertEqual(len(self.fake.requests), 2)

    def test_budget_share_per_candidate(self):
        self.fake.add_run("Normal_region", normal_bg_sizes())
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        saved = w.IDENT_BUDGET
        try:
            w.IDENT_BUDGET = 40_000            # 20,000 bytes each
            c, r = self.run_inv()
        finally:
            w.IDENT_BUDGET = saved
        for x in r["candidates"]:
            self.assertEqual(x["state"], "stopped")
            self.assertIn("budget share", x["reason"])
            self.assertLess(x["bytes_counted"], 20_000 + 30_000)   # at most one page past the share
            self.assertGreater(len(x["folders"]), 0)

    def test_root_refused_uses_fixed_candidate(self):
        for status in (401, 403, 404):
            with self.subTest(status=status):
                self.fake.objects.clear()
                self.fake.requests.clear()
                self.fake.refuse = {"Data/": status}
                self.fake.add_run("Normal_region1", normal_bg_sizes())
                c, r = self.run_inv()
                self.assertEqual(r["candidate_by"], "fallback")
                self.assertTrue(one(r)["identification"]["diagnostic_unique_fit"], r["reason"])
                self.assertEqual(self.fake.requests.count(w.CONTAINER_PATH + "/Data/"), 1)

    def test_root_server_error_stops(self):
        self.fake.refuse = {"Data/": 503}
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual(r["candidate_paths"], [])

    def test_root_page_cut_stops_without_fallback(self):
        # a Data/ page cut at the /info limit names Normal_BG but is not trusted
        self.fake.listing_limit = 2
        self.fake.add_run("Normal_BG", {5: 1.0})
        self.fake.add_run("Normal_other", {5: 1.0})
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("Data/ page cut", r["reason"])
        self.assertEqual(r["run_folders_seen"], ["Data/Normal_BG/", "Data/Normal_other/"])
        self.assertEqual(r["candidate_paths"], [])
        self.assertEqual(len(self.fake.requests), 2)

    def test_malformed_root_keeps_good_names(self):
        self.fake.add_run("Normal_BG", normal_bg_sizes())
        self.fake.add_run("Rarepeak_LWB", {30: 200.0})
        orig = self.fake.render
        self.fake.render = lambda p, l: orig(p, l).replace("  </table>", "<tr><td>?</td></tr>\n  </table>") \
            if p == "Data/" else orig(p, l)
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertEqual(r["run_folders_seen"], ["Data/Normal_BG/", "Data/Rarepeak_LWB/"])
        self.assertEqual(r["candidate_paths"], [])
        self.assertIn("unrecognized row", r["partial"][-1]["note"])

    def test_not_normal_bg(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes(skew={HOSTED_RD[16.0]: 125.0}))
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertEqual(one(r)["identification"]["tried"]["GB"]["assignments"], 0)
        self.assertEqual(one(r)["identification"]["tried"]["GB"]["folders_fitting_each"]["16.0"], 0)

    def test_mixed_units(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes(skew={HOSTED_RD[11.9]: 159.24 * 2**30 / GB}))
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")

    def test_order_violation(self):
        s = normal_bg_sizes()
        s[HOSTED_RD[18.0]], s[HOSTED_RD[16.0]] = s[HOSTED_RD[16.0]], s[HOSTED_RD[18.0]]
        self.fake.add_run("Normal_region1", s)
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertEqual(one(r)["identification"]["tried"]["GB"]["assignments"], 0)

    def test_two_order_consistent_assignments(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes(skew={21: 109.54}))   # a second z = 22 fit
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertEqual(one(r)["identification"]["tried"]["GB"]["assignments"], "2 or more")

    def test_rd_page_cut_blocks_identification(self):
        self.fake.listing_limit = 1000
        sizes = normal_bg_sizes()
        self.fake.add_run("Normal_region1", sizes)
        for k in range(999):                          # RD0060 holds 1,000+ rows; the page shows 1,000
            self.fake.objects[f"Data/Normal_region1/RD0060/RD0060.part{k:04d}"] = 1
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("no total", one(r)["reason"])
        f = one(r)["folders"]["Data/Normal_region1/RD0060/"]
        self.assertEqual(f["listing"], "cut")
        self.assertIn("multiple of 1000", f["note"])
        self.assertIsNone(f["bytes_min"])
        self.assertIsNone(one(r)["identification"])

    def cut_rd0020(self):
        """Dots' counterexample (draft-8 review): RD0020 shows its hosted size in its first 500 rows,
        but a 501st row holds 10 GB more, so the true folder does not fit z = 22."""
        self.fake.listing_limit = 500
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        d = "Data/Normal_region1/RD0020/"
        rows = sum(n.startswith(d) for n in self.fake.objects)
        for k in range(500 - rows):
            self.fake.objects[f"{d}RD0020.pad{k:04d}"] = 0
        self.fake.objects[d + "RD0020.zzz"] = 10 * GB
        self.assertEqual(len(self.fake.backend(d)), 500)
        return d

    def test_500_row_cut_with_known_limit(self):
        d = self.cut_rd0020()
        c, r = self.run_inv()
        self.assertEqual(r["coverage"]["advertised_limit"], 500)
        self.assertEqual(one(r)["folders"][d]["listing"], "cut")
        self.assertEqual(r["state"], "rule_stop")
        self.assertIsNone(one(r)["identification"])
        self.assertFalse(r["complete_inventory"])

    def test_500_row_cut_with_unknown_limit_is_diagnostic(self):
        for info in (None, {"swift": {}}, {"swift": {"container_listing_limit": "500"}}, [1]):
            with self.subTest(info=info):
                self.fake.objects.clear()
                self.fake.requests.clear()
                self.fake.info = info
                d = self.cut_rd0020()
                c, r = self.run_inv()
                self.assertFalse(r["coverage"]["verified"])
                self.assertEqual(one(r)["folders"][d]["listing"], "unverified")
                ident = one(r)["identification"]
                self.assertFalse(ident["identified"])          # never a positive identification
                self.assertIsNone(ident["match"])
                self.assertTrue(ident["diagnostic_unique_fit"])  # the false fit, kept as a diagnostic
                self.assertEqual(r["state"], "rule_stop")
                self.assertIn("coverage unverified", r["reason"])
                self.assertFalse(r["complete_inventory"])
                self.assertIsNone(r["targets"])

    def test_advertised_limit_above_backend_limit(self):
        # Dots' draft-9 case: the backend cuts RD0020 at 500 rows while /info advertises 10,000,
        # so the page looks complete; the false fit must stay a diagnostic
        d = self.cut_rd0020()
        self.fake.info = {"swift": {"container_listing_limit": 10000}}
        c, r = self.run_inv()
        self.assertEqual(r["coverage"]["advertised_limit"], 10000)
        self.assertEqual(one(r)["folders"][d]["listing"], "unverified")
        self.assertEqual(one(r)["folders"][d]["objects"], 500)
        ident = one(r)["identification"]
        self.assertTrue(ident["diagnostic_unique_fit"])
        self.assertEqual(ident["diagnostic_targets"]["22.0"], d)   # the false proposal, for review only
        self.assertFalse(ident["identified"])
        self.assertIsNone(ident["match"])
        self.assertIsNone(r["targets"])
        self.assertEqual(r["state"], "rule_stop")
        self.assertFalse(r["complete_inventory"])
        # with all 501 rows visible the extra 10 GB removes the fit
        self.fake.objects.clear()
        self.fake.requests.clear()
        self.cut_rd0020()
        self.fake.listing_limit = 10000
        c, r = self.run_inv()
        self.assertFalse(one(r)["identification"]["diagnostic_unique_fit"])

    def test_rows_beyond_limit_inconsistent(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.info = {"swift": {"container_listing_limit": 50}}   # fewer than the 77 rows served
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertEqual(one(r)["state"], "stopped")
        self.assertIn("exceed the advertised limit", one(r)["reason"])

    def test_unprintable_size_blocks_identification(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        orig = self.fake.render

        def bad(prefix, listing):
            return orig(prefix, listing).replace('<td class="colsize">500Mi</td>',
                                                 '<td class="colsize">0.5Gi</td>', 1) \
                if prefix.endswith("RD0034/") else orig(prefix, listing)
        self.fake.render = bad
        c, r = self.run_inv()
        self.assertEqual(r["state"], "rule_stop")
        self.assertIsNone(one(r)["folders"]["Data/Normal_region1/RD0034/"]["bytes_min"])

    def test_nested_folder_below_limit_reported(self):
        # Dots' review of the amendment-3 run: the nested folder is named and given as the cause,
        # apart from the coverage note, and no child page is requested
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.objects["Data/Normal_region1/RD0073/halos/halo_0000.h5"] = 4096
        self.fake.objects["Data/Normal_region1/RD0073/halos/halo_0001.h5"] = 4096
        c, r = self.run_inv()
        f = one(r)["folders"]["Data/Normal_region1/RD0073/"]
        self.assertEqual(f["listing"], "unverified")
        self.assertEqual(f["subfolder_names"], ["Data/Normal_region1/RD0073/halos/"])
        self.assertEqual(f["blocking"], ["1 nested folder: Data/Normal_region1/RD0073/halos/"])
        self.assertIsNone(f["bytes_min"])
        self.assertIn("below the advertised limit", f["note"])
        self.assertIn("nested folder", one(r)["reason"])
        self.assertIn("RD0073/halos/", one(r)["reason"])
        p = [x for x in r["partial"] if x["where"] == "Data/Normal_region1/RD0073/"][0]
        self.assertEqual(p["blocking"], f["blocking"])
        self.assertFalse(any("/halos/" in q for q in self.fake.requests))

    def test_nested_and_unresolved_together(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        self.fake.objects["Data/Normal_region1/RD0075/extra/x.dat"] = 1
        orig = self.fake.render

        def bad(prefix, listing):
            out = orig(prefix, listing)
            if prefix.endswith("RD0075/"):
                out = out.replace('<td class="colsize">500Mi</td>', '<td class="colsize">0.5Gi</td>', 2)
            return out
        self.fake.render = bad
        c, r = self.run_inv()
        f = one(r)["folders"]["Data/Normal_region1/RD0075/"]
        self.assertEqual(f["unresolved_count"], 2)
        self.assertEqual(len(f["unresolved_objects"]), 2)
        self.assertEqual(f["blocking"], ["1 nested folder: Data/Normal_region1/RD0075/extra/",
                                         "2 object sizes unresolved"])
        self.assertIn("2 object sizes unresolved", one(r)["reason"])
        self.assertEqual(list(one(r)["folders"])[-1], "Data/Normal_region1/RD0075/")

    def test_identification_budget(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        saved = w.IDENT_BUDGET
        try:
            w.IDENT_BUDGET = 20_000
            c, r = self.run_inv()
        finally:
            w.IDENT_BUDGET = saved
        self.assertEqual(r["state"], "rule_stop")
        self.assertIn("budget share", one(r)["reason"])
        self.assertIsNone(one(r)["identification"])

    def test_cap_stop(self):
        self.fake.add_run("Normal_region1", normal_bg_sizes())
        c, r = self.run_inv(cap=5000)
        self.assertEqual(r["state"], "cap_stop")
        self.assertEqual(r["bytes_counted"], 5000)

    def test_redirect_not_followed(self):
        self.fake.hook = lambda p: (301, "text/html", b"moved") if p == "Data/" else None
        c, r = self.run_inv()
        self.assertEqual(r["state"], "error_stop")
        self.assertIn("redirect", r["reason"])


class TestPages(unittest.TestCase):
    def page(self, rows):
        return ('<html><body><table id="listing">\n   <tr id="heading">\n    <th class="colname">Name</th>\n'
                '    <th class="colsize">Size</th>\n    <th class="coldate">Date</th>\n   </tr>\n'
                + rows + '  </table></body></html>')

    def obj(self, n, size="1Ki"):
        return ('<tr class="item type-text type-plain">\n <td class="colname"><a href="./%s">%s</a></td>\n'
                ' <td class="colsize">%s</td>\n <td class="coldate">2015-04-09 12:00:00</td>\n</tr>\n'
                % (quote(n).replace(".", "%2E"), html.escape(n), size))

    def sub(self, n):
        return ('<tr class="item subdir">\n <td class="colname"><a href="./%s">%s</a></td>\n'
                ' <td class="colsize">&nbsp;</td>\n <td class="coldate">&nbsp;</td>\n</tr>\n'
                % (quote(n), html.escape(n)))

    def test_good_page(self):
        out = w.parse_page(self.page(self.sub("a/") + self.sub("b/") + self.obj("x.txt") + self.obj("y&z")), "Data/")
        self.assertEqual(out[0], {"subdir": "Data/a/"})
        self.assertEqual(out[3]["name"], "Data/y&z")
        self.assertEqual((out[2]["bytes_min"], out[2]["bytes_max"]), (1024, 1535))

    def test_bad_pages(self):
        cases = {
            "no table": "<html>nothing</html>",
            "two tables": self.page("") + self.page(""),
            "no heading": '<table id="listing"></table>',
            "unknown row": self.page("<tr><td>?</td></tr>"),
            "text outside rows": self.page("stray text\n"),
            "folder after object": self.page(self.obj("x") + self.sub("a/")),
            "out of order": self.page(self.obj("b") + self.obj("a")),
            "repeat": self.page(self.obj("a") + self.obj("a")),
            "href differs": self.page(self.obj("a").replace("./a", "./b")),
            "nested folder": self.page(self.sub("a/b/")),
            "slash in object": self.page(self.obj("a/b")),
            "parent as folder": self.page(self.sub("../")),
        }
        for why, text in cases.items():
            with self.assertRaises(w.PageError, msg=why):
                w.parse_page(text, "Data/")

    def test_bad_page_keeps_rows_before_the_error(self):
        with self.assertRaises(w.PageError) as cm:
            w.parse_page(self.page(self.sub("a/") + self.sub("b/") + "<tr><td>?</td></tr>\n"), "Data/")
        self.assertEqual(cm.exception.rows, [{"subdir": "Data/a/"}, {"subdir": "Data/b/"}])

    def test_unprintable_size_kept_unresolved(self):
        out = w.parse_page(self.page(self.obj("x", "12 MB")), "Data/")
        self.assertIsNone(out[0]["bytes_min"])


if __name__ == "__main__":
    unittest.main()
