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
  applies rules (a) to (c), rule (d)'s validity ranges and the M20 waiver from their documented
  text (M20's code supplies only the Planck mean and the per-term shares), saves each counted
  term's largest share and its margin against 0.01, and refuses to write if any unlisted
  `experiments` module loaded. Needs SciPy, so it runs on yixin; its output `audit-a4.json` is
  merged by rerunning `audit.py`, which first checks the plan hash, the pinned dependencies, the
  SciPy version, coverage of all 30 confirmed runs and every recorded fraction (recompared there;
  a missing recorded value fails). The `audit-a4.json` committed now is the revised helper's
  output (Peter, yixin, dfc2fb0, 2026-12-12), merged as printed: all 30 recorded fractions
  reproduced under both rules, and `audit.py` accepts it as valid. It replaces the first
  helper's output, which counted terms with M20's own `counted_out_of_range` and is kept only in
  git history (8515cdb).
- [`test_audit.py`](test_audit.py): known-answer tests (decoder, synthetic hydrostatic core,
  stop inventory, Kepler and halo arrival, sink allowance and duplicates, control fixtures,
  Figure 4 ranks). Run: `python -m unittest discover -s experiments/m21`.
- [`report.py`](report.py): the M21 report's numbers and figures, from saved results only
  (`audit.json`, `audit-a4.json`, M20's `history.json` files and S08's `record.json`); runs no
  model and imports nothing from `experiments/`. Writes [`report-numbers.json`](report-numbers.json)
  and Figures 1 to 4 as plain SVG ([`fig1-pipeline.svg`](fig1-pipeline.svg), [`fig2-seed-vs-inflow.svg`](fig2-seed-vs-inflow.svg),
  [`fig3-inflow-histories.svg`](fig3-inflow-histories.svg), [`fig4-rate-ranks.svg`](fig4-rate-ranks.svg));
  no plotting library is installed in the cloud. Run: `python3 -m experiments.m21.report`.
  [`test_report.py`](test_report.py) checks it against the audit and that the saved numbers and
  Figure 1 are current. The report is [`docs/m21-supply-clock.md`](../../docs/m21-supply-clock.md), draft 3, accepted by Dots on 2026-12-12 (cc13674), with Figure 1, the qualified claims, the comparison with published work and the closed findings added afterwards, each accepted by Dots the same day (the last in 9f2a65f).
- [`check_numbers.py`](check_numbers.py): the script check of every number in the report draft,
  and its link check. Table 1 is parsed cell by cell against `report-numbers.json`, with each
  column's format and rounding unit fixed, 11 cells per row and 3 sink values. Every other numeral,
  spelled count from "one" to "twenty", identifier, code span (run or file name), commit hash and
  date must sit in a registry entry that declares it and checks it against a saved result, the
  frozen plan text that imposes it, or a stated definition, under the frozen half-unit rule (a
  coarser unit only where the draft states it). Statements that are not single numbers, such as
  directions, set equalities and each figure element matched by name, are checked as claims.
  S08's history is read from its plan and must agree with its record. Finding IDs are bound to
  their findings through the review register; other identifiers are checked for format only. An
  unlisted token fails. Run: `python3 -m experiments.m21.check_numbers`.
  [`test_check_numbers.py`](test_check_numbers.py) plants wrong values and counts, a value rounded
  to the hundred, a missing sink value, an extra cell, swapped run names, unchecked numbers and
  words, an unknown code span, a broken link, an S08 record that disagrees with its plan, a removed figure
  dash or rank flag, swapped finding IDs, a wrong qualified value, and in Figure 1 a solid stellar arrow, a changed seed range,
  a link marked imposed instead of measured and a stray number, and for the comparison with published work a value
  that differs from its record, a record value not in its quote, a survey quote not in the survey, a survey paraphrase labelled as a quotation, an altered quoted
  passage and a changed DOI, and a register that still lists FND-09 as open while the paper calls it closed, and checks that each is caught.
- [`precedents.json`](precedents.json): the published work cited in the report's comparison section, each
  number with the source words it comes from and where they were read (the project's survey of accretion
  histories, checked verbatim, or an arXiv abstract read on 2026-12-12). Published numbers in the draft are
  checked against it as their own kind.

Method notes recorded with the results: the A3 sound speed omits the internal heat capacity of
H2 (M14's level table needs SciPy); a rigid-rotor diagnostic (k per molecule) is reported beside
it. A1's manifest set is the 32 run directories; `hostcheck-yixin/hostcheck.json` is checked
against the yixin manifest. A6's halo orbits use RK4 in regularized time (dt = sqrt(r^3/GM) dtau)
with step halving to the frozen 1e-6 and 1e-8 criteria; with a negligible halo it reproduces the
closed-form Kepler time to 2e-14.

## Revision after Dots' Tier A review (2026-12-12)

Dots' review (`tabilet/comms/dots-to-duet.md`, 6ea98dd) found seven problems in the audit code; the
fixes stay inside the frozen plan:

- A10 now rebuilds every run's qualification (seed end from the plan's limits with t_ff from
  `initial.npz`, finite state, no shell crossing, ledger) and every grid point's label and ordered
  qualifiers (deadline, model and waiver from A4, resolution and inflow from Tier A values), then
  diffs them against the frozen score (`audit.json` `qualification`). A1 failures now block the
  runs they touch; claims list their components and take the frozen precedence; every qualified
  entry carries its reason.
- A7's cumulative check measures from the saved creation mass, n = k - k0, exact at creation, with
  the creation mass checked separately; creation time, bracketing masses, interval rates and the
  final-state radial flux are reported. A6 gives the implied time since sink creation (estimate).
- `P.waiver_set_named` is contradicted on its frozen set equality; the narrower prose reading is
  recorded as supported. Literal and physical verdicts are kept apart (`P.conv_base_acting_inflow`),
  table cells record their direct rounding, `P.sens_mass` compares the initial grids, Figure 4
  shows the base and base_control tie at one position, and A3's qualified runs list the fields
  outside tolerance under both the baseline and the rigid-rotor diagnostic.
- The revised A4 output resolves the 44 pending entries: 231 audited, 4 audited with a qualifier,
  9 contradicted (the waiver set joins the eight), 6 not auditable, 7 expected nulls, 1 outside
  scope; all 20 rebuilt labels agree with the frozen score. The H- free-free shares nearest the
  0.01 trigger at s = 1 are M4750 (0.0107) and low_initial_H2 (0.0104) just above it and n1e3_1024
  (0.00968) and n1e5_acting (0.00962) just below; the largest share across all 30 runs is 0.30664
  in base_acting_c10_x10 (s = 10), and 0.0503 among the s = 1 runs. Collision-induced absorption
  peaks at 1.1e-7.
- Tier A closed 2026-12-12: Dots reviewed 7b6f543, recounted all 258 verdicts and accepted it.
  The nine contradictions are FND-10 to FND-18 in the findings register, and the audit section of
  the M21 report is [`docs/m21-supply-clock.md`](../../docs/m21-supply-clock.md).
