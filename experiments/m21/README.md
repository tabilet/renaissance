# M21: supply clock and the gas-to-star paper draft

## Frozen audit plan (2026-12-12)

The independent audit of M20's map was frozen on Peter's approval (Claude Duet, 2026-12-12
13:19 UTC, "Freeze it"), after four Dots reviews ending "ready to freeze" (b9ef84d). No audit code
exists yet and no audit value has been computed.

- [`audit-plan.md`](audit-plan.md): the rules, verbatim from draft 4 of
  `docs/drafts/m21-audit-plan.md` (a4fe714). The text governs.
- [`plan.json`](plan.json): the parameters a script needs, with the hashes of the rules text, the
  claim list, the paper outline (draft 4), M20's inputs and the A4 helper's eight pinned modules.
- [`claims.json`](claims.json): 198 cells of the M20 map table and 60 prose claims from the M20
  report and the outline, each with its source, check, claim component and rounding or bound rule,
  plus the named comparisons with their run pairs and comparison times. The printed values were
  copied from the two documents by script; no data file value was read to build it.

Changes go in `plan.json`'s dated `amendments` list, each with Peter's approval, never after the
quantity it touches has been computed.

## Tier A (2026-12-12, Peter: "Opacity on yixin")

- [`audit.py`](audit.py): A1 to A3, A5 to A10 and Figure 4. Imports nothing from `experiments/`
  (checked at exit); reads `.npz` without pickles and the tracker pickles through a data-only
  decoder that admits two class names and builds inert records. Writes [`audit.json`](audit.json).
  Run: `python -m experiments.m21.audit`.
- [`audit_opacity.py`](audit_opacity.py): A4, the one check that uses M20's code. It checks the eight
  pinned module hashes first, rebuilds density, steady H- and the Planck optical depth itself,
  applies rule (d) through M20's opacity shares, and refuses to write if any unlisted
  `experiments` module loaded. Needs SciPy, so it runs on yixin; its output `audit-a4.json` is
  merged by rerunning `audit.py`. Peter ran it on yixin on 2026-12-12; `audit-a4.json` is transcribed from
  his terminal output (the per-seed fractions and match flags it printed).
- [`test_audit.py`](test_audit.py): known-answer tests (decoder, synthetic hydrostatic core,
  stop inventory, Kepler and halo arrival, sink allowance and duplicates, control fixtures,
  Figure 4 ranks). Run: `python -m unittest discover -s experiments/m21`.

Method notes recorded with the results: the A3 sound speed omits the internal heat capacity of
H2 (M14's level table needs SciPy); a rigid-rotor diagnostic (k per molecule) is reported beside
it. A1's manifest set is the 32 run directories; `hostcheck-yixin/hostcheck.json` is checked
against the yixin manifest. A6's halo orbits use RK4 in regularized time (dt = sqrt(r^3/GM) dtau)
with step halving to the frozen 1e-6 and 1e-8 criteria; with a negligible halo it reproduces the
closed-form Kepler time to 2e-14.
