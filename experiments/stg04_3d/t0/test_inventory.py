"""T0 stays read-only: the tests list its commands and never run them."""
import unittest
import unittest.mock

from experiments.stg04_3d.t0 import inventory as inv


class ReadOnly(unittest.TestCase):
    def test_every_program_is_on_the_allow_list(self):
        for label, argv in inv.plan():
            self.assertIn(argv[0], inv.ALLOWED_PROGRAMS, label)

    def test_no_install_or_write_words(self):
        bad = {"install", "apt", "apt-get", "pip", "rm", "mv", "cp", "make", "sudo", "tee", ">"}
        for _, argv in inv.plan():
            self.assertFalse(bad & set(argv), argv)

    def test_plan_covers_the_listed_items(self):
        labels = {label for label, _ in inv.plan()}
        for need in ("nproc", "lscpu", "free", "df", "uptime", "os_release", "gcc", "mpicc",
                     "h5cc", "fftw", "gsl", "libtool"):
            self.assertIn(need, labels)

    def test_run_uses_no_shell(self):
        calls = []

        def fake(argv, **kw):
            calls.append(kw)
            return unittest.mock.Mock(returncode=0, stdout="", stderr="")
        with unittest.mock.patch.object(inv.subprocess, "run", fake), \
                unittest.mock.patch.object(inv.shutil, "which", lambda p: "/bin/" + p), \
                unittest.mock.patch("builtins.open", unittest.mock.mock_open()):
            inv.run("record.json")
        self.assertTrue(calls and all(kw.get("shell") is False for kw in calls))


if __name__ == "__main__":
    unittest.main()
