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
quantity it touches has been computed. Next: Tier A (`audit.py`, `audit_opacity.py` and their
known-answer tests) on Peter's go. A4 needs SciPy 1.18.1, installed here with Peter's yes or run
on yixin.
