"""Offline tests for A1 amendment 4 (probe of the two SDSC parent pages), against the amendment-2
fake staticweb server."""
import unittest

from experiments.stg04 import inventory_sdsc_web as w
from experiments.stg04 import probe_sdsc_parents as pr
from experiments.stg04.inventory import Stop
from experiments.stg04.test_inventory_sdsc_web import StaticWeb, serve, MiB

GiB = 2**30
P1, P2 = pr.PARENTS


def page_path(prefix):
    return w.CONTAINER_PATH + "/" + prefix


def run_layout(fake):
    """The amendment-3 run's layout: analysis files and one nested folder in each parent."""
    for p in (P1, P2):
        for k in range(17):
            fake.objects[f"{p}script{k:02d}.py"] = 1_000_000 + k
        fake.objects[f"{p}halos/halos_{p[-7:-1]}.0.bin"] = 30 * MiB
        fake.objects[f"{p}halos/halos_{p[-7:-1]}.1.bin"] = 30 * MiB
    fake.objects["Data/Normal_region/RD0067/RD0067.cpu0000"] = 10   # a lower RD folder, never read
    fake.objects["Data/Normal_region1/MergerTree/tree_0_0_0.dat"] = 10


def entry(r, p):
    return next(e for e in r["parents"] if e["path"] == p)


class Base(unittest.TestCase):
    def setUp(self):
        self.fake = StaticWeb()
        self.srv = serve(self.fake)
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def client(self, **kw):
        kw.setdefault("waits", (0.01, 0.02))
        kw.setdefault("sleep", lambda t: None)
        return pr.ProbeClient("127.0.0.1", scheme="http", port=self.srv.server_address[1], _test_server=True, **kw)

    def run_probe(self, **kw):
        c = self.client(**kw)
        r = pr.probe(c)
        self.assertEqual(r["bytes_counted"], sum(e["bytes"] for e in c.log))
        self.assertEqual(self.fake.requests[:1], [w.INFO_PATH])
        for p in self.fake.requests[1:]:
            self.assertTrue(p.startswith(page_path("Data/")) and p.endswith("/") and "?" not in p, p)
        return c, r


class TestProbe(Base):
    def test_production_guard_and_limits(self):
        for kw in (dict(host="girder.rensimlab.xyz"), dict(scheme="http"), dict(port=8443)):
            with self.assertRaises(ValueError):
                pr.ProbeClient(**kw)
        c = pr.ProbeClient()
        self.assertEqual((c.cap, c.max_requests), (5_000_000, 20))

    def test_allowlist(self):
        c = self.client()
        for p in pr.PARENTS:
            c.path("page", {"prefix": p})
        for bad in ("Data/", "Data/Normal_region/", "Data/Normal_region/RD0067/", "Data/Normal_region/RD0068/x/"):
            with self.assertRaises(Stop):
                c.path("page", {"prefix": bad})
        for bad in ("Data/Normal_region/RD0067/x/", "Data/Normal_region/RD0068/x/y/", "Data/Void_region/x/"):
            with self.assertRaises(Stop):
                c.allow_child(P1, bad)
        c.allow_child(P1, P1 + "halos/")
        c.path("page", {"prefix": P1 + "halos/"})

    def test_run_layout(self):
        run_layout(self.fake)
        c, r = self.run_probe()
        self.assertEqual(r["state"], "rule_stop")
        self.assertEqual(r["reason"], "listing coverage unverified: probe is diagnostic only")
        self.assertEqual(self.fake.requests, [w.INFO_PATH] + [page_path(p) for p in
                                                              (P1, P2, P1 + "halos/", P2 + "halos/")])
        for p in (P1, P2):
            e = entry(r, p)
            self.assertEqual(e["state"], "read")
            self.assertEqual(e["page"]["subfolder_names"], [p + "halos/"])
            self.assertEqual(e["page"]["objects"], 17)
            kid = e["children"][p + "halos/"]
            self.assertEqual((kid["objects"], kid["blocking"]), (2, []))
            self.assertTrue(e["visible_total"]["exact"])
            self.assertLessEqual(e["visible_total"]["bytes_min"], 17 * 1_000_000 + 136 + 60 * MiB)
            self.assertGreaterEqual(e["visible_total"]["bytes_max"], 17 * 1_000_000 + 136 + 60 * MiB)
        self.assertEqual(entry(r, P1)["comparison"]["by_unit"], {"GB": "below", "GiB": "below"})
        self.assertIsNone(entry(r, P2)["comparison"])

    def test_child_holds_the_hosted_dump(self):
        for k in range(17):
            self.fake.objects[f"{P1}script{k:02d}.py"] = 1000
        total, k = round(153.20 * GiB), 0
        while total > 0:
            b = min(2 * GiB, total)
            self.fake.objects[f"{P1}data/RD0068.cpu{k:04d}"] = b
            total -= b
            k += 1
        self.fake.objects[f"{P2}halos/h.bin"] = 5
        _, r = self.run_probe()
        e = entry(r, P1)
        self.assertTrue(e["visible_total"]["exact"])
        self.assertEqual(e["comparison"]["by_unit"]["GiB"], "within")
        t = e["visible_total"]          # printed sizes are coarse ("2Gi"), so the interval is wide
        self.assertLessEqual(t["bytes_min"], round(153.20 * GiB) + 17000)
        self.assertGreaterEqual(t["bytes_max"], round(153.20 * GiB) + 17000)
        self.assertEqual(r["state"], "rule_stop")          # still diagnostic only

    def test_grandchild_named_not_opened(self):
        run_layout(self.fake)
        self.fake.objects[f"{P1}halos/deeper/x.dat"] = 7
        _, r = self.run_probe()
        kid = entry(r, P1)["children"][P1 + "halos/"]
        self.assertEqual(kid["subfolder_names"], [P1 + "halos/deeper/"])
        self.assertEqual(kid["blocking"], ["1 nested folder: " + P1 + "halos/deeper/"])
        self.assertNotIn(page_path(P1 + "halos/deeper/"), self.fake.requests)
        t = entry(r, P1)["visible_total"]
        self.assertFalse(t["exact"])
        self.assertIn("lower bound", t["note"])
        self.assertTrue(entry(r, P2)["visible_total"]["exact"])

    def test_too_many_nested_folders(self):
        run_layout(self.fake)
        for n in ("a", "b"):
            self.fake.objects[f"{P1}{n}/f"] = 1
        _, r = self.run_probe()
        e = entry(r, P1)
        self.assertEqual(e["page"]["subfolder_names"], [P1 + "a/", P1 + "b/", P1 + "halos/"])
        self.assertEqual(e["children"], {})
        self.assertIn("more than 2", e["reason"])
        self.assertFalse(e["visible_total"]["exact"])
        self.assertEqual([p for p in self.fake.requests if p.startswith(page_path(P1))], [page_path(P1)])
        self.assertIn(page_path(P2 + "halos/"), self.fake.requests)

    def test_no_nested_folder_now(self):
        for p in (P1, P2):
            self.fake.objects[f"{p}a.txt"] = 100
        _, r = self.run_probe()
        self.assertEqual(self.fake.requests, [w.INFO_PATH, page_path(P1), page_path(P2)])
        self.assertTrue(all(entry(r, p)["visible_total"]["exact"] for p in (P1, P2)))
        self.assertEqual(len([n for n in r["notes"] if "no nested folder" in n]), 2)

    def test_parent_with_object_headers_stops_that_parent(self):
        run_layout(self.fake)

        def hook(prefix):
            if prefix == P1:
                return 200, "text/html", b"<html>" + b"x" * 2_000_000, {"ETag": "abc"}
            return None
        self.fake.hook = hook
        c, r = self.run_probe()
        self.assertEqual(entry(r, P1)["state"], "stopped")
        self.assertEqual(entry(r, P2)["state"], "read")
        self.assertEqual(self.fake.requests, [w.INFO_PATH, page_path(P1), page_path(P2), page_path(P2 + "halos/")])
        self.assertLess(r["bytes_counted"], 100_000)

    def test_http_error_on_a_child_ends_the_probe(self):
        run_layout(self.fake)
        self.fake.refuse[P1 + "halos/"] = 404
        _, r = self.run_probe()
        self.assertEqual(r["state"], "error_stop")
        e1, e2 = entry(r, P1), entry(r, P2)
        self.assertEqual(e1["page"]["subfolder_names"], [P1 + "halos/"])     # names kept from the parent page
        self.assertIsNone(e1["children"][P1 + "halos/"])
        self.assertEqual(e1["reason"], "child page not read: probe stopped")
        self.assertIsNone(e2["children"][P2 + "halos/"])
        self.assertNotIn(page_path(P2 + "halos/"), self.fake.requests)
        self.assertFalse(e1["visible_total"]["exact"])

    def test_http_error_on_first_parent(self):
        run_layout(self.fake)
        self.fake.refuse[P1] = 404
        _, r = self.run_probe()
        self.assertEqual(r["state"], "error_stop")
        self.assertEqual(entry(r, P1)["state"], "interrupted")
        self.assertEqual(entry(r, P2)["state"], "not_read")
        self.assertEqual(self.fake.requests, [w.INFO_PATH, page_path(P1)])

    def test_byte_ceiling(self):
        run_layout(self.fake)
        for k in range(3000):
            self.fake.objects[f"{P1}halos/many{k:05d}.bin"] = 1000
        _, r = self.run_probe(cap=400_000)
        self.assertEqual(r["state"], "cap_stop")
        self.assertLessEqual(r["bytes_counted"], 400_000)
        e1 = entry(r, P1)
        self.assertEqual(e1["page"]["subfolder_names"], [P1 + "halos/"])
        self.assertEqual(entry(r, P2)["page"]["subfolder_names"], [P2 + "halos/"])   # both parents read first


if __name__ == "__main__":
    unittest.main()
