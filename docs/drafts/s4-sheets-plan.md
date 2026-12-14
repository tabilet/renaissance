# S4 sheets: why sheets come out weak, and a plan (draft 2)

Status: draft 2. Peter chose the goal on 2026-12-14 ("Shape-aware score").
Not sent to Dots. No long run started.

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

## 3. Plan: a shape-aware velocity score (Peter's choice)

Goal: R5 keeps its overall gain over R4 and stops trading away sheets. The
original benchmarks, the frozen S4 fit and the closed S4 results stay as they
are; the new score is a separate rung, called R5s here.

Order: choose on fresh development seeds, confirm on other development seeds,
freeze, Dots reviews, then one new holdout.

1. **Seed sets.** Tuning set 4 stays diagnosis-only (it shaped this plan).
   Set 5 is for choosing among the candidates, set 6 for confirming the
   choice. The spent S4 holdout and the archived scenes are not used.
2. **Candidates for R5s**, all using the same three velocity features and the
   frozen R4 part of the score:
   - V1: net inflow per compressed axis (flux_net divided by axis count),
     re-standardised on set 5, with the frozen velocity weights;
   - V2: velocity features standardised within each axis count (1, 2, 3);
   - V3: as V1, with the three velocity weights retuned on set 5 by the same
     search as the frozen fit.
   V1 is physically motivated and has no new free weights, so it is preferred
   on a tie.
3. **Choice rule (set 5), fixed before running:** at the frozen budget rule,
   keep candidates whose sheet_only recovery is at least R4's minus 2 and
   whose total recovery is at least R5's; among those, take the highest total;
   ties go to V1, then V2. If none qualifies, stop and report back.
4. **Confirmation (set 6):** the chosen R5s must meet the same two conditions
   on set 6. If it fails, stop and report back; no second round of tuning on
   set 6.
5. **Domain-edge effect, handled alongside without clipping:**
   - a versioned sheet fixture with an edge margin, so the sheet plus the
     detector's overshoot stays inside the grid, used only as an extra
     benchmark next to the original;
   - the missing flux stays flagged exactly as now (S4-02 unchanged).
   A normal-face inflow feature for one-axis candidates is left for later,
   since flux is missing for only about one sheet in five to eight.
6. **Detector sheet extent** (0.6 to 0.8 against about 0.5): a short look at
   where the widths come from, reported, with no change in this round.
7. **Holdout criteria, frozen before the draw, for Dots to review.**
   Proposed, on a new 54-scene holdout from a new seed set under a new hash
   commitment, with the same bootstrap as S4:
   - primary: R5s against R4 overall, interval lower bound above 0;
   - sheets: R5s against R4 on sheet_only, interval lower bound at least -2
     (no worse than R4 within that margin);
   - R5s against the frozen R5 reported, with no pass or fail.
   R4 invariance and the archived continuity identities must still pass.
8. **Runs.** Sets 5 and 6 take about 5 minutes each here. The holdout runs on
   yixin only, with Peter's go-ahead.

Not in scope: MESA, simulation downloads, Tier B, stellar work.

## 4. Question for Peter

- Send this draft to Dots for review?
