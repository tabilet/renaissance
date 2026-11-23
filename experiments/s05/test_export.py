"""The MESA exporter maps raw S05 columns to the normalized contract."""
import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from experiments.s05 import validate as v

SCRIPT = Path(__file__).resolve().parent/"mesa"/"export_s05.py"
_spec = importlib.util.spec_from_file_location("s05_export", SCRIPT)
export = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(export)

TOTAL = "0.7530000000000000E+000 0.2470000000000000E+000 -1.0000000000000000E-099"


def raw_export(powers="2.0 1.5 0.5 0.0"):
    # SNAPSHOT: index model t m mdot r_core r_phot L_intr L_grav L_nuc L_other L_shock_scale
    lines = []
    for i in range(3):
        t, m = 10.0*i, 1.0+0.011*i
        if i:
            # INTERVAL: index t0 t1 dm dh1_nuc dh1_transport mdot_min mdot_max dh1_min dh1_max
            lines.append(f"INTERVAL {i} {t-10} {t} 0.011 0.0 0.0 0.0011 0.0011 0.0 0.0")
        lines += [f"SNAPSHOT {i+1} {100*i} {t} {m} 0.0011 5.0 6.0 {powers} 77.0",
                  "SPECIES 3", "h1 he4 c12",
                  f"SHELL 0.1 1.0 2.0 1.0e6 0.0 0.0 {TOTAL}",
                  f"SHELL 0.5 2.0 2.0 1.0e6 0.0 0.0 {TOTAL}",
                  f"SHELL {m} 5.0 2.0 1.0e6 0.0 0.0 {TOTAL}", "END_SNAPSHOT"]
    return "\n".join(lines)+"\n"


class ExportTests(unittest.TestCase):
    def parse(self, text):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"s05_export.dat"
            path.write_text(text, encoding="utf-8")
            return export.parse_export(path)

    def test_columns_map_to_named_fields(self):
        snaps, intervals = self.parse(raw_export())
        s = snaps[1]
        self.assertEqual((s["radius_rsun"], s["L_intrinsic_lsun"], s["L_gravothermal_lsun"],
                          s["L_nuclear_net_lsun"], s["L_other_internal_lsun"]),
                         (5.0, 2.0, 1.5, 0.5, 0.0))
        # The photosphere (6.0) and the GM*Mdot/R scale (77.0) must not leak into
        # the stellar radius or the escaping-shock field.
        self.assertEqual(s["L_shock_lsun"], 0.0)
        self.assertNotIn(77.0, s.values())
        self.assertEqual(intervals[0]["accreted_mass_msun"], 0.011)
        self.assertEqual(len(intervals), len(snaps)-1)

    def test_only_negative_abundance_noise_is_clamped(self):
        snaps, _ = self.parse(raw_export())
        x = snaps[0]["profile"][0]["mass_fractions"]
        self.assertEqual(x, {"h1": .753, "he4": .247, "c12": 0.0})

    def test_cli_output_satisfies_contract_and_receipt_layout(self):
        with tempfile.TemporaryDirectory() as temp:
            run, out = Path(temp)/"run", Path(temp)/"out"
            (run/"LOGS").mkdir(parents=True)
            (run/"src").mkdir()
            for name in ("star", "seed_1msun.mod", "inlist_baseline", "src/run_star_extras.f90",
                         "LOGS/history.data"):
                (run/name).write_text(f"synthetic {name}", encoding="utf-8")
            (run/"LOGS/s05_export.dat").write_text(raw_export("2.0 2.0 0.0 0.0"), encoding="utf-8")
            net = Path(temp)/"mesa/data/net_data/nets"
            net.mkdir(parents=True)
            (net/"pp_and_cno_extras.net").write_text("synthetic net", encoding="utf-8")
            argv = ["prog", "--run-dir", str(run), "--run-id", "synthetic", "--inlist",
                    "inlist_baseline", "--final-model", "final.mod", "--mesh-desc", "synthetic",
                    "--mesa-dir", str(Path(temp)/"mesa"), "--out-dir", str(out)]
            with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
                export.main()
            record = v.load_json(out/"normalized-output.json")
            result = v.validate(record)
            self.assertTrue(result["pass"], result)


if __name__ == "__main__":
    unittest.main()
