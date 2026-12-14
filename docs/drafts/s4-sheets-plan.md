# S4 sheets: why sheets come out weak, and a plan (draft 1)

Status: draft for Peter. Not sent to Dots. No long run started.

Scope: development scenes only. The S4 holdout (54 scenes) is spent and is
not used here, neither for tuning nor as evidence. The archived 27 scenes are
not used either. Every number below comes from `experiments/s4/sheets/`
(scripts and their saved output), on tuning-space seeds: set 0 for the flow
coverage check (no fitting involved) and set 4 (270 scenes, 30 per kind,
unused by any earlier S4 step) for the R5 check. Fit and settings are the
frozen S4 ones (`dev/fit.json`), unchanged.

## 1. Finding A: undecided sheet flux is a domain-edge effect

The revised flow (S4-02) leaves a sheet's flux undecided when any face of its
flux box is not fully observed. On development sheets the support mask is
complete (fraction 1.0); the unobserved face points lie outside the grid.

- Detected sheet in-plane half-widths are 0.59 to 0.81, against true
  half-widths of about 0.48 to 0.57 (0.52 and 0.48 times sizes 0.91 to 1.09).
- With centres up to ±0.16, the box corners reach |x| of 0.80 to 1.09 in a
  domain of [-1, 1].
- Undecided: 3 of 16 development sheets (set 0), all with corners past about
  1.04; in set 4, 10 of 82 sheet-matched one-axis candidates had no flux
  feature for the same reason. About one sheet in five to eight.

So S4-02 is doing what it should (tangential outflow past the edge is unknown).
The cause is the benchmark geometry (sheets nearly as large as the domain) plus
the detector's wider-than-true sheet extent. Clipping the box to the grid is
not an option: that is the archived reversal defect.

## 2. Finding B: R5 drops sheets because of budget competition, not missing flux

On set 4 at the frozen budget rule (B = 250 for 270 scenes):

| | R4 | R5 |
|---|---|---|
| All objects recovered | 150 | 191 |
| sheet_only | 24 | 8 |
| nested | 46 | 85 |
| knot | 23 | 30 |
| disconnected_crossing | 28 | 40 |
| False selections | 84 | 27 |

- R5 is much better overall here, and false selections fall from 84 to 27.
- But 16 sheet_only sheets are lost, and 11 nested best-matching sheet candidates leave the selection.
- Of the 14 best-matching sheet_only candidates that R4 selected and R5
  dropped, only 1 lacked a flux feature. The other 13 have measured, positive
  velocity features.
- Velocity features of matched candidates (medians, flux_net / contraction):
  - false candidates: 0.00 / 0.00
  - sheets (one axis): 0.63 / 0.98, and the lost ones about 0.25 to 0.55
  - filaments (two axes): 1.35 / 1.03
  - knots (three axes): 3.00 / 0.81
- flux_net is net inflow per unit volume, so it grows with the number of
  compressed axes (roughly 1 : 2 : 3 for sheet, filament, knot). With one
  global ranking and a fixed budget, knots and filaments rise above sheets,
  the cutoff moves from 1.16 to 1.98, and sheets fall below it.

R5 still separates sheets from false candidates well. What it does is rank
them below other true objects, so a fixed budget spends on those first.

Exploratory probe (same set 4, so not evidence): dividing flux_net by the
number of compressed axes before standardising gives 199 overall and 15
sheet_only, against 191 and 8 now. It helps but does not bring sheets back to
R4's 24.

## 3. Proposed plan

Order matters: decide the question first, then measure on fresh development
seeds, then freeze, then one new holdout.

1. **Decide what success means for sheets.** Options:
   - (a) Accept the trade. Under one global budget, ranking compact objects
     first is the intended behaviour; report sheets separately with their own
     recall at a sheet-only budget.
   - (b) Make the velocity block shape-aware, for example flux per compressed
     axis, or standardising velocity features within axis count, and require
     that sheets do not fall below R4 while the overall gain holds.
   - My suggestion: (b), with (a)'s separate sheet report kept either way.
2. **Fix the domain-edge effect without clipping.** Two candidates, both new
   and versioned, with the original benchmarks kept as they are:
   - a new sheet fixture with an edge margin (sheet extent plus detector
     overshoot inside the grid), or a larger grid at the same resolution;
   - a separate, clearly labelled normal-face inflow feature for one-axis
     candidates, measured only over the two faces across the sheet and only
     when both are complete. The full flux verdict stays indeterminate; this
     is an extra feature, not a substitute.
3. **Look at the detector's sheet extent** (0.6 to 0.8 against about 0.5).
   It feeds both findings. Check whether the widths come from the scale or
   the support threshold, on development scenes.
4. **Develop on fresh development seeds** (tuning sets other than 0 and 4),
   with set 4 kept for diagnosis only.
5. **Freeze criteria before any holdout**, for Dots to review, for example:
   sheet_only recovery under R5 not below R4's (interval lower bound above an
   agreed margin); overall R5 gain not below the current fit's on the same
   development set; R4 unchanged (invariance); archived continuity identities
   still pass.
6. **One new holdout** from a new seed set under a new hash commitment, run
   on yixin only with Peter's go-ahead.

Not in scope: MESA, simulation downloads, Tier B, stellar work.

## 4. Questions for Peter

- Which success meaning for sheets, (a) or (b)?
- Send this draft to Dots for review?
